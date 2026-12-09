"""Platform erişim gözden geçirmesi (K-042) — Yönetim menüsü, çekirdek modül.

Bu platformun kendi kullanıcılarının (rol, birim, dış denetçi ve süre sınırı, son giriş) dönemsel gözden geçirilmesi.
Başka sistemlerin hesap–yetki listeleri Uyum → Erişim Gözden Geçirmeleri'nde kalır (K-027); iki iş birbirinden ayrıdır.

- Güncel erişim görünümü: etkin her hesap için rol, birimler, süre sonu, son giriş, ikinci etken (yerel hesapta TOTP,
  kurumsal hesapta Entra ID; K-073) ve risk işaretleri (ayrıcalıklı,
  hiç giriş yapmamış, uzun süredir girişsiz, süresi geçmiş ama aktif, süresi yaklaşan, rolsüz, birimsiz Birim
  Kullanıcısı, değiştirilmemiş geçici parola).
- Gözden geçirme: kapsam (tüm hesaplar, ayrıcalıklı hesaplar, dış ve süreli hesaplar) başlatılınca o anın görüntüsü
  kalem olarak saklanır; gözden geçiren her hesap için "uygun / değiştirilsin / devre dışı bırakılsın" kararı verir.
  Kendi hesabı için karar veremez; işaretli hesaplar toplu "uygun" ile geçilemez.
- Uygulama: "devre dışı" kararını Yönetici bu ekrandan uygular (hesap kapanır, oturumları düşer); "değiştirilsin"
  kararı Kullanıcılar ekranında yapılır ve burada uygulandı olarak işaretlenir. İşaretlerken hesabın güncel rolü,
  birimleri, dış denetçi işareti ve erişim sonu gözden geçirme başladığındaki görüntüyle karşılaştırılır (PLT-AN-12):
  fark yoksa işaret reddedilir; değişiklik platform dışında (Entra ID) yapıldıysa "platform dışında" olarak ve
  doğrulanmamış diye kaydedilir.
- Tamamlanınca sonuç CSV'si üretilir; grc modülü açıksa kanıt olarak seçilen kontrole bağlanır.
- Sıklık politikalardadır: `platform_access.review_months`, `platform_access.privileged_review_months`;
  zamanı gelen veya geciken gözden geçirme Yöneticilere ve gözden geçirene hatırlatılır.
"""
import io
import json
from datetime import date, timedelta

from .. import audit, auth as authz, crud
from ..db import one, rows, utcnow
from ..files import SafeCsv
from ..http import API, Raw
from ..schema import RESOURCES, Resource, fk
from . import reminder

M = "core"
VIEW_ROLES = {"ADMIN", "AUDITOR"}
PRIVILEGED = ("ADMIN", "SUPPLIER_MANAGER")
FLAGS = {   # kod: (Türkçe ad, ağırlık: risk sıralaması)
    "expired_active": ("Süresi geçmiş ama aktif", 6),
    "no_role": ("Rol atanmamış", 4),
    "dormant": ("Uzun süredir giriş yok", 4),
    "never_logged_in": ("Hiç giriş yapmadı", 3),
    "temp_password": ("Geçici parola değiştirilmedi", 3),
    "no_second_factor": ("İkinci etken yok (yerel hesap)", 3),       # K-076: yerel girişte TOTP açılmamış
    "unit_user_no_unit": ("Birim Kullanıcısı, birim yok", 2),
    "expiring": ("Erişim süresi yaklaşıyor", 2),
    "privileged": ("Ayrıcalıklı hesap", 1),
    "external": ("Dış denetçi", 1),
}
SCOPES = {"all": "Tüm hesaplar", "privileged": "Ayrıcalıklı hesaplar (Yönetici, Tedarikçi Yöneticisi)",
          "external": "Dış denetçi ve süreli hesaplar"}
DECISIONS = {"keep": "Uygun", "modify": "Değiştirilsin", "disable": "Devre dışı bırakılsın"}
SECOND_FACTORS = {"totp": "TOTP", "none": "Yok", "entra": "Entra ID"}     # girişteki ikinci etken (K-073)

