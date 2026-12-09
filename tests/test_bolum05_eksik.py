"""Bölüm 05 (kontrol ve uyum) [Eksik] açık noktaları, K-067: kütüphane ilişki türleri, kontrol sahibi / uygulayıcı /
devralan kullanıcı denetimi, açık görevlerin yeniden atanması, tasarım değerlendirmesi, "dönemde işlem yok" gerekçesi,
olaya bağlı görev koşulu, görevi yeniden açma, örnekleme, birinci hat sonuçları ve istisnalar panoda, veri kalitesi
kaynağı, değişiklik incelemesi ve gözden geçirme hatırlatması, yükümlülük durumu, istisna süre sonu takibi, okundu beyanı
hatırlatması ve yeni katılanlar, erişim gözden geçirmesi, platform erişimi özeti, izlenebilirlikte yükümlülük ve istisna,
aylık gösterge görüntüsü ve dış denetçinin süzülmüş uyum görünümü. Veriler sentetiktir."""
import json
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from test_istisna_erisim import IstisnaBase
from test_izlenebilirlik import IzBase
from test_kisiler import KisiBase
from test_tedarik import Base
from test_veri_kalitesi import KaliteBase

from tedarik import notify
from tedarik.db import one
from tedarik.modules import access_reviews as A, compliance as C, grc as G

ROOT = Path(__file__).resolve().parent.parent


def day(n):
    return (date.today() + timedelta(days=n)).isoformat()


def ago(days):
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


class Yardim:
    def policy(self, code, value, expect=200):
        item = next(p for p in self.ok("GET", "/policies?limit=500") if p["code"] == code)
        status, reply = self.call("PATCH", f"/policies/{item['id']}", {"change_reason": "Test değişikliği gerekçesi",
                                                                       "value_json": json.dumps(value)})
        self.assertEqual(status, expect, reply)

    def sent(self, event):
        with self.db() as db:
            return [(r["username"], r["subject"]) for r in db.execute(
                "SELECT username, subject FROM tdr_notifications WHERE event=? AND channel='email' ORDER BY id",
                (event,)).fetchall()]

    def health(self, key, app=None):
        return next(c for c in self.ok("GET", "/health-check", app=app)["checks"] if c["key"] == key)

    def event_control(self, **extra):
        data = {"name": "Yeni personel erişim onayı", "owner": "ayse", "frequency": "on_demand", "task_trigger": "event",
                "task_condition": "Her yeni personel girişinde", **extra}
        return self.ok("POST", "/controls", data)["id"]

    def start(self, control_id, note, app):
        status, task = self.call("POST", f"/controls/{control_id}/tasks", {"trigger_note": note}, app=app)
        self.assertEqual(status, 201, task)
        return task


# ------------------------------------------------------------------ KNT-AN-03, KNT-AN-04: standart kütüphanesi

class Kutuphane(Base):
    def test_resmi_iliskilerin_turu_ekranda_soylenir(self):
        """KNT-AN-03: NIST SP 800-53 paketindeki resmî ilişkilerin tamamı "İlgili"; ekran bunu türleriyle bilir."""
        lib = self.ok("GET", "/standards/library")
        by = {p["key"]: p for p in lib["packages"]}
        nist = by["nist-sp800-53"]
        self.assertGreater(nist["links"], 0)
        self.assertEqual(nist["link_types"], {"related": nist["links"]})
        self.assertIn("çapraz eşleme", lib["crosswalk_note"])
        self.assertIn("Eşdeğer", lib["crosswalk_note"])

    def test_kutuphane_listesi_kvkk_ve_gdpr_icerir(self):
        """KNT-AN-04: kütüphanedeki dört paket; K-023 metni K-033'e atıf verir, kılavuz listesi günceldir."""
        lib = self.ok("GET", "/standards/library")
        self.assertEqual({p["key"] for p in lib["packages"]}, {"nist-sp800-53", "nist-csf-2", "kvkk-6698", "gdpr-2016-679"})
        decisions = (ROOT / "docs" / "KARARLAR.md").read_text(encoding="utf-8")
        k023 = decisions.split("## K-023 ", 1)[1].split("\n## ", 1)[0]
        self.assertIn("K-033", k023)
        guide = (ROOT / "tedarik" / "data" / "kilavuz" / "22-uyum-ve-denetim.md").read_text(encoding="utf-8")
        section = guide.split("## Standart kütüphanesi ve çapraz eşleme", 1)[1].split("\n## ", 1)[0]
        for name in ("NIST SP 800-53", "NIST CSF 2.0", "KVKK", "GDPR"):
            self.assertIn(name, section)
        # paket dosyaları kütüphanenin söylediği dört paket
        self.assertEqual(sorted(p.name for p in (ROOT / "tedarik" / "data" / "standards").glob("*.json.gz")),
                         ["gdpr-2016-679.json.gz", "kvkk-6698.json.gz", "nist-csf-2.json.gz", "nist-sp800-53r5.json.gz"])


# ------------------------------------------------------------------ KNT-AN-06, KNT-AN-14: kişi denetimi (yerel oturum)

class KontrolKisileri(KisiBase):
    def test_sahip_ve_uygulayici_gorev_yazabilen_kullanici(self):
        """KNT-AN-06: sahip ve uygulayıcı, görev yazabilen rolde etkin kullanıcı olmalı."""
        err = self.rejected("POST", "/controls", {"name": "Yedek doğrulaması", "owner": "izleyici"})
        self.assertIn("kontrol görevi yazabilen", err)
        self.assertIn("Kontrol sahibi", err)
        err = self.rejected("POST", "/controls", {"name": "Yedek doğrulaması", "owner": "ayse.kaya", "performer": "eski.calisan"})
        self.assertIn("devre dışı", err)
        ctl = self.create("controls", {"name": "Yedek doğrulaması", "owner": "ayse.kaya", "performer": "ali.v1"})
        self.assertEqual((ctl["owner"], ctl["performer"]), ("ayse.kaya", "ali.v1"))
        self.assertIn("Uygulayıcı", self.rejected("PATCH", f"/controls/{ctl['id']}", {"performer": "izleyici"}))
        # kişi sonradan rol değiştirse de kişi alanına dokunmayan düzenleme reddedilmez
        self.request_ok("PATCH", f"/users/{self.users['ali.v1']['id']}", {"role": "VIEWER"})
        self.request_ok("PATCH", f"/controls/{ctl['id']}", {"name": "Günlük yedek doğrulaması"})
        # politika boş liste: rol denetimi kapanır (kişinin kullanıcı olması yine denetlenir)
        status, reply = self.set_policy("control_task.person_roles", [])
        self.assertEqual(status, 200, reply)
        self.request_ok("PATCH", f"/controls/{ctl['id']}", {"performer": "izleyici"})
        self.assertEqual(self.set_policy("control_task.person_roles", ["MISAFIR"])[0], 400)

    def test_devir_ve_olay_gorevi_yetkili_kisiye(self):
        """KNT-AN-14: görevi devralan ve olaya bağlı görevi yapacak kişi görev yazabilen etkin kullanıcı olmalı."""
        ctl = self.create("controls", {"name": "Yeni personel erişimi", "owner": "ayse.kaya", "frequency": "on_demand",
                                       "task_trigger": "event", "task_condition": "Her yeni personelde"})
        task = self.request_ok("POST", f"/controls/{ctl['id']}/tasks", {"trigger_note": "Yeni personel: PRS-1"})
        err = self.rejected("POST", f"/control_tasks/{task['id']}/assign", {"assignee": "izleyici", "note": "Vardiya"})
        self.assertIn("Görevi devralacak kişi", err)
        self.assertIn("kontrol görevi yazabilen", err)
        self.assertIn("devre dışı", self.rejected("POST", f"/control_tasks/{task['id']}/assign",
                                                  {"assignee": "eski.calisan", "note": "Vardiya"}))
        done = self.request_ok("POST", f"/control_tasks/{task['id']}/assign", {"assignee": "ali.v1", "note": "Vardiya"})
        self.assertEqual(done["assignee"], "ali.v1")
        err = self.rejected("POST", f"/controls/{ctl['id']}/tasks", {"trigger_note": "Yeni personel: PRS-2",
                                                                    "assignee": "izleyici"})
        self.assertIn("Görevi yapacak kişi", err)


# ------------------------------------------------------------------ KNT-AN-07, 13, 15, 16: kontrol görevleri

