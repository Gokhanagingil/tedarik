"""Oturum yolları ve kullanıcı yönetimi. Davranış KS GRC `app.py` ile aynıdır:

- `local`: `POST /api/login` (hız sınırlı), ilk girişte zorunlu parola değişimi, `POST /api/logout`.
- `entra`: `/auth/entra/start` -> Microsoft -> `/auth/entra/callback`; yerel parola yolları 403.
- `dev`: giriş yoktur; `/login` ana sayfaya yönlendirir.
- `/api/me` her modda; `/api/tdr/users` yönetici içindir. Entra modunda kullanıcı açılmaz (Entra ataması).
"""
import json
import logging
import re
from html import escape
from datetime import date
from urllib.parse import urlparse

from . import accounts, audit, auth as authz, crud, session
from .db import rows, utcnow
from .http import API, Raw, Reply, redirect
from .vendor import identity

USERNAME = re.compile(r"[a-zA-Z0-9_.-]{3,60}")   # KS GRC POST /api/admin/users ile aynı
HTML = "text/html; charset=utf-8"
LOG = logging.getLogger("tedarik")

STYLE = """<style>*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;background:#eef3f9;
color:#1a2940;font:15px system-ui,"Segoe UI",Arial}main{background:#fff;max-width:430px;width:calc(100% - 32px);padding:34px;
border-radius:18px;box-shadow:0 24px 65px #142b4b20}h1{margin:0;font-size:28px}h1 span{color:#168c86}
.muted{color:#64748b;line-height:1.6;margin:12px 0 28px}label{display:block;font-size:13px;font-weight:650;margin-bottom:18px}
input{display:block;width:100%;margin-top:8px;padding:12px;border:1px solid #cbd5e1;border-radius:9px;font:inherit}
button,a.button{display:block;width:100%;text-align:center;background:#2667db;color:#fff;border:0;border-radius:9px;padding:13px;
font:inherit;font-weight:650;cursor:pointer;text-decoration:none}button:disabled{opacity:.6}
.msg{color:#b42318;min-height:22px;margin-top:14px;font-size:13px}footer{font-size:12px;color:#94a3b8;margin-top:26px}
.note{background:#fff7e6;border:1px solid #f5c56b;color:#7a4b00;border-radius:9px;padding:10px 12px;font-size:13px;line-height:1.5;margin:0 0 20px}
.cancel{text-align:center;margin:18px 0 0;font-size:13px}.cancel a{color:#2667db}</style>"""
def _brand(name):
    """Uygulama adı `TEDARIK_APP_NAME` ile gelir (K-062, PLT-AN-07); ilk sözcük koyu, kalanı vurgulu."""
    first, _, rest = name.partition(" ")
    return f"<h1>{escape(first)}<span>{' ' + escape(rest) if rest else ''}</span></h1>"


def login_html(name, expired=False):
    notice = ('<p class="note" role="status">Oturumunuz uzun süre işlem yapılmadığı veya en uzun oturum süresi '
              'dolduğu için kapandı. Yeniden oturum açın.</p>') if expired else ""
    return f"""<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(name)} • Giriş</title><link rel="icon" href="data:,">{STYLE}<main>{_brand(name)}<p class="muted">Yönetişim, risk, uyum, denetim ve tedarikçi yönetimi</p>{notice}
<form id="login"><label>Kullanıcı adı<input name="username" autocomplete="username" required autofocus></label>
<label>Parola<input type="password" name="password" autocomplete="current-password" required></label>
<button id="submit" type="submit">Oturum aç</button><div id="message" class="msg" role="alert"></div></form>
<footer>Yalnızca yetkili personel</footer></main>
<script>document.getElementById('login').addEventListener('submit',async e=>{{e.preventDefault();
const b=document.getElementById('submit'),m=document.getElementById('message');b.disabled=true;m.textContent='';
try{{const r=await fetch('/api/login',{{method:'POST',headers:{{'Content-Type':'application/json'}},
body:JSON.stringify(Object.fromEntries(new FormData(e.target)))}});const v=await r.json();
if(!r.ok)throw Error(v.error||'Giriş başarısız');location.replace(v.must_change_password?'/change-password':'/');
}}catch(err){{m.textContent=err.message;b.disabled=false}}}});</script></html>"""


