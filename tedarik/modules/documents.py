"""Doküman yönetimi (ISO 9001 7.5 "Dokümante edilmiş bilgi"). K-020, K-040.

- Tanımlama (7.5.2): tür ve süreç kısaltmasından üretilen kod (ör. PR-OLY-001), başlık, tür, süreç, klasör, birim,
  sahip, kontrol eden, onaylayan, gizlilik. Kod şeması ve tür kısaltmaları politikadır (`documents.types`,
  `documents.code_format`); kod ilk yayından sonra değişmez.
- Hiyerarşi: politika → süreç tanımı → prosedür → talimat → form → kayıt. Hangi türün hangi türün altına bağlanacağı
  politikadadır; alt doküman süreci seçilmemişse üst dokümanın sürecini alır.
- Klasörler: yönetici düzenler; yeni doküman türüne ve sürecinin kategorisine göre klasöre kendiliğinden yerleşir.
- Gözden geçirme ve onay (7.5.2 c): taslak → kontrolde → onayda → yayımlandı. Hazırlayan, kontrol eden ve onaylayan
  üç ayrı kişidir (`documents.check_step`). Ret ve iade gerekçe ister.
- Değişiklik kontrolü (7.5.3.2): her yayın değiştirilemez bir revizyon kaydı (numara, revizyon nedeni, değişiklik
  özeti, hazırlayan, kontrol eden, onaylayan, dosya özeti) bırakır. Yeni revizyon nedenle başlar; o sürece kadar son
  yayımlanan revizyon geçerlidir. Bütün yaşam döngüsü olayları değiştirilemez geçmişte durur.
- Arşiv: yürürlükten kaldırılan doküman arşive geçer; değiştirilemez, yerine geçen doküman ve saklama bitişi tutulur.
- Erişim ve koruma (7.5.3.1): gizli dokümanın dosyası süreç bazlı açılır (süreç sahibi, süreç ve doküman birimi,
  doküman sorumluları, Yönetici, iç denetçi, okundu beyanı istenen kişi); SHA-256 her indirmede doğrulanır.
- Saklama (7.5.3.2): kayıt türündeki dokümanda saklama süresi. Yayımda geçerlilik ve sonraki gözden geçirme tarihi;
  değişiklik gerekmiyorsa "gözden geçirildi" kaydıyla tarih ileri alınır.
"""
import hashlib
import json
import mimetypes
import re
from datetime import date, timedelta

from .. import audit, auth as authz, crud, files
from ..db import one, rows, utcnow
from ..http import API, MAX_UPLOAD_BODY, Raw
from ..labels import CHOICES
from ..schema import Resource, fk
from . import reminder
from .core import POLICIES, POLICY_RULES, policy, process_abbreviation, seed_categories

M = "documents"
TYPES = ("policy", "process", "procedure", "instruction", "form", "plan", "standard", "guideline", "contract_clause",
         "record")
ENDED = ("archived", "obsolete", "retired", "disposed")
LEVELS = ("public", "internal", "confidential", "restricted")
REASONS = ("periodic_review", "process_change", "regulation_change", "audit_finding", "risk_or_incident",
           "organization_change", "improvement", "correction", "other")
EVENTS = ("created", "submitted", "checked", "returned", "approved", "revision_started", "review_confirmed", "archived",
          "disposal_proposed", "disposal_rejected", "retention_extended", "disposed")       # imha kararı: K-070
# SDV-AN-20 (K-070): revizyon nedeninin bağlanabileceği kayıtlar (kaynak -> tablo); modülü kapalı olan seçilmez
REF_TYPES = {"findings": "tdr_findings", "grc_actions": "tdr_grc_actions", "supplier_risks": "tdr_supplier_risks",
             "loss_events": "tdr_loss_events", "privacy_breaches": "tdr_privacy_breaches",
             "bc_incidents": "tdr_bc_incidents", "obligations": "tdr_obligations"}
FLOW_DAYS = {"in_check": 5, "in_review": 5}
# SDV-AN-14: referans bağlantısı yürürlükteki içeriğin parçasıdır; yayımlanmış dokümanda yalnızca yeni revizyonla değişir
EDITABLE_WHEN_PUBLISHED = {"owner", "approver", "reviewer", "process_id", "org_unit_id", "confidentiality",
                           "review_period_months", "retention_years", "folder_id", "parent_id", "description"}

FOLDERS = Resource("document_folders", "Doküman Klasörleri", {
    "code": "TEXT NOT NULL UNIQUE", "name": "TEXT NOT NULL", "parent_id": fk("document_folders", False),
    "category_id": fk("process_categories", False), "doc_types": "TEXT", "description": "TEXT", "position": "INTEGER",
    "active": "INTEGER NOT NULL DEFAULT 1",
    "external": "INTEGER"},     # SDV-AN-10 (K-070): dış kaynaklı dokümanların klasörü (kurulumda "Dış kaynaklı dokümanlar")
    module=M, write="admin", code_prefix="KLS", search=("code", "name", "description"))

DOCUMENTS = Resource("documents", "Dokümanlar", {
    "code": "TEXT NOT NULL UNIQUE", "title": "TEXT NOT NULL", "category": "TEXT NOT NULL DEFAULT 'procedure'",
    "version": "TEXT", "owner": "TEXT", "status": "TEXT NOT NULL DEFAULT 'draft'", "reference_url": "TEXT",
    "approved_by": "TEXT", "approved_on": "DATE", "review_date": "DATE", "description": "TEXT",
    "process_id": fk("processes", False), "org_unit_id": fk("org_units", False), "approver": "TEXT",
    "prepared_by": "TEXT", "current_revision": "INTEGER NOT NULL DEFAULT 0", "effective_date": "DATE",
    "review_period_months": "INTEGER NOT NULL DEFAULT 12", "confidentiality": "TEXT NOT NULL DEFAULT 'internal'",
    "retention_years": "INTEGER", "pending_change": "TEXT", "draft_file_id": "INTEGER",
    "folder_id": fk("document_folders", False), "parent_id": fk("documents", False), "reviewer": "TEXT",
    "checked_by": "TEXT", "checked_at": "TIMESTAMP", "revision_reason": "TEXT", "archived_at": "TIMESTAMP",
    "archived_by": "TEXT", "archive_note": "TEXT", "superseded_by": fk("documents", False), "retain_until": "DATE",
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP",
    # K-070: dış kaynaklı doküman (SDV-AN-10), akış bekleme başlangıcı (SDV-AN-19), revizyon nedeninin bağlı olduğu
    # kayıt (SDV-AN-20), saklama süresi dolan arşiv dokümanının dört gözlü imha / süre uzatma kararı (SDV-AN-21)
    "external": "INTEGER NOT NULL DEFAULT 0", "issuer": "TEXT", "source_version": "TEXT", "source_date": "DATE",
    "flow_since": "TIMESTAMP", "revision_ref_type": "TEXT", "revision_ref_id": "INTEGER",
    "disposal_action": "TEXT", "disposal_years": "INTEGER", "disposal_note": "TEXT", "disposal_proposed_by": "TEXT",
    "disposal_proposed_at": "TIMESTAMP", "disposed_at": "TIMESTAMP", "disposed_by": "TEXT"},
    module=M, write="write", code_prefix="DOK", search=("code", "title", "description", "issuer"),
    readonly=("status", "version", "approved_by", "approved_on", "prepared_by", "current_revision", "effective_date",
              "pending_change", "draft_file_id", "checked_by", "checked_at", "revision_reason", "archived_at",
              "archived_by", "archive_note", "superseded_by", "retain_until", "flow_since", "revision_ref_type",
              "revision_ref_id", "disposal_action", "disposal_years", "disposal_note", "disposal_proposed_by",
              "disposal_proposed_at", "disposed_at", "disposed_by"),
    enums={"category": TYPES,
           "status": ("draft", "in_check", "in_review", "published", "archived", "obsolete", "active", "retired",
                      "disposed"),
           "confidentiality": LEVELS, "revision_reason": ("new",) + REASONS, "revision_ref_type": tuple(REF_TYPES),
           "disposal_action": ("dispose", "extend")})

REVISIONS = Resource("document_revisions", "Doküman Revizyonları", {
    "document_id": fk("documents"), "revision": "INTEGER NOT NULL", "change_summary": "TEXT NOT NULL",
    "prepared_by": "TEXT NOT NULL", "approved_by": "TEXT NOT NULL", "approved_at": "TIMESTAMP NOT NULL",
    "effective_date": "DATE NOT NULL", "file_id": "INTEGER", "file_name": "TEXT", "sha256": "TEXT",
    "reference_url": "TEXT", "checked_by": "TEXT", "checked_at": "TIMESTAMP", "reason": "TEXT",
    "reason_ref_type": "TEXT", "reason_ref_id": "INTEGER"},                      # SDV-AN-20 (K-070)
    module=M, unique=(("document_id", "revision"),), api=("list", "get"), search=("change_summary",), immutable=True,
    enums={"reason_ref_type": tuple(REF_TYPES)})

HISTORY = Resource("document_events", "Doküman Geçmişi", {
    "document_id": fk("documents"), "event": "TEXT NOT NULL", "revision": "INTEGER", "actor": "TEXT NOT NULL",
    "occurred_at": "TIMESTAMP NOT NULL", "note": "TEXT"},
    module=M, api=("list",), search=("note",), immutable=True, enums={"event": EVENTS})

DOC_FILES = Resource("document_files", "Doküman Dosyaları", {
    "document_id": fk("documents"), "file_name": "TEXT NOT NULL", "file_size": "INTEGER NOT NULL",
    "mime_type": "TEXT NOT NULL", "sha256": "TEXT NOT NULL", "uploaded_by": "TEXT NOT NULL",
    "uploaded_at": "TIMESTAMP NOT NULL"},
    module=M, api=("list",), search=("file_name",), immutable=True)
Resource("document_blobs", "Doküman dosya içeriği", {"file_id": fk("document_files"), "content": "BLOB NOT NULL"},
         module=M, unique=(("file_id",),), api=(), search=(), immutable=True)

