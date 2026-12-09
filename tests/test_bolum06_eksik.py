"""K-068: Bölüm 06 (denetim ve güvence) [Eksik] açık noktaları. Veriler sentetiktir."""
import json
import unittest
from datetime import date, datetime, timedelta, timezone

from test_bolum06_10_celiski import set_policy
from test_bolum06_denetim import Base06
from test_bolum07_sureklilik import add_user
from test_guvence import b64, day
from test_tedarik import KEY

from tedarik import notify


def notes(test, event):
    with test.db() as db:
        return sorted({(r["username"], r["subject"]) for r in db.execute(
            "SELECT username, subject FROM tdr_notifications WHERE event=? AND username IS NOT NULL",
            (event,)).fetchall()})


def users_of(test, event):
    return sorted({u for u, _ in notes(test, event)})


class Base68(Base06):
    def run_jobs(self):
        with self.db() as db:
            notify.reminders(db, self.app)

    def external(self, audits, expires=30):
        """Atanmış denetimleri olan dış denetçi oturumu; GET çağıran işlev döner."""
        local = self.make(TEDARIK_AUTH_MODE="local")
        from tedarik import session
        from tedarik.vendor import identity
        with local.database.connect() as db:
            session.provision(db, "dis.denetci", "Dış Denetçi")
            uid = db.execute("SELECT id FROM users WHERE username='dis.denetci'").fetchone()["id"]
            db.execute("UPDATE users SET must_change_password=0 WHERE id=?", (uid,))
            db.execute("INSERT INTO tdr_user_roles (user_id, role, assigned_by, assigned_at) VALUES (?,?,?,?)",
                       (uid, "AUDITOR", "dev", "2026-01-01T00:00:00+00:00"))
        self.ok("PATCH", f"/users/{uid}", {"external": 1, "access_expires": day(expires), "audit_ids": audits})
        with local.database.connect() as db:
            token = identity.new_session(db, uid)
        cookie = {"Cookie": f"tedarik_session={token}"}
        return lambda path: local.dispatch("GET", path if path.startswith("/api/") else "/api/tdr" + path, cookie, b"")

    def plan(self, **kw):
        return self.ok("POST", "/audit_plans", {"year": 2031, "title": "2031 denetim programı", **kw}, app=self.auditor)["id"]

    def universe(self, name, **kw):
        return self.ok("POST", "/audit_universe", {"name": name, **kw}, app=self.auditor)["id"]


# ------------------------------------------------------------------ 6.1 denetim evreni ve yıllık plan

class DenetimPlani(Base68):
    def test_kapasite_asiminda_uyari_ve_onayda_gerekce(self):                    # DNT-AN-03
        plan = self.plan(capacity_days=12)
        self.ok("POST", "/audit_plan_items", {"plan_id": plan, "universe_id": self.universe("Satın alma"),
                                              "planned_days": 8}, app=self.auditor)
        self.ok("POST", "/audit_plan_items", {"plan_id": plan, "universe_id": self.universe("Bordro")}, app=self.auditor)
        ctx = self.ok("GET", f"/audit_plans/{plan}/context")
        self.assertEqual((ctx["planned_days"], ctx["days_estimated"], ctx["over_capacity"], ctx["capacity_gap"]),
                         (18, 1, True, 6))                     # süresiz kalem varsayılan 10 adam-günle sayılır
        status, body = self.call("POST", f"/audit_plans/{plan}/approve", {})
        self.assertEqual(status, 400)
        self.assertIn("kapasiteyi", body["error"])
        done = self.ok("POST", f"/audit_plans/{plan}/approve", {"note": "Dış kaynakla 6 adam-gün eklenecek."})
        self.assertEqual((done["status"], done["approval_note"]), ("approved", "Dış kaynakla 6 adam-gün eklenecek."))
        item = next(i for i in done["items"] if not i["planned_days"])     # süresiz kalemden açılan denetim
        self.assertEqual(set_policy(self, "audit_plan.selection", {"min_score": 45, "max_items": 12,
                                                                   "default_days": 6})[0], 200)
        audit = self.ok("POST", f"/audit_plan_items/{item['id']}/start", {})["audit_id"]
        a = self.ok("GET", f"/audits/{audit}")
        self.assertEqual((date.fromisoformat(a["planned_end"]) - date.fromisoformat(a["planned_start"])).days, 10)

    def test_agirlik_esik_ve_sinir_politikadan(self):                            # DNT-AN-05
        self.assertEqual(self.call("POST", "/audit_universe", {"name": "Hatalı", "inherent_rating": 7},
                                   app=self.auditor)[0], 400)
        self.assertEqual(self.call("POST", "/audit_universe", {"name": "Hatalı", "frequency_months": 0},
                                   app=self.auditor)[0], 400)
        u = self.universe("Veri merkezi", inherent_rating=5)
        score = lambda: next(p["score"] for p in self.ok("GET", "/audit_universe/priorities") if p["universe_id"] == u)
        self.assertEqual(score(), 55.0)                                              # 8 × 5 + hiç denetlenmedi 15
        weights = {"inherent": 10, "risk": 30, "finding": 3, "finding_max": 15, "overdue": 20}
        self.assertEqual(set_policy(self, "audit_plan.weights", weights)[0], 200)
        self.assertEqual(score(), 70.0)
        self.assertEqual(set_policy(self, "audit_plan.weights", {"inherent": 10})[0], 400)
        for i in range(3):
            self.universe(f"Süreç {i}")
        self.assertEqual(set_policy(self, "audit_plan.selection", {"min_score": 45, "max_items": 2,
                                                                   "default_days": 7})[0], 200)
        self.assertEqual(set_policy(self, "audit_plan.selection", {"min_score": 45, "max_items": 0,
                                                                   "default_days": 7})[0], 400)
        plan = self.plan()
        added = self.ok("POST", f"/audit_plans/{plan}/generate", {}, app=self.auditor)
        self.assertEqual(added["added"], 2)
        self.assertEqual({i["planned_days"] for i in added["items"]}, {7})
        self.assertEqual(self.call("POST", f"/audit_plans/{plan}/generate", {"limit": 500}, app=self.auditor)[0], 400)

    def test_program_hedefi_riski_gozden_gecirme_ve_yetkinlik(self):            # DNT-AN-07
        plan = self.plan(capacity_days=40, objectives="Kritik süreçler üç yılda bir denetlenir",
                         program_risks="Denetçi kapasitesi sınırlı")
        self.ok("POST", "/audit_plan_items", {"plan_id": plan, "universe_id": self.universe("Satın alma"),
                                              "planned_days": 5}, app=self.auditor)
        note = {"note": "Hedeflerin yarısı ilk çeyrekte karşılandı; kapasite yeterli."}
        self.assertEqual(self.call("POST", f"/audit_plans/{plan}/review", note, app=self.auditor)[0], 409)
        self.ok("POST", f"/audit_plans/{plan}/approve", {})
        self.ok("PATCH", f"/audit_plans/{plan}", {"program_risks": "Kapasite ve dış kaynak bağımlılığı"}, app=self.auditor)
        self.assertEqual(self.call("PATCH", f"/audit_plans/{plan}", {"objectives": "Değişti"}, app=self.auditor)[0], 409)
        self.assertEqual(self.call("POST", f"/audit_plans/{plan}/review", {"note": "kısa"}, app=self.auditor)[0], 400)
        ctx = self.ok("POST", f"/audit_plans/{plan}/review", note, app=self.auditor)
        self.assertEqual((ctx["reviewed_by"], ctx["review_note"]), ("denetci", note["note"]))
        competence = {"username": "denetci", "standard_id": self.std, "competence": "lead_auditor",
                      "qualification": "ISO 27001 baş denetçi belgesi", "valid_until": day(300)}
        self.assertEqual(self.call("POST", "/auditor_competences", competence, app=self.auditor)[0], 403)
        cid = self.ok("POST", "/auditor_competences", competence)["id"]
        self.assertEqual(self.ok("GET", f"/auditor_competences/{cid}")["competence"], "lead_auditor")


