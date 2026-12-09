"""Bölüm 01–02 risk türündeki açık noktalar (analiz PLT-AN-12, PLT-AN-21, PLT-AN-38, PLT-AN-41, FRM-AN-06, FRM-AN-13,
FRM-AN-25, FRM-AN-41; K-051). Kişiler, firmalar ve kayıtlar sentetiktir."""
import json
from datetime import date, timedelta

from test_tedarik import Base

from tedarik import crud
from tedarik.db import one, rows
from tedarik.modules import firms, transfer
from tedarik.schema import RESOURCES


def day(offset):
    return (date.today() + timedelta(days=offset)).isoformat()


class ErisimKarariUygulama(Base):
    """PLT-AN-12: "değiştirilsin" kararı hesap gerçekten değişmeden uygulandı sayılmaz."""

    def setUp(self):
        super().setUp()
        self.unit = self.ok("POST", "/org_units", {"name": "Satın Alma"})["id"]
        self.ids = {}
        for username, role in (("denetci", "AUDITOR"), ("burak", "UNIT_USER"), ("ali", "SUPPLIER_MANAGER"),
                               ("cem", "UNIT_USER")):
            self.ids[username] = self.ok("POST", "/users", {"username": username, "display_name": username.title(),
                                                            "role": role, "org_unit_ids": [self.unit]})["id"]
        self.auditor = self.make(role="AUDITOR", user="denetci")
        rid = self.ok("POST", "/platform_access_reviews", {"title": "Erişim Q4", "scope": "all", "reviewer": "denetci",
                                                           "due_date": day(14)})["id"]
        self.rid = rid
        ctx = self.ok("POST", f"/platform_access_reviews/{rid}/launch", {})
        self.items = {i["username"]: i for i in ctx["items"]}
        for name, comment in (("burak", "Rol Görüntüleyici olsun"), ("ali", "Rol Birim Kullanıcısı olsun"),
                              ("cem", "Entra grubundan çıkarılsın")):
            self.ok("POST", f"/platform_access_items/{self.items[name]['id']}/decide",
                    {"decision": "modify", "comment": comment}, app=self.auditor)

    def apply(self, name, body):
        return self.call("POST", f"/platform_access_items/{self.items[name]['id']}/apply", body)

    def test_degisiklik_yapilmadan_uygulandi_sayilmaz(self):
        status, reply = self.apply("burak", {"note": "Rol değiştirildi"})
        self.assertEqual(status, 409)
        self.assertIn("değişiklik görünmüyor", reply["error"])
        with self.db() as db:
            self.assertEqual(one(db, "SELECT applied FROM tdr_platform_access_items WHERE id=?",
                                 (self.items["burak"]["id"],))["applied"], 0)

    def test_gercek_degisiklik_kayda_gecer(self):
        self.ok("PATCH", f"/users/{self.ids['ali']}", {"role": "UNIT_USER"})
        done = self.ok("POST", f"/platform_access_items/{self.items['ali']['id']}/apply", {"note": "Rol düşürüldü"})
        ali = next(i for i in done["items"] if i["username"] == "ali")
        self.assertTrue(ali["applied"])
        self.assertEqual(ali["apply_verified"], 1)
        self.assertIn("Rol: Tedarikçi Yöneticisi → Birim Kullanıcısı", ali["apply_changes"])
        with self.db() as db:
            trail = one(db, "SELECT changes_json FROM tdr_audit_log WHERE method='REMEDIATE' AND object_id=?",
                        (str(self.items["ali"]["id"]),))
        self.assertTrue(json.loads(trail["changes_json"])["verified"])

    def test_platform_disinda_yapilan_degisiklik_dogrulanmamis_isaretlenir(self):
        done = self.ok("POST", f"/platform_access_items/{self.items['cem']['id']}/apply",
                       {"note": "Entra ID grubundan çıkarıldı", "outside": True})
        cem = next(i for i in done["items"] if i["username"] == "cem")
        self.assertEqual((cem["applied"], cem["apply_verified"], cem["apply_changes"]), (1, 0, None))
        status, raw = self.app.dispatch("GET", f"/api/tdr/platform_access_reviews/{self.rid}/export", {}, b"")
        self.assertEqual(status, 200)
        self.assertIn("Platform dışında yapıldı (doğrulanmadı)", raw.content.decode("utf-8"))

    def test_birim_ve_sure_degisikligi_de_sayilir(self):
        other = self.ok("POST", "/org_units", {"name": "Finans"})["id"]
        self.ok("PATCH", f"/users/{self.ids['burak']}", {"org_unit_ids": [other], "access_expires": day(30)})
        done = self.ok("POST", f"/platform_access_items/{self.items['burak']['id']}/apply", {"note": "Birim taşındı"})
        burak = next(i for i in done["items"] if i["username"] == "burak")
        self.assertIn("Birim: Satın Alma → Finans", burak["apply_changes"])
        self.assertIn("Erişim sonu: süresiz →", burak["apply_changes"])


