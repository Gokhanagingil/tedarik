"""Bölüm 06–10 [Çelişki] maddeleri (K-061): kod, kılavuz ve karar metinlerinin eşitlenmesi.

Dondurulmuş test planı (DNT-AN-11), kanıt bağı kabulde (DNT-AN-17), yüksek/kritik bulguda hedef tarih (DNT-AN-23),
sertifika uyarı süresi (DNT-AN-43), dış denetçinin kontrol, sertifika ve diğer bulgu görünürlüğü (DNT-AN-46), kritik
BİA tedarikçisinin sözleşmesi (BCM-AN-36), arşivdeki doküman ve erişim iletisi (SDV-AN-24/27), CMDB şirketi yerel
alan (SDV-AN-34), rol matrisinde MCP itmesi (SDV-AN-04/35), resmî tatil (KVY-AN-05), etkin saklama kuralı
(KVY-AN-13), ihlal süresi politikası (KVY-AN-33) ve asgari risk gerekçesi (KVY-AN-38). Veriler sentetiktir.
"""
import json
import unittest
from datetime import datetime, timedelta, timezone

from test_bolum06_denetim import Base06
from test_dokuman_yasam_dongusu import DokumanTemel
from test_guvence import GuvenceBase, b64, day
from test_kvkk import KvkkBase
from test_tedarik import KEY, Base

from tedarik.db import one

MCP = {"X-API-Key": KEY}


def set_policy(test, code, value):
    pol = [p for p in test.ok("GET", "/policies?limit=500") if p["code"] == code][0]
    status, reply = test.call("PATCH", f"/policies/{pol['id']}", {"change_reason": "Test değişikliği gerekçesi",
                                                                  "value_json": value if isinstance(value, str) else json.dumps(value)})
    if status == 200 and reply.get("pending_value_json"):      # K-062: çift onaylı parametre, ikinci Yönetici onaylar
        second = test.make(role="ADMIN", user="ikinci.yonetici")
        status, reply = test.call("POST", f"/policies/{pol['id']}/decide", {"decision": "approve"}, app=second)
    return status, reply


def health(test, key):
    return {c["key"]: c for c in test.ok("GET", "/health-check")["checks"]}[key]


# ------------------------------------------------------------------ Bölüm 06: denetim ve güvence
class DondurulmusPlan(Base06):
    def test_tamamlanan_denetimin_test_plani_dondurulmus_plandan(self):             # DNT-AN-11
        live = self.ok("GET", f"/audits/{self.audit}/integrated")
        self.assertFalse(live["audit"]["frozen"])
        self.start()
        self.ok("PATCH", f"/audits/{self.audit}", self.done(untested_reason="Kanıt incelemesiyle sınırlı tutuldu."),
                app=self.auditor)
        later = self.ok("POST", "/controls", {"name": "Sonradan eşlenen kontrol", "owner": "ayse"})["id"]
        self.ok("POST", f"/controls/{later}/links", {"clauses": [self.cl1]})
        plan = self.ok("GET", f"/audits/{self.audit}/integrated")
        self.assertTrue(plan["audit"]["frozen"])
        self.assertTrue(plan["audit"]["plan_captured_at"])
        self.assertEqual([t["control"]["id"] for t in plan["tests"]], [self.ctl])     # sonradan eşlenen girmez
        self.assertEqual(plan["tests"][0]["scope_clauses"], 2)
        # karşılaştırma: sonuçlanmamış denetimde güncel eşleme kullanılır
        other = self.ok("POST", "/audits", {"name": "Açık denetim", "standard_ids": [self.std], "clause_ids": [self.cl1],
                                            "planned_start": day(-1), "planned_end": day(5)})["id"]
        self.assertEqual({t["control"]["id"] for t in self.ok("GET", f"/audits/{other}/integrated")["tests"]},
                         {self.ctl, later})


