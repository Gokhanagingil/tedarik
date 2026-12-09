#!/bin/sh
# GRC Platformu sunucu kurulumu ve güncellemesi. Sunucuda root (veya sudo) ile, kaynak klasörünün kökünden:
#   sh deploy/deploy.sh
# Kurum ayarları (alan adı, kurum sertifikası, kurumsal ters vekil, çıkış vekili, modüller) /opt/tedarik/settings.env
# ve /opt/tedarik/secrets içindedir; compose dosyası elle değiştirilmez (docs/DAGITIM.md, K-063).
# Yalıtım kuralları: yalnızca "tedarik" compose projesine dokunulur; başka konteyner, ağ, volume veya ters vekil
# ayarı değiştirilmez; sunucu genelinde prune veya "down -v" yapılmaz. Başlamadan önce ve sonra diğer
# konteynerlerin kimliği ve başlama zamanı karşılaştırılır; fark varsa betik hata verir.
set -eu
BASE=${TEDARIK_BASE:-/opt/tedarik}
PROJECT=tedarik
PORT=${TEDARIK_PORT:-18090}
SRC=$(cd "$(dirname "$0")/.." && pwd)
COMPOSE="docker compose -p $PROJECT -f $SRC/deploy/compose.yaml"
export TEDARIK_SECRETS="$BASE/secrets" TEDARIK_PORT="$PORT" TEDARIK_RELEASE="${TEDARIK_RELEASE:-$(date -u +%Y%m%d%H%M%S)}"
# Docker yoksa: yalnızca açıkça istendiğinde (TEDARIK_INSTALL_DOCKER=1) Ubuntu paketlerinden kurulur.
if ! command -v docker >/dev/null 2>&1 || ! docker compose version >/dev/null 2>&1; then
  if [ "${TEDARIK_INSTALL_DOCKER:-0}" = 1 ] && command -v apt-get >/dev/null 2>&1; then
    echo "Docker kuruluyor (Ubuntu paketleri: docker.io, docker-compose-v2, docker-buildx)"
    apt-get update -q
    DEBIAN_FRONTEND=noninteractive apt-get install -y -q docker.io docker-compose-v2 docker-buildx
    systemctl enable --now docker
  else
    echo "Docker Engine ve Compose v2 kurulu değil. Kurmak için TEDARIK_INSTALL_DOCKER=1 verin." >&2
    exit 1
  fi
fi
docker compose version

umask 077
mkdir -p "$BASE/secrets" "$BASE/backups"
# Kurum sertifikası yuvaları (K-063): boş dosya "Let's Encrypt kullan" demektir. compose her komutta dosyaları arar.
for slot in tls_cert.pem tls_key.pem; do [ -e "$BASE/secrets/$slot" ] || : > "$BASE/secrets/$slot"; done

valid_domain() { case "$1" in *[!a-z0-9.,-]*|,*|*,|*,,*|"") return 1;; esac; }
# Kalıcı kurulum ayarları sunucuda tutulur; sonraki kurulumlar aynı ayarla çalışır. Kurulum girdisiyle gelen alan adı
# yalnızca TEDARIK_DOMAIN satırını değiştirir; elle yazılan diğer ayarlar (K-063) korunur.
SETTINGS="$BASE/settings.env"
if [ -n "${TEDARIK_DOMAIN:-}" ]; then
  valid_domain "$TEDARIK_DOMAIN" || { echo "Geçersiz alan adı: $TEDARIK_DOMAIN" >&2; exit 1; }
  { grep -v '^TEDARIK_DOMAIN=' "$SETTINGS" 2>/dev/null || true; printf 'TEDARIK_DOMAIN=%s\n' "$TEDARIK_DOMAIN"; } > "$SETTINGS.new"
  mv "$SETTINGS.new" "$SETTINGS"
fi
if [ -f "$SETTINGS" ]; then
  set -a; . "$SETTINGS"; set +a
