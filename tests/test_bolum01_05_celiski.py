"""Bölüm 01–05 [Çelişki] maddeleri (K-060): kod, kılavuz ve karar metinlerinin eşitlenmesi.

Giriş sınırı (PLT-AN-02), bildirim yeniden deneme (PLT-AN-25), dış denetçinin kılavuzu (PLT-AN-46), MCP'nin kayıp
olayı (PLT-AN-32), tedarikçi ilişkisi sahibi (FRM-AN-22), sözleşme sorumlusu (FRM-AN-33), benzer ad uyarısı
(FRM-AN-36), vade hesabının tek kaynağı (PRF-AN-16), şablon kopyası (PRF-AN-19), anket sonucu ve MCP (PRF-AN-33),
anket sıklığı açıklaması (PRF-AN-27), veri varlığı riski kaynağı (RSK-AN-10), kırmızı KRİ (RSK-AN-28), şirket
kapsamlı öz değerlendirme (RSK-AN-38), Risk Panosu süzgeci (RSK-AN-52), iştah üstü tanımı (RSK-AN-53), resmî ilişki
(KNT-AN-02), istisna düzenleme (KNT-AN-27), test tamamlanma (KNT-AN-41) ve görev ayrılığı listesi (KNT-AN-22/33/34).
Veriler sentetiktir.
"""
import json
import unittest
from datetime import date, datetime, timedelta, timezone

from test_anket import AnketTabani
from test_bolum04_riskler import RiskTabani
from test_grc import GrcBase
from test_istisna_erisim import IstisnaBase
from test_kimlik import LOCAL_HOST, LOCAL_ORIGIN
from test_kvkk import KvkkBase
from test_tedarik import KEY, Base

from tedarik import bootstrap
from tedarik.db import one, rows

MCP = {"X-API-Key": KEY}


def day(offset):
    return (date.today() + timedelta(days=offset)).isoformat()


class GirisSiniri(Base):
    def test_tablo_dolunca_en_eski_anahtar_duser(self):             # PLT-AN-02
        from tedarik.session import LoginLimiter
        limiter = LoginLimiter(attempts=2, window=300, keys=3)
        for key in ("a", "b", "c"):
            self.assertTrue(limiter.hit(key))
        self.assertTrue(limiter.hit("d"))                           # tablo dolu: yeni anahtar reddedilmez
        self.assertEqual(set(limiter.failures), {"b", "c", "d"})    # en eski deneme düşer
        self.assertTrue(limiter.hit("b"))
        self.assertFalse(limiter.hit("b"))                          # anahtar başına sınır sürer

    def test_kullanici_basina_dagitik_deneme_siniri(self):          # PLT-AN-02
        app = self.make(TEDARIK_AUTH_MODE="local")
        password = bootstrap.run(app, "create", "tdradmin")

        def login(secret, client):
            headers = {"Host": LOCAL_HOST, "Content-Type": "application/json", "Origin": LOCAL_ORIGIN}
            body = json.dumps({"username": "tdradmin", "password": secret}).encode()
            return app.dispatch("POST", "/api/login", headers, body, client)[0]

        self.assertEqual(app.user_login_limiter.attempts, 30)
        for _ in range(29):
            self.assertTrue(app.user_login_limiter.hit("tdradmin"))
        self.assertEqual(login(password, "10.0.0.7"), 200)          # başarılı giriş sayacı sıfırlar
        self.assertNotIn("tdradmin", app.user_login_limiter.failures)
        for _ in range(30):
            app.user_login_limiter.hit("tdradmin")
        self.assertEqual(login(password, "10.0.0.8"), 429)          # yeni adresten de olsa kullanıcı sınırı


