"""Oturum yolları ve kullanıcı yönetimi. Davranış KS GRC `app.py` ile aynıdır:

- `local`: `POST /api/login` (hız sınırlı), ilk girişte zorunlu parola değişimi, `POST /api/logout`. TOTP'li hesapta
  parola adımı oturum açmaz; kod `POST /api/login/verify` ile verilir. Kullanıcı TOTP'yi `/mfa` sayfasından kurar ve
  kapatır; Yönetici sıfırlar (K-073, mfa.py).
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

from . import accounts, audit, auth as authz, crud, mfa, session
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
.cancel{text-align:center;margin:18px 0 0;font-size:13px}.cancel a,.cancel button{color:#2667db}
.cancel button{display:inline;width:auto;background:none;padding:0;font-weight:400;text-decoration:underline}
.ok{background:#ecfdf3;border:1px solid #9ad8b4;color:#14532d;border-radius:9px;padding:10px 12px;font-size:13px;line-height:1.5;margin:0 0 20px}
.bad{background:#fef3f2;border-color:#f4b4ae;color:#912018}ol.steps{padding-left:20px;line-height:1.55;font-size:14px;margin:0 0 18px}
.qr{display:block;width:216px;height:216px;margin:4px auto 14px;image-rendering:pixelated;border:1px solid #e2e8f0;border-radius:9px}
.secret{display:block;font:650 17px ui-monospace,Consolas,monospace;letter-spacing:.05em;background:#f1f5f9;border-radius:9px;
padding:12px;text-align:center;word-spacing:.35em;margin:0 0 12px;user-select:all}
details{font-size:12.5px;color:#64748b;margin:0 0 18px}details code{display:block;word-break:break-all;margin-top:6px;user-select:all}
button.danger{background:#b42318}</style>"""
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
<form id="verify" hidden><p class="muted">İki adımlı doğrulama açık. Telefonunuzdaki kimlik doğrulama uygulamasının
gösterdiği 6 haneli kodu girin.</p><label>Doğrulama kodu<input name="code" inputmode="numeric" autocomplete="one-time-code"
pattern="[0-9 ]{{6,7}}" maxlength="7" required></label><button id="verifySubmit" type="submit">Doğrula ve oturum aç</button>
<div id="verifyMessage" class="msg" role="alert"></div><p class="cancel"><a href="/login">Baştan başla</a></p></form>
<footer>Yalnızca yetkili personel</footer></main>{LOGIN_SCRIPT}</html>"""


# Giriş sayfasının betiği (K-073): parola adımı TOTP isterse bekleyen giriş belirteci yalnızca bellekte tutulur ve
# kodla birlikte gönderilir; süresi dolar veya deneme hakkı biterse parola adımına dönülür.
LOGIN_SCRIPT = """<script>const $=id=>document.getElementById(id);let pending=null;
const go=v=>location.replace(v.must_change_password?'/change-password':v.mfa_setup_required?'/mfa':'/');
const post=(url,body)=>fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
$('login').addEventListener('submit',async e=>{e.preventDefault();const b=$('submit'),m=$('message');b.disabled=true;m.textContent='';
try{const r=await post('/api/login',Object.fromEntries(new FormData(e.target)));const v=await r.json();
if(!r.ok)throw Error(v.error||'Giriş başarısız');
if(v.mfa_required){pending={username:v.username,challenge:v.challenge};e.target.hidden=true;$('verify').hidden=false;
$('verify').elements.code.focus();return}go(v);
}catch(err){m.textContent=err.message;b.disabled=false}});
$('verify').addEventListener('submit',async e=>{e.preventDefault();const b=$('verifySubmit'),m=$('verifyMessage');
b.disabled=true;m.textContent='';const code=e.target.elements.code;
try{const r=await post('/api/login/verify',{...pending,code:code.value});const v=await r.json();
if(!r.ok){if(v.restart){pending=null;e.target.hidden=true;e.target.reset();$('login').hidden=false;
$('login').elements.password.value='';$('submit').disabled=false;$('message').textContent=v.error||'Yeniden giriş yapın';
b.disabled=false;$('login').elements.password.focus();return}throw Error(v.error||'Doğrulama başarısız')}go(v);
}catch(err){m.textContent=err.message;b.disabled=false;code.select()}});</script>"""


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


def mfa_html(name, state):
    """İki adımlı doğrulama sayfası (K-073). state: mode, status (None | pending | active), enabled_at, forced, key."""
    status, mode, forced = state["status"], state["mode"], state["forced"]
    back = ('<p class="cancel"><button id="logout" type="button">Çıkış yap</button></p>' if forced
            else '<p class="cancel"><a href="/">Geri dön</a></p>')
    if status == "active":
        since = escape(str(state["enabled_at"] or "")[:10])
        body = (f'<p class="ok" role="status">İki adımlı doğrulama açık{" (" + since + " tarihinden beri)" if since else ""}. '
                'Girişte parolanızdan sonra uygulamanızdaki kod sorulur.</p>')
        if mode == "required":
            body += ('<p class="note">Kurum politikası iki adımlı doğrulamayı zorunlu kılıyor; kapatılamaz. Telefonunuzu '
                     'değiştirirseniz veya kaybederseniz Yöneticinizden sıfırlamasını isteyin; sonraki girişte yeniden '
                     'kurarsınız.</p>')
        else:
            if mode == "off":
                body += ('<p class="note">Kurum politikası şu an ikinci adımı istemiyor; girişte kod sorulmaz. Kaydınız '
                         'saklanır, politika yeniden açılırsa kod sorulur.</p>')
            body += ('<form id="disable"><label>Mevcut parola<input name="current_password" type="password" '
                     'autocomplete="current-password" required></label><label>Doğrulama kodu<input name="code" '
                     'inputmode="numeric" autocomplete="one-time-code" pattern="[0-9 ]{6,7}" maxlength="7" required></label>'
                     '<button class="danger" type="submit">İki adımlı doğrulamayı kapat</button>'
                     '<div class="msg" role="alert"></div></form>')
    elif mode == "off":
        body = '<p class="note">İki adımlı doğrulama kurum politikasıyla kapalı.</p>'
    elif not state["key"]:
        body = f'<p class="note bad" role="alert">{escape(mfa.KEY_MISSING)}.</p>'
    else:
        body = ('<p class="note">Kurum politikası gereği devam etmeden önce iki adımlı doğrulamayı kurmanız gerekiyor.</p>'
                if forced else "")
        password = "" if forced else ('<label>Mevcut parola<input name="current_password" type="password" '
                                      'autocomplete="current-password" required></label>')
        body += ('<form id="start"><p class="muted">Telefonunuza bir kimlik doğrulama uygulaması kurun (ör. Microsoft '
                 'Authenticator, Google Authenticator veya başka bir TOTP uygulaması). Uygulama 30 saniyede bir yeni '
                 f'6 haneli kod üretir; girişte parolanızdan sonra bu kod sorulur.</p>{password}'
                 '<button type="submit">Kurulumu başlat</button><div class="msg" role="alert"></div></form>'
                 '<form id="confirm" hidden><ol class="steps"><li>Uygulamada yeni hesap ekleyin; QR kodunu okutun ya da '
                 'aşağıdaki anahtarı elle girin (zaman tabanlı).</li><li>Uygulamanın gösterdiği 6 haneli kodu yazın.</li></ol>'
                 '<img id="qr" class="qr" alt="Kimlik doğrulama uygulaması için QR kodu" hidden>'
                 '<code id="secret" class="secret"></code><details><summary>Kurulum bağlantısı (otpauth)</summary>'
                 '<code id="uri"></code></details><p class="note">Anahtar bu sayfadan ayrılınca bir daha gösterilmez; '
                 'kimseyle paylaşmayın.</p><label>Doğrulama kodu<input name="code" inputmode="numeric" '
                 'autocomplete="one-time-code" pattern="[0-9 ]{6,7}" maxlength="7" required></label>'
                 '<button type="submit">Doğrula ve aç</button><div class="msg" role="alert"></div></form>')
    return f"""<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(name)} • İki adımlı doğrulama</title><link rel="icon" href="data:,">{STYLE}<main>{_brand(name)}
