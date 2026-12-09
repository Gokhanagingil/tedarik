"""Bölüm 04 (risk yönetimi) [Eksik] açık noktaları (K-066).

İştah beyanında dört göz onayı ve sürüm (RSK-AN-01), tolerans kuralı (02), senaryo ve kriter aralığı (05), iştah gözden
geçirme takvimi (06), risk ve faaliyet içe aktarımı (09), önlem ağırlıkları politikası (16), dönemin dondurulması (18),
olaylardan yeniden değerlendirme işareti (20), faaliyet doğrulaması ve bildirimleri (24, 25, 27), KRİ gecikmesi ve eşik
değişikliği (29, 30), gözden geçirme kaydı ve bildirimi (32, 33), öz değerlendirme sonucu ve hatırlatmalar (34, 35, 40),
kayıp olayları (44, 45, 46), nicel analizde iştah, kilit ve gerekçe (47, 50, 51), ısı haritaları ve profil (54), mühürlü
risk raporu (55). Veriler sentetiktir.
"""
import base64
import hashlib
import json
from datetime import date, timedelta

from test_bolum04_riskler import RiskTabani, day

from tedarik.modules import incidents as I
from tedarik.modules import risks as R


def b64(text):
    return base64.b64encode(text.encode("utf-8")).decode()


class Ortak(RiskTabani):
    def notes(self, event):
        with self.db() as db:
            return [(r["username"], r["subject"]) for r in db.execute(
                "SELECT username, subject FROM tdr_notifications WHERE event=? AND channel='email' ORDER BY id",
                (event,)).fetchall()]

    def check(self, key, app=None):
        return next(x for x in self.ok("GET", "/health-check", **({"app": app} if app else {}))["checks"]
                    if x["key"] == key)

    def appetite(self, **extra):
        body = {"category": "security", "appetite": 6, "tolerance": 10, "statement": "Bilgi güvenliğinde düşük iştah",
                "review_date": day(200), **extra}
        statement = self.ok("POST", "/risk_appetites", body)["id"]
        self.approve_appetite(statement)
        return statement

    def action(self, risk, **extra):
        return self.ok("POST", "/risk_actions", {"risk_id": risk, "title": "Geri yükleme testini aylık yap",
                                                 "owner": "ayse", "due_date": day(30), **extra})["id"]


class IstahOnayi(Ortak):
    def test_taslak_onay_surum_ve_oneri(self):                          # RSK-AN-01
        made = self.ok("POST", "/risk_appetites", {"category": "security", "appetite": 6, "tolerance": 10,
                                                   "statement": "Bilgi güvenliğinde düşük iştah"})
        statement = self.ok("GET", f"/risk_appetites/{made['id']}")
        self.assertEqual((statement["status"], statement["prepared_by"], statement["version"]), ("draft", "dev", None))
        self.assertEqual(self.ok("GET", f"/supplier_risks/{self.risk()}")["appetite"], 9)    # taslak etki doğurmaz
        self.assertEqual(self.call("POST", f"/risk_appetites/{statement['id']}/decide", {"decision": "approve"})[0], 403)
        second = self.make(role="ADMIN", user="ikinci.yonetici")
        work = self.ok("GET", "/my-work", app=second)["appetites_to_approve"]
        self.assertEqual([a["id"] for a in work], [statement["id"]])
        self.assertEqual(self.call("POST", f"/risk_appetites/{statement['id']}/decide", {"decision": "reject",
                                                                                          "note": "kısa"}, app=second)[0], 400)
        approved = self.ok("POST", f"/risk_appetites/{statement['id']}/decide", {"decision": "approve", "note": "Kurul"},
                           app=second)
        self.assertEqual((approved["status"], approved["version"], approved["approved_by"]),
                         ("approved", 1, "ikinci.yonetici"))
        self.assertEqual(self.ok("GET", f"/supplier_risks/{self.risk(title='Yeni risk')}")["appetite"], 6)
        proposed = self.ok("PATCH", f"/risk_appetites/{statement['id']}", {"appetite": 4})
        self.assertEqual((proposed["appetite"], json.loads(proposed["pending_json"])), (6, {"appetite": 4}))
        self.assertEqual(self.call("PATCH", f"/risk_appetites/{statement['id']}", {"tolerance": 12})[0], 409)
        self.ok("POST", f"/risk_appetites/{statement['id']}/decide", {"decision": "approve"}, app=second)
        versions = self.ok("GET", f"/risk_appetites/{statement['id']}/versions")
        self.assertEqual([(v["version"], v["appetite"]) for v in versions], [(2, 4), (1, 6)])
        self.ok("PATCH", f"/risk_appetites/{statement['id']}", {"tolerance": 15})
        withdrawn = self.ok("POST", f"/risk_appetites/{statement['id']}/decide", {"decision": "withdraw"})
        self.assertEqual((withdrawn["pending_json"], withdrawn["tolerance"]), (None, 10))
        self.assertIn(self.call("PATCH", f"/risk_appetite_versions/{versions[0]['id']}", {"note": "x"})[0], (404, 405))


