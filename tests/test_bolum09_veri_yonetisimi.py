"""Bölüm 09 (veri yönetişimi) açık [Risk] noktaları, K-058: tablo ve kolon yalnızca içe aktarımla oluşur (VY-AN-01);
elle içe aktarımda ve toplayıcıda ortak toplu kaldırma denetimi — küçük kaynak, tablo ve kolon oranı, ön izlemede uyarı,
içe aktarımda onay (VY-AN-02, VY-AN-29); etkin sahip/yönetici tek tanım: ekran, liste süzgeci, gösterge ve sağlık kontrolü
derin veri alanı hiyerarşisinde aynı sonucu verir (VY-AN-09); kullanımda terimi olan kritiklik seviyesinin CDE, kalite
kuralı zorunluluğu ve gözden geçirme sıklığı dört gözle değişir, onayda etkilenen terimlerde sürüm oluşur (VY-AN-19);
toplayıcı sonucunda örnekleme işareti ve oranı (VY-AN-40); gösterge anlık görüntüsünü yalnızca günlük görev yazar
(VY-AN-44). Test verisi sentetiktir."""
import base64
import json
import os
import random
import sqlite3
from datetime import date

from test_tedarik import Base
from test_toplayici import AppClient, tckn
from test_veri_tanimlari import TanimBase
from tedarik import collector, dq_sql
from tedarik.modules import data_policy

COLS = ("id", "ad", "eposta", "tarih")


def catalog(*tables, schema="APP"):
    """[(tablo, kolonlar)] -> içe aktarım dosyası içeriği (base64)."""
    body = {"format": "tedarik.catalog.v1", "tables": [
        {"schema": schema, "name": name, "columns": [{"name": c, "data_type": "VARCHAR"} for c in cols]}
        for name, cols in tables]}
    return base64.b64encode(json.dumps(body).encode()).decode()


class KaldirmaBase(Base):
    def setUp(self):
        super().setUp()
        self.sid = self.ok("POST", "/data_sources", {"name": "Bayi Uygulaması", "platform": "postgresql",
                                                     "steward": "veri.yoneticisi", "custodian": "uygulama.ekibi"})["id"]

    def imp(self, *tables, expect=200, **body):
        status, out = self.call("POST", f"/data_sources/{self.sid}/import",
                                {"filename": "katalog.json", "content_base64": catalog(*tables), **body})
        self.assertEqual(status, expect, out)
        return out

    def active(self):
        return sorted(t["name"] for t in self.ok("GET", f"/datagov/tables?source_id={self.sid}")["items"])

    def columns(self, table):
        tid = next(t["id"] for t in self.ok("GET", f"/datagov/tables?source_id={self.sid}")["items"] if t["name"] == table)
        return sorted(c["name"] for c in self.ok("GET", f"/data_tables/{tid}/context")["columns"] if c["status"] == "active")

    def audits(self, method):
        with self.db() as db:
            return [json.loads(r["changes_json"] or "{}") for r in db.execute(
                "SELECT changes_json FROM tdr_audit_log WHERE method=? AND object_type='data_sources' AND object_id=? "
                "ORDER BY id", (method, str(self.sid))).fetchall()]


class YalnizIceAktarim(KaldirmaBase):
    def test_tablo_ve_kolon_genel_uctan_olusturulamaz(self):            # VY-AN-01
        self.imp(("musteri", COLS))
        status, _ = self.call("POST", "/data_tables", {"source_id": self.sid, "schema_name": "APP", "name": "elle_tablo"})
        self.assertIn(status, (404, 405))
        tid = self.ok("GET", f"/datagov/tables?source_id={self.sid}")["items"][0]["id"]
        status, _ = self.call("POST", "/data_columns", {"table_id": tid, "name": "elle_kolon"})
        self.assertIn(status, (404, 405))
        self.assertEqual(self.active(), ["musteri"])
        self.assertEqual(self.columns("musteri"), sorted(COLS))
        # iş bilgisi düzenlemesi sürer
        self.assertEqual(self.ok("PATCH", f"/data_tables/{tid}", {"owner": "veri.sahibi"})["owner"], "veri.sahibi")
        res = self.ok("GET", "/metadata")["resources"]
        for name in ("data_tables", "data_columns"):
            self.assertNotIn("create", res[name]["api"])


