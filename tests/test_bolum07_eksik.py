"""Bölüm 07 (iş sürekliliği ve kriz yönetimi) [Eksik] açık noktaları, K-069: BİA iadesi ve onayda kilit, onay anı
görüntüsü ve sürüm, RTO / RPO / tedarikçi taahhüdü açıkları, kaynak gereksinimleri, kaldırılabilir bağlar, BİA'dan risk,
tek geçerli BİA, plan onay akışı ve içerik koşulları, kurtarılacak uygulamalar, adım sırası, strateji seçenekleri,
tatbikat programı, iptal gerekçesi, plana geri besleme, katılımcılar, kriz görevleri ve gecikme uyarısı, etkilenen
BİA'lar, kayıp olayı ve iletişim hedef kitlesi, tedarikçi tarafından süreklilik görünümü. Veriler sentetiktir."""
import json
import unittest
from datetime import date, datetime, timedelta

from test_bolum07_sureklilik import NOW, PLAN_TEXT, Base07, add_user, ago
from test_tedarik import KEY

TODAY = date.today().isoformat()
LESSONS = "Geçiş betiği elle çalıştırıldı; otomatikleştirilmeli"


class Base0769(Base07):
    def setUp(self):
        super().setUp()
        with self.db() as db:
            add_user(db, "onayci", "SUPPLIER_MANAGER", "Onaycı Kişi")
            add_user(db, "zeynep", "UNIT_USER", "Zeynep Demir")
            add_user(db, "mehmet", "UNIT_USER", "Mehmet Kaya")

    def policy(self, code, value, expect=200):
        item = next(p for p in self.ok("GET", "/policies") if p["code"] == code)
        status, reply = self.call("PATCH", f"/policies/{item['id']}", {"change_reason": "Test değişikliği gerekçesi",
                                                                       "value_json": json.dumps(value)})
        self.assertEqual(status, expect, reply)

    def sent(self, event):
        with self.db() as db:
            return [(r["username"], r["subject"]) for r in db.execute(
                "SELECT username, subject FROM tdr_notifications WHERE event=? AND channel='email' ORDER BY id",
                (event,)).fetchall()]

    def ci(self, sys_id, name):
        payload = {"items": [{"sys_id": sys_id, "name": name, "ci_class": "business_app", "environment": "production",
                              "business_criticality": "critical"}]}
        self.app.dispatch("POST", "/api/tdr/cmdb/cis/bulk", {"X-API-Key": KEY}, json.dumps(payload).encode())
        return next(c["id"] for c in self.ok("GET", "/cmdb_cis") if c["name"] == name)

    def draft_bia(self, title="Ödeme BİA", rto=2, rpo=1, process=None, owner="zeynep"):
        bia = self.ok("POST", "/bias", {"title": title, "process_id": process or self.process, "owner": owner,
                                        "rto_hours": rto, "rpo_hours": rpo})["id"]
        self.impacts(bia)                                    # MTPD 24 saat → kritiklik "Yüksek"
        return bia

    def approve_bia(self, bia):
        self.ok("POST", f"/bias/{bia}/transition", {"action": "submit"})
        return self.ok("POST", f"/bias/{bia}/transition", {"action": "approve"}, app=self.manager)

    def draft_plan(self, title="Ödeme planı", plan_type="drp", bias=(), **extra):
        plan = self.ok("POST", "/bc_plans", {"title": title, "plan_type": plan_type, "owner": "mehmet", **PLAN_TEXT,
                                             **extra}, app=self.manager)["id"]
        if bias:
            self.ok("POST", f"/bc_plans/{plan}/bias", {"bia_ids": list(bias)}, app=self.manager)
        return plan

    def step(self, plan, action, phase="response", position=1, responsible="dev", minutes=30):
        return self.ok("POST", "/bc_plan_steps", {"plan_id": plan, "phase": phase, "position": position, "action": action,
                                                  "responsible": responsible, "target_minutes": minutes})["id"]

    def approve_plan(self, plan):
        self.ok("POST", f"/bc_plans/{plan}/transition", {"action": "submit"}, app=self.manager)
        return self.ok("POST", f"/bc_plans/{plan}/transition", {"action": "approve"})   # hazırlayan yonetici, onaylayan dev

    def exercise(self, plan, **extra):
        return self.ok("POST", "/bc_exercises", {"title": "Masa başı tatbikat", "plan_id": plan, "planned_date": TODAY,
                                                 "scenario": "Birincil veri merkezi erişilemez", **extra})["id"]


# ------------------------------------------------------------------ 7.1 BİA

class BiaOnayi(Base0769):
    def test_iade_gerekceli_ve_onayda_kilit(self):
        """BCM-AN-01: Onaydaki BİA iade edilir (gerekçe, dört göz, bildirim); Onayda içerik, matris ve bağlar kilitli."""
        bia = self.draft_bia()
        ci = self.ci("s1", "Ödeme Sistemi")
        self.ok("POST", f"/bias/{bia}/transition", {"action": "submit"})
        self.assertEqual(self.sent("bcm.approval")[0][0], "onayci")            # onay kuyruğu bildirimi
        self.assertIn("BİA onay bekliyor", self.sent("bcm.approval")[0][1])
        self.assertEqual(self.call("PATCH", f"/bias/{bia}", {"description": "Onayda değişiklik"})[0], 409)
        self.assertEqual(self.call("POST", f"/bias/{bia}/impacts", {"impacts": []})[0], 409)
        self.assertEqual(self.call("POST", "/bia_applications", {"bia_id": bia, "ci_id": ci})[0], 409)
        note = "RPO yedekleme aralığıyla uyumsuz; yeniden değerlendirin"
        self.assertEqual(self.call("POST", f"/bias/{bia}/transition", {"action": "return", "note": "kısa"},
                                   app=self.manager)[0], 400)
        self.assertEqual(self.call("POST", f"/bias/{bia}/transition", {"action": "return", "note": note})[0], 403)  # hazırlayan
        unit = self.make(role="UNIT_USER", user="zeynep")
        self.assertEqual(self.call("POST", f"/bias/{bia}/transition", {"action": "return", "note": note}, app=unit)[0], 403)
        back = self.ok("POST", f"/bias/{bia}/transition", {"action": "return", "note": note}, app=self.manager)
        self.assertEqual((back["status"], back["return_note"]), ("draft", note))
        self.assertEqual(self.call("PATCH", f"/bias/{bia}", {"return_note": None})[0], 400)    # salt okunur
        with self.db() as db:
            log = db.execute("SELECT description FROM tdr_audit_log WHERE method='RETURN' AND object_type='bias'").fetchone()
        self.assertEqual(log["description"], note)
        returned = [s for s in self.sent("bcm.approval") if "iade edildi" in s[1]]
        self.assertEqual([u for u, _ in returned], ["zeynep"])                 # sahip (hazırlayan dev kullanıcı değil)
        self.ok("PATCH", f"/bias/{bia}", {"rpo_hours": 0.5})                    # taslakta düzeltilir
        approved = self.approve_bia(bia)
        self.assertEqual((approved["status"], approved["return_note"]), ("approved", None))

    def test_surum_numarasi_ve_onay_goruntusu(self):
        """BCM-AN-02: her onayda sürüm artar; etki matrisi ve bağlarla içerik değiştirilemez görüntüye yazılır."""
        bia = self.draft_bia(rto=2)
        ci = self.ci("s1", "Ödeme Sistemi")
        self.ok("POST", "/bia_applications", {"bia_id": bia, "ci_id": ci, "required_rto_hours": 2})
        self.assertEqual(self.approve_bia(bia)["version"], 1)
        self.ok("POST", f"/bias/{bia}/transition", {"action": "revise"})
        self.ok("PATCH", f"/bias/{bia}", {"rto_hours": 1})
        self.assertEqual(self.call("PATCH", f"/bias/{bia}", {"version": 7})[0], 400)
        self.assertEqual(self.approve_bia(bia)["version"], 2)
        versions = self.ok("GET", f"/bias/{bia}/context")["versions"]
        self.assertEqual([v["version"] for v in versions], ["2", "1"])
        self.assertEqual(versions[0]["approved_by"], "yonetici")
        first = json.loads(self.ok("GET", f"/bcm_versions/{versions[1]['id']}")["content_json"])
        self.assertEqual((first["record"]["rto_hours"], first["record"]["status"]), (2, "approved"))
        self.assertEqual([a["name"] for a in first["applications"]], ["Ödeme Sistemi"])
        self.assertEqual(len(first["impacts"]), 8)
        self.assertEqual(json.loads(self.ok("GET", f"/bcm_versions/{versions[0]['id']}")["content_json"])["record"]
                         ["rto_hours"], 1)
        self.assertGreaterEqual(self.call("PATCH", f"/bcm_versions/{versions[1]['id']}", {"version": "9"})[0], 400)
        with self.assertRaises(Exception):
            with self.db() as db:
                db.execute("UPDATE tdr_bcm_versions SET content_json='{}' WHERE object_id=?", (bia,))


