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
import hashlib
import json
from datetime import date, timedelta
from decimal import Decimal

from .. import audit, auth as authz, crud
from ..db import one, rows, utcnow
from ..http import API, guard_readonly
from ..schema import Resource, fk
from . import reminder
from .core import (POLICY_EFFECTS, POLICY_RULES, add_months, choice_rule, default_company, engagement_or_supplier, human,
                   int_rule, keyed_ints_rule, policy, via)

M = "risks"
WEIGHTS = {"low": Decimal("0.2"), "medium": Decimal("0.4"), "high": Decimal("0.6")}     # varsayılan; politika değiştirir
MITIGATION_WEIGHTS = {"low": 20, "medium": 40, "high": 60, "partial_pct": 50}           # `risk.mitigation_weights` (%)
REVIEW_MONTHS = {"low": 12, "medium": 12, "high": 6, "critical": 3}                     # `risk.review_months`
TERMINAL = ("accepted", "closed")
DECISION_INPUT = {"assessment_id", "decision_rationale", "exception_rationale", "closure_reason", "tolerance_reference"}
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
    "needs_reassessment": "INTEGER NOT NULL DEFAULT 0", "reassessment_reason": "TEXT", "ale": "DECIMAL",
    "quantified_at": "TIMESTAMP", "closed_at": "TIMESTAMP", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, write="write", api=("list", "get", "create"), search=("code", "title", "control_risk_ref"), machine="r",
    code_prefix="RSK",
    readonly=("origin_ref", "source", "inherent_score", "residual_score", "risk_level", "last_assessed_at",
              "needs_reassessment", "reassessment_reason", "ale", "quantified_at", "closed_at"),
    indexes=(("company_id", "status"),),
    enums={"category": CATEGORIES, "status": ("open", "in_treatment", "accepted", "closed"),
           "response_strategy": ("mitigate", "avoid", "transfer", "accept", "exploit"),
           "risk_type": ("threat", "opportunity"), "impact_area": IMPACT_AREAS,
           "source": ("manual", "supplier", "survey", "cmdb_rule", "data_asset", "exception", "dpia", "bia"),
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
    "closure_reason": "TEXT", "tolerance": "INTEGER", "tolerance_reference": "TEXT"},
    module=M, write="admin", api=("list", "get"), search=(), immutable=True,
    enums={"closure_reason": CLOSURE_REASONS})

ACTIONS = Resource("risk_actions", "Risk İşleme Faaliyetleri", {
    "code": "TEXT NOT NULL UNIQUE", "risk_id": fk("supplier_risks"), "title": "TEXT NOT NULL",
    "description": "TEXT", "owner": "TEXT NOT NULL", "due_date": "DATE NOT NULL",
    "priority": "TEXT NOT NULL DEFAULT 'medium'", "status": "TEXT NOT NULL DEFAULT 'open'",
    "resolution": "TEXT", "verification_note": "TEXT", "verified_by": "TEXT", "verified_at": "TIMESTAMP",
    "closed_at": "TIMESTAMP", "created_at": "TIMESTAMP NOT NULL"},
    module=M, write="write", search=("code", "title"), readonly=("closed_at", "verified_by", "verified_at"), code_prefix="RIF",
    enums={"priority": ("low", "medium", "high", "critical"),
           "status": ("open", "in_progress", "validation", "completed", "cancelled")})

CRITERIA = Resource("risk_criteria", "Risk Kriterleri", {
    "dimension": "TEXT NOT NULL", "level": "INTEGER NOT NULL", "label": "TEXT NOT NULL", "description": "TEXT",
    "frequency": "TEXT", "financial": "TEXT", "operational": "TEXT", "reputational": "TEXT", "legal": "TEXT"},
    module=M, write="admin", unique=(("dimension", "level"),), search=("label", "description"),
    enums={"dimension": ("likelihood", "impact")})         # ISO 31000 6.3.4: risk kriterleri

APPETITES = Resource("risk_appetites", "Risk İştahı", {
    "code": "TEXT NOT NULL UNIQUE", "category": "TEXT NOT NULL UNIQUE", "appetite": "INTEGER NOT NULL",
    "tolerance": "INTEGER NOT NULL", "appetite_tl": "DECIMAL", "statement": "TEXT NOT NULL",
    "approval_reference": "TEXT", "status": "TEXT NOT NULL DEFAULT 'approved'", "version": "INTEGER",
    "prepared_by": "TEXT", "approved_by": "TEXT", "approved_on": "DATE", "review_note": "TEXT",
    "pending_json": "TEXT", "pending_by": "TEXT", "pending_at": "TIMESTAMP",
    "review_date": "DATE", "active": "INTEGER NOT NULL DEFAULT 1"},
    module=M, write="admin", code_prefix="RIS", search=("code", "statement"),
    readonly=("status", "version", "prepared_by", "approved_by", "approved_on", "review_note", "pending_json", "pending_by",
              "pending_at"),
    enums={"category": CATEGORIES, "status": ("draft", "returned", "approved")})

# RSK-AN-01 (K-066): onaylı beyanın her sürümü değiştirilemez kayıttır (hazırlayan, onaylayan, eşikler, metin)
APPETITE_VERSIONS = Resource("risk_appetite_versions", "Risk İştahı Sürümleri", {
    "appetite_id": fk("risk_appetites"), "version": "INTEGER NOT NULL", "category": "TEXT NOT NULL",
    "appetite": "INTEGER NOT NULL", "tolerance": "INTEGER NOT NULL", "appetite_tl": "DECIMAL", "statement": "TEXT NOT NULL",
    "approval_reference": "TEXT", "review_date": "DATE", "active": "INTEGER NOT NULL DEFAULT 1", "prepared_by": "TEXT",
    "approved_by": "TEXT NOT NULL", "approved_at": "TIMESTAMP NOT NULL", "note": "TEXT"},
    module=M, write="admin", api=("list", "get"), search=("statement",), immutable=True,
    unique=(("appetite_id", "version"),), enums={"category": CATEGORIES})

CYCLES = Resource("risk_cycles", "Risk Değerlendirme Dönemleri", {
    "code": "TEXT NOT NULL UNIQUE", "name": "TEXT NOT NULL", "company_id": fk("companies", False),
    "period_start": "DATE NOT NULL", "period_end": "DATE NOT NULL", "status": "TEXT NOT NULL DEFAULT 'planned'",
    "owner": "TEXT", "scope": "TEXT", "description": "TEXT", "closed_at": "TIMESTAMP", "result_json": "TEXT",
    "created_at": "TIMESTAMP NOT NULL"},
    module=M, write="manage", code_prefix="RDD", code_yearly=True, search=("code", "name"),
    readonly=("closed_at", "result_json"), enums={"status": ("planned", "open", "closed")})

# RSK-AN-32 (K-066): "gözden geçirildi, değişiklik yok" kaydı; sonraki tarih `risk.review_months` sınırındadır
REVIEWS = Resource("risk_reviews", "Risk Gözden Geçirmeleri", {
    "risk_id": fk("supplier_risks"), "reviewed_at": "TIMESTAMP NOT NULL", "reviewer": "TEXT NOT NULL",
    "note": "TEXT NOT NULL", "status": "TEXT NOT NULL", "risk_level": "TEXT", "residual": "REAL",
    "previous_review_date": "DATE", "next_review_date": "DATE NOT NULL"},
    module=M, write="write", api=("list", "get"), search=("note",), immutable=True)

# RSK-AN-55 (K-066): yönetime sunulan tarihli risk raporu; içerik ve özeti (SHA-256) değiştirilemez
REPORTS = Resource("risk_reports", "Risk Raporları", {
    "code": "TEXT NOT NULL UNIQUE", "title": "TEXT NOT NULL", "company_id": fk("companies", False),
    "as_of": "DATE NOT NULL", "note": "TEXT", "content_json": "TEXT NOT NULL", "sha256": "TEXT NOT NULL",
    "created_by": "TEXT NOT NULL", "created_at": "TIMESTAMP NOT NULL"},
    module=M, write="manage", api=("list", "get"), search=("code", "title"), code_prefix="RRP", code_yearly=True,
    immutable=True, write_roles=("SUPPLIER_MANAGER", "ADMIN"))       # yazma yalnızca `POST /risk_reports` (mühür) ucundan

KRIS = Resource("kris", "Anahtar Risk Göstergeleri", {
    "code": "TEXT NOT NULL UNIQUE", "risk_id": fk("supplier_risks"), "name": "TEXT NOT NULL", "unit": "TEXT",
    "direction": "TEXT NOT NULL DEFAULT 'higher_worse'", "threshold_amber": "REAL NOT NULL",
    "threshold_red": "REAL NOT NULL", "frequency": "TEXT NOT NULL DEFAULT 'monthly'", "owner": "TEXT",
    "description": "TEXT", "last_value": "REAL", "last_status": "TEXT", "last_measured_at": "DATE",
    "active": "INTEGER NOT NULL DEFAULT 1", "created_at": "TIMESTAMP"},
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

# RSK-AN-31 (K-074): ölçüm değişmez ve dönem tekildir; hatalı ölçüm silinmez, gerekçeli düzeltme kaydıyla geçersiz
# kılınır. Ölçümün geçerli değeri en son düzeltmedir; orijinal ölçüm ve her düzeltme izde kalır.
KRI_CORRECTIONS = Resource("kri_value_corrections", "KRİ Ölçüm Düzeltmeleri", {
    "value_id": fk("kri_values"), "kri_id": fk("kris", False), "period": "DATE", "previous_value": "REAL",
    "value": "REAL NOT NULL", "status": "TEXT", "reason": "TEXT NOT NULL", "corrected_by": "TEXT",
    "corrected_at": "TIMESTAMP"},
    module=M, write="write", api=("list", "get", "create"), search=("reason",), machine="r", immutable=True,
    readonly=("kri_id", "period", "previous_value", "status", "corrected_by", "corrected_at"),
    enums={"status": ("green", "amber", "red")})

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


def statement_of(db, category):
    """Kategorinin etkin ve onaylı iştah beyanı (RSK-AN-01: taslak veya iade edilmiş beyan etki doğurmaz)."""
    return one(db, "SELECT * FROM tdr_risk_appetites WHERE category=? AND active=1 AND status='approved'", (category,))


def derived_appetite(db, category):
    """Kategorinin etkin, onaylı iştah beyanındaki eşik; beyan yoksa `risk.default_appetite` (RSK-İK-07)."""
    row = statement_of(db, category)
    return row["appetite"] if row else int(policy(db, "risk.default_appetite", 9))


def review_months(db, level):
    """Seviyeye göre en uzun gözden geçirme aralığı (ay, RSK-AN-32): `risk.review_months`."""
    value = policy(db, "risk.review_months", REVIEW_MONTHS)
    value = value if isinstance(value, dict) else REVIEW_MONTHS
    months = value.get(level or "medium", REVIEW_MONTHS.get(level or "medium", 12))
    return months if type(months) is int and months > 0 else REVIEW_MONTHS.get(level or "medium", 12)


def review_limit(db, level, start=None):
    """Seviyenin politikadaki aralığına göre en geç gözden geçirme tarihi."""
    return add_months(start or date.today(), review_months(db, level))


def _risk_fields(db, data, current, principal):
    merged = {**(current or {}), **data}
    if current is None and human(principal) and merged.get("status", "open") in TERMINAL:
        # RSK-AN-09 (K-066): içe aktarımla da olsa kabul ve kapanış karar kaydıyla yapılır
        raise crud.Invalid("Yeni risk Açık veya İşlemde durumunda kaydedilir; kabul ve kapanış karar kaydıyla yapılır")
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
    if data.get("catalog_id") and (current is None or data["catalog_id"] != current.get("catalog_id")):
        scenario = one(db, "SELECT active FROM tdr_risk_catalog WHERE id=?", (data["catalog_id"],))
        if scenario is not None and not scenario["active"]:        # RSK-AN-05 (K-066)
            raise crud.Invalid("Pasif senaryodan risk açılamaz; senaryoyu etkinleştirin veya başka senaryo seçin")
    if current is None:
        data["source"] = ("survey" if merged.get("origin_ref", "") and str(merged["origin_ref"]).startswith("survey")
                          else "cmdb_rule" if str(merged.get("origin_ref") or "").startswith("cmdb:")
                          else "exception" if str(merged.get("origin_ref") or "").startswith("exception:")
                          else "data_asset" if str(merged.get("origin_ref") or "").startswith("data_table:")
                          else "dpia" if str(merged.get("origin_ref") or "").startswith("dpia:")      # K-072
                          else "bia" if str(merged.get("origin_ref") or "").startswith("bia:")          # K-069
                          else "supplier" if merged.get("supplier_id") else "manual")
    if type(merged.get("appetite")) is not int or not 1 <= merged["appetite"] <= 25:
        raise crud.Invalid("Risk iştahı eşiği 1–25 aralığında tamsayı olmalı")
    for field in ("likelihood", "impact"):
        value = merged.get(field, 3)
        if type(value) is not int or not 1 <= value <= 5:
            raise crud.Invalid("Olasılık ve etki 1–5 arasında olmalı")
    if current is None and not merged.get("review_date"):
        # RSK-AN-32 (K-066): gözden geçirme tarihi verilmezse içsel seviyenin politikadaki aralığından gelir
        level = level_of(db, merged.get("likelihood", 3) * merged.get("impact", 3))
        data["review_date"] = merged["review_date"] = review_limit(db, level).isoformat()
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
        data["reassessment_reason"] = "Olasılık, etki veya iştah eşiği son değerlendirmeden sonra değişti"
    if current is not None and "status" in data and data["status"] != current["status"]:
        data["closed_at"] = utcnow() if data["status"] == "closed" else None
    if current is not None and human(principal) and current["status"] in TERMINAL \
            and data.get("status", current["status"]) in TERMINAL and _changed(current, {**current, **data}):
        # karar verilmiş risk hiçbir yoldan (ör. içe aktarma) yeniden açılmadan değişmez (RSK-AN-09, K-066)
        raise crud.Conflict("Karar verilmiş riski değiştirmeden önce yeniden açın")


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
        if status == "accepted" and human(principal):                 # RSK-AN-32 (K-066): kabulde en geç tarih politikadan
            level = proposal.get("risk_level") or current["risk_level"]
            limit = review_limit(db, level)
            if proposal["review_date"] > limit.isoformat():
                raise crud.Invalid(f"Bu seviyedeki risk en geç {limit.isoformat()} tarihinde yeniden gözden geçirilir "
                                   f"(risk.review_months: {review_months(db, level)} ay)")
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
        statement = statement_of(db, proposal.get("category"))
        tolerance = statement["tolerance"] if statement else None
        over_tolerance = status == "accepted" and tolerance is not None and last["residual"] > tolerance
        if over_tolerance:
            # RSK-AN-02 (K-066): tolerans iştahın üst sınırıdır; aşan riskin kabulü politikaya göre yasak ya da üst onaylı
            if policy(db, "risk.above_tolerance_acceptance", "block") != "senior_approval":
                raise crud.Conflict(f"Artık risk ({last['residual']:g}) kategorinin tolerans sınırını ({tolerance}) aşıyor; "
                                    "tolerans üstü risk kabul edilemez. Riski işleyip yeniden değerlendirin")
            if principal.role != "ADMIN" or same_person:
                raise crud.Forbidden("Tolerans üstü kabulü değerlendirmeyi yapandan farklı bir yönetici kaydeder")
            details["tolerance_reference"] = _text(details.get("tolerance_reference"),
                                                   "Tolerans üstü kabul için üst yönetim onayının dayanağını yazın "
                                                   "(karar numarası ve tarihi)")
        elif details.get("tolerance_reference"):
            raise crud.Invalid("Üst onay dayanağı yalnızca tolerans üstü riskin kabulünde girilir")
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
    if reopening:
        tolerance = None
    return db.execute(
        "INSERT INTO tdr_risk_decisions (risk_id, assessment_id, from_status, to_status, actor, actor_role, "
        "decided_at, rationale, exception_rationale, residual, appetite, review_date, closure_reason, tolerance, "
        "tolerance_reference) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (current["id"], last["id"] if last else None, old, status, principal.username,
         principal.role, utcnow(), rationale, exception or None, last["residual"] if last else None,
         last["appetite"] if last else None, proposal.get("review_date"),
         None if reopening else details.get("closure_reason") or None, tolerance,
         None if reopening else details.get("tolerance_reference") or None)).lastrowid


