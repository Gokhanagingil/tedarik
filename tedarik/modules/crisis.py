"""Kriz yönetimi modu — continuity modülünün parçası (K-027, ISO 22301 8.4).

Kriz ilan edilince seçilen planların adımları görev listesine kopyalanır (aktivasyon → müdahale → kurtarma → normale
dönüş); görevler sorumlusuna göre işaretlenir; kararlar, iletişim ve durum güncellemeleri değiştirilemez günlüğe yazılır.
Etkin kriz tüm kullanıcılara üst bantta görünür. Kriz kapanınca olay sonrası rapor yazılır ve devreye alınan her plan
için "gerçek olay" türünde bir tatbikat kaydı açılır (alınan dersler, gerçekleşen kurtarma süresi); böylece her planın
sınandığı görünür (K-056).

Yetki (K-056): ilan yönetim seviyesindedir. Kriz lideri (en az Yazma seviyesinde etkin kullanıcı) kendi krizinde aşama
geçişi, kapanış, tüm görevler ve günlük için yönetim seviyesiyle aynı işleri yapar. Görev sorumlusu görevini en az Yazma
seviyesindeyse günceller (K-046). Kapanmış krizin görevleri ve günlüğü değişmez.

K-069: kriz ekibi plan dışı görev ekler ve görevi yeniden atar; lider, önem ve açıklama değişikliği günlüğe kendiliğinden
yazılır (BCM-AN-29). Görevin hedef zamanı ilan (veya eklenme) anı + hedef süredir; sorumlu kullanıcıya atama bildirimi
gider, hedefi aşan görev için sorumluya ve lidere acil uyarı gider (BCM-AN-30). Etkilenen BİA'lar (planların BİA'ları ve
elle eklenenler) RTO geri sayımıyla izlenir; kriz kayıp olayına ve ITSM kaydına bağlanır; iletişim kaydı hedef kitleyle
tutulur (BCM-AN-32).
"""
from datetime import datetime, timedelta, timezone

from .. import audit, auth as authz, crud
from ..db import one, rows, utcnow
from ..http import API
from ..schema import RESOURCES, Resource, fk
from . import urgent

M = "continuity"
AUDIENCES = ("internal", "customers", "regulator", "media", "suppliers", "other")

