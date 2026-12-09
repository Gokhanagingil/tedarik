"""Bölüm 07 (iş sürekliliği) açık risk maddeleri, K-056: gözden geçirme işlemi ve politika, dört gözde görünen ad,
kalkmış plan kilidi, plan bazında gerçek olay tatbikatı, kurtarma süresi, kriz yetkileri, çevrimdışı kopya."""
import json
import unittest
from datetime import date, datetime, timedelta, timezone

from test_tedarik import KEY, Base

NOW = "2026-01-01T00:00:00+00:00"


def add_user(db, username, role=None, display=None):
    uid = db.execute("INSERT INTO users (username, display_name, is_active, created_at) VALUES (?,?,1,?)",
                     (username, display or username, NOW)).lastrowid
    if role:
        db.execute("INSERT INTO tdr_user_roles (user_id, role, assigned_by, assigned_at) VALUES (?,?,?,?)",
                   (uid, role, "test", NOW))
    return uid


def months_later(months, start=None):
    day = start or date.today()
    y, m = day.year + (day.month - 1 + months) // 12, (day.month - 1 + months) % 12 + 1
    return date(y, m, min(day.day, 28)).isoformat()


# K-069 (BCM-AN-14): onaya göndermeden önce ISO 22301 8.4 içeriği dolu olmalı
PLAN_TEXT = {"scope": "Ödeme hizmetleri", "activation_criteria": "Hizmet 1 saatten uzun kesilirse",
             "strategy": "İkincil merkeze geçiş", "team": "Kriz ekibi", "communication": "Çağrı ağacı"}


