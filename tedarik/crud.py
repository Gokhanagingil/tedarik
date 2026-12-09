"""Tüm kaynaklar için ortak doğrulama ve kayıt işlemleri. Silme yoktur; kayıtlar durum alanıyla kapatılır."""
import json
import re
from datetime import date, datetime, timezone

from . import people
from .db import fold, one, rows, utcnow

TEXT_LIMIT = 20000


class Invalid(ValueError):
    pass


class NotFound(LookupError):
    pass


class Forbidden(PermissionError):
    pass


class Conflict(RuntimeError):
    pass


RESERVED = {"q", "limit", "offset", "order"}


class _IdColumn:
    name, kind = "id", "INTEGER"


_ID = _IdColumn()
OPERATORS = {"gte": ">=", "lte": "<=", "ne": "<>"}


def clean(payload):
    """Metinleri kırpar, boş metni NULL sayar."""
    out = {}
    for field, value in payload.items():
        if isinstance(value, str):
            value = value.strip() or None
        out[field] = value
    return out


def _date(field, value):
    try:
        if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
            raise ValueError
    except ValueError:
        raise Invalid(f"{field}: tarih YYYY-AA-GG biçiminde olmalı") from None
    return value


def _timestamp(field, value):
    """Saat dilimli ISO 8601 (KS GRC kuralı) veya yalnızca tarih; UTC'ye çevrilip saniyeye yuvarlanır."""
    if isinstance(value, str) and len(value) == 10:
        return _date(field, value) + "T00:00:00+00:00"
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00")) if isinstance(value, str) else None
    except ValueError:
        stamp = None
    if stamp is None or stamp.tzinfo is None:
        raise Invalid(f"{field}: zaman saat dilimli ISO 8601 olmalı (ör. 2026-11-13T09:00:00+03:00)")
    return stamp.astimezone(timezone.utc).isoformat(timespec="seconds")


def normalize(field, column, value):
    """Değeri alan tipine göre denetler ve iki motorda aynı biçime getirir."""
    kind = column.kind
    if kind == "TEXT":
        if not isinstance(value, str):
            raise Invalid(f"{field} metin olmalı")
        if len(value) > TEXT_LIMIT:
            raise Invalid(f"Alan çok uzun: {field}")
        return value
    if kind == "INTEGER":
        if isinstance(value, bool):
            return int(value)
        if type(value) is not int or abs(value) > 2 ** 62:
            raise Invalid(f"{field} tamsayı olmalı")
        return value
    if kind in ("REAL", "DECIMAL"):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value or abs(value) > 1e15:
            raise Invalid(f"{field} sayı olmalı")
        return round(float(value), 2) if kind == "DECIMAL" else value
    if kind == "DATE":
        return _date(field, value)
    return _timestamp(field, value)


def options(db, res, name):
    """Alanın seçenekleri [{"value", "label", "active"}]: kurumun düzenlediği liste (`Resource.choices`, K-075) veya
    sabit `enums` ve Türkçe etiketleri. Sıra seçim listesindeki sıradır."""
    if name in res.choices and db is not None:
        return res.choices[name](db)
    from .labels import choice
    return [{"value": v, "label": choice(res.name, name, v), "active": True} for v in res.enums.get(name, ())]


def option_label(db, res, name, value, cache=None):
    """Seçim değerinin ekrandaki adı (kurumun listesinden; listede yoksa değerin kendisi). `cache`: aynı istekte
    tekrarlanan okumayı önleyen sözlük."""
    if value is None:
        return None
    key = ("options", res.name, name)
    found = cache.get(key) if cache is not None else None
    if found is None:
        found = {o["value"]: o["label"] for o in options(db, res, name)}
        if cache is not None:
            cache[key] = found
    return found.get(value, value)


def _check_choice(db, res, field, value, data, current):
    """K-075: değer kurumun listesinde olmalı; pasif değer yalnızca kayıtta zaten varsa (değişmeden) veya kaynak izin
    veriyorsa (modülün kendiliğinden açtığı kayıt, `Resource.inactive_ok`) kabul edilir."""
    found = {o["value"]: o for o in options(db, res, field)}
    item = found.get(value)
    active = [o["label"] for o in found.values() if o["active"]]
    if item is None:
        raise Invalid(f"{field} şunlardan biri olmalı: {', '.join(active)}")
    if not item["active"] and not (current is not None and current.get(field) == value) \
            and not (res.inactive_ok and res.inactive_ok(data, current)):
        raise Invalid(f"{field}: «{item['label']}» pasif; yeni kayıtta veya değişiklikte seçilemez. Etkin değerler: "
                      + ", ".join(active))


