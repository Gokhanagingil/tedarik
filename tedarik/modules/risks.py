"""Tedarikçi riskleri. Model ve kurallar KS GRC ile aynıdır (control@7720f4b, risk_management.py).

- Risk ifadesi: neden (cause), olay (risk_event), iş etkisi (consequence); olasılık ve etki 1-5, iştah 1-25.
- Değerlendirme riskin o anki anlık görüntüsünü saklar; içsel = olasılık × etki;
  katkı düşük %20, orta %40, yüksek %60, kısmen etkili önlem yarısı, toplam en çok %100;
  artık = içsel × (1 − katkı).
- Kabul ve kapanış güncel değerlendirme ve karar gerekçesi ister; karar ayrı, değiştirilemez kayıttır.
  Değerlendirmeden sonra risk veya iştah değiştiyse yeniden değerlendirme gerekir.
- İştah üstü kabulü, değerlendirmeyi yapandan farklı bir Yönetici ayrı istisna gerekçesiyle onaylar; iştah üstü
  riskin kapanışı da farklı Yönetici ve kapanış nedeni ister (K-047). İştah eşiğini yalnızca Yönetici değiştirir.
- Kabul edilmiş veya kapalı risk değiştirilmeden önce yalnızca gerekçeyle yeniden açılır; yeniden açılan
  risk için yeni değerlendirme gerekir. Açık faaliyeti olan risk kapatılamaz.

Tek risk kaydı (K-015): kurumsal ve tedarikçi riskleri aynı kayıttadır; tedarikçi ve angajman bağı isteğe
bağlıdır. Tablo ve uç nokta adı (`supplier_risks`) MCP sözleşmesi bozulmasın diye korunur. Risk kataloğu
(KS GRC `risk_catalog`) yeniden kullanılabilir senaryolardır; katalogdan açılan risk `catalog_id` taşır.
Azaltıcı önlem bir GRC kontrolüne dayanıyorsa `control_ref` alanına kontrol kodu yazılır; grc modülü açıksa
riskin bağlı kontrolleri ve son test sonuçları risk bağlamında görünür.
"""
import json
from datetime import date, timedelta
from decimal import Decimal

from .. import audit, auth as authz, crud
from ..db import one, rows, utcnow
from ..http import API, guard_readonly
from ..schema import Resource, fk
from .core import POLICY_EFFECTS, POLICY_RULES, default_company, engagement_or_supplier, policy, via

M = "risks"
WEIGHTS = {"low": Decimal("0.2"), "medium": Decimal("0.4"), "high": Decimal("0.6")}
TERMINAL = ("accepted", "closed")
DECISION_INPUT = {"assessment_id", "decision_rationale", "exception_rationale", "closure_reason"}
CLOSURE_REASONS = ("eliminated", "activity_ended", "transferred", "merged")
STATEMENT = ("owner", "cause", "risk_event", "consequence")
SNAPSHOT = ("code", "title", "supplier_id", "engagement_id", "entity_name", "company_id", "process_id", "owner", "cause", "risk_event", "consequence",
            "likelihood", "impact", "review_date", "response_strategy", "treatment")
COMPARED = ("supplier_id", "engagement_id", "cause", "risk_event", "consequence", "likelihood", "impact", "owner",
            "company_id")
CATEGORIES = ("strategic", "operational", "financial", "compliance", "legal", "technology", "security", "privacy",
              "continuity", "supplier", "concentration", "performance", "exit", "people", "reputation")
IMPACT_AREAS = ("financial", "operational", "customer", "reputational", "legal", "information", "people")
LEVELS = {"low": 4, "medium": 9, "high": 15, "critical": 25}        # varsayılan üst sınırlar; politika değiştirir
MAX_MITIGATION_PCT = 80          # toplam önlem katkısının varsayılan üst sınırı (%); `risk.max_mitigation_pct` değiştirir
TEXT_LIMIT = 5000
SYSTEM = authz.Principal("system", "ADMIN", "system", "Sistem")

