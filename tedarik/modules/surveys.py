"""Anket motoru: tedarikçi memnuniyeti, tedarikçi risk değerlendirmesi ve bağımsız (genel) anketler.

Kavramlar
- **Şablon** (`survey_templates`): amaç (memnuniyet, risk, genel), giriş ve kapanış metni, bölümler, sorular.
  Taslakken düzenlenir; yayımlanınca dondurulur. Değişiklik için yeni sürüm kopyalanır; geçmiş yanıtlar
  hangi sorularla verildiyse onlarla kalır.
- **Soru** (`survey_questions`): türler 1–5 ölçek, tavsiye (0–10), evet/hayır, tek seçim, çoklu seçim, metin,
  sayı, tarih. Ağırlık, seçenek puanları, koşullu gösterim (`show_if`), risk kategorisi ve eşiği taşır.
- **Kampanya** (`survey_campaigns`): şablonun bir uygulaması. Konu: yok (bağımsız anket), tedarikçi veya
  angajman. Katılım: davetliler veya tüm kullanıcılar. Anonim olabilir.
- **Hedef** (`survey_targets`): değerlendirilen tedarikçi veya angajman. Bir kampanya birçok hedefi kapsar.
- **Davet** ve **yanıt**: yanıt taslak olarak kaydedilir, gönderilince değişmez.

Puanlama (0–100): 1–5 ölçek (v−1)×25; tavsiye v×10; evet/hayır ve seçimler seçenek puanıyla (evet=100,
hayır=0 varsayılan; olumsuz soruda seçenek puanı tersine çevrilir); çoklu seçimde seçilenlerin ortalaması.
Metin, sayı ve tarih puanlanmaz. Yanıt puanı ağırlıklı ortalamadır. Tavsiye sorusunda ayrıca NPS hesaplanır.

Risk bağlantısı: risk kategorisi ve eşiği olan soruda bir hedefin ortalama puanı eşiğin altındaysa sonuçta
"risk sinyali" görünür; yetkili kişi sinyalden tek adımda tedarikçi riski açar (`origin_ref` ile izlenir).

Anonimlik: anonim kampanyada yanıt kişiyle eşleşmez (davet yalnızca "yanıtlandı" olur); kişi anahtarı
kampanyaya özgü gizli tuzla özetlenir. Yanıt sayısı `min_responses` altındaysa ayrıntılı sonuç gösterilmez.
"""
import hashlib
import json
import secrets
from datetime import date, timedelta

from .. import audit, auth as authz, crud, people
from ..auth import Principal
from ..db import one, rows, utcnow
from ..http import API, guard_readonly
from ..schema import RESOURCES, Resource, fk
from . import reminder
from .core import POLICY_RULES, int_rule, policy
from .firms import require_supplier, supplier_only

M = "surveys"
KINDS = ("scale_1_5", "nps_0_10", "yes_no", "single_choice", "multi_choice", "text", "number", "date")
CHOICE_KINDS = ("single_choice", "multi_choice")
RISK_CATEGORIES = ("continuity", "security", "compliance", "financial", "concentration", "performance",
                   "privacy", "reputation", "exit")
YES_NO = [{"value": "yes", "label": "Evet", "score": 100}, {"value": "no", "label": "Hayır", "score": 0}]
TEXT_LIMIT = 5000
SYSTEM = Principal("system", "ADMIN", "system", "Zamanlanmış görev")

DEFAULT_POLICIES = {
    "survey.signal_min_responses": (3, "Bir tedarikçide risk sinyali oluşması ve sinyalden risk açılabilmesi için gereken "
                                       "en az gönderilmiş yanıt sayısı (1–100); anonim kampanyada kampanyanın eşiği "
                                       "daha yüksekse o geçerlidir"),
    # PRF-AN-24 (K-065): kurumun hatırlatma alışkanlığına göre değiştirilebilir
    "survey.reminder_days": (3, "Açık anket kampanyasında yanıtlamamış davetliye kapanıştan kaç gün önce hatırlatma "
                                "gideceği (0–30; 0 hatırlatmayı kapatır)"),
}


def _signal_min_rule(value):
    if type(value) is not int or not 1 <= value <= 100:
        raise crud.Invalid("En az yanıt sayısı 1–100 arasında tamsayı olmalı")


POLICY_RULES["survey.signal_min_responses"] = _signal_min_rule
POLICY_RULES["survey.reminder_days"] = int_rule(0, 30, "Hatırlatma günü")

