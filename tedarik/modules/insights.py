"""Bağlam ve içgörü uçları: kayıt bağlamları (kontrol hedefi, madde, süreç), GRC takvimi, İşlerim, GRC sağlık
kontrolü (ilişki bütünlüğü), genel arama, şemadan üretilen ilişki modeli ve ISO 9001 süreç haritası.

Ekran uçları yalnızca okur (günlük sağlık puanını zamanlanmış iş yazar, PLT-AN-43). Her uç yetki denetimi yapar ve
kapalı modülün verisini döndürmez.
"""
import json
from datetime import date, timedelta

from .. import auth as authz, crud
from ..db import fold, one, read_cache, rows
from ..labels import choice
from ..schema import RESOURCES, Resource
from .core import policy

API = "/api/tdr"


def _enabled(c, *modules):
    return all(c.app.enabled(m) for m in modules)


def _vis(c, column="r.id", nullable=False):
    """Gizli müşteri riski koşulu (RSK-AN-56, K-075): (" AND ...", parametreler) veya ("", [])."""
    if not c.app.enabled("risks"):
        return "", []
    from .risks import visible_sql
    return visible_sql(c.db, c.principal, column, nullable)


def _cat(c, code, cache):
    """Risk kategorisinin kurumdaki adı (`risk.categories`, K-075)."""
    from .risks import category_label
    return category_label(c.db, code, cache)


def _readable(c, name):
    res = RESOURCES.get(name)
    if res is None or not c.app.enabled(res.module) or not res.api:
        return False
    if c.principal.role == "MACHINE":
        return "r" in res.machine
    return not res.read_roles or c.principal.role in res.read_roles


# ------------------------------------------------------------------ kayıt bağlamları

def objective_context(c):
    authz.check(c.principal, RESOURCES["objectives"], "read")
    item = crud.get(c.db, RESOURCES["objectives"], c.params["id"])
    item["process"] = one(c.db, "SELECT id, code, name FROM tdr_processes WHERE id=?", (item["process_id"],)) \
        if item["process_id"] else None
    item["controls"] = rows(c.db, """SELECT k.id, k.code, k.name, k.execution_mode, k.frequency, k.active,
        (SELECT x.status FROM tdr_executions x WHERE x.control_id=k.id ORDER BY x.executed_at DESC, x.id DESC LIMIT 1)
        AS last_status FROM tdr_controls k JOIN tdr_control_objectives m ON m.control_id=k.id WHERE m.objective_id=?
        ORDER BY k.code""", (item["id"],))
    vis, vp = _vis(c)
    item["risks"] = rows(c.db, f"""SELECT r.id, r.code, r.title, r.risk_level, r.status FROM tdr_supplier_risks r
        JOIN tdr_objective_risks m ON m.risk_id=r.id WHERE m.objective_id=?{vis} ORDER BY r.code""", (item["id"], *vp))
    tested = [k for k in item["controls"] if k["last_status"]]
    item["effectiveness"] = {"controls": len(item["controls"]), "tested": len(tested),
                             "passed": sum(1 for k in tested if k["last_status"] == "pass")}
    return item


def document_clauses(c):
    """Dokümanın karşıladığı standart maddeleri (küme olarak). Yayımlanmış dokümanda da değişebilir: üst veridir."""
    documents = RESOURCES["documents"]
    document = crud.get(c.db, documents, c.params["id"])
    authz.check(c.principal, documents, "write")
    crud.check_scope(c.db, documents, c.principal, document)
    from .documents import ENDED
    if document["status"] in ENDED:                            # SDV-AN-24: arşiv durum kümesinin tamamı
        raise crud.Conflict("Arşivdeki (geçersiz kılınmış) doküman değiştirilmez")
    ids = c.body.get("clause_ids")
    if not isinstance(ids, list) or any(type(i) is not int for i in ids) or len(ids) > 500:
        raise crud.Invalid("clause_ids tam sayı listesi olmalı")
    if ids and len(rows(c.db, f"SELECT id FROM tdr_clauses WHERE id IN ({','.join('?' * len(set(ids)))})",
                        sorted(set(ids)))) != len(set(ids)):
        raise crud.Invalid("Bulunamayan madde seçildi")
    c.db.execute("DELETE FROM tdr_document_clauses WHERE document_id=?", (document["id"],))
    for clause_id in sorted(set(ids)):
        c.db.execute("INSERT INTO tdr_document_clauses (document_id, clause_id) VALUES (?,?)", (document["id"], clause_id))
    from .. import audit
    audit.log(c.db, c.principal, "LINK", "documents", document["id"], {"clause_ids": sorted(set(ids))})
    from .documents import context_data
    return context_data(c.db, c.app, document["id"], c.principal)


def objective_risks(c):
    objective = crud.get(c.db, RESOURCES["objectives"], c.params["id"])
    authz.check(c.principal, RESOURCES["objectives"], "write")
    ids = c.body.get("risk_ids")
    if not isinstance(ids, list) or any(type(i) is not int for i in ids):
        raise crud.Invalid("risk_ids tam sayı listesi olmalı")
    vis, vp = _vis(c, "id")        # RSK-AN-56 (K-075): görülmeyen risk seçilemez, bağı da silinmez
    if ids and len(rows(c.db, f"SELECT id FROM tdr_supplier_risks WHERE id IN ({','.join('?' * len(set(ids)))}){vis}",
                        (*sorted(set(ids)), *vp))) != len(set(ids)):
        raise crud.Invalid("Bulunamayan risk seçildi")
    kept, kept_params = _vis(c, "risk_id")
    c.db.execute(f"DELETE FROM tdr_objective_risks WHERE objective_id=?{kept}", (objective["id"], *kept_params))
    for risk_id in sorted(set(ids)):
        c.db.execute("INSERT INTO tdr_objective_risks (objective_id, risk_id) VALUES (?,?)", (objective["id"], risk_id))
    from .. import audit
    audit.log(c.db, c.principal, "LINK", "objectives", objective["id"], {"risk_ids": sorted(set(ids))})
    return objective_context(c)


def clause_context(c):
    authz.check(c.principal, RESOURCES["clauses"], "read")
    item = crud.get(c.db, RESOURCES["clauses"], c.params["id"])
    item["standard"] = one(c.db, "SELECT id, code, name, version FROM tdr_standards WHERE id=?", (item["standard_id"],))
    item["children"] = rows(c.db, "SELECT id, code, title, applicable FROM tdr_clauses WHERE parent_id=? "
                                  "ORDER BY COALESCE(position, 0), code", (item["id"],))
    item["controls"] = rows(c.db, """SELECT k.id, k.code, k.name, (SELECT x.status FROM tdr_executions x
        WHERE x.control_id=k.id ORDER BY x.executed_at DESC, x.id DESC LIMIT 1) AS last_status FROM tdr_controls k
        JOIN tdr_control_clauses m ON m.control_id=k.id WHERE m.clause_id=? ORDER BY k.code""", (item["id"],))
    item["documents"] = rows(c.db, """SELECT d.id, d.code, d.title, d.status FROM tdr_documents d
        JOIN tdr_document_clauses m ON m.document_id=d.id WHERE m.clause_id=? ORDER BY d.code""", (item["id"],))
    item["findings"] = rows(c.db, "SELECT id, code, title, severity, status FROM tdr_findings WHERE clause_id=? "
                                  "ORDER BY id DESC", (item["id"],))
    from .grc import evidence_filter
    visible, args = evidence_filter(c.principal, "e")
    item["evidence"] = rows(c.db, f"""SELECT e.id, e.code, e.title, e.status FROM tdr_evidence e
        JOIN tdr_evidence_clauses m ON m.evidence_id=e.id WHERE m.clause_id=? AND {visible} ORDER BY e.id DESC""",
                            (item["id"], *args))
    from .grc_library import clause_relations
    item["relations"] = clause_relations(c.db, item["id"])
    return item


def process_context(c):
    authz.check(c.principal, RESOURCES["processes"], "read")
    item = crud.get(c.db, RESOURCES["processes"], c.params["id"])
    pid = item["id"]
    item["parent"] = one(c.db, "SELECT id, code, name FROM tdr_processes WHERE id=?", (item["parent_id"],)) \
        if item["parent_id"] else None
    item["children"] = rows(c.db, "SELECT id, code, name, process_type FROM tdr_processes WHERE parent_id=? ORDER BY "
                                  "position, name", (pid,))
    item["category"] = one(c.db, """SELECT k.id, k.code, k.name, k.clause, k.standard, p.name AS parent_name,
        p.clause AS parent_clause FROM tdr_process_categories k LEFT JOIN tdr_process_categories p ON p.id=k.parent_id
        WHERE k.id=?""", (item["category_id"],)) if item.get("category_id") else None
    flow_sql = """SELECT f.id, f.code, f.name, f.kind, f.description, f.source_id, f.target_id, f.source_party,
        f.target_party, s.code AS source_code, s.name AS source_name, t.code AS target_code, t.name AS target_name,
        s.owner AS source_owner, t.owner AS target_owner, f.source_party_kind, f.target_party_kind, f.source_firm_id,
        f.target_firm_id, f.document_id FROM tdr_process_flows f
        LEFT JOIN tdr_processes s ON s.id=f.source_id LEFT JOIN tdr_processes t ON t.id=f.target_id
        WHERE f.active=1 AND f.{0}=? ORDER BY f.name"""
    item["flows_in"] = rows(c.db, flow_sql.format("target_id"), (pid,))
    item["flows_out"] = rows(c.db, flow_sql.format("source_id"), (pid,))
    _flow_links(c, item["flows_in"] + item["flows_out"])                     # SDV-AN-07/08 (K-070)
    item["reviews"] = rows(c.db, "SELECT reviewed_by, reviewed_at, note, previous_review_date, next_review_date FROM "
                                 "tdr_process_reviews WHERE process_id=? ORDER BY id DESC LIMIT 10", (pid,))   # SDV-AN-05
    vis, vp = _vis(c, "id")                                                    # RSK-AN-56 (K-075)
    item["risks"] = rows(c.db, f"SELECT id, code, title, risk_level, status FROM tdr_supplier_risks WHERE process_id=?{vis} "
                               "ORDER BY code", (pid, *vp))
    item["engagements"] = rows(c.db, """SELECT e.id, e.code, s.name AS supplier, s.tier FROM tdr_engagements e
        JOIN tdr_suppliers s ON s.id=e.supplier_id WHERE e.process_id=? ORDER BY s.name""", (pid,))
    item["controls"] = item["objectives"] = item["bias"] = item["documents"] = item["audits"] = item["findings"] = []
    if _enabled(c, "grc"):
        item["controls"] = rows(c.db, """SELECT k.id, k.code, k.name, (SELECT x.status FROM tdr_executions x
            WHERE x.control_id=k.id ORDER BY x.executed_at DESC, x.id DESC LIMIT 1) AS last_status FROM tdr_controls k
            JOIN tdr_control_processes m ON m.control_id=k.id WHERE m.process_id=? ORDER BY k.code""", (pid,))
        item["objectives"] = rows(c.db, "SELECT id, code, name FROM tdr_objectives WHERE process_id=? ORDER BY code", (pid,))
        item["audits"] = rows(c.db, """SELECT a.id, a.code, a.name, a.status, a.planned_start FROM tdr_audits a
            JOIN tdr_audit_processes m ON m.audit_id=a.id WHERE m.process_id=? ORDER BY a.planned_start DESC""", (pid,))
        item["findings"] = rows(c.db, "SELECT id, code, title, severity, status FROM tdr_findings WHERE process_id=? "
                                      "ORDER BY id DESC", (pid,))
    if _enabled(c, "documents"):
        item["documents"] = rows(c.db, "SELECT id, code, title, category, status, version, parent_id, confidentiality "
                                       "FROM tdr_documents WHERE process_id=? ORDER BY code", (pid,))
    if _enabled(c, "continuity"):
        item["bias"] = rows(c.db, "SELECT id, code, title, status, criticality, rto_hours, mtpd_hours, superseded_by "
                                  "FROM tdr_bias WHERE process_id=? ORDER BY CASE status WHEN 'approved' THEN 0 WHEN "
                                  "'superseded' THEN 2 WHEN 'archived' THEN 3 ELSE 1 END, code", (pid,))
    return item


