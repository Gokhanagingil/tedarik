"""Güvence (üçüncü hat) — grc modülünün parçası (K-026).

- Kanıt talepleri (PBC): denetçi kontrol başına talep açar (entegre test planından toplu), talep kişiye atanır, kişi
  kanıtı yükler veya mevcut güncel kanıtı gösterir, denetçi kabul eder veya gerekçeyle iade eder. Kabul edilen kanıt
  denetime ve kontrole bağlanır; bir kanıt kontrolün eşlendiği tüm standart maddelerine sayılır.
- Çalışma kâğıtları: test adımı, örneklem, sonuç; hazırlayan "gözden geçirmeye gönder" der, hazırlayandan farklı bir
  denetçi onaylar veya iade eder (IIA 2340). Politika açıksa gözden geçirilmemiş kâğıt denetimin tamamlanmasını engeller.
- Yönetim yanıtı: bulguya yönetimin yanıtı (katılıyor / kısmen / katılmıyor, eylem planı, hedef tarih).
- Denetim raporu: kapsam, sonuç, bulgular (standartlar arası etki), yönetim yanıtları, test sonuçları; yazdırılabilir.
- Risk bazlı yıllık denetim planı: denetim evreni (süreç, şirket, tedarikçi, uygulama, standart, birim), öncelik puanı
  (doğal risk, açık riskler, açık bulgular, son denetimden geçen süre), plan kalemleri ve plan–gerçekleşme.
- Sertifikalar: belgelendirme ve gözetim denetimi takibi; süresi yaklaşınca hatırlatma.
- Dış denetçi: süreli hesap ve denetim kapsamı (auth.py, http.py).
- K-068 (Bölüm 06): plan kapasitesi ve onay gerekçesi, puan ağırlıkları politikada, program hedefi/riski/gözden
  geçirmesi ve denetçi yetkinlik kaydı, ekip tarafsızlığı uyarısı, kâğıt–test sonucu bağı, rapor yayımlama ve dağıtım
  kaydı, bulgu yanıt süresi/gecikme hatırlatması/katılmama yükseltmesi, sertifika süresinin kendiliğinden dolması.
"""
import hashlib
import json
from datetime import date, timedelta

from .. import audit, auth as authz, crud, files
from ..db import one, rows, utcnow
from ..http import API, MAX_UPLOAD_BODY
from ..labels import choice
from ..schema import RESOURCES, Resource, fk
from . import reminder
from .core import policy
from .grc import (ASSURANCE, AUDIT_COMPLETION_CHECKS, AUDIT_CONCLUDED_HOOKS, AUDIT_CONTEXT_EXTRAS, AUDIT_SEALED_HOOKS,
                  AUDIT_START_CHECKS, AUDITS, CONTRIBUTORS, EVIDENCE, FINDINGS,
                  RESULTS, _date, _evidence_links, _external, audit_scoped, audit_transitions, evidence_filter,
                  evidence_visible, store_file)

M = "grc"
SYSTEM = authz.Principal("system", "ADMIN", "system", "Zamanlanmış görev")

