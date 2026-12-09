"""Ö3 — kayıt bütünlüğü ve göstergelerin güvenilirliği (K-048): sonuçlandırılmış denetimin kilidi, gerekçeli
düzeltme ve mühürlü rapor sürümleri; DÖF'süz bulgu kapanışı; KVKK başvurusu ve ihlal kaydının kilitleri; riskin
"yeniden değerlendirilmeli" işareti; kontrol görevi iptallerinin göstergeye etkisi. Veri sentetiktir."""
from datetime import date, timedelta

from test_guvence import GuvenceBase, day
from test_tedarik import Base


class DenetimMuhru(GuvenceBase):
    def complete(self):
        self.ok("PATCH", f"/audits/{self.audit}", {"status": "in_progress", "actual_start": day(-1)}, app=self.auditor)
        live = self.ok("GET", f"/audits/{self.audit}/report")
        self.assertTrue(live["live"])                                   # açık denetimde canlı taslak
        self.ok("PATCH", f"/audits/{self.audit}", {"status": "completed", "actual_end": day(0), "opinion": "effective",
                                                   "conclusion": "Yedekleme kontrolleri etkin çalışıyor.",
                                                   "untested_reason": "Kontrol bir sonraki dönemin denetimine bırakıldı."},
                app=self.auditor)

    def test_sonuclanan_denetim_kilitlenir_duzeltme_yeni_rapor_surumudur(self):
        """DNT-AN-08 / DNT-AN-35: sonuçlandırılmış denetim düzenlenmez; düzeltme gerekçeli ve izlidir; rapor her
        sonuçlandırma ve düzeltmede SHA-256 özetiyle mühürlenmiş yeni sürüm olarak saklanır."""
        self.complete()
        first = self.ok("GET", f"/audits/{self.audit}/report")
        self.assertFalse(first["live"])
        self.assertEqual((first["seal"]["version"], first["seal"]["verified"]), (1, True))
        self.assertEqual(first["audit"]["conclusion"], "Yedekleme kontrolleri etkin çalışıyor.")
        # kilit: içerik alanı genel düzenlemeyle değişmez
        status, body = self.call("PATCH", f"/audits/{self.audit}", {"conclusion": "Sessizce değişti"}, app=self.auditor)
        self.assertEqual(status, 409)
        self.assertIn("Düzeltme kaydet", body["error"])
        # düzeltme kuralları
        fix = {"fields": {"conclusion": "Yedekleme kontrolleri etkin; örneklem 25 gün."},
               "reason": "Örneklem büyüklüğü sonuç metnine yazılmamıştı."}
        self.assertEqual(self.call("POST", f"/audits/{self.audit}/correct", {**fix, "reason": "kısa"},
                                   app=self.auditor)[0], 400)
        self.assertEqual(self.call("POST", f"/audits/{self.audit}/correct", {**fix, "fields": {"status": "planned"}},
                                   app=self.auditor)[0], 400)
        self.assertEqual(self.call("POST", f"/audits/{self.audit}/correct", fix, app=self.owner)[0], 403)
        ctx = self.ok("POST", f"/audits/{self.audit}/correct", fix, app=self.auditor)
        self.assertEqual(len(ctx["corrections"]), 1)
        self.assertEqual(ctx["corrections"][0]["corrected_by"], "denetci")
        self.assertEqual(self.call("POST", f"/audits/{self.audit}/correct", fix, app=self.auditor)[0], 400)   # değişiklik yok
        latest = self.ok("GET", f"/audits/{self.audit}/report")
        self.assertEqual((latest["seal"]["version"], len(latest["versions"])), (2, 2))
        self.assertIn("Düzeltme", latest["seal"]["reason"])
        self.assertEqual(latest["audit"]["conclusion"], fix["fields"]["conclusion"])
        old = self.ok("GET", f"/audits/{self.audit}/report?version=1")
        self.assertEqual(old["audit"]["conclusion"], "Yedekleme kontrolleri etkin çalışıyor.")
        self.assertEqual(self.call("GET", f"/audits/{self.audit}/report?version=9")[0], 404)
        # sürüm ve düzeltme kayıtları veritabanında da değişmez
        for sql in ("UPDATE tdr_audit_report_versions SET content='{}' WHERE audit_id=?",
                    "UPDATE tdr_audit_corrections SET reason='x' WHERE audit_id=?"):
            with self.assertRaises(Exception):
                with self.db() as db:
                    db.execute(sql, (self.audit,))
        methods = [e["method"] for e in self.ok("GET", f"/audit_log?object_type=audits&object_id={self.audit}")]
        self.assertIn("CORRECT", methods)

    def test_dofsuz_kapanis_politikadaki_onemde_gerekce_ister(self):
        """DNT-AN-24: yüksek/kritik bulgu tamamlanmış DÖF olmadan ancak gerekçeyle kapanır; düşük önemde gerekmez."""
        high = self.ok("POST", "/findings", {"title": "Geri yükleme testi yapılmıyor", "control_id": self.ctl,
                                             "audit_id": self.audit, "owner": "ayse", "severity": "high",
                                             "due_date": day(30)}, app=self.auditor)["id"]
        self.assertTrue(self.ok("GET", f"/findings/{high}/context")["closure_needs_reason"])
        close = {"status": "closed", "closure_note": "Test yapıldı.", "root_cause": "Test takvimi tanımlı değildi"}
        status, body = self.call("PATCH", f"/findings/{high}", close, app=self.auditor)
        self.assertEqual(status, 400)
        self.assertIn("DÖF'süz kapanış gerekçesi", body["error"])
        self.ok("PATCH", f"/findings/{high}", {**close, "no_action_reason": "Geri yükleme testi denetim sırasında yapıldı, kanıt eklendi."},
                app=self.auditor)
        self.assertTrue(self.ok("GET", f"/findings/{high}")["no_action_reason"])
        low = self.ok("POST", "/findings", {"title": "Günlük adı tutarsız", "control_id": self.ctl, "audit_id": self.audit,
                                            "owner": "ayse", "severity": "low"}, app=self.auditor)["id"]
        self.ok("PATCH", f"/findings/{low}", close, app=self.auditor)
        self.assertIsNone(self.ok("GET", f"/findings/{low}")["no_action_reason"])
        rule = next(p for p in self.ok("GET", "/policies?limit=500") if p["code"] == "finding.closure_requires_action")
        self.assertEqual(rule["value_json"].replace(" ", ""), '["high","critical"]')