class EvrenSinyalleri(Base68):
    def reasons(self, uid):
        return next(p for p in self.ok("GET", "/audit_universe/priorities") if p["universe_id"] == uid)["reasons"]

    def risk(self, score, **kw):
        rid = self.ok("POST", "/supplier_risks", {"title": "Sentetik risk", "category": "technology", "owner": "dev",
                                                  "entity_name": "Sentetik varlık", **kw})["id"]
        with self.db() as db:
            db.execute("UPDATE tdr_supplier_risks SET residual_score=?, status='open' WHERE id=?", (score, rid))
        return rid

    def test_birim_standart_ve_uygulama_sinyali(self):                         # DNT-AN-04
        unit = self.ok("POST", "/org_units", {"name": "Bilgi İşlem"})["id"]
        ctl = self.ok("POST", "/controls", {"name": "Birim kontrolü", "org_unit_id": unit})["id"]
        self.ok("POST", "/findings", {"title": "Birim bulgusu", "control_id": ctl, "severity": "low"}, app=self.auditor)
        u_unit = self.universe("BT birimi", entity_type="org_unit", org_unit_id=unit)
        self.assertIn("1 açık bulgu", self.reasons(u_unit))
        self.risk(20, org_unit_id=unit)
        self.assertIn("en yüksek açık risk 20", self.reasons(u_unit))
        self.ok("POST", "/findings", {"title": "Madde bulgusu", "clause_id": self.cl1, "severity": "low"}, app=self.auditor)
        u_std = self.universe("STD-A yönetim sistemi", entity_type="standard", standard_id=self.std)
        self.assertIn("1 açık bulgu", self.reasons(u_std))
        # uygulama: CMDB kaydından etkilenen risk
        payload = {"items": [{"sys_id": "ci-68", "name": "Muhasebe uygulaması", "ci_class": "business_app",
                              "environment": "production", "business_criticality": "high"}]}
        self.app.dispatch("POST", "/api/tdr/cmdb/cis/bulk", {"X-API-Key": KEY}, json.dumps(payload).encode())
        ci = next(c["id"] for c in self.ok("GET", "/cmdb_cis") if c["name"] == "Muhasebe uygulaması")
        risk = self.risk(16)
        self.ok("POST", f"/supplier_risks/{risk}/cis", {"ci_ids": [ci]})
        u_app = self.universe("Muhasebe uygulaması", entity_type="application", ci_id=ci)
        self.assertIn("en yüksek açık risk 16", self.reasons(u_app))
        self.assertEqual(self.call("POST", "/audit_universe", {"name": "Yok", "ci_id": 999999}, app=self.auditor)[0], 400)
        # birimin sürecinin denetimi son denetim sayılır
        proc = self.ok("POST", "/processes", {"name": "BT operasyonu", "org_unit_id": unit})["id"]
        self.ok("PATCH", f"/audits/{self.audit}", {"process_ids": [proc]}, app=self.auditor)
        self.start()
        self.ok("PATCH", f"/audits/{self.audit}", self.done(untested_reason="Kontrol bu denetimde örneklenmedi; sonraki "
                                                                           "denetime bırakıldı."), app=self.auditor)
        self.assertTrue(any(r.startswith("son denetim") for r in self.reasons(u_unit)))


