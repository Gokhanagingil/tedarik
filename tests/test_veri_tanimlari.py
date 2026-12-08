"""Veri yönetişimi tanımları ve göstergeleri (K-041): düzenlenebilir kritiklik seviyeleri (CDE, kalite kuralı zorunluluğu,
gözden geçirme sıklığı, dayanak doküman), gizlilik sınıfı tanımları, kayıt düzeyi terim bağı (koşul, SQL, kod tablosu
eşleme, birim kapsamı), kalite kuralı ↔ terim bağı ve terimin kolonlarına toplu kural, göstergeler (CMDB'ye göre katalog
kapsaması, sözlükle ilişkili veri kümesi, eğilim için değiştirilemez günlük anlık görüntü) ve sağlık kontrolleri.
Veriler sentetiktir."""
import base64
import json
from datetime import date, timedelta

from test_tedarik import Base
from tedarik.modules import data_policy

CATALOG = {"format": "tedarik.catalog.v1", "tables": [
    {"schema": "SAPSR3", "name": "KNA1", "row_count": 5000, "columns": [
        {"name": "KUNNR", "data_type": "NVARCHAR", "primary_key": True}, {"name": "KTOKD", "data_type": "NVARCHAR"},
        {"name": "STCD1", "data_type": "NVARCHAR"}, {"name": "LOEVM", "data_type": "NVARCHAR"},
        {"name": "ERDAT", "data_type": "DATE"}]},
    {"schema": "SAPSR3", "name": "T052", "columns": [
        {"name": "ZTERM", "data_type": "NVARCHAR", "primary_key": True}, {"name": "ZTAG1", "data_type": "DECIMAL"}]},
    {"schema": "SAPSR3", "name": "VBAK", "columns": [{"name": "VBELN", "data_type": "NVARCHAR", "primary_key": True}]}]}


def b64(text):
    return base64.b64encode(text.encode()).decode()


class TanimBase(Base):
    def setUp(self):
        super().setUp()
        self.unit = self.ok("POST", "/org_units", {"name": "Satış"})["id"]
        self.dom = self.ok("POST", "/data_domains", {"name": "Müşteri", "org_unit_id": self.unit, "owner": "veri.sahibi",
                                                     "steward": "veri.yoneticisi"})["id"]
        self.sid = self.ok("POST", "/data_sources", {"name": "SAP ERP", "platform": "sap_hana", "domain_id": self.dom})["id"]
        self.ok("POST", f"/data_sources/{self.sid}/import", {"filename": "sap.json", "content_base64": b64(json.dumps(CATALOG))})
        self.t, self.c = {}, {}
        for t in self.ok("GET", f"/datagov/tables?source_id={self.sid}")["items"]:
            self.t[t["name"]] = t["id"]
            for col in self.ok("GET", f"/data_tables/{t['id']}/context")["columns"]:
                self.c[f"{t['name']}.{col['name']}"] = col["id"]
        self.author = self.make(role="ADMIN", user="yazar")
        self.levels = {x["name"]: x for x in self.ok("GET", "/datagov/definitions")["levels"]}

    def term(self, name, approve=True, **fields):
        tid = self.ok("POST", "/glossary_terms", {"name": name, "definition": f"{name} tanımı", "domain_id": self.dom,
                                                  **fields}, app=self.author)["id"]
        if approve:
            self.ok("POST", f"/glossary_terms/{tid}/submit", {}, app=self.author)
            self.ok("POST", f"/glossary_terms/{tid}/approve", {})
        return tid

    def link(self, term, *columns):
        self.ok("POST", f"/glossary_terms/{term}/links", {"add_columns": [self.c[x] for x in columns]})

    def records(self, term, table, conditions, expect=201, app=None, **kw):
        status, body = self.call("POST", "/term_record_sets", {"term_id": term, "table_id": self.t[table],
                                                               "conditions_json": json.dumps(conditions), **kw}, app=app)
        self.assertEqual(status, expect, body)
        return body


