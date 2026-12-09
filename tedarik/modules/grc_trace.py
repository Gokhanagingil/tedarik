"""Uyum izlenebilirliği ve madde ilişkilerinin görünürlüğü (grc modülünün parçası). K-043.

İzlenebilirlik
- Bir standardın her son düzey maddesi için zincir tek satırda: madde → karşılayan kontroller (son sonuçlarıyla) →
  kontrollerin bağlı olduğu kontrol hedefleri → ele alınan riskler (kontrolden veya hedeften) → dokümanlar ve açık bulgu.
- Boşluklar satırda işaretlenir: kontrolü yok, kontrol hedefi yok, risk bağı yok, test edilmemiş, son sonuç başarısız.
  Kapsam dışı madde boşluk sayılmaz.
- Dışa aktarım (CSV/XLSX) her madde × kontrol çifti için bir satırdır; Excel'de pivot ve süzme için uygundur.
- Risk kaydını görme yetkisi olmayan kullanıcıda risk sütunu boş gelir (`risks_hidden`).

İlişki türleri rehberi
- `RELATION_GUIDE` tek kaynaktır: anlamı, ne zaman seçileceği, örnek, bulgu etkisinin iki yönü ve entegre denetim
  gruplaması. Etki ve gruplama değerleri grc_library'deki IMPACT, INVERSE ve GROUPING'den türetilir; metin ile hesap
  ayrışamaz.
"""
import csv
import io
import re
from collections import OrderedDict, defaultdict

from .. import auth as authz, crud
from ..db import rows
from ..http import API, Raw
from ..schema import RESOURCES
from .grc_library import GROUPING, IMPACT, INVERSE, RELATION_LABELS, RELATIONS, _in

STRUCTURAL = ("family", "function", "category")
LEVEL_TEXT = {"certain": "Kesin etkilenir", "possible": "Olası etki", "related": "Etkilenmez (yalnızca bilgi)"}
GAPS = OrderedDict([
    ("no_control", "Kontrol yok"), ("no_objective", "Kontrol hedefi yok"), ("no_risk", "Risk bağı yok"),
    ("untested", "Test edilmemiş"), ("failing", "Son sonuç başarısız")])
RESULT_TEXT = {"pass": "Başarılı", "fail": "Başarısız", "inconclusive": "Sonuçsuz", "not_applicable": "Uygulanamaz"}
RISK_LEVEL = {"low": "Düşük", "medium": "Orta", "high": "Yüksek", "critical": "Kritik"}