# ------------------------------------------------------------------ kurallar (politika; yönetici değiştirir)
DEFAULT_TYPES = {
    "policy": {"abbr": "POL", "parents": ["policy"]},
    "process": {"abbr": "SUR", "parents": ["policy"]},
    "procedure": {"abbr": "PR", "parents": ["process", "policy"]},
    "instruction": {"abbr": "TL", "parents": ["procedure", "process"]},
    "form": {"abbr": "FR", "parents": ["instruction", "procedure", "process"]},
    "plan": {"abbr": "PL", "parents": ["policy", "process", "procedure"]},
    "standard": {"abbr": "STD", "parents": ["policy", "process", "procedure"]},
    "guideline": {"abbr": "RH", "parents": ["policy", "process", "procedure"]},
    "contract_clause": {"abbr": "SZ", "parents": ["policy", "procedure"]},
    "record": {"abbr": "KY", "parents": ["form", "instruction", "procedure"]},
}
DEFAULT_FORMAT = {"pattern": "{type}-{process}-{seq}", "digits": 3, "no_process": "GNL"}
DEFAULT_POLICIES = {
    "documents.types": (DEFAULT_TYPES, "Doküman türleri: kod kısaltması (abbr) ve bağlanabileceği üst doküman türleri "
                                       "(parents; boş liste: en üst düzey). Hiyerarşi: politika → süreç tanımı → prosedür "
                                       "→ talimat → form → kayıt."),
    "documents.code_format": (DEFAULT_FORMAT, "Doküman kodu: {type} tür kısaltması, {process} süreç kısaltması, {seq} "
                                              "sıra numarası (digits hane). Süreçsiz dokümanda no_process kullanılır. "
                                              "Kod ilk yayından sonra değişmez."),
    "documents.check_step": (True, "true: onaydan önce atanmış kontrol eden zorunlu; hazırlayan, kontrol eden ve "
                                   "onaylayan üç ayrı kişidir."),
    "documents.protected_levels": (["confidential", "restricted"],
                                   "Süreç bazlı erişim uygulanan gizlilik düzeyleri: dosyayı süreç sahibi, süreç ve "
                                   "doküman birimi, doküman sorumluları, Yönetici, iç denetçi ve okundu beyanı istenen "
                                   "kişi açar."),
    "documents.archive_retention_years": (10, "Arşivlenen dokümanın saklama süresi (yıl); dokümanda saklama süresi "
                                              "tanımlıysa o geçerlidir."),
    # K-070 (Bölüm 08)
    "documents.flow_days": (dict(FLOW_DAYS), "Onay akışında hedef bekleme süresi (gün, 1–90): in_check kontrolde, in_review "
                                             "onayda. Süre aşılınca bekleyen kişiye bir kez bildirim gider, İşlerim'de "
                                             "gecikmiş görünür, sağlık kontrolünde listelenir (SDV-AN-19)."),
    "documents.retention_start": ("archive", "Arşiv dokümanının saklama süresinin başlangıcı: archive arşivlendiği gün, "
                                             "effective son revizyonun yürürlük tarihi (yoksa arşiv günü). Süre dolunca "
                                             "imha veya süre uzatma kararı dört gözle verilir (SDV-AN-21)."),
    "documents.attestation_renewal": ("ask", "Okundu beyanı istenmiş dokümanın yeni revizyonu yayımlanınca: ask onaylayana "
                                             "sorulur (varsayılan: evet), auto taslak kampanya kendiliğinden açılır, off "
                                             "hiçbir şey yapılmaz. Taslak kampanyayı Yönetici başlatır (SDV-AN-29)."),
}
ABBR = re.compile(r"[A-Z0-9]{1,6}")


def type_label(kind):
    return CHOICES["documents.category"].get(kind, kind)


def _check_types(value):
    if not isinstance(value, dict) or not value:
        raise crud.Invalid("Tür tanımı {\"procedure\": {\"abbr\": \"PR\", \"parents\": [\"process\"]}} biçiminde olmalı")
    seen = {}
    for kind, conf in value.items():
        if kind not in TYPES:
            raise crud.Invalid(f"Bilinmeyen doküman türü: {kind}")
        if not isinstance(conf, dict) or not isinstance(conf.get("abbr"), str) or not ABBR.fullmatch(conf["abbr"]):
            raise crud.Invalid(f"{type_label(kind)}: kısaltma 1–6 büyük Latin harf veya rakam olmalı")
        if conf["abbr"] in seen:
            raise crud.Invalid(f"{conf['abbr']} kısaltması iki türde kullanılıyor ({type_label(seen[conf['abbr']])}, "
                               f"{type_label(kind)})")
        seen[conf["abbr"]] = kind
        parents = conf.get("parents", [])
        if not isinstance(parents, list) or any(p not in TYPES for p in parents):
            raise crud.Invalid(f"{type_label(kind)}: üst türler bilinen doküman türlerinden olmalı")


def _check_format(value):
    if not isinstance(value, dict) or not isinstance(value.get("pattern"), str):
        raise crud.Invalid("Kod biçimi {\"pattern\": \"{type}-{process}-{seq}\", \"digits\": 3, \"no_process\": \"GNL\"} "
                           "biçiminde olmalı")
    pattern = value["pattern"]
    rest = pattern.replace("{type}", "").replace("{process}", "").replace("{seq}", "")
    if not pattern.endswith("{seq}") or pattern.count("{seq}") != 1 or "{type}" not in pattern \
            or not re.fullmatch(r"[A-Z0-9./_-]*", rest):
        raise crud.Invalid("Kod biçimi {type} içermeli ve {seq} ile bitmeli; ayraç olarak - . / _ kullanılabilir")
    if not isinstance(value.get("digits", 3), int) or not 2 <= value.get("digits", 3) <= 6:
        raise crud.Invalid("Sıra numarası hanesi 2–6 olmalı")
    if not ABBR.fullmatch(str(value.get("no_process", "GNL"))):
        raise crud.Invalid("Süreçsiz doküman kısaltması 1–6 büyük Latin harf veya rakam olmalı")


def _check_levels(value):
    if not isinstance(value, list) or any(v not in LEVELS for v in value):
        raise crud.Invalid("Gizlilik düzeyleri listesi: public, internal, confidential, restricted")


def _check_bool(value):
    if not isinstance(value, bool):
        raise crud.Invalid("Değer true veya false olmalı")


def _check_years(value):
    if not isinstance(value, int) or not 0 <= value <= 100:
        raise crud.Invalid("Saklama süresi 0–100 yıl olmalı")


def _check_flow_days(value):
    if not isinstance(value, dict) or set(value) != set(FLOW_DAYS) or any(
            type(v) is not int or not 1 <= v <= 90 for v in value.values()):
        raise crud.Invalid("Bekleme süresi {\"in_check\": 5, \"in_review\": 5} biçiminde, 1–90 gün tamsayı olmalı")


def _check_choice(options, label):
    def check(value):
        if value not in options:
            raise crud.Invalid(f"{label} şunlardan biri olmalı: {', '.join(options)}")
    return check


POLICY_RULES.update({"documents.types": _check_types, "documents.code_format": _check_format,
                     "documents.protected_levels": _check_levels, "documents.check_step": _check_bool,
                     "documents.archive_retention_years": _check_years,
                     "documents.flow_days": _check_flow_days,
                     "documents.retention_start": _check_choice(("archive", "effective"), "Saklama başlangıcı"),
                     "documents.attestation_renewal": _check_choice(("ask", "auto", "off"), "Beyan yenileme")})


def doc_types(db):
    stored = policy(db, "documents.types", {}) or {}
    return {k: {**DEFAULT_TYPES[k], **(stored.get(k) or {})} for k in TYPES}


def flow_days(db):
    stored = policy(db, "documents.flow_days", {}) or {}
    return {k: int(stored.get(k, v)) for k, v in FLOW_DAYS.items()}


def flow_due(document, days):
    """SDV-AN-19 (K-070): akıştaki dokümanın hedef tarihi (bekleme başlangıcı + documents.flow_days); akışta değilse None.
    Bekleme başlangıcı tutulmamış eski kayıtta son güncelleme esas alınır."""
    if document.get("status") not in FLOW_DAYS:
        return None
    since = document.get("flow_since") or document.get("updated_at") or document.get("created_at")
    if not since:
        return None
    return (date.fromisoformat(str(since)[:10]) + timedelta(days=days[document["status"]])).isoformat()


def code_format(db):
    return {**DEFAULT_FORMAT, **(policy(db, "documents.code_format", {}) or {})}


def rules(db):
    return {"types": doc_types(db), "code_format": code_format(db),
            "check_step": bool(policy(db, "documents.check_step", True)),
            "protected_levels": policy(db, "documents.protected_levels", ["confidential", "restricted"]),
            "archive_retention_years": int(policy(db, "documents.archive_retention_years", 10)),
            "flow_days": flow_days(db), "retention_start": policy(db, "documents.retention_start", "archive"),
            "attestation_renewal": policy(db, "documents.attestation_renewal", "ask"),
            "policies": {r["code"]: r["id"] for r in rows(db, "SELECT id, code FROM tdr_policies WHERE code LIKE ?",
                                                          ("documents.%",))}}


def assign_code(db, category, process_id, principal=None):
    """Tür ve süreç kısaltmasından kod: PR-OLY-001. Sayaç önek başına ilerler, geri dönmez."""
    fmt = code_format(db)
    proc = (process_abbreviation(db, process_id, principal) if process_id else None) or fmt["no_process"]
    head = fmt["pattern"][:-len("{seq}")].replace("{type}", doc_types(db)[category]["abbr"]).replace("{process}", proc)
    return crud.next_number(db, DOCUMENTS.table, head, int(fmt["digits"]))


def suggest_folder(db, category, process_id, external=False):
    """Türü bildiren ilk etkin klasör; altında sürecin kategorisine (veya üst kategorisine) bağlı klasör varsa o.
    Dış kaynaklı doküman (SDV-AN-10, K-070) "dış kaynaklı" işaretli ilk etkin klasöre yerleşir; yoksa türüne göre."""
    folders = rows(db, "SELECT id, parent_id, category_id, doc_types, external FROM tdr_document_folders WHERE active=1 "
                       "ORDER BY COALESCE(position, 9999), id")
    if external:
        outside = next((f for f in folders if f["external"]), None)
        if outside:
            return outside["id"]
    root = next((f for f in folders if category in (f["doc_types"] or "").replace(" ", "").split(",")), None)
    if not root:
        return None
    if process_id:
        process = one(db, "SELECT category_id FROM tdr_processes WHERE id=?", (process_id,))
        chain, cat = [], process["category_id"] if process else None
        while cat and cat not in chain:
            chain.append(cat)
            row = one(db, "SELECT parent_id FROM tdr_process_categories WHERE id=?", (cat,))
            cat = row["parent_id"] if row else None
        under, frontier = [], [root["id"]]
        while frontier:
            frontier = [f["id"] for f in folders if f["parent_id"] in frontier]
            under += [f for f in folders if f["id"] in frontier]
        for cat in chain:
            match = next((f for f in under if f["category_id"] == cat), None)
            if match:
                return match["id"]
    return root["id"]


