"""Firma ve tedarikçi işlemleri (K-064, analiz Bölüm 02).

- Yaşam döngüsü (FRM-AN-18): durum geçişleri, gerekçe istenen durumlar, Aktif'e geçiş ön koşulları ve yalnızca
  Yönetici'nin yapabildiği geçişler `policies` tablosundadır; kural kişinin yaptığı her değişiklikte (genel
  düzenleme dahil) sunucuda uygulanır. Sistem işlemleri (göç, demo, içe aktarım) kuralı atlar.
- Çıkış (FRM-AN-19): Çıkış sürecindeki tedarikçide politika maddeleri işaretlenir; açık angajman, sözleşme, SLA,
  risk ve kişisel veri işleme bağları kendiliğinden listelenir. `supplier.offboarding_block` açıksa liste
  tamamlanmadan tedarikçi sona erdirilemez.
- Kritiklik dayanağı (FRM-AN-20): ölçütler ve eşikler politikadadır; seçilen ölçütlerin puanı seviye önerir,
  farklı seçimde gerekçe istenir. Angajman kritikliğinin gerektirdiği seviyenin altında kalan tedarikçi Firma 360
  ve sağlık kontrolünde uyarı verir.
- Firma birleştirme (FRM-AN-14): Yönetici, mükerrer firmanın bağlı kayıtlarını hedef firmaya taşır; kapanan
  firmanın kodu ve kaydı korunur (`merged_into_id`), değiştirilemez ve kilitli kayıtlar eski firmada kalır.
- Kaynak sistem eşlemesini taşıma (FRM-AN-35) gerekçeli ve denetim izlidir.
- Sözleşme takvimi (FRM-AN-29, FRM-AN-31): günlük iş durumu tarihe göre günceller ve sorumlulara bildirim yazar.
"""
import json
from datetime import date

from .. import audit, auth as authz, crud
from ..db import one, rows, utcnow
from ..http import API
from ..labels import choice
from ..schema import RESOURCES, Resource, fk
from . import firms, reminder
from .core import (ACTIVATION_DEFAULT, ACTIVATION_REQUIREMENTS, OFFBOARDING_CHECKLIST, SOURCE_REFS,
                   STATUS_APPROVAL_DEFAULT, STATUS_REASON_DEFAULT, STATUS_TRANSITIONS, SUPPLIERS, TIER_CRITERIA, TIERS,
                   _may_read, contract_owners, contracts_due, human, policy)

M = "core"
SYSTEM = authz.Principal("system", "ADMIN", "system", "Sözleşme takvimi")

OFFBOARDING = Resource("offboarding_checks", "Çıkış Kontrol Listesi", {
    "supplier_id": fk("suppliers"), "item": "TEXT NOT NULL", "label": "TEXT", "done": "INTEGER NOT NULL DEFAULT 0",
    "note": "TEXT", "checked_by": "TEXT", "checked_at": "TIMESTAMP"},
    module=M, unique=(("supplier_id", "item"),), api=("list", "get"), search=("label", "note"), machine="r",
    readonly=("checked_by", "checked_at"))


def _label(status):
    return choice("suppliers", "status", status)


def _list(db, code, default):
    value = policy(db, code, None)
    return list(value) if isinstance(value, list) else list(default)


# ------------------------------------------------------------------ yaşam döngüsü (FRM-AN-18)

def transitions(db):
    value = policy(db, "supplier.status_transitions", None)
    return value if isinstance(value, dict) else {k: list(v) for k, v in STATUS_TRANSITIONS.items()}


def _requirement_met(db, firm, key):
    """None: ön koşul bu kurulumda anlamsız (ilgili modül kapalı)."""
    fid = firm["id"]
    if key == "owner":
        return bool(firm.get("owner"))
    if key == "tier_basis":
        return bool(firm.get("tier_assessed_at"))
    if key == "contract":
        return one(db, "SELECT 1 AS x FROM tdr_contracts WHERE supplier_id=? AND status IN ('draft','active','expiring')",
                   (fid,)) is not None
    if key == "risk":
        if not db.columns("tdr_supplier_risks"):
            return None
        return one(db, "SELECT 1 AS x FROM tdr_supplier_risks WHERE supplier_id=? AND last_assessed_at IS NOT NULL",
                   (fid,)) is not None
    if key == "dpa":
        if not db.columns("tdr_processing_processors"):
            return None
        return one(db, """SELECT 1 AS x FROM tdr_processing_processors p JOIN tdr_processing_activities a
            ON a.id=p.activity_id WHERE p.supplier_id=? AND a.status<>'retired' AND p.role='processor'
            AND COALESCE(p.dpa_signed, 0)=0""", (fid,)) is None
    return None