def change_html(name, forced=True):
    """forced: geçici parola (ilk giriş, zorunlu); değilse kullanıcının kendi isteğiyle değişim (K-062, PLT-AN-05)."""
    if forced:
        title, intro = "Parola belirle", ("Geçici parolayı en az 12 karakterli kendi parolanızla değiştirin. "
                                          "Son kullandığınız parolalar yeniden kullanılamaz.")
        current, action, cancel = "Geçici parola", "Parolayı değiştir ve devam et", ""
    else:
        title, intro = "Parola değiştir", ("Yeni parolanız en az 12 karakter olmalı ve son kullandığınız parolalardan "
                                           "biri olamaz. Değişiklikten sonra diğer oturumlarınız kapanır.")
        current, action = "Mevcut parola", "Parolayı değiştir"
        cancel = '<p class="cancel"><a href="/">Vazgeç ve geri dön</a></p>'
    return f"""<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(name)} • {title}</title><link rel="icon" href="data:,">{STYLE}<main>{_brand(name)}<p class="muted">{intro}</p>
<form id="change"><label>{current}<input name="current_password" type="password" autocomplete="current-password" required></label>
<label>Yeni parola<input name="new_password" type="password" autocomplete="new-password" minlength="12" required></label>
<button type="submit">{action}</button><div id="message" class="msg" role="alert"></div></form>{cancel}</main>
<script>document.getElementById('change').addEventListener('submit',async e=>{{e.preventDefault();
try{{const r=await fetch('/api/change-password',{{method:'POST',headers:{{'Content-Type':'application/json'}},
body:JSON.stringify(Object.fromEntries(new FormData(e.target)))}});const v=await r.json();
if(!r.ok)throw Error(v.error||'İşlem başarısız');location.replace('/');
}}catch(err){{document.getElementById('message').textContent=err.message}}}});</script></html>"""


def entra_html(name):
    return f"""<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(name)} • Kurumsal giriş</title><link rel="icon" href="data:,">{STYLE}<main>{_brand(name)}<p class="muted">Devam etmek için kurum hesabınızla oturum açın.</p>
<a class="button" href="/auth/entra/start">Microsoft ile giriş yap</a><footer>Yalnızca yetkili personel</footer></main></html>"""


def entra_success(name):
    return f"""<!doctype html><html lang="tr"><meta charset="utf-8"><title>{escape(name)} • Giriş</title><link rel="icon" href="data:,">
<p>Kurumsal oturum açıldı. <a href="/">{escape(name)} uygulamasına devam et</a></p><script>location.replace('/')</script></html>"""


def entra_denied(name):
    return f"""<!doctype html><html lang="tr"><meta charset="utf-8"><title>{escape(name)} • Giriş</title><link rel="icon" href="data:,">{STYLE}
<main>{_brand(name)}<p class="muted">Kurumsal oturum açılamadı. Giriş süresi dolmuş olabilir; tekrar deneyin. Sorun sürerse
yöneticinizden {escape(name)} uygulama rolünüzü ve MFA ilkesini kontrol etmesini isteyin.</p>
<a class="button" href="/login">Tekrar giriş yap</a></main></html>"""


def page(content, status=200, cookie=None):
    return status, Reply(Raw(content, HTML), {"Set-Cookie": cookie} if cookie else None)


def _credentials(c):
    if len(json.dumps(c.body)) > 8192:
        raise crud.Invalid("Geçersiz istek boyutu")
    return c.body


# ------------------------------------------------------------------ açık yollar

def login_page(c):
    mode = c.app.config.auth_mode
    if mode == "dev":
        return redirect("/")
    name = c.app.config.app_name
    return page(entra_html(name) if mode == "entra" else login_html(name, expired=c.query.get("expired") == "1"))


