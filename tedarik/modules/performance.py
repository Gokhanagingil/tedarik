"""Performans: SLA tanımı ve ölçümü, kriter bazlı değerlendirme (scorecard), performans olay günlüğü."""
from .. import audit, auth as authz, crud
from ..db import one, rows, today, utcnow
from ..http import API
from ..schema import RESOURCES, Resource, fk
from . import firms
from .core import engagement_or_supplier, engagement_units, via

M = "performance"

SLAS = Resource("sla_definitions", "SLA Tanımları", {
    "engagement_id": fk("engagements"), "code": "TEXT NOT NULL", "name": "TEXT NOT NULL",
    "unit": "TEXT NOT NULL DEFAULT 'percent'", "target_value": "REAL NOT NULL",
    "direction": "TEXT NOT NULL DEFAULT 'higher_better'", "period": "TEXT NOT NULL DEFAULT 'monthly'",
    "active": "INTEGER NOT NULL DEFAULT 1"},
    module=M, unique=(("engagement_id", "code"),), machine="r", code_prefix="SLA",
    enums={"unit": ("percent", "hours", "minutes", "count"), "direction": ("higher_better", "lower_better"),
           "period": ("monthly", "quarterly", "yearly")})

MEASUREMENTS = Resource("sla_measurements", "SLA Ölçümleri", {
    "sla_id": fk("sla_definitions"), "period_start": "DATE NOT NULL", "actual_value": "REAL NOT NULL",
    "met": "INTEGER NOT NULL", "source": "TEXT NOT NULL DEFAULT 'manual'", "note": "TEXT",
    "recorded_by": "TEXT NOT NULL", "recorded_at": "TIMESTAMP NOT NULL"},
    module=M, write="write", unique=(("sla_id", "period_start"),), search=(), machine="rw",
    readonly=("met", "recorded_by", "recorded_at"), enums={"source": ("manual", "import", "mcp")})

Resource("review_criteria", "Değerlendirme Kriterleri", {
    "code": "TEXT NOT NULL UNIQUE", "name": "TEXT NOT NULL", "weight": "INTEGER NOT NULL DEFAULT 1",
    "active": "INTEGER NOT NULL DEFAULT 1"}, module=M, write="admin", code_prefix="KRT")

# PRF-AN-11: değerlendirme taslakta düzenlenir, "Tamamla" ile kapanır ve puanlarıyla birlikte değişmez olur
# (veritabanı kilidi). Düzeltme, öncekinin yerine geçen gerekçeli yeni değerlendirmeyle yapılır; karnede yalnızca
# tamamlanmış ve yerine yenisi geçmemiş değerlendirmeler sayılır. Eski kayıtlar (sütun eklenmeden önce) tamamlanmış sayılır.
REVIEWS = Resource("performance_reviews", "Performans Değerlendirmeleri", {
    "supplier_id": fk("suppliers"), "engagement_id": fk("engagements", False), "period_start": "DATE NOT NULL",
    "period_end": "DATE NOT NULL", "comment": "TEXT", "reviewer": "TEXT NOT NULL",
    "status": "TEXT NOT NULL DEFAULT 'completed'", "completed_at": "TIMESTAMP",
    "supersedes_id": fk("performance_reviews", False), "correction_reason": "TEXT", "created_at": "TIMESTAMP NOT NULL"},
    module=M, write="write", search=("comment",), readonly=("reviewer", "status", "completed_at"),
    locked_when="OLD.status = 'completed'", enums={"status": ("draft", "completed")})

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


def _machine_source(data, principal):
    """MCP anahtarı yalnızca kendi kaynağını beyan ederek yazar (KS GRC kuralı)."""
    if principal and principal.auth_type == "api_key" and data.get("source") != "mcp":
        raise crud.Forbidden("MCP anahtarı yalnızca source=mcp ile kayıt yazabilir")


def _measurement(db, data, current, principal):
    _machine_source(data, principal)
    merged = {**(current or {}), **data}
    sla = crud.get(db, SLAS, merged["sla_id"])
    higher = sla["direction"] == "higher_better"
    data["met"] = int(merged["actual_value"] >= sla["target_value"] if higher
                      else merged["actual_value"] <= sla["target_value"])
    data["recorded_by"] = principal.username if principal else "system"
    data["recorded_at"] = utcnow()