def ago(minutes):
    return (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat(timespec="seconds")


class Base07(Base):
    def setUp(self):
        super().setUp()
        self.process = self.ok("POST", "/processes", {"name": "Ödeme işlemleri", "process_type": "core"})["id"]
        self.manager = self.make(role="SUPPLIER_MANAGER", user="yonetici")

    def impacts(self, bia):
        windows = ["h1", "h4", "h8", "d1", "d3", "w1", "w2", "m1"]
        self.ok("POST", f"/bias/{bia}/impacts", {"impacts": [
            {"category": "operational", "time_window": w, "level": lvl} for w, lvl in zip(windows, [1, 2, 3, 4, 4, 5, 5, 5])]})

    def approved_bia(self, owner="zeynep", rto=2, process=None):
        bia = self.ok("POST", "/bias", {"title": "Ödeme BİA", "process_id": process or self.process, "owner": owner,
                                        "rto_hours": rto, "rpo_hours": 0.5})["id"]
        self.impacts(bia)
        self.ok("POST", f"/bias/{bia}/transition", {"action": "submit"})
        self.ok("POST", f"/bias/{bia}/transition", {"action": "approve"}, app=self.manager)
        return bia

    def approved_plan(self, title="Ödeme planı", owner="mehmet", bias=(), steps=1):
        plan = self.ok("POST", "/bc_plans", {"title": title, "plan_type": "drp" if bias else "crisis", "owner": owner,
                                             **PLAN_TEXT}, app=self.manager)["id"]
        if bias:
            self.ok("POST", f"/bc_plans/{plan}/bias", {"bia_ids": list(bias)}, app=self.manager)
        for i in range(steps):
            self.ok("POST", "/bc_plan_steps", {"plan_id": plan, "phase": "recovery", "position": i + 1,
                                               "action": f"Kurtarma adımı {i + 1}", "responsible": "dev",
                                               "target_minutes": 30})
        self.ok("POST", f"/bc_plans/{plan}/transition", {"action": "submit"}, app=self.manager)
        self.ok("POST", f"/bc_plans/{plan}/transition", {"action": "approve"})        # hazırlayan yonetici, onaylayan dev
        return plan


class GozdenGecirme(Base07):
    def test_tarih_sunucuda_onayda_yeniden_hesaplanir_politikadan(self):
        """BCM-AN-03: review_date formdan gelmez; onayda her zaman bugün + bcm.review_months."""
        self.assertEqual(self.call("POST", "/bias", {"title": "x", "process_id": self.process, "owner": "z",
                                                     "review_date": "2040-01-01"})[0], 400)
        policy = next(p for p in self.ok("GET", "/policies") if p["code"] == "bcm.review_months")
        self.assertEqual(self.call("PATCH", f"/policies/{policy['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": "0"})[0], 400)
        self.assertEqual(self.call("PATCH", f"/policies/{policy['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": "48"})[0], 400)
        self.ok("PATCH", f"/policies/{policy['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": "6"})
        bia = self.approved_bia()
        self.assertEqual(self.ok("GET", f"/bias/{bia}")["review_date"], months_later(6))
        with self.db() as db:                     # erken revizyon: eski (gelecekteki) tarih korunmaz
            db.execute("UPDATE tdr_bias SET review_date=? WHERE id=?", ((date.today() + timedelta(days=20)).isoformat(), bia))
        self.ok("POST", f"/bias/{bia}/transition", {"action": "revise"})
        self.assertEqual(self.call("PATCH", f"/bias/{bia}", {"review_date": "2040-01-01"})[0], 400)
        self.ok("POST", f"/bias/{bia}/transition", {"action": "submit"})
        self.ok("POST", f"/bias/{bia}/transition", {"action": "approve"}, app=self.manager)
        self.assertEqual(self.ok("GET", f"/bias/{bia}")["review_date"], months_later(6))

    def test_gozden_gecirildi_islemi_sahip_ve_yonetim(self):
        """BCM-AN-03: onaylı BİA'da 'Gözden geçirildi'; sahip (en az Yazma) veya yönetim seviyesi, not zorunlu."""
        with self.db() as db:
            add_user(db, "zeynep", "UNIT_USER", "Zeynep Demir")
        draft = self.ok("POST", "/bias", {"title": "Taslak BİA", "process_id": self.process, "owner": "zeynep"})["id"]
        self.assertEqual(self.call("POST", f"/bias/{draft}/transition", {"action": "review", "note": "Gözden geçirildi"})[0], 409)
        bia = self.approved_bia(owner="zeynep")
        with self.db() as db:
            db.execute("UPDATE tdr_bias SET review_date=? WHERE id=?", ((date.today() - timedelta(days=3)).isoformat(), bia))
        self.assertEqual(self.ok("GET", "/bcm/overview")["bia_review_overdue"], 1)
        owner = self.make(role="UNIT_USER", user="zeynep")
        other = self.make(role="UNIT_USER", user="baska.birim")
        viewer_owner = self.make(role="VIEWER", user="zeynep")
        note = {"action": "review", "note": "Kapsam, RTO ve bağımlılıklar değişmedi"}
        self.assertEqual(self.call("POST", f"/bias/{bia}/transition", {"action": "review", "note": "kısa"}, app=owner)[0], 400)
        self.assertEqual(self.call("POST", f"/bias/{bia}/transition", note, app=other)[0], 403)
        self.assertEqual(self.call("POST", f"/bias/{bia}/transition", note, app=viewer_owner)[0], 403)   # K-046
        self.assertEqual(self.call("POST", f"/bias/{bia}/transition", note, headers={"X-API-Key": KEY})[0], 403)
        done = self.ok("POST", f"/bias/{bia}/transition", note, app=owner)
        self.assertEqual((done["status"], done["review_date"], done["last_reviewed_by"]),
                         ("approved", months_later(12), "zeynep"))
        self.assertTrue(done["last_reviewed_at"])
        self.assertEqual(self.ok("GET", "/bcm/overview")["bia_review_overdue"], 0)
        self.ok("POST", f"/bias/{bia}/transition", note, app=self.manager)                 # yönetim seviyesi adına
        with self.db() as db:
            logs = db.execute("SELECT actor, description FROM tdr_audit_log WHERE method='REVIEW' AND object_type='bias' "
                              "ORDER BY id").fetchall()
        self.assertEqual([r["actor"] for r in logs], ["zeynep", "yonetici"])
        self.assertEqual(logs[0]["description"], note["note"])

    def test_plan_gozden_gecirme_islerim_ve_kilit(self):
        """BCM-AN-15: onaylı planda tarih formdan değişmez, yalnızca doküman; sahip gözden geçirir; kalkmış plan kilitli."""
        with self.db() as db:
            add_user(db, "mehmet", "UNIT_USER", "Mehmet Kaya")
        plan = self.approved_plan(owner="mehmet")
        self.assertEqual(self.call("PATCH", f"/bc_plans/{plan}", {"review_date": "2040-01-01"})[0], 400)
        self.assertEqual(self.call("PATCH", f"/bc_plans/{plan}", {"title": "Yeni ad"})[0], 409)
        doc = self.ok("POST", "/documents", {"title": "DR prosedürü", "owner": "dev"})["id"]
        self.ok("PATCH", f"/bc_plans/{plan}", {"document_id": doc})
        with self.db() as db:
            db.execute("UPDATE tdr_bc_plans SET review_date=? WHERE id=?", ((date.today() + timedelta(days=10)).isoformat(), plan))
        owner = self.make(role="UNIT_USER", user="mehmet")
        work = self.ok("GET", "/my-work", app=owner)
        self.assertEqual([r["id"] for r in work["plans_to_review"]], [plan])
        reviewed = self.ok("POST", f"/bc_plans/{plan}/transition",
                           {"action": "review", "note": "Ekip ve iletişim listesi güncel"}, app=owner)
        self.assertEqual(reviewed["review_date"], months_later(12))
        self.assertFalse(self.ok("GET", "/my-work", app=owner).get("plans_to_review"))
        self.ok("POST", f"/bc_plans/{plan}/transition", {"action": "archive"})
        self.assertEqual(self.ok("GET", f"/bc_plans/{plan}")["status"], "retired")
        self.assertEqual(self.call("PATCH", f"/bc_plans/{plan}", {"document_id": None})[0], 409)
        self.assertEqual(self.call("POST", "/bc_plan_steps", {"plan_id": plan, "action": "Yeni adım"})[0], 409)
        step = self.ok("GET", f"/bc_plan_steps?plan_id={plan}")[0]["id"]
        self.assertEqual(self.call("PATCH", f"/bc_plan_steps/{step}", {"action": "Değişti"})[0], 409)
        self.assertEqual(self.call("POST", f"/bc_plans/{plan}/bias", {"bia_ids": []})[0], 409)
        self.assertEqual(self.call("POST", f"/bc_plans/{plan}/transition",
                                   {"action": "review", "note": "Kalkmış plana gözden geçirme"})[0], 409)