TEMPLATES = Resource("survey_templates", "Anket Şablonları", {
    "code": "TEXT NOT NULL", "name": "TEXT NOT NULL", "purpose": "TEXT NOT NULL DEFAULT 'general'",
    "description": "TEXT", "intro": "TEXT", "outro": "TEXT", "status": "TEXT NOT NULL DEFAULT 'draft'",
    "version": "INTEGER NOT NULL DEFAULT 1", "parent_id": fk("survey_templates", False),
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="SAB", unique=(("code", "version"),), search=("code", "name", "description"),
    readonly=("status", "version", "parent_id"),
    enums={"purpose": ("satisfaction", "risk", "general"), "status": ("draft", "published", "retired")})

SECTIONS = Resource("survey_sections", "Anket Bölümleri", {
    "template_id": fk("survey_templates"), "position": "INTEGER NOT NULL DEFAULT 1", "title": "TEXT NOT NULL",
    "description": "TEXT"}, module=M, search=("title",))

QUESTIONS = Resource("survey_questions", "Anket Soruları", {
    "template_id": fk("survey_templates"), "section_id": fk("survey_sections", False),
    "position": "INTEGER NOT NULL DEFAULT 1", "code": "TEXT", "text": "TEXT NOT NULL", "help": "TEXT",
    "kind": "TEXT NOT NULL DEFAULT 'scale_1_5'", "required": "INTEGER NOT NULL DEFAULT 1",
    "weight": "REAL NOT NULL DEFAULT 1", "options_json": "TEXT", "show_if_json": "TEXT",
    "risk_category": "TEXT", "risk_threshold": "INTEGER", "disabled": "INTEGER NOT NULL DEFAULT 0"},
    module=M, unique=(("template_id", "code"),), search=("text", "code"),
    enums={"kind": KINDS, "risk_category": RISK_CATEGORIES})


def _question_categories(db):
    """RSK-AN-07 (K-075): sorunun risk kategorisi kurumun risk kategorilerinden (`risk.categories`) seçilir: yerleşik
    kategorilerden anketle ölçülebilenler (RISK_CATEGORIES) ve kurumun eklediği kategoriler; pasif olan yeni soruda
    seçilemez."""
    from .risks import CATEGORIES, category_options
    return [o for o in category_options(db) if o["value"] in RISK_CATEGORIES or o["value"] not in CATEGORIES]


QUESTIONS.choices["risk_category"] = _question_categories

CAMPAIGNS = Resource("survey_campaigns", "Anket Kampanyaları", {
    "code": "TEXT NOT NULL UNIQUE", "name": "TEXT NOT NULL", "template_id": fk("survey_templates"),
    "description": "TEXT", "subject": "TEXT NOT NULL DEFAULT 'none'", "audience": "TEXT NOT NULL DEFAULT 'invited'",
    "anonymous": "INTEGER NOT NULL DEFAULT 0", "min_responses": "INTEGER NOT NULL DEFAULT 3",
    "period_start": "DATE", "period_end": "DATE", "opens_on": "DATE", "closes_on": "DATE",
    "owner": "TEXT", "status": "TEXT NOT NULL DEFAULT 'draft'", "opened_at": "TIMESTAMP", "closed_at": "TIMESTAMP",
    "salt": "TEXT", "created_at": "TIMESTAMP NOT NULL"},
    module=M, code_prefix="KMP", search=("code", "name", "description"), readonly=("status", "opened_at", "closed_at"),
    private=("salt",),                          # anonim yanıt anahtarının tuzu hiçbir yanıtta dönmez (analiz PRF-AN-30)
    enums={"subject": ("none", "supplier", "engagement"), "audience": ("invited", "all"),
           "status": ("draft", "open", "closed")})

TARGETS = Resource("survey_targets", "Değerlendirilen Tedarikçiler", {
    "campaign_id": fk("survey_campaigns"), "supplier_id": fk("suppliers"), "engagement_id": fk("engagements", False)},
    module=M, api=("list", "get", "create"), search=())

INVITES = Resource("survey_invitations", "Anket Davetleri", {
    "campaign_id": fk("survey_campaigns"), "respondent": "TEXT NOT NULL", "target_id": fk("survey_targets", False),
    "org_unit_id": fk("org_units", False), "status": "TEXT NOT NULL DEFAULT 'pending'", "answered_at": "TIMESTAMP"},
    module=M, api=("list", "get", "create"), search=("respondent",), readonly=("status", "answered_at"),
    enums={"status": ("pending", "answered")})

RESPONSES = Resource("survey_responses", "Anket Yanıtları", {
    "campaign_id": fk("survey_campaigns"), "target_id": fk("survey_targets", False),
    "invitation_id": fk("survey_invitations", False), "respondent": "TEXT", "respondent_key": "TEXT NOT NULL",
    "status": "TEXT NOT NULL DEFAULT 'draft'", "score": "REAL", "started_at": "TIMESTAMP NOT NULL",
    "submitted_at": "TIMESTAMP"},
    module=M, api=(), search=(), unique=(("campaign_id", "respondent_key"),),
    enums={"status": ("draft", "submitted")})

ANSWERS = Resource("survey_answers", "Yanıt Ayrıntıları", {
    "response_id": fk("survey_responses"), "question_id": fk("survey_questions"), "value_text": "TEXT",
    "value_number": "REAL", "values_json": "TEXT", "score": "REAL"},
    module=M, api=(), search=(), unique=(("response_id", "question_id"),))


# ------------------------------------------------------------------ yardımcılar

def _json(text, default=None):
    return json.loads(text) if text else default


def _template_draft(db, template_id):
    template = crud.get(db, TEMPLATES, template_id)
    if template["status"] != "draft":
        raise crud.Conflict("Yayımlanmış şablon değiştirilemez; yeni sürüm oluşturun")
    return template


def _options(kind, raw):
    if kind == "yes_no" and not raw:
        return YES_NO
    if kind not in CHOICE_KINDS + ("yes_no",):
        if raw:
            raise crud.Invalid("Seçenekler yalnızca seçimli sorularda kullanılır")
        return None
    options = _json(raw, []) if isinstance(raw, str) else raw
    if not isinstance(options, list) or not options or len(options) > 50:
        raise crud.Invalid("Seçimli soru için 1–50 seçenek gerekli")
    seen = set()
    for item in options:
        if not isinstance(item, dict) or not isinstance(item.get("label"), str) or not item["label"].strip():
            raise crud.Invalid("Her seçeneğin bir etiketi olmalı")
        item.setdefault("value", item["label"].strip())
        if item["value"] in seen:
            raise crud.Invalid("Seçenek değerleri tekrarlanamaz")
        seen.add(item["value"])
        score = item.get("score")
        if score is not None and (isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 100):
            raise crud.Invalid("Seçenek puanı 0–100 aralığında olmalı")
    if kind == "yes_no" and {o["value"] for o in options} != {"yes", "no"}:
        raise crud.Invalid("Evet/Hayır sorusunda seçenek değerleri yes ve no olmalı")
    return options


def _order(db, template_id):
    """Yanıtlayanın gördüğü sıra: bölüm sırası (bölümsüz sorular en sonda), sonra soru sırası ve kayıt sırası."""
    sections = {r["id"]: i for i, r in enumerate(rows(
        db, "SELECT id FROM tdr_survey_sections WHERE template_id=? ORDER BY position, id", (template_id,)))}
    return lambda q: (sections.get(q.get("section_id"), len(sections)), q.get("position") or 1, q.get("id") or 10 ** 12)


def condition_problems(db, template_id):
    """Koşul bütünlüğü (PRF-AN-20): koşullu sorunun kaynağı aynı şablonda etkin bir soru olmalı ve yanıtlayana ondan
    önce gösterilmeli. Kaynak hep önce geldiği için döngüsel bağımlılık oluşamaz."""
    key = _order(db, template_id)
    questions = rows(db, "SELECT id, code, section_id, position, disabled, show_if_json FROM tdr_survey_questions "
                         "WHERE template_id=?", (template_id,))
    active = {q["code"]: q for q in questions if not q["disabled"]}
    problems = []
    for q in questions:
        if q["disabled"] or not q["show_if_json"]:
            continue
        source = (_json(q["show_if_json"]) or {}).get("question")
        if source not in active or source == q["code"]:
            problems.append(f"{q['code']}: koşuldaki {source} sorusu şablonda yok veya kaldırılmış")
        elif key(active[source]) >= key(q):
            problems.append(f"{q['code']}: koşuldaki {source} sorusu bu sorudan sonra gösteriliyor")
    return problems


def _require_conditions(db, template_id, before=()):
    problems = [p for p in condition_problems(db, template_id) if p not in before]
    if problems:
        raise crud.Invalid("Koşul hatası: " + "; ".join(problems[:5]) + ". Koşulun kaynağı olan soru, koşullu sorudan "
                           "önce gelmeli ve kaldırılmamış olmalı.")


def _question_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    _template_draft(db, merged["template_id"])
    if current and data.get("template_id") not in (None, current["template_id"]):
        raise crud.Invalid("Soru başka şablona taşınamaz")
    if current and data.get("code") not in (None, current["code"]):
        raise crud.Invalid("code: Soru kodu ilk kayıttan sonra değiştirilemez; koşullar ve sonuç raporları bu kodu kullanır")
    if current and merged.get("disabled") and not current["disabled"]:
        used = [q["code"] for q in rows(db, "SELECT code, show_if_json FROM tdr_survey_questions WHERE template_id=? "
                                            "AND disabled=0 AND show_if_json IS NOT NULL AND id<>?",
                                        (current["template_id"], current["id"]))
                if (_json(q["show_if_json"]) or {}).get("question") == current["code"]]
        if used:
            raise crud.Invalid(f"Bu soru {', '.join(used)} sorusunun gösterim koşulunda kullanılıyor; önce o koşulu "
                               "kaldırın veya değiştirin")
    kind = merged.get("kind") or "scale_1_5"
    if "options_json" in data or "kind" in data or current is None:
        options = _options(kind, data.get("options_json", merged.get("options_json")))
        data["options_json"] = json.dumps(options, ensure_ascii=False) if options else None
    if merged.get("section_id"):
        section = crud.get(db, SECTIONS, merged["section_id"])
        if section["template_id"] != merged["template_id"]:
            raise crud.Invalid("Bölüm bu şablona ait değil")
    weight = merged.get("weight", 1)
    if weight is not None and not 0 <= weight <= 100:
        raise crud.Invalid("Ağırlık 0–100 aralığında olmalı")
    threshold = merged.get("risk_threshold")
    if threshold is not None and not 0 <= threshold <= 100:
        raise crud.Invalid("Risk eşiği 0–100 aralığında olmalı")
    if threshold is not None and not merged.get("risk_category"):
        raise crud.Invalid("Risk eşiği için risk kategorisi seçin")
    if kind not in ("scale_1_5", "nps_0_10", "yes_no", "single_choice", "multi_choice") and merged.get("risk_category"):
        raise crud.Invalid("Risk kategorisi yalnızca puanlanan sorularda kullanılır")
    if current is None and not merged.get("code"):
        count = one(db, "SELECT COUNT(*) AS n FROM tdr_survey_questions WHERE template_id=?",
                    (merged["template_id"],))["n"]
        code = f"S{count + 1}"
        while one(db, "SELECT 1 AS x FROM tdr_survey_questions WHERE template_id=? AND code=?",
                  (merged["template_id"], code)):
            count += 1
            code = f"S{count + 1}"
        data["code"] = code
    if "show_if_json" in data and data["show_if_json"]:
        rule = _json(data["show_if_json"]) if isinstance(data["show_if_json"], str) else data["show_if_json"]
        if not isinstance(rule, dict) or not isinstance(rule.get("question"), str) or \
                not {"equals", "in", "min", "max"} & set(rule):
            raise crud.Invalid("Koşul biçimi: {\"question\": \"S1\", \"equals\" | \"in\" | \"min\" | \"max\": ...}")
        source = one(db, "SELECT * FROM tdr_survey_questions WHERE template_id=? AND code=? AND disabled=0",
                     (merged["template_id"], rule["question"]))
        if not source or (current and source["id"] == current["id"]):
            raise crud.Invalid("Koşuldaki soru bu şablonda bulunamadı")
        key = _order(db, merged["template_id"])
        if key(source) >= key(merged):
            raise crud.Invalid(f"Koşuldaki soru ({source['code']}) bu sorudan önce gösterilmeli; koşulu daha önceki bir "
                               "soruya bağlayın veya soruyu kaynağın altına taşıyın")
        data["show_if_json"] = json.dumps(rule, ensure_ascii=False)


def _section_rules(db, data, current, principal):
    _template_draft(db, {**(current or {}), **data}["template_id"])


def _template_rules(db, data, current, principal):
    if current is not None and current["status"] != "draft":
        raise crud.Conflict("Yayımlanmış şablon değiştirilemez; yeni sürüm oluşturun")


def _campaign_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    if current is not None and current["status"] != "draft":
        allowed = {"name", "description", "closes_on", "owner", "min_responses"}
        if set(data) - allowed:
            raise crud.Conflict("Açılmış kampanyada yalnızca ad, açıklama, kapanış tarihi ve sahip değişir")
        if data.get("min_responses") is not None and data["min_responses"] < current["min_responses"]:
            raise crud.Conflict("Açılmış kampanyada en az yanıt eşiği düşürülemez, yalnızca artırılabilir")
    template = crud.get(db, TEMPLATES, merged["template_id"])
    if template["status"] == "retired" and (current is None or merged["template_id"] != current["template_id"]):
        raise crud.Invalid("Kullanımdan kaldırılmış şablonla yeni kampanya açılamaz; şablonun yeni sürümünü seçin")
    if merged.get("min_responses") is not None and not 1 <= merged["min_responses"] <= 100:
        raise crud.Invalid("En az yanıt sayısı 1–100 olmalı")
    if merged.get("anonymous") not in (None, 0, 1):
        raise crud.Invalid("Anonim 0 veya 1 olmalı")
    if merged.get("opens_on") and merged.get("closes_on") and merged["closes_on"] < merged["opens_on"]:
        raise crud.Invalid("Kapanış tarihi açılıştan önce olamaz")
    if merged.get("period_start") and merged.get("period_end") and \
            str(merged["period_end"])[:10] < str(merged["period_start"])[:10]:          # PRF-AN-26 (K-065)
        raise crud.Invalid("period_end: Değerlendirilen dönemin sonu başından önce olamaz")
    if current is None:
        data["salt"] = secrets.token_hex(16)
        data.setdefault("owner", principal.username if principal else None)


def _target_rules(db, data, current, principal):
    campaign = crud.get(db, CAMPAIGNS, data["campaign_id"])
    if campaign["status"] == "closed":
        raise crud.Conflict("Kapalı kampanyaya hedef eklenemez")
    if campaign["subject"] == "none":
        raise crud.Invalid("Bağımsız ankette değerlendirilen tedarikçi olmaz")
    if campaign["subject"] == "engagement":
        if not data.get("engagement_id"):
            raise crud.Invalid("Angajman anketinde angajman seçilmeli")
        engagement = crud.get(db, RESOURCES["engagements"], data["engagement_id"])
        data["supplier_id"] = engagement["supplier_id"]
    elif data.get("engagement_id"):
        raise crud.Invalid("Tedarikçi anketinde angajman seçilmez")
    if one(db, "SELECT id FROM tdr_survey_targets WHERE campaign_id=? AND supplier_id=? AND "
               "COALESCE(engagement_id, 0)=?", (data["campaign_id"], data["supplier_id"],
                                                data.get("engagement_id") or 0)):
        raise crud.Conflict("Bu hedef kampanyada zaten var")


def _invite_rules(db, data, current, principal):
    campaign = crud.get(db, CAMPAIGNS, data["campaign_id"])
    if campaign["status"] == "closed":
        raise crud.Conflict("Kapalı kampanyaya davet eklenemez")
    target = data.get("target_id")
    if campaign["subject"] != "none" and not target:
        raise crud.Invalid("Tedarikçi anketinde davet bir hedefe bağlanır (target_id)")
    if campaign["subject"] == "none" and target:
        raise crud.Invalid("Bağımsız ankette hedef olmaz")
    if target and crud.get(db, TARGETS, target)["campaign_id"] != campaign["id"]:
        raise crud.Invalid("Hedef bu kampanyaya ait değil")
    if one(db, "SELECT id FROM tdr_survey_invitations WHERE campaign_id=? AND respondent=? AND "
               "COALESCE(target_id, 0)=?", (campaign["id"], data["respondent"], target or 0)):
        raise crud.Conflict("Bu kişi bu hedef için zaten davetli")
    if current is None and not data.get("org_unit_id"):        # PRF-AN-26: birim verilmezse kişinin tek birimi
        units = rows(db, "SELECT uu.org_unit_id FROM tdr_user_units uu JOIN users u ON u.id=uu.user_id "
                         "WHERE u.username=?", (data["respondent"],))
        if len(units) == 1:
            data["org_unit_id"] = units[0]["org_unit_id"]


def _invited(db, campaign, usernames):
    """PRF-AN-24 (K-065): davet bildirimi. Kişi başına bir ileti (birden çok hedef olsa da)."""
    from .. import notify
    users = [u for u in dict.fromkeys(usernames) if u]
    if not users:
        return 0
    closes = f" Kapanış: {str(campaign['closes_on'])[:10]}." if campaign["closes_on"] else ""
    if campaign["opens_on"] and str(campaign["opens_on"])[:10] > date.today().isoformat():
        closes = f" Yanıtlama {str(campaign['opens_on'])[:10]} tarihinde başlar." + closes
    anonymous = " Yanıtlarınız anonimdir." if campaign["anonymous"] else ""
    sent = 0
    for user in users:
        sent += notify.enqueue(
            db, "survey.invited", f"Anket davetiniz var: {campaign['name']}",
            f"'{campaign['name']}' anketine davet edildiniz.{closes}{anonymous} Anketi Anketlerim ekranından yanıtlayın.",
            users=[user], link="#/my-surveys", object_type="survey_campaigns", object_id=campaign["id"],
            dedupe=f"survey.invited:{campaign['id']}:{user}")
    return sent


TEMPLATES.before_save = _template_rules
SECTIONS.before_save = _section_rules
QUESTIONS.before_save = _question_rules
CAMPAIGNS.before_save = _campaign_rules
TARGETS.before_save = _target_rules
require_supplier(TARGETS, "Anket hedefi")                               # K-044
INVITES.before_save = _invite_rules


def structure(db, template_id, include_disabled=False):
    """Şablon yapısı. Kaldırılmış (disabled) sorular yalnızca kurucuda görünür; yanıt, sonuç ve kopyaya girmez."""
    template = crud.get(db, TEMPLATES, template_id)
    sections = rows(db, "SELECT * FROM tdr_survey_sections WHERE template_id=? ORDER BY position, id", (template_id,))
    questions = rows(db, "SELECT * FROM tdr_survey_questions WHERE template_id=?"
                         + ("" if include_disabled else " AND disabled=0") + " ORDER BY position, id", (template_id,))
    for q in questions:
        q["options"] = _json(q.pop("options_json"))
        q["show_if"] = _json(q.pop("show_if_json"))
    template["sections"], template["questions"] = sections, questions
    return template


# ------------------------------------------------------------------ şablon işlemleri

def _manage(c, res, action="write"):
    authz.require_human(c.principal)
    authz.check(c.principal, res, action)


def template_structure(c):
    authz.check(c.principal, TEMPLATES, "read")
    form = structure(c.db, c.params["id"], include_disabled=c.query.get("all") == "1")
    # PRF-AN-21: aynı kodun yayımda olan diğer sürümleri (yayımlarken "öncekini kaldır" seçeneği için)
    form["other_published"] = [r["version"] for r in rows(
        c.db, "SELECT version FROM tdr_survey_templates WHERE code=? AND status='published' AND id<>? ORDER BY version",
        (form["code"], form["id"]))]
    return form


def publish(c):
    _manage(c, TEMPLATES)
    template = crud.get(c.db, TEMPLATES, c.params["id"])
    if template["status"] != "draft":
        raise crud.Conflict("Yalnızca taslak şablon yayımlanır")
    if not one(c.db, "SELECT 1 AS x FROM tdr_survey_questions WHERE template_id=? AND disabled=0", (template["id"],)):
        raise crud.Invalid("Yayımlamak için en az bir soru ekleyin")
    _require_conditions(c.db, template["id"])
    c.db.execute("UPDATE tdr_survey_templates SET status='published', updated_at=? WHERE id=?",
                 (utcnow(), template["id"]))
    retired = []
    if c.body.get("retire_previous") is True:           # PRF-AN-21 (K-065): önceki yayımlanmış sürümler kalkar
        for old in rows(c.db, "SELECT id, version FROM tdr_survey_templates WHERE code=? AND status='published' "
                              "AND version<? ORDER BY version", (template["code"], template["version"])):
            c.db.execute("UPDATE tdr_survey_templates SET status='retired', updated_at=? WHERE id=?", (utcnow(), old["id"]))
            audit.log(c.db, c.principal, "RETIRE", TEMPLATES.name, old["id"],
                      {"from": "published", "replaced_by": template["id"], "version": template["version"]},
                      description=f"Sürüm {template['version']} yayımlanınca kullanımdan kaldırıldı")
            retired.append(old["version"])
    audit.log(c.db, c.principal, "PUBLISH", TEMPLATES.name, template["id"], {"retired_versions": retired} if retired else None)
    return {**structure(c.db, template["id"]), "retired_versions": retired}


def retire(c):
    """Kullanımdan kaldırma (PRF-AN-22) yalnızca yeni veri toplamayı durdurur: yeni kampanya açılmaz, taslak kampanya
    başlatılmaz. Açık kampanya sürer ve düzenlenebilir (ör. kapanış tarihi uzatılır); sonuçlar korunur."""
    _manage(c, TEMPLATES)
    template = crud.get(c.db, TEMPLATES, c.params["id"])
    if template["status"] == "retired":
        raise crud.Conflict("Şablon zaten kullanımdan kaldırılmış")
    counts = one(c.db, """SELECT COALESCE(SUM(CASE WHEN status='open' THEN 1 ELSE 0 END), 0) AS open,
        COALESCE(SUM(CASE WHEN status='draft' THEN 1 ELSE 0 END), 0) AS draft FROM tdr_survey_campaigns
        WHERE template_id=?""", (template["id"],))
    c.db.execute("UPDATE tdr_survey_templates SET status='retired', updated_at=? WHERE id=?",
                 (utcnow(), template["id"]))
    audit.log(c.db, c.principal, "RETIRE", TEMPLATES.name, template["id"],
              {"from": template["status"], "open_campaigns": counts["open"], "draft_campaigns": counts["draft"]})
    return {**crud.get(c.db, TEMPLATES, template["id"]), "open_campaigns": counts["open"],
            "draft_campaigns": counts["draft"]}


def copy_template(c):
    """Yeni sürüm (aynı kod) veya `as_new` ile farklı şablon (sunucuda üretilen yeni kod, sürüm 1). Bölümler, sorular
    ve koşullar kopyalanır. Kod istekten alınmaz (K-017, PRF-AN-19, K-060)."""
    _manage(c, TEMPLATES)
    if "code" in c.body:
        raise crud.Invalid("code: Şablon kodu sunucuda üretilir; farklı şablon olarak kopyalamak için as_new=true gönderin")
    source = structure(c.db, c.params["id"])
    if c.body.get("as_new") is True:
        code, version = crud.next_code(c.db, TEMPLATES), 1
    else:
        code = source["code"]
        version = one(c.db, "SELECT MAX(version) AS v FROM tdr_survey_templates WHERE code=?", (code,))["v"] + 1
    new_id = c.db.execute(
        "INSERT INTO tdr_survey_templates (code, name, purpose, description, intro, outro, status, version, "
        "parent_id, created_at) VALUES (?,?,?,?,?,?,'draft',?,?,?)",
        (code, c.body.get("name") or source["name"], source["purpose"], source["description"], source["intro"],
         source["outro"], version, source["id"], utcnow())).lastrowid
    sections = {}
    for s in source["sections"]:
        sections[s["id"]] = c.db.execute(
            "INSERT INTO tdr_survey_sections (template_id, position, title, description) VALUES (?,?,?,?)",
            (new_id, s["position"], s["title"], s["description"])).lastrowid
    for q in source["questions"]:
        c.db.execute(
            "INSERT INTO tdr_survey_questions (template_id, section_id, position, code, text, help, kind, required, "
            "weight, options_json, show_if_json, risk_category, risk_threshold) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (new_id, sections.get(q["section_id"]), q["position"], q["code"], q["text"], q["help"], q["kind"],
             q["required"], q["weight"], json.dumps(q["options"], ensure_ascii=False) if q["options"] else None,
             json.dumps(q["show_if"], ensure_ascii=False) if q["show_if"] else None, q["risk_category"],
             q["risk_threshold"]))
    audit.log(c.db, c.principal, "COPY", TEMPLATES.name, new_id, {"from": source["id"], "code": code, "version": version})
    return 201, structure(c.db, new_id)