def login(c):
    config = c.app.config
    if config.auth_mode == "entra":
        raise crud.Forbidden("Kurum hesabınızla giriş yapın")
    if config.auth_mode != "local":
        raise crud.NotFound("Bu modda parola girişi yoktur")
    origin = c.headers.get("Origin")   # tarayıcı gönderir; JSON istemcileri göndermeyebilir (KS GRC)
    if origin is not None and origin != c.app.expected_origin(c.headers):
        raise crud.Forbidden("Güvenlik doğrulaması başarısız")
    body = _credentials(c)
    username, password = body.get("username", ""), body.get("password", "")
    if not isinstance(username, str) or not isinstance(password, str):
        raise crud.Invalid("Kullanıcı adı ve parola gerekli")
    if not 1 <= len(username) <= 80 or not 1 <= len(password) <= 1024:
        return 401, {"error": "Kullanıcı adı veya parola yanlış"}
    key = (c.client, username)
    # (adres, kullanıcı) sınırı ve adresten bağımsız kullanıcı sınırı (dağıtık deneme, PLT-AN-02, K-060)
    if not c.app.login_limiter.hit(key) or not c.app.user_login_limiter.hit(username):
        return 429, {"error": "Çok fazla giriş denemesi; daha sonra tekrar deneyin"}
    account = identity.authenticate(c.db, username, password)
    if not account or not c.db.execute("SELECT 1 FROM tdr_user_roles WHERE user_id=?", (account["id"],)).fetchone():
        _login_failed(c, username, "rolü yok" if account else "parola yanlış veya hesap kapalı")
        return 401, {"error": "Kullanıcı adı veya parola yanlış"}
    if authz.access_of(c.db, account["id"])["expired"]:
        _login_failed(c, username, "erişim süresi dolmuş")
        return 401, {"error": "Hesabınızın erişim süresi doldu; yöneticinize başvurun"}
    if account["must_change_password"] and accounts.temp_password_expired(c.db, account["id"]):
        _login_failed(c, username, "geçici parolanın süresi dolmuş")     # PLT-AN-04
        return 401, {"error": "Geçici parolanızın süresi doldu; yöneticinizden yeni geçici parola isteyin"}
    token = identity.new_session(c.db, account["id"])
    audit.log(c.db, audit.actor(account["username"], "session"), "LOGIN", "users", account["id"],
              description=f"Parola ile giriş ({c.client})")
    c.app.login_limiter.clear(key)
    c.app.user_login_limiter.clear(username)
    return 200, Reply({"username": account["username"], "must_change_password": bool(account["must_change_password"])},
                      {"Set-Cookie": session.cookie(token, config)})


def _login_failed(c, username, reason):
    """Başarısız giriş izi (PLT-AN-01). Var olmayan kullanıcı adı ize yazılmaz: parola yanlışlıkla kullanıcı adı
    alanına yazılmış olabilir."""
    row = c.db.execute("SELECT id, username FROM users WHERE username=?", (username,)).fetchone()
    audit.log(c.db, audit.actor(row["username"] if row else "(bilinmeyen kullanıcı)", "session"), "LOGIN_FAILED",
              "users", row["id"] if row else None,
              description=f"Başarısız giriş: {reason if row else 'kullanıcı adı yok'} ({c.client})")


def entra_host_ok(c):
    return (c.headers.get("Host") or "").lower() == urlparse(c.app.auth.entra.config.redirect).netloc.lower()


def entra_start(c):
    if not entra_host_ok(c):
        raise crud.Invalid("Kurumsal uygulama adresini kullanın")
    destination, flow_cookie = c.app.auth.entra.begin()
    return redirect(destination, flow_cookie)


def entra_callback(c):
    from .vendor import entra_auth
    provider = c.app.auth.entra
    if not entra_host_ok(c):
        raise crud.Invalid("Kurumsal uygulama adresini kullanın")
    try:
        verified = provider.finish(c.raw_query, c.headers.get("Cookie", ""))
        oid, role, expiry, display = verified
        c.db.lock("entra:" + oid)
        user_id = identity.entra_account(c.db, provider.config.tenant, oid, display)
        if user_id is None:
            raise entra_auth.Denied("inactive_account")
        _entra_email(c, user_id, getattr(verified, "email", None))
        token = identity.new_session(c.db, user_id, scope=provider.config.session_scope, role=role, expires=expiry)
        name = c.db.execute("SELECT username FROM users WHERE id=?", (user_id,)).fetchone()
        audit.log(c.db, audit.actor(name["username"] if name else oid, "session"), "LOGIN", "users", user_id,
                  description=f"Entra ID ile giriş ({c.client})")
    except entra_auth.Denied as exc:
        LOG.warning("Entra oturumu reddedildi (%s)", exc)      # neden kodu gizli bilgi içermez
        audit.log(c.db, audit.actor("(entra)", "session"), "LOGIN_FAILED", "users", None,
                  description=f"Entra oturumu reddedildi: {exc} ({c.client})")
        return page(entra_denied(c.app.config.app_name), 403)
    except entra_auth.Unavailable as exc:
        LOG.warning("Entra kullanılamıyor (%s)", exc)
        return 503, {"error": "Kurumsal oturum hizmeti geçici olarak kullanılamıyor"}
    return page(entra_success(c.app.config.app_name), cookie=session.cookie(token, c.app.config))


