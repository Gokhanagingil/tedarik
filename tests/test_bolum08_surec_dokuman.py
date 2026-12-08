"""Bölüm 08 (süreç, doküman, CMDB) açık risk maddeleri, K-057: süreç döngüsü, pasif bağ iletisi, kodlama kuralları tek
işlemde, saklama süresi 0, revizyonu başlatma yetkisi, beyana dayalı erişimin süresi, haftalık tam senkron, MCP itmesinde
kaldırma bilgisi, CMDB kurallarında derin birleştirme ve biçim denetimi. Veri sentetiktir."""
import base64
import contextlib
import io
import json
import os
import unittest
from datetime import date, datetime, timedelta, timezone
from unittest import mock

from test_cmdb import PASSWORD, FakeServiceNow, server
from test_tedarik import KEY, Base

PDF = b"%PDF-1.4\n% sentetik\n"


def ago(days):
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds")


def later(days):
    """Saati `days` gün ileri alan datetime (yalnızca now)."""
    class Later(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime.now(tz) + timedelta(days=days)
    return Later


class SurecVeAkis(Base):
    def test_surec_kendisinin_veya_alt_surecinin_altina_baglanamaz(self):
        """SDV-AN-01: kategorideki döngü denetimi süreçte de var; döngüdeki süreç haritadan kaybolmaz."""
        top = self.ok("POST", "/processes", {"name": "Hizmet yönetimi"})["id"]
        mid = self.ok("POST", "/processes", {"name": "Olay yönetimi", "parent_id": top})["id"]
        leaf = self.ok("POST", "/processes", {"name": "Olay kaydı", "parent_id": mid})["id"]
        for parent in (top, leaf, mid):
            status, body = self.call("PATCH", f"/processes/{top}", {"parent_id": parent})
            self.assertEqual(status, 400, body)
            self.assertIn("alt sürecinin altına bağlanamaz", body["error"])
        self.assertIsNone(self.ok("GET", f"/processes/{top}")["parent_id"])
        other = self.ok("POST", "/processes", {"name": "Değişiklik yönetimi"})["id"]
        self.assertEqual(self.ok("PATCH", f"/processes/{leaf}", {"parent_id": other})["parent_id"], other)
        self.ok("PATCH", f"/processes/{mid}", {"parent_id": None})                       # üst süreç kaldırılabilir
        self.assertEqual(self.ok("PATCH", f"/processes/{top}", {"parent_id": mid})["parent_id"], mid)

    def test_pasif_akis_iletisi_yeniden_etkinlestirmeyi_soyler(self):
        """SDV-AN-09: tekillik pasif kaydı da sayar; ileti kaydın kodunu ve pasif olduğunu söyler."""
        olay = self.ok("POST", "/processes", {"name": "Olay yönetimi"})["id"]
        problem = self.ok("POST", "/processes", {"name": "Problem yönetimi"})["id"]
        flow = self.ok("POST", "/process_flows", {"source_id": olay, "target_id": problem, "name": "Tekrarlayan olay"})
        status, body = self.call("POST", "/process_flows", {"source_id": olay, "target_id": problem,
                                                            "name": "tekrarlayan OLAY"})
        self.assertEqual(status, 400)
        self.assertNotIn("pasif", body["error"])
        self.ok("PATCH", f"/process_flows/{flow['id']}", {"active": 0})
        status, body = self.call("POST", "/process_flows", {"source_id": olay, "target_id": problem,
                                                            "name": "Tekrarlayan olay"})
        self.assertEqual(status, 400)
        self.assertIn("pasif bir kayıtta", body["error"])
        self.assertIn(self.ok("GET", f"/process_flows/{flow['id']}")["code"], body["error"])
        self.assertEqual(self.ok("PATCH", f"/process_flows/{flow['id']}", {"active": 1})["active"], 1)


class KodlamaKurallari(Base):
    def stored(self, code):
        return next(json.loads(p["value_json"]) for p in self.ok("GET", "/policies?limit=500") if p["code"] == code)

    def test_tek_islemde_ya_hepsi_ya_hicbiri(self):
        """SDV-AN-13: biri geçersizse önceki değerler de yazılmaz; yalnızca değişenler izlenir."""
        fmt = self.ok("GET", "/documents-library")["rules"]["code_format"]
        status, body = self.call("POST", "/documents-rules", {"values": {
            "documents.archive_retention_years": 15, "documents.check_step": "evet"}})
        self.assertEqual(status, 400, body)
        self.assertTrue(body["error"].startswith("documents.check_step"))
        self.assertEqual(self.stored("documents.archive_retention_years"), 10)
        self.assertEqual(self.call("POST", "/documents-rules", {"values": {"documents.bilinmeyen": 1}})[0], 400)
        self.assertEqual(self.call("POST", "/documents-rules", {"values": {}})[0], 400)
        values = {"documents.archive_retention_years": 15, "documents.check_step": True, "documents.code_format": fmt}
        status, body = self.call("POST", "/documents-rules", {"values": values})          # K-062: gerekçe zorunlu
        self.assertEqual(status, 400, body)
        self.assertIn("gerekçesi", body["error"])
        self.assertEqual(self.call("POST", "/documents-rules", {"values": {"documents.check_step": True}})[1]["saved"], [])
        saved = self.ok("POST", "/documents-rules", {"values": values, "reason": "Kalite el kitabı revizyonu"})
        self.assertEqual((saved["saved"], saved["pending"]), (["documents.archive_retention_years"], []))
        self.assertEqual(saved["rules"]["archive_retention_years"], 15)
        with self.db() as db:
            trail = db.execute("SELECT method, changes_json FROM tdr_audit_log WHERE object_type='policies' "
                               "ORDER BY id DESC LIMIT 1").fetchone()
        self.assertEqual(trail["method"], "UPDATE")
        self.assertIn("15", trail["changes_json"])
        self.assertIn("Kalite el kitabı revizyonu", trail["changes_json"])
        for role in ("SUPPLIER_MANAGER", "UNIT_USER", "VIEWER"):
            app = self.make(role=role, user=role.lower())
            self.assertEqual(self.call("POST", "/documents-rules", {"values": {
                "documents.archive_retention_years": 12}}, app=app)[0], 403)
        status, _ = self.app.dispatch("POST", "/api/tdr/documents-rules", {"X-API-Key": KEY},
                                      json.dumps({"values": {"documents.archive_retention_years": 12}}).encode())
        self.assertEqual(status, 403)
        self.assertEqual(self.stored("documents.archive_retention_years"), 15)


class DokumanKurallari(Base):
    def setUp(self):
        super().setUp()
        self.unit = self.ok("POST", "/org_units", {"name": "Satın alma"})["id"]
        self.ayse = self.make(role="UNIT_USER", user="ayse", units=str(self.unit))
        self.deniz = self.make(role="SUPPLIER_MANAGER", user="deniz")
        self.selin = self.make(role="SUPPLIER_MANAGER", user="selin")

    def published(self, **extra):
        data = {"title": "Satın alma prosedürü", "category": "procedure", "owner": "ayse", "reviewer": "deniz",
                "approver": "selin", "org_unit_id": self.unit, **extra}
        doc = self.ok("POST", "/documents", data, app=self.ayse)["id"]
        self.ok("POST", f"/documents/{doc}/files", {"file_name": "p.pdf",
                                                    "content_base64": base64.b64encode(PDF).decode()}, app=self.ayse)
        self.ok("POST", f"/documents/{doc}/transition", {"action": "submit", "change_summary": "İlk yayın"}, app=self.ayse)
        self.ok("POST", f"/documents/{doc}/transition", {"action": "check"}, app=self.deniz)
        return self.ok("POST", f"/documents/{doc}/transition", {"action": "approve"}, app=self.selin)

    def test_saklama_suresi_sifir_acik_degerdir(self):
        """SDV-AN-22: 0 yıl girilen dokümanın saklama sonu arşiv günüdür; boşsa politika süresi."""
        zero = self.published(retention_years=0)
        self.assertEqual(zero["retention_years"], 0)
        archived = self.ok("POST", f"/documents/{zero['id']}/transition", {"action": "archive", "note": "Süreç kalktı"})
        self.assertEqual(archived["retain_until"], date.today().isoformat())
        default = self.published(title="Satın alma talimatı", category="instruction")
        archived = self.ok("POST", f"/documents/{default['id']}/transition", {"action": "archive", "note": "Süreç kalktı"})
        self.assertEqual(archived["retain_until"][:4], str(date.today().year + 10))

    def test_yeni_revizyonu_sahip_veya_yonetim_baslatir(self):
        """SDV-AN-25: birimdeki diğer yazma yetkilisi başlatamaz; yönetici başlatırsa sahip bildirim alır."""
        doc = self.published()["id"]
        other = self.make(role="UNIT_USER", user="mehmet", units=str(self.unit))
        status, body = self.call("POST", f"/documents/{doc}/transition", {"action": "revise", "reason": "periodic_review"},
                                 app=other)
        self.assertEqual(status, 403)
        self.assertIn("doküman sahibine iletin", body["error"])
        self.assertEqual(self.ok("GET", f"/documents/{doc}")["status"], "published")
        started = self.ok("POST", f"/documents/{doc}/transition", {"action": "revise", "reason": "process_change"},
                          app=self.deniz)
        self.assertEqual((started["status"], started["prepared_by"]), ("draft", "deniz"))
        with self.db() as db:
            sent = db.execute("SELECT username, subject FROM tdr_notifications WHERE event='document.review' "
                              "AND username='ayse'").fetchall()
        self.assertTrue(any("yeni revizyon başlatıldı" in r["subject"] for r in sent))
        # sahip kendi dokümanında başlatır; kendine bildirim gitmez
        second = self.published(title="Satın alma talimatı", category="instruction")["id"]
        self.ok("POST", f"/documents/{second}/transition", {"action": "revise", "reason": "periodic_review"}, app=self.ayse)
        with self.db() as db:
            count = db.execute("SELECT COUNT(*) AS n FROM tdr_notifications WHERE event='document.review' AND "
                               "username='ayse' AND subject LIKE ?", ("%yeni revizyon%",)).fetchone()["n"]
        self.assertEqual(count, 1)

    def test_beyana_dayali_erisim_kampanyayla_sinirli(self):
        """SDV-AN-26: korunan dokümana beyan yoluyla erişim kampanya açıkken ve revizyonu yürürlükteyken."""
        doc = self.published(confidentiality="confidential")
        file_id = doc["current_file"]["file_id"]
        reader = self.make(role="VIEWER", user="okur")
        self.assertEqual(self.call("GET", f"/documents/{doc['id']}/files/{file_id}", app=reader)[0], 403)
        with self.db() as db:
            campaign = db.execute("INSERT INTO tdr_attestation_campaigns (code, title, document_id, statement, due_date, "
                                  "status, revision, created_at) VALUES ('OKB-T1','t',?,'s','2030-01-01','open',1,?)",
                                  (doc["id"], ago(1))).lastrowid
            db.execute("INSERT INTO tdr_attestations (campaign_id, username, created_at) VALUES (?,?,?)",
                       (campaign, "okur", ago(1)))
        self.assertEqual(self.call("GET", f"/documents/{doc['id']}/files/{file_id}", app=reader)[0], 200)
        with self.db() as db:                                   # kampanya kapandı
            db.execute("UPDATE tdr_attestation_campaigns SET status='closed' WHERE id=?", (campaign,))
        self.assertEqual(self.call("GET", f"/documents/{doc['id']}/files/{file_id}", app=reader)[0], 403)
        self.assertFalse(self.ok("GET", f"/documents/{doc['id']}/context", app=reader)["access"]["open"])
        with self.db() as db:                                   # açık ama eski revizyonun kampanyası
            db.execute("UPDATE tdr_attestation_campaigns SET status='open', revision=0 WHERE id=?", (campaign,))
        self.assertEqual(self.call("GET", f"/documents/{doc['id']}/files/{file_id}", app=reader)[0], 403)
        with self.db() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) AS n FROM tdr_attestations WHERE campaign_id=?",
                                        (campaign,)).fetchone()["n"], 1)       # beyan kaydı değişmez


