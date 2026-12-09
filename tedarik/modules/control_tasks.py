"""Kontrol görevleri: kontrol sahibinin dönemsel icrası (birinci hat), K-038 — grc modülünün parçası.

- Kontrolün icrası (kontrol sahibi veya uygulayıcı kontrolü yapar ve sonucunu kaydeder) ile kontrolün testi (denetçi
  kontrolün etkin çalıştığını sınar, `executions`) ayrı kayıtlardır. Denetçi test sonucuna icra kayıtlarını örneklem
  olarak bağlayabilir; böylece "kontrol her dönem yapıldı mı" sorusu kanıtla yanıtlanır.
- Görev üretimi kontrol tanımındadır (`task_trigger`): none (görev açılmaz), schedule (sıklığa göre dönemsel), event
  (olaya bağlı: olay olduğunda sahibi, uygulayıcı veya yönetici olay açıklamasıyla başlatır). Dönemsel görevin dönemi
  kontrol sıklığından gelir (günlük, haftalık, aylık, üç aylık, altı aylık, yıllık); görev dönem başında açılır, son
  tarih dönem sonu + ek süredir (`task_due_days`). Başlangıç tarihinden (`task_start`) önce görev açılmaz. Sürekli ve
  otomatik kontroller görev üretmez (sistem veya MCP çalıştırır). Geçmiş dönemler için toplu görev açılmaz.
- Görev uygulayıcıya (`performer`; boşsa kontrol sahibine) açılır. Uygulayıcı sahipten farklıysa icra kaydı sahibin
  onayına gider; sahip onaylar veya gerekçeyle iade eder. Sahip kendi icrasını doğrudan tamamlar (sahip kontrolü yapar
  ve sonucunu kendisi kontrol eder).
- Sonuç: effective (istisna yok), exceptions (istisna bulundu), not_performed (yapılamadı), not_applicable (dönemde
  işlem yok). İstisna ve "yapılamadı" açıklama ister. Bulgu istenirse veya kontrol yapılamadıysa görev tamamlanınca
  bulgu açılır (kaynak `control_task`).
- Yetki kişi bazlıdır: icrayı atanan kişi veya kontrol sahibi, onayı sahip veya Yönetici (icra edenden farklı),
  devretme ve iptali sahip veya Yönetici yapar. Atama birim kapsamından daha dardır; Birim Kullanıcısı başka birimin
  kontrolünde yalnızca kendisine atanan görevi icra eder.
- Görevler günlük zamanlanmış işte (notify digest) ve görev ekranı, İşlerim ve kontrol ekranı açıldığında üretilir
  (eksik dönem varsa; aynı dönem iki kez açılmaz).
"""
import json
from datetime import date, timedelta

from .. import audit, auth as authz, crud, files, people as person_fields
from ..db import fold, one, rows, utcnow
from ..http import API, MAX_UPLOAD_BODY
from ..schema import RESOURCES, Resource, fk
from . import reminder
from .core import policy

M = "grc"
CONTRIBUTORS = {"ADMIN", "AUDITOR", "SUPPLIER_MANAGER", "UNIT_USER"}
TRIGGERS = ("none", "schedule", "event")
PERIODIC = ("daily", "weekly", "monthly", "quarterly", "semiannual", "yearly")
RESULTS = ("effective", "exceptions", "not_performed", "not_applicable")
OPEN = ("open", "returned")
ACTIVE = ("open", "returned", "submitted")
MONTHS = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık")
SEVERITY_DAYS = {"critical": 15, "high": 30, "medium": 60, "low": 90}

TASKS = Resource("control_tasks", "Kontrol Görevleri", {
    "code": "TEXT UNIQUE", "control_id": fk("controls"), "title": "TEXT NOT NULL",
    "trigger": "TEXT NOT NULL DEFAULT 'schedule'", "trigger_note": "TEXT", "period_key": "TEXT",
    "period_start": "DATE", "period_end": "DATE", "due_date": "DATE NOT NULL", "assignee": "TEXT NOT NULL",
    "reviewer": "TEXT", "org_unit_id": fk("org_units", False), "status": "TEXT NOT NULL DEFAULT 'open'",
    "result": "TEXT", "population": "INTEGER", "exceptions": "INTEGER", "notes": "TEXT",
    "raise_finding": "INTEGER NOT NULL DEFAULT 0", "finding_severity": "TEXT", "finding_id": fk("findings", False),
    "performed_by": "TEXT", "performed_at": "TIMESTAMP", "submitted_at": "TIMESTAMP", "reviewed_by": "TEXT",
    "reviewed_at": "TIMESTAMP", "review_note": "TEXT", "review_on_behalf": "INTEGER NOT NULL DEFAULT 0",
    "status_note": "TEXT", "cancelled_at": "TIMESTAMP", "created_by": "TEXT",
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="KGR", code_yearly=True, api=("list", "get"), search=("code", "title", "assignee"),
    write_roles=CONTRIBUTORS, unique=(("control_id", "period_key"),), indexes=(("status", "due_date"), ("assignee",)),
    readonly=("trigger", "period_key", "period_start", "period_end", "reviewer", "status", "result", "population",
              "exceptions", "notes", "raise_finding", "finding_severity", "finding_id", "performed_by", "performed_at",
              "submitted_at", "reviewed_by", "reviewed_at", "review_note", "review_on_behalf", "status_note",
              "cancelled_at", "created_by"),
    enums={"trigger": ("schedule", "event"), "status": ("open", "submitted", "returned", "completed", "cancelled"),
           "result": RESULTS, "finding_severity": ("low", "medium", "high", "critical")})
Resource("control_task_evidence", "Kontrol görevine bağlı kanıtlar", {
    "task_id": fk("control_tasks", cascade=True), "evidence_id": fk("evidence", cascade=True)},
    module=M, unique=(("task_id", "evidence_id"),), api=(), search=())
# KNT-AN-16 (K-067): tamamlanmış görev Yöneticinin gerekçesiyle yeniden açılır; ilk icra burada değişmez olarak saklanır
REOPENINGS = Resource("control_task_reopenings", "Kontrol görevi yeniden açma geçmişi", {
    "task_id": fk("control_tasks"), "reason": "TEXT NOT NULL", "previous_json": "TEXT NOT NULL",
    "reopened_by": "TEXT NOT NULL", "reopened_at": "TIMESTAMP NOT NULL"},
    module=M, api=("list",), search=("reason",), immutable=True, write_roles={"ADMIN"}, indexes=(("task_id",),))

DEFAULT_POLICIES = {
    "control_task.event_due_days": (5, "Olaya bağlı kontrol görevinde varsayılan tamamlama süresi (gün)."),
    "control_task.review_days": (5, "Uygulayıcının gönderdiği icranın kontrol sahibince onaylanması için süre (gün); "
                                    "aşılınca sahibe hatırlatma gider ve sağlık kontrolünde görünür."),
    "control_task.four_eyes_criticality": (["critical", "high"], "Bu kritiklikteki kontrollerde icra her zaman ikinci "
                                           "kişinin onayına gider: kontrol sahibi kendi icrasını tek başına tamamlamaz, "
                                           "onaylayan yoksa Yönetici onaylar (KNT-AN-09). Boş liste kuralı kapatır."),
    # K-067 (Bölüm 05 [Eksik])
    "control_task.person_roles": (sorted(CONTRIBUTORS), "Kontrol sahibi, uygulayıcı ve görev devralacak kişi bu rollerden "
                                  "birinde etkin kullanıcı olmalı (KNT-AN-06, KNT-AN-14). Boş liste rol denetimini kapatır; "
                                  "kişinin platform kullanıcısı olması ayrıca people.require_user ile denetlenir."),
    "control_task.note_required_results": (["exceptions", "not_performed", "not_applicable"], "Bu icra sonuçlarında icra "
                                           "notu (gerekçe) zorunludur (KNT-AN-13). not_applicable: dönemde işlem yoksa "
                                           "nedeni kısaca yazılır."),
    "control_task.event_requires_trigger": (True, "true: olaya bağlı görev yalnızca görev üretimi 'Olaya bağlı' veya "
                                                  "'Sıklığa göre dönemsel' olan kontrolde başlatılır; false: görev üretimi "
                                                  "kapalı manuel kontrolde de başlatılabilir (KNT-AN-15)."),
    "control_task.reassign_on_change": (True, "true: kontrolün sahibi veya uygulayıcısı değişince açık görevler yeni "
                                              "kişiye, onay bekleyen icralar yeni sahibe geçer ve görev geçmişine yazılır. "
                                              "Elle devredilmiş görev devralanda kalır (KNT-AN-07)."),
    "control_test.sample_sizes": ({"daily": 25, "weekly": 10, "monthly": 2, "quarterly": 2, "semiannual": 1, "yearly": 1,
                                   "on_demand": 25}, "Denetçi testinde kontrol sıklığına göre önerilen örnek büyüklüğü "
                                  "(icra kaydı sayısı); popülasyondan büyükse popülasyon kadar önerilir. on_demand: "
                                  "ihtiyaca göre / olaya bağlı kontroller (KNT-AN-18)."),
}


def _scope(db, record):
    return [record.get("org_unit_id")]


TASKS.scope = _scope


# ------------------------------------------------------------------ dönemler

def period(frequency, day):
    """(anahtar, başlangıç, bitiş, Türkçe ad): günün içinde bulunduğu takvim dönemi."""
    y, m = day.year, day.month
    if frequency == "daily":
        return day.isoformat(), day, day, day.strftime("%d.%m.%Y")
    if frequency == "weekly":
        start = day - timedelta(days=day.weekday())
        iso = start.isocalendar()
        end = start + timedelta(days=6)
        return (f"{iso[0]}-W{iso[1]:02d}", start, end,
                f"{iso[0]} {iso[1]}. hafta ({start.strftime('%d.%m')}–{end.strftime('%d.%m')})")
    if frequency == "monthly":
        end = (date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1))
        return f"{y}-{m:02d}", date(y, m, 1), end, f"{MONTHS[m - 1]} {y}"
    if frequency == "quarterly":
        q = (m - 1) // 3 + 1
        start = date(y, 3 * q - 2, 1)
        end = date(y + (q == 4), (3 * q) % 12 + 1, 1) - timedelta(days=1)
        return f"{y}-Q{q}", start, end, f"{y} {q}. çeyrek"
    if frequency == "semiannual":
        half = 1 if m <= 6 else 2
        return (f"{y}-H{half}", date(y, 1 if half == 1 else 7, 1), date(y, 6, 30) if half == 1 else date(y, 12, 31),
                f"{y} {half}. yarıyıl")
    if frequency == "yearly":
        return str(y), date(y, 1, 1), date(y, 12, 31), str(y)
    raise ValueError(frequency)


