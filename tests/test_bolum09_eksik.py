"""Bölüm 09 [Eksik] açık noktaları (K-071): yeniden adlandırılan tablonun iş alanlarının taşınması, kaldırılmış tablo
durumu, katalog tazeliği, sahiplik teyidi, rol görevlerinin ekranları, terim sürümü ve gözden geçirme, kullanım dışı
terimin bağlarının taşınması, kritiklik sihirbazı, CDE gerekleri, kayıt kümesi sayımı, etki analizinde kayıt kümesi ve
kişiler, toplayıcı anahtar yaşı, bağlayıcı ve sunucu sabitleme, ölçüm kayıtlarının saklanması, soy kütüğü tazeliği ve
denetim izi, etki bildirimi kaydı, kök neden görünümü, bulgu termini politikası, düzelme sinyali, elle sonuçta kanıt ve
dört göz, kural kapatma yetkisi, göstergeler ve veri alanı kırılımı, gösterge uyarısı. Veriler sentetiktir."""
import json
import os
import sqlite3
from datetime import date, datetime, timedelta, timezone

from test_soy_kutugu import SoyBase, catalog as soy_catalog
from test_tedarik import KEY, Base
from test_toplayici import ToplayiciBase
from test_veri_kalitesi import KaliteBase
from test_veri_tanimlari import CATALOG, TanimBase, b64

from tedarik.modules import collection, data_policy, lineage

MCP = {"X-API-Key": KEY}


def ago(**delta):
    return (datetime.now(timezone.utc) - timedelta(**delta)).isoformat(timespec="seconds")


def day(offset=0):
    return (date.today() + timedelta(days=offset)).isoformat()


def checks(case, app=None):
    return {c["key"]: c for c in case.ok("GET", "/health-check", app=app)["checks"]}


def setpol(case, code, value):
    with case.db() as db:
        db.execute("UPDATE tdr_policies SET value_json=? WHERE code=?", (json.dumps(value), code))


def audits(case, method, object_type=None):
    with case.db() as db:
        sql, args = "SELECT * FROM tdr_audit_log WHERE method=?", [method]
        if object_type:
            sql, args = sql + " AND object_type=?", args + [object_type]
        return [dict(r) for r in db.execute(sql + " ORDER BY id", args).fetchall()]


class Katalog(TanimBase):
    """VY-AN-03, 05, 06, 45: yeniden adlandırma ve iş alanlarının taşınması, kaldırılmış tablo, katalog tazeliği,
    veri yöneticisi göstergesi."""

    def test_yeniden_adlandirma_onerisi_ve_is_alanlarinin_tasinmasi(self):
        kna1 = self.t["KNA1"]
        self.ok("PATCH", f"/data_tables/{kna1}", {"business_name": "Müşteri ana verisi", "owner": "tablo.sahibi",
                                                   "classification": "confidential"})
        self.ok("PATCH", f"/data_columns/{self.c['KNA1.STCD1']}", {"business_name": "Vergi numarası"})
        term = self.term("Vergi numarası")
        self.link(term, "KNA1.STCD1")
        rs = self.records(term, "KNA1", [{"column_id": self.c["KNA1.KTOKD"], "operator": "in", "values": ["Z001"]}])
        rule = self.ok("POST", "/dq_rules", {"table_id": kna1, "column_id": self.c["KNA1.STCD1"], "rule_type": "not_null",
                                             "params_json": "{}"})["id"]
        renamed = json.loads(json.dumps(CATALOG))
        renamed["tables"][0]["name"] = "KNA1_YENI"
        out = self.ok("POST", f"/data_sources/{self.sid}/import", {"filename": "sap2.json", "scope": "full",
                                                                   "content_base64": b64(json.dumps(renamed))})
        self.assertEqual([(r["from_id"], r["to"]) for r in out["renames"]], [(kna1, "SAPSR3.KNA1_YENI")])
        new = next(t["id"] for t in self.ok("GET", f"/datagov/tables?source_id={self.sid}")["items"] if t["name"] == "KNA1_YENI")
        ctx = self.ok("GET", f"/data_tables/{new}/context")
        self.assertEqual([r["id"] for r in ctx["rename_from"]], [kna1])
        # yetki, kaynak ve durum denetimi
        viewer = self.make(role="VIEWER", user="izleyici")
        self.assertEqual(self.call("POST", f"/data_tables/{new}/carry-over", {"from_table_id": kna1}, app=viewer)[0], 403)
        self.assertEqual(self.call("POST", f"/data_tables/{new}/carry-over", {"from_table_id": self.t["T052"]})[0], 400)
        self.assertEqual(self.call("POST", f"/data_tables/{new}/carry-over", {"from_table_id": kna1}, headers=MCP)[0], 403)
        moved = self.ok("POST", f"/data_tables/{new}/carry-over", {"from_table_id": kna1})["moved"]
        self.assertEqual((moved["table_fields"], moved["columns"], moved["column_terms"], moved["record_sets"],
                          moved["dq_rules"]), (3, 1, 1, 1, 1))
        got = self.ok("GET", f"/data_tables/{new}/context")
        self.assertEqual((got["business_name"], got["owner"], got["classification"]),
                         ("Müşteri ana verisi", "tablo.sahibi", "confidential"))
        stcd1 = next(c for c in got["columns"] if c["name"] == "STCD1")
        self.assertEqual(stcd1["business_name"], "Vergi numarası")
        self.assertEqual(self.ok("GET", f"/term_record_sets/{rs['id']}")["table_id"], new)
        self.assertEqual((self.ok("GET", f"/dq_rules/{rule}")["table_id"], self.ok("GET", f"/dq_rules/{rule}")["column_id"]),
                         (new, stcd1["id"]))
        self.assertEqual(str(audits(self, "CARRY_OVER")[0]["object_id"]), str(new))

    def test_kaldirilmis_tablo_durumu_yalnizca_ice_aktarimla_degisir(self):
        smaller = {**CATALOG, "tables": CATALOG["tables"][:2]}
        self.ok("POST", f"/data_sources/{self.sid}/import", {"filename": "sap2.json", "scope": "full",
                                                              "content_base64": b64(json.dumps(smaller))})
        vbak = self.t["VBAK"]
        self.assertEqual(self.ok("GET", f"/data_tables/{vbak}")["status"], "removed")
        for status in ("active", "deprecated"):
            status_code, body = self.call("PATCH", f"/data_tables/{vbak}", {"status": status})
            self.assertEqual(status_code, 400, body)
            self.assertIn("içe aktarım", body["error"])
        self.ok("PATCH", f"/data_tables/{vbak}", {"description": "Eski sipariş başlığı"})   # diğer alanlar düzenlenir
        self.ok("POST", f"/data_sources/{self.sid}/import", {"filename": "sap3.json", "scope": "full",
                                                              "content_base64": b64(json.dumps(CATALOG))})
        self.assertEqual(self.ok("GET", f"/data_tables/{vbak}")["status"], "active")

    def test_katalog_tazeligi_politikadan(self):
        fresh = self.ok("GET", f"/data_sources/{self.sid}/context")["freshness"]
        self.assertEqual((fresh["days"], fresh["limit"], fresh["stale"], fresh["collected"]), (0, 90, False, False))
        self.assertNotIn(self.sid, [x["id"] for x in checks(self)["catalog_stale"]["items"]])
        with self.db() as db:
            db.execute("UPDATE tdr_data_sources SET last_import_at=? WHERE id=?", (ago(days=120), self.sid))
        self.assertTrue(self.ok("GET", f"/data_sources/{self.sid}/context")["freshness"]["stale"])
        self.assertIn(self.sid, [x["id"] for x in checks(self)["catalog_stale"]["items"]])
        setpol(self, "datagov.catalog_stale_days", 200)
        self.assertFalse(self.ok("GET", f"/data_sources/{self.sid}/context")["freshness"]["stale"])
        self.assertNotIn(self.sid, [x["id"] for x in checks(self)["catalog_stale"]["items"]])
        # zamanlanmış toplayıcısı olan kaynağın tazeliğini toplayıcı gecikmesi izler
        setpol(self, "datagov.catalog_stale_days", 30)
        self.ok("POST", f"/data_sources/{self.sid}/collectors", {"connector": "sqlite", "schedule": "daily"})
        fresh = self.ok("GET", f"/data_sources/{self.sid}/context")["freshness"]
        self.assertEqual((fresh["collected"], fresh["stale"]), (True, False))

    def test_veri_yoneticisi_gostergesi_ve_filtre(self):
        with self.db() as db:
            db.execute("UPDATE tdr_data_domains SET steward=NULL")
        self.ok("PATCH", f"/data_tables/{self.t['KNA1']}", {"steward": "tablo.yoneticisi"})
        kpis = {k["key"]: k for k in self.ok("GET", "/datagov/overview")["kpis"]["items"]}
        self.assertEqual((kpis["stewarded_tables"]["numerator"], kpis["stewarded_tables"]["denominator"]), (1, 3))
        self.assertEqual(kpis["stewarded_tables"]["target"], 90)
        names = {t["name"] for t in self.ok("GET", f"/datagov/tables?source_id={self.sid}&filter=nosteward")["items"]}
        self.assertEqual(names, {"T052", "VBAK"})


