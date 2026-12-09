"""Bölüm 08 (süreç, doküman, CMDB) [Eksik] açık noktaları, K-070: süreç sahibi ve gözden geçirme, kategori ve klasör
pasifleştirme, akışın uçları, dış taraf ve doküman bağı, dış kaynaklı doküman, kontrol eden / onaylayan kuralları, akış
süresi, revizyon nedeni kaydı, imha kararı, sağlık kontrolü maddeleri, okundu beyanı yenileme, CI ilişkileri, CMDB
politika doğrulayıcıları ve tazeliği, kural verisi eksik CI, maruziyet bildirimi, destek bitişi uyarısı, kritiklik
artışı. Veri sentetiktir."""
import base64
import json
import os
import unittest
from datetime import date, datetime, timedelta, timezone

from test_cmdb import PASSWORD, FakeServiceNow, f, server
from test_kisiler import KisiBase
from test_tedarik import KEY, Base

PDF = b"%PDF-1.4\n% sentetik\n"
NOW = "2026-01-01T00:00:00+00:00"


def ago(days):
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds")


def day(offset):
    return (date.today() + timedelta(days=offset)).isoformat()


def add_user(db, username, role=None):
    uid = db.execute("INSERT INTO users (username, display_name, is_active, created_at) VALUES (?,?,1,?)",
                     (username, username, NOW)).lastrowid
    if role:
        db.execute("INSERT INTO tdr_user_roles (user_id, role, assigned_by, assigned_at) VALUES (?,?,?,?)",
                   (uid, role, "test", NOW))
    return uid


class Yardim(Base):
    def ok(self, method, path, body=None, **kw):
        """Oluşturma yanıtı yalnızca kimlik döner; testlerde kaydın tamamı okunur."""
        payload = super().ok(method, path, body, **kw)
        if method == "POST" and isinstance(payload, dict) and set(payload) == {"id"} and path.count("/") == 1:
            return super().ok("GET", f"{path}/{payload['id']}", **kw)
        return payload

    def check(self, key, app=None):
        return next(c for c in self.ok("GET", "/health-check", app=app)["checks"] if c["key"] == key)

    def codes(self, key, app=None):
        return {i["code"] for i in self.check(key, app)["items"]}

    def notes(self, event):
        with self.db() as db:
            return [dict(r) for r in db.execute("SELECT username, subject, body FROM tdr_notifications WHERE event=? "
                                                "ORDER BY id", (event,)).fetchall()]

    def policy_id(self, code):
        return next(p["id"] for p in self.ok("GET", "/policies?limit=500") if p["code"] == code)

    def set_policy(self, code, value):
        return self.call("PATCH", f"/policies/{self.policy_id(code)}",
                         {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps(value)})


# ------------------------------------------------------------------ 8.1–8.3 süreçler ve girdi / çıktılar

class SurecSahibi(KisiBase):
    def test_sahip_kullanici_listesinden_ve_saglikta_izlenir(self):
        """SDV-AN-02: süreç sahibi kullanıcıya bağlı kişi alanıdır (K-050); devre dışı sahip sağlıkta görünür."""
        error = self.rejected("POST", "/processes", {"name": "Satın alma", "owner": "Bilinmeyen Kişi"})
        self.assertIn("platform kullanıcısı değil", error)
        self.assertIn("devre dışı", self.rejected("POST", "/processes", {"name": "Satın alma", "owner": "eski.calisan"}))
        process = self.create("processes", {"name": "Satın alma", "owner": "İzleyici Kişi"})
        self.assertEqual(process["owner"], "izleyici")                       # görünen ad kullanıcı adına çevrilir
        self.request_ok("PATCH", f"/users/{self.users['izleyici']['id']}", {"is_active": False})
        health = self.request_ok("GET", "/health-check")
        inactive = next(c for c in health["checks"] if c["key"] == "people_inactive")
        self.assertIn(process["code"], {i["code"] for i in inactive["items"]})


class KategoriVeSurec(Yardim):
    def test_aktif_sureci_olan_kategori_pasiflesmez_alt_kategoriler_birlikte_pasiflesir(self):
        """SDV-AN-03: kategori (alt kategoriler dahil) aktif süreç varken pasifleşmez; pasif kategori seçilmez."""
        top = self.ok("POST", "/process_categories", {"name": "Sentetik grup"})["id"]
        sub = self.ok("POST", "/process_categories", {"name": "Sentetik alt", "parent_id": top})["id"]
        process = self.ok("POST", "/processes", {"name": "Sentetik süreç", "category_id": sub})
        status, body = self.call("PATCH", f"/process_categories/{top}", {"active": 0})
        self.assertEqual(status, 400, body)
        self.assertIn(process["code"], body["error"])
        other = self.ok("POST", "/process_categories", {"name": "Başka grup"})["id"]
        self.ok("PATCH", f"/processes/{process['id']}", {"category_id": other})
        self.ok("PATCH", f"/process_categories/{top}", {"active": 0})
        self.assertEqual(self.ok("GET", f"/process_categories/{sub}")["active"], 0)       # alt kategori de pasif
        status, body = self.call("PATCH", f"/processes/{process['id']}", {"category_id": sub})
        self.assertEqual(status, 400)
        self.assertIn("pasif", body["error"])
        status, body = self.call("PATCH", f"/process_categories/{sub}", {"active": 1})     # üst pasifken etkinleşmez
        self.assertEqual(status, 400)
        self.assertIn("Üst kategori pasif", body["error"])
        self.ok("PATCH", f"/process_categories/{top}", {"active": 1})
        self.ok("PATCH", f"/process_categories/{sub}", {"active": 1})

    def test_donemsel_gozden_gecirme_sahibin_islerimine_duser(self):
        """SDV-AN-05: yeni süreçte gözden geçirme tarihi; sahip "Gözden geçirildi" der, geçmiş değiştirilemez."""
        unit = self.ok("POST", "/org_units", {"name": "Satın alma"})["id"]
        owner = self.make(role="UNIT_USER", user="ayse", units=str(unit))
        other = self.make(role="UNIT_USER", user="mehmet", units=str(unit))
        process = self.ok("POST", "/processes", {"name": "Satın alma süreci", "owner": "ayse", "org_unit_id": unit})
        self.assertEqual(process["review_date"][:7], (date.today().replace(day=1) + timedelta(days=370)).isoformat()[:7])
        self.assertNotIn(process["id"], [p["id"] for p in self.ok("GET", "/my-work", app=owner).get("processes_to_review", [])])
        with self.db() as db:
            db.execute("UPDATE tdr_processes SET review_date=? WHERE id=?", (day(-3), process["id"]))
        work = self.ok("GET", "/my-work", app=owner)
        self.assertEqual([p["id"] for p in work["processes_to_review"]], [process["id"]])
        self.assertGreaterEqual(work["overdue"], 1)
        self.assertIn(process["code"], self.codes("processes_review_overdue"))
        self.assertEqual(self.call("POST", f"/processes/{process['id']}/review", {"note": "Baktım, değişiklik yok"},
                                   app=other)[0], 403)
        status, body = self.call("POST", f"/processes/{process['id']}/review", {"note": "kısa"}, app=owner)
        self.assertEqual(status, 400)
        reviewed = self.ok("POST", f"/processes/{process['id']}/review",
                           {"note": "Girdi / çıktılar ve sahip doğru; değişiklik gerekmedi"}, app=owner)
        self.assertEqual((reviewed["last_reviewed_by"], reviewed["review_date"] > day(300)), ("ayse", True))
        self.assertNotIn(process["code"], self.codes("processes_review_overdue"))
        history = self.ok("GET", f"/processes/{process['id']}/context")["reviews"]
        self.assertEqual((len(history), history[0]["previous_review_date"]), (1, day(-3)))
        with self.db() as db, self.assertRaises(Exception):
            db.execute("UPDATE tdr_process_reviews SET note='değişti'")
        self.assertEqual(self.set_policy("process.review_months", 0)[0], 400)
        self.assertEqual(self.set_policy("process.review_months", 6)[0], 200)
        again = self.ok("POST", f"/processes/{process['id']}/review", {"note": "Altı aylık sıklığa geçildi"}, app=owner)
        self.assertLess(again["review_date"], day(200))
        self.assertEqual(self.call("PATCH", f"/processes/{process['id']}", {"last_reviewed_by": "x"})[0], 400)