# ------------------------------------------------------------------ kayıt kuralları
def _folder_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    if not (merged.get("name") or "").strip():
        raise crud.Invalid("Klasör adı boş olamaz")
    if data.get("parent_id") is not None:
        seen, parent = {current["id"]} if current else set(), data["parent_id"]
        while parent:
            if parent in seen:
                raise crud.Invalid("Klasör kendisinin veya alt klasörünün altına taşınamaz")
            seen.add(parent)
            row = one(db, "SELECT parent_id FROM tdr_document_folders WHERE id=?", (parent,))
            parent = row["parent_id"] if row else None
    if data.get("doc_types"):
        kinds = [k.strip() for k in str(data["doc_types"]).split(",") if k.strip()]
        unknown = [k for k in kinds if k not in TYPES]
        if unknown:
            raise crud.Invalid("Bilinmeyen doküman türü: " + ", ".join(unknown))
        data["doc_types"] = ",".join(kinds)
    if current is None and data.get("external") is None:
        data["external"] = 0
    if current and data.get("active") == 0 and current["active"]:
        # SDV-AN-11 (K-070): alt klasörlerdeki dokümanlar da sayılır; boşsa alt klasörler birlikte pasifleşir
        ids = folder_subtree(db, current["id"])
        inside = one(db, f"SELECT COUNT(*) AS n FROM tdr_documents WHERE folder_id IN ({','.join('?' * len(ids))}) "
                         f"AND status NOT IN ({_ended_sql()})", ids)["n"]
        if inside:
            raise crud.Invalid(f"Klasörde veya alt klasörlerinde {inside} doküman var; pasifleştirmeden önce başka "
                               "klasöre taşıyın")
    if merged.get("active", 1) and merged.get("parent_id") and (current is None or "parent_id" in data
                                                                or (data.get("active") and not current["active"])):
        parent = one(db, "SELECT code, name, active FROM tdr_document_folders WHERE id=?", (merged["parent_id"],))
        if parent and not parent["active"]:
            raise crud.Invalid(f"Üst klasör pasif ({parent['code']} {parent['name']}); önce üst klasörü etkinleştirin veya "
                               "başka bir üst klasör seçin")


def _ended_sql():
    return ",".join(f"'{s}'" for s in ENDED)


def folder_subtree(db, folder_id):
    """Klasör ve tüm alt klasörlerinin kimlikleri (pasifler dahil)."""
    found, frontier = [folder_id], [folder_id]
    while frontier:
        marks = ",".join("?" * len(frontier))
        frontier = [r["id"] for r in rows(db, f"SELECT id FROM tdr_document_folders WHERE parent_id IN ({marks})",
                                          frontier) if r["id"] not in found]
        found += frontier
    return found


def _folder_cascade(db, record_id, data, current, principal):
    """SDV-AN-11 (K-070): pasifleşen klasörün alt klasörleri de pasifleşir (her biri denetim izine yazılır)."""
    if data.get("active") != 0 or not current["active"]:
        return
    for sub in folder_subtree(db, record_id)[1:]:
        if db.execute("UPDATE tdr_document_folders SET active=0 WHERE id=? AND active=1", (sub,)).rowcount:
            audit.log(db, principal or SYSTEM, "UPDATE", FOLDERS.name, sub, {"active": {"önceki": 1, "yeni": 0}},
                      description="Üst klasör pasifleştirildiği için")


def _hierarchy(db, data, merged, current):
    if "parent_id" not in data and "category" not in data:
        return
    kinds, category = doc_types(db), merged.get("category") or "procedure"
    parent_id = merged.get("parent_id")
    if parent_id:
        seen, step = {current["id"]} if current else set(), parent_id
        while step:
            if step in seen:
                raise crud.Invalid("Doküman kendisinin veya alt dokümanının altına bağlanamaz")
            seen.add(step)
            row = one(db, "SELECT parent_id FROM tdr_documents WHERE id=?", (step,))
            step = row["parent_id"] if row else None
        parent = one(db, "SELECT id, code, category, status, process_id FROM tdr_documents WHERE id=?", (parent_id,))
        if not parent:
            raise crud.Invalid("Üst doküman bulunamadı")
        if "parent_id" in data and parent["status"] in ENDED:
            raise crud.Invalid("Arşivdeki doküman üst doküman olamaz")
        allowed = kinds[category]["parents"]
        if parent["category"] not in allowed:
            raise crud.Invalid(f"{type_label(category)} en üst düzey dokümandır; üst doküman seçilmez" if not allowed
                               else f"{type_label(category)} yalnızca şu türlerin altına bağlanır: "
                                    + ", ".join(type_label(k) for k in allowed))
        if "parent_id" in data and not merged.get("process_id") and parent["process_id"]:
            data["process_id"] = merged["process_id"] = parent["process_id"]     # süreç üst dokümandan gelir
    if current and data.get("category") and data["category"] != current["category"]:
        for child in rows(db, "SELECT code, category FROM tdr_documents WHERE parent_id=? AND status NOT IN "
                              "('archived','obsolete','retired')", (current["id"],)):
            if data["category"] not in kinds[child["category"]]["parents"]:
                raise crud.Invalid(f"Tür değişirse alt doküman {child['code']} ({type_label(child['category'])}) "
                                   f"bu dokümanın altında kalamaz")


def _document_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    category = merged.get("category") or "procedure"
    if merged.get("review_period_months") is not None and not 1 <= merged["review_period_months"] <= 60:
        raise crud.Invalid("Gözden geçirme periyodu 1–60 ay olmalı")
    if merged.get("retention_years") is not None and not 0 <= merged["retention_years"] <= 100:
        raise crud.Invalid("Saklama süresi 0–100 yıl olmalı")
    if category == "record" and merged.get("retention_years") is None:
        raise crud.Invalid("Kayıt türündeki dokümanda saklama süresi gerekli (ISO 9001 7.5.3.2)")
    if merged.get("reference_url") and not str(merged["reference_url"]).startswith(("https://", "http://")):
        raise crud.Invalid("Referans bağlantısı http:// veya https:// ile başlamalı")
    if current and current["status"] in ENDED:
        raise crud.Conflict("Arşivdeki doküman değiştirilemez")
    if current and current["status"] in ("published", "active", "in_review", "in_check") \
            and set(data) - EDITABLE_WHEN_PUBLISHED - {"updated_at"}:
        raise crud.Conflict("Yayımlanmış veya onay akışındaki dokümanın içeriği değiştirilmez; yeni revizyon başlatın")
    if data.get("folder_id"):
        folder = one(db, "SELECT active FROM tdr_document_folders WHERE id=?", (data["folder_id"],))
        if not folder or not folder["active"]:
            raise crud.Invalid("Seçilen klasör pasif; başka bir klasör seçin")
    _external_rules(data, merged)
    _hierarchy(db, data, merged, current)
    _assignee_rules(db, data, current, merged, principal)
    if current is None:
        data["prepared_by"] = principal.username if principal else "system"
        if not data.get("folder_id"):
            data["folder_id"] = suggest_folder(db, category, merged.get("process_id"), merged.get("external"))
        if not data.get("code"):
            data["code"] = assign_code(db, category, merged.get("process_id"), principal)
        return
    changed = (category != current["category"] or merged.get("process_id") != current["process_id"])
    if changed and not current["current_revision"] and current["status"] == "draft":
        data["code"] = assign_code(db, category, merged.get("process_id"), principal)   # hiç yayımlanmadı: kod yenilenir


def _external_rules(data, merged):
    """SDV-AN-10 (K-070): dış kaynaklı doküman (standart, mevzuat, müşteri / tedarikçi dokümanı) yayımlayan kuruluşu ve
    kaynaktaki sürümüyle izlenir; yayımlayan zorunludur."""
    for key in ("issuer", "source_version"):
        if isinstance(data.get(key), str):
            data[key] = merged[key] = data[key].strip() or None
    if merged.get("external") and not merged.get("issuer"):
        raise crud.Invalid("issuer: Dış kaynaklı dokümanda yayımlayan kuruluşu yazın (ör. ISO, BDDK, müşteri adı)")
    if merged.get("source_date") and str(merged["source_date"]) > date.today().isoformat():
        raise crud.Invalid("source_date: Kaynak yayın tarihi ileri bir tarih olamaz")


WRITER_ROLES = ("UNIT_USER", "SUPPLIER_MANAGER", "ADMIN")


def _assignee_rules(db, data, current, merged, principal):
    """SDV-AN-16 (K-070): kontrol eden ve onaylayan en az Yazma seviyesinde bir rol taşır (Görüntüleyici, Denetçi ve
    Uyum Sorumlusu akışta işlem yapamaz). Kişinin etkin kullanıcı olması K-050 kişi alanı kuralıdır. Akıştaki
    dokümanda kişi değişirse dört göz kuralları yeniden uygulanır; kontrol edilen dokümanda kontrol eden kişi
    onaylayan olamaz."""
    from ..people import STRICT_AUTH
    strict = principal is not None and principal.auth_type in STRICT_AUTH
    writers = None
    for key, label in (("reviewer", "Kontrol eden"), ("approver", "Onaylayan")):
        value = data.get(key)
        if not value or (current is not None and value == current.get(key)):
            continue
        if strict and one(db, "SELECT id FROM users WHERE username=?", (value,)):
            writers = writers if writers is not None else set(authz.role_holders(db, WRITER_ROLES))
            if value not in writers:
                raise crud.Invalid(f"{key}: {label} ({value}) en az Yazma yetkisi olan bir rol taşımalı (Birim "
                                   "Kullanıcısı, Tedarikçi Yöneticisi veya Yönetici); bu kişi akışta işlem yapamaz")
    if current is None or current["status"] not in ("in_check", "in_review") or not {"reviewer", "approver"} & set(data):
        return
    if current["status"] == "in_check":
        if not merged.get("reviewer"):
            raise crud.Invalid("reviewer: Kontrolde bekleyen dokümanın kontrol edeni boşaltılamaz; başka bir kişi seçin "
                               "veya dokümanı iade edin")
        _people_rules(db, merged)
    elif "approver" in data:
        if _same(db, merged.get("approver"), merged.get("prepared_by")):
            raise crud.Invalid("Onaylayan, hazırlayandan farklı bir kişi olmalı")
        if _same(db, merged.get("approver"), merged.get("checked_by")):
            raise crud.Invalid("approver: Dokümanı kontrol eden kişi onaylayan olamaz; onay başka bir kişidedir")


def _assignee_notice(db, record_id, data, current, principal):
    """SDV-AN-16 (K-070): akıştayken değişen kontrol eden / onaylayan yeni kişiye bildirilir."""
    target = {"in_check": ("reviewer", "Kontrolünüzü bekleyen doküman"),
              "in_review": ("approver", "Onayınızı bekleyen doküman")}.get(current["status"])
    if not target or not data.get(target[0]) or data[target[0]] == current.get(target[0]):
        return
    if principal is not None and _is(db, principal, data[target[0]]):
        return
    _notify(db, "document.review", f"{target[1]}: {current['code']} {current['title']}",
            f"{current['code']} {current['title']} akışta size atandı (önceki: {current.get(target[0]) or 'atanmamış'}).",
            users=[_username(db, data[target[0]])], link=f"#/r/documents/{record_id}", object_type="documents",
            object_id=record_id)


def _scope(db, record):
    units = {record.get("org_unit_id")}
    if record.get("process_id"):
        process = one(db, "SELECT org_unit_id FROM tdr_processes WHERE id=?", (record["process_id"],))
        units.add(process["org_unit_id"] if process else None)
    return units


def _event(db, document_id, event, actor, note=None, revision=None):
    name = actor if isinstance(actor, str) else (actor.username if actor else "system")
    db.execute("INSERT INTO tdr_document_events (document_id, event, revision, actor, occurred_at, note) "
               "VALUES (?,?,?,?,?,?)", (document_id, event, revision, name, utcnow(), (note or None) and note[:2000]))