class Seviyeler(TanimBase):
    def test_varsayilan_seviyeler_cde_ve_gozden_gecirme(self):
        d = self.ok("GET", "/datagov/definitions")
        self.assertEqual([x["name"] for x in d["levels"]], ["Kritik", "Yüksek", "Orta", "Düşük"])
        kritik, orta = self.levels["Kritik"], self.levels["Orta"]
        self.assertEqual((kritik["cde"], kritik["dq_required"], kritik["review_months"]), (1, 1, 12))
        self.assertEqual([c["classification"] for c in d["classes"]], ["public", "internal", "confidential", "restricted"])
        self.assertTrue(all(c["definition"] and c["handling"] for c in d["classes"]))
        self.assertEqual(d["policies"]["min_class_personal"], "confidential")
        # kritiklik seviyesi kritik işaretini belirler; seviye değişince işaret izler
        tid = self.term("Vergi kimlik numarası", approve=False, criticality_id=kritik["id"])
        self.assertEqual(self.ok("GET", f"/glossary_terms/{tid}")["is_critical"], 1)
        self.ok("PATCH", f"/glossary_terms/{tid}", {"criticality_id": orta["id"]}, app=self.author)
        self.assertEqual(self.ok("GET", f"/glossary_terms/{tid}")["is_critical"], 0)
        self.ok("PATCH", f"/glossary_terms/{tid}", {"criticality_id": kritik["id"]}, app=self.author)
        self.ok("POST", f"/glossary_terms/{tid}/submit", {}, app=self.author)
        ctx = self.ok("POST", f"/glossary_terms/{tid}/approve", {})
        self.assertEqual(ctx["criticality"]["name"], "Kritik")
        self.assertEqual(str(ctx["review_date"])[:7], f"{date.today().year + 1}-{date.today().month:02d}")  # 12 ay sonra
        snap = json.loads(ctx["versions"][0]["snapshot_json"])
        self.assertEqual(snap["criticality_id"], kritik["id"])
        # onaylı terimde seviye değişikliği öneriyle; kritik işareti öneriye girer
        status, _ = self.call("PATCH", f"/glossary_terms/{tid}", {"criticality_id": orta["id"]}, app=self.author)
        self.assertEqual(status, 400)
        ctx = self.ok("POST", f"/glossary_terms/{tid}/propose", {"changes": {"criticality_id": orta["id"]},
                                                                  "note": "Düzenleyici raporda kullanılmıyor"}, app=self.author)
        self.assertEqual({f["field"] for f in ctx["pending"]["fields"]}, {"criticality_id", "is_critical"})
        ctx = self.ok("POST", f"/glossary_terms/{tid}/approve", {})
        self.assertEqual((ctx["criticality"]["name"], ctx["is_critical"], ctx["version"]), ("Orta", 0, 2))
        # seviyenin CDE işareti değişince terimler izler; terimi olan seviyede değişiklik dört gözle (K-058);
        # terimi olan seviye kullanımdan kaldırılamaz
        self.assertEqual(self.call("PATCH", f"/data_criticality_levels/{orta['id']}", {"cde": 1})[0], 400)
        self.ok("POST", f"/data_criticality_levels/{orta['id']}/propose", {"cde": 1, "note": "Düzenleyici raporlamaya girdi"},
                app=self.author)
        self.ok("POST", f"/data_criticality_levels/{orta['id']}/decide", {"decision": "approve"})
        self.assertEqual(self.ok("GET", f"/glossary_terms/{tid}")["is_critical"], 1)
        self.assertEqual(self.call("PATCH", f"/data_criticality_levels/{orta['id']}", {"active": 0})[0], 400)
        dusuk = self.levels["Düşük"]
        self.ok("PATCH", f"/data_criticality_levels/{dusuk['id']}", {"active": 0})
        status, body = self.call("POST", "/glossary_terms", {"name": "Geçici alan", "definition": "x", "criticality_id": dusuk["id"]})
        self.assertEqual(status, 400, body)
        self.assertEqual(self.call("PATCH", f"/data_criticality_levels/{kritik['id']}", {"position": 0})[0], 400)

    def test_tanimlar_duzenlenir_yetki_ve_politika(self):
        doc = self.ok("POST", "/documents", {"title": "Veri Sınıflandırma Politikası", "category": "policy"})["id"]
        unit_user = self.make(role="UNIT_USER", user="veri.yoneticisi", units=str(self.unit))
        kritik = self.levels["Kritik"]
        self.assertEqual(self.call("PATCH", f"/data_criticality_levels/{kritik['id']}", {"definition": "x"}, app=unit_user)[0], 403)
        self.ok("PATCH", f"/data_criticality_levels/{kritik['id']}", {"document_id": doc, "requirements": "Yıllık gözden geçirme"})
        new = self.ok("POST", "/data_criticality_levels", {"name": "Düzenleyici", "position": 1, "definition": "BDDK raporlaması",
                                                           "cde": 1, "dq_required": 1})["id"]
        self.assertEqual(self.call("POST", "/data_criticality_levels", {"name": "Kritik", "position": 2, "definition": "x"})[0], 409)
        classes = {c["classification"]: c for c in self.ok("GET", "/datagov/definitions")["classes"]}
        gizli = classes["confidential"]
        self.ok("PATCH", f"/data_classification_levels/{gizli['id']}", {"handling": "Şifreli saklanır", "document_id": doc})
        self.assertEqual(self.call("PATCH", f"/data_classification_levels/{gizli['id']}", {"classification": "public"})[0], 400)
        self.assertEqual(self.call("POST", "/data_classification_levels", {"classification": "public", "definition": "x"})[0], 404)
        d = self.ok("GET", "/datagov/definitions")
        level = next(x for x in d["levels"] if x["id"] == kritik["id"])
        self.assertEqual(level["document_title"], "Veri Sınıflandırma Politikası")
        self.assertEqual(next(c for c in d["classes"] if c["classification"] == "confidential")["handling"], "Şifreli saklanır")
        self.assertIn(new, [x["id"] for x in d["levels"]])
        self.assertTrue(d["can_manage"])
        self.assertFalse(self.ok("GET", "/datagov/definitions", app=unit_user)["can_manage"])
        # sözlük süzgeci ve seviye sayıları
        self.term("Müşteri numarası", criticality_id=kritik["id"])
        self.term("Sipariş notu", approve=False)
        g = self.ok("GET", f"/datagov/glossary?criticality_id={kritik['id']}")
        self.assertEqual([x["name"] for x in g["items"]], ["Müşteri numarası"])
        self.assertEqual(g["items"][0]["criticality_name"], "Kritik")
        self.assertEqual(next(x for x in g["levels"] if x["id"] == kritik["id"])["terms"], 1)
        self.assertEqual([x["name"] for x in self.ok("GET", "/datagov/glossary?criticality_id=none")["items"]], ["Sipariş notu"])
        # politika doğrulama
        policies = {p["code"]: p for p in self.ok("GET", "/policies?limit=500")}
        for code, bad in (("datagov.kpi_targets", {"linked_tables": 150}), ("datagov.kpi_targets", {"olmayan": 5}),
                          ("datagov.catalog_ci_classes", ["sunucu"]), ("datagov.catalog_ci_classes", [])):
            self.assertEqual(self.call("PATCH", f"/policies/{policies[code]['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps(bad)})[0], 400, bad)

    def test_ilk_kurulumda_kritik_terimler_cde_seviyesine(self):
        with self.db() as db:
            db.execute("INSERT INTO tdr_glossary_terms (code, name, definition, is_critical, status, version, created_at) "
                       "VALUES ('TRM-9001', 'Eski kritik', 'x', 1, 'approved', 1, '2025-01-01T00:00:00+00:00')")
            db.execute("UPDATE tdr_glossary_terms SET criticality_id=NULL")
            db.execute("DELETE FROM tdr_data_criticality_levels")
            data_policy.seed(db)
            data_policy.seed(db)                                     # ikinci kez: seviye eklenmez
            levels = db.execute("SELECT id, name, cde FROM tdr_data_criticality_levels ORDER BY position").fetchall()
            term = db.execute("SELECT criticality_id FROM tdr_glossary_terms WHERE code='TRM-9001'").fetchone()
        self.assertEqual(len(levels), 4)
        self.assertEqual(term["criticality_id"], levels[0]["id"])


class KayitDuzeyi(TanimBase):
    def test_kosul_sql_kapsam_ve_dogrulama(self):
        kurumsal = self.term("Kurumsal müşteri")
        r = self.records(kurumsal, "KNA1", [{"column_id": self.c["KNA1.KTOKD"], "operator": "in", "values": ["Z001", "Z002", "Z002"]},
                                            {"column_id": self.c["KNA1.LOEVM"], "operator": "empty"}],
                         description="Kurumsal hesap grupları")
        rec = self.ok("GET", f"/term_record_sets/{r['id']}")
        self.assertTrue(rec["code"].startswith("TKB-"))
        self.assertEqual(rec["summary"], "KTOKD şunlardan biri: Z001, Z002 ve LOEVM boş")
        self.assertEqual(rec["created_by"], "dev")
        ctx = self.ok("GET", f"/glossary_terms/{kurumsal}/context")
        sql = ctx["record_sets"][0]["sql"]
        self.assertIn('FROM "SAPSR3"."KNA1"', sql)
        self.assertIn("\"KTOKD\" IN ('Z001', 'Z002')", sql)
        self.assertIn('("LOEVM" IS NULL OR CAST("LOEVM" AS NVARCHAR(5000)) = \'\')', sql)
        self.assertEqual(self.ok("GET", f"/data_tables/{self.t['KNA1']}/context")["record_sets"][0]["term_name"], "Kurumsal müşteri")
        col = self.ok("GET", f"/data_columns/{self.c['KNA1.KTOKD']}/context")
        self.assertEqual([x["term_name"] for x in col["record_sets"]], ["Kurumsal müşteri"])
        self.assertEqual(self.ok("GET", f"/data_columns/{self.c['KNA1.STCD1']}/context")["record_sets"], [])
        listed = {x["id"]: x for x in self.ok("GET", "/datagov/glossary")["items"]}
        self.assertEqual(listed[kurumsal]["record_set_count"], 1)                       # sözlük kartında "1 kayıt kümesi"
        # önizleme: başlar ve aralık; LIKE kaçışı
        p = self.ok("POST", "/datagov/record-sets/preview", {"table_id": self.t["KNA1"], "conditions": [
            {"column_id": self.c["KNA1.KUNNR"], "operator": "prefix", "values": ["10_", "20"]},
            {"column_id": self.c["KNA1.ERDAT"], "operator": "between", "values": ["2020-01-01", "2020-12-31"]}]})
        self.assertIn("LIKE '10!_%' ESCAPE '!'", p["sql"])
        self.assertIn("\"ERDAT\" BETWEEN '2020-01-01' AND '2020-12-31'", p["sql"])
        self.assertEqual(p["summary"], "KUNNR şununla başlar: 10_, 20 ve ERDAT 2020-01-01 ile 2020-12-31 arasında")
        # doğrulama
        for bad in ([], [{"column_id": self.c["T052.ZTERM"], "operator": "in", "values": ["A"]}],
                    [{"column_id": self.c["KNA1.ERDAT"], "operator": "between", "values": ["2020-01-01"]}],
                    [{"column_id": self.c["KNA1.KTOKD"], "operator": "in", "values": []}],
                    [{"column_id": self.c["KNA1.KTOKD"], "operator": "like", "values": ["a"]}],
                    [{"column_id": self.c[f"KNA1.{x}"], "operator": "not_empty"} for x in ("KUNNR", "KTOKD", "STCD1", "LOEVM")]):
            self.records(kurumsal, "KNA1", bad, expect=400)
        self.records(kurumsal, "KNA1", [{"column_id": self.c["KNA1.KTOKD"], "operator": "in", "values": ["Z001", "Z002"]},
                                        {"column_id": self.c["KNA1.LOEVM"], "operator": "empty"}], expect=400)   # aynı bağ
        self.assertEqual(self.call("PATCH", f"/term_record_sets/{r['id']}", {"table_id": self.t["T052"]})[0], 400)
        self.assertEqual(self.call("PATCH", f"/term_record_sets/{r['id']}", {"summary": "x"})[0], 400)  # sunucu üretir
        # birim kapsamı: Birim Kullanıcısı yalnızca kendi biriminin veri alanındaki tabloya bağ kurar
        own = self.make(role="UNIT_USER", user="veri.yoneticisi", units=str(self.unit))
        other = self.make(role="UNIT_USER", user="baska.birim", units="999")
        cond = [{"column_id": self.c["KNA1.KTOKD"], "operator": "in", "values": ["Z009"]}]
        self.records(kurumsal, "KNA1", cond, expect=403, app=other)
        mine = self.records(kurumsal, "KNA1", cond, app=own)
        self.assertEqual(self.call("PATCH", f"/term_record_sets/{mine['id']}", {"status": "retired"}, app=other)[0], 403)
        self.ok("PATCH", f"/term_record_sets/{mine['id']}", {"status": "retired"}, app=own)
        # kullanım dışı terime yeni bağ kurulmaz
        eski = self.term("Eski müşteri tipi")
        self.ok("POST", f"/glossary_terms/{eski}/retire", {"note": "Hesap grupları birleşti"})
        self.records(eski, "KNA1", cond, expect=400)

    def test_kod_tablosu_eslemesi(self):
        vade30 = self.term("30 gün vadeli ödeme", abbreviation="V30")
        pesin = self.term("Peşin ödeme")
        code = self.ok("GET", f"/glossary_terms/{pesin}")["code"]
        url = f"/data_tables/{self.t['T052']}/record-sets/bulk"
        text = f"Z030;30 gün vadeli ödeme\nZ031\tV30\nZ000;{code}\nhatali-satir\nZ099;Olmayan terim\n"
        plan = self.ok("POST", url, {"column_id": self.c["T052.ZTERM"], "text": text, "dry_run": True})
        self.assertFalse(plan["applied"])
        self.assertEqual({p["term"].split(" ", 1)[1]: (p["action"], p["values"]) for p in plan["plan"]},
                         {"30 gün vadeli ödeme": ("create", ["Z030", "Z031"]), "Peşin ödeme": ("create", ["Z000"])})
        self.assertEqual([p["line"] for p in plan["problems"]], [4, 5])
        with self.db() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) AS n FROM tdr_term_record_sets").fetchone()["n"], 0)
        done = self.ok("POST", url, {"column_id": self.c["T052.ZTERM"], "text": text})
        self.assertEqual((done["created"], done["updated"]), (2, 0))
        again = self.ok("POST", url, {"column_id": self.c["T052.ZTERM"], "text": "Z030;V30\nZ032;V30\nZ000;Peşin ödeme"})
        self.assertEqual((again["created"], again["updated"]), (0, 1))
        self.assertEqual({p["action"] for p in again["plan"]}, {"update", "same"})
        sets = self.ok("GET", f"/glossary_terms/{vade30}/context")["record_sets"]
        self.assertEqual(sets[0]["conditions"][0]["values"], ["Z030", "Z031", "Z032"])
        self.assertEqual(self.call("POST", url, {"column_id": self.c["KNA1.KTOKD"], "text": "A;V30"})[0], 400)
        viewer = self.make(role="VIEWER", user="izleyici")
        self.assertEqual(self.call("POST", url, {"column_id": self.c["T052.ZTERM"], "text": "A;V30"}, app=viewer)[0], 403)
        other = self.make(role="UNIT_USER", user="baska.birim", units="999")
        self.assertEqual(self.call("POST", url, {"column_id": self.c["T052.ZTERM"], "text": "A;V30"}, app=other)[0], 403)
        with self.db() as db:
            actions = [r["method"] for r in db.execute("SELECT method FROM tdr_audit_log WHERE object_type='data_tables'").fetchall()]
        self.assertEqual(actions.count("RECORD_MAP"), 2)

    def test_kaldirilan_kolon_saglik_kontrolunde(self):
        term = self.term("Kurumsal müşteri")
        self.records(term, "KNA1", [{"column_id": self.c["KNA1.KTOKD"], "operator": "in", "values": ["Z001"]}])
        health = {c["key"]: c for c in self.ok("GET", "/health-check")["checks"]}
        self.assertEqual(health["record_sets_broken"]["count"], 0)
        smaller = {"format": "tedarik.catalog.v1", "tables": [{**CATALOG["tables"][0], "columns": [
            c for c in CATALOG["tables"][0]["columns"] if c["name"] != "KTOKD"]}]}
        self.ok("POST", f"/data_sources/{self.sid}/import", {"filename": "sap2.json", "content_base64": b64(json.dumps(smaller))})
        health = {c["key"]: c for c in self.ok("GET", "/health-check")["checks"]}
        self.assertEqual(health["record_sets_broken"]["count"], 1)
        ctx = self.ok("GET", f"/data_tables/{self.t['KNA1']}/context")
        self.assertEqual(ctx["record_sets"][0]["conditions"][0]["column_status"], "removed")


class KuralTerim(TanimBase):
    def test_kural_terime_baglanir_ve_terimin_kolonlarina_uygulanir(self):
        vkn = self.term("Vergi kimlik numarası", criticality_id=self.levels["Kritik"]["id"])
        self.link(vkn, "KNA1.STCD1")
        health = {c["key"]: c for c in self.ok("GET", "/health-check")["checks"]}
        self.assertEqual([x["id"] for x in health["critical_terms_no_dq"]["items"]], [vkn])
        self.assertEqual(health["cde_terms_no_steward"]["count"], 1)                      # sahip ve veri yöneticisi yok
        q = self.ok("GET", f"/glossary_terms/{vkn}/quality")
        self.assertTrue(q["required"])
        self.assertEqual((q["uncovered"], q["preset"]["rule_type"], q["preset"]["params"]), (1, "format", {"format": "vkn"}))
        # kolon tek terime bağlıysa kural o terime bağlanır
        rid = self.ok("POST", "/dq_rules", {"table_id": self.t["KNA1"], "column_id": self.c["KNA1.STCD1"], "rule_type": "not_null"})["id"]
        rule = self.ok("GET", f"/dq_rules/{rid}/context")
        self.assertEqual(rule["term"]["id"], vkn)
        health = {c["key"]: c for c in self.ok("GET", "/health-check")["checks"]}
        self.assertEqual(health["critical_terms_no_dq"]["count"], 0)
        # ikinci terim: kolon iki terime bağlıyken otomatik seçilmez; açıkça seçilir
        kimlik = self.term("Müşteri kimlik bilgisi")
        self.link(kimlik, "KNA1.STCD1", "KNA1.KUNNR")
        rid2 = self.ok("POST", "/dq_rules", {"table_id": self.t["KNA1"], "column_id": self.c["KNA1.STCD1"], "rule_type": "unique"})["id"]
        self.assertIsNone(self.ok("GET", f"/dq_rules/{rid2}")["term_id"])
        self.ok("PATCH", f"/dq_rules/{rid2}", {"term_id": kimlik})
        q = self.ok("GET", f"/glossary_terms/{kimlik}/quality")
        self.assertEqual({r["id"]: r["via"] for r in q["rules"]}, {rid: "column", rid2: "term"})
        self.assertEqual(q["uncovered"], 1)                                                   # KUNNR
        # terimin kolonlarına toplu kural: aynı türde kuralı olan kolon atlanır
        out = self.ok("POST", f"/glossary_terms/{kimlik}/dq-rules", {"rule_type": "not_null", "params": {"empty_is_null": True},
                                                                      "severity": "high", "threshold_pct": 99.5})
        self.assertEqual([x["column"] for x in out["created"]], ["KUNNR"])
        self.assertEqual(out["skipped"][0]["column"], "STCD1")
        made = self.ok("GET", f"/dq_rules/{out['created'][0]['id']}")
        self.assertEqual((made["term_id"], made["severity"], made["threshold_pct"]), (kimlik, "high", 99.5))
        self.assertEqual(self.ok("GET", f"/glossary_terms/{kimlik}/quality")["uncovered"], 0)
        self.assertEqual(self.call("POST", f"/glossary_terms/{kimlik}/dq-rules", {"rule_type": "custom_sql"})[0], 400)
        self.assertEqual(self.call("POST", f"/glossary_terms/{kimlik}/dq-rules",
                                   {"rule_type": "not_null", "column_ids": [self.c["T052.ZTERM"]]})[0], 400)
        viewer = self.make(role="VIEWER", user="izleyici")
        self.assertEqual(self.call("POST", f"/glossary_terms/{kimlik}/dq-rules", {"rule_type": "not_null"}, app=viewer)[0], 403)
        self.assertFalse(self.ok("GET", f"/glossary_terms/{kimlik}/quality", app=viewer)["can_edit"])
        # kullanım dışı terime kural bağlanmaz
        self.ok("POST", f"/glossary_terms/{kimlik}/retire", {"note": "Birleştirildi"})
        self.assertEqual(self.call("PATCH", f"/dq_rules/{rid}", {"term_id": kimlik})[0], 400)
        self.assertEqual(self.ok("GET", "/datagov/quality/rules")["items"][0]["term_name"] is not None, True)


class Gostergeler(TanimBase):
    def kpi(self, key, data=None):
        data = data or self.ok("GET", "/datagov/overview")
        return next(x for x in data["kpis"]["items"] if x["key"] == key)

    def test_gostergeler_anlik_goruntu_ve_egilim(self):
        erp = self.ok("POST", "/cmdb_cis", {"name": "SAP ERP", "ci_class": "business_app", "environment": "production"})["id"]
        self.ok("POST", "/cmdb_cis", {"name": "CRM", "ci_class": "application", "environment": "production",
                                      "business_criticality": "critical"})
        self.ok("POST", "/cmdb_cis", {"name": "Test veritabanı", "ci_class": "database", "environment": "test"})
        self.ok("POST", "/cmdb_cis", {"name": "Dosya sunucusu", "ci_class": "server", "environment": "production"})
        self.ok("PATCH", f"/data_sources/{self.sid}", {"ci_id": erp})
        d = self.ok("GET", "/datagov/overview")
        self.assertEqual([x["key"] for x in d["kpis"]["items"]], list(data_policy.KPI_KEYS))
        cov = self.kpi("catalog_coverage", d)
        self.assertEqual((cov["numerator"], cov["denominator"], cov["value"]), (1, 2, 50.0))
        self.assertEqual([x["name"] for x in d["attention"]["uncovered_systems"]], ["CRM"])
        self.assertEqual(self.kpi("linked_tables", d)["numerator"], 0)
        # sözlükle ilişki: kolon bağı ve yalnızca kayıt düzeyi bağ
        term = self.term("Müşteri numarası")
        self.link(term, "KNA1.KUNNR")
        odeme = self.term("Ödeme koşulu")
        self.records(odeme, "T052", [{"column_id": self.c["T052.ZTERM"], "operator": "in", "values": ["Z030"]}])
        taslak = self.term("Satış belgesi", approve=False)
        self.ok("POST", f"/glossary_terms/{taslak}/links", {"add_tables": [self.t["VBAK"]]})       # taslak terim sayılmaz
        d = self.ok("GET", "/datagov/overview")
        linked = self.kpi("linked_tables", d)
        self.assertEqual((linked["numerator"], linked["denominator"]), (2, 3))
        self.assertEqual(self.kpi("linked_columns", d)["numerator"], 1)
        self.assertEqual(self.ok("GET", f"/datagov/tables?source_id={self.sid}&filter=unlinked")["total"], 1)
        domain = next(x for x in d["domains"] if x["id"] == self.dom)
        self.assertEqual((domain["tables"], domain["linked_tables"]), (3, 2))
        # kataloglanmış veri kümesi: iş adı + sahip (alandan) + sınıf
        self.assertEqual(self.kpi("cataloged_tables", d)["numerator"], 0)
        self.ok("PATCH", f"/data_tables/{self.t['KNA1']}", {"business_name": "Müşteri ana verisi", "classification": "confidential"})
        self.assertEqual(self.kpi("cataloged_tables")["numerator"], 1)
        self.assertEqual(self.ok("GET", f"/datagov/tables?source_id={self.sid}&filter=uncataloged")["total"], 2)
        # günlük anlık görüntü: yalnızca günlük görev yazar (K-058), günde bir kez, değiştirilemez; eğilim ve 30 günlük fark
        with self.db() as db:
            today_rows = "SELECT kpi, value FROM tdr_datagov_kpi_snapshots WHERE day=?"
            self.assertEqual(db.execute(today_rows, (date.today().isoformat(),)).fetchall(), [])   # panel yazmaz
            self.assertEqual(data_policy.kpi_snapshot(db, self.app), 0)
            rows = db.execute(today_rows, (date.today().isoformat(),)).fetchall()
            self.assertEqual(len(rows), len(data_policy.KPIS))
            self.assertEqual(next(r["value"] for r in rows if r["kpi"] == "linked_tables"), 66.7)  # görevin ölçümü (2/3)
            past = (date.today() - timedelta(days=40)).isoformat()
            db.execute("INSERT INTO tdr_datagov_kpi_snapshots (day, kpi, numerator, denominator, value, created_at) "
                       "VALUES (?,?,?,?,?,?)", (past, "catalog_coverage", 0, 2, 0.0, past + "T00:00:00+00:00"))
        with self.assertRaises(Exception):                            # değiştirilemez geçmiş (ayrı işlem: PostgreSQL geri alır)
            with self.db() as db:
                db.execute("UPDATE tdr_datagov_kpi_snapshots SET value=1 WHERE kpi='catalog_coverage'")
        cov = self.kpi("catalog_coverage")
        self.assertEqual(cov["delta_30"], 50.0)
        self.assertEqual([h["day"] for h in cov["history"]], [(date.today() - timedelta(days=40)).isoformat(), date.today().isoformat()])
        self.assertEqual(cov["status"], "bad")                       # hedef %90
        policies = {p["code"]: p for p in self.ok("GET", "/policies?limit=500")}
        self.ok("PATCH", f"/policies/{policies['datagov.kpi_targets']['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps({"catalog_coverage": 50})})
        self.assertEqual(self.kpi("catalog_coverage")["status"], "good")
        self.ok("PATCH", f"/policies/{policies['datagov.catalog_ci_classes']['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps(["business_app"])})
        self.assertEqual(self.kpi("catalog_coverage")["value"], 100.0)
        with self.db() as db:
            self.assertEqual(data_policy.kpi_snapshot(db, self.app), 0)

    def test_kritik_terim_kalite_kapsamasi(self):
        crit = self.term("Fatura tutarı", criticality_id=self.levels["Kritik"]["id"])
        self.term("Sipariş notu", criticality_id=self.levels["Orta"]["id"])
        self.link(crit, "KNA1.ERDAT")
        k = self.kpi("critical_dq")
        self.assertEqual((k["numerator"], k["denominator"]), (0, 1))
        self.ok("POST", "/dq_rules", {"table_id": self.t["KNA1"], "column_id": self.c["KNA1.ERDAT"], "rule_type": "not_null"})
        self.assertEqual(self.kpi("critical_dq")["value"], 100.0)
