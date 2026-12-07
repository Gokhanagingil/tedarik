"""Süreç kategorileri (ISO/IEC 20000-1 önerisi, düzenlenebilir) ve süreçler arası girdi/çıktı (K-039): kurulum tohumu,
kurallar, süreç haritası ve süreç kartı yanıtları, yetki. Veri sentetiktir."""
from test_tedarik import Base
from tedarik.modules import core as C


class SurecKategorileri(Base):
    def test_kurulumda_iso20000_iskeleti_onerilir_ve_duzenlenebilir(self):
        cats = self.ok("GET", "/process_categories?limit=500")
        clauses = {c["clause"]: c for c in cats}
        for clause in ("8.6.1", "8.5.1", "8.3.4", "8.7.3", "7.5", "9.2"):
            self.assertIn(clause, clauses)
        self.assertEqual(clauses["8.6.1"]["standard"], "ISO/IEC 20000-1:2018")
        self.assertEqual(clauses["8.6.1"]["parent_id"], clauses["8.6"]["id"])
        self.assertTrue(clauses["8.6.1"]["code"].startswith("SKT-"))
        self.assertTrue(any(c["clause"] is None and c["parent_id"] is None for c in cats))     # standart dışı grup
        # tohum ikinci kez çalışınca dokunmaz (yöneticinin düzenlediği katalog korunur)
        self.ok("PATCH", f"/process_categories/{clauses['8.6.2']['id']}", {"name": "Hizmet talebi karşılama", "active": 0})
        with self.app.database.connect() as db:
            self.assertEqual(C.seed_categories(db), 0)
        self.assertEqual(len(self.ok("GET", "/process_categories?limit=500")), len(cats))
        self.assertEqual(self.ok("GET", f"/process_categories/{clauses['8.6.2']['id']}")["name"], "Hizmet talebi karşılama")
        # kendi alt kategorisinin altına bağlanamaz
        status, body = self.call("PATCH", f"/process_categories/{clauses['8.6']['id']}", {"parent_id": clauses["8.6.1"]["id"]})
        self.assertEqual(status, 400, body)
        new = self.ok("POST", "/process_categories", {"name": "Müşteri deneyimi", "parent_id": clauses["8.3"]["id"], "clause": "8.3.x"})
        self.assertTrue(self.ok("GET", f"/process_categories/{new['id']}")["code"].startswith("SKT-"))
        viewer = self.make(role="VIEWER", user="izleyici")
        self.assertEqual(self.call("POST", "/process_categories", {"name": "X"}, app=viewer)[0], 403)


