"""İşletim izleme (analiz PLT-AN-45, PLT-AN-47; K-049): zamanlanmış işlerin çalışma kaydı ve son durumu.

Her zamanlanmış iş (bildirim gönderimi, günlük özet, iç otomatik kontroller, CMDB senkronu, yedek, sunucu dışı kopya,
geri yükleme denemesi) bittiğinde `tdr_job_runs` tablosuna başlangıç, bitiş, sonuç ve özetle değişmez bir satır yazar
(`tedarik/jobs.py`). Hata veren iş Yöneticilere bildirilir (`job.failed`). Beklenen aralık `jobs.max_age_hours`
politikasındadır; sağlık kontrolü geciken, hiç çalışmayan ve son çalışması hata veren işi gösterir.
"""
from datetime import datetime, timedelta, timezone

from .. import auth as authz
from ..db import rows
from ..http import API
from ..schema import Resource

JOBS = {   # ad: (Türkçe ad, ne zaman çalışır)
    "notify.deliver": ("Bildirim gönderimi", "10 dakikada bir"),
    "notify.digest": ("Hatırlatmalar ve günlük iş özeti", "her sabah 07:41"),
    "grc.run": ("İç otomatik kontroller", "her sabah 07:13 (özetten önce)"),
    "cmdb.sync": ("CMDB senkronu ve CI risk kuralları", "her sabah 06:53"),
    "backup": ("Veritabanı yedeği", "her gece 05:17"),
    "backup.offsite": ("Yedeğin şifreli sunucu dışı kopyası", "yedekten hemen sonra"),
    "restore.test": ("Yedekten geri yükleme denemesi", "ayda bir (ayın 3'ü 06:07)"),
}
DEFAULT_MAX_AGE = {"notify.deliver": 1, "notify.digest": 26, "grc.run": 26, "cmdb.sync": 26, "backup": 26,
                   "backup.offsite": 26, "restore.test": 840}

JOB_RUNS = Resource("job_runs", "Zamanlanmış İş Çalışmaları", {
    "job": "TEXT NOT NULL", "started_at": "TIMESTAMP NOT NULL", "finished_at": "TIMESTAMP NOT NULL",
    "status": "TEXT NOT NULL", "summary": "TEXT", "error": "TEXT"},
    module="core", api=("list", "get"), search=("job", "summary"), immutable=True, read_roles={"ADMIN"},
    write="admin", enums={"status": ("ok", "failed", "skipped")}, indexes=(("job", "finished_at"),))


def max_age_rule(value):
    """`jobs.max_age_hours` politika doğrulayıcısı (core.POLICY_RULES)."""
    from .. import crud
    if not isinstance(value, dict) or set(value) - set(JOBS):
        raise crud.Invalid("İş adı → saat sözlüğü olmalı; bilinen işler: " + ", ".join(JOBS))
    for key, hours in value.items():
        if hours is not None and (type(hours) is not int or not 0 <= hours <= 2000):
            raise crud.Invalid(f"{key}: 0–2000 arasında saat (0 veya boş: izlenmez)")


def _parse(value):
    text = str(value).replace(" ", "T")
    stamp = datetime.fromisoformat(text.replace("Z", "+00:00"))
    return stamp if stamp.tzinfo else stamp.replace(tzinfo=timezone.utc)


def status(db, now=None):
    """Her işin son çalışması, son başarılı çalışması ve durumu: ok | failed | late | never | skipped | off."""
    from .core import policy
    now = now or datetime.now(timezone.utc)
    limits = {**DEFAULT_MAX_AGE, **(policy(db, "jobs.max_age_hours", {}) or {})}
    last, last_ok = {}, {}
    for r in rows(db, "SELECT * FROM tdr_job_runs WHERE id IN (SELECT MAX(id) FROM tdr_job_runs GROUP BY job)"):
        last[r["job"]] = r
    for r in rows(db, "SELECT job, MAX(finished_at) AS at FROM tdr_job_runs WHERE status='ok' GROUP BY job"):
        last_ok[r["job"]] = r["at"]
    out = []
    for key, (label, when) in JOBS.items():
        run, hours = last.get(key), limits.get(key)
        if not hours:
            state = "off"
        elif run is None:
            state = "never"
        elif run["status"] == "failed":
            state = "failed"
        elif now - _parse(run["finished_at"]) > timedelta(hours=hours):
            state = "late"
        else:
            state = run["status"]                      # ok | skipped (ör. sunucu dışı hedef tanımlı değil)
        out.append({"job": key, "label": label, "when": when, "max_age_hours": hours, "state": state,
                    "last_run_id": run["id"] if run else None, "last_status": run["status"] if run else None,
                    "last_finished_at": run["finished_at"] if run else None, "last_summary": run["summary"] if run else None,
                    "last_error": run["error"] if run else None, "last_ok_at": last_ok.get(key)})
    return out


def health_items(db):
    """Sağlık kontrolü: (sorunlu işler, izlenen iş sayısı). Atlanan (yapılandırılmamış) iş de sorun sayılır."""
    items = []
    reasons = {"failed": "Son çalışma hata verdi", "late": "Beklenen sürede çalışmadı", "never": "Hiç çalışmadı",
               "skipped": "Atlandı (yapılandırılmamış)"}
    watched = [s for s in status(db) if s["state"] != "off"]
    for s in watched:
        if s["state"] in reasons:
            detail = reasons[s["state"]] + (f" — son: {str(s['last_finished_at'])[:16]}" if s["last_finished_at"] else "")
            items.append({"id": s["last_run_id"], "code": s["job"], "title": s["label"], "detail": detail})
    return items, len(watched)


def admins(db):
    return authz.role_holders(db, ("ADMIN",))


def job_status(c):
    authz.check(c.principal, JOB_RUNS, "read")
    return {"jobs": status(c.db)}


def register(app):
    app.route("GET", API + "/jobs/status", job_status)
