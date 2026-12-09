"""Şema yönetimi: Resource tanımlarından tablo, dizin ve tetikleyici; sürümlü göç kaydı.

İki katman vardır:
1. **Bildirimsel eşitleme** (her açılışta, kilit altında): eksik tablo açılır, yeni ve boş bırakılabilir alan
   eklenir, yabancı anahtar dizinleri ve değişmez tablo tetikleyicileri kurulur. Zorunlu veya tekil yeni alan
   kendiliğinden eklenmez; açık göç ister.
2. **Sürümlü göçler** (`MIGRATIONS`): veri dönüştüren veya ad değiştiren adımlar. Her biri bir kez, kendi
   işleminde çalışır ve `tdr_schema_migrations` tablosuna yazılır. Sıra numarası değişmez; uygulanmış bir
   göç düzenlenmez, yenisi eklenir.

Eşitlemenin çalıştıracağı DDL ve göç listesinin parmak izi `tdr_schema_state` tablosunda (etkin modül kümesi
başına) saklanır. Parmak izi aynıysa açılış hiçbir DDL çalıştırmaz: PostgreSQL'de `CREATE INDEX IF NOT EXISTS`
ve `CREATE OR REPLACE TRIGGER` dizin/tetikleyici zaten varken de tabloya kilit alır; her açılışta (zamanlanmış
işler dahil) tüm tabloları kilitlemek, uzun bir yazma işlemiyle kilitlenmeye (deadlock) yol açar.

Kimlik tabloları (K-013) KS GRC şemasıyla aynı adla ve aynı TEXT tipleriyle burada açılır; böylece KS GRC
`identity.py` iki motorda değiştirilmeden çalışır.
"""
import hashlib

from .db import FOLD_FROM, FOLD_TO, utcnow
from .schema import RESOURCES

IMMUTABLE_MESSAGE = "Bu kayıt değiştirilemez ve silinemez (denetim kanıtı)"
LOCKED_MESSAGE = "Sonuçlanmış kayıt değiştirilemez ve silinemez"

def _risk_supplier_optional(db):
    """K-015: tek risk kaydı; tedarikçi bağı isteğe bağlı. Yalnızca NOT NULL kısıtı kalkar, veri değişmez.

    SQLite'ta NOT NULL kaldırmak dosya biçimini etkilemez; şema metni yerinde güncellenir (SQLite belgesi,
    "ALTER TABLE: Making Other Kinds Of Table Schema Changes"). PostgreSQL'de doğrudan ALTER COLUMN."""
    if "supplier_id" not in db.columns("tdr_supplier_risks"):
        return
    if db.dialect == "postgres":
        db.execute("ALTER TABLE tdr_supplier_risks ALTER COLUMN supplier_id DROP NOT NULL")
        return
    row = db.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='tdr_supplier_risks'").fetchone()
    old = "supplier_id INTEGER NOT NULL REFERENCES tdr_suppliers(id)"
    if row is None or old not in row["sql"]:
        return
    version = db.execute("PRAGMA schema_version").fetchone()[0]
    db.execute("PRAGMA writable_schema=ON")
    db.execute("UPDATE sqlite_master SET sql=? WHERE type='table' AND name='tdr_supplier_risks'",
               (row["sql"].replace(old, "supplier_id INTEGER REFERENCES tdr_suppliers(id)"),))
    db.execute(f"PRAGMA schema_version={version + 1}")
    db.execute("PRAGMA writable_schema=OFF")
    if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise RuntimeError("Risk kaydı göçünden sonra bütünlük denetimi başarısız")