class AkisUclari(Yardim):
    def setUp(self):
        super().setUp()
        self.olay = self.ok("POST", "/processes", {"name": "Olay yönetimi"})["id"]
        self.eski = self.ok("POST", "/processes", {"name": "Eski süreç"})["id"]

    def test_pasif_surece_yeni_bag_tanimlanmaz(self):
        """SDV-AN-06: yeni bağda ve bağın yeniden etkinleştirilmesinde uçtaki süreç aktif olmalı."""
        flow = self.ok("POST", "/process_flows", {"source_id": self.olay, "target_id": self.eski, "name": "Olay kaydı"})
        self.ok("PATCH", f"/process_flows/{flow['id']}", {"active": 0})
        self.ok("PATCH", f"/processes/{self.eski}", {"active": 0})
        status, body = self.call("POST", "/process_flows", {"source_id": self.olay, "target_id": self.eski, "name": "Rapor"})
        self.assertEqual(status, 400)
        self.assertIn("Hedef süreç pasif", body["error"])
        status, body = self.call("PATCH", f"/process_flows/{flow['id']}", {"active": 1})
        self.assertEqual(status, 400)
        self.assertIn("pasif", body["error"])
        self.ok("PATCH", f"/process_flows/{flow['id']}", {"description": "Var olan bağ düzenlenir",
                                                          "target_id": self.eski})

    def test_dis_taraf_firma_iliski_turune_baglanir(self):
        """SDV-AN-07: dış taraf isteğe bağlı firma ve ilişki türü; ilişki yoksa reddedilir; ad firmadan gelir."""
        firm = self.ok("POST", "/suppliers", {"name": "Örnek Müşteri A.Ş.", "tax_id": "1234567890",
                                              "relation_kinds": "customer"})["id"]
        status, body = self.call("POST", "/process_flows", {"source_firm_id": firm, "source_party_kind": "regulator",
                                                            "target_id": self.olay, "name": "Şikâyet"})
        self.assertEqual(status, 400)
        self.assertIn("ilişkisi yok", body["error"])
        flow = self.ok("POST", "/process_flows", {"source_firm_id": firm, "source_party_kind": "customer",
                                                  "target_id": self.olay, "name": "Şikâyet"})
        self.assertEqual((flow["source_party"], flow["source_party_kind"]), ("Örnek Müşteri A.Ş.", "customer"))
        context = self.ok("GET", f"/processes/{self.olay}/context")
        self.assertEqual(context["flows_in"][0]["source_firm_name"], "Örnek Müşteri A.Ş.")
        moved = self.ok("PATCH", f"/process_flows/{flow['id']}", {"source_id": self.eski})   # süreç seçilince temizlenir
        self.assertEqual((moved["source_party"], moved["source_party_kind"], moved["source_firm_id"]), (None, None, None))
        kind_only = self.ok("POST", "/process_flows", {"source_party": "BDDK", "source_party_kind": "regulator",
                                                       "target_id": self.olay, "name": "Düzenleme"})
        self.assertEqual(kind_only["source_party_kind"], "regulator")
        self.assertEqual(self.call("POST", "/process_flows", {"source_party": "X", "source_party_kind": "bilinmeyen",
                                                              "target_id": self.olay, "name": "Y"})[0], 400)

    def test_bag_dokumana_baglanir(self):
        """SDV-AN-08: "doküman / rapor" bağı form veya kayıt dokümanına bağlanır; arşivdeki doküman seçilmez."""
        doc = self.ok("POST", "/documents", {"title": "Olay kayıt formu", "category": "form", "process_id": self.olay})
        flow = self.ok("POST", "/process_flows", {"source_id": self.olay, "target_party": "Müşteri", "kind": "document",
                                                  "name": "Olay raporu", "document_id": doc["id"]})
        self.assertEqual(flow["document_id"], doc["id"])
        out = self.ok("GET", f"/processes/{self.olay}/context")["flows_out"][0]
        self.assertEqual(out["document"]["code"], doc["code"])
        self.assertEqual(self.ok("GET", "/processes-map")["flows"][0]["document"]["id"], doc["id"])
        self.assertEqual(self.call("POST", "/process_flows", {"source_id": self.olay, "target_party": "Müşteri",
                                                              "name": "Yok", "document_id": 99999})[0], 400)
        self.ok("POST", f"/documents/{doc['id']}/transition", {"action": "archive", "note": "Kullanımdan kalktı"})
        status, body = self.call("POST", "/process_flows", {"source_id": self.olay, "target_party": "Denetçi",
                                                            "name": "Arşiv", "document_id": doc["id"]})
        self.assertEqual(status, 400)
        self.assertIn("arşivde", body["error"])
        nodoc = self.make(modules="core")
        status, body = self.call("POST", "/process_flows", {"source_id": self.olay, "target_party": "Müşteri",
                                                            "name": "Başka rapor", "document_id": doc["id"]}, app=nodoc)
        self.assertEqual(status, 400)