class BildirimYenidenDeneme(Base):
    def setUp(self):
        super().setUp()
        with self.db() as db:
            for status in ("failed", "failed", "sent", "skipped"):
                db.execute("INSERT INTO tdr_notifications (channel, recipient, username, event, subject, status, "
                           "attempts, last_error, created_at) VALUES ('email', 'ayse@ornek.test', 'ayse', 'job.failed', "
                           "'Sentetik konu', ?, 5, 'SMTP bağlantı hatası', '2026-12-01T08:00:00+00:00')", (status,))
            self.ids = {r["status"] + str(i): r["id"] for i, r in enumerate(
                rows(db, "SELECT id, status FROM tdr_notifications ORDER BY id"))}

    def state(self):
        with self.db() as db:
            return {r["id"]: (r["status"], r["attempts"]) for r in rows(db, "SELECT id, status, attempts FROM "
                                                                              "tdr_notifications ORDER BY id")}

    def test_yalnizca_gonderilemeyenler_yeniden_kuyruga(self):     # PLT-AN-25
        first, second, sent = self.ids["failed0"], self.ids["failed1"], self.ids["sent2"]
        viewer = self.make(role="VIEWER", user="izleyici")
        self.assertEqual(self.call("POST", "/notifications/retry", {}, app=viewer)[0], 403)
        self.assertEqual(self.call("POST", "/notifications/retry", {}, headers=MCP)[0], 403)
        for bad in ("x", [], [True], ["1"], list(range(501))):
            self.assertEqual(self.call("POST", "/notifications/retry", {"ids": bad})[0], 400, bad)
        self.assertEqual(self.ok("POST", "/notifications/retry", {"ids": [first, sent]})["requeued"], 1)
        state = self.state()
        self.assertEqual((state[first], state[second], state[sent]), (("queued", 0), ("failed", 5), ("sent", 5)))
        self.assertEqual(self.ok("POST", "/notifications/retry", {})["requeued"], 1)
        self.assertEqual(self.state()[second], ("queued", 0))
        self.assertEqual(self.ok("POST", "/notifications/retry", {})["requeued"], 0)
        trail = [e for e in self.ok("GET", "/audit_log?object_type=notifications") if e["method"] == "RETRY"]
        self.assertEqual(len(trail), 3)


class DisDenetciKilavuz(unittest.TestCase):
    def test_kilavuz_yollari_acik(self):                             # PLT-AN-46
        from tedarik.http import external_allowed
        for path in ("/api/tdr/help", "/api/tdr/help/search", "/api/tdr/help/guide"):
            self.assertTrue(external_allowed("GET", path), path)
        for path in ("/api/tdr/help/x", "/api/tdr/suppliers", "/api/tdr/helpers"):
            self.assertFalse(external_allowed("GET", path), path)
        self.assertFalse(external_allowed("POST", "/api/tdr/help"))


class MakineKayipOlayi(RiskTabani):
    def test_mcp_yalnizca_kendi_olayini_gunceller(self):            # PLT-AN-32
        body = {"title": "Ödeme ağ geçidi kesintisi", "occurred_on": day(-3), "gross_loss": 5000}
        manual = self.ok("POST", "/loss_events", body)["id"]
        status, reply = self.call("PATCH", f"/loss_events/{manual}", {"gross_loss": 1}, headers=MCP)
        self.assertEqual(status, 403)
        self.assertIn("MCP ile açılan", reply["error"])
        machine = self.call("POST", "/loss_events", {**body, "title": "İzleme alarmı: kesinti"}, headers=MCP)
        self.assertEqual(machine[0], 201, machine[1])
        self.assertEqual(self.ok("GET", f"/loss_events/{machine[1]['id']}")["source"], "mcp")
        self.assertEqual(self.call("PATCH", f"/loss_events/{machine[1]['id']}", {"gross_loss": 4000},
                                   headers=MCP)[0], 200)
        self.ok("PATCH", f"/loss_events/{machine[1]['id']}", {"gross_loss": 4500})      # kullanıcı her kaydı düzenler


