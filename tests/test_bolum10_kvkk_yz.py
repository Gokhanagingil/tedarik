"""Analiz Bölüm 10 — kişisel veri ve yapay zekâ [Risk] maddeleri (K-059): işaret kümeden ve özel nitelikli ret gerekçesi,
faaliyet durum akışı, "İşleme yapılmamalı" VKED kararı, imha doğrulamaları ve DÖF, veri talebi kuralları, başvuru
metninde kişisel veri, değerlendirme geçmişi ve yeniden değerlendirme, sürüm aktarımı, yapay zekâ envanterinde
etkin faaliyet / onaylı VKED, yasaklı sınıf ve yeniden sınıflandırma. Test verisi sentetiktir."""
import copy
import json
import unittest

from test_kvkk import KvkkBase, day
from tedarik import pii
from tedarik.modules import grc_library


class Ortak(KvkkBase):
    def setUp(self):
        super().setUp()
        self.cats = {k["name"]: k for k in self.ok("GET", "/personal_data_categories?limit=100")}

    def policy(self, code, value):
        row = next(p for p in self.ok("GET", "/policies?limit=500") if p["code"] == code)
        return self.call("PATCH", f"/policies/{row['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps(value)})

    def gaps(self, path):
        return {g["key"]: g for g in self.ok("GET", path)["gaps"]}

    def notified(self, event):
        with self.db() as db:
            return [r["username"] for r in db.execute("SELECT username FROM tdr_notifications WHERE event=? ORDER BY id",
                                                      (event,)).fetchall()]

    def activity(self, **extra):
        return self.ok("POST", "/processing_activities", {"name": "Müşteri hizmetleri", "purpose": "Şikâyetlerin çözümü",
                                                          "legal_basis": "contract", "owner": "faaliyet.sahibi", **extra})["id"]

    def approve_dpia(self, aid, decision):
        did = self.ok("POST", "/dpias", {"activity_id": aid, "title": "VKED", "necessity": "Gerekli", "risks": "Profilleme",
                                         "measures": "Maskeleme", "residual_risk": "high", "decision": decision})["id"]
        self.ok("POST", f"/dpias/{did}/submit", {})
        self.ok("POST", f"/dpias/{did}/approve", {}, app=self.make(role="SUPPLIER_MANAGER", user="kvkk.sorumlusu"))
        return did


class KategoriIsareti(Ortak):
    """KVY-AN-03."""

    def test_isaret_kumeden_hesaplanir_sinif_dusmez(self):
        col = self.col["SAGLIK_RAPORU"]
        saglik, kimlik = self.cats["Sağlık Bilgileri"]["id"], self.cats["Kimlik"]["id"]
        r = self.ok("POST", f"/data_columns/{col}/categories", {"category_ids": [saglik, kimlik]})
        self.assertEqual((r["personal_data"], r["class_kept"]), ("special", None))
        c = self.ok("GET", f"/data_columns/{col}")
        self.assertEqual((c["personal_data"], c["classification"]), ("special", "restricted"))
        # özel nitelikli kategori çıkınca işaret düşer; sınıf kendiliğinden düşmez, yanıt bunu bildirir
        r = self.ok("POST", f"/data_columns/{col}/categories", {"category_ids": [kimlik]})
        self.assertEqual((r["personal_data"], r["class_kept"]), ("personal", "restricted"))
        c = self.ok("GET", f"/data_columns/{col}")
        self.assertEqual((c["personal_data"], c["classification"]), ("personal", "restricted"))
        r = self.ok("POST", f"/data_columns/{col}/categories", {"category_ids": []})
        self.assertEqual(r["personal_data"], "none")
        self.assertEqual(self.ok("GET", f"/data_columns/{col}")["personal_data"], "none")
        # hiç sınıflanmamış kolon boş kümeyle "değerlendirilmedi" olarak kalır
        other = self.col["NOTLAR"]
        self.assertIsNone(self.ok("POST", f"/data_columns/{other}/categories", {"category_ids": []})["personal_data"])

    def test_ozel_nitelikli_oneri_gerekceyle_reddedilir(self):
        self.ok("POST", "/datagov/discovery/run", {"source_id": self.sid})
        items = self.ok("GET", f"/datagov/discovery?source_id={self.sid}")["items"]
        saglik = next(i for i in items if i["column_name"] == "SAGLIK_RAPORU" and i["special"])
        kimlik = next(i for i in items if i["column_name"] == "AD_SOYAD")
        err = self.call("POST", f"/pii_suggestions/{saglik['id']}/reject", {})
        self.assertEqual(err[0], 400)
        self.assertIn("gerekçe", err[1]["error"])
        self.assertEqual(self.call("POST", f"/pii_suggestions/{saglik['id']}/reject", {"note": "yok"})[0], 400)
        # toplu ret gerekçesiz: özel nitelikli atlanır, diğeri reddedilir
        out = self.ok("POST", "/datagov/discovery/bulk", {"ids": [saglik["id"], kimlik["id"]], "action": "reject"})
        self.assertEqual((out["done"], [e["id"] for e in out["errors"]]), (1, [saglik["id"]]))
        with self.db() as db:
            note = db.execute("SELECT decision_note FROM tdr_pii_suggestions WHERE id=?", (kimlik["id"],)).fetchone()["decision_note"]
        self.assertEqual(note, "Kişisel veri değil")
        out = self.ok("POST", "/datagov/discovery/bulk", {"ids": [saglik["id"]], "action": "reject",
                                                           "note": "Kolon rapor numarası tutuyor, sağlık verisi değil"})
        self.assertEqual(out["done"], 1)


class FaaliyetDurumu(Ortak):
    """KVY-AN-06, KVY-AN-28."""

    def test_durum_gecisleri_ve_hukuki_sebep(self):
        no_basis = self.ok("POST", "/processing_activities", {"name": "Taslak", "purpose": "Deneme"})["id"]
        self.assertIn("hukuki sebebi seçin", self.call("PATCH", f"/processing_activities/{no_basis}", {"status": "active"})[1]["error"])
        self.assertEqual(self.call("POST", "/processing_activities", {"name": "X", "purpose": "Y", "status": "active"})[0], 400)
        aid = self.activity()
        self.ok("PATCH", f"/processing_activities/{aid}", {"status": "active"})
        self.assertIn("boş olamaz", self.call("PATCH", f"/processing_activities/{aid}", {"legal_basis": None})[1]["error"])
        self.assertIn("taslağa dönemez", self.call("PATCH", f"/processing_activities/{aid}", {"status": "draft"})[1]["error"])
        self.ok("PATCH", f"/processing_activities/{aid}", {"status": "retired"})
        self.assertIn("yeniden açılamaz", self.call("PATCH", f"/processing_activities/{aid}", {"status": "active"})[1]["error"])
        # geçmiş faaliyetin aktarımı: kalkmış olarak açılabilir
        old = self.ok("POST", "/processing_activities", {"name": "Eski kampanya", "purpose": "2019 kampanyası", "status": "retired"})
        self.assertEqual(old["status"] if "status" in old else self.ok("GET", f"/processing_activities/{old['id']}")["status"], "retired")

    def test_islenmemeli_karari_etkinlestirmeyi_engeller(self):
        aid = self.activity()
        self.approve_dpia(aid, "do_not_proceed")
        gaps = self.gaps(f"/processing_activities/{aid}/context")
        self.assertEqual(gaps["dpia_do_not_proceed"]["severity"], "high")
        self.assertNotIn("dpia", gaps)
        err = self.call("PATCH", f"/processing_activities/{aid}", {"status": "active"})
        self.assertEqual(err[0], 400)
        self.assertIn("etkinleştirilemez", err[1]["error"])
        self.assertEqual(self.notified("dpia.do_not_proceed"), [])            # faaliyet etkin değilken bildirim yok
        # önlemlerle yeni VKED onaylanınca karar ondan okunur
        self.approve_dpia(aid, "proceed_with_measures")
        self.ok("PATCH", f"/processing_activities/{aid}", {"status": "active"})
        self.assertNotIn("dpia_do_not_proceed", self.gaps(f"/processing_activities/{aid}/context"))

    def test_etkin_faaliyette_islenmemeli_karari_bildirilir(self):
        aid = self.activity(status="active")
        self.approve_dpia(aid, "do_not_proceed")
        self.assertEqual(sorted(self.notified("dpia.do_not_proceed")), ["dev", "faaliyet.sahibi"])
        gaps = self.gaps(f"/processing_activities/{aid}/context")
        self.assertIn("işlemeyi durdurun", gaps["dpia_do_not_proceed"]["text"])
        self.assertEqual(self.ok("GET", f"/processing_activities/{aid}")["status"], "active")   # kendiliğinden kalkmaz


class Imha(Ortak):
    """KVY-AN-14."""

    def test_sure_ve_aralik_dogrulanir(self):
        base = {"name": "Kampanya", "trigger_event": "Kampanya bitişi", "disposal_method": "destruction"}
        for value, unit in ((0, "year"), (-1, "month"), (101, "year"), (2.5, "year"), (36501, "day")):
            self.assertEqual(self.call("POST", "/retention_rules", {**base, "period_value": value, "period_unit": unit})[0], 400,
                             (value, unit))
        rid = self.ok("POST", "/retention_rules", {**base, "period_value": 36500, "period_unit": "day"})["id"]
        self.assertEqual(self.call("PATCH", f"/retention_rules/{rid}", {"period_unit": "year"})[0], 400)   # 36500 yıl
        self.ok("PATCH", f"/retention_rules/{rid}", {"period_value": 10, "period_unit": "year"})
        for bad in (0, 7, 12, "6"):
            self.assertEqual(self.policy("privacy.disposal_interval_months", bad)[0], 400, bad)
        self.assertEqual(self.policy("privacy.disposal_interval_months", 3)[0], 200)
        self.assertEqual(self.policy("privacy.disposal_failed_action_days", 0)[0], 400)
        self.assertEqual(self.policy("privacy.disposal_failed_action_days", 14)[0], 200)

    def test_yapilamayan_kalem_gerekceli_ve_dof_acar(self):
        self.policy("privacy.disposal_failed_action_days", 14)
        rule = self.ok("POST", "/retention_rules", {"name": "Müşteri", "period_value": 10, "period_unit": "year",
                                                    "trigger_event": "Sözleşme sonu", "disposal_method": "deletion"})["id"]
        for t in (self.musteri, self.urun):
            self.ok("PATCH", f"/data_tables/{t}", {"retention_rule_id": rule})
        run = self.ok("POST", "/disposal_runs", {"title": "2026 2. dönem", "planned_date": day(0), "owner": "imha.sorumlusu"})["id"]
        items = {i["table_name"]: i for i in self.ok("POST", f"/disposal_runs/{run}/generate", {})["items"]}
        failed, done = items["MUSTERI"], items["URUN"]
        self.assertIn("nedenini", self.call("PATCH", f"/disposal_items/{failed['id']}", {"outcome": "failed", "note": "kilit"})[1]["error"])
        self.ok("PATCH", f"/disposal_items/{failed['id']}", {"outcome": "failed", "note": "Yedekten geri yükleme sürüyor, tablo kilitli"})
        self.assertEqual(self.call("PATCH", f"/disposal_items/{failed['id']}", {"note": ""})[0], 400)
        self.ok("PATCH", f"/disposal_items/{done['id']}", {"outcome": "done", "record_count": 40})
        self.assertEqual(self.call("PATCH", f"/disposal_items/{done['id']}", {"action_id": 1})[0], 400)       # salt okunur
        out = self.ok("POST", f"/disposal_runs/{run}/complete", {"summary": "40 ürün kaydı silindi; müşteri tablosu kilitli."},
                      app=self.make(role="ADMIN", user="ikinci.yonetici"))        # KVY-AN-10 (K-072): dört göz
        self.assertEqual(len(out["created_actions"]), 1)
        act = self.ok("GET", f"/grc_actions/{out['created_actions'][0]['id']}")
        self.assertEqual((act["owner"], act["priority"], str(act["due_date"])[:10]), ("imha.sorumlusu", "high", day(14)))
        self.assertIn("İmha yapılamadı: CRM.MUSTERI", act["title"])
        self.assertIn("Yedekten geri yükleme", act["description"])
        finding = self.ok("GET", f"/findings/{act['finding_id']}")                       # DÖF bir bulguya bağlanır
        self.assertEqual((finding["source"], finding["severity"], finding["code"]),
                         ("self_assessment", "high", out["created_actions"][0]["finding_code"]))
        by = {i["table_name"]: i for i in self.ok("GET", f"/disposal_runs/{run}/context")["items"]}
        self.assertEqual((by["MUSTERI"]["action_id"], by["MUSTERI"]["action_code"]), (act["id"], act["code"]))
        self.assertIsNone(by["URUN"]["action_id"])


class VeriTalebi(Ortak):
    """KVY-AN-16, KVY-AN-17."""

    def setUp(self):
        super().setUp()
        self.ok("POST", f"/data_columns/{self.col['TCKN']}/categories", {"category_ids": [self.cats["Kimlik"]["id"]]})
        self.analyst = self.make(role="UNIT_USER", user="analist", units=str(self.unit))
        self.aid = self.activity(org_unit_id=self.unit, status="active")
        self.ok("POST", f"/processing_activities/{self.aid}/links", {"columns": [self.col["TCKN"]]})   # kolon üzerinden kapsar

    def test_kurallar_her_kaydetmede_ve_onayda(self):
        rid = self.ok("POST", "/data_requests", {"kind": "masking", "table_id": self.musteri, "purpose": "Test ortamı",
                                                 "environment": "UAT"}, app=self.analyst)["id"]
        # onay beklerken türü erişime çevirmek faaliyet ve bitiş tarihi ister
        self.assertIn("işleme faaliyeti", self.call("PATCH", f"/data_requests/{rid}", {"kind": "access"}, app=self.analyst)[1]["error"])
        self.assertIn("bitiş tarihi", self.call("PATCH", f"/data_requests/{rid}", {"kind": "access", "activity_id": self.aid},
                                                app=self.analyst)[1]["error"])
        self.ok("PATCH", f"/data_requests/{rid}", {"kind": "access", "activity_id": self.aid, "access_until": day(10)}, app=self.analyst)
        # faaliyet bu arada kalkarsa onay verilemez
        self.ok("PATCH", f"/processing_activities/{self.aid}", {"status": "retired"})
        err = self.call("POST", f"/data_requests/{rid}/approve", {}, app=self.make(role="UNIT_USER", user="veri.sahibi", units=str(self.unit)))
        self.assertEqual(err[0], 400)
        self.assertIn("etkin değil", err[1]["error"])

    def test_faaliyet_tabloyu_kapsamali(self):
        other = self.activity(name="Pazarlama", status="active")
        body = {"kind": "extract", "table_id": self.musteri, "purpose": "Analiz", "access_until": day(30)}   # KVY-AN-18
        self.assertIn("kapsamıyor", self.call("POST", "/data_requests", {**body, "activity_id": other}, app=self.analyst)[1]["error"])
        self.ok("POST", "/data_requests", {**body, "activity_id": self.aid}, app=self.analyst)
        self.assertEqual(self.call("POST", "/data_requests", {**body, "activity_id": 999999}, app=self.analyst)[0], 400)


class BasvuruMetni(Ortak):
    """KVY-AN-21."""

    def test_metinde_kisisel_veri_reddedilir(self):
        self.assertEqual(pii.find_in_text("TCKN 10000000146, tel 0532 123 45 67"), ["tckn", "phone"])
        self.assertEqual(pii.find_in_text("Başvuru BSV-2026-0042, 12.03.2026 tarihli dilekçe, dosya 48213"), [])
        self.assertEqual(pii.find_in_text("IBAN TR33 0006 1005 1978 6457 8413 26 hesabına"), ["iban"])
        self.assertEqual(pii.find_in_text("kart 4111 1111 1111 1111 ve ad.soyad@ornek.com.tr"), ["card", "email"])
        self.assertEqual(pii.find_in_text("10000000147 geçersiz numara"), [])                 # doğrulayıcıdan geçmeyen aday
        groups = {g["name"]: g["id"] for g in self.ok("GET", "/data_subject_groups?limit=100")}
        body = {"received_on": day(-1), "request_type": "access", "owner": "kvkk.sorumlusu", "subject_group_id": groups["Müşteri"],
                "description": "Kimlik numaram 10000000146, verilerimi öğrenmek istiyorum"}
        st, err = self.call("POST", "/subject_requests", body)
        self.assertEqual(st, 400)
        self.assertIn("T.C. kimlik numarası", err["error"])
        self.assertNotIn("10000000146", err["error"])                                            # değer tekrarlanmaz
        self.assertIn("Kişi referansı", self.call("POST", "/subject_requests", {**body, "description": "Verilerimi öğrenmek istiyorum",
                                                                                  "subject_reference": "ad.soyad@ornek.com.tr"})[1]["error"])
        rid = self.ok("POST", "/subject_requests", {**body, "description": "Verilerimi öğrenmek istiyorum", "subject_reference": "CRM-48213"})["id"]
        self.assertIn("Yanıt özeti", self.call("PATCH", f"/subject_requests/{rid}", {"response_summary": "0532 123 45 67 aranarak bilgi verildi"})[1]["error"])
        # denetlenen türler politikayla düzenlenir; boş liste kapatır
        self.assertEqual(self.policy("privacy.subject_text_checks", ["bogus"])[0], 400)
        self.assertEqual(self.policy("privacy.subject_text_checks", ["email"])[0], 200)
        self.ok("PATCH", f"/subject_requests/{rid}", {"response_summary": "0532 123 45 67 aranarak bilgi verildi"})
        self.assertEqual(self.policy("privacy.subject_text_checks", [])[0], 200)
        self.ok("PATCH", f"/subject_requests/{rid}", {"subject_reference": "ad.soyad@ornek.com.tr"})


class MevzuatDegerlendirmesi(Ortak):
    """KVY-AN-34, KVY-AN-35."""

    def install(self):
        self.assertEqual(self.call("POST", "/standards/library/install", {"key": "kvkk-6698"})[0], 201)

    def article(self, art, data=None):
        data = data or self.ok("GET", "/datagov/regulation?code=KVKK")
        return next(a for a in data["articles"] if a["code"] == art)

    def test_uyumlu_beyan_gostergeyle_celisirse_ve_eskiyince(self):
        self.install()
        self.ok("PATCH", f"/data_columns/{self.col['TCKN']}", {"personal_data": "personal"})
        self.ok("POST", "/processing_activities", {"name": "Müşteri iletişimi", "purpose": "Bilgilendirme"})
        md5 = self.article("md. 5")
        self.assertEqual(md5["auto_status"], "non_compliant")
        self.ok("POST", "/datagov/regulation/assess", {"clause_id": md5["id"], "status": "compliant"})
        md5 = self.article("md. 5")
        self.assertEqual((md5["assessment"]["status"], md5["status"]), ("compliant", "non_compliant"))
        self.assertIn("Uyumsuz sayılır", md5["reassess"][0])
        # gösterge düzelince beyan geçerli
        md4 = self.article("md. 4")
        self.ok("POST", "/datagov/regulation/assess", {"clause_id": md4["id"], "status": "partial", "note": "Saklama süreleri eksik"})
        with self.db() as db:
            db.execute("UPDATE tdr_regulation_assessments SET assessed_at='2024-01-15T10:00:00+00:00' WHERE clause_id=?", (md4["id"],))
        data = self.ok("GET", "/datagov/regulation?code=KVKK")
        md4 = self.article("md. 4", data)
        self.assertTrue(any("12 aydan eski" in x for x in md4["reassess"]))
        self.assertEqual(data["reassess"], 2)
        self.assertEqual(self.policy("regulation.reassess_months", 0)[0], 400)
        self.assertEqual(self.policy("regulation.reassess_months", 60)[0], 200)
        self.assertEqual(self.article("md. 4")["reassess"], [])
        # değişmez geçmiş
        self.ok("POST", "/datagov/regulation/assess", {"clause_id": md4["id"], "status": "compliant"})
        hist = self.ok("GET", f"/datagov/regulation/clauses/{md4['id']}/history")
        self.assertEqual([(h["event"], h["status"]) for h in hist], [("assess", "compliant"), ("assess", "partial")])
        with self.db() as db:
            with self.assertRaises(Exception):
                db.execute("UPDATE tdr_regulation_assessment_history SET status='compliant'")
        self.assertGreaterEqual(self.call("POST", "/regulation_assessment_history", {"clause_id": md4["id"], "status": "compliant"})[0], 400)
        self.assertEqual(len(self.ok("GET", "/regulation_assessment_history")), 3)              # md. 5 + md. 4 (iki kez)

    def test_yeni_surume_aktarim(self):
        self.install()
        md4, md6 = self.article("md. 4"), self.article("md. 6")
        self.ok("POST", "/datagov/regulation/assess", {"clause_id": md4["id"], "status": "partial", "note": "Saklama süreleri eksik",
                                                       "owner": "kvkk.sorumlusu", "due_date": day(30)})
        self.ok("POST", "/datagov/regulation/assess", {"clause_id": md6["id"], "status": "compliant"})
        f = self.ok("POST", "/datagov/regulation/finding", {"clause_id": md4["id"], "description": "Saklama süreleri belirlenmedi"})
        self.assertTrue(f["finding_id"])
        self.assertIsNone(self.ok("GET", "/datagov/regulation?code=KVKK")["carry_over"])
        # mevzuatın yeni sürümü: md. 6 metni değişmiş
        pkg = copy.deepcopy(next(p for name, p in grc_library.packages() if (p.get("key") or name) == "kvkk-6698"))
        pkg["version"] = (pkg.get("version") or "") + "-yeni"
        pkg["sources"] = [{**s, "sha256": "0" * 64} for s in pkg.get("sources") or []]
        for cl in pkg["clauses"]:
            if cl["code"] == "md. 6":
                cl["text"] = (cl.get("text") or "") + " (değişik)"
        with self.db() as db:
            grc_library.install_package(db, pkg, None)
        data = self.ok("GET", "/datagov/regulation?code=KVKK")
        self.assertTrue(data["standard"]["version"].endswith("-yeni"))
        self.assertEqual(data["carry_over"]["available"], 2)
        self.assertEqual(self.article("md. 4", data)["open_findings"], 1)                  # bulgu tüm sürümlerden sayılır
        self.assertIsNone(self.article("md. 4", data)["assessment"])
        self.assertEqual(self.call("POST", "/datagov/regulation/carry-over", {"code": "KVKK"},
                                   app=self.make(role="VIEWER", user="izleyici"))[0], 403)
        self.assertEqual(self.ok("POST", "/datagov/regulation/carry-over", {"code": "KVKK"})["carried"], 2)
        self.assertEqual(self.ok("POST", "/datagov/regulation/carry-over", {"code": "KVKK"})["carried"], 0)
        data = self.ok("GET", "/datagov/regulation?code=KVKK")
        self.assertIsNone(data["carry_over"])
        md4n, md6n = self.article("md. 4", data), self.article("md. 6", data)
        self.assertEqual((md4n["assessment"]["status"], md4n["assessment"]["owner"], md4n["reassess"]),
                         ("partial", "kvkk.sorumlusu", []))
        self.assertTrue(md4n["assessment"]["carried_from_id"] == md4["id"] and md4n["id"] != md4["id"])
        self.assertTrue(any("metni bu sürümde değişti" in x for x in md6n["reassess"]))
        hist = self.ok("GET", f"/datagov/regulation/clauses/{md4n['id']}/history")
        self.assertEqual([h["event"] for h in hist], ["carry_over", "assess"])


class YapayZeka(Ortak):
    """KVY-AN-40, KVY-AN-41."""

    def system(self, **extra):
        return self.ok("POST", "/ai_systems", {"name": "Çağrı yönlendirme", "purpose": "Müşteri çağrısını sınıflandırma",
                                               "role": "deployer", "source_type": "in_house", "lifecycle": "pilot",
                                               "uses_personal_data": 1, "automated_decision": 1, "owner": "yz.sahibi",
                                               "human_oversight": "Temsilci yönlendirmeyi değiştirebilir", **extra})["id"]

    def test_etkin_faaliyet_ve_onayli_vked(self):
        aid = self.activity()
        sid = self.system(activity_id=aid)
        gaps = self.gaps(f"/ai_systems/{sid}/context")
        self.assertIn("etkin değil", gaps["activity"]["text"])
        self.ok("PATCH", f"/processing_activities/{aid}", {"status": "active"})
        did = self.ok("POST", "/dpias", {"activity_id": aid, "title": "VKED", "decision": "proceed_with_measures"})["id"]
        self.ok("PATCH", f"/ai_systems/{sid}", {"dpia_id": did})
        gaps = self.gaps(f"/ai_systems/{sid}/context")
        self.assertNotIn("activity", gaps)
        self.assertIn("onaylı değil", gaps["dpia"]["text"])
        # "İşleme yapılmamalı" kararlı onaylı VKED yüksek önemli açık
        bad = self.approve_dpia(aid, "do_not_proceed")
        self.ok("PATCH", f"/ai_systems/{sid}", {"dpia_id": bad})
        gaps = self.gaps(f"/ai_systems/{sid}/context")
        self.assertEqual(gaps["dpia_do_not_proceed"]["severity"], "high")
        self.assertNotIn("dpia", gaps)

    def test_yasakli_sinif_ve_yeniden_siniflandirma(self):
        sid = self.system(lifecycle="idea")
        self.ok("POST", f"/ai_systems/{sid}/classify", {"answers": {"prohibited": ["manipulation"]}})
        self.assertEqual(self.notified("ai.prohibited"), [])                       # fikir aşamasında bildirim yok
        err = self.call("PATCH", f"/ai_systems/{sid}", {"lifecycle": "pilot"})
        self.assertEqual(err[0], 400)
        self.assertIn("Tüzük md. 5", err[1]["error"])
        self.ok("PATCH", f"/ai_systems/{sid}", {"lifecycle": "retired"})
        # kullanımdaki sistem yasaklı çıkarsa kendiliğinden kalkmaz; bildirim gider
        live = self.system(lifecycle="production", technical_owner="yz.teknik")
        self.ok("POST", f"/ai_systems/{live}/classify", {"answers": {"prohibited": ["social_scoring"]}})
        self.assertEqual(self.ok("GET", f"/ai_systems/{live}")["lifecycle"], "production")
        self.assertTrue({"yz.sahibi", "yz.teknik"} <= set(self.notified("ai.prohibited")))
        self.assertEqual(self.gaps(f"/ai_systems/{live}/context")["prohibited"]["severity"], "critical")
        self.ok("PATCH", f"/ai_systems/{live}", {"review_date": day(30)})                 # aşama değişmeyen düzenleme serbest
        # sınıfı etkileyen alan değişince yeniden sınıflandırma istenir
        ok = self.system()
        self.ok("POST", f"/ai_systems/{ok}/classify", {"answers": {}})
        self.assertNotIn("reclassify", self.gaps(f"/ai_systems/{ok}/context"))
        self.ok("PATCH", f"/ai_systems/{ok}", {"purpose": "Kredi başvurusunu ön puanlama", "review_date": day(30)})
        self.ok("PATCH", f"/ai_systems/{ok}", {"uses_special_data": 1})
        s = self.ok("GET", f"/ai_systems/{ok}")
        self.assertEqual(s["reclassify_reason"], "amaç değişti; özel nitelikli veri değişti")
        self.assertNotEqual(s["risk_class"], "unassessed")                                # sınıf silinmez
        self.assertEqual(self.gaps(f"/ai_systems/{ok}/context")["reclassify"]["severity"], "high")
        self.assertEqual(self.call("PATCH", f"/ai_systems/{ok}", {"reclassify_reason": None})[0], 400)   # salt okunur
        self.ok("POST", f"/ai_systems/{ok}/classify", {"answers": {"annex_iii": ["credit"]}})
        self.assertIsNone(self.ok("GET", f"/ai_systems/{ok}")["reclassify_reason"])


if __name__ == "__main__":
    unittest.main()