class KanitBagiKabulde(Base06):
    def test_iade_edilen_kanit_bagli_degil_kabul_edilen_bagli(self):                # DNT-AN-17
        rid = self.ok("POST", "/evidence_requests/bulk", {"audit_id": self.audit, "items": [{"control_id": self.ctl}]},
                      app=self.auditor)["created"][0]
        body = {"file_name": "yedek.txt", "content_base64": b64(b"sentetik yedek\n"), "note": "Q3"}
        sub = self.ok("POST", f"/evidence_requests/{rid}/submit", body, app=self.owner)
        plan = self.ok("GET", f"/audits/{self.audit}/integrated")
        self.assertEqual(plan["tests"][0]["evidence"], 0)                           # teslim güvence sayılmaz
        self.ok("POST", f"/evidence_requests/{rid}/review", {"decision": "reject", "note": "Eylül eksik"}, app=self.auditor)
        self.assertEqual(self.ok("GET", f"/evidence/{sub['evidence_id']}/context")["controls"], [])
        cands = self.ok("GET", f"/evidence_requests/{rid}/candidates", app=self.owner)
        self.assertIn(sub["evidence_id"], [c["id"] for c in cands])                 # kişi düzeltip yeniden gösterebilir
        self.ok("POST", f"/evidence_requests/{rid}/submit", {"evidence_id": sub["evidence_id"], "note": "Eylül eklendi"},
                app=self.owner)
        self.ok("POST", f"/evidence_requests/{rid}/review", {"decision": "accept"}, app=self.auditor)
        ctx = self.ok("GET", f"/evidence/{sub['evidence_id']}/context")
        self.assertEqual([c["id"] for c in ctx["controls"]], [self.ctl])
        self.assertEqual([a["id"] for a in ctx["audits"]], [self.audit])
        self.assertEqual(self.ok("GET", f"/audits/{self.audit}/integrated")["tests"][0]["evidence"], 1)


class HedefTarih(GuvenceBase):
    def test_yuksek_ve_kritik_bulguda_hedef_tarih(self):                           # DNT-AN-23
        status, err = self.call("POST", "/findings", {"title": "Tarihsiz yüksek", "audit_id": self.audit,
                                                      "severity": "high"}, app=self.auditor)
        self.assertEqual(status, 400)
        self.assertIn("hedef tarih", err["error"])
        medium = self.ok("POST", "/findings", {"title": "Orta bulgu", "audit_id": self.audit, "severity": "medium"},
                         app=self.auditor)["id"]
        self.assertEqual(self.call("PATCH", f"/findings/{medium}", {"severity": "critical"}, app=self.auditor)[0], 400)
        self.ok("PATCH", f"/findings/{medium}", {"severity": "critical", "due_date": day(30)}, app=self.auditor)
        self.assertEqual(self.call("PATCH", f"/findings/{medium}", {"due_date": None}, app=self.auditor)[0], 400)
        with self.db() as db:                     # kural gelmeden önce açılmış tarihsiz yüksek bulgu (eski veri)
            db.execute("UPDATE tdr_findings SET due_date=NULL WHERE id=?", (medium,))
        self.ok("PATCH", f"/findings/{medium}", {"title": "Başlık düzeltmesi"}, app=self.auditor)   # ilgisiz güncelleme


class SertifikaUyarisi(Base):
    def test_saglik_kontrolu_politikayi_okur(self):                                  # DNT-AN-43
        self.ok("POST", "/certifications", {"title": "ISO 27001 sertifikası", "expires_on": (datetime.now(timezone.utc)
                                            + timedelta(days=60)).date().isoformat()})
        check = health(self, "certifications_expiring")
        self.assertEqual(check["count"], 1)                                         # varsayılan 90 gün
        self.assertIn("90", check["title"])
        self.assertEqual(set_policy(self, "certification.warning_days", 30)[0], 200)
        check = health(self, "certifications_expiring")
        self.assertEqual(check["count"], 0)
        self.assertIn("30", check["title"])