# ------------------------------------------------------------------ 6.2 denetim yürütme

class EkipTarafsizligi(Base68):
    def test_cakisma_uyarisi_yetkinlik_ve_politikayla_engel(self):              # DNT-AN-09
        with self.db() as db:
            add_user(db, "denetci", "AUDITOR")
            add_user(db, "ayse", "UNIT_USER")
        self.ok("PATCH", f"/audits/{self.audit}", {"lead_auditor": "denetci", "auditors": "ayse; Dış Uzman"},
                app=self.auditor)
        checks = self.ok("GET", f"/audits/{self.audit}/context")["team_checks"]
        self.assertEqual([m["username"] for m in checks["members"]], ["denetci", "ayse", "Dış Uzman"])
        self.assertTrue(any(c.startswith("ayse:") and "kontrollerin sahibi" in c for c in checks["conflicts"]))
        self.assertTrue(any(c.startswith("denetci:") for c in checks["competence"]))       # yetkinlik kaydı yok
        self.assertFalse(any(c.startswith("Dış Uzman") for c in checks["competence"]))  # kurum dışı kişi
        self.assertEqual(checks["mode"], "warn")
        self.assertEqual(set_policy(self, "audit.independence", '"block"')[0], 200)
        status, body = self.call("PATCH", f"/audits/{self.audit}", {"status": "in_progress", "actual_start": day(-1)},
                                 app=self.auditor)
        self.assertEqual(status, 409)
        self.assertIn("tarafsızlık", body["error"])
        self.ok("PATCH", f"/audits/{self.audit}", {"auditors": "Dış Uzman"}, app=self.auditor)
        self.start()
        self.ok("POST", "/auditor_competences", {"username": "denetci", "competence": "lead_auditor"})
        self.assertEqual(self.ok("GET", f"/audits/{self.audit}/context")["team_checks"]["competence"], [])
        self.assertIsNone(self.external([self.audit])(f"/audits/{self.audit}/context")[1]["team_checks"])  # dış denetçi


class KagitVeTestSonucu(Base68):
    def test_kagit_test_sonucuna_baglanir_celiski_engellenir(self):              # DNT-AN-12
        self.start()
        run = self.ok("POST", "/executions", {"control_id": self.ctl, "audit_id": self.audit, "status": "pass"},
                      app=self.auditor)["execution_id"]
        wp = self.ok("POST", "/workpapers", {"audit_id": self.audit, "control_id": self.ctl, "title": "Yedek testi",
                                             "procedure": "25 günlük örneklendi", "result": "fail",
                                             "conclusion": "Etkin değil"}, app=self.auditor)["id"]
        ctx = self.ok("GET", f"/audits/{self.audit}/context")
        self.assertIn("çelişiyor", next(w for w in ctx["workpapers"] if w["id"] == wp)["mismatch"])
        self.assertEqual(self.call("POST", f"/workpapers/{wp}/submit", {}, app=self.auditor)[0], 409)
        self.ok("PATCH", f"/workpapers/{wp}", {"result": "pass", "conclusion": "Etkin"}, app=self.auditor)
        self.assertEqual(self.ok("POST", f"/workpapers/{wp}/submit", {}, app=self.auditor)["execution_id"], run)
        other = self.ok("POST", "/audits", {"name": "Başka denetim", "standard_ids": [self.std], "clause_ids": [self.cl1]})["id"]
        self.ok("PATCH", f"/audits/{other}", {"status": "in_progress", "actual_start": day(0)})
        foreign = self.ok("POST", "/executions", {"control_id": self.ctl, "audit_id": other, "status": "pass"},
                          app=self.auditor2)["execution_id"]
        self.assertEqual(self.call("POST", "/workpapers", {"audit_id": self.audit, "title": "Bağ",
                                                           "execution_id": foreign}, app=self.auditor)[0], 400)
        linked = self.ok("POST", "/workpapers", {"audit_id": self.audit, "title": "Bağ", "execution_id": run},
                         app=self.auditor)["id"]
        self.assertEqual(self.ok("GET", f"/workpapers/{linked}")["control_id"], self.ctl)   # kontrol sonuçtan gelir


class GecisTablosu(Base68):
    def test_planlanan_denetime_sonuc_yazilmaz_devam_eden_iptal_edilmez(self):  # DNT-AN-14
        from tedarik.modules.grc import AUDIT_TRANSITIONS_DEFAULT
        body = {"control_id": self.ctl, "audit_id": self.audit, "status": "pass"}
        status, err = self.call("POST", "/executions", body, app=self.auditor)
        self.assertEqual(status, 409)
        self.assertIn("başlatılmadı", err["error"])
        self.start()
        self.ok("POST", "/executions", body, app=self.auditor)
        status, err = self.call("PATCH", f"/audits/{self.audit}", {"status": "cancelled"}, app=self.auditor)
        self.assertEqual(status, 409)
        self.assertIn("geçiş", err["error"])
        self.assertEqual(self.ok("GET", f"/audits/{self.audit}/context")["next_statuses"], ["completed"])  # arayüz düğmeleri
        bad = dict(AUDIT_TRANSITIONS_DEFAULT, completed=["in_progress"])
        self.assertEqual(set_policy(self, "audit.transitions", bad)[0], 400)
        self.assertEqual(set_policy(self, "audit.transitions",
                                    dict(AUDIT_TRANSITIONS_DEFAULT, in_progress=["completed", "cancelled"]))[0], 200)
        self.assertEqual(self.ok("PATCH", f"/audits/{self.audit}", {"status": "cancelled"}, app=self.auditor)["status"],
                         "cancelled")


