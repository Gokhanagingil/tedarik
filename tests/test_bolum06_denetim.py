"""Bölüm 06 (denetim ve güvence) risk maddeleri (K-055): test edilmeyen kontrol gerekçesi, kabul edilen kanıt sürümü,
sonuçlanan denetimde açık talep ve kanıt bağı, bulgu kapanış geçmişi, DÖF sahibinin geçişleri ve kapsam."""
import unittest

from test_guvence import GuvenceBase, b64, day

from tedarik import notify


class Base06(GuvenceBase):
    def start(self):
        self.ok("PATCH", f"/audits/{self.audit}", {"status": "in_progress", "actual_start": day(-1)}, app=self.auditor)

    def done(self, **extra):
        return {"status": "completed", "actual_end": day(0), "opinion": "effective", "conclusion": "Etkin.", **extra}

    def policy(self, code, value):
        pol = [p for p in self.ok("GET", "/policies?limit=500") if p["code"] == code][0]
        self.ok("PATCH", f"/policies/{pol['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": value})


class TestEdilmeyenKontrol(Base06):
    """DNT-AN-10: test edilmeyen planlı kontrol varken denetim ancak gerekçeyle tamamlanır; gerekçe rapordadır."""

    def test_gerekce_zorunlu_raporda_kapsam_sinirlamasi(self):
        self.start()
        self.assertTrue(self.ok("GET", f"/audits/{self.audit}/context")["untested_requires_reason"])
        status, err = self.call("PATCH", f"/audits/{self.audit}", self.done(), app=self.auditor)
        self.assertEqual(status, 400, err)
        self.assertIn("test edilmedi", err["error"])
        self.assertIn("KTL-0001", err["error"])
        short = self.done(untested_reason="Zaman yetmedi")
        self.assertEqual(self.call("PATCH", f"/audits/{self.audit}", short, app=self.auditor)[0], 400)
        reason = "Kontrol yeni yedekleme altyapısına geçiş nedeniyle bir sonraki çeyreğe bırakıldı."
        self.ok("PATCH", f"/audits/{self.audit}", self.done(untested_reason=reason), app=self.auditor)
        report = self.ok("GET", f"/audits/{self.audit}/report")
        self.assertEqual(report["audit"]["untested_reason"], reason)
        self.assertEqual(report["summary"]["untested"], 1)
        self.assertEqual(self.call("PATCH", f"/audits/{self.audit}", {"untested_reason": "Değişti " * 4},
                                   app=self.auditor)[0], 409)          # mühürlü: yalnızca gerekçeli düzeltme
        fixed = "Kontrol geçiş projesi nedeniyle kapsam dışı bırakıldı; Q1 denetim planına alındı."
        self.ok("POST", f"/audits/{self.audit}/correct", {"fields": {"untested_reason": fixed},
                                                          "reason": "Gerekçe metni yönetim kararına göre düzeltildi"},
                app=self.auditor)
        self.assertEqual(self.ok("GET", f"/audits/{self.audit}/report")["audit"]["untested_reason"], fixed)

    def test_acik_denetimde_yazilmaz_test_edilince_saklanmaz(self):
        self.assertEqual(self.call("PATCH", f"/audits/{self.audit}", {"untested_reason": "Önceden yazılan gerekçe metni"},
                                   app=self.auditor)[0], 400)
        self.start()
        self.ok("POST", "/executions", {"control_id": self.ctl, "audit_id": self.audit, "status": "pass",
                                        "details": "Örneklem: 3 ay, sapma yok"}, app=self.auditor)
        self.ok("PATCH", f"/audits/{self.audit}", self.done(untested_reason="Gereksiz gerekçe metni burada"),
                app=self.auditor)
        self.assertIsNone(self.ok("GET", f"/audits/{self.audit}")["untested_reason"])

    def test_kural_tabanli_ozet_kapsam_sinirlamasini_soyler(self):
        from tedarik import ai
        report = {"audit": {"name": "Takip denetimi", "untested_reason": "Dönem verisi eksik; sonraki plana aktarıldı."},
                  "summary": {"standards": 1, "clauses": 2, "tests": 4, "pass": 1, "fail": 1, "untested": 2, "findings": 0}}
        text = ai.report_rules(report)["summary"]
        self.assertIn("4 planlı kontrolle", text)
        self.assertNotIn("test edilerek", text)
        self.assertIn("2 kontrol test edilmemiştir", text)
        self.assertIn("Kapsam sınırlaması: Dönem verisi eksik", text)
        report["summary"]["untested"] = 0
        self.assertNotIn("Kapsam sınırlaması", ai.report_rules(report)["summary"])

    def test_politika_kapaliyken_gerekce_istenmez(self):
        self.policy("audit.untested_requires_reason", "false")
        self.assertEqual(self.call("PATCH", "/policies/" + str([p for p in self.ok("GET", "/policies?limit=500")
                                                               if p["code"] == "audit.untested_requires_reason"][0]["id"]),
                                   {"value_json": "\"hayır\""})[0], 400)
        self.start()
        self.assertFalse(self.ok("GET", f"/audits/{self.audit}/context")["untested_requires_reason"])
        self.ok("PATCH", f"/audits/{self.audit}", self.done(), app=self.auditor)


