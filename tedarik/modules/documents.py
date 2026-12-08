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
from .core import POLICIES, POLICY_RULES, policy, process_abbreviation, seed_categories

M = "documents"
TYPES = ("policy", "process", "procedure", "instruction", "form", "plan", "standard", "guideline", "contract_clause",
         "record")
ENDED = ("archived", "obsolete", "retired")
LEVELS = ("public", "internal", "confidential", "restricted")
REASONS = ("periodic_review", "process_change", "regulation_change", "audit_finding", "risk_or_incident",
           "organization_change", "improvement", "correction", "other")
EVENTS = ("created", "submitted", "checked", "returned", "approved", "revision_started", "review_confirmed", "archived")
# SDV-AN-14: referans bağlantısı yürürlükteki içeriğin parçasıdır; yayımlanmış dokümanda yalnızca yeni revizyonla değişir
EDITABLE_WHEN_PUBLISHED = {"owner", "approver", "reviewer", "process_id", "org_unit_id", "confidentiality",
                           "review_period_months", "retention_years", "folder_id", "parent_id", "description"}

FOLDERS = Resource("document_folders", "Doküman Klasörleri", {
    "code": "TEXT NOT NULL UNIQUE", "name": "TEXT NOT NULL", "parent_id": fk("document_folders", False),
    "category_id": fk("process_categories", False), "doc_types": "TEXT", "description": "TEXT", "position": "INTEGER",
    "active": "INTEGER NOT NULL DEFAULT 1"},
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
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, write="write", code_prefix="DOK", search=("code", "title", "description"),
    readonly=("status", "version", "approved_by", "approved_on", "prepared_by", "current_revision", "effective_date",
              "pending_change", "draft_file_id", "checked_by", "checked_at", "revision_reason", "archived_at",
              "archived_by", "archive_note", "superseded_by", "retain_until"),
    enums={"category": TYPES,
           "status": ("draft", "in_check", "in_review", "published", "archived", "obsolete", "active", "retired"),
           "confidentiality": LEVELS, "revision_reason": ("new",) + REASONS})

REVISIONS = Resource("document_revisions", "Doküman Revizyonları", {
    "document_id": fk("documents"), "revision": "INTEGER NOT NULL", "change_summary": "TEXT NOT NULL",
    "prepared_by": "TEXT NOT NULL", "approved_by": "TEXT NOT NULL", "approved_at": "TIMESTAMP NOT NULL",
    "effective_date": "DATE NOT NULL", "file_id": "INTEGER", "file_name": "TEXT", "sha256": "TEXT",
    "reference_url": "TEXT", "checked_by": "TEXT", "checked_at": "TIMESTAMP", "reason": "TEXT"},
    module=M, unique=(("document_id", "revision"),), api=("list", "get"), search=("change_summary",), immutable=True)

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


POLICY_RULES.update({"documents.types": _check_types, "documents.code_format": _check_format,
                     "documents.protected_levels": _check_levels, "documents.check_step": _check_bool,
                     "documents.archive_retention_years": _check_years})


def doc_types(db):
    stored = policy(db, "documents.types", {}) or {}
    return {k: {**DEFAULT_TYPES[k], **(stored.get(k) or {})} for k in TYPES}


def code_format(db):
    return {**DEFAULT_FORMAT, **(policy(db, "documents.code_format", {}) or {})}


def rules(db):
    return {"types": doc_types(db), "code_format": code_format(db),
            "check_step": bool(policy(db, "documents.check_step", True)),
            "protected_levels": policy(db, "documents.protected_levels", ["confidential", "restricted"]),
            "archive_retention_years": int(policy(db, "documents.archive_retention_years", 10)),
            "policies": {r["code"]: r["id"] for r in rows(db, "SELECT id, code FROM tdr_policies WHERE code LIKE ?",
                                                          ("documents.%",))}}