def _risk_company_and_scores(db):
    """K-018: şirketi olmayan risk varsayılan "kendi şirketimiz" kaydına bağlanır; özet puanlar doldurulur."""
    if "company_id" not in db.columns("tdr_supplier_risks"):
        return
    if db.execute("SELECT 1 FROM tdr_supplier_risks WHERE company_id IS NULL LIMIT 1").fetchone():
        own = db.execute("SELECT id FROM tdr_companies WHERE kind='own' ORDER BY id LIMIT 1").fetchone()
        if own is None:
            own_id = db.execute("INSERT INTO tdr_companies (code, name, kind, active, created_at) VALUES (?,?,?,?,?)",
                                ("SRK-0001", "Kendi Şirketimiz", "own", 1, utcnow())).lastrowid
        else:
            own_id = own["id"]
        db.execute("UPDATE tdr_supplier_risks SET company_id=? WHERE company_id IS NULL", (own_id,))
    db.execute("UPDATE tdr_supplier_risks SET inherent_score=likelihood*impact WHERE inherent_score IS NULL")
    db.execute("""UPDATE tdr_supplier_risks SET residual_score=(SELECT a.residual FROM tdr_risk_assessments a
        WHERE a.risk_id=tdr_supplier_risks.id ORDER BY a.assessed_at DESC, a.id DESC LIMIT 1), last_assessed_at=(SELECT a.assessed_at FROM
        tdr_risk_assessments a WHERE a.risk_id=tdr_supplier_risks.id ORDER BY a.assessed_at DESC, a.id DESC LIMIT 1)
        WHERE residual_score IS NULL""")
    db.execute("""UPDATE tdr_supplier_risks SET source=CASE WHEN origin_ref LIKE 'survey:%' THEN 'survey'
        WHEN supplier_id IS NOT NULL THEN 'supplier' ELSE 'manual' END WHERE source='manual'""")
    db.execute("""UPDATE tdr_supplier_risks SET risk_level=CASE
        WHEN COALESCE(residual_score, inherent_score) <= 4 THEN 'low' WHEN COALESCE(residual_score, inherent_score) <= 9
        THEN 'medium' WHEN COALESCE(residual_score, inherent_score) <= 15 THEN 'high' ELSE 'critical' END
        WHERE risk_level IS NULL""")


def _document_lifecycle(db):
    """K-020: doküman durumları ISO 9001 yaşam döngüsüne geçer; yürürlükteki her doküman için ilk revizyon kaydı."""
    if "current_revision" not in db.columns("tdr_documents"):
        return
    for doc in db.execute("SELECT * FROM tdr_documents WHERE status IN ('active','retired')").fetchall():
        published = doc["status"] == "active"
        when = doc["approved_on"] or str(doc["created_at"])[:10]
        if published and not db.execute("SELECT 1 FROM tdr_document_revisions WHERE document_id=?",
                                         (doc["id"],)).fetchone():
            db.execute("INSERT INTO tdr_document_revisions (document_id, revision, change_summary, prepared_by, "
                       "approved_by, approved_at, effective_date) VALUES (?,?,?,?,?,?,?)",
                       (doc["id"], 1, "İlk yayın (doküman yönetimine geçişte kaydedildi)", doc["owner"] or "bilinmiyor",
                        doc["approved_by"] or "bilinmiyor", str(when) + "T00:00:00+00:00", when))
        db.execute("UPDATE tdr_documents SET status=?, current_revision=?, effective_date=?, version=? WHERE id=?",
                   ("published" if published else "obsolete", 1 if published else 0, when if published else None,
                    "Rev. 1" if published else doc["version"], doc["id"]))


def _document_archive(db):
    """K-040: geçersiz kılınmış dokümanlar arşive geçer (gerekçe, tarih ve saklama bitişiyle)."""
    if "archived_at" not in db.columns("tdr_documents"):
        return
    for doc in db.execute("SELECT id, updated_at, created_at, retention_years FROM tdr_documents "
                          "WHERE status IN ('obsolete','retired')").fetchall():
        when = str(doc["updated_at"] or doc["created_at"])
        year, rest = int(when[:4]), when[4:10]
        until = f"{year + (doc['retention_years'] or 10)}{rest}".replace("-02-29", "-02-28")
        db.execute("UPDATE tdr_documents SET status='archived', archived_at=?, archived_by=COALESCE(archived_by, ?), "
                   "archive_note=COALESCE(archive_note, ?), retain_until=? WHERE id=?",
                   (when, "system", "Geçersiz kılınmıştı (arşive geçişte aktarıldı)", until, doc["id"]))


