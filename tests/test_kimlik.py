"""Kimlik, oturum ve birim kapsamı testleri. RSA anahtarları, hesaplar ve tokenlar sentetiktir.

KS GRC `tests/test_entra.py` yaklaşımıyla: Entra imza anahtarları ve kod değişimi taklit edilir; geri kalan
akış (PKCE, durum, nonce, bağlam, rol, oturum) gerçek kopya kodla çalışır.
"""
import importlib.util
import io
import json
import os
import time
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlencode, urlsplit

from test_tedarik import KEY, PG_URL, Base

from tedarik import bootstrap
from tedarik.vendor import identity

ROOT = Path(__file__).resolve().parents[1]
CONTROL = ROOT.parent / "control"
LOCAL_HOST = "127.0.0.1:8090"
LOCAL_ORIGIN = "http://" + LOCAL_HOST


def cookie_of(reply):
    return reply.headers["Set-Cookie"].split(";")[0]


class KopyaDosyalar(unittest.TestCase):
    @unittest.skipUnless((CONTROL / "identity.py").exists(), "../control yok")
    def test_kopyalar_kaynakla_ayni(self):
        for name, allowed in (("identity.py", 0), ("entra_auth.py", 3), ("xlsx_io.py", 0)):
            ours = (ROOT / "tedarik" / "vendor" / name).read_text("utf-8").splitlines()[1:]
            theirs = (CONTROL / name).read_text("utf-8").splitlines()
            changed = [line for line in ours if line not in theirs]
            self.assertEqual(len(changed), allowed, changed)
            self.assertTrue(all("[tedarik yaması K-012]" in line for line in changed))
            self.assertIn("7720f4b095a067dbf810dbc1cd25937d88a2ee5f",
                          (ROOT / "tedarik" / "vendor" / name).read_text("utf-8").splitlines()[0])


