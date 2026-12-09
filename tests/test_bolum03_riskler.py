"""Bölüm 03 (performans ve anket) açık [Risk] noktaları (K-052).

PRF-AN-02 ölçüm düzeltmesi, 03 kaynak izi, 07 angajman-tedarikçi uyumu, 15 takvim politikası doğrulaması,
20 koşul bütünlüğü, 22 kullanımdan kaldırma, 25 kendiliğinden kapanış, 31 sinyalde risk iştahı, 37 sinyal için en az
yanıt ve ara sonuç notu. Veriler sentetiktir.
"""
import json
import unittest
from datetime import date, timedelta

from test_anket import AnketTabani
from test_tedarik import KEY, Base

MCP = {"X-API-Key": KEY}
REASON = "Kaynak sistem raporu yeniden alındı; bakım penceresi yanlışlıkla kesinti sayılmıştı."


def day(offset):
    return (date.today() + timedelta(days=offset)).isoformat()


class OlcumVeOlay(Base):
    def setUp(self):
        super().setUp()
        self.unit, self.item, self.supplier, self.engagement = self.base_data()
        self.sla = self.ok("POST", "/sla_definitions", {"engagement_id": self.engagement, "name": "Erişilebilirlik",
                                                        "target_value": 99.5})["id"]

    def test_kullanici_kaydinin_kaynagi_elle(self):          # PRF-AN-03
        body = {"sla_id": self.sla, "period_start": "2026-09-01", "actual_value": 99.9}
        for source in ("mcp", "import"):
            status, reply = self.call("POST", "/sla_measurements", {**body, "source": source})
            self.assertEqual(status, 400, source)
            self.assertIn("Elle", reply["error"])
        created = self.ok("GET", f"/sla_measurements/{self.ok('POST', '/sla_measurements', body)['id']}")
        self.assertEqual((created["source"], created["met"], created["recorded_by"]), ("manual", 1, "dev"))
        self.assertIn(self.call("PATCH", f"/sla_measurements/{created['id']}", {"actual_value": 90})[0], (404, 405))
        event = self.ok("GET", "/performance_events/" + str(self.ok("POST", "/performance_events", {
            "supplier_id": self.supplier, "event_type": "incident", "occurred_at": "2026-09-03T10:00:00+03:00",
            "description": "Yedekleme gecikti"})["id"]))
        self.assertEqual(event["source"], "manual")
        status, reply = self.call("PATCH", f"/performance_events/{event['id']}", {"source": "import"})
        self.assertEqual(status, 400)
        self.assertIn("sonradan değiştirilemez", reply["error"])

    def test_mcp_yalnizca_kendi_kaydini_degistirir(self):    # PRF-AN-03
        event = {"supplier_id": self.supplier, "event_type": "incident", "occurred_at": "2026-09-03T10:00:00+03:00",
                 "description": "İzleme alarmı"}
        self.assertEqual(self.call("POST", "/performance_events", event, headers=MCP)[0], 403)
        machine = self.call("POST", "/performance_events", {**event, "source": "mcp"}, headers=MCP)
        self.assertEqual(machine[0], 201, machine[1])
        self.assertEqual(self.ok("GET", f"/performance_events/{machine[1]['id']}")["source"], "mcp")
        manual = self.ok("POST", "/performance_events", event)["id"]
        self.assertEqual(self.call("PATCH", f"/performance_events/{manual}", {"severity": "low", "source": "mcp"},
                                   headers=MCP)[0], 403)
        self.assertEqual(self.call("PATCH", f"/performance_events/{machine[1]['id']}",
                                   {"severity": "high", "source": "mcp"}, headers=MCP)[0], 200)

    def test_olcum_duzeltmesi_gerekceli_ve_izli(self):       # PRF-AN-02
        m = self.ok("POST", "/sla_measurements", {"sla_id": self.sla, "period_start": "2026-09-01",
                                                  "actual_value": 99.9, "note": "Aylık rapor"})
        self.assertEqual(self.ok("GET", f"/sla_measurements/{m['id']}")["source"], "manual")
        path = f"/sla_measurements/{m['id']}/correct"
        self.assertEqual(self.call("POST", path, {"actual_value": 98.0, "reason": "kısa"})[0], 400)
        self.assertEqual(self.call("POST", path, {"actual_value": "98", "reason": REASON})[0], 400)
        self.assertEqual(self.call("POST", path, {"actual_value": True, "reason": REASON})[0], 400)
        self.assertEqual(self.call("POST", path, {"actual_value": 99.9, "reason": REASON})[0], 409)
        viewer = self.make(role="VIEWER", user="izleyici")
        self.assertEqual(self.call("POST", path, {"actual_value": 98.0, "reason": REASON}, app=viewer)[0], 403)
        fixed = self.ok("POST", path, {"actual_value": 98.0, "reason": REASON})
        self.assertEqual((fixed["actual_value"], fixed["met"], fixed["source"]), (98.0, 0, "manual"))
        self.assertEqual((fixed["recorded_by"], fixed["corrected_by"], fixed["note"]), ("dev", "dev", "Aylık rapor"))
        self.assertTrue(fixed["corrected_at"])
        rows = self.ok("GET", f"/sla_measurement_corrections?measurement_id={m['id']}")
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["old_value"], rows[0]["new_value"], rows[0]["old_met"], rows[0]["new_met"],
                          rows[0]["old_source"], rows[0]["source"], rows[0]["reason"]),
                         (99.9, 98.0, 1, 0, "manual", "manual", REASON))
        audit = self.ok("GET", f"/audit_log?object_type=sla_measurements&object_id={m['id']}")
        correct = next(e for e in audit if e["method"] == "CORRECT")
        self.assertIn(REASON, json.dumps(correct, ensure_ascii=False))
        # düzeltme satırı değişmez: API'de değiştirme ucu yok, veritabanı da reddeder
        self.assertIn(self.call("PATCH", f"/sla_measurement_corrections/{rows[0]['id']}", {"reason": "x"})[0],
                      (404, 405))
        with self.db() as db, self.assertRaises(Exception):
            db.execute("UPDATE tdr_sla_measurement_corrections SET reason='silindi' WHERE id=?", (rows[0]["id"],))
        # ikinci düzeltme de ayrı satır olur
        self.ok("POST", path, {"actual_value": 99.7, "reason": REASON, "note": "Düzeltilmiş rapor"})
        self.assertEqual(len(self.ok("GET", f"/sla_measurement_corrections?measurement_id={m['id']}")), 2)
        self.assertEqual(self.ok("GET", f"/sla_measurements/{m['id']}")["met"], 1)

    def test_mcp_duzeltmesi_yalnizca_mcp_olcumunde(self):    # PRF-AN-02 + 03
        machine = self.call("POST", "/sla_measurements", {"sla_id": self.sla, "period_start": "2026-08-01",
                                                          "actual_value": 99.0, "source": "mcp"}, headers=MCP)
        self.assertEqual(machine[0], 201, machine[1])
        manual = self.ok("POST", "/sla_measurements", {"sla_id": self.sla, "period_start": "2026-09-01",
                                                       "actual_value": 99.0})["id"]
        self.assertEqual(self.call("POST", f"/sla_measurements/{manual}/correct",
                                   {"actual_value": 99.6, "reason": REASON}, headers=MCP)[0], 403)
        own = self.call("POST", f"/sla_measurements/{machine[1]['id']}/correct",
                        {"actual_value": 99.6, "reason": REASON}, headers=MCP)
        self.assertEqual(own[0], 200, own[1])
        self.assertEqual((own[1]["source"], own[1]["met"]), ("mcp", 1))
        # kişinin düzelttiği ölçüm "Elle" olur; MCP artık onu değiştiremez
        self.ok("POST", f"/sla_measurements/{machine[1]['id']}/correct", {"actual_value": 99.2, "reason": REASON})
        self.assertEqual(self.ok("GET", f"/sla_measurements/{machine[1]['id']}")["source"], "manual")
        self.assertEqual(self.call("POST", f"/sla_measurements/{machine[1]['id']}/correct",
                                   {"actual_value": 99.8, "reason": REASON}, headers=MCP)[0], 403)
        sources = [(r["old_source"], r["source"]) for r in
                   self.ok("GET", f"/sla_measurement_corrections?measurement_id={machine[1]['id']}")]
        self.assertEqual(sorted(sources), [("mcp", "manual"), ("mcp", "mcp")])

    def test_angajman_tedarikciye_ait_olmali(self):          # PRF-AN-07
        other = self.ok("POST", "/suppliers", {"name": "Başka Tedarikçi Ltd.", "tier": "standard"})["id"]
        event = {"supplier_id": other, "engagement_id": self.engagement, "event_type": "delivery_delay",
                 "occurred_at": "2026-09-05T09:00:00+03:00", "description": "Teslimat gecikti"}
        status, reply = self.call("POST", "/performance_events", event)
        self.assertEqual(status, 400)
        self.assertIn("seçilen tedarikçiye ait değil", reply["error"])
        good = self.ok("POST", "/performance_events", {**event, "supplier_id": self.supplier})["id"]
        self.assertEqual(self.call("PATCH", f"/performance_events/{good}", {"supplier_id": other})[0], 400)
        self.ok("PATCH", f"/performance_events/{good}", {"description": "Teslimat iki gün gecikti"})
        self.ok("POST", "/performance_events", {**event, "engagement_id": None})          # angajmansız olay serbest
        review = {"supplier_id": other, "engagement_id": self.engagement, "period_start": "2026-07-01",
                  "period_end": "2026-09-30"}
        self.assertEqual(self.call("POST", "/performance_reviews", review)[0], 400)
        draft = self.ok("POST", "/performance_reviews", {**review, "supplier_id": self.supplier})["id"]
        self.assertEqual(self.call("PATCH", f"/performance_reviews/{draft}", {"supplier_id": other})[0], 400)