class Sahiplik(TanimBase):
    """VY-AN-10, 11: sahiplik teyidi (İşlerim, takvim, sağlık kontrolü) ve rol görevlerinin ekranları."""

    def test_sahiplik_teyidi(self):
        owner = self.make(role="UNIT_USER", user="veri.sahibi", units=str(self.unit))
        with self.db() as db:
            db.execute("UPDATE tdr_data_domains SET created_at=? WHERE id=?", ("2025-06-10T08:00:00+00:00", self.dom))
        due = "2026-06-10"
        self.assertIn(self.dom, [x["id"] for x in checks(self)["ownership_attest_overdue"]["items"]])
        work = self.ok("GET", "/my-work", app=owner)["ownership_attest"]
        self.assertEqual([(x["id"], x["due_date"]) for x in work], [(self.dom, due)])
        self.assertEqual(self.ok("GET", "/my-work")["ownership_attest"], [])
        events = self.ok("GET", "/calendar?from=2026-06-01&to=2026-06-30&types=ownership_attest")["events"]
        self.assertEqual([(e["id"], e["start"]) for e in events], [(self.dom, due)])
        domain = next(d for d in self.ok("GET", "/datagov/stewardship", app=owner)["domains"] if d["id"] == self.dom)
        self.assertEqual((domain["attest_due"], domain["can_confirm"]), (due, True))
        # yalnızca sahibi, oturumla teyit eder
        self.assertEqual(self.call("POST", f"/data_domains/{self.dom}/confirm-ownership", {})[0], 403)
        self.assertEqual(self.call("POST", f"/data_domains/{self.dom}/confirm-ownership", {}, headers=MCP)[0], 403)
        self.assertEqual(self.call("PATCH", f"/data_domains/{self.dom}", {"ownership_confirmed_at": ago()})[0], 400)
        out = self.ok("POST", f"/data_domains/{self.dom}/confirm-ownership", {"note": "Sahiplik ve veri yöneticisi güncel"},
                      app=owner)
        self.assertEqual(out["next_due"][:4], str(date.today().year + 1))
        self.assertEqual(self.ok("GET", f"/data_domains/{self.dom}")["ownership_confirmed_by"], "veri.sahibi")
        self.assertNotIn(self.dom, [x["id"] for x in checks(self)["ownership_attest_overdue"]["items"]])
        self.assertEqual(self.ok("GET", "/my-work", app=owner)["ownership_attest"], [])
        self.assertEqual(audits(self, "CONFIRM_OWNERSHIP")[0]["actor"], "veri.sahibi")
        # sıklık politikadan; sahibi olmayan alan teyit edilemez
        setpol(self, "datagov.ownership_attest_months", 1)
        with self.db() as db:
            db.execute("UPDATE tdr_data_domains SET ownership_confirmed_at=? WHERE id=?", (ago(days=20), self.dom))
        self.assertEqual(len(self.ok("GET", "/my-work", app=owner)["ownership_attest"]), 1)
        bare = self.ok("POST", "/data_domains", {"name": "Sahipsiz alan"})["id"]
        self.assertEqual(self.call("POST", f"/data_domains/{bare}/confirm-ownership", {}, app=owner)[0], 409)

    def test_rol_gorevlerinin_ekrani_veya_proseduru(self):
        roles = self.ok("GET", "/datagov/stewardship")["roles"]
        self.assertEqual([r["key"] for r in roles], ["owner", "steward", "custodian"])
        for role in roles:
            for duty in role["duties"]:
                self.assertTrue((duty["where"] and duty["link"]) or duty.get("procedure"), duty["text"])
        owner_duties = " ".join(d["text"] for d in roles[0]["duties"])
        self.assertIn("teyit", owner_duties)


