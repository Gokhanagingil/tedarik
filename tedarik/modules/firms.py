"""K-044: firma modeli. Tedarikçi, müşteri, iş ortağı, bayi, danışman, belgelendirme kuruluşu... aynı tüzel kişi
bir kez kaydedilir (firma), ilişkiler firmaya eklenir.

- Firma ana kaydı tarihsel adıyla `tdr_suppliers` tablosunda ve `/suppliers` uç noktasında durur; 22 modülün
  tedarikçi bağı (angajman, sözleşme, risk, BİA, KVKK işleyen...) olduğu gibi geçerli kalır.
- Her ilişki `tdr_firm_relations` satırıdır: tür, durum, sahip, başlangıç/bitiş. Bir firmada her türden bir satır
  olur; ilişki silinmez, sona erdirilir.
- Tedarikçi ilişkisinin durumu firmanın tedarikçi yaşam döngüsünden (`suppliers.status`) gelir; kritiklik ve segment
  de tedarikçi ilişkisinin özelliğidir. Tedarikçiye özgü sayım ve takvimler yalnızca tedarikçi ilişkisi olan
  firmaları sayar (`supplier_only`).
- Şirketler (K-018) risk, BİA ve CMDB kapsamıdır; müşteri şirketi bir firmaya bağlanır (`companies.firm_id`) ve
  firmaya müşteri ilişkisi eklenir. Bağsız açılan müşteri şirketi VKN veya adla var olan firmaya bağlanır, yoksa
  firma açılır; böylece aynı kurum iki kez girilmez.
- `suppliers.relation_kinds` sona ermemiş ilişki türlerinin sunucuda tutulan özetidir (liste ve rozetler için).
- Sona ermiş ilişki yeniden başlatılınca önceki dönem (başlangıç–bitiş, sahip, not) değiştirilemez
  `tdr_firm_relation_periods` kaydına yazılır; ilişki satırı yeni dönemi gösterir (FRM-AN-09, K-064).
- VKN biçimi (Türkiye'de 10 hane VKN / 11 hane TCKN) `firm.tax_id_check` parametresiyle denetlenir; aynı VKN'li
  firma varsa ileti o firmanın kodunu söyler (FRM-AN-12, K-064).
"""
from datetime import date
import re

from .. import audit, crud
from ..db import fold, one, rows, utcnow
from ..schema import RESOURCES, Resource, fk

M = "core"

RELATIONS = ("supplier", "customer", "partner", "dealer", "consultant", "certification_body", "auditor",
             "regulator", "group_company", "other")
RELATION_STATUSES = ("prospect", "active", "suspended", "ended")
# tedarikçi yaşam döngüsü -> tedarikçi ilişkisinin durumu (çıkış süreci bitene dek ilişki sürer)
SUPPLIER_STATUS = {"prospect": "prospect", "active": "active", "suspended": "suspended", "offboarding": "active",
                   "terminated": "ended"}
SUPPLIER_ONLY_FIELDS = ("status", "tier", "segment")    # tedarikçi ilişkisine ait; başka firmada değiştirilmez
START_STATUSES = ("prospect", "active")                 # sonradan eklenen tedarikçi ilişkisi: tedarikçi durumu

