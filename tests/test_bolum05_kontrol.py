"""Bölüm 05 (kontrol ve uyum) risk maddeleri, K-054: ilişki kaynağı sunucuda, ayrı test sıklığı, ikinci hat rolü
(Uyum Sorumlusu), istisnada düzey farkı ve platform erişim gözden geçirmesinde görev ayrılığı. Veriler sentetiktir."""
import json
import unittest
from datetime import date, timedelta

from test_istisna_erisim import IstisnaBase
from test_tedarik import Base

from tedarik import auth
from tedarik.modules import grc as G


def day(n):
    return (date.today() + timedelta(days=n)).isoformat()


class IliskiKaynagi(Base):
    """KNT-AN-01: "Resmî kaynak" ve "Çapraz eşleme" ilişkileri istemciden yazılamaz; kaynak sonradan değişmez."""

    def test_kaynak_sunucuda_belirlenir(self):
        a = self.ok("POST", "/standards", {"code": "STD-A", "name": "Sentetik A", "version": "1"})["id"]
        b = self.ok("POST", "/standards", {"code": "STD-B", "name": "Sentetik B", "version": "1"})["id"]
        mk = lambda std, code: self.ok("POST", "/clauses", {"standard_id": std, "code": code, "title": f"Madde {code}"})["id"]
        a1, a2, b1, b2 = mk(a, "1.1"), mk(a, "1.2"), mk(b, "2.1"), mk(b, "2.2")
        for source in ("official", "crosswalk"):
            status, body = self.call("POST", "/clause_links", {"from_clause_id": a1, "to_clause_id": b1, "source": source})
            self.assertEqual(status, 400, source)
            self.assertIn("kütüphane kurulumu", body["error"])
        manual = self.ok("GET", "/clause_links/" + str(self.ok("POST", "/clause_links", {
            "from_clause_id": a1, "to_clause_id": b1, "relation": "equivalent"})["id"]))
        self.assertEqual(manual["source"], "manual")
        suggested = self.ok("GET", "/clause_links/" + str(self.ok("POST", "/clause_links", {
            "from_clause_id": a2, "to_clause_id": b2, "source": "suggested"})["id"]))
        self.assertEqual(suggested["source"], "suggested")
        for source in ("official", "suggested"):                  # elle eklenen sonradan resmî görünemez
            status, body = self.call("PATCH", f"/clause_links/{manual['id']}", {"source": source})
            self.assertEqual(status, 400)
            self.assertIn("kaynağı değiştirilemez", body["error"])
        self.ok("PATCH", f"/clause_links/{manual['id']}", {"relation": "subset"})
        self.assertEqual(self.ok("GET", f"/clause_links/{manual['id']}")["relation"], "subset")
        with self.db() as db:                                     # kütüphane kurulumu resmî ilişkiyi doğrudan yazar
            db.execute("UPDATE tdr_clause_links SET source='official' WHERE id=?", (suggested["id"],))
        status, body = self.call("PATCH", f"/clause_links/{suggested['id']}", {"relation": "subset"})
        self.assertEqual(status, 400)
        self.assertIn("Resmî kaynak", body["error"])


