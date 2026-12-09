# GRC Platformu Kurulum Rehberi

Bu rehber, GRC Platformu'nu (depo ve kod adı "tedarik") kurum sunucusuna kuracak teknik ekip içindir. Adımları sırayla izleyen biri uygulamayı yaklaşık bir saatte çalışır duruma getirir. Kurulumdan sonra uygulama ya test sunucusundaki demo verisiyle ya da boş olarak açılır.

Her ayarın ayrıntısı, yedekten geri dönüş ve işletim konuları [docs/DAGITIM.md](docs/DAGITIM.md) başvuru belgesindedir. Bu rehber sık kullanılan yolu anlatır ve gerektiğinde oraya bölüm numarasıyla gönderir.

## Kısaca

1. Sunucuda Docker, Compose v2 ve git hazırlanır (1).
2. Kod `/opt/tedarik/releases/` altına çekilir (2).
3. `/opt/tedarik/settings.env` dosyasına erişim biçimi ve isteğe bağlı demo verisi satırı yazılır (3, 4).
4. `sudo sh deploy/deploy.sh` çalıştırılır (5).
5. İlk yönetici girişi yapılır ve kurulum doğrulanır (6).

Kurulum aynı sunucudaki başka uygulamalara dokunmaz. Kendi Docker projesini (`tedarik`), `/opt/tedarik` klasörünü ve `/etc/cron.d/tedarik-*` dosyalarını kullanır. Başlamadan önce ve bittiğinde diğer kapsayıcıları karşılaştırır, fark görürse hata verir.

## 1. Sunucuyu hazırlama

| Konu | Gereken |
| --- | --- |
| İşletim sistemi | x86_64 Linux; Ubuntu 22.04 veya 24.04 ile denendi. |
| Kaynak | En az 2 vCPU, 4 GB bellek, işletim sistemi dışında 20 GB disk ve yedek için ek alan. |
| Yazılım | Docker Engine 24 veya üstü, Compose v2, buildx, git. |
| Yetki | `root` veya `sudo`. |
| Saat | NTP ile eşitlenmiş saat (oturum süreleri, Entra ve iki adımlı doğrulama buna bağlı). |
| Ad ve sertifika | Kullanıcılar tarayıcıdan erişecekse kurum DNS'inde bir ad (ör. `grc.kurum.com.tr`) ve bu adın sertifikası. Kurumun ters vekili (F5, nginx vb.) kullanılacaksa sertifika vekilde durur. |

Kurulum sırasında sunucunun GitHub'a (veya kurumun Git sunucusuna), Docker Hub'a ve PyPI'ya çıkabilmesi gerekir. Sunucu dışarıya vekille çıkıyorsa Docker'a vekil tanımlanır (DAGITIM 1). İnternete hiç çıkamayan sunucuda imaj başka makinede derlenip taşınır (DAGITIM 7.2).

Docker'ın kurulu olduğunu denetleyin:

```bash
docker compose version
```

Docker yoksa ve sunucu Ubuntu ise kurulum betiği Docker'ı kendisi kurabilir (5. adımda `TEDARIK_INSTALL_DOCKER=1`).

## 2. Kodu sunucuya alma

Her sürüm `/opt/tedarik/releases/` altında ayrı bir klasöre çekilir. Etkin sürümü `/opt/tedarik/current` bağlantısı gösterir.

```bash
sudo mkdir -p -m 700 /opt/tedarik/releases
```

```bash
sudo git clone --depth 1 --branch claude/affectionate-dijkstra-e8jhza https://github.com/Gokhanagingil/tedarik.git /opt/tedarik/releases/$(date +%Y%m%d-%H%M)
```

```bash
sudo ln -sfn "$(ls -1dt /opt/tedarik/releases/* | head -n 1)" /opt/tedarik/current
```

Depo kurumun Git sunucusuna aktarıldıysa adres oradan verilir. Çalışma `claude/affectionate-dijkstra-e8jhza` dalındadır; `main` dalında bu çalışma yoktur.

Demo verisi depoyla birlikte gelir: `veri-dokumu/hetzner-demo.json.gz` (yaklaşık 0,9 MB). Ayrıca indirilmesi gerekmez.

