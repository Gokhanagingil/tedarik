"""Bölüm 02 [Eksik] açık noktaları (K-064): ana veri hiyerarşisi ve tekilliği, ürün/hizmet kullanımı, ilişki dönemleri,
şirket-firma bağı, VKN, firma birleştirme, aktarım, tedarikçi yaşam döngüsü, çıkış listesi, kritiklik dayanağı,
angajman ve sözleşme tarihleri, müşteri şirketi, kişiler, kaynak sistem eşlemeleri ve kaynak bulma. Veri sentetiktir."""
import base64
import importlib.util
import json
import unittest
from datetime import date, timedelta

from test_tedarik import Base

from tedarik.auth import Principal

HAS_XLSX = bool(importlib.util.find_spec("defusedxml"))
SYSTEM = Principal("system", "ADMIN", "system", "Zamanlanmış görev")


def day(offset):
    return (date.today() + timedelta(days=offset)).isoformat()


class B02(Base):
    def firm(self, name, kinds=None, app=None, **extra):
        body = {"name": name, **extra}
        if kinds is not None:
            body["relation_kinds"] = kinds
        return self.ok("POST", "/suppliers", body, app=app)["id"]

    def masters(self):
        unit = self.ok("POST", "/org_units", {"name": "Sentetik Bilgi Teknolojileri"})["id"]
        item = self.ok("POST", "/catalog_items", {"name": "Sentetik Barındırma"})["id"]
        return unit, item

    def engagement(self, supplier, unit, item, **extra):
        return self.ok("POST", "/engagements", {"supplier_id": supplier, "catalog_item_id": item, "org_unit_id": unit,
                                                "business_owner": "ayse", **extra})["id"]

    def set_policy(self, code, value):
        with self.db() as db:
            db.execute("UPDATE tdr_policies SET value_json=? WHERE code=?", (json.dumps(value), code))

    def check(self, key):
        return next(c for c in self.ok("GET", "/health-check")["checks"] if c["key"] == key)

    def audits(self, method, object_type, object_id):
        with self.db() as db:
            return [json.loads(r["changes_json"] or "{}") for r in db.execute(
                "SELECT changes_json FROM tdr_audit_log WHERE method=? AND object_type=? AND object_id=? ORDER BY id",
                (method, object_type, str(object_id))).fetchall()]          # object_id TEXT (PostgreSQL)

    def activate(self, firm):
        """Varsayılan ön koşullar (ilişki sahibi, kritiklik dayanağı) karşılanmış Aktif tedarikçi."""
        self.ok("POST", f"/suppliers/{firm}/tier", {"criteria": ["system_access"]})
        return self.ok("PATCH", f"/suppliers/{firm}", {"status": "active", "owner": "ayse"})


class AnaVeri(B02):
    """FRM-AN-01, 03, 05, 26."""

    def test_birim_ve_sirket_hiyerarsisinde_dongu_yok(self):                             # FRM-AN-01
        top = self.ok("POST", "/org_units", {"name": "Sentetik Genel Müdürlük"})["id"]
        child = self.ok("POST", "/org_units", {"name": "Sentetik Alt Birim", "parent_id": top})["id"]
        status, body = self.call("PATCH", f"/org_units/{top}", {"parent_id": child})
        self.assertEqual(status, 400)
        self.assertIn("alt biriminin", body["error"])
        self.assertEqual(self.call("PATCH", f"/org_units/{top}", {"parent_id": top})[0], 400)
        holding = self.ok("POST", "/companies", {"name": "Sentetik Holding", "kind": "own"})["id"]
        sub = self.ok("POST", "/companies", {"name": "Sentetik Bağlı Şirket", "kind": "own", "parent_id": holding})["id"]
        status, body = self.call("PATCH", f"/companies/{holding}", {"parent_id": sub})
        self.assertEqual(status, 400)
        self.assertIn("bağlı şirketinin", body["error"])

    def test_pasif_ana_veri_yeni_baga_secilmez_var_olan_bag_korunur(self):                # FRM-AN-03
        unit, item = self.masters()
        supplier = self.firm("Sentetik Pasif Bağ A.Ş.")
        engagement = self.engagement(supplier, unit, item)
        spare = self.ok("POST", "/org_units", {"name": "Sentetik Yedek Birim"})["id"]
        self.ok("POST", f"/engagements/{engagement}/users", {"org_unit_ids": [spare]})
        kind = self.ok("POST", "/supplier_types", {"name": "Sentetik Tip"})["id"]
        self.ok("POST", f"/suppliers/{supplier}/types", {"type_ids": [kind]})
        for res, rid in (("org_units", unit), ("catalog_items", item), ("org_units", spare), ("supplier_types", kind)):
            self.ok("PATCH", f"/{res}/{rid}", {"active": 0})
        status, body = self.call("POST", "/engagements", {"supplier_id": supplier, "catalog_item_id": item,
                                                         "org_unit_id": unit, "business_owner": "ayse"})
        self.assertEqual(status, 400)
        self.assertIn("pasif", body["error"])
        self.ok("PATCH", f"/engagements/{engagement}", {"description": "Var olan bağ korunur"})
        self.ok("POST", f"/engagements/{engagement}/users", {"org_unit_ids": [spare]})      # var olan bağ kalır
        self.assertEqual(self.ok("GET", f"/engagements/{engagement}/users")["org_unit_ids"], [spare])
        other = self.ok("POST", "/org_units", {"name": "Sentetik Pasif İkinci"})["id"]
        self.ok("PATCH", f"/org_units/{other}", {"active": 0})
        status, body = self.call("POST", f"/engagements/{engagement}/users", {"org_unit_ids": [spare, other]})
        self.assertEqual(status, 400)
        self.assertIn("Pasif birim", body["error"])
        self.ok("POST", f"/suppliers/{supplier}/types", {"type_ids": [kind]})
        fresh = self.firm("Sentetik Yeni Tipli A.Ş.")
        self.assertEqual(self.call("POST", f"/suppliers/{fresh}/types", {"type_ids": [kind]})[0], 400)

    def test_urun_ve_tip_adi_harf_katlamali_tekil(self):                                 # FRM-AN-05
        first = self.ok("GET", "/catalog_items/" + str(self.ok("POST", "/catalog_items",
                                                              {"name": "Sentetik İnternet Hizmeti"})["id"]))
        status, body = self.call("POST", "/catalog_items", {"name": "  SENTETİK internet   hizmeti "})
        self.assertEqual(status, 400)
        self.assertIn(first["code"], body["error"])
        self.ok("POST", "/supplier_types", {"name": "Sentetik Lojistik"})
        status, body = self.call("POST", "/supplier_types", {"name": "sentetik LOJİSTİK"})
        self.assertEqual(status, 400)
        other = self.ok("POST", "/catalog_items", {"name": "Sentetik Başka Hizmet"})["id"]
        self.assertEqual(self.call("PATCH", f"/catalog_items/{other}", {"name": "Sentetik internet hizmeti"})[0], 400)

    def test_kullanan_birim_izinde_onceki_ve_yeni_liste(self):                           # FRM-AN-26
        unit, item = self.masters()
        engagement = self.engagement(self.firm("Sentetik İz A.Ş."), unit, item)
        a = self.ok("POST", "/org_units", {"name": "Sentetik A Birimi"})["id"]
        b = self.ok("POST", "/org_units", {"name": "Sentetik B Birimi"})["id"]
        self.ok("POST", f"/engagements/{engagement}/users", {"org_unit_ids": [a]})
        self.ok("POST", f"/engagements/{engagement}/users", {"org_unit_ids": [b]})
        last = self.audits("MAP", "engagements", engagement)[-1]
        self.assertEqual((last["önceki"]["org_unit_ids"], last["yeni"]["org_unit_ids"]), ([a], [b]))
        self.assertEqual((last["eklenen"], last["çıkarılan"]), ([b], [a]))


