"""Performans: SLA tanımı ve ölçümü, kriter bazlı değerlendirme (scorecard), performans olay günlüğü.

K-065 (analiz Bölüm 03 [Eksik]): ölçümde dönem hizalaması, gelecek dönem, pasif SLA ve değer aralığı denetlenir;
hedefi tutmayan ölçüm olay günlüğüne "SLA ihlali" yazar ve iş sahibine bildirilir; olay referansı tedarikçide tekildir;
değerlendirme tüm etkin kriterler puanlanınca, sonuç kararıyla tamamlanır ve karara göre Tedarikçi Yöneticisi onayı
bekler (dört göz); kriter ağırlığı en az 1, pasif kritere puan girilmez.
"""
import json
from datetime import date

from .. import audit, auth as authz, crud
from ..auth import Principal
from ..db import one, rows, today, utcnow
from ..http import API
from ..schema import RESOURCES, Resource, fk
from . import firms
from .core import POLICY_RULES, bool_rule, engagement_or_supplier, engagement_units, policy, subset_rule, via

M = "performance"
SYSTEM = Principal("system", "ADMIN", "system", "Performans kuralı")
OUTCOMES = ("continue", "improve", "warning", "exit")
OUTCOME_LABELS = {"continue": "Devam", "improve": "Geliştirme planı", "warning": "Uyarı", "exit": "Çıkış önerisi"}

DEFAULT_POLICIES = {
    "sla.missed_event": (True, "Hedefi tutmayan SLA ölçümü olay günlüğüne kendiliğinden \"SLA ihlali\" olayı yazar "
                               "(referans: SLA kodu ve dönem; ölçüm başına en çok bir olay). false: olay yazılmaz, ölçüm "
                               "ekranı olayı elle açmayı önerir. Angajmanın iş sahibine ve ilişki sahibine bildirim her "
                               "durumda gider (sla.missed)"),
    "sla.rate_thresholds": ({"good": 95, "warn": 85},
                            "SLA başarı oranının renk eşikleri (%): good ve üstü yeşil, warn ve üstü sarı, altı kırmızı. "
                            "Firma 360 \"Son 12 ay\" göstergesi ve Genel Bakış SLA kartı bu eşikleri kullanır "
                            "(PRF-AN-06, K-074)"),
    "review.require_all_criteria": (True, "Performans değerlendirmesi tüm etkin kriterler puanlanmadan tamamlanamaz. "
                                          "false: en az bir kriter puanı yeter"),
    "review.approval_outcomes": (["improve", "warning", "exit"],
                                 "Hangi sonuç kararında tamamlanan değerlendirme onay bekler (continue: Devam, improve: "
                                 "Geliştirme planı, warning: Uyarı, exit: Çıkış önerisi). Değerlendiren dışındaki bir "
                                 "Tedarikçi Yöneticisi veya Yönetici onaylar ya da iade eder (dört göz). Boş liste: onay "
                                 "adımı yok"),
}
POLICY_RULES.update({
    "sla.missed_event": bool_rule(),
    "sla.rate_thresholds": lambda value: _rate_thresholds_rule(value),
    "review.require_all_criteria": bool_rule(),
    "review.approval_outcomes": subset_rule(OUTCOMES, "Onay isteyen sonuç kararları"),
})



def _rate_thresholds_rule(value):
    if not isinstance(value, dict) or set(value) != {"good", "warn"}:
        raise crud.Invalid("SLA eşikleri good ve warn anahtarlı sözlük olmalı (ör. {\"good\": 95, \"warn\": 85})")
    for key in ("good", "warn"):
        if isinstance(value[key], bool) or not isinstance(value[key], (int, float)) or not 0 < value[key] <= 100:
            raise crud.Invalid(f"SLA eşiği {key} 0'dan büyük, en çok 100 olan bir yüzde olmalı")
    if value["warn"] >= value["good"]:
        raise crud.Invalid("SLA sarı eşiği (warn) yeşil eşikten (good) küçük olmalı")


def rate_thresholds(db):
    """PRF-AN-06 (K-074): SLA başarı oranı renk eşikleri; geçersiz kayıtlı değer varsayılana döner."""
    value = policy(db, "sla.rate_thresholds", None)
    try:
        _rate_thresholds_rule(value)
    except crud.Invalid:
        return {"good": 95, "warn": 85}
    return value


SLAS = Resource("sla_definitions", "SLA Tanımları", {
    "engagement_id": fk("engagements"), "code": "TEXT NOT NULL", "name": "TEXT NOT NULL",
    "unit": "TEXT NOT NULL DEFAULT 'percent'", "target_value": "REAL NOT NULL",
    "direction": "TEXT NOT NULL DEFAULT 'higher_better'", "period": "TEXT NOT NULL DEFAULT 'monthly'",
    "active": "INTEGER NOT NULL DEFAULT 1"},
    module=M, unique=(("engagement_id", "code"),), machine="r", code_prefix="SLA",
    enums={"unit": ("percent", "hours", "minutes", "count"), "direction": ("higher_better", "lower_better"),
           "period": ("monthly", "quarterly", "yearly")})

