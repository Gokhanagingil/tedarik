"""Uçtan uca davranış testleri. Soket açılmaz; App.dispatch doğrudan çağrılır. Veri sentetiktir.

Varsayılan motor SQLite'tır. `TEDARIK_TEST_DATABASE_URL=postgresql://...` verilirse aynı testler
PostgreSQL'de, her test için ayrı ve sonra silinen bir şemada çalışır (K-011).
"""
import base64
import json
import re
import os
import secrets
import tempfile
import unittest

from tedarik.auth import Principal
from tedarik.config import Config
from tedarik.crud import Forbidden
from tedarik.db import one
from tedarik.http import build

KEY = "k" * 40
PG_URL = os.environ.get("TEDARIK_TEST_DATABASE_URL", "")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, "test.db")
        self.schema = ""
        if PG_URL:
            import psycopg
            self.schema = "t_" + secrets.token_hex(6)
            with psycopg.connect(PG_URL, autocommit=True) as admin:
                admin.execute(f'CREATE SCHEMA "{self.schema}"')

            def drop():
                with psycopg.connect(PG_URL, autocommit=True) as admin:
                    admin.execute(f'DROP SCHEMA "{self.schema}" CASCADE')
            self.addCleanup(drop)
        self.app = self.make()

    def env(self, **extra):
        env = {"TEDARIK_DB": self.path, "TEDARIK_AUTH_MODE": "dev", "TEDARIK_API_KEY": KEY}
        if PG_URL:
            env.update({"TEDARIK_DATABASE_URL": PG_URL, "TEDARIK_DB_SCHEMA": self.schema})
        env.update(extra)
        return env

    def make(self, role="ADMIN", user="dev", modules=None, units="", **env):
        extra = {"TEDARIK_DEV_ROLE": role, "TEDARIK_DEV_USER": user, "TEDARIK_DEV_UNITS": units, **env}
        if modules:
            extra["TEDARIK_MODULES"] = modules
        app = build(Config(self.env(**extra)))
        self.addCleanup(app.close)
        return app

    def db(self):
        return self.app.database.connect()

    def call(self, method, path, body=None, app=None, headers=None):
        raw = json.dumps(body).encode() if body is not None else b""
        return (app or self.app).dispatch(method, "/api/tdr" + path, headers or {}, raw)

    def ok(self, method, path, body=None, **kw):
        status, payload = self.call(method, path, body, **kw)
        self.assertLess(status, 300, payload)
        return payload

    def base_data(self):
        """Bir birim, bir hizmet, bir tedarikçi ve bir angajman."""
        unit = self.ok("POST", "/org_units", {"name": "Bilgi Teknolojileri"})["id"]
        item = self.ok("POST", "/catalog_items", {"name": "Veri Merkezi Barındırma"})["id"]
        supplier = self.ok("POST", "/suppliers", {"name": "Örnek Bilişim A.Ş.",
                                                  "tax_id": "1234567890", "tier": "critical"})["id"]
        engagement = self.ok("POST", "/engagements", {
            "supplier_id": supplier, "catalog_item_id": item, "org_unit_id": unit,
            "business_owner": "ayse"})["id"]
        return unit, item, supplier, engagement