class TakvimPolitikalari(Base):                           # PRF-AN-15 + 37 politika doğrulayıcıları
    def policy(self, code):
        return next(p for p in self.ok("GET", "/policies?limit=500") if p["code"] == code)

    def set(self, code, value):
        return self.call("PATCH", f"/policies/{self.policy(code)['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": value})

    def test_kritiklik_ay_eslemesi(self):
        for code in ("review.cadence_months", "survey.cadence_months"):
            for bad in ('{"critical": 6, "gold": 3}', '{}', '[6, 12]', '{"critical": 0}', '{"critical": 61}',
                        '{"critical": "6"}', '{"critical": 6.5}'):
                status, reply = self.set(code, bad)
                self.assertEqual(status, 400, (code, bad))
            self.assertEqual(self.set(code, '{"critical": 3, "important": 12}')[0], 200)
            self.assertEqual(json.loads(self.policy(code)["value_json"]), {"critical": 3, "important": 12})

    def test_gun_ve_en_az_yanit(self):
        for bad in ("0", "366", '"30"', "-5"):
            self.assertEqual(self.set("schedule.warning_days", bad)[0], 400, bad)
        self.assertEqual(json.loads(self.policy("survey.signal_min_responses")["value_json"]), 3)
        for bad in ("0", "101", '"3"', "2.5"):
            self.assertEqual(self.set("survey.signal_min_responses", bad)[0], 400, bad)
        self.assertEqual(self.set("survey.signal_min_responses", "2")[0], 200)


