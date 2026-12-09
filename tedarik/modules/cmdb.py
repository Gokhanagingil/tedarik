"""CMDB: konfigürasyon öğeleri (CI), ilişkileri ve CI kaynaklı riskler. K-019.

Besleme
- Çekme: ServiceNow Table API (salt okur), `cmdb.servicenow` politikasındaki tablo ve alan eşlemesiyle; artımlı
  (filigran: son başarılı çalıştırmadaki en büyük `sys_updated_on`) veya tam. Tam senkronda görülmeyen ServiceNow
  CI'ı silinmez, "eski" (stale) işaretlenir.
- İtme: MCP uygulaması `POST /api/tdr/cmdb/cis/bulk` ile `sys_id` anahtarlı toplu yazar. Kaynakta kaldırılan CI'lar
  `removed` (sys_id listesi) ile, ya da itme MCP kaynaklı CI'ların tamamıysa `complete: true` ile "eski" işaretlenir
  (K-057, SDV-AN-32).
- Gece görevi artımlıdır; son başarılı tam senkron `cmdb.full_sync_days` günden eskiyse tam çalışır (K-057, SDV-AN-31).
- Her senkron değiştirilemez bir çalıştırma kaydı bırakır (sayılar, hata özeti, filigran).
ServiceNow'dan gelen alanlar portalda değiştirilmez; yerel alanlar (şirket eşlemesi, tedarikçi, açıklama) düzenlenir.

CI risk kuralları (`cmdb.rules` politikası; varsayılan yalnızca üretim ortamı ve çalışır durumdaki CI'lar):
- os_eos: işletim sistemi destek bitişi geçmiş (veya uyarı süresi içinde)
- app_eos: uygulama / ürün destek bitişi geçmiş
- patch: kritik yama eksik veya son yama tarihinden bu yana gün sınırı aşılmış
- uptime: son yeniden başlatmadan bu yana gün sınırı aşılmış (ör. 100 gün)
Her (CI, kural) için bir maruziyet kaydı açılır veya kapanır. Açık maruziyetler şirket bazında tek bir kurumsal
riskte toplanır (kaynak "CMDB kuralı"); etkilenen CI'lar riske bağlanır. Risk puanı ilk açılışta en kritik etkilenen
CI'a göre önerilir; sonrasında değerlendirme risk sahibindedir (ISO 31000). Etkilenen CI kalmayan risk, sağlık
kontrolünde "kapatmayı değerlendirin" olarak görünür.
"""
import json
from datetime import date, datetime, timedelta, timezone

from .. import audit, auth as authz, crud
from ..db import one, rows, utcnow
from ..http import API
from ..schema import RESOURCES, Resource, fk
from pathlib import Path
from urllib.parse import urlparse

from ..mcp_client import DEFAULT_SETTINGS as MCP_DEFAULTS
from ..servicenow import Client, ServiceNowError, display, value
from .. import people
from . import reminder
from .core import POLICY_DB_RULES, POLICY_RULES, policy

M = "cmdb"
REQUIRES = ("risks",)
CLASSES = ("business_app", "application", "server", "database", "network", "cloud", "other")
LOCAL_FIELDS = {"company_id", "supplier_id", "description", "backup_interval_hours"}   # yedekleme: K-069 (BCM-AN-05)
SYNCED = ("name", "ci_class", "sn_class", "environment", "operational_status", "business_criticality", "owner",
          "support_group", "os", "os_version", "version", "vendor", "os_eos_date", "eos_date", "last_patch_date",
          "missing_critical_patches", "last_boot_at", "ip_address", "fqdn", "location")