def requirement_state(db, firm):
    """Aktif'e geçiş ön koşulları ve karşılanıp karşılanmadığı (supplier.activation_requirements)."""
    out = []
    for key in _list(db, "supplier.activation_requirements", ACTIVATION_DEFAULT):
        met = _requirement_met(db, firm, key) if key in ACTIVATION_REQUIREMENTS else None
        if met is not None:
            out.append({"key": key, "label": ACTIVATION_REQUIREMENTS[key], "met": met})
    return out


def _lifecycle_rules(db, data, current, principal):
    if current is None:
        return
    if current.get("merged_into_id") and human(principal):
        raise crud.Invalid("Bu firma başka bir firmayla birleştirildi; kayıt kapalıdır. Birleştirilen firmada çalışın")
    new = data.get("status")
    changing = new is not None and new != current["status"]
    if "status_reason" in data and not changing:
        if " ".join(str(data["status_reason"] or "").split()) != (current.get("status_reason") or ""):
            raise crud.Invalid("status_reason: Gerekçe durum değişikliğiyle birlikte yazılır (Durumu değiştir)")
        data.pop("status_reason")
    if "tier" in data and data["tier"] != current.get("tier") and current.get("tier_assessed_at") and human(principal):
        raise crud.Invalid("tier: Kritiklik dayanağı belirlenmiş tedarikçide seviye Kritiklik belirle işlemiyle değişir "
                           "(ölçütler ve gerekçe)")
    if not changing:
        return
    reason = " ".join(str(data.get("status_reason") or "").split()) or None
    data.update(status_reason=reason, status_changed_at=utcnow(),
                status_changed_by=getattr(principal, "username", None) or "system")
    if not human(principal) or not firms.is_supplier(db, current["id"]):
        return                                   # sistem işlemi; tedarikçi olmayan firmayı firms kuralı reddeder
    allowed = transitions(db).get(current["status"], [])
    if new not in allowed:
        raise crud.Invalid(f"status: «{_label(current['status'])}» durumundan «{_label(new)}» durumuna geçilmez; "
                           + ("geçilebilecek durumlar: " + ", ".join(f"«{_label(s)}»" for s in allowed) if allowed
                              else "bu durumdan geçiş tanımlı değil") + " (supplier.status_transitions)")
    if new in _list(db, "supplier.status_approval", STATUS_APPROVAL_DEFAULT) and principal.role != "ADMIN":
        raise crud.Forbidden(f"«{_label(new)}» durumuna geçişi yalnızca Yönetici yapar (supplier.status_approval)")
    if new in _list(db, "supplier.status_reason_statuses", STATUS_REASON_DEFAULT) and len(reason or "") < 10:
        raise crud.Invalid(f"status_reason: «{_label(new)}» durumuna geçişte en az 10 karakter gerekçe yazın "
                           "(supplier.status_reason_statuses)")
    if new == "active" and current["status"] in ("prospect", "terminated"):
        missing = [r["label"] for r in requirement_state(db, {**current, **data}) if not r["met"]]
        if missing:
            raise crud.Invalid("status: Aktif durumuna geçiş için eksik ön koşullar: " + "; ".join(missing)
                               + " (supplier.activation_requirements)")
    if new == "terminated" and policy(db, "supplier.offboarding_block", False) is True:
        state = offboarding_state(db, current["id"], None)
        missing = [i["label"] for i in state["checklist"] if not i["done"]] + [g["label"] for g in state["open"]
                                                                               if g["blocking"]]
        if missing:
            raise crud.Invalid("status: Çıkış tamamlanmadan tedarikçi sona erdirilemez; açık maddeler: "
                               + "; ".join(missing) + " (supplier.offboarding_block)")


