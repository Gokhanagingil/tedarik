"""HTTP katmanı: yönlendirici, güvenlik başlıkları, tekrar koruması. Web çatısı kullanılmaz (KS GRC ile aynı).

App.dispatch saf bir işlevdir (yöntem, yol, başlıklar, gövde -> durum, yanıt); testler soket açmadan çalışır.
"""
import base64
import hashlib
import json
import logging
import re
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qsl, quote, urlparse

from . import accounts, audit, auth as authz, crud, mfa, migrate  # noqa: F401 (accounts, mfa: kaynak kaydı)
from .db import Database, IntegrityError, one, utcnow
from .schema import RESOURCES, Resource

API = "/api/tdr"   # KS GRC ile birleşmede uç nokta çakışmasını önleyen ad alanı
MAX_BODY = 2 * 1024 * 1024
MAX_UPLOAD_BODY = 18 * 1024 * 1024    # içe aktarma: 12 MB XLSX'in base64 hali (KS GRC xlsx_io sınırı)
IDEMPOTENCY_KEY = re.compile(r"[A-Za-z0-9_.:-]{8,160}")   # KS GRC execution_service.record ile aynı
LOG = logging.getLogger("tedarik")

# Tekrar koruması teknik bir önbellektir, iz kaydı değildir: anahtar isteği göndereni bağlar, süresi dolan kayıt
# silinir, gizli alan (geçici parola) saklanmaz (analiz PLT-AN-15).
Resource("idempotency", "Tekrar Koruması", {
    "idem_key": "TEXT NOT NULL UNIQUE", "route": "TEXT NOT NULL", "body_hash": "TEXT NOT NULL",
    "response_json": "TEXT NOT NULL", "created_at": "TIMESTAMP NOT NULL", "principal": "TEXT",
}, module="core", api=(), search=())
IDEMPOTENCY_HOURS = 24
SECRET_KEYS = ("temporary_password", "password", "api_key", "token", "secret",
               "secret_grouped", "otpauth_uri", "qr_svg", "challenge")       # TOTP kurulumu ve bekleyen giriş (K-073)

Resource("sequences", "Kod Sayaçları", {"name": "TEXT NOT NULL UNIQUE", "value": "INTEGER NOT NULL"},
         module="core", api=(), search=())   # K-017: kayıt kodu sayaçları

# Parola değişimi beklenirken yalnızca bu yollar açıktır (KS GRC `authorized`).
PASSWORD_CHANGE_ROUTES = {"/api/me", "/api/change-password", "/api/logout", "/change-password"}
# `auth.local_mfa`=required ve TOTP kurulmamışken yalnızca bu yollar açıktır (K-073).
MFA_SETUP_ROUTES = {"/api/me", "/api/logout", "/mfa", "/api/mfa", "/api/mfa/setup", "/api/mfa/confirm"}


# Dış denetçi (K-026): salt okunur; yalnızca atanmış denetimler, bulguları, kanıtları ve standart kütüphanesi.
EXTERNAL_PATHS = re.compile(
    r"^(/|/index\.html|/static/[a-z]+\.(js|css)|/change-password|/api/me|/api/logout|/api/change-password|/mfa|/api/mfa"
    r"|/api/tdr/metadata|/api/tdr/help(/search|/guide)?"     # kullanım kılavuzu (K-036, PLT-AN-46)
    r"|/api/tdr/audits(/\d+(/context|/report|/integrated)?)?"
    r"|/api/tdr/findings(/\d+(/context|/impact)?)?"
    r"|/api/tdr/evidence(/\d+(/context|/files/\d+)?)?"
    r"|/api/tdr/executions/\d+(/context)?"
    r"|/api/tdr/(evidence_requests|workpapers|certifications)(/\d+)?"
    r"|/api/tdr/standards(/\d+(/tree|/soa)?)?|/api/tdr/clauses(/\d+)?|/api/tdr/controls(/\d+)?"
    # KNT-AN-44 (K-067): `external.compliance_view` açıksa atanmış denetimlerle süzülmüş izlenebilirlik ve Uyum Panosu
    # (politika ve süzgeç uç noktanın kendisinde uygulanır; kapalıyken 403)
    r"|/api/tdr/standards/\d+/traceability|/api/tdr/grc/compliance|/api/tdr/grc/external-scope)$")