def _entra_email(c, user_id, email):
    """K-062 (PLT-AN-27): Entra hesabının e-postası boşsa doğrulanmış belirteçteki adres yazılır; bildirimler gider.
    Yönetici elle bir adres girdiyse üzerine yazılmaz; adres başka hesapta kayıtlıysa yazılmaz (eşsizlik)."""
    if not email:
        return
    row = c.db.execute("SELECT username, email FROM users WHERE id=?", (user_id,)).fetchone()
    if not row or row["email"]:
        return
    if c.db.execute("SELECT id FROM users WHERE lower(email)=? AND id<>?", (email, user_id)).fetchone():
        LOG.warning("Entra e-postası başka bir hesapta kayıtlı; yazılmadı")
        return
    c.db.execute("UPDATE users SET email=?, updated_at=? WHERE id=?", (email, utcnow(), user_id))
    audit.log(c.db, audit.actor(row["username"], "session"), "UPDATE", "users", user_id, {"email": email},
              description="E-posta Entra ID kimlik belirtecinden alındı")


# ------------------------------------------------------------------ oturumlu yollar

def home(c):
    from .ui import shell
    return shell(c)


def me(c):
    return c.principal.public()


def change_page(c):
    if c.app.config.auth_mode != "local" or c.principal.auth_type != "session":
        return redirect("/")
    row = c.db.execute("SELECT must_change_password FROM users WHERE id=?", (c.principal.user_id,)).fetchone()
    return page(change_html(c.app.config.app_name, forced=bool(row and row["must_change_password"])))


def change_password(c):
    if c.app.config.auth_mode == "entra":
        raise crud.Forbidden("Parolalar Entra ID üzerinden yönetilir")
    if c.principal.auth_type != "session":
        raise crud.Forbidden("Kullanıcı oturumu gerekli")
    body = _credentials(c)
    previous, updated = body.get("current_password"), body.get("new_password")
    if not isinstance(previous, str) or not isinstance(updated, str):
        raise crud.Invalid("Parolalar gerekli")
    if previous == updated:
        raise crud.Invalid("Yeni parola eski paroladan farklı olmalı")
    row = c.db.execute("SELECT password_hash, must_change_password FROM users WHERE id=?",
                       (c.principal.user_id,)).fetchone()
    if not row or not identity.verify_password(previous, row["password_hash"]):
        raise crud.Forbidden("Mevcut parola yanlış")
    if accounts.reused_password(c.db, c.principal.user_id, updated, identity.verify_password):
        raise crud.Invalid(f"Yeni parola son {accounts.password_history_size(c.db)} parolanızdan biri olamaz")
    if not row["must_change_password"]:                   # geçici parola geçmişe girmez
        accounts.remember_password(c.db, c.principal.user_id, row["password_hash"])
    c.db.execute("UPDATE users SET password_hash=?, must_change_password=0, updated_at=? WHERE id=?",
                 (identity.hash_password(updated), utcnow(), c.principal.user_id))
    accounts.temp_password_changed(c.db, c.principal.user_id)
    c.db.execute("DELETE FROM auth_sessions WHERE user_id=?", (c.principal.user_id,))
    token = identity.new_session(c.db, c.principal.user_id)
    audit.log(c.db, c.principal, "PASSWORD", "users", c.principal.user_id)
    return 200, Reply({"changed": True}, {"Set-Cookie": session.cookie(token, c.app.config)})