# ------------------------------------------------------------------ 8.4–8.8 dokümanlar

class DokumanBase(Yardim):
    def setUp(self):
        super().setUp()
        self.unit = self.ok("POST", "/org_units", {"name": "Satın alma"})["id"]
        self.ayse = self.make(role="UNIT_USER", user="ayse", units=str(self.unit))
        self.deniz = self.make(role="SUPPLIER_MANAGER", user="deniz")
        self.selin = self.make(role="SUPPLIER_MANAGER", user="selin")

    def draft(self, **extra):
        data = {"title": "Satın alma prosedürü", "category": "procedure", "owner": "ayse", "reviewer": "deniz",
                "approver": "selin", "org_unit_id": self.unit, **extra}
        doc = self.ok("POST", "/documents", data, app=self.ayse)["id"]
        self.ok("POST", f"/documents/{doc}/files", {"file_name": "p.pdf",
                                                    "content_base64": base64.b64encode(PDF).decode()}, app=self.ayse)
        return doc

    def published(self, **extra):
        doc = self.draft(**extra)
        self.ok("POST", f"/documents/{doc}/transition", {"action": "submit", "change_summary": "İlk yayın"}, app=self.ayse)
        self.ok("POST", f"/documents/{doc}/transition", {"action": "check"}, app=self.deniz)
        return self.ok("POST", f"/documents/{doc}/transition", {"action": "approve"}, app=self.selin)

    def republish(self, doc, reason="periodic_review", **body):
        self.ok("POST", f"/documents/{doc}/transition", {"action": "revise", "reason": reason, **body}, app=self.ayse)
        self.ok("POST", f"/documents/{doc}/files", {"file_name": "p2.pdf",
                                                    "content_base64": base64.b64encode(PDF + b"2").decode()}, app=self.ayse)
        self.ok("POST", f"/documents/{doc}/transition", {"action": "submit", "change_summary": "Rev 2"}, app=self.ayse)
        self.ok("POST", f"/documents/{doc}/transition", {"action": "check"}, app=self.deniz)


class DisKaynakliVeKlasor(DokumanBase):
    def test_dis_kaynakli_dokuman_yayimlayan_ve_surumle_izlenir(self):
        """SDV-AN-10: dış kaynaklı işaret, yayımlayan zorunlu, kendi klasörüne yerleşir, yayında değişmez."""
        folders = {f["name"]: f for f in self.ok("GET", "/document_folders?limit=100")}
        outside = folders["Dış kaynaklı dokümanlar"]
        self.assertEqual(outside["external"], 1)
        self.assertEqual(folders["Kayıtlar"]["external"], 0)
        status, body = self.call("POST", "/documents", {"title": "ISO 9001:2015", "category": "standard", "external": 1})
        self.assertEqual(status, 400)
        self.assertIn("yayımlayan", body["error"])
        doc = self.ok("POST", "/documents", {"title": "ISO 9001:2015", "category": "standard", "external": 1,
                                             "issuer": " ISO ", "source_version": "2015", "source_date": "2015-09-15"})
        self.assertEqual((doc["folder_id"], doc["issuer"]), (outside["id"], "ISO"))
        self.assertEqual(self.call("POST", "/documents", {"title": "Gelecek", "external": 1, "issuer": "X",
                                                          "source_date": day(30)})[0], 400)
        published = self.published(external=1, issuer="BDDK", source_version="2024/3", category="standard")
        status, body = self.call("PATCH", f"/documents/{published['id']}", {"source_version": "2025/1"})
        self.assertEqual(status, 409)                                         # kaynak sürümü yeni revizyonla değişir
        with self.db() as db:                                                 # alan eklenmeden önceki kurulum
            db.execute("UPDATE tdr_document_folders SET external=NULL")
            from tedarik.modules import documents
            documents.seed(db)
            documents.seed(db)
        again = {f["name"]: f["external"] for f in self.ok("GET", "/document_folders?limit=100")}
        self.assertEqual((again["Dış kaynaklı dokümanlar"], again["Kayıtlar"]), (1, 0))

    def test_klasor_pasiflestirme_alt_klasorleri_sayar(self):
        """SDV-AN-11: alt klasördeki doküman da sayılır; boş ağaç birlikte pasifleşir; pasif üst altına açılmaz."""
        top = self.ok("POST", "/document_folders", {"name": "Üst klasör"})["id"]
        sub = self.ok("POST", "/document_folders", {"name": "Alt klasör", "parent_id": top})["id"]
        doc = self.ok("POST", "/documents", {"title": "Talimat", "category": "instruction", "folder_id": sub})
        status, body = self.call("PATCH", f"/document_folders/{top}", {"active": 0})
        self.assertEqual(status, 400)
        self.assertIn("alt klasörlerinde 1 doküman", body["error"])
        self.ok("PATCH", f"/documents/{doc['id']}", {"folder_id": None})
        self.ok("PATCH", f"/document_folders/{top}", {"active": 0})
        self.assertEqual(self.ok("GET", f"/document_folders/{sub}")["active"], 0)
        self.assertEqual(self.call("PATCH", f"/document_folders/{sub}", {"active": 1})[0], 400)
        self.assertEqual(self.call("POST", "/document_folders", {"name": "Yeni", "parent_id": top})[0], 400)

    def test_klasoru_olmayan_ana_kategori_saglikta(self):
        """SDV-AN-12: kategoriye bağlı klasör kullanan kurumda klasörü olmayan yeni ana kategori listelenir."""
        cat = self.ok("POST", "/process_categories", {"name": "Sentetik yeni kategori"})
        self.assertIn(cat["code"], self.codes("categories_without_folder"))
        hint = self.ok("GET", "/documents-library")["categories_without_folder"]
        self.assertIn(cat["id"], [c["id"] for c in hint["categories"]])
        parent = next(f for f in self.ok("GET", "/document_folders?limit=100") if f["name"] == "Süreç dokümanları")
        self.assertEqual(hint["parent_id"], parent["id"])
        self.ok("POST", "/document_folders", {"name": cat["name"], "parent_id": parent["id"], "category_id": cat["id"]})
        self.assertNotIn(cat["code"], self.codes("categories_without_folder"))


