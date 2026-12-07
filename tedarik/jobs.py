"""Zamanlanmış işlerin çalışma kaydı (analiz PLT-AN-45, K-049).

Python işleri (`notify`, `grc_run`, `cmdb_sync`) gövdelerini `run(app, iş, işlev)` ile çalıştırır: sonuç, süre ve
hata `tdr_job_runs` tablosuna yazılır; hata veren iş Yöneticilere bildirilir ve komut sıfırdan farklı kodla çıkar.
Kabuk betikleri (yedek, sunucu dışı kopya, geri yükleme denemesi) sonucunu uygulama konteynerinde yazar:

    python -m tedarik.jobs note backup ok "Yedek alındı: 41 MB" [--started 2026-12-07T02:17:00Z]
    python -m tedarik.jobs status          # her işin son durumu (izleme için; hata/gecikmede çıkış kodu 1)
"""
import sys
from datetime import datetime, timezone

from .db import utcnow

STATUSES = ("ok", "failed", "skipped")


class Skipped(Exception):
    """İş çalışmadı ama hata da değil (modül kapalı, hedef tanımlı değil). İleti özet olarak kaydedilir."""


class Failed(Exception):
    """İş tamamlandı ama sonucu hatalı (ör. senkron başarısız, hiçbir ileti gönderilemedi). Yapılan değişiklikler
    (ör. senkronun kendi hata kaydı, deneme sayıları) korunur; iş "hata" olarak kaydedilir."""


def record(db, job, status, summary=None, error=None, started_at=None):
    """Bir çalışmayı kaydeder; hata ise Yöneticilere bildirim kuyruğa yazılır. Dönüş: kayıt kimliği."""
    from .modules.operations import JOBS
    if job not in JOBS:
        raise ValueError(f"Bilinmeyen iş: {job}")
    if status not in STATUSES:
        raise ValueError(f"Geçersiz durum: {status}")
    finished = utcnow()
    run_id = db.execute("INSERT INTO tdr_job_runs (job, started_at, finished_at, status, summary, error) "
                        "VALUES (?,?,?,?,?,?)",
                        (job, started_at or finished, finished, status, (summary or "")[:2000] or None,
                         (error or "")[:2000] or None)).lastrowid
    if status == "failed":
        from .modules.operations import admins
        from .notify import enqueue
        enqueue(db, "job.failed", f"Zamanlanmış iş hata verdi: {JOBS[job][0]}",
                f"{JOBS[job][0]} ({job}) {str(finished)[:16]} UTC çalışmasında hata verdi.\n\n{(error or summary or '')[:1500]}",
                users=admins(db), link="#/jobs", object_type="job_runs", object_id=run_id,
                dedupe=f"job.failed:{job}:{str(finished)[:13]}")
    return run_id


def run(app, job, fn):
    """fn(db) -> özet metni. Hata kaydı ayrı bağlantıda yazılır (işin yarım kalan işlemi geri alınır)."""
    started = utcnow()
    try:
        with app.database.connect() as db:
            try:
                summary, status, error = fn(db), "ok", None
            except Skipped as reason:
                summary, status, error = str(reason), "skipped", None
            except Failed as failure:
                summary, status, error = None, "failed", str(failure)
            record(db, job, status, summary, error, started_at=started)
        print(summary or error, file=sys.stderr if error else sys.stdout)
        return 1 if error else 0
    except Exception as exc:                     # noqa: BLE001 - her hata kayda geçer, sonra komut hatayla biter
        error = f"{type(exc).__name__}: {str(exc)[:500]}"
        try:
            with app.database.connect() as db:
                record(db, job, "failed", error=error, started_at=started)
        except Exception as inner:               # noqa: BLE001 - kayıt da yazılamıyorsa en azından çıktıya
            print(f"İş kaydı yazılamadı: {type(inner).__name__}", file=sys.stderr)
        print(f"{job} hata verdi: {error}", file=sys.stderr)
        return 1


def _iso(value):
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return (stamp if stamp.tzinfo else stamp.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).isoformat()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    usage = 'Kullanım: python -m tedarik.jobs note İŞ ok|failed|skipped "özet" [--started ISO] | status'
    if not argv or argv[0] not in ("note", "status"):
        raise SystemExit(usage)
    from .config import Config
    from .http import build
    app = build(Config())
    try:
        with app.database.connect() as db:
            if argv[0] == "status":
                from .modules.operations import status
                bad = 0
                for s in status(db):
                    bad += s["state"] in ("failed", "late", "never")
                    print(f"{s['job']:<16} {s['state']:<8} {str(s['last_finished_at'] or '—')[:19]}  {s['last_error'] or s['last_summary'] or ''}")
                return 1 if bad else 0
            if len(argv) < 4 or argv[2] not in STATUSES:
                raise SystemExit(usage)
            started = None
            if argv[4:6] and argv[4] == "--started":
                started = _iso(argv[5])
            text = argv[3]
            record(db, argv[1], argv[2], summary=text if argv[2] != "failed" else None,
                   error=text if argv[2] == "failed" else None, started_at=started)
    except ValueError as error:
        raise SystemExit(str(error)) from None
    finally:
        app.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