def update_risk(c):
    authz.check(c.principal, RISKS, "write")
    body = dict(c.body)
    details = {k: body.pop(k) for k in DECISION_INPUT if k in body}
    guard_readonly(RISKS, body)
    if not body:
        raise crud.Invalid("Güncellenecek alan yok")
    current = crud.get(c.db, RISKS, c.params["id"])
    require_visible(c.db, c.principal, current["id"])                     # RSK-AN-56 (K-075)
    crud.check_scope(c.db, RISKS, c.principal, current)
    cleaned = crud.clean(body)
    crud.validate(RISKS, cleaned, partial=True, db=c.db, current=current)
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


def weights_of(db):
    """Önlem katkı ağırlıkları ve kısmen etkili önlemin oranı (RSK-AN-16, K-066): `risk.mitigation_weights` (%).
    Dönüş: ({low, medium, high} → 0-1, kısmen oranı 0-1). Geçersiz kayıtlı değer varsayılana döner."""
    value = policy(db, "risk.mitigation_weights", MITIGATION_WEIGHTS) if db is not None else MITIGATION_WEIGHTS
    try:
        _weights_rule(value)
    except crud.Invalid:
        value = MITIGATION_WEIGHTS
    return ({k: Decimal(value[k]) / 100 for k in ("low", "medium", "high")}, Decimal(value["partial_pct"]) / 100)


def _weights_rule(value):
    keys = ("low", "medium", "high", "partial_pct")
    if not isinstance(value, dict) or set(value) != set(keys) or any(type(value[k]) is not int for k in keys):
        raise crud.Invalid("Değer {\"low\": 20, \"medium\": 40, \"high\": 60, \"partial_pct\": 50} biçiminde tamsayı "
                           "yüzdeler olmalı")
    if any(not 1 <= value[k] <= 100 for k in keys):
        raise crud.Invalid("Ağırlıklar ve kısmen etkili oranı 1–100 arasında olmalı (%)")
    if not value["low"] <= value["medium"] <= value["high"]:
        raise crud.Invalid("Ağırlıklar düşük ≤ orta ≤ yüksek sırasında olmalı")


def contribution(mitigations, db=None, app=None):
    """Azaltıcı önlemlerin toplam katkısı (0-1). Ağırlıklar ve kısmen etkili önlemin oranı `risk.mitigation_weights`
    politikasındadır (varsayılan düşük %20, orta %40, yüksek %60, kısmen etkili yarısı; RSK-AN-16).

    `db` verilirse toplam `risk.max_mitigation_pct` ile sınırlanır (varsayılan %80). Uyum modülü açıkken (`app`)
    önlem bir kontrole dayanabilir (`control_id` veya `control_ref` kodu): kontrol bulunmalıdır; pasif ya da son
    testi başarısız kontrolün katkısı sayılmaz ve önlem gerekçesiyle işaretlenir (RSK-AN-15). Dönüş: (katkı, öğeler).
    """
    if not isinstance(mitigations, list) or len(mitigations) > 50:
        raise crud.Invalid("mitigations en fazla 50 öğelik liste olmalı")
    grc = db is not None and app is not None and app.enabled("grc")
    weights, partial = weights_of(db)
    total, items = Decimal(0), []
    for item in mitigations:
        if not isinstance(item, dict) or item.get("weight") not in WEIGHTS:
            raise crud.Invalid("Her önlem için weight: low | medium | high")
        effectiveness = item.get("effectiveness", "effective")
        if effectiveness not in ("effective", "partial"):
            raise crud.Invalid("effectiveness: effective | partial")
        value = weights[item["weight"]] * (partial if effectiveness == "partial" else 1)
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
    require_visible(c.db, c.principal, risk["id"])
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
    weights, partial = weights_of(db)
    snapshot.update({"method": "weighted-v1", "mitigations": credits,
                     "weights": {**{k: float(v * 100) for k, v in weights.items()}, "partial_pct": float(partial * 100)}})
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
    db.execute("UPDATE tdr_supplier_risks SET residual_score=?, risk_level=?, last_assessed_at=?, needs_reassessment=?, "
               "reassessment_reason=CASE WHEN ?=1 THEN reassessment_reason ELSE NULL END WHERE id=?",
               (float(newest["residual"]), level_of(db, float(newest["residual"])), newest["assessed_at"], stale, stale,
                risk["id"]))
    return record_id


def kri_status(kri, value):
    """Ölçümün durumu: eşik ve yöne göre yeşil, sarı veya kırmızı."""
    worse = (lambda a, b: a >= b) if kri["direction"] == "higher_worse" else (lambda a, b: a <= b)
    return "red" if worse(value, kri["threshold_red"]) else "amber" if worse(value, kri["threshold_amber"]) else "green"


def _kri_value_rules(db, data, current, principal):
    kri = crud.get(db, KRIS, data["kri_id"])
    if not kri["active"]:                                    # RSK-AN-29 (K-066)
        raise crud.Conflict("Pasif göstergeye ölçüm girilmez; önce göstergeyi etkinleştirin")
    value = data["value"]
    data["status"] = kri_status(kri, value)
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


def effective_value(db, value_id):
    """Ölçümün geçerli değeri ve durumu: en son düzeltme, yoksa ölçümün kendisi (RSK-AN-31, K-074)."""
    fix = one(db, "SELECT value, status FROM tdr_kri_value_corrections WHERE value_id=? ORDER BY id DESC LIMIT 1",
              (value_id,))
    return fix or one(db, "SELECT value, status FROM tdr_kri_values WHERE id=?", (value_id,))


def _kri_correction_rules(db, data, current, principal):
    """RSK-AN-31 (K-074): düzeltme ölçümün yerine geçen değeri gerekçesiyle kaydeder; ölçümün kendisi değişmez."""
    if principal is not None and principal.role == "MACHINE":
        raise crud.Forbidden("Ölçüm düzeltmesini yalnızca kullanıcı kaydeder")
    measured = crud.get(db, KRI_VALUES, data["value_id"])
    kri = crud.get(db, KRIS, measured["kri_id"])
    if hidden_risks(db, principal) is not None:      # RSK-AN-56 (K-075): gizli riskin ölçümü görmeyene 404
        require_visible(db, principal, kri["risk_id"], KRI_VALUES.label)
    reason = (data.get("reason") or "").strip()
    if len(reason) < 10:
        raise crud.Invalid("Düzeltme gerekçesi en az 10 karakter olmalı (hata neydi, doğru değer nereden geldi)")
    previous = effective_value(db, measured["id"])
    if float(previous["value"]) == float(data["value"]):
        raise crud.Invalid("Düzeltilen değer ölçümün geçerli değeriyle aynı")
    data.update(reason=reason, kri_id=kri["id"], period=measured["period"], previous_value=previous["value"],
                status=kri_status(kri, float(data["value"])), corrected_by=principal.username if principal else "system",
                corrected_at=utcnow())


def _kri_corrected(db, record_id, data, principal):
    """Düzeltilen ölçüm göstergenin son ölçümüyse son değer ve durum yenilenir; kırmızıya dönerse risk işaretlenir."""
    kri = crud.get(db, KRIS, data["kri_id"])
    audit.log(db, principal or SYSTEM, "KRI_CORRECT", KRIS.name, kri["id"],
              {"dönem": str(data["period"]), "önceki": data["previous_value"], "yeni": data["value"],
               "durum": data["status"], "gerekçe": data["reason"], "düzeltme": record_id})
    latest = one(db, "SELECT MAX(period) AS p FROM tdr_kri_values WHERE kri_id=?", (kri["id"],))
    if latest and str(latest["p"]) == str(data["period"]):
        db.execute("UPDATE tdr_kris SET last_value=?, last_status=? WHERE id=?", (data["value"], data["status"], kri["id"]))
        if data["status"] == "red" and kri["last_status"] != "red" and kri["active"]:
            _kri_turned_red(db, kri, {"period": data["period"], "value": data["value"]}, principal)


def _kri_turned_red(db, kri, data, principal):
    """RSK-AN-28 (K-060): son ölçüm kırmızıya geçince değerlendirilmiş açık risk "yeniden değerlendirilmeli"
    işaretlenir (yeni değerlendirme işareti kaldırır) ve risk sahibi ile gösterge sahibine bildirim gider."""
    from .. import notify
    risk = one(db, "SELECT id, code, title, owner, status, residual_score FROM tdr_supplier_risks WHERE id=?",
               (kri["risk_id"],))
    if risk is None or risk["status"] == "closed":
        return
    if risk["residual_score"] is not None:
        db.execute("UPDATE tdr_supplier_risks SET needs_reassessment=1, reassessment_reason=?, updated_at=? WHERE id=?",
                   (f"Bağlı gösterge {kri['code']} kırmızı eşiği aştı ({data['period']}: {data['value']})"[:500], utcnow(),
                    risk["id"]))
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
    if current is not None and current.get("last_value") is not None and \
            any(k in data and data[k] != current[k] for k in ("threshold_amber", "threshold_red", "direction")):
        # RSK-AN-30 (K-066): son ölçümün durumu yeni eşik ve yönle yeniden yazılır (ölçüm kaydı değişmez)
        status = kri_status(merged, float(current["last_value"]))
        if status != current["last_status"]:
            data["last_status"] = status
            audit.log(db, principal or SYSTEM, "KRI_RESTATUS", KRIS.name, current["id"],
                      {"eski": current["last_status"], "yeni": status, "değer": current["last_value"]})
            if status == "red" and merged.get("active", 1):
                _kri_turned_red(db, merged, {"period": current["last_measured_at"], "value": current["last_value"]},
                                principal)


