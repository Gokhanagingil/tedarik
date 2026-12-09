"""Bölüm 03 (performans ve anket) açık [Eksik] noktaları (K-065).

PRF-AN-04 ölçüm kuralları, 05 hedef tutmayan ölçümde olay ve bildirim, 09 olay referansı tekilliği, 10 Firma 360 olay
özeti, 12 değerlendirme tamamlama denetimi, 13 kriter ağırlığı ve pasif kriter, 14 sonuç kararı ve dört göz onayı,
21 yeni sürümle öncekini kaldırma, 23 süzgeçle hedefleme, 24 davet bildirimi ve hatırlatma, 26 davetli doğrulaması,
birim kırılımı ve dönem kuralı, 32 sinyal başvurusu, angajman bağı ve var olan riske bağlama, 35 yanıt izi,
36 dışa aktarım, eğilim ve skor kartında anket puanı. Veriler sentetiktir.
"""
import importlib.util
import json
import unittest
from datetime import date, timedelta

from test_anket import AnketTabani
from test_bolum03_riskler import KampanyaYardimci
from test_kisiler import KisiBase
from test_tedarik import KEY, Base

from tedarik import crud
from tedarik.db import utcnow
from tedarik.modules.core import POLICY_RULES

MCP = {"X-API-Key": KEY}
HAS_XLSX = bool(importlib.util.find_spec("defusedxml"))
PLAN = "Tedarikçiden 30 gün içinde düzeltici plan istenecek; ilişki sahibi aylık izleyecek."


def day(offset):
    return (date.today() + timedelta(days=offset)).isoformat()


def first_of_month(months_back=0):
    first = date.today().replace(day=1)
    for _ in range(months_back):
        first = (first - timedelta(days=1)).replace(day=1)
    return first.isoformat()


def notifications(case, event):
    with case.db() as db:
        return [dict(r) for r in db.execute("SELECT username, subject, body, link FROM tdr_notifications WHERE event=? "
                                            "ORDER BY id", (event,)).fetchall()]


def policy(case, code, value):
    with case.db() as db:
        db.execute("UPDATE tdr_policies SET value_json=? WHERE code=?", (json.dumps(value), code))


# ------------------------------------------------------------------ SLA ölçümü ve olaylar