INCIDENTS = Resource("bc_incidents", "Krizler", {
    "code": "TEXT UNIQUE", "title": "TEXT NOT NULL", "severity": "TEXT NOT NULL DEFAULT 'high'",
    "status": "TEXT NOT NULL DEFAULT 'active'", "description": "TEXT NOT NULL", "company_id": fk("companies", False),
    "commander": "TEXT NOT NULL", "declared_by": "TEXT", "declared_at": "TIMESTAMP NOT NULL", "recovered_at": "TIMESTAMP",
    "closed_at": "TIMESTAMP", "summary": "TEXT", "lessons_learned": "TEXT", "exercise_id": fk("bc_exercises", False),
    "loss_event_id": fk("loss_events", False), "external_ref": "TEXT",
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="KRZ", code_yearly=True, search=("code", "title", "external_ref"), api=("list", "get"),
    write="manage", enums={"severity": ("medium", "high", "critical"), "status": ("active", "recovering", "closed")})
Resource("bc_incident_plans", "Krizde devreye alınan planlar", {
    "incident_id": fk("bc_incidents", cascade=True), "plan_id": fk("bc_plans"),
    "exercise_id": fk("bc_exercises", False)},                     # kapanışta açılan gerçek olay tatbikatı (K-056)
    module=M, unique=(("incident_id", "plan_id"),), api=(), search=())
# BCM-AN-32 (K-069): krizden etkilenen süreçler BİA üzerinden (RTO geri sayımı)
INCIDENT_BIAS = Resource("bc_incident_bias", "Krizden etkilenen BİA'lar", {
    "incident_id": fk("bc_incidents", cascade=True), "bia_id": fk("bias"), "source": "TEXT NOT NULL DEFAULT 'plan'"},
    module=M, unique=(("incident_id", "bia_id"),), api=("list",), search=(), enums={"source": ("plan", "manual")})
TASKS = Resource("bc_incident_tasks", "Kriz Görevleri", {
    "incident_id": fk("bc_incidents"), "plan_id": fk("bc_plans", False), "phase": "TEXT NOT NULL DEFAULT 'response'",
    "position": "INTEGER NOT NULL DEFAULT 1", "action": "TEXT NOT NULL", "responsible": "TEXT",
    "target_minutes": "INTEGER", "status": "TEXT NOT NULL DEFAULT 'todo'", "done_at": "TIMESTAMP", "done_by": "TEXT",
    "note": "TEXT", "due_at": "TIMESTAMP", "created_at": "TIMESTAMP NOT NULL"},
    module=M, api=("list", "get"), search=("action", "responsible"), write="manage",
    enums={"phase": ("activation", "response", "recovery", "resumption"),
           "status": ("todo", "doing", "done", "skipped")})
LOG = Resource("bc_incident_log", "Kriz Günlüğü", {
    "incident_id": fk("bc_incidents"), "kind": "TEXT NOT NULL DEFAULT 'update'", "text": "TEXT NOT NULL",
    "author": "TEXT NOT NULL", "logged_at": "TIMESTAMP NOT NULL", "audience": "TEXT"},
    module=M, api=("list",), search=("text",), immutable=True,
    enums={"kind": ("decision", "communication", "update", "status"), "audience": AUDIENCES})


def _notify(db, *args, **kw):
    from .. import notify
    return notify.enqueue(db, *args, **kw)


def _everyone(db):
    return [r["username"] for r in rows(db, "SELECT username FROM users WHERE is_active=1")]


def _log(db, incident_id, kind, text, author, audience=None):
    db.execute("INSERT INTO tdr_bc_incident_log (incident_id, kind, text, author, logged_at, audience) VALUES (?,?,?,?,?,?)",
               (incident_id, kind, text, author, utcnow(), audience))


WRITERS = tuple(r for r, level in authz.LEVELS.items() if level >= authz.NEEDED["write"] and r in authz.ROLES)


def _commander(db, principal, value):
    """Kriz lideri: etkin ve en az Yazma seviyesinde bir platform kullanıcısının kullanıcı adı; boşsa ilan eden (K-056)."""
    from .. import people
    if value in (None, ""):
        return principal.username
    username = people.require(db, str(value).strip()[:160], "Kriz lideri", principal)
    if username != principal.username and username not in authz.role_holders(db, WRITERS):
        raise crud.Invalid("Kriz lideri en az Yazma seviyesinde (Birim Kullanıcısı ve üstü) etkin bir kullanıcı olmalı; "
                           "Görüntüleyici ve Denetçi lider olamaz")
    return username


def leads(db, principal, incident):
    """Oturumdaki kişi bu krizin lideri mi (eski kayıtta görünen adla yazılmış lider de tanınır)."""
    from .continuity import _is_person
    return principal.can("write") and _is_person(db, principal, incident["commander"])


def _require_crisis_team(c, incident):
    """Aşama geçişi, kapanış, görev ekleme ve atama, kriz bilgisinin güncellenmesi: yönetim seviyesi veya bu krizin
    lideri."""
    if leads(c.db, c.principal, incident):
        return
    try:
        authz.check(c.principal, INCIDENTS, "write")
    except crud.Forbidden:
        raise crud.Forbidden("Krizi kriz lideri veya kriz ekibi (yönetim seviyesi) yönetir") from None


def _due(start, minutes):
    """Görevin hedef zamanı: başlangıç + hedef süre (dakika). Hedef süresi olmayan görevin hedef zamanı yoktur."""
    if minutes is None:
        return None
    moment = datetime.fromisoformat(str(start).replace("Z", "+00:00")) + timedelta(minutes=int(minutes))
    return moment.astimezone(timezone.utc).isoformat(timespec="seconds")          # utcnow() biçimi


def _assignee(db, responsible):
    """Sorumlu bir platform kullanıcısına çevrilebiliyorsa kullanıcı adı (bildirim gider); rol adıysa None."""
    from .. import people
    return people.lookup(db, responsible)[0] if responsible else None


def _assigned_notice(db, incident, tasks):
    """BCM-AN-30 (K-069): görev sorumlusu kullanıcıysa atama bildirimi (kullanıcı başına tek ileti)."""
    by_user = {}
    for task in tasks:
        user = _assignee(db, task["responsible"])
        if user:
            by_user.setdefault(user, []).append(task)
    for user, items in by_user.items():
        lines = "\n".join(f"• {t['action'][:200]}" + (f" (hedef {t['target_minutes']} dk)" if t.get("target_minutes")
                                                        is not None else "") for t in items[:20])
        _notify(db, "crisis.task_assigned", f"Kriz görevi: {incident['code']} {incident['title']}"[:300],
                f"Size {len(items)} kriz görevi atandı:\n{lines}\n\nGörevleri kriz odasından ilerletin.", users=[user],
                link=f"#/crisis/{incident['id']}", object_type="bc_incidents", object_id=incident["id"],
                dedupe=f"krz:{incident['id']}:atama:{user}:{','.join(str(t['id']) for t in items)}")


def _set_bias(db, incident_id, bia_ids, source):
    """Etkilenen BİA'lar: plan kaynaklı satırlar planlardan, elle eklenenler istekten gelir; elle olanlar değiştirilir."""
    if source == "manual":
        db.execute("DELETE FROM tdr_bc_incident_bias WHERE incident_id=? AND source='manual'", (incident_id,))
    have = {r["bia_id"] for r in rows(db, "SELECT bia_id FROM tdr_bc_incident_bias WHERE incident_id=?", (incident_id,))}
    for bia_id in sorted(set(bia_ids) - have):
        db.execute("INSERT INTO tdr_bc_incident_bias (incident_id, bia_id, source) VALUES (?,?,?)",
                   (incident_id, bia_id, source))


def _check_bias(db, ids):
    if not isinstance(ids, list) or any(type(i) is not int for i in ids) or len(ids) > 100:
        raise crud.Invalid("bia_ids tamsayı listesi olmalı")
    if ids and len(rows(db, f"SELECT id FROM tdr_bias WHERE id IN ({','.join('?' * len(set(ids)))})",
                        sorted(set(ids)))) != len(set(ids)):
        raise crud.Invalid("Bulunamayan BİA seçildi")
    return sorted(set(ids))


def _check_refs(db, body):
    for key, res, label in (("company_id", "companies", "Şirket"), ("loss_event_id", "loss_events", "Kayıp olayı")):
        if body.get(key) is not None:
            if type(body[key]) is not int or not one(db, f"SELECT id FROM tdr_{res} WHERE id=?", (body[key],)):
                raise crud.Invalid(f"{key}: {label} bulunamadı")


def declare(c):
    """{title, description, severity, commander, plan_ids, company_id?, bia_ids?, loss_event_id?, external_ref?}: krizi
    ilan eder, plan adımlarını görevleştirir ve etkilenen BİA'ları bağlar."""
    from .continuity import current_bia
    authz.require_human(c.principal)
    authz.check(c.principal, INCIDENTS, "write")
    plan_ids = c.body.get("plan_ids") or []
    if not isinstance(plan_ids, list) or any(type(i) is not int for i in plan_ids) or len(plan_ids) > 20:
        raise crud.Invalid("plan_ids tamsayı listesi olmalı")
    plans = [crud.get(c.db, RESOURCES["bc_plans"], pid) for pid in plan_ids]
    if any(p["status"] != "approved" for p in plans):
        raise crud.Invalid("Yalnızca onaylı planlar devreye alınır")
    title, description = str(c.body.get("title") or "").strip(), str(c.body.get("description") or "").strip()
    if not title or not description:
        raise crud.Invalid("Kriz başlığı ve durumu gerekli")
    manual = _check_bias(c.db, c.body.get("bia_ids") or [])
    _check_refs(c.db, c.body)
    now = utcnow()
    incident_id = crud.insert(c.db, INCIDENTS, {
        "title": title[:300], "description": description, "severity": c.body.get("severity") or "high",
        "commander": _commander(c.db, c.principal, c.body.get("commander")),
        "company_id": c.body.get("company_id"), "loss_event_id": c.body.get("loss_event_id"),
        "external_ref": (str(c.body.get("external_ref") or "").strip() or None),
        "declared_by": c.principal.username, "declared_at": now, "status": "active"}, c.principal)
    count, from_plans = 0, set()
    for plan in plans:
        c.db.execute("INSERT INTO tdr_bc_incident_plans (incident_id, plan_id) VALUES (?,?)", (incident_id, plan["id"]))
        for step in rows(c.db, "SELECT * FROM tdr_bc_plan_steps WHERE plan_id=? AND status='active' ORDER BY CASE phase "
                               "WHEN 'activation' THEN 1 WHEN 'response' THEN 2 WHEN 'recovery' THEN 3 ELSE 4 END, position",
                         (plan["id"],)):
            c.db.execute("INSERT INTO tdr_bc_incident_tasks (incident_id, plan_id, phase, position, action, responsible, "
                         "target_minutes, status, due_at, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                         (incident_id, plan["id"], step["phase"], step["position"], step["action"], step["responsible"],
                          step["target_minutes"], "todo", _due(now, step["target_minutes"]), now))
            count += 1
        for link in rows(c.db, "SELECT bia_id FROM tdr_bc_plan_bias WHERE plan_id=?", (plan["id"],)):
            bia = one(c.db, "SELECT id, status FROM tdr_bias WHERE id=?", (current_bia(c.db, link["bia_id"]),))
            if bia and bia["status"] == "approved":
                from_plans.add(bia["id"])
    _set_bias(c.db, incident_id, from_plans, "plan")
    _set_bias(c.db, incident_id, manual, "manual")
    _log(c.db, incident_id, "status", f"Kriz ilan edildi ({c.principal.display_name or c.principal.username}). "
         f"Devreye alınan planlar: {', '.join(p['code'] for p in plans) or 'yok'}.", c.principal.username)
    audit.log(c.db, c.principal, "DECLARE", "bc_incidents", incident_id, {"plans": plan_ids, "tasks": count,
                                                                         "bias": sorted(from_plans | set(manual))})
    incident = crud.get(c.db, INCIDENTS, incident_id)
    _notify(c.db, "crisis.declared", f"KRİZ: {incident['code']} {title}", description[:1500], users=_everyone(c.db),
            link="#/crisis", object_type="bc_incidents", object_id=incident_id, dedupe=f"krz:{incident_id}:ilan")
    _assigned_notice(c.db, incident, rows(c.db, "SELECT * FROM tdr_bc_incident_tasks WHERE incident_id=? ORDER BY id",
                                          (incident_id,)))
    return 201, context_data(c.db, incident_id)