class Guvenlik(Base):
    def test_anonim_erisim_acilmaz(self):
        with self.assertRaises(ValueError):
            Config({"TEDARIK_DB": self.path})
        with self.assertRaises(ValueError):
            Config({"TEDARIK_DB": self.path, "TEDARIK_AUTH_MODE": "dev", "TEDARIK_HOST": "0.0.0.0"})
        with self.assertRaises((ValueError, RuntimeError)):   # eksik ayar veya paketle Entra modu açılmaz
            build(Config(self.env(TEDARIK_AUTH_MODE="entra")))

    def test_roller(self):
        self.base_data()
        viewer = self.make(role="VIEWER")
        self.assertEqual(self.call("GET", "/suppliers", app=viewer)[0], 200)
        self.assertEqual(self.call("POST", "/suppliers", {"name": "X"}, app=viewer)[0], 403)
        self.assertEqual(self.call("GET", "/audit_log", app=viewer)[0], 403)
        unit_user = self.make(role="UNIT_USER", units="1")
        self.assertEqual(self.call("POST", "/suppliers", {"name": "X"}, app=unit_user)[0], 403)
        self.assertEqual(self.call("PATCH", "/engagements/1", {"business_owner": "can"}, app=unit_user)[0], 200)

    def test_mcp_anahtari_en_az_yetki(self):
        _, _, _, engagement = self.base_data()
        sla = self.ok("POST", "/sla_definitions", {"engagement_id": engagement, "name": "Erişilebilirlik",
                                                   "target_value": 99.5})["id"]
        mcp = {"X-API-Key": KEY}
        self.assertEqual(self.call("GET", "/suppliers", headers=mcp)[0], 200)
        self.assertEqual(self.call("POST", "/suppliers", {"name": "X"}, headers=mcp)[0], 403)
        self.assertEqual(self.call("GET", "/export/suppliers", headers=mcp)[0], 403)
        body = {"sla_id": sla, "period_start": "2026-10-01", "actual_value": 99.9}
        self.assertEqual(self.call("POST", "/sla_measurements", body, headers=mcp)[0], 403)   # source=mcp yok
        self.assertEqual(self.call("POST", "/sla_measurements", {**body, "source": "mcp"}, headers=mcp)[0], 201)
        self.assertEqual(self.call("GET", "/suppliers", headers={"X-API-Key": "yanlis"})[0], 401)
        self.assertEqual(self.call("GET", "/schedule", headers=mcp)[0], 200)        # KS GRC kanıt kaynağı
        for path in ("/users", "/audit_log", "/survey_templates", "/export"):
            self.assertEqual(self.call("GET", path, headers=mcp)[0], 403, path)

    def test_farkli_kokenden_degisiklik_reddedilir(self):
        headers = {"Origin": "http://kotu.example", "Host": "127.0.0.1:8090"}
        self.assertEqual(self.call("POST", "/org_units", {"name": "A"}, headers=headers)[0], 403)

    def test_tekrar_korumasi(self):
        body = {"name": "A", "idempotency_key": "istek-0001"}
        first = self.call("POST", "/org_units", body)
        again = self.call("POST", "/org_units", dict(body))
        self.assertEqual((first[0], again[0]), (201, 200))
        self.assertTrue(again[1]["replayed"])
        self.assertEqual(again[1]["id"], first[1]["id"])
        changed = self.call("POST", "/org_units", {"name": "B", "idempotency_key": "istek-0001"})
        self.assertEqual(changed[0], 409)
        for bad in ("kisa", "bosluk içeren anahtar", "x" * 161):
            self.assertEqual(self.call("POST", "/org_units", {"name": "C", "idempotency_key": bad})[0], 400)

    def test_tekrar_korumasi_kullaniciya_bagli_ve_sureli(self):
        body = {"name": "Kimliğe bağlı", "idempotency_key": "istek-kimlik-01"}
        first = self.call("POST", "/org_units", body)
        other = self.make(user="baska")                         # anahtarı ve gövdeyi bilen başka kimlik
        self.assertEqual(self.call("POST", "/org_units", dict(body), app=other)[0], 409)
        with self.db() as db:                                  # süresi dolmuş kayıt silinir, istek yeniden işlenir
            db.execute("UPDATE tdr_idempotency SET created_at='2020-01-01T00:00:00+00:00' WHERE idem_key=?",
                       ("istek-kimlik-01",))
        status, again = self.call("POST", "/org_units", {**body, "name": "Kimliğe bağlı 2"})
        self.assertEqual(status, 201)
        self.assertNotEqual(again["id"], first[1]["id"])

    def test_tekrar_korumasi_eski_kurulumdan_gecis(self):
        """Göç 7: eski kurulumdaki değişmezlik tetikleyicisi kalkar, kimliğe bağlı olmayan eski kayıtlar silinir."""
        from tedarik import migrate
        with self.db() as db:
            for statement in migrate._immutable_ddl(db.dialect, "tdr_idempotency"):
                db.execute(statement)
            db.execute("INSERT INTO tdr_idempotency (idem_key, route, body_hash, response_json, created_at) "
                       "VALUES (?,?,?,?,?)", ("eski-anahtar-01", "/api/tdr/users", "x", '{"temporary_password": "y"}',
                                              "2026-01-01T00:00:00+00:00"))
            db.execute("DELETE FROM tdr_schema_migrations WHERE version=7")
            db.execute("DELETE FROM tdr_schema_state")
        self.make()                                             # açılışta göç çalışır
        with self.db() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) AS n FROM tdr_idempotency").fetchone()["n"], 0)
        self.ok("POST", "/org_units", {"name": "Göç sonrası", "idempotency_key": "gocten-sonra-01"})
        with self.db() as db:                                   # süresi dolan satır silinebilir (tetikleyici yok)
            db.execute("UPDATE tdr_idempotency SET created_at='2020-01-01T00:00:00+00:00'")
        self.ok("POST", "/org_units", {"name": "Göç sonrası 2", "idempotency_key": "gocten-sonra-02"})
        with self.db() as db:
            self.assertEqual([r["idem_key"] for r in db.execute("SELECT idem_key FROM tdr_idempotency")], ["gocten-sonra-02"])

    def test_eszamanli_tekrarlar_tek_kayit_uretir(self):
        from concurrent.futures import ThreadPoolExecutor
        body = {"name": "Paralel", "idempotency_key": "paralel-0001"}
        with ThreadPoolExecutor(8) as pool:
            results = list(pool.map(lambda _: self.call("POST", "/org_units", dict(body)), range(8)))
        self.assertEqual(sorted(r[0] for r in results), [200] * 7 + [201])
        self.assertEqual(len({r[1]["id"] for r in results}), 1)

    def test_saglik_kimlik_ister_ve_hata_ayrintisi_sizdirilmaz(self):
        self.assertEqual(self.app.dispatch("GET", "/api/health", {"X-API-Key": "yanlis"})[0], 401)
        self.assertEqual(self.app.dispatch("GET", "/api/health", {"X-API-Key": KEY})[0], 200)

        def broken(c):
            c.db.execute("SELECT * FROM olmayan_tablo")
        self.app.route("GET", "/api/tdr/bozuk", broken)
        with self.assertLogs("tedarik", "ERROR"):
            status, payload = self.call("GET", "/bozuk")
        self.assertEqual((status, payload), (500, {"error": "Beklenmeyen işlem hatası"}))

    def test_birden_fazla_origin_reddedilir(self):
        from email.message import Message
        headers = Message()
        headers["Host"] = "127.0.0.1:8090"
        headers["Origin"] = "http://127.0.0.1:8090"
        self.assertEqual(self.call("POST", "/org_units", {"name": "A"}, headers=headers)[0], 201)
        headers["Origin"] = "http://127.0.0.1:8090"
        self.assertEqual(self.call("POST", "/org_units", {"name": "B"}, headers=headers)[0], 403)

    def test_denetim_izi_ks_grc_alanlari(self):
        self.ok("POST", "/org_units", {"name": "A"})
        entry = self.ok("GET", "/audit_log")[0]
        self.assertEqual({k: entry[k] for k in ("actor", "method", "object_type", "object_id")},
                         {"actor": "dev", "method": "CREATE", "object_type": "org_units", "object_id": "1"})
        self.assertTrue(entry["occurred_at"].endswith("+00:00"))
        self.ok("POST", "/import/suppliers", {"source_system": "sap", "filename": "a.csv", "dry_run": True,
                                              "content_base64": base64.b64encode(b"name\r\nA\r\n").decode()})
        self.assertNotIn("QQ", json.dumps(self.ok("GET", "/audit_log")))


