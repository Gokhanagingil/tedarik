"""İş sürekliliği yönetimi (ISO 22301). K-020.

ISO 22301 karşılıkları
- 8.2.2 İş etki analizi (BİA): süreç bazında; zaman aralıklarına göre etki matrisi (finansal, operasyonel, müşteri,
  itibar, yasal); azami tolere edilebilir kesinti süresi (MTPD) etkinin "tolere edilemez" seviyeye ulaştığı ilk
  zaman aralığıdır (`bcm.intolerable_level`). RTO ≤ MTPD; RPO; asgari iş sürekliliği hedefi (MBCO); kaynak
  gereksinimleri: uygulamalar (CMDB), tedarikçiler, personel, konum, hayati kayıtlar. Onay dört gözle (hazırlayan ≠
  onaylayan); onaylı BİA değiştirilmez, revizyona alınır. Yıllık gözden geçirme.
- 8.2.3 Risk değerlendirmesi: BİA, kurumsal risk kaydındaki risklere bağlanır.
- 8.3 Strateji ve çözümler, 8.4 planlar: plan türü (İSP, felaket kurtarma, kriz yönetimi, iletişim), kapsam BİA'ları,
  kurtarılacak uygulamalar ve sıra, aktivasyon ölçütü, ekip ve iletişim, adımlar (aktivasyon, müdahale, kurtarma,
  normale dönüş) ve hedef süreleri; onay dört gözle; onaylı planın adımları değiştirilmez.
- 8.5 Tatbikat ve test: tür, senaryo, hedefler, hedef ve gerçekleşen kurtarma süresi, sonuç, alınan dersler.
  Hedef süre aşıldıysa sonuç "başarılı" olamaz. Tatbikat bulgusu GRC bulgusu olarak açılır (DÖF akışı ortak).
- 9 Performans değerlendirme: süreç kapsaması, RTO açığı, tatbikatı geciken plan, gözden geçirmesi geciken BİA ve
  plan, destek bitişi geçmiş uygulamaya bağlı BİA; kritik/yüksek BİA'ya bağımlı tedarikçinin etkin sözleşmesi GRC
  Sağlık Kontrolü'nde izlenir (BCM-AN-36).

K-069 (Bölüm 07 [Eksik]): BİA ve plan Onayda iken kilitlidir, gerekçeyle iade edilir; her onay değiştirilemez sürüm
görüntüsü (`bcm_versions`) yazar; tek geçerli BİA (`bcm.single_valid_bia`, önceki onaylı BİA `superseded`). Bağ ve
satırlar silinmez, `status` ile kaldırılır ve geri alınır. BİA açıkları (CI ve tedarikçi riski, RTO/RPO, tedarikçi
taahhüdü ve tek kaynak, dolaylı tedarikçi), kaynak gereksinimleri, BİA'dan risk, plan ön koşulları
(`bcm.plan_required_fields`, `bcm.plan_bia_required_types`), strateji seçenekleri, adım sırası, tatbikat programı,
katılımcılar, iptal gerekçesi, plana geri besleme ve bulgu rolleri (`bcm.exercise_finding_roles`). Firma 360
"Süreklilik" sekmesi `GET /suppliers/{id}/continuity`. Kriz tarafı `crisis.py` içindedir.
"""
from datetime import date, timedelta

from .. import audit, auth as authz, crud
from ..db import one, rows, utcnow
from ..http import API, guard_readonly
from ..schema import RESOURCES, Resource, fk
from . import firms
from .core import policy

M = "continuity"
REQUIRES = ("cmdb", "grc")
WINDOWS = {"h1": 1, "h4": 4, "h8": 8, "d1": 24, "d3": 72, "w1": 168, "w2": 336, "m1": 720}
IMPACT_CATEGORIES = ("financial", "operational", "customer", "reputational", "legal")
CRITICALITY = {"critical": 4, "high": 24, "medium": 72}
MANAGERS = {"ADMIN", "SUPPLIER_MANAGER"}

LINK_STATUS = ("active", "removed")         # BCM-AN-07/17 (K-069): bağ ve satır silinmez, "Kaldırıldı" olur

