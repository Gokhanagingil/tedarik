"""K-075: kurumun karar vereceği üç görünürlük ve taksonomi noktası. Veriler sentetiktir.

- RSK-AN-07: risk kategorileri `risk.categories` politikasından (sıralı liste, ad, etkin/pasif); yerleşik ve bir kez
  kaydedilmiş kod çıkarılamaz; pasif kategori yeni kayıtta ve değişiklikte seçilemez; ad her ekranda politikadan gelir.
- RSK-AN-56: `risk.confidential_companies` şirketlerinin riskleri ve alt kayıtları yalnızca Yönetici, Tedarikçi
  Yöneticisi, risk sahibi ve riskin biriminin kullanıcılarına görünür; görmeyen kişi riskin varlığını öğrenmez.
- PLT-AN-10: `unit_scope.descendants` açıkken Birim Kullanıcısı alt birimlerin kayıtlarını da yazar; döngüye dayanıklı.
"""
import base64
import json

from test_bolum04_riskler import RiskTabani, day
from test_tedarik import KEY

from tedarik import crud
from tedarik.auth import Principal
from tedarik.labels import CHOICES
from tedarik.modules import risks as R


def b64(text):
    return base64.b64encode(text.encode("utf-8")).decode()


ESG = {"code": "esg", "label": "Sürdürülebilirlik (ESG)", "active": True}


class Taban(RiskTabani):
    def categories(self):
        row = next(p for p in self.ok("GET", "/policies?limit=500") if p["code"] == "risk.categories")
        return json.loads(row["value_json"])

    def options(self, res="supplier_risks", field="category", app=None):
        meta = self.ok("GET", "/metadata", **({"app": app} if app else {}))
        return next(f for f in meta["resources"][res]["fields"] if f["name"] == field)["options"]

    def with_changes(self, **changes):
        """Varsayılan listenin kopyası; changes: kod -> {label/active} ya da None (çıkar)."""
        out = []
        for item in self.categories():
            if item["code"] in changes and changes[item["code"]] is None:
                continue
            out.append({**item, **changes.get(item["code"], {})})
        return out


