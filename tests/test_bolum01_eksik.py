"""Bölüm 01 [Eksik] açık noktaları (K-062): oturum süresi, kendi parolasını değiştirme, uygulama adı, parametreye
taşınan eşikler, erişim bitişi hatırlatması, parametre doğrulayıcıları, değişiklik gerekçesi ve çift onay, iyimser
eşzamanlılık, değişmez kayıt iletisi, atama bildirimleri, dışa aktarım kesilmesi, gerçek deneme çalıştırması, içe
aktarım durum adları ve sağlık puanı geçmişi. Veri sentetiktir."""
import base64
import importlib.util
import io
import json
import zipfile
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

from test_tedarik import Base

from tedarik import bootstrap, crud, migrate
from tedarik.auth import Principal

HOST, ORIGIN = "127.0.0.1:8090", "http://127.0.0.1:8090"
REASON = "Sentetik test değişikliği gerekçesi"
SYSTEM = Principal("system", "ADMIN", "system", "Zamanlanmış görev")


def ago(**delta):
    return (datetime.now(timezone.utc) - timedelta(**delta)).isoformat(timespec="seconds")


def cookie_of(reply):
    return reply.headers["Set-Cookie"].split(";")[0]


class Oturum(Base):
    """PLT-AN-03, 05, 07: hareketsizlik ve en uzun süre, kendi parolasını değiştirme, uygulama adı."""

    def setUp(self):
        super().setUp()
        self.app = self.make(TEDARIK_AUTH_MODE="local", TEDARIK_APP_NAME="Örnek <GRC> Merkezi")
        self.password = bootstrap.run(self.app, "create", "tdradmin")

    def request(self, method, path, body=None, cookie=""):
        headers = {"Host": HOST, "Content-Type": "application/json", "Origin": ORIGIN}
        if cookie:
            headers["Cookie"] = cookie
        return self.app.dispatch(method, path, headers, json.dumps(body).encode() if body is not None else b"",
                                 "10.0.0.7")

    def ready(self):
        status, reply = self.request("POST", "/api/login", {"username": "tdradmin", "password": self.password})
        self.assertEqual(status, 200)
        status, reply = self.request("POST", "/api/change-password", {"current_password": self.password,
                                                                      "new_password": self.password + "-yeni"},
                                     cookie=cookie_of(reply))
        self.assertEqual(status, 200)
        return cookie_of(reply)

    def session(self, **values):
        with self.db() as db:
            for name, value in values.items():
                db.execute(f"UPDATE auth_sessions SET {name}=?", (value,))

    def test_hareketsizlik_suresi_dolan_oturum_kapanir_ve_ize_yazilir(self):
        cookie = self.ready()
        self.assertEqual(self.request("GET", "/api/tdr/suppliers", cookie=cookie)[0], 200)
        self.session(last_seen_at=ago(minutes=29))                     # varsayılan 30 dakika: henüz geçerli
        self.assertEqual(self.request("GET", "/api/tdr/suppliers", cookie=cookie)[0], 200)
        with self.db() as db:                                           # etkinlik zamanı yenilendi
            seen = db.execute("SELECT last_seen_at FROM auth_sessions").fetchone()["last_seen_at"]
        self.assertGreater(str(seen), ago(minutes=1))
        self.session(last_seen_at=ago(minutes=31))
        self.assertEqual(self.request("GET", "/api/tdr/suppliers", cookie=cookie)[0], 401)
        with self.db() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) AS n FROM auth_sessions").fetchone()["n"], 0)
            event = db.execute("SELECT description FROM tdr_audit_log WHERE method='LOGOUT' ORDER BY id DESC").fetchone()
        self.assertIn("30 dakika hareketsizlik", event["description"])
        status, reply = self.request("GET", "/")                          # sayfa isteği giriş ekranına döner
        self.assertEqual((status, reply.headers["Location"]), (303, "/login"))

    def test_en_uzun_oturum_suresi_politikadan_okunur(self):
        cookie = self.ready()
        pol = self.request("GET", "/api/tdr/policies?code=session.max_hours", cookie=cookie)[1][0]
        status, body = self.request("PATCH", f"/api/tdr/policies/{pol['id']}", {"value_json": "13", "change_reason": REASON},
                                    cookie=cookie)
        self.assertEqual(status, 400, body)                              # en çok 12 saat (kopya modülün üst sınırı)
        self.assertEqual(self.request("PATCH", f"/api/tdr/policies/{pol['id']}", {"value_json": "2", "change_reason": REASON},
                                      cookie=cookie)[0], 200)
        self.session(created_at=ago(hours=1), last_seen_at=ago(seconds=10))
        self.assertEqual(self.request("GET", "/api/tdr/suppliers", cookie=cookie)[0], 200)
        self.session(created_at=ago(hours=3), last_seen_at=ago(seconds=10))
        self.assertEqual(self.request("GET", "/api/tdr/suppliers", cookie=cookie)[0], 401)
        with self.db() as db:
            event = db.execute("SELECT description FROM tdr_audit_log WHERE method='LOGOUT' ORDER BY id DESC").fetchone()
        self.assertIn("en uzun oturum süresi (2 saat)", event["description"])

    def test_giris_sayfasi_uygulama_adi_ve_sure_doldu_iletisi(self):
        status, reply = self.request("GET", "/login")
        page = reply.payload.content
        self.assertIn("Örnek<span> &lt;GRC&gt; Merkezi</span>", page)        # ad kaçışlı ve yapılandırmadan
        self.assertIn("<title>Örnek &lt;GRC&gt; Merkezi • Giriş</title>", page)
        self.assertNotIn("Tedarik Portalı", page)
        self.assertNotIn("Oturumunuz", page)
        self.assertIn("Oturumunuz uzun süre işlem yapılmadığı", self.request("GET", "/login?expired=1")[1].payload.content)

    def test_kullanici_kendi_parolasini_degistirir(self):
        status, reply = self.request("POST", "/api/login", {"username": "tdradmin", "password": self.password})
        forced = self.request("GET", "/change-password", cookie=cookie_of(reply))[1].payload.content
        self.assertIn("Geçici parola", forced)
        self.assertNotIn("Vazgeç", forced)
        cookie = self.ready()
        page = self.request("GET", "/change-password", cookie=cookie)[1].payload.content
        self.assertIn("Mevcut parola", page)
        self.assertIn("Vazgeç ve geri dön", page)
        status, _ = self.request("POST", "/api/change-password", {"current_password": "yanlis-parola-123",
                                                                  "new_password": "Yepyeni-Parola-2026"}, cookie=cookie)
        self.assertEqual(status, 403)
        status, reply = self.request("POST", "/api/change-password", {"current_password": self.password + "-yeni",
                                                                      "new_password": "Yepyeni-Parola-2026"}, cookie=cookie)
        self.assertEqual(status, 200)
        self.assertEqual(self.request("GET", "/api/tdr/suppliers", cookie=cookie)[0], 401)     # eski oturum kapandı
        self.assertEqual(self.request("GET", "/api/tdr/suppliers", cookie=cookie_of(reply))[0], 200)