class GorevKurallari(Yardim, Base):
    def setUp(self):
        super().setUp()
        self.ayse = self.make(role="SUPPLIER_MANAGER", user="ayse")
        self.mehmet = self.make(role="UNIT_USER", user="mehmet")

    def task(self, task_id):
        return self.ok("GET", f"/control_tasks/{task_id}")

    def test_sahip_ve_uygulayici_degisince_acik_gorevler_gecer(self):
        """KNT-AN-07: açık görev yeni varsayılan kişiye, onaylayıcı yeni sahibe geçer; elle devir korunur; geçmişe yazılır."""
        k = self.event_control(name="Değişiklik onayı", performer="mehmet")
        t1, t2, t3 = (self.start(k, f"Değişiklik: DGS-{i}", self.ayse) for i in (1, 2, 3))
        self.assertEqual((t1["assignee"], t1["reviewer"]), ("mehmet", "ayse"))
        self.ok("POST", f"/control_tasks/{t2['id']}/assign", {"assignee": "zeynep", "note": "Vardiya"}, app=self.ayse)
        self.ok("POST", f"/control_tasks/{t3['id']}/perform", {"result": "effective", "population": 1}, app=self.mehmet)
        self.ok("PATCH", f"/controls/{k}", {"performer": "can", "owner": "selin"})
        self.assertEqual((self.task(t1["id"])["assignee"], self.task(t1["id"])["reviewer"]), ("can", "selin"))
        self.assertEqual((self.task(t2["id"])["assignee"], self.task(t2["id"])["reviewer"]), ("zeynep", "selin"))
        third = self.task(t3["id"])
        self.assertEqual((third["status"], third["assignee"], third["reviewer"]), ("submitted", "mehmet", "selin"))
        history = self.ok("GET", f"/control_tasks/{t1['id']}/context")["history"]
        moved = [h for h in history if h["method"] == "ASSIGN"]
        self.assertEqual(len(moved), 1)
        self.assertIn("kontrolün sahibi / uygulayıcısı değişti", moved[0]["description"])
        self.assertIn("can", [u for u, _ in self.sent("control_task.assigned")])
        self.assertIn(t3["id"], [t["id"] for t in self.ok("GET", "/my-work", app=self.make(user="selin"))
                                 ["control_tasks_to_review"]])
        # politika kapalı: görevler olduğu gibi kalır
        self.policy("control_task.reassign_on_change", False)
        self.ok("PATCH", f"/controls/{k}", {"performer": "mehmet"})
        self.assertEqual(self.task(t1["id"])["assignee"], "can")
        self.policy("control_task.reassign_on_change", "evet", expect=400)

    def test_donemde_islem_yok_gerekce_ister(self):
        """KNT-AN-13: "Dönemde işlem yok" sonucu kısa gerekçe ister; zorunlu sonuçlar politikadadır."""
        k = self.event_control()
        t = self.start(k, "Yeni personel: PRS-7", self.ayse)
        self.assertEqual(self.ok("GET", f"/control_tasks/{t['id']}/context")["note_required"],
                         ["exceptions", "not_performed", "not_applicable"])
        status, err = self.call("POST", f"/control_tasks/{t['id']}/perform", {"result": "not_applicable"}, app=self.ayse)
        self.assertEqual(status, 400)
        self.assertIn("Dönemde neden işlem olmadığını", err["error"])
        done = self.ok("POST", f"/control_tasks/{t['id']}/perform",
                       {"result": "not_applicable", "notes": "Bu ay işe giren personel yok"}, app=self.ayse)
        self.assertEqual((done["status"], done["notes"]), ("completed", "Bu ay işe giren personel yok"))
        self.policy("control_task.note_required_results", ["exceptions"])
        t2 = self.start(k, "Yeni personel: PRS-8", self.ayse)
        self.assertEqual(self.ok("POST", f"/control_tasks/{t2['id']}/perform", {"result": "not_applicable"},
                                 app=self.ayse)["status"], "completed")
        self.policy("control_task.note_required_results", ["bilinmeyen"], expect=400)

    def test_olaya_bagli_gorev_yalniz_gorev_uretimi_acik_kontrolde(self):
        """KNT-AN-15: görev üretimi kapalı kontrolde olaya bağlı görev başlatılmaz; politika bunu açabilir."""
        manual = self.ok("POST", "/controls", {"name": "Elle yapılan kontrol", "owner": "ayse"})["id"]
        self.assertFalse(self.ok("GET", f"/controls/{manual}/context")["event_task_allowed"])
        status, err = self.call("POST", f"/controls/{manual}/tasks", {"trigger_note": "Olay: OLY-1"}, app=self.ayse)
        self.assertEqual(status, 409)
        self.assertIn("görev üretimi kapalı", err["error"])
        self.assertTrue(self.ok("GET", "/control_tasks/board?view=all")["event_requires_trigger"])
        periodic = self.ok("POST", "/controls", {"name": "Aylık kontrol", "owner": "ayse", "frequency": "monthly",
                                                 "task_trigger": "schedule", "task_start": day(30)})["id"]
        self.assertTrue(self.ok("GET", f"/controls/{periodic}/context")["event_task_allowed"])
        self.start(periodic, "Olay: OLY-2", self.ayse)                       # dönemsel kontrolde ara olay görevi
        self.start(self.event_control(), "Olay: OLY-3", self.ayse)
        self.policy("control_task.event_requires_trigger", False)
        self.assertFalse(self.ok("GET", "/control_tasks/board?view=all")["event_requires_trigger"])
        self.start(manual, "Olay: OLY-4", self.ayse)

    def test_yonetici_tamamlanmis_gorevi_gerekceyle_yeniden_acar(self):
        """KNT-AN-16: Yönetici gerekçeyle yeniden açar; ilk icra değişmez geçmişte kalır; ikinci bulgu açılmaz."""
        k = self.event_control(name="Ayrılan personel erişimi")
        t = self.start(k, "Ayrılış: PRS-9", self.ayse)
        self.assertEqual(self.call("POST", f"/control_tasks/{t['id']}/reopen", {"reason": "Yanlış dönem kanıtı"})[0], 409)
        done = self.ok("POST", f"/control_tasks/{t['id']}/perform", {
            "result": "exceptions", "population": 4, "exceptions": 1, "notes": "Bir VPN hesabı açık kalmış; kapatıldı.",
            "raise_finding": True, "finding_severity": "medium"}, app=self.ayse)
        self.assertEqual(done["status"], "completed")
        self.assertTrue(done["can_reopen"] is False)                         # sahip açamaz
        self.assertTrue(self.ok("GET", f"/control_tasks/{t['id']}/context")["can_reopen"])
        finding = done["finding_created"]
        self.assertTrue(finding)
        reason = "Onaylanan kanıt başka döneme ait; icra yeniden yapılmalı"
        self.assertEqual(self.call("POST", f"/control_tasks/{t['id']}/reopen", {"reason": reason}, app=self.ayse)[0], 403)
        self.assertEqual(self.call("POST", f"/control_tasks/{t['id']}/reopen", {"reason": "kısa"})[0], 400)
        self.assertEqual(self.call("POST", f"/control_tasks/{t['id']}/reopen", {"reason": reason, "due_date": day(-1)})[0], 400)
        out = self.ok("POST", f"/control_tasks/{t['id']}/reopen", {"reason": reason, "due_date": day(3)})
        self.assertEqual((out["status"], out["due_date"], out["reviewed_by"], out["result"]),
                         ("returned", day(3), None, "exceptions"))
        self.assertEqual(len(out["reopenings"]), 1)
        first = out["reopenings"][0]
        self.assertEqual((first["reason"], first["reopened_by"], first["previous"]["result"], first["previous"]["reviewed_by"],
                          first["previous"]["exceptions"]), (reason, "dev", "exceptions", "ayse", 1))
        self.assertIn(t["id"], [x["id"] for x in self.ok("GET", "/my-work", app=self.ayse)["control_tasks"]])
        self.assertIn("ayse", [u for u, s in self.sent("control_task.assigned") if "yeniden açıldı" in s])
        again = self.ok("POST", f"/control_tasks/{t['id']}/perform", {
            "result": "exceptions", "population": 4, "exceptions": 1, "notes": "Doğru dönemin listesi eklendi.",
            "raise_finding": True}, app=self.ayse)
        self.assertEqual((again["status"], again["finding_id"]), ("completed", finding))
        with self.db() as db:
            self.assertEqual(one(db, "SELECT COUNT(*) AS n FROM tdr_findings WHERE control_id=?", (k,))["n"], 1)
        self.assertIn("REOPEN", [h["method"] for h in again["history"]])
        with self.db() as db, self.assertRaises(Exception):                 # ilk icra değişmez kayıttır
            db.execute("UPDATE tdr_control_task_reopenings SET reason='x'")
        self.assertEqual(self.call("POST", "/control_task_reopenings", {"task_id": t["id"]})[0], 404)   # API'den yazılmaz


# ------------------------------------------------------------------ KNT-AN-08, KNT-AN-18: denetçi testi