class SozlukSurumu(TanimBase):
    """VY-AN-15, 16, 17, 24: sorumluluk değişikliğinde sürüm, gözden geçirildi kaydı, kullanım dışı terimin bağları."""

    def test_sorumluluk_degisikligi_surum_olusturur(self):
        tid = self.term("Müşteri numarası", owner="eski.sahip")
        before = self.ok("GET", f"/glossary_terms/{tid}/context")
        self.ok("PATCH", f"/glossary_terms/{tid}", {"owner": "yeni.sahip"})
        ctx = self.ok("GET", f"/glossary_terms/{tid}/context")
        self.assertEqual(ctx["version"], before["version"] + 1)
        self.assertIn("Sahip eski.sahip → yeni.sahip", ctx["versions"][0]["change_note"])
        self.assertEqual(json.loads(ctx["versions"][0]["snapshot_json"])["owner"], "yeni.sahip")
        self.ok("PATCH", f"/glossary_terms/{tid}", {"owner": "yeni.sahip"})                # değişmeyen değer sürüm üretmez
        self.assertEqual(self.ok("GET", f"/glossary_terms/{tid}")["version"], before["version"] + 1)

    def test_gozden_gecirildi_degisiklik_yok(self):
        kritik = self.levels["Kritik"]
        tid = self.term("Vergi kimlik numarası", criticality_id=kritik["id"], owner="veri.sahibi")
        with self.db() as db:
            db.execute("UPDATE tdr_glossary_terms SET review_date=? WHERE id=?", (day(-5), tid))
        ctx = self.ok("GET", f"/glossary_terms/{tid}/context")
        self.assertTrue(ctx["can"]["review"])
        self.assertEqual(self.call("POST", f"/glossary_terms/{tid}/reviewed", {"note": "ok"})[0], 400)
        self.assertEqual(self.call("POST", f"/glossary_terms/{tid}/reviewed", {"note": "Tanım güncel",
                                                                                "next_review_date": day(-1)})[0], 400)
        stranger = self.make(role="UNIT_USER", user="baska.kisi", units=str(self.unit))
        self.assertEqual(self.call("POST", f"/glossary_terms/{tid}/reviewed", {"note": "Tanım güncel"}, app=stranger)[0], 403)
        owner = self.make(role="UNIT_USER", user="veri.sahibi", units=str(self.unit))
        out = self.ok("POST", f"/glossary_terms/{tid}/reviewed", {"note": "Tanım ve bağlar güncel"}, app=owner)
        self.assertEqual(str(out["review_date"])[:4], str(date.today().year + 1))      # Kritik: 12 ay
        self.assertEqual(out["version"], ctx["version"] + 1)
        self.assertIn("Gözden geçirildi, değişiklik yok", out["versions"][0]["change_note"])
        self.assertEqual(audits(self, "REVIEWED")[0]["actor"], "veri.sahibi")
        out = self.ok("POST", f"/glossary_terms/{tid}/reviewed", {"note": "Tanım güncel", "next_review_date": day(40)})
        self.assertEqual(str(out["review_date"])[:10], day(40))

    def test_kullanim_disi_terimin_baglari_tasinir(self):
        old = self.term("Müşteri kodu")
        new = self.term("Müşteri numarası")
        self.link(old, "KNA1.KUNNR")
        self.ok("POST", f"/glossary_terms/{old}/links", {"add_tables": [self.t["VBAK"]]})
        self.records(old, "KNA1", [{"column_id": self.c["KNA1.KTOKD"], "operator": "in", "values": ["Z001"]}])
        rule = self.ok("POST", "/dq_rules", {"table_id": self.t["KNA1"], "column_id": self.c["KNA1.KUNNR"],
                                             "rule_type": "not_null", "params_json": "{}", "term_id": old})["id"]
        self.assertEqual(self.call("POST", f"/glossary_terms/{old}/move-links", {"target_id": new})[0], 409)
        self.ok("POST", f"/glossary_terms/{old}/retire", {"note": "Müşteri numarası ile birleşti", "replaced_by_id": new})
        ctx = self.ok("GET", f"/glossary_terms/{old}/context")
        self.assertEqual(ctx["active_links"], {"columns": 1, "tables": 1, "record_sets": 1, "dq_rules": 1})
        self.assertTrue(ctx["can"]["move_links"])
        self.assertIn(old, [x["id"] for x in checks(self)["retired_terms_in_use"]["items"]])
        viewer = self.make(role="VIEWER", user="izleyici")
        self.assertEqual(self.call("POST", f"/glossary_terms/{old}/move-links", {}, app=viewer)[0], 403)
        self.assertEqual(self.call("POST", f"/glossary_terms/{old}/move-links", {"target_id": old})[0], 400)
        self.assertEqual(self.call("POST", f"/glossary_terms/{old}/move-links", {"kinds": ["x"]})[0], 400)
        out = self.ok("POST", f"/glossary_terms/{old}/move-links", {})            # hedef: yerine geçen terim
        self.assertEqual((out["target"]["id"], out["moved"]), (new, {"columns": 1, "tables": 1, "record_sets": 1, "dq_rules": 1}))
        self.assertEqual(self.ok("GET", f"/glossary_terms/{old}/context")["active_links"],
                         {"columns": 0, "tables": 0, "record_sets": 0, "dq_rules": 0})
        target = self.ok("GET", f"/glossary_terms/{new}/context")
        self.assertEqual(len(target["record_sets"]), 1)
        self.assertEqual(self.ok("GET", f"/dq_rules/{rule}")["term_id"], new)
        self.assertNotIn(old, [x["id"] for x in checks(self)["retired_terms_in_use"]["items"]])
        self.assertEqual(str(audits(self, "MOVE_LINKS")[0]["object_id"]), str(old))


class Kritiklik(TanimBase):
    """VY-AN-20, 21: seviye seçim soruları ve öneri; CDE terimi kolon ve soy kütüğü gerekleri."""

    def test_secim_sorulari_ve_oneri(self):
        levels = {x["name"]: x for x in self.ok("GET", "/datagov/definitions")["levels"]}
        self.assertEqual(len(levels["Kritik"]["question_list"]), 3)
        self.assertEqual(levels["Düşük"]["question_list"], [])
        kritik, yuksek = levels["Kritik"], levels["Yüksek"]
        out = self.ok("POST", "/datagov/criticality-suggest", {"answers": {str(yuksek["id"]): [1], str(kritik["id"]): [0]}})
        self.assertEqual(out["level"]["name"], "Kritik")
        self.assertEqual(out["reasons"], [kritik["question_list"][0]])
        out = self.ok("POST", "/datagov/criticality-suggest", {"answers": {str(yuksek["id"]): [0]}})
        self.assertEqual(out["level"]["name"], "Yüksek")
        self.assertEqual(self.ok("POST", "/datagov/criticality-suggest", {"answers": {}})["level"]["name"], "Düşük")
        self.assertEqual(self.call("POST", "/datagov/criticality-suggest", {"answers": []})[0], 400)
        # sorular seviye üzerinde düzenlenir (terimi olmayan seviyede doğrudan)
        self.ok("PATCH", f"/data_criticality_levels/{levels['Düşük']['id']}", {"questions": "Yalnızca bir raporda mı?\n\n"})
        low = next(x for x in self.ok("GET", "/datagov/definitions")["levels"] if x["name"] == "Düşük")
        self.assertEqual(low["question_list"], ["Yalnızca bir raporda mı?"])

    def test_cde_kolon_ve_soy_kutugu_gerekleri(self):
        tid = self.term("Vergi kimlik numarası", criticality_id=self.levels["Kritik"]["id"])
        h = checks(self)
        self.assertIn(tid, [x["id"] for x in h["cde_terms_no_columns"]["items"]])
        self.assertNotIn(tid, [x["id"] for x in h["cde_columns_no_lineage"]["items"]])
        self.link(tid, "KNA1.STCD1")
        h = checks(self)
        self.assertNotIn(tid, [x["id"] for x in h["cde_terms_no_columns"]["items"]])
        self.assertIn(tid, [x["id"] for x in h["cde_columns_no_lineage"]["items"]])
        self.ok("POST", "/lineage_edges", {"source_table_id": self.t["KNA1"], "target_table_id": self.t["VBAK"]})
        self.assertNotIn(tid, [x["id"] for x in checks(self)["cde_columns_no_lineage"]["items"]])