def logout(c):
    if c.principal.auth_type != "session":
        raise crud.Forbidden("Kullanıcı oturumu gerekli")
    identity.revoke(c.db, c.headers.get("Cookie", ""), enterprise=c.app.config.auth_mode == "entra")
    audit.log(c.db, c.principal, "LOGOUT", "users", c.principal.user_id, description=f"Çıkış ({c.client})")
    return 200, Reply({"logged_out": True}, {"Set-Cookie": session.cookie("", c.app.config, clear=True)})


# ------------------------------------------------------------------ kullanıcı yönetimi

def _admin(c):
    authz.require_human(c.principal)
    authz.require(c.principal, "admin")


def _user(c, user_id):
    row = c.db.execute("SELECT id, username, display_name, email, is_active, created_at, last_login_at, "
                       "must_change_password FROM users WHERE id=?", (user_id,)).fetchone()
    if not row:
        raise crud.NotFound("Kullanıcı bulunamadı")
    user = dict(row)
    role = c.db.execute("SELECT role FROM tdr_user_roles WHERE user_id=?", (user_id,)).fetchone()
    user["role"] = role["role"] if role else None
    user["org_unit_ids"] = [r["org_unit_id"] for r in c.db.execute(
        "SELECT org_unit_id FROM tdr_user_units WHERE user_id=? ORDER BY org_unit_id", (user_id,)).fetchall()]
    user["kind"] = "entra" if user["username"].startswith("entra:") else "local"
    access = authz.access_of(c.db, user_id)
    user["access_expires"], user["external"], user["access_expired"] = access["expires_on"], access["external"], access["expired"]
    user["audit_ids"] = [r["audit_id"] for r in c.db.execute(
        "SELECT audit_id FROM tdr_user_audits WHERE user_id=? ORDER BY audit_id", (user_id,)).fetchall()]
    # geçici parola durumu (PLT-AN-04): pending (süresi işliyor) | expired | legacy (süresiz, karardan önce verilmiş)
    user["must_change_password"] = bool(user["must_change_password"])
    temp = c.db.execute("SELECT expires_at, changed_at FROM tdr_temp_passwords WHERE user_id=?", (user_id,)).fetchone()
    user["temp_password_expires_at"] = str(temp["expires_at"]) if temp and not temp["changed_at"] else None
    user["temp_status"] = None if not user["must_change_password"] or user["kind"] == "entra" else \
        "legacy" if not user["temp_password_expires_at"] else \
        "expired" if accounts.temp_password_expired(c.db, user_id) else "pending"
    return user


def _role_of(c, user_id):
    """Yerel hesapta rol tablosu; Entra hesabında son oturumdaki uygulama rolü (henüz giriş yoksa bilinmez)."""
    entra = c.app.config.auth_mode == "entra" or c.db.execute(
        "SELECT 1 FROM users WHERE id=? AND username LIKE 'entra:%'", (user_id,)).fetchone() is not None
    return authz.stored_role(c.db, user_id, entra)


