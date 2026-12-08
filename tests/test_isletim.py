"""Ö4 — işletim ve süreklilik (K-049): zamanlanmış işlerin çalışma kaydı ve sağlık kontrolü, kapalı kanalın
bildirim kaydı, Entra modunda rol alıcıları, geçici parolanın süresi. Veri sentetiktir."""
import contextlib
import io
import json
import os
from datetime import datetime, timedelta, timezone
from unittest import mock

from test_guvence import GuvenceBase
from test_tedarik import Base

from tedarik import bootstrap, jobs, notify
from tedarik.auth import role_holders
from tedarik.modules import operations

NOW = "2026-01-01T00:00:00+00:00"
HOST, ORIGIN = "127.0.0.1:8090", "http://127.0.0.1:8090"


def user(db, username, role=None, entra_role=None, expires=None, external=0):
    uid = db.execute("INSERT INTO users (username, display_name, is_active, created_at) VALUES (?,?,1,?)",
                     (username, username, NOW)).lastrowid
    if role:
        db.execute("INSERT INTO tdr_user_roles (user_id, role, assigned_by, assigned_at) VALUES (?,?,?,?)",
                   (uid, role, "test", NOW))
    if entra_role:
        db.execute("INSERT INTO auth_sessions (token_hash, user_id, created_at, expires_at, auth_scope, app_role) "
                   "VALUES (?,?,?,?,?,?)", (f"h-{username}", uid, NOW, "2099-01-01T00:00:00+00:00", "entra", entra_role))
    if expires or external:
        db.execute("INSERT INTO tdr_user_access (user_id, expires_on, external, updated_by, updated_at) VALUES (?,?,?,?,?)",
                   (uid, expires, external, "test", NOW))
    return uid