class KabulEdilenSurum(Base06):
    """DNT-AN-18: kabulde incelenen dosya sürümü ve SHA-256 talepte dondurulur; sonraki sürüm kabulü değiştirmez."""

    def submit(self):
        rid = self.ok("POST", "/evidence_requests/bulk", {"audit_id": self.audit, "items": [{"control_id": self.ctl}]},
                      app=self.auditor)["created"][0]
        sub = self.ok("POST", f"/evidence_requests/{rid}/submit",
                      {"file_name": "yedek.txt", "content_base64": b64(b"sentetik yedek gunlugu v1\n")}, app=self.owner)
        return rid, sub["evidence_id"]

    def test_surum_ve_ozet_dondurulur(self):
        rid, ev = self.submit()
        first = self.ok("GET", f"/evidence/{ev}/context")["files"][0]
        accepted = self.ok("POST", f"/evidence_requests/{rid}/review", {"decision": "accept", "version": 1},
                           app=self.auditor)
        self.assertEqual((accepted["accepted_version"], accepted["accepted_sha256"]), (1, first["sha256"]))
        self.ok("POST", f"/evidence/{ev}/files", {"file_name": "yedek.txt",
                                                  "content_base64": b64(b"sentetik yedek gunlugu v2\n")})
        again = self.ok("GET", f"/evidence_requests/{rid}")
        self.assertEqual((again["accepted_version"], again["accepted_sha256"]), (1, first["sha256"]))
        self.assertEqual(self.call("PATCH", f"/evidence_requests/{rid}", {"accepted_version": 2})[0], 400)
        log = self.ok("GET", f"/audit_log?object_type=evidence_requests&object_id={rid}")
        self.assertTrue(any(e["method"] == "REVIEW" and '"accepted_version": 1' in (e["changes_json"] or "") for e in log))

    def test_inceleme_sirasinda_yeni_surum_kabulu_durdurur(self):
        rid, ev = self.submit()
        self.ok("POST", f"/evidence/{ev}/files", {"file_name": "yedek.txt",
                                                  "content_base64": b64(b"sonradan gelen surum\n")})
        status, err = self.call("POST", f"/evidence_requests/{rid}/review", {"decision": "accept", "version": 1},
                                app=self.auditor)
        self.assertEqual(status, 409, err)
        self.assertIn("yeni sürüm", err["error"])
        self.assertEqual(self.ok("POST", f"/evidence_requests/{rid}/review", {"decision": "accept", "version": 2},
                                 app=self.auditor)["accepted_version"], 2)


