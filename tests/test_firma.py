"""K-044: firma modeli. Bir tüzel kişi bir kez kaydedilir; tedarikçi, müşteri, iş ortağı... firmanın ilişkileridir.
Veriler sentetiktir."""
import unittest

from test_tedarik import Base


class FirmaBase(Base):
    def firm(self, name, kinds=None, **extra):
        body = {"name": name, **extra}
        if kinds is not None:
            body["relation_kinds"] = kinds
        return self.ok("POST", "/suppliers", body)["id"]

    def relations(self, firm_id):
        return {r["relation"]: r for r in self.ok("GET", f"/suppliers/{firm_id}/context")["relations"]}


class Iliskiler(FirmaBase):
    def test_bir_firma_birden_cok_iliski(self):
        firm = self.firm("Sentetik Bilişim A.Ş.", "customer,supplier", tax_id="1000000001", owner="ayse")
        record = self.ok("GET", f"/suppliers/{firm}")
        self.assertTrue(record["code"].startswith("FRM-"))
        self.assertEqual(record["relation_kinds"], "supplier,customer")           # sıra sabit: türler listesindeki sıra
        rel = self.relations(firm)
        self.assertEqual(set(rel), {"supplier", "customer"})
        self.assertEqual(rel["supplier"]["owner"], "ayse")
        partner = self.ok("POST", "/firm_relations", {"supplier_id": firm, "relation": "partner", "owner": "deniz",
                                                      "start_date": "2026-01-15", "note": "Ortak teklif"})["id"]
        self.assertEqual(self.ok("GET", f"/suppliers/{firm}")["relation_kinds"], "supplier,customer,partner")
        # aynı türden ikinci ilişki yok; tür ve firma değişmez; ilişki silinmez, sona erer
        self.assertEqual(self.call("POST", "/firm_relations", {"supplier_id": firm, "relation": "partner"})[0], 400)
        self.assertEqual(self.call("PATCH", f"/firm_relations/{partner}", {"relation": "dealer"})[0], 400)
        self.assertEqual(self.call("DELETE", f"/firm_relations/{partner}")[0], 404)
        ended = self.ok("PATCH", f"/firm_relations/{partner}", {"status": "ended"})
        self.assertTrue(ended["end_date"])                                          # bitiş tarihi kendiliğinden
        self.assertEqual(self.ok("GET", f"/suppliers/{firm}")["relation_kinds"], "supplier,customer")
        self.assertEqual(self.call("PATCH", f"/firm_relations/{partner}", {"end_date": "2025-01-01"})[0], 400)
        # liste süzgeci sürmekte olan ilişkiye göre
        self.assertEqual([f["id"] for f in self.ok("GET", "/suppliers?relation=customer")], [firm])
        self.assertEqual(self.ok("GET", "/suppliers?relation=partner"), [])

    def test_eski_istemci_ve_dogrulama(self):
        legacy = self.firm("Sentetik Eski İstemci A.Ş.")                          # ilişki verilmezse tedarikçi
        self.assertEqual(set(self.relations(legacy)), {"supplier"})
        status, body = self.call("POST", "/suppliers", {"name": "X", "relation_kinds": "supplier,vendor"})
        self.assertEqual(status, 400)
        self.assertIn("vendor", body["error"])
        status, body = self.call("POST", "/suppliers", {"name": "Y", "relation_kinds": "other"})
        self.assertEqual(status, 400)                                              # "diğer" açıklama ister
        other = self.firm("Sentetik Kiraya Veren A.Ş.", "other", description="Genel müdürlük binası kiraya veren")
        self.assertEqual(self.relations(other)["other"]["note"], "Genel müdürlük binası kiraya veren")
        self.assertEqual(self.call("PATCH", f"/suppliers/{legacy}", {"relation_kinds": "customer"})[0], 400)
        turkish = self.firm("Sentetik Türkçe Ad A.Ş.", "Müşteri, iş ortağı")         # Excel'den Türkçe ad gelebilir
        self.assertEqual(self.ok("GET", f"/suppliers/{turkish}")["relation_kinds"], "customer,partner")

    def test_ayni_firma_iki_kez_girilmez(self):
        first = self.firm("Örnek Danışmanlık A.Ş.", "consultant")
        status, body = self.call("POST", "/suppliers", {"name": "ÖRNEK DANIŞMANLIK A.Ş.", "relation_kinds": "supplier"})
        self.assertEqual(status, 400)
        self.assertIn(self.ok("GET", f"/suppliers/{first}")["code"], body["error"])
        # farklı vergi numaralı aynı adlı iki kurum ayrı tüzel kişidir
        a = self.firm("Sentetik Ortak Ad A.Ş.", tax_id="2000000001")
        b = self.firm("Sentetik Ortak Ad A.Ş.", tax_id="2000000002")
        self.assertNotEqual(a, b)
        self.assertEqual(self.call("POST", "/suppliers", {"name": "Başka", "tax_id": "2000000001"})[0], 409)
        self.assertEqual(self.call("PATCH", f"/suppliers/{first}", {"name": "Sentetik Eski İstemci"})[0], 200)


