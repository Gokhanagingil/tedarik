"""Kriz yönetimi modu — continuity modülünün parçası (K-027, ISO 22301 8.4).

Kriz ilan edilince seçilen planların adımları görev listesine kopyalanır (aktivasyon → müdahale → kurtarma → normale
dönüş); görevler sorumlusuna göre işaretlenir; kararlar, iletişim ve durum güncellemeleri değiştirilemez günlüğe yazılır.
Etkin kriz tüm kullanıcılara üst bantta görünür. Kriz kapanınca olay sonrası rapor yazılır ve devreye alınan her plan
için "gerçek olay" türünde bir tatbikat kaydı açılır (alınan dersler, gerçekleşen kurtarma süresi); böylece her planın
sınandığı görünür (K-056).

Yetki (K-056): ilan yönetim seviyesindedir. Kriz lideri (en az Yazma seviyesinde etkin kullanıcı) kendi krizinde aşama
geçişi, kapanış, tüm görevler ve günlük için yönetim seviyesiyle aynı işleri yapar. Görev sorumlusu görevini en az Yazma
seviyesindeyse günceller (K-046). Kapanmış krizin görevleri ve günlüğü değişmez.
"""
from datetime import datetime, timezone

from .. import audit, auth as authz, crud
from ..db import one, rows, utcnow
from ..http import API
from ..schema import RESOURCES, Resource, fk

M = "continuity"

INCIDENTS = Resource("bc_incidents", "Krizler", {
    "code": "TEXT UNIQUE", "title": "TEXT NOT NULL", "severity": "TEXT NOT NULL DEFAULT 'high'",
    "status": "TEXT NOT NULL DEFAULT 'active'", "description": "TEXT NOT NULL", "company_id": fk("companies", False),
    "commander": "TEXT NOT NULL", "declared_by": "TEXT", "declared_at": "TIMESTAMP NOT NULL", "recovered_at": "TIMESTAMP",
    "closed_at": "TIMESTAMP", "summary": "TEXT", "lessons_learned": "TEXT", "exercise_id": fk("bc_exercises", False),
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="KRZ", code_yearly=True, search=("code", "title"), api=("list", "get"), write="manage",
    enums={"severity": ("medium", "high", "critical"), "status": ("active", "recovering", "closed")})
Resource("bc_incident_plans", "Krizde devreye alınan planlar", {
    "incident_id": fk("bc_incidents", cascade=True), "plan_id": fk("bc_plans"),
    "exercise_id": fk("bc_exercises", False)},                     # kapanışta açılan gerçek olay tatbikatı (K-056)
    module=M, unique=(("incident_id", "plan_id"),), api=(), search=())
TASKS = Resource("bc_incident_tasks", "Kriz Görevleri", {
    "incident_id": fk("bc_incidents"), "plan_id": fk("bc_plans", False), "phase": "TEXT NOT NULL DEFAULT 'response'",
    "position": "INTEGER NOT NULL DEFAULT 1", "action": "TEXT NOT NULL", "responsible": "TEXT",
    "target_minutes": "INTEGER", "status": "TEXT NOT NULL DEFAULT 'todo'", "done_at": "TIMESTAMP", "done_by": "TEXT",
    "note": "TEXT", "created_at": "TIMESTAMP NOT NULL"},
    module=M, api=("list", "get"), search=("action", "responsible"), write="manage",
    enums={"phase": ("activation", "response", "recovery", "resumption"),
           "status": ("todo", "doing", "done", "skipped")})
LOG = Resource("bc_incident_log", "Kriz Günlüğü", {
    "incident_id": fk("bc_incidents"), "kind": "TEXT NOT NULL DEFAULT 'update'", "text": "TEXT NOT NULL",
    "author": "TEXT NOT NULL", "logged_at": "TIMESTAMP NOT NULL"},
    module=M, api=("list",), search=("text",), immutable=True,
    enums={"kind": ("decision", "communication", "update", "status")})


def _notify(db, *args, **kw):
    from .. import notify
    return notify.enqueue(db, *args, **kw)


def _everyone(db):
    return [r["username"] for r in rows(db, "SELECT username FROM users WHERE is_active=1")]


def _log(db, incident_id, kind, text, author):
    db.execute("INSERT INTO tdr_bc_incident_log (incident_id, kind, text, author, logged_at) VALUES (?,?,?,?,?)",
               (incident_id, kind, text, author, utcnow()))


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
    """Aşama geçişi ve kapanış: yönetim seviyesi veya bu krizin lideri."""
    if leads(c.db, c.principal, incident):
        return
    try:
        authz.check(c.principal, INCIDENTS, "write")
    except crud.Forbidden:
        raise crud.Forbidden("Krizi kriz lideri veya kriz ekibi (yönetim seviyesi) yönetir") from None


def declare(c):
    """{title, description, severity, commander, plan_ids, company_id?}: krizi ilan eder ve plan adımlarını görevleştirir."""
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
    now = utcnow()
    incident_id = crud.insert(c.db, INCIDENTS, {
        "title": title[:300], "description": description, "severity": c.body.get("severity") or "high",
        "commander": _commander(c.db, c.principal, c.body.get("commander")),
        "company_id": c.body.get("company_id"), "declared_by": c.principal.username, "declared_at": now,
        "status": "active"}, c.principal)
    count = 0
    for plan in plans:
        c.db.execute("INSERT INTO tdr_bc_incident_plans (incident_id, plan_id) VALUES (?,?)", (incident_id, plan["id"]))
        for step in rows(c.db, "SELECT * FROM tdr_bc_plan_steps WHERE plan_id=? ORDER BY CASE phase WHEN 'activation' THEN 1 "
                               "WHEN 'response' THEN 2 WHEN 'recovery' THEN 3 ELSE 4 END, position", (plan["id"],)):
            c.db.execute("INSERT INTO tdr_bc_incident_tasks (incident_id, plan_id, phase, position, action, responsible, "
                         "target_minutes, status, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                         (incident_id, plan["id"], step["phase"], step["position"], step["action"], step["responsible"],
                          step["target_minutes"], "todo", now))
            count += 1
    _log(c.db, incident_id, "status", f"Kriz ilan edildi ({c.principal.display_name or c.principal.username}). "
         f"Devreye alınan planlar: {', '.join(p['code'] for p in plans) or 'yok'}.", c.principal.username)
    audit.log(c.db, c.principal, "DECLARE", "bc_incidents", incident_id, {"plans": plan_ids, "tasks": count})
    incident = crud.get(c.db, INCIDENTS, incident_id)
    _notify(c.db, "crisis.declared", f"KRİZ: {incident['code']} {title}", description[:1500], users=_everyone(c.db),
            link="#/crisis", object_type="bc_incidents", object_id=incident_id, dedupe=f"krz:{incident_id}:ilan")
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