def _plans(db, incident):
    """Devreye alınan planlar (koda göre) ve kapanışta açılan tatbikatları. K-056 öncesi kapanan krizde tek tatbikat
    kriz kaydında durur; planı eşleşirse o plana gösterilir."""
    plans = rows(db, """SELECT p.id, p.code, p.title, m.exercise_id, x.code AS exercise_code, x.outcome AS exercise_outcome,
        x.target_recovery_minutes, x.achieved_recovery_minutes FROM tdr_bc_incident_plans m
        JOIN tdr_bc_plans p ON p.id=m.plan_id LEFT JOIN tdr_bc_exercises x ON x.id=m.exercise_id
        WHERE m.incident_id=? ORDER BY p.code, p.id""", (incident["id"],))
    if incident.get("exercise_id") and not any(p["exercise_id"] for p in plans):
        legacy = one(db, "SELECT id, code, plan_id, outcome, target_recovery_minutes, achieved_recovery_minutes "
                         "FROM tdr_bc_exercises WHERE id=?", (incident["exercise_id"],))
        for p in plans:
            if legacy and p["id"] == legacy["plan_id"]:
                p.update(exercise_id=legacy["id"], exercise_code=legacy["code"], exercise_outcome=legacy["outcome"],
                         target_recovery_minutes=legacy["target_recovery_minutes"],
                         achieved_recovery_minutes=legacy["achieved_recovery_minutes"])
    return plans