class TedarikciIliskisi(FirmaBase):
    def test_durum_yasam_dongusunden_gelir(self):
        firm = self.firm("Sentetik Bulut A.Ş.", "supplier,customer", status="prospect")
        self.assertEqual(self.relations(firm)["supplier"]["status"], "prospect")
        supplier_rel = self.relations(firm)["supplier"]["id"]
        self.assertEqual(self.call("PATCH", f"/firm_relations/{supplier_rel}", {"status": "ended"})[0], 400)
        self.ok("POST", f"/suppliers/{firm}/tier", {"criteria": ["system_access"]})       # K-064 ön koşulları
        self.ok("PATCH", f"/suppliers/{firm}", {"status": "active", "owner": "ayse"})
        self.assertEqual(self.relations(firm)["supplier"]["status"], "active")
        self.ok("PATCH", f"/suppliers/{firm}", {"status": "offboarding", "status_reason": "Hizmet sona eriyor"})
        self.ok("PATCH", f"/suppliers/{firm}", {"status": "terminated", "status_reason": "Çıkış tamamlandı"})
        rel = self.relations(firm)["supplier"]
        self.assertEqual((rel["status"], bool(rel["end_date"])), ("ended", True))
        self.assertEqual(self.ok("GET", f"/suppliers/{firm}")["relation_kinds"], "customer")
        self.ok("PATCH", f"/suppliers/{firm}", {"status": "prospect"})             # yeniden başlarsa bitiş silinir
        rel = self.relations(firm)["supplier"]
        self.assertEqual((rel["status"], rel["end_date"]), ("prospect", None))
        self.assertEqual(len(rel["periods"]), 1)                                    # önceki dönem geçmişte (FRM-AN-09)

    def test_angajman_ve_sayimlar_yalnizca_tedarikci(self):
        unit = self.ok("POST", "/org_units", {"name": "Bilgi Teknolojileri"})["id"]
        item = self.ok("POST", "/catalog_items", {"name": "Barındırma"})["id"]
        supplier = self.firm("Sentetik Tedarikçi A.Ş.", "supplier", tier="critical", owner="ayse")
        customer = self.firm("Sentetik Müşteri A.Ş.", "customer", tier="critical")
        status, body = self.call("POST", "/engagements", {"supplier_id": customer, "catalog_item_id": item, "org_unit_id": unit})
        self.assertEqual(status, 400)
        self.assertIn("tedarikçi ilişkisi", body["error"])
        self.ok("POST", "/engagements", {"supplier_id": supplier, "catalog_item_id": item, "org_unit_id": unit})
        summary = self.ok("GET", "/dashboard/summary")["suppliers"]
        self.assertEqual((summary["total"], summary["firms"], summary["without_owner"]), (1, 2, 0))
        self.assertEqual(sum(t["count"] for t in summary["by_tier"]), 1)
        self.assertEqual([i["supplier_id"] for i in self.ok("GET", "/schedule")["items"]
                          if i["supplier_id"] == customer], [])
        # anket hedefi "tüm kritik tedarikçiler" müşteri firmayı almaz
        template = self.ok("POST", "/survey_templates", {"name": "Memnuniyet", "purpose": "satisfaction"})["id"]
        campaign = self.ok("POST", "/survey_campaigns", {"template_id": template, "name": "2026", "subject": "supplier",
                                                         "owner": "dev"})["id"]
        self.assertEqual(self.ok("POST", f"/survey_campaigns/{campaign}/targets", {"tier": "critical"}),
                         {"added": 1, "skipped": 0})


    def test_tedarikciye_ozgu_kayitlar_sunucuda_denetlenir(self):
        supplier = self.firm("Sentetik Kargo A.Ş.", "supplier")
        partner = self.firm("Sentetik Ortak Girişim A.Ş.", "partner")
        event = {"event_type": "incident", "occurred_at": "2026-11-02T09:00:00+00:00", "description": "Gecikme"}
        status, body = self.call("POST", "/performance_events", {**event, "supplier_id": partner})
        self.assertEqual(status, 400)
        self.assertIn("Performans olayı yalnızca tedarikçi", body["error"])
        mcp = {"X-API-Key": "k" * 40}                                                 # MCP de aynı kurala tabi
        self.assertEqual(self.call("POST", "/performance_events", {**event, "supplier_id": partner, "source": "mcp"},
                                   headers=mcp)[0], 400)
        made = self.ok("POST", "/performance_events", {**event, "supplier_id": supplier})["id"]
        self.assertEqual(self.call("PATCH", f"/performance_events/{made}", {"supplier_id": partner})[0], 400)
        status, body = self.call("POST", "/performance_reviews", {"supplier_id": partner, "period_start": "2026-01-01",
                                                                   "period_end": "2026-06-30"})
        self.assertEqual(status, 400)
        self.assertIn("tedarikçi ilişkisi", body["error"])

    def test_sonradan_eklenen_tedarikci_iliskisi(self):
        customer = self.firm("Sentetik Perakende Zinciri A.Ş.", "customer", tier="critical", segment="strategic")
        record = self.ok("GET", f"/suppliers/{customer}")
        self.assertEqual(record["tier"], "standard")                                  # tedarikçi değil: alan yazılmaz
        status, body = self.call("PATCH", f"/suppliers/{customer}", {"tier": "critical"})
        self.assertEqual(status, 400)
        self.assertIn("tedarikçi ilişkisi", body["error"])
        with self.db() as db:                                                           # firma yıllar önce açılmış
            db.execute("UPDATE tdr_suppliers SET created_at='2020-01-01T08:00:00+00:00' WHERE id=?", (customer,))
        self.assertEqual(self.call("POST", "/firm_relations", {"supplier_id": customer, "relation": "supplier",
                                                               "status": "ended"})[0], 400)
        self.ok("POST", "/firm_relations", {"supplier_id": customer, "relation": "supplier", "status": "prospect"})
        self.assertEqual(self.ok("GET", f"/suppliers/{customer}")["status"], "prospect")
        self.assertEqual(self.relations(customer)["supplier"]["status"], "prospect")
        self.ok("POST", f"/suppliers/{customer}/tier", {"criteria": ["critical_service", "personal_data",
                                                                    "system_access"]})      # K-064: dayanak
        self.ok("PATCH", f"/suppliers/{customer}", {"status": "active", "owner": "ayse"})
        self.assertEqual(self.relations(customer)["supplier"]["status"], "active")
        review = [i for i in self.ok("GET", "/schedule?all=1")["items"]
                  if i["supplier_id"] == customer and i["kind"] == "review"]
        self.assertEqual(len(review), 1)
        self.assertNotEqual(review[0]["state"], "overdue")                           # taban: ilişkinin başlangıcı
        self.assertGreater(review[0]["days"], 150)

    def test_firma_360_alt_listeleri_kaynak_iznine_tabi(self):
        firm = self.firm("Sentetik Gizlilik A.Ş.", "supplier")
        self.ok("POST", "/supplier_contacts", {"supplier_id": firm, "name": "Örnek Kişi", "email": "kisi@ornek.test"})
        self.assertEqual(len(self.ok("GET", f"/suppliers/{firm}/context")["contacts"]), 1)
        ctx = self.ok("GET", f"/suppliers/{firm}/context", headers={"X-API-Key": "k" * 40})
        self.assertEqual((ctx["contacts"], ctx["responsibilities"]), ([], []))      # MCP kişi verisi görmez
        self.assertEqual(ctx["name"], "Sentetik Gizlilik A.Ş.")