def _event(db, data, current, principal):
    _machine_source(data, principal)
    if current is None:
        data["recorded_by"] = principal.username if principal else "system"


def _own_draft(review, principal):
    """Taslağı yalnızca değerlendiren (veya Yönetici) değiştirir; tamamlanmış değerlendirme değişmez."""
    if review["status"] == "completed":
        raise crud.Conflict("Tamamlanmış değerlendirme ve puanları değiştirilemez; düzeltme için yerine geçen "
                            "yeni değerlendirme açın")
    if principal is not None and principal.role != "ADMIN" and principal.username != review["reviewer"]:
        raise crud.Forbidden("Taslak değerlendirmeyi yalnızca değerlendiren kişi değiştirir")


def _review(db, data, current, principal):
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


def complete_review(c):
    """Taslak değerlendirmeyi tamamlar: puanlarıyla birlikte değişmez olur; yerine geçtiği değerlendirme karnede
    artık sayılmaz."""
    authz.require_human(c.principal)
    authz.check(c.principal, REVIEWS, "write")
    review = crud.get(c.db, REVIEWS, c.params["id"])
    crud.check_scope(c.db, REVIEWS, c.principal, review)
    _own_draft(review, c.principal)
    scores = one(c.db, "SELECT COUNT(*) AS n FROM tdr_review_scores WHERE review_id=?", (review["id"],))["n"]
    if not scores:
        raise crud.Invalid("Tamamlamadan önce en az bir kriter puanı girin")
    now = utcnow()
    c.db.execute("UPDATE tdr_performance_reviews SET status='completed', completed_at=? WHERE id=?", (now, review["id"]))
    audit.log(c.db, c.principal, "COMPLETE", REVIEWS.name, review["id"],
              {"scores": scores, "supersedes_id": review["supersedes_id"]})
    return crud.get(c.db, REVIEWS, review["id"])


COUNTED_REVIEW = ("r.status='completed' AND NOT EXISTS (SELECT 1 FROM tdr_performance_reviews n "
                  "WHERE n.supersedes_id=r.id AND n.status='completed')")


MEASUREMENTS.before_save = _measurement
SLAS.scope = lambda db, record: engagement_units(db, record.get("engagement_id"))
MEASUREMENTS.scope = via("sla_definitions", "sla_id")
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
    review = one(c.db, """SELECT SUM(s.score * k.weight) AS weighted, SUM(k.weight) AS weights,
        COUNT(DISTINCT r.id) AS reviews FROM tdr_review_scores s
        JOIN tdr_performance_reviews r ON r.id=s.review_id JOIN tdr_review_criteria k ON k.id=s.criterion_id
        WHERE r.supplier_id=? AND r.period_end >= ? AND """ + COUNTED_REVIEW, (sid, since))
    weighted, weights = review.pop("weighted"), review.pop("weights")
    review["score"] = round(weighted / weights, 2) if weights else None
    events = rows(c.db, """SELECT event_type, COUNT(*) AS count FROM tdr_performance_events
        WHERE supplier_id=? AND occurred_at >= ? GROUP BY event_type""", (sid, since))
    return {"supplier_id": sid, "sla": sla, "review": review, "events": events}


def register(app):
    app.route("GET", API + "/suppliers/{id}/scorecard", scorecard)
    app.route("POST", API + "/performance_reviews/{id}/complete", complete_review)


def seed(db):
    criteria = RESOURCES["review_criteria"]
    for name, weight in (("Hizmet ve Ürün Kalitesi", 3), ("Zamanında Teslim", 3), ("İletişim ve Çözüm Hızı", 2),
                         ("Ticari Uyum", 1), ("Güvenlik ve Uyum", 2)):     # öneri; adla tekil, kod sunucuda
        if not one(db, "SELECT id FROM tdr_review_criteria WHERE name=?", (name,)):
            crud.insert(db, criteria, {"name": name, "weight": weight})