REVIEWS = Resource("platform_access_reviews", "Platform Erişim Gözden Geçirmeleri", {
    "code": "TEXT UNIQUE", "title": "TEXT NOT NULL", "scope": "TEXT NOT NULL DEFAULT 'all'", "reviewer": "TEXT NOT NULL",
    "due_date": "DATE NOT NULL", "status": "TEXT NOT NULL DEFAULT 'draft'", "control_id": "INTEGER",
    "instructions": "TEXT", "launched_at": "TIMESTAMP", "completed_at": "TIMESTAMP", "evidence_id": "INTEGER",
    "summary": "TEXT", "created_by": "TEXT", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="PEG", code_yearly=True, search=("code", "title", "reviewer"), write="admin",
    read_roles=VIEW_ROLES, readonly=("status", "launched_at", "completed_at", "evidence_id", "summary", "created_by"),
    enums={"scope": tuple(SCOPES), "status": ("draft", "open", "completed")})
ITEMS = Resource("platform_access_items", "Platform Erişim Gözden Geçirme Kalemleri", {
    "review_id": fk("platform_access_reviews"), "user_id": "INTEGER NOT NULL REFERENCES users(id)",
    "username": "TEXT NOT NULL", "display_name": "TEXT", "account_kind": "TEXT NOT NULL DEFAULT 'local'", "role": "TEXT",
    "units": "TEXT", "external": "INTEGER NOT NULL DEFAULT 0", "expires_on": "DATE", "last_login_at": "TIMESTAMP",
    "flags": "TEXT", "second_factor": "TEXT", "decision": "TEXT NOT NULL DEFAULT 'pending'", "comment": "TEXT", "decided_by": "TEXT",
    "decided_at": "TIMESTAMP", "decided_on_behalf": "INTEGER NOT NULL DEFAULT 0",
    "applied": "INTEGER NOT NULL DEFAULT 0", "applied_by": "TEXT", "applied_at": "TIMESTAMP",
    "apply_note": "TEXT", "apply_changes": "TEXT", "apply_verified": "INTEGER", "created_at": "TIMESTAMP NOT NULL"},
    module=M, api=("list", "get"), search=("username", "display_name"), write="admin", read_roles=VIEW_ROLES,
    unique=(("review_id", "user_id"),),
    enums={"decision": ("pending", *DECISIONS), "account_kind": ("local", "entra"), "second_factor": tuple(SECOND_FACTORS)})


def _policy(db, code, default):
    from .core import policy
    return policy(db, code, default)


def flag_days(db):
    """Erişim işaretlerinin eşikleri (gün): `platform_access.flag_days` (K-062, PLT-AN-13)."""
    from .core import FLAG_DAYS
    value = _policy(db, "platform_access.flag_days", {})
    return {**FLAG_DAYS, **{k: v for k, v in (value if isinstance(value, dict) else {}).items() if k in FLAG_DAYS}}


def _viewer(c):
    authz.require_human(c.principal)
    if c.principal.role not in VIEW_ROLES or getattr(c.principal, "external", False):
        raise crud.Forbidden("Platform erişimlerini Yönetici ve iç denetçi görür")


def _admin(c):
    authz.require_human(c.principal)
    authz.require(c.principal, "admin")


def _day(value):
    return str(value)[:10] if value else None


def _latest_entra_roles(db):
    latest = {}
    for r in rows(db, "SELECT user_id, app_role FROM auth_sessions WHERE app_role IS NOT NULL ORDER BY created_at"):
        latest[r["user_id"]] = authz.ENTRA_ROLES.get(r["app_role"])
    return latest


def role_holders(db, roles):
    """Belirtilen rollerdeki etkin kullanıcı adları (yerel rol tablosu ve Entra'da son oturumdaki uygulama rolü;
    ortak hesap authz.role_holders). Dış denetçi ayrıca süzülür."""
    return authz.role_holders(db, roles, external=True)


def platform_users(db, app):
    """Etkin hesapların güncel erişimi ve risk işaretleri (en riskliden başlayarak)."""
    entra_mode = bool(app) and app.config.auth_mode == "entra"
    local_login = bool(app) and app.config.auth_mode == "local"      # K-076: ikinci etken işareti yalnızca yerel girişte
    local_roles = {r["user_id"]: r["role"] for r in rows(db, "SELECT user_id, role FROM tdr_user_roles")}
    entra_roles = _latest_entra_roles(db)
    unit_names = {r["id"]: r["name"] for r in rows(db, "SELECT id, name FROM tdr_org_units")}
    units = {}
    for r in rows(db, "SELECT user_id, org_unit_id FROM tdr_user_units ORDER BY org_unit_id"):
        units.setdefault(r["user_id"], []).append(unit_names.get(r["org_unit_id"], f"#{r['org_unit_id']}"))
    access = {r["user_id"]: r for r in rows(db, "SELECT user_id, expires_on, external FROM tdr_user_access")}
    from .. import mfa
    totp = mfa.active_users(db) if mfa.mode(db) != "off" else {}     # politika kapalıysa kod istenmez
    dormant_days = int(_policy(db, "platform_access.dormant_days", 90))
    days = flag_days(db)
    today = date.today()
    out = []
    for u in rows(db, """SELECT id, username, display_name, email, created_at, last_login_at, must_change_password,
                         password_hash FROM users WHERE is_active=1 ORDER BY display_name, username"""):
        kind = "entra" if u["username"].startswith("entra:") else "local"
        role = entra_roles.get(u["id"]) if (entra_mode or kind == "entra") else local_roles.get(u["id"])
        acc = access.get(u["id"])
        expires = _day(acc["expires_on"]) if acc and acc["expires_on"] else None
        last = str(u["last_login_at"]) if u["last_login_at"] else None
        created = _day(u["created_at"])
        flags = []
        if expires and expires < today.isoformat():
            flags.append("expired_active")
        if role is None and not entra_mode and kind == "local":
            flags.append("no_role")
        if last:
            if _day(last) < (today - timedelta(days=dormant_days)).isoformat():
                flags.append("dormant")
        elif created and created < (today - timedelta(days=days["never_logged_in"])).isoformat():
            flags.append("never_logged_in")
        if kind == "local" and u["must_change_password"] and u["password_hash"] and created and \
                created < (today - timedelta(days=days["temp_password"])).isoformat():
            flags.append("temp_password")
        if role == "UNIT_USER" and not units.get(u["id"]):
            flags.append("unit_user_no_unit")
        if expires and today.isoformat() <= expires <= (today + timedelta(days=days["expiring"])).isoformat():
            flags.append("expiring")
        factor = "entra" if kind == "entra" else "totp" if u["id"] in totp else "none"
        if local_login and kind == "local" and factor == "none":
            flags.append("no_second_factor")
        if role in PRIVILEGED:
            flags.append("privileged")
        if acc and acc["external"]:
            flags.append("external")
        out.append({"user_id": u["id"], "username": u["username"], "display_name": u["display_name"] or u["username"],
                    "account_kind": kind, "role": role, "role_label": authz.ROLES.get(role) if role else None,
                    "units": units.get(u["id"], []), "external": bool(acc and acc["external"]), "expires_on": expires,
                    "last_login_at": last, "created_on": created, "flags": flags,
                    "second_factor": factor,
                    "risk": sum(FLAGS[f][1] for f in flags if f not in ("privileged", "external"))})
    out.sort(key=lambda x: (-x["risk"], x["display_name"].lower()))
    return out


def _in_scope(user, scope):
    if scope == "privileged":
        return user["role"] in PRIVILEGED
    if scope == "external":
        return user["external"] or bool(user["expires_on"])
    return True


def _months(db, scope):
    if scope == "privileged":
        return int(_policy(db, "platform_access.privileged_review_months", 3))
    if scope == "all":
        return int(_policy(db, "platform_access.review_months", 6))
    return None


def _add_months(day, months):
    y, m = day.year + (day.month - 1 + months) // 12, (day.month - 1 + months) % 12 + 1
    return date(y, m, min(day.day, 28))


def cadence(db):
    """Kapsam başına son tamamlanan gözden geçirme ve sonraki tarih (tüm hesaplar gözden geçirmesi ayrıcalıklıları da
    kapsar)."""
    out = {}
    completed = rows(db, "SELECT id, code, scope, completed_at FROM tdr_platform_access_reviews WHERE status='completed' "
                         "ORDER BY completed_at DESC")
    open_ = rows(db, "SELECT id, code, scope, due_date, status FROM tdr_platform_access_reviews WHERE status IN "
                     "('draft','open') ORDER BY due_date")
    for scope in ("all", "privileged"):
        covering = ("all",) if scope == "all" else ("all", "privileged")
        last = next((r for r in completed if r["scope"] in covering), None)
        months = _months(db, scope)
        due = _add_months(date.fromisoformat(_day(last["completed_at"])), months).isoformat() if last else date.today().isoformat()
        pending = next((r for r in open_ if r["scope"] in covering), None)
        today = date.today().isoformat()
        state = "pending" if pending else "overdue" if last and due < today else "due" if due <= today else "ok"
        out[scope] = {"label": SCOPES[scope], "months": months, "last": last and {"id": last["id"], "code": last["code"],
                      "completed_on": _day(last["completed_at"])}, "next_due": due, "state": state, "pending": pending}
    return out


def overview(c):
    _viewer(c)
    users = platform_users(c.db, c.app)
    if c.query.get("format") == "csv":
        buffer = io.StringIO()
        writer = SafeCsv(buffer)
        writer.writerow(["Kullanıcı adı", "Ad", "Tür", "Rol", "Birimler", "Dış denetçi", "Erişim sonu", "Son giriş",
                         "Oluşturulma", "İkinci etken", "İşaretler"])
        for u in users:
            writer.writerow([u["username"], u["display_name"], "Kurumsal" if u["account_kind"] == "entra" else "Yerel",
                             u["role_label"] or "—", ", ".join(u["units"]), "Evet" if u["external"] else "",
                             u["expires_on"] or "", _day(u["last_login_at"]) or "", u["created_on"] or "",
                             SECOND_FACTORS[u["second_factor"]], ", ".join(FLAGS[f][0] for f in u["flags"])])
        audit.log(c.db, c.principal, "EXPORT", "platform_access_reviews", None, {"users": len(users)})
        return Raw(("﻿" + buffer.getvalue()).encode("utf-8"), "text/csv; charset=utf-8",
                   f"platform-erisimleri-{date.today().isoformat()}.csv")
    counts = {f: sum(1 for u in users if f in u["flags"]) for f in FLAGS}
    roles = {}
    for u in users:
        roles[u["role"] or ""] = roles.get(u["role"] or "", 0) + 1
    reviews = rows(c.db, "SELECT id, code, title, scope, reviewer, due_date, status, launched_at, completed_at FROM "
                         "tdr_platform_access_reviews ORDER BY id DESC LIMIT 50")
    for r in reviews:
        stats = one(c.db, """SELECT COUNT(*) AS total, SUM(CASE WHEN decision='pending' THEN 1 ELSE 0 END) AS pending,
            SUM(CASE WHEN decision IN ('modify','disable') AND applied=0 THEN 1 ELSE 0 END) AS unapplied
            FROM tdr_platform_access_items WHERE review_id=?""", (r["id"],))
        r.update({k: stats[k] or 0 for k in ("total", "pending", "unapplied")})
    return {"users": users, "counts": counts, "roles": [{"code": k, "label": authz.ROLES.get(k, "Rol yok"), "users": v}
                                                         for k, v in sorted(roles.items(), key=lambda x: -x[1])],
            "flags": [{"code": k, "label": v[0]} for k, v in FLAGS.items()], "scopes": SCOPES,
            "second_factors": SECOND_FACTORS,
            "cadence": cadence(c.db), "reviews": reviews, "dormant_days": int(_policy(c.db, "platform_access.dormant_days", 90)),
            "auth_mode": c.app.config.auth_mode, "grc": c.app.enabled("grc")}


# ------------------------------------------------------------------ gözden geçirme kampanyası

def _review_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    try:
        if date.fromisoformat(str(merged.get("due_date"))[:10]).isoformat() != str(merged.get("due_date"))[:10]:
            raise ValueError
    except ValueError:
        raise crud.Invalid("Son tarih YYYY-AA-GG olmalı") from None
    reviewer = (merged.get("reviewer") or "").strip()
    external = {r["username"] for r in rows(db, """SELECT u.username FROM users u JOIN tdr_user_access a ON a.user_id=u.id
        WHERE a.external=1""")}
    if reviewer not in role_holders(db, VIEW_ROLES) or reviewer in external:
        raise crud.Invalid("Gözden geçiren, Yönetici veya Denetçi rolünde etkin bir iç kullanıcı olmalı")
    creator = current["created_by"] if current else (principal.username if principal else None)
    if reviewer == creator:          # KNT-AN-38: başlatan ve gözden geçiren ayrı kişi
        raise crud.Invalid("Gözden geçiren, gözden geçirmeyi oluşturan kişiden farklı olmalı")
    if merged.get("control_id") is not None and db.columns("tdr_controls") and \
            not one(db, "SELECT id FROM tdr_controls WHERE id=?", (merged["control_id"],)):
        raise crud.Invalid("Seçilen kontrol bulunamadı")
    if current is None:
        data["created_by"] = principal.username if principal else "system"
        data["status"] = "draft"
    elif current["status"] != "draft" and set(data) - {"due_date", "instructions", "updated_at"}:
        raise crud.Conflict("Başlamış gözden geçirmede yalnızca son tarih ve açıklama değişir")


REVIEWS.before_save = _review_rules


def _notify(db, *args, **kw):
    from .. import notify
    return notify.enqueue(db, *args, **kw)


def launch(c):
    _admin(c)
    review = crud.get(c.db, REVIEWS, c.params["id"])
    if review["status"] != "draft":
        raise crud.Conflict("Gözden geçirme zaten başlamış")
    if review["reviewer"] == c.principal.username:
        raise crud.Forbidden("Gözden geçiren gözden geçirmeyi başlatamaz; başka bir Yönetici başlatır")
    users = [u for u in platform_users(c.db, c.app) if _in_scope(u, review["scope"])]
    if not users:
        raise crud.Invalid("Bu kapsamda gözden geçirilecek etkin hesap yok")
    now = utcnow()
    for u in users:
        c.db.execute("""INSERT INTO tdr_platform_access_items (review_id, user_id, username, display_name, account_kind,
            role, units, external, expires_on, last_login_at, flags, second_factor, decision, applied, created_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                     (review["id"], u["user_id"], u["username"], u["display_name"], u["account_kind"], u["role"],
                      ", ".join(u["units"]) or None, int(u["external"]), u["expires_on"], u["last_login_at"],
                      ",".join(u["flags"]) or None, u["second_factor"], "pending", 0, now))
    c.db.execute("UPDATE tdr_platform_access_reviews SET status='open', launched_at=?, updated_at=? WHERE id=?",
                 (now, now, review["id"]))
    audit.log(c.db, c.principal, "LAUNCH", "platform_access_reviews", review["id"], {"items": len(users)})
    _notify(c.db, "platform_access.review", f"Platform erişim gözden geçirmesi: {review['title']}",
            f"{len(users)} hesabın rol ve birim yetkilerini {review['due_date']} tarihine kadar gözden geçirin.",
            users=[review["reviewer"]], link=f"#/r/platform_access_reviews/{review['id']}",
            object_type="platform_access_reviews", object_id=review["id"])
    return context_data(c.db, c.app, review["id"])


def _can_decide(c, review):
    if c.principal.username != review["reviewer"] and c.principal.role != "ADMIN":
        raise crud.Forbidden("Kararı atanan gözden geçiren verir")
    if review["status"] != "open":
        raise crud.Conflict("Gözden geçirme açık değil")


def _on_behalf(c, review):
    """Yönetici atanan gözden geçiren yerine karar veriyor mu (KNT-AN-38: gerekçe ister, kalemde işaretlenir)."""
    return c.principal.username != review["reviewer"]


def decide(c):
    authz.require_human(c.principal)
    item = crud.get(c.db, ITEMS, c.params["id"])
    review = crud.get(c.db, REVIEWS, item["review_id"])
    _can_decide(c, review)
    decision, comment = c.body.get("decision"), (c.body.get("comment") or "").strip()
    if decision not in DECISIONS:
        raise crud.Invalid("Karar: uygun, değiştirilsin veya devre dışı bırakılsın")
    behalf = _on_behalf(c, review)
    if decision != "keep" and not comment:
        raise crud.Invalid("Değişiklik veya devre dışı bırakma için ne yapılacağını yazın")
    if behalf and not comment:
        raise crud.Invalid(f"Atanan gözden geçiren ({review['reviewer']}) yerine karar veriyorsunuz; gerekçeyi yazın")
    if len(comment) > 2000:
        raise crud.Invalid("Açıklama en çok 2000 karakter")
    if item["username"] == c.principal.username:
        raise crud.Forbidden("Kendi hesabınız hakkında karar veremezsiniz")
    if item["applied"]:
        raise crud.Conflict("Uygulanmış karar değiştirilemez")
    c.db.execute("UPDATE tdr_platform_access_items SET decision=?, comment=?, decided_by=?, decided_at=?, decided_on_behalf=? "
                 "WHERE id=?", (decision, comment or None, c.principal.username, utcnow(), int(behalf), item["id"]))
    audit.log(c.db, c.principal, "DECIDE", "platform_access_items", item["id"],
              {"decision": decision, "comment": comment, "username": item["username"], "on_behalf": behalf})
    return context_data(c.db, c.app, review["id"])


def bulk_keep(c):
    """İşaretsiz hesaplara toplu "uygun" kararı. İşaretli (riskli) hesaplar tek tek karar ister."""
    authz.require_human(c.principal)
    review = crud.get(c.db, REVIEWS, c.params["id"])
    _can_decide(c, review)
    ids = c.body.get("item_ids")
    if not isinstance(ids, list) or any(type(i) is not int for i in ids) or len(ids) > 5000:
        raise crud.Invalid("item_ids listesi gerekli")
    behalf = _on_behalf(c, review)
    reason = (c.body.get("reason") or "").strip()
    if behalf and not reason:
        raise crud.Invalid(f"Atanan gözden geçiren ({review['reviewer']}) yerine karar veriyorsunuz; gerekçeyi yazın")
    if len(reason) > 2000:
        raise crud.Invalid("Gerekçe en çok 2000 karakter")
    n = skipped = 0
    for item_id in ids:
        item = one(c.db, "SELECT * FROM tdr_platform_access_items WHERE id=? AND review_id=?", (item_id, review["id"]))
        if not item or item["decision"] != "pending":
            continue
        flags = set((item["flags"] or "").split(",")) - {"", "privileged", "external"}
        if flags or item["username"] == c.principal.username:
            skipped += 1
            continue
        c.db.execute("UPDATE tdr_platform_access_items SET decision='keep', comment=?, decided_by=?, decided_at=?, "
                     "decided_on_behalf=? WHERE id=?", (reason or None, c.principal.username, utcnow(), int(behalf), item_id))
        n += 1
    audit.log(c.db, c.principal, "DECIDE", "platform_access_reviews", review["id"],
              {"keep": n, "skipped": skipped, "on_behalf": behalf, "reason": reason or None})
    out = context_data(c.db, c.app, review["id"])
    out["bulk"] = {"kept": n, "skipped": skipped}
    return out


def apply(c):
    """Kararın uygulanması: devre dışı → hesap kapanır ve oturumları düşer; değiştirilsin → Kullanıcılar ekranında
    yapılan değişiklik notla işaretlenir. Yalnızca Yönetici; kendi hesabına uygulanamaz."""
    _admin(c)
    item = crud.get(c.db, ITEMS, c.params["id"])
    review = crud.get(c.db, REVIEWS, item["review_id"])
    if review["status"] == "draft":
        raise crud.Conflict("Gözden geçirme başlamadı")
    if item["decision"] not in ("modify", "disable"):
        raise crud.Invalid("Yalnızca değiştirme veya devre dışı bırakma kararı uygulanır")
    if item["applied"]:
        raise crud.Conflict("Karar zaten uygulandı")
    if item["user_id"] == c.principal.user_id:
        raise crud.Forbidden("Kendi hesabınıza ilişkin kararı başka bir Yönetici uygular")
    if item["decision"] == "modify" and item["decided_by"] == c.principal.username and \
            _policy(c.db, "platform_access.apply_separation", True) is not False:
        raise crud.Forbidden("Değişiklik kararını veren kişi uygulayamaz; başka bir Yönetici uygular "
                             "(Politika Parametreleri → platform_access.apply_separation)")
    note = (c.body.get("note") or "").strip()
    changes, verified = [], 1
    if item["decision"] == "modify":
        if not note:
            raise crud.Invalid("Yapılan değişikliği kısaca yazın (ör. rol Görüntüleyici yapıldı)")
        changes = _changes(item, *_access_now(c.db, c.app, item["user_id"]))
        if not changes:
            if c.body.get("outside") is not True:
                raise crud.Conflict(NO_CHANGE)
            verified = 0
    if item["decision"] == "disable":
        c.db.execute("UPDATE users SET is_active=0, updated_at=? WHERE id=?", (utcnow(), item["user_id"]))
        c.db.execute("DELETE FROM auth_sessions WHERE user_id=?", (item["user_id"],))
        audit.log(c.db, c.principal, "UPDATE", "users", item["user_id"],
                  {"is_active": 0, "source": f"platform_access_reviews:{review['code']}"})
        note = note or "Hesap devre dışı bırakıldı"
        changes = ["Hesap devre dışı"]
    c.db.execute("UPDATE tdr_platform_access_items SET applied=1, applied_by=?, applied_at=?, apply_note=?, "
                 "apply_changes=?, apply_verified=? WHERE id=?",
                 (c.principal.username, utcnow(), note[:2000], "; ".join(changes) or None, verified, item["id"]))
    audit.log(c.db, c.principal, "REMEDIATE", "platform_access_items", item["id"],
              {"decision": item["decision"], "note": note, "username": item["username"], "changes": changes,
               "verified": bool(verified)})
    return context_data(c.db, c.app, review["id"])


NO_CHANGE = ("Hesabın rolü, birimleri, dış denetçi işareti ve erişim sonu gözden geçirme başladığındaki gibi; "
             "değişiklik görünmüyor. Önce Kullanıcılar ekranında değişikliği yapın. Değişiklik platform dışında "
             "(ör. Entra ID grubunda) yapıldıysa bunu belirterek işaretleyin.")


def _changes(item, now, active):
    """Gözden geçirme başladığındaki görüntü (kalem) ile hesabın güncel erişimi arasındaki farklar (PLT-AN-12)."""
    if not active:
        return ["Hesap devre dışı"]
    if now is None:
        return []
    out = []
    if now["role"] != item["role"]:
        out.append(f"Rol: {authz.ROLES.get(item['role'], item['role'] or '—')} → "
                   f"{authz.ROLES.get(now['role'], now['role'] or '—')}")
    units = ", ".join(now["units"])
    if units != (item["units"] or ""):
        out.append(f"Birim: {item['units'] or '—'} → {units or '—'}")
    if bool(now["external"]) != bool(item["external"]):
        out.append("Dış denetçi: " + ("Evet → Hayır" if item["external"] else "Hayır → Evet"))
    if (now["expires_on"] or None) != (_day(item["expires_on"]) or None):
        out.append(f"Erişim sonu: {_day(item['expires_on']) or 'süresiz'} → {now['expires_on'] or 'süresiz'}")
    return out


def _access_now(db, app, user_id):
    active = one(db, "SELECT is_active FROM users WHERE id=?", (user_id,))
    now = next((u for u in platform_users(db, app) if u["user_id"] == user_id), None)
    return now, bool(active and active["is_active"])


def _csv(review, items):
    buffer = io.StringIO()
    writer = SafeCsv(buffer)
    writer.writerow(["Kullanıcı adı", "Ad", "Rol", "Birimler", "Dış denetçi", "Erişim sonu", "Son giriş", "İkinci etken",
                     "İşaretler",
                     "Karar", "Açıklama", "Karar veren", "Vekâleten", "Karar zamanı", "Uygulandı", "Uygulayan",
                     "Uygulama notu", "Doğrulanan değişiklik"])
    for i in items:
        writer.writerow([i["username"], i["display_name"] or "", authz.ROLES.get(i["role"], i["role"] or "—"),
                         i["units"] or "", "Evet" if i["external"] else "", _day(i["expires_on"]) or "",
                         _day(i["last_login_at"]) or "", SECOND_FACTORS.get(i["second_factor"], ""),
                         ", ".join(FLAGS[f][0] for f in (i["flags"] or "").split(",") if f in FLAGS),
                         DECISIONS.get(i["decision"], "Bekliyor"), i["comment"] or "", i["decided_by"] or "",
                         "Evet" if i["decided_on_behalf"] else "", str(i["decided_at"] or "")[:16], "Evet" if i["applied"] else "", i["applied_by"] or "",
                         i["apply_note"] or "", i["apply_changes"] or ("Platform dışında yapıldı (doğrulanmadı)"
                                                                       if i["applied"] and i["apply_verified"] == 0 else "")])
    return ("﻿" + buffer.getvalue()).encode("utf-8")


def complete(c):
    authz.require_human(c.principal)
    review = crud.get(c.db, REVIEWS, c.params["id"])
    _can_decide(c, review)
    items = rows(c.db, "SELECT * FROM tdr_platform_access_items WHERE review_id=? ORDER BY username", (review["id"],))
    pending = sum(1 for i in items if i["decision"] == "pending")
    if pending:
        raise crud.Conflict(f"{pending} hesapta karar bekleniyor")
    summary = {k: sum(1 for i in items if i["decision"] == k) for k in DECISIONS}
    summary["total"] = len(items)
    evidence_id = None
    if c.app.enabled("grc"):
        from .grc import store_file
        evidence_id = crud.insert(c.db, RESOURCES["evidence"], {
            "title": f"Platform erişim gözden geçirmesi — {review['code']}",
            "description": f"{len(items)} hesap gözden geçirildi: {summary['keep']} uygun, {summary['modify']} "
                           f"değişiklik, {summary['disable']} devre dışı kararı. Kapsam: {SCOPES[review['scope']]}.",
            "source": "system", "confidentiality": "confidential", "period_end": utcnow()[:10]}, c.principal)
        store_file(c.db, evidence_id, f"platform-erisim-{review['code']}.csv", _csv(review, items), c.principal.username)
        if review["control_id"]:
            c.db.execute("INSERT INTO tdr_evidence_controls (evidence_id, control_id) VALUES (?,?) ON CONFLICT DO NOTHING",
                         (evidence_id, review["control_id"]))
    c.db.execute("UPDATE tdr_platform_access_reviews SET status='completed', completed_at=?, evidence_id=?, summary=?, "
                 "updated_at=? WHERE id=?", (utcnow(), evidence_id, json.dumps(summary), utcnow(), review["id"]))
    audit.log(c.db, c.principal, "COMPLETE", "platform_access_reviews", review["id"], summary)
    return context_data(c.db, c.app, review["id"])


def export(c):
    _viewer(c)
    review = crud.get(c.db, REVIEWS, c.params["id"])
    items = rows(c.db, "SELECT * FROM tdr_platform_access_items WHERE review_id=? ORDER BY username", (review["id"],))
    audit.log(c.db, c.principal, "EXPORT", "platform_access_reviews", review["id"], {"items": len(items)})
    return Raw(_csv(review, items), "text/csv; charset=utf-8", f"platform-erisim-{review['code']}.csv")


def context_data(db, app, review_id):
    review = crud.get(db, REVIEWS, review_id)
    items = rows(db, "SELECT * FROM tdr_platform_access_items WHERE review_id=?", (review_id,))
    current = {u["user_id"]: u for u in platform_users(db, app)} if review["status"] != "draft" else {}
    active = {r["id"]: r["is_active"] for r in rows(db, "SELECT id, is_active FROM users")}
    for i in items:
        i["flags"] = [f for f in (i["flags"] or "").split(",") if f]
        now = current.get(i["user_id"])
        i["now_active"] = bool(active.get(i["user_id"]))
        i["changes"] = _changes(i, now, i["now_active"]) if review["status"] != "draft" else []
        i["changed"] = bool(now and i["changes"])
    order = {"pending": 0, "disable": 1, "modify": 2, "keep": 3}
    items.sort(key=lambda i: (order[i["decision"]], -sum(FLAGS[f][1] for f in i["flags"] if f in FLAGS),
                              (i["display_name"] or i["username"]).lower()))
    review["items"] = items
    review["counts"] = {k: sum(1 for i in items if i["decision"] == k) for k in ("pending", *DECISIONS)}
    review["unapplied"] = sum(1 for i in items if i["decision"] in ("modify", "disable") and not i["applied"])
    review["summary"] = json.loads(review["summary"]) if review["summary"] else None
    review["scope_label"] = SCOPES.get(review["scope"], review["scope"])
    review["flag_labels"] = {k: v[0] for k, v in FLAGS.items()}
    review["second_factors"] = SECOND_FACTORS
    review["apply_separation"] = _policy(db, "platform_access.apply_separation", True) is not False
    review["on_behalf"] = sum(1 for i in items if i["decided_on_behalf"])
    review["control"] = None
    if review["control_id"] and app.enabled("grc"):
        review["control"] = one(db, "SELECT id, code, name FROM tdr_controls WHERE id=?", (review["control_id"],))
    if review["status"] == "draft":
        review["preview"] = sum(1 for u in platform_users(db, app) if _in_scope(u, review["scope"]))
    return review


def context(c):
    _viewer(c)
    return context_data(c.db, c.app, c.params["id"])


# ------------------------------------------------------------------ hatırlatmalar

@reminder
def platform_access_reminders(db, app):
    """Geciken açık gözden geçirmeyi gözden geçirene; zamanı gelen dönemsel gözden geçirmeyi Yöneticilere bildirir."""
    n, today = 0, date.today().isoformat()
    for r in rows(db, "SELECT id, code, title, reviewer, due_date FROM tdr_platform_access_reviews WHERE status='open' "
                      "AND due_date < ?", (today,)):
        n += _notify(db, "platform_access.review", f"Platform erişim gözden geçirmesi gecikti: {r['code']}",
                     f"Son tarih {r['due_date']}. Kalan kararları verin ve gözden geçirmeyi tamamlayın.",
                     users=[r["reviewer"]], link=f"#/r/platform_access_reviews/{r['id']}",
                     object_type="platform_access_reviews", object_id=r["id"], dedupe=f"peg:late:{r['id']}:{r['due_date']}")
    admins = role_holders(db, ("ADMIN",))
    # K-062 (PLT-AN-14): süreli erişimi bitmek üzere olan hesap sahibine ve Yöneticilere, her bitiş tarihi için bir kez
    limit = (date.today() + timedelta(days=flag_days(db)["expiring"])).isoformat()
    for r in rows(db, """SELECT a.user_id, a.expires_on, a.external, u.username, u.display_name FROM tdr_user_access a
                         JOIN users u ON u.id=a.user_id WHERE u.is_active=1 AND a.expires_on IS NOT NULL
                         AND a.expires_on >= ? AND a.expires_on <= ? ORDER BY a.expires_on""", (today, limit)):
        day, name = str(r["expires_on"])[:10], r["display_name"] or r["username"]
        n += _notify(db, "platform_access.expiring", f"Platform erişiminiz {day} tarihinde sona eriyor",
                     f"Hesabınızın erişim süresi {day} günü bitiyor; bu tarihten sonra oturum açamazsınız. Erişimin "
                     "uzatılması gerekiyorsa Yöneticiye başvurun.", users=[r["username"]],
                     object_type="users", object_id=r["user_id"], dedupe=f"pa:exp:{r['user_id']}:{day}")
        n += _notify(db, "platform_access.expiring", f"Erişim süresi doluyor: {name} ({day})",
                     f"{name} hesabının{' (dış denetçi)' if r['external'] else ''} erişimi {day} günü bitiyor. "
                     "Uzatılacaksa Yönetim → Kullanıcılar ekranından bitiş tarihini güncelleyin; gerekmiyorsa bir şey "
                     "yapmayın, süre dolunca giriş kapanır.", users=[a for a in admins if a != r["username"]],
                     link="#/platform-access", object_type="users", object_id=r["user_id"],
                     dedupe=f"pa:exp:adm:{r['user_id']}:{day}")
    for scope, info in cadence(db).items():
        if info["state"] in ("due", "overdue"):
            n += _notify(db, "platform_access.review", f"Platform erişim gözden geçirmesi zamanı: {info['label']}",
                         f"Son tamamlanan gözden geçirmeden bu yana {info['months']} ay geçti. Yönetim → Platform Erişim "
                         "Gözden Geçirmesi ekranından yeni gözden geçirme başlatın.", users=admins, link="#/platform-access",
                         object_type="platform_access_reviews", dedupe=f"peg:due:{scope}:{today[:7]}")
    return n


def register(app):
    app.route("GET", API + "/platform-access", overview)
    app.route("POST", API + "/platform_access_reviews/{id}/launch", launch)
    app.route("POST", API + "/platform_access_reviews/{id}/keep", bulk_keep)
    app.route("POST", API + "/platform_access_reviews/{id}/complete", complete)
    app.route("GET", API + "/platform_access_reviews/{id}/context", context)
    app.route("GET", API + "/platform_access_reviews/{id}/export", export)
    app.route("POST", API + "/platform_access_items/{id}/decide", decide)
    app.route("POST", API + "/platform_access_items/{id}/apply", apply)

