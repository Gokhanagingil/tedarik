"""Bölüm 04 (risk yönetimi) açık [Risk] noktaları (K-053).

RSK-AN-03 iştah beyanının ve kategori değişikliğinin mevcut risklere yansıması, 04 seviye sınırlarının doğrulanması ve
yeniden hesaplanması, 12 veri varlığı riskinin işlemi yapan kişiyle ve birim kapsamıyla açılması, 15 azaltıcı önlemin
kontrole dayanması ve toplam katkı sınırı, 17 değerlendirme döneminin motor bağımsız seçimi, 21 seviye değişikliğinden
sonra yeniden açma, 36 öz değerlendirme kaleminden tek bulgu, 43 döviz cinsinden kayıp, 48 portföy kapsamı ve ortak
neden, 49 benzetim sayısının doğrulanması. Veriler sentetiktir.
"""
import json
import unittest
from datetime import date, timedelta

from tedarik.modules import incidents as I
from test_kvkk import KvkkBase
from test_tedarik import Base


def day(offset):
    return (date.today() + timedelta(days=offset)).isoformat()


class RiskTabani(Base):
    def risk(self, **extra):
        body = {"title": "Yedekleme doğrulanmıyor", "category": "security", "owner": "okan", "likelihood": 4,
                "impact": 3, "entity_name": "Yedekleme altyapısı", "cause": "Geri yükleme testleri yapılmadığı için",
                "risk_event": "yedekten geri dönüş başarısız olabilir", "consequence": "uzun hizmet kesintisi",
                "review_date": day(90), **extra}
        return self.ok("POST", "/supplier_risks", body)["id"]

    def assess(self, risk, mitigations=(), app=None):
        return self.ok("POST", f"/supplier_risks/{risk}/assessments",
                       {"rationale": "Kontrol testleri ve süreç görüşmesine dayanır", "mitigations": list(mitigations)},
                       **({"app": app} if app else {}))

    def accept(self, risk):
        last = self.ok("GET", f"/supplier_risks/{risk}/context")["assessments"][0]
        return self.ok("PATCH", f"/supplier_risks/{risk}", {
            "status": "accepted", "response_strategy": "accept", "review_date": day(120),
            "decision_rationale": "Artık risk iştah içinde; yıllık gözden geçirilecek", "assessment_id": last["id"]})

    def approve_appetite(self, statement):
        """K-066 (RSK-AN-01): iştah beyanı ve değişikliği ikinci Yöneticinin onayıyla yürürlüğe girer."""
        if not hasattr(self, "_second"):
            self._second = self.make(role="ADMIN", user="ikinci.yonetici")
        return self.ok("POST", f"/risk_appetites/{statement}/decide", {"decision": "approve", "note": "Kurul onayı"},
                       app=self._second)

    def policy(self, code, value):
        row = next(p for p in self.ok("GET", "/policies?limit=500") if p["code"] == code)
        return self.call("PATCH", f"/policies/{row['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps(value)})


class IstahBeyani(RiskTabani):
    def test_beyan_degisikligi_risklere_uygulanir(self):          # RSK-AN-03
        statement = self.ok("POST", "/risk_appetites", {"category": "security", "appetite": 8, "tolerance": 12,
                                                        "statement": "Bilgi güvenliğinde orta iştah"})["id"]
        self.approve_appetite(statement)
        assessed, fresh, other = self.risk(), self.risk(title="Erişim kayıtları tutulmuyor"), self.risk(category="legal")
        self.assess(assessed)
        accepted = self.risk(title="Eski sürüm şifreleme", likelihood=2, impact=2)
        self.assess(accepted)
        self.accept(accepted)
        self.assertEqual(self.ok("GET", f"/supplier_risks/{fresh}")["appetite"], 8)
        self.ok("PATCH", f"/risk_appetites/{statement}", {"appetite": 6})
        self.approve_appetite(statement)
        affected = self.ok("GET", f"/risk_appetites/{statement}/affected")
        self.assertEqual(({r["id"] for r in affected["risks"]}, affected["applicable"], affected["accepted"]),
                         ({assessed, fresh, accepted}, 2, 1))
        manager = self.make(role="SUPPLIER_MANAGER", user="yonetici.degil")
        self.assertEqual(self.call("POST", f"/risk_appetites/{statement}/apply", {}, app=manager)[0], 403)
        for bad in ({"risk_ids": [other]}, {"risk_ids": [accepted]}, {"risk_ids": []}, {"risk_ids": ["x"]}):
            self.assertEqual(self.call("POST", f"/risk_appetites/{statement}/apply", bad)[0], 400, bad)
        result = self.ok("POST", f"/risk_appetites/{statement}/apply", {})
        self.assertEqual((result["applied"], result["needs_reassessment"]), (2, 1))
        rows = {r: self.ok("GET", f"/supplier_risks/{r}") for r in (assessed, fresh, accepted, other)}
        self.assertEqual([rows[r]["appetite"] for r in (assessed, fresh, accepted)], [6, 6, 8])
        self.assertEqual((rows[assessed]["needs_reassessment"], rows[fresh]["needs_reassessment"]), (1, 0))
        self.assertEqual(rows[other]["appetite"], 9)
        trail = self.ok("GET", f"/audit_log?object_type=supplier_risks&object_id={assessed}")
        change = next(e for e in trail if e["method"] == "UPDATE" and "iştah_beyanı" in (e["changes_json"] or ""))
        self.assertEqual(json.loads(change["changes_json"])["appetite"], {"eski": 8, "yeni": 6})
        with self.db() as db:
            sent = db.execute("SELECT username, object_id FROM tdr_notifications WHERE event='risk.appetite_applied' "
                              "ORDER BY object_id").fetchall()
        self.assertEqual([(r["username"], int(r["object_id"])) for r in sent], [("okan", assessed), ("okan", fresh)])
        self.assertEqual(self.call("POST", f"/risk_appetites/{statement}/apply", {})[0], 409)   # uygulanacak risk kalmadı
        # kabul edilmiş, değiştirilmiş riskin kararı yeni değerlendirme ister
        status, reply = self.call("PATCH", f"/supplier_risks/{assessed}", {
            "status": "accepted", "response_strategy": "accept", "review_date": day(60), "decision_rationale": "x" * 20,
            "assessment_id": self.ok("GET", f"/supplier_risks/{assessed}/context")["assessments"][0]["id"]})
        self.assertEqual(status, 409)
        self.assertIn("yeniden değerlendirin", reply["error"])
        self.ok("PATCH", f"/risk_appetites/{statement}", {"active": 0})
        self.approve_appetite(statement)
        self.assertEqual(self.call("POST", f"/risk_appetites/{statement}/apply", {})[0], 409)

    def test_kategori_degisince_istah_yeni_kategoriden(self):    # RSK-AN-03
        self.approve_appetite(self.ok("POST", "/risk_appetites", {"category": "privacy", "appetite": 5, "tolerance": 8,
                                                                  "statement": "Kişisel veride düşük iştah"})["id"])
        manager = self.make(role="SUPPLIER_MANAGER", user="okan")
        risk = self.risk(category="technology")
        self.assess(risk)
        self.assertEqual(self.ok("GET", f"/supplier_risks/{risk}")["appetite"], 9)          # varsayılan politika
        changed = self.ok("PATCH", f"/supplier_risks/{risk}", {"category": "privacy"}, app=manager)
        self.assertEqual((changed["appetite"], changed["needs_reassessment"]), (5, 1))
        self.assertEqual(self.call("PATCH", f"/supplier_risks/{risk}", {"appetite": 7}, app=manager)[0], 403)
        admin = self.ok("PATCH", f"/supplier_risks/{risk}", {"category": "technology", "appetite": 12})
        self.assertEqual(admin["appetite"], 12)                                              # Yöneticinin açık değeri
        self.assess(risk)
        self.assertEqual(self.ok("GET", f"/supplier_risks/{risk}")["needs_reassessment"], 0)


class SeviyeSinirlari(RiskTabani):
    def test_dogrulama_ve_yeniden_hesaplama(self):               # RSK-AN-04
        for bad in ({"low": 4, "medium": 9, "high": 15}, {"low": 4, "medium": 4, "high": 15, "critical": 25},
                    {"low": 0, "medium": 9, "high": 15, "critical": 25}, {"low": 4, "medium": 9, "high": 15, "critical": 20},
                    {"low": "4", "medium": 9, "high": 15, "critical": 25}, [4, 9, 15, 25]):
            self.assertEqual(self.policy("risk.levels", bad)[0], 400, bad)
        for code, bad in (("risk.default_appetite", 0), ("risk.default_appetite", 26), ("risk.max_mitigation_pct", 0),
                          ("risk.max_mitigation_pct", 101)):
            self.assertEqual(self.policy(code, bad)[0], 400, (code, bad))
        twelve = self.risk()                                     # 4 × 3 = 12 → yüksek
        six = self.risk(title="Kayıt saklama süresi aşılıyor", likelihood=2, impact=3)
        self.assess(twelve)
        self.assertEqual([self.ok("GET", f"/supplier_risks/{r}")["risk_level"] for r in (twelve, six)], ["high", "medium"])
        self.assertEqual(self.policy("risk.levels", {"low": 3, "medium": 6, "high": 11, "critical": 25})[0], 200)
        self.assertEqual([self.ok("GET", f"/supplier_risks/{r}")["risk_level"] for r in (twelve, six)], ["critical", "medium"])
        overview = self.ok("GET", "/risks/overview")
        self.assertEqual(overview["levels"]["critical"], 1)
        relevel = [e for e in self.ok("GET", "/audit_log?object_type=supplier_risks") if e["method"] == "RELEVEL"]
        self.assertEqual(json.loads(relevel[0]["changes_json"])["changed"], 1)

    def test_seviye_degisince_karar_verilmis_risk_yeniden_acilir(self):   # RSK-AN-21
        accepted, closed = self.risk(appetite=15), self.risk(title="Eski bağlantı noktası açık", likelihood=2, impact=2)
        for risk in (accepted, closed):
            self.assess(risk)
        self.accept(accepted)
        last = self.ok("GET", f"/supplier_risks/{closed}/context")["assessments"][0]
        self.ok("PATCH", f"/supplier_risks/{closed}", {"status": "closed", "decision_rationale": "Bağlantı noktası kapatıldı",
                                                       "assessment_id": last["id"], "closure_reason": "eliminated"})
        self.assertEqual(self.policy("risk.levels", {"low": 3, "medium": 6, "high": 11, "critical": 25})[0], 200)
        with self.db() as db:                                   # eski sürümden kalan, yeni sınırlarla tutmayan seviye
            db.execute("UPDATE tdr_supplier_risks SET risk_level='low' WHERE id IN (?,?)", (accepted, closed))
        for risk in (accepted, closed):
            reopened = self.ok("PATCH", f"/supplier_risks/{risk}", {"status": "open",
                                                                    "decision_rationale": "Yeni bilgi geldi, yeniden ele alınacak"})
            self.assertEqual(reopened["status"], "open")
        self.assertEqual(self.ok("GET", f"/supplier_risks/{accepted}")["risk_level"], "critical")
        status, _ = self.call("PATCH", f"/supplier_risks/{closed}", {"status": "accepted", "title": "değişti"})
        self.assertIn(status, (400, 409))


class AzalticiOnlem(RiskTabani):
    def setUp(self):
        super().setUp()
        self.failing = self.ok("POST", "/controls", {"name": "Yedek geri yükleme testi"})["id"]
        self.passing = self.ok("POST", "/controls", {"name": "Yedekleme izleme alarmı"})["id"]
        self.ok("POST", "/executions", {"control_id": self.failing, "status": "fail", "details": "İki geri yükleme başarısız"})
        self.ok("POST", "/executions", {"control_id": self.passing, "status": "pass", "details": "Örneklem temiz"})
        self.codes = {c["id"]: c["code"] for c in self.ok("GET", "/controls?limit=200")}

    def test_kontrole_dayanan_onlem_ve_ust_sinir(self):          # RSK-AN-15
        risk = self.risk(likelihood=5, impact=5)
        result = self.assess(risk, [
            {"title": "Geri yükleme testi", "weight": "high", "control_id": self.failing},
            {"title": "İzleme alarmı", "weight": "high", "control_ref": self.codes[self.passing]},
            {"title": "İkincil yedek", "weight": "high"}])
        self.assertEqual((result["mitigation_pct"], result["max_mitigation_pct"], result["capped"]), (80.0, 80.0, True))
        self.assertEqual(result["residual"], 5.0)
        self.assertEqual([m["control_id"] for m in result["excluded"]], [self.failing])
        snapshot = self.ok("GET", f"/supplier_risks/{risk}/context")["assessments"][0]["snapshot"]["mitigations"]
        self.assertEqual((snapshot[0]["contribution"], snapshot[0]["control_ref"], snapshot[0]["control_last_status"]),
                         (0.0, self.codes[self.failing], "fail"))
        self.assertIn("son testi başarısız", snapshot[0]["excluded"])
        self.assertEqual((snapshot[1]["control_id"], snapshot[1]["contribution"]), (self.passing, 0.6))
        for bad in ({"weight": "high", "control_ref": "YOK-0000"}, {"weight": "high", "control_id": "1"},
                    {"weight": "high", "control_id": 999999}):
            status, reply = self.call("POST", f"/supplier_risks/{risk}/assessments", {"rationale": "deneme", "mitigations": [bad]})
            self.assertEqual(status, 400, bad)
        self.ok("PATCH", f"/controls/{self.passing}", {"active": 0})
        again = self.assess(risk, [{"title": "İzleme alarmı", "weight": "high", "control_id": self.passing}])
        self.assertEqual((again["residual"], again["excluded"][0]["excluded"]), (25.0, "Kontrol pasif; katkı sayılmadı"))
        self.assertEqual(self.policy("risk.max_mitigation_pct", 50)[0], 200)
        capped = self.assess(risk, [{"title": "a", "weight": "high"}, {"title": "b", "weight": "medium"}])
        self.assertEqual((capped["residual"], capped["capped"]), (12.5, True))
        free = self.assess(risk, [{"title": "a", "weight": "low"}])
        self.assertEqual((free["residual"], free["capped"]), (20.0, False))

    def test_uyum_modulu_kapaliyken_kod_metin(self):
        app = self.make(modules="core,risks")
        risk = self.ok("POST", "/supplier_risks", {"title": "Tedarikçi yedekleme", "category": "supplier", "owner": "okan",
                                                   "entity_name": "Yedekleme", "cause": "a", "risk_event": "b",
                                                   "consequence": "c", "review_date": day(30)}, app=app)["id"]
        result = self.assess(risk, [{"title": "Harici kontrol", "weight": "medium", "control_ref": "HARICI-01"}], app=app)
        self.assertEqual((result["mitigation_pct"], result["excluded"]), (40.0, []))


class DonemSecimi(RiskTabani):
    def test_sirkete_ozgu_donem_genelden_once(self):               # RSK-AN-17
        company = self.ok("GET", "/companies")[0]["id"]
        specific = self.ok("POST", "/risk_cycles", {"name": "Grup şirketi dönemi", "company_id": company,
                                                    "period_start": day(-5), "period_end": day(20)})["id"]
        general = self.ok("POST", "/risk_cycles", {"name": "Genel dönem", "period_start": day(-5), "period_end": day(20)})["id"]
        for cycle in (specific, general):
            self.ok("PATCH", f"/risk_cycles/{cycle}", {"status": "open"})
        risk = self.risk(company_id=company)
        self.assess(risk)
        self.assertEqual(self.ok("GET", f"/supplier_risks/{risk}/context")["assessments"][0]["cycle_id"], specific)
        other = self.ok("POST", "/companies", {"name": "Müşteri A.Ş.", "kind": "customer"})["id"]
        foreign = self.risk(company_id=other, title="Müşteri ortamında yedekleme")
        self.assess(foreign)
        self.assertEqual(self.ok("GET", f"/supplier_risks/{foreign}/context")["assessments"][0]["cycle_id"], general)


class VeriVarligiRiski(KvkkBase):
    def test_islemi_yapan_ve_birim_kapsami(self):                  # RSK-AN-12
        other = self.ok("POST", "/org_units", {"name": "Pazarlama"})["id"]
        outsider = self.make(role="UNIT_USER", user="pazarlama.kullanici", units=str(other))
        self.assertEqual(self.call("POST", f"/data_tables/{self.musteri}/raise-risk", {}, app=outsider)[0], 403)
        with self.db() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) AS n FROM tdr_supplier_risks").fetchone()["n"], 0)
        insider = self.make(role="UNIT_USER", user="musteri.hizmetleri", units=str(self.unit))
        raised = self.ok("POST", f"/data_tables/{self.musteri}/raise-risk", {}, app=insider)
        risk = self.ok("GET", f"/supplier_risks/{raised['risk_id']}")
        self.assertEqual((risk["org_unit_id"], risk["owner"], risk["category"]), (self.unit, "veri.sahibi", "privacy"))
        trail = self.ok("GET", f"/audit_log?object_type=supplier_risks&object_id={raised['risk_id']}")
        self.assertEqual([(e["method"], e["actor"]) for e in trail], [("CREATE", "musteri.hizmetleri")])
        raise_log = [e for e in self.ok("GET", f"/audit_log?object_type=data_tables&object_id={self.musteri}")
                     if e["method"] == "RAISE_RISK"]
        self.assertEqual(raise_log[0]["actor"], "musteri.hizmetleri")