def _set_access(c, user_id, body):
    """Erişim süresi, dış denetçi bayrağı ve denetim kapsamı (K-026)."""
    current = authz.access_of(c.db, user_id)
    expires = body.get("access_expires", current["expires_on"])
    external = body.get("external", int(current["external"]))
    if expires not in (None, ""):
        try:
            if date.fromisoformat(str(expires)).isoformat() != str(expires):
                raise ValueError
        except ValueError:
            raise crud.Invalid("Erişim sonu YYYY-AA-GG olmalı") from None
    else:
        expires = None
    if external not in (0, 1, True, False):
        raise crud.Invalid("external 0 veya 1 olmalı")
    if external and not expires:
        raise crud.Invalid("Dış denetçi hesabı süreli olmalı (erişim sonu tarihi)")
    if external and _role_of(c, user_id) != "AUDITOR":           # rol ve yetki matrisi: dış denetçi = Denetçi (DNT-AN-47)
        raise crud.Invalid("Dış denetçi işareti yalnızca Denetçi rolündeki hesaba verilir")
    if user_id == c.principal.user_id and (external or expires):
        raise crud.Invalid("Kendi hesabınızı süreli veya dış denetçi yapamazsınız")
    if c.db.execute("SELECT 1 FROM tdr_user_access WHERE user_id=?", (user_id,)).fetchone():
        c.db.execute("UPDATE tdr_user_access SET expires_on=?, external=?, updated_by=?, updated_at=? WHERE user_id=?",
                     (expires, int(bool(external)), c.principal.username, utcnow(), user_id))
    else:
        c.db.execute("INSERT INTO tdr_user_access (user_id, expires_on, external, updated_by, updated_at) VALUES (?,?,?,?,?)",
                     (user_id, expires, int(bool(external)), c.principal.username, utcnow()))
    if "audit_ids" in body:
        ids = body["audit_ids"]
        if not isinstance(ids, list) or any(type(i) is not int for i in ids) or len(ids) > 200:
            raise crud.Invalid("audit_ids tamsayı listesi olmalı")
        found = {r["id"] for r in c.db.execute(f"SELECT id FROM tdr_audits WHERE id IN ({','.join('?' * len(ids)) or 'NULL'})",
                                               tuple(ids)).fetchall()} if ids else set()
        if found != set(ids):
            raise crud.Invalid("Bulunamayan denetim seçildi")
        c.db.execute("DELETE FROM tdr_user_audits WHERE user_id=?", (user_id,))
        for audit_id in sorted(set(ids)):
            c.db.execute("INSERT INTO tdr_user_audits (user_id, audit_id, assigned_by, assigned_at) VALUES (?,?,?,?)",
                         (user_id, audit_id, c.principal.username, utcnow()))
    if (expires and expires < date.today().isoformat()):
        c.db.execute("DELETE FROM auth_sessions WHERE user_id=?", (user_id,))


PRIVILEGED = ("ADMIN", "SUPPLIER_MANAGER")


def _other_admins(c, user_id):
    """Bu hesap dışındaki etkin, süresi geçmemiş Yöneticiler (yerel rol tablosu)."""
    today = date.today().isoformat()
    return [r["username"] for r in rows(c.db, """SELECT u.username FROM users u JOIN tdr_user_roles r ON r.user_id=u.id
        LEFT JOIN tdr_user_access a ON a.user_id=u.id WHERE r.role='ADMIN' AND u.is_active=1 AND u.id<>?
        AND (a.expires_on IS NULL OR a.expires_on >= ?) ORDER BY u.username""", (user_id, today))]


def _keep_an_admin(c, user_id, current):
    """Son etkin Yöneticinin rolü düşürülemez ve hesabı kapatılamaz (PLT-AN-08)."""
    if current.get("role") == "ADMIN" and current.get("is_active") and not _other_admins(c, user_id):
        raise crud.Conflict("Sistemde en az bir etkin Yönetici kalmalı; önce başka bir hesaba Yönetici rolü verin")


def _set_role(c, user_id, role):
    if role not in authz.ROLES:
        raise crud.Invalid("role şunlardan biri olmalı: " + ", ".join(authz.ROLES))
    previous = authz.stored_role(c.db, user_id, False)
    if user_id == c.principal.user_id and previous and role != previous:
        raise crud.Invalid("Kendi rolünüzü değiştiremezsiniz; başka bir Yönetici değiştirir")
    if role != "AUDITOR" and authz.access_of(c.db, user_id)["external"] and c.body.get("external", 1):
        raise crud.Invalid("Dış denetçi hesabının rolü Denetçi olmalı; rolü değiştirmek için önce dış denetçi "
                           "işaretini kaldırın")
    c.db.execute("INSERT INTO tdr_user_roles (user_id, role, assigned_by, assigned_at) VALUES (?,?,?,?) "
                 "ON CONFLICT(user_id) DO UPDATE SET role=excluded.role, assigned_by=excluded.assigned_by, "
                 "assigned_at=excluded.assigned_at", (user_id, role, c.principal.username, utcnow()))
    if role in PRIVILEGED and role != previous:
        # ayrıcalıklı rol tek kişinin işlemiyle verilir; diğer Yöneticiler hemen haberdar edilir (PLT-AN-08)
        name = c.db.execute("SELECT username FROM users WHERE id=?", (user_id,)).fetchone()["username"]
        from . import notify
        notify.enqueue(c.db, "user.privileged_role", f"Ayrıcalıklı rol verildi: {name} → {authz.ROLES[role]}",
                       f"{c.principal.username} kullanıcısı {name} hesabına {authz.ROLES[role]} rolünü verdi"
                       f"{' (önceki rol: ' + authz.ROLES.get(previous, previous) + ')' if previous else ''}. Bu atamayı "
                       "siz yapmadıysanız veya beklemiyorsanız Kullanıcılar ekranından ve denetim izinden doğrulayın.",
                       users=[a for a in _other_admins(c, user_id) if a != c.principal.username],
                       link="#/users", object_type="users", object_id=user_id)