class TestKaydi(Yardim, Base):
    def setUp(self):
        super().setUp()
        self.auditor = self.make(role="AUDITOR", user="can")
        self.ayse = self.make(role="SUPPLIER_MANAGER", user="ayse")

    def test_tasarim_ve_isleyis_ayri_kaydedilir(self):
        """KNT-AN-08: tasarım değerlendirmesi ayrı alandır; yetersiz tasarım gerekçe ister ve bulgu açar."""
        k = self.ok("POST", "/controls", {"name": "Yedek geri yükleme testi", "owner": "ayse"})["id"]
        body = {"control_id": k, "status": "pass"}
        self.assertEqual(self.call("POST", "/executions", {**body, "design_result": "iyi"}, app=self.auditor)[0], 400)
        status, err = self.call("POST", "/executions", {**body, "design_result": "deficient"}, app=self.auditor)
        self.assertEqual(status, 400)
        self.assertIn("Tasarım yetersizse", err["error"])
        ok = self.ok("POST", "/executions", {**body, "design_result": "effective", "details": "Tasarım ve işleyiş uygun"},
                     app=self.auditor)
        self.assertIsNone(ok["finding_id"])
        x = self.ok("GET", f"/executions/{ok['execution_id']}")
        self.assertEqual((x["status"], x["design_result"]), ("pass", "effective"))
        bad = self.ok("POST", "/executions", {**body, "design_result": "deficient",
                                              "details": "Geri yükleme adımı prosedürde tanımsız"}, app=self.auditor)
        self.assertIn("kontrol tasarımı yetersiz", self.ok("GET", f"/findings/{bad['finding_id']}")["title"])
        ctx = self.ok("GET", f"/controls/{k}/context")
        self.assertEqual([(e["status"], e["design_result"]) for e in ctx["executions"]],
                         [("pass", "deficient"), ("pass", "effective")])
        legacy = self.ok("POST", "/executions", {**body, "details": "Eski biçim"}, app=self.auditor)   # alan isteğe bağlı
        self.assertIsNone(self.ok("GET", f"/executions/{legacy['execution_id']}")["design_result"])

    def test_populasyon_rastgele_secim_ve_onerilen_buyukluk(self):
        """KNT-AN-18: dönem aralığındaki tüm icralar, önerilen örnek büyüklüğü, dondurulan aralık / yöntem / onaylayan."""
        k = self.event_control(name="Değişiklik onayı", performer="mehmet")
        mehmet = self.make(role="UNIT_USER", user="mehmet")
        done = []
        for i in range(3):
            t = self.start(k, f"Değişiklik: DGS-{i}", self.ayse)
            self.ok("POST", f"/control_tasks/{t['id']}/perform", {"result": "effective", "population": 2}, app=mehmet)
            done.append(self.ok("POST", f"/control_tasks/{t['id']}/review", {"decision": "approve"}, app=self.ayse)["id"])
        self.start(k, "Değişiklik: açık", self.ayse)                                 # açık görev popülasyona girmez
        pop = self.ok("GET", f"/controls/{k}/population?from={day(-30)}&to={day(0)}", app=self.auditor)
        self.assertEqual((pop["population"], pop["suggested"], pop["by_result"]), (3, 3, {"effective": 3}))
        self.assertEqual(sorted(t["id"] for t in pop["items"]), sorted(done))
        self.assertEqual(self.ok("GET", f"/controls/{k}/population?from={day(-30)}&to={day(-10)}", app=self.auditor)
                         ["population"], 0)
        self.assertEqual(self.call("GET", f"/controls/{k}/population?from={day(0)}&to={day(-5)}", app=self.auditor)[0], 400)
        sampling = {"from": day(-30), "to": day(0), "method": "random"}
        base = {"control_id": k, "status": "pass", "details": "Örneklem uygun", "task_ids": [done[0]]}
        self.assertEqual(self.call("POST", "/executions", {**base, "sampling": {**sampling, "method": "her"}},
                                   app=self.auditor)[0], 400)
        self.assertEqual(self.call("POST", "/executions", {**base, "sampling": {**sampling, "to": day(-10)}},
                                   app=self.auditor)[0], 400)                        # seçilen icra aralıkta değil
        self.assertEqual(self.call("POST", "/executions", {**base, "task_ids": done[:2], "sample_size": 1,
                                                          "sampling": sampling}, app=self.auditor)[0], 400)
        out = self.ok("POST", "/executions", {**base, "sampling": sampling}, app=self.auditor)
        self.assertIn("önerilen büyüklüğün", out["sample_warning"])
        x = self.ok("GET", f"/executions/{out['execution_id']}/context", app=self.auditor)
        frozen = x["provenance"]["sampling"]
        self.assertEqual((frozen["population"], frozen["suggested"], frozen["selected"], frozen["method"],
                          frozen["below_suggested"]), (3, 3, 1, "random", True))
        self.assertEqual(x["sample_size"], 1)                               # örnek büyüklüğü seçilen icradan
        sampled = x["provenance"]["sampled_tasks"][0]
        self.assertEqual((sampled["performed_by"], sampled["reviewed_by"]), ("mehmet", "ayse"))
        self.assertTrue(sampled["reviewed_at"])
        full = self.ok("POST", "/executions", {**base, "task_ids": done, "sampling": {**sampling, "method": "judgmental"}},
                       app=self.auditor)
        self.assertNotIn("sample_warning", full)
        # sıklığa göre önerilen büyüklük politikadadır
        sizes = {"daily": 25, "weekly": 10, "monthly": 2, "quarterly": 2, "semiannual": 1, "yearly": 1, "on_demand": 2}
        self.policy("control_test.sample_sizes", sizes)
        self.assertEqual(self.ok("GET", f"/controls/{k}/population?from={day(-30)}&to={day(0)}", app=self.auditor)
                         ["suggested"], 2)
        self.policy("control_test.sample_sizes", {"daily": 25}, expect=400)


# ------------------------------------------------------------------ KNT-AN-19, KNT-AN-30: birinci hat ve istisna panoda

class BirinciHatVeIstisna(Yardim, IstisnaBase):
    def test_son_donem_icrasi_ve_istisnali_icra_uyarisi(self):
        """KNT-AN-19: Uyum Panosunda son dönem icra sonucu; testi geciken kontrolde istisnalı icra denetçiye uyarıdır."""
        self.ok("PATCH", f"/controls/{self.ctl}", {"frequency": "monthly", "task_trigger": "event"})
        ayse = self.make(role="SUPPLIER_MANAGER", user="ayse")
        t = self.start(self.ctl, "Olay: yeni sunucu", ayse)
        self.ok("POST", f"/control_tasks/{t['id']}/perform", {"result": "exceptions", "population": 10, "exceptions": 1,
                                                             "notes": "Bir yönetici hesabında MFA kapalı"}, app=ayse)
        d = self.ok("GET", "/grc/compliance")
        row = next(k for k in d["controls"] if k["id"] == self.ctl)
        self.assertEqual((row["task_result"]["id"], row["task_result"]["result"]), (t["id"], "exceptions"))
        self.assertEqual(row["test"]["state"], "never")
        self.assertEqual([a["id"] for a in row["task_alerts"]], [t["id"]])
        self.assertEqual(d["task_warnings"], 1)
        other = next(k for k in d["controls"] if k["id"] == self.ctl2)
        self.assertEqual((other["task_result"], other["task_alerts"]), (None, []))
        # test kaydedilince eski istisnalı icra uyarı olmaktan çıkar
        self.ok("POST", "/executions", {"control_id": self.ctl, "status": "pass", "details": "Düzeltme doğrulandı"},
                app=self.make(role="AUDITOR", user="can"))
        row = next(k for k in self.ok("GET", "/grc/compliance")["controls"] if k["id"] == self.ctl)
        self.assertEqual((row["task_alerts"], row["task_result"]["result"]), ([], "exceptions"))

    def test_istisnali_kontrol_panoda_ve_izlenebilirlikte_isaretli(self):
        """KNT-AN-30: geçerli istisna Uyum Panosunda, yükümlülük durumunda ve izlenebilirlikte ayrı işaretlenir."""
        std = self.ok("POST", "/standards", {"code": "STD-X", "name": "Sentetik X", "version": "1"})["id"]
        cl = self.ok("POST", "/clauses", {"standard_id": std, "code": "9.1", "title": "Kimlik doğrulama"})["id"]
        self.ok("POST", f"/controls/{self.ctl}/links", {"clauses": [cl]})
        self.ok("POST", "/executions", {"control_id": self.ctl, "status": "pass", "details": "MFA etkin"},
                app=self.make(role="AUDITOR", user="can"))
        ex = self.create()
        self.assertEqual(self.ok("GET", "/grc/compliance")["with_exceptions"], 0)          # talep geçerli istisna değil
        self.approve(ex)
        code = self.ok("GET", f"/policy_exceptions/{ex}")["code"]
        d = self.ok("GET", "/grc/compliance")
        row = next(k for k in d["controls"] if k["id"] == self.ctl)
        self.assertEqual(([e["code"] for e in row["exceptions"]], d["with_exceptions"]), ([code], 1))
        state = self.ok("GET", f"/obligations/{self.obl}/context")
        self.assertEqual((state["state"], state["base_state"]), ("exception", "compliant"))
        trace = self.ok("GET", f"/standards/{std}/traceability")
        self.assertEqual([e["code"] for e in trace["rows"][0]["exceptions"]], [code])
        self.assertEqual([e["code"] for e in trace["rows"][0]["controls"][0]["exceptions"]], [code])
        self.assertEqual(trace["summary"]["with_exceptions"], 1)


# ------------------------------------------------------------------ KNT-AN-21: veri kalitesi kaynağı

class VeriKalitesiKaynagi(KaliteBase):
    def test_veri_kalitesi_sonucu_ayri_kaynak(self):
        """KNT-AN-21: kontrole bağlı kalite kuralının sonucu "veri kalitesi" kaynağıyla yazılır, denetçi testi sayılmaz."""
        control = self.ok("POST", "/controls", {"name": "Müşteri e-posta tamlığı", "owner": "kontrol.sahibi",
                                                "criticality": "high"})["id"]
        rid = self.rule("musteri", "eposta", control_id=control, owner="veri.sahibi")
        self.result(rid, checked=10, failed=0)
        self.result(rid, checked=10, failed=6)
        ctx = self.ok("GET", f"/controls/{control}/context")
        self.assertEqual([e["source"] for e in ctx["executions"]], ["data_quality", "data_quality"])
        self.assertEqual(ctx["executions"][0]["status"], "fail")
        status, err = self.call("POST", "/executions", {"control_id": control, "status": "pass", "source": "data_quality",
                                                        "details": "elle"})
        self.assertEqual(status, 400)
        self.assertIn("Sistem kaynaklı", err["error"])
        meta = self.ok("GET", "/metadata")["resources"]["executions"]
        source = next(f for f in meta["fields"] if f["name"] == "source")
        self.assertIn("data_quality", [o["value"] for o in source["options"]])
        self.assertIn("Veri kalitesi", next(o["label"] for o in source["options"] if o["value"] == "data_quality"))