def flag_reassessment(db, risk_id, reason, principal=None, dedupe=None, users=(), since=None):
    """RSK-AN-20 (K-066): riski etkileyen olay (başarısız kontrol testi, yeni kayıp olayı, öz değerlendirme sapması;
    kırmızı KRİ kendi olayıyla) değerlendirilmiş açık riski "yeniden değerlendirilmeli" işaretler, nedenini yazar ve
    risk sahibine bildirim gönderir. Risk İşlerim'de görünür; yeni değerlendirme işareti kaldırır. Kapalı riskte bir şey
    yapılmaz; aynı nedenle zaten işaretli risk yeniden işaretlenmez. `since`: olayın tarihi (öğrenildiği gün); riskin son
    değerlendirmesinden önceyse olay o değerlendirmede bilinebilirdi, işaret konmaz. Dönüş: işlem yapıldı mı."""
    from .. import notify
    risk = one(db, "SELECT id, code, title, owner, status, residual_score, needs_reassessment, reassessment_reason, "
                   "last_assessed_at FROM tdr_supplier_risks WHERE id=?", (risk_id,))
    if risk is None or risk["status"] == "closed":
        return False
    if since and risk["last_assessed_at"] and str(since)[:10] < str(risk["last_assessed_at"])[:10]:
        return False
    reason = reason[:500]
    if risk["needs_reassessment"] and risk["reassessment_reason"] == reason:
        return False
    assessed = risk["residual_score"] is not None
    if assessed:                    # değerlendirilmemiş riskte kayıt değişmez; yalnızca sahibine bilgi gider
        db.execute("UPDATE tdr_supplier_risks SET needs_reassessment=1, reassessment_reason=?, updated_at=? WHERE id=?",
                   (reason, utcnow(), risk_id))
        audit.log(db, principal or SYSTEM, "FLAG", RISKS.name, risk_id, {"neden": reason})
    people = [u for u in dict.fromkeys((risk["owner"], *users)) if u]
    if people:
        notify.enqueue(db, "risk.reassessment_needed", f"Risk yeniden değerlendirilmeli: {risk['code']}",
                       f"{risk['code']} ({risk['title']}): {reason}\n\n" + (
                           "Olasılık ve etkiyi gözden geçirip yeni değerlendirme kaydedin; yeni değerlendirme işareti "
                           "kaldırır." if assessed else "Risk henüz değerlendirilmedi; değerlendirirken bu olayı dikkate alın.")
                       + (" Risk kabul edilmiş durumda; değerlendirme için önce gerekçeyle yeniden açın."
                          if risk["status"] == "accepted" else ""),
                       users=people, link=f"#/r/supplier_risks/{risk_id}", object_type="supplier_risks",
                       object_id=risk_id, dedupe=dedupe or f"risk.reassessment_needed:{risk_id}:{utcnow()}")
    return True


def kri_due(db, kri, grace=None):
    """RSK-AN-29 (K-066): göstergenin bir sonraki ölçümünün en geç tarihi. Ölçüm dönemi (`period`) dönemin
    başlangıcıdır; sonraki dönemin ölçümü o dönem bitince `kri.grace_days` gün içinde beklenir. Hiç ölçümü olmayan
    göstergede ilk dönem göstergenin açıldığı gün başlar."""
    grace = int(policy(db, "kri.grace_days", 10)) if grace is None else grace
    months = {"weekly": None, "monthly": 1, "quarterly": 3}.get(kri["frequency"], 1)
    if kri["last_measured_at"]:
        start, periods = date.fromisoformat(str(kri["last_measured_at"])[:10]), 2
    elif kri.get("created_at"):
        start, periods = date.fromisoformat(str(kri["created_at"])[:10]), 1
    else:
        return None
    end = start + timedelta(days=7 * periods) if months is None else add_months(start, months * periods)
    return end + timedelta(days=grace)


def overdue_kris(db, where="", params=()):
    """Ölçümü geciken etkin göstergeler (kapalı olmayan risklerde). `where`: ek koşul (`k.` ve `r.` takma adlarıyla)."""
    today, grace, out = date.today(), int(policy(db, "kri.grace_days", 10)), []
    for k in rows(db, f"""SELECT k.id, k.code, k.name, k.owner, k.frequency, k.last_measured_at, k.created_at, k.risk_id,
            r.code AS risk_code, r.owner AS risk_owner FROM tdr_kris k JOIN tdr_supplier_risks r ON r.id=k.risk_id
            WHERE k.active=1 AND r.status<>'closed'{where} ORDER BY k.code""", params):
        due = kri_due(db, k, grace)
        if due is not None and due < today:
            out.append({**k, "title": k["name"], "due_date": due.isoformat()})
    return out


APPETITE_CONTROLLED = ("category", "appetite", "tolerance", "appetite_tl", "statement", "approval_reference",
                       "review_date", "active")


def _appetite_values(merged):
    for key in ("appetite", "tolerance"):
        if merged.get(key) is not None and not 1 <= merged[key] <= 25:
            raise crud.Invalid("İştah ve tolerans 1–25 arasında olmalı")
    if merged.get("appetite") and merged.get("tolerance") and merged["tolerance"] < merged["appetite"]:
        raise crud.Invalid("Tolerans, iştahtan düşük olamaz")
    if merged.get("appetite_tl") is not None and float(merged["appetite_tl"]) < 0:
        raise crud.Invalid("TL cinsinden iştah eşiği negatif olamaz")


def _same(a, b):
    """Kayıtlı değerle gelen değer aynı mı (sayılar türden bağımsız, tarihler metin olarak)."""
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, (int, float, Decimal)) or isinstance(b, (int, float, Decimal)):
        try:
            return float(a) == float(b)
        except (TypeError, ValueError):
            return False
    return str(a) == str(b)


def _appetite_rules(db, data, current, principal):
    """RSK-AN-01 (K-066): kişinin açtığı beyan taslaktır, etki doğurmaz; başka bir Yönetici onaylayınca geçerli olur.
    Onaylı beyanda kişinin her değişikliği öneri olarak bekler (onaylanınca yeni sürüm). Sistem işlemi (kurulum, demo,
    göç) beyanı onaylı yazar."""
    merged = {**(current or {}), **data}
    _appetite_values(merged)
    if current is None:
        if human(principal):
            data.update(status="draft", prepared_by=principal.username, version=None)
            for key in ("approved_by", "approved_on", "review_note"):
                data.pop(key, None)
        else:
            data.setdefault("status", "approved")
            data["version"] = 1 if data["status"] == "approved" else None
            if data["status"] == "approved" and not data.get("approved_on"):
                data["approved_on"] = date.today().isoformat()
        return
    if not human(principal):
        return
    if current["status"] in ("draft", "returned"):
        data.update(status="draft", prepared_by=principal.username)
        return
    if current.get("pending_json"):
        raise crud.Conflict("Bu beyanda onay bekleyen bir değişiklik var; önce o değişiklik onaylanır, reddedilir veya geri "
                            "çekilir")
    changes = {k: v for k, v in data.items() if k in APPETITE_CONTROLLED and not _same(v, current.get(k))}
    if not changes:
        raise crud.Invalid("Onaylı beyanda değişiklik yok")
    if "category" in changes and one(db, "SELECT id FROM tdr_risk_appetites WHERE category=? AND id<>?",
                                     (changes["category"], current["id"])):
        raise crud.Conflict("Bu kategoride başka bir iştah beyanı var")
    data.clear()
    data.update(pending_json=json.dumps(changes, ensure_ascii=False, default=str), pending_by=principal.username,
                pending_at=utcnow())


def _record_version(db, appetite_id, note=None):
    """Onaylı beyanın bu hâlini değiştirilemez sürüm olarak yazar."""
    a = one(db, "SELECT * FROM tdr_risk_appetites WHERE id=?", (appetite_id,))
    db.execute("INSERT INTO tdr_risk_appetite_versions (appetite_id, version, category, appetite, tolerance, appetite_tl, "
               "statement, approval_reference, review_date, active, prepared_by, approved_by, approved_at, note) "
               "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING",
               (a["id"], a["version"] or 1, a["category"], a["appetite"], a["tolerance"], a["appetite_tl"], a["statement"],
                a["approval_reference"], a["review_date"], a["active"], a["prepared_by"], a["approved_by"] or "system",
                utcnow(), note))


def _appetite_inserted(db, record_id, data, principal):
    if data.get("status") == "approved":
        _record_version(db, record_id, "İlk sürüm")
    elif human(principal):
        _appetite_notify(db, record_id, principal, "Risk iştahı beyanı onay bekliyor",
                         f"{principal.username} yeni bir iştah beyanı taslağı hazırladı. Beyan, hazırlayandan farklı bir "
                         "Yönetici onaylayınca geçerli olur.", None)


def _appetite_updated(db, record_id, data, current, principal):
    if data.get("pending_json"):
        _appetite_notify(db, record_id, principal, "Risk iştahı değişikliği onay bekliyor",
                         f"{principal.username} onaylı beyanda değişiklik önerdi: {data['pending_json']}. Değişiklik başka "
                         "bir Yönetici onaylayınca yeni sürüm olarak geçerli olur.", None)
    elif not human(principal) and current["status"] == "approved" and \
            any(k in data and not _same(data[k], current.get(k)) for k in APPETITE_CONTROLLED):
        # sistem işlemiyle (ör. göç, demo) değişen onaylı beyan da yeni sürümdür
        db.execute("UPDATE tdr_risk_appetites SET version=? WHERE id=?", ((current["version"] or 1) + 1, record_id))
        _record_version(db, record_id, "Sistem işlemiyle güncellendi")


def _appetite_notify(db, record_id, principal, subject, body, user):
    from .. import notify
    a = one(db, "SELECT id, code, category FROM tdr_risk_appetites WHERE id=?", (record_id,))
    users = [user] if user else [u for u in authz.role_holders(db, ("ADMIN",)) if u != principal.username]
    notify.enqueue(db, "risk_appetite.approval", f"{subject}: {a['code']}", body, users=users,
                   link=f"#/r/risk_appetites/{record_id}", object_type="risk_appetites", object_id=record_id,
                   dedupe=f"risk_appetite.approval:{record_id}:{subject}:{utcnow()}")


def decide_appetite(c):
    """İştah beyanının ikinci Yönetici kararı (RSK-AN-01, K-066). Taslak: approve (yürürlüğe girer) veya reject (iade).
    Onaylı beyanda bekleyen değişiklik: approve (yeni sürüm), reject veya withdraw (öneren geri çeker). Hazırlayan ya da
    öneren onaylayamaz ve reddedemez; red en az 10 karakter gerekçe ister."""
    authz.require_human(c.principal)
    authz.check(c.principal, APPETITES, "write")
    c.db.lock(f"risk_appetite:{c.params['id']}")
    row = crud.get(c.db, APPETITES, c.params["id"])
    decision, note = c.body.get("decision"), (c.body.get("note") or "").strip()
    if decision not in ("approve", "reject", "withdraw"):
        raise crud.Invalid("Karar: approve (onayla), reject (reddet / iade et) veya withdraw (geri çek)")
    draft = row["status"] == "draft"
    if not draft and not row["pending_json"]:
        raise crud.Conflict("Bu beyanda onay bekleyen taslak veya değişiklik yok")
    author = row["prepared_by"] if draft else row["pending_by"]
    own = author == c.principal.username
    if decision == "withdraw" and (draft or not own):
        raise crud.Forbidden("Değişiklik önerisini yalnızca öneren geri çeker; taslak düzenlenir ya da onaylanır")
    if decision != "withdraw" and own:
        raise crud.Forbidden("Beyanı hazırlayan veya değişikliği öneren onaylayamaz ya da reddedemez; başka bir Yönetici "
                             "karar verir")
    if decision == "reject" and len(note) < 10:
        raise crud.Invalid("Red gerekçesi en az 10 karakter olmalı")
    clear = "pending_json=NULL, pending_by=NULL, pending_at=NULL"
    if decision == "approve":
        changes = {} if draft else json.loads(row["pending_json"])
        _appetite_values({**row, **changes})
        if "category" in changes and one(c.db, "SELECT id FROM tdr_risk_appetites WHERE category=? AND id<>?",
                                         (changes["category"], row["id"])):
            raise crud.Conflict("Bu kategoride başka bir iştah beyanı var")
        version = (one(c.db, "SELECT MAX(version) AS v FROM tdr_risk_appetite_versions WHERE appetite_id=?",
                       (row["id"],))["v"] or 0) + 1
        values = {**changes, "status": "approved", "version": version, "approved_by": c.principal.username,
                  "approved_on": date.today().isoformat(), "review_note": note or None}
        if not draft:
            values["prepared_by"] = row["pending_by"]
        c.db.execute(f"UPDATE tdr_risk_appetites SET {', '.join(f'{k}=?' for k in values)}, {clear} WHERE id=?",
                     (*values.values(), row["id"]))
        _record_version(c.db, row["id"], note or None)
    elif decision == "reject" and draft:
        c.db.execute("UPDATE tdr_risk_appetites SET status='returned', review_note=? WHERE id=?", (note, row["id"]))
    else:
        c.db.execute(f"UPDATE tdr_risk_appetites SET review_note=?, {clear} WHERE id=?",
                     (note or None if decision == "reject" else row["review_note"], row["id"]))
    if decision != "withdraw":
        verdict = "onaylandı ve geçerli oldu" if decision == "approve" else "reddedildi"
        _appetite_notify(c.db, row["id"], c.principal, f"İştah beyanı {'taslağı' if draft else 'değişikliği'} {verdict}",
                         f"{c.principal.username} kararı: {verdict}." + (f"\n\nNot: {note}" if note else "")
                         + ("\n\nEşik değiştiyse kategorideki açık risklere 'Risklere uygula' ile yansıtın."
                            if decision == "approve" else ""), author)
    audit.log(c.db, c.principal, "DECIDE", APPETITES.name, row["id"],
              {"decision": decision, "taslak": draft, "öneri": row["pending_json"], "hazırlayan": author,
               "not": note or None})
    return crud.get(c.db, APPETITES, row["id"])