class CmdbTamSenkron(Base):
    def setUp(self):
        super().setUp()
        self.sn = FakeServiceNow()
        self.addCleanup(self.sn.close)
        secret = os.path.join(self.tmp.name, "sn_password")
        with open(secret, "w") as handle:
            handle.write(PASSWORD)
        self.sn_env = {"TEDARIK_SN_INSTANCE": self.sn.url, "TEDARIK_SN_ALLOW_HTTP": "1", "TEDARIK_SN_USER": "grc.reader",
                       "TEDARIK_SN_PASSWORD_FILE": secret}
        self.app = self.make(**self.sn_env)
        self.sn.tables["cmdb_ci_server"] = [
            server("s1", "app01", "RHEL", "9", "2032-05-31", "2026-11-01 10:00:00"),
            server("s2", "app02", "RHEL", "9", "2032-05-31", "2026-11-02 10:00:00"),
        ]

    def job(self, days_later=0):
        """Gece görevi; days_later ile saat ileri alınır (senkron kayıtları değiştirilemez)."""
        from tedarik import cmdb_sync
        from tedarik.modules import cmdb
        with mock.patch.dict(os.environ, self.env(TEDARIK_MODULES="core,risks,cmdb", **self.sn_env)), \
                mock.patch.object(cmdb, "datetime", later(days_later)), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cmdb_sync.main([]), 0)
        return self.ok("GET", "/cmdb_sync_runs?limit=1&order=-id")[0]

    def test_gece_gorevi_suresi_gelince_tam_senkron_yapar(self):
        """SDV-AN-31: emekliye ayrılan CI artımlı okumada dönmez; haftalık tam senkron onu eski işaretler."""
        from tedarik.modules import cmdb
        self.assertEqual(self.job()["mode"], "full")                         # hiç tam senkron yok
        self.sn.tables["cmdb_ci_server"] = self.sn.tables["cmdb_ci_server"][:1]   # s2 emekliye ayrıldı
        delta = self.job()
        self.assertEqual((delta["mode"], delta["stale_marked"]), ("delta", 0))
        with self.db() as db:
            self.assertFalse(cmdb.full_sync_due(db, "servicenow"))
            self.assertTrue(cmdb.full_sync_due(db, "mcp"))                   # kanal ayrı izlenir
            with mock.patch.object(cmdb, "datetime", later(6)):
                self.assertFalse(cmdb.full_sync_due(db, "servicenow"))
            with mock.patch.object(cmdb, "datetime", later(7)):
                self.assertTrue(cmdb.full_sync_due(db, "servicenow"))
        full = self.job(days_later=8)
        self.assertEqual((full["mode"], full["stale_marked"]), ("full", 1))
        stale = {c["name"]: c["stale"] for c in self.ok("GET", "/cmdb_cis")}
        self.assertEqual(stale, {"app01": 0, "app02": 1})
        status = self.ok("GET", "/cmdb/status")
        self.assertEqual((status["full_sync_days"], status["last_full"][:10]), (7, full["started_at"][:10]))
        # politika: 1–90 gün tamsayı
        policy = next(p for p in self.ok("GET", "/policies?limit=500") if p["code"] == "cmdb.full_sync_days")
        for bad in ("0", "91", "\"7\"", "7.5"):
            self.assertEqual(self.call("PATCH", f"/policies/{policy['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": bad})[0], 400, bad)
        self.ok("PATCH", f"/policies/{policy['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": "30"})
        with self.db() as db, mock.patch.object(cmdb, "datetime", later(20)):
            self.assertFalse(cmdb.full_sync_due(db, "servicenow"))

    def test_panodaki_tam_senkron_yalnizca_kendi_kaynagini_eski_isaretler(self):
        self.ok("POST", "/cmdb/sync", {})
        manual = self.ok("POST", "/cmdb_cis", {"name": "elle-girilen", "ci_class": "server", "environment": "production"})
        self.sn.tables["cmdb_ci_server"] = []
        result = self.ok("POST", "/cmdb/sync", {"full": True})
        self.assertEqual((result["mode"], result["stale"]), ("full", 2))
        self.assertEqual(self.ok("GET", f"/cmdb_cis/{manual['id']}")["stale"], 0)