class YerelOturum(Base):
    def setUp(self):
        super().setUp()
        self.app = self.make(TEDARIK_AUTH_MODE="local")
        self.admin_password = bootstrap.run(self.app, "create", "tdradmin")

    def request(self, method, path, body=None, cookie="", origin=LOCAL_ORIGIN, client="10.0.0.1", app=None):
        headers = {"Host": LOCAL_HOST, "Content-Type": "application/json"}
        if cookie:
            headers["Cookie"] = cookie
        if origin:
            headers["Origin"] = origin
        raw = json.dumps(body).encode() if body is not None else b""
        return (app or self.app).dispatch(method, path, headers, raw, client)

    def login(self, username, password, **kw):
        status, reply = self.request("POST", "/api/login", {"username": username, "password": password}, **kw)
        self.assertEqual(status, 200, getattr(reply, "payload", reply))
        return cookie_of(reply), reply.payload

    def ready(self, username, password):
        """Giriş + zorunlu parola değişimi; yeni oturum çerezini döner."""
        cookie, _ = self.login(username, password)
        status, reply = self.request("POST", "/api/change-password", {"current_password": password,
                                                                      "new_password": password + "-yeni"},
                                     cookie=cookie)
        self.assertEqual(status, 200)
        return cookie_of(reply)

    def test_kurulum_komutu_parolayi_standart_girdiden_alir(self):
        import contextlib
        import io
        from unittest import mock
        start = "Baslangic-Parolasi-2026"            # sentetik
        out = io.StringIO()
        env = {"TEDARIK_DB": self.path, "TEDARIK_AUTH_MODE": "local", "TEDARIK_API_KEY": KEY}
        if PG_URL:
            env.update({"TEDARIK_DATABASE_URL": PG_URL, "TEDARIK_DB_SCHEMA": self.schema})
        with mock.patch.dict(os.environ, env), mock.patch("sys.stdin", io.StringIO(start + "\n")), contextlib.redirect_stdout(out):
            bootstrap.main(["set", "grc.yonetici", "--password-stdin"])
        self.assertIn("grc.yonetici", out.getvalue())
        self.assertNotIn(start, out.getvalue())                       # parola çıktıya yazılmaz
        cookie, payload = self.login("grc.yonetici", start)
        self.assertTrue(payload["must_change_password"])
        self.assertEqual(self.request("GET", "/api/me", cookie=cookie)[1]["role"], "ADMIN")
        fresh = self.ready("grc.yonetici", start)
        self.assertEqual(self.request("GET", "/api/tdr/suppliers", cookie=fresh)[0], 200)
        # var olan hesap: parola yenilenir, oturumlar kapanır, yeniden değişim zorunlu
        self.assertTrue(bootstrap.run(self.app, "set", "grc.yonetici", start + "-2"))
        self.assertEqual(self.request("GET", "/api/tdr/suppliers", cookie=fresh)[0], 401)
        self.assertTrue(self.login("grc.yonetici", start + "-2")[1]["must_change_password"])
        with self.assertRaises(SystemExit):
            bootstrap.run(self.app, "set", "grc.yonetici", "kisa")
        with self.assertRaises(SystemExit):
            bootstrap.run(self.app, "set", "kötü ad", start)
        with mock.patch.dict(os.environ, env), self.assertRaises(SystemExit):
            bootstrap.main(["set", "grc.yonetici"])                  # --password-stdin zorunlu
        with self.app.database.connect() as db:
            events = db.execute("SELECT changes_json FROM tdr_audit_log WHERE method='BOOTSTRAP'").fetchall()
        self.assertTrue(events and all(start not in e["changes_json"] for e in events))

    def test_anonim_istekler(self):
        self.assertEqual(self.request("GET", "/api/tdr/suppliers")[0], 401)
        self.assertEqual(self.request("GET", "/api/health")[0], 401)
        status, reply = self.request("GET", "/")
        self.assertEqual((status, reply.headers["Location"]), (303, "/login"))
        status, reply = self.request("GET", "/login")
        self.assertEqual(status, 200)
        self.assertIn('type="password"', reply.payload.content)
        self.assertEqual(self.request("GET", "/api/tdr/suppliers", cookie="tedarik_session=uydurma-oturum")[0], 401)

    def test_ilk_giris_parola_degisimi_ve_cerez(self):
        status, _ = self.request("POST", "/api/login", {"username": "tdradmin", "password": "yanlis-parola"})
        self.assertEqual(status, 401)
        cookie, payload = self.login("tdradmin", self.admin_password)
        self.assertTrue(payload["must_change_password"])
        status, reply = self.request("POST", "/api/login", {"username": "tdradmin", "password": self.admin_password})
        header = reply.headers["Set-Cookie"]
        for part in ("tedarik_session=", "HttpOnly", "SameSite=Strict", "Path=/"):
            self.assertIn(part, header)
        self.assertNotIn("ksgrc", header)
        self.assertEqual(self.request("GET", "/api/tdr/suppliers", cookie=cookie)[1],
                         {"error": "Parolanızı değiştirmeniz gerekiyor"})
        self.assertEqual(self.request("GET", "/api/me", cookie=cookie)[1]["role"], "ADMIN")
        self.assertEqual(self.request("GET", "/", cookie=cookie)[1].headers["Location"], "/change-password")
        short = self.request("POST", "/api/change-password", {"current_password": self.admin_password,
                                                              "new_password": "kisa"}, cookie=cookie)
        self.assertEqual(short[0], 400)
        fresh = self.ready("tdradmin", self.admin_password)
        self.assertEqual(self.request("GET", "/api/tdr/suppliers", cookie=cookie)[0], 401)   # eski oturum kapandı
        self.assertEqual(self.request("GET", "/api/tdr/suppliers", cookie=fresh)[0], 200)
        self.assertEqual(self.request("POST", "/api/logout", {}, cookie=fresh)[0], 200)
        self.assertEqual(self.request("GET", "/api/tdr/suppliers", cookie=fresh)[0], 401)

    def test_giris_cikis_ve_degisiklik_izi(self):
        """PLT-AN-01: giriş, başarısız giriş ve çıkış ize yazılır; bilinmeyen kullanıcı adı ize girmez.
        PLT-AN-17: güncelleme izi değişen alanların önceki değerlerini de tutar."""
        self.request("POST", "/api/login", {"username": "tdradmin", "password": "yanlis-parola"})
        self.request("POST", "/api/login", {"username": "Parola-yanlis-alana-yazildi", "password": "x"})
        cookie = self.ready("tdradmin", self.admin_password)
        self.assertEqual(self.request("POST", "/api/tdr/org_units", {"name": "Satın Alma"}, cookie=cookie)[0], 201)
        unit = self.request("GET", "/api/tdr/org_units", cookie=cookie)[1][0]
        self.request("PATCH", f"/api/tdr/org_units/{unit['id']}", {"name": "Satınalma Müdürlüğü",
                                                                    "manager": None}, cookie=cookie)
        self.assertEqual(self.request("POST", "/api/logout", {}, cookie=cookie)[0], 200)
        with self.app.database.connect() as db:
            trail = [dict(r) for r in db.execute(
                "SELECT actor, method, object_id, description, changes_json FROM tdr_audit_log ORDER BY id")]
        events = [(t["method"], t["actor"]) for t in trail if t["method"].startswith(("LOGIN", "LOGOUT"))]
        self.assertEqual(events[:2], [("LOGIN_FAILED", "tdradmin"), ("LOGIN_FAILED", "(bilinmeyen kullanıcı)")])
        self.assertIn(("LOGIN", "tdradmin"), events)
        self.assertEqual(events[-1], ("LOGOUT", "tdradmin"))
        self.assertNotIn("Parola-yanlis-alana-yazildi", json.dumps(trail, ensure_ascii=False))
        self.assertIn("10.0.0.1", next(t for t in trail if t["method"] == "LOGIN")["description"])
        update = next(t for t in trail if t["method"] == "UPDATE" and t["object_id"] == str(unit["id"]))
        changes = json.loads(update["changes_json"])
        self.assertEqual(changes["önceki"], {"name": "Satın Alma"})        # değişmeyen alan "önceki"de yok
        self.assertEqual(changes["yeni"]["name"], "Satınalma Müdürlüğü")

    def test_giris_hiz_siniri(self):
        for _ in range(8):
            self.assertEqual(self.request("POST", "/api/login", {"username": "tdradmin", "password": "x"})[0], 401)
        self.assertEqual(self.request("POST", "/api/login", {"username": "tdradmin",
                                                             "password": self.admin_password})[0], 429)
        self.login("tdradmin", self.admin_password, client="10.0.0.2")    # başka adres etkilenmez

    def test_vekil_arkasinda_istemci_adresi(self):
        from tedarik.http import client_ip
        from tedarik.config import Config
        headers = {"X-Forwarded-For": "198.51.100.7, 203.0.113.9"}
        self.assertEqual(client_ip(Config(self.env()), "172.18.0.3", headers), "172.18.0.3")       # varsayılan: güvenme
        trusted = Config(self.env(TEDARIK_TRUST_PROXY="1"))
        self.assertEqual(client_ip(trusted, "172.18.0.3", headers), "203.0.113.9")               # vekilin eklediği
        self.assertEqual(client_ip(trusted, "172.18.0.3", {}), "172.18.0.3")

    def test_koken_denetimi_oturumda_zorunlu(self):
        cookie = self.ready("tdradmin", self.admin_password)
        body = {"name": "Bilgi Teknolojileri"}
        self.assertEqual(self.request("POST", "/api/tdr/org_units", body, cookie=cookie, origin="http://kotu.test")[0],
                         403)
        self.assertEqual(self.request("POST", "/api/tdr/org_units", body, cookie=cookie, origin="")[0], 403)
        self.assertEqual(self.request("POST", "/api/tdr/org_units", body, cookie=cookie)[0], 201)
        self.assertEqual(self.request("POST", "/api/login", {"username": "x", "password": "y"},
                                      origin="http://kotu.test")[0], 403)

    def test_kullanici_yonetimi_ve_devre_disi_birakma(self):
        admin = self.ready("tdradmin", self.admin_password)
        status, created = self.request("POST", "/api/tdr/users", {"username": "zeynep", "display_name": "Zeynep K.",
                                                                  "role": "VIEWER"}, cookie=admin)
        self.assertEqual(status, 201)
        self.assertTrue(created["must_change_password"])
        self.assertNotIn("temporary_password", json.dumps(self.ok("GET", "/audit_log", app=self.make())))
        keyed = {"username": "ayse", "role": "VIEWER", "idempotency_key": "kullanici-ayse-01"}
        first = self.request("POST", "/api/tdr/users", keyed, cookie=admin)[1]
        status, replay = self.request("POST", "/api/tdr/users", keyed, cookie=admin)
        self.assertEqual((status, replay["id"], replay["replayed"], replay["secrets_withheld"]),
                         (200, first["id"], True, True))
        self.assertNotIn("temporary_password", replay)                   # geçici parola önbellekte tutulmaz
        with self.app.database.connect() as db:
            stored = [dict(r) for r in db.execute("SELECT * FROM tdr_idempotency").fetchall()]
        self.assertNotIn("temporary_password", json.dumps(stored))
        self.assertEqual(self.request("POST", "/api/tdr/users", {"username": "zeynep", "role": "VIEWER"},
                                      cookie=admin)[0], 409)
        self.assertEqual(self.request("POST", "/api/tdr/users", {"username": "a b", "role": "VIEWER"},
                                      cookie=admin)[0], 400)
        viewer = self.ready("zeynep", created["temporary_password"])
        self.assertEqual(self.request("GET", "/api/me", cookie=viewer)[1]["display_name"], "Zeynep K.")
        self.assertEqual(self.request("POST", "/api/tdr/org_units", {"name": "X"}, cookie=viewer)[0], 403)
        self.assertEqual(self.request("GET", "/api/tdr/users", cookie=viewer)[0], 403)
        self.assertEqual(self.request("PATCH", f"/api/tdr/users/{created['id']}", {"is_active": 0},
                                      cookie=admin)[0], 200)
        self.assertEqual(self.request("GET", "/api/tdr/suppliers", cookie=viewer)[0], 401)   # oturum hemen kapanır
        own = self.request("GET", "/api/me", cookie=admin)[1]
        me_id = next(u["id"] for u in self.request("GET", "/api/tdr/users", cookie=admin)[1]
                     if u["username"] == own["username"])
        self.assertEqual(self.request("PATCH", f"/api/tdr/users/{me_id}", {"is_active": 0}, cookie=admin)[0], 400)
        # PLT-AN-09: devre dışı hesaba parola verilmez; yeniden etkinleştirme gerekçe ister ve izde kalır
        self.assertEqual(self.request("POST", f"/api/tdr/users/{created['id']}/reset-password", {},
                                      cookie=admin)[0], 409)
        self.assertEqual(self.request("PATCH", f"/api/tdr/users/{created['id']}", {"is_active": 1},
                                      cookie=admin)[0], 400)
        self.assertEqual(self.request("PATCH", f"/api/tdr/users/{created['id']}",
                                      {"is_active": 1, "reason": "Görev değişikliği sonrası geri döndü"},
                                      cookie=admin)[0], 200)
        with self.app.database.connect() as db:
            trail = db.execute("SELECT changes_json FROM tdr_audit_log WHERE object_type='users' AND object_id=? "
                               "ORDER BY id DESC", (str(created["id"]),)).fetchone()
        self.assertIn("Görev değişikliği", trail["changes_json"])
        # PLT-AN-08: kendi rolünü değiştirme yok; son etkin yönetici düşürülemez
        self.assertEqual(self.request("PATCH", f"/api/tdr/users/{me_id}", {"role": "VIEWER"}, cookie=admin)[0], 400)
        # yönetici geçici parola verir: eski parola ve oturum geçersiz, yeni parolayla ilk girişte değişim zorunlu
        status, reset = self.request("POST", f"/api/tdr/users/{created['id']}/reset-password", {}, cookie=admin)
        self.assertEqual((status, reset["must_change_password"]), (200, True))
        self.assertNotEqual(reset["temporary_password"], created["temporary_password"])
        self.assertEqual(self.request("POST", "/api/login", {"username": "zeynep",
                                                             "password": created["temporary_password"]})[0], 401)
        zeynep = self.ready("zeynep", reset["temporary_password"])
        self.assertNotIn(reset["temporary_password"], json.dumps(self.ok("GET", "/audit_log", app=self.make())))
        self.assertEqual(self.request("POST", f"/api/tdr/users/{me_id}/reset-password", {}, cookie=admin)[0], 400)
        self.assertEqual(self.request("POST", f"/api/tdr/users/{created['id']}/reset-password", {},
                                      cookie=zeynep)[0], 403)

    def test_son_yonetici_ve_ayricalikli_rol_bildirimi(self):
        """PLT-AN-08: ayrıcalıklı rol verilince diğer Yöneticiler haberdar olur; son etkin Yönetici korunur."""
        from types import SimpleNamespace
        from tedarik import crud, login
        admin = self.ready("tdradmin", self.admin_password)
        third = self.request("POST", "/api/tdr/users", {"username": "ucuncu.yonetici", "role": "ADMIN"},
                             cookie=admin)[1]
        with patch("tedarik.notify.enqueue") as sent:
            second = self.request("POST", "/api/tdr/users", {"username": "ikinci.yonetici", "role": "VIEWER"},
                                  cookie=admin)[1]
            sent.assert_not_called()                                 # ayrıcalıksız rol bildirim üretmez
            self.assertEqual(self.request("PATCH", f"/api/tdr/users/{second['id']}", {"role": "SUPPLIER_MANAGER"},
                                          cookie=admin)[0], 200)
        self.assertEqual(sent.call_args.args[1], "user.privileged_role")
        self.assertEqual(sent.call_args.kwargs["users"], ["ucuncu.yonetici"])   # işlemi yapan hariç diğer Yöneticiler
        self.assertIn("ikinci.yonetici", sent.call_args.args[2])
        with self.app.database.connect() as db:
            me = db.execute("SELECT id FROM users WHERE username='tdradmin'").fetchone()["id"]
            stub = SimpleNamespace(db=db)
            login._keep_an_admin(stub, me, {"role": "ADMIN", "is_active": 1})          # başka Yönetici var
            db.execute("UPDATE users SET is_active=0 WHERE id=?", (third["id"],))
            with self.assertRaises(crud.Conflict):
                login._keep_an_admin(stub, me, {"role": "ADMIN", "is_active": 1})
            login._keep_an_admin(stub, me, {"role": "VIEWER", "is_active": 1})         # Yönetici değilse serbest

    def test_tedarik_rolu_olmayan_hesap_giremez(self):
        with self.app.database.connect() as db:     # ortak users tablosunda KS GRC hesabı (K-013)
            identity.provision(db, "grc-only", "yalnizca-grc-parolasi")
        self.assertEqual(self.request("POST", "/api/login", {"username": "grc-only",
                                                             "password": "yalnizca-grc-parolasi"})[0], 401)

    def test_makine_anahtari_kullanici_yonetemez(self):
        self.assertEqual(self.app.dispatch("GET", "/api/tdr/users", {"X-API-Key": "k" * 40})[0], 403)