class OzDegerlendirmeBulgusu(RiskTabani):
    def test_kalemden_tek_bulgu(self):                              # RSK-AN-36
        proc = self.ok("POST", "/processes", {"name": "Değişiklik Yönetimi"})["id"]
        ctl = self.ok("POST", "/controls", {"name": "Acil değişiklik onayı", "owner": "ayse"})["id"]
        self.ok("POST", f"/controls/{ctl}/links", {"processes": [proc]})
        camp = self.ok("POST", "/rcsa_campaigns", {"title": "2026 H2 değişiklik öz değerlendirmesi", "process_id": proc,
                                                   "due_date": day(14)})["id"]
        item = self.ok("POST", f"/rcsa_campaigns/{camp}/launch", {})["items"][0]
        self.ok("POST", f"/rcsa_items/{item['id']}/respond", {"effectiveness": "not_operating",
                                                              "comment": "Acil değişiklikler sonradan onaylanıyor"})
        made = self.ok("POST", f"/rcsa_items/{item['id']}/finding", {})
        code = self.ok("GET", f"/findings/{made['finding_id']}")["code"]
        status, reply = self.call("POST", f"/rcsa_items/{item['id']}/finding", {})
        self.assertEqual(status, 409)
        self.assertIn(code, reply["error"])
        listed = self.ok("GET", f"/rcsa_campaigns/{camp}/context")["items"][0]
        self.assertEqual((listed["finding_id"], listed["finding_code"], listed["finding_status"]),
                         (made["finding_id"], code, "open"))
        with self.db() as db:                                   # eski sürümde bağsız kalan kalem: açılışta izden bağlanır
            db.execute("UPDATE tdr_rcsa_items SET finding_id=NULL WHERE id=?", (item["id"],))
        self.make()
        self.assertEqual(self.ok("GET", f"/rcsa_items/{item['id']}")["finding_id"], made["finding_id"])
        self.assertEqual(self.call("POST", f"/rcsa_items/{item['id']}/finding", {})[0], 409)


