"""Kontrol görevleri (K-038): kontrol sahibinin dönemsel icrası, uygulayıcıya devretme ve sahip onayı, olaya bağlı görev,
bulgu açma, denetçi testine örneklem, İşlerim / takvim / sağlık kontrolü, yetki. Veri sentetiktir."""
from datetime import date, timedelta

from test_tedarik import Base
from tedarik.modules import control_tasks as T


class Donemler(Base):
    def test_donem_sinirlari(self):
        self.assertEqual(T.period("monthly", date(2026, 12, 7))[:3], ("2026-12", date(2026, 12, 1), date(2026, 12, 31)))
        self.assertEqual(T.period("monthly", date(2026, 2, 10))[2], date(2026, 2, 28))
        self.assertEqual(T.period("quarterly", date(2026, 11, 5))[:3], ("2026-Q4", date(2026, 10, 1), date(2026, 12, 31)))
        self.assertEqual(T.period("quarterly", date(2026, 2, 5))[:3], ("2026-Q1", date(2026, 1, 1), date(2026, 3, 31)))
        self.assertEqual(T.period("semiannual", date(2026, 7, 1))[:3], ("2026-H2", date(2026, 7, 1), date(2026, 12, 31)))
        self.assertEqual(T.period("yearly", date(2026, 7, 1))[0], "2026")
        key, start, end, label = T.period("weekly", date(2026, 12, 9))      # çarşamba
        self.assertEqual((key, start, end), ("2026-W50", date(2026, 12, 7), date(2026, 12, 13)))
        self.assertIn("50. hafta", label)
        self.assertEqual(T.period("daily", date(2026, 12, 7))[0], "2026-12-07")
        self.assertEqual(T.period("monthly", date(2026, 12, 7))[3], "Aralık 2026")