class Kullanim(B02):
    """FRM-AN-04: ürün/hizmet kullanımı ekranı ve Excel."""

    def test_filtre_arama_ve_excel(self):
        unit, item = self.masters()
        supplier = self.firm("Sentetik Kullanım A.Ş.")
        live = self.engagement(supplier, unit, item)
        other = self.ok("POST", "/catalog_items", {"name": "Sentetik Danışmanlık"})["id"]
        ended = self.engagement(supplier, unit, other, start_date=day(-60))
        self.ok("PATCH", f"/engagements/{ended}", {"status": "ended"})
        self.assertEqual({r["engagement_id"] for r in self.ok("GET", "/reports/usage")}, {live, ended})
        self.assertEqual([r["engagement_id"] for r in self.ok("GET", "/reports/usage?status=open")], [live])
        self.assertEqual([r["engagement_id"] for r in self.ok("GET", "/reports/usage?q=danışmanlık")], [ended])
        if not HAS_XLSX:
            return
        from tedarik.vendor import xlsx_io
        status, reply = self.call("GET", "/reports/usage?format=xlsx&status=open")
        self.assertEqual(status, 200)
        sheet = xlsx_io.read_xlsx(reply.content)["Ürün-hizmet kullanımı"]
        self.assertEqual(sheet[0][:2], ["Ürün / hizmet kodu", "Ürün / hizmet"])
        self.assertEqual(len(sheet), 2)
        with self.db() as db:
            self.assertTrue(db.execute("SELECT 1 FROM tdr_audit_log WHERE method='EXPORT' AND object_type='usage_report'")
                            .fetchone())
        key = self.app.dispatch("GET", "/api/tdr/reports/usage?format=xlsx", {"X-API-Key": "k" * 40}, b"")[0]
        self.assertIn(key, (401, 403))