def previous(frequency, day):
    """Önceki dönemin içinden bir gün (demo ve geçmiş görünümü için)."""
    return period(frequency, day)[1] - timedelta(days=1)


# ------------------------------------------------------------------ kişiler

def _names(principal):
    """Oturumdaki kişinin kişi alanlarındaki karşılığı: kullanıcı adı (K-050). Görünen ad eşleştirilmez; eş adlı iki kişi
    birbirinin işini görmez (PLT-AN-42)."""
    return {principal.username}


def username_of(db, person):
    """Kişi alanı kullanıcı adı ya da görünen ad olabilir; bildirim için kullanıcı adına çevirir (tek eşleşme)."""
    if not person:
        return None
    if one(db, "SELECT id FROM users WHERE username=?", (person,)):
        return person
    found = rows(db, "SELECT username FROM users WHERE tdr_fold(display_name)=tdr_fold(?) AND is_active=1", (person,))
    return found[0]["username"] if len(found) == 1 else person


def _same(db, a, b):
    return bool(a and b) and (a == b or username_of(db, a) == username_of(db, b))


def _is(db, principal, person):
    return bool(person) and (person in _names(principal) or username_of(db, person) == principal.username)


def _notify(db, *args, **kw):
    from .. import notify
    return notify.enqueue(db, *args, **kw)


def four_eyes(db, control):
    """Kontrolün kritikliği politikadaki listedeyse icra her zaman ikinci kişinin onayına gider."""
    levels = policy(db, "control_task.four_eyes_criticality", ["critical", "high"])
    return isinstance(levels, list) and bool(control) and (control.get("criticality") or "medium") in levels


def designated(db, task, control):
    """İcrayı onaylayacak kişi: görevin onaylayıcısı, yoksa kontrol sahibi; icrayı yapan kendisi olamaz.
    None: atanmış onaylayıcı yok, Yönetici onaylar."""
    for person in (task.get("reviewer"), (control or {}).get("owner")):
        if person and not _same(db, person, task.get("performed_by")):
            return person
    return None


def admins(db):
    return authz.role_holders(db, ("ADMIN",))           # Entra'da oturum rolü (DNT-AN-13)


def require_contributor(db, username, label, principal):
    """KNT-AN-06, KNT-AN-14 (K-067): kontrol sahibi, uygulayıcı ve görevi devralan kişi görevi yazabilen bir rolde
    (`control_task.person_roles`) etkin, süresi dolmamış ve kurum içi bir kullanıcı olmalı. Kişinin arayüz/API işleminde
    denetlenir; sistem yolları ve yerel geliştirici kimliği (kişi alanlarıyla aynı kural, K-050) reddedilmez."""
    if not username or not person_fields._strict(principal):
        return
    roles = policy(db, "control_task.person_roles", sorted(CONTRIBUTORS))
    if not isinstance(roles, list) or not roles:
        return
    if username not in authz.role_holders(db, roles):
        allowed = ", ".join(authz.ROLES.get(r, r) for r in roles)
        raise crud.Invalid(f"{label}: «{username}» kontrol görevi yazabilen etkin bir kullanıcı değil (izin verilen "
                           f"roller: {allowed}; dış denetçi olamaz). Listeden başka bir kullanıcı seçin.")


def person_rules(db, data, current, principal):
    """grc._control_rules çağırır: değişen sahip ve uygulayıcı görev yazabilen kullanıcı olmalı (KNT-AN-06)."""
    for name, label in (("owner", "Kontrol sahibi"), ("performer", "Uygulayıcı")):
        if name in data and data[name] and data[name] != (current or {}).get(name):
            require_contributor(db, data[name], label, principal)


# ------------------------------------------------------------------ kontrol tanımı kuralları

def control_rules(db, merged):
    """grc._control_rules çağırır: görev üretimi ayarlarının tutarlılığı."""
    trigger = merged.get("task_trigger") or "none"
    if trigger == "none":
        return
    if merged.get("execution_mode") == "automatic":
        raise crud.Invalid("Otomatik kontrol görev üretmez; sonucu sistem veya MCP kaydeder")
    if not (merged.get("performer") or merged.get("owner")):
        raise crud.Invalid("Görev üretimi için kontrol sahibi veya uygulayıcı gerekli")
    if trigger == "schedule" and merged.get("frequency") not in PERIODIC:
        raise crud.Invalid("Dönemsel görev için sıklık günlük, haftalık, aylık, üç aylık, altı aylık veya yıllık olmalı; "
                           "ihtiyaca göre yapılan kontrolde 'olaya bağlı' seçin")
    days = merged.get("task_due_days")
    if days is not None and (type(days) is not int or not 0 <= days <= 90):
        raise crud.Invalid("Ek süre 0–90 gün olmalı")


# ------------------------------------------------------------------ görev açma

def _open_task(db, control, values, principal=None, notify_text=None):
    assignee = control["performer"] or control["owner"]
    assignee = values.pop("assignee", None) or username_of(db, assignee) or assignee
    reviewer = control["owner"] if control["owner"] and not _same(db, assignee, control["owner"]) else None
    task_id = crud.insert(db, TASKS, {
        "control_id": control["id"], "assignee": assignee, "reviewer": username_of(db, reviewer) if reviewer else None,
        "org_unit_id": control["org_unit_id"], "created_by": principal.username if principal else "system", **values}, None)
    task = crud.get(db, TASKS, task_id)
    _notify(db, "control_task.assigned", f"Kontrol görevi: {task['title']}",
            (notify_text or "") + f"Son tarih: {task['due_date']}.\n\nYapılacak: {control['method'] or control['name']}"
            + (f"\nBeklenen sonuç: {control['expected_result']}" if control["expected_result"] else ""),
            users=[username_of(db, assignee)], link=f"#/control-tasks?task={task_id}", object_type="control_tasks",
            object_id=task_id)
    return task


def due_controls(db, today=None, control_id=None):
    """Bu dönemin görevi açılmamış dönemsel kontroller: (kontrol, dönem). control_id verilirse yalnızca o kontrol."""
    today = today or date.today()
    out = []
    only = " AND id=?" if control_id else ""
    for control in rows(db, "SELECT * FROM tdr_controls WHERE active=1 AND task_trigger='schedule' AND "
                            "execution_mode='manual'" + only + " ORDER BY code", (control_id,) if control_id else ()):
        if control["frequency"] not in PERIODIC or not (control["performer"] or control["owner"]):
            continue
        if control["task_start"] and str(control["task_start"])[:10] > today.isoformat():
            continue
        key, start, end, label = period(control["frequency"], today)
        out.append((control, (key, start, end, label)))
    if not out:
        return []
    have = {(r["control_id"], r["period_key"]) for r in rows(
        db, f"SELECT control_id, period_key FROM tdr_control_tasks WHERE period_key IN ({','.join('?' * len(out))})",
        [p[0] for _, p in out])}
    return [(c, p) for c, p in out if (c["id"], p[0]) not in have]