def _minutes(start, end):
    a = datetime.fromisoformat(str(start).replace("Z", "+00:00"))
    b = datetime.fromisoformat(str(end).replace("Z", "+00:00")) if end else datetime.now(timezone.utc)
    return int((b - a).total_seconds() // 60)


def context_data(db, incident_id):
    item = crud.get(db, INCIDENTS, incident_id)
    item["plans"] = _plans(db, item)
    name = one(db, "SELECT display_name FROM users WHERE username=?", (item["commander"],))
    item["commander_name"] = (name or {}).get("display_name") or item["commander"]
    item["tasks"] = rows(db, """SELECT t.*, p.code AS plan_code FROM tdr_bc_incident_tasks t LEFT JOIN tdr_bc_plans p
        ON p.id=t.plan_id WHERE t.incident_id=? ORDER BY CASE t.phase WHEN 'activation' THEN 1 WHEN 'response' THEN 2
        WHEN 'recovery' THEN 3 ELSE 4 END, t.position, t.id""", (incident_id,))
    item["log"] = rows(db, "SELECT * FROM tdr_bc_incident_log WHERE incident_id=? ORDER BY logged_at DESC, id DESC",
                       (incident_id,))
    done = sum(1 for t in item["tasks"] if t["status"] in ("done", "skipped"))
    item["progress"] = {"total": len(item["tasks"]), "done": done,
                        "pct": round(100 * done / len(item["tasks"]), 1) if item["tasks"] else None,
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
    _log(c.db, incident["id"], kind, text[:4000], c.principal.username)
    audit.log(c.db, c.principal, "LOG", "bc_incidents", incident["id"], {"kind": kind})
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


def register(app):
    app.route("POST", API + "/bc_incidents/declare", declare)
    app.route("GET", API + "/bc_incidents/active", active)
    app.route("GET", API + "/bc_incidents/{id}/context", context)
    app.route("POST", API + "/bc_incidents/{id}/log", add_log)
    app.route("POST", API + "/bc_incidents/{id}/transition", transition)
    app.route("POST", API + "/bc_incident_tasks/{id}/status", task_status)