def lifecycle(c):
    """Durumu değiştir penceresi: geçilebilecek durumlar, gerekçe/Yönetici şartı, Aktif ön koşulları, çıkış listesi."""
    authz.check(c.principal, SUPPLIERS, "read")
    firm = crud.get(c.db, SUPPLIERS, c.params["id"])
    reason = set(_list(c.db, "supplier.status_reason_statuses", STATUS_REASON_DEFAULT))
    approval = set(_list(c.db, "supplier.status_approval", STATUS_APPROVAL_DEFAULT))
    can = authz.can_write(c.principal, SUPPLIERS) and not firm.get("merged_into_id")
    targets = [{"value": s, "label": _label(s), "needs_reason": s in reason, "admin_only": s in approval,
                "allowed": can and (s not in approval or c.principal.role == "ADMIN")}
               for s in transitions(c.db).get(firm["status"], [])]
    return {"status": firm["status"], "status_reason": firm.get("status_reason"),
            "status_changed_at": firm.get("status_changed_at"), "status_changed_by": firm.get("status_changed_by"),
            "targets": targets, "requirements": requirement_state(c.db, firm)
            if firm["status"] in ("prospect", "terminated") else [],
            "offboarding": offboarding_state(c.db, firm["id"], c.principal),
            "offboarding_block": policy(c.db, "supplier.offboarding_block", False) is True}


# ------------------------------------------------------------------ çıkış kontrol listesi (FRM-AN-19)

def checklist_items(db):
    value = policy(db, "supplier.offboarding_checklist", None)
    return value if isinstance(value, list) and value else [dict(i) for i in OFFBOARDING_CHECKLIST]


def offboarding_state(db, firm_id, principal):
    """Politika maddeleri (işaret, not, kim, ne zaman) ve kapanmamış bağlı kayıtlar. principal verilirse bağlı kayıt
    listesi okuma yetkisine göre süzülür."""
    stored = {r["item"]: r for r in rows(db, "SELECT * FROM tdr_offboarding_checks WHERE supplier_id=?", (firm_id,))}
    checklist = [{"key": i["key"], "label": i["label"], "done": bool((stored.get(i["key"]) or {}).get("done")),
                  "note": (stored.get(i["key"]) or {}).get("note"),
                  "checked_by": (stored.get(i["key"]) or {}).get("checked_by"),
                  "checked_at": (stored.get(i["key"]) or {}).get("checked_at")} for i in checklist_items(db)]
    groups = (
        ("engagements", "Açık angajmanlar", True, "tdr_engagements", """SELECT id, code, status, description AS title
            FROM tdr_engagements WHERE supplier_id=? AND status IN ('planned','active','ending') ORDER BY code"""),
        ("contracts", "Kapanmamış sözleşmeler", True, "tdr_contracts", """SELECT id, code, title, status
            FROM tdr_contracts WHERE supplier_id=? AND status IN ('draft','active','expiring') ORDER BY code"""),
        ("sla_definitions", "Etkin SLA tanımları", False, "tdr_sla_definitions", """SELECT d.id, d.code, d.name AS title
            FROM tdr_sla_definitions d JOIN tdr_engagements e ON e.id=d.engagement_id WHERE e.supplier_id=?
            AND d.active=1 ORDER BY d.code"""),
        ("supplier_risks", "Açık riskler", False, "tdr_supplier_risks", """SELECT id, code, title, status
            FROM tdr_supplier_risks WHERE supplier_id=? AND status IN ('open','in_treatment') ORDER BY code"""),
        ("processing_activities", "Kişisel veri işleme faaliyetleri (veri iadesi / imha)", False,
         "tdr_processing_processors", """SELECT a.id, a.code, a.name AS title, a.status FROM tdr_processing_processors p
            JOIN tdr_processing_activities a ON a.id=p.activity_id WHERE p.supplier_id=? AND a.status<>'retired'
            ORDER BY a.code"""))
    open_links = []
    for res, label, blocking, table, sql in groups:
        if not db.columns(table) or (principal is not None and not _may_read(principal, res)):
            continue
        items = rows(db, sql, (firm_id,))
        if res == "supplier_risks" and items and principal is not None:     # RSK-AN-56 (K-075): gizli müşteri riski
            from .risks import visible_ids
            seen = visible_ids(db, principal, [i["id"] for i in items])
            items = [i for i in items if i["id"] in seen]
        if items:
            open_links.append({"resource": res, "label": label, "blocking": blocking, "items": items[:50],
                               "count": len(items)})
    return {"checklist": checklist, "open": open_links,
            "complete": all(i["done"] for i in checklist) and not any(g["blocking"] for g in open_links)}


def offboarding_view(c):
    authz.check(c.principal, SUPPLIERS, "read")
    return offboarding_state(c.db, crud.get(c.db, SUPPLIERS, c.params["id"])["id"], c.principal)