class KvkkKilitleri(Base):
    def test_basvuru_tarihi_gerekceyle_degisir_kapanan_basvuru_kilitlenir(self):
        """KVY-AN-20: yasal süreyi belirleyen başvuru tarihi gerekçeyle değişir; yanıtlanan başvuru değişmez."""
        groups = {g["name"]: g["id"] for g in self.ok("GET", "/data_subject_groups?limit=100")}
        rid = self.ok("POST", "/subject_requests", {
            "received_on": day(-10), "request_type": "access", "description": "Verilerimin listesini istiyorum",
            "owner": "kvkk.sorumlusu", "subject_group_id": groups["Müşteri"], "subject_reference": "CRM-1001"})["id"]
        self.assertEqual(self.call("PATCH", f"/subject_requests/{rid}", {"received_on": day(-5)})[0], 400)
        self.ok("PATCH", f"/subject_requests/{rid}", {"received_on": day(-5), "date_change_reason": "KEP alındı tarihi esas"})
        record = self.ok("GET", f"/subject_requests/{rid}")
        self.assertEqual((record["due_date"], record["date_change_reason"]), (day(25), "KEP alındı tarihi esas"))
        self.ok("PATCH", f"/subject_requests/{rid}", {"status": "answered", "response_date": day(0), "identity_verified": 1,
                                                      "response_summary": "Veri dökümü KEP ile gönderildi"})
        self.assertEqual(self.call("PATCH", f"/subject_requests/{rid}", {"description": "Sonradan"})[0], 409)
        with self.assertRaises(Exception) as caught:
            with self.db() as db:
                db.execute("UPDATE tdr_subject_requests SET description='x' WHERE id=?", (rid,))
        self.assertIn("Sonuçlanmış kayıt", str(caught.exception))

    def test_ihlal_tespit_zamani_ve_karar_degisikligi(self):
        """KVY-AN-25: tespit zamanı yalnızca Yönetici gerekçesiyle değişir; verilen karar yeni gerekçeyle değişir;
        kapanan ihlal kaydı değişmez."""
        stamp = lambda hours: (date.today() - timedelta(days=1)).isoformat() + f"T{hours:02d}:00:00+00:00"   # noqa: E731
        breach = self.ok("POST", "/privacy_breaches", {"title": "Liste yanlış alıcıya gitti", "owner": "kvkk.sorumlusu",
                                                       "detected_at": stamp(9), "description": "Sentetik"})["id"]
        manager = self.make(role="SUPPLIER_MANAGER", user="ayse")
        self.assertEqual(self.call("PATCH", f"/privacy_breaches/{breach}", {"detected_at": stamp(11),
                         "detected_at_change_reason": "Güvenlik ekibinin ilk e-postası 11:00"}, app=manager)[0], 403)
        self.assertEqual(self.call("PATCH", f"/privacy_breaches/{breach}", {"detected_at": stamp(11),
                                                                           "detected_at_change_reason": "kısa"})[0], 400)
        self.ok("PATCH", f"/privacy_breaches/{breach}", {"detected_at": stamp(11),
                                                         "detected_at_change_reason": "Güvenlik ekibinin ilk e-postası 11:00"})
        self.assertEqual(self.ok("GET", f"/privacy_breaches/{breach}")["detected_at_change_reason"],
                         "Güvenlik ekibinin ilk e-postası 11:00")
        self.ok("PATCH", f"/privacy_breaches/{breach}", {"notify_decision": "not_required",
                                                         "decision_rationale": "Veri şifreliydi, alıcı sildi"})
        self.assertEqual(self.call("PATCH", f"/privacy_breaches/{breach}", {"notify_decision": "notify"})[0], 400)
        self.ok("PATCH", f"/privacy_breaches/{breach}", {"notify_decision": "notify",
                                                         "decision_rationale": "Şifre anahtarı da gönderilmiş"})
        self.ok("PATCH", f"/privacy_breaches/{breach}", {"subjects_notify_decision": "not_required",       # KVY-AN-27
                                                         "subjects_decision_rationale": "Veri şifreliydi, kişiler için risk düşük"})
        self.ok("PATCH", f"/privacy_breaches/{breach}", {"authority_notified_at": stamp(20), "status": "closed",
                                                         "measures": "Alıcıdan silme teyidi alındı"})
        self.assertEqual(self.call("PATCH", f"/privacy_breaches/{breach}", {"measures": "Ek önlem"})[0], 409)
        with self.assertRaises(Exception):
            with self.db() as db:
                db.execute("UPDATE tdr_privacy_breaches SET measures='x' WHERE id=?", (breach,))


