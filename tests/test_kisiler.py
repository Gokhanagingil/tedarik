"""Kişi alanlarının kullanıcıya bağlanması (K-050; analiz PLT-AN-42, RSK-AN-08, VY-AN-07, FRM-AN-27).

Kişiler, birimler ve kayıtlar sentetiktir.
"""
import json
import unittest
from datetime import date, timedelta

from test_tedarik import Base

from tedarik import bootstrap, people
from tedarik.auth import Principal
from tedarik.db import one, rows

HOST, ORIGIN = "127.0.0.1:8090", "http://127.0.0.1:8090"


class KisiBase(Base):
    """Yerel oturumlu uygulama: kişinin arayüz/API işlemi kişi alanını sıkı doğrular."""

    def setUp(self):
        super().setUp()
        self.app = self.make(TEDARIK_AUTH_MODE="local")
        self.admin = self.ready("tdradmin", bootstrap.run(self.app, "create", "tdradmin"))
        self.users = {}
        for username, name, role in (("ayse.kaya", "Ayşe Kaya", "SUPPLIER_MANAGER"), ("ali.v1", "Ali Veli", "UNIT_USER"),
                                     ("ali.v2", "Ali Veli", "UNIT_USER"), ("eski.calisan", "Eski Çalışan", "VIEWER"),
                                     ("izleyici", "İzleyici Kişi", "VIEWER")):
            status, created = self.request("POST", "/api/tdr/users", {"username": username, "display_name": name,
                                                                       "role": role}, cookie=self.admin)
            self.assertEqual(status, 201, created)
            self.users[username] = created
        self.request_ok("PATCH", f"/users/{self.users['eski.calisan']['id']}", {"is_active": False})

    def request(self, method, path, body=None, cookie=""):
        headers = {"Host": HOST, "Content-Type": "application/json", "Origin": ORIGIN}
        if cookie:
            headers["Cookie"] = cookie
        return self.app.dispatch(method, path, headers, json.dumps(body).encode() if body is not None else b"", "10.0.0.7")

    def ready(self, username, password):
        status, reply = self.request("POST", "/api/login", {"username": username, "password": password})
        self.assertEqual(status, 200)
        cookie = reply.headers["Set-Cookie"].split(";")[0]
        status, reply = self.request("POST", "/api/change-password", {"current_password": password,
                                                                      "new_password": password + "-yeni"}, cookie=cookie)
        self.assertEqual(status, 200)
        return reply.headers["Set-Cookie"].split(";")[0]

    def session(self, username):
        return self.ready(username, self.users[username]["temporary_password"])

    def request_ok(self, method, path, body=None, cookie=None):
        status, payload = self.request(method, "/api/tdr" + path, body, cookie=cookie or self.admin)
        self.assertLess(status, 300, payload)
        return payload

    def create(self, res, body, cookie=None):
        created = self.request_ok("POST", "/" + res, body, cookie)
        return self.request_ok("GET", f"/{res}/{created['id']}", cookie=cookie)

    def rejected(self, method, path, body, cookie=None):
        status, payload = self.request(method, "/api/tdr" + path, body, cookie=cookie or self.admin)
        self.assertEqual(status, 400, payload)
        return payload["error"]

    def set_policy(self, code, value):
        policy = next(p for p in self.request_ok("GET", "/policies?limit=500") if p["code"] == code)
        return self.request("PATCH", f"/api/tdr/policies/{policy['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps(value)}, cookie=self.admin)

    def engagement(self, **extra):
        unit = self.create("org_units", {"name": "Bilgi Teknolojileri"})["id"]
        item = self.request_ok("POST", "/catalog_items", {"name": "Barındırma"})["id"]
        supplier = self.request_ok("POST", "/suppliers", {"name": "Örnek Bilişim A.Ş.", "tax_id": "1234567890",
                                                          "tier": "critical"})["id"]
        return self.create("engagements", {"supplier_id": supplier, "catalog_item_id": item, "org_unit_id": unit, **extra})


class Yazma(KisiBase):
    def test_gorunen_ad_kullanici_adina_cevrilir_eslesmeyen_reddedilir(self):
        unit = self.create("org_units", {"name": "Finans", "manager": "ayşe KAYA"})
        self.assertEqual(unit["manager"], "ayse.kaya")                     # Türkçe harf ve büyük/küçük harf farkı
        self.assertEqual(self.create("org_units", {"name": "Hukuk", "manager": "ayse.kaya"})["manager"],
                         "ayse.kaya")
        self.assertIn("platform kullanıcısı değil", self.rejected("POST", "/org_units", {"name": "X", "manager": "Altyapı Ekibi"}))
        self.assertIn("birden çok kullanıcı", self.rejected("POST", "/org_units", {"name": "X", "manager": "Ali Veli"}))
        self.assertIn("devre dışı", self.rejected("POST", "/org_units", {"name": "X", "manager": "eski.calisan"}))
        self.assertEqual(self.create("org_units", {"name": "Boş", "manager": ""})["manager"], None)
        # eş adlı kişilerden biri kullanıcı adıyla seçilir
        self.assertEqual(self.create("org_units", {"name": "İK", "manager": "ali.v2"})["manager"], "ali.v2")

    def test_degismeyen_eski_deger_yeniden_denetlenmez(self):
        with self.db() as db:
            db.execute("INSERT INTO tdr_org_units (code, name, manager, active) VALUES ('BRM-0901', 'Eski Birim', "
                       "'Eski Ekip', 1)")
            unit = one(db, "SELECT id FROM tdr_org_units WHERE code='BRM-0901'")["id"]
        self.request_ok("PATCH", f"/org_units/{unit}", {"name": "Eski Birim (yeni ad)"})
        self.request_ok("PATCH", f"/org_units/{unit}", {"manager": "Eski Ekip", "name": "Eski Birim"})
        self.assertIn("platform kullanıcısı değil", self.rejected("PATCH", f"/org_units/{unit}", {"manager": "Yeni Ekip"}))
        self.assertEqual(self.request_ok("PATCH", f"/org_units/{unit}", {"manager": "Ayşe Kaya"})["manager"], "ayse.kaya")

    def test_politika_kapaliysa_kabul_edilir_saglik_kontrolunde_gorunur(self):
        status, body = self.set_policy("people.require_user", "evet")
        self.assertEqual(status, 400, body)
        status, body = self.set_policy("people.require_user", False)
        self.assertEqual(status, 200, body)
        unit = self.create("org_units", {"name": "Altyapı", "manager": "Altyapı Ekibi"})
        self.assertEqual(unit["manager"], "Altyapı Ekibi")
        self.assertEqual(self.create("org_units", {"name": "Satış", "manager": "Ayşe Kaya"})["manager"],
                         "ayse.kaya")                                   # eşleşebilen yine kullanıcı adına çevrilir
        checks = {c["key"]: c for c in self.request_ok("GET", "/health-check")["checks"]}
        items = checks["people_unlinked"]["items"]
        self.assertEqual([(i["resource"], i["id"], i["field"]) for i in items], [("org_units", unit["id"], "manager")])
        self.assertIn("Altyapı Ekibi", items[0]["detail"])

    def test_sistem_yollari_cevirir_ama_reddetmez(self):
        from tedarik import crud
        from tedarik.schema import RESOURCES
        with self.db() as db:
            system = Principal("demo-seed", "ADMIN", "system", "Demo")
            unit = crud.insert(db, RESOURCES["org_units"], {"name": "A", "manager": "Ayşe Kaya"}, system)
            team = crud.insert(db, RESOURCES["org_units"], {"name": "B", "manager": "SOC Ekibi"}, None)
            self.assertEqual(one(db, "SELECT manager FROM tdr_org_units WHERE id=?", (unit,))["manager"], "ayse.kaya")
            self.assertEqual(one(db, "SELECT manager FROM tdr_org_units WHERE id=?", (team,))["manager"], "SOC Ekibi")
            api_key = Principal("mcp", "MACHINE", "api_key", "MCP")
            with self.assertRaises(crud.Invalid):
                crud.insert(db, RESOURCES["org_units"], {"name": "C", "manager": "SOC Ekibi"}, api_key)
            with self.assertRaises(crud.Invalid):
                people.require(db, "SOC Ekibi", "Sorumlu", Principal("x", "ADMIN", "session"))
            self.assertEqual(people.require(db, "ayşe kaya", "Sorumlu", Principal("x", "ADMIN", "session")), "ayse.kaya")

    def test_kisi_dizini_ve_meta(self):
        directory = {p["username"]: p for p in self.request_ok("GET", "/people")}
        self.assertEqual(directory["ayse.kaya"], {"username": "ayse.kaya", "display_name": "Ayşe Kaya", "active": True})
        self.assertFalse(directory["eski.calisan"]["active"])
        self.assertTrue(self.request_ok("GET", "/people", cookie=self.session("izleyici")))     # okuma seviyesi yeter
        meta = self.request_ok("GET", "/metadata")["resources"]
        self.assertEqual(meta["org_units"]["people"], ["manager"])
        self.assertEqual(meta["documents"]["people"], ["owner", "reviewer", "approver"])
        self.assertEqual(meta["cmdb_cis"]["people"], [])                # ServiceNow'dan gelen sahip kapsam dışı
        self.assertEqual(meta["access_review_items"]["people"] if "access_review_items" in meta else [], [])


class Eslestirme(KisiBase):
    def test_islerim_kullanici_adiyla_eslesir_es_adli_kisi_gormez(self):
        engagement = self.engagement(business_owner="ali.v1")
        soon = (date.today() + timedelta(days=5)).isoformat()
        self.request_ok("PATCH", f"/engagements/{engagement['id']}", {"review_date": soon})
        mine = self.request_ok("GET", "/my-work", cookie=self.session("ali.v1"))
        self.assertEqual([e["id"] for e in mine["engagements"]], [engagement["id"]])
        other = self.request_ok("GET", "/my-work", cookie=self.session("ali.v2"))          # aynı görünen ad
        self.assertEqual(other.get("engagements"), [])

    def test_goc_gorunen_adi_kullanici_adina_esler_belirsizi_birakir(self):
        with self.db() as db:
            for code, manager in (("BRM-0911", "Ayşe Kaya"), ("BRM-0912", "Ali Veli"), ("BRM-0913", "Eski Çalışan"),
                                  ("BRM-0914", "Altyapı Ekibi"), ("BRM-0915", "ayse.kaya")):
                db.execute("INSERT INTO tdr_org_units (code, name, manager, active) VALUES (?, ?, ?, 1)",
                           (code, code, manager))
            changed = people.migrate(db, self.app.config.modules)
            got = {r["code"]: r["manager"] for r in rows(db, "SELECT code, manager FROM tdr_org_units WHERE code LIKE 'BRM-09%'")}
            log = rows(db, "SELECT actor, method, changes_json FROM tdr_audit_log WHERE object_type='people'")
            self.assertEqual(people.migrate(db, self.app.config.modules), {})        # tekrar çalıştırılabilir
        self.assertEqual(got, {"BRM-0911": "ayse.kaya", "BRM-0912": "Ali Veli", "BRM-0913": "eski.calisan",
                               "BRM-0914": "Altyapı Ekibi", "BRM-0915": "ayse.kaya"})
        self.assertEqual(changed, {"org_units.manager": 2})
        self.assertEqual([(r["actor"], r["method"]) for r in log], [("system", "MIGRATE")])
        checks = {c["key"]: c for c in self.request_ok("GET", "/health-check")["checks"]}
        self.assertEqual({i["code"] for i in checks["people_unlinked"]["items"]}, {"BRM-0912", "BRM-0914"})
        self.assertEqual({i["code"] for i in checks["people_inactive"]["items"]}, {"BRM-0913"})
        self.assertIn("devre dışı", checks["people_inactive"]["items"][0]["detail"])
        viewer = self.request_ok("GET", "/health-check", cookie=self.session("izleyici"))["checks"]
        self.assertFalse({"people_unlinked", "people_inactive"} & {c["key"] for c in viewer})   # yalnızca yönetim

    def test_erisim_suresi_dolan_kullanici_pasif_sayilir(self):
        past = (date.today() - timedelta(days=1)).isoformat()
        with self.db() as db:
            uid = one(db, "SELECT id FROM users WHERE username='ayse.kaya'")["id"]
            db.execute("INSERT INTO tdr_user_access (user_id, expires_on, external, updated_by, updated_at) "
                       "VALUES (?, ?, 0, 'test', ?)", (uid, past, past))
        self.assertIn("erişim süresi dolmuş", self.rejected("POST", "/org_units", {"name": "X", "manager": "ayse.kaya"}))


class AngajmanGozdenGecirme(KisiBase):
    def test_tarih_kritiklige_gore_atanir_sahip_gozden_gecirir(self):
        engagement = self.engagement(business_owner="Ayşe Kaya", criticality="critical")
        self.assertEqual(engagement["business_owner"], "ayse.kaya")
        self.assertEqual(engagement["review_date"], people_months(6))
        self.request_ok("PATCH", f"/engagements/{engagement['id']}", {"review_date": date.today().isoformat()})
        owner = self.session("ayse.kaya")
        self.assertEqual([e["id"] for e in self.request_ok("GET", "/my-work", cookie=owner)["engagements"]],
                         [engagement["id"]])
        reviewed = self.request_ok("POST", f"/engagements/{engagement['id']}/review", {}, cookie=owner)
        self.assertEqual((reviewed["review_date"], reviewed["last_reviewed_by"]), (people_months(6), "ayse.kaya"))
        self.assertTrue(reviewed["last_reviewed_at"])
        self.assertEqual(self.request_ok("GET", "/my-work", cookie=owner)["engagements"], [])
        with self.db() as db:
            log = one(db, "SELECT actor, description FROM tdr_audit_log WHERE method='REVIEW' AND object_type='engagements'")
        self.assertEqual((log["actor"], log["description"]), ("ayse.kaya", "Angajman gözden geçirildi"))
        # sunucu alanları formdan yazılmaz
        self.assertIn("sunucu tarafından", self.rejected("PATCH", f"/engagements/{engagement['id']}",
                                                         {"last_reviewed_by": "ali.v1"}))

    def test_yetki_aciklama_ve_politika(self):
        engagement = self.engagement(business_owner="ayse.kaya", criticality="low")
        self.assertEqual(engagement["review_date"], people_months(24))
        status, _ = self.request("POST", f"/api/tdr/engagements/{engagement['id']}/review", {}, cookie=self.session("ali.v1"))
        self.assertEqual(status, 403)                                   # sahip değil, yönetim yetkisi yok
        self.assertIn("açıklama", self.rejected("POST", f"/engagements/{engagement['id']}/review", {}))
        status, body = self.set_policy("engagement.review_months", {"low": 0})
        self.assertEqual(status, 400, body)
        status, body = self.set_policy("engagement.review_months", {"low": 3})
        self.assertEqual(status, 200, body)
        reviewed = self.request_ok("POST", f"/engagements/{engagement['id']}/review", {"note": "İş sahibiyle görüşüldü"})
        self.assertEqual((reviewed["review_date"], reviewed["last_reviewed_by"]), (people_months(3), "tdradmin"))
        self.request_ok("PATCH", f"/engagements/{engagement['id']}", {"status": "ended"})
        self.assertIn("Sona ermiş", self.rejected("POST", f"/engagements/{engagement['id']}/review", {"note": "x"}))

    def test_raci_a_ve_bitis_tarihi_islerimde(self):
        end = (date.today() + timedelta(days=45)).isoformat()
        engagement = self.engagement(business_owner="ali.v1", end_date=end)
        self.request_ok("POST", "/responsibilities", {"engagement_id": engagement["id"], "role": "contract_owner",
                                                      "raci": "A", "person": "Ayşe Kaya"})
        items = self.request_ok("GET", "/my-work", cookie=self.session("ayse.kaya"))["engagements"]
        self.assertEqual([(e["id"], e["due_date"]) for e in items], [(engagement["id"], end)])


class CmdbRiskSahibi(KisiBase):
    def test_risk_sahibi_politikasi_kullanici_olmali_yoksa_yonetici(self):
        from tedarik.modules import cmdb
        policy = next(p for p in self.request_ok("GET", "/policies?limit=500") if p["code"] == "cmdb.rules")
        value = json.loads(policy["value_json"])
        self.assertEqual(value["risk_owner"], "")
        status, body = self.set_policy("cmdb.rules", {**value, "risk_owner": "Bilgi Güvenliği"})
        self.assertEqual(status, 400, body)
        self.assertIn("risk_owner", body["error"])
        self.assertEqual(self.set_policy("cmdb.rules", {**value, "risk_owner": "ayse.kaya"})[0], 200)
        with self.db() as db:
            self.assertEqual(cmdb.rule_risk_owner(db, {"risk_owner": "ayse.kaya"}), ("ayse.kaya", ""))
            owner, note = cmdb.rule_risk_owner(db, {"risk_owner": "Bilgi Güvenliği"})
            self.assertEqual(owner, "tdradmin")
            self.assertIn("Yöneticiye atandı", note)
            # eski sürümden kalan politika değeri sağlık kontrolünde görünür
            db.execute("UPDATE tdr_policies SET value_json=? WHERE code='cmdb.rules'",
                       (json.dumps({**value, "risk_owner": "Bilgi Güvenliği"}),))
        checks = {c["key"]: c for c in self.request_ok("GET", "/health-check")["checks"]}
        self.assertEqual([i["resource"] for i in checks["people_unlinked"]["items"]], ["policies"])


def people_months(months):
    from tedarik.modules.core import add_months
    return add_months(date.today(), months).isoformat()


if __name__ == "__main__":
    unittest.main()
