"""Kişi alanları kullanıcıya bağlıdır (K-050, analiz Ö5: PLT-AN-42, RSK-AN-08, VY-AN-07, FRM-AN-27).

Sahip, sorumlu, gözden geçiren gibi alanlar platform kullanıcısının **kullanıcı adını** tutar; kullanıcı adı tekil ve
değişmez olduğundan görünen ad değişse de iş kişiden kopmaz, eş adlı iki kişi birbirinin işini görmez.

- Kayıt yazılırken (`crud.insert` / `crud.update`) alana yazılan değer kullanıcı adına çevrilir: kullanıcı adı aynen
  ya da görünen ad (büyük/küçük harf ve Türkçe harf farkı gözetmeden) tek bir etkin kullanıcıyla eşleşirse.
- Eşleşmeyen, birden çok kullanıcıyla eşleşen veya devre dışı / erişim süresi dolmuş kullanıcıyı gösteren değer
  kişilerin (arayüz, API, MCP) işleminde reddedilir; `people.require_user` politikası false ise kabul edilir ve sağlık
  kontrolünde listelenir. Sistem yolları (demo, veri taşıma, otomatik kurallar), toplayıcı ve yalnızca yerelde açılan
  geliştirici kimliği değeri çevirebiliyorsa çevirir, reddetmez.
- Değişmeyen eski değer (kayıt başka bir alanı için düzenlenirken) yeniden denetlenmez.
- Açılışta ve demo yüklemesinden sonra `migrate` eski metinleri eşler: görünen adı tek bir kullanıcıyla (etkin veya
  devre dışı) eşleşen değer kullanıcı adına çevrilir. Değişmez kayıtlar ve sonuçlanıp kilitlenmiş satırlar olduğu gibi
  kalır (tarihsel kayıt).
- Kurum dışı kişi veya rol içeren alanlar bilinçli olarak kapsam dışıdır (`EXCLUDED`).
"""
from datetime import date

from .db import rows

# kaynak -> kişi alanları (kullanıcı tarafından doldurulan ve bir platform kullanıcısını gösteren alanlar)
FIELDS = {
    # çekirdek ve firma
    "suppliers": ("owner",), "firm_relations": ("owner",), "processes": ("owner",), "org_units": ("manager",),
    "engagements": ("business_owner",), "responsibilities": ("person",), "platform_access_reviews": ("reviewer",),
    "survey_campaigns": ("owner",), "survey_invitations": ("respondent",),       # davetli doğrulaması (PRF-AN-26)
    # risk
    "supplier_risks": ("owner",), "risk_actions": ("owner",), "risk_cycles": ("owner",), "kris": ("owner",),
    "privacy_breaches": ("owner",), "rcsa_items": ("respondent",),
    # doküman
    "documents": ("owner", "reviewer", "approver"),
    # uyum ve denetim
    "objectives": ("owner",), "controls": ("owner", "performer"), "findings": ("owner",), "grc_actions": ("owner",),
    "audit_universe": ("owner",), "certifications": ("owner",), "obligations": ("owner",),
    "auditor_competences": ("username",),                                   # K-068 (DNT-AN-07)
    "policy_exceptions": ("owner",), "evidence_requests": ("assignee",), "access_reviews": ("reviewer",),
    "control_tasks": ("assignee",),
    # süreklilik
    "bias": ("owner",), "bc_plans": ("owner",), "bc_exercises": ("facilitator",), "bc_incidents": ("commander",),
    "bc_exercise_programs": ("owner",),
    # veri yönetişimi
    "data_domains": ("owner", "steward"), "data_sources": ("owner", "steward", "custodian"),
    "data_tables": ("owner", "steward", "custodian"), "glossary_terms": ("owner", "steward"),
    "retention_rules": ("owner",), "processing_activities": ("owner",), "disposal_runs": ("owner",),
    "subject_requests": ("owner",), "lineage_jobs": ("owner",), "dq_rules": ("owner",),
    "regulation_assessments": ("owner",), "ai_systems": ("owner", "technical_owner"),
}
# Bilinçli olarak kapsam dışı (kurum dışı kişi, rol veya dış sistemden gelen değer):
EXCLUDED = {
    "cmdb_cis.owner": "ServiceNow'dan gelir; CMDB'deki sahip bilgisidir",
    "access_review_items.person": "gözden geçirilen dış sistemdeki hesap sahibi; platform kullanıcısı olmayabilir",
    "bc_plan_steps.responsible": "süreklilik planında adım sorumlusu bir roldür (ör. Kriz yöneticisi)",
    "bc_incident_tasks.responsible": "plandan kopyalanan rol",
    "bc_exercise_participants.name": "tatbikat katılımcısı (çağrı ağacındaki kişi) kurum dışından olabilir",
    "audits.lead_auditor": "dış denetimde baş denetçi kurum dışından olabilir",
    "audits.auditors": "denetim ekibi (serbest liste, kurum dışı kişiler olabilir)",
}
OPEN_EXCLUDED = ("closed", "completed", "cancelled", "canceled", "archived", "retired", "rejected", "withdrawn",
                 "superseded", "ended", "done", "expired", "obsolete", "inactive", "disposed", "answered", "resolved")


