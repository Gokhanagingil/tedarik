"""Karar bekleyen maddeler (K-074): SLA renk eşikleri (PRF-AN-06), risk dış kayıt numarası (RSK-AN-14), süresi dolan
risk kabulü (RSK-AN-26), KRİ ölçüm düzeltmesi (RSK-AN-31) ve arayüzü tamamlanmamış modüllerin üretimde kapalı kalması
(FRM-AN-40). Veriler sentetiktir."""
import unittest

from test_bolum04_eksik import Ortak
from test_bolum04_riskler import day
from test_tedarik import KEY

from tedarik.config import Config
from tedarik.modules import risks as R


class SlaEsikleri(Ortak):
    def test_esikler_politikadan_gelir_ve_dogrulanir(self):           # PRF-AN-06
        self.assertEqual(self.ok("GET", "/dashboard/summary")["sla_90d"]["thresholds"], {"good": 95, "warn": 85})
        self.assertEqual(self.policy("sla.rate_thresholds", {"good": 90, "warn": 95})[0], 400)    # sarı < yeşil
        self.assertEqual(self.policy("sla.rate_thresholds", {"good": 120, "warn": 80})[0], 400)
        self.assertEqual(self.policy("sla.rate_thresholds", {"good": 90})[0], 400)
        self.assertEqual(self.policy("sla.rate_thresholds", {"good": 90, "warn": 70})[0], 200)
        self.assertEqual(self.ok("GET", "/dashboard/summary")["sla_90d"]["thresholds"], {"good": 90, "warn": 70})
        firm = self.ok("POST", "/suppliers", {"name": "Eşik Bilişim A.Ş."})["id"]
        self.assertEqual(self.ok("GET", f"/suppliers/{firm}/scorecard")["sla"]["thresholds"], {"good": 90, "warn": 70})


class DisKayitNo(Ortak):
    def test_dis_kayit_no_aranir(self):                               # RSK-AN-14
        risk = self.risk(control_risk_ref="ITSM-RSK-7781")
        self.assertEqual([r["id"] for r in self.ok("GET", "/supplier_risks?q=ITSM-RSK-7781")], [risk])
        fields = {f["name"]: f for f in self.ok("GET", "/metadata")["resources"]["supplier_risks"]["fields"]}
        self.assertTrue(fields["control_risk_ref"]["label"].startswith("Dış kayıt no"))


class KabulSuresi(Ortak):
    def accepted_and_expired(self):
        risk = self.risk(likelihood=2, impact=2)
        self.assess(risk)
        self.accept(risk)
        with self.db() as db:
            db.execute("UPDATE tdr_supplier_risks SET review_date=? WHERE id=?", (day(-1), risk))
        return risk

    def test_varsayilan_isaretler_ve_saglik_kontrolunde_gorunur(self):   # RSK-AN-26
        risk = self.accepted_and_expired()
        self.assertEqual([i["id"] for i in self.check("risks_acceptance_expired")["items"]], [risk])
        with self.db() as db:
            self.assertEqual(R.acceptance_expiry(db, self.app), 1)
            self.assertEqual(R.acceptance_expiry(db, self.app), 0)     # aynı tarih için bir kez
        r = self.ok("GET", f"/supplier_risks/{risk}")
        self.assertEqual((r["status"], r["needs_reassessment"]), ("accepted", 1))
        self.assertIn("Kabulün gözden geçirme tarihi", r["reassessment_reason"])
        self.assertEqual(self.notes("risk.reassessment_needed")[0][0], "okan")
        # işaretli kabul "değişiklik yok" kaydıyla uzatılamaz: yeniden açılıp değerlendirilir
        self.assertEqual(self.call("POST", f"/supplier_risks/{risk}/review",
                                   {"note": "Kabul olduğu gibi sürüyor, değişiklik yok"})[0], 409)

    def test_remind_davranisi_bugunku_gibi(self):
        risk = self.accepted_and_expired()
        self.assertEqual(self.policy("risk.acceptance_expiry", "remind")[0], 200)
        with self.db() as db:
            self.assertEqual(R.acceptance_expiry(db, self.app), 0)
        r = self.ok("GET", f"/supplier_risks/{risk}")
        self.assertEqual((r["status"], r["needs_reassessment"]), ("accepted", 0))

    def test_reopen_sistem_karariyla_acar(self):
        risk = self.accepted_and_expired()
        self.assertEqual(self.policy("risk.acceptance_expiry", "reopen")[0], 200)
        self.assertEqual(self.policy("risk.acceptance_expiry", "sil")[0], 400)
        with self.db() as db:
            self.assertEqual(R.acceptance_expiry(db, self.app), 1)
            self.assertEqual(R.acceptance_expiry(db, self.app), 0)     # artık kabul edilmiş değil
        r = self.ok("GET", f"/supplier_risks/{risk}")
        self.assertEqual((r["status"], r["needs_reassessment"]), ("open", 1))
        decision = self.ok("GET", f"/supplier_risks/{risk}/context")["decisions"][0]
        self.assertEqual((decision["from_status"], decision["to_status"], decision["actor"]), ("accepted", "open", "system"))
        self.assertIn("risk.acceptance_expiry=reopen", decision["rationale"])
        self.assertEqual(self.check("risks_acceptance_expired")["count"], 0)

    def test_suresi_gelmemis_kabul_etkilenmez(self):
        risk = self.risk(likelihood=2, impact=2)
        self.assess(risk)
        self.accept(risk)
        with self.db() as db:
            self.assertEqual(R.acceptance_expiry(db, self.app), 0)
        self.assertEqual(self.ok("GET", f"/supplier_risks/{risk}")["needs_reassessment"], 0)