class ElleIceAktarimEsigi(KaldirmaBase):
    def test_kucuk_kaynak_tablo_orani_onizleme_ve_onay(self):          # VY-AN-02, VY-AN-29 (tablo)
        self.imp(*[(f"T{i}", COLS) for i in range(1, 5)])
        # tek tablo kaldırma en az iki tablo koşulunun altında: uyarısız
        out = self.imp(*[(f"T{i}", COLS) for i in range(1, 4)], scope="full")
        self.assertIsNone(out["removal_guard"])
        self.assertEqual(self.active(), ["T1", "T2", "T3"])
        # 3 etkin tablodan 2'si (%67) kaldırılacak: ön izleme uyarır, veri değişmez
        prev = self.imp(("T1", COLS), scope="full", dry_run=True)
        self.assertEqual(prev["removal_guard"]["tables"], {"active": 3, "removed": 2, "pct": 67})
        self.assertIsNone(prev["removal_guard"]["columns"])
        self.assertEqual(prev["removal_guard"]["limit"], 30)
        self.assertIn("%67", prev["removal_guard"]["message"])
        self.assertEqual(self.active(), ["T1", "T2", "T3"])
        # onaysız içe aktarım reddedilir
        err = self.imp(("T1", COLS), scope="full", expect=409)
        self.assertIn("toplu kaldırma eşiği %30", err["error"])
        self.assertIn("onaylayarak", err["error"])
        self.assertEqual(self.active(), ["T1", "T2", "T3"])
        self.imp(("T1", COLS), scope="full", confirm_removal="evet", expect=409)     # yalnızca true onaydır
        # açık onayla yapılır ve iz kaydına onay yazılır
        done = self.imp(("T1", COLS), scope="full", confirm_removal=True)
        self.assertEqual(done["removal_guard"]["tables"]["removed"], 2)
        self.assertEqual(self.active(), ["T1"])
        entry = self.audits("IMPORT")[-1]
        self.assertEqual(entry["removal_confirmed"]["tables"], {"active": 3, "removed": 2, "pct": 67})
        self.assertNotIn("removal_confirmed", self.audits("IMPORT")[0])

    def test_gonderilen_tablolarda_kolon_orani_ve_politika(self):     # VY-AN-29 (kolon), VY-AN-02
        self.imp(("musteri", COLS), ("siparis", COLS))
        # iki kolon kaldırma en az üç kolon koşulunun altında
        self.assertIsNone(self.imp(("musteri", ("id", "ad")), dry_run=True)["removal_guard"])
        # yalnızca gönderilen tablolar kapsamı: musteri'nin 4 kolonundan 3'ü eksik → kolon oranı %75
        prev = self.imp(("musteri", ("id",)), dry_run=True)
        self.assertIsNone(prev["removal_guard"]["tables"])
        self.assertEqual(prev["removal_guard"]["columns"], {"active": 4, "removed": 3, "pct": 75})
        self.assertIn("gönderilen tabloların 4 etkin kolonundan 3 tanesi (%75)", prev["removal_guard"]["message"])
        self.imp(("musteri", ("id",)), expect=409)
        self.assertEqual(self.columns("musteri"), sorted(COLS))
        # eşik politikadan gelir; 100 denetimi kapatır
        pol = next(p for p in self.ok("GET", "/policies?limit=500") if p["code"] == "datagov.collector_max_removal_pct")
        self.ok("PATCH", f"/policies/{pol['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": "100"})
        out = self.imp(("musteri", ("id",)))
        self.assertIsNone(out["removal_guard"])
        self.assertEqual(self.columns("musteri"), ["id"])
        self.assertEqual(self.columns("siparis"), sorted(COLS))        # gönderilmeyen tabloya dokunulmaz