def _exception_subjects(db):
    """K-042: istisna tek gereksinimden sapmadır; eski kayıtlarda konu türü dolu hedeften çıkarılır (kontrol, yükümlülük,
    doküman sırasıyla) ve risk bağı mevcut risk alanından belirlenir. Veri silinmez."""
    if "subject_type" not in db.columns("tdr_policy_exceptions"):
        return
    db.execute("""UPDATE tdr_policy_exceptions SET subject_type=CASE WHEN control_id IS NOT NULL THEN 'control'
        WHEN obligation_id IS NOT NULL THEN 'obligation' WHEN document_id IS NOT NULL THEN 'document' END
        WHERE subject_type IS NULL""")
    db.execute("""UPDATE tdr_policy_exceptions SET risk_link=CASE WHEN risk_id IS NOT NULL THEN 'existing' ELSE 'none' END
        WHERE risk_link IS NULL""")


def _firm_model(db):
    """K-044: firma modeli. Her firmaya yaşam döngüsünden tedarikçi ilişkisi, her müşteri şirketine firma bağı."""
    if "relation_kinds" not in db.columns("tdr_suppliers") or "firm_id" not in db.columns("tdr_companies"):
        return
    from .modules import firms
    firms.backfill(db)


def _idempotency_cache(db):
    """Tekrar koruması önbellektir (analiz PLT-AN-15): değişmezlik tetikleyicisi kaldırılır; eski kayıtlar kimliğe
    bağlı olmadığı ve geçici parola içerebildiği için silinir. İş verisi değildir."""
    if db.dialect == "postgres":
        db.execute("DROP TRIGGER IF EXISTS tdr_idempotency_immutable ON tdr_idempotency")
    else:
        for op in ("update", "delete"):
            db.execute(f"DROP TRIGGER IF EXISTS tdr_idempotency_immutable_{op}")
    db.execute("DELETE FROM tdr_idempotency")


def _k060_alignment(db):
    """K-060: tedarikçi ilişkisi satırının sahibi firmanın ilişki sahibine eşitlenir (FRM-AN-22); veri varlığından
    aktarılmış riskin kaynağı düzelir (RSK-AN-10); anket sıklığı parametresinin açıklaması amaçtan bağımsız sayımı
    anlatır (PRF-AN-27; yalnızca yönetici değiştirmediyse)."""
    if "owner" in db.columns("tdr_firm_relations"):
        from .modules import firms
        firms.sync_supplier_owners(db)
    if "table_id" in db.columns("tdr_risk_data_tables") and "origin_ref" in db.columns("tdr_supplier_risks"):
        # RSK-AN-10: veri varlığından aktarılmış riskin kaynağı "Veri varlığı", köken başvurusu tablo
        db.execute("""UPDATE tdr_supplier_risks SET source='data_asset', origin_ref=COALESCE(origin_ref,
            (SELECT 'data_table:' || MIN(m.table_id) FROM tdr_risk_data_tables m WHERE m.risk_id=tdr_supplier_risks.id))
            WHERE source='manual' AND id IN (SELECT risk_id FROM tdr_risk_data_tables)""")
    if "description" in db.columns("tdr_policies"):
        db.execute("UPDATE tdr_policies SET description=? WHERE code='survey.cadence_months' AND description=?",
                   (SURVEY_CADENCE_TEXT, "Kritiklik seviyesine göre memnuniyet anketi sıklığı (ay)"))


def _session_activity(db):
    """K-062 (PLT-AN-03): oturumun son etkinlik zamanı; hareketsizlik süresi buna göre hesaplanır."""
    if "last_seen_at" not in db.columns("auth_sessions"):
        db.execute("ALTER TABLE auth_sessions ADD COLUMN last_seen_at TEXT")


SURVEY_CADENCE_TEXT = ("Kritiklik seviyesine göre tedarikçi anketi sıklığı (ay); amacı ne olursa olsun gönderilmiş "
                       "her anket yanıtı sayılır")