def _created(db, document_id, principal):
    doc = one(db, "SELECT code FROM tdr_documents WHERE id=?", (document_id,))
    _event(db, document_id, "created", principal, f"Kod: {doc['code']}" if doc else None)


FOLDERS.before_save = _folder_rules
FOLDERS.after_update = _folder_cascade
DOCUMENTS.before_save = _document_rules
DOCUMENTS.after_update = _assignee_notice
SYSTEM = authz.Principal("system", "ADMIN", "system", "Sistem")
DOCUMENTS.scope = _scope
DOCUMENTS.after_create = _created
DOCUMENTS.custom_code = True


# ------------------------------------------------------------------ kişiler ve süreç bazlı erişim
def _names(principal):
    """Kişi alanlarında oturumdaki kişinin karşılığı: kullanıcı adı (K-050, PLT-AN-42)."""
    return {principal.username}


def _username(db, person):
    """Eski (göç edilmemiş) metin için: kullanıcı adı ya da tek bir etkin kullanıcının görünen adı."""
    if not person:
        return None
    if one(db, "SELECT id FROM users WHERE username=?", (person,)):
        return person
    found = rows(db, "SELECT username FROM users WHERE tdr_fold(display_name)=tdr_fold(?) AND is_active=1", (person,))
    return found[0]["username"] if len(found) == 1 else person


PERSON_FIELDS = ("owner", "prepared_by", "reviewer", "approver", "checked_by", "approved_by", "archived_by", "actor")


def people(db, *groups):
    """Ekranda gösterilecek kişi adları: kayıtlardaki kullanıcı adı -> görünen ad (yalnızca geçenler)."""
    names = sorted({str(r[k]) for g in groups for r in g for k in PERSON_FIELDS if r.get(k)})
    found = {}
    for i in range(0, len(names), 200):
        part = names[i:i + 200]
        for r in rows(db, f"SELECT username, display_name FROM users WHERE username IN ({','.join('?' * len(part))})",
                      tuple(part)):
            if r["display_name"]:
                found[r["username"]] = r["display_name"]
    if "system" in names:
        found.setdefault("system", "Sistem")
    return found


def _same(db, a, b):
    return bool(a and b) and (a == b or _username(db, a) == _username(db, b))


def _is(db, principal, person):
    return bool(person) and (person in _names(principal) or _username(db, person) == principal.username)


def access(db, app, principal, document):
    """Süreç bazlı erişim: (açabilir mi, kime başvurulur). Korunan gizlilik düzeyi politikadadır."""
    levels = policy(db, "documents.protected_levels", ["confidential", "restricted"])
    process = one(db, "SELECT id, name, owner, org_unit_id FROM tdr_processes WHERE id=?",
                  (document["process_id"],)) if document.get("process_id") else None
    contact = (process and process["owner"]) or document.get("owner")
    if document.get("confidentiality") not in levels or principal is None or principal.role == "ADMIN" \
            or (principal.role == "AUDITOR" and not principal.external):
        return True, contact
    people = [document.get(k) for k in ("owner", "prepared_by", "reviewer", "approver", "checked_by", "approved_by")]
    if process:
        people.append(process["owner"])
    if any(_is(db, principal, p) for p in people if p):
        return True, contact
    units = {document.get("org_unit_id"), process["org_unit_id"] if process else None} - {None}
    if units & set(principal.units):
        return True, contact
    if app.enabled("grc") and one(db, "SELECT 1 AS x FROM tdr_attestations a JOIN tdr_attestation_campaigns k ON "
                                      "k.id=a.campaign_id WHERE k.document_id=? AND a.username=? AND k.status='open' "
                                      "AND (k.revision IS NULL OR k.revision=?)",
                                  (document["id"], principal.username, document.get("current_revision") or 0)):
        return True, contact          # K-057 (SDV-AN-26): yalnızca açık kampanya ve kampanyanın revizyonu yürürlükteyken
    return False, contact


def _protected_rows(principal):
    """Korunan gizlilik düzeyindeki dokümanın dosya adı ve özeti genel listelerde yalnızca Yöneticiye ve iç Denetçiye
    görünür; diğer kullanıcılar dosyaya doküman kartından, erişim kuralıyla ulaşır (analiz SDV-AN-28)."""
    if principal is None or principal.role == "ADMIN" or (principal.role == "AUDITOR" and not principal.external):
        return None
    return ("document_id NOT IN (SELECT d.id FROM tdr_documents d WHERE COALESCE((SELECT value_json FROM tdr_policies "
            "WHERE code='documents.protected_levels'), '[\"confidential\", \"restricted\"]') LIKE "
            "'%\"' || d.confidentiality || '\"%')", ())


DOC_FILES.row_filter = REVISIONS.row_filter = _protected_rows


def _load(c):
    document = crud.get(c.db, DOCUMENTS, c.params["id"])
    authz.check(c.principal, DOCUMENTS, "write")
    crud.check_scope(c.db, DOCUMENTS, c.principal, document)
    return document


def _notify(db, *args, **kw):
    from .. import notify
    return notify.enqueue(db, *args, **kw)


# ------------------------------------------------------------------ dosyalar
def upload(c):
    authz.require_human(c.principal)
    document = _load(c)
    if document["status"] != "draft":
        raise crud.Conflict("Dosya yalnızca taslak dokümana yüklenir; yeni revizyon başlatın")
    filename = c.body.get("file_name") or "dokuman.pdf"
    binary = files.decode(c.body)
    files.valid_file(filename, binary)
    digest = hashlib.sha256(binary).hexdigest()
    mime = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    file_id = c.db.execute("INSERT INTO tdr_document_files (document_id, file_name, file_size, mime_type, sha256, "
                           "uploaded_by, uploaded_at) VALUES (?,?,?,?,?,?,?)",
                           (document["id"], filename, len(binary), mime, digest, c.principal.username, utcnow())).lastrowid
    c.db.execute("INSERT INTO tdr_document_blobs (file_id, content) VALUES (?,?)", (file_id, binary))
    c.db.execute("UPDATE tdr_documents SET draft_file_id=?, updated_at=? WHERE id=?", (file_id, utcnow(), document["id"]))
    audit.log(c.db, c.principal, "UPLOAD", DOCUMENTS.name, document["id"], {"file_id": file_id, "sha256": digest})
    return 201, {"file_id": file_id, "sha256": digest, "file_name": filename, "size": len(binary)}


def download(c):
    authz.check(c.principal, DOCUMENTS, "read")
    authz.require_human(c.principal)
    file = one(c.db, "SELECT * FROM tdr_document_files WHERE id=? AND document_id=?", (c.params["file"], c.params["id"]))
    if not file:
        raise crud.NotFound("Doküman dosyası bulunamadı")
    document = crud.get(c.db, DOCUMENTS, file["document_id"])
    if document["status"] == "disposed":
        raise crud.Conflict("Doküman imha kararıyla imha edildi; dosyası açılmaz (karar geçmişte durur)")
    allowed, contact = access(c.db, c.app, c.principal, document)
    if not allowed:
        raise crud.Forbidden("Bu doküman süreç bazlı erişimle korunuyor; dosyayı doküman sorumluları (sahip, hazırlayan, "
                             "kontrol eden, onaylayan), süreç sahibi, süreç veya doküman birimi, açık okundu beyanı "
                             "kampanyasındaki kişiler, Yönetici ve iç denetçi açar. "
                             f"Erişim için: {contact or 'doküman sahibi'}")
    blob = one(c.db, "SELECT content FROM tdr_document_blobs WHERE file_id=?", (file["id"],))
    content = bytes(blob["content"]) if blob else b""
    if hashlib.sha256(content).hexdigest() != file["sha256"]:
        raise crud.Conflict("Doküman dosyasının bütünlük doğrulaması başarısız")
    audit.log(c.db, c.principal, "DOWNLOAD", DOCUMENTS.name, file["document_id"], {"file_id": file["id"]})
    return Raw(content, "application/octet-stream", file["file_name"])


# ------------------------------------------------------------------ yaşam döngüsü
def _years_later(day, years):
    try:
        return day.replace(year=day.year + years)
    except ValueError:                                   # 29 Şubat
        return day.replace(year=day.year + years, day=28)


def _people_rules(db, document):
    prepared, reviewer, approver = document["prepared_by"], document["reviewer"], document["approver"]
    if policy(db, "documents.check_step", True) and not reviewer:
        raise crud.Invalid("Kontrol eden atanmamış: dokümanı düzenleyip kontrol edecek kişiyi seçin")
    if _same(db, reviewer, prepared):
        raise crud.Invalid("Kontrol eden, hazırlayandan farklı bir kişi olmalı")
    if _same(db, approver, prepared):
        raise crud.Invalid("Onaylayan, hazırlayandan farklı bir kişi olmalı")
    if _same(db, reviewer, approver):
        raise crud.Invalid("Kontrol eden ile onaylayan farklı kişiler olmalı (hazırlayan – kontrol eden – onaylayan)")


def _may_check(db, principal, document):
    if _is(db, principal, document["prepared_by"]):
        raise crud.Forbidden("Hazırlayan kendi dokümanını kontrol edemez")
    if not (_is(db, principal, document["reviewer"]) or principal.role == "ADMIN"):
        raise crud.Forbidden(f"Bu dokümanı atanmış kontrol eden ({document['reviewer']}) veya Yönetici kontrol eder")


def _may_approve(db, principal, document):
    if _is(db, principal, document["prepared_by"]):
        raise crud.Forbidden("Hazırlayan kendi dokümanını onaylayamaz (dört göz)")
    if _is(db, principal, document["checked_by"]):
        raise crud.Forbidden("Dokümanı kontrol eden kişi onaylayamaz; onay başka bir kişidedir")
    if document["approver"] and not _is(db, principal, document["approver"]) and principal.role != "ADMIN":
        raise crud.Forbidden(f"Bu dokümanı atanmış onaylayan ({document['approver']}) veya Yönetici onaylar")
    if not principal.can("manage") and not _is(db, principal, document["approver"]):
        raise crud.Forbidden("Onay yetkiniz yok")


def _ref_hidden(db, principal, ref_type, ref_id):
    """RSK-AN-56 (K-075): gizli müşteri riski ve ona bağlı kayıp olayı, görmeyen kişiye revizyon bağında da görünmez."""
    if ref_type not in ("supplier_risks", "loss_events") or not ref_id or "id" not in db.columns("tdr_supplier_risks"):
        return False
    from .risks import can_see
    risk_id = ref_id if ref_type == "supplier_risks" else \
        (one(db, "SELECT risk_id FROM tdr_loss_events WHERE id=?", (ref_id,)) or {}).get("risk_id")
    return risk_id is not None and not can_see(db, principal, risk_id)