class BiaAciklari(Base0769):
    def gaps(self, bia):
        return self.ok("GET", f"/bias/{bia}/context")["gaps"]

    def test_rto_ve_rpo_yedekleme_karsilastirmasi(self):
        """BCM-AN-05: uygulamanın gereken RTO'su BİA RTO'sundan uzunsa ve CMDB yedekleme aralığı RPO'yu aşıyorsa açık."""
        bia = self.draft_bia(rto=2, rpo=0.5)
        ci = self.ci("s1", "Ödeme Sistemi")
        self.assertEqual(self.call("PATCH", f"/cmdb_cis/{ci}", {"backup_interval_hours": -1})[0], 400)
        self.ok("POST", "/bia_applications", {"bia_id": bia, "ci_id": ci, "required_rto_hours": 4})
        gaps = self.gaps(bia)
        self.assertIn("Ödeme Sistemi: gereken RTO (4 saat) BİA RTO'sundan (2 saat) uzun; süreç hedef sürede kurtarılamaz",
                      gaps)
        self.assertIn("Ödeme Sistemi: CMDB'de yedekleme aralığı tanımlı değil; RPO (0,5 saat) doğrulanamıyor", gaps)
        self.ok("PATCH", f"/cmdb_cis/{ci}", {"backup_interval_hours": 1})       # ServiceNow'dan gelen CI'da yerel alan
        self.assertIn("Ödeme Sistemi: yedekleme aralığı (1 saat) RPO'dan (0,5 saat) uzun; kabul edilebilir veri kaybı "
                      "aşılır", self.gaps(bia))
        self.ok("PATCH", f"/cmdb_cis/{ci}", {"backup_interval_hours": 0.25})
        link = self.ok("GET", f"/bia_applications?bia_id={bia}")[0]["id"]
        self.ok("PATCH", f"/bia_applications/{link}", {"required_rto_hours": 2})
        self.assertFalse([g for g in self.gaps(bia) if g.startswith("Ödeme Sistemi")])
        self.assertEqual(self.ok("GET", f"/cmdb_cis/{ci}/context")["bias"][0]["rpo_hours"], 0.5)

    def test_ozet_aciklari_plansiz_onayli_bia(self):
        """BCM-AN-08: sunucunun hesapladığı açıklar Özet'te; onaylı BİA'yı kapsayan plan yoksa açık olarak görünür."""
        bia = self.draft_bia()
        self.assertNotIn("Bu BİA'yı kapsayan iş sürekliliği planı yok", self.gaps(bia))     # taslakta aranmaz
        self.approve_bia(bia)
        self.assertIn("Bu BİA'yı kapsayan iş sürekliliği planı yok", self.gaps(bia))
        self.draft_plan(bias=[bia])
        self.assertNotIn("Bu BİA'yı kapsayan iş sürekliliği planı yok", self.gaps(bia))

    def test_tedarikci_taahhudu_tek_kaynak_ve_angajman(self):
        """BCM-AN-37/38: angajman seçilen tedarikçinin olmalı; taahhüt RTO'yu aşarsa ve tek kaynakta açık."""
        unit, item, supplier, engagement = self.base_data()
        other = self.ok("POST", "/suppliers", {"name": "Yedek Bilişim A.Ş.", "tax_id": "9876543210", "tier": "important"})["id"]
        other_engagement = self.ok("POST", "/engagements", {"supplier_id": other, "catalog_item_id": item,
                                                            "org_unit_id": unit, "business_owner": "ayse"})["id"]
        bia = self.draft_bia(rto=2)
        body = {"bia_id": bia, "supplier_id": supplier}
        self.assertEqual(self.call("POST", "/bia_suppliers", {**body, "engagement_id": other_engagement})[0], 400)
        self.assertEqual(self.call("POST", "/bia_suppliers", {**body, "committed_rto_hours": -2})[0], 400)
        self.assertEqual(self.call("POST", "/bia_suppliers", {**body, "alternative": "belki"})[0], 400)
        link = self.ok("POST", "/bia_suppliers", {**body, "engagement_id": engagement, "committed_rto_hours": 8,
                                                  "alternative": "none"})["id"]
        self.assertEqual(self.call("PATCH", f"/bia_suppliers/{link}", {"engagement_id": other_engagement})[0], 400)
        context = self.ok("GET", f"/bias/{bia}/context")
        self.assertEqual(context["suppliers"][0]["engagement_id"], engagement)
        self.assertIn("Örnek Bilişim A.Ş.: tedarikçinin RTO taahhüdü (8 saat) BİA RTO'sundan (2 saat) uzun", context["gaps"])
        self.assertIn("Örnek Bilişim A.Ş.: alternatif tedarikçi yok (tek kaynak); kritik / yüksek süreç için çözüm seçin",
                      context["gaps"])
        self.ok("PATCH", f"/bia_suppliers/{link}", {"committed_rto_hours": 1.5, "alternative": "ready"})
        self.assertFalse([g for g in self.gaps(bia) if g.startswith("Örnek Bilişim")])

    def test_dolayli_tedarikci_ve_firma_360_surekliligi(self):
        """BCM-AN-39/35: CI'ın destek veren tedarikçisi BİA'da dolaylı bağımlılık; tedarikçi ekranında bağımlı BİA'lar."""
        _, _, cloud, _ = self.base_data()
        direct = self.ok("POST", "/suppliers", {"name": "Kart Altyapısı A.Ş.", "tax_id": "1112223334", "tier": "important"})["id"]
        self.ok("POST", "/engagements", {"supplier_id": direct, "catalog_item_id": self.ok("GET", "/catalog_items")[0]["id"],
                                         "org_unit_id": self.ok("GET", "/org_units")[0]["id"], "business_owner": "ayse"})
        self.ok("POST", "/supplier_risks", {"title": "Bölgesel kesinti", "category": "concentration", "owner": "a",
                                            "supplier_id": cloud})
        ci = self.ci("s1", "Ödeme Sistemi")
        self.ok("PATCH", f"/cmdb_cis/{ci}", {"supplier_id": cloud})
        bia = self.draft_bia(rto=2)
        self.ok("POST", "/bia_applications", {"bia_id": bia, "ci_id": ci})
        self.ok("POST", "/bia_suppliers", {"bia_id": bia, "supplier_id": direct, "alternative": "ready"})
        context = self.ok("GET", f"/bias/{bia}/context")
        self.assertEqual([(s["id"], s["via"], s["open_risks"]) for s in context["indirect_suppliers"]],
                         [(cloud, ["Ödeme Sistemi"], 1)])
        self.assertIn("Örnek Bilişim A.Ş. (dolaylı, Ödeme Sistemi): 1 açık tedarikçi riski", context["gaps"])
        self.approve_bia(bia)
        plan = self.approve_plan(self._plan_with_step(bia))["id"]
        view = self.ok("GET", f"/suppliers/{cloud}/continuity")
        self.assertEqual(([b["id"] for b in view["direct"]], [b["id"] for b in view["indirect"]]), ([], [bia]))
        self.assertEqual(view["indirect"][0]["ci_name"], "Ödeme Sistemi")
        self.assertEqual(([p["id"] for p in view["plans"]], view["min_rto_hours"], view["critical"]), ([plan], 2, 1))
        view = self.ok("GET", f"/suppliers/{direct}/continuity")
        self.assertEqual(([b["id"] for b in view["direct"]], view["indirect"]), ([bia], []))
        self.assertEqual(self.call("GET", f"/suppliers/{direct}/continuity", headers={"X-API-Key": KEY})[0], 403)

    def _plan_with_step(self, bia):
        plan = self.draft_plan(bias=[bia])
        self.step(plan, "İkincil merkeze geç", phase="recovery")
        return plan