# ------------------------------------------------------------------ 6.3 kanıt talepleri ve kanıt

class KanitTalebiKurallari(Base68):
    def request(self, **kw):
        return {"title": "Yedek günlükleri", "audit_id": self.audit, "control_id": self.ctl, "assignee": "ayse",
                "due_date": day(10), **kw}

    def test_tekil_kayitta_kontrol_basina_tek_acik_talep(self):                 # DNT-AN-19
        first = self.ok("POST", "/evidence_requests", self.request(), app=self.auditor)["id"]
        status, body = self.call("POST", "/evidence_requests", self.request(), app=self.auditor)
        self.assertEqual(status, 409)
        self.assertIn("açık kanıt talebi", body["error"])
        self.ok("POST", f"/evidence_requests/{first}/cancel", {"note": "Yanlış açıldı"}, app=self.auditor)
        self.ok("POST", "/evidence_requests", self.request(), app=self.auditor)

    def test_suresi_dolan_kanit_kendiliginden_ve_teslimde_sunucu_denetimi(self):  # DNT-AN-21
        old = self.ok("POST", "/evidence/upload", {"title": "Eski günlük", "file_name": "eski.txt", "expires_at": day(-1),
                                                    "content_base64": b64(b"eski"), "controls": [self.ctl]},
                      app=self.auditor)["id"]
        other_ctl = self.ok("POST", "/controls", {"name": "Başka kontrol"})["id"]
        foreign = self.ok("POST", "/evidence/upload", {"title": "Başka kanıt", "file_name": "b.txt",
                                                        "content_base64": b64(b"b"), "controls": [other_ctl]},
                          app=self.auditor)["id"]
        req = self.ok("POST", "/evidence_requests", self.request(), app=self.auditor)["id"]
        self.assertEqual(self.call("POST", f"/evidence_requests/{req}/submit", {"evidence_id": old}, app=self.owner)[0], 409)
        self.assertEqual(self.call("POST", f"/evidence_requests/{req}/submit", {"evidence_id": foreign},
                                   app=self.owner)[0], 400)
        self.run_jobs()
        self.assertEqual(self.ok("GET", f"/evidence/{old}")["status"], "expired")
        self.assertEqual(self.ok("GET", f"/evidence/{foreign}")["status"], "current")
        log = self.ok("GET", f"/audit_log?object_type=evidence&object_id={old}")
        self.assertTrue(any(e["actor"] == "system" and e["method"] == "UPDATE" for e in log))


class DisDenetciKisitliKanit(Base68):
    def test_kisitli_kanit_ayri_izin_olmadan_gorunmez(self):                    # DNT-AN-22
        unit = self.ok("POST", "/org_units", {"name": "Güvenlik"})["id"]
        uploader = self.make(role="UNIT_USER", user="yukleyen", units=str(unit))
        colleague = self.make(role="UNIT_USER", user="meslektas", units=str(unit))
        restricted = self.ok("POST", "/evidence/upload", {
            "title": "Sızma testi raporu", "confidentiality": "restricted", "org_unit_id": unit, "file_name": "rapor.txt",
            "content_base64": b64(b"sentetik gizli rapor"), "audits": [self.audit]}, app=uploader)["id"]
        internal = self.ok("POST", "/evidence/upload", {"title": "Yedek günlüğü", "file_name": "g.txt",
                                                         "content_base64": b64(b"g"), "audits": [self.audit]},
                           app=self.auditor)["id"]
        self.start()
        run = self.ok("POST", "/executions", {"control_id": self.ctl, "audit_id": self.audit, "status": "pass",
                                              "evidence_ids": [restricted]}, app=self.auditor)["execution_id"]
        get = self.external([self.audit])
        self.assertEqual({e["id"] for e in get("/evidence")[1]}, {internal})               # listeleme
        self.assertEqual(get(f"/evidence/{restricted}")[0], 404)                           # görüntüleme
        self.assertEqual(get(f"/evidence/{restricted}/context")[0], 404)
        self.assertEqual(get(f"/evidence/{restricted}/files/1")[0], 404)                   # indirme
        self.assertEqual(get(f"/evidence/{internal}/files/1")[0], 200)
        self.assertEqual([e["id"] for e in get(f"/audits/{self.audit}/context")[1]["evidence"]], [internal])
        frozen = get(f"/executions/{run}/context")[1]["evidence"][0]
        self.assertTrue(frozen["restricted"])
        self.assertEqual(frozen["title"], "Kısıtlı kanıt")
        reason = {"open": True, "reason": "Belgelendirme denetçisi raporu incelemeli"}
        self.assertEqual(self.call("POST", f"/evidence/{restricted}/external-access", {"open": True}, app=uploader)[0], 400)
        self.assertEqual(self.call("POST", f"/evidence/{restricted}/external-access", reason, app=colleague)[0], 404)
        opened = self.ok("POST", f"/evidence/{restricted}/external-access", reason, app=uploader)
        self.assertEqual(opened["external_visible"], 1)
        self.assertEqual(get(f"/evidence/{restricted}/files/1")[0], 200)
        self.assertIn(restricted, {e["id"] for e in get("/evidence")[1]})
        self.assertFalse(get(f"/executions/{run}/context")[1]["evidence"][0].get("restricted"))
        log = [e for e in self.ok("GET", f"/audit_log?object_type=evidence&object_id={restricted}")
               if e["method"] == "EXTERNAL_ACCESS"]
        self.assertEqual([e["actor"] for e in log], ["yukleyen"])
        self.assertEqual(self.call("PATCH", f"/evidence/{restricted}", {"external_visible": 0}, app=self.auditor)[0], 400)
        self.ok("POST", f"/evidence/{restricted}/external-access", {"open": False}, app=self.auditor)
        self.assertEqual(get(f"/evidence/{restricted}")[0], 404)
        self.assertEqual(self.call("POST", f"/evidence/{internal}/external-access", reason, app=self.auditor)[0], 400)