class KriDuzeltme(Ortak):
    def kri(self, risk, **extra):
        return self.ok("POST", "/kris", {"risk_id": risk, "name": "Başarısız yedek oranı", "unit": "%", "owner": "okan",
                                         "threshold_amber": 5, "threshold_red": 10, "frequency": "monthly", **extra})["id"]

    def test_duzeltme_gecerli_degeri_degistirir_olcum_kalir(self):     # RSK-AN-31
        risk = self.risk()
        self.assess(risk)
        kri = self.kri(risk)
        old = self.ok("POST", "/kri_values", {"kri_id": kri, "period": day(-40), "value": 2})["id"]
        last = self.ok("POST", "/kri_values", {"kri_id": kri, "period": day(-5), "value": 3})["id"]
        # gerekçe şart, aynı değer reddedilir
        self.assertEqual(self.call("POST", "/kri_value_corrections", {"value_id": last, "value": 12, "reason": "hata"})[0], 400)
        self.assertEqual(self.call("POST", "/kri_value_corrections",
                                   {"value_id": last, "value": 3, "reason": "Kaynak raporda değer yanlış girilmiş"})[0], 400)
        fix_id = self.ok("POST", "/kri_value_corrections",
                         {"value_id": last, "value": 12, "reason": "Yedekleme raporunda 3 değil 12 başarısız iş var"})["id"]
        fix = self.ok("GET", f"/kri_value_corrections/{fix_id}")
        self.assertEqual((fix["previous_value"], fix["status"], fix["kri_id"], fix["corrected_by"]), (3, "red", kri, "dev"))
        k = self.ok("GET", f"/kris/{kri}")
        self.assertEqual((k["last_value"], k["last_status"]), (12, "red"))
        self.assertEqual(self.ok("GET", f"/kri_values/{last}")["value"], 3)      # ölçüm değişmez
        self.assertEqual(self.ok("GET", f"/supplier_risks/{risk}")["needs_reassessment"], 1)
        with self.db() as db:
            self.assertEqual(R.effective_value(db, last)["value"], 12)
        trail = [e for e in self.ok("GET", f"/audit_log?object_type=kris&object_id={kri}") if e["method"] == "KRI_CORRECT"]
        self.assertEqual(len(trail), 1)
        self.assertIn("12 başarısız iş", trail[0]["changes_json"])
        # eski dönem düzeltmesi son değeri değiştirmez; düzeltme de değiştirilemez
        self.ok("POST", "/kri_value_corrections", {"value_id": old, "value": 1, "reason": "Önceki ay yanlış sayılmış (1)"})
        self.assertEqual(self.ok("GET", f"/kris/{kri}")["last_value"], 12)
        self.assertIn(self.call("PATCH", f"/kri_value_corrections/{fix['id']}", {"value": 4})[0], (404, 405))   # güncelleme yolu yok
        # zincir: ikinci düzeltme bir öncekinin yerine geçer
        second = self.ok("POST", "/kri_value_corrections", {"value_id": last, "value": 6, "reason": "Rapor yeniden sayıldı: 6"})
        self.assertEqual(self.ok("GET", f"/kri_value_corrections/{second['id']}")["previous_value"], 12)
        self.assertEqual(self.ok("GET", f"/kris/{kri}")["last_status"], "amber")

    def test_birim_kullanicisi_ve_mcp(self):
        unit = self.ok("POST", "/org_units", {"name": "Bilgi Teknolojileri"})["id"]
        other = self.ok("POST", "/org_units", {"name": "Pazarlama"})["id"]
        risk = self.risk(org_unit_id=unit)
        kri = self.kri(risk)
        value = self.ok("POST", "/kri_values", {"kri_id": kri, "period": day(-5), "value": 3})["id"]
        other_unit = self.make(role="UNIT_USER", user="baska", units=str(other))
        self.assertEqual(self.call("POST", "/kri_value_corrections", {"value_id": value, "value": 4,
                                   "reason": "Başka birimden düzeltme denemesi"}, app=other_unit)[0], 403)
        self.assertEqual(self.call("POST", "/kri_value_corrections", {"value_id": value, "value": 4,
                                   "reason": "Makine düzeltmesi denemesi yapılıyor"}, headers={"X-API-Key": KEY})[0], 403)
        self.assertEqual(self.call("POST", "/kri_value_corrections", {"value_id": value, "value": 4,
                                   "reason": "Birim içinden yapılan düzeltme"}, app=self.make(role="UNIT_USER", user="bt",
                                                                                     units=str(unit)))[0], 201)


class OnizlemeModulleri(unittest.TestCase):
    def test_uretimde_acik_onay_ister(self):                          # FRM-AN-40
        base = {"TEDARIK_DB": ":memory:", "TEDARIK_MODULES": "core,workflow,sourcing"}
        Config({**base, "TEDARIK_AUTH_MODE": "dev"})
        with self.assertRaises(ValueError) as caught:
            Config({**base, "TEDARIK_AUTH_MODE": "local"})
        self.assertIn("TEDARIK_PREVIEW_MODULES=1", str(caught.exception))
        self.assertIn("sourcing", Config({**base, "TEDARIK_AUTH_MODE": "local", "TEDARIK_PREVIEW_MODULES": "1"}).modules)
        Config({"TEDARIK_DB": ":memory:", "TEDARIK_AUTH_MODE": "local"})        # varsayılan liste etkilenmez


if __name__ == "__main__":
    unittest.main()