def _moment(value):
    return datetime.fromisoformat(str(value).replace("Z", "+00:00")) if value else datetime.now(timezone.utc)


def _minutes(start, end):
    return int((_moment(end) - _moment(start)).total_seconds() // 60)


def context_data(db, incident_id):
    item = crud.get(db, INCIDENTS, incident_id)
    item["plans"] = _plans(db, item)
    name = one(db, "SELECT display_name FROM users WHERE username=?", (item["commander"],))
    item["commander_name"] = (name or {}).get("display_name") or item["commander"]
    item["tasks"] = rows(db, """SELECT t.*, p.code AS plan_code FROM tdr_bc_incident_tasks t LEFT JOIN tdr_bc_plans p
        ON p.id=t.plan_id WHERE t.incident_id=? ORDER BY CASE t.phase WHEN 'activation' THEN 1 WHEN 'response' THEN 2
        WHEN 'recovery' THEN 3 ELSE 4 END, t.position, t.id""", (incident_id,))
    end = item["closed_at"]
    for task in item["tasks"]:                                       # BCM-AN-30: gecikme (dakika)
        late = _minutes(task["due_at"], task["done_at"] or end) if task["due_at"] else None
        task["overdue_minutes"] = late if late is not None and late > 0 else None
    item["log"] = rows(db, "SELECT * FROM tdr_bc_incident_log WHERE incident_id=? ORDER BY logged_at DESC, id DESC",
                       (incident_id,))
    # BCM-AN-32: etkilenen BİA'lar ve RTO geri sayımı (ilan + RTO; kurtarma anında durur)
    stop = item["recovered_at"] or item["closed_at"]
    item["bias"] = rows(db, """SELECT m.source, b.id, b.code, b.title, b.criticality, b.rto_hours, b.mtpd_hours,
        p.name AS process_name FROM tdr_bc_incident_bias m JOIN tdr_bias b ON b.id=m.bia_id LEFT JOIN tdr_processes p
        ON p.id=b.process_id WHERE m.incident_id=? ORDER BY CASE WHEN b.rto_hours IS NULL THEN 1 ELSE 0 END, b.rto_hours,
        b.code""", (incident_id,))
    elapsed = _minutes(item["declared_at"], stop)
    for b in item["bias"]:
        b["remaining_minutes"] = int(b["rto_hours"] * 60) - elapsed if b["rto_hours"] is not None else None
    item["loss_event"] = one(db, "SELECT id, code, title, status FROM tdr_loss_events WHERE id=?",
                             (item["loss_event_id"],)) if item["loss_event_id"] else None
    done = sum(1 for t in item["tasks"] if t["status"] in ("done", "skipped"))
    item["progress"] = {"total": len(item["tasks"]), "done": done,
                        "pct": round(100 * done / len(item["tasks"]), 1) if item["tasks"] else None,
                        "overdue": sum(1 for t in item["tasks"] if t["overdue_minutes"] and t["status"] in ("todo", "doing")),
                        "elapsed_minutes": _minutes(item["declared_at"], item["closed_at"]),
                        # BCM-AN-28: kurtarma süresi ilan → normale dönüş (yoksa şimdi / kapanış)
                        "recovery_minutes": _minutes(item["declared_at"], item["recovered_at"] or item["closed_at"])}
    return item


def context(c):
    authz.check(c.principal, INCIDENTS, "read")
    return context_data(c.db, c.params["id"])


def active(c):
    """Üst bant için etkin krizler: kriz kaydını okuyabilen herkes (iç kullanıcılar). MCP ve toplayıcı anahtarı alamaz;
    kural genel listeyle aynıdır (K-056, K-045)."""
    authz.check(c.principal, INCIDENTS, "read")
    return rows(c.db, """SELECT k.id, k.code, k.title, k.severity, k.status, k.declared_at, k.commander,
        COALESCE(u.display_name, k.commander) AS commander_name FROM tdr_bc_incidents k
        LEFT JOIN users u ON u.username=k.commander WHERE k.status<>'closed' ORDER BY k.declared_at DESC""")


def task_status(c):
    authz.require_human(c.principal)
    task = crud.get(c.db, TASKS, c.params["id"])
    incident = crud.get(c.db, INCIDENTS, task["incident_id"])
    if incident["status"] == "closed":
        raise crud.Conflict("Kapanmış krizin görevleri değişmez")
    mine = task["responsible"] in (c.principal.username, c.principal.display_name) and c.principal.can("write")
    if not (mine or c.principal.can("manage") or leads(c.db, c.principal, incident)):
        raise crud.Forbidden("Görevi sorumlusu (en az Yazma seviyesi), kriz lideri veya kriz ekibi (yönetim seviyesi) "
                             "günceller")
    status = c.body.get("status")
    if status not in TASKS.enums["status"]:
        raise crud.Invalid("Geçersiz görev durumu")
    note = (c.body.get("note") or "").strip()
    if status == "skipped" and not note:
        raise crud.Invalid("Atlanan görev için gerekçe yazın")
    done = status in ("done", "skipped")
    c.db.execute("UPDATE tdr_bc_incident_tasks SET status=?, note=COALESCE(?, note), done_at=?, done_by=? WHERE id=?",
                 (status, note or None, utcnow() if done else None, c.principal.username if done else None, task["id"]))
    _log(c.db, incident["id"], "update", f"Görev {'tamamlandı' if status == 'done' else 'atlandı' if status == 'skipped' else 'başladı' if status == 'doing' else 'yeniden açıldı'}: "
         f"{task['action'][:200]}" + (f" — {note}" if note else ""), c.principal.username)
    audit.log(c.db, c.principal, "UPDATE", "bc_incident_tasks", task["id"], {"status": status, "note": note})
    return context_data(c.db, incident["id"])


def _open_incident(c, incident_id):
    incident = crud.get(c.db, INCIDENTS, incident_id)
    authz.require_human(c.principal)
    _require_crisis_team(c, incident)
    if incident["status"] == "closed":
        raise crud.Conflict("Kapanmış krizin görevleri değişmez")
    return incident


def _responsible(db, value):
    """Görev sorumlusu: kullanıcıya çevrilebiliyorsa kullanıcı adı, değilse rol adı olarak serbest metin."""
    value = str(value or "").strip()[:160]
    if not value:
        raise crud.Invalid("responsible: görev sorumlusu gerekli")
    return _assignee(db, value) or value


def add_task(c):
    """BCM-AN-29 (K-069): {action, responsible, phase?, target_minutes?, note?}: plan dışı görev (kriz ekibi)."""
    incident = _open_incident(c, c.params["id"])
    action = str(c.body.get("action") or "").strip()
    phase = c.body.get("phase") or "response"
    minutes = c.body.get("target_minutes")
    if not action:
        raise crud.Invalid("action: yapılacak iş gerekli")
    if phase not in TASKS.enums["phase"]:
        raise crud.Invalid("phase şunlardan biri olmalı: " + ", ".join(TASKS.enums["phase"]))
    if minutes is not None and (type(minutes) is not int or minutes < 0):
        raise crud.Invalid("target_minutes: hedef süre sıfır veya pozitif tamsayı (dakika) olmalı")
    responsible = _responsible(c.db, c.body.get("responsible"))
    last = one(c.db, "SELECT MAX(position) AS n FROM tdr_bc_incident_tasks WHERE incident_id=? AND phase=?",
               (incident["id"], phase))
    now = utcnow()
    task_id = c.db.execute(
        "INSERT INTO tdr_bc_incident_tasks (incident_id, plan_id, phase, position, action, responsible, target_minutes, "
        "status, note, due_at, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (incident["id"], None, phase, int((last or {}).get("n") or 0) + 1, action[:1000], responsible, minutes, "todo",
         (str(c.body.get("note") or "").strip() or None), _due(now, minutes), now)).lastrowid
    _log(c.db, incident["id"], "decision", f"Plan dışı görev eklendi: {action[:200]} — sorumlu {responsible}"
         + (f", hedef {minutes} dk" if minutes is not None else ""), c.principal.username)
    audit.log(c.db, c.principal, "CREATE", "bc_incident_tasks", task_id, {"incident_id": incident["id"],
                                                                          "responsible": responsible})
    _assigned_notice(c.db, incident, [crud.get(c.db, TASKS, task_id)])
    return 201, context_data(c.db, incident["id"])