class ToplayiciEsigi(KaldirmaBase):
    def test_kucuk_kaynak_ve_kolon_orani_toplayicida_reddedilir(self):  # VY-AN-29
        out = self.ok("POST", f"/data_sources/{self.sid}/collectors", {"connector": "sqlite", "scope": "tables"})
        col, key = out["collector"], out["key"]

        def push(*tables, scope=None):
            body = {"filename": "katalog.json", "content_base64": catalog(*tables)}
            if scope:
                body["scope"] = scope
            return self.call("POST", "/collector/catalog", body, headers={"X-Collector-Key": key})

        self.assertEqual(push(*[(f"T{i}", COLS) for i in range(1, 4)])[0], 200)
        # 3 tablolu küçük kaynakta tam kapsamla 2 tablo kaybolmuş görünüyor (eski kural 10 tablonun altında çalışmazdı)
        status, body = push(("T1", COLS), scope="full")
        self.assertEqual(status, 409, body)
        self.assertTrue(body["rejected"])
        self.assertIn("3 etkin tablosundan 2 tanesi", body["error"])
        self.assertIn("eşiği toplayıcı kaydından", body["error"])
        # yalnızca gönderilen tablolar kapsamında kolonların çoğu eksik: kolon oranı denetlenir
        status, body = push(("T2", ("id",)))
        self.assertEqual(status, 409, body)
        self.assertIn("4 etkin kolonundan 3 tanesi", body["error"])
        self.assertEqual(self.active(), ["T1", "T2", "T3"])
        self.assertEqual(self.columns("T2"), sorted(COLS))
        ctx = self.ok("GET", f"/data_collectors/{col['id']}/context")
        self.assertEqual([e["kind"] for e in ctx["events"][:2]], ["rejected", "rejected"])
        # toplayıcı kaydındaki eşik politikanın önüne geçer
        self.ok("PATCH", f"/data_collectors/{col['id']}", {"max_removal_pct": 100})
        self.assertEqual(push(("T2", ("id",)))[0], 200)
        self.assertEqual(self.columns("T2"), ["id"])


class EtkinSorumlu(KaldirmaBase):
    def test_derin_veri_alani_hiyerarsisinde_tek_tanim(self):           # VY-AN-09
        root = self.ok("POST", "/data_domains", {"name": "Kurumsal Veri", "owner": "ust.sahip", "steward": "ust.yonetici"})
        child = self.ok("POST", "/data_domains", {"name": "Satış Verisi", "parent_id": root["id"]})
        leaf = self.ok("POST", "/data_domains", {"name": "Bayi Verisi", "parent_id": child["id"]})
        self.ok("PATCH", f"/data_sources/{self.sid}", {"domain_id": leaf["id"]})
        self.imp(("bayi", COLS))
        tid = self.ok("GET", f"/datagov/tables?source_id={self.sid}")["items"][0]["id"]

        def views():
            eff = self.ok("GET", f"/data_tables/{tid}/context")["effective"]
            unowned = [t["id"] for t in self.ok("GET", f"/datagov/tables?source_id={self.sid}&filter=unowned")["items"]]
            cov = self.ok("GET", "/datagov/overview")["coverage"]
            health = {c["key"]: c for c in self.ok("GET", "/health-check")["checks"]}
            matrix = self.ok("GET", "/datagov/stewardship")
            return eff, unowned, cov, health["data_tables_no_owner"]["count"], matrix["unowned_tables"]

        # üç düzey yukarıdaki alanın sahibi: ekran, süzgeç, gösterge, sağlık kontrolü ve matris aynı sonucu verir
        eff, unowned, cov, no_owner, matrix_unowned = views()
        self.assertEqual((eff["owner"], eff["owner_from"], eff["steward"]), ("ust.sahip", "domain", "ust.yonetici"))
        self.assertEqual(unowned, [])
        self.assertEqual((cov["owned"], cov["stewarded"], cov["tables"]), (1, 1, 1))
        self.assertEqual((no_owner, matrix_unowned), (0, 0))
        # en yakın alan önceliklidir
        self.ok("PATCH", f"/data_domains/{child['id']}", {"owner": "satis.sahibi"})
        self.assertEqual(views()[0]["owner"], "satis.sahibi")
        # hiyerarşide sahip kalmazsa hepsi aynı anda "sahipsiz" der; kaynak sahibi son çaredir
        self.ok("PATCH", f"/data_domains/{child['id']}", {"owner": None})
        self.ok("PATCH", f"/data_domains/{root['id']}", {"owner": None})
        eff, unowned, cov, no_owner, matrix_unowned = views()
        self.assertIsNone(eff["owner"])
        self.assertEqual((unowned, cov["owned"], no_owner, matrix_unowned), ([tid], 0, 1, 1))
        self.assertEqual(cov["stewarded"], 1)                            # yönetici hâlâ kök alandan gelir
        self.ok("PATCH", f"/data_sources/{self.sid}", {"owner": "kaynak.sahibi"})
        eff, unowned, cov, no_owner, matrix_unowned = views()
        self.assertEqual((eff["owner"], eff["owner_from"]), ("kaynak.sahibi", "source"))
        self.assertEqual((unowned, cov["owned"], no_owner, matrix_unowned), ([], 1, 0, 0))