class KayitKumesiSayimi(ToplayiciBase):
    """VY-AN-22, 23: toplayıcı kayıt kümesine uyan ve hiçbir kümeye girmeyen kayıtları sayar (yalnızca sayı)."""

    def test_toplayici_kayit_kumelerini_sayar(self):
        path = os.path.join(self.tmp.name, "kaynak.db")
        db = sqlite3.connect(path)
        db.executescript("CREATE TABLE musteri (id INTEGER PRIMARY KEY, tur TEXT, sehir TEXT);")
        db.executemany("INSERT INTO musteri (tur, sehir) VALUES (?,?)",
                       [("kurumsal" if i < 8 else "bireysel" if i < 26 else None, "Ankara") for i in range(30)])
        db.commit()
        db.close()
        col, key = self.collector()
        cfg = self.config("sqlite", {"path": path, "schema": "app"})
        self.assertEqual(self.run_collector(key, "gonder", "--ayar", cfg)[0], 0)
        table = self.tables()["musteri"]
        cols = {c["name"]: c["id"] for c in self.ok("GET", f"/data_tables/{table['id']}/context")["columns"]}
        author = self.make(user="yazar")
        terms = {}
        for name in ("Kurumsal müşteri", "Bireysel müşteri", "Kamu müşterisi"):
            terms[name] = self.ok("POST", "/glossary_terms", {"name": name, "definition": f"{name} tanımı"}, app=author)["id"]
            self.ok("POST", f"/glossary_terms/{terms[name]}/submit", {}, app=author)
            self.ok("POST", f"/glossary_terms/{terms[name]}/approve", {})
        sets = {}
        for name, value in (("Kurumsal müşteri", "kurumsal"), ("Bireysel müşteri", "bireysel"), ("Kamu müşterisi", "kamu")):
            sets[value] = self.ok("POST", "/term_record_sets", {"term_id": terms[name], "table_id": table["id"],
                                                                "conditions_json": json.dumps([{"column_id": cols["tur"],
                                                                                                "operator": "in",
                                                                                                "values": [value]}])})
        status, plan = self.as_collector(key, "GET", "/collector/quality")
        self.assertEqual(status, 200, plan)
        self.assertEqual([(p["table"], len(p["sets"])) for p in plan["record_sets"]], [("musteri", 3)])
        self.assertEqual(plan["record_sets"][0]["sets"][0]["conditions"][0]["column"], "tur")
        code, lines = self.run_collector(key, "gonder", "--ayar", cfg)
        self.assertEqual(code, 0, lines)
        self.assertTrue(any("kayıt kümesi sayıldı" in x for x in lines), lines)
        got = {k: self.ok("GET", f"/term_record_sets/{v['id']}")["matched_count"] for k, v in sets.items()}
        self.assertEqual(got, {"kurumsal": 8, "bireysel": 18, "kamu": 0})
        t = self.ok("GET", f"/data_tables/{table['id']}")
        self.assertEqual((t["unmapped_count"], t["unmapped_total"]), (4, 30))
        empty = checks(self)["record_sets_empty"]
        self.assertEqual([x["id"] for x in empty["items"]], [sets["kamu"]["id"]])
        # yalnızca sayı kabul edilir; okunamayan tablo diğerlerini bozmaz
        status, out = self.as_collector(key, "POST", "/collector/quality", {"results": [], "record_counts": [
            {"schema": "app", "table": "musteri", "total": "x", "covered": 1, "sets": {}},
            {"schema": "app", "table": "yok", "error": "no such table"}]})
        self.assertEqual((status, out.get("record_counts")), (200, 0))
        self.assertEqual(self.ok("GET", f"/data_tables/{table['id']}")["unmapped_count"], 4)
        self.assertEqual(self.call("PATCH", f"/term_record_sets/{sets['kamu']['id']}", {"matched_count": 5})[0], 400)