def generate(db, today=None, principal=None, control_id=None):
    """Eksik dönem görevlerini açar (kilit altında, tekrar açmaz). Açılan görev kimlikleri döner."""
    today = today or date.today()
    if not due_controls(db, today, control_id):
        return []
    db.lock("control-tasks")
    created = []
    for control, (key, start, end, label) in due_controls(db, today, control_id):
        due = end + timedelta(days=control["task_due_days"] or 0)
        task = _open_task(db, control, {"title": f"{control['name']} — {label}"[:300], "trigger": "schedule",
                                        "period_key": key, "period_start": start.isoformat(),
                                        "period_end": end.isoformat(), "due_date": due.isoformat()}, principal,
                          notify_text=f"{control['code']} kontrolünün {label} dönemi icrası bekleniyor. ")
        created.append(task["id"])
    if created:
        audit.log(db, principal or _system(), "GENERATE", "control_tasks", None, {"created": len(created)})
    return created


def _system():
    from ..auth import Principal
    return Principal("system", "ADMIN", "system", "Zamanlanmış görev")


# Görev üretimini etkileyen kontrol alanları: bunlardan biri yazılınca o kontrolün bu dönemki görevi hemen açılır.
# Okuma istekleri (İşlerim, Kontrol Görevleri, kontrol ekranı) görev üretmez (PLT-AN-41); dönem değişimini günlük iş
# (task_reminders) ve Yöneticinin "Görevleri üret" işlemi karşılar.
TASK_FIELDS = ("task_trigger", "task_start", "task_due_days", "frequency", "active", "execution_mode", "owner",
               "performer")


def _control_written(db, control_id, data, current, principal):
    if current is not None and any(f in data and (data[f] or None) != (current.get(f) or None)
                                   for f in ("owner", "performer")):
        reassign_open(db, control_id, current, principal)
    if current is None or any(f in data for f in TASK_FIELDS):
        generate(db, principal=principal, control_id=control_id)


def reassign_open(db, control_id, previous, principal):
    """KNT-AN-07 (K-067): kontrolün sahibi veya uygulayıcısı değişti. Önceki varsayılan kişiye (uygulayıcı, yoksa sahip)
    açık olan görevler yeni varsayılan kişiye geçer; elle devredilmiş görev devralanda kalır. Açık ve onay bekleyen
    görevlerin onaylayıcısı yeni sahiptir. Her değişiklik görev geçmişine (denetim izi) yazılır, yeni kişiye bildirilir."""
    if not policy(db, "control_task.reassign_on_change", True):
        return []
    control = one(db, "SELECT * FROM tdr_controls WHERE id=?", (control_id,))
    old_default = previous.get("performer") or previous.get("owner")
    new_default = control["performer"] or control["owner"]
    changed = []
    actor = principal or _system()
    for task in rows(db, "SELECT * FROM tdr_control_tasks WHERE control_id=? AND status IN ('open','returned','submitted') "
                         "ORDER BY id", (control_id,)):
        assignee = task["assignee"]
        if task["status"] in OPEN and new_default and _same(db, assignee, old_default) \
                and not _same(db, assignee, new_default):
            assignee = username_of(db, new_default) or new_default
        reviewer = control["owner"] if control["owner"] and not _same(db, assignee, control["owner"]) else None
        reviewer = username_of(db, reviewer) if reviewer else None
        if assignee == task["assignee"] and (reviewer or None) == (task["reviewer"] or None):
            continue
        db.execute("UPDATE tdr_control_tasks SET assignee=?, reviewer=?, updated_at=? WHERE id=?",
                   (assignee, reviewer, utcnow(), task["id"]))
        audit.log(db, actor, "ASSIGN", "control_tasks", task["id"],
                  {"from": task["assignee"], "to": assignee, "reviewer_from": task["reviewer"], "reviewer_to": reviewer,
                   "reason": "control_changed"},
                  description=f"{task['code']}: kontrolün sahibi / uygulayıcısı değişti")
        if assignee != task["assignee"]:
            _notify(db, "control_task.assigned", f"Kontrol görevi size geçti: {task['title']}",
                    f"{control['code']} kontrolünün uygulayıcısı veya sahibi değişti; açık görev size atandı. "
                    f"Son tarih: {task['due_date']}.", users=[assignee], link=f"#/control-tasks?task={task['id']}",
                    object_type="control_tasks", object_id=task["id"])
        changed.append(task["id"])
    return changed


# ------------------------------------------------------------------ görünüm

def _late(task, today):
    """Gecikme icra edenin işidir: açık veya iade edilmiş görevin son tarihi geçti. Zamanında gönderilip sahibin onayını
    bekleyen görev gecikmiş sayılmaz (onay bekleme süresi ayrıca izlenir)."""
    return task["status"] in OPEN and str(task["due_date"]) < today


def people(db):
    """Kullanıcı adı → görünen ad (görev listelerinde kişileri adlarıyla göstermek için)."""
    return {r["username"]: r["display_name"] or r["username"] for r in rows(db, "SELECT username, display_name FROM users")}


def _waiting(task, today=None):
    """Onay bekleyen icranın gönderilmesinden bu yana geçen gün."""
    if task["status"] != "submitted" or not recorded_on(task):
        return None
    return ((today or date.today()) - date.fromisoformat(recorded_on(task))).days


def _decorate(db, principal, task, control=None, names=None):
    today = date.today().isoformat()
    names = names if names is not None else people(db)
    control = control or one(db, "SELECT id, code, name, owner, performer, frequency, org_unit_id FROM tdr_controls "
                                 "WHERE id=?", (task["control_id"],))
    owner = control["owner"] if control else None
    admin = principal.role == "ADMIN"
    mine = _is(db, principal, task["assignee"])
    approver = designated(db, task, control) if task["status"] == "submitted" else None
    task.update({
        "control_code": control["code"] if control else None, "control_name": control["name"] if control else None,
        "control_owner": owner, "overdue": _late(task, today),
        "late": task["status"] in ("completed", "submitted") and bool(recorded_on(task))
                and recorded_on(task) > str(task["due_date"]),
        "waiting_days": _waiting(task),
        **{f + "_name": names.get(task[f], task[f]) for f in ("assignee", "reviewer", "performed_by", "reviewed_by")},
        "can_perform": task["status"] in OPEN and (mine or _is(db, principal, owner)) and authz_human(principal),
        "can_review": task["status"] == "submitted" and ((approver and _is(db, principal, approver)) or admin)
                      and not _is(db, principal, task["performed_by"]) and authz_human(principal),
        "approver": approver, "review_on_behalf_needed": bool(task["status"] == "submitted" and admin and approver
                                                              and not _is(db, principal, approver)),
        "can_manage": task["status"] in ACTIVE and (admin or _is(db, principal, owner)) and authz_human(principal)})
    return task


def authz_human(principal):
    return principal.auth_type not in ("api_key", "collector") and not principal.external


def recorded_on(task):
    """Zamanında icra ölçüsü (KNT-AN-11): icranın sisteme kaydedildiği gün (sunucu saati). Beyan edilen icra tarihi
    (`performed_at`) ayrıca gösterilir ama orana girmez. Bu alan eklenmeden önce kaydedilmiş görevde beyan kullanılır."""
    value = task.get("submitted_at") or task.get("performed_at")
    return str(value)[:10] if value else None


def stats(db, control_id=None, since=None):
    """Son 12 ayın (veya verilen tarihten bu yana) icra göstergeleri.

    KNT-AN-12: son tarihi geçtikten sonra iptal edilen görev paydada "zamanında yapılmadı" sayılır; son tarihten önce
    iptal edilenler paydaya girmez ama iptal sayısı ve oranı ayrıca verilir."""
    since = since or (date.today() - timedelta(days=365)).isoformat()
    where, args = ["due_date >= ?"], [since]
    if control_id:
        where.append("control_id=?")
        args.append(control_id)
    today = date.today().isoformat()
    data = rows(db, "SELECT id, status, result, due_date, performed_at, submitted_at, cancelled_at "
                    "FROM tdr_control_tasks WHERE " + " AND ".join(where), args)
    performed = [t for t in data if t["status"] in ("completed", "submitted")]
    ids = {t["id"] for t in performed}
    cancelled = [t for t in data if t["status"] == "cancelled"]
    cancelled_late = [t for t in cancelled if t["cancelled_at"] and str(t["cancelled_at"])[:10] > str(t["due_date"])]
    late_ids = {t["id"] for t in cancelled_late}
    # zamanında icra: son tarihi gelmiş veya icra edilmiş görevlerden son tarihe kadar sisteme kaydedilenler
    # (onay beklemesi sayılmaz); son tarihten sonra iptal edilen görev paydada kalır
    due = [t for t in data if (t["status"] != "cancelled" or t["id"] in late_ids)
           and (str(t["due_date"]) < today or t["id"] in ids or t["id"] in late_ids)]
    on_time = [t for t in performed if not recorded_on(t) or recorded_on(t) <= str(t["due_date"])]
    done = [t for t in data if t["status"] == "completed"]
    return {"due": len(due), "completed": len(done), "on_time": len(on_time),
            "on_time_pct": round(100 * len(on_time) / len(due), 1) if due else None,
            "cancelled": len(cancelled), "cancelled_late": len(cancelled_late),
            "cancelled_pct": round(100 * len(cancelled) / len(data), 1) if data else None,
            "exceptions": sum(1 for t in done if t["result"] in ("exceptions", "not_performed")),
            "overdue": sum(1 for t in data if _late(t, today)),
            "open": sum(1 for t in data if t["status"] in ACTIVE)}