# PRF-AN-02 (K-052): ölçüm genel düzenlemeyle değişmez; düzeltme gerekçeli `/correct` işlemiyle yapılır ve her düzeltme
# değişmez bir satır bırakır. Kaydeden ve kayıt zamanı ilk girişi gösterir; son düzeltmeyi yapan ayrı alanda durur.
SOURCES = ("manual", "import", "mcp")
MEASUREMENTS = Resource("sla_measurements", "SLA Ölçümleri", {
    "sla_id": fk("sla_definitions"), "period_start": "DATE NOT NULL", "actual_value": "REAL NOT NULL",
    "met": "INTEGER NOT NULL", "source": "TEXT NOT NULL DEFAULT 'manual'", "note": "TEXT",
    "recorded_by": "TEXT NOT NULL", "recorded_at": "TIMESTAMP NOT NULL", "corrected_by": "TEXT",
    "corrected_at": "TIMESTAMP"},
    module=M, write="write", api=("list", "get", "create"), unique=(("sla_id", "period_start"),), search=(),
    machine="rw", readonly=("met", "recorded_by", "recorded_at", "corrected_by", "corrected_at"),
    enums={"source": SOURCES})

CORRECTIONS = Resource("sla_measurement_corrections", "SLA Ölçüm Düzeltmeleri", {
    "measurement_id": fk("sla_measurements"), "old_value": "REAL NOT NULL", "new_value": "REAL NOT NULL",
    "old_met": "INTEGER NOT NULL", "new_met": "INTEGER NOT NULL", "old_source": "TEXT NOT NULL",
    "source": "TEXT NOT NULL", "reason": "TEXT NOT NULL", "corrected_by": "TEXT NOT NULL",
    "corrected_at": "TIMESTAMP NOT NULL"},
    module=M, api=("list", "get"), search=("reason",), machine="r", immutable=True,
    enums={"source": SOURCES, "old_source": SOURCES})

CRITERIA = Resource("review_criteria", "Değerlendirme Kriterleri", {
    "code": "TEXT NOT NULL UNIQUE", "name": "TEXT NOT NULL", "weight": "INTEGER NOT NULL DEFAULT 1",
    "active": "INTEGER NOT NULL DEFAULT 1"}, module=M, write="admin", code_prefix="KRT")

# PRF-AN-11: değerlendirme taslakta düzenlenir, "Tamamla" ile kapanır ve puanlarıyla birlikte değişmez olur
# (veritabanı kilidi). Düzeltme, öncekinin yerine geçen gerekçeli yeni değerlendirmeyle yapılır; karnede yalnızca
# tamamlanmış ve yerine yenisi geçmemiş değerlendirmeler sayılır. Eski kayıtlar (sütun eklenmeden önce) tamamlanmış sayılır.
REVIEWS = Resource("performance_reviews", "Performans Değerlendirmeleri", {
    "supplier_id": fk("suppliers"), "engagement_id": fk("engagements", False), "period_start": "DATE NOT NULL",
    "period_end": "DATE NOT NULL", "comment": "TEXT", "reviewer": "TEXT NOT NULL",
    "status": "TEXT NOT NULL DEFAULT 'completed'", "completed_at": "TIMESTAMP",
    "supersedes_id": fk("performance_reviews", False), "correction_reason": "TEXT", "created_at": "TIMESTAMP NOT NULL",
    # PRF-AN-14 (K-065): sonuç kararı ve eylem; karara göre Tedarikçi Yöneticisi onayı (dört göz)
    "outcome": "TEXT", "action_plan": "TEXT", "submitted_at": "TIMESTAMP", "approved_by": "TEXT",
    "approved_at": "TIMESTAMP", "return_note": "TEXT"},
    module=M, write="write", search=("comment",),
    readonly=("reviewer", "status", "completed_at", "submitted_at", "approved_by", "approved_at", "return_note"),
    locked_when="OLD.status = 'completed'", enums={"status": ("draft", "submitted", "completed"), "outcome": OUTCOMES})

Resource("review_scores", "Değerlendirme Puanları", {
    "review_id": fk("performance_reviews", cascade=True), "criterion_id": fk("review_criteria"),
    "score": "INTEGER NOT NULL", "note": "TEXT"},
    module=M, write="write", unique=(("review_id", "criterion_id"),), search=(),
    locked_when="(SELECT status FROM tdr_performance_reviews WHERE id = OLD.review_id) = 'completed'")

EVENTS = Resource("performance_events", "Performans Olayları", {
    "supplier_id": fk("suppliers"), "engagement_id": fk("engagements", False), "event_type": "TEXT NOT NULL",
    "severity": "TEXT NOT NULL DEFAULT 'medium'", "occurred_at": "TIMESTAMP NOT NULL", "description": "TEXT NOT NULL",
    "reference": "TEXT", "source": "TEXT NOT NULL DEFAULT 'manual'", "recorded_by": "TEXT NOT NULL"},
    module=M, write="write", search=("description", "reference"), machine="rw", readonly=("recorded_by",),
    enums={"event_type": ("sla_breach", "incident", "delivery_delay", "escalation", "praise", "other"),
           "severity": ("low", "medium", "high", "critical"), "source": ("manual", "import", "mcp")})


HUMAN = ("session", "dev")