class EtkiAnalizi(SoyBase):
    """VY-AN-25, 35, 36: kayıt kümesiyle bağlı terim, değişen tablonun ve terimlerin sorumluları, etki bildirimi kaydı,
    yanıt ve takibi."""

    def chain(self):
        for src, dst in (("KNA1.KUNNR", "dim_musteri.musteri_no"), ("dim_musteri.musteri_no", "satis_ozet.musteri_no")):
            self.assertEqual(self.edge(src, dst)[0], 201)

    def term(self, name, **fields):
        author = self.make(user="yazar")
        tid = self.ok("POST", "/glossary_terms", {"name": name, "definition": f"{name} tanımı", **fields}, app=author)["id"]
        self.ok("POST", f"/glossary_terms/{tid}/submit", {}, app=author)
        self.ok("POST", f"/glossary_terms/{tid}/approve", {})
        return tid

    def test_kayit_kumesi_terimi_ve_sorumlular(self):
        self.chain()
        self.ok("PATCH", f"/data_tables/{self.t['KNA1']}", {"owner": "sap.sahibi", "steward": "sap.yoneticisi",
                                                            "custodian": "sap.teknik"})
        kurumsal = self.term("Kurumsal müşteri", owner="terim.sahibi", steward="terim.yoneticisi")
        self.ok("POST", "/term_record_sets", {"term_id": kurumsal, "table_id": self.t["dim_musteri"], "conditions_json":
                                              json.dumps([{"column_id": self.c["dim_musteri.ad"], "operator": "prefix",
                                                           "values": ["A.Ş"]}])})
        r = self.ok("GET", f"/data_tables/{self.t['KNA1']}/impact")
        term = next(t for t in r["terms"] if t["id"] == kurumsal)
        self.assertEqual((term["via"], term["via_label"]), ("kayıt kümesi", "Kayıt kümesi"))
        people = {p["person"]: p["roles"] for p in r["people"]}
        self.assertIn("Değişen tablonun veri sahibi", people["sap.sahibi"])
        self.assertIn("Değişen tablonun veri yöneticisi", people["sap.yoneticisi"])
        self.assertIn("Değişen tablonun teknik sorumlusu", people["sap.teknik"])
        self.assertIn("Terim sahibi", people["terim.sahibi"])
        self.assertIn("Terim veri yöneticisi", people["terim.yoneticisi"])

    def test_etki_bildirimi_kaydi_yanit_ve_takip(self):
        self.chain()
        self.ok("PATCH", f"/data_tables/{self.t['satis_ozet']}", {"owner": "rapor.sahibi"})
        self.ok("PATCH", f"/data_tables/{self.t['dim_musteri']}", {"owner": "dwh.sahibi"})
        self.email_on("rapor.sahibi", "dwh.sahibi", "dev")
        self.assertEqual(self.call("POST", f"/data_tables/{self.t['KNA1']}/impact/notify",
                                   {"note": "KUNNR 12 haneye çıkıyor", "planned_on": "12.01.2027"})[0], 400)
        r = self.ok("POST", f"/data_tables/{self.t['KNA1']}/impact/notify",
                    {"note": "KUNNR 12 haneye çıkıyor", "column_id": self.c["KNA1.KUNNR"], "planned_on": day(-1),
                     "change_ref": "DEG-2026-114"})
        notice = self.ok("GET", f"/impact_notices/{r['notice']['id']}")
        self.assertTrue(notice["code"].startswith("ETB-"))
        self.assertEqual((notice["status"], notice["change_ref"], notice["created_by"]), ("planned", "DEG-2026-114", "dev"))
        self.assertEqual(sorted(json.loads(notice["people_json"])), ["dwh.sahibi", "rapor.sahibi"])
        self.assertIn(notice["code"], self.notes("catalog.impact")[0]["subject"])
        # alıcılar İşlerim'de görür ve yanıtlar; itiraz gerekçe ister ve gönderene iletilir
        rapor, dwh = self.make(role="UNIT_USER", user="rapor.sahibi"), self.make(role="UNIT_USER", user="dwh.sahibi")
        self.assertEqual([x["id"] for x in self.ok("GET", "/my-work", app=rapor)["impact_responses"]], [notice["id"]])
        self.assertEqual(self.call("POST", f"/impact_notices/{notice['id']}/respond", {"response": "ack"})[0], 403)
        self.assertEqual(self.call("POST", f"/impact_notices/{notice['id']}/respond", {"response": "objection",
                                                                                         "comment": "kısa"}, app=dwh)[0], 400)
        self.ok("POST", f"/impact_notices/{notice['id']}/respond", {"response": "ack"}, app=rapor)
        out = self.ok("POST", f"/impact_notices/{notice['id']}/respond",
                      {"response": "objection", "comment": "Aylık satış raporu 10 haneli koda göre birleştiriyor"}, app=dwh)
        self.assertEqual(out["counts"], {"ack": 1, "objection": 1})
        self.assertEqual(self.ok("GET", "/my-work", app=rapor)["impact_responses"], [])
        self.assertEqual([n["username"] for n in self.notes("catalog.impact_followup")], ["dev"])
        ctx = self.ok("GET", f"/data_tables/{self.t['KNA1']}/impact")
        self.assertEqual(ctx["notices"][0]["id"], notice["id"])
        with self.db() as db:
            with self.assertRaises(Exception):
                db.execute("UPDATE tdr_impact_notice_responses SET comment='x'")
        # takvimde görünür
        events = self.ok("GET", f"/calendar?from={day(-3)}&to={day(3)}&types=impact_planned")["events"]
        self.assertEqual([e["id"] for e in events], [notice["id"]])
        # planlanan tarihte katalogda değişiklik görülünce "gerçekleşti"; görülmezse süre sonunda "değişiklik görülmedi"
        other = self.ok("POST", f"/data_tables/{self.t['VBAK']}/impact/notify",
                        {"note": "VBAK yeniden düzenlenecek", "planned_on": day(-8)})["notice"]["id"]
        changed = soy_catalog(("SAPHANADB", "KNA1", "table", ["KUNNR", "NAME1", "STCD1"]),
                              ("SAPHANADB", "VBAK", "table", ["VBELN", "KUNNR", "NETWR"]))
        changed["tables"][0]["columns"][0]["data_type"] = "nvarchar"          # KUNNR tipi değişti
        self.ok("POST", f"/data_sources/{self.src['SAP S/4HANA']}/import",
                {"filename": "k2.json", "content_base64": b64(json.dumps(changed))})
        with self.db() as db:
            sent = lineage.impact_followup(db, self.app)
        self.assertEqual(self.ok("GET", f"/impact_notices/{notice['id']}")["status"], "realized")
        self.assertEqual(self.ok("GET", f"/impact_notices/{other}")["status"], "not_observed")
        self.assertEqual(len(audits(self, "IMPACT_FOLLOWUP")), 2)
        self.assertEqual(sent, 2)
        self.assertEqual(self.call("PATCH", f"/impact_notices/{other}", {"planned_on": day(5)})[0], 409)
        self.assertEqual(self.call("PATCH", f"/impact_notices/{other}", {"status": "planned"})[0], 400)


class SoyKutuguTazeligi(SoyBase):
    """VY-AN-33, 34, 37: eskimiş OpenLineage bağlantısı, her alımın denetim izi, kök neden görünümü."""

    def test_eskimis_baglanti_ve_her_alimin_denetim_izi(self):
        out = self.ok("POST", f"/data_sources/{self.src['Veri Ambarı']}/collectors", {"connector": "openlineage"})
        bearer = {"Authorization": f"Bearer {out['key']}"}
        event = {"eventType": "COMPLETE", "eventTime": "2026-11-15T02:00:00Z", "producer": "https://ornek.test/airflow",
                 "run": {"runId": "r1"}, "job": {"namespace": "airflow", "name": "yukleme"},
                 "inputs": [{"namespace": "postgres://dwh:5432", "name": "dwh.dwh.fct_satis"}],
                 "outputs": [{"namespace": "postgres://dwh:5432", "name": "dwh.mart.satis_ozet"}]}
        first = self.ok("POST", "/collector/openlineage", event, headers=bearer)
        self.assertEqual(first["edges_new"], 1)
        again = self.ok("POST", "/collector/openlineage", event, headers=bearer)       # yeni bağlantı yok
        self.assertEqual(again["edges_new"], 0)
        logs = audits(self, "LINEAGE")
        self.assertEqual(len(logs), 2)
        self.assertEqual(json.loads(logs[1]["changes_json"])["edges_seen"], 1)
        self.assertEqual(checks(self)["lineage_stale"]["count"], 0)
        with self.db() as db:
            db.execute("UPDATE tdr_lineage_edges SET last_seen_at=? WHERE method='openlineage'", (ago(days=100),))
        self.assertEqual(checks(self)["lineage_stale"]["count"], 1)
        setpol(self, "datagov.lineage_stale_days", 180)
        self.assertEqual(checks(self)["lineage_stale"]["count"], 0)

    def test_kok_neden_yukari_akis_kalitesi(self):
        setpol(self, "datagov.dq_manual_evidence", False)
        for src, dst in (("KNA1.KUNNR", "dim_musteri.musteri_no"), ("dim_musteri.musteri_no", "satis_ozet.musteri_no")):
            self.assertEqual(self.edge(src, dst)[0], 201)
        bad = self.ok("POST", "/dq_rules", {"table_id": self.t["KNA1"], "column_id": self.c["KNA1.KUNNR"],
                                            "rule_type": "not_null", "params_json": "{}"})["id"]
        self.ok("POST", f"/dq_rules/{bad}/results", {"checked": 100, "failed": 30})
        up = self.ok("GET", f"/data_tables/{self.t['satis_ozet']}/upstream-quality")
        self.assertEqual([(i["name"], i["depth"], i["state"]) for i in up["items"]],
                         [("dim_musteri", 1, "none"), ("KNA1", 2, "fail")])
        self.assertEqual((up["failing"], up["items"][1]["failing_rules"][0]["id"]), (1, bad))
        self.assertEqual(self.ok("GET", f"/data_tables/{self.t['KNA1']}/upstream-quality"), {"items": [], "failing": 0})