CATALOG = Resource("risk_catalog", "Risk Kataloğu", {
    "code": "TEXT NOT NULL UNIQUE", "title": "TEXT NOT NULL", "category": "TEXT NOT NULL",
    "cause": "TEXT NOT NULL", "risk_event": "TEXT NOT NULL", "consequence": "TEXT NOT NULL",
    "likelihood": "INTEGER NOT NULL DEFAULT 3", "impact": "INTEGER NOT NULL DEFAULT 3", "description": "TEXT",
    "active": "INTEGER NOT NULL DEFAULT 1", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, write="manage", search=("code", "title"), code_prefix="RKT",
    enums={"category": CATEGORIES})

RISKS = Resource("supplier_risks", "Risk Kaydı", {
    "code": "TEXT NOT NULL UNIQUE", "title": "TEXT NOT NULL", "supplier_id": fk("suppliers", False),
    "engagement_id": fk("engagements", False), "category": "TEXT NOT NULL", "description": "TEXT",
    "cause": "TEXT", "risk_event": "TEXT", "consequence": "TEXT",
    "likelihood": "INTEGER NOT NULL DEFAULT 3", "impact": "INTEGER NOT NULL DEFAULT 3",
    "owner": "TEXT NOT NULL", "appetite": "INTEGER NOT NULL DEFAULT 9", "status": "TEXT NOT NULL DEFAULT 'open'",
    "response_strategy": "TEXT", "treatment": "TEXT", "review_date": "DATE", "control_risk_ref": "TEXT",
    "origin_ref": "TEXT", "catalog_id": fk("risk_catalog", False), "entity_name": "TEXT",
    "company_id": fk("companies", False), "org_unit_id": fk("org_units", False), "process_id": fk("processes", False),
    "risk_type": "TEXT NOT NULL DEFAULT 'threat'", "source": "TEXT NOT NULL DEFAULT 'manual'", "impact_area": "TEXT",
    "target_likelihood": "INTEGER", "target_impact": "INTEGER", "consulted": "TEXT",
    "inherent_score": "INTEGER", "residual_score": "REAL", "risk_level": "TEXT", "last_assessed_at": "TIMESTAMP",
    "needs_reassessment": "INTEGER NOT NULL DEFAULT 0", "ale": "DECIMAL", "quantified_at": "TIMESTAMP",
    "closed_at": "TIMESTAMP", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, write="write", api=("list", "get", "create"), search=("code", "title"), machine="r", code_prefix="RSK",
    readonly=("origin_ref", "source", "inherent_score", "residual_score", "risk_level", "last_assessed_at",
              "needs_reassessment", "ale", "quantified_at", "closed_at"),
    indexes=(("company_id", "status"),),
    enums={"category": CATEGORIES, "status": ("open", "in_treatment", "accepted", "closed"),
           "response_strategy": ("mitigate", "avoid", "transfer", "accept", "exploit"),
           "risk_type": ("threat", "opportunity"), "impact_area": IMPACT_AREAS,
           "source": ("manual", "supplier", "survey", "cmdb_rule", "data_asset", "exception", "dpia"),
           "risk_level": tuple(LEVELS)})

ASSESSMENTS = Resource("risk_assessments", "Risk Değerlendirmeleri", {
    "risk_id": fk("supplier_risks"), "assessed_at": "TIMESTAMP NOT NULL", "assessor": "TEXT NOT NULL",
    "rationale": "TEXT NOT NULL", "inherent": "INTEGER NOT NULL", "mitigation_pct": "REAL NOT NULL",
    "residual": "REAL NOT NULL", "appetite": "INTEGER NOT NULL", "snapshot": "TEXT NOT NULL",
    "cycle_id": fk("risk_cycles", False)},
    module=M, write="write", api=("list", "get"), search=(), machine="r", immutable=True)

DECISIONS = Resource("risk_decisions", "Risk Kararları", {
    "risk_id": fk("supplier_risks"), "assessment_id": fk("risk_assessments", False),
    "from_status": "TEXT NOT NULL", "to_status": "TEXT NOT NULL", "actor": "TEXT NOT NULL",
    "actor_role": "TEXT NOT NULL", "decided_at": "TIMESTAMP NOT NULL", "rationale": "TEXT NOT NULL",
    "exception_rationale": "TEXT", "residual": "REAL", "appetite": "INTEGER", "review_date": "DATE",
    "closure_reason": "TEXT"},
    module=M, write="admin", api=("list", "get"), search=(), immutable=True,
    enums={"closure_reason": CLOSURE_REASONS})

ACTIONS = Resource("risk_actions", "Risk İşleme Faaliyetleri", {
    "code": "TEXT NOT NULL UNIQUE", "risk_id": fk("supplier_risks"), "title": "TEXT NOT NULL",
    "description": "TEXT", "owner": "TEXT NOT NULL", "due_date": "DATE NOT NULL",
    "priority": "TEXT NOT NULL DEFAULT 'medium'", "status": "TEXT NOT NULL DEFAULT 'open'",
    "resolution": "TEXT", "closed_at": "TIMESTAMP", "created_at": "TIMESTAMP NOT NULL"},
    module=M, write="write", search=("code", "title"), readonly=("closed_at",), code_prefix="RIF",
    enums={"priority": ("low", "medium", "high", "critical"),
           "status": ("open", "in_progress", "validation", "completed", "cancelled")})

CRITERIA = Resource("risk_criteria", "Risk Kriterleri", {
    "dimension": "TEXT NOT NULL", "level": "INTEGER NOT NULL", "label": "TEXT NOT NULL", "description": "TEXT",
    "frequency": "TEXT", "financial": "TEXT", "operational": "TEXT", "reputational": "TEXT", "legal": "TEXT"},
    module=M, write="admin", unique=(("dimension", "level"),), search=("label", "description"),
    enums={"dimension": ("likelihood", "impact")})         # ISO 31000 6.3.4: risk kriterleri

APPETITES = Resource("risk_appetites", "Risk İştahı", {
    "code": "TEXT NOT NULL UNIQUE", "category": "TEXT NOT NULL UNIQUE", "appetite": "INTEGER NOT NULL",
    "tolerance": "INTEGER NOT NULL", "statement": "TEXT NOT NULL", "approved_by": "TEXT", "approved_on": "DATE",
    "review_date": "DATE", "active": "INTEGER NOT NULL DEFAULT 1"},
    module=M, write="admin", code_prefix="RIS", search=("code", "statement"), enums={"category": CATEGORIES})

CYCLES = Resource("risk_cycles", "Risk Değerlendirme Dönemleri", {
    "code": "TEXT NOT NULL UNIQUE", "name": "TEXT NOT NULL", "company_id": fk("companies", False),
    "period_start": "DATE NOT NULL", "period_end": "DATE NOT NULL", "status": "TEXT NOT NULL DEFAULT 'planned'",
    "owner": "TEXT", "scope": "TEXT", "description": "TEXT", "created_at": "TIMESTAMP NOT NULL"},
    module=M, write="manage", code_prefix="RDD", code_yearly=True, search=("code", "name"),
    enums={"status": ("planned", "open", "closed")})

KRIS = Resource("kris", "Anahtar Risk Göstergeleri", {
    "code": "TEXT NOT NULL UNIQUE", "risk_id": fk("supplier_risks"), "name": "TEXT NOT NULL", "unit": "TEXT",
    "direction": "TEXT NOT NULL DEFAULT 'higher_worse'", "threshold_amber": "REAL NOT NULL",
    "threshold_red": "REAL NOT NULL", "frequency": "TEXT NOT NULL DEFAULT 'monthly'", "owner": "TEXT",
    "description": "TEXT", "last_value": "REAL", "last_status": "TEXT", "last_measured_at": "DATE",
    "active": "INTEGER NOT NULL DEFAULT 1"},
    module=M, write="write", code_prefix="KRI", search=("code", "name"), machine="r",
    readonly=("last_value", "last_status", "last_measured_at"),
    enums={"direction": ("higher_worse", "lower_worse"), "frequency": ("weekly", "monthly", "quarterly"),
           "last_status": ("green", "amber", "red")})

KRI_VALUES = Resource("kri_values", "KRİ Ölçümleri", {
    "kri_id": fk("kris"), "period": "DATE NOT NULL", "value": "REAL NOT NULL", "status": "TEXT NOT NULL",
    "note": "TEXT", "source": "TEXT NOT NULL DEFAULT 'manual'", "recorded_by": "TEXT NOT NULL",
    "recorded_at": "TIMESTAMP NOT NULL"},
    module=M, write="write", api=("list", "get", "create"), search=(), machine="rw", immutable=True,
    unique=(("kri_id", "period"),), readonly=("status", "recorded_by", "recorded_at"),
    enums={"status": ("green", "amber", "red"), "source": ("manual", "mcp")})

# PRF-AN-32 (K-065): anket sinyali yeni risk açmadan var olan açık riske kanıt olarak bağlanır. Bağlantı değişmez
# kayıttır; yalnızca anket sonuç ekranındaki "Mevcut riske bağla" işlemi yazar (surveys.link_signal).
SIGNAL_LINKS = Resource("risk_signal_links", "Riske Bağlanan Sinyaller", {
    "risk_id": fk("supplier_risks"), "origin_ref": "TEXT NOT NULL", "source": "TEXT NOT NULL DEFAULT 'survey'",
    "campaign_id": "INTEGER", "summary": "TEXT NOT NULL", "linked_by": "TEXT NOT NULL",
    "linked_at": "TIMESTAMP NOT NULL"},
    module=M, write="write", api=("list", "get"), search=("origin_ref", "summary"), immutable=True,
    unique=(("risk_id", "origin_ref"),), readonly=("linked_by", "linked_at"), enums={"source": ("survey",)})


def _text(value, message):
    if not isinstance(value, str) or not value.strip() or len(value) > TEXT_LIMIT:
        raise crud.Invalid(message)
    return value.strip()


def _ensure_statement(risk):
    if any(not isinstance(risk.get(k), str) or not risk[k].strip() for k in STATEMENT):
        raise crud.Invalid("Risk sahibi, neden, olay ve etki gerekli")


def level_of(db, score):
    """Puanın risk seviyesi (ISO 31000 risk kriterleri; eşikler `risk.levels` politikasında)."""
    if score is None:
        return None
    bounds = policy(db, "risk.levels", LEVELS)
    for name in ("low", "medium", "high", "critical"):
        if score <= bounds.get(name, LEVELS[name]):
            return name
    return "critical"


def above_appetite_sql(alias=""):
    """"İştah üstü"nün tek tanımı (RSK-AN-53, K-060): açık veya işlemdeki riskin artık riski (son değerlendirme)
    güncel iştah eşiğini aşar. Kabul edilmiş risk sayılmaz (kabul kararı verilmiştir). Pano, Risk Panosu, sağlık
    kontrolü ve risk ekranı bu tanımı kullanır."""
    a = f"{alias}." if alias else ""
    return f"{a}status IN ('open','in_treatment') AND {a}residual_score IS NOT NULL AND {a}residual_score > {a}appetite"


def unassessed_sql(alias=""):
    """Değerlendirilmemiş: açık veya işlemdeki riskin artık riski hiç hesaplanmamış (RSK-AN-53)."""
    a = f"{alias}." if alias else ""
    return f"{a}status IN ('open','in_treatment') AND {a}residual_score IS NULL"


def is_above_appetite(risk):
    return risk["status"] in ("open", "in_treatment") and risk["residual_score"] is not None \
        and float(risk["residual_score"]) > float(risk["appetite"])


def is_unassessed(risk):
    return risk["status"] in ("open", "in_treatment") and risk["residual_score"] is None


def overview_filter(query, alias="r"):
    """Risk Panosu süzgeci (şirket, kategori, birim); panonun her göstergesine riskin alanlarından uygulanır
    (RSK-AN-52, K-060)."""
    where, params = [], []
    for key in ("company_id", "category", "org_unit_id"):
        value = query.get(key)
        if not value:
            continue
        if key.endswith("_id"):
            if not str(value).isdigit():
                raise crud.Invalid(f"{key}: sayı olmalı")
            value = int(value)
        where.append(f"{alias}.{key}=?")
        params.append(value)
    return where, params


def derived_appetite(db, category):
    """Kategorinin etkin iştah beyanındaki eşik; beyan yoksa `risk.default_appetite` (RSK-İK-07)."""
    row = one(db, "SELECT appetite FROM tdr_risk_appetites WHERE category=? AND active=1", (category,))
    return row["appetite"] if row else int(policy(db, "risk.default_appetite", 9))


def _risk_fields(db, data, current, principal):
    merged = {**(current or {}), **data}
    if not merged.get("company_id"):
        company = default_company(db)
        if company is None:
            raise crud.Invalid("Şirket seçin (riskin ait olduğu kendi şirketimiz veya müşteri)")
        data["company_id"] = merged["company_id"] = company
    if current is None:
        derived = derived_appetite(db, merged.get("category"))
        if merged.get("appetite") is None:
            data["appetite"] = merged["appetite"] = derived
        elif principal is not None and principal.role != "ADMIN" and merged["appetite"] != derived:
            raise crud.Forbidden(f"Risk iştahı eşiği kategorinin iştah beyanından gelir ({derived}); farklı eşiği "
                                 "yalnızca Yönetici girer")
    else:
        explicit = "appetite" in data and data["appetite"] != current["appetite"]
        if explicit and principal is not None and principal.role != "ADMIN":
            raise crud.Forbidden("Risk iştahı eşiğini yalnızca Yönetici değiştirir (RSK-AN-23)")
        if "category" in data and data["category"] != current["category"] and not explicit:
            # RSK-AN-03: kategori değişince eşik yeni kategorinin beyanından gelir (Yönetici aynı istekte farklı eşik
            # verirse onunki geçerlidir); değerlendirilmiş risk yeniden değerlendirilmeli işaretlenir (_risk_scores)
            data["appetite"] = merged["appetite"] = derived_appetite(db, data["category"])
    for field in ("target_likelihood", "target_impact"):
        value = merged.get(field)
        if value is not None and (type(value) is not int or not 1 <= value <= 5):
            raise crud.Invalid("Hedef olasılık ve etki 1–5 arasında olmalı")
    if merged.get("target_likelihood") and merged.get("target_impact") and \
            merged["target_likelihood"] * merged["target_impact"] > merged.get("likelihood", 3) * merged.get("impact", 3):
        raise crud.Invalid("Hedef risk, içsel riskten yüksek olamaz")
    if merged.get("response_strategy") == "exploit" and merged.get("risk_type") != "opportunity":
        raise crud.Invalid("'Fırsatı değerlendir' yanıtı yalnızca fırsat türündeki risklerde seçilir")
    if current is None:
        data["source"] = ("survey" if merged.get("origin_ref", "") and str(merged["origin_ref"]).startswith("survey")
                          else "cmdb_rule" if str(merged.get("origin_ref") or "").startswith("cmdb:")
                          else "exception" if str(merged.get("origin_ref") or "").startswith("exception:")
                          else "data_asset" if str(merged.get("origin_ref") or "").startswith("data_table:")
                          else "dpia" if str(merged.get("origin_ref") or "").startswith("dpia:")      # K-072
                          else "supplier" if merged.get("supplier_id") else "manual")
    if type(merged.get("appetite")) is not int or not 1 <= merged["appetite"] <= 25:
        raise crud.Invalid("Risk iştahı eşiği 1–25 aralığında tamsayı olmalı")
    for field in ("likelihood", "impact"):
        value = merged.get(field, 3)
        if type(value) is not int or not 1 <= value <= 5:
            raise crud.Invalid("Olasılık ve etki 1–5 arasında olmalı")
    if merged.get("review_date"):
        try:
            if date.fromisoformat(merged["review_date"]).isoformat() != merged["review_date"]:
                raise ValueError
        except (TypeError, ValueError):
            raise crud.Invalid("Gözden geçirme tarihi YYYY-AA-GG olmalı") from None
    if merged.get("engagement_id") and not merged.get("supplier_id"):
        engagement = one(db, "SELECT supplier_id FROM tdr_engagements WHERE id=?", (merged["engagement_id"],))
        if engagement:
            data["supplier_id"] = engagement["supplier_id"]
    if not merged.get("supplier_id") and not (merged.get("entity_name") or "").strip():
        raise crud.Invalid("Tedarikçi seçin ya da etkilenen varlık / hizmeti yazın")
    if current is None:
        if merged.get("status", "open") in TERMINAL:
            raise crud.Invalid("Kabul veya kapanış için kayıtlı değerlendirme ve karar gerekli")
        if any(merged.get(k) for k in ("cause", "risk_event", "consequence")):
            _ensure_statement(merged)


def _risk_scores(db, data, current, principal):
    _risk_fields(db, data, current, principal)
    merged = {**(current or {}), **data}
    data["inherent_score"] = merged.get("likelihood", 3) * merged.get("impact", 3)
    residual = merged.get("residual_score")
    data["risk_level"] = level_of(db, residual if residual is not None else data["inherent_score"])
    # RSK-AN-19: değerlendirilmiş riskte olasılık/etki değişirse seviye eski artık puana dayanır; risk yeni
    # değerlendirme kaydedilene kadar "yeniden değerlendirilmeli" işaretlenir
    # RSK-AN-03: iştah eşiği değişince de (kategori değişikliği, beyanın uygulanması) iştah karşılaştırması eskir
    if current is not None and residual is not None and \
            any(k in data and int(data[k]) != int(current[k]) for k in ("likelihood", "impact", "appetite")):
        data["needs_reassessment"] = 1
    if current is not None and "status" in data and data["status"] != current["status"]:
        data["closed_at"] = utcnow() if data["status"] == "closed" else None


def origin_risk(db, ref):
    """Köken başvurusunun (anket sinyali, CMDB kuralı) en güncel riski. Kapatılmış riskin sinyali yeniden oluşunca
    açılan risk `ref#2`, `ref#3` ... başvurusunu taşır (RSK-AN-13)."""
    return one(db, "SELECT * FROM tdr_supplier_risks WHERE origin_ref=? OR substr(origin_ref, 1, ?)=? "
                   "ORDER BY id DESC LIMIT 1", (ref, len(ref) + 1, ref + "#"))


def recurrence_ref(db, ref):
    """Aynı köken için açılacak yeni riskin başvurusu: ilk risk `ref`, sonrakiler `ref#n`."""
    count = one(db, "SELECT COUNT(*) AS n FROM tdr_supplier_risks WHERE origin_ref=? OR substr(origin_ref, 1, ?)=?",
                (ref, len(ref) + 1, ref + "#"))["n"]
    return f"{ref}#{count + 1}" if count else ref


def base_ref(ref):
    return str(ref or "").split("#", 1)[0]


def signal_recurred(db, closed, new_id, principal, why):
    """Kapatılmış riskin sinyali yeniden oluştu ve yeni risk açıldı: iz ve eski riskin sahibine bildirim."""
    from .. import notify
    new = one(db, "SELECT id, code, title FROM tdr_supplier_risks WHERE id=?", (new_id,))
    audit.log(db, principal, "RECUR", RISKS.name, closed["id"], {"yeni_risk": new["code"], "neden": why})
    notify.enqueue(db, "risk.signal_recurred", f"Kapatılmış riskin sinyali yeniden oluştu: {closed['code']}",
                   f"{closed['code']} ({closed['title']}) kapatılmıştı. {why}\n\nYeni risk açıldı: {new['code']} "
                   f"({new['title']}). Yeni riski değerlendirin; kapanış kararınızı gözden geçirin.",
                   users=[closed["owner"]], link=f"#/r/supplier_risks/{new_id}", object_type="supplier_risks",
                   object_id=new_id, dedupe=f"risk.signal_recurred:{new_id}")


RISKS.before_save = _risk_scores
SERVER_FIELDS = set(RISKS.readonly) | {"status", "updated_at"}


def latest(db, risk_id):
    """En son tarihli değerlendirme (aynı anda yazılanlarda son kayıt)."""
    return one(db, "SELECT * FROM tdr_risk_assessments WHERE risk_id=? ORDER BY assessed_at DESC, id DESC LIMIT 1",
               (risk_id,))


def _changed(current, proposal):
    """Kişinin değiştirdiği alanlar. Sunucunun hesapladığı alanlar (seviye, puan, işaretler) sayılmaz: `risk.levels`
    değişince yeniden hesaplanan seviye kararlı riski kilitlemez (RSK-AN-21)."""
    return [k for k, v in current.items() if k not in SERVER_FIELDS and proposal.get(k) != v]


def decide(db, current, proposal, details, principal):
    """KS GRC risk_management.decision() kurallarının karşılığı. Karar kaydı gerekiyorsa yazar."""
    old, status = current["status"], proposal.get("status", current["status"])
    for field in STATEMENT:
        if isinstance(current.get(field), str) and current[field].strip() and (
                not isinstance(proposal.get(field), str) or not proposal[field].strip()):
            raise crud.Invalid("Mevcut risk sahibi veya risk ifadesi boş bırakılamaz")
    if old == status or (old not in TERMINAL and status not in TERMINAL):
        if details:
            raise crud.Invalid("Karar alanları yalnızca kabul, kapanış veya yeniden açma işleminde kullanılabilir")
        if old in TERMINAL and _changed(current, proposal):
            raise crud.Conflict("Karar verilmiş riski değiştirmeden önce yeniden açın")
        return None
    reopening = old in TERMINAL
    if reopening and (status != "open" or _changed(current, proposal)):
        raise crud.Invalid("Önce yalnızca risk durumunu Açık olarak değiştirin")
    rationale = _text(details.get("decision_rationale"), "Karar gerekçesi gerekli (en fazla 5.000 karakter)")
    last = latest(db, current["id"])
    exception = details.get("exception_rationale")
    if reopening:
        if set(details) != {"decision_rationale"}:
            raise crud.Invalid("Yeniden açma için yalnızca karar gerekçesi girin")
    else:
        _ensure_statement(proposal)
        if not last:
            raise crud.Conflict("Önce artık risk değerlendirmesi kaydedilmeli")
        if type(details.get("assessment_id")) is not int or details["assessment_id"] != last["id"]:
            raise crud.Conflict("Karar için güncel değerlendirmeyi seçin")
        prior = one(db, "SELECT assessment_id FROM tdr_risk_decisions WHERE risk_id=? AND to_status='open' "
                        "ORDER BY id DESC LIMIT 1", (current["id"],))
        if prior and prior["assessment_id"] == last["id"]:
            raise crud.Conflict("Yeniden açılan risk için yeni değerlendirme gerekli")
        snapshot = json.loads(last["snapshot"])
        if any(k in snapshot and proposal.get(k) != snapshot.get(k) for k in COMPARED) \
                or last["appetite"] != proposal.get("appetite"):      # eski anlık görüntüde olmayan alan karşılaştırılmaz
            raise crud.Conflict("Risk değişti. Kabul veya kapanıştan önce yeniden değerlendirin")
        if status == "accepted" and (proposal.get("response_strategy") != "accept" or not proposal.get("review_date")
                                     or proposal["review_date"] < date.today().isoformat()):
            raise crud.Invalid("Kabul stratejisini ve geçerli bir gözden geçirme tarihini seçin")
        if status == "closed" and one(db, "SELECT 1 AS x FROM tdr_risk_actions WHERE risk_id=? "
                                          "AND status NOT IN ('completed','cancelled')", (current["id"],)):
            raise crud.Conflict("Açık işleme faaliyeti olan risk kapatılamaz")
        above = last["residual"] > last["appetite"]
        same_person = principal.username == last["assessor"] and principal.auth_type != "dev"
        if status == "accepted" and above:
            if principal.role != "ADMIN" or same_person:
                raise crud.Forbidden("Risk iştahı istisnasını değerlendirmeyi yapandan farklı bir yönetici onaylamalı")
            exception = _text(exception, "Risk iştahının aşılması için ayrı istisna gerekçesi gerekli")
        elif exception:
            raise crud.Invalid("İstisna yalnızca iştah üzerindeki riskin kabulünde kullanılabilir")
        closure = details.get("closure_reason") or None
        if closure is not None and (status != "closed" or closure not in CLOSURE_REASONS):
            raise crud.Invalid("Kapanış nedeni yalnızca kapanışta ve listeden seçilir")
        if status == "closed" and above:                  # iştah üstü risk sessizce kapatılamaz (RSK-AN-22)
            if principal.role != "ADMIN" or same_person:
                raise crud.Forbidden("İştah üstündeki riskin kapanışını değerlendirmeyi yapandan farklı bir yönetici "
                                     "onaylamalı")
            if closure is None:
                raise crud.Invalid("İştah üstündeki riskin kapanış nedenini seçin (ortadan kalktı, faaliyet sona erdi, "
                                   "devredildi, birleştirildi)")
    return db.execute(
        "INSERT INTO tdr_risk_decisions (risk_id, assessment_id, from_status, to_status, actor, actor_role, "
        "decided_at, rationale, exception_rationale, residual, appetite, review_date, closure_reason) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (current["id"], last["id"] if last else None, old, status, principal.username,
         principal.role, utcnow(), rationale, exception or None, last["residual"] if last else None,
         last["appetite"] if last else None, proposal.get("review_date"),
         None if reopening else details.get("closure_reason") or None)).lastrowid


def update_risk(c):
    authz.check(c.principal, RISKS, "write")
    body = dict(c.body)
    details = {k: body.pop(k) for k in DECISION_INPUT if k in body}
    guard_readonly(RISKS, body)
    if not body:
        raise crud.Invalid("Güncellenecek alan yok")
    current = crud.get(c.db, RISKS, c.params["id"])
    crud.check_scope(c.db, RISKS, c.principal, current)
    cleaned = crud.clean(body)
    crud.validate(RISKS, cleaned, partial=True)
    _risk_scores(c.db, cleaned, current, c.principal)
    decision_id = decide(c.db, current, {**current, **cleaned}, details, c.principal)
    record = crud.update(c.db, RISKS, current["id"], {**body, **{k: cleaned[k] for k in
                                                         ("company_id", "inherent_score", "risk_level") if k in cleaned}},
                         c.principal)
    audit.log(c.db, c.principal, "UPDATE", RISKS.name, current["id"], body)
    if decision_id:
        audit.log(c.db, c.principal, "DECIDE", RISKS.name, current["id"],
                  {"to_status": record["status"], "decision_id": decision_id})
    return record


def max_mitigation(db):
    """Toplam önlem katkısının üst sınırı (0-1): artık risk önlem beyanıyla sıfırlanamaz (RSK-AN-15)."""
    return Decimal(int(policy(db, "risk.max_mitigation_pct", MAX_MITIGATION_PCT))) / 100


def _control_of(db, item):
    """Önlemin dayandığı kontrol (kimlik veya kod) ve son test sonucu; bulunamazsa 400."""
    cid, ref = item.get("control_id"), item.get("control_ref")
    if cid is not None and type(cid) is not int:
        raise crud.Invalid("Önlemin kontrolü kontrol kimliği (sayı) olmalı")
    if cid is None and not str(ref or "").strip():
        return None
    control = one(db, "SELECT id, code, name, active FROM tdr_controls WHERE " + ("id=?" if cid is not None else "code=?"),
                  (cid if cid is not None else str(ref).strip(),))
    if not control:
        raise crud.Invalid(f"Önlemin dayandığı kontrol bulunamadı: {cid if cid is not None else ref}")
    last = one(db, "SELECT status, executed_at FROM tdr_executions WHERE control_id=? ORDER BY executed_at DESC, id DESC "
                   "LIMIT 1", (control["id"],))
    return {**control, "last_status": last["status"] if last else None, "last_executed_at": last["executed_at"] if last else None}


def contribution(mitigations, db=None, app=None):
    """Azaltıcı önlemlerin toplam katkısı (0-1). Kısmen etkili önlem ağırlığının yarısını verir.

    `db` verilirse toplam `risk.max_mitigation_pct` ile sınırlanır (varsayılan %80). Uyum modülü açıkken (`app`)
    önlem bir kontrole dayanabilir (`control_id` veya `control_ref` kodu): kontrol bulunmalıdır; pasif ya da son
    testi başarısız kontrolün katkısı sayılmaz ve önlem gerekçesiyle işaretlenir (RSK-AN-15). Dönüş: (katkı, öğeler).
    """
    if not isinstance(mitigations, list) or len(mitigations) > 50:
        raise crud.Invalid("mitigations en fazla 50 öğelik liste olmalı")
    grc = db is not None and app is not None and app.enabled("grc")
    total, items = Decimal(0), []
    for item in mitigations:
        if not isinstance(item, dict) or item.get("weight") not in WEIGHTS:
            raise crud.Invalid("Her önlem için weight: low | medium | high")
        effectiveness = item.get("effectiveness", "effective")
        if effectiveness not in ("effective", "partial"):
            raise crud.Invalid("effectiveness: effective | partial")
        value = WEIGHTS[item["weight"]] * (Decimal("0.5") if effectiveness == "partial" else 1)
        control, excluded = _control_of(db, item) if grc else None, None
        if control and not control["active"]:
            excluded = "Kontrol pasif; katkı sayılmadı"
        elif control and control["last_status"] == "fail":
            excluded = "Kontrolün son testi başarısız; katkı sayılmadı"
        if excluded:
            value = Decimal(0)
        total += value
        entry = {"title": str(item.get("title") or "")[:300], "weight": item["weight"], "effectiveness": effectiveness,
                 "control_ref": control["code"] if control else item.get("control_ref"), "contribution": float(value)}
        if control:
            entry.update(control_id=control["id"], control_last_status=control["last_status"],
                         control_last_executed_at=str(control["last_executed_at"] or "") or None)
        if excluded:
            entry["excluded"] = excluded
        items.append(entry)
    return min(total, max_mitigation(db) if db is not None else Decimal(1)), items


def assess(c):
    authz.check(c.principal, ASSESSMENTS, "write")
    risk = crud.get(c.db, RISKS, c.params["id"])
    crud.check_scope(c.db, RISKS, c.principal, risk)
    if risk["status"] in TERMINAL:
        raise crud.Conflict("Yeni değerlendirme için riski yeniden açın")
    if not risk.get("review_date") or not all(risk.get(k) for k in STATEMENT):
        raise crud.Invalid("Önce risk sahibini, neden, olay ve etkiyi ve gözden geçirme tarihini kaydedin")
    rationale = _text(c.body.get("rationale"), "Bir değerlendirme gerekçesi girin (en fazla 5.000 karakter)")
    total, credits = contribution(c.body.get("mitigations", []), c.db, c.app)
    inherent = risk["likelihood"] * risk["impact"]
    residual = float(inherent * (1 - total))
    record_id = record_assessment(c.db, risk, c.principal.username, rationale, total, credits, utcnow())
    claimed = sum(Decimal(str(m["contribution"])) for m in credits)
    cap = max_mitigation(c.db)
    audit.log(c.db, c.principal, "ASSESS", RISKS.name, risk["id"], {"inherent": inherent, "residual": residual})
    return 201, {"id": record_id, "inherent": inherent, "residual": residual, "mitigation_pct": float(total * 100),
                 "max_mitigation_pct": float(cap * 100), "capped": claimed > cap,
                 "excluded": [m for m in credits if m.get("excluded")], "above_appetite": residual > risk["appetite"]}


def record_assessment(db, risk, assessor, rationale, total, credits, assessed_at):
    """Değerlendirmeyi yazar (değiştirilemez), açık değerlendirme dönemine bağlar, riskin özet puanlarını günceller."""
    inherent = risk["likelihood"] * risk["impact"]
    residual = float(inherent * (1 - total))
    snapshot = {k: risk.get(k) for k in SNAPSHOT}
    snapshot.update({"method": "weighted-v1", "mitigations": credits})
    day = str(assessed_at)[:10]
    # şirkete özgü dönem genelden önce; boş değerin sıralaması motora göre değiştiği için koşulla (RSK-AN-17)
    cycle = one(db, "SELECT id FROM tdr_risk_cycles WHERE status='open' AND period_start<=? AND period_end>=? AND "
                    "(company_id IS NULL OR company_id=?) ORDER BY CASE WHEN company_id IS NULL THEN 1 ELSE 0 END, "
                    "id DESC LIMIT 1", (day, day, risk.get("company_id")))
    record_id = db.execute(
        "INSERT INTO tdr_risk_assessments (risk_id, assessed_at, assessor, rationale, inherent, mitigation_pct, "
        "residual, appetite, snapshot, cycle_id) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (risk["id"], assessed_at, assessor, rationale, inherent, float(total * 100), residual,
         risk["appetite"], json.dumps(snapshot, ensure_ascii=False, default=str), cycle["id"] if cycle else None)).lastrowid
    newest = latest(db, risk["id"])               # geçmiş tarihli kayıt (ör. dönem aktarımı) özeti değiştirmez
    stale = int(newest["inherent"] != risk["likelihood"] * risk["impact"])  # geçmiş tarihli kayıt işareti kaldırmaz
    db.execute("UPDATE tdr_supplier_risks SET residual_score=?, risk_level=?, last_assessed_at=?, needs_reassessment=? "
               "WHERE id=?", (float(newest["residual"]), level_of(db, float(newest["residual"])), newest["assessed_at"],
                             stale, risk["id"]))
    return record_id