class KontrolGorevleri(Base):
    def control(self, **extra):
        data = {"name": "Ay sonu erişim listesi gözden geçirmesi", "execution_mode": "manual", "frequency": "monthly",
                "owner": "ayse", "method": "Ayrılan personelin erişimleri listeden kontrol edilir.",
                "expected_result": "Ayrılan personelin aktif erişimi yok.", **extra}
        return self.get(self.ok("POST", "/controls", data))

    def get(self, made):
        return self.ok("GET", f"/controls/{made['id']}")

    def as_user(self, user, role="UNIT_USER", units=""):
        return self.make(role=role, user=user, units=units)

    def test_ayar_kurallari(self):
        self.assertEqual(self.call("POST", "/controls", {"name": "A", "frequency": "on_demand", "owner": "ayse",
                                                        "task_trigger": "schedule"})[0], 400)
        self.assertEqual(self.call("POST", "/controls", {"name": "B", "execution_mode": "automatic", "frequency": "monthly",
                                                        "owner": "ayse", "task_trigger": "schedule"})[0], 400)
        self.assertEqual(self.call("POST", "/controls", {"name": "C", "frequency": "monthly", "task_trigger": "event"})[0], 400)
        self.assertEqual(self.call("POST", "/controls", {"name": "D", "frequency": "monthly", "owner": "ayse",
                                                        "task_trigger": "schedule", "task_due_days": 200})[0], 400)
        k = self.control(task_trigger="event", frequency="on_demand")
        self.assertEqual(k["task_trigger"], "event")

    def test_donemsel_gorev_devir_onay_ve_bulgu(self):
        unit = self.ok("POST", "/org_units", {"name": "Bilgi Güvenliği"})["id"]
        k = self.control(performer="mehmet", task_trigger="schedule", task_start=date.today().isoformat(),
                         task_due_days=5, org_unit_id=unit, criticality="high")
        board = self.ok("GET", "/control_tasks/board?view=all")
        self.assertEqual(len(board["items"]), 1)
        task = board["items"][0]
        key, start, end, label = T.period("monthly", date.today())
        self.assertEqual((task["period_key"], task["assignee"], task["reviewer"], task["status"]), (key, "mehmet", "ayse", "open"))
        self.assertEqual(task["due_date"], (end + timedelta(days=5)).isoformat())
        self.assertTrue(task["code"].startswith(f"KGR-{date.today().year}-"))
        self.assertIn(label, task["title"])
        self.assertEqual(len(self.ok("GET", "/control_tasks/board?view=all")["items"]), 1)    # aynı dönem tekrar açılmaz
        tid = task["id"]
        mehmet, ayse, zeynep = self.as_user("mehmet", units=""), self.as_user("ayse", "SUPPLIER_MANAGER"), self.as_user("zeynep")
        # yalnızca atanan kişi veya sahip icra eder; başka birimin Birim Kullanıcısı da atanmışsa icra eder
        self.assertEqual(self.call("POST", f"/control_tasks/{tid}/perform", {"result": "effective"}, app=zeynep)[0], 403)
        self.assertEqual(self.call("POST", f"/control_tasks/{tid}/perform", {"result": "exceptions"}, app=mehmet)[0], 400)
        self.assertEqual(self.call("POST", f"/control_tasks/{tid}/perform", {"result": "effective", "exceptions": 2},
                                   app=mehmet)[0], 400)
        self.assertEqual(self.call("POST", f"/control_tasks/{tid}/perform", {"result": "exceptions", "notes": "x",
                                   "population": 3, "exceptions": 5}, app=mehmet)[0], 400)
        self.assertEqual(self.call("POST", f"/control_tasks/{tid}/perform", {
            "result": "effective", "performed_on": (date.today() + timedelta(days=1)).isoformat()}, app=mehmet)[0], 400)
        mine = self.ok("GET", "/my-work", app=mehmet)
        self.assertEqual([t["id"] for t in mine["control_tasks"]], [tid])
        out = self.ok("POST", f"/control_tasks/{tid}/perform", {
            "result": "exceptions", "population": 40, "exceptions": 2, "notes": "İki ayrılan personelin VPN erişimi açık; kapatıldı.",
            "raise_finding": True, "finding_severity": "medium", "file_name": "liste.csv",
            "content_base64": "YWQsZHVydW0KYSxrYXBhbGkK"}, app=mehmet)
        self.assertEqual((out["status"], out["result"], out["finding_created"]), ("submitted", "exceptions", None))
        self.assertEqual(len(out["evidence"]), 1)
        self.assertIn(k["id"], [c["id"] for c in self.ok("GET", f"/evidence/{out['evidence'][0]['id']}/context")["controls"]])
        self.assertEqual(self.call("POST", f"/control_tasks/{tid}/perform", {"result": "effective"}, app=mehmet)[0], 409)
        review = self.ok("GET", "/my-work", app=ayse)["control_tasks_to_review"]
        self.assertEqual([t["id"] for t in review], [tid])
        self.assertEqual(self.ok("GET", "/my-work", app=mehmet)["control_tasks_to_review"], [])
        # onay: icra eden onaylayamaz, iade gerekçe ister
        self.assertEqual(self.call("POST", f"/control_tasks/{tid}/review", {"decision": "approve"}, app=mehmet)[0], 403)
        self.assertEqual(self.call("POST", f"/control_tasks/{tid}/review", {"decision": "return"}, app=ayse)[0], 400)
        back = self.ok("POST", f"/control_tasks/{tid}/review", {"decision": "return", "note": "Kapatma kanıtını ekleyin."}, app=ayse)
        self.assertEqual((back["status"], back["status_note"]), ("returned", "Kapatma kanıtını ekleyin."))
        self.ok("POST", f"/control_tasks/{tid}/perform", {
            "result": "exceptions", "population": 40, "exceptions": 2, "notes": "Kapatma ekran görüntüsü eklendi.",
            "raise_finding": True, "evidence_ids": [out["evidence"][0]["id"]]}, app=mehmet)
        done = self.ok("POST", f"/control_tasks/{tid}/review", {"decision": "approve", "note": "Uygun."}, app=ayse)
        self.assertEqual((done["status"], done["reviewed_by"]), ("completed", "ayse"))
        finding = self.ok("GET", f"/findings/{done['finding_created']}")
        self.assertEqual((finding["source"], finding["control_id"], finding["severity"], finding["owner"]),
                         ("control_task", k["id"], "high", "ayse"))
        self.assertEqual(done["finding"]["id"], finding["id"])
        self.assertEqual([h["method"] for h in done["history"]], ["PERFORM", "REVIEW", "PERFORM", "REVIEW"])
        # kontrol ekranı icra geçmişini ve göstergeleri gösterir
        ctx = self.ok("GET", f"/controls/{k['id']}/context")
        self.assertEqual(ctx["tasks"][0]["id"], tid)
        self.assertEqual((ctx["task_stats"]["completed"], ctx["task_stats"]["exceptions"]), (1, 1))
        # denetçi testine örneklem olarak bağlanır; başka kontrolün görevi reddedilir
        auditor = self.as_user("can", "AUDITOR")
        result = self.ok("POST", "/executions", {"control_id": k["id"], "status": "pass", "details": "Örneklem uygun.",
                                                 "task_ids": [tid]}, app=auditor)
        x = self.ok("GET", f"/executions/{result['execution_id']}/context")
        self.assertEqual(x["provenance"]["sampled_tasks"][0]["code"], task["code"])
        other = self.control(name="Başka kontrol")
        self.assertEqual(self.call("POST", "/executions", {"control_id": other["id"], "status": "pass", "task_ids": [tid]},
                                   app=auditor)[0], 400)

    def test_olaya_bagli_gorev_sahip_dogrudan_tamamlar(self):
        k = self.control(name="Yeni personel erişim onayı", frequency="on_demand", task_trigger="event",
                         task_condition="Her yeni personel girişinde")
        ayse, mehmet = self.as_user("ayse", "SUPPLIER_MANAGER"), self.as_user("mehmet")
        self.assertEqual(self.call("POST", f"/controls/{k['id']}/tasks", {"trigger_note": "x"}, app=mehmet)[0], 403)
        self.assertEqual(self.call("POST", f"/controls/{k['id']}/tasks", {}, app=ayse)[0], 400)
        self.assertEqual(self.call("POST", f"/controls/{k['id']}/tasks", {"trigger_note": "x", "due_date": "2020-01-01"},
                                   app=ayse)[0], 400)
        status, task = self.call("POST", f"/controls/{k['id']}/tasks", {"trigger_note": "Yeni personel: PRS-1042"}, app=ayse)
        self.assertEqual(status, 201)
        self.assertEqual((task["trigger"], task["assignee"], task["reviewer"], task["period_key"]), ("event", "ayse", None, None))
        self.assertEqual(task["due_date"], (date.today() + timedelta(days=5)).isoformat())     # politika: 5 gün
        out = self.ok("POST", f"/control_tasks/{task['id']}/perform", {"result": "effective", "population": 1}, app=ayse)
        self.assertEqual((out["status"], out["reviewed_by"]), ("completed", "ayse"))           # sahip kendi kontrol eder
        # ikinci olay: yapılamadı → bulgu kendiliğinden
        task2 = self.call("POST", f"/controls/{k['id']}/tasks", {"trigger_note": "Yeni personel: PRS-1043"}, app=ayse)[1]
        self.assertEqual(self.call("POST", f"/control_tasks/{task2['id']}/perform", {"result": "not_performed"}, app=ayse)[0], 400)
        out = self.ok("POST", f"/control_tasks/{task2['id']}/perform", {"result": "not_performed",
                                                                         "notes": "IAM sistemi bakımda"}, app=ayse)
        self.assertTrue(out["finding_created"])
        # otomatik ve pasif kontrol için görev başlatılmaz
        auto = self.ok("POST", "/controls", {"name": "Otomatik", "execution_mode": "automatic", "owner": "ayse"})
        self.assertEqual(self.call("POST", f"/controls/{auto['id']}/tasks", {"trigger_note": "x"})[0], 409)

    def test_dort_goz_kritik_kontrol_ve_vekaleten_onay(self):
        """KNT-AN-09: politikadaki kritiklikte sahip kendi icrasını tek başına tamamlayamaz, onay Yöneticiye düşer.
        KNT-AN-10: Yönetici atanmış onaylayıcının yerine ancak gerekçeyle ve vekâleten işaretli karar verir."""
        crit = self.control(name="Ayrıcalıklı erişim onayı", frequency="on_demand", task_trigger="event",
                            criticality="critical", task_condition="Her ayrıcalıklı erişim talebinde")
        ayse, mehmet, zeynep = self.as_user("ayse", "SUPPLIER_MANAGER"), self.as_user("mehmet"), self.as_user("zeynep")
        boss = self.as_user("yonetici2", "ADMIN")
        task = self.call("POST", f"/controls/{crit['id']}/tasks", {"trigger_note": "Talep: ERS-77"}, app=ayse)[1]
        out = self.ok("POST", f"/control_tasks/{task['id']}/perform", {"result": "effective", "population": 1}, app=ayse)
        self.assertEqual((out["status"], out["four_eyes"], out["approver"]), ("submitted", True, None))
        self.assertEqual(self.call("POST", f"/control_tasks/{task['id']}/review", {"decision": "approve"},
                                   app=ayse)[0], 403)                          # kendi icrası
        self.assertEqual(self.call("POST", f"/control_tasks/{task['id']}/review", {"decision": "approve"},
                                   app=zeynep)[0], 403)
        self.assertIn(task["id"], [t["id"] for t in self.ok("GET", "/my-work", app=boss)["control_tasks_to_review"]])
        done = self.ok("POST", f"/control_tasks/{task['id']}/review", {"decision": "approve"}, app=boss)
        self.assertEqual((done["status"], done["reviewed_by"], done["review_on_behalf"]), ("completed", "yonetici2", 0))
        # yüksek kritiklik, uygulayıcı var: sahip onaylar; Yönetici yalnızca gerekçeyle vekâleten onaylar
        high = self.control(name="Yedek doğrulama", frequency="on_demand", task_trigger="event", criticality="high",
                            performer="mehmet", task_condition="Her yedekleme değişikliğinde")
        t2 = self.call("POST", f"/controls/{high['id']}/tasks", {"trigger_note": "Değişiklik: DGS-5"}, app=ayse)[1]
        sub = self.ok("POST", f"/control_tasks/{t2['id']}/perform", {"result": "effective", "population": 3}, app=mehmet)
        self.assertEqual((sub["status"], sub["approver"]), ("submitted", "ayse"))
        self.assertEqual([t["id"] for t in self.ok("GET", "/my-work", app=ayse)["control_tasks_to_review"]], [t2["id"]])
        self.assertNotIn(t2["id"], [t["id"] for t in self.ok("GET", "/my-work", app=boss)["control_tasks_to_review"]])
        status, err = self.call("POST", f"/control_tasks/{t2['id']}/review", {"decision": "approve"}, app=boss)
        self.assertEqual(status, 400, err)
        self.assertIn("vekâleten", err["error"])
        done = self.ok("POST", f"/control_tasks/{t2['id']}/review",
                       {"decision": "approve", "note": "Sahip izinde, kanıt yeterli"}, app=boss)
        self.assertEqual((done["status"], done["review_on_behalf"]), ("completed", 1))
        with self.db() as db:
            trail = db.execute("SELECT changes_json FROM tdr_audit_log WHERE object_type='control_tasks' AND method='REVIEW' "
                               "ORDER BY id DESC").fetchone()
            self.assertIn('"on_behalf_of": "ayse"', trail["changes_json"])
            # sağlık kontrolü: ikinci gözü tanımlı olmayan kontroller (uygulayıcısı olmayan kritik kontrol)
            found, population = T.single_eye(db)
        self.assertEqual([f["id"] for f in found], [crit["id"]])
        self.assertEqual(found[0]["detail"], "Onay Yöneticiye düşer")
        self.assertEqual(population, 2)
        health = {x["key"]: x for x in self.ok("GET", "/health-check")["checks"]}
        self.assertEqual(health["controls_single_eye"]["count"], 1)
        # politika düzenlenebilir: liste boşsa sahip kritik kontrolü de doğrudan tamamlar
        rule = next(p for p in self.ok("GET", "/policies?limit=500") if p["code"] == "control_task.four_eyes_criticality")
        self.ok("PATCH", f"/policies/{rule['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": "[]"})
        t3 = self.call("POST", f"/controls/{crit['id']}/tasks", {"trigger_note": "Talep: ERS-78"}, app=ayse)[1]
        self.assertEqual(self.ok("POST", f"/control_tasks/{t3['id']}/perform", {"result": "effective", "population": 1},
                                 app=ayse)["status"], "completed")

    def test_kontrol_testi_bagimsizligi(self):
        """KNT-AN-17: kontrolün sahibi, uygulayıcısı veya örneklemdeki icrayı yapan/onaylayan kişi testi kaydedemez."""
        k = self.control(name="Değişiklik onayı", frequency="on_demand", task_trigger="event", performer="mehmet",
                         task_condition="Her üretim değişikliğinde")
        ayse = self.as_user("ayse", "SUPPLIER_MANAGER")
        task = self.call("POST", f"/controls/{k['id']}/tasks", {"trigger_note": "Değişiklik: DGS-9"}, app=ayse)[1]
        self.ok("POST", f"/control_tasks/{task['id']}/assign", {"assignee": "zeynep", "note": "Vardiya"}, app=ayse)
        self.ok("POST", f"/control_tasks/{task['id']}/perform", {"result": "effective", "population": 2},
                app=self.as_user("zeynep"))
        self.ok("POST", f"/control_tasks/{task['id']}/review", {"decision": "approve"}, app=ayse)
        body = {"control_id": k["id"], "status": "pass", "details": "Örneklem uygun."}
        for user, role in (("ayse", "ADMIN"), ("mehmet", "AUDITOR")):     # sahip, uygulayıcı
            status, err = self.call("POST", "/executions", body, app=self.as_user(user, role))
            self.assertEqual(status, 403, err)
            self.assertIn("görev ayrılığı", err["error"])
        zeynep = self.as_user("zeynep", "AUDITOR")             # örneklemdeki icrayı yapan
        self.assertEqual(self.call("POST", "/executions", {**body, "task_ids": [task["id"]]}, app=zeynep)[0], 403)
        self.ok("POST", "/executions", body, app=zeynep)                   # örneklem dışında bağımsız
        self.ok("POST", "/executions", {**body, "task_ids": [task["id"]]}, app=self.as_user("can", "AUDITOR"))
        rule = next(p for p in self.ok("GET", "/policies?limit=500") if p["code"] == "control_test.independence")
        self.ok("PATCH", f"/policies/{rule['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": "false"})        # küçük ekip: bilinçli kabul
        self.ok("POST", "/executions", body, app=self.as_user("ayse", "ADMIN"))

    def test_devretme_iptal_etkinlestirme_ve_gozetim(self):
        k = self.control(task_trigger="schedule")
        task = self.ok("GET", "/control_tasks/board?view=open")["items"][0]
        self.assertEqual((task["assignee"], task["reviewer"]), ("ayse", None))
        ayse, mehmet, kerem = self.as_user("ayse", "SUPPLIER_MANAGER"), self.as_user("mehmet"), self.as_user("kerem")
        self.assertEqual(self.call("POST", f"/control_tasks/{task['id']}/assign", {"assignee": "kerem"}, app=mehmet)[0], 403)
        moved = self.ok("POST", f"/control_tasks/{task['id']}/assign", {"assignee": "kerem", "note": "İzindeyim"}, app=ayse)
        self.assertEqual((moved["assignee"], moved["reviewer"]), ("kerem", "ayse"))
        self.assertEqual(self.ok("GET", "/control_tasks/board", app=kerem)["items"][0]["id"], task["id"])   # varsayılan: benim
        self.assertTrue(self.ok("GET", "/control_tasks/board", app=kerem)["items"][0]["can_perform"])
        self.assertEqual(self.call("POST", f"/control_tasks/{task['id']}/cancel", {}, app=ayse)[0], 400)
        gone = self.ok("POST", f"/control_tasks/{task['id']}/cancel", {"note": "Kontrol bu ay kapsam dışı"}, app=ayse)
        self.assertEqual(gone["status"], "cancelled")
        self.assertEqual(self.call("POST", f"/control_tasks/{task['id']}/perform", {"result": "effective"}, app=kerem)[0], 409)
        # toplu etkinleştirme: yalnızca Yönetici; otomatik ve sahipsiz kontrol atlanır
        a = self.control(name="Çeyreklik yedek geri yükleme testi", frequency="quarterly", owner="mehmet")
        b = self.get(self.ok("POST", "/controls", {"name": "Otomatik izleme", "execution_mode": "automatic", "frequency": "daily"}))
        c = self.get(self.ok("POST", "/controls", {"name": "Sahipsiz", "frequency": "monthly"}))
        board = self.ok("GET", "/control_tasks/board?view=all")
        self.assertEqual({x["id"] for x in board["eligible"]}, {a["id"], c["id"]})
        self.assertEqual(self.call("POST", "/control_tasks/enable", {"control_ids": [a["id"]]}, app=ayse)[0], 403)
        out = self.ok("POST", "/control_tasks/enable", {"control_ids": [a["id"], b["id"], c["id"]], "task_due_days": 10})
        self.assertEqual(out["enabled"], [a["code"]])
        self.assertEqual({s["code"]: s["reason"] for s in out["skipped"]}, {b["code"]: "otomatik", c["code"]: "sahibi yok"})
        self.assertEqual(out["created"], 1)
        self.assertEqual(self.call("POST", "/control_tasks/generate", {}, app=ayse)[0], 403)
        self.assertEqual(self.ok("POST", "/control_tasks/generate", {})["created"], 0)
        # geciken görev: sağlık kontrolü, takvim, İşlerim gecikme sayısı, hatırlatma
        with self.db() as db:
            db.execute("UPDATE tdr_control_tasks SET due_date=? WHERE status='open'", ((date.today() - timedelta(days=3)).isoformat(),))
            self.assertGreaterEqual(T.task_reminders(db, self.app), 0)
        checks = {c["key"]: c for c in self.ok("GET", "/health-check")["checks"]}
        self.assertEqual(checks["control_tasks_overdue"]["count"], 1)
        self.assertIn(c["id"], [i["id"] for i in checks["controls_no_tasks"]["items"]])
        self.assertEqual(self.ok("GET", "/my-work", app=self.as_user("mehmet"))["overdue"], 1)
        lo = (date.today() - timedelta(days=10)).isoformat()
        cal = self.ok("GET", f"/calendar?from={lo}&types=control_task")
        self.assertEqual([e["type"] for e in cal["events"]], ["control_task"])
        self.assertEqual(len(self.ok("GET", "/control_tasks/board?view=overdue")["items"]), 1)
        # başlangıç tarihi gelecekteyse görev açılmaz; görüntüleyici işlem yapamaz
        self.control(name="Gelecek", task_trigger="schedule", task_start=(date.today() + timedelta(days=40)).isoformat())
        with self.db() as db:
            self.assertEqual(T.generate(db), [])
        viewer = self.as_user("ayse", "VIEWER")
        self.assertEqual(self.call("POST", f"/control_tasks/{task['id']}/perform", {"result": "effective"}, app=viewer)[0], 403)
        self.assertEqual(self.call("GET", "/control_tasks/board?view=yok")[0], 400)

    def test_onay_bekleyen_icra_gecikme_sayilmaz_ve_sahibe_hatirlatilir(self):
        self.ok("POST", "/integrations/save", {"kind": "email", "enabled": 1, "settings": {
            "host": "smtp.ornek.test", "port": 587, "security": "starttls", "sender": "grc@ornek.test"}})
        with self.db() as db:
            for user, name in (("ayse", "Ayşe Örnek"), ("mehmet", "Mehmet Örnek")):
                db.execute("INSERT INTO users (username, email, display_name, is_active, created_at) VALUES (?,?,?,1,?)",
                           (user, f"{user}@ornek.test", name, "2026-01-01T00:00:00+00:00"))
        k = self.control(performer="mehmet", task_trigger="schedule", task_start=date.today().isoformat())
        task = self.ok("GET", "/control_tasks/board?view=all")["items"][0]
        mehmet = self.as_user("mehmet")
        self.ok("POST", f"/control_tasks/{task['id']}/perform", {"result": "effective", "population": 3, "exceptions": 0},
                app=mehmet)
        # zamanında gönderildi, sahibi 10 gündür onaylamadı; son tarih de geçti
        past = date.today() - timedelta(days=3)
        sent = date.today() - timedelta(days=10)
        with self.db() as db:
            db.execute("UPDATE tdr_control_tasks SET due_date=?, performed_at=?, submitted_at=? WHERE id=?",
                       (past.isoformat(), sent.isoformat() + "T09:00:00+00:00", sent.isoformat() + "T09:05:00+00:00",
                        task["id"]))
        ctx = self.ok("GET", f"/control_tasks/{task['id']}/context")
        self.assertEqual((ctx["status"], ctx["overdue"], ctx["late"], ctx["waiting_days"]), ("submitted", False, False, 10))
        self.assertEqual((ctx["assignee_name"], ctx["reviewer_name"], ctx["performed_by_name"]),
                         ("Mehmet Örnek", "Ayşe Örnek", "Mehmet Örnek"))
        self.assertEqual(ctx["review_days"], 5)
        self.assertEqual(self.ok("GET", "/control_tasks/board?view=overdue")["items"], [])
        board = self.ok("GET", "/control_tasks/board?view=mine", app=mehmet)
        self.assertEqual((board["summary"]["mine"], len(board["items"]), board["summary"]["overdue"]), (1, 1, 0))
        self.assertEqual(board["summary"]["on_time_pct"], 100.0)                         # onay beklemesi zamanında icrayı bozmaz
        checks = {c["key"]: c for c in self.ok("GET", "/health-check")["checks"]}
        self.assertEqual(checks["control_tasks_overdue"]["count"], 0)
        self.assertEqual([i["id"] for i in checks["control_tasks_review_waiting"]["items"]], [task["id"]])
        self.assertEqual(self.ok("GET", f"/controls/{k['id']}/context")["task_stats"]["overdue"], 0)
        with self.db() as db:
            T.task_reminders(db, self.app)
            T.task_reminders(db, self.app)                                              # aynı gün tekrar gönderilmez
            sent_to = [r["username"] for r in db.execute(
                "SELECT username FROM tdr_notifications WHERE event='control_task.review' AND subject LIKE ?",
                ("Onayınızı bekleyen%",)).fetchall()]
        self.assertEqual(sent_to.count("ayse"), 2)                                       # gönderimdeki + günlük hatırlatma
        # son tarihten sonra sisteme kaydedilen icra "geç icra" olarak işaretlenir; beyan edilen icra tarihi son
        # tarihten önce olsa bile ölçü sunucunun kayıt zamanıdır (KNT-AN-11)
        with self.db() as db:
            db.execute("UPDATE tdr_control_tasks SET performed_at=?, submitted_at=? WHERE id=?",
                       ((past - timedelta(days=1)).isoformat() + "T12:00:00+00:00",
                        (past + timedelta(days=1)).isoformat() + "T09:00:00+00:00", task["id"]))
        ctx = self.ok("GET", f"/control_tasks/{task['id']}/context")
        self.assertEqual((ctx["overdue"], ctx["late"]), (False, True))
        self.assertEqual(self.ok("GET", "/control_tasks/board?view=all")["summary"]["on_time_pct"], 0.0)