def assign_task(c):
    """BCM-AN-29 (K-069): {responsible, note?}: açık görevi yeniden atar (kriz ekibi); günlüğe yazılır."""
    task = crud.get(c.db, TASKS, c.params["id"])
    incident = _open_incident(c, task["incident_id"])
    if task["status"] in ("done", "skipped"):
        raise crud.Conflict("Tamamlanmış veya atlanmış görev yeniden atanmaz; önce yeniden açın")
    responsible = _responsible(c.db, c.body.get("responsible"))
    if responsible == task["responsible"]:
        raise crud.Invalid("Görev zaten bu sorumluda")
    note = str(c.body.get("note") or "").strip()
    c.db.execute("UPDATE tdr_bc_incident_tasks SET responsible=? WHERE id=?", (responsible, task["id"]))
    _log(c.db, incident["id"], "decision", f"Görev yeniden atandı: {task['action'][:200]} — {task['responsible'] or '—'} → "
         f"{responsible}" + (f" ({note[:500]})" if note else ""), c.principal.username)
    audit.log(c.db, c.principal, "ASSIGN", "bc_incident_tasks", task["id"],
              {"önceki": task["responsible"], "yeni": responsible}, description=note[:2000] or None)
    _assigned_notice(c.db, incident, [crud.get(c.db, TASKS, task["id"])])
    return context_data(c.db, incident["id"])


