"""Olay, kayıp, kişisel veri ihlali, öz değerlendirme (RCSA) ve nicel risk — risks modülünün parçası (K-027).

- Kayıp olayları: operasyonel olay ve gerçekleşen kayıp (Basel II olay türleri), brüt kayıp, geri kazanım, net kayıp;
  riske bağlanır ve risk değerlendirmesini gerçek veriyle besler. ITSM büyük olayları MCP ile yazılabilir.
- Kişisel veri ihlali (KVKK md. 12/5, Kurul kararı 2019/10): tespit zamanından itibaren 72 saatlik bildirim süresi,
  bildirim kararı ve gerekçesi, Kurula ve ilgili kişilere bildirim zamanı; süre aşımında gecikme gerekçesi zorunlu;
  kalan süre 24 saatin altına inince ve aşılınca hatırlatma.
- RCSA: süreç sahiplerinin dönemsel risk ve kontrol öz değerlendirmesi; resmî değerlendirmeyle karşılaştırma;
  "etkin değil" denen kontrol için tek adımda bulgu.
- Nicel risk (FAIR yaklaşımı, Monte Carlo): yıllık olay sıklığı ve olay başı kayıp için en az / en olası / en çok
  tahmin (PERT), 10.000 benzetim; beklenen yıllık kayıp (TL), yüzdelikler ve kayıp aşım eğrisi. Çalıştırma
  değiştirilemez kayıttır; aynı girdi aynı sonucu verir (tohum risk ve girdilerden).
"""
import hashlib
import json
import math
import random
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache

from .. import audit, auth as authz, crud
from ..db import one, rows, utcnow
from ..http import API
from ..schema import RESOURCES, Resource, fk
from . import reminder
from .core import POLICY_RULES, policy

M = "risks"
PRIVACY_ROLES = {"ADMIN", "SUPPLIER_MANAGER"}
BASEL = ("internal_fraud", "external_fraud", "employment", "clients_products", "physical_assets", "systems",
         "execution_process")
CURRENCIES = ("TRY", "USD", "EUR", "GBP", "CHF")
PORTFOLIO_MAX = 25          # portföy benzetimine giren en çok risk (varsayılan; `quant.portfolio_max`)