fi
PORT=${TEDARIK_PORT:-$PORT}
BIND=${TEDARIK_BIND:-127.0.0.1}
case "$PORT" in *[!0-9]*|"") echo "TEDARIK_PORT bir port numarası olmalı: $PORT" >&2; exit 1;; esac
printf '%s' "$BIND" | grep -Eq '^([0-9]{1,3}\.){3}[0-9]{1,3}$' || { echo "TEDARIK_BIND bir IPv4 adresi olmalı: $BIND" >&2; exit 1; }
export TEDARIK_PORT="$PORT" TEDARIK_BIND="$BIND" TEDARIK_CADDYFILE=Caddyfile
if [ -n "${TEDARIK_DOMAIN:-}" ]; then
  # Birden çok adres virgülle verilebilir (ör. kurum alan adı ve eski adres); ilki ana adrestir (bildirim bağlantıları,
  # Entra dönüşü). Her adres için sertifika ayrı alınır.
  valid_domain "$TEDARIK_DOMAIN" || { echo "Geçersiz alan adı: $TEDARIK_DOMAIN" >&2; exit 1; }
  TEDARIK_PRIMARY_DOMAIN=${TEDARIK_DOMAIN%%,*}
  TEDARIK_SITES=$(printf '%s' "$TEDARIK_DOMAIN" | sed 's/,/, /g')
  export TEDARIK_SITES
  export COMPOSE_PROFILES=tls TEDARIK_COOKIE_SECURE=1 TEDARIK_TRUST_PROXY=1
  # Kurum sertifikası (K-063): iki dosya da doluysa Caddy onları kullanır ve ACME'ye çıkmaz.
  if [ -s "$BASE/secrets/tls_cert.pem" ] && [ -s "$BASE/secrets/tls_key.pem" ]; then
    export TEDARIK_CADDYFILE=Caddyfile.cert
    if command -v openssl >/dev/null 2>&1 && ! openssl x509 -checkend 1209600 -noout -in "$BASE/secrets/tls_cert.pem" >/dev/null 2>&1; then
      echo "UYARI: kurum sertifikasının süresi 14 gün içinde doluyor veya dolmuş (secrets/tls_cert.pem)" >&2
    fi
    echo "TLS: kurum sertifikası (secrets/tls_cert.pem); Let's Encrypt kullanılmaz"
  elif [ -s "$BASE/secrets/tls_cert.pem" ] || [ -s "$BASE/secrets/tls_key.pem" ]; then
    echo "Kurum sertifikası için secrets/tls_cert.pem ve secrets/tls_key.pem birlikte gerekli" >&2
    exit 1
  fi
  if command -v ss >/dev/null 2>&1 && ss -ltn "sport = :443" | grep -q LISTEN && \
     ! docker ps --filter label=com.docker.compose.project=$PROJECT --format '{{.Ports}}' 2>/dev/null | grep -q ':443->'; then
    echo "443. port başka bir uygulama tarafından kullanılıyor; TLS ters vekili başlatılamaz" >&2
    exit 1
  fi
fi
if [ -n "${TEDARIK_DOMAIN:-}" ]; then
  export TEDARIK_PUBLIC_URL="https://$TEDARIK_PRIMARY_DOMAIN"
elif [ -n "${TEDARIK_PUBLIC_URL:-}" ]; then
  # Kurumsal ters vekil (K-063): TLS'yi kurumun vekili sonlandırır, Caddy başlatılmaz. Vekil Host başlığını korur ve
  # X-Forwarded-For ekler; uygulama Secure çerezle çalışır.
  case "$TEDARIK_PUBLIC_URL" in https://?*) ;; *) echo "TEDARIK_PUBLIC_URL https:// ile başlamalı" >&2; exit 1;; esac
  export TEDARIK_PUBLIC_URL="${TEDARIK_PUBLIC_URL%/}" TEDARIK_COOKIE_SECURE=1 TEDARIK_TRUST_PROXY="${TEDARIK_TRUST_PROXY:-1}"
fi
if [ "$BIND" != 127.0.0.1 ]; then
  if [ -n "${TEDARIK_DOMAIN:-}" ] || [ -z "${TEDARIK_PUBLIC_URL:-}" ]; then
    echo "TEDARIK_BIND yalnızca kurumsal ters vekille (TEDARIK_PUBLIC_URL, TEDARIK_DOMAIN boş) kullanılır" >&2
    exit 1
  fi
  echo "UYARI: uygulama portu $BIND:$PORT üzerinde düz HTTP ile açılıyor; sunucu güvenlik duvarında bu porta yalnızca kurum ters vekilinin adresinden izin verin" >&2