class TestSikligi(Base):
    """KNT-AN-05: denetçinin test aralığı ayrı alandan gelir; boşsa icra sıklığı kullanılır."""

    def test_ayri_test_sikligi(self):
        ctl = self.ok("GET", "/controls/" + str(self.ok("POST", "/controls", {
            "name": "Günlük yedekleme işlerinin izlenmesi", "owner": "ayse", "frequency": "daily",
            "test_frequency": "quarterly"})["id"]))
        self.assertEqual((ctl["frequency"], ctl["test_frequency"]), ("daily", "quarterly"))
        self.assertEqual(self.call("PATCH", f"/controls/{ctl['id']}", {"test_frequency": "hourly"})[0], 400)
        self.ok("POST", "/executions", {"control_id": ctl["id"], "status": "pass", "details": "Örneklem: 25 gün, sapma yok"})
        test = self.ok("GET", f"/controls/{ctl['id']}/context")["test"]
        self.assertEqual(test["state"], "ok")
        self.assertGreaterEqual(test["due_on"], day(80))         # çeyreklik: ~90 gün sonra (günlük değil)
        self.ok("PATCH", f"/controls/{ctl['id']}", {"test_frequency": None})
        self.assertLessEqual(self.ok("GET", f"/controls/{ctl['id']}/context")["test"]["due_on"], day(1))
        # bir ay önce test edilmiş günlük kontrol: icra sıklığına göre gecikmiş, çeyreklik test sıklığına göre değil
        last = {"executed_at": day(-30) + "T09:00:00+00:00"}
        daily = {"active": 1, "frequency": "daily", "test_frequency": None}
        self.assertEqual(G.test_state(daily, last)["state"], "overdue")
        self.assertEqual(G.test_state({**daily, "test_frequency": "quarterly"}, last)["state"], "ok")
        self.assertEqual(G.test_state({**daily, "test_frequency": "on_demand"}, last)["state"], "on_demand")


class IkinciHat(Base):
    """KNT-AN-20, 26, 37: yükümlülük envanteri ve erişim gözden geçirmesi ikinci hat (Uyum Sorumlusu) işidir; Denetçi
    yalnızca politika açıksa yazar."""

    def setUp(self):
        super().setUp()
        for username, role in (("nur", "COMPLIANCE"), ("denetci", "AUDITOR")):
            self.ok("POST", "/users", {"username": username, "display_name": username.title(), "role": role})
        self.compliance = self.make(role="COMPLIANCE", user="nur")
        self.auditor = self.make(role="AUDITOR", user="denetci")
        self.obligation = {"title": "Güçlü kimlik doğrulama", "source_type": "regulation", "source": "Sentetik yönetmelik",
                           "article": "Madde 9", "owner": "nur"}

    def test_rol_tanimi(self):
        self.assertEqual(auth.ROLES["COMPLIANCE"], "Uyum Sorumlusu")
        self.assertEqual(auth.ENTRA_ROLES["KS.TDR.Compliance"], "COMPLIANCE")
        self.assertEqual(auth.LEVELS["COMPLIANCE"], auth.LEVELS["AUDITOR"])     # genel yazma düzeyi okuyucu
        self.assertEqual(self.call("POST", "/controls", {"name": "Deneme", "owner": "nur"}, app=self.compliance)[0], 403)
        self.assertEqual(self.ok("GET", "/metadata", app=self.compliance)["user"]["role"], "COMPLIANCE")

    def test_uyum_sorumlusu_yazar_denetci_yazamaz(self):
        oid = self.ok("POST", "/obligations", self.obligation, app=self.compliance)["id"]
        status, body = self.call("POST", "/obligations", {**self.obligation, "title": "Başka"}, app=self.auditor)
        self.assertEqual(status, 403)
        self.assertIn("ikinci hat", body["error"])
        self.assertEqual(self.call("PATCH", f"/obligations/{oid}", {"article": "Madde 10"}, app=self.auditor)[0], 403)
        self.ok("PATCH", f"/obligations/{oid}", {"article": "Madde 10"}, app=self.compliance)
        ctl = self.ok("POST", "/controls", {"name": "Yönetici hesaplarında MFA", "owner": "dev"})["id"]
        self.assertEqual(self.call("POST", f"/obligations/{oid}/links", {"controls": [ctl]}, app=self.auditor)[0], 403)
        self.ok("POST", f"/obligations/{oid}/links", {"controls": [ctl]}, app=self.compliance)
        # erişim gözden geçirmesi: Uyum Sorumlusu açar, yükler, başlatır; Denetçi gözden geçiren olarak karar verir
        review = {"title": "ERP erişimleri", "system": "ERP", "reviewer": "denetci", "due_date": day(10)}
        self.assertEqual(self.call("POST", "/access_reviews", review, app=self.auditor)[0], 403)
        rid = self.ok("POST", "/access_reviews", review, app=self.compliance)["id"]
        rows = {"rows": [{"account": "erp.a", "person": "A Kişisi", "entitlement": "Muhasebe"}]}
        self.assertEqual(self.call("POST", f"/access_reviews/{rid}/items", rows, app=self.auditor)[0], 403)
        self.ok("POST", f"/access_reviews/{rid}/items", rows, app=self.compliance)
        self.assertEqual(self.call("POST", f"/access_reviews/{rid}/launch", {}, app=self.auditor)[0], 403)
        ctx = self.ok("POST", f"/access_reviews/{rid}/launch", {}, app=self.compliance)
        self.ok("POST", f"/access_review_items/{ctx['items'][0]['id']}/decide", {"decision": "keep"}, app=self.auditor)
        # meta veri ve rol matrisi politika kısıtını gösterir
        meta = self.ok("GET", "/metadata", app=self.auditor)["resources"]
        self.assertFalse(meta["obligations"]["can_write"])
        self.assertTrue(self.ok("GET", "/metadata", app=self.compliance)["resources"]["obligations"]["can_write"])
        matrix = self.ok("GET", "/roles/matrix")
        self.assertIn("COMPLIANCE", [r["code"] for r in matrix["roles"]])
        obl = [r for r in matrix["resources"] if r["name"] == "obligations"][0]
        self.assertTrue(obl["policy_guarded"])
        self.assertEqual((obl["roles"]["COMPLIANCE"]["write"], obl["roles"]["AUDITOR"]["write"]), ("full", "none"))
        self.assertEqual(self.ok("GET", "/roles/matrix", app=self.compliance)["roles"][0]["code"], "ADMIN")

    def test_politika_ile_denetci_yazar(self):
        pol = [p for p in self.ok("GET", "/policies?limit=500") if p["code"] == "roles.auditor_second_line"][0]
        self.assertEqual(json.loads(pol["value_json"]), False)
        self.assertEqual(self.call("PATCH", f"/policies/{pol['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": "\"evet\""})[0], 400)
        self.ok("PATCH", f"/policies/{pol['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": "true"})
        self.ok("POST", "/obligations", self.obligation, app=self.auditor)
        self.assertTrue(self.ok("GET", "/metadata", app=self.auditor)["resources"]["obligations"]["can_write"])
        self.ok("POST", "/access_reviews", {"title": "VPN", "system": "VPN", "reviewer": "nur", "due_date": day(7)},
                app=self.auditor)