<p class="muted">İki adımlı doğrulama: parolanıza ek olarak telefonunuzdaki uygulamanın ürettiği kod.</p>{body}{back}</main>
{MFA_SCRIPT}</html>"""


MFA_SCRIPT = """<script>const post=(url,body)=>fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify(body||{})}).then(async r=>{const v=await r.json();if(!r.ok)throw Error(v.error||'İşlem başarısız');return v});
const form=(id,run)=>{const f=document.getElementById(id);if(!f)return;f.addEventListener('submit',async e=>{e.preventDefault();
const b=f.querySelector('button[type=submit]'),m=f.querySelector('.msg');b.disabled=true;m.textContent='';
try{await run(Object.fromEntries(new FormData(f)),f)}catch(err){m.textContent=err.message;b.disabled=false}})};
form('start',async(data,f)=>{const v=await post('/api/mfa/setup',data);f.hidden=true;const c=document.getElementById('confirm');
document.getElementById('secret').textContent=v.secret_grouped;document.getElementById('uri').textContent=v.otpauth_uri;
const qr=document.getElementById('qr');if(v.qr_svg){qr.src=v.qr_svg;qr.hidden=false}c.hidden=false;c.elements.code.focus()});
form('confirm',async data=>{await post('/api/mfa/confirm',{code:data.code});location.replace('/')});
form('disable',async data=>{await post('/api/mfa/disable',data);location.replace('/mfa')});
const out=document.getElementById('logout');if(out)out.addEventListener('click',async()=>{
try{await post('/api/logout')}finally{location.replace('/login')}});</script>"""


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
    before = c.db.execute("SELECT last_login_at FROM users WHERE username=?", (username,)).fetchone()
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
    if mfa.login_requires_code(c.db, account["id"]):
        # K-073: parola doğru ama oturum açılmaz; son giriş zamanı kod doğrulanınca yazılır. Sayaçlar sıfırlanmaz:
        # parolayı bilen biri parola adımını yineleyerek kod denemesi sınırını aşamaz.
        c.db.execute("UPDATE users SET last_login_at=? WHERE id=?", (before["last_login_at"], account["id"]))
        return 200, {"username": account["username"], "mfa_required": True, "challenge": mfa.open_challenge(
            c.db, account["id"]), "expires_in": mfa.CHALLENGE_SECONDS}
    return _open_session(c, account, "Parola ile giriş")


def _open_session(c, account, how):
    token = identity.new_session(c.db, account["id"])
    audit.log(c.db, audit.actor(account["username"], "session"), "LOGIN", "users", account["id"],
              description=f"{how} ({c.client})")
    c.app.login_limiter.clear((c.client, account["username"]))
    c.app.user_login_limiter.clear(account["username"])
    setup = c.app.config.auth_mode == "local" and mfa.enrollment_required(c.db, account["id"])
    return 200, Reply({"username": account["username"], "must_change_password": bool(account["must_change_password"]),
                       "mfa_setup_required": setup}, {"Set-Cookie": session.cookie(token, c.app.config)})


CHALLENGE_GONE = "Doğrulama süresi doldu veya geçersiz; kullanıcı adı ve parolayla yeniden giriş yapın"


def login_verify(c):
    """İkinci adım (K-073): bekleyen giriş belirteci, kullanıcı adı ve TOTP kodu. Her deneme giriş sınırlarına sayılır;
    bekleyen giriş başına 5 yanlış koddan sonra parola adımı yinelenir. Yanlış kod `LOGIN_FAILED` olarak izlenir."""
    config = c.app.config
    if config.auth_mode == "entra":
        raise crud.Forbidden("Kurum hesabınızla giriş yapın")
    if config.auth_mode != "local":
        raise crud.NotFound("Bu modda parola girişi yoktur")
    origin = c.headers.get("Origin")
    if origin is not None and origin != c.app.expected_origin(c.headers):
        raise crud.Forbidden("Güvenlik doğrulaması başarısız")
    body = _credentials(c)
    username, token, code = body.get("username", ""), body.get("challenge", ""), body.get("code", "")
    if not all(isinstance(v, str) for v in (username, token, code)):
        raise crud.Invalid("Kullanıcı adı, doğrulama belirteci ve kod gerekli")
    if not 1 <= len(username) <= 80:
        return 401, {"error": CHALLENGE_GONE, "restart": True}
    if not c.app.login_limiter.hit((c.client, username)) or not c.app.user_login_limiter.hit(username):
        return 429, {"error": "Çok fazla giriş denemesi; daha sonra tekrar deneyin"}
    pending = mfa.find_challenge(c.db, token)
    if not pending or pending["username"] != username:
        _login_failed(c, username, "ikinci adım: doğrulama belirteci geçersiz, kullanılmış veya süresi dolmuş")
        return 401, {"error": CHALLENGE_GONE, "restart": True}
    try:
        result = mfa.verify(c.db, config, pending["user_id"], code)
    except mfa.KeyMissing as exc:
        LOG.error("TOTP sırrı çözülemedi (kullanıcı %s)", pending["user_id"])
        return 503, {"error": str(exc)}
    if result == "missing":                                    # bu arada Yönetici sıfırladı veya kullanıcı kapattı
        mfa.close_challenge(c.db, pending)
        _login_failed(c, username, "ikinci adım: iki adımlı doğrulama kaydı yok (sıfırlanmış)")
        return 401, {"error": CHALLENGE_GONE, "restart": True}
    if result != "ok":
        restart = mfa.challenge_failed(c.db, pending)
        _login_failed(c, username, "doğrulama kodu daha önce kullanılmış" if result == "replay"
                      else "doğrulama kodu yanlış")
        return 401, {"error": "Doğrulama kodu yanlış veya daha önce kullanılmış" + (
            "; deneme hakkı bitti, kullanıcı adı ve parolayla yeniden giriş yapın" if restart else ""), "restart": restart}
    mfa.close_challenge(c.db, pending)
    account = c.db.execute("SELECT id, username, is_active, must_change_password FROM users WHERE id=?",
                           (pending["user_id"],)).fetchone()
    # parola adımından bu yana hesap kapanmış, rolü alınmış veya erişim süresi dolmuş olabilir
    if not account or not account["is_active"] or not c.db.execute(
            "SELECT 1 FROM tdr_user_roles WHERE user_id=?", (account["id"],)).fetchone():
        _login_failed(c, username, "ikinci adım: hesap kapalı veya rolü yok")
        return 401, {"error": "Kullanıcı adı veya parola yanlış", "restart": True}
    if authz.access_of(c.db, account["id"])["expired"]:
        _login_failed(c, username, "erişim süresi dolmuş")
        return 401, {"error": "Hesabınızın erişim süresi doldu; yöneticinize başvurun", "restart": True}
    c.db.execute("UPDATE users SET last_login_at=? WHERE id=?", (identity.now().isoformat(), account["id"]))
    return _open_session(c, dict(account), "Parola ve doğrulama kodu (TOTP) ile giriş")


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


# ------------------------------------------------------------------ iki adımlı doğrulama (K-073)

def _local_session(c):
    if c.app.config.auth_mode != "local":
        raise crud.Forbidden("İki adımlı doğrulama yerel girişte bu ekrandan yönetilir; kurumsal girişte MFA Entra "
                             "ID'dedir")
    if c.principal.auth_type != "session":
        raise crud.Forbidden("Kullanıcı oturumu gerekli")


def _mfa_state(c):
    record = mfa.record(c.db, c.principal.user_id)
    mode = mfa.mode(c.db)
    status = record["status"] if record else None
    return {"mode": mode, "status": status, "enabled": status == "active",
            "enabled_at": record["enabled_at"] if status == "active" else None,
            "forced": c.principal.mfa_setup_required, "key": mfa.key_available(c.app.config),
            "can_disable": status == "active" and mode != "required"}


def mfa_page(c):
    if c.app.config.auth_mode != "local" or c.principal.auth_type != "session":
        return redirect("/")
    return page(mfa_html(c.app.config.app_name, _mfa_state(c)))


def mfa_status(c):
    """Kişinin kendi TOTP durumu; sır hiçbir durumda dönmez."""
    _local_session(c)
    state = _mfa_state(c)
    return {"mode": state["mode"], "enabled": state["enabled"], "enabled_at": state["enabled_at"],
            "pending": state["status"] == "pending", "setup_required": state["forced"],
            "can_disable": state["can_disable"], "key_configured": state["key"]}


def _mfa_attempt(c):
    if not c.app.mfa_limiter.hit(c.principal.user_id):
        raise crud.Conflict("Çok fazla deneme; 5 dakika sonra tekrar deneyin")


def _check_password(c, value):
    row = c.db.execute("SELECT password_hash FROM users WHERE id=?", (c.principal.user_id,)).fetchone()
    if not isinstance(value, str) or not row or not identity.verify_password(value, row["password_hash"]):
        raise crud.Forbidden("Mevcut parola yanlış")


def mfa_setup(c):
    """Kurulumu başlatır: yeni sır şifreli saklanır, sır ve otpauth URI bu yanıtta bir kez döner. İsteğe bağlı
    kurulumda mevcut parola istenir (ele geçirilmiş oturumla hesaba ikinci etken bağlanamasın); zorunlu kurulum parola
    adımının hemen ardındadır."""
    _local_session(c)
    body = _credentials(c)
    if not c.principal.mfa_setup_required:
        _mfa_attempt(c)
        _check_password(c, body.get("current_password"))
    try:
        data = mfa.begin(c.db, c.app.config, c.principal.user_id, c.principal.username)
    except mfa.KeyMissing as exc:
        return 503, {"error": str(exc)}
    from . import qr
    data["qr_svg"] = qr.svg_data_uri(data["otpauth_uri"])
    audit.log(c.db, c.principal, "MFA_SETUP", "users", c.principal.user_id,
              description="İki adımlı doğrulama kurulumu başlatıldı (sır gösterildi, henüz açık değil)")
    return data


def mfa_confirm(c):
    _local_session(c)
    _mfa_attempt(c)
    try:
        mfa.confirm(c.db, c.app.config, c.principal.user_id, _credentials(c).get("code"))
    except mfa.KeyMissing as exc:
        return 503, {"error": str(exc)}
    audit.log(c.db, c.principal, "MFA_ENABLE", "users", c.principal.user_id,
              description=f"İki adımlı doğrulama (TOTP) açıldı ({c.client})")
    c.app.mfa_limiter.clear(c.principal.user_id)
    return {"enabled": True}


def mfa_disable(c):
    """Kişi kendi TOTP'sini kapatır: politika `required` değilse, mevcut parola ve geçerli bir kodla."""
    _local_session(c)
    if mfa.mode(c.db) == "required":
        raise crud.Forbidden("Kurum politikası iki adımlı doğrulamayı zorunlu kılıyor; kapatılamaz. Telefonunuzu "
                             "değiştirdiyseniz Yöneticinizden sıfırlamasını isteyin")
    if not mfa.active(c.db, c.principal.user_id):
        raise crud.Conflict("İki adımlı doğrulama açık değil")
    body = _credentials(c)
    _mfa_attempt(c)
    _check_password(c, body.get("current_password"))
    try:
        result = mfa.verify(c.db, c.app.config, c.principal.user_id, body.get("code"))
    except mfa.KeyMissing as exc:
        return 503, {"error": str(exc)}
    if result != "ok":
        raise crud.Invalid("Doğrulama kodu yanlış veya daha önce kullanılmış")
    mfa.remove(c.db, c.principal.user_id)
    audit.log(c.db, c.principal, "MFA_DISABLE", "users", c.principal.user_id,
              description=f"İki adımlı doğrulama (TOTP) kullanıcı tarafından kapatıldı ({c.client})")
    c.app.mfa_limiter.clear(c.principal.user_id)
    return {"enabled": False}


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
    # iki adımlı doğrulama (K-073): yalnızca durum; sır Yöneticiye de dönmez
    totp = mfa.record(c.db, user_id) if user["kind"] == "local" else None
    user["totp_status"] = totp["status"] if totp else None
    user["totp_enabled_at"] = totp["enabled_at"] if totp and totp["status"] == "active" else None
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