def _set_units(c, user_id, ids):
    if not isinstance(ids, list) or any(type(i) is not int for i in ids):
        raise crud.Invalid("org_unit_ids tamsayı listesi olmalı")
    c.db.execute("DELETE FROM tdr_user_units WHERE user_id=?", (user_id,))
    for unit in sorted(set(ids)):
        c.db.execute("INSERT INTO tdr_user_units (user_id, org_unit_id, assigned_by, assigned_at) VALUES (?,?,?,?)",
                     (user_id, unit, c.principal.username, utcnow()))


def list_users(c):
    _admin(c)
    return [_user(c, r["id"]) for r in rows(c.db, "SELECT id FROM users ORDER BY id")]


def create_user(c):
    _admin(c)
    if c.app.config.auth_mode == "entra":
        raise crud.Forbidden("Kullanıcı atamalarını Entra ID üzerinden yapın")
    body = dict(c.body)
    username = body.pop("username", "")
    if not isinstance(username, str) or not USERNAME.fullmatch(username):
        raise crud.Invalid("Kullanıcı adı 3–60 karakter (harf, rakam, . _ -) olmalı")
    unknown = set(body) - {"display_name", "role", "org_unit_ids"}
    if unknown:
        raise crud.Invalid("Bilinmeyen alan: " + ", ".join(sorted(unknown)))
    display = body.get("display_name")
    if display is not None and (not isinstance(display, str) or not 1 <= len(display.strip()) <= 160):
        raise crud.Invalid("display_name 1–160 karakter olmalı")
    if c.db.execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone():
        raise crud.Conflict("Bu kullanıcı adı zaten kullanılıyor")
    password = session.provision(c.db, username, display.strip() if display else None, issued_by=c.principal.username)
    user_id = c.db.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()["id"]
    _set_role(c, user_id, body.get("role"))
    _set_units(c, user_id, body.get("org_unit_ids", []))
    audit.log(c.db, c.principal, "CREATE", "users", user_id,
              {"username": username, "role": body.get("role"), "org_unit_ids": body.get("org_unit_ids", [])})
    return 201, {**_user(c, user_id), "temporary_password": password, "must_change_password": True}


