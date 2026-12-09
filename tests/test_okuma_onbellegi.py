"""İstek içi okuma önbelleği ve toplu okumalar (sağlık kontrolü, KVKK panosu ve mevzuat boşluk analizi).

Kabul testinde sağlık kontrolü uzak istemciden 1,5 sn sınırını aştı (2026-12-09): her madde kendi parametre, sayım ve
faaliyet başına sorgusunu çalıştırıyordu. Önbellek ve toplu okumalar sonucu değiştirmemeli; bu testler bunu ve
yinelenen sorgunun geri gelmediğini denetler."""
import collections
import re
from types import SimpleNamespace

from test_tedarik import Base
from tedarik import demo
from tedarik.auth import Principal
from tedarik.db import one, read_cache, rows
from tedarik.modules.core import policy


def counting(db):
    """db.execute çağrılarını (sorgu, parametre) bazında sayar."""
    seen, original = collections.Counter(), db.execute

    def execute(sql, args=()):
        seen[(re.sub(r"\s+", " ", sql).strip(), tuple(args))] += 1
        return original(sql, args)
    db.execute = execute
    return seen


class OkumaOnbellegi(Base):
    def test_yinelenen_okuma_bir_kez_calisir_kopya_doner_yazmada_bosalir(self):
        self.ok("POST", "/org_units", {"name": "Bilgi Teknolojileri"})
        with self.app.database.connect() as db:
            seen = counting(db)
            sql = "SELECT id, name FROM tdr_org_units ORDER BY id"
            with read_cache(db):
                first = rows(db, sql)
                first[0]["name"] = "değiştirildi"                     # çağıranın kopyası; önbellek etkilenmez
                self.assertEqual(rows(db, sql)[0]["name"], "Bilgi Teknolojileri")
                unit = one(db, "SELECT name FROM tdr_org_units WHERE id=?", (first[0]["id"],))
                unit["name"] = "x"
                self.assertEqual(one(db, "SELECT name FROM tdr_org_units WHERE id=?", (first[0]["id"],))["name"],
                                 "Bilgi Teknolojileri")
                self.assertIsNone(one(db, "SELECT name FROM tdr_org_units WHERE id=?", (-1,)))
                self.assertIsNone(one(db, "SELECT name FROM tdr_org_units WHERE id=?", (-1,)))
                self.assertEqual(sum(n for (q, _), n in seen.items() if "tdr_org_units" in q), 3)
                db.execute("UPDATE tdr_org_units SET name=? WHERE id=?", ("Yeni Ad", first[0]["id"]))
                self.assertEqual(rows(db, sql)[0]["name"], "Yeni Ad")  # yazma önbelleği boşaltır
                policy(db, "review.cadence_months")
                policy(db, "survey.signal_min_responses")
                self.assertEqual(policy(db, "yok.boyle.bir.kod", "varsayılan"), "varsayılan")
                self.assertEqual(sum(n for (q, _), n in seen.items() if "tdr_policies" in q), 1)   # tümü tek sorguda
            self.assertIsNone(db.read_cache)
            rows(db, sql)
            rows(db, sql)                                             # önbellek dışında her okuma çalışır
            self.assertEqual(seen[(sql, ())], 4)


class SaglikKontroluSorgulari(Base):
    def setUp(self):
        super().setUp()
        demo.seed(self.app)

    def test_sonuc_onbellekle_ayni_ve_sorgu_yinelenmez(self):
        from tedarik.modules.insights import _evaluate_health, evaluate_health
        admin = Principal("dev", "ADMIN", "session")
        with self.app.database.connect() as db:
            c = SimpleNamespace(db=db, app=self.app, principal=admin, query={}, params={}, body={})
            plain = _evaluate_health(c)                                # önbelleksiz
            seen = counting(db)
            self.assertEqual(evaluate_health(c), plain)
        repeated = {q[:90]: n for (q, _), n in seen.items() if n > 1}
        self.assertEqual(repeated, {})
        self.assertEqual(seen[("SELECT code, value_json FROM tdr_policies", ())], 1)    # parametreler tek sorguda
        self.assertFalse([q for q, _ in seen if q == "SELECT value_json FROM tdr_policies WHERE code=?"])
        self.assertLess(sum(seen.values()), 260)       # önce ~470; parametre, faaliyet, firma ve kaynak başına sorgu yok

    def test_toplu_faaliyet_ve_kritiklik_girdileri_tekil_hesapla_ayni(self):
        from tedarik.modules.firm_ops import tier_floor, tier_floors
        from tedarik.modules.privacy import activity_gaps, gap_inputs
        with self.app.database.connect() as db:
            acts = rows(db, "SELECT * FROM tdr_processing_activities")
            self.assertGreater(len(acts), 3)
            pre = gap_inputs(db)
            for a in acts:
                self.assertEqual(activity_gaps(db, a, pre=pre), activity_gaps(db, a), a["code"])
            self.assertTrue(any(activity_gaps(db, a) for a in acts))
            firms = [r["id"] for r in rows(db, "SELECT id FROM tdr_suppliers")]
            floors = tier_floors(db)
            self.assertTrue(floors)
            self.assertEqual({f: tier_floor(db, f) for f in firms if tier_floor(db, f)}, floors)
        for path in ("/datagov/privacy", "/datagov/regulation"):
            self.ok("GET", path)