class DisDenetciGorunurlugu(GuvenceBase):
    def test_kontrol_sertifika_ve_diger_bulgular_suzulur(self):                    # DNT-AN-46
        local = self.make(TEDARIK_AUTH_MODE="local")
        from tedarik import session
        from tedarik.vendor import identity
        with local.database.connect() as db:
            session.provision(db, "dis.denetci", "Dış Denetçi")
            uid = db.execute("SELECT id FROM users WHERE username='dis.denetci'").fetchone()["id"]
            db.execute("UPDATE users SET must_change_password=0 WHERE id=?", (uid,))
            db.execute("INSERT INTO tdr_user_roles (user_id, role, assigned_by, assigned_at) VALUES (?,?,?,?)",
                       (uid, "AUDITOR", "dev", "2026-01-01T00:00:00+00:00"))
        other = self.ok("POST", "/audits", {"name": "Başka denetim", "standard_ids": [self.std], "clause_ids": [self.cl1],
                                            "kind": "certification"})["id"]
        self.ok("PATCH", f"/audits/{self.audit}", {"kind": "certification"})    # DNT-AN-44 (K-068): son denetim türü
        outside = self.ok("POST", "/controls", {"name": "Kapsam dışı kontrol"})["id"]
        f_other = self.ok("POST", "/findings", {"title": "Başka denetimin bulgusu", "audit_id": other,
                                                "control_id": self.ctl}, app=self.auditor)["id"]
        cert_in = self.ok("POST", "/certifications", {"title": "Atanan denetimin sertifikası", "expires_on": day(300),
                                                      "last_audit_id": self.audit})["id"]
        cert_out = self.ok("POST", "/certifications", {"title": "Başka sertifika", "expires_on": day(300),
                                                       "last_audit_id": other})["id"]
        # iç kullanıcı her şeyi görür
        self.assertIn(f_other, [f["id"] for f in self.ok("GET", f"/audits/{self.audit}/context")["other_open_findings"]])
        self.ok("PATCH", f"/users/{uid}", {"external": 1, "access_expires": day(30), "audit_ids": [self.audit]})
        with local.database.connect() as db:
            token = identity.new_session(db, uid)
        cookie = {"Cookie": f"tedarik_session={token}"}
        get = lambda path: local.dispatch("GET", "/api/tdr" + path, cookie, b"")
        controls = [k["id"] for k in get("/controls")[1]]
        self.assertIn(self.ctl, controls)
        self.assertNotIn(outside, controls)
        self.assertEqual(get(f"/controls/{outside}")[0], 404)
        self.assertEqual(get(f"/controls/{self.ctl}")[0], 200)
        self.assertEqual([c["id"] for c in get("/certifications")[1]], [cert_in])
        self.assertEqual(get(f"/certifications/{cert_out}")[0], 404)
        status, ctx = get(f"/audits/{self.audit}/context")
        self.assertEqual(status, 200)
        self.assertEqual(ctx["other_open_findings"], [])                             # başka denetimin bulgusu yok