class Olcum(Base):
    def setUp(self):
        super().setUp()
        self.unit, self.item, self.supplier, self.engagement = self.base_data()
        self.ok("PATCH", f"/suppliers/{self.supplier}", {"owner": "mehmet"})
        made = self.ok("POST", "/sla_definitions", {"engagement_id": self.engagement, "name": "Erişilebilirlik",
                                                    "target_value": 99.5})
        self.sla = self.ok("GET", f"/sla_definitions/{made['id']}")
        self.month = first_of_month(2)

    def measure(self, value, period=None, sla=None, **kw):
        return self.call("POST", "/sla_measurements", {"sla_id": sla or self.sla["id"], "period_start": period or self.month,
                                                       "actual_value": value}, **kw)

    def test_olcum_kurallari(self):                          # PRF-AN-04
        status, reply = self.measure(99.9, period=self.month[:8] + "15")
        self.assertEqual(status, 400)
        self.assertIn("ayın ilk günü", reply["error"])
        quarterly = self.ok("POST", "/sla_definitions", {"engagement_id": self.engagement, "name": "Çeyrek raporu",
                                                         "target_value": 95, "period": "quarterly"})["id"]
        status, reply = self.measure(97, period="2026-02-01", sla=quarterly)
        self.assertEqual(status, 400)
        self.assertIn("çeyreğin ilk günü", reply["error"])
        self.assertEqual(self.measure(97, period="2026-04-01", sla=quarterly)[0], 201)
        future = (date.today().replace(day=1) + timedelta(days=32)).replace(day=1).isoformat()
        status, reply = self.measure(99.9, period=future)
        self.assertEqual(status, 400)
        self.assertIn("Henüz başlamamış", reply["error"])
        for value in (100.5, -1):
            status, reply = self.measure(value)
            self.assertEqual(status, 400, value)
        self.assertEqual(self.call("POST", "/sla_definitions", {"engagement_id": self.engagement, "name": "Hatalı",
                                                                "target_value": 120})[0], 400)
        hours = self.ok("POST", "/sla_definitions", {"engagement_id": self.engagement, "name": "Çözüm süresi",
                                                     "unit": "hours", "target_value": 4, "direction": "lower_better"})
        self.assertEqual(self.measure(130, sla=hours["id"])[0], 201)          # saat biriminde 100 üstü geçerli
        self.ok("PATCH", f"/sla_definitions/{self.sla['id']}", {"active": 0})
        status, reply = self.measure(99.9)
        self.assertEqual(status, 400)
        self.assertIn("pasif", reply["error"])

    def test_hedef_tutmayan_olcum_olay_ve_bildirim(self):    # PRF-AN-05
        self.assertEqual(self.measure(99.9)[0], 201)
        self.assertEqual(self.ok("GET", "/performance_events"), [])               # tutan ölçüm olay açmaz
        status, made = self.measure(98.2, period=first_of_month(1))
        self.assertEqual(status, 201)
        events = self.ok("GET", "/performance_events")
        self.assertEqual(len(events), 1)
        event = events[0]
        reference = f"{self.sla['code']}:{first_of_month(1)}"
        self.assertEqual((event["event_type"], event["reference"], event["engagement_id"], event["source"],
                          event["recorded_by"]), ("sla_breach", reference, self.engagement, "manual", "system"))
        self.assertIn("kendiliğinden", event["description"])
        sent = notifications(self, "sla.missed")
        self.assertEqual(sorted(n["username"] for n in sent), ["ayse", "mehmet"])
        self.assertEqual(sent[0]["link"], f"#/r/sla_measurements/{made['id']}")
        # politika kapalıysa olay yazılmaz, bildirim yine gider
        policy(self, "sla.missed_event", False)
        self.assertEqual(self.measure(97.0, period=first_of_month(3))[0], 201)
        self.assertEqual(len(self.ok("GET", "/performance_events")), 1)
        self.assertEqual(len(notifications(self, "sla.missed")), 4)
        policy(self, "sla.missed_event", True)
        # düzeltmeyle hedef tutmaz hale gelen ölçüm de olay açar
        good = self.measure(99.8, period=first_of_month(4))[1]["id"]
        self.ok("POST", f"/sla_measurements/{good}/correct",
                {"actual_value": 98.0, "reason": "İzleme aracının raporu yeniden alındı; kesinti eksik sayılmıştı."})
        refs = {e["reference"] for e in self.ok("GET", "/performance_events")}
        self.assertIn(f"{self.sla['code']}:{first_of_month(4)}", refs)
        from tedarik import notify
        self.assertIn("sla.missed", notify.EVENTS)

    def test_ayni_referans_ikinci_kez_kaydedilmez(self):     # PRF-AN-09
        event = {"supplier_id": self.supplier, "event_type": "incident", "occurred_at": "2026-09-03T10:00:00+03:00",
                 "description": "Hizmet kesintisi", "reference": "INC0042"}
        first = self.ok("POST", "/performance_events", event)["id"]
        status, reply = self.call("POST", "/performance_events", {**event, "reference": "inc0042"})
        self.assertEqual(status, 409)
        self.assertIn(f"olay #{first}", reply["error"])
        status, _ = self.call("POST", "/performance_events", {**event, "source": "mcp"}, headers=MCP)
        self.assertEqual(status, 409)                                          # MCP de aynı olayı ikinci kez yazamaz
        other = self.ok("POST", "/suppliers", {"name": "Başka Bilişim A.Ş."})["id"]
        self.ok("POST", "/performance_events", {**event, "supplier_id": other})          # başka tedarikçide serbest
        second = self.ok("POST", "/performance_events", {**event, "reference": "INC0043"})["id"]
        self.assertEqual(self.call("PATCH", f"/performance_events/{second}", {"reference": "INC0042"})[0], 409)
        self.ok("PATCH", f"/performance_events/{first}", {"severity": "high"})       # kendi referansıyla güncellenir
        self.ok("POST", "/performance_events", {**event, "reference": None, "description": "Referanssız kayıt"})
        self.ok("POST", "/performance_events", {**event, "reference": None, "description": "İkinci referanssız"})

    def test_firma_360_olay_ozeti(self):                     # PRF-AN-10
        for kind, severity in (("incident", "high"), ("incident", "critical"), ("delivery_delay", "high"),
                               ("praise", "low")):
            self.ok("POST", "/performance_events", {"supplier_id": self.supplier, "event_type": kind,
                                                    "severity": severity, "occurred_at": day(-20) + "T10:00:00+03:00",
                                                    "description": "Sentetik olay"})
        self.ok("POST", "/performance_events", {"supplier_id": self.supplier, "event_type": "incident", "severity": "low",
                                                "occurred_at": day(-400) + "T10:00:00+03:00", "description": "Eski"})
        card = self.ok("GET", f"/suppliers/{self.supplier}/scorecard")
        self.assertEqual(card["events_total"], 4)
        self.assertEqual(card["events"][0], {"event_type": "incident", "count": 2})
        self.assertEqual({x["severity"]: x["count"] for x in card["events_by_severity"]},
                         {"high": 2, "critical": 1, "low": 1})


# ------------------------------------------------------------------ dönemsel değerlendirme