class Toplayicilar(ToplayiciBase):
    """VY-AN-28, 30, 31, 32: anahtar yaşı, bağlayıcı değişmez, sunucu sabitleme, ölçüm kayıtlarının saklanması."""

    def test_anahtar_yasi_ve_baglayici_degismez(self):
        col, key = self.collector(name="Gece toplayıcısı")
        custodian = self.make(role="UNIT_USER", user="uygulama.ekibi")
        self.assertFalse(self.ok("GET", f"/data_collectors/{col['id']}/context")["state"]["key"]["old"])
        with self.db() as db:
            db.execute("UPDATE tdr_data_collectors SET key_created_at=? WHERE id=?", (ago(days=400), col["id"]))
        st = self.ok("GET", f"/data_collectors/{col['id']}/context")["state"]["key"]
        self.assertEqual((st["old"], st["limit"], st["days"]), (True, 365, 400))
        self.assertEqual([x["id"] for x in checks(self)["collector_keys_old"]["items"]], [col["id"]])
        self.assertIn("anahtar 400 günlük", self.ok("GET", "/my-work", app=custodian)["collectors_attention"][0]["title"])
        self.ok("POST", f"/data_collectors/{col['id']}/rotate-key", {})
        self.assertEqual(checks(self)["collector_keys_old"]["count"], 0)
        status, body = self.call("PATCH", f"/data_collectors/{col['id']}", {"connector": "openlineage"})
        self.assertEqual(status, 400, body)
        self.assertEqual(self.ok("GET", f"/data_collectors/{col['id']}")["connector"], "sqlite")

    def test_sunucu_sabitlenir_ve_degisince_isaretlenir(self):
        self.email_on("uygulama.ekibi", "veri.yoneticisi")
        col, key = self.collector()

        def report(host):
            status, out = self.as_collector(key, "POST", "/collector/status", {"result": "error", "message": "Bağlantı yok",
                                                                               "client": {"host": host, "version": "1"}})
            self.assertEqual(status, 200, out)
        report("sunucu-a")
        got = self.ok("GET", f"/data_collectors/{col['id']}")
        self.assertEqual((got["expected_host"], got["unexpected_host"]), ("sunucu-a", None))
        report("sunucu-a")
        self.assertEqual(self.notes("collector.host_changed"), [])
        report("sunucu-b")
        got = self.ok("GET", f"/data_collectors/{col['id']}")
        self.assertEqual((got["expected_host"], got["unexpected_host"]), ("sunucu-a", "sunucu-b"))
        self.assertTrue(self.ok("GET", f"/data_collectors/{col['id']}/context")["state"]["host_changed"])
        sent = self.notes("collector.host_changed")
        self.assertTrue({"uygulama.ekibi", "veri.yoneticisi"} <= {n["username"] for n in sent})
        self.assertIn("sunucu-b", sent[0]["body"])
        report("sunucu-b")                                                        # aynı sunucu yeniden bildirilmez
        self.assertEqual(len(self.notes("collector.host_changed")), len(sent))
        self.assertEqual([x["id"] for x in checks(self)["collector_host_changed"]["items"]], [col["id"]])
        events = self.ok("GET", f"/data_collectors/{col['id']}/context")["events"]
        self.assertIn("Beklenmeyen sunucu: sunucu-b", events[0]["message"])
        self.assertEqual(self.call("PATCH", f"/data_collectors/{col['id']}", {"unexpected_host": None})[0], 400)
        self.ok("PATCH", f"/data_collectors/{col['id']}", {"expected_host": "sunucu-b"})        # taşıma kabul edildi
        got = self.ok("GET", f"/data_collectors/{col['id']}")
        self.assertEqual((got["expected_host"], got["unexpected_host"]), ("sunucu-b", None))
        self.assertEqual(checks(self)["collector_host_changed"]["count"], 0)

    def test_olcum_kayitlari_ozetlenip_arsivlenir(self):
        col, _ = self.collector()
        other, _ = self.collector(name="İkinci")
        with self.db() as db:
            base = db.execute("SELECT COUNT(*) AS n FROM tdr_collector_events").fetchone()["n"]
            for cid, when in ((col["id"], ago(days=500)), (col["id"], ago(days=400)), (col["id"], ago(days=1)),
                              (other["id"], ago(days=600))):
                db.execute("INSERT INTO tdr_collector_events (collector_id, kind, message, created_at) VALUES (?,?,?,?)",
                           (cid, "error", "Sentetik ölçüm", when))
        with self.db() as db:
            out = collection.purge(db, "collector_events", 365)
        self.assertEqual(out["rows"], 2)                     # diğer toplayıcının tek (en yeni) kaydı korunur
        with self.db() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) AS n FROM tdr_collector_events").fetchone()["n"], base + 2)
            archive = dict(db.execute("SELECT * FROM tdr_telemetry_archives").fetchone())
            self.assertEqual(db.execute("SELECT COUNT(*) AS n FROM tdr_purge_windows").fetchone()["n"], 0)
        summary = json.loads(archive["summary_json"])
        self.assertEqual((archive["kind"], archive["row_count"], summary[0]["collector_id"], summary[0]["rows"]),
                         ("collector_events", 2, col["id"], 2))
        self.assertEqual(str(audits(self, "PURGE")[0]["object_id"]), str(archive["id"]))
        with self.db() as db:                                 # saklama penceresi dışında silme yine engellenir
            with self.assertRaises(Exception):
                db.execute("DELETE FROM tdr_collector_events")
        with self.db() as db:
            with self.assertRaises(Exception):
                db.execute("UPDATE tdr_telemetry_archives SET row_count=0")
        tel = self.ok("GET", "/datagov/telemetry")
        self.assertEqual({k["kind"] for k in tel["kinds"]}, set(collection.RETENTION))
        self.assertEqual(tel["archives"][0]["row_count"], 2)
        self.assertEqual(self.ok("GET", f"/telemetry_archives/{archive['id']}")["kind"], "collector_events")
        # günlük görev politikadaki süreyi kullanır; bir türün hatası diğerlerini durdurmaz
        setpol(self, "datagov.telemetry_retention_days", {**collection.DEFAULT_POLICIES[
            "datagov.telemetry_retention_days"][0], "collector_events": 90})
        with self.db() as db:
            db.execute("INSERT INTO tdr_collector_events (collector_id, kind, message, created_at) VALUES (?,?,?,?)",
                       (col["id"], "error", "Sentetik", ago(days=120)))
            db.execute("INSERT INTO tdr_collector_events (collector_id, kind, message, created_at) VALUES (?,?,?,?)",
                       (col["id"], "error", "Sentetik", ago(hours=1)))
            self.assertEqual(collection.telemetry_retention(db, self.app), 0)
        latest = self.ok("GET", "/datagov/telemetry")["archives"]
        self.assertEqual([(a["kind"], a["row_count"]) for a in latest], [("collector_events", 1), ("collector_events", 2)])