class IliskiSahibi(Base):
    def relation(self, firm):
        return next(r for r in self.ok("GET", f"/firm_relations?supplier_id={firm}") if r["relation"] == "supplier")

    def test_firma_ve_tedarikci_iliskisi_tek_sahip(self):           # FRM-AN-22
        firm = self.ok("POST", "/suppliers", {"name": "Sentetik Lojistik A.Ş.", "owner": "ayse"})["id"]
        rel = self.relation(firm)
        self.assertEqual(rel["owner"], "ayse")
        self.ok("PATCH", f"/suppliers/{firm}", {"owner": "mehmet"})
        self.assertEqual(self.relation(firm)["owner"], "mehmet")
        trail = self.ok("GET", f"/audit_log?object_type=firm_relations&object_id={rel['id']}")
        self.assertTrue(any("firmanın ilişki sahibi" in (e.get("changes_json") or "") for e in trail))
        self.ok("PATCH", f"/firm_relations/{rel['id']}", {"owner": "zeynep"})
        self.assertEqual(self.ok("GET", f"/suppliers/{firm}")["owner"], "zeynep")
        partner = self.ok("POST", "/firm_relations", {"supplier_id": firm, "relation": "partner", "owner": "deniz",
                                                      "start_date": day(0)})["id"]
        self.assertEqual(self.ok("GET", f"/suppliers/{firm}")["owner"], "zeynep")   # diğer ilişki türü etkilemez
        self.assertEqual(self.ok("GET", f"/firm_relations/{partner}")["owner"], "deniz")

    def test_goc_eski_ayrismayi_esitler(self):                       # FRM-AN-22
        from tedarik.migrate import _k060_alignment
        firm = self.ok("POST", "/suppliers", {"name": "Sentetik Enerji A.Ş.", "owner": "ayse"})["id"]
        with self.db() as db:
            db.execute("UPDATE tdr_firm_relations SET owner='eski.sahip' WHERE supplier_id=?", (firm,))
            _k060_alignment(db)
        self.assertEqual(self.relation(firm)["owner"], "ayse")


class SozlesmeSorumlusu(Base):
    def test_sozlesme_sorumlusu_otomatik_kontrolu_gecirir(self):     # FRM-AN-33
        from tedarik.modules import grc as G
        firm = self.ok("POST", "/suppliers", {"name": "Sentetik Danışmanlık A.Ş."})["id"]
        with self.db() as db:
            db.execute("UPDATE tdr_suppliers SET owner=NULL WHERE id=?", (firm,))
        self.ok("POST", "/contracts", {"supplier_id": firm, "title": "Danışmanlık çerçeve sözleşmesi",
                                       "end_date": day(30), "status": "active"})

        def failing():
            with self.db() as db:
                return [i["title"] for i in G._rule_contracts(db, self.app)[1]]
        self.assertEqual(failing(), ["Danışmanlık çerçeve sözleşmesi"])
        self.ok("POST", "/responsibilities", {"supplier_id": firm, "role": "contract_owner", "raci": "A",
                                              "person": "Ayşe Kaya"})
        self.assertEqual(failing(), [])


class BenzerAd(Base):
    def test_engellemeyen_benzer_ad_uyarisi(self):                   # FRM-AN-36
        firm = self.ok("POST", "/suppliers", {"name": "Örnek Bilişim A.Ş.", "tax_id": "1234567890"})["id"]
        code = self.ok("GET", f"/suppliers/{firm}")["code"]
        found = self.ok("GET", "/suppliers/similar?name=ornek%20bilisim%20ltd")["items"]
        self.assertEqual(found, [{"id": firm, "code": code, "name": "Örnek Bilişim A.Ş."}])
        self.assertEqual(self.ok("GET", f"/suppliers/similar?name=Örnek%20Bilişim&exclude={firm}")["items"], [])
        self.assertEqual(self.ok("GET", "/suppliers/similar?name=")["items"], [])
        self.assertEqual(self.ok("GET", "/suppliers/similar?name=Başka%20Firma")["items"], [])
        viewer = self.make(role="VIEWER", user="izleyici")
        self.assertEqual(self.call("GET", "/suppliers/similar?name=ornek", app=viewer)[0], 403)
        self.assertEqual(self.call("GET", "/suppliers/similar?name=ornek", headers=MCP)[0], 403)
        self.ok("POST", "/suppliers", {"name": "Ornek Bilisim Ltd. Şti.", "tax_id": "9876543210"})   # uyarı engellemez

    def test_ice_aktarim_ayni_islevi_kullanir(self):
        from tedarik.modules import firms, transfer
        self.assertIs(transfer.norm_name, firms.norm_name)
        self.assertEqual(firms.norm_name("ABC Bilişim San. ve Tic. A.Ş."), firms.norm_name("abc bilisim"))