class Tolerans(Ortak):
    def test_tolerans_ustu_kabul_politikaya_bagli(self):                 # RSK-AN-02
        self.appetite()
        risk = self.risk(likelihood=5, impact=5)
        self.assess(risk)
        last = self.ok("GET", f"/supplier_risks/{risk}/context")["assessments"][0]["id"]
        body = {"status": "accepted", "response_strategy": "accept", "review_date": day(60), "assessment_id": last,
                "decision_rationale": "Geçici kabul", "exception_rationale": "Yatırım bütçesi gelecek yıl"}
        status, reply = self.call("PATCH", f"/supplier_risks/{risk}", body)
        self.assertEqual(status, 409)
        self.assertIn("tolerans", reply["error"])
        board = self.ok("GET", "/risks/overview")
        self.assertEqual((board["above_tolerance"], board["top"][0]["above_tolerance"]), (1, True))
        self.assertEqual(self.policy("risk.above_tolerance_acceptance", "senior_approval")[0], 200)
        self.assertEqual(self.call("PATCH", f"/supplier_risks/{risk}", body)[0], 400)
        self.ok("PATCH", f"/supplier_risks/{risk}", {**body, "tolerance_reference": "YK kararı 2026/14, 01.12.2026"})
        decision = self.ok("GET", f"/supplier_risks/{risk}/context")["decisions"][0]
        self.assertEqual((decision["tolerance"], decision["tolerance_reference"]), (10, "YK kararı 2026/14, 01.12.2026"))


class SenaryoVeKriter(Ortak):
    def test_aralik_ve_pasif_senaryo(self):                              # RSK-AN-05
        base = {"title": "Yedekleme hatası", "category": "security", "cause": "Test yok", "risk_event": "geri dönülemez",
                "consequence": "kesinti"}
        self.assertEqual(self.call("POST", "/risk_catalog", {**base, "likelihood": 6})[0], 400)
        self.assertEqual(self.call("POST", "/risk_catalog", {**base, "impact": 0})[0], 400)
        self.assertEqual(self.call("POST", "/risk_criteria", {"dimension": "impact", "level": 6, "label": "Felaket"})[0], 400)
        scenario = self.ok("POST", "/risk_catalog", {**base, "likelihood": 4, "impact": 4})["id"]
        self.ok("PATCH", f"/risk_catalog/{scenario}", {"active": 0})
        status, reply = self.call("POST", "/supplier_risks", {"title": "Senaryodan", "category": "security", "owner": "okan",
                                                              "entity_name": "Altyapı", "catalog_id": scenario})
        self.assertEqual(status, 400)
        self.assertIn("Pasif senaryo", reply["error"])


class IstahGozdenGecirme(Ortak):
    def test_takvim_ve_saglik_kontrolu(self):                            # RSK-AN-06
        statement = self.appetite(review_date=day(10))
        events = self.ok("GET", f"/calendar?from={day(0)}&to={day(20)}&types=appetite_review")["events"]
        self.assertEqual([(e["id"], e["start"]) for e in events], [(statement, day(10))])
        self.assertEqual(self.check("appetite_review_overdue")["count"], 0)
        with self.db() as db:
            db.execute("UPDATE tdr_risk_appetites SET review_date=? WHERE id=?", (day(-1), statement))
        self.assertEqual([i["id"] for i in self.check("appetite_review_overdue")["items"]], [statement])


class IceAktarim(Ortak):
    def upload(self, resource, text):
        return self.ok("POST", f"/import/{resource}", {"filename": "veri.csv", "content_base64": b64(text)})

    def test_risk_ve_faaliyet_ice_aktarilir(self):                       # RSK-AN-09
        result = self.upload("supplier_risks", "title;category;owner;likelihood;impact;entity_name;status\r\n"
                                               "Yedek doğrulanmıyor;security;okan;4;3;Yedekleme altyapısı;\r\n"
                                               "Kabul edilmiş risk;security;okan;2;2;Eski sunucu;accepted\r\n")
        self.assertEqual((result["create"], result["error"]), (1, 1))
        risk = self.ok("GET", "/supplier_risks")[0]
        self.assertEqual((risk["title"], risk["status"], risk["company_id"]),
                         ("Yedek doğrulanmıyor", "open", self.ok("GET", "/companies")[0]["id"]))
        result = self.upload("risk_actions", f"risk_id;title;owner;due_date\r\n{risk['code']};Geri yükleme testi;ayse;"
                                             f"{day(30)}\r\n")
        self.assertEqual(result["create"], 1)
        self.assertEqual(self.ok("GET", f"/risk_actions?risk_id={risk['id']}")[0]["title"], "Geri yükleme testi")
        again = self.upload("risk_actions", f"risk_id;title;description\r\n{risk['code']};Geri yükleme testi;"
                                            "Aylık geri yükleme ve kanıt\r\n")
        self.assertEqual((again["create"], again["update"]), (0, 1))          # doğal anahtar: risk + başlık