class DovizliKayip(RiskTabani):
    def test_kur_ve_tl_karsiligi(self):                              # RSK-AN-43
        body = {"title": "Yurt dışı bulut hizmeti kesintisi", "occurred_on": day(-20), "gross_loss": 1000, "recovery": 200}
        status, reply = self.call("POST", "/loss_events", {**body, "currency": "USD"})
        self.assertEqual(status, 400)
        self.assertIn("kur", reply["error"])
        self.assertEqual(self.call("POST", "/loss_events", {**body, "currency": "XYZ", "fx_rate": 1})[0], 400)
        self.assertEqual(self.call("POST", "/loss_events", {**body, "currency": "EUR", "fx_rate": -2})[0], 400)
        usd = self.ok("GET", "/loss_events/" + str(self.ok("POST", "/loss_events", {**body, "currency": "USD",
                                                                                     "fx_rate": 32.5})["id"]))
        self.assertEqual((float(usd["net_loss"]), float(usd["fx_rate"]), float(usd["net_loss_try"])), (800.0, 32.5, 26000.0))
        tl = self.ok("GET", "/loss_events/" + str(self.ok("POST", "/loss_events", {**body, "title": "Yerel kesinti",
                                                                                    "fx_rate": 40})["id"]))
        self.assertEqual((tl["currency"], float(tl["fx_rate"]), float(tl["net_loss_try"])), ("TRY", 1.0, 800.0))
        self.assertEqual(self.call("PATCH", f"/loss_events/{tl['id']}", {"currency": "EUR"})[0], 400)   # yeni kur gerekli
        eur = self.ok("PATCH", f"/loss_events/{tl['id']}", {"currency": "EUR", "fx_rate": 35})
        self.assertEqual(float(eur["net_loss_try"]), 28000.0)
        self.assertEqual(self.call("PATCH", f"/loss_events/{tl['id']}", {"net_loss_try": 1})[0], 400)     # sunucu yazar
        self.ok("POST", "/supplier_risks", {"title": "x", "category": "technology", "owner": "a", "entity_name": "y"})
        risk = self.risk()
        self.ok("POST", f"/supplier_risks/{risk}/quantify", {"freq_min": 0.1, "freq_likely": 0.2, "freq_max": 0.5,
                                                             "loss_min": 1000, "loss_likely": 5000, "loss_max": 20000,
                                                             "basis": "expert", "rationale": "Uzman çalıştayı tahmini"})
        self.assertEqual(self.ok("GET", "/risks/quant-summary")["actual_losses_12m"], 54000.0)
        with self.db() as db:                                   # eski sürümden kalan TL kaydı açılışta TL karşılığını alır
            db.execute("UPDATE tdr_loss_events SET currency='TRY', fx_rate=NULL, net_loss_try=NULL WHERE id=?", (usd["id"],))
        self.make()
        self.assertEqual(float(self.ok("GET", f"/loss_events/{usd['id']}")["net_loss_try"]), 800.0)