class VadeTekKaynak(Base):
    def test_takvim_ve_otomatik_kontrol_ayni_vade(self):             # PRF-AN-16
        from tedarik.modules import grc as G
        late = self.ok("POST", "/suppliers", {"name": "Gecikmiş Kritik A.Ş.", "tier": "critical", "owner": "ayse"})["id"]
        fresh = self.ok("POST", "/suppliers", {"name": "Yeni Kritik A.Ş.", "tier": "critical", "owner": "ayse"})["id"]
        with self.db() as db:
            db.execute("UPDATE tdr_firm_relations SET start_date=? WHERE supplier_id=?", (day(-800), late))
            db.execute("UPDATE tdr_suppliers SET status='active' WHERE id IN (?,?)", (late, fresh))
        items = self.ok("GET", "/schedule?all=1")["items"]
        for kind, rule in (("review", G._rule_reviews), ("survey", G._rule_surveys)):
            overdue = {i["code"] for i in items if i["kind"] == kind and i["tier"] == "critical" and i["state"] == "overdue"}
            with self.db() as db:
                checked, failing, label = rule(db, self.app)
            self.assertEqual({i["code"] for i in failing}, overdue, kind)
            self.assertTrue(overdue, kind)
            self.assertIn("vadesini geçirmemiş", label)
            due = {i["code"]: i["due"] for i in items if i["kind"] == kind}
            self.assertTrue(all(i["due"] == due[i["code"]] for i in failing), kind)
        self.assertNotIn(self.ok("GET", f"/suppliers/{fresh}")["code"], {i["code"] for i in failing})


class SablonKopyasi(AnketTabani):
    def test_kod_istekten_alinmaz(self):                              # PRF-AN-19
        template, _ = self.template()
        self.ok("POST", f"/survey_templates/{template}/publish", {})
        original = self.ok("GET", f"/survey_templates/{template}")["code"]
        status, reply = self.call("POST", f"/survey_templates/{template}/copy", {"code": "SAB-ELLE"})
        self.assertEqual(status, 400)
        self.assertIn("sunucuda üretilir", reply["error"])
        other = self.ok("POST", f"/survey_templates/{template}/copy", {"as_new": True})
        self.assertNotEqual(other["code"], original)
        self.assertEqual(other["code"].split("-")[0], original.split("-")[0])
        self.assertEqual((other["version"], other["status"]), (1, "draft"))
        self.assertEqual(len(other["questions"]), 5)
        version = self.ok("POST", f"/survey_templates/{template}/copy", {})
        self.assertEqual((version["code"], version["version"]), (original, 2))
        copy_log = [e for e in self.ok("GET", f"/audit_log?object_type=survey_templates&object_id={other['id']}")
                    if e["method"] == "COPY"]
        self.assertIn(other["code"], copy_log[0]["changes_json"])

    def test_anket_sonucu_mcp_ile_okunmaz(self):                     # PRF-AN-33
        self.assertEqual(self.call("GET", f"/suppliers/{self.supplier}/surveys", headers=MCP)[0], 403)
        self.assertEqual(self.call("GET", f"/suppliers/{self.supplier}", headers=MCP)[0], 200)   # tedarikçi okunur
        self.assertEqual(self.call("GET", f"/suppliers/{self.supplier}/surveys")[0], 200)

    def test_anket_sikligi_aciklamasi(self):                          # PRF-AN-27
        from tedarik.migrate import SURVEY_CADENCE_TEXT, _k060_alignment
        with self.db() as db:
            self.assertEqual(one(db, "SELECT description FROM tdr_policies WHERE code='survey.cadence_months'")
                             ["description"], SURVEY_CADENCE_TEXT)
            db.execute("UPDATE tdr_policies SET description=? WHERE code='survey.cadence_months'",
                       ("Kritiklik seviyesine göre memnuniyet anketi sıklığı (ay)",))
            _k060_alignment(db)
            self.assertEqual(one(db, "SELECT description FROM tdr_policies WHERE code='survey.cadence_months'")
                             ["description"], SURVEY_CADENCE_TEXT)
            db.execute("UPDATE tdr_policies SET description='Kurumun kendi açıklaması' "
                       "WHERE code='survey.cadence_months'")
            _k060_alignment(db)
            self.assertEqual(one(db, "SELECT description FROM tdr_policies WHERE code='survey.cadence_months'")
                             ["description"], "Kurumun kendi açıklaması")