def reorder(c):
    """Soru sırası (ve isteğe bağlı bölüm ataması) tek istekte: [{"id": 5, "section_id": 2}, ...]."""
    _manage(c, QUESTIONS)
    template = _template_draft(c.db, c.params["id"])
    items = c.body.get("questions")
    if not isinstance(items, list):
        raise crud.Invalid("questions listesi gerekli")
    before = condition_problems(c.db, template["id"])
    owned = {r["id"] for r in rows(c.db, "SELECT id FROM tdr_survey_questions WHERE template_id=? AND disabled=0",
                                   (template["id"],))}
    sections = {r["id"] for r in rows(c.db, "SELECT id FROM tdr_survey_sections WHERE template_id=?",
                                      (template["id"],))}
    for position, item in enumerate(items, start=1):
        if not isinstance(item, dict) or item.get("id") not in owned:
            raise crud.Invalid("Liste yalnızca bu şablonun sorularını içerebilir")
        section = item.get("section_id")
        if section is not None and section not in sections:
            raise crud.Invalid("Bölüm bu şablona ait değil")
        c.db.execute("UPDATE tdr_survey_questions SET position=?, section_id=? WHERE id=?",
                     (position, section, item["id"]))
    _require_conditions(c.db, template["id"], before)       # sıralama yeni koşul hatası doğurmaz (PRF-AN-20)
    audit.log(c.db, c.principal, "REORDER", TEMPLATES.name, template["id"])
    return structure(c.db, template["id"])


# ------------------------------------------------------------------ kampanya işlemleri

def campaign_context(c):
    authz.check(c.principal, CAMPAIGNS, "read")
    campaign = crud.get(c.db, CAMPAIGNS, c.params["id"])
    campaign.pop("salt", None)
    campaign["template"] = crud.get(c.db, TEMPLATES, campaign["template_id"])
    campaign["warnings"] = []
    if campaign["anonymous"] and one(c.db, "SELECT 1 FROM tdr_survey_questions WHERE template_id=? AND kind='text' "
                                           "AND disabled=0", (campaign["template_id"],)):
        campaign["warnings"].append("Şablonda serbest metin sorusu var. Anonim kampanyada metin yanıtları olduğu gibi "
                                    "gösterilir; üslup veya içerik yazanı belli edebilir.")
    if campaign["template"]["status"] == "retired":
        campaign["warnings"].append("Şablon kullanımdan kaldırıldı. " + (
            "Bu taslak kampanya başlatılamaz; Ayarlar'dan şablonun yeni sürümünü seçin." if campaign["status"] == "draft"
            else "Kampanya sürer ve düzenlenebilir; bu şablonla yeni kampanya açılamaz."))
    if campaign["status"] == "open" and campaign["closes_on"] and str(campaign["closes_on"])[:10] < date.today().isoformat():
        campaign["warnings"].append("Kapanış tarihi geçti; yanıt alınmıyor. Kampanya sabah işinde kendiliğinden kapanır; "
                                    "sürmesi gerekiyorsa Ayarlar'dan kapanış tarihini uzatın.")
    campaign["targets"] = rows(c.db, """SELECT t.*, s.code AS supplier_code, s.name AS supplier_name, s.tier,
        e.code AS engagement_code FROM tdr_survey_targets t JOIN tdr_suppliers s ON s.id=t.supplier_id
        LEFT JOIN tdr_engagements e ON e.id=t.engagement_id WHERE t.campaign_id=? ORDER BY s.name""",
                               (campaign["id"],))
    campaign["invitations"] = rows(c.db, "SELECT * FROM tdr_survey_invitations WHERE campaign_id=? "
                                         "ORDER BY respondent, id", (campaign["id"],))
    campaign["response_counts"] = one(c.db, """SELECT COUNT(*) AS started,
        COALESCE(SUM(CASE WHEN status='submitted' THEN 1 ELSE 0 END), 0) AS submitted
        FROM tdr_survey_responses WHERE campaign_id=?""", (campaign["id"],))
    return campaign


TARGET_FILTERS = ("tier", "segment", "type_id", "org_unit_id", "criticality", "due")


def _listed(value, allowed, label):
    values = value if isinstance(value, list) else [value]
    if not values or any(v not in allowed for v in values):
        raise crud.Invalid(f"{label} şunlardan biri olmalı: {', '.join(allowed)}")
    return values


def _id(value, label):
    if isinstance(value, bool) or not isinstance(value, int) and not (isinstance(value, str) and value.isdigit()):
        raise crud.Invalid(f"{label} kayıt numarası olmalı")
    return int(value)


def target_candidates(db, campaign, body):
    """PRF-AN-23 (K-065): süzgeçle hedef adayı. Süzgeçler birlikte uygulanır (VE): tedarikçi kritikliği (`tier`),
    segment, tedarikçi tipi (`type_id`), satın alan / kullanan birim (`org_unit_id`: angajmanın birimi veya angajmanı
    kullanan birim), angajman kritikliği (`criticality`) ve `due: true` (takvimde anket vadesi geçmiş veya yaklaşan).
    Tedarikçi anketinde birim ve angajman kritikliği, tedarikçinin bitmemiş bir angajmanında aranır."""
    enums = RESOURCES["suppliers"].enums
    where, params = [], []
    if body.get("tier"):
        tiers = _listed(body["tier"], enums["tier"], "tier")
        where.append(f"s.tier IN ({','.join('?' * len(tiers))})")
        params += tiers
    if body.get("segment"):
        segments = _listed(body["segment"], enums["segment"], "segment")
        where.append(f"s.segment IN ({','.join('?' * len(segments))})")
        params += segments
    if body.get("type_id"):
        where.append("s.id IN (SELECT supplier_id FROM tdr_supplier_type_map WHERE type_id=?)")
        params.append(_id(body["type_id"], "type_id"))
    engagement_where, engagement_params = [], []
    if body.get("org_unit_id"):
        engagement_where.append("(e.org_unit_id=? OR e.id IN (SELECT engagement_id FROM tdr_engagement_users "
                                "WHERE org_unit_id=?))")
        engagement_params += [_id(body["org_unit_id"], "org_unit_id")] * 2
    if body.get("criticality"):
        levels = _listed(body["criticality"], RESOURCES["engagements"].enums["criticality"], "criticality")
        engagement_where.append(f"e.criticality IN ({','.join('?' * len(levels))})")
        engagement_params += levels
    if body.get("due"):
        from .dashboard import cadence_items
        warn = int(policy(db, "schedule.warning_days", 30))
        due = sorted({i["supplier_id"] for i in cadence_items(db, ("survey",), warn) if i["state"] != "ok"}) or [0]
        where.append(f"s.id IN ({','.join('?' * len(due))})")
        params += due
    if campaign["subject"] == "engagement":
        sql = ("SELECT e.id, e.code, s.name, s.tier FROM tdr_engagements e JOIN tdr_suppliers s ON s.id=e.supplier_id "
               "WHERE e.status='active' AND s.status='active' AND " + " AND ".join(where + engagement_where or ["1=1"])
               + " ORDER BY s.name, e.code")
        return rows(db, sql, params + engagement_params)
    if engagement_where:
        where.append("EXISTS (SELECT 1 FROM tdr_engagements e WHERE e.supplier_id=s.id AND e.status<>'ended' AND "
                     + " AND ".join(engagement_where) + ")")
        params += engagement_params
    sql = (f"SELECT s.id, s.code, s.name, s.tier FROM tdr_suppliers s WHERE s.status='active' AND {supplier_only('s')} AND "
           + " AND ".join(where or ["1=1"]) + " ORDER BY s.name")
    return rows(db, sql, params)