class SirketBagi(FirmaBase):
    def test_musteri_sirketi_firmaya_baglanir(self):
        existing = self.firm("Sentetik Banka A.Ş.", "supplier")                    # aynı kurum önce tedarikçi olarak girilmiş
        company = self.ok("POST", "/companies", {"name": "Sentetik Banka A.Ş.", "kind": "customer"})["id"]
        self.assertEqual(self.ok("GET", f"/companies/{company}")["firm_id"], existing)
        self.assertEqual(set(self.relations(existing)), {"supplier", "customer"})
        fresh = self.ok("POST", "/companies", {"name": "Sentetik Sigorta A.Ş.", "kind": "customer", "tax_id": "3000000001"})["id"]
        firm_id = self.ok("GET", f"/companies/{fresh}")["firm_id"]
        firm = self.ok("GET", f"/suppliers/{firm_id}")
        self.assertEqual((firm["name"], firm["tax_id"], firm["relation_kinds"]), ("Sentetik Sigorta A.Ş.", "3000000001", "customer"))
        ctx = self.ok("GET", f"/suppliers/{firm_id}/context")
        self.assertEqual([c["id"] for c in ctx["companies"]], [fresh])
        # bir firma tek şirkete bağlanır; kendi grup şirketimiz bağlanırsa grup şirketi ilişkisi
        status, body = self.call("POST", "/companies", {"name": "Başka ad", "kind": "customer", "firm_id": existing})
        self.assertEqual(status, 400)
        group = self.firm("Sentetik Grup BT A.Ş.", "supplier")
        own = self.ok("POST", "/companies", {"name": "Sentetik Grup BT A.Ş.", "kind": "own", "firm_id": group})["id"]
        self.assertEqual(set(self.relations(group)), {"supplier", "group_company"})
        self.assertEqual(self.ok("GET", f"/companies/{own}")["firm_id"], group)

    def test_gecis_veri_silmeden_baglar(self):
        from tedarik.db import one, rows
        from tedarik.modules import firms
        with self.db() as db:                                                       # geçiş öncesi biçimde kayıtlar
            for code, name, status, tax in (("TED-0001", "Sentetik Eski A.Ş.", "active", "4000000001"),
                                            ("TED-0002", "Sentetik Biten A.Ş.", "terminated", None),
                                            ("TED-0003", "Sentetik Perakende A.Ş.", "active", "4000000003")):
                db.execute("INSERT INTO tdr_suppliers (code, name, status, tier, tax_id, created_at) VALUES (?,?,?,?,?,?)",
                           (code, name, status, "standard", tax, "2024-03-01T08:00:00+00:00"))
            for code, name, kind, tax in (("SRK-0101", "Sentetik Perakende", "customer", "4000000003"),
                                          ("SRK-0102", "Sentetik Yeni Müşteri A.Ş.", "customer", None),
                                          ("SRK-0103", "Sentetik Holding", "own", "4999999999")):
                db.execute("INSERT INTO tdr_companies (code, name, kind, tax_id, created_at) VALUES (?,?,?,?,?)",
                           (code, name, kind, tax, "2024-03-01T08:00:00+00:00"))
            firms.backfill(db)
            firms.backfill(db)                                                      # ikinci çalıştırma bir şey değiştirmez
            rel = {r["code"]: r for r in rows(db, """SELECT s.code, s.relation_kinds, r.relation, r.status, r.start_date,
                r.end_date FROM tdr_suppliers s JOIN tdr_firm_relations r ON r.supplier_id=s.id WHERE r.relation='supplier'""")}
            self.assertEqual((rel["TED-0001"]["status"], str(rel["TED-0001"]["start_date"])[:10]), ("active", "2024-03-01"))
            self.assertEqual((rel["TED-0002"]["status"], rel["TED-0002"]["relation_kinds"]), ("ended", None))
            self.assertTrue(rel["TED-0002"]["end_date"])
            linked = one(db, "SELECT s.code, s.relation_kinds FROM tdr_companies c JOIN tdr_suppliers s ON s.id=c.firm_id "
                             "WHERE c.code='SRK-0101'")
            self.assertEqual((linked["code"], linked["relation_kinds"]), ("TED-0003", "supplier,customer"))   # VKN ile
            created = one(db, "SELECT s.code, s.relation_kinds, s.description FROM tdr_companies c JOIN tdr_suppliers s "
                              "ON s.id=c.firm_id WHERE c.code='SRK-0102'")
            self.assertEqual(created["relation_kinds"], "customer")
            self.assertIn("SRK-0102", created["description"])
            self.assertIsNone(one(db, "SELECT firm_id FROM tdr_companies WHERE code='SRK-0103'")["firm_id"])
            self.assertEqual(one(db, "SELECT COUNT(*) AS n FROM tdr_firm_relations")["n"], 5)


    def test_belirsiz_eslesmede_firma_acilmaz(self):
        first = self.firm("Sentetik Ortak Hizmetler A.Ş.", "supplier", tax_id="5000000001")
        second = self.firm("Sentetik Ortak Hizmetler A.Ş.", "dealer", tax_id="5000000002")   # farklı tüzel kişi
        company = self.ok("POST", "/companies", {"name": "Sentetik Ortak Hizmetler A.Ş.", "kind": "customer"})["id"]
        self.assertIsNone(self.ok("GET", f"/companies/{company}")["firm_id"])          # hangisi olduğu elle seçilir
        self.assertEqual(len(self.ok("GET", "/suppliers")), 2)
        check = next(x for x in self.ok("GET", "/health-check")["checks"] if x["key"] == "customer_companies_no_firm")
        self.assertEqual([i["id"] for i in check["items"]], [company])
        self.ok("PATCH", f"/companies/{company}", {"firm_id": second})
        self.assertEqual(set(self.relations(second)), {"dealer", "customer"})
        self.assertNotIn("customer", self.relations(first))

    def test_gecis_belirsiz_ve_grup_sirketi(self):
        from tedarik.db import one
        from tedarik.modules import firms
        with self.db() as db:
            for code, name, tax in (("TED-0011", "Sentetik Holding", None), ("TED-0012", "Sentetik Çift A.Ş.", "6000000001"),
                                    ("TED-0013", "Sentetik Çift A.Ş.", "6000000002")):
                db.execute("INSERT INTO tdr_suppliers (code, name, status, tier, tax_id, created_at) VALUES (?,?,?,?,?,?)",
                           (code, name, "active", "standard", tax, "2024-03-01T08:00:00+00:00"))
            for code, name, kind, tax in (("SRK-0111", "Sentetik Holding", "own", "6999999999"),
                                          ("SRK-0112", "Sentetik Çift A.Ş.", "customer", None)):
                db.execute("INSERT INTO tdr_companies (code, name, kind, tax_id, created_at) VALUES (?,?,?,?,?)",
                           (code, name, kind, tax, "2024-03-01T08:00:00+00:00"))
            firms.backfill(db)                                                     # belirsiz eşleşme göçü durdurmaz
            self.assertIsNone(one(db, "SELECT firm_id FROM tdr_companies WHERE code='SRK-0111'")["firm_id"])  # yalnızca VKN
            self.assertIsNone(one(db, "SELECT firm_id FROM tdr_companies WHERE code='SRK-0112'")["firm_id"])
            self.assertEqual(one(db, "SELECT COUNT(*) AS n FROM tdr_suppliers")["n"], 3)


class Yetki(FirmaBase):
    def test_iliski_yazma_yetkisi(self):
        firm = self.firm("Sentetik Yetki A.Ş.", "supplier")
        body = {"supplier_id": firm, "relation": "customer"}
        for role in ("VIEWER", "UNIT_USER", "AUDITOR"):
            app = self.make(role=role, user=role.lower())
            self.assertEqual(self.call("POST", "/firm_relations", body, app=app)[0], 403, role)
            self.assertEqual(self.call("GET", f"/suppliers/{firm}/context", app=app)[0], 200, role)
        manager = self.make(role="SUPPLIER_MANAGER", user="tm")
        self.assertEqual(self.call("POST", "/firm_relations", body, app=manager)[0], 201)
        with self.db() as db:
            from tedarik.db import rows
            logged = rows(db, "SELECT method FROM tdr_audit_log WHERE object_type='firm_relations'")
        self.assertTrue(logged)


if __name__ == "__main__":
    unittest.main()