# ------------------------------------------------------------------ bağlar ve kaynaklar

class BiaBaglari(Base0769):
    def test_kaynak_gereksinimleri_ve_veri_katalogu(self):
        """BCM-AN-06: personel, konum, ekipman ve hayati kayıt yapılandırılmış; hayati kayıt veri kataloğuna bağlanır."""
        bia = self.draft_bia()
        with self.db() as db:
            source = db.execute("INSERT INTO tdr_data_sources (code, name, created_at) VALUES ('VK-0901', "
                                "'Çekirdek bankacılık', ?)", (NOW,)).lastrowid
            table = db.execute("INSERT INTO tdr_data_tables (source_id, name, created_at) VALUES (?, 'musteri_hesap', ?)",
                               (source, NOW)).lastrowid
        base = {"bia_id": bia, "resource_type": "staff", "name": "Ödeme operasyon ekibi"}
        self.assertEqual(self.call("POST", "/bia_resources", {**base, "quantity": -1})[0], 400)
        self.assertEqual(self.call("POST", "/bia_resources", {**base, "needed_within_hours": -4})[0], 400)
        self.assertEqual(self.call("POST", "/bia_resources", {**base, "resource_type": "robot"})[0], 400)
        self.assertEqual(self.call("POST", "/bia_resources", {**base, "resource_type": "vital_record",
                                                              "data_table_id": 99999})[0], 400)
        self.ok("POST", "/bia_resources", {**base, "quantity": 6, "needed_within_hours": 4})
        self.ok("POST", "/bia_resources", {"bia_id": bia, "resource_type": "location", "name": "Ankara yedek ofis",
                                           "quantity": 20, "needed_within_hours": 24})
        self.ok("POST", "/bia_resources", {"bia_id": bia, "resource_type": "vital_record", "name": "Müşteri hesap kayıtları",
                                           "data_table_id": table})
        resources = self.ok("GET", f"/bias/{bia}/context")["resources"]
        self.assertEqual([(r["resource_type"], r["data_table_name"]) for r in resources],
                         [("location", None), ("staff", None), ("vital_record", "musteri_hesap")])
        self.approve_bia(bia)
        version = self.ok("GET", f"/bias/{bia}/context")["versions"][0]
        content = json.loads(self.ok("GET", f"/bcm_versions/{version['id']}")["content_json"])
        self.assertEqual(len(content["resources"]), 3)
        self.assertEqual(self.call("POST", "/bia_resources", {**base, "name": "Ek ekip"})[0], 409)   # onaylı BİA kilitli

    def test_bag_kaldirma_geri_alma_ve_ust_kayit_sabit(self):
        """BCM-AN-07: bağ silinmez "Kaldırıldı" olur, geri alınır; BİA'sı değişmez; onaylı BİA'da kaldırılamaz."""
        bia = self.draft_bia()
        other = self.draft_bia("Başka BİA")
        ci = self.ci("s1", "Ödeme Sistemi")
        risk = self.ok("POST", "/supplier_risks", {"title": "Tek ödeme sağlayıcısı", "category": "concentration",
                                                   "owner": "a", "entity_name": "Ödeme hizmeti"})["id"]
        app_link = self.ok("POST", "/bia_applications", {"bia_id": bia, "ci_id": ci})["id"]
        risk_link = self.ok("POST", "/bia_risks", {"bia_id": bia, "risk_id": risk})["id"]
        self.assertEqual(self.call("PATCH", f"/bia_applications/{app_link}", {"bia_id": other})[0], 400)
        self.assertGreaterEqual(self.call("DELETE", f"/bia_applications/{app_link}")[0], 400)
        self.assertEqual([b["id"] for b in self.ok("GET", f"/supplier_risks/{risk}/context")["bias"]], [bia])
        self.ok("PATCH", f"/bia_applications/{app_link}", {"status": "removed"})
        self.ok("PATCH", f"/bia_risks/{risk_link}", {"status": "removed"})
        context = self.ok("GET", f"/bias/{bia}/context")
        self.assertEqual((context["applications"], context["risks"]), ([], []))
        self.assertEqual(([a["link_id"] for a in context["removed"]["applications"]],
                          [r["link_id"] for r in context["removed"]["risks"]]), ([app_link], [risk_link]))
        self.assertEqual(self.ok("GET", f"/supplier_risks/{risk}/context")["bias"], [])
        status, reply = self.call("POST", "/bia_applications", {"bia_id": bia, "ci_id": ci})
        self.assertEqual(status, 400)
        self.assertIn("Geri al", reply["error"])
        self.ok("PATCH", f"/bia_applications/{app_link}", {"status": "active"})
        self.assertEqual(len(self.ok("GET", f"/bias/{bia}/context")["applications"]), 1)
        self.approve_bia(bia)
        self.assertEqual(self.call("PATCH", f"/bia_applications/{app_link}", {"status": "removed"})[0], 409)
        self.assertEqual(json.loads(self.ok("GET", f"/bcm_versions/{self.ok('GET', f'/bias/{bia}/context')['versions'][0]['id']}")
                                    ["content_json"])["risks"], [])                 # kaldırılmış bağ görüntüye girmez

    def test_bia_dan_risk_ve_risk_ekraninda_bia(self):
        """BCM-AN-09: BİA'dan kaynağı "İş etki analizi" olan risk açılır ve bağlanır; risk ekranında ilgili BİA'lar."""
        bia = self.draft_bia()
        body = {"title": "Ödeme altyapısının uzun kesintisi", "category": "continuity", "cause": "Tek veri merkezi",
                "risk_event": "Ödeme altyapısı saatlerce çalışmaz", "consequence": "Müşteri ödemeleri gecikir",
                "source": "manual", "status": "closed"}
        viewer = self.make(role="VIEWER", user="izleyici")
        self.assertEqual(self.call("POST", f"/bias/{bia}/risk", body, app=viewer)[0], 403)
        made = self.ok("POST", f"/bias/{bia}/risk", body)
        risk = self.ok("GET", f"/supplier_risks/{made['risk_id']}")
        code = self.ok("GET", f"/bias/{bia}")["code"]
        self.assertEqual((risk["source"], risk["origin_ref"], risk["process_id"], risk["status"], risk["owner"],
                          risk["entity_name"]),
                         ("bia", f"bia:{code}", self.process, "open", "zeynep", "Ödeme işlemleri"))
        self.assertEqual([r["id"] for r in made["bia"]["risks"]], [made["risk_id"]])
        self.assertEqual([b["id"] for b in self.ok("GET", f"/supplier_risks/{made['risk_id']}/context")["bias"]], [bia])
        self.approve_bia(bia)
        self.assertEqual(self.call("POST", f"/bias/{bia}/risk", body)[0], 409)