class KosulButunlugu(AnketTabani):                         # PRF-AN-20
    def test_kosul_kaynagi_once_gelmeli(self):
        template, q = self.template()           # S1-S3 bölümde; S4, S5 bölümsüz (yanıtlayana en sonda gösterilir)
        section = self.ok("GET", f"/survey_templates/{template}/structure")["sections"][0]["id"]
        status, reply = self.call("POST", "/survey_questions", {
            "template_id": template, "section_id": section, "text": "Neden?", "kind": "text",
            "show_if_json": json.dumps({"question": "S4", "max": 6})})
        self.assertEqual(status, 400)
        self.assertIn("önce gösterilmeli", reply["error"])
        self.assertEqual(self.call("PATCH", f"/survey_questions/{q['kalite']}",
                                   {"show_if_json": json.dumps({"question": "S2", "equals": "yes"})})[0], 400)
        self.ok("PATCH", f"/survey_questions/{q['kanal']}", {"show_if_json": json.dumps({"question": "S4", "min": 7})})

    def test_kaynak_kaldirilamaz_kod_degismez(self):
        template, q = self.template()
        status, reply = self.call("PATCH", f"/survey_questions/{q['olay']}", {"disabled": 1})
        self.assertEqual(status, 400)
        self.assertIn("S3", reply["error"])
        self.assertEqual(self.call("PATCH", f"/survey_questions/{q['kalite']}", {"code": "K1"})[0], 400)
        self.ok("PATCH", f"/survey_questions/{q['kalite']}", {"code": "S1", "text": "Hizmet kalitesi"})
        self.ok("PATCH", f"/survey_questions/{q['ayrinti']}", {"disabled": 1})
        self.ok("PATCH", f"/survey_questions/{q['olay']}", {"disabled": 1})          # artık koşulda kullanılmıyor

    def test_siralama_ve_yayim_kosulu_bozamaz(self):
        template, q = self.template()
        order = [{"id": q["kalite"]}, {"id": q["ayrinti"]}, {"id": q["olay"]}, {"id": q["tavsiye"]}, {"id": q["kanal"]}]
        status, reply = self.call("POST", f"/survey_templates/{template}/reorder", {"questions": order})
        self.assertEqual(status, 400)
        self.assertIn("Koşul hatası", reply["error"])
        self.assertEqual([x["code"] for x in self.ok("GET", f"/survey_templates/{template}/structure")["questions"]],
                         ["S1", "S2", "S3", "S4", "S5"])           # reddedilen sıralama geri alındı
        # eski kayıtta bozuk koşul kalmışsa yayım ve kampanya açılışı durur
        with self.db() as db:
            db.execute("UPDATE tdr_survey_questions SET show_if_json=? WHERE id=?",
                       (json.dumps({"question": "S5", "min": 1}), q["kalite"]))
        status, reply = self.call("POST", f"/survey_templates/{template}/publish", {})
        self.assertEqual(status, 400)
        self.assertIn("S1: koşuldaki S5", reply["error"])
        campaign = self.ok("POST", "/survey_campaigns", {"name": "Bozuk koşul", "template_id": template,
                                                         "subject": "supplier"})["id"]
        self.ok("POST", f"/survey_campaigns/{campaign}/targets", {"supplier_ids": [self.supplier]})
        self.ok("POST", f"/survey_campaigns/{campaign}/invite", {"respondents": ["ayse"]})
        self.assertEqual(self.call("POST", f"/survey_campaigns/{campaign}/open", {})[0], 400)
        self.assertEqual(self.ok("GET", f"/survey_templates/{template}")["status"], "draft")
        # bozuk durumdaki şablonda ilgisiz sıralama yapılabilir (yeni hata doğurmadıkça)
        order = [{"id": q["kalite"]}, {"id": q["olay"]}, {"id": q["ayrinti"]}, {"id": q["kanal"]}, {"id": q["tavsiye"]}]
        self.ok("POST", f"/survey_templates/{template}/reorder", {"questions": order})