class Veritabani(Base):
    def test_motor_secimi_ve_yerel_tipler(self):
        self.assertEqual(self.app.database.dialect, "postgres" if PG_URL else "sqlite")
        if not PG_URL:
            return
        with self.db() as db:
            types = {(r["table_name"], r["column_name"]): r["data_type"] for r in db.execute(
                "SELECT table_name, column_name, data_type FROM information_schema.columns "
                "WHERE table_schema = current_schema()").fetchall()}
        self.assertEqual(types[("tdr_engagements", "start_date")], "date")
        self.assertEqual(types[("tdr_suppliers", "created_at")], "timestamp with time zone")
        self.assertEqual(types[("tdr_sla_definitions", "target_value")], "double precision")
        self.assertEqual(types[("users", "username")], "text")          # KS GRC ile ortak kimlik tablosu
        self.assertEqual(types[("tdr_suppliers", "id")], "bigint")

    def test_tarih_ve_zaman_dogrulanir_ve_utc_ye_cevrilir(self):
        unit, item, supplier, engagement = self.base_data()
        body = {"supplier_id": supplier, "catalog_item_id": item, "org_unit_id": unit}
        for bad in ("2026-13-01", "13.11.2026", "2026-2-1", 20261113):
            self.assertEqual(self.call("POST", "/engagements", {**body, "start_date": bad})[0], 400, bad)
        self.ok("POST", "/engagements", {**body, "start_date": "2026-11-13"})
        event = {"supplier_id": supplier, "event_type": "incident", "description": "Kesinti"}
        self.assertEqual(self.call("POST", "/performance_events", {**event, "occurred_at": "2026-11-13T12:00"})[0], 400)
        made = self.ok("POST", "/performance_events", {**event, "occurred_at": "2026-11-13T12:00:00+03:00"})
        self.assertEqual(self.ok("GET", f"/performance_events/{made['id']}")["occurred_at"], "2026-11-13T09:00:00+00:00")
        self.assertEqual(self.call("POST", "/suppliers", {"code": "S-9", "name": "Kod veren"}),
                         (400, {"error": "Bu alanlar sunucu tarafından yazılır: code"}))      # K-017
        self.assertEqual(self.call("GET", "/suppliers?limit=x")[0], 400)

    def test_turkce_arama_iki_motorda_ayni(self):
        self.ok("POST", "/suppliers", {"name": "Örnek Bilişim A.Ş."})
        self.ok("POST", "/suppliers", {"name": "İZMİR ÇÖZÜM LTD"})
        self.ok("POST", "/suppliers", {"name": "Yüzde%50 Ticaret"})
        for query, expected in (("örnek", ["Örnek Bilişim A.Ş."]), ("ÖRNEK", ["Örnek Bilişim A.Ş."]),
                                ("ornek bilisim", ["Örnek Bilişim A.Ş."]), ("izmir", ["İZMİR ÇÖZÜM LTD"]),
                                ("çözüm", ["İZMİR ÇÖZÜM LTD"]), ("%", ["Yüzde%50 Ticaret"]), ("_", [])):
            from urllib.parse import quote
            found = [r["name"] for r in self.ok("GET", "/suppliers?q=" + quote(query))]
            self.assertEqual(found, expected, query)

    def test_degismez_tablolar_veritabaninda_korunur(self):
        from tedarik.db import IntegrityError
        self.ok("POST", "/org_units", {"name": "A"})
        for sql in ("UPDATE tdr_audit_log SET actor='baskasi'", "DELETE FROM tdr_audit_log"):
            with self.assertRaises(IntegrityError):
                with self.db() as db:
                    db.execute(sql)
        self.assertEqual(self.ok("GET", "/audit_log")[0]["actor"], "dev")

    def test_sema_evrimi(self):
        from tedarik import migrate
        from tedarik.schema import RESOURCES
        suppliers = RESOURCES["suppliers"]
        migrate.sync(self.app.database, self.app.config.modules)          # tekrar çalıştırmak zararsız
        self.ok("POST", "/suppliers", {"name": "Önce"})
        original = dict(suppliers.fields), dict(suppliers.columns)
        self.addCleanup(lambda: (suppliers.fields.clear(), suppliers.fields.update(original[0]),
                                 suppliers.columns.clear(), suppliers.columns.update(original[1])))
        from tedarik.schema import Field
        suppliers.fields["duns"] = "TEXT"
        suppliers.columns["duns"] = Field("duns", "TEXT")
        migrate.sync(self.app.database, self.app.config.modules)
        self.ok("PATCH", "/suppliers/1", {"duns": "123456789"})
        suppliers.fields["zorunlu"] = "TEXT NOT NULL"
        suppliers.columns["zorunlu"] = Field("zorunlu", "TEXT NOT NULL")
        with self.assertRaises(RuntimeError):
            migrate.sync(self.app.database, self.app.config.modules)

    def test_guncel_sema_acilista_ddl_calistirmaz(self):
        """Zamanlanmış işler her çalışmada uygulamayı açar. Şema güncelken eşitleme yalnızca okur; PostgreSQL'de
        dizin/tetikleyici komutları tabloları kilitleyip uzun bir yazma işlemiyle kilitlenmeye yol açardı."""
        from contextlib import contextmanager
        from tedarik import migrate
        database, modules = self.app.database, self.app.config.modules
        real = database.connect

        def run():
            seen = []

            @contextmanager
            def spy():
                with real() as db:
                    original = db.execute
                    db.execute = lambda sql, *a, **k: (seen.append(sql.split()[0].upper()), original(sql, *a, **k))[1]
                    lock = db.lock
                    db.lock = lambda name: (seen.append("LOCK"), lock(name))[1]
                    yield db
            database.connect = spy
            try:
                migrate.sync(database, modules)
            finally:
                del database.connect
            return seen
        self.assertFalse({"CREATE", "ALTER", "LOCK"} & set(run()))           # açılışta kurulan şema güncel
        with self.db() as db:
            db.execute("UPDATE tdr_schema_state SET fingerprint='eski'")      # ör. yeni sürüm: alan veya göç eklendi
        self.assertTrue({"CREATE", "LOCK"} <= set(run()))
        self.assertFalse({"CREATE", "ALTER", "LOCK"} & set(run()))
        with self.db() as db:
            stored = db.execute("SELECT modules, fingerprint FROM tdr_schema_state").fetchall()
        self.assertEqual([(r["modules"], r["fingerprint"]) for r in stored],
                         [(",".join(sorted(set(modules))), migrate.fingerprint(database.dialect, migrate._ordered(
                             [r for r in migrate.RESOURCES.values() if r.module in modules])))])

    def test_sayisal_ozetler_iki_motorda_ayni(self):
        _, _, supplier, engagement = self.base_data()
        card = self.ok("GET", f"/suppliers/{supplier}/scorecard")
        self.assertEqual(card["sla"], {"total": 0, "met": 0, "rate": None, "thresholds": {"good": 95, "warn": 85}})
        self.assertIs(type(card["sla"]["total"]), int)
        summary = self.ok("GET", "/dashboard/summary")
        self.assertIs(type(summary["suppliers"]["total"]), int)
        self.assertEqual(summary["surveys"], {"invited": 0, "answered": 0, "open_campaigns": 0, "submitted": 0})


