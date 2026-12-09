"""Uyum (ikinci hat) — grc modülünün parçası (K-026).

- Yükümlülük envanteri: mevzuat (KVKK, BDDK, SPK, TCMB, BTK...) ve sözleşme yükümlülükleri madde bazında; yükümlülük →
  kontrol ve standart maddesi eşlemesi; uyum durumu kontrollerin son test sonucundan ve açık bulgulardan türetilir;
  "değişiklik incelemesi" etkilenen kontrol, süreç ve maddeleri gösterir.
- Politika istisnaları: gerekçe, telafi edici kontrol, kapsam ve süre; talep eden onaylayamaz (dört göz); süre politikayla
  sınırlı; süresi dolan istisna kendiliğinden "süresi doldu" olur, bitişten önce hatırlatılır.
- Okundu beyanı (attestation): yayımlanmış politikanın geçerli revizyonu için kampanya; hedef kişiler beyanı kendisi verir,
  verilen beyan değiştirilemez; kampanya kapanınca sonuç dosyası kanıt olarak politikaya eşli kontrollere bağlanır.
- Uygulanabilirlik bildirimi (SoA): maddenin uygulanabilirliği, gerekçesi, karşılayan kontroller ve son sonuçları,
  istisnalar, dokümanlar ve maddeyi etkileyen açık bulgular; yazdırılabilir ve CSV. K-068: Yönetici onayıyla
  değişmez sürüm (SHA-256), dahil etme gerekçesi, test sıklığı geçmiş kontrolde "Kısmen", isteğe bağlı dış denetçi
  erişimi (atanmış denetimin standartları).
"""
import hashlib
import io
import json
from datetime import date, timedelta

from .. import audit, auth as authz, crud
from ..db import one, rows, utcnow
from ..files import SafeCsv
from ..http import API, Raw
from ..schema import RESOURCES, Resource, fk
from . import reminder
from .core import POLICY_RULES, SECOND_LINE_ROLES, _bool_rule, policy, second_line_guard
from .grc import ASSURANCE, CONTRIBUTORS, _date, _external, _external_controls, _ids, store_file, test_state

M = "grc"
SYSTEM = authz.Principal("system", "ADMIN", "system", "Zamanlanmış görev")   # günlük iş (hatırlatma, kendiliğinden kapanış)
REGULATORS = ("kvkk", "bddk", "spk", "tcmb", "btk", "epdk", "masak", "sgk", "customer", "other")