fi
# Kurum çıkış vekili (K-063): Entra, ServiceNow ve Teams istekleri için. db ve localhost her zaman muaf.
if [ -n "${TEDARIK_OUTBOUND_PROXY:-}" ]; then
  case "$TEDARIK_OUTBOUND_PROXY" in http://?*|https://?*) ;; *) echo "TEDARIK_OUTBOUND_PROXY http:// veya https:// ile başlamalı" >&2; exit 1;; esac
fi
export TEDARIK_NO_PROXY_ALL="db,localhost,127.0.0.1${TEDARIK_NO_PROXY:+,$TEDARIK_NO_PROXY}"
# ServiceNow CMDB bağlantısı (isteğe bağlı, K-019): adres ve kullanıcı ayar dosyasında, parola sır dosyasında.
# Parola Git'e ve CI günlüğüne girmez; yönetici sunucuda $BASE/secrets/sn_password dosyasına yazar.
SN_SETTINGS="$BASE/servicenow.env"
if [ -n "${TEDARIK_SN_INSTANCE:-}" ]; then
  case "$TEDARIK_SN_INSTANCE" in https://*) ;; *) echo "TEDARIK_SN_INSTANCE https:// ile başlamalı" >&2; exit 1;; esac
  printf 'TEDARIK_SN_INSTANCE=%s\nTEDARIK_SN_USER=%s\n' "$TEDARIK_SN_INSTANCE" "${TEDARIK_SN_USER:-}" > "$SN_SETTINGS"
fi
if [ -f "$SN_SETTINGS" ]; then
  . "$SN_SETTINGS"
  export TEDARIK_SN_INSTANCE TEDARIK_SN_USER
  # ServiceNow MCP sunucusu (K-021): TEDARIK_SN_MCP_URL ve OAuth için TEDARIK_SN_MCP_TOKEN_URL, TEDARIK_SN_MCP_CLIENT_ID
  # (aynı dosyada); belirteç $BASE/secrets/sn_mcp_token, OAuth istemci sırrı $BASE/secrets/sn_mcp_client_secret dosyasında.
  if [ -n "${TEDARIK_SN_MCP_URL:-}" ]; then
    case "$TEDARIK_SN_MCP_URL" in https://*) ;; *) echo "TEDARIK_SN_MCP_URL https:// ile başlamalı" >&2; exit 1;; esac
    export TEDARIK_SN_MCP_URL
    if [ -n "${TEDARIK_SN_MCP_TOKEN_URL:-}" ]; then
      export TEDARIK_SN_MCP_TOKEN_URL TEDARIK_SN_MCP_CLIENT_ID TEDARIK_SN_MCP_CLIENT_SECRET_FILE=/run/secrets/sn_mcp_client_secret
    else
      export TEDARIK_SN_MCP_TOKEN_FILE=/run/secrets/sn_mcp_token
    fi
  fi
fi
# Kurumsal giriş (Entra ID + MFA, docs/KIMLIK.md): $BASE/entra.env varsa uygulama entra modunda çalışır.
# Dosyada yalnızca gizli olmayan ayarlar durur (TEDARIK_ENTRA_TENANT_ID, TEDARIK_ENTRA_CLIENT_ID,
# TEDARIK_ENTRA_AUTH_CONTEXT); istemci sırrı yalnızca $BASE/secrets/entra_client_secret dosyasındadır.
ENTRA_SETTINGS="$BASE/entra.env"
if [ -f "$ENTRA_SETTINGS" ]; then
  . "$ENTRA_SETTINGS"
  [ -n "${TEDARIK_PUBLIC_URL:-}" ] || { echo "Entra girişi için HTTPS adres gerekli (TEDARIK_DOMAIN veya TEDARIK_PUBLIC_URL)" >&2; exit 1; }
  [ -s "$BASE/secrets/entra_client_secret" ] || { echo "Entra istemci sırrı yok: $BASE/secrets/entra_client_secret" >&2; exit 1; }
  TEDARIK_ENTRA_REDIRECT_URI="${TEDARIK_ENTRA_REDIRECT_URI:-$TEDARIK_PUBLIC_URL/auth/entra/callback}"
  export TEDARIK_AUTH_MODE=entra TEDARIK_ENTRA_TENANT_ID TEDARIK_ENTRA_CLIENT_ID TEDARIK_ENTRA_AUTH_CONTEXT \
    TEDARIK_ENTRA_REDIRECT_URI TEDARIK_ENTRA_CLIENT_SECRET_FILE=/run/secrets/entra_client_secret