class KampanyaYardimci(AnketTabani):
    def open_campaign(self, template, respondents=("ayse", "can", "mert"), **extra):
        campaign = self.ok("POST", "/survey_campaigns", {"name": "Dönem anketi", "template_id": template,
                                                         "subject": "supplier", **extra})["id"]
        self.ok("POST", f"/survey_campaigns/{campaign}/targets", {"supplier_ids": [self.supplier]})
        self.ok("POST", f"/survey_campaigns/{campaign}/invite", {"respondents": list(respondents)})
        self.ok("POST", f"/survey_campaigns/{campaign}/open", {})
        return campaign

    def answer(self, user, campaign, values):
        app = self.as_user(user)
        target = self.ok("GET", f"/survey_campaigns/{campaign}/context")["targets"][0]["id"]
        started = self.ok("POST", f"/survey_campaigns/{campaign}/responses", {"target_id": target}, app=app)
        return self.ok("POST", f"/survey_responses/{started['response_id']}/answers",
                       {"answers": [{"question_id": k, "value": v} for k, v in values.items()], "submit": True}, app=app)


class KullanimdanKaldirma(KampanyaYardimci):                # PRF-AN-22
    def test_yeni_veri_toplama_durur_acik_kampanya_surer(self):
        template, _ = self.template()
        running = self.open_campaign(template, closes_on=day(20))
        draft = self.ok("POST", "/survey_campaigns", {"name": "Taslak", "template_id": template,
                                                      "subject": "supplier"})["id"]
        self.ok("POST", f"/survey_campaigns/{draft}/targets", {"supplier_ids": [self.supplier]})
        self.ok("POST", f"/survey_campaigns/{draft}/invite", {"respondents": ["ayse"]})
        retired = self.ok("POST", f"/survey_templates/{template}/retire", {})
        self.assertEqual((retired["status"], retired["open_campaigns"], retired["draft_campaigns"]), ("retired", 1, 1))
        self.assertEqual(self.call("POST", f"/survey_templates/{template}/retire", {})[0], 409)
        audit = self.ok("GET", f"/audit_log?object_type=survey_templates&object_id={template}")
        changes = json.loads(next(e for e in audit if e["method"] == "RETIRE")["changes_json"])
        self.assertEqual(changes, {"from": "published", "open_campaigns": 1, "draft_campaigns": 1})
        self.assertEqual(self.call("POST", "/survey_campaigns", {"name": "Yeni", "template_id": template,
                                                                 "subject": "supplier"})[0], 400)
        status, reply = self.call("POST", f"/survey_campaigns/{draft}/open", {})
        self.assertEqual(status, 409)
        self.assertIn("kullanımdan kaldırılmış", reply["error"])
        self.ok("PATCH", f"/survey_campaigns/{running}", {"closes_on": day(40)})        # açık kampanya düzenlenir
        self.ok("PATCH", f"/survey_campaigns/{draft}", {"name": "Taslak (yeniden adlandırıldı)"})
        warnings = self.ok("GET", f"/survey_campaigns/{running}/context")["warnings"]
        self.assertTrue(any("yeni kampanya açılamaz" in w for w in warnings), warnings)
        warnings = self.ok("GET", f"/survey_campaigns/{draft}/context")["warnings"]
        self.assertTrue(any("başlatılamaz" in w for w in warnings), warnings)
        newer, _ = self.template()
        self.ok("PATCH", f"/survey_campaigns/{draft}", {"template_id": newer})
        self.ok("POST", f"/survey_campaigns/{draft}/open", {})