FIRM_RELATIONS = Resource("firm_relations", "Firma İlişkileri", {
    "supplier_id": fk("suppliers"), "relation": "TEXT NOT NULL", "status": "TEXT NOT NULL DEFAULT 'active'",
    "owner": "TEXT", "start_date": "DATE", "end_date": "DATE", "note": "TEXT",
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, unique=(("supplier_id", "relation"),), search=("owner", "note"), machine="r",
    enums={"relation": RELATIONS, "status": RELATION_STATUSES})

# FRM-AN-09 (K-064): ilişkinin önceki dönemleri. İlişki satırı güncel dönemi tutar; yeniden başlatılan ilişkinin
# kapanmış dönemi buraya bir kez yazılır ve değiştirilemez.
RELATION_PERIODS = Resource("firm_relation_periods", "İlişki Dönemleri", {
    "relation_id": fk("firm_relations"), "relation": "TEXT NOT NULL", "owner": "TEXT", "start_date": "DATE",
    "end_date": "DATE", "note": "TEXT", "recorded_by": "TEXT", "created_at": "TIMESTAMP NOT NULL"},
    module=M, api=("list", "get"), write="admin", immutable=True, machine="r", search=("note",),
    enums={"relation": RELATIONS})
TURKEY = {"turkiye", "tr", "tur", "turkey", "turkiye cumhuriyeti", "republic of turkiye"}


def supplier_only(alias=""):
    """Tedarikçi ilişkisi olan firmalar (her durumda; yaşam döngüsü süzgeci `status` alanıyla ayrıca yapılır)."""
    column = f"{alias}.id" if alias else "id"
    return f"{column} IN (SELECT supplier_id FROM tdr_firm_relations WHERE relation='supplier')"


def is_supplier(db, firm_id):
    return one(db, "SELECT 1 AS x FROM tdr_firm_relations WHERE supplier_id=? AND relation='supplier'",
               (firm_id,)) is not None


def parse_kinds(value):
    """'supplier, customer' -> ('supplier', 'customer'); bilinmeyen tür reddedilir, sıra RELATIONS sırasıdır."""
    if value is None or value == "":
        return ()
    if not isinstance(value, str):
        raise crud.Invalid("relation_kinds virgülle ayrılmış ilişki türleri olmalı (ör. supplier,customer)")
    from ..db import fold
    from ..labels import CHOICES
    by_label = {fold(label): key for key, label in CHOICES["firm_relations.relation"].items()}   # Excel: Türkçe ad
    asked = [v.strip() for v in value.split(",") if v.strip()]
    asked = [v if v in RELATIONS else by_label.get(fold(v), v) for v in asked]
    unknown = [v for v in asked if v not in RELATIONS]
    if unknown:
        raise crud.Invalid("Bilinmeyen ilişki türü: " + ", ".join(unknown))
    return tuple(k for k in RELATIONS if k in asked)


def kinds_of(db, firm_id):
    found = {r["relation"] for r in rows(db, "SELECT relation FROM tdr_firm_relations WHERE supplier_id=? "
                                             "AND status<>'ended'", (firm_id,))}
    return ",".join(k for k in RELATIONS if k in found) or None


def refresh_kinds(db, firm_id):
    db.execute("UPDATE tdr_suppliers SET relation_kinds=? WHERE id=?", (kinds_of(db, firm_id), firm_id))


def add_relation(db, firm_id, relation, principal=None, *, owner=None, start=None, note=None, status=None,
                 restart=False):
    """İlişki yoksa ekler (varsa dokunmaz) ve kimliğini döner. Tedarikçi ilişkisinin durumu yaşam döngüsünden gelir.
    restart: sona ermiş ilişki yeniden başlatılır (önceki dönem geçmişe yazılır; ör. şirket bağı yeniden kuruldu)."""
    existing = one(db, "SELECT id, status FROM tdr_firm_relations WHERE supplier_id=? AND relation=?",
                   (firm_id, relation))
    if existing:
        if restart and existing["status"] == "ended" and relation != "supplier":
            crud.update(db, FIRM_RELATIONS, existing["id"], {"status": status or "active"}, principal)
            if principal is not None:
                audit.log(db, principal, "UPDATE", "firm_relations", existing["id"],
                          {"status": status or "active", "reason": "ilişki yeniden başlatıldı (şirket bağı)"})
        return existing["id"]
    payload = {"supplier_id": firm_id, "relation": relation, "owner": owner, "note": note,
               "start_date": start or date.today().isoformat()}
    if status and relation != "supplier":
        payload["status"] = status
    record_id = crud.insert(db, FIRM_RELATIONS, {k: v for k, v in payload.items() if v is not None}, principal)
    if principal is not None:
        audit.log(db, principal, "CREATE", "firm_relations", record_id, payload)
    return record_id


# ---- firma (suppliers) kancaları

def clean_tax_id(db, tax_id, country):
    """FRM-AN-12 (K-064): VKN boşlukları atılır; Türkiye'deki (ülke boş veya Türkiye) firmada 10 haneli VKN veya
    11 haneli TCKN olmalı. Denetim `firm.tax_id_check` parametresiyle kapatılabilir; yabancı firmada biçim serbesttir."""
    if tax_id in (None, ""):
        return None
    value = re.sub(r"\s+", "", str(tax_id))
    if not value:
        return None
    from .core import policy
    domestic = not str(country or "").strip() or fold(country).strip() in TURKEY
    if domestic and policy(db, "firm.tax_id_check", True) is not False \
            and not (value.isascii() and value.isdigit() and len(value) in (10, 11)):
        raise crud.Invalid("tax_id: Türkiye'deki firmada vergi kimlik no 10 haneli VKN veya şahıs firmasında 11 haneli "
                           "TCKN olmalı (yalnızca rakam). Yabancı firmada önce Ülke alanını doldurun (firm.tax_id_check)")
    return value


def archive_period(db, relation, principal=None):
    """Sona ermiş ilişkinin dönemini değiştirilemez geçmişe yazar (FRM-AN-09)."""
    crud.insert(db, RELATION_PERIODS, {
        "relation_id": relation["id"], "relation": relation["relation"], "owner": relation.get("owner"),
        "start_date": relation.get("start_date"), "end_date": relation.get("end_date") or date.today().isoformat(),
        "note": relation.get("note"), "recorded_by": getattr(principal, "username", None) or "system"})


def _firm_rules(db, data, current, principal):
    if current is None:
        if data.get("tax_id") is not None:
            data["tax_id"] = clean_tax_id(db, data["tax_id"], data.get("country"))
        kinds = parse_kinds(data.get("relation_kinds")) or ("supplier",)   # eski istemci: tedarikçi kaydı açar
        data["relation_kinds"] = ",".join(kinds)
        if "other" in kinds and not (data.get("description") or "").strip():
            raise crud.Invalid("description: 'Diğer' ilişki türünde açıklamaya ilişkinin ne olduğunu yazın")
        if "supplier" not in kinds:           # tedarikçi alanları anlamsız: formun gizli varsayılanları yazılmaz
            for field in SUPPLIER_ONLY_FIELDS:
                data.pop(field, None)
        _no_duplicate(db, data.get("name"), data.get("tax_id"))
        return
    changed = [f for f in SUPPLIER_ONLY_FIELDS if f in data and data[f] != current.get(f)]
    if changed and not is_supplier(db, current["id"]):
        raise crud.Invalid(f"{changed[0]}: Tedarikçi durumu, kritiklik ve segment yalnızca tedarikçi ilişkisi olan "
                           "firmada değiştirilir; önce firmaya tedarikçi ilişkisi ekleyin")
    if "tax_id" in data or "country" in data:
        value = clean_tax_id(db, data.get("tax_id", current.get("tax_id")), data.get("country", current.get("country")))
        if "tax_id" in data:
            data["tax_id"] = value
    if "name" in data or "tax_id" in data:
        merged = {**current, **data}
        _no_duplicate(db, merged["name"], merged.get("tax_id"), current["id"])
    if "relation_kinds" in data:
        raise crud.Invalid("İlişkiler firmanın İlişkiler bölümünden eklenir veya sona erdirilir")
    if "owner" in data and (data["owner"] or None) != (current.get("owner") or None):
        _sync_supplier_owner(db, current["id"], data["owner"], principal)
    if "status" in data and data["status"] != current["status"]:
        relation = one(db, "SELECT * FROM tdr_firm_relations WHERE supplier_id=? AND relation='supplier'",
                       (current["id"],))
        if relation:
            state = SUPPLIER_STATUS[data["status"]]
            end = (relation["end_date"] or date.today().isoformat()) if state == "ended" else None
            start = relation["start_date"]
            if relation["status"] == "ended" and state != "ended":      # FRM-AN-09: yeni dönem bugün başlar
                archive_period(db, relation, principal)
                start = date.today().isoformat()
            db.execute("UPDATE tdr_firm_relations SET status=?, start_date=?, end_date=?, updated_at=? WHERE id=?",
                       (state, start, end, utcnow(), relation["id"]))
            data["relation_kinds"] = kinds_of(db, current["id"])


def _sync_supplier_owner(db, firm_id, owner, principal):
    """FRM-AN-22 (K-060): tedarikçi ilişkisinin sahibi firmanın "İlişki sahibi" alanıdır; firma alanı değişince
    tedarikçi ilişkisi satırı da değişir (pano ve otomatik kontrol firma alanına bakar)."""
    relation = one(db, "SELECT id, owner FROM tdr_firm_relations WHERE supplier_id=? AND relation='supplier'",
                   (firm_id,))
    if relation and (relation["owner"] or None) != (owner or None):
        db.execute("UPDATE tdr_firm_relations SET owner=?, updated_at=? WHERE id=?", (owner or None, utcnow(),
                                                                                      relation["id"]))
        if principal is not None:
            audit.log(db, principal, "UPDATE", "firm_relations", relation["id"],
                      {"owner": owner or None, "reason": "firmanın ilişki sahibi değişti"})


def _no_duplicate(db, name, tax_id, exclude=None):
    """Aynı kurum iki kez girilmez: VKN tekildir (veritabanı); VKN'siz kayıtta aynı ad da başka firmada olamaz.
    Denetim kilit altında yapılır: aynı adla eşzamanlı iki istek sıraya girer, ikincisi ilkini görür (FRM-AN-13).
    VKN çakışmasında ileti çakışan firmanın kodunu ve adını söyler (FRM-AN-12)."""
    db.lock("firm-name")
    tax_id = str(tax_id).strip() if tax_id else None
    if tax_id:
        other = one(db, "SELECT code, name FROM tdr_suppliers WHERE tax_id=? AND id<>?", (tax_id, exclude or 0))
        if other:
            raise crud.Conflict(f"tax_id: Bu VKN {other['code']} ({other['name']}) firmasında kayıtlı. Aynı firmaysa "
                                "yeni kayıt açmayın, o firmaya ilişki ekleyin")
    if not name:
        return
    found = same_name(db, name, tax_id, exclude)     # VKN'li kayıt yalnızca VKN'siz aynı adlı kayıtla çakışır
    if found:
        raise crud.Invalid(f"name: Bu adla kayıtlı firma var ({found[0]['code']}). Aynı firmaysa yeni kayıt açmayın, "
                           "o firmaya ilişki ekleyin; farklı tüzel kişiyse vergi numarasını girin")


def _firm_created(db, firm_id, data, principal):
    for kind in parse_kinds(data.get("relation_kinds")):
        add_relation(db, firm_id, kind, principal, owner=data.get("owner"),
                     note=data.get("description") if kind == "other" else None)
    refresh_kinds(db, firm_id)


# ---- ilişki kancaları

def _relation_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    if current is not None:
        for key in ("supplier_id", "relation"):
            if key in data and data[key] != current[key]:
                raise crud.Invalid("İlişkinin firması ve türü değiştirilemez; ilişkiyi sona erdirip yenisini ekleyin")
    firm = crud.get(db, RESOURCES["suppliers"], merged["supplier_id"])
    if firm.get("merged_into_id") and principal is not None:
        require_open_firm(db, firm["id"])
    if current is None and one(db, "SELECT 1 AS x FROM tdr_firm_relations WHERE supplier_id=? AND relation=?",
                               (merged["supplier_id"], merged["relation"])):
        raise crud.Invalid("Bu firmada bu ilişki türü zaten var; var olan ilişkinin durumunu güncelleyin")
    if merged["relation"] == "supplier":
        if current is None and data.get("status"):   # var olan firmaya sonradan eklenen tedarikçi ilişkisi
            if data["status"] not in START_STATUSES:
                raise crud.Invalid("status: Yeni tedarikçi ilişkisi Aday veya Sürüyor durumunda başlar")
            if firm["status"] != data["status"]:
                db.execute("UPDATE tdr_suppliers SET status=?, updated_at=? WHERE id=?",
                           (data["status"], utcnow(), firm["id"]))
                if principal is not None:
                    audit.log(db, principal, "UPDATE", "suppliers", firm["id"],
                              {"status": data["status"], "reason": "tedarikçi ilişkisi eklendi"})
                firm = {**firm, "status": data["status"]}
        # FRM-AN-22 (K-060): tedarikçi ilişkisinin sahibi ile firmanın ilişki sahibi tek değerdir
        owner = (merged.get("owner") or "").strip() or None
        if current is None and owner is None:
            data["owner"] = merged["owner"] = firm.get("owner")
        elif (current is None or "owner" in data) and owner != (firm.get("owner") or None):
            db.execute("UPDATE tdr_suppliers SET owner=?, updated_at=? WHERE id=?", (owner, utcnow(), firm["id"]))
            if principal is not None:
                audit.log(db, principal, "UPDATE", "suppliers", firm["id"],
                          {"owner": owner, "reason": "tedarikçi ilişkisinin sahibi değişti"})
        derived = SUPPLIER_STATUS[firm["status"]]
        if current is not None and "status" in data and data["status"] != current["status"]:
            raise crud.Invalid("Tedarikçi ilişkisinin durumu firmanın tedarikçi durumundan gelir "
                               "(firma → Düzenle → Tedarikçi durumu)")
        data["status"] = merged["status"] = derived
    if current is None and not data.get("start_date"):          # ilişki, aksi belirtilmedikçe bugün başlar
        data["start_date"] = merged["start_date"] = date.today().isoformat()
    if current is not None and current["status"] == "ended" and merged.get("status") != "ended":
        # FRM-AN-09 (K-064): yeniden başlatma. Kapanan dönem geçmişe yazılır; yeni dönem bugün (veya verilen tarihte)
        # başlar, eski bitiş tarihi temizlenir.
        archive_period(db, current, principal)
        if not data.get("start_date") or str(data["start_date"]) == str(current.get("start_date")):
            data["start_date"] = merged["start_date"] = date.today().isoformat()
        data["end_date"] = merged["end_date"] = None
    if merged["relation"] == "other" and not (merged.get("note") or "").strip():
        raise crud.Invalid("note: 'Diğer' ilişki türünde ilişkinin ne olduğunu açıklayın")
    if merged.get("status") == "ended" and not merged.get("end_date"):
        data["end_date"] = merged["end_date"] = date.today().isoformat()
    if merged.get("start_date") and merged.get("end_date") and str(merged["end_date"]) < str(merged["start_date"]):
        raise crud.Invalid("end_date: Bitiş tarihi başlangıçtan önce olamaz")
    if current is not None:              # özet, kaydedilecek durumla birlikte hesaplanır
        others = {r["relation"] for r in rows(db, "SELECT relation FROM tdr_firm_relations WHERE supplier_id=? "
                                                  "AND status<>'ended' AND id<>?", (current["supplier_id"], current["id"]))}
        if merged["status"] != "ended":
            others.add(merged["relation"])
        db.execute("UPDATE tdr_suppliers SET relation_kinds=? WHERE id=?",
                   (",".join(k for k in RELATIONS if k in others) or None, current["supplier_id"]))


def _relation_created(db, relation_id, data, principal):
    refresh_kinds(db, data["supplier_id"])


# ---- şirket (K-018) bağı

COMPANY_RELATION = {"customer": "customer", "own": "group_company"}


def _company_rules(db, data, current, principal):
    if data.get("parent_id") is not None:                       # FRM-AN-01: üst şirket zinciri kendine dönmez
        from .core import _no_cycle
        _no_cycle(db, "tdr_companies", current, data["parent_id"],
                  "parent_id: Şirket kendisinin veya bağlı şirketinin altına bağlanamaz")
    merged = {**(current or {}), **data}
    firm_id = merged.get("firm_id")
    if "firm_id" not in data and "kind" not in data:
        return
    if firm_id:
        firm = crud.get(db, RESOURCES["suppliers"], firm_id)
        if firm.get("merged_into_id") and (current is None or firm_id != current.get("firm_id")):
            raise crud.Invalid("firm_id: Bu firma başka bir firmayla birleştirildi; birleştirilen firmayı seçin")
        other = one(db, "SELECT code FROM tdr_companies WHERE firm_id=? AND id<>?", (firm_id, (current or {}).get("id", 0)))
        if other:
            raise crud.Invalid(f"firm_id: Bu firma zaten {other['code']} şirketine bağlı")
    if current is None:
        return
    old_firm, old_kind = current.get("firm_id"), current.get("kind") or "own"
    if old_firm and (old_firm != firm_id or old_kind != merged.get("kind")):    # FRM-AN-11: eski bağ sona erer
        _end_company_relation(db, old_firm, COMPANY_RELATION[old_kind], current, principal)
    if firm_id:
        add_relation(db, firm_id, COMPANY_RELATION[merged["kind"]], principal, restart=True)
        refresh_kinds(db, firm_id)


def _end_company_relation(db, firm_id, relation, company, principal):
    """FRM-AN-11 (K-064): şirketin firma bağı veya türü değişince eski firmadaki Müşteri / Grup şirketi ilişkisi sona
    erdirilir (`company.end_relation_on_change`, varsayılan açık). Kapatılırsa ilişki elle sona erdirilir."""
    from .core import policy
    if policy(db, "company.end_relation_on_change", True) is False:
        return
    row = one(db, "SELECT id FROM tdr_firm_relations WHERE supplier_id=? AND relation=? AND status<>'ended'",
              (firm_id, relation))
    if not row:
        return
    crud.update(db, FIRM_RELATIONS, row["id"], {"status": "ended"}, principal)
    if principal is not None:
        audit.log(db, principal, "UPDATE", "firm_relations", row["id"],
                  {"status": "ended", "reason": f"{company['code']} şirketinin firma bağı veya türü değişti"})


def same_name(db, name, tax_id=None, exclude=None):
    """Aynı adlı (Türkçe harf katlamalı) firmalar. VKN verilmişse yalnızca VKN'si boş olanlar: farklı VKN'li aynı adlı
    kurum başka bir tüzel kişidir."""
    sql = "SELECT id, code FROM tdr_suppliers WHERE tdr_fold(name)=tdr_fold(?)"
    args = [name]
    if tax_id:
        sql += " AND (tax_id IS NULL OR tax_id='')"
    if exclude:
        sql += " AND id<>?"
        args.append(exclude)
    return rows(db, sql + " ORDER BY id", tuple(args))


def norm_name(name):
    """Ad benzerliği için: noktalama ve yaygın şirket eklerini atar ('ABC Bilişim A.Ş.' ~ 'abc bilisim').
    İçe aktarım ve yeni firma formu aynı işlevi kullanır (FRM-AN-36, K-060)."""
    words = re.sub(r"[^a-z0-9 ]", " ", " ".join(fold(name or "").split()).replace(".", "")).split()
    return " ".join(w for w in words if w not in {"as", "ltd", "sti", "san", "tic", "ve", "inc", "llc", "gmbh"})


def similar_firms(db, name, exclude=None, limit=5):
    """Adı norm_name ile aynı olan firmalar (kod ve ad). Engellemez; kullanıcıya uyarı olarak gösterilir."""
    key = norm_name(name)
    if not key:
        return []
    found = [{"id": r["id"], "code": r["code"], "name": r["name"]}
             for r in rows(db, "SELECT id, code, name FROM tdr_suppliers ORDER BY id")
             if r["id"] != exclude and norm_name(r["name"]) == key]
    return found[:limit]


def match_firm(db, name, tax_id):
    """VKN eşleşmesi önceliklidir; olmazsa aynı adlı tek firma aranır."""
    tax_id = str(tax_id).strip() if tax_id else None
    if tax_id:
        found = one(db, "SELECT id FROM tdr_suppliers WHERE tax_id=?", (tax_id,))
        if found:
            return found["id"]
    found = same_name(db, name, tax_id)
    return found[0]["id"] if len(found) == 1 else None


def link_company(db, company, principal=None):
    """Müşteri şirketini firmaya bağlar; firma yoksa açar. Bağlanan firmanın kimliğini, bağlanamadıysa (eşleşme
    belirsiz veya firma başka şirkete bağlı) None döner; şirket kaydı yine açılır, firma elle seçilir."""
    firm_id = match_firm(db, company["name"], company.get("tax_id"))
    if firm_id is None and same_name(db, company["name"], (company.get("tax_id") or "").strip() or None):
        return None                       # aynı adlı birden çok firma: hangisi olduğu elle seçilir (Firma kaydı alanı)
    if firm_id is None:
        firm_id = crud.insert(db, RESOURCES["suppliers"], {
            "name": company["name"], "tax_id": (company.get("tax_id") or "").strip() or None,
            "country": company.get("country"), "relation_kinds": "customer",
            "description": " ".join(filter(None, (f"Müşteri şirket kaydından ({company['code']}) oluşturuldu.",
                                                  company.get("description"))))}, principal)
        if principal is not None:
            audit.log(db, principal, "CREATE", "suppliers", firm_id, {"from_company": company["code"]})
    elif one(db, "SELECT 1 AS x FROM tdr_companies WHERE firm_id=?", (firm_id,)):
        return None                       # firma başka bir şirkete bağlı: elle karar verilir
    db.execute("UPDATE tdr_companies SET firm_id=? WHERE id=?", (firm_id, company["id"]))
    add_relation(db, firm_id, "customer", principal, restart=True)
    refresh_kinds(db, firm_id)
    return firm_id


def _company_created(db, company_id, data, principal):
    company = {**data, "id": company_id}
    if data.get("firm_id"):
        add_relation(db, data["firm_id"], COMPANY_RELATION[data.get("kind") or "own"], principal)
        refresh_kinds(db, data["firm_id"])
    elif (data.get("kind") or "own") == "customer":
        link_company(db, company, principal)


def sync_supplier_owners(db):
    """FRM-AN-22 (K-060): tedarikçi ilişkisi satırının sahibi firmanın ilişki sahibine eşitlenir (kaynak firma alanı)."""
    db.execute("""UPDATE tdr_firm_relations SET owner=(SELECT s.owner FROM tdr_suppliers s WHERE s.id=supplier_id)
        WHERE relation='supplier' AND COALESCE(owner, '') <> COALESCE((SELECT s.owner FROM tdr_suppliers s
        WHERE s.id=supplier_id), '')""")


def backfill(db):
    """Göç (K-044): ilişkisi olmayan her firmaya yaşam döngüsünden tedarikçi ilişkisi; bağsız her müşteri şirketine
    firma (VKN veya adla eşleşen ya da yeni). Kendi şirketimiz yalnızca VKN eşleşirse bağlanır (grup şirketi).
    Veri silinmez; tekrar çalıştırmak sonucu değiştirmez."""
    for firm in rows(db, """SELECT id, status, owner, created_at FROM tdr_suppliers s WHERE NOT EXISTS
            (SELECT 1 FROM tdr_firm_relations r WHERE r.supplier_id=s.id) ORDER BY id"""):
        state = SUPPLIER_STATUS.get(firm["status"], "active")
        start = str(firm["created_at"] or "")[:10] or None
        db.execute("""INSERT INTO tdr_firm_relations (supplier_id, relation, status, owner, start_date, end_date,
            note, created_at) VALUES (?,?,?,?,?,?,?,?)""",
                   (firm["id"], "supplier", state, firm["owner"], start,
                    date.today().isoformat() if state == "ended" else None,
                    "Firma modeline geçişte tedarikçi kaydından aktarıldı", utcnow()))
        refresh_kinds(db, firm["id"])
    for company in rows(db, "SELECT * FROM tdr_companies WHERE firm_id IS NULL ORDER BY id"):
        if company["kind"] == "customer":
            try:                          # biçimi geçersiz eski VKN göçü durdurmaz; şirket sağlık kontrolünde görünür
                with db.savepoint():
                    link_company(db, company)
            except crud.Invalid:
                pass
        elif (company["tax_id"] or "").strip():
            row = one(db, "SELECT id FROM tdr_suppliers WHERE tax_id=?", (company["tax_id"].strip(),))
            found = row["id"] if row else None
            if found and not one(db, "SELECT 1 AS x FROM tdr_companies WHERE firm_id=?", (found,)):
                db.execute("UPDATE tdr_companies SET firm_id=? WHERE id=?", (found, company["id"]))
                add_relation(db, found, "group_company")
                refresh_kinds(db, found)


def require_open_firm(db, firm_id, field="supplier_id"):
    """FRM-AN-14 (K-064): birleştirilerek kapatılmış firmaya yeni bağ kurulmaz; kayıtlar birleştirilen firmada açılır."""
    firm = one(db, "SELECT s.merged_into_id, t.code FROM tdr_suppliers s LEFT JOIN tdr_suppliers t ON t.id=s.merged_into_id "
                   "WHERE s.id=?", (firm_id,))
    if firm and firm["merged_into_id"]:
        raise crud.Invalid(f"{field}: Bu firma {firm['code']} firmasıyla birleştirildi; kaydı {firm['code']} firmasına "
                           "bağlayın")


def open_firm_rule(res, field="supplier_id"):
    """Kaynağa birleştirilmiş firma denetimini ekler (yalnızca firma bağı yeni kurulduğunda)."""
    previous = res.before_save

    def rules(db, data, current, principal):
        value = data.get(field)
        if value and (current is None or value != current.get(field)):
            require_open_firm(db, value, field)
        if previous:
            previous(db, data, current, principal)
    res.before_save = rules


def require_supplier(res, what):
    """Kaydın firması tedarikçi ilişkisi taşımalı (angajman, performans, anket hedefi, BİA tedarikçisi, aday, teklif).
    Yalnızca firma değişince denetlenir; ilişkisi sonradan sona eren tedarikçinin geçmiş kayıtları etkilenmez."""
    previous = res.before_save

    def rules(db, data, current, principal):
        supplier_id = data.get("supplier_id")
        if supplier_id and (current is None or supplier_id != current.get("supplier_id")):
            require_open_firm(db, supplier_id)
            if not is_supplier(db, supplier_id):
                raise crud.Invalid(f"supplier_id: {what} yalnızca tedarikçi ilişkisi olan firmaya açılır; "
                                   "önce firmaya tedarikçi ilişkisi ekleyin")
        if previous:
            previous(db, data, current, principal)
    res.before_save = rules


def attach():
    """Çekirdek kaynaklar tanımlandıktan sonra kancaları bağlar (core.py çağırır)."""
    suppliers, companies, engagements = RESOURCES["suppliers"], RESOURCES["companies"], RESOURCES["engagements"]
    suppliers.before_save = _firm_rules
    suppliers.after_insert = _firm_created
    FIRM_RELATIONS.before_save = _relation_rules
    FIRM_RELATIONS.after_insert = _relation_created
    previous = companies.before_save

    def company_rules(db, data, current, principal):
        if previous:
            previous(db, data, current, principal)
        _company_rules(db, data, current, principal)
    companies.before_save = company_rules
    companies.after_insert = _company_created
    require_supplier(engagements, "Angajman")


def firm_context(db, firm_id):
    """Firma 360 için ilişkiler ve bağlı şirketler."""
    order = {k: i for i, k in enumerate(RELATIONS)}
    relations = sorted(rows(db, "SELECT * FROM tdr_firm_relations WHERE supplier_id=?", (firm_id,)),
                       key=lambda r: (r["status"] == "ended", order.get(r["relation"], 99)))
    companies = rows(db, "SELECT id, code, name, kind, tax_id, active FROM tdr_companies WHERE firm_id=? ORDER BY code",
                     (firm_id,))
    periods = {}
    for p in rows(db, """SELECT p.* FROM tdr_firm_relation_periods p JOIN tdr_firm_relations r ON r.id=p.relation_id
            WHERE r.supplier_id=? ORDER BY p.start_date DESC, p.id DESC""", (firm_id,)):
        periods.setdefault(p["relation_id"], []).append(p)
    for r in relations:
        r["periods"] = periods.get(r["id"], [])
    return relations, companies
