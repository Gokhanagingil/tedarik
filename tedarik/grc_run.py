"""İç otomatik kontrolleri çalıştırır (günlük zamanlanmış görev): python -m tedarik.grc_run

Her aktif ve iç kuralı olan kontrol bir kez çalışır; sonuç "system" kaynağıyla, sorgu özeti kanıtıyla kaydedilir.
Çalışma `tdr_job_runs` tablosuna "grc.run" olarak yazılır (K-049); hata Yöneticilere bildirilir. Ayın ilk çalışmasında
uyum göstergelerinin aylık görüntüsü alınır (KNT-AN-43, K-067).
"""
import sys

from .auth import Principal
from .config import Config

SYSTEM = Principal("system", "ADMIN", "system", "Zamanlanmış görev")


def main():
    from . import jobs
    from .http import build
    from .modules import grc
    app = build(Config())

    def work(db):
        if not app.enabled("grc"):
            raise jobs.Skipped("Uyum (grc) modülü kapalı")
        results = grc.run_all(db, app, SYSTEM)
        failed = sum(1 for r in results if r["finding_id"])
        note = f"{len(results)} otomatik kontrol çalıştı; {failed} başarısız"
        period = grc.snapshot_compliance(db, SYSTEM)        # KNT-AN-43 (K-067): ayda bir uyum göstergesi görüntüsü
        note += f"; {period} uyum göstergesi görüntüsü alındı" if period else ""
        if app.enabled("insights"):           # günlük sağlık puanı (PLT-AN-43): kontroller çalıştıktan sonra
            from .modules.insights import snapshot_health
            score = snapshot_health(db, app, SYSTEM)
            note += f"; sağlık puanı {score}" if score is not None else ""
        return note
    try:
        return jobs.run(app, "grc.run", work)
    finally:
        app.close()


if __name__ == "__main__":
    sys.exit(main())
