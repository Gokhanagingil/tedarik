"""Uyum (GRC): KS GRC'nin (control@7720f4b) iş modeli bu altyapıda. K-015.

Kavramlar ve KS GRC karşılıkları
- Çerçeve: standart (standards) → madde (clauses, hiyerarşik, uygulanabilirlik bildirimi/SoA alanlarıyla),
  süreç (processes), kontrol hedefi (objectives), doküman (documents).
- Kontrol (controls): manuel veya otomatik; yaklaşım, sıklık, kritiklik, test yöntemi, beklenen sonuç.
  Kontrol ↔ madde / süreç / hedef / risk / doküman eşlemeleri ayrı bağlantı tablolarındadır.
- Kontrol çalışması (executions): değiştirilemez. Kontrol tanımı ve eşlemeleri o anki haliyle
  `definition_json` içinde dondurulur; kaynak bilgisi `provenance_json` içindedir; bağlı kanıtların sürümü ve
  SHA-256 özeti ayrı ve değiştirilemez satırlarda saklanır (KS GRC execution_service).
  Kurallar: aktif kontrol; sonuçlandırılmış denetime çalışma eklenemez; zaman saat dilimli ve gelecekte değil;
  veri toplama eksik/hatalıysa (collection_status partial/error) sonuç yalnızca "belirsiz" olabilir;
  MCP yalnızca otomatik kontrole "mcp" kaynaklı sonuç yazar; başarısız sonuç bulgu açar.
- İç otomatik kontroller (bu altyapıya özgü): kontrolün `automation` alanı portal verisi üzerinde tanımlı bir
  kuralı seçer (ör. kritik tedarikçi değerlendirmeleri zamanında mı). Çalıştırma, sorgu sonucunun özetini
  kanıt olarak saklar. Aynı kontrol için açık otomatik bulgu varsa yenisi açılmaz, tekrar sayısı artar.
- Denetim (audits): kapsam standart + madde seçimidir; her standart için en az bir madde (başlarken).
  Denetim tamamlanınca planlanan kontrol listesi dondurulur (audit_plan); sonuçlandırılmış denetim yeniden
  açılamaz, kapsamı değişmez. Eşzamanlı kapsam düzenlemesi `expected_revision` ile korunur.
- Kanıt (evidence): dosya sürümleri değiştirilemez; içerik veritabanında (yedekle birlikte taşınır), her
  indirmede SHA-256 yeniden doğrulanır. Dosya imzası ve arşiv bombası denetimi KS GRC ile aynıdır.
- Bulgu (findings) ve düzeltici faaliyet (grc_actions, DÖF): faaliyet "doğrulama" aşamasından geçer; etkinliği
  faaliyet sahibinden farklı bir Yönetici veya Denetçi doğrular. Açık faaliyeti olan bulgu kapanmaz.
- Uyum göstergesi (compliance): KS GRC ile aynı anlam. Her kontrolün en son çalışması sayılır; denetim
  seçiliyse yalnızca o denetimin çalışmaları. Tamamlanma belirsiz/uygulanamaz sonucu saymaz. Sertifikasyon
  kararı değildir.
"""
import hashlib
import json
import mimetypes
import re
from datetime import date, datetime, timedelta, timezone

from .. import audit, auth as authz, crud, files
from ..db import one, rows, utcnow
from ..http import API, MAX_UPLOAD_BODY, Raw, guard_readonly
from ..labels import choice
from ..schema import RESOURCES, Resource, fk
from .core import POLICY_RULES, PROCESSES, _bool_rule, policy, supplier_units
from .firms import supplier_only
from .grc_library import link_rules

M = "grc"
REQUIRES = ("risks", "documents")
LIBRARY = {"ADMIN"}                                       # çerçeve ve kontrol kütüphanesi
ASSURANCE = {"ADMIN", "AUDITOR"}                          # denetim, test sonucu, bulgu
CONTRIBUTORS = {"ADMIN", "AUDITOR", "SUPPLIER_MANAGER", "UNIT_USER"}   # kanıt ve düzeltici faaliyet
RESULTS = ("pass", "fail", "inconclusive", "not_applicable")
FREQUENCY_DAYS = {"continuous": 1, "daily": 1, "weekly": 7, "monthly": 31, "quarterly": 92, "semiannual": 183,
                  "yearly": 366, "on_demand": None}
CLOSED_AUDIT = ("completed", "closed", "cancelled")
DISCLAIMER = "Kontrol ve kanıta dayalı ön gösterge; sertifikasyon veya standart uygunluğu kararı değildir."