class VeriVarligiKaynagi(KvkkBase):
    def test_kaynak_veri_varligi(self):                                # RSK-AN-10
        from tedarik.labels import CHOICES
        from tedarik.migrate import _k060_alignment
        raised = self.ok("POST", f"/data_tables/{self.musteri}/raise-risk", {})
        risk = self.ok("GET", f"/supplier_risks/{raised['risk_id']}")
        self.assertEqual((risk["source"], risk["origin_ref"]), ("data_asset", f"data_table:{self.musteri}"))
        legacy = self.ok("POST", "/supplier_risks", {"title": "Eski aktarım", "category": "privacy", "owner": "okan",
                                                     "likelihood": 2, "impact": 3, "entity_name": "URUN tablosu"})["id"]
        with self.db() as db:
            db.execute("INSERT INTO tdr_risk_data_tables (risk_id, table_id, created_at) VALUES (?,?,?)",
                       (legacy, self.urun, "2026-01-01T00:00:00+00:00"))
            _k060_alignment(db)
        moved = self.ok("GET", f"/supplier_risks/{legacy}")
        self.assertEqual((moved["source"], moved["origin_ref"]), ("data_asset", f"data_table:{self.urun}"))
        sources = CHOICES["supplier_risks.source"]
        self.assertEqual(sources.get("data_asset"), "Veri varlığı")
        self.assertNotIn("audit", sources)


class KirmiziKri(RiskTabani):
    def notifications(self):
        with self.db() as db:
            return sorted(r["username"] for r in rows(db, "SELECT username FROM tdr_notifications WHERE event='kri.red'"))

    def test_kirmizi_olcum_yeniden_degerlendirme_ister(self):        # RSK-AN-28
        rid = self.risk()
        self.assess(rid)
        kri = self.ok("POST", "/kris", {"risk_id": rid, "name": "Başarısız geri yükleme testi", "owner": "deniz",
                                        "threshold_amber": 1, "threshold_red": 3})["id"]
        self.ok("POST", "/kri_values", {"kri_id": kri, "period": "2026-09-01", "value": 0})
        self.assertEqual(self.ok("GET", f"/supplier_risks/{rid}")["needs_reassessment"], 0)
        self.assertEqual(self.notifications(), [])
        self.ok("POST", "/kri_values", {"kri_id": kri, "period": "2026-10-01", "value": 4})
        self.assertEqual(self.ok("GET", f"/supplier_risks/{rid}")["needs_reassessment"], 1)
        self.assertEqual(self.notifications(), ["deniz", "okan"])
        trail = [e for e in self.ok("GET", f"/audit_log?object_type=supplier_risks&object_id={rid}")
                 if e["method"] == "KRI_RED"]
        self.assertEqual(len(trail), 1)
        self.ok("POST", "/kri_values", {"kri_id": kri, "period": "2026-11-01", "value": 5})   # kırmızı sürüyor
        self.assertEqual(self.notifications(), ["deniz", "okan"])
        self.assess(rid)
        self.assertEqual(self.ok("GET", f"/supplier_risks/{rid}")["needs_reassessment"], 0)

    def test_degerlendirilmemis_riskte_yalnizca_bildirim(self):
        rid = self.risk(owner="okan")
        kri = self.ok("POST", "/kris", {"risk_id": rid, "name": "Açık yedekleme hatası", "owner": "okan",
                                        "threshold_amber": 1, "threshold_red": 3})["id"]
        self.ok("POST", "/kri_values", {"kri_id": kri, "period": "2026-10-01", "value": 9})
        self.assertEqual(self.ok("GET", f"/supplier_risks/{rid}")["needs_reassessment"], 0)
        self.assertEqual(self.notifications(), ["okan"])


