"""K-077: kurumun kalan üç karar maddesi ve yerel iki adımlı giriş kararı.

PRF-AN-28: tedarikçi anketini tedarikçinin kendisi değil, şirket içindeki sahibi ve paydaşları yanıtlar. "Sahip ve
paydaşları davet et" her hedefe kendi firma sahibini ve süren angajmanlarının iş sahiplerini davet eder.
"""
import json

from test_anket import AnketTabani
from tedarik.db import utcnow


class SahipVePaydasDaveti(AnketTabani):
    def setUp(self):
        super().setUp()
        self.sales = self.ok("POST", "/org_units", {"name": "Satış"})["id"]
        with self.db() as db:
            for name, unit, active in (("sahip1", None, 1), ("ayse", self.unit, 1), ("can", self.sales, 1),
                                       ("pasif", None, 0)):
                uid = db.execute("INSERT INTO users (username, display_name, is_active, created_at) VALUES (?,?,?,?)",
                                 (name, name.title(), active, utcnow())).lastrowid
                if unit:
                    db.execute("INSERT INTO tdr_user_units (user_id, org_unit_id, assigned_by, assigned_at) "
                               "VALUES (?,?,?,?)", (uid, unit, "dev", utcnow()))
            db.execute("UPDATE tdr_suppliers SET owner=? WHERE id=?", ("sahip1", self.supplier))
            db.execute("UPDATE tdr_suppliers SET owner=? WHERE id=?", ("pasif", self.other))
        self.other_engagement = self.ok("POST", "/engagements", {
            "supplier_id": self.other, "catalog_item_id": self.item, "org_unit_id": self.sales,
            "business_owner": "can"})["id"]
        self.third = self.ok("POST", "/suppliers", {"name": "Sahipsiz Hizmet A.Ş.", "tier": "standard"})["id"]

    def campaign(self, subject="supplier"):
        template, _ = self.template()
        return self.ok("POST", "/survey_campaigns", {"name": "Dönem anketi", "template_id": template,
                                                     "subject": subject})["id"]

    def invites(self, campaign):
        context = self.ok("GET", f"/survey_campaigns/{campaign}/context")
        names = {t["id"]: t["supplier_id"] for t in context["targets"]}
        return {(i["respondent"], names[i["target_id"]], i["org_unit_id"]) for i in context["invitations"]}

    def test_her_tedarikciye_kendi_sahibi_ve_paydaslari(self):
        k = self.campaign()
        self.ok("POST", f"/survey_campaigns/{k}/targets", {"supplier_ids": [self.supplier, self.other, self.third]})
        reply = self.ok("POST", f"/survey_campaigns/{k}/invite", {"respondents": "owners"})
        self.assertEqual((reply["created"], reply["skipped"]), (3, 0))
        self.assertEqual(reply["without_owner"], ["Sahipsiz Hizmet A.Ş."])
        self.assertEqual(len(reply["unmatched"]), 1)
        self.assertIn("devre dışı", reply["unmatched"][0])              # devre dışı firma sahibi davet edilmez
        self.assertEqual(self.invites(k), {("sahip1", self.supplier, None), ("ayse", self.supplier, self.unit),
                                           ("can", self.other, self.sales)})   # kişi yalnızca kendi tedarikçisini
        again = self.ok("POST", f"/survey_campaigns/{k}/invite", {"respondents": "owners"})
        self.assertEqual((again["created"], again["skipped"]), (0, 3))
        log = [e for e in self.ok("GET", f"/audit_log?object_type=survey_campaigns&object_id={k}") if e["method"] == "INVITE"]
        self.assertEqual(json.loads(log[0]["changes_json"])["mode"], "owners")

    def test_secilen_hedef_angajman_anketi_ve_sinirlar(self):
        k = self.campaign()
        self.ok("POST", f"/survey_campaigns/{k}/targets", {"supplier_ids": [self.supplier, self.other]})
        targets = {t["supplier_id"]: t["id"] for t in self.ok("GET", f"/survey_campaigns/{k}/context")["targets"]}
        self.ok("POST", f"/survey_campaigns/{k}/invite", {"respondents": "owners", "target_ids": [targets[self.other]]})
        self.assertEqual(self.invites(k), {("can", self.other, self.sales)})
        engagement = self.campaign("engagement")
        self.ok("POST", f"/survey_campaigns/{engagement}/targets", {"engagement_ids": [self.engagement]})
        self.ok("POST", f"/survey_campaigns/{engagement}/invite", {"respondents": "owners"})
        self.assertEqual(self.invites(engagement), {("sahip1", self.supplier, None), ("ayse", self.supplier, self.unit)})
        standalone = self.campaign("none")
        status, reply = self.call("POST", f"/survey_campaigns/{standalone}/invite", {"respondents": "owners"})
        self.assertEqual(status, 400)
        self.assertIn("Bağımsız", reply["error"])
        empty = self.campaign()
        self.assertEqual(self.call("POST", f"/survey_campaigns/{empty}/invite", {"respondents": "owners"})[0], 400)
        viewer = self.make(role="VIEWER")
        self.assertEqual(self.call("POST", f"/survey_campaigns/{k}/invite", {"respondents": "owners"}, app=viewer)[0], 403)