# ------------------------------------------------------------------ 6.4 bulgular

class BulguKurallari(Base68):
    def test_kapanista_kok_neden(self):                                           # DNT-AN-25
        fid = self.ok("POST", "/findings", {"title": "Günlük adı tutarsız", "severity": "low", "owner": "ayse"},
                      app=self.auditor)["id"]
        status, body = self.call("PATCH", f"/findings/{fid}", {"status": "closed", "closure_note": "Düzeltildi."},
                                 app=self.auditor)
        self.assertEqual(status, 400)
        self.assertIn("kök neden", body["error"])
        self.assertTrue(self.ok("GET", f"/findings/{fid}/context")["root_cause_required"])
        self.assertEqual(set_policy(self, "finding.closure_requires_root_cause", ["high", "critical"])[0], 200)
        self.assertFalse(self.ok("GET", f"/findings/{fid}/context")["root_cause_required"])
        self.assertEqual(self.ok("PATCH", f"/findings/{fid}", {"status": "closed", "closure_note": "Düzeltildi."},
                                 app=self.auditor)["status"], "closed")
        self.assertEqual(set_policy(self, "finding.closure_requires_root_cause", ["orta"])[0], 400)

    def test_otomatik_bulgu_ve_dof_sahibine_bildirilir_sure_politikadan(self):   # DNT-AN-26, 27, 33
        self.start()
        body = {"control_id": self.ctl, "audit_id": self.audit, "status": "fail", "details": "Üç gün yedek yok",
                "severity": "high"}
        res = self.ok("POST", "/executions", body, app=self.auditor)
        self.assertEqual(users_of(self, "finding.assigned"), ["ayse"])
        self.assertEqual(self.ok("GET", f"/findings/{res['finding_id']}")["due_date"], day(30))
        self.assertEqual(set_policy(self, "finding.due_days", {"critical": 10, "high": 20, "medium": 40, "low": 80})[0], 200)
        again = self.ok("POST", "/executions", body, app=self.auditor)
        self.assertEqual(self.ok("GET", f"/findings/{again['finding_id']}")["due_date"], day(20))
        self.assertEqual(set_policy(self, "finding.due_days", {"critical": 30, "high": 20, "medium": 40, "low": 80})[0], 400)
        self.ok("POST", "/grc_actions", {"title": "Yedek izleme", "finding_id": res["finding_id"], "owner": "ayse",
                                         "due_date": day(20)}, app=self.auditor)
        self.assertEqual(users_of(self, "action.assigned"), ["ayse"])

    def test_yanit_suresi_gecikme_ve_katilmama_yukselmesi(self):                 # DNT-AN-27
        with self.db() as db:
            add_user(db, "yonetici", "ADMIN")
        fid = self.ok("POST", "/findings", {"title": "Yedek doğrulaması yok", "audit_id": self.audit, "owner": "ayse",
                                            "severity": "medium"}, app=self.auditor)["id"]
        self.assertEqual(set_policy(self, "finding.response_days", 7)[0], 200)
        self.assertEqual(self.ok("POST", f"/findings/{fid}/request-response", {}, app=self.auditor)["response_due"], day(7))
        with self.db() as db:
            db.execute("UPDATE tdr_findings SET response_due=? WHERE id=?", (day(-1), fid))
        self.run_jobs()
        self.run_jobs()
        self.assertEqual(len(notes(self, "finding.response_overdue")), 1)                # günde bir kez
        self.assertEqual(users_of(self, "finding.response_overdue"), ["ayse"])
        f = self.ok("POST", f"/findings/{fid}/response", {"response_status": "disagreed", "management_response":
                                                           "Yedek doğrulaması başka sistemde yapılıyor."}, app=self.owner)
        self.assertEqual(f["escalation_status"], "pending")
        self.assertIn("yonetici", users_of(self, "finding.escalated"))
        self.assertEqual([x["id"] for x in self.ok("GET", "/my-work")["findings_escalated"]], [fid])
        decision = {"decision": "maintain", "note": "Bulgu geçerli; başka sistemdeki kanıt sunulmadı."}
        self.assertEqual(self.call("POST", f"/findings/{fid}/escalation", decision, app=self.auditor)[0], 403)
        self.assertEqual(self.call("POST", f"/findings/{fid}/escalation", {"decision": "maintain"})[0], 400)
        f = self.ok("POST", f"/findings/{fid}/escalation", decision)
        self.assertEqual((f["escalation_status"], f["status"], f["escalation_by"]), ("maintained", "open", "dev"))
        self.assertEqual(self.call("POST", f"/findings/{fid}/escalation", decision)[0], 409)
        self.assertIn("ayse", users_of(self, "finding.escalated"))
        # ikinci bulgu: Yönetici riski kabul eder
        fid2 = self.ok("POST", "/findings", {"title": "Arşiv testi yok", "audit_id": self.audit, "owner": "ayse",
                                             "severity": "low"}, app=self.auditor)["id"]
        self.ok("POST", f"/findings/{fid2}/response", {"response_status": "disagreed", "management_response":
                                                        "Sistem 2027'de kapanacak, test gereksiz."}, app=self.owner)
        f2 = self.ok("POST", f"/findings/{fid2}/escalation", {"decision": "accept_risk",
                                                              "note": "Sistem kapanana kadar risk kabul edildi."})
        self.assertEqual((f2["status"], f2["escalation_status"]), ("accepted", "risk_accepted"))
        self.assertEqual(self.ok("GET", f"/findings/{fid2}/context")["history"][0]["to_status"], "accepted")