def offboarding_check(c):
    """Çıkış maddesini işaretler veya işareti kaldırır (not ile); denetim izine yazılır."""
    authz.require_human(c.principal)
    authz.check(c.principal, SUPPLIERS, "write")
    firm = crud.get(c.db, SUPPLIERS, c.params["id"])
    if firm["status"] not in ("offboarding", "terminated"):
        raise crud.Invalid("Çıkış kontrol listesi Çıkış sürecindeki veya sona ermiş tedarikçide işaretlenir")
    items = {i["key"]: i["label"] for i in checklist_items(c.db)}
    key = (c.body or {}).get("item")
    if key not in items:
        raise crud.Invalid("item: Kontrol listesinde olmayan madde (supplier.offboarding_checklist)")
    done = bool((c.body or {}).get("done"))
    note = " ".join(str((c.body or {}).get("note") or "").split())[:2000] or None
    existing = one(c.db, "SELECT * FROM tdr_offboarding_checks WHERE supplier_id=? AND item=?", (firm["id"], key))
    values = {"label": items[key], "done": int(done), "note": note, "checked_by": c.principal.username,
              "checked_at": utcnow()}
    if existing:
        crud.update(c.db, OFFBOARDING, existing["id"], values, c.principal)
    else:
        crud.insert(c.db, OFFBOARDING, {"supplier_id": firm["id"], "item": key, **values}, c.principal)
    audit.log(c.db, c.principal, "OFFBOARDING", SUPPLIERS.name, firm["id"],
              {"item": key, "label": items[key], "done": done, "note": note,
               "önceki": bool(existing and existing["done"])})
    return offboarding_state(c.db, firm["id"], c.principal)


# ------------------------------------------------------------------ kritiklik dayanağı (FRM-AN-20)

def tier_criteria(db):
    value = policy(db, "supplier.tier_criteria", None)
    return value if isinstance(value, dict) and value.get("criteria") else json.loads(json.dumps(TIER_CRITERIA))


def suggest_tier(criteria, chosen):
    score = sum(c["points"] for c in criteria["criteria"] if c["key"] in chosen)
    limits = criteria["thresholds"]
    return score, ("critical" if score >= limits["critical"] else "important" if score >= limits["important"]
                   else "standard")


def tier_floors(db, firm_id=None):
    """Süren angajmanların kritikliğinin gerektirdiği en düşük tedarikçi seviyesi (engagement_floor): {firma: seviye}.
    firm_id verilmezse tüm firmalar tek sorguda hesaplanır (sağlık kontrolü)."""
    floor_map = tier_criteria(db).get("engagement_floor") or {}
    where, args = ("supplier_id=? AND ", (firm_id,)) if firm_id is not None else ("", ())
    out = {}
    for r in rows(db, f"SELECT DISTINCT supplier_id, criticality FROM tdr_engagements WHERE {where}status IN "
                      "('planned','active','ending')", args):
        level, need = floor_map.get(r["criticality"]), out.get(r["supplier_id"])
        if level in TIERS and (need is None or TIERS.index(level) < TIERS.index(need)):
            out[r["supplier_id"]] = level
    return out


def tier_floor(db, firm_id):
    """Firmanın süren angajmanlarının gerektirdiği en düşük seviye veya None."""
    return tier_floors(db, firm_id).get(firm_id)


def tier_mismatch(db, firm, floors=None):
    """floors: tier_floors(db) sonucu (birçok firma birlikte denetlenirken sorgu tekrarlanmaz)."""
    need = floors.get(firm["id"]) if floors is not None else tier_floor(db, firm["id"])
    return need if need and firm.get("tier") in TIERS and TIERS.index(firm["tier"]) > TIERS.index(need) else None


def tier_info(c):
    authz.check(c.principal, SUPPLIERS, "read")
    firm = crud.get(c.db, SUPPLIERS, c.params["id"])
    criteria = tier_criteria(c.db)
    basis = json.loads(firm["tier_basis"]) if firm.get("tier_basis") else []
    score, suggested = suggest_tier(criteria, basis)
    return {"criteria": criteria["criteria"], "thresholds": criteria["thresholds"], "basis": basis,
            "score": firm.get("tier_score"), "suggested": suggested if firm.get("tier_assessed_at") else None,
            "tier": firm["tier"], "reason": firm.get("tier_reason"), "assessed_at": firm.get("tier_assessed_at"),
            "assessed_by": firm.get("tier_assessed_by"), "floor": tier_floor(c.db, firm["id"])}