class Iliskiler(B02):
    """FRM-AN-09, 11, 12, 37."""

    def test_yeniden_baslatilan_iliskinin_donemi_saklanir(self):                         # FRM-AN-09
        firm = self.firm("Sentetik Ortak A.Ş.", "partner")
        rel = self.ok("GET", f"/suppliers/{firm}/context")["relations"][0]
        self.ok("PATCH", f"/firm_relations/{rel['id']}", {"start_date": day(-400), "owner": "deniz"})
        self.ok("PATCH", f"/firm_relations/{rel['id']}", {"status": "ended", "end_date": day(-30)})
        again = self.ok("PATCH", f"/firm_relations/{rel['id']}", {"status": "active"})
        self.assertIsNone(again["end_date"])
        self.assertEqual(again["start_date"], date.today().isoformat())
        rel = self.ok("GET", f"/suppliers/{firm}/context")["relations"][0]
        self.assertEqual([(p["start_date"], p["end_date"], p["owner"]) for p in rel["periods"]],
                         [(day(-400), day(-30), "deniz")])
        period = rel["periods"][0]["id"]
        self.assertGreaterEqual(self.call("PATCH", f"/firm_relation_periods/{period}", {"note": "x"})[0], 400)
        with self.db() as db, self.assertRaises(Exception):
            db.execute("UPDATE tdr_firm_relation_periods SET note='x' WHERE id=?", (period,))

    def test_sirket_bagi_degisince_eski_iliski_biter(self):                              # FRM-AN-11
        a = self.firm("Sentetik Müşteri Bir A.Ş.", "customer")
        b = self.firm("Sentetik Müşteri İki A.Ş.", "customer")
        company = self.ok("POST", "/companies", {"name": "Sentetik Müşteri Bir A.Ş.", "kind": "customer",
                                                 "firm_id": a})["id"]
        self.ok("PATCH", f"/companies/{company}", {"firm_id": b})
        old = {r["relation"]: r for r in self.ok("GET", f"/suppliers/{a}/context")["relations"]}
        self.assertEqual(old["customer"]["status"], "ended")
        self.assertTrue(self.audits("UPDATE", "firm_relations", old["customer"]["id"]))
        mismatch = self.check("companies_firm_mismatch")
        self.assertEqual([i["id"] for i in mismatch["items"]], [company])               # ad firma kaydından farklı
        self.ok("PATCH", f"/companies/{company}", {"name": "Sentetik Müşteri İki A.Ş."})
        self.assertEqual(self.check("companies_firm_mismatch")["count"], 0)
        self.set_policy("company.end_relation_on_change", False)
        self.ok("PATCH", f"/companies/{company}", {"firm_id": a, "name": "Sentetik Müşteri Bir A.Ş."})
        kept = {r["relation"]: r for r in self.ok("GET", f"/suppliers/{b}/context")["relations"]}
        self.assertEqual(kept["customer"]["status"], "active")

    def test_vkn_bicimi_ve_cakisan_firma(self):                                          # FRM-AN-12
        status, body = self.call("POST", "/suppliers", {"name": "Sentetik Kısa VKN", "tax_id": "12345"})
        self.assertEqual(status, 400)
        self.assertIn("10 haneli", body["error"])
        self.assertEqual(self.call("POST", "/suppliers", {"name": "Sentetik Harfli", "tax_id": "12345678AB"})[0], 400)
        first = self.firm("Sentetik Şahıs Firması", tax_id=" 12345678901 ")
        self.assertEqual(self.ok("GET", f"/suppliers/{first}")["tax_id"], "12345678901")
        self.firm("Sentetik Yabancı GmbH", tax_id="DE-998877", country="Almanya")
        status, body = self.call("POST", "/suppliers", {"name": "Sentetik Mükerrer", "tax_id": "12345678901"})
        self.assertEqual(status, 409)
        self.assertIn(self.ok("GET", f"/suppliers/{first}")["code"], body["error"])
        self.set_policy("firm.tax_id_check", False)
        self.firm("Sentetik Serbest Biçim", tax_id="12345")

    @unittest.skipUnless(HAS_XLSX, "defusedxml kurulu değil (requirements.txt)")
    def test_iliskileri_bitmis_firma_aktarimda_hata_vermez(self):                         # FRM-AN-37
        from tedarik.vendor import xlsx_io
        firm = self.firm("Sentetik Eski Ortak A.Ş.", "partner", tax_id="3000000001")
        rel = self.ok("GET", f"/suppliers/{firm}/context")["relations"][0]["id"]
        self.ok("PATCH", f"/firm_relations/{rel}", {"status": "ended"})
        raw = xlsx_io.make_xlsx({"Firmalar": [["Ad", "VKN", "İlişki türleri", "Şehir"],
                                              ["Sentetik Eski Ortak A.Ş.", "3000000001", "İş ortağı", "İzmir"]]})
        result = self.ok("POST", "/import/suppliers", {"filename": "f.xlsx", "dry_run": False,
                                                       "content_base64": base64.b64encode(raw).decode()})
        self.assertEqual(result["error"], 0, result)
        self.assertEqual(self.ok("GET", f"/suppliers/{firm}")["city"], "İzmir")


class Birlestirme(B02):
    """FRM-AN-14: mükerrer firmayı birleştirme."""

    def test_onizleme_birlestirme_ve_kapali_kayit(self):
        unit, item = self.masters()
        keep = self.firm("Sentetik Asıl A.Ş.", tax_id="4000000001")
        dup = self.firm("Sentetik Asıl Anonim Şirketi", owner="deniz", website="https://ornek.invalid")
        engagement = self.engagement(dup, unit, item)
        contact = self.ok("POST", "/supplier_contacts", {"supplier_id": dup, "name": "Sentetik Kişi"})["id"]
        ref = self.ok("POST", "/source_refs", {"supplier_id": dup, "source_system": "sap", "external_id": "S-1"})["id"]
        preview = self.ok("GET", f"/suppliers/{dup}/merge?into={keep}")
        counts = {i["resource"]: (i["total"], i["movable"]) for i in preview["items"]}
        self.assertEqual(counts["engagements"], (1, 1))
        self.assertIn("website", preview["fill"])
        self.assertEqual(self.call("POST", f"/suppliers/{dup}/merge", {"into": keep, "reason": "kısa"})[0], 400)
        manager = self.make(role="SUPPLIER_MANAGER", user="tm")
        self.assertEqual(self.call("POST", f"/suppliers/{dup}/merge", {"into": keep, "reason": "Aynı tüzel kişi, mükerrer"},
                                   app=manager)[0], 403)
        result = self.ok("POST", f"/suppliers/{dup}/merge", {"into": keep, "reason": "Aynı tüzel kişi, mükerrer kayıt"})
        self.assertEqual(result["source"]["merged_into_id"], keep)
        self.assertEqual(result["source"]["status"], "terminated")
        self.assertEqual(result["target"]["website"], "https://ornek.invalid")
        self.assertEqual(self.ok("GET", f"/engagements/{engagement}")["supplier_id"], keep)
        self.assertEqual(self.ok("GET", f"/supplier_contacts/{contact}")["supplier_id"], keep)
        self.assertEqual(self.ok("GET", f"/source_refs/{ref}")["supplier_id"], keep)
        self.assertTrue(self.audits("MERGE", "suppliers", dup) and self.audits("MERGE", "suppliers", keep))
        context = self.ok("GET", f"/suppliers/{keep}/context")
        self.assertEqual([m["id"] for m in context["merged_from"]], [dup])
        self.assertEqual(self.ok("GET", f"/suppliers/{dup}/context")["merged_into"]["id"], keep)
        # kapalı kayıt değiştirilmez, yeni bağ almaz, yeniden birleştirilmez
        self.assertEqual(self.call("PATCH", f"/suppliers/{dup}", {"description": "x"})[0], 400)
        status, body = self.call("POST", "/supplier_contacts", {"supplier_id": dup, "name": "Sentetik İkinci"})
        self.assertEqual(status, 400)
        self.assertIn("birleştirildi", body["error"])
        self.assertEqual(self.call("POST", f"/suppliers/{dup}/merge", {"into": keep, "reason": "Yeniden deneme"})[0], 400)

    def test_farkli_vkn_birlestirilmez(self):
        a = self.firm("Sentetik VKN Bir", tax_id="4000000011")
        b = self.firm("Sentetik VKN İki", tax_id="4000000022")
        status, body = self.call("GET", f"/suppliers/{a}/merge?into={b}")
        self.assertEqual(status, 400)
        self.assertIn("VKN", body["error"])
        self.assertEqual(self.call("GET", f"/suppliers/{a}/merge?into={a}")[0], 400)


