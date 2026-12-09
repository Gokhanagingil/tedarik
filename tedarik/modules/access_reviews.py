"""Erişim gözden geçirme kampanyaları ve ServiceNow görev eşlemesi — grc modülünün parçası (K-027).

Erişim gözden geçirme: bir sistemin hesap–yetki listesi (dosyadan veya MCP'den) gözden geçirene atanır. Bu platformun
kendi kullanıcıları ayrı bir işle, Yönetim → Platform Erişim Gözden Geçirmesi'nde gözden geçirilir (K-042); her satır için "kalsın / kaldırılsın / değiştirilsin" kararı verilir (kaldırma gerekçe ister);
kaldırılan erişimin uygulandığı işaretlenir. Tüm kararlar verilince kampanya tamamlanır ve sonuç dosyası kanıt olarak
ilgili kontrole bağlanır (ör. "Yönetici hesaplarına erişim periyodik onayı"). Veri yönetişimi modülüyle genişletilecek.

ServiceNow görev eşlemesi (isteğe bağlı): `servicenow.tasks` parametresinde açıksa düzeltici faaliyet (DÖF) ServiceNow'da
görev olarak açılır, numarası ve durumu DÖF'te görünür. Portal CMDB'ye hiçbir zaman yazmaz; yazma yalnızca bu
parametreyle ve yalnızca görev tablosuna yapılır.
"""
import io
import json
from datetime import date, timedelta

from .. import audit, auth as authz, crud, people as person_fields
from ..db import one, rows, utcnow
from ..files import SafeCsv
from ..http import API, MAX_UPLOAD_BODY
from ..schema import RESOURCES, Resource, fk
from . import reminder
from .core import POLICY_RULES, SECOND_LINE_ROLES, bool_rule, int_rule, policy, second_line_guard, subset_rule
from .grc import _date, store_file

M = "grc"