class OnlemAgirliklari(Ortak):
    def test_agirlik_politikadan(self):                                  # RSK-AN-16
        risk = self.risk()
        self.assertEqual(self.assess(risk, [{"title": "Yedek testi", "weight": "high"}])["residual"], 4.8)
        self.assertEqual(self.policy("risk.mitigation_weights", {"low": 40, "medium": 30, "high": 50,
                                                                 "partial_pct": 50})[0], 400)
        self.assertEqual(self.policy("risk.mitigation_weights", {"low": 10, "medium": 30, "high": 50,
                                                                 "partial_pct": 40})[0], 200)
        self.assertEqual(self.assess(risk, [{"title": "Yedek testi", "weight": "high"}])["residual"], 6.0)
        weights = self.ok("GET", f"/supplier_risks/{risk}/context")["mitigation_weights"]
        self.assertEqual((weights["high"], weights["partial_pct"]), (50, 40))


class DonemDondurma(Ortak):
    def test_sira_cakisma_ve_dondurma(self):                             # RSK-AN-18, RSK-AN-54
        self.assertEqual(self.call("POST", "/risk_cycles", {"name": "Kapalı açılış", "status": "closed",
                                                            "period_start": day(-5), "period_end": day(20)})[0], 400)
        cycle = self.ok("POST", "/risk_cycles", {"name": "2026 H2", "period_start": day(-5), "period_end": day(20)})["id"]
        self.assertEqual(self.call("PATCH", f"/risk_cycles/{cycle}", {"status": "closed"})[0], 409)
        self.assertEqual(self.call("POST", "/risk_cycles", {"name": "Çakışan", "period_start": day(10),
                                                            "period_end": day(40)})[0], 409)
        self.ok("PATCH", f"/risk_cycles/{cycle}", {"status": "open"})
        assessed, waiting = self.risk(), self.risk(title="Değerlendirilmeyen")
        self.assess(assessed)
        self.ok("PATCH", f"/risk_cycles/{cycle}", {"status": "closed"})
        context = self.ok("GET", f"/risk_cycles/{cycle}/context")
        self.assertEqual((context["frozen"], context["in_scope"], context["assessed"]), (True, 2, 1))
        self.assertEqual(sorted(r["id"] for r in context["risks"]), sorted([assessed, waiting]))
        self.assertEqual(context["profile"]["total"], 2)
        self.risk(title="Kapanıştan sonra açılan")
        again = self.ok("GET", f"/risk_cycles/{cycle}/context")
        self.assertEqual((again["in_scope"], again["assessed"]), (2, 1))
        self.assertEqual(self.call("PATCH", f"/risk_cycles/{cycle}", {"name": "Yeni ad"})[0], 409)
        self.ok("PATCH", f"/risk_cycles/{cycle}", {"description": "Kurul sunumu yapıldı"})
        self.assertEqual(self.call("PATCH", f"/risk_cycles/{cycle}", {"status": "open"})[0], 409)
        history = self.ok("GET", "/risks/overview")["profile_history"]
        self.assertEqual([h["id"] for h in history], [cycle, None])


class OlaydanYenidenDegerlendirme(Ortak):
    def test_basarisiz_kontrol_testi_isaretler(self):                    # RSK-AN-20
        risk = self.risk()
        self.assess(risk)
        control = self.ok("POST", "/controls", {"name": "Yedek geri yükleme testi"})["id"]
        self.ok("POST", f"/controls/{control}/links", {"risks": [risk]})
        self.ok("POST", "/executions", {"control_id": control, "status": "fail", "details": "İki geri yükleme başarısız"})
        row = self.ok("GET", f"/supplier_risks/{risk}")
        self.assertEqual(row["needs_reassessment"], 1)
        self.assertTrue(row["reassessment_reason"].startswith("Bağlı kontrol"))
        self.assertEqual([u for u, _ in self.notes("risk.reassessment_needed")], ["okan"])
        okan = self.make(role="SUPPLIER_MANAGER", user="okan")
        mine = self.ok("GET", "/my-work", app=okan)["risks"]
        self.assertIn("Bağlı kontrol", mine[0]["reassessment_reason"])
        self.assess(risk)
        self.assertEqual(self.ok("GET", f"/supplier_risks/{risk}")["needs_reassessment"], 0)