## 3. Erişim biçimini seçme

Kurulumun kalıcı ayarları `/opt/tedarik/settings.env` dosyasındadır. Dosyayı açın:

```bash
sudo install -m 600 /dev/null /opt/tedarik/settings.env && sudo nano /opt/tedarik/settings.env
```

Aşağıdaki dört biçimden birini seçin ve tablodaki satırları dosyaya yazın:

| Biçim | Ne zaman | `settings.env` satırları | Ek iş |
| --- | --- | --- | --- |
| A. Yalnızca sunucu içinden | İlk deneme | (boş) | Tarayıcıdan SSH tüneliyle erişilir: `ssh -L 18090:127.0.0.1:18090 <kullanıcı>@<sunucu>`, sonra `http://localhost:18090` |
| B. Kurum sertifikasıyla HTTPS | İç ağ sunucusu, 443 boş | `TEDARIK_DOMAIN=grc.kurum.com.tr` | Sertifika `secrets/tls_cert.pem`, anahtar `secrets/tls_key.pem` (aşağıda) |
| C. Let's Encrypt ile HTTPS | İnternetten erişilen sunucu | `TEDARIK_DOMAIN=grc.kurum.com.tr` | Ad sunucuya çözümlenmeli, 443 açık olmalı |
| D. Kurumun ters vekili arkasında | F5, nginx, IIS ARR | `TEDARIK_PUBLIC_URL=https://grc.kurum.com.tr` ve vekil başka makinedeyse `TEDARIK_BIND=<sunucunun iç IP'si>` | Vekil kuralları: DAGITIM 3.4 ve `deploy/nginx-kurum.conf.example` |

B biçiminde sertifika ve anahtar dosyaları kurulumdan önce yerleştirilir:

```bash
sudo mkdir -p -m 700 /opt/tedarik/secrets
```

```bash
sudo install -m 400 grc.kurum.com.tr.fullchain.pem /opt/tedarik/secrets/tls_cert.pem
```

```bash
sudo install -m 400 grc.kurum.com.tr.key /opt/tedarik/secrets/tls_key.pem
```

Sık kullanılan diğer ayarlar (hepsi isteğe bağlı, ayrıntı DAGITIM 3.5):

| Satır | Anlamı |
| --- | --- |
| `TEDARIK_PORT=18090` | Uygulamanın sunucudaki portu; başka uygulama kullanıyorsa değiştirin. |
| `TEDARIK_OUTBOUND_PROXY=http://vekil.kurum:8080` | Uygulamanın Entra, ServiceNow ve Teams istekleri için kurum vekili. |
| `TEDARIK_ADMIN=grc.yonetici` | İlk yerel yöneticinin kullanıcı adı (varsayılan `tdradmin`). |
| `TEDARIK_APP_NAME=...` | Ekranlarda görünen uygulama adı. |

## 4. Demo verisini seçme

Üç seçenek vardır:

| Seçenek | `settings.env` satırı | Sonuç |
| --- | --- | --- |
| **Test sunucusundaki veri (önerilen gösterim kurulumu)** | `TEDARIK_LOAD_DUMP=1` | Test sunucusunun verisinin tamamı gelir. Kapsam: tedarikçiler, riskler, denetimler, kontroller, kanıt dosyaları, dokümanlar, süreçler, iş sürekliliği, veri yönetişimi kataloğu, KVKK ve yapay zekâ kayıtları, politika parametreleri. Demo kişilerinin hesapları da açılır. |
| Demo üreticisi | (kurulum komutunda `TEDARIK_SEED_DEMO=1`) | Kod içindeki demo üreticisi güncel tarihlerle yeni bir demo kurar. Kabul testi kayıtları gelmez. |
| Boş kurulum (üretim) | (satır yok) | Yalnızca kurulumun başlangıç kayıtları ve standart kütüphanesi gelir. |

`TEDARIK_LOAD_DUMP=1` satırı şöyle çalışır:

- Döküm yalnızca iş verisi olmayan kuruluma yüklenir. Kurulum doluysa döküm yüklenmez ve kurulum hata vermeden sürer. Bu yüzden satır dosyada kalabilir; güncellemelerde veriye dokunulmaz.
- Dökümde kullanıcı hesabı, parola, oturum, entegrasyon sırrı ve giriş kayıtları (IP adresleri) yoktur (K-037, K-078). Demo kişilerinin hesapları kurulum sırasında yeniden açılır. Geçici parolaları yalnızca root'un okuyabildiği `/opt/tedarik/.demo-users` dosyasına yazılır.
- Demo hesapları yalnızca yerel girişte açılır. Entra ID ile girişte kişiler Entra'dan gelir.

## 5. Kurulumu çalıştırma

```bash
cd /opt/tedarik/current && sudo sh deploy/deploy.sh
```

Docker kurulu değilse (yalnızca Ubuntu):

```bash
cd /opt/tedarik/current && sudo env TEDARIK_INSTALL_DOCKER=1 sh deploy/deploy.sh
```

İlk kurulum, imaj derlemesiyle birlikte 5–10 dakika sürer. Demo verisi seçildiyse çıktı aşağıdakine benzer (adres seçilen biçime göre değişir):

```
İlk yönetici oluşturuldu; geçici parola: /opt/tedarik/.first-login (yalnızca root okur)
Veri dökümü yüklendi: 191 tablo, 16572 satır
Demo hesapları açıldı; geçici parolalar: /opt/tedarik/.demo-users (yalnızca root okur, ilk girişte değişir)
NIST SP 800-53 Rev. 5.2.0: 0 yeni, 0 güncellenen, 1034 değişmeyen madde; 0 yeni resmî ilişki
GRC Platformu çalışıyor: https://grc.kurum.com.tr (...). Diğer konteynerler değişmedi.
```

Betik çalışmadan önce ayarları denetler; hatalı ayarda hiçbir şeyi değiştirmeden durur. Sırları (veritabanı parolası, şifreleme anahtarı) kendisi üretir ve `/opt/tedarik/secrets/` altında saklar; bunlar günlüğe yazılmaz. Betik yeniden çalıştırılabilir; ikinci çalıştırma güncelleme gibi davranır.

## 6. İlk giriş ve doğrulama

İlk yöneticinin geçici parolası:

```bash
sudo cat /opt/tedarik/.first-login
```

Tarayıcıda uygulama adresini açın, bu hesapla girin ve parolayı değiştirin. Ardından dosyayı silin:

```bash
sudo rm /opt/tedarik/.first-login
```

Demo verisi yüklendiyse demo kişilerinin geçici parolaları:

```bash
sudo cat /opt/tedarik/.demo-users
```

Her satırda kullanıcı adı, ad, rol ve geçici parola vardır. Demo hesapları:

| Hesap | Rol | Ne görmek için |
| --- | --- | --- |
| `selin.aydin` | Yönetici | Tüm ekranlar, Yönetim menüsü |
| `ayse.yilmaz` | Tedarikçi Yöneticisi | Tedarikçi, angajman, performans, anket |
| `mehmet.kaya`, `deniz.koc`, `okan.yildiz`, `zeynep.demir`, `kerem.aksoy` | Birim Kullanıcısı | Kendi birimi ve İşlerim |
| `can.ozturk` | Denetçi | Denetim, bulgu, kanıt |
| `nur.celik` | Uyum Sorumlusu | Yükümlülükler, erişim gözden geçirmesi |
| `elif.sahin` | Görüntüleyici | Salt okuma |

Parolaları sohbete, e-postaya veya bilet sistemine yapıştırmayın; kişiye ayrı kanaldan iletin. Geçici parola ilk girişte değiştirilir.

**Doğrulama listesi:**

- [ ] Kapsayıcılar çalışıyor ve sağlıklı:

  ```bash
  sudo docker compose -p tedarik ps
  ```

- [ ] Yönetici girişinden sonra Genel Bakış açılıyor; demo verisi yüklendiyse Tedarikçiler listesinde 60'a yakın kayıt var.
- [ ] Genel → GRC Sağlık Kontrolü bir sağlık puanı gösteriyor.
- [ ] Bir demo hesabıyla (ör. `mehmet.kaya`) girildiğinde İşlerim dolu geliyor.
- [ ] Ertesi sabah Yönetim → Zamanlanmış İşler'de yedek, bildirim, iç kontrol ve CMDB işleri "başarılı".