# Örnekler madde numarası ve kısa Türkçe özettir; standart metni değildir. Demo çapraz eşlemeleriyle aynı çiftler.
_GUIDE_TEXT = {
    "equivalent": {
        "meaning": "İki madde aynı gereksinimi aynı kapsamda ister.",
        "when": "Biri eksiksiz karşılandığında diğeri de eksiksiz karşılanıyorsa. Metinlerin farklı olması önemli "
                "değil; istenen sonuç aynı olmalı. Emin değilseniz Kesişir'i seçin.",
        "example": "ISO/IEC 27001 A.5.20 ↔ NIST CSF GV.SC-05: ikisi de tedarikçi sözleşmesine güvenlik "
                   "gereksinimlerinin yazılmasını ister."},
    "subset": {
        "meaning": "Bu madde karşıdakinin bir parçasıdır; karşı madde bunu ve fazlasını ister.",
        "when": "Bu maddedeki her eksiklik karşı maddede de eksiklik sayılıyorsa, ama bu maddeyi karşılamak karşı "
                "maddeyi tek başına karşılamıyorsa.",
        "example": "ISO/IEC 27001 A.5.22 → ISO/IEC 20000-1 8.3.4: tedarikçi hizmetlerinin izlenmesi, tedarikçi "
                   "yönetimi sürecinin bir parçasıdır."},
    "superset": {
        "meaning": "Bu madde karşıdakini kapsar ve fazlasını ister.",
        "when": "Alt kümenin tersi: karşı maddedeki her eksiklik bu maddede de eksiklik sayılıyorsa. Kayıt tek "
                "tutulur; karşı maddeden bakınca Alt küme görünür.",
        "example": "ISO/IEC 20000-1 8.3.4 → ISO/IEC 27001 A.5.22: tedarikçi yönetimi, izlemenin yanında sözleşme "
                   "ve performans yönetimini de ister."},
    "intersects": {
        "meaning": "İki madde kısmen örtüşür: ortak bir bölüm var, ama ikisinde de diğerinde olmayan istekler var.",
        "when": "En sık kullanılan tür. Ortak bölüm belirginse ve kapsamlar eşit değilse; emin olmadığınızda da bunu "
                "seçin.",
        "example": "ISO/IEC 27001 A.5.19 ↔ NIST CSF GV.SC-01: ikisi de tedarikçi ilişkilerinde güvenliği ele alır; "
                   "biri politika ve süreç, diğeri tedarik zinciri risk programı üzerinde durur."},
    "related": {
        "meaning": "Konu olarak ilgili; gereksinimler örtüşmez.",
        "when": "Okuyanı diğer maddeye yönlendirmek için. Bulgu etkisinde ve entegre denetim gruplamasında "
                "kullanılmaz.",
        "example": "Bir kişisel veri saklama maddesi ile yedekleme maddesi: konu yakın, istenen şey farklı."},
}


def relation_guide():
    out = []
    for rel in RELATIONS:
        text = _GUIDE_TEXT[rel]
        out.append({"relation": rel, "label": RELATION_LABELS[rel], **text,
                    "forward": IMPACT[rel], "forward_text": LEVEL_TEXT[IMPACT[rel]],
                    "backward": IMPACT[INVERSE.get(rel, rel)], "backward_text": LEVEL_TEXT[IMPACT[INVERSE.get(rel, rel)]],
                    "grouped": rel in GROUPING})
    return {"relations": out, "purpose": [
        "Bulgu etkisi: bir maddede veya kontrolde bulgu açıldığında ilişkili maddeler 'kesin' veya 'olası' etkilenen "
        "olarak bulguda ve madde ekranında görünür.",
        "Entegre denetim: ilişkili maddeler aynı soru grubunda toplanır; kontrol bir kez test edilir, kanıt bir kez "
        "istenir ve sonuç gruptaki bütün maddelere sayılır.",
        "Ortak kontrol: ilişkili maddelerden birine eşlenen kontrol, gruptaki diğer maddeler için de önerilir."]}


def guide_route(c):
    authz.check(c.principal, RESOURCES["clauses"], "read")
    return relation_guide()


def link_effects(db, clause_id, links):
    """Madde ekranındaki her ilişki için: iki yönlü bulgu etkisi, gruplama, karşı maddedeki açık bulgu ve ortak denetim."""
    if not links:
        return links
    others = sorted({l["clause_id"] for l in links})
    controls = defaultdict(set)
    for r in rows(db, f"SELECT control_id, clause_id FROM tdr_control_clauses WHERE clause_id IN ({_in(others + [clause_id])})",
                  others + [clause_id]):
        controls[r["clause_id"]].add(r["control_id"])
    mine = controls.get(clause_id, set())
    open_by = defaultdict(set)
    ctl_ids = sorted({k for cid in others for k in controls.get(cid, ())} - mine)
    for f in rows(db, f"""SELECT id, clause_id, control_id FROM tdr_findings WHERE status IN ('open','in_progress')
            AND (clause_id IN ({_in(others)}) OR control_id IN ({_in(ctl_ids)}))""", others + ctl_ids):
        for cid in others:
            if f["clause_id"] == cid or (f["control_id"] in controls.get(cid, ()) and f["control_id"] not in mine):
                open_by[cid].add(f["id"])
    audits = defaultdict(set)
    for r in rows(db, f"""SELECT DISTINCT a.audit_id, b.clause_id FROM tdr_audit_plan a JOIN tdr_audit_plan b
            ON b.audit_id=a.audit_id WHERE a.clause_id=? AND b.clause_id IN ({_in(others)})""", [clause_id] + others):
        audits[r["clause_id"]].add(r["audit_id"])
    for l in links:
        rel = l["relation"]
        l.update({"forward": IMPACT[rel], "backward": IMPACT[INVERSE.get(rel, rel)], "grouped": rel in GROUPING,
                  "open_findings": len(open_by.get(l["clause_id"], ())),
                  "audits": len(audits.get(l["clause_id"], ())) if rel in GROUPING else 0})
    return links


