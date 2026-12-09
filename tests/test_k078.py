"""K-078: depodan eksiksiz kurulum. Herkese açık döküm hesap olaylarını (giriş, parola, istemci adresi) taşımaz;
dolu kuruluma yükleme hata vermeden atlanır; dökümden kurulan demoya sentetik demo hesapları rolleri ve birimleriyle
açılır. Veri sentetiktir; IP adresi belgeleme aralığındandır (RFC 5737)."""
import contextlib
import io
import json
import os
import secrets
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from test_tedarik import KEY, PG_URL, Base
from tedarik import audit, dataio, demo
from tedarik.config import Config
from tedarik.db import one, rows
from tedarik.http import build

CLIENT = "198.51.100.7"


class DepodanKurulum(Base):
    def setUp(self):
        super().setUp()
        demo.seed(self.app)
        with self.db() as db:
            audit.log(db, audit.actor("ayse.yilmaz", "session"), "LOGIN", "users", 1,
                      description=f"Parola ile giriş ({CLIENT})")
            audit.log(db, audit.actor("yanlis.yazilan.ad", "session"), "LOGIN_FAILED", "users", None,
                      description=f"Başarısız giriş: kullanıcı adı yok ({CLIENT})")

    def target_env(self):
        env = {"TEDARIK_AUTH_MODE": "dev", "TEDARIK_API_KEY": KEY, "TEDARIK_DEV_ROLE": "ADMIN", "TEDARIK_DEV_USER": "dev",
               "TEDARIK_DB": os.path.join(tempfile.mkdtemp(dir=self.tmp.name), "hedef.db")}
        if PG_URL:
            import psycopg
            schema = "t_" + secrets.token_hex(6)
            with psycopg.connect(PG_URL, autocommit=True) as admin:
                admin.execute(f'CREATE SCHEMA "{schema}"')

            def drop():
                with psycopg.connect(PG_URL, autocommit=True) as admin:
                    admin.execute(f'DROP SCHEMA "{schema}" CASCADE')
            self.addCleanup(drop)
            env.update({"TEDARIK_DATABASE_URL": PG_URL, "TEDARIK_DB_SCHEMA": schema})
        return env

    def cli(self, env, *argv):
        out = io.StringIO()
        with mock.patch.dict(os.environ, env), contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            dataio.main(list(argv))
        return out.getvalue()

    def test_herkese_acik_dokum_hesap_olaylarini_tasimaz(self):
        full, public = dataio.dump(self.app), dataio.dump(self.app, public=True)
        self.assertIn(CLIENT, json.dumps(full, ensure_ascii=False))       # kurum içi taşıma dökümü olduğu gibi kalır
        self.assertNotIn(CLIENT, json.dumps(public, ensure_ascii=False))
        self.assertNotIn("yanlis.yazilan.ad", json.dumps(public, ensure_ascii=False))
        log = public["tables"]["audit_log"]
        kind = log["columns"].index("object_type")
        self.assertFalse([r for r in log["rows"] if r[kind] == "users"])
        dropped = sum(1 for r in full["tables"]["audit_log"]["rows"] if r[kind] == "users")
        self.assertGreaterEqual(dropped, 2)
        self.assertEqual(public["dropped"], {"audit_log": dropped})
        self.assertTrue(public["public"])
        self.assertEqual(len(log["rows"]), len(full["tables"]["audit_log"]["rows"]) - dropped)
        for name, table in full["tables"].items():                           # yalnızca hesap olayları çıkar
            if name != "audit_log":
                self.assertEqual(len(public["tables"][name]["rows"]), len(table["rows"]), name)
        self.assertNotIn("users", public["tables"])

    def test_bos_kuruluma_yukleme_ve_demo_hesaplari(self):
        path = os.path.join(self.tmp.name, "demo.json.gz")
        with open(path, "wb") as fh:
            dataio.export(self.app, fh, public=True)
        env = self.target_env()
        self.assertTrue(self.cli(env, "import", "--if-empty", path).startswith("Yüklendi: "))
        self.assertTrue(self.cli(env, "import", "--if-empty", path).startswith("DATA_PRESENT"))   # ikinci kez: atlanır
        target = build(Config(env))
        self.addCleanup(target.close)
        with self.assertRaises(SystemExit):                                   # bayraksız yükleme dolu kurulumu reddeder
            with open(path, "rb") as fh:
                dataio.load(target, dataio.read(fh))
        created = demo.accounts(target)
        self.assertEqual([c[0] for c in created], [u[0] for u in demo.USERS])
        self.assertTrue(all(len(c[3]) >= 16 for c in created))
        with target.database.connect() as db:
            for username, _, role, codes in demo.USERS:
                user = one(db, "SELECT id, must_change_password FROM users WHERE username=?", (username,))
                self.assertTrue(user["must_change_password"])                # geçici parola ilk girişte değişir
                self.assertEqual([r["role"] for r in rows(db, "SELECT role FROM tdr_user_roles WHERE user_id=?",
                                                           (user["id"],))], [role])
                names = {name for code, name, _, _ in demo.UNITS if code in codes}
                got = {r["name"] for r in rows(db, "SELECT u.name FROM tdr_user_units x JOIN tdr_org_units u "
                                                   "ON u.id=x.org_unit_id WHERE x.user_id=?", (user["id"],))}
                self.assertEqual(got, names, username)
            seed = rows(db, "SELECT changes_json FROM tdr_audit_log WHERE method='SEED' AND actor='demo-seed' "
                            "ORDER BY id DESC LIMIT 1")
            self.assertIn("ayse.yilmaz", seed[0]["changes_json"])
        self.assertEqual(demo.accounts(target), [])                          # var olan hesaba dokunulmaz
        self.assertIsNone(demo.seed(target))                                  # döküm eksiksiz: eklenecek bölüm yok

    def test_demo_verisi_olmayan_kurulumda_hesap_acilmaz(self):
        empty = build(Config(self.target_env()))
        self.addCleanup(empty.close)
        with self.assertRaises(SystemExit):
            demo.accounts(empty)
        with self.assertRaises(SystemExit):                                   # kurumsal girişte yerel hesap açılmaz
            demo.accounts(SimpleNamespace(config=SimpleNamespace(auth_mode="entra")))
        for argv in (["export", "--if-empty", "-"], ["import", "--public", "x"], ["import", "-", "fazla"]):
            with self.assertRaises(SystemExit):
                dataio.main(argv)


if __name__ == "__main__":
    unittest.main()
