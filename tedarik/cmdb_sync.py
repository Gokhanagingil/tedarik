"""CMDB senkronu (günlük zamanlanmış görev): python -m tedarik.cmdb_sync [--full]

ServiceNow (Table API veya MCP sunucusu, K-021) yapılandırılmışsa artımlı (veya tam) senkron yapar; ardından CI risk kurallarını değerlendirir.
Son başarılı tam senkron `cmdb.full_sync_days` (7) günden eskiyse gece görevi kendiliğinden tam senkron yapar (K-057).
Yapılandırılmamışsa yalnızca kuralları değerlendirir (MCP ile itilen veya elle girilen CI'lar için).
Çalışma `tdr_job_runs` tablosuna "cmdb.sync" olarak yazılır (K-049); senkron hatası iş hatasıdır.
"""
import sys

from .auth import Principal
from .config import Config

SYSTEM = Principal("system", "ADMIN", "system", "Zamanlanmış görev")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    from . import jobs
    from .http import build
    from .modules import cmdb
    app = build(Config())

    def work(db):
        if not app.enabled("cmdb"):
            raise jobs.Skipped("CMDB modülü kapalı")
        lines = []
        channel = cmdb.default_channel(cmdb.effective(db, app))       # Table API önceliklidir; yoksa ServiceNow MCP sunucusu
        if channel:
            full = "--full" in argv or cmdb.full_sync_due(db, channel)   # K-057: haftalık tam senkron (cmdb.full_sync_days)
            result = cmdb.sync_servicenow(db, app, SYSTEM, full=full, channel=channel)
            lines.append(f"Senkron ({channel}) {result['status']} ({result['mode']}): {result['created']} yeni, "
                         f"{result['updated']} güncellenen, {result['stale']} eski; açık maruziyet {result['rules']['open']}")
            if result["status"] == "failed":
                raise jobs.Failed(lines[0])
        else:
            result = cmdb.evaluate_rules(db, SYSTEM)
            lines.append(f"ServiceNow yapılandırılmadı; kurallar değerlendirildi: açık maruziyet {result['open']}")
        if channel == "servicenow" and app.enabled("grc"):        # K-027: DÖF ↔ ServiceNow görev durumu (isteğe bağlı)
            from .modules.access_reviews import pull_status
            try:
                lines.append(f"ServiceNow görev durumu güncellendi: {pull_status(db, app)} faaliyet")
            except Exception as exc:                               # noqa: BLE001 - senkronun geri kalanı etkilenmez
                lines.append(f"ServiceNow görev durumu alınamadı: {type(exc).__name__}")
        return "\n".join(lines)
    try:
        return jobs.run(app, "cmdb.sync", work)
    finally:
        app.close()


if __name__ == "__main__":
    sys.exit(main())