@unittest.skipUnless(HAS_XLSX, "defusedxml kurulu değil (requirements.txt)")
class Aktarim(B02):
    """FRM-AN-15: firma ilişkileri ve şirketler toplu dışa ve içe aktarımda."""

    def test_disa_ve_ice_aktarim(self):
        from tedarik.vendor import xlsx_io
        firm = self.firm("Sentetik Aktarım A.Ş.", "supplier,customer")
        self.ok("POST", "/companies", {"name": "Sentetik Aktarım A.Ş.", "kind": "customer", "firm_id": firm})
        names = list(xlsx_io.read_xlsx(self.call("GET", "/export")[1].content))
        self.assertIn("Firma İlişkileri", names)
        self.assertIn("Şirketler", names)
        self.assertLess(names.index("Firmalar"), names.index("Firma İlişkileri"))

        def upload(res, values):
            status, reply = self.call("GET", f"/import/templates/{res}")
            self.assertEqual(status, 200)
            header = xlsx_io.read_xlsx(reply.content)["Veri"][0]
            index = {h.rstrip(" *"): i for i, h in enumerate(header)}
            row = [""] * len(header)
            for label, value in values.items():
                row[index[label]] = value
            raw = xlsx_io.make_xlsx({"Veri": [header, row]})
            return self.ok("POST", f"/import/{res}", {"filename": "r.xlsx", "dry_run": False,
                                                      "content_base64": base64.b64encode(raw).decode()})
        result = upload("firm_relations", {"Firma (kod veya ad)": "Sentetik Aktarım A.Ş.", "İlişki türü": "İş ortağı"})
        self.assertEqual(result["create"], 1, result)
        self.assertIn("partner", self.ok("GET", f"/suppliers/{firm}")["relation_kinds"])
        result = upload("companies", {"Ad": "Sentetik İştirak A.Ş.", "Tür": "Kendi şirketimiz",
                                      "Vergi kimlik no (VKN)": "5000000001"})
        self.assertEqual(result["create"], 1, result)
        self.assertEqual(self.ok("GET", "/companies?q=İştirak")[0]["tax_id"], "5000000001")


class YasamDongusu(B02):
    """FRM-AN-18: geçiş kuralı, gerekçe, Yönetici onayı ve Aktif ön koşulları politikadan."""

    def test_gecis_gerekce_ve_on_kosul(self):
        firm = self.firm("Sentetik Aday A.Ş.", status="prospect")
        status, body = self.call("PATCH", f"/suppliers/{firm}", {"status": "offboarding"})
        self.assertEqual(status, 400)
        self.assertIn("supplier.status_transitions", body["error"])
        status, body = self.call("PATCH", f"/suppliers/{firm}", {"status": "active"})
        self.assertEqual(status, 400)
        self.assertIn("İlişki sahibi", body["error"])
        lifecycle = self.ok("GET", f"/suppliers/{firm}/lifecycle")
        self.assertEqual({r["key"]: r["met"] for r in lifecycle["requirements"]}, {"owner": False, "tier_basis": False})
        record = self.activate(firm)
        self.assertEqual((record["status"], record["status_changed_by"]), ("active", "dev"))
        status, body = self.call("PATCH", f"/suppliers/{firm}", {"status": "suspended", "status_reason": "kısa"})
        self.assertEqual(status, 400)
        self.assertIn("gerekçe", body["error"])
        self.ok("PATCH", f"/suppliers/{firm}", {"status": "suspended", "status_reason": "Denetim bulgusu kapanana dek"})
        self.assertEqual(self.ok("GET", f"/suppliers/{firm}")["status_reason"], "Denetim bulgusu kapanana dek")
        self.assertEqual(self.call("PATCH", f"/suppliers/{firm}", {"status_reason": "Başka gerekçe yazıldı"})[0], 400)
        manager = self.make(role="SUPPLIER_MANAGER", user="tm")
        self.ok("PATCH", f"/suppliers/{firm}", {"status": "offboarding", "status_reason": "Hizmet başka firmaya geçiyor"},
                app=manager)
        status, body = self.call("PATCH", f"/suppliers/{firm}", {"status": "terminated",
                                                                 "status_reason": "Çıkış işlemleri tamamlandı"}, app=manager)
        self.assertEqual(status, 403)
        self.assertIn("Yönetici", body["error"])
        targets = {t["value"]: t for t in self.ok("GET", f"/suppliers/{firm}/lifecycle", app=manager)["targets"]}
        self.assertFalse(targets["terminated"]["allowed"])
        self.ok("PATCH", f"/suppliers/{firm}", {"status": "terminated", "status_reason": "Çıkış işlemleri tamamlandı"})

    def test_politika_degisince_kural_degisir(self):
        self.set_policy("supplier.activation_requirements", ["owner", "contract"])
        self.set_policy("supplier.status_transitions", {"prospect": ["active"], "active": ["terminated"]})
        self.set_policy("supplier.status_approval", [])
        firm = self.firm("Sentetik Kural A.Ş.", status="prospect", owner="ayse")
        status, body = self.call("PATCH", f"/suppliers/{firm}", {"status": "active"})
        self.assertIn("sözleşme", body["error"])
        self.ok("POST", "/contracts", {"supplier_id": firm, "title": "Sentetik çerçeve sözleşme", "status": "draft"})
        self.ok("PATCH", f"/suppliers/{firm}", {"status": "active"})
        self.ok("PATCH", f"/suppliers/{firm}", {"status": "terminated", "status_reason": "Kurum kuralı denemesi"},
                app=self.make(role="SUPPLIER_MANAGER", user="tm"))

    def test_politika_dogrulayicilari(self):
        from tedarik.modules.core import POLICY_RULES
        bad = {"supplier.status_transitions": {"active": ["unknown"]}, "supplier.status_reason_statuses": ["x"],
               "supplier.activation_requirements": ["tax_office"], "supplier.status_approval": "terminated",
               "supplier.offboarding_checklist": [{"key": "a"}], "supplier.offboarding_block": "evet",
               "supplier.tier_criteria": {"criteria": [], "thresholds": {}}, "contract.warning_days": 0,
               "source_refs.stale_days": 5, "firm.tax_id_check": "yes", "company.end_relation_on_change": 1,
               "engagement.customer_company_required": None, "contract.auto_status": "on",
               "sourcing.currencies": ["try"], "sourcing.min_quotes": 11}
        from tedarik import crud
        for code, value in bad.items():
            with self.subTest(code=code), self.assertRaises(crud.Invalid):
                POLICY_RULES[code](value)
        for value in (0, "3", 2.5):
            with self.assertRaises(crud.Invalid):
                POLICY_RULES["sourcing.min_quotes"](value)                               # FRM-AN-44
        POLICY_RULES["sourcing.min_quotes"](1)
        POLICY_RULES["sourcing.min_quotes"](10)