def reset_mfa(c):
    """Yönetici yerel hesabın TOTP kaydını gerekçeyle siler (telefon kayboldu, değişti). Sırrı göremez. Hesabın açık
    oturumları kapanır; politika `required` ise kullanıcı sonraki girişte yeniden kurar (K-073)."""
    _admin(c)
    user_id = c.params["id"]
    current = _user(c, user_id)
    if c.app.config.auth_mode == "entra" or current["kind"] == "entra":
        raise crud.Forbidden("Kurumsal hesabın çok adımlı doğrulaması Entra ID'de yönetilir")
    if user_id == c.principal.user_id:
        raise crud.Invalid("Kendi iki adımlı doğrulamanızı sıfırlayamazsınız; başka bir Yönetici sıfırlar")
    reason = c.body.get("reason")
    if not isinstance(reason, str) or len(reason.strip()) < 10:
        raise crud.Invalid("Sıfırlama gerekçesi en az 10 karakter olmalı")
    if not mfa.remove(c.db, user_id):
        raise crud.Conflict("Bu hesapta iki adımlı doğrulama kaydı yok")
    c.db.execute("DELETE FROM tdr_login_challenges WHERE user_id=?", (user_id,))
    c.db.execute("DELETE FROM auth_sessions WHERE user_id=?", (user_id,))
    audit.log(c.db, c.principal, "MFA_RESET", "users", user_id,
              {"username": current["username"], "önceki_durum": current["totp_status"], "gerekçe": reason.strip()},
              description="İki adımlı doğrulama Yönetici tarafından sıfırlandı; açık oturumlar kapatıldı")
    return _user(c, user_id)