def appetite_versions(c):
    authz.check(c.principal, APPETITES, "read")
    crud.get(c.db, APPETITES, c.params["id"])
    return rows(c.db, "SELECT * FROM tdr_risk_appetite_versions WHERE appetite_id=? ORDER BY version DESC",
                (c.params["id"],))


def _cycle_rules(db, data, current, principal):
    """RSK-AN-18 (K-066): dönem Planlandı → Açık → Kapalı sırasıyla ilerler; aynı kapsamda (aynı şirket veya tüm
    şirketler) tarihleri çakışan iki dönem olmaz; kapanan dönem değiştirilemez (yalnızca açıklama)."""
    merged = {**(current or {}), **data}
    if merged.get("period_start") and merged.get("period_end") and str(merged["period_end"]) < str(merged["period_start"]):
        raise crud.Invalid("Dönem bitişi başlangıçtan önce olamaz")
    if current is not None and current["status"] == "closed" and set(data) - {"description"}:
        raise crud.Conflict("Kapanmış değerlendirme dönemi değiştirilemez")
    if current is None and merged.get("status", "planned") == "closed":
        raise crud.Invalid("Dönem Planlandı veya Açık olarak açılır; kapanış açık dönemden yapılır")
    if current is not None and "status" in data and data["status"] != current["status"] and \
            {"planned": "open", "open": "closed"}.get(current["status"]) != data["status"]:
        raise crud.Conflict("Dönem durumu yalnızca Planlandı → Açık → Kapalı sırasıyla ilerler")
    if current is None or any(k in data for k in ("period_start", "period_end", "company_id")):
        company = merged.get("company_id")
        clash = one(db, "SELECT code, name, period_start, period_end FROM tdr_risk_cycles WHERE "
                        + ("company_id=?" if company else "company_id IS NULL")
                        + " AND period_start<=? AND period_end>=?" + (" AND id<>?" if current else "") + " ORDER BY id LIMIT 1",
                    ([company] if company else []) + [merged["period_end"], merged["period_start"]]
                    + ([current["id"]] if current else []))
        if clash:
            raise crud.Conflict(f"Aynı kapsamda tarihleri çakışan dönem var: {clash['code']} {clash['name']} "
                                f"({clash['period_start']} – {clash['period_end']})")


def _cycle_updated(db, record_id, data, current, principal):
    if data.get("status") == "closed" and current["status"] != "closed":
        freeze_cycle(db, record_id, principal)


def _catalog_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    for field in ("likelihood", "impact"):                   # RSK-AN-05 (K-066)
        value = merged.get(field, 3)
        if type(value) is not int or not 1 <= value <= 5:
            raise crud.Invalid("Senaryonun olasılık ve etkisi 1–5 arasında tamsayı olmalı")


def _criteria_rules(db, data, current, principal):
    level = {**(current or {}), **data}.get("level")
    if type(level) is not int or not 1 <= level <= 5:        # RSK-AN-05 (K-066)
        raise crud.Invalid("Kriter seviyesi 1–5 arasında tamsayı olmalı (5×5 ölçek)")


KRI_VALUES.before_save = _kri_value_rules
KRI_CORRECTIONS.before_save = _kri_correction_rules
KRI_CORRECTIONS.after_insert = _kri_corrected
KRIS.before_save = _kri_rules
APPETITES.before_save = _appetite_rules
APPETITES.after_insert = _appetite_inserted
APPETITES.after_update = _appetite_updated
CYCLES.before_save = _cycle_rules
CYCLES.after_update = _cycle_updated
CATALOG.before_save = _catalog_rules
CRITERIA.before_save = _criteria_rules
KRIS.scope = lambda db, record: RISKS.scope(db, one(db, "SELECT * FROM tdr_supplier_risks WHERE id=?",
                                                    (record.get("risk_id"),)) or {})
KRI_VALUES.scope = via("kris", "kri_id")
KRI_CORRECTIONS.scope = via("kri_values", "value_id")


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
    target = data.get("status")
    if human(principal) and current is None and merged.get("status", "open") not in ("open", "in_progress"):
        raise crud.Invalid("Yeni faaliyet Açık veya Devam ediyor durumunda başlar; tamamlanması etkinlik doğrulamasından "
                           "geçer")
    if human(principal) and current is not None and target and target != current["status"]:
        # RSK-AN-24 (K-066): DÖF kuralı (K-015 4b) — çözüm yazılmadan doğrulamaya gidilmez; tamamlanma yalnızca
        # doğrulamadan, faaliyet sahibinden farklı ve yetkili (risk sahibi, Tedarikçi Yöneticisi, Yönetici) kişiyle
        if target in ("validation", "completed") and not (merged.get("resolution") or "").strip():
            raise crud.Invalid("Etkinlik doğrulamasına göndermek için yapılanları çözüm açıklamasına yazın")
        if target == "completed":
            if current["status"] != "validation":
                raise crud.Conflict("Faaliyet önce etkinlik doğrulamasına gönderilir; etkinliği doğrulandıktan sonra "
                                    "tamamlanır")
            if principal.username in (current["owner"], merged.get("owner")):
                raise crud.Forbidden("Faaliyet sahibi kendi faaliyetinin etkinliğini doğrulayamaz")
            if not (principal.can("manage") or principal.username == risk["owner"]):
                raise crud.Forbidden("Etkinliği risk sahibi, Tedarikçi Yöneticisi veya Yönetici doğrular")
            if not (merged.get("verification_note") or "").strip():
                raise crud.Invalid("Doğrulama notu gerekli (etkinlik nasıl doğrulandı: yeniden test, gözlem, kanıt)")
            data["verified_by"], data["verified_at"] = principal.username, utcnow()
        elif current["status"] == "completed":
            data["verified_by"] = data["verified_at"] = None
    if "status" in data:
        data["closed_at"] = utcnow() if data["status"] in ("completed", "cancelled") else None


def _action_assigned(db, record_id, data, principal, previous=None):
    """RSK-AN-25 (K-066): faaliyet açılınca veya sahibi değişince yeni sahibe bildirim; kişinin kendine atadığı iş ve
    sistem işlemi bildirim üretmez."""
    from .. import notify
    owner = data.get("owner")
    if not human(principal) or not owner or owner == principal.username or owner == previous:
        return
    a = one(db, """SELECT a.code, a.title, a.due_date, r.code AS risk_code, r.title AS risk_title FROM tdr_risk_actions a
        JOIN tdr_supplier_risks r ON r.id=a.risk_id WHERE a.id=?""", (record_id,))
    notify.enqueue(db, "risk_action.assigned", f"Risk işleme faaliyeti size atandı: {a['code']}",
                   f"{a['code']} {a['title']} — risk {a['risk_code']} ({a['risk_title']}). Hedef tarih {a['due_date']}. "
                   f"Atayan: {principal.username}. Tamamlayınca yapılanları çözüm alanına yazıp etkinlik doğrulamasına "
                   "gönderin.", users=[owner], link=f"#/r/risk_actions/{record_id}", object_type="risk_actions",
                   object_id=record_id, dedupe=f"risk_action.assigned:{record_id}:{owner}:{utcnow()}")


ACTIONS.before_save = _action_rules
ACTIONS.after_insert = lambda db, record_id, data, principal: _action_assigned(db, record_id, data, principal)
ACTIONS.after_update = lambda db, record_id, data, current, principal: (
    _action_assigned(db, record_id, data, principal, current["owner"]) if "owner" in data else None)
RISKS.scope = lambda db, record: engagement_or_supplier(db, record) | {record.get("org_unit_id")}
ACTIONS.scope = via("supplier_risks", "risk_id")
SIGNAL_LINKS.scope = via("supplier_risks", "risk_id")


def risk_context(c):
    authz.check(c.principal, RISKS, "read")
    risk = crud.get(c.db, RISKS, c.params["id"])
    require_visible(c.db, c.principal, risk["id"])                         # RSK-AN-56 (K-075)
    risk["category_label"] = category_label(c.db, risk["category"])
    risk["assessments"] = rows(c.db, "SELECT * FROM tdr_risk_assessments WHERE risk_id=? ORDER BY assessed_at DESC, id DESC",
                               (risk["id"],))
    for item in risk["assessments"]:
        item["snapshot"] = json.loads(item["snapshot"])
    risk["decisions"] = rows(c.db, "SELECT * FROM tdr_risk_decisions WHERE risk_id=? ORDER BY id DESC",
                             (risk["id"],))
    risk["actions"] = rows(c.db, "SELECT * FROM tdr_risk_actions WHERE risk_id=? ORDER BY due_date", (risk["id"],))
    risk["kris"] = rows(c.db, "SELECT * FROM tdr_kris WHERE risk_id=? ORDER BY code", (risk["id"],))
    risk["above_appetite"] = is_above_appetite(risk)          # tek tanım (RSK-AN-53)
    statement = risk["appetite_statement"] = statement_of(c.db, risk["category"])        # onaylı beyan (RSK-AN-01)
    risk["tolerance"] = statement["tolerance"] if statement else None
    risk["above_tolerance"] = is_above_tolerance(risk, risk["tolerance"])                # RSK-AN-02
    risk["tolerance_policy"] = policy(c.db, "risk.above_tolerance_acceptance", "block")
    risk["appetite_tl"] = float(statement["appetite_tl"]) if statement and statement["appetite_tl"] is not None else None
    risk["ale_above_appetite"] = bool(risk["appetite_tl"] is not None and risk["ale"] is not None
                                      and float(risk["ale"]) > risk["appetite_tl"])             # RSK-AN-47
    risk["target_score"] = (risk["target_likelihood"] * risk["target_impact"]
                            if risk["target_likelihood"] and risk["target_impact"] else None)
    risk["level_bounds"] = policy(c.db, "risk.levels", LEVELS)
    risk["max_mitigation_pct"] = float(max_mitigation(c.db) * 100)
    weights, partial = weights_of(c.db)                      # RSK-AN-16: ekran önizlemesi aynı ağırlıkları kullanır
    risk["mitigation_weights"] = {**{k: float(v * 100) for k, v in weights.items()}, "partial_pct": float(partial * 100)}
    risk["review_months"] = review_months(c.db, risk["risk_level"])                       # RSK-AN-32
    risk["review_limit"] = review_limit(c.db, risk["risk_level"]).isoformat()
    risk["reviews"] = rows(c.db, "SELECT * FROM tdr_risk_reviews WHERE risk_id=? ORDER BY reviewed_at DESC, id DESC",
                           (risk["id"],))
    risk["cis"] = []
    if c.app.enabled("cmdb"):        # etkilenen CI'lar (elle veya CMDB kuralıyla bağlı)
        from .cmdb import risk_cis
        risk["cis"] = risk_cis(c.db, risk["id"])
    risk["bias"] = []
    if c.app.enabled("continuity"):  # BCM-AN-09 (K-069): risk ekranında ilgili BİA'lar
        from .continuity import risk_bias
        risk["bias"] = risk_bias(c.db, risk["id"])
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
    seen = visible_ids(c.db, c.principal, [r["id"] for r in risks])            # RSK-AN-56 (K-075)
    risks = [r for r in risks if r["id"] in seen]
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
    if statement["status"] != "approved":                   # RSK-AN-01 (K-066)
        raise crud.Conflict("Onaylanmamış iştah beyanı risklere uygulanamaz; önce başka bir Yönetici onaylamalı")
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
        c.db.execute("UPDATE tdr_supplier_risks SET appetite=?, needs_reassessment=?, reassessment_reason=CASE WHEN ?=1 "
                     "THEN ? ELSE reassessment_reason END, updated_at=? WHERE id=?",
                     (statement["appetite"], 1 if assessed else r["needs_reassessment"], int(assessed),
                      f"İştah beyanı {statement['code']} uygulandı: eşik {r['appetite']} → {statement['appetite']}", now,
                      r["id"]))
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


def is_above_tolerance(risk, tolerance):
    """Tolerans aşımı (RSK-AN-02): değerlendirilmiş açık, işlemdeki veya kabul edilmiş riskin artık riski kategorinin
    onaylı beyanındaki toleransı aşar."""
    return tolerance is not None and risk["status"] in ("open", "in_treatment", "accepted") \
        and risk["residual_score"] is not None and float(risk["residual_score"]) > float(tolerance)


def tolerances(db):
    """Kategori → onaylı ve etkin beyandaki tolerans."""
    return {s["category"]: s["tolerance"] for s in rows(db, "SELECT category, tolerance FROM tdr_risk_appetites "
                                                            "WHERE active=1 AND status='approved'")}


def residual_cell(likelihood, impact, residual):
    """Artık ısı haritasındaki hücre (RSK-AN-54): etki korunur; olasılık artık puanın etkiye bölümüdür (yuvarlanır,
    1 ile içsel olasılık arasında). Önlemler çoğunlukla olasılığı düşürür; bu varsayım ekranda yazılıdır."""
    if residual is None or not impact:
        return None
    return max(1, min(int(likelihood), int(float(residual) / int(impact) + 0.5))), int(impact)


def _heats(items):
    """items: (olasılık, etki, artık, hedef_olasılık, hedef_etki) → içsel, artık ve hedef ısı haritaları."""
    heat, residual, target = ([[0] * 5 for _ in range(5)] for _ in range(3))
    for likelihood, impact, res, tl, ti in items:
        heat[likelihood - 1][impact - 1] += 1
        cell = residual_cell(likelihood, impact, res)
        if cell:
            residual[cell[0] - 1][cell[1] - 1] += 1
        if tl and ti:
            target[tl - 1][ti - 1] += 1
    return heat, residual, target