class FaaliyetDogrulama(Ortak):
    def test_dof_kurali(self):                                           # RSK-AN-24
        risk = self.risk()
        self.assertEqual(self.call("POST", "/risk_actions", {"risk_id": risk, "title": "x", "owner": "ayse",
                                                             "due_date": day(30), "status": "completed"})[0], 400)
        action = self.action(risk)
        self.assertEqual(self.call("PATCH", f"/risk_actions/{action}", {"status": "completed"})[0], 400)
        self.assertEqual(self.call("PATCH", f"/risk_actions/{action}", {"status": "completed",
                                                                        "resolution": "Test takvimi kuruldu"})[0], 409)
        self.ok("PATCH", f"/risk_actions/{action}", {"status": "validation", "resolution": "Test takvimi kuruldu"})
        ayse = self.make(role="SUPPLIER_MANAGER", user="ayse")
        self.assertEqual(self.call("PATCH", f"/risk_actions/{action}", {"status": "completed",
                                                                        "verification_note": "Kendim baktım"},
                                   app=ayse)[0], 403)
        okan = self.make(role="SUPPLIER_MANAGER", user="okan")
        self.assertEqual([a["id"] for a in self.ok("GET", "/my-work", app=okan)["risk_actions_to_verify"]], [action])
        self.assertEqual(self.call("PATCH", f"/risk_actions/{action}", {"status": "completed"}, app=okan)[0], 400)
        done = self.ok("PATCH", f"/risk_actions/{action}", {"status": "completed",
                                                            "verification_note": "Kasım testi kanıtıyla doğrulandı"},
                       app=okan)
        self.assertEqual((done["verified_by"], done["status"]), ("okan", "completed"))
        self.assertIsNotNone(done["verified_at"])


class FaaliyetBildirimi(Ortak):
    def test_atama_ve_gecikme(self):                                     # RSK-AN-25
        risk = self.risk()
        action = self.action(risk)
        self.assertEqual([u for u, _ in self.notes("risk_action.assigned")], ["ayse"])
        self.ok("PATCH", f"/risk_actions/{action}", {"owner": "okan"})
        self.action(risk, title="Kendime", owner="dev")                     # kendine atama bildirim üretmez
        self.assertEqual([u for u, _ in self.notes("risk_action.assigned")], ["ayse", "okan"])
        with self.db() as db:
            db.execute("UPDATE tdr_risk_actions SET due_date=? WHERE id=?", (day(-2), action))
            self.assertEqual(R.risk_action_reminders(db, self.app), 1)
            self.assertEqual(R.risk_action_reminders(db, self.app), 0)
        self.assertEqual([u for u, _ in self.notes("risk_action.overdue")], ["okan"])


class IslemdekiRisk(Ortak):
    def test_faaliyetsiz_islem_saglik_kontrolunde(self):                 # RSK-AN-27
        risk = self.risk()
        self.ok("PATCH", f"/supplier_risks/{risk}", {"status": "in_treatment"})
        self.assertEqual([i["id"] for i in self.check("risks_treatment_no_action")["items"]], [risk])
        self.action(risk)
        self.assertEqual(self.check("risks_treatment_no_action")["count"], 0)


class KriTakvimi(Ortak):
    def kri(self, risk, **extra):
        return self.ok("POST", "/kris", {"risk_id": risk, "name": "Başarısız yedek oranı", "unit": "%", "owner": "okan",
                                         "threshold_amber": 5, "threshold_red": 10, "frequency": "monthly", **extra})["id"]

    def test_geciken_olcum_ve_pasif_gosterge(self):                      # RSK-AN-29
        kri = self.kri(self.risk())
        schedule = self.ok("GET", f"/kris/{kri}/schedule")
        self.assertFalse(schedule["overdue"])
        self.ok("POST", "/kri_values", {"kri_id": kri, "period": day(-100), "value": 3})
        schedule = self.ok("GET", f"/kris/{kri}/schedule")
        self.assertTrue(schedule["overdue"])
        okan = self.make(role="SUPPLIER_MANAGER", user="okan")
        self.assertEqual([k["id"] for k in self.ok("GET", "/my-work", app=okan)["kris_overdue"]], [kri])
        self.assertEqual([i["id"] for i in self.check("kris_overdue")["items"]], [kri])
        events = self.ok("GET", f"/calendar?from={day(-60)}&to={day(0)}&types=kri_due")["events"]
        self.assertEqual([(e["id"], e["status"]) for e in events], [(kri, "overdue")])
        self.ok("PATCH", f"/kris/{kri}", {"active": 0})
        self.assertEqual(self.call("POST", "/kri_values", {"kri_id": kri, "period": day(0), "value": 4})[0], 409)
        self.assertEqual(self.check("kris_overdue")["count"], 0)

    def test_esik_degisince_son_durum_yenilenir(self):                   # RSK-AN-30
        risk = self.risk()
        self.assess(risk)
        kri = self.kri(risk)
        self.ok("POST", "/kri_values", {"kri_id": kri, "period": day(-3), "value": 7})
        self.assertEqual(self.ok("GET", f"/kris/{kri}")["last_status"], "amber")
        self.ok("PATCH", f"/kris/{kri}", {"threshold_red": 6})
        self.assertEqual(self.ok("GET", f"/kris/{kri}")["last_status"], "red")
        self.assertEqual(self.ok("GET", f"/kri_values?kri_id={kri}")[0]["status"], "amber")      # ölçüm kaydı değişmez
        self.assertEqual(self.ok("GET", f"/supplier_risks/{risk}")["needs_reassessment"], 1)
        self.ok("PATCH", f"/kris/{kri}", {"direction": "lower_worse", "threshold_amber": 5, "threshold_red": 2})
        self.assertEqual(self.ok("GET", f"/kris/{kri}")["last_status"], "green")
        trail = self.ok("GET", f"/audit_log?object_type=kris&object_id={kri}")
        self.assertEqual(sum(1 for e in trail if e["method"] == "KRI_RESTATUS"), 2)