def directory(c):
    """Davet ve sahip seçimi için etkin kullanıcıların adı ve görünen adı (parola, rol bilgisi yok)."""
    authz.require_human(c.principal)
    authz.require(c.principal, "write")
    return rows(c.db, "SELECT username, display_name FROM users WHERE is_active=1 ORDER BY display_name, username")


def register(app):
    app.route("GET", API + "/directory", directory)
    app.login_limiter = session.LoginLimiter()
    app.user_login_limiter = session.LoginLimiter(attempts=30)    # kullanıcı başına, tüm adreslerden 5 dakikada 30
    app.mfa_limiter = session.LoginLimiter()                     # TOTP kurulum ve kapatma denemeleri (kişi başına)
    mfa.bind(app.config)                                         # `auth.local_mfa` doğrulayıcısı anahtarı denetler
    app.route("GET", "/login", login_page, public=True)
    app.route("POST", "/api/login", login, public=True)
    app.route("POST", "/api/login/verify", login_verify, public=True)
    if app.auth.entra:
        app.route("GET", "/auth/entra/start", entra_start, public=True)
        app.route("GET", session.CALLBACK, entra_callback, public=True)
    app.route("GET", "/", home)
    app.route("GET", "/index.html", home)
    app.route("GET", "/api/me", me)
    app.route("GET", "/change-password", change_page)
    app.route("POST", "/api/change-password", change_password)
    app.route("POST", "/api/logout", logout)
    app.route("GET", "/mfa", mfa_page)
    app.route("GET", "/api/mfa", mfa_status)
    app.route("POST", "/api/mfa/setup", mfa_setup)
    app.route("POST", "/api/mfa/confirm", mfa_confirm)
    app.route("POST", "/api/mfa/disable", mfa_disable)
    app.route("GET", API + "/users", list_users)
    app.route("POST", API + "/users", create_user)
    app.route("PATCH", API + "/users/{id}", update_user)
    app.route("POST", API + "/users/{id}/reset-password", reset_password)
    app.route("POST", API + "/users/{id}/reset-mfa", reset_mfa)
    assert accounts.USER_ROLES   # kaynak kaydı http içe aktarımında yapılır