def _flow_links(c, flows):
    """K-070: dış tarafın firma adı (SDV-AN-07) ve bağın dokümanı (SDV-AN-08)."""
    firms = {f[k] for f in flows for k in ("source_firm_id", "target_firm_id") if f.get(k)}
    names = {r["id"]: r["name"] for r in rows(c.db, f"SELECT id, name FROM tdr_suppliers WHERE id IN "
                                                    f"({','.join('?' * len(firms))})", tuple(firms))} if firms else {}
    docs = {f["document_id"] for f in flows if f.get("document_id")}
    found = {r["id"]: r for r in rows(c.db, f"SELECT id, code, title, status, category FROM tdr_documents WHERE id IN "
                                            f"({','.join('?' * len(docs))})", tuple(docs))} \
        if docs and _enabled(c, "documents") else {}
    for f in flows:
        f["source_firm_name"] = names.get(f.get("source_firm_id"))
        f["target_firm_name"] = names.get(f.get("target_firm_id"))
        f["document"] = found.get(f.get("document_id"))
    return flows


def process_map(c):
    """ISO 9001 4.4 süreç haritası: yönetim, ana ve destek süreçleri; her süreç için GRC özet sayıları."""
    authz.check(c.principal, RESOURCES["processes"], "read")
    processes = rows(c.db, "SELECT * FROM tdr_processes WHERE active=1 ORDER BY COALESCE(position, 999), name")
    vis, vp = _vis(c, "id")                                                    # RSK-AN-56 (K-075): görünen riskler
    for p in processes:
        pid = p["id"]
        p["risks"] = one(c.db, "SELECT COUNT(*) AS n FROM tdr_supplier_risks WHERE process_id=? AND status IN "
                               f"('open','in_treatment'){vis}", (pid, *vp))["n"]
        p["high_risks"] = one(c.db, "SELECT COUNT(*) AS n FROM tdr_supplier_risks WHERE process_id=? AND status IN "
                                    f"('open','in_treatment') AND risk_level IN ('high','critical'){vis}", (pid, *vp))["n"]
        p["suppliers"] = one(c.db, "SELECT COUNT(DISTINCT supplier_id) AS n FROM tdr_engagements WHERE process_id=?",
                             (pid,))["n"]
        p["controls"] = p["failing_controls"] = p["documents"] = 0
        p["bia"] = None
        if _enabled(c, "grc"):
            p["controls"] = one(c.db, "SELECT COUNT(*) AS n FROM tdr_control_processes WHERE process_id=?", (pid,))["n"]
            p["failing_controls"] = one(c.db, """SELECT COUNT(*) AS n FROM tdr_control_processes m WHERE m.process_id=?
                AND (SELECT x.status FROM tdr_executions x WHERE x.control_id=m.control_id ORDER BY x.executed_at DESC,
                x.id DESC LIMIT 1)='fail'""", (pid,))["n"]
        if _enabled(c, "documents"):
            p["documents"] = one(c.db, "SELECT COUNT(*) AS n FROM tdr_documents WHERE process_id=? AND status IN "
                                       "('published','active')", (pid,))["n"]
        if _enabled(c, "continuity"):
            # BCM-AN-10 (K-069): geçerli BİA; onaylı olan öne gelir, yerini yenisine bırakmış ve arşiv BİA gösterilmez
            p["bia"] = one(c.db, "SELECT id, code, status, criticality, rto_hours, mtpd_hours FROM tdr_bias WHERE "
                                 "process_id=? AND status NOT IN ('archived','superseded') ORDER BY CASE status WHEN "
                                 "'approved' THEN 0 ELSE 1 END, id DESC LIMIT 1", (pid,))
    categories = rows(c.db, "SELECT id, code, name, parent_id, clause, standard, description, position FROM "
                            "tdr_process_categories WHERE active=1 ORDER BY COALESCE(position, 9999), name")
    active = {p["id"] for p in processes}
    flows = [f for f in rows(c.db, """SELECT id, code, name, kind, description, source_id, target_id, source_party,
        target_party, source_party_kind, target_party_kind, source_firm_id, target_firm_id, document_id
        FROM tdr_process_flows WHERE active=1 ORDER BY id""")
             if (f["source_id"] is None or f["source_id"] in active) and (f["target_id"] is None or f["target_id"] in active)]
    _flow_links(c, flows)
    return {"processes": processes, "categories": categories, "flows": flows,
            "can_edit": authz.can_write(c.principal, RESOURCES["process_flows"])}


# ------------------------------------------------------------------ GRC takvimi

EVENT_TYPES = {
    "audit": ("Denetim", "grc"), "exercise": ("Tatbikat", "continuity"), "risk_cycle": ("Risk değerlendirme dönemi", "risks"),
    "risk_review": ("Risk gözden geçirme", "risks"), "risk_action": ("Risk faaliyeti", "risks"),
    "appetite_review": ("Risk iştahı gözden geçirme", "risks"), "kri_due": ("KRİ ölçüm son günü", "risks"),
    "control_test": ("Kontrol testi", "grc"), "capa": ("DÖF hedef tarihi", "grc"), "finding": ("Bulgu hedef tarihi", "grc"),
    "document_review": ("Doküman gözden geçirme", "documents"), "bia_review": ("BİA gözden geçirme", "continuity"),
    "plan_review": ("Plan gözden geçirme", "continuity"), "evidence_expiry": ("Kanıt geçerlilik sonu", "grc"),
    "contract_end": ("Sözleşme bitişi", "core"), "survey": ("Anket kampanyası", "surveys"),
    "supplier_review": ("Tedarikçi değerlendirmesi", "performance"),
    "evidence_request": ("Kanıt talebi", "grc"), "certification": ("Sertifika / gözetim denetimi", "grc"),
    "exception_end": ("İstisna bitişi", "grc"), "attestation": ("Okundu beyanı", "grc"),
    "access_review": ("Erişim gözden geçirme", "grc"), "platform_access": ("Platform erişim gözden geçirme", "core"), "obligation_review": ("Yükümlülük gözden geçirme", "grc"),
    "rcsa": ("Öz değerlendirme", "risks"), "breach_deadline": ("KVKK bildirim süresi", "risks"),
    "glossary_review": ("Sözlük terimi gözden geçirme", "datagov"), "disposal": ("Periyodik imha", "datagov"),
    "control_task": ("Kontrol görevi (icra)", "grc"), "subject_request": ("İlgili kişi başvurusu (30 gün)", "datagov"), "activity_review": ("İşleme faaliyeti gözden geçirme", "datagov"),
    "ownership_attest": ("Veri sahipliği teyidi", "datagov"), "impact_planned": ("Planlanan veri değişikliği", "datagov"),
}


def _day(value):
    return str(value)[:10] if value else None