Kurulumdan sonra kurumun kararına göre gözden geçirilecek ayarlar (politika parametreleri, entegrasyonlar, kurum yapısı) DAGITIM 6'dadır.

## 7. Demodan gerçek kullanıma geçiş

Demo verisiyle kurulmuş sunucu gerçek kullanıma alınacaksa veritabanı boş bir veritabanıyla değiştirilir. Demo veritabanı silinmez, `tedarik_demo` adıyla saklanır. Adımlar:

1. `settings.env` dosyasından `TEDARIK_LOAD_DUMP=1` satırını silin.
2. Uygulamayı durdurun:

   ```bash
   sudo docker compose -p tedarik stop app
   ```

3. Demo veritabanının adını değiştirin ve boş veritabanı açın:

   ```bash
   sudo docker exec tedarik-db-1 psql -U tedarik -d postgres -c 'ALTER DATABASE tedarik RENAME TO tedarik_demo' -c 'CREATE DATABASE tedarik OWNER tedarik'
   ```

4. Kurulumu yeniden çalıştırın. Boş veritabanına şema kurulur, ilk yönetici yeniden açılır (`.first-login`) ve standart kütüphanesi yüklenir.

   ```bash
   cd /opt/tedarik/current && sudo sh deploy/deploy.sh
   ```

5. Demo parolalarının dosyasını silin:

   ```bash
   sudo rm -f /opt/tedarik/.demo-users
   ```

Kurulum betiği güncellemeden önce her seferinde yedek alır. Demo veritabanına artık gerek yoksa `sudo docker exec tedarik-db-1 dropdb -U tedarik tedarik_demo` ile kaldırılır. Bu yol 2026-12-09'da yerel Docker'da denendi: veritabanı boşaltıldı, döküm yüklendi, demo hesaplarıyla giriş yapıldı ve ikinci kurulum veriye dokunmadı.

## 8. Entra ID ile girişe geçiş

Kurum kararı (K-077 md. 4): yerel hesaplarda iki adımlı doğrulama zorunlu değildir. Entra ID bağlantısı kurulunca giriş Entra'ya geçer ve yerel hesaplar kapanır. Adımlar:

1. Entra uygulama kaydı ve Koşullu Erişim (MFA) ayarları yapılır: [docs/KIMLIK.md](docs/KIMLIK.md).
2. Yönetici yerel hesapla girer. Yönetim → Entegrasyonlar → "Entra ID ile giriş ve MFA" kartına kiracı, istemci ve MFA bağlamını yazar, istemci sırrını girer ve "Sına" ile doğrular. Bunun yerine sunucuda `entra.env` dosyası da kullanılabilir (DAGITIM 11).
3. Girişi Entra'ya çevirin. Uygulamanın HTTPS adresi olmalıdır (3. adımda B, C veya D):

   ```bash
   cd /opt/tedarik/current && sudo env TEDARIK_AUTH_MODE_SET=entra sh deploy/deploy.sh
   ```

4. Yönetici rolündeki kişi Entra ile girer; rol Entra uygulama rolünden (`KS.TDR.Admin`) gelir. Yönetim → Kullanıcılar ekranından ilk kurulumda açılan yerel yönetici hesabı ve demo hesapları devre dışı bırakılır.

Entra kipinde parola ve yerel iki adımlı doğrulama yolları kapalıdır. Seçim sunucuda `/opt/tedarik/auth.env` dosyasında saklanır. Yerel girişe dönmek gerekirse aynı komut `TEDARIK_AUTH_MODE_SET=local` ile çalıştırılır.

## 9. Güncelleme

Yeni sürüm yeni bir klasöre çekilir, `current` bağlantısı ona çevrilir ve betik çalıştırılır:

```bash
sudo git clone --depth 1 --branch claude/affectionate-dijkstra-e8jhza https://github.com/Gokhanagingil/tedarik.git /opt/tedarik/releases/$(date +%Y%m%d-%H%M)
```