def validate(res, data, partial=False, db=None, current=None):
    """Bilinmeyen alanı, tipi, seçim listesini ve zorunlu alanları denetler; `data` yerinde normalleşir. Kurumun
    düzenlediği seçim listesi (`Resource.choices`) yalnızca `db` verilince denetlenir; kayıt yazan her yol
    (insert, update) `db` ile çağırır."""
    unknown = set(data) - set(res.fields)
    if unknown:
        raise Invalid("Bilinmeyen alan: " + ", ".join(sorted(unknown)))
    for field, value in list(data.items()):
        if value is None:
            continue
        data[field] = value = normalize(field, res.columns[field], value)
        if field in res.choices:
            if db is not None:
                _check_choice(db, res, field, value, data, current)
            continue
        allowed = res.enums.get(field)
        if allowed and value not in allowed:
            raise Invalid(f"{field} şunlardan biri olmalı: {', '.join(allowed)}")
    missing = [f for f in res.required if (f in data or not partial) and data.get(f) is None]
    if missing:
        raise Invalid("Zorunlu alan eksik: " + ", ".join(missing))
    return data


def row_filter(db, res, principal):
    """Kaynağın satır görünürlüğü (Resource.row_filter): (SQL koşulu, parametreler) veya None. Politikaya bakan süzgeç
    (`needs_db`, ör. gizli müşteri riskleri, K-075) bağlantıyı da alır."""
    fn = res.row_filter
    if fn is None:
        return None
    return fn(principal, db) if getattr(fn, "needs_db", False) else fn(principal)


UNIT_SCOPE_POLICY = "unit_scope.descendants"


def hierarchical_scope(db):
    """PLT-AN-10 (K-075): Birim Kullanıcısı kendi birimlerinin alt birimlerinin kayıtlarını da yazabilir mi
    (`unit_scope.descendants`, varsayılan kapalı)."""
    row = one(db, "SELECT value_json FROM tdr_policies WHERE code=?", (UNIT_SCOPE_POLICY,))
    try:
        return bool(row) and json.loads(row["value_json"]) is True
    except ValueError:
        return False


def unit_reach(db, principal):
    """Kişinin kapsamındaki birimler: atanmış birimleri; `unit_scope.descendants` açıksa bunların bütün alt birimleri
    (`tdr_org_units.parent_id`). Hiyerarşide döngü olsa da (eski veri) her birim bir kez ziyaret edilir."""
    units = set(principal.units or ()) if principal is not None else set()
    if not units or not hierarchical_scope(db):
        return units
    children = {}
    for r in rows(db, "SELECT id, parent_id FROM tdr_org_units WHERE parent_id IS NOT NULL"):
        children.setdefault(r["parent_id"], []).append(r["id"])
    reach, stack = set(units), list(units)
    while stack:
        for child in children.get(stack.pop(), ()):
            if child not in reach:
                reach.add(child)
                stack.append(child)
    return reach


def check_scope(db, res, principal, record):
    """Birim Kullanıcısı yalnızca kendi biriminin kaydını yazar (kaynakta `scope` tanımlıysa); `unit_scope.descendants`
    açıksa alt birimlerinin kaydını da (PLT-AN-10, K-075)."""
    if principal is None or principal.role != "UNIT_USER" or res.scope is None:
        return
    owners = {u for u in res.scope(db, record) if u is not None}
    if not owners & principal.units:
        if owners & unit_reach(db, principal):
            return
        raise Forbidden("Yalnızca kendi biriminizin" + (" ve alt birimlerinin" if hierarchical_scope(db) else "")
                        + " kayıtlarını değiştirebilirsiniz")


def get(db, res, record_id):
    record = one(db, f"SELECT * FROM {res.table} WHERE id=?", (record_id,))
    if not record:
        raise NotFound(f"{res.label}: kayıt bulunamadı")
    return record


def next_code(db, res):
    """K-017: kaynağın bir sonraki kodu (ÖNEK-0001 veya ÖNEK-YIL-0001). Sayaç geri dönmez; ilk kullanımda var olan
    en büyük numaradan devam eder. Çağıran işlem içinde kilit altında çalışır."""
    prefix = res.code_prefix + (f"-{date.today().year}" if res.code_yearly else "")
    return next_number(db, res.table, prefix + "-", 4, name=prefix)


def next_number(db, table, prefix, digits, name=None):
    """`prefix` ile başlayan kodların bir sonraki numarası (ör. PR-OLY- → PR-OLY-004). Sayaç geri dönmez; ilk
    kullanımda tablodaki en büyük numaradan devam eder. Çağıran işlem içinde kilit altında çalışır."""
    name = name or prefix
    db.lock("seq:" + name)
    row = one(db, "SELECT value FROM tdr_sequences WHERE name=?", (name,))
    if row is None:
        start = 0
        for r in rows(db, f"SELECT code FROM {table} WHERE code LIKE ?", (prefix + "%",)):
            tail = str(r["code"])[len(prefix):]
            if tail.isdigit():
                start = max(start, int(tail))
        value = start + 1
        db.execute("INSERT INTO tdr_sequences (name, value) VALUES (?,?)", (name, value))
    else:
        value = row["value"] + 1
        db.execute("UPDATE tdr_sequences SET value=? WHERE name=?", (value, name))
    return f"{prefix}{value:0{digits}d}"