def _kri_value_rules(db, data, current, principal):
    kri = crud.get(db, KRIS, data["kri_id"])
    value = data["value"]
    worse = (lambda a, b: a >= b) if kri["direction"] == "higher_worse" else (lambda a, b: a <= b)
    data["status"] = "red" if worse(value, kri["threshold_red"]) else "amber" if worse(value, kri["threshold_amber"]) \
        else "green"
    data["recorded_by"] = principal.username if principal else "system"
    data["recorded_at"] = utcnow()
    if principal and principal.role == "MACHINE":
        data["source"] = "mcp"
    elif data.get("source") == "mcp":
        raise crud.Invalid("MCP kaynaklı ölçümü yalnızca MCP anahtarı yazar")
    latest_row = one(db, "SELECT MAX(period) AS p FROM tdr_kri_values WHERE kri_id=?", (kri["id"],))
    if not latest_row or not latest_row["p"] or str(data["period"]) >= str(latest_row["p"]):
        db.execute("UPDATE tdr_kris SET last_value=?, last_status=?, last_measured_at=? WHERE id=?",
                   (value, data["status"], data["period"], kri["id"]))
        if data["status"] == "red" and kri["last_status"] != "red":
            _kri_turned_red(db, kri, data, principal)


def _kri_turned_red(db, kri, data, principal):
    """RSK-AN-28 (K-060): son ölçüm kırmızıya geçince değerlendirilmiş açık risk "yeniden değerlendirilmeli"
    işaretlenir (yeni değerlendirme işareti kaldırır) ve risk sahibi ile gösterge sahibine bildirim gider."""
    from .. import notify
    risk = one(db, "SELECT id, code, title, owner, status, residual_score FROM tdr_supplier_risks WHERE id=?",
               (kri["risk_id"],))
    if risk is None or risk["status"] == "closed":
        return
    if risk["residual_score"] is not None:
        db.execute("UPDATE tdr_supplier_risks SET needs_reassessment=1, updated_at=? WHERE id=?", (utcnow(), risk["id"]))
    if principal is not None:
        audit.log(db, principal, "KRI_RED", RISKS.name, risk["id"],
                  {"kri": kri["code"], "period": str(data["period"]), "value": data["value"],
                   "needs_reassessment": risk["residual_score"] is not None})
    users = [u for u in dict.fromkeys((risk["owner"], kri["owner"])) if u]
    if users:
        notify.enqueue(db, "kri.red", f"KRİ kırmızı eşiği aştı: {kri['code']} ({risk['code']})",
                       f"{kri['code']} {kri['name']} göstergesinin {data['period']} ölçümü {data['value']} "
                       f"(kırmızı eşik {kri['threshold_red']}). Bağlı risk {risk['code']} ({risk['title']}) yeniden "
                       "değerlendirilmeli: olasılık ve etkiyi gözden geçirip yeni değerlendirme kaydedin.",
                       users=users, link=f"#/r/supplier_risks/{risk['id']}", object_type="supplier_risks",
                       object_id=risk["id"], dedupe=f"kri.red:{kri['id']}:{data['period']}")


