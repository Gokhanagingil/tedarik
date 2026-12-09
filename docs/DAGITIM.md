# Kurulum ve dağıtım

Bu belge GRC Platformu'nun (depo ve kod adı "tedarik") bir Linux sunucusuna kurulmasını, güncellenmesini ve işletilmesini anlatır. İki yol vardır:

- **Kurum sunucusuna elle kurulum** (bölüm 1–9): kaynak `git` ile sunucuya alınır, `deploy/deploy.sh` sunucuda çalıştırılır. Kurum sertifikası, kurumsal ters vekil ve çıkış vekili bu yolla ayarlanır (K-063).
- **GitHub Actions ile kurulum** (bölüm 10): test sunucusu bu yolla kurulur. İş, testleri çalıştırıp kaynağı SSH ile sunucuya kopyalar ve aynı betiği çalıştırır.

Kurulumu ilk kez yapacak teknik ekip için adım adım, kısa yol depo kökündeki [KURULUM.md](../KURULUM.md) belgesindedir; bu belge onun başvuru kaynağıdır.

Her iki yolda da uygulama aynı sunucudaki diğer uygulamalardan yalıtılır (bölüm 9). Kurulum betiği compose dosyasını değiştirmeyi gerektirmez. Kuruma özgü ayarlar `/opt/tedarik/settings.env` ve `/opt/tedarik/secrets/` içinde durur.

## 1. Gereksinimler

| Konu | Gereken |
| --- | --- |
| İşletim sistemi | x86_64 Linux. Ubuntu 22.04/24.04 ile denendi; Docker'ın desteklediği RHEL 9 ve türevleri de uygundur. |
| Kaynak | En az 2 vCPU, 4 GB bellek. Kapsayıcı sınırları: uygulama 512 MB, veritabanı 768 MB, TLS vekili 128 MB. Disk: işletim sistemi dışında 20 GB ve yedekler için ek alan (14 günlük yerel yedek tutulur). |
| Yazılım | Docker Engine 24 veya üstü, Compose v2 (`docker compose version`), buildx, `git`, `openssl` (isteğe bağlı; sertifika süresi denetimi). Ubuntu'da Docker yoksa betik `TEDARIK_INSTALL_DOCKER=1` ile Ubuntu paketlerinden kurar. |
| Yetki | `root` veya `sudo`. Betik yalnızca `/opt/tedarik`, kendi compose projesi ve `/etc/cron.d/tedarik-*` dosyalarına yazar. |
| Saat | NTP ile eşitlenmiş saat. Entra belirteci doğrulaması, oturum süreleri ve yerel moddaki iki adımlı doğrulama kodları (±30 saniye) saate bağlıdır. |
| Ad | Uygulama için kurum DNS'inde bir ad (ör. `grc.kurum.com.tr`). Yalnızca sunucu içinden denemede gerekmez. |

**Kurulum ve güncelleme sırasında dışarı erişim:**

| Hedef | Neden |
| --- | --- |
| GitHub (`github.com`) veya kurumun Git sunucusu | Kaynağı almak |
| Docker Hub: `registry-1.docker.io`, `auth.docker.io`, `production.cloudflare.docker.com` | Taban imajlar: Python 3.12 Alpine, PostgreSQL 16 Alpine, Caddy 2.10. Hepsi özetle (digest) sabittir. |
| PyPI: `pypi.org`, `files.pythonhosted.org` | İmaj derlemesinde Python paketleri. Paketler sürüm ve hash ile sabittir. |

**Çalışırken dışarı erişim** (yalnızca kullanılan bağlantılar için):

| Hedef | Neden |
| --- | --- |
| `login.microsoftonline.com` | Entra ID ile giriş |
| `<kurum>.service-now.com` veya ServiceNow MCP sunucusu | CMDB senkronu |
| Teams web kancası adresi | Teams bildirimleri |
| Kurumun SMTP sunucusu (587 veya 25) | E-posta bildirimleri. SMTP çıkış vekilinden geçmez. |
| `acme-v02.api.letsencrypt.org` | Yalnızca Let's Encrypt kipinde (3.3) |
| Yedek sunucusu (SSH) | Yalnızca şifreli sunucu dışı yedek kopyası tanımlıysa (8.2) |

**Kurum vekili.** Sunucu dışarıya HTTP vekiliyle çıkıyorsa iki ayar gerekir:

- *İmaj çekme ve derleme için Docker'a vekil:* Docker servisi için `/etc/systemd/system/docker.service.d/http-proxy.conf` içinde `Environment="HTTPS_PROXY=http://vekil.kurum:8080" "NO_PROXY=localhost,127.0.0.1"` yazılır, ardından `systemctl daemon-reload && systemctl restart docker` çalıştırılır. Derleme için root'un `~/.docker/config.json` dosyasına `"proxies": {"default": {"httpsProxy": "http://vekil.kurum:8080"}}` eklenir.
- *Uygulamanın kendi istekleri için:* `settings.env` içinde `TEDARIK_OUTBOUND_PROXY` kullanılır (3.5).

## 2. Kaynağı sunucuya alma

Her sürüm `/opt/tedarik/releases/<ad>` altında ayrı bir klasördür. Etkin sürümü `current` bağlantısı gösterir. Betik son 5 sürüm klasörünü tutar.

```bash
sudo mkdir -p -m 700 /opt/tedarik/releases
```

```bash
sudo git clone --depth 1 --branch claude/affectionate-dijkstra-e8jhza https://github.com/Gokhanagingil/tedarik.git /opt/tedarik/releases/$(date +%Y%m%d-%H%M)
```

```bash
sudo ln -sfn "$(ls -1dt /opt/tedarik/releases/* | head -n 1)" /opt/tedarik/current
```

Depo kurum Git sunucusuna (GitLab, Azure DevOps vb.) aktarıldıysa adres oradan verilir. Geliştirme bu daldadır; `main` dalında bu çalışma yoktur.

## 3. Erişim biçimini seçme (`/opt/tedarik/settings.env`)

`settings.env` kurulumun kalıcı ayar dosyasıdır. Sahibi root, izni 0600'dür. Betik her çalışmada bu dosyayı okur. GitHub Actions kurulum işindeki `domain` girdisi dosyada yalnızca `TEDARIK_DOMAIN` satırını değiştirir; diğer satırlar korunur. Dosya şöyle yazılır:

```bash
sudo install -m 600 /dev/null /opt/tedarik/settings.env && sudo nano /opt/tedarik/settings.env
```

### 3.1 Yalnızca sunucu içinden (deneme)

Dosya boş kalır veya hiç açılmaz. Uygulama `http://127.0.0.1:18090` adresinde dinler ve dışarıya hiçbir port açılmaz. Tarayıcıdan erişmek için SSH port yönlendirmesi kullanılır:

```bash
ssh -L 18090:127.0.0.1:18090 <kullanıcı>@<sunucu>
```

Ardından tarayıcıda `http://localhost:18090` açılır. Bu kip yalnızca deneme içindir. TLS'siz bağlantıda parola gönderilmemelidir; uygulamayı TLS'siz olarak ağa açmayın.

### 3.2 Yerleşik TLS vekili ve kurum sertifikası (iç ağdaki sunucu için önerilen)

```
TEDARIK_DOMAIN=grc.kurum.com.tr
```

Bu kipte sertifika ve anahtar şu iki dosyaya yazılır:

- `/opt/tedarik/secrets/tls_cert.pem`: sunucu sertifikası ve ardından ara sertifikalar, PEM biçiminde.
- `/opt/tedarik/secrets/tls_key.pem`: şifresiz özel anahtar, PEM biçiminde.

```bash
sudo install -m 400 grc.kurum.com.tr.fullchain.pem /opt/tedarik/secrets/tls_cert.pem
```

```bash
sudo install -m 400 grc.kurum.com.tr.key /opt/tedarik/secrets/tls_key.pem
```

Bu kipin işleyişi:

- Projeye ait Caddy kapsayıcısı 443'ü açar ve kurum sertifikasını kullanır. Let's Encrypt'e çıkılmaz.
- 443 başka bir uygulamadaysa betik durur. Bu durumda 3.4'teki kurumsal ters vekil kullanılır.
- Sertifikanın süresi 14 gün içinde doluyorsa betik uyarır.
- Sertifika yenilemesi kurumun sorumluluğundadır. Yeni dosyalar yazılır ve betik yeniden çalıştırılır. Yalnızca vekili yenilemek de yeterlidir: `sudo docker compose -p tedarik restart proxy`.

Birden çok ad virgülle verilebilir (ör. `grc.kurum.com.tr,grc-eski.kurum.com.tr`). İlk ad ana adrestir: bildirim bağlantıları ve Entra dönüşü bu adı kullanır. Kurum sertifikası verilen adların hepsini kapsamalıdır.

### 3.3 Yerleşik TLS vekili ve Let's Encrypt (internetten erişilen sunucu)

```
TEDARIK_DOMAIN=grc.kurum.com.tr
```

Bu kipte sertifika dosyaları boş bırakılır. Caddy sertifikayı Let's Encrypt'ten 443 üzerinden alır (TLS-ALPN-01) ve kendisi yeniler. Bunun için ad sunucuya çözümlenmeli ve 443 internetten erişilebilir olmalıdır. 80. porta dokunulmaz. Test sunucusu bu kiptedir (K-014).

### 3.4 Kurumsal ters vekil (F5, nginx, IIS ARR vb.)

```
TEDARIK_PUBLIC_URL=https://grc.kurum.com.tr
TEDARIK_BIND=10.0.0.15
```

Bu kipin işleyişi:

- TLS'yi kurumun vekili sonlandırır. Projenin Caddy kapsayıcısı başlatılmaz; önceki kurulumdan kalmışsa kaldırılır.
- `TEDARIK_BIND` uygulama sunucusunun, vekilin ulaşacağı iç adresidir. Vekil aynı sunucudaysa bu satır yazılmaz; varsayılan `127.0.0.1`'dir.
- Port (`TEDARIK_PORT`, varsayılan 18090) düz HTTP'dir. Sunucu güvenlik duvarında bu porta **yalnızca vekilin adresinden** izin verilir. Betik bunu uyarı olarak yazar.
- Uygulama Secure çerezle çalışır. Giriş hız sınırı vekilin eklediği son `X-Forwarded-For` değerine bakar.

Vekilde dört kural gerekir. Örnek yapılandırma `deploy/nginx-kurum.conf.example` dosyasındadır.

1. `Host` başlığı özgün haliyle iletilir; nginx'te `proxy_set_header Host $http_host`. Köken denetimi ve Entra dönüşü bu başlığa bakar; değişirse kayıt istekleri 403 alır.
2. `X-Forwarded-For` gerçek istemci adresini taşır.
3. İstek gövdesi 20 MB'a kadar kabul edilir (kanıt ve doküman yükleme).
4. Erişim günlüğüne sorgu dizgisi ve çerez yazılmaz.