# DNT-AN-48 (K-068): dış denetçinin okumaları iz kaydına yazılır (indirme ayrıca DOWNLOAD olarak yazılır); arayüz
# meta verisi, kılavuz ve oturum bilgisi okuma sayılmaz
EXTERNAL_READ_SKIP = re.compile(r"^/api/(me|tdr/metadata|tdr/help(/.*)?|tdr/evidence/\d+/files/\d+)$")
MFA_SETUP_MESSAGE = "İki adımlı doğrulamayı kurmanız gerekiyor"
EXTERNAL_WRITES = {"/api/logout", "/api/change-password", "/api/mfa/setup", "/api/mfa/confirm", "/api/mfa/disable"}


def external_allowed(method, path):
    if method != "GET":
        return path in EXTERNAL_WRITES
    return bool(EXTERNAL_PATHS.match(path))


def _log_external_read(db, principal, url):
    """DNT-AN-48 (K-068): dış denetçinin başarılı okuması (liste, kayıt, bağlam, rapor) iz kaydına yazılır."""
    if not url.path.startswith("/api/") or EXTERNAL_READ_SKIP.match(url.path):
        return
    from .modules.core import policy
    if not policy(db, "audit.external_read_log", True):
        return
    parts = url.path[len("/api/tdr/"):].split("/") if url.path.startswith("/api/tdr/") else [url.path]
    object_id = parts[1] if len(parts) > 1 and parts[1].isdigit() else None
    audit.log(db, principal, "READ", parts[0][:60], object_id, {"path": url.path, "query": url.query[:300] or None})


def _idem_owner(principal):
    return f"{principal.auth_type}:{principal.username}" if principal else "anonymous"


def _idem_cutoff():
    return (datetime.now(timezone.utc) - timedelta(hours=IDEMPOTENCY_HOURS)).isoformat(timespec="seconds")


def _idem_expired(created):
    """İki motorda da çalışır: PostgreSQL zaman nesnesi, SQLite ISO metni döner."""
    moment = created if isinstance(created, datetime) else datetime.fromisoformat(str(created))
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment < datetime.now(timezone.utc) - timedelta(hours=IDEMPOTENCY_HOURS)


class Raw:
    """JSON dışı yanıt (ör. CSV dışa aktarımı, HTML sayfa)."""

    def __init__(self, content, content_type, filename=None):
        self.content, self.content_type, self.filename = content, content_type, filename


class Reply:
    """Ek başlıklı yanıt (Set-Cookie, Location). `payload` bir sözlük veya Raw olabilir."""

    def __init__(self, payload, headers=None):
        self.payload, self.headers = payload, dict(headers or {})


def redirect(location, cookie=None):
    headers = {"Location": location}
    if cookie:
        headers["Set-Cookie"] = cookie
    return 303, Reply(Raw("", "text/plain; charset=utf-8"), headers)


class Ctx:
    def __init__(self, app, db, principal, params, query, body, headers=None, client="", raw_query=""):
        self.app, self.db, self.principal = app, db, principal
        self.params, self.query, self.body = params, query, body or {}
        self.headers, self.client, self.raw_query = headers if headers is not None else {}, client, raw_query