def _kri_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    amber, red = merged.get("threshold_amber"), merged.get("threshold_red")
    if amber is not None and red is not None:
        if merged.get("direction", "higher_worse") == "higher_worse" and red < amber:
            raise crud.Invalid("Kırmızı eşik sarı eşikten düşük olamaz (yüksek değer kötü)")
        if merged.get("direction") == "lower_worse" and red > amber:
            raise crud.Invalid("Kırmızı eşik sarı eşikten yüksek olamaz (düşük değer kötü)")


def _appetite_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    for key in ("appetite", "tolerance"):
        if merged.get(key) is not None and not 1 <= merged[key] <= 25:
            raise crud.Invalid("İştah ve tolerans 1–25 arasında olmalı")
    if merged.get("appetite") and merged.get("tolerance") and merged["tolerance"] < merged["appetite"]:
        raise crud.Invalid("Tolerans, iştahtan düşük olamaz")


def _cycle_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    if merged.get("period_start") and merged.get("period_end") and str(merged["period_end"]) < str(merged["period_start"]):
        raise crud.Invalid("Dönem bitişi başlangıçtan önce olamaz")
    if current is not None and current["status"] == "closed" and set(data) - {"description"}:
        raise crud.Conflict("Kapanmış değerlendirme dönemi değiştirilemez")