class Parametreler(Base):
    """PLT-AN-13, 14, 22, 23, 44: eşikler parametrede, her parametrenin doğrulayıcısı, gerekçe ve çift onay."""

    def policy(self, code):
        return self.ok("GET", f"/policies?code={code}")[0]

    def patch(self, code, value, reason=REASON, app=None):
        body = {"value_json": json.dumps(value)}
        if reason is not None:
            body["change_reason"] = reason
        return self.call("PATCH", f"/policies/{self.policy(code)['id']}", body, app=app)

    def test_her_parametrenin_dogrulayicisi_var_ve_varsayilanlar_gecerli(self):
        from tedarik.modules.core import POLICY_DB_RULES, POLICY_RULES, known_policy_codes
        rows = self.ok("GET", "/policies?limit=500")
        self.assertFalse(sorted(known_policy_codes() - set(POLICY_RULES) - set(POLICY_DB_RULES)))
        with self.db() as db:
            for row in rows:                                                     # varsayılanlar kendi kuralından geçer
                value = json.loads(row["value_json"])
                if row["code"] in POLICY_RULES:
                    POLICY_RULES[row["code"]](value)
                if row["code"] in POLICY_DB_RULES:
                    POLICY_DB_RULES[row["code"]](db, value)
        for code, bad in (("session.idle_minutes", 2), ("platform_access.flag_days", {"expiring": 30}),
                          ("health.weights", {"critical": 11, "high": 3, "medium": 2, "low": 1}),
                          ("bcm.exercise_months", 0), ("datagov.dq_stale_days", "on"), ("sourcing.min_quotes", 0),
                          ("privacy.notification_hours", 96), ("privacy.subject_request_days", 31),
                          ("ai.classification_approval", "hepsi"), ("cmdb.servicenow", {"bilinmeyen": 1}),
                          ("policy.dual_control", ["olmayan.kod"])):
            if any(r["code"] == code for r in rows):
                self.assertEqual(self.patch(code, bad)[0], 400, (code, bad))

    def test_deger_degisikligi_gerekce_ister_sistem_islemi_istemez(self):
        self.assertEqual(self.patch("schedule.warning_days", 45, reason=None)[0], 400)
        self.assertEqual(self.patch("schedule.warning_days", 45, reason="kısa")[0], 400)
        self.assertEqual(self.policy("schedule.warning_days")["value_json"], "30")
        self.assertEqual(self.ok("PATCH", f"/policies/{self.policy('schedule.warning_days')['id']}",
                                 {"description": "Açıklama değişikliği gerekçe istemez"})["value_json"], "30")
        record = self.patch("schedule.warning_days", 45)[1]
        self.assertEqual((record["value_json"], record["change_reason"]), ("45", REASON))
        with self.db() as db:
            log = json.loads(db.execute("SELECT changes_json FROM tdr_audit_log WHERE object_type='policies' "
                                        "AND method='UPDATE' ORDER BY id DESC").fetchone()["changes_json"])
            from tedarik.modules.core import POLICIES
            crud.update(db, POLICIES, record["id"], {"value_json": "50"}, SYSTEM)     # kurulum / göç: gerekçesiz
        self.assertIn("change_reason", json.dumps(log))
        self.assertEqual(self.policy("schedule.warning_days")["value_json"], "50")

    def test_cift_onayli_parametre_ikinci_yonetici_onayiyla_gecerli_olur(self):
        second = self.make(role="ADMIN", user="ikinci.yonetici")
        pid = self.policy("privacy.notification_hours")["id"]
        record = self.patch("privacy.notification_hours", 48)[1]
        self.assertEqual((record["value_json"], record["pending_value_json"], record["pending_by"]), ("72", "48", "dev"))
        self.assertEqual(self.patch("privacy.notification_hours", 24)[0], 409)          # bekleyen öneri varken
        with self.db() as db:
            sent = db.execute("SELECT username FROM tdr_notifications WHERE event='policy.change_requested'").fetchall()
        self.assertNotIn("dev", {r["username"] for r in sent})                       # öneren kendine bildirim almaz
        self.assertEqual(self.call("POST", f"/policies/{pid}/decide", {"decision": "approve"})[0], 403)  # öneren onaylayamaz
        self.assertEqual(self.call("POST", f"/policies/{pid}/decide", {"decision": "withdraw"}, app=second)[0], 403)
        self.assertEqual(self.call("POST", f"/policies/{pid}/decide", {"decision": "reject", "note": "kısa"},
                                   app=second)[0], 400)
        rejected = self.ok("POST", f"/policies/{pid}/decide", {"decision": "reject", "note": "Yasal üst sınır yeterli"},
                           app=second)
        self.assertEqual((rejected["value_json"], rejected["pending_value_json"]), ("72", None))
        self.patch("privacy.notification_hours", 48)
        self.ok("POST", f"/policies/{pid}/decide", {"decision": "withdraw"})
        self.patch("privacy.notification_hours", 48)
        approved = self.ok("POST", f"/policies/{pid}/decide", {"decision": "approve", "note": "Kurul kararı"}, app=second)
        self.assertEqual((approved["value_json"], approved["pending_value_json"]), ("48", None))
        self.assertIn("onaylayan: ikinci.yonetici", approved["change_reason"])
        with self.db() as db:
            decisions = [json.loads(r["changes_json"])["decision"] for r in db.execute(
                "SELECT changes_json FROM tdr_audit_log WHERE method='DECIDE' AND object_type='policies' ORDER BY id")]
        self.assertEqual(decisions, ["reject", "withdraw", "approve"])
        # listenin kendisi her zaman çift onaylıdır; liste genişletilebilir
        self.patch("policy.dual_control", ["privacy.notification_hours", "schedule.warning_days"])
        self.assertEqual(self.policy("policy.dual_control")["pending_value_json"],
                         json.dumps(["privacy.notification_hours", "schedule.warning_days"]))
        self.ok("POST", f"/policies/{self.policy('policy.dual_control')['id']}/decide", {"decision": "approve"}, app=second)
        self.assertEqual(self.patch("schedule.warning_days", 45)[1]["pending_value_json"], "45")

    def test_erisim_isaretleri_ve_bitis_hatirlatmasi_politikadan(self):
        from tedarik.modules.platform_access import platform_access_reminders, platform_users
        today = date.today()
        with self.db() as db:
            for name, created in (("yeni.kullanici", ago(days=5)), ("sureli.kullanici", ago(days=60))):
                uid = db.execute("INSERT INTO users (username, display_name, is_active, created_at) VALUES (?,?,1,?)",
                                 (name, name, created)).lastrowid
                db.execute("INSERT INTO tdr_user_roles (user_id, role, assigned_by, assigned_at) VALUES (?, 'VIEWER', 'dev', ?)",
                           (uid, ago()))
            db.execute("INSERT INTO users (username, display_name, is_active, created_at) VALUES ('yonetici2','Y',1,?)",
                       (ago(days=90),))
            db.execute("INSERT INTO tdr_user_roles (user_id, role, assigned_by, assigned_at) SELECT id, 'ADMIN', 'dev', ? "
                       "FROM users WHERE username='yonetici2'", (ago(),))
            db.execute("INSERT INTO tdr_user_access (user_id, expires_on, external, updated_by, updated_at) SELECT id, ?, 1, "
                       "'dev', ? FROM users WHERE username='sureli.kullanici'", ((today + timedelta(days=20)).isoformat(),
                                                                               ago(days=1)))
        with self.db() as db:
            flags = {u["username"]: u["flags"] for u in platform_users(db, self.app)}
        self.assertNotIn("never_logged_in", flags["yeni.kullanici"])          # varsayılan 14 gün
        self.assertNotIn("no_second_factor", flags["yeni.kullanici"])         # K-076: yalnızca yerel girişte işaretlenir
        self.assertIn("expiring", flags["sureli.kullanici"])                   # varsayılan 30 gün
        self.patch("platform_access.flag_days", {"never_logged_in": 3, "temp_password": 7, "expiring": 10})
        with self.db() as db:
            flags = {u["username"]: u["flags"] for u in platform_users(db, self.app)}
        self.assertIn("never_logged_in", flags["yeni.kullanici"])
        self.assertNotIn("expiring", flags["sureli.kullanici"])
        self.patch("platform_access.flag_days", {"never_logged_in": 3, "temp_password": 7, "expiring": 30})
        with self.db() as db:
            platform_access_reminders(db, self.app)
            platform_access_reminders(db, self.app)                              # aynı bitiş için ikinci kez yok
            sent = db.execute("SELECT username, subject FROM tdr_notifications WHERE event='platform_access.expiring' "
                              "ORDER BY username").fetchall()
        self.assertEqual(sorted({r["username"] for r in sent}), ["sureli.kullanici", "yonetici2"])
        self.assertEqual(len(sent), 2)
        self.assertTrue(any("Platform erişiminiz" in r["subject"] for r in sent if r["username"] == "sureli.kullanici"))

    def test_islerim_ve_saglik_esikleri_politikadan(self):
        risk = self.ok("POST", "/supplier_risks", {"title": "Sentetik gözden geçirme", "category": "technology",
                                                   "owner": "dev", "entity_name": "Sentetik varlık"})["id"]
        with self.db() as db:
            db.execute("UPDATE tdr_supplier_risks SET review_date=?, last_assessed_at=?, needs_reassessment=0 WHERE id=?",
                       ((date.today() + timedelta(days=45)).isoformat(), ago(days=1), risk))
        self.assertNotIn(risk, [r["id"] for r in self.ok("GET", "/my-work").get("risks", [])])
        self.patch("schedule.warning_days", 60)
        self.assertIn(risk, [r["id"] for r in self.ok("GET", "/my-work")["risks"]])
        health = self.ok("GET", "/health-check")
        titles = {c["key"]: c["title"] for c in health["checks"]}
        self.assertTrue(titles["findings_no_action"].startswith("14 günden eski"))
        self.assertEqual(titles["core_process_not_audited"], "Son 12 ayda denetlenmemiş ana süreçler")
        self.patch("health.thresholds", {"finding_no_action_days": 7, "core_process_audit_months": 24})
        self.patch("health.weights", {"critical": 10, "high": 3, "medium": 2, "low": 0})
        health = self.ok("GET", "/health-check")
        titles = {c["key"]: c["title"] for c in health["checks"]}
        self.assertTrue(titles["findings_no_action"].startswith("7 günden eski"))
        self.assertEqual(titles["core_process_not_audited"], "Son 24 ayda denetlenmemiş ana süreçler")
        self.assertEqual(health["weights"]["critical"], 10)