def update(c):
    """BCM-AN-29/32 (K-069): {commander?, severity?, description?, bia_ids?, company_id?, loss_event_id?, external_ref?}.
    Lider devri, önem ve açıklama değişikliği günlüğe kendiliğinden yazılır. Kapanmış krizde yalnızca kayıp olayı ve
    dış kayıt numarası bağlanır (olay sonrası kayıp hesabı)."""
    from .. import labels
    incident = crud.get(c.db, INCIDENTS, c.params["id"])
    authz.require_human(c.principal)
    _require_crisis_team(c, incident)
    body = {k: v for k, v in (c.body or {}).items() if k in ("commander", "severity", "description", "bia_ids",
                                                             "company_id", "loss_event_id", "external_ref")}
    if not body:
        raise crud.Invalid("Güncellenecek alan yok")
    if incident["status"] == "closed" and set(body) - {"loss_event_id", "external_ref"}:
        raise crud.Conflict("Kapanmış krizde yalnızca kayıp olayı ve dış kayıt numarası bağlanır")
    _check_refs(c.db, body)
    changes, lines = {}, []
    if "commander" in body:
        commander = _commander(c.db, c.principal, body["commander"])
        if commander != incident["commander"]:
            changes["commander"] = commander
            names = {r["username"]: r["display_name"] or r["username"] for r in rows(
                c.db, "SELECT username, display_name FROM users WHERE username IN (?,?)", (incident["commander"], commander))}
            lines.append(f"Kriz lideri devredildi: {names.get(incident['commander'], incident['commander'])} → "
                         f"{names.get(commander, commander)}")
    if "severity" in body and body["severity"] != incident["severity"]:
        if body["severity"] not in INCIDENTS.enums["severity"]:
            raise crud.Invalid("severity şunlardan biri olmalı: " + ", ".join(INCIDENTS.enums["severity"]))
        changes["severity"] = body["severity"]
        lines.append(f"Önem değişti: {labels.choice('bc_incidents', 'severity', incident['severity'])} → "
                     f"{labels.choice('bc_incidents', 'severity', body['severity'])}")
    if "description" in body and str(body["description"] or "").strip() != incident["description"]:
        text = str(body["description"] or "").strip()
        if not text:
            raise crud.Invalid("description: kriz durumu boş bırakılamaz")
        changes["description"] = text
        lines.append(f"Durum açıklaması güncellendi: {text[:500]}")
    for key in ("company_id", "loss_event_id"):
        if key in body and body[key] != incident[key]:
            changes[key] = body[key]
    if "external_ref" in body and (str(body["external_ref"] or "").strip() or None) != incident["external_ref"]:
        changes["external_ref"] = str(body["external_ref"] or "").strip()[:200] or None
    if "loss_event_id" in changes:
        event = one(c.db, "SELECT code FROM tdr_loss_events WHERE id=?", (changes["loss_event_id"],))
        lines.append(f"Kayıp olayı bağlandı: {event['code']}" if event else "Kayıp olayı bağı kaldırıldı")
    if "bia_ids" in body:
        before = {r["bia_id"] for r in rows(c.db, "SELECT bia_id FROM tdr_bc_incident_bias WHERE incident_id=?",
                                            (incident["id"],))}
        _set_bias(c.db, incident["id"], _check_bias(c.db, body["bia_ids"]), "manual")
        after = {r["bia_id"] for r in rows(c.db, "SELECT bia_id FROM tdr_bc_incident_bias WHERE incident_id=?",
                                           (incident["id"],))}
        if before != after:
            codes = {r["id"]: r["code"] for r in rows(c.db, f"SELECT id, code FROM tdr_bias WHERE id IN "
                                                            f"({','.join('?' * len(before | after)) or 'NULL'})",
                                                      sorted(before | after))}
            lines.append("Etkilenen BİA'lar: " + ", ".join(codes[i] for i in sorted(after, key=codes.get)) if after
                         else "Etkilenen BİA'lar temizlendi")
            changes.setdefault("_bias", sorted(after))
    if not changes:
        raise crud.Invalid("Değişiklik yok")
    sets = {k: v for k, v in changes.items() if not k.startswith("_")}
    if sets:
        c.db.execute(f"UPDATE tdr_bc_incidents SET {', '.join(f'{k}=?' for k in sets)}, updated_at=? WHERE id=?",
                     (*sets.values(), utcnow(), incident["id"]))
    if lines and incident["status"] != "closed":
        _log(c.db, incident["id"], "decision" if {"commander", "severity"} & set(changes) else "update",
             "; ".join(lines), c.principal.username)
    audit.log(c.db, c.principal, "UPDATE", "bc_incidents", incident["id"],
              {"önceki": {k: incident.get(k) for k in sets}, "yeni": sets, **({"bias": changes["_bias"]}
                                                                              if "_bias" in changes else {})})
    if "commander" in changes:
        _notify(c.db, "crisis.task_assigned", f"Kriz liderliği size devredildi: {incident['code']} {incident['title']}"[:300],
                "Kriz odasından aşama geçişi, görev ve günlük yönetimini sürdürün.", users=[changes["commander"]],
                link=f"#/crisis/{incident['id']}", object_type="bc_incidents", object_id=incident["id"],
                dedupe=f"krz:{incident['id']}:lider:{changes['commander']}:{utcnow()}")
    return context_data(c.db, incident["id"])


