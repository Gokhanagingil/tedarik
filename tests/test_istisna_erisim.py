"""K-042: politika istisnasının tasarımı (tek gereksinim, risk bağı, kapatma, yenileme, izleme) ve Yönetim altındaki
platform erişim gözden geçirmesi. Veriler sentetiktir."""
import json
import unittest
from datetime import date, timedelta

from test_tedarik import Base


def day(n):
    return (date.today() + timedelta(days=n)).isoformat()


class IstisnaBase(Base):
    def setUp(self):
        super().setUp()
        self.ctl = self.ok("POST", "/controls", {"name": "Yönetici hesaplarında MFA", "owner": "ayse"})["id"]
        self.ctl2 = self.ok("POST", "/controls", {"name": "Haftalık oturum kaydı incelemesi", "owner": "ayse"})["id"]
        self.doc = self.ok("POST", "/documents", {"title": "Erişim Yönetimi Politikası", "category": "policy", "owner": "x"})["id"]
        self.obl = self.ok("POST", "/obligations", {"title": "Güçlü kimlik doğrulama", "source_type": "regulation",
                                                    "source": "Sentetik yönetmelik", "article": "Madde 9"})["id"]
        self.ok("POST", f"/obligations/{self.obl}/links", {"controls": [self.ctl]})
        self.ok("POST", f"/controls/{self.ctl}/links", {"documents": [self.doc]})
        self.base = {"title": "Eski muhasebe sunucusunda MFA yok", "subject_type": "control", "control_id": self.ctl,
                     "scope": "Muhasebe eski sunucusu", "justification": "Üretici desteği bitiyor; geçiş 2027 Q1",
                     "owner": "ayse", "start_date": day(0), "end_date": day(90), "risk_level": "medium"}

    def create(self, **extra):
        return self.ok("POST", "/policy_exceptions", {**self.base, **extra})["id"]

    def approve(self, ex_id, **extra):
        approver = self.make(role="ADMIN", user="onayci")
        return self.ok("POST", f"/policy_exceptions/{ex_id}/decide", {"decision": "approve", "note": "Telafi yeterli", **extra},
                       app=approver)