class KisiKurallari(KisiBase):
    def test_kontrol_eden_ve_onaylayan_yazma_yetkili_akista_yeniden_denetlenir(self):
        """SDV-AN-16: rol denetimi; akışta kişi değişince dört göz kuralı yeniden uygulanır ve yeni kişiye bildirim."""
        error = self.rejected("POST", "/documents", {"title": "Prosedür", "category": "procedure", "reviewer": "izleyici"})
        self.assertIn("Yazma yetkisi", error)
        doc = self.create("documents", {"title": "Prosedür", "category": "procedure", "reviewer": "ali.v1",
                                        "approver": "ayse.kaya", "reference_url": "https://ornek.test/prosedur"})
        self.request_ok("POST", f"/documents/{doc['id']}/transition", {"action": "submit", "change_summary": "İlk"})
        self.assertIn("boşaltılamaz", self.rejected("PATCH", f"/documents/{doc['id']}", {"reviewer": None}))
        self.assertIn("farklı kişiler", self.rejected("PATCH", f"/documents/{doc['id']}", {"reviewer": "ayse.kaya"}))
        self.assertIn("Yazma yetkisi", self.rejected("PATCH", f"/documents/{doc['id']}", {"approver": "izleyici"}))
        self.request_ok("PATCH", f"/documents/{doc['id']}", {"reviewer": "ali.v2"})
        with self.app.database.connect() as db:
            sent = [r["username"] for r in db.execute("SELECT username FROM tdr_notifications WHERE event='document.review'"
                                                      " ORDER BY id").fetchall()]
        self.assertEqual(sent[-1], "ali.v2")
        ali = self.session("ali.v2")
        self.request_ok("POST", f"/documents/{doc['id']}/transition", {"action": "check"}, cookie=ali)
        self.assertIn("onaylayan olamaz", self.rejected("PATCH", f"/documents/{doc['id']}", {"approver": "ali.v2"}))


class AkisSuresi(DokumanBase):
    def test_bekleme_suresi_asilinca_bildirim_islerim_ve_saglik(self):
        """SDV-AN-19: kontrolde bekleyen dokümanın hedef tarihi; aşılınca bekleyene bir kez bildirim."""
        from tedarik.modules import documents
        doc = self.draft()
        self.ok("POST", f"/documents/{doc}/transition", {"action": "submit", "change_summary": "İlk"}, app=self.ayse)
        item = self.ok("GET", "/my-work", app=self.deniz)["documents_to_check"][0]
        self.assertEqual(item["due_date"], day(5))
        with self.db() as db:
            self.assertEqual(documents.flow_reminders(db, self.app), 0)
            db.execute("UPDATE tdr_documents SET flow_since=? WHERE id=?", (ago(8), doc))
        work = self.ok("GET", "/my-work", app=self.deniz)
        self.assertLess(work["documents_to_check"][0]["due_date"], day(0))
        self.assertGreaterEqual(work["overdue"], 1)
        self.assertIn(self.ok("GET", f"/documents/{doc}")["code"], self.codes("documents_flow_overdue"))
        self.assertTrue(self.ok("GET", f"/documents/{doc}/context")["flow_due"] < day(0))
        with self.db() as db:
            documents.flow_reminders(db, self.app)
            documents.flow_reminders(db, self.app)
        self.assertEqual(sorted(n["username"] for n in self.notes("document.overdue")), ["ayse", "deniz"])
        checked = self.ok("POST", f"/documents/{doc}/transition", {"action": "check"}, app=self.deniz)
        self.assertEqual((checked["flow_due"], checked["status"]), (day(5), "in_review"))
        self.assertEqual(self.set_policy("documents.flow_days", {"in_check": 0, "in_review": 5})[0], 400)
        self.assertEqual(self.set_policy("documents.flow_days", {"in_check": 3})[0], 400)
        self.assertEqual(self.set_policy("documents.flow_days", {"in_check": 3, "in_review": 10})[0], 200)
        self.assertEqual(self.ok("GET", f"/documents/{doc}/context")["flow_due"], day(10))


class RevizyonNedeni(DokumanBase):
    def test_revizyon_nedeni_kayda_baglanir(self):
        """SDV-AN-20: yeni revizyon bulguya bağlanır; revizyon kaydına taşınır; bulgudan geri izlenir."""
        doc = self.published()["id"]
        finding = self.ok("POST", "/findings", {"title": "Prosedür eksik", "severity": "medium", "owner": "ayse",
                                                "due_date": day(30)})
        for bad in ({"ref_type": "bilinmeyen", "ref_id": 1}, {"ref_type": "findings", "ref_id": 99999},
                    {"ref_type": "findings"}):
            status, body = self.call("POST", f"/documents/{doc}/transition",
                                     {"action": "revise", "reason": "audit_finding", **bad}, app=self.ayse)
            self.assertEqual(status, 400, bad)
        self.republish(doc, "audit_finding", ref_type="findings", ref_id=finding["id"])
        pending = self.ok("GET", f"/documents-linked?ref_type=findings&ref_id={finding['id']}")
        self.assertEqual([(p["status"], p["revision"]) for p in pending], [("pending", 2)])
        context = self.ok("GET", f"/documents/{doc}/context")
        self.assertEqual(context["revision_ref"]["code"], finding["code"])
        self.assertIn(finding["code"], next(e["note"] for e in context["events"] if e["event"] == "revision_started"))
        approved = self.ok("POST", f"/documents/{doc}/transition", {"action": "approve"}, app=self.selin)
        self.assertEqual((approved["revisions"][0]["reason_ref_type"], approved["revisions"][0]["reason_ref"]["code"]),
                         ("findings", finding["code"]))
        self.assertIsNone(approved["revision_ref"])
        linked = self.ok("GET", f"/documents-linked?ref_type=findings&ref_id={finding['id']}")
        self.assertEqual([(p["status"], p["revision"], p["code"]) for p in linked],
                         [("published", 2, approved["code"])])
        self.assertEqual(self.call("GET", "/documents-linked?ref_type=findings")[0], 400)


    def test_gizli_risk_baglantisi_gorunmez(self):
        """SDV-AN-20 + RSK-AN-56 (K-075): gizli müşteri riskine bağlanan revizyon, riski görmeyene yalnızca çıplak bağ
        olarak görünür; görmeyen kişi o riske bağlayamaz ve riskten geri izleme boş döner."""
        made = self.ok("POST", "/companies", {"name": "Müşteri Banka", "kind": "customer"})["id"]
        customer = self.ok("GET", f"/companies/{made}")
        risk = self.ok("POST", "/supplier_risks", {
            "title": "Gizli banka riski", "category": "security", "owner": "selin", "likelihood": 2, "impact": 2,
            "entity_name": "Müşteri portalı", "cause": "Eski kütüphane nedeniyle", "risk_event": "veri sızabilir",
            "consequence": "müşteri kaybı", "review_date": day(90), "company_id": made})["id"]
        risk = self.ok("GET", f"/supplier_risks/{risk}")
        self.assertEqual(self.set_policy("risk.confidential_companies", [customer["code"]])[0], 200)
        doc = self.published()["id"]
        status, body = self.call("POST", f"/documents/{doc}/transition", {"action": "revise", "reason": "risk_or_incident",
                                 "ref_type": "supplier_risks", "ref_id": risk["id"]}, app=self.ayse)
        self.assertEqual((status, "bulunamadı" in str(body)), (400, True))        # ayşe riski görmez: yokmuş gibi
        self.ok("POST", f"/documents/{doc}/transition", {"action": "revise", "reason": "risk_or_incident",
                "ref_type": "supplier_risks", "ref_id": risk["id"]}, app=self.selin)    # risk sahibi görür
        seen = self.ok("GET", f"/documents/{doc}/context", app=self.ayse)["revision_ref"]
        self.assertEqual((seen["code"], seen["title"]), (f"#{risk['id']}", ""))
        self.assertEqual(self.ok("GET", f"/documents/{doc}/context", app=self.selin)["revision_ref"]["code"], risk["code"])
        self.assertEqual(self.ok("GET", f"/documents-linked?ref_type=supplier_risks&ref_id={risk['id']}", app=self.ayse), [])
        self.assertEqual(len(self.ok("GET", f"/documents-linked?ref_type=supplier_risks&ref_id={risk['id']}",
                                     app=self.selin)), 1)