def control_tasks(db, principal, control_id, limit=24):
    control = one(db, "SELECT id, code, name, owner, performer, frequency, org_unit_id FROM tdr_controls WHERE id=?",
                  (control_id,))
    items = rows(db, "SELECT * FROM tdr_control_tasks WHERE control_id=? ORDER BY COALESCE(period_start, due_date) DESC, "
                     "id DESC LIMIT ?", (control_id, limit))
    names = people(db)
    return [_decorate(db, principal, t, control, names) for t in items], stats(db, control_id)


VIEWS = {
    "mine": "t.status IN ('open','returned','submitted') AND t.assignee IN ({names})",
    "review": "t.status='submitted'",
    "open": "t.status IN ('open','returned','submitted')",
    "overdue": "t.status IN ('open','returned') AND t.due_date < ?",
    "done": "t.status IN ('completed','cancelled')",
    "all": "1=1",
}


def board(c):
    """Kontrol Görevleri ekranı: görünüm (mine, review, open, overdue, done, all), özet ve kurulum bilgisi."""
    authz.check(c.principal, TASKS, "read")
    db, today = c.db, date.today().isoformat()
    view = c.query.get("view") or "mine"
    if view not in VIEWS:
        raise crud.Invalid("Görünüm: " + ", ".join(VIEWS))
    names = sorted(_names(c.principal))
    sql = VIEWS[view].replace("{names}", ",".join("?" * len(names)))
    args = names if view == "mine" else [today] if view == "overdue" else []
    where, params = [sql], list(args)
    if c.query.get("control_id"):
        where.append("t.control_id=?")
        params.append(int(c.query["control_id"]) if c.query["control_id"].isdigit() else 0)
    if c.query.get("q"):
        where.append("(tdr_fold(t.code) LIKE ? OR tdr_fold(t.title) LIKE ? OR tdr_fold(t.assignee) LIKE ?)")
        needle = "%" + fold(c.query["q"]).replace("%", "").replace("_", "") + "%"
        params += [needle] * 3
    order = "t.performed_at DESC, t.id DESC" if view == "done" else "t.due_date, t.id"
    items = rows(db, "SELECT t.* FROM tdr_control_tasks t WHERE " + " AND ".join(where) + f" ORDER BY {order} LIMIT 500",
                 params)
    directory = people(db)
    items = [_decorate(db, c.principal, t, names=directory) for t in items]
    if view == "review":
        items = [t for t in items if t["can_review"]]
    mine_open = one(db, f"SELECT COUNT(*) AS n FROM tdr_control_tasks WHERE status IN ('open','returned','submitted') AND "
                        f"assignee IN ({','.join('?' * len(names))})", names)["n"]
    reviewable = [t for t in rows(db, "SELECT * FROM tdr_control_tasks WHERE status='submitted'")
                  if _decorate(db, c.principal, t, names=directory)["can_review"]]
    eligible = rows(db, f"""SELECT id, code, name, owner, performer, frequency FROM tdr_controls WHERE active=1 AND
        execution_mode='manual' AND frequency IN ({','.join('?' * len(PERIODIC))}) AND COALESCE(task_trigger,'none')='none'
        ORDER BY code""", PERIODIC)
    summary = stats(db)
    summary.update({"mine": mine_open, "review": len(reviewable), "review_days": int(policy(db, "control_task.review_days", 5)),
                    "scheduled": one(db, "SELECT COUNT(*) AS n FROM tdr_controls WHERE active=1 AND task_trigger='schedule'")["n"],
                    "event": one(db, "SELECT COUNT(*) AS n FROM tdr_controls WHERE active=1 AND task_trigger='event'")["n"]})
    return {"view": view, "items": items, "summary": summary, "eligible": eligible,
            "can_generate": c.principal.role == "ADMIN" and authz_human(c.principal),
            "event_requires_trigger": bool(policy(db, "control_task.event_requires_trigger", True))}   # KNT-AN-15


def context(c):
    authz.check(c.principal, TASKS, "read")
    names = people(c.db)
    task = _decorate(c.db, c.principal, crud.get(c.db, TASKS, c.params["id"]), names=names)
    task["review_days"] = int(policy(c.db, "control_task.review_days", 5))
    control = one(c.db, "SELECT id, code, name, description, method, expected_result, frequency, criticality, owner, "
                        "performer, task_condition, org_unit_id FROM tdr_controls WHERE id=?", (task["control_id"],))
    from .grc import evidence_filter, evidence_visible
    visible, args = evidence_filter(c.principal, "e")
    task["control"] = control
    task["four_eyes"] = four_eyes(c.db, control)
    task["approver_name"] = names.get(task["approver"], task["approver"]) if task.get("approver") else None
    task["evidence"] = rows(c.db, f"""SELECT e.id, e.code, e.title, e.current_version, e.confidentiality FROM tdr_evidence e
        JOIN tdr_control_task_evidence m ON m.evidence_id=e.id WHERE m.task_id=? AND {visible} ORDER BY e.id""",
                            (task["id"], *args))
    task["candidates"] = [e for e in rows(c.db, """SELECT e.* FROM tdr_evidence e JOIN tdr_evidence_controls m
        ON m.evidence_id=e.id WHERE m.control_id=? AND e.status='current' ORDER BY e.id DESC LIMIT 20""",
                                          (task["control_id"],)) if evidence_visible(c.principal, e, c.db)]
    task["candidates"] = [{k: e[k] for k in ("id", "code", "title", "current_version")} for e in task["candidates"]]
    task["finding"] = one(c.db, "SELECT id, code, status, severity FROM tdr_findings WHERE id=?",
                          (task["finding_id"],)) if task["finding_id"] else None
    task["history"] = [{**h, "actor_name": names.get(h["actor"], h["actor"])} for h in rows(
        c.db, "SELECT occurred_at, actor, method, description FROM tdr_audit_log WHERE object_type='control_tasks' AND "
              "object_id=? ORDER BY occurred_at, id", (str(task["id"]),))]
    task["reopenings"] = []
    for r in rows(c.db, "SELECT id, reason, previous_json, reopened_by, reopened_at FROM tdr_control_task_reopenings "
                        "WHERE task_id=? ORDER BY id DESC", (task["id"],)):
        previous = json.loads(r.pop("previous_json") or "{}")
        task["reopenings"].append({**r, "reopened_by_name": names.get(r["reopened_by"], r["reopened_by"]),
                                   "previous": previous,
                                   "performed_by_name": names.get(previous.get("performed_by"), previous.get("performed_by")),
                                   "reviewed_by_name": names.get(previous.get("reviewed_by"), previous.get("reviewed_by"))})
    task["can_reopen"] = task["status"] == "completed" and c.principal.role == "ADMIN" and authz_human(c.principal)
    task["note_required"] = note_required(c.db)
    task["previous"] = rows(c.db, """SELECT id, code, title, status, result, due_date, performed_at, exceptions
        FROM tdr_control_tasks WHERE control_id=? AND id<>? AND status='completed' ORDER BY performed_at DESC LIMIT 6""",
                            (task["control_id"], task["id"]))
    return task


# ------------------------------------------------------------------ işlemler

def _task(c):
    authz.require_human(c.principal)
    authz.check(c.principal, TASKS, "write")
    if c.principal.external:
        raise crud.Forbidden("Dış denetçi kontrol görevi işlemi yapamaz")
    task = crud.get(c.db, TASKS, c.params["id"])
    c.db.lock(f"control-task:{task['id']}")
    control = one(c.db, "SELECT * FROM tdr_controls WHERE id=?", (task["control_id"],))
    return task, control


def _count(value, label):
    if value in (None, ""):
        return None
    if type(value) is not int or value < 0 or value > 10_000_000:
        raise crud.Invalid(f"{label} negatif olmayan tam sayı olmalı")
    return value


