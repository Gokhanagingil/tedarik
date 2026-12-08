"""KS GRC kimlik modülleri için ince sarmalayıcı (aktarım kuralı: kopya dosyalar değiştirilmez).

- `vendor/identity.py`: parola özeti (PBKDF2-SHA256, 600.000 tur), oturum, Entra hesabı eşleme.
- `vendor/entra_auth.py`: tek kiracılı Entra, PKCE, kimlik doğrulama bağlamı, uygulama rolleri (K-012 yaması).
Burada yalnızca adlar çevrilir: çerez adları, ortam değişkenleri, rol listesi, sayfalar.
"""
import hashlib
import re
import secrets
import threading
import time
from datetime import datetime, timedelta, timezone

from .auth import ENTRA_ROLES
from .db import utcnow
from .vendor import identity

# Aynı alan adında KS GRC oturumunu ezmemek için tedarik kendi çerez adlarını kullanır.
identity.COOKIE_NAME = "tedarik_session"
identity.ENTERPRISE_COOKIE = "__Host-tdr_session"
FLOW_COOKIE = "__Host-tdr_flow"
CALLBACK = "/auth/entra/callback"

ENV_MAP = {   # TEDARIK_* -> KS GRC entra_auth.configure() adları
    "TEDARIK_ENTRA_TENANT_ID": "CONTROL_ENTRA_TENANT_ID",
    "TEDARIK_ENTRA_CLIENT_ID": "CONTROL_ENTRA_CLIENT_ID",
    "TEDARIK_ENTRA_CLIENT_SECRET": "CONTROL_ENTRA_CLIENT_SECRET",
    "TEDARIK_ENTRA_CLIENT_SECRET_FILE": "CONTROL_ENTRA_CLIENT_SECRET_FILE",
    "TEDARIK_ENTRA_REDIRECT_URI": "CONTROL_ENTRA_REDIRECT_URI",
    "TEDARIK_ENTRA_AUTH_CONTEXT": "CONTROL_ENTRA_AUTH_CONTEXT",
}


def entra_provider(config, overrides=None):
    """overrides: arayüzde tanımlı ayarlar (TEDARIK_ENTRA_* adlarıyla); ortam değişkeni yoksa kullanılır (K-024)."""
    try:
        from .vendor import entra_auth
    except ImportError:
        raise RuntimeError("Entra modu için PyJWT ve cryptography kurulmalı: "
                           "python -m pip install --require-hashes --only-binary=:all: -r requirements.txt") from None
    entra_auth.ROLES = tuple(ENTRA_ROLES)          # K-012: tedarik rolleri, öncelik sırasıyla
    entra_auth.FLOW_COOKIE = FLOW_COOKIE
    env = {"CONTROL_AUTH_MODE": "entra", "CONTROL_COOKIE_SECURE": "1" if config.cookie_secure else "0"}
    values = {**(overrides or {}), **{k: v for k, v in config.env.items() if k.startswith("TEDARIK_ENTRA_") and v}}
    env.update({target: values[source] for source, target in ENV_MAP.items() if values.get(source)})
    provider = entra_auth.configure(env)
    if provider is not None:
        original = provider.verify

        def verify(token, nonce):        # K-062 (PLT-AN-27): doğrulanan belirteçten e-posta da okunur
            return VerifiedIdentity(original(token, nonce), email=token_email(token))
        provider.verify = verify
    return provider


EMAIL = re.compile(r"[^@\s]{1,64}@[^@\s]{1,189}\.[A-Za-z]{2,24}")


class VerifiedIdentity(tuple):
    """Kopya modülün döndürdüğü (oid, rol, bitiş, ad) dörtlüsü; ayrıca `email` taşır."""
    def __new__(cls, values, email=None):
        obj = super().__new__(cls, values)
        obj.email = email
        return obj


def token_email(token):
    """İmzası, kiracısı, hedef kitlesi ve süresi kopya modülde doğrulanmış kimlik belirtecinden e-posta: `email`
    talebi, yoksa e-posta biçimindeki `preferred_username`. Biçim tutmuyorsa None (alan boş kalır)."""
    import jwt
    try:
        claims = jwt.decode(token, options={"verify_signature": False})   # nosec: imza bir önceki adımda doğrulandı
    except jwt.PyJWTError:
        return None
    for name in ("email", "preferred_username"):
        value = claims.get(name)
        if isinstance(value, str) and len(value) <= 254 and EMAIL.fullmatch(value.strip()):
            return value.strip().lower()
    return None