class Cikis(B02):
    """FRM-AN-19: çıkış kontrol listesi ve açık bağlı kayıtlar."""

    def test_liste_ve_engelleme(self):
        unit, item = self.masters()
        firm = self.firm("Sentetik Çıkış A.Ş.", status="prospect")
        self.activate(firm)
        engagement = self.engagement(firm, unit, item)
        contract = self.ok("POST", "/contracts", {"supplier_id": firm, "title": "Sentetik hizmet sözleşmesi",
                                                  "status": "active", "start_date": day(-100), "end_date": day(300)})["id"]
        self.assertEqual(self.call("POST", f"/suppliers/{firm}/offboarding", {"item": "access_revoked", "done": True})[0],
                         400)                                                            # yalnızca çıkıştaki tedarikçi
        self.ok("PATCH", f"/suppliers/{firm}", {"status": "offboarding", "status_reason": "Hizmet iç kaynağa alınıyor"})
        state = self.ok("GET", f"/suppliers/{firm}/offboarding")
        self.assertEqual([i["key"] for i in state["checklist"]],
                         ["access_revoked", "data_returned", "assets_returned", "handover_done"])
        self.assertEqual({g["resource"]: g["blocking"] for g in state["open"]}, {"engagements": True, "contracts": True})
        self.assertFalse(state["complete"])
        marked = self.ok("POST", f"/suppliers/{firm}/offboarding", {"item": "access_revoked", "done": True,
                                                                    "note": "Sentetik VPN hesabı kapatıldı"})
        self.assertTrue(marked["checklist"][0]["done"])
        self.assertEqual(marked["checklist"][0]["checked_by"], "dev")
        self.assertTrue(self.audits("OFFBOARDING", "suppliers", firm))
        self.assertEqual(self.call("POST", f"/suppliers/{firm}/offboarding", {"item": "yok", "done": True})[0], 400)
        self.set_policy("supplier.offboarding_block", True)
        status, body = self.call("PATCH", f"/suppliers/{firm}", {"status": "terminated", "status_reason": "Çıkış tamam"})
        self.assertEqual(status, 400)
        self.assertIn("Açık angajmanlar", body["error"])
        for key in ("data_returned", "assets_returned", "handover_done"):
            self.ok("POST", f"/suppliers/{firm}/offboarding", {"item": key, "done": True})
        self.ok("PATCH", f"/engagements/{engagement}", {"status": "ended"})
        self.ok("PATCH", f"/contracts/{contract}", {"status": "terminated"})
        self.assertTrue(self.ok("GET", f"/suppliers/{firm}/offboarding")["complete"])
        self.ok("PATCH", f"/suppliers/{firm}", {"status": "terminated", "status_reason": "Çıkış listesi tamamlandı"})

    def test_sona_ermis_tedarikcide_acik_kayit_saglikta(self):
        unit, item = self.masters()
        firm = self.firm("Sentetik Kapanmamış A.Ş.")
        self.engagement(firm, unit, item)
        with self.db() as db:
            db.execute("UPDATE tdr_suppliers SET status='terminated' WHERE id=?", (firm,))
        self.assertEqual([i["id"] for i in self.check("terminated_suppliers_open")["items"]], [firm])