class PanoSuzgeci(RiskTabani):
    def setUp(self):
        super().setUp()
        self.a = self.ok("POST", "/companies", {"name": "Sentetik Grup A", "kind": "customer"})["id"]
        self.b = self.ok("POST", "/companies", {"name": "Sentetik Grup B", "kind": "customer"})["id"]
        self.ra = self.risk(company_id=self.a)
        self.rb = self.risk(company_id=self.b, title="Erişim kayıtları tutulmuyor")

    def test_her_gosterge_suzulur(self):                              # RSK-AN-52
        for rid, value in ((self.ra, 9), (self.rb, 0)):
            kri = self.ok("POST", "/kris", {"risk_id": rid, "name": f"Gösterge {rid}", "threshold_amber": 1,
                                            "threshold_red": 3})["id"]
            self.ok("POST", "/kri_values", {"kri_id": kri, "period": "2026-10-01", "value": value})
        for rid in (self.rb, self.rb):
            action = self.ok("POST", "/risk_actions", {"risk_id": rid, "title": "Kayıt toplama", "owner": "okan",
                                                       "due_date": day(10)})["id"]
            with self.db() as db:
                db.execute("UPDATE tdr_risk_actions SET due_date=? WHERE id=?", (day(-5), action))
        self.ok("POST", "/risk_cycles", {"name": "B dönemi", "company_id": self.b, "period_start": day(-5),
                                         "period_end": day(20)})
        self.ok("POST", "/risk_cycles", {"name": "Genel dönem", "period_start": day(-5), "period_end": day(20)})
        whole = self.ok("GET", "/risks/overview")
        self.assertEqual((whole["total"], whole["actions_overdue"], len(whole["cycles"]), whole["filtered"]),
                         (2, 2, 2, False))
        self.assertEqual({k["key"]: k["count"] for k in whole["kri"]}, {"red": 1, "green": 1})
        only_a = self.ok("GET", f"/risks/overview?company_id={self.a}")
        self.assertEqual((only_a["total"], only_a["actions_overdue"], only_a["filtered"]), (1, 0, True))
        self.assertEqual({k["key"]: k["count"] for k in only_a["kri"]}, {"red": 1})
        self.assertEqual([c["name"] for c in only_a["cycles"]], ["Genel dönem"])
        self.assertEqual(only_a["cycles"][0]["in_scope"], 1)
        self.assertEqual(self.call("GET", "/risks/overview?company_id=abc")[0], 400)

    def test_nicel_ozet_suzulur(self):                                 # RSK-AN-52
        body = {"freq_min": 0.1, "freq_likely": 0.2, "freq_max": 0.5, "loss_min": 1000, "loss_likely": 5000,
                "loss_max": 20000, "basis": "expert", "rationale": "Uzman çalıştayı tahmini"}
        for rid in (self.ra, self.rb):
            self.ok("POST", f"/supplier_risks/{rid}/quantify", body)
        for company, amount in ((self.a, 1000), (self.b, 7000)):
            self.ok("POST", "/loss_events", {"title": f"Kesinti {company}", "occurred_on": day(-10),
                                             "gross_loss": amount, "company_id": company})
        whole = self.ok("GET", "/risks/quant-summary")
        self.assertEqual((whole["actual_losses_12m"], whole["coverage"]["open_risks"], len(whole["risks"])),
                         (8000.0, 2, 2))
        only_a = self.ok("GET", f"/risks/quant-summary?company_id={self.a}")
        self.assertEqual((only_a["actual_losses_12m"], only_a["coverage"]["open_risks"]), (1000.0, 1))
        self.assertEqual([r["risk_id"] for r in only_a["risks"]], [self.ra])
        self.assertEqual(self.call("GET", "/risks/quant-summary?org_unit_id=x")[0], 400)