class TekGecerliBia(Base0769):
    def test_yeni_onay_oncekinin_yerini_alir(self):
        """BCM-AN-10: süreç ve şirket başına tek geçerli BİA; önceki "Yerini yenisi aldı" olur, harita ve raporlar
        geçerli BİA'yı kullanır, geçmiş korunur. Kural politikadan kapatılabilir."""
        old = self.approved_bia(rto=4)
        plan = self.approve_plan(self._plan(old))["id"]
        new = self.draft_bia("Ödeme BİA 2027", rto=1)
        self.approve_bia(new)
        old_row, new_row = self.ok("GET", f"/bias/{old}"), self.ok("GET", f"/bias/{new}")
        self.assertEqual((old_row["status"], old_row["superseded_by"], new_row["status"]), ("superseded", new, "approved"))
        self.assertEqual(self.call("PATCH", f"/bias/{old}", {"description": "Geçmişi değiştir"})[0], 409)
        self.assertEqual(self.call("POST", f"/bias/{old}/transition", {"action": "revise"})[0], 409)
        self.assertEqual(self.call("POST", f"/bias/{old}/transition", {"action": "archive"})[0], 409)
        self.assertEqual(self.ok("GET", f"/bias/{old}/context")["successor"]["id"], new)
        self.assertEqual([p["id"] for p in self.ok("GET", f"/bias/{new}/context")["predecessors"]], [old])
        with self.db() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) AS n FROM tdr_audit_log WHERE method='SUPERSEDE' AND "
                                        "object_type='bias'").fetchone()["n"], 1)
        process = next(p for p in self.ok("GET", "/processes-map")["processes"] if p["id"] == self.process)
        self.assertEqual(process["bia"]["id"], new)
        self.assertEqual([b["id"] for b in self.ok("GET", f"/processes/{self.process}/context")["bias"]], [new, old])
        warnings = self.ok("GET", f"/bc_plans/{plan}/context")["warnings"]
        self.assertTrue(any("yerini" in w and new_row["code"] in w for w in warnings), warnings)
        exercise = self.ok("GET", f"/bc_exercises/{self.exercise(plan)}")
        self.assertEqual(exercise["target_recovery_minutes"], 60)               # geçerli BİA'nın RTO'su (1 saat)
        crisis = self.ok("POST", "/bc_incidents/declare", {"title": "Ödeme kesintisi", "description": "Sentetik",
                                                           "plan_ids": [plan]})
        self.assertEqual([b["id"] for b in crisis["bias"]], [new])
        self.policy("bcm.single_valid_bia", "evet", expect=400)
        self.policy("bcm.single_valid_bia", False)
        third = self.draft_bia("Paralel BİA", rto=1)
        self.approve_bia(third)
        self.assertEqual((self.ok("GET", f"/bias/{new}")["status"], self.ok("GET", f"/bias/{third}")["status"]),
                         ("approved", "approved"))

    def _plan(self, bia):
        plan = self.draft_plan(bias=[bia])
        self.step(plan, "İkincil merkeze geç", phase="recovery")
        return plan


# ------------------------------------------------------------------ 7.2 planlar

class PlanOnayi(Base0769):
    def test_onay_kuyrugu_iade_ve_bildirimler(self):
        """BCM-AN-13: plan Onayda ara durumundan geçer; onay kuyruğu İşlerim'de; iade gerekçeli; bildirimler gider."""
        bia = self.approved_bia()
        plan = self.draft_plan(bias=[bia])
        self.step(plan, "İkincil merkeze geç", phase="recovery")
        self.assertEqual(self.call("POST", f"/bc_plans/{plan}/transition", {"action": "approve"})[0], 409)
        self.ok("POST", f"/bc_plans/{plan}/transition", {"action": "submit"}, app=self.manager)
        self.assertEqual(self.call("PATCH", f"/bc_plans/{plan}", {"title": "Yeni ad"})[0], 409)
        self.assertEqual(self.call("POST", "/bc_plan_steps", {"plan_id": plan, "action": "Ek adım"})[0], 409)
        onayci = self.make(role="SUPPLIER_MANAGER", user="onayci")
        self.assertEqual([p["id"] for p in self.ok("GET", "/my-work", app=onayci)["plans_to_approve"]], [plan])
        self.assertEqual(self.ok("GET", "/my-work", app=self.manager).get("plans_to_approve"), [])   # hazırlayan
        self.assertNotIn("plans_to_approve", self.ok("GET", "/my-work", app=self.make(role="UNIT_USER", user="mehmet")))
        self.assertIn(("onayci", f"Süreklilik planı onay bekliyor: {self.ok('GET', f'/bc_plans/{plan}')['code']} "
                                 "Ödeme planı"), self.sent("bcm.approval"))
        self.assertEqual(self.call("POST", f"/bc_plans/{plan}/transition", {"action": "return"}, app=onayci)[0], 400)
        back = self.ok("POST", f"/bc_plans/{plan}/transition",
                       {"action": "return", "note": "İletişim planında müşteri bilgilendirmesi eksik"}, app=onayci)
        self.assertEqual((back["status"], back["return_note"]), ("draft", "İletişim planında müşteri bilgilendirmesi eksik"))
        self.assertEqual(self.ok("GET", "/my-work", app=onayci)["plans_to_approve"], [])
        self.ok("PATCH", f"/bc_plans/{plan}", {"communication": "Çağrı ağacı ve müşteri bilgilendirme şablonu"})
        self.ok("POST", f"/bc_plans/{plan}/transition", {"action": "submit"}, app=self.manager)
        done = self.ok("POST", f"/bc_plans/{plan}/transition", {"action": "approve"}, app=onayci)
        self.assertEqual((done["status"], done["return_note"], done["approved_by"]), ("approved", None, "onayci"))
        to_owner = [s for u, s in self.sent("bcm.approval") if u == "mehmet"]
        self.assertTrue(any("iade edildi" in s for s in to_owner) and any("onaylandı" in s for s in to_owner), to_owner)

    def test_onay_on_kosullari_politikadan(self):
        """BCM-AN-14: ISO 22301 8.4 içeriği, en az bir adım ve plan türüne göre onaylı BİA; alanlar politikadır."""
        plan = self.ok("POST", "/bc_plans", {"title": "Eksik plan", "plan_type": "drp", "owner": "mehmet"},
                       app=self.manager)["id"]
        status, reply = self.call("POST", f"/bc_plans/{plan}/transition", {"action": "submit"}, app=self.manager)
        self.assertEqual(status, 400)
        for text in ("kapsam", "devreye alma ölçütü", "ekip ve roller", "en az bir adım", "kapsamda en az bir onaylı BİA"):
            self.assertIn(text, reply["error"])
        self.ok("PATCH", f"/bc_plans/{plan}", PLAN_TEXT)
        self.step(plan, "İkincil merkeze geç")
        draft = self.draft_bia("Taslak BİA")
        self.ok("POST", f"/bc_plans/{plan}/bias", {"bia_ids": [draft]}, app=self.manager)
        self.assertEqual(self.ok("GET", f"/bc_plans/{plan}/context")["missing"], ["kapsamda en az bir onaylı BİA"])
        self.policy("bcm.plan_bia_required_types", ["bcp"])                    # DR planında BİA aranmaz
        self.assertEqual(self.ok("GET", f"/bc_plans/{plan}/context")["missing"], [])
        self.policy("bcm.plan_bia_required_types", ["xyz"], expect=400)
        self.policy("bcm.plan_required_fields", ["olmayan_alan"], expect=400)
        self.policy("bcm.plan_required_fields", "scope", expect=400)
        self.policy("bcm.plan_required_fields", ["scope", "document_id", "selected_strategy"])
        self.assertEqual(self.ok("GET", f"/bc_plans/{plan}/context")["missing"],
                         ["bağlı doküman", "seçilmiş strateji seçeneği"])
        doc = self.ok("POST", "/documents", {"title": "DR prosedürü", "owner": "dev"})["id"]
        self.ok("PATCH", f"/bc_plans/{plan}", {"document_id": doc})
        self.ok("POST", "/bc_strategies", {"plan_id": plan, "title": "İkincil merkez", "decision": "selected",
                                           "rationale": "En kısa kurtarma süresi ve hazır altyapı"})
        self.ok("POST", f"/bc_plans/{plan}/transition", {"action": "submit"}, app=self.manager)

    def test_plan_surum_goruntusu(self):
        """BCM-AN-02: plan onayında da adımlar, uygulamalar, BİA'lar ve stratejilerle sürüm görüntüsü tutulur."""
        plan = self.approved_plan(steps=2)
        self.ok("POST", f"/bc_plans/{plan}/transition", {"action": "revise"})
        self.assertEqual(self.ok("GET", f"/bc_plans/{plan}")["version"], "1.1")
        step = self.ok("GET", f"/bc_plan_steps?plan_id={plan}")[0]["id"]
        self.ok("PATCH", f"/bc_plan_steps/{step}", {"status": "removed"})
        self.approve_plan(plan)
        versions = self.ok("GET", f"/bc_plans/{plan}/context")["versions"]
        self.assertEqual([v["version"] for v in versions], ["1.1", "1.0"])
        steps = [len(json.loads(self.ok("GET", f"/bcm_versions/{v['id']}")["content_json"])["steps"]) for v in versions]
        self.assertEqual(steps, [1, 2])