CIS = Resource("cmdb_cis", "Konfigürasyon Öğeleri", {
    "code": "TEXT NOT NULL UNIQUE", "name": "TEXT NOT NULL", "sys_id": "TEXT UNIQUE", "ci_class": "TEXT NOT NULL",
    "sn_class": "TEXT", "company_id": fk("companies", False), "environment": "TEXT",
    "operational_status": "TEXT NOT NULL DEFAULT 'operational'", "business_criticality": "TEXT",
    "owner": "TEXT", "support_group": "TEXT", "os": "TEXT", "os_version": "TEXT", "version": "TEXT", "vendor": "TEXT",
    "supplier_id": fk("suppliers", False), "os_eos_date": "DATE", "eos_date": "DATE", "last_patch_date": "DATE",
    "missing_critical_patches": "INTEGER", "last_boot_at": "TIMESTAMP", "ip_address": "TEXT", "fqdn": "TEXT",
    "location": "TEXT", "source": "TEXT NOT NULL DEFAULT 'manual'", "last_seen_at": "TIMESTAMP",
    "stale": "INTEGER NOT NULL DEFAULT 0", "description": "TEXT", "backup_interval_hours": "REAL",
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, write="admin", code_prefix="CI", machine="r", search=("code", "name", "fqdn", "ip_address", "sys_id"),
    readonly=("sys_id", "sn_class", "source", "last_seen_at", "stale"), indexes=(("ci_class", "environment"),),
    enums={"ci_class": CLASSES, "environment": ("production", "test", "development", "dr"),
           "operational_status": ("operational", "non_operational", "repair", "retired"),
           "business_criticality": ("critical", "high", "medium", "low"),
           "source": ("servicenow", "mcp", "manual")})

# SDV-AN-33 (K-070): ilişkinin kaynağı (servicenow, mcp, manual) tutulur. Tam senkronda (veya tam küme MCP itmesinde)
# görülmeyen kaynak ilişkisi silinmez, "eski" işaretlenir; yeniden görülünce canlanır. Elle ilişki en az bir ucu elle
# açılmış CI olan öğeler için Yönetici tarafından girilir; kaldırma pasifleştirmedir (silme yok).
RELATIONS = Resource("cmdb_relations", "CI İlişkileri", {
    "parent_id": fk("cmdb_cis", cascade=True), "child_id": fk("cmdb_cis", cascade=True), "rel_type": "TEXT NOT NULL",
    "sys_id": "TEXT UNIQUE", "last_seen_at": "TIMESTAMP", "source": "TEXT", "stale": "INTEGER NOT NULL DEFAULT 0",
    "active": "INTEGER NOT NULL DEFAULT 1", "note": "TEXT", "created_by": "TEXT", "created_at": "TIMESTAMP",
    "updated_at": "TIMESTAMP"},
    module=M, unique=(("parent_id", "child_id", "rel_type"),), api=("list", "get", "create", "update"), write="admin",
    search=("rel_type", "note"), machine="r", readonly=("sys_id", "last_seen_at", "source", "stale", "created_by"),
    enums={"source": ("servicenow", "mcp", "manual")})

RUNS = Resource("cmdb_sync_runs", "CMDB Senkron Çalıştırmaları", {
    "started_at": "TIMESTAMP NOT NULL", "finished_at": "TIMESTAMP NOT NULL", "status": "TEXT NOT NULL",
    "mode": "TEXT NOT NULL", "source": "TEXT NOT NULL", "triggered_by": "TEXT NOT NULL",
    "created": "INTEGER NOT NULL DEFAULT 0", "updated": "INTEGER NOT NULL DEFAULT 0",
    "unchanged": "INTEGER NOT NULL DEFAULT 0", "stale_marked": "INTEGER NOT NULL DEFAULT 0",
    "relations": "INTEGER NOT NULL DEFAULT 0", "requests": "INTEGER NOT NULL DEFAULT 0",
    "watermark": "TEXT", "errors_json": "TEXT"},
    module=M, api=("list", "get"), search=(), immutable=True, read_roles={"ADMIN", "AUDITOR", "SUPPLIER_MANAGER"},
    enums={"status": ("success", "partial", "failed"), "mode": ("full", "delta", "push"),
           "source": ("servicenow", "mcp")})

EXPOSURES = Resource("ci_exposures", "CI Risk Maruziyetleri", {
    "ci_id": fk("cmdb_cis", cascade=True), "rule": "TEXT NOT NULL", "status": "TEXT NOT NULL DEFAULT 'open'",
    "detail": "TEXT", "detected_at": "TIMESTAMP NOT NULL", "resolved_at": "TIMESTAMP",
    "last_checked_at": "TIMESTAMP NOT NULL", "risk_id": fk("supplier_risks", False)},
    module=M, unique=(("ci_id", "rule"),), api=("list", "get"), search=("detail",), machine="r",
    enums={"rule": ("os_eos", "app_eos", "patch", "uptime"), "status": ("open", "resolved")})

RISK_CIS = Resource("risk_cis", "Riskten Etkilenen CI'lar", {
    "risk_id": fk("supplier_risks", cascade=True), "ci_id": fk("cmdb_cis", cascade=True),
    "link_source": "TEXT NOT NULL DEFAULT 'manual'"},
    module=M, unique=(("risk_id", "ci_id"),), api=("list",), search=(), machine="r",
    enums={"link_source": ("manual", "rule")})

DEFAULT_MAPPING = {
    "tables": [{"table": "cmdb_ci_business_app", "ci_class": "business_app"},
               {"table": "cmdb_ci_appl", "ci_class": "application"},
               {"table": "cmdb_ci_server", "ci_class": "server"},
               {"table": "cmdb_ci_db_instance", "ci_class": "database"}],
    "query": "install_status!=7",
    "fields": {"name": "name", "sn_class": "sys_class_name", "company": "company", "environment": "used_for",
               "operational_status": "operational_status", "business_criticality": "busines_criticality",
               "owner": "owned_by", "support_group": "support_group", "os": "os", "os_version": "os_version",
               "version": "version", "vendor": "manufacturer", "os_eos_date": "u_os_end_of_support",
               "eos_date": "u_end_of_support", "last_patch_date": "u_last_patch_date",
               "missing_critical_patches": "u_missing_critical_patches", "last_boot_at": "u_last_boot",
               "ip_address": "ip_address", "fqdn": "fqdn", "location": "location"},
    "values": {"operational_status": {"1": "operational", "2": "non_operational", "3": "repair", "6": "retired"},
               "business_criticality": {"1 - most critical": "critical", "2 - somewhat critical": "high",
                                        "3 - less critical": "medium", "4 - not critical": "low"},
               "environment": {"Production": "production", "Staging": "test", "QA": "test", "Test": "test",
                               "Development": "development", "Disaster recovery": "dr"}},
    "relations": {"table": "cmdb_rel_ci", "types": ["Depends on::Used by", "Runs on::Runs",
                                                    "Hosted on::Hosts"]},
    "page_size": 500,
}
DEFAULT_RULES = {
    "environments": ["production"],
    "os_eos": {"enabled": True, "classes": ["server"], "warning_days": 90, "likelihood": 4},     # SDV-AN-42: 90 gün
    "app_eos": {"enabled": True, "classes": ["business_app", "application", "database"], "warning_days": 90,
                "likelihood": 3},
    "patch": {"enabled": True, "classes": ["server", "database"], "max_days": 35, "likelihood": 4},
    "uptime": {"enabled": True, "classes": ["server"], "max_days": 100, "likelihood": 3},
    "risk_owner": "",          # kural risklerinin sahibi: kullanıcı adı (K-050); boşsa ilk etkin Yönetici
}
RULE_TEXT = {
    "os_eos": ("İşletim sistemi destek süresi bitmiş sunucular", "technology",
               "Üretici desteği sona eren işletim sistemleri kullanımda olduğu için",
               "kritik bir güvenlik açığı yamalanamayabilir veya arıza üretici desteği olmadan çözülemeyebilir",
               "hizmet kesintisi, veri ihlali ve düzenleyici uyumsuzluk oluşabilir"),
    "app_eos": ("Destek süresi bitmiş uygulama ve ürünler", "technology",
                "Üretici desteği sona eren uygulama veya ürün sürümleri kullanımda olduğu için",
                "güvenlik ve uyumluluk güncellemeleri alınamayabilir",
                "iş sürekliliği ve bilgi güvenliği zarar görebilir"),
    "patch": ("Kritik yamaları geçilmemiş sistemler", "security",
              "Kritik güvenlik yamaları hedef sürede uygulanmadığı için",
              "bilinen bir açık istismar edilebilir", "veri ihlali veya hizmet kesintisi yaşanabilir"),
    "uptime": ("Uzun süredir yeniden başlatılmamış sunucular", "technology",
               "Sunucular uzun süredir yeniden başlatılmadığı için",
               "çekirdek ve bellek yamaları devreye girmemiş olabilir; plansız yeniden başlatmada sorun çıkabilir",
               "beklenmeyen kesinti ve uzun kurtarma süresi oluşabilir"),
}
IMPACT_BY_CRITICALITY = {"critical": 5, "high": 4, "medium": 3, "low": 2, None: 3}


def _ci_rules(db, data, current, principal):
    if current is not None and current["source"] in ("servicenow", "mcp"):
        locked = set(data) - LOCAL_FIELDS - {"updated_at"}
        if locked:
            raise crud.Conflict("Bu alanlar kaynak sistemden (ServiceNow / MCP) gelir; portalda değiştirilmez: "
                                + ", ".join(sorted(locked)))
    backup = data.get("backup_interval_hours")              # BCM-AN-05 (K-069): BİA RPO'su ile karşılaştırılır
    if backup is not None and backup < 0:
        raise crud.Invalid("backup_interval_hours: yedekleme aralığı sıfır veya pozitif saat olmalı")


CIS.before_save = _ci_rules


def _relation_rules(db, data, current, principal):
    """SDV-AN-33 (K-070): elle ilişki. Kaynaktan gelen ilişki portalda değişmez; elle ilişkinin uçları değişmez (yanlış
    ilişki pasifleştirilip yenisi açılır)."""
    if isinstance(data.get("rel_type"), str):
        data["rel_type"] = data["rel_type"].strip()[:120]
    if current is not None:
        if current["source"] != "manual":
            raise crud.Conflict("Bu ilişki kaynak sistemden (ServiceNow / MCP) gelir; portalda değiştirilmez")
        if {"parent_id", "child_id"} & set(data) and (data.get("parent_id", current["parent_id"]) != current["parent_id"]
                                                      or data.get("child_id", current["child_id"]) != current["child_id"]):
            raise crud.Invalid("İlişkinin uçları değiştirilmez; ilişkiyi pasifleştirip yenisini açın")
        if "rel_type" in data and not data["rel_type"]:
            raise crud.Invalid("rel_type: İlişki türünü yazın (ör. Depends on::Used by)")
        return
    if not data.get("rel_type"):
        raise crud.Invalid("rel_type: İlişki türünü yazın (ör. Depends on::Used by, Runs on::Runs)")
    if data["parent_id"] == data["child_id"]:
        raise crud.Invalid("Bir CI kendisiyle ilişkilendirilmez")
    ends = {r["id"]: r for r in rows(db, "SELECT id, code, source FROM tdr_cmdb_cis WHERE id IN (?,?)",
                                     (data["parent_id"], data["child_id"]))}
    if len(ends) != 2:
        raise crud.Invalid("İlişkinin iki ucu da var olan CI olmalı")
    if all(e["source"] != "manual" for e in ends.values()):
        raise crud.Invalid("İki ucu da ServiceNow / MCP kaynaklı CI'lar arasındaki ilişki kaynak sistemden gelir; elle "
                           "ilişki en az bir ucu elle açılmış CI için girilir")
    dup = one(db, "SELECT id, active, source FROM tdr_cmdb_relations WHERE parent_id=? AND child_id=? AND rel_type=?",
              (data["parent_id"], data["child_id"], data["rel_type"]))
    if dup:
        raise crud.Invalid("Bu ilişki zaten kayıtlı" + (" (pasif; kaydı açıp yeniden etkinleştirin)" if not dup["active"]
                                                         else ""))
    data.update({"source": "manual", "stale": 0, "created_by": principal.username if principal else "system"})


RELATIONS.before_save = _relation_rules


# ------------------------------------------------------------------ yazma (senkron ve itme ortak)

def _as_date(text):
    if not text:
        return None
    text = str(text).strip()[:10]
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        return None


def _as_timestamp(text):
    if not text:
        return None
    text = str(text).strip().replace(" ", "T")
    try:
        stamp = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)          # ServiceNow ham tarihleri UTC
    return stamp.astimezone(timezone.utc).isoformat(timespec="seconds")


def _normalize(item):
    """Gelen CI kaydını (MCP veya eşlenmiş ServiceNow) doğrular ve tipine çevirir."""
    out = {}
    for key in SYNCED:
        if key not in item or item[key] in (None, ""):
            continue
        raw = item[key]
        if key in ("os_eos_date", "eos_date", "last_patch_date"):
            raw = _as_date(raw)
        elif key == "last_boot_at":
            raw = _as_timestamp(raw)
        elif key == "missing_critical_patches":
            try:
                raw = max(0, int(float(raw)))
            except (TypeError, ValueError):
                raw = None
        elif key in CIS.enums and raw not in CIS.enums[key]:
            raw = None if key != "ci_class" else "other"
        else:
            raw = str(raw)[:500]
        if raw is not None:
            out[key] = raw
    if not out.get("name"):
        raise crud.Invalid("CI adı gerekli")
    out.setdefault("ci_class", "other")
    return out


def upsert_ci(db, sys_id, item, source, company_id, seen_at, counts):
    data = _normalize(item)
    current = one(db, "SELECT * FROM tdr_cmdb_cis WHERE sys_id=?", (sys_id,))
    data.update({"source": source, "last_seen_at": seen_at, "stale": 0})
    # SDV-AN-34: şirket yerel alandır (K-019); kaynaktaki şirket yalnızca boş alanı doldurur, elle yapılan eşlemeyi ezmez
    if company_id is not None and (current is None or current.get("company_id") is None):
        data["company_id"] = company_id
    if current is None:
        data["sys_id"] = sys_id
        data["code"] = crud.next_code(db, CIS)
        data["created_at"] = seen_at
        db.execute(f"INSERT INTO tdr_cmdb_cis ({', '.join(data)}) VALUES ({', '.join('?' * len(data))})",
                   tuple(data.values()))
        counts["created"] += 1
        return
    changed = {k: v for k, v in data.items() if k not in ("last_seen_at", "stale") and current.get(k) != v
               and str(current.get(k)) != str(v)}
    data["updated_at"] = seen_at if changed else current.get("updated_at")
    sets = ", ".join(f"{k}=?" for k in data)
    db.execute(f"UPDATE tdr_cmdb_cis SET {sets} WHERE id=?", (*data.values(), current["id"]))
    counts["updated" if changed else "unchanged"] += 1