class ImhaKarari(DokumanBase):
    def test_saklama_suresi_dolunca_dort_gozlu_imha(self):
        """SDV-AN-21: saklama başlangıcı politikası; süresi dolan arşivde öneri ve başka bir kişinin kararı."""
        doc = self.published(retention_years=2)
        with self.db() as db:
            db.execute("UPDATE tdr_documents SET effective_date=? WHERE id=?", (day(-400), doc["id"]))
        self.assertEqual(self.set_policy("documents.retention_start", "baska")[0], 400)
        self.assertEqual(self.set_policy("documents.retention_start", "effective")[0], 200)
        archived = self.ok("POST", f"/documents/{doc['id']}/transition", {"action": "archive", "note": "Kalktı"})
        start = date.today() - timedelta(days=400)
        self.assertEqual(archived["retain_until"], start.replace(year=start.year + 2).isoformat())
        status, body = self.call("POST", f"/documents/{doc['id']}/transition",
                                 {"action": "propose_disposal", "decision": "dispose", "note": "Süresi doldu, gerek yok"},
                                 app=self.deniz)
        self.assertEqual(status, 409)                                         # süre dolmadı
        with self.db() as db:
            db.execute("UPDATE tdr_documents SET retain_until=? WHERE id=?", (day(-1), doc["id"]))
            add_user(db, "deniz", "SUPPLIER_MANAGER")
            add_user(db, "selin", "SUPPLIER_MANAGER")
        self.assertIn(doc["code"], self.codes("documents_retention_due"))
        self.assertEqual(self.call("POST", f"/documents/{doc['id']}/transition",
                                   {"action": "propose_disposal", "decision": "dispose", "note": "Süresi doldu"},
                                   app=self.ayse)[0], 403)                    # yönetim seviyesi
        self.assertEqual(self.call("POST", f"/documents/{doc['id']}/transition",
                                   {"action": "propose_disposal", "decision": "sil", "note": "Süresi doldu, gerek yok"},
                                   app=self.deniz)[0], 400)
        proposed = self.ok("POST", f"/documents/{doc['id']}/transition",
                           {"action": "propose_disposal", "decision": "dispose", "note": "Süresi doldu, gerek yok"},
                           app=self.deniz)
        self.assertEqual((proposed["disposal_action"], proposed["disposal_proposed_by"]), ("dispose", "deniz"))
        self.assertIn("selin", [n["username"] for n in self.notes("document.disposal")])
        self.assertEqual([d["id"] for d in self.ok("GET", "/my-work", app=self.selin)["documents_to_dispose"]], [doc["id"]])
        self.assertNotIn("documents_to_dispose", {k for k, v in self.ok("GET", "/my-work", app=self.deniz).items() if v})
        status, body = self.call("POST", f"/documents/{doc['id']}/transition",
                                 {"action": "decide_disposal", "approve": True}, app=self.deniz)
        self.assertEqual(status, 403)
        self.assertIn("dört göz", body["error"])
        disposed = self.ok("POST", f"/documents/{doc['id']}/transition", {"action": "decide_disposal", "approve": True},
                           app=self.selin)
        self.assertEqual((disposed["status"], disposed["disposed_by"], disposed["disposal_action"]),
                         ("disposed", "selin", None))
        self.assertEqual([e["event"] for e in disposed["events"][:2]], ["disposed", "disposal_proposed"])
        file_id = disposed["revisions"][0]["file_id"]
        self.assertEqual(self.call("GET", f"/documents/{doc['id']}/files/{file_id}")[0], 409)
        self.assertEqual(self.call("PATCH", f"/documents/{doc['id']}", {"description": "x"})[0], 409)
        self.assertNotIn(doc["code"], self.codes("documents_retention_due"))

    def test_sure_uzatma_ve_ret(self):
        doc = self.published(title="Kayıt sınıfı", category="record", retention_years=1)
        self.ok("POST", f"/documents/{doc['id']}/transition", {"action": "archive", "note": "Kalktı"})
        with self.db() as db:
            db.execute("UPDATE tdr_documents SET retain_until=? WHERE id=?", (day(-2), doc["id"]))
        self.assertEqual(self.call("POST", f"/documents/{doc['id']}/transition", {
            "action": "propose_disposal", "decision": "extend", "years": 0, "note": "Dava süreci sürüyor"},
            app=self.deniz)[0], 400)
        self.ok("POST", f"/documents/{doc['id']}/transition", {"action": "propose_disposal", "decision": "extend",
                                                               "years": 3, "note": "Dava süreci sürüyor"}, app=self.deniz)
        self.assertEqual(self.call("POST", f"/documents/{doc['id']}/transition", {"action": "decide_disposal",
                                   "approve": False, "note": "kısa"}, app=self.selin)[0], 400)
        rejected = self.ok("POST", f"/documents/{doc['id']}/transition", {
            "action": "decide_disposal", "approve": False, "note": "Gerekçe yetersiz, hukuktan görüş alın"}, app=self.selin)
        self.assertEqual((rejected["status"], rejected["disposal_action"]), ("archived", None))
        self.ok("POST", f"/documents/{doc['id']}/transition", {"action": "propose_disposal", "decision": "extend",
                                                               "years": 3, "note": "Hukuk görüşü: dava sürüyor"},
                app=self.deniz)
        extended = self.ok("POST", f"/documents/{doc['id']}/transition", {"action": "decide_disposal", "approve": True},
                           app=self.selin)
        self.assertEqual((extended["status"], extended["retain_until"][:4]), ("archived", str(date.today().year + 3)))
        self.assertEqual([e["event"] for e in extended["events"][:3]],
                         ["retention_extended", "disposal_proposed", "disposal_rejected"])
        self.assertEqual(self.call("POST", f"/documents/{doc['id']}/transition", {
            "action": "propose_disposal", "decision": "dispose", "note": "Süre yeniden doldu mu?"}, app=self.deniz)[0], 409)