# ------------------------------------------------------------------ KNT-AN-23, KNT-AN-24: değişiklik incelemesi

class YukumlulukIncelemesi(Yardim, Base):
    def setUp(self):
        super().setUp()
        self.k1 = self.ok("POST", "/controls", {"name": "Kayıt saklama kontrolü", "owner": "ayse"})["id"]
        self.k2 = self.ok("POST", "/controls", {"name": "Arşiv erişim kontrolü", "owner": "mehmet"})["id"]
        self.k3 = self.ok("POST", "/controls", {"name": "Bağlı olmayan kontrol", "owner": "zeynep"})["id"]
        self.obl = self.ok("POST", "/obligations", {"title": "Elektronik kayıtların saklanması", "source_type": "communique",
                                                    "source": "Sentetik tebliğ", "article": "Madde 5", "owner": "nur",
                                                    "review_date": day(60)})["id"]
        self.ok("POST", f"/obligations/{self.obl}/links", {"controls": [self.k1, self.k2]})

    def test_degisiklik_incelemesi_kendi_olay_turuyle(self):
        """KNT-AN-23: değişiklik incelemesi bildirimi istisna talebi değil, kendi olay türüdür."""
        self.assertIn("obligation.change_review", notify.EVENTS)
        self.ok("POST", f"/obligations/{self.obl}/change-review", {"note": "Tebliğ değişti; yürürlük 2027-01-01"})
        self.assertEqual([u for u, _ in self.sent("obligation.change_review")], ["nur"])
        self.assertEqual(self.sent("exception.requested"), [])

    def test_incelemeyi_tamamla(self):
        """KNT-AN-24: inceleme sonuçlandırılır (sonuç, etkilenen kontroller, yürürlük); özette ve İşlerim'de izlenir."""
        self.assertEqual(self.call("POST", f"/obligations/{self.obl}/complete-review",
                                   {"applicability": "applicable", "note": "Değişiklik yok, sürüyor"})[0], 409)
        self.ok("POST", f"/obligations/{self.obl}/change-review", {"note": "Saklama süresi değişiyor"})
        summary = self.ok("GET", "/obligations/summary")
        self.assertEqual((summary["counts"]["under_review"], [o["id"] for o in summary["under_review"]]), (1, [self.obl]))
        self.assertNotIn(self.obl, [o["id"] for o in summary["items"]])
        nur = self.make(role="COMPLIANCE", user="nur")
        self.assertEqual([o["id"] for o in self.ok("GET", "/my-work", app=nur)["obligation_reviews"]], [self.obl])
        url = f"/obligations/{self.obl}/complete-review"
        note = "Saklama süresi 10 yıla çıktı; kontrol adımı güncellenecek"
        self.assertEqual(self.call("POST", url, {"applicability": "under_review", "note": note})[0], 400)
        self.assertEqual(self.call("POST", url, {"applicability": "applicable", "note": "kısa"})[0], 400)
        status, err = self.call("POST", url, {"applicability": "applicable", "note": note, "control_ids": [self.k3]})
        self.assertEqual(status, 400)
        self.assertIn("eşli kontrollerden", err["error"])
        self.assertEqual(self.call("POST", url, {"applicability": "applicable", "note": note, "control_ids": [self.k1]},
                                   app=self.make(role="AUDITOR", user="denetci"))[0], 403)        # ikinci hat işi
        out = self.ok("POST", url, {"applicability": "applicable", "note": note, "effective_date": day(20),
                                    "review_date": day(365), "control_ids": [self.k1]}, app=nur)
        self.assertEqual((out["applicability"], out["effective_date"], out["review_date"]),
                         ("applicable", day(20), day(365)))
        self.assertEqual([r["method"] for r in out["reviews"]], ["REVIEW_COMPLETE", "CHANGE_REVIEW"])
        self.assertEqual(out["reviews"][0]["changes"]["affected_controls"],
                         [self.ok("GET", f"/controls/{self.k1}")["code"]])
        owners = [u for u, s in self.sent("obligation.change_review") if "kontrolünüzü etkiliyor" in s]
        self.assertEqual(owners, ["ayse"])
        self.assertEqual(self.ok("GET", "/obligations/summary")["counts"]["under_review"], 0)
        self.assertEqual(self.ok("GET", "/my-work", app=nur)["obligation_reviews"], [])

    def test_gozden_gecirme_tarihi_hatirlatmasi(self):
        """KNT-AN-24: gözden geçirme tarihi yaklaşınca ve geçince sahibine (aşama başına bir kez) hatırlatma gider."""
        self.ok("PATCH", f"/obligations/{self.obl}", {"review_date": day(5)})
        with self.db() as db:
            self.assertEqual(C.obligation_reminders(db, self.app), 1)
            self.assertEqual(C.obligation_reminders(db, self.app), 0)
        self.assertEqual(self.sent("obligation.change_review")[0][0], "nur")
        self.assertIn("yaklaştı", self.sent("obligation.change_review")[0][1])
        nur = self.make(role="COMPLIANCE", user="nur")
        self.assertEqual([o["id"] for o in self.ok("GET", "/my-work", app=nur)["obligation_reviews"]], [self.obl])
        self.assertEqual(self.health("obligations_review_overdue")["count"], 0)
        with self.db() as db:
            db.execute("UPDATE tdr_obligations SET review_date=? WHERE id=?", (day(-1), self.obl))
            self.assertEqual(C.obligation_reminders(db, self.app), 1)
        self.assertIn("tarihi geçti", self.sent("obligation.change_review")[-1][1])
        self.assertEqual(self.health("obligations_review_overdue")["count"], 1)
        self.assertEqual([o["id"] for o in self.ok("GET", "/obligations/summary")["review_overdue"]], [self.obl])
        self.policy("obligation.review_warning_days", 0, expect=400)


# ------------------------------------------------------------------ KNT-AN-25: yükümlülük uyum durumu

class YukumlulukDurumu(Yardim, IstisnaBase):
    def setUp(self):
        super().setUp()
        self.auditor = self.make(role="AUDITOR", user="can")
        self.k1 = self.ok("POST", "/controls", {"name": "Aylık log incelemesi", "owner": "ayse", "frequency": "monthly"})["id"]
        self.k2 = self.ok("POST", "/controls", {"name": "Aylık yetki incelemesi", "owner": "ayse", "frequency": "monthly"})["id"]
        self.o = self.ok("POST", "/obligations", {"title": "Erişim kayıtlarının izlenmesi", "source_type": "regulation",
                                                  "source": "Sentetik yönetmelik", "article": "Madde 12"})["id"]
        self.ok("POST", f"/obligations/{self.o}/links", {"controls": [self.k1, self.k2]})

    def execute(self, control, status="pass", days=0):
        body = {"control_id": control, "status": status, "details": "Sentetik test"}
        if days:
            body["executed_at"] = ago(days)
        self.ok("POST", "/executions", body, app=self.auditor)

    def state(self):
        return self.ok("GET", f"/obligations/{self.o}/context")

    def test_eski_test_degerlendirilmedi_istisna_ayri_pasif_uyarili(self):
        self.assertEqual(self.state()["state"], "not_assessed")
        self.execute(self.k1)
        self.execute(self.k2, days=60)                                           # aylık kontrolün testi gecikmiş
        s = self.state()
        self.assertEqual((s["state"], [k["id"] for k in s["stale_controls"]]), ("partial", [self.k2]))
        self.policy("obligation.stale_test_unassessed", False)
        self.assertEqual(self.state()["state"], "compliant")
        self.policy("obligation.stale_test_unassessed", True)
        self.execute(self.k1, days=45)                                            # en son sonuç da eski
        self.assertEqual(self.state()["state"], "partial")
        k3 = self.ok("POST", "/controls", {"name": "Ek kontrol", "owner": "ayse", "frequency": "monthly"})["id"]
        o2 = self.ok("POST", "/obligations", {"title": "Eski testli yükümlülük", "source_type": "regulation",
                                              "source": "Sentetik", "article": "Madde 1"})["id"]
        self.ok("POST", f"/obligations/{o2}/links", {"controls": [k3]})
        self.execute(k3, days=90)
        self.assertEqual(self.ok("GET", f"/obligations/{o2}/context")["state"], "not_assessed")
        # bağlı kontrollerin hepsi pasif: değerlendirilmedi ve ayrıca uyarılır (eskiden "Kısmen")
        for k in (self.k1, self.k2):
            self.ok("PATCH", f"/controls/{k}", {"active": 0})
        s = self.state()
        self.assertEqual((s["state"], len(s["inactive_controls"])), ("not_assessed", 2))
        for k in (self.k1, self.k2):
            self.ok("PATCH", f"/controls/{k}", {"active": 1})
            self.execute(k)
        self.assertEqual(self.state()["state"], "compliant")
        ex = self.create(subject_type="obligation", control_id=None, obligation_id=self.o)
        self.approve(ex)
        s = self.state()
        self.assertEqual((s["state"], s["base_state"]), ("exception", "compliant"))
        summary = self.ok("GET", "/obligations/summary")
        self.assertEqual(summary["counts"]["exception"], 1)
        item = next(o for o in summary["items"] if o["id"] == self.o)
        self.assertEqual((item["state"], item["exceptions"]), ("exception", 1))
        self.execute(self.k1, "fail")                                             # uyumsuzluk istisnayla örtülmez
        self.assertEqual(self.state()["state"], "non_compliant")