class DofIadeVeDogrulama(Base68):
    def action(self, **kw):
        fid = self.ok("POST", "/findings", {"title": "Bulgu", "control_id": self.ctl, "owner": "ayse", "severity": "low"},
                      app=self.auditor)["id"]
        aid = self.ok("POST", "/grc_actions", {"title": "Yedek izleme", "finding_id": fid, "owner": "ayse",
                                               "due_date": day(20), **kw}, app=self.auditor)["id"]
        return self.ok("GET", f"/grc_actions/{aid}")

    def test_dogrulamadan_gerekceli_iade(self):                                  # DNT-AN-31
        a = self.action()
        self.assertEqual(a["action_type"], "corrective")
        self.ok("POST", f"/grc_actions/{a['id']}/progress", {"status": "validation", "resolution": "İzleme kuruldu"},
                app=self.owner)
        self.assertEqual(self.call("PATCH", f"/grc_actions/{a['id']}", {"status": "in_progress"}, app=self.auditor)[0], 409)
        self.assertEqual(self.call("POST", f"/grc_actions/{a['id']}/return", {"note": "Kanıt eksik, tekrar"},
                                   app=self.owner)[0], 403)
        self.assertEqual(self.call("POST", f"/grc_actions/{a['id']}/return", {"note": "kısa"}, app=self.auditor)[0], 400)
        back = self.ok("POST", f"/grc_actions/{a['id']}/return", {"note": "Son iki haftanın izleme kaydı yok."},
                       app=self.auditor)
        self.assertEqual((back["status"], back["return_note"]), ("in_progress", "Son iki haftanın izleme kaydı yok."))
        self.assertEqual(users_of(self, "action.returned"), ["ayse"])
        self.assertEqual(self.call("POST", f"/grc_actions/{a['id']}/return", {"note": "Yeniden iade denemesi"},
                                   app=self.auditor)[0], 409)
        self.assertEqual(self.call("PATCH", f"/grc_actions/{a['id']}", {"return_note": "x"}, app=self.auditor)[0], 400)

    def test_faaliyet_turu_etkinlik_tarihi_ve_yeniden_test(self):                # DNT-AN-32
        a = self.action(action_type="preventive", effectiveness_due=day(60), priority="high")
        self.assertEqual((a["action_type"], a["effectiveness_due"]), ("preventive", day(60)))
        self.assertEqual(self.call("POST", "/grc_actions", {"title": "x", "control_id": self.ctl, "owner": "ayse",
                                                            "due_date": day(5), "action_type": "other"},
                                   app=self.auditor)[0], 400)
        self.assertEqual(set_policy(self, "action.verification_requires_test", ["high", "critical"])[0], 200)
        self.ok("POST", f"/grc_actions/{a['id']}/progress", {"status": "validation", "resolution": "Önleyici izleme"},
                app=self.owner)
        status, body = self.call("PATCH", f"/grc_actions/{a['id']}", {"status": "completed",
                                                                      "verification_note": "Yeniden test"}, app=self.auditor)
        self.assertEqual(status, 400)
        self.assertIn("yeniden test", body["error"])
        failed = self.ok("POST", "/executions", {"control_id": self.ctl, "status": "fail", "details": "Hâlâ eksik"},
                         app=self.auditor)["execution_id"]
        other_ctl = self.ok("POST", "/controls", {"name": "Başka kontrol"})["id"]
        other = self.ok("POST", "/executions", {"control_id": other_ctl, "status": "pass"}, app=self.auditor)["execution_id"]
        passed = self.ok("POST", "/executions", {"control_id": self.ctl, "status": "pass"}, app=self.auditor)["execution_id"]
        for wrong in (failed, other):
            self.assertEqual(self.call("PATCH", f"/grc_actions/{a['id']}", {"verification_execution_id": wrong},
                                       app=self.auditor)[0], 400)
        done = self.ok("PATCH", f"/grc_actions/{a['id']}", {"status": "completed", "verification_note": "Yeniden test geçti",
                                                            "verification_execution_id": passed}, app=self.auditor)
        self.assertEqual((done["status"], done["verification_execution_id"]), ("completed", passed))


# ------------------------------------------------------------------ 6.5 rapor