def _source(data, current, principal):
    """Kaynak izi (PRF-AN-03): MCP anahtarı yalnızca `source=mcp` ile yazar ve yalnızca kendi yazdığı kaydı değiştirir;
    kullanıcı oturumundaki kayıtta kaynak sunucuda "Elle" olur. Ölçüm ve olay için dosya aktarımı yoktur; "İçe aktarım"
    kaynağını yalnızca sistem yolları (veri taşıma, demo) yazar. Var olan kaydın kaynağı değişmez."""
    if principal is None:
        return
    if principal.auth_type == "api_key":
        if data.get("source") != "mcp":
            raise crud.Forbidden("MCP anahtarı yalnızca source=mcp ile kayıt yazabilir")
        if current is not None and current["source"] != "mcp":
            raise crud.Forbidden("MCP anahtarı yalnızca MCP'nin yazdığı kaydı değiştirebilir")
    elif principal.auth_type in HUMAN and current is None:
        if data.get("source") not in (None, "manual"):
            raise crud.Invalid("source: Kullanıcının girdiği kaydın kaynağı Elle'dir; MCP ve İçe aktarım kaynağını "
                               "yalnızca o yollar yazar")
        data["source"] = "manual"
    if current is not None and data.get("source", current["source"]) != current["source"]:
        raise crud.Invalid("source: Kaydın kaynağı sonradan değiştirilemez")


def _met(sla, value):
    higher = sla["direction"] == "higher_better"
    return int(value >= sla["target_value"] if higher else value <= sla["target_value"])


def value_problem(unit, value, field):
    """Değer aralığı (PRF-AN-04, K-065): hiçbir birimde eksi değer olmaz; Yüzde 0–100 arasındadır."""
    if value is None:
        return None
    if value < 0:
        return f"{field}: değer eksi olamaz"
    if unit == "percent" and value > 100:
        return f"{field}: Yüzde biriminde değer 0–100 arasında olmalı"
    return None


PERIOD_MONTHS = {"monthly": 1, "quarterly": 3, "yearly": 12}
PERIOD_HINT = {"monthly": "ayın ilk günü olmalı (ör. 2026-10-01)",
               "quarterly": "çeyreğin ilk günü olmalı (1 Ocak, 1 Nisan, 1 Temmuz veya 1 Ekim)",
               "yearly": "yılın ilk günü olmalı (1 Ocak)"}
PERIOD_NAME = {"monthly": "Aylık", "quarterly": "Üç aylık", "yearly": "Yıllık"}
UNIT_TEXT = {"percent": "%", "hours": "saat", "minutes": "dakika", "count": "adet"}


def _sla_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    if current is None or {"unit", "target_value"} & set(data):
        problem = value_problem(merged.get("unit") or "percent", merged.get("target_value"), "target_value")
        if problem:
            raise crud.Invalid(problem)


def _measurement(db, data, current, principal):
    """Ölçüm kuralları (PRF-AN-04, K-065): pasif SLA'ya ölçüm girilmez; dönem başlangıcı SLA dönemine hizalıdır ve
    gelecekte olamaz; değer birimin aralığındadır. Hedef sonucu sunucuda hesaplanır."""
    _source(data, current, principal)
    sla = crud.get(db, SLAS, data["sla_id"])
    if current is None and not sla["active"]:
        raise crud.Invalid(f"sla_id: {sla['code']} pasif; pasif SLA'ya ölçüm girilmez. Ölçüm gerekiyorsa önce SLA'yı "
                           "etkinleştirin")
    start = date.fromisoformat(str(data["period_start"])[:10])
    if start.day != 1 or (start.month - 1) % PERIOD_MONTHS.get(sla["period"], 1):
        raise crud.Invalid(f"period_start: {PERIOD_NAME.get(sla['period'], 'Aylık')} SLA'da dönem başlangıcı "
                           f"{PERIOD_HINT.get(sla['period'], PERIOD_HINT['monthly'])}")
    if start > date.today():
        raise crud.Invalid("period_start: Henüz başlamamış döneme ölçüm girilmez")
    problem = value_problem(sla["unit"], data["actual_value"], "actual_value")
    if problem:
        raise crud.Invalid(problem)
    data["met"] = _met(sla, data["actual_value"])
    data["recorded_by"] = principal.username if principal else "system"
    data["recorded_at"] = utcnow()


def _measurement_created(db, record_id, data, principal):
    if not data.get("met"):
        missed(db, record_id, principal)