class KaliteKurallari(KaliteBase):
    """VY-AN-39, 41, 42: bulgu termini politikası, düzelme sinyali, elle sonuçta kanıt ve dört göz."""

    def test_termin_politikadan_ve_dogrulayici(self):
        setpol(self, "datagov.dq_finding_due_days", {"critical": 3, "high": 7, "medium": 20, "low": 40})
        rid = self.rule("musteri", "eposta", severity="high")
        r = self.result(rid, checked=10, failed=5)
        self.assertEqual(self.ok("GET", f"/findings/{r['finding_id']}")["due_date"][:10], day(7))
        self.assertEqual(self.ok("GET", f"/grc_actions/{r['action_id']}")["due_date"][:10], day(7))
        pol = self.ok("GET", "/policies?code=datagov.dq_finding_due_days")[0]
        for bad in ({"critical": 30, "high": 7, "medium": 20, "low": 40}, {"critical": 3}, {"critical": 0, "high": 7,
                                                                                            "medium": 20, "low": 40}):
            self.assertEqual(self.call("PATCH", f"/policies/{pol['id']}", {"value_json": json.dumps(bad),
                                                                            "change_reason": "Sentetik geçersiz değer"})[0], 400)

    def test_duzelme_sinyali_bulguyu_kapatmaz(self):
        rid = self.rule("musteri", "eposta", severity="medium")
        fid = self.result(rid, checked=10, failed=5)["finding_id"]
        self.result(rid, checked=10, failed=0)
        self.result(rid, checked=10, failed=0)
        finding = self.ok("GET", f"/findings/{fid}")
        self.assertEqual(finding["status"], "open")
        self.assertIn("art arda 2 kez geçti", finding["description"])
        self.assertEqual(self.ok("GET", f"/dq_rules/{rid}")["pass_streak"], 2)
        self.result(rid, checked=10, failed=4)
        self.assertNotIn("Düzelme sinyali", self.ok("GET", f"/findings/{fid}")["description"] or "")
        self.assertEqual(self.ok("GET", f"/dq_rules/{rid}")["pass_streak"], 0)

    def test_elle_sonuc_kanit_ve_dort_goz(self):
        setpol(self, "datagov.dq_manual_evidence", True)
        setpol(self, "datagov.dq_manual_four_eyes", True)
        self.email_on("veri.sahibi", "dev")
        evidence = self.ok("POST", "/evidence", {"title": "E-posta tamlığı sorgu çıktısı"})["id"]
        old = self.ok("POST", "/evidence", {"title": "Eski çıktı", "status": "expired"})["id"]
        plain = self.rule("musteri", "eposta", owner="veri.sahibi")
        self.assertEqual(self.call("POST", f"/dq_rules/{plain}/results", {"checked": 10, "failed": 0})[0], 400)
        self.assertEqual(self.call("POST", f"/dq_rules/{plain}/results", {"checked": 10, "failed": 0,
                                                                           "evidence_id": old})[0], 400)
        self.assertEqual(self.call("POST", f"/dq_rules/{plain}/results", {"checked": 10, "failed": 0}, headers=MCP)[0], 403)
        r = self.result(plain, checked=10, failed=0, evidence_id=evidence)               # kontrole bağlı değil: doğrudan
        self.assertEqual(r["result"], "pass")
        ctx = self.ok("GET", f"/dq_rules/{plain}/context")
        self.assertEqual(ctx["results"][0]["evidence_code"], self.ok("GET", f"/evidence/{evidence}")["code"])
        control = self.ok("POST", "/controls", {"name": "Müşteri e-posta tamlığı", "owner": "kontrol.sahibi",
                                                "execution_mode": "automatic", "criticality": "high"})["id"]
        rid = self.rule("musteri", "tckn", control_id=control, owner="veri.sahibi")
        out = self.result(rid, checked=10, failed=3, evidence_id=evidence)
        self.assertEqual(out, {"rule": self.ok("GET", f"/dq_rules/{rid}")["code"], "pending": True})
        self.assertEqual(self.ok("GET", f"/executions?control_id={control}"), [])
        self.assertEqual(self.call("POST", f"/dq_rules/{rid}/results", {"checked": 10, "failed": 0,
                                                                         "evidence_id": evidence})[0], 409)
        ctx = self.ok("GET", f"/dq_rules/{rid}/context")
        self.assertEqual((ctx["pending_result"]["failed"], ctx["can_confirm"], ctx["four_eyes"]), (3, False, True))
        self.assertEqual(self.call("POST", f"/dq_rules/{rid}/results/confirm", {"decision": "approve"})[0], 403)
        self.assertIn("veri.sahibi", {n["username"] for n in self.notes("dq.confirm")})
        second = self.make(user="veri.sahibi")
        self.assertEqual([x["id"] for x in self.ok("GET", "/my-work", app=second)["dq_to_confirm"]], [rid])
        self.assertTrue(self.ok("GET", f"/dq_rules/{rid}/context", app=second)["can_confirm"])
        self.assertEqual(self.call("POST", f"/dq_rules/{rid}/results/confirm", {"decision": "reject", "note": "x"},
                                   app=second)[0], 400)
        self.ok("POST", f"/dq_rules/{rid}/results/confirm", {"decision": "reject", "note": "Sorgu yanlış tabloda"}, app=second)
        self.assertTrue(any(n["username"] == "dev" and "geri çevrildi" in n["subject"] for n in self.notes("dq.confirm")))
        self.assertIsNone(self.ok("GET", f"/dq_rules/{rid}/context")["pending_result"])
        self.result(rid, checked=10, failed=3, evidence_id=evidence)
        done = self.ok("POST", f"/dq_rules/{rid}/results/confirm", {"decision": "approve"}, app=second)
        self.assertEqual(done["result"], "fail")
        res = self.ok("GET", f"/dq_rules/{rid}/context")["results"][0]
        self.assertEqual((res["created_by"], res["confirmed_by"], res["evidence_id"]), ("dev", "veri.sahibi", evidence))
        execs = self.ok("GET", f"/executions?control_id={control}")
        self.assertEqual(len(execs["items"] if isinstance(execs, dict) else execs), 1)
        self.assertEqual(len(audits(self, "DQ_RESULT_CONFIRM")), 1)


class KuralKapatma(TanimBase):
    """VY-AN-43: kural durumu gerekçeyle değişir; CDE terimine bağlı kuralı terimin sahibi veya yönetici kapatır."""

    def test_cde_kuralini_terim_sahibi_kapatir(self):
        tid = self.term("Vergi kimlik numarası", criticality_id=self.levels["Kritik"]["id"], owner="terim.sahibi")
        self.link(tid, "KNA1.STCD1")
        rid = self.ok("POST", "/dq_rules", {"table_id": self.t["KNA1"], "column_id": self.c["KNA1.STCD1"],
                                            "rule_type": "not_null", "params_json": "{}", "status": "active"})["id"]
        self.assertEqual(self.ok("GET", f"/dq_rules/{rid}/context")["cde_term"]["id"], tid)
        status, body = self.call("PATCH", f"/dq_rules/{rid}", {"status": "draft"})
        self.assertEqual(status, 400, body)
        steward = self.make(role="UNIT_USER", user="veri.yoneticisi", units=str(self.unit))
        status, body = self.call("PATCH", f"/dq_rules/{rid}", {"status": "retired", "status_reason": "Kolon artık kullanılmıyor"},
                                 app=steward)
        self.assertEqual(status, 403, body)
        self.assertIn("kritik veri öğesi", body["error"])
        self.ok("PATCH", f"/dq_rules/{rid}", {"name": "Ad değişikliği gerekçe istemez"}, app=steward)
        owner = self.make(role="UNIT_USER", user="terim.sahibi", units=str(self.unit))
        got = self.ok("PATCH", f"/dq_rules/{rid}", {"status": "retired", "status_reason": "Kolon artık kullanılmıyor"},
                      app=owner)
        self.assertEqual((got["status"], got["status_reason"]), ("retired", "Kolon artık kullanılmıyor"))