class ParametreKodu(Base):
    """PLT-AN-21: parametre kodu değiştirilemez; yalnızca modüllerin tanıdığı kodla parametre açılır."""

    def policy(self, code):
        return next(p for p in self.ok("GET", "/policies?limit=500") if p["code"] == code)

    def test_kod_degistirilemez(self):
        p = self.policy("schedule.warning_days")
        status, reply = self.call("PATCH", f"/policies/{p['id']}", {"code": "schedule.warning_days_x"})
        self.assertEqual(status, 400)
        self.assertIn("Parametre kodu değiştirilemez", reply["error"])
        self.ok("PATCH", f"/policies/{p['id']}", {"code": "schedule.warning_days", "change_reason": "Test değişikliği gerekçesi", "value_json": "45"})
        self.assertEqual(self.policy("schedule.warning_days")["value_json"], "45")

    def test_bilinmeyen_kod_acilamaz_bilinen_acilir(self):
        status, reply = self.call("POST", "/policies", {"code": "uydurma.parametre", "value_json": "1"})
        self.assertEqual(status, 400)
        self.assertIn("bilinen bir parametre kodu değil", reply["error"])
        with self.db() as db:
            db.execute("DELETE FROM tdr_policies WHERE code='schedule.warning_days'")
        self.assertEqual(self.call("POST", "/policies", {"code": "schedule.warning_days", "value_json": "20"})[0], 201)

    def test_kurulumdaki_her_kod_bilinir(self):
        from tedarik.modules.core import known_policy_codes
        full = self.make(modules="core,performance,surveys,risks,documents,grc,cmdb,continuity,transfer,dashboard,"
                                 "insights,datagov,workflow,sourcing")
        with full.database.connect() as db:
            seeded = {r["code"] for r in rows(db, "SELECT code FROM tdr_policies")}
        self.assertEqual(sorted(seeded - known_policy_codes()), [])


class AktarimKimlikEslemesi(Base):
    """PLT-AN-38: düz sayı kayıt kimliğine düşmez; kimlikle eşleme yalnızca açık '#12' biçimiyle."""

    def test_duz_sayi_kimlik_sayilmaz(self):
        self.ok("POST", "/suppliers", {"name": "Alfa Bilişim"})
        beta = self.ok("POST", "/suppliers", {"name": "Beta Bilişim"})["id"]
        res = RESOURCES["engagements"]
        with self.db() as db:
            with self.assertRaises(crud.Invalid) as raised:
                transfer.convert(db, res, "supplier_id", str(beta))
            self.assertIn("'#12' biçimini", str(raised.exception))
            self.assertEqual(transfer.convert(db, res, "supplier_id", f"#{beta}"), beta)
            self.assertEqual(transfer.convert(db, res, "supplier_id", "beta bilişim"), beta)
            code = one(db, "SELECT code FROM tdr_suppliers WHERE id=?", (beta,))["code"]
            self.assertEqual(transfer.convert(db, res, "supplier_id", code), beta)
            with self.assertRaises(crud.Invalid):
                transfer.convert(db, res, "supplier_id", "#999999")
            self.assertEqual(transfer._display(db, res, "supplier_id", 999999, {}), "#999999")   # kodsuz değer açık biçimde

    def test_sablon_aciklamasi_bicimi_soyler(self):
        status, reply = self.call("GET", "/import/templates/engagements")
        try:
            from tedarik.vendor import xlsx_io
        except ImportError:                                   # paketsiz kurulum: XLSX yerine anlaşılır 400
            self.assertEqual(status, 400)
            self.assertIn("defusedxml", reply["error"])
            return
        self.assertEqual(status, 200)
        notes = {r[0]: r for r in xlsx_io.read_xlsx(reply.content)["Açıklama"][1:] if r}
        self.assertIn("#12 biçimi", notes["Tedarikçi (kod veya ad)"][2])