def missed(db, measurement_id, principal):
    """Hedefi tutmayan ölçüm (PRF-AN-05, K-065): `sla.missed_event` açıksa olay günlüğüne bir "SLA ihlali" olayı yazar
    (referans SLA kodu ve dönem; aynı referansla ikinci olay açılmaz) ve angajmanın iş sahibine ve tedarikçinin ilişki
    sahibine `sla.missed` bildirimi gönderir. Sistem yolu (principal None: demo yüklemesi, geçmiş veri) bildirim
    göndermez, olayı yine yazar. Dönüş: açılan olayın numarası (yoksa None)."""
    m = one(db, "SELECT * FROM tdr_sla_measurements WHERE id=?", (measurement_id,))
    if not m or m["met"]:
        return None
    info = one(db, """SELECT d.code, d.name, d.unit, d.target_value, d.direction, d.engagement_id, e.code AS engagement_code,
        e.supplier_id, e.business_owner, s.owner AS supplier_owner, s.name AS supplier_name FROM tdr_sla_definitions d
        JOIN tdr_engagements e ON e.id=d.engagement_id JOIN tdr_suppliers s ON s.id=e.supplier_id WHERE d.id=?""",
               (m["sla_id"],))
    period = str(m["period_start"])[:10]
    reference = breach_reference(info["code"], period)
    unit = UNIT_TEXT.get(info["unit"], "")
    target = ("en az" if info["direction"] == "higher_better" else "en çok") + f" {float(info['target_value']):g} {unit}"
    summary = (f"{info['code']} {info['name']}: {period} döneminde gerçekleşen {float(m['actual_value']):g} {unit}, "
               f"hedef {target}.")
    event_id = None
    if policy(db, "sla.missed_event", True) is True and not _same_reference(db, info["supplier_id"], reference):
        event_id = crud.insert(db, EVENTS, {
            "supplier_id": info["supplier_id"], "engagement_id": info["engagement_id"], "event_type": "sla_breach",
            "severity": "medium", "occurred_at": period, "reference": reference, "source": m["source"],
            "description": summary + " SLA ölçümünden kendiliğinden açıldı."}, SYSTEM)
        audit.log(db, SYSTEM, "CREATE", EVENTS.name, event_id, {"reference": reference, "measurement_id": m["id"]},
                  description="Hedefi tutmayan SLA ölçümünden kendiliğinden açıldı (sla.missed_event)")
    actor = principal.username if principal is not None and principal.auth_type in HUMAN else None
    users = [u for u in dict.fromkeys((info["business_owner"], info["supplier_owner"])) if u and u != actor]
    if users and principal is not None:
        from .. import notify
        notify.enqueue(db, "sla.missed", f"SLA hedefi tutmadı: {info['code']} · {info['supplier_name']}",
                       summary + f"\n\nAngajman: {info['engagement_code']}. "
                       + ("Olay günlüğüne SLA ihlali olarak yazıldı." if event_id else
                          "Olay günlüğünde bu dönemin SLA ihlali kaydını gözden geçirin.")
                       + " Tekrarlıyorsa tedarikçiyle düzeltici eylemi görüşün.",
                       users=users, link=f"#/r/sla_measurements/{m['id']}", object_type="sla_measurements",
                       object_id=m["id"], dedupe=f"sla.missed:{m['id']}")
    return event_id


def breach_reference(sla_code, period):
    """Ölçümden doğan SLA ihlali olayının referansı: SLA kodu ve dönem başlangıcı (ör. SLA-0003:2026-10-01)."""
    return f"{sla_code}:{str(period)[:10]}"


def correct_measurement(c):
    """Ölçüm düzeltmesi (PRF-AN-02): gerekçe zorunlu (en az 20 karakter); eski ve yeni değer, hedef sonucu ve kaynak
    değişmez düzeltme satırına yazılır. MCP anahtarı yalnızca MCP'nin yazdığı ölçümü düzeltir; kişinin düzelttiği ölçümün
    kaynağı "Elle" olur (kaynak sistemdeki değer artık geçerli değildir)."""
    authz.check(c.principal, MEASUREMENTS, "write")
    measurement = crud.get(c.db, MEASUREMENTS, c.params["id"])
    crud.check_scope(c.db, MEASUREMENTS, c.principal, measurement)
    machine = c.principal.auth_type == "api_key"
    if machine and measurement["source"] != "mcp":
        raise crud.Forbidden("MCP anahtarı yalnızca MCP'nin yazdığı ölçümü düzeltebilir")
    value = c.body.get("actual_value")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise crud.Invalid("actual_value: yeni değer sayı olmalı")
    reason = c.body.get("reason")
    if not isinstance(reason, str) or len(reason.strip()) < 20 or len(reason) > 2000:
        raise crud.Invalid("reason: Düzeltme gerekçesini yazın (en az 20 karakter): neden yanlıştı, doğru değer nereden geldi?")
    note = c.body.get("note")
    if note is not None and (not isinstance(note, str) or len(note) > 2000):
        raise crud.Invalid("note: en fazla 2000 karakter")
    if float(value) == float(measurement["actual_value"]):
        raise crud.Conflict("Yeni değer kayıtlı değerle aynı; düzeltme gerekmiyor")
    problem = value_problem(crud.get(c.db, SLAS, measurement["sla_id"])["unit"], value, "actual_value")
    if problem:
        raise crud.Invalid(problem)
    apply_correction(c.db, c.principal, measurement, value, reason.strip(), note)
    return crud.get(c.db, MEASUREMENTS, measurement["id"])


def apply_correction(db, principal, measurement, value, reason, note=None):
    """Doğrulanmış düzeltmeyi yazar: değişmez düzeltme satırı, ölçümün yeni değeri ve hedef sonucu, denetim izi.
    Kaynak: MCP anahtarıyla "mcp", kişiyle "manual". Dönüş: düzeltme satırının numarası."""
    sla = crud.get(db, SLAS, measurement["sla_id"])
    met, now = _met(sla, value), utcnow()
    source = "mcp" if principal.auth_type == "api_key" else "manual"
    correction = db.execute(
        "INSERT INTO tdr_sla_measurement_corrections (measurement_id, old_value, new_value, old_met, new_met, old_source, "
        "source, reason, corrected_by, corrected_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (measurement["id"], measurement["actual_value"], value, measurement["met"], met, measurement["source"], source,
         reason, principal.username, now)).lastrowid
    db.execute("UPDATE tdr_sla_measurements SET actual_value=?, met=?, source=?, note=?, corrected_by=?, corrected_at=? "
               "WHERE id=?", (value, met, source, note if note is not None else measurement["note"],
                              principal.username, now, measurement["id"]))
    audit.log(db, principal, "CORRECT", MEASUREMENTS.name, measurement["id"],
              {"actual_value": [measurement["actual_value"], value], "met": [measurement["met"], met],
               "source": [measurement["source"], source], "reason": reason, "correction_id": correction})
    if measurement["met"] and not met:              # düzeltmeyle hedefin altına düştü (PRF-AN-05)
        missed(db, measurement["id"], principal)
    return correction