def _evidence(c, task, control):
    """Seçilen mevcut kanıtlar ve (varsa) yeni dosya; görev ve kontrole bağlanır."""
    from .grc import EVIDENCE, evidence_visible, store_file
    ids = c.body.get("evidence_ids") or []
    if not isinstance(ids, list) or any(type(i) is not int or i <= 0 for i in ids) or len(ids) > 50:
        raise crud.Invalid("evidence_ids pozitif tam sayı listesi olmalı")
    for evidence_id in ids:
        evidence = one(c.db, "SELECT * FROM tdr_evidence WHERE id=?", (evidence_id,))
        if not evidence or not evidence_visible(c.principal, evidence, c.db):
            raise crud.Invalid("Kanıt bulunamadı")
    if c.body.get("file_name") or c.body.get("content_base64"):
        binary = files.decode(dict(c.body))
        filename = str(c.body.get("file_name") or "kanit")[:200]
        files.valid_file(filename, binary)
        # yetki görev ataması üzerinden doğrulandı; kanıt kontrolün birimine yazılır (principal=None: kapsam atlanır)
        evidence_id = crud.insert(c.db, EVIDENCE, {
            "title": f"{control['code']} icra kanıtı — {task['title']}"[:300], "description": c.body.get("notes") or None,
            "confidentiality": c.body.get("confidentiality") or "internal", "org_unit_id": control["org_unit_id"],
            "period_start": task["period_start"], "period_end": task["period_end"],
            "created_by": c.principal.username}, None)
        store_file(c.db, evidence_id, filename, binary, c.principal.username)
        ids = ids + [evidence_id]
    for evidence_id in sorted(set(ids)):
        c.db.execute("INSERT INTO tdr_control_task_evidence (task_id, evidence_id) VALUES (?,?) ON CONFLICT DO NOTHING",
                     (task["id"], evidence_id))
        c.db.execute("INSERT INTO tdr_evidence_controls (evidence_id, control_id) VALUES (?,?) ON CONFLICT DO NOTHING",
                     (evidence_id, control["id"]))
    return sorted(set(ids))


def _finding(db, task, control, principal):
    """Tamamlanan görevden bulgu (istenmişse veya kontrol yapılamadıysa)."""
    from .grc import FINDINGS
    severity = task["finding_severity"] or control["criticality"] or "medium"
    label = {"exceptions": "istisna bulundu", "not_performed": "kontrol yapılamadı"}.get(task["result"], "icra bulgusu")
    now = utcnow()
    finding_id = db.execute(
        "INSERT INTO tdr_findings (code, title, control_id, description, severity, status, owner, due_date, recurrence, "
        "last_seen_at, created_by, created_at, source, process_id) VALUES (?,?,?,?,?,'open',?,?,1,?,?,?,'control_task',?)",
        (crud.next_code(db, FINDINGS), f"{control['name']} — {label} ({task['code']})"[:300], control["id"],
         f"{task['title']}\n\n{task['notes'] or ''}"[:20000], severity, control["owner"] or task["assignee"],
         (date.today() + timedelta(days=SEVERITY_DAYS[severity])).isoformat(), now, principal.username, now,
         (one(db, "SELECT process_id FROM tdr_control_processes WHERE control_id=? ORDER BY process_id LIMIT 1",
              (control["id"],)) or {}).get("process_id"))).lastrowid
    db.execute("UPDATE tdr_control_tasks SET finding_id=? WHERE id=?", (finding_id, task["id"]))
    return finding_id


def note_required(db):
    """İcra notu zorunlu sonuçlar (KNT-AN-13, `control_task.note_required_results`)."""
    value = policy(db, "control_task.note_required_results", ["exceptions", "not_performed", "not_applicable"])
    return value if isinstance(value, list) else ["exceptions", "not_performed", "not_applicable"]


def perform(c):
    """İcra kaydı: {result, population?, exceptions?, notes, performed_on?, evidence_ids?, file_name?+content_base64?,
    raise_finding?, finding_severity?}. Sahip icra ederse görev tamamlanır; uygulayıcı icra ederse sahibin onayına gider."""
    task, control = _task(c)
    if task["status"] not in OPEN:
        raise crud.Conflict("Bu görev icra beklemiyor")
    if not (_is(c.db, c.principal, task["assignee"]) or _is(c.db, c.principal, control["owner"])):
        raise crud.Forbidden("Görevi yalnızca atanan kişi veya kontrol sahibi icra eder")
    result = c.body.get("result")
    if result not in RESULTS:
        raise crud.Invalid("Sonuç seçin: " + ", ".join(RESULTS))
    notes = str(c.body.get("notes") or "").strip()
    if result in note_required(c.db) and not notes:
        raise crud.Invalid({"exceptions": "İstisnaları açıklayın: hangi kayıtlar beklenen sonucu karşılamadı, ne yapıldı?",
                            "not_performed": "Kontrolün neden yapılamadığını açıklayın",
                            "not_applicable": "Dönemde neden işlem olmadığını kısaca yazın (ör. bu ay ayrılan personel "
                                              "yok)"}.get(result, "İcra notu gerekli"))
    population, exceptions = _count(c.body.get("population"), "İncelenen sayı"), _count(c.body.get("exceptions"), "İstisna sayısı")
    if population is not None and exceptions is not None and exceptions > population:
        raise crud.Invalid("İstisna sayısı incelenen sayıyı aşamaz")
    if result == "effective" and exceptions:
        raise crud.Invalid("İstisna bulunduysa sonucu 'İstisna bulundu' seçin")
    severity = c.body.get("finding_severity") or None
    if severity is not None and severity not in SEVERITY_DAYS:
        raise crud.Invalid("Geçersiz bulgu önemi")
    raise_finding = bool(c.body.get("raise_finding")) or result == "not_performed"
    performed_on = c.body.get("performed_on") or date.today().isoformat()
    try:
        if date.fromisoformat(performed_on) > date.today() or date.fromisoformat(performed_on).isoformat() != performed_on:
            raise ValueError
    except (TypeError, ValueError):
        raise crud.Invalid("İcra tarihi YYYY-AA-GG olmalı ve gelecekte olmamalı") from None
    if task["period_start"] and performed_on < str(task["period_start"])[:10] and task["trigger"] == "schedule":
        raise crud.Invalid("İcra tarihi görev döneminden önce olamaz")
    evidence = _evidence(c, task, control)
    owner_did = (_is(c.db, c.principal, control["owner"]) or not task["reviewer"]) and not four_eyes(c.db, control)
    status = "completed" if owner_did else "submitted"
    now = utcnow()
    performed_at = now if performed_on == date.today().isoformat() else performed_on + "T12:00:00+00:00"
    c.db.execute("""UPDATE tdr_control_tasks SET status=?, result=?, population=?, exceptions=?, notes=?, raise_finding=?,
        finding_severity=?, performed_by=?, performed_at=?, submitted_at=?, reviewed_by=?, reviewed_at=?, review_note=NULL,
        updated_at=? WHERE id=?""", (status, result, population, exceptions, notes or None, int(raise_finding), severity,
                        c.principal.username, performed_at, now, c.principal.username if owner_did else None,
                        now if owner_did else None, now, task["id"]))
    audit.log(c.db, c.principal, "PERFORM", "control_tasks", task["id"],
              {"result": result, "status": status, "evidence": evidence, "exceptions": exceptions},
              description=f"{task['code']}: {result}")
    finding_id = None
    if status == "completed" and raise_finding and not task["finding_id"]:   # yeniden açılan görev ikinci bulgu açmaz
        finding_id = _finding(c.db, crud.get(c.db, TASKS, task["id"]), control, c.principal)
    if status == "submitted":
        approver = designated(c.db, {**task, "performed_by": c.principal.username}, control)
        _notify(c.db, "control_task.review", f"Onayınızı bekleyen kontrol icrası: {task['title']}",
                f"{c.principal.display_name or c.principal.username} icra kaydını gönderdi; sonucu kontrol edip onaylayın "
                f"veya iade edin.", users=[username_of(c.db, approver)] if approver else
                [a for a in admins(c.db) if a != c.principal.username], link=f"#/control-tasks?task={task['id']}",
                object_type="control_tasks", object_id=task["id"])
    out = context_data(c, task["id"])
    out["finding_created"] = finding_id
    return out


def context_data(c, task_id):
    c.params = {**c.params, "id": task_id}
    return context(c)