# ------------------------------------------------------------------ Bölüm 07: iş sürekliliği
class KritikTedarikciSozlesmesi(Base):
    def test_kritik_biaya_bagli_sozlesmesiz_tedarikci(self):                       # BCM-AN-36
        process = self.ok("POST", "/processes", {"name": "Ödeme işlemleri", "process_type": "core", "owner": "zeynep"})["id"]
        bia = self.ok("POST", "/bias", {"title": "Ödeme BİA", "process_id": process, "owner": "zeynep",
                                        "rto_hours": 2, "rpo_hours": 0.25})["id"]
        windows = ["h1", "h4", "h8", "d1", "d3", "w1", "w2", "m1"]
        self.ok("POST", f"/bias/{bia}/impacts", {"impacts": [{"category": "customer", "time_window": w, "level": lvl}
                                                             for w, lvl in zip(windows, [2, 3, 4, 5, 5, 5, 5, 5])]})
        supplier = self.ok("POST", "/suppliers", {"name": "Ödeme Altyapısı A.Ş.", "tier": "critical"})["id"]
        self.ok("POST", "/bia_suppliers", {"bia_id": bia, "supplier_id": supplier})
        self.ok("POST", f"/bias/{bia}/transition", {"action": "submit"})
        self.assertEqual(health(self, "bia_suppliers_no_contract")["count"], 0)      # onaylanmamış BİA sayılmaz
        self.ok("POST", f"/bias/{bia}/transition", {"action": "approve"}, app=self.make(role="SUPPLIER_MANAGER", user="ayse"))
        check = health(self, "bia_suppliers_no_contract")
        self.assertEqual((check["count"], check["population"], check["severity"]), (1, 1, "high"))
        self.ok("POST", "/contracts", {"supplier_id": supplier, "title": "Eski sözleşme", "end_date": day(-5)})
        self.assertEqual(health(self, "bia_suppliers_no_contract")["count"], 1)      # süresi geçmiş sayılmaz
        self.ok("POST", "/contracts", {"supplier_id": supplier, "title": "Hizmet sözleşmesi", "end_date": day(200)})
        self.assertEqual(health(self, "bia_suppliers_no_contract")["count"], 0)


# ------------------------------------------------------------------ Bölüm 08: süreç, doküman ve CMDB
class ArsivVeErisim(DokumanTemel):
    def test_arsivdeki_dokumanin_maddesi_degismez(self):                          # SDV-AN-24
        std = self.ok("POST", "/standards", {"code": "STD-D", "name": "Sentetik D", "version": "1"})["id"]
        cl = self.ok("POST", "/clauses", {"standard_id": std, "code": "7.5", "title": "Dokümante bilgi"})["id"]
        doc = self.ok("POST", "/documents", {"title": "Eski prosedür", "category": "procedure", "process_id": self.olay})["id"]
        self.ok("POST", f"/documents/{doc}/clauses", {"clause_ids": [cl]})
        with self.db() as db:
            db.execute("UPDATE tdr_documents SET status='archived' WHERE id=?", (doc,))
        status, err = self.call("POST", f"/documents/{doc}/clauses", {"clause_ids": []})
        self.assertEqual(status, 409)
        self.assertIn("Arşiv", err["error"])

    def test_erisim_iletisi_tam_listeyi_verir(self):                                # SDV-AN-27
        ayse = self.make(role="SUPPLIER_MANAGER", user="ayse")
        deniz = self.make(role="SUPPLIER_MANAGER", user="deniz")
        doc = self.ok("POST", "/documents", {"title": "Gizli talimat", "category": "instruction", "process_id": self.olay,
                                             "confidentiality": "confidential", "reviewer": "deniz", "approver": "selin"},
                      app=ayse)["id"]
        published = self.publish(doc, ayse, deniz, self.make(role="SUPPLIER_MANAGER", user="selin"))
        status, err = self.call("GET", f"/documents/{doc}/files/{published['current_file']['file_id']}",
                                app=self.make(role="VIEWER", user="mehmet"))
        self.assertEqual(status, 403)
        for part in ("süreç veya doküman birimi", "okundu beyanı", "Yönetici", "iç denetçi"):
            self.assertIn(part, err["error"])


class CmdbSirketi(Base):
    def push(self, company):
        payload = {"items": [{"sys_id": "ci-1", "name": "Portal", "ci_class": "business_app", "company": company}]}
        status, body = self.app.dispatch("POST", "/api/tdr/cmdb/cis/bulk", MCP, json.dumps(payload).encode())
        self.assertLess(status, 300, body)

    def test_elle_verilen_sirketin_uzerine_yazilmaz(self):                         # SDV-AN-34
        a = self.ok("POST", "/companies", {"name": "Grup A A.Ş.", "kind": "own", "servicenow_ref": "sn-a"})["id"]
        b = self.ok("POST", "/companies", {"name": "Grup B A.Ş.", "kind": "own", "servicenow_ref": "sn-b"})["id"]
        self.push("")
        ci = self.ok("GET", "/cmdb_cis")[0]
        self.assertIsNone(ci["company_id"])
        self.push("sn-a")
        self.assertEqual(self.ok("GET", f"/cmdb_cis/{ci['id']}")["company_id"], a)   # boş alan kaynaktan dolar
        self.ok("PATCH", f"/cmdb_cis/{ci['id']}", {"company_id": b})
        self.push("sn-a")
        self.assertEqual(self.ok("GET", f"/cmdb_cis/{ci['id']}")["company_id"], b)   # elle verilen korunur