def add_targets(c):
    """Toplu hedef: {"supplier_ids": [...]} veya {"engagement_ids": [...]} ve/veya süzgeç (`TARGET_FILTERS`).
    `preview: true` eklemeden eşleşenleri döner."""
    _manage(c, TARGETS)
    campaign = crud.get(c.db, CAMPAIGNS, c.params["id"])
    if campaign["subject"] == "none":
        raise crud.Invalid("Bağımsız ankette değerlendirilen tedarikçi olmaz")
    filtered = any(c.body.get(k) for k in TARGET_FILTERS)
    found = target_candidates(c.db, campaign, c.body) if filtered else []
    if c.body.get("preview"):
        return {"matched": len(found), "items": found[:200]}
    if campaign["subject"] == "engagement":
        ids = list(c.body.get("engagement_ids") or []) + [r["id"] for r in found]
        items = [{"engagement_id": i, "supplier_id": crud.get(c.db, RESOURCES["engagements"], i)["supplier_id"]}
                 for i in dict.fromkeys(ids)]
    else:
        ids = list(c.body.get("supplier_ids") or []) + [r["id"] for r in found]
        items = [{"supplier_id": i} for i in dict.fromkeys(ids)]
    if not items and not filtered:
        raise crud.Invalid("Hedef seçin: tedarikçi / angajman listesi veya süzgeç (kritiklik, segment, tip, birim, vade)")
    added, skipped = [], 0
    for item in items:
        try:
            with c.db.savepoint():
                added.append(crud.insert(c.db, TARGETS, {"campaign_id": campaign["id"], **item}, c.principal))
        except crud.Conflict:
            skipped += 1
    audit.log(c.db, c.principal, "TARGETS", CAMPAIGNS.name, campaign["id"], {"added": len(added), "skipped": skipped})
    return {"added": len(added), "skipped": skipped}


def owner_pairs(db, campaign, target_ids):
    """PRF-AN-28 (K-077): anketi tedarikçinin şirket içindeki sahibi ve paydaşları yanıtlar. Hedef başına davetliler:
    firmanın sahibi (`suppliers.owner`) ve süren angajmanlarının iş sahipleri (angajman anketinde yalnızca o angajmanın).
    Dönüş: ([(kişi, hedef, birim)], [eşleşmeyen değer açıklaması], [sahibi ve paydaşı olmayan hedef adı])."""
    pairs, unmatched, empty = [], [], []
    for t in rows(db, f"""SELECT t.id, t.supplier_id, t.engagement_id, s.name, s.owner FROM tdr_survey_targets t
            JOIN tdr_suppliers s ON s.id=t.supplier_id WHERE t.campaign_id=? AND t.id IN ({",".join("?" * len(target_ids))})
            ORDER BY s.name, t.id""", (campaign["id"], *target_ids)):
        engagements = rows(db, "SELECT business_owner, org_unit_id FROM tdr_engagements WHERE id=? ORDER BY id",
                           (t["engagement_id"],)) if t["engagement_id"] else rows(
            db, "SELECT business_owner, org_unit_id FROM tdr_engagements WHERE supplier_id=? AND status IN "
                "('planned','active','ending') ORDER BY id", (t["supplier_id"],))
        people_here = {}
        for value, unit in [(t["owner"], None)] + [(e["business_owner"], e["org_unit_id"]) for e in engagements]:
            if not value:
                continue
            username, problem = people.lookup(db, value)
            if not username:
                unmatched.append(f"{t['name']}: {problem}")
            elif people_here.get(username) is None:        # angajman birimi varsa birim kırılımı ona göre
                people_here[username] = unit
        if not people_here:
            empty.append(t["name"])
        pairs += [(u, t["id"], unit) for u, unit in people_here.items()]
    return pairs, list(dict.fromkeys(unmatched)), empty


def invite(c):
    """Toplu davet: {"respondents": ["ayse", ...] | "owners", "target_ids": [..] | "all", "org_unit_id": ...}.
    PRF-AN-26 (K-065): davetli etkin bir platform kullanıcısı olmalı (görünen ad kullanıcı adına çevrilir); biri bile
    eşleşmezse hiçbir davet eklenmez. Birim verilmezse kişinin tek birimi yazılır (birim kırılımı için).
    "owners" (PRF-AN-28, K-077): her hedefe kendi sahibi ve paydaşları davet edilir; eşleşmeyen kişi ve sahipsiz hedef
    raporlanır, diğer davetler eklenir.
    PRF-AN-24: açık kampanyaya yeni eklenen davetliye `survey.invited` bildirimi gider."""
    _manage(c, INVITES)
    campaign = crud.get(c.db, CAMPAIGNS, c.params["id"])
    given = c.body.get("respondents")
    if given == "owners":
        return _invite_owners(c, campaign)
    if not isinstance(given, list) or not given or any(not isinstance(p, str) or not p.strip() for p in given):
        raise crud.Invalid("respondents kullanıcı adları listesi olmalı")
    names, problems = [], []
    for value in dict.fromkeys(p.strip() for p in given):
        try:
            names.append(people.require(c.db, value, "Davetli", c.principal))
        except crud.Invalid:
            problems.append(people.lookup(c.db, value)[1])
    if problems:
        raise crud.Invalid("respondents: Davet edilemeyen kişiler: " + "; ".join(problems[:10]) + ". Etkin platform "
                           "kullanıcılarını seçin; hiçbir davet eklenmedi.")
    targets = [None]
    if campaign["subject"] != "none":
        chosen = c.body.get("target_ids", "all")
        all_targets = [r["id"] for r in rows(c.db, "SELECT id FROM tdr_survey_targets WHERE campaign_id=?",
                                             (campaign["id"],))]
        targets = all_targets if chosen == "all" else chosen
        if not targets:
            raise crud.Invalid("Önce değerlendirilecek tedarikçileri ekleyin")
    created, skipped, fresh = 0, 0, []
    for person in dict.fromkeys(names):
        for target in targets:
            try:
                with c.db.savepoint():
                    crud.insert(c.db, INVITES, {"campaign_id": campaign["id"], "respondent": person,
                                                "target_id": target, "org_unit_id": c.body.get("org_unit_id")},
                                c.principal)
                    created += 1
                    fresh.append(person)
            except crud.Conflict:
                skipped += 1
    audit.log(c.db, c.principal, "INVITE", CAMPAIGNS.name, campaign["id"], {"created": created, "skipped": skipped})
    if campaign["status"] == "open":
        _invited(c.db, campaign, fresh)
    return {"created": created, "skipped": skipped}


def _invite_owners(c, campaign):
    if campaign["subject"] == "none":
        raise crud.Invalid("Bağımsız ankette tedarikçi olmadığı için sahip ve paydaş daveti yapılamaz; kişileri seçin")
    all_targets = [r["id"] for r in rows(c.db, "SELECT id FROM tdr_survey_targets WHERE campaign_id=?", (campaign["id"],))]
    chosen = c.body.get("target_ids", "all")
    targets = all_targets if chosen == "all" else [t for t in chosen if t in all_targets] if isinstance(chosen, list) else []
    if not targets:
        raise crud.Invalid("Önce değerlendirilecek tedarikçileri ekleyin")
    pairs, unmatched, empty = owner_pairs(c.db, campaign, targets)
    created, skipped, fresh = 0, 0, []
    for person, target, unit in pairs:
        try:
            with c.db.savepoint():
                crud.insert(c.db, INVITES, {"campaign_id": campaign["id"], "respondent": person, "target_id": target,
                                            "org_unit_id": unit}, c.principal)
                created += 1
                fresh.append(person)
        except crud.Conflict:
            skipped += 1
    audit.log(c.db, c.principal, "INVITE", CAMPAIGNS.name, campaign["id"],
              {"mode": "owners", "created": created, "skipped": skipped, "unmatched": unmatched[:20],
               "without_owner": empty[:20]})
    if campaign["status"] == "open":
        _invited(c.db, campaign, fresh)
    return {"created": created, "skipped": skipped, "unmatched": unmatched, "without_owner": empty}


def open_campaign(c):
    _manage(c, CAMPAIGNS)
    campaign = crud.get(c.db, CAMPAIGNS, c.params["id"])
    if campaign["status"] != "draft":
        raise crud.Conflict(f"Kampanya '{campaign['status']}' durumunda; açılamaz")
    template = crud.get(c.db, TEMPLATES, campaign["template_id"])
    if template["status"] == "retired":
        raise crud.Conflict("Şablon kullanımdan kaldırılmış; taslak kampanya başlatılamaz. Kampanyada şablonun yeni "
                            "sürümünü seçin")
    if template["status"] == "draft":           # açılış şablonu dondurur
        if not one(c.db, "SELECT 1 AS x FROM tdr_survey_questions WHERE template_id=? AND disabled=0",
                   (template["id"],)):
            raise crud.Invalid("Şablonda soru yok")
        _require_conditions(c.db, template["id"])
        c.db.execute("UPDATE tdr_survey_templates SET status='published', updated_at=? WHERE id=?",
                     (utcnow(), template["id"]))
    if campaign["subject"] != "none" and not one(c.db, "SELECT 1 AS x FROM tdr_survey_targets WHERE campaign_id=?",
                                                 (campaign["id"],)):
        raise crud.Invalid("Değerlendirilecek en az bir tedarikçi ekleyin")
    if campaign["audience"] == "invited" and not one(
            c.db, "SELECT 1 AS x FROM tdr_survey_invitations WHERE campaign_id=?", (campaign["id"],)):
        raise crud.Invalid("Davetli katılımda en az bir kişiyi davet edin")
    c.db.execute("UPDATE tdr_survey_campaigns SET status='open', opened_at=? WHERE id=?", (utcnow(), campaign["id"]))
    audit.log(c.db, c.principal, "OPEN", CAMPAIGNS.name, campaign["id"])
    invited = [r["respondent"] for r in rows(c.db, "SELECT DISTINCT respondent FROM tdr_survey_invitations "
                                                   "WHERE campaign_id=? AND status='pending' ORDER BY respondent",
                                             (campaign["id"],))]
    _invited(c.db, campaign, invited)                   # PRF-AN-24 (K-065)
    return {"id": campaign["id"], "status": "open", "notified": len(invited)}


def close_campaign(c):
    _manage(c, CAMPAIGNS)
    campaign = crud.get(c.db, CAMPAIGNS, c.params["id"])
    if campaign["status"] != "open":
        raise crud.Conflict("Yalnızca açık kampanya kapatılır")
    c.db.execute("UPDATE tdr_survey_campaigns SET status='closed', closed_at=? WHERE id=?",
                 (utcnow(), campaign["id"]))
    audit.log(c.db, c.principal, "CLOSE", CAMPAIGNS.name, campaign["id"])
    return {"id": campaign["id"], "status": "closed"}


# ------------------------------------------------------------------ yanıtlama

def _key(campaign, username, target_id):
    return hashlib.sha256(f"{campaign['salt']}:{username}:{target_id or 0}".encode()).hexdigest()


def _stamp(campaign):
    """Anonim kampanyada yanıt ve davet zamanı güne yuvarlanır: iz kaydındaki gönderim anıyla saniye düzeyinde
    eşleşmez (analiz PRF-AN-30)."""
    now = utcnow()
    return now[:10] + "T00:00:00+00:00" if campaign["anonymous"] else now


def _is_open(campaign):
    today = date.today().isoformat()
    return (campaign["status"] == "open" and (not campaign["opens_on"] or campaign["opens_on"] <= today)
            and (not campaign["closes_on"] or campaign["closes_on"] >= today))


def _respondent(c):
    if c.principal.auth_type == "api_key":
        raise crud.Forbidden("Anketleri kullanıcılar yanıtlar")
    return c.principal.username