def _company_lookup(db):
    lookup = {}
    for c in rows(db, "SELECT id, name, servicenow_ref FROM tdr_companies WHERE active=1"):
        for key in (c["servicenow_ref"], c["name"]):
            if key:
                lookup[str(key).strip().lower()] = c["id"]
    return lookup


def _relation(db, parent_sys, child_sys, rel_type, sys_id, seen_at, source="servicenow"):
    """İlişkiyi ekler veya tazeler; kaydın kimliğini (iki ucu bilinmiyorsa None) döndürür."""
    ids = {r["sys_id"]: r["id"] for r in rows(db, "SELECT id, sys_id FROM tdr_cmdb_cis WHERE sys_id IN (?,?)",
                                                (parent_sys, child_sys))}
    if parent_sys not in ids or child_sys not in ids:
        return None
    key = (ids[parent_sys], ids[child_sys], rel_type[:120])
    db.execute("""INSERT INTO tdr_cmdb_relations (parent_id, child_id, rel_type, sys_id, last_seen_at, source, stale,
        created_at) VALUES (?,?,?,?,?,?,0,?) ON CONFLICT(parent_id, child_id, rel_type) DO UPDATE SET
        last_seen_at=excluded.last_seen_at, source=excluded.source, stale=0""", (*key, sys_id, seen_at, source, seen_at))
    return one(db, "SELECT id FROM tdr_cmdb_relations WHERE parent_id=? AND child_id=? AND rel_type=?", key)["id"]


def _stale_relations(db, source, seen):
    """SDV-AN-33 (K-070): bu kaynaktan gelen ve bu tam çalıştırmada görülmeyen ilişkiler "eski" işaretlenir
    (silinmez); yeniden görülen ilişki `_relation` içinde canlanır."""
    gone = [r["id"] for r in rows(db, "SELECT id FROM tdr_cmdb_relations WHERE source=? AND stale=0", (source,))
            if r["id"] not in seen]
    for rel_id in gone:
        db.execute("UPDATE tdr_cmdb_relations SET stale=1 WHERE id=?", (rel_id,))
    return len(gone)


def _record_run(db, started, status, mode, source, who, counts, errors, watermark):
    run_id = db.execute(
        "INSERT INTO tdr_cmdb_sync_runs (started_at, finished_at, status, mode, source, triggered_by, created, updated, "
        "unchanged, stale_marked, relations, requests, watermark, errors_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (started, utcnow(), status, mode, source, who, counts["created"], counts["updated"], counts["unchanged"],
         counts["stale"], counts["relations"], counts["requests"], watermark,
         json.dumps(errors[:50], ensure_ascii=False) if errors else None)).lastrowid
    return run_id


# ------------------------------------------------------------------ ServiceNow senkronu

def servicenow_client(config):
    if not config.sn_instance:
        raise crud.Conflict("ServiceNow bağlantısı yapılandırılmadı (TEDARIK_SN_INSTANCE ve kimlik bilgisi dosyası)")
    try:
        password = getattr(config, "sn_password", None) or (
            Path(config.sn_password_file).read_text(encoding="utf-8").strip() if config.sn_password_file else None)
        token = getattr(config, "sn_token", None) or (
            Path(config.sn_token_file).read_text(encoding="utf-8").strip() if config.sn_token_file else None)
    except OSError:
        raise crud.Conflict("ServiceNow kimlik bilgisi dosyası okunamadı") from None
    return Client(config.sn_instance, user=config.sn_user, password=password, token=token, ca_file=config.sn_ca_file)


def _secret(path, label):
    try:
        return Path(path).read_text(encoding="utf-8").strip() if path else None
    except OSError:
        raise crud.Conflict(f"{label} dosyası okunamadı") from None


def mcp_client(config):
    """ServiceNow MCP sunucusu istemcisi (K-021). Sırlar yalnızca dosyadan ve yalnızca kullanılırken okunur."""
    from ..mcp_client import McpClient, McpError, OAuthClientCredentials
    if not config.sn_mcp_url:
        raise crud.Conflict("ServiceNow MCP bağlantısı yapılandırılmadı (TEDARIK_SN_MCP_URL)")
    try:
        provider = None
        if config.sn_mcp_token_url:
            secret = getattr(config, "sn_mcp_client_secret", None) or _secret(config.sn_mcp_client_secret_file,
                                                                             "MCP istemci sırrı")
            if not secret:
                raise crud.Conflict("MCP OAuth istemci sırrı boş")
            provider = OAuthClientCredentials(config.sn_mcp_token_url, config.sn_mcp_client_id, secret, config.sn_mcp_scope)
        token = (getattr(config, "sn_mcp_token", None) or _secret(config.sn_mcp_token_file, "MCP belirteci")) \
            if not provider else None
        return McpClient(config.sn_mcp_url, token=token, token_provider=provider, ca_file=config.sn_ca_file)
    except McpError as exc:
        raise crud.Conflict(str(exc)) from None


def mcp_settings(db):
    return {**MCP_DEFAULTS, **(policy(db, "cmdb.mcp", {}) or {})}


def sync_servicenow(db, app, principal, full=False, client=None, channel="servicenow"):
    """ServiceNow CMDB senkronu. channel: "servicenow" (Table API) veya "mcp" (ServiceNow MCP sunucusu aracı);
    iki kanalda da eşleme, artımlı senkron, eski kayıt işaretleme ve kurallar aynıdır."""
    mapping = policy(db, "cmdb.servicenow", DEFAULT_MAPPING)
    if client is None and channel == "mcp":
        from ..mcp_client import McpTableSource
        client = McpTableSource(mcp_client(effective(db, app)), mcp_settings(db))
    client = client or servicenow_client(effective(db, app))
    started = utcnow()
    db.lock("cmdb:sync")
    last = one(db, "SELECT watermark FROM tdr_cmdb_sync_runs WHERE source=? AND status='success' "
                   "AND watermark IS NOT NULL ORDER BY id DESC LIMIT 1", (channel,))
    watermark = None if full or not last else last["watermark"]
    mode = "delta" if watermark else "full"
    counts = {"created": 0, "updated": 0, "unchanged": 0, "stale": 0, "relations": 0, "requests": 0}
    errors, newest = [], watermark
    fields_map = mapping.get("fields", {})
    values_map = mapping.get("values", {})
    companies = _company_lookup(db)
    seen = set()
    for table in mapping.get("tables", []):
        wanted = ["sys_id", "sys_updated_on"] + list(fields_map.values())
        try:
            for record in client.table(table["table"], wanted, mapping.get("query", ""), watermark,
                                       int(mapping.get("page_size", 500))):
                sys_id = value(record, "sys_id")
                if not sys_id:
                    continue
                item = {"ci_class": table.get("ci_class", "other")}
                for ours, theirs in fields_map.items():
                    if ours == "company":
                        continue
                    if ours in ("owner", "support_group", "vendor", "location"):
                        item[ours] = display(record, theirs)
                    elif ours in values_map:
                        raw = value(record, theirs)
                        label = display(record, theirs)
                        item[ours] = values_map[ours].get(str(raw)) or values_map[ours].get(str(label))
                    else:
                        item[ours] = value(record, theirs)
                company = None
                if "company" in fields_map:
                    ref = value(record, fields_map["company"])
                    name = display(record, fields_map["company"])
                    company = companies.get(str(ref or "").lower()) or companies.get(str(name or "").lower())
                try:
                    with db.savepoint():
                        upsert_ci(db, sys_id, item, "servicenow", company, started, counts)
                    seen.add(sys_id)
                except (crud.Invalid, ValueError) as exc:
                    errors.append({"table": table["table"], "sys_id": sys_id, "error": str(exc)[:200]})
                updated = value(record, "sys_updated_on")
                if updated and (newest is None or updated > newest):
                    newest = updated
        except ServiceNowError as exc:
            errors.append({"table": table["table"], "error": str(exc)})
    relations = mapping.get("relations")
    relations_read, seen_relations = False, set()
    if relations and not any("error" in e and "sys_id" not in e for e in errors):
        query = "type.nameIN" + ",".join(relations.get("types", [])) if relations.get("types") else ""
        try:
            for record in client.table(relations.get("table", "cmdb_rel_ci"), ["sys_id", "parent", "child", "type",
                                                                                "sys_updated_on"],
                                       query, watermark, int(mapping.get("page_size", 500))):
                rel_id = _relation(db, value(record, "parent"), value(record, "child"),
                                   display(record, "type") or "İlişki", value(record, "sys_id"), started, channel)
                if rel_id:
                    seen_relations.add(rel_id)
                    counts["relations"] += 1
            relations_read = True
        except ServiceNowError as exc:
            errors.append({"table": relations.get("table", "cmdb_rel_ci"), "error": str(exc)})
    table_failed = any("sys_id" not in e for e in errors)
    if mode == "full" and not table_failed:
        stale = [r["id"] for r in rows(db, "SELECT id, sys_id FROM tdr_cmdb_cis WHERE source='servicenow' AND stale=0")
                 if r["sys_id"] not in seen]
        for ci_id in stale:
            db.execute("UPDATE tdr_cmdb_cis SET stale=1 WHERE id=?", (ci_id,))
        counts["stale"] = len(stale)
        if relations_read:
            _stale_relations(db, channel, seen_relations)
    counts["requests"] = client.requests
    status = "failed" if table_failed and not seen else "partial" if errors else "success"
    run_id = _record_run(db, started, status, mode, channel, principal.username, counts, errors,
                         newest if status == "success" else watermark)
    audit.log(db, principal, "SYNC", RUNS.name, run_id, {k: counts[k] for k in ("created", "updated", "stale")})
    evaluation = evaluate_rules(db, principal)
    return {"run_id": run_id, "status": status, "mode": mode, **counts, "errors": errors[:10], "rules": evaluation}