# (sıra, açıklama, işlev(db)). Tablo yapısı bildirimsel eşitlemeden gelir; burada yalnızca dönüşümler.
MIGRATIONS = [
    (1, "Tek risk kaydı: supplier_risks.supplier_id isteğe bağlı (K-015)", _risk_supplier_optional),
    (2, "Kurumsal risk: şirket bağı ve özet puanlar (K-018)", _risk_company_and_scores),
    (3, "Doküman yaşam döngüsü ve ilk revizyonlar (K-020)", _document_lifecycle),
    (4, "Geçersiz dokümanlar arşive (K-040)", _document_archive),
    (5, "Politika istisnası konu türü ve risk bağı (K-042)", _exception_subjects),
    (6, "Firma modeli: ilişki türleri ve müşteri şirketi bağı (K-044)", _firm_model),
    (7, "Tekrar koruması: kullanıcıya bağlı, süreli önbellek (K-045)", _idempotency_cache),
    (8, "Çelişki düzeltmeleri: tedarikçi ilişkisi sahibi, veri varlığı riski kaynağı, anket sıklığı açıklaması (K-060)", _k060_alignment),
    (9, "Oturum hareketsizlik süresi: auth_sessions.last_seen_at (K-062)", _session_activity),
]


def _identity_ddl(dialect):
    ident = ("id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY" if dialect == "postgres"
             else "id INTEGER PRIMARY KEY AUTOINCREMENT")
    integer = "BIGINT" if dialect == "postgres" else "INTEGER"
    return [
        # control@7720f4b app.py + identity.setup ile aynı sütunlar (kimlik tabloları ortak: K-013)
        f"""CREATE TABLE IF NOT EXISTS users ({ident}, username TEXT NOT NULL UNIQUE, email TEXT UNIQUE,
            display_name TEXT NOT NULL, is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0,1)),
            created_at TEXT NOT NULL, updated_at TEXT, password_hash TEXT,
            must_change_password INTEGER NOT NULL DEFAULT 1, last_login_at TEXT)""",
        f"""CREATE TABLE IF NOT EXISTS auth_sessions (token_hash TEXT PRIMARY KEY,
            user_id {integer} NOT NULL REFERENCES users(id) ON DELETE CASCADE, expires_at TEXT NOT NULL,
            created_at TEXT NOT NULL, auth_scope TEXT NOT NULL DEFAULT 'local', app_role TEXT, last_seen_at TEXT)""",
        f"""CREATE TABLE IF NOT EXISTS entra_subjects (tenant TEXT NOT NULL, oid TEXT NOT NULL,
            user_id {integer} UNIQUE NOT NULL REFERENCES users(id), PRIMARY KEY(tenant, oid))""",
        "CREATE INDEX IF NOT EXISTS auth_sessions_expiry ON auth_sessions(expires_at)",
        "CREATE INDEX IF NOT EXISTS auth_sessions_user ON auth_sessions(user_id)",
    ]


def _immutable_ddl(dialect, table, retention=None):
    """Değişmez tablo tetikleyicisi. `retention` (zaman sütunu) verilmişse yalnızca saklama işinin aynı işlem içinde açtığı
    pencerede (`tdr_purge_windows`) sınırdan eski satırın silinmesine izin verilir; güncelleme her zaman reddedilir
    (K-071, VY-AN-32). Pencere satırı işlem bitmeden silinir; başka bağlantı onu hiç görmez."""
    window = (f"EXISTS (SELECT 1 FROM tdr_purge_windows w WHERE w.table_name='{table}' AND OLD.{retention} < w.cutoff)"
              if retention else None)
    if dialect == "postgres":
        if not window:
            return [f"""CREATE OR REPLACE TRIGGER {table}_immutable BEFORE UPDATE OR DELETE ON {table}
                FOR EACH ROW EXECUTE FUNCTION tdr_immutable()"""]
        return [f"""CREATE OR REPLACE FUNCTION {table}_retained() RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN IF TG_OP = 'DELETE' AND {window} THEN RETURN OLD; END IF;
                RAISE EXCEPTION '{IMMUTABLE_MESSAGE}' USING ERRCODE = '23000'; END $$""",
                f"""CREATE OR REPLACE TRIGGER {table}_immutable BEFORE UPDATE OR DELETE ON {table}
                FOR EACH ROW EXECUTE FUNCTION {table}_retained()"""]
    out = [f"""CREATE TRIGGER IF NOT EXISTS {table}_immutable_update BEFORE UPDATE ON {table}
            BEGIN SELECT RAISE(ABORT, '{IMMUTABLE_MESSAGE}'); END"""]
    if not window:
        return out + [f"""CREATE TRIGGER IF NOT EXISTS {table}_immutable_delete BEFORE DELETE ON {table}
            BEGIN SELECT RAISE(ABORT, '{IMMUTABLE_MESSAGE}'); END"""]
    return out + [f"DROP TRIGGER IF EXISTS {table}_immutable_delete",
                  f"""CREATE TRIGGER {table}_immutable_delete BEFORE DELETE ON {table} WHEN NOT {window}
            BEGIN SELECT RAISE(ABORT, '{IMMUTABLE_MESSAGE}'); END"""]