def calendar(c):
    """Belirli bir aralıktaki tüm GRC olayları. ?from=YYYY-AA-GG&to=YYYY-AA-GG&types=audit,exercise"""
    authz.require(c.principal, "read")
    try:
        start = date.fromisoformat(c.query.get("from") or date.today().replace(day=1).isoformat())
        end = date.fromisoformat(c.query.get("to") or (start + timedelta(days=41)).isoformat())
    except ValueError:
        raise crud.Invalid("from ve to YYYY-AA-GG olmalı") from None
    if end < start or (end - start).days > 400:
        raise crud.Invalid("Aralık en çok 400 gün olmalı")
    wanted = set((c.query.get("types") or ",".join(EVENT_TYPES)).split(","))
    lo, hi, db, events = start.isoformat(), end.isoformat(), c.db, []

    def add(kind, title, first, last, res, record_id, status=None, extra=None):
        if kind in wanted and first and _day(first) <= hi and _day(last or first) >= lo:
            events.append({"type": kind, "type_label": EVENT_TYPES[kind][0], "title": title, "start": _day(first),
                           "end": _day(last or first), "resource": res, "id": record_id, "status": status, **(extra or {})})

    def on(kind):
        return kind in wanted and c.app.enabled(EVENT_TYPES[kind][1])
    if on("audit") and _readable(c, "audits"):
        for a in rows(db, "SELECT id, code, name, status, planned_start, planned_end FROM tdr_audits WHERE status<>'cancelled'"):
            add("audit", f"{a['code']} {a['name']}", a["planned_start"], a["planned_end"], "audits", a["id"], a["status"])
    if on("exercise") and _readable(c, "bc_exercises"):
        for x in rows(db, "SELECT id, code, title, status, planned_date, actual_date FROM tdr_bc_exercises"):
            # BCM-AN-23 (K-069): iptal edilen tatbikat takvimde iptal işaretiyle kalır
            add("exercise", ("İptal: " if x["status"] == "cancelled" else "") + f"{x['code']} {x['title']}",
                x["actual_date"] or x["planned_date"], None, "bc_exercises", x["id"], x["status"])
    if on("risk_cycle") and _readable(c, "risk_cycles"):
        for r in rows(db, "SELECT id, code, name, status, period_start, period_end FROM tdr_risk_cycles"):
            add("risk_cycle", r["name"], r["period_start"], r["period_end"], "risk_cycles", r["id"], r["status"])
    vis, vp = _vis(c)                                                         # RSK-AN-56 (K-075)
    if on("risk_review") and _readable(c, "supplier_risks"):
        for r in rows(db, "SELECT id, code, title, status, review_date, risk_level FROM tdr_supplier_risks r WHERE "
                          f"status IN ('open','in_treatment','accepted') AND review_date BETWEEN ? AND ?{vis}", (lo, hi, *vp)):
            add("risk_review", f"{r['code']} {r['title']}", r["review_date"], None, "supplier_risks", r["id"], r["status"],
                {"level": r["risk_level"]})
    labels = {}
    if on("appetite_review") and _readable(c, "risk_appetites"):      # RSK-AN-06 (K-066)
        for a in rows(db, "SELECT id, category, version, review_date FROM tdr_risk_appetites WHERE active=1 AND "
                          "status='approved' AND review_date BETWEEN ? AND ?", (lo, hi)):
            add("appetite_review", f"İştah beyanı: {_cat(c, a['category'], labels)} (sürüm {a['version'] or 1})",
                a["review_date"], None, "risk_appetites", a["id"], "approved")
    if on("kri_due") and _readable(c, "kris"):                           # RSK-AN-29 (K-066)
        from .risks import kri_due
        grace = int(policy(db, "kri.grace_days", 10))
        for k in rows(db, f"""SELECT k.id, k.code, k.name, k.frequency, k.last_measured_at, k.created_at FROM tdr_kris k
                JOIN tdr_supplier_risks r ON r.id=k.risk_id WHERE k.active=1 AND r.status<>'closed'{vis}""", vp):
            due = kri_due(db, k, grace)
            if due is not None:
                add("kri_due", f"{k['code']} {k['name']}", due.isoformat(), None, "kris", k["id"],
                    "overdue" if due < date.today() else "due")
    if on("risk_action") and _readable(c, "risk_actions"):
        avis, avp = _vis(c, "risk_id")
        for r in rows(db, "SELECT id, code, title, status, due_date FROM tdr_risk_actions WHERE status IN ('open','in_progress',"
                          f"'validation') AND due_date BETWEEN ? AND ?{avis}", (lo, hi, *avp)):
            add("risk_action", f"{r['code']} {r['title']}", r["due_date"], None, "risk_actions", r["id"], r["status"])
    if on("capa") and _readable(c, "grc_actions"):
        for r in rows(db, "SELECT id, code, title, status, due_date FROM tdr_grc_actions WHERE status IN ('open','in_progress',"
                          "'validation') AND due_date BETWEEN ? AND ?", (lo, hi)):
            add("capa", f"{r['code']} {r['title']}", r["due_date"], None, "grc_actions", r["id"], r["status"])
    if on("finding") and _readable(c, "findings"):
        for r in rows(db, "SELECT id, code, title, status, due_date, severity FROM tdr_findings WHERE status IN "
                          "('open','in_progress') AND due_date BETWEEN ? AND ?", (lo, hi)):
            add("finding", f"{r['code']} {r['title']}", r["due_date"], None, "findings", r["id"], r["status"],
                {"level": r["severity"]})
    if on("control_test") and _readable(c, "controls"):
        from .grc import compliance_data
        for k in compliance_data(db)["controls"]:
            due = k["test"].get("due_on")
            if due and lo <= due <= hi:
                add("control_test", f"{k['code']} {k['name']}", due, None, "controls", k["id"], k["test"]["state"])
    if on("control_task") and _readable(c, "control_tasks"):
        from .control_tasks import calendar_events as task_events
        task_events(db, add, lo, hi)
    if on("evidence_expiry") and _readable(c, "evidence"):
        from .grc import evidence_filter
        visible, args = evidence_filter(c.principal)
        for e in rows(db, "SELECT id, code, title, status, expires_at FROM tdr_evidence WHERE status='current' AND "
                          f"expires_at BETWEEN ? AND ? AND {visible}", (lo, hi, *args)):
            add("evidence_expiry", f"{e['code']} {e['title']}", e["expires_at"], None, "evidence", e["id"], e["status"])
    if on("document_review") and _readable(c, "documents"):
        for d in rows(db, "SELECT id, code, title, status, review_date FROM tdr_documents WHERE status IN "
                          "('published','active') AND review_date BETWEEN ? AND ?", (lo, hi)):
            add("document_review", f"{d['code']} {d['title']}", d["review_date"], None, "documents", d["id"], d["status"])
    if on("bia_review") and _readable(c, "bias"):
        for b in rows(db, "SELECT id, code, title, status, review_date FROM tdr_bias WHERE status='approved' AND "
                          "review_date BETWEEN ? AND ?", (lo, hi)):
            add("bia_review", f"{b['code']} {b['title']}", b["review_date"], None, "bias", b["id"], b["status"])
    if on("plan_review") and _readable(c, "bc_plans"):
        for p in rows(db, "SELECT id, code, title, status, review_date FROM tdr_bc_plans WHERE status='approved' AND "
                          "review_date BETWEEN ? AND ?", (lo, hi)):
            add("plan_review", f"{p['code']} {p['title']}", p["review_date"], None, "bc_plans", p["id"], p["status"])
    if on("contract_end") and _readable(c, "contracts"):
        for k in rows(db, "SELECT id, code, title, status, end_date FROM tdr_contracts WHERE status IN ('active',"
                          "'expiring') AND end_date BETWEEN ? AND ?", (lo, hi)):      # FRM-AN-29: süresi dolan da
            add("contract_end", f"{k['code']} {k['title']}", k["end_date"], None, "contracts", k["id"], k["status"])
    if on("survey") and _readable(c, "survey_campaigns"):
        for s in rows(db, "SELECT id, code, name, status, opens_on, closes_on, opened_at FROM tdr_survey_campaigns WHERE "
                          "status IN ('draft','open')"):
            add("survey", s["name"], s["opens_on"] or _day(s["opened_at"]) or s["closes_on"], s["closes_on"],
                "survey_campaigns", s["id"], s["status"])
    if on("supplier_review") and _readable(c, "suppliers") and c.app.enabled("dashboard"):
        from .dashboard import schedule
        view = type("Ctx", (), {"principal": c.principal, "db": c.db, "app": c.app, "query": {"all": "1"}})()
        for item in schedule(view)["items"]:
            if item["kind"] == "review" and item.get("due") and lo <= item["due"] <= hi:
                add("supplier_review", f"{item['code']} {item['name']}", item["due"], None, "suppliers",
                    item["supplier_id"], item["state"])
    simple = (   # (tür, kaynak, SQL, başlık alanı, tarih alanı)
        ("evidence_request", "evidence_requests", "SELECT id, code, title, status, due_date AS d FROM tdr_evidence_requests "
                                                  "WHERE status IN ('requested','rejected','submitted') AND due_date BETWEEN ? AND ?"),
        ("exception_end", "policy_exceptions", "SELECT id, code, title, status, end_date AS d FROM tdr_policy_exceptions "
                                               "WHERE status='approved' AND end_date BETWEEN ? AND ?"),
        ("attestation", "attestation_campaigns", "SELECT id, code, title, status, due_date AS d FROM tdr_attestation_campaigns "
                                                 "WHERE status='open' AND due_date BETWEEN ? AND ?"),
        ("access_review", "access_reviews", "SELECT id, code, title, status, due_date AS d FROM tdr_access_reviews "
                                            "WHERE status IN ('draft','open') AND due_date BETWEEN ? AND ?"),
        ("platform_access", "platform_access_reviews", "SELECT id, code, title, status, due_date AS d FROM "
                                                       "tdr_platform_access_reviews WHERE status IN ('draft','open') "
                                                       "AND due_date BETWEEN ? AND ?"),
        ("obligation_review", "obligations", "SELECT id, code, title, status, review_date AS d FROM tdr_obligations "
                                             "WHERE status='active' AND review_date BETWEEN ? AND ?"),
        ("rcsa", "rcsa_campaigns", "SELECT id, code, title, status, due_date AS d FROM tdr_rcsa_campaigns "
                                   "WHERE status IN ('draft','open') AND due_date BETWEEN ? AND ?"))
    for kind, res, sql in simple:
        if on(kind) and _readable(c, res):
            for r in rows(db, sql, (lo, hi)):
                add(kind, f"{r['code']} {r['title']}", r["d"], None, res, r["id"], r["status"])
    if on("certification") and _readable(c, "certifications"):
        for r in rows(db, "SELECT id, code, title, status, expires_on, next_surveillance FROM tdr_certifications "
                          "WHERE status='active'"):
            add("certification", f"{r['code']} {r['title']} — geçerlilik sonu", r["expires_on"], None, "certifications", r["id"],
                r["status"])
            add("certification", f"{r['code']} {r['title']} — gözetim denetimi", r["next_surveillance"], None,
                "certifications", r["id"], r["status"])
    if on("breach_deadline") and _readable(c, "privacy_breaches"):
        from .incidents import deadline
        for b in rows(db, "SELECT * FROM tdr_privacy_breaches WHERE status<>'closed'"):
            add("breach_deadline", f"{b['code']} {b['title']}", deadline(db, b).date().isoformat(), None,
                "privacy_breaches", b["id"], b["status"])
    if on("glossary_review") and _readable(c, "glossary_terms"):
        from .datagov import calendar_events
        for t in calendar_events(db):
            add("glossary_review", f"{t['code']} {t['name']}", t["review_date"], None, "glossary_terms", t["id"], "approved")
    if c.app.enabled("datagov"):
        from .privacy import calendar_events as privacy_events
        privacy_events(db, lambda kind, *a: add(kind, *a) if on(kind) else None, lambda name: _readable(c, name))
        from .datagov import calendar_extra                                         # K-071
        calendar_extra(db, lambda kind, *a: add(kind, *a) if on(kind) else None, lambda name: _readable(c, name))
    events.sort(key=lambda e: (e["start"], e["type"]))
    return {"from": lo, "to": hi, "types": [{"key": k, "label": v[0]} for k, v in EVENT_TYPES.items()
                                            if c.app.enabled(v[1])], "events": events}


# ------------------------------------------------------------------ İşlerim