class App:
    def __init__(self, config):
        self.config = config
        self.database = Database(config)
        self.auth = authz.Auth(config, self.database)
        self.routes = []
        self.public = []      # kimlik gerektirmeyen yollar: giriş sayfası, parola girişi, Entra dönüşü

    def close(self):
        self.database.close()

    def enabled(self, module):
        return module in self.config.modules

    def route(self, method, pattern, fn, public=False, max_body=MAX_BODY):
        """pattern örneği: /api/tdr/suppliers/{id}/context (süslü parantezli parçalar tamsayıdır)."""
        regex = re.compile("^" + re.sub(r"\{(\w+)\}", r"(?P<\1>\\d+)", pattern) + "$")
        fn.max_body = max(getattr(fn, "max_body", 0), max_body)
        (self.public if public else self.routes).append((method, regex, fn))

    @staticmethod
    def _find(routes, method, path):
        for verb, regex, candidate in routes:
            match = regex.match(path) if verb == method else None
            if match:
                return candidate, match
        return None, None

    def dispatch(self, method, target, headers=None, raw=b"", client=""):
        headers = headers if headers is not None else {}
        url = urlparse(target)
        fn, match = self._find(self.public, method, url.path)
        if fn:
            return self._execute(fn, match, method, url, headers, raw, None, client)
        try:
            principal = self.auth.resolve(headers)
        except authz.Unauthenticated:
            if url.path.startswith("/api/"):
                return 401, {"error": "Oturum açılması gerekiyor"}
            return redirect("/login")
        if principal.must_change_password:
            if url.path not in PASSWORD_CHANGE_ROUTES:
                if url.path.startswith("/api/"):
                    return 403, {"error": "Parolanızı değiştirmeniz gerekiyor"}
                return redirect("/change-password")
        elif principal.mfa_setup_required and url.path not in MFA_SETUP_ROUTES:      # K-073, parola değişiminden sonra
            if url.path.startswith("/api/"):
                return 403, {"error": MFA_SETUP_MESSAGE}
            return redirect("/mfa")
        if url.path == "/api/health":      # KS GRC gibi kimlik ister; anonim istek 401 alır
            return 200, {"status": "ok"}
        if principal.external and not external_allowed(method, url.path):
            return 403, {"error": "Dış denetçi hesabı bu işleme yetkili değil"}
        if (principal.auth_type == "collector") != url.path.startswith(API + "/collector/"):
            return 403, {"error": "Toplayıcı anahtarı yalnızca toplayıcı uç noktalarını kullanır" if principal.auth_type == "collector"
                         else "Bu uç nokta toplayıcı anahtarı ister"}
        fn, match = self._find(self.routes, method, url.path)
        if not fn:
            return 404, {"error": "Bulunamadı"}
        return self._execute(fn, match, method, url, headers, raw, principal, client)

    def _execute(self, fn, match, method, url, headers, raw, principal, client):
        if len(raw) > getattr(fn, "max_body", MAX_BODY):
            return 413, {"error": "İstek gövdesi izin verilen boyutu aşıyor"}
        try:
            body, idem = self._body(method, raw)
            if principal and method != "GET" and not self.same_origin(principal, headers):
                return 403, {"error": "Güvenlik doğrulaması başarısız"}
            with self.database.connect() as db:
                if idem:
                    # KS GRC gibi: alındıyı okumadan önce yazıcıları sırala; eşzamanlı tekrar ikinci kayıt üretmez.
                    db.lock("idempotency:" + idem[0])
                    seen = one(db, "SELECT * FROM tdr_idempotency WHERE idem_key=?", (idem[0],))
                    if seen and _idem_expired(seen["created_at"]):
                        db.execute("DELETE FROM tdr_idempotency WHERE idem_key=?", (idem[0],))   # süresi doldu
                        seen = None
                    if seen:
                        if seen["principal"] != _idem_owner(principal):
                            raise crud.Conflict("Bu işlem anahtarı başka bir kullanıcının isteği için kullanılmış")
                        if seen["route"] != url.path or seen["body_hash"] != idem[1]:
                            raise crud.Conflict("Bu işlem anahtarı farklı bir istek için zaten kullanılmış")
                        return 200, {**json.loads(seen["response_json"]), "replayed": True}
                params = {k: int(v) for k, v in match.groupdict().items()}
                result = fn(Ctx(self, db, principal, params, dict(parse_qsl(url.query)), body,
                                headers, client, url.query))
                status, payload = result if isinstance(result, tuple) else (200, result)
                if principal is not None and principal.external and method == "GET" and status < 300:
                    _log_external_read(db, principal, url)
                if idem and isinstance(payload, dict):
                    db.execute("DELETE FROM tdr_idempotency WHERE created_at < ?", (_idem_cutoff(),))
                    stored = {k: v for k, v in payload.items() if k not in SECRET_KEYS}
                    if len(stored) < len(payload):
                        stored["secrets_withheld"] = True        # tekrar yanıtında gizli alan yeniden verilmez
                    db.execute("INSERT INTO tdr_idempotency (idem_key, route, body_hash, response_json, created_at, "
                               "principal) VALUES (?,?,?,?,?,?)",
                               (idem[0], url.path, idem[1], json.dumps(stored, ensure_ascii=False), utcnow(),
                                _idem_owner(principal)))
                return status, payload
        except crud.NotFound as exc:
            return 404, {"error": str(exc) or "Kayıt bulunamadı"}
        except crud.Forbidden as exc:
            return 403, {"error": str(exc)}
        except crud.Conflict as exc:
            return 409, {"error": str(exc)}
        except IntegrityError as exc:
            for message in (migrate.LOCKED_MESSAGE, migrate.IMMUTABLE_MESSAGE):   # tetikleyicinin Türkçe iletisi
                if message in str(exc):
                    return 409, {"error": message}
            return 409, {"error": "Kayıt çakışması veya geçersiz ilişki"}
        except KeyError as exc:
            return 400, {"error": f"Eksik veya geçersiz alan: {exc.args[0]}"}
        except (ValueError, TypeError) as exc:
            return 400, {"error": str(exc)[:350]}
        except Exception:   # noqa: BLE001 — SQL, dosya yolu veya gizli bilgi sızdırılmaz (KS GRC _error)
            LOG.exception("Beklenmeyen hata: %s %s", method, url.path)
            return 500, {"error": "Beklenmeyen işlem hatası"}

    @staticmethod
    def _body(method, raw):
        if method == "GET":
            return None, None
        if not raw:
            raise crud.Invalid("JSON gövdesi gerekli")
        body = json.loads(raw)
        if not isinstance(body, dict):
            raise crud.Invalid("JSON nesnesi gerekli")
        idem = None
        if method == "POST" and "idempotency_key" in body:
            key = body.pop("idempotency_key")
            if not isinstance(key, str) or not IDEMPOTENCY_KEY.fullmatch(key):
                raise crud.Invalid("idempotency_key 8–160 güvenli karakter olmalı")
            canonical = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            idem = (key, hashlib.sha256(canonical.encode()).hexdigest())
        return body, idem

    def expected_origin(self, headers):
        """Entra'da köken yapılandırılmış dönüş adresinden gelir; yerel modda istekteki Host'tan (KS GRC)."""
        if self.auth.entra:
            return self.auth.entra.config.origin
        scheme = "https" if self.config.cookie_secure else "http"
        return f"{scheme}://{headers.get('Host')}"

    def same_origin(self, principal, headers):
        """Tarayıcı oturumuyla yapılan değişiklikler yalnızca aynı kökenden kabul edilir."""
        if principal.auth_type in ("api_key", "collector"):
            return True
        getter = getattr(headers, "get_all", None)
        if getter and len(getter("Origin", [])) > 1:      # KS GRC: tek Origin başlığı
            return False
        origin = headers.get("Origin")
        if origin is None:
            return principal.auth_type == "dev"   # yerel geliştirmede curl ve testler
        if self.auth.entra and (headers.get("Host") or "").lower() != urlparse(
                self.auth.entra.config.redirect).netloc.lower():
            return False
        return origin == self.expected_origin(headers)