class OkumaVeriYazmaz(Base):
    """PLT-AN-41: İşlerim, Kontrol Görevleri ve kontrol ekranı görev üretmez; görev kontrol yazılınca ve günlük işte açılır."""

    def control(self, **extra):
        data = {"name": "Ay sonu erişim listesi", "execution_mode": "manual", "frequency": "monthly", "owner": "ayse",
                "method": "Liste kontrol edilir.", **extra}
        return self.ok("POST", "/controls", data)["id"]

    def tasks(self):
        with self.db() as db:
            return rows(db, "SELECT id, control_id FROM tdr_control_tasks")

    def test_get_gorev_uretmez_yazma_uretir(self):
        ctl = self.control(task_trigger="event", frequency="on_demand")
        with self.db() as db:                     # ayarı yazma yolunu atlayarak değiştir: yalnızca günlük iş görür
            db.execute("UPDATE tdr_controls SET task_trigger='schedule', frequency='monthly' WHERE id=?", (ctl,))
        ayse = self.make(role="SUPPLIER_MANAGER", user="ayse")
        self.ok("GET", "/my-work", app=ayse)
        self.ok("GET", "/control_tasks/board?view=all")
        self.ok("GET", f"/controls/{ctl}/context")
        self.assertEqual(self.tasks(), [])
        with self.db() as db:
            self.assertIsNone(one(db, "SELECT id FROM tdr_audit_log WHERE method='GENERATE'"))
        self.ok("PATCH", f"/controls/{ctl}", {"task_due_days": 3})            # görev ayarı yazıldı: görev hemen açılır
        self.assertEqual([t["control_id"] for t in self.tasks()], [ctl])
        self.ok("PATCH", f"/controls/{ctl}", {"description": "Açıklama"})      # görevle ilgisiz alan: tekrar açılmaz
        self.assertEqual(len(self.tasks()), 1)

    def test_yeni_kontrol_ve_gunluk_is(self):
        ctl = self.control(task_trigger="schedule")
        self.assertEqual([t["control_id"] for t in self.tasks()], [ctl])
        other = self.control(name="Çeyrek sonu yedek testi", task_trigger="event", frequency="on_demand")
        with self.db() as db:
            db.execute("UPDATE tdr_controls SET task_trigger='schedule', frequency='quarterly' WHERE id=?", (other,))
            from tedarik.modules.control_tasks import task_reminders
            task_reminders(db, self.app)
        self.assertEqual(sorted(t["control_id"] for t in self.tasks()), sorted([ctl, other]))