class Arayuz(Base):
    def test_kabuk_ve_statik_dosyalar(self):
        status, page = self.app.dispatch("GET", "/", {})
        self.assertEqual(status, 200)
        self.assertIn('<script src="/static/app.js"', page.content)
        self.assertNotIn("<script>", page.content)        # satır içi betik yok (CSP)
        status, js = self.app.dispatch("GET", "/static/app.js", {})
        self.assertEqual((status, js.content_type), (200, "application/javascript; charset=utf-8"))
        self.assertIn('<script src="/static/pages.js"', page.content)
        self.assertIn('<script src="/static/grc.js"', page.content)
        self.assertIn('<script src="/static/admin.js"', page.content)
        self.assertIn('<script src="/static/assurance.js"', page.content)
        self.assertIn('<script src="/static/ops.js"', page.content)
        self.assertIn('<script src="/static/datagov.js"', page.content)
        self.assertIn('<script src="/static/privacy.js"', page.content)
        self.assertIn('<script src="/static/collect.js"', page.content)
        self.assertIn('<script src="/static/lineage.js"', page.content)
        self.assertIn('<script src="/static/quality.js"', page.content)
        self.assertIn('<script src="/static/aisystems.js"', page.content)
        scripts = re.findall(r'<script src="/static/([\w.-]+\.js)"', page.content)
        self.assertIn("documents.js", scripts)
        self.assertIn("controltasks.js", scripts)
        defined = {}
        for name in scripts:
            status, js = self.app.dispatch("GET", "/static/" + name, {})
            self.assertEqual(status, 200)
            # betikler aynı genel kapsamı paylaşır: sonra yüklenen aynı adlı işlev öncekini sessizce ezer
            for m in re.finditer(r"^(?:async\s+)?(?:function\s+(\w+)|(?:const|let|var|class)\s+(\w+))", js.content, re.M):
                defined.setdefault(m.group(1) or m.group(2), []).append(name)
            self.assertNotIn("innerHTML", js.content)              # sunucu verisi HTML olarak yorumlanmaz
            self.assertNotIn("style=", js.content)                # satır içi stil yok (style-src-attr 'none')
            urls = set(re.findall(r"https?://[^\s'\"`)]+", js.content)) - {"http://www.w3.org/2000/svg"}
            self.assertEqual(urls, set())                         # dış kaynak (CDN, yazı tipi, betik) yok
        self.assertEqual({k: v for k, v in defined.items() if len(v) > 1}, {})
        self.assertEqual(self.app.dispatch("GET", "/static/app.css", {})[0], 200)
        self.assertEqual(self.app.dispatch("GET", "/static/yok.js", {})[0], 404)
        local = self.make(TEDARIK_AUTH_MODE="local")
        self.assertEqual(local.dispatch("GET", "/static/app.js", {})[0], 303)     # oturumsuz erişilmez

    def test_aralik_filtresi_ve_siralama(self):
        for code, end in (("K1", "2026-01-10"), ("K2", "2026-03-01"), ("K3", "2026-06-30")):
            sid = self.ok("POST", "/suppliers", {"name": "S" + code})["id"]
            self.ok("POST", "/contracts", {"supplier_id": sid, "title": code, "end_date": end})
        found = self.ok("GET", "/contracts?end_date__gte=2026-02-01&end_date__lte=2026-06-30&order=end_date")
        self.assertEqual([c["title"] for c in found], ["K2", "K3"])
        self.assertEqual([s["name"] for s in self.ok("GET", "/suppliers?owner__null=1&order=-code")][:1], ["SK3"])
        self.assertEqual(self.call("GET", "/contracts?order=yok")[0], 400)


class Takvim(Base):
    def test_kritiklige_gore_degerlendirme_ve_anket_takvimi(self):
        from datetime import date, timedelta
        old = (date.today() - timedelta(days=400)).isoformat()
        critical = self.ok("POST", "/suppliers", {"name": "Kritik A.Ş.", "tier": "critical"})["id"]
        standard = self.ok("POST", "/suppliers", {"name": "Standart Ltd.", "tier": "standard"})["id"]
        review = self.ok("POST", "/performance_reviews", {"supplier_id": critical, "period_start": old, "period_end": old})["id"]
        for criterion in self.ok("GET", "/review_criteria"):     # tüm etkin kriterler puanlanır (PRF-AN-12, K-065)
            self.ok("POST", "/review_scores", {"review_id": review, "criterion_id": criterion["id"], "score": 4})
        self.ok("POST", f"/performance_reviews/{review}/complete",
                {"outcome": "continue"})      # takvim tamamlanmış değerlendirmeyi sayar
        long_ago = (date.today() - timedelta(days=800)).isoformat()
        with self.db() as db:          # standart tedarikçi ilişkisi 2 yıl önce başlamış olsun (takvim ilişki başlangıcından sayar)
            db.execute("UPDATE tdr_suppliers SET created_at=? WHERE id=?", (long_ago + "T00:00:00+00:00", standard))
            db.execute("UPDATE tdr_firm_relations SET start_date=? WHERE supplier_id=? AND relation='supplier'",
                       (long_ago, standard))
        due = self.ok("GET", "/schedule")
        overdue = {(i["supplier_id"], i["kind"]) for i in due["items"] if i["state"] == "overdue"}
        self.assertIn((critical, "review"), overdue)          # 6 ayda bir; son değerlendirme 400 gün önce
        self.assertIn((standard, "review"), overdue)          # hiç değerlendirilmedi, 24 ay geçti
        self.assertTrue(next(i for i in due["items"] if i["supplier_id"] == standard)["never"])
        self.assertEqual(due["summary"]["review_overdue"], 2)
        policy = next(p for p in self.ok("GET", "/policies") if p["code"] == "review.cadence_months")
        self.ok("PATCH", f"/policies/{policy['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": '{"critical": 24, "important": 24, "standard": 36}'})
        self.assertEqual(self.ok("GET", "/schedule")["summary"]["review_overdue"], 0)    # kural veriyle değişti
        self.assertEqual(self.call("PATCH", f"/policies/{policy['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": "{bozuk"})[0], 400)
        self.assertEqual(self.call("PATCH", f"/policies/{policy['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": "1"},
                                   app=self.make(role="SUPPLIER_MANAGER"))[0], 403)


class Cekirdek(Base):
    def test_dogrulama(self):
        self.base_data()
        self.assertEqual(self.call("POST", "/suppliers", {"name": "Y", "bilinmeyen": 1})[0], 400)
        self.assertEqual(self.call("POST", "/suppliers", {"name": "Y", "tier": "çok"})[0], 400)
        self.assertEqual(self.call("POST", "/suppliers", {"name": "Y", "created_at": "x"})[0], 400)
        self.assertEqual(self.call("POST", "/suppliers", {"name": "Y", "tax_id": "1234567890"})[0], 409)   # aynı VKN
        self.assertEqual(self.call("GET", "/suppliers?olmayan=1")[0], 400)
        self.assertEqual(self.call("GET", "/suppliers/999")[0], 404)

    def test_musteriye_sunulan_hizmet_ayrisir(self):
        unit, item, supplier, _ = self.base_data()
        body = {"supplier_id": supplier, "catalog_item_id": item, "org_unit_id": unit,
                "beneficiary": "customer"}
        self.assertEqual(self.call("POST", "/engagements", body)[0], 400)
        self.ok("POST", "/companies", {"name": "Müşteri A", "kind": "customer"})
        made = self.ok("POST", "/engagements", {**body, "customer_name": "müşteri a"})   # ad şirketle eşleşir (K-064)
        made = self.ok("GET", f"/engagements/{made['id']}")
        self.assertEqual((made["customer_company_id"] is not None, made["customer_name"]), (True, "Müşteri A"))
        self.assertEqual(len(self.ok("GET", "/engagements?beneficiary=customer")), 1)
        self.assertEqual(len(self.ok("GET", "/engagements?beneficiary=internal")), 1)

    def test_tip_filtresi_baglam_ve_kullanim_raporu(self):
        unit, _, supplier, engagement = self.base_data()
        other_unit = self.ok("POST", "/org_units", {"name": "Operasyon"})["id"]
        self.ok("POST", "/suppliers", {"name": "Diğer Ltd."})
        cloud = next(t["id"] for t in self.ok("GET", "/supplier_types") if t["name"] == "Bulut Hizmeti")
        self.ok("POST", f"/suppliers/{supplier}/types", {"type_ids": [cloud]})
        self.assertEqual([s["id"] for s in self.ok("GET", f"/suppliers?type_id={cloud}")], [supplier])
        self.assertEqual([s["name"] for s in self.ok("GET", "/suppliers?q=Diğer")], ["Diğer Ltd."])
        self.ok("POST", f"/engagements/{engagement}/users", {"org_unit_ids": [unit, other_unit]})
        context = self.ok("GET", f"/suppliers/{supplier}/context")
        self.assertEqual(context["types"][0]["name"], "Bulut Hizmeti")
        self.assertEqual(context["engagements"][0]["unit_name"], "Bilgi Teknolojileri")
        report = self.ok("GET", "/reports/usage")
        self.assertEqual(report[0]["buyer_unit"], "Bilgi Teknolojileri")
        self.assertIn("Operasyon", report[0]["user_units"])
        self.assertGreaterEqual(len(self.ok("GET", "/audit_log")), 5)