# ------------------------------------------------------------------ izlenebilirlik

def _natural(code):
    return [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", code or "")]


def _risk_visible(principal):
    try:
        authz.check(principal, RESOURCES["supplier_risks"], "read")
        return True
    except authz.Forbidden:
        return False


def trace_data(db, standard_id, principal):
    std = crud.get(db, RESOURCES["standards"], standard_id)
    items = rows(db, "SELECT id, code, title, parent_id, clause_type, applicable, position FROM tdr_clauses WHERE standard_id=?",
                 (std["id"],))
    children = defaultdict(list)
    ids = {i["id"] for i in items}
    for i in items:
        children[i["parent_id"] if i["parent_id"] in ids else None].append(i)
    for kids in children.values():          # 5.2 < 5.10: aynı konumdaki kardeşler doğal sırayla
        kids.sort(key=lambda i: (i["position"] or 0, _natural(i["code"])))
    ordered = []

    def walk(node):
        kids = children.get(node["id"], [])
        if not kids and node["clause_type"] not in STRUCTURAL:
            ordered.append(node)
        for k in kids:
            walk(k)
    for root in children.get(None, []):
        walk(root)
    leaf_ids = [c["id"] for c in ordered]
    by_clause = defaultdict(list)
    controls = {}
    if leaf_ids:
        for r in rows(db, f"""SELECT m.clause_id, k.id, k.code, k.name, k.owner, k.frequency, k.criticality, k.active,
                (SELECT x.status FROM tdr_executions x WHERE x.control_id=k.id ORDER BY x.executed_at DESC, x.id DESC
                 LIMIT 1) AS last_status FROM tdr_control_clauses m JOIN tdr_controls k ON k.id=m.control_id
                WHERE m.clause_id IN ({_in(leaf_ids)}) ORDER BY k.code""", leaf_ids):
            by_clause[r["clause_id"]].append(r["id"])
            controls[r["id"]] = {k: r[k] for k in ("id", "code", "name", "owner", "frequency", "criticality", "active",
                                                    "last_status")}
    ctl_ids = sorted(controls)
    objectives, ctl_obj = {}, defaultdict(list)
    risks, ctl_risk, obj_risk = {}, defaultdict(list), defaultdict(list)
    show_risks = _risk_visible(principal)
    if ctl_ids:
        for r in rows(db, f"""SELECT m.control_id, o.id, o.code, o.name FROM tdr_control_objectives m
                JOIN tdr_objectives o ON o.id=m.objective_id WHERE m.control_id IN ({_in(ctl_ids)}) ORDER BY o.code""", ctl_ids):
            ctl_obj[r["control_id"]].append(r["id"])
            objectives[r["id"]] = {"id": r["id"], "code": r["code"], "name": r["name"]}
        if show_risks:
            from .risks import visible_sql                  # RSK-AN-56 (K-075): gizli müşteri riski izlenebilirlikte de yok
            vis, vp = visible_sql(db, principal, "s.id")
            for r in rows(db, f"""SELECT m.control_id, s.id, s.code, s.title, s.risk_level, s.status FROM tdr_control_risks m
                    JOIN tdr_supplier_risks s ON s.id=m.risk_id WHERE m.control_id IN ({_in(ctl_ids)}){vis}""",
                          [*ctl_ids, *vp]):
                ctl_risk[r["control_id"]].append(r["id"])
                risks[r["id"]] = {k: r[k] for k in ("id", "code", "title", "risk_level", "status")}
            obj_ids = sorted(objectives)
            if obj_ids:
                for r in rows(db, f"""SELECT m.objective_id, s.id, s.code, s.title, s.risk_level, s.status
                        FROM tdr_objective_risks m JOIN tdr_supplier_risks s ON s.id=m.risk_id
                        WHERE m.objective_id IN ({_in(obj_ids)}){vis}""", [*obj_ids, *vp]):
                    obj_risk[r["objective_id"]].append(r["id"])
                    risks[r["id"]] = {k: r[k] for k in ("id", "code", "title", "risk_level", "status")}
    docs = defaultdict(list)
    open_findings = defaultdict(set)
    if leaf_ids:
        for r in rows(db, f"""SELECT m.clause_id, d.id, d.code, d.title, d.status FROM tdr_document_clauses m
                JOIN tdr_documents d ON d.id=m.document_id WHERE m.clause_id IN ({_in(leaf_ids)}) ORDER BY d.code""", leaf_ids):
            docs[r["clause_id"]].append({"id": r["id"], "code": r["code"], "title": r["title"], "status": r["status"]})
        ctl_to_clauses = defaultdict(set)
        for cid, ks in by_clause.items():
            for k in ks:
                ctl_to_clauses[k].add(cid)
        leaf_set = set(leaf_ids)
        for f in rows(db, f"""SELECT id, clause_id, control_id FROM tdr_findings WHERE status IN ('open','in_progress')
                AND (clause_id IN ({_in(leaf_ids)}) OR control_id IN ({_in(ctl_ids)}))""", leaf_ids + ctl_ids):
            if f["clause_id"] in leaf_set:
                open_findings[f["clause_id"]].add(f["id"])
            for cid in ctl_to_clauses.get(f["control_id"], ()):
                open_findings[cid].add(f["id"])
    out, summary = [], {"clauses": len(ordered), "applicable": 0, "covered": 0, **{g: 0 for g in GAPS}}
    for c in ordered:
        ks = [controls[k] for k in by_clause.get(c["id"], [])]
        obj_ids = list(dict.fromkeys(o for k in ks for o in ctl_obj.get(k["id"], [])))
        via = defaultdict(list)
        for k in ks:
            for rid in ctl_risk.get(k["id"], []):
                via[rid].append(k["code"])
        for oid in obj_ids:
            for rid in obj_risk.get(oid, []):
                via[rid].append(objectives[oid]["code"])
        row_risks = sorted(({**risks[rid], "via": list(dict.fromkeys(v))} for rid, v in via.items()),
                           key=lambda r: _natural(r["code"]))
        gaps = []
        if c["applicable"]:
            summary["applicable"] += 1
            if not ks:
                gaps.append("no_control")
            else:
                summary["covered"] += 1
                if not obj_ids:
                    gaps.append("no_objective")
                if show_risks and not row_risks:
                    gaps.append("no_risk")
                if not any(k["last_status"] for k in ks):
                    gaps.append("untested")
                if any(k["last_status"] == "fail" for k in ks):
                    gaps.append("failing")
            for g in gaps:
                summary[g] += 1
        out.append({"id": c["id"], "code": c["code"], "title": c["title"], "applicable": c["applicable"],
                    "controls": [{**k, "objectives": ctl_obj.get(k["id"], [])} for k in ks],
                    "objectives": [objectives[o] for o in obj_ids], "risks": row_risks,
                    "documents": docs.get(c["id"], []), "open_findings": len(open_findings.get(c["id"], ())),
                    "gaps": gaps})
    return {"standard": {"id": std["id"], "code": std["code"], "name": std["name"], "version": std.get("version")},
            "rows": out, "summary": summary, "risks_hidden": not show_risks, "gap_labels": GAPS}


EXPORT_HEADERS = ["Standart", "Madde", "Madde başlığı", "Uygulanabilir", "Kontrol kodu", "Kontrol adı", "Kontrol sahibi",
                  "Son sonuç", "Kontrol hedefleri", "Riskler", "Risk düzeyleri", "Dokümanlar", "Açık bulgu", "Boşluklar"]


def export_rows(data):
    std = data["standard"]
    name = f"{std['code']} {std['version'] or ''}".strip()
    risk_of = {}
    out = [EXPORT_HEADERS]
    for r in data["rows"]:
        for x in r["risks"]:
            risk_of[x["id"]] = x
        documents = ", ".join(d["code"] for d in r["documents"])
        gaps = ", ".join(GAPS[g] for g in r["gaps"])
        base = [name, r["code"], r["title"], "Evet" if r["applicable"] else "Hayır"]
        tail = [documents, r["open_findings"] or "", gaps]
        if not r["controls"]:
            out.append(base + ["", "", "", "", "", "", ""] + tail)
            continue
        objectives = {o["id"]: o for o in r["objectives"]}
        for k in r["controls"]:
            mine = [o for o in (objectives.get(i) for i in k["objectives"]) if o]
            codes = {k["code"], *(o["code"] for o in mine)}
            ks_risks = [x for x in r["risks"] if codes & set(x["via"])]
            out.append(base + [k["code"], k["name"], k["owner"] or "", RESULT_TEXT.get(k["last_status"], "Test edilmedi"),
                               ", ".join(f"{o['code']} {o['name']}" for o in mine),
                               ", ".join(f"{x['code']} {x['title']}" for x in ks_risks),
                               ", ".join(RISK_LEVEL.get(x["risk_level"], x["risk_level"] or "") for x in ks_risks)] + tail)
    return out


def _safe(value):
    text = "" if value is None else str(value)
    return "'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


def trace_route(c):
    authz.check(c.principal, RESOURCES["clauses"], "read")
    authz.check(c.principal, RESOURCES["controls"], "read")
    data = trace_data(c.db, c.params["id"], c.principal)
    fmt = c.query.get("format")
    if not fmt:
        return data
    authz.require_human(c.principal)
    table = export_rows(data)
    slug = re.sub(r"[^a-z0-9]+", "-", data["standard"]["code"].lower()).strip("-") or "standart"
    if fmt == "xlsx":
        from .transfer import _xlsx
        xlsx_io = _xlsx()
        if len(table) > xlsx_io.MAX_ROWS:
            raise crud.Invalid(f"Excel en çok {xlsx_io.MAX_ROWS} satır alır; CSV kullanın")
        guide = [["Sütun", "Açıklama"],
                 ["Satır", "Her madde × kontrol çifti bir satırdır; kontrolü olmayan madde tek satırdır."],
                 ["Riskler", "Kontrole doğrudan bağlı riskler ile kontrolün hedefi üzerinden gelen riskler."],
                 ["Boşluklar", ", ".join(GAPS.values()) + ". Kapsam dışı madde boşluk sayılmaz."]]
        return 200, Raw(xlsx_io.make_xlsx(OrderedDict([("İzlenebilirlik", table), ("Açıklama", guide)])),
                        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", f"izlenebilirlik-{slug}.xlsx")
    if fmt != "csv":
        raise crud.Invalid("Biçim csv veya xlsx olmalı")
    buf = io.StringIO()
    csv.writer(buf, delimiter=";").writerows([[_safe(v) for v in row] for row in table])
    return 200, Raw(("﻿" + buf.getvalue()).encode("utf-8"), "text/csv; charset=utf-8", f"izlenebilirlik-{slug}.csv")


def register(app):
    app.route("GET", API + "/clause_links/guide", guide_route)
    app.route("GET", API + "/standards/{id}/traceability", trace_route)