class Kritiklik(B02):
    """FRM-AN-20: ölçüt, puan, gerekçe, son belirleme; angajman kritikliğiyle tutarlılık."""

    def test_olcut_puan_ve_gerekce(self):
        unit, item = self.masters()
        firm = self.firm("Sentetik Kritiklik A.Ş.", tier="standard")
        result = self.ok("POST", f"/suppliers/{firm}/tier", {"criteria": ["critical_service", "personal_data",
                                                                          "system_access"]})
        self.assertEqual((result["tier"], result["tier_score"], result["tier_assessed_by"]), ("critical", 7, "dev"))
        self.assertEqual(json.loads(result["tier_basis"]), ["critical_service", "personal_data", "system_access"])
        status, body = self.call("POST", f"/suppliers/{firm}/tier", {"criteria": ["high_spend"], "tier": "critical"})
        self.assertEqual(status, 400)
        self.assertIn("gerekçe", body["error"])
        self.ok("POST", f"/suppliers/{firm}/tier", {"criteria": ["high_spend"], "tier": "important",
                                                    "reason": "Sentetik: yeni hizmet devreye alınıyor"})
        self.assertEqual(self.call("POST", f"/suppliers/{firm}/tier", {"criteria": ["bilinmeyen"]})[0], 400)
        status, body = self.call("PATCH", f"/suppliers/{firm}", {"tier": "standard"})
        self.assertEqual(status, 400)
        self.assertIn("Kritiklik belirle", body["error"])
        self.assertTrue(self.audits("TIER", "suppliers", firm))
        self.engagement(firm, unit, item, criticality="critical")
        context = self.ok("GET", f"/suppliers/{firm}/context")
        self.assertEqual((context["tier_floor"], context["tier_mismatch"]), ("critical", "critical"))
        self.assertEqual([i["id"] for i in self.check("supplier_tier_mismatch")["items"]], [firm])
        status, body = self.call("POST", f"/suppliers/{firm}/tier", {"criteria": ["high_spend"], "tier": "standard",
                                                                     "reason": "kısa"})
        self.assertEqual(status, 400)
        self.ok("POST", f"/suppliers/{firm}/tier", {"criteria": ["critical_service", "hard_to_replace", "regulated"]})
        self.assertIsNone(self.ok("GET", f"/suppliers/{firm}/context")["tier_mismatch"])
        info = self.ok("GET", f"/suppliers/{firm}/tier")
        self.assertEqual((info["suggested"], info["floor"]), ("critical", "critical"))