class Performans(Base):
    def test_sla_ve_scorecard(self):
        _, _, supplier, engagement = self.base_data()
        sla = self.ok("POST", "/sla_definitions", {"engagement_id": engagement, "name": "Erişilebilirlik",
                                                   "target_value": 99.5})["id"]
        resp = self.ok("POST", "/sla_definitions", {"engagement_id": engagement, "name": "Yanıt süresi",
                                                    "unit": "hours", "target_value": 4, "direction": "lower_better"})
        from datetime import date
        month = date.today().replace(day=1).isoformat()
        a = self.ok("POST", "/sla_measurements", {"sla_id": sla, "period_start": month, "actual_value": 99.1})["id"]
        b = self.ok("POST", "/sla_measurements", {"sla_id": resp["id"], "period_start": month, "actual_value": 3})["id"]
        self.assertEqual(self.ok("GET", f"/sla_measurements/{a}")["met"], 0)
        self.assertEqual(self.ok("GET", f"/sla_measurements/{b}")["met"], 1)
        self.assertEqual(self.call("POST", "/sla_measurements", {"sla_id": sla, "period_start": month,
                                                                 "actual_value": 100})[0], 409)   # dönem tekil
        review = self.ok("POST", "/performance_reviews", {"supplier_id": supplier, "period_start": month,
                                                          "period_end": month})["id"]
        criteria = {c["name"]: c["id"] for c in self.ok("GET", "/review_criteria")}
        self.ok("POST", "/review_scores", {"review_id": review, "criterion_id": criteria["Hizmet ve Ürün Kalitesi"], "score": 5})
        self.ok("POST", "/review_scores", {"review_id": review, "criterion_id": criteria["Ticari Uyum"], "score": 1})
        self.assertEqual(self.call("POST", "/review_scores", {"review_id": review,
                                                              "criterion_id": criteria["İletişim ve Çözüm Hızı"], "score": 9})[0], 400)
        card = self.ok("GET", f"/suppliers/{supplier}/scorecard")
        self.assertEqual(card["sla"], {"total": 2, "met": 1, "rate": 50.0, "thresholds": {"good": 95, "warn": 85}})
        self.assertEqual(card["review"], {"reviews": 0, "score": None})   # taslak karnede sayılmaz (PRF-AN-11)
        with self.db() as db:          # kurum kısmi puanlamaya izin verebilir (review.require_all_criteria, K-065)
            db.execute("UPDATE tdr_policies SET value_json='false' WHERE code='review.require_all_criteria'")
        self.ok("POST", f"/performance_reviews/{review}/complete", {"outcome": "continue"})
        self.assertEqual(self.ok("GET", f"/suppliers/{supplier}/scorecard")["review"]["score"], 4.0)   # (5*3 + 1*1) / 4

    def test_tamamlanan_degerlendirme_kilitlenir_duzeltme_yerine_gecer(self):
        """PRF-AN-11: tamamlanan değerlendirme ve puanları değişmez; düzeltme gerekçeli yeni değerlendirmedir."""
        _, _, supplier, _ = self.base_data()
        criteria = {c["name"]: c["id"] for c in self.ok("GET", "/review_criteria")}
        quality, commercial = criteria["Hizmet ve Ürün Kalitesi"], criteria["Ticari Uyum"]
        mine = self.make("SUPPLIER_MANAGER", "ayse")
        other = self.make("SUPPLIER_MANAGER", "mehmet")
        period = {"supplier_id": supplier, "period_start": "2026-01-01", "period_end": "2026-06-30"}
        with self.db() as db:          # kısmi puanlama (review.require_all_criteria kapalı, K-065)
            db.execute("UPDATE tdr_policies SET value_json='false' WHERE code='review.require_all_criteria'")
        self.assertEqual(self.call("POST", "/performance_reviews", {**period, "status": "completed"}, app=mine)[0], 400)
        rid = self.ok("POST", "/performance_reviews", period, app=mine)["id"]
        review = self.ok("GET", f"/performance_reviews/{rid}")
        self.assertEqual((review["status"], review["reviewer"]), ("draft", "ayse"))
        self.assertEqual(self.call("POST", f"/performance_reviews/{rid}/complete", {}, app=mine)[0], 400)   # puansız
        score = self.ok("POST", "/review_scores", {"review_id": rid, "criterion_id": quality, "score": 2}, app=mine)["id"]
        # taslağı yalnızca değerlendiren değiştirir ve tamamlar
        self.assertEqual(self.call("POST", "/review_scores", {"review_id": rid, "criterion_id": commercial, "score": 5},
                                   app=other)[0], 403)
        self.assertEqual(self.call("PATCH", f"/review_scores/{score}", {"score": 5}, app=other)[0], 403)
        self.assertEqual(self.call("POST", f"/performance_reviews/{rid}/complete", {}, app=other)[0], 403)
        self.assertEqual(self.call("PATCH", f"/performance_reviews/{rid}", {"status": "completed"}, app=mine)[0], 400)
        self.ok("PATCH", f"/review_scores/{score}", {"score": 3}, app=mine)
        done = self.ok("POST", f"/performance_reviews/{rid}/complete", {"outcome": "continue"}, app=mine)
        self.assertEqual(done["status"], "completed")
        self.assertTrue(done["completed_at"])
        # tamamlandıktan sonra değerlendirme de puanlar da değişmez (API ve veritabanı)
        self.assertEqual(self.call("PATCH", f"/performance_reviews/{rid}", {"comment": "sonradan"}, app=mine)[0], 409)
        self.assertEqual(self.call("PATCH", f"/review_scores/{score}", {"score": 5})[0], 409)
        self.assertEqual(self.call("POST", "/review_scores", {"review_id": rid, "criterion_id": commercial, "score": 5})[0], 409)
        self.assertEqual(self.call("POST", f"/performance_reviews/{rid}/complete", {}, app=mine)[0], 409)
        with self.assertRaises(Exception) as caught:
            with self.db() as db:
                db.execute("UPDATE tdr_review_scores SET score=5 WHERE id=?", (score,))
        self.assertIn("Sonuçlanmış kayıt", str(caught.exception))
        with self.assertRaises(Exception):
            with self.db() as db:
                db.execute("UPDATE tdr_performance_reviews SET comment='x' WHERE id=?", (rid,))
        self.assertEqual(self.ok("GET", f"/suppliers/{supplier}/scorecard")["review"], {"reviews": 1, "score": 3.0})
        # düzeltme: aynı tedarikçinin tamamlanmış değerlendirmesinin yerine geçer, gerekçe zorunlu, tek düzeltme
        self.assertEqual(self.call("POST", "/performance_reviews", {**period, "supersedes_id": rid}, app=other)[0], 400)
        self.assertEqual(self.call("POST", "/performance_reviews", {**period, "correction_reason": "Gerekçe tek başına yazılamaz."},
                                   app=other)[0], 400)
        reason = "Kalite puanı yanlış teslimat raporuna göre girilmişti."
        fix = self.ok("POST", "/performance_reviews", {**period, "supersedes_id": rid, "correction_reason": reason}, app=other)["id"]
        self.assertEqual(self.call("POST", "/performance_reviews", {**period, "supersedes_id": rid, "correction_reason": reason},
                                   app=other)[0], 409)
        self.assertEqual(self.ok("GET", f"/suppliers/{supplier}/scorecard")["review"]["score"], 3.0)   # düzeltme taslakken eskisi sayılır
        self.ok("POST", "/review_scores", {"review_id": fix, "criterion_id": quality, "score": 4}, app=other)
        self.ok("POST", f"/performance_reviews/{fix}/complete", {"outcome": "continue"}, app=other)
        self.assertEqual(self.ok("GET", f"/suppliers/{supplier}/scorecard")["review"], {"reviews": 1, "score": 4.0})
        self.assertEqual(self.ok("GET", f"/review_scores/{score}")["score"], 3)       # eski kayıt iz için durur
        actions = [e["method"] for e in self.ok("GET", f"/audit_log?object_type=performance_reviews&object_id={rid}")]
        self.assertIn("COMPLETE", actions)
        other_supplier = self.ok("POST", "/suppliers", {"name": "Başka A.Ş."})["id"]
        self.assertEqual(self.call("POST", "/performance_reviews", {**period, "supplier_id": other_supplier, "supersedes_id": fix,
                                                                    "correction_reason": reason})[0], 400)