def set_tier(c):
    """Kritiklik belirle: seçilen ölçütler, puan, önerilen ve seçilen seviye, gerekçe, kim ve ne zaman (FRM-AN-20)."""
    authz.require_human(c.principal)
    authz.check(c.principal, SUPPLIERS, "write")
    firm = crud.get(c.db, SUPPLIERS, c.params["id"])
    firms.require_open_firm(c.db, firm["id"], "id")
    if not firms.is_supplier(c.db, firm["id"]):
        raise crud.Invalid("Kritiklik yalnızca tedarikçi ilişkisi olan firmada belirlenir")
    criteria = tier_criteria(c.db)
    known = [i["key"] for i in criteria["criteria"]]
    chosen = (c.body or {}).get("criteria") or []
    if not isinstance(chosen, list) or any(k not in known for k in chosen):
        raise crud.Invalid("criteria: Ölçütler politika listesindeki anahtarlardan seçilir (supplier.tier_criteria)")
    chosen = [k for k in known if k in chosen]
    score, suggested = suggest_tier(criteria, chosen)
    tier = (c.body or {}).get("tier") or suggested
    if tier not in TIERS:
        raise crud.Invalid("tier: Kritik, Önemli veya Standart olmalı")
    reason = " ".join(str((c.body or {}).get("reason") or "").split())[:2000] or None
    if tier != suggested and len(reason or "") < 10:
        raise crud.Invalid(f"reason: Önerilen seviyeden («{choice('suppliers', 'tier', suggested)}», {score} puan) farklı "
                           "seçimde en az 10 karakter gerekçe yazın")
    need = tier_floor(c.db, firm["id"])
    if need and TIERS.index(tier) > TIERS.index(need) and len(reason or "") < 10:
        raise crud.Invalid(f"reason: Süren angajmanların kritikliği en az «{choice('suppliers', 'tier', need)}» seviyesini "
                           "gerektiriyor; daha düşük seviye için en az 10 karakter gerekçe yazın")
    now = utcnow()
    c.db.execute("""UPDATE tdr_suppliers SET tier=?, tier_basis=?, tier_score=?, tier_reason=?, tier_assessed_at=?,
        tier_assessed_by=?, updated_at=? WHERE id=?""", (tier, json.dumps(chosen), score, reason, now,
                                                         c.principal.username, now, firm["id"]))
    audit.log(c.db, c.principal, "TIER", SUPPLIERS.name, firm["id"],
              {"önceki": {"tier": firm["tier"], "tier_basis": firm.get("tier_basis"), "tier_score": firm.get("tier_score")},
               "yeni": {"tier": tier, "tier_basis": chosen, "tier_score": score}, "önerilen": suggested,
               "gerekçe": reason})
    return crud.get(c.db, SUPPLIERS, firm["id"])


# ------------------------------------------------------------------ firma birleştirme (FRM-AN-14)

SPECIAL_LINKS = {("suppliers", "merged_into_id"), ("companies", "firm_id")}
FILL_FIELDS = ("tax_id", "country", "city", "website", "owner", "segment")


def _links(db):
    """Firmaya bağlanan (kaynak, alan) çiftleri; tablosu olmayan (kapalı modül) kaynak atlanır."""
    found = []
    for res in RESOURCES.values():
        for name, column in res.columns.items():
            if column.ref == SUPPLIERS.table and (res.name, name) not in SPECIAL_LINKS and db.columns(res.table):
                found.append((res, name))
    return found


def _movable(res, column):
    """Taşınabilir satır koşulu: değiştirilemez kaynak taşınmaz; kilitli satır (ör. tamamlanmış değerlendirme) ve
    hedefte karşılığı olan tekil satır (ör. aynı ilişki türü, aynı tip) eski firmada kalır."""
    if res.immutable:
        return None
    conditions, needs_target = [f"{column}=?"], 0
    if res.locked_when:
        conditions.append(f"NOT ({res.locked_when.replace('OLD.', '')})")
    for unique in res.unique:
        if column in unique:
            others = "".join(f" AND x.{o}={res.table}.{o}" for o in unique if o != column)
            conditions.append(f"NOT EXISTS (SELECT 1 FROM {res.table} x WHERE x.{column}=?{others})")
            needs_target += 1
    if res.columns[column].unique:
        conditions.append(f"NOT EXISTS (SELECT 1 FROM {res.table} x WHERE x.{column}=?)")
        needs_target += 1
    return " AND ".join(conditions), needs_target