class BirimKapsami(Base):
    def setUp(self):
        super().setUp()
        self.bt, item, self.supplier, self.engagement = self.base_data()
        self.ops = self.ok("POST", "/org_units", {"name": "Operasyon"})["id"]
        self.other_supplier = self.ok("POST", "/suppliers", {"name": "Diğer Ltd."})["id"]
        self.ops_engagement = self.ok("POST", "/engagements", {
            "supplier_id": self.other_supplier, "catalog_item_id": item, "org_unit_id": self.ops})["id"]
        self.sla_ops = self.ok("POST", "/sla_definitions", {"engagement_id": self.ops_engagement, "name": "Erişilebilirlik", "target_value": 99})["id"]
        self.bt_user = self.make(role="UNIT_USER", user="can", units=str(self.bt))

    def test_kendi_biriminin_kaydina_yazar(self):
        u = self.bt_user
        self.assertEqual(self.call("PATCH", f"/engagements/{self.engagement}", {"business_owner": "can"}, app=u)[0], 200)
        denied = self.call("PATCH", f"/engagements/{self.ops_engagement}", {"business_owner": "can"}, app=u)
        self.assertEqual(denied, (403, {"error": "Yalnızca kendi biriminizin kayıtlarını değiştirebilirsiniz"}))
        moved = self.call("PATCH", f"/engagements/{self.engagement}", {"org_unit_id": self.ops}, app=u)
        self.assertEqual(moved[0], 403)                                     # kaydı başka birime taşıyamaz
        self.assertEqual(self.call("GET", f"/engagements/{self.ops_engagement}", app=u)[0], 200)   # okuma açık

    def test_bagli_kayitlar_ust_kayittan_kapsam_alir(self):
        u = self.bt_user
        event = {"event_type": "incident", "description": "Kesinti", "occurred_at": "2026-11-01"}
        self.assertEqual(self.call("POST", "/performance_events", {**event, "supplier_id": self.supplier}, app=u)[0],
                         201)
        self.assertEqual(self.call("POST", "/performance_events", {**event, "supplier_id": self.other_supplier},
                                   app=u)[0], 403)
        self.assertEqual(self.call("POST", "/sla_measurements", {"sla_id": self.sla_ops, "period_start": "2026-10-01",
                                                                 "actual_value": 99.5}, app=u)[0], 403)
        risk = {"title": "Bağımlılık", "category": "exit", "owner": "can", "appetite": 9}
        self.assertEqual(self.call("POST", "/supplier_risks", {**risk, "supplier_id": self.supplier,
                                                               "engagement_id": self.engagement}, app=u)[0], 201)
        self.assertEqual(self.call("POST", "/supplier_risks", {**risk, "supplier_id": self.other_supplier}, app=u)[0], 403)
        other_risk = self.ok("POST", "/supplier_risks", {**risk, "supplier_id": self.other_supplier,
                                                         "review_date": "2099-01-01", "cause": "a",
                                                         "risk_event": "b", "consequence": "c"})["id"]
        self.assertEqual(self.call("POST", f"/supplier_risks/{other_risk}/assessments", {"rationale": "x"},
                                   app=u)[0], 403)
        self.assertEqual(self.call("PATCH", f"/supplier_risks/{other_risk}", {"title": "x"}, app=u)[0], 403)
        self.assertEqual(self.call("POST", f"/engagements/{self.ops_engagement}/users",
                                   {"org_unit_ids": [self.bt]}, app=u)[0], 403)

    def test_birimi_olmayan_birim_kullanicisi_yazamaz(self):
        nobody = self.make(role="UNIT_USER", user="ali")
        self.assertEqual(self.call("PATCH", f"/engagements/{self.engagement}", {"business_owner": "ali"},
                                   app=nobody)[0], 403)
        manager = self.make(role="SUPPLIER_MANAGER", user="zeynep")      # kapsam yalnızca Birim Kullanıcısına
        self.assertEqual(self.call("PATCH", f"/engagements/{self.ops_engagement}", {"business_owner": "z"},
                                   app=manager)[0], 200)

    def test_mcp_anahtari_kapsamdan_etkilenmez(self):
        status, _ = self.app.dispatch("POST", "/api/tdr/sla_measurements", {"X-API-Key": "k" * 40}, json.dumps(
            {"sla_id": self.sla_ops, "period_start": "2026-10-01", "actual_value": 99.5, "source": "mcp"}).encode())
        self.assertEqual(status, 201)