class Risk(Base):
    STATEMENT = {"cause": "Kritik hizmette alternatif tedarikçi olmadığı için",
                 "risk_event": "tedarikçi kesintisi hizmeti durdurabilir",
                 "consequence": "müşteriye taahhüt edilen süre aşılabilir"}

    def new_risk(self, supplier, appetite=6, **extra):
        body = {"title": "Tek tedarikçiye bağımlılık", "supplier_id": supplier,
                "category": "concentration", "owner": "ayse", "appetite": appetite, "likelihood": 4, "impact": 5,
                "review_date": "2099-01-01", **self.STATEMENT, **extra}
        return self.ok("POST", "/supplier_risks", body)["id"]

    def assess(self, risk, mitigations=(), app=None):
        return self.ok("POST", f"/supplier_risks/{risk}/assessments",
                       {"rationale": "Alternatif yok", "mitigations": list(mitigations)}, app=app)

    def test_puanlama_ks_grc_ile_ayni(self):
        *_, supplier, _ = self.base_data()
        risk = self.new_risk(supplier)
        self.assertEqual(self.call("PATCH", f"/supplier_risks/{risk}", {"status": "accepted"})[0], 400)
        result = self.assess(risk, [{"weight": "medium"}, {"weight": "low", "effectiveness": "partial"}])
        self.assertEqual((result["inherent"], result["residual"], result["above_appetite"]), (20, 10.0, True))
        full = self.assess(risk, [{"weight": "high"}, {"weight": "high"}])     # katkı %80 ile sınırlı (K-053)
        self.assertEqual((full["residual"], full["mitigation_pct"], full["capped"]), (4.0, 80.0, True))
        self.assertEqual(self.call("PATCH", f"/supplier_risks/{risk}", {"likelihood": 6})[0], 400)
        self.assertEqual(self.call("POST", "/supplier_risks", {"title": "t", "supplier_id": supplier,
                                                               "category": "exit", "owner": "a", "appetite": 30})[0], 400)
        self.assertEqual(self.call("POST", "/supplier_risks", {"title": "t", "supplier_id": supplier,
                                                               "category": "exit", "owner": "a", "appetite": 5,
                                                               "cause": "yalnız neden"})[0], 400)
        context = self.ok("GET", f"/supplier_risks/{risk}/context")
        self.assertEqual(len(context["assessments"]), 2)
        self.assertEqual(context["assessments"][1]["snapshot"]["likelihood"], 4)
        self.assertEqual(self.call("PATCH", f"/risk_assessments/{full['id']}", {"residual": 1})[0], 404)
        summary = self.ok("GET", "/dashboard/summary")["risks"]
        self.assertEqual((summary["above_appetite"], summary["open"]), (0, 1))

    def test_karar_kurallari(self):
        *_, supplier, _ = self.base_data()
        risk = self.new_risk(supplier, appetite=12)
        first = self.assess(risk, [{"weight": "medium"}])                      # 20 × 0,6 = 12, iştah içinde
        from datetime import date, timedelta     # K-066: kabulde gözden geçirme tarihi seviyenin aralığında olmalı
        accept = {"status": "accepted", "response_strategy": "accept", "decision_rationale": "İş kararı",
                  "review_date": (date.today() + timedelta(days=30)).isoformat()}
        self.assertEqual(self.call("PATCH", f"/supplier_risks/{risk}", accept)[0], 409)   # değerlendirme seçilmedi
        self.ok("PATCH", f"/supplier_risks/{risk}", {"appetite": 13})
        stale = self.call("PATCH", f"/supplier_risks/{risk}", {**accept, "assessment_id": first["id"]})
        self.assertEqual(stale[0], 409)
        self.assertIn("yeniden değerlendirin", stale[1]["error"])
        second = self.assess(risk, [{"weight": "medium"}])
        self.assertEqual(self.call("PATCH", f"/supplier_risks/{risk}",
                                   {**accept, "assessment_id": second["id"], "exception_rationale": "x"})[0], 400)
        self.ok("PATCH", f"/supplier_risks/{risk}", {**accept, "assessment_id": second["id"]})
        self.assertEqual(self.call("PATCH", f"/supplier_risks/{risk}", {"title": "Yeni ad"})[0], 409)
        self.assertEqual(self.call("POST", f"/supplier_risks/{risk}/assessments", {"rationale": "x"})[0], 409)
        self.assertEqual(self.call("PATCH", f"/supplier_risks/{risk}", {"status": "open"})[0], 400)
        self.ok("PATCH", f"/supplier_risks/{risk}", {"status": "open", "decision_rationale": "Kapsam değişti"})
        again = self.call("PATCH", f"/supplier_risks/{risk}", {**accept, "assessment_id": second["id"]})
        self.assertIn("yeni değerlendirme", again[1]["error"])
        decisions = self.ok("GET", f"/supplier_risks/{risk}/context")["decisions"]
        self.assertEqual([d["to_status"] for d in decisions], ["open", "accepted"])

    def test_istah_ustu_kabul_farkli_yonetici_ister(self):
        *_, supplier, _ = self.base_data()
        risk = self.new_risk(supplier)
        assessor = self.make(role="ADMIN", user="ayse")
        assessed = self.assess(risk, app=assessor)
        from datetime import date, timedelta
        accept = {"status": "accepted", "response_strategy": "accept", "decision_rationale": "İş kararı",
                  "assessment_id": assessed["id"], "review_date": (date.today() + timedelta(days=30)).isoformat()}
        from tedarik.modules.risks import decide
        with self.db() as db:   # oturumlu kullanıcı: değerlendirmeyi yapan kişi kendi istisnasını onaylayamaz
            current = one(db, "SELECT * FROM tdr_supplier_risks WHERE id=?", (risk,))
            details = {k: accept[k] for k in ("decision_rationale", "assessment_id")} | {"exception_rationale": "x"}
            with self.assertRaises(Forbidden):
                decide(db, current, {**current, **accept}, details, Principal("ayse", "ADMIN", "session"))
        manager = self.make(role="SUPPLIER_MANAGER", user="zeynep")
        self.assertEqual(self.call("PATCH", f"/supplier_risks/{risk}", accept, app=manager)[0], 403)
        admin = self.make(role="ADMIN", user="mert")
        self.assertEqual(self.call("PATCH", f"/supplier_risks/{risk}", accept, app=admin)[0], 400)   # istisna yok
        self.ok("PATCH", f"/supplier_risks/{risk}", {**accept, "exception_rationale": "Geçiş dönemi"}, app=admin)
        decision = self.ok("GET", f"/supplier_risks/{risk}/context")["decisions"][0]
        self.assertEqual((decision["actor"], decision["actor_role"], decision["exception_rationale"]),
                         ("mert", "ADMIN", "Geçiş dönemi"))

    def test_kapanis_acik_faaliyetle_olmaz(self):
        *_, supplier, _ = self.base_data()
        risk = self.new_risk(supplier, appetite=25)
        action = self.ok("POST", "/risk_actions", {"risk_id": risk, "title": "İkinci tedarikçi",
                                                   "owner": "ayse", "due_date": "2027-01-01"})["id"]
        assessed = self.assess(risk)
        close = {"status": "closed", "decision_rationale": "Tamamlandı", "assessment_id": assessed["id"]}
        self.assertEqual(self.call("PATCH", f"/supplier_risks/{risk}", close)[0], 409)
        self.ok("PATCH", f"/risk_actions/{action}", {"status": "validation", "resolution": "Sözleşme imzalandı"})
        done = self.ok("PATCH", f"/risk_actions/{action}", {"status": "completed",           # K-066: etkinlik doğrulaması
                                                            "verification_note": "İmzalı sözleşme incelendi"})
        self.assertIsNotNone(done["closed_at"])
        self.ok("PATCH", f"/supplier_risks/{risk}", close)
        self.assertEqual(self.call("PATCH", f"/risk_actions/{action}", {"status": "open"})[0], 409)
        self.assertEqual(self.call("POST", "/risk_actions", {"risk_id": risk, "title": "x",
                                                            "owner": "a", "due_date": "2027-01-01"})[0], 409)


    def test_istah_ustu_kapanis_ve_istah_esigi(self):
        """RSK-AN-22: iştah üstü risk farklı bir yönetici onayı ve kapanış nedeniyle kapanır.
        RSK-AN-23: iştah eşiği kategori beyanından gelir; yalnızca Yönetici değiştirir."""
        *_, supplier, _ = self.base_data()
        manager = self.make(role="SUPPLIER_MANAGER", user="zeynep")
        body = {"title": "Eşik denemesi", "supplier_id": supplier, "category": "concentration", "owner": "ayse",
                "likelihood": 4, "impact": 5, "review_date": "2099-01-01", **self.STATEMENT}
        derived = self.ok("POST", "/supplier_risks", body, app=manager)
        self.assertEqual(self.ok("GET", f"/supplier_risks/{derived['id']}")["appetite"], 9)   # risk.default_appetite
        status, err = self.call("POST", "/supplier_risks", {**body, "appetite": 20}, app=manager)
        self.assertEqual(status, 403, err)
        self.assertEqual(self.call("PATCH", f"/supplier_risks/{derived['id']}", {"appetite": 20}, app=manager)[0], 403)
        self.ok("PATCH", f"/supplier_risks/{derived['id']}", {"appetite": 12})              # Yönetici değiştirir
        risk = self.new_risk(supplier)                                                         # iştah 6, artık 20
        assessed = self.assess(risk, app=self.make(role="ADMIN", user="ayse"))
        close = {"status": "closed", "decision_rationale": "Tedarikçi değişti", "assessment_id": assessed["id"]}
        self.assertEqual(self.call("PATCH", f"/supplier_risks/{risk}", close, app=manager)[0], 403)
        from tedarik.modules.risks import decide
        with self.db() as db:   # oturumlu kullanıcı: değerlendirmeyi yapan Yönetici kapanışı kendisi onaylayamaz
            current = one(db, "SELECT * FROM tdr_supplier_risks WHERE id=?", (risk,))
            details = {"decision_rationale": "x", "assessment_id": assessed["id"], "closure_reason": "eliminated"}
            with self.assertRaises(Forbidden):
                decide(db, current, {**current, "status": "closed"}, details, Principal("ayse", "ADMIN", "session"))
        admin = self.make(role="ADMIN", user="mert")
        status, err = self.call("PATCH", f"/supplier_risks/{risk}", close, app=admin)
        self.assertEqual(status, 400, err)
        self.assertIn("kapanış nedenini", err["error"])
        self.assertEqual(self.call("PATCH", f"/supplier_risks/{risk}", {**close, "closure_reason": "bilinmiyor"},
                                   app=admin)[0], 400)
        self.ok("PATCH", f"/supplier_risks/{risk}", {**close, "closure_reason": "activity_ended"}, app=admin)
        decision = self.ok("GET", f"/supplier_risks/{risk}/context")["decisions"][0]
        self.assertEqual((decision["actor"], decision["closure_reason"]), ("mert", "activity_ended"))
        low = self.new_risk(supplier, appetite=25)                       # iştah içindeki risk: kapanış nedeni gerekmez
        low_assessed = self.assess(low)
        self.assertEqual(self.call("PATCH", f"/supplier_risks/{low}", {
            "status": "accepted", "response_strategy": "accept", "decision_rationale": "İş kararı",
            "assessment_id": low_assessed["id"], "closure_reason": "merged"})[0], 400)      # neden yalnızca kapanışta
        self.ok("PATCH", f"/supplier_risks/{low}", {"status": "closed", "decision_rationale": "Tamamlandı",
                                                    "assessment_id": low_assessed["id"]}, app=manager)