def my_work(c):
    """Oturumdaki kişiye atanmış açık işler. Kişi alanları kullanıcı adını tutar (K-050); görünen ad eşleştirilmez,
    eş adlı iki kişi birbirinin işini görmez (PLT-AN-42)."""
    authz.require_human(c.principal)
    names = [c.principal.username]
    marks = ",".join("?" * len(names))
    db, today = c.db, date.today().isoformat()
    soon = (date.today() + timedelta(days=int(policy(db, "schedule.warning_days", 30)))).isoformat()   # PLT-AN-22
    out = {}

    def take(key, res, sql, params=()):
        if _readable(c, res):
            out[key] = rows(db, sql, params)
    # RSK-AN-56 (K-075): risk sahibi riskini her zaman görür; başkasına atanmış faaliyet ve gösterge gizli riskte
    # görünürlük kuralına uyar (kişi riskin birimindeyse görür)
    vis, vp = _vis(c)
    avis, avp = _vis(c, "risk_id")
    take("risks", "supplier_risks", f"""SELECT id, code, title, status, risk_level, review_date, residual_score,
        last_assessed_at, needs_reassessment, reassessment_reason FROM tdr_supplier_risks WHERE owner IN ({marks})
        AND status IN ('open','in_treatment','accepted')
        AND (review_date <= ? OR last_assessed_at IS NULL OR needs_reassessment=1) ORDER BY review_date""", (*names, soon))
    take("risk_actions", "risk_actions", f"""SELECT id, code, title, status, due_date FROM tdr_risk_actions WHERE owner IN
        ({marks}) AND status IN ('open','in_progress','validation'){avis} ORDER BY due_date""", (*names, *avp))
    # RSK-AN-24 (K-066): doğrulamadaki faaliyet; risk sahibine (faaliyet sahibi kendisi değilse), risk sahibi faaliyet
    # sahibiyse Tedarikçi Yöneticisi / Yöneticiye düşer
    take("risk_actions_to_verify", "risk_actions", f"""SELECT a.id, a.code, a.title, a.owner, a.due_date, r.code AS risk_code
        FROM tdr_risk_actions a JOIN tdr_supplier_risks r ON r.id=a.risk_id WHERE a.status='validation'
        AND a.owner NOT IN ({marks}) AND (r.owner IN ({marks}) OR (? AND (r.owner IS NULL OR r.owner=a.owner))){vis}
        ORDER BY a.due_date""", (*names, *names, c.principal.can("manage"), *vp))
    if _readable(c, "kris") and c.app.enabled("risks"):                # RSK-AN-29 (K-066): ölçümü geciken göstergeler
        from .risks import overdue_kris
        out["kris_overdue"] = [{k: x[k] for k in ("id", "code", "title", "risk_code", "due_date")} for x in overdue_kris(
            db, f" AND (k.owner IN ({marks}) OR (k.owner IS NULL AND r.owner IN ({marks}))){vis}", (*names, *names, *vp))]
    labels = {}
    if c.principal.role == "ADMIN":                                      # RSK-AN-01 (K-066): iştah beyanı dört göz onayı
        take("appetites_to_approve", "risk_appetites", f"""SELECT id, category, status, version, prepared_by,
            pending_by FROM tdr_risk_appetites WHERE (status='draft'
            AND COALESCE(prepared_by,'') NOT IN ({marks})) OR (pending_json IS NOT NULL
            AND COALESCE(pending_by,'') NOT IN ({marks})) ORDER BY id""", (*names, *names))
        for a in out.get("appetites_to_approve", []):
            a["code"] = f"Sürüm {a['version'] or 1}" + (" — değişiklik önerisi" if a["status"] == "approved" else "")
            a["title"] = _cat(c, a["category"], labels)
    take("capa", "grc_actions", f"""SELECT id, code, title, status, due_date FROM tdr_grc_actions WHERE owner IN ({marks})
        AND status IN ('open','in_progress') ORDER BY due_date""", names)
    if c.principal.role in ("ADMIN", "AUDITOR"):
        take("capa_validation", "grc_actions", f"""SELECT id, code, title, owner, due_date FROM tdr_grc_actions
            WHERE status='validation' AND owner NOT IN ({marks}) ORDER BY due_date""", names)
    take("findings", "findings", f"""SELECT id, code, title, status, severity, due_date FROM tdr_findings WHERE owner IN
        ({marks}) AND status IN ('open','in_progress') ORDER BY due_date""", names)
    take("documents_to_check", "documents", f"""SELECT id, code, title, prepared_by, status, flow_since, updated_at,
        created_at FROM tdr_documents WHERE
        status='in_check' AND reviewer IN ({marks}) AND COALESCE(prepared_by,'') NOT IN ({marks})""", (*names, *names))
    take("documents_to_approve", "documents", f"""SELECT id, code, title, prepared_by, checked_by, status, flow_since,
        updated_at, created_at FROM tdr_documents WHERE
        status='in_review' AND (approver IN ({marks}) OR (approver IS NULL AND ?)) AND COALESCE(prepared_by,'') NOT IN
        ({marks}) AND COALESCE(checked_by,'') NOT IN ({marks})""", (*names, c.principal.can("manage"), *names, *names))
    if _readable(c, "documents") and c.app.enabled("documents"):          # K-070: akış hedef tarihi, imha kararı
        from .documents import add_flow_due, my_work_items as document_items
        for key in ("documents_to_check", "documents_to_approve"):
            add_flow_due(db, out.get(key, []))
        out.update(document_items(db, c.principal, names))
    if _readable(c, "processes"):                                          # SDV-AN-05 (K-070)
        from .core import processes_to_review
        out["processes_to_review"] = processes_to_review(db, names, soon)
    take("documents_to_review", "documents", f"""SELECT id, code, title, review_date FROM tdr_documents WHERE owner IN
        ({marks}) AND status IN ('published','active') AND review_date <= ? ORDER BY review_date""", (*names, soon))
    if c.principal.can("manage"):
        take("bias_to_approve", "bias", f"""SELECT id, code, title, owner FROM tdr_bias WHERE status='in_review' AND
            owner NOT IN ({marks}) AND COALESCE(prepared_by,'') NOT IN ({marks})""", (*names, *names))
    take("bias_to_review", "bias", f"""SELECT id, code, title, review_date FROM tdr_bias WHERE owner IN ({marks}) AND
        status='approved' AND review_date <= ?""", (*names, soon))
    take("plans_to_review", "bc_plans", f"""SELECT id, code, title, review_date FROM tdr_bc_plans WHERE owner IN ({marks})
        AND status='approved' AND review_date <= ? ORDER BY review_date""", (*names, soon))      # K-056
    if c.principal.role in ("ADMIN", "SUPPLIER_MANAGER"):                  # BCM-AN-13 (K-069): plan onay kuyruğu
        take("plans_to_approve", "bc_plans", f"""SELECT id, code, title, owner, plan_type FROM tdr_bc_plans WHERE
            status='in_review' AND owner NOT IN ({marks}) AND COALESCE(prepared_by,'') NOT IN ({marks}) ORDER BY code""",
             (*names, *names))
    if _readable(c, "bc_plans"):                                           # BCM-AN-24 (K-069): tatbikat geri beslemesi
        from .continuity import feedback_due
        due = []
        for plan in rows(db, f"""SELECT id, code, title, status, approved_at, last_reviewed_at FROM tdr_bc_plans
                WHERE owner IN ({marks}) AND status='approved' ORDER BY code""", names):
            hit = feedback_due(plan, rows(db, """SELECT id, code, status, outcome, actual_date FROM tdr_bc_exercises
                WHERE plan_id=? AND status='completed' ORDER BY actual_date DESC, id DESC""", (plan["id"],)))
            if hit:
                due.append({"id": plan["id"], "code": plan["code"], "title": plan["title"], "exercise_code": hit["code"],
                            "outcome": hit["outcome"], "due_date": hit["actual_date"]})
        out["plans_after_exercise"] = due
    take("exercises", "bc_exercises", f"""SELECT id, code, title, planned_date FROM tdr_bc_exercises WHERE
        facilitator IN ({marks}) AND status='planned' ORDER BY planned_date""", names)
    take("controls", "controls", f"""SELECT id, code, name FROM tdr_controls WHERE owner IN ({marks}) AND active=1
        ORDER BY code""", names)
    later = (date.today() + timedelta(days=60)).isoformat()      # FRM-AN-27: iş sahibi gözden geçirmesi ve bitiş
    take("engagements", "engagements", f"""SELECT e.id, e.code, s.name AS title, e.criticality, e.status, e.review_date,
        e.end_date, CASE WHEN e.end_date IS NOT NULL AND e.end_date <= ? AND (e.review_date IS NULL OR e.end_date <
        e.review_date) THEN e.end_date ELSE e.review_date END AS due_date FROM tdr_engagements e
        JOIN tdr_suppliers s ON s.id=e.supplier_id WHERE e.status IN ('planned','active','ending')
        AND (e.business_owner IN ({marks}) OR e.id IN (SELECT engagement_id FROM tdr_responsibilities
             WHERE engagement_id IS NOT NULL AND raci='A' AND person IN ({marks})))
        AND (e.review_date <= ? OR (e.end_date IS NOT NULL AND e.end_date <= ?)) ORDER BY due_date""",
         (later, *names, *names, soon, later))
    if _readable(c, "contracts"):          # FRM-AN-31 (K-064): uyarı penceresindeki sözleşmeler sorumlularına
        from .core import contract_owners, contracts_due
        out["contracts"] = [{"id": k["id"], "code": k["code"], "title": k["title"], "supplier": k["supplier_name"],
                             "status": k["status"], "due_state": k["due_state"], "end_date": k["end_date"],
                             "notice_days": k["notice_days"], "due_date": k["notice_deadline"]}
                            for k in contracts_due(db) if c.principal.username in contract_owners(db, k)]
    if _readable(c, "control_tasks"):
        from .control_tasks import my_work_items as task_items      # okuma veri yazmaz (PLT-AN-41)
        out.update(task_items(db, c.principal, names))
    take("evidence_requests", "evidence_requests", f"""SELECT id, code, title, status, due_date FROM tdr_evidence_requests
        WHERE assignee IN ({marks}) AND status IN ('requested','rejected') ORDER BY due_date""", names)
    take("finding_responses", "findings", f"""SELECT id, code, title, severity, response_due AS due_date FROM tdr_findings
        WHERE owner IN ({marks}) AND response_status='pending' AND status IN ('open','in_progress') ORDER BY response_due""",
         names)
    if c.principal.role in ("ADMIN", "AUDITOR"):
        take("evidence_to_review", "evidence_requests", f"""SELECT id, code, title, assignee, submitted_by, due_date FROM
            tdr_evidence_requests WHERE status='submitted' AND assignee NOT IN ({marks})
            AND COALESCE(submitted_by,'') NOT IN ({marks}) ORDER BY due_date""", (*names, *names))
        take("workpapers_to_review", "workpapers", f"""SELECT id, code, title, preparer FROM tdr_workpapers
            WHERE status='ready' AND COALESCE(preparer,'') NOT IN ({marks}) ORDER BY code""", names)
    if c.principal.role == "ADMIN":
        take("exceptions_to_approve", "policy_exceptions", f"""SELECT id, code, title, risk_level, start_date AS due_date
            FROM tdr_policy_exceptions WHERE status='requested' AND COALESCE(requested_by,'') NOT IN ({marks})
            AND owner NOT IN ({marks}) ORDER BY start_date""", (*names, *names))
        # DNT-AN-27 (K-068): "Katılmıyor" yanıtı verilmiş, Yönetici kararı bekleyen bulgular
        take("findings_escalated", "findings", f"""SELECT id, code, title, severity, owner, responded_at
            FROM tdr_findings WHERE escalation_status='pending' AND status IN ('open','in_progress')
            AND COALESCE(owner,'') NOT IN ({marks}) ORDER BY responded_at""", names)
    if c.principal.can("write"):                         # yanıt en az yazma seviyesi ister (RSK-AN-37, K-046)
        take("rcsa", "rcsa_items", f"""SELECT i.id, k.code, k.title, k.due_date, i.item_type, i.risk_id, i.control_id
            FROM tdr_rcsa_items i JOIN tdr_rcsa_campaigns k ON k.id=i.campaign_id WHERE i.respondent IN ({marks})
            AND i.status='pending' AND k.status='open' ORDER BY k.due_date""", names)
    take("access_reviews", "access_reviews", f"""SELECT id, code, title, due_date, system FROM tdr_access_reviews
        WHERE reviewer IN ({marks}) AND status='open' ORDER BY due_date""", names)
    # KNT-AN-29 (K-067): süresi dolan, yenilenmeyen ve kapanışı teyit edilmeyen istisnalar sahibinde kalır
    take("exceptions_to_confirm", "policy_exceptions", f"""SELECT e.id, e.code, e.title, e.end_date AS due_date,
        e.followup_task_id FROM tdr_policy_exceptions e WHERE e.owner IN ({marks}) AND e.status IN ('approved','expired')
        AND e.end_date < ? AND e.closure_confirmed_at IS NULL AND NOT EXISTS (SELECT 1 FROM tdr_policy_exceptions r
        WHERE r.renewal_of=e.id AND r.status IN ('requested','approved')) ORDER BY e.end_date""", (*names, today))
    # KNT-AN-24 (K-067): incelemedeki veya gözden geçirme tarihi yaklaşan yükümlülükler sahibinde
    warn_obligation = (date.today() + timedelta(days=int(policy(db, "obligation.review_warning_days", 14)))).isoformat()
    take("obligation_reviews", "obligations", f"""SELECT id, code, title, applicability, review_date AS due_date
        FROM tdr_obligations WHERE owner IN ({marks}) AND status='active' AND (applicability='under_review'
        OR review_date <= ?) ORDER BY review_date""", (*names, warn_obligation))
    take("platform_access", "platform_access_reviews", f"""SELECT r.id, r.code, r.title, r.due_date, (SELECT COUNT(*)
        FROM tdr_platform_access_items i WHERE i.review_id=r.id AND i.decision='pending') AS pending
        FROM tdr_platform_access_reviews r WHERE r.reviewer IN ({marks}) AND r.status='open' ORDER BY r.due_date""", names)
    take("breaches", "privacy_breaches", f"""SELECT id, code, title, detected_at FROM tdr_privacy_breaches
        WHERE owner IN ({marks}) AND status<>'closed' ORDER BY detected_at""", names)
    if c.principal.can("write"):                         # görev güncellemesi en az Yazma seviyesi (K-046, K-056)
        take("crisis_tasks", "bc_incident_tasks", f"""SELECT t.id, k.code, t.action AS title, t.phase, t.incident_id, t.due_at
            FROM tdr_bc_incident_tasks t JOIN tdr_bc_incidents k ON k.id=t.incident_id WHERE t.responsible IN ({marks})
            AND t.status IN ('todo','doing') AND k.status<>'closed' ORDER BY t.id""", names)
    take("attestations", "attestations", """SELECT a.id, k.code, k.title, k.due_date, k.statement, k.document_id
        FROM tdr_attestations a JOIN tdr_attestation_campaigns k ON k.id=a.campaign_id WHERE a.username=?
        AND a.status='pending' AND k.status='open' ORDER BY k.due_date""", (c.principal.username,))
    if c.app.enabled("datagov") and _readable(c, "glossary_terms"):
        from .datagov import my_work_items
        out.update(my_work_items(db, c.principal))
    if c.principal.can("manage"):                        # PRF-AN-14 (K-065): dört göz onayı
        take("reviews_to_approve", "performance_reviews", f"""SELECT r.id, s.name AS title, r.outcome, r.reviewer,
            r.period_end, r.submitted_at FROM tdr_performance_reviews r JOIN tdr_suppliers s ON s.id=r.supplier_id
            WHERE r.status='submitted' AND r.reviewer NOT IN ({marks}) ORDER BY r.submitted_at""", names)
    take("reviews_draft", "performance_reviews", f"""SELECT r.id, s.name AS title, r.outcome, r.return_note,
        r.period_end FROM tdr_performance_reviews r JOIN tdr_suppliers s ON s.id=r.supplier_id
        WHERE r.status='draft' AND r.reviewer IN ({marks}) ORDER BY r.id""", names)
    if _readable(c, "performance_reviews") and c.principal.can("write"):   # sorumlu olduğu tedarikçinin değerlendirme vadesi
        from .dashboard import cadence_items
        warn = int(policy(db, "schedule.warning_days", 30))
        drafted = {r["supplier_id"] for r in rows(db, "SELECT supplier_id FROM tdr_performance_reviews WHERE status IN "
                                                      "('draft','submitted')")}
        out["reviews_due"] = [{"id": i["supplier_id"], "code": i["code"], "title": i["name"], "tier": i["tier"],
                               "due_date": i["due"], "state": i["state"], "never": i["never"]}
                              for i in cadence_items(db, ("review",), warn, owner=c.principal.username)
                              if i["state"] != "ok" and i["supplier_id"] not in drafted]
    if c.app.enabled("surveys"):
        out["surveys"] = rows(db, """SELECT c.id, c.code, c.name, c.closes_on FROM tdr_survey_invitations i
            JOIN tdr_survey_campaigns c ON c.id=i.campaign_id WHERE i.respondent=? AND i.status='pending'
            AND c.status='open' AND (c.closes_on IS NULL OR c.closes_on >= ?)""", (c.principal.username, today))
    out["overdue"] = sum(1 for key in ("risk_actions", "risk_actions_to_verify", "kris_overdue", "capa", "findings",
                                       "evidence_requests", "finding_responses",
                                       "control_tasks", "engagements", "reviews_due", "contracts",
                                       "documents_to_check", "documents_to_approve", "processes_to_review")
                         for r in out.get(key, [])
                         if r.get("due_date") and str(r["due_date"]) < today)
    out["total"] = sum(len(v) for k, v in out.items() if isinstance(v, list) and k != "controls")
    return out