class IstahUstuTekTanim(RiskTabani):
    def test_pano_risk_panosu_saglik_ve_risk_ekrani_ayni(self):       # RSK-AN-53
        above, accepted, within = self.risk(), self.risk(title="Kabul edilen risk"), self.risk(
            title="İştah içinde", likelihood=1, impact=2)
        for rid in (above, accepted, within):
            self.assess(rid)
        with self.db() as db:                                   # kabul kararı verilmiş risk iştah üstü sayılmaz
            db.execute("UPDATE tdr_supplier_risks SET status='accepted' WHERE id=?", (accepted,))
            scores = {r["id"]: (r["residual_score"], r["appetite"]) for r in rows(
                db, "SELECT id, residual_score, appetite FROM tdr_supplier_risks")}
        self.assertGreater(float(scores[above][0]), scores[above][1])
        self.assertGreater(float(scores[accepted][0]), scores[accepted][1])
        self.assertEqual(self.ok("GET", "/dashboard/summary")["risks"]["above_appetite"], 1)
        self.assertEqual(self.ok("GET", "/risks/overview")["above_appetite"], 1)
        health = next(c for c in self.ok("GET", "/health-check")["checks"] if c["key"] == "appetite_breach")
        self.assertEqual([i["id"] for i in health["items"]], [above])
        self.assertTrue(self.ok("GET", f"/supplier_risks/{above}/context")["above_appetite"])
        self.assertFalse(self.ok("GET", f"/supplier_risks/{accepted}/context")["above_appetite"])
        self.assertFalse(self.ok("GET", f"/supplier_risks/{within}/context")["above_appetite"])


class SirketKapsamliRcsa(RiskTabani):
    def test_kontroller_sirketin_risklerinden(self):                 # RSK-AN-38
        a = self.ok("POST", "/companies", {"name": "Sentetik Grup A", "kind": "customer"})["id"]
        b = self.ok("POST", "/companies", {"name": "Sentetik Grup B", "kind": "customer"})["id"]
        ra, rb = self.risk(company_id=a), self.risk(company_id=b, title="Erişim kayıtları tutulmuyor")
        ca = self.ok("POST", "/controls", {"name": "A yedek testi", "owner": "ayse"})["id"]
        cb = self.ok("POST", "/controls", {"name": "B kayıt incelemesi", "owner": "ayse"})["id"]
        free = self.ok("POST", "/controls", {"name": "Bağsız kontrol", "owner": "ayse"})["id"]
        self.ok("POST", f"/controls/{ca}/links", {"risks": [ra]})
        self.ok("POST", f"/controls/{cb}/links", {"risks": [rb]})
        camp = self.ok("POST", "/rcsa_campaigns", {"title": "A şirketi öz değerlendirmesi", "company_id": a,
                                                   "due_date": day(14)})["id"]
        items = self.ok("POST", f"/rcsa_campaigns/{camp}/launch", {})["items"]
        self.assertEqual({(i["item_type"], i["risk_id"] or i["control_id"]) for i in items},
                         {("risk", ra), ("control", ca)})
        self.assertNotIn(free, {i["control_id"] for i in items})