def _locked_ddl(dialect, table, condition, unlock=None):
    """Koşullu kilit: eski satır koşulu sağlıyorsa güncelleme ve silme reddedilir (KVY-AN-12). `unlock` verilirse
    (K-072, KVY-AN-23) yalnızca bu koşulu sağlayan güncelleme kilitli satırda yapılabilir; silme her zaman reddedilir."""
    if dialect == "postgres":
        allow = (f"IF TG_OP = 'UPDATE' THEN IF COALESCE(({unlock}), FALSE) THEN RETURN NEW; END IF; END IF; "
                 if unlock else "")
        return [f"""CREATE OR REPLACE FUNCTION {table}_locked() RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN IF {condition} THEN {allow}RAISE EXCEPTION '{LOCKED_MESSAGE}' USING ERRCODE = '23000'; END IF;
                IF TG_OP = 'DELETE' THEN RETURN OLD; END IF; RETURN NEW; END $$""",
                f"""CREATE OR REPLACE TRIGGER {table}_locked BEFORE UPDATE OR DELETE ON {table}
                FOR EACH ROW EXECUTE FUNCTION {table}_locked()"""]
    out = []
    for op in ("UPDATE", "DELETE"):
        when = f"({condition}) AND NOT COALESCE(({unlock}), 0)" if unlock and op == "UPDATE" else condition
        out += [f"DROP TRIGGER IF EXISTS {table}_locked_{op.lower()}",
                f"""CREATE TRIGGER {table}_locked_{op.lower()} BEFORE {op} ON {table} WHEN {when}
                BEGIN SELECT RAISE(ABORT, '{LOCKED_MESSAGE}'); END"""]
    return out


def _ordered(resources):
    """Başvurulan tablo önce açılır (PostgreSQL ileri başvuruya izin vermez)."""
    by_table = {r.table: r for r in resources}
    done, result = set(), []

    def visit(res, path=()):
        if res.table in done:
            return
        if res.table in path:
            raise RuntimeError("Döngüsel tablo başvurusu: " + " -> ".join(path))
        for column in res.columns.values():
            target = by_table.get(column.ref)
            if target is not None and target is not res:
                visit(target, path + (res.table,))
        done.add(res.table)
        result.append(res)
    for res in resources:
        visit(res)
    return result


def _functions_ddl(dialect):
    if dialect != "postgres":
        return []
    return [f"""CREATE OR REPLACE FUNCTION tdr_immutable() RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN RAISE EXCEPTION '{IMMUTABLE_MESSAGE}' USING ERRCODE = '23000'; END $$""",
            # yerel ayardan bağımsız: önce harf çevirisi, sonra ASCII küçültme
            f"""CREATE OR REPLACE FUNCTION tdr_fold(value TEXT) RETURNS TEXT LANGUAGE sql IMMUTABLE
                PARALLEL SAFE AS $$ SELECT lower(translate(value, '{FOLD_FROM}', '{FOLD_TO}')) $$"""]


MIGRATIONS_TABLE = ("CREATE TABLE IF NOT EXISTS tdr_schema_migrations (version INTEGER PRIMARY KEY, "
                    "description TEXT NOT NULL, applied_at TEXT NOT NULL)")
STATE_TABLE = ("CREATE TABLE IF NOT EXISTS tdr_schema_state (modules TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, "
               "updated_at TEXT NOT NULL)")


def _purge_ddl(dialect):
    """Saklama penceresi (K-071): satır yalnızca saklama işinin işlemi içinde vardır; tetikleyici sınırı buradan okur."""
    kind = "TIMESTAMPTZ" if dialect == "postgres" else "TEXT"
    return f"CREATE TABLE IF NOT EXISTS tdr_purge_windows (table_name TEXT PRIMARY KEY, cutoff {kind} NOT NULL)"