def _same_supplier(db, data, current):
    """Seçilen angajman kayıttaki tedarikçiye ait olmalı (PRF-AN-07)."""
    merged = {**(current or {}), **data}
    if not merged.get("engagement_id"):
        return
    if current is not None and "engagement_id" not in data and "supplier_id" not in data:
        return
    engagement = one(db, "SELECT code, supplier_id FROM tdr_engagements WHERE id=?", (merged["engagement_id"],))
    if engagement and engagement["supplier_id"] != merged.get("supplier_id"):
        raise crud.Invalid(f"engagement_id: {engagement['code']} angajmanı seçilen tedarikçiye ait değil; aynı "
                           "tedarikçinin angajmanını seçin veya angajmanı boş bırakın")


def _same_reference(db, supplier_id, reference, exclude=0):
    return one(db, "SELECT id, event_type, occurred_at FROM tdr_performance_events WHERE supplier_id=? AND id<>? AND "
                   "tdr_fold(reference)=tdr_fold(?) ORDER BY id LIMIT 1", (supplier_id, exclude, reference))


def _event(db, data, current, principal):
    _source(data, current, principal)
    _same_supplier(db, data, current)
    if current is None:
        data["recorded_by"] = principal.username if principal else "system"
    # PRF-AN-09 (K-065): dış referans (ör. ITSM olay numarası) aynı tedarikçide tekildir; kaynağı ne olursa olsun aynı
    # olay ikinci kez sayılmaz. MCP 409 yanıtındaki olay numarasıyla var olan kaydı günceller.
    merged = {**(current or {}), **data}
    if merged.get("reference") and (current is None or {"reference", "supplier_id"} & set(data)):
        db.lock("performance_event:reference")
        same = _same_reference(db, merged["supplier_id"], merged["reference"], (current or {}).get("id", 0))
        if same:
            raise crud.Conflict(f"Bu tedarikçide {merged['reference']} referanslı olay zaten var (olay #{same['id']}); "
                                "aynı olayı ikinci kez kaydetmeyin, var olan kaydı güncelleyin")


def _own_draft(review, principal):
    """Taslağı yalnızca değerlendiren (veya Yönetici) değiştirir; onay bekleyen ve tamamlanmış değerlendirme değişmez."""
    if review["status"] == "completed":
        raise crud.Conflict("Tamamlanmış değerlendirme ve puanları değiştirilemez; düzeltme için yerine geçen "
                            "yeni değerlendirme açın")
    if review["status"] == "submitted":
        raise crud.Conflict("Onay bekleyen değerlendirme ve puanları değiştirilemez; onaylayan iade ederse yeniden "
                            "düzenlenir")
    if principal is not None and principal.role != "ADMIN" and principal.username != review["reviewer"]:
        raise crud.Forbidden("Taslak değerlendirmeyi yalnızca değerlendiren kişi değiştirir")


def _review_period(data, current):
    """Dönem kuralları (PRF-AN-12, K-065): bitiş başlangıçtan önce olamaz ve gelecekte olamaz (değerlendirme biten
    dönem içindir; ileri tarihli bitiş takvimdeki vadeyi ötelerdi)."""
    if current is not None and not {"period_start", "period_end"} & set(data):
        return
    merged = {**(current or {}), **data}
    start, end = str(merged.get("period_start") or "")[:10], str(merged.get("period_end") or "")[:10]
    if start and end and end < start:
        raise crud.Invalid("period_end: Dönem bitişi dönem başlangıcından önce olamaz")
    if end and end > date.today().isoformat():
        raise crud.Invalid("period_end: Dönem bitişi bugünden sonra olamaz; değerlendirme sona ermiş (veya bugün biten) "
                           "dönem için yapılır")


def _review(db, data, current, principal):
    _same_supplier(db, data, current)
    _review_period(data, current)
    if "outcome" in data or "action_plan" in data:
        _outcome_text(data)
    if current is None:
        data["reviewer"] = principal.username if principal else "system"
        data["status"] = "draft"
        if data.get("supersedes_id"):
            old = one(db, "SELECT id, supplier_id, status FROM tdr_performance_reviews WHERE id=?", (data["supersedes_id"],))
            if not old or old["status"] != "completed" or old["supplier_id"] != data.get("supplier_id"):
                raise crud.Invalid("Yerine geçilen değerlendirme aynı tedarikçinin tamamlanmış değerlendirmesi olmalı")
            if one(db, "SELECT 1 AS x FROM tdr_performance_reviews WHERE supersedes_id=?", (old["id"],)):
                raise crud.Conflict("Bu değerlendirmenin yerine geçen bir değerlendirme zaten var")
            if len(str(data.get("correction_reason") or "").strip()) < 20:
                raise crud.Invalid("Düzeltme gerekçesini yazın (en az 20 karakter)")
        elif data.get("correction_reason"):
            raise crud.Invalid("Düzeltme gerekçesi yalnızca yerine geçen değerlendirmede yazılır")
        return
    _own_draft(current, principal)
    if "supersedes_id" in data and data["supersedes_id"] != current["supersedes_id"]:
        raise crud.Invalid("Yerine geçilen değerlendirme sonradan değiştirilemez")