Ayrıca JSON yanıtlarının sıkıştırılması önerilir (nginx'te `gzip on`). Büyük listeler, örneğin 1.000 SLA ölçümü, sıkıştırmasız yaklaşık 215 KB tutar; sıkıştırınca 10–20 KB'a iner. Yerleşik Caddy vekili sıkıştırmayı kendisi yapar.

Bu kip yerelde nginx ile denendi: aynı kökenden gelen giriş isteği işlendi, başka kökenden gelen 403 aldı. HSTS ve içerik güvenlik politikası başlıkları vekilden geçti.

### 3.5 Diğer ayarlar

| Anahtar | Anlamı | Varsayılan |
| --- | --- | --- |
| `TEDARIK_APP_NAME` | Uygulamanın görünen adı (başlık, giriş sayfası, e-postalar) | `GRC Platformu` |
| `TEDARIK_MODULES` | Etkin modüller, virgülle. Boş bırakılırsa varsayılan liste geçerli olur. `workflow` ve `sourcing` (kaynak bulma) süreç tasarımı onaylanınca açılır; arayüzleri tamamlanmadığı için `local` ve `entra` kimlik modlarında yalnızca `TEDARIK_PREVIEW_MODULES=1` ile açılabilir, aksi halde uygulama başlamaz (K-074). | `core,performance,surveys,risks,documents,grc,cmdb,continuity,transfer,dashboard,insights,datagov` |
| `TEDARIK_PORT` | Uygulamanın sunucudaki portu | `18090` |
| `TEDARIK_OUTBOUND_PROXY` | Uygulamanın dış HTTPS istekleri (Entra, ServiceNow, Teams) için kurum vekili, ör. `http://vekil.kurum:8080` | yok |
| `TEDARIK_NO_PROXY` | Vekilden geçmeyecek ek adresler, virgülle (ör. `.kurum.local`). `db` ve `localhost` her zaman muaftır. | yok |
| `TEDARIK_ADMIN` | İlk kurulumda açılan yerel yöneticinin kullanıcı adı | `tdradmin` |
| `TEDARIK_BACKUP_CRON` | `0`: betik cron dosyalarını yazmaz (yedek ve zamanlanmış işler kurumun zamanlayıcısıyla çalıştırılacaksa) | `1` |

TLS denetimi (SSL inspection) yapan çıkış vekilinde kurum kök sertifikası henüz uygulamaya eklenemiyor. Entra, ServiceNow ve Teams adresleri denetimden muaf tutulmalıdır (K-063).

Giriş biçimi (yerel parola veya Entra ID) ayrıca seçilir; bkz. bölüm 11.

## 4. Kurulumu çalıştırma

```bash
cd /opt/tedarik/current && sudo sh deploy/deploy.sh
```

Docker kurulu değilse ve sunucu Ubuntu ise başa `TEDARIK_INSTALL_DOCKER=1` eklenir. İlk derleme birkaç dakika sürer. Betik sırasıyla şunları yapar:

1. Ayarları okur ve doğrular. Geçersiz alan adı, IPv4 olmayan `TEDARIK_BIND`, `https://` ile başlamayan `TEDARIK_PUBLIC_URL` gibi hatalarda hiçbir şeyi değiştirmeden durur.
2. Port denetimi yapar: port başka bir uygulamadaysa durur.
3. Sırları bir kez üretir: veritabanı parolası, MCP anahtarı, entegrasyon sırlarının şifreleme anahtarı. Bunlar Git'e ve günlüğe girmez.
4. Çalışan bir kurulum varsa güncellemeden önce veritabanı yedeği alır (`backups/*-pre-deploy.dump`).
5. Uygulama imajını derler (`TEDARIK_SKIP_BUILD=1`: hazır imaj, bkz. 7.2).
6. Kapsayıcıları başlatır. Şema değişiklikleri açılışta kilit altında uygulanır.
7. Yerel girişte ilk yöneticiyi açar.
8. `TEDARIK_LOAD_DUMP=1` ise depodaki veri dökümünü yalnızca boş kuruluma yükler ve yerel girişte demo hesaplarını açar (bölüm 5, K-078). Kurulum doluysa dökümü atlar.
9. Standart kütüphanesini kurar veya günceller: NIST SP 800-53, NIST CSF 2.0, KVKK, GDPR. Kurumun eşlemeleri korunur.
10. Sağlık denetimini dinlenen adres üzerinden yapar; anonim istek 401 almalıdır.
11. Cron dosyalarını yazar (bölüm 9).
12. Diğer kapsayıcıların değişmediğini doğrular.

Son satır uygulamanın adresini yazar. Betik yeniden çalıştırılabilir; ikinci çalıştırma güncelleme gibi davranır.

## 5. İlk giriş

Yerel girişte ilk yöneticinin geçici parolası yalnızca root'un okuyabildiği bir dosyadadır:

```bash
sudo cat /opt/tedarik/.first-login
```

İlk girişte parola değiştirilir; ardından dosya silinir (`sudo rm /opt/tedarik/.first-login`). Parolayı sohbete, e-postaya veya bilet sistemine yapıştırmayın. Diğer kullanıcılar Yönetim → Kullanıcılar ekranından açılır; geçici parola yalnızca bir kez gösterilir. Unutulan yönetici parolası:

```bash
sudo docker exec -it tedarik-app-1 python -m tedarik.bootstrap reset <kullanıcı> --force
```

Entra ID ile girişte yerel yönetici açılmaz; yönetici Entra uygulama rolüyle (`KS.TDR.Admin`) gelir (bölüm 11).

**İki adımlı doğrulama (yerel mod, K-073).** Yerel girişte kullanıcılar parolaya ek olarak telefonlarındaki kimlik doğrulama uygulamasının ürettiği kodu (TOTP) kullanabilir. Kurala Yönetim → Politika Parametreleri'ndeki `auth.local_mfa` karar verir: `optional` (varsayılan, kullanıcı isterse açar), `required` (her yerel hesap ilk girişte kurar) veya `off`. **Kurum kararı (K-077 md. 4): yerel hesaplarda iki adımlı doğrulama zorunlu değildir, değer `optional` kalır.** Entra ID bağlantısı kurulunca `TEDARIK_AUTH_MODE=entra` yapılır; bu kipte yerel parola ve TOTP yolları kapanır, MFA Entra'dadır ve bu parametre etkisizdir. İlk kurulumda açılan yerel yönetici hesabı geçişten sonra Kullanıcılar ekranından devre dışı bırakılır. Geçiş tamamlanana kadar erişim gözden geçirmesi ikinci etkeni olmayan yerel hesabı işaretler (K-076). TOTP sırları sır anahtarıyla şifrelenir (bölüm 13): anahtar dosyası (`TEDARIK_SECRET_KEY_FILE`) yoksa iki adımlı doğrulama kurulamaz ve `required` kaydedilmez. Kurulum betiği anahtarı kendisi üretir. Sunucu saati NTP ile eşitlenmiş olmalıdır. Telefonunu kaybeden kullanıcının iki adımlı doğrulamasını başka bir Yönetici Kullanıcılar ekranından gerekçeyle sıfırlar. Tek Yönetici kendi telefonunu kaybettiyse sunucuda:

```bash
sudo docker exec -it tedarik-app-1 python -m tedarik.bootstrap reset-mfa <kullanıcı> --force
```

Komut yalnızca TOTP kaydını siler ve hesabın oturumlarını kapatır; parolaya ve role dokunmaz, denetim izine `MFA_RESET` yazar.

**Demo verisi üretim kurulumuna yüklenmez.** Gösterim, eğitim veya kabul sunucusu için iki yol vardır:

- *Test sunucusunun verisi (K-078).* `settings.env` dosyasına `TEDARIK_LOAD_DUMP=1` yazılır. Kurulum, depodaki `veri-dokumu/hetzner-demo.json.gz` dökümünü yükler. Dökümde test sunucusunun bütün iş verisi, kanıt dosyaları, veri kataloğu ve politika parametreleri vardır. Ardından demo kişilerinin hesapları rolleri ve birimleriyle açılır.
  - Döküm yalnızca iş verisi olmayan kuruluma yüklenir. Kurulum doluysa atlanır, bu yüzden satır dosyada kalabilir.
  - Değer bir dosya yolu da olabilir.
  - Hata ayrıntısı `/opt/tedarik/.data-import.err` dosyasına yazılır (yalnızca root).
- *Demo üreticisi.* `sudo env TEDARIK_SEED_DEMO=1 sh deploy/deploy.sh` güncel demo üreticisini çalıştırır. Kurumlar, tedarikçiler, riskler, denetimler, süreklilik ve veri yönetişimi kayıtları ile demo kullanıcıları gelir.

Her iki yolda da demo kullanıcılarının geçici parolaları `/opt/tedarik/.demo-users` dosyasındadır (yalnızca root) ve ilk girişte değiştirilir. Demo kurulumundan gerçek kullanıma geçiş (veritabanını boşaltma): `KURULUM.md` 7.

## 6. Kurulumdan sonra gözden geçirilecekler

Yönetici ilk girişten sonra şunları kurumun kararlarına göre ayarlar. Parametre değişikliği en az 10 karakterlik gerekçe ister. Listede `policy.dual_control` olan parametreler ikinci bir Yöneticinin onayıyla geçerli olur (K-062).

| Yer | Ayar |
| --- | --- |
| Yönetim → Politika Parametreleri | Yerel modda `auth.local_mfa` (kurum kararı `optional`, K-077; Entra'ya geçişte yerel hesap kapanır; bölüm 5); `session.idle_minutes` (30 dk) ve `session.max_hours` (12 sa) oturum süreleri; `privacy.holidays` resmî tatil listesi (boş gelir; dinî bayramlar her yıl eklenir); KVKK süreleri (`privacy.*`); `policy.dual_control` ikinci onaylı parametreler; `schedule.warning_days`; `platform_access.flag_days`; sağlık kontrolü eşik ve ağırlıkları (`health.*`); CMDB kural eşikleri (`cmdb.rules`) |
| Yönetim → Entegrasyonlar | E-posta (SMTP), Teams, ServiceNow, Entra ID; her kartta "Sına" düğmesi |
| Yönetim → Bildirimler | Olay → kanal eşlemesi |
| Kurum yapısı | Şirketler, birimler, süreç kataloğu ve kategorileri (ISO/IEC 20000 ile paralel), doküman klasörleri ve kodlama kuralları |
| Kullanıcılar | Roller, birim kapsamı, erişim sonu tarihleri, dış denetçi atamaları |
| Yedek | Şifreli sunucu dışı kopya dosyaları (8.2) |
| Ertesi sabah | Yönetim → Zamanlanmış İşler: bildirim, iç kontroller, CMDB, yedek işlerinin "başarılı" görünmesi |

## 7. Güncelleme

### 7.1 Yeni sürümü alma

```bash
sudo git clone --depth 1 --branch claude/affectionate-dijkstra-e8jhza https://github.com/Gokhanagingil/tedarik.git /opt/tedarik/releases/$(date +%Y%m%d-%H%M)
```

```bash
sudo ln -sfn "$(ls -1dt /opt/tedarik/releases/* | head -n 1)" /opt/tedarik/current
```

```bash
cd /opt/tedarik/current && sudo sh deploy/deploy.sh
```

Betik güncellemeden önce yedek alır. Ayarlar ve sırlar (`settings.env`, `secrets/`) sürüm klasörünün dışında olduğu için korunur.

**Geri dönüş.** `current` önceki sürüm klasörüne yöneltilip betik yeniden çalıştırılır. Şema değişiklikleri ileriye doğrudur. Yeni sürüm şemayı değiştirdiyse geri dönüşte veritabanı `backups/*-pre-deploy.dump` yedeğinden yeni bir veritabanına yüklenir (8.4).

### 7.2 İnternete çıkamayan sunucu

Tercih edilen yol, Docker'a kurum vekilini tanımlamaktır (bölüm 1). Bu mümkün değilse iki yol vardır:

- **Kurum kayıt deposu (registry) aynası.** Docker Hub imajları kurumun Nexus, Harbor veya Artifactory aynasından çekilir: Docker ayarında `registry-mirrors` kullanılır. PyPI paketleri de kurumun PyPI aynasından gelir. Özet ve hash sabitlemesi korunur.
- **Hazır imaj.** İmaj internete çıkabilen bir makinede aynı kaynaktan derlenir:

  ```bash
  docker build -t tedarik-app:<sürüm> .
  ```

  Ardından imaj sunucuya taşınır (`docker save` / `docker load`). Sunucuda betik derleme yapmadan çalıştırılır:

  ```bash
  cd /opt/tedarik/current && sudo env TEDARIK_SKIP_BUILD=1 TEDARIK_RELEASE=<sürüm> sh deploy/deploy.sh
  ```

  PostgreSQL ve Caddy imajları compose dosyasında özetle (digest) anılır. Docker'ın containerd imaj deposu bu özeti `docker load` sonrasında korur. Klasik depoda özet kaybolur; bu durumda kayıt deposu aynası kullanılmalıdır. Hazır imaj yolu yerelde denendi; kurulum sonu sağlık denetimi ek imaj çekmez.

## 8. Yedek ve geri yükleme

### 8.1 Günlük yedek

- Günlük yedek: `/opt/tedarik/backups/tedarik-<UTC>-daily.dump` (PostgreSQL özel biçimi) ve `.sha256`; 14 günden eskisi silinir. Elle: `sudo sh /opt/tedarik/current/deploy/backup.sh elle`.
- Yedek kişisel veri içerebilir; Git'e veya CI'a yüklenmez.

### 8.2 Şifreli sunucu dışı kopya

Şu dosyalar `/opt/tedarik/secrets/` altında varsa her yedekten sonra şifreli kopya gönderilir (yoksa iş "atlandı" görünür):

| Dosya | İçerik |
|---|---|
| `backup_recipient.pem` | Kurumun yedek sertifikası (X.509, **yalnızca açık anahtar**). Özel anahtar sunucuya konmaz; kurumun kasasında durur. |
| `backup_offsite` | Hedef, tek satır: `kullanici@yedek.sunucu:/klasor` |
| `backup_ssh_key` | Hedefe bağlanan SSH özel anahtarı (yalnızca bu hedefe yazma yetkili, parolasız hizmet hesabı) |
| `backup_known_hosts` | Hedefin sunucu kimliği (`ssh-keyscan` çıktısı, doğrulanmış) |

Dosyaların sahibi root olmalı; kurulum betiği `secrets/` altındaki dosyaları 0400 yapar. Paket `tedarik-<UTC>-daily.dump.tar.p7m` (CMS, AES-256) dökümü, özetini ve `app_secret_key` dosyasını içerir; böylece geri yüklemede şifreli entegrasyon sırları da açılır. Sertifika örneği (kurumun güvenli makinesinde):

```
openssl req -x509 -newkey rsa:4096 -nodes -days 3650 -subj "/CN=Tedarik yedek" -keyout yedek_ozel.pem -out backup_recipient.pem
```

Paketi açmak (kurumun güvenli makinesinde, özel anahtarla):

```
openssl cms -decrypt -binary -inform DER -in tedarik-....dump.tar.p7m -recip backup_recipient.pem -inkey yedek_ozel.pem | tar -xf -
```

Hedefe gönderilemezse yerel yedek yine durur; iş kaydı "hata verdi" olur ve Yöneticilere bildirim gider.

### 8.3 Geri yükleme denemesi

Ayın 3'ünde en son yedek, özeti doğrulanıp **ağa bağlı olmayan geçici bir PostgreSQL konteynerine** yüklenir; tablo, iz, firma ve kullanıcı sayıları okunur, konteyner ve verisi silinir. Canlı veritabanına dokunulmaz. Elle: `sh /opt/tedarik/current/deploy/restore_test.sh [yedek.dump]`. GitHub Actions kurulum işinde `restore_test` seçeneği işaretlenirse kurulumdan sonra da çalışır. Sonuç iş kaydına `restore.test` olarak yazılır.

### 8.4 Gerçek geri yükleme

Geri yükleme önce **yeni ve boş** bir veritabanına yapılır; mevcut veritabanı ezilmez. Yedeğin özeti doğrulanır ve yedek `tedarik_geri` adlı yeni veritabanına yüklenir:

```bash
sha256sum -c <yedek>.dump.sha256
```

```bash
sudo docker exec tedarik-db-1 createdb -U tedarik tedarik_geri
```

```bash
sudo docker exec -i tedarik-db-1 pg_restore -U tedarik -d tedarik_geri --no-owner < <yedek>.dump
```

Yüklenen veri doğrulandıktan sonra uygulama durdurulur ve veritabanlarının adı değiştirilir. Eski veritabanı `tedarik_eski` adıyla kalır:

```bash
sudo docker compose -p tedarik stop app
```

```bash
sudo docker exec tedarik-db-1 psql -U tedarik -d postgres -c 'ALTER DATABASE tedarik RENAME TO tedarik_eski' -c 'ALTER DATABASE tedarik_geri RENAME TO tedarik'
```

```bash
sudo docker compose -p tedarik start app
```

Ad değişikliği kalıcıdır; sonraki kurulumlar da geri yüklenen veritabanıyla çalışır. `secrets/database_url` dosyası elle değiştirilmez, çünkü betik onu her kurulumda yeniden yazar. Bu yol 2026-12-08'de, önceki sürümün güncelleme öncesi yedeğiyle denendi.

Uygulama verisini motordan bağımsız bir dosyaya dökmek için `python -m tedarik.dataio export -` kullanılır (K-037). Döküm boş bir kuruluma `import -` ile yüklenir; `import --if-empty -` dolu kurulumda hata vermeden atlar. Kullanıcılar, parolalar ve sırlar dökümde yer almaz. Herkese açık yere (depo) konacak döküm `export --public -` ile alınır: denetim izinin hesap olayları (giriş, çıkış, parola, iki adımlı doğrulama; istemci IP adresi taşır) da çıkarılır (K-078).

## 9. Yalıtım güvenceleri ve zamanlanmış işler

| Konu | Uygulama |
| --- | --- |
| Dizin | Yalnızca `/opt/tedarik`: sürümler `releases/<ad>`, etkin sürüm `current`, ayarlar `settings.env`, sırlar `secrets/`, yedekler `backups/`. |
| Docker | Compose projesi `tedarik`; kapsayıcı, ağ ve volume adları `tedarik_` önekli. Başka proje, ağ veya volume'a dokunulmaz. |
| Ağ | Uygulama varsayılan olarak yalnızca `127.0.0.1:18090` üzerinde dinler. Kurumsal ters vekil kipinde `TEDARIK_BIND` adresinde dinler (3.4). PostgreSQL dışarıya kapalı iç ağdadır (`internal: true`); portu hiç yayımlanmaz. Yerleşik TLS vekili yalnızca 443'ü açar. |
| Kaynak | Uygulama 512 MB, 1 CPU, 120 süreç; veritabanı 768 MB, 1 CPU, 200 süreç; TLS vekili 128 MB. Günlük dosyaları 3 × 10 MB. |
| Güvenlik | Kök olmayan kullanıcı (UID 10001), salt okunur kök dosya sistemi, tüm Linux yetenekleri kapalı, `no-new-privileges`. |
| Port çakışması | Port başka bir süreçteyse kurulum durur. Başka port `TEDARIK_PORT` ile seçilir. |
| Denetim | Kurulumdan önce ve sonra diğer tüm kapsayıcıların kimliği ve başlama zamanı karşılaştırılır. Fark varsa kurulum hata verir. |
| Yasak işlemler | Sunucu genelinde `docker system prune` ve `docker compose down -v` çalıştırılmaz. Başka uygulamanın ters vekil ayarı değiştirilmez. |
| Sırlar | `/opt/tedarik/secrets/` (0400): veritabanı, MCP anahtarı, şifreleme anahtarı, ServiceNow parolası, MCP belirteci veya OAuth sırrı, Entra istemci sırrı, kurum sertifikası ve anahtarı. Boş dosya "yapılandırılmadı" demektir. |

Cron dosyaları yalnızca bu uygulamaya aittir. Saatler UTC'dir (TSİ = UTC+3):

| Dosya | İş | Zaman |
| --- | --- | --- |
| `/etc/cron.d/tedarik-backup` | Günlük yedek ve şifreli sunucu dışı kopya | 02:17 |
| `/etc/cron.d/tedarik-restore` | Geri yükleme denemesi | Ayın 3'ü, 03:07 |
| `/etc/cron.d/tedarik-cmdb` | CMDB senkronu ve CI risk kuralları | 03:53 |
| `/etc/cron.d/tedarik-grc` | İç otomatik kontroller ve günlük sağlık puanı | 04:13 |
| `/etc/cron.d/tedarik-notify` | Bildirim gönderimi | 10 dakikada bir |
| `/etc/cron.d/tedarik-notify` | Hatırlatma ve günlük özet | 04:41 |

Cron dosyaları yalnızca `current` bağlantısı varken yazılır.

## 10. GitHub Actions ile kurulum (test sunucusu)

1. Sunucuda dağıtım için bir SSH anahtarı tanımlanır. Kullanıcı root veya parolasız `sudo` yetkili olmalıdır. Docker Engine ve Compose v2 kurulu olmalıdır.
2. GitHub'da `Gokhanagingil/tedarik` → Settings → Environments → `tedarik` ortamına şu gizli değerler eklenir:

   | Ad | Değer |
   | --- | --- |
   | `TEDARIK_SSH_HOST` | Sunucu adresi |
   | `TEDARIK_SSH_USER` | SSH kullanıcısı |
   | `TEDARIK_SSH_KEY` | Özel anahtarın tamamı |
   | `TEDARIK_SSH_KNOWN_HOSTS` | `ssh-keyscan -t ed25519 <adres>` çıktısı; sunucu anahtarı önceden doğrulanır |

3. Actions → **Deploy Tedarik (isolated)** → Run workflow çalıştırılır.
   - İş önce testleri çalıştırır, sonra kaynağı `/opt/tedarik/releases/<commit>` altına kopyalar ve `deploy/deploy.sh` betiğini çalıştırır.
   - Sunucuda Docker yoksa "install_docker" seçilir; Ubuntu paketlerinden kurulur.
   - Girdiler: `domain` (3.2–3.3), `auth_mode` (`local` | `entra`), `seed_demo`, `acceptance`, `restore_test`, `data_export`, `admin_account`.
4. İlk yöneticinin geçici parolası sunucuda `/opt/tedarik/.first-login` dosyasındadır (bölüm 5).

**Test sunucusunun adresi.**

- Adres `tedarik.204-168-247-101.sslip.io`'dur (K-014). Kurumsal web filtreleri `sslip.io` gibi joker DNS hizmetlerini sıklıkla engeller.
- Kurum ağından erişim için kurum alan adı altında bir A kaydı açılır. Bu ad `domain` girdisinde ilk sıraya yazılır; eski adres geçiş süresince çalışır.
- Kurulum işi sonunda sertifika, güvenlik başlıkları ve anonim erişimin 401 döndüğü dışarıdan denetlenir.

**Yönetici hesabı (parola unutulduğunda veya yeni yönetici gerektiğinde).**

1. Depo ayarlarında (Settings → Secrets and variables → Actions) `TEDARIK_ADMIN_INITIAL_PASSWORD` gizli değerine en az 12 karakterlik bir başlangıç parolası yazılır.
2. Kurulum işi `admin_account` girdisiyle çalıştırılır (ör. `grc.yonetici`).
   - Parola yalnızca gizli değerden okunur ve sunucuya SSH standart girdisiyle aktarılır; komut satırında ve günlükte görünmez.
   - Açılan hesap süresiz bir Yöneticidir, dış denetçi değildir. İlk girişte parola değişimi zorunludur ve işlem denetim izine yazılır.
3. İlk girişten sonra gizli değer silinir.

**Demo verisi ve kabul testi.**

- *`seed_demo`:* Sentetik demo verisi yalnızca boş veya yalnızca demo verisi içeren veritabanına yüklenir.
  - Önceki sürümle yüklenmiş demoya yeni sürümün bölümleri eklenir. Var olan kullanıcılara ve kayıtlara dokunulmaz.
  - Demo kullanıcılarının geçici parolaları `/opt/tedarik/.demo-users` dosyasındadır (yalnızca root).
- *`acceptance`:* `scripts/acceptance.py` canlı adrese karşı çalışır. Rol bazlı uçtan uca senaryolar, güvenlik, MCP, yanıt süreleri ve tarayıcı turu denetlenir.
  - `kabul.yonetici` hesabı geçici parolayla açılır; parolası iş sonunda yeniden rastgele yapılır.
  - Test "KABUL" işaretli kayıtlar yazar ve açtığı test hesaplarını devre dışı bırakır.
  - Sonuç işin özetinde ve `kabul-<çalıştırma>` eserindedir.
- *`data_export`:* Test sunucusunun verisi `veri-dokumu/hetzner-demo.json.gz` olarak dala eklenir (K-037, K-078).
  - Döküm `--public` kipinde alınır: kullanıcılar, parolalar, sırlar ve denetim izinin hesap olayları dökümde yer almaz.
  - `acceptance` da seçildiyse döküm kabul testi bittikten sonra alınır. Kabul başarısızsa döküm alınmaz.
  - Dala eklemeden önce denetlenir: hesap ve sır tabloları, parola özeti, hesap olayı ve sentetik olmayan e-posta adresi aranır. Aykırılıkta döküm eklenmez; günlüğe yalnızca sayı yazılır.

Uygulama yerleşik vekil arkasında `TEDARIK_TRUST_PROXY=1` ile çalışır: giriş hız sınırı Caddy'nin yazdığı `X-Forwarded-For` ile uygulanır.

## 11. Kurumsal giriş: Entra ID ve MFA

Entra uygulama kaydı ve Koşullu Erişim ayarları `docs/KIMLIK.md` içindedir. Sunucuda:

1. `/opt/tedarik/entra.env` (root, 0600): `TEDARIK_ENTRA_TENANT_ID=<kiracı GUID>`, `TEDARIK_ENTRA_CLIENT_ID=<istemci GUID>`,
   `TEDARIK_ENTRA_AUTH_CONTEXT=c1` (MFA isteyen Koşullu Erişim ilkesinin hedeflediği kimlik doğrulama bağlamı).
2. İstemci sırrı: `sudo sh -c 'umask 077; printf %s "<sır>" > /opt/tedarik/secrets/entra_client_secret'`.
3. Kurulumu HTTPS adresle (`TEDARIK_DOMAIN` veya kurumsal ters vekilde `TEDARIK_PUBLIC_URL`) çalıştırın. Dönüş adresi `<adres>/auth/entra/callback` olur. Betik yerel yönetici
   açmaz ve `python -m tedarik.entra_check` ön denetimini çalıştırır: ayarlar, Microsoft OpenID yapılandırması, imza
   anahtarları ve istemci sırrının geçerliliği (belirteç alınıp atılır) denetlenir; Entra yöneticisinin doğrulaması
   gereken maddeler listelenir.
4. Entra modunda parola girişi kapalıdır; canlı kabul testi (`acceptance`) yerel parolalı hesaplarla çalıştığından bu
   modda kullanılmaz. Yerel moda dönmek için `entra.env` dosyasını kaldırıp kurulumu yeniden çalıştırın.

### 11.1 Entra ayarlarını arayüzden tanımlama (K-024)

`entra.env` dosyası yerine ayarlar Yönetim → Entegrasyonlar → "Entra ID ile giriş ve MFA" kartında da tanımlanabilir
(kiracı, istemci, MFA bağlamı; istemci sırrı şifreli saklanır). Önce yerel modda tanımlayıp "Sına" ile doğrulayın,
sonra kurulumu `auth_mode=entra` (GitHub Actions) veya `TEDARIK_AUTH_MODE_SET=entra` (elle) ile çalıştırın; seçim sunucuda `/opt/tedarik/auth.env` dosyasında saklanır.
Tanım eksikse uygulama Entra modunda açılmaz ve kurulum sağlık denetiminde durur; yerel moda dönmek için `auth_mode=local`.

## 12. ServiceNow CMDB bağlantısı (K-019, isteğe bağlı)

Portal ServiceNow Table API'sini salt okunur kullanıcıyla okur (`cmdb_ci_business_app`, `cmdb_ci_appl`, `cmdb_ci_server`,
`cmdb_ci_db_instance`, `cmdb_rel_ci`; sayfalı, `sys_updated_on` ile artımlı). Bağlantı yoksa CMDB verisi MCP ile itilir
(`docs/MCP_SOZLESMESI.md`, Akış 5) ve gece görevi yalnızca risk kurallarını çalıştırır.

1. ServiceNow'da `cmdb_read` (ve ilişki tablosu için okuma) yetkili, etkileşimsiz bir hizmet hesabı açın.
2. Kurulumu `TEDARIK_SN_INSTANCE=https://<kurum>.service-now.com` ve `TEDARIK_SN_USER=<hesap>` ile çalıştırın (ayarlar
   `/opt/tedarik/servicenow.env` dosyasında saklanır; adres `https://` ile başlamalıdır).
3. Parolayı yalnızca sunucuda yazın: `sudo sh -c 'umask 077; printf %s "<parola>" > /opt/tedarik/secrets/sn_password'`
   ve uygulamayı yeniden başlatın (`docker compose -p tedarik restart app`). Parola Git'e, CI günlüğüne ve arayüze girmez.
4. Sunucunun ServiceNow adresine HTTPS (443) ile çıkabildiğini doğrulayın; CMDB Panosu'ndan "ServiceNow'dan senkronize et".

**ServiceNow MCP sunucusu (K-021).** Table API yerine (veya Table API açılamıyorsa) kurumun ServiceNow MCP sunucusu
kullanılabilir. `/opt/tedarik/servicenow.env` dosyasına `TEDARIK_SN_MCP_URL=https://<mcp-uç-noktası>` yazın ve
kimlik bilgisini seçin: sabit belirteç için `/opt/tedarik/secrets/sn_mcp_token`; OAuth istemci kimlik bilgisi için
ayrıca `TEDARIK_SN_MCP_TOKEN_URL=https://<kurum>.service-now.com/oauth_token.do`, `TEDARIK_SN_MCP_CLIENT_ID=<istemci>`
ve `/opt/tedarik/secrets/sn_mcp_client_secret`. Kurulumu yeniden çalıştırın; CMDB Panosu'nda "MCP bağlantısını sına"
sunucuya bağlanır, araçları listeler ve `cmdb.mcp` politikasındaki araçla tek kayıt okur. Araç adı veya argümanları
farklıysa politikayı düzeltin.

Alan ve değer eşlemesi (`cmdb.servicenow`) ile kural eşikleri (`cmdb.rules`: kapsam ortamı, yama 35 gün, yeniden başlatma
100 gün, uyarı günleri) Politika Parametreleri'nden değişir. `cmdb.rules` kural düzeyinde varsayılanla birleşir; yalnızca
değişen anahtarı yazmak yeterlidir, bozuk biçim kaydedilmez (K-057).

Gece görevi (`python -m tedarik.cmdb_sync`) artımlı senkron yapar; aynı kanalda son başarılı tam senkron
`cmdb.full_sync_days` (varsayılan 7) günden eskiyse kendiliğinden tam senkron yapar ve ServiceNow'da artık görünmeyen
CI'ları "eski" işaretler (K-057). Tam senkronu elle zorlamak için `--full` veya panodaki "Tam senkron" kullanılır. Özel alanlar (ör. `u_os_end_of_support`, `u_last_patch_date`)
kurumun CMDB'sindeki adlarla eşlenmelidir.

## 13. Entegrasyon sırları, bildirimler ve standart kütüphanesi (K-023 – K-025)

- **Sır anahtarı:** kurulum betiği `/opt/tedarik/secrets/app_secret_key` (Fernet anahtarı) üretir; arayüzden girilen
  parola, belirteç ve web kancaları bu anahtarla şifrelenip veritabanında saklanır. Anahtar yerel yedeğe girmez; şifreli
  sunucu dışı kopya pakette taşır (K-049). Geri yüklemede aynı anahtar korunmazsa sırlar arayüzden yeniden girilir.
  Yerel moddaki iki adımlı doğrulama (TOTP) sırları da bu anahtarla şifrelenir (K-073). Anahtar kaybolur veya
  değişirse TOTP'li kullanıcılar giriş yapamaz (503 "Doğrulama kodu denetlenemiyor"); yeni anahtarla Yönetici bu
  hesapların iki adımlı doğrulamasını sıfırlar (veya `bootstrap reset-mfa`), kullanıcılar yeniden kurar.
- **Uygulama adresi:** `TEDARIK_PUBLIC_URL` bildirim bağlantıları ve Entra dönüş adresi içindir; `TEDARIK_DOMAIN`
  verildiğinde ilk addan kendiliğinden ayarlanır, kurumsal ters vekilde `settings.env` içinde yazılır.
- **Bildirimler:** `/etc/cron.d/tedarik-notify` 10 dakikada bir kuyruğu gönderir (`python -m tedarik.notify deliver`),
  her sabah 07:41'de (TSİ) iş özeti ve hatırlatmaları oluşturur (`... digest`). E-posta ve Teams Yönetim →
  Entegrasyonlar'da tanımlanır; olay → kanal eşlemesi Yönetim → Bildirimler'dedir.
- **Standart kütüphanesi:** her kurulumda `python -m tedarik.standards_cli install` NIST SP 800-53 Rev. 5.2.0,
  NIST CSF 2.0, KVKK ve GDPR paketlerini kurar veya günceller; kurumun uygulanabilirlik kararları ve eşlemeleri korunur.
- **ServiceNow görev eşlemesi (isteğe bağlı):** Sistem parametrelerinde `servicenow.tasks` (`enabled`, `table`,
  `assignment_group`). Hizmet hesabının yalnızca görev tablosuna yazma yetkisi olmalı; CMDB'ye yazılmaz.
- **Yapay zekâ:** Claude SDK paketi (`anthropic`) requirements.txt'e onayla eklenecek; o zamana kadar kural tabanlı
  öneriler çalışır.

## 14. Zamanlanmış işlerin izlenmesi (K-049)

Her zamanlanmış iş (bildirim, özet, otomatik kontroller, CMDB, yedek, sunucu dışı kopya, geri yükleme denemesi) çalışmasını uygulamaya yazar: **Yönetim → Zamanlanmış İşler**. Hata veren iş Yöneticilere bildirilir; geciken veya hiç çalışmayan iş sağlık kontrolünde görünür. Dış izleme için:

```bash
sudo docker exec tedarik-app-1 python -m tedarik.jobs status
```

Çıkış kodu 1 ise en az bir iş hata vermiş, gecikmiş veya hiç çalışmamıştır.

## 15. Durdurma

Yalnızca bu uygulamayı durdurur, veriyi korur:

```bash
sudo docker compose -p tedarik stop
```

Yeniden başlatma: `sudo docker compose -p tedarik start`. `down -v` veriyi siler; kullanmayın. Compose komutları proje adıyla (`-p tedarik`) verilir. `-f compose.yaml` ile verilirse `TEDARIK_SECRETS=/opt/tedarik/secrets` ortam değişkeni de gerekir.

## 16. Prova

- **2026-12-09 (K-078), yerel Docker'da:**
  - Çalışan kurulumun veritabanı `KURULUM.md` 7'deki adımlarla boşaltıldı.
  - Kurulum `TEDARIK_LOAD_DUMP=1` ile hazır imajla çalıştı. Depodaki döküm yüklendi (173 tablo, 16.628 satır) ve 10 demo hesabı açıldı; standart kütüphanesi dökümün üzerine güncellendi.
  - Demo yöneticisi ve birim kullanıcısı geçici parolayla girip parola değiştirdi. Tedarikçi, risk, denetim, kanıt, veri kataloğu ve süreklilik ekranları dolu geldi, sağlık puanı 79 oldu, birim kullanıcısının İşlerim listesi doldu.
  - İkinci kurulumda döküm atlandı ("Kurulumda iş verisi var"), veriye dokunulmadı.
  - Çalışan kapsayıcıdan alınan `--public` döküm 1.000 hesap olayını çıkardı; girişlerde kullanılan IP adresi dökümde yoktu.

- **2026-11-13:** Kurulum, ikinci kurulum (güncelleme), yedek, yedekten boş veritabanına geri yükleme ve Docker yeniden başlatması denendi. Yanda ilgisiz bir kapsayıcı çalışıyordu; kimliği ve başlama zamanı değişmedi.
- **2026-12-08 (K-063), yerel Docker'da:**
  - 2026-11-13 sürümüyle kurulmuş bir veritabanı yeni sürüme güncellendi. Güncelleme öncesi yedek alındı ve şema göçü sorunsuz geçti.
  - Kurulum hazır imajla (`TEDARIK_SKIP_BUILD=1`) yapıldı.
  - Kurum sertifikası kipinde Caddy verilen sertifikayı sundu ve ACME'ye çıkmadı.
  - Kurumsal ters vekil kipine geçişte eski Caddy kaldırıldı, uygulama iç adreste dinledi. nginx örneğiyle köken denetimi ve güvenlik başlıkları doğrulandı.
  - Güncelleme öncesi yedek, veritabanı yeniden adlandırılarak geri yüklendi.
  - Betiğin kip seçimi ve ayar doğrulaması `tests/test_kurulum.py` ile her CI koşusunda sınanır.
  - Kurum sertifikası kipinde yanıt sıkıştırması denendi: 1.000 satırlık SLA listesi 221 KB'tan 10 KB'a indi.
- **2026-12-08, test sunucusunda (Let's Encrypt kipi):** güncelleme, geri yükleme denemesi (194 tablo) ve yalıtım denetimi geçti. Uzak istemciden uçtan uca kabul testi 40/40 geçti; en yavaş yanıt 1.048 ms (sınır 1.500 ms).