def profile_of(db, risks, tol):
    """Risk profili özeti (dönem anlık görüntüsü ve pano için aynı hesap)."""
    levels = {k: 0 for k in LEVELS}
    for r in risks:
        levels[level_of(db, r["residual_score"] if r["residual_score"] is not None else r["likelihood"] * r["impact"])] += 1
    assessed = [float(r["residual_score"]) for r in risks if r["residual_score"] is not None]
    heat, residual, target = _heats((r["likelihood"], r["impact"], r["residual_score"], r.get("target_likelihood"),
                                     r.get("target_impact")) for r in risks)
    return {"total": len(risks), "levels": levels, "assessed": len(assessed),
            "above_appetite": sum(1 for r in risks if r["residual_score"] is not None
                                  and float(r["residual_score"]) > float(r["appetite"])),
            "above_tolerance": sum(1 for r in risks if r["residual_score"] is not None and tol.get(r["category"]) is not None
                                   and float(r["residual_score"]) > float(tol[r["category"]])),
            "avg_residual": round(sum(assessed) / len(assessed), 2) if assessed else None,
            "heat": heat, "heat_residual": residual, "heat_target": target}


def profile_as_of(db, scope_sql, scope_params, cutoff):
    """Dönem sonundaki risk profili (RSK-AN-54): kapsamdaki, o tarihte açılmış ve kapanmamış her riskin o tarihe kadarki
    son değerlendirmesi (değiştirilemez kayıt); değerlendirmesi yoksa güncel olasılık ve etki."""
    out = []
    for r in rows(db, f"""SELECT r.id, r.category, r.likelihood, r.impact, r.appetite, r.target_likelihood, r.target_impact
            FROM tdr_supplier_risks r WHERE r.created_at <= ? AND (r.closed_at IS NULL OR r.closed_at > ?)
            AND r.status IN ('open','in_treatment','accepted','closed'){scope_sql}""", [cutoff, cutoff] + list(scope_params)):
        last = one(db, "SELECT residual, appetite, snapshot FROM tdr_risk_assessments WHERE risk_id=? AND assessed_at <= ? "
                       "ORDER BY assessed_at DESC, id DESC LIMIT 1", (r["id"], cutoff))
        if last:
            snap = json.loads(last["snapshot"])
            r.update(likelihood=int(snap.get("likelihood") or r["likelihood"]), impact=int(snap.get("impact") or r["impact"]),
                     residual_score=last["residual"], appetite=last["appetite"])
        else:
            r["residual_score"] = None
        out.append(r)
    return profile_of(db, out, tolerances(db))


def overview(c):
    """Risk panosu: içsel, artık ve hedef ısı haritası, seviye dağılımı (artık, yoksa içsel), iştah ve tolerans üstü,
    gözden geçirmesi geciken, geciken faaliyet, KRİ durumu, dönemler, dönemler arası profil, en yüksek riskler. Şirket,
    kategori ve birim süzgeci her göstergeye uygulanır (RSK-AN-52)."""
    authz.check(c.principal, RISKS, "read")
    where, params = overview_filter(c.query)
    filtered = bool(where)
    vis, vis_params = visible_sql(c.db, c.principal)          # RSK-AN-56 (K-075): göstergeler görünen risklerden
    if vis:
        where, params = where + [vis[5:]], params + vis_params
    scope = "".join(f" AND {w}" for w in where)
    risks = rows(c.db, f"SELECT r.* FROM tdr_supplier_risks r WHERE r.status IN ('open','in_treatment','accepted')"
                       f"{scope}", params)
    tol = tolerances(c.db)
    profile = profile_of(c.db, risks, tol)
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
    match = " AND (company_id=? OR company_id IS NULL)" if company else ""
    cycles = rows(c.db, "SELECT * FROM tdr_risk_cycles WHERE status IN ('planned','open')" + match + " ORDER BY period_start",
                  [int(company)] if company else [])
    closed = rows(c.db, "SELECT * FROM tdr_risk_cycles WHERE status='closed' AND result_json IS NOT NULL" + match
                        + " ORDER BY period_end", [int(company)] if company else [])
    history = []                    # RSK-AN-54: dönem kapanışlarındaki anlık görüntüler ve bugün
    if vis:                         # gizli riskleri de sayan dondurulmuş profil yalnızca açık şirketin döneminde gösterilir
        closed = [x for x in closed if frozen_visible(c.db, c.principal, x)]
    for x in closed[-6:]:
        snap = (json.loads(x["result_json"]) or {}).get("profile")
        if snap:
            history.append({"id": x["id"], "code": x["code"], "name": x["name"], "company_id": x["company_id"],
                            "as_of": snap.get("as_of") or str(x["period_end"]),
                            **{k: snap.get(k) for k in ("total", "levels", "above_appetite", "above_tolerance", "avg_residual")}})
    history.append({"id": None, "code": None, "name": "Bugün", "company_id": int(company) if company else None, "as_of": today,
                    **{k: profile[k] for k in ("total", "levels", "above_appetite", "above_tolerance", "avg_residual")}})
    actions_overdue = one(c.db, f"""SELECT COUNT(*) AS n FROM tdr_risk_actions a JOIN tdr_supplier_risks r
        ON r.id=a.risk_id WHERE a.status IN ('open','in_progress') AND a.due_date < ?{scope}""", [today] + params)["n"]
    return {"total": len(risks), "heat": profile["heat"], "heat_residual": profile["heat_residual"],
            "heat_target": profile["heat_target"], "residual_missing": len(risks) - profile["assessed"],
            "target_missing": sum(1 for r in risks if not (r["target_likelihood"] and r["target_impact"])),
            "levels": levels, "level_bounds": policy(c.db, "risk.levels", LEVELS),
            "above_appetite": len(above), "above_tolerance": profile["above_tolerance"],
            "unassessed": sum(1 for r in risks if is_unassessed(r)),
            "review_overdue": sum(1 for r in risks if r["review_date"] and str(r["review_date"]) < today),
            "by_category": _count(risks, "category"), "by_source": _count(risks, "source"),
            "by_company": by_company, "kri": kri,
            "cycles": [cycle_progress(c.db, x, where, params) for x in cycles], "profile_history": history,
            "opportunities": sum(1 for r in risks if r["risk_type"] == "opportunity"),
            "actions_overdue": actions_overdue, "filtered": filtered, "limited": bool(vis),
            "top": [{**{k: r[k] for k in ("id", "code", "title", "category", "company_id", "inherent_score", "residual_score",
                                          "appetite", "risk_level", "status", "owner")},
                     "tolerance": tol.get(r["category"]), "above_tolerance": is_above_tolerance(r, tol.get(r["category"]))}
                    for r in top]}


def _count(items, key):
    out = {}
    for item in items:
        out[item[key]] = out.get(item[key], 0) + 1
    return [{"key": k, "count": v} for k, v in sorted(out.items(), key=lambda x: -x[1])]


def _cycle_scope(cycle):
    """Dönemin kapsamı (RSK-AN-18): şirkete özgü dönemde o şirketin riskleri; tüm şirketleri kapsayan dönemde tarihleri
    çakışan kendi açık veya kapanmış dönemi olan şirketler hariç (onların değerlendirmesi kendi dönemlerine bağlanır)."""
    if cycle["company_id"]:
        return " AND r.company_id=?", [cycle["company_id"]]
    return (" AND NOT EXISTS (SELECT 1 FROM tdr_risk_cycles k WHERE k.company_id=r.company_id AND k.status IN "
            "('open','closed') AND k.period_start<=? AND k.period_end>=?)", [cycle["period_end"], cycle["period_start"]])


def _public_cycle(cycle):
    return {k: v for k, v in cycle.items() if k != "result_json"}


def cycle_progress(db, cycle, where=(), params=(), principal=None):
    """Dönemdeki ilerleme: kapsamdaki açık risklerden kaçının bu döneme bağlı (`cycle_id`) değerlendirmesi var. Kapanan
    dönemin sonucu kapanışta dondurulur ve sonradan açılan, kapanan veya değişen risklerle değişmez (RSK-AN-18).
    `where` panonun süzgecidir (RSK-AN-52); görünürlük süzgeci de buradan gelir (RSK-AN-56). `principal` verilirse
    gizli riskleri sayan dondurulmuş sonuç görmeyen kişiye gösterilmez."""
    frozen = json.loads(cycle["result_json"]) if cycle.get("result_json") else None
    if frozen and principal is not None and not frozen_visible(db, principal, cycle):
        # RSK-AN-56 (K-075): kapanışta dondurulan sayılar gizli riskleri de içerir; görmeyen kişiye gösterilmez
        return {**_public_cycle(cycle), "in_scope": None, "assessed": None, "progress_pct": None, "frozen": True,
                "limited": True}
    if frozen:
        return {**_public_cycle(cycle), "in_scope": frozen["in_scope"], "assessed": frozen["assessed"],
                "progress_pct": frozen["progress_pct"], "frozen": True}
    sql, extra = _cycle_scope(cycle)
    scope = "".join(f" AND {w}" for w in where)
    row = one(db, f"""SELECT COUNT(*) AS total, SUM(CASE WHEN EXISTS (SELECT 1 FROM tdr_risk_assessments a
        WHERE a.risk_id=r.id AND a.cycle_id=?) THEN 1 ELSE 0 END) AS done
        FROM tdr_supplier_risks r WHERE r.status IN ('open','in_treatment','accepted'){sql}{scope}""",
              [cycle["id"]] + extra + list(params))
    total, done = row["total"] or 0, row["done"] or 0
    return {**_public_cycle(cycle), "in_scope": total, "assessed": done,
            "progress_pct": round(100 * done / total, 1) if total else None, "frozen": False}


def _next_day(value):
    return (date.fromisoformat(str(value)[:10]) + timedelta(days=1)).isoformat()


def _cycle_risks(db, cycle, principal=None):
    sql, extra = _cycle_scope(cycle)
    vis, vis_params = visible_sql(db, principal)
    return rows(db, f"""SELECT r.id, r.code, r.title, r.owner, r.risk_level, r.residual_score, r.status, r.company_id,
        (SELECT MAX(a.assessed_at) FROM tdr_risk_assessments a WHERE a.risk_id=r.id AND a.cycle_id=?) AS assessed_in_cycle
        FROM tdr_supplier_risks r WHERE r.status IN ('open','in_treatment','accepted'){sql}{vis} ORDER BY r.code""",
                [cycle["id"]] + extra + vis_params)


def freeze_cycle(db, cycle_id, principal=None):
    """Dönem kapanışı (RSK-AN-18, 54): kapsam, ilerleme, risk listesi ve dönem sonundaki risk profili dondurulur."""
    cycle = one(db, "SELECT * FROM tdr_risk_cycles WHERE id=?", (cycle_id,))
    live = cycle_progress(db, {**cycle, "result_json": None})
    now, end = utcnow(), _next_day(cycle["period_end"])
    cutoff, as_of = (now, now[:10]) if now < end else (end, str(cycle["period_end"])[:10])   # dönem sonu dahil
    sql, extra = _cycle_scope(cycle)
    profile = profile_as_of(db, sql, extra, cutoff)
    profile["as_of"] = as_of
    result = {"in_scope": live["in_scope"], "assessed": live["assessed"], "progress_pct": live["progress_pct"],
              "risks": _cycle_risks(db, cycle), "profile": profile, "frozen_at": str(now)}
    db.execute("UPDATE tdr_risk_cycles SET closed_at=?, result_json=? WHERE id=?",
               (now, json.dumps(result, ensure_ascii=False, default=str), cycle_id))
    audit.log(db, principal or SYSTEM, "FREEZE", CYCLES.name, cycle_id,
              {"kapsam": live["in_scope"], "değerlendirilen": live["assessed"], "ilerleme": live["progress_pct"],
               "profil": {k: profile[k] for k in ("total", "levels", "above_appetite", "above_tolerance")}})
    return result


def cycle_context(c):
    authz.check(c.principal, CYCLES, "read")
    raw = crud.get(c.db, CYCLES, c.params["id"])
    vis, vis_params = visible_sql(c.db, c.principal)          # RSK-AN-56 (K-075)
    cycle = cycle_progress(c.db, raw, [vis[5:]] if vis else (), vis_params, principal=c.principal)
    frozen = json.loads(raw["result_json"]) if raw.get("result_json") else None
    if frozen:
        seen = visible_ids(c.db, c.principal, [r["id"] for r in frozen["risks"]])
        cycle["risks"] = [r for r in frozen["risks"] if r["id"] in seen]
    else:
        cycle["risks"] = _cycle_risks(c.db, raw, c.principal)
    cycle["profile"] = frozen.get("profile") if frozen and not cycle.get("limited") else None
    cycle["level_bounds"] = policy(c.db, "risk.levels", LEVELS)
    return cycle


def kri_schedule(c):
    """RSK-AN-29 (K-066): göstergenin sonraki ölçümünün en geç tarihi ve gecikip gecikmediği (ekran için)."""
    authz.check(c.principal, KRIS, "read")
    kri = crud.get(c.db, KRIS, c.params["id"])
    require_visible(c.db, c.principal, kri["risk_id"], KRIS.label)
    grace = int(policy(c.db, "kri.grace_days", 10))
    due = kri_due(c.db, kri, grace) if kri["active"] else None
    return {"due_date": due.isoformat() if due else None, "overdue": bool(due and due < date.today()),
            "grace_days": grace}