class SonuclananDenetim(Base06):
    """DNT-AN-20: sonuçlanan denetimin yanıt bekleyen talepleri iptal edilir, teslim alınmaz, kanıt bağı değişmez."""

    def test_acik_talepler_iptal_teslim_ve_hatirlatma_yok(self):
        rid = self.ok("POST", "/evidence_requests/bulk", {"audit_id": self.audit, "due_date": day(-3),
                                                          "items": [{"control_id": self.ctl}]}, app=self.auditor)["created"][0]
        self.start()
        self.ok("PATCH", f"/audits/{self.audit}", self.done(untested_reason="Kanıt gelmediği için test yapılamadı."),
                app=self.auditor)
        req = self.ok("GET", f"/evidence_requests/{rid}")
        self.assertEqual(req["status"], "cancelled")
        self.assertIn("kendiliğinden iptal", req["review_note"])
        body = {"file_name": "geç.txt", "content_base64": b64(b"gec teslim\n")}
        self.assertEqual(self.call("POST", f"/evidence_requests/{rid}/submit", body, app=self.owner)[0], 409)
        with self.db() as db:
            notify.reminders(db, self.app)
            late = db.execute("SELECT COUNT(*) AS n FROM tdr_notifications WHERE event='evidence_request.overdue'"
                              ).fetchone()["n"]
        self.assertEqual(late, 0)

    def test_iptal_edilen_denetim_ve_eski_kayitlar(self):
        rid = self.ok("POST", "/evidence_requests/bulk", {"audit_id": self.audit, "items": [{"control_id": self.ctl}]},
                      app=self.auditor)["created"][0]
        self.ok("PATCH", f"/audits/{self.audit}", {"status": "cancelled"}, app=self.auditor)
        self.assertEqual(self.ok("GET", f"/evidence_requests/{rid}")["status"], "cancelled")
        other = self.ok("POST", "/audits", {"name": "Eski denetim", "planned_start": day(-30), "planned_end": day(-20),
                                            "scope": "Sentetik iç kapsam"})["id"]
        old = self.ok("POST", "/evidence_requests", {"title": "Eski talep", "audit_id": other, "assignee": "ayse",
                                                     "due_date": day(-10)}, app=self.auditor)["id"]
        with self.db() as db:                     # kural gelmeden önce sonuçlanmış denetim (eski veri)
            db.execute("UPDATE tdr_audits SET status='closed' WHERE id=?", (other,))
        with self.db() as db:
            notify.reminders(db, self.app)
        old_req = self.ok("GET", f"/evidence_requests/{old}")
        self.assertEqual(old_req["status"], "cancelled")
        self.assertIn("kapandı", old_req["review_note"])

    def test_kanit_bagi_kilitli(self):
        up = self.ok("POST", "/evidence/upload", {"title": "Yedek raporu", "file_name": "r.txt",
                                                  "content_base64": b64(b"rapor\n"), "audits": [self.audit]})
        self.start()
        self.ok("PATCH", f"/audits/{self.audit}", self.done(untested_reason="Kontrol kanıt incelemesiyle sınırlı tutuldu."),
                app=self.auditor)
        ev = up["evidence_id"] if "evidence_id" in up else up["id"]
        status, err = self.call("POST", f"/evidence/{ev}/links", {"audits": []})
        self.assertEqual(status, 409, err)
        self.assertIn("Sonuçlanmış denetim", err["error"])
        self.ok("POST", f"/evidence/{ev}/links", {"audits": [self.audit], "controls": [self.ctl]})   # bağ korunarak
        other = self.ok("POST", "/evidence/upload", {"title": "Sonradan", "file_name": "s.txt",
                                                     "content_base64": b64(b"sonra\n")})
        other_id = other["evidence_id"] if "evidence_id" in other else other["id"]
        self.assertEqual(self.call("POST", f"/evidence/{other_id}/links", {"audits": [self.audit]})[0], 409)
        self.assertEqual(self.call("POST", "/evidence/upload", {"title": "Yeni", "file_name": "y.txt",
                                                                "content_base64": b64(b"yeni\n"),
                                                                "audits": [self.audit]})[0], 409)