class DokumanSagligi(DokumanBase):
    def test_ust_dokumani_arsivde_olan_ve_hiyerarsiye_aykiri_baglar(self):
        """SDV-AN-23 ve SDV-AN-30: iki sağlık kontrolü maddesi."""
        parent = self.published(title="Satın alma politikası", category="policy")
        child = self.published(title="Satın alma prosedürü", parent_id=parent["id"])
        self.assertNotIn(child["code"], self.codes("documents_parent_archived"))
        self.assertNotIn(child["code"], self.codes("documents_hierarchy_invalid"))
        rules = self.ok("GET", "/documents-library")["rules"]["types"]
        rules["procedure"]["parents"] = ["process"]
        self.ok("POST", "/documents-rules", {"values": {"documents.types": rules}, "reason": "Prosedür yalnızca süreç altında"})
        item = next(i for i in self.check("documents_hierarchy_invalid")["items"] if i["code"] == child["code"])
        self.assertIn(parent["code"], item["detail"])
        self.ok("POST", f"/documents/{parent['id']}/transition", {"action": "archive", "note": "Politika kalktı"})
        self.assertIn(child["code"], self.codes("documents_parent_archived"))


class BeyanYenileme(DokumanBase):
    def campaign(self, doc):
        campaign = self.ok("POST", "/attestation_campaigns", {"title": "Okundu", "document_id": doc,
                                                              "statement": "Okudum, anladım.", "due_date": day(20),
                                                              "audience": "units"})
        self.ok("POST", f"/attestation_campaigns/{campaign['id']}/units", {"org_unit_ids": [self.unit]})
        with self.db() as db:
            add_user(db, "dev", "ADMIN")
            uid = add_user(db, "okur", "VIEWER")
            db.execute("INSERT INTO tdr_user_units (user_id, org_unit_id, assigned_by, assigned_at) VALUES (?,?,?,?)",
                       (uid, self.unit, "test", NOW))
        self.ok("POST", f"/attestation_campaigns/{campaign['id']}/launch", {})
        return campaign

    def drafts(self, doc):
        return [k for k in self.ok("GET", "/attestation_campaigns?limit=50") if k["document_id"] == doc
                and k["status"] == "draft"]

    def test_yeni_revizyonda_taslak_kampanya(self):
        """SDV-AN-29: önceki revizyona beyan istenmişse yeni revizyonda taslak kampanya (ask: varsayılan evet)."""
        doc = self.published()["id"]
        old = self.campaign(doc)
        self.assertEqual(self.ok("GET", f"/documents/{doc}/context")["attestation_prior"][0]["revision"], 1)
        self.republish(doc)
        self.ok("POST", f"/documents/{doc}/transition", {"action": "approve"}, app=self.selin)
        drafts = self.drafts(doc)
        self.assertEqual(len(drafts), 1)
        self.assertEqual((drafts[0]["statement"], drafts[0]["audience"]), ("Okudum, anladım.", "units"))
        units = self.ok("GET", f"/attestation_campaigns/{drafts[0]['id']}/context")["units"]
        self.assertEqual([u["id"] for u in units], [self.unit])
        self.assertIn("dev", [n["username"] for n in self.notes("document.attestation_renewal")])
        self.assertNotEqual(drafts[0]["id"], old["id"])

    def test_onaylayan_hayir_der_veya_politika_kapali(self):
        doc = self.published()["id"]
        self.campaign(doc)
        self.republish(doc)
        self.ok("POST", f"/documents/{doc}/transition", {"action": "approve", "renew_attestation": False}, app=self.selin)
        self.assertEqual(self.drafts(doc), [])
        self.assertEqual(self.set_policy("documents.attestation_renewal", "hep")[0], 400)
        self.assertEqual(self.set_policy("documents.attestation_renewal", "off")[0], 200)
        self.republish(doc)
        self.ok("POST", f"/documents/{doc}/transition", {"action": "approve", "renew_attestation": True}, app=self.selin)
        self.assertEqual(self.drafts(doc), [])
        self.assertEqual(self.set_policy("documents.attestation_renewal", "auto")[0], 200)
        self.republish(doc)
        self.ok("POST", f"/documents/{doc}/transition", {"action": "approve", "renew_attestation": False}, app=self.selin)
        self.assertEqual(len(self.drafts(doc)), 1)


# ------------------------------------------------------------------ 8.9 CMDB

