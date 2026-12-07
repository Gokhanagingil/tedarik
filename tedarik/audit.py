"""Denetim izi: her yazma işlemi kim, ne zaman, neyi değiştirdi bilgisiyle saklanır.

Sütun adları KS GRC'nin `activity_log` tablosuyla aynıdır (actor, method, object_type, object_id,
description, occurred_at); birleşmede iki tablo tek görünümde birleşir. Tedarik ayrıca kimlik türünü
(`auth_type`) ve yapılandırılmış değişikliği (`changes_json`) saklar.
Karşılık: control@7720f4b, grc_plus.py `log()` ve `activity_log` tablosu.
"""
import json
from datetime import date, datetime
from decimal import Decimal
from types import SimpleNamespace

from .db import utcnow
from .schema import Resource

DESCRIPTION_LIMIT = 600          # KS GRC ile aynı
CHANGES_LIMIT = 20000
SECRET_FIELDS = {"content_base64", "password", "current_password", "new_password", "api_key"}

Resource("audit_log", "Denetim İzi", {
    "occurred_at": "TIMESTAMP NOT NULL", "actor": "TEXT NOT NULL", "auth_type": "TEXT NOT NULL",
    "method": "TEXT NOT NULL", "object_type": "TEXT NOT NULL", "object_id": "TEXT",
    "description": "TEXT", "changes_json": "TEXT",
}, module="core", api=("list",), search=("object_type", "actor"),
    read_roles={"ADMIN", "SUPPLIER_MANAGER", "AUDITOR"}, immutable=True,
    indexes=(("occurred_at",), ("object_type", "object_id")))


def _redact(changes):
    if isinstance(changes, dict):
        return {k: ("<gizlendi>" if k in SECRET_FIELDS else _redact(v)) for k, v in changes.items()}
    if isinstance(changes, list):
        return [_redact(v) for v in changes]
    return changes


def actor(username, auth_type):
    """Oturumu olmayan olaylar (giriş denemesi) için iz sahibi."""
    return SimpleNamespace(username=str(username)[:80], auth_type=auth_type)


def _same(old, new):
    """Veritabanı değeri ile gönderilen değer aynı mı (0/1 ile True/False, 5 ile 5.0, tarih ile metin)."""
    if old is None or new is None:
        return old is None and new is None
    numeric = (bool, int, float, Decimal)
    if isinstance(old, numeric) and isinstance(new, numeric):
        return Decimal(str(int(old) if isinstance(old, bool) else old)) == \
            Decimal(str(int(new) if isinstance(new, bool) else new))
    if isinstance(old, (dict, list)) or isinstance(new, (dict, list)):
        return json.dumps(old, sort_keys=True, default=str) == json.dumps(new, sort_keys=True, default=str)
    if isinstance(old, (date, datetime)):
        old = old.isoformat()
    return str(old) == str(new)


def update_changes(current, body, hidden=()):
    """Güncelleme izi (PLT-AN-17): gönderilen yeni değerler ve değişen alanların önceki değerleri.

    `{"önceki": {...}, "yeni": {...}}` biçimindedir; değeri değişmeyen alan "önceki"ye yazılmaz.
    `hidden` (ör. `Resource.private`) alanlarının değeri ize hiç girmez."""
    hidden = set(hidden or ())
    new = {k: ("<gizlendi>" if k in hidden else v) for k, v in (body or {}).items()}
    previous = {}
    for key, value in (body or {}).items():
        if key in (current or {}) and not _same(current[key], value):
            previous[key] = "<gizlendi>" if key in hidden else current[key]
    return {"önceki": previous, "yeni": new}


def log(db, principal, method, object_type, object_id=None, changes=None, description=""):
    encoded = None
    if changes is not None:
        encoded = json.dumps(_redact(changes), ensure_ascii=False, default=str)
        if len(encoded) > CHANGES_LIMIT:
            fields = changes.get("yeni", changes) if isinstance(changes, dict) else []
            keys = sorted(fields)[:200] if isinstance(fields, dict) else []
            encoded = json.dumps({"kesildi": True, "alanlar": keys}, ensure_ascii=False)
    db.execute(
        "INSERT INTO tdr_audit_log (occurred_at, actor, auth_type, method, object_type, object_id, description, "
        "changes_json) VALUES (?,?,?,?,?,?,?,?)",
        (utcnow(), principal.username, principal.auth_type, method, object_type,
         str(object_id) if object_id is not None else None,
         str(description or "")[:DESCRIPTION_LIMIT] or None, encoded))