def effective(db, app):
    """Ortam değişkeni (kurulum dosyası) veya Yönetim → Entegrasyonlar tanımı (K-024)."""
    from .integrations import servicenow_config
    return servicenow_config(db, app.config)


def default_channel(config):
    return "servicenow" if config.sn_instance else "mcp" if config.sn_mcp_url else None


def sync_route(c):
    authz.require_human(c.principal)
    authz.require(c.principal, "admin")
    channel = c.body.get("channel") or default_channel(effective(c.db, c.app))
    if channel not in ("servicenow", "mcp"):
        raise crud.Conflict("ServiceNow bağlantısı yapılandırılmadı (Table API veya MCP)")
    return {**sync_servicenow(c.db, c.app, c.principal, full=bool(c.body.get("full")), channel=channel), "channel": channel}


def mcp_test(c):
    """MCP bağlantı sınaması: oturum açar, sunucu bilgisini ve araçları listeler; yapılandırılan aracın varlığını ve
    sınama tablosundan tek kayıt alınıp alınamadığını denetler. Yalnızca Yönetici; veri yazmaz."""
    authz.require_human(c.principal)
    authz.require(c.principal, "admin")
    from ..mcp_client import McpError, McpTableSource
    cfg = effective(c.db, c.app)
    client = mcp_client(cfg)
    settings = mcp_settings(c.db)
    out = {"url_host": urlparse(cfg.sn_mcp_url).netloc, "tool": settings["tool"], "steps": [], "tools": []}
    try:
        out["server"] = client.initialize()
        out["steps"].append({"step": "initialize", "ok": True, "detail": f"oturum açıldı, protokol {client.protocol}"})
        tools = client.list_tools()
        out["tools"] = [{"name": t["name"], "description": str(t.get("description") or "")[:300],
                         "parameters": sorted(((t.get("inputSchema") or {}).get("properties") or {}).keys())} for t in tools]
        found = any(t["name"] == settings["tool"] for t in tools)
        out["steps"].append({"step": "tools/list", "ok": found, "detail": f"{len(tools)} araç; yapılandırılan araç "
                             f"'{settings['tool']}' {'var' if found else 'yok (cmdb.mcp politikasında tool adını düzeltin)'}"})
        if found:
            table = str(c.body.get("table") or "cmdb_ci_server")[:80]
            source = McpTableSource(client, {**settings, "page_size": 1})
            sample = next(iter(source.table(table, ["sys_id", "name", "sys_updated_on"])), None)
            name = display(sample, "name") if isinstance(sample, dict) else None
            out["steps"].append({"step": "tools/call", "ok": True, "detail": f"{table}: " + (
                f"örnek kayıt alındı ({str(name)[:60]})" if sample else "araç çalıştı, kayıt dönmedi")})
    except (McpError, ServiceNowError) as exc:
        out["steps"].append({"step": "hata", "ok": False, "detail": str(exc)})
    finally:
        client.close()
    out["ok"] = len(out["steps"]) >= 3 and all(s["ok"] for s in out["steps"])
    audit.log(c.db, c.principal, "TEST", RUNS.name, None, {"mcp_host": out["url_host"], "ok": out["ok"]})
    return out


def push_route(c):
    """MCP itmesi (K-008 yolu): {"items": [{"sys_id", "name", "ci_class", ...}], "relations": [...]}."""
    if c.principal.role != "MACHINE":
        authz.require(c.principal, "admin")
    items, relations = c.body.get("items", []), c.body.get("relations", [])
    removed, complete = c.body.get("removed", []), c.body.get("complete", False)
    if not isinstance(items, list) or not isinstance(relations, list) or len(items) > 5000 or len(relations) > 20000:
        raise crud.Invalid("items (en çok 5000) ve relations (en çok 20000) liste olmalı")
    if not isinstance(removed, list) or len(removed) > 5000 or any(not isinstance(x, str) or not x.strip()
                                                                    for x in removed):
        raise crud.Invalid("removed: kaynakta kaldırılan CI'ların sys_id listesi olmalı (en çok 5000)")
    if not isinstance(complete, bool):
        raise crud.Invalid("complete true veya false olmalı")
    if complete and removed:
        raise crud.Invalid("complete ve removed birlikte gönderilmez: tam kümede kaldırılanlar kendiliğinden bulunur")
    started = utcnow()
    db = c.db
    db.lock("cmdb:sync")
    counts = {"created": 0, "updated": 0, "unchanged": 0, "stale": 0, "relations": 0, "requests": 0}
    errors = []
    companies = _company_lookup(db)
    for index, item in enumerate(items):
        if not isinstance(item, dict) or not isinstance(item.get("sys_id"), str) or not item["sys_id"].strip():
            errors.append({"index": index, "error": "sys_id gerekli"})
            continue
        company = companies.get(str(item.get("company") or "").strip().lower())
        try:
            with db.savepoint():
                upsert_ci(db, item["sys_id"].strip(), item, "mcp", company, started, counts)
        except (crud.Invalid, ValueError) as exc:
            errors.append({"index": index, "sys_id": item["sys_id"], "error": str(exc)[:200]})
    seen_relations = set()
    for rel in relations:
        rel_id = isinstance(rel, dict) and _relation(db, rel.get("parent"), rel.get("child"),
                                                     str(rel.get("type") or "İlişki"), rel.get("sys_id"), started, "mcp")
        if rel_id:
            seen_relations.add(rel_id)
            counts["relations"] += 1
    # K-057 (SDV-AN-32): kaldırılan CI silinmez, "eski" işaretlenir; yalnızca MCP ile gelmiş CI'lar etkilenir.
    pushed = {str(i["sys_id"]).strip() for i in items if isinstance(i, dict) and isinstance(i.get("sys_id"), str)}
    if complete and not errors:
        gone = [r["id"] for r in rows(db, "SELECT id, sys_id FROM tdr_cmdb_cis WHERE source='mcp' AND stale=0")
                if r["sys_id"] not in pushed]
    elif complete:
        gone = []
        errors.append({"error": "Hatalı öğe olduğu için tam küme işaretlemesi yapılmadı"})
    else:
        wanted = {x.strip() for x in removed} - pushed
        gone = [r["id"] for r in rows(db, "SELECT id, sys_id FROM tdr_cmdb_cis WHERE source='mcp' AND stale=0")
                if r["sys_id"] in wanted]
    for ci_id in gone:
        db.execute("UPDATE tdr_cmdb_cis SET stale=1 WHERE id=?", (ci_id,))
    counts["stale"] = len(gone)
    if complete and not errors:                                  # SDV-AN-33 (K-070): tam kümede görülmeyen ilişki
        _stale_relations(db, "mcp", seen_relations)
    status = "partial" if errors else "success"
    run_id = _record_run(db, started, status, "push", "mcp", c.principal.username, counts, errors, None)
    audit.log(db, c.principal, "SYNC", RUNS.name, run_id, {k: counts[k] for k in ("created", "updated", "stale")})
    evaluation = evaluate_rules(db, c.principal)
    return 201, {"run_id": run_id, "status": status, **counts, "errors": errors[:20], "rules": evaluation}


# ------------------------------------------------------------------ CI risk kuralları

def _hits(ci, rules, today):
    """CI'ın ihlal ettiği kurallar: {kural: açıklama}."""
    found = {}
    if ci["environment"] not in rules.get("environments", ["production"]) or ci["operational_status"] != "operational" \
            or ci["stale"]:
        return found
    for rule, field in (("os_eos", "os_eos_date"), ("app_eos", "eos_date")):
        cfg = rules.get(rule, {})
        if cfg.get("enabled") and ci["ci_class"] in cfg.get("classes", []) and ci[field]:
            end = date.fromisoformat(str(ci[field])[:10])
            if end <= today + timedelta(days=int(cfg.get("warning_days", 0))):
                what = f"{ci['os']} {ci['os_version'] or ''}".strip() if rule == "os_eos" else \
                    f"{ci['vendor'] or ''} {ci['version'] or ''}".strip() or ci["name"]
                found[rule] = f"{what}: destek bitişi {end.isoformat()}" + (" (geçti)" if end < today else " (yaklaşıyor)")
    cfg = rules.get("patch", {})
    if cfg.get("enabled") and ci["ci_class"] in cfg.get("classes", []):
        missing = ci["missing_critical_patches"] or 0
        age = (today - date.fromisoformat(str(ci["last_patch_date"])[:10])).days if ci["last_patch_date"] else None
        if missing > 0 or (age is not None and age > int(cfg.get("max_days", 35))):
            parts = [f"{missing} kritik yama eksik"] if missing else []
            if age is not None and age > int(cfg.get("max_days", 35)):
                parts.append(f"son yama {age} gün önce")
            found["patch"] = ", ".join(parts)
    cfg = rules.get("uptime", {})
    if cfg.get("enabled") and ci["ci_class"] in cfg.get("classes", []) and ci["last_boot_at"]:
        boot = datetime.fromisoformat(str(ci["last_boot_at"]).replace("Z", "+00:00"))
        days = (datetime.now(timezone.utc) - boot).days
        if days > int(cfg.get("max_days", 100)):
            found["uptime"] = f"{days} gündür yeniden başlatılmadı"
    return found