class CmdbIliskileri(Yardim):
    def setUp(self):
        super().setUp()
        self.sn = FakeServiceNow()
        self.addCleanup(self.sn.close)
        secret = os.path.join(self.tmp.name, "sn_password")
        with open(secret, "w") as handle:
            handle.write(PASSWORD)
        self.app = self.make(TEDARIK_SN_INSTANCE=self.sn.url, TEDARIK_SN_ALLOW_HTTP="1", TEDARIK_SN_USER="grc.reader",
                             TEDARIK_SN_PASSWORD_FILE=secret)
        self.sn.tables["cmdb_ci_server"] = [server("s1", "app01", "RHEL", "9", "2032-05-31", "2026-11-01 10:00:00"),
                                            server("s2", "app02", "RHEL", "9", "2032-05-31", "2026-11-01 10:00:00")]
        self.sn.tables["cmdb_rel_ci"] = [{"sys_id": f("r1"), "parent": f("s1"), "child": f("s2"),
                                          "type": f("t1", "Runs on::Runs"), "sys_updated_on": f("2026-11-01 09:00:00")}]

    def relations(self):
        return {(r["rel_type"], r["source"]): r for r in self.ok("GET", "/cmdb_relations?limit=50")}

    def test_tam_senkronda_gorulmeyen_iliski_eski_elle_iliski(self):
        """SDV-AN-33: kaldırılan ilişki eski işaretlenir, geri gelince canlanır; elle ilişki elle CI için açılır."""
        self.ok("POST", "/cmdb/sync", {"full": True})
        rel = self.relations()[("Runs on::Runs", "servicenow")]
        self.assertEqual(rel["stale"], 0)
        self.sn.tables["cmdb_rel_ci"] = []
        self.ok("POST", "/cmdb/sync", {})                                     # artımlı senkron işaretlemez
        self.assertEqual(self.relations()[("Runs on::Runs", "servicenow")]["stale"], 0)
        self.ok("POST", "/cmdb/sync", {"full": True})
        self.assertEqual(self.relations()[("Runs on::Runs", "servicenow")]["stale"], 1)
        cis = {c["sys_id"]: c for c in self.ok("GET", "/cmdb_cis")}
        self.assertEqual(self.ok("GET", f"/cmdb_cis/{cis['s1']['id']}/context")["children"][0]["relation_stale"], 1)
        self.assertIn(cis["s1"]["code"], self.codes("cmdb_relations_stale"))
        self.assertEqual(self.ok("GET", "/cmdb/status")["stale_relations"], 1)
        self.sn.tables["cmdb_rel_ci"] = [{"sys_id": f("r1"), "parent": f("s1"), "child": f("s2"),
                                          "type": f("t1", "Runs on::Runs"), "sys_updated_on": f("2026-11-05 09:00:00")}]
        self.ok("POST", "/cmdb/sync", {"full": True})
        self.assertEqual(self.relations()[("Runs on::Runs", "servicenow")]["stale"], 0)
        # elle ilişki
        manual = self.ok("POST", "/cmdb_cis", {"name": "elle-uygulama", "ci_class": "application",
                                                "environment": "production"})
        status, body = self.call("POST", "/cmdb_relations", {"parent_id": cis["s1"]["id"], "child_id": cis["s2"]["id"],
                                                             "rel_type": "Depends on::Used by"})
        self.assertEqual(status, 400)
        self.assertIn("kaynak sistemden gelir", body["error"])
        self.assertEqual(self.call("POST", "/cmdb_relations", {"parent_id": manual["id"], "child_id": manual["id"],
                                                               "rel_type": "x"})[0], 400)
        self.assertEqual(self.call("POST", "/cmdb_relations", {"parent_id": manual["id"], "child_id": cis["s1"]["id"],
                                                               "rel_type": "Runs on::Runs", "source": "servicenow"})[0],
                         400)                                                 # kaynak sunucuda yazılır
        made = self.ok("POST", "/cmdb_relations", {"parent_id": manual["id"], "child_id": cis["s1"]["id"],
                                                   "rel_type": " Runs on::Runs "})
        self.assertEqual((made["source"], made["rel_type"], made["created_by"]), ("manual", "Runs on::Runs", "dev"))
        self.assertEqual(self.call("POST", "/cmdb_relations", {"parent_id": manual["id"], "child_id": cis["s1"]["id"],
                                                               "rel_type": "Runs on::Runs"})[0], 400)
        self.assertEqual(self.call("PATCH", f"/cmdb_relations/{rel['id']}", {"active": 0})[0], 409)
        self.assertEqual(self.call("PATCH", f"/cmdb_relations/{made['id']}", {"child_id": cis["s2"]["id"]})[0], 400)
        self.assertEqual(len(self.ok("GET", f"/cmdb_cis/{manual['id']}/context")["children"]), 1)
        self.ok("PATCH", f"/cmdb_relations/{made['id']}", {"active": 0, "note": "Uygulama taşındı"})
        self.assertEqual(self.ok("GET", f"/cmdb_cis/{manual['id']}/context")["children"], [])
        viewer = self.make(role="SUPPLIER_MANAGER", user="deniz")
        self.assertEqual(self.call("POST", "/cmdb_relations", {"parent_id": manual["id"], "child_id": cis["s2"]["id"],
                                                               "rel_type": "x"}, app=viewer)[0], 403)

    def test_mcp_tam_kume_itmesi_iliskiyi_eski_isaretler(self):
        push = lambda body: self.app.dispatch("POST", "/api/tdr/cmdb/cis/bulk", {"X-API-Key": KEY},
                                              json.dumps(body).encode())
        items = [{"sys_id": x, "name": f"srv-{x}", "ci_class": "server"} for x in ("m1", "m2")]
        self.assertEqual(push({"items": items, "relations": [{"parent": "m1", "child": "m2", "type": "Hosted on::Hosts"}]})[0],
                         201)
        self.assertEqual(self.relations()[("Hosted on::Hosts", "mcp")]["stale"], 0)
        push({"items": items, "complete": False})                             # kısmi itme işaretlemez
        self.assertEqual(self.relations()[("Hosted on::Hosts", "mcp")]["stale"], 0)
        push({"items": items, "complete": True})
        self.assertEqual(self.relations()[("Hosted on::Hosts", "mcp")]["stale"], 1)


class CmdbPolitikaVeTazelik(Yardim):
    def test_eslemeli_ve_mcp_politikalari_dogrulanir(self):
        """SDV-AN-36: cmdb.servicenow ve cmdb.mcp biçim doğrulayıcıları (K-062) kayıtta çalışır."""
        for bad in ({"tables": []}, {"tables": [{"table": "Kötü Ad", "ci_class": "server"}]}, {"page_size": 0},
                    {"bilinmeyen": 1}, {"relations": {"table": "cmdb_rel_ci"}}):
            self.assertEqual(self.set_policy("cmdb.servicenow", bad)[0], 400, bad)
        for bad in ({"tool": "kötü araç"}, {"page_size": 5000}, {"arguments": {"a": {"b": 1}}}, {"x": 1}):
            self.assertEqual(self.set_policy("cmdb.mcp", bad)[0], 400, bad)
        self.assertEqual(self.set_policy("cmdb.mcp", {"tool": "query_table", "page_size": 100})[0], 200)

    def run_(self, db, status, days_ago):
        stamp = ago(days_ago)
        db.execute("INSERT INTO tdr_cmdb_sync_runs (started_at, finished_at, status, mode, source, triggered_by) VALUES "
                   "(?,?,?,?,?,?)", (stamp, stamp, status, "push", "mcp", "mcp"))

    def test_senkron_tazeligi_saglik_ve_yonetici_bildirimi(self):
        """SDV-AN-37: son başarılı senkron eski veya son çalıştırma kısmen başarılı: sağlık ve günlük bildirim."""
        from tedarik.modules import cmdb
        check = self.check("cmdb_sync_stale")
        self.assertEqual((check["count"], check["population"]), (0, 0))      # kanal yok, çalıştırma yok: izlenmez
        with self.db() as db:
            add_user(db, "yonetici", "ADMIN")
            self.run_(db, "success", 5)
        self.assertEqual(self.check("cmdb_sync_stale")["count"], 1)
        self.assertIn("5 gün önce", self.check("cmdb_sync_stale")["items"][0]["detail"])
        with self.db() as db:
            self.assertEqual(cmdb.sync_reminders(db, self.app), 1)
            self.assertEqual(cmdb.sync_reminders(db, self.app), 0)            # günde bir
        self.assertEqual([n["username"] for n in self.notes("cmdb.sync_stale")], ["yonetici"])
        self.assertEqual(self.set_policy("cmdb.sync_max_age_days", 31)[0], 400)
        self.assertEqual(self.set_policy("cmdb.sync_max_age_days", 7)[0], 200)
        self.assertEqual(self.check("cmdb_sync_stale")["count"], 0)
        with self.db() as db:
            self.run_(db, "partial", 0)
        self.assertIn("kısmen başarılı", self.check("cmdb_sync_stale")["items"][0]["detail"])
        self.assertTrue(self.ok("GET", "/cmdb/status")["freshness"]["problem"])
        with self.db() as db:
            self.run_(db, "success", 0)
        self.assertEqual(self.check("cmdb_sync_stale")["count"], 0)