def _score(db, data, current, principal):
    score = {**(current or {}), **data}.get("score")
    if type(score) is not int or not 1 <= score <= 5:
        raise crud.Invalid("Puan 1-5 aralığında tamsayı olmalı")
    review = one(db, "SELECT id, status, reviewer FROM tdr_performance_reviews WHERE id=?",
                 ({**(current or {}), **data}.get("review_id"),))
    if review:
        _own_draft(review, principal)
    if current is not None and "review_id" in data and data["review_id"] != current["review_id"]:
        raise crud.Invalid("Puan başka değerlendirmeye taşınamaz")
    if current is None or data.get("criterion_id") not in (None, current["criterion_id"]):     # PRF-AN-13 (K-065)
        criterion = one(db, "SELECT name, active FROM tdr_review_criteria WHERE id=?", (data.get("criterion_id"),))
        if criterion and not criterion["active"]:
            raise crud.Invalid(f"criterion_id: «{criterion['name']}» kriteri pasif; pasif kritere puan girilmez")


def _criterion(db, data, current, principal):
    """Kriter ağırlığı 1–100 tamsayıdır (PRF-AN-13, K-065): 0 veya eksi ağırlık karnedeki ağırlıklı ortalamayı bozar."""
    if current is None or "weight" in data:
        weight = data.get("weight", 1 if current is None else current["weight"])
        if type(weight) is not int or not 1 <= weight <= 100:
            raise crud.Invalid("weight: Ağırlık 1–100 arasında tamsayı olmalı")


def _outcome_text(data):
    if data.get("outcome") is not None and data["outcome"] not in OUTCOMES:
        raise crud.Invalid("outcome şunlardan biri olmalı: " + ", ".join(OUTCOMES))
    plan = data.get("action_plan")
    if plan is not None and (not isinstance(plan, str) or len(plan) > 5000):
        raise crud.Invalid("action_plan: en fazla 5000 karakter metin olmalı")


def missing_criteria(db, review_id):
    """Değerlendirmede puanı girilmemiş etkin kriterler (PRF-AN-12)."""
    return [r["name"] for r in rows(db, """SELECT name FROM tdr_review_criteria k WHERE active=1 AND NOT EXISTS
        (SELECT 1 FROM tdr_review_scores s WHERE s.review_id=? AND s.criterion_id=k.id) ORDER BY code""", (review_id,))]


def approval_outcomes(db):
    value = policy(db, "review.approval_outcomes", DEFAULT_POLICIES["review.approval_outcomes"][0])
    return set(value) if isinstance(value, list) else set(DEFAULT_POLICIES["review.approval_outcomes"][0])


def complete_review(c):
    """Taslak değerlendirmeyi tamamlar (PRF-AN-11, 12, 14; K-048, K-065). Gövde: {"outcome", "action_plan"}.
    - Sonuç kararı zorunludur; Devam dışındaki kararda yapılacak eylem (en az 10 karakter) yazılır.
    - `review.require_all_criteria` açıksa tüm etkin kriterler puanlanmış olmalıdır; değilse en az bir puan yeter.
    - Karar `review.approval_outcomes` içindeyse değerlendirme "Onay bekliyor" olur; değerlendiren dışındaki bir
      Tedarikçi Yöneticisi veya Yönetici onaylar ya da iade eder. Değilse doğrudan tamamlanır.
    Tamamlanan değerlendirme puanlarıyla birlikte değişmez olur; yerine geçtiği değerlendirme karnede artık sayılmaz."""
    authz.require_human(c.principal)
    authz.check(c.principal, REVIEWS, "write")
    review = crud.get(c.db, REVIEWS, c.params["id"])
    crud.check_scope(c.db, REVIEWS, c.principal, review)
    _own_draft(review, c.principal)
    decision = {k: c.body[k] for k in ("outcome", "action_plan") if k in c.body}
    if isinstance(decision.get("action_plan"), str):
        decision["action_plan"] = decision["action_plan"].strip() or None
    _outcome_text(decision)
    outcome = decision.get("outcome", review["outcome"])
    plan = decision.get("action_plan", review["action_plan"])
    if outcome not in OUTCOMES:
        raise crud.Invalid("outcome: Sonuç kararını seçin: Devam, Geliştirme planı, Uyarı veya Çıkış önerisi")
    if outcome != "continue" and len((plan or "").strip()) < 10:
        raise crud.Invalid(f"action_plan: {OUTCOME_LABELS[outcome]} kararında yapılacak eylemi yazın (en az 10 karakter): "
                           "ne yapılacak, kim, ne zamana kadar?")
    scores = one(c.db, "SELECT COUNT(*) AS n FROM tdr_review_scores WHERE review_id=?", (review["id"],))["n"]
    if not scores:
        raise crud.Invalid("Tamamlamadan önce en az bir kriter puanı girin")
    if policy(c.db, "review.require_all_criteria", True) is True:
        missing = missing_criteria(c.db, review["id"])
        if missing:
            raise crud.Invalid("Tamamlamadan önce tüm etkin kriterleri puanlayın; eksik: " + ", ".join(missing))
    now = utcnow()
    if outcome in approval_outcomes(c.db):
        c.db.execute("UPDATE tdr_performance_reviews SET status='submitted', submitted_at=?, outcome=?, action_plan=?, "
                     "return_note=NULL WHERE id=?", (now, outcome, plan, review["id"]))
        audit.log(c.db, c.principal, "SUBMIT", REVIEWS.name, review["id"],
                  {"scores": scores, "outcome": outcome, "action_plan": plan, "supersedes_id": review["supersedes_id"]})
        _notify_review(c.db, review["id"], "submitted", c.principal)
    else:
        c.db.execute("UPDATE tdr_performance_reviews SET status='completed', completed_at=?, outcome=?, action_plan=?, "
                     "return_note=NULL WHERE id=?", (now, outcome, plan, review["id"]))
        audit.log(c.db, c.principal, "COMPLETE", REVIEWS.name, review["id"],
                  {"scores": scores, "outcome": outcome, "action_plan": plan, "supersedes_id": review["supersedes_id"]})
    return crud.get(c.db, REVIEWS, review["id"])