class Degerlendirme(Base):
    def setUp(self):
        super().setUp()
        self.unit, self.item, self.supplier, self.engagement = self.base_data()
        self.criteria = [c["id"] for c in self.ok("GET", "/review_criteria")]
        self.period = {"supplier_id": self.supplier, "period_start": day(-120), "period_end": day(-30)}
        self.ayse = self.make("SUPPLIER_MANAGER", "ayse")
        self.mehmet = self.make("SUPPLIER_MANAGER", "mehmet")

    def review(self, app=None, scores=None):
        rid = self.ok("POST", "/performance_reviews", self.period, app=app or self.ayse)["id"]
        for cid in (self.criteria if scores is None else scores):
            self.ok("POST", "/review_scores", {"review_id": rid, "criterion_id": cid, "score": 3}, app=app or self.ayse)
        return rid

    def complete(self, rid, body, app=None):
        return self.call("POST", f"/performance_reviews/{rid}/complete", body, app=app or self.ayse)

    def test_tamamlama_denetimi(self):                       # PRF-AN-12
        status, reply = self.call("POST", "/performance_reviews", {**self.period, "period_end": day(-200)})
        self.assertEqual(status, 400)
        self.assertIn("başlangıcından önce", reply["error"])
        status, reply = self.call("POST", "/performance_reviews", {**self.period, "period_end": day(5)})
        self.assertEqual(status, 400)
        self.assertIn("bugünden sonra", reply["error"])
        rid = self.review(scores=self.criteria[:1])
        status, reply = self.complete(rid, {})
        self.assertEqual(status, 400)
        self.assertIn("Sonuç kararını seçin", reply["error"])
        status, reply = self.complete(rid, {"outcome": "continue"})
        self.assertEqual(status, 400)
        self.assertIn("tüm etkin kriterleri", reply["error"])
        for cid in self.criteria[1:]:
            self.ok("POST", "/review_scores", {"review_id": rid, "criterion_id": cid, "score": 4}, app=self.ayse)
        status, done = self.complete(rid, {"outcome": "continue"})
        self.assertEqual((status, done["status"], done["outcome"]), (200, "completed", "continue"))
        # kurum kısmi puanlamaya izin verebilir; puansız değerlendirme yine tamamlanmaz
        policy(self, "review.require_all_criteria", False)
        other = self.ok("POST", "/suppliers", {"name": "Kısmi A.Ş.", "tier": "critical"})["id"]
        empty = self.ok("POST", "/performance_reviews", {**self.period, "supplier_id": other}, app=self.ayse)["id"]
        self.assertEqual(self.complete(empty, {"outcome": "continue"})[0], 400)
        self.ok("POST", "/review_scores", {"review_id": empty, "criterion_id": self.criteria[0], "score": 4}, app=self.ayse)
        self.assertEqual(self.complete(empty, {"outcome": "continue"})[0], 200)
        with self.assertRaises(crud.Invalid):
            POLICY_RULES["review.require_all_criteria"]("evet")

    def test_kriter_agirligi_ve_pasif_kriter(self):          # PRF-AN-13
        for weight in (0, -1, 101, 2.5):
            status, reply = self.call("POST", "/review_criteria", {"name": f"Ağırlık {weight}", "weight": weight})
            self.assertEqual(status, 400, weight)
        made = self.ok("POST", "/review_criteria", {"name": "Sürdürülebilirlik", "weight": 2})["id"]
        self.assertEqual(self.call("PATCH", f"/review_criteria/{made}", {"weight": 0})[0], 400)
        self.ok("PATCH", f"/review_criteria/{made}", {"active": 0})
        rid = self.review()
        status, reply = self.call("POST", "/review_scores", {"review_id": rid, "criterion_id": made, "score": 4},
                                  app=self.ayse)
        self.assertEqual(status, 400)
        self.assertIn("pasif", reply["error"])
        self.assertEqual(self.complete(rid, {"outcome": "continue"})[0], 200)        # pasif kriter zorunlu değil

    def test_sonuc_karari_ve_dort_goz_onayi(self):           # PRF-AN-14
        rid = self.review()
        status, reply = self.complete(rid, {"outcome": "warning"})
        self.assertEqual(status, 400)
        self.assertIn("eylemi yazın", reply["error"])
        self.assertEqual(self.complete(rid, {"outcome": "kapat"})[0], 400)
        status, sent = self.complete(rid, {"outcome": "warning", "action_plan": PLAN})
        self.assertEqual((status, sent["status"], sent["outcome"], sent["action_plan"]), (200, "submitted", "warning", PLAN))
        self.assertTrue(sent["submitted_at"])
        self.assertEqual(self.ok("GET", f"/suppliers/{self.supplier}/scorecard")["review"]["reviews"], 0)
        # onay bekleyen değerlendirme ve puanları değişmez; değerlendiren kendi kararını onaylayamaz
        score = self.ok("GET", f"/review_scores?review_id={rid}")[0]["id"]
        self.assertEqual(self.call("PATCH", f"/review_scores/{score}", {"score": 5}, app=self.ayse)[0], 409)
        self.assertEqual(self.call("PATCH", f"/performance_reviews/{rid}", {"comment": "x"}, app=self.ayse)[0], 409)
        self.assertEqual(self.call("POST", f"/performance_reviews/{rid}/approve", {}, app=self.ayse)[0], 403)
        self.assertEqual(self.call("POST", f"/performance_reviews/{rid}/approve", {},
                                   app=self.make("UNIT_USER", "deniz"))[0], 403)
        work = self.ok("GET", "/my-work", app=self.mehmet)
        self.assertEqual([r["id"] for r in work["reviews_to_approve"]], [rid])
        self.assertNotIn(rid, [r["id"] for r in self.ok("GET", "/my-work", app=self.ayse).get("reviews_to_approve", [])])
        # iade: gerekçe zorunlu; taslağa döner, değerlendirenin işlerine düşer
        self.assertEqual(self.call("POST", f"/performance_reviews/{rid}/return", {"note": "kısa"}, app=self.mehmet)[0], 400)
        back = self.ok("POST", f"/performance_reviews/{rid}/return",
                       {"note": "Eylem planına tarih ve sorumlu ekleyin."}, app=self.mehmet)
        self.assertEqual((back["status"], back["return_note"], back["submitted_at"]),
                         ("draft", "Eylem planına tarih ve sorumlu ekleyin.", None))
        drafts = self.ok("GET", "/my-work", app=self.ayse)["reviews_draft"]
        self.assertEqual([(r["id"], r["return_note"]) for r in drafts], [(rid, "Eylem planına tarih ve sorumlu ekleyin.")])
        self.ok("PATCH", f"/review_scores/{score}", {"score": 2}, app=self.ayse)          # taslak yeniden düzenlenir
        self.assertEqual(self.complete(rid, {"outcome": "warning", "action_plan": PLAN + " Sorumlu: Ayşe."})[1]["status"],
                         "submitted")
        done = self.ok("POST", f"/performance_reviews/{rid}/approve", {"note": "Uygun."}, app=self.mehmet)
        self.assertEqual((done["status"], done["approved_by"], done["return_note"]), ("completed", "mehmet", None))
        self.assertTrue(done["completed_at"])
        self.assertEqual(self.ok("GET", f"/suppliers/{self.supplier}/scorecard")["review"]["reviews"], 1)
        self.assertEqual(self.call("POST", f"/performance_reviews/{rid}/return", {"note": "Geç kalmış iade."},
                                   app=self.mehmet)[0], 409)
        methods = [e["method"] for e in self.ok("GET", f"/audit_log?object_type=performance_reviews&object_id={rid}")]
        for method in ("SUBMIT", "RETURN", "APPROVE"):
            self.assertIn(method, methods)
        notified = {n["username"] for n in notifications(self, "review.approval")}
        self.assertIn("ayse", notified)                      # iade ve onay değerlendirene bildirilir
        self.assertNotIn("mehmet", notified)                 # karar veren kendine ileti almaz
        # Devam kararı ve onay listesi dışındaki karar doğrudan tamamlanır (kurum değiştirebilir)
        other = self.ok("POST", "/suppliers", {"name": "Devam A.Ş.", "tier": "important"})["id"]
        self.period["supplier_id"] = other
        plain = self.review()
        self.assertEqual(self.complete(plain, {"outcome": "continue"})[1]["status"], "completed")
        policy(self, "review.approval_outcomes", ["exit"])
        improve = self.review()
        self.assertEqual(self.complete(improve, {"outcome": "improve", "action_plan": PLAN})[1]["status"], "completed")
        with self.assertRaises(crud.Invalid):
            POLICY_RULES["review.approval_outcomes"](["kapat"])

    def test_sorumlu_oldugu_tedarikcinin_degerlendirme_vadesi(self):    # PRF-AN-14 (atama)
        long_ago = day(-800)
        self.ok("PATCH", f"/suppliers/{self.supplier}", {"owner": "ayse"})
        with self.db() as db:
            db.execute("UPDATE tdr_firm_relations SET start_date=? WHERE supplier_id=?", (long_ago, self.supplier))
        due = self.ok("GET", "/my-work", app=self.ayse)["reviews_due"]
        self.assertEqual([(r["id"], r["state"]) for r in due], [(self.supplier, "overdue")])
        self.assertGreaterEqual(self.ok("GET", "/my-work", app=self.ayse)["overdue"], 1)
        self.assertNotIn("reviews_due", {k for k, v in self.ok("GET", "/my-work", app=self.mehmet).items() if v})
        rid = self.review()                                  # taslak varken vade listesinde tekrar görünmez
        self.assertEqual(self.ok("GET", "/my-work", app=self.ayse)["reviews_due"], [])
        self.complete(rid, {"outcome": "continue"})
        self.assertEqual(self.ok("GET", "/my-work", app=self.ayse)["reviews_due"], [])