# ------------------------------------------------------------------ KNT-AN-29: süresi dolan istisnanın takibi

class IstisnaSureSonu(Yardim, IstisnaBase):
    def expire(self, ex_id):
        with self.db() as db:
            db.execute("UPDATE tdr_policy_exceptions SET end_date=? WHERE id=?", (day(-1), ex_id))
            return C.expire_exceptions(db)

    def test_kapanis_teyidi_ve_olay_gorevi(self):
        self.ok("PATCH", f"/controls/{self.ctl}", {"task_trigger": "event"})
        ex = self.create()
        self.approve(ex)
        self.assertEqual(self.call("POST", f"/policy_exceptions/{ex}/confirm-closure",
                                   {"note": "Gereksinim uygulanıyor"})[0], 409)              # süresi dolmadı
        self.assertEqual(self.expire(ex), 1)
        e = self.ok("GET", f"/policy_exceptions/{ex}")
        self.assertEqual(e["status"], "expired")
        task = self.ok("GET", f"/control_tasks/{e['followup_task_id']}")
        self.assertEqual((task["trigger"], task["assignee"], task["status"], task["control_id"]),
                         ("event", "ayse", "open", self.ctl))
        self.assertIn(e["code"], task["title"])
        ctx = self.ok("GET", f"/policy_exceptions/{ex}/context")
        self.assertTrue(ctx["needs_confirmation"])
        self.assertEqual(ctx["followup_task"]["id"], task["id"])
        self.assertTrue(any(u == "ayse" and "kapanış teyidi" in s for u, s in self.sent("exception.expiring")))
        ayse = self.make(role="UNIT_USER", user="ayse")
        self.assertEqual([x["id"] for x in self.ok("GET", "/my-work", app=ayse)["exceptions_to_confirm"]], [ex])
        self.assertEqual(self.health("exceptions_expired_open")["count"], 1)       # günlük iş çalıştı, madde kalır
        url = f"/policy_exceptions/{ex}/confirm-closure"
        self.assertEqual(self.call("POST", url, {"note": "MFA etkinleştirildi, ekran görüntüsü kanıtta"},
                                   app=self.make(role="UNIT_USER", user="mehmet"))[0], 403)
        self.assertEqual(self.call("POST", url, {"note": "tamam"}, app=ayse)[0], 400)
        done = self.ok("POST", url, {"note": "Eski sunucu kapatıldı; MFA tüm hesaplarda etkin"}, app=ayse)
        self.assertEqual((done["closure_confirmed_by"], done["needs_confirmation"]), ("ayse", False))
        self.assertEqual(self.call("POST", url, {"note": "Eski sunucu kapatıldı; ikinci kez"}, app=ayse)[0], 409)
        self.assertEqual(self.ok("GET", "/my-work", app=ayse)["exceptions_to_confirm"], [])
        self.assertEqual(self.health("exceptions_expired_open")["count"], 0)
        with self.db() as db:
            trail = one(db, "SELECT changes_json FROM tdr_audit_log WHERE method='CONFIRM_CLOSURE' AND object_id=?", (str(ex),))
        self.assertIn("Eski sunucu kapatıldı", trail["changes_json"])
        # teyit alanları formdan yazılamaz
        self.assertEqual(self.call("PATCH", f"/policy_exceptions/{ex}", {"closure_note": "x"})[0], 400)

    def test_gorev_uretimi_kapali_ve_yenileme_acik(self):
        ex = self.create()
        self.approve(ex)
        self.expire(ex)
        e = self.ok("GET", f"/policy_exceptions/{ex}/context")
        self.assertEqual((e["followup_task_id"], e["needs_confirmation"]), (None, True))   # görev üretimi kapalı kontrol
        renewal = self.create(renewal_of=ex, start_date=day(0), end_date=day(60))
        self.assertFalse(self.ok("GET", f"/policy_exceptions/{ex}/context")["needs_confirmation"])
        status, err = self.call("POST", f"/policy_exceptions/{ex}/confirm-closure", {"note": "Yenileme talebi açıldı"})
        self.assertEqual(status, 409)
        self.assertIn("yenileme", err["error"])
        self.assertEqual(self.health("exceptions_expired_open")["count"], 0)
        self.assertTrue(renewal)
        # politika kapalı: görev açılmaz, teyit yine istenir
        self.policy("exceptions.expiry_followup", False)
        self.ok("PATCH", f"/controls/{self.ctl2}", {"task_trigger": "event"})
        ex2 = self.create(control_id=self.ctl2)
        self.approve(ex2)
        self.expire(ex2)
        e2 = self.ok("GET", f"/policy_exceptions/{ex2}/context")
        self.assertEqual((e2["followup_task_id"], e2["needs_confirmation"]), (None, True))


# ------------------------------------------------------------------ KNT-AN-31, KNT-AN-32: okundu beyanı

class OkunduBeyani(Yardim, Base):
    def setUp(self):
        super().setUp()
        self.unit = self.ok("POST", "/org_units", {"name": "Finans"})["id"]
        self.ids = {}
        for username, role, units in (("mudur", "SUPPLIER_MANAGER", []), ("ayse", "UNIT_USER", [self.unit]),
                                      ("mehmet", "UNIT_USER", [self.unit])):
            self.ids[username] = self.ok("POST", "/users", {"username": username, "display_name": username.title(),
                                                            "role": role, "org_unit_ids": units})["id"]
        self.ok("PATCH", f"/org_units/{self.unit}", {"manager": "mudur"})
        self.doc = self.ok("POST", "/documents", {"title": "Bilgi Güvenliği Politikası", "category": "policy", "owner": "x"})["id"]
        with self.db() as db:
            db.execute("UPDATE tdr_documents SET status='published', current_revision=2 WHERE id=?", (self.doc,))
        self.camp = self.ok("POST", "/attestation_campaigns", {"title": "2026 okundu", "document_id": self.doc,
                                                               "statement": "Okudum, anladım.", "due_date": day(2),
                                                               "audience": "units"})["id"]
        self.ok("POST", f"/attestation_campaigns/{self.camp}/units", {"org_unit_ids": [self.unit]})
        self.ok("POST", f"/attestation_campaigns/{self.camp}/launch", {})

    def due(self, n):
        with self.db() as db:
            db.execute("UPDATE tdr_attestation_campaigns SET due_date=? WHERE id=?", (day(n), self.camp))

    def remind(self):
        with self.db() as db:
            return C.attestation_reminders(db, self.app)

    def test_hatirlatma_ust_bildirim_ve_kendiliginden_kapanis(self):
        """KNT-AN-31: son tarihten önce hatırlatma; gecikmede kişiye, birim yöneticisine ve açana; N gün sonra kapanış."""
        self.assertEqual(self.remind(), 2)
        self.assertEqual(self.remind(), 0)
        soon = [(u, s) for u, s in self.sent("attestation.assigned") if "yaklaşıyor" in s]
        self.assertEqual(sorted(u for u, _ in soon), ["ayse", "mehmet"])
        ayse = self.make(role="UNIT_USER", user="ayse")
        att = self.ok("GET", "/my/attestations", app=ayse)[0]["id"]
        self.ok("POST", f"/attestations/{att}/acknowledge", {"confirm": True}, app=ayse)
        self.due(-1)
        self.remind()
        late = self.sent("attestation.overdue")
        self.assertEqual(sorted(u for u, _ in late), ["dev", "mehmet", "mudur"])
        self.assertTrue(any(u == "mudur" and "Ekibinizde" in s for u, s in late))
        self.assertEqual(self.remind(), 0)
        self.policy("attestation.auto_close_days", 0)
        self.due(-40)
        self.remind()
        self.assertEqual(self.ok("GET", f"/attestation_campaigns/{self.camp}")["status"], "open")
        self.policy("attestation.auto_close_days", 30)
        self.remind()
        closed = self.ok("GET", f"/attestation_campaigns/{self.camp}/context")
        self.assertEqual(closed["status"], "closed")
        self.assertTrue(closed["evidence_id"])
        self.assertIn("kendiliğinden kapandı", self.ok("GET", f"/evidence/{closed['evidence_id']}")["description"])
        self.assertTrue(any("kendiliğinden kapandı" in s for _, s in self.sent("attestation.overdue")))
        self.policy("attestation.auto_close_days", -1, expect=400)

    def test_yeni_katilanlar_ve_revizyon_uyarisi(self):
        """KNT-AN-32: açık kampanyaya yeni katılanlar eklenir; politika yeni revizyona geçince uyarı ve sağlık maddesi."""
        self.assertEqual(self.ok("GET", f"/attestation_campaigns/{self.camp}/context")["new_eligible"], 0)
        url = f"/attestation_campaigns/{self.camp}/add-members"
        self.assertEqual(self.call("POST", url, {})[0], 409)
        self.ok("POST", "/users", {"username": "zeynep", "display_name": "Zeynep", "role": "UNIT_USER",
                                   "org_unit_ids": [self.unit]})
        ctx = self.ok("GET", f"/attestation_campaigns/{self.camp}/context")
        self.assertEqual((ctx["new_eligible"], ctx["progress"]["total"]), (1, 2))
        self.assertEqual(self.call("POST", url, {}, app=self.make(role="SUPPLIER_MANAGER", user="mudur"))[0], 403)
        out = self.ok("POST", url, {})
        self.assertEqual((out["progress"]["total"], out["new_eligible"]), (3, 0))
        self.assertIn("zeynep", [u for u, _ in self.sent("attestation.assigned")])
        self.assertEqual(len(self.ok("GET", "/my/attestations", app=self.make(role="UNIT_USER", user="zeynep"))), 1)
        self.assertEqual(self.call("POST", url, {})[0], 409)
        self.assertIsNone(out["revision_changed"])
        self.assertEqual(self.health("attestations_outdated")["count"], 0)
        with self.db() as db:
            db.execute("UPDATE tdr_documents SET current_revision=3 WHERE id=?", (self.doc,))
        ctx = self.ok("GET", f"/attestation_campaigns/{self.camp}/context")
        self.assertEqual(ctx["revision_changed"], {"campaign": 2, "current": 3})
        check = self.health("attestations_outdated")
        self.assertEqual((check["count"], check["items"][0]["id"]), (1, self.doc))
        self.ok("POST", f"/attestation_campaigns/{self.camp}/close", {})
        self.assertEqual(self.call("POST", url, {})[0], 409)