def reason_ref(db, ref_type, ref_id, principal=None):
    """SDV-AN-20 (K-070): revizyon nedeninin bağlı olduğu kayıt (bulgu, DÖF, risk, kayıp olayı, KVK ihlali, kriz,
    yükümlülük). Dönüş: (tür, kimlik, {code, title}) veya (None, None, None)."""
    if not ref_type and not ref_id:
        return None, None, None
    if ref_type not in REF_TYPES:
        raise crud.Invalid("ref_type: " + ", ".join(REF_TYPES) + " değerlerinden biri olmalı")
    table = REF_TYPES[ref_type]
    if "id" not in db.columns(table):
        raise crud.Invalid("ref_type: bu kayıt türünün modülü açık değil")
    try:
        ref_id = int(ref_id)
    except (TypeError, ValueError):
        raise crud.Invalid("ref_id: bağlanacak kaydın kimliği gerekli") from None
    row = one(db, f"SELECT id, code, title FROM {table} WHERE id=?", (ref_id,))
    if not row or _ref_hidden(db, principal, ref_type, ref_id):          # gizli risk: yokmuş gibi (K-075)
        raise crud.Invalid("ref_id: bağlanacak kayıt bulunamadı")
    return ref_type, ref_id, row


def ref_brief(db, ref_type, ref_id, principal=None):
    table = REF_TYPES.get(ref_type or "")
    if not table or not ref_id or "id" not in db.columns(table):
        return None
    if _ref_hidden(db, principal, ref_type, ref_id):                        # yalnızca çıplak bağ (K-075)
        return {"type": ref_type, "id": ref_id, "code": f"#{ref_id}", "title": ""}
    row = one(db, f"SELECT id, code, title FROM {table} WHERE id=?", (ref_id,))
    return {"type": ref_type, **row} if row else None


def _disposal_due(document):
    return bool(document["retain_until"]) and str(document["retain_until"])[:10] <= date.today().isoformat()


def _propose_disposal(db, c, document, note):
    """SDV-AN-21 (K-070): saklama süresi dolan arşiv dokümanı için imha veya süre uzatma önerisi (yönetim seviyesi).
    Öneriyi başka bir yönetim seviyesi kullanıcısı onaylar (dört göz)."""
    authz.require(c.principal, "manage")
    if not _disposal_due(document):
        raise crud.Conflict(f"Saklama süresi dolmadı ({document['retain_until'] or 'tanımsız'}); imha kararı süre "
                            "dolunca verilir")
    if document["disposal_action"]:
        raise crud.Conflict("Bu doküman için bekleyen bir imha / süre uzatma önerisi var; önce karara bağlanmalı")
    decision = c.body.get("decision")
    if decision not in ("dispose", "extend"):
        raise crud.Invalid("decision: dispose (imha) veya extend (süre uzatma) olmalı")
    if len(note) < 10:
        raise crud.Invalid("Gerekçe en az 10 karakter olmalı (neden imha edilecek veya neden saklanmaya devam edilecek)")
    years = None
    if decision == "extend":
        years = c.body.get("years")
        if type(years) is not int or not 1 <= years <= 100:
            raise crud.Invalid("years: uzatma süresi 1–100 yıl arasında tamsayı olmalı")
    label = "İmha" if decision == "dispose" else f"Saklama süresini {years} yıl uzatma"
    updates = {"disposal_action": decision, "disposal_years": years, "disposal_note": note[:2000],
               "disposal_proposed_by": c.principal.username, "disposal_proposed_at": utcnow()}
    deciders = [u for u in authz.role_holders(db, ("SUPPLIER_MANAGER", "ADMIN")) if u != c.principal.username]
    if deciders:
        _notify(db, "document.disposal", f"İmha kararı onay bekliyor: {document['code']} {document['title']}",
                f"{document['code']} {document['title']} saklama süresi {document['retain_until']} tarihinde doldu. "
                f"Öneri: {label}. Gerekçe: {note}\nÖneriyi yapan kişi onaylayamaz; doküman kartından onaylayın veya "
                "reddedin.", users=deciders, link=f"#/r/documents/{document['id']}", object_type="documents",
                object_id=document["id"], dedupe=f"document.disposal:{document['id']}:{updates['disposal_proposed_at']}")
    return updates, "disposal_proposed", f"{label}: {note}", None


def _decide_disposal(db, c, document, note):
    """SDV-AN-21 (K-070): önerinin dört göz kararı. Onay: imhada doküman "İmha edildi" olur (dosyası artık açılmaz,
    kayıt ve geçmiş kalır); uzatmada saklama sonu ileri alınır. Ret: öneri kalkar, gerekçe geçmişte kalır."""
    authz.require(c.principal, "manage")
    if not document["disposal_action"]:
        raise crud.Conflict("Karara bağlanacak imha / süre uzatma önerisi yok")
    if _is(db, c.principal, document["disposal_proposed_by"]):
        raise crud.Forbidden("Öneriyi yapan kişi kendi önerisini onaylayamaz (dört göz); başka bir Tedarikçi Yöneticisi "
                             "veya Yönetici karar verir")
    approve = c.body.get("approve")
    if not isinstance(approve, bool):
        raise crud.Invalid("approve true (onay) veya false (ret) olmalı")
    if not approve and len(note) < 10:
        raise crud.Invalid("Ret gerekçesi en az 10 karakter olmalı")
    clear = {"disposal_action": None, "disposal_years": None, "disposal_note": None, "disposal_proposed_by": None,
             "disposal_proposed_at": None}
    proposer = document["disposal_proposed_by"]
    if not approve:
        return clear, "disposal_rejected", "Öneri reddedildi: " + note, (proposer, "İmha / süre uzatma öneriniz reddedildi")
    if document["disposal_action"] == "dispose":
        updates = {**clear, "status": "disposed", "disposed_at": utcnow(), "disposed_by": c.principal.username}
        text = f"İmha onaylandı (öneren {proposer}: {document['disposal_note']})" + (f". Not: {note}" if note else "")
        return updates, "disposed", text, (proposer, "İmha öneriniz onaylandı")
    start = date.fromisoformat(str(document["retain_until"])[:10])
    until = _years_later(max(start, date.today()), int(document["disposal_years"])).isoformat()
    text = (f"Saklama süresi {document['disposal_years']} yıl uzatıldı: {until} (öneren {proposer}: "
            f"{document['disposal_note']})" + (f". Not: {note}" if note else ""))
    return {**clear, "retain_until": until}, "retention_extended", text, (proposer, "Süre uzatma öneriniz onaylandı")


def attestation_prior(db, app, document):
    """SDV-AN-29 (K-070): önceki revizyonlar için başlatılmış okundu beyanı kampanyaları (yenisi önerilecek mi)."""
    if not app.enabled("grc") or "id" not in db.columns("tdr_attestation_campaigns"):
        return []
    return rows(db, "SELECT id, code, title, revision, status, audience, statement, due_date, created_at, launched_at "
                    "FROM tdr_attestation_campaigns WHERE document_id=? AND status IN ('open','closed') ORDER BY id DESC",
                (document["id"],))


def renew_attestation(db, app, principal, document, revision, asked):
    """SDV-AN-29 (K-070): okundu beyanı istenmiş dokümanın yeni revizyonu yayımlanınca son kampanyanın kopyası taslak
    olarak açılır (documents.attestation_renewal: ask → onaylayanın seçimi, varsayılan evet; auto → her zaman; off →
    hiçbir zaman) ve Yöneticilere bildirilir. Taslağı Yönetici gözden geçirip başlatır; eski beyanlar geçerliliğini
    korumaz (erişim kampanyanın revizyonuyla sınırlıdır, K-057)."""
    mode = policy(db, "documents.attestation_renewal", "ask")
    prior = [k for k in attestation_prior(db, app, document) if (k["revision"] or 0) < revision]
    if mode == "off" or not prior or (mode == "ask" and asked is False):
        return None
    if one(db, "SELECT id FROM tdr_attestation_campaigns WHERE document_id=? AND status='draft'", (document["id"],)):
        return None                                   # bekleyen taslak varsa ikinci taslak açılmaz
    from ..schema import RESOURCES
    last = prior[0]
    due = (date.today() + timedelta(days=30)).isoformat()
    try:
        prev = (date.fromisoformat(str(last["due_date"])[:10]) - date.fromisoformat(str(last["launched_at"] or
                                                                                         last["created_at"])[:10])).days
        if 7 <= prev <= 180:
            due = (date.today() + timedelta(days=prev)).isoformat()
    except (TypeError, ValueError):
        pass
    campaign = RESOURCES["attestation_campaigns"]
    campaign_id = crud.insert(db, campaign, {"title": f"{document['code']} Rev. {revision} okundu beyanı",
                                             "document_id": document["id"], "statement": last["statement"],
                                             "audience": last["audience"], "due_date": due}, principal)
    db.execute("INSERT INTO tdr_attestation_units (campaign_id, org_unit_id) SELECT ?, org_unit_id FROM "
               "tdr_attestation_units WHERE campaign_id=?", (campaign_id, last["id"]))
    audit.log(db, principal, "CREATE", campaign.name, campaign_id,
              {"document_id": document["id"], "revision": revision, "kopya": last["code"], "auto": mode == "auto"},
              description="Yeni revizyon için okundu beyanı taslağı (SDV-AN-29)")
    admins = authz.role_holders(db, ("ADMIN",))
    if admins:
        code = one(db, "SELECT code FROM tdr_attestation_campaigns WHERE id=?", (campaign_id,))["code"]
        _notify(db, "document.attestation_renewal", f"Yeni revizyon için okundu beyanı taslağı: {document['code']}",
                f"{document['code']} {document['title']} Rev. {revision} yayımlandı. Önceki revizyonun beyanı ({last['code']}) "
                f"yeni içeriği kapsamaz; {code} taslağı açıldı. Hedef kitleyi ve son tarihi gözden geçirip başlatın.",
                users=admins, link=f"#/r/attestation_campaigns/{campaign_id}", object_type="attestation_campaigns",
                object_id=campaign_id)
    return campaign_id