class PlanIcerigi(Base0769):
    def test_kurtarilacak_uygulamalar_bia_ile_karsilastirilir(self):
        """BCM-AN-16: BİA'daki uygulama planda yoksa ve hedef RTO BİA gereksiniminden uzunsa uyarı; sıra tekil."""
        pay, card = self.ci("s1", "Ödeme Sistemi"), self.ci("s2", "Kart Yönetimi")
        bia = self.draft_bia(rto=2)
        self.ok("POST", "/bia_applications", {"bia_id": bia, "ci_id": pay, "required_rto_hours": 1})
        self.ok("POST", "/bia_applications", {"bia_id": bia, "ci_id": card})
        self.approve_bia(bia)
        code = self.ok("GET", f"/bias/{bia}")["code"]
        plan = self.draft_plan(bias=[bia])
        first = self.ok("POST", "/bc_plan_applications", {"plan_id": plan, "ci_id": pay, "recovery_order": 1,
                                                          "target_rto_hours": 3})["id"]
        warnings = self.ok("GET", f"/bc_plans/{plan}/context")["warnings"]
        self.assertEqual(warnings, [f"Kart Yönetimi ({code}) BİA'da bağımlılık ama planda kurtarılacak uygulama değil",
                                    "Ödeme Sistemi: hedef RTO (3 saat) BİA gereksiniminden (1 saat) uzun"])
        self.assertEqual(self.call("POST", "/bc_plan_applications", {"plan_id": plan, "ci_id": card,
                                                                     "recovery_order": 1})[0], 400)
        self.assertEqual(self.call("POST", "/bc_plan_applications", {"plan_id": plan, "ci_id": card, "recovery_order": 2,
                                                                     "target_rto_hours": -1})[0], 400)
        self.ok("POST", "/bc_plan_applications", {"plan_id": plan, "ci_id": card, "recovery_order": 2})
        self.ok("PATCH", f"/bc_plan_applications/{first}", {"target_rto_hours": 1})
        self.assertEqual(self.ok("GET", f"/bc_plans/{plan}/context")["warnings"], [])

    def test_adim_kaldirma_geri_alma_ve_sira(self):
        """BCM-AN-17: adım "Kaldırıldı" olur, sıra yeniden numaralanır; geri alınan sona eklenir; sıra değiştirilir."""
        plan = self.draft_plan("Kriz planı", plan_type="crisis")
        s1, s2, s3 = (self.step(plan, f"Adım {i}", position=i) for i in (1, 2, 3))
        other = self.draft_plan("Başka plan", plan_type="crisis")

        def order():
            return [(s["id"], s["position"]) for s in self.ok("GET", f"/bc_plans/{plan}/context")["steps"]]
        self.ok("PATCH", f"/bc_plan_steps/{s2}", {"status": "removed"})
        self.assertEqual(order(), [(s1, 1), (s3, 2)])
        self.assertEqual([s["id"] for s in self.ok("GET", f"/bc_plans/{plan}/context")["removed"]["steps"]], [s2])
        self.ok("PATCH", f"/bc_plan_steps/{s2}", {"status": "active"})
        self.assertEqual(order(), [(s1, 1), (s3, 2), (s2, 3)])
        self.assertEqual(self.call("POST", f"/bc_plans/{plan}/order", {"kind": "steps", "phase": "response",
                                                                       "ids": [s1, s2]})[0], 400)
        self.ok("POST", f"/bc_plans/{plan}/order", {"kind": "steps", "phase": "response", "ids": [s2, s1, s3]})
        self.assertEqual(order(), [(s2, 1), (s1, 2), (s3, 3)])
        self.assertEqual(self.call("PATCH", f"/bc_plan_steps/{s1}", {"plan_id": other})[0], 400)
        self.ok("PATCH", f"/bc_plan_steps/{s3}", {"status": "removed"})
        self.approve_plan(plan)
        self.assertEqual(self.call("PATCH", f"/bc_plan_steps/{s1}", {"status": "removed"})[0], 409)
        self.assertEqual(self.call("POST", f"/bc_plans/{plan}/order", {"kind": "steps", "phase": "response",
                                                                       "ids": [s1, s2]})[0], 409)
        crisis = self.ok("POST", "/bc_incidents/declare", {"title": "Tatbikat dışı kriz", "description": "Sentetik",
                                                           "plan_ids": [plan]})
        self.assertEqual([t["action"] for t in crisis["tasks"]], ["Adım 2", "Adım 1"])   # kaldırılan adım görev olmaz

    def test_strateji_secenekleri(self):
        """BCM-AN-18: seçenekler türü, süresi, maliyeti ve kararıyla; seçim / ret gerekçeli; kapsam dışı BİA'ya bağlanmaz."""
        bia = self.approved_bia(rto=2)
        other = self.approved_bia(rto=2, process=self.ok("POST", "/processes", {"name": "Tahsilat",
                                                                               "process_type": "core"})["id"])
        plan = self.draft_plan(bias=[bia])
        base = {"plan_id": plan, "title": "İkincil veri merkezine geçiş", "strategy_type": "alternate_site",
                "recovery_hours": 4, "estimated_cost": 250000, "bia_id": bia}
        self.assertEqual(self.call("POST", "/bc_strategies", {**base, "decision": "selected"})[0], 400)
        self.assertEqual(self.call("POST", "/bc_strategies", {**base, "bia_id": other})[0], 400)
        self.assertEqual(self.call("POST", "/bc_strategies", {**base, "estimated_cost": -5})[0], 400)
        chosen = self.ok("POST", "/bc_strategies", {**base, "decision": "selected",
                                                    "rationale": "En kısa kurtarma süresi ve mevcut sözleşme"})["id"]
        self.ok("POST", "/bc_strategies", {"plan_id": plan, "title": "Kesinti sigortası", "strategy_type": "insurance",
                                           "decision": "rejected", "rationale": "Hizmeti sürdürmez, yalnızca kaybı karşılar"})
        self.ok("POST", "/bc_strategies", {"plan_id": plan, "title": "Uzaktan çalışma", "strategy_type": "remote_work"})
        context = self.ok("GET", f"/bc_plans/{plan}/context")
        self.assertEqual([s["decision"] for s in context["strategies"]], ["selected", "proposed", "rejected"])
        self.assertIn("Seçilen strateji \"İkincil veri merkezine geçiş\": kurtarma süresi (4 saat) kapsamdaki en kısa "
                      "RTO'dan (2 saat) uzun", context["warnings"])
        self.ok("PATCH", f"/bc_strategies/{chosen}", {"recovery_hours": 1.5})
        self.assertFalse([w for w in self.ok("GET", f"/bc_plans/{plan}/context")["warnings"] if "strateji" in w])
        self.step(plan, "İkincil merkeze geç", phase="recovery")
        self.approve_plan(plan)
        version = self.ok("GET", f"/bc_plans/{plan}/context")["versions"][0]
        self.assertEqual(len(json.loads(self.ok("GET", f"/bcm_versions/{version['id']}")["content_json"])["strategies"]), 3)
        self.assertEqual(self.call("POST", "/bc_strategies", {"plan_id": plan, "title": "Geç seçenek"})[0], 409)
        self.assertEqual(self.call("PATCH", f"/bc_strategies/{chosen}", {"recovery_hours": 1})[0], 409)