class GozdenGecirme(Ortak):
    def test_degisiklik_yok_kaydi(self):                                 # RSK-AN-32
        body = {"title": "Varsayılan tarihli", "category": "security", "owner": "okan", "likelihood": 4, "impact": 4,
                "entity_name": "Altyapı", "cause": "Test yapılmadığı için", "risk_event": "geri dönüş başarısız olabilir",
                "consequence": "hizmet kesintisi"}
        risk = self.ok("POST", "/supplier_risks", body)["id"]
        context = self.ok("GET", f"/supplier_risks/{risk}/context")
        self.assertEqual((context["review_months"], context["review_date"]), (12 if context["risk_level"] in (
            "low", "medium") else 6 if context["risk_level"] == "high" else 3, context["review_limit"]))
        self.assertEqual(self.call("POST", f"/supplier_risks/{risk}/review", {"note": "Değişiklik yok"})[0], 409)
        self.assess(risk)
        limit = self.ok("GET", f"/supplier_risks/{risk}/context")["review_limit"]
        self.assertEqual(self.call("POST", f"/supplier_risks/{risk}/review", {"note": "kısa"})[0], 400)
        late = (date.fromisoformat(limit) + timedelta(days=1)).isoformat()
        self.assertEqual(self.call("POST", f"/supplier_risks/{risk}/review", {"note": "Kontroller yerinde, değişiklik yok",
                                                                              "next_review_date": late})[0], 400)
        made = self.ok("POST", f"/supplier_risks/{risk}/review", {"note": "Kontroller yerinde, değişiklik yok",
                                                                   "next_review_date": day(30)})
        self.assertEqual(made["next_review_date"], day(30))
        self.assertEqual(self.ok("GET", f"/supplier_risks/{risk}")["review_date"], day(30))
        reviews = self.ok("GET", f"/risk_reviews?risk_id={risk}")
        self.assertEqual([(r["reviewer"], r["next_review_date"]) for r in reviews], [("dev", day(30))])
        self.assertIn(self.call("PATCH", f"/risk_reviews/{made['id']}", {"note": "değiştir"})[0], (404, 405))
        with self.db() as db:
            db.execute("UPDATE tdr_supplier_risks SET needs_reassessment=1 WHERE id=?", (risk,))
        self.assertEqual(self.call("POST", f"/supplier_risks/{risk}/review", {"note": "Kontroller yerinde"})[0], 409)

    def test_kabulde_tarih_seviye_araligini_asamaz(self):                 # RSK-AN-32
        risk = self.risk(likelihood=2, impact=2)
        self.assess(risk)
        context = self.ok("GET", f"/supplier_risks/{risk}/context")
        last, limit = context["assessments"][0]["id"], context["review_limit"]
        body = {"status": "accepted", "response_strategy": "accept", "assessment_id": last,
                "decision_rationale": "Düşük risk, iştah içinde kabul",
                "review_date": (date.fromisoformat(limit) + timedelta(days=1)).isoformat()}
        status, reply = self.call("PATCH", f"/supplier_risks/{risk}", body)
        self.assertEqual(status, 400)
        self.assertIn("risk.review_months", reply["error"])
        self.ok("PATCH", f"/supplier_risks/{risk}", {**body, "review_date": limit})
        self.assertEqual(self.ok("GET", f"/supplier_risks/{risk}")["status"], "accepted")

    def test_yaklasan_ve_gecen_tarih_bildirimi(self):                    # RSK-AN-33
        soon, late = self.risk(review_date=day(5)), self.risk(title="Geçmiş", review_date=day(200))
        self.risk(title="Uzak", review_date=day(200))
        with self.db() as db:
            db.execute("UPDATE tdr_supplier_risks SET review_date=? WHERE id=?", (day(-3), late))
            self.assertEqual(R.risk_review_reminders(db, self.app), 2)
            self.assertEqual(R.risk_review_reminders(db, self.app), 0)
        subjects = [s for _, s in self.notes("risk.review_due")]
        self.assertEqual(len(subjects), 2)
        self.assertTrue(any("yaklaşıyor" in s for s in subjects) and any("geçti" in s for s in subjects))
        with self.db() as db:
            flagged = {r["object_id"] for r in db.execute("SELECT object_id FROM tdr_notifications WHERE event='risk.review_due'")}
        self.assertEqual(flagged, {soon, late})