REQUESTS = Resource("evidence_requests", "Kanıt Talepleri", {
    "code": "TEXT UNIQUE", "title": "TEXT NOT NULL", "description": "TEXT", "audit_id": fk("audits", False),
    "control_id": fk("controls", False), "clause_id": fk("clauses", False), "assignee": "TEXT NOT NULL",
    "org_unit_id": fk("org_units", False), "due_date": "DATE NOT NULL", "status": "TEXT NOT NULL DEFAULT 'requested'",
    "evidence_id": fk("evidence", False), "response_note": "TEXT", "review_note": "TEXT", "requested_by": "TEXT",
    "submitted_by": "TEXT", "submitted_at": "TIMESTAMP", "reviewed_by": "TEXT", "reviewed_at": "TIMESTAMP",
    "accepted_version": "INTEGER", "accepted_sha256": "TEXT",   # DNT-AN-18: kabul edilen dosya sürümü dondurulur
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="KTT", code_yearly=True, search=("code", "title", "assignee"), write_roles=ASSURANCE,
    readonly=("status", "evidence_id", "response_note", "review_note", "requested_by", "submitted_by", "submitted_at",
              "reviewed_by", "reviewed_at", "accepted_version", "accepted_sha256"),
    enums={"status": ("requested", "submitted", "accepted", "rejected", "cancelled")})

WORKPAPERS = Resource("workpapers", "Çalışma Kâğıtları", {
    "code": "TEXT UNIQUE", "audit_id": fk("audits"), "control_id": fk("controls", False), "title": "TEXT NOT NULL",
    "objective": "TEXT", "procedure": "TEXT", "sample": "TEXT", "sample_size": "INTEGER", "exceptions_found": "INTEGER",
    "result": "TEXT", "conclusion": "TEXT", "preparer": "TEXT", "prepared_at": "TIMESTAMP",
    "execution_id": fk("executions", False),        # DNT-AN-12 (K-068): kâğıdın dayandığı değiştirilemez test sonucu
    "status": "TEXT NOT NULL DEFAULT 'draft'", "reviewer": "TEXT", "reviewed_at": "TIMESTAMP", "review_note": "TEXT",
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="CKG", code_yearly=True, search=("code", "title"), write_roles=ASSURANCE,
    readonly=("status", "preparer", "prepared_at", "reviewer", "reviewed_at", "review_note"),
    enums={"result": RESULTS, "status": ("draft", "ready", "reviewed", "returned")})

UNIVERSE = Resource("audit_universe", "Denetim Evreni", {
    "code": "TEXT UNIQUE", "name": "TEXT NOT NULL", "entity_type": "TEXT NOT NULL DEFAULT 'process'",
    "process_id": fk("processes", False), "company_id": fk("companies", False), "supplier_id": fk("suppliers", False),
    "standard_id": fk("standards", False), "org_unit_id": fk("org_units", False),
    "ci_id": "INTEGER",          # DNT-AN-04 (K-068): uygulama öğesinin CMDB kaydı (CMDB modülü kapalı olabilir)
    "owner": "TEXT",
    "inherent_rating": "INTEGER NOT NULL DEFAULT 3", "frequency_months": "INTEGER NOT NULL DEFAULT 12",
    "description": "TEXT", "active": "INTEGER NOT NULL DEFAULT 1", "created_at": "TIMESTAMP NOT NULL",
    "updated_at": "TIMESTAMP"},
    module=M, code_prefix="DEV", write_roles=ASSURANCE,
    enums={"entity_type": ("process", "company", "supplier", "application", "standard", "org_unit", "other")})

PLANS = Resource("audit_plans", "Yıllık Denetim Planları", {
    "code": "TEXT UNIQUE", "year": "INTEGER NOT NULL UNIQUE", "title": "TEXT NOT NULL", "status": "TEXT NOT NULL DEFAULT 'draft'",
    "capacity_days": "INTEGER", "approved_by": "TEXT", "approved_at": "TIMESTAMP", "notes": "TEXT",
    # DNT-AN-03/07 (K-068): onay gerekçesi (kapasite aşımı), program hedefleri ve riskleri, program gözden geçirmesi
    "approval_note": "TEXT", "objectives": "TEXT", "program_risks": "TEXT", "review_note": "TEXT",
    "reviewed_by": "TEXT", "reviewed_at": "TIMESTAMP",
    "created_by": "TEXT", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="DPL", search=("code", "title"), write_roles=ASSURANCE,
    readonly=("status", "approved_by", "approved_at", "created_by", "approval_note", "review_note", "reviewed_by",
              "reviewed_at"), enums={"status": ("draft", "approved", "closed")})

# DNT-AN-07 (K-068): denetçi yetkinlik kaydı (ISO 19011 md. 7); ekip seçiminde uyarı üretir, engellemez
COMPETENCES = Resource("auditor_competences", "Denetçi Yetkinlikleri", {
    "username": "TEXT NOT NULL", "standard_id": fk("standards", False),
    "competence": "TEXT NOT NULL DEFAULT 'auditor'", "qualification": "TEXT", "valid_until": "DATE", "notes": "TEXT",
    "active": "INTEGER NOT NULL DEFAULT 1", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, search=("username", "qualification"), write_roles={"ADMIN"},
    enums={"competence": ("lead_auditor", "auditor", "technical_expert", "trainee")})

PLAN_ITEMS = Resource("audit_plan_items", "Denetim Planı Kalemleri", {
    "plan_id": fk("audit_plans", cascade=True), "universe_id": fk("audit_universe"), "quarter": "TEXT NOT NULL DEFAULT 'Q1'",
    "audit_id": fk("audits", False), "status": "TEXT NOT NULL DEFAULT 'planned'", "priority_score": "REAL",
    "planned_days": "INTEGER", "rationale": "TEXT", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, unique=(("plan_id", "universe_id"),), search=("rationale",), write_roles=ASSURANCE,
    enums={"quarter": ("Q1", "Q2", "Q3", "Q4"), "status": ("planned", "deferred", "cancelled")})

CERTIFICATIONS = Resource("certifications", "Sertifikalar", {
    "code": "TEXT UNIQUE", "title": "TEXT NOT NULL", "standard_id": fk("standards", False),
    "company_id": fk("companies", False), "certification_body": "TEXT", "certificate_no": "TEXT", "scope": "TEXT",
    "issued_on": "DATE", "expires_on": "DATE NOT NULL", "next_surveillance": "DATE",
    "status": "TEXT NOT NULL DEFAULT 'active'", "evidence_id": fk("evidence", False), "last_audit_id": fk("audits", False),
    "owner": "TEXT", "notes": "TEXT", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="SRT", search=("code", "title", "certificate_no"), write_roles={"ADMIN", "AUDITOR"},
    enums={"status": ("active", "suspended", "expired", "withdrawn")})

DEFAULT_POLICIES = {
    "audit.require_workpaper_review": (True, "Gözden geçirilmemiş çalışma kâğıdı varken denetim tamamlanamaz (IIA 2340)."),
    "evidence_request.default_days": (10, "Kanıt talebinde varsayılan teslim süresi (gün)."),
    "certification.warning_days": (90, "Sertifika bitişinden bu kadar gün önce hatırlatma gönderilir."),
    # K-068 (Bölüm 06)
    "audit_plan.weights": ({"inherent": 8, "risk": 30, "finding": 3, "finding_max": 15, "overdue": 15},
                           "Denetim önceliği puanı ağırlıkları: doğal risk derecesi başına puan, en yüksek açık riskin "
                           "(25 üzerinden) en çok puanı, açık bulgu başına puan ve üst sınırı, gecikmenin en çok puanı "
                           "(DNT-AN-05)."),
    "audit_plan.selection": ({"min_score": 45, "max_items": 12, "default_days": 10},
                             "Plan önerisi: denetimi gelmemiş öğenin plana girmesi için en düşük puan, bir öneride en çok "
                             "kalem ve süresi yazılmamış kalemin varsayılan adam-günü (DNT-AN-03/05)."),
    "audit.independence": ("warn", "Denetim ekibinde tarafsızlık çakışması (denetlenen sürecin sahibi, birimi, kapsamdaki "
                                   "kontrolün sahibi veya uygulayıcısı) bulunursa: warn uyarır, block denetimin "
                                   "başlatılmasını ve tamamlanmasını engeller (ISO 9001 md. 9.2.2, DNT-AN-09)."),
    "finding.response_days": (14, "Yönetim yanıtı istenirken varsayılan yanıt süresi (gün); süre geçince bulgu sahibine "
                                  "her gün hatırlatılır (DNT-AN-27)."),
    "finding.disagreement_escalation": (True, "Bulgu sahibi \"Katılmıyor\" yanıtı verince bulgu Yöneticinin kararına "
                                              "yükselir: bulgu sürdürülür veya risk kabul edilir (DNT-AN-27)."),
}
PLAN_WEIGHTS_DEFAULT = DEFAULT_POLICIES["audit_plan.weights"][0]
PLAN_SELECTION_DEFAULT = DEFAULT_POLICIES["audit_plan.selection"][0]


def _keyed_policy(db, code, default):
    value = policy(db, code, default)
    return value if isinstance(value, dict) and set(value) == set(default) else dict(default)


def _today():
    return date.today().isoformat()


def _notify(db, *args, **kw):
    from .. import notify
    return notify.enqueue(db, *args, **kw)


# ------------------------------------------------------------------ kanıt talepleri

def _request_scope(db, record):
    return [record.get("org_unit_id")]


def _request_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    _date(merged.get("due_date"), "Teslim tarihi")
    if current is None:
        data["requested_by"] = principal.username if principal else "system"
        data["status"] = "requested"
    elif current["status"] in ("accepted", "cancelled") and set(data) - {"updated_at"}:
        raise crud.Conflict("Kabul edilmiş veya iptal edilmiş talep değiştirilemez")
    if merged.get("audit_id"):
        a = one(db, "SELECT status FROM tdr_audits WHERE id=?", (merged["audit_id"],))
        if a and a["status"] in ("closed", "cancelled") and current is None:
            raise crud.Conflict("Kapalı denetime kanıt talebi açılamaz")
    # DNT-AN-19 (K-068): denetimde kontrol başına tek açık talep; kural her kayıt yolunda (tekil ve toplu) geçerlidir
    if merged.get("audit_id") and merged.get("control_id") and merged.get("status", "requested") in OPEN_REQUEST and \
            (current is None or {"audit_id", "control_id"} & {k for k in data if data[k] != current.get(k)}):
        other = one(db, "SELECT code FROM tdr_evidence_requests WHERE audit_id=? AND control_id=? AND status IN "
                        "('requested','submitted','rejected') AND id<>?",
                    (merged["audit_id"], merged["control_id"], (current or {}).get("id") or 0))
        if other:
            raise crud.Conflict(f"Bu denetimde bu kontrol için açık kanıt talebi var ({other['code']}); "
                                "aynı kontrole ikinci talep açılmaz")


OPEN_REQUEST = ("requested", "submitted", "rejected")


REQUESTS.row_filter, REQUESTS.can_read = audit_scoped()
REQUESTS.before_save = _request_rules
REQUESTS.scope = _request_scope


def _request_text(db, control, audit_id):
    clauses = rows(db, """SELECT cl.code, s.code AS std FROM tdr_control_clauses m JOIN tdr_clauses cl ON cl.id=m.clause_id
        JOIN tdr_standards s ON s.id=cl.standard_id WHERE m.control_id=? ORDER BY s.code, cl.code""", (control["id"],))
    by_std = {}
    for c in clauses:
        by_std.setdefault(c["std"], []).append(c["code"])
    lines = [f"Kontrol: {control['code']} · {control['name']}"]
    if control.get("method"):
        lines.append(f"İstenen: {control['method']}")
    if control.get("expected_result"):
        lines.append(f"Beklenen: {control['expected_result']}")
    if by_std:
        lines.append("Bu kanıt şu maddelerin hepsine sayılır: " + "; ".join(f"{k} {', '.join(v)}" for k, v in by_std.items()))
    return "\n".join(lines)


def bulk_requests(c):
    """{audit_id, due_date?, items: [{control_id, assignee}]}: kontrol başına tek talep (entegre denetim)."""
    authz.require_human(c.principal)
    authz.check(c.principal, REQUESTS, "write")
    audit_row = crud.get(c.db, AUDITS, c.body.get("audit_id"))
    items = c.body.get("items")
    if not isinstance(items, list) or not items or len(items) > 300:
        raise crud.Invalid("items: 1–300 kalem gerekli")
    due = c.body.get("due_date") or (date.today() + timedelta(days=int(policy(c.db, "evidence_request.default_days", 10)))).isoformat()
    created, skipped = [], []
    for item in items:
        control = crud.get(c.db, RESOURCES["controls"], item.get("control_id"))
        assignee = str(item.get("assignee") or control.get("owner") or "").strip()
        if not assignee:
            raise crud.Invalid(f"{control['code']}: talep edilen kişi gerekli (kontrol sahibi boş)")
        if one(c.db, "SELECT id FROM tdr_evidence_requests WHERE audit_id=? AND control_id=? AND status IN "
                     "('requested','submitted','rejected')", (audit_row["id"], control["id"])):
            skipped.append(control["code"])
            continue
        rid = crud.insert(c.db, REQUESTS, {
            "title": f"Kanıt: {control['name']}"[:300], "description": _request_text(c.db, control, audit_row["id"]),
            "audit_id": audit_row["id"], "control_id": control["id"], "assignee": assignee,
            "org_unit_id": control.get("org_unit_id"), "due_date": item.get("due_date") or due}, c.principal)
        created.append(rid)
        req = crud.get(c.db, REQUESTS, rid)
        _notify(c.db, "evidence_request.assigned", f"Kanıt talebi: {req['title']}",
                f"{audit_row['code']} {audit_row['name']} denetimi için kanıt bekleniyor. Teslim: {req['due_date']}.\n\n"
                f"{req['description']}", users=[assignee], link=f"#/r/evidence_requests/{rid}",
                object_type="evidence_requests", object_id=rid)
    audit.log(c.db, c.principal, "CREATE", "evidence_requests", None, {"audit_id": audit_row["id"],
                                                                       "created": len(created), "skipped": skipped})
    return 201, {"created": created, "skipped": skipped}


def _can_respond(principal, req):
    return principal.role in ASSURANCE or principal.username == req["assignee"]


def candidates(c):
    """Talebe gösterilebilecek mevcut güncel kanıtlar (aynı kontrol): aynı kanıtı yeniden yüklememek için."""
    req = crud.get(c.db, REQUESTS, c.params["id"])
    authz.check(c.principal, REQUESTS, "read")
    if not req["control_id"] and not req["evidence_id"]:
        return []
    visible, args = evidence_filter(c.principal, "e")
    # aynı kontrolün güncel kanıtları ve bu talebe daha önce teslim edilip iade edilen kanıt (DNT-AN-17: bağ kabulde kurulur)
    return rows(c.db, f"""SELECT e.id, e.code, e.title, e.current_version, e.expires_at, e.period_end FROM tdr_evidence e
        WHERE (e.id=? OR e.id IN (SELECT m.evidence_id FROM tdr_evidence_controls m WHERE m.control_id=?))
        AND e.status='current' AND (e.expires_at IS NULL OR e.expires_at >= ?) AND {visible} ORDER BY e.id DESC LIMIT 20""",
                (req["evidence_id"] or 0, req["control_id"] or 0, _today(), *args))


def submit(c):
    """Talebi yanıtlar: mevcut kanıt (evidence_id) veya yeni dosya (file_name + content_base64) ve not."""
    authz.require_human(c.principal)
    req = crud.get(c.db, REQUESTS, c.params["id"])
    if not _can_respond(c.principal, req):
        raise crud.Forbidden("Talebi yalnızca atanan kişi veya denetçi yanıtlayabilir")
    if req["status"] not in ("requested", "rejected"):
        raise crud.Conflict("Bu talep yanıt beklemiyor")
    _require_open_audit(c.db, req)
    if c.body.get("evidence_id"):
        evidence = crud.get(c.db, EVIDENCE, c.body["evidence_id"])
        if not evidence_visible(c.principal, evidence, c.db):
            raise crud.NotFound("Kanıt bulunamadı")
        _check_existing_evidence(c.db, req, evidence)
        evidence_id = evidence["id"]
    else:
        binary = files.decode(dict(c.body))
        filename = c.body.get("file_name") or "kanit"
        files.valid_file(filename, binary)
        # yetki talep ataması üzerinden doğrulandı; birim kapsamı talebin birimidir (principal=None ile kapsam atlanır)
        evidence_id = crud.insert(c.db, EVIDENCE, {
            "title": (c.body.get("title") or req["title"])[:300], "description": c.body.get("note") or None,
            "confidentiality": c.body.get("confidentiality") or "internal", "org_unit_id": req["org_unit_id"],
            "period_start": c.body.get("period_start"), "period_end": c.body.get("period_end"),
            "expires_at": c.body.get("expires_at"), "created_by": c.principal.username}, None)
        store_file(c.db, evidence_id, filename, binary, c.principal.username)
    # DNT-AN-17: kanıt denetime ve kontrole teslimde değil kabulde bağlanır; iade edilen kanıt "güncel kanıt" sayılmaz
    c.db.execute("UPDATE tdr_evidence_requests SET status='submitted', evidence_id=?, response_note=?, submitted_by=?, "
                 "submitted_at=?, updated_at=? WHERE id=?",
                 (evidence_id, c.body.get("note"), c.principal.username, utcnow(), utcnow(), req["id"]))
    audit.log(c.db, c.principal, "SUBMIT", "evidence_requests", req["id"], {"evidence_id": evidence_id})
    _notify(c.db, "evidence_request.reviewed", f"Kanıt teslim edildi: {req['title']}",
            f"{c.principal.display_name or c.principal.username} kanıtı teslim etti; incelemeniz bekleniyor.",
            users=[req["requested_by"]], link=f"#/r/evidence_requests/{req['id']}", object_type="evidence_requests",
            object_id=req["id"])
    return crud.get(c.db, REQUESTS, req["id"])


def _check_existing_evidence(db, req, evidence):
    """DNT-AN-21 (K-068): talebe gösterilen mevcut kanıt güncel, süresi geçmemiş ve talebin kontrolüne ait (veya bu
    talebe daha önce teslim edilmiş) olmalı; arayüz süzgecine güvenilmez."""
    if evidence["status"] != "current" or (evidence["expires_at"] and str(evidence["expires_at"])[:10] < _today()):
        raise crud.Conflict("Bu kanıt güncel değil (süresi dolmuş veya arşivlenmiş); yeni dosya yükleyin")
    if evidence["id"] == req["evidence_id"] or not req["control_id"]:
        return
    if not one(db, "SELECT 1 AS x FROM tdr_evidence_controls WHERE evidence_id=? AND control_id=?",
               (evidence["id"], req["control_id"])):
        raise crud.Invalid("Gösterilen kanıt talebin kontrolüne bağlı değil; kontrolün güncel kanıtlarından birini seçin "
                           "veya yeni dosya yükleyin")


@reminder
def expire_evidence(db, app):
    """DNT-AN-21 (K-068): geçerlilik sonu geçen güncel kanıt her gün kendiliğinden Süresi dolmuş olur (iz kaydıyla)."""
    if not app.enabled("grc"):
        return 0
    due = rows(db, "SELECT id, code, expires_at FROM tdr_evidence WHERE status='current' AND expires_at IS NOT NULL "
                   "AND expires_at < ? ORDER BY id", (_today(),))
    for e in due:
        db.execute("UPDATE tdr_evidence SET status='expired', updated_at=? WHERE id=?", (utcnow(), e["id"]))
        audit.log(db, SYSTEM, "UPDATE", "evidence", e["id"], {"önceki": {"status": "current"}, "yeni": {"status": "expired"},
                                                              "neden": f"Geçerlilik sonu {str(e['expires_at'])[:10]} geçti"})
    return 0


def review(c):
    authz.require_human(c.principal)
    req = crud.get(c.db, REQUESTS, c.params["id"])
    if c.principal.role not in ASSURANCE:
        raise crud.Forbidden("Kanıtı yalnızca denetçi veya yönetici inceler")
    if req["status"] != "submitted":
        raise crud.Conflict("İnceleme bekleyen bir yanıt yok")
    if c.principal.username in (req["assignee"], req["submitted_by"]):     # teslim eden inceleyemez (DNT-AN-16)
        raise crud.Forbidden("Kendi teslim ettiğiniz veya size atanan kanıt talebini inceleyemezsiniz")
    decision, note = c.body.get("decision"), (c.body.get("note") or "").strip()
    if decision not in ("accept", "reject"):
        raise crud.Invalid("decision: accept veya reject")
    if decision == "reject" and not note:
        raise crud.Invalid("İade gerekçesi gerekli")
    status = "accepted" if decision == "accept" else "rejected"
    frozen = {"accepted_version": None, "accepted_sha256": None}
    if status == "accepted" and req["evidence_id"]:          # DNT-AN-18: incelenen sürüm talepte dondurulur
        version = c.body.get("version")
        current = one(c.db, "SELECT current_version FROM tdr_evidence WHERE id=?", (req["evidence_id"],))
        if version is not None and version != (current or {}).get("current_version"):
            raise crud.Conflict("Kanıta siz incelerken yeni sürüm yüklendi; talebi yenileyip güncel sürümü inceleyin")
        file = one(c.db, "SELECT version, sha256 FROM tdr_evidence_files WHERE evidence_id=? ORDER BY version DESC LIMIT 1",
                   (req["evidence_id"],))
        if file:
            frozen = {"accepted_version": file["version"], "accepted_sha256": file["sha256"]}
        _evidence_links(c.db, req["evidence_id"], {
            "controls": [req["control_id"]] if req["control_id"] else [],
            "audits": [req["audit_id"]] if req["audit_id"] else [],
            "clauses": [req["clause_id"]] if req["clause_id"] else []}, replace=False)
    c.db.execute("UPDATE tdr_evidence_requests SET status=?, review_note=?, reviewed_by=?, reviewed_at=?, updated_at=?, "
                 "accepted_version=?, accepted_sha256=? WHERE id=?",
                 (status, note or None, c.principal.username, utcnow(), utcnow(), frozen["accepted_version"],
                  frozen["accepted_sha256"], req["id"]))
    audit.log(c.db, c.principal, "REVIEW", "evidence_requests", req["id"], {"decision": decision, "note": note, **frozen})
    _notify(c.db, "evidence_request.reviewed", f"Kanıt {'kabul edildi' if status == 'accepted' else 'iade edildi'}: {req['title']}",
            note or "Kanıtınız kabul edildi.", users=[req["assignee"]], link=f"#/r/evidence_requests/{req['id']}",
            object_type="evidence_requests", object_id=req["id"])
    return crud.get(c.db, REQUESTS, req["id"])


def cancel(c):
    authz.require_human(c.principal)
    req = crud.get(c.db, REQUESTS, c.params["id"])
    authz.check(c.principal, REQUESTS, "write")
    if req["status"] in ("accepted", "cancelled"):
        raise crud.Conflict("Talep zaten sonuçlanmış")
    c.db.execute("UPDATE tdr_evidence_requests SET status='cancelled', review_note=?, updated_at=? WHERE id=?",
                 (c.body.get("note"), utcnow(), req["id"]))
    audit.log(c.db, c.principal, "CANCEL", "evidence_requests", req["id"], {"note": c.body.get("note")})
    return crud.get(c.db, REQUESTS, req["id"])


def _require_open_audit(db, req):
    """DNT-AN-20: sonuçlanmış denetimin talebine teslim yapılmaz (eski kayıtlarda talep açık kalmış olabilir)."""
    if req["audit_id"]:
        a = one(db, "SELECT code, status FROM tdr_audits WHERE id=?", (req["audit_id"],))
        if a and a["status"] in ("completed", "closed", "cancelled"):
            raise crud.Conflict(f"Denetim {a['code']} sonuçlandı; bu talebe teslim yapılamaz")


def cancel_open_requests(db, audit_id, principal, status):
    """DNT-AN-20: denetim tamamlanınca, kapanınca veya iptal edilince yanıt bekleyen talepler kendiliğinden iptal edilir;
    iz kaydı ve inceleme notu nedeni söyler. Teslim edilmiş ama incelenmemiş talep tamamlamayı zaten engeller."""
    code = (one(db, "SELECT code FROM tdr_audits WHERE id=?", (audit_id,)) or {}).get("code", "")
    verb = {"completed": "tamamlandı", "closed": "kapandı", "cancelled": "iptal edildi"}.get(status, "sonuçlandı")
    note = f"Denetim {code} {verb}; yanıt bekleyen talep kendiliğinden iptal edildi."
    open_ids = [r["id"] for r in rows(db, "SELECT id FROM tdr_evidence_requests WHERE audit_id=? AND status IN "
                                          "('requested','rejected','submitted') ORDER BY id", (audit_id,))]
    for rid in open_ids:
        db.execute("UPDATE tdr_evidence_requests SET status='cancelled', review_note=?, updated_at=? WHERE id=?",
                   (note, utcnow(), rid))
        audit.log(db, principal, "CANCEL", "evidence_requests", rid, {"note": note, "audit_status": status})
    return len(open_ids)


AUDIT_CONCLUDED_HOOKS.append(cancel_open_requests)


@reminder
def overdue_requests(db, app):
    if not app.enabled("grc"):
        return 0
    for a in rows(db, "SELECT DISTINCT a.id, a.status FROM tdr_audits a JOIN tdr_evidence_requests r ON r.audit_id=a.id "
                      "WHERE a.status IN ('completed','closed','cancelled') AND r.status IN ('requested','rejected','submitted')"):
        cancel_open_requests(db, a["id"], SYSTEM, a["status"])        # bu kuraldan önce açık kalmış talepler
    n = 0
    for r in rows(db, "SELECT id, title, assignee, due_date FROM tdr_evidence_requests WHERE status IN ('requested','rejected') "
                      "AND due_date < ?", (_today(),)):
        n += _notify(db, "evidence_request.overdue", f"Geciken kanıt talebi: {r['title']}",
                     f"Teslim tarihi {r['due_date']} idi.", users=[r["assignee"]], link=f"#/r/evidence_requests/{r['id']}",
                     object_type="evidence_requests", object_id=r["id"], dedupe=f"ktt-gecikme:{r['id']}:{_today()}")
    return n


# ------------------------------------------------------------------ çalışma kâğıtları

def _workpaper_rules(db, data, current, principal):
    if current is None:
        data["preparer"] = principal.username if principal else "system"
        data["status"] = "draft"
        audit_row = one(db, "SELECT status FROM tdr_audits WHERE id=?", (data.get("audit_id"),))
        if audit_row and audit_row["status"] in ("completed", "closed", "cancelled"):
            raise crud.Conflict("Sonuçlanmış denetime çalışma kâğıdı eklenemez")
    elif current["status"] == "reviewed":
        raise crud.Conflict("Gözden geçirilmiş çalışma kâğıdı değiştirilemez")
    merged = {**(current or {}), **data}
    if data.get("execution_id") and data["execution_id"] != (current or {}).get("execution_id"):
        _workpaper_execution(db, data, merged)
    for key in ("sample_size", "exceptions_found"):
        if merged.get(key) is not None and int(merged[key]) < 0:
            raise crud.Invalid("Sayılar negatif olamaz")
    if merged.get("sample_size") is not None and merged.get("exceptions_found") is not None and \
            int(merged["exceptions_found"]) > int(merged["sample_size"]):
        raise crud.Invalid("İstisna sayısı örneklemden büyük olamaz")


def _workpaper_execution(db, data, merged):
    """DNT-AN-12 (K-068): bağlanan test sonucu aynı denetimin ve (seçiliyse) aynı kontrolün sonucu olmalı."""
    x = one(db, "SELECT id, audit_id, control_id, status FROM tdr_executions WHERE id=?", (merged["execution_id"],))
    if not x:
        raise crud.Invalid("Test sonucu bulunamadı")
    if x["audit_id"] != merged.get("audit_id"):
        raise crud.Invalid("Bağlanan test sonucu bu denetimde kaydedilmiş olmalı")
    if merged.get("control_id") and x["control_id"] != merged["control_id"]:
        raise crud.Invalid("Bağlanan test sonucu kâğıdın kontrolüne ait olmalı")
    if not merged.get("control_id"):
        data["control_id"] = x["control_id"]


def workpaper_mismatch(db, wp):
    """Kâğıttaki sonuç bağlı (yoksa kontrolün bu denetimdeki son) test sonucuyla çelişiyorsa açıklama döner."""
    if not wp.get("result"):
        return None
    if wp.get("execution_id"):
        x = one(db, "SELECT id, status FROM tdr_executions WHERE id=?", (wp["execution_id"],))
    elif wp.get("control_id"):
        x = one(db, "SELECT id, status FROM tdr_executions WHERE audit_id=? AND control_id=? ORDER BY executed_at DESC, "
                    "id DESC LIMIT 1", (wp["audit_id"], wp["control_id"]))
    else:
        return None
    if x and x["status"] != wp["result"]:
        return (f"Kâğıttaki sonuç ({choice('workpapers', 'result', wp['result'])}) test sonucuyla "
                f"({choice('executions', 'status', x['status'])}) çelişiyor")
    return None


WORKPAPERS.row_filter, WORKPAPERS.can_read = audit_scoped()
WORKPAPERS.before_save = _workpaper_rules


def wp_submit(c):
    authz.require_human(c.principal)
    wp = crud.get(c.db, WORKPAPERS, c.params["id"])
    authz.check(c.principal, WORKPAPERS, "write")
    if wp["status"] not in ("draft", "returned"):
        raise crud.Conflict("Kâğıt zaten gözden geçirmede veya onaylı")
    if not (wp["procedure"] or "").strip() or not wp["result"] or not (wp["conclusion"] or "").strip():
        raise crud.Invalid("Gözden geçirmeye göndermeden önce test adımları, sonuç ve kanaat yazın")
    if not wp["execution_id"] and wp["control_id"]:     # DNT-AN-12 (K-068): kontrolün bu denetimdeki son sonucu bağlanır
        x = one(c.db, "SELECT id FROM tdr_executions WHERE audit_id=? AND control_id=? ORDER BY executed_at DESC, id DESC "
                      "LIMIT 1", (wp["audit_id"], wp["control_id"]))
        wp["execution_id"] = x["id"] if x else None
    problem = workpaper_mismatch(c.db, wp)
    if problem:
        raise crud.Conflict(problem + "; kâğıdı veya test sonucunu düzeltin (sonuç kaydı değiştirilemez, yeni sonuç "
                                      "kaydedilir)")
    c.db.execute("UPDATE tdr_workpapers SET status='ready', prepared_at=?, execution_id=?, updated_at=? WHERE id=?",
                 (utcnow(), wp["execution_id"], utcnow(), wp["id"]))
    audit.log(c.db, c.principal, "SUBMIT", "workpapers", wp["id"], {"execution_id": wp["execution_id"]})
    lead = one(c.db, "SELECT lead_auditor FROM tdr_audits WHERE id=?", (wp["audit_id"],))
    # alıcı oturum rolüne göre: Entra'da uygulama rolü, yerelde rol tablosu (DNT-AN-13)
    reviewers = [u for u in authz.role_holders(c.db, ("AUDITOR",), entra_mode=c.app.config.auth_mode == "entra")
                 if u != wp["preparer"]][:5]
    _notify(c.db, "workpaper.review_requested", f"Gözden geçirme bekliyor: {wp['code']} {wp['title']}",
            f"Hazırlayan: {wp['preparer']}" + (f" · Baş denetçi: {lead['lead_auditor']}" if lead and lead["lead_auditor"] else ""),
            users=reviewers, link=f"#/r/workpapers/{wp['id']}", object_type="workpapers", object_id=wp["id"])
    return crud.get(c.db, WORKPAPERS, wp["id"])


def wp_review(c):
    authz.require_human(c.principal)
    wp = crud.get(c.db, WORKPAPERS, c.params["id"])
    if c.principal.role not in ASSURANCE:
        raise crud.Forbidden("Çalışma kâğıdını yalnızca denetçi gözden geçirir")
    if wp["status"] != "ready":
        raise crud.Conflict("Kâğıt gözden geçirmeye gönderilmemiş")
    if c.principal.username == wp["preparer"]:
        raise crud.Forbidden("Kendi hazırladığınız kâğıdı gözden geçiremezsiniz (IIA 2340)")
    decision, note = c.body.get("decision"), (c.body.get("note") or "").strip()
    if decision not in ("approve", "return"):
        raise crud.Invalid("decision: approve veya return")
    if decision == "return" and not note:
        raise crud.Invalid("İade gerekçesi gerekli")
    status = "reviewed" if decision == "approve" else "returned"
    c.db.execute("UPDATE tdr_workpapers SET status=?, reviewer=?, reviewed_at=?, review_note=?, updated_at=? WHERE id=?",
                 (status, c.principal.username, utcnow(), note or None, utcnow(), wp["id"]))
    audit.log(c.db, c.principal, "REVIEW", "workpapers", wp["id"], {"decision": decision, "note": note})
    return crud.get(c.db, WORKPAPERS, wp["id"])


def _workpaper_blockers(db, audit_id):
    if not policy(db, "audit.require_workpaper_review", True):
        return []
    n = one(db, "SELECT COUNT(*) AS n FROM tdr_workpapers WHERE audit_id=? AND status<>'reviewed'", (audit_id,))["n"]
    return [f"{n} çalışma kâğıdı gözden geçirilmedi"] if n else []


def _request_blockers(db, audit_id):
    n = one(db, "SELECT COUNT(*) AS n FROM tdr_evidence_requests WHERE audit_id=? AND status='submitted'", (audit_id,))["n"]
    return [f"{n} teslim edilmiş kanıt incelenmedi"] if n else []


AUDIT_COMPLETION_CHECKS.extend([_workpaper_blockers, _request_blockers])


def _context_extras(db, item, principal):
    item["requests"] = rows(db, """SELECT r.id, r.code, r.title, r.assignee, r.due_date, r.status, r.evidence_id,
        r.control_id, k.code AS control_code FROM tdr_evidence_requests r LEFT JOIN tdr_controls k ON k.id=r.control_id
        WHERE r.audit_id=? ORDER BY r.status, r.due_date""", (item["id"],))
    item["workpapers"] = rows(db, """SELECT w.id, w.code, w.title, w.status, w.result, w.preparer, w.reviewer,
        w.control_id, w.audit_id, w.execution_id, k.code AS control_code FROM tdr_workpapers w
        LEFT JOIN tdr_controls k ON k.id=w.control_id WHERE w.audit_id=? ORDER BY w.code""", (item["id"],))
    for w in item["workpapers"]:
        w["mismatch"] = workpaper_mismatch(db, w)
    # DNT-AN-09/14 (K-068): ekip tarafsızlık ve yetkinlik uyarıları (dış denetçiye gösterilmez); izinli sonraki durumlar
    item["team_checks"] = None if _external(principal) else team_checks(db, item)
    item["next_statuses"] = audit_transitions(db).get(item["status"], [])


AUDIT_CONTEXT_EXTRAS.append(_context_extras)


# ------------------------------------------------------------------ ekip tarafsızlığı ve yetkinlik (DNT-AN-09, K-068)

def team_members(db, audit_row):
    """Baş denetçi ve ekip (serbest metin: virgül, noktalı virgül veya satırla ayrılmış). Platform kullanıcısına
    çözülebilen adlar kullanıcı adına çevrilir; çözülemeyen ad (kurum dışı kişi) olduğu gibi kalır."""
    import re
    from .. import people
    names = []
    for role, text in (("lead", audit_row.get("lead_auditor")), ("member", audit_row.get("auditors"))):
        for raw in re.split(r"[,;\n]+", text or ""):
            raw = raw.strip()
            if raw and raw not in [n["name"] for n in names]:
                username = people.lookup(db, raw, any_state=True)[0]
                names.append({"name": raw, "username": username or raw, "user": bool(username), "role": role})
    return names


def team_checks(db, audit_row):
    members = team_members(db, audit_row)
    conflicts, competence = [], []
    if not members:
        return {"members": [], "conflicts": [], "competence": [], "mode": policy(db, "audit.independence", "warn")}
    audit_id = audit_row["id"]
    processes = rows(db, "SELECT p.code, p.name, p.owner, p.org_unit_id, u.name AS unit_name, u.manager FROM tdr_processes p "
                         "JOIN tdr_audit_processes m ON m.process_id=p.id LEFT JOIN tdr_org_units u ON u.id=p.org_unit_id "
                         "WHERE m.audit_id=?", (audit_id,))
    from .grc import planned_controls
    control_ids = sorted({p["control_id"] for p in planned_controls(db, audit_id)})
    controls = rows(db, f"SELECT code, owner, performer FROM tdr_controls WHERE id IN ({','.join('?' * len(control_ids))})",
                    control_ids) if control_ids else []
    supplier = one(db, "SELECT name, owner FROM tdr_suppliers WHERE id=?", (audit_row["supplier_id"],)) \
        if audit_row.get("supplier_id") else None
    standards = rows(db, "SELECT s.id, s.code FROM tdr_standards s JOIN tdr_audit_standards a ON a.standard_id=s.id "
                         "WHERE a.audit_id=? ORDER BY s.code", (audit_id,))
    auditees = {a.strip().casefold() for a in (audit_row.get("auditees") or "").replace(";", ",").split(",") if a.strip()}
    for m in members:
        u = m["username"]
        units = {r["org_unit_id"] for r in rows(db, "SELECT x.org_unit_id FROM tdr_user_units x JOIN users s ON "
                                                    "s.id=x.user_id WHERE s.username=?", (u,))} if m["user"] else set()
        for p in processes:
            if p["owner"] == u:
                conflicts.append(f"{m['name']}: denetlenen {p['code']} {p['name']} sürecinin sahibi")
            elif p["org_unit_id"] and (p["org_unit_id"] in units or p["manager"] == u):
                conflicts.append(f"{m['name']}: denetlenen {p['code']} sürecinin birimi ({p['unit_name']}) çalışanı "
                                 "veya yöneticisi")
        owned = sorted({k["code"] for k in controls if u in (k["owner"], k["performer"])})
        if owned:
            conflicts.append(f"{m['name']}: kapsamdaki kontrollerin sahibi veya uygulayıcısı ({', '.join(owned[:5])})")
        if supplier and supplier["owner"] == u:
            conflicts.append(f"{m['name']}: denetlenen tedarikçinin ({supplier['name']}) ilişki sahibi")
        if m["name"].casefold() in auditees or u.casefold() in auditees:
            conflicts.append(f"{m['name']}: denetlenenler arasında da yer alıyor")
        if not m["user"]:
            continue                       # kurum dışı kişinin yetkinliği platformda tutulmaz (sözleşme/belge ile)
        valid = rows(db, "SELECT standard_id, competence FROM tdr_auditor_competences WHERE username=? AND active=1 AND "
                         "(valid_until IS NULL OR valid_until >= ?)", (u, _today()))
        general = {v["standard_id"] for v in valid}
        missing = [s["code"] for s in standards if s["id"] not in general and None not in general]
        if missing:
            competence.append(f"{m['name']}: {', '.join(missing)} için geçerli denetçi yetkinlik kaydı yok")
        elif not valid:
            competence.append(f"{m['name']}: geçerli denetçi yetkinlik kaydı yok")
        if m["role"] == "lead" and valid and not any(v["competence"] == "lead_auditor" for v in valid):
            competence.append(f"{m['name']}: baş denetçi yetkinliği kayıtlı değil")
    return {"members": members, "conflicts": conflicts, "competence": competence,
            "mode": policy(db, "audit.independence", "warn")}


def _independence_blockers(db, audit_id, merged=None):
    if policy(db, "audit.independence", "warn") != "block":
        return []
    row = merged or crud.get(db, AUDITS, audit_id)
    found = team_checks(db, {**row, "id": audit_id})["conflicts"]
    return [f"denetim ekibinde tarafsızlık çakışması var ({'; '.join(found[:3])})"] if found else []


AUDIT_START_CHECKS.append(_independence_blockers)
AUDIT_COMPLETION_CHECKS.append(_independence_blockers)


def _competence_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    _date(merged.get("valid_until"), "Geçerlilik sonu")
    if not str(merged.get("username") or "").strip():
        raise crud.Invalid("Denetçi gerekli")


COMPETENCES.before_save = _competence_rules


# ------------------------------------------------------------------ yönetim yanıtı

def request_response(c):
    authz.require_human(c.principal)
    finding = crud.get(c.db, FINDINGS, c.params["id"])
    if c.principal.role not in ASSURANCE:
        raise crud.Forbidden("Yönetim yanıtını denetçi ister")
    days = int(policy(c.db, "finding.response_days", 14))               # DNT-AN-27 (K-068): politika
    due = c.body.get("response_due") or (date.today() + timedelta(days=days)).isoformat()
    _date(due, "Yanıt tarihi")
    if not finding["owner"]:
        raise crud.Invalid("Bulgunun sahibi yok; önce sorumluyu atayın")
    c.db.execute("UPDATE tdr_findings SET response_status='pending', response_due=?, updated_at=? WHERE id=?",
                 (due, utcnow(), finding["id"]))
    audit.log(c.db, c.principal, "REQUEST_RESPONSE", "findings", finding["id"], {"response_due": due})
    _notify(c.db, "finding.response_requested", f"Yönetim yanıtı bekleniyor: {finding['code']} {finding['title']}",
            f"Bulguya {due} tarihine kadar yanıt verin: katılıyor musunuz, eylem planınız ve hedef tarih nedir?",
            users=[finding["owner"]], link=f"#/r/findings/{finding['id']}", object_type="findings", object_id=finding["id"])
    return crud.get(c.db, FINDINGS, finding["id"])


def respond(c):
    """Yönetim yanıtı: bulgu sahibi, Tedarikçi Yöneticisi veya Yönetici verir; değiştirilebilir, her değişiklik iz bırakır."""
    authz.require_human(c.principal)
    finding = crud.get(c.db, FINDINGS, c.params["id"])
    if not (c.principal.username == finding["owner"] or c.principal.can("manage")):
        raise crud.Forbidden("Yönetim yanıtını bulgu sahibi veya yönetici verir")
    status, text = c.body.get("response_status"), (c.body.get("management_response") or "").strip()
    if status not in ("agreed", "partially_agreed", "disagreed"):
        raise crud.Invalid("Yanıt: katılıyor, kısmen katılıyor veya katılmıyor")
    if len(text) < 10:
        raise crud.Invalid("Yanıtı ve eylem planını (veya katılmama gerekçesini) yazın")
    # DNT-AN-27 (K-068): "Katılmıyor" yanıtı Yöneticinin kararına yükselir; karar verilmişse yeniden yükselmez
    escalation = finding["escalation_status"]
    if status == "disagreed" and escalation is None and policy(c.db, "finding.disagreement_escalation", True):
        escalation = "pending"
    elif status != "disagreed" and escalation == "pending":
        escalation = None
    c.db.execute("UPDATE tdr_findings SET response_status=?, management_response=?, responded_by=?, responded_at=?, "
                 "escalation_status=?, updated_at=? WHERE id=?",
                 (status, text, c.principal.username, utcnow(), escalation, utcnow(), finding["id"]))
    audit.log(c.db, c.principal, "RESPOND", "findings", finding["id"],
              {"response_status": status, "response": text, "escalation_status": escalation})
    if finding["created_by"]:
        _notify(c.db, "finding.responded", f"Yönetim yanıtı verildi: {finding['code']}", text[:500],
                users=[finding["created_by"]], link=f"#/r/findings/{finding['id']}", object_type="findings",
                object_id=finding["id"])
    if escalation == "pending" and finding["escalation_status"] != "pending":
        admins = [a for a in authz.role_holders(c.db, ("ADMIN",), entra_mode=c.app.config.auth_mode == "entra")
                  if a != c.principal.username]
        _notify(c.db, "finding.escalated", f"Bulguya katılınmıyor, kararınız bekleniyor: {finding['code']} {finding['title']}"[:300],
                f"{c.principal.display_name or c.principal.username} bulguya katılmadı:\n\n{text[:1500]}\n\nBulguyu "
                "sürdürmeye veya riski kabul etmeye karar verin.", users=admins, link=f"#/r/findings/{finding['id']}",
                object_type="findings", object_id=finding["id"])
    return crud.get(c.db, FINDINGS, finding["id"])


def decide_escalation(c):
    """DNT-AN-27 (K-068): {decision: maintain | accept_risk, note}: Yönetici katılmama yanıtına karar verir. Sürdürmede
    bulgu açık kalır, sahibine ve bulguyu açana bildirilir; risk kabulünde bulgu Risk kabul edildi olur (kapanış
    geçmişine yazılır)."""
    authz.require_human(c.principal)
    if c.principal.role != "ADMIN" or _external(c.principal):
        raise crud.Forbidden("Katılmama yanıtına Yönetici karar verir")
    c.db.lock(f"finding:{c.params['id']}")
    finding = crud.get(c.db, FINDINGS, c.params["id"])
    if finding["escalation_status"] != "pending":
        raise crud.Conflict("Bu bulguda karar bekleyen bir katılmama yanıtı yok")
    decision, note = c.body.get("decision"), str(c.body.get("note") or "").strip()
    if decision not in ("maintain", "accept_risk"):
        raise crud.Invalid("decision: maintain (bulgu sürdürülür) veya accept_risk (risk kabul edilir)")
    if len(note) < 10:
        raise crud.Invalid("Karar gerekçesini yazın (en az 10 karakter)")
    if decision == "accept_risk":
        crud.update(c.db, FINDINGS, finding["id"], {"status": "accepted", "closure_note": note}, c.principal)
    status = "maintained" if decision == "maintain" else "risk_accepted"
    c.db.execute("UPDATE tdr_findings SET escalation_status=?, escalation_note=?, escalation_by=?, escalation_at=?, "
                 "updated_at=? WHERE id=?", (status, note[:2000], c.principal.username, utcnow(), utcnow(), finding["id"]))
    audit.log(c.db, c.principal, "ESCALATION", "findings", finding["id"], {"decision": decision, "note": note})
    label = "sürdürülmesine" if decision == "maintain" else "riskin kabul edilmesine"
    _notify(c.db, "finding.escalated", f"Katılmama yanıtına karar verildi: {finding['code']}",
            f"Yönetici bulgunun {label} karar verdi.\n\nGerekçe: {note}",
            users=[u for u in (finding["owner"], finding["created_by"]) if u and u != c.principal.username],
            link=f"#/r/findings/{finding['id']}", object_type="findings", object_id=finding["id"])
    return crud.get(c.db, FINDINGS, finding["id"])


@reminder
def finding_response_reminders(db, app):
    """DNT-AN-27 (K-068): yanıt süresi geçen bulgunun sahibine her gün bir hatırlatma."""
    if not app.enabled("grc"):
        return 0
    n, today = 0, _today()
    for f in rows(db, "SELECT id, code, title, owner, response_due FROM tdr_findings WHERE response_status='pending' "
                      "AND status IN ('open','in_progress') AND response_due < ? AND owner IS NOT NULL", (today,)):
        n += _notify(db, "finding.response_overdue", f"Yönetim yanıtı gecikti: {f['code']} {f['title']}"[:300],
                     f"Yanıt tarihi {str(f['response_due'])[:10]} idi. Bulguya katılıp katılmadığınızı ve eylem planınızı "
                     "yazın.", users=[f["owner"]], link=f"#/r/findings/{f['id']}", object_type="findings",
                     object_id=f["id"], dedupe=f"blg-yanit:{f['id']}:{today}")
    return n


# ------------------------------------------------------------------ denetim raporu

# DNT-AN-35: sonuçlandırmada ve her düzeltmede rapor bu hâliyle değişmez sürüm olarak saklanır; içerik SHA-256 ile
# mühürlenir ve her açılışta yeniden doğrulanır
REPORT_VERSIONS = Resource("audit_report_versions", "Denetim raporu sürümleri", {
    "audit_id": fk("audits"), "version": "INTEGER NOT NULL", "reason": "TEXT NOT NULL", "content": "TEXT NOT NULL",
    "sha256": "TEXT NOT NULL", "created_by": "TEXT NOT NULL", "created_at": "TIMESTAMP NOT NULL"},
    module=M, api=(), search=(), immutable=True, unique=(("audit_id", "version"),))
LIVE_NOTE = ("Taslak: rapor canlı kayıtlardan üretilir. Denetim sonuçlandırıldığında bu hâliyle sürüm olarak saklanır "
             "ve SHA-256 özetiyle mühürlenir.")


def _canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def seal_report(db, audit_id, principal, reason):
    """Raporun o anki hâlini yeni sürüm olarak saklar (sonuçlandırma ve düzeltme kancası)."""
    db.lock(f"audit-report:{audit_id}")
    last = one(db, "SELECT MAX(version) AS v FROM tdr_audit_report_versions WHERE audit_id=?", (audit_id,))
    version, now = (last["v"] or 0) + 1, utcnow()
    data = report_data(db, audit_id, principal)
    data["generated_at"] = now
    data["disclaimer"] = (f"Bu rapor {version}. sürümdür; denetim sonuçlandırılırken veya gerekçeli düzeltmede "
                          "saklanmış, içeriği SHA-256 özetiyle mühürlenmiştir. Sonraki değişiklikler yeni sürüm olur.")
    content = _canonical(data)
    db.execute("INSERT INTO tdr_audit_report_versions (audit_id, version, reason, content, sha256, created_by, "
               "created_at) VALUES (?,?,?,?,?,?,?)", (audit_id, version, str(reason)[:2000], content,
                                                      hashlib.sha256(content.encode("utf-8")).hexdigest(),
                                                      principal.username, now))
    return version


AUDIT_SEALED_HOOKS.append(seal_report)


def report_data(db, audit_id, principal):
    from .grc import audit_context_data
    from .grc_library import finding_impact_data
    a = audit_context_data(db, audit_id, principal)
    findings = []
    for f in a["findings"]:
        impact = finding_impact_data(db, f)
        clauses = [f"{g['standard']} {c['code']}" for g in impact["groups"] for c in g["clauses"] if c["level"] in ("direct", "certain")]
        actions = rows(db, "SELECT code, title, status, due_date FROM tdr_grc_actions WHERE finding_id=? ORDER BY due_date", (f["id"],))
        findings.append({**{k: f.get(k) for k in ("id", "code", "title", "description", "severity", "status", "root_cause",
                                                  "owner", "due_date", "response_status", "management_response",
                                                  "responded_by", "responded_at", "control_code")},
                         "severity_label": choice("findings", "severity", f["severity"]),
                         "response_label": choice("findings", "response_status", f["response_status"]) if f.get("response_status") else None,
                         "clauses": clauses[:20], "actions": actions})
    order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    findings.sort(key=lambda f: (order.get(f["severity"], 9), f["code"]))
    sev = {}
    for f in findings:
        sev[f["severity"]] = sev.get(f["severity"], 0) + 1
    # DNT-AN-37 (K-068): örnek ve istisna sayısı, sonuca bağlı kanıt sürümleri; plan dışı test edilen kontroller ayrı
    def test_row(k):
        x = one(db, "SELECT sample_size, exceptions, executed_at FROM tdr_executions WHERE id=?", (k["execution_id"],)) \
            if k["execution_id"] else None
        evidence = rows(db, "SELECT e.code, v.version, v.sha256 FROM tdr_execution_evidence v JOIN tdr_evidence e "
                            "ON e.id=v.evidence_id WHERE v.execution_id=? ORDER BY e.code", (k["execution_id"],)) \
            if k["execution_id"] else []
        return {"code": k["code"], "name": k["name"], "result": k["result"],
                "result_label": choice("executions", "status", k["result"]) if k["result"] != "untested" else "Test edilmedi",
                "sample_size": (x or {}).get("sample_size"), "exceptions": (x or {}).get("exceptions"),
                "executed_at": str((x or {}).get("executed_at") or "")[:10] or None,
                "evidence": [{"code": e["code"], "version": e["version"], "sha256": e["sha256"]} for e in evidence]}
    tests = [test_row(k) for k in a["controls"] if k["planned"]]
    unplanned = [test_row(k) for k in a["controls"] if not k["planned"]]
    standards = [{"code": s["code"], "version": s["version"], "name": s["name"],
                  "clauses": sum(1 for cl in a["clauses"] if cl["standard_id"] == s["id"])} for s in a["standards"]]
    summary = {"standards": len(a["standards"]), "clauses": len(a["clauses"]), "tests": a["progress"]["planned"],
               "pass": a["counts"]["pass"], "fail": a["counts"]["fail"], "untested": a["counts"]["untested"],
               "findings": len(findings), "findings_by_severity": sev,
               "responses_pending": sum(1 for f in findings if f["response_status"] in (None, "pending")),
               "workpapers": len(a.get("workpapers", [])),
               "workpapers_reviewed": sum(1 for w in a.get("workpapers", []) if w["status"] == "reviewed"),
               "requests": len(a.get("requests", [])),
               "requests_accepted": sum(1 for r in a.get("requests", []) if r["status"] == "accepted")}
    audit_info = {k: a.get(k) for k in ("id", "code", "name", "kind", "status", "audit_objective", "scope", "planned_start",
                                        "planned_end", "actual_start", "actual_end", "lead_auditor", "auditors", "auditees",
                                        "opinion", "conclusion", "executive_summary", "untested_reason",
                                        "plan_captured_at")}
    audit_info["kind_label"] = choice("audits", "kind", a["kind"])
    audit_info["status_label"] = choice("audits", "status", a["status"])
    audit_info["opinion_label"] = choice("audits", "opinion", a["opinion"]) if a.get("opinion") else None
    summary["unplanned_tests"] = len(unplanned)
    return {"audit": audit_info, "standards": standards, "processes": [p["name"] for p in a.get("processes", [])],
            "summary": summary, "findings": findings, "tests": tests, "unplanned_tests": unplanned, "generated_at": utcnow(),
            "disclaimer": "Bu rapor platformdaki değiştirilemez test sonuçları ve kanıt kayıtlarından üretilmiştir."}


def report(c):
    """Sonuçlandırılmış denetimde saklanan sürümü (varsayılan en son, `?version=N`), açık denetimde canlı taslağı verir."""
    authz.check(c.principal, AUDITS, "read")
    authz.require_audit(c.principal, c.params["id"])
    versions = rows(c.db, "SELECT version, reason, sha256, created_by, created_at FROM tdr_audit_report_versions "
                          "WHERE audit_id=? ORDER BY version DESC", (c.params["id"],))
    if not versions:
        data = report_data(c.db, c.params["id"], c.principal)
        sealed_status = data["audit"]["status"] in ("completed", "closed")
        data.update({"live": True, "versions": [], "distributions": [], "disclaimer": (
            "Bu denetim rapor sürümü saklanmaya başlanmadan önce sonuçlandırıldı; rapor canlı kayıtlardan "
            "üretilmiştir." if sealed_status else LIVE_NOTE)})
        return data
    wanted = c.query.get("version")
    try:
        wanted = int(wanted) if wanted else versions[0]["version"]
    except ValueError:
        raise crud.Invalid("Sürüm numarası geçersiz") from None
    row = one(c.db, "SELECT * FROM tdr_audit_report_versions WHERE audit_id=? AND version=?", (c.params["id"], wanted))
    if not row:
        raise crud.NotFound("Rapor sürümü bulunamadı")
    data = json.loads(row["content"])
    data.update({"live": False, "versions": versions, "seal": {
        "version": row["version"], "sha256": row["sha256"], "reason": row["reason"], "created_by": row["created_by"],
        "created_at": row["created_at"],
        "verified": hashlib.sha256(row["content"].encode("utf-8")).hexdigest() == row["sha256"]}})
    data["distributions"] = [] if _external(c.principal) else distributions(c.db, c.params["id"])
    return data


# DNT-AN-36 (K-068): rapor yayımlama (onay) ve dağıtım kaydı; değiştirilemez (ISO 19011 md. 6.5.2)
DISTRIBUTIONS = Resource("audit_report_distributions", "Denetim raporu dağıtımları", {
    "audit_id": fk("audits"), "version": "INTEGER NOT NULL", "sha256": "TEXT NOT NULL", "recipients": "TEXT NOT NULL",
    "note": "TEXT", "published_by": "TEXT NOT NULL", "published_at": "TIMESTAMP NOT NULL"},
    module=M, api=(), search=(), immutable=True)


def distributions(db, audit_id):
    out = rows(db, "SELECT id, version, sha256, recipients, note, published_by, published_at FROM "
                   "tdr_audit_report_distributions WHERE audit_id=? ORDER BY id DESC", (audit_id,))
    for r in out:
        r["recipients"] = json.loads(r["recipients"])
    return out


def publish_report(c):
    """{recipients: [kullanıcı adı veya kurum dışı alıcı], note, version?}: mühürlü rapor sürümünü onaylayıp dağıtır.
    Platform kullanıcısı alıcılara bildirim gider; kurum dışı alıcılar (ör. Denetim Komitesi) adıyla kaydedilir."""
    from .. import people
    authz.require_human(c.principal)
    authz.check(c.principal, AUDITS, "write")
    if c.principal.role not in ASSURANCE or _external(c.principal):
        raise crud.Forbidden("Raporu Denetçi veya Yönetici yayımlar")
    audit_row = crud.get(c.db, AUDITS, c.params["id"])
    c.db.lock(f"audit-report:{audit_row['id']}")
    if audit_row["status"] not in ("completed", "closed"):
        raise crud.Conflict("Rapor denetim sonuçlandırıldıktan sonra yayımlanır")
    wanted = c.body.get("version")
    row = one(c.db, "SELECT version, sha256 FROM tdr_audit_report_versions WHERE audit_id=? " +
              ("AND version=? " if wanted is not None else "") + "ORDER BY version DESC LIMIT 1",
              (audit_row["id"], wanted) if wanted is not None else (audit_row["id"],))
    if not row:
        raise crud.Conflict("Yayımlanacak mühürlü rapor sürümü yok")
    recipients = c.body.get("recipients")
    if not isinstance(recipients, list) or not 1 <= len(recipients) <= 50 or \
            any(not isinstance(r, str) or not r.strip() or len(r) > 200 for r in recipients):
        raise crud.Invalid("Dağıtım listesi 1–50 alıcı olmalı (kullanıcı adı veya kurum dışı alıcının adı)")
    listed, users = [], []
    for raw in dict.fromkeys(r.strip() for r in recipients):
        username = people.lookup(c.db, raw)[0]
        listed.append({"name": raw, "username": username})
        if username:
            users.append(username)
    note = str(c.body.get("note") or "").strip()[:2000] or None
    c.db.execute("INSERT INTO tdr_audit_report_distributions (audit_id, version, sha256, recipients, note, published_by, "
                 "published_at) VALUES (?,?,?,?,?,?,?)",
                 (audit_row["id"], row["version"], row["sha256"], json.dumps(listed, ensure_ascii=False), note,
                  c.principal.username, utcnow()))
    audit.log(c.db, c.principal, "PUBLISH", "audits", audit_row["id"],
              {"version": row["version"], "sha256": row["sha256"], "recipients": listed, "note": note})
    _notify(c.db, "audit.report_published", f"Denetim raporu yayımlandı: {audit_row['code']} {audit_row['name']}"[:300],
            f"{row['version']}. sürüm (SHA-256 {row['sha256'][:12]}…) size dağıtıldı." + (f"\n\n{note}" if note else ""),
            users=[u for u in users if u != c.principal.username], link=f"#/audit-report/{audit_row['id']}",
            object_type="audits", object_id=audit_row["id"])
    return 201, {"distributions": distributions(c.db, audit_row["id"])}


def report_draft(c):
    from .. import ai
    authz.require_human(c.principal)
    authz.check(c.principal, AUDITS, "write")
    data = report_data(c.db, c.params["id"], c.principal)
    return ai.report_draft(c.db, c.app.config, c.principal, c.params["id"], data)


# ------------------------------------------------------------------ denetim evreni ve yıllık plan

def _months_since(value):
    if not value:
        return None
    d = value if isinstance(value, date) else date.fromisoformat(str(value)[:10])
    return (date.today() - d).days / 30.4


def _last_audit(db, u):
    """Varlığın son tamamlanmış denetimi (türe göre)."""
    done = "a.status IN ('completed','closed')"
    queries = []
    if u["process_id"]:
        queries.append(("SELECT MAX(COALESCE(a.actual_end, a.planned_end)) AS d FROM tdr_audits a JOIN tdr_audit_processes m "
                        f"ON m.audit_id=a.id WHERE m.process_id=? AND {done}", (u["process_id"],)))
    if u["supplier_id"]:
        queries.append((f"SELECT MAX(COALESCE(a.actual_end, a.planned_end)) AS d FROM tdr_audits a WHERE a.supplier_id=? AND {done}",
                        (u["supplier_id"],)))
    if u["company_id"]:
        queries.append((f"SELECT MAX(COALESCE(a.actual_end, a.planned_end)) AS d FROM tdr_audits a WHERE a.company_id=? AND {done}",
                        (u["company_id"],)))
    if u["standard_id"]:
        queries.append(("SELECT MAX(COALESCE(a.actual_end, a.planned_end)) AS d FROM tdr_audits a JOIN tdr_audit_standards m "
                        f"ON m.audit_id=a.id WHERE m.standard_id=? AND {done}", (u["standard_id"],)))
    if u["org_unit_id"]:                        # DNT-AN-04 (K-068): birimin süreçlerinin denetimi
        queries.append(("SELECT MAX(COALESCE(a.actual_end, a.planned_end)) AS d FROM tdr_audits a JOIN tdr_audit_processes m "
                        "ON m.audit_id=a.id JOIN tdr_processes p ON p.id=m.process_id WHERE p.org_unit_id=? AND "
                        f"{done}", (u["org_unit_id"],)))
    queries.append(("SELECT MAX(COALESCE(a.actual_end, a.planned_end)) AS d FROM tdr_audits a JOIN tdr_audit_plan_items i "
                    f"ON i.audit_id=a.id WHERE i.universe_id=? AND {done}", (u["id"],)))
    found = [one(db, sql, args)["d"] for sql, args in queries]
    found = [str(x)[:10] for x in found if x]
    return max(found) if found else None


def _risk_signal(db, u, principal=None):
    """Bağlı açık risklerin en yüksek artık puanı (0-25) ve açık bulgu sayısı. DNT-AN-04 (K-068): birim (birimin
    riskleri, kontrolleri ve süreçleri), uygulama (CMDB kaydından etkilenen riskler) ve yönetim sistemi (standardın
    maddelerine ve eşli kontrollerine bağlı bulgular, kontrollerin riskleri) da sinyal üretir. Gizli müşteri
    riski (RSK-AN-56, K-075) yalnızca onu görebilen kişinin hesabına girer."""
    rwhere, rargs, fwhere, fargs = [], [], [], []
    for col in ("process_id", "company_id", "supplier_id"):
        if u[col]:
            rwhere.append(f"{col}=?")
            rargs.append(u[col])
            fwhere.append(f"{col}=?")
            fargs.append(u[col])
    if u["org_unit_id"]:
        rwhere.append("org_unit_id=?")
        rargs.append(u["org_unit_id"])
        fwhere.append("control_id IN (SELECT id FROM tdr_controls WHERE org_unit_id=?) OR process_id IN "
                      "(SELECT id FROM tdr_processes WHERE org_unit_id=?)")
        fargs += [u["org_unit_id"], u["org_unit_id"]]
    if u.get("ci_id") and "ci_id" in db.columns("tdr_risk_cis"):
        rwhere.append("id IN (SELECT risk_id FROM tdr_risk_cis WHERE ci_id=?)")
        rargs.append(u["ci_id"])
        fwhere.append("risk_id IN (SELECT risk_id FROM tdr_risk_cis WHERE ci_id=?)")
        fargs.append(u["ci_id"])
    if u["standard_id"]:
        mapped = ("SELECT cc.control_id FROM tdr_control_clauses cc JOIN tdr_clauses cl ON cl.id=cc.clause_id "
                  "WHERE cl.standard_id=?")
        rwhere.append(f"id IN (SELECT risk_id FROM tdr_control_risks WHERE control_id IN ({mapped}))")
        rargs.append(u["standard_id"])
        fwhere.append(f"clause_id IN (SELECT id FROM tdr_clauses WHERE standard_id=?) OR control_id IN ({mapped})")
        fargs += [u["standard_id"], u["standard_id"]]
    from .risks import visible_sql
    vis, vp = visible_sql(db, principal, "id")
    risk = one(db, f"SELECT MAX(COALESCE(residual_score, inherent_score)) AS s FROM tdr_supplier_risks WHERE "
               f"({' OR '.join(rwhere)}) AND status IN ('open','in_treatment'){vis}", (*rargs, *vp))["s"] or 0 \
        if rwhere else 0
    findings = one(db, f"SELECT COUNT(*) AS n FROM tdr_findings WHERE ({' OR '.join(fwhere)}) AND status IN "
                       "('open','in_progress')", fargs)["n"] if fwhere else 0
    return float(risk), findings


def priorities(db, principal=None):
    w = _keyed_policy(db, "audit_plan.weights", PLAN_WEIGHTS_DEFAULT)          # DNT-AN-05 (K-068): politika
    out = []
    for u in rows(db, "SELECT * FROM tdr_audit_universe WHERE active=1"):
        last = _last_audit(db, u)
        months = _months_since(last)
        risk, findings = _risk_signal(db, u, principal)
        freq = max(int(u["frequency_months"] or 12), 1)
        inherent = w["inherent"] * max(1, min(int(u["inherent_rating"] or 3), 5))      # varsayılan 8–40
        residual = w["risk"] * min(risk, 25) / 25                                     # 0–30
        open_findings = min(findings * w["finding"], w["finding_max"])                # 0–15
        overdue = w["overdue"] if months is None else min(w["overdue"], w["overdue"] * max(0.0, months / freq - 0.5))
        score = round(inherent + residual + open_findings + overdue, 1)
        reasons = [f"doğal risk {u['inherent_rating']}/5"]
        if risk:
            reasons.append(f"en yüksek açık risk {risk:g}")
        if findings:
            reasons.append(f"{findings} açık bulgu")
        reasons.append("hiç denetlenmedi" if months is None else f"son denetim {last} ({months:.0f} ay önce, sıklık {freq} ay)")
        out.append({"universe_id": u["id"], "code": u["code"], "name": u["name"], "entity_type": u["entity_type"],
                    "owner": u["owner"], "score": score, "last_audit": last, "due": months is None or months >= freq,
                    "reasons": reasons})
    out.sort(key=lambda x: -x["score"])
    return out


def priorities_route(c):
    authz.check(c.principal, UNIVERSE, "read")
    return priorities(c.db, c.principal)


def generate_plan(c):
    """Plan taslağına öncelik sırasıyla kalem ekler: denetimi gelen veya puanı eşiği geçen varlıklar, çeyreklere dağıtılır."""
    authz.require_human(c.principal)
    authz.check(c.principal, PLAN_ITEMS, "write")
    plan = crud.get(c.db, PLANS, c.params["id"])
    if plan["status"] != "draft":
        raise crud.Conflict("Yalnızca taslak plana kalem eklenir")
    selection = _keyed_policy(c.db, "audit_plan.selection", PLAN_SELECTION_DEFAULT)   # DNT-AN-05 (K-068)
    try:
        limit = int(c.body.get("limit") or selection["max_items"])
        threshold = float(c.body.get("min_score") or selection["min_score"])
    except (TypeError, ValueError):
        raise crud.Invalid("limit ve min_score sayı olmalı") from None
    if not 1 <= limit <= 200 or not 0 <= threshold <= 1000:
        raise crud.Invalid("limit 1–200, min_score 0–1000 arasında olmalı")
    have = {r["universe_id"] for r in rows(c.db, "SELECT universe_id FROM tdr_audit_plan_items WHERE plan_id=?", (plan["id"],))}
    chosen = [p for p in priorities(c.db, c.principal) if p["universe_id"] not in have and (p["due"] or p["score"] >= threshold)][:limit]
    quarters = ("Q1", "Q2", "Q3", "Q4")
    for i, p in enumerate(chosen):
        c.db.execute("INSERT INTO tdr_audit_plan_items (plan_id, universe_id, quarter, status, priority_score, planned_days, "
                     "rationale, created_at) VALUES (?,?,?,?,?,?,?,?)",
                     (plan["id"], p["universe_id"], quarters[min(i * 4 // max(len(chosen), 1), 3)], "planned", p["score"],
                      selection["default_days"], "; ".join(p["reasons"]), utcnow()))
    audit.log(c.db, c.principal, "GENERATE", "audit_plans", plan["id"],
              {"added": len(chosen), "limit": limit, "min_score": threshold})
    return {"added": len(chosen), "items": plan_context_data(c.db, plan["id"])["items"]}


def plan_context_data(db, plan_id):
    plan = crud.get(db, PLANS, plan_id)
    items = rows(db, """SELECT i.*, u.code AS universe_code, u.name AS universe_name, u.entity_type, u.owner,
        a.code AS audit_code, a.name AS audit_name, a.status AS audit_status, a.planned_start, a.actual_end
        FROM tdr_audit_plan_items i JOIN tdr_audit_universe u ON u.id=i.universe_id
        LEFT JOIN tdr_audits a ON a.id=i.audit_id WHERE i.plan_id=? ORDER BY i.quarter, i.priority_score DESC""", (plan_id,))
    for i in items:
        i["progress"] = ("cancelled" if i["status"] == "cancelled" else "deferred" if i["status"] == "deferred" else
                         "done" if i["audit_status"] in ("completed", "closed") else "in_progress" if i["audit_status"] ==
                         "in_progress" else "scheduled" if i["audit_id"] else "not_started")
    counts = {}
    for i in items:
        counts[i["progress"]] = counts.get(i["progress"], 0) + 1
    active = [i for i in items if i["progress"] not in ("cancelled", "deferred")]
    plan["items"] = items
    plan["counts"] = counts
    plan["completion_pct"] = round(100 * counts.get("done", 0) / len(active), 1) if active else None
    # DNT-AN-03 (K-068): süresi yazılmamış kalem politikadaki varsayılan adam-günle sayılır; kapasiteyle karşılaştırılır
    selection = _keyed_policy(db, "audit_plan.selection", PLAN_SELECTION_DEFAULT)
    plan["default_days"] = selection["default_days"]
    plan["planned_days"] = sum(i["planned_days"] or selection["default_days"] for i in active)
    plan["days_estimated"] = sum(1 for i in active if not i["planned_days"])
    plan["over_capacity"] = bool(plan["capacity_days"] and plan["planned_days"] > plan["capacity_days"])
    plan["capacity_gap"] = plan["planned_days"] - plan["capacity_days"] if plan["capacity_days"] else None
    plan["weights"] = _keyed_policy(db, "audit_plan.weights", PLAN_WEIGHTS_DEFAULT)
    plan["selection"] = selection
    return plan


def plan_context(c):
    authz.check(c.principal, PLANS, "read")
    return plan_context_data(c.db, c.params["id"])


def approve_plan(c):
    authz.require_human(c.principal)
    plan = crud.get(c.db, PLANS, c.params["id"])
    if c.principal.role != "ADMIN":
        raise crud.Forbidden("Yıllık denetim planını Yönetici onaylar (denetim komitesi kararı)")
    if plan["status"] != "draft":
        raise crud.Conflict("Plan taslak değil")
    if c.principal.username == plan["created_by"]:
        raise crud.Forbidden("Planı hazırlayan onaylayamaz (dört göz)")
    if not one(c.db, "SELECT id FROM tdr_audit_plan_items WHERE plan_id=? LIMIT 1", (plan["id"],)):
        raise crud.Invalid("Boş plan onaylanamaz")
    data = plan_context_data(c.db, plan["id"])
    note = str(c.body.get("note") or "").strip()
    if data["over_capacity"] and len(note) < 10:       # DNT-AN-03 (K-068)
        raise crud.Invalid(f"Planlanan iş yükü ({data['planned_days']} adam-gün) kapasiteyi ({data['capacity_days']} "
                           "adam-gün) aşıyor; onaylamak için gerekçeyi yazın (en az 10 karakter) veya kalemleri "
                           "azaltın")
    c.db.execute("UPDATE tdr_audit_plans SET status='approved', approved_by=?, approved_at=?, approval_note=?, updated_at=? "
                 "WHERE id=?", (c.principal.username, utcnow(), note[:2000] or None, utcnow(), plan["id"]))
    audit.log(c.db, c.principal, "APPROVE", "audit_plans", plan["id"],
              {"note": note or None, "planned_days": data["planned_days"], "capacity_days": data["capacity_days"],
               "over_capacity": data["over_capacity"]})
    return plan_context_data(c.db, plan["id"])


def review_plan(c):
    """DNT-AN-07 (K-068): {note}: denetim programının gözden geçirmesi (ISO 19011 md. 5.7): hedeflere ulaşma, program
    riskleri, kapasite ve iyileştirme. Onaylı veya kapanmış planda; son gözden geçirme planda, hepsi iz kaydında kalır."""
    authz.require_human(c.principal)
    authz.check(c.principal, PLANS, "write")
    plan = crud.get(c.db, PLANS, c.params["id"])
    if plan["status"] == "draft":
        raise crud.Conflict("Program gözden geçirmesi onaylı planda yapılır")
    note = str(c.body.get("note") or "").strip()
    if len(note) < 20:
        raise crud.Invalid("Gözden geçirme notunu yazın (en az 20 karakter): hedeflere ulaşma, program riskleri, "
                           "kapasite ve iyileştirme")
    c.db.execute("UPDATE tdr_audit_plans SET review_note=?, reviewed_by=?, reviewed_at=?, updated_at=? WHERE id=?",
                 (note[:4000], c.principal.username, utcnow(), utcnow(), plan["id"]))
    audit.log(c.db, c.principal, "REVIEW", "audit_plans", plan["id"], {"note": note})
    return plan_context_data(c.db, plan["id"])


def close_plan(c):
    """Onaylı yıllık planı kapatır (yıl sonu). Durum yalnızca onay ve kapatma uçlarından değişir (DNT-AN-01)."""
    authz.require_human(c.principal)
    authz.check(c.principal, PLANS, "write")
    plan = crud.get(c.db, PLANS, c.params["id"])
    if plan["status"] != "approved":
        raise crud.Conflict("Yalnızca onaylı plan kapatılır")
    note = (c.body.get("note") or "").strip()
    if len(note) < 5:
        raise crud.Invalid("Kapanış notunu yazın (gerçekleşme ve ertelenen kalemler)")
    c.db.execute("UPDATE tdr_audit_plans SET status='closed', notes=?, updated_at=? WHERE id=?",
                 ((plan["notes"] + "\n\n" if plan["notes"] else "") + "Kapanış: " + note[:2000], utcnow(), plan["id"]))
    audit.log(c.db, c.principal, "CLOSE", "audit_plans", plan["id"], {"note": note})
    return plan_context_data(c.db, plan["id"])


def _plan_rules(db, data, current, principal):
    if current is None:
        data["created_by"] = principal.username if principal else "system"
    elif principal is not None and current["status"] != "draft" and set(data) - {"notes", "program_risks", "updated_at"}:
        raise crud.Conflict("Onaylı veya kapanmış planın kapsamı değiştirilemez; kalem durumlarını güncelleyin")
    if merged_int(data, current, "capacity_days") is not None and merged_int(data, current, "capacity_days") < 0:
        raise crud.Invalid("Kapasite negatif olamaz")


def merged_int(data, current, key):
    value = data.get(key, (current or {}).get(key))
    return int(value) if value not in (None, "") else None


def _universe_rules(db, data, current, principal):
    """DNT-AN-04/05 (K-068): doğal risk 1–5, sıklık 1–120 ay; CMDB kaydı varsa doğrulanır."""
    merged = {**(current or {}), **data}
    for key, lo, hi, label in (("inherent_rating", 1, 5, "Doğal risk derecesi 1–5"),
                               ("frequency_months", 1, 120, "Denetim sıklığı 1–120 ay")):
        if merged.get(key) not in (None, "") and not lo <= int(merged[key]) <= hi:
            raise crud.Invalid(f"{label} arasında olmalı")
    if data.get("ci_id"):
        if "id" not in db.columns("tdr_cmdb_cis"):
            raise crud.Invalid("CMDB modülü kapalı; uygulama öğesi CMDB kaydına bağlanamaz")
        if not one(db, "SELECT id FROM tdr_cmdb_cis WHERE id=?", (data["ci_id"],)):
            raise crud.Invalid("CMDB kaydı bulunamadı")


UNIVERSE.before_save = _universe_rules


def _plan_item_rules(db, data, current, principal):
    """Taslak planda kalem serbestçe düzenlenir; onaylı planda yalnızca kalemin durumu (Planda, Ertelendi, İptal)
    değişir; kapanmış planın kalemi değişmez (DNT-AN-02)."""
    if principal is None:
        return
    plan_id = data.get("plan_id") or (current or {}).get("plan_id")
    plan = one(db, "SELECT status FROM tdr_audit_plans WHERE id=?", (plan_id,))
    if not plan:
        return
    if current is None:
        if plan["status"] != "draft":
            raise crud.Conflict("Onaylı plana kalem eklenemez; değişiklik için yeni plan onayı gerekir")
        return
    changed = {k for k, v in data.items() if k != "updated_at" and v != current.get(k)}
    if "plan_id" in changed:
        raise crud.Invalid("Kalem başka bir plana taşınamaz")
    if plan["status"] == "closed" and changed:
        raise crud.Conflict("Kapanmış planın kalemi değiştirilemez")
    if plan["status"] == "approved" and changed - {"status"}:
        raise crud.Conflict("Onaylı planda yalnızca kalem durumu değiştirilebilir (Planda, Ertelendi, İptal)")
    if "status" in changed and current["audit_id"] and data["status"] != "planned":
        raise crud.Conflict("Denetimi açılmış kalem ertelenemez veya iptal edilemez; denetimi iptal edin")


PLANS.before_save = _plan_rules
PLAN_ITEMS.before_save = _plan_item_rules


def start_item(c):
    """Plan kaleminden denetim açar (kapsam sonra seçilir) ve kaleme bağlar."""
    authz.require_human(c.principal)
    authz.check(c.principal, AUDITS, "write")
    item = crud.get(c.db, PLAN_ITEMS, c.params["id"])
    if item["audit_id"]:
        raise crud.Conflict("Bu kalem için denetim zaten açılmış")
    u = crud.get(c.db, UNIVERSE, item["universe_id"])
    plan = crud.get(c.db, PLANS, item["plan_id"])
    if plan["status"] != "approved":
        raise crud.Conflict("Denetim yalnızca onaylı plandan açılır")
    if item["status"] != "planned":
        raise crud.Conflict("Ertelenen veya iptal edilen kalemden denetim açılamaz")
    q = int(item["quarter"][1])
    start = date(int(plan["year"]), 3 * (q - 1) + 1, 15)
    days = item["planned_days"] or _keyed_policy(c.db, "audit_plan.selection", PLAN_SELECTION_DEFAULT)["default_days"]
    data = {"code": crud.next_code(c.db, AUDITS), "name": f"{u['name']} denetimi — {plan['year']} {item['quarter']}",
            "kind": "supplier" if u["supplier_id"] else "internal", "supplier_id": u["supplier_id"],
            "company_id": u["company_id"], "audit_objective": item["rationale"], "planned_start": start.isoformat(),
            "planned_end": (start + timedelta(days=max(int(days), 1) + 4)).isoformat(),
            "status": "planned", "revision": 0, "created_at": utcnow()}
    data = {k: v for k, v in data.items() if v is not None}
    audit_id = c.db.execute(f"INSERT INTO tdr_audits ({', '.join(data)}) VALUES ({', '.join('?' * len(data))})",
                            tuple(data.values())).lastrowid
    if u["process_id"]:
        c.db.execute("INSERT INTO tdr_audit_processes (audit_id, process_id) VALUES (?,?)", (audit_id, u["process_id"]))
    c.db.execute("UPDATE tdr_audit_plan_items SET audit_id=?, updated_at=? WHERE id=?", (audit_id, utcnow(), item["id"]))
    audit.log(c.db, c.principal, "CREATE", "audits", audit_id, {"plan_item": item["id"], "name": data["name"]})
    return 201, {"audit_id": audit_id}


# ------------------------------------------------------------------ sertifikalar

def _cert_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    for key, label in (("issued_on", "Veriliş tarihi"), ("expires_on", "Geçerlilik sonu"), ("next_surveillance", "Gözetim tarihi")):
        _date(merged.get(key), label)
    if merged.get("issued_on") and merged.get("expires_on") and str(merged["expires_on"]) <= str(merged["issued_on"]):
        raise crud.Invalid("Geçerlilik sonu veriliş tarihinden sonra olmalı")
    # DNT-AN-44 (K-068): gözetim tarihi geçerlilik aralığında, son denetim belgelendirme türünde, kanıt görünür olmalı
    surveillance = str(merged.get("next_surveillance") or "")[:10]
    if surveillance and ((merged.get("issued_on") and surveillance < str(merged["issued_on"])[:10]) or
                         surveillance > str(merged.get("expires_on") or "9999")[:10]):
        raise crud.Invalid("Gözetim tarihi veriliş tarihiyle geçerlilik sonu arasında olmalı")
    if data.get("last_audit_id") and data["last_audit_id"] != (current or {}).get("last_audit_id"):
        a = one(db, "SELECT kind FROM tdr_audits WHERE id=?", (data["last_audit_id"],))
        if not a or a["kind"] != "certification":
            raise crud.Invalid("Son denetim 'Belgelendirme' türünde bir denetim olmalı")
    if data.get("evidence_id") and data["evidence_id"] != (current or {}).get("evidence_id"):
        ev = one(db, "SELECT * FROM tdr_evidence WHERE id=?", (data["evidence_id"],))
        if not ev or not evidence_visible(principal, ev, db):
            raise crud.Invalid("Kanıt bulunamadı")


def certification_audit_done(db, audit_id, principal, status):
    """DNT-AN-44 (K-068): tamamlanan belgelendirme denetimi, kapsamındaki standardın geçerli (veya askıdaki)
    sertifikasında son denetim olarak kaydedilir; şirket seçiliyse şirket de eşleşmelidir."""
    a = one(db, "SELECT kind, company_id FROM tdr_audits WHERE id=?", (audit_id,))
    if status not in ("completed", "closed") or not a or a["kind"] != "certification":
        return
    company, args = "", [audit_id]
    if a["company_id"]:                     # PostgreSQL tipsiz "? IS NULL" parametresini kabul etmez
        company, args = " AND (c.company_id IS NULL OR c.company_id=?)", [audit_id, a["company_id"]]
    for cert in rows(db, """SELECT c.id, c.last_audit_id FROM tdr_certifications c JOIN tdr_audit_standards s
            ON s.standard_id=c.standard_id WHERE s.audit_id=? AND c.status IN ('active','suspended')""" + company, args):
        db.execute("UPDATE tdr_certifications SET last_audit_id=?, updated_at=? WHERE id=?", (audit_id, utcnow(), cert["id"]))
        audit.log(db, principal, "UPDATE", "certifications", cert["id"],
                  {"önceki": {"last_audit_id": cert["last_audit_id"]}, "yeni": {"last_audit_id": audit_id},
                   "neden": "Belgelendirme denetimi tamamlandı"})


AUDIT_CONCLUDED_HOOKS.append(certification_audit_done)


CERTIFICATIONS.before_save = _cert_rules
# DNT-AN-46: dış denetçi yalnızca son denetimi kendisine atanmış sertifikayı görür
CERTIFICATIONS.row_filter, CERTIFICATIONS.can_read = audit_scoped("last_audit_id")


@reminder
def certification_reminders(db, app):
    if not app.enabled("grc"):
        return 0
    days = int(policy(db, "certification.warning_days", 90))
    limit = (date.today() + timedelta(days=days)).isoformat()
    n = 0
    # DNT-AN-42 (K-068): geçerlilik sonu geçen sertifika kendiliğinden Süresi doldu olur; sahibine bir kez bildirilir
    for r in rows(db, "SELECT id, code, title, owner, status, expires_on FROM tdr_certifications WHERE status IN "
                      "('active','suspended') AND expires_on < ?", (_today(),)):
        db.execute("UPDATE tdr_certifications SET status='expired', updated_at=? WHERE id=?", (utcnow(), r["id"]))
        audit.log(db, SYSTEM, "UPDATE", "certifications", r["id"],
                  {"önceki": {"status": r["status"]}, "yeni": {"status": "expired"},
                   "neden": f"Geçerlilik sonu {str(r['expires_on'])[:10]} geçti"})
        n += _notify(db, "certification.expiring", f"Sertifikanın süresi doldu: {r['title']}",
                     f"Geçerlilik sonu {str(r['expires_on'])[:10]} idi; durum Süresi doldu olarak güncellendi. Yenilendiyse "
                     "yeni sertifikayı kaydedin.", users=[r["owner"]] if r["owner"] else [],
                     link=f"#/r/certifications/{r['id']}", object_type="certifications", object_id=r["id"],
                     dedupe=f"srt:expired:{r['id']}")
    for r in rows(db, "SELECT id, code, title, owner, expires_on, next_surveillance FROM tdr_certifications WHERE status='active' "
                      "AND (expires_on <= ? OR next_surveillance <= ?)", (limit, limit)):
        when = min(str(x) for x in (r["expires_on"], r["next_surveillance"]) if x)
        n += _notify(db, "certification.expiring", f"Sertifika takvimi: {r['title']}", f"Yaklaşan tarih: {when}",
                     users=[r["owner"]] if r["owner"] else [], link=f"#/r/certifications/{r['id']}",
                     object_type="certifications", object_id=r["id"], dedupe=f"srt:{r['id']}:{when}:{date.today():%Y-%m}")
    return n


def register(app):
    app.route("POST", API + "/evidence_requests/bulk", bulk_requests)
    app.route("GET", API + "/evidence_requests/{id}/candidates", candidates)
    app.route("POST", API + "/evidence_requests/{id}/submit", submit, max_body=MAX_UPLOAD_BODY)
    app.route("POST", API + "/evidence_requests/{id}/review", review)
    app.route("POST", API + "/evidence_requests/{id}/cancel", cancel)
    app.route("POST", API + "/workpapers/{id}/submit", wp_submit)
    app.route("POST", API + "/workpapers/{id}/review", wp_review)
    app.route("POST", API + "/findings/{id}/request-response", request_response)
    app.route("POST", API + "/findings/{id}/response", respond)
    app.route("POST", API + "/findings/{id}/escalation", decide_escalation)
    app.route("GET", API + "/audits/{id}/report", report)
    app.route("POST", API + "/audits/{id}/report/publish", publish_report)
    app.route("POST", API + "/audits/{id}/report-draft", report_draft)
    app.route("GET", API + "/audit_universe/priorities", priorities_route)
    app.route("GET", API + "/audit_plans/{id}/context", plan_context)
    app.route("POST", API + "/audit_plans/{id}/generate", generate_plan)
    app.route("POST", API + "/audit_plans/{id}/approve", approve_plan)
    app.route("POST", API + "/audit_plans/{id}/close", close_plan)
    app.route("POST", API + "/audit_plans/{id}/review", review_plan)
    app.route("POST", API + "/audit_plan_items/{id}/start", start_item)


def seed(db):
    for code, (value, description) in DEFAULT_POLICIES.items():
        db.execute("INSERT INTO tdr_policies (code, value_json, description) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                   (code, json.dumps(value), description))


def _register_policy_rules():                      # PLT-AN-20, K-062: her parametrenin doğrulayıcısı vardır
    from .core import POLICY_RULES, bool_rule, choice_rule, int_rule, keyed_ints_rule
    POLICY_RULES.update({"audit_plan.weights": keyed_ints_rule(tuple(PLAN_WEIGHTS_DEFAULT), 0, 100, "Ağırlıklar"),
                         "audit_plan.selection": _selection_rule,
                         "audit.independence": choice_rule(("warn", "block"), "Tarafsızlık kuralı"),
                         "finding.response_days": int_rule(1, 180, "Yanıt süresi (gün)"),
                         "finding.disagreement_escalation": bool_rule(),
                         "audit.require_workpaper_review": bool_rule(),
                         "certification.warning_days": int_rule(1, 365, "Uyarı süresi (gün)"),
                         "evidence_request.default_days": int_rule(1, 365, "Teslim süresi (gün)")})


def _selection_rule(value):
    from .core import keyed_ints_rule
    keyed_ints_rule(tuple(PLAN_SELECTION_DEFAULT), 0, 1000, "Plan önerisi")(value)
    if not 1 <= value["max_items"] <= 200 or not 1 <= value["default_days"] <= 365:
        raise crud.Invalid("Plan önerisi: max_items 1–200, default_days 1–365 arasında olmalı")


_register_policy_rules()