class CmdbKuralRiskleri(Yardim):
    def setUp(self):
        super().setUp()
        self.company = self.ok("POST", "/companies", {"name": "Örnek Grup A.Ş.", "kind": "own"})["id"]

    def ci(self, name, **extra):
        data = {"name": name, "ci_class": "server", "environment": "production", "operational_status": "operational",
                "company_id": self.company, "os_eos_date": "2035-01-01", "last_patch_date": day(-3),
                "missing_critical_patches": 0, "last_boot_at": ago(2), **extra}
        return self.ok("POST", "/cmdb_cis", data)

    def evaluate(self):
        return self.ok("POST", "/cmdb/evaluate", {})

    def test_kural_verisi_eksik_ci(self):
        """SDV-AN-39: kural kapsamındaki CI'ın boş alanı "veri eksik" sayılır; sağlık, pano ve kartta görünür."""
        empty = self.ci("verisiz", os_eos_date=None, last_patch_date=None, missing_critical_patches=None,
                        last_boot_at=None)
        full = self.ci("tam")
        self.ci("test-ortami", environment="test", os_eos_date=None)
        item = next(i for i in self.check("cis_rule_data_missing")["items"] if i["code"] == empty["code"])
        self.assertIn("destek bitişi", item["detail"])
        self.assertIn("son açılış", item["detail"])
        self.assertEqual(self.codes("cis_rule_data_missing"), {empty["code"]})
        self.assertEqual(self.check("cis_rule_data_missing")["population"], 2)
        self.assertEqual({g["rule"] for g in self.ok("GET", f"/cmdb_cis/{empty['id']}/context")["data_gaps"]},
                         {"os_eos", "patch", "uptime"})
        self.assertEqual(self.ok("GET", f"/cmdb_cis/{full['id']}/context")["data_gaps"], [])
        self.assertEqual(self.ok("GET", "/cmdb/status")["data_gaps"], 1)

    def test_yeni_risk_ve_yeni_maruziyet_bildirimi_kritiklik_artisi(self):
        """SDV-AN-41 ve SDV-AN-43: risk sahibine bildirim; daha kritik CI eklenince risk yeniden değerlendirilmeli."""
        self.ci("orta", last_patch_date=day(-60), business_criticality="medium")
        self.assertEqual(self.evaluate()["risks_created"], 1)
        risk = next(r for r in self.ok("GET", "/supplier_risks?limit=50") if (r["origin_ref"] or "").startswith("cmdb:patch"))
        self.assertEqual(risk["impact"], 3)
        sent = self.notes("cmdb.exposure")
        self.assertEqual((len(sent), sent[0]["username"]), (1, risk["owner"]))
        self.assertIn("yeni risk", sent[0]["subject"])
        self.evaluate()
        self.assertEqual(len(self.notes("cmdb.exposure")), 1)                 # değişiklik yok: bildirim yok
        with self.db() as db:                                                 # risk değerlendirildi
            db.execute("UPDATE tdr_supplier_risks SET residual_score=9, last_assessed_at=? WHERE id=?", (ago(1), risk["id"]))
        self.ci("dusuk", last_patch_date=day(-60), business_criticality="low")
        self.evaluate()
        sent = self.notes("cmdb.exposure")
        self.assertEqual(len(sent), 2)
        self.assertIn("yeni etkilenen CI", sent[1]["subject"])
        self.assertEqual(self.ok("GET", f"/supplier_risks/{risk['id']}")["needs_reassessment"], 0)   # daha az kritik
        critical = self.ci("kritik", last_patch_date=day(-60), business_criticality="critical")
        self.evaluate()
        updated = self.ok("GET", f"/supplier_risks/{risk['id']}")
        self.assertEqual(updated["needs_reassessment"], 1)
        self.assertIn("kritikliği arttı", updated["reassessment_reason"])
        self.assertIn(critical["code"], updated["reassessment_reason"])
        self.assertEqual(updated["impact"], 3)                                # puan değişmez; değerlendirme sahibinde
        self.assertEqual(len(self.notes("risk.reassessment_needed")), 1)

    def test_destek_bitisi_uyarisi_varsayilan_90_gun(self):
        """SDV-AN-42: destek bitişine 90 gün kala tespit; kurulumda yazılmış eski varsayılan bir kez güncellenir."""
        from tedarik.modules import cmdb
        near = self.ci("yakinda", os_eos_date=day(60))
        self.ci("uzak", os_eos_date=day(200))
        self.evaluate()
        exposures = [e for e in self.ok("GET", "/ci_exposures?status=open") if e["rule"] == "os_eos"]
        self.assertEqual([e["ci_id"] for e in exposures], [near["id"]])
        self.assertIn("yaklaşıyor", exposures[0]["detail"])
        legacy = json.loads(json.dumps(cmdb.DEFAULT_RULES))
        legacy["os_eos"]["warning_days"] = legacy["app_eos"]["warning_days"] = 0
        with self.db() as db:
            db.execute("UPDATE tdr_policies SET value_json=?, updated_at=NULL WHERE code='cmdb.rules'", (json.dumps(legacy),))
            cmdb.seed(db)
        stored = json.loads(next(p for p in self.ok("GET", "/policies?limit=500") if p["code"] == "cmdb.rules")["value_json"])
        self.assertEqual(stored["os_eos"]["warning_days"], 90)
        self.assertEqual(self.set_policy("cmdb.rules", legacy)[0], 200)      # yönetici bilerek 0 kaydetti
        with self.db() as db:
            cmdb.seed(db)
        stored = json.loads(next(p for p in self.ok("GET", "/policies?limit=500") if p["code"] == "cmdb.rules")["value_json"])
        self.assertEqual(stored["os_eos"]["warning_days"], 0)


if __name__ == "__main__":
    unittest.main()