class DortGoz(Base07):
    def test_gorunen_adla_yazilmis_sahip_kendi_kaydini_onaylayamaz(self):
        """BCM-AN-04: eski kayıtta sahip görünen adla yazılmışsa da tanınır (K-050 (3))."""
        with self.db() as db:
            add_user(db, "ayse", "SUPPLIER_MANAGER", "Ayşe Yılmaz")
            bia = db.execute("INSERT INTO tdr_bias (code, title, process_id, owner, status, rto_hours, rpo_hours, prepared_by, "
                             "created_at) VALUES ('BIA-0901','Eski BİA',?,'Ayşe Yılmaz','in_review',2,1,'baska',?)",
                             (self.process, NOW)).lastrowid
            plan = db.execute("INSERT INTO tdr_bc_plans (code, title, plan_type, owner, status, version, prepared_by, "
                              "scope, activation_criteria, strategy, team, communication, created_at) VALUES "
                              "('BSP-0901','Eski plan','crisis','AYŞE YILMAZ','in_review','1.0','baska','K','A','S','E',"
                              "'İ',?)", (NOW,)).lastrowid
            db.execute("INSERT INTO tdr_bc_plan_steps (plan_id, phase, position, action) VALUES (?,'activation',1,'Topla')",
                       (plan,))
        ayse = self.make(role="SUPPLIER_MANAGER", user="ayse")
        self.assertEqual(self.call("POST", f"/bias/{bia}/transition", {"action": "approve"}, app=ayse)[0], 403)
        self.assertEqual(self.call("POST", f"/bc_plans/{plan}/transition", {"action": "approve"}, app=ayse)[0], 403)
        self.assertEqual(self.ok("POST", f"/bias/{bia}/transition", {"action": "approve"}, app=self.manager)["status"],
                         "approved")
        self.assertEqual(self.ok("POST", f"/bc_plans/{plan}/transition", {"action": "approve"}, app=self.manager)["status"],
                         "approved")


