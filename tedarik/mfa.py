"""Yerel modda iki adımlı doğrulama: TOTP ikinci etkeni (K-073, analiz PLT-AN-06).

- RFC 6238 TOTP (HMAC-SHA1, 30 saniyelik adım, 6 hane); yalnızca standart kütüphane. Doğrulamada şimdiki adım ve iki
  yanındaki birer adım kabul edilir, karşılaştırma sabit zamanlıdır. Bir kullanıcı için kabul edilmiş adım ve ondan
  eskileri bir daha kabul edilmez (`last_step`, tekrar oynatma koruması).
- Sır `secretbox` ile şifreli saklanır (`TEDARIK_SECRET_KEY_FILE`). Yalnızca kurulum sırasında bir kez gösterilir; hiçbir
  uç noktadan dönmez ve denetim izine yazılmaz. Yönetici sırrı göremez, yalnızca sıfırlar.
- Politika `auth.local_mfa`: `off` (ikinci etken yok), `optional` (varsayılan: kullanıcı kendisi açar, açan kullanıcı
  girişte kod verir), `required` (TOTP'si olmayan yerel kullanıcı parola adımından sonra kurulum ekranına yönlenir,
  kurmadan başka işlem yapamaz). Entra, dev, MCP ve toplayıcı anahtarları hiçbir değerde etkilenmez.
- TOTP'li hesapta parola adımı oturum açmaz: 5 dakikalık, tek kullanımlık, kullanıcıya bağlı bekleyen giriş açılır
  (`tdr_login_challenges`, belirtecin yalnızca özeti); kod ikinci istekte verilir.

Tablolar kimlik tarafındadır (accounts.py gibi): API'leri yoktur, veri taşıma dökümüne girmez (dataio.EXCLUDE).
"""
import base64
import hashlib
import hmac
import re
import secrets
import struct
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

from . import crud, secretbox
from .schema import Resource

STEP, DIGITS, WINDOW = 30, 6, 1          # RFC 6238 varsayılanları; saat kayması için ±1 adım
SECRET_BYTES = 20                         # 160 bit (RFC 4226 önerisi) → 32 karakter Base32
MODES = ("off", "optional", "required")
DEFAULT_MODE = "optional"
CHALLENGE_SECONDS = 300                   # bekleyen girişin ömrü
CHALLENGE_ATTEMPTS = 5                    # bekleyen giriş başına yanlış kod hakkı; sonra parola adımı yeniden
CODE = re.compile(r"[0-9]{6}")                # yalnızca ASCII rakam (\d başka yazı sistemlerinin rakamlarını da alır)
clock = time.time                         # testler sabit zamanla değiştirir

KEY_MISSING = ("İki adımlı doğrulama kurulamıyor: sunucuda sır saklama anahtarı yapılandırılmamış. Yöneticiniz "
               "TEDARIK_SECRET_KEY_FILE ayarını yapmalı (docs/DAGITIM.md)")
KEY_BROKEN = ("Doğrulama kodu denetlenemiyor: kayıtlı sır çözülemedi (sır saklama anahtarı değişmiş olabilir). "
              "Yöneticinizden iki adımlı doğrulamanızı sıfırlamasını isteyin")

USER_TOTP = Resource("user_totp", "İki adımlı doğrulama (TOTP)", {
    "user_id": "INTEGER NOT NULL UNIQUE REFERENCES users(id)", "status": "TEXT NOT NULL DEFAULT 'pending'",
    "secret_sealed": "TEXT NOT NULL", "last_step": "INTEGER", "created_at": "TIMESTAMP NOT NULL",
    "enabled_at": "TIMESTAMP"},
    module="core", api=(), search=(), write="admin", private=("secret_sealed",),
    enums={"status": ("pending", "active")})

LOGIN_CHALLENGES = Resource("login_challenges", "Bekleyen girişler (ikinci adım)", {
    "token_hash": "TEXT NOT NULL UNIQUE", "user_id": "INTEGER NOT NULL REFERENCES users(id)",
    "attempts": "INTEGER NOT NULL DEFAULT 0", "created_at": "TIMESTAMP NOT NULL", "expires_at": "TIMESTAMP NOT NULL"},
    module="core", api=(), search=(), write="admin", private=("token_hash",), indexes=(("user_id",),))