def merge_plan(db, source_id, target_id):
    plan = []
    for res, column in _links(db):
        total = one(db, f"SELECT COUNT(*) AS n FROM {res.table} WHERE {column}=?", (source_id,))["n"]
        if not total:
            continue
        rule = _movable(res, column)
        if rule is None:
            plan.append({"res": res, "column": column, "total": total, "movable": 0, "where": None, "args": ()})
            continue
        where, needs = rule
        args = (source_id, *([target_id] * needs))
        movable = one(db, f"SELECT COUNT(*) AS n FROM {res.table} WHERE {where}", args)["n"]
        plan.append({"res": res, "column": column, "total": total, "movable": movable, "where": where, "args": args})
    return plan


def _merge_pair(c, raw):
    authz.require_human(c.principal)
    authz.require(c.principal, "admin")
    source = crud.get(c.db, SUPPLIERS, c.params["id"])
    if not str(raw or "").isdigit():
        raise crud.Invalid("into: Birleştirilecek (kalacak) firmayı seçin")
    target = crud.get(c.db, SUPPLIERS, int(raw))
    if source["id"] == target["id"]:
        raise crud.Invalid("into: Firma kendisiyle birleştirilemez")
    for firm in (source, target):
        if firm.get("merged_into_id"):
            raise crud.Invalid(f"{firm['code']} daha önce başka bir firmayla birleştirildi")
    if source.get("tax_id") and target.get("tax_id") and source["tax_id"] != target["tax_id"]:
        raise crud.Invalid("Firmaların VKN'leri farklı: farklı tüzel kişiler birleştirilmez")
    linked = rows(c.db, "SELECT code, firm_id FROM tdr_companies WHERE firm_id IN (?,?)", (source["id"], target["id"]))
    if len({r["firm_id"] for r in linked}) > 1:
        raise crud.Invalid("İki firma da şirket kaydına bağlı (" + ", ".join(r["code"] for r in linked)
                           + "); önce birinin Firma kaydı bağını kaldırın")
    return source, target


def merge_preview(c):
    source, target = _merge_pair(c, c.query.get("into"))
    plan = merge_plan(c.db, source["id"], target["id"])
    return {"source": {k: source[k] for k in ("id", "code", "name", "tax_id")},
            "target": {k: target[k] for k in ("id", "code", "name", "tax_id")},
            "items": [{"resource": p["res"].name, "label": p["res"].label, "total": p["total"], "movable": p["movable"]}
                      for p in plan],
            "fill": [f for f in FILL_FIELDS if not target.get(f) and source.get(f)],
            "company": one(c.db, "SELECT code FROM tdr_companies WHERE firm_id=?", (source["id"],))}


def merge(c):
    """Mükerrer firmayı hedef firmaya birleştirir: bağlı kayıtlar taşınır, hedefin boş alanları doldurulur, kaynak firma
    kapanır (tedarikçi ise Sona erdi, ilişkileri sona erer), kodu ve kaydı korunur; iki firmanın izine MERGE yazılır."""
    source, target = _merge_pair(c, (c.body or {}).get("into"))
    reason = " ".join(str((c.body or {}).get("reason") or "").split())[:2000]
    if len(reason) < 10:
        raise crud.Invalid("reason: Birleştirme gerekçesi en az 10 karakter olmalı (neden aynı firma olduğunu yazın)")
    c.db.lock("firm-merge")
    target_supplier = firms.is_supplier(c.db, target["id"])
    moved = {}
    for p in merge_plan(c.db, source["id"], target["id"]):
        if p["movable"]:
            c.db.execute(f"UPDATE {p['res'].table} SET {p['column']}=? WHERE {p['where']}", (target["id"], *p["args"]))
        moved[p["res"].name] = {"taşınan": p["movable"], "kalan": p["total"] - p["movable"]}
    company = one(c.db, "SELECT id, code FROM tdr_companies WHERE firm_id=?", (source["id"],))
    if company:
        c.db.execute("UPDATE tdr_companies SET firm_id=? WHERE id=?", (target["id"], company["id"]))
    fill = {f: source[f] for f in FILL_FIELDS if not target.get(f) and source.get(f)}
    today, now = date.today().isoformat(), utcnow()
    c.db.execute("UPDATE tdr_firm_relations SET status='ended', end_date=COALESCE(end_date, ?), updated_at=? "
                 "WHERE supplier_id=? AND status<>'ended'", (today, now, source["id"]))
    note = (f"{today} tarihinde {target['code']} ({target['name']}) firmasıyla birleştirildi "
            f"({c.principal.username}). Gerekçe: {reason}")
    closed = "terminated"
    c.db.execute("""UPDATE tdr_suppliers SET merged_into_id=?, tax_id=NULL, status=?, status_reason=?,
        status_changed_at=?, status_changed_by=?, description=?, updated_at=? WHERE id=?""",
                 (target["id"], closed, "Mükerrer kayıt; birleştirildi", now, c.principal.username,
                  (note + ("\n\n" + source["description"] if source.get("description") else ""))[:4000], now, source["id"]))
    if fill:
        c.db.execute("UPDATE tdr_suppliers SET " + ", ".join(f"{k}=?" for k in fill) + ", updated_at=? WHERE id=?",
                     (*fill.values(), now, target["id"]))
    if not target_supplier and firms.is_supplier(c.db, target["id"]):     # tedarikçi ilişkisi taşındı: durumu da
        c.db.execute("UPDATE tdr_suppliers SET status=?, tier=?, segment=COALESCE(segment, ?) WHERE id=?",
                     (source["status"], source["tier"], source.get("segment"), target["id"]))
    firms.sync_supplier_owners(c.db)
    for firm_id in (source["id"], target["id"]):
        firms.refresh_kinds(c.db, firm_id)
    summary = {"taşınan": moved, "doldurulan": sorted(fill), "şirket": company["code"] if company else None,
               "gerekçe": reason}
    audit.log(c.db, c.principal, "MERGE", SUPPLIERS.name, source["id"], {"hedef": target["code"], **summary},
              description=note)
    audit.log(c.db, c.principal, "MERGE", SUPPLIERS.name, target["id"], {"kaynak": source["code"], **summary},
              description=f"{source['code']} ({source['name']}) bu firmaya birleştirildi. Gerekçe: {reason}")
    return {"source": crud.get(c.db, SUPPLIERS, source["id"]), "target": crud.get(c.db, SUPPLIERS, target["id"]),
            "moved": moved, "filled": sorted(fill)}