fi
# Giriş modu (K-024): kurulum girdisiyle (TEDARIK_AUTH_MODE_SET=local|entra) seçilir ve sunucuda saklanır.
# entra.env yoksa Entra ayarları uygulamada Yönetim → Entegrasyonlar'da tanımlanır; tanım eksikse uygulama açılmaz
# ve kurulum sağlık denetiminde durur (yerel moda dönmek için auth_mode=local ile yeniden kurun).
AUTH_SETTINGS="$BASE/auth.env"
case "${TEDARIK_AUTH_MODE_SET:-keep}" in
  local|entra) printf 'TEDARIK_AUTH_MODE=%s\n' "$TEDARIK_AUTH_MODE_SET" > "$AUTH_SETTINGS" ;;
  keep|"") ;;
  *) echo "Geçersiz giriş modu: $TEDARIK_AUTH_MODE_SET (local | entra)" >&2; exit 1 ;;
esac
if [ ! -f "$ENTRA_SETTINGS" ] && [ -f "$AUTH_SETTINGS" ]; then
  . "$AUTH_SETTINGS"
  if [ "${TEDARIK_AUTH_MODE:-local}" = entra ]; then
    [ -n "${TEDARIK_PUBLIC_URL:-}" ] || { echo "Entra girişi için HTTPS adres gerekli (TEDARIK_DOMAIN veya TEDARIK_PUBLIC_URL)" >&2; exit 1; }
    export TEDARIK_AUTH_MODE=entra
  fi
fi
chmod 0700 "$BASE" "$BASE/secrets" "$BASE/backups"

others() {   # bu projeye ait olmayan konteynerler: kimlik, ad, başlama zamanı
  docker ps -aq | while read -r id; do
    docker inspect --format '{{.Id}} {{.Name}} {{.State.StartedAt}} {{index .Config.Labels "com.docker.compose.project"}}' "$id"
  done | awk -v p="$PROJECT" '$4 != p {print $1, $2, $3}' | sort
}
others > "$BASE/.others-before"

# Port denetimi: $PORT başka bir süreçte ise dur (bu projenin kendi konteyneri hariç).
if command -v ss >/dev/null 2>&1 && ss -ltn "sport = :$PORT" | grep -q LISTEN; then
  if ! $COMPOSE ps --format '{{.Ports}}' 2>/dev/null | grep -q ":$PORT->"; then
    echo "$PORT. port başka bir uygulama tarafından kullanılıyor; TEDARIK_PORT ile başka port seçin" >&2
    exit 1
  fi
fi