def guard_readonly(res, body):
    blocked = set(body) & res.readonly
    if blocked:
        raise crud.Invalid("Bu alanlar sunucu tarafından yazılır: " + ", ".join(sorted(blocked)))


def public_record(res, record):
    """Sunucuda kalan alanlar (Resource.private) yanıttan çıkarılır."""
    if res.private and record:
        for name in res.private:
            record.pop(name, None)
    return record


def check_version(headers, current, res=None):
    """İyimser eşzamanlılık (K-062, PLT-AN-16): form, açıldığı andaki `updated_at` değerini `If-Match` başlığıyla
    gönderir; kayıt o arada değiştiyse sonraki kaydın öncekini sessizce ezmesi yerine 409 döner. Hiç güncellenmemiş
    kayıtta (açılışta veya toplu yüklemede yazılmış, `updated_at` boş) istemci `none` gönderir; kayıt arada
    güncellendiyse yine 409 döner. Başlık yoksa (API, eski istemci) veya kaynağın sürüm alanı yoksa denetim yapılmaz."""
    expected = (headers.get("If-Match") or headers.get("if-match") or "").strip().strip('"')
    if not expected or (res is not None and "updated_at" not in res.fields):
        return
    actual = current.get("updated_at")
    if (str(actual) if actual else "none") != expected:
        raise crud.Conflict("Kayıt siz düzenlerken başka biri tarafından değiştirildi; "
                            "sayfayı yenileyip değişikliği yeniden yapın")


def resource_routes(app, res):
    base = f"{API}/{res.name}"

    def listing(c):
        authz.check(c.principal, res, "read")
        found = crud.listing(c.db, res, c.query, crud.row_filter(c.db, res, c.principal))
        return [public_record(res, r) for r in found]

    def get(c):
        authz.check(c.principal, res, "read")
        record = crud.get(c.db, res, c.params["id"])
        if res.can_read and not res.can_read(c.principal, record, c.db):
            raise crud.NotFound(f"{res.label}: kayıt bulunamadı")      # varlığı da sızdırılmaz
        return public_record(res, record)

    def create(c):
        authz.check(c.principal, res, "write")
        if res.write_guard:
            res.write_guard(c.db, c.principal)
        guard_readonly(res, c.body)
        record_id = crud.insert(c.db, res, c.body, c.principal)
        audit.log(c.db, c.principal, "CREATE", res.name, record_id, c.body)
        if res.after_create:
            res.after_create(c.db, record_id, c.principal)
        return 201, {"id": record_id}

    def update(c):
        authz.check(c.principal, res, "write")
        if res.write_guard:
            res.write_guard(c.db, c.principal)
        guard_readonly(res, c.body)
        current = crud.get(c.db, res, c.params["id"])
        if res.can_read and not res.can_read(c.principal, current, c.db):
            raise crud.NotFound(f"{res.label}: kayıt bulunamadı")
        check_version(c.headers, current, res)
        record = crud.update(c.db, res, c.params["id"], c.body, c.principal)
        audit.log(c.db, c.principal, "UPDATE", res.name, c.params["id"],
                  audit.update_changes(current, c.body, res.private))     # önceki değerlerle (PLT-AN-17)
        return public_record(res, record)

    for action, method, pattern, fn in (("list", "GET", base, listing), ("get", "GET", base + "/{id}", get),
                                        ("create", "POST", base, create), ("update", "PATCH", base + "/{id}", update)):
        if action in res.api:
            app.route(method, pattern, fn)