# ------------------------------------------------------------------ kaynak sistem eşlemesi (FRM-AN-35, FRM-AN-39)

def move_source_ref(c):
    """Eşlemeyi başka firmaya taşır (yanlış eşleme düzeltmesi); gerekçe ve önceki/yeni firma denetim izinde."""
    authz.require_human(c.principal)
    authz.check(c.principal, SOURCE_REFS, "write")
    ref = crud.get(c.db, SOURCE_REFS, c.params["id"])
    raw = (c.body or {}).get("supplier_id")
    if type(raw) is not int:
        raise crud.Invalid("supplier_id: Eşlemenin taşınacağı firmayı seçin")
    target = crud.get(c.db, SUPPLIERS, raw)
    firms.require_open_firm(c.db, target["id"])
    if target["id"] == ref["supplier_id"]:
        raise crud.Invalid("supplier_id: Eşleme zaten bu firmada")
    reason = " ".join(str((c.body or {}).get("reason") or "").split())[:2000]
    if len(reason) < 10:
        raise crud.Invalid("reason: Taşıma gerekçesi en az 10 karakter olmalı")
    old = one(c.db, "SELECT code FROM tdr_suppliers WHERE id=?", (ref["supplier_id"],))
    c.db.execute("UPDATE tdr_source_refs SET supplier_id=? WHERE id=?", (target["id"], ref["id"]))
    audit.log(c.db, c.principal, "MOVE", SOURCE_REFS.name, ref["id"],
              {"önceki": {"supplier_id": ref["supplier_id"], "firma": old["code"] if old else None},
               "yeni": {"supplier_id": target["id"], "firma": target["code"]},
               "eşleme": f"{ref['source_system']}:{ref['external_id']}", "gerekçe": reason})
    return crud.get(c.db, SOURCE_REFS, ref["id"])


def stale_limit(db):
    days = policy(db, "source_refs.stale_days", 365)
    from ..db import today
    return today(-(days if type(days) is int and days > 0 else 365))


def source_ref_alerts(db, firm_id=None):
    """Uzun süredir görülmeyen eşlemeler ve aynı kaynak sistemde birden çok kimliği olan firmalar."""
    where, args = ("AND supplier_id=?", (firm_id,)) if firm_id else ("", ())
    stale = rows(db, f"""SELECT r.id, r.supplier_id, r.source_system, r.external_id, r.last_seen_at FROM tdr_source_refs r
        WHERE r.last_seen_at IS NOT NULL AND r.last_seen_at < ? {where.replace('supplier_id', 'r.supplier_id')}
        ORDER BY r.last_seen_at""", (stale_limit(db), *args))
    multiple = rows(db, f"""SELECT supplier_id, source_system, COUNT(*) AS n FROM tdr_source_refs WHERE 1=1 {where}
        GROUP BY supplier_id, source_system HAVING COUNT(*) > 1 ORDER BY supplier_id""", args)
    return stale, multiple


