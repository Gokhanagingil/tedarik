"""Analiz Bölüm 10 — kişisel veri ve yapay zekâ [Eksik] maddeleri ve KVY-AN-23 (K-072): içe aktarımda keşif, yeni
örnek biçimleri, sözleşmeye bağlı DPA ve yayımlanmış aydınlatma metni, faaliyet gözden geçirme hatırlatması ve
VERBİS denetim izi, imhada dört göz ve gerekçeli iptal, veri talebinde yöntem ve erişimin geri alınması, başvurudan
tablo görevi, ihlalde ilgili kişi kararı ve kritik sağlık kontrolü, VKED gözden geçirme / yeniden değerlendirme / artık
risk kaydı, KVKK panosunda mevzuat skoru, ithalatçı ve dağıtıcı yükümlülükleri, uygulama takvimi politikası ve platformun
kendi kişisel veri kayıtlarında saklama süresi. İki motorda da çalışır. Test verisi sentetiktir."""
import base64
import json
import unittest
from datetime import date, datetime, timedelta, timezone

from test_bolum10_kvkk_yz import Ortak
from test_kvkk import CSV, day
from tedarik import notify, pii
from tedarik.modules import ai_inventory


def ts(hours):
    return (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat(timespec="seconds")


class Ek(Ortak):
    def audit(self, method, object_type):
        with self.db() as db:
            return [json.loads(r["changes_json"] or "{}") for r in db.execute(
                "SELECT changes_json FROM tdr_audit_log WHERE method=? AND object_type=? ORDER BY id", (method, object_type)).fetchall()]

    def run_reminders(self):
        with self.db() as db:
            notify.reminders(db, self.app)

    def health(self):
        return {x["key"]: x for x in self.ok("GET", "/health-check")["checks"]}


class IceAktarimdaKesif(Ek):
    """KVY-AN-01."""

    def test_ice_aktarim_kesfi_calistirir_politikayla_kapanir(self):
        items = self.ok("GET", f"/datagov/discovery?source_id={self.sid}")["items"]
        self.assertIn(("TCKN", "Kimlik"), {(i["column_name"], i["category_name"]) for i in items})   # elle çalıştırmadan
        auto = [a for a in self.audit("DISCOVER", "data_sources") if a.get("auto") == "import"]
        self.assertTrue(auto)
        self.assertEqual(self.policy("privacy.discovery_on_import", "evet")[0], 400)
        self.assertEqual(self.policy("privacy.discovery_on_import", False)[0], 200)
        other = self.ok("POST", "/data_sources", {"name": "İK", "platform": "sql_server", "domain_id": self.dom})["id"]
        raw = base64.b64encode(CSV.replace("CRM;", "IK;").encode()).decode()
        out = self.ok("POST", f"/data_sources/{other}/import", {"filename": "ik.csv", "content_base64": raw})
        self.assertIsNone(out.get("discovery"))
        self.assertEqual(self.ok("GET", f"/datagov/discovery?source_id={other}")["items"], [])


class YeniBicimler(Ek):
    """KVY-AN-04."""

    def test_ipv6_pasaport_plaka(self):
        for v in ("2001:db8::1", "fe80::1ff:fe23:4567:890a", "::ffff:192.0.2.128", "2001:0db8:85a3:0000:0000:8a2e:0370:7334"):
            self.assertTrue(pii.is_ipv6(v), v)
        for v in ("12:30:45", "2001:db8::1::2", "gggg::1", "1:2:3:4:5:6:7:8:9"):
            self.assertFalse(pii.is_ipv6(v), v)
        self.assertTrue(pii.is_passport("U12345678") and pii.is_passport("u23456789"))
        self.assertFalse(pii.is_passport("U11111111") or pii.is_passport("UU1234567"))
        for v in ("34 ABC 123", "06A1234", "35 AB 1234", "81 ZZ 999"):
            self.assertTrue(pii.is_plate(v), v)
        for v in ("00 A 1234", "82 AB 123", "34 ABC 1234", "34 A 12"):
            self.assertFalse(pii.is_plate(v), v)
        found = pii.find_in_text("Sunucu 2001:db8::1, pasaport U12345678, araç 34 ABC 123")
        self.assertTrue({"ipv6", "passport", "plate"} <= set(found))

    def test_ornek_sayisindan_oneri(self):
        r = self.ok("POST", f"/data_tables/{self.musteri}/sample-stats", {"sample_size": 50, "columns": {
            "NOTLAR": {"non_empty": 40, "matches": {"ipv6": 38}}, "MUSTERI_NO": {"non_empty": 40, "matches": {"passport": 40}}}})
        self.assertEqual({f["detector"] for f in r["findings"]}, {"ipv6", "passport"})
        items = self.ok("GET", f"/datagov/discovery?table_id={self.musteri}")["items"]
        by = {(i["column_name"], i["category_name"]) for i in items}
        self.assertIn(("NOTLAR", "İşlem Güvenliği"), by)
        self.assertIn(("MUSTERI_NO", "Kimlik"), by)


class SozlesmeVeAydinlatma(Ek):
    """KVY-AN-07."""

    def test_dpa_sozlesmeye_baglanir_ve_metin_yayimlanmis_olmali(self):
        aid = self.activity(status="active")
        sup = self.ok("POST", "/suppliers", {"name": "Bulut CRM Hizmetleri A.Ş.", "tier": "critical"})["id"]
        other = self.ok("POST", "/suppliers", {"name": "Başka Tedarikçi A.Ş.", "tier": "standard"})["id"]
        mine = self.ok("POST", "/contracts", {"supplier_id": sup, "title": "Hizmet ve veri işleme sözleşmesi", "end_date": day(200)})["id"]
        theirs = self.ok("POST", "/contracts", {"supplier_id": other, "title": "Bakım sözleşmesi"})["id"]
        link = lambda **p: self.call("POST", f"/processing_activities/{aid}/links",                          # noqa: E731
                                     {"processors": [{"supplier_id": sup, "role": "processor", "dpa_signed": True, **p}]})
        self.assertEqual(link(contract_id=theirs)[0], 400)
        ctx = link()[1]
        self.assertEqual(ctx["processors"][0]["dpa_state"], "unlinked")
        self.assertEqual({g["key"]: g["severity"] for g in ctx["gaps"]}.get("dpa_contract"), "low")
        ctx = link(contract_id=mine)[1]
        self.assertEqual(ctx["processors"][0]["dpa_state"], "ok")
        self.assertFalse({"dpa", "dpa_contract"} & {g["key"] for g in ctx["gaps"]})
        self.ok("PATCH", f"/contracts/{mine}", {"status": "expired"})
        gaps = self.gaps(f"/processing_activities/{aid}/context")
        self.assertIn("geçerli değil", gaps["dpa"]["text"])
        self.assertEqual(self.ok("GET", f"/suppliers/{sup}/privacy")["missing_dpa"], 1)
        # aydınlatma metni: taslak doküman eksik sayılır, yayımlanmış sayılmaz
        doc = self.ok("POST", "/documents", {"title": "Müşteri aydınlatma metni", "owner": "dev"})["id"]
        self.ok("PATCH", f"/processing_activities/{aid}", {"notice_document_id": doc})
        self.assertIn("yayımlanmamış", self.gaps(f"/processing_activities/{aid}/context")["notice"]["text"])
        with self.db() as db:
            db.execute("UPDATE tdr_documents SET status='published' WHERE id=?", (doc,))
        self.assertNotIn("notice", self.gaps(f"/processing_activities/{aid}/context"))


class GozdenGecirmeVeVerbis(Ek):
    """KVY-AN-08."""

    def test_hatirlatma_islerim_ve_disa_aktarim_izi(self):
        aid = self.activity(status="active", review_date=day(5))
        self.run_reminders()
        self.run_reminders()                                                   # aynı aşama için ikinci ileti yok
        self.assertEqual(self.notified("processing_activity.review_due"), ["faaliyet.sahibi"])
        work = self.ok("GET", "/my-work", app=self.make(role="SUPPLIER_MANAGER", user="faaliyet.sahibi"))
        self.assertEqual([r["id"] for r in work["activity_reviews"]], [aid])
        status, _ = self.call("GET", "/datagov/verbis-export?format=csv")
        self.assertEqual(status, 200)
        self.assertEqual(self.audit("EXPORT", "processing_activities")[-1]["format"], "csv")


class ImhaDenetimi(Ek):
    """KVY-AN-10, KVY-AN-11."""

    def plan(self, owner="dev"):
        rule = self.ok("POST", "/retention_rules", {"name": "Müşteri", "period_value": 10, "period_unit": "year",
                                                    "trigger_event": "Sözleşme sonu", "disposal_method": "deletion"})["id"]
        self.ok("PATCH", f"/data_tables/{self.musteri}", {"retention_rule_id": rule})
        run = self.ok("POST", "/disposal_runs", {"title": "2026 2. dönem", "planned_date": day(0), "owner": owner})["id"]
        item = self.ok("POST", f"/disposal_runs/{run}/generate", {})["items"][0]
        self.ok("PATCH", f"/disposal_items/{item['id']}", {"outcome": "done", "record_count": 10})
        return run

    def test_dort_goz_ve_kanit(self):
        run = self.plan(owner="imha.sorumlusu")
        ctx = self.ok("GET", f"/disposal_runs/{run}/context")
        self.assertEqual(ctx["completion_control"], "four_eyes")
        self.assertTrue(ctx["completion_blockers"])                                # dev kalem sonucunu girdi
        self.assertEqual(self.call("POST", f"/disposal_runs/{run}/complete", {"summary": "10 kayıt silindi, tutanak imzalı."})[0], 403)
        owner = self.make(role="ADMIN", user="imha.sorumlusu")
        self.assertEqual(self.call("POST", f"/disposal_runs/{run}/complete", {"summary": "10 kayıt silindi, tutanak imzalı."},
                                   app=owner)[0], 403)
        self.assertEqual(self.policy("privacy.disposal_completion_control", "bogus")[0], 400)
        self.assertEqual(self.policy("privacy.disposal_completion_control", "evidence")[0], 200)
        err = self.call("POST", f"/disposal_runs/{run}/complete", {"summary": "10 kayıt silindi, tutanak imzalı."})
        self.assertEqual(err[0], 403)
        self.assertIn("tutanağı", err[1]["error"])
        self.policy("privacy.disposal_completion_control", "none")
        done = self.ok("POST", f"/disposal_runs/{run}/complete", {"summary": "10 kayıt silindi, tutanak imzalı."})
        self.assertEqual(done["status"], "completed")

    def test_gerekceli_iptal(self):
        self.ok("POST", "/retention_rules", {"name": "Kampanya", "period_value": 2, "period_unit": "year",
                                             "trigger_event": "Kampanya sonu", "disposal_method": "destruction"})
        run = self.ok("POST", "/disposal_runs", {"title": "Mükerrer kayıt", "planned_date": day(10), "owner": "dev"})["id"]
        self.assertEqual(self.call("POST", f"/disposal_runs/{run}/cancel", {"reason": "yanlış"})[0], 400)
        viewer = self.make(role="VIEWER", user="izleyici")
        self.assertEqual(self.call("POST", f"/disposal_runs/{run}/cancel", {"reason": "Aynı dönem için ikinci kayıt"}, app=viewer)[0], 403)
        ctx = self.ok("POST", f"/disposal_runs/{run}/cancel", {"reason": "Aynı dönem için ikinci kayıt açıldı"})
        self.assertEqual((ctx["status"], ctx["cancelled_by"], ctx["can_edit"]), ("cancelled", "dev", False))
        self.assertEqual(self.call("PATCH", f"/disposal_runs/{run}", {"title": "x"})[0], 409)
        self.assertEqual(self.call("POST", f"/disposal_runs/{run}/cancel", {"reason": "Aynı dönem için ikinci kayıt"})[0], 409)
        self.assertEqual(self.call("PATCH", f"/disposal_runs/{run}", {"cancel_reason": "başka gerekçe yazıldı"})[0], 400)
        self.assertEqual(self.audit("CANCEL", "disposal_runs")[-1]["reason"], "Aynı dönem için ikinci kayıt açıldı")


class VeriTalebiYontemVeGeriAlma(Ek):
    """KVY-AN-18."""

    def setUp(self):
        super().setUp()
        self.ok("POST", f"/data_columns/{self.col['TCKN']}/categories", {"category_ids": [self.cats["Kimlik"]["id"]]})
        self.aid = self.activity(status="active", org_unit_id=self.unit)
        self.ok("POST", f"/processing_activities/{self.aid}/links", {"tables": [self.musteri]})
        self.analyst = self.make(role="UNIT_USER", user="analist", units=str(self.unit))

    def request(self, kind, **extra):
        rid = self.ok("POST", "/data_requests", {"kind": kind, "table_id": self.musteri, "purpose": "Analiz çalışması",
                                                 "activity_id": self.aid, **extra}, app=self.analyst)["id"]
        self.ok("POST", f"/data_requests/{rid}/approve", {})
        return rid

    def test_cikarmada_bitis_yontem_ve_geri_alma(self):
        err = self.call("POST", "/data_requests", {"kind": "extract", "table_id": self.musteri, "purpose": "Analiz",
                                                    "activity_id": self.aid}, app=self.analyst)
        self.assertIn("bitiş tarihi", err[1]["error"])
        rid = self.request("extract", access_until=day(20))
        ctx = self.ok("GET", f"/data_requests/{rid}/context")
        self.assertEqual((ctx["methods"], ctx["end_required"]), (["secure_copy"], True))
        self.assertIn("Uygun yöntemler", self.call("POST", f"/data_requests/{rid}/fulfill", {"note": "Kopya teslim edildi"})[1]["error"])
        self.assertEqual(self.call("POST", f"/data_requests/{rid}/fulfill", {"note": "Kopya teslim edildi", "method": "deletion"})[0], 400)
        self.assertEqual(self.call("POST", f"/data_requests/{rid}/revoke", {"note": "Kopya silindi"})[0], 409)     # uygulanmadı
        done = self.ok("POST", f"/data_requests/{rid}/fulfill", {"note": "Şifreli kopya teslim edildi", "method": "secure_copy"})
        self.assertEqual((done["status"], done["fulfillment_method"], done["can"]["revoke"]), ("fulfilled", "secure_copy", True))
        self.assertEqual(self.call("POST", f"/data_requests/{rid}/revoke", {"note": "ok"})[0], 400)
        self.assertEqual(self.call("POST", f"/data_requests/{rid}/revoke", {"note": "Kopya silindi"}, app=self.analyst)[0], 403)
        out = self.ok("POST", f"/data_requests/{rid}/revoke", {"note": "Kopya silindi, teyit alındı"})
        self.assertEqual((out["status"], out["revoked_by"]), ("revoked", "dev"))

    def test_maskelemede_yontem_yeterliligi(self):
        rid = self.request("masking", environment="UAT")
        self.assertEqual(self.call("POST", f"/data_requests/{rid}/fulfill", {"note": "Maskelendi", "method": "role_grant"})[0], 400)
        out = self.ok("POST", f"/data_requests/{rid}/fulfill", {"note": "Statik maskeleme uygulandı", "method": "static_masking"})
        self.assertFalse(out["can"]["revoke"])                                     # süreli erişim veya kopya yok
        self.assertEqual(self.call("POST", f"/data_requests/{rid}/revoke", {"note": "Kopya silindi"})[0], 409)
        self.assertEqual(self.policy("privacy.request_methods", {"masking": ["bogus"]})[0], 400)
        self.assertEqual(self.policy("privacy.request_end_kinds", ["access", "masking"])[0], 200)
        self.assertIn("bitiş tarihi", self.call("POST", "/data_requests", {"kind": "masking", "table_id": self.musteri,
                                                                         "purpose": "UAT kopyası"}, app=self.analyst)[1]["error"])

    def test_bitiste_bildirim_islerim_ve_saglik_kontrolu(self):
        rid = self.request("access", access_until=day(20))
        self.ok("POST", f"/data_requests/{rid}/fulfill", {"note": "Salt okunur rol verildi", "method": "role_grant"})
        with self.db() as db:
            db.execute("UPDATE tdr_data_requests SET access_until=? WHERE id=?", (day(-1), rid))
        self.run_reminders()
        self.run_reminders()
        self.assertEqual(sorted(self.notified("data_request.access_expiring")), ["analist", "crm.ekibi"])
        work = self.ok("GET", "/my-work", app=self.make(role="SUPPLIER_MANAGER", user="crm.ekibi"))
        self.assertEqual([r["id"] for r in work["data_requests_to_revoke"]], [rid])
        self.assertEqual(self.health()["data_requests_access_expired"]["count"], 1)
        self.assertTrue(self.ok("GET", f"/data_requests/{rid}/context")["access_ended"])
        self.assertIn(rid, [r["id"] for r in self.ok("GET", "/datagov/privacy")["data_requests"]])
        self.ok("POST", f"/data_requests/{rid}/revoke", {"note": "Rol geri alındı"})
        self.assertEqual(self.health()["data_requests_access_expired"]["count"], 0)


class BasvurudanGorev(Ek):
    """KVY-AN-22."""

    def test_silme_basvurusu_tablo_gorevi_acar_ve_yaniti_baglar(self):
        self.ok("PATCH", f"/data_domains/{self.dom}", {"owner": "veri.sahibi"})
        sid = self.ok("POST", "/subject_requests", {"received_on": day(-2), "channel": "email", "request_type": "erasure",
                                                    "subject_reference": "CRM-10001", "description": "Kaydımın silinmesini istiyorum",
                                                    "identity_verified": 1, "owner": "dev"})["id"]
        self.assertEqual(self.call("POST", f"/subject_requests/{sid}/tasks", {})[0], 400)        # tablo seçilmedi
        self.ok("POST", f"/subject_requests/{sid}/tables", {"table_ids": [self.musteri, self.urun]})
        ctx = self.ok("POST", f"/subject_requests/{sid}/tasks", {})
        self.assertEqual((len(ctx["tasks"]), ctx["status"]), (2, "in_progress"))
        self.assertEqual({t["kind"] for t in ctx["tasks"]}, {"erasure"})
        self.assertEqual(self.notified("data_request.created"), ["veri.sahibi", "veri.sahibi"])
        self.assertEqual(self.call("POST", f"/subject_requests/{sid}/tasks", {})[0], 409)
        answer = {"status": "answered", "response_date": day(0), "response_summary": "Kayıtlar silindi, KEP ile bildirildi"}
        err = self.call("PATCH", f"/subject_requests/{sid}", answer)
        self.assertEqual(err[0], 400)
        self.assertIn("görev", err[1]["error"])
        by = {t["table_name"]: t["id"] for t in ctx["tasks"]}
        owner = self.make(role="SUPPLIER_MANAGER", user="veri.sahibi")                     # görevi veri sahibi onaylar
        self.ok("POST", f"/data_requests/{by['MUSTERI']}/approve", {}, app=owner)
        self.assertEqual(self.call("POST", f"/data_requests/{by['MUSTERI']}/fulfill", {"note": "Silindi", "method": "correction"})[0], 400)
        self.ok("POST", f"/data_requests/{by['MUSTERI']}/fulfill", {"note": "Müşteri kaydı silindi", "method": "deletion"})
        self.ok("POST", f"/data_requests/{by['URUN']}/reject", {"note": "Tabloda başvuru sahibine ait kayıt yok"}, app=owner)
        req = self.ok("GET", f"/data_requests/{by['MUSTERI']}/context")
        self.assertEqual(req["subject_request"]["id"], sid)
        self.assertEqual(self.ok("PATCH", f"/subject_requests/{sid}", answer)["status"], "answered")

    def test_erisim_basvurusunda_gorev_yok(self):
        sid = self.ok("POST", "/subject_requests", {"received_on": day(0), "channel": "email", "request_type": "access",
                                                    "description": "Verilerimi öğrenmek istiyorum", "owner": "dev"})["id"]
        self.ok("POST", f"/subject_requests/{sid}/tables", {"table_ids": [self.musteri]})
        self.assertEqual(self.call("POST", f"/subject_requests/{sid}/tasks", {})[0], 400)
        self.assertFalse(self.ok("GET", f"/subject_requests/{sid}/context")["can_tasks"])


class IhlalIlgiliKisiKarari(Ek):
    """KVY-AN-27."""

    def breach(self, hours=-80):
        return self.ok("POST", "/privacy_breaches", {"title": "Yanlış alıcıya e-posta", "owner": "kvkk.sorumlusu",
                                                     "detected_at": ts(hours), "description": "Sentetik olay", "subjects_count": 12})["id"]

    def test_gerekceli_karar_ve_kapanis(self):
        b = self.breach()
        self.assertEqual(self.call("PATCH", f"/privacy_breaches/{b}", {"subjects_notified_at": ts(-1)})[0], 400)
        self.assertEqual(self.call("PATCH", f"/privacy_breaches/{b}", {"subjects_notify_decision": "notify"})[0], 400)
        self.ok("PATCH", f"/privacy_breaches/{b}", {"subjects_notify_decision": "notify",
                                                    "subjects_decision_rationale": "Kimlik verisi ifşa oldu; kişiler uyarılmalı"})
        rec = self.ok("GET", f"/privacy_breaches/{b}/context")
        self.assertEqual((rec["subjects_decided_by"], rec["subjects_pending"]), ("dev", True))
        self.assertEqual(self.call("PATCH", f"/privacy_breaches/{b}", {"subjects_notify_decision": "pending"})[0], 400)
        self.assertEqual(self.call("PATCH", f"/privacy_breaches/{b}", {"subjects_notify_decision": "not_required"})[0], 400)  # eski gerekçe
        self.ok("PATCH", f"/privacy_breaches/{b}", {"notify_decision": "not_required", "decision_rationale": "Kurul için risk düşük"})
        err = self.call("PATCH", f"/privacy_breaches/{b}", {"status": "closed", "measures": "Silme teyidi alındı"})
        self.assertIn("İlgili kişilere bildirim zamanı", err[1]["error"])
        self.ok("PATCH", f"/privacy_breaches/{b}", {"subjects_notified_at": ts(-1)})
        self.assertFalse(self.ok("GET", f"/privacy_breaches/{b}/context")["subjects_pending"])
        self.ok("PATCH", f"/privacy_breaches/{b}", {"status": "closed", "measures": "Silme teyidi alındı"})
        self.assertTrue(self.ok("GET", f"/privacy_breaches/{b}")["closed_at"])
        self.assertEqual(self.call("PATCH", f"/privacy_breaches/{b}", {"closed_at": ts(-5)})[0], 400)        # sunucu yazar
        self.assertEqual(self.call("PATCH", f"/privacy_breaches/{b}", {"measures": "Sonradan eklenen önlem"})[0], 409)

    def test_suresi_asilan_ihlal_kritik_saglik_kontrolu(self):
        late, fresh = self.breach(-80), self.breach(-2)
        check = self.health()["privacy_breaches_overdue"]
        self.assertEqual((check["severity"], check["count"]), ("critical", 1))
        self.ok("PATCH", f"/privacy_breaches/{late}", {"notify_decision": "not_required", "decision_rationale": "Şifreli veri, risk yok"})
        self.assertEqual(self.health()["privacy_breaches_overdue"]["count"], 0)
        self.assertTrue(fresh)


class VkedGecerliligi(Ek):
    """KVY-AN-30."""

    def test_gozden_gecirme_yeniden_degerlendirme_ve_artik_risk(self):
        aid = self.activity(status="active")
        self.ok("POST", f"/processing_activities/{aid}/links", {"categories": [self.cats["Kimlik"]["id"]]})
        did = self.approve_dpia(aid, "proceed_with_measures")                        # artık risk yüksek
        d = self.ok("GET", f"/dpias/{did}")
        months = 12
        expected = date.today().replace(year=date.today().year + months // 12).isoformat()
        self.assertEqual(str(d["review_date"])[:10], expected)
        self.assertTrue(d["activity_snapshot"])
        risk = self.ok("GET", f"/supplier_risks/{d['risk_id']}")
        self.assertEqual((risk["source"], risk["category"], risk["likelihood"], risk["impact"]), ("dpia", "privacy", 3, 4))
        self.assertNotIn("dpia_reassess", self.gaps(f"/processing_activities/{aid}/context"))
        self.ok("PATCH", f"/processing_activities/{aid}", {"profiling": 1})
        self.ok("POST", f"/processing_activities/{aid}/links", {"categories": [self.cats["Kimlik"]["id"], self.cats["Sağlık Bilgileri"]["id"]]})
        text = self.gaps(f"/processing_activities/{aid}/context")["dpia_reassess"]["text"]
        self.assertIn("profilleme", text)
        self.assertIn("özel nitelikli veri", text)
        with self.db() as db:
            db.execute("UPDATE tdr_dpias SET review_date=? WHERE id=?", (day(-1), did))
        self.assertIn("dpia_review", self.gaps(f"/processing_activities/{aid}/context"))
        # orta artık risk risk kaydı açmaz; politika doğrulanır
        low = self.approve_dpia(self.activity(name="Bülten"), "proceed_with_measures")
        self.assertTrue(self.ok("GET", f"/dpias/{low}")["risk_id"])
        self.assertEqual(self.policy("privacy.dpia_residual_risk", {"medium": {"likelihood": 9, "impact": 1}})[0], 400)
        self.assertEqual(self.policy("privacy.dpia_residual_risk", {})[0], 200)
        none = self.approve_dpia(self.activity(name="Anket"), "proceed_with_measures")
        self.assertIsNone(self.ok("GET", f"/dpias/{none}")["risk_id"])
        self.assertEqual(self.policy("privacy.dpia_review_months", 0)[0], 400)


class PanodaMevzuatSkoru(Ek):
    """KVY-AN-36."""

    def test_skor_kartlari(self):
        self.assertEqual(self.ok("GET", "/datagov/privacy")["regulation"], [])
        self.assertEqual(self.call("POST", "/standards/library/install", {"key": "kvkk-6698"})[0], 201)
        cards = self.ok("GET", "/datagov/privacy")["regulation"]
        self.assertEqual([c["code"] for c in cards], ["KVKK"])
        self.assertEqual(set(cards[0]) >= {"score", "non_compliant", "partial", "applicable"}, True)


class YapayZekaRolVeTakvim(Ek):
    """KVY-AN-39, KVY-AN-42."""

    def test_ithalatci_ve_dagitici_yukumlulukleri(self):
        high = {"annex_iii": ["credit"]}
        imp = ai_inventory.classify(high, role="importer")
        refs = {o["ref"] for o in imp["obligations"]}
        self.assertTrue({"md. 23(1)", "md. 23(5)", "md. 25(1)"} <= refs)
        self.assertFalse(imp["fria_required"])
        self.assertNotIn("md. 27", refs)
        self.assertNotIn("md. 26(1)", refs)
        dist = ai_inventory.classify({**high, "public_service": True}, role="distributor")
        self.assertTrue({"md. 24(1)", "md. 24(4)"} <= {o["ref"] for o in dist["obligations"]})
        self.assertFalse(dist["fria_required"])
        dep = ai_inventory.classify(high, role="deployer")
        self.assertTrue(dep["fria_required"])
        self.assertIn("md. 27", {o["ref"] for o in dep["obligations"]})
        self.assertFalse(any(o["ref"].startswith("md. 23") for o in dep["obligations"]))
        minimal = ai_inventory.classify({}, role="importer")
        self.assertFalse(any(o["ref"].startswith("md. 23") for o in minimal["obligations"]))

    def system(self, **extra):
        return self.ok("POST", "/ai_systems", {"name": "Kalite kontrol görüntü modeli", "purpose": "Üretim hattında hata tespiti",
                                               "role": "deployer", "source_type": "in_house", "lifecycle": "production",
                                               "owner": "yz.sahibi", **extra})["id"]

    def test_takvim_politikasi_ve_acik_onemi(self):
        sid = self.system()
        self.ok("POST", f"/ai_systems/{sid}/classify", {"answers": {"product_safety": True}})
        ctx = self.ok("GET", f"/ai_systems/{sid}/context")
        gaps = {g["key"]: g for g in ctx["gaps"]}
        self.assertEqual((gaps["oversight"]["severity"], gaps["oversight"]["applies_from"]), ("low", "2027-08-02"))
        self.assertIn("Uygulama tarihi: 02.08.2027", gaps["oversight"]["text"])
        self.assertEqual({t["scope"] for t in ctx["questions"]["timeline"]} >= {"annex_i", "annex_iii"}, True)
        self.assertEqual(self.health()["ai_oversight"]["count"], 0)
        # Ek III alanı: takvime göre uygulanıyor, yüksek önem
        other = self.system(name="Kredi puanlama")
        self.ok("POST", f"/ai_systems/{other}/classify", {"answers": {"annex_iii": ["credit"]}})
        self.assertEqual(self.gaps(f"/ai_systems/{other}/context")["oversight"]["severity"], "high")
        self.assertEqual(self.health()["ai_oversight"]["count"], 1)
        # politika: tarih değişince önem değişir; doğrulayıcı
        timeline = [dict(t) for t in ai_inventory.TIMELINE]
        for t in timeline:
            if t["scope"] == "annex_i":
                t["date"] = day(-1)
        self.assertEqual(self.policy("ai.act_timeline", [{"date": "2027-13-01", "scope": "annex_i", "text": "Geçersiz tarih"}])[0], 400)
        self.assertEqual(self.policy("ai.act_timeline", [{"date": "2027-08-02", "scope": "bogus", "text": "Geçersiz kapsam"}])[0], 400)
        self.assertEqual(self.policy("ai.act_timeline", timeline)[0], 200)
        gaps = self.gaps(f"/ai_systems/{sid}/context")
        self.assertEqual(gaps["oversight"]["severity"], "high")
        self.assertNotIn("applies_from", gaps["oversight"])
        self.assertEqual(self.health()["ai_oversight"]["count"], 2)


class KendiKayitlarimizinSaklanmasi(Ek):
    """KVY-AN-23 (kurum kararı bekliyor; parametre varsayılan kapalı)."""

    def closed_subject(self, response_date, ref):
        sid = self.ok("POST", "/subject_requests", {"received_on": day(0), "channel": "email", "request_type": "info",
                                                    "subject_reference": ref, "description": "Sentetik başvuru içeriği",
                                                    "owner": "dev"})["id"]
        with self.db() as db:            # açık kayıt kilitli değil: geçmişe tarihlenip kapatılır
            db.execute("UPDATE tdr_subject_requests SET received_on=?, response_date=?, response_summary=?, status='answered' "
                       "WHERE id=?", (response_date, response_date, "Bilgi KEP ile verildi", sid))
        return sid

    def closed_breach(self, closed_at):
        b = self.ok("POST", "/privacy_breaches", {"title": "Kayıp evrak", "owner": "kvkk.sorumlusu", "detected_at": ts(-10),
                                                  "description": "Sentetik ihlal açıklaması", "consequences": "Sentetik sonuç"})["id"]
        with self.db() as db:
            db.execute("UPDATE tdr_privacy_breaches SET notify_decision='not_required', decision_rationale='Risk yok', "
                       "subjects_notify_decision='not_required', subjects_decision_rationale='Risk yok, kayıt kapalı', "
                       "measures='Önlem', status='closed', closed_at=? WHERE id=?", (closed_at, b))
        return b

    def test_varsayilan_kapali(self):
        old = self.closed_subject(day(-1000), "CRM-OLD")
        self.run_reminders()
        self.assertEqual(self.ok("GET", f"/subject_requests/{old}")["subject_reference"], "CRM-OLD")
        self.assertEqual(self.audit("ANONYMIZE", "subject_requests"), [])
        self.assertEqual(self.policy("privacy.own_record_retention_months", -1)[0], 400)
        self.assertEqual(self.policy("privacy.own_record_retention_months", 601)[0], 400)

    def test_kapanistan_sonra_anonimlestirir_kayit_ve_kod_kalir(self):
        old, recent = self.closed_subject(day(-800), "CRM-OLD"), self.closed_subject(day(-30), "CRM-NEW")
        opened = self.ok("POST", "/subject_requests", {"received_on": day(0), "channel": "email", "request_type": "info",
                                                       "subject_reference": "CRM-OPEN", "description": "Açık başvuru",
                                                       "owner": "dev"})["id"]
        b_old, b_new = self.closed_breach((datetime.now(timezone.utc) - timedelta(days=900)).isoformat(timespec="seconds")), \
            self.closed_breach((datetime.now(timezone.utc) - timedelta(days=10)).isoformat(timespec="seconds"))
        before = self.ok("GET", f"/subject_requests/{old}")
        self.assertEqual(self.policy("privacy.own_record_retention_months", 24)[0], 200)
        self.run_reminders()
        after = self.ok("GET", f"/subject_requests/{old}")
        self.assertEqual((after["code"], after["status"], after["request_type"]), (before["code"], "answered", "info"))
        self.assertIsNone(after["subject_reference"])
        self.assertIn("Anonimleştirildi", after["description"])
        self.assertIn("Anonimleştirildi", after["response_summary"])
        self.assertTrue(after["anonymized_at"])
        self.assertEqual(self.ok("GET", f"/subject_requests/{recent}")["subject_reference"], "CRM-NEW")
        self.assertEqual(self.ok("GET", f"/subject_requests/{opened}")["subject_reference"], "CRM-OPEN")
        b = self.ok("GET", f"/privacy_breaches/{b_old}")
        self.assertIn("Anonimleştirildi", b["description"])
        self.assertIsNone(b["consequences"])
        self.assertEqual((b["status"], b["measures"]), ("closed", "Önlem"))
        self.assertEqual(self.ok("GET", f"/privacy_breaches/{b_new}")["description"], "Sentetik ihlal açıklaması")
        runs = self.audit("ANONYMIZE", "subject_requests")
        self.assertEqual((runs[-1]["count"], runs[-1]["codes"], runs[-1]["months"]), (1, [before["code"]], 24))
        self.assertEqual(self.audit("ANONYMIZE", "privacy_breaches")[-1]["count"], 1)
        # her çalışma denetim izine yazılır; aynı kayıt ikinci kez işlenmez
        self.run_reminders()
        runs = self.audit("ANONYMIZE", "subject_requests")
        self.assertEqual((len(runs), runs[-1]["count"]), (2, 0))
        # kilit sürer: kapalı kayıt başka biçimde değişmez ve silinmez
        for sql in ("UPDATE tdr_subject_requests SET description='geri' WHERE id=?",
                    "UPDATE tdr_subject_requests SET anonymized_at=NULL WHERE id=?",
                    "DELETE FROM tdr_subject_requests WHERE id=?"):
            with self.assertRaises(Exception):
                with self.db() as db:
                    db.execute(sql, (old,))
        with self.assertRaises(Exception):     # anonimleştirme kılıfıyla durum değişmez
            with self.db() as db:
                db.execute("UPDATE tdr_subject_requests SET anonymized_at=?, status='received' WHERE id=?", (ts(0), recent))
        with self.assertRaises(Exception):
            with self.db() as db:
                db.execute("UPDATE tdr_privacy_breaches SET description='geri' WHERE id=?", (b_old,))
        self.assertEqual(self.call("PATCH", f"/subject_requests/{recent}", {"anonymized_at": ts(0)})[0], 400)


if __name__ == "__main__":
    unittest.main()