# ------------------------------------------------------------------ gözden geçirme (RSK-AN-32, 33)

def review_risk(c):
    """"Gözden geçirildi, değişiklik yok" kaydı: değerlendirilmiş ve işaretsiz risk için değiştirilemez gözden geçirme
    kaydı yazılır; sonraki tarih seviyenin `risk.review_months` aralığını aşamaz. Kabul edilmiş risk de böyle gözden
    geçirilir (kabul kararı değişmez)."""
    authz.require_human(c.principal)
    authz.check(c.principal, RISKS, "write")
    risk = crud.get(c.db, RISKS, c.params["id"])
    require_visible(c.db, c.principal, risk["id"])
    crud.check_scope(c.db, RISKS, c.principal, risk)
    if risk["status"] not in ("open", "in_treatment", "accepted"):
        raise crud.Conflict("Kapatılmış risk gözden geçirilmez")
    if risk["residual_score"] is None:
        raise crud.Conflict("Değerlendirilmemiş risk için önce değerlendirme kaydedin")
    if risk["needs_reassessment"]:
        raise crud.Conflict("Risk yeniden değerlendirilmeli işaretli; 'değişiklik yok' yerine yeni değerlendirme kaydedin")
    note = _text(c.body.get("note"), "Gözden geçirme notunu yazın (neye bakıldı, neden değişiklik yok)")
    if len(note) < 10:
        raise crud.Invalid("Gözden geçirme notu en az 10 karakter olmalı")
    limit = review_limit(c.db, risk["risk_level"])
    wanted = c.body.get("next_review_date") or limit.isoformat()
    try:
        wanted = date.fromisoformat(str(wanted)).isoformat()
    except ValueError:
        raise crud.Invalid("Sonraki gözden geçirme tarihi YYYY-AA-GG olmalı") from None
    if wanted <= date.today().isoformat():
        raise crud.Invalid("Sonraki gözden geçirme tarihi bugünden sonra olmalı")
    if wanted > limit.isoformat():
        raise crud.Invalid(f"Bu seviyedeki risk en geç {limit.isoformat()} tarihinde yeniden gözden geçirilir "
                           f"(risk.review_months: {review_months(c.db, risk['risk_level'])} ay)")
    now = utcnow()
    review_id = c.db.execute(
        "INSERT INTO tdr_risk_reviews (risk_id, reviewed_at, reviewer, note, status, risk_level, residual, "
        "previous_review_date, next_review_date) VALUES (?,?,?,?,?,?,?,?,?)",
        (risk["id"], now, c.principal.username, note, risk["status"], risk["risk_level"], risk["residual_score"],
         risk["review_date"], wanted)).lastrowid
    c.db.execute("UPDATE tdr_supplier_risks SET review_date=?, updated_at=? WHERE id=?", (wanted, now, risk["id"]))
    audit.log(c.db, c.principal, "REVIEW", RISKS.name, risk["id"],
              {"önceki": str(risk["review_date"] or ""), "sonraki": wanted, "not": note})
    return 201, {"id": review_id, "next_review_date": wanted}


@reminder
def risk_review_reminders(db, app):
    """RSK-AN-33 (K-066): gözden geçirme tarihi `risk.review_notice_days` gün içine giren ve geçen risk için sahibine
    tarih ve aşama başına bir kez bildirim."""
    from .. import notify
    if not app.enabled(M):
        return 0
    today = date.today()
    soon = (today + timedelta(days=int(policy(db, "risk.review_notice_days", 14)))).isoformat()
    n = 0
    for r in rows(db, "SELECT id, code, title, owner, review_date, status FROM tdr_supplier_risks WHERE status IN "
                      "('open','in_treatment','accepted') AND review_date IS NOT NULL AND review_date <= ?", (soon,)):
        late = str(r["review_date"]) < today.isoformat()
        if not r["owner"]:
            continue
        n += notify.enqueue(db, "risk.review_due", f"Risk gözden geçirme {'tarihi geçti' if late else 'yaklaşıyor'}: "
                            f"{r['code']}", f"{r['code']} ({r['title']}) için gözden geçirme tarihi {r['review_date']}. "
                            "Riski gözden geçirin: değişiklik varsa yeni değerlendirme, yoksa 'Gözden geçirildi' kaydı.",
                            users=[r["owner"]], link=f"#/r/supplier_risks/{r['id']}", object_type="supplier_risks",
                            object_id=r["id"],
                            dedupe=f"risk.review_due:{r['id']}:{r['review_date']}:{'late' if late else 'soon'}")
    return n


@reminder
def risk_action_reminders(db, app):
    """RSK-AN-25 (K-066): hedef tarihi geçen açık işleme faaliyeti için sahibine hedef tarih başına bir kez bildirim."""
    from .. import notify
    if not app.enabled(M):
        return 0
    n = 0
    for a in rows(db, """SELECT a.id, a.code, a.title, a.owner, a.due_date, r.code AS risk_code FROM tdr_risk_actions a
            JOIN tdr_supplier_risks r ON r.id=a.risk_id WHERE a.status IN ('open','in_progress') AND a.due_date < ?""",
                  (date.today().isoformat(),)):
        n += notify.enqueue(db, "risk_action.overdue", f"Risk işleme faaliyeti gecikti: {a['code']}",
                            f"{a['code']} {a['title']} (risk {a['risk_code']}) hedef tarihi {a['due_date']} geçti. "
                            "Faaliyeti tamamlayıp doğrulamaya gönderin ya da hedef tarihi gerekçesiyle güncelleyin.",
                            users=[a["owner"]], link=f"#/r/risk_actions/{a['id']}", object_type="risk_actions",
                            object_id=a["id"], dedupe=f"risk_action.overdue:{a['id']}:{a['due_date']}")
    return n


def expired_acceptances(db):
    """Gözden geçirme tarihi geçmiş kabul edilmiş riskler (RSK-AN-26, K-074)."""
    return rows(db, "SELECT id, code, title, owner, review_date FROM tdr_supplier_risks WHERE status='accepted' AND "
                    "review_date IS NOT NULL AND review_date < ? ORDER BY review_date, code", (date.today().isoformat(),))


@reminder
def acceptance_expiry(db, app):
    """RSK-AN-26 (K-074): kabulün gözden geçirme tarihi geçince `risk.acceptance_expiry` uygulanır. flag: risk yeniden
    değerlendirilmeli işaretlenir (bildirim flag_reassessment'tan); reopen: risk sistem kararıyla (değiştirilemez karar
    kaydı, gerekçeli) Açık durumuna döner ve işaretlenir; remind: yalnızca risk_review_reminders bildirimi."""
    if not app.enabled(M):
        return 0
    mode = policy(db, "risk.acceptance_expiry", "flag")
    if mode not in ("flag", "reopen"):
        return 0
    n = 0
    for r in expired_acceptances(db):
        reason = f"Kabulün gözden geçirme tarihi ({r['review_date']}) geçti; kabul yeniden değerlendirilip yenilenmeli"
        if mode == "reopen":
            current = crud.get(db, RISKS, r["id"])
            rationale = (f"Kabulün gözden geçirme tarihi {r['review_date']} geçti; risk.acceptance_expiry=reopen "
                         "politikası gereği sistem tarafından yeniden açıldı (RSK-AN-26)")
            decision_id = decide(db, current, {**current, "status": "open"}, {"decision_rationale": rationale}, SYSTEM)
            crud.update(db, RISKS, r["id"], {"status": "open"}, SYSTEM)
            audit.log(db, SYSTEM, "DECIDE", RISKS.name, r["id"], {"to_status": "open", "decision_id": decision_id,
                                                                  "neden": "acceptance_expired"})
        n += int(flag_reassessment(db, r["id"], reason, dedupe=f"risk.acceptance_expired:{r['id']}:{r['review_date']}"))
    return n


# ------------------------------------------------------------------ yönetim raporu (RSK-AN-55)

def report_data(db, company_id=None, principal=None):
    """Tarihli risk raporu içeriği (ISO 31000 6.7). Kararlar, değerlendirmeler ve iştah sürümleri değiştirilemez
    kayıtlardır; rapor bunların o günkü hâlini derler. Gizli şirket riskleri (RSK-AN-56) görmeyen kişinin raporuna
    girmez; sayılar görünen risklerden hesaplanır."""
    where, params = (["r.company_id=?"], [company_id]) if company_id else ([], [])
    vis, vis_params = visible_sql(db, principal)
    if vis:
        where, params = where + [vis[5:]], params + vis_params
    scope = "".join(f" AND {w}" for w in where)
    risks = rows(db, f"SELECT r.* FROM tdr_supplier_risks r WHERE r.status IN ('open','in_treatment','accepted'){scope} "
                     "ORDER BY r.code", params)
    tol = tolerances(db)
    profile = profile_of(db, risks, tol)
    today = date.today().isoformat()
    brief = ("id", "code", "title", "owner", "category", "status", "risk_level", "inherent_score", "residual_score",
             "appetite", "review_date")
    pick = lambda r: {**{k: r[k] for k in brief}, "tolerance": tol.get(r["category"])}  # noqa: E731
    accepted = rows(db, f"""SELECT r.id, r.code, r.title, r.owner, r.residual_score, r.appetite, r.review_date,
        d.decided_at, d.actor, d.rationale, d.exception_rationale, d.tolerance_reference FROM tdr_supplier_risks r
        JOIN tdr_risk_decisions d ON d.id=(SELECT MAX(x.id) FROM tdr_risk_decisions x WHERE x.risk_id=r.id)
        WHERE r.status='accepted'{scope} ORDER BY r.code""", params)
    company = one(db, "SELECT id, code, name FROM tdr_companies WHERE id=?", (company_id,)) if company_id else None
    return {
        "as_of": today, "generated_at": str(utcnow()), "company": company,
        "summary": {"total": len(risks), "above_appetite": sum(1 for r in risks if is_above_appetite(r)),
                    "above_tolerance": profile["above_tolerance"],
                    "unassessed": sum(1 for r in risks if is_unassessed(r)),
                    "needs_reassessment": sum(1 for r in risks if r["needs_reassessment"]),
                    "review_overdue": sum(1 for r in risks if r["review_date"] and str(r["review_date"]) < today),
                    "accepted": len(accepted), "opportunities": sum(1 for r in risks if r["risk_type"] == "opportunity")},
        "levels": profile["levels"], "level_bounds": policy(db, "risk.levels", LEVELS),
        "heat": profile["heat"], "heat_residual": profile["heat_residual"],
        "appetite": rows(db, "SELECT code, category, appetite, tolerance, appetite_tl, statement, version, approved_by, "
                             "approved_on, review_date FROM tdr_risk_appetites WHERE active=1 AND status='approved' "
                             "ORDER BY category"),
        "above_appetite": [pick(r) for r in risks if is_above_appetite(r)],
        "above_tolerance": [pick(r) for r in risks if is_above_tolerance(r, tol.get(r["category"]))],
        "top": [pick(r) for r in sorted(risks, key=lambda r: -(float(r["residual_score"]) if r["residual_score"] is not None
                                                               else r["inherent_score"] or 0))[:15]],
        "accepted": accepted,
        "actions_overdue": rows(db, f"""SELECT a.code, a.title, a.owner, a.due_date, a.status, r.code AS risk_code
            FROM tdr_risk_actions a JOIN tdr_supplier_risks r ON r.id=a.risk_id WHERE a.status IN ('open','in_progress')
            AND a.due_date < ?{scope} ORDER BY a.due_date""", [today] + params),
        "kri_red": rows(db, f"""SELECT k.code, k.name, k.last_value, k.unit, k.last_measured_at, r.code AS risk_code
            FROM tdr_kris k JOIN tdr_supplier_risks r ON r.id=k.risk_id WHERE k.active=1 AND k.last_status='red'{scope}
            ORDER BY k.code""", params),
        "categories": {o["value"]: o["label"] for o in category_options(db)},      # RSK-AN-07: o günkü adlar
        "cycles": [cycle_progress(db, x, [vis[5:]] if vis else (), vis_params, principal=principal) for x in rows(
            db, "SELECT * FROM tdr_risk_cycles WHERE status IN ('open','closed')"
                + (" AND (company_id=? OR company_id IS NULL)" if company_id else "") + " ORDER BY period_end DESC",
            [company_id] if company_id else [])[:6]],
        "quant": rows(db, f"""SELECT r.code, r.title, r.ale, r.category FROM tdr_supplier_risks r WHERE r.ale IS NOT NULL
            AND r.status IN ('open','in_treatment','accepted'){scope} ORDER BY r.ale DESC""", params)[:10],
    }


def risk_report(c):
    authz.check(c.principal, RISKS, "read")
    company = c.query.get("company_id")
    if company and not str(company).isdigit():
        raise crud.Invalid("company_id: sayı olmalı")
    return report_data(c.db, int(company) if company else None, c.principal)