class BulguKapanisGecmisi(Base06):
    """DNT-AN-28: yeniden açma gerekçesi ayrı alandadır; kapanış notları değişmez geçmişte korunur."""

    def test_yeniden_acma_ayri_gerekce_ve_gecmis(self):
        fid = self.ok("POST", "/findings", {"title": "Yedek günlüğü eksik", "severity": "medium",
                                            "audit_id": self.audit, "owner": "ayse"}, app=self.auditor)["id"]
        self.ok("PATCH", f"/findings/{fid}", {"status": "closed", "closure_note": "Eksik günlük tamamlandı.",
                                              "root_cause": "Günlük aktarımı izlenmiyordu"}, app=self.auditor)
        self.assertEqual(self.call("PATCH", f"/findings/{fid}", {"status": "open", "closure_note": "Tekrar görüldü"},
                                   app=self.auditor)[0], 400)            # eski yol: kapanış notunun üzerine yazmaz
        self.assertEqual(self.call("PATCH", f"/findings/{fid}", {"status": "open", "reopen_reason": "kısa"},
                                   app=self.auditor)[0], 400)
        reopened = self.ok("PATCH", f"/findings/{fid}", {"status": "open",
                                                         "reopen_reason": "Ekim örnekleminde yine eksik günlük var"},
                           app=self.auditor)
        self.assertEqual((reopened["closure_note"], reopened["reopen_reason"], reopened["closed_at"]),
                         (None, "Ekim örnekleminde yine eksik günlük var", None))
        self.assertEqual(self.call("PATCH", f"/findings/{fid}", {"reopen_reason": "Başka bir gerekçe metni"},
                                   app=self.auditor)[0], 400)
        self.ok("PATCH", f"/findings/{fid}", {"status": "closed", "closure_note": "Otomatik günlük izleme kuruldu."},
                app=self.auditor)
        history = self.ok("GET", f"/findings/{fid}/context")["history"]
        self.assertEqual([(h["from_status"], h["to_status"]) for h in history],
                         [("open", "closed"), ("closed", "open"), ("open", "closed")])
        self.assertEqual([h["note"] for h in history], ["Otomatik günlük izleme kuruldu.",
                                                        "Ekim örnekleminde yine eksik günlük var", "Eksik günlük tamamlandı."])
        self.assertEqual(history[0]["changed_by"], "denetci")
        with self.assertRaises(Exception):
            with self.db() as db:
                db.execute("UPDATE tdr_finding_history SET note='x' WHERE finding_id=?", (fid,))

    def test_risk_kabulu_gecmise_yazilir(self):
        fid = self.ok("POST", "/findings", {"title": "Eski sürüm yazılım", "severity": "low"})["id"]
        self.ok("PATCH", f"/findings/{fid}", {"status": "accepted", "closure_note": "Sistem 2027'de kapanacak."})
        self.ok("PATCH", f"/findings/{fid}", {"status": "in_progress", "reopen_reason": "Kapanış tarihi ertelendi"})
        history = self.ok("GET", f"/findings/{fid}/context")["history"]
        self.assertEqual([h["to_status"] for h in history], ["in_progress", "accepted"])
        self.assertEqual(history[1]["note"], "Sistem 2027'de kapanacak.")