# ------------------------------------------------------------------ KNT-AN-35, KNT-AN-36: erişim gözden geçirmesi

class ErisimGozdenGeciren(KisiBase):
    def test_gozden_geciren_rolu_ve_kisi_eslesmesi(self):
        """KNT-AN-35: gözden geçiren politikadaki rollerden etkin kullanıcı; kalemdeki kişi kullanıcıyla eşleşir."""
        review = {"title": "ERP erişimleri", "system": "ERP", "reviewer": "izleyici", "due_date": day(10)}
        rid = self.request_ok("POST", "/access_reviews", review)["id"]                  # varsayılan: bütün roller
        self.assertIn("devre dışı", self.rejected("POST", "/access_reviews", {**review, "reviewer": "eski.calisan"}))
        status, reply = self.set_policy("access_review.reviewer_roles", ["ADMIN", "COMPLIANCE", "SUPPLIER_MANAGER"])
        self.assertEqual(status, 200, reply)
        self.assertIn("bu işe atanamaz", self.rejected("POST", "/access_reviews", {**review, "title": "CRM"}))
        self.assertEqual(self.set_policy("access_review.reviewer_roles", [])[0], 400)
        rows = {"rows": [{"account": "akaya", "person": "Ayşe Kaya", "entitlement": "Muhasebe onayı"},
                         {"account": "ali.v1", "entitlement": "Satın alma"},
                         {"account": "aveli", "person": "Ali Veli", "entitlement": "Raporlama"},
                         {"account": "dis.hesap", "entitlement": "Okuma"}]}
        self.request_ok("POST", f"/access_reviews/{rid}/items", rows)
        self.assertIn("bu işe atanamaz", self.rejected("POST", f"/access_reviews/{rid}/launch", {}))
        self.request_ok("PATCH", f"/access_reviews/{rid}", {"reviewer": "ayse.kaya"})
        ctx = self.request_ok("POST", f"/access_reviews/{rid}/launch", {})
        items = {i["account"]: i for i in ctx["items"]}
        self.assertEqual({a: i["matched_user"] for a, i in items.items()},
                         {"akaya": "ayse.kaya", "ali.v1": "ali.v1", "aveli": None, "dis.hesap": None})  # eş ad: eşleşmez
        ayse = self.session("ayse.kaya")
        status, reply = self.request("POST", f"/api/tdr/access_review_items/{items['akaya']['id']}/decide",
                                     {"decision": "keep"}, cookie=ayse)
        self.assertEqual(status, 403, reply)
        self.assertIn("Kendi erişiminiz", reply["error"])
        self.request_ok("POST", f"/access_review_items/{items['ali.v1']['id']}/decide", {"decision": "keep"}, cookie=ayse)
        kept = self.request_ok("POST", f"/access_reviews/{rid}/keep",
                               {"item_ids": [items["akaya"]["id"], items["dis.hesap"]["id"]]}, cookie=ayse)
        decided = {i["account"]: i["decision"] for i in kept["items"]}
        self.assertEqual((decided["akaya"], decided["dis.hesap"]), ("pending", "keep"))       # toplu kararda da yasak


class ErisimHatirlatmaVeUygulama(Yardim, Base):
    def setUp(self):
        super().setUp()
        self.nur = self.make(role="COMPLIANCE", user="nur")
        self.ece = self.make(role="COMPLIANCE", user="ece")
        self.rid = self.ok("POST", "/access_reviews", {"title": "ERP erişimleri", "system": "ERP", "reviewer": "nur",
                                                       "due_date": day(2)}, app=self.nur)["id"]
        self.ok("POST", f"/access_reviews/{self.rid}/items", {"rows": [
            {"account": "erp.a", "person": "A Kişisi", "entitlement": "Muhasebe"},
            {"account": "erp.b", "person": "B Kişisi", "entitlement": "Satın alma"},
            {"account": "erp.c", "person": "C Kişisi", "entitlement": "Raporlama"}]}, app=self.nur)
        self.items = {i["account"]: i["id"] for i in
                      self.ok("POST", f"/access_reviews/{self.rid}/launch", {}, app=self.nur)["items"]}

    def test_son_tarih_hatirlatmasi_ve_saglik_maddesi(self):
        """KNT-AN-36: son tarih yaklaşınca gözden geçirene; geçince haftada bir gözden geçirene ve açana; sağlıkta görünür."""
        with self.db() as db:
            self.assertEqual(A.access_review_reminders(db, self.app), 1)
            self.assertEqual(A.access_review_reminders(db, self.app), 0)
        self.assertEqual([(u, "yaklaşıyor" in s) for u, s in self.sent("access_review.due")], [("nur", True)])
        self.assertEqual(self.health("access_reviews_overdue")["count"], 0)
        with self.db() as db:
            db.execute("UPDATE tdr_access_reviews SET due_date=?, created_by='ece' WHERE id=?", (day(-3), self.rid))
            A.access_review_reminders(db, self.app)
            A.access_review_reminders(db, self.app)
        late = [u for u, s in self.sent("access_review.due") if "gecikti" in s]
        self.assertEqual(sorted(late), ["ece", "nur"])
        check = self.health("access_reviews_overdue")
        self.assertEqual((check["count"], check["items"][0]["detail"]), (1, f"Son tarih {day(-3)}"))
        self.assertTrue(self.ok("GET", f"/access_reviews/{self.rid}/context")["overdue"])
        self.policy("access_review.reminder_days", 90, expect=400)

    def test_uygulandi_not_kanit_ve_gorev_ayriligi(self):
        """KNT-AN-36: "Uygulandı" not ister, kanıt bağlanabilir; kararı veren işaretleyemez (politika)."""
        for account in ("erp.a", "erp.b"):
            self.ok("POST", f"/access_review_items/{self.items[account]}/decide",
                    {"decision": "revoke", "comment": "Görev değişti"}, app=self.nur)
        self.ok("POST", f"/access_review_items/{self.items['erp.c']}/decide", {"decision": "keep"}, app=self.nur)
        url = f"/access_review_items/{self.items['erp.a']}/remediated"
        self.assertTrue(self.ok("GET", f"/access_reviews/{self.rid}/context")["remediation_separation"])
        status, err = self.call("POST", url, {"note": "ERP rolü kaldırıldı"}, app=self.nur)
        self.assertEqual(status, 403)
        self.assertIn("Kararı veren kişi", err["error"])
        self.assertEqual(self.call("POST", url, {}, app=self.ece)[0], 400)
        self.assertEqual(self.call("POST", url, {"note": "ERP rolü kaldırıldı", "evidence_id": "x"}, app=self.ece)[0], 400)
        self.assertEqual(self.call("POST", url, {"note": "ERP rolü kaldırıldı", "evidence_id": 99999}, app=self.ece)[0], 404)
        evidence = self.ok("POST", "/evidence", {"title": "ERP rol kaldırma ekran görüntüsü"})["id"]
        done = self.ok("POST", url, {"note": "ERP rolü kaldırıldı, talep 4711", "evidence_id": evidence}, app=self.ece)
        self.assertEqual((done["remediated"], done["remediated_by"], done["remediation_note"], done["remediation_evidence_id"]),
                         (1, "ece", "ERP rolü kaldırıldı, talep 4711", evidence))
        self.assertEqual(self.call("POST", url, {"note": "İkinci kez işaret"}, app=self.ece)[0], 409)
        self.assertEqual(self.call("POST", f"/access_review_items/{self.items['erp.c']}/remediated",
                                   {"note": "Kalsın kararı"}, app=self.ece)[0], 400)
        self.policy("access_review.remediation_separation", False)
        self.ok("POST", f"/access_review_items/{self.items['erp.b']}/remediated", {"note": "Hesap kapatıldı"}, app=self.nur)
        done = self.ok("POST", f"/access_reviews/{self.rid}/complete", {}, app=self.nur)
        status, raw = self.app.dispatch("GET", f"/api/tdr/evidence/{done['evidence_id']}/files/1", {}, b"")
        self.assertEqual(status, 200)
        text = raw.content.decode("utf-8")
        self.assertIn("Uygulama notu", text)
        self.assertIn("ERP rolü kaldırıldı, talep 4711", text)