BIAS = Resource("bias", "İş Etki Analizleri", {
    "code": "TEXT NOT NULL UNIQUE", "title": "TEXT NOT NULL", "process_id": fk("processes"),
    "company_id": fk("companies", False), "org_unit_id": fk("org_units", False), "owner": "TEXT NOT NULL",
    "status": "TEXT NOT NULL DEFAULT 'draft'", "description": "TEXT", "peak_periods": "TEXT", "min_staff": "INTEGER",
    "locations": "TEXT", "vital_records": "TEXT", "workaround": "TEXT", "mtpd_hours": "REAL", "rto_hours": "REAL",
    "rpo_hours": "REAL", "mbco": "TEXT", "criticality": "TEXT", "prepared_by": "TEXT", "approved_by": "TEXT",
    "approved_at": "TIMESTAMP", "review_date": "DATE", "last_reviewed_at": "TIMESTAMP", "last_reviewed_by": "TEXT",
    "version": "INTEGER NOT NULL DEFAULT 0", "return_note": "TEXT", "superseded_by": fk("bias", False),
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, write="write", code_prefix="BIA", search=("code", "title", "owner"),
    readonly=("status", "mtpd_hours", "criticality", "prepared_by", "approved_by", "approved_at", "review_date",
              "last_reviewed_at", "last_reviewed_by", "version", "return_note", "superseded_by"),
    enums={"status": ("draft", "in_review", "approved", "superseded", "archived"),
           "criticality": ("critical", "high", "medium", "low")})

IMPACTS = Resource("bia_impacts", "BİA Etki Değerlendirmesi", {
    "bia_id": fk("bias", cascade=True), "category": "TEXT NOT NULL", "time_window": "TEXT NOT NULL",
    "level": "INTEGER NOT NULL", "note": "TEXT"},
    module=M, unique=(("bia_id", "category", "time_window"),), api=("list",), search=(),
    enums={"category": IMPACT_CATEGORIES, "time_window": tuple(WINDOWS)})

BIA_APPS = Resource("bia_applications", "BİA Uygulama Bağımlılıkları", {
    "bia_id": fk("bias", cascade=True), "ci_id": fk("cmdb_cis"), "required_rto_hours": "REAL", "note": "TEXT",
    "status": "TEXT NOT NULL DEFAULT 'active'"},
    module=M, unique=(("bia_id", "ci_id"),), write="write", search=("note",), enums={"status": LINK_STATUS})

BIA_SUPPLIERS = Resource("bia_suppliers", "BİA Tedarikçi Bağımlılıkları", {
    "bia_id": fk("bias", cascade=True), "supplier_id": fk("suppliers"), "engagement_id": fk("engagements", False),
    "committed_rto_hours": "REAL", "alternative": "TEXT", "note": "TEXT", "status": "TEXT NOT NULL DEFAULT 'active'"},
    module=M, unique=(("bia_id", "supplier_id"),), write="write", search=("note",),
    enums={"status": LINK_STATUS, "alternative": ("none", "possible", "ready")})

BIA_RISKS = Resource("bia_risks", "BİA Riskleri", {
    "bia_id": fk("bias", cascade=True), "risk_id": fk("supplier_risks"), "note": "TEXT",
    "status": "TEXT NOT NULL DEFAULT 'active'"},
    module=M, unique=(("bia_id", "risk_id"),), write="write", search=("note",), enums={"status": LINK_STATUS})

# BCM-AN-06 (K-069): ISO 22301 8.2.2 kaynak gereksinimleri türüne göre; hayati kayıt veri kataloğu tablosuna bağlanabilir
# (veri yönetişimi modülü kapalı olabileceği için bağ düz tamsayıdır, varlığı kayıtta denetlenir)
BIA_RESOURCES = Resource("bia_resources", "BİA Kaynak Gereksinimleri", {
    "bia_id": fk("bias", cascade=True), "resource_type": "TEXT NOT NULL", "name": "TEXT NOT NULL", "quantity": "INTEGER",
    "needed_within_hours": "REAL", "data_table_id": "INTEGER", "note": "TEXT", "status": "TEXT NOT NULL DEFAULT 'active'"},
    module=M, write="write", search=("name", "note"),
    enums={"resource_type": ("staff", "location", "equipment", "vital_record", "other"), "status": LINK_STATUS})

PLANS = Resource("bc_plans", "İş Sürekliliği Planları", {
    "code": "TEXT NOT NULL UNIQUE", "title": "TEXT NOT NULL", "plan_type": "TEXT NOT NULL DEFAULT 'bcp'",
    "company_id": fk("companies", False), "owner": "TEXT NOT NULL", "status": "TEXT NOT NULL DEFAULT 'draft'",
    "version": "TEXT NOT NULL DEFAULT '1.0'", "scope": "TEXT", "activation_criteria": "TEXT", "strategy": "TEXT",
    "team": "TEXT", "communication": "TEXT", "document_id": fk("documents", False), "prepared_by": "TEXT",
    "approved_by": "TEXT", "approved_at": "TIMESTAMP", "review_date": "DATE", "last_reviewed_at": "TIMESTAMP",
    "last_reviewed_by": "TEXT", "return_note": "TEXT", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, write="manage", code_prefix="BSP", search=("code", "title", "owner"),
    readonly=("status", "prepared_by", "approved_by", "approved_at", "review_date", "last_reviewed_at",
              "last_reviewed_by", "return_note"),
    enums={"plan_type": ("bcp", "drp", "crisis", "communication", "pandemic"),
           "status": ("draft", "in_review", "approved", "retired")})

PLAN_BIAS = Resource("bc_plan_bias", "Planın Kapsadığı BİA'lar", {
    "plan_id": fk("bc_plans", cascade=True), "bia_id": fk("bias", cascade=True)},
    module=M, unique=(("plan_id", "bia_id"),), api=("list",), search=())

PLAN_APPS = Resource("bc_plan_applications", "Planda Kurtarılacak Uygulamalar", {
    "plan_id": fk("bc_plans", cascade=True), "ci_id": fk("cmdb_cis"), "recovery_order": "INTEGER NOT NULL DEFAULT 1",
    "target_rto_hours": "REAL", "note": "TEXT", "status": "TEXT NOT NULL DEFAULT 'active'"},
    module=M, unique=(("plan_id", "ci_id"),), write="manage", search=("note",), enums={"status": LINK_STATUS})

STEPS = Resource("bc_plan_steps", "Plan Adımları", {
    "plan_id": fk("bc_plans", cascade=True), "phase": "TEXT NOT NULL DEFAULT 'response'",
    "position": "INTEGER NOT NULL DEFAULT 1", "action": "TEXT NOT NULL", "responsible": "TEXT",
    "target_minutes": "INTEGER", "status": "TEXT NOT NULL DEFAULT 'active'"},
    module=M, write="manage", search=("action", "responsible"),
    enums={"phase": ("activation", "response", "recovery", "resumption"), "status": LINK_STATUS})

# BCM-AN-18 (K-069): ISO 22301 8.3 strateji ve çözüm seçenekleri; seçim ve ret gerekçelidir
STRATEGIES = Resource("bc_strategies", "Strateji Seçenekleri", {
    "plan_id": fk("bc_plans", cascade=True), "bia_id": fk("bias", False), "title": "TEXT NOT NULL",
    "strategy_type": "TEXT NOT NULL DEFAULT 'other'", "description": "TEXT", "recovery_hours": "REAL",
    "estimated_cost": "DECIMAL", "resource_needs": "TEXT", "decision": "TEXT NOT NULL DEFAULT 'proposed'",
    "rationale": "TEXT", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, write="manage", search=("title", "description"),
    enums={"strategy_type": ("alternate_site", "remote_work", "manual_workaround", "redundancy", "backup_restore",
                             "alternate_supplier", "insurance", "other"),
           "decision": ("proposed", "selected", "rejected")})

# BCM-AN-22 (K-069): dönemlik tatbikat programı (ISO 22301 8.5); kapsaması program bağlamında hesaplanır
PROGRAMS = Resource("bc_exercise_programs", "Tatbikat Programları", {
    "code": "TEXT NOT NULL UNIQUE", "title": "TEXT NOT NULL", "period_start": "DATE NOT NULL",
    "period_end": "DATE NOT NULL", "owner": "TEXT NOT NULL", "status": "TEXT NOT NULL DEFAULT 'draft'",
    "objectives": "TEXT", "min_types": "INTEGER", "note": "TEXT", "created_at": "TIMESTAMP NOT NULL",
    "updated_at": "TIMESTAMP"},
    module=M, write="manage", code_prefix="TAP", code_yearly=True, search=("code", "title"),
    enums={"status": ("draft", "active", "closed")})

EXERCISES = Resource("bc_exercises", "Tatbikatlar", {
    "code": "TEXT NOT NULL UNIQUE", "title": "TEXT NOT NULL", "exercise_type": "TEXT NOT NULL DEFAULT 'tabletop'",
    "plan_id": fk("bc_plans"), "scenario": "TEXT NOT NULL", "objectives": "TEXT", "planned_date": "DATE NOT NULL",
    "actual_date": "DATE", "status": "TEXT NOT NULL DEFAULT 'planned'", "facilitator": "TEXT", "participants": "TEXT",
    "target_recovery_minutes": "INTEGER", "achieved_recovery_minutes": "INTEGER", "outcome": "TEXT",
    "lessons_learned": "TEXT", "report": "TEXT", "program_id": fk("bc_exercise_programs", False),
    "cancel_reason": "TEXT", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, write="manage", code_prefix="TAT", code_yearly=True, search=("code", "title", "scenario"),
    enums={"exercise_type": ("tabletop", "walkthrough", "simulation", "functional", "full_scale", "call_tree",
                             "real_incident"),
           "status": ("planned", "completed", "cancelled"),
           "outcome": ("successful", "partially_successful", "failed")})

EXERCISE_FINDINGS = Resource("bc_exercise_findings", "Tatbikat Bulguları", {
    "exercise_id": fk("bc_exercises", cascade=True), "finding_id": fk("findings")},
    module=M, unique=(("exercise_id", "finding_id"),), api=("list",), search=())

# BCM-AN-25 (K-069): katılımcı ve yanıt (çağrı ağacı yanıt oranı ve süresi)
PARTICIPANTS = Resource("bc_exercise_participants", "Tatbikat Katılımcıları", {
    "exercise_id": fk("bc_exercises", cascade=True), "name": "TEXT NOT NULL", "team_role": "TEXT", "contact": "TEXT",
    "response": "TEXT NOT NULL DEFAULT 'pending'", "response_minutes": "INTEGER", "note": "TEXT"},
    module=M, write="manage", search=("name", "team_role"),
    enums={"response": ("pending", "responded", "no_response", "unreachable")})

# BCM-AN-02 (K-069): her onayda içeriğin değiştirilemez görüntüsü (etki matrisi, bağımlılıklar, adımlar dahil)
VERSIONS = Resource("bcm_versions", "BİA ve Plan Sürümleri", {
    "object_type": "TEXT NOT NULL", "object_id": "INTEGER NOT NULL", "version": "TEXT NOT NULL",
    "approved_by": "TEXT", "approved_at": "TIMESTAMP NOT NULL", "content_json": "TEXT NOT NULL",
    "created_at": "TIMESTAMP NOT NULL"},
    module=M, api=("list", "get"), immutable=True, search=("version",), indexes=(("object_type", "object_id"),),
    enums={"object_type": ("bias", "bc_plans")})


# ------------------------------------------------------------------ kurallar

def _hours(value, label):
    if value is not None and (not isinstance(value, (int, float)) or value < 0):
        raise crud.Invalid(f"{label} sıfır veya pozitif saat olmalı")


def _bia_lock(status, part="içeriği"):
    """BİA kilidi: taslak dışındaki her durumda içerik ve alt kayıtlar değişmez (BCM-AN-01, K-069)."""
    if status == "in_review":
        raise crud.Conflict(f"Onaydaki BİA'nın {part} değiştirilmez; değişiklik gerekiyorsa onaylayan iade eder")
    if status == "superseded":
        raise crud.Conflict("Yerini yeni BİA'ya bırakmış BİA geçmiş kayıttır; değiştirilmez")
    if status in ("approved", "archived"):
        raise crud.Conflict(f"Onaylı BİA'nın {part} değiştirilmez; önce revizyona alın")


def _bia_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    if current is not None:
        _bia_lock(current["status"])
    _hours(merged.get("rto_hours"), "RTO")
    _hours(merged.get("rpo_hours"), "RPO")
    mtpd = merged.get("mtpd_hours")
    if mtpd is not None and merged.get("rto_hours") is not None and merged["rto_hours"] > mtpd:
        raise crud.Invalid(f"RTO ({merged['rto_hours']} saat) MTPD'den ({mtpd} saat) büyük olamaz")
    if current is None:
        data["prepared_by"] = principal.username if principal else "system"
        if not merged.get("company_id"):
            from .core import default_company
            data["company_id"] = default_company(db)


def _iso(value):
    try:
        date.fromisoformat(str(value)[:10])
    except ValueError:
        raise crud.Invalid("Tarih YYYY-AA-GG olmalı") from None


def _fixed_parent(data, current, key, label):
    """BCM-AN-07/17: bağ ve satırın üst kaydı değişmez (eski kaydın kilidi aşılmasın)."""
    if current is not None and key in data and data[key] != current[key]:
        raise crud.Invalid(f"{key}: {label} değiştirilmez; yanlış satırı kaldırıp doğru kayda yeniden ekleyin")


def _no_duplicate(db, res, data, current, parent, key, label):
    """Tekil bağ yeniden eklenmez; kaldırılmış bağ "Geri al" ile döner (BCM-AN-07, K-069)."""
    if current is None and data.get(key) is not None:
        row = one(db, f"SELECT status FROM {res.table} WHERE {parent}=? AND {key}=?", (data.get(parent), data[key]))
        if row:
            raise crud.Invalid(f"{key}: {label} zaten bağlı" + (
                "; kaldırılmış satırı listedeki \"Geri al\" ile geri alın" if row["status"] == "removed" else ""))


def _child_of_bia(db, data, current, principal):
    _fixed_parent(data, current, "bia_id", "bağın BİA'sı")
    bia = crud.get(db, BIAS, data.get("bia_id") or current["bia_id"])
    _bia_lock(bia["status"], "bağımlılıkları")
    if "required_rto_hours" in data:
        _hours(data["required_rto_hours"], "Gereken RTO")


def _bia_app_rules(db, data, current, principal):
    _child_of_bia(db, data, current, principal)
    _no_duplicate(db, BIA_APPS, data, current, "bia_id", "ci_id", "Bu uygulama BİA'ya")


def _bia_risk_rules(db, data, current, principal):
    _child_of_bia(db, data, current, principal)
    _no_duplicate(db, BIA_RISKS, data, current, "bia_id", "risk_id", "Bu risk BİA'ya")


def _bia_supplier_rules(db, data, current, principal):
    """BCM-AN-37/38 (K-069): angajman seçilen tedarikçinin olmalı; tedarikçinin kurtarma taahhüdü saat cinsindendir."""
    _child_of_bia(db, data, current, principal)
    _no_duplicate(db, BIA_SUPPLIERS, data, current, "bia_id", "supplier_id", "Bu tedarikçi BİA'ya")
    merged = {**(current or {}), **data}
    _hours(merged.get("committed_rto_hours"), "Tedarikçinin RTO taahhüdü")
    if merged.get("engagement_id") and ("engagement_id" in data or "supplier_id" in data):
        engagement = one(db, "SELECT supplier_id FROM tdr_engagements WHERE id=?", (merged["engagement_id"],))
        if not engagement or engagement["supplier_id"] != merged.get("supplier_id"):
            raise crud.Invalid("engagement_id: Seçilen angajman bu tedarikçiye ait değil")


def _bia_resource_rules(db, data, current, principal):
    """BCM-AN-06 (K-069): kaynak gereksinimi; hayati kayıt veri kataloğundaki tabloya bağlanabilir."""
    _child_of_bia(db, data, current, principal)
    merged = {**(current or {}), **data}
    _hours(merged.get("needed_within_hours"), "Gerektiği süre")
    if merged.get("quantity") is not None and merged["quantity"] < 0:
        raise crud.Invalid("quantity: miktar negatif olamaz")
    if data.get("data_table_id") is not None:
        if "id" not in db.columns("tdr_data_tables"):
            raise crud.Invalid("data_table_id: veri kataloğu (veri yönetişimi modülü) kapalı; tablo bağlanamaz")
        if not one(db, "SELECT id FROM tdr_data_tables WHERE id=?", (data["data_table_id"],)):
            raise crud.Invalid("data_table_id: veri kataloğunda tablo bulunamadı")


def _plan_lock(status, part="adımları ve uygulamaları"):
    if status == "retired":
        raise crud.Conflict(f"Yürürlükten kalkmış planın {part} değiştirilmez")
    if status == "in_review":
        raise crud.Conflict(f"Onaydaki planın {part} değiştirilmez; değişiklik gerekiyorsa onaylayan iade eder")
    if status == "approved":
        raise crud.Conflict(f"Onaylı planın {part} değiştirilmez; önce revizyona alın")


def _plan_rules(db, data, current, principal):
    if current is not None and current["status"] == "retired":
        raise crud.Conflict("Yürürlükten kalkmış plan değiştirilmez")                       # BCM-AN-15 (K-056)
    if current is not None and current["status"] == "in_review":
        raise crud.Conflict("Onaydaki plan değiştirilmez; değişiklik gerekiyorsa onaylayan iade eder")   # K-069
    if current is not None and current["status"] == "approved" and set(data) - {"document_id"}:
        raise crud.Conflict("Onaylı planda yalnızca bağlı doküman değişir; içerik için revizyona alın, gözden geçirme "
                            "tarihi için \"Gözden geçirildi\" işlemini kullanın")
    if current is None:
        data["prepared_by"] = principal.username if principal else "system"
        if not data.get("company_id"):
            from .core import default_company
            data["company_id"] = default_company(db)


def _plan_child(db, data, current, principal):
    _fixed_parent(data, current, "plan_id", "satırın planı")
    _plan_lock(crud.get(db, PLANS, data.get("plan_id") or current["plan_id"])["status"])
    if data.get("target_minutes") is not None and data["target_minutes"] < 0:
        raise crud.Invalid("Hedef süre negatif olamaz")


def _restoring(data, current):
    return current is not None and current["status"] == "removed" and data.get("status") == "active"


def _step_rules(db, data, current, principal):
    _plan_child(db, data, current, principal)
    merged = {**(current or {}), **data}
    if merged.get("position") is not None and merged["position"] < 1:
        raise crud.Invalid("position: sıra 1 veya büyük olmalı")
    if _restoring(data, current) and "position" not in data:       # geri alınan adım aşamasının sonuna eklenir
        last = one(db, "SELECT MAX(position) AS n FROM tdr_bc_plan_steps WHERE plan_id=? AND phase=? AND status='active'",
                   (merged["plan_id"], merged["phase"]))
        data["position"] = int((last or {}).get("n") or 0) + 1


def _plan_app_rules(db, data, current, principal):
    """BCM-AN-16 (K-069): hedef RTO negatif olamaz; kurtarma sırası 1'den başlar ve etkin satırlarda tekrar etmez."""
    _plan_child(db, data, current, principal)
    _no_duplicate(db, PLAN_APPS, data, current, "plan_id", "ci_id", "Bu uygulama plana")
    merged = {**(current or {}), **data}
    _hours(merged.get("target_rto_hours"), "Hedef RTO")
    if _restoring(data, current) and "recovery_order" not in data:  # geri alınan uygulama sıranın sonuna eklenir
        last = one(db, "SELECT MAX(recovery_order) AS n FROM tdr_bc_plan_applications WHERE plan_id=? AND status='active'",
                   (merged["plan_id"],))
        data["recovery_order"] = merged["recovery_order"] = int((last or {}).get("n") or 0) + 1
    order = merged.get("recovery_order")
    if order is None or order < 1:
        raise crud.Invalid("recovery_order: kurtarma sırası 1 veya büyük olmalı")
    if merged.get("status", "active") == "active" and (current is None or {"recovery_order", "status"} & set(data)):
        if one(db, "SELECT 1 AS x FROM tdr_bc_plan_applications WHERE plan_id=? AND recovery_order=? AND status='active' "
                   "AND id<>?", (merged["plan_id"], order, current["id"] if current else 0)):
            raise crud.Invalid("recovery_order: bu kurtarma sırası planda başka bir uygulamada; sırayı listedeki "
                               "yukarı / aşağı düğmeleriyle değiştirin")


def renumber(db, plan_id, kind, phase=None):
    """Kaldırma ve geri almadan sonra etkin satırlar 1'den başlayarak yeniden numaralanır (BCM-AN-17)."""
    if kind == "steps":
        items = rows(db, "SELECT id, position AS n FROM tdr_bc_plan_steps WHERE plan_id=? AND phase=? AND status='active' "
                         "ORDER BY position, id", (plan_id, phase))
        sql = "UPDATE tdr_bc_plan_steps SET position=? WHERE id=?"
    else:
        items = rows(db, "SELECT id, recovery_order AS n FROM tdr_bc_plan_applications WHERE plan_id=? AND "
                         "status='active' ORDER BY recovery_order, id", (plan_id,))
        sql = "UPDATE tdr_bc_plan_applications SET recovery_order=? WHERE id=?"
    for number, item in enumerate(items, 1):
        if item["n"] != number:
            db.execute(sql, (number, item["id"]))


def _step_saved(db, record_id, data, current, principal):
    if "status" in data and data["status"] != current["status"]:
        renumber(db, current["plan_id"], "steps", current["phase"])


def _plan_app_saved(db, record_id, data, current, principal):
    if "status" in data and data["status"] != current["status"]:
        renumber(db, current["plan_id"], "applications")


def _strategy_rules(db, data, current, principal):
    """BCM-AN-18 (K-069): strateji seçeneği taslak planda değişir; seçim ve ret gerekçe ister."""
    _fixed_parent(data, current, "plan_id", "seçeneğin planı")
    plan = crud.get(db, PLANS, data.get("plan_id") or current["plan_id"])
    _plan_lock(plan["status"], "strateji seçenekleri")
    merged = {**(current or {}), **data}
    _hours(merged.get("recovery_hours"), "Kurtarma süresi")
    if merged.get("estimated_cost") is not None and merged["estimated_cost"] < 0:
        raise crud.Invalid("estimated_cost: tahmini maliyet negatif olamaz")
    if merged.get("decision") in ("selected", "rejected") and len(str(merged.get("rationale") or "").strip()) < 10:
        raise crud.Invalid("rationale: seçilen veya reddedilen seçenek için gerekçe yazın (en az 10 karakter)")
    if merged.get("bia_id") and "bia_id" in data and not one(
            db, "SELECT 1 AS x FROM tdr_bc_plan_bias WHERE plan_id=? AND bia_id=?", (plan["id"], merged["bia_id"])):
        raise crud.Invalid("bia_id: seçenek yalnızca planın kapsadığı bir BİA'ya bağlanır")


def review_due(db, start=None):
    """Sonraki gözden geçirme tarihi: bugün (veya start) + `bcm.review_months` ay (K-056)."""
    from .core import add_months
    return add_months(start or date.today(), int(policy(db, "bcm.review_months", 12))).isoformat()


def _is_person(db, principal, value):
    """Kişi alanı oturumdaki kullanıcı mı: kullanıcı adı ya da tek bir etkin kullanıcıya çevrilen eski görünen ad
    (K-050 (3), BCM-AN-04). Görev ayrılığında temkinli tarafta kalır."""
    from .. import people
    return bool(value) and principal is not None and (value == principal.username or
                                                       people.lookup(db, value)[0] == principal.username)


def current_bia(db, bia_id):
    """Yerini başka BİA'ya bırakmış BİA'nın geçerli halefi (BCM-AN-10, K-069); zincir izlenir."""
    seen = set()
    while bia_id and bia_id not in seen:
        seen.add(bia_id)
        row = one(db, "SELECT id, status, superseded_by FROM tdr_bias WHERE id=?", (bia_id,))
        if not row or row["status"] != "superseded" or not row["superseded_by"]:
            return bia_id
        bia_id = row["superseded_by"]
    return bia_id


def plan_target_minutes(db, plan_id):
    """Planın kapsadığı süreçlerin en kısa hedef kurtarma süresi (RTO, dakika); tanımlı değilse None. Kapsamdaki BİA
    yerini yenisine bıraktıysa geçerli BİA'nın RTO'su kullanılır (BCM-AN-10)."""
    ids = {current_bia(db, r["bia_id"]) for r in rows(db, "SELECT bia_id FROM tdr_bc_plan_bias WHERE plan_id=?",
                                                       (plan_id,))}
    values = [r["rto_hours"] for r in (rows(db, f"SELECT rto_hours FROM tdr_bias WHERE id IN ({','.join('?' * len(ids))})",
                                            sorted(ids)) if ids else []) if r["rto_hours"] is not None]
    return int(min(values) * 60) if values else None


def _exercise_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    for key in ("planned_date", "actual_date"):
        if merged.get(key):
            _iso(merged[key])
    if current is not None and current["status"] in ("completed", "cancelled") and \
            set(data) - {"report", "lessons_learned"}:
        raise crud.Conflict("Tamamlanmış veya iptal edilmiş tatbikat değiştirilmez")
    # BCM-AN-22 (K-069): tatbikat onaylı plana açılır; gerçek olay kaydı kriz kapanışında sistemce açılır
    if (current is None or "plan_id" in data) and merged.get("exercise_type") != "real_incident":
        plan = one(db, "SELECT status FROM tdr_bc_plans WHERE id=?", (merged.get("plan_id"),))
        if plan and plan["status"] != "approved":
            raise crud.Invalid("plan_id: tatbikat yalnızca onaylı plana açılır (ISO 22301 8.5); planı önce onaylatın")
    if merged.get("program_id") and ({"program_id", "planned_date"} & set(data)):
        program = one(db, "SELECT status, period_start, period_end FROM tdr_bc_exercise_programs WHERE id=?",
                      (merged["program_id"],))
        if program and program["status"] == "closed" and "program_id" in data:
            raise crud.Invalid("program_id: kapanmış programa tatbikat eklenmez")
        if program and not str(program["period_start"])[:10] <= str(merged.get("planned_date"))[:10] <= \
                str(program["period_end"])[:10]:
            raise crud.Invalid("planned_date: planlanan tarih programın dönemi içinde olmalı "
                               f"({str(program['period_start'])[:10]} – {str(program['period_end'])[:10]})")
    # BCM-AN-23 (K-069): iptal gerekçelidir; iptal edilen tatbikat panoda ve takvimde iz bırakır
    if merged.get("status") == "cancelled" and (current is None or current["status"] != "cancelled") \
            and len(str(merged.get("cancel_reason") or "").strip()) < 10:
        raise crud.Invalid("cancel_reason: iptal gerekçesi yazın (en az 10 karakter)")
    if current is None and merged.get("target_recovery_minutes") is None:
        target = plan_target_minutes(db, merged["plan_id"])
        if target is not None:
            # BCM-AN-20: türetilen hedef aşağıdaki "hedef aşıldıysa başarılı olamaz" kuralına da girer
            data["target_recovery_minutes"] = merged["target_recovery_minutes"] = target
    if merged.get("status") == "completed":
        if not merged.get("actual_date") or str(merged["actual_date"]) > date.today().isoformat():
            raise crud.Invalid("Tamamlanan tatbikatta gerçekleşen tarih gerekli ve gelecekte olamaz")
        if not merged.get("outcome") or not (merged.get("lessons_learned") or "").strip():
            raise crud.Invalid("Tamamlanan tatbikatta sonuç ve alınan dersler gerekli (ISO 22301 8.5)")
        target, achieved = merged.get("target_recovery_minutes"), merged.get("achieved_recovery_minutes")
        if target is not None and achieved is not None and achieved > target and merged["outcome"] == "successful":
            raise crud.Invalid("Gerçekleşen kurtarma süresi hedefi aştı; sonuç 'başarılı' olamaz")


def exercise_feedback(db, exercise_id):
    """BCM-AN-24 (K-069): başarılı olmayan tatbikat plan sahibine "plan gözden geçirilmeli" bildirimi üretir; plan
    İşlerim'de "Tatbikat sonrası gözden geçirilecek planlar" listesine düşer (gözden geçirme veya revizyonla çıkar)."""
    x = one(db, """SELECT x.id, x.code, x.title, x.outcome, x.lessons_learned, p.id AS plan_id, p.code AS plan_code,
        p.title AS plan_title, p.owner FROM tdr_bc_exercises x JOIN tdr_bc_plans p ON p.id=x.plan_id WHERE x.id=?""",
                (exercise_id,))
    if not x or x["outcome"] in (None, "successful"):
        return 0
    from .. import labels, notify, people
    user = people.lookup(db, x["owner"])[0]
    if not user:
        return 0
    return notify.enqueue(
        db, "bcm.exercise_feedback", f"Tatbikat sonrası plan gözden geçirilmeli: {x['plan_code']} {x['plan_title']}"[:300],
        f"{x['code']} {x['title']} tatbikatının sonucu: {labels.choice('bc_exercises', 'outcome', x['outcome'])}.\n\n"
        f"Alınan dersler:\n{x['lessons_learned'] or '—'}\n\nPlanı gözden geçirin; içerik değişecekse revizyona alın "
        "(ISO 22301 8.6).", users=[user], link=f"#/r/bc_plans/{x['plan_id']}", object_type="bc_plans",
        object_id=x["plan_id"], dedupe=f"tat:{x['id']}:geribildirim")


def _exercise_created(db, record_id, data, principal):
    if data.get("status") == "completed":
        exercise_feedback(db, record_id)


def _exercise_saved(db, record_id, data, current, principal):
    if data.get("status") == "completed" and current["status"] != "completed":
        exercise_feedback(db, record_id)


def _program_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    for key in ("period_start", "period_end"):
        _iso(merged[key])
    if str(merged["period_end"])[:10] < str(merged["period_start"])[:10]:
        raise crud.Invalid("period_end: dönem sonu başlangıçtan önce olamaz")
    if merged.get("min_types") is not None and not 1 <= merged["min_types"] <= len(EXERCISES.enums["exercise_type"]):
        raise crud.Invalid(f"min_types: en az tür sayısı 1–{len(EXERCISES.enums['exercise_type'])} arasında olmalı")
    if current is not None and current["status"] == "closed" and set(data) - {"note"}:
        raise crud.Conflict("Kapanmış tatbikat programı değiştirilmez (yalnızca not)")


def _participant_rules(db, data, current, principal):
    """BCM-AN-25 (K-069): katılımcı ve yanıt tatbikat sonuçlanmadan kaydedilir; sonra kilitlidir."""
    _fixed_parent(data, current, "exercise_id", "katılımcının tatbikatı")
    exercise = crud.get(db, EXERCISES, data.get("exercise_id") or current["exercise_id"])
    if exercise["status"] != "planned":
        raise crud.Conflict("Tamamlanmış veya iptal edilmiş tatbikatın katılımcıları değiştirilmez")
    merged = {**(current or {}), **data}
    minutes = merged.get("response_minutes")
    if minutes is not None and (minutes < 0 or merged.get("response") != "responded"):
        raise crud.Invalid("response_minutes: yanıt süresi yalnızca yanıt veren katılımcıda girilir ve negatif olamaz")


def _bia_child_scope(db, record):
    return {(one(db, "SELECT org_unit_id FROM tdr_bias WHERE id=?", (record.get("bia_id"),)) or {}).get("org_unit_id")}


BIAS.before_save = _bia_rules
BIAS.scope = lambda db, record: {record.get("org_unit_id")}
BIA_APPS.before_save = _bia_app_rules
BIA_SUPPLIERS.before_save = _bia_supplier_rules
BIA_RISKS.before_save = _bia_risk_rules
BIA_RESOURCES.before_save = _bia_resource_rules
for _res in (BIA_APPS, BIA_SUPPLIERS, BIA_RISKS, BIA_RESOURCES):
    _res.scope = _bia_child_scope
firms.require_supplier(BIA_SUPPLIERS, "BİA tedarikçi bağımlılığı")          # K-044
PLANS.before_save = _plan_rules
STEPS.before_save = _step_rules
STEPS.after_update = _step_saved
PLAN_APPS.before_save = _plan_app_rules
PLAN_APPS.after_update = _plan_app_saved
STRATEGIES.before_save = _strategy_rules
PROGRAMS.before_save = _program_rules
EXERCISES.before_save = _exercise_rules
EXERCISES.after_insert = _exercise_created
EXERCISES.after_update = _exercise_saved
PARTICIPANTS.before_save = _participant_rules


# ------------------------------------------------------------------ BİA işlemleri

def derive(db, bia_id):
    """Etki matrisinden MTPD ve kritiklik."""
    intolerable = int(policy(db, "bcm.intolerable_level", 4))
    impacts = rows(db, "SELECT time_window, level FROM tdr_bia_impacts WHERE bia_id=?", (bia_id,))
    mtpd = None
    for window, hours in sorted(WINDOWS.items(), key=lambda x: x[1]):
        if any(i["time_window"] == window and i["level"] >= intolerable for i in impacts):
            mtpd = hours
            break
    bounds = policy(db, "bcm.criticality_hours", CRITICALITY)
    criticality = None if mtpd is None else "critical" if mtpd <= bounds["critical"] else "high" \
        if mtpd <= bounds["high"] else "medium" if mtpd <= bounds["medium"] else "low"
    if impacts and mtpd is None:
        criticality = "low"
    return mtpd, criticality


def set_impacts(c):
    bia = crud.get(c.db, BIAS, c.params["id"])
    authz.check(c.principal, BIAS, "write")
    crud.check_scope(c.db, BIAS, c.principal, bia)
    _bia_lock(bia["status"], "etki matrisi")                                     # BCM-AN-01: Onayda da kilitli
    items = c.body.get("impacts")
    if not isinstance(items, list) or len(items) > len(WINDOWS) * len(IMPACT_CATEGORIES):
        raise crud.Invalid("impacts listesi gerekli")
    seen = set()
    for item in items:
        key = (item.get("category"), item.get("time_window"))
        if key[0] not in IMPACT_CATEGORIES or key[1] not in WINDOWS or key in seen:
            raise crud.Invalid("Geçersiz veya tekrarlanan etki satırı")
        if type(item.get("level")) is not int or not 1 <= item["level"] <= 5:
            raise crud.Invalid("Etki seviyesi 1–5 olmalı")
        seen.add(key)
    by_category = {}
    for item in items:
        by_category.setdefault(item["category"], []).append((WINDOWS[item["time_window"]], item["level"]))
    for category, points in by_category.items():
        ordered = [level for _, level in sorted(points)]
        if any(b < a for a, b in zip(ordered, ordered[1:])):
            raise crud.Invalid("Etki zamanla azalamaz: aynı kategoride sonraki zaman aralığı daha düşük olamaz")
    c.db.execute("DELETE FROM tdr_bia_impacts WHERE bia_id=?", (bia["id"],))
    for item in items:
        c.db.execute("INSERT INTO tdr_bia_impacts (bia_id, category, time_window, level, note) VALUES (?,?,?,?,?)",
                     (bia["id"], item["category"], item["time_window"], item["level"], (item.get("note") or "")[:500]))
    mtpd, criticality = derive(c.db, bia["id"])
    if mtpd is not None and bia["rto_hours"] is not None and bia["rto_hours"] > mtpd:
        raise crud.Invalid(f"Bu etkilerle MTPD {mtpd} saat; mevcut RTO ({bia['rto_hours']} saat) bunu aşıyor. "
                           "Önce RTO'yu düşürün")
    c.db.execute("UPDATE tdr_bias SET mtpd_hours=?, criticality=?, updated_at=? WHERE id=?",
                 (mtpd, criticality, utcnow(), bia["id"]))
    audit.log(c.db, c.principal, "UPDATE", BIAS.name, bia["id"], {"impacts": len(items), "mtpd_hours": mtpd})
    return bia_context_data(c.db, c.app, bia["id"], c.principal)


PLAN_FIELDS = {"scope": "kapsam", "activation_criteria": "devreye alma ölçütü", "strategy": "strateji ve çözüm",
               "team": "ekip ve roller", "communication": "iletişim", "document_id": "bağlı doküman",
               "selected_strategy": "seçilmiş strateji seçeneği"}
PLAN_REQUIRED = ["scope", "activation_criteria", "strategy", "team", "communication"]
PLAN_BIA_TYPES = ["bcp", "drp", "pandemic"]
FINDING_ROLES = ["ADMIN", "AUDITOR", "SUPPLIER_MANAGER"]


def plan_missing(db, plan):
    """BCM-AN-14 (K-069): ISO 22301 8.4 içeriği. Zorunlu alanlar `bcm.plan_required_fields`; en az bir etkin adım;
    `bcm.plan_bia_required_types` türündeki planda kapsamda en az bir onaylı BİA."""
    missing = []
    for key in policy(db, "bcm.plan_required_fields", PLAN_REQUIRED):
        if key == "selected_strategy":
            if not one(db, "SELECT 1 AS x FROM tdr_bc_strategies WHERE plan_id=? AND decision='selected' LIMIT 1",
                       (plan["id"],)):
                missing.append(PLAN_FIELDS[key])
        elif not str(plan.get(key) or "").strip():
            missing.append(PLAN_FIELDS.get(key, key))
    if not one(db, "SELECT 1 AS x FROM tdr_bc_plan_steps WHERE plan_id=? AND status='active' LIMIT 1", (plan["id"],)):
        missing.append("en az bir adım")
    if plan["plan_type"] in policy(db, "bcm.plan_bia_required_types", PLAN_BIA_TYPES) and not one(
            db, """SELECT 1 AS x FROM tdr_bc_plan_bias pb JOIN tdr_bias b ON b.id=pb.bia_id WHERE pb.plan_id=?
            AND b.status='approved' LIMIT 1""", (plan["id"],)):
        missing.append("kapsamda en az bir onaylı BİA")
    return missing


def _plan_ready(db, plan):
    missing = plan_missing(db, plan)
    if missing:
        raise crud.Invalid("Onaydan önce tamamlayın: " + ", ".join(missing))


def snapshot_content(db, res, record_id):
    """Onay anındaki içerik (BCM-AN-02): kayıt, etki matrisi ve etkin bağlar / adımlar."""
    record = crud.get(db, res, record_id)
    if res is BIAS:
        from .risks import shared_sql       # RSK-AN-56 (K-075): saklanan içerikte gizli şirket riski yer almaz
        vis, vp = shared_sql(db)
        return {"record": record,
                "impacts": rows(db, "SELECT category, time_window, level, note FROM tdr_bia_impacts WHERE bia_id=? "
                                    "ORDER BY category, time_window", (record_id,)),
                "applications": rows(db, """SELECT ci.code, ci.name, a.required_rto_hours, a.note FROM tdr_bia_applications a
                    JOIN tdr_cmdb_cis ci ON ci.id=a.ci_id WHERE a.bia_id=? AND a.status='active' ORDER BY ci.name""", (record_id,)),
                "suppliers": rows(db, """SELECT s.code, s.name, b.committed_rto_hours, b.alternative, b.note FROM tdr_bia_suppliers b
                    JOIN tdr_suppliers s ON s.id=b.supplier_id WHERE b.bia_id=? AND b.status='active' ORDER BY s.name""", (record_id,)),
                "risks": rows(db, f"""SELECT r.code, r.title, r.risk_level FROM tdr_bia_risks l JOIN tdr_supplier_risks r
                    ON r.id=l.risk_id WHERE l.bia_id=? AND l.status='active'{vis} ORDER BY r.code""", (record_id, *vp)),
                "resources": rows(db, """SELECT resource_type, name, quantity, needed_within_hours, data_table_id, note
                    FROM tdr_bia_resources WHERE bia_id=? AND status='active' ORDER BY resource_type, name""", (record_id,))}
    return {"record": record,
            "steps": rows(db, "SELECT phase, position, action, responsible, target_minutes FROM tdr_bc_plan_steps WHERE "
                              "plan_id=? AND status='active' ORDER BY phase, position", (record_id,)),
            "applications": rows(db, """SELECT ci.code, ci.name, a.recovery_order, a.target_rto_hours, a.note
                FROM tdr_bc_plan_applications a JOIN tdr_cmdb_cis ci ON ci.id=a.ci_id WHERE a.plan_id=? AND a.status='active'
                ORDER BY a.recovery_order""", (record_id,)),
            "bias": rows(db, """SELECT b.code, b.title, b.status, b.rto_hours, b.version FROM tdr_bc_plan_bias pb
                JOIN tdr_bias b ON b.id=pb.bia_id WHERE pb.plan_id=? ORDER BY b.code""", (record_id,)),
            "strategies": rows(db, "SELECT title, strategy_type, recovery_hours, estimated_cost, decision, rationale "
                                   "FROM tdr_bc_strategies WHERE plan_id=? ORDER BY id", (record_id,))}


def _snapshot(db, res, record_id, version, principal, now):
    import json
    db.execute("INSERT INTO tdr_bcm_versions (object_type, object_id, version, approved_by, approved_at, content_json, "
               "created_at) VALUES (?,?,?,?,?,?,?)",
               (res.name, record_id, str(version), principal.username, now,
                json.dumps(snapshot_content(db, res, record_id), default=str, ensure_ascii=False), now))


def _supersede(c, bia, now):
    """BCM-AN-10 (K-069): aynı süreç ve şirket için tek geçerli BİA. Yeni BİA onaylanınca öncekiler "Yerini aldı"
    durumuna geçer ve yeni BİA'ya bağlanır; geçmiş korunur. Kural `bcm.single_valid_bia` ile kapatılabilir."""
    if not policy(c.db, "bcm.single_valid_bia", True):
        return []
    older = rows(c.db, """SELECT id, code FROM tdr_bias WHERE process_id=? AND COALESCE(company_id, 0)=COALESCE(?, 0)
        AND status='approved' AND id<>? ORDER BY id""", (bia["process_id"], bia["company_id"], bia["id"]))
    for item in older:
        c.db.execute("UPDATE tdr_bias SET status='superseded', superseded_by=?, updated_at=? WHERE id=?",
                     (bia["id"], now, item["id"]))
        audit.log(c.db, c.principal, "SUPERSEDE", BIAS.name, item["id"], {"from": "approved", "to": "superseded",
                                                                          "superseded_by": bia["code"]})
    return [item["code"] for item in older]


def _approval_notice(db, res, record, action, principal, note, now):
    """BCM-AN-13 (K-069): onaya gönderilince onaylayıcılara, onay ve iadede hazırlayan ve sahibine bildirim."""
    from .. import notify, people
    kind = "BİA" if res is BIAS else "Süreklilik planı"
    authors = {people.lookup(db, record.get(k))[0] for k in ("prepared_by", "owner")} - {None}
    if action == "submit":
        users = [u for u in authz.role_holders(db, MANAGERS) if u not in authors | {principal.username}]
        subject = f"{kind} onay bekliyor: {record['code']} {record['title']}"
        body = (f"{principal.display_name or principal.username} kaydı onaya gönderdi. Onaylayın veya gerekçe yazarak "
                "iade edin; hazırlayan ve sahip kendi kaydını onaylayamaz (dört göz).")
    else:
        users = sorted(authors - {principal.username})
        subject = f"{kind} {'onaylandı' if action == 'approve' else 'iade edildi'}: {record['code']} {record['title']}"
        body = (f"Onaylayan: {principal.display_name or principal.username}." if action == "approve"
                else f"İade gerekçesi: {note}\n\nKaydı düzeltip yeniden onaya gönderin.")
    if users:
        notify.enqueue(db, "bcm.approval", subject[:300], body, users=users, link=f"#/r/{res.name}/{record['id']}",
                       object_type=res.name, object_id=record["id"], dedupe=f"bcm:{res.name}:{record['id']}:{action}:{now}")


def transition(c):
    """BİA ve plan onay akışı: submit (onaya gönder), approve (dört göz), return (gerekçeyle iade), revise (revizyona
    al), archive, review (gözden geçirildi; K-056). Onayda içerik görüntüsü saklanır (K-069)."""
    res = BIAS if c.path_kind == "bias" else PLANS
    record = crud.get(c.db, res, c.params["id"])
    action = c.body.get("action")
    if action == "review":
        return review(c, res, record)
    now = utcnow()
    authz.check(c.principal, res, "write")
    if res is BIAS:
        crud.check_scope(c.db, BIAS, c.principal, record)
    status = record["status"]
    note = str(c.body.get("note") or "").strip()
    if action == "submit" and status == "draft":
        if res is BIAS:
            missing = [label for key, label in (("rto_hours", "RTO"), ("rpo_hours", "RPO")) if record.get(key) is None]
            if not one(c.db, "SELECT 1 AS x FROM tdr_bia_impacts WHERE bia_id=? LIMIT 1", (record["id"],)):
                missing.append("etki matrisi")
            if missing:
                raise crud.Invalid("Göndermeden önce tamamlayın: " + ", ".join(missing))
        else:
            _plan_ready(c.db, record)                                            # BCM-AN-14
        new = {"status": "in_review"}
    elif action in ("approve", "return") and status == "in_review":
        if c.principal.role not in MANAGERS:
            raise crud.Forbidden("Onay ve iadeyi Yönetici veya Tedarikçi Yöneticisi yapar")
        if any(_is_person(c.db, c.principal, record.get(k)) for k in ("prepared_by", "owner")):     # BCM-AN-04
            raise crud.Forbidden("Hazırlayan veya sahibi kendi kaydını onaylayamaz veya iade edemez (dört göz)")
        if action == "return":                                                   # BCM-AN-01, K-069
            if len(note) < 10:
                raise crud.Invalid("İade gerekçesi yazın (en az 10 karakter): neyin düzeltilmesi gerekiyor")
            new = {"status": "draft", "return_note": note[:2000]}
        else:
            if res is PLANS:
                _plan_ready(c.db, record)
            # BCM-AN-03: tarih her onayda yeniden hesaplanır; erken revizyon da gözden geçirmeyi ileri alır
            new = {"status": "approved", "approved_by": c.principal.username, "approved_at": now,
                   "review_date": review_due(c.db), "return_note": None}
            if res is BIAS:
                new["version"] = int(record.get("version") or 0) + 1
    elif action == "revise" and status == "approved":
        new = {"status": "draft", "approved_by": None, "approved_at": None}
        if res is PLANS:
            major, _, minor = str(record.get("version") or "1.0").partition(".")
            new["version"] = f"{major}.{int(minor or 0) + 1}" if minor.isdigit() or not minor else f"{major}.1"
    elif action == "archive" and status not in (("archived", "superseded") if res is BIAS else ("retired",)):
        authz.require(c.principal, "manage")
        new = {"status": "archived" if res is BIAS else "retired"}
    else:
        raise crud.Conflict("Bu durumda bu işlem yapılamaz")
    sets = ", ".join(f"{k}=?" for k in new)
    c.db.execute(f"UPDATE {res.table} SET {sets}, updated_at=? WHERE id=?", (*new.values(), now, record["id"]))
    details = {"from": status, "to": new["status"]}
    if action == "approve":
        version = new.get("version", record.get("version"))
        _snapshot(c.db, res, record["id"], version, c.principal, now)            # BCM-AN-02
        details["version"] = version
        if res is BIAS:
            details["superseded"] = _supersede(c, record, now)                   # BCM-AN-10
    audit.log(c.db, c.principal, action.upper(), res.name, record["id"], details,
              description=note[:2000] if action == "return" else None)
    if action in ("submit", "approve", "return"):
        _approval_notice(c.db, res, record, action, c.principal, note, now)
    return crud.get(c.db, res, record["id"])


def review(c, res, record):
    """Gözden geçirildi (K-056, BCM-AN-03/15): onaylı içerik hâlâ geçerli; sonraki tarih `bcm.review_months` kadar
    ileri alınır. Kaydın sahibi (en az Yazma seviyesi) veya yönetim seviyesi yapar; not zorunlu ve denetim izine girer.
    İçerik değişecekse kayıt revizyona alınır."""
    authz.require_human(c.principal)
    authz.check(c.principal, res, "read")
    if record["status"] != "approved":
        raise crud.Conflict("Yalnızca onaylı kayıt gözden geçirilir; taslak kayıt onayla güncellenir")
    if _is_person(c.db, c.principal, record.get("owner")):
        authz.require(c.principal, "write")                   # atanan kişi işlemi en az Yazma seviyesi (K-046)
    else:
        authz.require(c.principal, "manage")
    note = str((c.body or {}).get("note") or "").strip()
    if len(note) < 10:
        raise crud.Invalid("Gözden geçirme notu gerekli (en az 10 karakter): neye bakıldı, içerik hâlâ geçerli mi")
    now, nxt = utcnow(), review_due(c.db)
    c.db.execute(f"UPDATE {res.table} SET review_date=?, last_reviewed_at=?, last_reviewed_by=?, updated_at=? WHERE id=?",
                 (nxt, now, c.principal.username, now, record["id"]))
    audit.log(c.db, c.principal, "REVIEW", res.name, record["id"],
              {"önceki": {"review_date": record["review_date"]}, "yeni": {"review_date": nxt}}, description=note[:2000])
    return crud.get(c.db, res, record["id"])


def _routed(kind, fn):
    def handler(c):
        c.path_kind = kind
        return fn(c)
    return handler


def _versions(db, res, record_id):
    return rows(db, "SELECT id, version, approved_by, approved_at FROM tdr_bcm_versions WHERE object_type=? AND "
                    "object_id=? ORDER BY id DESC", (res.name, record_id))


def _h(value):
    return "—" if value is None else f"{float(value):g}".replace(".", ",") + " saat"


def bia_context_data(db, app, bia_id, principal=None):
    bia = crud.get(db, BIAS, bia_id)
    bia["impacts"] = rows(db, "SELECT category, time_window, level, note FROM tdr_bia_impacts WHERE bia_id=?", (bia_id,))
    bia["windows"] = [{"key": k, "hours": v} for k, v in WINDOWS.items()]
    bia["intolerable_level"] = int(policy(db, "bcm.intolerable_level", 4))
    bia["applications"] = rows(db, """SELECT a.id AS link_id, a.required_rto_hours, a.note, ci.id, ci.code, ci.name,
        ci.ci_class, ci.environment, ci.business_criticality, ci.backup_interval_hours, ci.supplier_id,
        (SELECT COUNT(*) FROM tdr_ci_exposures e WHERE e.ci_id=ci.id AND e.status='open') AS open_exposures
        FROM tdr_bia_applications a JOIN tdr_cmdb_cis ci ON ci.id=a.ci_id WHERE a.bia_id=? AND a.status='active'
        ORDER BY ci.name""", (bia_id,))
    for app_row in bia["applications"]:
        app_row["exposures"] = rows(db, "SELECT rule, detail FROM tdr_ci_exposures WHERE ci_id=? AND status='open'",
                                    (app_row["id"],))
    from .risks import visible_sql                     # RSK-AN-56 (K-075): sayılar ve listeler görünen risklerden
    vis, vp = visible_sql(db, principal)
    bia["suppliers"] = rows(db, f"""SELECT b.id AS link_id, b.note, b.committed_rto_hours, b.alternative, b.engagement_id,
        e.code AS engagement_code, s.id, s.code, s.name, s.tier, s.status, (SELECT COUNT(*) FROM tdr_supplier_risks r
        WHERE r.supplier_id=s.id AND r.status IN ('open','in_treatment'){vis}) AS open_risks FROM tdr_bia_suppliers b
        JOIN tdr_suppliers s ON s.id=b.supplier_id LEFT JOIN tdr_engagements e ON e.id=b.engagement_id
        WHERE b.bia_id=? AND b.status='active' ORDER BY s.name""", (*vp, bia_id))
    # BCM-AN-39 (K-069): uygulamanın "Destek veren tedarikçi"si üzerinden dolaylı bağımlılık
    direct = {s["id"] for s in bia["suppliers"]}
    indirect = {}
    for app_row in bia["applications"]:
        if app_row["supplier_id"] and app_row["supplier_id"] not in direct:
            indirect.setdefault(app_row["supplier_id"], []).append(app_row["name"])
    bia["indirect_suppliers"] = [{**s, "via": indirect[s["id"]]} for s in rows(db, f"""SELECT s.id, s.code, s.name, s.tier,
        s.status, (SELECT COUNT(*) FROM tdr_supplier_risks r WHERE r.supplier_id=s.id AND r.status IN ('open','in_treatment'){vis})
        AS open_risks FROM tdr_suppliers s WHERE s.id IN ({','.join('?' * len(indirect)) or 'NULL'}) ORDER BY s.name""",
        (*vp, *sorted(indirect)))]
    bia["risks"] = rows(db, f"""SELECT l.id AS link_id, r.id, r.code, r.title, r.risk_level, r.status FROM tdr_bia_risks l
        JOIN tdr_supplier_risks r ON r.id=l.risk_id WHERE l.bia_id=? AND l.status='active'{vis} ORDER BY r.code""",
                        (bia_id, *vp))
    bia["resources"] = rows(db, "SELECT * FROM tdr_bia_resources WHERE bia_id=? AND status='active' "
                                "ORDER BY resource_type, name", (bia_id,))
    catalog = "id" in db.columns("tdr_data_tables")
    for item in bia["resources"]:
        table = one(db, "SELECT id, name FROM tdr_data_tables WHERE id=?", (item["data_table_id"],)) \
            if catalog and item["data_table_id"] else None
        item["data_table_name"] = table["name"] if table else None
    bia["removed"] = {
        "applications": rows(db, """SELECT a.id AS link_id, ci.id, ci.code, ci.name FROM tdr_bia_applications a
            JOIN tdr_cmdb_cis ci ON ci.id=a.ci_id WHERE a.bia_id=? AND a.status='removed' ORDER BY ci.name""", (bia_id,)),
        "suppliers": rows(db, """SELECT b.id AS link_id, s.id, s.code, s.name FROM tdr_bia_suppliers b
            JOIN tdr_suppliers s ON s.id=b.supplier_id WHERE b.bia_id=? AND b.status='removed' ORDER BY s.name""", (bia_id,)),
        "risks": rows(db, f"""SELECT l.id AS link_id, r.id, r.code, r.title FROM tdr_bia_risks l
            JOIN tdr_supplier_risks r ON r.id=l.risk_id WHERE l.bia_id=? AND l.status='removed'{vis} ORDER BY r.code""",
                      (bia_id, *vp)),
        "resources": rows(db, "SELECT id AS link_id, id, name, resource_type FROM tdr_bia_resources WHERE bia_id=? "
                              "AND status='removed' ORDER BY name", (bia_id,))}
    bia["plans"] = rows(db, """SELECT p.id, p.code, p.title, p.plan_type, p.status, (SELECT MAX(x.actual_date) FROM
        tdr_bc_exercises x WHERE x.plan_id=p.id AND x.status='completed') AS last_exercise FROM tdr_bc_plans p
        JOIN tdr_bc_plan_bias pb ON pb.plan_id=p.id WHERE pb.bia_id=? ORDER BY p.code""", (bia_id,))
    bia["versions"] = _versions(db, BIAS, bia_id)
    bia["successor"] = one(db, "SELECT id, code, title, status FROM tdr_bias WHERE id=?", (bia["superseded_by"],)) \
        if bia["superseded_by"] else None
    bia["predecessors"] = rows(db, "SELECT id, code, title, approved_at FROM tdr_bias WHERE superseded_by=? ORDER BY id",
                               (bia_id,))
    bia["gaps"] = _bia_gaps(bia)
    return bia


def _bia_gaps(bia):
    """BİA açıkları (BCM-AN-05/08/38/39, K-069): Özet sekmesinde "Açıklar" bölümü olarak toplu gösterilir."""
    gaps, rto, rpo = [], bia["rto_hours"], bia["rpo_hours"]
    for a in bia["applications"]:
        if a["open_exposures"]:
            gaps.append(f"{a['name']}: {a['open_exposures']} açık CI riski (destek bitişi / yama)")
        if rto is not None and a["required_rto_hours"] is not None and a["required_rto_hours"] > rto:
            gaps.append(f"{a['name']}: gereken RTO ({_h(a['required_rto_hours'])}) BİA RTO'sundan ({_h(rto)}) uzun; "
                        "süreç hedef sürede kurtarılamaz")
        if rpo is not None:
            if a["backup_interval_hours"] is None:
                gaps.append(f"{a['name']}: CMDB'de yedekleme aralığı tanımlı değil; RPO ({_h(rpo)}) doğrulanamıyor")
            elif a["backup_interval_hours"] > rpo:
                gaps.append(f"{a['name']}: yedekleme aralığı ({_h(a['backup_interval_hours'])}) RPO'dan ({_h(rpo)}) "
                            "uzun; kabul edilebilir veri kaybı aşılır")
    for s in bia["suppliers"]:
        if s["open_risks"]:
            gaps.append(f"{s['name']}: {s['open_risks']} açık tedarikçi riski")
        if rto is not None and s["committed_rto_hours"] is not None and s["committed_rto_hours"] > rto:
            gaps.append(f"{s['name']}: tedarikçinin RTO taahhüdü ({_h(s['committed_rto_hours'])}) BİA RTO'sundan "
                        f"({_h(rto)}) uzun")
        if bia["criticality"] in ("critical", "high") and s["alternative"] in (None, "none"):
            gaps.append(f"{s['name']}: alternatif tedarikçi {'yok' if s['alternative'] == 'none' else 'belirtilmemiş'} "
                        "(tek kaynak); kritik / yüksek süreç için çözüm seçin")
    for s in bia["indirect_suppliers"]:
        if s["open_risks"]:
            gaps.append(f"{s['name']} (dolaylı, {', '.join(s['via'])}): {s['open_risks']} açık tedarikçi riski")
    if bia["status"] == "approved" and not bia["plans"]:
        gaps.append("Bu BİA'yı kapsayan iş sürekliliği planı yok")
    return gaps


def bia_context(c):
    authz.check(c.principal, BIAS, "read")
    return bia_context_data(c.db, c.app, c.params["id"], c.principal)


def bia_risk(c):
    """BCM-AN-09 (K-069): BİA'dan risk açar (kaynak "İş etki analizi"); süreç, şirket ve birim BİA'dan gelir, risk
    BİA'ya bağlanır. BİA taslakta olmalı (onaylı BİA'nın bağları değişmez)."""
    authz.require_human(c.principal)
    bia = crud.get(c.db, BIAS, c.params["id"])
    risks = RESOURCES["supplier_risks"]
    authz.check(c.principal, BIAS, "write")
    authz.check(c.principal, risks, "write")
    crud.check_scope(c.db, BIAS, c.principal, bia)
    _bia_lock(bia["status"], "bağımlılıkları")
    body = {k: v for k, v in (c.body or {}).items() if k in ("title", "category", "description", "owner", "likelihood",
                                                             "impact", "cause", "risk_event", "consequence", "entity_name",
                                                             "impact_area")}
    guard_readonly(risks, body)
    body.setdefault("owner", bia["owner"])
    if not str(body.get("entity_name") or "").strip():          # etkilenen hizmet: BİA'nın süreci (yoksa BİA başlığı)
        process = one(c.db, "SELECT name FROM tdr_processes WHERE id=?", (bia["process_id"],))
        body["entity_name"] = process["name"] if process else bia["title"]
    risk_id = crud.insert(c.db, risks, {**body, "origin_ref": f"bia:{bia['code']}", "process_id": bia["process_id"],
                                        "company_id": bia["company_id"], "org_unit_id": bia["org_unit_id"]}, c.principal)
    c.db.execute("INSERT INTO tdr_bia_risks (bia_id, risk_id, note, status) VALUES (?,?,?,?)",
                 (bia["id"], risk_id, "BİA'dan açıldı", "active"))
    audit.log(c.db, c.principal, "CREATE", risks.name, risk_id, {"bia_id": bia["id"], "origin_ref": f"bia:{bia['code']}"})
    return 201, {"risk_id": risk_id, "bia": bia_context_data(c.db, c.app, bia["id"], c.principal)}


def risk_bias(db, risk_id):
    """Risk ekranındaki "İlgili BİA'lar" (BCM-AN-09)."""
    return rows(db, """SELECT b.id, b.code, b.title, b.status, b.criticality, b.rto_hours FROM tdr_bia_risks l
        JOIN tdr_bias b ON b.id=l.bia_id WHERE l.risk_id=? AND l.status='active' ORDER BY b.code""", (risk_id,))


def plan_links(c):
    plan = crud.get(c.db, PLANS, c.params["id"])
    authz.check(c.principal, PLANS, "write")
    _plan_lock(plan["status"], "kapsamı")
    ids = c.body.get("bia_ids")
    if not isinstance(ids, list) or any(type(i) is not int for i in ids):
        raise crud.Invalid("bia_ids tam sayı listesi olmalı")
    if ids and len(rows(c.db, f"SELECT id FROM tdr_bias WHERE id IN ({','.join('?' * len(set(ids)))})",
                        sorted(set(ids)))) != len(set(ids)):
        raise crud.Invalid("Bulunamayan BİA seçildi")
    c.db.execute("DELETE FROM tdr_bc_plan_bias WHERE plan_id=?", (plan["id"],))
    for bia_id in sorted(set(ids)):
        c.db.execute("INSERT INTO tdr_bc_plan_bias (plan_id, bia_id) VALUES (?,?)", (plan["id"], bia_id))
    audit.log(c.db, c.principal, "LINK", PLANS.name, plan["id"], {"bia_ids": sorted(set(ids))})
    return plan_context_data(c.db, plan["id"])


def plan_order(c):
    """BCM-AN-17 (K-069): {kind: steps|applications, phase?, ids}: taslak planda etkin satırların sırası."""
    plan = crud.get(c.db, PLANS, c.params["id"])
    authz.check(c.principal, PLANS, "write")
    _plan_lock(plan["status"])
    kind, phase, ids = c.body.get("kind"), c.body.get("phase"), c.body.get("ids")
    if kind not in ("steps", "applications") or (kind == "steps" and phase not in STEPS.enums["phase"]):
        raise crud.Invalid("kind steps veya applications olmalı; adımlarda aşama (phase) gerekli")
    if kind == "steps":
        current = rows(c.db, "SELECT id FROM tdr_bc_plan_steps WHERE plan_id=? AND phase=? AND status='active'",
                       (plan["id"], phase))
        sql = "UPDATE tdr_bc_plan_steps SET position=? WHERE id=?"
    else:
        current = rows(c.db, "SELECT id FROM tdr_bc_plan_applications WHERE plan_id=? AND status='active'", (plan["id"],))
        sql = "UPDATE tdr_bc_plan_applications SET recovery_order=? WHERE id=?"
    if not isinstance(ids, list) or sorted(ids) != sorted(r["id"] for r in current) or len(set(ids)) != len(ids):
        raise crud.Invalid("ids etkin satırların tamamı olmalı (her biri bir kez)")
    for number, row_id in enumerate(ids, 1):
        c.db.execute(sql, (number, row_id))
    c.db.execute("UPDATE tdr_bc_plans SET updated_at=? WHERE id=?", (utcnow(), plan["id"]))
    audit.log(c.db, c.principal, "ORDER", PLANS.name, plan["id"], {"kind": kind, "phase": phase, "ids": ids})
    return plan_context_data(c.db, plan["id"])


def feedback_due(plan, exercises):
    """BCM-AN-24: onaydan sonra yapılmış, sonucu başarılı olmayan ve sonrasında plan gözden geçirilmemişse o tatbikat."""
    approved = str(plan.get("approved_at") or "")[:10]
    reviewed = str(plan.get("last_reviewed_at") or "")[:10]
    if plan.get("status") != "approved":
        return None
    for x in exercises:
        day = str(x.get("actual_date") or "")[:10]
        if x["status"] == "completed" and x["outcome"] not in (None, "successful") and day >= approved \
                and (not reviewed or reviewed < day):
            return x
    return None


def plan_context_data(db, plan_id):
    plan = crud.get(db, PLANS, plan_id)
    order = "CASE phase WHEN 'activation' THEN 1 WHEN 'response' THEN 2 WHEN 'recovery' THEN 3 ELSE 4 END, position, id"
    plan["steps"] = rows(db, f"SELECT * FROM tdr_bc_plan_steps WHERE plan_id=? AND status='active' ORDER BY {order}",
                         (plan_id,))
    plan["bias"] = rows(db, """SELECT b.id, b.code, b.title, b.rto_hours, b.mtpd_hours, b.criticality, b.status,
        b.superseded_by FROM tdr_bias b JOIN tdr_bc_plan_bias pb ON pb.bia_id=b.id WHERE pb.plan_id=? ORDER BY b.code""",
                        (plan_id,))
    plan["applications"] = rows(db, """SELECT a.id AS link_id, a.recovery_order, a.target_rto_hours, a.note, ci.id,
        ci.code, ci.name, ci.ci_class FROM tdr_bc_plan_applications a JOIN tdr_cmdb_cis ci ON ci.id=a.ci_id
        WHERE a.plan_id=? AND a.status='active' ORDER BY a.recovery_order, ci.name""", (plan_id,))
    plan["removed"] = {
        "steps": rows(db, f"SELECT * FROM tdr_bc_plan_steps WHERE plan_id=? AND status='removed' ORDER BY {order}",
                      (plan_id,)),
        "applications": rows(db, """SELECT a.id AS link_id, ci.id, ci.code, ci.name FROM tdr_bc_plan_applications a
            JOIN tdr_cmdb_cis ci ON ci.id=a.ci_id WHERE a.plan_id=? AND a.status='removed' ORDER BY ci.name""", (plan_id,))}
    plan["strategies"] = rows(db, """SELECT s.*, b.code AS bia_code FROM tdr_bc_strategies s LEFT JOIN tdr_bias b
        ON b.id=s.bia_id WHERE s.plan_id=? ORDER BY CASE s.decision WHEN 'selected' THEN 0 WHEN 'proposed' THEN 1
        ELSE 2 END, s.id""", (plan_id,))
    plan["exercises"] = rows(db, "SELECT * FROM tdr_bc_exercises WHERE plan_id=? ORDER BY planned_date DESC", (plan_id,))
    last = next((x for x in plan["exercises"] if x["status"] == "completed"), None)
    plan["last_exercise"] = last
    months = int(policy(db, "bcm.exercise_months", 12))
    plan["exercise_due"] = (date.fromisoformat(str(last["actual_date"])[:10]) + timedelta(days=round(months * 30.44))).isoformat() \
        if last and last["actual_date"] else None
    plan["feedback_exercise"] = feedback_due(plan, sorted(plan["exercises"], key=lambda x: str(x.get("actual_date") or ""),
                                                          reverse=True))
    plan["document"] = one(db, "SELECT id, code, title, status FROM tdr_documents WHERE id=?", (plan["document_id"],)) \
        if plan["document_id"] else None
    plan["versions"] = _versions(db, PLANS, plan_id)
    plan["missing"] = plan_missing(db, plan) if plan["status"] in ("draft", "in_review") else []
    plan["warnings"] = _plan_warnings(db, plan)
    return plan


def _plan_warnings(db, plan):
    """BCM-AN-10/16/18 (K-069): kapsam ve kurtarma hedefi tutarlılığı (plan ekranında uyarı)."""
    warnings, current = [], {}
    for b in plan["bias"]:
        if b["status"] == "superseded":
            successor = one(db, "SELECT code FROM tdr_bias WHERE id=?", (current_bia(db, b["id"]),))
            warnings.append(f"{b['code']} yerini {successor['code'] if successor else 'yeni BİA'}'ya bıraktı; "
                            "plan kapsamını güncelleyin (revizyon)")
        current_id = current_bia(db, b["id"])
        current[current_id] = one(db, "SELECT id, code, rto_hours, status FROM tdr_bias WHERE id=?", (current_id,))
    live = [b for b in current.values() if b and b["status"] != "archived"]
    if live and plan["plan_type"] in policy(db, "bcm.plan_bia_required_types", PLAN_BIA_TYPES):
        in_plan = {a["id"] for a in plan["applications"]}
        needs = rows(db, f"""SELECT a.ci_id, ci.name, b.code AS bia_code, COALESCE(a.required_rto_hours, b.rto_hours) AS rto
            FROM tdr_bia_applications a JOIN tdr_bias b ON b.id=a.bia_id JOIN tdr_cmdb_cis ci ON ci.id=a.ci_id
            WHERE a.status='active' AND a.bia_id IN ({','.join('?' * len(live))}) ORDER BY ci.name""",
                     [b["id"] for b in live])
        for n in needs:
            if n["ci_id"] not in in_plan:
                warnings.append(f"{n['name']} ({n['bia_code']}) BİA'da bağımlılık ama planda kurtarılacak uygulama değil")
        for a in plan["applications"]:
            limits = [n["rto"] for n in needs if n["ci_id"] == a["id"] and n["rto"] is not None]
            if a["target_rto_hours"] is not None and limits and a["target_rto_hours"] > min(limits):
                warnings.append(f"{a['name']}: hedef RTO ({_h(a['target_rto_hours'])}) BİA gereksiniminden "
                                f"({_h(min(limits))}) uzun")
    rtos = [b["rto_hours"] for b in live if b["rto_hours"] is not None]
    for s in plan["strategies"]:
        if s["decision"] == "selected" and s["recovery_hours"] is not None and rtos and s["recovery_hours"] > min(rtos):
            warnings.append(f"Seçilen strateji \"{s['title']}\": kurtarma süresi ({_h(s['recovery_hours'])}) kapsamdaki "
                            f"en kısa RTO'dan ({_h(min(rtos))}) uzun")
    return list(dict.fromkeys(warnings))


def plan_context(c):
    authz.check(c.principal, PLANS, "read")
    return plan_context_data(c.db, c.params["id"])


def _finding_defaults(db, exercise):
    """BCM-AN-24: tatbikat bulgusuna önerilen süreç (planın en kısa RTO'lu BİA'sı) ve şirket (planın şirketi)."""
    plan = one(db, "SELECT company_id FROM tdr_bc_plans WHERE id=?", (exercise["plan_id"],)) or {}
    bia = one(db, """SELECT b.process_id FROM tdr_bc_plan_bias pb JOIN tdr_bias b ON b.id=pb.bia_id WHERE pb.plan_id=?
        AND b.status NOT IN ('archived','superseded') ORDER BY CASE WHEN b.rto_hours IS NULL THEN 1 ELSE 0 END,
        b.rto_hours, b.id LIMIT 1""", (exercise["plan_id"],)) or {}
    return {"process_id": bia.get("process_id"), "company_id": plan.get("company_id")}


def finding_roles(db):
    return policy(db, "bcm.exercise_finding_roles", FINDING_ROLES)


def exercise_context(c):
    authz.check(c.principal, EXERCISES, "read")
    item = crud.get(c.db, EXERCISES, c.params["id"])
    item["plan"] = one(c.db, "SELECT id, code, title, plan_type, status FROM tdr_bc_plans WHERE id=?", (item["plan_id"],))
    item["program"] = one(c.db, "SELECT id, code, title, status FROM tdr_bc_exercise_programs WHERE id=?",
                          (item["program_id"],)) if item["program_id"] else None
    item["findings"] = rows(c.db, """SELECT f.id, f.code, f.title, f.severity, f.status FROM tdr_findings f
        JOIN tdr_bc_exercise_findings m ON m.finding_id=f.id WHERE m.exercise_id=? ORDER BY f.id""", (item["id"],))
    item["gap_minutes"] = (item["achieved_recovery_minutes"] - item["target_recovery_minutes"]) \
        if item["achieved_recovery_minutes"] is not None and item["target_recovery_minutes"] is not None else None
    item["participants_list"] = rows(c.db, "SELECT * FROM tdr_bc_exercise_participants WHERE exercise_id=? ORDER BY "
                                           "name, id", (item["id"],))
    item["response"] = response_stats(item["participants_list"])
    item["can_open_finding"] = c.principal.role in finding_roles(c.db) and item["status"] != "cancelled"
    item["finding_defaults"] = _finding_defaults(c.db, item)
    return item


def response_stats(people_rows):
    """BCM-AN-25: çağrı ağacı yanıt oranı (yanıt bekleyenler hariç) ve yanıt süreleri."""
    asked = [p for p in people_rows if p["response"] != "pending"]
    answered = [p for p in asked if p["response"] == "responded"]
    minutes = [p["response_minutes"] for p in answered if p["response_minutes"] is not None]
    return {"total": len(people_rows), "asked": len(asked), "responded": len(answered),
            "pending": len(people_rows) - len(asked),
            "rate_pct": round(100 * len(answered) / len(asked), 1) if asked else None,
            "avg_minutes": round(sum(minutes) / len(minutes), 1) if minutes else None,
            "max_minutes": max(minutes) if minutes else None}


def exercise_finding(c):
    """Tatbikattan GRC bulgusu açar (DÖF akışı GRC'de); bulgu tatbikata bağlanır. Açabilecek roller
    `bcm.exercise_finding_roles` politikasındadır (BCM-AN-21, K-069); süreç ve şirket plandan önerilir."""
    authz.require_human(c.principal)
    exercise = crud.get(c.db, EXERCISES, c.params["id"])
    findings = RESOURCES["findings"]
    authz.check(c.principal, EXERCISES, "read")
    if c.principal.role not in finding_roles(c.db):
        raise crud.Forbidden("Tatbikat bulgusunu açma yetkiniz yok; yetkili roller Politika Parametreleri'ndeki "
                             "bcm.exercise_finding_roles kaydındadır")
    if exercise["status"] == "cancelled":
        raise crud.Conflict("İptal edilen tatbikattan bulgu açılmaz")
    body = {k: v for k, v in c.body.items() if k in ("title", "description", "severity", "owner", "due_date",
                                                      "process_id", "company_id", "risk_id")}
    for key, value in _finding_defaults(c.db, exercise).items():
        if body.get(key) is None and value is not None:
            body[key] = value
    body["description"] = (body.get("description") or "") + f"\n\nKaynak: {exercise['code']} — {exercise['title']}"
    guard_readonly(findings, body)
    finding_id = crud.insert(c.db, findings, {**body, "source": "exercise"} if "source" in findings.fields else body,
                             c.principal)
    c.db.execute("INSERT INTO tdr_bc_exercise_findings (exercise_id, finding_id) VALUES (?,?)", (exercise["id"], finding_id))
    audit.log(c.db, c.principal, "CREATE", findings.name, finding_id, {"exercise_id": exercise["id"]})
    return 201, {"finding_id": finding_id}


def program_context(c):
    """BCM-AN-22 (K-069): programın kapsaması: dönemdeki tatbikatlar, sınanan ve sınanmayan onaylı planlar, tür
    çeşitliliği, katılımcı ve yanıt sayıları."""
    authz.check(c.principal, PROGRAMS, "read")
    program = crud.get(c.db, PROGRAMS, c.params["id"])
    start, end = str(program["period_start"])[:10], str(program["period_end"])[:10]
    exercises = rows(c.db, """SELECT x.id, x.code, x.title, x.exercise_type, x.status, x.planned_date, x.actual_date,
        x.outcome, x.cancel_reason, x.plan_id, p.code AS plan_code FROM tdr_bc_exercises x JOIN tdr_bc_plans p
        ON p.id=x.plan_id WHERE x.program_id=? ORDER BY x.planned_date, x.id""", (program["id"],))
    plans = rows(c.db, "SELECT id, code, title, plan_type FROM tdr_bc_plans WHERE status='approved' ORDER BY code")
    planned = {x["plan_id"] for x in exercises if x["status"] != "cancelled"}
    tested = {x["plan_id"] for x in exercises if x["status"] == "completed"}
    types = sorted({x["exercise_type"] for x in exercises if x["status"] != "cancelled"})
    participants = rows(c.db, f"""SELECT response, response_minutes FROM tdr_bc_exercise_participants WHERE exercise_id IN
        ({','.join('?' * len(exercises)) or 'NULL'})""", [x["id"] for x in exercises])
    program.update(exercises=exercises, types=types, response=response_stats(participants),
                   plans_planned=[p for p in plans if p["id"] in planned and p["id"] not in tested],
                   plans_tested=[p for p in plans if p["id"] in tested],
                   plans_missing=[p for p in plans if p["id"] not in planned],
                   coverage_pct=round(100 * len([p for p in plans if p["id"] in planned]) / len(plans), 1) if plans else None,
                   counts={s: sum(1 for x in exercises if x["status"] == s) for s in EXERCISES.enums["status"]},
                   in_period=sum(1 for x in exercises if start <= str(x["planned_date"])[:10] <= end))
    return program


def supplier_continuity(c):
    """BCM-AN-35 (K-069): Firma 360 "Süreklilik" sekmesi: tedarikçiye doğrudan veya (CI'ın destek veren tedarikçisi
    üzerinden) dolaylı bağımlı BİA'lar, kritiklik ve RTO."""
    authz.check(c.principal, BIAS, "read")
    supplier = crud.get(c.db, RESOURCES["suppliers"], c.params["id"])
    live = "b.status NOT IN ('archived','superseded')"
    direct = rows(c.db, f"""SELECT b.id, b.code, b.title, b.status, b.criticality, b.rto_hours, b.mtpd_hours,
        d.committed_rto_hours, d.alternative, p.name AS process_name FROM tdr_bia_suppliers d JOIN tdr_bias b
        ON b.id=d.bia_id LEFT JOIN tdr_processes p ON p.id=b.process_id WHERE d.supplier_id=? AND d.status='active'
        AND {live} ORDER BY b.rto_hours, b.code""", (supplier["id"],))
    indirect = rows(c.db, f"""SELECT DISTINCT b.id, b.code, b.title, b.status, b.criticality, b.rto_hours, b.mtpd_hours,
        ci.name AS ci_name, p.name AS process_name FROM tdr_bia_applications a JOIN tdr_cmdb_cis ci ON ci.id=a.ci_id
        JOIN tdr_bias b ON b.id=a.bia_id LEFT JOIN tdr_processes p ON p.id=b.process_id WHERE ci.supplier_id=?
        AND a.status='active' AND {live} ORDER BY b.rto_hours, b.code""", (supplier["id"],))
    seen = {d["id"] for d in direct}
    indirect = [i for i in indirect if i["id"] not in seen]
    plans = rows(c.db, f"""SELECT DISTINCT p.id, p.code, p.title, p.status FROM tdr_bc_plans p JOIN tdr_bc_plan_bias pb
        ON pb.plan_id=p.id WHERE p.status='approved' AND pb.bia_id IN ({','.join('?' * (len(direct) + len(indirect))) or 'NULL'})
        ORDER BY p.code""", [b["id"] for b in direct + indirect])
    rtos = [b["rto_hours"] for b in direct + indirect if b["rto_hours"] is not None and b["status"] == "approved"]
    return {"direct": direct, "indirect": indirect, "plans": plans, "min_rto_hours": min(rtos) if rtos else None,
            "critical": sum(1 for b in direct + indirect if b["criticality"] in ("critical", "high"))}


def overview(c):
    authz.check(c.principal, BIAS, "read")
    db = c.db
    today = date.today().isoformat()
    year_start = date.today().replace(month=1, day=1).isoformat()
    months = int(policy(db, "bcm.exercise_months", 12))
    limit = (date.today() - timedelta(days=round(months * 30.44))).isoformat()
    # kapsam ana (değer) süreçlerine göre ölçülür: ISO 22301 8.2.2 kritik faaliyetleri BİA ile belirler
    processes = one(db, "SELECT COUNT(*) AS n FROM tdr_processes WHERE active=1 AND process_type='core'")["n"]
    covered = one(db, """SELECT COUNT(DISTINCT b.process_id) AS n FROM tdr_bias b JOIN tdr_processes p ON p.id=b.process_id
        WHERE b.status='approved' AND p.active=1 AND p.process_type='core'""")["n"]
    plans = rows(db, """SELECT p.id, p.code, p.title, p.status, (SELECT MAX(x.actual_date) FROM tdr_bc_exercises x
        WHERE x.plan_id=p.id AND x.status='completed') AS last_exercise FROM tdr_bc_plans p WHERE p.status='approved'""")
    gaps = rows(db, """SELECT x.id, x.code, x.title, x.target_recovery_minutes, x.achieved_recovery_minutes, p.code AS plan_code
        FROM tdr_bc_exercises x JOIN tdr_bc_plans p ON p.id=x.plan_id WHERE x.status='completed'
        AND x.achieved_recovery_minutes > x.target_recovery_minutes ORDER BY x.actual_date DESC""")
    critical_without_plan = rows(db, """SELECT b.id, b.code, b.title, b.criticality FROM tdr_bias b WHERE b.status='approved'
        AND b.criticality IN ('critical','high') AND NOT EXISTS (SELECT 1 FROM tdr_bc_plan_bias pb JOIN tdr_bc_plans p
        ON p.id=pb.plan_id WHERE pb.bia_id=b.id AND p.status='approved')""")
    eos_apps = rows(db, """SELECT DISTINCT b.id, b.code, b.title, ci.name AS ci_name, e.rule FROM tdr_bias b
        JOIN tdr_bia_applications a ON a.bia_id=b.id AND a.status='active' JOIN tdr_cmdb_cis ci ON ci.id=a.ci_id
        JOIN tdr_ci_exposures e ON e.ci_id=ci.id AND e.status='open' WHERE b.status NOT IN ('archived','superseded')
        ORDER BY b.code""")
    return {
        "processes": processes, "processes_with_bia": covered,
        "coverage_pct": round(100 * covered / processes, 1) if processes else None,
        "bias": rows(db, "SELECT status AS key, COUNT(*) AS count FROM tdr_bias GROUP BY status"),
        "criticality": rows(db, "SELECT criticality AS key, COUNT(*) AS count FROM tdr_bias WHERE status NOT IN "
                                "('archived','superseded') AND criticality IS NOT NULL GROUP BY criticality"),
        "plans_total": len(plans),
        "plans_in_review": one(db, "SELECT COUNT(*) AS n FROM tdr_bc_plans WHERE status='in_review'")["n"],
        "plans_not_exercised": [p for p in plans if not p["last_exercise"] or str(p["last_exercise"]) < limit],
        "exercises_planned": rows(db, "SELECT id, code, title, planned_date, exercise_type FROM tdr_bc_exercises WHERE "
                                      "status='planned' ORDER BY planned_date LIMIT 20"),
        "exercises_year": one(db, "SELECT COUNT(*) AS n FROM tdr_bc_exercises WHERE status='completed' AND actual_date >= ?",
                              (year_start,))["n"],
        # BCM-AN-23: iptaller panoda görünür (gerekçesiyle)
        "exercises_cancelled": rows(db, """SELECT id, code, title, planned_date, cancel_reason FROM tdr_bc_exercises
            WHERE status='cancelled' AND planned_date >= ? ORDER BY planned_date DESC""", (year_start,)),
        "programs": rows(db, "SELECT id, code, title, status, period_start, period_end FROM tdr_bc_exercise_programs "
                             "WHERE status<>'closed' ORDER BY period_start DESC"),
        "rto_gaps": gaps, "critical_without_plan": critical_without_plan, "eos_applications": eos_apps,
        "bia_review_overdue": one(db, "SELECT COUNT(*) AS n FROM tdr_bias WHERE status='approved' AND review_date < ?",
                                  (today,))["n"],
        "plan_review_overdue": one(db, "SELECT COUNT(*) AS n FROM tdr_bc_plans WHERE status='approved' AND review_date < ?",
                                   (today,))["n"],
        "exercise_months": months,
        "offline_copy": offline_status(db),
    }


# ------------------------------------------------------------------ çevrimdışı kopya (K-056, BCM-AN-33)

def offline_status(db):
    """Son kriz el kitabı (onaylı planların tamamı) ne zaman indirildi; sonra onaylanan plan var mı."""
    last = one(db, """SELECT id, occurred_at, actor FROM tdr_audit_log WHERE method='EXPORT' AND object_type='bc_plans'
        AND object_id IS NULL ORDER BY id DESC LIMIT 1""")
    days = int(policy(db, "bcm.offline_copy_days", 90))
    approved = one(db, "SELECT COUNT(*) AS n FROM tdr_bc_plans WHERE status='approved'")
    at = str(last["occurred_at"]) if last else None
    # sonra onaylanan plan: denetim izindeki sıra esas (aynı saniyedeki onay ve indirme karışmaz)
    newer = one(db, """SELECT COUNT(DISTINCT a.object_id) AS n FROM tdr_audit_log a JOIN tdr_bc_plans p
        ON a.object_id=CAST(p.id AS TEXT) WHERE a.method='APPROVE' AND a.object_type='bc_plans' AND a.id > ?
        AND p.status='approved'""", (last["id"],))["n"] if last else approved["n"]
    age = (date.today() - date.fromisoformat(at[:10])).days if at else None
    return {"last_at": at, "last_by": last["actor"] if last else None, "max_days": days, "age_days": age,
            "approved_after": newer, "plans": approved["n"],
            "stale": bool(approved["n"]) and (at is None or age > days or newer > 0)}


_OFFLINE_CSS = """body{font:14px/1.45 system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;color:#1d2530;margin:24px auto;
max-width:980px;padding:0 16px}h1{font-size:24px;margin:0 0 4px}h2{font-size:19px;margin:28px 0 6px;padding-top:10px;
border-top:2px solid #1d2530}h3{font-size:15px;margin:16px 0 4px}h4{font-size:14px;margin:10px 0 2px}p{margin:4px 0}
.meta{color:#5b6573}.warn{border:1px solid #b45309;background:#fff7ed;padding:8px 10px;border-radius:6px;margin:10px 0}
.draft{border:1px solid #b91c1c;background:#fef2f2;padding:8px 10px;border-radius:6px}table{border-collapse:collapse;
width:100%;margin:4px 0 8px}th,td{border:1px solid #cfd6df;padding:4px 6px;text-align:left;vertical-align:top}
th{background:#f1f4f8;font-weight:600}table.kv th{width:28%}.pre{white-space:pre-wrap}ol{margin:2px 0 8px 20px;padding:0}
li{margin:2px 0}.sub{color:#5b6573}@media print{body{margin:0;max-width:none}section{break-before:page}
a{color:inherit;text-decoration:none}.noprint{display:none}}"""


def _offline_html(db, plans, principal, single):
    from html import escape
    from .. import labels
    names = {r["username"]: r["display_name"] or r["username"] for r in rows(db, "SELECT username, display_name FROM users")}
    e = lambda v: escape(str(v)) if v not in (None, "") else "—"
    who = lambda v: e(names.get(v, v)) if v else "—"
    text = lambda v: f'<p class="pre">{escape(str(v))}</p>' if v not in (None, "") else '<p class="sub">Tanımlanmamış</p>'
    hrs = lambda v: "—" if v is None else (f"{int(v) // 24} gün" if v >= 24 and v % 24 == 0 else f"{v:g} saat")
    now = utcnow()
    out = ['<!doctype html><html lang="tr"><head><meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width,initial-scale=1">',
           f'<title>{"Süreklilik planı " + e(plans[0]["code"]) if single else "Kriz el kitabı"} — {e(now[:10])}</title>',
           f"<style>{_OFFLINE_CSS}</style></head><body><header>",
           f'<h1>{"Süreklilik planı — çevrimdışı kopya" if single else "Kriz el kitabı — onaylı süreklilik planları"}</h1>',
           f'<p class="meta">Hazırlanma: {e(now[:16].replace("T", " "))} UTC · hazırlayan: {who(principal.username)} · '
           f'{len(plans)} plan</p>',
           '<p class="warn">Bu kopya hazırlandığı andaki onaylı planları içerir; güncel sürüm platformdadır. Kopyayı '
           'politika süresinde ve her plan onayından sonra yenileyin, eskisini imha edin. Kurum içi gizli belgedir: '
           'şifreli ortamda veya kilitli dolapta saklayın.</p></header>']
    if not plans:
        out.append('<p>Onaylı plan yok.</p>')
    if len(plans) > 1:
        out.append('<nav><h3>İçindekiler</h3><ol>' + "".join(
            f'<li><a href="#p{p["id"]}">{e(p["code"])} · {e(p["title"])}</a></li>' for p in plans) + "</ol></nav>")
    for plan in plans:
        p = plan_context_data(db, plan["id"])
        out.append(f'<section id="p{p["id"]}"><h2>{e(p["code"])} · {e(p["title"])}</h2>')
        out.append('<table class="kv">' + "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in (
            ("Plan türü", e(labels.choice("bc_plans", "plan_type", p["plan_type"]))), ("Sürüm", e(p["version"])),
            ("Sahip", who(p["owner"])), ("Onaylayan", f'{who(p["approved_by"])} · {e(str(p["approved_at"] or "")[:10])}'),
            ("Gözden geçirme", e(p["review_date"])),
            ("Bağlı doküman", e(f'{p["document"]["code"]} · {p["document"]["title"]}') if p["document"] else "—"))) +
            "</table>")
        for label, key in (("Devreye alma ölçütü", "activation_criteria"), ("Kapsam", "scope"),
                           ("Strateji ve çözüm", "strategy"), ("Ekip ve roller", "team"),
                           ("İletişim ve çağrı ağacı", "communication")):
            out.append(f"<h3>{label}</h3>{text(p[key])}")
        out.append("<h3>Kapsadığı süreçler (BİA)</h3>")
        out.append('<table><tr><th>Kod</th><th>BİA</th><th>Kritiklik</th><th>MTPD</th><th>RTO</th></tr>' + "".join(
            f'<tr><td>{e(b["code"])}</td><td>{e(b["title"])}</td><td>{e(labels.choice("bias", "criticality", b["criticality"]) if b["criticality"] else None)}'
            f'</td><td>{hrs(b["mtpd_hours"])}</td><td>{hrs(b["rto_hours"])}</td></tr>' for b in p["bias"]) + "</table>"
            if p["bias"] else '<p class="sub">BİA bağlı değil</p>')
        out.append("<h3>Kurtarma sırası (uygulamalar)</h3>")
        out.append('<table><tr><th>Sıra</th><th>Uygulama</th><th>Kod</th><th>Hedef RTO</th><th>Not</th></tr>' + "".join(
            f'<tr><td>{e(a["recovery_order"])}</td><td>{e(a["name"])}</td><td>{e(a["code"])}</td>'
            f'<td>{hrs(a["target_rto_hours"])}</td><td>{e(a["note"])}</td></tr>' for a in p["applications"]) + "</table>"
            if p["applications"] else '<p class="sub">Kurtarılacak uygulama tanımlanmamış</p>')
        out.append("<h3>Adımlar</h3>")
        for phase in STEPS.enums["phase"]:
            items = [x for x in p["steps"] if x["phase"] == phase]
            if items:
                out.append(f'<h4>{e(labels.choice("bc_plan_steps", "phase", phase))}</h4><ol>' + "".join(
                    f'<li>{e(x["action"])} <span class="sub">— {e(x["responsible"])}'
                    f'{" · hedef " + str(x["target_minutes"]) + " dk" if x["target_minutes"] is not None else ""}</span></li>'
                    for x in items) + "</ol>")
        out.append("</section>")
    out.append("</body></html>")
    return "".join(out)


def offline_handbook(c):
    """Kriz el kitabı: onaylı planların tamamı, kendi içinde bütün HTML (K-056). Kriz ekibi (yönetim seviyesi) indirir."""
    authz.require_human(c.principal)
    authz.check(c.principal, PLANS, "read")
    authz.require(c.principal, "manage")
    plans = rows(c.db, "SELECT id, code, title FROM tdr_bc_plans WHERE status='approved' ORDER BY code")
    audit.log(c.db, c.principal, "EXPORT", PLANS.name, None, {"planlar": [p["code"] for p in plans]},
              description="Kriz el kitabı (çevrimdışı kopya) indirildi")
    from ..http import Raw
    return 200, Raw(_offline_html(c.db, plans, c.principal, False), "text/html; charset=utf-8",
                    f"kriz-el-kitabi-{date.today().isoformat()}.html")


def offline_plan(c):
    """Tek onaylı planın çevrimdışı kopyası; plan okuma yetkisi yeter (K-056)."""
    authz.require_human(c.principal)
    authz.check(c.principal, PLANS, "read")
    plan = crud.get(c.db, PLANS, c.params["id"])
    if plan["status"] != "approved":
        raise crud.Conflict("Çevrimdışı kopya yalnızca onaylı plandan alınır")
    audit.log(c.db, c.principal, "EXPORT", PLANS.name, plan["id"], {"plan": plan["code"], "version": plan["version"]},
              description="Plan çevrimdışı kopyası indirildi")
    from ..http import Raw
    return 200, Raw(_offline_html(c.db, [plan], c.principal, True), "text/html; charset=utf-8",
                    f"{plan['code']}-v{plan['version']}.html")


def register(app):
    app.route("GET", API + "/bc_plans/offline", offline_handbook)
    app.route("GET", API + "/bc_plans/{id}/offline", offline_plan)
    app.route("POST", API + "/bias/{id}/impacts", set_impacts)
    app.route("POST", API + "/bias/{id}/transition", _routed("bias", transition))
    app.route("GET", API + "/bias/{id}/context", bia_context)
    app.route("POST", API + "/bias/{id}/risk", bia_risk)
    app.route("POST", API + "/bc_plans/{id}/transition", _routed("plans", transition))
    app.route("POST", API + "/bc_plans/{id}/bias", plan_links)
    app.route("POST", API + "/bc_plans/{id}/order", plan_order)
    app.route("GET", API + "/bc_plans/{id}/context", plan_context)
    app.route("GET", API + "/bc_exercises/{id}/context", exercise_context)
    app.route("POST", API + "/bc_exercises/{id}/findings", exercise_finding)
    app.route("GET", API + "/bc_exercise_programs/{id}/context", program_context)
    app.route("GET", API + "/suppliers/{id}/continuity", supplier_continuity)
    app.route("GET", API + "/bcm/overview", overview)
    _crisis.register(app)


DEFAULT_POLICIES = (
    ("bcm.intolerable_level", 4, "BİA'da tolere edilemez etki seviyesi (1–5); MTPD bu seviyeye ulaşılan ilk zaman aralığıdır"),
    ("bcm.criticality_hours", CRITICALITY, "MTPD'ye göre süreç kritikliği üst sınırları (saat)"),
    ("bcm.exercise_months", 12, "Onaylı her planın en geç kaç ayda bir tatbik edilmesi gerektiği"),
    ("bcm.review_months", 12, "Onaylı BİA ve planın gözden geçirme aralığı (ay, 1–36). Onayda ve \"Gözden geçirildi\" "
     "işleminde sonraki tarih buna göre konur (K-056)"),
    ("bcm.offline_copy_days", 90, "Kriz el kitabının (onaylı planların çevrimdışı kopyası) en geç kaç günde bir "
     "yenilenmesi gerektiği; sonra onaylanan plan varsa da yenileme uyarısı verilir (K-056)"),
    ("bcm.single_valid_bia", True, "Aynı süreç ve şirket için tek geçerli BİA: yeni BİA onaylanınca önceki onaylı BİA "
     "\"Yerini aldı\" olur ve yenisine bağlanır; süreç haritası ve raporlar geçerli BİA'yı kullanır (K-069)"),
    ("bcm.plan_required_fields", PLAN_REQUIRED, "Süreklilik planı onaya gönderilmeden önce dolu olması gereken alanlar "
     "(ISO 22301 8.4). Seçenekler: scope, activation_criteria, strategy, team, communication, document_id, "
     "selected_strategy (en az bir seçilmiş strateji seçeneği). En az bir adım her zaman aranır (K-069)"),
    ("bcm.plan_bia_required_types", PLAN_BIA_TYPES, "Kapsamında en az bir onaylı BİA bulunması gereken plan türleri; "
     "bu türlerde BİA uygulamaları ile planın kurtarılacak uygulamaları da karşılaştırılır (K-069)"),
    ("bcm.exercise_finding_roles", FINDING_ROLES, "Tatbikattan GRC bulgusu açabilen roller. Bulgu uyum modülünde "
     "açılır ve DÖF akışına girer; DÖF doğrulamasını yine Yönetici veya Denetçi yapar (K-069)"),
)


def _register_policy_rules():
    from ..auth import ROLES
    from .core import POLICY_RULES, _positive_int, bool_rule, int_rule, keyed_ints_rule, subset_rule
    POLICY_RULES.update({"bcm.review_months": _positive_int(36, "Gözden geçirme aralığı (ay)"),
                         "bcm.offline_copy_days": _positive_int(365, "Gün sayısı"),
                         # PLT-AN-20, K-062: MTPD sınırları kritiklik sırasıyla artar
                         "bcm.criticality_hours": keyed_ints_rule(("critical", "high", "medium"), 1, 8760,
                                                                  "Kritiklik sınırları (saat)", ascending=True),
                         "bcm.exercise_months": int_rule(1, 36, "Tatbikat aralığı (ay)"),
                         "bcm.intolerable_level": int_rule(1, 5, "Tolere edilemez etki seviyesi"),
                         # K-069
                         "bcm.single_valid_bia": bool_rule("Tek geçerli BİA"),
                         "bcm.plan_required_fields": subset_rule(tuple(PLAN_FIELDS), "Planın zorunlu alanları"),
                         "bcm.plan_bia_required_types": subset_rule(PLANS.enums["plan_type"], "Plan türleri"),
                         "bcm.exercise_finding_roles": subset_rule(tuple(ROLES), "Bulgu açabilen roller",
                                                                   allow_empty=False)})


_register_policy_rules()


def seed(db):
    import json
    for code, value, description in DEFAULT_POLICIES:
        db.execute("INSERT INTO tdr_policies (code, value_json, description) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                   (code, json.dumps(value), description))


from . import crisis as _crisis  # noqa: E402  (kriz yönetimi modu; K-027)