def insert(db, res, payload, principal=None):
    data = clean(payload)
    if res.code_prefix and not data.get("code") and not res.custom_code:
        data["code"] = next_code(db, res)
    validate(res, data, db=db)
    if res.people:
        people.normalize(db, res, data, None, principal)
    if res.before_save:
        res.before_save(db, data, None, principal)
    check_scope(db, res, principal, data)
    now = utcnow()
    for field in ("created_at", "updated_at"):
        if field in res.fields:
            data[field] = now
    cols, marks = ", ".join(data), ", ".join("?" for _ in data)
    record_id = db.execute(f"INSERT INTO {res.table} ({cols}) VALUES ({marks})", tuple(data.values())).lastrowid
    if res.after_insert:                # API, içe aktarım, demo ve göç aynı yoldan geçer (ör. firmanın ilişkileri, K-044)
        res.after_insert(db, record_id, data, principal)
    return record_id


def update(db, res, record_id, payload, principal=None):
    current = get(db, res, record_id)
    data = clean(payload)
    if not data:
        raise Invalid("Güncellenecek alan yok")
    validate(res, data, partial=True, db=db, current=current)
    if res.people:
        people.normalize(db, res, data, current, principal)
    if res.before_save:
        res.before_save(db, data, current, principal)
    check_scope(db, res, principal, current)
    check_scope(db, res, principal, {**current, **data})
    if "updated_at" in res.fields:
        data["updated_at"] = utcnow()
    sets = ", ".join(f"{field}=?" for field in data)
    db.execute(f"UPDATE {res.table} SET {sets} WHERE id=?", (*data.values(), record_id))
    if res.after_update:                # ör. kontrolün görev ayarı değişince bu dönemin görevi açılır (PLT-AN-41)
        res.after_update(db, record_id, data, current, principal)
    return get(db, res, record_id)


def _query_value(column, value):
    if column is not None and column.kind == "INTEGER":
        try:
            return int(value)
        except ValueError:
            raise Invalid(f"{column.name} tamsayı olmalı") from None
    if column is not None and column.kind in ("REAL", "DECIMAL"):
        try:
            return float(value)
        except ValueError:
            raise Invalid(f"{column.name} sayı olmalı") from None
    return value


def listing(db, res, query, extra=None):
    where, args = [], []
    if extra:                                                    # satır görünürlüğü (Resource.row_filter)
        where.append("(" + extra[0] + ")")
        args += list(extra[1])
    for key, value in query.items():
        if key in RESERVED:
            continue
        name, _, op = key.partition("__")
        if name in res.private:                                  # sunucuda kalan alan filtrelenemez (ör. tuz)
            raise Invalid(f"Bilinmeyen filtre: {key}")
        if op and name in res.fields and op in OPERATORS:       # ör. end_date__lte=2026-12-31
            where.append(f"{name} {OPERATORS[op]} ?")
            args.append(_query_value(res.columns[name], value))
            continue
        if op == "in" and (name in res.fields or name == "id"):   # ör. id__in=3,5,8 (eksik referansları yükleme)
            values = [v for v in str(value).split(",") if v.strip()][:1000]
            if not values:
                raise Invalid(f"{key} boş olamaz")
            where.append(f"{name} IN ({','.join('?' * len(values))})")
            args += [_query_value(res.columns.get(name) or _ID, v.strip()) for v in values]
            continue
        if op == "null" and name in res.fields:                  # ör. owner__null=1
            where.append(f"{name} IS {'' if value in ('1', 'true') else 'NOT '}NULL")
            continue
        if key in res.fields:
            where.append(f"{key}=?")
            args.append(_query_value(res.columns[key], value))
        elif key in res.filters:
            where.append(res.filters[key])
            args.append(int(value) if value.isdigit() else value)
        else:
            raise Invalid(f"Bilinmeyen filtre: {key}")
    if query.get("q") and res.search:
        # Büyük/küçük harf duyarsız arama iki motorda da aynı sonucu verir.
        pattern = "%" + re.sub(r"([\\%_])", r"\\\1", fold(query["q"])) + "%"
        where.append("(" + " OR ".join(f"tdr_fold({f}) LIKE ? ESCAPE '\\'" for f in res.search) + ")")
        args += [pattern] * len(res.search)
    try:
        limit = max(1, min(int(query.get("limit", 200)), 1000))
        offset = max(int(query.get("offset", 0)), 0)
    except ValueError:
        raise Invalid("limit ve offset tamsayı olmalı") from None
    order = query.get("order", "-id")
    column = order.lstrip("-")
    if column != "id" and (column not in res.fields or column in res.private):
        raise Invalid(f"Bilinmeyen sıralama alanı: {column}")
    direction = "DESC" if order.startswith("-") else "ASC"
    sql = f"SELECT * FROM {res.table}" + (" WHERE " + " AND ".join(where) if where else "")
    return rows(db, sql + f" ORDER BY {column} {direction}, id DESC LIMIT ? OFFSET ?", (*args, limit, offset))