# Sırlar yalnızca bir kez üretilir ve sunucuda kalır (Git'e, CI günlüğüne girmez).
secret() { [ -s "$BASE/secrets/$1" ] || head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n' > "$BASE/secrets/$1"; }
secret db_password
secret mcp_api_key
# Arayüzden girilen entegrasyon sırlarının şifreleme anahtarı (K-024, Fernet: 32 bayt, URL güvenli base64)
[ -s "$BASE/secrets/app_secret_key" ] || head -c 32 /dev/urandom | base64 | tr '+/' '-_' | tr -d '\n' > "$BASE/secrets/app_secret_key"
printf 'postgresql://tedarik:%s@db:5432/tedarik' "$(cat "$BASE/secrets/db_password")" > "$BASE/secrets/database_url"
chown 70:70 "$BASE/secrets/db_password"                     # postgres (alpine) kullanıcısı
for optional in sn_password sn_mcp_token sn_mcp_client_secret entra_client_secret; do   # boş: yapılandırılmadı
  [ -e "$BASE/secrets/$optional" ] || : > "$BASE/secrets/$optional"
done
chown 10001:10001 "$BASE/secrets/database_url" "$BASE/secrets/mcp_api_key" "$BASE/secrets/app_secret_key" "$BASE/secrets/sn_password" \
  "$BASE/secrets/sn_mcp_token" "$BASE/secrets/sn_mcp_client_secret" "$BASE/secrets/entra_client_secret"
chown 0:0 "$BASE/secrets/tls_cert.pem" "$BASE/secrets/tls_key.pem"   # Caddy (root, yetkisiz) okur
chmod 0400 "$BASE/secrets/"*

# Güncellemeden önce veritabanı yedeği (veritabanı çalışıyorsa).
if $COMPOSE ps --status running --services 2>/dev/null | grep -qx db; then
  sh "$SRC/deploy/backup.sh" pre-deploy
fi

# Alan adı yoksa bu projenin önceki kurulumdan kalan TLS vekili kaldırılır (ör. kurumsal ters vekile geçiş, K-063);
# sertifika volume'u korunur.
if [ -z "${TEDARIK_DOMAIN:-}" ]; then
  $COMPOSE --profile tls rm -sf proxy >/dev/null 2>&1 || true
fi
[ "${TEDARIK_SKIP_BUILD:-0}" = 1 ] || $COMPOSE build --pull=false app   # 1: hazır imaj (ör. CI'da derlenip taranmış)
$COMPOSE up -d --wait --wait-timeout 120

# İlk yönetici: geçici parola yalnızca root'un okuyabildiği dosyaya yazılır.
# Entra modunda yönetici Entra uygulama rolüyle (KS.TDR.Admin) gelir; yerel hesap açılmaz.
if [ "${TEDARIK_AUTH_MODE:-local}" = local ]; then
  out=$($COMPOSE exec -T app python -m tedarik.bootstrap create "${TEDARIK_ADMIN:-tdradmin}")
  if [ "$out" != "ACCOUNT_ALREADY_EXISTS" ]; then
    printf '%s\n' "$out" > "$BASE/.first-login"
    chmod 0600 "$BASE/.first-login"
    echo "İlk yönetici oluşturuldu; geçici parola: $BASE/.first-login (yalnızca root okur)"
  fi
else
  echo "Kurumsal giriş (Entra ID) ön denetimi:"
  $COMPOSE exec -T app python -m tedarik.entra_check || echo "UYARI: Entra ön denetimi hata verdi; yukarıdaki maddeleri düzeltin" >&2
fi

# Depodaki veri dökümü (K-037, K-078): TEDARIK_LOAD_DUMP=1 ise veri-dokumu/hetzner-demo.json.gz (veya verilen dosya
# yolu) yalnızca iş verisi olmayan kuruluma yüklenir; kurulum doluysa dokunulmaz ve kurulum sürer. Yükleme tek
# işlemdir. Yerel girişte ardından sentetik demo hesapları açılır; geçici parolalar yalnızca root'un okuyabildiği
# dosyaya yazılır. Hata ayrıntısı (Python izi) günlüğe değil root'un okuyabildiği dosyaya gider.
case "${TEDARIK_LOAD_DUMP:-0}" in
  0|false|"") ;;
  *)
    case "$TEDARIK_LOAD_DUMP" in 1|true) DUMP="$SRC/veri-dokumu/hetzner-demo.json.gz" ;; *) DUMP=$TEDARIK_LOAD_DUMP ;; esac
    [ -s "$DUMP" ] || { echo "Veri dökümü bulunamadı: $DUMP" >&2; exit 1; }
    if ! loaded=$(umask 077; $COMPOSE exec -T app python -m tedarik.dataio import --if-empty - < "$DUMP" 2>"$BASE/.data-import.err"); then
      echo "Veri dökümü yüklenemedi; işlem geri alındı. Ayrıntı: $BASE/.data-import.err (yalnızca root okur)" >&2
      exit 1
    fi
    rm -f "$BASE/.data-import.err"
    case "$loaded" in
      DATA_PRESENT*) echo "Kurulumda iş verisi var; veri dökümü yüklenmedi (yalnızca boş kuruluma yüklenir)" ;;
      *) echo "Veri dökümü yüklendi: ${loaded#Yüklendi: }"
         if [ "${TEDARIK_AUTH_MODE:-local}" = local ]; then
           if ! accounts=$(umask 077; $COMPOSE exec -T app python -m tedarik.demo accounts 2>"$BASE/.demo-accounts.err"); then
             echo "Demo hesapları açılamadı; veri yüklü. Ayrıntı: $BASE/.demo-accounts.err (yalnızca root okur)" >&2
             exit 1
           fi
           rm -f "$BASE/.demo-accounts.err"
           if [ "$accounts" != DEMO_ACCOUNTS_EXIST ] && [ -n "$accounts" ]; then
             (umask 077; printf '%s\n' "$accounts" >> "$BASE/.demo-users")
             echo "Demo hesapları açıldı; geçici parolalar: $BASE/.demo-users (yalnızca root okur, ilk girişte değişir)"
           fi
           unset accounts
         else
           echo "Kurumsal girişte demo hesabı açılmaz; kişiler Entra ID'den gelir"
         fi ;;
    esac
    unset loaded DUMP ;;