class RaporYayimi(Base68):
    def test_rapor_test_ayrintilari_ve_yayimlama(self):                         # DNT-AN-36, 37
        with self.db() as db:
            add_user(db, "komite.baskani", "VIEWER")
        self.start()
        ev = self.ok("POST", "/evidence/upload", {"title": "Yedek günlüğü", "file_name": "g.txt", "content_base64":
                                                   b64(b"sentetik"), "controls": [self.ctl]}, app=self.auditor)["id"]
        self.ok("POST", "/executions", {"control_id": self.ctl, "audit_id": self.audit, "status": "pass", "sample_size": 25,
                                        "exceptions": 0, "evidence_ids": [ev]}, app=self.auditor)
        extra = self.ok("POST", "/controls", {"name": "Plan dışı kontrol"})["id"]
        self.ok("POST", "/executions", {"control_id": extra, "audit_id": self.audit, "status": "pass"}, app=self.auditor)
        draft = self.ok("GET", f"/audits/{self.audit}/report")
        row = draft["tests"][0]
        self.assertEqual((row["sample_size"], row["exceptions"], row["evidence"][0]["version"]), (25, 0, 1))
        self.assertEqual([t["name"] for t in draft["unplanned_tests"]], ["Plan dışı kontrol"])
        self.assertEqual(draft["summary"]["unplanned_tests"], 1)
        publish = f"/audits/{self.audit}/report/publish"
        self.assertEqual(self.call("POST", publish, {"recipients": ["komite.baskani"]}, app=self.auditor)[0], 409)
        self.ok("PATCH", f"/audits/{self.audit}", self.done(), app=self.auditor)
        self.assertEqual(self.call("POST", publish, {"recipients": ["komite.baskani"]}, app=self.owner)[0], 403)
        self.assertEqual(self.call("POST", publish, {"recipients": []}, app=self.auditor)[0], 400)
        out = self.ok("POST", publish, {"recipients": ["komite.baskani", "Denetim Komitesi"],
                                        "note": "Komite toplantısı için"}, app=self.auditor)
        dist = out["distributions"][0]
        self.assertEqual((dist["version"], dist["published_by"]), (1, "denetci"))
        self.assertEqual([r["username"] for r in dist["recipients"]], ["komite.baskani", None])
        self.assertEqual(users_of(self, "audit.report_published"), ["komite.baskani"])
        sealed = self.ok("GET", f"/audits/{self.audit}/report")
        self.assertEqual(len(sealed["distributions"]), 1)
        self.assertEqual(self.external([self.audit])(f"/audits/{self.audit}/report")[1]["distributions"], [])
        self.assertEqual(sealed["unplanned_tests"][0]["result"], "pass")
        with self.db() as db:
            with self.assertRaises(Exception):
                db.execute("UPDATE tdr_audit_report_distributions SET note='değişti'")


# ------------------------------------------------------------------ 6.7 SoA

class SoaSurumleri(Base68):
    def soa_row(self, **query):
        q = "&".join(f"{k}={v}" for k, v in query.items())
        return next(r for r in self.ok("GET", f"/standards/{self.std}/soa" + (f"?{q}" if q else ""))["rows"]
                    if r["id"] == self.cl1)

    def test_onay_surum_ve_dahil_etme_gerekcesi(self):                         # DNT-AN-38
        self.ok("PATCH", f"/clauses/{self.cl1}", {"inclusion_justification": "Risk işleme planı R-12 gereği"})
        self.assertEqual(self.soa_row()["inclusion_justification"], "Risk işleme planı R-12 gereği")
        self.assertEqual(self.ok("GET", f"/standards/{self.std}/soa")["versions"], [])
        note = {"note": "Yönetim gözden geçirmesi 2026"}
        self.assertEqual(self.call("POST", f"/standards/{self.std}/soa/approve", note, app=self.auditor)[0], 403)
        self.assertEqual(self.call("POST", f"/standards/{self.std}/soa/approve", {})[0], 400)
        self.assertEqual(self.ok("POST", f"/standards/{self.std}/soa/approve", note)["version"], 1)
        v1 = self.ok("GET", f"/standards/{self.std}/soa?version=1")
        self.assertTrue(v1["seal"]["verified"])
        self.assertEqual(v1["seal"]["approved_by"], "dev")
        self.assertFalse(self.ok("GET", f"/standards/{self.std}/soa")["changed_since_approval"])
        self.ok("PATCH", f"/clauses/{self.cl1}", {"applicable": 0, "justification": "Kapsam dışı bırakıldı"})
        live = self.ok("GET", f"/standards/{self.std}/soa")
        self.assertTrue(live["changed_since_approval"])
        self.assertEqual((self.soa_row(version=1)["state"], self.soa_row()["state"]),
                         ("partial", "not_applicable"))                               # onaylı hâl değişmez
        self.assertEqual(self.call("GET", f"/standards/{self.std}/soa?version=1&format=csv")[0], 200)
        with self.db() as db:
            with self.assertRaises(Exception):
                db.execute("UPDATE tdr_soa_versions SET note='değişti'")

    def test_gecikmis_test_kismen_sayilir(self):                                 # DNT-AN-40
        self.ok("PATCH", f"/controls/{self.ctl}", {"frequency": "monthly"})
        past = (datetime.now(timezone.utc) - timedelta(days=70)).isoformat(timespec="seconds")
        self.ok("POST", "/executions", {"control_id": self.ctl, "status": "pass", "executed_at": past}, app=self.auditor)
        code = self.ok("GET", f"/controls/{self.ctl}")["code"]
        row = self.soa_row()
        self.assertEqual((row["state"], row["stale"], row["controls"][0]["test_state"]), ("partial", [code], "overdue"))
        self.assertEqual(set_policy(self, "soa.stale_tests_partial", False)[0], 200)
        self.assertEqual(self.soa_row()["state"], "implemented")

    def test_dis_denetci_soa_politikayla_ve_atanmis_standartla(self):          # DNT-AN-41
        other_std = self.ok("POST", "/standards", {"code": "STD-C", "name": "Sentetik C", "version": "1"})["id"]
        get = self.external([self.audit])
        self.assertFalse(get("/metadata")[1]["external_soa"])
        self.assertEqual(get(f"/standards/{self.std}/soa")[0], 403)
        self.assertEqual(set_policy(self, "audit.external_soa", True)[0], 200)
        status, soa = get(f"/standards/{self.std}/soa")
        self.assertEqual(status, 200)
        self.assertEqual([r["code"] for r in soa["rows"]], ["5.1"])
        self.assertEqual(get(f"/standards/{other_std}/soa")[0], 404)
        self.assertTrue(get("/metadata")[1]["external_soa"])