class SeviyeDortGoz(TanimBase):
    def level(self, name):
        return next(x for x in self.ok("GET", "/datagov/definitions")["levels"] if x["name"] == name)

    def audit(self, level_id):
        with self.db() as db:
            return [(r["method"], r["actor"]) for r in db.execute(
                "SELECT method, actor FROM tdr_audit_log WHERE object_type='data_criticality_levels' AND object_id=? "
                "AND method<>'UPDATE' ORDER BY id", (str(level_id),)).fetchall()]

    def test_kullanimdaki_seviye_degisikligi_oneri_ve_onayla(self):     # VY-AN-19
        orta, dusuk = self.levels["Orta"], self.levels["Düşük"]
        approved = self.term("Bayi kodu", criticality_id=orta["id"])
        draft = self.term("Bayi bölgesi", approve=False, criticality_id=orta["id"])
        # terimi olan seviyede yönetilen alanlar doğrudan değişmez; diğer alanlar değişir
        status, body = self.call("PATCH", f"/data_criticality_levels/{orta['id']}", {"cde": 1})
        self.assertEqual(status, 400, body)
        self.assertIn("Değişiklik öner", body["error"])
        self.assertEqual(self.call("PATCH", f"/data_criticality_levels/{orta['id']}", {"review_months": 6})[0], 400)
        self.ok("PATCH", f"/data_criticality_levels/{orta['id']}", {"definition": "Orta düzey iş etkisi"})
        # terimi olmayan seviye doğrudan düzenlenir; öneri gerekmez
        self.assertEqual(self.ok("PATCH", f"/data_criticality_levels/{dusuk['id']}", {"review_months": 36})["review_months"], 36)
        self.assertEqual(self.call("POST", f"/data_criticality_levels/{dusuk['id']}/propose",
                                   {"review_months": 30, "note": "x"})[0], 409)
        # öneri: gerekçe zorunlu, değişiklik olmalı
        self.assertEqual(self.call("POST", f"/data_criticality_levels/{orta['id']}/propose", {"cde": 1}, app=self.author)[0], 400)
        self.assertEqual(self.call("POST", f"/data_criticality_levels/{orta['id']}/propose",
                                   {"cde": 0, "note": "aynı"}, app=self.author)[0], 400)
        self.assertEqual(self.call("POST", f"/data_criticality_levels/{orta['id']}/propose",
                                   {"review_months": 500, "note": "x"}, app=self.author)[0], 400)
        prop = {"cde": 1, "review_months": 6, "note": "Bayi verisi denetim kapsamına alındı"}
        view = self.ok("POST", f"/data_criticality_levels/{orta['id']}/propose", prop, app=self.author)
        self.assertEqual((view["terms"], view["approved_terms"]), (2, 1))
        self.assertEqual({(c["field"], c["old"], c["new"]) for c in view["pending"]["changes"]},
                         {("cde", 0, 1), ("review_months", 24, 6)})
        self.assertEqual((view["pending"]["by"], view["pending"]["can_withdraw"], view["pending"]["can_decide"]),
                         ("yazar", True, False))
        self.assertEqual(view["cde"], 0)                                 # onaya kadar yürürlükteki değer
        self.assertEqual(self.call("POST", f"/data_criticality_levels/{orta['id']}/propose", prop)[0], 409)
        self.assertEqual(self.call("PATCH", f"/data_criticality_levels/{orta['id']}", {"cde": 1})[0], 409)
        # İşlerim: öneren dışındaki yöneticiye düşer
        self.assertEqual([x["id"] for x in self.ok("GET", "/my-work")["levels_to_approve"]], [orta["id"]])
        self.assertEqual(self.ok("GET", "/my-work", app=self.author)["levels_to_approve"], [])
        pending = self.level("Orta")["pending"]
        self.assertTrue(pending["can_decide"])
        # öneren onaylayamaz; geri çekebilir
        status, body = self.call("POST", f"/data_criticality_levels/{orta['id']}/decide", {"decision": "approve"},
                                 app=self.author)
        self.assertEqual(status, 403, body)
        out = self.ok("POST", f"/data_criticality_levels/{orta['id']}/decide", {"decision": "reject"}, app=self.author)
        self.assertEqual((out["decision"], out["pending"]), ("WITHDRAW_CHANGE", None))
        self.assertEqual(self.call("POST", f"/data_criticality_levels/{orta['id']}/decide", {"decision": "approve"})[0], 409)
        # başka yönetici reddeder: değerler değişmez
        self.ok("POST", f"/data_criticality_levels/{orta['id']}/propose", prop, app=self.author)
        self.assertEqual(self.call("POST", f"/data_criticality_levels/{orta['id']}/decide", {"decision": "kabul"})[0], 400)
        out = self.ok("POST", f"/data_criticality_levels/{orta['id']}/decide", {"decision": "reject", "note": "Gerekçe zayıf"})
        self.assertEqual((out["decision"], out["cde"], out["review_months"]), ("REJECT_CHANGE", 0, 24))
        # onay: değerler yürürlüğe girer, onaylı terimde yeni sürüm oluşur, taslak terimin işareti izler
        self.ok("POST", f"/data_criticality_levels/{orta['id']}/propose", prop, app=self.author)
        out = self.ok("POST", f"/data_criticality_levels/{orta['id']}/decide", {"decision": "approve"})
        self.assertEqual((out["decision"], out["cde"], out["review_months"], out["term_versions"], out["pending"]),
                         ("APPROVE_CHANGE", 1, 6, 1, None))
        ctx = self.ok("GET", f"/glossary_terms/{approved}")
        self.assertEqual((ctx["is_critical"], ctx["version"]), (1, 2))
        versions = self.ok("GET", f"/glossary_terms/{approved}/context")["versions"]
        self.assertEqual(versions[0]["version"], 2)
        self.assertIn("K-058", versions[0]["change_note"])
        self.assertIn("Bayi verisi denetim kapsamına alındı", versions[0]["change_note"])
        self.assertEqual((versions[0]["proposed_by"], versions[0]["approved_by"]), ("yazar", "dev"))
        d = self.ok("GET", f"/glossary_terms/{draft}")
        self.assertEqual((d["is_critical"], d["version"]), (1, 0))          # taslakta sürüm yok; işaret izler
        self.assertEqual(self.audit(orta["id"]), [
            ("PROPOSE", "yazar"), ("WITHDRAW_CHANGE", "yazar"), ("PROPOSE", "yazar"), ("REJECT_CHANGE", "dev"),
            ("PROPOSE", "yazar"), ("APPROVE_CHANGE", "dev")])
        # yönetim yetkisi olmayan rol öneremez ve karar veremez
        viewer = self.make(role="VIEWER", user="izleyici")
        self.assertEqual(self.call("POST", f"/data_criticality_levels/{orta['id']}/propose",
                                   {"cde": 0, "note": "x"}, app=viewer)[0], 403)