TENANT = "10000000-0000-4000-8000-000000000001"
CLIENT = "20000000-0000-4000-8000-000000000002"
OID = "30000000-0000-4000-8000-000000000003"
HOST = "tedarik.example.test"
ORIGIN = "https://" + HOST


class EntraOpener:
    """Entra uç noktaları için sahte açıcı (ağa çıkılmaz)."""

    def __init__(self, token_status=200):
        self.token_status, self.calls = token_status, []

    def open(self, request, timeout=None):
        url = request.full_url
        self.calls.append(url)
        if url.endswith("openid-configuration"):
            body = {"issuer": f"https://login.microsoftonline.com/{TENANT}/v2.0",
                    "authorization_endpoint": f"https://login.microsoftonline.com/{TENANT}/oauth2/v2.0/authorize",
                    "token_endpoint": f"https://login.microsoftonline.com/{TENANT}/oauth2/v2.0/token",
                    "jwks_uri": f"https://login.microsoftonline.com/{TENANT}/discovery/v2.0/keys"}
        elif url.endswith("/keys"):
            body = {"keys": [{"kty": "RSA", "kid": "k1"}]}
        elif self.token_status != 200:
            raise urllib.error.HTTPError(url, 401, "x", {}, io.BytesIO(json.dumps(
                {"error": "invalid_client", "error_codes": [7000215]}).encode()))
        else:
            self.assertIn(b"grant_type=client_credentials", request.data)
            body = {"access_token": "sentetik"}
        return io.BytesIO(json.dumps(body).encode())

    def assertIn(self, a, b):
        assert a in b