# ------------------------------------------------------------------ anket şablonu ve hedefleme

class SurumYayimi(AnketTabani):                               # PRF-AN-21
    def test_yeni_surum_yayimlaninca_oncekini_kaldirma_secenegi(self):
        template, _ = self.template()
        self.ok("POST", f"/survey_templates/{template}/publish", {})
        v2 = self.ok("POST", f"/survey_templates/{template}/copy", {})["id"]
        self.assertEqual(self.ok("GET", f"/survey_templates/{v2}/structure")["other_published"], [1])
        kept = self.ok("POST", f"/survey_templates/{v2}/publish", {})
        self.assertEqual(kept["retired_versions"], [])
        self.assertEqual(self.ok("GET", f"/survey_templates/{template}")["status"], "published")   # seçenek verilmedi
        v3 = self.ok("POST", f"/survey_templates/{v2}/copy", {})["id"]
        self.assertEqual(self.ok("GET", f"/survey_templates/{v3}/structure")["other_published"], [1, 2])
        published = self.ok("POST", f"/survey_templates/{v3}/publish", {"retire_previous": True})
        self.assertEqual((published["status"], published["retired_versions"]), ("published", [1, 2]))
        self.assertEqual({self.ok("GET", f"/survey_templates/{t}")["status"] for t in (template, v2)}, {"retired"})
        retire = [e for e in self.ok("GET", f"/audit_log?object_type=survey_templates&object_id={template}")
                  if e["method"] == "RETIRE"]
        self.assertEqual(json.loads(retire[0]["changes_json"])["replaced_by"], v3)
        self.assertEqual(self.call("POST", "/survey_campaigns", {"name": "Eski", "template_id": template,
                                                                 "subject": "supplier"})[0], 400)