class IstisnaTasarimi(IstisnaBase):
    def test_tek_gereksinim_secilir(self):
        both = {k: v for k, v in self.base.items() if k != "subject_type"}
        status, body = self.call("POST", "/policy_exceptions", {**both, "document_id": self.doc})
        self.assertEqual(status, 400)
        self.assertIn("tek bir gereksinim", body["error"])
        self.assertEqual(self.call("POST", "/policy_exceptions", {**self.base, "control_id": None})[0], 400)
        ex = self.ok("GET", "/policy_exceptions/" + str(self.create(subject_type="obligation", obligation_id=self.obl)))
        self.assertEqual((ex["subject_type"], ex["obligation_id"], ex["control_id"]), ("obligation", self.obl, None))
        legacy = self.ok("GET", "/policy_exceptions/" + str(self.ok("POST", "/policy_exceptions", both)["id"]))
        self.assertEqual((legacy["subject_type"], legacy["risk_link"]), ("control", "none"))
        ctx = self.ok("GET", f"/policy_exceptions/{legacy['id']}/context")
        kinds = {(r["kind"], r["id"]) for r in ctx["subject"]["related"]}
        self.assertEqual(kinds, {("document", self.doc), ("obligation", self.obl)})
        self.assertEqual(self.call("POST", "/policy_exceptions", {**self.base, "compensating_control_id": self.ctl})[0], 400)

    def test_risk_bagi_tanimli(self):
        high = {"risk_level": "high", "compensating_controls": "Ağ yalıtımı"}
        status, body = self.call("POST", "/policy_exceptions", {**self.base, **high})
        self.assertEqual(status, 400)
        self.assertIn("risk kaydıyla", body["error"])
        self.assertEqual(self.call("POST", "/policy_exceptions", {**self.base, **high, "risk_link": "existing"})[0], 400)
        risk = self.ok("POST", "/supplier_risks", {"title": "Yetkisiz yönetici erişimi", "category": "security", "owner": "ayse",
                                                    "entity_name": "Muhasebe", "likelihood": 3, "impact": 4})["id"]
        ex_id = self.create(**high, risk_link="existing", risk_id=risk)
        self.approve(ex_id)
        rctx = self.ok("GET", f"/supplier_risks/{risk}/context")
        self.assertEqual([e["id"] for e in rctx["exceptions"]], [ex_id])
        # onayda yeni risk: istisna düzeyinden puan, kabul yanıtı, gözden geçirme bitişte
        new_id = self.create(**high, risk_link="new", risk_id=risk, title="Ortak VPN hesabı")
        self.assertIsNone(self.ok("GET", f"/policy_exceptions/{new_id}")["risk_id"])     # 'new' seçilince bağ temizlenir
        ctx = self.approve(new_id)
        self.assertTrue(ctx["risk"]["created_by_exception"])
        made = self.ok("GET", f"/supplier_risks/{ctx['risk']['id']}")
        self.assertEqual((made["likelihood"], made["impact"], made["source"], made["category"], made["review_date"]),
                         (3, 5, "exception", "compliance", day(90)))
        self.assertTrue(made["title"].startswith("İstisna: "))

    def test_kapatma_ve_dort_goz(self):
        ex_id = self.create()
        owner = self.make(role="UNIT_USER", user="ayse")
        self.assertEqual(self.call("POST", f"/policy_exceptions/{ex_id}/close", {"note": "x"}, app=owner)[0], 409)
        self.approve(ex_id)
        self.assertEqual(self.call("POST", f"/policy_exceptions/{ex_id}/close", {}, app=owner)[0], 400)
        other = self.make(role="UNIT_USER", user="mehmet")
        self.assertEqual(self.call("POST", f"/policy_exceptions/{ex_id}/close", {"note": "x"}, app=other)[0], 403)
        ctx = self.ok("POST", f"/policy_exceptions/{ex_id}/close", {"note": "MFA geçişi tamamlandı"}, app=owner)
        self.assertEqual(ctx["status"], "closed")
        self.assertTrue(ctx["closed_at"])
        self.assertIn("uyum sağlandı", ctx["decision_note"])
        self.assertEqual(self.call("POST", f"/policy_exceptions/{ex_id}/revoke", {"note": "x"})[0], 409)
        with self.db() as db:
            log = db.execute("SELECT method FROM tdr_audit_log WHERE object_type='policy_exceptions' AND object_id=? "
                             "ORDER BY id", (str(ex_id),)).fetchall()
        self.assertEqual([r["method"] for r in log][-1], "CLOSE")

    def test_yenileme_zinciri_ve_sinir(self):
        first = self.create()
        self.assertEqual(self.call("POST", "/policy_exceptions", {**self.base, "renewal_of": first})[0], 400)  # onaysız
        self.approve(first)
        self.assertEqual(self.call("POST", "/policy_exceptions", {**self.base, "renewal_of": first,
                                                                  "control_id": self.ctl2})[0], 400)   # başka gereksinim
        second = self.create(renewal_of=first, start_date=day(91), end_date=day(180))
        self.assertEqual(self.call("POST", "/policy_exceptions", {**self.base, "renewal_of": first})[0], 409)  # açık yenileme var
        self.approve(second)
        ctx = self.ok("GET", f"/policy_exceptions/{second}/context")
        self.assertEqual((ctx["renewal_count"], [r["id"] for r in ctx["renewals"]]), (1, [first]))
        self.assertEqual([r["id"] for r in self.ok("GET", f"/policy_exceptions/{first}/context")["renewed_by"]], [second])
        pol = [p for p in self.ok("GET", "/policies?limit=500") if p["code"] == "exceptions.max_renewals"][0]
        self.assertEqual(self.call("PATCH", f"/policies/{pol['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": "-1"})[0], 400)
        self.ok("PATCH", f"/policies/{pol['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": "1"})
        status, body = self.call("POST", "/policy_exceptions", {**self.base, "renewal_of": second})
        self.assertEqual(status, 400)
        self.assertIn("en çok 1 kez", body["error"])

    def test_izleme_ozeti(self):
        risk = self.ok("POST", "/supplier_risks", {"title": "Kritik sistem erişimi", "category": "security", "owner": "ayse",
                                                    "entity_name": "Muhasebe", "likelihood": 5, "impact": 5, "appetite": 6})["id"]
        soon = self.create(end_date=day(5), compensating_controls="Oturum kaydı", compensating_control_id=self.ctl2,
                           risk_link="existing", risk_id=risk)
        self.create(title="Bekleyen talep")
        self.assertEqual([e["id"] for e in self.ok("GET", "/policy_exceptions/summary")["level_gap"]], [soon])
        self.approve(soon, accept_level_gap=True)             # bağlı risk Kritik, beyan Orta (K-054)
        self.ok("POST", "/executions", {"control_id": self.ctl2, "status": "fail", "details": "İnceleme yapılmadı"})
        s = self.ok("GET", "/policy_exceptions/summary")
        self.assertEqual((s["requested"], s["active"], s["by_subject"]["control"]), (1, 1, 1))
        self.assertEqual([e["id"] for e in s["expiring"]], [soon])
        self.assertEqual([e["id"] for e in s["failing_compensating"]], [soon])
        self.assertEqual([e["id"] for e in s["over_appetite"]], [soon])
        ctx = self.ok("GET", f"/policy_exceptions/{soon}/context")
        self.assertEqual(ctx["compensating_control"]["last_status"], "fail")
        self.assertTrue(ctx["risk"]["over_appetite"])
        settings = self.ok("GET", "/policy_exceptions/settings")
        self.assertEqual((settings["max_days"], settings["max_renewals"]), (365, 2))
        with self.db() as db:
            db.execute("UPDATE tdr_policy_exceptions SET end_date=? WHERE id=?", (day(-1), soon))
            from tedarik.modules.compliance import expire_exceptions
            self.assertEqual(expire_exceptions(db), 1)
        ex = self.ok("GET", f"/policy_exceptions/{soon}")
        self.assertEqual(ex["status"], "expired")
        self.assertTrue(ex["closed_at"])