def _decider(c):
    """Onay ve iade (PRF-AN-14): Tedarikçi Yöneticisi veya Yönetici; değerlendiren kendi değerlendirmesine karar veremez."""
    authz.require_human(c.principal)
    authz.require(c.principal, "manage")
    authz.check(c.principal, REVIEWS, "write")
    review = crud.get(c.db, REVIEWS, c.params["id"])
    if review["status"] != "submitted":
        raise crud.Conflict("Yalnızca onay bekleyen değerlendirmeye karar verilir")
    if review["reviewer"] == c.principal.username:
        raise crud.Forbidden("Değerlendiren kendi değerlendirmesini onaylayamaz veya iade edemez (dört göz); başka bir "
                             "Tedarikçi Yöneticisi veya Yönetici karar verir")
    note = c.body.get("note")
    if note is not None and (not isinstance(note, str) or len(note) > 2000):
        raise crud.Invalid("note: en fazla 2000 karakter")
    return review, (note or "").strip()


def approve_review(c):
    review, note = _decider(c)
    now = utcnow()
    c.db.execute("UPDATE tdr_performance_reviews SET status='completed', completed_at=?, approved_by=?, approved_at=? "
                 "WHERE id=?", (now, c.principal.username, now, review["id"]))
    audit.log(c.db, c.principal, "APPROVE", REVIEWS.name, review["id"],
              {"outcome": review["outcome"], "reviewer": review["reviewer"], "note": note or None})
    _notify_review(c.db, review["id"], "approved", c.principal, note)
    return crud.get(c.db, REVIEWS, review["id"])


def return_review(c):
    review, note = _decider(c)
    if len(note) < 10:
        raise crud.Invalid("note: İade gerekçesini yazın (en az 10 karakter); değerlendirene iletilir")
    c.db.execute("UPDATE tdr_performance_reviews SET status='draft', submitted_at=NULL, return_note=? WHERE id=?",
                 (note, review["id"]))
    audit.log(c.db, c.principal, "RETURN", REVIEWS.name, review["id"],
              {"outcome": review["outcome"], "reviewer": review["reviewer"], "note": note})
    _notify_review(c.db, review["id"], "returned", c.principal, note)
    return crud.get(c.db, REVIEWS, review["id"])


def _notify_review(db, review_id, step, principal, note=""):
    """`review.approval` bildirimi: onaya gönderilince Tedarikçi Yöneticileri ve Yöneticilere (değerlendiren hariç);
    onay veya iadede değerlendirene ve tedarikçinin ilişki sahibine."""
    from .. import notify
    r = one(db, """SELECT r.id, r.reviewer, r.outcome, r.action_plan, r.period_start, r.period_end, s.name AS supplier,
        s.owner FROM tdr_performance_reviews r JOIN tdr_suppliers s ON s.id=r.supplier_id WHERE r.id=?""", (review_id,))
    period = f"{str(r['period_start'])[:10]} – {str(r['period_end'])[:10]}"
    decision = OUTCOME_LABELS.get(r["outcome"], r["outcome"])
    if step == "submitted":
        users = [u for u in authz.role_holders(db, ("ADMIN", "SUPPLIER_MANAGER")) if u != r["reviewer"]]
        subject = f"Performans değerlendirmesi onay bekliyor: {r['supplier']}"
        body = (f"{r['reviewer']} {r['supplier']} için {period} dönemi değerlendirmesini tamamladı. Sonuç kararı: "
                f"{decision}.\n\nEylem: {r['action_plan'] or '—'}\n\nOnaylayın veya gerekçeyle iade edin (dört göz).")
    else:
        users = [u for u in dict.fromkeys((r["reviewer"], r["owner"])) if u and u != principal.username]
        verb = "onaylandı" if step == "approved" else "iade edildi"
        subject = f"Performans değerlendirmesi {verb}: {r['supplier']}"
        body = (f"{r['supplier']} için {period} dönemi değerlendirmesi ({decision}) {principal.username} tarafından "
                f"{verb}." + (f"\n\nNot: {note}" if note else "")
                + ("\n\nTaslağı düzeltip yeniden tamamlayın." if step == "returned" else ""))
    if users:
        notify.enqueue(db, "review.approval", subject, body, users=users, link=f"#/r/performance_reviews/{review_id}",
                       object_type="performance_reviews", object_id=review_id,
                       dedupe=f"review.approval:{review_id}:{step}:{utcnow()}")