RULE_DATA = {"os_eos": (("os_eos_date",), "işletim sistemi destek bitişi"),
             "app_eos": (("eos_date",), "ürün destek bitişi"),
             "patch": (("last_patch_date", "missing_critical_patches"), "son yama tarihi / eksik kritik yama"),
             "uptime": (("last_boot_at",), "son açılış")}


def data_gaps(ci, rules):
    """SDV-AN-39 (K-070): kural kapsamındaki CI'ın (ortam, çalışır durum, eski değil, sınıf) değerlendirilemeyen
    kuralları: gereken alan boşsa CI o kural için uyumlu sayılmaz, "veri eksik" sayılır. Dönüş: [(kural, açıklama)]."""
    if ci["environment"] not in rules.get("environments", ["production"]) or ci["operational_status"] != "operational" \
            or ci["stale"]:
        return []
    gaps = []
    for rule, (fields, label) in RULE_DATA.items():
        cfg = rules.get(rule, {})
        if cfg.get("enabled") and ci["ci_class"] in cfg.get("classes", []) and all(ci[f] in (None, "") for f in fields):
            gaps.append((rule, label))
    return gaps


def gap_items(db, rules=None):
    rules = rules or effective_rules(db)
    out = []
    for ci in rows(db, "SELECT * FROM tdr_cmdb_cis WHERE stale=0 AND operational_status='operational' ORDER BY name"):
        gaps = data_gaps(ci, rules)
        if gaps:
            out.append({"id": ci["id"], "code": ci["code"], "title": ci["name"],
                        "detail": "Eksik: " + ", ".join(label for _, label in gaps)})
    return out


def rule_risk_owner(db, rules):
    """Kural riskinin sahibi (RSK-AN-08, K-050): cmdb.rules risk_owner etkin bir kullanıcıysa o; değilse ilk etkin
    Yönetici (açıklamaya not düşülür; sağlık kontrolü politikayı listeler). Dönüş: (kullanıcı adı, açıklama eki)."""
    wanted = str(rules.get("risk_owner") or "").strip()
    username = people.lookup(db, wanted)[0] if wanted else None
    if username:
        return username, ""
    admins = authz.role_holders(db, ("ADMIN",))
    note = (f" Politikadaki risk sahibi («{wanted}») etkin bir kullanıcı değil" if wanted else
            " Politikada risk sahibi tanımlı değil") + "; risk Yöneticiye atandı, sahibini atayın."
    return (admins[0] if admins else wanted or "admin"), note


def effective_rules(db, stored=None):
    """Kurallar varsayılanla kural düzeyinde birleştirilir (K-057, SDV-AN-40): politikada yalnızca max_days yazılan
    kural enabled ve classes değerlerini varsayılandan alır, sessizce kapanmaz."""
    stored = policy(db, "cmdb.rules", {}) if stored is None else stored
    stored = stored if isinstance(stored, dict) else {}
    merged = {**DEFAULT_RULES, **stored}
    for key, default in DEFAULT_RULES.items():
        if isinstance(default, dict):
            merged[key] = {**default, **(stored.get(key) if isinstance(stored.get(key), dict) else {})}
    return merged


RULE_KEYS = {"enabled", "classes", "warning_days", "max_days", "likelihood"}


def _rules_shape(value):
    """cmdb.rules biçim denetimi: bilinen anahtarlar, bilinen CI sınıfları ve ortamlar, gün ve olasılık aralıkları."""
    if not isinstance(value, dict):
        raise crud.Invalid("Kurallar {\"environments\": [...], \"os_eos\": {...}, ...} biçiminde olmalı")
    unknown = set(value) - set(DEFAULT_RULES)
    if unknown:
        raise crud.Invalid("Bilinmeyen kural anahtarı: " + ", ".join(sorted(unknown)))
    envs = value.get("environments", DEFAULT_RULES["environments"])
    if not isinstance(envs, list) or not envs or any(e not in CIS.enums["environment"] for e in envs):
        raise crud.Invalid("environments: " + ", ".join(CIS.enums["environment"]) + " değerlerinden en az biri")
    for rule in ("os_eos", "app_eos", "patch", "uptime"):
        cfg = value.get(rule, {})
        if not isinstance(cfg, dict) or set(cfg) - RULE_KEYS:
            raise crud.Invalid(f"{rule}: yalnızca " + ", ".join(sorted(RULE_KEYS)) + " anahtarları yazılır")
        if "enabled" in cfg and not isinstance(cfg["enabled"], bool):
            raise crud.Invalid(f"{rule}.enabled true veya false olmalı")
        if "classes" in cfg and (not isinstance(cfg["classes"], list) or any(c not in CLASSES for c in cfg["classes"])):
            raise crud.Invalid(f"{rule}.classes: " + ", ".join(CLASSES) + " sınıflarından oluşan liste olmalı")
        for key, top in (("warning_days", 730), ("max_days", 3650)):
            if key in cfg and (type(cfg[key]) is not int or not 0 <= cfg[key] <= top):
                raise crud.Invalid(f"{rule}.{key} 0–{top} arasında tamsayı olmalı")
        if "likelihood" in cfg and (type(cfg["likelihood"]) is not int or not 1 <= cfg["likelihood"] <= 5):
            raise crud.Invalid(f"{rule}.likelihood 1–5 arasında tamsayı olmalı")
    if not isinstance(value.get("risk_owner", ""), str):
        raise crud.Invalid("risk_owner kullanıcı adı (metin) olmalı")


POLICY_RULES["cmdb.rules"] = _rules_shape


def _full_days_check(value):
    if type(value) is not int or not 1 <= value <= 90:
        raise crud.Invalid("Tam senkron aralığı 1–90 gün arasında tamsayı olmalı")


POLICY_RULES["cmdb.full_sync_days"] = _full_days_check


def full_sync_due(db, channel):
    """Gece görevinin tam senkron yapıp yapmayacağı (K-057, SDV-AN-31): kanalda son başarılı tam senkron
    `cmdb.full_sync_days` (varsayılan 7) günden eskiyse veya hiç yoksa."""
    days = int(policy(db, "cmdb.full_sync_days", 7))
    last = one(db, "SELECT MAX(started_at) AS at FROM tdr_cmdb_sync_runs WHERE source=? AND mode='full' AND "
                   "status='success'", (channel,))
    if not last or not last["at"]:
        return True
    at = datetime.fromisoformat(str(last["at"]).replace("Z", "+00:00"))
    at = at if at.tzinfo else at.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc) - at >= timedelta(days=days)


def _rules_check(db, value):
    owner = str((value or {}).get("risk_owner") or "").strip() if isinstance(value, dict) else ""
    if owner and not people.lookup(db, owner)[0]:
        raise crud.Invalid(f"risk_owner: «{owner}» etkin bir platform kullanıcısı değil; kullanıcı adı yazın "
                           "(boş bırakılırsa kural riskleri Yöneticiye atanır)")


POLICY_DB_RULES["cmdb.rules"] = _rules_check


