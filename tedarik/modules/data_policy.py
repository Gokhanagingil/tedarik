"""Veri yönetişimi — kritiklik ve gizlilik tanımları, kayıt düzeyi terim bağı ve göstergeler (K-041).
`datagov` modülünün parçasıdır.

- Kritiklik seviyeleri: kurumun düzenlediği tanımlar (ad, sıra, tanım, ölçüt ve örnekler, zorunlu uygulamalar, gözden
  geçirme sıklığı, dayanak politika dokümanı). "Kritik veri öğesi" (CDE) işaretli seviye terime verilince terimin kritik
  işareti seviyeden gelir. "Kalite kuralı zorunlu" seviyedeki onaylı terimin kuralı yoksa sağlık kontrolünde listelenir.
  İlk kurulumda iyi pratiğe (DAMA-DMBOK kritik veri öğesi yaklaşımı, BCBS 239 ilkeleri) dayanan dört seviye önerilir.
- Gizlilik sınıfı tanımları: dört sabit sınıfın (Genel, İç, Gizli, Çok gizli) kurum tanımı, örnekleri, işleme kuralları ve
  dayanak politika dokümanı. Sınıf anahtarları sabittir (kurallar ve politikalar onlara bağlıdır); metinler düzenlenir.
- Kayıt düzeyi terim bağı (kayıt kümesi): terim bir tablonun tamamına değil belirli kayıtlarına karşılık geliyorsa (ör.
  "Kurumsal müşteri" = müşteri tablosunda hesap grubu Z001 veya Z002 olan kayıtlar; kod tablosunda her satır bir terim)
  en çok üç koşulla tanımlanır. Ham veri platforma gelmez; koşul kaynağın SQL diliyle gösterilir. Kod tabloları için
  "değer;terim" satırlarıyla toplu eşleme yapılır.
- Göstergeler: CMDB'ye göre katalog kapsaması, kataloglanmış ve sözlükle ilişkili veri kümesi (tablo) oranı, sözlüğe
  bağlı ve tanımlı kolon oranı, sahiplik, kritik terimlerde kalite kuralı kapsaması, onaylı terim oranı. Günlük
  zamanlanmış görevin yazdığı değiştirilemez anlık görüntü eğilimi verir (K-058); hedefler ve CMDB sınıfları politikadadır.
"""
import json
import re
from datetime import date, timedelta

from .. import audit, auth as authz, crud, dq_sql, notify
from ..db import fold, one, rows, utcnow
from ..http import API
from ..labels import CHOICES
from ..schema import Resource, fk
from . import reminder
from .core import POLICY_RULES, policy
from .datagov import CLASSES, EFF_OWNER, EFF_STEWARD, EFFECTIVE, M, TABLES, TERMS, _me, _table_units, _today, _writable

OPERATORS = ("in", "not_in", "between", "prefix", "empty", "not_empty")
KPI_KEYS_ALL = ("catalog_coverage", "cataloged_tables", "linked_tables", "linked_columns", "documented_columns", "owned_tables",
                "stewarded_tables", "critical_dq", "approved_terms")
DOMAIN_KPIS = ("cataloged_tables", "linked_tables", "owned_tables", "stewarded_tables")   # K-071 (VY-AN-46)
NEEDS_VALUES = {"in": 1, "not_in": 1, "between": 2, "prefix": 1}
MAX_CONDITIONS = 3
MAX_VALUES = 500
MAX_VALUE_LENGTH = 200
CI_CLASSES = ("business_app", "application", "server", "database", "network", "cloud", "other")