class KendiligindenKapanis(KampanyaYardimci):              # PRF-AN-25
    def test_kapanis_tarihi_gecen_kampanya_sabah_kapanir(self):
        from tedarik.modules.surveys import close_expired_campaigns
        template, _ = self.template()
        late = self.open_campaign(template, closes_on=day(10))
        fresh = self.open_campaign(template, respondents=("ayse",), closes_on=day(10))
        ayse = self.as_user("ayse")
        self.assertEqual({s["id"] for s in self.ok("GET", "/my-work", app=ayse)["surveys"]}, {late, fresh})
        self.ok("PATCH", f"/survey_campaigns/{late}", {"closes_on": day(-1)})
        warnings = self.ok("GET", f"/survey_campaigns/{late}/context")["warnings"]
        self.assertTrue(any("Kapanış tarihi geçti" in w for w in warnings), warnings)
        self.assertEqual([s["id"] for s in self.ok("GET", "/my-work", app=ayse)["surveys"]], [fresh])
        with self.db() as db:
            close_expired_campaigns(db, self.app)
            close_expired_campaigns(db, self.app)                     # ikinci çalıştırma bir şey yapmaz
        self.assertEqual(self.ok("GET", f"/survey_campaigns/{late}")["status"], "closed")
        self.assertEqual(self.ok("GET", f"/survey_campaigns/{fresh}")["status"], "open")
        closes = [e for e in self.ok("GET", f"/audit_log?object_type=survey_campaigns&object_id={late}")
                  if e["method"] == "CLOSE"]
        self.assertEqual(len(closes), 1)
        self.assertIn("kendiliğinden kapandı", closes[0]["description"])
        self.assertEqual(json.loads(closes[0]["changes_json"]), {"automatic": True, "closes_on": day(-1),
                                                                 "submitted": 0, "invited": 3, "pending": 3})
        self.assertEqual(closes[0]["actor"], "system")
        with self.db() as db:
            sent = db.execute("SELECT username, link, status FROM tdr_notifications WHERE event='survey.closed'").fetchall()
        self.assertEqual([(r[0], r[1]) for r in sent], [("dev", f"#/surveys/{late}")])
        from tedarik import notify
        self.assertIn("survey.closed", notify.EVENTS)