def transition(c):
    authz.require_human(c.principal)
    db, document = c.db, crud.get(c.db, DOCUMENTS, c.params["id"])
    authz.check(c.principal, DOCUMENTS, "write")
    action, note = c.body.get("action"), (c.body.get("note") or "").strip()
    status, now, today = document["status"], utcnow(), date.today()
    if status == "active":
        status = "published"
    event, revision, notify_to = None, document["current_revision"] or None, None
    if action == "submit" and status == "draft":
        crud.check_scope(db, DOCUMENTS, c.principal, document)
        change = (c.body.get("change_summary") or "").strip()
        if not change:
            raise crud.Invalid("Değişiklik özetini yazın (ne değişti, neden)")
        if not document["draft_file_id"] and not document["reference_url"]:
            raise crud.Invalid("Göndermeden önce dosya yükleyin veya referans bağlantısı girin")
        _people_rules(db, document)
        target = "in_check" if document["reviewer"] else "in_review"
        updates = {"status": target, "pending_change": change[:2000], "checked_by": None, "checked_at": None,
                   "flow_since": now}
        event, note = "submitted", change
        notify_to = (document["reviewer"], "Kontrolünüzü bekleyen doküman") if target == "in_check" \
            else (document["approver"], "Onayınızı bekleyen doküman")
    elif action == "check" and status == "in_check":
        _may_check(db, c.principal, document)
        updates = {"status": "in_review", "checked_by": c.principal.username, "checked_at": now, "flow_since": now}
        event, notify_to = "checked", (document["approver"], "Onayınızı bekleyen doküman")
    elif action == "approve" and status == "in_review":
        _may_approve(db, c.principal, document)
        revision = (document["current_revision"] or 0) + 1
        file = one(db, "SELECT * FROM tdr_document_files WHERE id=?", (document["draft_file_id"],)) \
            if document["draft_file_id"] else None
        reason = document["revision_reason"] or ("new" if revision == 1 else "other")
        db.execute("INSERT INTO tdr_document_revisions (document_id, revision, change_summary, prepared_by, approved_by, "
                   "approved_at, effective_date, file_id, file_name, sha256, reference_url, checked_by, checked_at, reason, "
                   "reason_ref_type, reason_ref_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                   (document["id"], revision, document["pending_change"] or "İlk yayın", document["prepared_by"]
                    or document["owner"] or "bilinmiyor", c.principal.username, now, today.isoformat(),
                    file["id"] if file else None, file["file_name"] if file else None, file["sha256"] if file else None,
                    document["reference_url"], document["checked_by"], document["checked_at"], reason,
                    document["revision_ref_type"], document["revision_ref_id"]))
        months = document["review_period_months"] or 12
        updates = {"status": "published", "current_revision": revision, "version": f"Rev. {revision}",
                   "effective_date": today.isoformat(), "approved_by": c.principal.username,
                   "approved_on": today.isoformat(), "pending_change": None, "revision_reason": None,
                   "revision_ref_type": None, "revision_ref_id": None, "flow_since": None,
                   "review_date": (today + timedelta(days=round(months * 30.44))).isoformat()}
        event, notify_to = "approved", (document["prepared_by"], "Dokümanınız yayımlandı")
    elif action == "reject" and status in ("in_check", "in_review"):
        if not note:
            raise crud.Invalid("İade gerekçesi gerekli")
        if status == "in_check":
            _may_check(db, c.principal, document)
        elif not c.principal.can("manage") and not _is(db, c.principal, document["approver"]):
            raise crud.Forbidden("İade yetkiniz yok")
        updates = {"status": "draft", "checked_by": None, "checked_at": None, "flow_since": None}
        event, notify_to = "returned", (document["prepared_by"], "Dokümanınız gerekçeyle iade edildi")
    elif action == "revise" and status == "published":
        crud.check_scope(db, DOCUMENTS, c.principal, document)
        if not (_is(db, c.principal, document["owner"]) or c.principal.can("manage")):     # K-057 (SDV-AN-25)
            raise crud.Forbidden("Yeni revizyonu doküman sahibi veya yönetim seviyesi (Tedarikçi Yöneticisi, Yönetici) "
                                 "başlatır; değişiklik önerinizi doküman sahibine iletin")
        reason = c.body.get("reason")
        if reason not in REASONS:
            raise crud.Invalid("Revizyon nedenini seçin")
        ref_type, ref_id, ref = reason_ref(db, c.body.get("ref_type"), c.body.get("ref_id"), c.principal)
        updates = {"status": "draft", "prepared_by": c.principal.username, "draft_file_id": None,
                   "revision_reason": reason, "checked_by": None, "checked_at": None, "revision_ref_type": ref_type,
                   "revision_ref_id": ref_id}
        event = "revision_started"
        note = CHOICES["revision_reason"][reason] + (f" ({ref['code']} {ref['title']})" if ref else "") \
            + (f": {note}" if note else "")
        if document["owner"] and not _is(db, c.principal, document["owner"]):
            notify_to = (document["owner"], "Dokümanınız için yeni revizyon başlatıldı")
    elif action == "confirm_review" and status == "published":
        if not (_is(db, c.principal, document["owner"]) or c.principal.can("manage")):
            raise crud.Forbidden("Gözden geçirmeyi doküman sahibi veya yönetici kaydeder")
        if not note:
            raise crud.Invalid("Gözden geçirme notunu yazın (neye bakıldı, neden değişiklik gerekmedi)")
        months = document["review_period_months"] or 12
        updates = {"review_date": (today + timedelta(days=round(months * 30.44))).isoformat()}
        event = "review_confirmed"
    elif action in ("archive", "obsolete") and status in ("draft", "in_check", "in_review", "published"):
        authz.require(c.principal, "manage")
        if not note:
            raise crud.Invalid("Arşivleme gerekçesi gerekli")
        successor = c.body.get("superseded_by")
        if successor:
            other = one(db, "SELECT id, status FROM tdr_documents WHERE id=?", (successor,))
            if not other or other["id"] == document["id"] or other["status"] not in ("published", "active"):
                raise crud.Invalid("Yerine geçen doküman yürürlükte (yayımlanmış) başka bir doküman olmalı")
        years = document["retention_years"] if document["retention_years"] is not None \
            else int(policy(db, "documents.archive_retention_years", 10))     # 0 açık değerdir (SDV-AN-22)
        start = today                                                           # SDV-AN-21 (K-070): saklama başlangıcı
        if policy(db, "documents.retention_start", "archive") == "effective" and document["effective_date"]:
            start = date.fromisoformat(str(document["effective_date"])[:10])
        updates = {"status": "archived", "archived_at": now, "archived_by": c.principal.username, "archive_note": note[:2000],
                   "superseded_by": successor or None, "flow_since": None,
                   "retain_until": _years_later(start, years).isoformat()}
        event = "archived"
    elif action == "propose_disposal" and status == "archived":
        updates, event, note, notify_to = _propose_disposal(db, c, document, note)
    elif action == "decide_disposal" and status == "archived":
        updates, event, note, notify_to = _decide_disposal(db, c, document, note)
    else:
        raise crud.Conflict("Bu durumda bu işlem yapılamaz")
    sets = ", ".join(f"{k}=?" for k in updates)
    db.execute(f"UPDATE tdr_documents SET {sets}, updated_at=? WHERE id=?", (*updates.values(), now, document["id"]))
    _event(db, document["id"], event, c.principal, note, revision)
    audit.log(db, c.principal, action.upper(), DOCUMENTS.name, document["id"],
              {"from": status, "to": updates.get("status", status), "note": note or None})
    if notify_to and notify_to[0] and not _is(db, c.principal, notify_to[0]):
        _notify(db, "document.disposal" if action.endswith("_disposal") else "document.review",
                f"{notify_to[1]}: {document['code']} {document['title']}",
                f"{document['code']} {document['title']} — {note or 'ayrıntı doküman kartında'}",
                users=[_username(db, notify_to[0])], link=f"#/r/documents/{document['id']}",
                object_type="documents", object_id=document["id"])
    if action == "approve":
        renew_attestation(db, c.app, c.principal, document, revision, c.body.get("renew_attestation"))
    return context_data(db, c.app, document["id"], c.principal)


# ------------------------------------------------------------------ okuma
def _brief(db, where, params):
    return rows(db, f"SELECT id, code, title, category, status, version, parent_id, process_id, confidentiality "
                    f"FROM tdr_documents WHERE {where}", params)


def context_data(db, app, document_id, principal=None):
    document = crud.get(db, DOCUMENTS, document_id)
    allowed, contact = access(db, app, principal, document)
    document["access"] = {"open": allowed, "contact": contact,
                          "protected": document["confidentiality"] in policy(db, "documents.protected_levels",
                                                                             ["confidential", "restricted"])}
    document["revisions"] = rows(db, "SELECT * FROM tdr_document_revisions WHERE document_id=? ORDER BY revision DESC",
                                 (document_id,))
    document["files"] = rows(db, "SELECT * FROM tdr_document_files WHERE document_id=? ORDER BY id DESC",
                             (document_id,)) if allowed else []
    # SDV-AN-15: yürürlükteki içerik yalnızca son revizyondur; son revizyon yalnızca bağlantıyla yayımlandıysa
    # önceki revizyonun dosyası "yürürlükte" gösterilmez
    latest = document["revisions"][0] if document["revisions"] else None
    document["current_file"] = latest if allowed and latest and latest["file_id"] else None
    document["current_link"] = (latest["reference_url"] or (document["reference_url"] if document["status"] in
                                ("published", "active") else None)) if allowed and latest else None
    document["events"] = rows(db, "SELECT * FROM tdr_document_events WHERE document_id=? ORDER BY occurred_at DESC, id DESC",
                              (document_id,))
    document["process"] = one(db, "SELECT id, code, name, owner, abbreviation FROM tdr_processes WHERE id=?",
                              (document["process_id"],)) if document["process_id"] else None
    document["folder"] = None
    if document["folder_id"]:
        path, step = [], document["folder_id"]
        while step and len(path) < 10:
            row = one(db, "SELECT id, code, name, parent_id FROM tdr_document_folders WHERE id=?", (step,))
            if not row:
                break
            path.insert(0, row)
            step = row["parent_id"]
        document["folder"] = {"id": document["folder_id"], "path": [{"id": p["id"], "name": p["name"]} for p in path]}
    ancestors, step = [], document["parent_id"]
    while step and len(ancestors) < 12:
        row = _brief(db, "id=?", (step,))
        if not row or any(a["id"] == step for a in ancestors):
            break
        ancestors.insert(0, row[0])
        step = row[0]["parent_id"]
    document["ancestors"] = ancestors
    tree, frontier = [], [document_id]
    for _ in range(8):                                  # alt dokümanlar (torunlar dahil)
        if not frontier:
            break
        marks = ",".join("?" * len(frontier))
        level = _brief(db, f"parent_id IN ({marks}) ORDER BY code", frontier)
        tree += level
        frontier = [d["id"] for d in level]
    document["descendants"] = tree
    kinds = doc_types(db)
    document["child_types"] = [k for k in TYPES if document["category"] in kinds[k]["parents"]]
    document["parent_types"] = kinds[document["category"]]["parents"]
    document["superseded_doc"] = _brief(db, "id=?", (document["superseded_by"],))[0] \
        if document["superseded_by"] else None
    document["supersedes"] = _brief(db, "superseded_by=? ORDER BY code", (document_id,))
    document["controls"] = rows(db, """SELECT c.id, c.code, c.name FROM tdr_controls c JOIN tdr_control_documents m
        ON m.control_id=c.id WHERE m.document_id=? ORDER BY c.code""", (document_id,)) if app.enabled("grc") else []
    document["clauses"] = rows(db, """SELECT cl.id, cl.code, cl.title, s.code AS standard FROM tdr_clauses cl
        JOIN tdr_document_clauses m ON m.clause_id=cl.id JOIN tdr_standards s ON s.id=cl.standard_id
        WHERE m.document_id=? ORDER BY s.code, cl.code""", (document_id,)) if app.enabled("grc") else []
    document["plans"] = rows(db, "SELECT id, code, title, status FROM tdr_bc_plans WHERE document_id=?", (document_id,)) \
        if app.enabled("continuity") else []
    document["review_overdue"] = bool(document["status"] in ("published", "active") and document["review_date"]
                                      and str(document["review_date"]) < date.today().isoformat())
    document["check_step"] = bool(policy(db, "documents.check_step", True))
    # K-070: akış hedef tarihi (SDV-AN-19), revizyon nedeninin bağlı olduğu kayıt (SDV-AN-20), saklama / imha durumu
    # (SDV-AN-21), önceki revizyonun okundu beyanı kampanyaları (SDV-AN-29)
    document["flow_due"] = flow_due(document, flow_days(db))
    document["revision_ref"] = ref_brief(db, document["revision_ref_type"], document["revision_ref_id"], principal)
    for r in document["revisions"]:
        r["reason_ref"] = ref_brief(db, r.get("reason_ref_type"), r.get("reason_ref_id"), principal)
    document["disposal_due"] = document["status"] == "archived" and _disposal_due(document)
    document["attestation_prior"] = [{k: x[k] for k in ("id", "code", "revision", "status")}
                                     for x in attestation_prior(db, app, document)]
    document["attestation_renewal"] = policy(db, "documents.attestation_renewal", "ask")
    document["people"] = people(db, [document], document["revisions"], document["events"])
    return document


