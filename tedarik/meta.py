"""Meta veri: arayüz formları, listeler ve Excel başlıkları için tek kaynak (KS GRC `/api/metadata` karşılığı).

Yanıt, oturumdaki kişinin yetkisine göre süzülür: görüntüleyemediği kaynak listelenmez, yazamadığı kaynakta
`can_write` yanlıştır. Arayüz düğmeleri buna göre çizilir; asıl denetim her zaman sunucudadır.
"""
from . import auth as authz, crud
from .http import API
from .labels import field
from .schema import RESOURCES

HIDDEN = {"idempotency"}
# DNT-AN-50 (K-068): dış denetçinin meta verisinde yalnızca izinli yollarındaki kaynaklar bulunur (http.EXTERNAL_PATHS)
# ve hiçbir kaynakta yazma yoktur; menü ve düğmeler buna göre çizilir
EXTERNAL_RESOURCES = {"audits", "findings", "evidence", "executions", "evidence_requests", "workpapers", "certifications",
                      "standards", "clauses", "controls"}


def describe(res, principal, db=None):
    fields = []
    for name, column in res.columns.items():
        if name in res.private:
            continue
        target = next((r.name for r in RESOURCES.values() if r.table == column.ref), None) if column.ref else None
        item = {"name": name, "label": field(name, res.name), "kind": column.kind, "required": name in res.required,
                "readonly": name in res.readonly, "ref": target}
        if name in res.enums or name in res.choices:
            # K-075: kurumun düzenlediği listede pasif değer `active: false` taşır; form yeni seçimde göstermez
            item["options"] = [{"value": o["value"], "label": o["label"], **({} if o["active"] else {"active": False})}
                               for o in crud.options(db, res, name)]
        fields.append(item)
    can_write = authz.can_write(principal, res)
    if can_write and res.write_guard and db is not None:        # politikaya bağlı yazma (K-054)
        try:
            res.write_guard(db, principal)
        except authz.Forbidden:
            can_write = False
    return {"name": res.name, "label": res.label, "module": res.module, "api": list(res.api), "write": res.write,
            # rol listeli kaynakların yazması özel uç noktadandır (ör. denetim, kontrol sonucu)
            "can_write": can_write and ("create" in res.api or "update" in res.api or res.write_roles is not None),
            "search": list(res.search), "filters": sorted(res.filters), "unit_scoped": res.scope is not None,
            "people": list(res.people), "fields": fields}


def metadata(c):
    resources = {}
    for res in RESOURCES.values():
        if res.name in HIDDEN or not c.app.enabled(res.module) or not res.api:
            continue
        if res.read_roles and c.principal.role not in res.read_roles:
            continue
        if c.principal.external and res.name not in EXTERNAL_RESOURCES:
            continue
        resources[res.name] = describe(res, c.principal, c.db)
        if c.principal.external:
            resources[res.name]["can_write"] = False
    user = c.principal.public()
    if user.get("external") and c.app.enabled("grc"):   # KNT-AN-44 (K-067): kurumun açtığı süzülmüş uyum görünümü
        from .modules.core import policy
        user["compliance_view"] = bool(policy(c.db, "external.compliance_view", False))
    out = {"resources": resources, "modules": list(c.app.config.modules),
           "roles": [{"value": k, "label": v} for k, v in authz.ROLES.items()],
           "auth_mode": c.app.config.auth_mode, "user": user, "app_name": c.app.config.app_name,
           "unit_scope_descendants": crud.hierarchical_scope(c.db),          # PLT-AN-10 (K-075)
           "permissions": {need: c.principal.role != "MACHINE" and c.principal.can(need) and
                           (not c.principal.external or need == "read") for need in authz.NEEDED}, "mfa": _mfa(c)}
    if c.principal.external and c.app.enabled("grc"):          # DNT-AN-41 (K-068): SoA menüsü politikaya bağlı
        from .modules.core import policy
        out["external_soa"] = bool(policy(c.db, "audit.external_soa", False))
    return out


def _mfa(c):
    """Sol alttaki İki adım düğmesi için kişinin kendi TOTP durumu (yalnızca yerel oturum; K-073)."""
    if c.app.config.auth_mode != "local" or c.principal.auth_type != "session":
        return None
    from . import mfa
    return {"mode": mfa.mode(c.db), "enabled": mfa.active(c.db, c.principal.user_id)}


def register(app):
    app.route("GET", API + "/metadata", metadata)