class RolMatrisiMetni(Base):
    def test_mcp_itmesi_ve_surec_yazari(self):                                     # SDV-AN-04, SDV-AN-35
        m = self.ok("GET", "/roles/matrix")
        res = {r["name"]: r for r in m["resources"]}
        self.assertEqual(res["cmdb_cis"]["machine"], "r")
        self.assertIn("toplu itme", res["cmdb_cis"]["machine_note"])
        roles = {r["code"]: r for r in m["roles"]}
        self.assertIn("Yönetici yazar", roles["SUPPLIER_MANAGER"]["description"])
        status, raw = self.call("GET", "/roles/matrix?format=csv")
        self.assertEqual(status, 200)
        content = raw.content if hasattr(raw, "content") else raw
        text = content.decode("utf-8-sig") if isinstance(content, bytes) else str(content)
        self.assertIn("toplu itme", text)


# ------------------------------------------------------------------ Bölüm 10: KVKK ve yapay zekâ
class ResmiTatil(KvkkBase):
    def test_is_gunu_tatili_atlar_ve_politika_dogrulanir(self):                    # KVY-AN-05
        from tedarik.modules.privacy import _business_days, transfer_notice_deadline
        self.assertEqual(str(_business_days("2026-03-02", 5))[:10], "2026-03-09")
        self.assertEqual(str(_business_days("2026-03-02", 5, {"2026-03-04"}))[:10], "2026-03-10")
        for bad in (["2026-13-01"], ["03.04.2026"], ["2026-03-04", "2026-03-04"], {"gun": "2026-03-04"}):
            self.assertEqual(set_policy(self, "privacy.holidays", bad)[0], 400, bad)
        rule = self.ok("POST", "/retention_rules", {"name": "Müşteri kayıtları", "period_value": 10, "period_unit": "year",
                                                    "trigger_event": "Sözleşme sonu"})["id"]
        aid = self.ok("POST", "/processing_activities", {
            "name": "Müşteri ilişkileri", "purpose": "Sözleşmenin yürütülmesi", "org_unit_id": self.unit,
            "owner": "veri.sahibi", "legal_basis": "contract", "retention_rule_id": rule, "foreign_transfer": 1,
            "transfer_countries": "İrlanda", "transfer_mechanism": "standard_contract", "transfer_signed_on": "2026-03-02",
            "transfer_notified_on": "2026-03-10"})["id"]
        gaps = lambda: {g["key"] for g in self.ok("GET", f"/processing_activities/{aid}/context")["gaps"]}
        self.assertIn("transfer_late", gaps())                                      # 9 Mart son gün
        self.assertEqual(set_policy(self, "privacy.holidays", ["2026-03-04"])[0], 200)
        self.assertNotIn("transfer_late", gaps())                                   # tatil atlanınca 10 Mart
        with self.db() as db:
            self.assertEqual(str(transfer_notice_deadline(db, "2026-03-02"))[:10], "2026-03-10")