class OzDegerlendirme(Ortak):
    def campaign(self, likelihood=2, impact=2):
        proc = self.ok("POST", "/processes", {"name": "Yedekleme"})["id"]
        risk = self.risk(process_id=proc, likelihood=likelihood, impact=impact)
        self.assess(risk)
        camp = self.ok("POST", "/rcsa_campaigns", {"title": "2026 H2 öz değerlendirme", "process_id": proc,
                                                   "due_date": day(2)})["id"]
        item = next(i for i in self.ok("POST", f"/rcsa_campaigns/{camp}/launch", {})["items"] if i["item_type"] == "risk")
        return risk, camp, item

    def test_sapan_sonuc_riske_aktarilir(self):                          # RSK-AN-34
        risk, camp, item = self.campaign()
        self.ok("POST", f"/rcsa_items/{item['id']}/respond", {"likelihood": 5, "impact": 5, "comment": "Test yapılmıyor"})
        row = self.ok("GET", f"/supplier_risks/{risk}")
        self.assertEqual(row["needs_reassessment"], 1)
        self.assertTrue(row["reassessment_reason"].startswith("Öz değerlendirme"))
        self.assertEqual([u for u, _ in self.notes("risk.reassessment_needed")], ["okan"])
        listed = self.ok("GET", f"/rcsa_campaigns/{camp}/context")["items"][0]
        self.assertTrue(listed["divergent"])
        viewer = self.make(role="VIEWER", user="izleyici")
        self.assertEqual(self.call("POST", f"/rcsa_items/{item['id']}/apply", {}, app=viewer)[0], 403)
        self.ok("POST", f"/rcsa_items/{item['id']}/apply", {})
        row = self.ok("GET", f"/supplier_risks/{risk}")
        self.assertEqual((row["likelihood"], row["impact"]), (5, 5))
        self.assertEqual(self.call("POST", f"/rcsa_items/{item['id']}/apply", {})[0], 409)
        self.assertEqual(self.call("POST", f"/rcsa_items/{item['id']}/respond", {"likelihood": 3, "impact": 3})[0], 409)

    def test_esik_ve_bulgu_suresi_politikadan(self):                     # RSK-AN-35
        risk, camp, item = self.campaign()
        self.ok("POST", f"/rcsa_items/{item['id']}/respond", {"likelihood": 4, "impact": 4})       # fark 12
        self.assertEqual(self.ok("GET", f"/rcsa_campaigns/{camp}/context")["progress"]["divergent"], 1)
        self.assertEqual(self.policy("rcsa.divergence_threshold", 13)[0], 200)
        progress = self.ok("GET", f"/rcsa_campaigns/{camp}/context")["progress"]
        self.assertEqual((progress["divergent"], progress["divergence_threshold"]), (0, 13))
        self.assertEqual(self.policy("rcsa.divergence_threshold", 30)[0], 400)
        self.assertEqual(self.policy("rcsa.finding_due_days", 10)[0], 200)
        ctl = self.ok("POST", "/controls", {"name": "Yedek izleme alarmı", "owner": "ayse"})["id"]
        proc = self.ok("GET", f"/supplier_risks/{risk}")["process_id"]
        self.ok("POST", f"/controls/{ctl}/links", {"processes": [proc]})
        camp2 = self.ok("POST", "/rcsa_campaigns", {"title": "Kontrol öz değerlendirmesi", "process_id": proc,
                                                    "due_date": day(20)})["id"]
        control = next(i for i in self.ok("POST", f"/rcsa_campaigns/{camp2}/launch", {})["items"]
                       if i["item_type"] == "control")
        self.ok("POST", f"/rcsa_items/{control['id']}/respond", {"effectiveness": "ineffective",
                                                                 "comment": "Alarm hafta sonu izlenmiyor"})
        finding = self.ok("POST", f"/rcsa_items/{control['id']}/finding", {})["finding_id"]
        self.assertEqual(self.ok("GET", f"/findings/{finding}")["due_date"], day(10))

    def test_hatirlatma_revizyon_ve_kapanis(self):                       # RSK-AN-40
        risk, camp, item = self.campaign()
        with self.db() as db:
            self.assertEqual(I.rcsa_reminders(db, self.app), 1)
            self.assertEqual(I.rcsa_reminders(db, self.app), 0)
        self.assertEqual([u for u, _ in self.notes("rcsa.due")], ["okan"])
        self.ok("POST", f"/rcsa_items/{item['id']}/respond", {"likelihood": 2, "impact": 3})
        again = self.ok("POST", f"/rcsa_items/{item['id']}/respond", {"likelihood": 2, "impact": 2})
        self.assertEqual(again["revision"], 1)
        trail = [e for e in self.ok("GET", f"/audit_log?object_type=rcsa_items&object_id={item['id']}")
                 if e["method"] == "RESPOND"]
        self.assertTrue(any("önceki" in (e["changes_json"] or "") for e in trail))
        proc = self.ok("GET", f"/supplier_risks/{risk}")["process_id"]
        self.risk(title="İkinci risk", process_id=proc, owner="ayse")
        camp2 = self.ok("POST", "/rcsa_campaigns", {"title": "Yanıtsız kalan", "process_id": proc, "due_date": day(20)})["id"]
        self.ok("POST", f"/rcsa_campaigns/{camp2}/launch", {})
        closed = self.ok("POST", f"/rcsa_campaigns/{camp2}/close", {})
        self.assertEqual((closed["unanswered_at_close"], len(closed["unanswered"])), (2, 2))