def my_surveys(c):
    """Kişinin yanıtlayabileceği ve yanıtladığı anketler (davetler ve herkese açık kampanyalar)."""
    username = _respondent(c)
    found = []
    campaigns = rows(c.db, "SELECT * FROM tdr_survey_campaigns WHERE status IN ('open','closed') ORDER BY id DESC")
    for campaign in campaigns:
        if campaign["audience"] == "invited":
            invites = rows(c.db, "SELECT * FROM tdr_survey_invitations WHERE campaign_id=? AND respondent=?",
                           (campaign["id"], username))
            slots = [(i["target_id"], i) for i in invites]
        else:
            targets = rows(c.db, "SELECT id FROM tdr_survey_targets WHERE campaign_id=?", (campaign["id"],))
            slots = [(t["id"], None) for t in targets] if campaign["subject"] != "none" else [(None, None)]
        for target_id, invitation in slots:
            response = one(c.db, "SELECT id, status, submitted_at FROM tdr_survey_responses WHERE campaign_id=? "
                                 "AND respondent_key=?", (campaign["id"], _key(campaign, username, target_id)))
            if campaign["status"] == "closed" and not response:
                continue
            target = one(c.db, """SELECT t.id, s.name AS supplier_name, e.code AS engagement_code
                FROM tdr_survey_targets t JOIN tdr_suppliers s ON s.id=t.supplier_id
                LEFT JOIN tdr_engagements e ON e.id=t.engagement_id WHERE t.id=?""", (target_id,)) if target_id else None
            found.append({"campaign_id": campaign["id"], "campaign": campaign["name"], "code": campaign["code"],
                          "anonymous": bool(campaign["anonymous"]), "closes_on": campaign["closes_on"],
                          "open": _is_open(campaign), "target": target, "invitation_id": invitation and invitation["id"],
                          "response_id": response and response["id"],
                          "state": "submitted" if response and response["status"] == "submitted"
                          else "draft" if response else "new"})
    return found


def start_response(c):
    """Kişi için yanıt açar veya taslağını döner. Anonim kampanyada yanıt kişiyle eşleşmez."""
    username = _respondent(c)
    campaign = crud.get(c.db, CAMPAIGNS, c.params["id"])
    if not _is_open(campaign):
        raise crud.Conflict("Anket şu anda yanıtlamaya açık değil")
    target_id = c.body.get("target_id")
    if campaign["subject"] == "none":
        target_id = None
    elif not target_id or crud.get(c.db, TARGETS, target_id)["campaign_id"] != campaign["id"]:
        raise crud.Invalid("Değerlendirilecek tedarikçiyi seçin (target_id)")
    invitation = None
    if campaign["audience"] == "invited":
        invitation = one(c.db, "SELECT * FROM tdr_survey_invitations WHERE campaign_id=? AND respondent=? "
                               "AND COALESCE(target_id, 0)=?", (campaign["id"], username, target_id or 0))
        if not invitation:
            raise crud.Forbidden("Bu ankete davetli değilsiniz")
    key = _key(campaign, username, target_id)
    c.db.lock("survey:" + key)
    existing = one(c.db, "SELECT * FROM tdr_survey_responses WHERE campaign_id=? AND respondent_key=?",
                   (campaign["id"], key))
    if existing:
        return {"response_id": existing["id"], "status": existing["status"]}
    anonymous = bool(campaign["anonymous"])
    response_id = c.db.execute(
        "INSERT INTO tdr_survey_responses (campaign_id, target_id, invitation_id, respondent, respondent_key, status, "
        "started_at) VALUES (?,?,?,?,?,'draft',?)",
        (campaign["id"], target_id, None if anonymous or not invitation else invitation["id"],
         None if anonymous else username, key, _stamp(campaign))).lastrowid
    _trail(c, campaign, "START", {"response_id": response_id, "target_id": target_id})
    return 201, {"response_id": response_id, "status": "draft"}


def _trail(c, campaign, method, details):
    """PRF-AN-35 (K-065): yanıt başlatma ve taslak kaydı denetim izine yazılır. Anonim kampanyada iz kişi, yanıt ve
    hedef bilgisi taşımaz; yalnızca kampanya düzeyinde "anonim yanıtlayan" kaydıdır."""
    if campaign["anonymous"]:
        actor = Principal("anonim", "VIEWER", c.principal.auth_type, "Anonim yanıtlayan")
        audit.log(c.db, actor, method, CAMPAIGNS.name, campaign["id"],
                  {"anonymous": True, **({"answered": details["answered"]} if "answered" in details else {})})
    else:
        audit.log(c.db, c.principal, method, CAMPAIGNS.name, campaign["id"], details)


def _own_response(c):
    username = _respondent(c)
    response = one(c.db, "SELECT * FROM tdr_survey_responses WHERE id=?", (c.params["id"],))
    if not response:
        raise crud.NotFound("Yanıt bulunamadı")
    campaign = crud.get(c.db, CAMPAIGNS, response["campaign_id"])
    if response["respondent_key"] != _key(campaign, username, response["target_id"]):
        raise crud.Forbidden("Bu yanıt size ait değil")
    return response, campaign


def visible(question, values):
    rule = question.get("show_if")
    if not rule:
        return True
    value = values.get(rule["question"])
    if value is None:
        return False
    if "equals" in rule:
        return value == rule["equals"] or (isinstance(value, list) and rule["equals"] in value)
    if "in" in rule:
        return value in rule["in"] or (isinstance(value, list) and bool(set(value) & set(rule["in"])))
    if not isinstance(value, (int, float)):
        return False
    return ("min" not in rule or value >= rule["min"]) and ("max" not in rule or value <= rule["max"])


def response_form(c):
    response, campaign = _own_response(c)
    form = structure(c.db, campaign["template_id"])
    answers = rows(c.db, "SELECT * FROM tdr_survey_answers WHERE response_id=?", (response["id"],))
    form["answers"] = {a["question_id"]: _stored_value(a) for a in answers}
    form["response"] = {k: response[k] for k in ("id", "status", "started_at", "submitted_at", "score", "target_id")}
    form["campaign"] = {k: campaign[k] for k in ("id", "code", "name", "description", "anonymous", "closes_on",
                                                  "subject")}
    form["target"] = one(c.db, """SELECT t.id, s.name AS supplier_name, s.code AS supplier_code,
        e.code AS engagement_code FROM tdr_survey_targets t JOIN tdr_suppliers s ON s.id=t.supplier_id
        LEFT JOIN tdr_engagements e ON e.id=t.engagement_id WHERE t.id=?""", (response["target_id"],)) \
        if response["target_id"] else None
    return form


def _stored_value(answer):
    if answer["values_json"]:
        return json.loads(answer["values_json"])
    if answer["value_number"] is not None:
        number = answer["value_number"]
        return int(number) if float(number).is_integer() else number
    return answer["value_text"]


def check_value(question, value):
    """Yanıtı soru türüne göre denetler; (metin, sayı, liste, puan) döner."""
    kind, options = question["kind"], question.get("options") or []
    scores = {o["value"]: o.get("score") for o in options}
    if kind in ("scale_1_5", "nps_0_10"):
        low, high = (1, 5) if kind == "scale_1_5" else (0, 10)
        if isinstance(value, bool) or type(value) is not int or not low <= value <= high:
            raise crud.Invalid(f"'{question['text']}': {low}–{high} arasında bir değer seçin")
        return None, value, None, (value - 1) * 25 if kind == "scale_1_5" else value * 10
    if kind in ("yes_no", "single_choice"):
        if value not in scores:
            raise crud.Invalid(f"'{question['text']}': seçeneklerden birini seçin")
        return value, None, None, scores[value]
    if kind == "multi_choice":
        if not isinstance(value, list) or not value or any(v not in scores for v in value) or len(set(value)) != len(value):
            raise crud.Invalid(f"'{question['text']}': seçeneklerden en az birini seçin")
        points = [scores[v] for v in value if scores[v] is not None]
        return None, None, value, (sum(points) / len(points)) if points else None
    if kind == "number":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise crud.Invalid(f"'{question['text']}': sayı girin")
        return None, value, None, None
    if kind == "date":
        try:
            if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
                raise ValueError
        except ValueError:
            raise crud.Invalid(f"'{question['text']}': tarih YYYY-AA-GG olmalı") from None
        return value, None, None, None
    if not isinstance(value, str) or len(value) > TEXT_LIMIT:
        raise crud.Invalid(f"'{question['text']}': en fazla {TEXT_LIMIT} karakter")
    return value, None, None, None


def save_answers(c):
    """Taslağı kaydeder; `submit: true` ile gönderir. Gönderilen yanıt değiştirilemez."""
    response, campaign = _own_response(c)
    if response["status"] == "submitted":
        raise crud.Conflict("Gönderilmiş yanıt değiştirilemez")
    if not _is_open(campaign):
        raise crud.Conflict("Anket yanıtlamaya kapandı")
    form = structure(c.db, campaign["template_id"])
    by_id = {q["id"]: q for q in form["questions"]}
    items = c.body.get("answers", [])
    if not isinstance(items, list):
        raise crud.Invalid("answers liste olmalı")
    for item in items:
        if not isinstance(item, dict) or item.get("question_id") not in by_id:
            raise crud.Invalid("Yanıt bu ankete ait olmayan bir soruya işaret ediyor")
        question, value = by_id[item["question_id"]], item.get("value")
        if value in (None, "", []):
            c.db.execute("DELETE FROM tdr_survey_answers WHERE response_id=? AND question_id=?",
                         (response["id"], question["id"]))
            continue
        text, number, values, score = check_value(question, value)
        c.db.execute("""INSERT INTO tdr_survey_answers (response_id, question_id, value_text, value_number, values_json,
            score) VALUES (?,?,?,?,?,?) ON CONFLICT(response_id, question_id) DO UPDATE SET
            value_text=excluded.value_text, value_number=excluded.value_number, values_json=excluded.values_json,
            score=excluded.score""", (response["id"], question["id"], text, number,
                                      json.dumps(values, ensure_ascii=False) if values is not None else None, score))
    saved = {a["question_id"]: a for a in rows(c.db, "SELECT * FROM tdr_survey_answers WHERE response_id=?",
                                                (response["id"],))}
    values = {by_id[q]["code"]: _stored_value(a) for q, a in saved.items()}
    shown = [q for q in form["questions"] if visible(q, values)]
    missing = [q for q in shown if q["required"] and q["id"] not in saved]
    result = {"response_id": response["id"], "status": "draft", "answered": len(saved),
              "required_missing": [q["id"] for q in missing], "visible": [q["id"] for q in shown]}
    if not c.body.get("submit"):
        _trail(c, campaign, "DRAFT", {"response_id": response["id"], "answered": len(saved)})
        return result
    if missing:
        raise crud.Invalid("Zorunlu soruları yanıtlayın: " + "; ".join(q["text"] for q in missing[:5]))
    hidden = [q["id"] for q in form["questions"] if q not in shown and q["id"] in saved]
    for question_id in hidden:             # koşulu sağlanmayan sorunun yanıtı tutulmaz
        c.db.execute("DELETE FROM tdr_survey_answers WHERE response_id=? AND question_id=?",
                     (response["id"], question_id))
    weighted = [(by_id[q]["weight"], a["score"]) for q, a in saved.items()
                if q not in hidden and a["score"] is not None and by_id[q]["weight"]]
    total_weight = sum(w for w, _ in weighted)
    score = round(sum(w * s for w, s in weighted) / total_weight, 1) if total_weight else None
    now = _stamp(campaign)
    c.db.execute("UPDATE tdr_survey_responses SET status='submitted', score=?, submitted_at=? WHERE id=?",
                 (score, now, response["id"]))
    if campaign["audience"] == "invited":
        c.db.execute("UPDATE tdr_survey_invitations SET status='answered', answered_at=? WHERE campaign_id=? AND "
                     "respondent=? AND COALESCE(target_id, 0)=?",
                     (now, campaign["id"], c.principal.username, response["target_id"] or 0))
    # K-074: anonim kampanyada gönderim izi de kişi taşımaz (PRF-AN-35 başlatma ve taslak iziyle aynı kural); kimin
    # yanıtladığı yalnızca hatırlatma için davet durumunda kalır, yanıtla eşlenmez
    _trail(c, campaign, "ANSWER", {"anonymous": bool(campaign["anonymous"])})
    return {**result, "status": "submitted", "score": score, "required_missing": []}


