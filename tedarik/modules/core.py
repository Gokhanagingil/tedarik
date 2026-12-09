"""Çekirdek: birimler, tedarikçi tipleri, ürün/hizmet kataloğu, firmalar, angajmanlar, sahiplikler.

Temel ayrım: Firma tekil tüzel kişidir (VKN ile); tedarikçi, müşteri, iş ortağı... firmanın ilişkileridir (K-044,
firms.py). "Hangi birim, hangi ürün/hizmeti, kimin için,
kimin sahipliğinde alıyor" bilgisi Angajman kaydında durur. Performans, anket ve risk angajmana bağlanır.
"""
import json
import re
from datetime import date, timedelta
from pathlib import Path

from .. import audit, auth as authz, crud, mfa
from ..db import fold, one, rows, utcnow
from ..http import API
from ..schema import RESOURCES, Resource, fk
from . import firms, integrations, operations, platform_access   # kaynak tanımları göç (sync) öncesi yüklenmeli
from .. import people

M = "core"
ACTIVE = "INTEGER NOT NULL DEFAULT 1"

POLICIES = Resource("policies", "Politika Parametreleri", {
    "code": "TEXT NOT NULL UNIQUE", "value_json": "TEXT NOT NULL", "description": "TEXT",
    "change_reason": "TEXT", "pending_value_json": "TEXT", "pending_reason": "TEXT", "pending_by": "TEXT",
    "pending_at": "TIMESTAMP", "updated_at": "TIMESTAMP"},
    module=M, write="admin", search=("code", "description"),
    readonly=("pending_value_json", "pending_reason", "pending_by", "pending_at"))
# K-062 (PLT-AN-23): kişinin yaptığı değer değişikliği gerekçelidir (change_reason, denetim izinde önceki değerle);
# `policy.dual_control` listesindeki parametrede yeni değer önce "onay bekliyor" (pending_*) olarak saklanır ve başka
# bir Yönetici onaylayınca geçerli olur.
DUAL_CONTROL_DEFAULT = ["privacy.notification_hours", "privacy.subject_request_days",
                        "privacy.transfer_notice_business_days", "privacy.holidays"]


def policy(db, code, default=None):
    """Süreç kuralı parametresi (ör. gözden geçirme sıklığı). Kod değişmeden yönetici değiştirir.
    Okuma önbelleği açıkken (db.read_cache) tüm parametreler tek sorguda okunur."""
    cache = getattr(db, "read_cache", None)
    if cache is not None:
        if "policies" not in cache:
            cache["policies"] = {r["code"]: r["value_json"] for r in rows(db, "SELECT code, value_json FROM tdr_policies")}
        raw = cache["policies"].get(code)
        return json.loads(raw) if raw is not None else default
    row = one(db, "SELECT value_json FROM tdr_policies WHERE code=?", (code,))
    return json.loads(row["value_json"]) if row else default


# Modüllerin kendi politika kodları için doğrulayıcılar: kod -> işlev(değer); geçersizse crud.Invalid fırlatır.
POLICY_RULES = {}
# Veritabanına bakması gereken doğrulayıcılar (ör. değer bir kullanıcıyı gösteriyor mu): kod -> işlev(db, değer)
POLICY_DB_RULES = {}
# Değer kaydedildikten sonra aynı işlemde çalışan etkiler (ör. risk seviyesi sınırları değişince kayıtlı seviyeler
# yeniden hesaplanır, RSK-AN-04): kod -> işlev(db, değer, principal)
POLICY_EFFECTS = {}


# Modül dışında yazılan bilinen kodlar (ör. Bildirimler ekranı); modüllerin DEFAULT_POLICIES kodları ayrıca okunur.
EXTRA_POLICY_CODES = {"notify.events", "sourcing.min_quotes", "servicenow.tasks"}


def known_policy_codes():
    """Yüklü modüllerin tanıdığı parametre kodları (PLT-AN-21): her modülün DEFAULT_POLICIES listesi, doğrulayıcısı
    olan kodlar ve modül dışında yazılan kodlar. Bilinmeyen kodla parametre açılmaz; açılsa da hiçbir modül okumaz."""
    import sys
    codes = set(EXTRA_POLICY_CODES) | set(POLICY_RULES) | set(POLICY_DB_RULES)
    for name, mod in list(sys.modules.items()):
        defaults = getattr(mod, "DEFAULT_POLICIES", None) if name.startswith("tedarik.modules.") else None
        if isinstance(defaults, dict):
            codes |= set(defaults)
        elif defaults:
            codes |= {d[0] for d in defaults}
    return codes


def human(principal):
    """Kullanıcı oturumu (yerel, Entra veya geliştirme); sistem işlemi (kurulum, demo, göç) ve makine anahtarı değil."""
    return principal is not None and getattr(principal, "auth_type", None) in ("session", "dev") \
        and principal.role not in ("MACHINE", "COLLECTOR")


def dual_control_codes(db):
    """İkinci Yönetici onayıyla değişen parametreler (K-062). Listenin kendisi her zaman ikinci onaya tabidir."""
    listed = policy(db, "policy.dual_control", DUAL_CONTROL_DEFAULT)
    return set(listed if isinstance(listed, list) else DUAL_CONTROL_DEFAULT) | {"policy.dual_control"}


def _validate_value(db, code, value):
    rule = POLICY_RULES.get(code)
    if rule:
        rule(value)
    if POLICY_DB_RULES.get(code):
        POLICY_DB_RULES[code](db, value)


def _policy_rules(db, data, current, principal):
    if current is not None and "code" in data and data["code"] != current["code"]:
        raise crud.Invalid("code: Parametre kodu değiştirilemez; modüller parametreyi bu kodla okur")
    if current is None and data.get("code") not in known_policy_codes():
        raise crud.Invalid(f"code: '{data.get('code')}' bilinen bir parametre kodu değil; parametreler modüllerle "
                           "birlikte gelir, yalnızca değerleri değiştirilir")
    if "value_json" in data:
        try:
            value = json.loads(data["value_json"])
        except (TypeError, ValueError):
            raise crud.Invalid("Değer geçerli JSON olmalı (ör. 3 veya {\"critical\": 6})") from None
        code = data.get("code") or (current or {}).get("code")
        _validate_value(db, code, value)
        if current is not None and human(principal) and value != json.loads(current["value_json"]):
            reason = (data.get("change_reason") or "").strip()
            if len(reason) < 10:
                raise crud.Invalid("Değişiklik gerekçesi en az 10 karakter olmalı (neden değiştiğini yazın; denetim "
                                   "izinde önceki değerle birlikte saklanır)")
            data["change_reason"] = reason
            if code in dual_control_codes(db):
                if current.get("pending_value_json"):
                    raise crud.Conflict("Bu parametrede onay bekleyen bir değişiklik var; önce o değişiklik karara "
                                        "bağlanır")
                data.update(pending_value_json=data.pop("value_json"), pending_reason=data.pop("change_reason"),
                            pending_by=principal.username, pending_at=utcnow())
    elif "change_reason" in data and current is not None:
        data["change_reason"] = (data.get("change_reason") or "").strip() or current.get("change_reason")


POLICIES.before_save = _policy_rules


def _policy_proposed(db, record_id, data, current, principal):
    if not data.get("pending_value_json"):
        return
    from ..notify import enqueue
    from .operations import admins
    others = [u for u in admins(db) if u != principal.username]
    enqueue(db, "policy.change_requested", f"Parametre değişikliği onay bekliyor: {current['code']}",
            f"{principal.username} {current['code']} parametresini {current['value_json']} değerinden "
            f"{data['pending_value_json']} değerine değiştirmeyi önerdi.\n\nGerekçe: {data['pending_reason']}\n\n"
            "Değişiklik ikinci bir Yönetici onaylayınca geçerli olur (K-062).",
            users=others, link=f"#/r/policies/{record_id}", object_type="policies", object_id=record_id,
            dedupe=f"policy.change_requested:{record_id}:{data['pending_at']}")


def decide_policy(c):
    """İkinci Yönetici onayı (K-062): approve (değer geçerli olur), reject (gerekçeli red) veya withdraw (öneren geri
    çeker). Öneren onaylayamaz ve reddedemez."""
    authz.require_human(c.principal)
    authz.check(c.principal, POLICIES, "write")
    row = crud.get(c.db, POLICIES, c.params["id"])
    if not row.get("pending_value_json"):
        raise crud.Conflict("Bu parametrede onay bekleyen değişiklik yok")
    decision, note = c.body.get("decision"), (c.body.get("note") or "").strip()
    if decision not in ("approve", "reject", "withdraw"):
        raise crud.Invalid("Karar: approve (onayla), reject (reddet) veya withdraw (geri çek)")
    own = row["pending_by"] == c.principal.username
    if decision == "withdraw" and not own:
        raise crud.Forbidden("Öneriyi yalnızca öneren geri çeker; diğer Yöneticiler onaylar veya reddeder")
    if decision != "withdraw" and own:
        raise crud.Forbidden("Değişikliği öneren onaylayamaz veya reddedemez; başka bir Yönetici karar verir")
    if decision == "reject" and len(note) < 10:
        raise crud.Invalid("Red gerekçesi en az 10 karakter olmalı")
    clear = "pending_value_json=NULL, pending_reason=NULL, pending_by=NULL, pending_at=NULL"
    if decision == "approve":
        value = json.loads(row["pending_value_json"])
        _validate_value(c.db, row["code"], value)          # öneriden sonra değişen koşullar (ör. ilişkili kayıt)
        reason = row["pending_reason"] + f" (onaylayan: {c.principal.username}" + (f"; {note}" if note else "") + ")"
        c.db.execute(f"UPDATE tdr_policies SET value_json=?, change_reason=?, updated_at=?, {clear} WHERE id=?",
                     (row["pending_value_json"], reason[:2000], utcnow(), row["id"]))
        _policy_effect(c.db, row["id"], {"value_json": row["pending_value_json"]}, c.principal)
    else:
        c.db.execute(f"UPDATE tdr_policies SET updated_at=?, {clear} WHERE id=?", (utcnow(), row["id"]))
    if decision != "withdraw":              # öneren sonucu öğrensin
        from ..notify import enqueue
        verdict = "onaylandı ve geçerli oldu" if decision == "approve" else "reddedildi"
        enqueue(c.db, "policy.change_requested", f"Parametre değişikliğiniz {verdict}: {row['code']}",
                f"{c.principal.username}, {row['code']} için önerdiğiniz {row['pending_value_json']} değerini "
                f"{'onayladı' if decision == 'approve' else 'reddetti'}." + (f"\n\nNot: {note}" if note else ""),
                users=[row["pending_by"]], link=f"#/r/policies/{row['id']}", object_type="policies",
                object_id=row["id"], dedupe=f"policy.decided:{row['id']}:{row['pending_at']}")
    audit.log(c.db, c.principal, "DECIDE", "policies", row["id"],
              {"code": row["code"], "decision": decision, "önceki": row["value_json"],
               "önerilen": row["pending_value_json"], "öneren": row["pending_by"],
               "öneri_gerekçesi": row["pending_reason"], "not": note or None})
    return crud.get(c.db, POLICIES, row["id"])


def _policy_effect(db, record_id, data, principal):
    if "value_json" not in data:
        return
    row = one(db, "SELECT code, value_json FROM tdr_policies WHERE id=?", (record_id,))
    effect = POLICY_EFFECTS.get(row["code"]) if row else None
    if effect:
        effect(db, json.loads(row["value_json"]), principal)


POLICIES.after_insert = _policy_effect


def _policy_after_update(db, record_id, data, current, principal):
    _policy_effect(db, record_id, data, principal)
    _policy_proposed(db, record_id, data, current, principal)


POLICIES.after_update = _policy_after_update