REVIEWS = Resource("access_reviews", "Erişim Gözden Geçirmeleri", {
    "code": "TEXT UNIQUE", "title": "TEXT NOT NULL", "system": "TEXT NOT NULL", "control_id": fk("controls", False),
    "company_id": fk("companies", False), "reviewer": "TEXT NOT NULL", "due_date": "DATE NOT NULL",
    "status": "TEXT NOT NULL DEFAULT 'draft'", "source": "TEXT NOT NULL DEFAULT 'import'", "instructions": "TEXT",
    "launched_at": "TIMESTAMP", "completed_at": "TIMESTAMP", "evidence_id": fk("evidence", False), "created_by": "TEXT",
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="ERG", code_yearly=True, search=("code", "title", "system"), write_roles=SECOND_LINE_ROLES,
    readonly=("status", "launched_at", "completed_at", "evidence_id", "created_by"),
    enums={"status": ("draft", "open", "completed"), "source": ("import", "portal_users", "mcp")})
ITEMS = Resource("access_review_items", "Erişim Gözden Geçirme Kalemleri", {
    "review_id": fk("access_reviews"), "account": "TEXT NOT NULL", "person": "TEXT", "entitlement": "TEXT NOT NULL",
    "last_login": "TEXT", "decision": "TEXT NOT NULL DEFAULT 'pending'", "comment": "TEXT", "decided_by": "TEXT",
    "decided_at": "TIMESTAMP", "remediated": "INTEGER NOT NULL DEFAULT 0", "remediated_at": "TIMESTAMP",
    "created_at": "TIMESTAMP NOT NULL",
    # KNT-AN-35/36 (K-067): hesabın eşleştiği platform kullanıcısı; uygulandı işaretinin notu, işaretleyeni ve kanıtı
    "matched_user": "TEXT", "remediation_note": "TEXT", "remediated_by": "TEXT",
    "remediation_evidence_id": fk("evidence", False)},
    module=M, api=("list", "get"), search=("account", "person", "entitlement"), write_roles=SECOND_LINE_ROLES,
    unique=(("review_id", "account", "entitlement"),),
    enums={"decision": ("pending", "keep", "revoke", "modify")})


ALL_ROLES = ("ADMIN", "SUPPLIER_MANAGER", "UNIT_USER", "AUDITOR", "COMPLIANCE", "VIEWER")
DEFAULT_POLICIES = {
    "access_review.reviewer_roles": (list(ALL_ROLES), "Erişim gözden geçireni olabilecek roller. Gözden geçiren etkin bir "
                                                      "iç kullanıcı olmalıdır; dış denetçi hiçbir zaman olamaz (KNT-AN-35)."),
    "access_review.reminder_days": (3, "Erişim gözden geçirmesinin son tarihinden bu kadar gün önce gözden geçirene "
                                       "hatırlatma gider; son tarih geçince haftada bir gözden geçirene ve açana gecikme "
                                       "bildirimi gider. 0: önceden hatırlatma yok (KNT-AN-36)."),
    "access_review.remediation_separation": (True, "true: kaldırma/değiştirme kararını veren kişi 'Uygulandı' işaretini "
                                                   "koyamaz; uygulamayı başka bir ikinci hat kullanıcısı teyit eder (KNT-AN-36)."),
}
POLICY_RULES.update({
    "access_review.reviewer_roles": subset_rule(ALL_ROLES, "Roller", allow_empty=False),
    "access_review.reminder_days": int_rule(0, 60, "Hatırlatma (gün)"),
    "access_review.remediation_separation": bool_rule("Değer"),
})


def reviewer_allowed(db, username, principal):
    """KNT-AN-35 (K-067): kişinin işleminde gözden geçiren, politikadaki rollerden birine sahip etkin iç kullanıcı
    olmalıdır (kişi alanı denetimi kullanıcının var olduğunu ve etkin olduğunu ayrıca sağlar)."""
    if not username or not person_fields._strict(principal):
        return
    roles = policy(db, "access_review.reviewer_roles", list(ALL_ROLES)) or list(ALL_ROLES)
    if username not in authz.role_holders(db, roles):
        names = ", ".join(authz.ROLES.get(r, r) for r in roles)
        raise crud.Invalid(f"Gözden geçiren: «{username}» bu işe atanamaz. Etkin bir iç kullanıcı ve şu rollerden biri "
                           f"olmalı: {names}")


def matched_user(db, account, person=None):
    """KNT-AN-35 (K-067): kalemdeki hesabın veya kişinin eşleştiği platform kullanıcısı (kendine karar yasağı için)."""
    for value in (account, person):
        username, _ = person_fields.lookup(db, value, any_state=True)
        if username:
            return username
    return None


def _own(db, item, principal):
    """Kalem karar verenin kendisine mi ait? Hesap adı, eşleşen kullanıcı veya (eski kayıtta) anlık eşleşme."""
    who = item.get("matched_user") or matched_user(db, item["account"], item.get("person"))
    return principal.username in (item["account"], who)


def _review_rules(db, data, current, principal):
    _date({**(current or {}), **data}.get("due_date"), "Son tarih")
    if data.get("reviewer") and (current is None or data["reviewer"] != current.get("reviewer")):
        reviewer_allowed(db, data["reviewer"], principal)
    if current is None:
        data["created_by"] = principal.username if principal else "system"
        data["status"] = "draft"
    elif current["status"] != "draft" and set(data) - {"due_date", "instructions", "updated_at"}:
        raise crud.Conflict("Başlamış gözden geçirmede yalnızca son tarih ve açıklama değişir")


REVIEWS.before_save = _review_rules
REVIEWS.write_guard = ITEMS.write_guard = second_line_guard     # ikinci hat kaydı (K-054)


def load_items(c):
    """{rows: [{account, person?, entitlement, last_login?}]} veya {filename, content_base64} (CSV/XLSX).
    Platformun kendi kullanıcıları burada değil, Platform Erişim Gözden Geçirmesi'nde gözden geçirilir (K-042)."""
    authz.require_human(c.principal)
    review = crud.get(c.db, REVIEWS, c.params["id"])
    authz.check(c.principal, REVIEWS, "write")
    second_line_guard(c.db, c.principal)
    if review["status"] != "draft":
        raise crud.Conflict("Kalemler yalnızca taslakta yüklenir")
    if c.body.get("source") == "portal_users":
        raise crud.Invalid("Platform kullanıcıları Yönetim → Platform Erişim Gözden Geçirmesi ekranında gözden geçirilir")
    if c.body.get("filename"):
        from .transfer import _decode, read_table
        filename, raw = _decode(c)
        headers, records = read_table(filename, raw)
        keys = {"hesap": "account", "account": "account", "kullanici": "account", "kisi": "person", "ad soyad": "person",
                "person": "person", "yetki": "entitlement", "rol": "entitlement", "entitlement": "entitlement",
                "son giris": "last_login", "last login": "last_login"}
        from ..db import fold
        mapping = {h: keys[" ".join(fold(h).split())] for h in headers if " ".join(fold(h).split()) in keys}
        items = [{mapping[h]: str(v).strip() for h, v in r.items() if h in mapping} for r in records]
    else:
        items = c.body.get("rows")
    if not isinstance(items, list) or not items or len(items) > 20000:
        raise crud.Invalid("1–20000 satır gerekli (hesap ve yetki sütunları)")
    now, added = utcnow(), 0
    for item in items:
        account, entitlement = str(item.get("account") or "").strip(), str(item.get("entitlement") or "").strip()
        if not account or not entitlement:
            raise crud.Invalid("Her satırda hesap ve yetki gerekli")
        if one(c.db, "SELECT id FROM tdr_access_review_items WHERE review_id=? AND account=? AND entitlement=?",
               (review["id"], account, entitlement)):
            continue
        c.db.execute("INSERT INTO tdr_access_review_items (review_id, account, person, entitlement, last_login, decision, "
                     "created_at, matched_user) VALUES (?,?,?,?,?,?,?,?)",
                     (review["id"], account[:200], (item.get("person") or None), entitlement[:300],
                      item.get("last_login") or None, "pending", now,
                      matched_user(c.db, account, item.get("person"))))
        added += 1
    audit.log(c.db, c.principal, "IMPORT", "access_reviews", review["id"], {"added": added})
    return context_data(c.db, review["id"])


def launch(c):
    authz.require_human(c.principal)
    review = crud.get(c.db, REVIEWS, c.params["id"])
    authz.check(c.principal, REVIEWS, "write")
    second_line_guard(c.db, c.principal)
    if review["status"] != "draft":
        raise crud.Conflict("Gözden geçirme zaten başlamış")
    if not one(c.db, "SELECT id FROM tdr_access_review_items WHERE review_id=? LIMIT 1", (review["id"],)):
        raise crud.Invalid("Önce hesap–yetki listesini yükleyin")
    reviewer_allowed(c.db, review["reviewer"], c.principal)
    c.db.execute("UPDATE tdr_access_reviews SET status='open', launched_at=?, updated_at=? WHERE id=?",
                 (utcnow(), utcnow(), review["id"]))
    audit.log(c.db, c.principal, "LAUNCH", "access_reviews", review["id"], None)
    from .. import notify
    notify.enqueue(c.db, "access_review.assigned", f"Erişim gözden geçirmesi: {review['title']}",
                   f"{review['system']} erişimlerini {review['due_date']} tarihine kadar gözden geçirin.",
                   users=[review["reviewer"]], link=f"#/r/access_reviews/{review['id']}", object_type="access_reviews",
                   object_id=review["id"])
    return context_data(c.db, review["id"])


def decide(c):
    authz.require_human(c.principal)
    item = crud.get(c.db, ITEMS, c.params["id"])
    review = crud.get(c.db, REVIEWS, item["review_id"])
    if c.principal.username != review["reviewer"] and c.principal.role != "ADMIN":
        raise crud.Forbidden("Kararı atanan gözden geçiren verir")
    if review["status"] != "open":
        raise crud.Conflict("Gözden geçirme açık değil")
    decision, comment = c.body.get("decision"), (c.body.get("comment") or "").strip()
    if decision not in ("keep", "revoke", "modify"):
        raise crud.Invalid("Karar: kalsın, kaldırılsın veya değiştirilsin")
    if decision in ("revoke", "modify") and not comment:
        raise crud.Invalid("Kaldırma veya değişiklik için açıklama gerekli")
    if _own(c.db, item, c.principal):
        raise crud.Forbidden("Kendi erişiminiz hakkında karar veremezsiniz")
    c.db.execute("UPDATE tdr_access_review_items SET decision=?, comment=?, decided_by=?, decided_at=? WHERE id=?",
                 (decision, comment or None, c.principal.username, utcnow(), item["id"]))
    audit.log(c.db, c.principal, "DECIDE", "access_review_items", item["id"], {"decision": decision, "comment": comment})
    return crud.get(c.db, ITEMS, item["id"])


def bulk_keep(c):
    """Seçilen satırlara "kalsın" kararı (gözden geçiren her satırı görmüş olmalı; arayüz satırları listeler)."""
    authz.require_human(c.principal)
    review = crud.get(c.db, REVIEWS, c.params["id"])
    if c.principal.username != review["reviewer"] and c.principal.role != "ADMIN":
        raise crud.Forbidden("Kararı atanan gözden geçiren verir")
    ids = c.body.get("item_ids")
    if not isinstance(ids, list) or any(type(i) is not int for i in ids) or len(ids) > 5000:
        raise crud.Invalid("item_ids listesi gerekli")
    n = 0
    for item_id in ids:
        item = one(c.db, "SELECT * FROM tdr_access_review_items WHERE id=? AND review_id=?", (item_id, review["id"]))
        if item and item["decision"] == "pending" and not _own(c.db, item, c.principal):
            c.db.execute("UPDATE tdr_access_review_items SET decision='keep', decided_by=?, decided_at=? WHERE id=?",
                         (c.principal.username, utcnow(), item_id))
            n += 1
    audit.log(c.db, c.principal, "DECIDE", "access_reviews", review["id"], {"keep": n})
    return context_data(c.db, review["id"])


def remediated(c):
    """{note, evidence_id?}: kaldırma/değiştirme kararının hedef sistemde uygulandığı işaretlenir (KNT-AN-36, K-067):
    ne yapıldığı yazılır, isteğe bağlı kanıt bağlanır; kararı veren kişi işaretleyemez (politika)."""
    authz.require_human(c.principal)
    item = crud.get(c.db, ITEMS, c.params["id"])
    authz.check(c.principal, REVIEWS, "write")
    second_line_guard(c.db, c.principal)
    if item["decision"] not in ("revoke", "modify"):
        raise crud.Invalid("Yalnızca kaldırma/değişiklik kararı uygulanır")
    if item["remediated"]:
        raise crud.Conflict("Bu kararın uygulandığı zaten işaretlendi")
    if policy(c.db, "access_review.remediation_separation", True) and item["decided_by"] == c.principal.username:
        raise crud.Forbidden("Kararı veren kişi uygulandığını işaretleyemez; uygulamayı başka bir ikinci hat kullanıcısı "
                             "teyit eder")
    note = str(c.body.get("note") or "").strip()
    if len(note) < 5:
        raise crud.Invalid("Hedef sistemde ne yapıldığını yazın (ör. talep numarası, kaldırılan rol)")
    evidence_id = c.body.get("evidence_id")
    if evidence_id not in (None, ""):
        if type(evidence_id) is not int:
            raise crud.Invalid("Kanıt kimliği geçersiz")
        crud.get(c.db, RESOURCES["evidence"], evidence_id)
    else:
        evidence_id = None
    now = utcnow()
    c.db.execute("UPDATE tdr_access_review_items SET remediated=1, remediated_at=?, remediated_by=?, remediation_note=?, "
                 "remediation_evidence_id=? WHERE id=?", (now, c.principal.username, note[:2000], evidence_id, item["id"]))
    audit.log(c.db, c.principal, "REMEDIATE", "access_review_items", item["id"],
              {"note": note, "evidence_id": evidence_id})
    return crud.get(c.db, ITEMS, item["id"])


def complete(c):
    authz.require_human(c.principal)
    review = crud.get(c.db, REVIEWS, c.params["id"])
    if c.principal.username != review["reviewer"] and c.principal.role != "ADMIN":
        raise crud.Forbidden("Gözden geçirmeyi atanan kişi tamamlar")
    if review["status"] != "open":
        raise crud.Conflict("Gözden geçirme açık değil")
    items = rows(c.db, "SELECT * FROM tdr_access_review_items WHERE review_id=? ORDER BY account", (review["id"],))
    pending = sum(1 for i in items if i["decision"] == "pending")
    if pending:
        raise crud.Conflict(f"{pending} satırda karar bekleniyor")
    buffer = io.StringIO()
    writer = SafeCsv(buffer)
    writer.writerow(["Hesap", "Kişi", "Yetki", "Son giriş", "Karar", "Açıklama", "Karar veren", "Karar zamanı", "Uygulandı",
                     "Uygulama notu"])
    labels = {"keep": "Kalsın", "revoke": "Kaldırılsın", "modify": "Değiştirilsin"}
    for i in items:
        writer.writerow([i["account"], i["person"] or "", i["entitlement"], i["last_login"] or "", labels[i["decision"]],
                         i["comment"] or "", i["decided_by"], i["decided_at"], "Evet" if i["remediated"] else "",
                         i["remediation_note"] or ""])
    revoke = sum(1 for i in items if i["decision"] == "revoke")
    evidence_id = crud.insert(c.db, RESOURCES["evidence"], {
        "title": f"Erişim gözden geçirmesi — {review['system']} ({review['code']})",
        "description": f"{len(items)} erişim gözden geçirildi; {revoke} kaldırma, "
                       f"{sum(1 for i in items if i['decision'] == 'modify')} değişiklik kararı.",
        "source": "system", "confidentiality": "confidential", "period_end": utcnow()[:10]}, c.principal)
    store_file(c.db, evidence_id, f"erisim-gozden-gecirme-{review['code']}.csv",
               ("﻿" + buffer.getvalue()).encode("utf-8"), c.principal.username)
    if review["control_id"]:
        c.db.execute("INSERT INTO tdr_evidence_controls (evidence_id, control_id) VALUES (?,?) ON CONFLICT DO NOTHING",
                     (evidence_id, review["control_id"]))
    c.db.execute("UPDATE tdr_access_reviews SET status='completed', completed_at=?, evidence_id=?, updated_at=? WHERE id=?",
                 (utcnow(), evidence_id, utcnow(), review["id"]))
    audit.log(c.db, c.principal, "COMPLETE", "access_reviews", review["id"], {"items": len(items), "revoke": revoke})
    return context_data(c.db, review["id"])


def context_data(db, review_id):
    item = crud.get(db, REVIEWS, review_id)
    item["items"] = rows(db, "SELECT * FROM tdr_access_review_items WHERE review_id=? ORDER BY decision DESC, account",
                         (review_id,))
    counts = {}
    for i in item["items"]:
        counts[i["decision"]] = counts.get(i["decision"], 0) + 1
    item["counts"] = counts
    item["open_remediation"] = sum(1 for i in item["items"] if i["decision"] in ("revoke", "modify") and not i["remediated"])
    item["remediation_separation"] = bool(policy(db, "access_review.remediation_separation", True))
    item["overdue"] = item["status"] in ("draft", "open") and str(item["due_date"])[:10] < date.today().isoformat()
    return item


def overdue_reviews(db, today=None):
    """KNT-AN-36 (K-067): son tarihi geçmiş, tamamlanmamış erişim gözden geçirmeleri (sağlık kontrolü)."""
    today = (today or date.today()).isoformat()
    return rows(db, "SELECT id, code, title, system, reviewer, due_date, status FROM tdr_access_reviews WHERE status "
                    "IN ('draft','open') AND due_date < ? ORDER BY due_date", (today,))


@reminder
def access_review_reminders(db, app):
    """KNT-AN-36 (K-067): son tarih yaklaşınca gözden geçirene bir kez; geçince haftada bir gözden geçirene ve açana."""
    if not app.enabled("grc"):
        return 0
    from .. import notify
    today = date.today()
    days = int(policy(db, "access_review.reminder_days", 3))
    n = 0
    for r in rows(db, "SELECT * FROM tdr_access_reviews WHERE status='open' ORDER BY due_date"):
        due = date.fromisoformat(str(r["due_date"])[:10])
        pending = one(db, "SELECT COUNT(*) AS n FROM tdr_access_review_items WHERE review_id=? AND decision='pending'",
                      (r["id"],))["n"]
        link, left = f"#/r/access_reviews/{r['id']}", (due - today).days
        if left >= 0:
            if days and left <= days:
                n += notify.enqueue(db, "access_review.due", f"Erişim gözden geçirmesi son tarihi yaklaşıyor: {r['title']}",
                                    f"{r['system']} erişimleri — son tarih {r['due_date']}; {pending} satırda karar "
                                    "bekleniyor.", users=[r["reviewer"]], link=link, object_type="access_reviews",
                                    object_id=r["id"], dedupe=f"erg-hatirlatma:{r['id']}:{r['due_date']}")
            continue
        week = (-left - 1) // 7
        n += notify.enqueue(db, "access_review.due", f"Erişim gözden geçirmesi gecikti: {r['title']}",
                            f"{r['system']} erişimlerinin son tarihi {r['due_date']} idi; {pending} satırda karar "
                            "bekleniyor. Gözden geçirmeyi tamamlayın.", users=sorted({r["reviewer"], r["created_by"]} - {None}),
                            link=link, object_type="access_reviews", object_id=r["id"],
                            dedupe=f"erg-gecikme:{r['id']}:{r['due_date']}:{week}")
    return n


def context(c):
    authz.check(c.principal, REVIEWS, "read")
    return context_data(c.db, c.params["id"])


# ------------------------------------------------------------------ ServiceNow görev eşlemesi

TASK_DEFAULTS = {"enabled": False, "table": "task", "assignment_group": "", "short_description_prefix": "[GRC]"}


def task_settings(db):
    return {**TASK_DEFAULTS, **(policy(db, "servicenow.tasks", {}) or {})}


def _client(db, app):
    from .cmdb import effective, servicenow_client
    return servicenow_client(effective(db, app))


def push_action(c):
    """DÖF'ü ServiceNow'da görev olarak açar (isteğe bağlı, `servicenow.tasks.enabled`)."""
    authz.require_human(c.principal)
    actions = RESOURCES["grc_actions"]
    authz.check(c.principal, actions, "write")
    action = crud.get(c.db, actions, c.params["id"])
    crud.check_scope(c.db, actions, c.principal, action)          # DNT-AN-34: Birim Kullanıcısı yalnızca kendi birimi
    if not c.app.enabled("cmdb"):
        raise crud.Conflict("ServiceNow bağlantısı için CMDB modülü açık olmalı")
    settings = task_settings(c.db)
    if not settings["enabled"]:
        raise crud.Conflict("ServiceNow görev eşlemesi kapalı (Politika Parametreleri → servicenow.tasks)")
    if action["external_id"]:
        raise crud.Conflict(f"Bu faaliyet ServiceNow'da zaten açık: {action['external_number']}")
    from ..servicenow import ServiceNowError
    finding = one(c.db, "SELECT code, title FROM tdr_findings WHERE id=?", (action["finding_id"],)) if action["finding_id"] else None
    payload = {"short_description": f"{settings['short_description_prefix']} {action['code']} {action['title']}"[:160],
               "description": "\n".join(filter(None, [action["description"], f"Bulgu: {finding['code']} {finding['title']}" if finding else None,
                                                       f"Hedef tarih: {action['due_date']}", f"Kaynak: GRC platformu {action['code']}"])),
               "correlation_id": action["code"]}
    if settings.get("assignment_group"):
        payload["assignment_group"] = settings["assignment_group"]
    try:
        result = _client(c.db, c.app).create(settings["table"], payload)
    except ServiceNowError as exc:
        raise crud.Conflict(str(exc)) from None
    sys_id, number = str(result.get("sys_id") or ""), str(result.get("number") or "")
    if not sys_id:
        raise crud.Conflict("ServiceNow kayıt kimliği dönmedi")
    c.db.execute("UPDATE tdr_grc_actions SET external_id=?, external_number=?, external_status=?, external_synced_at=? "
                 "WHERE id=?", (sys_id, number, "Açık", utcnow(), action["id"]))
    audit.log(c.db, c.principal, "EXPORT", "grc_actions", action["id"], {"servicenow": number, "table": settings["table"]})
    return crud.get(c.db, actions, action["id"])


def pull_status(db, app, action_ids=None):
    """ServiceNow'daki görev durumlarını DÖF'e yansıtır (yalnızca bilgi; DÖF durumunu değiştirmez)."""
    from ..servicenow import ServiceNowError
    settings = task_settings(db)
    if not settings["enabled"]:
        return 0
    sql = "SELECT id, external_id FROM tdr_grc_actions WHERE external_id IS NOT NULL AND status NOT IN ('completed','cancelled')"
    targets = rows(db, sql)
    if action_ids is not None:
        targets = [t for t in targets if t["id"] in action_ids]
    if not targets:
        return 0
    client = _client(db, app)
    n = 0
    for t in targets:
        try:
            rec = client.record(settings["table"], t["external_id"], ["number", "state"])
        except ServiceNowError:
            continue
        state = rec.get("state")
        label = state.get("display_value") if isinstance(state, dict) else state
        db.execute("UPDATE tdr_grc_actions SET external_status=?, external_synced_at=? WHERE id=?",
                   (str(label or "")[:80], utcnow(), t["id"]))
        n += 1
    return n


def refresh_action(c):
    authz.require_human(c.principal)
    actions = RESOURCES["grc_actions"]
    authz.check(c.principal, actions, "read")
    action = crud.get(c.db, actions, c.params["id"])
    if not action["external_id"]:
        raise crud.Conflict("Faaliyet ServiceNow'a bağlı değil")
    from ..servicenow import ServiceNowError
    try:
        pull_status(c.db, c.app, [action["id"]])
    except (ServiceNowError, crud.Conflict) as exc:
        raise crud.Conflict(str(exc)) from None
    return crud.get(c.db, actions, action["id"])


def register(app):
    app.route("POST", API + "/access_reviews/{id}/items", load_items, max_body=MAX_UPLOAD_BODY)
    app.route("POST", API + "/access_reviews/{id}/launch", launch)
    app.route("POST", API + "/access_reviews/{id}/keep", bulk_keep)
    app.route("POST", API + "/access_reviews/{id}/complete", complete)
    app.route("GET", API + "/access_reviews/{id}/context", context)
    app.route("POST", API + "/access_review_items/{id}/decide", decide)
    app.route("POST", API + "/access_review_items/{id}/remediated", remediated)
    app.route("POST", API + "/grc_actions/{id}/servicenow", push_action)
    app.route("POST", API + "/grc_actions/{id}/servicenow/refresh", refresh_action)


def seed(db):
    db.execute("INSERT INTO tdr_policies (code, value_json, description) VALUES (?,?,?) ON CONFLICT DO NOTHING",
               ("servicenow.tasks", json.dumps(TASK_DEFAULTS),
                "DÖF'lerin ServiceNow'da görev olarak açılması (isteğe bağlı; hesabın görev tablosuna yazma yetkisi gerekir)."))
    for code, (value, description) in DEFAULT_POLICIES.items():
        db.execute("INSERT INTO tdr_policies (code, value_json, description) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                   (code, json.dumps(value), description))