KRI_VALUES.before_save = _kri_value_rules
KRIS.before_save = _kri_rules
APPETITES.before_save = _appetite_rules
CYCLES.before_save = _cycle_rules
KRIS.scope = lambda db, record: RISKS.scope(db, one(db, "SELECT * FROM tdr_supplier_risks WHERE id=?",
                                                    (record.get("risk_id"),)) or {})
KRI_VALUES.scope = via("kris", "kri_id")


def _action_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    risk = crud.get(db, RISKS, merged["risk_id"])
    relinked = current is not None and data.get("risk_id") not in (None, current["risk_id"])
    if risk["status"] in TERMINAL and (current is None or relinked):
        raise crud.Conflict("Bağlantıyı değiştirmeden önce riski yeniden açın")
    if relinked and crud.get(db, RISKS, current["risk_id"])["status"] in TERMINAL:
        raise crud.Conflict("Bağlantıyı değiştirmeden önce riski yeniden açın")
    if risk["status"] == "closed" and merged.get("status") not in ("completed", "cancelled"):
        raise crud.Conflict("Faaliyeti açmadan önce riski yeniden açın")
    if "status" in data:
        data["closed_at"] = utcnow() if data["status"] in ("completed", "cancelled") else None


ACTIONS.before_save = _action_rules
RISKS.scope = lambda db, record: engagement_or_supplier(db, record) | {record.get("org_unit_id")}
ACTIONS.scope = via("supplier_risks", "risk_id")
SIGNAL_LINKS.scope = via("supplier_risks", "risk_id")