class KayitButunlugu(Base):
    """PLT-AN-16, 18, 36, 37, 39: iyimser eşzamanlılık, değişmez kayıt iletisi, dışa aktarım ve deneme çalıştırması."""

    def test_baskasi_degistirdiyse_kayit_ezilmez(self):
        _, _, supplier, _ = self.base_data()
        record = self.ok("GET", f"/suppliers/{supplier}")
        stamp = record["updated_at"] or record["created_at"]
        with self.db() as db:
            db.execute("UPDATE tdr_suppliers SET updated_at=? WHERE id=?", (ago(minutes=5), supplier))
        stale = self.ok("GET", f"/suppliers/{supplier}")["updated_at"]
        self.ok("PATCH", f"/suppliers/{supplier}", {"city": "Ankara"}, headers={"If-Match": stale})   # aynı sürüm
        status, body = self.call("PATCH", f"/suppliers/{supplier}", {"city": "İzmir"}, headers={"If-Match": stale})
        self.assertEqual(status, 409)
        self.assertIn("siz düzenlerken", body["error"])
        self.assertEqual(self.ok("GET", f"/suppliers/{supplier}")["city"], "Ankara")
        self.ok("PATCH", f"/suppliers/{supplier}", {"city": "Bursa"})              # başlıksız istemci (API) denetlenmez
        self.assertTrue(stamp)
        # hiç güncellenmemiş kayıt (açılışta yazılan parametre, updated_at boş): istemci "none" gönderir
        with self.db() as db:
            policy = db.execute("SELECT id, updated_at FROM tdr_policies WHERE code='schedule.warning_days'").fetchone()
        self.assertIsNone(policy["updated_at"])
        status, _ = self.call("PATCH", f"/policies/{policy['id']}", {"value_json": "geçersiz"},
                              headers={"If-Match": "2000-01-01T00:00:00+00:00"})
        self.assertEqual(status, 409)                                   # sürüm denetimi doğrulamadan önce
        reason = {"change_reason": "Test: hatırlatma süresi uzatıldı"}
        self.ok("PATCH", f"/policies/{policy['id']}", {"value_json": "31", **reason}, headers={"If-Match": "none"})
        status, _ = self.call("PATCH", f"/policies/{policy['id']}", {"value_json": "32", **reason},
                              headers={"if-match": "none"})            # arada güncellendi; başlık adı harfe duyarsız
        self.assertEqual(status, 409)

    def test_degismez_kayit_iletisi_turkce_ve_409(self):
        def touch(c):
            c.db.execute("INSERT INTO tdr_health_snapshots (snapshot_date, score, checks_json, created_at) "
                         "VALUES ('2026-01-01', 80, '{}', ?)", (ago(),))
            c.db.execute("UPDATE tdr_health_snapshots SET score=10")
            return {"ok": True}
        self.app.route("POST", "/api/tdr/deneme-degismez", touch)
        status, body = self.app.dispatch("POST", "/api/tdr/deneme-degismez", {}, b"{}")
        self.assertEqual((status, body["error"]), (409, migrate.IMMUTABLE_MESSAGE))

    def test_disa_aktarim_kesilirse_bildirilir(self):
        from tedarik.modules import transfer
        for i in range(5):
            self.ok("POST", "/suppliers", {"name": f"Sentetik Firma {i}", "tax_id": f"10000000{i:02d}"})
        xlsx = bool(importlib.util.find_spec("defusedxml"))       # XLSX yazımı requirements.txt paketini ister
        with patch.object(transfer, "MAX_ROWS", 3):
            csv_status, csv_reply = self.call("GET", "/export/suppliers")
            if xlsx:
                status, reply = self.call("GET", "/export/suppliers?format=xlsx")
                all_status, all_reply = self.call("GET", "/export")
        self.assertEqual(csv_status, 200)
        self.assertEqual(csv_reply.payload.content.strip().count("\n"), 3)        # başlık + 3 satır
        self.assertEqual(csv_reply.headers["X-Export-Truncated"], "3;1;5")
        if xlsx:
            self.assertEqual(status, 200)
            self.assertEqual(reply.headers["X-Export-Truncated"], "3;1;5")
            with zipfile.ZipFile(io.BytesIO(reply.payload.content)) as book:
                self.assertIn("Uyarı", book.read("xl/workbook.xml").decode("utf-8"))
            self.assertIn("X-Export-Truncated", all_reply.headers)
        with self.db() as db:
            log = json.loads(db.execute("SELECT changes_json FROM tdr_audit_log WHERE method='EXPORT' AND "
                                        "object_type='suppliers' ORDER BY id DESC").fetchone()["changes_json"])
        self.assertEqual((log["truncated"], log["total"]), (True, 5))
        status, reply = self.call("GET", "/export/suppliers")                          # sınır aşılmadı: başlık yok
        self.assertFalse(isinstance(reply, dict) or "X-Export-Truncated" in getattr(reply, "headers", {}))

    def test_deneme_calistirmasi_gercek_sonucu_verir_ve_yazmaz(self):
        csv_text = "Ad;VKN\nSentetik Ticaret A.Ş.;\nSentetik Ticaret A.Ş.;\nBaşka Sentetik Ltd.;2000000001\n"
        body = {"source_system": "manual", "filename": "firmalar.csv",
                "content_base64": base64.b64encode(csv_text.encode()).decode()}
        trial = self.ok("POST", "/import/suppliers", {**body, "dry_run": True})
        self.assertEqual((trial["create"], trial["review"]), (2, 1))       # ikinci satır: aynı ad, eşleşme incelenir
        self.assertTrue(all(r["target_id"] is None for r in trial["rows"] if r["action"] == "create"))
        self.assertEqual(self.ok("GET", "/suppliers?limit=50"), [])
        with self.db() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) AS n FROM tdr_firm_relations").fetchone()["n"], 0)
        applied = self.ok("POST", "/import/suppliers", {**body, "dry_run": False})
        self.assertEqual((applied["create"], applied["review"]), (trial["create"], trial["review"]))
        self.assertEqual(len(self.ok("GET", "/suppliers?limit=50")), 2)
        batches = {b["status"] for b in self.ok("GET", "/import_batches")}
        self.assertEqual(batches, {"dry_run", "applied"})
        options = {f["name"]: f for f in self.ok("GET", "/metadata")["resources"]["import_batches"]["fields"]}
        labels = {o["value"]: o["label"] for o in options["status"]["options"]}
        self.assertEqual(labels, {"dry_run": "Deneme (yazılmadı)", "applied": "Uygulandı"})