class SurecGirdiCikti(Base):
    def setUp(self):
        super().setUp()
        cats = {c["clause"]: c["id"] for c in self.ok("GET", "/process_categories?limit=500")}
        self.olay = self.ok("POST", "/processes", {"name": "Olay Yönetimi", "category_id": cats["8.6.1"], "owner": "zeynep"})["id"]
        self.problem = self.ok("POST", "/processes", {"name": "Problem Yönetimi", "category_id": cats["8.6.3"]})["id"]
        self.degisiklik = self.ok("POST", "/processes", {"name": "Değişiklik Yönetimi"})["id"]
        self.cats = cats

    def flow(self, **data):
        return self.call("POST", "/process_flows", data)

    def test_kurallar(self):
        self.assertEqual(self.flow(name="Boş uçlar")[0], 400)                                         # iki uç da yok
        self.assertEqual(self.flow(name="Kendine", source_id=self.olay, target_id=self.olay)[0], 400)
        self.assertEqual(self.flow(name="Hedefsiz", source_id=self.olay)[0], 400)                    # hedef ne süreç ne taraf
        self.assertEqual(self.flow(name="İki dış uç", source_party="Müşteri", target_party="Tedarikçi")[0], 400)
        self.assertEqual(self.flow(source_id=self.olay, target_id=self.problem, name="  ")[0], 400)
        status, made = self.flow(source_id=self.olay, target_id=self.problem, name="Tekrarlayan olay kayıtları", kind="information")
        self.assertEqual(status, 201, made)
        flow = self.ok("GET", f"/process_flows/{made['id']}")
        self.assertTrue(flow["code"].startswith("SGC-"))
        status, body = self.flow(source_id=self.olay, target_id=self.problem, name="tekrarlayan OLAY kayıtları")
        self.assertEqual(status, 400, body)                                                          # aynı uçlarda aynı ad
        self.assertIn(flow["code"], body["error"])
        # süreç seçilince dış taraf adı tutulmaz; dış uç büyük/küçük harf duyarsız tekildir
        status, made = self.flow(source_party="Müşteri", source_id=self.olay, target_id=self.degisiklik, name="RFC")
        self.assertEqual(self.ok("GET", f"/process_flows/{made['id']}")["source_party"], None)
        self.assertEqual(self.flow(source_party="Müşteri", target_id=self.olay, name="Olay bildirimi")[0], 201)
        self.assertEqual(self.flow(source_party="MÜŞTERİ", target_id=self.olay, name="olay bildirimi")[0], 400)
        self.assertEqual(self.flow(source_id=self.olay, target_party="Müşteri", name="Olay bildirimi")[0], 201)   # öbür yön ayrı
        self.assertEqual(self.flow(source_id=self.olay, target_id=self.problem, name="X", kind="tanımsız")[0], 400)
        viewer = self.make(role="VIEWER", user="izleyici")
        self.assertEqual(self.call("POST", "/process_flows", {"source_id": self.olay, "target_party": "Müşteri", "name": "Y"}, app=viewer)[0], 403)
        manager = self.make(role="SUPPLIER_MANAGER", user="yonetici")
        self.assertEqual(self.call("POST", "/process_flows", {"source_id": self.olay, "target_party": "Müşteri", "name": "Y"}, app=manager)[0], 403)

    def test_harita_ve_surec_karti(self):
        self.flow(source_party="Müşteri", target_id=self.olay, name="Olay bildirimi", kind="request")
        self.flow(source_id=self.olay, target_id=self.problem, name="Tekrarlayan olay kayıtları")
        self.flow(source_id=self.problem, target_id=self.olay, name="Bilinen hata", kind="information")
        self.flow(source_id=self.problem, target_id=self.degisiklik, name="RFC", kind="request")
        _, off = self.flow(source_id=self.degisiklik, target_party="Müşteri", name="Bakım duyurusu", kind="document")
        self.ok("PATCH", f"/process_flows/{off['id']}", {"active": 0})                               # pasif akış görünmez
        d = self.ok("GET", "/processes-map")
        self.assertEqual(len(d["flows"]), 4)
        self.assertTrue(d["can_edit"])
        self.assertTrue(any(c["clause"] == "8.6.1" for c in d["categories"]))
        self.assertEqual({p["name"]: p["category_id"] for p in d["processes"]}["Olay Yönetimi"], self.cats["8.6.1"])
        # pasif süreçle bağlı akış haritaya girmez
        self.ok("PATCH", f"/processes/{self.degisiklik}", {"active": 0})
        self.assertEqual(len(self.ok("GET", "/processes-map")["flows"]), 3)
        ctx = self.ok("GET", f"/processes/{self.olay}/context")
        self.assertEqual(ctx["category"]["clause"], "8.6.1")
        self.assertEqual(ctx["category"]["parent_clause"], "8.6")
        self.assertEqual(sorted(f["name"] for f in ctx["flows_in"]), ["Bilinen hata", "Olay bildirimi"])
        self.assertEqual([f["name"] for f in ctx["flows_out"]], ["Tekrarlayan olay kayıtları"])
        incoming = {f["name"]: f for f in ctx["flows_in"]}
        self.assertEqual(incoming["Olay bildirimi"]["source_party"], "Müşteri")
        self.assertEqual(incoming["Bilinen hata"]["source_name"], "Problem Yönetimi")
        viewer = self.make(role="VIEWER", user="izleyici")
        self.assertFalse(self.ok("GET", "/processes-map", app=viewer)["can_edit"])
        self.assertEqual(len(self.ok("GET", f"/processes/{self.olay}/context", app=viewer)["flows_in"]), 2)