class KaynakBulma(Base):
    def setUp(self):
        super().setUp()
        self.full = self.make(modules="core,workflow,sourcing")

    def step(self, need, action, app=None):
        return self.call("POST", f"/needs/{need}/transition", {"action": action}, app=app or self.full)

    def test_modul_kapaliyken_yoktur(self):
        self.assertEqual(self.call("GET", "/needs")[0], 404)

    def test_mevcut_tedarikci_yoksa_en_az_uc_teklif(self):
        unit, *_ = self.base_data()
        suppliers = [self.ok("POST", "/suppliers", {"name": f"Teklif Veren {i}"})["id"]
                     for i in range(3)]
        need = self.ok("POST", "/needs", {"title": "Yedekleme hizmeti", "org_unit_id": unit},
                       app=self.full)["id"]
        self.assertEqual(self.step(need, "submit")[0], 200)
        self.assertEqual(self.step(need, "select_existing")[0], 409)   # seçili mevcut tedarikçi yok
        self.assertEqual(self.step(need, "request_quotes")[0], 200)
        candidates = {}
        for supplier in suppliers:
            candidates[supplier] = self.ok("POST", "/need_candidates", {"need_id": need, "supplier_id": supplier,
                                                                        "origin": "new"}, app=self.full)["id"]
        for supplier in suppliers[:2]:
            self.ok("POST", "/quotes", {"need_id": need, "supplier_id": supplier, "amount": 100,
                                        "received_at": "2026-11-01"}, app=self.full)
        blocked = self.step(need, "evaluate")
        self.assertEqual(blocked[0], 409)
        self.assertIn("En az 3", blocked[1]["error"])
        self.ok("POST", "/quotes", {"need_id": need, "supplier_id": suppliers[2], "amount": 90,
                                    "received_at": "2026-11-02"}, app=self.full)
        self.assertEqual(self.step(need, "evaluate")[0], 200)
        self.assertEqual(self.step(need, "award")[0], 409)             # kazanan seçilmedi
        winner = self.ok("PATCH", f"/need_candidates/{candidates[suppliers[2]]}", {"selected": 1}, app=self.full)
        self.assertTrue(winner["id"])
        self.assertEqual(self.step(need, "award")[0], 200)
        unit_user = self.make(role="UNIT_USER", modules="core,workflow,sourcing", units="1")
        self.assertEqual(self.step(need, "approve", app=unit_user)[0], 403)
        self.assertEqual(self.step(need, "approve")[0], 409)            # ihtiyacı açan ve kazananı seçen onaylayamaz
        approver = self.make(user="onaylayan", modules="core,workflow,sourcing")
        self.assertEqual(self.step(need, "approve", app=approver)[1]["state"], "completed")
        context = self.ok("GET", f"/needs/{need}/context", app=self.full)
        self.assertEqual((context["state"], context["actions"], len(context["history"])), ("completed", [], 6))

    def test_mevcut_tedarikciden_secim_kisayolu(self):
        unit, _, supplier, _ = self.base_data()
        need = self.ok("POST", "/needs", {"title": "Ek lisans", "org_unit_id": unit},
                       app=self.full)["id"]
        self.step(need, "submit")
        self.ok("POST", "/need_candidates", {"need_id": need, "supplier_id": supplier, "selected": 1}, app=self.full)
        self.assertEqual(self.step(need, "select_existing")[1]["state"], "approval")

    def test_politika_degisince_kural_degisir(self):
        with self.db() as db:
            db.execute("UPDATE tdr_policies SET value_json='1' WHERE code='sourcing.min_quotes'")
        unit, _, supplier, _ = self.base_data()
        need = self.ok("POST", "/needs", {"title": "x", "org_unit_id": unit}, app=self.full)["id"]
        self.step(need, "submit"), self.step(need, "request_quotes")
        self.ok("POST", "/need_candidates", {"need_id": need, "supplier_id": supplier}, app=self.full)
        self.ok("POST", "/quotes", {"need_id": need, "supplier_id": supplier, "amount": 1,
                                    "received_at": "2026-11-01"}, app=self.full)
        self.assertEqual(self.step(need, "evaluate")[0], 200)