class Bildirimler(Base):
    """PLT-AN-29, 31, 43: atama bildirimleri, yapay zekâ durum ucu, sağlık puanı geçmişi."""

    def events(self, event):
        with self.db() as db:
            return [r["username"] for r in db.execute("SELECT username FROM tdr_notifications WHERE event=? ORDER BY id",
                                                      (event,)).fetchall()]

    def test_bulgu_ve_dof_sahibine_atama_bildirimi(self):
        finding = self.ok("POST", "/findings", {"title": "Sentetik bulgu", "severity": "low", "owner": "ayse",
                                                "due_date": (date.today() + timedelta(days=30)).isoformat()})
        self.ok("POST", "/findings", {"title": "Kendi bulgum", "severity": "low", "owner": "dev"})   # kendine atama
        self.ok("PATCH", f"/findings/{finding['id']}", {"title": "Sentetik bulgu (düzeltildi)"})      # sahip değişmedi
        self.ok("PATCH", f"/findings/{finding['id']}", {"owner": "mehmet"})
        self.assertEqual(self.events("finding.assigned"), ["ayse", "mehmet"])
        self.ok("POST", "/grc_actions", {"title": "Sentetik DÖF", "owner": "zeynep", "finding_id": finding["id"],
                                         "due_date": (date.today() + timedelta(days=20)).isoformat()})
        self.assertEqual(self.events("action.assigned"), ["zeynep"])
        with self.db() as db:                                                   # sistem işlemi bildirim üretmez
            from tedarik.modules.grc import FINDINGS
            crud.insert(db, FINDINGS, {"title": "Otomatik bulgu", "severity": "low", "owner": "ayse",
                                       "source": "control_test"}, SYSTEM)
        self.assertEqual(self.events("finding.assigned"), ["ayse", "mehmet"])
        mehmet = self.make(role="SUPPLIER_MANAGER", user="mehmet")
        self.ok("POST", f"/findings/{finding['id']}/response", {"response_status": "agreed",
                                                               "management_response": "Eylem planı hazırlandı"}, app=mehmet)
        self.assertEqual(self.events("finding.responded"), ["dev"])
        self.assertEqual(self.events("finding.assigned"), ["ayse", "mehmet"])

    def test_yapay_zeka_durum_ucu_yetki_denetler(self):
        viewer = self.make(role="VIEWER", user="izleyici")
        self.assertEqual(self.ok("GET", "/ai/status", app=viewer), {"enabled": False})
        with patch("tedarik.auth.require", side_effect=crud.Forbidden("yok")) as guard:
            self.assertEqual(self.call("GET", "/ai/status", app=viewer)[0], 403)
        self.assertTrue(guard.called)

    def test_gunluk_saglik_puani_gecmisi(self):
        from tedarik.modules.insights import snapshot_health
        with self.db() as db:
            score = snapshot_health(db, self.app, SYSTEM)
            self.assertIsNotNone(score)
            self.assertIsNone(snapshot_health(db, self.app, SYSTEM))                # günde bir kez
            db.execute("INSERT INTO tdr_health_snapshots (snapshot_date, score, checks_json, created_at) VALUES (?,?,?,?)",
                       ((date.today() - timedelta(days=40)).isoformat(), 50, "{}", ago(days=40)))
        history = self.ok("GET", "/health-check")["history"]
        self.assertEqual([(h["snapshot_date"][:10], h["score"]) for h in history], [(date.today().isoformat(), score)])
        viewer = self.make(role="VIEWER", user="izleyici")
        self.assertNotIn("history", self.ok("GET", "/health-check", app=viewer))
        with self.assertRaises(Exception) as caught:
            with self.db() as db:
                db.execute("UPDATE tdr_health_snapshots SET score=100")
        self.assertIn(migrate.IMMUTABLE_MESSAGE, str(caught.exception))
