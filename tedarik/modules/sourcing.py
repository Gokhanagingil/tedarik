"""Kaynak bulma (varsayılan olarak kapalı; TEDARIK_MODULES'e workflow,sourcing eklenince açılır).

İhtiyaç girilir -> mevcut tedarikçilerden biri seçilir YA DA politika gereği en az N tedarikçiden teklif
toplanır -> değerlendirme -> onay. Kural (N=3) politika parametresidir; süreç adımları iş akışı tanımındadır.
"""
import json

from .. import audit, auth as authz, crud
from ..db import one, rows
from ..http import API, guard_readonly
from ..schema import RESOURCES, Resource, fk
from . import firms
from .core import via
from . import workflow

M = "sourcing"
REQUIRES = ("workflow",)
FLOW = "sourcing_default"

NEEDS = Resource("needs", "İş İhtiyaçları", {
    "code": "TEXT NOT NULL UNIQUE", "title": "TEXT NOT NULL", "description": "TEXT", "org_unit_id": fk("org_units"),
    "catalog_item_id": fk("catalog_items", False), "requester": "TEXT NOT NULL", "needed_by": "DATE",
    "workflow_instance_id": fk("workflow_instances", False), "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="IHT", write="write", api=("list", "get", "update"), search=("code", "title"),
    readonly=("requester", "workflow_instance_id"))

CANDIDATES = Resource("need_candidates", "Aday Tedarikçiler", {
    "need_id": fk("needs"), "supplier_id": fk("suppliers"), "origin": "TEXT NOT NULL DEFAULT 'existing'",
    "selected": "INTEGER NOT NULL DEFAULT 0", "note": "TEXT"},
    module=M, write="write", unique=(("need_id", "supplier_id"),), search=(),
    enums={"origin": ("existing", "new")})

QUOTES = Resource("quotes", "Teklifler", {
    "need_id": fk("needs"), "supplier_id": fk("suppliers"), "amount": "DECIMAL NOT NULL",
    "currency": "TEXT NOT NULL DEFAULT 'TRY'", "received_at": "DATE NOT NULL", "valid_until": "DATE",
    "document_ref": "TEXT", "note": "TEXT"}, module=M, write="write", search=("note",))

DEFINITION = {
    "initial": "draft",
    "terminal": ["completed", "cancelled"],
    "states": {"draft": "Taslak", "candidate_review": "Aday İnceleme", "quoting": "Teklif Toplama",
               "evaluation": "Değerlendirme", "approval": "Onay", "completed": "Tamamlandı", "cancelled": "İptal"},
    "transitions": [
        {"action": "submit", "from": "draft", "to": "candidate_review"},
        {"action": "select_existing", "from": "candidate_review", "to": "approval", "guards": ["existing_selected"]},
        {"action": "request_quotes", "from": "candidate_review", "to": "quoting"},
        {"action": "evaluate", "from": "quoting", "to": "evaluation",
         "guards": [{"name": "min_quotes", "params": {"policy": "sourcing.min_quotes"}}]},
        {"action": "award", "from": "evaluation", "to": "approval", "guards": ["winner_selected"]},
        {"action": "approve", "from": "approval", "to": "completed", "min_level": "manage", "guards": ["four_eyes"]},
        {"action": "reject", "from": "approval", "to": "candidate_review", "min_level": "manage"},
        {"action": "cancel", "from": "*", "to": "cancelled"},
    ],
}


NEEDS.scope = lambda db, record: {record.get("org_unit_id")}
CANDIDATES.scope = via("needs", "need_id")
QUOTES.scope = via("needs", "need_id")
CURRENCIES = ("TRY", "USD", "EUR", "GBP")


def need_closed(db, need_id):
    """İhtiyacın iş akışı sonlanmış mı (Tamamlandı / İptal; tanımın terminal listesi)."""
    row = one(db, """SELECT i.state, i.definition_id FROM tdr_needs n JOIN tdr_workflow_instances i
        ON i.id=n.workflow_instance_id WHERE n.id=?""", (need_id,))
    return bool(row) and row["state"] in workflow._spec(db, row["definition_id"]).get("terminal", [])


def _not_closed(db, *need_ids):
    if any(need_id and need_closed(db, need_id) for need_id in set(need_ids)):
        raise crud.Invalid("Sonlanmış (Tamamlandı veya İptal) ihtiyaç, adayları ve teklifleri değiştirilemez")


def _need_rules(db, data, current, principal):
    if current is not None:                                       # FRM-AN-42: sonlanmış ihtiyaç kilitli
        _not_closed(db, current["id"])


def _candidate_rules(db, data, current, principal):
    """K-044, FRM-AN-42 (K-064): "Mevcut tedarikçi" adayı tedarikçi ilişkisi olan firmadır; "Yeni tedarikçi" adayı
    platformda kayıtlı herhangi bir firma olabilir (onayda tedarikçi ilişkisi Aday olarak açılır, FRM-AN-43)."""
    merged = {**(current or {}), **data}
    _not_closed(db, merged.get("need_id"), (current or {}).get("need_id"))
    if current is None or {"supplier_id", "origin"} & set(data):
        firms.require_open_firm(db, merged["supplier_id"])
        if merged.get("origin", "existing") == "existing" and not firms.is_supplier(db, merged["supplier_id"]):
            raise crud.Invalid("supplier_id: Mevcut tedarikçi adayı tedarikçi ilişkisi olan firmadır; firma henüz "
                               "tedarikçimiz değilse Kaynak alanında Yeni tedarikçi seçin")


def _quote_rules(db, data, current, principal):
    """FRM-AN-42 (K-064): teklif veren ihtiyacın adayı olmalı; geçerlilik sonu alınma tarihinden önce olamaz; para
    birimi `sourcing.currencies` listesinden."""
    merged = {**(current or {}), **data}
    _not_closed(db, merged.get("need_id"), (current or {}).get("need_id"))
    if current is None or {"supplier_id", "need_id"} & set(data):
        firms.require_open_firm(db, merged["supplier_id"])
        if not one(db, "SELECT 1 AS x FROM tdr_need_candidates WHERE need_id=? AND supplier_id=?",
                   (merged["need_id"], merged["supplier_id"])):
            raise crud.Invalid("supplier_id: Teklif veren firma bu ihtiyacın adayı değil; önce firmayı aday olarak ekleyin")
    if merged.get("received_at") and merged.get("valid_until") and str(merged["valid_until"]) < str(merged["received_at"]):
        raise crud.Invalid("valid_until: Geçerlilik sonu alınma tarihinden önce olamaz")
    if "currency" in data or current is None:
        allowed = workflow.policy(db, "sourcing.currencies", list(CURRENCIES)) or list(CURRENCIES)
        currency = str(data.get("currency") or "TRY").strip().upper()
        if currency not in allowed:
            raise crud.Invalid("currency: Para birimi şunlardan biri olmalı: " + ", ".join(allowed)
                               + " (sourcing.currencies)")
        data["currency"] = currency
    if data.get("amount") is not None and data["amount"] < 0:
        raise crud.Invalid("amount: Tutar negatif olamaz")


NEEDS.before_save = _need_rules
CANDIDATES.before_save = _candidate_rules
QUOTES.before_save = _quote_rules


def _selected(db, need_id, extra=""):
    return one(db, f"SELECT COUNT(*) AS n FROM tdr_need_candidates WHERE need_id=? AND selected=1 {extra}",
               (need_id,))["n"]


@workflow.guard("existing_selected")
def existing_selected(db, instance, params, principal=None):
    if _selected(db, instance["subject_id"], "AND origin='existing'") != 1:
        return "Mevcut tedarikçilerden tam olarak bir aday seçilmelidir"


@workflow.guard("min_quotes")
def min_quotes(db, instance, params, principal=None):
    needed = workflow.policy(db, params.get("policy", "sourcing.min_quotes"), 3)
    have = one(db, "SELECT COUNT(DISTINCT supplier_id) AS n FROM tdr_quotes WHERE need_id=?",
               (instance["subject_id"],))["n"]
    if have < needed:
        return f"En az {needed} farklı tedarikçiden teklif gerekli (mevcut: {have})"


@workflow.guard("winner_selected")
def winner_selected(db, instance, params, principal=None):
    winners = rows(db, "SELECT supplier_id FROM tdr_need_candidates WHERE need_id=? AND selected=1",
                   (instance["subject_id"],))
    if len(winners) != 1:
        return "Tam olarak bir kazanan aday seçilmelidir"
    if not one(db, "SELECT id FROM tdr_quotes WHERE need_id=? AND supplier_id=?",
               (instance["subject_id"], winners[0]["supplier_id"])):
        return "Seçilen tedarikçinin teklifi bulunmuyor"


@workflow.guard("four_eyes")
def four_eyes(db, instance, params, principal=None):
    """Onay dört gözle (FRM-AN-41): ihtiyacı açan ve kazananı belirleyen (mevcut tedarikçiyi seçen veya teklifler
    arasından kazananı bildiren) kişi onaylayamaz."""
    me = principal.username if principal else None
    need = one(db, "SELECT requester FROM tdr_needs WHERE id=?", (instance["subject_id"],))
    if need and need["requester"] == me:
        return "İhtiyacı açan kişi onaylayamaz; onayı başka bir yönetici verir (dört göz)"
    decider = one(db, "SELECT actor FROM tdr_workflow_history WHERE instance_id=? AND action IN ('award','select_existing') "
                      "ORDER BY id DESC LIMIT 1", (instance["id"],))
    if decider and decider["actor"] == me:
        return "Kazananı belirleyen kişi onaylayamaz; onayı başka bir yönetici verir (dört göz)"


def create_need(c):
    authz.check(c.principal, NEEDS, "write")
    guard_readonly(NEEDS, c.body)
    need_id = crud.insert(c.db, NEEDS, {**c.body, "requester": c.principal.username}, c.principal)
    instance_id = workflow.start(c.db, FLOW, "needs", need_id, c.principal)
    c.db.execute("UPDATE tdr_needs SET workflow_instance_id=? WHERE id=?", (instance_id, need_id))
    audit.log(c.db, c.principal, "CREATE", "needs", need_id, c.body)
    return 201, {"id": need_id, "state": DEFINITION["initial"]}


def need_context(c):
    authz.check(c.principal, NEEDS, "read")
    need = crud.get(c.db, NEEDS, c.params["id"])
    instance = crud.get(c.db, workflow.INSTANCES, need["workflow_instance_id"])
    need["state"] = instance["state"]
    need["actions"] = workflow.available(c.db, instance)
    need["history"] = workflow.history(c.db, instance["id"])
    need["candidates"] = rows(c.db, """SELECT k.*, s.name AS supplier_name FROM tdr_need_candidates k
        JOIN tdr_suppliers s ON s.id=k.supplier_id WHERE k.need_id=?""", (need["id"],))
    need["quotes"] = rows(c.db, "SELECT * FROM tdr_quotes WHERE need_id=? ORDER BY amount", (need["id"],))
    return need


def need_transition(c):
    authz.check(c.principal, NEEDS, "write")
    need = crud.get(c.db, NEEDS, c.params["id"])
    crud.check_scope(c.db, NEEDS, c.principal, need)
    state = workflow.transition(c.db, need["workflow_instance_id"], c.body["action"], c.principal,
                                c.body.get("comment"))
    audit.log(c.db, c.principal, "TRANSITION", "needs", need["id"], {"action": c.body["action"], "to": state})
    result = {"id": need["id"], "state": state}
    if c.body["action"] == "approve" and state == "completed":
        result["outcome"] = complete_selection(c.db, need, c.principal)
    return result


def complete_selection(db, need, principal):
    """FRM-AN-43 (K-064): onaylanan seçimden sonra kazanan firmada tedarikçi ilişkisi yoksa Aday durumunda açılır;
    ihtiyaçta ürün/hizmet varsa ve aynı birimde açık angajman yoksa Planlandı durumunda angajman açılır. Angajman
    açılamazsa (ör. tedarikçi sona ermiş, ürün pasif) neden yanıtta döner; seçim yine tamamlanır."""
    winner = one(db, """SELECT k.supplier_id, s.code, s.name FROM tdr_need_candidates k JOIN tdr_suppliers s
        ON s.id=k.supplier_id WHERE k.need_id=? AND k.selected=1""", (need["id"],))
    if not winner:
        return {}
    out = {"supplier_id": winner["supplier_id"], "supplier_code": winner["code"], "relation": "existing"}
    if not firms.is_supplier(db, winner["supplier_id"]):
        relation = crud.insert(db, firms.FIRM_RELATIONS, {
            "supplier_id": winner["supplier_id"], "relation": "supplier", "status": "prospect",
            "note": f"{need['code']} kaynak bulma seçimiyle eklendi"}, principal)
        audit.log(db, principal, "CREATE", "firm_relations", relation,
                  {"relation": "supplier", "status": "prospect", "need": need["code"]})
        out["relation"] = "added"
    if not need.get("catalog_item_id"):
        out["engagement_note"] = "İhtiyaçta ürün / hizmet seçili değil; angajmanı elle açın"
        return out
    existing = one(db, """SELECT id, code FROM tdr_engagements WHERE supplier_id=? AND catalog_item_id=? AND org_unit_id=?
        AND status IN ('planned','active','ending')""", (winner["supplier_id"], need["catalog_item_id"],
                                                        need["org_unit_id"]))
    if existing:
        out.update(engagement_id=existing["id"], engagement_code=existing["code"], engagement="existing")
        return out
    payload = {"supplier_id": winner["supplier_id"], "catalog_item_id": need["catalog_item_id"],
               "org_unit_id": need["org_unit_id"], "status": "planned",
               "description": f"{need['code']} kaynak bulma seçiminden açıldı: {need['title']}"}
    try:
        with db.savepoint():
            engagement = crud.insert(db, RESOURCES["engagements"], payload, principal)
            audit.log(db, principal, "CREATE", "engagements", engagement, {**payload, "need": need["code"]})
    except crud.Invalid as exc:
        out["engagement_note"] = f"Angajman açılamadı: {exc}"
        return out
    out.update(engagement_id=engagement, engagement="added",
               engagement_code=one(db, "SELECT code FROM tdr_engagements WHERE id=?", (engagement,))["code"])
    return out


def register(app):
    app.route("POST", API + "/needs", create_need)
    app.route("GET", API + "/needs/{id}/context", need_context)
    app.route("POST", API + "/needs/{id}/transition", need_transition)


def seed(db):
    db.execute("INSERT INTO tdr_workflow_definitions (code, name, version, definition_json) "
               "VALUES (?,?,1,?) ON CONFLICT DO NOTHING", (FLOW, "Kaynak Bulma (varsayılan)", json.dumps(DEFINITION, ensure_ascii=False)))
    for stored in rows(db, "SELECT id, definition_json FROM tdr_workflow_definitions WHERE code=?", (FLOW,)):
        spec = json.loads(stored["definition_json"])     # FRM-AN-41: her sürümün onay geçişinde dört göz koruması
        approve = [t for t in spec.get("transitions", []) if t.get("action") == "approve"]
        if any("four_eyes" not in t.get("guards", []) for t in approve):
            for t in approve:
                t["guards"] = [*t.get("guards", []), *(["four_eyes"] if "four_eyes" not in t.get("guards", []) else [])]
            db.execute("UPDATE tdr_workflow_definitions SET definition_json=? WHERE id=?",
                       (json.dumps(spec, ensure_ascii=False), stored["id"]))
    db.execute("INSERT INTO tdr_policies (code, value_json, description) VALUES (?,?,?) ON CONFLICT DO NOTHING",
               ("sourcing.min_quotes", "3", "Mevcut tedarikçi seçilmediğinde alınması gereken en az teklif sayısı"))
    db.execute("INSERT INTO tdr_policies (code, value_json, description) VALUES (?,?,?) ON CONFLICT DO NOTHING",
               ("sourcing.currencies", json.dumps(list(CURRENCIES)), "Teklifte kabul edilen para birimleri (ISO 4217 "
                "kodları; FRM-AN-42)"))