# ------------------------------------------------------------------ GRC sağlık kontrolü

OPEN_RISKS = "SELECT COUNT(*) AS n FROM tdr_supplier_risks WHERE status IN ('open','in_treatment')"
PUBLISHED_DOCS = "SELECT COUNT(*) AS n FROM tdr_documents WHERE status IN ('published','active')"


def _n(db, sql, params=()):
    return one(db, sql, params)["n"] or 0


def _check(key, title, why, severity, items, resource, link=None, population=None):
    """population: kuralın uygulandığı kayıt sayısı; puan ihlal oranıyla hesaplanır (tek kayıt tüm puanı sıfırlamaz)."""
    return {"key": key, "title": title, "why": why, "severity": severity, "count": len(items),
            "population": max(population or 0, len(items)), "items": items[:25], "resource": resource, "link": link}


def people_checks(c):
    """Kişi alanları (K-050, PLT-AN-42): kullanıcıya bağlı olmayan değerler ve devre dışı / erişimi bitmiş kullanıcıya
    atanmış açık kayıtlar. Maddeler kendi kaynağını taşır; okunamayan kaynak listelenmez."""
    from .. import people
    unlinked, inactive, population = people.health_items(c.db, lambda name: _readable(c, name))
    policy_items = people.policy_items(c.db) if c.app.enabled("cmdb") and c.principal.role == "ADMIN" else []
    return [
        _check("people_unlinked", "Kişi alanında platform kullanıcısı olmayan değer",
               "Sahip, sorumlu, gözden geçiren gibi alanlar kullanıcı adını tutar; kullanıcıya bağlı olmayan değer "
               "(ekip adı, ayrılmış kişinin adı, yazım farkı) kimsenin İşlerim listesinde görünmez, hatırlatma ve "
               "bildirim kimseye gitmez. Kaydı açıp listeden bir kullanıcı seçin (K-050).", "high",
               policy_items + unlinked, None, population=population + len(policy_items)),
        _check("people_inactive", "Devre dışı veya erişim süresi dolmuş kullanıcıya atanmış açık kayıt",
               "Ayrılan veya erişimi biten kişinin üzerindeki risk, kontrol, aksiyon ve gözden geçirmeler sahipsiz "
               "kalır. Kaydı açıp sahibini değiştirin; hesabı geri açmak çözüm değildir.", "high", inactive, None,
               population=population)]


def health_settings(db):
    """Sağlık kontrolü eşikleri ve ağırlıkları (K-062, PLT-AN-44): `health.thresholds`, `health.weights`."""
    from .core import HEALTH_THRESHOLDS, HEALTH_WEIGHTS
    out = []
    for code, base in (("health.thresholds", HEALTH_THRESHOLDS), ("health.weights", HEALTH_WEIGHTS)):
        value = policy(db, code, {})
        out.append({**base, **{k: v for k, v in (value if isinstance(value, dict) else {}).items() if k in base}})
    return out


def health(c):
    """Sağlık kontrolü ve (Yönetici, iç denetçi ve yöneticiler için) son 30 günün kurum geneli puanı (PLT-AN-43)."""
    out = evaluate_health(c)
    if c.principal.can("manage") or c.principal.role == "AUDITOR":
        since = (date.today() - timedelta(days=30)).isoformat()
        out["history"] = rows(c.db, "SELECT snapshot_date, score FROM tdr_health_snapshots WHERE snapshot_date >= ? "
                                    "ORDER BY snapshot_date", (since,))
    return out


def evaluate_health(c):
    """İlişki bütünlüğü ve yönetişim boşlukları. Her madde neden önemli olduğunu ve ilgili kaydı verir.
    Okumalar istek içi önbellekten geçer: modüllerin aynı parametre ve sayım sorguları bir kez çalışır."""
    authz.require(c.principal, "read")
    with read_cache(c.db):
        return _evaluate_health(c)