def review(c):
    """{decision: approve|return, note}: kontrol sahibi (veya Yönetici) uygulayıcının icrasını onaylar ya da iade eder."""
    task, control = _task(c)
    if task["status"] != "submitted":
        raise crud.Conflict("Onay bekleyen bir icra kaydı yok")
    if _is(c.db, c.principal, task["performed_by"]):
        raise crud.Forbidden("Kendi icra kaydınızı onaylayamazsınız")
    approver = designated(c.db, task, control)
    if not ((approver and _is(c.db, c.principal, approver)) or c.principal.role == "ADMIN"):
        raise crud.Forbidden("İcrayı kontrol sahibi veya Yönetici onaylar")
    # Yönetici, atanmış onaylayıcının yerine karar verirse gerekçe ister ve kayıt vekâleten işaretlenir (KNT-AN-10)
    on_behalf = bool(approver) and not _is(c.db, c.principal, approver)
    decision, note = c.body.get("decision"), str(c.body.get("note") or "").strip()
    if decision not in ("approve", "return"):
        raise crud.Invalid("decision: approve veya return")
    if decision == "return" and not note:
        raise crud.Invalid("İade gerekçesi gerekli")
    if on_behalf and len(note) < 5:
        raise crud.Invalid(f"Kontrol sahibinin ({approver}) yerine karar veriyorsunuz; vekâleten onay gerekçesini yazın")
    now = utcnow()
    status = "completed" if decision == "approve" else "returned"
    c.db.execute("UPDATE tdr_control_tasks SET status=?, reviewed_by=?, reviewed_at=?, review_note=?, review_on_behalf=?, "
                 "status_note=?, updated_at=? WHERE id=?",
                 (status, c.principal.username, now, note or None, int(on_behalf),
                  note if decision == "return" else task["status_note"], now, task["id"]))
    audit.log(c.db, c.principal, "REVIEW", "control_tasks", task["id"],
              {"decision": decision, "note": note, "on_behalf_of": approver if on_behalf else None})
    finding_id = None
    if status == "completed" and task["raise_finding"] and not task["finding_id"]:
        finding_id = _finding(c.db, crud.get(c.db, TASKS, task["id"]), control, c.principal)
    _notify(c.db, "control_task.review", f"Kontrol icranız {'onaylandı' if status == 'completed' else 'iade edildi'}: "
            f"{task['title']}", note or "İcra kaydınız onaylandı.", users=[username_of(c.db, task["performed_by"])],
            link=f"#/control-tasks?task={task['id']}", object_type="control_tasks", object_id=task["id"])
    out = context_data(c, task["id"])
    out["finding_created"] = finding_id
    return out


def _manager(c, control):
    if not (c.principal.role == "ADMIN" or _is(c.db, c.principal, control["owner"])):
        raise crud.Forbidden("Bu işlemi kontrol sahibi veya Yönetici yapar")


def assign(c):
    """{assignee, note?}: görevi başka bir kişiye devreder (sahip veya Yönetici)."""
    task, control = _task(c)
    _manager(c, control)
    if task["status"] not in OPEN:
        raise crud.Conflict("Yalnızca icra bekleyen görev devredilir")
    assignee = str(c.body.get("assignee") or "").strip()
    if not assignee or len(assignee) > 200:
        raise crud.Invalid("Görevin devredileceği kişiyi seçin")
    assignee = person_fields.require(c.db, assignee, "Görevi devralacak kişi", c.principal)       # kullanıcı adı (K-050)
    require_contributor(c.db, assignee, "Görevi devralacak kişi", c.principal)                     # KNT-AN-14 (K-067)
    reviewer = control["owner"] if control["owner"] and not _same(c.db, assignee, control["owner"]) else None
    c.db.execute("UPDATE tdr_control_tasks SET assignee=?, reviewer=?, updated_at=? WHERE id=?",
                 (assignee, username_of(c.db, reviewer) if reviewer else None, utcnow(), task["id"]))
    audit.log(c.db, c.principal, "ASSIGN", "control_tasks", task["id"],
              {"from": task["assignee"], "to": assignee, "note": c.body.get("note")})
    _notify(c.db, "control_task.assigned", f"Kontrol görevi size devredildi: {task['title']}",
            (str(c.body.get("note") or "") + f"\nSon tarih: {task['due_date']}.").strip(), users=[assignee],
            link=f"#/control-tasks?task={task['id']}", object_type="control_tasks", object_id=task["id"])
    return context_data(c, task["id"])


def cancel(c):
    """{note}: görevi gerekçeyle iptal eder (ör. kontrol bu dönem kapsam dışı)."""
    task, control = _task(c)
    _manager(c, control)
    if task["status"] not in ACTIVE:
        raise crud.Conflict("Görev zaten sonuçlanmış")
    note = str(c.body.get("note") or "").strip()
    if not note:
        raise crud.Invalid("İptal gerekçesi gerekli")
    now = utcnow()
    c.db.execute("UPDATE tdr_control_tasks SET status='cancelled', status_note=?, cancelled_at=?, updated_at=? WHERE id=?",
                 (note, now, now, task["id"]))
    audit.log(c.db, c.principal, "CANCEL", "control_tasks", task["id"], {"note": note})
    return context_data(c, task["id"])


def start(c):
    """Olaya bağlı (veya ek) görev başlatır: {trigger_note, due_date?, assignee?}. Sahip, uygulayıcı veya Yönetici."""
    authz.require_human(c.principal)
    authz.check(c.principal, TASKS, "write")
    control = crud.get(c.db, RESOURCES["controls"], c.params["id"])
    if not control["active"]:
        raise crud.Conflict("Pasif kontrol için görev başlatılamaz")
    if control["execution_mode"] == "automatic":
        raise crud.Conflict("Otomatik kontrol görev üretmez; 'Şimdi çalıştır' kullanın")
    if not event_allowed(c.db, control):
        raise crud.Conflict("Bu kontrolde görev üretimi kapalı; olaya bağlı görev yalnızca görev üretimi 'Olaya bağlı' "
                            "veya 'Sıklığa göre dönemsel' olan kontrolde başlatılır (Yönetici kontrolü düzenleyerek açar)")
    if not (c.principal.role == "ADMIN" or _is(c.db, c.principal, control["owner"])
            or _is(c.db, c.principal, control["performer"])):
        raise crud.Forbidden("Görevi kontrol sahibi, uygulayıcı veya Yönetici başlatır")
    note = str(c.body.get("trigger_note") or "").strip()
    if not note:
        raise crud.Invalid("Görevi başlatan olayı yazın (ör. yeni personel girişi, sistem değişikliği)")
    due = c.body.get("due_date") or (date.today() + timedelta(days=int(policy(c.db, "control_task.event_due_days", 5)))).isoformat()
    try:
        if date.fromisoformat(due) < date.today() or date.fromisoformat(due).isoformat() != due:
            raise ValueError
    except (TypeError, ValueError):
        raise crud.Invalid("Son tarih YYYY-AA-GG olmalı ve geçmişte olmamalı") from None
    values = {"title": f"{control['name']} — {note[:80]}"[:300], "trigger": "event", "trigger_note": note[:2000],
              "period_start": date.today().isoformat(), "due_date": due}
    if c.body.get("assignee"):
        values["assignee"] = person_fields.require(c.db, str(c.body["assignee"]).strip()[:200], "Görevi yapacak kişi", c.principal)
        require_contributor(c.db, values["assignee"], "Görevi yapacak kişi", c.principal)
    task = _open_task(c.db, control, values, c.principal, notify_text=f"Olay: {note[:500]}\n")
    audit.log(c.db, c.principal, "CREATE", "control_tasks", task["id"], {"trigger": "event", "note": note[:500]})
    return 201, context_data(c, task["id"])


def event_allowed(db, control):
    """KNT-AN-15 (K-067): olaya bağlı görev görev üretimi açık kontrolde başlatılır (politika kapatabilir)."""
    if not control or not control.get("active") or control.get("execution_mode") == "automatic":
        return False
    if not policy(db, "control_task.event_requires_trigger", True):
        return True
    return (control.get("task_trigger") or "none") in ("event", "schedule")


PREVIOUS_FIELDS = ("status", "result", "population", "exceptions", "notes", "raise_finding", "finding_severity",
                   "finding_id", "performed_by", "performed_at", "submitted_at", "reviewed_by", "reviewed_at",
                   "review_note", "review_on_behalf", "due_date")