class GercekOlay(Base07):
    def crisis(self, plans, **extra):
        return self.ok("POST", "/bc_incidents/declare", {"title": "Ödeme altyapısı durdu", "description": "Sentetik kriz",
                                                         "severity": "critical", "plan_ids": plans, **extra})

    def test_her_plan_icin_tatbikat_kurtarma_suresi_normale_donus(self):
        """BCM-AN-27/28: her devreye alınan plan için ayrı tatbikat; kurtarma ilan → normale dönüş; sonuç plan bazında."""
        slow = self.approved_bia(rto=4)
        other = self.ok("POST", "/processes", {"name": "Tahsilat", "process_type": "core"})["id"]
        fast = self.approved_bia(rto=1, process=other)        # aynı süreçte ikinci onay öncekinin yerini alır (K-069)
        plan_b = self.approved_plan("B planı", bias=[fast], steps=2)
        plan_a = self.approved_plan("A planı", bias=[slow], steps=1)
        made = self.crisis([plan_b, plan_a])
        for task in made["tasks"]:                                 # tüm görevler biter
            self.ok("POST", f"/bc_incident_tasks/{task['id']}/status", {"status": "done"})
        with self.db() as db:
            db.execute("UPDATE tdr_bc_incidents SET declared_at=? WHERE id=?", (ago(300), made["id"]))
        self.ok("POST", f"/bc_incidents/{made['id']}/transition", {"status": "recovering"})
        with self.db() as db:                                      # kurtarma ilandan 90 dk sonra; rapor çok sonra yazıldı
            db.execute("UPDATE tdr_bc_incidents SET recovered_at=? WHERE id=?", (ago(210), made["id"]))
        closed = self.ok("POST", f"/bc_incidents/{made['id']}/transition", {
            "status": "closed", "summary": "Ödeme altyapısı ikincil sistemden 90 dakikada kurtarıldı.",
            "lessons_learned": "Geçiş betikleri otomatikleştirilmeli"})
        by_plan = {p["id"]: p for p in closed["plans"]}
        self.assertTrue(all(p["exercise_id"] for p in closed["plans"]))
        codes = sorted(closed["plans"], key=lambda p: p["code"])
        self.assertEqual(closed["exercise_id"], codes[0]["exercise_id"])          # kriz kaydında ilk plan (koda göre)
        a = self.ok("GET", f"/bc_exercises/{by_plan[plan_a]['exercise_id']}")
        b = self.ok("GET", f"/bc_exercises/{by_plan[plan_b]['exercise_id']}")
        self.assertEqual((a["plan_id"], a["exercise_type"], a["status"]), (plan_a, "real_incident", "completed"))
        self.assertEqual((a["achieved_recovery_minutes"], b["achieved_recovery_minutes"]), (90, 90))   # rapor süresi dahil değil
        self.assertEqual((a["target_recovery_minutes"], a["outcome"]), (240, "successful"))
        self.assertEqual((b["target_recovery_minutes"], b["outcome"]), (60, "partially_successful"))    # hedef aşıldı
        self.assertEqual(closed["progress"]["recovery_minutes"], 90)

    def test_acik_gorev_plan_bazinda_ve_dogrudan_kapanis(self):
        """Açık görevi olan plan Kısmen başarılı; diğeri Başarılı. Yeniden etkin kurtarma zamanını siler; normale dönüş
        olmadan kapanışta kurtarma anı kapanıştır."""
        p1 = self.approved_plan("Birinci", steps=1)
        p2 = self.approved_plan("İkinci", steps=2)
        made = self.crisis([p1, p2])
        for task in made["tasks"]:
            if task["plan_id"] == p1:
                self.ok("POST", f"/bc_incident_tasks/{task['id']}/status", {"status": "done"})
        self.ok("POST", f"/bc_incidents/{made['id']}/transition", {"status": "recovering"})
        again = self.ok("POST", f"/bc_incidents/{made['id']}/transition", {"status": "active"})
        self.assertIsNone(again["recovered_at"])
        self.assertIn("önceki kurtarma zamanı", again["log"][0]["text"])
        closed = self.ok("POST", f"/bc_incidents/{made['id']}/transition", {
            "status": "closed", "summary": "Kriz normale dönüş aşaması olmadan kapatıldı.", "lessons_learned": "Ders"})
        self.assertEqual(closed["recovered_at"], closed["closed_at"])
        outcomes = {p["id"]: p["exercise_outcome"] for p in closed["plans"]}
        self.assertEqual(outcomes, {p1: "successful", p2: "partially_successful"})