def risk_context(c):
    authz.check(c.principal, RISKS, "read")
    risk = crud.get(c.db, RISKS, c.params["id"])
    risk["assessments"] = rows(c.db, "SELECT * FROM tdr_risk_assessments WHERE risk_id=? ORDER BY assessed_at DESC, id DESC",
                               (risk["id"],))
    for item in risk["assessments"]:
        item["snapshot"] = json.loads(item["snapshot"])
    risk["decisions"] = rows(c.db, "SELECT * FROM tdr_risk_decisions WHERE risk_id=? ORDER BY id DESC",
                             (risk["id"],))
    risk["actions"] = rows(c.db, "SELECT * FROM tdr_risk_actions WHERE risk_id=? ORDER BY due_date", (risk["id"],))
    risk["kris"] = rows(c.db, "SELECT * FROM tdr_kris WHERE risk_id=? ORDER BY code", (risk["id"],))
    risk["above_appetite"] = is_above_appetite(risk)          # tek tanım (RSK-AN-53)
    risk["appetite_statement"] = one(c.db, "SELECT * FROM tdr_risk_appetites WHERE category=? AND active=1",
                                     (risk["category"],))
    risk["target_score"] = (risk["target_likelihood"] * risk["target_impact"]
                            if risk["target_likelihood"] and risk["target_impact"] else None)
    risk["level_bounds"] = policy(c.db, "risk.levels", LEVELS)
    risk["max_mitigation_pct"] = float(max_mitigation(c.db) * 100)
    risk["cis"] = []
    if c.app.enabled("cmdb"):        # etkilenen CI'lar (elle veya CMDB kuralıyla bağlı)
        from .cmdb import risk_cis
        risk["cis"] = risk_cis(c.db, risk["id"])
    risk["controls"], risk["exceptions"] = [], []
    if c.app.enabled("grc"):        # bağlı kontroller ve son test sonuçları (kontrol etkinliği kanıtı)
        risk["controls"] = rows(c.db, """SELECT k.id, k.code, k.name, k.active, (SELECT x.status FROM tdr_executions x
            WHERE x.control_id=k.id ORDER BY x.executed_at DESC, x.id DESC LIMIT 1) AS last_status,
            (SELECT x.executed_at FROM tdr_executions x WHERE x.control_id=k.id ORDER BY x.executed_at DESC, x.id DESC
            LIMIT 1) AS last_executed_at FROM tdr_controls k JOIN tdr_control_risks m ON m.control_id=k.id
            WHERE m.risk_id=? ORDER BY k.code""", (risk["id"],))
        # K-042: bu riski süreli olarak kabul eden politika istisnaları (sapma risk kaydında görünür)
        risk["exceptions"] = rows(c.db, """SELECT id, code, title, status, risk_level, start_date, end_date, owner
            FROM tdr_policy_exceptions WHERE risk_id=? ORDER BY CASE WHEN status='approved' THEN 0 ELSE 1 END, end_date DESC""",
                                  (risk["id"],))
    # PRF-AN-32 (K-065): bu riske kanıt olarak bağlanan anket sinyalleri
    risk["signal_links"] = rows(c.db, "SELECT * FROM tdr_risk_signal_links WHERE risk_id=? ORDER BY linked_at DESC, id DESC",
                                (risk["id"],))
    return risk