LOSS_EVENTS = Resource("loss_events", "Kayıp Olayları", {
    "code": "TEXT UNIQUE", "title": "TEXT NOT NULL", "event_type": "TEXT NOT NULL DEFAULT 'systems'",
    "occurred_on": "DATE NOT NULL", "discovered_on": "DATE", "company_id": fk("companies", False),
    "org_unit_id": fk("org_units", False), "process_id": fk("processes", False), "risk_id": fk("supplier_risks", False),
    "supplier_id": fk("suppliers", False), "gross_loss": "DECIMAL NOT NULL DEFAULT 0", "recovery": "DECIMAL NOT NULL DEFAULT 0",
    "net_loss": "DECIMAL", "currency": "TEXT NOT NULL DEFAULT 'TRY'", "fx_rate": "DECIMAL", "net_loss_try": "DECIMAL",
    "near_miss": "INTEGER NOT NULL DEFAULT 0",
    "description": "TEXT", "root_cause": "TEXT", "status": "TEXT NOT NULL DEFAULT 'open'",
    "source": "TEXT NOT NULL DEFAULT 'manual'", "external_ref": "TEXT", "created_by": "TEXT",
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="OLY", code_yearly=True, search=("code", "title", "external_ref"), write="write", machine="rw",
    readonly=("net_loss", "net_loss_try", "created_by"),
    enums={"event_type": BASEL, "status": ("open", "analysis", "closed"), "source": ("manual", "servicenow", "mcp"),
           "currency": CURRENCIES})

BREACHES = Resource("privacy_breaches", "Kişisel Veri İhlalleri", {
    "code": "TEXT UNIQUE", "title": "TEXT NOT NULL", "company_id": fk("companies", False), "owner": "TEXT NOT NULL",
    "detected_at": "TIMESTAMP NOT NULL", "occurred_at": "TIMESTAMP", "description": "TEXT NOT NULL",
    "data_categories": "TEXT", "special_categories": "INTEGER NOT NULL DEFAULT 0", "subjects_count": "INTEGER",
    "subject_groups": "TEXT", "consequences": "TEXT", "measures": "TEXT", "loss_event_id": fk("loss_events", False),
    "notify_decision": "TEXT NOT NULL DEFAULT 'pending'", "decision_rationale": "TEXT", "decided_by": "TEXT",
    "decided_at": "TIMESTAMP", "authority_notified_at": "TIMESTAMP", "authority_reference": "TEXT", "delay_reason": "TEXT",
    "subjects_notify_decision": "TEXT NOT NULL DEFAULT 'pending'", "subjects_decision_rationale": "TEXT",
    "subjects_decided_by": "TEXT", "subjects_decided_at": "TIMESTAMP",
    "subjects_notified_at": "TIMESTAMP", "status": "TEXT NOT NULL DEFAULT 'open'",
    "detected_at_change_reason": "TEXT", "closed_at": "TIMESTAMP", "anonymized_at": "TIMESTAMP", "created_by": "TEXT",
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="IHL", code_yearly=True, search=("code", "title"), write_roles=PRIVACY_ROLES,
    read_roles=PRIVACY_ROLES | {"AUDITOR"},
    readonly=("decided_by", "decided_at", "subjects_decided_by", "subjects_decided_at", "closed_at", "anonymized_at",
              "created_by"),
    locked_when="OLD.status = 'closed'",
    # K-072 (KVY-AN-23): saklama süresi dolan kapalı ihlalin kişisel alanları bir kez anonimleştirilebilir
    unlock_when="OLD.anonymized_at IS NULL AND NEW.anonymized_at IS NOT NULL AND NEW.status = OLD.status "
                "AND NEW.code = OLD.code AND NEW.detected_at = OLD.detected_at AND NEW.notify_decision = OLD.notify_decision",
    enums={"notify_decision": ("pending", "notify", "not_required"),
           "subjects_notify_decision": ("pending", "notify", "not_required"), "status": ("open", "notified", "closed")})

RCSA_CAMPAIGNS = Resource("rcsa_campaigns", "Öz Değerlendirme (RCSA)", {
    "code": "TEXT UNIQUE", "title": "TEXT NOT NULL", "period": "TEXT", "process_id": fk("processes", False),
    "org_unit_id": fk("org_units", False), "company_id": fk("companies", False), "due_date": "DATE NOT NULL",
    "instructions": "TEXT", "status": "TEXT NOT NULL DEFAULT 'draft'", "launched_at": "TIMESTAMP", "closed_at": "TIMESTAMP",
    "created_by": "TEXT", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="ROD", search=("code", "title"), write="manage",
    readonly=("status", "launched_at", "closed_at", "created_by"), enums={"status": ("draft", "open", "closed")})

RCSA_ITEMS = Resource("rcsa_items", "Öz Değerlendirme Kalemleri", {
    "campaign_id": fk("rcsa_campaigns"), "item_type": "TEXT NOT NULL", "risk_id": fk("supplier_risks", False),
    "control_id": "INTEGER", "respondent": "TEXT NOT NULL", "status": "TEXT NOT NULL DEFAULT 'pending'",
    "likelihood": "INTEGER", "impact": "INTEGER", "effectiveness": "TEXT", "comment": "TEXT", "submitted_at": "TIMESTAMP",
    "finding_id": "INTEGER", "created_at": "TIMESTAMP NOT NULL"},
    module=M, api=("list", "get"), search=("respondent", "comment"), write="manage",
    enums={"item_type": ("risk", "control"), "status": ("pending", "submitted"),
           "effectiveness": ("effective", "partially_effective", "ineffective", "not_operating")})

QUANT_RUNS = Resource("risk_quant_runs", "Nicel Risk Analizleri", {
    "risk_id": fk("supplier_risks"), "inputs_json": "TEXT NOT NULL", "iterations": "INTEGER NOT NULL",
    "mean_loss": "DECIMAL NOT NULL", "p50": "DECIMAL NOT NULL", "p90": "DECIMAL NOT NULL", "p95": "DECIMAL NOT NULL",
    "p99": "DECIMAL NOT NULL", "zero_share": "REAL", "curve_json": "TEXT NOT NULL", "created_by": "TEXT NOT NULL",
    "created_at": "TIMESTAMP NOT NULL"},
    module=M, api=("list", "get"), search=(), immutable=True)

DEFAULT_POLICIES = {
    "privacy.notification_hours": (72, "Kişisel veri ihlalinin Kurula bildirim süresi (saat, KVKK Kurul kararı 2019/10)."),
    "privacy.own_record_retention_months": (0, "Platformun kendi kişisel veri kayıtlarının (ilgili kişi başvurusu ve kişisel "
                                               "veri ihlali) kapanıştan sonra saklama süresi (ay, 0–600). 0: anonimleştirme "
                                               "kapalı. Süre dolunca günlük iş kaydın kişisel alanlarını anonimleştirir; "
                                               "kayıt, kodu ve denetim izi kalır. Süre kurumun saklama ve imha politikasına "
                                               "göre seçilir (KVY-AN-23, K-072)."),
    "quant.iterations": (10000, "Nicel risk analizinde Monte Carlo benzetim sayısı (1.000–50.000)."),
    "quant.portfolio_max": (PORTFOLIO_MAX, "Risk Panosu portföy benzetimine giren en çok risk (beklenen yıllık kayba göre "
                                           "en yüksekler, 1–100); dışarıda kalan risk sayısı ve kaybı panoda gösterilir."),
}


def _range_rule(low, high, label):
    def check(value):
        if type(value) is not int or not low <= value <= high:
            raise crud.Invalid(f"{label} {low:,}–{high:,} arasında tamsayı olmalı".replace(",", "."))
    return check


POLICY_RULES.update({"quant.iterations": _range_rule(1000, 50000, "Benzetim sayısı"),       # RSK-AN-49
                     "quant.portfolio_max": _range_rule(1, 100, "Portföydeki en çok risk"),
                     # PLT-AN-20, K-062: Kurul kararı 2019/10 en geç 72 saat
                     "privacy.notification_hours": _range_rule(1, 72, "Bildirim süresi (saat; Kurul kararı: en çok 72)"),
                     "privacy.own_record_retention_months": _range_rule(0, 600, "Saklama süresi (ay; 0 kapalı)")})


def _notify(db, *args, **kw):
    from .. import notify
    return notify.enqueue(db, *args, **kw)


def _ts(value):
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def _admins(db):
    return authz.role_holders(db, ("ADMIN",))           # Entra'da oturum rolü (DNT-AN-13)


# ------------------------------------------------------------------ kayıp olayları

def _loss_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    for key in ("gross_loss", "recovery"):
        if merged.get(key) is not None and float(merged[key]) < 0:
            raise crud.Invalid("Tutarlar negatif olamaz")
    if float(merged.get("recovery") or 0) > float(merged.get("gross_loss") or 0):
        raise crud.Invalid("Geri kazanım brüt kayıptan büyük olamaz")
    data["net_loss"] = round(float(merged.get("gross_loss") or 0) - float(merged.get("recovery") or 0), 2)
    # RSK-AN-43: döviz cinsinden kayıp olay tarihindeki kurla TL karşılığına çevrilir; toplamlar TL karşılığından alınır
    if (merged.get("currency") or "TRY") == "TRY":
        data["fx_rate"] = 1
    else:
        switched = current is not None and "currency" in data and data["currency"] != current.get("currency")
        try:
            rate = float(data.get("fx_rate") if switched else merged.get("fx_rate"))
        except (TypeError, ValueError):
            rate = 0
        if not rate > 0:                    # para birimi değişince eski kur (ör. TL için 1) kullanılmaz
            raise crud.Invalid("Döviz cinsinden kayıpta olay tarihindeki kuru girin (1 birim kaç TL)")
        data["fx_rate"] = rate
    data["net_loss_try"] = round(data["net_loss"] * float(data["fx_rate"]), 2)
    if merged.get("discovered_on") and merged.get("occurred_on") and str(merged["discovered_on"]) < str(merged["occurred_on"]):
        raise crud.Invalid("Fark edilme tarihi olay tarihinden önce olamaz")
    if merged.get("status") == "closed" and not (merged.get("root_cause") or "").strip():
        raise crud.Invalid("Kapanış için kök neden gerekli")
    if current is None:
        data["created_by"] = principal.username if principal else "system"
        if principal and principal.role == "MACHINE":
            data["source"] = "mcp"
    elif principal and principal.role == "MACHINE" and current.get("source") != "mcp":
        # PLT-AN-32 (K-060): MCP anahtarı yalnızca kendi açtığı olayı günceller (performans olaylarıyla aynı kural)
        raise crud.Forbidden("MCP anahtarı yalnızca MCP ile açılan kayıp olayını güncelleyebilir")


LOSS_EVENTS.before_save = _loss_rules


def _loss_scope(db, record):
    """Birim kapsamı (analiz RSK-AN-41): olayın birimi; yoksa bağlı riskin kapsamı; o da yoksa sürecin birimi.
    Hiçbiri yoksa Birim Kullanıcısı olayı değiştiremez (birim seçerek açar)."""
    if record.get("org_unit_id"):
        return {record["org_unit_id"]}
    risks = RESOURCES.get("supplier_risks")
    if record.get("risk_id") and risks is not None and risks.scope is not None:
        risk = one(db, "SELECT * FROM tdr_supplier_risks WHERE id=?", (record["risk_id"],))
        if risk:
            return risks.scope(db, risk)
    if record.get("process_id"):
        process = one(db, "SELECT org_unit_id FROM tdr_processes WHERE id=?", (record["process_id"],))
        if process and process["org_unit_id"]:
            return {process["org_unit_id"]}
    return set()


LOSS_EVENTS.scope = _loss_scope


# ------------------------------------------------------------------ kişisel veri ihlali

def deadline(db, breach):
    hours = int(policy(db, "privacy.notification_hours", 72))
    return _ts(breach["detected_at"]) + timedelta(hours=hours)


def _breach_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    if current is not None and current["status"] == "closed":
        # KVY-AN-25: kapanmış ihlal kaydı yeniden açılmaz (veritabanı kilidi ayrıca); yeni bilgi yeni kayıttır
        raise crud.Conflict("Kapatılmış ihlal kaydı değiştirilemez; yeni bilgi için yeni ihlal kaydı açın")
    reason = str(data.pop("detected_at_change_reason", "") or "").strip()
    utc = lambda v: (lambda t: t.replace(tzinfo=timezone.utc) if t and t.tzinfo is None else t)(_ts(v))  # noqa: E731
    if current is not None and "detected_at" in data and utc(data["detected_at"]) != utc(current["detected_at"]):
        # tespit zamanı 72 saatlik bildirim süresini başlatır: yalnızca Yönetici, gerekçeyle düzeltir
        if not principal or principal.role != "ADMIN":
            raise crud.Forbidden("Tespit zamanını yalnızca Yönetici gerekçeyle düzeltebilir (bildirim süresi buna bağlı)")
        if len(reason) < 20:
            raise crud.Invalid("Tespit zamanı düzeltmesinin gerekçesini yazın (en az 20 karakter)")
        data["detected_at_change_reason"] = reason
    detected = _ts(merged.get("detected_at"))
    if detected and detected > datetime.now(timezone.utc) + timedelta(minutes=5):
        raise crud.Invalid("Tespit zamanı gelecekte olamaz")
    if merged.get("occurred_at") and _ts(merged["occurred_at"]) > detected:
        raise crud.Invalid("İhlal zamanı tespitten sonra olamaz")
    decision = merged.get("notify_decision")
    if current is not None and "notify_decision" in data and data["notify_decision"] != current["notify_decision"]:
        if data["notify_decision"] == "pending":
            raise crud.Invalid("Verilen bildirim kararı geri alınamaz; gerekçeyle değiştirin")
        if not (merged.get("decision_rationale") or "").strip():
            raise crud.Invalid("Bildirim kararının gerekçesini yazın")
        if current["notify_decision"] != "pending" and \
                (data.get("decision_rationale") or "").strip() in ("", (current.get("decision_rationale") or "").strip()):
            # KVY-AN-25: verilmiş karar değişirken eski gerekçe yeni kararı açıklamaz
            raise crud.Invalid("Bildirim kararını değiştirirken yeni kararın gerekçesini yazın")
        data["decided_by"] = principal.username if principal else "system"
        data["decided_at"] = utcnow()
    # KVY-AN-27 (K-072): ilgili kişilere bildirim ayrı ve gerekçeli karardır (Kurul kararı 2019/10: en kısa sürede)
    subjects = merged.get("subjects_notify_decision") or "pending"
    if "subjects_notify_decision" in data and data["subjects_notify_decision"] != (current or {}).get("subjects_notify_decision", "pending"):
        if data["subjects_notify_decision"] == "pending" and current is not None:
            raise crud.Invalid("Verilen ilgili kişi bildirimi kararı geri alınamaz; gerekçeyle değiştirin")
        if data["subjects_notify_decision"] != "pending":
            why = str(merged.get("subjects_decision_rationale") or "").strip()
            if len(why) < 10 or (current is not None and current.get("subjects_notify_decision") not in (None, "pending")
                                 and why == str(current.get("subjects_decision_rationale") or "").strip()):
                raise crud.Invalid("İlgili kişilere bildirim kararının gerekçesini yazın (en az 10 karakter; karar "
                                   "değişiyorsa yeni gerekçe)")
            data["subjects_decided_by"] = principal.username if principal else "system"
            data["subjects_decided_at"] = utcnow()
    if merged.get("subjects_notified_at") and subjects != "notify":
        raise crud.Invalid("İlgili kişilere bildirim zamanı için önce 'ilgililere bildirilecek' kararını verin")
    if merged.get("authority_notified_at"):
        if decision != "notify":
            raise crud.Invalid("Kurula bildirim için karar 'bildirilecek' olmalı")
        notified = _ts(merged["authority_notified_at"])
        if notified > deadline(db, merged) and not (merged.get("delay_reason") or "").strip():
            raise crud.Invalid("72 saatten sonra yapılan bildirimde gecikme gerekçesi zorunlu (Kurul kararı 2019/10)")
        if merged.get("status") == "open":
            data["status"] = "notified"
    if merged.get("status") == "closed":
        if decision == "pending":
            raise crud.Invalid("Bildirim kararı verilmeden ihlal kaydı kapatılamaz")
        if decision == "notify" and not merged.get("authority_notified_at"):
            raise crud.Invalid("Kurula bildirim zamanı girilmeden kapatılamaz")
        if not (merged.get("measures") or "").strip():
            raise crud.Invalid("Alınan önlemleri yazın")
        if subjects == "pending":                                       # KVY-AN-27 (K-072)
            raise crud.Invalid("İlgili kişilere bildirim kararı verilmeden ihlal kaydı kapatılamaz")
        if subjects == "notify" and not merged.get("subjects_notified_at"):
            raise crud.Invalid("İlgili kişilere bildirim zamanı girilmeden kapatılamaz")
        if (current or {}).get("status") != "closed":
            data["closed_at"] = utcnow()                                # KVY-AN-23: saklama süresi kapanıştan başlar
    if current is None:
        data["created_by"] = principal.username if principal else "system"


BREACHES.before_save = _breach_rules
BREACHES.after_create = lambda db, record_id, principal: _after_breach_create(db, record_id)


def breach_state(db, breach):
    due = deadline(db, breach)
    now = datetime.now(timezone.utc)
    notified = _ts(breach["authority_notified_at"])
    remaining = (due - now).total_seconds() / 3600
    late = (notified > due) if notified else (now > due and breach["notify_decision"] != "not_required")
    subjects = breach.get("subjects_notify_decision") or "pending"
    return {"deadline": due.isoformat(timespec="minutes"), "remaining_hours": round(remaining, 1),
            "late": bool(late), "open": breach["status"] != "closed",
            "needs_action": breach["notify_decision"] == "pending" or (breach["notify_decision"] == "notify" and not notified),
            # KVY-AN-27 (K-072): ilgili kişilere bildirim kararı veya bildirimi bekliyor
            "subjects_pending": breach["status"] != "closed" and (
                subjects == "pending" or (subjects == "notify" and not breach.get("subjects_notified_at")))}


def breach_context(c):
    authz.check(c.principal, BREACHES, "read")
    breach = crud.get(c.db, BREACHES, c.params["id"])
    return {**breach, **breach_state(c.db, breach)}


def breaches_open(c):
    authz.check(c.principal, BREACHES, "read")
    out = []
    for b in rows(c.db, "SELECT * FROM tdr_privacy_breaches WHERE status<>'closed' ORDER BY detected_at"):
        out.append({k: b[k] for k in ("id", "code", "title", "owner", "notify_decision", "status", "detected_at")}
                   | breach_state(c.db, b))
    return out


def _after_breach_create(db, record_id):
    b = crud.get(db, BREACHES, record_id)
    _notify(db, "privacy_breach.detected", f"Kişisel veri ihlali: {b['code']} {b['title']}",
            f"Tespit: {str(b['detected_at'])[:16]}. Kurula bildirim için son: {deadline(db, b).isoformat(timespec='minutes')}.",
            users=[b["owner"], *_admins(db)], link=f"#/r/privacy_breaches/{b['id']}", object_type="privacy_breaches",
            object_id=b["id"], dedupe=f"ihl:{b['id']}:tespit")


@reminder
def breach_reminders(db, app):
    if not app.enabled("risks"):
        return 0
    n = 0
    for b in rows(db, "SELECT * FROM tdr_privacy_breaches WHERE status<>'closed'"):
        st = breach_state(db, b)
        if not st["needs_action"]:
            continue
        stage = "asim" if st["remaining_hours"] < 0 else "24saat" if st["remaining_hours"] < 24 else None
        if stage:
            n += _notify(db, "privacy_breach.deadline", f"KVKK bildirim süresi {'aşıldı' if stage == 'asim' else 'doluyor'}: "
                         f"{b['code']}", f"Son: {st['deadline']} (kalan {st['remaining_hours']} saat).",
                         users=[b["owner"], *_admins(db)], link=f"#/r/privacy_breaches/{b['id']}",
                         object_type="privacy_breaches", object_id=b["id"], dedupe=f"ihl:{b['id']}:{stage}")
    return n


def health_checks(db, check, count):
    """KVY-AN-27 (K-072): Kurula bildirim süresi aşılmış ve karar ya da bildirim bekleyen açık ihlaller (kritik)."""
    late = []
    for b in rows(db, "SELECT * FROM tdr_privacy_breaches WHERE status<>'closed' ORDER BY detected_at"):
        st = breach_state(db, b)
        if st["needs_action"] and st["remaining_hours"] < 0:
            late.append({"id": b["id"], "code": b["code"],
                         "title": f"{b['title']} — {-round(st['remaining_hours'])} saat gecikme "
                                  f"({'karar verilmedi' if b['notify_decision'] == 'pending' else 'Kurula bildirilmedi'})"})
    hours = int(policy(db, "privacy.notification_hours", 72))
    return [check("privacy_breaches_overdue", f"Kurula bildirim süresi ({hours} saat) aşılan kişisel veri ihlalleri",
                  "KVKK md. 12/5 ve Kurul kararı 2019/10: ihlal tespitten itibaren en geç 72 saat içinde Kurula bildirilir; "
                  "bildirim gerekmiyorsa bu karar gerekçesiyle kayda geçer. Gecikmede gecikme gerekçesi zorunludur.",
                  "critical", late, "privacy_breaches",
                  population=count(db, "SELECT COUNT(*) AS n FROM tdr_privacy_breaches WHERE status<>'closed'"))]


BREACH_ANONYMIZED = "Anonimleştirildi: platform kaydının saklama süresi doldu (K-072)."


@reminder
def breach_retention(db, app):
    """KVY-AN-23 (K-072): `privacy.own_record_retention_months` > 0 ise kapanışından bu süre geçen ihlal kaydının kişisel
    alanları (açıklama, olası sonuçlar) anonimleştirilir. Kayıt, kodu, kararlar, tarihler, önlemler ve denetim izi kalır.
    Her çalışma denetim izine yazılır. Dönüş: 0 (ileti üretmez)."""
    if not app.enabled("risks"):
        return 0
    months = int(policy(db, "privacy.own_record_retention_months", 0) or 0)
    if months <= 0:
        return 0
    today = date.today()
    month = today.month - 1 - months
    y, m = today.year + month // 12, month % 12 + 1
    import calendar
    limit = date(y, m, min(today.day, calendar.monthrange(y, m)[1])).isoformat()
    found = rows(db, "SELECT id, code FROM tdr_privacy_breaches WHERE status='closed' AND anonymized_at IS NULL AND "
                     "COALESCE(closed_at, updated_at, created_at) < ? ORDER BY id", (limit,))
    now = utcnow()
    for b in found:
        db.execute("UPDATE tdr_privacy_breaches SET description=?, consequences=NULL, anonymized_at=? WHERE id=?",
                   (BREACH_ANONYMIZED, now, b["id"]))
    audit.log(db, authz.Principal("system", "ADMIN", "system", "Zamanlanmış görev"), "ANONYMIZE", "privacy_breaches", None,
              {"months": months, "closed_before": limit, "count": len(found), "codes": [b["code"] for b in found][:500]},
              description=f"Saklama süresi dolan {len(found)} kişisel veri ihlali kaydı anonimleştirildi")
    return 0


# ------------------------------------------------------------------ RCSA

def _rcsa_rules(db, data, current, principal):
    if current is None:
        data["created_by"] = principal.username if principal else "system"
        data["status"] = "draft"
    elif current["status"] != "draft" and set(data) - {"due_date", "instructions", "updated_at"}:
        raise crud.Conflict("Başlamış öz değerlendirmede yalnızca son tarih ve açıklama değişir")


RCSA_CAMPAIGNS.before_save = _rcsa_rules


def _scope_sql(campaign, alias):
    where, args = [], []
    for col in ("process_id", "org_unit_id", "company_id"):
        if campaign[col]:
            where.append(f"{alias}.{col}=?")
            args.append(campaign[col])
    return (" AND " + " AND ".join(where)) if where else "", args


def rcsa_launch(c):
    authz.require_human(c.principal)
    campaign = crud.get(c.db, RCSA_CAMPAIGNS, c.params["id"])
    authz.check(c.principal, RCSA_CAMPAIGNS, "write")
    if campaign["status"] != "draft":
        raise crud.Conflict("Öz değerlendirme zaten başlamış")
    where, args = _scope_sql(campaign, "r")
    risks = rows(c.db, f"SELECT r.id, r.owner FROM tdr_supplier_risks r WHERE r.status IN ('open','in_treatment'){where}", args)
    controls = []
    if c.app.enabled("grc"):
        cwhere, cargs = [], []
        if campaign["process_id"]:
            cwhere.append("k.id IN (SELECT control_id FROM tdr_control_processes WHERE process_id=?)")
            cargs.append(campaign["process_id"])
        if campaign["org_unit_id"]:
            cwhere.append("k.org_unit_id=?")
            cargs.append(campaign["org_unit_id"])
        if campaign["company_id"]:
            # RSK-AN-38 (K-060): kontrolün şirket alanı yoktur; şirket seçili kampanyada yalnızca o şirketin açık
            # risklerine eşlenmiş kontroller kapsama girer
            cwhere.append("k.id IN (SELECT m.control_id FROM tdr_control_risks m JOIN tdr_supplier_risks r "
                          "ON r.id=m.risk_id WHERE r.company_id=? AND r.status IN ('open','in_treatment'))")
            cargs.append(campaign["company_id"])
        controls = rows(c.db, "SELECT k.id, k.owner FROM tdr_controls k WHERE k.active=1 AND k.execution_mode='manual'"
                              + (" AND " + " AND ".join(cwhere) if cwhere else ""), cargs)
    if not risks and not controls:
        raise crud.Invalid("Kapsamda açık risk veya manuel kontrol yok")
    now = utcnow()
    for r in risks:
        c.db.execute("INSERT INTO tdr_rcsa_items (campaign_id, item_type, risk_id, respondent, status, created_at) "
                     "VALUES (?,?,?,?,?,?)", (campaign["id"], "risk", r["id"], r["owner"] or campaign["created_by"], "pending", now))
    for k in controls:
        c.db.execute("INSERT INTO tdr_rcsa_items (campaign_id, item_type, control_id, respondent, status, created_at) "
                     "VALUES (?,?,?,?,?,?)", (campaign["id"], "control", k["id"], k["owner"] or campaign["created_by"],
                                              "pending", now))
    c.db.execute("UPDATE tdr_rcsa_campaigns SET status='open', launched_at=?, updated_at=? WHERE id=?",
                 (now, now, campaign["id"]))
    audit.log(c.db, c.principal, "LAUNCH", "rcsa_campaigns", campaign["id"], {"risks": len(risks), "controls": len(controls)})
    people = sorted({r["owner"] for r in risks if r["owner"]} | {k["owner"] for k in controls if k["owner"]})
    _notify(c.db, "rcsa.assigned", f"Öz değerlendirme: {campaign['title']}", f"Son tarih {campaign['due_date']}. "
            + (campaign["instructions"] or ""), users=people, link="#/my-work", object_type="rcsa_campaigns",
            object_id=campaign["id"])
    return rcsa_context_data(c.db, c.app, campaign["id"])


def _is_respondent(principal, item):
    return item["respondent"] == principal.username or principal.role == "ADMIN"     # kullanıcı adı (K-050)


def rcsa_respond(c):
    authz.require_human(c.principal)
    authz.check(c.principal, RCSA_ITEMS, "read")
    authz.require(c.principal, "write")              # atanan kişi en az Birim Kullanıcısı (analiz RSK-AN-37, K-046)
    item = crud.get(c.db, RCSA_ITEMS, c.params["id"])
    if not _is_respondent(c.principal, item):
        raise crud.Forbidden("Bu kalemi yalnızca atanan kişi yanıtlar")
    campaign = crud.get(c.db, RCSA_CAMPAIGNS, item["campaign_id"])
    if campaign["status"] != "open":
        raise crud.Conflict("Öz değerlendirme açık değil")
    body = c.body
    if item["item_type"] == "risk":
        try:
            lk, im = int(body.get("likelihood")), int(body.get("impact"))
        except (TypeError, ValueError):
            raise crud.Invalid("Olasılık ve etki 1–5 olmalı") from None
        if not (1 <= lk <= 5 and 1 <= im <= 5):
            raise crud.Invalid("Olasılık ve etki 1–5 olmalı")
        values = {"likelihood": lk, "impact": im, "effectiveness": None}
    else:
        eff = body.get("effectiveness")
        if eff not in RCSA_ITEMS.enums["effectiveness"]:
            raise crud.Invalid("Kontrol etkinliği seçin")
        values = {"likelihood": None, "impact": None, "effectiveness": eff}
    comment = (body.get("comment") or "").strip()
    if (values.get("effectiveness") in ("ineffective", "not_operating")) and len(comment) < 10:
        raise crud.Invalid("Etkin olmayan kontrol için açıklama gerekli")
    c.db.execute("UPDATE tdr_rcsa_items SET likelihood=?, impact=?, effectiveness=?, comment=?, status='submitted', "
                 "submitted_at=? WHERE id=?", (values["likelihood"], values["impact"], values["effectiveness"],
                                                comment or None, utcnow(), item["id"]))
    audit.log(c.db, c.principal, "RESPOND", "rcsa_items", item["id"], {**values, "comment": comment})
    return crud.get(c.db, RCSA_ITEMS, item["id"])


def rcsa_context_data(db, app, campaign_id):
    campaign = crud.get(db, RCSA_CAMPAIGNS, campaign_id)
    items = rows(db, """SELECT i.*, r.code AS risk_code, r.title AS risk_title, r.likelihood AS official_likelihood,
        r.impact AS official_impact FROM tdr_rcsa_items i LEFT JOIN tdr_supplier_risks r ON r.id=i.risk_id
        WHERE i.campaign_id=? ORDER BY i.item_type DESC, i.id""", (campaign_id,))
    if app.enabled("grc"):
        names = {k["id"]: k for k in rows(db, "SELECT id, code, name FROM tdr_controls")}
        found = {f["id"]: f for f in rows(db, "SELECT f.id, f.code, f.status FROM tdr_findings f JOIN tdr_rcsa_items i "
                                              "ON i.finding_id=f.id WHERE i.campaign_id=?", (campaign_id,))}
        for i in items:
            if i["control_id"] in names:
                i["control_code"], i["control_name"] = names[i["control_id"]]["code"], names[i["control_id"]]["name"]
            if i["finding_id"] in found:
                i["finding_code"], i["finding_status"] = found[i["finding_id"]]["code"], found[i["finding_id"]]["status"]
    for i in items:
        if i["item_type"] == "risk" and i["status"] == "submitted":
            self_score, official = i["likelihood"] * i["impact"], (i["official_likelihood"] or 3) * (i["official_impact"] or 3)
            i["gap"] = self_score - official
    done = sum(1 for i in items if i["status"] == "submitted")
    campaign["items"] = items
    campaign["progress"] = {"total": len(items), "submitted": done, "pct": round(100 * done / len(items), 1) if items else None,
                            "ineffective": sum(1 for i in items if i.get("effectiveness") in ("ineffective", "not_operating")),
                            "divergent": sum(1 for i in items if abs(i.get("gap") or 0) >= 6)}
    return campaign


def rcsa_context(c):
    authz.check(c.principal, RCSA_CAMPAIGNS, "read")
    return rcsa_context_data(c.db, c.app, c.params["id"])


def rcsa_close(c):
    authz.require_human(c.principal)
    campaign = crud.get(c.db, RCSA_CAMPAIGNS, c.params["id"])
    authz.check(c.principal, RCSA_CAMPAIGNS, "write")
    if campaign["status"] != "open":
        raise crud.Conflict("Yalnızca açık öz değerlendirme kapatılır")
    c.db.execute("UPDATE tdr_rcsa_campaigns SET status='closed', closed_at=?, updated_at=? WHERE id=?",
                 (utcnow(), utcnow(), campaign["id"]))
    audit.log(c.db, c.principal, "CLOSE", "rcsa_campaigns", campaign["id"], None)
    return rcsa_context_data(c.db, c.app, campaign["id"])


def rcsa_finding(c):
    """Öz değerlendirmede etkin olmadığı belirtilen kontrol için bulgu (kaynak: öz değerlendirme)."""
    authz.require_human(c.principal)
    if not c.app.enabled("grc"):
        raise crud.Conflict("Uyum modülü kapalı")
    findings = RESOURCES["findings"]
    authz.check(c.principal, findings, "write")
    c.db.lock(f"rcsa_item:{c.params['id']}")               # eşzamanlı ikinci istek ikinci bulgu açmaz
    item = crud.get(c.db, RCSA_ITEMS, c.params["id"])
    if item["finding_id"]:                                   # kalemden tek bulgu (RSK-AN-36)
        prior = one(c.db, "SELECT code FROM tdr_findings WHERE id=?", (item["finding_id"],))
        raise crud.Conflict(f"Bu kalem için bulgu zaten açıldı: {prior['code'] if prior else item['finding_id']}")
    if item["item_type"] != "control" or item["effectiveness"] not in ("ineffective", "partially_effective", "not_operating"):
        raise crud.Invalid("Bulgu yalnızca etkin olmayan kontrol için açılır")
    control = crud.get(c.db, RESOURCES["controls"], item["control_id"])
    fid = crud.insert(c.db, findings, {"title": f"Öz değerlendirme: {control['name']} etkin değil"[:300],
                                       "control_id": control["id"], "source": "self_assessment",
                                       "description": item["comment"], "owner": item["respondent"],
                                       "severity": "high" if item["effectiveness"] != "partially_effective" else "medium",
                                       "due_date": (date.today() + timedelta(days=60)).isoformat()}, c.principal)
    c.db.execute("UPDATE tdr_rcsa_items SET finding_id=? WHERE id=?", (fid, item["id"]))
    audit.log(c.db, c.principal, "CREATE", "findings", fid, {"rcsa_item": item["id"]})
    return 201, {"finding_id": fid}


# ------------------------------------------------------------------ nicel risk (Monte Carlo)

def _pert(rnd, low, mode, high):
    if high <= low:
        return float(low)
    a = 1 + 4 * (mode - low) / (high - low)
    b = 1 + 4 * (high - mode) / (high - low)
    return low + (high - low) * rnd.betavariate(a, b)


def _poisson(rnd, lam):
    if lam <= 0:
        return 0
    if lam > 30:                                            # büyük oranlarda normal yaklaşımı
        return max(0, int(round(rnd.gauss(lam, math.sqrt(lam)))))
    limit, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rnd.random()
        if p <= limit:
            return k
        k += 1


def simulate(inputs, iterations, seed):
    """Yıllık kayıp benzetimi. Dönüş: sıralı yıllık kayıplar listesi."""
    rnd = random.Random(seed)       # nosec B311 - kriptografik değil, tekrarlanabilir benzetim
    f_min, f_mode, f_max = inputs["freq_min"], inputs["freq_likely"], inputs["freq_max"]
    l_min, l_mode, l_max = inputs["loss_min"], inputs["loss_likely"], inputs["loss_max"]
    out = []
    for _ in range(iterations):
        events = _poisson(rnd, _pert(rnd, f_min, f_mode, f_max))
        out.append(sum(_pert(rnd, l_min, l_mode, l_max) for _ in range(events)))
    out.sort()
    return out


def _percentile(values, p):
    if not values:
        return 0.0
    k = min(len(values) - 1, max(0, int(math.ceil(p / 100 * len(values))) - 1))
    return values[k]


def _inputs(body):
    keys = ("freq_min", "freq_likely", "freq_max", "loss_min", "loss_likely", "loss_max")
    try:
        values = {k: float(body.get(k)) for k in keys}
    except (TypeError, ValueError):
        raise crud.Invalid("Sıklık ve kayıp tahminlerinin üçü de sayı olmalı") from None
    if any(v < 0 for v in values.values()):
        raise crud.Invalid("Tahminler negatif olamaz")
    for a, b, c in (("freq_min", "freq_likely", "freq_max"), ("loss_min", "loss_likely", "loss_max")):
        if not values[a] <= values[b] <= values[c]:
            raise crud.Invalid("En az ≤ en olası ≤ en çok olmalı")
    if values["freq_max"] > 365:
        raise crud.Invalid("Yıllık olay sıklığı en çok 365 olabilir")
    return values


def quantify(c):
    authz.require_human(c.principal)
    risks = RESOURCES["supplier_risks"]
    authz.check(c.principal, risks, "write")
    risk = crud.get(c.db, risks, c.params["id"])
    crud.check_scope(c.db, risks, c.principal, risk)
    inputs = _inputs(c.body)
    iterations = iterations_of(c.db)
    seed = int(hashlib.sha256(json.dumps([risk["id"], inputs], sort_keys=True).encode()).hexdigest()[:12], 16)
    losses = simulate(inputs, iterations, seed)
    mean = sum(losses) / len(losses)
    top = losses[-1] or 1
    curve = []                       # kayıp aşım eğrisi: eşik → yıllık aşılma olasılığı
    for i in range(21):
        threshold = top * i / 20
        exceed = sum(1 for v in losses if v > threshold) / len(losses)
        curve.append([round(threshold, 2), round(exceed, 4)])
    result = {"mean_loss": round(mean, 2), "p50": round(_percentile(losses, 50), 2), "p90": round(_percentile(losses, 90), 2),
              "p95": round(_percentile(losses, 95), 2), "p99": round(_percentile(losses, 99), 2),
              "zero_share": round(sum(1 for v in losses if v == 0) / len(losses), 4)}
    run_id = c.db.execute("INSERT INTO tdr_risk_quant_runs (risk_id, inputs_json, iterations, mean_loss, p50, p90, p95, p99, "
                          "zero_share, curve_json, created_by, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                          (risk["id"], json.dumps(inputs), iterations, result["mean_loss"], result["p50"], result["p90"],
                           result["p95"], result["p99"], result["zero_share"], json.dumps(curve), c.principal.username,
                           utcnow())).lastrowid
    c.db.execute("UPDATE tdr_supplier_risks SET ale=?, quantified_at=? WHERE id=?", (result["mean_loss"], utcnow(), risk["id"]))
    audit.log(c.db, c.principal, "QUANTIFY", "supplier_risks", risk["id"], {"inputs": inputs, **result})
    return 201, {"id": run_id, "risk_id": risk["id"], "inputs": inputs, "iterations": iterations, **result, "curve": curve}


def iterations_of(db):
    """Benzetim sayısı; geçersiz veya eski kayıtlı değer 500 üretmez, 1.000–50.000 aralığına çekilir (RSK-AN-49)."""
    try:
        value = int(policy(db, "quant.iterations", 10000))
    except (TypeError, ValueError):
        value = 10000
    return max(1000, min(value, 50000))


def quant_latest(c):
    authz.check(c.principal, RESOURCES["supplier_risks"], "read")
    run = one(c.db, "SELECT * FROM tdr_risk_quant_runs WHERE risk_id=? ORDER BY id DESC LIMIT 1", (c.params["id"],))
    if not run:
        return {"run": None}
    run["inputs"] = json.loads(run.pop("inputs_json"))
    run["curve"] = json.loads(run.pop("curve_json"))
    return {"run": run}


@lru_cache(maxsize=128)
def _portfolio_sample(run_id, inputs_json, years):
    """Bir analiz çalıştırmasının portföy örneklemi (sıralı yıllık kayıplar). Çalıştırma değiştirilemez kayıt olduğundan
    sonuç süreç içinde saklanır; tohum çalıştırmaya bağlıdır, panodaki sırası değişse de örneklem aynı kalır."""
    seed = int(hashlib.sha256(json.dumps([run_id, inputs_json, years]).encode()).hexdigest()[:12], 16)
    return tuple(simulate(json.loads(inputs_json), years, seed))


def _cause_groups(db, app, risks):
    """Ortak nedeni paylaşan riskleri gruplar: aynı tedarikçi, aynı süreç veya (CMDB açıksa) aynı CI. Dönüş: grup no listesi."""
    parent = list(range(len(risks)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    keys = {}
    cis = {}
    if app.enabled("cmdb") and risks:
        marks = ",".join("?" * len(risks))
        for row in rows(db, f"SELECT risk_id, ci_id FROM tdr_risk_cis WHERE risk_id IN ({marks})", [r["risk_id"] for r in risks]):
            cis.setdefault(row["risk_id"], []).append(row["ci_id"])
    for i, r in enumerate(risks):
        causes = [("supplier", r["supplier_id"]), ("process", r["process_id"])] + [("ci", ci) for ci in cis.get(r["risk_id"], [])]
        for key in causes:
            if key[1] is None:
                continue
            if key in keys:
                parent[find(i)] = find(keys[key])
            else:
                keys[key] = i
    return [find(i) for i in range(len(risks))]


def quant_summary(c):
    """Nicelleştirilmiş riskler: en yüksek beklenen yıllık kayıp ve portföy benzetimi.

    Portföy iki varsayımla verilir (RSK-AN-48): bağımsız (riskler birbirinden bağımsız gerçekleşir) ve ortak neden
    (aynı tedarikçi, süreç veya CI'ı paylaşan riskler aynı yıllarda birlikte kötüleşir; gruplar kendi aralarında
    bağımsız). Ortalama iki varsayımda aynıdır; kuyruk (%90, %95) ortak neden varsayımında yükselir. Kapsam: portföye
    giren, nicel analizi olup dışarıda kalan ve nicel analizi olmayan açık risk sayıları."""
    authz.check(c.principal, RESOURCES["supplier_risks"], "read")
    from .risks import overview_filter          # Risk Panosu süzgeci (RSK-AN-52, K-060)
    where, params = overview_filter(c.query)
    scope = "".join(f" AND {w}" for w in where)
    latest = rows(c.db, f"""SELECT q.* , r.code, r.title, r.company_id, r.risk_level, r.supplier_id, r.process_id
        FROM tdr_risk_quant_runs q JOIN tdr_supplier_risks r ON r.id=q.risk_id WHERE r.status IN ('open','in_treatment','accepted')
        AND q.id=(SELECT MAX(id) FROM tdr_risk_quant_runs q2 WHERE q2.risk_id=q.risk_id){scope}
        ORDER BY q.mean_loss DESC, q.risk_id""", params)
    open_risks = one(c.db, "SELECT COUNT(*) AS n FROM tdr_supplier_risks r WHERE r.status IN ('open','in_treatment','accepted')"
                           + scope, params)["n"]
    try:
        limit = max(1, min(int(policy(c.db, "quant.portfolio_max", PORTFOLIO_MAX)), 100))
    except (TypeError, ValueError):
        limit = PORTFOLIO_MAX
    chosen, rest = latest[:limit], latest[limit:]
    coverage = {"open_risks": open_risks, "quantified": len(latest), "included": len(chosen), "limit": limit,
                "excluded_quantified": len(rest), "excluded_mean_loss": round(sum(float(r["mean_loss"]) for r in rest), 2),
                "unquantified": max(0, open_risks - len(latest))}
    if not latest:
        return {"risks": [], "portfolio": None, "coverage": coverage}
    years = 4000
    independent, common = [0.0] * years, [0.0] * years
    groups = _cause_groups(c.db, c.app, chosen)
    orders = {}
    for i, run in enumerate(chosen):
        losses = _portfolio_sample(run["id"], run["inputs_json"], years)              # sıralı yıllık kayıplar
        shuffled = list(losses)
        random.Random(i).shuffle(shuffled)   # nosec B311 - bağımsız riskleri birleştirmek için karıştırma
        independent = [a + b for a, b in zip(independent, shuffled)]
        if groups[i] not in orders:          # grubun ortak "kötü yıl" sırası: aynı gruptaki riskler aynı sıradan çekilir
            order = list(range(years))
            random.Random(100003 + groups[i]).shuffle(order)      # nosec B311
            orders[groups[i]] = order
        order = orders[groups[i]]
        common = [a + losses[order[k]] for k, a in enumerate(common)]
    independent.sort()
    common.sort()
    sizes = {}
    for g in groups:
        sizes[g] = sizes.get(g, 0) + 1
    portfolio = {"mean": round(sum(independent) / years, 2), "p50": round(_percentile(independent, 50), 2),
                 "p90": round(_percentile(independent, 90), 2), "p95": round(_percentile(independent, 95), 2),
                 "risks": len(chosen),
                 "common_cause": {"mean": round(sum(common) / years, 2), "p50": round(_percentile(common, 50), 2),
                                  "p90": round(_percentile(common, 90), 2), "p95": round(_percentile(common, 95), 2),
                                  "groups": sum(1 for n in sizes.values() if n > 1),
                                  "linked_risks": sum(n for n in sizes.values() if n > 1)}}
    since = (date.today() - timedelta(days=365)).isoformat()
    loss_scope, loss_params = "", [since]          # kayıp olayının kendi şirket/birim alanı; kategori bağlı riskten
    for key in ("company_id", "org_unit_id"):
        if c.query.get(key):
            loss_scope += f" AND l.{key}=?"
            loss_params.append(int(c.query[key]))
    if c.query.get("category"):
        loss_scope += " AND l.risk_id IN (SELECT id FROM tdr_supplier_risks WHERE category=?)"
        loss_params.append(c.query["category"])
    losses_actual = one(c.db, "SELECT COALESCE(SUM(l.net_loss_try),0) AS s FROM tdr_loss_events l WHERE l.occurred_on >= ?"
                        + loss_scope, loss_params)["s"]
    missing_rate = one(c.db, "SELECT COUNT(*) AS n FROM tdr_loss_events l WHERE l.net_loss_try IS NULL AND l.occurred_on >= ?"
                       + loss_scope, loss_params)["n"]
    return {"risks": [{k: r[k] for k in ("risk_id", "code", "title", "risk_level", "mean_loss", "p90", "p95", "created_at")}
                      for r in latest[:10]], "portfolio": portfolio, "coverage": coverage,
            "actual_losses_12m": float(losses_actual or 0), "losses_without_rate": missing_rate}


def register(app):
    app.route("GET", API + "/privacy_breaches/open", breaches_open)
    app.route("GET", API + "/privacy_breaches/{id}/context", breach_context)
    app.route("POST", API + "/rcsa_campaigns/{id}/launch", rcsa_launch)
    app.route("POST", API + "/rcsa_campaigns/{id}/close", rcsa_close)
    app.route("GET", API + "/rcsa_campaigns/{id}/context", rcsa_context)
    app.route("POST", API + "/rcsa_items/{id}/respond", rcsa_respond)
    app.route("POST", API + "/rcsa_items/{id}/finding", rcsa_finding)
    app.route("POST", API + "/supplier_risks/{id}/quantify", quantify)
    app.route("GET", API + "/supplier_risks/{id}/quant", quant_latest)
    app.route("GET", API + "/risks/quant-summary", quant_summary)


def seed(db):
    for code, (value, description) in DEFAULT_POLICIES.items():
        db.execute("INSERT INTO tdr_policies (code, value_json, description) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                   (code, json.dumps(value), description))
    # RSK-AN-43 öncesi TL kayıtların TL karşılığı (kur 1); döviz cinsinden eski kayıt kur girilene kadar toplama girmez
    db.execute("UPDATE tdr_loss_events SET fx_rate=1, net_loss_try=net_loss WHERE net_loss_try IS NULL AND currency='TRY' "
               "AND net_loss IS NOT NULL")
    # RSK-AN-36 öncesi kalemden açılan bulgu, denetim izinden kaleme bağlanır (ilk bulgu)
    for row in rows(db, "SELECT object_id, changes_json FROM tdr_audit_log WHERE object_type='findings' AND method='CREATE' "
                        "AND changes_json LIKE ? ORDER BY id", ('%"rcsa_item"%',)):
        try:
            item = json.loads(row["changes_json"]).get("rcsa_item")
            finding = int(row["object_id"])
        except (TypeError, ValueError, AttributeError):
            continue
        if type(item) is int:
            db.execute("UPDATE tdr_rcsa_items SET finding_id=? WHERE id=? AND finding_id IS NULL", (finding, item))