# ------------------------------------------------------------------ 6.8 sertifikalar

class Sertifikalar(Base68):
    def test_sure_dolunca_durum_ve_hatirlatma_durur(self):                       # DNT-AN-42
        cert = self.ok("POST", "/certifications", {"title": "ISO 27001", "expires_on": day(5), "issued_on": day(-1000),
                                                   "owner": "ayse"}, app=self.auditor)["id"]
        with self.db() as db:
            db.execute("UPDATE tdr_certifications SET expires_on=? WHERE id=?", (day(-1), cert))
        self.run_jobs()
        self.run_jobs()
        self.assertEqual(self.ok("GET", f"/certifications/{cert}")["status"], "expired")
        self.assertEqual([s for _, s in notes(self, "certification.expiring")], ["Sertifikanın süresi doldu: ISO 27001"])

    def test_tarih_tur_kanit_ve_denetimle_baglanti(self):                       # DNT-AN-44
        base = {"title": "ISO 9001", "standard_id": self.std, "issued_on": day(-100), "expires_on": day(900)}
        self.assertEqual(self.call("POST", "/certifications", {**base, "next_surveillance": day(1000)},
                                   app=self.auditor)[0], 400)
        self.assertEqual(self.call("POST", "/certifications", {**base, "last_audit_id": self.audit}, app=self.auditor)[0], 400)
        self.assertEqual(self.call("POST", "/certifications", {**base, "evidence_id": 999999}, app=self.auditor)[0], 400)
        cert = self.ok("POST", "/certifications", {**base, "next_surveillance": day(265)}, app=self.auditor)["id"]
        self.ok("PATCH", f"/audits/{self.audit}", {"kind": "certification"}, app=self.auditor)
        self.start()
        self.ok("PATCH", f"/audits/{self.audit}", self.done(untested_reason="Belgelendirme denetimi örneklemle "
                                                                           "yürütüldü; kontrol test edilmedi."),
                app=self.auditor)
        self.assertEqual(self.ok("GET", f"/certifications/{cert}")["last_audit_id"], self.audit)


# ------------------------------------------------------------------ 6.9 arşiv ve dış denetçi

class ArsivSuzgeci(Base68):
    def test_tarih_suzgeci_tum_bolumlerde_ve_kesilme_bilgisi(self):             # DNT-AN-49
        fid = self.ok("POST", "/findings", {"title": "Yedek bulgusu", "control_id": self.ctl, "severity": "low"},
                      app=self.auditor)["id"]
        self.ok("POST", "/evidence/upload", {"title": "Yedek kanıtı", "file_name": "y.txt", "content_base64": b64(b"y"),
                                             "controls": [self.ctl]}, app=self.auditor)
        now = self.ok("GET", "/assurance/search?q=Yedek")
        self.assertEqual(([f["id"] for f in now["findings"]], len(now["evidence"])), ([fid], 1))
        self.assertIn("truncated_sections", now["summary"])
        old = self.ok("GET", "/assurance/search?q=Yedek&from=2001-01-01&to=2001-12-31")
        self.assertEqual((old["findings"], old["evidence"], old["audits"]), ([], [], []))
        self.assertEqual(old["period"], {"from": "2001-01-01", "to": "2001-12-31"})
        self.assertEqual(self.call("GET", "/assurance/search?q=Yedek&from=dün")[0], 400)


class DisDenetciIzleri(Base68):
    def test_okuma_izi_sure_bildirimi_ve_meta_veri(self):                       # DNT-AN-48, 50
        from tedarik.http import external_allowed
        from tedarik.meta import EXTERNAL_RESOURCES
        get = self.external([self.audit], expires=10)
        self.assertEqual(get(f"/audits/{self.audit}/context")[0], 200)
        reads = lambda: [(r["object_type"], r["object_id"]) for r in self.ok("GET", "/audit_log?actor=dis.denetci&limit=500")
                         if r["method"] == "READ"]
        self.assertIn(("audits", str(self.audit)), reads())
        before = len(reads())
        get("/metadata")
        self.assertEqual(len(reads()), before)                                    # meta veri okuma sayılmaz
        self.assertEqual(set_policy(self, "audit.external_read_log", False)[0], 200)
        get(f"/audits/{self.audit}")
        self.assertEqual(len(reads()), before)
        self.run_jobs()                                                           # erişim sonu yaklaşıyor (K-062 md. 5)
        self.assertIn("dis.denetci", users_of(self, "platform_access.expiring"))
        meta = get("/metadata")[1]
        self.assertTrue(set(meta["resources"]) <= EXTERNAL_RESOURCES)
        self.assertIn("audits", meta["resources"])
        self.assertNotIn("suppliers", meta["resources"])
        self.assertFalse(any(r["can_write"] for r in meta["resources"].values()))
        self.assertEqual(meta["permissions"], {"read": True, "write": False, "manage": False, "admin": False})
        for name in EXTERNAL_RESOURCES:
            self.assertTrue(external_allowed("GET", f"/api/tdr/{name}/1"), name)


if __name__ == "__main__":
    unittest.main()