class RiskYenidenDegerlendirme(Base):
    def assess(self, risk):
        return self.ok("POST", f"/supplier_risks/{risk}/assessments", {"rationale": "Alternatif yok", "mitigations": []})

    def my_risks(self):
        found = self.ok("GET", "/my-work")
        return {r["id"] for r in found.get("risks", []) if r.get("needs_reassessment") == 1}

    def test_olasilik_degisince_yeniden_degerlendirilmeli(self):
        """RSK-AN-19: değerlendirilmiş riskte olasılık/etki değişince seviye eski artık puana dayanır; risk yeni
        değerlendirmeye kadar işaretlenir, İşlerim'de ve sağlık kontrolünde görünür."""
        _, _, supplier, _ = self.base_data()
        risk = self.ok("POST", "/supplier_risks", {
            "title": "Tek tedarikçiye bağımlılık", "supplier_id": supplier, "category": "concentration", "owner": "dev",
            "appetite": 6, "likelihood": 4, "impact": 5, "review_date": "2099-01-01",
            "cause": "Alternatif tedarikçi olmadığı için", "risk_event": "kesinti hizmeti durdurabilir",
            "consequence": "taahhüt edilen süre aşılabilir"})["id"]
        self.assess(risk)
        self.assertEqual(self.ok("GET", f"/supplier_risks/{risk}")["needs_reassessment"], 0)
        self.ok("PATCH", f"/supplier_risks/{risk}", {"likelihood": 2})
        self.assertEqual(self.ok("GET", f"/supplier_risks/{risk}")["needs_reassessment"], 1)
        self.assertIn(risk, self.my_risks())
        health = {x["key"]: x for x in self.ok("GET", "/health-check")["checks"]}
        self.assertEqual(health["risks_reassessment"]["count"], 1)
        self.assess(risk)
        self.assertEqual(self.ok("GET", f"/supplier_risks/{risk}")["needs_reassessment"], 0)