class KayipOlaylari(Ortak):
    def loss(self, risk, **extra):
        return self.ok("POST", "/loss_events", {"title": "Yedekten dönüş başarısız", "occurred_on": day(-1),
                                                "discovered_on": day(0), "gross_loss": 40000, "recovery": 0,
                                                "risk_id": risk, **extra})

    def test_olay_nicel_girdiye_ve_isarete_baglanir(self):               # RSK-AN-44
        risk = self.risk()
        self.assess(risk)
        self.assertIsNone(self.ok("GET", f"/supplier_risks/{risk}/quant")["loss_basis"])
        self.loss(risk)
        self.loss(risk, title="İkinci olay", gross_loss=60000, occurred_on=day(-200), discovered_on=day(-190))
        row = self.ok("GET", f"/supplier_risks/{risk}")
        self.assertTrue(row["reassessment_reason"].startswith("Riske bağlı yeni kayıp olayı"))
        basis = self.ok("GET", f"/supplier_risks/{risk}/quant")["loss_basis"]
        self.assertEqual((basis["events"], basis["with_loss"], basis["loss_min"], basis["loss_max"], basis["loss_likely"]),
                         (2, 2, 40000.0, 60000.0, 50000.0))
        self.assertLessEqual(basis["freq_min"], basis["freq_likely"])
        self.assertLessEqual(basis["freq_likely"], basis["freq_max"])
        self.assertEqual([u for u, _ in self.notes("risk.reassessment_needed")], ["okan"])

    def test_kapali_olay_gerekceyle_degisir(self):                       # RSK-AN-45
        event = self.loss(None, status="closed", root_cause="Yedek doğrulama adımı atlanmış")["id"]
        self.assertEqual(self.call("PATCH", f"/loss_events/{event}", {"gross_loss": 50000})[0], 400)
        self.assertEqual(self.call("PATCH", f"/loss_events/{event}", {"status": "open"})[0], 400)
        self.ok("PATCH", f"/loss_events/{event}", {"title": "Yedekten dönüş başarısız (BT)"})   # tutar dışı alan serbest
        fixed = self.ok("PATCH", f"/loss_events/{event}", {"gross_loss": 50000,
                                                           "change_reason": "Tedarikçi faturası kesinleşti"})
        self.assertEqual((float(fixed["net_loss"]), fixed["change_reason"]), (50000.0, "Tedarikçi faturası kesinleşti"))
        trail = [e for e in self.ok("GET", f"/audit_log?object_type=loss_events&object_id={event}") if e["method"] == "UPDATE"]
        self.assertTrue(any("Tedarikçi faturası" in (e["changes_json"] or "") for e in trail))
        reopened = self.ok("PATCH", f"/loss_events/{event}", {"status": "open", "change_reason": "Ek maliyet ortaya çıktı"})
        self.assertEqual(reopened["status"], "open")

    def test_esik_bildirimi_sirket_ve_kok_neden(self):                    # RSK-AN-46
        self.assertEqual(self.policy("loss.notify_threshold", 50000)[0], 200)
        risk = self.risk()
        self.loss(risk, gross_loss=20000)
        self.assertEqual(self.notes("loss.threshold"), [])
        big = self.ok("GET", f"/loss_events/{self.loss(risk, title='Büyük kayıp', gross_loss=80000)['id']}")
        self.assertEqual(big["company_id"], self.ok("GET", f"/supplier_risks/{risk}")["company_id"])
        self.assertIn("okan", [u for u, _ in self.notes("loss.threshold")])
        other = self.ok("POST", "/companies", {"name": "Müşteri A.Ş.", "kind": "customer"})["id"]
        status, reply = self.call("POST", "/loss_events", {"title": "Yanlış şirket", "occurred_on": day(-1),
                                                           "gross_loss": 10, "risk_id": risk, "company_id": other})
        self.assertEqual(status, 400)
        self.assertIn("şirket", reply["error"])
        self.loss(None, title="Eski olay", occurred_on=day(-90), discovered_on=day(-80))
        self.assertEqual(self.check("losses_no_root_cause")["count"], 1)