def _evaluate_health(c):
    db, today, checks = c.db, date.today().isoformat(), []
    limits, weights = health_settings(db)
    stale = (date.today() - timedelta(days=limits["finding_no_action_days"])).isoformat()
    vis, vp = _vis(c, "id")         # RSK-AN-56 (K-075): risk maddeleri ve sayıları yalnızca görünen risklerden
    labels = {}
    if c.app.enabled("grc"):
        checks.append(_check("controls_no_objective", "Kontrol hedefine bağlı olmayan kontroller",
                             "Her kontrol bir kontrol hedefine hizmet etmeli; aksi halde neyi güvence altına aldığı belirsiz.",
                             "medium", rows(db, """SELECT id, code, name AS title FROM tdr_controls k WHERE active=1 AND NOT
                             EXISTS (SELECT 1 FROM tdr_control_objectives m WHERE m.control_id=k.id) ORDER BY code"""),
                             "controls", population=_n(db, "SELECT COUNT(*) AS n FROM tdr_controls WHERE active=1")))
        checks.append(_check("controls_no_clause", "Hiçbir standart maddesine eşlenmemiş kontroller",
                             "Eşlenmemiş kontrol uyum göstergesine katkı vermez; gereksiz veya eksik eşlenmiş olabilir.",
                             "low", rows(db, """SELECT id, code, name AS title FROM tdr_controls k WHERE active=1 AND NOT
                             EXISTS (SELECT 1 FROM tdr_control_clauses m WHERE m.control_id=k.id) ORDER BY code"""),
                             "controls", population=_n(db, "SELECT COUNT(*) AS n FROM tdr_controls WHERE active=1")))
        from .control_tasks import health_items
        overdue_tasks, task_population, untasked, manual = health_items(db)
        checks.append(_check("control_tasks_overdue", "Süresi geçmiş kontrol görevleri",
                             "Kontrol sahibi dönemin icrasını kaydetmedi; kontrolün o dönem çalıştığı kanıtlanamaz ve "
                             "denetimde istisna sayılır.", "high", overdue_tasks, "control_tasks", link="control-tasks?view=overdue",
                             population=task_population))
        from .control_tasks import stale_reviews
        checks.append(_check("control_tasks_review_waiting", "Kontrol sahibinin onayını uzun süredir bekleyen icralar",
                             "Uygulayıcı kontrolü yaptı ama sahibi sonucu kontrol etmedi; icra tamamlanmış sayılmaz ve "
                             "bulgu gerekiyorsa açılmaz.", "medium", stale_reviews(db), "control_tasks",
                             link="control-tasks?view=open",
                             population=_n(db, "SELECT COUNT(*) AS n FROM tdr_control_tasks WHERE status='submitted'")))
        from .control_tasks import single_eye
        lone, lone_population = single_eye(db)
        checks.append(_check("controls_single_eye", "İkinci gözü (onaylayıcısı) tanımlı olmayan kontroller",
                             "Uygulayıcı tanımlı değil veya sahiple aynı: icrayı yapan ile sonucu kontrol eden aynı kişi. "
                             "Politikadaki kritiklikte (control_task.four_eyes_criticality) onay Yöneticiye düşer; "
                             "diğerlerinde dört göz yoktur. Sahipten farklı bir uygulayıcı tanımlayın.",
                             "high" if any(k["detail"].startswith("Onay") for k in lone) else "medium", lone, "controls",
                             link="control-tasks", population=lone_population))
        checks.append(_check("controls_no_tasks", "Dönemsel icra görevi üretilmeyen manuel kontroller",
                             "Sıklığı belli manuel kontrolde görev açılmazsa sahibin icrası kayda geçmez; kontrolün "
                             "yalnızca denetçi testi görünür.", "low", untasked, "controls", link="control-tasks",
                             population=manual))
        checks.append(_check("objectives_no_control", "Kontrolü olmayan kontrol hedefleri",
                             "Hedef tanımlanmış ama onu karşılayan kontrol yok: tasarım boşluğu.", "high",
                             rows(db, """SELECT id, code, name AS title FROM tdr_objectives o WHERE NOT EXISTS (SELECT 1 FROM
                             tdr_control_objectives m WHERE m.objective_id=o.id) ORDER BY code"""), "objectives", population=_n(db, "SELECT COUNT(*) AS n FROM tdr_objectives")))
        checks.append(_check("clauses_uncovered", "Kontrolle karşılanmayan uygulanabilir maddeler",
                             "Uygulanabilirlik bildiriminde kapsamda olan her madde en az bir kontrolle karşılanmalı.",
                             "medium", rows(db, """SELECT cl.id, s.code || ' ' || cl.code AS code, cl.title FROM tdr_clauses cl
                             JOIN tdr_standards s ON s.id=cl.standard_id WHERE cl.applicable=1 AND s.active=1 AND NOT EXISTS
                             (SELECT 1 FROM tdr_control_clauses m WHERE m.clause_id=cl.id) AND NOT EXISTS (SELECT 1 FROM
                             tdr_clauses ch WHERE ch.parent_id=cl.id) ORDER BY s.code, cl.code"""), "clauses", population=_n(db, """SELECT COUNT(*) AS n FROM tdr_clauses cl JOIN tdr_standards s ON s.id=cl.standard_id WHERE cl.applicable=1 AND
                             s.active=1 AND NOT EXISTS (SELECT 1 FROM tdr_clauses ch WHERE ch.parent_id=cl.id)""")))
        checks.append(_check("obligations_no_control", "Kontrolle karşılanmayan yükümlülükler",
                             "Uygulanan her mevzuat veya sözleşme yükümlülüğü en az bir kontrolle güvence altına alınmalı; "
                             "yoksa uyum durumu bilinemez.", "high",
                             rows(db, """SELECT id, code, title FROM tdr_obligations o WHERE status='active' AND
                             applicability='applicable' AND NOT EXISTS (SELECT 1 FROM tdr_obligation_controls m
                             WHERE m.obligation_id=o.id) ORDER BY code"""), "obligations",
                             population=_n(db, "SELECT COUNT(*) AS n FROM tdr_obligations WHERE status='active' AND "
                                               "applicability='applicable'")))
        warn = int(policy(db, "certification.warning_days", 90))      # DNT-AN-43: hatırlatmayla aynı politika
        checks.append(_check("certifications_expiring", f"{warn} gün içinde süresi dolan sertifikalar",
                             "Yeniden belgelendirme denetimi zamanında planlanmazsa sertifika düşer; müşteri ve "
                             "düzenleyici yükümlülükleri etkilenir. Süre: Politika Parametreleri → "
                             "certification.warning_days.", "high",
                             rows(db, "SELECT id, code, title FROM tdr_certifications WHERE status='active' AND expires_on <= ? "
                                      "ORDER BY expires_on", ((date.today() + timedelta(days=warn)).isoformat(),)),
                             "certifications", population=_n(db, "SELECT COUNT(*) AS n FROM tdr_certifications WHERE status='active'")))
        # KNT-AN-29 (K-067): günlük iş durumu "süresi doldu" yapınca madde boşalmaz; sahip kapanışı teyit edene veya
        # yenileme açılana kadar kalır
        checks.append(_check("exceptions_expired_open", "Süresi geçmiş, yenilenmemiş ve kapanışı teyit edilmemiş "
                             "politika istisnaları",
                             "Süresi geçen istisna ya yenilenmeli ya da gereksinim yeniden uygulanmalı; sahibi istisna "
                             "kaydında 'Kapanışı teyit et' ile ne yapıldığını yazana kadar örtük risk kabulü sayılır.",
                             "medium", rows(db, """SELECT e.id, e.code, e.title FROM tdr_policy_exceptions e WHERE
                             e.status IN ('approved','expired') AND e.end_date < ? AND e.closure_confirmed_at IS NULL
                             AND NOT EXISTS (SELECT 1 FROM tdr_policy_exceptions r WHERE r.renewal_of=e.id AND r.status IN
                             ('requested','approved')) ORDER BY e.end_date""", (today,)), "policy_exceptions",
                             population=_n(db, "SELECT COUNT(*) AS n FROM tdr_policy_exceptions WHERE status IN "
                                               "('approved','expired')")))
        checks.append(_check("obligations_review_overdue", "Gözden geçirme tarihi geçmiş veya incelemesi uzayan "
                             "yükümlülükler",
                             "Mevzuat değişmiş olabilir; kaynağı kontrol edip değişiklik incelemesini sonuçlandırın veya "
                             "sonraki gözden geçirme tarihini güncelleyin (KNT-AN-24).", "medium",
                             rows(db, """SELECT id, code, title FROM tdr_obligations WHERE status='active' AND (review_date < ?
                             OR (applicability='under_review' AND updated_at < ?)) ORDER BY review_date""",
                                  (today, (date.today() - timedelta(days=30)).isoformat())), "obligations",
                             population=_n(db, "SELECT COUNT(*) AS n FROM tdr_obligations WHERE status='active'")))
        from .access_reviews import overdue_reviews
        checks.append(_check("access_reviews_overdue", "Son tarihi geçmiş erişim gözden geçirmeleri",
                             "Tamamlanmayan gözden geçirme kontrolün o dönem çalıştığını kanıtlamaz; gereksiz erişim "
                             "kalmaya devam eder (KNT-AN-36).", "high",
                             [{**r, "detail": f"Son tarih {r['due_date']}"} for r in overdue_reviews(db)], "access_reviews",
                             population=_n(db, "SELECT COUNT(*) AS n FROM tdr_access_reviews WHERE status IN "
                                               "('draft','open')")))
        from .compliance import outdated_attestations
        checks.append(_check("attestations_outdated", "Okundu beyanı eski revizyonda kalan politikalar",
                             "Politika yeni revizyona geçti; çalışanların beyanı eski metne ait. Yeni revizyon için okundu "
                             "beyanı kampanyası başlatın (KNT-AN-32).", "low", outdated_attestations(db), "documents",
                             population=_n(db, "SELECT COUNT(DISTINCT document_id) AS n FROM tdr_attestation_campaigns "
                                               "WHERE status IN ('open','closed')")))
        checks.append(_check("findings_no_action", f"{limits['finding_no_action_days']} günden eski ve düzeltici "
                             "faaliyeti olmayan açık bulgular",
                             "Bulgu açıldıktan sonra makul sürede DÖF planlanmalı (ISO 9001 10.2).", "high",
                             rows(db, """SELECT id, code, title FROM tdr_findings f WHERE status IN ('open','in_progress') AND
                             created_at < ? AND NOT EXISTS (SELECT 1 FROM tdr_grc_actions a WHERE a.finding_id=f.id)
                             ORDER BY created_at""", (stale,)), "findings", population=_n(db, "SELECT COUNT(*) AS n FROM tdr_findings WHERE status IN ('open','in_progress')")))
        checks.append(_check("capa_overdue", "Hedef tarihi geçmiş düzeltici faaliyetler",
                             "Geciken DÖF bulgunun tekrarlama riskini artırır.", "high",
                             rows(db, """SELECT id, code, title FROM tdr_grc_actions WHERE status IN ('open','in_progress')
                             AND due_date < ? ORDER BY due_date""", (today,)), "grc_actions", population=_n(db, "SELECT COUNT(*) AS n FROM tdr_grc_actions WHERE status IN ('open','in_progress')")))
        months = limits["core_process_audit_months"]
        year_ago = (date.today() - timedelta(days=round(months * 30.44))).isoformat()
        checks.append(_check("core_process_not_audited", f"Son {months} ayda denetlenmemiş ana süreçler",
                             "ISO 9001 9.2: iç denetim programı süreçlerin önemini dikkate alır; ana süreçler düzenli denetlenmeli.",
                             "medium", rows(db, """SELECT id, code, name AS title FROM tdr_processes p WHERE active=1 AND
                             process_type='core' AND NOT EXISTS (SELECT 1 FROM tdr_audit_processes m JOIN tdr_audits a ON
                             a.id=m.audit_id WHERE m.process_id=p.id AND a.status IN ('in_progress','completed','closed') AND
                             COALESCE(a.actual_end, a.planned_end, a.planned_start) >= ?) ORDER BY code""", (year_ago,)),
                             "processes", population=_n(db, "SELECT COUNT(*) AS n FROM tdr_processes WHERE active=1 AND "
                                                             "process_type='core'")))
        checks.append(_check("high_risks_no_control", "Kontrolü veya işleme faaliyeti olmayan yüksek/kritik riskler",
                             "ISO 31000 6.5: yüksek risk işlenmeli; kontrol veya faaliyet yoksa işleme planı eksiktir.",
                             "critical", rows(db, f"""SELECT id, code, title FROM tdr_supplier_risks r WHERE status IN
                             ('open','in_treatment') AND risk_level IN ('high','critical') AND NOT EXISTS (SELECT 1 FROM
                             tdr_control_risks m WHERE m.risk_id=r.id) AND NOT EXISTS (SELECT 1 FROM tdr_risk_actions a
                             WHERE a.risk_id=r.id AND a.status NOT IN ('cancelled')){vis} ORDER BY code""", vp), "supplier_risks", population=_n(db, f"SELECT COUNT(*) AS n FROM tdr_supplier_risks WHERE status IN ('open','in_treatment') AND risk_level IN ('high','critical'){vis}", vp)))
    if c.app.enabled("risks"):
        from .risks import above_appetite_sql, unassessed_sql      # tek tanım (RSK-AN-53, K-060)
        checks.append(_check("risks_unassessed", "Hiç değerlendirilmemiş açık riskler",
                             "Tanımlanan risk analiz ve değerlendirme olmadan önceliklendirilemez (ISO 31000 6.4).",
                             "medium", rows(db, f"""SELECT id, code, title FROM tdr_supplier_risks WHERE {unassessed_sql()}{vis}
                             ORDER BY code""", vp), "supplier_risks", population=_n(db, OPEN_RISKS + vis, vp)))
        checks.append(_check("risks_reassessment", "Olasılık veya etkisi değerlendirmeden sonra değişen riskler",
                             "Seviye ve artık risk eski değerlendirmeye dayanıyor; ısı haritası ile seviye dağılımı "
                             "birbirini tutmaz (ISO 31000 6.4).", "medium",
                             rows(db, f"""SELECT id, code, title FROM tdr_supplier_risks WHERE status IN
                             ('open','in_treatment','accepted') AND needs_reassessment=1{vis} ORDER BY code""", vp),
                             "supplier_risks", population=_n(db, OPEN_RISKS + vis, vp)))
        checks.append(_check("risks_review_overdue", "Gözden geçirme tarihi geçmiş riskler",
                             "İzleme ve gözden geçirme ISO 31000 6.6'nın parçasıdır.", "medium",
                             rows(db, f"""SELECT id, code, title FROM tdr_supplier_risks WHERE status IN ('open','in_treatment',
                             'accepted') AND review_date < ?{vis} ORDER BY review_date""", (today, *vp)), "supplier_risks", population=_n(db, f"SELECT COUNT(*) AS n FROM tdr_supplier_risks WHERE status IN ('open','in_treatment','accepted'){vis}", vp)))
        # RSK-AN-27 (K-066): "işlemde" riskin açık faaliyeti olmalı; yoksa işleme kâğıt üstünde kalır
        checks.append(_check("risks_treatment_no_action", "İşlemde olup açık işleme faaliyeti olmayan riskler",
                             "İşleme seçeneği uygulama planıyla yürür (ISO 31000 6.5.3); faaliyetleri biten risk yeniden "
                             "değerlendirilip kabul ya da kapanış kararına gitmeli.", "low",
                             rows(db, f"""SELECT id, code, title FROM tdr_supplier_risks r WHERE status='in_treatment' AND
                             NOT EXISTS (SELECT 1 FROM tdr_risk_actions a WHERE a.risk_id=r.id AND a.status IN
                             ('open','in_progress','validation')){vis} ORDER BY code""", vp), "supplier_risks",
                             population=_n(db, f"SELECT COUNT(*) AS n FROM tdr_supplier_risks WHERE status='in_treatment'{vis}", vp)))
        # RSK-AN-26 (K-074): süresi dolan kabul; RSK-AN-56 (K-075): gizli müşteri riski sayılmaz
        checks.append(_check("risks_acceptance_expired", "Kabul süresi dolmuş riskler",
                             "Risk kabulü süreli bir karardır; gözden geçirme tarihi geçen kabul yeniden değerlendirilip "
                             "yenilenmeli ya da risk işlenmelidir (ISO 31000 6.5.3, 6.6). Davranış: risk.acceptance_expiry.",
                             "high", rows(db, f"""SELECT id, code, title FROM tdr_supplier_risks r WHERE status='accepted' AND
                             review_date IS NOT NULL AND review_date < ?{vis} ORDER BY review_date, code""", (today, *vp)),
                             "supplier_risks",
                             population=_n(db, f"SELECT COUNT(*) AS n FROM tdr_supplier_risks r WHERE status='accepted'{vis}", vp)))
        from .risks import overdue_kris                                    # RSK-AN-29 (K-066)
        rvis, kvis = _vis(c)[0], _vis(c, "risk_id")[0]
        checks.append(_check("kris_overdue", "Ölçümü geciken anahtar risk göstergeleri",
                             "Gösterge sıklığında ölçülmezse erken uyarı işlevini yitirir (ISO 31000 6.6). Süre: sıklık + "
                             "kri.grace_days.", "medium",
                             [{"id": k["id"], "code": k["code"], "title": k["name"]} for k in overdue_kris(db, rvis, vp)],
                             "kris", population=_n(db, f"SELECT COUNT(*) AS n FROM tdr_kris WHERE active=1{kvis}", vp)))
        checks.append(_check("appetite_review_overdue", "Gözden geçirme tarihi geçmiş risk iştahı beyanları",  # RSK-AN-06
                             "İştah beyanı en az yılda bir yönetimce gözden geçirilir; eski beyan kabul kararlarını "
                             "yanlış eşiğe bağlar (ISO 31000 6.3.4).", "medium",
                             [{"id": a["id"], "code": f"Sürüm {a['version'] or 1}",
                               "title": _cat(c, a["category"], labels)} for a in rows(
                                 db, "SELECT id, category, version FROM tdr_risk_appetites WHERE active=1 AND "
                                     "status='approved' AND review_date < ? ORDER BY review_date", (today,))],
                             "risk_appetites", population=_n(db, "SELECT COUNT(*) AS n FROM tdr_risk_appetites WHERE "
                                                                 "active=1 AND status='approved'")))
        lvis, lvp = _vis(c, "risk_id", nullable=True)
        late = (date.today() - timedelta(days=int(policy(db, "loss.analysis_days", 30)))).isoformat()  # RSK-AN-46
        checks.append(_check("losses_no_root_cause", "Kök nedeni yazılmadan bekleyen kayıp olayları",
                             "Kayıp olayının kök nedeni analiz edilmeden ders çıkarılamaz ve ilgili risk güncellenemez "
                             "(süre: loss.analysis_days).", "medium",
                             rows(db, f"""SELECT id, code, title FROM tdr_loss_events WHERE status IN ('open','analysis')
                             AND COALESCE(root_cause,'')='' AND COALESCE(discovered_on, occurred_on) < ?{lvis}
                             ORDER BY occurred_on""", (late, *lvp)), "loss_events",
                             population=_n(db, f"SELECT COUNT(*) AS n FROM tdr_loss_events WHERE status IN ('open','analysis'){lvis}",
                                           lvp)))
        checks.append(_check("risks_no_context", "Süreç, tedarikçi veya varlık bağı olmayan riskler",
                             "Bağlamı belirsiz risk sahiplenilemez ve kontrollere bağlanamaz (ISO 31000 6.3).", "low",
                             rows(db, f"""SELECT id, code, title FROM tdr_supplier_risks WHERE status IN ('open','in_treatment')
                             AND process_id IS NULL AND supplier_id IS NULL AND origin_ref IS NULL{vis} ORDER BY code""", vp),
                             "supplier_risks", population=_n(db, OPEN_RISKS + vis, vp)))
        checks.append(_check("appetite_breach", "İştah üstünde kalan ve kabul edilmemiş riskler",
                             "Artık risk iştahı aşıyorsa ya işlenmeli ya da yetkili istisnayla kabul edilmeli.", "critical",
                             rows(db, f"""SELECT id, code, title FROM tdr_supplier_risks WHERE {above_appetite_sql()}{vis}
                             ORDER BY residual_score DESC""", vp), "supplier_risks", population=_n(db, f"SELECT COUNT(*) AS n FROM tdr_supplier_risks WHERE status IN ('open','in_treatment') AND residual_score IS NOT NULL{vis}", vp)))
    if c.app.enabled("risks"):
        from .incidents import health_checks as breach_checks          # KVY-AN-27 (K-072)
        checks += breach_checks(db, _check, _n)
    if c.app.enabled("cmdb"):
        checks.append(_check("cis_no_company", "Şirketi eşlenmemiş CI'lar",
                             "Şirketi bilinmeyen CI'ın riski kimin riski olduğu belirlenemediği için kayda alınamaz.",
                             "medium", rows(db, """SELECT id, code, name AS title FROM tdr_cmdb_cis WHERE company_id IS NULL
                             AND stale=0 ORDER BY name"""), "cmdb_cis", population=_n(db, "SELECT COUNT(*) AS n FROM tdr_cmdb_cis WHERE stale=0")))
        checks.append(_check("cmdb_risks_cleared", "Etkilenen CI'ı kalmayan CMDB riskleri",
                             "Kural kaynaklı riskte etkilenen CI kalmadıysa risk sahibi kapatmayı değerlendirmeli.", "low",
                             rows(db, f"""SELECT id, code, title FROM tdr_supplier_risks r WHERE origin_ref LIKE 'cmdb:%' AND
                             status IN ('open','in_treatment') AND NOT EXISTS (SELECT 1 FROM tdr_risk_cis m WHERE
                             m.risk_id=r.id AND m.link_source='rule'){vis}""", vp), "supplier_risks", population=_n(db, f"SELECT COUNT(*) AS n FROM tdr_supplier_risks WHERE origin_ref LIKE 'cmdb:%' AND status IN ('open','in_treatment'){vis}", vp)))
    if c.app.enabled("continuity"):
        months = int(policy(db, "bcm.exercise_months", 12))
        limit = (date.today() - timedelta(days=round(months * 30.44))).isoformat()
        checks.append(_check("core_process_no_bia", "Onaylı BİA'sı olmayan ana süreçler",
                             "ISO 22301 8.2.2: kritik faaliyetler BİA ile belirlenir; ana süreçler analiz edilmeli.",
                             "high", rows(db, """SELECT id, code, name AS title FROM tdr_processes p WHERE active=1 AND
                             process_type='core' AND NOT EXISTS (SELECT 1 FROM tdr_bias b WHERE b.process_id=p.id AND
                             b.status='approved') ORDER BY code"""), "processes", population=_n(db, "SELECT COUNT(*) AS n FROM tdr_processes WHERE active=1 AND process_type='core'")))
        checks.append(_check("critical_bia_no_plan", "Onaylı planı olmayan kritik / yüksek BİA'lar",
                             "ISO 22301 8.4: kritik faaliyet için iş sürekliliği planı gerekir.", "critical",
                             rows(db, """SELECT id, code, title FROM tdr_bias b WHERE status='approved' AND criticality IN
                             ('critical','high') AND NOT EXISTS (SELECT 1 FROM tdr_bc_plan_bias pb JOIN tdr_bc_plans p ON
                             p.id=pb.plan_id WHERE pb.bia_id=b.id AND p.status='approved')"""), "bias", population=_n(db, "SELECT COUNT(*) AS n FROM tdr_bias WHERE status='approved' AND criticality IN ('critical','high')")))
        checks.append(_check("plans_not_exercised", f"{months} ay içinde tatbik edilmemiş onaylı planlar",
                             "ISO 22301 8.5: planlar düzenli aralıklarla tatbik edilmeli.", "high",
                             rows(db, """SELECT id, code, title FROM tdr_bc_plans p WHERE status='approved' AND NOT EXISTS
                             (SELECT 1 FROM tdr_bc_exercises x WHERE x.plan_id=p.id AND x.status='completed' AND
                             x.actual_date >= ?)""", (limit,)), "bc_plans", population=_n(db, "SELECT COUNT(*) AS n FROM tdr_bc_plans WHERE status='approved'")))
        # BCM-AN-36: kritik/yüksek BİA'nın bağımlı olduğu tedarikçinin etkin sözleşmesi olmalı (süreklilik ve denetim hakkı
        # maddesi sözleşme metninde aranır; sistem metni tutmaz, sözleşmenin varlığını ve geçerliliğini izler)
        dep = """FROM tdr_suppliers s WHERE EXISTS (SELECT 1 FROM tdr_bia_suppliers d JOIN tdr_bias b ON b.id=d.bia_id
                 WHERE d.supplier_id=s.id AND d.status='active' AND b.status='approved'
                 AND b.criticality IN ('critical','high'))"""
        checks.append(_check("bia_suppliers_no_contract", "Kritik / yüksek BİA'ya bağımlı, etkin sözleşmesi olmayan tedarikçiler",
                             "ISO 22301 8.3.2 ve 8.4: kritik faaliyetin dayandığı tedarikçinin süreklilik yükümlülüğü ve "
                             "denetim hakkı sözleşmeyle güvenceye alınır. Sözleşme kaydı yoksa veya süresi geçmişse bu güvence "
                             "doğrulanamaz; maddeyi sözleşme metninde kontrol edin.", "high",
                             rows(db, f"""SELECT s.id, s.code, s.name AS title {dep} AND NOT EXISTS (SELECT 1 FROM tdr_contracts k
                             WHERE k.supplier_id=s.id AND k.status IN ('active','expiring') AND (k.end_date IS NULL OR
                             k.end_date >= ?)) ORDER BY s.code""", (today,)), "suppliers",
                             population=_n(db, f"SELECT COUNT(*) AS n {dep}")))
    if c.app.enabled("documents"):
        checks.append(_check("documents_review_overdue", "Gözden geçirme tarihi geçmiş yayımlanmış dokümanlar",
                             "ISO 9001 7.5.3: dokümante bilgi güncel ve uygun tutulmalı.", "medium",
                             rows(db, """SELECT id, code, title FROM tdr_documents WHERE status IN ('published','active') AND
                             review_date < ? ORDER BY review_date""", (today,)), "documents", population=_n(db, PUBLISHED_DOCS)))
        checks.append(_check("documents_no_process", "Sürece bağlı olmayan yayımlanmış dokümanlar",
                             "ISO 9001 4.4: süreçleri destekleyen dokümanlar süreçle ilişkilendirilmeli.", "low",
                             rows(db, """SELECT id, code, title FROM tdr_documents WHERE status IN ('published','active') AND
                             process_id IS NULL ORDER BY code"""), "documents", population=_n(db, PUBLISHED_DOCS)))
    if c.app.enabled("documents"):                                         # K-070 (Bölüm 08)
        from .documents import health_checks as document_checks
        checks += document_checks(db, _check, _n)
    if c.app.enabled("cmdb"):
        from .cmdb import health_checks as cmdb_checks
        checks += cmdb_checks(db, c.app, _check, _n)
    from .core import process_health_checks
    checks += process_health_checks(db, _check, _n)
    checks.append(_check("processes_no_owner", "Sahibi olmayan süreçler",
                         "Sahibi olmayan süreçte risk, kontrol ve BİA sorumluluğu belirsiz kalır.", "medium",
                         rows(db, """SELECT id, code, name AS title FROM tdr_processes WHERE active=1 AND (owner IS NULL OR
                         owner='') ORDER BY code"""), "processes", population=_n(db, "SELECT COUNT(*) AS n FROM tdr_processes WHERE active=1")))
    checks.append(_check("customer_companies_no_firm", "Firma kaydına bağlı olmayan müşteri şirketleri",
                         "K-044: müşteri şirketi (risk kapsamı) firmaya bağlanmalı; bağ yoksa Firma 360 müşteri ilişkisini "
                         "ve risk kapsamını birlikte gösteremez. Aynı adlı birden çok firma varsa bağ elle seçilir.", "low",
                         rows(db, """SELECT id, code, name AS title FROM tdr_companies WHERE kind='customer' AND active=1
                         AND firm_id IS NULL ORDER BY code"""), "companies",
                         population=_n(db, "SELECT COUNT(*) AS n FROM tdr_companies WHERE kind='customer' AND active=1")))
    checks += supplier_checks(db, today)
    if c.app.enabled("datagov"):
        from .datagov import health_checks
        checks += health_checks(db, _check, _n, lambda name: _readable(c, name))
    from .operations import health_items as job_items
    late_jobs, watched_jobs = job_items(db)
    checks.append(_check("jobs_late_or_failed", "Periyodik iş gecikti, hata verdi veya hiç çalışmadı",
                         "Bildirim, hatırlatma, otomatik kontrol, CMDB senkronu, yedek ve geri yükleme denemesi "
                         "zamanlanmış işlerdir. Çalışmazsa istisna süresi, kontrol görevi ve bildirimler sessizce "
                         "durur; yedek alınmazsa veri kaybı riski doğar. Beklenen aralık jobs.max_age_hours "
                         "politikasındadır (K-049).", "high", late_jobs, "job_runs", link="jobs",
                         population=watched_jobs))
    checks = [x for x in checks if _readable(c, x["resource"])]
    if c.principal.can("manage") and c.principal.role != "MACHINE":
        checks += people_checks(c)
    order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    checks.sort(key=lambda x: (x["count"] == 0, order[x["severity"]], -x["count"]))
    total = sum(weights[x["severity"]] for x in checks)
    passed = sum(weights[x["severity"]] * (1 - x["count"] / x["population"] if x["population"] else 1) for x in checks)
    return {"score": round(100 * passed / total) if total else None, "checks": checks, "weights": weights}