class Ornekleme(Base):
    def setUp(self):
        super().setUp()
        self.sid = self.ok("POST", "/data_sources", {"name": "Müşteri Uygulaması", "platform": "other"})["id"]

    def test_toplayici_sonucunda_ornekleme_isareti_ve_orani(self):     # VY-AN-40
        path = os.path.join(self.tmp.name, "kaynak.db")
        rnd = random.Random(5)
        src = sqlite3.connect(path)
        src.execute("CREATE TABLE musteri (id INTEGER PRIMARY KEY, tckn TEXT, eposta TEXT)")
        src.executemany("INSERT INTO musteri (tckn, eposta) VALUES (?,?)",
                        [(tckn(rnd) if i % 9 else "11111111111", f"k{i}@ornek.test") for i in range(50)])
        src.commit()
        src.close()
        out = self.ok("POST", f"/data_sources/{self.sid}/collectors", {"connector": "sqlite"})
        key = out["key"]
        cfg = os.path.join(self.tmp.name, "ayar.json")
        with open(cfg, "w", encoding="utf-8") as fh:
            json.dump({"platform": "https://platform.ornek.test", "connector": "sqlite",
                       "settings": {"path": path, "schema": "app"}}, fh)
        lines = []
        self.assertEqual(collector.main(["gonder", "--ayar", cfg], client=AppClient(self.app, key), out=lines.append), 0, lines)
        table = self.ok("GET", f"/datagov/tables?source_id={self.sid}")["items"][0]
        cols = {c["name"]: c["id"] for c in self.ok("GET", f"/data_tables/{table['id']}/context")["columns"]}

        def rule(params, threshold=None):
            body = {"table_id": table["id"], "column_id": cols["tckn"], "rule_type": "format",
                    "params_json": json.dumps(params)}
            if threshold is not None:
                body["threshold_pct"] = threshold
            return self.ok("POST", "/dq_rules", body)

        sampled = rule({"format": "tckn", "max_rows": 20}, threshold=0)
        full = rule({"format": "tckn"}, threshold=0)
        lines = []
        self.assertEqual(collector.main(["kalite", "--ayar", cfg], client=AppClient(self.app, key), out=lines.append), 0, lines)
        got = self.ok("GET", f"/dq_rules/{sampled['id']}/context")["results"][0]
        self.assertEqual((got["checked"], got["sampled"], got["population"]), (20, 1, 50))
        self.assertIn("örnekleme: 20 / 50 değer okundu (%40,0)", got["message"])
        whole = self.ok("GET", f"/dq_rules/{full['id']}/context")["results"][0]
        self.assertEqual((whole["checked"], whole["sampled"], whole["population"]), (50, 0, None))
        self.assertNotIn("örnekleme", whole["message"] or "")

        # platform tarafı: toplam bilinmiyorsa belirtilir, geçersiz işaret "çalışmadı" sonucu olur
        code = self.ok("GET", f"/dq_rules/{sampled['id']}")["code"]

        def send(**item):
            body = {"results": [{"rule": code, "checked": 1000, "failed": 0, **item}]}
            status, res = self.call("POST", "/collector/quality", body, headers={"X-Collector-Key": key})
            self.assertEqual(status, 200, res)
            return self.ok("GET", f"/dq_rules/{sampled['id']}/context")["results"][0]

        r = send(sampled=True, sample_size=1000, population=250000)
        self.assertEqual((r["sampled"], r["population"]), (1, 250000))
        self.assertIn("örnekleme: 1.000 / 250.000 değer okundu (%0,4)", r["message"])
        r = send(sampled=True, sample_size=1000)
        self.assertEqual((r["sampled"], r["population"]), (1, None))
        self.assertIn("ilk 1.000 değer okundu (toplam bilinmiyor)", r["message"])
        r = send(sampled="evet")
        self.assertEqual(r["result"], "error")
        self.assertIn("Geçersiz sonuç", r["message"])
        r = send(sampled=False)
        self.assertEqual((r["result"], r["sampled"]), ("pass", 0))

    def test_toplam_sorgusu_kolonu_sayar(self):
        rule = {"schema": "app", "table": "musteri", "column": "tckn"}
        self.assertEqual(dq_sql.population_sql(rule, "postgresql"), 'SELECT COUNT("tckn") AS population FROM "app"."musteri"')
        self.assertIn("COUNT([tckn])", dq_sql.population_sql(rule, "tsql"))


class GostergeAnlikGoruntu(TanimBase):
    def test_paneli_acmak_yazmaz_gunluk_gorev_yazar(self):            # VY-AN-44
        today = date.today().isoformat()

        def snaps():
            with self.db() as db:
                return db.execute("SELECT COUNT(*) AS n FROM tdr_datagov_kpi_snapshots WHERE day=?",
                                  (today,)).fetchone()["n"]

        self.ok("GET", "/datagov/overview")
        self.ok("GET", "/datagov/definitions")
        self.assertEqual(snaps(), 0)
        from tedarik.modules import REMINDERS
        self.assertIn(data_policy.kpi_snapshot, REMINDERS)
        with self.db() as db:
            data_policy.kpi_snapshot(db, self.app)
        first = snaps()
        self.assertGreater(first, 0)
        with self.db() as db:                                            # aynı gün ikinci çalışma çoğaltmaz
            data_policy.kpi_snapshot(db, self.app)
        self.assertEqual(snaps(), first)