class NicelAnaliz(Ortak):
    BODY = {"freq_min": 0.5, "freq_likely": 1, "freq_max": 3, "loss_min": 100000, "loss_likely": 400000,
            "loss_max": 2000000, "basis": "expert", "rationale": "BT operasyon ekibiyle atölye, 2025 olayları"}

    def test_istah_tl_esigi(self):                                       # RSK-AN-47
        self.appetite(appetite_tl=100000)
        risk = self.risk()
        self.assertEqual(self.ok("GET", f"/supplier_risks/{risk}/quant")["appetite_tl"], 100000.0)
        result = self.ok("POST", f"/supplier_risks/{risk}/quantify", self.BODY)
        self.assertEqual((result["appetite_tl"], result["above_appetite_tl"]), (100000.0, True))
        self.assertTrue(self.ok("GET", f"/supplier_risks/{risk}/quant")["above_appetite_tl"])
        trail = [e for e in self.ok("GET", f"/audit_log?object_type=supplier_risks&object_id={risk}")
                 if e["method"] == "QUANTIFY"]
        self.assertIn("iştah_aşımı", trail[0]["changes_json"])

    def test_kabul_edilmis_riskte_kilit(self):                           # RSK-AN-50
        risk = self.risk(likelihood=2, impact=2)
        self.assess(risk)
        self.accept(risk)
        self.assertTrue(self.ok("GET", f"/supplier_risks/{risk}/quant")["locked"])
        status, reply = self.call("POST", f"/supplier_risks/{risk}/quantify", self.BODY)
        self.assertEqual(status, 409)
        self.assertIsNone(self.ok("GET", f"/supplier_risks/{risk}")["ale"])

    def test_dayanak_ve_gerekce(self):                                   # RSK-AN-51
        risk = self.risk()
        self.assertEqual(self.call("POST", f"/supplier_risks/{risk}/quantify", {**self.BODY, "basis": None})[0], 400)
        self.assertEqual(self.call("POST", f"/supplier_risks/{risk}/quantify", {**self.BODY, "rationale": "kısa"})[0], 400)
        self.ok("POST", f"/supplier_risks/{risk}/quantify", {**self.BODY, "basis": "loss_data"})
        run = self.ok("GET", f"/supplier_risks/{risk}/quant")["run"]
        self.assertEqual((run["basis"], run["rationale"]), ("loss_data", self.BODY["rationale"]))


class IsiHaritalari(Ortak):
    def test_artik_hedef_ve_tolerans(self):                              # RSK-AN-54
        self.appetite()
        risk = self.risk(likelihood=5, impact=4, target_likelihood=2, target_impact=4)
        self.assess(risk, [{"title": "Yedek testi", "weight": "high"}])        # artık 8 → olasılık 2, etki 4
        board = self.ok("GET", "/risks/overview")
        self.assertEqual((board["heat"][4][3], board["heat_residual"][1][3], board["heat_target"][1][3]), (1, 1, 1))
        self.assertEqual((board["residual_missing"], board["target_missing"], board["above_tolerance"]), (0, 0, 0))
        self.assertEqual(board["profile_history"][-1]["name"], "Bugün")
        self.assertEqual(R.residual_cell(5, 4, 8), (2, 4))
        self.assertEqual(R.residual_cell(2, 4, 8), (2, 4))
        self.assertIsNone(R.residual_cell(3, 3, None))


class RiskRaporu(Ortak):
    def test_muhur_dugmesi_yonetim_seviyesine_gorunur(self):                # RSK-AN-55: meta can_write
        meta = lambda app=None: self.ok("GET", "/metadata", **({"app": app} if app else {}))["resources"]["risk_reports"]["can_write"]
        self.assertTrue(meta())
        self.assertTrue(meta(self.make(role="SUPPLIER_MANAGER", user="zeynep.kaya")))
        self.assertFalse(meta(self.make(role="UNIT_USER", user="birim.kullanici")))

    def test_muhurlu_tarihli_rapor(self):                                # RSK-AN-55
        self.appetite()
        risk = self.risk(likelihood=5, impact=5)
        self.assess(risk)
        live = self.ok("GET", "/risks/report")
        self.assertEqual((live["summary"]["total"], live["summary"]["above_tolerance"], live["as_of"]),
                         (1, 1, date.today().isoformat()))
        self.assertEqual([a["category"] for a in live["appetite"]], ["security"])
        unit = self.make(role="UNIT_USER", user="birim", units="1")
        self.assertEqual(self.call("POST", "/risk_reports", {}, app=unit)[0], 403)
        made = self.ok("POST", "/risk_reports", {"title": "Yönetim Kurulu raporu (sentetik)", "note": "4. çeyrek"})
        self.assertTrue(made["code"].startswith("RRP"))
        sealed = self.ok("GET", f"/risk_reports/{made['id']}/content")
        self.assertTrue(sealed["valid"])
        self.assertEqual(sealed["report"]["summary"]["total"], 1)
        with self.db() as db:
            text = db.execute("SELECT content_json FROM tdr_risk_reports WHERE id=?", (made["id"],)).fetchone()["content_json"]
        self.assertEqual(hashlib.sha256(text.encode("utf-8")).hexdigest(), sealed["sha256"])
        self.risk(title="Rapordan sonra")
        self.assertEqual(self.ok("GET", f"/risk_reports/{made['id']}/content")["report"]["summary"]["total"], 1)
        self.assertIn(self.call("PATCH", f"/risk_reports/{made['id']}", {"title": "x"})[0], (404, 405))
        self.assertEqual(self.call("GET", "/risks/report?company_id=abc")[0], 400)