esac

# Standart kütüphanesi (K-023): tam metinli paketler her kurulumda kurulur veya güncellenir; kurumun
# uygulanabilirlik kararları, kapsam seçimi ve eşlemeleri korunur.
$COMPOSE exec -T app python -m tedarik.standards_cli install || echo "UYARI: standart kütüphanesi kurulamadı" >&2

# Demo verisi (yalnızca istenirse ve veritabanında demo dışı tedarikçi yoksa). Demo kullanıcıların geçici
# parolaları yalnızca root'un okuyabildiği dosyaya yazılır; CI günlüğüne basılmaz. Yükleme tek işlemdir: hata olursa
# hiçbir şey yazılmaz; hata ayrıntısı (Python izi) da günlüğe değil root'un okuyabildiği dosyaya gider.
if [ "${TEDARIK_SEED_DEMO:-0}" = 1 ] || [ "${TEDARIK_SEED_DEMO:-}" = true ]; then
  if ! demo=$(umask 077; $COMPOSE exec -T app python -m tedarik.demo 2>"$BASE/.demo-seed.err"); then
    echo "Demo verisi yüklenemedi; işlem geri alındı, uygulama yeni sürümle çalışıyor." \
         "Ayrıntı: $BASE/.demo-seed.err (yalnızca root okur)" >&2
    exit 1
  fi
  rm -f "$BASE/.demo-seed.err"
  case "$demo" in
    DEMO_ALREADY_LOADED) echo "Demo verisi zaten yüklü" ;;
    DEMO_SECTIONS_ADDED*)
       first=$(printf '%s\n' "$demo" | head -n 1)
       newusers=$(printf '%s\n' "$demo" | tail -n +2)
       echo "Yüklü demoya yeni bölümler eklendi (${first#DEMO_SECTIONS_ADDED }); var olan kullanıcıların parolaları değişmedi"
       if [ -n "$newusers" ]; then
         (umask 077; printf '%s\n' "$newusers" >> "$BASE/.demo-users")
         echo "Yeni demo kullanıcılarının geçici parolaları $BASE/.demo-users dosyasına eklendi (yalnızca root okur)"
       fi
       unset first newusers ;;
    *) (umask 077; printf '%s\n' "$demo" > "$BASE/.demo-users")
       echo "Demo verisi yüklendi; demo kullanıcıların geçici parolaları: $BASE/.demo-users (yalnızca root okur)" ;;
  esac
fi