class Hedefleme(AnketTabani):                                 # PRF-AN-23
    def setUp(self):
        super().setUp()
        self.ok("PATCH", f"/suppliers/{self.supplier}", {"segment": "strategic"})
        self.ok("PATCH", f"/suppliers/{self.other}", {"segment": "routine"})
        self.third = self.ok("POST", "/suppliers", {"name": "Üçüncü Hizmet A.Ş.", "tier": "important",
                                                    "segment": "strategic"})["id"]
        self.kind = self.ok("POST", "/supplier_types", {"name": "Hedefleme deneme tipi"})["id"]   # kurulum tipleriyle çakışmaz (FRM-AN-05)
        with self.db() as db:
            db.execute("INSERT INTO tdr_supplier_type_map (supplier_id, type_id) VALUES (?,?)", (self.third, self.kind))
        self.sales = self.ok("POST", "/org_units", {"name": "Satış"})["id"]
        self.ok("POST", "/engagements", {"supplier_id": self.other, "catalog_item_id": self.item,
                                         "org_unit_id": self.sales, "criticality": "low"})

    def campaign(self, subject="supplier"):
        template, _ = self.template()
        return self.ok("POST", "/survey_campaigns", {"name": "Hedefli", "template_id": template, "subject": subject})["id"]

    def targets(self, campaign, body):
        return self.ok("POST", f"/survey_campaigns/{campaign}/targets", {**body, "preview": True})

    def names(self, reply):
        return sorted(x["id"] for x in reply["items"])

    def test_suzgecler_birlikte_uygulanir(self):
        k = self.campaign()
        self.assertEqual(self.names(self.targets(k, {"tier": ["critical", "important"]})),
                         sorted([self.supplier, self.other, self.third]))
        self.assertEqual(self.names(self.targets(k, {"segment": "strategic"})), sorted([self.supplier, self.third]))
        self.assertEqual(self.names(self.targets(k, {"segment": "strategic", "tier": "important"})), [self.third])
        self.assertEqual(self.names(self.targets(k, {"type_id": self.kind})), [self.third])
        self.assertEqual(self.names(self.targets(k, {"org_unit_id": self.sales})), [self.other])
        self.assertEqual(self.names(self.targets(k, {"org_unit_id": self.unit})), [self.supplier])
        self.assertEqual(self.names(self.targets(k, {"criticality": ["low"]})), [self.other])
        self.assertEqual(self.call("POST", f"/survey_campaigns/{k}/targets", {"segment": "yok"})[0], 400)
        self.assertEqual(self.call("POST", f"/survey_campaigns/{k}/targets", {"type_id": "abc"})[0], 400)
        self.assertEqual(self.call("POST", f"/survey_campaigns/{k}/targets", {})[0], 400)
        self.assertEqual(self.ok("GET", f"/survey_campaigns/{k}/context")["targets"], [])     # ön izleme yazmaz
        added = self.ok("POST", f"/survey_campaigns/{k}/targets", {"segment": "strategic"})
        self.assertEqual(added, {"added": 2, "skipped": 0})
        self.assertEqual(self.ok("POST", f"/survey_campaigns/{k}/targets", {"tier": "critical"}),
                         {"added": 1, "skipped": 1})

    def test_anket_vadesi_gelenler(self):
        with self.db() as db:                     # yalnızca ilk tedarikçinin ilişkisi eski: anket vadesi geçmiş
            db.execute("UPDATE tdr_firm_relations SET start_date=? WHERE supplier_id=?", (day(-800), self.supplier))
        k = self.campaign()
        self.assertEqual(self.names(self.targets(k, {"due": True})), [self.supplier])
        self.assertEqual(self.ok("POST", f"/survey_campaigns/{k}/targets", {"due": True}), {"added": 1, "skipped": 0})

    def test_angajman_kampanyasinda_kritiklik_ve_birim(self):
        k = self.campaign("engagement")
        reply = self.targets(k, {"criticality": "low"})
        self.assertEqual([x["code"][:4] for x in reply["items"]], ["ANG-"])
        self.assertEqual(reply["matched"], 1)
        self.assertEqual(self.ok("POST", f"/survey_campaigns/{k}/targets", {"org_unit_id": self.unit}),
                         {"added": 1, "skipped": 0})
        target = self.ok("GET", f"/survey_campaigns/{k}/context")["targets"][0]
        self.assertEqual((target["supplier_id"], target["engagement_id"]), (self.supplier, self.engagement))


# ------------------------------------------------------------------ davet, bildirim, hatırlatma

class DavetBildirimi(KampanyaYardimci):                       # PRF-AN-24
    def test_acilista_ve_acik_kampanyaya_eklenince_bildirim(self):
        template, _ = self.template()
        campaign = self.open_campaign(template, closes_on=day(20))
        sent = notifications(self, "survey.invited")
        self.assertEqual(sorted(n["username"] for n in sent), ["ayse", "can", "mert"])
        self.assertEqual(sent[0]["link"], "#/my-surveys")
        self.assertIn(day(20), sent[0]["body"])
        self.ok("POST", f"/survey_campaigns/{campaign}/invite", {"respondents": ["ayse", "zeynep"]})
        self.assertEqual(sorted(n["username"] for n in notifications(self, "survey.invited")),
                         ["ayse", "can", "mert", "zeynep"])          # var olan davetliye ikinci ileti gitmez
        draft = self.ok("POST", "/survey_campaigns", {"name": "Taslak", "template_id": template,
                                                      "subject": "supplier"})["id"]
        self.ok("POST", f"/survey_campaigns/{draft}/targets", {"supplier_ids": [self.supplier]})
        self.ok("POST", f"/survey_campaigns/{draft}/invite", {"respondents": ["deniz"]})
        self.assertNotIn("deniz", {n["username"] for n in notifications(self, "survey.invited")})   # taslakta gitmez

    def test_kapanistan_once_hatirlatma(self):
        from tedarik.modules.surveys import remind_pending_invitations
        template, q = self.template()
        soon = self.open_campaign(template, closes_on=day(2))
        self.open_campaign(template, respondents=("deniz",), closes_on=day(9))          # pencerenin dışında
        self.answer("ayse", soon, {q["kalite"]: 4, q["olay"]: "no"})
        with self.db() as db:
            remind_pending_invitations(db, self.app)
            remind_pending_invitations(db, self.app)                                   # ikinci çalıştırma yeni ileti yazmaz
        sent = notifications(self, "survey.reminder")
        self.assertEqual(sorted(n["username"] for n in sent), ["can", "mert"])
        self.assertIn("2 gün kaldı", sent[0]["body"])
        self.ok("PATCH", f"/survey_campaigns/{soon}", {"closes_on": day(3)})        # kapanış uzarsa yeniden hatırlatılır
        policy(self, "survey.reminder_days", 0)
        with self.db() as db:
            remind_pending_invitations(db, self.app)
        self.assertEqual(len(notifications(self, "survey.reminder")), 2)
        policy(self, "survey.reminder_days", 5)
        with self.db() as db:
            remind_pending_invitations(db, self.app)
        self.assertEqual(len(notifications(self, "survey.reminder")), 4)
        from tedarik import notify
        self.assertTrue({"survey.invited", "survey.reminder"} <= set(notify.EVENTS))


