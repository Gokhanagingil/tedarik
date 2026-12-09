"""Demo verisi: boş veritabanına bir kez yüklenir, iş kurallarıyla tutarlıdır, ekranların uç noktaları çalışır."""
import json
import unittest
from datetime import date

from test_tedarik import Base
from tedarik import demo


class Demo(Base):
    def test_yukleme_tutarli_ve_tekrarsiz(self):
        passwords = demo.seed(self.app)
        self.assertEqual({p[0] for p in passwords}, {u[0] for u in demo.USERS})
        self.assertIsNone(demo.seed(self.app))                      # ikinci kez yüklenmez
        firms = self.ok("GET", "/suppliers?limit=1000")
        self.assertTrue(all(s["code"].startswith("FRM-") for s in firms))          # kodları sunucu üretir (K-017)
        with self.db() as db:
            from tedarik.db import rows
            # K-044: 45 tedarikçi + tedarikçimiz de olan müşteri; tedarikçi dışı ilişkiler ayrı firmalarda değil aynı kayıtta
            suppliers = rows(db, "SELECT supplier_id FROM tdr_firm_relations WHERE relation='supplier'")
            self.assertEqual(len(suppliers), 46)
            kinds = {r["relation"] for r in rows(db, "SELECT relation FROM tdr_firm_relations")}
            self.assertEqual(kinds, {"supplier", "customer", "partner", "dealer", "consultant", "certification_body",
                                     "auditor", "regulator", "other"})
            multi = rows(db, "SELECT supplier_id FROM tdr_firm_relations WHERE status<>'ended' GROUP BY supplier_id "
                             "HAVING COUNT(*) > 1")
            self.assertGreaterEqual(len(multi), 4)
            self.assertFalse(rows(db, "SELECT id FROM tdr_suppliers s WHERE NOT EXISTS (SELECT 1 FROM tdr_firm_relations r "
                                      "WHERE r.supplier_id=s.id)"))                  # ilişkisiz firma yok
            for c in rows(db, "SELECT c.name, s.name AS firm FROM tdr_companies c LEFT JOIN tdr_suppliers s ON s.id=c.firm_id "
                              "WHERE c.kind='customer'"):
                self.assertEqual(c["firm"], c["name"])                           # müşteri şirketi kendi firmasına bağlı
            for f in firms:                                                      # özet satırlarla tutarlı
                self.assertEqual(f["relation_kinds"] or None, ",".join(
                    k for k in ("supplier", "customer", "partner", "dealer", "consultant", "certification_body", "auditor",
                                "regulator", "group_company", "other")
                    if rows(db, "SELECT 1 FROM tdr_firm_relations WHERE supplier_id=? AND relation=? AND status<>'ended'",
                            (f["id"], k))) or None)
            # artık risk = olasılık × etki × (1 − azaltım) ve kabul kararları iştah içinde
            for a in rows(db, "SELECT * FROM tdr_risk_assessments"):
                self.assertAlmostEqual(float(a["residual"]), a["inherent"] * (1 - float(a["mitigation_pct"]) / 100), 4)
            for d in rows(db, "SELECT * FROM tdr_risk_decisions WHERE to_status='accepted'"):
                self.assertLessEqual(float(d["residual"]), float(d["appetite"]))
            # SLA "hedef tuttu" uygulamanın kuralıyla hesaplanmıştır
            for m in rows(db, "SELECT m.actual_value, m.met, d.target_value, d.direction FROM tdr_sla_measurements m "
                              "JOIN tdr_sla_definitions d ON d.id=m.sla_id"):
                ok = (m["actual_value"] >= m["target_value"]) if m["direction"] == "higher_better" \
                    else (m["actual_value"] <= m["target_value"])
                self.assertEqual(bool(m["met"]), ok)
            self.assertFalse(rows(db, "SELECT id FROM tdr_suppliers WHERE description NOT LIKE '%Sentetik%'"))
        # ekranların kullandığı uç noktalar dolu döner
        self.assertGreater(self.ok("GET", "/dashboard/summary")["suppliers"]["total"], 0)
        schedule = self.ok("GET", "/schedule")
        self.assertGreater(schedule["summary"]["review_overdue"], 0)
        campaigns = {c["name"]: c for c in self.ok("GET", "/survey_campaigns")}
        results = self.ok("GET", f"/survey_campaigns/{campaigns['2026 ilk yarı tedarikçi memnuniyeti']['id']}/results")
        self.assertGreater(results["submitted"], 20)
        anonymous = self.ok("GET", f"/survey_campaigns/{campaigns['Satın alma süreci iç müşteri memnuniyeti']['id']}/results")
        self.assertEqual(anonymous["submitted"], 8)
        self.assertFalse(anonymous["hidden"])
        # GRC platformu bölümleri: şirketler, kurumsal risk, CMDB, iş sürekliliği, dokümanlar
        companies = {c["name"]: c for c in self.ok("GET", "/companies")}
        self.assertEqual(companies["Demo Banka A.Ş."]["kind"], "customer")
        overview = self.ok("GET", "/risks/overview")
        self.assertGreater(len(overview["by_company"]), 3)
        self.assertGreater(overview["opportunities"], 0)
        self.assertTrue(any(c["status"] == "open" and c["assessed"] for c in overview["cycles"]))
        cmdb = self.ok("GET", "/cmdb/status")
        self.assertEqual(cmdb["unmapped_company"], 1)
        self.assertEqual({e["key"] for e in cmdb["exposures"]}, {"os_eos", "app_eos", "patch", "uptime"})
        cmdb_risks = self.ok("GET", "/supplier_risks?source=cmdb_rule")
        self.assertIn(companies["Demo Banka A.Ş."]["id"], {r["company_id"] for r in cmdb_risks})   # müşteri riski
        bcm = self.ok("GET", "/bcm/overview")
        self.assertIn(290, [g["achieved_recovery_minutes"] for g in bcm["rto_gaps"]])    # DR tatbikatı; gerçek olaylar da girer
        bia = self.ok("GET", f"/bias/{self.ok('GET', '/bias?status=approved')[0]['id']}/context")
        self.assertTrue(bia["mtpd_hours"] and bia["applications"] and bia["impacts"])
        docs = self.ok("GET", "/documents-overview")
        self.assertTrue(docs["awaiting_approval"])
        with self.db() as db:
            from tedarik.db import rows
            for d in rows(db, "SELECT * FROM tdr_documents WHERE status='published'"):
                self.assertTrue(rows(db, "SELECT id FROM tdr_document_revisions WHERE document_id=? AND revision=?",
                                     (d["id"], d["current_revision"])))
            for r in rows(db, "SELECT * FROM tdr_supplier_risks"):       # özet puanlar son değerlendirmeyle tutarlı
                last = rows(db, "SELECT residual FROM tdr_risk_assessments WHERE risk_id=? ORDER BY assessed_at DESC, id DESC "
                                "LIMIT 1", (r["id"],))
                self.assertEqual(r["residual_score"], float(last[0]["residual"]) if last else None)
        health = self.ok("GET", "/health-check")
        self.assertGreater(health["score"], 0)
        self.assertEqual({c["key"]: c for c in health["checks"]}["bia_suppliers_no_contract"]["count"], 1)   # K-061
        history = health["history"]          # K-062 md. 17: dünden geriye 30 günlük örnek puan; bugünü günlük iş yazar
        self.assertEqual(len(history), 30)
        self.assertNotIn(date.today().isoformat(), [str(h["snapshot_date"])[:10] for h in history])
        self.assertLessEqual(history[0]["score"], history[-1]["score"])
        # veri yönetişimi tanımları (K-041): seviyeler dokümana bağlı, kayıt kümeleri, kurala terim, gösterge geçmişi
        defs = self.ok("GET", "/datagov/definitions")
        self.assertTrue(all(lv["document_id"] for lv in defs["levels"]))
        self.assertEqual(sum(lv["terms"] for lv in defs["levels"]) + defs["unrated_terms"], len(self.ok("GET", "/datagov/glossary")["items"]))
        sets = self.ok("GET", "/term_record_sets?limit=100")
        self.assertIn("KTOKD = Z001 ve LOEVM boş", {r["summary"] for r in sets})
        self.assertTrue(any(r["term_id"] for r in self.ok("GET", "/dq_rules?limit=100")))
        kpis = {k["key"]: k for k in self.ok("GET", "/datagov/overview")["kpis"]["items"]}
        self.assertGreaterEqual(len(kpis["linked_tables"]["history"]), 13)
        self.assertIsNotNone(kpis["linked_tables"]["delta_30"])
        # K-071: veri alanı gösterge geçmişi, sahiplik teyidi, etki bildirimi yanıtları, kayıt kümesi sayımı, dört göz
        domain_kpis = self.ok("GET", "/datagov/overview")["domain_kpis"]["domains"]
        self.assertTrue(any(i["delta_30"] is not None for d in domain_kpis for i in d["items"].values()))
        attest = {d["name"]: d for d in self.ok("GET", "/datagov/stewardship")["domains"]}
        self.assertTrue(attest["Müşteri"]["ownership_confirmed_at"])
        health = {c["key"]: c for c in self.ok("GET", "/health-check")["checks"]}
        self.assertEqual([x["title"] for x in health["ownership_attest_overdue"]["items"]], ["BT Hizmet Yönetimi"])
        self.assertEqual(health["collector_host_changed"]["count"], 1)
        notices = self.ok("GET", "/impact_notices?limit=10")
        self.assertEqual(sorted(n["status"] for n in notices), ["planned", "realized"])
        self.assertTrue(any(r["matched_count"] for r in self.ok("GET", "/term_record_sets?limit=100")))
        self.assertEqual(len(self.ok("GET", "/dq_rules?limit=200&pending_by=deniz.koc")), 1)
        # politika istisnası (K-042): tek gereksinim; yüksek düzey risk kaydıyla izlenir; uyarılar ve yenileme görünür
        summary = self.ok("GET", "/policy_exceptions/summary")
        self.assertTrue(all(summary["by_subject"][k] for k in ("control", "obligation", "document")))
        self.assertTrue(summary["expiring"] and summary["failing_compensating"])
        with self.db() as db:
            from tedarik.db import rows
            exceptions = rows(db, "SELECT * FROM tdr_policy_exceptions")
            for e in exceptions:
                targets = [e[c] for c in ("control_id", "obligation_id", "document_id") if e[c]]
                self.assertEqual(len(targets), 1, e["title"])
                if e["risk_level"] in ("high", "critical") and e["status"] == "approved":
                    self.assertTrue(e["risk_id"], e["title"])
            self.assertTrue(any(e["renewal_of"] and e["status"] == "requested" for e in exceptions))
            self.assertTrue(any(e["status"] == "closed" and e["closed_at"] for e in exceptions))
            self.assertTrue(rows(db, "SELECT id FROM tdr_supplier_risks WHERE source='exception'"))
            # demo platform hesapları parolasızdır (oturum açamaz)
            for name in ("eski.personel", "eski.yonetici", "stajyer.demo", "bagimsiz.denetci"):
                self.assertIsNone(rows(db, "SELECT password_hash FROM users WHERE username=?", (name,))[0]["password_hash"])
        # platform erişim gözden geçirmesi: işaretler, tamamlanmış (kanıtlı) ve sürmekte olan gözden geçirme
        access = self.ok("GET", "/platform-access")
        for flag in ("dormant", "never_logged_in", "unit_user_no_unit", "expiring", "external"):
            self.assertGreater(access["counts"][flag], 0, flag)
        self.assertNotIn("eski.personel", {u["username"] for u in access["users"]})      # devre dışı bırakıldı
        reviews = {r["scope"]: r for r in self.ok("GET", "/platform_access_reviews")}
        self.assertEqual(reviews["all"]["status"], "completed")
        self.assertTrue(reviews["all"]["evidence_id"])
        self.assertEqual(reviews["privileged"]["status"], "open")
        ctx = self.ok("GET", f"/platform_access_reviews/{reviews['all']['id']}/context")
        self.assertEqual(ctx["unapplied"], 0)
        self.assertTrue(any(i["applied"] and i["apply_verified"] == 1 and i["apply_changes"] for i in ctx["items"]))
        # K-051: sürende biri platform dışında (doğrulanmamış) uygulanmış, biri uygulanmayı bekleyen "değiştirilsin"
        open_items = self.ok("GET", f"/platform_access_reviews/{reviews['privileged']['id']}/context")["items"]
        self.assertTrue(any(i["decision"] == "modify" and i["applied"] and i["apply_verified"] == 0 for i in open_items))
        self.assertTrue(any(i["decision"] == "modify" and not i["applied"] for i in open_items))
        # hacim bölümleri: zayıf kalan alanlar birkaç kat dolu, yaşam döngüsü durumları çeşitli ve 12+ aya yayılmış
        minimum = {"audits": 15, "audit_plans": 4, "audit_plan_items": 25, "workpapers": 20, "evidence_requests": 30,
                   "obligations": 25, "certifications": 10, "attestation_campaigns": 6, "attestations": 30,
                   "access_reviews": 8, "access_review_items": 45, "loss_events": 35, "privacy_breaches": 8,
                   "rcsa_campaigns": 5, "rcsa_items": 30, "kris": 18, "kri_values": 250, "processing_activities": 14,
                   "dpias": 7, "subject_requests": 30, "survey_campaigns": 10, "survey_responses": 200,
                   "bc_exercises": 15, "bc_incidents": 4, "bias": 12}
        with self.db() as db:
            from tedarik.db import one, rows
            for table, n in minimum.items():
                self.assertGreaterEqual(one(db, f"SELECT COUNT(*) AS n FROM tdr_{table}")["n"], n, table)
            statuses = {r["status"] for r in rows(db, "SELECT DISTINCT status FROM tdr_audits")}
            self.assertLessEqual({"planned", "in_progress", "completed", "closed", "cancelled"}, statuses)
            self.assertFalse(rows(db, "SELECT f.id FROM tdr_findings f JOIN tdr_audits a ON a.id=f.audit_id "
                                      "WHERE a.status='closed' AND f.status<>'closed'"))      # kapanan denetimde açık bulgu yok
            codes = [r["code"] for r in rows(db, "SELECT code FROM tdr_audits")]
            self.assertEqual(len(codes), len(set(codes)))
            self.assertGreater(len({c[4:8] for c in codes}), 1)                             # yıllık kodlar başlangıç yılına göre
            self.assertFalse(rows(db, "SELECT id FROM tdr_bc_incidents WHERE status<>'closed'"))   # demoda süren kriz yok
            # K-051: tedarikçi yaşam döngüsü; sona erenin açık angajmanı yok
            supplier = {r["status"] for r in rows(db, "SELECT DISTINCT status FROM tdr_suppliers")}
            self.assertLessEqual({"prospect", "active", "suspended", "offboarding", "terminated"}, supplier)
            self.assertFalse(rows(db, "SELECT e.id FROM tdr_engagements e JOIN tdr_suppliers s ON s.id=e.supplier_id "
                                      "WHERE s.status='terminated' AND e.status<>'ended'"))
            for k in rows(db, "SELECT id, last_value FROM tdr_kris"):                      # son değer son dönemle aynı
                last = rows(db, "SELECT value FROM tdr_kri_values WHERE kri_id=? ORDER BY period DESC LIMIT 1", (k["id"],))
                self.assertEqual(float(k["last_value"]), float(last[0]["value"]) if last else None)
            span = one(db, "SELECT MIN(occurred_on) AS a, MAX(occurred_on) AS b FROM tdr_loss_events")
            self.assertGreaterEqual((date.fromisoformat(str(span["b"])) - date.fromisoformat(str(span["a"]))).days, 365)
            for table in ("subject_requests", "privacy_breaches", "dpias", "access_reviews", "attestation_campaigns",
                          "rcsa_campaigns", "loss_events", "evidence_requests"):
                self.assertGreater(len(rows(db, f"SELECT DISTINCT status FROM tdr_{table}")), 2, table)
            # K-048: sonuçlanan her denetimin mühürlü raporu var, bir denetimde gerekçeli düzeltme ve 2. sürüm;
            # değerlendirmeler tamamlanmış (bir taslak ve bir düzeltme hariç); yeniden değerlendirilecek riskler
            self.assertFalse(rows(db, "SELECT id FROM tdr_audits a WHERE status IN ('completed','closed') AND NOT EXISTS "
                                      "(SELECT 1 FROM tdr_audit_report_versions v WHERE v.audit_id=a.id)"))
            self.assertEqual(len(rows(db, "SELECT id FROM tdr_audit_corrections")), 1)
            self.assertEqual(len(rows(db, "SELECT id FROM tdr_audit_report_versions WHERE version=2")), 1)
            self.assertEqual(len(rows(db, "SELECT id FROM tdr_performance_reviews WHERE status='draft'")), 1)
            self.assertEqual(len(rows(db, "SELECT id FROM tdr_performance_reviews WHERE supersedes_id IS NOT NULL "
                                          "AND status='completed'")), 1)
            applied_codes = json.loads(one(db, "SELECT changes_json FROM tdr_audit_log WHERE method='APPLY' AND "
                                               "object_type='risk_appetites'")["changes_json"])["risks"]
            flagged = [r["code"] for r in rows(db, "SELECT code FROM tdr_supplier_risks WHERE needs_reassessment=1")]
            # K-060: KRİ'si kırmızıya geçen değerlendirilmiş risk de işaretlenir ve sahiplerine bildirim gider
            red = {r["code"] for r in rows(db, "SELECT DISTINCT r.code FROM tdr_notifications n JOIN tdr_supplier_risks r "
                                               "ON r.id=n.object_id WHERE n.event='kri.red'")}
            self.assertTrue(red & set(flagged))
            self.assertEqual(len(rows(db, "SELECT id FROM tdr_audit_log WHERE method='KRI_RED' AND actor='okan.yildiz'")),
                             2)                                  # demo bölümü volume_conflict_fixes
            # K-066 (RSK-AN-20): başarısız kontrol testi, yeni kayıp olayı ve öz değerlendirme sapması nedeniyle işaretlenir
            events = {r["code"] for r in rows(db, "SELECT code FROM tdr_supplier_risks WHERE needs_reassessment=1 AND "
                                                  "(reassessment_reason LIKE 'Bağlı kontrol%' OR reassessment_reason LIKE "
                                                  "'Riske bağlı yeni%' OR reassessment_reason LIKE 'Öz değerlendirme%')")}
            self.assertTrue(events)
            self.assertEqual(len([c for c in flagged if c not in applied_codes and c not in red and c not in events]), 2)
            self.assertTrue([c for c in flagged if c in applied_codes])   # K-053: eşiği değişip henüz değerlendirilmeyen
            self.assertFalse(rows(db, "SELECT id FROM tdr_control_tasks WHERE status='completed' AND submitted_at IS NULL"))
            # K-061: resmî tatil listesi, pasif saklama kuralı (gösterge) ve sözleşmesiz kritik BİA tedarikçisi
            from tedarik.modules.regulation import Context, ind_retention
            self.assertIn("2026-10-29", json.loads(one(db, "SELECT value_json FROM tdr_policies "
                                                         "WHERE code='privacy.holidays'")["value_json"]))
            self.assertIn("Tabloya bağlı saklama ve imha kuralı pasif", [i["detail"] for i in ind_retention(Context(db))[1]])
            # K-049: zamanlanmış işlerin geçmişi; bir hata, sunucu dışı kopya yapılandırılmamış (atlandı)
            jobs = {r["job"] for r in rows(db, "SELECT DISTINCT job FROM tdr_job_runs")}
            self.assertLessEqual({"backup", "backup.offsite", "cmdb.sync", "grc.run", "notify.digest", "notify.deliver"}, jobs)
            self.assertEqual(len(rows(db, "SELECT id FROM tdr_job_runs WHERE status='failed'")), 1)
            self.assertFalse(rows(db, "SELECT id FROM tdr_job_runs WHERE finished_at < started_at"))
            # K-052: SLA düzeltmeleri (MCP kendi ölçümünü, kişi içe aktarılanı ve bir MCP ölçümünü), şablon yaşam döngüsü,
            # kendiliğinden kapanış ve ara sonuçla açılan risk
            fixes = rows(db, "SELECT c.*, m.source AS now_source, m.met, m.actual_value FROM tdr_sla_measurement_corrections c "
                             "JOIN tdr_sla_measurements m ON m.id=c.measurement_id")
            self.assertEqual(sorted((f["old_source"], f["source"]) for f in fixes),
                             [("import", "manual")] * 2 + [("mcp", "manual")] + [("mcp", "mcp")] * 3)
            for f in fixes:
                self.assertEqual((f["now_source"], f["met"], f["actual_value"]), (f["source"], f["new_met"], f["new_value"]))
                self.assertGreaterEqual(len(f["reason"]), 20)
            self.assertEqual(len(rows(db, "SELECT id FROM tdr_audit_log WHERE method='CORRECT' "
                                          "AND object_type='sla_measurements'")), 6)
            retired = one(db, "SELECT id, code FROM tdr_survey_templates WHERE status='retired'")
            self.assertTrue(one(db, "SELECT id FROM tdr_survey_templates WHERE code=? AND version=2 AND status='published'",
                                (retired["code"],)))
            on_retired = {r["status"] for r in rows(db, "SELECT status FROM tdr_survey_campaigns WHERE template_id=?",
                                                    (retired["id"],))}
            self.assertLessEqual({"open", "draft", "closed"}, on_retired)   # açık sürer, taslak bekler, geçmiş korunur
            self.assertFalse(rows(db, "SELECT id FROM tdr_survey_campaigns WHERE status='open' AND closes_on < ?",
                                  (date.today().isoformat(),)))
            auto = rows(db, "SELECT object_id FROM tdr_audit_log WHERE method='CLOSE' AND object_type='survey_campaigns' "
                            "AND actor='system'")
            self.assertEqual(len(auto), 1)
            self.assertTrue(one(db, "SELECT id FROM tdr_notifications WHERE event='survey.closed' AND link=?",
                                (f"#/surveys/{auto[0]['object_id']}",)))
            interim = rows(db, "SELECT appetite, owner FROM tdr_supplier_risks WHERE description LIKE ?",
                           ("%Ara sonuç: kampanya açıkken%",))
            self.assertEqual([(r["owner"], r["appetite"]) for r in interim], [("ayse.yilmaz", interim[0]["appetite"])])
            # K-053: iştah beyanı uygulandı (bilinçli farklı eşikler listede kalır), kontrole dayanan önlemler, katkı
            # üst sınırı, grup geneli dönem, dövizli kayıp, kalem başına tek bulgu, birim kullanıcısının veri varlığı riski
            security = one(db, "SELECT * FROM tdr_risk_appetites WHERE category='security'")
            self.assertEqual(security["appetite"], 6)
            applied = json.loads(one(db, "SELECT changes_json FROM tdr_audit_log WHERE method='APPLY' "
                                         "AND object_type='risk_appetites'")["changes_json"])["risks"]
            self.assertTrue(applied)
            self.assertEqual({r["appetite"] for r in rows(db, "SELECT appetite FROM tdr_supplier_risks WHERE code IN (%s)"
                                                          % ",".join("?" * len(applied)), applied)}, {6})
            self.assertEqual(len(rows(db, "SELECT id FROM tdr_notifications WHERE event='risk.appetite_applied'")),
                             len(applied))
            self.assertTrue(rows(db, "SELECT id FROM tdr_supplier_risks WHERE category='security' AND appetite<>6 "
                                     "AND status IN ('open','in_treatment')"))
            today = rows(db, "SELECT mitigation_pct, snapshot, cycle_id, risk_id FROM tdr_risk_assessments "
                             "WHERE assessor='ayse.yilmaz' AND assessed_at >= ?", (date.today().isoformat(),))
            credits = [m for a in today for m in json.loads(a["snapshot"])["mitigations"]]
            self.assertTrue(any(m.get("excluded") and m.get("control_ref") for m in credits))
            self.assertTrue(any(m.get("control_id") and not m.get("excluded") for m in credits))
            self.assertEqual(max(a["mitigation_pct"] for a in today), 80.0)
            group = one(db, "SELECT id FROM tdr_risk_cycles WHERE company_id IS NULL AND status='open'")
            own = {r["id"] for r in rows(db, "SELECT id FROM tdr_risk_cycles WHERE company_id IS NOT NULL")}
            self.assertTrue(any(a["cycle_id"] == group["id"] for a in today))
            self.assertTrue(any(a["cycle_id"] in own for a in today))
            fx = rows(db, "SELECT * FROM tdr_loss_events WHERE currency<>'TRY'")
            self.assertGreaterEqual(len({x["currency"] for x in fx}), 3)
            for x in fx:
                self.assertAlmostEqual(x["net_loss_try"], round(x["net_loss"] * x["fx_rate"], 2), places=2)
            linked = rows(db, "SELECT i.finding_id, f.source FROM tdr_rcsa_items i JOIN tdr_findings f ON f.id=i.finding_id")
            self.assertEqual(len(linked), 3)
            self.assertEqual({x["source"] for x in linked}, {"self_assessment"})
            raised = rows(db, """SELECT l.actor FROM tdr_risk_data_tables m JOIN tdr_audit_log l ON l.object_id=CAST(m.risk_id AS TEXT)
                AND l.object_type='supplier_risks' AND l.method='CREATE' JOIN users u ON u.username=l.actor
                JOIN tdr_user_roles g ON g.user_id=u.id WHERE g.role='UNIT_USER'""")
            self.assertGreaterEqual(len(raised), 1)
        quant = self.ok("GET", "/risks/quant-summary")                # K-053: kapsam ve ortak neden grubu
        self.assertGreaterEqual(quant["portfolio"]["common_cause"]["groups"], 1)
        self.assertEqual(quant["coverage"]["included"], quant["coverage"]["quantified"])
        self.assertGreaterEqual(quant["portfolio"]["common_cause"]["p95"], quant["portfolio"]["p95"] * 0.9)
        state = {j["job"]: j["state"] for j in self.ok("GET", "/jobs/status")["jobs"]}
        self.assertEqual((state["notify.deliver"], state["backup.offsite"]), ("ok", "skipped"))
        retired_campaign = next(k for k in self.ok("GET", "/survey_campaigns?status=open")
                                if k["name"].startswith("Bulut hizmet"))
        warnings = self.ok("GET", f"/survey_campaigns/{retired_campaign['id']}/context")["warnings"]
        self.assertTrue(any("kullanımdan kaldırıldı" in w for w in warnings), warnings)
        draft = next(k for k in self.ok("GET", "/survey_campaigns?status=draft") if k["name"].startswith("Lojistik"))
        self.assertEqual(self.call("POST", f"/survey_campaigns/{draft['id']}/open", {})[0], 409)
        ongoing = next(k for k in self.ok("GET", "/survey_campaigns?status=open") if "ara değerlendirmesi" in k["name"])
        result = self.ok("GET", f"/survey_campaigns/{ongoing['id']}/results")
        self.assertTrue(result["interim"])
        self.assertGreaterEqual(result["signal_short_targets"], 1)
        self.assertTrue(all(s["responses"] >= 3 for s in result["risk_signals"]))
        self.assertTrue(self.ok("GET", "/rcsa_campaigns"))
        self.assertTrue(self.ok("GET", "/audits"))
        # K-055: test edilmeme gerekçesi, dondurulmuş kabul sürümü, sonuçlanan denetimde açık talep yok, kapanış geçmişi,
        # DÖF'ü sahibi (başka birimdeki birim kullanıcısı, Görüntüleyici) ilerletir
        follow = next(a for a in self.ok("GET", "/audits?limit=500") if a["name"].startswith("Süreklilik ve güvenlik olayı kontrolleri takip"))
        self.assertEqual(follow["status"], "completed")
        report = self.ok("GET", f"/audits/{follow['id']}/report")
        self.assertGreaterEqual(report["summary"]["untested"], 1)
        self.assertGreaterEqual(len(report["audit"]["untested_reason"]), 20)
        with self.db() as db:
            from tedarik.db import one, rows
            reqs = rows(db, "SELECT r.status, r.accepted_version, r.review_note, e.current_version FROM tdr_evidence_requests r "
                            "LEFT JOIN tdr_evidence e ON e.id=r.evidence_id WHERE r.audit_id=?", (follow["id"],))
            self.assertTrue(any(r["status"] == "accepted" and r["accepted_version"] == 1 and r["current_version"] == 2
                                for r in reqs))
            self.assertEqual(sum(r["status"] == "cancelled" and "kendiliğinden iptal" in r["review_note"] for r in reqs), 2)
            self.assertEqual(one(db, """SELECT COUNT(*) AS n FROM tdr_evidence_requests r JOIN tdr_audits a ON a.id=r.audit_id
                WHERE a.status IN ('completed','closed','cancelled') AND r.status IN ('requested','rejected','submitted')""")["n"], 0)
            history = rows(db, "SELECT h.from_status, h.to_status FROM tdr_finding_history h JOIN tdr_findings f "
                               "ON f.id=h.finding_id WHERE f.audit_id=? ORDER BY h.id", (follow["id"],))
            self.assertEqual([(h["from_status"], h["to_status"]) for h in history],
                             [("open", "closed"), ("closed", "in_progress"), ("open", "accepted")])
            moved = rows(db, """SELECT DISTINCT l.actor, g.role FROM tdr_audit_log l JOIN users u ON u.username=l.actor
                JOIN tdr_user_roles g ON g.user_id=u.id WHERE l.object_type='grc_actions' AND l.changes_json LIKE '%as_owner": true%'""")
            self.assertLessEqual({"VIEWER", "UNIT_USER"}, {m["role"] for m in moved})
            # K-056: gözden geçirme işlemi, kalkmış plan, plan bazında gerçek olay tatbikatı, lider kullanıcı adı, el kitabı
            reviewed = rows(db, "SELECT object_type, actor FROM tdr_audit_log WHERE method='REVIEW' AND object_type IN "
                                "('bias','bc_plans')")
            self.assertGreaterEqual(sum(r["object_type"] == "bias" for r in reviewed), 3)
            self.assertGreaterEqual(sum(r["object_type"] == "bc_plans" for r in reviewed), 1)
            self.assertEqual(one(db, "SELECT COUNT(*) AS n FROM tdr_bc_incident_plans m JOIN tdr_bc_incidents k "
                                     "ON k.id=m.incident_id WHERE k.status='closed' AND m.exercise_id IS NULL")["n"], 0)
            self.assertEqual(one(db, "SELECT COUNT(*) AS n FROM tdr_bc_incidents WHERE commander NOT IN "
                                     "(SELECT username FROM users)")["n"], 0)
            fire = one(db, "SELECT id, commander FROM tdr_bc_incidents WHERE title LIKE 'Ana yerleşkede yangın%'")
            self.assertEqual(fire["commander"], "zeynep.demir")
            self.assertTrue(one(db, "SELECT id FROM tdr_audit_log WHERE method='EXPORT' AND object_type='bc_plans' "
                                    "AND object_id IS NULL"))
        crisis = self.ok("GET", f"/bc_incidents/{fire['id']}/context")
        self.assertEqual(sorted(p["exercise_outcome"] for p in crisis["plans"]), ["partially_successful", "successful"])
        self.assertEqual(crisis["progress"]["recovery_minutes"], 95)
        retired = next(p for p in self.ok("GET", "/bc_plans?status=retired") if p["title"].startswith("Eski Veri Merkezi"))
        self.assertEqual(self.call("PATCH", f"/bc_plans/{retired['id']}", {"document_id": None})[0], 409)
        overview = self.ok("GET", "/bcm/overview")
        self.assertGreaterEqual(overview["bia_review_overdue"], 1)
        self.assertFalse(overview["offline_copy"]["stale"])
        # K-057: yeniden etkinleştirilen bağ, yöneticinin başlattığı revizyon, saklama süresi 0, MCP kaldırma bilgisi
        flow = next(f for f in self.ok("GET", "/process_flows?limit=500") if f["name"] == "Aylık kapasite raporu")
        self.assertEqual(flow["active"], 1)
        revised = next(d for d in self.ok("GET", "/documents?limit=500") if d["title"] == "Kullanıcı Erişim Yönetimi Prosedürü")
        self.assertEqual((revised["status"], revised["prepared_by"], revised["revision_reason"]),
                         ("draft", "ayse.yilmaz", "regulation_change"))
        temp = next(d for d in self.ok("GET", "/documents?limit=500") if d["title"].startswith("Yıl Sonu Kampanyası"))
        self.assertEqual((temp["status"], temp["retention_years"]), ("archived", 0))
        self.assertEqual(str(temp["retain_until"])[:10], str(temp["archived_at"])[:10])
        cis = {c["name"]: c for c in self.ok("GET", "/cmdb_cis?limit=1000") if c["name"].startswith("srv-gecis")}
        self.assertEqual({k: v["stale"] for k, v in cis.items()}, {"srv-gecis-01": 1, "srv-gecis-02": 0})
        with self.db() as db:
            from tedarik.db import one
            self.assertTrue(one(db, "SELECT id FROM tdr_notifications WHERE event='document.review' AND username='okan.yildiz' "
                                    "AND subject LIKE ?", ("%yeni revizyon başlatıldı%",)))
            self.assertTrue(one(db, "SELECT id FROM tdr_cmdb_sync_runs WHERE mode='push' AND stale_marked=1"))
        # K-058: seviye değişikliği dört gözle (red, onay, bekleyen), derin veri alanından sahip, onaylı toplu kaldırma,
        # örneklemeli kalite sonucu
        levels = {x["name"]: x for x in self.ok("GET", "/datagov/definitions")["levels"]}
        self.assertEqual((levels["Orta"]["dq_required"], levels["Orta"]["review_months"]), (1, 18))
        self.assertNotEqual(levels["Düşük"]["review_months"], 60)
        pending = levels["Yüksek"]["pending"]
        self.assertEqual(([c["field"] for c in pending["changes"]], pending["by"], pending["can_decide"]),
                         (["cde"], "ayse.yilmaz", True))
        self.assertEqual(levels["Yüksek"]["cde"], 0)
        self.assertIn(levels["Yüksek"]["id"], [x["id"] for x in self.ok("GET", "/my-work")["levels_to_approve"]])
        bank = next(s for s in self.ok("GET", "/data_sources?limit=500") if s["name"] == "Banka Mutabakat Uygulaması")
        tables = self.ok("GET", f"/datagov/tables?source_id={bank['id']}")["items"]
        self.assertEqual(sorted(t["name"] for t in tables), ["acik_kalem", "defter_kaydi", "ekstre_satir"])
        self.assertEqual(len(self.ok("GET", f"/datagov/tables?source_id={bank['id']}&filter=removed")["items"]), 3)
        self.assertEqual(self.ok("GET", f"/datagov/tables?source_id={bank['id']}&filter=unowned")["items"], [])
        eff = self.ok("GET", f"/data_tables/{tables[0]['id']}/context")["effective"]
        self.assertEqual((eff["owner_from"], eff["domain"]["name"]), ("domain", "Banka Mutabakatı"))
        with self.db() as db:
            from tedarik.db import one
            entry = one(db, "SELECT changes_json FROM tdr_audit_log WHERE method='IMPORT' AND object_type='data_sources' "
                            "AND object_id=? ORDER BY id DESC", (str(bank["id"]),))
            self.assertEqual(json.loads(entry["changes_json"])["removal_confirmed"]["tables"]["removed"], 3)
            sampled = one(db, "SELECT message, population FROM tdr_dq_results WHERE sampled=1")
            self.assertIn("örnekleme: 20.000 /", sampled["message"])
            self.assertGreater(sampled["population"], 20000)
            self.assertEqual(one(db, "SELECT COUNT(*) AS n FROM tdr_audit_log WHERE object_type='data_criticality_levels' "
                                     "AND method IN ('PROPOSE','REJECT_CHANGE','APPROVE_CHANGE')")["n"], 5)
        # K-059: "İşleme yapılmamalı" VKED, yapılamayan imhada bulgu ve DÖF, çelişen ve eskimiş değerlendirme, yasaklı ve
        # yeniden sınıflandırma bekleyen yapay zekâ sistemleri, gerekçeli özel nitelikli ret
        acts = {a["name"]: a for a in self.ok("GET", "/processing_activities?limit=500")}
        voice, field = acts["Çağrı merkezi ses analitiği ve duygu skoru"], acts["Saha ekiplerinde sürekli konum takibi"]
        gaps = {g["key"] for g in self.ok("GET", f"/processing_activities/{voice['id']}/context")["gaps"]}
        self.assertEqual(voice["status"], "active")
        self.assertIn("dpia_do_not_proceed", gaps)
        self.assertIn("etkinleştirilemez", self.call("PATCH", f"/processing_activities/{field['id']}", {"status": "active"})[1]["error"])
        run = next(r for r in self.ok("GET", "/disposal_runs?limit=100") if r["title"].startswith("Ek imha"))
        items = self.ok("GET", f"/disposal_runs/{run['id']}/context")["items"]
        failed = [i for i in items if i["outcome"] == "failed"]
        self.assertEqual((run["status"], len(failed), bool(failed[0]["action_id"]), failed[0]["action_code"][:4]),
                         ("completed", 1, True, "DOF-"))
        finding = self.ok("GET", f"/findings/{self.ok('GET', '/grc_actions/' + str(failed[0]['action_id']))['finding_id']}")
        self.assertEqual((finding["source"], finding["severity"]), ("self_assessment", "high"))
        kvkk = self.ok("GET", "/datagov/regulation?code=KVKK")
        self.assertGreaterEqual(kvkk["reassess"], 2)
        md13 = next(a for a in kvkk["articles"] if a["code"] == "md. 13")
        self.assertTrue(any("aydan eski" in x for x in md13["reassess"]))
        self.assertEqual(len(self.ok("GET", f"/datagov/regulation/clauses/{md13['id']}/history")), 2)
        self.assertTrue(any(a["assessment"] and a["assessment"]["status"] == "compliant" and a["status"] == "non_compliant"
                            for a in kvkk["articles"]))
        ai = {s["name"]: s for s in self.ok("GET", "/ai_systems?limit=200")}
        banned = ai["Toplantı kayıtlarında çalışan duygu analizi"]
        self.assertEqual(banned["risk_class"], "prohibited")
        self.assertEqual(self.call("PATCH", f"/ai_systems/{banned['id']}", {"lifecycle": "pilot"})[0], 400)
        voice_ai = self.ok("GET", f"/ai_systems/{ai['Çağrı merkezi duygu skoru (ses analitiği)']['id']}/context")
        self.assertIn("dpia_do_not_proceed", {g["key"] for g in voice_ai["gaps"]})
        self.assertIn("amaç değişti", ai["Tedarikçi faturası okuma ve hesap sınıflandırma"]["reclassify_reason"])
        with self.db() as db:
            from tedarik.db import one
            self.assertTrue(one(db, "SELECT id FROM tdr_pii_suggestions WHERE status='rejected' AND decision_note LIKE ?",
                                ("%iş kodu tutuyor%",)))
            self.assertTrue(one(db, "SELECT id FROM tdr_notifications WHERE event='dpia.do_not_proceed' AND username='zeynep.demir'"))

    def test_eski_demoya_bolum_eklenir(self):
        from unittest import mock
        older = tuple(x for x in demo.SECTIONS if x[0] not in ("cmdb", "continuity", "audit_scope", "audit_archive"))
        old_users = [u for u in demo.USERS if u[2] != "COMPLIANCE"]
        with mock.patch.object(demo, "SECTIONS", older), mock.patch.object(demo, "USERS", old_users):
            demo.seed(self.app)                                     # önceki sürüm: CMDB, süreklilik ve Uyum Sorumlusu yok
        self.assertEqual(self.ok("GET", "/bias"), [])
        added = demo.seed(self.app)
        self.assertEqual(added["added"], ["cmdb", "continuity", "audit_scope", "audit_archive"])
        self.assertEqual([(u[0], u[2]) for u in added["users"]], [("nur.celik", "COMPLIANCE")])   # yeni kullanıcı eklenir
        self.assertTrue(added["users"][0][3])                       # geçici parola yalnızca yeni kullanıcı için döner
        self.assertTrue(any(a["processes"] for a in (self.ok("GET", f"/audits/{x['id']}/context") for x in self.ok("GET", "/audits"))))
        self.assertIsNone(demo.seed(self.app))
        self.assertTrue(self.ok("GET", "/bias"))

    def test_eski_demoya_hacim_bolumleri_eklenir(self):
        from unittest import mock
        from tedarik.demo_volume import VOLUME_SECTIONS
        volume = [x[0] for x in VOLUME_SECTIONS]
        older = tuple(x for x in demo.SECTIONS if x[0] not in volume)
        with mock.patch.object(demo, "SECTIONS", older):            # hacim bölümleri gelmeden önce kurulmuş demo
            demo.seed(self.app)
        before = {r["code"] for r in self.ok("GET", "/audits")}
        self.assertEqual(demo.seed(self.app), {"added": volume, "users": []})
        after = {r["code"]: r for r in self.ok("GET", "/audits")}
        self.assertLessEqual(before, set(after))                     # eski kayıtlar yerinde, kodlar çakışmaz
        self.assertGreaterEqual(len(after) - len(before), 10)
        self.assertIsNone(demo.seed(self.app))                      # ikinci kez yükleme bir şey eklemez
        with self.db() as db:
            from tedarik.db import one
            marks = [one(db, "SELECT COUNT(*) AS n FROM tdr_audit_log WHERE actor='demo-seed' AND object_type='demo-section' "
                             "AND object_id=?", (name,))["n"] for name in volume]
        self.assertEqual(marks, [1] * len(volume))                  # her bölüm bir kez işaretlenir

    def test_eski_surum_birim_kodlariyla_bolum_eklenir(self):
        """Önceki sürümle yüklenmiş demoda birim kodları farklıdır (K-017); bölümler kişinin birimini kodla değil
        hesabın birim atamasından okur (test sunucusundaki kurulum hatası, 2026-12-09)."""
        from unittest import mock
        older = tuple(x for x in demo.SECTIONS if x[0] != "volume_risk_governance")
        with mock.patch.object(demo, "SECTIONS", older):
            demo.seed(self.app)
        from tedarik.db import one
        with self.db() as db:
            db.execute("UPDATE tdr_org_units SET code = 'ESKI-' || code")
            # bölümün seçeceği faaliyet: sahibi riskin birimindeki Birim Kullanıcısı (sunucudaki durum)
            action = one(db, """SELECT a.id, a.risk_id FROM tdr_risk_actions a JOIN tdr_supplier_risks r ON r.id=a.risk_id
                WHERE a.status='in_progress' AND r.status IN ('open','in_treatment') ORDER BY a.due_date, a.id LIMIT 1""")
            unit = one(db, "SELECT u.org_unit_id FROM tdr_user_units u JOIN users x ON x.id=u.user_id "
                           "WHERE x.username='mehmet.kaya'")["org_unit_id"]
            db.execute("UPDATE tdr_risk_actions SET owner='mehmet.kaya', due_date='2000-01-01' WHERE id=?", (action["id"],))
            db.execute("UPDATE tdr_supplier_risks SET org_unit_id=?, owner='ayse.yilmaz' WHERE id=?",
                       (unit, action["risk_id"]))
        self.assertEqual(demo.seed(self.app), {"added": ["volume_risk_governance"], "users": []})
        with self.db() as db:
            row = one(db, "SELECT status FROM tdr_risk_actions WHERE id=?", (action["id"],))
            by = one(db, "SELECT actor FROM tdr_audit_log WHERE object_type='risk_actions' AND object_id=? "
                         "AND method='UPDATE' ORDER BY id DESC LIMIT 1", (str(action["id"]),))
        self.assertEqual(row["status"], "validation")
        self.assertEqual(by["actor"], "mehmet.kaya")              # sahibi kendi biriminde kaydeder, yedek yola düşmez

    def test_demo_disi_veriye_yuklenmez(self):
        self.base_data()
        with self.assertRaises(SystemExit):
            demo.seed(self.app)


if __name__ == "__main__":
    unittest.main()