# ------------------------------------------------------------------ sonuçlar

def _can_see_results(c, campaign):
    if c.principal.role == "MACHINE":
        raise crud.Forbidden("MCP anahtarı anket sonuçlarını okuyamaz")
    if not (c.principal.can("manage") or c.principal.role == "AUDITOR" or campaign["owner"] == c.principal.username):
        raise crud.Forbidden("Anket sonuçlarını görme yetkiniz yok")


def _question_stats(question, answers, anonymous):
    kind = question["kind"]
    values = [_stored_value(a) for a in answers]
    scores = [a["score"] for a in answers if a["score"] is not None]
    stat = {"id": question["id"], "code": question["code"], "text": question["text"], "kind": kind,
            "section_id": question["section_id"], "responses": len(answers),
            "average_score": round(sum(scores) / len(scores), 1) if scores else None,
            "risk_category": question["risk_category"], "risk_threshold": question["risk_threshold"]}
    if kind in ("scale_1_5", "nps_0_10", "number"):
        numbers = [v for v in values if isinstance(v, (int, float))]
        stat["average"] = round(sum(numbers) / len(numbers), 2) if numbers else None
        if kind != "number":
            low, high = (1, 5) if kind == "scale_1_5" else (0, 10)
            stat["distribution"] = [{"value": v, "count": numbers.count(v)} for v in range(low, high + 1)]
        else:
            stat["min"], stat["max"] = (min(numbers), max(numbers)) if numbers else (None, None)
    if kind == "nps_0_10" and values:
        promoters = sum(1 for v in values if v >= 9)
        detractors = sum(1 for v in values if v <= 6)
        stat["nps"] = {"promoters": promoters, "passives": len(values) - promoters - detractors,
                       "detractors": detractors, "score": round(100 * (promoters - detractors) / len(values))}
    if kind in ("yes_no", "single_choice", "multi_choice"):
        flat = [v for value in values for v in (value if isinstance(value, list) else [value])]
        stat["distribution"] = [{"value": o["value"], "label": o["label"], "count": flat.count(o["value"])}
                                for o in question.get("options") or []]
    if kind in ("text", "date"):
        stat["answers"] = [v for v in values if v][:200]
    return stat


def results(c):
    campaign = crud.get(c.db, CAMPAIGNS, c.params["id"])
    _can_see_results(c, campaign)
    form = structure(c.db, campaign["template_id"])
    submitted = rows(c.db, "SELECT * FROM tdr_survey_responses WHERE campaign_id=? AND status='submitted'",
                     (campaign["id"],))
    invited = one(c.db, """SELECT COUNT(*) AS total, COALESCE(SUM(CASE WHEN status='answered' THEN 1 ELSE 0 END),0)
        AS answered FROM tdr_survey_invitations WHERE campaign_id=?""", (campaign["id"],))
    base = {"campaign": {k: v for k, v in campaign.items() if k != "salt"},
            "template": {k: form[k] for k in ("id", "code", "name", "purpose", "version")},
            "invited": invited["total"], "submitted": len(submitted),
            "response_rate": round(100 * invited["answered"] / invited["total"], 1) if invited["total"] else None}
    if campaign["anonymous"] and len(submitted) < campaign["min_responses"]:
        return {**base, "hidden": True,
                "message": f"Anonimliği korumak için en az {campaign['min_responses']} yanıt gerekli"}
    ids = [r["id"] for r in submitted]
    answers = rows(c.db, "SELECT a.*, r.target_id FROM tdr_survey_answers a JOIN tdr_survey_responses r "
                         "ON r.id=a.response_id WHERE r.campaign_id=? AND r.status='submitted'", (campaign["id"],))
    scores = [r["score"] for r in submitted if r["score"] is not None]
    least = campaign["min_responses"] if campaign["anonymous"] else 0
    questions = []
    for q in form["questions"]:
        own = [a for a in answers if a["question_id"] == q["id"]]
        if len(own) < least:             # koşullu soru az kişiye görünür: eşik soru düzeyinde de uygulanır (PRF-AN-29)
            questions.append({"id": q["id"], "code": q["code"], "text": q["text"], "kind": q["kind"],
                              "section_id": q["section_id"], "responses": len(own), "average_score": None,
                              "risk_category": q["risk_category"], "risk_threshold": q["risk_threshold"], "hidden": True})
        else:
            questions.append(_question_stats(q, own, campaign["anonymous"]))
    sections = []
    for section in form["sections"]:
        own = [q["average_score"] for q in questions if q["section_id"] == section["id"] and q["average_score"] is not None]
        sections.append({"id": section["id"], "title": section["title"],
                         "average_score": round(sum(own) / len(own), 1) if own else None})
    signal_min = max(least, int(policy(c.db, "survey.signal_min_responses", 3) or 1))
    targets, signals, short = [], [], 0
    for target in rows(c.db, """SELECT t.id, t.supplier_id, t.engagement_id, s.name AS supplier_name, s.code AS
            supplier_code, s.tier, e.code AS engagement_code FROM tdr_survey_targets t JOIN tdr_suppliers s
            ON s.id=t.supplier_id LEFT JOIN tdr_engagements e ON e.id=t.engagement_id WHERE t.campaign_id=?
            ORDER BY s.name""", (campaign["id"],)):
        own = [r for r in submitted if r["target_id"] == target["id"]]
        own_scores = [r["score"] for r in own if r["score"] is not None]
        target.update({"responses": len(own),
                       "average_score": round(sum(own_scores) / len(own_scores), 1) if own_scores else None})
        targets.append(target)
        if len(own) < least:             # az yanıtlı hedefin puanı ve sinyali gizli: davet listesiyle kişiye bağlanır
            target.update(average_score=None, hidden=bool(own))
            continue
        if len(own) < signal_min:        # PRF-AN-37: tek tük yanıt risk sinyali üretmez
            short += bool(own)
            continue
        for q in form["questions"]:
            if q["risk_category"] is None or q["risk_threshold"] is None:
                continue
            points = [a["score"] for a in answers if a["question_id"] == q["id"] and a["target_id"] == target["id"]
                      and a["score"] is not None]
            if points and sum(points) / len(points) < q["risk_threshold"]:
                ref = signal_ref(campaign, q["code"], target)
                signal = {"target_id": target["id"], "supplier_id": target["supplier_id"],
                          "engagement_id": target["engagement_id"], "supplier_name": target["supplier_name"],
                          "engagement_code": target["engagement_code"], "question_id": q["id"],
                          "question": q["text"], "category": q["risk_category"],
                          "average_score": round(sum(points) / len(points), 1), "threshold": q["risk_threshold"],
                          "responses": len(points), "origin_ref": ref, "risk": None, "open_risks": []}
                if c.app.enabled("risks"):
                    signal["risk"], signal["open_risks"] = _signal_risks(c.db, signal, c.principal)
                signals.append(signal)
    if campaign["subject"] == "none" and not c.app.enabled("risks"):
        signals = []
    average = round(sum(scores) / len(scores), 1) if scores else None
    previous = _previous(c.db, campaign, targets, average)
    return {**base, "hidden": False, "average_score": average,
            "questions": questions, "sections": sections, "targets": targets, "risk_signals": signals,
            "signal_min_responses": signal_min, "signal_short_targets": short, "interim": campaign["status"] == "open",
            "previous": previous, "units": _units(c.db, campaign),
            "response_ids": ids if not campaign["anonymous"] else None}


def signal_ref(campaign, question_code, target):
    """Sinyal başvurusu: kampanya, soru, tedarikçi; angajman konulu kampanyada angajman da (PRF-AN-32, K-065). Aynı
    tedarikçinin iki angajmanı ayrı sinyal ve ayrı risk üretir. Tedarikçi kampanyasının başvurusu değişmedi."""
    ref = f"survey:{campaign['code']}:{question_code}:{target['supplier_id']}"
    return ref + f":e{target['engagement_id']}" if target.get("engagement_id") else ref


def _signal_risks(db, signal, principal=None):
    """(sinyalin riski, bağlanabilecek açık riskler). Sinyalin riski: sinyalden açılan risk ya da sinyalin kanıt olarak
    bağlandığı risk (`risk_signal_links`). Öneri: aynı tedarikçi ve kategorideki açık riskler; angajman sinyalinde
    aynı angajmanın veya angajmansız riskler (PRF-AN-32, K-065)."""
    from .risks import origin_risk
    keys = ("id", "code", "status", "owner", "title")
    found = origin_risk(db, signal["origin_ref"])
    if found and found["status"] != "closed":
        return {k: found[k] for k in keys}, []
    linked = one(db, """SELECT r.id, r.code, r.status, r.owner, r.title FROM tdr_risk_signal_links l
        JOIN tdr_supplier_risks r ON r.id=l.risk_id WHERE l.origin_ref=? ORDER BY l.id DESC LIMIT 1""",
                 (signal["origin_ref"],))
    if linked and linked["status"] != "closed":
        return {**linked, "linked": True}, []
    current = {k: found[k] for k in keys} if found else {**linked, "linked": True} if linked else None
    engagement = " AND (engagement_id IS NULL OR engagement_id=?)" if signal["engagement_id"] else ""
    from .risks import visible_sql                  # RSK-AN-56 (K-075): gizli müşteri riski aday listesinde yok
    vis, vp = visible_sql(db, principal, "id")
    candidates = rows(db, "SELECT id, code, title, status, owner FROM tdr_supplier_risks WHERE supplier_id=? AND "
                          "category=? AND status<>'closed'" + engagement + vis + " ORDER BY id DESC LIMIT 10",
                      (signal["supplier_id"], signal["category"])
                      + ((signal["engagement_id"],) if signal["engagement_id"] else ()) + tuple(vp))
    return current, candidates


def _visible_scores(db, campaign):
    """Kampanyanın (genel ortalama, {(tedarikçi, angajman): ortalama}) puanları; anonim kampanyada eşiğin altında kalan
    puan gizlidir (None / yok)."""
    least = max(campaign["min_responses"] if campaign["anonymous"] else 0, 1)
    total = one(db, "SELECT COUNT(*) AS n, AVG(score) AS s FROM tdr_survey_responses WHERE campaign_id=? "
                    "AND status='submitted'", (campaign["id"],))
    overall = round(float(total["s"]), 1) if total["s"] is not None and total["n"] >= least else None
    by_target = {}
    for r in rows(db, """SELECT t.supplier_id, t.engagement_id, COUNT(r.id) AS n, AVG(r.score) AS s
            FROM tdr_survey_targets t JOIN tdr_survey_responses r ON r.target_id=t.id AND r.status='submitted'
            WHERE t.campaign_id=? GROUP BY t.supplier_id, t.engagement_id""", (campaign["id"],)):
        if r["s"] is not None and r["n"] >= least:
            by_target[(r["supplier_id"], r["engagement_id"])] = round(float(r["s"]), 1)
    return overall, by_target


def previous_campaign(db, campaign):
    """Aynı şablon kodunun (sürümden bağımsız) aynı konudaki bir önceki açılmış kampanyası (PRF-AN-36)."""
    return one(db, """SELECT k.* FROM tdr_survey_campaigns k JOIN tdr_survey_templates t ON t.id=k.template_id
        WHERE t.code=(SELECT code FROM tdr_survey_templates WHERE id=?) AND k.subject=? AND k.id<?
        AND k.status IN ('open','closed') ORDER BY k.id DESC LIMIT 1""",
               (campaign["template_id"], campaign["subject"], campaign["id"]))


def _previous(db, campaign, targets, average):
    """Eğilim (PRF-AN-36, K-065): önceki kampanyanın genel ve hedef bazında puanı ile değişim."""
    previous = previous_campaign(db, campaign)
    if not previous:
        return None
    overall, by_target = _visible_scores(db, previous)
    for target in targets:
        before = by_target.get((target["supplier_id"], target["engagement_id"]))
        target["previous_score"] = before
        target["change"] = (round(target["average_score"] - before, 1)
                            if before is not None and target["average_score"] is not None else None)
    return {"id": previous["id"], "code": previous["code"], "name": previous["name"], "status": previous["status"],
            "average_score": overall,
            "change": round(average - overall, 1) if average is not None and overall is not None else None}