LEVELS = Resource("data_criticality_levels", "Kritiklik Seviyeleri", {
    "name": "TEXT NOT NULL UNIQUE", "position": "INTEGER NOT NULL", "definition": "TEXT NOT NULL", "criteria": "TEXT",
    "requirements": "TEXT", "cde": "INTEGER NOT NULL DEFAULT 0", "dq_required": "INTEGER NOT NULL DEFAULT 0",
    "review_months": "INTEGER", "document_id": fk("documents", False), "active": "INTEGER NOT NULL DEFAULT 1",
    "questions": "TEXT",                                     # K-071 (VY-AN-20): seviye seçim soruları, satır başına bir soru
    "pending_json": "TEXT", "pending_by": "TEXT", "pending_note": "TEXT", "pending_at": "TIMESTAMP",
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, write="manage", search=("name", "definition"),
    readonly=("pending_json", "pending_by", "pending_note", "pending_at"))

CLASS_DEFS = Resource("data_classification_levels", "Gizlilik Sınıfı Tanımları", {
    "classification": "TEXT NOT NULL UNIQUE", "definition": "TEXT NOT NULL", "examples": "TEXT", "handling": "TEXT",
    "document_id": fk("documents", False), "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, write="manage", api=("list", "get", "update"), readonly=("classification",),
    search=("classification", "definition"), enums={"classification": CLASSES})

RECORD_SETS = Resource("term_record_sets", "Kayıt Düzeyi Terim Bağları", {
    "code": "TEXT UNIQUE", "term_id": fk("glossary_terms"), "table_id": fk("data_tables"),
    "conditions_json": "TEXT NOT NULL", "summary": "TEXT", "description": "TEXT",
    "status": "TEXT NOT NULL DEFAULT 'active'", "created_by": "TEXT", "created_at": "TIMESTAMP NOT NULL",
    "updated_at": "TIMESTAMP",
    "matched_count": "INTEGER", "matched_at": "TIMESTAMP"},   # K-071 (VY-AN-22): toplayıcının saydığı eşleşen kayıt
    module=M, code_prefix="TKB", write="write", search=("code", "summary", "description"),
    readonly=("summary", "created_by", "matched_count", "matched_at"), enums={"status": ("active", "retired")}, indexes=(("term_id",), ("table_id",)))

SNAPSHOTS = Resource("datagov_kpi_snapshots", "Veri Yönetişimi Gösterge Geçmişi", {
    "day": "DATE NOT NULL", "kpi": "TEXT NOT NULL", "numerator": "INTEGER NOT NULL", "denominator": "INTEGER NOT NULL",
    "value": "REAL", "created_at": "TIMESTAMP NOT NULL"},
    module=M, api=("list",), immutable=True, unique=(("day", "kpi"),), search=("kpi",), enums={"kpi": KPI_KEYS_ALL})

# K-071 (VY-AN-46): veri kümesi göstergelerinin veri alanı kırılımı; sorumlu birim kendi alanının eğilimini izler
DOMAIN_SNAPSHOTS = Resource("datagov_domain_kpi_snapshots", "Veri Alanı Gösterge Geçmişi", {
    "day": "DATE NOT NULL", "domain_id": fk("data_domains"), "kpi": "TEXT NOT NULL", "numerator": "INTEGER NOT NULL",
    "denominator": "INTEGER NOT NULL", "value": "REAL", "created_at": "TIMESTAMP NOT NULL"},
    module=M, api=("list",), immutable=True, unique=(("day", "domain_id", "kpi"),), search=("kpi",),
    enums={"kpi": DOMAIN_KPIS})

# (anahtar, ad, açıklama) — sıra paneldeki sıradır
KPIS = (
    ("catalog_coverage", "Katalogdaki sistemler (CMDB)",
     "CMDB'de kullanımda olan üretim sistemlerinden (politikadaki sınıflar) veri kataloğunda kaynağı tanımlı olanların oranı."),
    ("cataloged_tables", "Kataloglanmış veri kümeleri",
     "İş adı veya açıklaması, veri sahibi ve gizlilik sınıfı belli veri kümelerinin (tablo, görünüm, varlık) oranı."),
    ("linked_tables", "Sözlükle ilişkili veri kümeleri",
     "Kendisi, bir kolonu veya belirli kayıtları onaylı bir sözlük terimine bağlı veri kümelerinin oranı."),
    ("linked_columns", "Sözlüğe bağlı kolonlar", "Onaylı bir sözlük terimine bağlı etkin kolonların oranı."),
    ("documented_columns", "Tanımlı kolonlar", "İş adı, iş açıklaması veya sözlük terimi olan etkin kolonların oranı."),
    ("owned_tables", "Sahibi belli veri kümeleri",
     "Doğrudan ya da veri alanından veya kaynaktan devralınan veri sahibi olan veri kümelerinin oranı."),
    ("stewarded_tables", "Veri yöneticisi atanmış veri kümeleri",
     "Doğrudan ya da veri alanından veya kaynaktan devralınan veri yöneticisi (steward) olan veri kümelerinin oranı."),
    ("critical_dq", "Kalite kuralı olan kritik terimler",
     "Kalite kuralı zorunlu kritiklik seviyesindeki onaylı terimlerden, kendisine veya bağlı kolonlarına etkin kalite "
     "kuralı tanımlı olanların oranı."),
    ("approved_terms", "Onaylı terimler", "Kullanımdaki (taslak, onayda, onaylı) terimlerden onaylı olanların oranı."),
)
KPI_KEYS = tuple(k for k, _, _ in KPIS)
assert KPI_KEYS == KPI_KEYS_ALL
DEFAULT_TARGETS = {"catalog_coverage": 90, "cataloged_tables": 80, "linked_tables": 70, "linked_columns": 60,
                   "documented_columns": 80, "owned_tables": 95, "stewarded_tables": 90, "critical_dq": 100,
                   "approved_terms": 90}
DEFAULT_POLICIES = {
    "datagov.kpi_targets": (DEFAULT_TARGETS, "Veri yönetişimi göstergelerinin hedefleri (%). Panelde hedefin altında kalan "
                                             "gösterge sarı veya kırmızı görünür."),
    "datagov.catalog_ci_classes": (["business_app", "application", "database"],
                                   "Katalog kapsamasında veri barındıran sistem sayılan CMDB sınıfları (üretim ortamında ve "
                                   "kullanımda olanlar)."),
    "datagov.kpi_domain_targets": ({}, "Veri alanına özel gösterge hedefleri (%): {\"alan kodu\": {\"gösterge\": hedef}}. "
                                       "Tanımlanmayan alan ve gösterge genel hedefi (datagov.kpi_targets) kullanır. "
                                       "Göstergeler: " + ", ".join(DOMAIN_KPIS) + " (K-071)."),
    "datagov.kpi_alert_users": ([], "Gösterge hedefin altına (kırmızı) düştüğünde bildirim alacak kullanıcı adları. Boş "
                                    "liste: Yönetici rolündeki kullanıcılar. Veri alanı göstergesi düşünce alanın sahibi ve "
                                    "veri yöneticisi de bilgilendirilir (K-071)."),
}
# K-071 (VY-AN-20): önerilen seviyelerin seçim soruları; "evet" yanıtı olan en kritik seviye önerilir
DEFAULT_QUESTIONS = {
    "Kritik": "Düzenleyici bir bildirimde veya denetlenen finansal raporda kullanılıyor mu?\n"
              "Hatası yaptırım, ciddi finansal kayıp veya itibar kaybı doğurabilir mi?\n"
              "Birden çok kritik süreç bu veriye dayanıyor mu?",
    "Yüksek": "Birden çok süreç veya sistem tarafından paylaşılıyor mu?\n"
              "Hatası müşteriyi etkiler, süreç kesintisine veya yeniden işe yol açar mı?",
    "Orta": "Tek bir süreçte operasyonel olarak kullanılıyor ve hatası olağan iş akışında düzeltilebiliyor mu?",
}

# İlk kurulumda önerilen seviyeler; kurum metinleri, sırayı ve zorunlulukları düzenler.
DEFAULT_LEVELS = (
    {"name": "Kritik", "position": 1, "cde": 1, "dq_required": 1, "review_months": 12,
     "definition": "Hatası veya kaybı düzenleyici raporlamayı, finansal tabloları, yasal yükümlülükleri ya da üst yönetim "
                   "kararlarını doğrudan etkileyen veri. Kurumun kritik veri öğeleridir (CDE).",
     "criteria": "Düzenleyici bildirimde veya denetlenen finansal raporda kullanılıyor; hatası yaptırım, ciddi finansal kayıp "
                 "veya itibar kaybı doğurabilir; birden çok kritik süreç bu veriye dayanıyor. Örnekler: müşteri kimlik "
                 "numarası, vergi kimlik numarası, hesap bakiyesi, fatura tutarı.",
     "requirements": "Onaylı tanım, terim sahibi ve veri yöneticisi zorunlu. Taşındığı kolonlar sözlüğe bağlanır ve en az "
                     "bir etkin veri kalitesi kuralı (tamlık, geçerlilik) bulunur. Soy kütüğü belgelenir. Tanım değişikliği "
                     "dört göz onayıyla yapılır. Yılda en az bir kez gözden geçirilir."},
    {"name": "Yüksek", "position": 2, "cde": 0, "dq_required": 1, "review_months": 12,
     "definition": "Temel iş süreçlerini, müşteri hizmetini veya birden çok sistemi etkileyen, paylaşılan ana veri ve işlem "
                   "verisi.",
     "criteria": "Birden çok süreç veya sistem tarafından paylaşılıyor; hatası süreç kesintisine, yeniden işe veya müşteri "
                 "şikâyetine yol açar. Örnekler: müşteri adresi, malzeme kodu, tedarikçi banka bilgisi, ödeme koşulu.",
     "requirements": "Onaylı tanım ve terim sahibi zorunlu. En az bir etkin veri kalitesi kuralı bulunur. Yılda bir kez "
                     "gözden geçirilir."},
    {"name": "Orta", "position": 3, "cde": 0, "dq_required": 0, "review_months": 24,
     "definition": "Tek bir süreç veya birim içinde kullanılan operasyonel veri; hatası yerel kalır ve olağan iş akışında "
                   "düzeltilebilir.",
     "criteria": "Tek süreçte kullanılıyor, başka sisteme aktarılmıyor; hatası sınırlı etki yaratır. Örnekler: sipariş notu, "
                 "iç talep açıklaması, vardiya planı.",
     "requirements": "Tanım ve sahip önerilir; kalite kuralı isteğe bağlıdır. İki yılda bir gözden geçirilir."},
    {"name": "Düşük", "position": 4, "cde": 0, "dq_required": 0, "review_months": 36,
     "definition": "Bilgi amaçlı, türetilmiş veya geçici veri; hatası iş sonucunu etkilemez.",
     "criteria": "Kolaylık için türetilmiş, yeniden üretilebilir veya geçici. Örnekler: ekran sıralama alanı, geçici aktarım "
                 "tablosu, teknik zaman damgası.",
     "requirements": "Tanım yeterlidir; ek zorunluluk yoktur."},
)
DEFAULT_CLASSES = {
    "public": ("Kamuya açık olan veya açıklanması kuruma zarar vermeyen bilgi.",
               "Web sitesindeki ürün bilgileri, basın bültenleri, yayımlanmış fiyat listeleri.",
               "Erişim kısıtı yoktur. Değiştirme yetkiye bağlıdır (bütünlük korunur)."),
    "internal": ("Çalışanların iş gereği erişebildiği, dışarıya açıklanması sınırlı zarar doğurabilecek bilgi.",
                 "İç prosedürler, organizasyon şeması, iç duyurular, ürün ve malzeme kodları.",
                 "Çalışanlar ve gizlilik taahhüdü vermiş tedarikçiler erişir. Kurum dışına paylaşım birim yöneticisinin "
                 "onayıyla yapılır."),
    "confidential": ("Yetkisiz açıklanması kuruma, müşterilere veya çalışanlara önemli zarar verebilecek bilgi. Kişisel veri "
                     "en az bu sınıftadır.",
                     "Müşteri ve çalışan kişisel verileri, sözleşmeler, açıklanmamış finansal sonuçlar, tedarikçi fiyatları.",
                     "Rol bazlı ve iş gereğine (bilmesi gereken) göre erişim. İletimde ve saklamada şifreleme. Test ortamına "
                     "maskelenerek aktarılır. Paylaşım veri sahibinin onayıyla yapılır; imha kayıt altına alınır."),
    "restricted": ("Yetkisiz açıklanması ağır yasal, finansal veya itibar zararı doğuracak en hassas bilgi. Özel nitelikli "
                   "kişisel veri bu sınıftadır.",
                   "Sağlık ve biyometrik veri, kart numaraları, kimlik doğrulama sırları, birleşme ve satın alma bilgileri.",
                   "Adıyla belirlenmiş kişiler erişir; erişim periyodik gözden geçirilir ve kaydedilir. Güçlü şifreleme; "
                   "anonimleştirilmeden üretim dışına aktarılmaz. Yazdırma ve dışa aktarma kısıtlıdır; ihlal şüphesi hemen "
                   "bildirilir."),
}


# ------------------------------------------------------------------ politika doğrulayıcıları

def _check_targets(value):
    if not isinstance(value, dict) or set(value) - set(KPI_KEYS) or any(
            isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 100 for v in value.values()):
        raise crud.Invalid("Hedefler {gösterge: 0–100} biçiminde olmalı. Göstergeler: " + ", ".join(KPI_KEYS))


def _check_ci_classes(value):
    if not isinstance(value, list) or not value or any(v not in CI_CLASSES for v in value):
        raise crud.Invalid("CMDB sınıfları listesi: " + ", ".join(CI_CLASSES))


def _check_domain_targets(value):
    if not isinstance(value, dict) or any(not isinstance(k, str) or not k.strip() or not isinstance(v, dict) for k, v in value.items()):
        raise crud.Invalid("Alan hedefleri {\"alan kodu\": {\"gösterge\": 0–100}} biçiminde olmalı")
    for targets in value.values():
        if set(targets) - set(DOMAIN_KPIS) or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 100
                                                 for v in targets.values()):
            raise crud.Invalid("Alan hedefleri 0–100 arasında olmalı. Göstergeler: " + ", ".join(DOMAIN_KPIS))


def _check_users(value):
    if not isinstance(value, list) or len(value) > 50 or any(not isinstance(v, str) or not v.strip() or len(v) > 200
                                                             for v in value):
        raise crud.Invalid("Kullanıcı adları listesi olmalı (en çok 50); boş liste Yönetici rolünü kullanır")


POLICY_RULES.update({"datagov.kpi_targets": _check_targets, "datagov.catalog_ci_classes": _check_ci_classes,
                     "datagov.kpi_domain_targets": _check_domain_targets, "datagov.kpi_alert_users": _check_users})


# ------------------------------------------------------------------ kritiklik seviyesi kuralları

GOVERNED = ("cde", "dq_required", "review_months")    # kullanımda terimi olan seviyede dört gözle değişir (K-058)
GOVERNED_LABELS = {"cde": "Kritik veri öğesi (CDE)", "dq_required": "Kalite kuralı zorunlu",
                   "review_months": "Gözden geçirme sıklığı (ay)"}


def _norm(field, value):
    if field == "review_months":
        return None if value in (None, "") else int(value)
    return 1 if value in (True, 1, "1", "true") else 0


def _governed_changes(current, data):
    return {f: _norm(f, data[f]) for f in GOVERNED if f in data and _norm(f, data[f]) != _norm(f, current.get(f))}


def _terms_in_use(db, level_id):
    return one(db, """SELECT COUNT(*) AS n, SUM(CASE WHEN status='approved' THEN 1 ELSE 0 END) AS approved
        FROM tdr_glossary_terms WHERE criticality_id=? AND status<>'retired'""", (level_id,))


def _level_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    if merged.get("position") is not None and not 1 <= int(merged["position"]) <= 20:
        raise crud.Invalid("Sıra 1 ile 20 arasında olmalı (1 en kritik)")
    if merged.get("review_months") is not None and not 1 <= int(merged["review_months"]) <= 120:
        raise crud.Invalid("Gözden geçirme sıklığı 1–120 ay olmalı")
    if current and "active" in data and not data["active"] and current["active"]:
        used = _terms_in_use(db, current["id"])["n"]
        if used:
            raise crud.Invalid(f"Bu seviyede {used} terim var; önce terimleri başka seviyeye taşıyın")
    changed = _governed_changes(current, data) if current else {}
    if changed:
        if current.get("pending_json"):
            raise crud.Conflict("Bu seviyede onay bekleyen bir değişiklik var; önce onu sonuçlandırın")
        used = _terms_in_use(db, current["id"])["n"]
        if used:
            raise crud.Invalid(f"Bu seviyede {used} terim var: CDE işareti, kalite kuralı zorunluluğu ve gözden geçirme "
                               "sıklığı dört gözle değişir. 'Değişiklik öner' ile onaya gönderin")
        if "cde" in changed:     # kullanımda terim yok; kullanım dışı terimlerin işareti seviyeyi izler
            db.execute("UPDATE tdr_glossary_terms SET is_critical=? WHERE criticality_id=?", (changed["cde"], current["id"]))


LEVELS.before_save = _level_rules


def level_questions(level):
    """Seviyenin seçim soruları (satır başına bir). Boşsa önerilen seviye adlarında öneri soruları kullanılır."""
    text = level.get("questions")
    if text is None:
        text = DEFAULT_QUESTIONS.get(level.get("name"), "")
    return [q.strip() for q in str(text or "").splitlines() if q.strip()][:12]


def criticality_suggest(c):
    """K-071 (VY-AN-20): seviye soruları yanıtlanır; "evet" denen soruların en kritik seviyesi önerilir. Hiçbirine evet
    denmezse en düşük etkin seviye önerilir. Öneri bağlayıcı değildir; seçim terim formunda değiştirilebilir."""
    authz.check(c.principal, TERMS, "read")
    answers = c.body.get("answers")
    answers = {} if answers is None else answers
    if not isinstance(answers, dict):
        raise crud.Invalid("Yanıtlar {seviye kimliği: [evet denen soru sıraları]} biçiminde olmalı")
    levels = rows(c.db, "SELECT * FROM tdr_data_criticality_levels WHERE active=1 ORDER BY position, name")
    if not levels:
        raise crud.Conflict("Etkin kritiklik seviyesi yok")
    for level in levels:
        questions = level_questions(level)
        picked = answers.get(str(level["id"])) or []
        if not isinstance(picked, list):
            raise crud.Invalid("Yanıtlar liste olmalı")
        reasons = [questions[i] for i in picked if isinstance(i, int) and 0 <= i < len(questions)]
        if reasons:
            return {"level": {"id": level["id"], "name": level["name"], "position": level["position"]}, "reasons": reasons}
    low = levels[-1]
    return {"level": {"id": low["id"], "name": low["name"], "position": low["position"]}, "reasons": []}


def level_of(db, level_id):
    return one(db, "SELECT * FROM tdr_data_criticality_levels WHERE id=?", (level_id,)) if level_id else None


def _level_view(db, level, principal=None):
    """Seviye ve bekleyen önerisi: değişiklikler (eski → yeni), etkilenen terimler, karar verebilir mi."""
    use = _terms_in_use(db, level["id"])
    out = {**level, "terms": use["n"], "approved_terms": use["approved"] or 0, "pending": None,
           "question_list": level_questions(level)}
    if level.get("pending_json"):
        changes = json.loads(level["pending_json"])
        out["pending"] = {
            "changes": [{"field": f, "label": GOVERNED_LABELS[f], "old": _norm(f, level.get(f)), "new": v}
                        for f, v in changes.items() if f in GOVERNED],
            "by": level["pending_by"], "note": level["pending_note"], "at": level["pending_at"],
            "can_decide": bool(principal) and principal.auth_type not in ("api_key", "collector")
                          and principal.can("manage") and level["pending_by"] not in _me(principal),
            "can_withdraw": bool(principal) and level["pending_by"] in _me(principal)}
    return out


def level_propose(c):
    """CDE işareti, kalite kuralı zorunluluğu veya gözden geçirme sıklığı değişikliğini onaya gönderir (K-058)."""
    authz.require_human(c.principal)
    authz.check(c.principal, LEVELS, "update")
    db = c.db
    level = crud.get(db, LEVELS, c.params["id"])
    if level["pending_json"]:
        raise crud.Conflict("Bu seviyede onay bekleyen bir değişiklik var; önce onu sonuçlandırın")
    data = {f: c.body[f] for f in GOVERNED if f in c.body}
    for f in ("cde", "dq_required"):
        if f in data and data[f] not in (0, 1, True, False):
            raise crud.Invalid(f"{GOVERNED_LABELS[f]}: evet veya hayır olmalı")
    if data.get("review_months") not in (None, ""):
        try:
            months = int(data["review_months"])
        except (TypeError, ValueError):
            raise crud.Invalid("Gözden geçirme sıklığı 1–120 ay olmalı") from None
        if not 1 <= months <= 120:
            raise crud.Invalid("Gözden geçirme sıklığı 1–120 ay olmalı")
    changed = _governed_changes(level, data)
    if not changed:
        raise crud.Invalid("Değişiklik yok: CDE işareti, kalite kuralı zorunluluğu veya gözden geçirme sıklığından en az "
                           "birini değiştirin")
    use = _terms_in_use(db, level["id"])
    if not use["n"]:
        raise crud.Conflict("Bu seviyede kullanımda terim yok; değişikliği 'Düzenle' ile doğrudan yapın")
    note = str(c.body.get("note") or "").strip()[:1000]
    if not note:
        raise crud.Invalid("Değişikliğin gerekçesini yazın")
    now = utcnow()
    db.execute("""UPDATE tdr_data_criticality_levels SET pending_json=?, pending_by=?, pending_note=?, pending_at=?,
        updated_at=? WHERE id=?""", (json.dumps(changed), c.principal.username, note, now, now, level["id"]))
    audit.log(db, c.principal, "PROPOSE", "data_criticality_levels", level["id"],
              {"changes": {f: [_norm(f, level.get(f)), v] for f, v in changed.items()}, "terms": use["n"],
               "approved_terms": use["approved"] or 0, "note": note})
    return _level_view(db, level_of(db, level["id"]), c.principal)


def level_decide(c):
    """Bekleyen seviye önerisini öneren dışında yönetim yetkili kişi onaylar veya reddeder; öneren geri çekebilir (K-058)."""
    authz.require_human(c.principal)
    authz.check(c.principal, LEVELS, "update")
    db = c.db
    level = crud.get(db, LEVELS, c.params["id"])
    if not level["pending_json"]:
        raise crud.Conflict("Bu seviyede onay bekleyen değişiklik yok")
    decision = c.body.get("decision")
    if decision not in ("approve", "reject"):
        raise crud.Invalid("Karar approve veya reject olmalı")
    proposer, me = level["pending_by"], _me(c.principal)
    if decision == "approve" and proposer in me:
        raise crud.Forbidden("Kendi önerinizi onaylayamazsınız; seviye değişikliğini başka bir yönetici onaylar")
    note = str(c.body.get("note") or "").strip()[:1000] or None
    changes = {f: v for f, v in json.loads(level["pending_json"]).items() if f in GOVERNED}
    now = utcnow()
    clear = {"pending_json": None, "pending_by": None, "pending_note": None, "pending_at": None, "updated_at": now}
    versions = 0
    if decision == "approve":
        sets = {**changes, **clear}
        db.execute(f"UPDATE tdr_data_criticality_levels SET {', '.join(f'{k}=?' for k in sets)} WHERE id=?",
                   (*sets.values(), level["id"]))
        if "cde" in changes:
            from .datagov import _version
            flip = rows(db, """SELECT id FROM tdr_glossary_terms WHERE criticality_id=? AND status='approved'
                AND is_critical<>?""", (level["id"], changes["cde"]))
            db.execute("UPDATE tdr_glossary_terms SET is_critical=? WHERE criticality_id=?", (changes["cde"], level["id"]))
            text = (f"Kritiklik seviyesi '{level['name']}' kritik veri öğesi (CDE) sayıldı" if changes["cde"] else
                    f"Kritiklik seviyesi '{level['name']}' artık kritik veri öğesi (CDE) sayılmıyor")
            for t in flip:
                db.execute("UPDATE tdr_glossary_terms SET version=version+1, updated_at=? WHERE id=?", (now, t["id"]))
                _version(db, crud.get(db, TERMS, t["id"]), f"{text} (K-058). Gerekçe: {level['pending_note']}",
                         proposer, c.principal.username)
            versions = len(flip)
        action = "APPROVE_CHANGE"
    else:
        if proposer not in me and not c.principal.can("manage"):
            raise crud.Forbidden("Öneriyi yalnızca öneren geri çekebilir veya bir yönetici reddedebilir")
        db.execute(f"UPDATE tdr_data_criticality_levels SET {', '.join(f'{k}=?' for k in clear)} WHERE id=?",
                   (*clear.values(), level["id"]))
        action = "WITHDRAW_CHANGE" if proposer in me else "REJECT_CHANGE"
    audit.log(db, c.principal, action, "data_criticality_levels", level["id"],
              {"changes": {f: [_norm(f, level.get(f)), v] for f, v in changes.items()}, "proposed_by": proposer,
               "note": note, "term_versions": versions})
    return {**_level_view(db, level_of(db, level["id"]), c.principal), "term_versions": versions, "decision": action}


def level_work_items(db, principal):
    """İşlerim: onayınızı bekleyen kritiklik seviyesi değişiklikleri (öneren dışındaki yönetim yetkili kişiler)."""
    if principal.auth_type in ("api_key", "collector") or not principal.can("manage"):
        return []
    me = _me(principal)
    return [{"id": r["id"], "title": r["name"], "proposer": r["pending_by"], "pending_at": r["pending_at"]}
            for r in rows(db, """SELECT id, name, pending_by, pending_at FROM tdr_data_criticality_levels
                WHERE pending_json IS NOT NULL ORDER BY pending_at""") if r["pending_by"] not in me]


# ------------------------------------------------------------------ kayıt kümeleri

def parse_conditions(db, table_id, raw):
    """Koşul listesini doğrular ve düzgünleştirir: [{column_id, operator, values}] (en çok üç, VE ile birleşir)."""
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except ValueError:
            raise crud.Invalid("Koşullar okunamadı") from None
    if not isinstance(raw, list) or not raw:
        raise crud.Invalid("En az bir koşul girin")
    if len(raw) > MAX_CONDITIONS:
        raise crud.Invalid(f"En çok {MAX_CONDITIONS} koşul girilebilir")
    columns = {r["id"]: r for r in rows(db, "SELECT id, name, status FROM tdr_data_columns WHERE table_id=?", (table_id,))}
    out, seen = [], set()
    for i, cond in enumerate(raw, 1):
        if not isinstance(cond, dict):
            raise crud.Invalid(f"{i}. koşul geçersiz")
        try:
            column_id = int(cond.get("column_id"))
        except (TypeError, ValueError):
            raise crud.Invalid(f"{i}. koşulda kolon seçin") from None
        col = columns.get(column_id)
        if not col:
            raise crud.Invalid(f"{i}. koşuldaki kolon bu tabloya ait değil")
        operator = cond.get("operator") or "in"
        if operator not in OPERATORS:
            raise crud.Invalid(f"{i}. koşulda geçersiz karşılaştırma")
        values = cond.get("values") or []
        if isinstance(values, str):
            values = values.split("\n")
        if not isinstance(values, list):
            raise crud.Invalid(f"{i}. koşulun değerleri liste olmalı")
        values = list(dict.fromkeys(str(v).strip() for v in values if v is not None and str(v).strip() != ""))
        need = NEEDS_VALUES.get(operator, 0)
        if operator == "between" and len(values) != 2:
            raise crud.Invalid(f"{col['name']}: aralık için alt ve üst değeri iki satır olarak girin")
        if need and len(values) < need:
            raise crud.Invalid(f"{col['name']}: en az bir değer girin (her satıra bir değer)")
        if not need:
            values = []
        if len(values) > MAX_VALUES:
            raise crud.Invalid(f"{col['name']}: en çok {MAX_VALUES} değer girilebilir; daha fazlası için toplu eşlemeyi kullanın")
        if any(len(v) > MAX_VALUE_LENGTH for v in values):
            raise crud.Invalid(f"{col['name']}: değer en çok {MAX_VALUE_LENGTH} karakter olabilir")
        key = (column_id, operator)
        if key in seen:
            raise crud.Invalid(f"{col['name']} için aynı karşılaştırma iki kez girildi")
        seen.add(key)
        out.append({"column_id": column_id, "operator": operator, "values": values})
    return out


def _names(db, conditions):
    ids = sorted({c["column_id"] for c in conditions})
    if not ids:
        return {}
    return {r["id"]: r for r in rows(db, f"SELECT id, name, status FROM tdr_data_columns WHERE id IN ({','.join('?' * len(ids))})", ids)}


def _short(values, limit=6):
    shown = ", ".join(values[:limit])
    return shown + (f" … (+{len(values) - limit})" if len(values) > limit else "")


def summary_text(conditions, names):
    parts = []
    for c in conditions:
        col = (names.get(c["column_id"]) or {}).get("name", "?")
        v, op = c["values"], c["operator"]
        parts.append({"in": f"{col} = {v[0]}" if len(v) == 1 else f"{col} şunlardan biri: {_short(v)}",
                      "not_in": f"{col} ≠ {v[0]}" if len(v) == 1 else f"{col} şunlar dışında: {_short(v)}",
                      "between": f"{col} {v[0]} ile {v[-1]} arasında" if v else col,
                      "prefix": f"{col} şununla başlar: {_short(v)}", "empty": f"{col} boş",
                      "not_empty": f"{col} dolu"}[op])
    return " ve ".join(parts)


def condition_sql(conditions, names, dialect):
    """Koşul SQL'i toplayıcıyla ortak üreticiden (dq_sql) gelir; platform gösterir, toplayıcı aynısını kurar."""
    return dq_sql.condition_sql([{**c, "column": (names.get(c["column_id"]) or {}).get("name", "?")} for c in conditions],
                                dialect)


def record_sql(db, table, conditions, names=None):
    source = one(db, "SELECT platform FROM tdr_data_sources WHERE id=?", (table["source_id"],))
    dialect = dq_sql.dialect_of(source["platform"] if source else None)
    names = names if names is not None else _names(db, conditions)
    where = condition_sql(conditions, names, dialect)
    return f"SELECT * FROM {dq_sql.table_ref(table['schema_name'], table['name'], dialect)}\nWHERE {where}"


def collector_record_plan(db, source_id):
    """K-071 (VY-AN-22, VY-AN-23): toplayıcının kalite planındaki kayıt kümesi sayımları; tablo başına etkin kümeler ve
    koşulları (kolon adıyla). Kaldırılmış kolona dayanan küme plana girmez."""
    plan = {}
    for r in rows(db, """SELECT r.code, r.conditions_json, t.id AS table_id, t.schema_name, t.name AS table_name
            FROM tdr_term_record_sets r JOIN tdr_data_tables t ON t.id=r.table_id WHERE t.source_id=? AND r.status='active'
            AND t.status<>'removed' ORDER BY t.id, r.code""", (source_id,)):
        conditions = json.loads(r["conditions_json"] or "[]")
        names = _names(db, conditions)
        if not conditions or len(names) < len({c["column_id"] for c in conditions}) or \
                any(n["status"] != "active" for n in names.values()):
            continue
        item = plan.setdefault(r["table_id"], {"schema": r["schema_name"], "table": r["table_name"], "sets": []})
        if len(item["sets"]) < 200:
            item["sets"].append({"code": r["code"], "conditions": [
                {"column": names[c["column_id"]]["name"], "operator": c["operator"], "values": c["values"]} for c in conditions]})
    return list(plan.values())[:300]


def _count(value):
    try:
        n = int(value)
    except (TypeError, ValueError):
        return None
    return n if n >= 0 else None


def collector_record_counts(db, source_id, items):
    """Toplayıcının gönderdiği sayılar kayıt kümesine (eşleşen) ve tabloya (kümeye girmeyen) yazılır. Değer gelmez."""
    now, done = utcnow(), 0
    for item in (items or [])[:300]:
        if not isinstance(item, dict) or item.get("error") or not isinstance(item.get("sets"), dict):
            continue
        t = one(db, """SELECT id FROM tdr_data_tables WHERE source_id=? AND LOWER(schema_name)=? AND LOWER(name)=?
            AND status<>'removed'""", (source_id, str(item.get("schema") or "").lower(), str(item.get("table") or "").lower()))
        total, covered = _count(item.get("total")), _count(item.get("covered"))
        if not t or total is None:
            continue
        for code, n in list(item["sets"].items())[:200]:
            if _count(n) is not None:
                db.execute("UPDATE tdr_term_record_sets SET matched_count=?, matched_at=? WHERE code=? AND table_id=?",
                           (_count(n), now, str(code), t["id"]))
        if covered is not None:
            db.execute("UPDATE tdr_data_tables SET unmapped_count=?, unmapped_total=?, unmapped_at=? WHERE id=?",
                       (max(total - covered, 0), total, now, t["id"]))
        done += 1
    return done


def _record_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    table = one(db, "SELECT * FROM tdr_data_tables WHERE id=?", (merged.get("table_id"),))
    if not table:
        raise crud.Invalid("Tablo bulunamadı")
    if current and "table_id" in data and data["table_id"] != current["table_id"]:
        raise crud.Invalid("Kayıt kümesinin tablosu değiştirilemez; yeni bağ oluşturun")
    term = one(db, "SELECT id, status FROM tdr_glossary_terms WHERE id=?", (merged.get("term_id"),))
    if not term:
        raise crud.Invalid("Terim bulunamadı")
    if term["status"] == "retired" and (current is None or data.get("term_id") not in (None, current["term_id"]) or
                                        (data.get("status") == "active" and current["status"] != "active")):
        raise crud.Invalid("Kullanım dışı terim yeni kayıtlara bağlanamaz")
    if current is None and table["status"] == "removed":
        raise crud.Invalid("Kaynakta kaldırılmış tabloya bağ kurulamaz")
    if "conditions_json" in data or current is None:
        conditions = parse_conditions(db, table["id"], merged.get("conditions_json"))
        data["conditions_json"] = json.dumps(conditions, ensure_ascii=False)
        data["summary"] = summary_text(conditions, _names(db, conditions))[:1000]
    if (merged.get("status") or "active") == "active":
        same = one(db, """SELECT code FROM tdr_term_record_sets WHERE term_id=? AND table_id=? AND conditions_json=?
            AND status='active' AND id<>?""", (merged["term_id"], table["id"], data.get("conditions_json") or
                                               merged["conditions_json"], (current or {}).get("id", 0)))
        if same:
            raise crud.Invalid(f"Bu terim aynı koşulla zaten bağlı: {same['code']}")
    if current is None:
        data["created_by"] = principal.username if principal else "system"


def _record_units(db, record):
    table = one(db, "SELECT source_id, domain_id FROM tdr_data_tables WHERE id=?", (record.get("table_id"),))
    return _table_units(db, table) if table else set()


RECORD_SETS.before_save = _record_rules
RECORD_SETS.scope = _record_units


def record_sets(db, where, args, with_sql=True):
    """Kayıt kümeleri: terim, tablo ve kaynak adları, koşullar ve (isteğe bağlı) kaynağın SQL diliyle sorgu."""
    items = rows(db, f"""SELECT r.*, g.code AS term_code, g.name AS term_name, g.status AS term_status,
        t.name AS table_name, t.schema_name, t.status AS table_status, t.source_id, s.name AS source_name, s.platform
        FROM tdr_term_record_sets r JOIN tdr_glossary_terms g ON g.id=r.term_id JOIN tdr_data_tables t ON t.id=r.table_id
        JOIN tdr_data_sources s ON s.id=t.source_id WHERE {where}
        ORDER BY CASE WHEN r.status='active' THEN 0 ELSE 1 END, s.name, t.name, g.name LIMIT 1000""", args)
    for r in items:
        conditions = json.loads(r["conditions_json"] or "[]")
        names = _names(db, conditions)
        r["conditions"] = [{**c, "column": (names.get(c["column_id"]) or {}).get("name"),
                            "column_status": (names.get(c["column_id"]) or {}).get("status")} for c in conditions]
        if with_sql:
            r["sql"] = record_sql(db, {"source_id": r["source_id"], "schema_name": r["schema_name"], "name": r["table_name"]},
                                  conditions, names)
    return items


def preview(c):
    """Kaydetmeden önce koşulun özeti ve kaynağın SQL diliyle sorgusu."""
    authz.check(c.principal, TABLES, "read")
    table = crud.get(c.db, TABLES, int(c.body.get("table_id") or 0))
    conditions = parse_conditions(c.db, table["id"], c.body.get("conditions"))
    names = _names(c.db, conditions)
    return {"summary": summary_text(conditions, names), "sql": record_sql(c.db, table, conditions, names)}


def _resolve_term(db, text, cache):
    key = fold(text)
    if key in cache:
        return cache[key]
    found = rows(db, """SELECT id, code, name, status FROM tdr_glossary_terms WHERE status<>'retired' AND
        (tdr_fold(code)=? OR tdr_fold(name)=? OR tdr_fold(COALESCE(abbreviation,''))=?) ORDER BY id""", (key, key, key))
    exact = [t for t in found if fold(t["code"]) == key] or found
    cache[key] = exact[0] if len(exact) == 1 else (None if not exact else "ambiguous")
    return cache[key]


def bulk_records(c):
    """Kod tablosu eşlemesi: "değer;terim" satırları (terim kodu, adı veya kısaltması). Her terim için seçilen kolonda
    'şunlardan biri' koşullu tek kayıt kümesi; aynı terim ve kolon için etkin küme varsa değerler ona eklenir."""
    table = crud.get(c.db, TABLES, c.params["id"])
    _writable(c, RECORD_SETS, {"table_id": table["id"]})
    if table["status"] == "removed":
        raise crud.Invalid("Kaynakta kaldırılmış tabloya bağ kurulamaz")
    column = one(c.db, "SELECT id, name FROM tdr_data_columns WHERE id=? AND table_id=?",
                 (int(c.body.get("column_id") or 0), table["id"]))
    if not column:
        raise crud.Invalid("Değerlerin bulunduğu kolonu seçin")
    text = c.body.get("text") or ""
    if not isinstance(text, str) or not text.strip():
        raise crud.Invalid("Her satıra 'değer;terim' yazın")
    lines = [x for x in text.replace("\r", "").split("\n") if x.strip()]
    if len(lines) > 5000:
        raise crud.Invalid("En çok 5000 satır")
    groups, problems, cache = {}, [], {}
    for n, line in enumerate(lines, 1):
        parts = re.split(r"\t|;", line, maxsplit=1)
        if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
            problems.append({"line": n, "text": line[:120], "reason": "Biçim 'değer;terim' olmalı"})
            continue
        value, term_text = parts[0].strip(), parts[1].strip()
        term = _resolve_term(c.db, term_text, cache)
        if term is None:
            problems.append({"line": n, "text": line[:120], "reason": f"Terim bulunamadı: {term_text}"})
        elif term == "ambiguous":
            problems.append({"line": n, "text": line[:120], "reason": f"Birden çok terim eşleşti, terim kodunu yazın: {term_text}"})
        elif len(value) > MAX_VALUE_LENGTH:
            problems.append({"line": n, "text": line[:120], "reason": "Değer çok uzun"})
        else:
            groups.setdefault(term["id"], {"term": term, "values": []})["values"].append(value)
    plan = []
    for term_id, g in groups.items():
        values = list(dict.fromkeys(g["values"]))
        existing = None
        for r in rows(c.db, "SELECT * FROM tdr_term_record_sets WHERE term_id=? AND table_id=? AND status='active' ORDER BY id",
                      (term_id, table["id"])):
            conds = json.loads(r["conditions_json"])
            if len(conds) == 1 and conds[0]["column_id"] == column["id"] and conds[0]["operator"] == "in":
                existing = (r, conds[0]["values"])
                break
        if existing:
            merged = list(dict.fromkeys(existing[1] + values))
            added = len(merged) - len(existing[1])
            plan.append({"term_id": term_id, "term": f"{g['term']['code']} {g['term']['name']}", "values": merged,
                         "added": added, "action": "update" if added else "same", "record_id": existing[0]["id"],
                         "code": existing[0]["code"]})
        else:
            plan.append({"term_id": term_id, "term": f"{g['term']['code']} {g['term']['name']}", "values": values,
                         "added": len(values), "action": "create", "record_id": None, "code": None})
    for p in plan:
        if len(p["values"]) > MAX_VALUES:
            raise crud.Invalid(f"{p['term']}: {MAX_VALUES} değerden fazla; değerleri bölün")
    if c.body.get("dry_run") or not plan:
        return {"plan": plan, "problems": problems, "applied": False}
    created = updated = 0
    for p in plan:
        conditions = json.dumps([{"column_id": column["id"], "operator": "in", "values": p["values"]}], ensure_ascii=False)
        if p["action"] == "create":
            rid = crud.insert(c.db, RECORD_SETS, {"term_id": p["term_id"], "table_id": table["id"],
                                                  "conditions_json": conditions,
                                                  "description": "Kod tablosu eşlemesiyle oluşturuldu"}, c.principal)
            p["record_id"] = rid
            created += 1
        elif p["action"] == "update":
            crud.update(c.db, RECORD_SETS, p["record_id"], {"conditions_json": conditions}, c.principal)
            updated += 1
    audit.log(c.db, c.principal, "RECORD_MAP", "data_tables", table["id"],
              {"column_id": column["id"], "created": created, "updated": updated, "lines": len(lines),
               "problems": len(problems)})
    return {"plan": plan, "problems": problems, "applied": True, "created": created, "updated": updated}


# ------------------------------------------------------------------ tanımlar ekranı

def definitions(c):
    authz.check(c.principal, TERMS, "read")
    db = c.db
    levels = [_level_view(db, l, c.principal) for l in rows(db, """SELECT l.*, d.code AS document_code,
        d.title AS document_title, d.status AS document_status FROM tdr_data_criticality_levels l
        LEFT JOIN tdr_documents d ON d.id=l.document_id ORDER BY l.active DESC, l.position, l.name""")]
    unrated = one(db, "SELECT COUNT(*) AS n FROM tdr_glossary_terms WHERE criticality_id IS NULL AND status<>'retired'")["n"]
    counts = {k: {"tables": 0, "columns": 0, "terms": 0} for k in CLASSES}
    for r in rows(db, "SELECT classification AS k, COUNT(*) AS n FROM tdr_data_tables WHERE status<>'removed' GROUP BY classification"):
        if r["k"] in counts:
            counts[r["k"]]["tables"] = r["n"]
    for r in rows(db, """SELECT COALESCE(c.classification, t.classification) AS k, COUNT(*) AS n FROM tdr_data_columns c
            JOIN tdr_data_tables t ON t.id=c.table_id WHERE c.status='active' AND t.status<>'removed'
            GROUP BY COALESCE(c.classification, t.classification)"""):
        if r["k"] in counts:
            counts[r["k"]]["columns"] = r["n"]
    for r in rows(db, "SELECT classification AS k, COUNT(*) AS n FROM tdr_glossary_terms WHERE status<>'retired' GROUP BY classification"):
        if r["k"] in counts:
            counts[r["k"]]["terms"] = r["n"]
    defs = {r["classification"]: r for r in rows(db, """SELECT x.*, d.code AS document_code, d.title AS document_title,
        d.status AS document_status FROM tdr_data_classification_levels x LEFT JOIN tdr_documents d ON d.id=x.document_id""")}
    classes = [{**(defs.get(k) or {"id": None, "classification": k, "definition": None}), **counts[k],
                "label": CHOICES["classification"][k]} for k in CLASSES]
    return {"levels": levels, "unrated_terms": unrated, "classes": classes,
            "policies": {"min_class_personal": policy(db, "privacy.min_class_personal", "confidential"),
                         "min_class_special": policy(db, "privacy.min_class_special", "restricted")},
            "can_manage": c.principal.can("manage") and c.principal.auth_type != "api_key"}


# ------------------------------------------------------------------ göstergeler

def _ratio(row):
    return int(row["num"] or 0), int(row["den"] or 0)


def measure(db):
    """Göstergelerin pay ve paydası: {anahtar: (pay, payda)}."""
    classes = policy(db, "datagov.catalog_ci_classes", ["business_app", "application", "database"]) or ["database"]
    marks = ",".join("?" * len(classes))
    out = {"catalog_coverage": _ratio(one(db, f"""SELECT COUNT(*) AS den, SUM(CASE WHEN x.ci_id IS NOT NULL THEN 1 ELSE 0 END)
        AS num FROM tdr_cmdb_cis ci LEFT JOIN (SELECT DISTINCT ci_id FROM tdr_data_sources WHERE status='active'
        AND ci_id IS NOT NULL) x ON x.ci_id=ci.id WHERE ci.ci_class IN ({marks}) AND ci.operational_status<>'retired'
        AND COALESCE(ci.environment, 'production')='production'""", classes))}
    tab = one(db, f"""SELECT COUNT(*) AS den,
        SUM(CASE WHEN (COALESCE(t.business_name,'')<>'' OR COALESCE(t.description,'')<>'')
            AND {EFF_OWNER} IS NOT NULL AND t.classification IS NOT NULL THEN 1 ELSE 0 END) AS cataloged,
        SUM(CASE WHEN {EFF_OWNER} IS NOT NULL THEN 1 ELSE 0 END) AS owned,
        SUM(CASE WHEN {EFF_STEWARD} IS NOT NULL THEN 1 ELSE 0 END) AS stewarded,
        SUM(CASE WHEN x.tid IS NOT NULL THEN 1 ELSE 0 END) AS linked
        FROM tdr_data_tables t JOIN tdr_data_sources s ON s.id=t.source_id {EFFECTIVE}
        LEFT JOIN (SELECT c.table_id AS tid FROM tdr_term_columns m JOIN tdr_glossary_terms g ON g.id=m.term_id
                   JOIN tdr_data_columns c ON c.id=m.column_id WHERE g.status='approved' AND c.status='active'
                   UNION SELECT m.table_id FROM tdr_term_tables m JOIN tdr_glossary_terms g ON g.id=m.term_id
                   WHERE g.status='approved'
                   UNION SELECT r.table_id FROM tdr_term_record_sets r JOIN tdr_glossary_terms g ON g.id=r.term_id
                   WHERE g.status='approved' AND r.status='active') x ON x.tid=t.id
        WHERE t.status<>'removed'""")
    den = int(tab["den"] or 0)
    out["cataloged_tables"] = (int(tab["cataloged"] or 0), den)
    out["linked_tables"] = (int(tab["linked"] or 0), den)
    out["owned_tables"] = (int(tab["owned"] or 0), den)
    out["stewarded_tables"] = (int(tab["stewarded"] or 0), den)
    col = one(db, """SELECT COUNT(*) AS den, SUM(CASE WHEN a.cid IS NOT NULL THEN 1 ELSE 0 END) AS linked,
        SUM(CASE WHEN COALESCE(c.business_name,'')<>'' OR COALESCE(c.description,'')<>'' OR m.cid IS NOT NULL
            THEN 1 ELSE 0 END) AS documented
        FROM tdr_data_columns c JOIN tdr_data_tables t ON t.id=c.table_id
        LEFT JOIN (SELECT DISTINCT m.column_id AS cid FROM tdr_term_columns m JOIN tdr_glossary_terms g ON g.id=m.term_id
                   WHERE g.status='approved') a ON a.cid=c.id
        LEFT JOIN (SELECT DISTINCT column_id AS cid FROM tdr_term_columns) m ON m.cid=c.id
        WHERE c.status='active' AND t.status<>'removed'""")
    out["linked_columns"] = (int(col["linked"] or 0), int(col["den"] or 0))
    out["documented_columns"] = (int(col["documented"] or 0), int(col["den"] or 0))
    out["critical_dq"] = _ratio(one(db, """SELECT COUNT(*) AS den, SUM(CASE WHEN EXISTS (SELECT 1 FROM tdr_dq_rules r
        WHERE r.status='active' AND (r.term_id=g.id OR r.column_id IN (SELECT m.column_id FROM tdr_term_columns m
        WHERE m.term_id=g.id))) THEN 1 ELSE 0 END) AS num FROM tdr_glossary_terms g
        JOIN tdr_data_criticality_levels l ON l.id=g.criticality_id WHERE g.status='approved' AND l.dq_required=1"""))
    out["approved_terms"] = _ratio(one(db, """SELECT SUM(CASE WHEN status='approved' THEN 1 ELSE 0 END) AS num,
        SUM(CASE WHEN status IN ('draft','in_review','approved') THEN 1 ELSE 0 END) AS den FROM tdr_glossary_terms"""))
    return out


def _pct(num, den):
    return round(100.0 * num / den, 1) if den else None


def snapshot(db, values=None, day=None):
    """Gösterge değerleri değiştirilemez geçmişe yazılır; gün başına tek kayıt (ikinci yazım yok sayılır). Yalnızca günlük
    zamanlanmış görev çağırır: geçmiş her gün aynı saatin ölçümüdür, panelin açılış saatine bağlı değildir (K-058)."""
    values = values if values is not None else measure(db)
    day, now = day or _today(), utcnow()
    for key, (num, den) in values.items():
        db.execute("""INSERT INTO tdr_datagov_kpi_snapshots (day, kpi, numerator, denominator, value, created_at)
            VALUES (?,?,?,?,?,?) ON CONFLICT DO NOTHING""", (day, key, num, den, _pct(num, den), now))
    return values


def status_of(value, target):
    return "neutral" if value is None or target is None else (
        "good" if value >= target else "warn" if value >= target - 10 else "bad")


def targets_of(db):
    return {**DEFAULT_TARGETS, **(policy(db, "datagov.kpi_targets", DEFAULT_TARGETS) or {})}


LINKED_TABLES = """LEFT JOIN (SELECT c.table_id AS tid FROM tdr_term_columns m JOIN tdr_glossary_terms g ON g.id=m.term_id
                   JOIN tdr_data_columns c ON c.id=m.column_id WHERE g.status='approved' AND c.status='active'
                   UNION SELECT m.table_id FROM tdr_term_tables m JOIN tdr_glossary_terms g ON g.id=m.term_id
                   WHERE g.status='approved'
                   UNION SELECT r.table_id FROM tdr_term_record_sets r JOIN tdr_glossary_terms g ON g.id=r.term_id
                   WHERE g.status='approved' AND r.status='active') x ON x.tid=t.id"""


def measure_domains(db):
    """K-071 (VY-AN-46): veri kümesi göstergelerinin veri alanı kırılımı {alan kimliği: {gösterge: (pay, payda)}}."""
    out = {}
    for r in rows(db, f"""SELECT d.id AS domain_id, COUNT(*) AS den,
            SUM(CASE WHEN (COALESCE(t.business_name,'')<>'' OR COALESCE(t.description,'')<>'')
                AND {EFF_OWNER} IS NOT NULL AND t.classification IS NOT NULL THEN 1 ELSE 0 END) AS cataloged,
            SUM(CASE WHEN x.tid IS NOT NULL THEN 1 ELSE 0 END) AS linked,
            SUM(CASE WHEN {EFF_OWNER} IS NOT NULL THEN 1 ELSE 0 END) AS owned,
            SUM(CASE WHEN {EFF_STEWARD} IS NOT NULL THEN 1 ELSE 0 END) AS stewarded
            FROM tdr_data_tables t JOIN tdr_data_sources s ON s.id=t.source_id {EFFECTIVE} {LINKED_TABLES}
            WHERE t.status<>'removed' AND d.id IS NOT NULL GROUP BY d.id"""):
        den = int(r["den"] or 0)
        out[r["domain_id"]] = {"cataloged_tables": (int(r["cataloged"] or 0), den), "linked_tables": (int(r["linked"] or 0), den),
                               "owned_tables": (int(r["owned"] or 0), den), "stewarded_tables": (int(r["stewarded"] or 0), den)}
    return out


def snapshot_domains(db, values=None, day=None):
    values = values if values is not None else measure_domains(db)
    day, now = day or _today(), utcnow()
    for domain_id, kpi_values in values.items():
        for key, (num, den) in kpi_values.items():
            db.execute("""INSERT INTO tdr_datagov_domain_kpi_snapshots (day, domain_id, kpi, numerator, denominator, value,
                created_at) VALUES (?,?,?,?,?,?,?) ON CONFLICT DO NOTHING""", (day, domain_id, key, num, den, _pct(num, den), now))
    return values


def domain_targets(db, code, targets=None):
    targets = targets or targets_of(db)
    own = (policy(db, "datagov.kpi_domain_targets", {}) or {}).get(code) or {}
    return {k: own.get(k, targets.get(k)) for k in DOMAIN_KPIS}


def domain_kpis(db):
    """Panel: veri alanı başına dört veri kümesi göstergesi, hedef (alan hedefi yoksa genel hedef) ve 30 günlük değişim."""
    values, targets = measure_domains(db), targets_of(db)
    month_ago = (date.today() - timedelta(days=30)).isoformat()
    past = {}
    for r in rows(db, """SELECT s.domain_id, s.kpi, s.value FROM tdr_datagov_domain_kpi_snapshots s WHERE s.day=(SELECT MAX(day)
            FROM tdr_datagov_domain_kpi_snapshots WHERE day <= ?) AND s.value IS NOT NULL""", (month_ago,)):
        past[(r["domain_id"], r["kpi"])] = r["value"]
    out = []
    for d in rows(db, """SELECT d.id, d.code, d.name, d.owner, d.steward, u.name AS org_unit FROM tdr_data_domains d
            LEFT JOIN tdr_org_units u ON u.id=d.org_unit_id WHERE d.active=1 ORDER BY d.name"""):
        if d["id"] not in values:
            continue
        goal, items = domain_targets(db, d["code"], targets), {}
        for key in DOMAIN_KPIS:
            num, den = values[d["id"]][key]
            value = _pct(num, den)
            before = past.get((d["id"], key))
            items[key] = {"numerator": num, "denominator": den, "value": value, "target": goal[key],
                          "status": status_of(value, goal[key]),
                          "delta_30": round(value - before, 1) if before is not None and value is not None else None}
        out.append({**d, "tables": values[d["id"]]["owned_tables"][1], "items": items})
    return {"labels": {k: label for k, label, _ in KPIS if k in DOMAIN_KPIS}, "domains": out}


def kpis(db, days=180):
    """Panel: güncel değer canlı ölçülür; geçmiş ve eğilim günlük görevin yazdığı anlık görüntülerden gelir (yazma yok)."""
    values = measure(db)
    targets = targets_of(db)
    since = (date.today() - timedelta(days=days)).isoformat()
    history = {}
    for r in rows(db, """SELECT day, kpi, value FROM tdr_datagov_kpi_snapshots WHERE day >= ? AND value IS NOT NULL
            ORDER BY day""", (since,)):
        history.setdefault(r["kpi"], []).append({"day": str(r["day"])[:10], "value": r["value"]})
    month_ago = (date.today() - timedelta(days=30)).isoformat()
    items = []
    for key, label, description in KPIS:
        num, den = values[key]
        value, target = _pct(num, den), targets.get(key)
        past = [h for h in history.get(key, []) if h["day"] <= month_ago]
        status = status_of(value, target)
        items.append({"key": key, "label": label, "description": description, "numerator": num, "denominator": den,
                      "value": value, "target": target, "status": status, "history": history.get(key, []),
                      "delta_30": round(value - past[-1]["value"], 1) if past and value is not None else None})
    return {"items": items, "ci_classes": policy(db, "datagov.catalog_ci_classes", ["business_app", "application", "database"])}


def uncovered_systems(db, limit=10):
    classes = policy(db, "datagov.catalog_ci_classes", ["business_app", "application", "database"]) or ["database"]
    marks = ",".join("?" * len(classes))
    return rows(db, f"""SELECT ci.id, ci.code, ci.name, ci.ci_class, ci.business_criticality FROM tdr_cmdb_cis ci
        WHERE ci.ci_class IN ({marks}) AND ci.operational_status<>'retired' AND COALESCE(ci.environment,'production')='production'
        AND NOT EXISTS (SELECT 1 FROM tdr_data_sources s WHERE s.ci_id=ci.id AND s.status='active')
        ORDER BY CASE ci.business_criticality WHEN 'critical' THEN 0 WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END,
        ci.name LIMIT {int(limit)}""", classes)


def domain_coverage(db):
    """Veri alanı bazında veri kümesi sayısı, sözlükle ilişkili ve kataloglanmış olanlar."""
    return {r["domain_id"]: r for r in rows(db, f"""SELECT d.id AS domain_id, COUNT(*) AS tables,
        SUM(CASE WHEN x.tid IS NOT NULL THEN 1 ELSE 0 END) AS linked,
        SUM(CASE WHEN (COALESCE(t.business_name,'')<>'' OR COALESCE(t.description,'')<>'')
            AND {EFF_OWNER} IS NOT NULL AND t.classification IS NOT NULL THEN 1 ELSE 0 END) AS cataloged
        FROM tdr_data_tables t JOIN tdr_data_sources s ON s.id=t.source_id {EFFECTIVE}
        LEFT JOIN (SELECT c.table_id AS tid FROM tdr_term_columns m JOIN tdr_glossary_terms g ON g.id=m.term_id
                   JOIN tdr_data_columns c ON c.id=m.column_id WHERE g.status='approved' AND c.status='active'
                   UNION SELECT m.table_id FROM tdr_term_tables m JOIN tdr_glossary_terms g ON g.id=m.term_id
                   WHERE g.status='approved'
                   UNION SELECT r.table_id FROM tdr_term_record_sets r JOIN tdr_glossary_terms g ON g.id=r.term_id
                   WHERE g.status='approved' AND r.status='active') x ON x.tid=t.id
        WHERE t.status<>'removed' AND d.id IS NOT NULL GROUP BY d.id""")}


def _previous(db, table, day, key_cols):
    """Bugünden önceki son anlık görüntünün değerleri {anahtar: değer}."""
    last = one(db, f"SELECT MAX(day) AS day FROM {table} WHERE day < ?", (day,))
    if not last or not last["day"]:
        return None
    return {tuple(r[k] for k in key_cols): r["value"]
            for r in rows(db, f"SELECT {', '.join(key_cols)}, value FROM {table} WHERE day=?", (last["day"],))}


def kpi_alerts(db, values, before, domain_values, domain_before, day):
    """K-071 (VY-AN-47): hedefin altına ("kötü") yeni düşen gösterge yönetişim sorumlularına, veri alanı göstergesi alanın
    sahibine ve veri yöneticisine bildirilir. Önceki ölçümde de kötüyse yeniden bildirilmez; ilk ölçümde önceki yoktur."""
    targets, sent = targets_of(db), 0
    labels = {k: label for k, label, _ in KPIS}
    if before is not None:
        fallen = [k for k, (num, den) in values.items()
                  if status_of(_pct(num, den), targets.get(k)) == "bad" and
                  status_of(before.get((k,)), targets.get(k)) not in ("bad", "neutral")]
        if fallen:
            users = policy(db, "datagov.kpi_alert_users", []) or authz.role_holders(db, ("ADMIN",))
            lines = [f"- {labels[k]}: %{_pct(*values[k])} (hedef %{targets.get(k)}; önceki ölçüm %{before.get((k,))})"
                     for k in fallen]
            sent += bool(notify.enqueue(db, "datagov.kpi_bad", "Veri yönetişimi göstergesi hedefin altına düştü",
                                        "Aşağıdaki göstergeler hedefin 10 puandan fazla altına düştü:\n" + "\n".join(lines),
                                        users=users, link="#/datagov", dedupe=f"kpi_bad:{day}"))
    if domain_before is not None:
        for d in rows(db, "SELECT id, code, name, owner, steward FROM tdr_data_domains WHERE active=1"):
            goal = domain_targets(db, d["code"], targets)
            fallen = [k for k, (num, den) in (domain_values.get(d["id"]) or {}).items()
                      if status_of(_pct(num, den), goal.get(k)) == "bad" and
                      status_of(domain_before.get((d["id"], k)), goal.get(k)) not in ("bad", "neutral")]
            people = [u for u in dict.fromkeys((d["owner"], d["steward"])) if u]
            if fallen and people:
                lines = [f"- {labels[k]}: %{_pct(*domain_values[d['id']][k])} (hedef %{goal.get(k)})" for k in fallen]
                sent += bool(notify.enqueue(db, "datagov.kpi_bad", f"{d['name']} veri alanında gösterge hedefin altına düştü",
                                            "\n".join(lines), users=people, link="#/stewardship", object_type="data_domains",
                                            object_id=d["id"], dedupe=f"kpi_bad:{d['id']}:{day}"))
    return sent


@reminder
def kpi_snapshot(db, app):
    """Günlük zamanlanmış görevde göstergelerin ve veri alanı kırılımının anlık görüntüsü; hedefin altına yeni düşen
    gösterge bildirilir (K-071, VY-AN-47)."""
    if not app.enabled("datagov"):
        return 0
    day = _today()
    before = _previous(db, "tdr_datagov_kpi_snapshots", day, ("kpi",))
    domain_before = _previous(db, "tdr_datagov_domain_kpi_snapshots", day, ("domain_id", "kpi"))
    values = snapshot(db, day=day)
    domain_values = snapshot_domains(db, day=day)
    return kpi_alerts(db, values, before, domain_values, domain_before, day)


# ------------------------------------------------------------------ sağlık kontrolü

def health_checks(db, check, count, readable=lambda name: True):
    if not readable("glossary_terms"):
        return []
    critical = count(db, """SELECT COUNT(*) AS n FROM tdr_glossary_terms g JOIN tdr_data_criticality_levels l
        ON l.id=g.criticality_id WHERE g.status='approved' AND l.dq_required=1""")
    cde = count(db, """SELECT COUNT(*) AS n FROM tdr_glossary_terms g JOIN tdr_data_criticality_levels l
        ON l.id=g.criticality_id WHERE g.status='approved' AND l.cde=1""")
    return [
        check("critical_terms_no_dq", "Kalite kuralı olmayan kritik terimler",
              "Seviyesi kalite kuralı gerektiren onaylı terimin kendisine veya bağlı kolonlarına etkin kalite kuralı tanımlı "
              "değil; kritik verinin doğruluğu ölçülmüyor (BCBS 239 ilke 3: doğruluk ve bütünlük).",
              "medium", rows(db, """SELECT g.id, g.code, g.name AS title FROM tdr_glossary_terms g
              JOIN tdr_data_criticality_levels l ON l.id=g.criticality_id WHERE g.status='approved' AND l.dq_required=1
              AND NOT EXISTS (SELECT 1 FROM tdr_dq_rules r WHERE r.status='active' AND (r.term_id=g.id OR r.column_id IN
              (SELECT m.column_id FROM tdr_term_columns m WHERE m.term_id=g.id))) ORDER BY l.position, g.name LIMIT 200"""),
              "glossary_terms", link="glossary", population=critical),
        check("cde_terms_no_steward", "Sahibi veya veri yöneticisi eksik kritik veri öğeleri",
              "Kritik veri öğesinin (CDE) tanımından sorumlu terim sahibi ve veri yöneticisi atanmalı (DAMA-DMBOK: veri "
              "sahipliği; BCBS 239 ilke 2).",
              "medium", rows(db, """SELECT g.id, g.code, g.name AS title FROM tdr_glossary_terms g
              JOIN tdr_data_criticality_levels l ON l.id=g.criticality_id WHERE g.status='approved' AND l.cde=1
              AND (g.owner IS NULL OR g.steward IS NULL) ORDER BY g.name LIMIT 200"""),
              "glossary_terms", link="glossary", population=cde),
        # K-071 (VY-AN-21): seviye gereklerinden "kolonlar sözlüğe bağlanır" ve "soy kütüğü belgelenir"
        check("cde_terms_no_columns", "Hiçbir kolona bağlanmamış kritik veri öğeleri",
              "Kritik veri öğesinin (CDE) hangi sistemde ve kolonda tutulduğu belli değil; kalite kuralı ve soy kütüğü "
              "kurulamaz (BCBS 239 ilke 2: veri mimarisi ve altyapısı).", "medium",
              rows(db, """SELECT g.id, g.code, g.name AS title FROM tdr_glossary_terms g JOIN tdr_data_criticality_levels l
              ON l.id=g.criticality_id WHERE g.status='approved' AND l.cde=1 AND NOT EXISTS (SELECT 1 FROM tdr_term_columns m
              JOIN tdr_data_columns c ON c.id=m.column_id JOIN tdr_data_tables t ON t.id=c.table_id WHERE m.term_id=g.id
              AND c.status='active' AND t.status<>'removed') ORDER BY g.name LIMIT 200"""),
              "glossary_terms", link="glossary", population=cde),
        check("cde_columns_no_lineage", "Soy kütüğü belgelenmemiş kritik veri öğeleri",
              "Kritik veri öğesinin bağlı kolonlarından hiçbirinin tablosunda soy kütüğü bağlantısı (gelen veya giden) "
              "yok; verinin kaynağı ve aktarıldığı yerler belgelenmemiş (BCBS 239 ilke 2 ve 3).", "low",
              rows(db, """SELECT g.id, g.code, g.name AS title FROM tdr_glossary_terms g JOIN tdr_data_criticality_levels l
              ON l.id=g.criticality_id WHERE g.status='approved' AND l.cde=1 AND EXISTS (SELECT 1 FROM tdr_term_columns m
              WHERE m.term_id=g.id) AND NOT EXISTS (SELECT 1 FROM tdr_term_columns m JOIN tdr_data_columns c ON c.id=m.column_id
              JOIN tdr_lineage_edges e ON e.status='active' AND (e.target_table_id=c.table_id OR e.source_table_id=c.table_id)
              WHERE m.term_id=g.id AND c.status='active') ORDER BY g.name LIMIT 200"""),
              "glossary_terms", link="lineage", population=cde),
        # K-071 (VY-AN-22): toplayıcının saydığı, artık hiçbir kayda uymayan kayıt kümeleri
        check("record_sets_empty", "Hiçbir kayda uymayan kayıt düzeyi terim bağları",
              "Toplayıcının son sayımında koşula uyan kayıt çıkmadı; kod değerleri değişmiş veya koşul yanlış olabilir. "
              "Koşulu güncelleyin veya bağı kullanım dışı bırakın.", "low",
              rows(db, """SELECT r.id, r.code, r.summary AS title FROM tdr_term_record_sets r WHERE r.status='active'
              AND r.matched_count=0 ORDER BY r.code LIMIT 200"""), "term_record_sets",
              population=count(db, "SELECT COUNT(*) AS n FROM tdr_term_record_sets WHERE status='active' AND matched_count IS NOT NULL")),
        check("record_sets_broken", "Kaynakta kaldırılan kolona veya tabloya dayanan kayıt düzeyi terim bağları",
              "Koşuldaki kolon veya tablo kaynakta artık yok; bağ hangi kayıtları kastettiğini yitirdi. Koşulu güncelleyin veya "
              "bağı kullanım dışı bırakın.",
              "low", [r for r in rows(db, """SELECT r.id, r.code, r.summary AS title, r.conditions_json, t.status AS table_status
              FROM tdr_term_record_sets r JOIN tdr_data_tables t ON t.id=r.table_id WHERE r.status='active' ORDER BY r.code""")
                      if r["table_status"] == "removed" or _removed_condition(db, r["conditions_json"])][:200],
              "term_record_sets", population=count(db, "SELECT COUNT(*) AS n FROM tdr_term_record_sets WHERE status='active'")),
    ]


def _removed_condition(db, conditions_json):
    conditions = json.loads(conditions_json or "[]")
    names = _names(db, conditions)
    return len(names) < len({c["column_id"] for c in conditions}) or any(c["status"] != "active" for c in names.values())


# ------------------------------------------------------------------ başlangıç verisi ve kayıt

def seed(db):
    for code, (value, description) in DEFAULT_POLICIES.items():
        db.execute("INSERT INTO tdr_policies (code, value_json, description) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                   (code, json.dumps(value), description))
    now = utcnow()
    for key, (definition, examples, handling) in DEFAULT_CLASSES.items():
        db.execute("""INSERT INTO tdr_data_classification_levels (classification, definition, examples, handling, created_at)
            VALUES (?,?,?,?,?) ON CONFLICT DO NOTHING""", (key, definition, examples, handling, now))
    db.lock("datagov:levels")
    if one(db, "SELECT 1 AS x FROM tdr_data_criticality_levels LIMIT 1"):
        return
    for level in DEFAULT_LEVELS:
        db.execute("""INSERT INTO tdr_data_criticality_levels (name, position, definition, criteria, requirements, cde,
            dq_required, review_months, questions, active, created_at) VALUES (?,?,?,?,?,?,?,?,?,1,?) ON CONFLICT DO NOTHING""",
                   (level["name"], level["position"], level["definition"], level["criteria"], level["requirements"],
                    level["cde"], level["dq_required"], level["review_months"], DEFAULT_QUESTIONS.get(level["name"]), now))
    # İlk kurulum: önceden "kritik" işaretli terimler CDE seviyesine alınır (tanım değişikliği değil, sınıflandırma geçişi).
    top = one(db, "SELECT id FROM tdr_data_criticality_levels WHERE cde=1 ORDER BY position LIMIT 1")
    if top:
        db.execute("UPDATE tdr_glossary_terms SET criticality_id=? WHERE is_critical=1 AND criticality_id IS NULL",
                   (top["id"],))


def register(app):
    app.route("GET", API + "/datagov/definitions", definitions)
    app.route("POST", API + "/data_criticality_levels/{id}/propose", level_propose)
    app.route("POST", API + "/data_criticality_levels/{id}/decide", level_decide)
    app.route("POST", API + "/datagov/record-sets/preview", preview)
    app.route("POST", API + "/data_tables/{id}/record-sets/bulk", bulk_records)
    app.route("POST", API + "/datagov/criticality-suggest", criticality_suggest)               # K-071