def add_log(c):
    authz.require_human(c.principal)
    incident = crud.get(c.db, INCIDENTS, c.params["id"])
    authz.check(c.principal, INCIDENTS, "read")
    if not c.principal.can("write"):
        raise crud.Forbidden("Günlüğe kriz ekibi yazar")
    if incident["status"] == "closed":                           # BCM-AN-31: kapanmış kriz kaydı değişmez
        raise crud.Conflict("Kapanmış krizin günlüğüne yazılmaz; olay sonrası değerlendirme tatbikat kaydında sürer")
    kind, text = c.body.get("kind") or "update", str(c.body.get("text") or "").strip()
    if kind not in ("decision", "communication", "update") or not text:
        raise crud.Invalid("Günlük türü ve metni gerekli")
    audience = c.body.get("audience") or None                    # BCM-AN-32: iletişimin hedef kitlesi
    if kind == "communication" and audience not in AUDIENCES:
        raise crud.Invalid("İletişim kaydında hedef kitle seçin: " + ", ".join(AUDIENCES))
    if kind != "communication" and audience:
        raise crud.Invalid("Hedef kitle yalnızca iletişim kaydında seçilir")
    _log(c.db, incident["id"], kind, text[:4000], c.principal.username, audience)
    audit.log(c.db, c.principal, "LOG", "bc_incidents", incident["id"], {"kind": kind, "audience": audience})
    return context_data(c.db, incident["id"])


def close_exercises(db, incident, summary, lessons, now):
    """Kapanışta devreye alınan her plan için "gerçek olay" tatbikatı (K-056, BCM-AN-27/28). Hedef planın kapsadığı
    BİA'ların en kısa RTO'su; gerçekleşen kurtarma ilan → kurtarma zamanı; sonuç planın görevleri bitmiş ve hedef
    aşılmamışsa Başarılı, değilse Kısmen başarılı (K-048). Dönüş: ilk planın tatbikatı (kriz kaydındaki bağ)."""
    from .continuity import plan_target_minutes
    achieved = _minutes(incident["declared_at"], incident["recovered_at"] or now)
    first = None
    for plan in _plans(db, incident):
        if plan["exercise_id"]:
            first = first or plan["exercise_id"]
            continue
        tasks = rows(db, "SELECT status FROM tdr_bc_incident_tasks WHERE incident_id=? AND plan_id=?",
                     (incident["id"], plan["id"]))
        finished = all(t["status"] in ("done", "skipped") for t in tasks)
        target = plan_target_minutes(db, plan["id"])
        met = finished and (target is None or achieved <= target)
        exercise_id = crud.insert(db, RESOURCES["bc_exercises"], {
            "title": f"Gerçek olay: {incident['title']}"[:300], "exercise_type": "real_incident",
            "plan_id": plan["id"], "scenario": incident["description"], "planned_date": str(incident["declared_at"])[:10],
            "actual_date": str(now)[:10], "status": "completed", "facilitator": incident["commander"],
            "achieved_recovery_minutes": achieved, "outcome": "successful" if met else "partially_successful",
            "objectives": f"Kriz {incident['code']} sırasında {plan['code']} planının uygulanması",
            "lessons_learned": lessons, "report": summary}, None)
        db.execute("UPDATE tdr_bc_incident_plans SET exercise_id=? WHERE incident_id=? AND plan_id=?",
                   (exercise_id, incident["id"], plan["id"]))
        first = first or exercise_id
    return first