def reopen(c):
    """KNT-AN-16 (K-067): {reason, due_date?}: Yönetici tamamlanmış görevi gerekçeyle yeniden açar (hatalı onay veya
    eksik icra). İlk icra değişmez geçmişe yazılır; görev "İade edildi" durumunda atanana döner ve yeniden icra edilir.
    Açılmış bulgu kalır; yeniden tamamlanınca ikinci bulgu açılmaz."""
    task, control = _task(c)
    if c.principal.role != "ADMIN":
        raise crud.Forbidden("Tamamlanmış görevi yalnızca Yönetici yeniden açar")
    if task["status"] != "completed":
        raise crud.Conflict("Yalnızca tamamlanmış görev yeniden açılır")
    reason = str(c.body.get("reason") or "").strip()
    if len(reason) < 10:
        raise crud.Invalid("Yeniden açma gerekçesini yazın (en az 10 karakter): ne hatalıydı, ne düzeltilecek?")
    due = c.body.get("due_date") or None
    if due is not None:
        try:
            if date.fromisoformat(due) < date.today() or date.fromisoformat(due).isoformat() != due:
                raise ValueError
        except (TypeError, ValueError):
            raise crud.Invalid("Yeni son tarih YYYY-AA-GG olmalı ve geçmişte olmamalı") from None
    now = utcnow()
    previous = {k: (str(task[k]) if task[k] is not None and k.endswith(("_at", "_date")) else task[k])
                for k in PREVIOUS_FIELDS}
    previous["evidence_ids"] = [r["evidence_id"] for r in rows(c.db, "SELECT evidence_id FROM tdr_control_task_evidence "
                                                                     "WHERE task_id=? ORDER BY evidence_id", (task["id"],))]
    c.db.execute("INSERT INTO tdr_control_task_reopenings (task_id, reason, previous_json, reopened_by, reopened_at) "
                 "VALUES (?,?,?,?,?)", (task["id"], reason[:2000], json.dumps(previous, ensure_ascii=False, default=str),
                                        c.principal.username, now))
    c.db.execute("UPDATE tdr_control_tasks SET status='returned', status_note=?, reviewed_by=NULL, reviewed_at=NULL, "
                 "review_note=NULL, review_on_behalf=0, due_date=?, updated_at=? WHERE id=?",
                 (f"Yeniden açıldı: {reason}"[:2000], due or task["due_date"], now, task["id"]))
    audit.log(c.db, c.principal, "REOPEN", "control_tasks", task["id"], {"reason": reason, "previous": previous},
              description=f"{task['code']}: yeniden açıldı")
    _notify(c.db, "control_task.assigned", f"Kontrol görevi yeniden açıldı: {task['title']}",
            f"Yönetici görevi yeniden açtı: {reason}\nİcrayı düzeltip yeniden kaydedin. Son tarih: {due or task['due_date']}.",
            users=[username_of(c.db, task["assignee"])], link=f"#/control-tasks?task={task['id']}",
            object_type="control_tasks", object_id=task["id"])
    return context_data(c, task["id"])


def generate_route(c):
    authz.require_human(c.principal)
    if c.principal.role != "ADMIN":
        raise crud.Forbidden("Görevleri yalnızca Yönetici elle üretir")
    created = generate(c.db, principal=c.principal)
    return {"created": len(created)}


def enable(c):
    """{control_ids, task_start?, task_due_days?}: seçilen manuel dönemsel kontrollerde görev üretimini açar (Yönetici)."""
    authz.require_human(c.principal)
    if c.principal.role != "ADMIN":
        raise crud.Forbidden("Görev üretimini Yönetici açar")
    ids = c.body.get("control_ids")
    if not isinstance(ids, list) or not ids or len(ids) > 500 or any(type(i) is not int for i in ids):
        raise crud.Invalid("control_ids: kontrol kimlikleri listesi gerekli")
    start_on = c.body.get("task_start") or date.today().isoformat()
    try:
        date.fromisoformat(start_on)
    except (TypeError, ValueError):
        raise crud.Invalid("Başlangıç tarihi YYYY-AA-GG olmalı") from None
    due_days = c.body.get("task_due_days", 0)
    if type(due_days) is not int or not 0 <= due_days <= 90:
        raise crud.Invalid("Ek süre 0–90 gün olmalı")
    enabled, skipped = [], []
    for control_id in sorted(set(ids)):
        control = one(c.db, "SELECT * FROM tdr_controls WHERE id=?", (control_id,))
        if not control:
            raise crud.NotFound("Kontrol bulunamadı")
        reason = ("pasif" if not control["active"] else "otomatik" if control["execution_mode"] == "automatic"
                  else "sıklık dönemsel değil" if control["frequency"] not in PERIODIC
                  else "sahibi yok" if not (control["owner"] or control["performer"]) else None)
        if reason:
            skipped.append({"code": control["code"], "reason": reason})
            continue
        c.db.execute("UPDATE tdr_controls SET task_trigger='schedule', task_start=?, task_due_days=?, updated_at=? "
                     "WHERE id=?", (start_on, due_days, utcnow(), control_id))
        enabled.append(control["code"])
    audit.log(c.db, c.principal, "TASKS_ENABLE", "controls", None,
              {"enabled": enabled, "skipped": skipped, "task_start": start_on, "task_due_days": due_days})
    created = generate(c.db, principal=c.principal)
    return {"enabled": enabled, "skipped": skipped, "created": len(created)}


# ------------------------------------------------------------------ İşlerim, takvim, sağlık, hatırlatma

def my_work_items(db, principal, names):
    resolved = sorted(set(names) | {username_of(db, n) for n in names if n})
    rmarks = ",".join("?" * len(resolved))
    mine = rows(db, f"""SELECT t.id, t.code, t.title, t.status, t.due_date, t.trigger, k.code AS control_code
        FROM tdr_control_tasks t JOIN tdr_controls k ON k.id=t.control_id WHERE t.status IN ('open','returned')
        AND t.assignee IN ({rmarks}) ORDER BY t.due_date""", resolved)
    review = []
    for t in rows(db, """SELECT t.id, t.code, t.title, t.status, t.due_date, t.performed_by, t.performed_at,
            t.submitted_at, t.result, t.reviewer, k.owner FROM tdr_control_tasks t JOIN tdr_controls k ON k.id=t.control_id
            WHERE t.status='submitted' ORDER BY t.performed_at"""):
        if _is(db, principal, t["performed_by"]):
            continue
        approver = designated(db, t, {"owner": t["owner"]})
        if (approver and _is(db, principal, approver)) or (approver is None and principal.role == "ADMIN"):
            review.append(t)
    days, directory = int(policy(db, "control_task.review_days", 5)), people(db)
    for t in review:                     # sahibin tarihi: gönderimden itibaren onay süresi (görevin son tarihi değil)
        sent = date.fromisoformat(recorded_on(t)) if recorded_on(t) else date.today()
        t.update({"due_date": (sent + timedelta(days=days)).isoformat(), "task_due_date": t["due_date"],
                  "performed_by_name": directory.get(t["performed_by"], t["performed_by"])})
    return {"control_tasks": mine, "control_tasks_to_review": review}


def calendar_events(db, add, lo, hi):
    for t in rows(db, "SELECT id, code, title, status, due_date FROM tdr_control_tasks WHERE status IN "
                      "('open','returned','submitted') AND due_date BETWEEN ? AND ?", (lo, hi)):
        add("control_task", f"{t['code']} {t['title']}", t["due_date"], None, "control_tasks", t["id"], t["status"])


def stale_reviews(db, today=None):
    """Sahibin onayını politika süresinden uzun bekleyen icralar."""
    today = today or date.today()
    days = int(policy(db, "control_task.review_days", 5))
    out = []
    for t in rows(db, "SELECT t.id, t.code, t.title, t.reviewer, t.performed_by, t.performed_at, t.submitted_at, "
                      "t.status, k.owner "
                      "FROM tdr_control_tasks t JOIN tdr_controls k ON k.id=t.control_id WHERE t.status='submitted' "
                      "ORDER BY t.performed_at"):
        if (_waiting(t, today) or 0) > days:
            t["approver"] = designated(db, t, {"owner": t.pop("owner")})
            out.append(t)
    return out


def single_eye(db):
    """Görev üreten manuel kontrollerden icrayı onaylayacak ikinci kişisi tanımlı olmayanlar (uygulayıcı yok veya
    sahiple aynı). Politikadaki kritiklikte onay Yöneticiye düşer; diğerlerinde sahip icrayı tek başına tamamlar."""
    levels = policy(db, "control_task.four_eyes_criticality", ["critical", "high"])
    levels = levels if isinstance(levels, list) else []
    found = []
    for k in rows(db, """SELECT id, code, name, owner, performer, criticality FROM tdr_controls WHERE active=1
            AND COALESCE(task_trigger,'none')<>'none' AND execution_mode<>'automatic' ORDER BY code"""):
        if not k["performer"] or not k["owner"] or _same(db, k["performer"], k["owner"]):
            found.append({"id": k["id"], "code": k["code"], "title": k["name"], "criticality": k["criticality"],
                          "detail": "Onay Yöneticiye düşer" if k["criticality"] in levels else "Sahip icrayı tek başına tamamlar"})
    population = one(db, "SELECT COUNT(*) AS n FROM tdr_controls WHERE active=1 AND COALESCE(task_trigger,'none')<>'none' "
                         "AND execution_mode<>'automatic'")["n"]
    return found, population