def _policy(db, code, default):
    from .modules.core import policy
    return policy(db, code, default)


def lookup(db, value, *, any_state=False):
    """Değeri kullanıcıya çevirir. Dönüş: (kullanıcı adı veya None, sorun metni veya None).
    any_state=True: devre dışı ve süresi dolmuş kullanıcı da kabul edilir (göç ve sağlık kontrolü)."""
    value = str(value or "").strip()
    if not value:
        return None, None
    found = rows(db, "SELECT u.id, u.username, u.is_active, a.expires_on FROM users u LEFT JOIN tdr_user_access a "
                     "ON a.user_id=u.id WHERE u.username=?", (value,))
    if not found:
        found = rows(db, "SELECT u.id, u.username, u.is_active, a.expires_on FROM users u LEFT JOIN tdr_user_access a "
                         "ON a.user_id=u.id WHERE tdr_fold(u.display_name)=tdr_fold(?) OR tdr_fold(u.username)=tdr_fold(?)",
                     (value, value))
        if not any_state:
            active = [u for u in found if _usable(u)]
            found = active or found
    if not found:
        return None, f"«{value}» bir platform kullanıcısı değil"
    if len(found) > 1:
        return None, f"«{value}» birden çok kullanıcıyla eşleşiyor; kullanıcı adını seçin"
    user = found[0]
    if not any_state and not user["is_active"]:
        return None, f"«{value}» hesabı devre dışı"
    if not any_state and not _usable(user):
        return None, f"«{value}» kullanıcısının erişim süresi dolmuş"
    return user["username"], None


def _usable(user):
    return bool(user["is_active"]) and not (user["expires_on"] and str(user["expires_on"])[:10] < date.today().isoformat())


STRICT_AUTH = ("session", "api_key")     # kişinin arayüz/API/MCP işlemi; dev (yalnızca yerel), toplayıcı ve sistem yolları
                                         # değeri çevirebiliyorsa çevirir, reddetmez (sağlık kontrolü listeler)


def _strict(principal):
    return principal is not None and principal.auth_type in STRICT_AUTH


def normalize(db, res, data, current, principal):
    """crud yazma yolunda: kişi alanlarını kullanıcı adına çevirir; kişilerin işleminde eşleşmeyeni reddeder."""
    from .crud import Invalid
    from .labels import field
    for name in res.people:
        if name not in data:
            continue
        value = data[name]
        if value is None or not str(value).strip():
            data[name] = None
            continue
        value = str(value).strip()
        if current is not None and value == (current.get(name) or ""):
            data[name] = value                      # değişmeyen eski değer yeniden denetlenmez
            continue
        username, problem = lookup(db, value)
        if username:
            data[name] = username
        elif _strict(principal) and _policy(db, "people.require_user", True):
            raise Invalid(f"{field(name, res.name)}: {problem}. Listeden bir kullanıcı seçin.")
        else:
            data[name] = value


def require(db, value, label, principal=None):
    """Özel uç noktalar için: değeri etkin kullanıcının kullanıcı adına çevirir; olmazsa (kişi işleminde) reddeder."""
    from .crud import Invalid
    username, problem = lookup(db, value)
    if username:
        return username
    if problem and (_strict(principal) and _policy(db, "people.require_user", True)):
        raise Invalid(f"{label}: {problem}. Listeden bir kullanıcı seçin.")
    return str(value or "").strip() or None


def is_me(principal, value):
    return bool(value) and principal is not None and value == principal.username


def _resources(wanted):
    """Açık modüllerin kişi alanı taşıyan kaynakları. wanted(kaynak) süzgeçtir (modül açık mı, okunabilir mi)."""
    from .schema import RESOURCES
    for name in FIELDS:
        res = RESOURCES.get(name)
        if res is not None and res.people and wanted(res):
            yield res


def migrate(db, modules, principal=None):
    """Eski metinleri kullanıcı adına eşler (tekrar çalıştırılabilir). modules: açık modüller.
    Dönüş: {kaynak.alan: değişen satır}."""
    from . import audit
    users = rows(db, "SELECT username, display_name FROM users")
    if not users:
        return {}
    usernames = {u["username"] for u in users}
    changed = {}
    for res in _resources(lambda r: r.module in modules and not r.immutable):
        lock = f" AND NOT ({res.locked_when.replace('OLD.', '')})" if res.locked_when else ""
        for name in res.people:
            values = [r["v"] for r in rows(db, f"SELECT DISTINCT {name} AS v FROM {res.table} WHERE {name} IS NOT NULL "
                                               f"AND {name}<>''")]
            for value in values:
                if value in usernames:
                    continue
                username, _ = lookup(db, value, any_state=True)
                if not username:
                    continue
                count = db.execute(f"UPDATE {res.table} SET {name}=? WHERE {name}=?{lock}", (username, value)).rowcount
                if count:
                    changed[f"{res.name}.{name}"] = changed.get(f"{res.name}.{name}", 0) + count
    if changed:
        from .auth import Principal
        actor = principal or Principal("system", "ADMIN", "system", "Kişi alanı eşleme")
        audit.log(db, actor, "MIGRATE", "people", None, {"eşlenen": changed}, description="Kişi alanları kullanıcı adına "
                  "eşlendi (K-050)")
    return changed