# ------------------------------------------------------------------ KNT-AN-39, KNT-AN-40: platform erişim gözden geçirmesi

class PlatformErisimi(Yardim, Base):
    def setUp(self):
        super().setUp()
        self.unit = self.ok("POST", "/org_units", {"name": "Satın Alma"})["id"]
        for username, role in (("denetci", "AUDITOR"), ("burak", "UNIT_USER")):
            self.ok("POST", "/users", {"username": username, "display_name": username.title(), "role": role,
                                       "org_unit_ids": [self.unit]})
        self.rid = self.ok("POST", "/platform_access_reviews", {"title": "Erişim Q4", "scope": "all", "reviewer": "denetci",
                                                                "due_date": day(14)})["id"]
        self.items = {i["username"]: i for i in self.ok("POST", f"/platform_access_reviews/{self.rid}/launch", {})["items"]}

    def test_degistirilsin_karari_gercek_degisiklik_ister(self):
        """KNT-AN-39 (K-051 md. 1): fark yoksa "uygulandı" reddedilir; platform dışı değişiklik açıkça belirtilir."""
        self.ok("POST", f"/platform_access_items/{self.items['burak']['id']}/decide",
                {"decision": "modify", "comment": "Rol Görüntüleyici olsun"}, app=self.make(role="AUDITOR", user="denetci"))
        status, reply = self.call("POST", f"/platform_access_items/{self.items['burak']['id']}/apply", {"note": "Rol değişti"})
        self.assertEqual(status, 409)
        self.assertIn("değişiklik görünmüyor", reply["error"])

    def test_ozet_epostasinda_platform_erisimi(self):
        """KNT-AN-40: platform erişim gözden geçirmesi günlük özet e-postasında ayrı başlıktır."""
        keys = [k for k, _ in notify.DIGEST_SECTIONS]
        for key in ("platform_access", "exceptions_to_confirm", "obligation_reviews"):
            self.assertIn(key, keys)
        with self.db() as db:
            notify.digest(db, self.app)
            body = one(db, "SELECT body FROM tdr_notifications WHERE event='digest' AND username='denetci'")["body"]
        self.assertIn("Platform erişim gözden geçirmeleri (1)", body)


# ------------------------------------------------------------------ KNT-AN-42: izlenebilirlikte yükümlülük ve istisna

class ZincirdeYukumluluk(IzBase):
    def test_yukumluluk_ve_istisna_sutunlari(self):
        mk = lambda title, **kw: self.ok("GET", "/obligations/" + str(self.ok("POST", "/obligations", {
            "title": title, "source_type": "regulation", "source": "Sentetik tebliğ", "article": "Madde 3", **kw})["id"]))
        o1, o2, o3 = mk("Yedeklerin saklanması"), mk("Erişimlerin gözden geçirilmesi"), mk("Eski hüküm", status="retired")
        self.ok("POST", f"/obligations/{o1['id']}/links", {"clauses": [self.a10]})
        self.ok("POST", f"/obligations/{o2['id']}/links", {"controls": [self.ctl2]})
        self.ok("POST", f"/obligations/{o3['id']}/links", {"clauses": [self.a10]})
        ex = self.ok("POST", "/policy_exceptions", {
            "title": "Eski sunucuda günlük yedek yok", "subject_type": "control", "control_id": self.ctl,
            "scope": "Muhasebe eski sunucusu", "justification": "Geçiş 2027 Q1", "owner": "ayse", "start_date": day(0),
            "end_date": day(30), "risk_level": "low"})["id"]
        self.ok("POST", f"/policy_exceptions/{ex}/decide", {"decision": "approve", "note": "Telafi yeterli"},
                app=self.make(role="ADMIN", user="onayci"))
        code = self.ok("GET", f"/policy_exceptions/{ex}")["code"]
        d = self.ok("GET", f"/standards/{self.a}/traceability")
        rows = {r["id"]: r for r in d["rows"]}
        self.assertEqual([o["id"] for o in rows[self.a10]["obligations"]], [o1["id"]])       # kullanım dışı görünmez
        self.assertEqual([o["id"] for o in rows[self.a2]["obligations"]], [o2["id"]])        # kontrol üzerinden
        self.assertEqual([e["code"] for e in rows[self.a10]["exceptions"]], [code])
        self.assertEqual(rows[self.a2]["exceptions"], [])
        self.assertEqual((d["summary"]["with_obligations"], d["summary"]["with_exceptions"]), (2, 1))
        status, raw = self.app.dispatch("GET", f"/api/tdr/standards/{self.a}/traceability?format=csv", {}, b"")
        self.assertEqual(status, 200)
        text = raw.content.decode("utf-8")
        self.assertIn("Yükümlülükler", text.splitlines()[0])
        self.assertIn("Geçerli istisnalar", text.splitlines()[0])
        self.assertIn(o1["code"], text)
        self.assertIn(code, text)


# ------------------------------------------------------------------ KNT-AN-43: aylık gösterge görüntüsü

class GostergeGecmisi(Base):
    def test_aylik_goruntu_ve_egilim(self):
        from tedarik.grc_run import SYSTEM
        std = self.ok("POST", "/standards", {"code": "STD-G", "name": "Sentetik G", "version": "1"})["id"]
        self.ok("PATCH", f"/standards/{std}", {"active": 1})
        cl = self.ok("POST", "/clauses", {"standard_id": std, "code": "1.1", "title": "Madde"})["id"]
        k = self.ok("POST", "/controls", {"name": "Yedek kontrolü", "owner": "ayse", "frequency": "monthly"})["id"]
        self.ok("POST", f"/controls/{k}/links", {"clauses": [cl]})
        self.ok("POST", "/executions", {"control_id": k, "status": "pass", "details": "ok"},
                app=self.make(role="AUDITOR", user="can"))
        previous = date.today().replace(day=1) - timedelta(days=1)
        this = date.today().strftime("%Y-%m")
        with self.db() as db:
            self.assertEqual(G.snapshot_compliance(db, SYSTEM, today=previous), previous.strftime("%Y-%m"))
            self.assertEqual(G.snapshot_compliance(db, SYSTEM), this)
            self.assertIsNone(G.snapshot_compliance(db, SYSTEM))                # ayda bir kez
        saved = {(r["period"], r["scope"]) for r in self.ok("GET", "/compliance_snapshots")}
        self.assertIn((this, "all"), saved)
        self.assertIn((this, f"standard:{std}"), saved)
        trend = self.ok("GET", "/grc/overview")["trend"]
        self.assertEqual([t["period"] for t in trend], [previous.strftime("%Y-%m"), this])
        self.assertEqual((trend[-1]["controls"], trend[-1]["pass_pct"]), (1, 100.0))
        self.assertIn("obligations", trend[-1])
        with self.db() as db, self.assertRaises(Exception):                   # geçmiş değişmez
            db.execute("UPDATE tdr_compliance_snapshots SET metrics_json='{}'")
        self.assertEqual(self.call("POST", "/compliance_snapshots", {"period": "2020-01"})[0], 404)   # API'den yazılmaz


# ------------------------------------------------------------------ KNT-AN-44: dış denetçinin süzülmüş uyum görünümü