def context(c):
    authz.check(c.principal, DOCUMENTS, "read")
    return context_data(c.db, c.app, c.params["id"], c.principal)


def categories_without_folder(db):
    """SDV-AN-12 (K-070): kurum süreç kategorisine bağlı klasör kullanıyorsa (en az bir klasör bir kategoriye bağlıysa),
    etkin klasörü olmayan etkin ana kategoriler. Dönüş: kategoriler ve önerilen üst klasör."""
    bound = rows(db, "SELECT parent_id, category_id, active FROM tdr_document_folders WHERE category_id IS NOT NULL")
    if not bound:
        return {"categories": [], "parent_id": None}
    parents = [b["parent_id"] for b in bound if b["active"]]
    parent = max(set(parents), key=parents.count) if parents else None
    covered = {b["category_id"] for b in bound if b["active"]}
    return {"categories": [c for c in rows(db, "SELECT id, code, name, clause FROM tdr_process_categories WHERE active=1 "
                                               "AND parent_id IS NULL ORDER BY COALESCE(position, 9999), code")
                           if c["id"] not in covered], "parent_id": parent}


def health_checks(db, check, count):
    """K-070 (Bölüm 08) doküman sağlık kontrolü maddeleri."""
    today = date.today().isoformat()
    out = []
    days = flow_days(db)
    flow = [d for d in rows(db, "SELECT id, code, title, status, flow_since, updated_at, created_at, reviewer, approver "
                                "FROM tdr_documents WHERE status IN ('in_check','in_review') ORDER BY code")
            if flow_due(d, days) and flow_due(d, days) < today]
    out.append(check("documents_flow_overdue", "Onay akışında hedef süreyi aşan dokümanlar",
                     "ISO 9001 7.5.2: doküman yayından önce gözden geçirilir ve onaylanır; akışta bekleyen değişiklik "
                     "yürürlüğe giremez. Hedef süre documents.flow_days parametresindedir (SDV-AN-19).", "medium",
                     [{"id": d["id"], "code": d["code"], "title": d["title"],
                       "detail": ("Kontrolde: " + (d["reviewer"] or "atanmamış") if d["status"] == "in_check"
                                  else "Onayda: " + (d["approver"] or "yönetim seviyesi")) + f" · hedef {flow_due(d, days)}"}
                      for d in flow], "documents",
                     population=count(db, "SELECT COUNT(*) AS n FROM tdr_documents WHERE status IN ('in_check','in_review')")))
    out.append(check("documents_parent_archived", "Üst dokümanı arşivde olan yürürlükteki dokümanlar",
                     "Hiyerarşide üst doküman (politika, prosedür) yürürlükten kalkınca alt doküman dayanağını yitirir. "
                     "Alt dokümanı yürürlükteki bir üst dokümana bağlayın veya arşivleyin (SDV-AN-23).", "medium",
                     [{"id": r["id"], "code": r["code"], "title": r["title"], "detail": f"Üst doküman {r['parent_code']} arşivde"}
                      for r in rows(db, f"""SELECT d.id, d.code, d.title, p.code AS parent_code FROM tdr_documents d
                          JOIN tdr_documents p ON p.id=d.parent_id WHERE d.status IN ('published','active') AND p.status IN
                          ({_ended_sql()}) ORDER BY d.code""")], "documents",
                     population=count(db, "SELECT COUNT(*) AS n FROM tdr_documents WHERE status IN ('published','active') "
                                          "AND parent_id IS NOT NULL")))
    kinds, wrong = doc_types(db), []
    linked = rows(db, f"""SELECT d.id, d.code, d.title, d.category, p.code AS parent_code, p.category AS parent_category
        FROM tdr_documents d JOIN tdr_documents p ON p.id=d.parent_id WHERE d.status NOT IN ({_ended_sql()})
        ORDER BY d.code""")
    for r in linked:
        if r["parent_category"] not in kinds[r["category"]]["parents"]:
            wrong.append({"id": r["id"], "code": r["code"], "title": r["title"],
                          "detail": f"{type_label(r['category'])} → {r['parent_code']} ({type_label(r['parent_category'])}); "
                                    "kural: " + (", ".join(type_label(k) for k in kinds[r["category"]]["parents"])
                                                 or "en üst düzey")})
    out.append(check("documents_hierarchy_invalid", "Hiyerarşi kuralına aykırı doküman bağları",
                     "documents.types politikası (hangi tür hangi türün altına bağlanır) değiştikten sonra eski bağlar "
                     "kurala aykırı kalabilir. Bağı düzeltin veya kuralı gözden geçirin (SDV-AN-30).", "low", wrong,
                     "documents", population=len(linked)))
    out.append(check("documents_retention_due", "Saklama süresi dolmuş, imha kararı verilmemiş arşiv dokümanları",
                     "ISO 9001 7.5.3.2: saklama süresi dolan kayıt için imha veya saklamaya devam kararı verilir ve "
                     "kayda alınır. Kararı yönetim seviyesinden bir kişi önerir, başka bir kişi onaylar (SDV-AN-21).",
                     "low", [{"id": r["id"], "code": r["code"], "title": r["title"],
                              "detail": f"Saklama sonu {r['retain_until']}" + (" · karar onay bekliyor" if r["disposal_action"]
                                                                               else "")}
                             for r in rows(db, "SELECT id, code, title, retain_until, disposal_action FROM tdr_documents "
                                               "WHERE status='archived' AND retain_until <= ? ORDER BY retain_until", (today,))],
                     "documents", population=count(db, "SELECT COUNT(*) AS n FROM tdr_documents WHERE status='archived'")))
    missing = categories_without_folder(db)["categories"]
    out.append(check("categories_without_folder", "Doküman klasörü olmayan ana süreç kategorileri",
                     "Süreç dokümanları kendi kategorisinin klasörüne yerleşir; klasörü olmayan kategorinin dokümanı üst "
                     "klasöre düşer. Doküman Kütüphanesi → Klasörler'den klasör açın (SDV-AN-12).", "low",
                     [{"id": c["id"], "code": c["code"], "title": " ".join(filter(None, (c["clause"], c["name"])))}
                      for c in missing], "process_categories", link="document-library?v=folders",
                     population=count(db, "SELECT COUNT(*) AS n FROM tdr_process_categories WHERE active=1 AND parent_id "
                                          "IS NULL") if one(db, "SELECT id FROM tdr_document_folders WHERE category_id IS "
                                                                "NOT NULL LIMIT 1") else 0))
    return out


def my_work_items(db, principal, names):
    """K-070: İşlerim'e doküman maddeleri — imha / süre uzatma önerisinin dört göz onayı (SDV-AN-21)."""
    out = {}
    if principal.can("manage"):
        marks = ",".join("?" * len(names))
        out["documents_to_dispose"] = rows(db, f"""SELECT id, code, title, retain_until, disposal_action, disposal_years,
            disposal_proposed_by, disposal_proposed_at FROM tdr_documents WHERE status='archived' AND disposal_action IS
            NOT NULL AND COALESCE(disposal_proposed_by,'') NOT IN ({marks}) ORDER BY disposal_proposed_at""", names)
    return out


def add_flow_due(db, items):
    """SDV-AN-19 (K-070): İşlerim'deki kontrol / onay maddelerine hedef tarih (due_date) yazar."""
    days = flow_days(db)
    for item in items:
        item["due_date"] = flow_due(item, days)
    return items


@reminder
def flow_reminders(db, app):
    """SDV-AN-19 (K-070): akışta hedef süreyi aşan doküman için bekleyen kişiye (kontrol eden; onayda onaylayan, yoksa
    yönetim seviyesi) aşama başına bir kez bildirim; hazırlayan bilgilendirilir."""
    if not app.enabled(M):
        return 0
    today, days, n = date.today().isoformat(), flow_days(db), 0
    for d in rows(db, "SELECT id, code, title, status, flow_since, updated_at, created_at, reviewer, approver, prepared_by "
                      "FROM tdr_documents WHERE status IN ('in_check','in_review')"):
        due = flow_due(d, days)
        if not due or due >= today:
            continue
        if d["status"] == "in_check":
            users, stage = [d["reviewer"]], "kontrolde"
        else:
            users = [d["approver"]] if d["approver"] else authz.role_holders(db, ("SUPPLIER_MANAGER", "ADMIN"))
            stage = "onayda"
        users = [_username(db, u) for u in dict.fromkeys(users + [d["prepared_by"]]) if u]
        if not users:
            continue
        n += _notify(db, "document.overdue", f"Doküman {stage} hedef süreyi aştı: {d['code']}",
                     f"{d['code']} {d['title']} {stage} bekliyor; hedef tarih {due} geçti (documents.flow_days). "
                     "Bekleyen kişi kontrol / onay yapmalı veya gerekçeyle iade etmeli.", users=users,
                     link=f"#/r/documents/{d['id']}", object_type="documents", object_id=d["id"],
                     dedupe=f"document.overdue:{d['id']}:{d['status']}:{str(d['flow_since'] or d['updated_at'])[:19]}")
    return n


def linked_revisions(c):
    """SDV-AN-20 (K-070): bir kayda (bulgu, DÖF, risk...) bağlı revizyonlar: yayımlanmış revizyonlar ve hazırlanmakta
    olan revizyon. Bulgu ve DÖF kartında "Bu kayıt nedeniyle revize edilen dokümanlar" olarak görünür."""
    authz.check(c.principal, DOCUMENTS, "read")
    ref_type, ref_id = c.query.get("ref_type"), c.query.get("ref_id")
    if ref_type not in REF_TYPES or not str(ref_id or "").isdigit():
        raise crud.Invalid("ref_type ve ref_id gerekli")
    if _ref_hidden(c.db, c.principal, ref_type, int(ref_id)):                  # gizli risk (K-075): boş liste
        return []
    out = [{"document_id": r["id"], "code": r["code"], "title": r["title"], "revision": r["revision"],
            "status": "published", "date": r["approved_at"], "doc_status": r["doc_status"]}
           for r in rows(c.db, """SELECT d.id, d.code, d.title, d.status AS doc_status, v.revision, v.approved_at
               FROM tdr_document_revisions v JOIN tdr_documents d ON d.id=v.document_id WHERE v.reason_ref_type=? AND
               v.reason_ref_id=? ORDER BY v.approved_at DESC""", (ref_type, int(ref_id)))]
    out += [{"document_id": r["id"], "code": r["code"], "title": r["title"], "revision": (r["current_revision"] or 0) + 1,
             "status": "pending", "date": r["updated_at"], "doc_status": r["status"]}
            for r in rows(c.db, "SELECT id, code, title, status, current_revision, updated_at FROM tdr_documents WHERE "
                                "revision_ref_type=? AND revision_ref_id=? ORDER BY code", (ref_type, int(ref_id)))]
    return out