class DavetliDogrulama(KisiBase):                             # PRF-AN-26 (kişi oturumu: sıkı doğrulama)
    def test_davetli_etkin_kullanici_olmali(self):
        supplier = self.request_ok("POST", "/suppliers", {"name": "Davet Bilişim A.Ş.", "tier": "critical"})["id"]
        template = next(t for t in self.request_ok("GET", "/survey_templates") if t["purpose"] == "satisfaction")["id"]
        campaign = self.request_ok("POST", "/survey_campaigns", {"name": "Doğrulama", "template_id": template,
                                                                 "subject": "supplier"})["id"]
        self.request_ok("POST", f"/survey_campaigns/{campaign}/targets", {"supplier_ids": [supplier]})
        status, reply = self.request("POST", f"/api/tdr/survey_campaigns/{campaign}/invite",
                                     {"respondents": ["ayse.kaya", "olmayan.kisi", "eski.calisan"]}, cookie=self.admin)
        self.assertEqual(status, 400)
        self.assertIn("olmayan.kisi", reply["error"])
        self.assertIn("devre dışı", reply["error"])
        self.assertEqual(self.request_ok("GET", f"/survey_campaigns/{campaign}/context")["invitations"], [])
        self.request_ok("POST", f"/survey_campaigns/{campaign}/invite", {"respondents": ["Ayşe Kaya", "izleyici"]})
        invited = self.request_ok("GET", f"/survey_campaigns/{campaign}/context")["invitations"]
        self.assertEqual(sorted(i["respondent"] for i in invited), ["ayse.kaya", "izleyici"])
        status, reply = self.request("POST", "/api/tdr/survey_campaigns", {
            "name": "Ters dönem", "template_id": template, "period_start": "2026-06-30", "period_end": "2026-01-01"},
            cookie=self.admin)
        self.assertEqual(status, 400)
        self.assertIn("dönemin sonu", reply["error"])


class BirimKirilimi(KampanyaYardimci):                        # PRF-AN-26 (birim)
    def setUp(self):
        super().setUp()
        self.sales = self.ok("POST", "/org_units", {"name": "Satış"})["id"]
        with self.db() as db:
            for name, unit in (("ayse", self.unit), ("can", self.sales), ("mert", self.sales)):
                uid = db.execute("INSERT INTO users (username, display_name, is_active, created_at) VALUES (?,?,1,?)",
                                 (name, name.title(), utcnow())).lastrowid
                db.execute("INSERT INTO tdr_user_units (user_id, org_unit_id, assigned_by, assigned_at) VALUES (?,?,?,?)",
                           (uid, unit, "dev", utcnow()))

    def test_davet_birimi_ve_birim_bazinda_sonuc(self):
        template, q = self.template()
        campaign = self.open_campaign(template)
        invites = {i["respondent"]: i["org_unit_id"] for i in self.ok("GET", f"/survey_campaigns/{campaign}/context")
                   ["invitations"]}
        self.assertEqual(invites, {"ayse": self.unit, "can": self.sales, "mert": self.sales})
        self.answer("ayse", campaign, {q["kalite"]: 5, q["olay"]: "no"})
        self.answer("can", campaign, {q["kalite"]: 1, q["olay"]: "no"})
        units = {u["name"]: u for u in self.ok("GET", f"/survey_campaigns/{campaign}/results")["units"]}
        self.assertEqual((units["Satış"]["invited"], units["Satış"]["answered"], units["Satış"]["response_rate"],
                          units["Satış"]["responses"]), (2, 1, 50.0, 1))
        self.assertEqual(units["Bilgi Teknolojileri"]["responses"], 1)
        self.assertGreater(units["Bilgi Teknolojileri"]["average_score"], units["Satış"]["average_score"])
        # açıkça verilen birim kişinin biriminin yerine geçer
        self.ok("POST", f"/survey_campaigns/{campaign}/invite", {"respondents": ["deniz"], "org_unit_id": self.sales})
        self.assertEqual({i["org_unit_id"] for i in self.ok("GET", f"/survey_campaigns/{campaign}/context")["invitations"]
                          if i["respondent"] == "deniz"}, {self.sales})

    def test_anonim_kampanyada_yalnizca_katilim(self):
        template, q = self.template()
        campaign = self.open_campaign(template, anonymous=1, min_responses=2)
        self.answer("ayse", campaign, {q["kalite"]: 5, q["olay"]: "no"})
        self.answer("can", campaign, {q["kalite"]: 3, q["olay"]: "no"})
        units = {u["name"]: u for u in self.ok("GET", f"/survey_campaigns/{campaign}/results")["units"]}
        self.assertEqual((units["Satış"]["answered"], units["Satış"]["responses"], units["Satış"]["average_score"]),
                         (1, None, None))


# ------------------------------------------------------------------ risk sinyali