```bash
sudo ln -sfn "$(ls -1dt /opt/tedarik/releases/* | head -n 1)" /opt/tedarik/current
```

```bash
cd /opt/tedarik/current && sudo sh deploy/deploy.sh
```

Betik önce veritabanının yedeğini alır (`/opt/tedarik/backups/*-pre-deploy.dump`). Ayarlar ve sırlar sürüm klasörünün dışında olduğu için korunur. Geri dönüş: DAGITIM 7.1.

## 10. Yedek

Günlük yedek kurulumla birlikte gelir: her gece 05:17'de (TSİ) `/opt/tedarik/backups/` altına alınır ve 14 gün tutulur. Ayda bir, en son yedek yalıtılmış geçici bir veritabanına yüklenerek denenir. Sunucu dışına şifreli kopya için kurumun yedek sertifikası ve hedef sunucu tanımlanır: DAGITIM 8.2. Gerçek geri yükleme: DAGITIM 8.4.

## 11. Sorun giderme

| Belirti | Neden ve çözüm |
| --- | --- |
| `18090. port başka bir uygulama tarafından kullanılıyor` | `settings.env` içine başka bir port yazın: `TEDARIK_PORT=18091`. |
| `443. port başka bir uygulama tarafından kullanılıyor` | 443'ü başka uygulama kullanıyor. Kurumun ters vekili biçimine (3. adımda D) geçin. |
| İmaj derlemesinde `CERTIFICATE_VERIFY_FAILED` | Kurum vekili TLS denetimi yapıyor. PyPI ve Docker Hub denetimden muaf tutulmalı veya kurum aynası kullanılmalı (DAGITIM 1, 7.2). |
| `Kurulumda iş verisi var; veri dökümü yüklenmedi` | Hata değildir. Döküm yalnızca boş kuruluma yüklenir. Yeniden yüklemek için 7. adımdaki boşaltma yapılır, `TEDARIK_LOAD_DUMP=1` satırı bırakılır. |
| `Veri dökümü yüklenemedi; işlem geri alındı` | Hiçbir şey yazılmadı. Ayrıntı yalnızca root'un okuyabildiği dosyadadır: `sudo cat /opt/tedarik/.data-import.err`. |
| `Sağlık denetimi beklenmedik sonuç verdi` | Uygulama açılmadı. Son günlük satırlarına bakın: `sudo docker compose -p tedarik logs app --tail 50`. |
| `UYARI: diğer konteynerlerde değişiklik görüldü` | Kurulum sırasında başka bir uygulamanın kapsayıcısı yeniden başladı. Betik durur; diğer uygulamanın sahibine danışın. |
| Yönetici parolası unutuldu | `sudo docker exec -it tedarik-app-1 python -m tedarik.bootstrap reset <kullanıcı> --force`. Yeni geçici parola ekrana bir kez yazılır. |
| Yöneticinin iki adımlı doğrulama telefonu kayboldu | `sudo docker exec -it tedarik-app-1 python -m tedarik.bootstrap reset-mfa <kullanıcı> --force` |

Uygulamayı yalnızca durdurmak için `sudo docker compose -p tedarik stop`, yeniden başlatmak için `start` kullanılır. `docker compose down -v` ve `docker system prune` veriyi veya başka uygulamaları siler; kullanmayın.

## 12. Belgeler

| Belge | İçerik |
| --- | --- |
| [docs/DAGITIM.md](docs/DAGITIM.md) | Kurulum ve işletimin tüm ayrıntıları: erişim biçimleri, yedek, geri yükleme, zamanlanmış işler, yalıtım |
| [docs/KIMLIK.md](docs/KIMLIK.md) | Entra ID uygulama kaydı, roller, MFA |
| [veri-dokumu/README.md](veri-dokumu/README.md) | Demo dökümünün içeriği ve elle yükleme |
| [docs/KARARLAR.md](docs/KARARLAR.md) | Tasarım ve kurum kararları (K-001 – K-078) |
| Uygulama içi kılavuz | Rol ve modül kullanım kılavuzları (menüde Genel → Kullanım Kılavuzu) |