def _units(db, campaign):
    """Birim kırılımı (PRF-AN-26, K-065): davetteki birime göre davet ve yanıt oranı; anonim olmayan kampanyada ayrıca
    birimin gönderilen yanıt sayısı ve ortalama puanı. Anonim kampanyada yanıt davetle eşleşmediği için puan yoktur."""
    units = {}
    for r in rows(db, """SELECT i.org_unit_id, o.name, COUNT(*) AS invited,
            COALESCE(SUM(CASE WHEN i.status='answered' THEN 1 ELSE 0 END), 0) AS answered
            FROM tdr_survey_invitations i LEFT JOIN tdr_org_units o ON o.id=i.org_unit_id WHERE i.campaign_id=?
            GROUP BY i.org_unit_id, o.name""", (campaign["id"],)):
        units[r["org_unit_id"]] = {"org_unit_id": r["org_unit_id"], "name": r["name"] or "Birimi belirtilmemiş",
                                   "invited": r["invited"], "answered": r["answered"],
                                   "response_rate": round(100 * r["answered"] / r["invited"], 1),
                                   "responses": None, "average_score": None}
    if not campaign["anonymous"]:
        for r in rows(db, """SELECT i.org_unit_id, COUNT(*) AS n, AVG(r.score) AS s FROM tdr_survey_responses r
                JOIN tdr_survey_invitations i ON i.id=r.invitation_id WHERE r.campaign_id=? AND r.status='submitted'
                GROUP BY i.org_unit_id""", (campaign["id"],)):
            if r["org_unit_id"] in units:
                units[r["org_unit_id"]].update(responses=r["n"],
                                               average_score=round(float(r["s"]), 1) if r["s"] is not None else None)
    return sorted(units.values(), key=lambda u: (u["org_unit_id"] is None, u["name"]))


def apply_signals(c):
    """Risk sinyallerinden tedarikçi riski açar. Aynı sinyal ikinci kez risk açmaz (`origin_ref`); sinyalin riski
    kapatılmışsa yeni risk açılır ve eski riskin sahibine bildirilir (RSK-AN-13)."""
    from .risks import recurrence_ref, signal_recurred
    if not c.app.enabled("risks"):
        raise crud.NotFound("Risk modülü kapalı")
    risks = RESOURCES["supplier_risks"]
    authz.require_human(c.principal)
    authz.check(c.principal, risks, "write")
    campaign = crud.get(c.db, CAMPAIGNS, c.params["id"])
    _can_see_results(c, campaign)
    wanted = c.body.get("origin_refs")
    if not isinstance(wanted, list) or not wanted:
        raise crud.Invalid("origin_refs listesi gerekli")
    available = {s["origin_ref"]: s for s in results(c).get("risk_signals", [])}
    created = []
    for ref in wanted:
        signal = available.get(ref)
        if signal is None:
            raise crud.Invalid("Sinyal bulunamadı veya artık eşiğin altında değil")
        closed = signal["risk"] if signal["risk"] and signal["risk"]["status"] == "closed" else None
        if signal["risk"] and not closed:
            continue
        interim = (f" Ara sonuç: kampanya açıkken {signal['responses']} yanıtla açıldı."
                   if campaign["status"] == "open" else f" {signal['responses']} yanıt.")
        record = {
            "title": f"Anket sinyali: {signal['question']}"[:300],
            "supplier_id": signal["supplier_id"], "category": signal["category"], "owner": c.principal.username,
            "origin_ref": recurrence_ref(c.db, ref),
            "description": (f"'{campaign['name']}' anketinde ortalama puan {signal['average_score']}, "
                            f"eşik {signal['threshold']}." + interim + (f" Bu sinyal için açılan {closed['code']} riski "
                                                                        "kapatılmıştı." if closed else "")),
            "cause": "Anket yanıtlarında tedarikçi bu konuda eşiğin altında değerlendirildi",
            "risk_event": signal["question"], "consequence": "Değerlendirilmeli: hizmet, uyum veya süreklilik etkisi"}
        if c.body.get("appetite") is not None:   # PRF-AN-31: verilmezse kategorinin iştah beyanı / risk.default_appetite
            record["appetite"] = c.body["appetite"]
        if signal["engagement_id"]:              # PRF-AN-32 (K-065): angajman konulu kampanyada risk angajmana bağlanır
            record["engagement_id"] = signal["engagement_id"]
        risk_id = crud.insert(c.db, risks, record, c.principal)
        audit.log(c.db, c.principal, "CREATE", risks.name, risk_id, {"origin_ref": ref})
        if closed:
            signal_recurred(c.db, closed, risk_id, c.principal, "Anket sinyali için yeniden risk açıldı.")
        created.append(risk_id)
    return {"created": created}


def link_signal(c):
    """PRF-AN-32 (K-065): sinyali yeni risk açmadan aynı tedarikçi ve kategorideki açık riske kanıt olarak bağlar.
    Bağlantı değişmez kayıttır (`risk_signal_links`); değerlendirilmiş risk "yeniden değerlendirilmeli" işaretlenir ve
    risk sahibinin İşlerim listesine düşer. Aynı sinyal ikinci kez bağlanmaz ve bağlı sinyalden risk açılmaz."""
    if not c.app.enabled("risks"):
        raise crud.NotFound("Risk modülü kapalı")
    risks, links = RESOURCES["supplier_risks"], RESOURCES["risk_signal_links"]
    authz.require_human(c.principal)
    authz.check(c.principal, risks, "write")
    campaign = crud.get(c.db, CAMPAIGNS, c.params["id"])
    _can_see_results(c, campaign)
    ref = c.body.get("origin_ref")
    signal = next((s for s in results(c).get("risk_signals", []) if s["origin_ref"] == ref), None)
    if signal is None:
        raise crud.Invalid("Sinyal bulunamadı veya artık eşiğin altında değil")
    if signal["risk"] and signal["risk"]["status"] != "closed":
        raise crud.Conflict(f"Bu sinyal zaten {signal['risk']['code']} riskine bağlı")
    if not c.body.get("risk_id"):
        raise crud.Invalid("risk_id: Bağlanacak riski seçin")
    risk = crud.get(c.db, risks, c.body["risk_id"])
    from .risks import require_visible
    require_visible(c.db, c.principal, risk["id"])           # RSK-AN-56 (K-075)
    if risk["supplier_id"] != signal["supplier_id"] or risk["category"] != signal["category"]:
        raise crud.Invalid("risk_id: Sinyal yalnızca aynı tedarikçi ve kategorideki riske bağlanır")
    if signal["engagement_id"] and risk["engagement_id"] not in (None, signal["engagement_id"]):
        raise crud.Invalid("risk_id: Risk başka bir angajmana ait")
    if risk["status"] == "closed":
        raise crud.Conflict("Kapatılmış riske sinyal bağlanmaz; riski yeniden açın veya sinyalden yeni risk açın")
    crud.check_scope(c.db, risks, c.principal, risk)
    summary = (f"'{campaign['name']}' ({campaign['code']}) anketi"
               + (f", {signal['engagement_code']} angajmanı" if signal.get("engagement_code") else "")
               + f": {signal['question']} sorusunda ortalama puan {signal['average_score']}, eşik "
               f"{signal['threshold']}, {signal['responses']} yanıt"
               + (" (ara sonuç, kampanya açıkken)." if campaign["status"] == "open" else "."))
    link_id = crud.insert(c.db, links, {"risk_id": risk["id"], "origin_ref": ref, "source": "survey",
                                        "campaign_id": campaign["id"], "summary": summary[:1000],
                                        "linked_by": c.principal.username, "linked_at": utcnow()}, c.principal)
    audit.log(c.db, c.principal, "CREATE", links.name, link_id, {"risk": risk["code"], "origin_ref": ref})
    reassess = risk["residual_score"] is not None
    if reassess:
        c.db.execute("UPDATE tdr_supplier_risks SET needs_reassessment=1, updated_at=? WHERE id=?", (utcnow(), risk["id"]))
    audit.log(c.db, c.principal, "LINK_SIGNAL", risks.name, risk["id"],
              {"origin_ref": ref, "summary": summary, "needs_reassessment": reassess})
    return 201, {"id": link_id, "risk_id": risk["id"], "risk_code": risk["code"], "needs_reassessment": reassess}


KINDS_TR = {"scale_1_5": "1–5 ölçek", "nps_0_10": "Tavsiye (0–10)", "yes_no": "Evet / Hayır",
            "single_choice": "Tek seçim", "multi_choice": "Çoklu seçim", "text": "Metin", "number": "Sayı",
            "date": "Tarih"}


def export_results(c):
    """PRF-AN-36 (K-065): sonuçların Excel dökümü. Sonuç ekranıyla aynı yetki ve anonimlik kuralı: gizli puan dökümde de
    gizlidir; metin yanıtları ve kişi bilgisi dökümde yer almaz."""
    from collections import OrderedDict
    from .transfer import _xlsx_reply
    authz.require_human(c.principal)
    data = results(c)                       # yetki ve anonimlik denetimi burada
    campaign = data["campaign"]

    def num(value):
        return "" if value is None else value
    summary = [["Alan", "Değer"], ["Kampanya", f"{campaign['code']} {campaign['name']}"],
               ["Şablon", f"{data['template']['code']} s{data['template']['version']} {data['template']['name']}"],
               ["Durum", {"draft": "Taslak", "open": "Açık (ara sonuç)", "closed": "Kapalı"}.get(campaign["status"], "")],
               ["Anonim", "Evet" if campaign["anonymous"] else "Hayır"],
               ["Davet", data["invited"]], ["Gönderilen yanıt", data["submitted"]],
               ["Yanıt oranı (%)", num(data["response_rate"])]]
    sheets = OrderedDict()
    if data["hidden"]:
        summary.append(["Not", data["message"]])
        sheets["Özet"] = summary
    else:
        previous = data.get("previous")
        summary += [["Ortalama puan (0–100)", num(data["average_score"])]]
        if previous:
            summary += [["Önceki kampanya", f"{previous['code']} {previous['name']}"],
                        ["Önceki ortalama puan", num(previous["average_score"])], ["Değişim", num(previous["change"])]]
        sheets["Özet"] = summary
        sheets["Sorular"] = [["Kod", "Soru", "Tür", "Yanıt", "Ortalama puan", "Ortalama değer", "NPS", "Risk kategorisi",
                              "Risk eşiği"]] + [
            [q["code"], q["text"], KINDS_TR.get(q["kind"], q["kind"]), q["responses"],
             "gizli" if q.get("hidden") else num(q["average_score"]), num(q.get("average")),
             num((q.get("nps") or {}).get("score")), q["risk_category"] or "", num(q["risk_threshold"])]
            for q in data["questions"]]
        if data["targets"]:
            sheets["Tedarikçiler"] = [["Kod", "Tedarikçi", "Angajman", "Yanıt", "Ortalama puan", "Önceki puan",
                                       "Değişim"]] + [
                [t["supplier_code"], t["supplier_name"], t["engagement_code"] or "", t["responses"],
                 "gizli" if t.get("hidden") else num(t["average_score"]), num(t.get("previous_score")),
                 num(t.get("change"))] for t in data["targets"]]
        if data["units"]:
            sheets["Birimler"] = [["Birim", "Davet", "Yanıtlanan", "Yanıt oranı (%)", "Yanıt", "Ortalama puan"]] + [
                [u["name"], u["invited"], u["answered"], u["response_rate"], num(u["responses"]),
                 num(u["average_score"])] for u in data["units"]]
        if data["risk_signals"]:
            sheets["Risk sinyalleri"] = [["Tedarikçi", "Angajman", "Soru", "Kategori", "Ortalama puan", "Eşik", "Yanıt",
                                          "Risk"]] + [
                [s["supplier_name"], s.get("engagement_code") or "", s["question"], s["category"], s["average_score"],
                 s["threshold"], s["responses"], (s["risk"] or {}).get("code", "")] for s in data["risk_signals"]]
    audit.log(c.db, c.principal, "EXPORT", CAMPAIGNS.name, campaign["id"], {"sheets": list(sheets)})
    return _xlsx_reply(sheets, f"anket-sonuclari-{campaign['code']}.xlsx")


