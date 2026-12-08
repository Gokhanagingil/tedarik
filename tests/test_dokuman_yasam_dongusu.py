"""Doküman yaşam döngüsü (K-040): tür + süreç kısaltmalı kod, klasörler ve kendiliğinden yerleşim, hiyerarşi
(politika → süreç tanımı → prosedür → talimat → form), hazırlayan – kontrol eden – onaylayan, revizyon nedeni,
gözden geçirme, arşiv, süreç bazlı erişim, geçmiş ve kütüphane yanıtı. Veri sentetiktir."""
import base64
import json
from datetime import date

from test_tedarik import Base
from tedarik.modules import documents as D

PDF = b"%PDF-1.4\n% sentetik\n"


class DokumanTemel(Base):
    def setUp(self):
        super().setUp()
        cats = {c["clause"]: c["id"] for c in self.ok("GET", "/process_categories?limit=500")}
        self.unit = self.ok("POST", "/org_units", {"name": "Servis Masası"})["id"]
        self.olay = self.ok("POST", "/processes", {"name": "Olay Yönetimi", "category_id": cats["8.6.1"],
                                                   "owner": "zeynep", "org_unit_id": self.unit})["id"]
        self.degisiklik = self.ok("POST", "/processes", {"name": "Değişiklik Yönetimi", "category_id": cats["8.5.1"],
                                                         "abbreviation": "DEG"})["id"]
        self.cats = cats

    def doc(self, **data):
        data.setdefault("title", "Sentetik doküman")
        return self.ok("POST", "/documents", data)["id"]

    def get(self, doc_id, app=None):
        return self.ok("GET", f"/documents/{doc_id}/context", app=app)

    def act(self, doc_id, app=None, **body):
        return self.call("POST", f"/documents/{doc_id}/transition", body, app=app)

    def upload(self, doc_id, app=None):
        return self.ok("POST", f"/documents/{doc_id}/files", {"file_name": "d.pdf",
                                                             "content_base64": base64.b64encode(PDF).decode()}, app=app)

    def publish(self, doc_id, preparer, reviewer, approver):
        self.upload(doc_id, app=preparer)
        self.assertEqual(self.act(doc_id, preparer, action="submit", change_summary="İlk yayın")[0], 200)
        self.assertEqual(self.act(doc_id, reviewer, action="check")[0], 200)
        status, body = self.act(doc_id, approver, action="approve")
        self.assertEqual(status, 200, body)
        return body