class KeyMissing(Exception):
    """Sır saklama anahtarı yok veya kayıtlı sır çözülemiyor (yanıt 503)."""


# ------------------------------------------------------------------ RFC 4226 / 6238

def hotp(key, counter, digits=DIGITS, digest="sha1"):
    """RFC 4226 HOTP: HMAC, dinamik kırpma, 10^hane modu."""
    mac = hmac.new(key, struct.pack(">Q", counter), digest).digest()
    offset = mac[-1] & 0x0F
    value = struct.unpack(">I", mac[offset:offset + 4])[0] & 0x7FFFFFFF
    return str(value % 10 ** digits).zfill(digits)


def totp(key, at=None, digits=DIGITS, digest="sha1"):
    """RFC 6238 TOTP: T = (Unix zamanı - 0) / 30."""
    return hotp(key, int((clock() if at is None else at) // STEP), digits, digest)


def match(key, code, at=None, last_step=None):
    """Kodun eşleştiği adım. Dönüş (adım, tekrar): kod pencerede değilse (None, False); yalnızca kullanılmış bir adımla
    eşleşiyorsa (None, True). Her aday sabit zamanlı karşılaştırılır."""
    current = int((clock() if at is None else at) // STEP)
    matched = [step for step in range(current - WINDOW, current + WINDOW + 1)
               if hmac.compare_digest(hotp(key, step).encode("ascii"), code.encode("ascii"))]
    fresh = [step for step in matched if last_step is None or step > last_step]
    if fresh:
        return max(fresh), False
    return None, bool(matched)


def normalize(code):
    """Kullanıcının yazdığı kod: boşluklar atılır, 6 rakam olmalı. Geçersizse None."""
    if not isinstance(code, str) or len(code) > 20:
        return None
    code = re.sub(r"\s", "", code)
    return code if CODE.fullmatch(code) else None


def new_secret():
    return base64.b32encode(secrets.token_bytes(SECRET_BYTES)).decode("ascii")


def secret_bytes(secret):
    return base64.b32decode(secret + "=" * (-len(secret) % 8))


def grouped(secret):
    """Elle girişte okunaklı olsun diye dörtlü bloklar: ABCD EFGH ..."""
    return " ".join(secret[i:i + 4] for i in range(0, len(secret), 4))


def otpauth_uri(secret, account, issuer):
    """Google Authenticator anahtar URI biçimi: otpauth://totp/Yayıncı:hesap?secret=...&issuer=Yayıncı"""
    label = quote(issuer, safe="") + ":" + quote(account, safe="@._-")
    return (f"otpauth://totp/{label}?secret={secret}&issuer={quote(issuer, safe='')}"
            f"&algorithm=SHA1&digits={DIGITS}&period={STEP}")


# ------------------------------------------------------------------ politika

_STATE = {"config": None}       # açılışta login.register yazar: politika doğrulayıcısı anahtarın varlığına bakar


def bind(config):
    _STATE["config"] = config


def key_available(config=None):
    config = config or _STATE["config"]
    return bool(config) and secretbox.available(config)


def mode(db):
    from .modules.core import policy
    value = policy(db, "auth.local_mfa", DEFAULT_MODE)
    return value if value in MODES else DEFAULT_MODE


def policy_rule(value):
    if value not in MODES:
        raise crud.Invalid("Değer şunlardan biri olmalı: off (kapalı), optional (isteğe bağlı), required (zorunlu)")


def policy_db_rule(db, value):
    """`required` yalnızca sır saklama anahtarı varken kaydedilir; yoksa hiç kimse kurulum yapamaz ve TOTP'siz
    herkes kapıda kalırdı."""
    if value == "required" and not key_available():
        raise crud.Invalid("required seçilemez: sunucuda sır saklama anahtarı (TEDARIK_SECRET_KEY_FILE) "
                           "yapılandırılmamış, TOTP sırları şifrelenemez. Önce anahtarı yapılandırın (docs/DAGITIM.md)")


# ------------------------------------------------------------------ kayıt durumu

def _now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def _stamp(value):
    stamp = datetime.fromisoformat(str(value).replace(" ", "T").replace("Z", "+00:00"))
    return stamp if stamp.tzinfo else stamp.replace(tzinfo=timezone.utc)


def record(db, user_id):
    """Hesabın TOTP kaydı (sır hariç): None | {"status", "enabled_at", "created_at"}."""
    row = db.execute("SELECT status, enabled_at, created_at FROM tdr_user_totp WHERE user_id=?", (user_id,)).fetchone()
    return {"status": row["status"], "enabled_at": str(row["enabled_at"]) if row["enabled_at"] else None,
            "created_at": str(row["created_at"])} if row else None


def active(db, user_id):
    row = db.execute("SELECT status FROM tdr_user_totp WHERE user_id=?", (user_id,)).fetchone()
    return bool(row and row["status"] == "active")


def active_users(db):
    """TOTP'si açık hesapların kimlikleri (kullanıcı ve erişim listeleri için tek sorgu)."""
    return {r["user_id"]: str(r["enabled_at"]) if r["enabled_at"] else None
            for r in db.execute("SELECT user_id, enabled_at FROM tdr_user_totp WHERE status='active'").fetchall()}


def login_requires_code(db, user_id):
    return mode(db) != "off" and active(db, user_id)


def enrollment_required(db, user_id):
    """`required` politikasında TOTP'si açık olmayan yerel hesap: oturumu yalnızca kurulum yollarını kullanır."""
    return mode(db) == "required" and not active(db, user_id)


def _key(config, sealed):
    try:
        return secret_bytes(secretbox.unseal(config, sealed))
    except secretbox.SecretsUnavailable:
        raise KeyMissing(KEY_MISSING if not secretbox.available(config) else KEY_BROKEN) from None


def begin(db, config, user_id, username):
    """Yeni sır üretir, şifreli ve "bekliyor" durumunda saklar; sırrı ve URI'yi bir kez döndürür. Bekleyen eski
    kurulum varsa yerine geçer (eski sır bir daha gösterilmez)."""
    if mode(db) == "off":
        raise crud.Forbidden("İki adımlı doğrulama kurum politikasıyla kapalı")
    if active(db, user_id):
        raise crud.Conflict("İki adımlı doğrulama zaten açık")
    secret = new_secret()
    try:
        sealed = secretbox.seal(config, secret)
    except secretbox.SecretsUnavailable:
        raise KeyMissing(KEY_MISSING) from None
    now = _now().isoformat()
    db.execute("INSERT INTO tdr_user_totp (user_id, status, secret_sealed, last_step, created_at, enabled_at) "
               "VALUES (?,'pending',?,NULL,?,NULL) ON CONFLICT (user_id) DO UPDATE SET status='pending', "
               "secret_sealed=excluded.secret_sealed, last_step=NULL, created_at=excluded.created_at, enabled_at=NULL",
               (user_id, sealed, now))
    issuer = config.app_name or "GRC Platformu"
    return {"secret": secret, "secret_grouped": grouped(secret), "otpauth_uri": otpauth_uri(secret, username, issuer),
            "issuer": issuer, "account": username, "digits": DIGITS, "period": STEP}


def confirm(db, config, user_id, code):
    """Bekleyen kurulumu uygulamadaki ilk kodla doğrular ve açar."""
    row = db.execute("SELECT status, secret_sealed FROM tdr_user_totp WHERE user_id=?", (user_id,)).fetchone()
    if row and row["status"] == "active":
        raise crud.Conflict("İki adımlı doğrulama zaten açık")
    if not row:
        raise crud.Conflict("Önce kurulumu başlatın")
    code = normalize(code)
    if code is None:
        raise crud.Invalid("Doğrulama kodu 6 haneli sayı olmalı")
    step, _ = match(_key(config, row["secret_sealed"]), code)
    if step is None:
        raise crud.Invalid("Doğrulama kodu tutmadı. Uygulamadaki güncel kodu girin; telefonunuzun saati otomatik "
                           "ayarlı olmalı")
    db.execute("UPDATE tdr_user_totp SET status='active', last_step=?, enabled_at=? WHERE user_id=? AND status='pending'",
               (step, _now().isoformat(), user_id))


def verify(db, config, user_id, code):
    """Açık TOTP'ye karşı kod denetimi ve tekrar oynatma koruması. Dönüş: "ok" | "wrong" | "replay" | "missing".
    Kabul edilen adım koşullu güncellemeyle yazılır; aynı kodla eşzamanlı ikinci istek de reddedilir."""
    row = db.execute("SELECT secret_sealed, last_step FROM tdr_user_totp WHERE user_id=? AND status='active'",
                     (user_id,)).fetchone()
    if not row:
        return "missing"
    code = normalize(code)
    if code is None:
        return "wrong"
    step, replay = match(_key(config, row["secret_sealed"]), code, last_step=row["last_step"])
    if step is None:
        return "replay" if replay else "wrong"
    used = db.execute("UPDATE tdr_user_totp SET last_step=? WHERE user_id=? AND status='active' "
                      "AND (last_step IS NULL OR last_step < ?)", (step, user_id, step))
    return "ok" if used.rowcount == 1 else "replay"


def remove(db, user_id):
    """Kapatma ve Yönetici sıfırlaması: kayıt silinir (sır dahil); geçmiş denetim izindedir."""
    return db.execute("DELETE FROM tdr_user_totp WHERE user_id=?", (user_id,)).rowcount


# ------------------------------------------------------------------ bekleyen giriş

def _digest(token):
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def open_challenge(db, user_id):
    """Parola adımı geçti, kod bekleniyor: tek kullanımlık belirteç (yanıtta bir kez; tabloda yalnızca özeti).
    Kullanıcının önceki bekleyen girişleri ve süresi geçmiş bütün kayıtlar silinir."""
    now = _now()
    db.execute("DELETE FROM tdr_login_challenges WHERE user_id=? OR expires_at < ?", (user_id, now.isoformat()))
    token = secrets.token_urlsafe(32)
    db.execute("INSERT INTO tdr_login_challenges (token_hash, user_id, attempts, created_at, expires_at) "
               "VALUES (?,?,0,?,?)", (_digest(token), user_id, now.isoformat(),
                                      (now + timedelta(seconds=CHALLENGE_SECONDS)).isoformat()))
    return token


def find_challenge(db, token):
    """Geçerli bekleyen giriş: {"id", "user_id", "username", "attempts"} veya None (yok, kullanılmış, süresi dolmuş).
    Aynı belirteçle eşzamanlı istekler sıraya girer (kilit), ilki kaydı tükettiğinde ikincisi bulamaz."""
    if not isinstance(token, str) or not 20 <= len(token) <= 100 or not token.isascii():
        return None
    digest = _digest(token)
    db.lock("login-challenge:" + digest)
    row = db.execute("SELECT c.id, c.user_id, c.attempts, c.expires_at, u.username FROM tdr_login_challenges c "
                     "JOIN users u ON u.id=c.user_id WHERE c.token_hash=?", (digest,)).fetchone()
    if not row:
        return None
    if _stamp(row["expires_at"]) <= datetime.now(timezone.utc):
        db.execute("DELETE FROM tdr_login_challenges WHERE id=?", (row["id"],))
        return None
    return {"id": row["id"], "user_id": row["user_id"], "username": row["username"], "attempts": row["attempts"]}


def challenge_failed(db, challenge):
    """Yanlış kod: deneme sayısı artar; hak biterse bekleyen giriş silinir (True döner, parola adımı yeniden)."""
    if challenge["attempts"] + 1 >= CHALLENGE_ATTEMPTS:
        db.execute("DELETE FROM tdr_login_challenges WHERE id=?", (challenge["id"],))
        return True
    db.execute("UPDATE tdr_login_challenges SET attempts=attempts+1 WHERE id=?", (challenge["id"],))
    return False


def close_challenge(db, challenge):
    db.execute("DELETE FROM tdr_login_challenges WHERE id=?", (challenge["id"],))
