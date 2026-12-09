"""Pano özeti: arayüzdeki kartların ve grafiklerin tek veri kaynağı. Kapalı modülün bölümü yanıtta yer almaz."""
from .. import auth as authz
from datetime import date

from ..db import one, rows, today
from ..http import API
from ..schema import RESOURCES
from .core import add_months, contract_warning_days, contracts_due, policy
from .firms import supplier_only

M = "dashboard"


def _count(db, column, table):
    return rows(db, f"SELECT {column} AS key, COUNT(*) AS count FROM {table} GROUP BY {column} ORDER BY count DESC")


def summary(c):
    authz.check(c.principal, RESOURCES["suppliers"], "read")
    db, data = c.db, {}
    suppliers = f"(SELECT * FROM tdr_suppliers WHERE {supplier_only()} AND merged_into_id IS NULL) s"   # K-044, K-064
    data["suppliers"] = {
        "total": one(db, f"SELECT COUNT(*) AS n FROM {suppliers}")["n"],
        "by_status": _count(db, "status", suppliers),
        "by_tier": _count(db, "tier", suppliers),
        "by_type": rows(db, """SELECT t.name AS key, COUNT(m.supplier_id) AS count FROM tdr_supplier_types t
            LEFT JOIN tdr_supplier_type_map m ON m.type_id=t.id GROUP BY t.id ORDER BY count DESC"""),
        "without_owner": one(db, "SELECT COUNT(*) AS n FROM tdr_suppliers WHERE owner IS NULL "
                                 f"AND status='active' AND {supplier_only()}")["n"],
        "firms": one(db, "SELECT COUNT(*) AS n FROM tdr_suppliers")["n"],
    }
    data["engagements"] = {
        "by_beneficiary": _count(db, "beneficiary", "tdr_engagements"),
        "by_unit": rows(db, """SELECT u.name AS key, COUNT(e.id) AS count FROM tdr_org_units u
            JOIN tdr_engagements e ON e.org_unit_id=u.id GROUP BY u.id ORDER BY count DESC"""),
        "without_owner": one(db, "SELECT COUNT(*) AS n FROM tdr_engagements WHERE business_owner IS NULL "
                                 "AND status='active'")["n"],
    }
    due = contracts_due(db)        # FRM-AN-29/31 (K-064): ihbar son günü ve contract.warning_days ufku
    data["contracts"] = {"ending": sum(1 for k in due if k["due_state"] == "expiring"),
                         "expired_open": sum(1 for k in due if k["due_state"] == "expired"),
                         "warning_days": contract_warning_days(db)}
    if c.app.enabled("performance"):
        sla = one(db, """SELECT COUNT(*) AS total, COALESCE(SUM(met), 0) AS met FROM tdr_sla_measurements
            WHERE period_start >= ?""", (today(months=-3),))
        sla["rate"] = round(100 * sla["met"] / sla["total"], 1) if sla["total"] else None
        from .performance import rate_thresholds
        sla["thresholds"] = rate_thresholds(db)            # PRF-AN-06 (K-074)
        data["sla_90d"] = sla
        data["events_90d"] = rows(db, """SELECT event_type AS key, COUNT(*) AS count FROM tdr_performance_events
            WHERE occurred_at >= ? GROUP BY event_type ORDER BY count DESC""", (today(months=-3),))
    if c.app.enabled("risks"):
        from .risks import above_appetite_sql, unassessed_sql, visible_sql     # tek tanım (RSK-AN-53, K-060)
        vis, vp = visible_sql(db, c.principal, "id")             # RSK-AN-56 (K-075): yalnızca görünen riskler sayılır
        data["risks"] = {
            "open": one(db, "SELECT COUNT(*) AS n FROM tdr_supplier_risks "
                            f"WHERE status IN ('open','in_treatment'){vis}", vp)["n"],
            "above_appetite": one(db, f"SELECT COUNT(*) AS n FROM tdr_supplier_risks WHERE {above_appetite_sql()}{vis}",
                                  vp)["n"],
            "unassessed": one(db, f"SELECT COUNT(*) AS n FROM tdr_supplier_risks WHERE {unassessed_sql()}{vis}", vp)["n"],
            "review_overdue": one(db, f"""SELECT COUNT(*) AS n FROM tdr_supplier_risks
                WHERE status IN ('open','in_treatment','accepted') AND review_date < ?{vis}""", (today(), *vp))["n"],
        }
    if c.app.enabled("surveys"):
        data["surveys"] = one(db, """SELECT COUNT(*) AS invited, COALESCE(SUM(CASE WHEN status='answered' THEN 1 ELSE 0 END), 0) AS answered
            FROM tdr_survey_invitations""")
        data["surveys"]["open_campaigns"] = one(db, "SELECT COUNT(*) AS n FROM tdr_survey_campaigns "
                                                    "WHERE status='open'")["n"]
        data["surveys"]["submitted"] = one(db, "SELECT COUNT(*) AS n FROM tdr_survey_responses "
                                               "WHERE status='submitted'")["n"]
    return data