def supplier_checks(db, today):
    """K-064 (Bölüm 02): firma ve tedarikçi kayıtlarının tarih, yaşam döngüsü, kritiklik ve eşleme bütünlüğü."""
    from .core import CONTRACT_OPEN
    from .firm_ops import source_ref_alerts, tier_floors, tier_mismatch
    out = []
    open_engagements = "SELECT COUNT(*) AS n FROM tdr_engagements WHERE status IN ('planned','active','ending')"
    out.append(_check("engagements_past_end", "Bitiş tarihi geçmiş, sona erdirilmemiş angajmanlar",
                      "FRM-AN-23: bitiş tarihi geçen angajman ya uzatılmalı (yeni bitiş) ya da Sona erdi yapılmalı; "
                      "aksi halde İşlerim, takvim ve kapsam sayımları gerçeği göstermez.", "medium",
                      rows(db, """SELECT e.id, e.code, s.name AS title FROM tdr_engagements e JOIN tdr_suppliers s
                      ON s.id=e.supplier_id WHERE e.status IN ('planned','active','ending') AND e.end_date < ?
                      ORDER BY e.end_date""", (today,)), "engagements", population=_n(db, open_engagements)))
    marks = ",".join("?" * len(CONTRACT_OPEN))
    out.append(_check("contracts_past_end", "Bitişi geçmiş ama Aktif / Süresi doluyor görünen sözleşmeler",
                      "FRM-AN-29: süresi dolan sözleşme Süresi doldu olmalı veya yenilenmeli; günlük iş durumu tarihe "
                      "göre günceller (contract.auto_status). Listede kalan kayıt elle kapatılmayı bekliyor.", "high",
                      rows(db, f"""SELECT id, code, title FROM tdr_contracts WHERE status IN ({marks}) AND end_date < ?
                      ORDER BY end_date""", (*CONTRACT_OPEN, today)), "contracts",
                      population=_n(db, f"SELECT COUNT(*) AS n FROM tdr_contracts WHERE status IN ({marks})",
                                    CONTRACT_OPEN)))
    out.append(_check("terminated_suppliers_open", "Sona ermiş tedarikçide açık angajman veya sözleşme",
                      "FRM-AN-19 (ISO/IEC 27001 Ek A 5.19–5.20): ilişkisi sona eren tedarikçinin hizmeti, sözleşmesi ve "
                      "erişimi kapanmalı. Firma 360'taki çıkış kontrol listesinden izlenir.", "high",
                      rows(db, f"""SELECT s.id, s.code, s.name AS title FROM tdr_suppliers s WHERE s.status='terminated'
                      AND s.merged_into_id IS NULL AND (EXISTS (SELECT 1 FROM tdr_engagements e WHERE e.supplier_id=s.id
                      AND e.status IN ('planned','active','ending')) OR EXISTS (SELECT 1 FROM tdr_contracts k
                      WHERE k.supplier_id=s.id AND k.status IN ('draft',{marks}))) ORDER BY s.code""", CONTRACT_OPEN),
                      "suppliers", population=_n(db, "SELECT COUNT(*) AS n FROM tdr_suppliers WHERE status='terminated'")))
    suppliers = rows(db, """SELECT id, code, name, tier FROM tdr_suppliers WHERE status IN ('prospect','active',
        'suspended','offboarding') AND merged_into_id IS NULL AND id IN (SELECT supplier_id FROM tdr_engagements
        WHERE status IN ('planned','active','ending')) ORDER BY code""")
    floors = tier_floors(db)
    out.append(_check("supplier_tier_mismatch", "Kritikliği angajman kritikliğinin altında kalan tedarikçiler",
                      "FRM-AN-20: kritik angajmanı olan tedarikçi en az Kritik, yüksek kritiklikteki angajmanı olan en "
                      "az Önemli olmalı (supplier.tier_criteria, engagement_floor). Seviye değerlendirme ve anket "
                      "sıklığını belirler.", "medium",
                      [{"id": s["id"], "code": s["code"], "title": s["name"]} for s in suppliers
                       if tier_mismatch(db, s, floors)],
                      "suppliers", population=len(suppliers)))
    stale, multiple = source_ref_alerts(db)
    names = {r["id"]: r for r in rows(db, "SELECT id, code, name FROM tdr_suppliers WHERE id IN (SELECT supplier_id "
                                          "FROM tdr_source_refs)")}
    out.append(_check("source_refs_stale", "Uzun süredir kaynak sistemde görülmeyen eşlemeler",
                      "FRM-AN-39: aktarımda görülmeyen kimlik kaynak sistemde kapanmış veya değişmiş olabilir; eşleme "
                      "düzeltilmeli ya da taşınmalı (source_refs.stale_days).", "low",
                      [{"id": r["supplier_id"], "code": names[r["supplier_id"]]["code"],
                        "title": f"{names[r['supplier_id']]['name']} · {r['source_system']} {r['external_id']}"}
                       for r in stale if r["supplier_id"] in names], "suppliers",
                      population=_n(db, "SELECT COUNT(*) AS n FROM tdr_source_refs")))
    out.append(_check("source_refs_multiple", "Aynı kaynak sistemde birden çok kimliği olan firmalar",
                      "FRM-AN-39: aynı firmanın kaynak sistemde iki kaydı olması mükerrer satıcı kaydına işaret eder; "
                      "kaynak sistemde birleştirilmeli veya eşleme doğru firmaya taşınmalı.", "low",
                      [{"id": r["supplier_id"], "code": names[r["supplier_id"]]["code"],
                        "title": f"{names[r['supplier_id']]['name']} · {r['source_system']} ({r['n']} kimlik)"}
                       for r in multiple if r["supplier_id"] in names], "suppliers", population=len(names)))
    linked = rows(db, """SELECT c.id, c.code, c.name, c.tax_id, s.name AS firm_name, s.tax_id AS firm_tax_id
        FROM tdr_companies c JOIN tdr_suppliers s ON s.id=c.firm_id ORDER BY c.code""")
    out.append(_check("companies_firm_mismatch", "Adı veya VKN'si bağlı firma kaydından farklı şirketler",
                      "FRM-AN-11: şirket (risk kapsamı) ile firma kaydı aynı tüzel kişidir; ad veya VKN farkı yanlış "
                      "bağa ya da eskimiş kayda işaret eder. Şirketi veya firmayı düzeltin.", "low",
                      [{"id": r["id"], "code": r["code"], "title": f"{r['name']} / firma: {r['firm_name']}"}
                       for r in linked if company_differs(r)], "companies", population=len(linked)))
    return out