class DuzeyFarki(IstisnaBase):
    """KNT-AN-28: bağlı riskin değerlendirilmiş düzeyi beyandan yüksekse onay farkı kabul etmeyi ister."""

    def test_duzey_farki_onayda_kabul_ister(self):
        risk = self.ok("POST", "/supplier_risks", {"title": "Ayrıcalıklı erişim kötüye kullanımı", "category": "security",
                                                   "owner": "ayse", "entity_name": "Muhasebe", "likelihood": 5,
                                                   "impact": 5})["id"]
        gap = self.create(risk_link="existing", risk_id=risk)                    # beyan Orta, risk Kritik
        same = self.create(title="Kritik beyanlı talep", risk_link="existing", risk_id=risk, risk_level="critical",
                           compensating_controls="Oturum kaydı", compensating_control_id=self.ctl2)
        ctx = self.ok("GET", f"/policy_exceptions/{gap}/context")
        self.assertEqual((ctx["level_gap"]["declared"], ctx["level_gap"]["risk"]), ("medium", "critical"))
        self.assertIsNone(self.ok("GET", f"/policy_exceptions/{same}/context")["level_gap"])
        self.assertEqual([e["id"] for e in self.ok("GET", "/policy_exceptions/summary")["level_gap"]], [gap])
        approver = self.make(role="ADMIN", user="onayci")
        body = {"decision": "approve", "note": "Telafi yeterli"}
        status, err = self.call("POST", f"/policy_exceptions/{gap}/decide", body, app=approver)
        self.assertEqual(status, 409)
        self.assertIn("Kritik", err["error"])
        self.assertEqual(self.ok("GET", f"/policy_exceptions/{gap}")["status"], "requested")
        self.ok("POST", f"/policy_exceptions/{gap}/decide", {**body, "accept_level_gap": True}, app=approver)
        self.ok("POST", f"/policy_exceptions/{same}/decide", body, app=approver)    # fark yoksa kabul gerekmez
        with self.db() as db:
            from tedarik.db import one
            log = one(db, "SELECT changes_json FROM tdr_audit_log WHERE object_type='policy_exceptions' AND object_id=? "
                          "AND method='DECIDE'", (str(gap),))
        self.assertEqual(json.loads(log["changes_json"])["level_gap"]["risk"], "critical")
        watch = self.ok("GET", "/policy_exceptions/summary")["level_gap"]
        self.assertEqual([e["id"] for e in watch], [gap])           # etkin istisna farkla izlenmeye devam eder

    def test_ret_icin_kabul_gerekmez(self):
        risk = self.ok("POST", "/supplier_risks", {"title": "Yetkisiz erişim", "category": "security", "owner": "ayse",
                                                   "entity_name": "Muhasebe", "likelihood": 4, "impact": 4})["id"]
        ex = self.create(risk_link="existing", risk_id=risk, risk_level="low")
        approver = self.make(role="ADMIN", user="onayci")
        self.ok("POST", f"/policy_exceptions/{ex}/decide", {"decision": "reject", "note": "Düzey düzeltilip yeniden talep edilsin"},
                app=approver)