def appetite_gaps(db, statement):
    """Kategorideki açık, işlemdeki ve kabul edilmiş riskler arasından eşiği beyandan farklı olanlar (RSK-AN-03)."""
    return rows(db, "SELECT id, code, title, status, owner, appetite, residual_score, risk_level, org_unit_id, needs_reassessment "
                    "FROM tdr_supplier_risks WHERE category=? AND appetite<>? AND status IN ('open','in_treatment','accepted') "
                    "ORDER BY code", (statement["category"], statement["appetite"]))


def appetite_affected(c):
    authz.check(c.principal, APPETITES, "read")
    statement = crud.get(c.db, APPETITES, c.params["id"])
    risks = appetite_gaps(c.db, statement)
    for r in risks:
        r["applicable"] = r["status"] in ("open", "in_treatment")
    return {"statement": statement, "risks": risks, "applicable": sum(1 for r in risks if r["applicable"]),
            "accepted": sum(1 for r in risks if r["status"] == "accepted")}


def apply_appetite(c):
    """İştah beyanının eşiğini kategorideki açık risklere uygular; değerlendirilmiş risk yeniden değerlendirilmeli
    işaretlenir, sahibine bildirim gider. Kabul edilmiş risk karar kaydıyla kilitlidir; yeniden açılınca uygulanır."""
    from .. import notify
    authz.require_human(c.principal)
    authz.check(c.principal, APPETITES, "write")
    authz.check(c.principal, RISKS, "write")
    statement = crud.get(c.db, APPETITES, c.params["id"])
    if not statement["active"]:
        raise crud.Conflict("Pasif iştah beyanı risklere uygulanamaz")
    wanted = c.body.get("risk_ids")
    if wanted is not None and (not isinstance(wanted, list) or not wanted or any(type(i) is not int for i in wanted)):
        raise crud.Invalid("risk_ids risk kimliklerinden oluşan boş olmayan liste olmalı")
    candidates = [r for r in appetite_gaps(c.db, statement) if r["status"] in ("open", "in_treatment")]
    if wanted is not None:
        chosen = [r for r in candidates if r["id"] in set(wanted)]
        if len(chosen) != len(set(wanted)):
            raise crud.Invalid("Seçilen risklerden bazıları bu beyana uygulanamaz (kategorisi farklı, kabul edilmiş veya "
                               "kapalı ya da eşiği zaten beyanla aynı)")
        candidates = chosen
    if not candidates:
        raise crud.Conflict("Uygulanacak risk yok: kategorideki açık risklerin eşiği beyanla aynı")
    now, marked = utcnow(), 0
    for r in candidates:
        assessed = r["residual_score"] is not None
        marked += assessed
        c.db.execute("UPDATE tdr_supplier_risks SET appetite=?, needs_reassessment=?, updated_at=? WHERE id=?",
                     (statement["appetite"], 1 if assessed else r["needs_reassessment"], now, r["id"]))
        audit.log(c.db, c.principal, "UPDATE", RISKS.name, r["id"],
                  {"appetite": {"eski": r["appetite"], "yeni": statement["appetite"]}, "iştah_beyanı": statement["code"]})
        if r["owner"]:
            notify.enqueue(c.db, "risk.appetite_applied", f"Risk iştahı eşiği güncellendi: {r['code']}",
                           f"{r['code']} ({r['title']}) için iştah eşiği {r['appetite']} → {statement['appetite']} oldu "
                           f"({statement['code']} beyanı)." + (" Riski yeniden değerlendirin; kabul veya kapanış için "
                                                                 "yeni değerlendirme gerekir." if assessed else ""),
                           users=[r["owner"]], link=f"#/r/supplier_risks/{r['id']}", object_type="supplier_risks",
                           object_id=r["id"], dedupe=f"risk.appetite_applied:{r['id']}:{now}")
    audit.log(c.db, c.principal, "APPLY", APPETITES.name, statement["id"],
              {"appetite": statement["appetite"], "risks": [r["code"] for r in candidates]})
    return {"applied": len(candidates), "needs_reassessment": marked, "risks": [r["code"] for r in candidates]}


def overview(c):
    """Risk panosu: ısı haritası (içsel olasılık × etki), seviye dağılımı (artık, yoksa içsel), iştah üstü,
    gözden geçirmesi geciken, geciken faaliyet, KRİ durumu, dönemler, en yüksek riskler. Şirket, kategori ve birim
    süzgeci her göstergeye uygulanır (RSK-AN-52)."""
    authz.check(c.principal, RISKS, "read")
    where, params = overview_filter(c.query)
    scope = "".join(f" AND {w}" for w in where)
    risks = rows(c.db, f"SELECT r.* FROM tdr_supplier_risks r WHERE r.status IN ('open','in_treatment','accepted')"
                       f"{scope}", params)
    heat = [[0] * 5 for _ in range(5)]
    for r in risks:
        heat[r["likelihood"] - 1][r["impact"] - 1] += 1
    levels = {k: 0 for k in LEVELS}
    for r in risks:
        if r["risk_level"]:
            levels[r["risk_level"]] += 1
    today = date.today().isoformat()
    above = [r for r in risks if is_above_appetite(r)]
    top = sorted(risks, key=lambda r: -(r["residual_score"] if r["residual_score"] is not None
                                          else r["inherent_score"] or 0))[:10]
    by_company = rows(c.db, f"""SELECT co.id, co.name, co.kind, COUNT(r.id) AS count FROM tdr_companies co
        JOIN tdr_supplier_risks r ON r.company_id=co.id WHERE r.status IN ('open','in_treatment','accepted'){scope}
        GROUP BY co.id, co.name, co.kind ORDER BY count DESC""", params)
    kri = rows(c.db, f"""SELECT k.last_status AS key, COUNT(*) AS count FROM tdr_kris k
        JOIN tdr_supplier_risks r ON r.id=k.risk_id WHERE k.active=1 AND k.last_status IS NOT NULL{scope}
        GROUP BY k.last_status""", params)
    company = c.query.get("company_id")
    cycles = rows(c.db, "SELECT * FROM tdr_risk_cycles WHERE status IN ('planned','open')"
                        + (" AND (company_id=? OR company_id IS NULL)" if company else "") + " ORDER BY period_start",
                  [int(company)] if company else [])
    actions_overdue = one(c.db, f"""SELECT COUNT(*) AS n FROM tdr_risk_actions a JOIN tdr_supplier_risks r
        ON r.id=a.risk_id WHERE a.status IN ('open','in_progress') AND a.due_date < ?{scope}""", [today] + params)["n"]
    return {"total": len(risks), "heat": heat, "levels": levels, "level_bounds": policy(c.db, "risk.levels", LEVELS),
            "above_appetite": len(above), "unassessed": sum(1 for r in risks if is_unassessed(r)),
            "review_overdue": sum(1 for r in risks if r["review_date"] and str(r["review_date"]) < today),
            "by_category": _count(risks, "category"), "by_source": _count(risks, "source"),
            "by_company": by_company, "kri": kri,
            "cycles": [cycle_progress(c.db, x, where, params) for x in cycles],
            "opportunities": sum(1 for r in risks if r["risk_type"] == "opportunity"),
            "actions_overdue": actions_overdue, "filtered": bool(where),
            "top": [{k: r[k] for k in ("id", "code", "title", "category", "company_id", "inherent_score", "residual_score",
                                       "appetite", "risk_level", "status", "owner")} for r in top]}


def _count(items, key):
    out = {}
    for item in items:
        out[item[key]] = out.get(item[key], 0) + 1
    return [{"key": k, "count": v} for k, v in sorted(out.items(), key=lambda x: -x[1])]


