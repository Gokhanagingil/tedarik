"""Tedarik rolleri ve birim kapsamı (K-013). Kullanıcı tablosu KS GRC ile ortaktır (`users`); tedarike özgü
yetki bilgisi `tdr_` önekli tablolardadır ve KS GRC'nin `roles`/`user_roles` tablolarına yazılmaz.

- `tdr_user_roles`: yalnızca `local` modunda rolü belirler (kullanıcı başına bir rol). `entra` modunda rol
  Entra uygulama rolünden gelir ve bu tablo kullanılmaz.
- `tdr_user_units`: Birim Kullanıcısının yazabildiği birimler; iki modda da geçerlidir.
"""
from datetime import datetime, timedelta, timezone

from .schema import Resource, fk

USER_ROLES = Resource("user_roles", "Kullanıcı Rolleri", {
    "user_id": "INTEGER NOT NULL UNIQUE REFERENCES users(id)", "role": "TEXT NOT NULL",
    "assigned_by": "TEXT NOT NULL", "assigned_at": "TIMESTAMP NOT NULL"},
    module="core", api=(), search=(), write="admin",
    enums={"role": ("ADMIN", "SUPPLIER_MANAGER", "UNIT_USER", "AUDITOR", "COMPLIANCE", "VIEWER")})

USER_UNITS = Resource("user_units", "Kullanıcı Birimleri", {
    "user_id": "INTEGER NOT NULL REFERENCES users(id)", "org_unit_id": fk("org_units"),
    "assigned_by": "TEXT NOT NULL", "assigned_at": "TIMESTAMP NOT NULL"},
    module="core", api=(), search=(), write="admin", unique=(("user_id", "org_unit_id"),))

# Süreli ve kapsamlı erişim (K-026): dış denetçi (salt okunur, yalnızca atanmış denetimler) ve süreli hesaplar.
USER_ACCESS = Resource("user_access", "Kullanıcı erişim süresi", {
    "user_id": "INTEGER NOT NULL UNIQUE REFERENCES users(id)", "expires_on": "DATE", "external": "INTEGER NOT NULL DEFAULT 0",
    "note": "TEXT", "updated_by": "TEXT NOT NULL", "updated_at": "TIMESTAMP"},
    module="core", api=(), search=(), write="admin")

USER_AUDITS = Resource("user_audits", "Dış denetçinin denetimleri", {
    "user_id": "INTEGER NOT NULL REFERENCES users(id)", "audit_id": "INTEGER NOT NULL",
    "assigned_by": "TEXT NOT NULL", "assigned_at": "TIMESTAMP NOT NULL"},
    module="core", api=(), search=(), write="admin", unique=(("user_id", "audit_id"),))

# Geçici parolanın süresi (analiz PLT-AN-04, K-049): Yöneticinin verdiği veya kurulum komutunun ürettiği geçici parola
# `auth.temp_password_hours` politikası kadar geçerlidir. Kullanıcı kendi parolasını belirleyince `changed_at` yazılır.
# Kaydı olmayan eski geçici parolalar (bu karardan önce verilmiş) süresizdir; kullanıcı listesinde işaretlenir.
TEMP_PASSWORDS = Resource("temp_passwords", "Geçici parolalar", {
    "user_id": "INTEGER NOT NULL UNIQUE REFERENCES users(id)", "issued_at": "TIMESTAMP NOT NULL",
    "expires_at": "TIMESTAMP NOT NULL", "issued_by": "TEXT NOT NULL", "changed_at": "TIMESTAMP"},
    module="core", api=(), search=(), write="admin")

# Parola geçmişi (analiz PLT-AN-04, K-049): kullanıcının kendi belirlediği önceki parolaların özetleri. Yeni parola son
# `auth.password_history` parolanın (şimdiki dahil) hiçbiri olamaz. Geçici parolalar geçmişe girmez; fazlası silinir.
PASSWORD_HISTORY = Resource("password_history", "Parola geçmişi", {
    "user_id": "INTEGER NOT NULL REFERENCES users(id)", "hash": "TEXT NOT NULL", "changed_at": "TIMESTAMP NOT NULL"},
    module="core", api=(), search=(), write="admin", indexes=(("user_id",),))


def password_history_size(db):
    from .modules.core import policy
    size = policy(db, "auth.password_history", 5)
    return size if type(size) is int and size > 0 else 5


def remember_password(db, user_id, password_hash):
    """Kullanıcının bıraktığı (geçici olmayan) parolanın özetini geçmişe yazar; politika sayısından eskisini siler."""
    keep = password_history_size(db) - 1                 # şimdiki parola users tablosunda; geçmişte bir eksiği tutulur
    if keep < 1 or not password_hash:
        db.execute("DELETE FROM tdr_password_history WHERE user_id=?", (user_id,))
        return
    db.execute("INSERT INTO tdr_password_history (user_id, hash, changed_at) VALUES (?,?,?)",
               (user_id, password_hash, datetime.now(timezone.utc).isoformat(timespec="seconds")))
    db.execute("DELETE FROM tdr_password_history WHERE user_id=? AND id NOT IN (SELECT id FROM tdr_password_history "
               "WHERE user_id=? ORDER BY id DESC LIMIT ?)", (user_id, user_id, keep))


def reused_password(db, user_id, password, verify):
    """Yeni parola geçmişteki parolalardan biri mi? (şimdiki parolayla eşitlik ayrıca denetlenir)"""
    keep = password_history_size(db) - 1
    if keep < 1:
        return False
    hashes = db.execute("SELECT hash FROM tdr_password_history WHERE user_id=? ORDER BY id DESC LIMIT ?",
                        (user_id, keep)).fetchall()
    return any(verify(password, row["hash"]) for row in hashes)


def _stamp(value):
    stamp = datetime.fromisoformat(str(value).replace(" ", "T").replace("Z", "+00:00"))
    return stamp if stamp.tzinfo else stamp.replace(tzinfo=timezone.utc)


def issue_temp_password(db, user_id, issued_by):
    """Geçici parola verildiğinde süresini başlatır (yeniden verilirse süre yeniden başlar). Dönüş: bitiş zamanı."""
    from .modules.core import policy
    hours = policy(db, "auth.temp_password_hours", 72)
    hours = hours if type(hours) is int and hours > 0 else 72
    now = datetime.now(timezone.utc).replace(microsecond=0)
    expires = (now + timedelta(hours=hours)).isoformat()
    db.execute("INSERT INTO tdr_temp_passwords (user_id, issued_at, expires_at, issued_by, changed_at) VALUES (?,?,?,?,NULL) "
               "ON CONFLICT (user_id) DO UPDATE SET issued_at=excluded.issued_at, expires_at=excluded.expires_at, "
               "issued_by=excluded.issued_by, changed_at=NULL", (user_id, now.isoformat(), expires, issued_by))
    return expires


def temp_password_changed(db, user_id):
    db.execute("UPDATE tdr_temp_passwords SET changed_at=? WHERE user_id=? AND changed_at IS NULL",
               (datetime.now(timezone.utc).isoformat(timespec="seconds"), user_id))


def temp_password_expired(db, user_id):
    """Hesap geçici parolayla mı ve süresi doldu mu? Kayıt yoksa (eski geçici parola) süre uygulanmaz."""
    row = db.execute("SELECT expires_at, changed_at FROM tdr_temp_passwords WHERE user_id=?", (user_id,)).fetchone()
    return bool(row and not row["changed_at"] and _stamp(row["expires_at"]) < datetime.now(timezone.utc))