def update_user(c):
    _admin(c)
    user_id = c.params["id"]
    current = _user(c, user_id)
    body = c.body
    allowed = {"is_active", "display_name", "email", "role", "org_unit_ids", "access_expires", "external", "audit_ids",
               "reason"}
    if not body or set(body) - allowed or set(body) == {"reason"}:
        raise crud.Invalid("Güncellenebilir alanlar: " + ", ".join(sorted(allowed - {"reason"})))
    fields = {}
    if "is_active" in body:
        if body["is_active"] not in (0, 1, True, False):
            raise crud.Invalid("Aktiflik 0 veya 1 olmalı")
        if not body["is_active"] and user_id == c.principal.user_id:
            raise crud.Invalid("Kendi hesabınızı devre dışı bırakamazsınız")
        if not body["is_active"]:
            _keep_an_admin(c, user_id, current)
        elif not current["is_active"] and len(str(body.get("reason") or "").strip()) < 10:
            # devre dışı hesabı yeniden açmak ayrı ve gerekçeli işlemdir (PLT-AN-09)
            raise crud.Invalid("Devre dışı hesabı yeniden etkinleştirmenin gerekçesini yazın (en az 10 karakter)")
        fields["is_active"] = int(bool(body["is_active"]))
    if "role" in body and user_id == c.principal.user_id and body["role"] != current.get("role"):
        raise crud.Invalid("Kendi rolünüzü değiştiremezsiniz; başka bir Yönetici değiştirir")
    if "role" in body and body["role"] != "ADMIN":
        _keep_an_admin(c, user_id, current)
    for key in ("display_name", "email"):
        if key in body:
            if body[key] is not None and (not isinstance(body[key], str) or len(body[key]) > 254):
                raise crud.Invalid(f"{key} metin olmalı")
            fields[key] = body[key]
    if fields:
        c.db.execute("UPDATE users SET " + ", ".join(f"{k}=?" for k in fields) + ", updated_at=? WHERE id=?",
                     (*fields.values(), utcnow(), user_id))
    if fields.get("is_active") == 0:
        c.db.execute("DELETE FROM auth_sessions WHERE user_id=?", (user_id,))   # açık oturum hemen kapanır
    if "role" in body:
        if c.app.config.auth_mode == "entra" or current["kind"] == "entra":
            raise crud.Forbidden("Kurumsal kullanıcının rolü Entra uygulama rolüyle verilir")
        _set_role(c, user_id, body["role"])
    if "org_unit_ids" in body:
        _set_units(c, user_id, body["org_unit_ids"])
    if {"access_expires", "external", "audit_ids"} & set(body):
        _set_access(c, user_id, body)
    audit.log(c.db, c.principal, "UPDATE", "users", user_id, audit.update_changes(current, body))
    return _user(c, user_id)


def reset_password(c):
    """Yönetici yerel hesaba yeni geçici parola verir; açık oturumlar kapanır, ilk girişte değiştirilir."""
    _admin(c)
    authz.require_human(c.principal)
    current = _user(c, c.params["id"])
    if c.app.config.auth_mode == "entra" or current["kind"] == "entra":
        raise crud.Forbidden("Kurumsal hesabın parolası Entra ID'de yönetilir")
    if c.params["id"] == c.principal.user_id:
        raise crud.Invalid("Kendi parolanızı Parola değiştir ekranından değiştirin")
    if not current["is_active"]:
        # parola sıfırlama hesabı açmaz; erişim gözden geçirmesinde kapatılan hesap tek düğmeyle geri gelmez (PLT-AN-09)
        raise crud.Conflict("Devre dışı hesaba parola verilemez; önce hesabı gerekçeyle yeniden etkinleştirin")
    password = session.provision(c.db, current["username"], current["display_name"], reset=True,
                                 issued_by=c.principal.username)
    audit.log(c.db, c.principal, "RESET_PASSWORD", "users", c.params["id"], {"username": current["username"]})
    return {**_user(c, c.params["id"]), "temporary_password": password, "must_change_password": True}


def directory(c):
    """Davet ve sahip seçimi için etkin kullanıcıların adı ve görünen adı (parola, rol bilgisi yok)."""
    authz.require_human(c.principal)
    authz.require(c.principal, "write")
    return rows(c.db, "SELECT username, display_name FROM users WHERE is_active=1 ORDER BY display_name, username")


def register(app):
    app.route("GET", API + "/directory", directory)
    app.login_limiter = session.LoginLimiter()
    app.user_login_limiter = session.LoginLimiter(attempts=30)    # kullanıcı başına, tüm adreslerden 5 dakikada 30
    app.route("GET", "/login", login_page, public=True)
    app.route("POST", "/api/login", login, public=True)
    if app.auth.entra:
        app.route("GET", "/auth/entra/start", entra_start, public=True)
        app.route("GET", session.CALLBACK, entra_callback, public=True)
    app.route("GET", "/", home)
    app.route("GET", "/index.html", home)
    app.route("GET", "/api/me", me)
    app.route("GET", "/change-password", change_page)
    app.route("POST", "/api/change-password", change_password)
    app.route("POST", "/api/logout", logout)
    app.route("GET", API + "/users", list_users)
    app.route("POST", API + "/users", create_user)
    app.route("PATCH", API + "/users/{id}", update_user)
    app.route("POST", API + "/users/{id}/reset-password", reset_password)
    assert accounts.USER_ROLES   # kaynak kaydı http içe aktarımında yapılır