@unittest.skipUnless(importlib.util.find_spec("jwt"), "Entra paketleri kurulu değil (requirements.txt)")
class EntraOturumu(Base):
    @classmethod
    def setUpClass(cls):
        import jwt
        from cryptography.hazmat.primitives.asymmetric import rsa
        cls.jwt = jwt
        cls.private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.public = jwt.algorithms.RSAAlgorithm.to_jwk(cls.private.public_key(), as_dict=True)
        cls.public.update(kid="fixture-key", use="sig")

    def setUp(self):
        super().setUp()
        self.app = self.make(TEDARIK_AUTH_MODE="entra", TEDARIK_COOKIE_SECURE="1", TEDARIK_ENTRA_TENANT_ID=TENANT,
                             TEDARIK_ENTRA_CLIENT_ID=CLIENT, TEDARIK_ENTRA_CLIENT_SECRET="synthetic-client-secret-only",
                             TEDARIK_ENTRA_REDIRECT_URI=ORIGIN + "/auth/entra/callback",
                             TEDARIK_ENTRA_AUTH_CONTEXT="c7")
        self.provider = self.app.auth.entra
        signing = patch.object(self.provider.jwks, "fetch_data", return_value={"keys": [self.public]})
        signing.start()
        self.addCleanup(signing.stop)

    def token(self, nonce, **overrides):
        now = int(time.time())
        claims = dict(iss=self.provider.config.issuer, aud=CLIENT, sub="user", ver="2.0", oid=OID, tid=TENANT,
                      nonce=nonce, iat=now, nbf=now - 1, exp=now + 5000, roles=["KS.TDR.SupplierManager"],
                      acrs=["c7"], name="Kurumsal Kullanıcı")
        claims.update(overrides)
        claims = {k: v for k, v in claims.items() if v is not None}          # None: talep belirteçte yok
        return self.jwt.encode(claims, self.private, algorithm="RS256", headers={"kid": "fixture-key"})

    def request(self, method, path, body=None, cookie="", host=HOST, origin=ORIGIN):
        headers = {"Host": host, "Origin": origin, "Content-Type": "application/json"}
        if cookie:
            headers["Cookie"] = cookie
        return self.app.dispatch(method, path, headers, json.dumps(body).encode() if body is not None else b"")

    def sign_in(self, expected=200, **claims):
        status, reply = self.request("GET", "/auth/entra/start")
        self.assertEqual(status, 303)
        destination = reply.headers["Location"]
        self.assertEqual(urlsplit(destination).netloc, "login.microsoftonline.com")
        flow = cookie_of(reply)
        self.assertTrue(flow.startswith("__Host-tdr_flow="))
        params = parse_qs(urlsplit(destination).query)
        query = urlencode({"state": params["state"][0], "code": "sentetik-yetki-kodu"})
        with patch.object(self.provider, "exchange", return_value=self.token(params["nonce"][0], **claims)):
            status, reply = self.request("GET", "/auth/entra/callback?" + query, cookie=flow)
        self.assertEqual(status, expected)
        return cookie_of(reply) if expected == 200 else None

    def test_mfa_baglami_ve_belirtec_dogrulamasi(self):
        """MFA, Koşullu Erişim kimlik doğrulama bağlamıyla (acrs) zorunludur; sahte veya bozuk belirteç kabul edilmez."""
        from cryptography.hazmat.primitives.asymmetric import rsa
        now = int(time.time())
        self.sign_in(403, acrs=None)                                   # bağlam talebi hiç yok (MFA yapılmadı)
        self.sign_in(403, acrs=[])
        self.sign_in(403, tid="11111111-1111-1111-1111-111111111111")  # başka kiracı
        self.sign_in(403, aud="22222222-2222-2222-2222-222222222222")  # başka uygulama
        self.sign_in(403, exp=now - 60)                                # süresi dolmuş
        self.sign_in(403, iss="https://login.microsoftonline.com/common/v2.0")
        self.sign_in(403, ver="1.0")
        other = rsa.generate_private_key(public_exponent=65537, key_size=2048)       # başka anahtarla imzalı
        status, reply = self.request("GET", "/auth/entra/start")
        params = parse_qs(urlsplit(reply.headers["Location"]).query)
        self.assertIn('"acrs"', params["claims"][0])                    # bağlam her girişte istenir
        self.assertEqual(params["code_challenge_method"], ["S256"])
        forged = self.jwt.encode({"iss": self.provider.config.issuer, "aud": CLIENT, "sub": "u", "ver": "2.0", "oid": OID,
                                  "tid": TENANT, "nonce": params["nonce"][0], "iat": now, "nbf": now, "exp": now + 600,
                                  "roles": ["KS.TDR.Admin"], "acrs": ["c7"]}, other, algorithm="RS256",
                                 headers={"kid": "fixture-key"})
        with patch.object(self.provider, "exchange", return_value=forged):
            status, _ = self.request("GET", "/auth/entra/callback?" + urlencode({"state": params["state"][0], "code": "x"}),
                                     cookie=cookie_of(reply))
        self.assertEqual(status, 403)
        self.assertIsNotNone(self.sign_in())                            # doğru belirteç hâlâ geçer

    def test_on_denetim_araci(self):
        from tedarik.config import Config
        from tedarik.entra_check import check
        import io
        import urllib.error

        config = Config(self.env(TEDARIK_AUTH_MODE="entra", TEDARIK_COOKIE_SECURE="1", TEDARIK_ENTRA_TENANT_ID=TENANT,
                                 TEDARIK_ENTRA_CLIENT_ID=CLIENT, TEDARIK_ENTRA_CLIENT_SECRET="synthetic-client-secret-only",
                                 TEDARIK_ENTRA_REDIRECT_URI=ORIGIN + "/auth/entra/callback", TEDARIK_ENTRA_AUTH_CONTEXT="c7"))
        good = check(config, EntraOpener())
        self.assertFalse([r for r in good if r[0] == "fail"], good)
        self.assertTrue(any("acrs" in r[2] for r in good if r[0] == "info"))
        bad = check(config, EntraOpener(token_status=401))
        self.assertIn(("fail", "İstemci kimlik bilgisi", "istemci sırrı geçersiz"), bad)
        self.assertEqual(check(Config(self.env(TEDARIK_AUTH_MODE="local")), EntraOpener())[0][0], "fail")

    def test_eposta_dogrulanmis_belirtecten_bos_alana_yazilir(self):
        """K-062 (PLT-AN-27): e-posta boşsa belirteçteki adres yazılır; doluysa veya adres başka hesapta ise yazılmaz."""
        def email():
            with self.app.database.connect() as db:
                return db.execute("SELECT email FROM users WHERE username LIKE 'entra:%'").fetchone()["email"]
        self.sign_in(email=None, preferred_username="kullanici-adi-eposta-degil")
        self.assertIsNone(email())
        self.sign_in(email=None, preferred_username="Kurumsal.Kullanici@Ornek.test")
        self.assertEqual(email(), "kurumsal.kullanici@ornek.test")
        self.sign_in(email="baska.adres@ornek.test")                     # dolu alanın üzerine yazılmaz
        self.assertEqual(email(), "kurumsal.kullanici@ornek.test")
        with self.app.database.connect() as db:
            log = db.execute("SELECT description FROM tdr_audit_log WHERE object_type='users' AND method='UPDATE'").fetchall()
        self.assertEqual([r["description"] for r in log], ["E-posta Entra ID kimlik belirtecinden alındı"])

    def test_rol_eslemesi_ve_reddedilen_roller(self):
        manager = self.sign_in()
        self.assertTrue(manager.startswith("__Host-tdr_session="))
        me = self.request("GET", "/api/me", cookie=manager)[1]
        self.assertEqual((me["role"], me["display_name"]), ("SUPPLIER_MANAGER", "Kurumsal Kullanıcı"))
        self.assertEqual(self.request("POST", "/api/tdr/suppliers", {"name": "A"}, cookie=manager)[0],
                         201)
        self.assertEqual(self.request("GET", "/api/tdr/users", cookie=manager)[0], 403)
        self.sign_in(403, roles=["KS.GRC.Admin"])          # KS GRC rolü tedarikte yetki vermez
        self.sign_in(403, acrs=["c1"])                     # MFA bağlamı eksik
        admin = self.sign_in(roles=["KS.TDR.Viewer", "KS.TDR.Admin"])   # en yetkili rol seçilir
        self.assertEqual(self.request("GET", "/api/me", cookie=admin)[1]["role"], "ADMIN")
        self.assertEqual(self.request("GET", "/api/me", cookie=manager)[0], 401)   # rol değişince eski oturum düşer

    def test_kurumsal_modda_yerel_yollar_kapali(self):
        self.assertEqual(self.request("POST", "/api/login", {"username": "a", "password": "b"})[0], 403)
        admin = self.sign_in(roles=["KS.TDR.Admin"])
        self.assertEqual(self.request("POST", "/api/change-password", {"current_password": "a", "new_password": "b"},
                                      cookie=admin)[0], 403)
        self.assertEqual(self.request("POST", "/api/tdr/users", {"username": "yerel", "role": "ADMIN"},
                                      cookie=admin)[0], 403)
        self.assertEqual(self.request("GET", "/auth/entra/start", host="kotu.example.test")[0], 400)
        self.assertEqual(self.request("POST", "/api/tdr/org_units", {"name": "A"}, cookie=admin,
                                      origin="https://kotu.example.test")[0], 403)
        self.assertEqual(self.request("POST", "/api/tdr/org_units", {"name": "A"}, cookie=admin,
                                      host="kotu.example.test")[0], 403)
        login_page = self.request("GET", "/login")[1].payload.content
        self.assertNotIn('type="password"', login_page)

    def test_birim_atamasi_ve_hesap_kapatma(self):
        admin = self.sign_in(roles=["KS.TDR.Admin"], oid="40000000-0000-4000-8000-000000000004")
        unit_cookie = self.sign_in(roles=["KS.TDR.UnitUser"])
        users = self.request("GET", "/api/tdr/users", cookie=admin)[1]
        unit_user = next(u for u in users if u["username"].endswith(OID))
        self.assertEqual((unit_user["kind"], unit_user["role"]), ("entra", None))
        unit = self.request("POST", "/api/tdr/org_units", {"name": "BT"}, cookie=admin)[1]["id"]
        self.assertEqual(self.request("PATCH", f"/api/tdr/users/{unit_user['id']}", {"role": "ADMIN"},
                                      cookie=admin)[0], 403)        # rol Entra'dan gelir
        self.request("PATCH", f"/api/tdr/users/{unit_user['id']}", {"org_unit_ids": [unit]}, cookie=admin)
        self.assertEqual(self.request("GET", "/api/me", cookie=unit_cookie)[1]["units"], [unit])
        self.request("PATCH", f"/api/tdr/users/{unit_user['id']}", {"is_active": 0}, cookie=admin)
        self.assertEqual(self.request("GET", "/api/me", cookie=unit_cookie)[0], 401)
        self.sign_in(403, roles=["KS.TDR.UnitUser"])


if __name__ == "__main__":
    unittest.main()