def assign_code(db, category, process_id, principal=None):
    """Tür ve süreç kısaltmasından kod: PR-OLY-001. Sayaç önek başına ilerler, geri dönmez."""
    fmt = code_format(db)
    proc = (process_abbreviation(db, process_id, principal) if process_id else None) or fmt["no_process"]
    head = fmt["pattern"][:-len("{seq}")].replace("{type}", doc_types(db)[category]["abbr"]).replace("{process}", proc)
    return crud.next_number(db, DOCUMENTS.table, head, int(fmt["digits"]))


def suggest_folder(db, category, process_id):
    """Türü bildiren ilk etkin klasör; altında sürecin kategorisine (veya üst kategorisine) bağlı klasör varsa o."""
    folders = rows(db, "SELECT id, parent_id, category_id, doc_types FROM tdr_document_folders WHERE active=1 "
                       "ORDER BY COALESCE(position, 9999), id")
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
    if current and data.get("active") == 0 and current["active"]:
        inside = one(db, "SELECT COUNT(*) AS n FROM tdr_documents WHERE folder_id=? AND status NOT IN "
                         "('archived','obsolete','retired')", (current["id"],))["n"]
        if inside:
            raise crud.Invalid(f"Klasörde {inside} doküman var; pasifleştirmeden önce başka klasöre taşıyın")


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
    _hierarchy(db, data, merged, current)
    if current is None:
        data["prepared_by"] = principal.username if principal else "system"
        if not data.get("folder_id"):
            data["folder_id"] = suggest_folder(db, category, merged.get("process_id"))
        if not data.get("code"):
            data["code"] = assign_code(db, category, merged.get("process_id"), principal)
        return
    changed = (category != current["category"] or merged.get("process_id") != current["process_id"])
    if changed and not current["current_revision"] and current["status"] == "draft":
        data["code"] = assign_code(db, category, merged.get("process_id"), principal)   # hiç yayımlanmadı: kod yenilenir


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
DOCUMENTS.before_save = _document_rules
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
    allowed, contact = access(c.db, c.app, c.principal, crud.get(c.db, DOCUMENTS, file["document_id"]))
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
        updates = {"status": target, "pending_change": change[:2000], "checked_by": None, "checked_at": None}
        event, note = "submitted", change
        notify_to = (document["reviewer"], "Kontrolünüzü bekleyen doküman") if target == "in_check" \
            else (document["approver"], "Onayınızı bekleyen doküman")
    elif action == "check" and status == "in_check":
        _may_check(db, c.principal, document)
        updates = {"status": "in_review", "checked_by": c.principal.username, "checked_at": now}
        event, notify_to = "checked", (document["approver"], "Onayınızı bekleyen doküman")
    elif action == "approve" and status == "in_review":
        _may_approve(db, c.principal, document)
        revision = (document["current_revision"] or 0) + 1
        file = one(db, "SELECT * FROM tdr_document_files WHERE id=?", (document["draft_file_id"],)) \
            if document["draft_file_id"] else None
        reason = document["revision_reason"] or ("new" if revision == 1 else "other")
        db.execute("INSERT INTO tdr_document_revisions (document_id, revision, change_summary, prepared_by, approved_by, "
                   "approved_at, effective_date, file_id, file_name, sha256, reference_url, checked_by, checked_at, reason) "
                   "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                   (document["id"], revision, document["pending_change"] or "İlk yayın", document["prepared_by"]
                    or document["owner"] or "bilinmiyor", c.principal.username, now, today.isoformat(),
                    file["id"] if file else None, file["file_name"] if file else None, file["sha256"] if file else None,
                    document["reference_url"], document["checked_by"], document["checked_at"], reason))
        months = document["review_period_months"] or 12
        updates = {"status": "published", "current_revision": revision, "version": f"Rev. {revision}",
                   "effective_date": today.isoformat(), "approved_by": c.principal.username,
                   "approved_on": today.isoformat(), "pending_change": None, "revision_reason": None,
                   "review_date": (today + timedelta(days=round(months * 30.44))).isoformat()}
        event, notify_to = "approved", (document["prepared_by"], "Dokümanınız yayımlandı")
    elif action == "reject" and status in ("in_check", "in_review"):
        if not note:
            raise crud.Invalid("İade gerekçesi gerekli")
        if status == "in_check":
            _may_check(db, c.principal, document)
        elif not c.principal.can("manage") and not _is(db, c.principal, document["approver"]):
            raise crud.Forbidden("İade yetkiniz yok")
        updates = {"status": "draft", "checked_by": None, "checked_at": None}
        event, notify_to = "returned", (document["prepared_by"], "Dokümanınız gerekçeyle iade edildi")
    elif action == "revise" and status == "published":
        crud.check_scope(db, DOCUMENTS, c.principal, document)
        if not (_is(db, c.principal, document["owner"]) or c.principal.can("manage")):     # K-057 (SDV-AN-25)
            raise crud.Forbidden("Yeni revizyonu doküman sahibi veya yönetim seviyesi (Tedarikçi Yöneticisi, Yönetici) "
                                 "başlatır; değişiklik önerinizi doküman sahibine iletin")
        reason = c.body.get("reason")
        if reason not in REASONS:
            raise crud.Invalid("Revizyon nedenini seçin")
        updates = {"status": "draft", "prepared_by": c.principal.username, "draft_file_id": None,
                   "revision_reason": reason, "checked_by": None, "checked_at": None}
        event = "revision_started"
        note = CHOICES["revision_reason"][reason] + (f": {note}" if note else "")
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
        updates = {"status": "archived", "archived_at": now, "archived_by": c.principal.username, "archive_note": note[:2000],
                   "superseded_by": successor or None,
                   "retain_until": _years_later(today, years).isoformat()}
        event = "archived"
    else:
        raise crud.Conflict("Bu durumda bu işlem yapılamaz")
    sets = ", ".join(f"{k}=?" for k in updates)
    db.execute(f"UPDATE tdr_documents SET {sets}, updated_at=? WHERE id=?", (*updates.values(), now, document["id"]))
    _event(db, document["id"], event, c.principal, note, revision)
    audit.log(db, c.principal, action.upper(), DOCUMENTS.name, document["id"],
              {"from": status, "to": updates.get("status", status), "note": note or None})
    if notify_to and notify_to[0] and not _is(db, c.principal, notify_to[0]):
        _notify(db, "document.review", f"{notify_to[1]}: {document['code']} {document['title']}",
                f"{document['code']} {document['title']} — {note or 'ayrıntı doküman kartında'}",
                users=[_username(db, notify_to[0])], link=f"#/r/documents/{document['id']}",
                object_type="documents", object_id=document["id"])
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
    document["people"] = people(db, [document], document["revisions"], document["events"])
    return document


def context(c):
    authz.check(c.principal, DOCUMENTS, "read")
    return context_data(c.db, c.app, c.params["id"], c.principal)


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
        superseded_by, retain_until FROM tdr_documents ORDER BY code""")
    levels = policy(db, "documents.protected_levels", ["confidential", "restricted"])
    for d in docs:
        d["locked"] = d["confidentiality"] in levels and not access(db, c.app, c.principal, d)[0]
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
    return {"code": f"{head}{start + 1:0{int(fmt['digits'])}d}", "folder_id": suggest_folder(c.db, category,
                                                                                             int(process_id) if process_id and str(process_id).isdigit() else None)}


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


def seed_folders(db):
    """Önerilen klasör yapısı; tablo boşsa bir kez kurulur (yönetici sonra düzenler)."""
    if one(db, "SELECT COUNT(*) AS n FROM tdr_document_folders")["n"]:
        return 0
    seed_categories(db)
    made = 0
    for position, (name, kinds, description) in enumerate(FOLDER_SEED, start=1):
        folder = crud.insert(db, FOLDERS, {"name": name, "doc_types": kinds, "description": description,
                                           "position": position * 10})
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