class IsKaydi(Base):
    def env_patch(self, **extra):
        return mock.patch.dict(os.environ, self.env(**extra))

    def test_calisma_sonucu_kaydedilir_hata_bildirilir_kayit_degismez(self):
        """PLT-AN-45: her iş sonucu, süresi ve hatasıyla kaydedilir; hata Yöneticilere bildirilir."""
        with self.db() as db:
            user(db, "yonetici", role="ADMIN")
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(jobs.run(self.app, "grc.run", lambda db: "3 otomatik kontrol çalıştı"), 0)
            self.assertEqual(jobs.run(self.app, "cmdb.sync", lambda db: (_ for _ in ()).throw(jobs.Skipped("CMDB kapalı"))), 0)

            def broken(db):
                db.execute("INSERT INTO tdr_policies (code, value_json) VALUES ('test.yarim', '1')")
                raise RuntimeError("bağlantı koptu")
            self.assertEqual(jobs.run(self.app, "notify.digest", broken), 1)

            def partial(db):                     # iş kendi hata kaydını yazar; değişiklik korunur, iş "hata" olur
                db.execute("INSERT INTO tdr_policies (code, value_json) VALUES ('test.korunan', '1')")
                raise jobs.Failed("Senkron başarısız")
            self.assertEqual(jobs.run(self.app, "backup", partial), 1)
        runs = {r["job"]: r for r in self.ok("GET", "/job_runs?limit=10")}
        self.assertEqual((runs["grc.run"]["status"], runs["grc.run"]["summary"]), ("ok", "3 otomatik kontrol çalıştı"))
        self.assertEqual((runs["cmdb.sync"]["status"], runs["cmdb.sync"]["summary"]), ("skipped", "CMDB kapalı"))
        self.assertEqual(runs["notify.digest"]["status"], "failed")
        self.assertIn("bağlantı koptu", runs["notify.digest"]["error"])
        self.assertEqual(runs["backup"]["error"], "Senkron başarısız")
        codes = [p["code"] for p in self.ok("GET", "/policies?limit=200")]
        self.assertNotIn("test.yarim", codes)                        # hata veren işin yarım işlemi geri alınır
        self.assertIn("test.korunan", codes)
        alerts = [n for n in self.ok("GET", "/notifications?limit=50") if n["event"] == "job.failed"]
        self.assertEqual({n["username"] for n in alerts if n["channel"] == "email"}, {"yonetici"})
        self.assertTrue(all(n["status"] == "skipped" for n in alerts))   # kanallar kapalı: atlandı olarak kayıtlı
        # çalışma kaydı değişmez
        with self.assertRaises(Exception):
            with self.db() as db:
                db.execute("UPDATE tdr_job_runs SET status='ok'")
        # yalnızca Yönetici okur
        viewer = self.make(role="VIEWER", user="izleyici")
        self.assertEqual(self.call("GET", "/jobs/status", app=viewer)[0], 403)
        self.assertEqual(self.call("GET", "/job_runs", app=viewer)[0], 403)

    def test_durum_gecikme_ve_saglik_kontrolu(self):
        """Beklenen aralık politikadan okunur; geciken, hata veren ve hiç çalışmayan iş sağlık kontrolünde görünür."""
        with self.db() as db:
            jobs.record(db, "notify.deliver", "ok", "Gönderildi 0")
            jobs.record(db, "grc.run", "failed", error="Sorgu hatası")
            old = (datetime.now(timezone.utc) - timedelta(hours=30)).isoformat(timespec="seconds")
            db.execute("INSERT INTO tdr_job_runs (job, started_at, finished_at, status, summary) VALUES (?,?,?,?,?)",
                       ("backup", old, old, "ok", "Yedek alındı"))
            jobs.record(db, "backup.offsite", "skipped", "Sunucu dışı kopya yapılandırılmamış")
        state = {j["job"]: j for j in self.ok("GET", "/jobs/status")["jobs"]}
        self.assertEqual(len(state), len(operations.JOBS))
        self.assertEqual({k: state[k]["state"] for k in ("notify.deliver", "grc.run", "backup", "backup.offsite",
                                                         "restore.test")},
                         {"notify.deliver": "ok", "grc.run": "failed", "backup": "late", "backup.offsite": "skipped",
                          "restore.test": "never"})
        self.assertIsNotNone(state["backup"]["last_ok_at"])
        check = next(c for c in self.ok("GET", "/health-check")["checks"] if c["key"] == "jobs_late_or_failed")
        self.assertEqual(check["severity"], "high")
        flagged = {i["code"] for i in check["items"]}
        self.assertIn("grc.run", flagged)
        self.assertIn("backup", flagged)
        self.assertNotIn("notify.deliver", flagged)
        # politika: 0 → izlenmez; geçersiz değer reddedilir
        policy = next(p for p in self.ok("GET", "/policies?limit=200") if p["code"] == "jobs.max_age_hours")
        value = json.loads(policy["value_json"])
        self.assertEqual(self.call("PATCH", f"/policies/{policy['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps({"bilinmeyen": 1})})[0], 400)
        self.ok("PATCH", f"/policies/{policy['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps({**value, "backup": 0, "restore.test": 0})})
        state = {j["job"]: j["state"] for j in self.ok("GET", "/jobs/status")["jobs"]}
        self.assertEqual((state["backup"], state["restore.test"]), ("off", "off"))
        viewer = self.make(role="VIEWER", user="izleyici")
        self.assertNotIn("jobs_late_or_failed", {c["key"] for c in self.ok("GET", "/health-check", app=viewer)["checks"]})

    def test_komut_satiri_isleri_kayda_gecer(self):
        """Python işleri (bildirim, otomatik kontrol, CMDB) ve kabuk betiklerinin `jobs note` kaydı."""
        from tedarik import cmdb_sync, grc_run
        with self.env_patch(), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(notify.main(["deliver"]), 0)
            self.assertEqual(notify.main(["digest"]), 0)
            self.assertEqual(grc_run.main(), 0)
            self.assertEqual(jobs.main(["note", "backup", "ok", "Yedek alındı: deneme.dump (2M)",
                                        "--started", "2026-12-07T02:17:00Z"]), 0)
            self.assertEqual(jobs.main(["note", "restore.test", "failed", "pg_restore hata bildirdi"]), 0)
            with self.assertRaises(SystemExit):
                jobs.main(["note", "bilinmeyen.is", "ok", "x"])
            with self.assertRaises(SystemExit):
                jobs.main(["note", "backup", "belki", "x"])
        with self.env_patch(TEDARIK_MODULES="core,risks,cmdb"), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cmdb_sync.main([]), 0)
        with self.env_patch(TEDARIK_MODULES="core"), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(grc_run.main(), 0)                       # modül kapalı: atlandı
        runs = self.ok("GET", "/job_runs?limit=20&order=id")
        seen = [(r["job"], r["status"]) for r in runs]
        for expected in (("notify.deliver", "ok"), ("notify.digest", "ok"), ("grc.run", "ok"), ("backup", "ok"),
                         ("restore.test", "failed"), ("cmdb.sync", "ok"), ("grc.run", "skipped")):
            self.assertIn(expected, seen)
        backup = next(r for r in runs if r["job"] == "backup")
        self.assertTrue(str(backup["started_at"]).startswith("2026-12-07T02:17"))
        failed = next(r for r in runs if r["job"] == "restore.test")
        self.assertEqual((failed["summary"], failed["error"]), (None, "pg_restore hata bildirdi"))
        with self.env_patch(), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(jobs.main(["status"]), 1)                # hata veren ve hiç çalışmayan iş var
        self.assertIn("restore.test", out.getvalue())

    def test_teslim_hic_ileti_gondermiyorsa_is_hatadir(self):
        """Kanal bozuksa (her ileti hata veriyor) bildirim işi hata sayılır; deneme sayıları korunur."""
        with self.db() as db:
            db.execute("INSERT INTO tdr_integrations (kind, enabled, settings_json, created_at) VALUES "
                       "('teams', 1, '{}', ?)", (NOW,))
            notify.enqueue(db, "crisis.declared", "Kriz", "Veri merkezi kesintisi", teams=True)
        with self.env_patch(), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(notify.main(["deliver"]), 1)
        run = self.ok("GET", "/job_runs?job=notify.deliver")[0]
        self.assertEqual(run["status"], "failed")
        self.assertIn("Gönderildi 0, hata 1", run["error"])
        queued = next(n for n in self.ok("GET", "/notifications") if n["event"] == "crisis.declared")
        self.assertEqual(queued["attempts"], 1)                      # deneme sayısı geri alınmadı


class KapaliKanal(Base):
    def test_kapali_kanal_atlandi_olarak_kaydedilir_acilinca_yeniden_kuyruga_girer(self):
        """PLT-AN-26: kanal kapalıyken olay kaybolmaz; "kanal kapalı" olarak görünür. Kanal açılınca aynı olay
        (aynı tekrar anahtarıyla) kuyruğa girebilir."""
        with self.db() as db:
            db.execute("INSERT INTO users (username, email, display_name, is_active, created_at) VALUES "
                       "('ayse', 'ayse@ornek.test', 'Ayşe', 1, ?)", (NOW,))
            n = notify.enqueue(db, "crisis.declared", "Kriz", "", users=["ayse"], dedupe="kriz:9")
            again = notify.enqueue(db, "crisis.declared", "Kriz", "", users=["ayse"], dedupe="kriz:9")
        self.assertEqual((n, again), (2, 0))                          # e-posta + Teams, ikisi de atlandı; tekrar yok
        rows = self.ok("GET", "/notifications?order=id")
        self.assertEqual({(r["channel"], r["status"]) for r in rows}, {("email", "skipped"), ("teams", "skipped")})
        self.assertTrue(all(r["last_error"] == notify.CHANNEL_CLOSED for r in rows))
        with self.db() as db:
            db.execute("INSERT INTO tdr_integrations (kind, enabled, settings_json, created_at) VALUES ('email', 1, '{}', ?)",
                       (NOW,))
            self.assertEqual(notify.enqueue(db, "crisis.declared", "Kriz", "", users=["ayse"], dedupe="kriz:9"), 1)
        statuses = sorted((r["channel"], r["status"]) for r in self.ok("GET", "/notifications?order=id"))
        self.assertEqual(statuses, [("email", "queued"), ("email", "skipped"), ("teams", "skipped")])


class RolAlicilari(Base):
    def test_rol_oturum_kaynagindan_okunur(self):
        """DNT-AN-13: Entra hesabında son oturumdaki uygulama rolü, yerel hesapta rol tablosu; süresi geçmiş ve dış
        denetçi hesabı alıcı olmaz."""
        with self.db() as db:
            user(db, "yerel.denetci", role="AUDITOR")
            user(db, "entra:denetci-1", entra_role="KS.TDR.Auditor")
            user(db, "entra:eski-rol", role="AUDITOR", entra_role="KS.TDR.Viewer")   # Entra rolü esas
            user(db, "suresi.gecmis", role="AUDITOR", expires="2020-01-01")
            user(db, "dis.denetci", role="AUDITOR", external=1)
            user(db, "entra:yonetici", entra_role="KS.TDR.Admin")
            self.assertEqual(role_holders(db, ("AUDITOR",)), ["entra:denetci-1", "yerel.denetci"])
            self.assertEqual(role_holders(db, ("AUDITOR",), external=True),
                             ["dis.denetci", "entra:denetci-1", "yerel.denetci"])
            self.assertEqual(role_holders(db, ("ADMIN",)), ["entra:yonetici"])
            # Entra modunda kurumsal oturumu olmayan yerel hesap alıcı olmaz (giriş yapamaz)
            self.assertEqual(role_holders(db, ("AUDITOR",), entra_mode=True), ["entra:denetci-1"])



class CalismaKagidiAlicisi(GuvenceBase):
    def test_gozden_gecirme_bildirimi_entra_denetcisine_gider(self):
        """DNT-AN-13: Entra modunda Denetçi rolü uygulama rolünden gelir; bildirim alıcısız kalmaz."""
        with self.db() as db:
            user(db, "entra:denetci-2", entra_role="KS.TDR.Auditor")
            user(db, "denetci", role="AUDITOR")                       # hazırlayan alıcı olmaz
            db.execute("INSERT INTO tdr_integrations (kind, enabled, settings_json, created_at) VALUES ('email', 1, '{}', ?)",
                       (NOW,))
        wp = self.ok("POST", "/workpapers", {"audit_id": self.audit, "control_id": self.ctl, "title": "Yedekleme testi"},
                     app=self.auditor)["id"]
        self.ok("PATCH", f"/workpapers/{wp}", {"procedure": "25 günlük örneklem", "sample_size": 25, "exceptions_found": 0,
                                               "result": "pass", "conclusion": "Etkin"}, app=self.auditor)
        self.ok("POST", f"/workpapers/{wp}/submit", {}, app=self.auditor)
        sent = {n["username"] for n in self.ok("GET", "/notifications") if n["event"] == "workpaper.review_requested"}
        self.assertEqual(sent, {"entra:denetci-2"})


class GeciciParola(Base):
    def setUp(self):
        super().setUp()
        self.app = self.make(TEDARIK_AUTH_MODE="local")
        self.admin_password = bootstrap.run(self.app, "create", "tdradmin")

    def request(self, method, path, body=None, cookie=""):
        headers = {"Host": HOST, "Content-Type": "application/json", "Origin": ORIGIN}
        if cookie:
            headers["Cookie"] = cookie
        return self.app.dispatch(method, path, headers, json.dumps(body).encode() if body is not None else b"", "10.0.0.9")

    def login(self, username, password):
        return self.request("POST", "/api/login", {"username": username, "password": password})

    def ready(self, username, password):
        status, reply = self.login(username, password)
        self.assertEqual(status, 200)
        cookie = reply.headers["Set-Cookie"].split(";")[0]
        status, reply = self.request("POST", "/api/change-password", {"current_password": password,
                                                                      "new_password": password + "-yeni"}, cookie=cookie)
        self.assertEqual(status, 200)
        return reply.headers["Set-Cookie"].split(";")[0]

    def expire(self, username):
        with self.db() as db:
            db.execute("UPDATE tdr_temp_passwords SET expires_at=? WHERE user_id=(SELECT id FROM users WHERE username=?)",
                       ((datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(timespec="seconds"), username))

    def test_gecici_parolanin_suresi_dolar_yeni_parola_suresi_yeniden_baslatir(self):
        """PLT-AN-04: geçici parola politika süresi kadar geçerlidir; süresi dolmuşsa giriş reddedilir ve ize yazılır."""
        admin = self.ready("tdradmin", self.admin_password)
        status, created = self.request("POST", "/api/tdr/users", {"username": "zeynep", "role": "VIEWER"}, cookie=admin)
        self.assertEqual(status, 201)
        until = datetime.fromisoformat(created["temp_password_expires_at"])
        self.assertAlmostEqual((until - datetime.now(timezone.utc)).total_seconds() / 3600, 72, delta=0.1)
        users = {u["username"]: u for u in self.request("GET", "/api/tdr/users", cookie=admin)[1]}
        self.assertEqual(users["zeynep"]["temp_status"], "pending")
        self.expire("zeynep")
        status, body = self.login("zeynep", created["temporary_password"])
        self.assertEqual(status, 401)
        self.assertIn("süresi doldu", body["error"])
        users = {u["username"]: u for u in self.request("GET", "/api/tdr/users", cookie=admin)[1]}
        self.assertEqual(users["zeynep"]["temp_status"], "expired")
        with self.db() as db:
            failed = db.execute("SELECT description FROM tdr_audit_log WHERE method='LOGIN_FAILED' AND actor='zeynep'").fetchall()
        self.assertTrue(any("geçici parolanın süresi" in r["description"] for r in failed))
        # politika süresi kısaltılır; yeni geçici parola yeni süreyle başlar
        policy = next(p for p in self.request("GET", "/api/tdr/policies?limit=200", cookie=admin)[1]
                      if p["code"] == "auth.temp_password_hours")
        self.assertEqual(self.request("PATCH", f"/api/tdr/policies/{policy['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": "0"}, cookie=admin)[0], 400)
        self.assertEqual(self.request("PATCH", f"/api/tdr/policies/{policy['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": "24"}, cookie=admin)[0], 200)
        status, reset = self.request("POST", f"/api/tdr/users/{created['id']}/reset-password", {}, cookie=admin)
        self.assertEqual(status, 200)
        until = datetime.fromisoformat(reset["temp_password_expires_at"])
        self.assertAlmostEqual((until - datetime.now(timezone.utc)).total_seconds() / 3600, 24, delta=0.1)
        fresh = self.ready("zeynep", reset["temporary_password"])
        self.assertEqual(self.request("GET", "/api/me", cookie=fresh)[0], 200)
        users = {u["username"]: u for u in self.request("GET", "/api/tdr/users", cookie=admin)[1]}
        self.assertIsNone(users["zeynep"]["temp_status"])           # kendi parolası: süre uygulanmaz
        self.expire("zeynep")
        self.assertEqual(self.login("zeynep", reset["temporary_password"] + "-yeni")[0], 200)

    def test_kurulum_komutu_ve_eski_gecici_parola(self):
        """Kurulum komutunun verdiği parola da sürelidir; karar öncesi verilmiş (kaydı olmayan) geçici parola
        süresizdir ve kullanıcı listesinde "yenileyin" olarak görünür."""
        self.expire("tdradmin")
        self.assertEqual(self.login("tdradmin", self.admin_password)[0], 401)
        password = bootstrap.run(self.app, "reset", "tdradmin")
        admin = self.ready("tdradmin", password)
        status, created = self.request("POST", "/api/tdr/users", {"username": "eski", "role": "VIEWER"}, cookie=admin)
        with self.db() as db:
            db.execute("DELETE FROM tdr_temp_passwords WHERE user_id=?", (created["id"],))   # karar öncesi hesap
        self.assertEqual(self.login("eski", created["temporary_password"])[0], 200)
        users = {u["username"]: u for u in self.request("GET", "/api/tdr/users", cookie=admin)[1]}
        self.assertEqual(users["eski"]["temp_status"], "legacy")
        # başlangıç parolası (set) da süreli
        self.assertTrue(bootstrap.run(self.app, "set", "grc.yonetici", "Baslangic-Parolasi-2026"))
        self.expire("grc.yonetici")
        self.assertEqual(self.login("grc.yonetici", "Baslangic-Parolasi-2026")[0], 401)

    def test_parola_gecmisi_tekrari_reddeder(self):
        """PLT-AN-04: yeni parola son `auth.password_history` paroladan (şimdiki dahil) biri olamaz; geçici parola geçmişe
        girmez; Yönetici parolayı sıfırlasa da kullanıcının eski parolası geçmişte kalır."""
        admin = self.ready("tdradmin", self.admin_password)
        status, created = self.request("POST", "/api/tdr/users", {"username": "mert", "role": "VIEWER"}, cookie=admin)
        temp = created["temporary_password"]
        cookie = self.ready("mert", temp)                             # mert'in parolası: temp + "-yeni"
        current = temp + "-yeni"

        def change(old, new):
            nonlocal cookie
            status, reply = self.request("POST", "/api/change-password", {"current_password": old, "new_password": new},
                                         cookie=cookie)
            if status == 200:
                cookie = reply.headers["Set-Cookie"].split(";")[0]
            return status, reply
        for n in range(1, 5):                                         # 4 değişiklik: geçmişte 4 eski parola
            self.assertEqual(change(current, f"Mert-Parola-{n}-2026")[0], 200)
            current = f"Mert-Parola-{n}-2026"
        status, reply = change(current, temp + "-yeni")               # 4 değişiklik önceki parola: reddedilir
        self.assertEqual(status, 400)
        self.assertIn("son 5 parolanızdan", reply["error"])
        self.assertEqual(change(current, "Mert-Parola-1-2026")[0], 400)
        self.assertEqual(change(current, temp)[0], 200)               # geçici parola geçmişte değil
        current = temp
        self.assertEqual(change(current, temp + "-yeni")[0], 200)     # 5 değişiklik önceki: artık serbest
        current = temp + "-yeni"
        with self.db() as db:
            self.assertEqual(db.execute("SELECT count(*) AS n FROM tdr_password_history WHERE user_id=?",
                                        (created["id"],)).fetchone()["n"], 4)
        # Yönetici sıfırlar: kullanıcının bıraktığı parola geçmişe girer, geçici parola ile aynısına dönülemez
        status, reset = self.request("POST", f"/api/tdr/users/{created['id']}/reset-password", {}, cookie=admin)
        status, reply = self.login("mert", reset["temporary_password"])
        cookie = reply.headers["Set-Cookie"].split(";")[0]
        self.assertEqual(change(reset["temporary_password"], current)[0], 400)
        # politika 1: yalnızca şimdiki parolanın tekrarı reddedilir, geçmiş temizlenir
        policy = next(p for p in self.request("GET", "/api/tdr/policies?limit=200", cookie=admin)[1]
                      if p["code"] == "auth.password_history")
        self.assertEqual(self.request("PATCH", f"/api/tdr/policies/{policy['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": "1"}, cookie=admin)[0], 200)
        self.assertEqual(change(reset["temporary_password"], current)[0], 200)
        self.assertEqual(change(current, "Mert-Parola-2-2026")[0], 200)
        with self.db() as db:
            self.assertEqual(db.execute("SELECT count(*) AS n FROM tdr_password_history WHERE user_id=?",
                                        (created["id"],)).fetchone()["n"], 0)