class DisDenetciUyumGorunumu(Yardim, Base):
    """Kurum kararı (`external.compliance_view`, varsayılan kapalı). Açıkken dış denetçi yalnızca atandığı denetimlerin
    standartlarını, kapsam maddelerini, plan kontrollerini, bu denetimlerin sonuçlarını ve bulgularını görür."""

    def setUp(self):
        super().setUp()
        std = lambda code: self.ok("POST", "/standards", {"code": code, "name": f"Sentetik {code}", "version": "1"})["id"]
        self.sa, self.sb, self.sc = std("STD-A"), std("STD-B"), std("STD-C")
        cl = lambda s, code: self.ok("POST", "/clauses", {"standard_id": s, "code": code, "title": f"Madde {code}"})["id"]
        self.a1, self.a2, self.b1, self.c1 = cl(self.sa, "5.1"), cl(self.sa, "5.2"), cl(self.sb, "8.1"), cl(self.sc, "9.1")
        ctl = lambda name: self.ok("POST", "/controls", {"name": name, "owner": "ayse", "frequency": "monthly"})["id"]
        self.k1, self.k2, self.k3 = ctl("Yedekleme kontrolü"), ctl("Erişim kontrolü"), ctl("Fiziksel giriş kontrolü")
        self.ok("POST", f"/controls/{self.k1}/links", {"clauses": [self.a1]})
        self.ok("POST", f"/controls/{self.k2}/links", {"clauses": [self.a2, self.b1]})
        self.ok("POST", f"/controls/{self.k3}/links", {"clauses": [self.c1]})
        self.mine = self.ok("POST", "/audits", {"name": "Atanmış denetim", "standard_ids": [self.sa], "clause_ids": [self.a1],
                                                "planned_start": day(-2), "planned_end": day(10)})["id"]
        self.other = self.ok("POST", "/audits", {"name": "Başka denetim", "standard_ids": [self.sa, self.sb],
                                                 "clause_ids": [self.a2, self.b1]})["id"]
        for audit in (self.mine, self.other):                    # K-068: başlamamış denetime sonuç yazılmaz
            self.ok("PATCH", f"/audits/{audit}", {"status": "in_progress", "actual_start": day(-1)})
        auditor = self.make(role="AUDITOR", user="denetci")
        run = lambda k, status, audit=None: self.ok("POST", "/executions", {
            "control_id": k, "status": status, "details": "Sentetik test", **({"audit_id": audit} if audit else {})},
            app=auditor)
        run(self.k1, "fail", self.other)                         # başka denetimin sonucu
        run(self.k1, "pass", self.mine)
        run(self.k1, "fail")                                     # denetim dışı en son sonuç
        self.f_in = self.ok("POST", "/findings", {"title": "Kapsamda bulgu", "audit_id": self.mine, "control_id": self.k1},
                            app=auditor)["id"]
        # kurum içi bağlar: hedef, risk, doküman, yükümlülük, istisna
        obj = self.ok("POST", "/objectives", {"name": "Veriler geri yüklenebilir"})["id"]
        risk = self.ok("POST", "/supplier_risks", {"title": "Yedekten dönülemez", "category": "operational", "owner": "ayse",
                                                   "entity_name": "Muhasebe", "likelihood": 3, "impact": 5,
                                                   "review_date": day(30)})["id"]
        self.ok("POST", f"/controls/{self.k1}/links", {"objectives": [obj]})
        self.ok("POST", f"/objectives/{obj}/risks", {"risk_ids": [risk]})
        doc = self.ok("POST", "/documents", {"title": "Yedekleme Prosedürü", "category": "procedure", "owner": "x"})["id"]
        with self.db() as db:
            db.execute("INSERT INTO tdr_document_clauses (document_id, clause_id) VALUES (?,?)", (doc, self.a1))
        self.obl = self.ok("GET", "/obligations/" + str(self.ok("POST", "/obligations", {
            "title": "Gizli yükümlülük", "source_type": "regulation", "source": "Sentetik tebliğ", "article": "Madde 1"})["id"]))
        self.ok("POST", f"/obligations/{self.obl['id']}/links", {"clauses": [self.a1]})
        ex = self.ok("POST", "/policy_exceptions", {
            "title": "Gizli istisna", "subject_type": "control", "control_id": self.k1, "scope": "Eski sunucu",
            "justification": "Geçiş 2027 Q1", "owner": "ayse", "start_date": day(0), "end_date": day(30),
            "risk_level": "low"})["id"]
        self.ok("POST", f"/policy_exceptions/{ex}/decide", {"decision": "approve", "note": "Telafi yeterli"},
                app=self.make(role="ADMIN", user="onayci"))
        self.ex_code = self.ok("GET", f"/policy_exceptions/{ex}")["code"]
        # dış denetçi: yerel oturum, yalnızca "Atanmış denetim"
        self.local = self.make(TEDARIK_AUTH_MODE="local")
        from tedarik import session
        from tedarik.vendor import identity
        with self.local.database.connect() as db:
            session.provision(db, "dis.denetci", "Dış Denetçi")
            uid = one(db, "SELECT id FROM users WHERE username='dis.denetci'")["id"]
            db.execute("UPDATE users SET must_change_password=0 WHERE id=?", (uid,))
            db.execute("INSERT INTO tdr_user_roles (user_id, role, assigned_by, assigned_at) VALUES (?,?,?,?)",
                       (uid, "AUDITOR", "dev", "2026-01-01T00:00:00+00:00"))
        self.ok("PATCH", f"/users/{uid}", {"external": 1, "access_expires": day(30), "audit_ids": [self.mine]})
        with self.local.database.connect() as db:
            self.cookie = {"Cookie": f"tedarik_session={identity.new_session(db, uid)}"}

    def get(self, path):
        return self.local.dispatch("GET", "/api/tdr" + path, self.cookie, b"")

    def test_varsayilan_kapali(self):
        self.assertFalse(self.get("/metadata")[1]["user"]["compliance_view"])
        for path in (f"/standards/{self.sa}/traceability", f"/grc/compliance?audit_id={self.mine}", "/grc/external-scope"):
            status, reply = self.get(path)
            self.assertEqual(status, 403, path)
            self.assertIn("external.compliance_view", reply["error"])
        self.assertEqual(self.get("/grc/overview")[0], 403)
        self.assertEqual(self.get(f"/audits/{self.mine}")[0], 200)                 # denetim kayıtları her zamanki gibi

    def test_acikken_yalniz_atanmis_denetimin_kapsami(self):
        self.policy("external.compliance_view", True)
        self.assertTrue(self.get("/metadata")[1]["user"]["compliance_view"])
        scope = self.get("/grc/external-scope")[1]
        self.assertEqual(([a["id"] for a in scope["audits"]], [s["id"] for s in scope["standards"]]), ([self.mine], [self.sa]))
        self.assertEqual(scope["audits"][0]["name"], "Atanmış denetim")
        status, d = self.get(f"/standards/{self.sa}/traceability")
        self.assertEqual(status, 200, d)
        self.assertTrue(d["external"])
        self.assertEqual([r["id"] for r in d["rows"]], [self.a1])                  # başka denetimin maddesi (5.2) yok
        row = d["rows"][0]
        self.assertEqual([k["id"] for k in row["controls"]], [self.k1])
        self.assertEqual(row["controls"][0]["last_status"], "pass")                # yalnızca kendi denetiminin sonucu
        self.assertEqual(row["open_findings"], 1)                                  # başka denetimin ve denetim dışı bulgu yok
        for key in ("objectives", "risks", "documents", "obligations", "exceptions"):
            self.assertEqual(row[key], [], key)
        self.assertEqual(row["controls"][0]["exceptions"], [])
        self.assertTrue(d["risks_hidden"])
        self.assertNotIn("no_objective", row["gaps"])
        for path in (f"/standards/{self.sb}/traceability", f"/standards/{self.sc}/traceability",
                     f"/standards/{self.sa}/traceability?audit_id={self.other}",
                     f"/standards/{self.sa}/traceability?audit_id=x", "/standards/99999/traceability"):
            self.assertEqual(self.get(path)[0], 404, path)
        status, raw = self.get(f"/standards/{self.sa}/traceability?format=csv&audit_id={self.mine}")
        self.assertEqual(status, 200)
        text = raw.content.decode("utf-8")
        self.assertIn("5.1", text)
        for hidden in ("5.2", self.obl["code"], self.ex_code, "Yedekten dönülemez", "Yedekleme Prosedürü"):
            self.assertNotIn(hidden, text)
        # Uyum Panosu: yalnızca atanmış denetimin denetim bazlı görünümü
        self.assertEqual(self.get("/grc/compliance")[0], 400)
        self.assertEqual(self.get(f"/grc/compliance?audit_id={self.other}")[0], 400)
        self.assertEqual(self.get(f"/grc/compliance?audit_id={self.mine}&process_id=1")[0], 400)
        status, c = self.get(f"/grc/compliance?audit_id={self.mine}")
        self.assertEqual(status, 200, c)
        self.assertEqual([k["id"] for k in c["controls"]], [self.k1])
        self.assertEqual((c["controls"][0]["status"], c["counts"]["pass"], c["clause_count"]), ("pass", 1, 1))
        for key in ("task_result", "task_alerts", "exceptions"):
            self.assertNotIn(key, c["controls"][0])
        self.assertEqual((c["task_warnings"], c["with_exceptions"]), (0, 0))
        other_std = self.get(f"/grc/compliance?audit_id={self.mine}&standard_id={self.sb}")[1]
        self.assertEqual((other_std["controls"], other_std["clause_count"]), ([], 0))
        # kurum geneli ve iç kayıtlar yine kapalı
        for path in ("/grc/overview", "/obligations", "/policy_exceptions", "/objectives", "/supplier_risks",
                     "/compliance_snapshots", "/obligations/summary"):
            self.assertEqual(self.get(path)[0], 403, path)
        # iç kullanıcının görünümü değişmez; dış denetçi kapsam uç noktası iç kullanıcıya kapalı
        inside = self.ok("GET", f"/standards/{self.sa}/traceability")
        self.assertEqual(len(inside["rows"]), 2)
        a1 = next(r for r in inside["rows"] if r["id"] == self.a1)
        self.assertEqual((a1["controls"][0]["last_status"], [o["code"] for o in a1["obligations"]]),
                         ("fail", [self.obl["code"]]))
        self.assertEqual(self.call("GET", "/grc/external-scope")[0], 403)
        # atama kaldırılınca hiçbir standart görünmez
        with self.db() as db:
            db.execute("DELETE FROM tdr_user_audits WHERE audit_id=?", (self.mine,))
        self.assertEqual(self.get("/grc/external-scope")[1]["standards"], [])
        self.assertEqual(self.get(f"/standards/{self.sa}/traceability")[0], 404)


if __name__ == "__main__":
    unittest.main()