COMPANIES = Resource("companies", "Şirketler", {
    "code": "TEXT NOT NULL UNIQUE", "name": "TEXT NOT NULL", "kind": "TEXT NOT NULL DEFAULT 'own'",
    "parent_id": fk("companies", False), "tax_id": "TEXT", "sector": "TEXT", "country": "TEXT",
    "servicenow_ref": "TEXT", "description": "TEXT", "active": ACTIVE,
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP", "firm_id": fk("suppliers", False)},
    module=M, write="admin", machine="r", code_prefix="SRK", search=("code", "name", "servicenow_ref"),
    enums={"kind": ("own", "customer")})     # K-018: riskler şirkete bağlıdır (kendi şirketimiz / müşterimiz)
# K-044: müşteri şirketi (ve tedarikçimiz de olan grup şirketi) firma ana kaydına bağlanır (firm_id).

ORG_UNITS = Resource("org_units", "Birimler", {
    "code": "TEXT NOT NULL UNIQUE", "name": "TEXT NOT NULL", "parent_id": fk("org_units", False),
    "manager": "TEXT", "active": ACTIVE}, module=M, write="admin", machine="r", code_prefix="BRM",
    search=("code", "name"))

# K-039: süreç kategorileri kurumun süreç kataloğunun iskeletidir; kurulumda ISO/IEC 20000-1:2018 madde yapısıyla
# önerilir (madde numarası + kısa Türkçe başlık), yönetici ekler, adlandırır veya pasifleştirir.
PROCESS_CATEGORIES = Resource("process_categories", "Süreç Kategorileri", {
    "code": "TEXT NOT NULL UNIQUE", "name": "TEXT NOT NULL", "parent_id": fk("process_categories", False),
    "standard": "TEXT", "clause": "TEXT", "description": "TEXT", "position": "INTEGER", "active": ACTIVE},
    module=M, write="admin", machine="r", code_prefix="SKT", search=("code", "name", "clause"))

PROCESSES = Resource("processes", "Süreçler", {
    "code": "TEXT NOT NULL UNIQUE", "name": "TEXT NOT NULL", "process_type": "TEXT NOT NULL DEFAULT 'core'",
    "parent_id": fk("processes", False), "owner": "TEXT", "org_unit_id": fk("org_units", False),
    "position": "INTEGER", "inputs": "TEXT", "outputs": "TEXT", "description": "TEXT",
    "active": ACTIVE, "category_id": fk("process_categories", False), "abbreviation": "TEXT",
    # SDV-AN-05 (K-070): dönemsel gözden geçirme; sıklık process.review_months politikasından, tarih sahibin İşlerim'inde
    "review_date": "DATE", "last_reviewed_at": "TIMESTAMP", "last_reviewed_by": "TEXT"},
    module=M, write="admin", machine="r", code_prefix="SRC", search=("code", "name", "owner", "abbreviation"),
    readonly=("last_reviewed_at", "last_reviewed_by"),
    enums={"process_type": ("management", "core", "support")})   # ISO 9001 4.4 süreç yaklaşımı

# SDV-AN-05 (K-070): her gözden geçirme değiştirilemez bir kayıt bırakır (kim, ne zaman, not, sonraki tarih)
PROCESS_REVIEWS = Resource("process_reviews", "Süreç Gözden Geçirmeleri", {
    "process_id": fk("processes"), "reviewed_by": "TEXT NOT NULL", "reviewed_at": "TIMESTAMP NOT NULL",
    "note": "TEXT NOT NULL", "previous_review_date": "DATE", "next_review_date": "DATE NOT NULL"},
    module=M, api=("list",), write="admin", immutable=True, machine="r", search=("note",), indexes=(("process_id",),))

# K-039: süreçler arası girdi/çıktı (SIPOC). Bir uç süreç olmak zorunda; öbür uç süreç veya dış taraf (müşteri,
# tedarikçi, düzenleyici) olabilir. Diyagram ve süreç kartındaki girdi/çıktı listesi buradan çizilir.
# K-070: dış taraf isteğe bağlı olarak firma ilişki türüne ve firmaya (SDV-AN-07), bağ bir dokümana (form / kayıt,
# SDV-AN-08) bağlanır. Doküman modülü kapalı olabileceği için document_id yabancı anahtar değildir; kural denetler.
PROCESS_FLOWS = Resource("process_flows", "Süreç Girdi ve Çıktıları", {
    "code": "TEXT NOT NULL UNIQUE", "source_id": fk("processes", False), "source_party": "TEXT",
    "source_party_kind": "TEXT", "source_firm_id": fk("suppliers", False),
    "name": "TEXT NOT NULL", "kind": "TEXT NOT NULL DEFAULT 'information'",
    "target_id": fk("processes", False), "target_party": "TEXT",
    "target_party_kind": "TEXT", "target_firm_id": fk("suppliers", False),
    "description": "TEXT", "document_id": "INTEGER", "active": ACTIVE,
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, write="admin", machine="r", code_prefix="SGC", search=("code", "name", "source_party", "target_party"),
    enums={"kind": ("information", "request", "document", "service", "approval"),
           "source_party_kind": firms.RELATIONS, "target_party_kind": firms.RELATIONS},
    indexes=(("source_id",), ("target_id",)))


def _no_cycle(db, table, current, parent, message):
    """Üst kayıt zinciri kaydın kendisine dönmemeli (kategori, süreç; SDV-AN-01)."""
    seen = {current["id"]} if current else set()
    while parent:
        if parent in seen:
            raise crud.Invalid(message)
        seen.add(parent)
        row = one(db, f"SELECT parent_id FROM {table} WHERE id=?", (parent,))
        parent = row["parent_id"] if row else None


def category_subtree(db, category_id):
    """Kategori ve tüm alt kategorilerinin kimlikleri (pasifler dahil)."""
    found, frontier = [category_id], [category_id]
    while frontier:
        marks = ",".join("?" * len(frontier))
        frontier = [r["id"] for r in rows(db, f"SELECT id FROM tdr_process_categories WHERE parent_id IN ({marks})",
                                          frontier) if r["id"] not in found]
        found += frontier
    return found


def _category_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    if data.get("parent_id") is not None:
        _no_cycle(db, "tdr_process_categories", current, data["parent_id"],
                  "Kategori kendisinin veya alt kategorisinin altına bağlanamaz")
    if not (merged.get("name") or "").strip():
        raise crud.Invalid("Kategori adı boş olamaz")
    if current and data.get("active") == 0 and current["active"]:
        # SDV-AN-03 (K-070): içinde (alt kategoriler dahil) aktif süreç olan kategori pasifleşmez; süreçler sessizce
        # kategorisiz sayılmaz. Klasörün kuralı (içinde doküman olan klasör pasifleşmez) ile aynı yaklaşım.
        ids = category_subtree(db, current["id"])
        inside = rows(db, f"SELECT code FROM tdr_processes WHERE active=1 AND category_id IN ({','.join('?' * len(ids))}) "
                          "ORDER BY code", ids)
        if inside:
            raise crud.Invalid(f"Kategoride veya alt kategorilerinde {len(inside)} aktif süreç var ("
                               + ", ".join(r["code"] for r in inside[:5]) + (" …" if len(inside) > 5 else "")
                               + "); pasifleştirmeden önce süreçleri başka bir kategoriye taşıyın")
    if merged.get("active", 1) and merged.get("parent_id") and (current is None or "parent_id" in data
                                                                or (data.get("active") and not current["active"])):
        parent = one(db, "SELECT code, name, active FROM tdr_process_categories WHERE id=?", (merged["parent_id"],))
        if parent and not parent["active"]:
            raise crud.Invalid(f"Üst kategori pasif ({parent['code']} {parent['name']}); önce üst kategoriyi etkinleştirin "
                               "veya başka bir üst kategori seçin")


def _category_cascade(db, record_id, data, current, principal):
    """SDV-AN-03 (K-070): pasifleşen kategorinin alt kategorileri de pasifleşir (her biri denetim izine yazılır)."""
    if data.get("active") != 0 or not current["active"]:
        return
    for sub in category_subtree(db, record_id)[1:]:
        if db.execute("UPDATE tdr_process_categories SET active=0 WHERE id=? AND active=1", (sub,)).rowcount:
            audit.log(db, principal or SYSTEM, "UPDATE", PROCESS_CATEGORIES.name, sub,
                      {"active": {"önceki": 1, "yeni": 0}}, description="Üst kategori pasifleştirildiği için")


def _flow_end_rules(db, data, current, merged, side):
    """SDV-AN-06/07 (K-070): uçtaki süreç aktif olmalı; dış taraf isteğe bağlı olarak firma ilişki türüne ve firmaya
    bağlanır. Süreç seçilen uçta dış taraf bilgisi tutulmaz."""
    pid, party, kind, firm = (f"{side}_id", f"{side}_party", f"{side}_party_kind", f"{side}_firm_id")
    label = "Kaynak" if side == "source" else "Hedef"
    reactivated = current is not None and data.get("active") == 1 and not current["active"]
    if merged.get(pid) and (current is None or pid in data or reactivated):
        row = one(db, "SELECT code, name, active FROM tdr_processes WHERE id=?", (merged[pid],))
        if row and not row["active"] and (current is None or merged[pid] != current.get(pid) or reactivated):
            raise crud.Invalid(f"{label} süreç pasif ({row['code']} {row['name']}); pasif sürece bağ tanımlanmaz, haritada "
                               "görünmez. Aktif bir süreç seçin")
    if merged.get(pid):
        for key in (party, kind, firm):
            if merged.get(key) is not None:
                merged[key] = data[key] = None
        return
    if merged.get(firm) and (current is None or firm in data or kind in data):
        row = one(db, "SELECT id, name FROM tdr_suppliers WHERE id=?", (merged[firm],))
        if not row:
            raise crud.Invalid(f"{label} firma bulunamadı")
        if merged.get(kind) and not one(db, "SELECT 1 AS x FROM tdr_firm_relations WHERE supplier_id=? AND relation=? "
                                            "AND status<>'ended'", (row["id"], merged[kind])):
            from ..labels import choice
            raise crud.Invalid(f"{label} firma {row['name']} için etkin «{choice('firm_relations', 'relation', merged[kind])}» "
                               "ilişkisi yok; Firma 360'tan ilişkiyi ekleyin veya taraf türünü değiştirin")
        if not merged.get(party):
            merged[party] = data[party] = row["name"]


def _flow_document_rules(db, data, current, merged):
    """SDV-AN-08 (K-070): bağın karşılık geldiği doküman (form / kayıt). Doküman modülü kapalıysa seçilemez; yeni
    bağda arşivdeki doküman seçilmez."""
    doc_id = data.get("document_id")
    if not doc_id or (current is not None and doc_id == current.get("document_id")):
        return
    if "id" not in db.columns("tdr_documents"):
        raise crud.Invalid("Doküman modülü açık değil; bağa doküman seçilemez")
    doc = one(db, "SELECT code, title, status FROM tdr_documents WHERE id=?", (doc_id,))
    if not doc:
        raise crud.Invalid("Seçilen doküman bulunamadı")
    if doc["status"] in ("archived", "obsolete", "retired", "disposed"):
        raise crud.Invalid(f"{doc['code']} arşivde; yürürlükteki veya hazırlanan bir doküman seçin")


def _flow_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    for key in ("source_party", "target_party", "name"):
        if isinstance(merged.get(key), str):
            merged[key] = merged[key].strip() or None
            if key in data:
                data[key] = merged[key]
    src, dst = merged.get("source_id"), merged.get("target_id")
    if not src and not dst:
        raise crud.Invalid("Kaynak veya hedeften en az biri süreç olmalı")
    if src and dst and src == dst:
        raise crud.Invalid("Kaynak ve hedef aynı süreç olamaz")
    _flow_end_rules(db, data, current, merged, "source")
    _flow_end_rules(db, data, current, merged, "target")
    _flow_document_rules(db, data, current, merged)
    if not src and not merged.get("source_party"):
        raise crud.Invalid("Kaynak süreç seçin veya dış kaynağı yazın (ör. Müşteri, Tedarikçi)")
    if not dst and not merged.get("target_party"):
        raise crud.Invalid("Hedef süreç seçin veya dış hedefi yazın (ör. Müşteri, Düzenleyici kurum)")
    if not merged.get("name"):
        raise crud.Invalid("Akan girdi/çıktının adını yazın (ör. Değişiklik talebi)")
    dup = one(db, """SELECT code, active FROM tdr_process_flows WHERE COALESCE(source_id, 0)=? AND COALESCE(target_id, 0)=?
        AND tdr_fold(COALESCE(source_party, ''))=? AND tdr_fold(COALESCE(target_party, ''))=? AND tdr_fold(name)=?
        AND id<>?""", (src or 0, dst or 0, fold(merged.get("source_party") or ""),
                       fold(merged.get("target_party") or ""), fold(merged["name"]),
                       current["id"] if current else 0))
    if dup and not dup["active"]:                     # SDV-AN-09: pasif kayıt yeniden açılmaz, etkinleştirilir
        raise crud.Invalid(f"Aynı uçlar arasında bu ad pasif bir kayıtta tanımlı ({dup['code']}); yeni kayıt açmak "
                           "yerine o kaydı açıp Aktif işaretini yeniden verin")
    if dup:
        raise crud.Invalid(f"Aynı uçlar arasında bu ad zaten tanımlı ({dup['code']})")


ABBR_STOP = {"VE", "ILE", "YONETIMI", "YONETIM", "SURECI", "SURECLERI", "VEYA", "ICIN"}


def _abbr_text(value):
    return "".join(ch for ch in fold(value or "").upper() if ch.isascii() and ch.isalnum())


def _process_rules(db, data, current, principal):
    """Süreç kısaltması doküman kodlarında kullanılır (K-040): 2–6 harf/rakam, tekil. Üst süreç zinciri döngü
    kuramaz (K-057, SDV-AN-01): döngüdeki süreç Süreç Haritası'ndan kaybolur."""
    if data.get("parent_id") is not None:
        _no_cycle(db, "tdr_processes", current, data["parent_id"],
                  "Süreç kendisinin veya alt sürecinin altına bağlanamaz")
    active_master(db, data, current, (("category_id", "tdr_process_categories", "Kategori"),))   # SDV-AN-03 (K-070)
    merged = {**(current or {}), **data}
    if not merged.get("review_date") and merged.get("active", 1):       # SDV-AN-05 (K-070): ilk gözden geçirme tarihi
        data["review_date"] = next_process_review(db)
    if "abbreviation" not in data:
        return
    abbr = _abbr_text(data["abbreviation"]) if data["abbreviation"] else None
    if data["abbreviation"] and (abbr != str(data["abbreviation"]).strip().upper() or not 2 <= len(abbr) <= 6):
        raise crud.Invalid("Süreç kısaltması 2–6 karakter olmalı; yalnızca Latin harf (Türkçe karaktersiz) ve rakam")
    if abbr and one(db, "SELECT id FROM tdr_processes WHERE abbreviation=? AND id<>?", (abbr, current["id"] if current else 0)):
        raise crud.Invalid(f"{abbr} kısaltması başka bir süreçte kullanılıyor")
    data["abbreviation"] = abbr


def suggest_abbreviation(db, name, exclude=0):
    """Süreç adından tekil kısaltma önerir: çok kelimede baş harfler (Hizmet Seviyesi → HS), tek kelimede ilk harf ve
    sonraki iki ünsüz (Olay → OLY, Değişiklik → DGS); doluysa harf eklenir, yine doluysa rakam."""
    words = [w for w in "".join(ch if ch.isalnum() else " " for ch in fold(name or "").upper()).split()
             if w.isascii() and w not in ABBR_STOP] or ["GENEL"]
    first = words[0]
    consonants = first[0] + "".join(ch for ch in first[1:] if ch not in "AEIOU")
    candidates = ["".join(w[0] for w in words[:3])] if len(words) > 1 else []
    candidates += [consonants[:3], first[:3], first[0] + (words[1][:2] if len(words) > 1 else first[1:3]), consonants[:4]]
    taken = {r["abbreviation"] for r in rows(db, "SELECT abbreviation FROM tdr_processes WHERE abbreviation IS NOT NULL "
                                                "AND id<>?", (exclude,))}
    for c in candidates:
        if len(c) >= 2 and c not in taken:
            return c
    base = (candidates[0] if len(candidates[0]) >= 2 else first[:3])[:4]
    return next(f"{base}{n}" for n in range(2, 1000) if f"{base}{n}" not in taken)


def process_abbreviation(db, process_id, principal=None):
    """Sürecin kısaltması; tanımlı değilse addan üretilir ve sürece yazılır (kod bir kez verildi mi sabit kalır)."""
    process = one(db, "SELECT id, name, abbreviation FROM tdr_processes WHERE id=?", (process_id,))
    if not process:
        return None
    if process["abbreviation"]:
        return process["abbreviation"]
    abbr = suggest_abbreviation(db, process["name"], process["id"])
    db.execute("UPDATE tdr_processes SET abbreviation=? WHERE id=?", (abbr, process["id"]))
    actor = principal or authz.Principal("system", "ADMIN", "system", "Doküman kodlama")
    audit.log(db, actor, "UPDATE", "processes", process["id"], {"abbreviation": abbr, "auto": True})
    return abbr


PROCESS_CATEGORIES.before_save = _category_rules
PROCESS_CATEGORIES.after_update = _category_cascade
PROCESS_FLOWS.before_save = _flow_rules
PROCESSES.before_save = _process_rules
SYSTEM = authz.Principal("system", "ADMIN", "system", "Sistem")


def next_process_review(db, start=None):
    """SDV-AN-05 (K-070): sürecin sonraki gözden geçirme tarihi (process.review_months ay sonra)."""
    return add_months(start or date.today(), int(policy(db, "process.review_months", 12))).isoformat()


def review_process(c):
    """SDV-AN-05 (K-070): süreç sahibi (veya Yönetici) süreç tanımını gözden geçirdiğini kaydeder: amaç, sahip, girdi /
    çıktılar, kategori ve dokümanlar hâlâ doğru mu. Not zorunludur; kayıt değiştirilemez gözden geçirme geçmişine ve
    denetim izine yazılır, sonraki tarih process.review_months kadar ileri alınır."""
    authz.require_human(c.principal)
    authz.require(c.principal, "write")
    record = crud.get(c.db, PROCESSES, c.params["id"])
    if not people.is_me(c.principal, record["owner"]):
        authz.require(c.principal, "admin")
    if not record["active"]:
        raise crud.Invalid("Pasif süreç gözden geçirilmez")
    note = str((c.body or {}).get("note") or "").strip()[:2000]
    if len(note) < 10:
        raise crud.Invalid("Gözden geçirme notunu yazın (en az 10 karakter): neye bakıldı, değişiklik gerekti mi")
    now, nxt = utcnow(), next_process_review(c.db)
    c.db.execute("UPDATE tdr_processes SET review_date=?, last_reviewed_at=?, last_reviewed_by=? WHERE id=?",
                 (nxt, now, c.principal.username, record["id"]))
    c.db.execute("INSERT INTO tdr_process_reviews (process_id, reviewed_by, reviewed_at, note, previous_review_date, "
                 "next_review_date) VALUES (?,?,?,?,?,?)", (record["id"], c.principal.username, now, note,
                                                            record["review_date"], nxt))
    audit.log(c.db, c.principal, "REVIEW", PROCESSES.name, record["id"],
              {"önceki": {"review_date": record["review_date"]}, "yeni": {"review_date": nxt}}, description=note)
    return crud.get(c.db, PROCESSES, record["id"])


def process_health_checks(db, check, count):
    """SDV-AN-05 (K-070): gözden geçirme tarihi geçmiş veya tanımsız aktif süreçler."""
    today = date.today().isoformat()
    items = [{"id": r["id"], "code": r["code"], "title": r["title"],
              "detail": f"Gözden geçirme tarihi {r['review_date']}" if r["review_date"] else "Gözden geçirme tarihi yok"}
             for r in rows(db, """SELECT id, code, name AS title, review_date FROM tdr_processes WHERE active=1 AND
                 (review_date IS NULL OR review_date < ?) ORDER BY review_date""", (today,))]
    return [check("processes_review_overdue", "Gözden geçirme tarihi geçmiş süreçler",
                  "ISO 9001 4.4 ve 9.1: süreç tanımı (amaç, sahip, girdi / çıktılar, dokümanlar) dönemsel olarak gözden "
                  "geçirilir. Süreç sahibi kartta \"Gözden geçirildi\" der; sıklık process.review_months parametresindedir.",
                  "medium", items, "processes",
                  population=count(db, "SELECT COUNT(*) AS n FROM tdr_processes WHERE active=1"))]


def processes_to_review(db, names, soon):
    """SDV-AN-05 (K-070): sahibin İşlerim'i; tarihi yaklaşan veya geçen aktif süreçler."""
    marks = ",".join("?" * len(names))
    return rows(db, f"""SELECT id, code, name AS title, review_date, review_date AS due_date FROM tdr_processes
        WHERE owner IN ({marks}) AND active=1 AND (review_date IS NULL OR review_date <= ?) ORDER BY review_date""",
                (*names, soon))

SUPPLIER_TYPES = Resource("supplier_types", "Tedarikçi Tipleri", {
    "code": "TEXT NOT NULL UNIQUE", "name": "TEXT NOT NULL", "description": "TEXT", "active": ACTIVE},
    module=M, write="admin", machine="r", code_prefix="TIP")

CATALOG_ITEMS = Resource("catalog_items", "Ürün ve Hizmetler", {
    "code": "TEXT NOT NULL UNIQUE", "name": "TEXT NOT NULL", "kind": "TEXT NOT NULL DEFAULT 'service'",
    "category": "TEXT", "description": "TEXT", "active": ACTIVE},
    module=M, enums={"kind": ("product", "service")}, machine="r", code_prefix="URN")


def _org_unit_rules(db, data, current, principal):
    """FRM-AN-01 (K-064): birim hiyerarşisi döngü kuramaz (süreç ve kategorideki kuralla aynı)."""
    if data.get("parent_id") is not None:
        _no_cycle(db, "tdr_org_units", current, data["parent_id"],
                  "parent_id: Birim kendisinin veya alt biriminin altına bağlanamaz")


def unique_name(table, label):
    """FRM-AN-05 (K-064): ad Türkçe harf katlamalı tekildir ('Bulut Hizmeti' = 'BULUT HİZMETİ'); içe aktarım adı
    doğal anahtar kabul ettiği için çift ad eşleşmeyi belirsizleştirir. Var olan çift adlar değiştirilmeden kalır."""
    def rule(db, data, current, principal):
        if "name" not in data:
            return
        name = " ".join(str(data.get("name") or "").split())
        if not name:
            raise crud.Invalid(f"name: {label} adı boş olamaz")
        data["name"] = name
        if current is not None and fold(name) == fold(current.get("name")):
            return
        db.lock("name:" + table)
        dup = one(db, f"SELECT code, active FROM {table} WHERE tdr_fold(name)=? AND id<>?",
                  (fold(name), current["id"] if current else 0))
        if dup:
            raise crud.Invalid(f"name: Bu adla kayıtlı {label} var ({dup['code']}"
                               + ("); aynı kaydı kullanın" if dup["active"] else
                                  ", pasif); yeni kayıt açmak yerine o kaydı yeniden etkinleştirin"))
    return rule


ORG_UNITS.before_save = _org_unit_rules
SUPPLIER_TYPES.before_save = unique_name("tdr_supplier_types", "tedarikçi tipi")
CATALOG_ITEMS.before_save = unique_name("tdr_catalog_items", "ürün / hizmet")

# K-044: firma ana kaydı. Tablo ve uç nokta adı (suppliers) tarihsel olarak korunur; kayıt bir firmadır ve firmayla
# birden çok ilişki kurulur (firms.py). Durum, kritiklik ve segment firmanın tedarikçi ilişkisini anlatır. Yeni
# firmalar FRM- koduyla açılır; geçişten önce açılmış TED- kodları dış sistemlerde kullanıldığı için değişmez.
SUPPLIERS = Resource("suppliers", "Firmalar", {
    "code": "TEXT NOT NULL UNIQUE", "name": "TEXT NOT NULL", "tax_id": "TEXT UNIQUE", "country": "TEXT",
    "city": "TEXT", "website": "TEXT", "status": "TEXT NOT NULL DEFAULT 'active'",
    "tier": "TEXT NOT NULL DEFAULT 'standard'", "segment": "TEXT", "owner": "TEXT", "description": "TEXT",
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP", "relation_kinds": "TEXT",
    # K-064: yaşam döngüsü gerekçesi (FRM-AN-18), kritiklik dayanağı (FRM-AN-20), birleştirme (FRM-AN-14)
    "status_reason": "TEXT", "status_changed_at": "TIMESTAMP", "status_changed_by": "TEXT",
    "tier_basis": "TEXT", "tier_score": "INTEGER", "tier_reason": "TEXT", "tier_assessed_at": "TIMESTAMP",
    "tier_assessed_by": "TEXT", "merged_into_id": fk("suppliers", False)},
    module=M, search=("code", "name", "tax_id"), machine="r", code_prefix="FRM",
    readonly=("status_changed_at", "status_changed_by", "tier_basis", "tier_score", "tier_reason", "tier_assessed_at",
              "tier_assessed_by", "merged_into_id"),
    enums={"status": ("prospect", "active", "suspended", "offboarding", "terminated"),
           "tier": ("critical", "important", "standard"),
           "segment": ("strategic", "leverage", "bottleneck", "routine")},
    filters={"type_id": "id IN (SELECT supplier_id FROM tdr_supplier_type_map WHERE type_id=?)",
             "relation": "id IN (SELECT supplier_id FROM tdr_firm_relations WHERE relation=? AND status<>'ended')"})

Resource("supplier_type_map", "Tedarikçi-Tip Eşlemesi", {
    "supplier_id": fk("suppliers", cascade=True), "type_id": fk("supplier_types", cascade=True)},
    module=M, unique=(("supplier_id", "type_id"),), api=(), search=())

CONTACTS = Resource("supplier_contacts", "Tedarikçi İlgili Kişileri", {
    "supplier_id": fk("suppliers"), "name": "TEXT NOT NULL", "role": "TEXT", "email": "TEXT", "phone": "TEXT",
    "is_primary": "INTEGER NOT NULL DEFAULT 0"}, module=M, search=("name", "email"))

SOURCE_SYSTEMS = ("sap", "crm", "outsourcing", "servicenow", "manual")
SOURCE_REFS = Resource("source_refs", "Kaynak Sistem Eşlemeleri", {
    "supplier_id": fk("suppliers"), "source_system": "TEXT NOT NULL", "external_id": "TEXT NOT NULL",
    "external_name": "TEXT", "last_seen_at": "TIMESTAMP"},
    module=M, unique=(("source_system", "external_id"),), search=("external_id", "external_name"), machine="r",
    enums={"source_system": SOURCE_SYSTEMS})

ENGAGEMENTS = Resource("engagements", "Angajmanlar", {
    "code": "TEXT NOT NULL UNIQUE", "supplier_id": fk("suppliers"), "catalog_item_id": fk("catalog_items"),
    "org_unit_id": fk("org_units"), "beneficiary": "TEXT NOT NULL DEFAULT 'internal'", "customer_name": "TEXT",
    "customer_company_id": fk("companies", False), "process_id": fk("processes", False),
    "business_owner": "TEXT", "criticality": "TEXT NOT NULL DEFAULT 'medium'",
    "status": "TEXT NOT NULL DEFAULT 'active'", "start_date": "DATE", "end_date": "DATE", "description": "TEXT",
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP",
    # FRM-AN-27 (K-050): iş sahibinin dönemsel gözden geçirmesi; sıklık engagement.review_months politikasından
    "review_date": "DATE", "last_reviewed_at": "TIMESTAMP", "last_reviewed_by": "TEXT"},
    module=M, write="write", search=("code", "description", "customer_name"), machine="r", code_prefix="ANG",
    readonly=("last_reviewed_at", "last_reviewed_by"),
    enums={"beneficiary": ("internal", "customer"), "criticality": ("critical", "high", "medium", "low"),
           "status": ("planned", "active", "ending", "ended")})

Resource("engagement_users", "Angajmanı Kullanan Birimler", {
    "engagement_id": fk("engagements", cascade=True), "org_unit_id": fk("org_units", cascade=True)},
    module=M, unique=(("engagement_id", "org_unit_id"),), api=(), search=())

Resource("responsibilities", "Sorumluluklar", {
    "supplier_id": fk("suppliers", False), "engagement_id": fk("engagements", False), "role": "TEXT NOT NULL",
    "raci": "TEXT NOT NULL DEFAULT 'R'", "person": "TEXT NOT NULL", "org_unit_id": fk("org_units", False)},
    module=M, write="write", search=("person",),
    enums={"role": ("relationship_owner", "contract_owner", "service_owner", "technical_owner", "security",
                    "finance", "legal", "other"), "raci": ("R", "A", "C", "I")})

CONTRACTS = Resource("contracts", "Sözleşme Referansları", {
    "code": "TEXT NOT NULL UNIQUE", "supplier_id": fk("suppliers"), "engagement_id": fk("engagements", False),
    "title": "TEXT NOT NULL", "source_system": "TEXT", "external_id": "TEXT", "start_date": "DATE",
    "end_date": "DATE", "notice_days": "INTEGER", "status": "TEXT NOT NULL DEFAULT 'active'"},
    module=M, search=("code", "title"), machine="r", code_prefix="SOZ",
    enums={"status": ("draft", "active", "expiring", "expired", "terminated"),
           "source_system": SOURCE_SYSTEMS})     # FRM-AN-34: eşlemeyle aynı seçim listesi


def active_master(db, data, current, checks):
    """FRM-AN-03 (K-064): yeni bağda (yeni kayıt veya değişen alan) pasif ana veri seçilemez; var olan bağ korunur.
    checks: (alan, tablo, Türkçe ad) üçlüleri."""
    for key, table, label in checks:
        value = data.get(key)
        if value and (current is None or value != current.get(key)):
            row = one(db, f"SELECT code, name, active FROM {table} WHERE id=?", (value,))
            if row and not row["active"]:
                raise crud.Invalid(f"{key}: {label} pasif ({row['code']} {row['name']}); yeni bağda yalnızca etkin kayıt "
                                   "seçilir")


def _customer_rules(db, data, current, merged):
    """FRM-AN-24 (K-064): müşteriye sunulan hizmette müşteri, Müşteri türündeki şirket kaydıdır; müşteri adı şirketten
    gelir. Şirket seçilmezse ad Müşteri türündeki tek şirketle eşleşirse bağlanır. Şirket zorunluluğu
    `engagement.customer_company_required` parametresindedir (kapalıysa yalnızca müşteri adı istenir)."""
    keys = {"beneficiary", "customer_company_id", "customer_name"}
    if merged.get("beneficiary") != "customer" or (current is not None and not keys & set(data)):
        return
    company_id = merged.get("customer_company_id")
    if company_id:
        company = one(db, "SELECT code, name, kind, active FROM tdr_companies WHERE id=?", (company_id,))
        if company and company["kind"] != "customer":
            raise crud.Invalid("customer_company_id: Müşteri şirket olarak yalnızca Müşteri türündeki şirket seçilir "
                               f"({company['code']} kendi şirketimiz)")
        if company and not company["active"] and (current is None or company_id != current.get("customer_company_id")):
            raise crud.Invalid(f"customer_company_id: Müşteri şirket pasif ({company['code']}); etkin bir şirket seçin")
        if company and merged.get("customer_name") != company["name"]:
            data["customer_name"] = merged["customer_name"] = company["name"]
        return
    name = " ".join(str(merged.get("customer_name") or "").split())
    found = rows(db, "SELECT id, name FROM tdr_companies WHERE kind='customer' AND active=1 AND tdr_fold(name)=?",
                 (fold(name),)) if name else []
    if len(found) == 1:
        data["customer_company_id"], data["customer_name"] = found[0]["id"], found[0]["name"]
        return
    if policy(db, "engagement.customer_company_required", True) is not False:
        raise crud.Invalid("customer_company_id: Müşteriye sunulan hizmette Müşteri şirket seçilmelidir (Şirketler "
                           "ekranındaki Müşteri türündeki kayıt; yoksa önce şirketi açın). Müşteri adı şirketten "
                           "doldurulur (engagement.customer_company_required)")
    if not name:
        raise crud.Invalid("customer_name: Müşteriye sunulan hizmette Müşteri adı veya Müşteri şirket zorunludur")


def _engagement_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    _customer_rules(db, data, current, merged)
    active_master(db, data, current, (("org_unit_id", "tdr_org_units", "Birim"),
                                      ("catalog_item_id", "tdr_catalog_items", "Ürün / hizmet"),
                                      ("process_id", "tdr_processes", "Süreç")))
    if data.get("status") == "ended" and not merged.get("end_date"):         # FRM-AN-23: sona erdiği gün
        data["end_date"] = merged["end_date"] = date.today().isoformat()
    if merged.get("start_date") and merged.get("end_date") and str(merged["end_date"]) < str(merged["start_date"]):
        raise crud.Invalid("end_date: Bitiş tarihi başlangıç tarihinden önce olamaz")
    if not merged.get("review_date") and (merged.get("status") or "active") in REVIEWABLE:     # varsayılan: active
        data["review_date"] = next_engagement_review(db, merged.get("criticality"))
    supplier_id = data.get("supplier_id")
    if supplier_id and (current is None or supplier_id != current.get("supplier_id")):
        firm = one(db, "SELECT status FROM tdr_suppliers WHERE id=?", (supplier_id,))
        allowed = policy(db, "engagement.supplier_statuses", list(ENGAGEMENT_SUPPLIER_STATUSES)) or []
        if firm and firm["status"] not in allowed:       # FRM-AN-25: sona ermiş tedarikçiye yeni angajman açılmaz
            from ..labels import choice
            raise crud.Invalid(f"supplier_id: Firmanın tedarikçi durumu «{choice('suppliers', 'status', firm['status'])}»; "
                               "yeni angajman yalnızca " + ", ".join(choice("suppliers", "status", v) for v in allowed)
                               + " durumundaki tedarikçiye açılır (engagement.supplier_statuses)")


def _responsibility_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    if (merged.get("supplier_id") is None) == (merged.get("engagement_id") is None):
        raise crud.Invalid("Sorumluluk ya tedarikçiye ya da angajmana bağlanır (yalnızca biri)")


ENGAGEMENTS.before_save = _engagement_rules
ENGAGEMENT_SUPPLIER_STATUSES = ("prospect", "active", "suspended")
REVIEWABLE = ("planned", "active", "ending")
REVIEW_MONTHS = {"critical": 6, "high": 12, "medium": 12, "low": 24}


def add_months(day, months):
    y, m = day.year + (day.month - 1 + months) // 12, (day.month - 1 + months) % 12 + 1
    return date(y, m, min(day.day, 28))


def next_engagement_review(db, criticality, start=None):
    """Angajmanın sonraki gözden geçirme tarihi: kritikliğe göre engagement.review_months politikası (ay)."""
    months = {**REVIEW_MONTHS, **(policy(db, "engagement.review_months", {}) or {})}
    return add_months(start or date.today(), int(months.get(criticality or "medium", 12))).isoformat()


def review_engagement(c):
    """İş sahibi (veya Tedarikçi Yöneticisi) angajmanı gözden geçirdiğini kaydeder: hizmet hâlâ gerekli mi, sahip,
    kritiklik ve bitiş tarihi doğru mu (FRM-AN-27). Sonraki tarih politikaya göre ileri alınır; not denetim izine yazılır."""
    authz.require_human(c.principal)
    authz.require(c.principal, "write")
    record = crud.get(c.db, ENGAGEMENTS, c.params["id"])
    owner = people.is_me(c.principal, record["business_owner"])
    if not owner:
        authz.require(c.principal, "manage")
        crud.check_scope(c.db, ENGAGEMENTS, c.principal, record)
    if record["status"] not in REVIEWABLE:
        raise crud.Invalid("Sona ermiş angajman gözden geçirilmez")
    note = str((c.body or {}).get("note") or "").strip()[:2000]
    if not owner and not note:
        raise crud.Invalid("İş sahibi adına kaydedilen gözden geçirmede açıklama zorunludur")
    nxt = next_engagement_review(c.db, record["criticality"])
    c.db.execute("UPDATE tdr_engagements SET review_date=?, last_reviewed_at=?, last_reviewed_by=?, updated_at=? "
                 "WHERE id=?", (nxt, utcnow(), c.principal.username, utcnow(), record["id"]))
    audit.log(c.db, c.principal, "REVIEW", ENGAGEMENTS.name, record["id"],
              {"önceki": {"review_date": record["review_date"]}, "yeni": {"review_date": nxt}},
              description=note or "Angajman gözden geçirildi")
    return crud.get(c.db, ENGAGEMENTS, record["id"])


def people_directory(c):
    """Kişi alanlarının görünen adları ve seçici (K-050): kullanıcı adı, görünen ad, etkin mi. Parola, rol bilgisi yok."""
    authz.require(c.principal, "read")
    return people.directory(c.db)


# ---- birim kapsamı: Birim Kullanıcısı yalnızca kendi biriminin angajmanına ve ona bağlı kayıtlara yazar.
# Angajmanın sahibi satın alan birimdir (org_unit_id). Angajmana bağlı olmayan tedarikçi düzeyindeki kayıt
# (olay, risk, değerlendirme), kullanıcının biriminin o tedarikçiyle angajmanı varsa yazılabilir.

def engagement_units(db, engagement_id):
    row = one(db, "SELECT org_unit_id FROM tdr_engagements WHERE id=?", (engagement_id,))
    return {row["org_unit_id"]} if row else set()


def supplier_units(db, supplier_id):
    return {r["org_unit_id"] for r in rows(db, "SELECT DISTINCT org_unit_id FROM tdr_engagements "
                                               "WHERE supplier_id=?", (supplier_id,))}


def engagement_or_supplier(db, record):
    if record.get("engagement_id"):
        return engagement_units(db, record["engagement_id"])
    return supplier_units(db, record.get("supplier_id"))


def via(resource_name, key):
    """Üst kayıt üzerinden kapsam: ör. SLA ölçümü -> SLA tanımı -> angajman."""
    def scope(db, record):
        parent = RESOURCES[resource_name]
        row = one(db, f"SELECT * FROM {parent.table} WHERE id=?", (record.get(key),))
        return parent.scope(db, row) if row else set()
    return scope


def _company_core_rules(db, data, current, principal):
    """Varsayılan şirket parametresindeki şirket pasifleştirilemez, müşteri türüne çevrilemez, kodu değişmez (FRM-AN-06)."""
    if current is None:
        return
    merged = {**current, **data}
    code = policy(db, "core.default_company")
    if code and current["code"] == code and (not merged.get("active") or merged.get("kind") != "own"
                                             or merged.get("code") != code):
        raise crud.Invalid("active: Bu şirket varsayılan şirket parametresinde (core.default_company); önce Politika "
                           "Parametreleri'nden başka bir kendi şirketimizi seçin")


def _default_company_rule(db, value):
    """core.default_company boş (tek etkin kendi şirketimiz kullanılır) ya da etkin bir kendi şirketimizin kodu."""
    if value in (None, ""):
        return
    if not isinstance(value, str) or not one(
            db, "SELECT id FROM tdr_companies WHERE code=? AND kind='own' AND active=1", (value,)):
        raise crud.Invalid("Değer etkin bir kendi şirketimiz kaydının kodu olmalı (Şirketler ekranındaki kod, ör. "
                           "SRK-0001); boş bırakılırsa tek etkin kendi şirketimiz kullanılır")


def _supplier_statuses_rule(value):
    statuses = RESOURCES["suppliers"].enums["status"]
    if not isinstance(value, list) or not value or any(v not in statuses for v in value):
        raise crud.Invalid("Değer tedarikçi durumları listesi olmalı (ör. [\"prospect\", \"active\", \"suspended\"]); "
                           "geçerli durumlar: " + ", ".join(statuses))


COMPANIES.before_save = _company_core_rules
POLICY_DB_RULES["core.default_company"] = _default_company_rule
POLICY_DB_RULES["auth.local_mfa"] = mfa.policy_db_rule      # K-073: required için sır saklama anahtarı gerekir
POLICY_RULES["engagement.supplier_statuses"] = _supplier_statuses_rule
ENGAGEMENTS.scope = lambda db, record: {record.get("org_unit_id")}
firms.attach()
RESOURCES["responsibilities"].before_save = _responsibility_rules
RESOURCES["responsibilities"].scope = engagement_or_supplier


# ---- sözleşme, ilgili kişi ve kaynak sistem eşlemesi kuralları (K-064)

def _contract_rules(db, data, current, principal):
    """FRM-AN-30: bitiş başlangıçtan önce olamaz; seçilen angajman sözleşmenin firmasına ait olmalı. İhbar süresi
    negatif olamaz (FRM-AN-31: uyarı tarihi bitiş − ihbar süresinden hesaplanır)."""
    merged = {**(current or {}), **data}
    if merged.get("start_date") and merged.get("end_date") and str(merged["end_date"]) < str(merged["start_date"]):
        raise crud.Invalid("end_date: Bitiş tarihi başlangıç tarihinden önce olamaz")
    if data.get("notice_days") is not None and not 0 <= data["notice_days"] <= 3650:
        raise crud.Invalid("notice_days: Fesih ihbar süresi 0–3650 gün olmalı")
    if merged.get("engagement_id") and (current is None or {"engagement_id", "supplier_id"} & set(data)):
        engagement = one(db, "SELECT code, supplier_id FROM tdr_engagements WHERE id=?", (merged["engagement_id"],))
        if engagement and engagement["supplier_id"] != merged.get("supplier_id"):
            raise crud.Invalid(f"engagement_id: Seçilen angajman ({engagement['code']}) başka bir firmaya ait; sözleşme "
                               "yalnızca aynı firmanın angajmanına bağlanır")


EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s.]{2,}")


def _contact_rules(db, data, current, principal):
    """FRM-AN-34: e-posta biçimi denetlenir; birincil kişi firma başına tektir (yenisi seçilince öncekinin işareti
    kalkar, `_contact_saved`)."""
    if data.get("email"):
        data["email"] = str(data["email"]).strip()
        if not EMAIL.fullmatch(data["email"]):
            raise crud.Invalid("email: E-posta adresi geçerli biçimde olmalı (ör. ad.soyad@firma.com.tr)")


def _contact_saved(db, record_id, data, current, principal):
    merged = {**(current or {}), **data}
    if not data.get("is_primary"):
        return
    for other in rows(db, "SELECT id FROM tdr_supplier_contacts WHERE supplier_id=? AND is_primary=1 AND id<>?",
                      (merged["supplier_id"], record_id)):
        db.execute("UPDATE tdr_supplier_contacts SET is_primary=0 WHERE id=?", (other["id"],))
        if principal is not None:
            audit.log(db, principal, "UPDATE", CONTACTS.name, other["id"],
                      {"is_primary": 0, "reason": "firmada başka kişi birincil seçildi"})


def _source_ref_rules(db, data, current, principal):
    """FRM-AN-35: eşlemenin firması düzenleme formundan değişmez; gerekçeli ve denetim izli Taşı işlemi kullanılır.
    Harici kimlik boşluklardan arındırılır."""
    if current is not None and "supplier_id" in data and data["supplier_id"] != current["supplier_id"]:
        raise crud.Invalid("supplier_id: Eşleme başka firmaya Taşı işlemiyle aktarılır (gerekçe ve denetim izi)")
    if data.get("external_id") is not None:
        data["external_id"] = str(data["external_id"]).strip()
        if not data["external_id"]:
            raise crud.Invalid("external_id: Harici kimlik boş olamaz")


CONTRACTS.before_save = _contract_rules
CONTACTS.before_save = _contact_rules
CONTACTS.after_insert = lambda db, record_id, data, principal: _contact_saved(db, record_id, data, None, principal)
CONTACTS.after_update = _contact_saved
SOURCE_REFS.before_save = _source_ref_rules
for _res in (CONTRACTS, CONTACTS, SOURCE_REFS):
    firms.open_firm_rule(_res)
CONTRACT_WARNING_DAYS = 90
CONTRACT_OPEN = ("active", "expiring")


def contract_dates(contract, warning_days):
    """FRM-AN-31 (K-064): ihbar son günü = bitiş − ihbar süresi; uyarı başlangıcı = ihbar son günü − uyarı ufku
    (`contract.warning_days`). Bitişi olmayan sözleşmede None."""
    if not contract.get("end_date"):
        return None, None
    end = date.fromisoformat(str(contract["end_date"])[:10])
    deadline = end - timedelta(days=int(contract.get("notice_days") or 0))
    return deadline, deadline - timedelta(days=int(warning_days))


def contract_state(contract, warning_days, today=None):
    """Tarihe göre olması gereken durum: 'expired' (bitiş geçti), 'expiring' (uyarı penceresinde) veya None."""
    today = today or date.today()
    deadline, warn_from = contract_dates(contract, warning_days)
    if deadline is None:
        return None
    if date.fromisoformat(str(contract["end_date"])[:10]) < today:
        return "expired"
    return "expiring" if today >= warn_from else None


def contract_warning_days(db):
    value = policy(db, "contract.warning_days", CONTRACT_WARNING_DAYS)
    return value if type(value) is int and value > 0 else CONTRACT_WARNING_DAYS


def contracts_due(db, supplier_id=None):
    """Uyarı penceresindeki veya bitişi geçmiş, kapanmamış (Aktif / Süresi doluyor) sözleşmeler; ihbar son günü ve
    uyarı başlangıcıyla. Pano, takvim, İşlerim, Firma 360, otomatik kontrol ve günlük iş aynı hesabı kullanır."""
    days = contract_warning_days(db)
    sql = ("SELECT k.*, s.name AS supplier_name, s.owner AS firm_owner, e.business_owner FROM tdr_contracts k "
           "JOIN tdr_suppliers s ON s.id=k.supplier_id LEFT JOIN tdr_engagements e ON e.id=k.engagement_id "
           "WHERE k.status IN ('active','expiring') AND k.end_date IS NOT NULL")
    out = []
    for k in rows(db, sql + (" AND k.supplier_id=?" if supplier_id else "") + " ORDER BY k.end_date",
                  (supplier_id,) if supplier_id else ()):
        state = contract_state(k, days)
        if state:
            deadline, warn_from = contract_dates(k, days)
            out.append({**k, "due_state": state, "notice_deadline": deadline.isoformat(),
                        "warn_from": warn_from.isoformat()})
    return out


def contract_owners(db, contract):
    """Sözleşmenin sorumluları: sözleşme sorumlusu (RACI, angajmanda veya firmada), angajmanın iş sahibi ve firmanın
    ilişki sahibi."""
    found = {r["person"] for r in rows(db, """SELECT person FROM tdr_responsibilities WHERE role='contract_owner' AND
        ((engagement_id IS NOT NULL AND engagement_id=?) OR (supplier_id=? AND engagement_id IS NULL))""",
                                       (contract.get("engagement_id") or 0, contract["supplier_id"]))}
    found |= {contract.get("business_owner"), contract.get("firm_owner")}
    return sorted(p for p in found if p)


def _ids(body, key):
    ids = body[key]
    if not isinstance(ids, list) or any(type(i) is not int for i in ids):
        raise crud.Invalid(f"{key} tamsayı listesi olmalı")
    return ids


def supplier_context(c):
    """Firma 360: tek istekte ilişkiler, bağlı şirketler, tipler, angajmanlar, kişiler, kaynak sistem kimlikleri,
    sorumluluklar ve sözleşmeler."""
    authz.check(c.principal, SUPPLIERS, "read")
    sid = c.params["id"]
    result = crud.get(c.db, SUPPLIERS, sid)
    result["types"] = rows(c.db, "SELECT t.* FROM tdr_supplier_types t JOIN tdr_supplier_type_map m "
                                 "ON m.type_id=t.id WHERE m.supplier_id=? ORDER BY t.name", (sid,))
    parts = {   # her alt liste kendi kaynağının okuma iznine tabidir (ör. MCP anahtarı ilgili kişileri göremez)
        "engagements": ("engagements", """SELECT e.*, i.name AS item_name, i.kind AS item_kind, u.name AS unit_name
            FROM tdr_engagements e JOIN tdr_catalog_items i ON i.id=e.catalog_item_id
            JOIN tdr_org_units u ON u.id=e.org_unit_id WHERE e.supplier_id=? ORDER BY e.id DESC""", (sid,)),
        "contacts": ("supplier_contacts", "SELECT * FROM tdr_supplier_contacts WHERE supplier_id=?", (sid,)),
        "source_refs": ("source_refs", "SELECT * FROM tdr_source_refs WHERE supplier_id=?", (sid,)),
        "responsibilities": ("responsibilities", """SELECT * FROM tdr_responsibilities WHERE supplier_id=?
            OR engagement_id IN (SELECT id FROM tdr_engagements WHERE supplier_id=?)""", (sid, sid)),
        "contracts": ("contracts", "SELECT * FROM tdr_contracts WHERE supplier_id=? ORDER BY end_date", (sid,))}
    for key, (name, sql, args) in parts.items():
        result[key] = rows(c.db, sql, args) if _may_read(c.principal, name) else []
    result["relations"], result["companies"] = firms.firm_context(c.db, sid)
    if not _may_read(c.principal, "firm_relations"):
        result["relations"] = []
    if not _may_read(c.principal, "companies"):
        result["companies"] = []
    days = contract_warning_days(c.db)
    for k in result["contracts"]:               # FRM-AN-29/31: tarihe göre olması gereken durum ve ihbar son günü
        deadline, warn_from = contract_dates(k, days)
        k["due_state"] = contract_state(k, days) if k["status"] in CONTRACT_OPEN else None
        k["notice_deadline"] = deadline.isoformat() if deadline else None
    result.update(firm_ops.context_extras(c.db, result, c.principal))
    return result


def _may_read(principal, name):
    try:
        authz.check(principal, RESOURCES[name], "read")
    except crud.Forbidden:
        return False
    return True


def _replace_map(c, res, table, parent_col, child_col, key, child_table, child_label):
    """Eşleme listesini yenisiyle değiştirir. FRM-AN-03: yeni eklenen öğe pasif olamaz (var olan bağ korunur).
    FRM-AN-26: denetim izinde önceki ve yeni liste ile eklenen/çıkarılanlar birlikte tutulur."""
    authz.check(c.principal, res, "write")
    parent = c.params["id"]
    record = crud.get(c.db, res, parent)
    crud.check_scope(c.db, res, c.principal, record)
    if res is SUPPLIERS:
        firms.require_open_firm(c.db, record["id"], "id")
    ids = list(dict.fromkeys(_ids(c.body, key)))
    before = [r[child_col] for r in rows(c.db, f"SELECT {child_col} FROM {table} WHERE {parent_col}=? ORDER BY {child_col}",
                                         (parent,))]
    added, removed = [i for i in ids if i not in before], [i for i in before if i not in ids]
    if added:
        marks = ",".join("?" * len(added))
        found = rows(c.db, f"SELECT id, code, name, active FROM {child_table} WHERE id IN ({marks})", tuple(added))
        if len(found) != len(added):
            raise crud.Invalid(f"{key}: listede bulunmayan {child_label} var")
        inactive = [f"{r['code']} {r['name']}" for r in found if not r["active"]]
        if inactive:
            raise crud.Invalid(f"{key}: Pasif {child_label} yeni bağa eklenemez: " + ", ".join(inactive))
    c.db.execute(f"DELETE FROM {table} WHERE {parent_col}=?", (parent,))
    for item in ids:
        c.db.execute(f"INSERT INTO {table} ({parent_col}, {child_col}) VALUES (?,?) ON CONFLICT DO NOTHING", (parent, item))
    audit.log(c.db, c.principal, "MAP", res.name, parent,
              {"önceki": {key: before}, "yeni": {key: ids}, "eklenen": added, "çıkarılan": removed})
    return {"id": parent, key: ids}


USAGE_COLUMNS = (("item_code", "Ürün / hizmet kodu"), ("item_name", "Ürün / hizmet"), ("kind", "Tür"),
                 ("supplier_code", "Firma kodu"), ("supplier_name", "Tedarikçi"), ("tier", "Kritiklik seviyesi"),
                 ("engagement_code", "Angajman"), ("buyer_unit", "Satın alan birim"), ("user_units", "Kullanan birimler"),
                 ("beneficiary", "Faydalanan"), ("customer_name", "Müşteri adı"), ("criticality", "Kritiklik"),
                 ("business_owner", "İş sahibi"), ("status", "Durum"), ("start_date", "Başlangıç"), ("end_date", "Bitiş"))


def usage_report(c):
    """Hangi ürün/hizmeti kimden alıyoruz, hangi birim alıyor, hangi birimler kullanıyor, kime sunuluyor.
    FRM-AN-04 (K-064): ekran ve Excel çıktısı aynı sorgudan; `status=open` süren angajmanlar, `q` ürün/firma araması."""
    authz.check(c.principal, ENGAGEMENTS, "read")
    where, args = [], []
    if c.query.get("status") == "open":
        where.append("e.status IN ('planned','active','ending')")
    elif c.query.get("status") in ENGAGEMENTS.enums["status"]:
        where.append("e.status=?")
        args.append(c.query["status"])
    text = str(c.query.get("q") or "").strip()[:100]
    if text:
        where.append("(tdr_fold(i.name) LIKE ? OR tdr_fold(s.name) LIKE ? OR tdr_fold(u.name) LIKE ? "
                     "OR tdr_fold(COALESCE(e.customer_name, '')) LIKE ?)")
        args += [f"%{fold(text)}%"] * 4
    data = rows(c.db, f"""SELECT i.code AS item_code, i.name AS item_name, i.kind, s.code AS supplier_code,
        s.name AS supplier_name, s.tier, e.id AS engagement_id, e.code AS engagement_code, u.name AS buyer_unit,
        e.beneficiary, e.customer_name, e.criticality, e.business_owner, e.status, e.start_date, e.end_date,
        (SELECT {c.db.group_concat('x.name', '; ')} FROM tdr_engagement_users eu JOIN tdr_org_units x ON x.id=eu.org_unit_id
          WHERE eu.engagement_id=e.id) AS user_units
        FROM tdr_engagements e JOIN tdr_catalog_items i ON i.id=e.catalog_item_id
        JOIN tdr_suppliers s ON s.id=e.supplier_id JOIN tdr_org_units u ON u.id=e.org_unit_id
        {'WHERE ' + ' AND '.join(where) if where else ''} ORDER BY i.name, s.name, e.code""", tuple(args))
    if c.query.get("format") != "xlsx":
        return data
    authz.require_human(c.principal)
    from collections import OrderedDict
    from ..labels import choice
    from .transfer import _xlsx_reply
    enum_of = {"kind": "catalog_items", "tier": "suppliers", "beneficiary": "engagements", "criticality": "engagements",
               "status": "engagements"}
    names = {p["username"]: p["display_name"] for p in people.directory(c.db)}
    table = [[label for _, label in USAGE_COLUMNS]]
    for r in data:
        table.append([choice(enum_of[k], k, r[k]) if k in enum_of and r[k] else
                      names.get(r[k], r[k]) if k == "business_owner" else r[k] for k, _ in USAGE_COLUMNS])
    audit.log(c.db, c.principal, "EXPORT", "usage_report", None,
              {"rows": len(data), "status": c.query.get("status"), "q": text or None})
    return _xlsx_reply(OrderedDict([("Ürün-hizmet kullanımı", table)]), "urun-hizmet-kullanimi.xlsx")


# ------------------------------------------------------------------ yol haritası (K-028)
# Sürümle gelen maddeler tedarik/data/roadmap.json dosyasından her açılışta eşitlenir ve yalnızca hedef ve kurum notu
# değiştirilebilir; kurum kendi maddelerini ekleyip yönetir. Faz başlıkları ve hedefleri dosyadan okunur.
ROADMAP_FILE = Path(__file__).resolve().parent.parent / "data" / "roadmap.json"
ROADMAP_MODULES = ("datagov", "platform", "integrations", "compliance", "risk", "continuity", "suppliers")
ROADMAP = Resource("roadmap_items", "Yol Haritası", {
    "key": "TEXT UNIQUE", "module": "TEXT NOT NULL", "phase": "INTEGER NOT NULL DEFAULT 1", "title": "TEXT NOT NULL",
    "description": "TEXT", "status": "TEXT NOT NULL DEFAULT 'planned'", "needs": "TEXT", "decision": "TEXT",
    "completed_on": "DATE", "target": "TEXT", "note": "TEXT", "source": "TEXT NOT NULL DEFAULT 'custom'",
    "sort": "INTEGER", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, write_roles={"ADMIN"}, readonly=("key", "source", "sort"), search=("title", "description", "needs"),
    enums={"module": ROADMAP_MODULES, "status": ("planned", "in_progress", "blocked", "done", "deferred")})
RELEASE_EDITABLE = {"target", "note"}


def _roadmap_rules(db, data, current, principal):
    if principal is not None and current and current["source"] == "release" and set(data) - RELEASE_EDITABLE:
        raise crud.Invalid("Sürümle gelen maddede yalnızca hedef ve kurum notu değiştirilebilir; kendi maddenizi ekleyebilirsiniz")
    if data.get("status") == "done" and not (data.get("completed_on") or (current or {}).get("completed_on")):
        from datetime import date
        data["completed_on"] = date.today().isoformat()


ROADMAP.before_save = _roadmap_rules


def roadmap_file():
    return json.loads(ROADMAP_FILE.read_text(encoding="utf-8"))


def sync_roadmap(db):
    """Sürüm maddelerini dosyayla eşitler: yeni anahtar eklenir, var olanın sürüm alanları güncellenir (hedef ve kurum
    notu korunur). Dosyadan çıkarılan madde silinmez (kayıt silinmez ilkesi); kullanım dışı bırakılır."""
    data = roadmap_file()
    keys = set()
    for order, item in enumerate(data["items"]):
        keys.add(item["key"])
        values = {"module": item["module"], "phase": item["phase"], "title": item["title"],
                  "description": item.get("description"), "status": item["status"], "needs": item.get("needs"),
                  "decision": item.get("decision"), "completed_on": item.get("completed_on"), "sort": order}
        current = one(db, "SELECT * FROM tdr_roadmap_items WHERE key=?", (item["key"],))
        if current is None:
            crud.insert(db, ROADMAP, {**values, "key": item["key"], "source": "release"})
        elif any(str(current[k] if current[k] is not None else "") != str(v if v is not None else "") for k, v in values.items()):
            db.execute("UPDATE tdr_roadmap_items SET " + ", ".join(f"{k}=?" for k in values) + ", updated_at=? WHERE id=?",
                       (*values.values(), utcnow(), current["id"]))
    for r in rows(db, "SELECT id, key FROM tdr_roadmap_items WHERE source='release' AND status<>'deferred'"):
        if r["key"] not in keys:
            db.execute("UPDATE tdr_roadmap_items SET status='deferred', updated_at=? WHERE id=?", (utcnow(), r["id"]))


def roadmap(c):
    """Modüller, fazlar (başlık, hedef, ilerleme) ve maddeler; kurumdan beklenenler ayrıca listelenir."""
    authz.check(c.principal, ROADMAP, "read")
    data = roadmap_file()
    items = rows(c.db, "SELECT * FROM tdr_roadmap_items ORDER BY module, phase, COALESCE(sort, 100000), id")
    phases = {(p["module"], p["phase"]): {**p, "items": []} for p in data["phases"]}
    for it in items:
        phase = phases.setdefault((it["module"], it["phase"]), {"module": it["module"], "phase": it["phase"],
                                                                "title": f"Faz {it['phase']}", "goal": "", "items": []})
        phase["items"].append(it)
    for p in phases.values():
        states = [i["status"] for i in p["items"] if i["status"] != "deferred"]
        p["total"], p["done"] = len(states), states.count("done")
        p["status"] = ("done" if states and all(s == "done" for s in states) else
                       "in_progress" if any(s in ("done", "in_progress") for s in states) else
                       "blocked" if states and all(s == "blocked" for s in states) else "planned")
    labels = {m["key"]: m["label"] for m in data["modules"]}
    modules = []
    for key in ROADMAP_MODULES:
        own = [i for i in items if i["module"] == key and i["status"] != "deferred"]
        modules.append({"key": key, "label": labels.get(key, key), "total": len(own),
                        "done": sum(1 for i in own if i["status"] == "done")})
    needs = [i for i in items if i["needs"] and i["status"] not in ("done", "deferred")]
    return {"modules": modules, "phases": sorted(phases.values(), key=lambda p: (ROADMAP_MODULES.index(p["module"])
                                                                                 if p["module"] in ROADMAP_MODULES else 99, p["phase"])),
            "needs": needs, "can_edit": authz.can_write(c.principal, ROADMAP)}


def similar_suppliers(c):
    """FRM-AN-36 (K-060): yeni firma formunda engellemeyen benzer ad uyarısı; içe aktarımdaki benzerlik işleviyle aynı.
    Firma açma yetkisi ister (mükerrer ad hatasının gösterdiği bilgiden fazlasını vermez: kod ve ad)."""
    authz.require_human(c.principal)
    authz.check(c.principal, SUPPLIERS, "write")
    name = (c.query.get("name") or "").strip()[:200]
    exclude = int(c.query["exclude"]) if str(c.query.get("exclude") or "").isdigit() else None
    return {"items": firms.similar_firms(c.db, name, exclude)}


def engagement_users(c):
    """Angajmanı kullanan birimlerin güncel listesi (FRM-AN-03): düzenleme ekranı var olan bağları işaretli açar."""
    authz.check(c.principal, ENGAGEMENTS, "read")
    record = crud.get(c.db, ENGAGEMENTS, c.params["id"])
    ids = [r["org_unit_id"] for r in rows(c.db, "SELECT org_unit_id FROM tdr_engagement_users WHERE engagement_id=? "
                                                "ORDER BY org_unit_id", (record["id"],))]
    return {"id": record["id"], "org_unit_ids": ids}


def register(app):
    app.route("GET", API + "/roadmap", roadmap)
    app.route("GET", API + "/suppliers/similar", similar_suppliers)
    app.route("GET", API + "/suppliers/{id}/context", supplier_context)
    app.route("POST", API + "/suppliers/{id}/types", lambda c: _replace_map(
        c, SUPPLIERS, "tdr_supplier_type_map", "supplier_id", "type_id", "type_ids", "tdr_supplier_types",
        "tedarikçi tipi"))
    app.route("GET", API + "/engagements/{id}/users", engagement_users)
    app.route("POST", API + "/engagements/{id}/users", lambda c: _replace_map(
        c, ENGAGEMENTS, "tdr_engagement_users", "engagement_id", "org_unit_id", "org_unit_ids", "tdr_org_units",
        "birim"))
    app.route("GET", API + "/reports/usage", usage_report)
    app.route("POST", API + "/engagements/{id}/review", review_engagement)
    app.route("POST", API + "/processes/{id}/review", review_process)                # SDV-AN-05 (K-070)
    app.route("GET", API + "/people", people_directory)
    app.route("POST", API + "/policies/{id}/decide", decide_policy)
    integrations.register(app)
    operations.register(app)
    platform_access.register(app)
    firm_ops.register(app)


STARTER_TYPES = ("Donanım", "Yazılım ve Lisans", "Bulut Hizmeti", "Danışmanlık", "Dış Kaynak Personel",
                 "Bakım ve Destek", "Telekom", "Tesis ve Veri Merkezi")


# K-064: tedarikçi yaşam döngüsü, çıkış ve kritiklik dayanağı önerileri (Politika Parametreleri'nden değişir)
SUPPLIER_STATUSES = ("prospect", "active", "suspended", "offboarding", "terminated")
STATUS_TRANSITIONS = {"prospect": ("active", "terminated"), "active": ("suspended", "offboarding"),
                      "suspended": ("active", "offboarding"), "offboarding": ("active", "terminated"),
                      "terminated": ("prospect",)}
STATUS_REASON_DEFAULT = ("suspended", "offboarding", "terminated")
ACTIVATION_REQUIREMENTS = {"owner": "İlişki sahibi atanmış", "tier_basis": "Kritiklik dayanağı belirlenmiş",
                           "risk": "Değerlendirilmiş risk kaydı var", "contract": "Taslak veya etkin sözleşme var",
                           "dpa": "Kişisel veri işleyen firmada veri işleme sözleşmesi imzalı"}
ACTIVATION_DEFAULT = ("owner", "tier_basis")
STATUS_APPROVAL_DEFAULT = ("terminated",)
OFFBOARDING_CHECKLIST = (
    {"key": "access_revoked", "label": "Sistem, tesis ve uzaktan erişim yetkileri kapatıldı"},
    {"key": "data_returned", "label": "Kurum verisi iade edildi veya imha tutanağı alındı"},
    {"key": "assets_returned", "label": "Zimmetli varlıklar (cihaz, kart, belge) iade alındı"},
    {"key": "handover_done", "label": "Hizmet devri ve bilgi aktarımı tamamlandı"})
TIER_CRITERIA = {
    "criteria": [
        {"key": "critical_service", "label": "Kritik iş sürecini veya müşteriye sunulan hizmeti destekler", "points": 3},
        {"key": "personal_data", "label": "Kişisel veya gizli veri işler ya da saklar", "points": 2},
        {"key": "system_access", "label": "Sistemlerimize, ağımıza veya tesislerimize erişimi var", "points": 2},
        {"key": "hard_to_replace", "label": "Kısa sürede değiştirilemez (tek veya az kaynak)", "points": 2},
        {"key": "regulated", "label": "Hizmet düzenleyici yükümlülük kapsamında (BDDK, KVKK, SPK...)", "points": 2},
        {"key": "high_spend", "label": "Yıllık harcama kurum eşiğinin üzerinde", "points": 1}],
    "thresholds": {"critical": 6, "important": 3},
    "engagement_floor": {"critical": "critical", "high": "important"}}

FLAG_DAYS = {"never_logged_in": 14, "temp_password": 7, "expiring": 30}
HEALTH_THRESHOLDS = {"finding_no_action_days": 14, "core_process_audit_months": 12}
HEALTH_WEIGHTS = {"critical": 4, "high": 3, "medium": 2, "low": 1}


DEFAULT_POLICIES = (
    ("review.cadence_months", {"critical": 6, "important": 12, "standard": 24},
     "Kritiklik seviyesine göre performans değerlendirmesi sıklığı (ay)"),
    ("survey.cadence_months", {"critical": 12, "important": 12, "standard": 24},
     "Kritiklik seviyesine göre tedarikçi anketi sıklığı (ay); amacı ne olursa olsun gönderilmiş her anket yanıtı "
     "sayılır"),
    ("schedule.warning_days", 30, "Yaklaşan iş olarak gösterilecek gün sayısı"),
    ("core.default_company", "SRK-0001", "Şirket seçilmeden açılan kayıtların (ör. anket sinyalinden veya içe aktarımdan "
     "doğan riskler) bağlanacağı kendi şirketimizin kodu"),
    ("platform_access.review_months", 6, "Platform kullanıcılarının tümünün erişim gözden geçirme sıklığı (ay)"),
    ("platform_access.privileged_review_months", 3, "Yönetici ve Tedarikçi Yöneticisi hesaplarının erişim gözden "
     "geçirme sıklığı (ay)"),
    ("platform_access.dormant_days", 90, "Bu kadar gündür giriş yapmayan hesap \"uzun süredir giriş yok\" işaretini alır"),
    ("auth.temp_password_hours", 72, "Yöneticinin verdiği geçici parolanın geçerlilik süresi (saat); süresi dolan "
     "geçici parolayla giriş yapılamaz, Yönetici yeni parola verir"),
    ("auth.password_history", 5, "Yeni parola son bu kadar paroladan (şimdiki dahil) biri olamaz"),
    ("auth.local_mfa", "optional", "Yerel modda iki adımlı doğrulama (TOTP, K-073). off: ikinci etken yok. optional: "
     "kullanıcı sol alttaki İki adım düğmesiyle kendisi açar; açan kullanıcı girişte kod verir. required: TOTP'si "
     "olmayan her yerel kullanıcı parola adımından sonra kurulum ekranına yönlenir, kurmadan başka işlem yapamaz "
     "(önce kendi hesabınızda açın; sır saklama anahtarı gerekir). Entra modunda MFA Entra'dadır; bu parametre "
     "Entra, MCP ve toplayıcı anahtarlarını etkilemez"),
    ("people.require_user", True, "Kişi alanlarına (sahip, sorumlu, gözden geçiren...) yalnızca platform kullanıcısı "
     "yazılır; değer kullanıcı adına çevrilir. false: eşleşmeyen metin kabul edilir ve sağlık kontrolünde listelenir"),
    ("engagement.review_months", dict(REVIEW_MONTHS), "Kritikliğe göre angajmanın iş sahibi tarafından gözden "
     "geçirilme sıklığı (ay); tarih yaklaşınca İşlerim'de görünür"),
    ("process.review_months", 12, "Süreç tanımının dönemsel gözden geçirme sıklığı (ay, 1–60). Yeni süreçte ve "
     "\"Gözden geçirildi\" kaydında sonraki tarih bu kadar ay ileri alınır; tarih yaklaşınca süreç sahibinin "
     "İşlerim'inde görünür (SDV-AN-05, K-070)"),
    ("engagement.supplier_statuses", list(ENGAGEMENT_SUPPLIER_STATUSES), "Yeni angajman açılabilecek tedarikçi "
     "durumları (prospect: Aday, active: Aktif, suspended: Askıda); Sona erdi ve Çıkış sürecindeki tedarikçiye açılmaz"),
    ("jobs.max_age_hours", dict(operations.DEFAULT_MAX_AGE), "Zamanlanmış işin en geç kaç saatte bir başarıyla "
     "çalışması beklenir (iş adı → saat; 0: izlenmez). Aşılırsa sağlık kontrolünde \"periyodik iş gecikti\" görünür"),
    ("roles.auditor_second_line", False, "Denetçi ikinci hat kayıtlarını (yükümlülük envanteri, uygulama erişim gözden "
     "geçirmesi) yazabilir mi. false (önerilen): bu işleri Uyum Sorumlusu ve Yönetici yapar, iç denetim bağımsız kalır. "
     "true: iç denetimin uyum işini de yürüttüğü kurum için (K-054)"),
    ("platform_access.apply_separation", True, "Platform erişim gözden geçirmesinde \"Değiştirilsin\" kararını veren "
     "kişi o kararı uygulayamaz; başka bir Yönetici uygular (K-054). Devre dışı bırakma kararı kapsam dışıdır"),
    ("session.idle_minutes", 30, "Hareketsiz oturumun kapanacağı süre (dakika, 5–480). Kullanıcı bu süre boyunca hiç "
     "istek yapmazsa yeniden giriş yapar (K-062)"),
    ("session.max_hours", 12, "Oturumun en uzun süresi (saat, 1–12). Süre dolunca etkinlikten bağımsız olarak yeniden "
     "giriş istenir; Entra oturumu ayrıca en çok 1 saattir (K-062)"),
    ("platform_access.flag_days", dict(FLAG_DAYS), "Platform erişim işaretlerinin eşikleri (gün): never_logged_in "
     "hiç giriş yapmadı (açılıştan sonra), temp_password geçici parola değiştirilmedi (açılıştan sonra), expiring "
     "erişim sonu yaklaşıyor (erişim sonundan önce; kullanıcıya ve Yöneticilere hatırlatma da bu sürede gider)"),
    ("health.thresholds", dict(HEALTH_THRESHOLDS), "Sağlık kontrolü eşikleri: finding_no_action_days düzeltici "
     "faaliyeti olmayan açık bulgu (gün), core_process_audit_months denetlenmemiş ana süreç (ay)"),
    ("health.weights", dict(HEALTH_WEIGHTS), "Sağlık puanında madde önemine göre ağırlık (0–10; 0: o önemdeki maddeler "
     "puana katılmaz). Puan, ağırlıklı olarak boşluksuz kayıt oranıdır"),
    ("policy.dual_control", list(DUAL_CONTROL_DEFAULT), "Değeri ikinci bir Yönetici onayıyla değişen parametreler "
     "(varsayılan: mevzuat süreleri). Öneren kendi önerisini onaylayamaz; bu listenin kendisi de her zaman ikinci "
     "onayla değişir (K-062)"),
    # K-064: Bölüm 02 (firma ve tedarikçi)
    ("firm.tax_id_check", True, "Türkiye'deki firmada (ülke boş veya Türkiye) VKN 10, şahıs firmasında TCKN 11 haneli "
     "sayı olmalı. false: biçim denetlenmez (FRM-AN-12)"),
    ("company.end_relation_on_change", True, "Şirketin firma bağı veya türü değişince eski firmadaki Müşteri / Grup "
     "şirketi ilişkisi sona erdirilir (önceki dönem geçmişte kalır). false: ilişki elle sona erdirilir (FRM-AN-11)"),
    ("engagement.customer_company_required", True, "Müşteriye sunulan hizmette Müşteri türündeki şirket kaydı "
     "seçilmelidir; müşteri adı şirketten gelir. false: müşteri adı yazmak yeterlidir (FRM-AN-24)"),
    ("contract.warning_days", CONTRACT_WARNING_DAYS, "Sözleşme uyarı ufku (gün): ihbar son gününden (bitiş − fesih ihbar "
     "süresi) bu kadar gün önce sözleşme Süresi doluyor olur; sorumlulara bildirim ve İşlerim kaydı düşer (FRM-AN-31)"),
    ("contract.auto_status", True, "Günlük iş sözleşme durumunu tarihe göre günceller: Aktif → Süresi doluyor (uyarı "
     "penceresi) → Süresi doldu (bitiş geçti). false: durum elle değişir, uyarılar yine çalışır (FRM-AN-29)"),
    ("source_refs.stale_days", 365, "Bu kadar gündür kaynak sistem aktarımında görülmeyen eşleme sağlık kontrolünde "
     "listelenir (FRM-AN-39)"),
    ("supplier.status_transitions", {k: list(v) for k, v in STATUS_TRANSITIONS.items()}, "Tedarikçi durumu → "
     "geçilebilecek durumlar (prospect Aday, active Aktif, suspended Askıda, offboarding Çıkış sürecinde, terminated "
     "Sona erdi). Sona erme çıkış sürecinden geçer; sona eren tedarikçi yeniden Aday olarak başlar (FRM-AN-18)"),
    ("supplier.status_reason_statuses", list(STATUS_REASON_DEFAULT), "Bu durumlara geçişte en az 10 karakter gerekçe "
     "istenir; gerekçe firmada ve denetim izinde saklanır (FRM-AN-18)"),
    ("supplier.activation_requirements", list(ACTIVATION_DEFAULT), "Aday veya Sona erdi durumundan Aktif'e geçişin ön "
     "koşulları: owner ilişki sahibi, tier_basis kritiklik dayanağı, risk değerlendirilmiş risk kaydı, contract taslak "
     "veya etkin sözleşme, dpa kişisel veri işleyen firmada imzalı veri işleme sözleşmesi (FRM-AN-18)"),
    ("supplier.status_approval", list(STATUS_APPROVAL_DEFAULT), "Bu durumlara geçişi yalnızca Yönetici yapar (ör. "
     "terminated: tedarikçi ilişkisinin sona erdirilmesi). Boş liste: Tedarikçi Yöneticisi tüm geçişleri yapar (FRM-AN-18)"),
    ("supplier.offboarding_checklist", [dict(i) for i in OFFBOARDING_CHECKLIST], "Çıkış sürecinde işaretlenecek "
     "maddeler (anahtar, ad). Açık angajman, sözleşme, SLA, risk ve kişisel veri işleme bağları ayrıca kendiliğinden "
     "listelenir (FRM-AN-19)"),
    ("supplier.offboarding_block", False, "true: kontrol listesi tamamlanmadan veya açık angajman / sözleşme varken "
     "tedarikçi Sona erdi durumuna geçirilemez. false (varsayılan): açık maddeler uyarı olarak gösterilir (FRM-AN-19)"),
    ("supplier.tier_criteria", json.loads(json.dumps(TIER_CRITERIA)), "Kritiklik seviyesi ölçütleri (anahtar, ad, puan), "
     "seviye eşikleri (critical, important: en az puan) ve angajman kritikliğinin gerektirdiği en düşük seviye "
     "(engagement_floor). Önerilen seviyeden farklı seçimde gerekçe istenir (FRM-AN-20)"),
)


# ------------------------------------------------------------------ parametre doğrulayıcıları (PLT-AN-20, K-062)

def int_rule(lo, hi, label):
    def check(value):
        if type(value) is not int or not lo <= value <= hi:
            raise crud.Invalid(f"{label} {lo}–{hi} arasında tamsayı olmalı")
    return check


def number_rule(lo, hi, label):
    def check(value):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not lo <= value <= hi:
            raise crud.Invalid(f"{label} {lo}–{hi} arasında sayı olmalı")
    return check


def bool_rule(label="Değer"):
    return lambda value: _bool_rule(value, label)


# PLT-AN-10 (K-075): okuma kurum geneli açıktır; yazma birim kapsamı isteğe bağlı olarak birim hiyerarşisini izler
DEFAULT_POLICIES += (
    (crud.UNIT_SCOPE_POLICY, False, "true: Birim Kullanıcısı kendi birimlerinin bütün alt birimlerinin (Birimler "
     "ekranındaki Üst birim zinciri) kayıtlarını da değiştirebilir. false (varsayılan): yalnızca atanmış birimlerinin "
     "kayıtlarını değiştirir. Okuma her iki durumda kurum geneli açıktır (PLT-AN-10, K-075)"),
)
POLICY_RULES[crud.UNIT_SCOPE_POLICY] = bool_rule()


def choice_rule(options, label):
    def check(value):
        if value not in options:
            raise crud.Invalid(f"{label} şunlardan biri olmalı: {', '.join(options)}")
    return check


def subset_rule(options, label, allow_empty=True):
    def check(value):
        if not isinstance(value, list) or len(set(map(str, value))) != len(value) \
                or any(v not in options for v in value) or (not allow_empty and not value):
            raise crud.Invalid(f"{label} şu değerlerden oluşan liste olmalı (her biri en çok bir kez"
                               f"{'' if allow_empty else ', en az bir değer'}): {', '.join(options)}")
    return check


def keyed_ints_rule(keys, lo, hi, label, ascending=False):
    """Anahtarları sabit, değerleri tamsayı sözlük (ör. kritiklik → saat). ascending: değerler anahtar sırasıyla artar."""
    def check(value):
        if not isinstance(value, dict) or set(value) != set(keys):
            raise crud.Invalid(f"{label} şu anahtarlarla sözlük olmalı: {', '.join(keys)}")
        for key in keys:
            if type(value[key]) is not int or not lo <= value[key] <= hi:
                raise crud.Invalid(f"{label}: {key} {lo}–{hi} arasında tamsayı olmalı")
        if ascending and [value[k] for k in keys] != sorted(value[k] for k in keys):
            raise crud.Invalid(f"{label}: değerler {' ≤ '.join(keys)} sırasında artmalı")
    return check


def _weights_rule(value):
    keyed_ints_rule(tuple(HEALTH_WEIGHTS), 0, 10, "Ağırlıklar")(value)
    if not any(value.values()):
        raise crud.Invalid("Ağırlıklar: en az bir önemin ağırlığı 0'dan büyük olmalı")


def _code_list_rule(value):
    import re
    if not isinstance(value, list) or len(value) > 50 or len(set(value)) != len(value) or any(
            not isinstance(v, str) or not re.fullmatch(r"[a-z_]+(\.[a-z_]+)+", v) for v in value):
        raise crud.Invalid("Değer parametre kodlarının listesi olmalı (ör. [\"privacy.notification_hours\"]; en çok 50)")
    unknown = sorted(set(value) - known_policy_codes())
    if unknown:
        raise crud.Invalid("Bilinmeyen parametre kodu: " + ", ".join(unknown[:5]))


def _task_settings_rule(value):
    import re
    keys = {"enabled", "table", "assignment_group", "short_description_prefix"}
    if not isinstance(value, dict) or set(value) - keys:
        raise crud.Invalid("Değer sözlük olmalı; anahtarlar: " + ", ".join(sorted(keys)))
    if "enabled" in value:
        _bool_rule(value["enabled"], "enabled")
    if "table" in value and (not isinstance(value["table"], str) or not re.fullmatch(r"[a-z0-9_]{1,80}", value["table"])):
        raise crud.Invalid("table: ServiceNow tablo adı (küçük harf, rakam, alt çizgi) olmalı")
    for key, limit in (("assignment_group", 100), ("short_description_prefix", 40)):
        if key in value and (not isinstance(value[key], str) or len(value[key]) > limit):
            raise crud.Invalid(f"{key}: en çok {limit} karakter metin olmalı")


def _notify_events_rule(value):
    from ..notify import EVENTS
    if not isinstance(value, dict) or set(value) - set(EVENTS):
        raise crud.Invalid("Değer olay → {\"email\": true/false, \"teams\": true/false} eşlemesi olmalı; olaylar "
                           "Bildirimler ekranındaki listedir")
    for key, item in value.items():
        if not isinstance(item, dict) or set(item) - {"email", "teams"} or any(type(v) is not bool for v in item.values()):
            raise crud.Invalid(f"{key}: {{\"email\": true/false, \"teams\": true/false}} olmalı")


def _positive_int(limit, label):
    def check(value):
        if type(value) is not int or not 1 <= value <= limit:
            raise crud.Invalid(f"{label} 1–{limit} arasında tamsayı olmalı")
    return check


POLICY_RULES.update({"platform_access.review_months": _positive_int(24, "Sıklık (ay)"),
                     "platform_access.privileged_review_months": _positive_int(24, "Sıklık (ay)"),
                     "platform_access.dormant_days": _positive_int(730, "Gün sayısı"),
                     "auth.temp_password_hours": _positive_int(720, "Süre (saat)"),
                     "auth.password_history": _positive_int(24, "Parola geçmişi"),
                     "auth.local_mfa": mfa.policy_rule,
                     "jobs.max_age_hours": operations.max_age_rule,
                     "people.require_user": lambda v: _bool_rule(v, "Değer"),
                     "roles.auditor_second_line": lambda v: _bool_rule(v, "Değer"),
                     "platform_access.apply_separation": lambda v: _bool_rule(v, "Değer"),
                     "engagement.review_months": lambda v: _months_rule(v),
                     "process.review_months": int_rule(1, 60, "Sıklık (ay)"),
                     "review.cadence_months": lambda v: _tier_months_rule(v),
                     "survey.cadence_months": lambda v: _tier_months_rule(v),
                     "schedule.warning_days": _positive_int(365, "Gün sayısı"),
                     "session.idle_minutes": int_rule(5, 480, "Hareketsizlik süresi (dakika)"),
                     "session.max_hours": int_rule(1, 12, "Oturum süresi (saat)"),
                     "platform_access.flag_days": keyed_ints_rule(tuple(FLAG_DAYS), 1, 365, "Erişim işareti eşikleri"),
                     "health.thresholds": lambda v: (keyed_ints_rule(tuple(HEALTH_THRESHOLDS), 1, 365,
                                                                     "Sağlık eşikleri")(v),
                                                     int_rule(1, 60, "core_process_audit_months")(
                                                         v["core_process_audit_months"])),
                     "health.weights": _weights_rule,
                     "policy.dual_control": _code_list_rule,
                     "sourcing.min_quotes": int_rule(1, 10, "En az teklif sayısı"),
                     "servicenow.tasks": _task_settings_rule,
                     "notify.events": _notify_events_rule})


# ---- K-064 doğrulayıcıları (Bölüm 02)

def _transitions_rule(value):
    if not isinstance(value, dict) or set(value) - set(SUPPLIER_STATUSES):
        raise crud.Invalid("Değer durum → geçilebilecek durumlar eşlemesi olmalı; durumlar: " + ", ".join(SUPPLIER_STATUSES))
    for key, targets in value.items():
        subset_rule(SUPPLIER_STATUSES, f"{key}")(targets)
        if key in targets:
            raise crud.Invalid(f"{key}: durum kendisine geçiş listesinde olamaz")


def _checklist_rule(value):
    if not isinstance(value, list) or not 1 <= len(value) <= 20:
        raise crud.Invalid("Değer 1–20 maddelik liste olmalı: [{\"key\": \"access_revoked\", \"label\": \"Erişimler kapatıldı\"}]")
    keys = set()
    for item in value:
        if not isinstance(item, dict) or set(item) != {"key", "label"} \
                or not isinstance(item["key"], str) or not re.fullmatch(r"[a-z][a-z0-9_]{1,39}", item["key"]) \
                or not isinstance(item["label"], str) or not 3 <= len(item["label"].strip()) <= 200:
            raise crud.Invalid("Her madde {\"key\": küçük harf anahtar, \"label\": 3–200 karakter ad} olmalı")
        if item["key"] in keys:
            raise crud.Invalid(f"{item['key']}: anahtar bir kez kullanılır")
        keys.add(item["key"])


def _tier_criteria_rule(value):
    if not isinstance(value, dict) or set(value) - {"criteria", "thresholds", "engagement_floor"} \
            or "criteria" not in value or "thresholds" not in value:
        raise crud.Invalid("Değer {\"criteria\": [...], \"thresholds\": {\"critical\": 6, \"important\": 3}, "
                           "\"engagement_floor\": {\"critical\": \"critical\"}} biçiminde olmalı")
    criteria = value["criteria"]
    if not isinstance(criteria, list) or not 1 <= len(criteria) <= 20:
        raise crud.Invalid("criteria: 1–20 ölçütlük liste olmalı")
    keys = set()
    for item in criteria:
        if not isinstance(item, dict) or set(item) != {"key", "label", "points"} \
                or not isinstance(item["key"], str) or not re.fullmatch(r"[a-z][a-z0-9_]{1,39}", item["key"]) \
                or not isinstance(item["label"], str) or not 3 <= len(item["label"].strip()) <= 200 \
                or type(item["points"]) is not int or not 0 <= item["points"] <= 10 or item["key"] in keys:
            raise crud.Invalid("criteria: her ölçüt {\"key\": tekil anahtar, \"label\": ad, \"points\": 0–10} olmalı")
        keys.add(item["key"])
    keyed_ints_rule(("critical", "important"), 1, 200, "thresholds")(value["thresholds"])
    if value["thresholds"]["critical"] <= value["thresholds"]["important"]:
        raise crud.Invalid("thresholds: critical eşiği important eşiğinden büyük olmalı")
    floor = value.get("engagement_floor", {})
    if not isinstance(floor, dict) or set(floor) - set(REVIEW_MONTHS) or any(v not in TIERS for v in floor.values()):
        raise crud.Invalid("engagement_floor: angajman kritikliği (critical, high, medium, low) → tedarikçi kritiklik "
                           "seviyesi (critical, important, standard) eşlemesi olmalı")


def _currencies_rule(value):
    if not isinstance(value, list) or not 1 <= len(value) <= 30 or len(set(value)) != len(value) \
            or any(not isinstance(v, str) or not re.fullmatch(r"[A-Z]{3}", v) for v in value):
        raise crud.Invalid("Değer üç harfli ISO 4217 para birimi kodlarının listesi olmalı (ör. [\"TRY\", \"USD\", \"EUR\"])")


POLICY_RULES.update({
    "firm.tax_id_check": bool_rule(), "company.end_relation_on_change": bool_rule(),
    "engagement.customer_company_required": bool_rule(),
    "contract.warning_days": int_rule(1, 730, "Uyarı ufku (gün)"), "contract.auto_status": bool_rule(),
    "source_refs.stale_days": int_rule(30, 3650, "Gün sayısı"),
    "supplier.status_transitions": _transitions_rule,
    "supplier.status_reason_statuses": subset_rule(SUPPLIER_STATUSES, "Gerekçe istenen durumlar"),
    "supplier.activation_requirements": subset_rule(tuple(ACTIVATION_REQUIREMENTS), "Ön koşullar"),
    "supplier.status_approval": subset_rule(SUPPLIER_STATUSES, "Yönetici onayı gereken durumlar"),
    "supplier.offboarding_checklist": _checklist_rule, "supplier.offboarding_block": bool_rule(),
    "supplier.tier_criteria": _tier_criteria_rule, "sourcing.currencies": _currencies_rule})

TIERS = ("critical", "important", "standard")


def _tier_months_rule(value):
    """Tedarikçi kritiklik seviyesi → ay (PRF-AN-15). Yazılmayan seviye takvime girmez; en az bir seviye gerekir."""
    if not isinstance(value, dict) or not value or set(value) - set(TIERS):
        raise crud.Invalid("Değer kritiklik seviyesi → ay eşlemesi olmalı (ör. {\"critical\": 6, \"important\": 12, "
                           "\"standard\": 24}); seviyeler: critical, important, standard")
    for key, months in value.items():
        if type(months) is not int or not 1 <= months <= 60:
            raise crud.Invalid(f"{key}: ay 1–60 arasında tamsayı olmalı")


SECOND_LINE_ROLES = ("ADMIN", "COMPLIANCE", "AUDITOR")   # ikinci hat kayıtlarını yazabilecek roller (K-054)


def second_line_guard(db, principal):
    """İkinci hat kaydına yazma: Yönetici ve Uyum Sorumlusu; Denetçi yalnızca `roles.auditor_second_line` açıkken.
    Kaynağın `write_guard` kancasıdır; özel uç noktalar da doğrudan çağırır."""
    if principal is not None and principal.role == "AUDITOR" and policy(db, "roles.auditor_second_line", False) is not True:
        raise crud.Forbidden("Yükümlülük envanteri ve uygulama erişim gözden geçirmesi ikinci hat işidir: Uyum Sorumlusu "
                             "veya Yönetici yazar. Denetçinin yazması Politika Parametreleri'nde "
                             "roles.auditor_second_line ile açılır.")


def _bool_rule(value, label):
    if type(value) is not bool:
        raise crud.Invalid(f"{label} true veya false olmalı")


def _months_rule(value):
    if not isinstance(value, dict) or set(value) - set(REVIEW_MONTHS):
        raise crud.Invalid("Değer kritiklik → ay eşlemesi olmalı (ör. {\"critical\": 6, \"high\": 12, \"medium\": 12, "
                           "\"low\": 24})")
    for key, months in value.items():
        if type(months) is not int or not 1 <= months <= 60:
            raise crud.Invalid(f"{key}: ay 1–60 arasında tamsayı olmalı")


def default_company(db):
    """Şirketi seçilmeden açılan kaydın (ör. anket sinyalinden doğan risk) şirketi: `core.default_company`
    politikasındaki kendi şirketimiz; politika yoksa ve tek aktif kendi şirketimiz varsa o; yoksa None."""
    code = policy(db, "core.default_company")
    if code:
        row = one(db, "SELECT id FROM tdr_companies WHERE code=? AND kind='own' AND active=1", (code,))
        if row:
            return row["id"]
    own = rows(db, "SELECT id FROM tdr_companies WHERE kind='own' AND active=1 ORDER BY id LIMIT 2")
    return own[0]["id"] if len(own) == 1 else None


ISO20000 = "ISO/IEC 20000-1:2018"
# Kurulum önerisi (K-039): ISO/IEC 20000-1:2018 madde numaraları ve kısa Türkçe başlıklar; standart metni değildir.
# (madde, ad, alt kategoriler). Son grup standart dışındaki kurum süreçleri içindir.
CATEGORY_SEED = (
    ("4–7", "Hizmet yönetim sistemi", (
        ("4", "Kuruluşun bağlamı"), ("5", "Liderlik ve politika"), ("6", "Planlama: riskler, fırsatlar ve hedefler"),
        ("7.1–7.4", "Kaynaklar, yetkinlik, farkındalık ve iletişim"), ("7.5", "Dokümante bilgi"),
        ("7.6", "Bilgi (kurumsal bilgi birikimi)"))),
    ("8.1", "Operasyonel planlama ve kontrol", ()),
    ("8.2", "Hizmet portföyü", (
        ("8.2.2", "Hizmetlerin planlanması"), ("8.2.3", "Hizmet yaşam döngüsündeki tarafların kontrolü"),
        ("8.2.4", "Hizmet kataloğu yönetimi"), ("8.2.5", "Varlık yönetimi"), ("8.2.6", "Konfigürasyon yönetimi"))),
    ("8.3", "İlişki ve anlaşma", (
        ("8.3.2", "İş ilişkisi yönetimi"), ("8.3.3", "Hizmet seviyesi yönetimi"), ("8.3.4", "Tedarikçi yönetimi"))),
    ("8.4", "Arz ve talep", (
        ("8.4.1", "Hizmetlerin bütçelenmesi ve muhasebesi"), ("8.4.2", "Talep yönetimi"),
        ("8.4.3", "Kapasite yönetimi"))),
    ("8.5", "Hizmet tasarımı, oluşturma ve geçiş", (
        ("8.5.1", "Değişiklik yönetimi"), ("8.5.2", "Hizmet tasarımı ve geçişi"), ("8.5.3", "Sürüm ve dağıtım yönetimi"))),
    ("8.6", "Çözüm ve karşılama", (
        ("8.6.1", "Olay yönetimi"), ("8.6.2", "Hizmet talebi yönetimi"), ("8.6.3", "Problem yönetimi"))),
    ("8.7", "Hizmet güvencesi", (
        ("8.7.1", "Hizmet kullanılabilirliği yönetimi"), ("8.7.2", "Hizmet sürekliliği yönetimi"),
        ("8.7.3", "Bilgi güvenliği yönetimi"))),
    ("9–10", "Performans değerlendirme ve iyileştirme", (
        ("9.1", "İzleme, ölçme, analiz ve değerlendirme"), ("9.2", "İç denetim"), ("9.3", "Yönetim gözden geçirmesi"),
        ("9.4", "Hizmet raporlama"), ("10.1", "Uygunsuzluk ve düzeltici faaliyet"), ("10.2", "Sürekli iyileştirme"))),
    (None, "Kurum süreçleri (ISO/IEC 20000 kapsamı dışı)", ()),
)


def seed_categories(db):
    """Kategori tablosu boşsa önerilen ISO/IEC 20000-1 iskeletini kurar; dolu tabloya (yöneticinin düzenlediği
    katalog) dokunmaz."""
    if one(db, "SELECT id FROM tdr_process_categories LIMIT 1"):
        return 0
    added = 0
    for i, (clause, name, children) in enumerate(CATEGORY_SEED, 1):
        parent = crud.insert(db, PROCESS_CATEGORIES, {
            "name": name, "clause": clause, "standard": ISO20000 if clause else None, "position": i * 10,
            "description": None if clause else "ISO/IEC 20000-1 kapsamında olmayan kurum süreçleri (ör. insan "
                                               "kaynakları, satış, genel muhasebe) için."})
        added += 1
        for j, (sub_clause, sub_name) in enumerate(children, 1):
            crud.insert(db, PROCESS_CATEGORIES, {"name": sub_name, "clause": sub_clause, "standard": ISO20000,
                                                 "parent_id": parent, "position": i * 10 + j})
            added += 1
    return added


def seed(db):
    sync_roadmap(db)
    seed_categories(db)
    # SDV-AN-05 (K-070): gözden geçirme tarihi olmayan (alan eklenmeden önce açılmış) aktif süreçlere ilk tarih
    db.execute("UPDATE tdr_processes SET review_date=? WHERE review_date IS NULL AND active=1", (next_process_review(db),))
    if not one(db, "SELECT id FROM tdr_companies LIMIT 1"):      # her kurulumda en az bir şirket (adı değiştirilir)
        crud.insert(db, COMPANIES, {"name": "Kendi Şirketimiz", "kind": "own",
                                    "description": "Kurulumda açıldı; adını şirketinizin adıyla değiştirin."})
    for code, value, description in DEFAULT_POLICIES:     # öneri; yönetici Politika Parametreleri'nden değiştirir
        db.execute("INSERT INTO tdr_policies (code, value_json, description) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                   (code, json.dumps(value), description))
    types = RESOURCES["supplier_types"]
    for name in STARTER_TYPES:   # başlangıç önerisi; kurumun gerçek tip listesiyle değiştirilecek; adla tekil
        if not one(db, "SELECT id FROM tdr_supplier_types WHERE tdr_fold(name)=?", (fold(name),)):
            crud.insert(db, types, {"name": name})


from . import firm_ops   # noqa: E402  K-064: yaşam döngüsü, çıkış, kritiklik, birleştirme (core tanımlarını kullanır)