class PlatformErisim(Base):
    def setUp(self):
        super().setUp()
        self.unit = self.ok("POST", "/org_units", {"name": "Satın Alma"})["id"]
        self.ids = {}
        for username, role, units in (("selin", "ADMIN", []), ("denetci", "AUDITOR", []), ("burak", "UNIT_USER", []),
                                      ("zeynep", "UNIT_USER", [self.unit]), ("izleyici", "VIEWER", []),
                                      ("dis.denetci", "AUDITOR", [])):
            self.ids[username] = self.ok("POST", "/users", {"username": username, "display_name": username.title(),
                                                            "role": role, "org_unit_ids": units})["id"]
        old = (date.today() - timedelta(days=200)).isoformat() + "T09:00:00+00:00"
        recent = (date.today() - timedelta(days=3)).isoformat() + "T09:00:00+00:00"
        with self.db() as db:
            db.execute("UPDATE users SET created_at=?, must_change_password=0", (old,))
            db.execute("UPDATE users SET last_login_at=? WHERE username IN ('selin','denetci','zeynep','dis.denetci')", (recent,))
            db.execute("UPDATE users SET last_login_at=? WHERE username='izleyici'", (old,))
        self.ok("PATCH", f"/users/{self.ids['dis.denetci']}", {"external": 1, "access_expires": day(-2)})
        self.auditor = self.make(role="AUDITOR", user="denetci")
        self.selin = self.make(role="ADMIN", user="selin")

    def test_guncel_erisim_ve_isaretler(self):
        d = self.ok("GET", "/platform-access")
        by = {u["username"]: u for u in d["users"]}
        self.assertEqual(set(by), {"selin", "denetci", "burak", "zeynep", "izleyici", "dis.denetci"})
        self.assertIn("unit_user_no_unit", by["burak"]["flags"])
        self.assertIn("never_logged_in", by["burak"]["flags"])
        self.assertIn("dormant", by["izleyici"]["flags"])
        self.assertIn("expired_active", by["dis.denetci"]["flags"])
        self.assertIn("external", by["dis.denetci"]["flags"])
        self.assertIn("privileged", by["selin"]["flags"])
        self.assertEqual(by["zeynep"]["flags"], [])
        self.assertEqual(by["zeynep"]["units"], ["Satın Alma"])
        self.assertEqual(d["users"][0]["username"], "dis.denetci")          # en riskli önce
        self.assertEqual(d["cadence"]["all"]["state"], "due")               # hiç gözden geçirilmedi
        self.assertEqual(self.call("GET", "/platform-access", app=self.make(role="VIEWER", user="izleyici"))[0], 403)
        self.assertEqual(self.call("GET", "/platform-access", app=self.make(role="SUPPLIER_MANAGER", user="m"))[0], 403)
        self.assertEqual(len(self.ok("GET", "/platform-access", app=self.auditor)["users"]), 6)
        status, raw = self.app.dispatch("GET", "/api/tdr/platform-access?format=csv", {}, b"")
        self.assertEqual(status, 200)

    def test_gozden_gecirme_akisi(self):
        bad = {"title": "2026 2. yarı", "scope": "all", "reviewer": "izleyici", "due_date": day(14)}
        self.assertEqual(self.call("POST", "/platform_access_reviews", bad)[0], 400)            # Görüntüleyici gözden geçiremez
        self.assertEqual(self.call("POST", "/platform_access_reviews", {**bad, "reviewer": "dis.denetci"})[0], 400)
        self.assertEqual(self.call("POST", "/platform_access_reviews", {**bad, "reviewer": "denetci"}, app=self.auditor)[0], 403)
        ctl = self.ok("POST", "/controls", {"name": "Platform erişimlerinin dönemsel gözden geçirilmesi", "owner": "selin"})["id"]
        rid = self.ok("POST", "/platform_access_reviews", {**bad, "reviewer": "denetci", "control_id": ctl})["id"]
        review = self.ok("GET", f"/platform_access_reviews/{rid}/context", app=self.auditor)
        self.assertTrue(review["code"].startswith("PEG-"))
        self.assertEqual((review["status"], review["preview"]), ("draft", 6))
        self.assertEqual(self.call("POST", f"/platform_access_reviews/{rid}/launch", {}, app=self.auditor)[0], 403)
        ctx = self.ok("POST", f"/platform_access_reviews/{rid}/launch", {})
        self.assertEqual((ctx["status"], len(ctx["items"]), ctx["counts"]["pending"]), ("open", 6, 6))
        items = {i["username"]: i for i in ctx["items"]}
        # kendi hesabı için karar yok; işaretli hesaplar toplu geçilemez
        self.assertEqual(self.call("POST", f"/platform_access_items/{items['denetci']['id']}/decide", {"decision": "keep"},
                                   app=self.auditor)[0], 403)
        bulk = self.ok("POST", f"/platform_access_reviews/{rid}/keep", {"item_ids": [i["id"] for i in ctx["items"]]},
                       app=self.auditor)
        self.assertEqual(bulk["bulk"]["kept"], 2)                                         # zeynep ve selin (yalnızca ayrıcalıklı)
        self.assertEqual(self.call("POST", f"/platform_access_items/{items['burak']['id']}/decide",
                                   {"decision": "disable"}, app=self.auditor)[0], 400)    # açıklama zorunlu
        self.ok("POST", f"/platform_access_items/{items['burak']['id']}/decide",
                {"decision": "modify", "comment": "Birim ataması yapılsın"}, app=self.auditor)
        self.ok("POST", f"/platform_access_items/{items['izleyici']['id']}/decide",
                {"decision": "disable", "comment": "Ayrıldı"}, app=self.auditor)
        self.assertEqual(self.call("POST", f"/platform_access_reviews/{rid}/complete", {}, app=self.auditor)[0], 409)
        self.ok("POST", f"/platform_access_items/{items['dis.denetci']['id']}/decide",
                {"decision": "disable", "comment": "Denetim bitti"}, app=self.auditor)
        self.assertEqual(self.call("POST", f"/platform_access_items/{items['denetci']['id']}/decide", {"decision": "keep"})[0],
                         400)                                                     # vekâleten karar gerekçe ister (K-054)
        self.ok("POST", f"/platform_access_items/{items['denetci']['id']}/decide",
                {"decision": "keep", "comment": "Gözden geçiren kendi hesabına karar veremez"})   # başka Yönetici
        # uygulama: Yönetici; denetçi uygulayamaz; kendi hesabına uygulanamaz; değişiklik not ister
        self.assertEqual(self.call("POST", f"/platform_access_items/{items['izleyici']['id']}/apply", {}, app=self.auditor)[0], 403)
        self.assertEqual(self.call("POST", f"/platform_access_items/{items['burak']['id']}/apply", {})[0], 400)
        self.ok("POST", f"/platform_access_items/{items['izleyici']['id']}/apply", {})
        with self.db() as db:
            self.assertEqual(db.execute("SELECT is_active FROM users WHERE username='izleyici'").fetchone()["is_active"], 0)
        self.ok("PATCH", f"/users/{self.ids['burak']}", {"org_unit_ids": [self.unit]})
        done = self.ok("POST", f"/platform_access_items/{items['burak']['id']}/apply", {"note": "Satın Alma birimi atandı"})
        burak = [i for i in done["items"] if i["username"] == "burak"][0]
        self.assertTrue(burak["applied"] and burak["changed"])
        self.assertEqual(self.call("POST", f"/platform_access_items/{items['burak']['id']}/decide",
                                   {"decision": "keep"}, app=self.auditor)[0], 409)       # uygulanmış karar sabit
        final = self.ok("POST", f"/platform_access_reviews/{rid}/complete", {}, app=self.auditor)
        self.assertEqual(final["status"], "completed")
        self.assertEqual(final["summary"], {"keep": 3, "modify": 1, "disable": 2, "total": 6})
        self.assertEqual(final["unapplied"], 1)
        with self.db() as db:
            link = db.execute("SELECT 1 FROM tdr_evidence_controls WHERE evidence_id=? AND control_id=?",
                              (final["evidence_id"], ctl)).fetchone()
        self.assertIsNotNone(link)
        d = self.ok("GET", "/platform-access")
        self.assertEqual(d["cadence"]["all"]["state"], "ok")
        self.assertEqual(d["cadence"]["privileged"]["last"]["id"], rid)                  # tüm hesaplar ayrıcalıklıyı kapsar
        self.assertEqual(d["reviews"][0]["unapplied"], 1)
        status, _ = self.app.dispatch("GET", f"/api/tdr/platform_access_reviews/{rid}/export", {}, b"")
        self.assertEqual(status, 200)

    def test_kapsam_ve_hatirlatma(self):
        rid = self.ok("POST", "/platform_access_reviews", {"title": "Ayrıcalıklı hesaplar Q4", "scope": "privileged",
                                                           "reviewer": "denetci", "due_date": day(-1)})["id"]
        ctx = self.ok("POST", f"/platform_access_reviews/{rid}/launch", {})
        self.assertEqual([i["username"] for i in ctx["items"]], ["selin"])
        with self.db() as db:
            from tedarik.modules.platform_access import cadence, platform_access_reminders
            self.assertEqual(cadence(db)["privileged"]["state"], "pending")
            self.assertEqual(cadence(db)["all"]["state"], "due")
            db.execute("INSERT INTO tdr_integrations (kind, enabled, settings_json, created_at) VALUES ('email', 1, ?, ?) "
                       "ON CONFLICT (kind) DO UPDATE SET enabled=1",
                       (json.dumps({"host": "smtp.example.invalid", "sender": "grc@example.invalid"}), day(0)))
            db.execute("UPDATE users SET email=username || '@example.invalid'")
            sent = platform_access_reminders(db, self.app)
            again = platform_access_reminders(db, self.app)
        self.assertGreaterEqual(sent, 2)          # gecikme gözden geçirene, dönem Yöneticilere
        self.assertEqual(again, 0)                # aynı gün tekrar gönderilmez

    def test_genel_erisim_gozden_gecirmesi_ayri(self):
        rid = self.ok("POST", "/access_reviews", {"title": "ERP erişimleri", "system": "ERP", "reviewer": "denetci",
                                                  "due_date": day(10)})["id"]
        status, body = self.call("POST", f"/access_reviews/{rid}/items", {"source": "portal_users"})
        self.assertEqual(status, 400)
        self.assertIn("Platform Erişim Gözden Geçirmesi", body["error"])


if __name__ == "__main__":
    unittest.main()
