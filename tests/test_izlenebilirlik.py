"""K-043: ilişki türleri rehberi, madde ilişkisinin etkisi ve standart → madde → kontrol → hedef → risk izlenebilirliği.
Veriler sentetiktir."""
import importlib.util
import unittest
from datetime import date, timedelta

from test_tedarik import Base


class IzBase(Base):
    def setUp(self):
        super().setUp()
        self.a = self.ok("POST", "/standards", {"code": "STD-A", "name": "Sentetik A", "version": "1"})["id"]
        self.b = self.ok("POST", "/standards", {"code": "STD-B", "name": "Sentetik B", "version": "1"})["id"]
        mk = lambda std, code, title, **kw: self.ok("POST", "/clauses", {"standard_id": std, "code": code, "title": title, **kw})["id"]
        self.bolum = mk(self.a, "5", "Kuruluş kontrolleri", clause_type="category")
        self.a10 = mk(self.a, "5.10", "Yedekleme", parent_id=self.bolum)
        self.a2 = mk(self.a, "5.2", "Erişim gözden geçirme", parent_id=self.bolum)
        self.a3 = mk(self.a, "5.3", "Kayıt saklama", parent_id=self.bolum)
        self.a4 = mk(self.a, "5.4", "Fiziksel güvenlik", parent_id=self.bolum)
        self.b1 = mk(self.b, "3.1", "Yedek ve geri yükleme")
        self.ok("PATCH", f"/clauses/{self.a4}", {"applicable": 0, "justification": "Veri merkezi dış kaynakta"})
        self.ctl = self.ok("POST", "/controls", {"name": "Günlük yedek doğrulaması", "owner": "ayse", "frequency": "daily"})["id"]
        self.ctl2 = self.ok("POST", "/controls", {"name": "Çeyreklik erişim incelemesi", "owner": "mehmet"})["id"]
        self.obj = self.ok("POST", "/objectives", {"name": "Veriler geri yüklenebilir"})["id"]
        self.risk = self.ok("POST", "/supplier_risks", {
            "title": "Yedekten dönülemez", "category": "operational", "owner": "ayse", "entity_name": "Muhasebe",
            "likelihood": 3, "impact": 5, "review_date": (date.today() + timedelta(days=30)).isoformat()})["id"]
        self.ok("POST", f"/controls/{self.ctl}/links", {"clauses": [self.a10, self.b1], "objectives": [self.obj]})
        self.ok("POST", f"/controls/{self.ctl2}/links", {"clauses": [self.a2]})
        self.ok("POST", f"/objectives/{self.obj}/risks", {"risk_ids": [self.risk]})
        self.auditor = self.make(role="AUDITOR", user="denetci")


class IliskiRehberi(IzBase):
    def test_rehber_hesapla_tutarli(self):
        guide = self.ok("GET", "/clause_links/guide")
        by = {r["relation"]: r for r in guide["relations"]}
        self.assertEqual(list(by), ["equivalent", "subset", "superset", "intersects", "related"])
        self.assertEqual((by["subset"]["forward"], by["subset"]["backward"]), ("certain", "possible"))
        self.assertEqual((by["superset"]["forward"], by["superset"]["backward"]), ("possible", "certain"))
        self.assertTrue(by["intersects"]["grouped"])
        self.assertFalse(by["related"]["grouped"])
        for r in guide["relations"]:
            self.assertTrue(r["meaning"] and r["when"] and r["example"], r["relation"])
        self.assertEqual(len(guide["purpose"]), 3)

    def test_iliski_basina_etki(self):
        self.ok("POST", "/clause_links", {"from_clause_id": self.a3, "to_clause_id": self.b1, "relation": "subset"})
        self.ok("POST", "/clause_links", {"from_clause_id": self.a2, "to_clause_id": self.b1, "relation": "related"})
        self.ok("POST", "/findings", {"title": "Geri yükleme testi yok", "clause_id": self.b1, "severity": "high", "due_date": "2099-01-31"})
        links = {l["clause_id"]: l for l in self.ok("GET", f"/clauses/{self.b1}/context")["relations"]["links"]}
        # B 3.1'den bakınca A 5.3 alt kümesi değil, üst küme ilişkisidir: B'deki bulgu A 5.3'ü olası etkiler
        self.assertEqual(links[self.a3]["relation"], "superset")
        self.assertEqual((links[self.a3]["forward"], links[self.a3]["backward"]), ("possible", "certain"))
        self.assertTrue(links[self.a3]["grouped"])
        self.assertFalse(links[self.a2]["grouped"])
        from_a = {l["clause_id"]: l for l in self.ok("GET", f"/clauses/{self.a3}/context")["relations"]["links"]}
        self.assertEqual(from_a[self.b1]["open_findings"], 1)       # karşı maddedeki açık bulgu
        self.assertEqual(from_a[self.b1]["audits"], 0)