def health_items(db):
    today = date.today().isoformat()
    overdue = rows(db, """SELECT id, code, title, assignee FROM tdr_control_tasks WHERE status IN ('open','returned')
        AND due_date < ? ORDER BY due_date""", (today,))
    population = one(db, "SELECT COUNT(*) AS n FROM tdr_control_tasks WHERE status<>'cancelled' AND due_date < ?",
                     (today,))["n"]
    untasked = rows(db, f"""SELECT id, code, name AS title FROM tdr_controls WHERE active=1 AND execution_mode='manual'
        AND frequency IN ({','.join('?' * len(PERIODIC))}) AND COALESCE(task_trigger,'none')='none' ORDER BY code""",
                    PERIODIC)
    manual = one(db, f"""SELECT COUNT(*) AS n FROM tdr_controls WHERE active=1 AND execution_mode='manual'
        AND frequency IN ({','.join('?' * len(PERIODIC))})""", PERIODIC)["n"]
    return overdue, population, untasked, manual


@reminder
def task_reminders(db, app):
    """Günlük: eksik dönem görevlerini açar, geciken görevleri atanan kişiye, uzun süredir onay bekleyen icraları
    kontrol sahibine hatırlatır."""
    if not app.enabled("grc"):
        return 0
    n = len(generate(db))
    today = date.today().isoformat()
    for t in rows(db, "SELECT id, title, assignee, due_date FROM tdr_control_tasks WHERE status IN ('open','returned') "
                      "AND due_date < ?", (today,)):
        n += _notify(db, "control_task.overdue", f"Geciken kontrol görevi: {t['title']}",
                     f"Son tarih {t['due_date']} idi. Kontrolü yapıp sonucunu kaydedin; yapılamıyorsa nedenini yazın.",
                     users=[username_of(db, t["assignee"])], link=f"#/control-tasks?task={t['id']}",
                     object_type="control_tasks", object_id=t["id"], dedupe=f"kgr-gecikme:{t['id']}:{today}")
    for t in stale_reviews(db):
        n += _notify(db, "control_task.review", f"Onayınızı bekleyen kontrol icrası: {t['title']}",
                     f"İcra {_waiting(t)} gündür onayınızı bekliyor. Sonucu kontrol edip onaylayın veya gerekçeyle iade edin.",
                     users=[username_of(db, t["approver"])] if t["approver"] else
                     [a for a in admins(db) if not _same(db, a, t["performed_by"])], link=f"#/control-tasks?task={t['id']}",
                     object_type="control_tasks", object_id=t["id"], dedupe=f"kgr-onay:{t['id']}:{today}")
    return n


def sampled(db, control_id, task_ids):
    """Denetçinin testine örneklem olarak bağlanan icra kayıtları (aynı kontrolün tamamlanmış görevleri)."""
    if not isinstance(task_ids, list) or len(task_ids) > 200 or any(type(i) is not int or i <= 0 for i in task_ids):
        raise crud.Invalid("task_ids pozitif tam sayı listesi olmalı")
    if not task_ids:
        return []
    found = rows(db, f"""SELECT id, code, period_key, result, exceptions, performed_by, performed_at, reviewed_by,
        reviewed_at, review_on_behalf FROM tdr_control_tasks
        WHERE control_id=? AND status='completed' AND id IN ({','.join('?' * len(task_ids))}) ORDER BY id""",
                 (control_id, *task_ids))
    if len(found) != len(set(task_ids)):
        raise crud.Invalid("Örneklemdeki icra kayıtları bu kontrolün tamamlanmış görevleri olmalı")
    # KNT-AN-18 (K-067): onaylayan ve onay zamanı da dondurulur
    return [{**f, "performed_at": str(f["performed_at"]) if f["performed_at"] else None,
             "reviewed_at": str(f["reviewed_at"]) if f["reviewed_at"] else None} for f in found]


SAMPLE_KEYS = ("daily", "weekly", "monthly", "quarterly", "semiannual", "yearly", "on_demand")
SAMPLE_SIZES = {"daily": 25, "weekly": 10, "monthly": 2, "quarterly": 2, "semiannual": 1, "yearly": 1, "on_demand": 25}


def suggested_sample(db, control, population):
    """Sıklığa göre önerilen örnek büyüklüğü (`control_test.sample_sizes`), popülasyonla sınırlı (KNT-AN-18)."""
    sizes = policy(db, "control_test.sample_sizes", SAMPLE_SIZES)
    sizes = sizes if isinstance(sizes, dict) else SAMPLE_SIZES
    key = control.get("frequency") if control.get("frequency") in SAMPLE_KEYS else "on_demand"
    return min(int(sizes.get(key) or SAMPLE_SIZES[key]), population)


def population_rows(db, control_id, start, end):
    """Dönem aralığındaki tamamlanmış icralar (dönem başlangıcı, yoksa son tarih aralıkta); en çok 1000."""
    return rows(db, """SELECT id, code, title, trigger, period_key, period_start, period_end, result, exceptions,
        performed_by, performed_at, reviewed_by, reviewed_at FROM tdr_control_tasks WHERE control_id=? AND status='completed'
        AND COALESCE(period_start, due_date) BETWEEN ? AND ? ORDER BY COALESCE(period_start, due_date), id LIMIT 1000""",
                (control_id, start, end))


def sample_range(start, end):
    today = date.today()
    start = start or (today - timedelta(days=365)).isoformat()
    end = end or today.isoformat()
    try:
        if date.fromisoformat(start).isoformat() != start or date.fromisoformat(end).isoformat() != end or start > end:
            raise ValueError
    except (TypeError, ValueError):
        raise crud.Invalid("Dönem aralığı YYYY-AA-GG olmalı ve başlangıç bitişten sonra olmamalı") from None
    return start, end


def population(c):
    """KNT-AN-18 (K-067): denetçinin örneklemi için popülasyon. GET ?from&to: aralıktaki tüm tamamlanmış icralar,
    önerilen örnek büyüklüğü ve sonuç dağılımı. Rastgele seçimi ekran yapar; test kaydı aralığı, popülasyonu ve seçim
    yöntemini dondurur."""
    authz.check(c.principal, TASKS, "read")
    control = crud.get(c.db, RESOURCES["controls"], c.params["id"])
    start, end = sample_range(c.query.get("from"), c.query.get("to"))
    items = population_rows(c.db, control["id"], start, end)
    names = people(c.db)
    by_result = {}
    for t in items:
        t["performed_by_name"] = names.get(t["performed_by"], t["performed_by"])
        by_result[t["result"]] = by_result.get(t["result"], 0) + 1
    return {"from": start, "to": end, "items": items, "population": len(items),
            "suggested": suggested_sample(c.db, control, len(items)), "by_result": by_result,
            "frequency": control["frequency"]}


def register(app):
    app.route("GET", API + "/control_tasks/board", board)
    app.route("GET", API + "/control_tasks/{id}/context", context)
    app.route("POST", API + "/control_tasks/{id}/perform", perform, max_body=MAX_UPLOAD_BODY)
    app.route("POST", API + "/control_tasks/{id}/review", review)
    app.route("POST", API + "/control_tasks/{id}/assign", assign)
    app.route("POST", API + "/control_tasks/{id}/cancel", cancel)
    app.route("POST", API + "/control_tasks/generate", generate_route)
    app.route("POST", API + "/control_tasks/enable", enable)
    app.route("POST", API + "/controls/{id}/tasks", start)
    app.route("POST", API + "/control_tasks/{id}/reopen", reopen)
    app.route("GET", API + "/controls/{id}/population", population)


def seed(db):
    for code, (value, description) in DEFAULT_POLICIES.items():
        db.execute("INSERT INTO tdr_policies (code, value_json, description) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                   (code, json.dumps(value), description))


def _register_policy_rules():                      # PLT-AN-20, K-062: her parametrenin doğrulayıcısı vardır
    from .core import POLICY_RULES, bool_rule, int_rule, keyed_ints_rule, subset_rule
    POLICY_RULES.update({"control_task.event_due_days": int_rule(1, 90, "Tamamlama süresi (gün)"),
                         "control_task.review_days": int_rule(1, 90, "Onay süresi (gün)"),
                         "control_task.four_eyes_criticality": subset_rule(("low", "medium", "high", "critical"),
                                                                           "Kritiklikler"),
                         "control_task.person_roles": subset_rule(tuple(sorted(CONTRIBUTORS)), "Roller"),
                         "control_task.note_required_results": subset_rule(RESULTS, "Sonuçlar"),
                         "control_task.event_requires_trigger": bool_rule(),
                         "control_task.reassign_on_change": bool_rule(),
                         "control_test.sample_sizes": keyed_ints_rule(SAMPLE_KEYS, 1, 250, "Örnek büyüklükleri")})


_register_policy_rules()