class DofSahibi(Base06):
    """DNT-AN-30 / DNT-AN-34: DÖF'ü sahibi (rolünden ve biriminden bağımsız), Yönetici veya Denetçi ilerletir."""

    def setUp(self):
        super().setUp()
        self.unit_a = self.ok("POST", "/org_units", {"name": "Bilgi Teknolojileri"})["id"]
        self.unit_b = self.ok("POST", "/org_units", {"name": "Satın Alma"})["id"]
        fid = self.ok("POST", "/findings", {"title": "Yedek doğrulaması yok", "severity": "medium"})["id"]
        self.action = self.ok("POST", "/grc_actions", {"title": "Aylık geri yükleme testi", "finding_id": fid,
                                                       "owner": "izleyici", "org_unit_id": self.unit_a,
                                                       "due_date": day(20)})["id"]
        self.viewer_owner = self.make(role="VIEWER", user="izleyici")

    def test_goruntuleyici_sahip_ilerletir(self):
        self.assertEqual(self.call("PATCH", f"/grc_actions/{self.action}", {"status": "in_progress"},
                                   app=self.viewer_owner)[0], 403)        # genel yazma yetkisi yok
        started = self.ok("POST", f"/grc_actions/{self.action}/progress", {"status": "in_progress"}, app=self.viewer_owner)
        self.assertEqual(started["status"], "in_progress")
        self.assertEqual(self.call("POST", f"/grc_actions/{self.action}/progress", {"status": "validation"},
                                   app=self.viewer_owner)[0], 400)        # çözüm açıklaması gerekli
        self.assertEqual(self.call("POST", f"/grc_actions/{self.action}/progress", {"status": "completed"},
                                   app=self.viewer_owner)[0], 400)        # tamamlama bu uçta yok
        sent = self.ok("POST", f"/grc_actions/{self.action}/progress",
                       {"status": "validation", "resolution": "Ekim ve kasım geri yükleme testleri yapıldı"},
                       app=self.viewer_owner)
        self.assertEqual((sent["status"], sent["resolution"]), ("validation", "Ekim ve kasım geri yükleme testleri yapıldı"))
        self.assertEqual(self.call("POST", f"/grc_actions/{self.action}/progress", {"status": "in_progress"},
                                   app=self.viewer_owner)[0], 409)
        log = self.ok("GET", f"/audit_log?object_type=grc_actions&object_id={self.action}")
        self.assertTrue(any('"as_owner": true' in (e["changes_json"] or "") for e in log))
        done = self.ok("PATCH", f"/grc_actions/{self.action}", {"status": "completed",
                                                                "verification_note": "Test kayıtları incelendi"},
                       app=self.auditor)
        self.assertEqual(done["verified_by"], "denetci")

    def test_sahip_olmayan_katki_veren_ilerletemez(self):
        manager = self.make(role="SUPPLIER_MANAGER", user="tedarik.yoneticisi")
        insider = self.make(role="UNIT_USER", user="bt.kullanici", units=str(self.unit_a))
        for app in (manager, insider):
            self.assertEqual(self.call("PATCH", f"/grc_actions/{self.action}", {"status": "in_progress"}, app=app)[0], 403)
            self.assertEqual(self.call("POST", f"/grc_actions/{self.action}/progress", {"status": "in_progress"},
                                       app=app)[0], 403)
        self.ok("PATCH", f"/grc_actions/{self.action}", {"description": "Ayrıntı eklendi"}, app=insider)  # içerik yazılır
        self.assertEqual(self.ok("POST", f"/grc_actions/{self.action}/progress", {"status": "in_progress"},
                                 app=self.auditor)["status"], "in_progress")

    def test_servicenow_gorevinde_birim_kapsami(self):
        outsider = self.make(role="UNIT_USER", user="satinalma.kullanici", units=str(self.unit_b))
        status, err = self.call("POST", f"/grc_actions/{self.action}/servicenow", {}, app=outsider)
        self.assertEqual(status, 403, err)
        self.assertIn("kendi biriminizin", err["error"])
        insider = self.make(role="UNIT_USER", user="bt.kullanici", units=str(self.unit_a))
        self.assertNotEqual(self.call("POST", f"/grc_actions/{self.action}/servicenow", {}, app=insider)[0], 403)


if __name__ == "__main__":
    unittest.main()