def transition(c):
    """active → recovering → closed. Kapanışta olay sonrası rapor zorunlu; her plan 'gerçek olay' tatbikatına dönüşür."""
    authz.require_human(c.principal)
    incident = crud.get(c.db, INCIDENTS, c.params["id"])
    _require_crisis_team(c, incident)
    target = c.body.get("status")
    allowed = {"active": ("recovering", "closed"), "recovering": ("active", "closed")}.get(incident["status"], ())
    if target not in allowed:
        raise crud.Conflict("Bu geçiş yapılamaz")
    now = utcnow()
    if target == "recovering":
        c.db.execute("UPDATE tdr_bc_incidents SET status='recovering', recovered_at=?, updated_at=? WHERE id=?",
                     (now, now, incident["id"]))
        _log(c.db, incident["id"], "status", "Hizmetler kurtarıldı; normale dönüş aşaması.", c.principal.username)
    elif target == "active":
        # BCM-AN-28: kurtarma geri alındı; kurtarma zamanı silinir, önceki an günlükte kalır
        c.db.execute("UPDATE tdr_bc_incidents SET status='active', recovered_at=NULL, updated_at=? WHERE id=?",
                     (now, incident["id"]))
        _log(c.db, incident["id"], "status", "Kriz yeniden etkin (önceki kurtarma zamanı: "
             f"{str(incident['recovered_at'] or '—')[:16].replace('T', ' ')}).", c.principal.username)
    else:
        summary, lessons = str(c.body.get("summary") or "").strip(), str(c.body.get("lessons_learned") or "").strip()
        if len(summary) < 20 or not lessons:
            raise crud.Invalid("Olay sonrası rapor (özet) ve alınan dersler gerekli")
        if not incident["recovered_at"]:              # normale dönüşe geçmeden kapanış: kurtarma anı kapanıştır
            c.db.execute("UPDATE tdr_bc_incidents SET recovered_at=? WHERE id=?", (now, incident["id"]))
            incident["recovered_at"] = now
        exercise_id = close_exercises(c.db, incident, summary, lessons, now)
        c.db.execute("UPDATE tdr_bc_incidents SET status='closed', closed_at=?, summary=?, lessons_learned=?, exercise_id=?, "
                     "updated_at=? WHERE id=?", (now, summary, lessons, exercise_id, now, incident["id"]))
        _log(c.db, incident["id"], "status", "Kriz kapatıldı; olay sonrası rapor yazıldı.", c.principal.username)
        _notify(c.db, "crisis.closed", f"Kriz kapatıldı: {incident['code']} {incident['title']}", summary[:1500],
                users=_everyone(c.db), link=f"#/crisis/{incident['id']}", object_type="bc_incidents",
                object_id=incident["id"], dedupe=f"krz:{incident['id']}:kapanis")
    audit.log(c.db, c.principal, "TRANSITION", "bc_incidents", incident["id"], {"status": target})
    return context_data(c.db, incident["id"])


@urgent
def overdue_tasks(db, app):
    """BCM-AN-30 (K-069): hedef zamanı geçmiş açık kriz görevi için sorumluya (kullanıcıysa) ve kriz liderine bir kez
    uyarı. Her iletim çalışmasında (10 dakikada bir) denetlenir."""
    if not app.enabled(M):
        return 0
    count = 0
    for t in rows(db, """SELECT t.id, t.action, t.responsible, t.due_at, t.target_minutes, k.id AS incident_id, k.code,
        k.title, k.commander FROM tdr_bc_incident_tasks t JOIN tdr_bc_incidents k ON k.id=t.incident_id
        WHERE t.status IN ('todo','doing') AND k.status<>'closed' AND t.due_at IS NOT NULL AND t.due_at < ?""",
                  (utcnow(),)):
        users = sorted({_assignee(db, t["responsible"]), _assignee(db, t["commander"])} - {None})
        if users:
            count += _notify(db, "crisis.task_overdue", f"Kriz görevi gecikti: {t['code']} {t['action']}"[:300],
                             f"{t['title']} krizindeki görev hedef süreyi ({t['target_minutes']} dk) aştı. Sorumlu: "
                             f"{t['responsible'] or '—'}. Görevi ilerletin veya kriz liderine bildirin.", users=users,
                             link=f"#/crisis/{t['incident_id']}", object_type="bc_incident_tasks", object_id=t["id"],
                             dedupe=f"krz-gorev:{t['id']}:gecikme")
    return count


def register(app):
    app.route("POST", API + "/bc_incidents/declare", declare)
    app.route("GET", API + "/bc_incidents/active", active)
    app.route("GET", API + "/bc_incidents/{id}/context", context)
    app.route("POST", API + "/bc_incidents/{id}/log", add_log)
    app.route("POST", API + "/bc_incidents/{id}/transition", transition)
    app.route("POST", API + "/bc_incidents/{id}/tasks", add_task)
    app.route("POST", API + "/bc_incidents/{id}/update", update)
    app.route("POST", API + "/bc_incident_tasks/{id}/status", task_status)
    app.route("POST", API + "/bc_incident_tasks/{id}/assign", assign_task)