CADENCE = {   # periyodik iş -> (sıklık parametresi, son kaydın tarihi)
    "review": ("performance", "review.cadence_months",
               "SELECT MAX(period_end) AS last FROM tdr_performance_reviews WHERE supplier_id=? AND status='completed'"),
    "survey": ("surveys", "survey.cadence_months",
               "SELECT MAX(r.submitted_at) AS last FROM tdr_survey_responses r JOIN tdr_survey_targets t "
               "ON t.id=r.target_id WHERE t.supplier_id=? AND r.status='submitted'")}


def cadence_items(db, kinds, warn, tiers=None, owner=None):
    """Kritiklik seviyesine göre periyodik işlerin vadesi. Takvim ve otomatik kontroller aynı işlevi kullanır
    (PRF-AN-16, K-060): vade = son kayıt (yoksa tedarikçi ilişkisinin başlangıcı) + takvim ayı (gün 28'e kırpılır).
    owner: yalnızca bu kişinin sorumlu olduğu tedarikçiler (İşlerim, PRF-AN-14)."""
    today_, items = date.today(), []
    cadences = {kind: policy(db, CADENCE[kind][1], {}) for kind in kinds}
    # Taban: son kayıt; yoksa tedarikçi ilişkisinin başlangıcı (sonradan tedarikçi olan firma hemen gecikmiş görünmez)
    for supplier in rows(db, """SELECT s.id, s.code, s.name, s.tier, s.owner, s.created_at, r.start_date AS since
            FROM tdr_suppliers s JOIN tdr_firm_relations r ON r.supplier_id=s.id AND r.relation='supplier'
            WHERE s.status='active'""" + (" AND s.owner=?" if owner else "") + " ORDER BY s.code",
                         (owner,) if owner else ()):
        if tiers and supplier["tier"] not in tiers:
            continue
        for kind in kinds:
            cadence = cadences[kind]
            months = cadence.get(supplier["tier"]) if isinstance(cadence, dict) else None
            if not months:
                continue
            last = one(db, CADENCE[kind][2], (supplier["id"],))["last"]
            last = str(last)[:10] if last else None
            base = date.fromisoformat(last or str(supplier["since"] or supplier["created_at"])[:10])
            due = add_months(base, int(months))
            days = (due - today_).days
            items.append({"supplier_id": supplier["id"], "code": supplier["code"], "name": supplier["name"],
                          "tier": supplier["tier"], "owner": supplier["owner"], "kind": kind, "last": last,
                          "due": due.isoformat(), "days": days, "never": last is None, "cadence_months": int(months),
                          "state": "overdue" if days < 0 else "due_soon" if days <= warn else "ok"})
    return items


def schedule(c):
    """Periyodik işler: kritiklik seviyesine göre değerlendirme ve anket takvimi, gözden geçirmesi geçen riskler.
    Sıklıklar `policies` tablosundadır (review.cadence_months, survey.cadence_months, schedule.warning_days)."""
    authz.check(c.principal, RESOURCES["suppliers"], "read")
    db, today_ = c.db, date.today()
    warn = int(policy(db, "schedule.warning_days", 30))
    kinds = tuple(kind for kind, (module, _, _) in CADENCE.items() if c.app.enabled(module))
    items = [i for i in cadence_items(db, kinds, warn) if i["state"] != "ok" or c.query.get("all") == "1"]
    items.sort(key=lambda i: (i["days"], i["name"]))
    risks = []
    if c.app.enabled("risks"):
        from .risks import visible_sql                              # RSK-AN-56 (K-075)
        vis, vp = visible_sql(db, c.principal, "id")
        risks = rows(db, f"""SELECT id, code, title, supplier_id, owner, status, review_date FROM tdr_supplier_risks
            WHERE status IN ('open','in_treatment','accepted') AND review_date IS NOT NULL AND review_date <= ?{vis}
            ORDER BY review_date""", (today(days=warn), *vp))
    for risk in risks:
        risk["days"] = (date.fromisoformat(risk["review_date"]) - today_).days
        risk["state"] = "overdue" if risk["days"] < 0 else "due_soon"
    summary = {f"{k}_{s}": sum(1 for i in items if i["kind"] == k and i["state"] == s)
               for k in ("review", "survey") for s in ("overdue", "due_soon")}
    summary["risk_overdue"] = sum(1 for r in risks if r["state"] == "overdue")
    summary["risk_due_soon"] = sum(1 for r in risks if r["state"] == "due_soon")
    return {"items": items, "risks": risks, "summary": summary, "warning_days": warn}


def register(app):
    app.route("GET", API + "/dashboard/summary", summary)
    app.route("GET", API + "/schedule", schedule)