class AngajmanSozlesme(B02):
    """FRM-AN-23, 24, 29, 30, 31."""

    def test_angajman_tarihleri(self):                                                   # FRM-AN-23
        unit, item = self.masters()
        firm = self.firm("Sentetik Tarih A.Ş.")
        status, body = self.call("POST", "/engagements", {"supplier_id": firm, "catalog_item_id": item,
                                                          "org_unit_id": unit, "start_date": day(10), "end_date": day(5)})
        self.assertEqual(status, 400)
        self.assertIn("end_date", body["error"])
        engagement = self.engagement(firm, unit, item, start_date=day(-90), end_date=day(-1))
        self.assertEqual([i["id"] for i in self.check("engagements_past_end")["items"]], [engagement])
        ended = self.ok("PATCH", f"/engagements/{engagement}", {"status": "ended", "end_date": None})
        self.assertEqual(ended["end_date"], date.today().isoformat())
        self.assertEqual(self.check("engagements_past_end")["count"], 0)

    def test_musteri_sirketi_zorunlu_ve_turu_musteri(self):                               # FRM-AN-24
        unit, item = self.masters()
        firm = self.firm("Sentetik Hizmet Veren A.Ş.")
        body = {"supplier_id": firm, "catalog_item_id": item, "org_unit_id": unit, "beneficiary": "customer"}
        status, reply = self.call("POST", "/engagements", body)
        self.assertEqual(status, 400)
        self.assertIn("Müşteri şirket", reply["error"])
        own = self.ok("POST", "/companies", {"name": "Sentetik Kendi Şirketimiz", "kind": "own"})["id"]
        self.assertEqual(self.call("POST", "/engagements", {**body, "customer_company_id": own})[0], 400)
        customer = self.ok("POST", "/companies", {"name": "Sentetik Banka", "kind": "customer"})["id"]
        made = self.ok("POST", "/engagements", {**body, "customer_company_id": customer})
        self.assertEqual(self.ok("GET", f"/engagements/{made['id']}")["customer_name"], "Sentetik Banka")
        other = self.ok("POST", "/catalog_items", {"name": "Sentetik İkinci Hizmet"})["id"]
        matched = self.ok("POST", "/engagements", {**body, "catalog_item_id": other, "customer_name": "sentetik BANKA"})
        self.assertEqual(self.ok("GET", f"/engagements/{matched['id']}")["customer_company_id"], customer)
        self.set_policy("engagement.customer_company_required", False)
        third = self.ok("POST", "/catalog_items", {"name": "Sentetik Üçüncü Hizmet"})["id"]
        status, reply = self.call("POST", "/engagements", {**body, "catalog_item_id": third})
        self.assertEqual(status, 400)
        self.assertIn("Müşteri adı", reply["error"])
        self.ok("POST", "/engagements", {**body, "catalog_item_id": third, "customer_name": "Sentetik Kayıtsız Müşteri"})

    def test_sozlesme_tarih_ve_angajman_kurali(self):                                     # FRM-AN-30
        unit, item = self.masters()
        a, b = self.firm("Sentetik Sözleşme Bir"), self.firm("Sentetik Sözleşme İki")
        foreign = self.engagement(b, unit, item)
        status, body = self.call("POST", "/contracts", {"supplier_id": a, "title": "Sentetik ters tarih",
                                                        "start_date": day(10), "end_date": day(1)})
        self.assertEqual(status, 400)
        self.assertIn("end_date", body["error"])
        status, body = self.call("POST", "/contracts", {"supplier_id": a, "title": "Sentetik yanlış angajman",
                                                        "engagement_id": foreign})
        self.assertEqual(status, 400)
        self.assertIn("engagement_id", body["error"])
        status, body = self.call("POST", "/contracts", {"supplier_id": a, "title": "Sentetik kaynak",
                                                        "source_system": "bilinmeyen"})
        self.assertEqual(status, 400)                                                    # FRM-AN-34: ortak liste
        self.ok("POST", "/contracts", {"supplier_id": a, "title": "Sentetik SAP sözleşmesi", "source_system": "sap"})

    def test_ihbar_suresi_otomatik_durum_bildirim_ve_islerim(self):                       # FRM-AN-29, 31
        from tedarik.modules.firm_ops import contract_reminders
        firm = self.firm("Sentetik Takvim A.Ş.", owner="dev")
        # bitişe 100 gün var ama ihbar 30 gün: uyarı 100-30-90 = -20 gün önce başladı
        notice = self.ok("POST", "/contracts", {"supplier_id": firm, "title": "Sentetik ihbarlı", "status": "active",
                                                "start_date": day(-300), "end_date": day(100), "notice_days": 30})["id"]
        far = self.ok("POST", "/contracts", {"supplier_id": firm, "title": "Sentetik uzak", "status": "active",
                                             "start_date": day(-300), "end_date": day(150)})["id"]
        past = self.ok("POST", "/contracts", {"supplier_id": firm, "title": "Sentetik bitmiş", "status": "active",
                                              "start_date": day(-300), "end_date": day(-2)})["id"]
        self.assertEqual([i["id"] for i in self.check("contracts_past_end")["items"]], [past])
        context = self.ok("GET", f"/suppliers/{firm}/context")
        alerts = {k["id"]: k for k in context["contract_alerts"]}
        self.assertEqual(set(alerts), {notice, past})
        self.assertEqual(alerts[notice]["notice_deadline"], day(70))
        self.assertEqual((alerts[notice]["due_state"], alerts[past]["due_state"]), ("expiring", "expired"))
        work = self.ok("GET", "/my-work")
        self.assertEqual({k["id"] for k in work["contracts"]}, {notice, past})
        summary = self.ok("GET", "/dashboard/summary")["contracts"]
        self.assertEqual((summary["warning_days"], summary["expired_open"]), (90, 1))
        with self.db() as db:
            contract_reminders(db, self.app)
            contract_reminders(db, self.app)                                             # aynı durum için ikinci kez yok
            sent = db.execute("SELECT object_id FROM tdr_notifications WHERE event='contract.ending'").fetchall()
        self.assertEqual(sorted(r["object_id"] for r in sent), sorted([notice, past]))
        self.assertEqual(self.ok("GET", f"/contracts/{notice}")["status"], "expiring")
        self.assertEqual(self.ok("GET", f"/contracts/{past}")["status"], "expired")
        self.assertEqual(self.ok("GET", f"/contracts/{far}")["status"], "active")
        self.assertEqual(self.check("contracts_past_end")["count"], 0)
        self.set_policy("contract.warning_days", 30)
        self.assertNotIn(far, {k["id"] for k in self.ok("GET", f"/suppliers/{firm}/context")["contract_alerts"]})
        self.set_policy("contract.auto_status", False)
        late = self.ok("POST", "/contracts", {"supplier_id": firm, "title": "Sentetik elle izlenen", "status": "active",
                                              "start_date": day(-300), "end_date": day(-1)})["id"]
        with self.db() as db:
            contract_reminders(db, self.app)
        self.assertEqual(self.ok("GET", f"/contracts/{late}")["status"], "active")


class KisiVeEsleme(B02):
    """FRM-AN-34, 35, 39."""

    def test_tek_birincil_kisi_ve_eposta(self):                                          # FRM-AN-34
        firm = self.firm("Sentetik Kişi A.Ş.")
        first = self.ok("POST", "/supplier_contacts", {"supplier_id": firm, "name": "Sentetik Bir", "is_primary": 1})
        self.ok("POST", "/supplier_contacts", {"supplier_id": firm, "name": "Sentetik İki", "is_primary": 1})
        self.assertEqual(self.ok("GET", f"/supplier_contacts/{first['id']}")["is_primary"], 0)
        status, body = self.call("POST", "/supplier_contacts", {"supplier_id": firm, "name": "Sentetik Üç",
                                                                "email": "gecersiz-adres"})
        self.assertEqual(status, 400)
        self.assertIn("email", body["error"])
        self.ok("POST", "/supplier_contacts", {"supplier_id": firm, "name": "Sentetik Dört", "email": "kisi@ornek.invalid"})

    def test_eslemeyi_tasima_ve_uyarilar(self):                                          # FRM-AN-35, 39
        a = self.firm("Sentetik Eşleme Bir")
        b = self.firm("Sentetik Eşleme İki")
        ref = self.ok("POST", "/source_refs", {"supplier_id": a, "source_system": "sap", "external_id": " 1001 "})
        self.assertEqual(self.ok("GET", f"/source_refs/{ref['id']}")["external_id"], "1001")
        self.assertEqual(self.call("PATCH", f"/source_refs/{ref['id']}", {"supplier_id": b})[0], 400)
        self.assertEqual(self.call("POST", f"/source_refs/{ref['id']}/move", {"supplier_id": b, "reason": "kısa"})[0], 400)
        moved = self.ok("POST", f"/source_refs/{ref['id']}/move", {"supplier_id": b,
                                                                   "reason": "Sentetik: yanlış firmaya eşlenmişti"})
        self.assertEqual(moved["supplier_id"], b)
        trail = self.audits("MOVE", "source_refs", ref["id"])[0]
        self.assertEqual((trail["önceki"]["supplier_id"], trail["yeni"]["supplier_id"]), (a, b))
        self.ok("POST", "/source_refs", {"supplier_id": b, "source_system": "sap", "external_id": "1002"})
        with self.db() as db:
            db.execute("UPDATE tdr_source_refs SET last_seen_at=? WHERE id=?", (day(-400) + "T00:00:00+00:00", ref["id"]))
        context = self.ok("GET", f"/suppliers/{b}/context")["source_alerts"]
        self.assertEqual((context["stale"], context["multiple"]), ([ref["id"]], ["sap"]))
        self.assertEqual([i["id"] for i in self.check("source_refs_stale")["items"]], [b])
        self.assertEqual([i["id"] for i in self.check("source_refs_multiple")["items"]], [b])
        self.set_policy("source_refs.stale_days", 500)
        self.assertEqual(self.check("source_refs_stale")["count"], 0)
        unit_user = self.make(role="UNIT_USER", units="1")
        self.assertEqual(self.call("POST", f"/source_refs/{ref['id']}/move", {"supplier_id": a,
                                                                               "reason": "Sentetik yetkisiz deneme"},
                                   app=unit_user)[0], 403)