def latest_supplier_score(db, supplier_id, since):
    """Firma 360 skor kartı için (PRF-AN-36, K-065): tedarikçinin `since` tarihinden sonra yanıt almış en son kampanyası
    ve görünür puanı (anonim kampanyada eşik altı puan gizli) ile aynı şablonun önceki kampanyasındaki puanı."""
    for k in rows(db, """SELECT DISTINCT k.id, k.code, k.name, k.status, k.anonymous, k.min_responses, k.subject,
            k.template_id FROM tdr_survey_targets t JOIN tdr_survey_campaigns k ON k.id=t.campaign_id
            JOIN tdr_survey_responses r ON r.target_id=t.id AND r.status='submitted'
            WHERE t.supplier_id=? AND r.submitted_at >= ? AND k.status IN ('open','closed') ORDER BY k.id DESC""",
                  (supplier_id, str(since)[:10])):
        responses = one(db, """SELECT COUNT(*) AS n, AVG(r.score) AS s FROM tdr_survey_responses r
            JOIN tdr_survey_targets t ON t.id=r.target_id WHERE t.campaign_id=? AND t.supplier_id=?
            AND r.status='submitted'""", (k["id"], supplier_id))
        visible = responses["s"] is not None and (not k["anonymous"] or responses["n"] >= k["min_responses"])
        previous = previous_campaign(db, k)
        before = None
        if previous:
            scores = [v for (sid, _), v in _visible_scores(db, previous)[1].items() if sid == supplier_id]
            before = round(sum(scores) / len(scores), 1) if scores else None
        return {"campaign_id": k["id"], "code": k["code"], "name": k["name"], "status": k["status"],
                "responses": responses["n"], "score": round(float(responses["s"]), 1) if visible else None,
                "hidden": not visible, "previous_score": before}
    return None


def supplier_surveys(c):
    """Tedarikçi 360 için: tedarikçinin değerlendirildiği kampanyalar ve puanları. Anket sonucudur: kampanya okuma
    izni de gerekir; MCP anahtarı anket sonuçlarını okuyamaz (MCP sözleşmesi; PRF-AN-33, K-060)."""
    authz.check(c.principal, RESOURCES["suppliers"], "read")
    authz.check(c.principal, CAMPAIGNS, "read")
    crud.get(c.db, RESOURCES["suppliers"], c.params["id"])
    found = rows(c.db, """SELECT k.id AS campaign_id, k.code, k.name, k.status, k.anonymous, k.min_responses,
        k.period_start, k.period_end, tp.purpose, t.id AS target_id,
        (SELECT COUNT(*) FROM tdr_survey_responses r WHERE r.target_id=t.id AND r.status='submitted') AS responses,
        (SELECT AVG(r.score) FROM tdr_survey_responses r WHERE r.target_id=t.id AND r.status='submitted') AS score
        FROM tdr_survey_targets t JOIN tdr_survey_campaigns k ON k.id=t.campaign_id
        JOIN tdr_survey_templates tp ON tp.id=k.template_id WHERE t.supplier_id=? ORDER BY k.id DESC""",
                 (c.params["id"],))
    for item in found:
        if item["anonymous"] and item["responses"] < item["min_responses"]:
            item["score"] = None
        elif item["score"] is not None:
            item["score"] = round(item["score"], 1)
    return found


@reminder
def close_expired_campaigns(db, app):
    """Kapanış tarihi geçen açık kampanyayı kapatır (PRF-AN-25); bekleyen davetler İşlerim'den ve günlük özetten düşer.
    Sahibine bildirilir. Sabah özetinden önce çalışır."""
    if not app.enabled("surveys"):
        return 0
    from .. import notify
    sent, today = 0, date.today().isoformat()
    for k in rows(db, "SELECT id, code, name, owner, closes_on FROM tdr_survey_campaigns WHERE status='open' "
                      "AND closes_on IS NOT NULL AND closes_on < ? ORDER BY id", (today,)):
        db.execute("UPDATE tdr_survey_campaigns SET status='closed', closed_at=? WHERE id=? AND status='open'",
                   (utcnow(), k["id"]))
        counts = one(db, """SELECT COUNT(*) AS invited, COALESCE(SUM(CASE WHEN status='pending' THEN 1 ELSE 0 END), 0)
            AS pending FROM tdr_survey_invitations WHERE campaign_id=?""", (k["id"],))
        submitted = one(db, "SELECT COUNT(*) AS n FROM tdr_survey_responses WHERE campaign_id=? AND status='submitted'",
                        (k["id"],))["n"]
        audit.log(db, SYSTEM, "CLOSE", CAMPAIGNS.name, k["id"],
                  {"automatic": True, "closes_on": str(k["closes_on"])[:10], "submitted": submitted, **counts},
                  description="Kapanış tarihi geçtiği için kendiliğinden kapandı")
        if k["owner"]:
            sent += notify.enqueue(
                db, "survey.closed", f"Anket kampanyası kapandı: {k['code']}",
                f"'{k['name']}' kampanyası kapanış tarihi ({str(k['closes_on'])[:10]}) geçtiği için kapandı. "
                f"Gönderilen yanıt: {submitted}; yanıtlamayan davet: {counts['pending']}. Sonuçları ve risk "
                "sinyallerini kampanya ekranında inceleyin.", users=[k["owner"]], link=f"#/surveys/{k['id']}",
                object_type="survey_campaigns", object_id=k["id"], dedupe=f"survey:closed:{k['id']}")
    return sent


@reminder
def remind_pending_invitations(db, app):
    """PRF-AN-24 (K-065): kapanışa `survey.reminder_days` gün (varsayılan 3; 0 kapatır) veya daha az kalan açık
    kampanyada yanıtlamamış davetliye hatırlatma. Kişi ve kapanış tarihi başına bir kez; kapanış uzatılırsa yeniden."""
    if not app.enabled("surveys"):
        return 0
    days = int(policy(db, "survey.reminder_days", 3) or 0)
    if days <= 0:
        return 0
    from .. import notify
    today, sent = date.today(), 0
    for k in rows(db, """SELECT id, code, name, closes_on FROM tdr_survey_campaigns WHERE status='open'
            AND audience='invited' AND closes_on IS NOT NULL AND closes_on >= ? AND closes_on <= ?
            AND (opens_on IS NULL OR opens_on <= ?) ORDER BY id""",
                  (today.isoformat(), (today + timedelta(days=days)).isoformat(), today.isoformat())):
        closes = str(k["closes_on"])[:10]
        left = (date.fromisoformat(closes) - today).days
        for r in rows(db, "SELECT DISTINCT respondent FROM tdr_survey_invitations WHERE campaign_id=? "
                          "AND status='pending' ORDER BY respondent", (k["id"],)):
            sent += notify.enqueue(
                db, "survey.reminder", f"Anket hatırlatması: {k['name']}",
                f"'{k['name']}' anketini henüz yanıtlamadınız. Anket {closes} tarihinde kapanıyor "
                f"({'bugün' if left == 0 else f'{left} gün kaldı'}). Anketlerim ekranından yanıtlayın.",
                users=[r["respondent"]], link="#/my-surveys", object_type="survey_campaigns", object_id=k["id"],
                dedupe=f"survey.reminder:{k['id']}:{closes}:{r['respondent']}")
    return sent


def register(app):
    T, K = API + "/survey_templates/{id}", API + "/survey_campaigns/{id}"
    app.route("GET", T + "/structure", template_structure)
    app.route("POST", T + "/publish", publish)
    app.route("POST", T + "/retire", retire)
    app.route("POST", T + "/copy", copy_template)
    app.route("POST", T + "/reorder", reorder)
    app.route("GET", K + "/context", campaign_context)
    app.route("POST", K + "/targets", add_targets)
    app.route("POST", K + "/invite", invite)
    app.route("POST", K + "/open", open_campaign)
    app.route("POST", K + "/close", close_campaign)
    app.route("GET", K + "/results", results)
    app.route("POST", K + "/risk-signals", apply_signals)
    app.route("POST", K + "/risk-signals/link", link_signal)
    app.route("GET", K + "/results/export", export_results)
    app.route("POST", K + "/responses", start_response)
    app.route("GET", API + "/my/surveys", my_surveys)
    app.route("GET", API + "/survey_responses/{id}/form", response_form)
    app.route("POST", API + "/survey_responses/{id}/answers", save_answers)
    app.route("GET", API + "/suppliers/{id}/surveys", supplier_surveys)


# ------------------------------------------------------------------ başlangıç şablonları (öneri; düzenlenebilir)

STARTERS = [
    ("MEMNUNIYET", "Tedarikçi Memnuniyet Anketi", "satisfaction",
     "Birimlerin tedarikçiden aldığı hizmet ve ürünlere ilişkin memnuniyeti.",
     [("Hizmet kalitesi", [
         ("Aldığınız ürün veya hizmetin kalitesinden ne kadar memnunsunuz?", "scale_1_5", 2, None),
         ("Taahhüt edilen sürelere uyum", "scale_1_5", 2, ("performance", 50)),
         ("Sorunların çözüm hızı", "scale_1_5", 1, None)]),
      ("İlişki", [
         ("İletişim ve erişilebilirlik", "scale_1_5", 1, None),
         ("Bu tedarikçiyi başka bir birime tavsiye eder misiniz?", "nps_0_10", 1, None),
         ("Geliştirilmesini istediğiniz konular", "text", 0, None)])]),
    ("RISK-DEG", "Tedarikçi Risk Değerlendirme Anketi", "risk",
     "Tedarikçiyle çalışan birimlerin süreklilik, güvenlik ve uyum gözlemleri.",
     [("Süreklilik", [
         ("Tedarikçinin hizmeti kesintisiz sürdürebileceğine güveniyor musunuz?", "scale_1_5", 2, ("continuity", 50)),
         ("Bu hizmet için alternatif tedarikçi var mı?", "yes_no", 1, ("concentration", 50))]),
      ("Bilgi güvenliği ve uyum", [
         ("Tedarikçi bilgi güvenliği gereksinimlerine uyuyor mu?", "scale_1_5", 2, ("security", 50)),
         ("Son 12 ayda tedarikçi kaynaklı güvenlik olayı yaşandı mı?", "yes_no_negative", 2, ("security", 50)),
         ("Sözleşme ve mevzuat yükümlülüklerine uyum", "scale_1_5", 1, ("compliance", 50))])]),
]


def seed(db):
    for code, (value, description) in DEFAULT_POLICIES.items():
        db.execute("INSERT INTO tdr_policies (code, value_json, description) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                   (code, json.dumps(value), description))
    for _key, name, purpose, description, sections in STARTERS:     # adla tekil; kod sunucuda (K-017)
        if one(db, "SELECT 1 AS x FROM tdr_survey_templates WHERE name=?", (name,)):
            continue
        code = crud.next_code(db, TEMPLATES)
        template_id = db.execute("INSERT INTO tdr_survey_templates (code, name, purpose, description, status, version, "
                                 "created_at) VALUES (?,?,?,?,'draft',1,?)",
                                 (code, name, purpose, description, utcnow())).lastrowid
        number = 0
        for s_position, (title, questions) in enumerate(sections, start=1):
            section_id = db.execute("INSERT INTO tdr_survey_sections (template_id, position, title) VALUES (?,?,?)",
                                    (template_id, s_position, title)).lastrowid
            for text, kind, weight, risk in questions:
                number += 1
                options = None
                if kind == "yes_no":
                    options = YES_NO
                if kind == "yes_no_negative":       # olumsuz soru: "Evet" düşük puan
                    kind, options = "yes_no", [{"value": "yes", "label": "Evet", "score": 0},
                                               {"value": "no", "label": "Hayır", "score": 100}]
                db.execute("INSERT INTO tdr_survey_questions (template_id, section_id, position, code, text, kind, "
                           "required, weight, options_json, risk_category, risk_threshold) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                           (template_id, section_id, number, f"S{number}", text, kind, 0 if kind == "text" else 1,
                            weight, json.dumps(options, ensure_ascii=False) if options else None,
                            risk[0] if risk else None, risk[1] if risk else None))