class EtkinSaklamaKurali(KvkkBase):
    def test_tek_tanim_risk_gosterge_imha_kapsami(self):                           # KVY-AN-13
        from tedarik.modules.privacy import activity_gaps, disposal_state
        from tedarik.modules.regulation import Context, ind_retention
        with self.db() as db:
            db.execute("UPDATE tdr_data_columns SET personal_data='personal' WHERE id=?", (self.col["TCKN"],))
        rule = self.ok("POST", "/retention_rules", {"name": "Kampanya listeleri", "period_value": 2, "period_unit": "year",
                                                    "trigger_event": "Kampanya bitişi", "disposal_method": "destruction"})["id"]
        # faaliyetin kuralı tabloya geçmez: risk puanı tabloyu "saklama süresi yok" sayar
        aid = self.ok("POST", "/processing_activities", {"name": "Kampanya", "purpose": "Pazarlama iletişimi",
                                                         "org_unit_id": self.unit, "owner": "veri.sahibi",
                                                         "retention_rule_id": rule})["id"]
        self.ok("POST", f"/processing_activities/{aid}/links", {"tables": [self.musteri]})
        self.assertIn("saklama süresi yok", self.ok("GET", f"/data_tables/{self.musteri}/risk")["gaps"])
        self.ok("PATCH", f"/data_tables/{self.musteri}", {"retention_rule_id": rule})
        self.assertNotIn("saklama süresi yok", self.ok("GET", f"/data_tables/{self.musteri}/risk")["gaps"])
        with self.db() as db:
            self.assertEqual(disposal_state(db)["tables_in_scope"], 1)
            self.assertEqual(ind_retention(Context(db))[1], [])
        # pasif kural her yerde yok sayılır
        self.ok("PATCH", f"/retention_rules/{rule}", {"active": 0})
        self.assertIn("saklama süresi yok", self.ok("GET", f"/data_tables/{self.musteri}/risk")["gaps"])
        with self.db() as db:
            self.assertEqual(disposal_state(db)["tables_in_scope"], 0)
            details = [i["detail"] for i in ind_retention(Context(db))[1]]
            self.assertIn("Tabloya bağlı saklama ve imha kuralı pasif", details)
            act = one(db, "SELECT * FROM tdr_processing_activities WHERE id=?", (aid,))
            self.assertIn("pasif", {g["key"]: g["text"] for g in activity_gaps(db, act)}["retention"])
        run = self.ok("POST", "/disposal_runs", {"title": "Dönem imhası", "planned_date": day(0), "owner": "dev"})["id"]
        self.assertEqual(self.ok("POST", f"/disposal_runs/{run}/generate", {})["items"], [])


class IhlalSuresiPolitikasi(KvkkBase):
    def test_gosterge_ihlal_kaydiyla_ayni_sureyi_kullanir(self):                  # KVY-AN-33
        from tedarik.modules.regulation import Context, ind_breach
        detected = (datetime.now(timezone.utc) - timedelta(hours=50)).isoformat(timespec="seconds")
        self.ok("POST", "/privacy_breaches", {"title": "Liste yanlış alıcıya", "owner": "kvkk.sorumlusu",
                                              "description": "Sentetik", "detected_at": detected})
        with self.db() as db:
            self.assertEqual(ind_breach(Context(db))[1], [])                          # 72 saat dolmadı
        self.assertEqual(set_policy(self, "privacy.notification_hours", 48)[0], 200)
        with self.db() as db:
            items = ind_breach(Context(db))[1]
        self.assertEqual(len(items), 1)
        self.assertIn("48 saat", items[0]["detail"])


class AsgariRiskGerekcesi(unittest.TestCase):
    def test_istisnayla_asgari_riskte_celisen_cumle_yok(self):                     # KVY-AN-38
        from tedarik.modules.ai_inventory import classify
        derog = classify({"annex_iii": ["education"], "derogation": "narrow_procedural"})
        self.assertEqual(derog["risk_class"], "minimal")
        self.assertTrue(any("md. 6(3)" in b for b in derog["basis"]))
        self.assertFalse(any("işaretlenmedi" in b for b in derog["basis"]))
        plain = classify({})
        self.assertEqual(plain["risk_class"], "minimal")
        self.assertTrue(any("işaretlenmedi" in b for b in plain["basis"]))


if __name__ == "__main__":
    unittest.main()