class SinyalBaglantisi(KampanyaYardimci):                     # PRF-AN-32
    def low(self, q):
        return {q["kalite"]: 1, q["olay"]: "yes", q["ayrinti"]: "Kesinti yaşandı", q["tavsiye"]: 2}

    def engagement_campaign(self, template):
        second = self.ok("POST", "/engagements", {"supplier_id": self.supplier, "catalog_item_id": self.item,
                                                  "org_unit_id": self.unit})["id"]
        campaign = self.ok("POST", "/survey_campaigns", {"name": "Angajman anketi", "template_id": template,
                                                         "subject": "engagement"})["id"]
        self.ok("POST", f"/survey_campaigns/{campaign}/targets", {"engagement_ids": [self.engagement, second]})
        self.ok("POST", f"/survey_campaigns/{campaign}/invite", {"respondents": ["ayse"]})
        self.ok("POST", f"/survey_campaigns/{campaign}/open", {})
        app = self.as_user("ayse")
        for target in self.ok("GET", f"/survey_campaigns/{campaign}/context")["targets"]:
            started = self.ok("POST", f"/survey_campaigns/{campaign}/responses", {"target_id": target["id"]}, app=app)
            self.ok("POST", f"/survey_responses/{started['response_id']}/answers",
                    {"answers": [{"question_id": k, "value": v} for k, v in self.low(self.q).items()], "submit": True},
                    app=app)
        return campaign, second

    def test_angajman_sinyali_ayri_ve_riske_tasinir(self):
        template, self.q = self.template()
        campaign, second = self.engagement_campaign(template)
        signals = [s for s in self.ok("GET", f"/survey_campaigns/{campaign}/results")["risk_signals"]
                   if s["category"] == "security"]
        self.assertEqual(sorted(s["engagement_id"] for s in signals), sorted([self.engagement, second]))
        self.assertEqual(len({s["origin_ref"] for s in signals}), 2)
        self.assertTrue(all(s["origin_ref"].endswith(f":e{s['engagement_id']}") for s in signals))
        made = self.ok("POST", f"/survey_campaigns/{campaign}/risk-signals", {"origin_refs": [signals[0]["origin_ref"]]})
        risk = self.ok("GET", f"/supplier_risks/{made['created'][0]}")
        self.assertEqual((risk["engagement_id"], risk["supplier_id"], risk["source"]),
                         (signals[0]["engagement_id"], self.supplier, "survey"))
        after = {s["origin_ref"]: s for s in self.ok("GET", f"/survey_campaigns/{campaign}/results")["risk_signals"]}
        self.assertIsNone(after[signals[1]["origin_ref"]]["risk"])       # ikinci angajmanın sinyali ayrı kalır

    def test_var_olan_acik_riske_kanit_olarak_baglanir(self):
        template, q = self.template()
        campaign = self.open_campaign(template)
        for user in ("ayse", "can"):
            self.answer(user, campaign, self.low(q))
        risk = self.ok("POST", "/supplier_risks", {"title": "Güvenlik açığı", "supplier_id": self.supplier,
                                                   "category": "security", "owner": "mehmet"})["id"]
        other_category = self.ok("POST", "/supplier_risks", {"title": "Teslim gecikmesi", "supplier_id": self.supplier,
                                                             "category": "continuity", "owner": "mehmet"})["id"]
        with self.db() as db:                    # değerlendirilmiş risk: yeni kanıt yeniden değerlendirme ister
            db.execute("UPDATE tdr_supplier_risks SET residual_score=6, last_assessed_at=? WHERE id=?", (utcnow(), risk))
        signal = next(s for s in self.ok("GET", f"/survey_campaigns/{campaign}/results")["risk_signals"]
                      if s["category"] == "security")
        self.assertEqual([r["id"] for r in signal["open_risks"]], [risk])
        link = f"/survey_campaigns/{campaign}/risk-signals/link"
        self.assertEqual(self.call("POST", link, {"origin_ref": signal["origin_ref"], "risk_id": other_category})[0], 400)
        self.assertEqual(self.call("POST", link, {"origin_ref": signal["origin_ref"]})[0], 400)
        self.assertEqual(self.call("POST", link, {"origin_ref": signal["origin_ref"], "risk_id": risk},
                                   app=self.as_user("ali"))[0], 403)
        linked = self.ok("POST", link, {"origin_ref": signal["origin_ref"], "risk_id": risk})
        self.assertEqual((linked["risk_id"], linked["needs_reassessment"]), (risk, True))
        self.assertEqual(self.call("POST", link, {"origin_ref": signal["origin_ref"], "risk_id": risk})[0], 409)
        again = next(s for s in self.ok("GET", f"/survey_campaigns/{campaign}/results")["risk_signals"]
                     if s["category"] == "security")
        self.assertEqual((again["risk"]["id"], again["risk"]["linked"], again["open_risks"]), (risk, True, []))
        self.assertEqual(self.ok("POST", f"/survey_campaigns/{campaign}/risk-signals",
                                 {"origin_refs": [signal["origin_ref"]]})["created"], [])     # bağlı sinyal risk açmaz
        context = self.ok("GET", f"/supplier_risks/{risk}/context")
        self.assertEqual(context["needs_reassessment"], 1)
        self.assertEqual(len(context["signal_links"]), 1)
        self.assertIn("ortalama puan", context["signal_links"][0]["summary"])
        with self.assertRaises(Exception):       # bağlantı değişmez kayıttır
            with self.db() as db:
                db.execute("UPDATE tdr_risk_signal_links SET summary='x' WHERE risk_id=?", (risk,))
        methods = [e["method"] for e in self.ok("GET", f"/audit_log?object_type=supplier_risks&object_id={risk}")]
        self.assertIn("LINK_SIGNAL", methods)


# ------------------------------------------------------------------ yanıt izi, dışa aktarım, eğilim