class KrizYetkileri(Base07):
    def setUp(self):
        super().setUp()
        with self.db() as db:
            add_user(db, "lider", "UNIT_USER", "Kriz Lideri")
            add_user(db, "izleyici", "VIEWER", "İzleyici Kişi")
        self.plan = self.ok("POST", "/bc_plans", {"title": "Kriz planı", "plan_type": "crisis", "owner": "mehmet",
                                                  **PLAN_TEXT}, app=self.manager)["id"]
        for pos, who in ((1, "izleyici"), (2, "baska"), (3, "lider")):
            self.ok("POST", "/bc_plan_steps", {"plan_id": self.plan, "phase": "response", "position": pos,
                                               "action": f"Adım {pos}", "responsible": who})
        self.ok("POST", f"/bc_plans/{self.plan}/transition", {"action": "submit"}, app=self.manager)
        self.ok("POST", f"/bc_plans/{self.plan}/transition", {"action": "approve"})

    def test_lider_kullanici_ve_yetkileri(self):
        """BCM-AN-31: lider en az Yazma seviyesinde etkin kullanıcı; kendi krizinde kriz ekibi yetkisi."""
        body = {"title": "Veri merkezi erişilemez", "description": "Sentetik", "plan_ids": [self.plan]}
        self.assertEqual(self.call("POST", "/bc_incidents/declare", {**body, "commander": "izleyici"})[0], 400)
        self.assertEqual(self.call("POST", "/bc_incidents/declare", {**body, "commander": "Olmayan Kişi"})[0], 400)
        made = self.ok("POST", "/bc_incidents/declare", {**body, "commander": "Kriz Lideri"})     # görünen ad → kullanıcı adı
        self.assertEqual((made["commander"], made["commander_name"]), ("lider", "Kriz Lideri"))
        self.assertEqual(self.ok("GET", "/bc_incidents/active")[0]["commander_name"], "Kriz Lideri")
        lider = self.make(role="UNIT_USER", user="lider")
        other = self.make(role="UNIT_USER", user="baska")
        viewer = self.make(role="VIEWER", user="izleyici")
        tasks = {t["responsible"]: t["id"] for t in made["tasks"]}
        self.assertEqual(self.call("POST", f"/bc_incident_tasks/{tasks['izleyici']}/status", {"status": "done"},
                                   app=viewer)[0], 403)                    # salt okunur rol kendi görevini güncellemez
        self.assertNotIn("crisis_tasks", self.ok("GET", "/my-work", app=viewer))
        self.assertEqual([r["id"] for r in self.ok("GET", "/my-work", app=other)["crisis_tasks"]], [tasks["baska"]])
        self.ok("POST", f"/bc_incident_tasks/{tasks['baska']}/status", {"status": "doing"}, app=other)
        self.assertEqual(self.call("POST", f"/bc_incident_tasks/{tasks['lider']}/status", {"status": "done"},
                                   app=other)[0], 403)
        self.ok("POST", f"/bc_incident_tasks/{tasks['izleyici']}/status", {"status": "done"}, app=lider)   # lider her görevi
        self.assertEqual(self.call("POST", f"/bc_incidents/{made['id']}/transition", {"status": "recovering"},
                                   app=other)[0], 403)
        self.ok("POST", f"/bc_incidents/{made['id']}/log", {"kind": "decision", "text": "İkincil merkeze geçilsin"}, app=lider)
        self.ok("POST", f"/bc_incidents/{made['id']}/transition", {"status": "recovering"}, app=lider)
        closed = self.ok("POST", f"/bc_incidents/{made['id']}/transition", {
            "status": "closed", "summary": "Lider krizi kapattı; hizmetler normale döndü.", "lessons_learned": "Ders"}, app=lider)
        self.assertEqual(closed["status"], "closed")
        self.assertEqual(self.call("POST", f"/bc_incidents/{made['id']}/log", {"kind": "update", "text": "Sonradan not"})[0],
                         409)                                              # kapanmış krizin günlüğü kilitli
        exercise = self.ok("GET", f"/bc_exercises/{closed['exercise_id']}")
        self.assertEqual(exercise["facilitator"], "lider")

    def test_etkin_kriz_listesi_yetki_ister(self):
        """BCM-AN-31: etkin kriz listesi kaynak okuma yetkisi ister; MCP anahtarı alamaz, iç roller görür."""
        self.ok("POST", "/bc_incidents/declare", {"title": "Bina tahliyesi", "description": "Sentetik", "plan_ids": []})
        self.assertEqual(self.call("GET", "/bc_incidents/active", headers={"X-API-Key": KEY})[0], 403)
        for role in ("VIEWER", "AUDITOR", "UNIT_USER"):
            self.assertEqual(len(self.ok("GET", "/bc_incidents/active", app=self.make(role=role, user="r-" + role))), 1)