class VarsayilanSirket(Base):
    """FRM-AN-06: core.default_company etkin bir kendi şirketimizi göstermeli; o şirket pasifleştirilemez."""

    def policy_id(self):
        return next(p for p in self.ok("GET", "/policies?limit=500") if p["code"] == "core.default_company")["id"]

    def test_gecersiz_kod_reddedilir(self):
        pid = self.policy_id()
        status, reply = self.call("PATCH", f"/policies/{pid}", {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps("SRK-9999")})
        self.assertEqual(status, 400)
        self.assertIn("etkin bir kendi şirketimiz", reply["error"])
        customer = self.ok("POST", "/companies", {"name": "Müşteri Banka", "kind": "customer"})["id"]
        code = self.ok("GET", f"/companies/{customer}")["code"]
        self.assertEqual(self.call("PATCH", f"/policies/{pid}", {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps(code)})[0], 400)
        self.ok("PATCH", f"/policies/{pid}", {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps("")})          # boş: tek etkin şirket kullanılır
        self.ok("PATCH", f"/policies/{pid}", {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps("SRK-0001")})

    def test_varsayilan_sirket_pasiflestirilemez(self):
        with self.db() as db:
            own = one(db, "SELECT id FROM tdr_companies WHERE code='SRK-0001'")["id"]
        status, reply = self.call("PATCH", f"/companies/{own}", {"active": 0})
        self.assertEqual(status, 400)
        self.assertIn("varsayılan şirket parametresinde", reply["error"])
        self.assertEqual(self.call("PATCH", f"/companies/{own}", {"kind": "customer"})[0], 400)
        self.ok("PATCH", f"/companies/{own}", {"name": "Örnek Holding A.Ş."})            # diğer alanlar serbest
        second = self.ok("POST", "/companies", {"name": "Örnek Teknoloji A.Ş.", "kind": "own"})["id"]
        code = self.ok("GET", f"/companies/{second}")["code"]
        self.ok("PATCH", f"/policies/{self.policy_id()}", {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps(code)})
        self.ok("PATCH", f"/companies/{own}", {"active": 0})                                 # artık varsayılan değil


class FirmaAdiKilidi(Base):
    """FRM-AN-13: ad tekilliği denetimi kilit altında yapılır."""

    def test_denetim_kilit_alir(self):
        locks = []

        class Recording:
            def __init__(self, db):
                self.db = db

            def lock(self, name=None):
                locks.append(name)
                return self.db.lock(name)

            def __getattr__(self, attr):
                return getattr(self.db, attr)
        self.ok("POST", "/suppliers", {"name": "Gama Lojistik"})
        with self.db() as db:
            with self.assertRaises(crud.Invalid):
                firms._no_duplicate(Recording(db), "GAMA LOJİSTİK", None)
        self.assertEqual(locks, ["firm-name"])
        self.assertEqual(self.call("POST", "/suppliers", {"name": "gama lojistik"})[0], 400)


class SonaErenTedarikciyeAngajman(Base):
    """FRM-AN-25: yeni angajman yalnızca politikadaki tedarikçi durumlarında açılır."""

    def test_sona_ermis_tedarikciye_angajman_acilmaz(self):
        unit, item, supplier, engagement = self.base_data()
        self.ok("PATCH", f"/suppliers/{supplier}", {"status": "offboarding", "status_reason": "Hizmet şirket içine alınıyor"})
        self.ok("PATCH", f"/suppliers/{supplier}", {"status": "terminated", "status_reason": "Sözleşme yenilenmedi, çıkış tamam"})
        body = {"supplier_id": supplier, "catalog_item_id": item, "org_unit_id": unit}
        status, reply = self.call("POST", "/engagements", body)
        self.assertEqual(status, 400)
        self.assertIn("Sona erdi", reply["error"])
        self.assertIn("engagement.supplier_statuses", reply["error"])
        self.ok("PATCH", f"/engagements/{engagement}", {"status": "ended", "end_date": day(0)})   # mevcut kayıt kapatılır
        pid = next(p for p in self.ok("GET", "/policies?limit=500") if p["code"] == "engagement.supplier_statuses")["id"]
        self.assertEqual(self.call("PATCH", f"/policies/{pid}", {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps(["bilinmeyen"])})[0], 400)
        self.assertEqual(self.call("PATCH", f"/policies/{pid}", {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps([])})[0], 400)
        self.ok("PATCH", f"/policies/{pid}", {"change_reason": "Test değişikliği gerekçesi", "value_json": json.dumps(["prospect", "active", "suspended", "terminated"])})
        self.assertEqual(self.call("POST", "/engagements", body)[0], 201)

    def test_aday_ve_askidaki_tedarikciye_acilir(self):
        unit, item, supplier, _ = self.base_data()
        for status in ("prospect", "suspended"):
            with self.db() as db:                       # geçiş kuralı ayrı sınanır (test_bolum02_eksik, K-064)
                db.execute("UPDATE tdr_suppliers SET status=? WHERE id=?", (status, supplier))
            self.assertEqual(self.call("POST", "/engagements", {"supplier_id": supplier, "catalog_item_id": item,
                                                                "org_unit_id": unit})[0], 201)
        self.ok("PATCH", f"/suppliers/{supplier}", {"status": "offboarding", "status_reason": "Çıkış süreci başladı"})
        self.assertEqual(self.call("POST", "/engagements", {"supplier_id": supplier, "catalog_item_id": item,
                                                            "org_unit_id": unit})[0], 400)


