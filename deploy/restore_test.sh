#!/bin/sh
# Geri yükleme denemesi (K-049, analiz PLT-AN-47): en son yerel yedek, ağa bağlı olmayan geçici bir PostgreSQL
# konteynerine yüklenir; tablo ve kayıt sayıları okunur, konteyner ve verisi silinir. Sonuç uygulamadaki iş kaydına
# "restore.test" olarak yazılır (Yönetim → Zamanlanmış İşler). Canlı veritabanına ve diğer konteynerlere dokunulmaz.
#   sh deploy/restore_test.sh [yedek.dump]
set -eu
BASE=${TEDARIK_BASE:-/opt/tedarik}
SRC=$(cd "$(dirname "$0")/.." && pwd)
started=$(date -u +%Y-%m-%dT%H:%M:%SZ)
begin=$(date +%s)
NAME="tedarik-restoretest-$$"

note() {
  docker exec tedarik-app-1 python -m tedarik.jobs note restore.test "$1" "$2" --started "$started" >/dev/null 2>&1 || true
}
cleanup() { docker rm -fv "$NAME" >/dev/null 2>&1 || true; }
fail() { cleanup; note failed "$1"; echo "$1" >&2; exit 1; }
trap cleanup EXIT

dump=${1:-$(ls -1t "$BASE"/backups/tedarik-*.dump 2>/dev/null | head -n 1 || true)}
[ -n "$dump" ] && [ -s "$dump" ] || fail "Geri yüklenecek yedek bulunamadı ($BASE/backups)"
[ -s "$dump.sha256" ] && sha256sum -c "$dump.sha256" >/dev/null 2>&1 || fail "Yedeğin SHA-256 özeti tutmuyor: $(basename "$dump")"
image=$(sed -n 's/^ *image: *\(postgres:[^ ]*\) *$/\1/p' "$SRC/deploy/compose.yaml" | head -n 1)
[ -n "$image" ] || fail "PostgreSQL imajı compose.yaml içinde bulunamadı"

# ağsız, yalnızca bu denemeye ait konteyner (compose etiketi: yalıtım karşılaştırmasında "bu proje" sayılır)
docker run -d --name "$NAME" --network none --label com.docker.compose.project=tedarik \
  -e POSTGRES_HOST_AUTH_METHOD=trust -e POSTGRES_DB=geri "$image" >/dev/null || fail "Geçici PostgreSQL başlatılamadı"
ready=""
for i in $(seq 1 90); do
  if docker logs "$NAME" 2>&1 | grep -q "PostgreSQL init process complete" && \
     docker exec "$NAME" pg_isready -U postgres -d geri >/dev/null 2>&1; then ready=1; break; fi
  sleep 1
done
[ -n "$ready" ] || fail "Geçici PostgreSQL 90 saniyede hazır olmadı"

errors=$(docker exec -i "$NAME" pg_restore -U postgres -d geri --no-owner --no-privileges < "$dump" 2>&1 >/dev/null | tail -n 3 || true)
q() { docker exec "$NAME" psql -U postgres -d geri -At -c "$1" 2>/dev/null; }
tables=$(q "SELECT count(*) FROM information_schema.tables WHERE table_schema='public'" || echo 0)
[ "${tables:-0}" -gt 0 ] 2>/dev/null || fail "Geri yükleme başarısız: tablo yok. ${errors}"
counts=$(q "SELECT (SELECT count(*) FROM tdr_audit_log) || ' iz kaydı, ' || (SELECT count(*) FROM tdr_suppliers) || ' firma, ' || (SELECT count(*) FROM users) || ' kullanıcı'" || true)
[ -n "$counts" ] || fail "Geri yüklenen veritabanında temel tablolar okunamadı. ${errors}"
[ -z "$errors" ] || fail "pg_restore hata bildirdi: $errors"
secs=$(( $(date +%s) - begin ))
note ok "$(basename "$dump") ($(du -h "$dump" | cut -f1)) geri yüklendi: $tables tablo; $counts; ${secs} sn"
echo "Geri yükleme denemesi başarılı: $(basename "$dump"), $tables tablo; $counts"