# ------------------------------------------------------------------ 7.3 tatbikat

class Tatbikat(Base0769):
    def test_bulgu_acabilen_roller_politikadan(self):
        """BCM-AN-21: tatbikat bulgusunu `bcm.exercise_finding_roles` rolleri açar (varsayılanda Tedarikçi Yöneticisi);
        süreç ve şirket plandan önerilir; iptal edilen tatbikattan bulgu açılmaz."""
        plan = self.approved_plan(bias=[self.approved_bia()])
        exercise = self.exercise(plan)
        finding = {"title": "Çağrı ağacı listesi eski", "severity": "medium", "owner": "mehmet", "due_date": "2099-01-31"}
        self.assertTrue(self.ok("GET", f"/bc_exercises/{exercise}/context", app=self.manager)["can_open_finding"])
        made = self.ok("POST", f"/bc_exercises/{exercise}/findings", finding, app=self.manager)
        row = self.ok("GET", f"/findings/{made['finding_id']}")
        self.assertEqual(row["process_id"], self.process)
        unit = self.make(role="UNIT_USER", user="zeynep")
        self.assertEqual(self.call("POST", f"/bc_exercises/{exercise}/findings", finding, app=unit)[0], 403)
        self.policy("bcm.exercise_finding_roles", [], expect=400)
        self.policy("bcm.exercise_finding_roles", ["HACKER"], expect=400)
        self.policy("bcm.exercise_finding_roles", ["ADMIN", "AUDITOR"])
        self.assertFalse(self.ok("GET", f"/bc_exercises/{exercise}/context", app=self.manager)["can_open_finding"])
        self.assertEqual(self.call("POST", f"/bc_exercises/{exercise}/findings", finding, app=self.manager)[0], 403)
        self.ok("PATCH", f"/bc_exercises/{exercise}", {"status": "cancelled", "cancel_reason": "Bakım çalışmasıyla çakıştı"})
        self.assertEqual(self.call("POST", f"/bc_exercises/{exercise}/findings", finding)[0], 409)

    def test_program_kapsama_ve_kurallar(self):
        """BCM-AN-22: yıllık tatbikat programı; tatbikat onaylı plana ve program dönemine açılır; kapsama hesaplanır."""
        year = date.today().year
        draft = self.draft_plan("Taslak plan", plan_type="crisis")
        self.assertEqual(self.call("POST", "/bc_exercises", {"title": "x", "plan_id": draft, "planned_date": TODAY,
                                                             "scenario": "Senaryo"})[0], 400)
        p1, p2 = self.approved_plan("Birinci plan"), self.approved_plan("İkinci plan")
        body = {"title": f"{year} Tatbikat Programı", "period_start": f"{year}-01-01", "period_end": f"{year}-12-31",
                "owner": "zeynep", "status": "active", "min_types": 2}
        self.assertEqual(self.call("POST", "/bc_exercise_programs", {**body, "period_end": f"{year - 1}-12-31"})[0], 400)
        self.assertEqual(self.call("POST", "/bc_exercise_programs", {**body, "min_types": 0})[0], 400)
        self.assertEqual(self.call("POST", "/bc_exercise_programs", {**body, "min_types": 99})[0], 400)
        program = self.ok("GET", f"/bc_exercise_programs/{self.ok('POST', '/bc_exercise_programs', body)['id']}")
        self.assertTrue(program["code"].startswith(f"TAP-{year}-"))
        self.assertEqual(self.call("POST", "/bc_exercises", {"title": "x", "plan_id": p1, "program_id": program["id"],
                                                             "planned_date": f"{year + 1}-01-15", "scenario": "S"})[0], 400)
        self.exercise(p1, program_id=program["id"], status="completed", actual_date=TODAY, outcome="successful",
                      lessons_learned=LESSONS)
        self.exercise(p1, program_id=program["id"], exercise_type="call_tree", title="Çağrı ağacı testi")
        cancelled = self.exercise(p2, program_id=program["id"])
        self.ok("PATCH", f"/bc_exercises/{cancelled}", {"status": "cancelled", "cancel_reason": "Tatbikat ekibi eksik"})
        context = self.ok("GET", f"/bc_exercise_programs/{program['id']}/context")
        self.assertEqual(([p["id"] for p in context["plans_tested"]], [p["id"] for p in context["plans_missing"]]),
                         ([p1], [p2]))
        self.assertEqual((context["coverage_pct"], context["types"]), (50.0, ["call_tree", "tabletop"]))
        self.assertEqual(context["counts"], {"planned": 1, "completed": 1, "cancelled": 1})
        self.assertEqual([p["id"] for p in self.ok("GET", "/bcm/overview")["programs"]], [program["id"]])
        self.ok("PATCH", f"/bc_exercise_programs/{program['id']}", {"status": "closed"})
        self.assertEqual(self.call("POST", "/bc_exercises", {"title": "x", "plan_id": p2, "program_id": program["id"],
                                                             "planned_date": TODAY, "scenario": "S"})[0], 400)
        self.assertEqual(self.call("PATCH", f"/bc_exercise_programs/{program['id']}", {"title": "Yeni ad"})[0], 409)
        self.ok("PATCH", f"/bc_exercise_programs/{program['id']}", {"note": "Dönem kapandı; eksik plan gelecek yıla"})

    def test_iptal_gerekcesi_pano_ve_takvim(self):
        """BCM-AN-23: iptal gerekçe ister; iptal edilen tatbikat panoda ve takvimde iz bırakır, sonra değişmez."""
        plan = self.approved_plan()
        exercise = self.exercise(plan)
        self.assertEqual(self.call("PATCH", f"/bc_exercises/{exercise}", {"status": "cancelled"})[0], 400)
        self.assertEqual(self.call("PATCH", f"/bc_exercises/{exercise}", {"status": "cancelled",
                                                                          "cancel_reason": "kısa"})[0], 400)
        reason = "Veri merkezi bakım çalışmasıyla çakıştı"
        self.ok("PATCH", f"/bc_exercises/{exercise}", {"status": "cancelled", "cancel_reason": reason})
        cancelled = self.ok("GET", "/bcm/overview")["exercises_cancelled"]
        self.assertEqual([(x["id"], x["cancel_reason"]) for x in cancelled], [(exercise, reason)])
        day_before, day_after = date.today() - timedelta(days=1), date.today() + timedelta(days=1)
        events = self.ok("GET", f"/calendar?from={day_before}&to={day_after}&types=exercise")
        events = events["events"] if isinstance(events, dict) else events
        self.assertEqual([(e["id"], e["status"]) for e in events], [(exercise, "cancelled")])
        self.assertTrue(events[0]["title"].startswith("İptal: "))
        self.assertEqual(self.call("PATCH", f"/bc_exercises/{exercise}", {"planned_date": TODAY})[0], 409)

    def test_basarisiz_tatbikat_plana_geri_beslenir(self):
        """BCM-AN-24: başarılı olmayan tatbikat plan sahibine bildirim ve İşlerim'de "gözden geçir"; gözden geçirmeyle
        veya revizyonla düşer."""
        plan = self.approved_plan(owner="mehmet")
        quiet = self.approved_plan("Başarılı plan", owner="mehmet")
        self.exercise(quiet, status="completed", actual_date=TODAY, outcome="successful", lessons_learned=LESSONS)
        exercise = self.exercise(plan)
        self.ok("PATCH", f"/bc_exercises/{exercise}", {"status": "completed", "actual_date": TODAY,
                                                       "outcome": "partially_successful", "lessons_learned": LESSONS})
        code = self.ok("GET", f"/bc_plans/{plan}")["code"]
        self.assertEqual(self.sent("bcm.exercise_feedback"),
                         [("mehmet", f"Tatbikat sonrası plan gözden geçirilmeli: {code} Ödeme planı")])
        owner = self.make(role="UNIT_USER", user="mehmet")
        due = self.ok("GET", "/my-work", app=owner)["plans_after_exercise"]
        self.assertEqual([(p["id"], p["outcome"]) for p in due], [(plan, "partially_successful")])
        self.assertEqual(self.ok("GET", f"/bc_plans/{plan}/context")["feedback_exercise"]["id"], exercise)
        self.ok("POST", f"/bc_plans/{plan}/transition", {"action": "review", "note": "Ders plana işlendi, adım eklenecek"},
                app=owner)
        self.assertEqual(self.ok("GET", "/my-work", app=owner)["plans_after_exercise"], [])
        self.assertIsNone(self.ok("GET", f"/bc_plans/{plan}/context")["feedback_exercise"])

    def test_katilimci_ve_yanit_orani(self):
        """BCM-AN-25: katılımcı ve yanıt yapılandırılmış; çağrı ağacı yanıt oranı ve süreleri; sonuçlanınca kilitli."""
        exercise = self.exercise(self.approved_plan(), exercise_type="call_tree", title="Çağrı ağacı testi")
        base = {"exercise_id": exercise, "team_role": "Kriz ekibi"}
        self.assertEqual(self.call("POST", "/bc_exercise_participants", {**base, "name": "Kerem Aksoy",
                                                                         "response_minutes": 5})[0], 400)
        self.assertEqual(self.call("POST", "/bc_exercise_participants", {**base, "name": "Kerem Aksoy",
                                                                         "response": "responded", "response_minutes": -1})[0], 400)
        for name, response, minutes in (("Kerem Aksoy", "responded", 5), ("Selin Aydın", "responded", 15),
                                        ("Okan Yıldız", "no_response", None), ("Nazlı Er", "unreachable", None),
                                        ("Emre Tan", "pending", None)):
            last = self.ok("POST", "/bc_exercise_participants", {**base, "name": name, "response": response,
                                                                 "response_minutes": minutes})["id"]
        stats = self.ok("GET", f"/bc_exercises/{exercise}/context")["response"]
        self.assertEqual(stats, {"total": 5, "asked": 4, "responded": 2, "pending": 1, "rate_pct": 50.0,
                                 "avg_minutes": 10.0, "max_minutes": 15})
        self.ok("PATCH", f"/bc_exercises/{exercise}", {"status": "completed", "actual_date": TODAY, "outcome": "successful",
                                                       "lessons_learned": "İki kişiye ulaşılamadı; liste güncellenmeli"})
        self.assertEqual(self.call("POST", "/bc_exercise_participants", {**base, "name": "Geç Kişi"})[0], 409)
        self.assertEqual(self.call("PATCH", f"/bc_exercise_participants/{last}", {"response": "responded"})[0], 409)