STANDARDS = Resource("standards", "Standartlar", {
    "code": "TEXT NOT NULL", "name": "TEXT NOT NULL", "version": "TEXT", "issuer": "TEXT", "description": "TEXT",
    "active": "INTEGER NOT NULL DEFAULT 1", "library_key": "TEXT", "license": "TEXT", "language": "TEXT",
    "source_url": "TEXT", "source_sha256": "TEXT", "published": "DATE", "installed_at": "TIMESTAMP",
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, unique=(("code", "version"),), write_roles=LIBRARY,
    readonly=("library_key", "source_sha256", "installed_at"))

CLAUSE_TYPES = ("family", "control", "enhancement", "function", "category", "subcategory", "clause", "annex",
                "requirement", "article")
CLAUSES = Resource("clauses", "Maddeler", {
    "standard_id": fk("standards"), "code": "TEXT NOT NULL", "title": "TEXT NOT NULL",
    "parent_id": fk("clauses", False), "clause_type": "TEXT", "description": "TEXT", "guidance": "TEXT",
    "assessment": "TEXT", "tags": "TEXT", "position": "INTEGER", "applicable": "INTEGER NOT NULL DEFAULT 1",
    "justification": "TEXT",
    "inclusion_justification": "TEXT"},   # DNT-AN-38 (K-068): SoA'da maddenin neden dahil edildiği
    module=M, unique=(("standard_id", "code"),), search=("code", "title"), write_roles=LIBRARY,
    indexes=(("standard_id", "position"),), enums={"clause_type": CLAUSE_TYPES})

# Standartlar arası madde ilişkisi (çapraz eşleme, K-023). Yön: from → to. Küme ilişkisi NIST IR 8477 anlamında:
# equivalent (aynı gereksinim), subset (from, to'nun alt kümesi: from ihlali to'yu da ihlal eder), superset,
# intersects (kısmen örtüşür), related (ilgili, bilgi amaçlı). Silinmez; yanlış ilişki pasifleştirilir.
CLAUSE_LINKS = Resource("clause_links", "Madde İlişkileri", {
    "from_clause_id": fk("clauses", cascade=True), "to_clause_id": fk("clauses", cascade=True),
    "relation": "TEXT NOT NULL DEFAULT 'intersects'", "source": "TEXT NOT NULL DEFAULT 'manual'",
    "rationale": "TEXT", "active": "INTEGER NOT NULL DEFAULT 1", "created_by": "TEXT",
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, unique=(("from_clause_id", "to_clause_id"),), search=("rationale",), write_roles=LIBRARY,
    readonly=("created_by",), indexes=(("to_clause_id",),),
    enums={"relation": ("equivalent", "subset", "superset", "intersects", "related"),
           "source": ("official", "crosswalk", "manual", "suggested")})

OBJECTIVES = Resource("objectives", "Kontrol Hedefleri", {
    "code": "TEXT NOT NULL UNIQUE", "name": "TEXT NOT NULL", "description": "TEXT",
    "process_id": fk("processes", False), "owner": "TEXT"},
    module=M, code_prefix="KHD", write_roles=LIBRARY)

CONTROLS = Resource("controls", "Kontroller", {
    "code": "TEXT NOT NULL UNIQUE", "name": "TEXT NOT NULL", "description": "TEXT",
    "execution_mode": "TEXT NOT NULL DEFAULT 'manual'", "nature": "TEXT NOT NULL DEFAULT 'detective'",
    "frequency": "TEXT NOT NULL DEFAULT 'on_demand'", "test_frequency": "TEXT",
    "criticality": "TEXT NOT NULL DEFAULT 'medium'",
    "method_type": "TEXT NOT NULL DEFAULT 'inspection'", "method": "TEXT", "expected_result": "TEXT",
    "owner": "TEXT", "org_unit_id": fk("org_units", False), "automation": "TEXT",
    "performer": "TEXT", "task_trigger": "TEXT NOT NULL DEFAULT 'none'", "task_start": "DATE",
    "task_due_days": "INTEGER NOT NULL DEFAULT 0", "task_condition": "TEXT",
    "active": "INTEGER NOT NULL DEFAULT 1", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="KTL", write_roles=LIBRARY, machine="r",
    enums={"execution_mode": ("manual", "automatic"), "task_trigger": ("none", "schedule", "event"),
           "nature": ("preventive", "detective", "corrective", "directive", "compensating"),
           "frequency": tuple(FREQUENCY_DAYS), "test_frequency": tuple(FREQUENCY_DAYS),
           "criticality": ("low", "medium", "high", "critical"),
           "method_type": ("query", "sampling", "inspection", "interview", "observation")})

LINKS = {   # kontrol eşlemeleri: istek anahtarı -> (tablo kaynağı, hedef sütun, hedef kaynak)
    "clauses": ("control_clauses", "clause_id", "clauses"),
    "processes": ("control_processes", "process_id", "processes"),
    "objectives": ("control_objectives", "objective_id", "objectives"),
    "risks": ("control_risks", "risk_id", "supplier_risks"),
    "documents": ("control_documents", "document_id", "documents"),
}
for _name, (_table, _col, _target) in LINKS.items():
    Resource(_table, "Kontrol eşlemesi", {"control_id": fk("controls", cascade=True), _col: fk(_target, cascade=True)},
             module=M, unique=(("control_id", _col),), api=(), search=())

Resource("objective_risks", "Kontrol hedefinin ele aldığı riskler", {
    "objective_id": fk("objectives", cascade=True), "risk_id": fk("supplier_risks", cascade=True)},
    module=M, unique=(("objective_id", "risk_id"),), api=(), search=())

Resource("document_clauses", "Dokümanın karşıladığı maddeler", {
    "document_id": fk("documents", cascade=True), "clause_id": fk("clauses", cascade=True)},
    module=M, unique=(("document_id", "clause_id"),), api=(), search=())

AUDITS = Resource("audits", "Denetimler", {
    "code": "TEXT UNIQUE", "name": "TEXT NOT NULL", "kind": "TEXT NOT NULL DEFAULT 'internal'",
    "supplier_id": fk("suppliers", False), "company_id": fk("companies", False), "audit_objective": "TEXT",
    "scope": "TEXT",
    "planned_start": "DATE", "planned_end": "DATE", "actual_start": "DATE", "actual_end": "DATE",
    "lead_auditor": "TEXT", "auditors": "TEXT", "auditees": "TEXT", "status": "TEXT NOT NULL DEFAULT 'planned'",
    "conclusion": "TEXT", "opinion": "TEXT", "executive_summary": "TEXT", "revision": "INTEGER NOT NULL DEFAULT 0",
    "untested_reason": "TEXT",       # DNT-AN-10: test edilmeyen planlı kontrollerin gerekçesi (kapsam sınırlaması)
    "plan_captured_at": "TIMESTAMP", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="DNT", code_yearly=True, write_roles=ASSURANCE, api=("list", "get"), readonly=("revision", "plan_captured_at"),
    enums={"kind": ("internal", "external", "certification", "supplier"),
           "status": ("planned", "in_progress", "completed", "closed", "cancelled"),
           "opinion": ("effective", "partially_effective", "ineffective")})
Resource("audit_standards", "Denetim standardı", {"audit_id": fk("audits", cascade=True), "standard_id": fk("standards")},
         module=M, unique=(("audit_id", "standard_id"),), api=(), search=())
Resource("audit_clauses", "Denetim maddesi", {"audit_id": fk("audits", cascade=True), "clause_id": fk("clauses")},
         module=M, unique=(("audit_id", "clause_id"),), api=(), search=())
Resource("audit_processes", "Denetlenen süreç", {"audit_id": fk("audits", cascade=True), "process_id": fk("processes")},
         module=M, unique=(("audit_id", "process_id"),), api=(), search=())   # ISO 9001 9.2: süreç bazlı denetim programı
# DNT-AN-08: sonuçlandırılmış denetimin alanları kilitlidir; düzeltme gerekçeli ayrı işlemdir ve değişmez kayıt bırakır
AUDIT_CORRECTIONS = Resource("audit_corrections", "Denetim düzeltmeleri", {
    "audit_id": fk("audits"), "corrected_at": "TIMESTAMP NOT NULL", "corrected_by": "TEXT NOT NULL",
    "reason": "TEXT NOT NULL", "changes_json": "TEXT NOT NULL"},
    module=M, api=(), search=(), immutable=True)
CORRECTABLE_AUDIT_FIELDS = ("name", "audit_objective", "actual_start", "actual_end", "lead_auditor", "auditors",
                            "auditees", "conclusion", "opinion", "executive_summary", "untested_reason")
Resource("audit_plan", "Dondurulmuş denetim planı", {
    "audit_id": fk("audits"), "clause_id": fk("clauses"), "control_id": fk("controls")},
    module=M, unique=(("audit_id", "clause_id", "control_id"),), api=(), search=(), immutable=True)

EVIDENCE = Resource("evidence", "Kanıtlar", {
    "code": "TEXT UNIQUE", "title": "TEXT NOT NULL", "description": "TEXT", "reference_url": "TEXT",
    "source": "TEXT NOT NULL DEFAULT 'manual'", "confidentiality": "TEXT NOT NULL DEFAULT 'internal'",
    "status": "TEXT NOT NULL DEFAULT 'current'", "period_start": "DATE", "period_end": "DATE", "expires_at": "DATE",
    "supplier_id": fk("suppliers", False), "org_unit_id": fk("org_units", False),
    "file_name": "TEXT", "file_size": "INTEGER", "mime_type": "TEXT", "hash_sha256": "TEXT",
    "current_version": "INTEGER", "created_by": "TEXT",
    "external_visible": "INTEGER NOT NULL DEFAULT 0",   # DNT-AN-22 (K-068): kısıtlı kanıt dış denetçiye açık mı
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="KNT", code_yearly=True, search=("code", "title"), write_roles=CONTRIBUTORS, machine="r",
    readonly=("file_name", "file_size", "mime_type", "hash_sha256", "current_version", "created_by", "external_visible"),
    enums={"source": ("manual", "mcp", "system"), "confidentiality": ("internal", "confidential", "restricted"),
           "status": ("current", "expired", "archived")})
FILES = Resource("evidence_files", "Kanıt Dosya Sürümleri", {
    "evidence_id": fk("evidence"), "version": "INTEGER NOT NULL", "file_name": "TEXT NOT NULL",
    "file_size": "INTEGER NOT NULL", "mime_type": "TEXT NOT NULL", "sha256": "TEXT NOT NULL",
    "uploaded_by": "TEXT NOT NULL", "uploaded_at": "TIMESTAMP NOT NULL"},
    module=M, unique=(("evidence_id", "version"),), api=("list",), search=("file_name",), immutable=True)
Resource("evidence_blobs", "Kanıt dosya içeriği", {"file_id": fk("evidence_files"), "content": "BLOB NOT NULL"},
         module=M, unique=(("file_id",),), api=(), search=(), immutable=True)
EVIDENCE_LINKS = {
    "controls": ("evidence_controls", "control_id", "controls"),
    "audits": ("evidence_audits", "audit_id", "audits"),
    "clauses": ("evidence_clauses", "clause_id", "clauses"),
}
for _name, (_table, _col, _target) in EVIDENCE_LINKS.items():
    Resource(_table, "Kanıt bağlantısı", {"evidence_id": fk("evidence", cascade=True), _col: fk(_target, cascade=True)},
             module=M, unique=(("evidence_id", _col),), api=(), search=())

EXECUTIONS = Resource("executions", "Kontrol Sonuçları", {
    "control_id": fk("controls"), "audit_id": fk("audits", False), "status": "TEXT NOT NULL",
    "source": "TEXT NOT NULL DEFAULT 'manual'", "details": "TEXT", "sample_size": "INTEGER", "exceptions": "INTEGER",
    "executed_at": "TIMESTAMP NOT NULL", "recorded_at": "TIMESTAMP NOT NULL", "recorded_by": "TEXT NOT NULL",
    "definition_json": "TEXT NOT NULL", "provenance_json": "TEXT NOT NULL",
    "design_result": "TEXT"},             # KNT-AN-08 (K-067): tasarım değerlendirmesi; status işleyiş testidir
    module=M, api=("list", "get"), search=("details",), write_roles=ASSURANCE, machine="r", immutable=True,
    indexes=(("control_id", "executed_at"),),
    # KNT-AN-21 (K-067): veri kalitesi kuralının sonucu ayrı kaynaktır (birinci hat ölçümü, denetçi testi değil)
    enums={"status": RESULTS, "source": ("manual", "mcp", "system", "data_quality"),
           "design_result": ("effective", "deficient", "not_assessed")})
Resource("execution_evidence", "Çalışmaya bağlı kanıt sürümleri", {
    "execution_id": fk("executions"), "evidence_id": fk("evidence"), "version": "INTEGER", "sha256": "TEXT",
    "file_name": "TEXT"},
    module=M, unique=(("execution_id", "evidence_id"),), api=("list",), search=(), immutable=True)

FINDINGS = Resource("findings", "Bulgular", {
    "code": "TEXT UNIQUE", "title": "TEXT NOT NULL", "control_id": fk("controls", False),
    "execution_id": fk("executions", False), "audit_id": fk("audits", False), "supplier_id": fk("suppliers", False),
    "source": "TEXT NOT NULL DEFAULT 'audit'", "clause_id": fk("clauses", False), "process_id": fk("processes", False),
    "risk_id": fk("supplier_risks", False), "company_id": fk("companies", False),
    "description": "TEXT", "severity": "TEXT NOT NULL DEFAULT 'medium'", "status": "TEXT NOT NULL DEFAULT 'open'",
    "owner": "TEXT", "due_date": "DATE", "root_cause": "TEXT", "closure_note": "TEXT", "no_action_reason": "TEXT",
    "reopen_reason": "TEXT",          # DNT-AN-28: son yeniden açma gerekçesi; kapanış notunun üzerine yazılmaz
    "recurrence": "INTEGER NOT NULL DEFAULT 1", "last_seen_at": "TIMESTAMP", "closed_at": "TIMESTAMP",
    "response_status": "TEXT", "management_response": "TEXT", "response_due": "DATE", "responded_by": "TEXT",
    "responded_at": "TIMESTAMP",
    # DNT-AN-27 (K-068): "Katılmıyor" yanıtı Yöneticinin kararına yükselir (bulgu sürdürülür veya risk kabul edilir)
    "escalation_status": "TEXT", "escalation_note": "TEXT", "escalation_by": "TEXT", "escalation_at": "TIMESTAMP",
    "created_by": "TEXT", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="BLG", code_yearly=True, search=("code", "title"), write_roles=ASSURANCE,
    readonly=("execution_id", "recurrence", "last_seen_at", "closed_at", "created_by", "response_status",
              "management_response", "responded_by", "responded_at", "escalation_status", "escalation_note",
              "escalation_by", "escalation_at"),
    enums={"severity": ("low", "medium", "high", "critical"),
           "response_status": ("pending", "agreed", "partially_agreed", "disagreed"),
           "escalation_status": ("pending", "maintained", "risk_accepted"),
           "status": ("open", "in_progress", "closed", "accepted"),
           "source": ("audit", "control_test", "exercise", "self_assessment", "external", "incident", "data_quality",
                      "control_task")})
# DNT-AN-28: kapanış, risk kabulü ve yeniden açılış ayrı ve değişmez kayıt bırakır (önceki kapanış notu kaybolmaz)
FINDING_HISTORY = Resource("finding_history", "Bulgu kapanış geçmişi", {
    "finding_id": fk("findings"), "from_status": "TEXT NOT NULL", "to_status": "TEXT NOT NULL", "note": "TEXT",
    "no_action_reason": "TEXT", "changed_by": "TEXT NOT NULL", "changed_at": "TIMESTAMP NOT NULL"},
    module=M, api=(), search=(), immutable=True)

ACTIONS = Resource("grc_actions", "Düzeltici Faaliyetler", {
    "code": "TEXT UNIQUE", "title": "TEXT NOT NULL", "finding_id": fk("findings", False),
    "control_id": fk("controls", False), "description": "TEXT", "owner": "TEXT NOT NULL",
    "org_unit_id": fk("org_units", False), "due_date": "DATE NOT NULL", "priority": "TEXT NOT NULL DEFAULT 'medium'",
    "status": "TEXT NOT NULL DEFAULT 'open'", "resolution": "TEXT", "verified_by": "TEXT",
    "verification_note": "TEXT", "closed_at": "TIMESTAMP", "external_id": "TEXT", "external_number": "TEXT",
    "external_status": "TEXT", "external_synced_at": "TIMESTAMP",
    # DNT-AN-31/32 (K-068): faaliyet türü (ISO 9001 md. 10.2.1), etkinlik kontrol tarihi, doğrulamada yeniden test
    # sonucu ve doğrulamadan iade gerekçesi
    "action_type": "TEXT NOT NULL DEFAULT 'corrective'", "effectiveness_due": "DATE",
    "verification_execution_id": fk("executions", False), "return_note": "TEXT",
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="DOF", code_yearly=True, search=("code", "title", "external_number"), write_roles=CONTRIBUTORS,
    readonly=("verified_by", "closed_at", "external_id", "external_number", "external_status", "external_synced_at",
              "return_note"),
    enums={"priority": ("low", "medium", "high", "critical"), "action_type": ("correction", "corrective", "preventive"),
           "status": ("open", "in_progress", "validation", "completed", "cancelled")})


# ------------------------------------------------------------------ kurallar ve kapsam

def _date(value, label):
    if value in (None, ""):
        return None
    try:
        if date.fromisoformat(value).isoformat() != value:
            raise ValueError
    except (TypeError, ValueError):
        raise crud.Invalid(f"{label} geçerli bir YYYY-AA-GG tarihi olmalı") from None
    return value


def _control_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    if merged.get("automation") and merged["automation"] not in AUTOMATIONS:
        raise crud.Invalid("Tanımsız otomatik kural: " + str(merged["automation"]))
    if merged.get("automation") and merged.get("execution_mode") != "automatic":
        raise crud.Invalid("İç otomatik kural yalnızca otomatik kontrolde seçilir")
    _tasks.control_rules(db, merged)
    _tasks.person_rules(db, data, current, principal)          # KNT-AN-06 (K-067)


def _clause_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    if merged.get("parent_id"):
        parent = crud.get(db, CLAUSES, merged["parent_id"])
        if parent["standard_id"] != merged["standard_id"] or (current and parent["id"] == current["id"]):
            raise crud.Invalid("Üst madde aynı standarda ait başka bir madde olmalı")
    if merged.get("applicable") == 0 and not (merged.get("justification") or "").strip():
        raise crud.Invalid("Uygulanabilir olmayan madde için gerekçe yazın (uygulanabilirlik bildirimi)")


def _evidence_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    for key, label in (("period_start", "Dönem başlangıcı"), ("period_end", "Dönem bitişi"),
                       ("expires_at", "Geçerlilik sonu")):
        _date(merged.get(key), label)
    if merged.get("period_start") and merged.get("period_end") and merged["period_end"] < merged["period_start"]:
        raise crud.Invalid("Kanıt dönem bitişi başlangıçtan önce olamaz")
    if merged.get("reference_url") and not re.match(r"^https?://", merged["reference_url"]):
        raise crud.Invalid("Referans bağlantısı http:// veya https:// ile başlamalı")
    if current is None:
        data.setdefault("created_by", principal.username if principal else "system")
        if principal and principal.role == "MACHINE":
            data["source"] = "mcp"


def _evidence_scope(db, record):
    units = {record.get("org_unit_id")}
    if record.get("supplier_id"):
        units |= supplier_units(db, record["supplier_id"])
    return units


def closure_needs_reason(db, finding_id, severity):
    """DNT-AN-24: politikadaki önemde ve tamamlanmış (etkinliği doğrulanmış) DÖF'ü olmayan bulgu gerekçeyle kapanır."""
    levels = policy(db, "finding.closure_requires_action", ["high", "critical"])
    if not isinstance(levels, list) or severity not in levels:
        return False
    return not one(db, "SELECT COUNT(*) AS n FROM tdr_grc_actions WHERE finding_id=? AND status='completed'",
                   (finding_id,))["n"]


def _finding_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    _date(merged.get("due_date"), "Hedef tarih")
    # DNT-AN-23: kayıt açılırken, önem/durum/tarih değişirken birleşik kayıtta denetlenir (eski kayıtta ilgisiz
    # güncelleme, ör. yönetim yanıtı, engellenmez)
    if merged.get("severity") in ("high", "critical") and (merged.get("status") or "open") in ("open", "in_progress") \
            and not merged.get("due_date") and (current is None or {"due_date", "severity", "status"} & set(data)):
        raise crud.Invalid("Yüksek ve kritik bulguda hedef tarih boş bırakılamaz")
    target = data.get("status") if data.get("status") and data["status"] != (current or {}).get("status") else None
    reopening = current is not None and target in ("open", "in_progress") and current["status"] in ("closed", "accepted")
    if "reopen_reason" in data and not reopening:          # DNT-AN-28: gerekçe yalnızca yeniden açılışta yazılır
        if (data.get("reopen_reason") or "").strip() and str(data["reopen_reason"]) != str((current or {}).get("reopen_reason")):
            raise crud.Invalid("Yeniden açma gerekçesi yalnızca kapalı veya kabul edilmiş bulgu yeniden açılırken yazılır")
        data.pop("reopen_reason")
    if current is None:
        data.setdefault("created_by", principal.username if principal else "system")
        data.setdefault("last_seen_at", utcnow())
        return
    if target:
        if reopening:
            reason = (data.get("reopen_reason") or "").strip()
            if len(reason) < 10:
                raise crud.Invalid("Bulguyu yeniden açarken yeniden açma gerekçesini yazın (en az 10 karakter); "
                                   "önceki kapanış notu kapanış geçmişinde korunur")
            if "closure_note" in data and str(data["closure_note"] or "") != str(current.get("closure_note") or ""):
                raise crud.Invalid("Yeniden açarken kapanış notu değiştirilmez; gerekçeyi yeniden açma gerekçesine yazın")
            data["reopen_reason"] = reason
            data["closure_note"] = None
            data["closed_at"] = None
            data["no_action_reason"] = None
            _finding_history(db, current, target, reason, None, principal)
        if target == "closed":
            if not (merged.get("closure_note") or "").strip():
                raise crud.Invalid("Bulguyu kapatmak için kapanış notu gerekli")
            pending = one(db, "SELECT COUNT(*) AS n FROM tdr_grc_actions WHERE finding_id=? AND status NOT IN "
                              "('completed','cancelled')", (current["id"],))["n"]
            if pending:
                raise crud.Conflict(f"Bulgunun {pending} açık düzeltici faaliyeti var; önce tamamlanmalı")
            if closure_needs_reason(db, current["id"], merged.get("severity")):
                if len((data.get("no_action_reason") or "").strip()) < 20:
                    raise crud.Invalid("Bu önemdeki bulgu doğrulanmış (tamamlanmış) bir düzeltici faaliyet olmadan "
                                       "kapatılamaz. DÖF açıp tamamlayın veya DÖF'süz kapanış gerekçesini yazın "
                                       "(en az 20 karakter).")
            else:
                data["no_action_reason"] = None
            # DNT-AN-25 (K-068): politikadaki önemde kök neden yazılmadan bulgu kapanmaz (ISO 9001 md. 10.2.1)
            if merged.get("severity") in _list_policy(db, "finding.closure_requires_root_cause", ROOT_CAUSE_DEFAULT) \
                    and not (merged.get("root_cause") or "").strip():
                raise crud.Invalid("Bulguyu kapatmak için kök nedeni yazın (ISO 9001 md. 10.2.1); kök neden "
                                   "düzeltici faaliyetin yerindeliğini gösterir")
            data["closed_at"] = utcnow()
            _finding_history(db, current, target, merged["closure_note"].strip(), data.get("no_action_reason"), principal)
        if target == "accepted":
            if not principal or principal.role != "ADMIN":
                raise crud.Forbidden("Bulgu riskini yalnızca Yönetici kabul edebilir")
            if not (merged.get("closure_note") or "").strip():
                raise crud.Invalid("Risk kabul gerekçesini kapanış notuna yazın")
            data["closed_at"] = utcnow()
            _finding_history(db, current, target, merged["closure_note"].strip(), None, principal)


def _finding_history(db, current, target, note, no_action_reason, principal):
    """DNT-AN-28: kapanış, kabul ve yeniden açılış değişmez geçmişe yazılır; kayıt güncellemesiyle aynı işlemdedir."""
    db.execute("INSERT INTO tdr_finding_history (finding_id, from_status, to_status, note, no_action_reason, changed_by, "
               "changed_at) VALUES (?,?,?,?,?,?,?)", (current["id"], current["status"], target, note, no_action_reason,
                                                       principal.username if principal else "system", utcnow()))


ROOT_CAUSE_DEFAULT = ["low", "medium", "high", "critical"]


def _list_policy(db, code, default):
    value = policy(db, code, default)
    return value if isinstance(value, list) else default


def _verification_test(db, merged, current):
    """DNT-AN-32 (K-068): doğrulamada seçilen yeniden test, faaliyetin kontrolüne ait, başarılı ve faaliyet açıldıktan
    sonra yapılmış bir test sonucu olmalı."""
    x = one(db, "SELECT id, control_id, status, executed_at FROM tdr_executions WHERE id=?",
            (merged["verification_execution_id"],))
    if not x:
        raise crud.Invalid("Doğrulama test sonucu bulunamadı")
    if merged.get("control_id") and x["control_id"] != merged["control_id"]:
        raise crud.Invalid("Doğrulama test sonucu faaliyetin kontrolüne ait olmalı")
    if x["status"] != "pass":
        raise crud.Invalid("Etkinlik yalnızca başarılı yeniden test sonucuyla doğrulanır")
    opened = str((current or {}).get("created_at") or "")[:10]
    if opened and str(x["executed_at"])[:10] < opened:
        raise crud.Invalid("Doğrulama test sonucu faaliyet açıldıktan sonra yapılmış olmalı (yeniden test)")


def _action_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    _date(merged.get("due_date"), "Hedef tarih")
    _date(merged.get("effectiveness_due"), "Etkinlik kontrol tarihi")
    if data.get("verification_execution_id") and data["verification_execution_id"] != (current or {}).get(
            "verification_execution_id"):
        _verification_test(db, merged, current)
    if not merged.get("finding_id") and not merged.get("control_id"):
        raise crud.Invalid("Düzeltici faaliyet bir bulguya veya kontrole bağlanır")
    if merged.get("finding_id"):
        finding = crud.get(db, FINDINGS, merged["finding_id"])
        if current is None and finding["status"] in ("closed", "accepted"):
            raise crud.Conflict("Kapalı bulguya faaliyet eklenemez; önce bulguyu yeniden açın")
        if not merged.get("control_id") and finding["control_id"]:
            data["control_id"] = finding["control_id"]
    if current is None:
        if merged.get("status", "open") not in ("open", "in_progress"):
            raise crud.Invalid("Yeni faaliyet açık veya üzerinde çalışılıyor durumunda başlar")
        return
    if current["status"] in ("completed", "cancelled") and set(data) - {"verification_note"}:
        raise crud.Conflict("Tamamlanmış veya iptal edilmiş faaliyet değiştirilemez")
    target = data.get("status")
    if target and target != current["status"]:
        if current["status"] == "validation" and target in ("open", "in_progress") and principal is not None:
            # DNT-AN-31 (K-068): doğrulamadan geri dönüş yalnızca gerekçeli "İade et" işlemiyle olur
            raise crud.Conflict("Doğrulamadaki faaliyet 'İade et' ile gerekçe yazılarak geri gönderilir "
                                "(Yönetici veya Denetçi)")
        if target in ("open", "in_progress", "validation") and not can_progress_action(principal, current):
            raise crud.Forbidden("Faaliyeti yalnızca sahibi, Yönetici veya Denetçi başlatır ya da doğrulamaya gönderir")
        if target == "validation" and not (merged.get("resolution") or "").strip():
            raise crud.Invalid("Doğrulamaya göndermek için yapılanları çözüm açıklamasına yazın")
        if target == "completed":
            if current["status"] != "validation":
                raise crud.Conflict("Faaliyet önce doğrulamaya gönderilir; etkinlik doğrulandıktan sonra tamamlanır")
            if not principal or principal.role not in ASSURANCE:
                raise crud.Forbidden("Etkinliği yalnızca Yönetici veya Denetçi doğrular")
            if principal.username == current["owner"]:
                raise crud.Forbidden("Faaliyet sahibi kendi faaliyetinin etkinliğini doğrulayamaz")
            if not (merged.get("verification_note") or "").strip():
                raise crud.Invalid("Doğrulama notu gerekli (etkinlik nasıl doğrulandı)")
            if merged.get("priority") in _list_policy(db, "action.verification_requires_test", []) and \
                    not merged.get("verification_execution_id"):
                raise crud.Invalid("Bu öncelikteki faaliyetin etkinliği yeniden testle doğrulanır; doğrulama test "
                                   "sonucunu seçin (faaliyetin kontrolünde, faaliyetten sonra kaydedilmiş başarılı sonuç)")
            data["verified_by"] = principal.username
            data["closed_at"] = utcnow()
        if target == "cancelled":
            if not principal or principal.role not in ASSURANCE:
                raise crud.Forbidden("Faaliyeti yalnızca Yönetici veya Denetçi iptal eder")
            if not (merged.get("verification_note") or "").strip():
                raise crud.Invalid("İptal gerekçesini doğrulama notuna yazın")
            data["closed_at"] = utcnow()


def can_progress_action(principal, action):
    """DNT-AN-30/34: faaliyeti başlatma ve doğrulamaya gönderme sahibin veya Yönetici/Denetçinin işidir; sahip bunu rolü
    ve biriminden bağımsız yapar (kanıt talebinde talep edilen kişinin yanıtlaması gibi). Dış denetçi yapamaz."""
    if principal is None:
        return True                                    # sistem (demo, içe aktarma)
    if _external(principal) or principal.role in ("MACHINE", "COLLECTOR"):
        return False
    return principal.role in ASSURANCE or principal.username == action["owner"]


def progress_action(c):
    """{status: in_progress | validation, resolution}: sahibin kayıt düzeyindeki izniyle faaliyeti ilerletir."""
    authz.require_human(c.principal)
    authz.check(c.principal, ACTIONS, "read")
    c.db.lock(f"grc_action:{c.params['id']}")
    action = crud.get(c.db, ACTIONS, c.params["id"])
    if not can_progress_action(c.principal, action):
        raise crud.Forbidden("Faaliyeti yalnızca sahibi, Yönetici veya Denetçi başlatır ya da doğrulamaya gönderir")
    target = c.body.get("status")
    sources = {"in_progress": ("open",), "validation": ("open", "in_progress")}
    if target not in sources:
        raise crud.Invalid("status: in_progress (başla) veya validation (doğrulamaya gönder)")
    if action["status"] not in sources[target]:
        raise crud.Conflict(f"Faaliyet '{choice('grc_actions', 'status', action['status'])}' durumundan bu adıma geçemez")
    resolution = str(c.body.get("resolution") or "").strip()
    if target == "validation" and not resolution:
        raise crud.Invalid("Doğrulamaya göndermek için yapılanları çözüm açıklamasına yazın")
    data = {"status": target, **({"resolution": resolution} if resolution else {}), "updated_at": utcnow()}
    c.db.execute("UPDATE tdr_grc_actions SET " + ", ".join(f"{k}=?" for k in data) + " WHERE id=?",
                 (*data.values(), action["id"]))
    audit.log(c.db, c.principal, "UPDATE", ACTIONS.name, action["id"],
              {"önceki": {"status": action["status"]}, "yeni": {k: v for k, v in data.items() if k != "updated_at"},
               "as_owner": c.principal.username == action["owner"]})
    return crud.get(c.db, ACTIONS, action["id"])


def return_action(c):
    """DNT-AN-31 (K-068): {note}: doğrulamadaki faaliyeti etkinliği yetersizse gerekçeyle sahibine geri gönderir;
    durum Üzerinde çalışılıyor olur, gerekçe faaliyette ve iz kaydında kalır, sahibine bildirim gider."""
    authz.require_human(c.principal)
    if c.principal.role not in ASSURANCE or _external(c.principal):
        raise crud.Forbidden("Doğrulamadaki faaliyeti yalnızca Yönetici veya Denetçi iade eder")
    c.db.lock(f"grc_action:{c.params['id']}")
    action = crud.get(c.db, ACTIONS, c.params["id"])
    if action["status"] != "validation":
        raise crud.Conflict("Yalnızca doğrulamadaki faaliyet iade edilir")
    note = str(c.body.get("note") or "").strip()
    if len(note) < 10:
        raise crud.Invalid("İade gerekçesini yazın (en az 10 karakter): etkinlik neden doğrulanamadı, ne eksik")
    c.db.execute("UPDATE tdr_grc_actions SET status='in_progress', return_note=?, updated_at=? WHERE id=?",
                 (note[:2000], utcnow(), action["id"]))
    audit.log(c.db, c.principal, "RETURN", ACTIONS.name, action["id"],
              {"önceki": {"status": "validation"}, "yeni": {"status": "in_progress"}, "note": note})
    if action["owner"] and action["owner"] != c.principal.username:
        from .. import notify
        notify.enqueue(c.db, "action.returned", f"Düzeltici faaliyet iade edildi: {action['code']} {action['title']}"[:300],
                       f"{c.principal.display_name or c.principal.username} etkinliği doğrulamadı ve faaliyeti size "
                       f"geri gönderdi.\n\nGerekçe: {note}", users=[action["owner"]], link=f"#/r/grc_actions/{action['id']}",
                       object_type="grc_actions", object_id=action["id"])
    return crud.get(c.db, ACTIONS, action["id"])


def _action_scope(db, record):
    units = {record.get("org_unit_id")}
    if record.get("control_id"):
        control = one(db, "SELECT org_unit_id FROM tdr_controls WHERE id=?", (record["control_id"],))
        units.add(control["org_unit_id"] if control else None)
    return units


def _external(principal):
    return principal is not None and getattr(principal, "external", False)


def _audit_marks(principal):
    ids = sorted(principal.audits) or [0]
    return ",".join("?" * len(ids)), tuple(ids)


def evidence_filter(principal, alias=""):
    """Kısıtlı kanıt (ör. sızma testi raporu) bilmesi gereken kişilere açıktır: Yönetici, Denetçi ve yükleyen.
    Dış denetçi yalnızca kendisine atanmış denetimlere bağlı kanıtı görür (K-026).
    (SQL koşulu, parametreler) döner; ayrıcalıklı rolde koşul yoktur."""
    p = alias + "." if alias else ""
    if _external(principal):
        marks, ids = _audit_marks(principal)
        # DNT-AN-22 (K-068): kısıtlı kanıt dış denetçiye yalnızca kanıtta açıkça izin verilmişse görünür
        return (f"{p}id IN (SELECT evidence_id FROM tdr_evidence_audits WHERE audit_id IN ({marks})) "
                f"AND ({p}confidentiality <> 'restricted' OR {p}external_visible = 1)"), ids
    if principal is None or principal.role in ASSURANCE:
        return "1=1", ()
    return f"({p}confidentiality <> 'restricted' OR {p}created_by = ?)", (principal.username,)


def evidence_visible(principal, evidence, db=None):
    if _external(principal):
        if db is None:
            return False
        evidence_id = evidence.get("evidence_id") or evidence["id"]     # test sonucu satırında kanıt kimliği ayrıdır
        sql, args = evidence_filter(principal)
        return bool(one(db, f"SELECT 1 AS x FROM tdr_evidence WHERE id=? AND {sql}", (evidence_id, *args)))
    return (principal is None or principal.role in ASSURANCE or evidence.get("confidentiality") != "restricted"
            or evidence.get("created_by") == principal.username)


def _hidden_evidence_ids(principal):
    if _external(principal):
        sql, ids = evidence_filter(principal, "e")
        return f"evidence_id IN (SELECT e.id FROM tdr_evidence e WHERE {sql})", ids
    if principal is None or principal.role in ASSURANCE:
        return None
    return ("evidence_id NOT IN (SELECT id FROM tdr_evidence WHERE confidentiality='restricted' AND "
            "COALESCE(created_by,'') <> ?)", (principal.username,))


def audit_scoped(column="audit_id"):
    """Dış denetçi için kayıt görünürlüğü: yalnızca atanmış denetimlerin kayıtları (K-026)."""
    def row_filter(principal):
        if not _external(principal):
            return None
        marks, ids = _audit_marks(principal)
        return f"{column} IN ({marks})", ids

    def can_read(principal, record, db=None):
        return not _external(principal) or record.get(column) in principal.audits
    return row_filter, can_read


EVIDENCE.row_filter = lambda principal: evidence_filter(principal)
AUDITS.row_filter, AUDITS.can_read = audit_scoped("id")
FINDINGS.row_filter, FINDINGS.can_read = audit_scoped()
EXECUTIONS.row_filter, EXECUTIONS.can_read = audit_scoped()


def _external_controls(principal):
    """DNT-AN-46: dış denetçi kontrol kütüphanesinin tamamını değil, atandığı denetimlerin kontrollerini görür
    (plan, kapsam eşlemesi, denetimdeki test ve bulgu)."""
    if not _external(principal):
        return None
    m, ids = _audit_marks(principal)
    return (f"id IN (SELECT control_id FROM tdr_executions WHERE audit_id IN ({m}) "
            f"UNION SELECT control_id FROM tdr_audit_plan WHERE audit_id IN ({m}) "
            f"UNION SELECT cc.control_id FROM tdr_control_clauses cc JOIN tdr_audit_clauses ac ON ac.clause_id=cc.clause_id "
            f"WHERE ac.audit_id IN ({m}) "
            f"UNION SELECT control_id FROM tdr_findings WHERE control_id IS NOT NULL AND audit_id IN ({m}))", ids * 4)


def _external_control_readable(principal, record, db=None):
    if not _external(principal):
        return True
    if db is None:
        return False
    sql, args = _external_controls(principal)
    return bool(one(db, f"SELECT 1 AS x FROM tdr_controls WHERE id=? AND {sql}", (record["id"], *args)))


CONTROLS.row_filter, CONTROLS.can_read = _external_controls, _external_control_readable
EVIDENCE.can_read = evidence_visible
FILES.row_filter = _hidden_evidence_ids
CONTROLS.before_save = _control_rules
CLAUSES.before_save = _clause_rules
CLAUSE_LINKS.before_save = link_rules
EVIDENCE.before_save = _evidence_rules
EVIDENCE.scope = _evidence_scope
FINDINGS.before_save = _finding_rules
ACTIONS.before_save = _action_rules
ACTIONS.scope = _action_scope


# ------------------------------------------------------------------ atama bildirimleri (K-062, PLT-AN-29)

def _owner_notice(res_name, event, noun, link_res):
    """Kişi kayıt açarken veya sahibi değiştirirken yeni sahibe bildirim. Kendine atama ve sistem işlemleri
    (demo, göç, zamanlanmış iş) bildirim üretmez; sahibi değişmeyen güncelleme de üretmez."""
    def notify_owner(db, record_id, data, principal, current=None):
        from .core import human
        owner = data.get("owner")
        if not owner or not human(principal) or owner == principal.username:
            return
        if current is not None and owner == current.get("owner"):
            return
        row = one(db, f"SELECT code, title, due_date FROM tdr_{res_name} WHERE id=?", (record_id,))
        if not row:
            return
        from .. import notify
        due = f" Son tarih: {row['due_date']}." if row["due_date"] else ""
        notify.enqueue(db, event, f"{noun} size atandı: {row['code']} {row['title']}"[:300],
                       f"{principal.display_name or principal.username} bu kaydın sahibi olarak sizi belirledi.{due}",
                       users=[owner], link=f"#/r/{link_res}/{record_id}", object_type=link_res, object_id=record_id,
                       dedupe=f"{event}:{record_id}:{owner}:{(current or {}).get('updated_at') or 'new'}")
    return (lambda db, record_id, data, principal: notify_owner(db, record_id, data, principal),
            lambda db, record_id, data, current, principal: notify_owner(db, record_id, data, principal, current))


FINDINGS.after_insert, FINDINGS.after_update = _owner_notice("findings", "finding.assigned", "Bulgu", "findings")
ACTIONS.after_insert, ACTIONS.after_update = _owner_notice("grc_actions", "action.assigned", "Düzeltici faaliyet",
                                                           "grc_actions")


# ------------------------------------------------------------------ kontrol bağlamı ve eşlemeler

def _ids(value, label):
    if not isinstance(value, list) or any(type(i) is not int or i <= 0 for i in value) or len(value) > 500:
        raise crud.Invalid(f"{label}: pozitif tam sayı listesi olmalı")
    return sorted(set(value))


def _risk_vis(db, principal, column, shared=False):
    """Gizli müşteri riski koşulu (RSK-AN-56, K-075); `shared`: saklanan çıktı için herkesin görünümü."""
    from .risks import shared_sql, visible_sql
    return shared_sql(db, column) if shared else visible_sql(db, principal, column)


def control_links(db, control_id, principal=None, shared=False):
    """Kontrolün eşlemeleri. Riskler kişinin görebildikleriyle (gizli müşteri riski, K-075) sınırlıdır; `shared`:
    icra kaydına yazılan tanım herkesin görünümüyle saklanır."""
    out = {}
    for key, (table, col, target) in LINKS.items():
        res = RESOURCES[target]
        vis, vp = _risk_vis(db, principal, "t.id", shared) if target == "supplier_risks" else ("", [])
        out[key] = rows(db, f"SELECT t.* FROM {res.table} t JOIN tdr_{table} m ON m.{col}=t.id "
                            f"WHERE m.control_id=?{vis} ORDER BY t.id", (control_id, *vp))
    return out


def set_links(c):
    control = crud.get(c.db, CONTROLS, c.params["id"])
    authz.check(c.principal, CONTROLS, "write")
    changed = {}
    for key, (table, col, target) in LINKS.items():
        if key not in c.body:
            continue
        ids = _ids(c.body[key], key)
        res = RESOURCES[target]
        # RSK-AN-56 (K-075): görülmeyen gizli risk seçilemez; bağı da kişinin değiştirdiği kümeye girmez, korunur
        vis, vp = _risk_vis(c.db, c.principal, "id") if target == "supplier_risks" else ("", [])
        mine, mine_params = _risk_vis(c.db, c.principal, col) if target == "supplier_risks" else ("", [])
        if ids:
            found = {r["id"] for r in rows(c.db, f"SELECT id FROM {res.table} WHERE id IN "
                                                 f"({','.join('?' * len(ids))}){vis}", (*ids, *vp))}
            if found != set(ids):
                raise crud.Invalid(f"{res.label}: bulunamayan kayıt seçildi")
        before = {r[col] for r in rows(c.db, f"SELECT {col} FROM tdr_{table} WHERE control_id=?{mine}",
                                       (control["id"], *mine_params))}
        c.db.execute(f"DELETE FROM tdr_{table} WHERE control_id=?{mine}", (control["id"], *mine_params))   # küme yerine koyma
        for target_id in ids:
            c.db.execute(f"INSERT INTO tdr_{table} (control_id, {col}) VALUES (?,?)", (control["id"], target_id))
        changed[key] = {"added": sorted(set(ids) - before), "removed": sorted(before - set(ids))}
    audit.log(c.db, c.principal, "LINK", CONTROLS.name, control["id"], changed)
    return control_context_data(c.db, control["id"], c.principal)


def latest_execution(db, control_id, audit_id=None):
    sql = "SELECT * FROM tdr_executions WHERE control_id=?" + (" AND audit_id=?" if audit_id else "")
    return one(db, sql + " ORDER BY executed_at DESC, id DESC LIMIT 1",
               (control_id, audit_id) if audit_id else (control_id,))


def test_frequency(control):
    """Denetçi testinin sıklığı: kontrolde ayrı test sıklığı yoksa icra sıklığı (K-054)."""
    return control.get("test_frequency") or control["frequency"]


def test_state(control, last):
    """Test sıklığına göre test durumu: ok, overdue, never (hiç test edilmedi), on_demand (ihtiyaca göre)."""
    days = FREQUENCY_DAYS.get(test_frequency(control))
    if not control["active"]:
        return {"state": "inactive", "due_on": None}
    if days is None:
        return {"state": "on_demand", "due_on": None}
    if not last:
        return {"state": "never", "due_on": None}
    executed = _as_date(last["executed_at"])
    due = executed + timedelta(days=days)
    return {"state": "overdue" if due < date.today() else "ok", "due_on": due.isoformat()}


def _as_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return datetime.fromisoformat(str(value).replace("Z", "+00:00")).date()


def control_context_data(db, control_id, principal=None):
    control = crud.get(db, CONTROLS, control_id)
    control.update(control_links(db, control_id, principal))
    control["executions"] = rows(db, "SELECT id, status, design_result, source, executed_at, recorded_by, audit_id, details "
                                     "FROM tdr_executions WHERE control_id=? ORDER BY executed_at DESC, id DESC "
                                     "LIMIT 25", (control_id,))
    last = control["executions"][0] if control["executions"] else None
    control["latest"] = last
    control["test"] = test_state(control, last)
    control["findings"] = rows(db, "SELECT * FROM tdr_findings WHERE control_id=? ORDER BY "
                                   "CASE WHEN status IN ('open','in_progress') THEN 0 ELSE 1 END, id DESC LIMIT 50",
                               (control_id,))
    control["actions"] = rows(db, "SELECT * FROM tdr_grc_actions WHERE control_id=? ORDER BY due_date", (control_id,))
    visible, args = evidence_filter(principal, "e")
    control["evidence"] = rows(db, "SELECT e.* FROM tdr_evidence e JOIN tdr_evidence_controls m ON m.evidence_id=e.id "
                                   f"WHERE m.control_id=? AND {visible} ORDER BY e.id DESC", (control_id, *args))
    control["automation_info"] = AUTOMATIONS.get(control["automation"], {}).get("label") if control["automation"] else None
    control["event_task_allowed"] = _tasks.event_allowed(db, control)          # KNT-AN-15 (K-067)
    if principal is not None:
        control["tasks"], control["task_stats"] = _tasks.control_tasks(db, principal, control_id)
    return control


def control_context(c):
    authz.check(c.principal, CONTROLS, "read")
    return control_context_data(c.db, c.params["id"], c.principal)


def automations(c):
    authz.check(c.principal, CONTROLS, "read")
    return [{"value": k, "label": v["label"], "description": v["description"], "module": v["module"]}
            for k, v in AUTOMATIONS.items()]


# ------------------------------------------------------------------ kontrol çalışmaları

def _timestamp(value):
    if value in (None, ""):
        return utcnow()
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if stamp.tzinfo is None or stamp > datetime.now(timezone.utc) + timedelta(minutes=5):
            raise ValueError
    except (TypeError, ValueError, OverflowError):
        raise crud.Invalid("Kontrol zamanı saat dilimli ISO 8601 olmalı ve gelecekte olmamalı") from None
    return stamp.astimezone(timezone.utc).isoformat(timespec="seconds")


def record_execution(db, principal, data, source=None):
    """KS GRC execution_service.record + app._execute_base kuralları. (sonuç, bulgu) kimlikleri döner."""
    allowed = {"control_id", "audit_id", "status", "details", "executed_at", "provenance", "evidence_ids",
               "evidence_versions", "severity", "sample_size", "exceptions", "source", "task_ids", "design_result",
               "sampling"}
    extra = set(data) - allowed
    if extra:
        raise crud.Invalid("Bilinmeyen alan: " + ", ".join(sorted(extra)))
    if type(data.get("control_id")) is not int:
        raise crud.Invalid("Geçerli kontrol gerekli")
    db.lock(f"control:{data['control_id']}")
    control = one(db, "SELECT * FROM tdr_controls WHERE id=?", (data["control_id"],))
    if not control or not control["active"]:
        raise crud.Invalid("Aktif ve geçerli kontrol gerekli")
    machine = principal.role == "MACHINE"
    source = source or ("mcp" if machine else data.get("source") or "manual")
    if machine and (source != "mcp" or control["execution_mode"] != "automatic"):
        raise crud.Forbidden("MCP yalnızca otomatik kontrole MCP kaynaklı sonuç yazabilir")
    if not machine and source == "mcp":
        raise crud.Invalid("MCP kaynaklı sonucu yalnızca MCP anahtarı yazar")
    if source in ("system", "data_quality") and data.get("source"):
        raise crud.Invalid("Sistem kaynaklı sonuç yalnızca iç otomatik çalıştırmayla oluşur")
    if source not in EXECUTIONS.enums["source"]:
        raise crud.Invalid("Geçersiz sonuç kaynağı")
    design = data.get("design_result")                      # KNT-AN-08 (K-067): tasarım değerlendirmesi ayrı alandır
    if design is not None and design not in EXECUTIONS.enums["design_result"]:
        raise crud.Invalid("Tasarım değerlendirmesi: effective (yeterli), deficient (yetersiz) veya not_assessed")
    audit_id = data.get("audit_id")
    if audit_id is not None:
        audit_row = one(db, "SELECT status FROM tdr_audits WHERE id=?", (audit_id,)) if type(audit_id) is int else None
        if not audit_row:
            raise crud.Invalid("Geçerli denetim gerekli")
        if audit_row["status"] in CLOSED_AUDIT:
            raise crud.Conflict("Sonuçlandırılmış denetime yeni kontrol çalışması eklenemez")
        if audit_row["status"] == "planned" and policy(db, "audit.results_require_start", True):
            # DNT-AN-14 (K-068): test sonucu yalnızca başlatılmış (Devam ediyor) denetime yazılır
            raise crud.Conflict("Denetim henüz başlatılmadı; test sonucunu kaydetmeden önce 'Denetimi başlat' deyin")
    status = data.get("status")
    if status not in RESULTS:
        raise crud.Invalid("Geçersiz kontrol sonucu (pass, fail, inconclusive, not_applicable)")
    provenance = data.get("provenance", {})
    if not isinstance(provenance, dict) or len(json.dumps(provenance)) > 32768:
        raise crud.Invalid("provenance en fazla 32 KB JSON nesnesi olmalı")
    collection = provenance.get("collection_status")
    if collection is not None and collection not in ("complete", "partial", "error"):
        raise crud.Invalid("collection_status complete, partial veya error olmalı")
    if data.get("task_ids"):                    # denetçinin örneklemine giren icra kayıtları (K-038)
        provenance = {**provenance, "sampled_tasks": _tasks.sampled(db, control["id"], data["task_ids"])}
    if data.get("sampling") is not None:        # KNT-AN-18 (K-067): popülasyon aralığı ve seçim yöntemi dondurulur
        provenance = {**provenance, "sampling": _sampling(db, control, data["sampling"], provenance.get("sampled_tasks"))}
    if not machine and source == "manual" and policy(db, "control_test.independence", True):
        # üçüncü hat bağımsızlığı (KNT-AN-17): kontrolü işleten veya icrasını onaylayan kişi testini kaydedemez
        involved = [control["owner"], control["performer"]]
        for t in provenance.get("sampled_tasks") or []:
            involved += [t.get("performed_by"), t.get("reviewed_by")]
        if any(_tasks._is(db, principal, person) for person in involved if person):
            raise crud.Forbidden("Kontrolün sahibi, uygulayıcısı veya örneklemdeki icrayı yapan ya da onaylayan kişi "
                                 "bu kontrolün testini kaydedemez (görev ayrılığı)")
    if collection in ("partial", "error") and status != "inconclusive":
        raise crud.Invalid("Eksik veya hatalı veri toplama yalnızca belirsiz sonuç olarak kaydedilebilir")
    if status == "fail" and not (data.get("details") or "").strip():
        raise crud.Invalid("Başarısız sonuç için test sonucunu (bulguyu) açıklayın")
    if design == "deficient" and not (data.get("details") or "").strip():
        raise crud.Invalid("Tasarım yetersizse neyin eksik olduğunu test sonucunda açıklayın")
    for key in ("sample_size", "exceptions"):
        if data.get(key) is not None and (type(data[key]) is not int or data[key] < 0):
            raise crud.Invalid("Örnek ve istisna sayısı negatif olmayan tam sayı olmalı")
    sampled_tasks = provenance.get("sampled_tasks") or []
    if sampled_tasks and data.get("sample_size") is None:   # KNT-AN-18: örnek büyüklüğü seçilen icralarla karşılaştırılır
        data = {**data, "sample_size": len(sampled_tasks)}
    elif sampled_tasks and data["sample_size"] < len(sampled_tasks):
        raise crud.Invalid(f"Örnek büyüklüğü ({data['sample_size']}) örnekleme seçilen icra kaydı sayısından "
                           f"({len(sampled_tasks)}) küçük olamaz")
    if data.get("sample_size") is not None and (data.get("exceptions") or 0) > data["sample_size"]:
        raise crud.Invalid("İstisna sayısı örnek büyüklüğünü aşamaz")
    if data.get("severity") is not None and data["severity"] not in FINDINGS.enums["severity"]:
        raise crud.Invalid("Geçersiz bulgu önemi")
    executed_at = _timestamp(data.get("executed_at"))
    ids = data.get("evidence_ids", [])
    versions = data.get("evidence_versions", {})
    if not isinstance(ids, list) or any(type(i) is not int or i <= 0 for i in ids):
        raise crud.Invalid("evidence_ids pozitif tam sayı listesi olmalı")
    if not isinstance(versions, dict) or set(versions) - {str(i) for i in ids}:
        raise crud.Invalid("Sürüm seçimi yalnızca bağlı kanıtları içerebilir")
    snapshots = []
    for evidence_id in sorted(set(ids)):
        ev = one(db, "SELECT * FROM tdr_evidence WHERE id=?", (evidence_id,))
        if not ev:
            raise crud.Invalid("Kanıt bulunamadı")
        version = versions.get(str(evidence_id))
        if version is not None and (type(version) is not int or version < 1):
            raise crud.Invalid("Kanıt sürümü pozitif tam sayı olmalı")
        if ev["current_version"]:
            version = version or ev["current_version"]
            file = one(db, "SELECT * FROM tdr_evidence_files WHERE evidence_id=? AND version=?", (evidence_id, version))
            if not file:
                raise crud.Invalid("Seçilen kanıt dosyası veya sürümü bulunamadı")
            snapshots.append((evidence_id, version, file["sha256"], file["file_name"]))
        elif version is not None:
            raise crud.Invalid("Dosyasız kanıtta sürüm seçilemez")
        else:
            snapshots.append((evidence_id, None, None, None))
    definition = dict(control)
    definition.update({k: [{"id": r["id"], "code": r.get("code"), "title": r.get("title") or r.get("name")}
                           for r in v] for k, v in control_links(db, control["id"], shared=True).items()})
    now = utcnow()
    execution_id = db.execute(
        "INSERT INTO tdr_executions (control_id, audit_id, status, source, details, sample_size, exceptions, "
        "executed_at, recorded_at, recorded_by, definition_json, provenance_json, design_result) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (control["id"], audit_id, status, source, (data.get("details") or "")[:20000], data.get("sample_size"),
         data.get("exceptions"), executed_at, now, principal.username,
         json.dumps(definition, ensure_ascii=False, default=str), json.dumps(provenance, ensure_ascii=False),
         design)).lastrowid
    for evidence_id, version, sha, name in snapshots:
        db.execute("INSERT INTO tdr_execution_evidence (execution_id, evidence_id, version, sha256, file_name) "
                   "VALUES (?,?,?,?,?)", (execution_id, evidence_id, version, sha, name))
        db.execute("INSERT INTO tdr_evidence_controls (evidence_id, control_id) VALUES (?,?) ON CONFLICT DO NOTHING",
                   (evidence_id, control["id"]))
        if audit_id:
            db.execute("INSERT INTO tdr_evidence_audits (evidence_id, audit_id) VALUES (?,?) ON CONFLICT DO NOTHING",
                       (evidence_id, audit_id))
    finding_id, repeated = None, False
    if status == "fail" or design == "deficient":          # tasarım yetersizliği de bulgudur (KNT-AN-08)
        severity = data.get("severity") or control["criticality"]
        if source in ("system", "mcp", "data_quality"):
            existing = one(db, "SELECT id FROM tdr_findings WHERE control_id=? AND status IN ('open','in_progress') "
                               "AND COALESCE(audit_id,0)=? AND created_by IN ('system','mcp') ORDER BY id LIMIT 1",
                           (control["id"], audit_id or 0))
            if existing:
                db.execute("UPDATE tdr_findings SET recurrence=recurrence+1, last_seen_at=?, description=?, "
                           "updated_at=? WHERE id=?", (now, (data.get("details") or "")[:20000], now, existing["id"]))
                finding_id, repeated = existing["id"], True
        if finding_id is None:
            due = (date.today() + timedelta(days=finding_due_days(db)[severity]))     # DNT-AN-27 (K-068): politika
            finding_id = db.execute(
                "INSERT INTO tdr_findings (code, title, control_id, execution_id, audit_id, description, severity, "
                "status, owner, due_date, recurrence, last_seen_at, created_by, created_at, source) "
                "VALUES (?,?,?,?,?,?,?,'open',?,?,1,?,?,?,'control_test')",
                (crud.next_code(db, FINDINGS), f"{control['name']} — "
                 + ("test başarısız" if status == "fail" else "kontrol tasarımı yetersiz"),
                 control["id"], execution_id, audit_id, data.get("details") or "", severity, control["owner"],
                 due.isoformat(), now, "system" if source in ("system", "data_quality") else principal.username
                 if not machine else "mcp", now)).lastrowid
            if control["owner"] and control["owner"] != principal.username:
                # DNT-AN-26 (K-068): başarısız testin açtığı bulgu kontrol sahibine atanır ve bildirilir
                from .. import notify
                notify.enqueue(db, "finding.assigned", f"Bulgu size atandı: {control['name']} — test başarısız"[:300],
                               f"{control['code']} kontrolünün testi başarısız oldu; bulgu kontrol sahibi olarak size "
                               f"atandı. Hedef tarih: {due.isoformat()}.", users=[control["owner"]],
                               link=f"#/r/findings/{finding_id}", object_type="findings", object_id=finding_id,
                               dedupe=f"finding.assigned:{finding_id}:{control['owner']}:new")
        from .risks import flag_reassessment        # RSK-AN-20 (K-066): bağlı risk yeniden değerlendirilmeli
        for link in rows(db, "SELECT risk_id FROM tdr_control_risks WHERE control_id=?", (control["id"],)):
            flag_reassessment(db, link["risk_id"], f"Bağlı kontrol {control['code']} ({control['name']}) testi "
                              f"{executed_at[:10]} tarihinde başarısız oldu; kontrolün etkinliğini ve artık riski gözden geçirin.",
                              principal, dedupe=f"risk.reassessment_needed:control:{control['id']}:{link['risk_id']}:{executed_at[:10]}",
                              since=executed_at)
    audit.log(db, principal, "EXECUTE", CONTROLS.name, control["id"],
              {"execution_id": execution_id, "status": status, "design_result": design, "source": source,
               "finding_id": finding_id})
    out = {"execution_id": execution_id, "finding_id": finding_id, "finding_repeated": repeated}
    if (provenance.get("sampling") or {}).get("below_suggested"):
        out["sample_warning"] = (f"Örneklem ({provenance['sampling']['selected']}) önerilen büyüklüğün "
                                 f"({provenance['sampling']['suggested']}) altında; gerekçesini test sonucuna yazın.")
    return out


def _sampling(db, control, sampling, sampled_tasks):
    """KNT-AN-18 (K-067): {from, to, method}: popülasyon sunucuda yeniden sayılır; seçilen icralar aralıkta olmalı."""
    if not isinstance(sampling, dict) or set(sampling) - {"from", "to", "method"}:
        raise crud.Invalid("sampling: {from, to, method} nesnesi olmalı")
    if sampling.get("method") not in ("random", "judgmental"):
        raise crud.Invalid("Örneklem seçimi: random (rastgele) veya judgmental (denetçi seçimi)")
    start, end = _tasks.sample_range(sampling.get("from"), sampling.get("to"))
    population = _tasks.population_rows(db, control["id"], start, end)
    ids = {t["id"] for t in population}
    chosen = [t["id"] for t in sampled_tasks or []]
    if not chosen:
        raise crud.Invalid("Örneklem için en az bir icra kaydı seçin")
    if any(i not in ids for i in chosen):
        raise crud.Invalid("Örneklemdeki icra kayıtları seçilen dönem aralığında olmalı")
    suggested = _tasks.suggested_sample(db, control, len(population))
    return {"from": start, "to": end, "method": sampling["method"], "population": len(population),
            "suggested": suggested, "selected": len(chosen), "below_suggested": len(chosen) < suggested}


FINDING_DUE_DEFAULT = {"critical": 15, "high": 30, "medium": 60, "low": 90}


def finding_due_days(db):
    """DNT-AN-27 (K-068): başarısız testin açtığı bulgunun önem derecesine göre hedef süresi (gün)."""
    value = policy(db, "finding.due_days", FINDING_DUE_DEFAULT)
    return value if isinstance(value, dict) and set(value) == set(FINDING_DUE_DEFAULT) else FINDING_DUE_DEFAULT


def create_execution(c):
    if c.principal.role != "MACHINE":      # MCP: yalnızca otomatik kontrole "mcp" sonucu (record_execution)
        authz.check(c.principal, EXECUTIONS, "write")
    return 201, record_execution(c.db, c.principal, c.body)


def execution_context(c):
    authz.check(c.principal, EXECUTIONS, "read")
    record = crud.get(c.db, EXECUTIONS, c.params["id"])
    if not EXECUTIONS.can_read(c.principal, record):          # dış denetçi: yalnızca atanmış denetim (analiz DNT-AN-45)
        raise crud.NotFound("Test sonucu bulunamadı")
    record["definition"] = json.loads(record.pop("definition_json"))
    record["provenance"] = json.loads(record.pop("provenance_json"))
    record["evidence"] = rows(c.db, "SELECT x.*, e.code, e.title, e.confidentiality, e.created_by, e.external_visible FROM "
                                    "tdr_execution_evidence x JOIN tdr_evidence e ON e.id=x.evidence_id "
                                    "WHERE x.execution_id=?", (record["id"],))
    for ev in record["evidence"]:                  # kısıtlı kanıtın varlığı ve özeti görünür, içeriği görünmez
        if not evidence_visible(c.principal, ev, c.db):
            ev.update(title="Kısıtlı kanıt", file_name=None, restricted=True)
    record["control"] = one(c.db, "SELECT id, code, name, active FROM tdr_controls WHERE id=?", (record["control_id"],))
    record["finding"] = one(c.db, "SELECT id, code, status FROM tdr_findings WHERE execution_id=?", (record["id"],))
    return record


# ------------------------------------------------------------------ iç otomatik kontroller (portal verisi)

def _today():
    return date.today().isoformat()


def _rule_supplier_owner(db, app):
    items = rows(db, "SELECT code, name FROM tdr_suppliers WHERE status='active' AND (owner IS NULL OR owner='') "
                     f"AND {supplier_only()} ORDER BY code")
    checked = one(db, f"SELECT COUNT(*) AS n FROM tdr_suppliers WHERE status='active' AND {supplier_only()}")["n"]
    return checked, items, "Aktif tedarikçilerin ilişki sahibi atanmış"


def _cadence_rule(db, kind, default):
    """Kritik tedarikçide periyodik işin gecikmesi; vade takvimle aynı işlevden gelir (PRF-AN-16, K-060)."""
    from .dashboard import cadence_items
    months = int(policy(db, CADENCE_POLICY[kind], {}).get("critical") or default)
    due = cadence_items(db, (kind,), 0, tiers=("critical",))
    items = [{"code": i["code"], "name": i["name"], "last": i["last"], "due": i["due"]} for i in due
             if i["state"] == "overdue"]
    checked = one(db, "SELECT COUNT(*) AS n FROM tdr_suppliers WHERE status='active' AND tier='critical' "
                      f"AND {supplier_only()}")["n"]
    return checked, items, months


CADENCE_POLICY = {"review": "review.cadence_months", "survey": "survey.cadence_months"}


def _rule_reviews(db, app):
    checked, items, months = _cadence_rule(db, "review", 6)
    return checked, items, f"Kritik tedarikçiler {months} aylık değerlendirme vadesini geçirmemiş"


def _rule_risk_reviews(db, app):
    # RSK-AN-56 (K-075): sonuç saklanır ve herkese açıktır; gizli şirketlerin riskleri bu kurala girmez (Risk Panosu,
    # sağlık kontrolü ve İşlerim onları görebilenlere gösterir)
    from .risks import shared_sql
    vis, vp = shared_sql(db, "r.id")
    items = rows(db, f"""SELECT r.code, r.title, r.review_date FROM tdr_supplier_risks r
        WHERE r.status IN ('open','in_treatment') AND (r.review_date < ? OR NOT EXISTS
        (SELECT 1 FROM tdr_risk_assessments a WHERE a.risk_id=r.id)){vis} ORDER BY r.code""", (_today(), *vp))
    checked = one(db, f"SELECT COUNT(*) AS n FROM tdr_supplier_risks r WHERE status IN ('open','in_treatment'){vis}",
                  vp)["n"]
    return checked, items, "Açık riskler değerlendirilmiş ve gözden geçirme tarihi geçmemiş"


def _rule_contracts(db, app):
    """FRM-AN-29/31 (K-064): uyarı penceresindeki (ihbar son günü − contract.warning_days) veya bitişi geçmiş, kapanmamış
    sözleşmelerin sorumlusu (sözleşme sorumlusu, iş sahibi veya ilişki sahibi) belli olmalı."""
    from .core import contract_owners, contract_warning_days, contracts_due
    due = contracts_due(db)
    items = [{"code": k["code"], "title": k["title"], "end_date": k["end_date"]} for k in due
             if not contract_owners(db, k)]
    return len(due), items, (f"Bitişi veya ihbar son günü yaklaşan ({contract_warning_days(db)} gün) sözleşmelerin "
                             "sorumlusu belli")


def _rule_sla(db, app):
    items = []
    definitions = rows(db, "SELECT d.id, d.code, d.name, e.code AS engagement FROM tdr_sla_definitions d "
                           "JOIN tdr_engagements e ON e.id=d.engagement_id WHERE d.active=1 ORDER BY d.id")
    for d in definitions:
        last = rows(db, "SELECT met FROM tdr_sla_measurements WHERE sla_id=? ORDER BY period_start DESC LIMIT 2",
                    (d["id"],))
        if len(last) == 2 and not any(m["met"] for m in last):
            items.append({"code": f"{d['engagement']}/{d['code']}", "name": d["name"]})
    return len(definitions), items, "Hiçbir SLA art arda iki dönem hedefi kaçırmamış"


def _rule_surveys(db, app):
    checked, items, months = _cadence_rule(db, "survey", 12)
    return checked, items, f"Kritik tedarikçiler {months} aylık anket vadesini geçirmemiş"


AUTOMATIONS = {
    "supplier.owner": {"label": "Aktif tedarikçilerin ilişki sahibi var", "module": "core", "fn": _rule_supplier_owner,
                       "description": "Sahibi olmayan aktif tedarikçi varsa başarısız."},
    "supplier.reviews": {"label": "Kritik tedarikçi değerlendirmeleri zamanında", "module": "performance",
                         "fn": _rule_reviews,
                         "description": "Politikadaki sıklıkta değerlendirilmemiş kritik tedarikçi varsa başarısız."},
    "supplier.risk_reviews": {"label": "Açık riskler değerlendirilmiş ve güncel", "module": "risks",
                              "fn": _rule_risk_reviews,
                              "description": "Değerlendirmesi olmayan veya gözden geçirme tarihi geçmiş açık risk varsa "
                                             "başarısız."},
    "supplier.contracts": {"label": "Biten sözleşmelerin sorumlusu belli", "module": "core", "fn": _rule_contracts,
                           "description": "İhbar son gününe contract.warning_days (varsayılan 90) gün kalan veya "
                                          "bitişi geçmiş, sorumlusu olmayan sözleşme varsa başarısız."},
    "supplier.sla": {"label": "SLA hedefleri art arda kaçırılmıyor", "module": "performance", "fn": _rule_sla,
                     "description": "Son iki dönemi hedefi tutmayan SLA varsa başarısız."},
    "supplier.surveys": {"label": "Kritik tedarikçiler periyodik ankete konu", "module": "surveys",
                         "fn": _rule_surveys,
                         "description": "Politikadaki sıklıkta anket yanıtı olmayan kritik tedarikçi varsa başarısız."},
}


def run_automation(db, app, control, principal, audit_id=None):
    rule = AUTOMATIONS[control["automation"]]
    started = utcnow()
    if not app.enabled(rule["module"]):
        provenance = {"rule": control["automation"], "rule_version": 1, "collection_status": "error",
                      "error": f"{rule['module']} modülü kapalı", "started_at": started}
        return record_execution(db, principal, {"control_id": control["id"], "status": "inconclusive",
                                                "audit_id": audit_id, "provenance": provenance,
                                                "details": "Veri kaynağı modülü kapalı; sonuç belirsiz."},
                                source="system")
    checked, items, statement = rule["fn"](db, app)
    body = json.dumps(items, ensure_ascii=False, sort_keys=True, default=str)
    provenance = {"rule": control["automation"], "rule_version": 1, "collection_status": "complete",
                  "query": f"tedarik:{control['automation']}", "checked": checked, "exceptions": len(items),
                  "result_sha256": hashlib.sha256(body.encode()).hexdigest(), "items": items[:50],
                  "started_at": started, "finished_at": utcnow()}
    if items:
        listed = ", ".join(str(i.get("code")) for i in items[:10]) + (" …" if len(items) > 10 else "")
        details = f"{statement}: {checked} kayıttan {len(items)} istisna ({listed})."
    else:
        details = f"{statement}: {checked} kayıt denetlendi, istisna yok."
    return record_execution(db, principal, {
        "control_id": control["id"], "audit_id": audit_id, "status": "fail" if items else "pass",
        "details": details, "provenance": provenance, "sample_size": checked, "exceptions": len(items)},
        source="system")


def run_control(c):
    authz.require_human(c.principal)
    authz.check(c.principal, EXECUTIONS, "write")
    control = crud.get(c.db, CONTROLS, c.params["id"])
    if not control["automation"]:
        raise crud.Invalid("Bu kontrolün iç otomatik kuralı yok; sonucu elle veya MCP ile kaydedin")
    if not control["active"]:
        raise crud.Invalid("Pasif kontrol çalıştırılamaz")
    audit_id = c.body.get("audit_id")
    return 201, run_automation(c.db, c.app, control, c.principal, audit_id)


def run_all(db, app, principal):
    results = []
    for control in rows(db, "SELECT * FROM tdr_controls WHERE active=1 AND automation IS NOT NULL ORDER BY code"):
        results.append({"code": control["code"], **run_automation(db, app, control, principal)})
    return results


def run_all_route(c):
    authz.require_human(c.principal)
    authz.check(c.principal, EXECUTIONS, "write")
    return {"results": run_all(c.db, c.app, c.principal)}


# ------------------------------------------------------------------ kanıt dosyaları

def store_file(db, evidence_id, filename, binary, username, uploaded_at=None):
    files.valid_file(filename, binary)
    db.lock(f"evidence:{evidence_id}")
    row = one(db, "SELECT COALESCE(MAX(version), 0) AS v FROM tdr_evidence_files WHERE evidence_id=?", (evidence_id,))
    version = row["v"] + 1
    digest = hashlib.sha256(binary).hexdigest()
    mime = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    file_id = db.execute("INSERT INTO tdr_evidence_files (evidence_id, version, file_name, file_size, mime_type, "
                         "sha256, uploaded_by, uploaded_at) VALUES (?,?,?,?,?,?,?,?)",
                         (evidence_id, version, filename, len(binary), mime, digest, username,
                          uploaded_at or utcnow())).lastrowid
    db.execute("INSERT INTO tdr_evidence_blobs (file_id, content) VALUES (?,?)", (file_id, binary))
    db.execute("UPDATE tdr_evidence SET file_name=?, file_size=?, mime_type=?, hash_sha256=?, current_version=?, "
               "updated_at=? WHERE id=?", (filename, len(binary), mime, digest, version, utcnow(), evidence_id))
    return {"evidence_id": evidence_id, "version": version, "size": len(binary), "sha256": digest,
            "file_name": filename}


def _evidence_links(db, evidence_id, body, replace):
    for key, (table, col, target) in EVIDENCE_LINKS.items():
        if key not in body:
            continue
        ids = _ids(body[key], key)
        res = RESOURCES[target]
        if ids and len(rows(db, f"SELECT id FROM {res.table} WHERE id IN ({','.join('?' * len(ids))})", ids)) != len(ids):
            raise crud.Invalid(f"{res.label}: bulunamayan kayıt seçildi")
        if key == "audits":                       # DNT-AN-20: sonuçlanmış denetimin kanıt bağı değişmez
            existing = {r["audit_id"] for r in rows(db, "SELECT audit_id FROM tdr_evidence_audits WHERE evidence_id=?",
                                                     (evidence_id,))}
            changed = (set(ids) - existing) | ((existing - set(ids)) if replace else set())
            sealed = rows(db, f"SELECT code FROM tdr_audits WHERE id IN ({','.join('?' * len(changed))}) AND status IN "
                              "('completed','closed','cancelled') ORDER BY code", sorted(changed)) if changed else []
            if sealed:
                raise crud.Conflict("Sonuçlanmış denetimin kanıt bağı eklenemez veya kaldırılamaz: "
                                    + ", ".join(r["code"] for r in sealed))
        if replace:
            db.execute(f"DELETE FROM tdr_{table} WHERE evidence_id=?", (evidence_id,))
        for target_id in ids:
            db.execute(f"INSERT INTO tdr_{table} (evidence_id, {col}) VALUES (?,?) ON CONFLICT DO NOTHING",
                       (evidence_id, target_id))


def upload_evidence(c):
    """Yeni kanıt + ilk dosya sürümü (KS GRC POST /api/evidence/upload)."""
    if c.principal.role != "MACHINE":      # MCP kanıt yükleyebilir (KS GRC), kaynak "mcp" olarak işaretlenir
        authz.check(c.principal, EVIDENCE, "write")
    body = dict(c.body)
    binary = files.decode(body)
    filename = body.pop("file_name", None) or "kanit.json"
    body.pop("content_base64", None)
    links = {k: body.pop(k) for k in list(body) if k in EVIDENCE_LINKS}
    guard_readonly(EVIDENCE, body)
    files.valid_file(filename, binary)
    evidence_id = crud.insert(c.db, EVIDENCE, body, c.principal)
    _evidence_links(c.db, evidence_id, links, replace=False)
    result = store_file(c.db, evidence_id, filename, binary, c.principal.username)
    audit.log(c.db, c.principal, "UPLOAD", EVIDENCE.name, evidence_id,
              {"version": result["version"], "sha256": result["sha256"], "file_name": filename})
    return 201, {"id": evidence_id, **result}


def _visible_evidence(c):
    evidence = crud.get(c.db, EVIDENCE, c.params["id"])
    if not evidence_visible(c.principal, evidence, c.db):
        raise crud.NotFound("Kanıt bulunamadı")
    return evidence


def add_version(c):
    evidence = _visible_evidence(c)
    if c.principal.role != "MACHINE":
        authz.check(c.principal, EVIDENCE, "write")
        crud.check_scope(c.db, EVIDENCE, c.principal, evidence)
    if evidence["status"] == "archived":
        raise crud.Conflict("Arşivlenmiş kanıta yeni sürüm eklenemez")
    filename = c.body.get("file_name") or evidence["file_name"] or "kanit.json"
    result = store_file(c.db, evidence["id"], filename, files.decode(c.body), c.principal.username)
    audit.log(c.db, c.principal, "UPLOAD", EVIDENCE.name, evidence["id"],
              {"version": result["version"], "sha256": result["sha256"], "file_name": filename})
    return 201, result


def download(c):
    authz.check(c.principal, EVIDENCE, "read")
    if c.principal.role == "MACHINE":
        raise crud.Forbidden("MCP anahtarı kanıt dosyası indiremez")
    _visible_evidence(c)
    file = one(c.db, "SELECT * FROM tdr_evidence_files WHERE evidence_id=? AND version=?",
               (c.params["id"], c.params["version"]))
    if not file:
        raise crud.NotFound("Kanıt dosyası bulunamadı")
    blob = one(c.db, "SELECT content FROM tdr_evidence_blobs WHERE file_id=?", (file["id"],))
    content = bytes(blob["content"]) if blob else b""
    if hashlib.sha256(content).hexdigest() != file["sha256"]:
        raise crud.Conflict("Kanıt dosyasının bütünlük doğrulaması başarısız")
    audit.log(c.db, c.principal, "DOWNLOAD", EVIDENCE.name, file["evidence_id"], {"version": file["version"]})
    return Raw(content, "application/octet-stream", file["file_name"])


def external_access(c):
    """DNT-AN-22 (K-068): {open: true|false, reason}: kısıtlı kanıtı atanmış denetimin dış denetçisine açar veya kapatır.
    Yalnızca yükleyen, Denetçi veya Yönetici yapar; varsayılan kapalıdır ve her değişiklik iz kaydı bırakır."""
    authz.require_human(c.principal)
    authz.check(c.principal, EVIDENCE, "read")
    if _external(c.principal):
        raise crud.Forbidden("Dış denetçi kanıt izinlerini değiştiremez")
    c.db.lock(f"evidence:{c.params['id']}")
    evidence = _visible_evidence(c)
    if not (c.principal.role in ASSURANCE or evidence["created_by"] == c.principal.username):
        raise crud.Forbidden("Kısıtlı kanıtı dış denetçiye yalnızca yükleyen, Denetçi veya Yönetici açar")
    opened = c.body.get("open")
    if not isinstance(opened, bool):
        raise crud.Invalid("open: true (dış denetçiye aç) veya false (kapat)")
    if opened and evidence["confidentiality"] != "restricted":
        raise crud.Invalid("Ayrı izin yalnızca kısıtlı kanıtta gerekir; diğer kanıtlar atanmış denetime bağlıysa dış "
                           "denetçiye zaten görünür")
    reason = str(c.body.get("reason") or "").strip()
    if opened and len(reason) < 10:
        raise crud.Invalid("Dış denetçiye açma gerekçesini yazın (en az 10 karakter)")
    if bool(evidence["external_visible"]) == opened:
        raise crud.Conflict("Kanıt zaten " + ("dış denetçiye açık" if opened else "dış denetçiye kapalı"))
    c.db.execute("UPDATE tdr_evidence SET external_visible=?, updated_at=? WHERE id=?",
                 (1 if opened else 0, utcnow(), evidence["id"]))
    audit.log(c.db, c.principal, "EXTERNAL_ACCESS", EVIDENCE.name, evidence["id"],
              {"önceki": {"external_visible": evidence["external_visible"]}, "yeni": {"external_visible": int(opened)},
               "reason": reason or None})
    return evidence_context_data(c.db, evidence["id"])


def evidence_links_route(c):
    evidence = _visible_evidence(c)
    authz.check(c.principal, EVIDENCE, "write")
    crud.check_scope(c.db, EVIDENCE, c.principal, evidence)
    _evidence_links(c.db, evidence["id"], c.body, replace=True)
    audit.log(c.db, c.principal, "LINK", EVIDENCE.name, evidence["id"], c.body)
    return evidence_context_data(c.db, evidence["id"])


def evidence_context_data(db, evidence_id):
    item = crud.get(db, EVIDENCE, evidence_id)
    item["files"] = rows(db, "SELECT * FROM tdr_evidence_files WHERE evidence_id=? ORDER BY version DESC", (evidence_id,))
    for key, (table, col, target) in EVIDENCE_LINKS.items():
        res = RESOURCES[target]
        item[key] = rows(db, f"SELECT t.* FROM {res.table} t JOIN tdr_{table} m ON m.{col}=t.id WHERE m.evidence_id=? "
                             "ORDER BY t.id", (evidence_id,))
    item["executions"] = rows(db, """SELECT x.id, x.status, x.executed_at, x.audit_id, c.code AS control_code,
        v.version FROM tdr_execution_evidence v JOIN tdr_executions x ON x.id=v.execution_id
        JOIN tdr_controls c ON c.id=x.control_id WHERE v.evidence_id=? ORDER BY x.executed_at DESC""", (evidence_id,))
    item["expiring"] = bool(item["expires_at"] and str(item["expires_at"]) <= (
        date.today() + timedelta(days=int(policy(db, "grc.evidence_warning_days", 30)))).isoformat())
    return item


def evidence_context(c):
    authz.check(c.principal, EVIDENCE, "read")
    _visible_evidence(c)
    return evidence_context_data(c.db, c.params["id"])


# ------------------------------------------------------------------ denetimler

def _validate_audit(audit_row):
    if not isinstance(audit_row.get("name"), str) or not audit_row["name"].strip():
        raise crud.Invalid("Denetim adı gerekli")
    for key, label in (("planned_start", "Planlanan başlangıç"), ("planned_end", "Planlanan bitiş"),
                       ("actual_start", "Gerçekleşen başlangıç"), ("actual_end", "Gerçekleşen bitiş")):
        _date(audit_row.get(key), label)
    for start, end in (("planned_start", "planned_end"), ("actual_start", "actual_end")):
        if audit_row.get(start) and audit_row.get(end) and str(audit_row[end]) < str(audit_row[start]):
            raise crud.Invalid("Bitiş tarihi başlangıçtan önce olamaz")
    status = audit_row.get("status", "planned")
    if audit_row.get("actual_end") and not audit_row.get("actual_start"):
        raise crud.Invalid("Gerçekleşen bitiş için gerçekleşen başlangıç gerekli")
    if status == "planned" and audit_row.get("actual_start"):
        raise crud.Invalid("Planlanan denetimde gerçekleşen tarih bulunamaz")
    if status == "in_progress" and audit_row.get("actual_end"):
        raise crud.Invalid("Devam eden denetimde gerçekleşen bitiş bulunamaz")
    if status in ("in_progress", "completed", "closed") and not audit_row.get("actual_start"):
        raise crud.Invalid("Bu durum için gerçekleşen başlangıç gerekli")
    if status in ("completed", "closed"):
        if not audit_row.get("actual_end"):
            raise crud.Invalid("Tamamlanan denetimde gerçekleşen bitiş gerekli")
        if not (audit_row.get("conclusion") or "").strip() or not audit_row.get("opinion"):
            raise crud.Invalid("Tamamlanan denetimde sonuç yazısı ve genel görüş gerekli")
    if audit_row.get("kind") == "supplier" and not audit_row.get("supplier_id"):
        raise crud.Invalid("Tedarikçi denetiminde tedarikçi seçilmeli")


AUDIT_COMPLETION_CHECKS = []   # fn(db, audit_id) -> [engel açıklaması]; ör. gözden geçirilmemiş çalışma kâğıdı
AUDIT_SEALED_HOOKS = []        # fn(db, audit_id, principal, reason); sonuçlandırma ve düzeltmede (ör. rapor sürümü)
AUDIT_CONCLUDED_HOOKS = []     # fn(db, audit_id, principal, status); tamamlama, kapatma ve iptalde bir kez
AUDIT_START_CHECKS = []        # fn(db, audit_id) -> [engel açıklaması]; denetim başlatılırken (ör. ekip tarafsızlığı)
AUDIT_STATUSES = ("planned", "in_progress", "completed", "closed", "cancelled")
AUDIT_TRANSITIONS_DEFAULT = {"planned": ["in_progress", "cancelled"], "in_progress": ["completed"],
                             "completed": ["closed"], "closed": [], "cancelled": []}


def audit_transitions(db):
    """DNT-AN-14 (K-068): denetim durum geçiş tablosu (politika); tabloda olmayan geçiş reddedilir."""
    value = policy(db, "audit.transitions", AUDIT_TRANSITIONS_DEFAULT)
    return value if isinstance(value, dict) else AUDIT_TRANSITIONS_DEFAULT


def _audit_transitions_rule(value):
    from .core import subset_rule
    if not isinstance(value, dict) or set(value) != set(AUDIT_STATUSES):
        raise crud.Invalid("Değer her denetim durumu için geçilebilecek durumların listesi olmalı; durumlar: "
                           + ", ".join(AUDIT_STATUSES))
    for key, targets in value.items():
        subset_rule(AUDIT_STATUSES, key)(targets)
        if key in targets:
            raise crud.Invalid(f"{key}: durum kendisine geçiş listesinde olamaz")
    if set(value["completed"]) - {"closed"} or value["closed"] or value["cancelled"] or \
            {"planned"} & set(value["in_progress"]):
        raise crud.Invalid("Sonuçlandırılmış denetim yeniden açılamaz: completed yalnızca closed'a geçer, closed ve "
                           "cancelled boş kalır; başlamış denetim planned'a dönmez")


def untested_planned(db, audit_id):
    """DNT-AN-10: planlanan ama bu denetimde test sonucu kaydedilmemiş kontrollerin kodları."""
    planned = sorted({p["control_id"] for p in planned_controls(db, audit_id)})
    if not planned:
        return []
    tested = {r["control_id"] for r in rows(db, "SELECT DISTINCT control_id FROM tdr_executions WHERE audit_id=?",
                                            (audit_id,))}
    missing = [i for i in planned if i not in tested]
    if not missing:
        return []
    return [r["code"] for r in rows(db, f"SELECT code FROM tdr_controls WHERE id IN ({','.join('?' * len(missing))}) "
                                        "ORDER BY code", missing)]


def completion_blockers(db, audit_id):
    return [msg for check in AUDIT_COMPLETION_CHECKS for msg in check(db, audit_id)]


def audit_scope(db, audit_id):
    return ({r["standard_id"] for r in rows(db, "SELECT standard_id FROM tdr_audit_standards WHERE audit_id=?", (audit_id,))},
            {r["clause_id"] for r in rows(db, "SELECT clause_id FROM tdr_audit_clauses WHERE audit_id=?", (audit_id,))})


def _check_scope(db, audit_row, standards, clauses):
    if standards:
        found = rows(db, f"SELECT id FROM tdr_standards WHERE id IN ({','.join('?' * len(standards))})", sorted(standards))
        if len(found) != len(standards):
            raise crud.Invalid("Seçilen standart bulunamadı")
    members = {}
    if clauses:
        members = {r["id"]: r["standard_id"] for r in rows(
            db, f"SELECT id, standard_id FROM tdr_clauses WHERE id IN ({','.join('?' * len(clauses))})", sorted(clauses))}
    if set(members) != clauses or not set(members.values()) <= standards:
        raise crud.Invalid("Her madde seçilen standartlardan birine ait olmalı")
    if audit_row["status"] in ("in_progress", "completed", "closed"):
        if standards - set(members.values()):
            raise crud.Invalid("Her standart için en az bir kapsam maddesi seçin")
        if not standards and not (audit_row.get("scope") or "").strip():
            raise crud.Invalid("Standartsız denetimde iç kapsamı açıklayın")


def planned_controls(db, audit_id):
    """Dondurulmuş plan varsa o; yoksa kapsam maddelerine bugün eşli aktif kontroller (KS audit_planned_mappings)."""
    frozen = rows(db, "SELECT DISTINCT clause_id, control_id FROM tdr_audit_plan WHERE audit_id=?", (audit_id,))
    if frozen or one(db, "SELECT plan_captured_at FROM tdr_audits WHERE id=?", (audit_id,))["plan_captured_at"]:
        return frozen
    return rows(db, """SELECT DISTINCT ac.clause_id, cc.control_id FROM tdr_audit_clauses ac
        JOIN tdr_control_clauses cc ON cc.clause_id=ac.clause_id JOIN tdr_controls c ON c.id=cc.control_id AND c.active=1
        WHERE ac.audit_id=?""", (audit_id,))


def _save_audit(c, audit_id=None):
    authz.require_human(c.principal)
    authz.check(c.principal, AUDITS, "write")
    body = dict(c.body)
    guard_readonly(AUDITS, {k: v for k, v in body.items() if k != "expected_revision"})
    previous = crud.get(c.db, AUDITS, audit_id) if audit_id else None
    if previous:
        c.db.lock(f"audit:{audit_id}")
        previous = crud.get(c.db, AUDITS, audit_id)
    old_st, old_cl = audit_scope(c.db, audit_id) if previous else (set(), set())
    standards, clauses = old_st, old_cl
    scope_change = "standard_ids" in body or "clause_ids" in body
    if scope_change:
        if previous and not ("standard_ids" in body and "clause_ids" in body):
            raise crud.Invalid("Kapsam güncellemesinde standart ve madde listeleri birlikte gerekli")
        clauses = set(_ids(body.pop("clause_ids", []), "Maddeler"))
        if "standard_ids" in body:
            standards = set(_ids(body.pop("standard_ids"), "Standartlar"))
        else:
            standards = {r["standard_id"] for r in rows(
                c.db, f"SELECT DISTINCT standard_id FROM tdr_clauses WHERE id IN ({','.join('?' * len(clauses))})",
                sorted(clauses))} if clauses else set()
    process_ids = None
    if "process_ids" in body:
        process_ids = set(_ids(body.pop("process_ids"), "Süreçler"))
        if process_ids and len(rows(c.db, f"SELECT id FROM tdr_processes WHERE id IN ({','.join('?' * len(process_ids))})",
                                    sorted(process_ids))) != len(process_ids):
            raise crud.Invalid("Seçilen süreç bulunamadı")
    old_processes = {r["process_id"] for r in rows(c.db, "SELECT process_id FROM tdr_audit_processes WHERE audit_id=?",
                                                    (audit_id,))} if previous else set()
    revision = body.pop("expected_revision", None)
    if previous and (scope_change or revision is not None) and revision != previous["revision"]:
        raise crud.Conflict("Denetim değişmiş olabilir. Kaydı yenileyip tekrar deneyin.")
    unknown = set(body) - set(AUDITS.fields)
    if unknown:
        raise crud.Invalid("Geçersiz denetim alanları: " + ", ".join(sorted(unknown)))
    data = crud.clean(body)
    if not previous:
        data["code"] = crud.next_code(c.db, AUDITS)
    crud.validate(AUDITS, data, partial=bool(previous))
    merged = {"status": "planned", "kind": "internal", **(previous or {}), **data}
    if previous and merged["status"] != previous["status"] and previous["status"] not in CLOSED_AUDIT and \
            merged["status"] not in audit_transitions(c.db).get(previous["status"], []):
        allowed = [choice("audits", "status", s) for s in audit_transitions(c.db).get(previous["status"], [])]
        raise crud.Conflict(f"Denetim '{choice('audits', 'status', previous['status'])}' durumundan "
                            f"'{choice('audits', 'status', merged['status'])}' durumuna geçemez"
                            + (f"; izinli geçiş: {', '.join(allowed)}" if allowed else "") + " (denetim geçiş tablosu)")
    if previous and previous["status"] in CLOSED_AUDIT:
        if merged["status"] != previous["status"] and (previous["status"], merged["status"]) != ("completed", "closed"):
            raise crud.Conflict("Sonuçlandırılmış denetim tekrar açılamaz")
        if (old_st, old_cl) != (standards, clauses) or merged.get("scope") != previous["scope"] or \
                (process_ids is not None and process_ids != old_processes):
            raise crud.Conflict("Sonuçlandırılmış denetimin kapsamı değiştirilemez")
        changed = sorted(k for k, v in data.items() if k != "status" and str(v if v is not None else "") !=
                         str(previous.get(k) if previous.get(k) is not None else ""))
        if changed:
            raise crud.Conflict("Sonuçlandırılmış denetimin alanları değiştirilemez (" + ", ".join(changed) +
                                "). Düzeltme gerekiyorsa 'Düzeltme kaydet' ile gerekçeli düzeltme yapın.")
    _validate_audit(merged)
    completing = bool(audit_id) and merged["status"] in ("completed", "closed") and \
        previous["status"] not in ("completed", "closed")
    if "untested_reason" in data and not completing and not (previous and previous["status"] in CLOSED_AUDIT):
        if (data["untested_reason"] or "").strip():
            raise crud.Invalid("Test edilmeme gerekçesi denetim tamamlanırken yazılır")
        data.pop("untested_reason")
    if previous and merged["status"] == "in_progress" and previous["status"] == "planned":
        problems = [msg for check in AUDIT_START_CHECKS for msg in check(c.db, audit_id, merged)]
        if problems:
            raise crud.Conflict("Denetim başlatılamaz: " + "; ".join(problems))
    if completing:
        problems = completion_blockers(c.db, audit_id)
        if problems:
            raise crud.Conflict("Denetim tamamlanamaz: " + "; ".join(problems))
        missing = untested_planned(c.db, audit_id)
        if not missing:
            data.pop("untested_reason", None)
        elif policy(c.db, "audit.untested_requires_reason", True) and \
                len((merged.get("untested_reason") or "").strip()) < 20:
            raise crud.Invalid(f"{len(missing)} planlı kontrol bu denetimde test edilmedi ("
                               + ", ".join(missing[:5]) + (" …" if len(missing) > 5 else "") + "). Tamamlamak için "
                               "test edilmeme gerekçesini yazın (en az 20 karakter); gerekçe raporda kapsam sınırlaması "
                               "olarak yer alır.")
        elif data.get("untested_reason"):
            data["untested_reason"] = data["untested_reason"].strip()
    _check_scope(c.db, merged, standards, clauses)
    now = utcnow()
    if previous:
        data["updated_at"] = now
        sets = ", ".join(f"{k}=?" for k in data)
        c.db.execute(f"UPDATE tdr_audits SET {sets}{', ' if sets else ''}revision=revision+1 WHERE id=?",
                     (*data.values(), audit_id))
    else:
        data["created_at"] = now
        audit_id = c.db.execute(f"INSERT INTO tdr_audits ({', '.join(data)}) VALUES ({', '.join('?' * len(data))})",
                                tuple(data.values())).lastrowid
    if (standards, clauses) != (old_st, old_cl):
        c.db.execute("DELETE FROM tdr_audit_clauses WHERE audit_id=?", (audit_id,))
        c.db.execute("DELETE FROM tdr_audit_standards WHERE audit_id=?", (audit_id,))
        for sid in sorted(standards):
            c.db.execute("INSERT INTO tdr_audit_standards (audit_id, standard_id) VALUES (?,?)", (audit_id, sid))
        for cid in sorted(clauses):
            c.db.execute("INSERT INTO tdr_audit_clauses (audit_id, clause_id) VALUES (?,?)", (audit_id, cid))
    if process_ids is not None and process_ids != old_processes:
        c.db.execute("DELETE FROM tdr_audit_processes WHERE audit_id=?", (audit_id,))
        for pid in sorted(process_ids):
            c.db.execute("INSERT INTO tdr_audit_processes (audit_id, process_id) VALUES (?,?)", (audit_id, pid))
    if merged["status"] in CLOSED_AUDIT and (not previous or previous["status"] not in CLOSED_AUDIT):
        for link in planned_controls(c.db, audit_id):
            c.db.execute("INSERT INTO tdr_audit_plan (audit_id, clause_id, control_id) VALUES (?,?,?)",
                         (audit_id, link["clause_id"], link["control_id"]))
        c.db.execute("UPDATE tdr_audits SET plan_captured_at=? WHERE id=?", (now, audit_id))
        for hook in AUDIT_CONCLUDED_HOOKS:              # DNT-AN-20: açık kanıt talepleri iptal edilir
            hook(c.db, audit_id, c.principal, merged["status"])
        if merged["status"] != "cancelled":
            for hook in AUDIT_SEALED_HOOKS:
                hook(c.db, audit_id, c.principal, "Denetim sonuçlandırıldı")
    audit.log(c.db, c.principal, "UPDATE" if previous else "CREATE", AUDITS.name, audit_id,
              {**{k: v for k, v in data.items() if k not in ("created_at", "updated_at")},
               "standards_added": sorted(standards - old_st), "standards_removed": sorted(old_st - standards),
               "clauses_added": sorted(clauses - old_cl), "clauses_removed": sorted(old_cl - clauses),
               "processes": sorted(process_ids) if process_ids is not None else None})
    return audit_context_data(c.db, audit_id, c.principal)


def create_audit(c):
    return 201, _save_audit(c)


def correct_audit(c):
    """{fields: {alan: değer}, reason}: sonuçlandırılmış denetimde gerekçeli düzeltme (DNT-AN-08). Önceki ve yeni
    değerler değişmez düzeltme kaydına yazılır; rapor yeni sürüm olarak saklanır (DNT-AN-35)."""
    authz.require_human(c.principal)
    authz.check(c.principal, AUDITS, "write")
    audit_id = c.params["id"]
    c.db.lock(f"audit:{audit_id}")
    current = crud.get(c.db, AUDITS, audit_id)
    if current["status"] not in ("completed", "closed"):
        raise crud.Conflict("Düzeltme yalnızca sonuçlandırılmış denetimde yapılır; açık denetimi düzenleyin")
    fields, reason = c.body.get("fields"), str(c.body.get("reason") or "").strip()
    if not isinstance(fields, dict) or not fields:
        raise crud.Invalid("Düzeltilecek alanları gönderin")
    unknown = set(fields) - set(CORRECTABLE_AUDIT_FIELDS)
    if unknown:
        raise crud.Invalid("Bu alanlar düzeltilemez: " + ", ".join(sorted(unknown)) +
                           ". Düzeltilebilir: " + ", ".join(CORRECTABLE_AUDIT_FIELDS))
    if len(reason) < 20:
        raise crud.Invalid("Düzeltme gerekçesini yazın (en az 20 karakter)")
    data = crud.clean(dict(fields))
    crud.validate(AUDITS, data, partial=True)
    changes = audit.update_changes(current, data)
    if not changes["önceki"]:
        raise crud.Invalid("Gönderilen değerler mevcut değerlerle aynı; düzeltilecek bir şey yok")
    data = {k: data[k] for k in changes["önceki"]}
    _validate_audit({**current, **data})
    now = utcnow()
    c.db.execute("UPDATE tdr_audits SET " + ", ".join(f"{k}=?" for k in data) + ", updated_at=?, revision=revision+1 "
                 "WHERE id=?", (*data.values(), now, audit_id))
    record = {"önceki": changes["önceki"], "yeni": data}
    c.db.execute("INSERT INTO tdr_audit_corrections (audit_id, corrected_at, corrected_by, reason, changes_json) "
                 "VALUES (?,?,?,?,?)", (audit_id, now, c.principal.username, reason,
                                        json.dumps(record, ensure_ascii=False, default=str)))
    for hook in AUDIT_SEALED_HOOKS:
        hook(c.db, audit_id, c.principal, "Düzeltme: " + reason)
    audit.log(c.db, c.principal, "CORRECT", AUDITS.name, audit_id, {**record, "reason": reason})
    return audit_context_data(c.db, audit_id, c.principal)


def update_audit(c):
    return _save_audit(c, c.params["id"])


def audit_context_data(db, audit_id, principal=None):
    item = crud.get(db, AUDITS, audit_id)
    standards, clauses = audit_scope(db, audit_id)
    item["standards"] = rows(db, "SELECT s.* FROM tdr_standards s JOIN tdr_audit_standards a ON a.standard_id=s.id "
                                 "WHERE a.audit_id=? ORDER BY s.code", (audit_id,))
    item["clauses"] = rows(db, "SELECT c.id, c.code, c.title, c.standard_id FROM tdr_clauses c JOIN tdr_audit_clauses a "
                               "ON a.clause_id=c.id WHERE a.audit_id=? ORDER BY c.standard_id, c.code", (audit_id,))
    item["processes"] = rows(db, "SELECT p.id, p.code, p.name, p.process_type FROM tdr_processes p JOIN tdr_audit_processes a "
                                 "ON a.process_id=p.id WHERE a.audit_id=? ORDER BY p.code", (audit_id,))
    plan = planned_controls(db, audit_id)
    planned_ids = sorted({p["control_id"] for p in plan})
    tested = {r["control_id"] for r in rows(db, "SELECT DISTINCT control_id FROM tdr_executions WHERE audit_id=?",
                                            (audit_id,))}
    ids = sorted(set(planned_ids) | tested)
    controls = rows(db, f"SELECT * FROM tdr_controls WHERE id IN ({','.join('?' * len(ids))}) ORDER BY code", ids) if ids else []
    clause_codes = {}
    for p in plan:
        clause_codes.setdefault(p["control_id"], []).append(p["clause_id"])
    counts = {r: 0 for r in RESULTS}
    counts["untested"] = 0
    for control in controls:
        last = latest_execution(db, control["id"], audit_id)
        control["result"] = last["status"] if last else "untested"
        control["result_at"] = last["executed_at"] if last else None
        control["execution_id"] = last["id"] if last else None
        control["planned"] = control["id"] in planned_ids
        control["clause_ids"] = clause_codes.get(control["id"], [])
        if control["planned"]:
            counts[control["result"]] += 1
    item["controls"] = controls
    item["counts"] = counts
    planned_n = len(planned_ids)
    completed = counts["pass"] + counts["fail"]
    item["progress"] = {"planned": planned_n, "completed": completed,
                        "completion_pct": round(100 * completed / planned_n, 1) if planned_n else None,
                        "pass_pct": round(100 * counts["pass"] / completed, 1) if completed else None}
    item["findings"] = rows(db, """SELECT f.*, c.code AS control_code FROM tdr_findings f
        LEFT JOIN tdr_controls c ON c.id=f.control_id WHERE f.audit_id=? ORDER BY f.id DESC""", (audit_id,))
    scope_ids = ids or [0]
    # DNT-AN-46: başka denetimlerin bulguları dış denetçiye gösterilmez (yalnızca atandığı denetimin bulguları)
    item["other_open_findings"] = [] if _external(principal) else rows(db, f"""SELECT f.*, c.code AS control_code
        FROM tdr_findings f LEFT JOIN tdr_controls c ON c.id=f.control_id WHERE COALESCE(f.audit_id,0)<>?
        AND f.status IN ('open','in_progress') AND f.control_id IN ({','.join('?' * len(scope_ids))}) ORDER BY f.id DESC""",
        (audit_id, *scope_ids))
    visible, args = evidence_filter(principal, "e")
    item["evidence"] = rows(db, "SELECT e.* FROM tdr_evidence e JOIN tdr_evidence_audits m ON m.evidence_id=e.id "
                                f"WHERE m.audit_id=? AND {visible} ORDER BY e.id DESC", (audit_id, *args))
    item["blockers"] = completion_blockers(db, audit_id) if item["status"] in ("planned", "in_progress") else []
    item["corrections"] = [{**r, "changes": json.loads(r.pop("changes_json"))} for r in rows(
        db, "SELECT id, corrected_at, corrected_by, reason, changes_json FROM tdr_audit_corrections WHERE audit_id=? "
            "ORDER BY id DESC", (audit_id,))]
    item["correctable_fields"] = list(CORRECTABLE_AUDIT_FIELDS)
    item["untested_requires_reason"] = bool(policy(db, "audit.untested_requires_reason", True))
    for hook in AUDIT_CONTEXT_EXTRAS:
        hook(db, item, principal)
    return item


AUDIT_CONTEXT_EXTRAS = []      # fn(db, denetim, principal): bağlama ek bilgi (kanıt talepleri, çalışma kâğıtları)


def audit_context(c):
    authz.check(c.principal, AUDITS, "read")
    authz.require_audit(c.principal, c.params["id"])
    return audit_context_data(c.db, c.params["id"], c.principal)


def finding_context(c):
    authz.check(c.principal, FINDINGS, "read")
    finding = crud.get(c.db, FINDINGS, c.params["id"])
    if not FINDINGS.can_read(c.principal, finding):
        raise crud.NotFound("Bulgu bulunamadı")
    finding["actions"] = rows(c.db, "SELECT * FROM tdr_grc_actions WHERE finding_id=? ORDER BY due_date", (finding["id"],))
    finding["closure_needs_reason"] = closure_needs_reason(c.db, finding["id"], finding["severity"])
    finding["root_cause_required"] = finding["severity"] in _list_policy(        # DNT-AN-25 (K-068)
        c.db, "finding.closure_requires_root_cause", ROOT_CAUSE_DEFAULT)
    finding["history"] = rows(c.db, "SELECT from_status, to_status, note, no_action_reason, changed_by, changed_at "
                                    "FROM tdr_finding_history WHERE finding_id=? ORDER BY id DESC", (finding["id"],))
    finding["control"] = one(c.db, "SELECT id, code, name, owner FROM tdr_controls WHERE id=?", (finding["control_id"],)) \
        if finding["control_id"] else None
    if finding["execution_id"]:
        execution = crud.get(c.db, EXECUTIONS, finding["execution_id"])
        execution["provenance"] = json.loads(execution.pop("provenance_json"))
        execution.pop("definition_json")
        finding["execution"] = execution
    else:
        finding["execution"] = None
    finding["clause"] = one(c.db, """SELECT cl.id, cl.code, cl.title, s.code AS standard_code, s.version AS standard_version
        FROM tdr_clauses cl JOIN tdr_standards s ON s.id=cl.standard_id WHERE cl.id=?""", (finding["clause_id"],)) \
        if finding["clause_id"] else None
    from .grc_library import finding_impact_data
    finding["impact"] = finding_impact_data(c.db, finding)
    return finding


# ------------------------------------------------------------------ uyum göstergesi ve pano

def _first_line(db, candidates, today=None):
    """KNT-AN-19, KNT-AN-30 (K-067): kontrol bazında son dönem icra sonucu, testi geciken kontrolde son testten bu yana
    istisnalı / yapılamayan icralar ve geçerli istisnalar."""
    ids = [k["id"] for k in candidates] or [0]
    marks = ",".join("?" * len(ids))
    last, alerts = {}, {}
    for t in rows(db, f"""SELECT control_id, id, code, period_key, result, exceptions, performed_at,
            COALESCE(period_end, due_date) AS period_end FROM tdr_control_tasks WHERE status='completed'
            AND control_id IN ({marks}) ORDER BY control_id, COALESCE(period_end, due_date) DESC, id DESC""", ids):
        last.setdefault(t["control_id"], t)
        alerts.setdefault(t["control_id"], []).append(t)
    excepted = {}
    for e in _compliance.active_exceptions(db, ids):
        excepted.setdefault(e["control_id"], []).append({"id": e["id"], "code": e["code"], "end_date": e["end_date"]})
    since_default = ((today or date.today()) - timedelta(days=365)).isoformat()
    for k in candidates:
        t = last.get(k["id"])
        k["task_result"] = {"id": t["id"], "code": t["code"], "period_key": t["period_key"], "result": t["result"],
                            "exceptions": t["exceptions"]} if t else None
        k["exceptions"] = excepted.get(k["id"], [])
        k["task_alerts"] = []
        if k["test"]["state"] in ("overdue", "never"):
            since = str(k["executed_at"])[:10] if k.get("executed_at") else since_default
            k["task_alerts"] = [{"id": x["id"], "code": x["code"], "period_key": x["period_key"], "result": x["result"]}
                                for x in alerts.get(k["id"], [])
                                if x["result"] in ("exceptions", "not_performed") and str(x["performed_at"] or "")[:10] >= since][:10]


def compliance_data(db, standard=None, process=None, audit_id=None, first_line=True):
    params = []
    where = []
    if process:
        where.append("EXISTS (SELECT 1 FROM tdr_control_processes p WHERE p.control_id=c.id AND p.process_id=?)")
        params.append(process)
    if audit_id:
        crud.get(db, AUDITS, audit_id)
        plan = planned_controls(db, audit_id)
        if standard:
            allowed = {r["id"] for r in rows(db, "SELECT id FROM tdr_clauses WHERE standard_id=?", (standard,))}
            plan = [p for p in plan if p["clause_id"] in allowed]
        ids = sorted({p["control_id"] for p in plan}) or [0]
        where.append(f"c.id IN ({','.join('?' * len(ids))})")
        params += ids
    else:
        where.append("c.active=1")
        if standard:
            where.append("EXISTS (SELECT 1 FROM tdr_control_clauses cc JOIN tdr_clauses cl ON cl.id=cc.clause_id "
                         "WHERE cc.control_id=c.id AND cl.standard_id=?)")
            params.append(standard)
    candidates = rows(db, "SELECT c.id, c.code, c.name, c.frequency, c.test_frequency, c.criticality, c.execution_mode, c.owner, c.active "
                          "FROM tdr_controls c WHERE " + " AND ".join(where) + " ORDER BY c.code", params)
    counts = {r: 0 for r in RESULTS}
    counts["untested"] = 0
    overdue = timely = 0
    for control in candidates:
        last = latest_execution(db, control["id"], audit_id)
        status = last["status"] if last else "untested"
        counts[status] += 1
        control.update({"status": status, "executed_at": last["executed_at"] if last else None,
                        "execution_id": last["id"] if last else None, "audit_id": last["audit_id"] if last else None})
        control["test"] = test_state(control, last)
        overdue += control["test"]["state"] in ("overdue", "never")
        # KNT-AN-41 (K-060): tamamlanmış test = sonucu olan ve test sıklığına göre vadesi geçmemiş test; denetim bazlı
        # görünümde denetimin kendi testi sayılır (zamanlama denetim planındadır)
        timely += status in ("pass", "fail") and (bool(audit_id) or control["test"]["state"] != "overdue")
    if first_line:
        _first_line(db, candidates)
    n = len(candidates)
    tested = counts["pass"] + counts["fail"]
    completed = timely
    clause_count = mapped = None
    if audit_id or standard:
        clause_sql = "SELECT id FROM tdr_clauses cl WHERE applicable=1"
        clause_params = []
        if standard:
            clause_sql += " AND standard_id=?"
            clause_params.append(standard)
        if audit_id:
            clause_sql += " AND id IN (SELECT clause_id FROM tdr_audit_clauses WHERE audit_id=?)"
            clause_params.append(audit_id)
        clause_ids = [r["id"] for r in rows(db, clause_sql, clause_params)]
        clause_count = len(clause_ids)
        if audit_id:
            mapped_set = {p["clause_id"] for p in planned_controls(db, audit_id)}
        else:
            mapped_set = {r["clause_id"] for r in rows(db, "SELECT cc.clause_id FROM tdr_control_clauses cc JOIN "
                                                           "tdr_controls c ON c.id=cc.control_id WHERE c.active=1")}
        if process:
            in_process = {r["control_id"] for r in rows(db, "SELECT control_id FROM tdr_control_processes WHERE process_id=?",
                                                        (process,))}
            source = planned_controls(db, audit_id) if audit_id else rows(
                db, "SELECT cc.clause_id, cc.control_id FROM tdr_control_clauses cc JOIN tdr_controls c ON c.id=cc.control_id "
                    "WHERE c.active=1")
            mapped_set = {p["clause_id"] for p in source if p["control_id"] in in_process}
        mapped = len(set(clause_ids) & mapped_set)
    return {"filter": {"standard_id": standard, "process_id": process, "audit_id": audit_id},
            "total_controls": n, "completed": completed, "pending": n - completed,
            "completion_pct": round(100 * completed / n, 1) if n else None,
            "pass_pct": round(100 * counts["pass"] / tested, 1) if tested else None, "tested": tested,
            "indicative_pct": round(100 * counts["pass"] / n, 1) if n else None,
            "counts": counts, "overdue_tests": overdue, "clause_count": clause_count, "mapped_clauses": mapped,
            "framework_coverage_pct": round(100 * mapped / clause_count, 1) if clause_count else None,
            "evaluation_type": "Denetim bazlı test" if audit_id else "Çapraz kapsam ön değerlendirmesi",
            "task_warnings": sum(1 for k in candidates if k.get("task_alerts")),
            "with_exceptions": sum(1 for k in candidates if k.get("exceptions")),
            "disclaimer": DISCLAIMER, "controls": candidates}


def _positive(query, name):
    value = query.get(name)
    if not value:
        return None
    if not value.isdigit() or int(value) <= 0:
        raise crud.Invalid("Filtre kimliği pozitif sayı olmalı")
    return int(value)


def external_view(db, principal):
    """KNT-AN-44 (K-067): dış denetçi izlenebilirliği ve Uyum Panosunu yalnızca `external.compliance_view` açıksa ve
    yalnızca atandığı denetimlerin kapsamıyla görür."""
    if not policy(db, "external.compliance_view", False):
        raise crud.Forbidden("Dış denetçi izlenebilirliği ve Uyum Panosunu göremez (kurum kararı: "
                             "Politika Parametreleri → external.compliance_view)")
    return sorted(principal.audits)


def compliance(c):
    authz.check(c.principal, CONTROLS, "read")
    audit_id = _positive(c.query, "audit_id")
    if _external(c.principal):
        external_view(c.db, c.principal)
        if not audit_id or audit_id not in c.principal.audits:
            raise crud.Invalid("Size atanmış bir denetim seçin")
        if _positive(c.query, "process_id"):
            raise crud.Invalid("Dış denetçi görünümünde süreç süzgeci yoktur")
        return compliance_data(c.db, _positive(c.query, "standard_id"), None, audit_id, first_line=False)
    return compliance_data(c.db, _positive(c.query, "standard_id"), _positive(c.query, "process_id"), audit_id)


# ------------------------------------------------------------------ aylık gösterge görüntüsü (KNT-AN-43, K-067)

SNAPSHOTS = Resource("compliance_snapshots", "Uyum Göstergesi Geçmişi", {
    "period": "TEXT NOT NULL", "scope": "TEXT NOT NULL", "standard_id": fk("standards", False),
    "metrics_json": "TEXT NOT NULL", "created_at": "TIMESTAMP NOT NULL"},
    module=M, api=("list",), search=(), immutable=True, write_roles={"ADMIN"}, unique=(("period", "scope"),))


def compliance_metrics(db):
    """Kurum geneli göstergeler: aylık görüntü ve panodaki eğilim aynı hesabı kullanır."""
    summary = compliance_data(db, first_line=False)
    today = _today()
    tasks = _tasks.stats(db)
    states = {"compliant": 0, "partial": 0, "non_compliant": 0, "not_assessed": 0, "exception": 0}
    for o in rows(db, "SELECT id FROM tdr_obligations WHERE status='active' AND applicability='applicable'"):
        states[_compliance.obligation_state(db, o["id"])["state"]] += 1
    return {"controls": summary["total_controls"], "completion_pct": summary["completion_pct"],
            "pass_pct": summary["pass_pct"], "overdue_tests": summary["overdue_tests"],
            "findings_open": one(db, "SELECT COUNT(*) AS n FROM tdr_findings WHERE status IN ('open','in_progress')")["n"],
            "findings_overdue": one(db, "SELECT COUNT(*) AS n FROM tdr_findings WHERE status IN ('open','in_progress') "
                                        "AND due_date < ?", (today,))["n"],
            "actions_overdue": one(db, "SELECT COUNT(*) AS n FROM tdr_grc_actions WHERE status IN ('open','in_progress') "
                                       "AND due_date < ?", (today,))["n"],
            "task_on_time_pct": tasks["on_time_pct"], "task_overdue": tasks["overdue"],
            "obligations": states,
            "exceptions_active": one(db, "SELECT COUNT(*) AS n FROM tdr_policy_exceptions WHERE status='approved' "
                                         "AND end_date >= ?", (today,))["n"]}


def snapshot_compliance(db, principal, today=None):
    """Ayda bir (ayın ilk çalışmasında) kurum geneli ve uyum kapsamındaki her standart için göstergeleri değişmez kayıt
    olarak saklar; günlük iş (grc.run) çağırır. Dönüş: yazılan dönem (o ay zaten alındıysa None)."""
    period = (today or date.today()).strftime("%Y-%m")
    if one(db, "SELECT id FROM tdr_compliance_snapshots WHERE period=? AND scope='all'", (period,)):
        return None
    now = utcnow()
    db.execute("INSERT INTO tdr_compliance_snapshots (period, scope, standard_id, metrics_json, created_at) "
               "VALUES (?,?,?,?,?) ON CONFLICT DO NOTHING",
               (period, "all", None, json.dumps(compliance_metrics(db)), now))
    for s in rows(db, "SELECT id FROM tdr_standards WHERE active=1 ORDER BY id"):
        data = compliance_data(db, standard=s["id"], first_line=False)
        metrics = {k: data[k] for k in ("total_controls", "completion_pct", "pass_pct", "overdue_tests",
                                        "framework_coverage_pct", "clause_count", "mapped_clauses")}
        db.execute("INSERT INTO tdr_compliance_snapshots (period, scope, standard_id, metrics_json, created_at) "
                   "VALUES (?,?,?,?,?) ON CONFLICT DO NOTHING", (period, f"standard:{s['id']}", s["id"],
                                                                 json.dumps(metrics), now))
    audit.log(db, principal, "CREATE", "compliance_snapshots", None, {"period": period},
              description="Aylık uyum göstergesi görüntüsü")
    return period


def compliance_trend(db, months=13):
    out = []
    for r in rows(db, "SELECT period, metrics_json FROM tdr_compliance_snapshots WHERE scope='all' "
                      "ORDER BY period DESC LIMIT ?", (months,)):
        out.append({"period": r["period"], **json.loads(r["metrics_json"])})
    return list(reversed(out))


def overview(c):
    authz.check(c.principal, CONTROLS, "read")
    if _external(c.principal):
        raise crud.Forbidden("Kurum geneli özet dış denetçiye açık değildir")
    db = c.db
    today = _today()
    warn = (date.today() + timedelta(days=int(policy(db, "grc.evidence_warning_days", 30)))).isoformat()
    summary = compliance_data(db)
    findings = rows(db, "SELECT severity AS key, COUNT(*) AS count FROM tdr_findings WHERE status IN ('open','in_progress') "
                        "GROUP BY severity")
    standards = []
    for s in rows(db, "SELECT id, code, name, version FROM tdr_standards WHERE active=1 ORDER BY code"):
        data = compliance_data(db, standard=s["id"])
        standards.append({**s, "controls": data["total_controls"], "completion_pct": data["completion_pct"],
                          "pass_pct": data["pass_pct"], "framework_coverage_pct": data["framework_coverage_pct"],
                          "clause_count": data["clause_count"], "mapped_clauses": data["mapped_clauses"]})
    return {
        "controls": {k: summary[k] for k in ("total_controls", "completed", "completion_pct", "pass_pct",
                                              "indicative_pct", "counts", "overdue_tests")},
        "findings_open": sum(f["count"] for f in findings), "findings_by_severity": findings,
        "findings_overdue": one(db, "SELECT COUNT(*) AS n FROM tdr_findings WHERE status IN ('open','in_progress') "
                                    "AND due_date < ?", (today,))["n"],
        "actions_overdue": one(db, "SELECT COUNT(*) AS n FROM tdr_grc_actions WHERE status IN ('open','in_progress') "
                                   "AND due_date < ?", (today,))["n"],
        "actions_validation": one(db, "SELECT COUNT(*) AS n FROM tdr_grc_actions WHERE status='validation'")["n"],
        "evidence_expiring": one(db, "SELECT COUNT(*) AS n FROM tdr_evidence WHERE status='current' AND expires_at <= ?",
                                 (warn,))["n"],
        "documents_review_due": one(db, "SELECT COUNT(*) AS n FROM tdr_documents WHERE status='active' AND review_date <= ?",
                                    (today,))["n"],
        "audits_active": rows(db, "SELECT id, code, name, status, planned_end, kind FROM tdr_audits WHERE status IN "
                                  "('planned','in_progress') ORDER BY planned_start"),
        "standards": standards, "disclaimer": DISCLAIMER, "tasks": _tasks.stats(db),
        "trend": compliance_trend(db),
    }


# ------------------------------------------------------------------ kayıt

def register(app):
    from . import grc_archive, grc_library, grc_trace
    grc_library.register(app)
    grc_trace.register(app)
    app.route("GET", API + "/assurance/search", grc_archive.search)
    app.route("GET", API + "/audits/{id}/history", grc_archive.audit_history)
    app.route("GET", API + "/controls/{id}/context", control_context)
    app.route("POST", API + "/controls/{id}/links", set_links)
    app.route("POST", API + "/controls/{id}/run", run_control)
    app.route("POST", API + "/grc/run-automatic", run_all_route)
    app.route("GET", API + "/grc/automations", automations)
    app.route("POST", API + "/executions", create_execution)
    app.route("GET", API + "/executions/{id}/context", execution_context)
    app.route("POST", API + "/evidence/upload", upload_evidence, max_body=MAX_UPLOAD_BODY)
    app.route("POST", API + "/evidence/{id}/files", add_version, max_body=MAX_UPLOAD_BODY)
    app.route("GET", API + "/evidence/{id}/files/{version}", download)
    app.route("POST", API + "/evidence/{id}/links", evidence_links_route)
    app.route("GET", API + "/evidence/{id}/context", evidence_context)
    app.route("POST", API + "/audits", create_audit)
    app.route("PATCH", API + "/audits/{id}", update_audit)
    app.route("POST", API + "/audits/{id}/correct", correct_audit)
    app.route("GET", API + "/audits/{id}/context", audit_context)
    app.route("GET", API + "/findings/{id}/context", finding_context)
    app.route("POST", API + "/grc_actions/{id}/progress", progress_action)
    app.route("POST", API + "/grc_actions/{id}/return", return_action)
    app.route("POST", API + "/evidence/{id}/external-access", external_access)
    app.route("GET", API + "/grc/compliance", compliance)
    app.route("GET", API + "/grc/overview", overview)
    _assurance.register(app)
    _compliance.register(app)
    _access.register(app)
    _tasks.register(app)


DEFAULT_POLICIES = {
    "finding.closure_requires_action": (["high", "critical"], "Bu önemdeki bulgu, doğrulanmış (tamamlanmış) en az bir "
                                        "düzeltici faaliyet olmadan kapatılamaz; DÖF'süz kapanışta gerekçe (en az 20 "
                                        "karakter) zorunludur ve bulguda saklanır (DNT-AN-24). Boş liste kuralı kapatır."),
    "grc.evidence_warning_days": (30, "Kanıt geçerlilik sonu bu kadar gün içinde ise uyarı verilir."),
    "audit.untested_requires_reason": (True, "Planlanan kontrollerden bu denetimde test edilmeyenler varsa denetim "
                                             "ancak test edilmeme gerekçesiyle (en az 20 karakter) tamamlanır; gerekçe "
                                             "raporda kapsam sınırlaması olarak yer alır (DNT-AN-10)."),
    "control_test.independence": (True, "Kontrolün sahibi, uygulayıcısı veya örneklemdeki icrayı yapan ya da onaylayan "
                                        "kişi o kontrolün testini (kontrol sonucu) elle kaydedemez; üçüncü hat "
                                        "bağımsızlığı (KNT-AN-17). false yalnızca küçük ekiplerde bilinçli kabulle."),
    "external.compliance_view": (False, "true: dış denetçi izlenebilirliği ve Uyum Panosunu yalnızca atandığı "
                                        "denetimlerin standartları, maddeleri ve kontrolleriyle süzülmüş görür; risk, "
                                        "doküman, yükümlülük ve istisna sütunları gizlidir. false (varsayılan): dış "
                                        "denetçi yalnızca denetim kayıtlarını görür. Kurum kararıdır (KNT-AN-44)."),
    # K-068 (Bölüm 06)
    "audit.transitions": (AUDIT_TRANSITIONS_DEFAULT, "Denetim durum geçiş tablosu: her durumdan geçilebilecek durumlar. "
                                                     "Tabloda olmayan geçiş reddedilir; sonuçlandırılmış denetim yeniden "
                                                     "açılmaz (DNT-AN-14)."),
    "audit.results_require_start": (True, "Test sonucu yalnızca başlatılmış (Devam ediyor) denetime kaydedilir; "
                                          "Planlandı durumundaki denetime sonuç yazılmaz (DNT-AN-14)."),
    "finding.closure_requires_root_cause": (ROOT_CAUSE_DEFAULT, "Bu önemdeki bulgu kök neden yazılmadan kapatılamaz "
                                                                "(ISO 9001 md. 10.2.1, DNT-AN-25). Boş liste kuralı "
                                                                "kapatır."),
    "finding.due_days": (FINDING_DUE_DEFAULT, "Başarısız testin açtığı bulgunun önem derecesine göre hedef süresi (gün) "
                                              "(DNT-AN-27)."),
    "audit.external_read_log": (True, "Dış denetçinin her başarılı okuması (liste, kayıt, bağlam, rapor) iz kaydına "
                                      "yazılır; indirme ayrıca kaydedilir (DNT-AN-48)."),
    "action.verification_requires_test": ([], "Bu öncelikteki düzeltici faaliyetin etkinliği yalnızca başarılı yeniden "
                                              "test sonucu seçilerek doğrulanır (DNT-AN-32). Boş liste: test bağı "
                                              "isteğe bağlıdır."),
}


POLICY_RULES["audit.untested_requires_reason"] = lambda v: _bool_rule(v, "Değer")


def seed(db):
    for code, (value, description) in DEFAULT_POLICIES.items():
        db.execute("INSERT INTO tdr_policies (code, value_json, description) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                   (code, json.dumps(value), description))
    _assurance.seed(db)
    _compliance.seed(db)
    _access.seed(db)
    _tasks.seed(db)


from . import access_reviews as _access, assurance as _assurance, compliance as _compliance  # noqa: E402
from . import control_tasks as _tasks  # noqa: E402  (kaynak tanımları bu modülün tablolarına bağlıdır)
# Kontrolün görev ayarı yazılınca bu dönemin görevi hemen açılır; okuma istekleri görev üretmez (PLT-AN-41).
CONTROLS.after_insert = lambda db, record_id, data, principal: _tasks._control_written(db, record_id, data, None, principal)
CONTROLS.after_update = _tasks._control_written


def _register_policy_rules():                      # PLT-AN-20, K-062: her parametrenin doğrulayıcısı vardır
    from .core import bool_rule, int_rule, keyed_ints_rule, subset_rule
    levels = ("low", "medium", "high", "critical")
    POLICY_RULES.update({"audit.transitions": _audit_transitions_rule,
                         "audit.results_require_start": bool_rule(),
                         "audit.external_read_log": bool_rule(),
                         "finding.closure_requires_root_cause": subset_rule(levels, "Bulgu önemleri"),
                         "finding.due_days": keyed_ints_rule(("critical", "high", "medium", "low"), 1, 730,
                                                             "Hedef süreler (gün)", ascending=True),
                         "action.verification_requires_test": subset_rule(levels, "Faaliyet öncelikleri"),
                         "control_test.independence": bool_rule(), "external.compliance_view": bool_rule(),
                         "finding.closure_requires_action": subset_rule(("low", "medium", "high", "critical"),
                                                                        "Bulgu önemleri"),
                         "grc.evidence_warning_days": int_rule(1, 365, "Uyarı süresi (gün)")})


_register_policy_rules()