class Kodlama(DokumanTemel):
    def test_tur_ve_surec_kisaltmasi(self):
        first = self.get(self.doc(category="procedure", process_id=self.olay))
        self.assertEqual(first["code"], "PR-OLY-001")                              # kısaltma addan üretildi
        self.assertEqual(self.ok("GET", f"/processes/{self.olay}")["abbreviation"], "OLY")
        self.assertEqual(self.get(self.doc(category="procedure", process_id=self.olay))["code"], "PR-OLY-002")
        self.assertEqual(self.get(self.doc(category="instruction", process_id=self.degisiklik))["code"], "TL-DEG-001")
        self.assertEqual(self.get(self.doc(category="policy"))["code"], "POL-GNL-001")
        # önizleme sayacı ilerletmez
        preview = self.ok("GET", f"/documents-code-preview?category=procedure&process_id={self.olay}")
        self.assertEqual(preview["code"], "PR-OLY-003")
        self.assertEqual(self.get(self.doc(category="procedure", process_id=self.olay))["code"], "PR-OLY-003")
        # hiç yayımlanmamış taslakta tür/süreç değişirse kod yenilenir; kod API'den verilemez
        draft = self.doc(category="form", process_id=self.olay)
        self.assertEqual(self.get(draft)["code"], "FR-OLY-001")
        self.ok("PATCH", f"/documents/{draft}", {"process_id": self.degisiklik})
        self.assertEqual(self.get(draft)["code"], "FR-DEG-001")
        self.assertEqual(self.call("PATCH", f"/documents/{draft}", {"code": "X-1"})[0], 400)
        self.assertEqual(self.call("POST", "/documents", {"title": "x", "code": "X-1"})[0], 400)

    def test_kisaltma_kurallari_ve_politika(self):
        self.assertEqual(self.call("PATCH", f"/processes/{self.olay}", {"abbreviation": "DEG"})[0], 400)    # tekil
        self.assertEqual(self.call("PATCH", f"/processes/{self.olay}", {"abbreviation": "OLAYÇ"})[0], 400)  # Türkçe harf
        self.assertEqual(self.call("PATCH", f"/processes/{self.olay}", {"abbreviation": "O"})[0], 400)
        self.ok("PATCH", f"/processes/{self.olay}", {"abbreviation": "inc"})
        self.assertEqual(self.ok("GET", f"/processes/{self.olay}")["abbreviation"], "INC")
        policies = {p["code"]: p for p in self.ok("GET", "/policies?limit=500")}
        fmt = policies["documents.code_format"]
        for bad in ({"pattern": "{process}-{seq}"}, {"pattern": "{type}-{seq}-{process}"}, {"pattern": "{type}{seq}", "digits": 9},
                    {"pattern": "{type} {seq}"}):
            self.assertEqual(self.call("PATCH", f"/policies/{fmt['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps(bad)})[0], 400, bad)
        self.ok("PATCH", f"/policies/{fmt['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps({"pattern": "{process}.{type}.{seq}", "digits": 4})})
        types = policies["documents.types"]
        value = json.loads(types["value_json"])
        value["procedure"]["abbr"] = "POL"                                           # iki türde aynı kısaltma
        self.assertEqual(self.call("PATCH", f"/policies/{types['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps(value)})[0], 400)
        value["procedure"]["abbr"] = "PRS"
        self.ok("PATCH", f"/policies/{types['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps(value)})
        self.assertEqual(self.get(self.doc(category="procedure", process_id=self.olay))["code"], "INC.PRS.0001")


class KlasorVeHiyerarsi(DokumanTemel):
    def test_onerilen_klasorler_ve_yerlesim(self):
        folders = self.ok("GET", "/document_folders?limit=500")
        names = {f["name"]: f for f in folders}
        for name in ("Politikalar ve yönetim sistemi", "Süreç dokümanları", "Formlar ve şablonlar", "Kayıtlar",
                     "Dış kaynaklı dokümanlar"):
            self.assertIn(name, names)
        proc_root = names["Süreç dokümanları"]["id"]
        resolve = next(f for f in folders if f["parent_id"] == proc_root and f["category_id"] == self.cats["8.6"])
        self.assertTrue(resolve["code"].startswith("KLS-"))
        self.assertEqual(self.get(self.doc(category="procedure", process_id=self.olay))["folder_id"], resolve["id"])
        self.assertEqual(self.get(self.doc(category="procedure"))["folder_id"], proc_root)       # süreçsiz: kök
        self.assertEqual(self.get(self.doc(category="form", process_id=self.olay))["folder_id"],
                         names["Formlar ve şablonlar"]["id"])
        self.assertEqual(self.get(self.doc(category="policy"))["folder_id"], names["Politikalar ve yönetim sistemi"]["id"])
        chosen = self.get(self.doc(category="procedure", folder_id=names["Dış kaynaklı dokümanlar"]["id"]))
        self.assertEqual(chosen["folder"]["path"][-1]["name"], "Dış kaynaklı dokümanlar")
        # klasör kuralları: döngü, bilinmeyen tür, dolu klasör pasifleşmez, yalnızca yönetici
        self.assertEqual(self.call("PATCH", f"/document_folders/{proc_root}", {"parent_id": resolve["id"]})[0], 400)
        self.assertEqual(self.call("POST", "/document_folders", {"name": "X", "doc_types": "memo"})[0], 400)
        self.assertEqual(self.call("PATCH", f"/document_folders/{resolve['id']}", {"active": 0})[0], 400)
        empty = self.ok("POST", "/document_folders", {"name": "Müşteri dokümanları", "parent_id": names["Dış kaynaklı dokümanlar"]["id"]})
        self.ok("PATCH", f"/document_folders/{empty['id']}", {"active": 0})
        self.assertEqual(self.call("POST", "/documents", {"title": "x", "folder_id": empty["id"]})[0], 400)
        manager = self.make(role="SUPPLIER_MANAGER", user="yonetici")
        self.assertEqual(self.call("POST", "/document_folders", {"name": "Y"}, app=manager)[0], 403)

    def test_hiyerarsi_kurallari(self):
        policy = self.doc(title="Bilgi Güvenliği Politikası", category="policy")
        process = self.doc(title="Olay Yönetimi Süreç Tanımı", category="process", process_id=self.olay, parent_id=policy)
        procedure = self.doc(title="Olay Prosedürü", category="procedure", parent_id=process)
        self.assertEqual(self.get(procedure)["process_id"], self.olay)                 # süreç üst dokümandan
        self.assertEqual(self.get(procedure)["code"], "PR-OLY-001")
        instruction = self.doc(title="Sınıflandırma Talimatı", category="instruction", parent_id=procedure)
        form = self.doc(title="Olay Formu", category="form", parent_id=instruction)
        status, body = self.call("POST", "/documents", {"title": "x", "category": "instruction", "parent_id": policy})
        self.assertEqual(status, 400)
        self.assertIn("Prosedür", body["error"])
        self.assertEqual(self.call("POST", "/documents", {"title": "x", "category": "policy", "parent_id": procedure})[0], 400)
        self.assertEqual(self.call("PATCH", f"/documents/{process}", {"parent_id": form})[0], 400)           # döngü
        self.assertEqual(self.call("PATCH", f"/documents/{procedure}", {"category": "form"})[0], 400)        # alt talimat kalamaz
        ctx = self.get(procedure)
        self.assertEqual([a["id"] for a in ctx["ancestors"]], [policy, process])
        self.assertEqual([d["id"] for d in ctx["descendants"]], [instruction, form])
        self.assertIn("instruction", ctx["child_types"])
        self.assertEqual(ctx["parent_types"], ["process", "policy"])
        # süreç kartında dokümanlar ağaç için üst bağıyla gelir
        listed = {d["id"]: d for d in self.ok("GET", f"/processes/{self.olay}/context")["documents"]}
        self.assertEqual(listed[instruction]["parent_id"], procedure)


class OnayAkisi(DokumanTemel):
    def setUp(self):
        super().setUp()
        self.ayse = self.make(role="SUPPLIER_MANAGER", user="ayse")
        self.deniz = self.make(role="SUPPLIER_MANAGER", user="deniz")
        self.selin = self.make(role="SUPPLIER_MANAGER", user="selin")
        self.d = self.ok("POST", "/documents", {"title": "Olay Prosedürü", "category": "procedure", "process_id": self.olay,
                                                "owner": "ayse"}, app=self.ayse)["id"]
        self.upload(self.d, app=self.ayse)

    def submit(self, summary="Değişiklik"):
        return self.act(self.d, self.ayse, action="submit", change_summary=summary)

    def test_uc_kisi_ve_gorev_ayriligi(self):
        status, body = self.submit()
        self.assertEqual(status, 400)
        self.assertIn("Kontrol eden", body["error"])
        self.ok("PATCH", f"/documents/{self.d}", {"reviewer": "ayse"}, app=self.ayse)
        self.assertEqual(self.submit()[0], 400)                                          # hazırlayan kontrol edemez
        self.ok("PATCH", f"/documents/{self.d}", {"reviewer": "deniz", "approver": "deniz"}, app=self.ayse)
        self.assertEqual(self.submit()[0], 400)                                          # kontrol eden ≠ onaylayan
        self.ok("PATCH", f"/documents/{self.d}", {"approver": "selin"}, app=self.ayse)
        status, body = self.submit("İlk yayın")
        self.assertEqual((status, body["status"]), (200, "in_check"))
        self.assertEqual(self.act(self.d, self.selin, action="check")[0], 403)          # atanmış kontrol eden değil
        self.assertEqual(self.act(self.d, self.ayse, action="check")[0], 403)
        self.assertEqual(self.act(self.d, self.deniz, action="approve")[0], 409)        # önce kontrol
        work = self.ok("GET", "/my-work", app=self.deniz)
        self.assertEqual([x["id"] for x in work["documents_to_check"]], [self.d])
        self.assertEqual(self.act(self.d, self.deniz, action="reject")[0], 400)          # gerekçe zorunlu
        self.assertEqual(self.act(self.d, self.deniz, action="reject", note="Kapsam eksik")[1]["status"], "draft")
        self.assertEqual(self.submit("Kapsam tamamlandı")[0], 200)
        checked = self.act(self.d, self.deniz, action="check", note="Uygun")[1]
        self.assertEqual((checked["status"], checked["checked_by"]), ("in_review", "deniz"))
        self.assertEqual([x["id"] for x in self.ok("GET", "/my-work", app=self.selin)["documents_to_approve"]], [self.d])
        self.assertEqual(self.ok("GET", "/my-work", app=self.deniz)["documents_to_approve"], [])
        self.assertEqual(self.act(self.d, self.deniz, action="approve")[0], 403)        # kontrol eden onaylamaz
        status, published = self.act(self.d, self.selin, action="approve")
        self.assertEqual((status, published["status"], published["code"]), (200, "published", "PR-OLY-001"))
        rev = published["revisions"][0]
        self.assertEqual((rev["prepared_by"], rev["checked_by"], rev["approved_by"], rev["reason"]), ("ayse", "deniz", "selin", "new"))
        self.assertEqual([e["event"] for e in published["events"]],
                         ["approved", "checked", "submitted", "returned", "submitted", "created"])
        self.assertEqual(published["events"][3]["note"], "Kapsam eksik")
        with self.db() as db, self.assertRaises(Exception):
            db.execute("UPDATE tdr_document_events SET note='x'")
        # yayından sonra kod ve tür sabit; tür değişmez, klasör ve üst veri değişir
        self.assertEqual(self.call("PATCH", f"/documents/{self.d}", {"category": "instruction"}, app=self.ayse)[0], 409)
        self.ok("PATCH", f"/documents/{self.d}", {"process_id": self.degisiklik}, app=self.ayse)
        self.assertEqual(self.get(self.d)["code"], "PR-OLY-001")

    def test_kontrol_adimi_politikayla_kapatilir(self):
        policy = next(p for p in self.ok("GET", "/policies?limit=500") if p["code"] == "documents.check_step")
        self.assertEqual(self.call("PATCH", f"/policies/{policy['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": "\"evet\""})[0], 400)
        self.ok("PATCH", f"/policies/{policy['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": "false"})
        self.ok("PATCH", f"/documents/{self.d}", {"approver": "selin"}, app=self.ayse)
        self.assertEqual(self.submit()[1]["status"], "in_review")                       # kontrol eden yoksa doğrudan onaya

    def test_revizyon_nedeni_gozden_gecirme_ve_arsiv(self):
        self.ok("PATCH", f"/documents/{self.d}", {"reviewer": "deniz", "approver": "selin"}, app=self.ayse)
        self.submit("İlk yayın")
        self.act(self.d, self.deniz, action="check")
        self.act(self.d, self.selin, action="approve")
        self.assertEqual(self.act(self.d, self.ayse, action="revise", reason="tanımsız")[0], 400)
        started = self.act(self.d, self.ayse, action="revise", reason="audit_finding", note="BUL-2026-0004")[1]
        self.assertEqual((started["status"], started["revision_reason"]), ("draft", "audit_finding"))
        self.assertIn("Denetim bulgusu", started["events"][0]["note"])
        self.upload(self.d, app=self.ayse)
        self.submit("Bulgu kapatıldı")
        self.act(self.d, self.deniz, action="check")
        second = self.act(self.d, self.selin, action="approve")[1]
        self.assertEqual((second["revisions"][0]["revision"], second["revisions"][0]["reason"]), (2, "audit_finding"))
        self.assertIsNone(second["revision_reason"])
        # gözden geçirme: değişiklik yok → tarih ileri, olay kaydı
        with self.db() as db:
            db.execute("UPDATE tdr_documents SET review_date='2026-01-01' WHERE id=?", (self.d,))
        self.assertEqual(self.act(self.d, self.ayse, action="confirm_review")[0], 400)   # not zorunlu
        viewer_like = self.make(role="UNIT_USER", user="birim", units=str(self.unit))
        self.assertEqual(self.act(self.d, viewer_like, action="confirm_review", note="x")[0], 403)
        reviewed = self.act(self.d, self.ayse, action="confirm_review", note="Süreç değişmedi")[1]
        self.assertGreater(reviewed["review_date"], date.today().isoformat())
        self.assertEqual(reviewed["events"][0]["event"], "review_confirmed")
        self.assertEqual(reviewed["current_revision"], 2)
        # arşiv: gerekçe zorunlu, yerine geçen yürürlükte olmalı, saklama bitişi, değiştirilemez
        other = self.doc(title="Yeni Olay Prosedürü", category="procedure", process_id=self.olay)
        self.assertEqual(self.act(self.d, self.selin, action="archive")[0], 400)
        self.assertEqual(self.act(self.d, self.selin, action="archive", note="Birleşti", superseded_by=other)[0], 400)
        self.assertEqual(self.act(self.d, self.selin, action="archive", note="Birleşti", superseded_by=self.d)[0], 400)
        self.assertEqual(self.act(self.d, viewer_like, action="archive", note="x")[0], 403)
        archived = self.act(self.d, self.selin, action="archive", note="Olay ve problem prosedürleri ayrıldı")[1]
        self.assertEqual((archived["status"], archived["archived_by"]), ("archived", "selin"))
        self.assertEqual(archived["retain_until"][:4], str(date.today().year + 10))
        self.assertEqual(self.call("PATCH", f"/documents/{self.d}", {"owner": "x"}, app=self.ayse)[0], 409)
        self.assertEqual(self.act(self.d, self.ayse, action="revise", reason="other")[0], 409)
        self.assertEqual(self.call("POST", "/documents", {"title": "x", "category": "instruction", "parent_id": self.d})[0], 400)
        lib = self.ok("GET", "/documents-library")
        row = next(x for x in lib["documents"] if x["id"] == self.d)
        self.assertEqual(row["status"], "archived")
        self.assertEqual(lib["rules"]["archive_retention_years"], 10)
        self.assertIn("documents.types", lib["rules"]["policies"])

    def test_baglanti_revizyonla_degisir_ve_yururlukteki_icerik_son_revizyondur(self):
        """SDV-AN-14/15: yayımlanmış dokümanın bağlantısı revizyon açmadan değişmez; revizyon kaydı bağlantıyı
        saklar; son revizyon yalnızca bağlantıyla yayımlandıysa önceki dosya yürürlükte gösterilmez."""
        self.ok("PATCH", f"/documents/{self.d}", {"reviewer": "deniz", "approver": "selin"}, app=self.ayse)
        self.submit("İlk yayın")
        self.act(self.d, self.deniz, action="check")
        first = self.act(self.d, self.selin, action="approve")[1]
        self.assertEqual(first["current_file"]["revision"], 1)
        self.assertEqual(self.call("PATCH", f"/documents/{self.d}", {"reference_url": "https://ornek.test/v2"},
                                   app=self.ayse)[0], 409)
        self.ok("PATCH", f"/documents/{self.d}", {"description": "Künye değişebilir"}, app=self.ayse)
        # ikinci revizyon dosyasız, yalnızca bağlantıyla
        self.act(self.d, self.ayse, action="revise", reason="improvement")
        with self.db() as db:
            db.execute("UPDATE tdr_documents SET draft_file_id=NULL WHERE id=?", (self.d,))
        self.ok("PATCH", f"/documents/{self.d}", {"reference_url": "https://ornek.test/v2"}, app=self.ayse)
        self.submit("Bağlantıya taşındı")
        self.act(self.d, self.deniz, action="check")
        second = self.act(self.d, self.selin, action="approve")[1]
        self.assertEqual(second["revisions"][0]["reference_url"], "https://ornek.test/v2")
        self.assertIsNone(second["revisions"][1]["reference_url"])
        self.assertIsNone(second["current_file"])                     # Rev. 1 dosyası yürürlükte sayılmaz
        self.assertEqual(second["current_link"], "https://ornek.test/v2")
        self.assertEqual(self.call("PATCH", f"/documents/{self.d}", {"reference_url": "https://ornek.test/v3"},
                                   app=self.ayse)[0], 409)

    def test_eski_gecersiz_kayit_arsive_goc(self):
        from tedarik.migrate import _document_archive
        with self.db() as db:
            db.execute("UPDATE tdr_documents SET status='obsolete', retention_years=3 WHERE id=?", (self.d,))
            _document_archive(db)
        doc = self.get(self.d)
        self.assertEqual(doc["status"], "archived")
        self.assertEqual(int(doc["retain_until"][:4]), int(str(doc["archived_at"])[:4]) + 3)


class SurecBazliErisim(DokumanTemel):
    def test_gizli_dokuman_dosyasi_surec_bazli_acilir(self):
        ayse = self.make(role="SUPPLIER_MANAGER", user="ayse")
        deniz = self.make(role="SUPPLIER_MANAGER", user="deniz")
        doc = self.ok("POST", "/documents", {"title": "Major Olay İletişim Talimatı", "category": "instruction",
                                             "process_id": self.olay, "confidentiality": "confidential",
                                             "reviewer": "deniz", "approver": "selin"}, app=ayse)["id"]
        published = self.publish(doc, ayse, deniz, self.make(role="SUPPLIER_MANAGER", user="selin"))
        file_id = published["current_file"]["file_id"]
        outsider = self.make(role="VIEWER", user="mehmet")
        ctx = self.get(doc, app=outsider)
        self.assertEqual((ctx["access"]["open"], ctx["access"]["protected"], ctx["access"]["contact"]), (False, True, "zeynep"))
        self.assertEqual((ctx["files"], ctx["current_file"]), ([], None))
        status, body = self.call("GET", f"/documents/{doc}/files/{file_id}", app=outsider)
        self.assertEqual(status, 403)
        self.assertIn("zeynep", body["error"])
        self.assertTrue(next(d for d in self.ok("GET", "/documents-library", app=outsider)["documents"] if d["id"] == doc)["locked"])
        # genel dosya ve revizyon listeleri korunan dokümanı göstermez (analiz SDV-AN-28)
        for app in (outsider, ayse):
            self.assertNotIn(doc, {f["document_id"] for f in self.ok("GET", "/document_files", app=app)})
            self.assertNotIn(doc, {r["document_id"] for r in self.ok("GET", "/document_revisions", app=app)})
        for app in (self.make(role="AUDITOR", user="denetci"), self.app):
            self.assertIn(doc, {f["document_id"] for f in self.ok("GET", "/document_files", app=app)})
            self.assertIn(doc, {r["document_id"] for r in self.ok("GET", "/document_revisions", app=app)})
        # süreç birimi, süreç sahibi, doküman sorumlusu, iç denetçi ve Yönetici açar
        for app in (self.make(role="VIEWER", user="birimden", units=str(self.unit)), self.make(role="VIEWER", user="zeynep"),
                    deniz, self.make(role="AUDITOR", user="denetci"), self.app):
            self.assertEqual(self.call("GET", f"/documents/{doc}/files/{file_id}", app=app)[0], 200)
        # iç kullanım dokümanı herkese açık; korunan düzeyler politikadır
        policy = next(p for p in self.ok("GET", "/policies?limit=500") if p["code"] == "documents.protected_levels")
        self.assertEqual(self.call("PATCH", f"/policies/{policy['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": "[\"gizli\"]"})[0], 400)
        self.ok("PATCH", f"/policies/{policy['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": "[\"restricted\"]"})
        self.assertEqual(self.call("GET", f"/documents/{doc}/files/{file_id}", app=outsider)[0], 200)
        # okundu beyanı istenen kişi açar
        self.ok("PATCH", f"/policies/{policy['id']}", {"change_reason": "Test değişikliği gerekçesi", "value_json": "[\"confidential\", \"restricted\"]"})
        with self.db() as db:
            campaign = db.execute("INSERT INTO tdr_attestation_campaigns (code, title, document_id, statement, due_date, "
                                  "status, created_at) VALUES ('OKB-T','t',?,'s','2030-01-01','open','2026-01-01')",
                                  (doc,)).lastrowid
            db.execute("INSERT INTO tdr_attestations (campaign_id, username, created_at) VALUES (?,?,?)",
                       (campaign, "mehmet", "2026-01-01"))
        self.assertEqual(self.call("GET", f"/documents/{doc}/files/{file_id}", app=outsider)[0], 200)

    def test_ekranda_kisiler_gorunen_adla(self):
        with self.db() as db:
            for user, name in (("ayse", "Ayşe Örnek"), ("deniz", "Deniz Örnek")):
                db.execute("INSERT INTO users (username, email, display_name, is_active, created_at) VALUES (?,?,?,1,?)",
                           (user, f"{user}@ornek.test", name, "2026-01-01T00:00:00+00:00"))
        ayse = self.make(role="SUPPLIER_MANAGER", user="ayse")
        doc = self.ok("POST", "/documents", {"title": "Kişi adları", "category": "procedure", "owner": "ayse",
                                             "reviewer": "deniz", "approver": "Serbest Metin Onaylayan"}, app=ayse)["id"]
        people = self.ok("GET", "/documents-library")["people"]
        self.assertEqual((people["ayse"], people["deniz"]), ("Ayşe Örnek", "Deniz Örnek"))
        self.assertNotIn("Serbest Metin Onaylayan", people)                   # dizinde olmayan ad olduğu gibi gösterilir
        self.assertNotIn("zeynep", people)                                     # dizinde olmayan süreç sahibi eklenmez
        ctx = self.get(doc)
        self.assertEqual(ctx["people"]["ayse"], "Ayşe Örnek")                 # hazırlayan ve olay kaydını yapan
        self.assertEqual({e["actor"] for e in ctx["events"]}, {"ayse"})