# ------------------------------------------------------------------ 7.4 kriz

class KrizGorevleri(Base0769):
    def setUp(self):
        super().setUp()
        with self.db() as db:
            add_user(db, "lider", "UNIT_USER", "Kriz Lideri")
            add_user(db, "ekip", "UNIT_USER", "Ekip Üyesi")
            add_user(db, "izleyici", "VIEWER", "İzleyici Kişi")
        self.plan = self.draft_plan("Kriz planı", plan_type="crisis")
        self.step(self.plan, "Kriz ekibini topla", phase="activation", responsible="ekip", minutes=30)
        self.step(self.plan, "Sunucuları ikincil merkezde aç", phase="recovery", responsible="BT nöbetçi", minutes=60)
        self.approve_plan(self.plan)

    def declare(self, **extra):
        return self.ok("POST", "/bc_incidents/declare", {"title": "Veri merkezi erişilemez", "description": "Sentetik kriz",
                                                         "plan_ids": [self.plan], "commander": "lider", **extra})

    def test_plan_disi_gorev_yeniden_atama_ve_guncelleme(self):
        """BCM-AN-29: kriz ekibi plan dışı görev ekler, görevi yeniden atar; lider, önem ve açıklama günlüğe yazılır."""
        made = self.declare()
        lider, other = self.make(role="UNIT_USER", user="lider"), self.make(role="UNIT_USER", user="baska")
        path = f"/bc_incidents/{made['id']}"
        good = {"action": "Müşteri bilgilendirme metnini yayımla", "responsible": "Ekip Üyesi", "target_minutes": 45}
        self.assertEqual(self.call("POST", path + "/tasks", good, app=other)[0], 403)
        for bad in ({**good, "action": " "}, {**good, "phase": "after"}, {**good, "target_minutes": -5},
                    {**good, "responsible": ""}):
            self.assertEqual(self.call("POST", path + "/tasks", bad, app=lider)[0], 400, bad)
        context = self.ok("POST", path + "/tasks", good, app=lider)
        task = next(t for t in context["tasks"] if t["action"] == good["action"])
        self.assertEqual((task["plan_id"], task["responsible"], task["phase"]), (None, "ekip", "response"))
        self.assertTrue(task["due_at"])
        self.assertIn("Plan dışı görev eklendi", context["log"][0]["text"])
        role_task = next(t for t in context["tasks"] if t["responsible"] == "BT nöbetçi")
        moved = self.ok("POST", f"/bc_incident_tasks/{role_task['id']}/assign",
                        {"responsible": "ekip", "note": "Nöbetçiye ulaşılamadı"}, app=lider)
        self.assertEqual(next(t for t in moved["tasks"] if t["id"] == role_task["id"])["responsible"], "ekip")
        self.assertIn("Görev yeniden atandı", moved["log"][0]["text"])
        self.assertEqual(self.call("POST", f"/bc_incident_tasks/{role_task['id']}/assign", {"responsible": "ekip"},
                                   app=lider)[0], 400)
        self.ok("POST", f"/bc_incident_tasks/{role_task['id']}/status", {"status": "done"}, app=lider)
        self.assertEqual(self.call("POST", f"/bc_incident_tasks/{role_task['id']}/assign", {"responsible": "lider"},
                                   app=lider)[0], 409)
        self.assertEqual(self.call("POST", path + "/update", {}, app=lider)[0], 400)
        updated = self.ok("POST", path + "/update", {"severity": "critical", "description": "İkincil merkez devrede"},
                          app=lider)
        self.assertIn("Önem değişti: Yüksek → Kritik", updated["log"][0]["text"])
        self.assertIn("Durum açıklaması güncellendi", updated["log"][0]["text"])
        self.assertEqual(self.call("POST", path + "/update", {"commander": "izleyici"}, app=lider)[0], 400)
        handed = self.ok("POST", path + "/update", {"commander": "Ekip Üyesi"}, app=lider)
        self.assertEqual(handed["commander"], "ekip")
        self.assertIn("Kriz lideri devredildi: Kriz Lideri → Ekip Üyesi", handed["log"][0]["text"])
        self.assertEqual(self.call("POST", path + "/tasks", good, app=lider)[0], 403)        # artık lider değil
        self.ok("POST", path + "/transition", {"status": "closed", "summary": "Hizmetler ikincil merkezden sürdürüldü.",
                                               "lessons_learned": LESSONS})
        self.assertEqual(self.call("POST", path + "/tasks", good)[0], 409)
        self.assertEqual(self.call("POST", path + "/update", {"severity": "medium"})[0], 409)
        self.assertEqual(self.ok("POST", path + "/update", {"external_ref": "MI-0042"})["external_ref"], "MI-0042")

    def test_atama_bildirimi_hedef_zaman_ve_gecikme_uyarisi(self):
        """BCM-AN-30: görev hedef zamanı ilan + hedef süre; sorumlu kullanıcıya atama bildirimi; hedefi aşan açık görev
        için sorumluya ve lidere bir kez acil uyarı (iletim çalışmasında)."""
        from tedarik import notify
        from tedarik.modules import URGENT
        from tedarik.modules.crisis import overdue_tasks
        self.assertIn(overdue_tasks, URGENT)
        made = self.declare()
        task = next(t for t in made["tasks"] if t["responsible"] == "ekip")
        declared = datetime.fromisoformat(str(made["declared_at"]).replace("Z", "+00:00"))
        self.assertEqual(datetime.fromisoformat(str(task["due_at"]).replace("Z", "+00:00")), declared + timedelta(minutes=30))
        self.assertEqual([u for u, _ in self.sent("crisis.task_assigned")], ["ekip"])     # rol adına bildirim gitmez
        ekip = self.make(role="UNIT_USER", user="ekip")
        self.assertTrue(self.ok("GET", "/my-work", app=ekip)["crisis_tasks"][0]["due_at"])
        with self.db() as db:
            self.assertEqual(notify.urgent(db, self.app), 0)                      # henüz gecikme yok
            db.execute("UPDATE tdr_bc_incident_tasks SET due_at=? WHERE id=?", (ago(10), task["id"]))
        with self.db() as db:
            notify.urgent(db, self.app)
            notify.urgent(db, self.app)                                            # tekrar anahtarı: bir kez
        self.assertEqual(sorted(u for u, _ in self.sent("crisis.task_overdue")), ["ekip", "lider"])
        context = self.ok("GET", f"/bc_incidents/{made['id']}/context")
        late = next(t for t in context["tasks"] if t["id"] == task["id"])
        self.assertGreaterEqual(late["overdue_minutes"], 9)
        self.assertEqual(context["progress"]["overdue"], 1)
        self.ok("POST", f"/bc_incident_tasks/{task['id']}/status", {"status": "done"}, app=ekip)
        self.assertEqual(self.ok("GET", f"/bc_incidents/{made['id']}/context")["progress"]["overdue"], 0)
        added = self.ok("POST", f"/bc_incidents/{made['id']}/tasks", {"action": "Basın açıklaması", "responsible": "lider"})
        self.assertEqual([u for u, _ in self.sent("crisis.task_assigned")], ["ekip", "lider"])
        self.assertIsNone(next(t for t in added["tasks"] if t["action"] == "Basın açıklaması")["due_at"])

    def test_etkilenen_bia_kayip_olayi_ve_iletisim(self):
        """BCM-AN-32: etkilenen BİA'lar (plandan ve elle) RTO geri sayımıyla; şirket, kayıp olayı, ITSM kaydı; iletişim
        kaydında hedef kitle."""
        slow = self.approved_bia(rto=4)
        fast = self.approved_bia(rto=1, process=self.ok("POST", "/processes", {"name": "Tahsilat",
                                                                              "process_type": "core"})["id"])
        dr = self.draft_plan("DR planı", bias=[slow])
        self.step(dr, "İkincil merkeze geç", phase="recovery")
        self.approve_plan(dr)
        loss = self.ok("POST", "/loss_events", {"title": "Ödeme altyapısı kesintisi", "occurred_on": TODAY,
                                                "gross_loss": 0})["id"]
        company = self.ok("GET", f"/bias/{slow}")["company_id"]
        for bad in ({"bia_ids": ["x"]}, {"bia_ids": [99999]}, {"loss_event_id": 99999}, {"company_id": 99999}):
            self.assertEqual(self.call("POST", "/bc_incidents/declare", {"title": "K", "description": "D",
                                                                         "plan_ids": [dr], **bad})[0], 400, bad)
        made = self.declare(plan_ids=[dr], bia_ids=[fast], company_id=company, loss_event_id=loss,
                            external_ref="MI-2026-0042")
        self.assertEqual([(b["id"], b["source"]) for b in made["bias"]], [(fast, "manual"), (slow, "plan")])
        self.assertTrue(50 <= made["bias"][0]["remaining_minutes"] <= 60)
        self.assertEqual((made["loss_event"]["id"], made["external_ref"], made["company_id"]), (loss, "MI-2026-0042", company))
        cleared = self.ok("POST", f"/bc_incidents/{made['id']}/update", {"bia_ids": []})
        self.assertEqual([b["id"] for b in cleared["bias"]], [slow])                # plandan gelen kalır
        self.assertIn("Etkilenen BİA'lar", cleared["log"][0]["text"])
        log = f"/bc_incidents/{made['id']}/log"
        self.assertEqual(self.call("POST", log, {"kind": "communication", "text": "Müşterilere SMS gönderildi"})[0], 400)
        self.assertEqual(self.call("POST", log, {"kind": "update", "text": "Not", "audience": "media"})[0], 400)
        entry = self.ok("POST", log, {"kind": "communication", "text": "BDDK'ya ön bildirim yapıldı",
                                      "audience": "regulator"})["log"][0]
        self.assertEqual((entry["kind"], entry["audience"]), ("communication", "regulator"))
        self.ok("POST", f"/bc_incidents/{made['id']}/transition", {"status": "closed", "lessons_learned": LESSONS,
                                                                   "summary": "Ödeme altyapısı ikincil merkezden kurtarıldı."})
        self.assertEqual(self.call("POST", f"/bc_incidents/{made['id']}/update", {"bia_ids": [fast]})[0], 409)
        self.assertIsNone(self.ok("POST", f"/bc_incidents/{made['id']}/update", {"loss_event_id": None})["loss_event"])