def _open(res):
    """Açık kayıt koşulu: durum kapanmış değil, kayıt pasif değil, kilitli değil."""
    parts = []
    if "status" in res.fields:
        parts.append("COALESCE(status,'') NOT IN (" + ",".join(f"'{s}'" for s in OPEN_EXCLUDED) + ")")
    if "active" in res.fields:
        parts.append("COALESCE(active,1)=1")
    if res.locked_when:
        parts.append(f"NOT ({res.locked_when.replace('OLD.', '')})")
    return " AND ".join(parts) or "1=1"


def health_items(db, readable):
    """(bağlı olmayan, devre dışı/süresi dolmuş kullanıcıya atanmış, kişi alanı dolu açık kayıt sayısı).
    readable(kaynak adı) okunabilen kaynakları süzer. Her madde kendi kaynağını taşır."""
    users = {u["username"]: u for u in rows(db, "SELECT u.username, u.display_name, u.is_active, a.expires_on FROM users u "
                                                "LEFT JOIN tdr_user_access a ON a.user_id=u.id")}
    from .labels import field
    unlinked, inactive = [], []
    # Tüm kaynakların dolu kişi alanları tek sorguda (kaynak başına sorgu yerine): satır = (kaynak, kayıt, alan, değer);
    # sıra kaynak, kayıt kimliği ve alan sırasıdır (öncekiyle aynı).
    resources, parts = [], []
    for res in _resources(lambda r: readable(r.name) and not r.immutable):
        title = next((f for f in ("code", "title", "name") if f in res.fields), "id")
        label = next((f for f in ("title", "name", "role") if f in res.fields), None)
        chosen = {title, label}
        slots = ", ".join(f"{s} AS c_{s}" if s in chosen else f"NULL AS c_{s}" for s in ("code", "title", "name", "role"))
        for n, f in enumerate(res.people):
            parts.append(f"SELECT {len(resources)} AS r_i, id, {n} AS f_i, {slots}, {f} AS v FROM {res.table} "
                         f"WHERE {_open(res)} AND {f} IS NOT NULL AND {f}<>''")
        resources.append((res, title, label))
    found = rows(db, " UNION ALL ".join(parts) + " ORDER BY r_i, id, f_i") if parts else []
    population = len({(r["r_i"], r["id"]) for r in found})
    for r in found:
        res, title, label = resources[r["r_i"]]
        f, value = res.people[r["f_i"]], str(r["v"])
        item = {"id": r["id"], "resource": res.name, "code": r["c_code"] or f"{res.label} #{r['id']}",
                "title": r[f"c_{label}"] if label and label != title else (r["c_name"] or r["c_title"] or ""),
                "field": f}
        user = users.get(value)
        if user is None:
            item["detail"] = f"{res.label} · {field(f, res.name)}: «{value}» kullanıcıya bağlı değil"
            unlinked.append(item)
        elif not _usable(user):
            why = "devre dışı" if not user["is_active"] else "erişim süresi dolmuş"
            item["detail"] = f"{res.label} · {field(f, res.name)}: {user['display_name'] or value} ({why})"
            inactive.append(item)
    return unlinked, inactive, population


def policy_items(db):
    """Kişi gösteren politika değerleri (CMDB risk sahibi) kullanıcıya bağlı mı?"""
    out = []
    for p in rows(db, "SELECT id, code, value_json FROM tdr_policies WHERE code='cmdb.rules'"):
        import json
        try:
            owner = (json.loads(p["value_json"]) or {}).get("risk_owner")
        except (TypeError, ValueError, AttributeError):
            owner = None
        if owner and not lookup(db, owner)[0]:
            out.append({"id": p["id"], "resource": "policies", "code": p["code"], "title": "CMDB risk sahibi",
                        "detail": f"cmdb.rules risk_owner: «{owner}» etkin bir kullanıcı değil; kural riskleri "
                                  "Yöneticiye atanır"})
    return out


def directory(db, include_inactive=True):
    """Kişi adları: kullanıcı adı, görünen ad, etkin mi (arayüzde ad gösterimi ve seçici)."""
    out = []
    for u in rows(db, "SELECT u.username, u.display_name, u.is_active, a.expires_on FROM users u LEFT JOIN tdr_user_access a "
                      "ON a.user_id=u.id ORDER BY u.display_name, u.username"):
        if include_inactive or _usable(u):
            out.append({"username": u["username"], "display_name": u["display_name"] or u["username"],
                        "active": _usable(u)})
    return out