class McpItmesi(Base):
    def push(self, payload):
        return self.app.dispatch("POST", "/api/tdr/cmdb/cis/bulk", {"X-API-Key": KEY}, json.dumps(payload).encode())

    def item(self, sys_id):
        return {"sys_id": sys_id, "name": f"srv-{sys_id}", "ci_class": "server", "environment": "production"}

    def stale(self):
        return {c["sys_id"]: c["stale"] for c in self.ok("GET", "/cmdb_cis?limit=100")}

    def test_kaldirilan_listesi_ve_tam_kume(self):
        """SDV-AN-32: removed listesi ve complete bayrağı; yalnızca MCP kaynaklı CI'lar etkilenir."""
        status, body = self.push({"items": [self.item(x) for x in ("m1", "m2", "m3", "m4")]})
        self.assertEqual((status, body["created"], body["stale"]), (201, 4, 0))
        manual = self.ok("POST", "/cmdb_cis", {"name": "elle", "ci_class": "server", "environment": "production"})
        status, body = self.push({"items": [self.item("m1")], "removed": ["m1", "m2", "yok"]})
        self.assertEqual((status, body["stale"]), (201, 1))                 # m1 aynı itmede geldi: eski sayılmaz
        self.assertEqual(self.stale(), {"m1": 0, "m2": 1, "m3": 0, "m4": 0, None: 0})
        status, body = self.push({"items": [self.item("m1"), {"name": "sys_id yok"}], "complete": True})
        self.assertEqual((status, body["status"], body["stale"]), (201, "partial", 0))
        self.assertIn("tam küme işaretlemesi yapılmadı", json.dumps(body["errors"], ensure_ascii=False))
        status, body = self.push({"items": [self.item("m1"), self.item("m3")], "complete": True})
        self.assertEqual((status, body["status"], body["stale"]), (201, "success", 1))
        self.assertEqual(self.stale(), {"m1": 0, "m2": 1, "m3": 0, "m4": 1, None: 0})
        self.assertEqual(self.ok("GET", f"/cmdb_cis/{manual['id']}")["stale"], 0)
        status, body = self.push({"items": [self.item("m2")]})              # yeniden görülen CI canlanır
        self.assertEqual(self.stale()["m2"], 0)
        runs = self.ok("GET", "/cmdb_sync_runs?limit=1&order=-id")
        self.assertEqual((runs[0]["mode"], runs[0]["source"]), ("push", "mcp"))
        for bad in ({"items": [], "complete": True, "removed": ["m1"]}, {"items": [], "removed": "m1"},
                    {"items": [], "removed": [""]}, {"items": [], "complete": "evet"}):
            self.assertEqual(self.push(bad)[0], 400, bad)
        self.assertEqual(self.stale()["m1"], 0)