def seal_report(c):
    """Raporu tarihli ve değiştirilemez olarak saklar; içeriğin SHA-256 özeti kayıttadır."""
    authz.require_human(c.principal)
    authz.check(c.principal, REPORTS, "write")
    company = c.body.get("company_id")
    if company is not None and type(company) is not int:
        raise crud.Invalid("company_id: sayı olmalı")
    content = report_data(c.db, company, c.principal)
    text = json.dumps(content, ensure_ascii=False, sort_keys=True, default=str)
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    note = (c.body.get("note") or "").strip()[:2000] or None
    title = (str(c.body.get("title") or "").strip() or
             f"Risk raporu {content['as_of']}" + (f" — {content['company']['name']}" if content["company"] else ""))[:300]
    code = crud.next_code(c.db, REPORTS)
    record_id = c.db.execute(
        "INSERT INTO tdr_risk_reports (code, title, company_id, as_of, note, content_json, sha256, created_by, created_at) "
        "VALUES (?,?,?,?,?,?,?,?,?)", (code, title, company, content["as_of"], note, text, digest, c.principal.username,
                                       utcnow())).lastrowid
    audit.log(c.db, c.principal, "CREATE", REPORTS.name, record_id, {"code": code, "sha256": digest, "company_id": company})
    return 201, {"id": record_id, "code": code, "sha256": digest}


def report_content(c):
    authz.check(c.principal, REPORTS, "read")
    row = crud.get(c.db, REPORTS, c.params["id"])
    if not _report_readable(c.principal, row, c.db):                       # RSK-AN-56 (K-075)
        raise crud.NotFound(f"{REPORTS.label}: kayıt bulunamadı")
    valid = hashlib.sha256(row["content_json"].encode("utf-8")).hexdigest() == row["sha256"]
    return {**{k: v for k, v in row.items() if k != "content_json"}, "valid": valid,
            "report": json.loads(row["content_json"])}


def register(app):
    app.route("PATCH", API + "/supplier_risks/{id}", update_risk)
    app.route("POST", API + "/supplier_risks/{id}/assessments", assess)
    app.route("POST", API + "/supplier_risks/{id}/review", review_risk)
    app.route("GET", API + "/supplier_risks/{id}/context", risk_context)
    app.route("GET", API + "/risks/overview", overview)
    app.route("GET", API + "/risks/report", risk_report)
    app.route("POST", API + "/risk_reports", seal_report)
    app.route("GET", API + "/risk_reports/{id}/content", report_content)
    app.route("GET", API + "/risk_cycles/{id}/context", cycle_context)
    app.route("GET", API + "/kris/{id}/schedule", kri_schedule)
    app.route("GET", API + "/risk_appetites/{id}/affected", appetite_affected)
    app.route("POST", API + "/risk_appetites/{id}/apply", apply_appetite)
    app.route("POST", API + "/risk_appetites/{id}/decide", decide_appetite)
    app.route("GET", API + "/risk_appetites/{id}/versions", appetite_versions)
    _incidents.register(app)
    guard_linked()                  # RSK-AN-56 (K-075): diğer modüllerin riske bağlı kaynakları ve denetim izi
    guard_audit_log()


DEFAULT_POLICIES = (
    ("risk.levels", LEVELS, "Risk seviyesi üst sınırları (olasılık × etki puanına göre): düşük, orta, yüksek, kritik. "
     "Artan tamsayılar, kritik 25; değişince kayıtlı risklerin seviyesi yeniden hesaplanır"),
    ("risk.default_appetite", 9, "Kategorisinin iştah beyanı yoksa yeni riskin iştah eşiği (1–25)"),
    ("risk.max_mitigation_pct", MAX_MITIGATION_PCT, "Değerlendirmede azaltıcı önlemlerin toplam katkısının üst sınırı "
     "(%, 1–100): artık risk önlem beyanıyla bu orandan fazla düşürülemez"),
    ("risk.mitigation_weights", MITIGATION_WEIGHTS, "Değerlendirmede azaltıcı önlem katkıları (%): düşük, orta, yüksek "
     "katkılı önlem ve kısmen etkili önlemin aldığı oran (partial_pct). 1–100, düşük ≤ orta ≤ yüksek"),
    ("risk.above_tolerance_acceptance", "block", "Artık riski kategorinin toleransını aşan riskin kabulü: block (kabul "
     "edilemez, risk işlenir) veya senior_approval (değerlendirmeyi yapandan farklı Yönetici, üst yönetim onayının "
     "dayanağıyla kabul eder)"),
    ("risk.review_months", REVIEW_MONTHS, "Risk seviyesine göre en uzun gözden geçirme aralığı (ay, 1–36; kritik ≤ "
     "yüksek ≤ orta ≤ düşük). Yeni riskin varsayılan gözden geçirme tarihi ve 'değişiklik yok' kaydının sonraki tarihi"),
    ("risk.review_notice_days", 14, "Risk gözden geçirme tarihinden kaç gün önce sahibine bildirim gider (1–90)"),
    ("kri.grace_days", 10, "KRİ ölçüm dönemi bittikten sonra ölçüm için tanınan süre (gün, 0–60); aşılınca ölçüm "
     "gecikmiş sayılır"),
    ("risk.acceptance_expiry", "flag", "Kabul edilmiş riskin gözden geçirme tarihi geçince (RSK-AN-26, K-074): remind "
     "(yalnızca gözden geçirme hatırlatması; risk kabul edilmiş kalır), flag (varsayılan: risk 'yeniden "
     "değerlendirilmeli' işaretlenir, sahibine bildirim gider; kabul yeniden açılıp değerlendirilerek yenilenir) veya "
     "reopen (risk sistem kararıyla kendiliğinden Açık durumuna döner). Tarih geçmeden 'Gözden geçirildi' kaydı kabulü "
     "yeni tarihe taşır"),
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
                     "risk.max_mitigation_pct": _range_rule(1, 100, "Önlem katkısı üst sınırı (%)"),
                     "risk.mitigation_weights": _weights_rule,
                     "risk.above_tolerance_acceptance": choice_rule(("block", "senior_approval"), "Tolerans üstü kabul"),
                     "risk.review_months": keyed_ints_rule(("critical", "high", "medium", "low"), 1, 36,
                                                           "Gözden geçirme aralığı (ay)", ascending=True),
                     "risk.review_notice_days": int_rule(1, 90, "Gözden geçirme bildirimi (gün)"),
                     "kri.grace_days": int_rule(0, 60, "KRİ ölçüm ek süresi (gün)"),
                     "risk.acceptance_expiry": choice_rule(("remind", "flag", "reopen"), "Süresi dolan kabul")})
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
                   (code, json.dumps(value, ensure_ascii=False), description))
    _incidents.seed(db)
    # RSK-AN-01 öncesi onaylı beyanların ilk sürümü (geçmiş için başlangıç noktası)
    db.execute("UPDATE tdr_risk_appetites SET version=1 WHERE version IS NULL AND status='approved'")
    for a in rows(db, "SELECT id FROM tdr_risk_appetites a WHERE status='approved' AND NOT EXISTS (SELECT 1 FROM "
                      "tdr_risk_appetite_versions v WHERE v.appetite_id=a.id)"):
        _record_version(db, a["id"], "Sürüm geçmişi başlangıcı (önceki kayıt)")
    if not one(db, "SELECT id FROM tdr_risk_criteria LIMIT 1"):     # öneri ölçek; kurum kendi eşikleriyle değiştirir
        for level, label, description, frequency in LIKELIHOOD:
            db.execute("INSERT INTO tdr_risk_criteria (dimension, level, label, description, frequency) VALUES (?,?,?,?,?)",
                       ("likelihood", level, label, description, frequency))
        for level, label, financial, operational, reputational, legal in IMPACT:
            db.execute("INSERT INTO tdr_risk_criteria (dimension, level, label, financial, operational, reputational, "
                       "legal) VALUES (?,?,?,?,?,?,?)", ("impact", level, label, financial, operational, reputational, legal))


# ------------------------------------------------------------------ risk taksonomisi (RSK-AN-07, K-075)
# Kategori listesi kurumun kararıdır: `risk.categories` politikası sıralı {"code", "label", "active"} listesidir.
# Varsayılan bugünkü 15 kategori ve Türkçe adlarıdır. Yerleşik kodlar listeden çıkarılamaz (modüller bu kodlarla risk
# açar: istisna → compliance, VKED ve veri varlığı → privacy, CMDB kuralı → technology, anket sorusu); pasif yapılabilir.
# Politikaya bir kez kaydedilmiş kod da çıkarılamaz, yalnızca pasif olur. Pasif kategori yeni kayıtta ve kategori
# değişikliğinde seçilemez; kayıtlı riskler, senaryolar ve beyanlar kategorisini korur.

from ..db import fold  # noqa: E402
from .core import POLICY_DB_RULES  # noqa: E402

CATEGORY_CODE = r"[a-z][a-z0-9_]{1,39}"
CATEGORY_TABLES = (("tdr_supplier_risks", "category"), ("tdr_risk_catalog", "category"), ("tdr_risk_appetites", "category"),
                   ("tdr_survey_questions", "risk_category"))
AUTOMATIC_ORIGINS = ("survey", "cmdb:", "exception:", "data_table:", "dpia:")   # kategoriyi modülün koyduğu riskler


def default_categories():
    """Bugünkü 15 kategori ve Türkçe adları (labels.py), hepsi etkin."""
    from ..labels import CHOICES
    return [{"code": c, "label": CHOICES["category"][c], "active": True} for c in CATEGORIES]


def _categories_rule(value):
    import re
    if not isinstance(value, list) or not 1 <= len(value) <= 100:
        raise crud.Invalid("Değer 1–100 kategorilik sıralı liste olmalı: [{\"code\": \"strategic\", \"label\": \"Stratejik\", "
                           "\"active\": true}, ...]")
    codes, labels = set(), set()
    for item in value:
        if not isinstance(item, dict) or set(item) != {"code", "label", "active"}:
            raise crud.Invalid("Her kategori {\"code\": kod, \"label\": ad, \"active\": true/false} biçiminde olmalı")
        code, label = item["code"], item["label"]
        if not isinstance(code, str) or not re.fullmatch(CATEGORY_CODE, code):
            raise crud.Invalid(f"{code}: kod küçük harfle başlar; küçük harf, rakam ve alt çizgiden oluşur (2–40 karakter)")
        if code in codes:
            raise crud.Invalid(f"{code}: kod listede bir kez yer alır")
        if not isinstance(label, str) or not 2 <= len(label.strip()) <= 60:
            raise crud.Invalid(f"{code}: ad 2–60 karakter olmalı")
        if fold(label.strip()) in labels:
            raise crud.Invalid(f"{label}: ad listede bir kez yer alır (içe aktarım adla eşleştirir)")
        if type(item["active"]) is not bool:
            raise crud.Invalid(f"{code}: active true veya false olmalı")
        codes.add(code)
        labels.add(fold(label.strip()))
    if not any(item["active"] for item in value):
        raise crud.Invalid("En az bir kategori etkin olmalı")
    missing = [c for c in CATEGORIES if c not in codes]
    if missing:
        raise crud.Invalid("Yerleşik kategoriler listeden çıkarılamaz, yalnızca pasif yapılabilir (modüller bu kodlarla risk "
                           "açar): " + ", ".join(missing))


def _categories_db_rule(db, value):
    """Politikada kayıtlı kod ve kayıtlarda kullanılan kod listeden çıkarılamaz (pasif yapılabilir)."""
    codes = {item["code"] for item in value}
    kept = set()
    row = one(db, "SELECT value_json FROM tdr_policies WHERE code='risk.categories'")
    if row:
        try:
            kept |= {i["code"] for i in json.loads(row["value_json"]) if isinstance(i, dict) and "code" in i}
        except (TypeError, ValueError):
            pass
    for table, column in CATEGORY_TABLES:
        if db.columns(table):
            kept |= {r["c"] for r in rows(db, f"SELECT DISTINCT {column} AS c FROM {table} WHERE {column} IS NOT NULL")}
    missing = sorted(kept - codes)
    if missing:
        raise crud.Invalid("Kaydedilmiş veya kayıtlarda kullanılan kategori listeden çıkarılamaz, yalnızca pasif yapılabilir "
                           "(\"active\": false): " + ", ".join(missing))


def category_options(db):
    """Kurumun risk kategorileri [{"value", "label", "active"}] (`risk.categories`); geçersiz veya eksik değerde
    yerleşik liste."""
    value = policy(db, "risk.categories", None)
    try:
        _categories_rule(value)
    except crud.Invalid:
        value = default_categories()
    return [{"value": i["code"], "label": i["label"].strip(), "active": i["active"]} for i in value]


def category_label(db, code, cache=None):
    """Kategorinin kurumdaki adı (İşlerim, takvim, sağlık kontrolü, arama, rapor)."""
    return crud.option_label(db, RISKS, "category", code, cache)


def _automatic(data, current):
    """Kategoriyi kişi değil modülün koyduğu yeni risk (anket sinyali, CMDB kuralı, politika istisnası, veri varlığı,
    VKED): yerleşik kod pasif olsa da risk açılır; kişinin seçtiği kategori (form, API, içe aktarım, BİA) etkin olmalı."""
    return current is None and str(data.get("origin_ref") or "").startswith(AUTOMATIC_ORIGINS)


for _res in (CATALOG, RISKS, APPETITES, APPETITE_VERSIONS):
    _res.choices["category"] = category_options
RISKS.inactive_ok = _automatic