class CevrimdisiKopya(Base07):
    def test_kriz_el_kitabi_ve_pano_gostergesi(self):
        """BCM-AN-33: onaylı planların çevrimdışı kopyası; kaçışlı HTML; yetki; denetim izi; pano uyarısı."""
        overview = self.ok("GET", "/bcm/overview")["offline_copy"]
        self.assertEqual((overview["last_at"], overview["stale"]), (None, False))       # onaylı plan yok
        bia = self.approved_bia()
        plan = self.approved_plan("Ödeme <script>alert(1)</script> planı", bias=[bia])
        self.assertTrue(self.ok("GET", "/bcm/overview")["offline_copy"]["stale"])
        draft = self.ok("POST", "/bc_plans", {"title": "Taslak plan", "owner": "x"}, app=self.manager)["id"]
        unit = self.make(role="UNIT_USER", user="birim")
        viewer = self.make(role="VIEWER", user="izleyici")
        self.assertEqual(self.call("GET", "/bc_plans/offline", app=unit)[0], 403)
        self.assertEqual(self.call("GET", "/bc_plans/offline", headers={"X-API-Key": KEY})[0], 403)
        self.assertEqual(self.call("GET", f"/bc_plans/{draft}/offline", app=viewer)[0], 409)
        status, raw = self.call("GET", "/bc_plans/offline", app=self.manager)
        self.assertEqual(status, 200)
        html = raw.content
        self.assertTrue(raw.content_type.startswith("text/html") and raw.filename.startswith("kriz-el-kitabi-"))
        self.assertIn("Kurtarma adımı 1", html)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
        self.assertNotIn("<script>", html)
        self.assertNotIn("Taslak plan", html)
        self.assertIn("BIA-", html)
        single = self.call("GET", f"/bc_plans/{plan}/offline", app=viewer)[1]
        self.assertIn("Kurtarma adımı 1", single.content)
        overview = self.ok("GET", "/bcm/overview")["offline_copy"]
        self.assertEqual((overview["last_by"], overview["approved_after"], overview["stale"]), ("yonetici", 0, False))
        with self.db() as db:
            logs = db.execute("SELECT object_id, changes_json FROM tdr_audit_log WHERE method='EXPORT' "
                              "AND object_type='bc_plans' ORDER BY id").fetchall()
        self.assertEqual([r["object_id"] for r in logs], [None, str(plan)])
        self.assertEqual(len(json.loads(logs[0]["changes_json"])["planlar"]), 1)
        self.approved_plan("Yeni onaylanan plan")
        overview = self.ok("GET", "/bcm/overview")["offline_copy"]
        self.assertEqual((overview["approved_after"], overview["stale"]), (1, True))


if __name__ == "__main__":
    unittest.main()