class KaynakBulma(B02):
    """FRM-AN-42, 43: aday ve teklif kuralları, sonlanmış ihtiyaç kilidi, onayda ilişki ve angajman."""

    def setUp(self):
        super().setUp()
        self.full = self.make(modules="core,workflow,sourcing")

    def step(self, need, action, app=None):
        return self.call("POST", f"/needs/{need}/transition", {"action": action}, app=app or self.full)

    def test_kurallar_ve_onay_sonucu(self):
        unit, item = self.masters()
        newcomer = self.firm("Sentetik Yeni Gelen A.Ş.", "partner")
        rivals = [self.firm(f"Sentetik Rakip {i}") for i in range(2)]
        need = self.ok("POST", "/needs", {"title": "Sentetik yedekleme", "org_unit_id": unit, "catalog_item_id": item},
                       app=self.full)["id"]
        self.step(need, "submit"), self.step(need, "request_quotes")
        status, body = self.call("POST", "/need_candidates", {"need_id": need, "supplier_id": newcomer,
                                                              "origin": "existing"}, app=self.full)
        self.assertEqual(status, 400)
        self.assertIn("Yeni tedarikçi", body["error"])
        winner = self.ok("POST", "/need_candidates", {"need_id": need, "supplier_id": newcomer, "origin": "new"},
                         app=self.full)["id"]
        status, body = self.call("POST", "/quotes", {"need_id": need, "supplier_id": rivals[0], "amount": 10,
                                                     "received_at": day(0)}, app=self.full)
        self.assertEqual(status, 400)
        self.assertIn("adayı değil", body["error"])
        for rival in rivals:
            self.ok("POST", "/need_candidates", {"need_id": need, "supplier_id": rival}, app=self.full)
        base = {"need_id": need, "supplier_id": newcomer, "amount": 90, "received_at": day(0)}
        self.assertEqual(self.call("POST", "/quotes", {**base, "valid_until": day(-1)}, app=self.full)[0], 400)
        self.assertEqual(self.call("POST", "/quotes", {**base, "currency": "XYZ"}, app=self.full)[0], 400)
        self.assertEqual(self.call("POST", "/quotes", {**base, "amount": -1}, app=self.full)[0], 400)
        quote = self.ok("POST", "/quotes", {**base, "currency": "eur", "valid_until": day(30)}, app=self.full)
        self.assertEqual(self.ok("GET", f"/quotes/{quote['id']}", app=self.full)["currency"], "EUR")
        for rival in rivals:
            self.ok("POST", "/quotes", {**base, "supplier_id": rival, "amount": 100}, app=self.full)
        self.step(need, "evaluate")
        self.ok("PATCH", f"/need_candidates/{winner}", {"selected": 1}, app=self.full)
        self.step(need, "award")
        approver = self.make(user="onaylayan", modules="core,workflow,sourcing")
        status, result = self.step(need, "approve", app=approver)
        self.assertEqual(status, 200, result)
        outcome = result["outcome"]
        self.assertEqual((outcome["relation"], outcome["engagement"]), ("added", "added"))
        firm = self.ok("GET", f"/suppliers/{newcomer}")
        self.assertEqual((firm["status"], "supplier" in firm["relation_kinds"]), ("prospect", True))
        engagement = self.ok("GET", f"/engagements/{outcome['engagement_id']}")
        self.assertEqual((engagement["status"], engagement["supplier_id"], engagement["catalog_item_id"]),
                         ("planned", newcomer, item))
        # sonlanmış ihtiyaç, adayları ve teklifleri kilitli
        status, body = self.call("POST", "/quotes", {**base, "supplier_id": rivals[0], "amount": 1}, app=self.full)
        self.assertEqual(status, 400)
        self.assertIn("Sonlanmış", body["error"])
        self.assertEqual(self.call("PATCH", f"/need_candidates/{winner}", {"note": "x"}, app=self.full)[0], 400)
        self.assertEqual(self.call("PATCH", f"/needs/{need}", {"title": "Değişti"}, app=self.full)[0], 400)

    def test_min_teklif_politikasi_dogrulanir(self):                                     # FRM-AN-44
        policy = self.ok("GET", "/policies?code=sourcing.min_quotes", app=self.full)[0]
        for value in ("0", "11", "\"üç\""):
            status, body = self.call("PATCH", f"/policies/{policy['id']}", {"value_json": value,
                                                                            "change_reason": "Sentetik deneme"},
                                     app=self.full)
            self.assertEqual(status, 400, (value, body))


if __name__ == "__main__":
    unittest.main()