class Izlenebilirlik(IzBase):
    def test_zincir_ve_bosluklar(self):
        d = self.ok("GET", f"/standards/{self.a}/traceability")
        self.assertEqual([r["code"] for r in d["rows"]], ["5.2", "5.3", "5.4", "5.10"])   # bölüm başlığı satır değildir
        rows = {r["code"]: r for r in d["rows"]}
        full = rows["5.10"]
        self.assertEqual([k["id"] for k in full["controls"]], [self.ctl])
        self.assertEqual([o["id"] for o in full["objectives"]], [self.obj])
        self.assertEqual([(r["id"], len(r["via"])) for r in full["risks"]], [(self.risk, 1)])
        self.assertEqual(full["gaps"], ["untested"])
        self.assertEqual(rows["5.2"]["gaps"], ["no_objective", "no_risk", "untested"])
        self.assertEqual(rows["5.3"]["gaps"], ["no_control"])
        self.assertEqual(rows["5.4"]["gaps"], [])                       # kapsam dışı boşluk sayılmaz
        s = d["summary"]
        self.assertEqual((s["clauses"], s["applicable"], s["covered"], s["no_control"]), (4, 3, 2, 1))
        self.assertFalse(d["risks_hidden"])

    def test_sonuc_ve_bulgu_yansir(self):
        auditor = self.auditor
        self.assertEqual(self.call("POST", "/executions", {"control_id": self.ctl, "status": "fail",
                                                           "details": "Bir gece yedek alınmamış", "sample_size": 5,
                                                           "exceptions": 1}, app=auditor)[0], 201)
        self.ok("POST", "/findings", {"title": "Yedek eksik", "control_id": self.ctl, "severity": "medium"})
        expected = [f for f in self.ok("GET", "/findings") if f["control_id"] == self.ctl and f["status"] in ("open", "in_progress")]
        self.assertGreaterEqual(len(expected), 1)
        rows = {r["code"]: r for r in self.ok("GET", f"/standards/{self.a}/traceability")["rows"]}
        self.assertEqual(rows["5.10"]["gaps"], ["failing"])
        self.assertEqual(rows["5.10"]["controls"][0]["last_status"], "fail")
        self.assertEqual(rows["5.10"]["open_findings"], len(expected))
        self.assertEqual(rows["5.2"]["open_findings"], 0)

    def test_disa_aktarim(self):
        status, raw = self.call("GET", f"/standards/{self.a}/traceability?format=csv")
        self.assertEqual(status, 200)
        text = raw.content.decode("utf-8-sig")
        lines = text.strip().splitlines()
        self.assertTrue(lines[0].startswith("Standart;Madde;Madde başlığı;Uygulanabilir;Kontrol kodu"))
        self.assertEqual(len(lines), 5)                                  # başlık + 4 madde (her biri en çok bir kontrol)
        self.assertIn("Veriler geri yüklenebilir", text)
        self.assertIn("Yedekten dönülemez", text)
        self.assertIn("Kontrol yok", text)
        status, raw = self.call("GET", f"/standards/{self.a}/traceability?format=xlsx")
        if importlib.util.find_spec("defusedxml"):
            self.assertEqual(status, 200)
            self.assertTrue(raw.content.startswith(b"PK"))
        else:                                          # paketsiz kurulum (CI SQLite işi): Excel yerine CSV önerilir
            self.assertEqual(status, 400)
            self.assertIn("CSV", raw["error"])
        self.assertEqual(self.call("GET", f"/standards/{self.a}/traceability?format=pdf")[0], 400)

    def test_formul_enjeksiyonu_onlenir(self):
        self.ok("POST", "/clauses", {"standard_id": self.a, "code": "5.9", "title": "=HYPERLINK(\"x\")"})
        text = self.call("GET", f"/standards/{self.a}/traceability?format=csv")[1].content.decode("utf-8-sig")
        self.assertIn('"\'=HYPERLINK', text)
        self.assertNotIn(';"=HYPERLINK', text)

    def test_yetki(self):
        self.assertEqual(self.call("GET", f"/standards/{self.a}/traceability", app=self.auditor)[0], 200)
        supplier = self.make(role="SUPPLIER_MANAGER", user="tm")
        status, _ = self.call("GET", f"/standards/{self.a}/traceability", app=supplier)
        self.assertIn(status, (200, 403))
        self.assertEqual(self.call("GET", "/standards/99999/traceability")[0], 404)


if __name__ == "__main__":
    unittest.main()