class SinyalVeIstah(KampanyaYardimci):                       # PRF-AN-31 + 37
    def low(self, q):
        return {q["kalite"]: 1, q["olay"]: "yes", q["ayrinti"]: "Kesinti yaşandı", q["tavsiye"]: 2}

    def test_en_az_yanit_ara_sonuc_ve_istah(self):
        with self.db() as db:
            db.execute("UPDATE tdr_policies SET value_json='3' WHERE code='survey.signal_min_responses'")
        template, q = self.template()
        campaign = self.open_campaign(template)
        self.answer("ayse", campaign, self.low(q))
        self.answer("can", campaign, self.low(q))
        result = self.ok("GET", f"/survey_campaigns/{campaign}/results")
        self.assertEqual((result["risk_signals"], result["signal_min_responses"], result["signal_short_targets"],
                          result["interim"]), ([], 3, 1, True))
        self.answer("mert", campaign, self.low(q))
        signals = {s["category"]: s for s in self.ok("GET", f"/survey_campaigns/{campaign}/results")["risk_signals"]}
        self.assertEqual(set(signals), {"performance", "security"})
        self.assertEqual(signals["security"]["responses"], 3)
        # kategori iştah beyanı 6: Yönetici olmayan kullanıcı sinyalden risk açabilir, iştah beyandan gelir
        statement = self.ok("POST", "/risk_appetites", {"category": "security", "appetite": 6, "tolerance": 10,
                                                        "statement": "Güvenlik risklerinde düşük iştah"})["id"]
        self.ok("POST", f"/risk_appetites/{statement}/decide", {"decision": "approve"},
                app=self.make(role="ADMIN", user="ikinci.yonetici"))          # K-066: dört göz onayı
        manager = self.make(role="SUPPLIER_MANAGER", user="selin")
        self.assertEqual(self.call("POST", f"/survey_campaigns/{campaign}/risk-signals",
                                   {"origin_refs": [signals["security"]["origin_ref"]], "appetite": 9},
                                   app=manager)[0], 403)
        created = self.ok("POST", f"/survey_campaigns/{campaign}/risk-signals",
                          {"origin_refs": [signals["security"]["origin_ref"]]}, app=manager)["created"]
        risk = self.ok("GET", f"/supplier_risks/{created[0]}")
        self.assertEqual((risk["appetite"], risk["owner"]), (6, "selin"))
        self.assertIn("Ara sonuç: kampanya açıkken 3 yanıtla açıldı.", risk["description"])
        self.ok("POST", f"/survey_campaigns/{campaign}/close", {})
        final = self.ok("GET", f"/survey_campaigns/{campaign}/results")
        self.assertFalse(final["interim"])
        created = self.ok("POST", f"/survey_campaigns/{campaign}/risk-signals",
                          {"origin_refs": [signals["performance"]["origin_ref"]]}, app=manager)["created"]
        risk = self.ok("GET", f"/supplier_risks/{created[0]}")
        self.assertIn(" 3 yanıt.", risk["description"])
        self.assertNotIn("Ara sonuç", risk["description"])
        self.assertEqual(risk["appetite"], 9)                         # performans için beyan yok: varsayılan


if __name__ == "__main__":
    unittest.main()