def cycle_progress(db, cycle, where=(), params=()):
    """Dönemdeki ilerleme: kapsamdaki açık risklerden kaçı dönem içinde değerlendirildi. `where` panonun süzgecidir
    (ör. tüm şirketleri kapsayan dönemde seçili şirketin ilerlemesi; RSK-AN-52)."""
    extra = [cycle["company_id"]] if cycle["company_id"] else []
    company = " AND r.company_id=?" if cycle["company_id"] else ""
    scope = "".join(f" AND {w}" for w in where)
    row = one(db, f"""SELECT COUNT(*) AS total, SUM(CASE WHEN EXISTS (SELECT 1 FROM tdr_risk_assessments a
        WHERE a.risk_id=r.id AND a.assessed_at >= ? AND a.assessed_at < ?) THEN 1 ELSE 0 END) AS done
        FROM tdr_supplier_risks r WHERE r.status IN ('open','in_treatment','accepted'){company}{scope}""",
              [cycle["period_start"], _next_day(cycle["period_end"])] + extra + list(params))
    total, done = row["total"] or 0, row["done"] or 0
    return {**cycle, "in_scope": total, "assessed": done, "progress_pct": round(100 * done / total, 1) if total else None}


def _next_day(value):
    return (date.fromisoformat(str(value)[:10]) + timedelta(days=1)).isoformat()


def cycle_context(c):
    authz.check(c.principal, CYCLES, "read")
    cycle = cycle_progress(c.db, crud.get(c.db, CYCLES, c.params["id"]))
    company = " AND r.company_id=?" if cycle["company_id"] else ""
    cycle["risks"] = rows(c.db, f"""SELECT r.id, r.code, r.title, r.owner, r.risk_level, r.residual_score, r.status,
        (SELECT MAX(a.assessed_at) FROM tdr_risk_assessments a WHERE a.risk_id=r.id AND a.assessed_at >= ? AND
         a.assessed_at < ?) AS assessed_in_cycle FROM tdr_supplier_risks r
        WHERE r.status IN ('open','in_treatment','accepted'){company} ORDER BY r.code""",
                          [cycle["period_start"], _next_day(cycle["period_end"])] +
                          ([cycle["company_id"]] if company else []))
    return cycle


def register(app):
    app.route("PATCH", API + "/supplier_risks/{id}", update_risk)
    app.route("POST", API + "/supplier_risks/{id}/assessments", assess)
    app.route("GET", API + "/supplier_risks/{id}/context", risk_context)
    app.route("GET", API + "/risks/overview", overview)
    app.route("GET", API + "/risk_cycles/{id}/context", cycle_context)
    app.route("GET", API + "/risk_appetites/{id}/affected", appetite_affected)
    app.route("POST", API + "/risk_appetites/{id}/apply", apply_appetite)
    _incidents.register(app)


DEFAULT_POLICIES = (
    ("risk.levels", LEVELS, "Risk seviyesi üst sınırları (olasılık × etki puanına göre): düşük, orta, yüksek, kritik. "
     "Artan tamsayılar, kritik 25; değişince kayıtlı risklerin seviyesi yeniden hesaplanır"),
    ("risk.default_appetite", 9, "Kategorisinin iştah beyanı yoksa yeni riskin iştah eşiği (1–25)"),
    ("risk.max_mitigation_pct", MAX_MITIGATION_PCT, "Değerlendirmede azaltıcı önlemlerin toplam katkısının üst sınırı "
     "(%, 1–100): artık risk önlem beyanıyla bu orandan fazla düşürülemez"),
)


def _levels_rule(value):
    """RSK-AN-04: dört seviye, artan tamsayı üst sınırlar; kritik 25 (5×5 ölçeğin en yüksek puanı)."""
    if not isinstance(value, dict) or set(value) != set(LEVELS):
        raise crud.Invalid("Değer dört seviyenin üst sınırı olmalı (ör. {\"low\": 4, \"medium\": 9, \"high\": 15, "
                           "\"critical\": 25})")
    bounds = [value[k] for k in ("low", "medium", "high", "critical")]
    if any(type(b) is not int for b in bounds) or not 1 <= bounds[0] < bounds[1] < bounds[2] < bounds[3]:
        raise crud.Invalid("Seviye üst sınırları 1'den başlayan ve düşükten kritiğe artan tamsayılar olmalı")
    if bounds[3] != 25:
        raise crud.Invalid("Kritik seviyenin üst sınırı 25 olmalı (olasılık × etki en çok 25)")


def _range_rule(low, high, label):
    def check(value):
        if type(value) is not int or not low <= value <= high:
            raise crud.Invalid(f"{label} {low}–{high} arasında tamsayı olmalı")
    return check


def relevel(db, bounds, principal):
    """`risk.levels` değişince kayıtlı seviyeleri yeni sınırlarla yeniden yazar (artık puan, yoksa içsel puan)."""
    changed = []
    for r in rows(db, "SELECT id, code, likelihood, impact, residual_score, risk_level FROM tdr_supplier_risks"):
        score = r["residual_score"] if r["residual_score"] is not None else r["likelihood"] * r["impact"]
        level = next((n for n in ("low", "medium", "high", "critical") if score <= bounds[n]), "critical")
        if level != r["risk_level"]:
            db.execute("UPDATE tdr_supplier_risks SET risk_level=? WHERE id=?", (level, r["id"]))
            changed.append(r["code"])
    audit.log(db, principal or SYSTEM, "RELEVEL", RISKS.name, None, {"levels": bounds, "changed": len(changed),
                                                                        "risks": changed[:200]})
    return changed


POLICY_RULES.update({"risk.levels": _levels_rule,
                     "risk.default_appetite": _range_rule(1, 25, "Varsayılan iştah eşiği"),
                     "risk.max_mitigation_pct": _range_rule(1, 100, "Önlem katkısı üst sınırı (%)")})
POLICY_EFFECTS["risk.levels"] = relevel
LIKELIHOOD = (
    (1, "Çok düşük", "Olağanüstü koşullarda olabilir", "10 yılda bir veya daha seyrek"),
    (2, "Düşük", "Bazı koşullarda olabilir", "5–10 yılda bir"),
    (3, "Orta", "Belirli bir dönemde olabilir", "1–5 yılda bir"),
    (4, "Yüksek", "Çoğu koşulda olması beklenir", "Yılda bir"),
    (5, "Çok yüksek", "Neredeyse kesin", "Yılda birden çok"),
)
IMPACT = (
    (1, "Önemsiz", "< 100 bin TL", "Kesinti yok veya < 1 saat", "Yerel, kısa süreli", "İhlal yok"),
    (2, "Küçük", "100 bin – 1 M TL", "1–4 saat kesinti", "Sınırlı müşteri şikâyeti", "Küçük uyumsuzluk"),
    (3, "Orta", "1–10 M TL", "4–24 saat kesinti", "Yerel medya, müşteri kaybı", "Düzenleyici uyarı"),
    (4, "Büyük", "10–50 M TL", "1–3 gün kesinti", "Ulusal medya", "İdari para cezası"),
    (5, "Çok büyük", "> 50 M TL", "> 3 gün kesinti", "Kalıcı itibar kaybı", "Faaliyet izni riski"),
)


def seed(db):
    for code, value, description in DEFAULT_POLICIES:
        db.execute("INSERT INTO tdr_policies (code, value_json, description) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                   (code, json.dumps(value), description))
    _incidents.seed(db)
    if not one(db, "SELECT id FROM tdr_risk_criteria LIMIT 1"):     # öneri ölçek; kurum kendi eşikleriyle değiştirir
        for level, label, description, frequency in LIKELIHOOD:
            db.execute("INSERT INTO tdr_risk_criteria (dimension, level, label, description, frequency) VALUES (?,?,?,?,?)",
                       ("likelihood", level, label, description, frequency))
        for level, label, financial, operational, reputational, legal in IMPACT:
            db.execute("INSERT INTO tdr_risk_criteria (dimension, level, label, financial, operational, reputational, "
                       "legal) VALUES (?,?,?,?,?,?,?)", ("impact", level, label, financial, operational, reputational, legal))


from . import incidents as _incidents  # noqa: E402  (olay, kayıp, KVKK ihlali, RCSA, nicel risk; K-027)