def evaluate_rules(db, principal):
    """Tüm CI'ları kurallara göre değerlendirir; maruziyetleri ve şirket bazındaki kurumsal riskleri günceller."""
    from .risks import base_ref, origin_risk, recurrence_ref, signal_recurred
    rules = effective_rules(db)
    today, now = date.today(), utcnow()
    risks_res = RESOURCES["supplier_risks"]
    opened = resolved = 0
    open_by_key = {}
    for ci in rows(db, "SELECT * FROM tdr_cmdb_cis"):
        hits = _hits(ci, rules, today)
        existing = {e["rule"]: e for e in rows(db, "SELECT * FROM tdr_ci_exposures WHERE ci_id=?", (ci["id"],))}
        for rule, detail in hits.items():
            row = existing.get(rule)
            if row is None:
                db.execute("INSERT INTO tdr_ci_exposures (ci_id, rule, status, detail, detected_at, last_checked_at) "
                           "VALUES (?,?,'open',?,?,?)", (ci["id"], rule, detail, now, now))
                opened += 1
            elif row["status"] == "resolved":
                db.execute("UPDATE tdr_ci_exposures SET status='open', detail=?, detected_at=?, resolved_at=NULL, "
                           "last_checked_at=? WHERE id=?", (detail, now, now, row["id"]))
                opened += 1
            else:
                db.execute("UPDATE tdr_ci_exposures SET detail=?, last_checked_at=? WHERE id=?", (detail, now, row["id"]))
            open_by_key.setdefault((rule, ci["company_id"]), []).append(ci)
        for rule, row in existing.items():
            if rule not in hits and row["status"] == "open":
                db.execute("UPDATE tdr_ci_exposures SET status='resolved', resolved_at=?, last_checked_at=? WHERE id=?",
                           (now, now, row["id"]))
                resolved += 1
    created = 0
    for (rule, company_id), cis in open_by_key.items():
        if company_id is None:
            continue                                   # şirketi eşlenmemiş CI risk açmaz; sağlık kontrolünde görünür
        ref = f"cmdb:{rule}:{company_id}"
        risk = origin_risk(db, ref)
        ids = {ci["id"] for ci in cis}
        closed = None
        if risk is not None and risk["status"] == "closed":
            # RSK-AN-13: kapatılmış risk yeniden kullanılmaz. Kapanıştan sonra yeniden tespit edilen CI varsa yeni
            # risk açılır ve eski riskin sahibine bildirilir; yoksa kapalı riskin CI bağları olduğu gibi kalır.
            since = risk["closed_at"] or risk["updated_at"] or risk["created_at"]
            fresh = one(db, f"SELECT COUNT(*) AS n FROM tdr_ci_exposures WHERE rule=? AND status='open' AND "
                            f"detected_at > ? AND ci_id IN ({','.join('?' * len(ids))})", (rule, since, *ids))["n"]
            if not fresh:
                continue
            closed, risk = risk, None
        if risk is None:
            title, category, cause, event, consequence = RULE_TEXT[rule]
            company = one(db, "SELECT name FROM tdr_companies WHERE id=?", (company_id,))
            impact = max(IMPACT_BY_CRITICALITY.get(ci["business_criticality"], 3) for ci in cis)
            owner, fallback = rule_risk_owner(db, rules)
            risk_id = crud.insert(db, risks_res, {
                "title": f"{title} — {company['name']}"[:300], "category": category, "company_id": company_id,
                "owner": owner, "likelihood": int(rules.get(rule, {}).get(
                    "likelihood", 3)), "impact": impact, "cause": cause, "risk_event": event,
                "consequence": consequence, "origin_ref": recurrence_ref(db, ref), "impact_area": "operational",
                "entity_name": "CMDB konfigürasyon öğeleri (etkilenen CI listesi riske bağlı)",
                "review_date": (today + timedelta(days=30)).isoformat(),
                "description": "CMDB kuralıyla açıldı; etkilenen CI listesi CMDB senkronuyla güncellenir. Puanı risk "
                               "sahibi değerlendirir." + (f" Kural, kapatılmış {closed['code']} riskinden sonra "
                                                         "yeniden tetiklendi." if closed else "") + fallback})
            audit.log(db, principal, "CREATE", risks_res.name, risk_id, {"origin_ref": ref})
            if closed:
                signal_recurred(db, closed, risk_id, principal, "CMDB kuralı kapanıştan sonra yeniden tetiklendi.")
            _exposure_notice(db, risk_id, rule, cis, new=True)
            risk = {"id": risk_id}
            created += 1
            fresh_risk = True
        else:
            fresh_risk = False
        linked = {r["ci_id"] for r in rows(db, "SELECT ci_id FROM tdr_risk_cis WHERE risk_id=? AND link_source='rule'",
                                           (risk["id"],))}
        added = [ci for ci in cis if ci["id"] not in linked]
        if added and not fresh_risk:
            _exposure_notice(db, risk["id"], rule, added, new=False)
            _criticality_check(db, risk["id"], rule, added, linked, principal)
        for ci_id in ids - linked:
            db.execute("INSERT INTO tdr_risk_cis (risk_id, ci_id, link_source) VALUES (?,?,'rule') ON CONFLICT DO NOTHING",
                       (risk["id"], ci_id))
        for ci_id in linked - ids:
            db.execute("DELETE FROM tdr_risk_cis WHERE risk_id=? AND ci_id=? AND link_source='rule'", (risk["id"], ci_id))
        db.execute(f"UPDATE tdr_ci_exposures SET risk_id=? WHERE rule=? AND status='open' AND ci_id IN "
                   f"({','.join('?' * len(ids))})", (risk["id"], rule, *ids))
    for risk in rows(db, "SELECT id, origin_ref FROM tdr_supplier_risks WHERE origin_ref LIKE 'cmdb:%' "
                         "AND status <> 'closed'"):
        _, rule, company = base_ref(risk["origin_ref"]).split(":")
        if (rule, int(company)) not in open_by_key:
            db.execute("DELETE FROM tdr_risk_cis WHERE risk_id=? AND link_source='rule'", (risk["id"],))
    return {"opened": opened, "resolved": resolved, "risks_created": created,
            "open": one(db, "SELECT COUNT(*) AS n FROM tdr_ci_exposures WHERE status='open'")["n"]}


def _exposure_notice(db, risk_id, rule, cis, new):
    """SDV-AN-41 (K-070): kural yeni risk açtığında veya açık kural riskine yeni CI eklendiğinde risk sahibine bildirim
    (günde bir kez; risk sahibi cmdb.rules risk_owner kullanıcısıdır, K-050)."""
    from .. import notify
    risk = one(db, "SELECT id, code, title, owner, status FROM tdr_supplier_risks WHERE id=?", (risk_id,))
    if not risk or not risk["owner"] or risk["status"] == "closed":
        return 0
    names = ", ".join(f"{c['code']} {c['name']}" for c in cis[:10]) + (f" ve {len(cis) - 10} CI daha" if len(cis) > 10 else "")
    label = RULE_TEXT[rule][0]
    subject = f"CMDB kuralı yeni risk açtı: {risk['code']}" if new else f"Riske yeni etkilenen CI eklendi: {risk['code']}"
    body = (f"{risk['code']} ({risk['title']}) — kural: {label}. " + ("Risk açıldı; olasılık ve etkiyi değerlendirin. "
            if new else "Yeni maruziyet riske bağlandı; değerlendirmeyi gözden geçirin. ") + f"Etkilenen CI: {names}.")
    return notify.enqueue(db, "cmdb.exposure", subject, body, users=[risk["owner"]],
                          link=f"#/r/supplier_risks/{risk_id}", object_type="supplier_risks", object_id=risk_id,
                          dedupe=f"cmdb.exposure:{risk_id}:{'new' if new else 'add'}:{date.today().isoformat()}")


def _criticality_check(db, risk_id, rule, added, linked, principal):
    """SDV-AN-43 (K-070): riske eklenen CI'ın kritikliği önceki etkilenen CI'lardan ve riskin kayıtlı etkisinden yüksekse
    risk "yeniden değerlendirilmeli" işaretlenir (etki önerisi güncellenir, puan değişmez; değerlendirme sahibindedir)."""
    from .risks import flag_reassessment
    risk = one(db, "SELECT id, impact FROM tdr_supplier_risks WHERE id=?", (risk_id,))
    before = [IMPACT_BY_CRITICALITY.get(r["business_criticality"], 3) for r in rows(
        db, f"SELECT business_criticality FROM tdr_cmdb_cis WHERE id IN ({','.join('?' * len(linked))})", tuple(linked))] \
        if linked else []
    top = max(added, key=lambda ci: IMPACT_BY_CRITICALITY.get(ci["business_criticality"], 3))
    suggested = IMPACT_BY_CRITICALITY.get(top["business_criticality"], 3)
    if suggested <= max(before or [0]) or suggested <= (risk["impact"] or 0):
        return False
    from ..labels import choice
    reason = (f"Etkilenen CI kritikliği arttı: {top['code']} {top['name']} "
              f"({choice('cmdb_cis', 'business_criticality', top['business_criticality'])}) riske eklendi; önerilen etki "
              f"{suggested}, kayıtlı etki {risk['impact']}")
    return flag_reassessment(db, risk_id, reason, principal, dedupe=f"cmdb.criticality:{risk_id}:{top['id']}")


def evaluate_route(c):
    authz.require_human(c.principal)
    authz.require(c.principal, "admin")
    result = evaluate_rules(c.db, c.principal)
    audit.log(c.db, c.principal, "EVALUATE", EXPOSURES.name, None, result)
    return result


# ------------------------------------------------------------------ bağlam ve durum

def ci_context(c):
    authz.check(c.principal, CIS, "read")
    ci = crud.get(c.db, CIS, c.params["id"])
    ci["parents"] = rows(c.db, """SELECT r.rel_type, r.id AS relation_id, r.source AS relation_source, r.stale AS
        relation_stale, r.note AS relation_note, p.id, p.code, p.name, p.ci_class FROM tdr_cmdb_relations r
        JOIN tdr_cmdb_cis p ON p.id=r.parent_id WHERE r.child_id=? AND r.active=1 ORDER BY r.stale, p.name""", (ci["id"],))
    ci["children"] = rows(c.db, """SELECT r.rel_type, r.id AS relation_id, r.source AS relation_source, r.stale AS
        relation_stale, r.note AS relation_note, ch.id, ch.code, ch.name, ch.ci_class FROM tdr_cmdb_relations r
        JOIN tdr_cmdb_cis ch ON ch.id=r.child_id WHERE r.parent_id=? AND r.active=1 ORDER BY r.stale, ch.name""",
                         (ci["id"],))
    ci["data_gaps"] = [{"rule": rule, "label": label} for rule, label in data_gaps(ci, effective_rules(c.db))]
    ci["exposures"] = rows(c.db, "SELECT * FROM tdr_ci_exposures WHERE ci_id=? ORDER BY status, rule", (ci["id"],))
    from .risks import visible_sql                         # RSK-AN-56 (K-075): gizli müşteri riski
    vis, vp = visible_sql(c.db, c.principal)
    ci["risks"] = rows(c.db, f"""SELECT r.id, r.code, r.title, r.status, r.risk_level, m.link_source
        FROM tdr_supplier_risks r JOIN tdr_risk_cis m ON m.risk_id=r.id WHERE m.ci_id=?{vis} ORDER BY r.code""",
                       (ci["id"], *vp))
    ci["bias"] = rows(c.db, """SELECT b.id, b.code, b.title, b.rto_hours, b.rpo_hours, b.criticality, b.status
        FROM tdr_bias b JOIN tdr_bia_applications a ON a.bia_id=b.id WHERE a.ci_id=? AND a.status='active'
        AND b.status NOT IN ('archived','superseded') ORDER BY b.code""", (ci["id"],)) \
        if c.app.enabled("continuity") else []
    return ci