OBLIGATIONS = Resource("obligations", "Yükümlülükler", {
    "code": "TEXT UNIQUE", "title": "TEXT NOT NULL", "source_type": "TEXT NOT NULL DEFAULT 'law'",
    "source": "TEXT NOT NULL", "article": "TEXT", "regulator": "TEXT", "description": "TEXT",
    "company_id": fk("companies", False), "process_id": fk("processes", False), "owner": "TEXT",
    "applicability": "TEXT NOT NULL DEFAULT 'applicable'", "status": "TEXT NOT NULL DEFAULT 'active'",
    "criticality": "TEXT NOT NULL DEFAULT 'medium'", "effective_date": "DATE", "review_date": "DATE",
    "penalty": "TEXT", "reference_url": "TEXT", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="YKM", search=("code", "title", "source", "article"), write_roles=SECOND_LINE_ROLES,
    enums={"source_type": ("law", "regulation", "communique", "contract", "standard", "internal", "other"),
           "regulator": REGULATORS, "applicability": ("applicable", "not_applicable", "under_review"),
           "status": ("active", "retired"), "criticality": ("low", "medium", "high", "critical")})
OBLIGATIONS.write_guard = second_line_guard      # ikinci hat kaydı (K-054)
OBLIGATION_LINKS = {"controls": ("obligation_controls", "control_id", "controls"),
                    "clauses": ("obligation_clauses", "clause_id", "clauses")}
for _name, (_table, _col, _target) in OBLIGATION_LINKS.items():
    Resource(_table, "Yükümlülük eşlemesi", {"obligation_id": fk("obligations", cascade=True), _col: fk(_target, cascade=True)},
             module=M, unique=(("obligation_id", _col),), api=(), search=())

EXCEPTIONS = Resource("policy_exceptions", "Politika İstisnaları", {
    "code": "TEXT UNIQUE", "title": "TEXT NOT NULL", "subject_type": "TEXT", "document_id": fk("documents", False),
    "control_id": fk("controls", False), "obligation_id": fk("obligations", False),
    "scope": "TEXT NOT NULL", "justification": "TEXT NOT NULL", "risk_level": "TEXT NOT NULL DEFAULT 'medium'",
    "risk_link": "TEXT", "risk_id": fk("supplier_risks", False), "compensating_controls": "TEXT",
    "compensating_control_id": fk("controls", False), "owner": "TEXT NOT NULL", "org_unit_id": fk("org_units", False),
    "start_date": "DATE NOT NULL", "end_date": "DATE NOT NULL", "renewal_of": fk("policy_exceptions", False),
    "status": "TEXT NOT NULL DEFAULT 'requested'", "requested_by": "TEXT", "approver": "TEXT", "decided_at": "TIMESTAMP",
    "decision_note": "TEXT", "closed_at": "TIMESTAMP", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP",
    # KNT-AN-29 (K-067): süresi dolan ve yenilenmeyen istisnada sahibin kapanış teyidi ve açılan kontrol görevi
    "closure_confirmed_by": "TEXT", "closure_confirmed_at": "TIMESTAMP", "closure_note": "TEXT",
    "followup_task_id": fk("control_tasks", False)},
    module=M, code_prefix="IST", code_yearly=True, search=("code", "title", "scope"), write_roles=CONTRIBUTORS,
    readonly=("status", "requested_by", "approver", "decided_at", "decision_note", "closed_at", "closure_confirmed_by",
              "closure_confirmed_at", "closure_note", "followup_task_id"),
    enums={"subject_type": ("control", "obligation", "document"), "risk_link": ("existing", "new", "none"),
           "risk_level": ("low", "medium", "high", "critical"),
           "status": ("requested", "approved", "rejected", "expired", "revoked", "closed")})
SUBJECTS = {"control": "control_id", "obligation": "obligation_id", "document": "document_id"}
SUBJECT_LABELS = {"control": "kontrol", "obligation": "yükümlülük", "document": "politika / prosedür"}

CAMPAIGNS = Resource("attestation_campaigns", "Okundu Beyanı Kampanyaları", {
    "code": "TEXT UNIQUE", "title": "TEXT NOT NULL", "document_id": fk("documents"), "revision": "INTEGER",
    "statement": "TEXT NOT NULL", "audience": "TEXT NOT NULL DEFAULT 'all'", "due_date": "DATE NOT NULL",
    "status": "TEXT NOT NULL DEFAULT 'draft'", "launched_at": "TIMESTAMP", "closed_at": "TIMESTAMP",
    "evidence_id": fk("evidence", False), "created_by": "TEXT", "created_at": "TIMESTAMP NOT NULL",
    "updated_at": "TIMESTAMP"},
    module=M, code_prefix="OKB", search=("code", "title"), write_roles={"ADMIN"},
    readonly=("revision", "status", "launched_at", "closed_at", "evidence_id", "created_by"),
    enums={"audience": ("all", "units"), "status": ("draft", "open", "closed")})
Resource("attestation_units", "Okundu beyanı hedef birimi", {
    "campaign_id": fk("attestation_campaigns", cascade=True), "org_unit_id": fk("org_units")},
    module=M, unique=(("campaign_id", "org_unit_id"),), api=(), search=())
ATTESTATIONS = Resource("attestations", "Okundu Beyanları", {
    "campaign_id": fk("attestation_campaigns"), "username": "TEXT NOT NULL", "display_name": "TEXT",
    "status": "TEXT NOT NULL DEFAULT 'pending'", "acknowledged_at": "TIMESTAMP", "revision": "INTEGER",
    "created_at": "TIMESTAMP NOT NULL"},
    module=M, unique=(("campaign_id", "username"),), api=("list", "get"), search=("username", "display_name"),
    write_roles={"ADMIN"}, enums={"status": ("pending", "acknowledged")})

ATTESTATIONS.row_filter = lambda p: ("1=1", ()) if p is None or p.role in ASSURANCE else ("username = ?", (p.username,))

DEFAULT_POLICIES = {
    "exceptions.max_days": (365, "Politika istisnasının en uzun süresi (gün); daha uzun süre yeniden onay ister."),
    "exceptions.warning_days": (14, "İstisna bitişinden bu kadar gün önce sahibine ve onaylayana hatırlatılır."),
    "exceptions.max_renewals": (2, "Bir istisnanın en çok kaç kez yenilenebileceği; sonrası kalıcı çözüm veya politika "
                                   "değişikliği ister."),
    # K-067 (Bölüm 05 [Eksik])
    "exceptions.expiry_followup": (True, "Süresi dolan ve yenilenmeyen istisnada sahipten kapanış teyidi istenir; konu "
                                         "görev üreten manuel bir kontrolse ayrıca olaya bağlı kontrol görevi açılır "
                                         "(KNT-AN-29). false: yalnızca kapanış teyidi istenir."),
    "obligation.stale_test_unassessed": (True, "true: testi sıklığına göre gecikmiş kontrolün eski sonucu yükümlülüğün "
                                               "uyum durumunda sayılmaz (değerlendirilmedi gibi) (KNT-AN-25)."),
    "obligation.review_warning_days": (14, "Yükümlülüğün gözden geçirme tarihinden bu kadar gün önce ve tarih geçince "
                                           "sahibine günlük hatırlatma gider (KNT-AN-24)."),
    "attestation.reminder_days": (3, "Okundu beyanı son tarihinden bu kadar gün önce beyan vermeyenlere hatırlatma "
                                     "gider; son tarih geçince kişiye ve birim yöneticisine üst bildirim gider (KNT-AN-31)."),
    "attestation.auto_close_days": (30, "Okundu beyanı kampanyası son tarihten bu kadar gün sonra kendiliğinden kapanır "
                                        "ve sonuç kanıtı üretilir. 0: kendiliğinden kapanmaz (KNT-AN-31)."),
    # K-068 (Bölüm 06)
    "soa.stale_tests_partial": (True, "SoA'da test sıklığı geçmiş (gecikmiş) kontrolün son başarılı sonucu yeterli "
                                      "sayılmaz; madde \"Kısmen\" olur (DNT-AN-40)."),
    "audit.external_soa": (False, "Dış denetçi, atandığı denetimin kapsamındaki standartların SoA'sını salt okunur görür "
                                  "(DNT-AN-41). Varsayılan kapalı."),
}

# DNT-AN-38 (K-068): SoA onayı; onaylanan hâl değişmez sürüm olarak SHA-256 ile saklanır (ISO/IEC 27001 md. 6.1.3 d)
SOA_VERSIONS = Resource("soa_versions", "SoA sürümleri", {
    "standard_id": fk("standards"), "version": "INTEGER NOT NULL", "content": "TEXT NOT NULL", "sha256": "TEXT NOT NULL",
    "note": "TEXT", "approved_by": "TEXT NOT NULL", "approved_at": "TIMESTAMP NOT NULL"},
    module=M, api=(), search=(), immutable=True, unique=(("standard_id", "version"),))
RISK_SCORES = {"low": (2, 2), "medium": (3, 3), "high": (3, 5), "critical": (5, 5)}   # onayda açılan riskin ilk puanı


def _int_between(low, high, label):
    def check(value):
        if type(value) is not int or not low <= value <= high:
            raise crud.Invalid(f"{label} {low}–{high} arasında tamsayı olmalı")
    return check


POLICY_RULES.update({"exceptions.max_days": _int_between(1, 1095, "En uzun süre (gün)"),
                     "exceptions.warning_days": _int_between(1, 180, "Hatırlatma (gün)"),
                     "exceptions.max_renewals": _int_between(0, 10, "En çok yenileme"),
                     "exceptions.expiry_followup": lambda v: _bool_rule(v, "Değer"),
                     "obligation.stale_test_unassessed": lambda v: _bool_rule(v, "Değer"),
                     "obligation.review_warning_days": _int_between(1, 180, "Hatırlatma (gün)"),
                     "attestation.reminder_days": _int_between(0, 60, "Hatırlatma (gün)"),
                     "attestation.auto_close_days": _int_between(0, 365, "Kendiliğinden kapanış (gün)")})
POLICY_RULES.update({"soa.stale_tests_partial": lambda v: _bool_check(v), "audit.external_soa": lambda v: _bool_check(v)})


def _bool_check(value):
    from .core import _bool_rule
    _bool_rule(value, "Değer")


def _today():
    return date.today().isoformat()


def _notify(db, *args, **kw):
    from .. import notify
    return notify.enqueue(db, *args, **kw)


# ------------------------------------------------------------------ yükümlülükler

def _obligation_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    for key, label in (("effective_date", "Yürürlük tarihi"), ("review_date", "Gözden geçirme tarihi")):
        _date(merged.get(key), label)
    if merged.get("reference_url") and not str(merged["reference_url"]).startswith("https://"):
        raise crud.Invalid("Kaynak bağlantısı https:// ile başlamalı")


OBLIGATIONS.before_save = _obligation_rules


def obligation_state(db, obligation_id):
    """Yükümlülüğün uyum durumu (KNT-AN-25, K-067): etkin kontrolü yoksa veya hiçbirinin geçerli test sonucu yoksa
    değerlendirilmedi; başarısız sonuç veya açık bulgu uyumsuz; etkin kontrollerin hepsi geçerli testle başarılıysa
    uyumlu; aksi kısmen. Testi sıklığına göre gecikmiş kontrolün eski sonucu sayılmaz (`obligation.stale_test_unassessed`).
    Geçerli istisnası olan ve uyumsuz olmayan yükümlülük "istisnalı"dır; istisnasız durum `base_state`te kalır.
    Pasif ve testi gecikmiş kontroller ayrıca listelenir."""
    controls = rows(db, """SELECT k.id, k.code, k.name, k.active, k.frequency, k.test_frequency,
        (SELECT x.status FROM tdr_executions x WHERE x.control_id=k.id ORDER BY x.executed_at DESC, x.id DESC LIMIT 1)
        AS last_status, (SELECT x.executed_at FROM tdr_executions x WHERE x.control_id=k.id ORDER BY x.executed_at DESC,
        x.id DESC LIMIT 1) AS last_executed_at FROM tdr_controls k
        JOIN tdr_obligation_controls m ON m.control_id=k.id WHERE m.obligation_id=? ORDER BY k.code""", (obligation_id,))
    for k in controls:
        k["test_state"] = test_state(k, {"executed_at": k["last_executed_at"]} if k["last_executed_at"] else None)["state"]
    ids = [k["id"] for k in controls] or [0]
    findings = rows(db, f"""SELECT id, code, title, severity, status FROM tdr_findings WHERE status IN ('open','in_progress')
        AND control_id IN ({','.join('?' * len(ids))}) ORDER BY id DESC""", ids)
    exceptions = rows(db, """SELECT id, code, title, end_date, status FROM tdr_policy_exceptions WHERE status='approved'
        AND end_date >= ? AND (obligation_id=? OR control_id IN (SELECT control_id FROM tdr_obligation_controls
        WHERE obligation_id=?))""", (_today(), obligation_id, obligation_id))
    stale_rule = policy(db, "obligation.stale_test_unassessed", True)
    active = [k for k in controls if k["active"]]
    stale = [k for k in active if k["last_status"] and k["test_state"] == "overdue"]
    fresh = [k for k in active if k["last_status"] and not (stale_rule and k["test_state"] == "overdue")]
    statuses = [k["last_status"] for k in fresh]
    if not active:
        base = "not_assessed"
    elif "fail" in statuses or findings:
        base = "non_compliant"
    elif not statuses:
        base = "not_assessed"
    elif len(fresh) == len(active) and all(s == "pass" for s in statuses):
        base = "compliant"
    else:
        base = "partial"
    state = "exception" if exceptions and base != "non_compliant" else base
    return {"state": state, "base_state": base, "controls": controls, "findings": findings, "exceptions": exceptions,
            "inactive_controls": [{"id": k["id"], "code": k["code"], "name": k["name"]} for k in controls if not k["active"]],
            "stale_controls": [{"id": k["id"], "code": k["code"], "name": k["name"], "last_executed_at": k["last_executed_at"]}
                               for k in stale]}


def obligation_context(c):
    authz.check(c.principal, OBLIGATIONS, "read")
    item = crud.get(c.db, OBLIGATIONS, c.params["id"])
    item.update(obligation_state(c.db, item["id"]))
    item["clauses"] = rows(c.db, """SELECT cl.id, cl.code, cl.title, s.code AS standard FROM tdr_clauses cl
        JOIN tdr_obligation_clauses m ON m.clause_id=cl.id JOIN tdr_standards s ON s.id=cl.standard_id
        WHERE m.obligation_id=? ORDER BY s.code, cl.code""", (item["id"],))
    ids = [k["id"] for k in item["controls"]] or [0]
    marks = ",".join("?" * len(ids))
    item["processes"] = rows(c.db, f"""SELECT DISTINCT p.id, p.code, p.name FROM tdr_processes p JOIN tdr_control_processes m
        ON m.process_id=p.id WHERE m.control_id IN ({marks}) ORDER BY p.name""", ids)
    item["documents"] = rows(c.db, f"""SELECT DISTINCT d.id, d.code, d.title, d.status FROM tdr_documents d JOIN
        tdr_control_documents m ON m.document_id=d.id WHERE m.control_id IN ({marks}) ORDER BY d.code""", ids)
    item["reviews"] = [{**r, "changes": json.loads(r.pop("changes_json") or "null")} for r in rows(
        c.db, """SELECT occurred_at, actor, method, changes_json FROM tdr_audit_log WHERE object_type='obligations'
        AND object_id=? AND method IN ('CHANGE_REVIEW','REVIEW_COMPLETE') ORDER BY occurred_at DESC, id DESC LIMIT 20""",
        (str(item["id"]),))]
    return item


def obligation_links(c):
    obligation = crud.get(c.db, OBLIGATIONS, c.params["id"])
    authz.check(c.principal, OBLIGATIONS, "write")
    second_line_guard(c.db, c.principal)
    changed = {}
    for key, (table, col, target) in OBLIGATION_LINKS.items():
        if key not in c.body:
            continue
        ids = _ids(c.body[key], key)
        res = RESOURCES[target]
        if ids and len(rows(c.db, f"SELECT id FROM {res.table} WHERE id IN ({','.join('?' * len(ids))})", ids)) != len(ids):
            raise crud.Invalid(f"{res.label}: bulunamayan kayıt seçildi")
        c.db.execute(f"DELETE FROM tdr_{table} WHERE obligation_id=?", (obligation["id"],))
        for target_id in ids:
            c.db.execute(f"INSERT INTO tdr_{table} (obligation_id, {col}) VALUES (?,?)", (obligation["id"], target_id))
        changed[key] = ids
    audit.log(c.db, c.principal, "LINK", "obligations", obligation["id"], changed)
    return obligation_context(c)


STATES = ("compliant", "partial", "non_compliant", "not_assessed", "exception")


def obligations_summary(c):
    authz.check(c.principal, OBLIGATIONS, "read")
    out, by_regulator = {s: 0 for s in STATES}, {}
    items = []
    for o in rows(c.db, "SELECT id, code, title, regulator, source, article, criticality, owner, review_date FROM "
                        "tdr_obligations WHERE status='active' AND applicability='applicable' ORDER BY code"):
        st = obligation_state(c.db, o["id"])
        out[st["state"]] += 1
        reg = by_regulator.setdefault(o["regulator"] or "other", {s: 0 for s in STATES})
        reg[st["state"]] += 1
        items.append({**o, "state": st["state"], "base_state": st["base_state"], "controls": len(st["controls"]),
                      "findings": len(st["findings"]), "exceptions": len(st["exceptions"]),
                      "stale": len(st["stale_controls"]), "inactive": len(st["inactive_controls"])})
    # KNT-AN-24 (K-067): incelemedeki yükümlülükler özetten düşmez, ayrıca izlenir
    under_review = rows(c.db, """SELECT id, code, title, regulator, owner, review_date, updated_at FROM tdr_obligations
        WHERE status='active' AND applicability='under_review' ORDER BY updated_at, code""")
    out["under_review"] = len(under_review)
    return {"counts": out, "by_regulator": by_regulator, "items": items, "under_review": under_review,
            "review_overdue": [o for o in items if o["review_date"] and str(o["review_date"]) < _today()]}


def change_review(c):
    """Mevzuat değişikliği: yükümlülüğü incelemeye alır, değişikliği kaydeder, etkilenenleri döndürür."""
    authz.require_human(c.principal)
    authz.check(c.principal, OBLIGATIONS, "write")
    second_line_guard(c.db, c.principal)
    o = crud.get(c.db, OBLIGATIONS, c.params["id"])
    note = (c.body.get("note") or "").strip()
    if len(note) < 10:
        raise crud.Invalid("Değişikliği kısaca açıklayın (ne değişti, yürürlük tarihi)")
    c.db.execute("UPDATE tdr_obligations SET applicability='under_review', updated_at=? WHERE id=?", (utcnow(), o["id"]))
    audit.log(c.db, c.principal, "CHANGE_REVIEW", "obligations", o["id"], {"note": note})
    if o["owner"]:                                           # KNT-AN-23 (K-067): kendi olay türüyle
        _notify(c.db, "obligation.change_review", f"Mevzuat değişikliği incelemesi: {o['code']} {o['title']}", note,
                users=[o["owner"]], link=f"#/r/obligations/{o['id']}", object_type="obligations", object_id=o["id"])
    return obligation_context(c)


def complete_review(c):
    """KNT-AN-24 (K-067): {applicability: applicable|not_applicable, note, effective_date?, review_date?, control_ids?}:
    değişiklik incelemesini sonuçlandırır. Etkilenen kontroller yükümlülüğe eşli kontrollerden seçilir; sahiplerine
    bildirilir. Sonuç ve gerekçe yükümlülüğün inceleme geçmişinde (denetim izi) kalır."""
    authz.require_human(c.principal)
    authz.check(c.principal, OBLIGATIONS, "write")
    second_line_guard(c.db, c.principal)
    o = crud.get(c.db, OBLIGATIONS, c.params["id"])
    if o["applicability"] != "under_review":
        raise crud.Conflict("Yükümlülük incelemede değil; önce değişiklik incelemesi başlatın")
    result = c.body.get("applicability")
    if result not in ("applicable", "not_applicable"):
        raise crud.Invalid("İnceleme sonucunu seçin: uygulanır veya uygulanmaz")
    note = str(c.body.get("note") or "").strip()
    if len(note) < 10:
        raise crud.Invalid("İnceleme sonucunu açıklayın (en az 10 karakter): ne değişti, ne yapılacak?")
    effective = _date(c.body.get("effective_date"), "Yeni yürürlük tarihi")
    review = _date(c.body.get("review_date"), "Sonraki gözden geçirme tarihi")
    affected = _ids(c.body.get("control_ids") or [], "Etkilenen kontroller")
    linked = {r["control_id"] for r in rows(c.db, "SELECT control_id FROM tdr_obligation_controls WHERE obligation_id=?",
                                            (o["id"],))}
    if set(affected) - linked:
        raise crud.Invalid("Etkilenen kontroller yükümlülüğe eşli kontrollerden seçilir; önce eşlemeyi güncelleyin")
    controls = rows(c.db, f"SELECT id, code, name, owner FROM tdr_controls WHERE id IN ({','.join('?' * len(affected))})",
                    affected) if affected else []
    c.db.execute("UPDATE tdr_obligations SET applicability=?, effective_date=COALESCE(?, effective_date), "
                 "review_date=COALESCE(?, review_date), updated_at=? WHERE id=?", (result, effective, review, utcnow(), o["id"]))
    audit.log(c.db, c.principal, "REVIEW_COMPLETE", "obligations", o["id"],
              {"applicability": result, "note": note, "effective_date": effective, "review_date": review,
               "affected_controls": [k["code"] for k in controls]}, description=f"{o['code']}: inceleme tamamlandı")
    for k in controls:
        if k["owner"]:
            _notify(c.db, "obligation.change_review", f"Mevzuat değişikliği kontrolünüzü etkiliyor: {k['code']} {k['name']}",
                    f"{o['code']} {o['title']} incelemesi tamamlandı: {note}"
                    + (f"\nYeni yürürlük tarihi: {effective}." if effective else "")
                    + "\nKontrol tanımını ve icra adımlarını gözden geçirin.", users=[k["owner"]],
                    link=f"#/r/controls/{k['id']}", object_type="controls", object_id=k["id"])
    return obligation_context(c)


@reminder
def obligation_reminders(db, app):
    """KNT-AN-24 (K-067): gözden geçirme tarihi yaklaşan veya geçen yükümlülük için sahibine günlük hatırlatma
    (aynı tarih ve aşama için bir kez)."""
    if not app.enabled("grc"):
        return 0
    limit = (date.today() + timedelta(days=int(policy(db, "obligation.review_warning_days", 14)))).isoformat()
    n = 0
    for o in rows(db, "SELECT id, code, title, owner, review_date FROM tdr_obligations WHERE status='active' AND "
                      "review_date IS NOT NULL AND review_date <= ? AND owner IS NOT NULL ORDER BY review_date", (limit,)):
        late = str(o["review_date"])[:10] < _today()
        n += _notify(db, "obligation.change_review",
                     f"Yükümlülük gözden geçirme {'tarihi geçti' if late else 'zamanı yaklaştı'}: {o['code']} {o['title']}",
                     f"Gözden geçirme tarihi: {str(o['review_date'])[:10]}. Kaynağın güncelliğini kontrol edin; değişiklik "
                     "varsa 'Değişiklik incelemesi' başlatın, yoksa sonraki gözden geçirme tarihini güncelleyin.",
                     users=[o["owner"]], link=f"#/r/obligations/{o['id']}", object_type="obligations", object_id=o["id"],
                     dedupe=f"ykm-gg:{o['id']}:{str(o['review_date'])[:10]}:{'gecti' if late else 'yaklasti'}")
    return n


# ------------------------------------------------------------------ politika istisnaları

def _effective_status(row):
    if row["status"] == "approved" and str(row["end_date"]) < _today():
        return "expired"
    return row["status"]


def _exception_rules(db, data, current, principal):
    """K-042: istisna tek bir gereksinimden (kontrol, yükümlülük veya politika/prosedür) sapmanın süreli kabulüdür.
    Risk bağı tanımlıdır: mevcut riske bağlanır, onayda risk kaydı açılır veya (yalnızca düşük/orta) gerekmez."""
    if current is not None and current["status"] != "requested":
        raise crud.Conflict("Karar verilmiş istisna değiştirilemez; yeni talep veya yenileme açın")
    # KNT-AN-27 (K-060): onay bekleyen talebi yalnızca talep eden, istisna sahibi veya Yönetici düzenler
    if current is not None and principal is not None and principal.role != "ADMIN" \
            and principal.username not in (current.get("requested_by"), current.get("owner")):
        raise crud.Forbidden("Onay bekleyen istisnayı yalnızca talep eden, istisna sahibi veya Yönetici düzenler")
    merged = {**(current or {}), **data}
    subject = merged.get("subject_type")
    if not subject:            # eski istemci: tek hedef verildiyse türü ondan çıkar
        given = [k for k, col in SUBJECTS.items() if merged.get(col)]
        if len(given) > 1:
            raise crud.Invalid("İstisna tek bir gereksinim için açılır: kontrol, yükümlülük veya politika/prosedür seçin")
        subject = data["subject_type"] = merged["subject_type"] = given[0] if given else None
    if subject not in SUBJECTS:
        raise crud.Invalid("İstisnanın neden sapma olduğunu seçin: kontrol, yükümlülük veya politika/prosedür")
    if not merged.get(SUBJECTS[subject]):
        raise crud.Invalid(f"İstisna konusu {SUBJECT_LABELS[subject]} seçilmedi")
    for kind, col in SUBJECTS.items():
        if kind != subject and merged.get(col):
            data[col] = merged[col] = None
    _date(merged.get("start_date"), "Başlangıç")
    _date(merged.get("end_date"), "Bitiş")
    if str(merged["end_date"]) < str(merged["start_date"]):
        raise crud.Invalid("Bitiş başlangıçtan önce olamaz")
    days = (date.fromisoformat(str(merged["end_date"])[:10]) - date.fromisoformat(str(merged["start_date"])[:10])).days
    limit = int(policy(db, "exceptions.max_days", 365))
    if days > limit:
        raise crud.Invalid(f"İstisna en çok {limit} gün olabilir; daha uzun ihtiyaç yenileme talebiyle yeniden onaylanır")
    high = merged.get("risk_level") in ("high", "critical")
    if high and not (merged.get("compensating_controls") or "").strip():
        raise crud.Invalid("Yüksek ve kritik istisnada telafi edici kontrol zorunlu")
    if merged.get("compensating_control_id") and merged.get("compensating_control_id") == merged.get("control_id"):
        raise crud.Invalid("Telafi edici kontrol, istisna konusu kontrolden farklı olmalı")
    link = merged.get("risk_link") or ("existing" if merged.get("risk_id") else "none")
    data["risk_link"] = merged["risk_link"] = link
    if link == "existing" and not merged.get("risk_id"):
        raise crud.Invalid("Bağlanacak risk kaydını seçin")
    if link != "existing" and merged.get("risk_id"):
        data["risk_id"] = merged["risk_id"] = None
    if high and link == "none":
        raise crud.Invalid("Yüksek ve kritik istisna risk kaydıyla izlenir: mevcut riske bağlayın veya onayda risk açılsın")
    if current is None:
        if merged.get("renewal_of"):
            _renewal_rules(db, merged)
        data["requested_by"] = principal.username if principal else "system"
        data["status"] = "requested"
    elif "renewal_of" in data and data["renewal_of"] != current.get("renewal_of"):
        raise crud.Invalid("Yenilenen istisna sonradan değiştirilemez")


def _renewal_chain(db, exception_id):
    """İstisnanın önceki halkaları (yeniden eskiye)."""
    chain, seen = [], set()
    row = one(db, "SELECT id, code, renewal_of, status, start_date, end_date FROM tdr_policy_exceptions WHERE id=?",
              (exception_id,))
    while row and row["id"] not in seen:
        seen.add(row["id"])
        chain.append(row)
        row = one(db, "SELECT id, code, renewal_of, status, start_date, end_date FROM tdr_policy_exceptions WHERE id=?",
                  (row["renewal_of"],)) if row["renewal_of"] else None
    return chain


def _renewal_rules(db, merged):
    previous = one(db, "SELECT * FROM tdr_policy_exceptions WHERE id=?", (merged["renewal_of"],))
    if previous is None:
        raise crud.Invalid("Yenilenen istisna bulunamadı")
    if _effective_status(previous) not in ("approved", "expired"):
        raise crud.Invalid("Yalnızca onaylanmış veya süresi dolmuş istisna yenilenir")
    if one(db, "SELECT id FROM tdr_policy_exceptions WHERE renewal_of=? AND status IN ('requested','approved')",
           (previous["id"],)):
        raise crud.Conflict("Bu istisna için açık bir yenileme talebi zaten var")
    if previous["subject_type"] and (previous["subject_type"] != merged.get("subject_type") or
                                     previous[SUBJECTS[previous["subject_type"]]] != merged.get(SUBJECTS[previous["subject_type"]])):
        raise crud.Invalid("Yenileme aynı gereksinim için açılır; farklı gereksinim için yeni istisna talebi açın")
    renewals = len(_renewal_chain(db, previous["id"]))       # önceki halka sayısı = bu talep kaçıncı yenileme
    limit = int(policy(db, "exceptions.max_renewals", 2))
    if renewals > limit:
        raise crud.Invalid(f"İstisna en çok {limit} kez yenilenebilir; kalıcı çözüm veya politika değişikliği gerekir")


EXCEPTIONS.before_save = _exception_rules


def _exception_scope(db, record):
    return [record.get("org_unit_id")]


EXCEPTIONS.scope = _exception_scope


def _admin_usernames(db):
    from .platform_access import role_holders
    return role_holders(db, ("ADMIN",))


def _exception_created(db, record_id, principal):
    ex = one(db, "SELECT * FROM tdr_policy_exceptions WHERE id=?", (record_id,))
    requester = principal.username if principal else None
    approvers = [u for u in _admin_usernames(db) if u not in (requester, ex["owner"])]
    _notify(db, "exception.requested", f"İstisna onay bekliyor: {ex['code']} {ex['title']}",
            f"Talep eden: {requester}. Risk düzeyi: {ex['risk_level']}. Süre: {ex['start_date']} – {ex['end_date']}.",
            users=approvers, link=f"#/r/policy_exceptions/{ex['id']}", object_type="policy_exceptions", object_id=ex["id"])


EXCEPTIONS.after_create = _exception_created


def _risk_owner_note(db, ex, subject, body):
    """Bağlı riskin sahibine istisna olayını bildirir (risk sahibi kullanıcı adıysa e-posta gider)."""
    if not ex.get("risk_id"):
        return
    risk = one(db, "SELECT id, code, title, owner FROM tdr_supplier_risks WHERE id=?", (ex["risk_id"],))
    if risk:
        _notify(db, "exception.expiring", f"{subject}: {risk['code']} {risk['title']}", body, users=[risk["owner"]],
                link=f"#/r/supplier_risks/{risk['id']}", object_type="supplier_risks", object_id=risk["id"])


def _subject_text(db, ex):
    col = SUBJECTS.get(ex.get("subject_type") or "")
    if not col or not ex.get(col):
        return "-"
    table, name = {"control_id": ("tdr_controls", "name"), "obligation_id": ("tdr_obligations", "title"),
                   "document_id": ("tdr_documents", "title")}[col]
    row = one(db, f"SELECT code, {name} AS name FROM {table} WHERE id=?", (ex[col],))
    return f"{row['code']} {row['name']}" if row else "-"


def _open_risk(db, ex, principal):
    """Onayda risk kaydı açılır (K-042): sapma risk kaydında görünür, risk sahibi değerlendirir."""
    from .risks import RISKS
    likelihood, impact = RISK_SCORES[ex["risk_level"]]
    subject = _subject_text(db, ex)
    risk_id = crud.insert(db, RISKS, {
        "title": f"İstisna: {ex['title']}"[:300], "category": "compliance", "owner": ex["owner"],
        "likelihood": likelihood, "impact": impact, "org_unit_id": ex["org_unit_id"],
        "cause": ex["justification"][:4000],
        "risk_event": f"{subject} gereksinimi {ex['start_date']} – {ex['end_date']} arasında uygulanmıyor "
                      f"(kapsam: {ex['scope']})"[:4000],
        "consequence": "Gereksinimin karşıladığı risk bu süre boyunca telafi edici kontrollerle sınırlı ölçüde azaltılır.",
        "entity_name": ex["scope"][:300], "response_strategy": "accept",
        "treatment": (ex["compensating_controls"] or "Telafi edici kontrol tanımlanmadı")[:4000],
        "review_date": str(ex["end_date"])[:10], "origin_ref": f"exception:{ex['id']}", "impact_area": "legal",
        "description": f"{ex['code']} politika istisnasının onayıyla açıldı. Puan istisna risk düzeyinden gelir; "
                       "risk sahibi değerlendirir."}, principal)
    audit.log(db, principal, "CREATE", RISKS.name, risk_id, {"origin_ref": f"exception:{ex['id']}"})
    return risk_id


LEVEL_RANK = {"low": 1, "medium": 2, "high": 3, "critical": 4}


def _risk_seen(db, principal, risk_id):
    """İstisna bağımsız kayıttır; bağlı risk gizli müşteri riskiyse ve kişi göremiyorsa riskin bilgisi verilmez."""
    if principal is None:
        return True
    from .risks import can_see
    return can_see(db, principal, risk_id)
LEVEL_LABEL = {"low": "Düşük", "medium": "Orta", "high": "Yüksek", "critical": "Kritik"}


def level_gap(db, ex, principal=None):
    """Bağlı riskin değerlendirilmiş düzeyi beyan edilenden yüksekse {declared, risk, risk_code}; değilse None (KNT-AN-28).
    Kişinin göremediği gizli müşteri riski (RSK-AN-56, K-075) karşılaştırmaya girmez."""
    if not ex.get("risk_id") or not _risk_seen(db, principal, ex["risk_id"]):
        return None
    risk = one(db, "SELECT code, risk_level FROM tdr_supplier_risks WHERE id=?", (ex["risk_id"],))
    if not risk or LEVEL_RANK.get(risk["risk_level"], 0) <= LEVEL_RANK.get(ex["risk_level"], 0):
        return None
    return {"declared": ex["risk_level"], "risk": risk["risk_level"], "risk_code": risk["code"]}


def decide_exception(c):
    authz.require_human(c.principal)
    ex = crud.get(c.db, EXCEPTIONS, c.params["id"])
    if c.principal.role != "ADMIN":
        raise crud.Forbidden("İstisnayı Yönetici onaylar")
    if ex["status"] != "requested":
        raise crud.Conflict("İstisna karar beklemiyor")
    if c.principal.username in (ex["requested_by"], ex["owner"]):
        raise crud.Forbidden("Talep eden veya istisna sahibi onaylayamaz (dört göz)")
    decision, note = c.body.get("decision"), (c.body.get("note") or "").strip()
    if decision not in ("approve", "reject"):
        raise crud.Invalid("decision: approve veya reject")
    if not note:
        raise crud.Invalid("Karar gerekçesi gerekli")
    status = "approved" if decision == "approve" else "rejected"
    if status == "approved" and str(ex["end_date"]) < _today():
        raise crud.Conflict("Bitiş tarihi geçmiş istisna onaylanamaz; tarihleri düzeltin")
    gap = level_gap(c.db, ex, c.principal) if status == "approved" else None
    if gap and c.body.get("accept_level_gap") is not True:
        raise crud.Conflict(f"Bağlı risk {gap['risk_code']} {LEVEL_LABEL[gap['risk']]} düzeyinde; istisnada beyan edilen "
                            f"düzey {LEVEL_LABEL[gap['declared']]}. Farkı kabul ederek onaylayın veya talebi düzeyi "
                            "düzeltilmek üzere reddedin.")
    risk_id = ex["risk_id"]
    if status == "approved" and ex["risk_link"] == "new" and not risk_id:
        if not c.app.enabled("risks"):
            raise crud.Conflict("Risk modülü kapalı; istisnayı mevcut riske bağlayın veya risk kaydı gerekmez seçin")
        risk_id = _open_risk(c.db, ex, c.principal)
    c.db.execute("UPDATE tdr_policy_exceptions SET status=?, approver=?, decided_at=?, decision_note=?, risk_id=?, "
                 "updated_at=? WHERE id=?", (status, c.principal.username, utcnow(), note, risk_id, utcnow(), ex["id"]))
    audit.log(c.db, c.principal, "DECIDE", "policy_exceptions", ex["id"], {"decision": decision, "note": note,
                                                                          "risk_id": risk_id, "level_gap": gap})
    _notify(c.db, "exception.requested", f"İstisna {'onaylandı' if status == 'approved' else 'reddedildi'}: {ex['title']}",
            note, users=[ex["owner"], ex["requested_by"]], link=f"#/r/policy_exceptions/{ex['id']}",
            object_type="policy_exceptions", object_id=ex["id"])
    if status == "approved" and ex["risk_link"] == "existing":
        _risk_owner_note(c.db, {**ex, "risk_id": risk_id}, "Riskiniz için istisna onaylandı",
                         f"{ex['code']} {ex['title']} {ex['end_date']} tarihine kadar geçerli. Bu süre boyunca risk "
                         "telafi edici kontrollerle kabul edilmiştir; değerlendirmenizi gözden geçirin.")
    return exception_context_data(c.db, ex["id"], c.principal)


def _end_exception(c, status, note_prefix, allow_owner):
    authz.require_human(c.principal)
    ex = crud.get(c.db, EXCEPTIONS, c.params["id"])
    if c.principal.role != "ADMIN" and not (allow_owner and c.principal.username == ex["owner"]):
        raise crud.Forbidden("İstisnayı Yönetici" + (" veya istisna sahibi kapatır" if allow_owner else " geri alır"))
    if _effective_status(ex) != "approved":
        raise crud.Conflict("Yalnızca geçerli istisna " + ("kapatılır" if status == "closed" else "geri alınır"))
    note = (c.body.get("note") or "").strip()
    if not note:
        raise crud.Invalid(("Kapatma" if status == "closed" else "Geri alma") + " gerekçesi gerekli")
    c.db.execute("UPDATE tdr_policy_exceptions SET status=?, decision_note=?, closed_at=?, updated_at=? WHERE id=?",
                 (status, ((ex["decision_note"] or "") + f"\n{note_prefix}: {note}").strip(), utcnow(), utcnow(), ex["id"]))
    audit.log(c.db, c.principal, "CLOSE" if status == "closed" else "REVOKE", "policy_exceptions", ex["id"], {"note": note})
    _risk_owner_note(c.db, ex, "İstisna sona erdi", f"{ex['code']} {ex['title']}: {note_prefix.lower()} ({note}). "
                     "Riski yeniden değerlendirin; gereksinim artık uygulanıyor olmalı.")
    return exception_context_data(c.db, ex["id"], c.principal)


def revoke_exception(c):
    return _end_exception(c, "revoked", "Geri alındı", allow_owner=False)


def close_exception(c):
    """Uyum sağlandı: sapma giderildi, istisna süresinden önce kapanır (sahip veya Yönetici)."""
    return _end_exception(c, "closed", "Kapatıldı (uyum sağlandı)", allow_owner=True)


def expire_exceptions(db):
    expired = rows(db, "SELECT * FROM tdr_policy_exceptions WHERE status='approved' AND end_date < ?", (_today(),))
    for r in expired:
        db.execute("UPDATE tdr_policy_exceptions SET status='expired', closed_at=?, updated_at=? WHERE id=?",
                   (utcnow(), utcnow(), r["id"]))
        _risk_owner_note(db, r, "İstisna süresi doldu", f"{r['code']} {r['title']} {r['end_date']} itibarıyla sona erdi. "
                         "Gereksinim uygulanıyor değilse yenileme talebi açılmalı veya risk yeniden değerlendirilmeli.")
        _expiry_followup(db, r)
    return len(expired)


def open_renewal(db, exception_id):
    return one(db, "SELECT id, code, status FROM tdr_policy_exceptions WHERE renewal_of=? AND status IN "
                   "('requested','approved') ORDER BY id DESC LIMIT 1", (exception_id,))


def _expiry_followup(db, ex):
    """KNT-AN-29 (K-067): süresi dolan ve yenilenmeyen istisna için sahipten kapanış teyidi istenir; konu görev üreten
    manuel kontrolse olaya bağlı kontrol görevi açılır (gereksinimin yeniden uygulandığı icrayla kanıtlanır)."""
    if ex.get("closure_confirmed_at") or open_renewal(db, ex["id"]):
        return None
    if ex.get("followup_task_id"):                      # takip görevi zaten açıldı (iş yinelenirse ikinci görev açılmaz)
        return ex["followup_task_id"]
    task_id = None
    if policy(db, "exceptions.expiry_followup", True) and ex.get("control_id"):
        from .control_tasks import _open_task, event_allowed
        control = one(db, "SELECT * FROM tdr_controls WHERE id=?", (ex["control_id"],))
        if control and event_allowed(db, control) and (control["performer"] or control["owner"]):
            days = int(policy(db, "control_task.event_due_days", 5))
            note = (f"{ex['code']} politika istisnası {str(ex['end_date'])[:10]} tarihinde sona erdi; kontrolün yeniden "
                    "uygulandığını icrayla kanıtlayın.")
            task = _open_task(db, control, {"title": f"{control['name']} — istisna sona erdi ({ex['code']})"[:300],
                                            "trigger": "event", "trigger_note": note, "period_start": _today(),
                                            "due_date": (date.today() + timedelta(days=days)).isoformat()},
                              None, notify_text=f"Olay: {note}\n")
            task_id = task["id"]
            db.execute("UPDATE tdr_policy_exceptions SET followup_task_id=? WHERE id=?", (task_id, ex["id"]))
            audit.log(db, SYSTEM, "CREATE", "control_tasks", task_id, {"trigger": "event", "exception": ex["code"]})
    _notify(db, "exception.expiring", f"İstisna sona erdi, kapanış teyidi bekleniyor: {ex['code']} {ex['title']}",
            "Gereksinim yeniden uygulanıyorsa istisna kaydında 'Kapanışı teyit et' ile ne yapıldığını yazın; sürmesi "
            "gerekiyorsa yenileme talebi açın." + (" Kontrolün icrası için olaya bağlı görev açıldı." if task_id else ""),
            users=[ex["owner"]], link=f"#/r/policy_exceptions/{ex['id']}", object_type="policy_exceptions",
            object_id=ex["id"], dedupe=f"ist-teyit:{ex['id']}")
    return task_id


def needs_confirmation(db, ex):
    return (_effective_status(ex) == "expired" and not ex.get("closure_confirmed_at")
            and not open_renewal(db, ex["id"]))


def confirm_closure(c):
    """KNT-AN-29 (K-067): {note}: istisna sahibi veya Yönetici, süresi dolan istisnanın konusunun yeniden uygulandığını
    teyit eder. Teyit edilmeyen ve yenilenmeyen istisna İşlerim'de ve sağlık kontrolünde kalır."""
    authz.require_human(c.principal)
    ex = crud.get(c.db, EXCEPTIONS, c.params["id"])
    if c.principal.role != "ADMIN" and c.principal.username != ex["owner"]:
        raise crud.Forbidden("Kapanışı istisna sahibi veya Yönetici teyit eder")
    if _effective_status(ex) != "expired":
        raise crud.Conflict("Yalnızca süresi dolmuş istisnanın kapanışı teyit edilir")
    if ex["closure_confirmed_at"]:
        raise crud.Conflict("Kapanış zaten teyit edildi")
    if open_renewal(c.db, ex["id"]):
        raise crud.Conflict("Açık yenileme talebi var; kapanış teyidi gerekmez")
    note = str(c.body.get("note") or "").strip()
    if len(note) < 10:
        raise crud.Invalid("Gereksinimin nasıl yeniden uygulandığını yazın (en az 10 karakter)")
    now = utcnow()
    c.db.execute("UPDATE tdr_policy_exceptions SET closure_confirmed_by=?, closure_confirmed_at=?, closure_note=?, "
                 "updated_at=? WHERE id=?", (c.principal.username, now, note[:2000], now, ex["id"]))
    audit.log(c.db, c.principal, "CONFIRM_CLOSURE", "policy_exceptions", ex["id"], {"note": note})
    return exception_context_data(c.db, ex["id"])


@reminder
def exception_reminders(db, app):
    if not app.enabled("grc"):
        return 0
    from .. import audit as audit_log
    from ..notify import _Principal
    n_expired = expire_exceptions(db)
    if n_expired:
        audit_log.log(db, _Principal(), "EXPIRE", "policy_exceptions", None, {"expired": n_expired})
    days = int(policy(db, "exceptions.warning_days", 14))
    n = 0
    for r in rows(db, "SELECT id, code, title, owner, approver, end_date FROM tdr_policy_exceptions WHERE status='approved' "
                      "AND end_date <= ?", ((date.today() + timedelta(days=days)).isoformat(),)):
        n += _notify(db, "exception.expiring", f"İstisna sona eriyor: {r['code']} {r['title']}",
                     f"Bitiş: {r['end_date']}. Uyum sağlandıysa istisnayı kapatın; sürmesi gerekiyorsa yenileme talebi açın.",
                     users=[r["owner"], r["approver"]], link=f"#/r/policy_exceptions/{r['id']}",
                     object_type="policy_exceptions", object_id=r["id"], dedupe=f"ist:{r['id']}:{r['end_date']}")
    return n


def active_exceptions(db, control_ids=None, document_ids=None):
    sql = "SELECT * FROM tdr_policy_exceptions WHERE status='approved' AND end_date >= ?"
    args = [_today()]
    if control_ids is not None:
        ids = list(control_ids) or [0]
        sql += f" AND control_id IN ({','.join('?' * len(ids))})"
        args += ids
    return rows(db, sql, args)


def _last_result(db, control_id):
    return one(db, """SELECT k.id, k.code, k.name, (SELECT x.status FROM tdr_executions x WHERE x.control_id=k.id
        ORDER BY x.executed_at DESC, x.id DESC LIMIT 1) AS last_status, (SELECT x.executed_at FROM tdr_executions x
        WHERE x.control_id=k.id ORDER BY x.executed_at DESC, x.id DESC LIMIT 1) AS last_executed_at
        FROM tdr_controls k WHERE k.id=?""", (control_id,))


def exception_context_data(db, exception_id, principal=None):
    """İstisna ve bağlamı: konu ve dayanağı, risk kaydı (iştah karşılaştırması), telafi edici kontrolün son sonucu,
    yenileme zinciri ve yaşam döngüsü."""
    ex = crud.get(db, EXCEPTIONS, exception_id)
    ex["effective_status"] = _effective_status(ex)
    ex["days_left"] = (date.fromisoformat(str(ex["end_date"])[:10]) - date.today()).days
    ex["duration_days"] = (date.fromisoformat(str(ex["end_date"])[:10]) - date.fromisoformat(str(ex["start_date"])[:10])).days
    subject = {"type": ex["subject_type"], "related": []}
    if ex["subject_type"] == "control" and ex["control_id"]:
        subject["record"] = _last_result(db, ex["control_id"])
        subject["related"] = [{"kind": "document", **r} for r in rows(db, """SELECT d.id, d.code, d.title AS name FROM
            tdr_documents d JOIN tdr_control_documents m ON m.document_id=d.id WHERE m.control_id=? ORDER BY d.code""",
                                                                         (ex["control_id"],))]
        subject["related"] += [{"kind": "obligation", **r} for r in rows(db, """SELECT o.id, o.code, o.title AS name FROM
            tdr_obligations o JOIN tdr_obligation_controls m ON m.obligation_id=o.id WHERE m.control_id=? ORDER BY o.code""",
                                                                            (ex["control_id"],))]
    elif ex["subject_type"] == "obligation" and ex["obligation_id"]:
        subject["record"] = one(db, "SELECT id, code, title AS name, source, article FROM tdr_obligations WHERE id=?",
                                (ex["obligation_id"],))
        subject["related"] = [{"kind": "control", **r} for r in rows(db, """SELECT k.id, k.code, k.name FROM tdr_controls k
            JOIN tdr_obligation_controls m ON m.control_id=k.id WHERE m.obligation_id=? ORDER BY k.code""", (ex["obligation_id"],))]
    elif ex["subject_type"] == "document" and ex["document_id"]:
        subject["record"] = one(db, "SELECT id, code, title AS name, status FROM tdr_documents WHERE id=?", (ex["document_id"],))
        subject["related"] = [{"kind": "control", **r} for r in rows(db, """SELECT k.id, k.code, k.name FROM tdr_controls k
            JOIN tdr_control_documents m ON m.control_id=k.id WHERE m.document_id=? ORDER BY k.code""", (ex["document_id"],))]
    ex["subject"] = subject
    ex["risk"] = None
    if ex["risk_id"] and _risk_seen(db, principal, ex["risk_id"]):
        ex["risk"] = one(db, """SELECT id, code, title, owner, status, risk_level, inherent_score, residual_score, appetite,
            origin_ref FROM tdr_supplier_risks WHERE id=?""", (ex["risk_id"],))
        if ex["risk"]:
            score = ex["risk"]["residual_score"] if ex["risk"]["residual_score"] is not None else ex["risk"]["inherent_score"]
            ex["risk"]["score"] = score
            ex["risk"]["over_appetite"] = bool(score is not None and score > ex["risk"]["appetite"])
            ex["risk"]["created_by_exception"] = ex["risk"]["origin_ref"] == f"exception:{ex['id']}"
    ex["level_gap"] = level_gap(db, ex, principal)
    ex["compensating_control"] = _last_result(db, ex["compensating_control_id"]) if ex["compensating_control_id"] else None
    chain = _renewal_chain(db, ex["id"])
    ex["renewals"] = [r for r in chain[1:]]
    ex["renewed_by"] = rows(db, "SELECT id, code, status, start_date, end_date FROM tdr_policy_exceptions WHERE renewal_of=? "
                                "ORDER BY id", (ex["id"],))
    ex["renewal_count"] = len(chain) - 1
    ex["max_renewals"] = int(policy(db, "exceptions.max_renewals", 2))
    ex["max_days"] = int(policy(db, "exceptions.max_days", 365))
    ex["warning_days"] = int(policy(db, "exceptions.warning_days", 14))
    ex["needs_confirmation"] = needs_confirmation(db, ex)
    ex["followup_task"] = one(db, "SELECT id, code, status, result FROM tdr_control_tasks WHERE id=?",
                              (ex["followup_task_id"],)) if ex["followup_task_id"] else None
    return ex


def exception_context(c):
    authz.check(c.principal, EXCEPTIONS, "read")
    return exception_context_data(c.db, c.params["id"], c.principal)


def exception_settings(c):
    authz.check(c.principal, EXCEPTIONS, "read")
    return {"max_days": int(policy(c.db, "exceptions.max_days", 365)),
            "warning_days": int(policy(c.db, "exceptions.warning_days", 14)),
            "max_renewals": int(policy(c.db, "exceptions.max_renewals", 2)),
            "risks_enabled": c.app.enabled("risks")}


def exceptions_summary(c):
    """İzleme özeti: onay bekleyen, geçerli, yakında biten, yüksek/kritik, telafi edici kontrolü başarısız, iştah üstü."""
    authz.check(c.principal, EXCEPTIONS, "read")
    today = _today()
    warn = (date.today() + timedelta(days=int(policy(c.db, "exceptions.warning_days", 14)))).isoformat()
    active = rows(c.db, "SELECT * FROM tdr_policy_exceptions WHERE status='approved' AND end_date >= ? ORDER BY end_date",
                  (today,))
    failing, over = [], []
    for e in active:
        if e["compensating_control_id"]:
            last = _last_result(c.db, e["compensating_control_id"])
            if last and last["last_status"] == "fail":
                failing.append(e)
        if e["risk_id"] and _risk_seen(c.db, c.principal, e["risk_id"]):
            r = one(c.db, "SELECT COALESCE(residual_score, inherent_score) AS s, appetite FROM tdr_supplier_risks WHERE id=?",
                    (e["risk_id"],))
            if r and r["s"] is not None and r["s"] > r["appetite"]:
                over.append(e)
    pending = rows(c.db, "SELECT * FROM tdr_policy_exceptions WHERE status='requested' AND risk_id IS NOT NULL ORDER BY id")
    gaps = [e for e in active + pending if level_gap(c.db, e, c.principal)]      # bağlı risk beyandan yüksek (KNT-AN-28)
    pick = lambda items: [{k: e[k] for k in ("id", "code", "title", "status", "end_date", "risk_level", "owner")} for e in items]
    return {"requested": one(c.db, "SELECT COUNT(*) AS n FROM tdr_policy_exceptions WHERE status='requested'")["n"],
            "level_gap": pick(gaps),
            "active": len(active),
            "expiring": pick([e for e in active if str(e["end_date"]) <= warn]),
            "high": sum(1 for e in active if e["risk_level"] in ("high", "critical")),
            "no_risk": sum(1 for e in active if not e["risk_id"]),
            "failing_compensating": pick(failing), "over_appetite": pick(over),
            "renewed": sum(1 for e in active if e["renewal_of"]),
            "by_subject": {k: sum(1 for e in active if e["subject_type"] == k) for k in SUBJECTS}}


# ------------------------------------------------------------------ okundu beyanı

def _campaign_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    _date(merged.get("due_date"), "Son tarih")
    if current is None:
        data["created_by"] = principal.username if principal else "system"
        data["status"] = "draft"
        doc = crud.get(db, RESOURCES["documents"], merged["document_id"])
        if doc["status"] not in ("published", "active"):
            raise crud.Invalid("Yalnızca yayımlanmış doküman için okundu beyanı istenir")
    elif current["status"] != "draft" and set(data) - {"due_date", "updated_at"}:
        raise crud.Conflict("Başlamış kampanyada yalnızca son tarih değiştirilebilir")


CAMPAIGNS.before_save = _campaign_rules


def _audience(db, campaign):
    if campaign["audience"] == "units":
        return rows(db, """SELECT DISTINCT u.username, u.display_name FROM users u JOIN tdr_user_units m ON m.user_id=u.id
            JOIN tdr_attestation_units t ON t.org_unit_id=m.org_unit_id WHERE t.campaign_id=? AND u.is_active=1""",
                    (campaign["id"],))
    return rows(db, "SELECT username, display_name FROM users WHERE is_active=1")


def campaign_units(c):
    campaign = crud.get(c.db, CAMPAIGNS, c.params["id"])
    authz.check(c.principal, CAMPAIGNS, "write")
    if campaign["status"] != "draft":
        raise crud.Conflict("Başlamış kampanyanın hedefi değişmez")
    ids = _ids(c.body.get("org_unit_ids", []), "Birimler")
    c.db.execute("DELETE FROM tdr_attestation_units WHERE campaign_id=?", (campaign["id"],))
    for uid in ids:
        c.db.execute("INSERT INTO tdr_attestation_units (campaign_id, org_unit_id) VALUES (?,?)", (campaign["id"], uid))
    audit.log(c.db, c.principal, "LINK", "attestation_campaigns", campaign["id"], {"org_unit_ids": ids})
    return campaign_context_data(c.db, campaign["id"])


def launch(c):
    authz.require_human(c.principal)
    campaign = crud.get(c.db, CAMPAIGNS, c.params["id"])
    authz.check(c.principal, CAMPAIGNS, "write")
    if campaign["status"] != "draft":
        raise crud.Conflict("Kampanya zaten başlamış")
    doc = crud.get(c.db, RESOURCES["documents"], campaign["document_id"])
    people = _audience(c.db, campaign)
    if not people:
        raise crud.Invalid("Hedef kitlede etkin kullanıcı yok")
    now = utcnow()
    revision = doc.get("current_revision")
    for p in people:
        c.db.execute("INSERT INTO tdr_attestations (campaign_id, username, display_name, status, revision, created_at) "
                     "VALUES (?,?,?,?,?,?) ON CONFLICT DO NOTHING",
                     (campaign["id"], p["username"], p["display_name"], "pending", revision, now))
    c.db.execute("UPDATE tdr_attestation_campaigns SET status='open', revision=?, launched_at=?, updated_at=? WHERE id=?",
                 (revision, now, now, campaign["id"]))
    audit.log(c.db, c.principal, "LAUNCH", "attestation_campaigns", campaign["id"], {"people": len(people)})
    _notify(c.db, "attestation.assigned", f"Okundu beyanı: {doc['title']}",
            f"{campaign['title']}\n{campaign['statement']}\nSon tarih: {campaign['due_date']}",
            users=[p["username"] for p in people], link="#/my-work", object_type="attestation_campaigns",
            object_id=campaign["id"])
    return campaign_context_data(c.db, campaign["id"])


def acknowledge(c):
    """Kişi yalnızca kendi beyanını verir; verilen beyan değişmez."""
    authz.require_human(c.principal)
    a = crud.get(c.db, ATTESTATIONS, c.params["id"])
    if a["username"] != c.principal.username:
        raise crud.Forbidden("Beyanı yalnızca kişinin kendisi verir")
    campaign = crud.get(c.db, CAMPAIGNS, a["campaign_id"])
    if campaign["status"] != "open":
        raise crud.Conflict("Kampanya açık değil")
    if a["status"] == "acknowledged":
        raise crud.Conflict("Beyan zaten verildi")
    if c.body.get("confirm") is not True:
        raise crud.Invalid("Beyan onayı gerekli")
    c.db.execute("UPDATE tdr_attestations SET status='acknowledged', acknowledged_at=? WHERE id=?", (utcnow(), a["id"]))
    audit.log(c.db, c.principal, "ACKNOWLEDGE", "attestations", a["id"],
              {"campaign": campaign["code"], "revision": a["revision"]})
    return crud.get(c.db, ATTESTATIONS, a["id"])


def close_campaign(c):
    """Kampanyayı kapatır; sonuç dosyası kanıt olarak kaydedilir ve politikaya eşli kontrollere bağlanır."""
    authz.require_human(c.principal)
    campaign = crud.get(c.db, CAMPAIGNS, c.params["id"])
    authz.check(c.principal, CAMPAIGNS, "write")
    if campaign["status"] != "open":
        raise crud.Conflict("Yalnızca açık kampanya kapatılır")
    _close_campaign(c.db, campaign, c.principal)
    return campaign_context_data(c.db, campaign["id"])


def _close_campaign(db, campaign, principal, auto_days=None):
    """Kapanış: sonuç dosyası kanıt olur, politikaya eşli kontrollere bağlanır. auto_days: son tarihten bu kadar gün
    sonra günlük işin kendiliğinden kapatması (KNT-AN-31)."""
    doc = crud.get(db, RESOURCES["documents"], campaign["document_id"])
    people = rows(db, "SELECT username, display_name, status, acknowledged_at, revision FROM tdr_attestations "
                      "WHERE campaign_id=? ORDER BY username", (campaign["id"],))
    buffer = io.StringIO()
    writer = SafeCsv(buffer)
    writer.writerow(["Kullanıcı", "Ad", "Durum", "Beyan zamanı", "Doküman revizyonu"])
    for p in people:
        writer.writerow([p["username"], p["display_name"] or "", "Okudu, kabul etti" if p["status"] == "acknowledged" else
                         "Beyan vermedi", p["acknowledged_at"] or "", p["revision"] or ""])
    done = sum(1 for p in people if p["status"] == "acknowledged")
    evidence_id = crud.insert(db, RESOURCES["evidence"], {
        "title": f"Okundu beyanı sonuçları — {doc['title']} ({campaign['code']})",
        "description": f"{len(people)} kişiden {done} beyan ({round(100 * done / len(people)) if people else 0}%)."
                       + (f" Son tarihten {auto_days} gün sonra kendiliğinden kapandı." if auto_days else ""),
        "source": "system", "period_start": str(campaign["launched_at"])[:10], "period_end": _today()}, principal)
    store_file(db, evidence_id, f"okundu-beyani-{campaign['code']}.csv", ("﻿" + buffer.getvalue()).encode("utf-8"),
               principal.username)
    for r in rows(db, "SELECT control_id FROM tdr_control_documents WHERE document_id=?", (doc["id"],)):
        db.execute("INSERT INTO tdr_evidence_controls (evidence_id, control_id) VALUES (?,?) ON CONFLICT DO NOTHING",
                   (evidence_id, r["control_id"]))
    db.execute("UPDATE tdr_attestation_campaigns SET status='closed', closed_at=?, evidence_id=?, updated_at=? WHERE id=?",
               (utcnow(), evidence_id, utcnow(), campaign["id"]))
    audit.log(db, principal, "CLOSE", "attestation_campaigns", campaign["id"], {"acknowledged": done,
                                                                                "people": len(people), "auto": bool(auto_days)})
    return evidence_id


def _new_people(db, campaign):
    have = {r["username"] for r in rows(db, "SELECT username FROM tdr_attestations WHERE campaign_id=?", (campaign["id"],))}
    return [p for p in _audience(db, campaign) if p["username"] not in have]


def add_members(c):
    """KNT-AN-32 (K-067): açık kampanyaya, başlatıldıktan sonra işe başlayan veya hedef birime katılan kişileri ekler."""
    authz.require_human(c.principal)
    campaign = crud.get(c.db, CAMPAIGNS, c.params["id"])
    authz.check(c.principal, CAMPAIGNS, "write")
    if campaign["status"] != "open":
        raise crud.Conflict("Yalnızca açık kampanyaya kişi eklenir")
    people = _new_people(c.db, campaign)
    if not people:
        raise crud.Conflict("Kampanyaya eklenecek yeni kişi yok; hedef kitledeki herkes listede")
    now = utcnow()
    for p in people:
        c.db.execute("INSERT INTO tdr_attestations (campaign_id, username, display_name, status, revision, created_at) "
                     "VALUES (?,?,?,?,?,?) ON CONFLICT DO NOTHING",
                     (campaign["id"], p["username"], p["display_name"], "pending", campaign["revision"], now))
    audit.log(c.db, c.principal, "ADD_MEMBERS", "attestation_campaigns", campaign["id"],
              {"added": [p["username"] for p in people]})
    doc = crud.get(c.db, RESOURCES["documents"], campaign["document_id"])
    _notify(c.db, "attestation.assigned", f"Okundu beyanı: {doc['title']}",
            f"{campaign['title']}\n{campaign['statement']}\nSon tarih: {campaign['due_date']}",
            users=[p["username"] for p in people], link="#/my-work", object_type="attestation_campaigns",
            object_id=campaign["id"])
    return campaign_context_data(c.db, campaign["id"])


def _managers(db, usernames):
    """Kişilerin birim yöneticileri: yönetici kullanıcı adı → geciken kişiler."""
    if not usernames:
        return {}
    out = {}
    for r in rows(db, f"""SELECT DISTINCT o.manager, u.username, u.display_name FROM users u JOIN tdr_user_units m
            ON m.user_id=u.id JOIN tdr_org_units o ON o.id=m.org_unit_id WHERE o.manager IS NOT NULL AND o.manager<>''
            AND u.username IN ({','.join('?' * len(usernames))})""", list(usernames)):
        out.setdefault(r["manager"], []).append(r["display_name"] or r["username"])
    return out


@reminder
def attestation_reminders(db, app):
    """KNT-AN-31 (K-067): son tarihten önce beyan vermeyenlere hatırlatma; son tarih geçince kişiye, birim yöneticisine
    ve kampanyayı açana üst bildirim (bir kez); son tarih + `attestation.auto_close_days` gün sonra kendiliğinden kapanış."""
    if not app.enabled("grc"):
        return 0
    today = date.today()
    days, auto = int(policy(db, "attestation.reminder_days", 3)), int(policy(db, "attestation.auto_close_days", 30))
    n = 0
    for k in rows(db, "SELECT * FROM tdr_attestation_campaigns WHERE status='open' ORDER BY id"):
        due = date.fromisoformat(str(k["due_date"])[:10])
        pending = rows(db, "SELECT username, display_name FROM tdr_attestations WHERE campaign_id=? AND status='pending' "
                           "ORDER BY username", (k["id"],))
        link = f"#/r/attestation_campaigns/{k['id']}"
        if auto and today > due + timedelta(days=auto):
            _close_campaign(db, k, SYSTEM, auto_days=auto)
            n += _notify(db, "attestation.overdue", f"Okundu beyanı kampanyası kendiliğinden kapandı: {k['title']}",
                         f"Son tarihten {auto} gün sonra kapandı; {len(pending)} kişi beyan vermedi. Sonuç dosyası "
                         "kanıt olarak kaydedildi.", users=[k["created_by"]], link=link,
                         object_type="attestation_campaigns", object_id=k["id"], dedupe=f"okb-kapanis:{k['id']}")
            continue
        if not pending:
            continue
        users = [p["username"] for p in pending]
        if today <= due:
            if days and (due - today).days <= days:
                n += _notify(db, "attestation.assigned", f"Okundu beyanı son tarihi yaklaşıyor: {k['title']}",
                             f"{k['statement']}\nSon tarih: {k['due_date']}.", users=users, link="#/my-work",
                             object_type="attestation_campaigns", object_id=k["id"],
                             dedupe=f"okb-hatirlatma:{k['id']}:{k['due_date']}")
            continue
        n += _notify(db, "attestation.overdue", f"Okundu beyanınız gecikti: {k['title']}",
                     f"Son tarih {k['due_date']} idi. Politikayı okuyup beyanınızı İşlerim ekranından verin.",
                     users=users, link="#/my-work", object_type="attestation_campaigns", object_id=k["id"],
                     dedupe=f"okb-gecikme:{k['id']}:{k['due_date']}")
        for manager, names in _managers(db, users).items():
            n += _notify(db, "attestation.overdue", f"Ekibinizde okundu beyanı geciken kişiler: {k['title']}",
                         f"Son tarih {k['due_date']} idi. Beyan vermeyenler: {', '.join(sorted(names)[:50])}.",
                         users=[manager], link=link, object_type="attestation_campaigns", object_id=k["id"],
                         dedupe=f"okb-ust:{k['id']}:{k['due_date']}")
        n += _notify(db, "attestation.overdue", f"Okundu beyanı gecikti: {k['title']}",
                     f"{len(pending)} kişi son tarihe ({k['due_date']}) kadar beyan vermedi."
                     + (f" Kampanya son tarihten {auto} gün sonra kendiliğinden kapanır." if auto else ""),
                     users=[k["created_by"]], link=link, object_type="attestation_campaigns", object_id=k["id"],
                     dedupe=f"okb-ust:{k['id']}:{k['due_date']}")
    return n


def outdated_attestations(db):
    """KNT-AN-32 (K-067): son okundu beyanı kampanyası eski revizyon için yapılmış yayımlanmış politikalar."""
    out = []
    for r in rows(db, """SELECT d.id, d.code, d.title, d.current_revision, MAX(k.revision) AS revision
            FROM tdr_documents d JOIN tdr_attestation_campaigns k ON k.document_id=d.id
            WHERE d.status IN ('published','active') AND k.status IN ('open','closed') AND k.revision IS NOT NULL
            GROUP BY d.id, d.code, d.title, d.current_revision ORDER BY d.code"""):
        if r["current_revision"] and r["revision"] < r["current_revision"]:
            out.append({"id": r["id"], "code": r["code"], "title": r["title"],
                        "detail": f"Son beyan revizyon {r['revision']} için; geçerli revizyon {r['current_revision']}"})
    return out


def campaign_context_data(db, campaign_id):
    item = crud.get(db, CAMPAIGNS, campaign_id)
    item["document"] = one(db, "SELECT id, code, title, status FROM tdr_documents WHERE id=?", (item["document_id"],))
    item["units"] = rows(db, "SELECT o.id, o.name FROM tdr_org_units o JOIN tdr_attestation_units t ON t.org_unit_id=o.id "
                             "WHERE t.campaign_id=? ORDER BY o.name", (campaign_id,))
    item["people"] = rows(db, "SELECT id, username, display_name, status, acknowledged_at FROM tdr_attestations "
                              "WHERE campaign_id=? ORDER BY status DESC, display_name", (campaign_id,))
    total = len(item["people"])
    done = sum(1 for p in item["people"] if p["status"] == "acknowledged")
    item["progress"] = {"total": total, "acknowledged": done, "pct": round(100 * done / total, 1) if total else None}
    item["new_eligible"] = len(_new_people(db, item)) if item["status"] == "open" else 0          # KNT-AN-32
    current = one(db, "SELECT current_revision FROM tdr_documents WHERE id=?", (item["document_id"],))
    current = current["current_revision"] if current else None
    item["revision_changed"] = ({"campaign": item["revision"], "current": current}
                                if item["status"] != "draft" and item["revision"] and current
                                and current != item["revision"] else None)
    item["auto_close_days"] = int(policy(db, "attestation.auto_close_days", 30))
    return item


def campaign_context(c):
    authz.check(c.principal, CAMPAIGNS, "read")
    return campaign_context_data(c.db, c.params["id"])


def my_attestations(c):
    authz.require_human(c.principal)
    return rows(c.db, """SELECT a.id, a.status, a.acknowledged_at, k.code, k.title, k.statement, k.due_date,
        d.id AS document_id, d.code AS document_code, d.title AS document_title FROM tdr_attestations a
        JOIN tdr_attestation_campaigns k ON k.id=a.campaign_id JOIN tdr_documents d ON d.id=k.document_id
        WHERE a.username=? AND k.status='open' ORDER BY a.status DESC, k.due_date""", (c.principal.username,))


# ------------------------------------------------------------------ uygulanabilirlik bildirimi (SoA)

def soa_data(db, standard_id, principal=None):
    from .grc_library import findings_for_clause
    std = crud.get(db, RESOURCES["standards"], standard_id)
    clauses = rows(db, """SELECT cl.id, cl.code, cl.title, cl.clause_type, cl.applicable, cl.justification,
        cl.inclusion_justification, cl.parent_id,
        (SELECT COUNT(*) FROM tdr_clauses ch WHERE ch.parent_id=cl.id) AS children FROM tdr_clauses cl
        WHERE cl.standard_id=? ORDER BY COALESCE(cl.position, 0), cl.code""", (standard_id,))
    stale_partial = bool(policy(db, "soa.stale_tests_partial", True))
    visible_controls = None
    if _external(principal):                   # DNT-AN-41: dış denetçi yalnızca atandığı denetimlerin kontrollerini görür
        sql, args = _external_controls(principal)
        visible_controls = {r["id"] for r in rows(db, f"SELECT id FROM tdr_controls WHERE {sql}", args)}
    controls = {}
    for r in rows(db, """SELECT m.clause_id, k.id, k.code, k.name, k.active, k.frequency, k.test_frequency,
            (SELECT x.status FROM tdr_executions x
            WHERE x.control_id=k.id ORDER BY x.executed_at DESC, x.id DESC LIMIT 1) AS last_status,
            (SELECT x.executed_at FROM tdr_executions x WHERE x.control_id=k.id ORDER BY x.executed_at DESC, x.id DESC
             LIMIT 1) AS last_at FROM tdr_control_clauses m JOIN tdr_controls k ON k.id=m.control_id
            JOIN tdr_clauses cl ON cl.id=m.clause_id WHERE cl.standard_id=?""", (standard_id,)):
        controls.setdefault(r["clause_id"], []).append(r)
    documents = {}
    for r in rows(db, """SELECT m.clause_id, d.code, d.title FROM tdr_document_clauses m JOIN tdr_documents d
            ON d.id=m.document_id JOIN tdr_clauses cl ON cl.id=m.clause_id WHERE cl.standard_id=?""", (standard_id,)):
        documents.setdefault(r["clause_id"], []).append(f"{r['code']} {r['title']}")
    exceptions = {}
    for e in active_exceptions(db):
        if e["control_id"]:
            exceptions.setdefault(e["control_id"], []).append(e["code"])
    out, counts = [], {"implemented": 0, "partial": 0, "not_implemented": 0, "not_applicable": 0}
    findings_cache = {}
    for cl in clauses:
        if cl["children"] and cl["clause_type"] in (None, "family", "function", "category", "clause") and not controls.get(cl["id"]):
            continue                                      # başlık maddeleri SoA satırı değildir
        ks = [k for k in controls.get(cl["id"], []) if k["active"]]
        statuses = [k["last_status"] for k in ks]
        for k in ks:                                 # DNT-AN-40 (K-068): test sıklığına göre sonucun yaşı
            k["test_state"] = test_state(k, {"executed_at": k["last_at"]} if k["last_at"] else None)["state"]
        stale = sorted(k["code"] for k in ks if k["test_state"] == "overdue")
        if not cl["applicable"]:
            state = "not_applicable"
        elif not ks:
            state = "not_implemented"
        elif statuses and all(s == "pass" for s in statuses) and not (stale_partial and stale):
            state = "implemented"
        else:
            state = "partial"
        if state in ("implemented", "partial"):
            if cl["id"] not in findings_cache:
                findings_cache[cl["id"]] = findings_for_clause(db, cl["id"])
            if any(f["level"] in ("direct", "certain") for f in findings_cache[cl["id"]]):
                state = "partial"
        counts[state] += 1
        exc = sorted({x for k in ks for x in exceptions.get(k["id"], [])})
        shown = [k for k in ks if visible_controls is None or k["id"] in visible_controls]
        out.append({"id": cl["id"], "code": cl["code"], "title": cl["title"], "applicable": cl["applicable"],
                    "justification": cl["justification"], "inclusion_justification": cl["inclusion_justification"],
                    "state": state, "stale": stale if visible_controls is None else [],
                    "controls": [{"code": k["code"], "name": k["name"], "last_status": k["last_status"],
                                  "last_at": k["last_at"], "test_state": k["test_state"]} for k in shown],
                    "documents": documents.get(cl["id"], []), "exceptions": exc if visible_controls is None else [],
                    "open_findings": len(findings_cache.get(cl["id"], []))})
    return {"standard": std, "rows": out, "counts": counts, "generated_at": utcnow(),
            "note": "Uygulama durumu kontrollerin en son test sonucundan, test sıklığından ve maddeyi etkileyen açık "
                    "bulgulardan türetilir; sertifikasyon kararı değildir."}


def _soa_canonical(data):
    """Onaylanan ve karşılaştırılan içerik: standart, satırlar ve sayımlar (üretim zamanı hariç)."""
    body = {"standard": {k: data["standard"].get(k) for k in ("id", "code", "name", "version")},
            "rows": data["rows"], "counts": data["counts"]}
    return json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def _soa_versions(db, standard_id):
    return rows(db, "SELECT version, sha256, note, approved_by, approved_at FROM tdr_soa_versions WHERE standard_id=? "
                    "ORDER BY version DESC", (standard_id,))


def _soa_external_guard(c):
    """DNT-AN-41 (K-068): dış denetçi SoA'yı yalnızca politika açıksa ve standart atandığı bir denetimin kapsamındaysa
    görür."""
    if not _external(c.principal):
        return
    if not policy(c.db, "audit.external_soa", False):
        raise crud.Forbidden("Dış denetçi için SoA erişimi kapalı (audit.external_soa)")
    ids = sorted(c.principal.audits) or [0]
    if not one(c.db, f"SELECT 1 AS x FROM tdr_audit_standards WHERE standard_id=? AND audit_id IN "
                     f"({','.join('?' * len(ids))})", (c.params["id"], *ids)):
        raise crud.NotFound("Standart bulunamadı")


def soa(c):
    authz.check(c.principal, RESOURCES["clauses"], "read")
    _soa_external_guard(c)
    versions = _soa_versions(c.db, c.params["id"])
    wanted = c.query.get("version")
    if wanted:
        try:
            row = one(c.db, "SELECT * FROM tdr_soa_versions WHERE standard_id=? AND version=?",
                      (c.params["id"], int(wanted)))
        except ValueError:
            raise crud.Invalid("Sürüm numarası geçersiz") from None
        if not row:
            raise crud.NotFound("SoA sürümü bulunamadı")
        data = json.loads(row["content"])
        data.update({"generated_at": row["approved_at"], "note": "Onaylanmış SoA sürümü; içerik SHA-256 ile mühürlüdür.",
                     "seal": {"version": row["version"], "sha256": row["sha256"], "note": row["note"],
                              "approved_by": row["approved_by"], "approved_at": row["approved_at"],
                              "verified": hashlib.sha256(row["content"].encode("utf-8")).hexdigest() == row["sha256"]}})
        if _external(c.principal):              # onaylı sürümde de dış denetçiye kontrol ve istisna süzgeci uygulanır
            live = {r["id"]: r for r in soa_data(c.db, c.params["id"], c.principal)["rows"]}
            for r in data["rows"]:
                codes = {k["code"] for k in live.get(r["id"], {}).get("controls", [])}
                r.update(controls=[k for k in r["controls"] if k["code"] in codes], exceptions=[], stale=[])
    else:
        data = soa_data(c.db, c.params["id"], c.principal)
        latest = one(c.db, "SELECT content, sha256 FROM tdr_soa_versions WHERE standard_id=? ORDER BY version DESC LIMIT 1",
                     (c.params["id"],))
        data["changed_since_approval"] = bool(latest) and not _external(c.principal) and \
            json.loads(latest["content"]) != json.loads(_soa_canonical(data))
    data["versions"] = versions
    data["missing_inclusion"] = sum(1 for r in data["rows"] if r["applicable"] and not r.get("inclusion_justification"))
    if c.query.get("format") != "csv":
        return data
    labels = {"implemented": "Uygulanıyor", "partial": "Kısmen", "not_implemented": "Uygulanmıyor",
              "not_applicable": "Kapsam dışı"}
    buffer = io.StringIO()
    writer = SafeCsv(buffer)
    writer.writerow(["Madde", "Başlık", "Uygulanabilir", "Dahil etme gerekçesi", "Hariç tutma gerekçesi", "Durum",
                     "Kontroller", "Son sonuçlar", "Testi gecikmiş", "Dokümanlar", "İstisnalar", "Açık bulgu"])
    for r in data["rows"]:
        writer.writerow([r["code"], r["title"], "Evet" if r["applicable"] else "Hayır",
                         r.get("inclusion_justification") or "", r["justification"] or "",
                         labels[r["state"]], ", ".join(k["code"] for k in r["controls"]),
                         ", ".join(f"{k['code']}:{k['last_status'] or '-'}" for k in r["controls"]),
                         ", ".join(r.get("stale") or []), " | ".join(r["documents"]), ", ".join(r["exceptions"]),
                         r["open_findings"]])
    seal = data.get("seal")
    if seal:
        writer.writerow([])
        writer.writerow(["Onaylı sürüm", seal["version"], "Onaylayan", seal["approved_by"], "Tarih", seal["approved_at"],
                         "SHA-256", seal["sha256"]])
    name = f"SoA-{data['standard']['code']}-{data['standard']['version'] or ''}" + (f"-s{seal['version']}" if seal else "")
    name = (name + ".csv").replace("/", "-").replace(" ", "_")
    return Raw(("﻿" + buffer.getvalue()).encode("utf-8"), "text/csv; charset=utf-8", name)


def approve_soa(c):
    """DNT-AN-38 (K-068): {note}: SoA'nın o anki hâlini Yönetici onayıyla yeni değişmez sürüm olarak saklar."""
    authz.require_human(c.principal)
    if c.principal.role != "ADMIN" or _external(c.principal):
        raise crud.Forbidden("SoA'yı Yönetici onaylar")
    c.db.lock(f"soa:{c.params['id']}")
    data = soa_data(c.db, c.params["id"], c.principal)
    if not data["rows"]:
        raise crud.Invalid("Bu standartta SoA satırı yok")
    note = str(c.body.get("note") or "").strip()
    if len(note) < 10:
        raise crud.Invalid("Onay notunu yazın (en az 10 karakter): kapsam, risk işleme planına dayanak, değişiklikler")
    content = _soa_canonical(data)
    last = one(c.db, "SELECT MAX(version) AS v FROM tdr_soa_versions WHERE standard_id=?", (c.params["id"],))
    version, digest = (last["v"] or 0) + 1, hashlib.sha256(content.encode("utf-8")).hexdigest()
    c.db.execute("INSERT INTO tdr_soa_versions (standard_id, version, content, sha256, note, approved_by, approved_at) "
                 "VALUES (?,?,?,?,?,?,?)", (c.params["id"], version, content, digest, note[:2000], c.principal.username,
                                            utcnow()))
    audit.log(c.db, c.principal, "APPROVE", "standards", c.params["id"],
              {"soa_version": version, "sha256": digest, "note": note, "counts": data["counts"]})
    return 201, {"version": version, "sha256": digest, "versions": _soa_versions(c.db, c.params["id"])}


def register(app):
    app.route("GET", API + "/obligations/summary", obligations_summary)
    app.route("GET", API + "/obligations/{id}/context", obligation_context)
    app.route("POST", API + "/obligations/{id}/links", obligation_links)
    app.route("POST", API + "/obligations/{id}/change-review", change_review)
    app.route("POST", API + "/obligations/{id}/complete-review", complete_review)
    app.route("POST", API + "/policy_exceptions/{id}/confirm-closure", confirm_closure)
    app.route("POST", API + "/attestation_campaigns/{id}/add-members", add_members)
    app.route("POST", API + "/policy_exceptions/{id}/decide", decide_exception)
    app.route("POST", API + "/policy_exceptions/{id}/revoke", revoke_exception)
    app.route("POST", API + "/policy_exceptions/{id}/close", close_exception)
    app.route("GET", API + "/policy_exceptions/{id}/context", exception_context)
    app.route("GET", API + "/policy_exceptions/settings", exception_settings)
    app.route("GET", API + "/policy_exceptions/summary", exceptions_summary)
    app.route("POST", API + "/attestation_campaigns/{id}/units", campaign_units)
    app.route("POST", API + "/attestation_campaigns/{id}/launch", launch)
    app.route("POST", API + "/attestation_campaigns/{id}/close", close_campaign)
    app.route("GET", API + "/attestation_campaigns/{id}/context", campaign_context)
    app.route("POST", API + "/attestations/{id}/acknowledge", acknowledge)
    app.route("GET", API + "/my/attestations", my_attestations)
    app.route("GET", API + "/standards/{id}/soa", soa)
    app.route("POST", API + "/standards/{id}/soa/approve", approve_soa)


def seed(db):
    for code, (value, description) in DEFAULT_POLICIES.items():
        db.execute("INSERT INTO tdr_policies (code, value_json, description) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                   (code, json.dumps(value), description))