def _token_hash(cookie_header, scope):
    from http.cookies import CookieError, SimpleCookie
    try:
        cookies = SimpleCookie()
        cookies.load(cookie_header or "")
        cookie = cookies.get(identity.COOKIE_NAME if scope == "local" else identity.ENTERPRISE_COOKIE)
        return hashlib.sha256(cookie.value.encode("ascii")).hexdigest() if cookie else None
    except (ValueError, UnicodeError, CookieError):
        return None


def _stamp(value):
    stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return stamp if stamp.tzinfo else stamp.replace(tzinfo=timezone.utc)


def read(db, cookie_header, scope):
    """Kopya modülün oturum okuması + K-062 süreleri: hareketsizlik (`session.idle_minutes`) ve oturumun en uzun
    süresi (`session.max_hours`). Süresi dolan oturum silinir ve denetim izine yazılır. Son etkinlik zamanı en çok
    dakikada bir yazılır (her istekte yazma yükü olmasın)."""
    user = identity.read_session(db, cookie_header, scope=scope)
    if not user:
        return None
    token = _token_hash(cookie_header, scope)
    row = db.execute("SELECT created_at, last_seen_at FROM auth_sessions WHERE token_hash=?", (token,)).fetchone()
    if not row:
        return None
    from .modules.core import policy
    now = datetime.now(timezone.utc)
    idle = policy(db, "session.idle_minutes", 30)
    longest = policy(db, "session.max_hours", 12)
    last = _stamp(row["last_seen_at"] or row["created_at"])
    reason = None
    if type(idle) is int and idle > 0 and now - last > timedelta(minutes=idle):
        reason = f"{idle} dakika hareketsizlik"
    elif type(longest) is int and longest > 0 and now - _stamp(row["created_at"]) > timedelta(hours=longest):
        reason = f"en uzun oturum süresi ({longest} saat)"
    if reason:
        from . import audit
        db.execute("DELETE FROM auth_sessions WHERE token_hash=?", (token,))
        audit.log(db, audit.actor(user["username"], "session"), "LOGOUT", "users", user["id"],
                  description=f"Oturum süresi doldu: {reason}")
        return None
    if now - last >= timedelta(seconds=60):
        db.execute("UPDATE auth_sessions SET last_seen_at=? WHERE token_hash=?",
                   (now.isoformat(timespec="seconds"), token))
    return user


def cookie(value, config, clear=False):
    return identity.session_cookie(value, secure=config.cookie_secure or config.auth_mode == "entra",
                                   clear=clear, enterprise=config.auth_mode == "entra")


def provision(db, username, display_name=None, reset=False, issued_by=None):
    """Geçici parolalı yerel hesap; ilk girişte parola değişimi zorunlu. Parola yalnızca bir kez döner.
    issued_by verilirse geçici parolanın süresi başlar (`auth.temp_password_hours`, analiz PLT-AN-04)."""
    password = secrets.token_urlsafe(18)
    before = db.execute("SELECT id, password_hash, must_change_password FROM users WHERE username=?",
                        (username,)).fetchone() if reset else None
    if not identity.provision(db, username, password, reset=reset):
        return None
    db.execute("UPDATE users SET display_name=?, updated_at=? WHERE username=?",
               (display_name or username, utcnow(), username))
    if before and not before["must_change_password"]:      # sıfırlanan kendi parolası geçmişe girer (PLT-AN-04)
        from .accounts import remember_password
        remember_password(db, before["id"], before["password_hash"])
    if issued_by:
        from .accounts import issue_temp_password
        user_id = db.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()["id"]
        issue_temp_password(db, user_id, issued_by)
    return password


class LoginLimiter:
    """KS GRC `handle_login` sınırı: anahtar başına 5 dakikada 8 deneme, en çok 512 anahtar (bellekte).

    Tablo dolunca önce süresi geçen anahtarlar, sonra en eski denemesi olan anahtar düşürülür; yeni anahtar hiçbir
    zaman reddedilmez (tablo dolduğunda kimsenin giriş yapamaması önlenir, PLT-AN-02, K-060)."""

    def __init__(self, attempts=8, window=300, keys=512):
        self.attempts, self.window, self.keys = attempts, window, keys
        self.failures, self.lock = {}, threading.Lock()

    def hit(self, key):
        with self.lock:
            now = time.monotonic()
            if key not in self.failures and len(self.failures) >= self.keys:
                for stale in [k for k, hits in self.failures.items() if not hits or hits[-1] <= now - self.window]:
                    del self.failures[stale]
                while len(self.failures) >= self.keys:
                    del self.failures[min(self.failures, key=lambda k: self.failures[k][-1] if self.failures[k] else 0)]
            recent = [t for t in self.failures.get(key, []) if t > now - self.window]
            if len(recent) >= self.attempts:
                return False
            self.failures[key] = recent + [now]
            return True

    def clear(self, key):
        with self.lock:
            self.failures.pop(key, None)