class NicelPortfoy(RiskTabani):
    BODY = {"freq_min": 0.5, "freq_likely": 1, "freq_max": 3, "loss_min": 100000, "loss_likely": 400000, "loss_max": 2000000,
            "basis": "mixed", "rationale": "Kayıp verisi ve uzman görüşü birlikte (sentetik)"}

    def test_benzetim_sayisi_dogrulanir(self):                       # RSK-AN-49
        for bad in (0, -5, 999, 50001, "10000", 2.5):
            self.assertEqual(self.policy("quant.iterations", bad)[0], 400, bad)
        self.assertEqual(self.policy("quant.portfolio_max", 0)[0], 400)
        risk = self.risk()
        with self.db() as db:                                   # eski sürümde kaydedilmiş geçersiz değer
            db.execute("UPDATE tdr_policies SET value_json='0' WHERE code='quant.iterations'")
        run = self.ok("POST", f"/supplier_risks/{risk}/quantify", self.BODY)
        self.assertEqual(run["iterations"], 1000)
        self.assertEqual(self.policy("quant.iterations", 2000)[0], 200)
        self.assertEqual(self.ok("POST", f"/supplier_risks/{risk}/quantify", self.BODY)["iterations"], 2000)

    def test_kapsam_ve_ortak_neden(self):                             # RSK-AN-48
        unit, item, supplier, engagement = self.base_data()
        shared = [self.risk(title=f"Tedarikçi riski {i}", supplier_id=supplier, category="supplier") for i in range(2)]
        alone = self.risk(title="Bağımsız risk")
        small = self.risk(title="Küçük risk")
        self.risk(title="Nicelleştirilmemiş risk")
        for risk in shared + [alone]:
            self.ok("POST", f"/supplier_risks/{risk}/quantify", self.BODY)
        self.ok("POST", f"/supplier_risks/{small}/quantify", {**self.BODY, "loss_min": 100, "loss_likely": 200, "loss_max": 500})
        summary = self.ok("GET", "/risks/quant-summary")
        cov, pf = summary["coverage"], summary["portfolio"]
        self.assertEqual((cov["quantified"], cov["included"], cov["excluded_quantified"], cov["unquantified"]), (4, 4, 0, 1))
        self.assertEqual((pf["common_cause"]["groups"], pf["common_cause"]["linked_risks"]), (1, 2))
        self.assertAlmostEqual(pf["common_cause"]["mean"], pf["mean"], delta=0.05)
        self.assertGreaterEqual(pf["common_cause"]["p95"], pf["p95"])
        hits = I._portfolio_sample.cache_info().hits                     # çalıştırma örneklemi yeniden hesaplanmaz
        self.assertEqual(self.ok("GET", "/risks/quant-summary")["portfolio"], pf)
        self.assertGreaterEqual(I._portfolio_sample.cache_info().hits - hits, 4)
        self.assertEqual(self.policy("quant.portfolio_max", 3)[0], 200)
        cov = self.ok("GET", "/risks/quant-summary")["coverage"]
        self.assertEqual((cov["included"], cov["excluded_quantified"], cov["limit"]), (3, 1, 3))
        self.assertGreater(cov["excluded_mean_loss"], 0)
        self.assertLess(cov["excluded_mean_loss"], 1000)


if __name__ == "__main__":
    unittest.main()