def _index_ddl(res, cols):
    return f"CREATE INDEX IF NOT EXISTS {res.table}_{'_'.join(cols)}_idx ON {res.table} ({', '.join(cols)})"


def fingerprint(dialect, active):
    """Eşitlemenin çalıştıracağı tüm DDL ve göç listesinin özeti. Alan, dizin, tetikleyici veya göç değişince
    değişir; tablo tanımı sütunları içerdiği için yeni alan da parmak izini değiştirir."""
    parts = _functions_ddl(dialect) + _identity_ddl(dialect) + [MIGRATIONS_TABLE, STATE_TABLE, _purge_ddl(dialect)]
    for res in active:
        parts.append(res.ddl(dialect))
        parts += [_index_ddl(res, cols) for cols in res.index_columns()]
        if res.immutable:
            parts += _immutable_ddl(dialect, res.table, res.retention)
        if res.locked_when:
            parts += _locked_ddl(dialect, res.table, res.locked_when, res.unlock_when)
    parts += [f"{version}:{description}" for version, description, _ in MIGRATIONS]
    digest = hashlib.sha256(dialect.encode())
    for part in parts:
        digest.update(b"\0" + part.encode())
    return digest.hexdigest()


def _stored(db, key):
    if "fingerprint" not in db.columns("tdr_schema_state"):
        return None
    row = db.execute("SELECT fingerprint FROM tdr_schema_state WHERE modules=?", (key,)).fetchone()
    return row["fingerprint"] if row else None


def sync(database, modules):
    """Etkin modüllerin şemasını kurar ve bekleyen göçleri uygular. Birden çok süreç aynı anda açılabilir.

    Şema güncelse (parmak izi aynı) yalnızca bir okuma yapılır; hiçbir tabloya kilit alınmaz."""
    active = _ordered([r for r in RESOURCES.values() if r.module in modules])
    key = ",".join(sorted(set(modules)))
    with database.connect() as db:
        if db.dialect == "sqlite":
            db.execute("PRAGMA journal_mode=WAL")
        mark = fingerprint(db.dialect, active)
        if _stored(db, key) == mark:
            return
        db.lock("schema")
        if _stored(db, key) == mark:              # başka bir süreç kilidi beklerken eşitlemeyi bitirdi
            return
        for statement in (_functions_ddl(db.dialect) + _identity_ddl(db.dialect) +
                          [MIGRATIONS_TABLE, STATE_TABLE, _purge_ddl(db.dialect)]):
            db.execute(statement)
        for res in active:
            db.execute(res.ddl(db.dialect))
        for res in active:
            have = db.columns(res.table)
            for name, column in res.columns.items():
                if name in have:
                    continue
                if column.required or column.unique:
                    raise RuntimeError(f"{res.table}.{name} için açık göç gerekli (zorunlu veya tekil yeni alan)")
                db.execute(f"ALTER TABLE {res.table} ADD COLUMN {name} {column.sql(db.dialect)}")
            for cols in res.index_columns():
                db.execute(_index_ddl(res, cols))
            if res.immutable:
                for statement in _immutable_ddl(db.dialect, res.table, res.retention):
                    db.execute(statement)
            if res.locked_when:
                for statement in _locked_ddl(db.dialect, res.table, res.locked_when, res.unlock_when):
                    db.execute(statement)
        done = {r["version"] for r in db.execute("SELECT version FROM tdr_schema_migrations").fetchall()}
        for version, description, step in MIGRATIONS:
            if version not in done:
                step(db)
                db.execute("INSERT INTO tdr_schema_migrations (version, description, applied_at) VALUES (?,?,?)",
                           (version, description, utcnow()))
        db.execute("INSERT INTO tdr_schema_state (modules, fingerprint, updated_at) VALUES (?,?,?) "
                   "ON CONFLICT (modules) DO UPDATE SET fingerprint=excluded.fingerprint, updated_at=excluded.updated_at",
                   (key, mark, utcnow()))
    database.schema_changed()