# ------------------------------------------------------------------ politikalar ve olaylar

class PolitikaVeOlaylar(Base0769):
    def test_yeni_parametreler_ve_bildirim_olaylari(self):
        """K-069: yeni parametreler doğrulayıcıyla; yeni bildirim olayları tabloda; günlük özette yeni başlıklar."""
        from tedarik import notify
        codes = {p["code"] for p in self.ok("GET", "/policies")}
        for code in ("bcm.single_valid_bia", "bcm.plan_required_fields", "bcm.plan_bia_required_types",
                     "bcm.exercise_finding_roles"):
            self.assertIn(code, codes)
        for event in ("crisis.task_assigned", "crisis.task_overdue", "bcm.approval", "bcm.exercise_feedback"):
            self.assertIn(event, notify.EVENTS)
        sections = dict(notify.DIGEST_SECTIONS)
        for key in ("plans_to_approve", "plans_after_exercise", "crisis_tasks"):
            self.assertIn(key, sections)
        self.policy("bcm.plan_bia_required_types", ["bcp", "bcp"], expect=400)
        self.policy("bcm.exercise_finding_roles", "ADMIN", expect=400)

    def test_eski_veride_bag_durumu_etkin(self):
        """K-069: bağ ve adım tablolarına eklenen durum alanı varsayılan "Etkin"dir (eski kayıtlar görünür kalır)."""
        plan = self.draft_plan("Kriz planı", plan_type="crisis")
        with self.db() as db:
            db.execute("INSERT INTO tdr_bc_plan_steps (plan_id, phase, position, action) VALUES (?,'response',1,'Eski')",
                       (plan,))
        self.assertEqual([s["action"] for s in self.ok("GET", f"/bc_plans/{plan}/context")["steps"]], ["Eski"])


if __name__ == "__main__":
    unittest.main()