class KontrolIptalGostergesi(Base):
    def test_son_tarihten_sonra_iptal_paydada_kalir(self):
        """KNT-AN-12: son tarihi geçmiş görevin iptali zamanında icra oranını iyileştirmez; iptaller ayrıca sayılır."""
        from tedarik.modules.control_tasks import stats
        control = self.ok("POST", "/controls", {"name": "Erişim listesi gözden geçirmesi", "execution_mode": "manual",
                                                "frequency": "monthly", "owner": "ayse", "task_trigger": "schedule",
                                                "method": "Liste kontrol edilir."})["id"]
        task = self.ok("GET", "/control_tasks/board?view=open")["items"][0]
        self.ok("POST", f"/control_tasks/{task['id']}/cancel", {"note": "Geç fark edildi, iptal"})
        past = date.today() - timedelta(days=20)
        with self.db() as db:
            db.execute("UPDATE tdr_control_tasks SET due_date=?, cancelled_at=? WHERE id=?",
                       (past.isoformat(), (past + timedelta(days=5)).isoformat() + "T10:00:00+00:00", task["id"]))
            late = stats(db, control)
            db.execute("UPDATE tdr_control_tasks SET cancelled_at=? WHERE id=?",
                       ((past - timedelta(days=2)).isoformat() + "T10:00:00+00:00", task["id"]))
            early = stats(db, control)
        self.assertEqual((late["due"], late["on_time"], late["on_time_pct"]), (1, 0, 0.0))
        self.assertEqual((late["cancelled"], late["cancelled_late"], late["cancelled_pct"]), (1, 1, 100.0))
        self.assertEqual((early["due"], early["on_time_pct"], early["cancelled"], early["cancelled_late"]),
                         (0, None, 1, 0))


class KrizBasariOlcusu(Base):
    def test_hedef_asilan_gercek_olay_basarili_sayilmaz(self):
        """BCM-AN (Ö3): gerçek olaydan oluşan tatbikat kaydı, görevler bitse de BİA hedef kurtarma süresi aşıldıysa
        "kısmen başarılı" sayılır; hedef BİA'dan alınır."""
        process = self.ok("POST", "/processes", {"name": "Ödeme işlemleri"})["id"]
        with self.db() as db:
            plan = db.execute("INSERT INTO tdr_bc_plans (code, title, plan_type, owner, status, version, created_at) "
                              "VALUES ('BSP-0009','Ödeme planı','drp','x','approved','1.0','2026-01-01T00:00:00+00:00')").lastrowid
            bia = db.execute("INSERT INTO tdr_bias (code, title, process_id, owner, rto_hours, created_at) "
                             "VALUES ('BIA-0009','Ödeme BİA',?,'x',1,'2026-01-01T00:00:00+00:00')", (process,)).lastrowid
            db.execute("INSERT INTO tdr_bc_plan_bias (plan_id, bia_id) VALUES (?,?)", (plan, bia))
            db.execute("INSERT INTO tdr_bc_plan_steps (plan_id, phase, position, action, responsible) "
                       "VALUES (?,'recovery',1,'İkincil sisteme geç','dev')", (plan,))
        made = self.ok("POST", "/bc_incidents/declare", {"title": "Ödeme sistemi durdu", "plan_ids": [plan],
                                                         "description": "Sentetik", "severity": "high"})
        for task in made["tasks"]:
            self.ok("POST", f"/bc_incident_tasks/{task['id']}/status", {"status": "done"})
        with self.db() as db:            # ilan 3 saat önce: hedef (60 dk) aşıldı
            db.execute("UPDATE tdr_bc_incidents SET declared_at=? WHERE id=?",
                       ((date.today() - timedelta(days=1)).isoformat() + "T09:00:00+00:00", made["id"]))
        closed = self.ok("POST", f"/bc_incidents/{made['id']}/transition", {
            "status": "closed", "summary": "Ödeme sistemi ikincil sistemden 3 saatte kurtarıldı.",
            "lessons_learned": "Geçiş adımları otomatikleştirilmeli"})
        exercise = self.ok("GET", f"/bc_exercises/{closed['exercise_id']}")
        self.assertEqual((exercise["target_recovery_minutes"], exercise["outcome"]), (60, "partially_successful"))
        self.assertGreater(exercise["achieved_recovery_minutes"], 60)