class CmdbKurallari(Base):
    def policy(self):
        return next(p for p in self.ok("GET", "/policies?limit=500") if p["code"] == "cmdb.rules")

    def test_kismi_kural_varsayilanla_birlesir_bozuk_bicim_reddedilir(self):
        """SDV-AN-40: yalnızca max_days yazılan kural enabled ve classes değerlerini kaybetmez."""
        from tedarik.modules import cmdb
        self.ok("PATCH", f"/policies/{self.policy()['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps({"patch": {"max_days": 20}})})
        rules = self.ok("GET", "/cmdb/status")["rules"]
        self.assertEqual(rules["patch"], {**cmdb.DEFAULT_RULES["patch"], "max_days": 20})
        self.assertEqual(rules["uptime"], cmdb.DEFAULT_RULES["uptime"])
        self.assertEqual(rules["environments"], ["production"])
        old = (date.today() - timedelta(days=25)).isoformat()
        self.ok("POST", "/cmdb_cis", {"name": "yamasiz", "ci_class": "server", "environment": "production",
                                      "operational_status": "operational", "last_patch_date": old})
        with self.db() as db:
            result = cmdb.evaluate_rules(db, None)
        self.assertGreaterEqual(result["open"], 1)
        self.assertIn("patch", {e["rule"] for e in self.ok("GET", "/ci_exposures?status=open")})
        for bad in ({"patch": {"max_gun": 20}}, {"patch": {"enabled": "evet"}}, {"patch": {"classes": ["sunucu"]}},
                    {"patch": {"max_days": -1}}, {"os_eos": {"likelihood": 6}}, {"environments": []},
                    {"environments": ["canli"]}, {"bilinmeyen": {}}, {"risk_owner": 5}, ["patch"]):
            status, body = self.call("PATCH", f"/policies/{self.policy()['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps(bad)})
            self.assertEqual(status, 400, bad)
        self.assertEqual(json.loads(self.policy()["value_json"]), {"patch": {"max_days": 20}})


if __name__ == "__main__":
    unittest.main()