class YanitIzi(KampanyaYardimci):                             # PRF-AN-35
    def trail(self, campaign):
        rows = sorted(self.ok("GET", f"/audit_log?object_type=survey_campaigns&object_id={campaign}"),
                      key=lambda e: e["id"])
        return [(e["method"], e["actor"], json.loads(e["changes_json"] or "null"))
                for e in rows if e["method"] in ("START", "DRAFT")]

    def draft(self, user, campaign, values):
        app = self.as_user(user)
        target = self.ok("GET", f"/survey_campaigns/{campaign}/context")["targets"][0]["id"]
        started = self.ok("POST", f"/survey_campaigns/{campaign}/responses", {"target_id": target}, app=app)
        self.ok("POST", f"/survey_responses/{started['response_id']}/answers",
                {"answers": [{"question_id": k, "value": v} for k, v in values.items()]}, app=app)
        self.ok("POST", f"/survey_campaigns/{campaign}/responses", {"target_id": target}, app=app)   # var olan taslak
        return started["response_id"], target

    def test_baslatma_ve_taslak_izde(self):
        template, q = self.template()
        campaign = self.open_campaign(template)
        response, target = self.draft("ayse", campaign, {q["kalite"]: 4})
        self.assertEqual(self.trail(campaign), [
            ("START", "ayse", {"response_id": response, "target_id": target}),
            ("DRAFT", "ayse", {"response_id": response, "answered": 1})])

    def test_anonim_kampanyada_iz_kisi_tasimaz(self):
        template, q = self.template()
        campaign = self.open_campaign(template, anonymous=1)
        self.draft("ayse", campaign, {q["kalite"]: 4})
        trail = self.trail(campaign)
        self.assertEqual(trail, [("START", "anonim", {"anonymous": True}),
                                 ("DRAFT", "anonim", {"anonymous": True, "answered": 1})])
        self.assertNotIn("ayse", json.dumps(trail))

    def test_anonim_gonderim_izi_kisi_tasimaz(self):                 # K-074
        template, q = self.template()
        campaign = self.open_campaign(template, anonymous=1)
        response, _ = self.draft("ayse", campaign, {q["kalite"]: 4})
        self.ok("POST", f"/survey_responses/{response}/answers",
                {"answers": [{"question_id": q["kalite"], "value": 4}, {"question_id": q["olay"], "value": "no"}],
                 "submit": True}, app=self.as_user("ayse"))
        answers = [e for e in self.ok("GET", f"/audit_log?object_type=survey_campaigns&object_id={campaign}")
                   if e["method"] == "ANSWER"]
        self.assertEqual([(e["actor"], json.loads(e["changes_json"])) for e in answers], [("anonim", {"anonymous": True})])


class SonucRaporu(KampanyaYardimci):                          # PRF-AN-36
    def two_campaigns(self):
        template, q = self.template()
        first = self.open_campaign(template)
        self.answer("ayse", first, {q["kalite"]: 2, q["olay"]: "no"})
        self.answer("can", first, {q["kalite"]: 3, q["olay"]: "no"})
        self.ok("POST", f"/survey_campaigns/{first}/close", {})
        second = self.open_campaign(template)
        self.answer("ayse", second, {q["kalite"]: 5, q["olay"]: "no"})
        self.answer("mert", second, {q["kalite"]: 4, q["olay"]: "no"})
        return first, second

    def test_onceki_kampanyayla_egilim(self):
        first, second = self.two_campaigns()
        old = self.ok("GET", f"/survey_campaigns/{first}/results")
        self.assertIsNone(old["previous"])
        now = self.ok("GET", f"/survey_campaigns/{second}/results")
        self.assertEqual((now["previous"]["id"], now["previous"]["average_score"]), (first, old["average_score"]))
        self.assertEqual(now["previous"]["change"], round(now["average_score"] - old["average_score"], 1))
        target = now["targets"][0]
        self.assertEqual(target["previous_score"], old["targets"][0]["average_score"])
        self.assertGreater(target["change"], 0)

    def test_skor_kartinda_son_kampanya_puani(self):
        first, second = self.two_campaigns()
        card = self.ok("GET", f"/suppliers/{self.supplier}/scorecard")
        result = self.ok("GET", f"/survey_campaigns/{second}/results")
        self.assertEqual((card["survey"]["campaign_id"], card["survey"]["score"], card["survey"]["responses"]),
                         (second, result["targets"][0]["average_score"], 2))
        self.assertEqual(card["survey"]["previous_score"],
                         self.ok("GET", f"/survey_campaigns/{first}/results")["targets"][0]["average_score"])
        self.assertNotIn("survey", self.ok("GET", f"/suppliers/{self.supplier}/scorecard", headers=MCP))
        other = self.ok("GET", f"/suppliers/{self.other}/scorecard")
        self.assertIsNone(other["survey"])

    def test_anonim_kampanyada_esik_alti_puan_gizli(self):
        template, q = self.template()
        campaign = self.open_campaign(template, anonymous=1, min_responses=3)
        self.answer("ayse", campaign, {q["kalite"]: 5, q["olay"]: "no"})
        survey = self.ok("GET", f"/suppliers/{self.supplier}/scorecard")["survey"]
        self.assertEqual((survey["campaign_id"], survey["score"], survey["hidden"]), (campaign, None, True))

    @unittest.skipUnless(HAS_XLSX, "defusedxml kurulu değil (requirements.txt)")
    def test_excel_disa_aktarimi(self):
        from tedarik.vendor import xlsx_io
        first, second = self.two_campaigns()
        status, reply = self.call("GET", f"/survey_campaigns/{second}/results/export")
        self.assertEqual(status, 200)
        self.assertTrue(reply.filename.endswith(".xlsx"))
        sheets = xlsx_io.read_xlsx(reply.content)
        self.assertEqual(list(sheets)[:3], ["Özet", "Sorular", "Tedarikçiler"])
        summary = {row[0]: row[1] for row in sheets["Özet"][1:]}
        self.assertEqual(str(summary["Gönderilen yanıt"]), "2")
        self.assertIn("Önceki kampanya", summary)
        self.assertNotIn("ayse", json.dumps(sheets, ensure_ascii=False, default=str))      # kişi bilgisi yok
        self.assertEqual(self.call("GET", f"/survey_campaigns/{second}/results/export", app=self.as_user("ali"))[0], 403)
        self.assertIn("EXPORT", [e["method"] for e in self.ok(
            "GET", f"/audit_log?object_type=survey_campaigns&object_id={second}")])
        hidden = self.open_campaign(self.template()[0], anonymous=1, min_responses=3)
        sheets = xlsx_io.read_xlsx(self.call("GET", f"/survey_campaigns/{hidden}/results/export")[1].content)
        self.assertEqual(list(sheets), ["Özet"])


if __name__ == "__main__":
    unittest.main()