COUNTED_REVIEW = ("r.status='completed' AND NOT EXISTS (SELECT 1 FROM tdr_performance_reviews n "
                  "WHERE n.supersedes_id=r.id AND n.status='completed')")


MEASUREMENTS.before_save = _measurement
MEASUREMENTS.after_insert = _measurement_created
SLAS.before_save = _sla_rules
CRITERIA.before_save = _criterion
SLAS.scope = lambda db, record: engagement_units(db, record.get("engagement_id"))
MEASUREMENTS.scope = via("sla_definitions", "sla_id")
CORRECTIONS.scope = via("sla_measurements", "measurement_id")
EVENTS.scope = engagement_or_supplier
RESOURCES["performance_reviews"].scope = engagement_or_supplier
RESOURCES["review_scores"].scope = via("performance_reviews", "review_id")
EVENTS.before_save = _event
RESOURCES["performance_reviews"].before_save = _review
firms.require_supplier(EVENTS, "Performans olayı")                       # K-044
firms.require_supplier(RESOURCES["performance_reviews"], "Performans değerlendirmesi")
RESOURCES["review_scores"].before_save = _score


def scorecard(c):
    """Tedarikçinin son 12 aylık özeti: SLA başarı oranı, ağırlıklı değerlendirme puanı, olay sayıları."""
    authz.check(c.principal, RESOURCES["suppliers"], "read")
    sid = c.params["id"]
    crud.get(c.db, RESOURCES["suppliers"], sid)
    since = today(months=-12)
    sla = one(c.db, """SELECT COUNT(*) AS total, COALESCE(SUM(m.met), 0) AS met FROM tdr_sla_measurements m
        JOIN tdr_sla_definitions d ON d.id=m.sla_id JOIN tdr_engagements e ON e.id=d.engagement_id
        WHERE e.supplier_id=? AND m.period_start >= ?""", (sid, since))
    sla["rate"] = round(100 * sla["met"] / sla["total"], 1) if sla["total"] else None
    sla["thresholds"] = rate_thresholds(c.db)
    review = one(c.db, """SELECT SUM(s.score * k.weight) AS weighted, SUM(k.weight) AS weights,
        COUNT(DISTINCT r.id) AS reviews FROM tdr_review_scores s
        JOIN tdr_performance_reviews r ON r.id=s.review_id JOIN tdr_review_criteria k ON k.id=s.criterion_id
        WHERE r.supplier_id=? AND r.period_end >= ? AND """ + COUNTED_REVIEW, (sid, since))
    weighted, weights = review.pop("weighted"), review.pop("weights")
    review["score"] = round(weighted / weights, 2) if weights else None
    events = rows(c.db, """SELECT event_type, COUNT(*) AS count FROM tdr_performance_events
        WHERE supplier_id=? AND occurred_at >= ? GROUP BY event_type ORDER BY count DESC""", (sid, since))
    # PRF-AN-10 (K-065): Firma 360 olay özetini önem ve türe göre gösterir
    severity = rows(c.db, """SELECT severity, COUNT(*) AS count FROM tdr_performance_events
        WHERE supplier_id=? AND occurred_at >= ? GROUP BY severity""", (sid, since))
    card = {"supplier_id": sid, "sla": sla, "review": review, "events": events, "events_by_severity": severity,
            "events_total": sum(e["count"] for e in events)}
    # PRF-AN-36 (K-065): son anket kampanyası puanı; anket sonucudur, kampanya okuma izni ister (MCP okuyamaz)
    if c.app.enabled("surveys") and _may_read(c.principal, "survey_campaigns"):
        from .surveys import latest_supplier_score
        card["survey"] = latest_supplier_score(c.db, sid, since)
    return card


def _may_read(principal, name):
    try:
        authz.check(principal, RESOURCES[name], "read")
        return principal.role != "MACHINE"
    except crud.Forbidden:
        return False


def register(app):
    app.route("GET", API + "/suppliers/{id}/scorecard", scorecard)
    app.route("POST", API + "/performance_reviews/{id}/complete", complete_review)
    app.route("POST", API + "/performance_reviews/{id}/approve", approve_review)
    app.route("POST", API + "/performance_reviews/{id}/return", return_review)
    app.route("POST", API + "/sla_measurements/{id}/correct", correct_measurement)


def seed(db):
    for code, (value, description) in DEFAULT_POLICIES.items():      # öneri; Yönetici Politika Parametreleri'nden değiştirir
        db.execute("INSERT INTO tdr_policies (code, value_json, description) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                   (code, json.dumps(value), description))
    criteria = RESOURCES["review_criteria"]
    for name, weight in (("Hizmet ve Ürün Kalitesi", 3), ("Zamanında Teslim", 3), ("İletişim ve Çözüm Hızı", 2),
                         ("Ticari Uyum", 1), ("Güvenlik ve Uyum", 2)):     # öneri; adla tekil, kod sunucuda
        if not one(db, "SELECT id FROM tdr_review_criteria WHERE name=?", (name,)):
            crud.insert(db, criteria, {"name": name, "weight": weight})