# ------------------------------------------------------------------ gizli müşteri riskleri (RSK-AN-56, K-075)
# `risk.confidential_companies` (varsayılan boş: kural kapalı) şirket kodlarıdır. Bu şirketlerin riskleri ve riskin
# içeriğini gösteren alt kayıtları (değerlendirme, karar, faaliyet, KRİ ve ölçümü, gözden geçirme, anket sinyali bağı,
# nicel analiz, bağlı kayıp olayı, RCSA kalemi, CI / BİA / hedef / kontrol / veri varlığı bağı) yalnızca Yönetici,
# Tedarikçi Yöneticisi, riskin sahibi ve riskin biriminin kullanıcıları görür. Görmeyen kişi için risk yok sayılır:
# listede ve aramada çıkmaz, tek kayıt 404 döner, sayılar ve toplamlar yalnızca görünen kayıtlardan hesaplanır.

CONFIDENTIAL_ROLES = ("ADMIN", "SUPPLIER_MANAGER")


def confidential_company_ids(db):
    codes = policy(db, "risk.confidential_companies", [])
    codes = [c for c in codes if isinstance(c, str)][:200] if isinstance(codes, list) else []
    if not codes:
        return []
    return [r["id"] for r in rows(db, f"SELECT id FROM tdr_companies WHERE code IN ({','.join('?' * len(codes))}) "
                                      "ORDER BY id", codes)]


def hidden_risks(db, principal):
    """Kişinin göremediği risklerin alt sorgusu (SQL, parametreler); kural kapalıysa veya kişi görüyorsa None. Sistem
    işi (principal None) her şeyi görür. Birim: kişinin birimleri (birim hiyerarşisi açıksa alt birimleri de)."""
    if principal is None or principal.role in CONFIDENTIAL_ROLES:
        return None
    ids = confidential_company_ids(db)
    if not ids:
        return None
    sql = (f"SELECT h.id FROM tdr_supplier_risks h WHERE h.company_id IN ({','.join('?' * len(ids))}) "
           "AND COALESCE(h.owner, '') <> ?")                 # sahipsiz gizli risk de gizlidir
    params = [*ids, principal.username or ""]
    units = sorted(crud.unit_reach(db, principal))
    if units:
        sql += f" AND (h.org_unit_id IS NULL OR h.org_unit_id NOT IN ({','.join('?' * len(units))}))"
        params += units
    return sql, params


# Saklanan ve sonradan süzülemeyen çıktı (otomatik kontrol sonucu, icra anındaki kontrol tanımı) herkesin göreceği
# görünümle yazılır: gizli şirketin riski hiç girmez.
ANYONE = authz.Principal("", "VIEWER", "system")


def shared_sql(db, column="r.id", nullable=False):
    """Herkese açık görünüm koşulu (" AND ...", parametreler): kural açıkken gizli şirketlerin riskleri çıkar."""
    return visible_sql(db, ANYONE, column, nullable)


def visible_sql(db, principal, column="r.id", nullable=False):
    """Sorguya eklenecek görünürlük koşulu (" AND ...", parametreler); kural kapalıysa veya kişi görüyorsa ("", []).
    `column`: risk kimliği sütunu; `nullable`: riske bağlı olmayan kayıt (boş sütun) görünür kalır."""
    hidden = hidden_risks(db, principal)
    if hidden is None:
        return "", []
    cond = f"{column} NOT IN ({hidden[0]})"
    return " AND " + (f"({column} IS NULL OR {cond})" if nullable else cond), list(hidden[1])


def can_see(db, principal, risk_id):
    hidden = hidden_risks(db, principal) if risk_id is not None else None
    if hidden is None:
        return True
    return not one(db, f"SELECT 1 AS x FROM tdr_supplier_risks z WHERE z.id=? AND z.id IN ({hidden[0]})",
                   (risk_id, *hidden[1]))


def require_visible(db, principal, risk_id, label=None):
    """Gizli risk ve alt kaydı görmeyen kişiye yokmuş gibi davranılır (404; varlığı da sızdırılmaz)."""
    if not can_see(db, principal, risk_id):
        raise crud.NotFound(f"{label or RISKS.label}: kayıt bulunamadı")


def frozen_visible(db, principal, cycle):
    """Dondurulmuş dönem sonucu (sayılar, profil) kişiye gösterilir mi: kural kapalıysa veya kişi görüyorsa evet;
    değilse yalnızca gizli olmayan tek bir şirketin dönemi (tüm şirketleri kapsayan dönem gizli riskleri de sayar)."""
    if hidden_risks(db, principal) is None:
        return True
    return cycle.get("company_id") is not None and cycle["company_id"] not in confidential_company_ids(db)


def visible_ids(db, principal, ids):
    """Verilen risk kimliklerinden kişinin görebildikleri (bellekteki listeleri süzmek için)."""
    ids = [i for i in dict.fromkeys(ids) if i is not None]
    hidden = hidden_risks(db, principal)
    if hidden is None or not ids:
        return set(ids)
    blocked = {r["id"] for r in rows(db, hidden[0], hidden[1])}
    return {i for i in ids if int(i) not in blocked}


def _risk_guard(column, nullable, via_kri=False):
    """Kaynağın satır süzgeci ve tek kayıt okuma kuralı: gizli riskin alt kaydı listede çıkmaz, açılınca 404."""
    def row_filter(principal, db):
        if via_kri:
            hidden = hidden_risks(db, principal)
            return None if hidden is None else (
                f"{column} NOT IN (SELECT k.id FROM tdr_kris k WHERE k.risk_id IN ({hidden[0]}))", hidden[1])
        sql, params = visible_sql(db, principal, column, nullable)
        return (sql[5:], params) if sql else None

    def can_read(principal, record, db=None):
        if principal is None or principal.role in CONFIDENTIAL_ROLES:
            return True
        if db is None:                  # veritabanı verilmeden çağrılırsa temkinli: görünmez say
            return False
        risk_id = record.get(column)
        if via_kri and risk_id is not None:
            kri = one(db, "SELECT risk_id FROM tdr_kris WHERE id=?", (risk_id,))
            risk_id = kri["risk_id"] if kri else None
        return can_see(db, principal, risk_id)

    row_filter.needs_db = True
    can_read.risk_guard = True
    return row_filter, can_read


def _guard_before_save(res, column, via_kri=False):
    """Gizli riske bağlanan yeni veya değişen alt kayıt: görmeyen kişi için 404 (riskin varlığı yazma hatasıyla da
    sızdırılmaz). Kaynağın kendi kuralı ardından çalışır."""
    original = res.before_save

    def before_save(db, data, current, principal):
        target = data.get(column)
        if target is not None and (current is None or target != current.get(column)) \
                and hidden_risks(db, principal) is not None:
            # kural açıkken gizli risk ile olmayan risk aynı yanıtı alır (404): yanıttan varlık çıkarılamaz
            label = KRIS.label if via_kri else RISKS.label
            risk_id = target
            if via_kri:
                kri = one(db, "SELECT risk_id FROM tdr_kris WHERE id=?", (target,))
                risk_id = kri["risk_id"] if kri else None
            if risk_id is None or not one(db, "SELECT 1 AS x FROM tdr_supplier_risks WHERE id=?", (risk_id,)):
                raise crud.NotFound(f"{label}: kayıt bulunamadı")
            require_visible(db, principal, risk_id, label)
        if original:
            original(db, data, current, principal)
    before_save.risk_guard = True
    res.before_save = before_save


def _reports_filter(principal, db):
    """Mühürlü risk raporunun içeriği değiştirilemediği için süzülemez: kural açıkken tüm şirketleri kapsayan ve gizli
    şirketin raporu yalnızca Yönetici ve Tedarikçi Yöneticisine açıktır."""
    if principal is None or principal.role in CONFIDENTIAL_ROLES:
        return None
    ids = confidential_company_ids(db)
    if not ids:
        return None
    return f"company_id IS NOT NULL AND company_id NOT IN ({','.join('?' * len(ids))})", ids


_reports_filter.needs_db = True


def _report_readable(principal, record, db=None):
    if principal is None or principal.role in CONFIDENTIAL_ROLES:
        return True
    if db is None:
        return False
    ids = confidential_company_ids(db)
    return not ids or (record.get("company_id") is not None and record["company_id"] not in ids)


REPORTS.row_filter, REPORTS.can_read = _reports_filter, _report_readable
# Riskin kendisi ve risk modülünün alt kayıtları; diğer modüllerin bağ tabloları `guard_linked` ile (register)
RISKS.row_filter, RISKS.can_read = _risk_guard("id", False)
for _res in (ASSESSMENTS, DECISIONS, ACTIONS, KRIS, REVIEWS, SIGNAL_LINKS):
    _res.row_filter, _res.can_read = _risk_guard("risk_id", False)
    _guard_before_save(_res, "risk_id")
KRI_VALUES.row_filter, KRI_VALUES.can_read = _risk_guard("kri_id", False, via_kri=True)
KRI_CORRECTIONS.row_filter, KRI_CORRECTIONS.can_read = _risk_guard("kri_id", False, via_kri=True)    # K-074 düzeltmeleri
_guard_before_save(KRI_VALUES, "kri_id", via_kri=True)
# riske bağlı olmayabilen ama bağlıyken riskin içeriğini taşıyan kayıtlar (kayıp olayı, RCSA kalemi)
LINKED_NULLABLE = ("loss_events", "rcsa_items")
# bağımsız kayıtlar (bulgu, politika istisnası, CI maruziyeti, VKED): kayıt görünür, risk bağı görmeyen kişide "#kimlik"
INDEPENDENT = ("findings", "policy_exceptions", "ci_exposures", "dpias")


def guard_linked():
    """Diğer modüllerin riske bağlı kaynakları (yüklendikten sonra): bağ tabloları ve riskin alt kayıtları gizli riskte
    görünmez. Bir kez uygulanır."""
    from ..schema import RESOURCES
    for res in list(RESOURCES.values()):
        if res in (RISKS, REPORTS) or res.name in INDEPENDENT or getattr(res.can_read, "risk_guard", False):
            continue
        refs = [f for f, c in res.columns.items() if c.ref == RISKS.table]
        if not refs or res.row_filter is not None or res.can_read is not None:
            continue
        column = refs[0]
        nullable = not res.columns[column].not_null
        if nullable and res.name not in LINKED_NULLABLE:
            continue
        res.row_filter, res.can_read = _risk_guard(column, nullable)
        _guard_before_save(res, column)


# Denetim izinde (Denetçi okur) gizli riskin ve doğrudan alt kayıtlarının satırları da görünmez
AUDIT_CHILDREN = (("risk_actions", "tdr_risk_actions"), ("kris", "tdr_kris"), ("risk_assessments", "tdr_risk_assessments"),
                  ("risk_reviews", "tdr_risk_reviews"), ("loss_events", "tdr_loss_events"))


def _audit_filter(principal, db):
    hidden = hidden_risks(db, principal)
    if hidden is None:
        return None
    ids = f"SELECT x.id FROM ({hidden[0]}) x"
    parts = [f"(object_type='supplier_risks' AND object_id IN (SELECT CAST(x.id AS TEXT) FROM ({hidden[0]}) x))"]
    params = list(hidden[1])
    for kind, table in AUDIT_CHILDREN:
        parts.append(f"(object_type='{kind}' AND object_id IN (SELECT CAST(c.id AS TEXT) FROM {table} c "
                     f"WHERE c.risk_id IN ({ids})))")
        params += hidden[1]
    return "NOT (" + " OR ".join(parts) + ")", params


_audit_filter.needs_db = True


def guard_audit_log():
    from ..schema import RESOURCES
    log = RESOURCES.get("audit_log")
    if log is not None and log.row_filter is None:
        log.row_filter = _audit_filter


def _confidential_rule(db, value):
    if not isinstance(value, list) or len(value) > 200 or len(set(map(str, value))) != len(value) \
            or any(not isinstance(v, str) for v in value):
        raise crud.Invalid("Değer şirket kodlarının listesi olmalı (ör. [\"SRK-0003\"]); boş liste kuralı kapatır")
    if value:
        found = {r["code"] for r in rows(db, f"SELECT code FROM tdr_companies WHERE code IN ({','.join('?' * len(value))})",
                                         value)}
        missing = [v for v in value if v not in found]
        if missing:
            raise crud.Invalid("Şirket bulunamadı (Şirketler ekranındaki kodu yazın): " + ", ".join(missing))


DEFAULT_POLICIES += (
    ("risk.categories", default_categories(), "Risk kategorileri (sıralı liste): code kod, label ekrandaki ad, active "
     "etkin mi. Yerleşik ve bir kez kaydedilmiş kod çıkarılamaz, pasif yapılır; pasif kategori yeni riskte, senaryoda ve "
     "iştah beyanında seçilemez, kayıtlı riskler kategorisini korur (RSK-AN-07, K-075)"),
    ("risk.confidential_companies", [], "Riskleri gizli tutulan şirketlerin kodları (ör. müşteri şirketleri). Bu "
     "şirketlerin riskleri ve alt kayıtları yalnızca Yönetici, Tedarikçi Yöneticisi, risk sahibi ve riskin biriminin "
     "kullanıcılarına görünür; sayılar görünen kayıtlardan hesaplanır. Boş liste: herkes görür (RSK-AN-56, K-075)"),
)
POLICY_RULES["risk.categories"] = _categories_rule
POLICY_DB_RULES["risk.categories"] = _categories_db_rule
POLICY_DB_RULES["risk.confidential_companies"] = _confidential_rule


from . import incidents as _incidents  # noqa: E402  (olay, kayıp, KVKK ihlali, RCSA, nicel risk; K-027)
