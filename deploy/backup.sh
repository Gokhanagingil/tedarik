#!/bin/sh
# PostgreSQL yedeği (pg_dump, özel biçim) /opt/tedarik/backups altına; 14 günden eski yerel yedekler silinir.
#   sh deploy/backup.sh [etiket]
# Geri yükleme (yeni ve boş bir veritabanına): docs/DAGITIM.md, "Geri yükleme".
#
# Şifreli sunucu dışı kopya (K-049, analiz PLT-AN-47) şu dosyalar varsa her yedekten sonra alınır:
#   secrets/backup_recipient.pem   kurumun yedek sertifikası (yalnızca açık anahtar; özel anahtar sunucuda durmaz)
#   secrets/backup_offsite         hedef, tek satır: kullanici@yedek.sunucu:/klasor
#   secrets/backup_ssh_key         hedefe bağlanan SSH anahtarı; secrets/backup_known_hosts hedefin sunucu kimliği
# Paket (CMS, AES-256) veritabanı dökümünü, özetini ve uygulamanın sır anahtarını (app_secret_key) içerir; yalnızca
# kurumun özel anahtarıyla açılır. Her çalışma uygulamadaki iş kaydına yazılır (Yönetim → Zamanlanmış İşler).
# Çıkış kodu yerel yedeğin sonucudur; sunucu dışı kopyanın hatası kurulumu durdurmaz, iş kaydında ve bildirimde görünür.
set -eu
BASE=${TEDARIK_BASE:-/opt/tedarik}
SRC=$(cd "$(dirname "$0")/.." && pwd)
SECRETS="$BASE/secrets"
umask 077
mkdir -p "$BASE/backups"
started=$(date -u +%Y-%m-%dT%H:%M:%SZ)

note() {   # iş kaydı; uygulama çalışmıyorsa (ör. kurulum öncesi) yedek yine alınır, kayıt atlanır
  docker exec tedarik-app-1 python -m tedarik.jobs note "$1" "$2" "$3" --started "$started" >/dev/null 2>&1 || true
}
fail() { note backup failed "$1"; echo "$1" >&2; exit 1; }
offsite_failed() { note backup.offsite failed "$1"; echo "Sunucu dışı kopya: $1" >&2; exit 0; }

name="$BASE/backups/tedarik-$(date -u +%Y%m%dT%H%M%SZ)${1:+-$1}.dump"
if ! TEDARIK_SECRETS="$SECRETS" docker compose -p tedarik -f "$SRC/deploy/compose.yaml" exec -T db \
    pg_dump -U tedarik -d tedarik -Fc --no-owner > "$name.part"; then
  rm -f "$name.part"; fail "pg_dump başarısız"
fi
[ -s "$name.part" ] || { rm -f "$name.part"; fail "Yedek boş; iptal"; }
mv "$name.part" "$name"
sha256sum "$name" > "$name.sha256"
find "$BASE/backups" -name 'tedarik-*.dump*' -mtime +14 -delete
size=$(du -h "$name" | cut -f1)
note backup ok "Yedek alındı: $(basename "$name") ($size)"
echo "$name"

# ---- şifreli sunucu dışı kopya
cert="$SECRETS/backup_recipient.pem"
if [ ! -s "$cert" ] || [ ! -s "$SECRETS/backup_offsite" ]; then
  note backup.offsite skipped "Sunucu dışı kopya yapılandırılmamış (secrets/backup_recipient.pem ve secrets/backup_offsite)"
  exit 0
fi
target=$(head -n 1 "$SECRETS/backup_offsite" | tr -d '\r')
case "$target" in
  *[!A-Za-z0-9@._:/-]*|"") offsite_failed "Hedef biçimi geçersiz (kullanici@sunucu:/klasor)";;
  [A-Za-z0-9]*@*:/*) ;;
  *) offsite_failed "Hedef biçimi geçersiz (kullanici@sunucu:/klasor)";;
esac
pkg="$name.tar.p7m"
keyfile=""
[ -s "$SECRETS/app_secret_key" ] && keyfile="app_secret_key"
if ! tar -cf - -C "$BASE/backups" "$(basename "$name")" "$(basename "$name").sha256" ${keyfile:+-C "$SECRETS" "$keyfile"} \
    | openssl cms -encrypt -binary -aes256 -stream -outform DER -out "$pkg" "$cert" 2>/dev/null; then
  rm -f "$pkg"; offsite_failed "Şifreleme başarısız (sertifikayı denetleyin)"
fi
sha256sum "$pkg" > "$pkg.sha256"
if scp -q -B -i "$SECRETS/backup_ssh_key" -o StrictHostKeyChecking=yes -o UserKnownHostsFile="$SECRETS/backup_known_hosts" \
    -o ConnectTimeout=20 "$pkg" "$pkg.sha256" "$target/" 2>/dev/null; then
  note backup.offsite ok "Şifreli kopya gönderildi: $(basename "$pkg") ($(du -h "$pkg" | cut -f1)) → ${target%%:*}"
  rm -f "$pkg" "$pkg.sha256"
else
  rm -f "$pkg" "$pkg.sha256"
  offsite_failed "Şifreli kopya hedefe gönderilemedi (${target%%:*}); bağlantı, anahtar veya sunucu kimliğini denetleyin"
fi