class Taksonomi(Taban):
    def test_varsayilan_bugunku_liste(self):                             # RSK-AN-07
        value = self.categories()
        self.assertEqual([i["code"] for i in value], list(R.CATEGORIES))
        self.assertEqual([i["label"] for i in value], [CHOICES["category"][c] for c in R.CATEGORIES])
        self.assertTrue(all(i["active"] for i in value))
        options = self.options()
        self.assertEqual([o["value"] for o in options], list(R.CATEGORIES))
        self.assertTrue(all("active" not in o for o in options))         # bugünkü meta veri biçimi değişmez
        self.assertEqual([o["value"] for o in self.options("survey_questions", "risk_category")],
                         [c for c in R.CATEGORIES if c in ("continuity", "security", "compliance", "financial", "concentration",
                                                           "performance", "privacy", "reputation", "exit")])

    def test_dogrulayici(self):                                          # RSK-AN-07
        base = self.categories()
        bad = [base[1:],                                                             # yerleşik kod çıkarılamaz
               base + [dict(base[0])],                                               # tekrarlanan kod
               base + [{"code": "Kötü Kod", "label": "Kötü", "active": True}],       # güvenli olmayan kod
               base + [{"code": "x1", "label": "X", "active": True}],                # ad 2–60 karakter
               base + [{"code": "x2", "label": base[0]["label"], "active": True}],   # tekrarlanan ad
               base + [{"code": "x3", "label": "Fazla alan", "active": True, "renk": "kırmızı"}],
               [{**i, "active": False} for i in base],                               # en az biri etkin
               base + [{"code": "x4", "label": "Mantıksal", "active": "evet"}], "strategic", []]
        for value in bad:
            self.assertEqual(self.policy("risk.categories", value)[0], 400, value)
        self.assertEqual(self.policy("risk.categories", self.with_changes(strategic={"label": "Strateji ve yönetişim"})
                                     + [ESG])[0], 200)
        self.assertEqual(self.categories()[0]["label"], "Strateji ve yönetişim")
        status, reply = self.call("PATCH", f"/policies/{self.policy_id()}", {
            "change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps(base)})
        self.assertEqual(status, 400)                                    # kaydedilmiş kod çıkarılamaz, pasif yapılır
        self.assertIn("esg", reply["error"])
        self.assertEqual(self.policy("risk.categories", base + [{**ESG, "active": False}])[0], 200)

    def policy_id(self):
        return next(p for p in self.ok("GET", "/policies?limit=500") if p["code"] == "risk.categories")["id"]

    def test_kayitta_kullanilan_kod_cikarilamaz(self):                   # RSK-AN-07
        with self.db() as db:                     # eski veri: politikada olmayan kodla açılmış risk
            db.execute("UPDATE tdr_policies SET value_json=? WHERE code='risk.categories'",
                       (json.dumps(self.categories() + [ESG]),))
        self.risk(category="esg")
        with self.db() as db:
            db.execute("UPDATE tdr_policies SET value_json=? WHERE code='risk.categories'",
                       (json.dumps(R.default_categories()),))
        status, reply = self.policy("risk.categories", R.default_categories())
        self.assertEqual(status, 400)
        self.assertIn("esg", reply["error"])

    def test_ozel_ve_pasif_kategori(self):                               # RSK-AN-07
        self.assertEqual(self.policy("risk.categories", self.categories() + [ESG])[0], 200)
        esg = self.risk(category="esg", title="Karbon raporlaması eksik")
        legal = self.risk(category="legal", title="Sözleşme maddesi eksik")
        self.assertEqual(self.ok("GET", f"/supplier_risks/{esg}/context")["category_label"], "Sürdürülebilirlik (ESG)")
        scenario = self.ok("POST", "/risk_catalog", {"title": "ESG senaryosu", "category": "esg", "cause": "Veri yok",
                                                     "risk_event": "rapor gecikir", "consequence": "itibar kaybı"})["id"]
        statement = self.ok("POST", "/risk_appetites", {"category": "esg", "appetite": 6, "tolerance": 10,
                                                        "statement": "ESG'de düşük iştah"})["id"]
        self.approve_appetite(statement)
        self.assertEqual(self.policy("risk.categories", self.with_changes(legal={"active": False}, esg={"active": False}))[0],
                         200)
        options = {o["value"]: o for o in self.options()}
        self.assertEqual((options["esg"]["active"], options["legal"]["active"], "active" in options["security"]),
                         (False, False, False))
        status, reply = self.call("POST", "/supplier_risks", {"title": "Yeni", "category": "legal", "owner": "okan",
                                                              "entity_name": "Hukuk", "likelihood": 2, "impact": 2})
        self.assertEqual(status, 400)
        self.assertIn("pasif", reply["error"])
        self.assertEqual(self.call("POST", "/risk_catalog", {"title": "Yeni senaryo", "category": "esg", "cause": "a",
                                                             "risk_event": "b", "consequence": "c"})[0], 400)
        self.assertEqual(self.call("PATCH", f"/supplier_risks/{self.risk()}", {"category": "esg"})[0], 400)
        # kayıtlı değer korunur; başka alanı değişen kayıt kategorisini kaybetmez
        self.assertEqual(self.ok("PATCH", f"/supplier_risks/{esg}", {"title": "Karbon raporu gecikiyor"})["category"], "esg")
        self.assertEqual(self.ok("PATCH", f"/supplier_risks/{legal}", {"category": "legal", "likelihood": 3})["category"],
                         "legal")
        self.ok("PATCH", f"/risk_catalog/{scenario}", {"title": "ESG senaryosu (güncel)"})
        self.assertEqual([r["id"] for r in self.ok("GET", "/supplier_risks?category=esg")], [esg])
        # modülün kendiliğinden açtığı risk (istisna, CMDB, anket ...) pasif yerleşik kodla da açılır
        with self.db() as db:
            auto = crud.insert(db, R.RISKS, {"title": "İstisna riski", "category": "legal", "owner": "okan",
                                             "entity_name": "Politika", "likelihood": 2, "impact": 2,
                                             "origin_ref": "exception:99"}, Principal("dev", "ADMIN", "dev"))
            with self.assertRaises(crud.Invalid):
                crud.insert(db, R.RISKS, {"title": "Elle açılan", "category": "legal", "owner": "okan",
                                          "entity_name": "Politika", "likelihood": 2, "impact": 2,
                                          "origin_ref": "bia:BIA-1"}, Principal("dev", "ADMIN", "dev"))
        self.assertEqual(self.ok("GET", f"/supplier_risks/{auto}")["category"], "legal")

    def test_ad_her_yerde_politikadan(self):                             # RSK-AN-07
        self.assertEqual(self.policy("risk.categories", self.with_changes(security={"label": "Siber güvenlik"}))[0], 200)
        self.assertEqual({o["value"]: o["label"] for o in self.options()}["security"], "Siber güvenlik")
        self.assertEqual({o["value"]: o["label"] for o in self.options("risk_appetites")}["security"], "Siber güvenlik")
        risk = self.risk()
        self.assertEqual(self.ok("GET", f"/supplier_risks/{risk}/context")["category_label"], "Siber güvenlik")
        report = self.ok("GET", "/risks/report")
        self.assertEqual(report["categories"]["security"], "Siber güvenlik")
        statement = self.ok("POST", "/risk_appetites", {"category": "security", "appetite": 6, "tolerance": 10,
                                                        "statement": "Düşük iştah", "review_date": day(10)})["id"]
        second = self.make(role="ADMIN", user="ikinci.yonetici")
        work = self.ok("GET", "/my-work", app=second)["appetites_to_approve"]
        self.assertEqual([(a["id"], a["title"]) for a in work], [(statement, "Siber güvenlik")])
        self.approve_appetite(statement)
        events = self.ok("GET", f"/calendar?from={day(0)}&to={day(20)}&types=appetite_review")["events"]
        self.assertEqual([e["title"] for e in events], ["İştah beyanı: Siber güvenlik (sürüm 1)"])
        with self.db() as db:
            db.execute("UPDATE tdr_risk_appetites SET review_date=? WHERE id=?", (day(-1), statement))
        check = next(x for x in self.ok("GET", "/health-check")["checks"] if x["key"] == "appetite_review_overdue")
        self.assertEqual([i["title"] for i in check["items"]], ["Siber güvenlik"])
        # dışa aktarım adı, içe aktarım ad veya kodu kabul eder
        status, reply = self.call("GET", "/export/supplier_risks")
        self.assertEqual(status, 200)
        self.assertIn("Siber güvenlik", str(reply.content))
        result = self.ok("POST", "/import/supplier_risks", {"filename": "veri.csv", "content_base64": b64(
            "title;category;owner;likelihood;impact;entity_name\r\nAdla aktarılan;Siber güvenlik;okan;2;2;Altyapı\r\n"
            "Kodla aktarılan;security;okan;2;2;Altyapı\r\nBilinmeyen;Uzay;okan;2;2;Altyapı\r\n")})
        self.assertEqual((result["create"], result["error"]), (2, 1))
        self.assertEqual({r["category"] for r in self.ok("GET", "/supplier_risks?q=aktarılan")}, {"security"})

    def test_anket_sorusu_ozel_kategori(self):                           # RSK-AN-07
        self.assertEqual(self.policy("risk.categories", self.categories() + [ESG])[0], 200)
        values = [o["value"] for o in self.options("survey_questions", "risk_category")]
        self.assertIn("esg", values)
        self.assertNotIn("strategic", values)                            # anketle ölçülmeyen yerleşik kategori


class GizliMusteriRiski(Taban):
    def setUp(self):
        super().setUp()
        made = self.ok("POST", "/companies", {"name": "Müşteri Banka", "kind": "customer"})["id"]
        self.customer = self.ok("GET", f"/companies/{made}")
        self.unit = self.ok("POST", "/org_units", {"name": "Kurumsal Satış"})["id"]
        self.other_unit = self.ok("POST", "/org_units", {"name": "Finans"})["id"]
        self.process = self.ok("POST", "/processes", {"name": "Müşteri hizmeti"})["id"]
        self.secret = self.risk(title="Gizli banka riski", company_id=self.customer["id"], owner="sahip",
                                org_unit_id=self.unit, process_id=self.process, review_date=day(5))
        self.public = self.risk(title="Açık yedekleme riski", process_id=self.process, review_date=day(5))
        self.action = self.ok("POST", "/risk_actions", {"risk_id": self.secret, "title": "Gizli faaliyet",
                                                        "owner": "birimdisi", "due_date": day(7)})["id"]
        self.unit_action = self.ok("POST", "/risk_actions", {"risk_id": self.secret, "title": "Birim faaliyeti",
                                                             "owner": "birimli", "due_date": day(8)})["id"]
        self.kri = self.ok("POST", "/kris", {"risk_id": self.secret, "name": "Gizli gösterge", "unit": "%",
                                             "owner": "sahip", "threshold_amber": 5, "threshold_red": 10,
                                             "frequency": "monthly"})["id"]
        self.kri_value = self.ok("POST", "/kri_values", {"kri_id": self.kri, "period": day(-3), "value": 3})["id"]
        self.loss = self.ok("POST", "/loss_events", {"title": "Gizli kayıp", "occurred_on": day(-1), "discovered_on": day(0),
                                                     "gross_loss": 1000, "recovery": 0, "risk_id": self.secret,
                                                     "company_id": self.customer["id"]})["id"]
        self.assessment = self.assess(self.secret)["id"]
        self.viewer = self.make(role="VIEWER", user="izleyici")
        self.auditor = self.make(role="AUDITOR", user="denetci")
        self.outsider = self.make(role="UNIT_USER", user="birimdisi", units=str(self.other_unit))
        self.insider = self.make(role="UNIT_USER", user="birimli", units=str(self.unit))
        self.owner = self.make(role="VIEWER", user="sahip")
        self.manager = self.make(role="SUPPLIER_MANAGER", user="yonetici")
        self.assertEqual(self.policy("risk.confidential_companies", [self.customer["code"]])[0], 200)

    def mcp(self, path):
        status, reply = self.app.dispatch("GET", "/api/tdr" + path, {"X-API-Key": KEY}, b"")
        self.assertEqual(status, 200, reply)
        return reply

    def ids(self, path, app):
        return {r["id"] for r in self.ok("GET", path, app=app)}

    def test_dogrulayici_ve_varsayilan(self):                            # RSK-AN-56
        self.assertEqual(self.policy("risk.confidential_companies", ["YOK-1"])[0], 400)
        self.assertEqual(self.policy("risk.confidential_companies", "SRK")[0], 400)
        self.assertEqual(self.policy("risk.confidential_companies", [])[0], 200)       # boş: kural kapalı
        self.assertIn(self.secret, self.ids("/supplier_risks", self.viewer))

    def test_kri_duzeltmesi_gizli_riskte_gorunmez(self):                 # RSK-AN-56 + RSK-AN-31 (K-074)
        fix = self.ok("POST", "/kri_value_corrections", {"value_id": self.kri_value, "value": 7,
                                                          "reason": "Kaynak raporda değer yanlış okunmuş"})["id"]
        for app in (self.viewer, self.auditor, self.outsider):
            self.assertEqual(self.ok("GET", "/kri_value_corrections", app=app), [])
            self.assertEqual(self.call("GET", f"/kri_value_corrections/{fix}", app=app)[0], 404)
        status, _ = self.call("POST", "/kri_value_corrections", {"value_id": self.kri_value, "value": 9,
                                                                 "reason": "Görmeyen birim kullanıcısı denemesi"}, app=self.outsider)
        self.assertIn(status, (403, 404))
        for app in (self.manager, self.owner):
            self.assertEqual({r["id"] for r in self.ok("GET", "/kri_value_corrections", app=app)}, {fix})

    def test_gormeyen_kisi_varligini_ogrenmez(self):                     # RSK-AN-56
        hidden = (self.viewer, self.auditor, self.outsider)
        for app in hidden:
            self.assertEqual(self.ids("/supplier_risks", app), {self.public})
            for path in (f"/supplier_risks/{self.secret}", f"/supplier_risks/{self.secret}/context",
                         f"/supplier_risks/{self.secret}/quant", f"/risk_actions/{self.action}", f"/kris/{self.kri}",
                         f"/kris/{self.kri}/schedule", f"/kri_values/{self.kri_value}", f"/loss_events/{self.loss}",
                         f"/risk_assessments/{self.assessment}"):
                self.assertEqual(self.call("GET", path, app=app)[0], 404, path)
            for path in ("/risk_actions", "/kris", "/kri_values", "/loss_events", "/risk_assessments", "/risk_decisions"):
                self.assertEqual(self.ok("GET", path, app=app), [], path)
            overview = self.ok("GET", "/risks/overview", app=app)
            self.assertEqual((overview["total"], overview["limited"]), (1, True))
            self.assertEqual(sum(c["count"] for c in overview["by_category"]), 1)
            report = self.ok("GET", "/risks/report", app=app)
            self.assertEqual((report["summary"]["total"], [r["code"] for r in report["top"]]),
                             (1, [self.ok("GET", f"/supplier_risks/{self.public}")["code"]]))
            self.assertEqual(self.ok("GET", "/dashboard/summary", app=app)["risks"]["open"], 1)
            self.assertEqual([r["id"] for r in self.ok("GET", "/schedule", app=app)["risks"]], [self.public])
            self.assertEqual(self.ok("GET", "/search?q=gizli", app=app)["results"], [])
            events = self.ok("GET", f"/calendar?from={day(0)}&to={day(30)}", app=app)["events"]
            self.assertFalse([e for e in events if e["resource"] in ("supplier_risks", "risk_actions", "kris")
                              and e["id"] in (self.secret, self.action, self.kri)])
            checks = {x["key"]: x for x in self.ok("GET", "/health-check", app=app)["checks"]}
            self.assertEqual(checks["risks_unassessed"]["population"], 1)
            self.assertNotIn(self.secret, [i["id"] for c in checks.values() if c["resource"] == "supplier_risks"
                                           for i in c["items"]])
            self.assertEqual(self.ok("GET", f"/processes/{self.process}/context", app=app)["risks"][0]["id"], self.public)
            mapped = next(p for p in self.ok("GET", "/processes-map", app=app)["processes"] if p["id"] == self.process)
            self.assertEqual(mapped["risks"], 1)
            model = {e["name"]: e["count"] for e in self.ok("GET", "/model", app=app)["entities"]}
            self.assertEqual(model.get("supplier_risks"), 1)
            quant = self.ok("GET", "/risks/quant-summary", app=app)["coverage"]
            self.assertEqual(quant["open_risks"], 1)
        # denetim izi: Denetçi gizli riskin ve alt kayıtlarının satırlarını görmez, Yönetici görür
        trail = lambda app: {(e["object_type"], e["object_id"]) for e in self.ok("GET", "/audit_log?limit=500", app=app)}  # noqa: E731
        hidden_rows = {("supplier_risks", str(self.secret)), ("risk_actions", str(self.action)), ("kris", str(self.kri))}
        self.assertFalse(trail(self.auditor) & hidden_rows)
        self.assertEqual(trail(self.app) & hidden_rows, hidden_rows)
        self.assertIn(("supplier_risks", str(self.public)), trail(self.auditor))
        # MCP anahtarı (makine) da görmez
        self.assertEqual({r["id"] for r in self.mcp("/supplier_risks")}, {self.public})
        self.assertEqual(self.app.dispatch("GET", f"/api/tdr/supplier_risks/{self.secret}", {"X-API-Key": KEY}, b"")[0], 404)

    def test_yetkili_kisiler_gorur(self):                                # RSK-AN-56
        for app in (self.app, self.manager, self.owner, self.insider):
            self.assertEqual(self.ids("/supplier_risks", app), {self.secret, self.public})
            self.assertEqual(self.ok("GET", f"/supplier_risks/{self.secret}/context", app=app)["id"], self.secret)
            self.assertIn(self.action, self.ids("/risk_actions", app))
            self.assertEqual(self.ok("GET", "/risks/overview", app=app)["total"], 2)
        self.assertFalse(self.ok("GET", "/risks/overview")["limited"])
        self.assertEqual(self.ok("GET", "/dashboard/summary")["risks"]["open"], 2)
        # İşlerim: birim kullanıcısı kendi birimindeki gizli riskin faaliyetini görür, birim dışındaki görmez
        self.assertEqual([a["id"] for a in self.ok("GET", "/my-work", app=self.insider)["risk_actions"]], [self.unit_action])
        self.assertEqual(self.ok("GET", "/my-work", app=self.outsider)["risk_actions"], [])
        self.assertEqual([r["id"] for r in self.ok("GET", "/my-work", app=self.owner).get("risks", [])], [self.secret])

    def test_yazma_yollari_404(self):                                    # RSK-AN-56
        for method, path, body in (
                ("PATCH", f"/supplier_risks/{self.secret}", {"title": "Değişti"}),
                ("POST", f"/supplier_risks/{self.secret}/assessments", {"rationale": "Kontrol testleri ve görüşme", "mitigations": []}),
                ("POST", f"/supplier_risks/{self.secret}/review", {"note": "Gözden geçirildi, değişiklik yok"}),
                ("POST", f"/supplier_risks/{self.secret}/quantify", {}),
                ("POST", "/risk_actions", {"risk_id": self.secret, "title": "Sızma", "owner": "birimdisi", "due_date": day(5)}),
                ("POST", "/kris", {"risk_id": self.secret, "name": "Sızma", "unit": "%", "owner": "birimdisi",
                                   "threshold_amber": 5, "threshold_red": 10, "frequency": "monthly"}),
                ("POST", "/kri_values", {"kri_id": self.kri, "period": day(-1), "value": 4}),
                ("POST", "/loss_events", {"title": "Sızma", "occurred_on": day(-1), "risk_id": self.secret, "gross_loss": 1}),
                ("PATCH", f"/risk_actions/{self.action}", {"title": "Değişti"})):
            self.assertEqual(self.call(method, path, body, app=self.outsider)[0], 404, path)
        self.assertNotEqual(self.call("PATCH", f"/supplier_risks/{self.secret}", {"title": "Birimden değişti"},
                                      app=self.insider)[0], 404)

    def test_muhurlu_rapor(self):                                        # RSK-AN-56
        whole = self.ok("POST", "/risk_reports", {"title": "Yönetim raporu", "note": ""})["id"]
        own = self.ok("POST", "/risk_reports", {"title": "Kendi şirket raporu", "note": "",
                                                "company_id": self.ok("GET", "/companies?kind=own")[0]["id"]})["id"]
        self.assertEqual(self.ids("/risk_reports", self.viewer), {own})
        self.assertEqual(self.call("GET", f"/risk_reports/{whole}", app=self.viewer)[0], 404)
        self.assertEqual(self.call("GET", f"/risk_reports/{whole}/content", app=self.viewer)[0], 404)
        self.assertEqual(self.ok("GET", f"/risk_reports/{own}/content", app=self.viewer)["report"]["summary"]["total"], 1)
        self.assertEqual(self.ids("/risk_reports", self.manager), {whole, own})

    def test_bagli_ekranlar(self):                                       # RSK-AN-56
        both = [self.secret, self.public]
        control = self.ok("POST", "/controls", {"name": "Yedek testi", "owner": "ayse"})["id"]
        self.ok("POST", f"/controls/{control}/links", {"risks": both})
        objective = self.ok("POST", "/objectives", {"name": "Veriler geri yüklenebilir"})["id"]
        self.ok("POST", f"/objectives/{objective}/risks", {"risk_ids": both})
        bia = self.ok("POST", "/bias", {"title": "Ödeme BİA", "process_id": self.process, "owner": "zeynep",
                                        "rto_hours": 2, "rpo_hours": 0.25})["id"]
        for risk in both:
            self.ok("POST", "/bia_risks", {"bia_id": bia, "risk_id": risk})
        ci = self.ok("POST", "/cmdb_cis", {"name": "odeme-db", "ci_class": "server", "environment": "production"})["id"]
        for risk in both:
            self.ok("POST", f"/supplier_risks/{risk}/cis", {"ci_ids": [ci]})
        campaign = self.ok("POST", "/rcsa_campaigns", {"title": "Öz değerlendirme", "process_id": self.process,
                                                       "due_date": day(5)})["id"]
        launched = self.ok("POST", f"/rcsa_campaigns/{campaign}/launch", {})
        self.assertEqual({i["risk_id"] for i in launched["items"]}, set(both))
        for app, expected in ((self.viewer, [self.public]), (self.manager, sorted(both))):
            self.assertEqual(sorted(r["id"] for r in self.ok("GET", f"/controls/{control}/context", app=app)["risks"]), expected)
            self.assertEqual(sorted(r["id"] for r in self.ok("GET", f"/objectives/{objective}/context", app=app)["risks"]),
                             expected)
            self.assertEqual(sorted(r["id"] for r in self.ok("GET", f"/bias/{bia}/context", app=app)["risks"]), expected)
            self.assertEqual(sorted(r["id"] for r in self.ok("GET", f"/cmdb_cis/{ci}/context", app=app)["risks"]), expected)
            rcsa = self.ok("GET", f"/rcsa_campaigns/{campaign}/context", app=app)
            self.assertEqual(sorted(i["risk_id"] for i in rcsa["items"]), expected)
            self.assertEqual(rcsa["progress"]["total"], len(expected))           # sayı görünen kalemlerden
            self.assertEqual(sorted(r["risk_id"] for r in self.ok("GET", "/rcsa_items", app=app)), expected)
            self.assertEqual(sorted(r["risk_id"] for r in self.ok("GET", "/bia_risks", app=app)), expected)

    def test_disa_aktarim_ve_firma(self):                                # RSK-AN-56
        status, reply = self.call("GET", "/export/supplier_risks", app=self.manager)
        self.assertIn("Gizli banka riski", str(reply.content))
        self.assertEqual(self.call("GET", "/export/supplier_risks", app=self.viewer)[0], 403)   # dışa aktarım yönetimde


class HiyerarsikKapsam(Taban):
    def setUp(self):
        super().setUp()
        self.top = self.ok("POST", "/org_units", {"name": "Genel Müdürlük"})["id"]
        self.mid = self.ok("POST", "/org_units", {"name": "Bilgi Teknolojileri", "parent_id": self.top})["id"]
        self.leaf = self.ok("POST", "/org_units", {"name": "Altyapı", "parent_id": self.mid})["id"]
        self.other = self.ok("POST", "/org_units", {"name": "Finans"})["id"]
        self.leaf_risk = self.risk(org_unit_id=self.leaf)
        self.other_risk = self.risk(org_unit_id=self.other, title="Finans riski")
        self.user = self.make(role="UNIT_USER", user="birim", units=str(self.top))

    def unit_policy(self, value):
        return self.policy("unit_scope.descendants", value)

    def test_varsayilan_yalniz_kendi_birimi(self):                       # PLT-AN-10
        status, reply = self.call("PATCH", f"/supplier_risks/{self.leaf_risk}", {"title": "Alt birimden"}, app=self.user)
        self.assertEqual(status, 403)
        self.assertEqual(reply["error"], "Yalnızca kendi biriminizin kayıtlarını değiştirebilirsiniz")
        self.assertFalse(self.ok("GET", "/metadata", app=self.user)["unit_scope_descendants"])
        self.assertIn(self.leaf_risk, {r["id"] for r in self.ok("GET", "/supplier_risks", app=self.user)})   # okuma açık

    def test_alt_birimler_yazilir(self):                                 # PLT-AN-10
        self.assertEqual(self.unit_policy("evet")[0], 400)
        self.assertEqual(self.unit_policy(True)[0], 200)
        self.assertTrue(self.ok("GET", "/metadata", app=self.user)["unit_scope_descendants"])
        self.assertEqual(self.ok("PATCH", f"/supplier_risks/{self.leaf_risk}", {"title": "Alt birimden"},
                                 app=self.user)["title"], "Alt birimden")
        status, reply = self.call("PATCH", f"/supplier_risks/{self.other_risk}", {"title": "Başka birim"}, app=self.user)
        self.assertEqual((status, reply["error"]),
                         (403, "Yalnızca kendi biriminizin ve alt birimlerinin kayıtlarını değiştirebilirsiniz"))
        leaf_user = self.make(role="UNIT_USER", user="yaprak", units=str(self.leaf))       # aşağıdan yukarı yazılmaz
        top_risk = self.risk(org_unit_id=self.top, title="Üst birim riski")
        self.assertEqual(self.call("PATCH", f"/supplier_risks/{top_risk}", {"title": "x"}, app=leaf_user)[0], 403)

    def test_dongu_sonsuz_donguye_girmez(self):                          # PLT-AN-10
        self.assertEqual(self.unit_policy(True)[0], 200)
        with self.db() as db:                             # eski veride döngü: üst birim kendi torununa bağlı
            db.execute("UPDATE tdr_org_units SET parent_id=? WHERE id=?", (self.leaf, self.top))
            reach = crud.unit_reach(db, Principal("birim", "UNIT_USER", "dev", units=frozenset({self.top})))
        self.assertEqual(reach, {self.top, self.mid, self.leaf})
        self.assertEqual(self.ok("PATCH", f"/supplier_risks/{self.leaf_risk}", {"title": "Döngüde de"},
                                 app=self.user)["title"], "Döngüde de")