def risk_links(c):
    """Riske elle CI bağlar (küme olarak). Kural bağlantıları korunur."""
    risks_res = RESOURCES["supplier_risks"]
    risk = crud.get(c.db, risks_res, c.params["id"])
    authz.check(c.principal, risks_res, "write")
    from .risks import require_visible
    require_visible(c.db, c.principal, risk["id"])           # RSK-AN-56 (K-075)
    crud.check_scope(c.db, risks_res, c.principal, risk)
    ids = c.body.get("ci_ids")
    if not isinstance(ids, list) or any(type(i) is not int for i in ids) or len(ids) > 500:
        raise crud.Invalid("ci_ids tam sayı listesi olmalı (en çok 500)")
    if ids and len(rows(c.db, f"SELECT id FROM tdr_cmdb_cis WHERE id IN ({','.join('?' * len(ids))})", ids)) \
            != len(set(ids)):
        raise crud.Invalid("Bulunamayan CI seçildi")
    c.db.execute("DELETE FROM tdr_risk_cis WHERE risk_id=? AND link_source='manual'", (risk["id"],))
    for ci_id in sorted(set(ids)):
        c.db.execute("INSERT INTO tdr_risk_cis (risk_id, ci_id, link_source) VALUES (?,?,'manual') ON CONFLICT DO NOTHING",
                     (risk["id"], ci_id))
    audit.log(c.db, c.principal, "LINK", risks_res.name, risk["id"], {"ci_ids": sorted(set(ids))})
    return {"risk_id": risk["id"], "cis": risk_cis(c.db, risk["id"])}


def risk_cis(db, risk_id):
    return rows(db, """SELECT ci.id, ci.code, ci.name, ci.ci_class, ci.environment, ci.business_criticality, ci.os,
        ci.os_version, m.link_source FROM tdr_cmdb_cis ci JOIN tdr_risk_cis m ON m.ci_id=ci.id WHERE m.risk_id=?
        ORDER BY ci.name""", (risk_id,))


def status(c):
    authz.check(c.principal, CIS, "read")
    cfg = effective(c.db, c.app)
    return {
        "servicenow": {"configured": bool(cfg.sn_instance), "instance": cfg.sn_instance or None,
                       "auth": "token" if cfg.sn_token_file or getattr(cfg, "sn_token", None) else
                       "basic" if cfg.sn_user else None},
        "mcp": {"configured": bool(cfg.sn_mcp_url), "host": urlparse(cfg.sn_mcp_url).netloc or None,
                "auth": "oauth" if cfg.sn_mcp_token_url else "token" if cfg.sn_mcp_url else None,
                "tool": mcp_settings(c.db)["tool"]},
        "channel": default_channel(cfg),
        "counts": rows(c.db, "SELECT ci_class AS key, COUNT(*) AS count FROM tdr_cmdb_cis WHERE stale=0 GROUP BY ci_class"),
        "total": one(c.db, "SELECT COUNT(*) AS n FROM tdr_cmdb_cis WHERE stale=0")["n"],
        "stale": one(c.db, "SELECT COUNT(*) AS n FROM tdr_cmdb_cis WHERE stale=1")["n"],
        "unmapped_company": one(c.db, "SELECT COUNT(*) AS n FROM tdr_cmdb_cis WHERE company_id IS NULL AND stale=0")["n"],
        "exposures": rows(c.db, "SELECT rule AS key, COUNT(*) AS count FROM tdr_ci_exposures WHERE status='open' "
                                "GROUP BY rule"),
        "last_runs": rows(c.db, "SELECT * FROM tdr_cmdb_sync_runs ORDER BY id DESC LIMIT 10")
        if c.principal.role in RUNS.read_roles else [],
        "rules": effective_rules(c.db),
        "full_sync_days": int(policy(c.db, "cmdb.full_sync_days", 7)),
        "last_full": one(c.db, "SELECT MAX(started_at) AS at FROM tdr_cmdb_sync_runs WHERE source=? AND mode='full' "
                               "AND status='success'", (default_channel(cfg),))["at"] if default_channel(cfg) else None,
        "data_gaps": len(gap_items(c.db)),                                     # SDV-AN-39 (K-070)
        "freshness": sync_freshness(c.db, c.app),                              # SDV-AN-37 (K-070)
        "stale_relations": one(c.db, "SELECT COUNT(*) AS n FROM tdr_cmdb_relations WHERE stale=1 AND active=1")["n"],
    }


def sync_freshness(db, app):
    """SDV-AN-37 (K-070): CMDB verisinin tazeliği. Kanal yapılandırılmışsa (Table API / MCP) veya hiç senkron / itme
    çalıştıysa izlenir: son başarılı çalıştırma cmdb.sync_max_age_days günden eskiyse veya son çalıştırma kısmen
    başarılı / başarısızsa sorun döner. Zamanlanmış işin izlenmesi (jobs.max_age_hours) ayrıca sürer; bu madde MCP
    itmesi gibi işe bağlı olmayan kanalı ve "kısmen başarılı" sonucu da kapsar."""
    days = int(policy(db, "cmdb.sync_max_age_days", 3))
    channel = default_channel(effective(db, app))
    last = one(db, "SELECT id, started_at, status, source, mode FROM tdr_cmdb_sync_runs ORDER BY id DESC LIMIT 1")
    if not channel and not last:
        return {"watched": False, "max_age_days": days, "problem": None}
    ok = one(db, "SELECT MAX(started_at) AS at FROM tdr_cmdb_sync_runs WHERE status='success'")["at"]
    problem = None
    if not ok:
        problem = "Hiç başarılı senkron yok"
    else:
        at = datetime.fromisoformat(str(ok).replace("Z", "+00:00"))
        at = at if at.tzinfo else at.replace(tzinfo=timezone.utc)
        age = (datetime.now(timezone.utc) - at).days
        if age >= days:
            problem = f"Son başarılı senkron {age} gün önce ({str(ok)[:10]}); sınır {days} gün"
    if last and last["status"] != "success" and not problem:
        problem = f"Son çalıştırma {'kısmen başarılı' if last['status'] == 'partial' else 'başarısız'} ({str(last['started_at'])[:16]})"
    return {"watched": True, "max_age_days": days, "last_success": ok, "last_status": last["status"] if last else None,
            "last_run_id": last["id"] if last else None, "problem": problem}


def health_checks(db, app, check, count):
    """K-070 (Bölüm 08) CMDB sağlık kontrolü maddeleri: senkron tazeliği (SDV-AN-37), kural verisi eksik CI
    (SDV-AN-39), eski işaretlenmiş ilişki (SDV-AN-33)."""
    fresh = sync_freshness(db, app)
    items = [{"id": fresh.get("last_run_id") or 0, "code": "CMDB", "title": "CMDB senkronu", "detail": fresh["problem"]}] \
        if fresh["problem"] else []
    out = [check("cmdb_sync_stale", "CMDB senkronu gecikti veya son çalıştırma sorunlu",
                 "CMDB verisi eskirse destek bitişi, yama ve açılış kuralları güncel olmayan veriyle çalışır; kaynakta "
                 "değişen risk görülmez. Sınır cmdb.sync_max_age_days parametresindedir; Yöneticiye günlük bildirim "
                 "gider (SDV-AN-37).", "high", items, "cmdb_sync_runs", link="cmdb",
                 population=1 if fresh["watched"] else 0)]
    rules = effective_rules(db)
    scope = [ci for ci in rows(db, "SELECT * FROM tdr_cmdb_cis WHERE stale=0 AND operational_status='operational'")
             if ci["environment"] in rules.get("environments", ["production"])]
    out.append(check("cis_rule_data_missing", "Kural verisi eksik CI'lar",
                     "Destek bitişi, yama veya son açılış alanı boş olan CI kural dışında kalır ve uyumlu görünür. "
                     "Alanı kaynakta (ServiceNow) doldurun veya eşlemeyi (cmdb.servicenow) düzeltin (SDV-AN-39).",
                     "medium", gap_items(db, rules), "cmdb_cis", population=len(scope)))
    stale = rows(db, """SELECT p.id, p.code, p.name AS title, r.rel_type, ch.code AS child_code FROM tdr_cmdb_relations r
        JOIN tdr_cmdb_cis p ON p.id=r.parent_id JOIN tdr_cmdb_cis ch ON ch.id=r.child_id WHERE r.stale=1 AND r.active=1
        ORDER BY p.name""")
    out.append(check("cmdb_relations_stale", "Kaynakta artık görülmeyen CI ilişkileri",
                     "Tam senkronda kaynakta görülmeyen ilişki silinmez, eski işaretlenir; bağımlılık ve BİA analizinde "
                     "yanıltmaması için ServiceNow'daki durumu doğrulayın (SDV-AN-33).", "low",
                     [{"id": r["id"], "code": r["code"], "title": r["title"], "detail": f"{r['rel_type']} → {r['child_code']}"}
                      for r in stale], "cmdb_cis",
                     population=count(db, "SELECT COUNT(*) AS n FROM tdr_cmdb_relations WHERE active=1 AND source<>'manual'")))
    return out