def build(config):
    """Uygulamayı kurar: modülleri yükler, tabloları açar, uç noktaları kaydeder, başlangıç verisini ekler."""
    from . import modules
    app = App(config)
    loaded = modules.load(config)
    migrate.sync(app.database, config.modules)
    if config.auth_mode == "entra" and app.auth.entra is None:        # K-024: Entra ayarları arayüzden tanımlı
        from .modules.integrations import entra_from_db
        with app.database.connect() as db:
            app.auth.entra = entra_from_db(db, config)
    for res in RESOURCES.values():
        if res.module in config.modules:
            resource_routes(app, res)
    for mod in loaded:
        if hasattr(mod, "register"):
            mod.register(app)
    from . import help as guides, login, meta, roles, ui
    login.register(app)
    meta.register(app)
    roles.register(app)
    guides.register(app)
    ui.register(app)
    with app.database.connect() as db:
        for mod in loaded:
            if hasattr(mod, "seed"):
                mod.seed(db)
        from . import people
        people.migrate(db, config.modules)          # K-050: eski görünen ad metinleri kullanıcı adına
    return app


def client_ip(config, peer, headers):
    """İstemci adresi (giriş hız sınırı). TLS vekili arkasında (TEDARIK_TRUST_PROXY=1) vekilin eklediği son
    X-Forwarded-For değeri kullanılır; vekil gelen başlığa güvenmediği için bu değer gerçek istemcidir."""
    if not config.trust_proxy:
        return peer
    forwarded = (headers.get("X-Forwarded-For") or "").split(",")[-1].strip()
    return forwarded[:64] if forwarded else peer


def handler_class(app):
    class Handler(BaseHTTPRequestHandler):
        def version_string(self):
            return "Tedarik"

        def log_request(self, code="-", size="-"):
            self.log_message("%s %s %s", self.command, self.path.partition("?")[0], code)   # sorgu dizgisi yazılmaz

        def _run(self):
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                return self._send(400, {"error": "Geçersiz Content-Length"})
            if length > MAX_UPLOAD_BODY:
                return self._send(413, {"error": "İstek gövdesi izin verilen boyutu aşıyor"})
            raw = self.rfile.read(length) if length > 0 else b""
            self._send(*app.dispatch(self.command, self.path, self.headers, raw,
                                     client_ip(app.config, self.client_address[0], self.headers)))

        do_GET = do_POST = do_PATCH = _run

        def _send(self, status, payload):
            extra = {}
            if isinstance(payload, Reply):
                payload, extra = payload.payload, payload.headers
            content_type = "application/json; charset=utf-8"
            if isinstance(payload, Raw):
                content_type, text = payload.content_type, payload.content
            else:
                text = json.dumps(payload, ensure_ascii=False)
            raw = text if isinstance(text, bytes) else text.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
            if app.config.cookie_secure:
                self.send_header("Strict-Transport-Security", "max-age=31536000")
            if isinstance(payload, Raw) and payload.filename:
                safe = re.sub(r"[^A-Za-z0-9._-]", "_", payload.filename)
                self.send_header("Content-Disposition", f'attachment; filename="{safe}"; '
                                 f"filename*=UTF-8''{quote(payload.filename)}")
            if content_type.startswith("text/html"):
                def hashes(tag):
                    blocks = re.findall(rf"<{tag}>(.*?)</{tag}>", text, re.DOTALL | re.IGNORECASE)
                    return " ".join("'sha256-" + base64.b64encode(hashlib.sha256(b.encode()).digest()).decode() + "'"
                                    for b in blocks)
                self.send_header("Content-Security-Policy", (
                    "default-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'; "
                    "connect-src 'self'; img-src 'self' data:; style-src 'self' " + hashes("style") + "; "
                    "style-src-attr 'none'; script-src 'self' " + hashes("script") + "; object-src 'none'"))
            for name, value in extra.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(raw)

    return Handler