class KaynakBulmaDortGoz(Base):
    """FRM-AN-41: ihtiyacı açan ve kazananı belirleyen onaylayamaz."""

    MODULES = "core,workflow,sourcing"

    def setUp(self):
        super().setUp()
        self.requester = self.make(modules=self.MODULES, user="talep.eden", role="SUPPLIER_MANAGER")
        self.chooser = self.make(modules=self.MODULES, user="secen.yonetici", role="SUPPLIER_MANAGER")
        self.approver = self.make(modules=self.MODULES, user="onaylayan.yonetici", role="SUPPLIER_MANAGER")

    def step(self, need, action, app):
        return self.call("POST", f"/needs/{need}/transition", {"action": action}, app=app)

    def test_talep_eden_ve_secen_onaylayamaz(self):
        unit, _, supplier, _ = self.base_data()
        need = self.ok("POST", "/needs", {"title": "Ek lisans", "org_unit_id": unit}, app=self.requester)["id"]
        self.step(need, "submit", self.requester)
        self.ok("POST", "/need_candidates", {"need_id": need, "supplier_id": supplier, "selected": 1}, app=self.chooser)
        self.assertEqual(self.step(need, "select_existing", self.chooser)[1]["state"], "approval")
        status, reply = self.step(need, "approve", self.requester)
        self.assertEqual(status, 409)
        self.assertIn("İhtiyacı açan kişi onaylayamaz", reply["error"])
        status, reply = self.step(need, "approve", self.chooser)
        self.assertEqual(status, 409)
        self.assertIn("Kazananı belirleyen kişi onaylayamaz", reply["error"])
        self.assertEqual(self.step(need, "approve", self.approver)[1]["state"], "completed")

    def test_eski_tanim_dort_goz_korumasi_alir(self):
        with self.requester.database.connect() as db:
            stored = one(db, "SELECT id, definition_json FROM tdr_workflow_definitions WHERE code='sourcing_default'")
            spec = json.loads(stored["definition_json"])
            for t in spec["transitions"]:
                if t["action"] == "approve":
                    t.pop("guards", None)
            db.execute("UPDATE tdr_workflow_definitions SET definition_json=? WHERE id=?", (json.dumps(spec), stored["id"]))
        again = self.make(modules=self.MODULES)                 # açılışta onay geçişi korumayı geri alır
        with again.database.connect() as db:
            spec = json.loads(one(db, "SELECT definition_json FROM tdr_workflow_definitions WHERE code='sourcing_default'")
                              ["definition_json"])
        approve = next(t for t in spec["transitions"] if t["action"] == "approve")
        self.assertIn("four_eyes", approve["guards"])
        matrix = self.ok("GET", "/roles/matrix", app=again)
        self.assertTrue(any("kaynak bulma onayını" in s["rule"] for s in matrix["segregation"]))