@reminder
def sync_reminders(db, app):
    """SDV-AN-37 (K-070): CMDB senkronu gecikti veya son çalıştırma sorunlu: Yöneticilere günde bir bildirim."""
    from .. import notify
    from .operations import admins
    if not app.enabled(M):
        return 0
    fresh = sync_freshness(db, app)
    if not fresh["problem"]:
        return 0
    users = admins(db)
    if not users:
        return 0
    return notify.enqueue(db, "cmdb.sync_stale", "CMDB senkronu gecikti veya sorunlu",
                          f"{fresh['problem']}. CMDB Panosu'ndan son çalıştırmaların hatalarına bakın; bağlantı ve kimlik "
                          "bilgisini sınayın. Veri eskidikçe CI risk kuralları güncel olmayan veriyle çalışır.",
                          users=users, link="#/cmdb", object_type="cmdb_sync_runs",
                          dedupe=f"cmdb.sync_stale:{date.today().isoformat()}")


def register(app):
    app.route("GET", API + "/cmdb/status", status)
    app.route("POST", API + "/cmdb/sync", sync_route)
    app.route("POST", API + "/cmdb/mcp/test", mcp_test)
    app.route("POST", API + "/cmdb/cis/bulk", push_route, max_body=8 * 1024 * 1024)
    app.route("POST", API + "/cmdb/evaluate", evaluate_route)
    app.route("GET", API + "/cmdb_cis/{id}/context", ci_context)
    app.route("POST", API + "/supplier_risks/{id}/cis", risk_links)


DEFAULT_POLICIES = (
    ("cmdb.servicenow", DEFAULT_MAPPING, "ServiceNow CMDB tablo ve alan eşlemesi. u_ ile başlayan alanlar kurumunuzun "
                                         "özel alan adlarıyla değiştirilmelidir."),
    ("cmdb.rules", DEFAULT_RULES, "CI risk kuralları: ortamlar, sınıflar, gün sınırları, önerilen olasılık, risk sahibi "
                                  "(risk_owner: kullanıcı adı; boşsa ilk etkin Yönetici)"),
    ("cmdb.full_sync_days", 7, "Gece CMDB senkronu artımlıdır; son başarılı tam senkron bu kadar günden eskiyse tam "
                               "senkron yapılır ve ServiceNow'da görülmeyen (emekliye ayrılan) CI'lar \"eski\" "
                               "işaretlenir (1–90 gün)."),
    ("cmdb.sync_max_age_days", 3, "Son başarılı CMDB senkronu (Table API, MCP aracı veya MCP itmesi) bu kadar günden "
                                  "eskiyse ya da son çalıştırma kısmen başarılı / başarısızsa sağlık kontrolünde görünür ve "
                                  "Yöneticilere günde bir bildirim gider (1–30 gün; SDV-AN-37)."),
    ("cmdb.mcp", MCP_DEFAULTS, "ServiceNow MCP sunucusu (K-021): CMDB tablosu okuyan aracın adı (tool), argüman şablonu "
                       "({table}, {query}, {fields}, {fields_list}, {limit}, {offset}), kayıt yolu (records_path) ve sayfa "
                       "boyutu (page_size). Boşsa varsayılan: query_table aracı. CMDB Panosu'ndaki 'MCP bağlantısını sına' "
                       "sunucudaki araçları ve parametrelerini listeler."),
)


LEGACY_WARNING_DAYS = 0       # SDV-AN-42 öncesi varsayılan


def seed(db):
    for code, value_, description in DEFAULT_POLICIES:
        db.execute("INSERT INTO tdr_policies (code, value_json, description) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                   (code, json.dumps(value_, ensure_ascii=False), description))
    # SDV-AN-42 (K-070): kurulumda yazılmış ve hiç değiştirilmemiş kural politikasında destek bitişi uyarısı 0 → 90 gün.
    # Yöneticinin kaydettiği değere (updated_at dolu) dokunulmaz.
    stored = one(db, "SELECT id, value_json FROM tdr_policies WHERE code='cmdb.rules' AND updated_at IS NULL")
    if stored:
        value_ = json.loads(stored["value_json"])
        legacy = {**DEFAULT_RULES, "os_eos": {**DEFAULT_RULES["os_eos"], "warning_days": LEGACY_WARNING_DAYS},
                  "app_eos": {**DEFAULT_RULES["app_eos"], "warning_days": LEGACY_WARNING_DAYS}}
        if value_ == legacy:
            db.execute("UPDATE tdr_policies SET value_json=? WHERE id=?",
                       (json.dumps(DEFAULT_RULES, ensure_ascii=False), stored["id"]))
    # SDV-AN-33 (K-070): kaynağı tutulmadan önce gelmiş ilişkiler CI'ın kaynağını alır
    db.execute("UPDATE tdr_cmdb_relations SET source=(SELECT c.source FROM tdr_cmdb_cis c WHERE c.id=parent_id) "
               "WHERE source IS NULL")


def _mapping_rule(value):
    """`cmdb.servicenow` eşlemesi (PLT-AN-20, K-062): senkronun okuduğu şekil; verilmeyen anahtar varsayılandan gelir."""
    import re
    keys = {"tables", "query", "fields", "values", "relations", "page_size"}
    if not isinstance(value, dict) or set(value) - keys:
        raise crud.Invalid("Eşleme sözlük olmalı; anahtarlar: " + ", ".join(sorted(keys)))
    name = re.compile(r"[a-z0-9_]{1,80}")
    tables = value.get("tables", DEFAULT_MAPPING["tables"])
    if not isinstance(tables, list) or not tables or any(
            not isinstance(t, dict) or set(t) != {"table", "ci_class"} or not isinstance(t["table"], str)
            or not name.fullmatch(t["table"]) or t["ci_class"] not in CLASSES for t in tables):
        raise crud.Invalid("tables: [{\"table\": \"cmdb_ci_server\", \"ci_class\": \"server\"}] biçiminde en az bir tablo; "
                           "ci_class: " + ", ".join(CLASSES))
    if not isinstance(value.get("query", ""), str) or len(value.get("query", "")) > 2000:
        raise crud.Invalid("query: en çok 2000 karakter ServiceNow sorgusu olmalı")
    fields = value.get("fields", {})
    if not isinstance(fields, dict) or set(fields) - set(CIS.fields) - {"company"} or any(
            not isinstance(v, str) or not name.fullmatch(v) for v in fields.values()):
        raise crud.Invalid("fields: CI alanı → ServiceNow alan adı eşlemesi olmalı")
    values = value.get("values", {})
    if not isinstance(values, dict) or set(values) - set(CIS.fields) or any(
            not isinstance(m, dict) or any(not isinstance(k, str) or not isinstance(v, str) for k, v in m.items())
            for m in values.values()):
        raise crud.Invalid("values: alan → {ServiceNow değeri: portal değeri} eşlemesi olmalı")
    relations = value.get("relations", DEFAULT_MAPPING["relations"])
    if not isinstance(relations, dict) or set(relations) != {"table", "types"} or not isinstance(relations["table"], str) \
            or not name.fullmatch(relations["table"]) or not isinstance(relations["types"], list) \
            or any(not isinstance(t, str) for t in relations["types"]):
        raise crud.Invalid("relations: {\"table\": \"cmdb_rel_ci\", \"types\": [\"Depends on::Used by\"]} biçiminde olmalı")
    size = value.get("page_size", 500)
    if type(size) is not int or not 1 <= size <= 1000:
        raise crud.Invalid("page_size 1–1000 arasında tamsayı olmalı")


def _mcp_rule(value):
    """`cmdb.mcp` ayarı (PLT-AN-20, K-062)."""
    import re
    keys = {"tool", "arguments", "records_path", "page_size"}
    if not isinstance(value, dict) or set(value) - keys:
        raise crud.Invalid("Değer sözlük olmalı; anahtarlar: " + ", ".join(sorted(keys)))
    if "tool" in value and (not isinstance(value["tool"], str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", value["tool"])):
        raise crud.Invalid("tool: MCP aracının adı (harf, rakam, _ . -) olmalı")
    if "arguments" in value and (not isinstance(value["arguments"], dict) or any(
            not isinstance(k, str) or isinstance(v, (dict, list)) for k, v in value["arguments"].items())):
        raise crud.Invalid("arguments: ad → değer şablonu sözlüğü olmalı (ör. {\"table_name\": \"{table}\"})")
    if "records_path" in value and (not isinstance(value["records_path"], str) or len(value["records_path"]) > 200):
        raise crud.Invalid("records_path: en çok 200 karakter metin olmalı")
    if "page_size" in value and (type(value["page_size"]) is not int or not 1 <= value["page_size"] <= 1000):
        raise crud.Invalid("page_size 1–1000 arasında tamsayı olmalı")


def _sync_age_rule(value):
    if type(value) is not int or not 1 <= value <= 30:
        raise crud.Invalid("CMDB senkron tazelik sınırı 1–30 gün arasında tamsayı olmalı")


POLICY_RULES.update({"cmdb.servicenow": _mapping_rule, "cmdb.mcp": _mcp_rule, "cmdb.sync_max_age_days": _sync_age_rule})