class PlatformGorevAyriligi(Base):
    """KNT-AN-38: gözden geçiren oluşturan ve başlatandan farklıdır; vekâleten karar gerekçe ister ve işaretlenir;
    "değiştirilsin" kararını veren uygulayamaz (politika parametresi)."""

    def setUp(self):
        super().setUp()
        self.unit = self.ok("POST", "/org_units", {"name": "Satın Alma"})["id"]
        self.ids = {}
        for username, role, units in (("dev", "ADMIN", []), ("selin", "ADMIN", []), ("denetci", "AUDITOR", []),
                                      ("burak", "UNIT_USER", [self.unit]), ("zeynep", "UNIT_USER", [self.unit]),
                                      ("izleyici", "VIEWER", [])):
            self.ids[username] = self.ok("POST", "/users", {"username": username, "display_name": username.title(),
                                                            "role": role, "org_unit_ids": units})["id"]
        recent = day(-3) + "T09:00:00+00:00"
        with self.db() as db:
            db.execute("UPDATE users SET must_change_password=0, last_login_at=?", (recent,))
        self.selin = self.make(role="ADMIN", user="selin")
        self.auditor = self.make(role="AUDITOR", user="denetci")

    def review(self, reviewer="denetci", app=None):
        rid = self.ok("POST", "/platform_access_reviews", {"title": "Dönemsel gözden geçirme", "scope": "all",
                                                           "reviewer": reviewer, "due_date": day(14)}, app=app)["id"]
        items = self.ok("POST", f"/platform_access_reviews/{rid}/launch", {})["items"]
        return rid, {i["username"]: i for i in items}

    def test_gozden_geciren_olusturan_ve_baslatandan_farkli(self):
        status, body = self.call("POST", "/platform_access_reviews", {"title": "Q1", "scope": "all", "reviewer": "selin",
                                                                      "due_date": day(14)}, app=self.selin)
        self.assertEqual(status, 400)
        self.assertIn("oluşturan", body["error"])
        rid = self.ok("POST", "/platform_access_reviews", {"title": "Q1", "scope": "all", "reviewer": "selin",
                                                           "due_date": day(14)})["id"]
        status, body = self.call("POST", f"/platform_access_reviews/{rid}/launch", {}, app=self.selin)
        self.assertEqual(status, 403)
        self.assertIn("başlatamaz", body["error"])
        self.ok("POST", f"/platform_access_reviews/{rid}/launch", {})

    def test_vekaleten_karar_gerekce_ister(self):
        rid, items = self.review()
        status, body = self.call("POST", f"/platform_access_items/{items['zeynep']['id']}/decide", {"decision": "keep"})
        self.assertEqual(status, 400)
        self.assertIn("gerekçe", body["error"])
        self.ok("POST", f"/platform_access_items/{items['zeynep']['id']}/decide",
                {"decision": "keep", "comment": "Gözden geçiren izinde; son tarih yakın"})
        self.ok("POST", f"/platform_access_items/{items['burak']['id']}/decide", {"decision": "keep"}, app=self.auditor)
        # toplu "uygun": vekâleten gerekçe ister
        status, _ = self.call("POST", f"/platform_access_reviews/{rid}/keep", {"item_ids": [items["izleyici"]["id"]]})
        self.assertEqual(status, 400)
        self.ok("POST", f"/platform_access_reviews/{rid}/keep",
                {"item_ids": [items["izleyici"]["id"]], "reason": "Gözden geçiren izinde"})
        ctx = self.ok("GET", f"/platform_access_reviews/{rid}/context")
        by = {i["username"]: i for i in ctx["items"]}
        self.assertEqual((by["zeynep"]["decided_on_behalf"], by["burak"]["decided_on_behalf"]), (1, 0))
        self.assertEqual(ctx["on_behalf"], 2 if by["izleyici"]["decision"] == "keep" else 1)
        status, raw = self.app.dispatch("GET", f"/api/tdr/platform_access_reviews/{rid}/export", {}, b"")
        self.assertEqual(status, 200)
        self.assertIn("Vekâleten", raw.content.decode("utf-8"))

    def test_karar_veren_degisikligi_uygulayamaz(self):
        rid, items = self.review()
        self.ok("POST", f"/platform_access_items/{items['burak']['id']}/decide",
                {"decision": "modify", "comment": "Vekâleten: birim ataması kaldırılsın"})
        self.ok("POST", f"/platform_access_items/{items['izleyici']['id']}/decide",
                {"decision": "disable", "comment": "Vekâleten: ayrıldı"})
        self.assertTrue(self.ok("GET", f"/platform_access_reviews/{rid}/context")["apply_separation"])
        self.ok("PATCH", f"/users/{self.ids['burak']}", {"org_unit_ids": []})
        status, body = self.call("POST", f"/platform_access_items/{items['burak']['id']}/apply", {"note": "Birim kaldırıldı"})
        self.assertEqual(status, 403)
        self.assertIn("apply_separation", body["error"])
        self.ok("POST", f"/platform_access_items/{items['izleyici']['id']}/apply", {})   # devre dışı: ayrılık aranmaz
        self.ok("POST", f"/platform_access_items/{items['burak']['id']}/apply", {"note": "Birim kaldırıldı"}, app=self.selin)
        # politika kapatılırsa karar veren uygular
        self.ok("POST", f"/platform_access_items/{items['zeynep']['id']}/decide",
                {"decision": "modify", "comment": "Vekâleten: rol Görüntüleyici olsun"})
        pol = [p for p in self.ok("GET", "/policies?limit=500") if p["code"] == "platform_access.apply_separation"][0]
        self.ok("PATCH", f"/policies/{pol['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": "false"})
        self.ok("PATCH", f"/users/{self.ids['zeynep']}", {"role": "VIEWER"})
        self.ok("POST", f"/platform_access_items/{items['zeynep']['id']}/apply", {"note": "Rol Görüntüleyici yapıldı"})


if __name__ == "__main__":
    unittest.main()