class Aktarim(Base):
    CSV = ("Satıcı No;Tedarikçi Adı;VKN;ŞEHİR;Bilinmeyen\r\n"
           "100;Örnek Bilişim A.Ş.;1234567890;İstanbul;x\r\n"       # VKN ile eşleşir
           "200;Yeni Tedarikçi Ltd. Şti.;5555555555;Ankara;x\r\n"   # yeni
           "300;DİĞER LTD;;İzmir;x\r\n"                             # ad benzerliği: inceleme
           "400;;;;x\r\n")                                          # ad yok: hata

    def send(self, dry_run=False, source="sap"):
        return self.ok("POST", "/import/suppliers", {
            "source_system": source, "filename": "sap.csv", "dry_run": dry_run,
            "content_base64": base64.b64encode(self.CSV.encode("utf-8-sig")).decode()})

    def test_eslestirme_ve_tekrar_aktarim(self):
        *_, supplier, _ = self.base_data()
        self.ok("POST", "/suppliers", {"name": "Diğer Ltd."})
        preview = self.send(dry_run=True)
        self.assertEqual({k: preview[k] for k in ("total", "create", "update", "review", "error")},
                         {"total": 4, "create": 1, "update": 1, "review": 1, "error": 1})
        self.assertEqual(len(self.ok("GET", "/suppliers")), 2)          # deneme çalıştırması veri yazmaz
        result = self.send()
        self.assertEqual((result["create"], result["update"], result["unmapped_columns"]), (1, 1, ["Bilinmeyen"]))
        self.assertEqual(len(self.ok("GET", "/suppliers")), 3)
        updated = self.ok("GET", f"/suppliers/{supplier}")
        self.assertEqual((updated["city"], updated["name"]), ("İstanbul", "Örnek Bilişim A.Ş."))
        refs = self.ok("GET", f"/source_refs?supplier_id={supplier}")
        self.assertEqual((refs[0]["source_system"], refs[0]["external_id"]), ("sap", "100"))
        again = self.send()                                              # aynı dosya: çoğaltma olmaz
        self.assertEqual((again["create"], again["update"], again["skip"]), (0, 0, 2))
        self.assertEqual(len(self.ok("GET", "/suppliers")), 3)

    def test_disa_aktarim_formul_enjeksiyonunu_etkisizlestirir(self):
        self.ok("POST", "/suppliers", {"name": "=HYPERLINK(\"http://x\")"})
        status, raw = self.call("GET", "/export/suppliers")
        self.assertEqual(status, 200)
        self.assertTrue(raw.content.startswith("\ufeffKayıt No;Kod;Ad"))
        self.assertIn("'=HYPERLINK", raw.content)


if __name__ == "__main__":
    unittest.main()