# ------------------------------------------------------------------ Firma 360 ekleri

def context_extras(db, firm, principal):
    basis = json.loads(firm["tier_basis"]) if firm.get("tier_basis") else []
    extra = {"tier_floor": tier_floor(db, firm["id"]), "tier_mismatch": tier_mismatch(db, firm),
             "tier_basis_labels": [i["label"] for i in tier_criteria(db)["criteria"] if i["key"] in basis],
             "contract_alerts": contracts_due(db, firm["id"]) if _may_read(principal, "contracts") else []}
    stale, multiple = source_ref_alerts(db, firm["id"])
    extra["source_alerts"] = {"stale": [r["id"] for r in stale], "multiple": [r["source_system"] for r in multiple],
                              "stale_days": policy(db, "source_refs.stale_days", 365)}
    extra["merged_into"] = one(db, "SELECT id, code, name FROM tdr_suppliers WHERE id=?",
                               (firm["merged_into_id"],)) if firm.get("merged_into_id") else None
    extra["merged_from"] = rows(db, "SELECT id, code, name FROM tdr_suppliers WHERE merged_into_id=? ORDER BY code",
                                (firm["id"],))
    return extra


# ------------------------------------------------------------------ sözleşme takvimi (günlük iş)

@reminder
def contract_reminders(db, app):
    """FRM-AN-29, FRM-AN-31: uyarı penceresine giren sözleşme Süresi doluyor, bitişi geçen Süresi doldu olur
    (`contract.auto_status`); sorumlulara (sözleşme sorumlusu, iş sahibi, ilişki sahibi) bildirim yazılır."""
    from ..notify import enqueue
    auto = policy(db, "contract.auto_status", True) is not False
    sent = 0
    for k in contracts_due(db):
        state = k["due_state"]
        if auto and k["status"] != state:
            db.execute("UPDATE tdr_contracts SET status=? WHERE id=?", (state, k["id"]))
            audit.log(db, SYSTEM, "UPDATE", "contracts", k["id"],
                      {"önceki": {"status": k["status"]}, "yeni": {"status": state},
                       "reason": "tarihe göre (günlük iş, contract.auto_status)"})
        owners = contract_owners(db, k)
        if not owners:
            continue
        if state == "expired":
            subject = f"Sözleşmenin süresi doldu: {k['code']} {k['title']}"
            body = f"{k['supplier_name']} ile {k['title']} sözleşmesinin bitiş tarihi ({k['end_date']}) geçti."
        else:
            subject = f"Sözleşme bitişi yaklaşıyor: {k['code']} {k['title']}"
            body = (f"{k['supplier_name']} ile {k['title']} sözleşmesi {k['end_date']} tarihinde bitiyor. Fesih ihbar son "
                    f"günü: {k['notice_deadline']}. Yenileme, yeniden ihale veya çıkış kararı verin.")
        sent += enqueue(db, "contract.ending", subject, body, users=owners, link=f"#/r/contracts/{k['id']}",
                        object_type="contracts", object_id=k["id"],
                        dedupe=f"contract.ending:{k['id']}:{k['end_date']}:{state}") or 0
    return sent


# ------------------------------------------------------------------ kancalar ve uç noktalar

_previous = SUPPLIERS.before_save


def _supplier_rules(db, data, current, principal):
    _lifecycle_rules(db, data, current, principal)
    if _previous:
        _previous(db, data, current, principal)


SUPPLIERS.before_save = _supplier_rules


def register(app):
    app.route("GET", API + "/suppliers/{id}/lifecycle", lifecycle)
    app.route("GET", API + "/suppliers/{id}/offboarding", offboarding_view)
    app.route("POST", API + "/suppliers/{id}/offboarding", offboarding_check)
    app.route("GET", API + "/suppliers/{id}/tier", tier_info)
    app.route("POST", API + "/suppliers/{id}/tier", set_tier)
    app.route("GET", API + "/suppliers/{id}/merge", merge_preview)
    app.route("POST", API + "/suppliers/{id}/merge", merge)
    app.route("POST", API + "/source_refs/{id}/move", move_source_ref)