def company_differs(row):
    """Şirket adı (Türkçe katlamalı, boşluk farkı önemsiz) veya iki tarafta da dolu VKN firma kaydından farklı mı."""
    name, firm = (fold(" ".join(str(v or "").split())) for v in (row["name"], row["firm_name"]))
    tax, firm_tax = (str(v or "").strip() for v in (row["tax_id"], row["firm_tax_id"]))
    return name != firm or bool(tax and firm_tax and tax != firm_tax)


def snapshot_health(db, app, principal):
    """Günlük sağlık puanı (PLT-AN-43): zamanlanmış iş (grc.run) Yönetici görünümüyle hesaplar ve günde bir kez
    değişmez kayıt olarak saklar; ekrandaki eğilim buradan gelir. Dönüş: puan (o gün zaten alındıysa None)."""
    from types import SimpleNamespace
    from .. import audit
    from ..db import utcnow
    today = date.today().isoformat()
    if one(db, "SELECT id FROM tdr_health_snapshots WHERE snapshot_date=?", (today,)):
        return None
    result = evaluate_health(SimpleNamespace(db=db, app=app, principal=principal, query={}, params={}, body={}))
    checks = {x["key"]: {"count": x["count"], "population": x["population"], "severity": x["severity"]}
              for x in result["checks"]}
    db.execute("INSERT INTO tdr_health_snapshots (snapshot_date, score, checks_json, created_at) VALUES (?,?,?,?) "
               "ON CONFLICT (snapshot_date) DO NOTHING", (today, result["score"], json.dumps(checks), utcnow()))
    audit.log(db, principal, "CREATE", "health_snapshots", None, {"snapshot_date": today, "score": result["score"]},
              description="Günlük sağlık puanı")
    return result["score"]


# ------------------------------------------------------------------ genel arama

def search(c):
    """Komut paleti: okunabilen kaynaklarda kod, ad ve başlıkta arama; kaynak başına en çok 5 sonuç."""
    authz.require_human(c.principal)
    q = (c.query.get("q") or "").strip()
    if len(q) < 2:
        return {"results": []}
    pattern = "%" + fold(q).replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    results = []
    for name, res in RESOURCES.items():
        if not _readable(c, name) or not res.search or name in ("audit_log", "import_rows", "policies", "data_columns",
                                                               "catalog_changes", "catalog_imports", "roadmap_items"):
            continue
        fields = [f for f in res.search if f in ("code", "name", "title")] or list(res.search)[:2]
        label = "name" if "name" in res.fields else "title" if "title" in res.fields else fields[0]
        where, args = "(" + " OR ".join(f"tdr_fold({f}) LIKE ? ESCAPE '\\'" for f in fields) + ")", [pattern] * len(fields)
        visible = crud.row_filter(c.db, res, c.principal)                      # listedeki satır süzgeciyle aynı
        if visible:
            where, args = f"{where} AND ({visible[0]})", args + list(visible[1])
        found = rows(c.db, f"SELECT * FROM {res.table} WHERE {where} ORDER BY id DESC LIMIT 20", args)
        if res.can_read:                                                       # kayıt okuma kuralı (ör. kısıtlı kanıt)
            found = [r for r in found if res.can_read(c.principal, r, c.db)]
        for r in found[:5]:
            results.append({"resource": name, "resource_label": res.label, "id": r["id"],
                            "code": r.get("code"), "title": r.get(label)})
    return {"results": results[:60]}


# ------------------------------------------------------------------ ilişki modeli (harita)

def model(c):
    """Şemadan üretilen ilişki modeli: varlıklar (etkin, okunabilir, listelenebilir) ve aralarındaki ilişkiler.
    1:N ilişki yabancı anahtardan, M:N ilişki iki yabancı anahtarlı bağlantı tablosundan türetilir."""
    authz.require(c.principal, "read")
    from ..model_map import GROUPS, POSITIONS
    entities, by_table = {}, {}
    for name, res in RESOURCES.items():
        if name in POSITIONS and c.app.enabled(res.module) and _readable(c, name):
            visible = crud.row_filter(c.db, res, c.principal)       # sayı listedeki satır süzgeciyle (K-075)
            entities[name] = {"name": name, "label": res.label, "module": res.module, "position": POSITIONS[name],
                              "count": one(c.db, f"SELECT COUNT(*) AS n FROM {res.table}"
                                                 + (f" WHERE {visible[0]}" if visible else ""),
                                           visible[1] if visible else ())["n"]}
            by_table[res.table] = name
    relations = []
    for name, res in RESOURCES.items():
        if not c.app.enabled(res.module):
            continue
        refs = [(f, col.ref) for f, col in res.columns.items() if col.ref]
        if name in entities:
            for field_name, ref in refs:
                target = by_table.get(ref)
                if target and target != name:
                    relations.append({"from": name, "to": target, "kind": "1:N", "via": field_name})
                elif target == name:
                    relations.append({"from": name, "to": name, "kind": "hierarchy", "via": field_name})
        elif len(refs) >= 2 and not ({"code", "name", "title"} & set(res.fields)):
            targets = [by_table.get(ref) for _, ref in refs[:2]]     # bağlantı tablosu (ek nitelikli olabilir)
            if all(targets) and targets[0] != targets[1]:
                relations.append({"from": targets[0], "to": targets[1], "kind": "M:N", "via": res.name})
    unique = {(r["from"], r["to"], r["kind"], r["via"]): r for r in relations}
    return {"groups": GROUPS, "entities": list(entities.values()), "relations": list(unique.values())}


M = "insights"

# PLT-AN-43: günlük sağlık puanı geçmişi; değişmez, yalnızca zamanlanmış iş yazar (genel uç nokta yok)
SNAPSHOTS = Resource("health_snapshots", "Sağlık Kontrolü Geçmişi", {
    "snapshot_date": "DATE NOT NULL UNIQUE", "score": "INTEGER", "checks_json": "TEXT NOT NULL",
    "created_at": "TIMESTAMP NOT NULL"}, module=M, api=(), search=(), immutable=True, write="admin")


def register(app):
    if app.enabled("grc"):
        app.route("GET", API + "/objectives/{id}/context", objective_context)
        app.route("POST", API + "/objectives/{id}/risks", objective_risks)
        app.route("GET", API + "/clauses/{id}/context", clause_context)
        app.route("POST", API + "/documents/{id}/clauses", document_clauses)
    app.route("GET", API + "/processes/{id}/context", process_context)
    app.route("GET", API + "/processes-map", process_map)
    app.route("GET", API + "/calendar", calendar)
    app.route("GET", API + "/my-work", my_work)
    app.route("GET", API + "/health-check", health)
    app.route("GET", API + "/search", search)
    app.route("GET", API + "/model", model)