class Gostergeler(TanimBase):
    """VY-AN-46, 47: veri alanı kırılımı, alan hedefi, günlük anlık görüntü ve hedefin altına düşme bildirimi."""

    def test_veri_alani_kirilimi_ve_hedef(self):
        self.ok("PATCH", f"/data_tables/{self.t['KNA1']}", {"business_name": "Müşteri", "classification": "internal"})
        code = self.ok("GET", f"/data_domains/{self.dom}")["code"]
        dk = self.ok("GET", "/datagov/overview")["domain_kpis"]
        mine = next(d for d in dk["domains"] if d["id"] == self.dom)
        self.assertEqual(set(mine["items"]), set(data_policy.DOMAIN_KPIS))
        self.assertEqual((mine["tables"], mine["items"]["owned_tables"]["value"], mine["items"]["cataloged_tables"]["numerator"]),
                         (3, 100.0, 1))
        self.assertEqual(mine["items"]["cataloged_tables"]["target"], 80)
        setpol(self, "datagov.kpi_domain_targets", {code: {"cataloged_tables": 30}})
        mine = next(d for d in self.ok("GET", "/datagov/overview")["domain_kpis"]["domains"] if d["id"] == self.dom)
        self.assertEqual((mine["items"]["cataloged_tables"]["target"], mine["items"]["cataloged_tables"]["status"]), (30, "good"))
        pol = self.ok("GET", "/policies?code=datagov.kpi_domain_targets")[0]
        for bad in ({code: {"yok": 10}}, {code: {"owned_tables": 120}}, [1]):
            self.assertEqual(self.call("PATCH", f"/policies/{pol['id']}", {"value_json": json.dumps(bad),
                                                                            "change_reason": "Sentetik geçersiz değer"})[0], 400)
        with self.db() as db:
            data_policy.snapshot_domains(db)
            data_policy.snapshot_domains(db)                       # aynı gün ikinci kez yazılmaz
            n = db.execute("SELECT COUNT(*) AS n FROM tdr_datagov_domain_kpi_snapshots WHERE domain_id=?", (self.dom,))
            self.assertEqual(n.fetchone()["n"], len(data_policy.DOMAIN_KPIS))
        with self.db() as db:
            with self.assertRaises(Exception):
                db.execute("UPDATE tdr_datagov_domain_kpi_snapshots SET value=0")

    def test_hedefin_altina_dusen_gosterge_bildirilir(self):
        self.email_on("yonetisim", "veri.sahibi", "veri.yoneticisi")
        setpol(self, "datagov.kpi_alert_users", ["yonetisim"])
        yesterday = day(-1)
        with self.db() as db:
            for kpi in data_policy.KPI_KEYS:
                db.execute("INSERT INTO tdr_datagov_kpi_snapshots (day, kpi, numerator, denominator, value, created_at) "
                           "VALUES (?,?,?,?,?,?)", (yesterday, kpi, 1, 1, 100.0, ago(days=1)))
            for kpi in data_policy.DOMAIN_KPIS:
                db.execute("INSERT INTO tdr_datagov_domain_kpi_snapshots (day, domain_id, kpi, numerator, denominator, value, "
                           "created_at) VALUES (?,?,?,?,?,?,?)", (yesterday, self.dom, kpi, 1, 1, 100.0, ago(days=1)))
            self.assertGreaterEqual(data_policy.kpi_snapshot(db, self.app), 2)
        notes = self.notes("datagov.kpi_bad")
        self.assertIn("yonetisim", {n["username"] for n in notes})
        domain = [n for n in notes if n["username"] in ("veri.sahibi", "veri.yoneticisi")]
        self.assertEqual({n["username"] for n in domain}, {"veri.sahibi", "veri.yoneticisi"})
        self.assertIn("Müşteri veri alanında", domain[0]["subject"])
        with self.db() as db:                                     # aynı gün yeniden çalışınca yinelenmez
            data_policy.kpi_snapshot(db, self.app)
        self.assertEqual(len(self.notes("datagov.kpi_bad")), len(notes))
        pol = self.ok("GET", "/policies?code=datagov.kpi_alert_users")[0]
        self.assertEqual(self.call("PATCH", f"/policies/{pol['id']}", {"value_json": json.dumps("yonetisim"),
                                                                        "change_reason": "Sentetik geçersiz değer"})[0], 400)

    def email_on(self, *users):
        self.ok("POST", "/integrations/save", {"kind": "email", "enabled": 1, "settings": {
            "host": "smtp.ornek.test", "port": 587, "security": "starttls", "sender": "grc@ornek.test"}})
        with self.db() as db:
            for u in users:
                db.execute("INSERT INTO users (username, email, display_name, is_active, created_at) VALUES (?,?,?,1,?)",
                           (u, f"{u}@ornek.test", u, "2026-01-01T00:00:00+00:00"))

    def notes(self, event):
        with self.db() as db:
            return [dict(r) for r in db.execute("SELECT username, subject, body FROM tdr_notifications WHERE event=? "
                                                "ORDER BY id", (event,)).fetchall()]


class Parametreler(Base):
    """K-071 parametrelerinin doğrulayıcıları ve varsayılanları."""

    def test_yeni_parametreler_varsayilan_ve_dogrulayici(self):
        from tedarik.modules.core import POLICY_RULES
        codes = {"datagov.catalog_stale_days": 90, "datagov.ownership_attest_months": 12, "datagov.lineage_stale_days": 90,
                 "datagov.impact_followup_days": 7, "datagov.collector_key_max_days": 365,
                 "datagov.dq_finding_due_days": {"critical": 15, "high": 30, "medium": 60, "low": 90},
                 "datagov.dq_manual_evidence": True, "datagov.dq_manual_four_eyes": True, "datagov.kpi_domain_targets": {},
                 "datagov.kpi_alert_users": []}
        for code, default in codes.items():
            row = self.ok("GET", f"/policies?code={code}")[0]
            self.assertEqual(json.loads(row["value_json"]), default, code)
            self.assertIn(code, POLICY_RULES)
        telemetry = json.loads(self.ok("GET", "/policies?code=datagov.telemetry_retention_days")[0]["value_json"])
        self.assertEqual(set(telemetry), set(collection.RETENTION))
        for code, bad in (("datagov.catalog_stale_days", 0), ("datagov.ownership_attest_months", 61),
                          ("datagov.lineage_stale_days", "çok"), ("datagov.impact_followup_days", 91),
                          ("datagov.collector_key_max_days", 10), ("datagov.dq_manual_evidence", "evet"),
                          ("datagov.telemetry_retention_days", {"collector_events": 30})):
            pol = self.ok("GET", f"/policies?code={code}")[0]
            self.assertEqual(self.call("PATCH", f"/policies/{pol['id']}", {"value_json": json.dumps(bad),
                                                                            "change_reason": "Sentetik geçersiz değer"})[0],
                             400, code)


if __name__ == "__main__":
    import unittest
    unittest.main()