def overview(c):
    authz.check(c.principal, DOCUMENTS, "read")
    today = date.today().isoformat()
    return {
        "by_status": rows(c.db, "SELECT status AS key, COUNT(*) AS count FROM tdr_documents GROUP BY status"),
        "by_category": rows(c.db, "SELECT category AS key, COUNT(*) AS count FROM tdr_documents WHERE status IN "
                                  "('published','active') GROUP BY category"),
        "review_overdue": rows(c.db, "SELECT id, code, title, owner, review_date FROM tdr_documents WHERE status IN "
                                     "('published','active') AND review_date < ? ORDER BY review_date", (today,)),
        "awaiting_approval": rows(c.db, "SELECT id, code, title, status, prepared_by, reviewer, approver FROM "
                                        "tdr_documents WHERE status IN ('in_check','in_review') ORDER BY updated_at"),
    }


def library(c):
    """Doküman kütüphanesi: klasör ağacı, süreç kataloğu, akış ve arşiv için tek yanıt."""
    authz.check(c.principal, DOCUMENTS, "read")
    db = c.db
    docs = rows(db, """SELECT id, code, title, category, status, version, current_revision, folder_id, parent_id,
        process_id, org_unit_id, owner, prepared_by, reviewer, approver, checked_by, confidentiality, review_date,
        effective_date, updated_at, pending_change, revision_reason, archived_at, archived_by, archive_note,
        superseded_by, retain_until, external, issuer, source_version, flow_since, created_at, disposal_action,
        disposal_proposed_by, disposed_at FROM tdr_documents ORDER BY code""")
    levels = policy(db, "documents.protected_levels", ["confidential", "restricted"])
    days = flow_days(db)
    for d in docs:
        d["locked"] = d["confidentiality"] in levels and not access(db, c.app, c.principal, d)[0]
        d["flow_due"] = flow_due(d, days)                        # SDV-AN-19 (K-070)
    processes = rows(db, "SELECT id, code, name, abbreviation, category_id, owner, org_unit_id, active "
                         "FROM tdr_processes ORDER BY name")
    return {
        "documents": docs,
        "folders": rows(db, "SELECT * FROM tdr_document_folders ORDER BY COALESCE(position, 9999), name"),
        "processes": processes,
        "categories": rows(db, "SELECT id, code, name, parent_id, clause, position, active FROM tdr_process_categories "
                               "ORDER BY COALESCE(position, 9999), code"),
        "rules": rules(db), "can_admin": c.principal.role == "ADMIN", "can_manage": c.principal.can("manage"),
        "people": people(db, docs, processes),
        "today": date.today().isoformat(),
        "categories_without_folder": categories_without_folder(db),         # SDV-AN-12 (K-070)
    }


def preview_code(c):
    """Formda gösterilecek kod önizlemesi (sayaç ilerlemez)."""
    authz.check(c.principal, DOCUMENTS, "read")
    category = c.query.get("category") or "procedure"
    if category not in TYPES:
        raise crud.Invalid("Bilinmeyen doküman türü")
    fmt, process_id = code_format(c.db), c.query.get("process_id")
    proc = fmt["no_process"]
    if process_id and str(process_id).isdigit():
        row = one(c.db, "SELECT name, abbreviation FROM tdr_processes WHERE id=?", (int(process_id),))
        if row:
            from .core import suggest_abbreviation
            proc = row["abbreviation"] or suggest_abbreviation(c.db, row["name"], int(process_id))
    head = fmt["pattern"][:-len("{seq}")].replace("{type}", doc_types(c.db)[category]["abbr"]).replace("{process}", proc)
    seq = one(c.db, "SELECT value FROM tdr_sequences WHERE name=?", (head,))
    start = seq["value"] if seq else max([int(str(r["code"])[len(head):]) for r in rows(
        c.db, "SELECT code FROM tdr_documents WHERE code LIKE ?", (head + "%",)) if str(r["code"])[len(head):].isdigit()]
        or [0])
    folder = suggest_folder(c.db, category, int(process_id) if process_id and str(process_id).isdigit() else None,
                            c.query.get("external") in ("1", "true"))           # SDV-AN-10 (K-070)
    return {"code": f"{head}{start + 1:0{int(fmt['digits'])}d}", "folder_id": folder}


RULE_CODES = ("documents.types", "documents.code_format", "documents.check_step", "documents.archive_retention_years",
              "documents.protected_levels")


def save_rules(c):
    """Kodlama ve hiyerarşi kuralları tek işlemde (K-057, SDV-AN-13): önce hepsi doğrulanır, biri hatalıysa hiçbiri
    yazılmaz. Gövde: {"values": {"documents.types": {...}, ...}}; yalnızca değişen parametreler yazılır ve izlenir."""
    authz.require_human(c.principal)
    authz.check(c.principal, POLICIES, "write")
    values = c.body.get("values")
    if not isinstance(values, dict) or not values or set(values) - set(RULE_CODES):
        raise crud.Invalid("values: yalnızca " + ", ".join(RULE_CODES) + " parametreleri gönderilir")
    stored = {r["code"]: r for r in rows(c.db, "SELECT id, code, value_json FROM tdr_policies WHERE code LIKE ?",
                                         ("documents.%",))}
    changes = []
    for code, value in values.items():
        try:
            POLICY_RULES[code](value)
        except crud.Invalid as exc:
            raise crud.Invalid(f"{code}: {exc}") from None
        current = stored.get(code)
        text = json.dumps(value, ensure_ascii=False)
        if current is None or json.loads(current["value_json"]) != value:
            changes.append((code, current, text))
    reason = (c.body.get("reason") or "").strip()
    if any(current is not None for _, current, _ in changes) and len(reason) < 10:   # K-062: değişiklik gerekçesi
        raise crud.Invalid("Değişiklik gerekçesi en az 10 karakter olmalı (neden değiştiğini yazın; denetim izinde "
                           "önceki değerle birlikte saklanır)")
    from .core import dual_control_codes
    pending = []
    for code, current, text in changes:
        if current is None:
            record_id = crud.insert(c.db, POLICIES, {"code": code, "value_json": text}, c.principal)
            audit.log(c.db, c.principal, "CREATE", "policies", record_id, {"code": code, "value_json": text})
        else:
            crud.update(c.db, POLICIES, current["id"], {"value_json": text, "change_reason": reason}, c.principal)
            audit.log(c.db, c.principal, "UPDATE", "policies", current["id"],
                      audit.update_changes(current, {"value_json": text, "change_reason": reason}))
            if code in dual_control_codes(c.db):
                pending.append(code)
    return {"saved": [code for code, _, _ in changes if code not in pending], "pending": pending, "rules": rules(c.db)}


def register(app):
    app.route("POST", API + "/documents-rules", save_rules)
    app.route("POST", API + "/documents/{id}/files", upload, max_body=MAX_UPLOAD_BODY)
    app.route("GET", API + "/documents/{id}/files/{file}", download)
    app.route("POST", API + "/documents/{id}/transition", transition)
    app.route("GET", API + "/documents/{id}/context", context)
    app.route("GET", API + "/documents-overview", overview)
    app.route("GET", API + "/documents-library", library)
    app.route("GET", API + "/documents-code-preview", preview_code)
    app.route("GET", API + "/documents-linked", linked_revisions)                       # SDV-AN-20 (K-070)


FOLDER_SEED = (
    ("Politikalar ve yönetim sistemi", "policy", "Kurumsal politikalar, yönetim sistemi kapsamı ve hedefleri "
                                                 "(ISO 9001 5.2, ISO/IEC 20000-1 5.2)."),
    ("Süreç dokümanları", "process,procedure,instruction,standard,guideline",
     "Süreç tanımları, prosedürler, talimatlar, iç standartlar ve rehberler. Alt klasörler süreç kategorileriyle "
     "(ISO/IEC 20000-1) aynıdır; süreci seçilen doküman kendi kategorisinin klasörüne yerleşir."),
    ("Formlar ve şablonlar", "form", "Boş formlar ve şablonlar; doldurulmuş hâlleri kayıttır."),
    ("Planlar", "plan", "İş sürekliliği, kapasite, iletişim ve geçiş planları."),
    ("Sözleşme ve anlaşma metinleri", "contract_clause", "Sözleşme maddeleri, hizmet seviyesi ve tedarikçi anlaşma "
                                                         "şablonları."),
    ("Kayıtlar", "record", "Saklama süresi tanımlı kayıt sınıfları (ISO 9001 7.5.3.2)."),
    ("Dış kaynaklı dokümanlar", None, "Standartlar, mevzuat, müşteri ve tedarikçi dokümanları; kaynağı ve geçerli sürümü "
                                      "izlenir (ISO 9001 7.5.3.2)."),
)
EXTERNAL_FOLDER = "Dış kaynaklı dokümanlar"


def seed_folders(db):
    """Önerilen klasör yapısı; tablo boşsa bir kez kurulur (yönetici sonra düzenler)."""
    if one(db, "SELECT COUNT(*) AS n FROM tdr_document_folders")["n"]:
        return 0
    seed_categories(db)
    made = 0
    for position, (name, kinds, description) in enumerate(FOLDER_SEED, start=1):
        folder = crud.insert(db, FOLDERS, {"name": name, "doc_types": kinds, "description": description,
                                           "position": position * 10, "external": int(name == EXTERNAL_FOLDER)})
        made += 1
        if kinds and "procedure" in kinds:
            for k, cat in enumerate(rows(db, "SELECT id, name FROM tdr_process_categories WHERE parent_id IS NULL AND "
                                             "active=1 ORDER BY COALESCE(position, 9999), code"), start=1):
                crud.insert(db, FOLDERS, {"name": cat["name"], "parent_id": folder, "category_id": cat["id"],
                                          "position": k * 10})
                made += 1
    return made


def seed(db):
    for code, (value, description) in DEFAULT_POLICIES.items():
        db.execute("INSERT INTO tdr_policies (code, value_json, description) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                   (code, json.dumps(value, ensure_ascii=False), description))
    seed_folders(db)
    # SDV-AN-10 (K-070): alan eklenmeden önce kurulmuş klasörler bir kez işaretlenir (yönetici sonra değiştirir)
    db.execute("UPDATE tdr_document_folders SET external=1 WHERE external IS NULL AND doc_types IS NULL AND name=?",
               (EXTERNAL_FOLDER,))
    db.execute("UPDATE tdr_document_folders SET external=0 WHERE external IS NULL")