class ResmiIliski(Base):
    def test_resmi_iliski_gerekceyle_pasiflesir(self):              # KNT-AN-02
        a = self.ok("POST", "/standards", {"code": "STD-A", "name": "Sentetik A", "version": "1"})["id"]
        b = self.ok("POST", "/standards", {"code": "STD-B", "name": "Sentetik B", "version": "1"})["id"]
        a1 = self.ok("POST", "/clauses", {"standard_id": a, "code": "1.1", "title": "Madde 1.1"})["id"]
        b1 = self.ok("POST", "/clauses", {"standard_id": b, "code": "2.1", "title": "Madde 2.1"})["id"]
        link = self.ok("POST", "/clause_links", {"from_clause_id": a1, "to_clause_id": b1, "relation": "equivalent"})["id"]
        with self.db() as db:                                     # kütüphane kurulumu resmî ilişkiyi doğrudan yazar
            db.execute("UPDATE tdr_clause_links SET source='official', rationale='Resmî eşleme tablosu' WHERE id=?",
                       (link,))
        path = f"/clause_links/{link}"
        for body in ({"active": 0}, {"active": 0, "rationale": "kısa"},
                     {"active": 0, "rationale": "Resmî eşleme tablosu"}):
            status, reply = self.call("PATCH", path, body)
            self.assertEqual(status, 400, body)
            self.assertIn("gerekçe", reply["error"])
        reason = "Kurum bu eşlemeyi kapsam dışı saydı (sentetik)"
        self.ok("PATCH", path, {"active": 0, "rationale": reason})
        row = self.ok("GET", path)
        self.assertEqual(row["active"], 0)
        self.assertTrue(row["rationale"].startswith("Resmî eşleme tablosu\nPasifleştirildi ("))
        self.assertIn(reason, row["rationale"])
        self.assertEqual(self.call("PATCH", path, {"active": 1, "rationale": row["rationale"]})[0], 400)
        self.ok("PATCH", path, {"active": 1, "rationale": "Kapsam yeniden genişletildi (sentetik)"})
        again = self.ok("GET", path)
        self.assertEqual(again["active"], 1)
        self.assertIn("Yeniden etkinleştirildi (", again["rationale"])
        self.assertEqual(self.call("PATCH", path, {"relation": "subset"})[0], 400)      # tür yine değişmez


class IstisnaDuzenleme(IstisnaBase):
    def test_ucuncu_kisi_duzenleyemez(self):                         # KNT-AN-27
        ex = self.create()
        stranger = self.make(role="SUPPLIER_MANAGER", user="ucuncu.kisi")
        status, reply = self.call("PATCH", f"/policy_exceptions/{ex}", {"scope": "Değişti"}, app=stranger)
        self.assertEqual(status, 403)
        self.assertIn("yalnızca talep eden", reply["error"])
        owner = self.make(role="SUPPLIER_MANAGER", user="ayse")
        self.assertEqual(self.call("PATCH", f"/policy_exceptions/{ex}", {"scope": "Muhasebe eski sunucusu ve yedeği"},
                                   app=owner)[0], 200)
        self.ok("PATCH", f"/policy_exceptions/{ex}", {"scope": "Muhasebe eski sunucusu"})      # talep eden (dev)
        self.assertEqual(self.ok("GET", f"/policy_exceptions/{ex}")["scope"], "Muhasebe eski sunucusu")


class TestTamamlanma(GrcBase):
    def test_vadesi_gecmis_test_tamamlanmis_sayilmaz(self):         # KNT-AN-41
        old = (datetime.now(timezone.utc) - timedelta(days=200)).isoformat(timespec="seconds")
        self.assertEqual(self.execute({"control_id": self.ctl, "status": "pass", "executed_at": old})[0], 201)
        data = self.ok("GET", f"/grc/compliance?standard_id={self.std}")
        self.assertEqual((data["tested"], data["completed"], data["pass_pct"], data["completion_pct"]),
                         (1, 0, 100.0, 0.0))
        self.execute({"control_id": self.ctl, "status": "fail", "details": "Örneklemde iki sapma"})
        data = self.ok("GET", f"/grc/compliance?standard_id={self.std}")
        self.assertEqual((data["tested"], data["completed"], data["pass_pct"], data["completion_pct"]),
                         (1, 1, 0.0, 50.0))


class GorevAyriligiListesi(unittest.TestCase):
    def test_yeni_kurallar_listede(self):                            # KNT-AN-22, 33, 34
        from tedarik.roles import SEGREGATION
        text = {(module, rule) for module, rule, _ in SEGREGATION}
        self.assertTrue(any(m == "grc" and "kendi icra kaydını onaylayamaz" in r for m, r in text))
        self.assertTrue(any(m == "grc" and "okundu beyanını yalnızca kişinin kendisi" in r for m, r in text))
        self.assertTrue(any(m == "grc" and "Uygulama erişim gözden geçirmesinde" in r for m, r in text))
        self.assertFalse(any(m == "risks" and "Erişim gözden geçirmede" in r for m, r in text))
        self.assertTrue(any(m == "core" and "Kimse kendi hesabı hakkında" in r for m, r in text))


if __name__ == "__main__":
    unittest.main()