# Sağlık denetimi dinlenen adres üzerinden, uygulamanın kendi imajıyla (ek imaj çekilmez; K-063).
PROBE=$BIND
[ "$PROBE" != 0.0.0.0 ] || PROBE=127.0.0.1
status=$(docker run --rm --network host --entrypoint python "tedarik-app:$TEDARIK_RELEASE" -c "import urllib.request,urllib.error
try: urllib.request.urlopen('http://$PROBE:$PORT/api/health', timeout=5); print(200)
except urllib.error.HTTPError as e: print(e.code)" 2>/dev/null || true)
[ "$status" = "401" ] || { echo "Sağlık denetimi beklenmedik sonuç verdi: $status" >&2; exit 1; }

# Günlük yedek (yalnızca bu uygulamaya ait cron dosyası). Kapatmak için TEDARIK_BACKUP_CRON=0.
if [ "${TEDARIK_BACKUP_CRON:-1}" = 1 ] && [ -d /etc/cron.d ] && [ -e "$BASE/current" ]; then
  printf '%s\n' "# GRC Platformu günlük PostgreSQL yedeği (deploy.sh yazar)" \
    "17 2 * * * root TEDARIK_BASE=$BASE sh $BASE/current/deploy/backup.sh daily >/dev/null 2>&1" > /etc/cron.d/tedarik-backup
  chmod 0644 /etc/cron.d/tedarik-backup
  # Geri yükleme denemesi (K-049): ayda bir, en son yedek ağsız geçici konteynere yüklenir; sonuç iş kaydına yazılır.
  printf '%s\n' "# GRC Platformu aylık geri yükleme denemesi (deploy.sh yazar)" \
    "7 3 3 * * root TEDARIK_BASE=$BASE sh $BASE/current/deploy/restore_test.sh >/dev/null 2>&1" > /etc/cron.d/tedarik-restore
  chmod 0644 /etc/cron.d/tedarik-restore
  # Sıra (UTC; TSİ = UTC+3): CMDB 03:53 → otomatik kontroller 04:13 → hatırlatma ve özet 04:41. Özet o sabahın
  # kontrol sonuçlarını ve CI risklerini içerir (analiz PLT-AN-45). Her çalışma iş kaydına yazılır (K-049).
  # Uyum (GRC): portal verisinden iç otomatik kontroller her sabah çalışır (K-015).
  printf '%s\n' "# GRC Platformu iç otomatik kontrolleri (deploy.sh yazar)" \
    "13 4 * * * root docker exec tedarik-app-1 python -m tedarik.grc_run >/dev/null 2>&1" \
    > /etc/cron.d/tedarik-grc
  chmod 0644 /etc/cron.d/tedarik-grc
  # CMDB (K-019): ServiceNow yapılandırıldıysa senkron, değilse yalnızca kural değerlendirmesi; her gece.
  printf '%s\n' "# GRC Platformu CMDB senkronu ve CI risk kuralları (deploy.sh yazar)" \
    "53 3 * * * root docker exec tedarik-app-1 python -m tedarik.cmdb_sync >/dev/null 2>&1" \
    > /etc/cron.d/tedarik-cmdb
  chmod 0644 /etc/cron.d/tedarik-cmdb
  # Bildirimler (K-024): kuyruk 10 dakikada bir gönderilir; günlük iş özeti ve hatırlatmalar her sabah 07:41 (TSİ).
  printf '%s\n' "# GRC Platformu bildirim gönderimi (deploy.sh yazar)" \
    "*/10 * * * * root docker exec tedarik-app-1 python -m tedarik.notify deliver >/dev/null 2>&1" \
    "41 4 * * * root docker exec tedarik-app-1 python -m tedarik.notify digest >/dev/null 2>&1" \
    > /etc/cron.d/tedarik-notify
  chmod 0644 /etc/cron.d/tedarik-notify
fi

# İstenirse kurulumdan hemen sonra geri yükleme denemesi (TEDARIK_RESTORE_TEST=1; sonuç iş kaydında).
if [ "${TEDARIK_RESTORE_TEST:-0}" = 1 ]; then
  TEDARIK_BASE="$BASE" sh "$SRC/deploy/restore_test.sh" || echo "UYARI: geri yükleme denemesi başarısız (Yönetim → Zamanlanmış İşler)" >&2
fi

# Eski sürüm klasörleri (yalnızca bu uygulamanınkiler): son 5 tutulur.
if [ -d "$BASE/releases" ]; then
  ls -1dt "$BASE/releases"/* 2>/dev/null | tail -n +6 | while read -r old; do rm -rf "$old"; done
fi

others > "$BASE/.others-after"
if ! cmp -s "$BASE/.others-before" "$BASE/.others-after"; then
  echo "UYARI: diğer konteynerlerde değişiklik görüldü:" >&2
  diff "$BASE/.others-before" "$BASE/.others-after" >&2 || true
  exit 1
fi
if [ -n "${TEDARIK_DOMAIN:-}" ]; then
  if [ "$TEDARIK_CADDYFILE" = Caddyfile.cert ]; then how="kurum sertifikasıyla"; else how="sertifika ilk açılışta otomatik alınır"; fi
  echo "GRC Platformu çalışıyor: $(printf '%s' "$TEDARIK_DOMAIN" | sed 's/^/https:\/\//; s/,/ ve https:\/\//g') ($how). Diğer konteynerler değişmedi."
elif [ -n "${TEDARIK_PUBLIC_URL:-}" ]; then
  echo "GRC Platformu çalışıyor: $TEDARIK_PUBLIC_URL (kurum ters vekili → http://$BIND:$PORT). Diğer konteynerler değişmedi."
else
  echo "GRC Platformu çalışıyor: http://127.0.0.1:$PORT (yalnızca sunucu içinden). Diğer konteynerler değişmedi."
fi
