# 01. Platform ortak işleyişi

> Özet: Bu bölüm, tüm iş modüllerinin üzerinde çalıştığı ortak altyapının süreçlerini anlatır: kimlik doğrulama ve oturum, rol ve birim kapsamına dayalı yetki, kayıt kodu, denetim izi ve değiştirilemez kayıt gibi ortak kayıt kuralları, politika parametreleri, bildirim ve entegrasyonlar, toplu veri aktarımı, iş takibi ekranları ve periyodik işler. Sistem bildirimsel kaynak tanımı (`Resource`) üzerine kuruludur. Her tablonun yetkisi, doğrulaması ve denetim izi bu tanımdan üretilir (K-004). Başlıca dayanak kararlar K-009, K-012, K-013, K-017, K-022, K-024, K-035, K-036, K-037 ve K-042'dir. Erişim tarafında ISO/IEC 27001 A.5.15 Erişim kontrolü, A.5.18 Erişim hakları ve A.8.15 Kayıt tutma ile ilişkilidir.

## 1.0 Bölüm bağlamı

- **1.1 Kimlik doğrulama ve oturum:** Her isteği bir kimliğe bağlar. Bu kimlik bir kişi (yerel hesap veya Entra ID) ya da bir makine (MCP anahtarı, toplayıcı anahtarı) olabilir. Diğer bütün alt süreçlerin ön koşuludur.
- **1.2 Kullanıcı ve rol yönetimi, birim kapsamı:** Kimliğe rol, birim ve erişim süresi verir. Platformun kendi erişim gözden geçirmesi de burada yapılır. 1.3'teki yetki denetimi bu atamaları kullanır.
- **1.3 Ortak kayıt kuralları:** Her kaynağın ortak yazma hattıdır: kod üretimi, doğrulama, birim kapsamı, denetim izi, değiştirilemezlik, tekrar koruması ve hata iletileri. Bölüm 02–10'daki tüm kayıtlar bu hattan geçer.
- **1.4 Politika parametreleri:** Modüllerin süre, eşik ve sıklık değerleridir. Yönetici bu değerleri kod değişmeden değiştirir.
- **1.5 Bildirimler ve entegrasyonlar:** Modüllerin ürettiği olayları e-posta ve Teams kuyruğuna yazar. ServiceNow, ServiceNow MCP, Entra ID ve yapay zekâ bağlantılarını yönetir.
- **1.6 Veri aktarımı:** Excel ve CSV ile toplu içe ve dışa aktarımı, kurulumlar arası veri taşımayı kapsar.
- **1.7 İş takibi ve izleme:** Genel Bakış, İşlerim, GRC Takvimi, GRC Sağlık Kontrolü, genel arama ve İlişki Haritası ekranlarıdır. Modüllerin kayıtlarından anlık hesaplanır.
- **1.8 Periyodik işler, yol haritası ve yardım:** Sunucu zamanlayıcısının çalıştırdığı işler, uygulama içi yol haritası ve kullanım kılavuzudur.

Bu bölümde **rol** sözcüğü sistem rolünü anlatır: Yönetici, Tedarikçi Yöneticisi, Birim Kullanıcısı, Denetçi, Görüntüleyici. Bunlara makine kimlikleri eklenir. Kayıt düzeyindeki görevler sistem rolü değildir. Bu görevler kontrol sahibi, risk sahibi, gözden geçiren, uygulayıcı ve benzerleridir. Kaydın bir alanında kullanıcı adı veya görünen ad olarak tutulurlar. Yetki vermezler; İşlerim listesini, bildirim alıcısını ve görev ayrılığı denetimlerini belirlerler (ayrıntı 1.2).

```mermaid
flowchart LR
  KUL["Kişi: yerel hesap veya Entra ID"] --> P11["1.1 Kimlik doğrulama ve oturum"]
  MAK["Makine: MCP anahtarı, toplayıcı anahtarı"] --> P11
  P11 --> P12["1.2 Rol, yetki ve birim kapsamı"]
  P12 --> P13["1.3 Ortak kayıt kuralları"]
  P14["1.4 Politika parametreleri"] --> P13
  P14 --> MOD
  P13 --> MOD["Bölüm 02-10 iş modülleri"]
  DOSYA["Excel / CSV dosyası"] --> P16["1.6 Veri aktarımı"]
  P16 --> P13
  MOD --> P15["1.5 Bildirim ve entegrasyon"]
  P15 --> KANAL["E-posta / Microsoft Teams"]
  P15 <--> DIS["ServiceNow, ServiceNow MCP, Claude API"]
  MOD --> P17["1.7 İş takibi ve izleme"]
  P18["1.8 Periyodik işler"] --> P15
  P18 --> MOD
  P13 --> IZ["Denetim İzi"]
```

## 1.1 Kimlik doğrulama ve oturum

- **Amaç.** Platforma yalnızca tanımlı kişilerin ve makine kimliklerinin erişmesini sağlamak. Her isteği rolü ve birimleri bilinen bir kimliğe bağlamak.
- **Kapsam.** Dahil: giriş modu (`TEDARIK_AUTH_MODE`: `local`, `entra`, `dev`); yerel parola ile giriş ve deneme sınırı; Entra ID ile giriş ve MFA bağlamı; yerel modda TOTP ikinci etkeni (iki adımlı doğrulama); zorunlu parola değişikliği; oturum çerezi ve ömrü, çıkış; makine anahtarlarının çözümü; istek düzeyindeki köken ve boyut denetimleri. Hariç: hesap açma, rol ve birim atama (1.2); toplayıcı anahtarının üretimi ve yenilenmesi (bkz. Bölüm 09); sunucu kurulumu.
- **Dayanak.** ISO/IEC 27001 A.5.16 Kimlik yönetimi, A.5.17 Kimlik doğrulama bilgisi, A.8.5 Güvenli kimlik doğrulama. Kararlar: K-012 (Entra uygulama rolleri), K-013 (ortak kimlik tabloları), K-024 (Entra ayarı ve kapalı başarısızlık), K-073 (yerel modda TOTP ikinci etkeni).
- **Tetikleyiciler.** Süreci şunlar başlatır: oturumsuz bir isteğin gelmesi; kullanıcının giriş sayfasını açması; geçici parolalı hesabın ilk girişi; oturum süresinin dolması; makine isteğinde `X-API-Key`, `X-Collector-Key` veya `Authorization: Bearer tdrc_…` başlığı.
- **Girdiler / çıktılar.** Girdi: kullanıcı adı ve parola (TOTP'si açık hesapta ayrıca doğrulama uygulamasındaki 6 haneli kod), ya da Entra belirteci (uygulama rolü, `acrs` talebi, kiracı ve nesne kimliği). İstek başlıkları da girdidir. Çıktı: oturum kaydı (`auth_sessions`, belirtecin yalnızca özeti tutulur), HttpOnly oturum çerezi ve istek kimliği. İstek kimliği şunları taşır: kullanıcı adı, rol, birimler, kimlik türü (`session`, `api_key`, `collector`, `dev`), dış denetçi bilgisi ve erişim sonu. Ek çıktı: giriş, parola değişikliği ve iki adımlı doğrulama olayları için denetim izi kaydı.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
| --- | --- | --- |
| Tüm sistem rolleri | Kendi hesabıyla giriş yapar, geçici parolayı değiştirir, iki adımlı doğrulamayı kurar veya kapatır, çıkış yapar | Oturum açmış her kullanıcı. Parola değiştirme ve iki adımlı doğrulama yalnızca yerel modda vardır |
| Yönetici | Entra bağlantısını Entegrasyonlar ekranında tanımlar; yerel modda `auth.local_mfa` politikasını seçer ve başka bir hesabın iki adımlı doğrulamasını gerekçeyle sıfırlar | `admin` seviyesi. Kurulum dosyasıyla verilmiş Entra ayarını değiştiremez. TOTP sırrını göremez, kendi iki adımlı doğrulamasını sıfırlayamaz |
| Sunucu işletmeni (platform dışı) | Giriş modunu, MCP anahtarını, sır anahtarı dosyasını ve ilk Yöneticiyi kurar | Sunucu erişimi. İlk Yönetici `python -m tedarik.bootstrap` ile açılır; telefonunu kaybeden tek Yöneticinin iki adımlı doğrulaması `bootstrap reset-mfa` ile sıfırlanır |
| Kurum kimlik yöneticisi (platform dışı) | Entra'da `KS.TDR.*` uygulama rolünü atar, MFA'yı koşullu erişimle zorunlu kılar | Platformda yetkisi yoktur. Rol belirteçle gelir |
| MCP anahtarı (makine) | Dış MCP uygulamasının REST API çağrılarını yapar | Seviye 0. Yalnızca `machine` izni tanımlı kaynaklarda okur veya yazar (1.2) |
| Toplayıcı anahtarı (makine) | Katalog gönderir | Yalnızca `/api/tdr/collector/` yolları; veri yönetişimi modülü açıksa geçerlidir (bkz. Bölüm 09) |

### Süreç akışı
```mermaid
flowchart TD
  A["İstemci: istek gönderir"] --> B{"Makine anahtarı başlığı var mı?"}
  B -->|Evet| C{"Anahtar doğru mu?"}
  C -->|Hayır| X1["Sistem: 401 reddeder"]
  C -->|Evet| M["Sistem: makine kimliği atar"]
  B -->|Hayır| D{"Giriş modu dev mi?"}
  D -->|Evet| DV["Sistem: yerel adreste geliştirme kimliği atar"]
  D -->|Hayır| E{"Geçerli oturum çerezi var mı?"}
  E -->|Hayır| F["Kullanıcı: giriş sayfasına yönlenir"]
  F --> G{"Giriş modu entra mı?"}
  G -->|Hayır| H["Kullanıcı: kullanıcı adı ve parola girer"]
  G -->|Evet| I["Kullanıcı: Microsoft ile giriş yapar"]
  H --> J{"Deneme sınırı aşıldı mı?"}
  J -->|Evet| X2["Sistem: 429 reddeder"]
  J -->|Hayır| K{"Parola doğru, rol var, erişim süresi geçerli mi?"}
  K -->|Hayır| X3["Sistem: 401 reddeder"]
  K -->|Evet| T{"Hesapta TOTP açık mı (auth.local_mfa off değil)?"}
  T -->|Evet| V["Kullanıcı: doğrulama uygulamasındaki 6 haneli kodu girer"]
  V --> W{"Kod doğru ve kullanılmamış, bekleyen giriş 5 dakika içinde mi?"}
  W -->|Hayır| X5["Sistem: 401 reddeder (5 yanlış kodda parola adımı yeniden)"]
  W -->|Evet| S
  T -->|Hayır| S["Sistem: oturum açar (hareketsizlik ve en uzun süre parametrede)"]
  I --> L{"Uygulama rolü ve kimlik doğrulama bağlamı var mı?"}
  L -->|Hayır| X4["Sistem: 403 kurumsal oturum açılamadı"]
  L -->|Evet| S2["Sistem: en çok 1 saatlik oturum açar"]
  S --> P{"Geçici parola mı?"}
  P -->|Evet| Q["Kullanıcı: Parola belirle sayfasında yeni parola girer"]
  Q --> R["Sistem: tüm oturumları kapatır, yeni oturum açar"]
  P -->|Hayır| Y{"auth.local_mfa required ve TOTP kurulmamış mı?"}
  R --> Y
  Y -->|Evet| YK["Kullanıcı: İki adımlı doğrulama sayfasında kurar"]
  Y -->|Hayır| U["Kullanıcı: uygulamayı kullanır"]
  YK --> U
  S2 --> U
  E -->|Evet| U
  U --> Z["Kullanıcı: Çıkış ile oturumu kapatır"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
| --- | --- | --- | --- |
| 1 | İstemci | Herhangi bir istek gönderir | Yalnızca GET, POST ve PATCH işlenir. Gövde sınırı 2 MB, dosya yüklemede 18 MB'tır |
| 2 | MCP uygulaması | `X-API-Key` ile çağırır | Anahtar sabit zamanlı karşılaştırılır. Yanlışsa 401 döner, doğruysa makine kimliği atanır |
| 3 | Toplayıcı | `X-Collector-Key` veya `tdrc_` önekli bearer ile çağırır | Yalnızca veri yönetişimi modülü açıkken kabul edilir. Toplayıcı yalnızca kendi yollarını çağırabilir; tersine, bu yollar da yalnızca toplayıcı kimliğine açıktır |
| 4 | Geliştirici | `dev` modunda uygulamayı açar | Yalnızca 127.0.0.1, ::1 veya localhost adında çalışır. Kimlik `TEDARIK_DEV_USER`, `TEDARIK_DEV_ROLE` (varsayılan Yönetici) ve `TEDARIK_DEV_UNITS` değişkenlerinden gelir. Giriş sayfası yoktur |
| 5 | Kullanıcı | Oturumsuz bir sayfa açar | API isteğine 401 "Oturum açılması gerekiyor" döner; sayfa isteği giriş ekranına yönlendirilir |
| 6 | Kullanıcı (yerel) | Kullanıcı adı ve parolayı girer | Denetimler: köken başlığı, 8 KB gövde, deneme sınırı, parola özeti, `tdr_user_roles` kaydı, erişim sonu. Başarılı girişte sayaç sıfırlanır ve oturum açılır. Hesapta TOTP açıksa ve `auth.local_mfa` `off` değilse oturum açılmaz: kullanıcıya bağlı, 5 dakikalık, tek kullanımlık bekleyen giriş açılır ve kod istenir; sayaçlar sıfırlanmaz, son giriş zamanı değişmez |
| 6a | Kullanıcı (yerel, TOTP'li) | Doğrulama uygulamasındaki 6 haneli kodu girer | Bekleyen giriş belirteci, kullanıcı adı ve kod birlikte gelir; her deneme deneme sınırına sayılır. Kod RFC 6238'e göre denetlenir: şimdiki 30 saniyelik adım ve iki yanındaki birer adım kabul edilir, karşılaştırma sabit zamanlıdır, kullanılmış adım tekrar kabul edilmez. Yanlış veya kullanılmış kod `LOGIN_FAILED` olarak nedeniyle yazılır; bekleyen giriş başına 5 yanlıştan sonra parola adımı yinelenir. Doğru kodda hesap, rol ve erişim sonu yeniden denetlenir, oturum açılır, sayaçlar sıfırlanır, `LOGIN` "Parola ve doğrulama kodu (TOTP) ile giriş" olarak yazılır |
| 7 | Kullanıcı (Entra) | "Microsoft ile giriş yap" der | İsteğin adresi yapılandırılmış dönüş adresiyle aynı olmalıdır. Akış çerezi yazılır. Entra'dan dönüşte belirteç, uygulama rolü, `acrs` bağlamı ve tekrar oynatma denetlenir. Hesap kiracı ve nesne kimliğiyle eşleştirilir |
| 8 | Kullanıcı | Geçici parolayla girmişse yeni parola belirler | Bu sırada yalnızca dört yol açıktır: `/api/me`, `/api/change-password`, `/api/logout`, `/change-password`. Mevcut parola doğrulanır; yeni parola en az 12 karakter olmalı ve eskisinden farklı olmalıdır. Kullanıcının tüm oturumları silinir, yeni oturum açılır, denetim izine `PASSWORD` yazılır |
| 8a | Kullanıcı (yerel) | `auth.local_mfa` `required` iken TOTP'si yoksa İki adımlı doğrulama sayfasında kurar | Parola değişiminden sonra gelir. Bu sırada yalnızca `/api/me`, `/api/logout`, `/mfa`, `/api/mfa`, `/api/mfa/setup`, `/api/mfa/confirm` açıktır; API 403 "İki adımlı doğrulamayı kurmanız gerekiyor" döner, sayfa isteği `/mfa`'ya yönlenir. Bu kurulum parola istemez; ilk geçerli kodla açılır |
| 9 | Sistem | Her istekte oturumu çözer | Süresi dolmuş oturum, bilinmeyen rol ve geçmiş erişim sonu 401 ile reddedilir. Dış denetçi ve toplayıcı için yol kısıtları uygulanır |
| 10 | Kullanıcı | "Çıkış" der | Oturum silinir, çerez temizlenir |

### İş kuralları
| No | Kural | Uygulama |
| --- | --- | --- |
| PLT-İK-01 | Giriş modu kurulumda seçilir. Anonim erişim yoktur; `/api/health` de oturum ister | Sistem engeller |
| PLT-İK-02 | `dev` modu yalnızca yerel adreste çalışır. Bu modda kökensiz yazma isteği kabul edilir ve giriş uç noktası 404 döner | Sistem engeller |
| PLT-İK-03 | Entra ayarları verilmiş ama mod `entra` değilse uygulama açılmaz. `entra` modunda ayar ne ortamda ne veritabanında varsa uygulama yine açılmaz (kapalı başarısızlık, K-024) | Sistem engeller |
| PLT-İK-04 | Yerel girişte aynı (istemci adresi, kullanıcı adı) çifti için 5 dakikada en çok 8 deneme yapılabilir; ayrıca aynı kullanıcı adı için tüm adreslerden 5 dakikada en çok 30 deneme yapılabilir (dağıtık deneme). Hesap kilitlenmez; başarılı giriş iki sayacı da sıfırlar. TOTP'li hesapta parola adımı sayaçları sıfırlamaz ve her kod denemesi de sayılır; sayaçlar kod doğrulanınca sıfırlanır (K-073). Sayaçlar bellekte tutulur, her biri en çok 512 anahtar alır; tablo dolunca önce süresi geçen, sonra en eski anahtar düşürülür, yeni deneme reddedilmez (K-060) | Sistem engeller (429) |
| PLT-İK-05 | `tdr_user_roles` kaydı olmayan yerel hesap giriş yapamaz. İleti, parola hatasıyla aynıdır | Sistem engeller |
| PLT-İK-06 | Erişim sonu geçmiş hesap giriş yapamaz. Açık oturumu da sonraki istekte reddedilir | Sistem engeller |
| PLT-İK-07 | Parola 12–1024 karakter olmalıdır. PBKDF2-SHA256 ile 600.000 tekrarla saklanır. Yeni parola eskisiyle aynı olamaz | Sistem engeller |
| PLT-İK-08 | Geçici parolalı hesap parolasını değiştirene kadar yalnızca dört yolu çağırabilir | Sistem engeller (403 "Parolanızı değiştirmeniz gerekiyor") |
| PLT-İK-09 | Parola değişince kullanıcının tüm oturumları silinir ve yeni oturum açılır | Sistem otomatik yapar |
| PLT-İK-10 | Oturum, `session.idle_minutes` süresince hiç istek gelmezse veya açılışından bu yana `session.max_hours` dolarsa kapanır. Son etkinlik zamanı en çok dakikada bir yazılır. Kapanan oturum silinir, denetim izine "Oturum süresi doldu" (`LOGOUT`) yazılır ve tarayıcı giriş sayfasına "oturumunuz kapandı" iletisiyle döner. Entra oturumu ayrıca belirteç bitişi ve 1 saatle sınırlıdır; hangisi önce dolarsa oturum o zaman kapanır (K-062) | Politika parametresi (`session.idle_minutes` 30 dakika, 5–480; `session.max_hours` 12 saat, 1–12; Yönetici değiştirir) |
| PLT-İK-10a | Yerel modda kullanıcı sol alttaki **Parola** düğmesiyle kendi parolasını değiştirir. Mevcut parola, parola geçmişi (`auth.password_history`) ve en az 12 karakter kuralı geçerlidir. Değişiklik kullanıcının diğer oturumlarını kapatır (PLT-İK-09). Entra modunda düğme görünmez | Sistem engeller / otomatik yapar |
| PLT-İK-10b | Giriş, parola ve Entra dönüş sayfaları uygulamanın adını (`TEDARIK_APP_NAME`, varsayılan "GRC Platformu") ve alt başlığını ("Yönetişim, risk, uyum, denetim ve tedarikçi yönetimi") taşır | Sistem otomatik yapar |
| PLT-İK-10c | Yerel modda ikinci etken TOTP'dir (RFC 6238: HMAC-SHA1, 30 saniye, 6 hane). `auth.local_mfa` değerleri: `off` (kimse kod vermez, kurulum kapalı; kayıtlı TOTP'ler silinmez), `optional` (varsayılan; kullanıcı kendisi açar, açan kullanıcı girişte kod verir), `required` (TOTP'si olmayan yerel hesap parola adımından sonra kurulum sayfasına yönlenir ve kurmadan başka yol kullanamaz; Yönetici dahil). Entra, `dev`, MCP ve toplayıcı anahtarı hiçbir değerde etkilenmez. `required` yalnızca sır saklama anahtarı (`TEDARIK_SECRET_KEY_FILE`) yapılandırılmışsa kaydedilir (K-073) | Politika parametresi (`auth.local_mfa`, varsayılan `optional`; Yönetici gerekçeyle değiştirir) |
| PLT-İK-10d | TOTP sırrı 160 bittir, `secretbox` ile şifreli saklanır ve yalnızca kurulumda bir kez gösterilir: dörtlü gruplar, `otpauth://` adresi ve QR kodu (yayıncı `TEDARIK_APP_NAME`). Hiçbir uç nokta, liste, iz veya tekrar koruması önbelleği sırrı döndürmez; Yönetici de göremez. Kurulum, uygulamadaki ilk kodla onaylanınca açılır. Anahtar yoksa kurulum 503 ile durur | Sistem engeller / otomatik yapar |
| PLT-İK-10e | Kullanıcı sol alttaki **İki adım** düğmesiyle kurar (mevcut parola ister) veya kapatır (politika `required` değilse; mevcut parola ve geçerli kod ister). Kurulum ve kapatma denemeleri kişi başına 5 dakikada 8'dir. Yönetici Kullanıcılar ekranında başka bir yerel hesabın kaydını en az 10 karakterlik gerekçeyle sıfırlar; hesabın açık oturumları ve bekleyen girişleri silinir. Tek Yöneticinin kurtarma yolu sunucuda `python -m tedarik.bootstrap reset-mfa KULLANICI --force` komutudur. Açma, kapatma ve sıfırlama denetim izine yazılır | Sistem engeller / otomatik yapar |
| PLT-İK-11 | Entra uygulama rolleri şu öncelik sırasıyla sistem rolüne çevrilir: `KS.TDR.Admin`, `KS.TDR.SupplierManager`, `KS.TDR.UnitUser`, `KS.TDR.Auditor`, `KS.TDR.Compliance` (K-054), `KS.TDR.Viewer`. İlk eşleşen rol alınır. Rolsüz belirteç reddedilir (K-012) | Sistem engeller |
| PLT-İK-12 | Entra girişinde yapılandırılmış kimlik doğrulama bağlamı (`c1`–`c99`) `acrs` talebinde yoksa giriş reddedilir. MFA şartını bu bağlama Entra koşullu erişimi bağlar | Sistem engeller (bağlam) / Prosedürel (MFA politikası Entra'dadır) |
| PLT-İK-13 | Entra hesabı yalnızca değişmez kiracı ve nesne kimliğiyle eşleşir. Kullanıcı adı `entra:<kiracı>:<nesne>` olur. E-posta veya ad ile eşleştirme yapılmaz. Devre dışı hesap girişte reddedilir | Sistem otomatik yapar / engeller |
| PLT-İK-13a | Entra girişinde hesabın e-postası boşsa, doğrulanmış kimlik belirtecindeki `email` talebi (yoksa e-posta biçimindeki `preferred_username`) yazılır. Yöneticinin yazdığı adres değişmez; adres başka bir hesapta varsa yazılmaz. Denetim izine "E-posta Entra ID kimlik belirtecinden alındı" düşer (K-062) | Sistem otomatik yapar |
| PLT-İK-14 | Aynı Entra kullanıcısının başka uygulama rolüyle açılmış oturumları yeni girişte silinir | Sistem otomatik yapar |
| PLT-İK-15 | Oturumla yapılan her yazma isteğinde `Origin` başlığı uygulama adresiyle aynı olmalıdır. Birden çok `Origin` başlığı reddedilir | Sistem engeller (403) |
| PLT-İK-16 | Oturum çerezi HttpOnly ve SameSite=Strict'tir. Entra modunda veya `COOKIE_SECURE` açıkken Secure olur ve `__Host-` önekini taşır | Sistem otomatik yapar |
| PLT-İK-17 | MCP anahtarı en az 32 karakterdir ve tek kaynaktan verilir (değişken veya dosya). Yanlış anahtar oturuma düşmeden reddedilir | Sistem engeller |
| PLT-İK-18 | Entra modunda yerel giriş ve parola değiştirme 403 döner | Sistem engeller |
| PLT-İK-19 | İlk Yönetici yalnızca yerel modda, sunucuda komut satırıyla açılır. Denetim izine `BOOTSTRAP` yazılır | Prosedürel / Sistem otomatik yapar |

### Kabuller
- `PLT-KB-01` Kurumsal kimlikte doğrulama ve MFA Entra ID'ye devredilir. Platform yalnızca uygulama rolünü ve kimlik doğrulama bağlamı talebini doğrular (K-012, K-024).
- `PLT-KB-02` Kimlik tabloları (`users`, `auth_sessions`, `entra_subjects`) öneksizdir ve önceki platformla aynı yapıdadır. Rol, birim ve erişim atamaları `tdr_` önekli ayrı tablolardadır (K-013).
- `PLT-KB-03` `KS.GRC.*` rolleri bu platformda yetki vermez; yalnızca `KS.TDR.*` rolleri geçerlidir (K-012).
- `PLT-KB-04` Yerel mod ile Entra modu birlikte çalışmaz. Entra modunda yerel parola yolu kapalıdır, yerel modda Entra yolu kapalıdır (K-024).
- `PLT-KB-05` Entra kullanıcısının rolü kalıcı olarak saklanmaz. Rol her girişte belirteçten gelir ve oturum kaydında (`app_role`) tutulur.
- `PLT-KB-36` Yerel modda ikinci etken yalnızca TOTP'dir; SMS, e-posta kodu, kurtarma kodu ve donanım anahtarı (WebAuthn) yoktur. Telefonunu kaybeden kullanıcının kurtarma yolu Yöneticinin sıfırlamasıdır (K-073).

### Varsayımlar
- `PLT-V-01` Kurum Entra uygulama kaydında atamayı zorunlu tutar ve her kişiye tek bir `KS.TDR.*` rolü atar. Geçersizse: birden çok rolü olan kişi öncelik sırasındaki en yüksek rolü sessizce alır, rol denetimi yalnızca platformun ret sayfasına kalır.
- `PLT-V-02` Kurumun koşullu erişim politikası, seçilen kimlik doğrulama bağlamına MFA şartını bağlar. Geçersizse: platform bağlam talebini görür ama giriş MFA olmadan kabul edilir.
- `PLT-V-03` Uygulama tek süreç olarak çalışır, ya da deneme sınırının süreç başına tutulması kabul edilmiştir. Geçersizse: birden çok süreçte izin verilen deneme sayısı süreç sayısıyla çarpılır; yeniden başlatma sayaçları sıfırlar.
- `PLT-V-04` Önde TLS'i sonlandıran tek bir ters vekil vardır ve `TEDARIK_TRUST_PROXY` yalnızca bu durumda açıktır. Geçersizse: vekil güvenilmiyorsa tüm kullanıcılar aynı adres kovasına düşer; güveniliyorsa istemci sahte `X-Forwarded-For` ile sınırı aşar.
- `PLT-V-05` Yerel modda geçici parola kullanıcıya platform dışı güvenli bir kanalla iletilir. Geçersizse: parola süresiz geçerli olduğu için (PLT-AN-04) ele geçirilen geçici parola hesabı açar.
- `PLT-V-25` Sunucunun saati NTP ile eşitlenir, kullanıcının telefonunun saati otomatik ayarlıdır. Geçersizse: 30 saniyeyi aşan saat kaymasında doğru kod reddedilir ve kullanıcı giriş yapamaz.

### İstisnalar ve hata durumları
"Oturumunuz uzun süre işlem yapılmadığı veya en uzun oturum süresi dolduğu için kapandı. Yeniden oturum açın." (giriş sayfası, süresi dolan oturumdan dönüşte). "Kullanıcı adı veya parola yanlış" (401). Yanlış parolada, olmayan kullanıcıda ve rolsüz hesapta aynı ileti döner; hesabın var olup olmadığı açığa çıkmaz. "Hesabınızın erişim süresi doldu; yöneticinize başvurun" (401). "Çok fazla giriş denemesi; daha sonra tekrar deneyin" (429). İkinci adımda: "Doğrulama kodu yanlış veya daha önce kullanılmış" (401; hak bitince "deneme hakkı bitti, kullanıcı adı ve parolayla yeniden giriş yapın" eki), "Doğrulama süresi doldu veya geçersiz; kullanıcı adı ve parolayla yeniden giriş yapın" (401). "İki adımlı doğrulamayı kurmanız gerekiyor" (403, `required` politikasında kurulumdan önce). Sır saklama anahtarı yoksa kurulum 503 "İki adımlı doğrulama kurulamıyor: sunucuda sır saklama anahtarı yapılandırılmamış…" döner. Anahtar değişmiş ve kayıtlı sır çözülemiyorsa giriş 503 "Doğrulama kodu denetlenemiyor… Yöneticinizden iki adımlı doğrulamanızı sıfırlamasını isteyin" döner. "Kurum hesabınızla giriş yapın" (403, Entra modunda yerel giriş). "Parolalar Entra ID üzerinden yönetilir" (403). "Mevcut parola yanlış" (403), "Yeni parola eski paroladan farklı olmalı", "Parola en az 12 karakter olmalı" (400). "Güvenlik doğrulaması başarısız" (403, köken uyuşmazlığı), "Geçersiz istek boyutu". Entra reddi: rol yoksa, bağlam eksikse veya akış tekrar oynatılmışsa giriş reddedilir. Ret sayfası kullanıcıdan yöneticiye uygulama rolünü ve MFA politikasını kontrol ettirmesini ister. Kimlik hizmetine ulaşılamazsa 503 "Kurumsal oturum hizmeti geçici olarak kullanılamıyor" döner. Farklı bir adresle girişte "Kurumsal uygulama adresini kullanın" iletisi çıkar. Unutulan parolanın kullanıcı tarafında geri dönüş yolu yoktur; Yönetici geçici parola verir (1.2).

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
| --- | --- | --- | --- |
| Kullanıcı hesabı (`users`) | Kişinin kimliği | `username`, `display_name`, `email` (tekil), `password_hash`, `must_change_password`, `is_active`, `last_login_at` | Değişebilir; kod yok |
| Oturum (`auth_sessions`) | Açık oturum | `token_hash`, `user_id`, `created_at`, `last_seen_at` (son etkinlik, K-062), `expires_at`, `auth_scope`, `app_role` | Silinerek kapanır; kod yok |
| Entra kimliği (`entra_subjects`) | Entra nesnesi ile hesap eşlemesi | `tenant`, `oid`, `user_id` (tekil) | Değişebilir; kod yok |
| İki adımlı doğrulama (`tdr_user_totp`) | Yerel hesabın TOTP kaydı | `user_id` (tekil), `status` (`pending`, `active`), `secret_sealed` (şifreli sır; API'ye dönmez), `last_step` (son kabul edilen adım, tekrar koruması), `created_at`, `enabled_at` | Kapatma ve sıfırlamada silinir; geçmiş denetim izindedir. API'si yoktur, veri taşıma dökümüne girmez; kod yok |
| Bekleyen giriş (`tdr_login_challenges`) | Parola adımı geçmiş, kod bekleyen giriş | `token_hash` (belirtecin özeti), `user_id`, `attempts`, `created_at`, `expires_at` (5 dakika) | Kullanılınca, süresi dolunca veya 5 yanlış kodda silinir; kod yok |

### Kontroller, izlenebilirlik ve raporlama
Denetim izine şu kimlik olayları yazılır: giriş (`LOGIN`; açıklamada yöntem ve istemci adresi: "Parola ile giriş", "Parola ve doğrulama kodu (TOTP) ile giriş" veya Entra ID), başarısız giriş (`LOGIN_FAILED`, nedeniyle; yanlış, kullanılmış veya süresi dolmuş doğrulama kodu dahil), çıkış (`LOGOUT`; K-048), parola değişikliği (`PASSWORD`), geçici parola verme (`RESET_PASSWORD`), ilk Yönetici (`BOOTSTRAP`). İki adımlı doğrulamada: kurulumun başlaması (`MFA_SETUP`), açılması (`MFA_ENABLE`), kullanıcının kapatması (`MFA_DISABLE`) ve Yönetici ya da sunucu komutuyla sıfırlanması (`MFA_RESET`, gerekçe ve önceki durumla; K-073). Süresi dolan oturum `LOGOUT` olarak "Oturum süresi doldu: …" açıklamasıyla yazılır (K-062). TOTP sırrı ize yazılmaz. Son giriş zamanı (`last_login_at`) Platform Erişim Gözden Geçirmesinde "Uzun süredir giriş yok" ve "Hiç giriş yapmadı" işaretlerinin kaynağıdır (1.2). Güvenlik başlıkları her yanıtta gönderilir: içerik türü koklama yasağı, önbellek yasağı, çerçeve yasağı, yönlendiren bilgisi yasağı, izin politikası, güvenli bağlantıda HSTS ve betik ile stil özetli sıkı içerik güvenlik politikası (K-010).

### Diğer süreçlerle bağ ve entegrasyon
Entra bağlantısı Yönetim → Entegrasyonlar ekranında tanımlanır ve sınanır (1.5). Ayar kurulum dosyasıyla verildiyse arayüzden değiştirilemez. MCP anahtarıyla gelen isteklerin hangi kaynağa yazabileceği 1.2'de, MCP sözleşmesi 1.5'te anlatılır. Toplayıcı kimliği yalnızca katalog yollarına girer (bkz. Bölüm 09).

### Açık noktalar ve öneriler
- `PLT-AN-01` **[Risk]** Başarılı ve başarısız giriş ile çıkış denetim izine yazılmaz; yalnızca son giriş zamanı tutulur. Bu durum ISO/IEC 27001 A.8.15 Kayıt tutma beklentisini karşılamaz. Öneri: `LOGIN`, `LOGIN_FAILED`, `LOGOUT` olaylarını denetim izine yazın. Başarısız girişte kullanıcı adını ve kaynak adresi kaydedin. **Giderildi (2026-12-07):** Parolayla ve Entra ID ile başarılı giriş `LOGIN`, başarısız giriş `LOGIN_FAILED` (var olmayan kullanıcı adı "(bilinmeyen kullanıcı)" olarak), çıkış `LOGOUT` olarak denetim izine yazılır; açıklamada giriş yöntemi ve istemci adresi bulunur (K-048).
- `PLT-AN-02` **[Çelişki]** Başlarken kılavuzu "üst üste hatalı parola denemesi hesabı kısa süreliğine kilitler" der. Kod ise hesabı değil (adres, kullanıcı adı) çiftini sınırlar ve sayacı bellekte tutar. Ayrıca 512 anahtarlık tablo dolunca yeni anahtar reddedilir ve bu süre boyunca kimse giriş yapamaz. Öneri: kılavuz metnini düzeltin. Tablo dolduğunda en eski girdiyi düşürün. Kullanıcı başına adresten bağımsız ikinci bir sınır ekleyin. **Giderildi (2026-12-08):** Kılavuz "hesap kilitlenmez; 5 dakikada adres ve kullanıcı adı başına 8, kullanıcı adı başına tüm adreslerden 30 deneme" der. Kodda ikinci, kullanıcı adı başına sınır eklendi (dağıtık deneme); başarılı giriş iki sayacı da sıfırlar. Tablo dolduğunda yeni anahtar artık reddedilmez, önce süresi geçen sonra en eski anahtar düşürülür; tablo dolunca kimsenin giriş yapamaması önlendi (PLT-İK-04, K-060 md. 1). Test: `tests/test_bolum01_05_celiski.py` (GirisSiniri).
- `PLT-AN-03` **[Eksik]** Hareketsizlik zaman aşımı yoktur. Yerel oturum 12 saat açık kalır ve süre kodda sabittir. Öneri: `session.idle_minutes` ve `session.max_hours` politika parametreleri tanımlayın. **Giderildi (2026-12-08):** İki yeni politika parametresi var: `session.idle_minutes` (hareketsizlik, 30 dakika, 5–480) ve `session.max_hours` (en uzun oturum, 12 saat, 1–12). Süre dolan oturum silinir, denetim izine "Oturum süresi doldu" yazılır ve tarayıcı giriş sayfasına "oturumunuz kapandı" iletisiyle döner (PLT-İK-10, K-062 md. 1). Test: `tests/test_bolum01_eksik.py` (Oturum).
- `PLT-AN-04` **[Risk]** Geçici parolanın geçerlilik süresi yoktur ve değiştirilene kadar tekrar tekrar kullanılabilir. Başlarken kılavuzu ise "geçici parola bir kez kullanılır" der. Parola politikası yalnızca uzunluk denetler; parola geçmişi ve sızmış parola listesi denetimi yoktur. Öneri: geçici parolaya süre koyun (ör. 72 saat). Son birkaç parolanın tekrarını reddedin. Kılavuzu koda uydurun. **Giderildi (2026-12-07):** Geçici parola `auth.temp_password_hours` (varsayılan 72) saat geçerlidir; süresi dolan parolayla giriş reddedilir ve izde nedeniyle görünür. Yeni parola son `auth.password_history` (varsayılan 5) paroladan biri olamaz. Kılavuz koda uyduruldu. Karar öncesi verilmiş geçici parolalar kullanıcı listesinde "süresiz geçici parola" olarak işaretlenir. Sızmış parola listesi denetimi kapsam dışıdır (K-049).
- `PLT-AN-05` **[Eksik]** Kullanıcının kendi isteğiyle parola değiştireceği bir menü veya düğme yoktur. "Parola belirle" sayfası yalnızca zorunlu değişiklikte açılır. Buna karşın Kullanıcılar ekranındaki ret iletisi "Parola değiştir ekranı"na yönlendirir. Öneri: yerel modda kullanıcı menüsüne "Parola değiştir" ekleyin. **Giderildi (2026-12-08):** Yerel modda sol alttaki **Parola** düğmesi parola değiştirme sayfasını açar. Sayfada mevcut parola istenir ve "Vazgeç ve geri dön" bağlantısı vardır. Parola geçmişi ve 12 karakter kuralı geçerlidir; değişiklik diğer oturumları kapatır (PLT-İK-10a, K-062 md. 2).
- `PLT-AN-06` **[Karar bekliyor]** Yerel modda çok etkenli doğrulama yoktur. Öneri: üretimde yalnızca Entra modunu kabul edin veya yerel moda TOTP ekleyin. Hangisi seçilirse `docs/KARARLAR.md`'ye yazın. **Giderildi (2026-12-09):** Yerel moda isteğe bağlı TOTP ikinci etkeni eklendi: kullanıcı sol alttaki **İki adım** düğmesiyle kurar, TOTP'si açık hesap girişte parolanın ardından 6 haneli kod verir. Yönetici, Politika Parametreleri'ndeki `auth.local_mfa` ile ikinci etkeni kapatabilir (`off`) veya bütün yerel hesaplarda zorunlu kılabilir (`required`). "Yalnızca Entra" ile "TOTP'li yerel mod" arasındaki seçim kurumda kalır: Entra için kurulumda `TEDARIK_AUTH_MODE=entra` seçilir, yerel modda üretim için `required` önerilir (K-073 md. 2, 9). Erişim gözden geçirmesi, ikinci etkeni olmayan yerel hesabı "İkinci etken yok (yerel hesap)" ile işaretler (K-076 md. 3). Kurum kararı (K-077 md. 4): yerel hesaplarda ikinci etken zorunlu değildir (`optional`); Entra ID bağlantısından sonra `TEDARIK_AUTH_MODE=entra` ile yerel giriş kapanır.
- `PLT-AN-07` **[Eksik]** Giriş sayfasının sekme başlığı "Tedarik • Giriş", alt başlığı "Tedarikçi, angajman, performans ve risk yönetimi"dir. Uygulama ise "GRC Platformu" adını taşır. Öneri: adları birleştirin. **Giderildi (2026-12-08):** Giriş, parola ve Entra dönüş sayfaları uygulamanın adını (`TEDARIK_APP_NAME`, varsayılan "GRC Platformu") ve "Yönetişim, risk, uyum, denetim ve tedarikçi yönetimi" alt başlığını taşır (PLT-İK-10b, K-062 md. 3).

## 1.2 Kullanıcı ve rol yönetimi, birim kapsamı

- **Amaç.** Her kimliğin hangi kaydı okuyup yazabileceğini rol, yetki seviyesi ve birim kapsamıyla belirlemek. Platform erişimini dönemsel ve kanıtlı biçimde gözden geçirmek.
- **Kapsam.** Dahil: beş sistem rolü ve yetki seviyeleri; kaynak başına okuma ve yazma kuralı; Rol ve Yetki Matrisi; Kullanıcılar ekranı: hesap açma, rol, birim, erişim sonu, dış denetçi, devre dışı bırakma, geçici parola; birim kapsamı; makine kimlikleri; görev ayrılığı kurallarının listesi; Platform Erişim Gözden Geçirmesi (K-042). Hariç: diğer sistemlerin erişim gözden geçirmesi (bkz. Bölüm 05); toplayıcı anahtarının yaşam döngüsü (bkz. Bölüm 09); her görev ayrılığı kuralının ayrıntısı (ilgili bölüm).
- **Dayanak.** ISO/IEC 27001 A.5.3 Görevler ayrılığı, A.5.15 Erişim kontrolü, A.5.18 Erişim hakları, A.8.2 Ayrıcalıklı erişim hakları. Kararlar: K-004, K-012, K-035, K-042.
- **Tetikleyiciler.** Yeni personel veya dış denetçi ihtiyacı. Görev ya da birim değişikliği, ayrılma. Gözden geçirme sıklığının dolması: `platform_access.review_months` 6 ay, `platform_access.privileged_review_months` 3 ay. Unutulan parola.
- **Girdiler / çıktılar.** Girdi: kullanıcı adı, görünen ad, rol, birimler, erişim sonu, dış denetçi işareti ve atanacak denetimler. Entra modunda rol belirteçten gelir. Çıktı: hesap ve atama kayıtları, bir kez gösterilen geçici parola, denetim izi. Gözden geçirme çıktısı: karar kayıtları ve kontrole bağlı CSV kanıtı.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
| --- | --- | --- |
| Yönetici | Hesap açar ve değiştirir; geçici parola verir; birim ve erişim süresi atar; Platform Erişim Gözden Geçirmesini başlatır, kararları uygular ve tamamlar | Seviye 4 (`admin`). Kendi hesabını devre dışı bırakamaz, süreli veya dış denetçi yapamaz, kendi parolasını sıfırlayamaz |
| Tedarikçi Yöneticisi | Tedarikçi, risk ve uyum kayıtlarını yönetir. Hesap yönetmez | Seviye 3 (`manage`) |
| Birim Kullanıcısı | Atandığı birimin kayıtlarına yazar | Seviye 2 (`write`). Kapsamlı kaynaklarda yalnızca kendi birimi |
| Denetçi | Rol ve Yetki Matrisini görür. Platform erişim gözden geçireni olarak atanabilir | Seviye 1 (okuma) ve kaynakların rol listesiyle verdiği ek yazma |
| Görüntüleyici | Okur | Seviye 1; hiçbir kaynağa yazmaz |
| Dış denetçi (Denetçi rolünde süreli hesap; ayrı rol değildir) | Yalnızca kendisine atanan denetimlerin kayıtlarını görür | Denetim yolları dışındaki her yol 403'tür. Atanmamış denetim 404 "Denetim bulunamadı" döner |
| Gözden geçiren (kayıt düzeyinde görev) | Platform erişim gözden geçirmesinde hesaplar için karar verir | Gözden geçirme kaydında adı yazan, etkin, iç Yönetici veya Denetçi |
| MCP anahtarı (makine) | Dış MCP uygulaması adına okur ve sınırlı yazar | Seviye 0; yalnızca kaynakta `machine` = `r` veya `rw` ise |
| Toplayıcı anahtarı (makine) | Katalog gönderir | Diğer her kaynakta 403 "Toplayıcı anahtarı yalnızca katalog gönderebilir" |

Yetki seviyeleri: okuma (`read`) 1, Görüntüleyici, Denetçi ve üstü; yazma (`write`) 2, Birim Kullanıcısı ve üstü; yönetme (`manage`) 3, Tedarikçi Yöneticisi ve Yönetici; yönetim (`admin`) 4, yalnızca Yönetici.

Kaynak, seviye yerine rol listesi (`write_roles`) de tanımlayabilir. Örneğin bazı güvence kayıtlarını Yönetici ve Denetçi yazar. Okuması kısıtlı kaynaklar `read_roles` ile tanımlanır: bildirim kutusu, denetim izi, platform erişim kayıtları, kişisel veri ihlalleri, ilgili kişi başvuruları ve CMDB senkron çalıştırmaları.

Rol ve Yetki Matrisi koddan hesaplanır. Tüm modüller açıkken (iş akışı ve kaynak bulma dahil) 132 kaynak için sonuç şöyledir:

| Rol | Okur | Yazar | Birimine yazar | Yalnızca ekler | Yazamaz |
| --- | --- | --- | --- | --- | --- |
| Yönetici | 132 | 109 | 0 | 11 | 12 |
| Tedarikçi Yöneticisi | 129 | 75 | 0 | 9 | 48 |
| Birim Kullanıcısı | 125 | 1 | 27 | 2 | 102 |
| Denetçi | 131 | 15 | 0 | 1 | 116 |
| Görüntüleyici | 125 | 0 | 0 | 0 | 132 |

- Yazma yolları: 90 kaynak kayıt formuyla, 19 kaynak iş akışıyla yazılır; 11'i değiştirilemez, 12'si sistem kaydıdır.
- MCP erişimi: 23 kaynakta okuma, 4 kaynakta okuma-yazma vardır. Okuma-yazma kaynakları SLA ölçümleri, performans olayları, KRİ değerleri ve kayıp olaylarıdır.

### Süreç akışı
```mermaid
flowchart TD
  A{"Giriş modu entra mı?"} -->|Hayır| B["Yönetici: + Kullanıcı ile hesap açar, rol ve birim seçer"]
  B --> C["Sistem: geçici parolayı bir kez gösterir"]
  C --> D["Yönetici: parolayı güvenli kanalla iletir"]
  A -->|Evet| E["Kurum kimlik yöneticisi: Entra'da KS.TDR rolü atar"]
  E --> F["Sistem: ilk girişte hesabı nesne kimliğiyle açar"]
  D --> G["Yönetici: birim, erişim sonu, dış denetçi ve denetim atar"]
  F --> G
  G --> H{"Dış denetçi mi?"}
  H -->|Evet| I["Sistem: erişim sonu zorunlu; yalnızca atanan denetimler görünür"]
  H -->|Hayır| J["Kullanıcı: rolüne ve birimine göre çalışır"]
  I --> J
  J --> K["Sistem: her istekte rol, seviye ve birim kapsamını denetler"]
  K --> L["Sistem: gözden geçirme zamanı gelince Yöneticilere bildirir"]
  L --> M["Yönetici: Platform Erişim Gözden Geçirmesi açar ve başlatır"]
  M --> N["Gözden geçiren: her hesap için karar verir"]
  N --> O{"Değiştir veya devre dışı kararı var mı?"}
  O -->|Evet| P["Yönetici: kararı uygular ve not yazar"]
  O -->|Hayır| Q["Gözden geçiren veya Yönetici: tamamlar"]
  P --> Q
  Q --> R["Sistem: CSV sonucu kanıt olarak kontrole bağlar"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
| --- | --- | --- | --- |
| 1 | Yönetici | Kullanıcılar ekranında "+ Kullanıcı" ile hesap açar (yalnızca yerel mod) | Kullanıcı adı 3–60 karakter olmalı (harf, rakam, `.`, `_`, `-`) ve tekil olmalıdır. Geçici parola üretilir ve yanıtta bir kez gösterilir. `must_change_password` açılır. Denetim izine `CREATE users` yazılır |
| 2 | Kurum kimlik yöneticisi | Entra modunda uygulama rolünü atar | Hesap ilk girişte açılır. Bu modda arayüzden hesap açma ve rol değiştirme 403'tür |
| 3 | Yönetici | Rol, birimler, e-posta, erişim sonu, dış denetçi ve denetim atamasını değiştirir | Birim listesi tümüyle yeniden yazılır. Erişim sonu `YYYY-AA-GG` biçiminde olmalıdır. Dış denetçinin erişim sonu zorunludur. Seçilen denetimler var olmalıdır. Denetim izine `UPDATE users` yazılır |
| 4 | Yönetici | "Hesap aktif" işaretini kaldırır | Kendi hesabı engellenir. Hesabın oturumları hemen silinir |
| 5 | Yönetici | "Geçici parola ver" der | Entra hesabında ve kendi hesabında reddedilir. Yeni geçici parola üretilir, oturumlar silinir, hesap yeniden etkin yapılır. Denetim izine `RESET_PASSWORD` yazılır |
| 5a | Yönetici | Yerel hesabın formunda "İki adımı sıfırla" der (telefon kayboldu veya değişti) | Entra hesabında ve kendi hesabında reddedilir; gerekçe en az 10 karakterdir. TOTP kaydı silinir, hesabın oturumları ve bekleyen girişleri kapanır. Denetim izine `MFA_RESET` gerekçeyle yazılır. Kullanıcılar listesinin "Tür" sütunu her yerel hesap için "Parola + iki adım", "Parola (iki adım kurulumu yarım)" veya "Yalnızca parola" gösterir (K-073) |
| 6 | Sistem | Her yazma isteğinde yetkiyi denetler | Önce rol veya seviye denetlenir, ardından kaynakta tanımlıysa birim kapsamı. Okuma yetkisi olmayan kayıt 404 döner |
| 7 | Yönetici, Denetçi | Rol ve Yetki Matrisini görür, CSV indirir | Dış denetçi bu ekranı göremez. İndirme denetim izine `EXPORT role_matrix` olarak yazılır |
| 8 | Sistem | Gözden geçirme vadesini izler | Vadesi gelen kapsam için Yöneticilere, son tarihi geçen açık gözden geçirme için gözden geçirene bildirim gider |
| 9 | Yönetici | Gözden geçirme kaydı açar: kapsam, gözden geçiren, son tarih, kanıtın bağlanacağı kontrol | Gözden geçiren etkin, iç Yönetici veya Denetçi olmalıdır. Kayda PEG kodu verilir |
| 10 | Yönetici | "Başlat" der | Kapsamdaki etkin hesapların erişimi o anki hâliyle dondurulur ve risk işaretleri hesaplanır. Her kaleme girişteki ikinci etken de yazılır: "TOTP", "Yok" veya "Entra ID". Güncel erişim görünümünde ve CSV'lerde "İkinci etken" sütunu vardır (K-073). Gözden geçirene bildirim gider |
| 11 | Gözden geçiren veya Yönetici | Her hesap için "Uygun", "Değiştirilsin" veya "Devre dışı bırakılsın" kararı verir | Kişi kendi hesabına karar veremez. Son iki karar açıklama ister. İşaretsiz hesaplar toplu "Uygun" yapılabilir |
| 12 | Yönetici | Değiştir veya devre dışı kararını uygular | Kendi hesabına ilişkin kararı başka bir Yönetici uygular. Devre dışı kararında hesap kapanır ve oturumları silinir. Değiştir kararında değişiklik kullanıcı formunda yapılır ve not zorunludur. Uygulanan karar değişmez |
| 13 | Gözden geçiren veya Yönetici | "Tamamla" der | Karar bekleyen hesap kalmamalıdır. Sonuç CSV olarak "gizli" kanıta dönüşür ve seçilen kontrole bağlanır (GRC modülü açıksa). Denetim izine `COMPLETE` yazılır |

### Durumlar ve geçişler
Kullanıcı hesabı:

```mermaid
stateDiagram-v2
  state "Geçici parolalı" as temp
  state "Etkin" as active
  state "Devre dışı" as disabled
  state "Erişim süresi dolmuş" as expired
  [*] --> temp : Yönetici hesap açar
  temp --> active : Kullanıcı parolasını değiştirir
  active --> temp : Yönetici geçici parola verir
  active --> disabled : Yönetici hesabı pasifler
  disabled --> active : Yönetici hesabı etkinleştirir
  disabled --> temp : Yönetici geçici parola verir
  active --> expired : Erişim sonu geçer
  expired --> active : Yönetici erişim sonunu uzatır
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
| --- | --- | --- | --- |
| Geçici parolalı | Hesap açılmış veya parolası sıfırlanmış | Yönetici | Yalnızca parola değiştirme yolları açıktır |
| Etkin ("Hesap aktif") | Normal kullanım | Kullanıcı (parola değişikliği) veya Yönetici | Rol kaydı ve erişim süresi geçerli olmalıdır |
| Devre dışı | Giriş kapalı | Yönetici; Platform Erişim Gözden Geçirmesinde uygulanan karar | Kişi kendi hesabını kapatamaz. Geçici parola verme hesabı yeniden açar |
| Erişim süresi dolmuş | Erişim sonu bugünden önce | Sistem (tarih) | Erişim sonu uzatılınca hesap tekrar açılır |

Platform erişim gözden geçirmesi (`tdr_platform_access_reviews`):

```mermaid
stateDiagram-v2
  state "Taslak" as draft
  state "Gözden geçiriliyor" as open
  state "Tamamlandı" as completed
  [*] --> draft : Yönetici oluşturur
  draft --> open : Yönetici başlatır
  open --> completed : Gözden geçiren veya Yönetici tamamlar
  completed --> [*]
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
| --- | --- | --- | --- |
| Taslak | Kapsam ve gözden geçiren belirleniyor | Yönetici | Kapsamda etkin hesap olmalıdır |
| Gözden geçiriliyor | Hesap kararları veriliyor | Yönetici başlatır | Yalnızca son tarih ve açıklama değişebilir |
| Tamamlandı | Sonuç kanıta dönüştü | Gözden geçiren veya Yönetici | "Karar bekliyor" durumunda hesap kalmamalıdır |

Hesap kararları şunlardır: "Karar bekliyor", "Uygun", "Değiştirilsin", "Devre dışı bırakılsın". Son ikisi uygulanınca "Uygulandı" işaretini alır ve değişmez.

### İş kuralları
| No | Kural | Uygulama |
| --- | --- | --- |
| PLT-İK-20 | Her hesabın tek bir sistem rolü vardır: yerel modda `tdr_user_roles`, Entra modunda belirteç | Sistem engeller |
| PLT-İK-21 | Okuma için seviye 1 ve kaynakta tanımlıysa okuma rol listesi gerekir. Yazma için kaynağın rol listesi, yoksa seviyesi geçerlidir | Sistem engeller ("Bu işlem için yetkiniz yok", "Bu kaydı görüntüleme yetkiniz yok") |
| PLT-İK-22 | Birim Kullanıcısı kapsamlı kaynakta yalnızca atandığı birimin kaydına yazar; `unit_scope.descendants` açıksa atandığı birimlerin bütün alt birimlerinin (Birimler ekranındaki Üst birim zinciri) kaydına da yazar. Güncellemede hem eski hem yeni kayıt denetlenir; kayıt kapsam dışı birime taşınamaz. Hiyerarşide döngü olsa da her birim bir kez sayılır (K-075) | Sistem engeller ("Yalnızca kendi biriminizin kayıtlarını değiştirebilirsiniz"; hiyerarşi açıkken "... biriminizin ve alt birimlerinin ..."); Politika parametresi (`unit_scope.descendants`, false) |
| PLT-İK-23 | Okuma kurum geneli açıktır: birim kapsamı okumayı sınırlamaz (GRC şeffaflığı). Hassas veri ayrı satır kurallarıyla korunur: kısıtlı kanıt, korumalı doküman ve gizli müşteri riski (`risk.confidential_companies`, Bölüm 04 RSK-İK-108b). Yazma kapsamı varsayılan olarak üst-alt birim ilişkisini izlemez; kurum `unit_scope.descendants` ile açar (K-075) | Kurum kararı (K-075 md. 3); Politika parametresi (`unit_scope.descendants`, false) |
| PLT-İK-24 | Onay ve karar gibi işlemler makine anahtarıyla yapılamaz | Sistem engeller ("Bu işlem yalnızca kullanıcı oturumuyla yapılabilir") |
| PLT-İK-25 | MCP anahtarı yalnızca `machine` izni olan kaynakta okur (`r`) veya yazar (`rw`) | Sistem engeller ("MCP anahtarı bu işleme yetkili değil") |
| PLT-İK-25a | MCP anahtarının açtığı kayıp olayı ve performans olayı kaynağı "MCP" olarak işaretlenir; MCP anahtarı yalnızca kaynağı MCP olan kaydı günceller, kullanıcı kaydını değiştiremez. Kullanıcılar her kaydı düzenler (K-060; MCP sözleşmesi) | Sistem engeller (403) |
| PLT-İK-26 | Dış denetçinin erişim sonu zorunludur. Dış denetçi yalnızca denetim, bulgu, kanıt, test, kanıt talebi, çalışma kâğıdı, sertifika, standart, madde ve kontrol yollarını ve kullanım kılavuzunu okur; yalnızca çıkış ve parola değiştirme yazar | Sistem engeller ("Dış denetçi hesabı bu işleme yetkili değil") |
| PLT-İK-27 | Yönetici kendi hesabını devre dışı bırakamaz, süreli veya dış denetçi yapamaz, kendi parolasını sıfırlayamaz | Sistem engeller |
| PLT-İK-28 | Hesap devre dışı bırakılınca, parola sıfırlanınca veya erişim sonu geçmiş bir tarihe çekilince açık oturumlar silinir | Sistem otomatik yapar |
| PLT-İK-29 | Rol ve Yetki Matrisini yalnızca Yönetici ve iç Denetçi görür. Matris yetki vermez | Sistem engeller |
| PLT-İK-30 | Platform erişim gözden geçirme sıklığı tüm hesaplar için 6 ay, ayrıcalıklı hesaplar için 3 aydır. Tüm hesaplar gözden geçirmesi ayrıcalıklı gözden geçirmeyi de karşılar | Politika parametresi (`platform_access.review_months` 6, `platform_access.privileged_review_months` 3; 1–24; Yönetici değiştirir) |
| PLT-İK-31 | Risk işaretleri: "Süresi geçmiş ama aktif", "Rol atanmamış", "Uzun süredir giriş yok", "Hiç giriş yapmadı" (14 gün), "Geçici parola değiştirilmedi" (7 gün), "İkinci etken yok (yerel hesap)" (yalnızca yerel girişte, K-076), "Birim Kullanıcısı, birim yok", süresi yaklaşan (30 gün), ayrıcalıklı, dış denetçi | Sistem uyarır / işaretler. Eşikler politika parametresidir: `platform_access.dormant_days` 90 (1–730); `platform_access.flag_days` hiç giriş yapmadı 14, geçici parola 7, erişim sonu yaklaşıyor 30 gün (1–365) |
| PLT-İK-31a | Erişim sonu `platform_access.flag_days.expiring` gün içine giren etkin hesap için kullanıcıya "Platform erişiminiz … tarihinde sona eriyor" ve öteki Yöneticilere "Erişim süresi doluyor: …" hatırlatması gider. Hatırlatma erişim sonu tarihi başına bir kez yazılır; tarih değişirse yeniden gider. Günlük hatırlatma işinde çalışır (olay `platform_access.expiring`, K-062) | Sistem uyarır |
| PLT-İK-32 | Kişi kendi hesabı hakkında karar veremez. Kendi hesabına ilişkin kararı başka Yönetici uygular | Sistem engeller |
| PLT-İK-33 | "Değiştirilsin" ve "Devre dışı bırakılsın" kararları açıklama ister. Toplu "Uygun" yalnızca işaretsiz hesaplara uygulanır | Sistem engeller |
| PLT-İK-34 | Değişikliğin kendisi kullanıcı formunda yapılır; uygulama kaydı yalnızca not tutar | Prosedürel |
| PLT-İK-35 | Görev ayrılığı kuralları modüllerde uygulanır ve matriste dayanaklarıyla listelenir (aşağıda) | Sistem engeller (ilgili bölüm) |

Matriste listelenen görev ayrılığı kuralları: bulguda risk kabulünü yalnızca Yönetici verir, DÖF sahibi kendi aksiyonunu doğrulayamaz, denetim planını hazırlayan onaylayamaz (bkz. Bölüm 06); istisnayı talep eden veya sahibi onaylayamaz, erişim gözden geçirmesinde kişi kendi erişimine karar veremez (bkz. Bölüm 05); risk iştahı istisnasını başka bir yönetici onaylar (bkz. Bölüm 04); dokümanı hazırlayan onaylayamaz (bkz. Bölüm 08); BİA veya planı hazırlayan ya da sahibi onaylayamaz (bkz. Bölüm 07); sözlük terimini öneren ve veri talebini talep eden onaylayamaz, toplayıcı anahtarı bir kez gösterilir (bkz. Bölüm 09); VKED'i hazırlayan onaylayamaz (bkz. Bölüm 10).

### Kabuller
- `PLT-KB-06` Yetki iki katmanlıdır. Seviye (okuma 1, yazma 2, yönetme 3, yönetim 4) ile kaynak başına rol listesi birlikte kullanılır ve her ikisi de `Resource` tanımında durur (K-004).
- `PLT-KB-07` Rol ve Yetki Matrisi elle tutulmaz; çalışan koddan hesaplanır, her sürümde günceldir ve denetime kanıt olarak sunulur (K-035).
- `PLT-KB-08` Dış denetçi ayrı bir rol değildir. Denetçi rolüne süre ve denetim ataması eklenerek tanımlanır.
- `PLT-KB-09` Birim kapsamı yalnızca Birim Kullanıcısının yazmasını sınırlar; bütün roller bütün birimlerin kayıtlarını okur.
- `PLT-KB-10` Platform erişim gözden geçirmesi, diğer sistemlerin erişim gözden geçirmesinden ayrı bir modüldür. Hesaplara bağlı olduğu için veri taşıma dökümüne girmez (K-042, K-037).
- `PLT-KB-11` Tek bir MCP anahtarı vardır ve kurulum dosyasından okunur. İzni kaynak başına `machine` alanıyla daraltılır (K-008).

### Varsayımlar
- `PLT-V-06` Kayıt düzeyindeki görev alanlarına (sahip, gözden geçiren vb.) kullanıcının kullanıcı adı veya görünen adı yazılır. Geçersizse: İşlerim, bildirim ve görev ayrılığı denetimi o kişiyle eşleşmez.
- `PLT-V-07` En az iki etkin Yönetici vardır. Geçersizse: tek Yönetici kendi hesabına ilişkin gözden geçirme kararını uygulatamaz; hesabını kaybederse kurtarma yalnızca sunucu komutuyla yapılır.
- `PLT-V-08` Birim Kullanıcısının yalnızca kendi birimine yazması, okuma kısıtı olmadan yeterlidir. Geçersizse: birimler arası gizlilik gereken kurumda her kullanıcı diğer birimlerin riskini ve bulgusunu görür.

### İstisnalar ve hata durumları
Hesap oluşturma: "Bu kullanıcı adı zaten kullanılıyor" (409). "Kullanıcı adı 3–60 karakter (harf, rakam, . _ -) olmalı". Entra modunda "Kullanıcı atamalarını Entra ID üzerinden yapın" (403). Rol değiştirme: Entra hesabında "Kurumsal kullanıcının rolü Entra uygulama rolüyle verilir" (403). Hesabın kendisiyle ilgili engeller: "Kendi hesabınızı devre dışı bırakamazsınız". "Kendi hesabınızı süreli veya dış denetçi yapamazsınız". "Kendi parolanızı Parola değiştir ekranından değiştirin". Erişim süresi ve denetim ataması: "Erişim sonu YYYY-AA-GG olmalı". "Dış denetçi hesabı süreli olmalı (erişim sonu tarihi)". "Bulunamayan denetim seçildi". Platform erişim gözden geçirmesi: "Gözden geçiren, Yönetici veya Denetçi rolünde etkin bir iç kullanıcı olmalı". "Bu kapsamda gözden geçirilecek etkin hesap yok". "Kararı atanan gözden geçiren verir". "Kendi hesabınız hakkında karar veremezsiniz". "Uygulanmış karar değiştirilemez". "N hesapta karar bekleniyor". "Yapılan değişikliği kısaca yazın". Yetkisiz okuma 404 döner; kaydın varlığı açığa çıkmaz.

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
| --- | --- | --- | --- |
| Rol ataması (`tdr_user_roles`) | Yerel hesabın sistem rolü | `user_id` (tekil), `role`, `assigned_by`, `assigned_at` | Değişebilir; kod yok |
| Birim ataması (`tdr_user_units`) | Birim Kullanıcısının birimleri | `user_id`, `org_unit_id` (çift tekil) | Değişebilir |
| Erişim süresi (`tdr_user_access`) | Süreli hesap ve dış denetçi | `expires_on`, `external`, `note`, `updated_by` | Değişebilir |
| Dış denetçi ataması (`tdr_user_audits`) | Dış denetçinin göreceği denetimler | `user_id`, `audit_id` | Değişebilir |
| Birimler (`tdr_org_units`) | Kurum birimleri | `code`, `name`, `parent_id`, `manager`, `active` | Değişebilir; BRM |
| Platform Erişim Gözden Geçirmeleri (`tdr_platform_access_reviews`) | Dönemsel gözden geçirme | `scope`, `reviewer`, `due_date`, `status`, `control_id`, `evidence_id`, `summary` | Değişebilir; PEG (yıllık) |
| Hesap kararları (`tdr_platform_access_items`) | Başlatma anındaki hesap görüntüsü ve karar | `username`, `account_kind`, `role`, `units`, `expires_on`, `external`, `last_login_at`, `flags`, `decision`, `comment`, `decided_by`, `applied`, `apply_note` | Uygulanınca değişmez |

### Kontroller, izlenebilirlik ve raporlama
Kullanıcı ve atama değişiklikleri denetim izine istek gövdesiyle yazılır. Kayıtlı yöntemler: `CREATE users`, `UPDATE users`, `RESET_PASSWORD`. Rol ve Yetki Matrisi rol başına kullanıcıları da gösterir; Entra modunda bu, son oturumdaki uygulama rolüdür. CSV indirme izlenir. Platform erişim gözden geçirmesinin sonucu değiştirilemez kanıt dosyasıdır ve bir kontrole bağlanır. Bu kanıt kontrol testine girdi olur (bkz. Bölüm 05). Kayıtlar Yönetici ve iç Denetçiye açıktır. Gözden geçirme zamanı ve gecikmesi bildirimle izlenir (`platform_access.review`) ve İşlerim ile GRC Takvimi'nde görünür (1.7).

### Diğer süreçlerle bağ ve entegrasyon
Birimler (`tdr_org_units`) ve şirketler ana verinin parçasıdır (bkz. Bölüm 02). Gözden geçirme kanıtı GRC kanıt kütüphanesine yazılır (bkz. Bölüm 05, Bölüm 06). Diğer sistemlerin erişim gözden geçirmesi ve ServiceNow görevi bkz. Bölüm 05. Entra modunda rol yönetimi kurumun kimlik sistemindedir; platform yalnızca sonucu okur.

### Açık noktalar ve öneriler
- `PLT-AN-08` **[Risk]** Son etkin Yöneticinin rolünün düşürülmesini veya devre dışı bırakılmasını engelleyen kural yoktur; Yönetici kendi rolünü de düşürebilir. Yönetici ve Tedarikçi Yöneticisi rolü tek kişinin işlemiyle verilir. Öneri: "en az bir etkin Yönetici" kuralı ekleyin. Ayrıcalıklı rol atamasında ikinci Yöneticinin onayını veya en azından diğer Yöneticilere bildirimi zorunlu kılın. **Giderildi (2026-12-07):** Yönetici kendi rolünü değiştiremez. Son etkin Yöneticinin rolü düşürülemez, hesabı kapatılamaz. Yönetici veya Tedarikçi Yöneticisi rolü verildiğinde işlemi yapan dışındaki tüm Yöneticilere bildirim gider (`user.privileged_role`). İkinci Yönetici onayı yerine bildirim seçildi (K-047).
- `PLT-AN-09` **[Risk]** "Geçici parola ver" işlemi devre dışı hesabı yeniden etkinleştirir. Ekran ve Yönetici kılavuzu bunu söylemez. Bu yüzden gözden geçirmede "Devre dışı bırakılsın" kararı uygulanmış bir hesap tek düğmeyle geri açılabilir. Öneri: parola sıfırlama etkinlik durumunu değiştirmesin. Hesabı yeniden açma ayrı ve gerekçeli bir işlem olsun. **Giderildi (2026-12-07):** Devre dışı hesaba geçici parola verilmez; parola sıfırlama etkinlik durumunu değiştirmez. Yeniden etkinleştirme ayrı bir işlemdir ve gerekçe ister (en az 10 karakter); gerekçe denetim izine yazılır. Ekran ve Yönetici kılavuzu güncellendi (K-047).
- `PLT-AN-10` **[Karar bekliyor]** Birim kapsamı okumayı sınırlamaz ve birim hiyerarşisini (`parent_id`) izlemez. Kodda bu bilinçli bir kabul gibi çalışır ama karar kaydı yoktur. Öneri: okuma kapsamı ve üst birim yetkisi için `docs/KARARLAR.md`'ye karar yazın. Gerekirse hiyerarşik kapsam seçeneği ekleyin. **Giderildi (2026-12-09):** Okumanın kurum geneli açık olduğu karar olarak yazıldı; hassas veri kısıtlı kanıt, korumalı doküman ve gizli müşteri riski kurallarıyla korunur. Hiyerarşik yazma kapsamı isteğe bağlıdır: `unit_scope.descendants` (varsayılan kapalı, bugünkü davranış) açılınca Birim Kullanıcısı alt birimlerin kayıtlarına da yazar; seçim kurumundur ve Politika Parametreleri'nden değiştirilir. (K-075 md. 3).
- `PLT-AN-11` **[Çelişki]** Kayıp olayları (`loss_events`, OLY) `write` seviyesindedir ama birim kapsamı tanımlamaz. Birim Kullanıcısı her birimin kayıp olayına yazabilir; bu durum proje kuralına aykırıdır. Öneri: `scope` ekleyin (bkz. Bölüm 04). **Giderildi (2026-12-08):** Kayıp olayının birim kapsamı Ö8'de eklenmişti (K-053, RSK-AN-41); bu madde açık listede kalmıştı. Ayrıca MCP anahtarı yalnızca kendi açtığı kayıp olayını günceller (PLT-İK-25a, K-060). Test: `tests/test_bolum04_riskler.py`, `tests/test_bolum01_05_celiski.py` (MakineKayipOlayi).
- `PLT-AN-12` **[Risk]** "Değiştirilsin" kararını uygularken sistem yalnızca not alır; rol veya birimin gerçekten değiştiğini doğrulamaz. Öneri: uygulama anında hesabın güncel rolünü ve birimini karar anındaki görüntüyle karşılaştırın. Fark yoksa uyarın. **Giderildi (2026-12-07):** "Değiştirilsin" kalemi uygulandı işaretlenirken hesabın şu anki rolü, birimi, dış denetçi işareti, erişim sonu ve etkinliği gözden geçirme başlangıcındaki görüntüyle karşılaştırılır (K-051). Fark yoksa işaret reddedilir. Değişiklik Entra ID gibi platform dışında yapıldıysa kullanıcı bunu kutuyla belirtir ve kalem "doğrulanmadı" olarak kaydedilir. Bulunan farklar kalemde, denetim izinde ve CSV dışa aktarımında görünür.
- `PLT-AN-13` **[Eksik]** "Hiç giriş yapmadı" (14 gün), "Geçici parola değiştirilmedi" (7 gün) ve süresi yaklaşan (30 gün) eşikleri kodda sabittir. Öneri: `policies` tablosuna taşıyın. **Giderildi (2026-12-08):** Eşikler `platform_access.flag_days` parametresindedir (hiç giriş yapmadı 14, geçici parola 7, erişim sonu yaklaşıyor 30 gün; 1–365) (PLT-İK-31, K-062 md. 4).
- `PLT-AN-14` **[Eksik]** Erişim sonu yaklaşan hesap için ne Yöneticiye ne kullanıcıya otomatik bildirim gider; durum yalnızca gözden geçirmede işaretlenir. Öneri: erişim sonundan önce hatırlatma olayı ekleyin. **Giderildi (2026-12-08):** Yeni olay `platform_access.expiring`. Erişim sonu eşik içine giren etkin hesap için kullanıcıya ve öteki Yöneticilere, erişim sonu tarihi başına bir kez hatırlatma gider. Hatırlatma günlük hatırlatma işinde çalışır (PLT-İK-31a, K-062 md. 5).

## 1.3 Ortak kayıt kuralları

- **Amaç.** Tüm modüllerde kaydın aynı kurallarla yazılmasını sağlamak. Kod, doğrulama, yetki, denetim izi ve değiştirilemezlik açısından kayıtların bütünlüğünü ve izlenebilirliğini korumak.
- **Kapsam.** Dahil: `Resource` tanımı ve genel liste, okuma, ekleme, güncelleme uç noktaları; alan doğrulama ve normalleştirme; sunucuda kod üretimi; birim kapsamı denetimi; denetim izi; değiştirilemez kayıtlar ve silme yasağı; tekrar koruması; eşzamanlılık davranışı; hata iletileri; şema eşitleme. Hariç: modüllere özgü kurallar (`before_save` içerikleri) ve iş akışı tanımları (ilgili bölümler).
- **Dayanak.** ISO/IEC 27001 A.8.15 Kayıt tutma, A.5.33 Kayıtların korunması; ISO 9001 md. 7.5.3 Dokümante edilmiş bilginin kontrolü. Kararlar: K-003, K-004, K-009, K-010, K-011, K-017.
- **Tetikleyiciler.** Bir kullanıcının veya makinenin kayıt eklemesi ya da güncellemesi; içe aktarım (1.6); periyodik işlerin sistem kimliğiyle yazması (1.8).
- **Girdiler / çıktılar.** Girdi: JSON nesnesi gövdesi; isteğe bağlı olarak `idempotency_key`. Çıktı: kayıt (yeni kimlik ve sunucunun ürettiği kod), denetim izi satırı, Türkçe hata iletisi veya saklanan yanıt.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
| --- | --- | --- |
| Tüm yazabilen roller ve MCP anahtarı | Kayıt ekler ve günceller | Kaynağın yazma kuralı (1.2) |
| Yönetici, Tedarikçi Yöneticisi, Denetçi | Denetim İzi ekranını okur | `audit_log` okuma rol listesi |
| Sistem (periyodik iş, `SYSTEM` kimliği) | Otomatik kayıt üretir | Kod içinden yazar; denetim izine sistem kimliğiyle düşer |
| Geliştirici (platform dışı) | Yeni kaynak ve kuralı `Resource` ve `before_save` ile ekler | Kod değişikliği; şema açılışta eşitlenir |

### Süreç akışı
```mermaid
flowchart TD
  A["Kullanıcı: kaydı kaydeder"] --> B["Sistem: kimliği ve yol kısıtlarını denetler"]
  B --> C{"Gövde JSON nesnesi ve boyut sınırında mı?"}
  C -->|Hayır| X1["Sistem: 400 veya 413 döner"]
  C -->|Evet| D{"Oturumla yazmada köken uyuşuyor mu?"}
  D -->|Hayır| X2["Sistem: 403 döner"]
  D -->|Evet| E{"İşlem anahtarı daha önce kullanıldı mı?"}
  E -->|"Aynı istek"| R["Sistem: saklanan yanıtı döndürür"]
  E -->|"Farklı istek"| X3["Sistem: 409 döner"]
  E -->|"Hayır veya anahtar yok"| F["Sistem: rol ve seviye yetkisini denetler"]
  F --> G["Sistem: sunucu alanı gönderildiyse reddeder"]
  G --> H["Sistem: kod üretir, alanları temizler ve doğrular"]
  H --> I["Sistem: modül kurallarını ve birim kapsamını uygular"]
  I --> J["Sistem: kaydı yazar ve denetim izine ekler"]
  J --> K{"Hata oluştu mu?"}
  K -->|Evet| X4["Sistem: işlemi geri alır, Türkçe ileti döner"]
  K -->|Hayır| L["Sistem: işlemi onaylar, yanıtı döndürür"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
| --- | --- | --- | --- |
| 1 | Kullanıcı veya makine | POST (ekleme) veya PATCH (güncelleme) gönderir | Gövde JSON nesnesi olmalıdır ("JSON gövdesi gerekli", "JSON nesnesi gerekli"). Boyut sınırı aşılırsa 413 döner |
| 2 | Sistem | Tekrar korumasını uygular | POST'ta `idempotency_key` varsa 8–160 karakterlik biçimi denetler ve kilit alır. Aynı anahtar ve aynı istek gelirse saklanan yanıtı `replayed` işaretiyle döndürür; farklı istekse 409 döner |
| 3 | Sistem | Yetkiyi denetler | Rol listesi veya seviye denetlenir (1.2). Güncellemede kaydın okunabilirliği de denetlenir |
| 4 | Sistem | Sunucu alanlarını korur | Salt okunur alan gönderilirse "Bu alanlar sunucu tarafından yazılır: …" (400). Kodlu kaynakta `code` gönderilirse de bu ileti döner |
| 5 | Sistem | Kodu üretir | `ÖNEK-0001` veya dönemsel kayıtta `ÖNEK-YYYY-0001`. Sayaç `tdr_sequences` içinde, kilit altında artar; ilk kullanımda var olan en büyük numaradan devam eder |
| 6 | Sistem | Alanları normalleştirir ve doğrular | Metin kırpılır, boş metin boş değer olur. Tür ve sınırlar denetlenir. Bilinmeyen alan, seçenek dışı değer veya eksik zorunlu alan reddedilir |
| 7 | Sistem | Modül kuralını ve kapsamı uygular | `before_save` kancası (bölümlerde anlatılır), ardından birim kapsamı. Sonra yazma ve `after_insert` gelir |
| 8 | Sistem | Denetim izine yazar | Aktör, kimlik türü, yöntem, nesne türü ve kimliği, açıklama ve değişiklik gövdesi yazılır; sırlar maskelenir |
| 9 | Sistem | İşlemi kapatır | Başarıda onaylar, hatada tümünü geri alır; tek istek tek veritabanı işlemidir |

### İş kuralları
| No | Kural | Uygulama |
| --- | --- | --- |
| PLT-İK-36 | Kodu olan her iş kaydının kodu sunucuda üretilir. API'den veya arayüzden kod alınmaz; içe aktarımda kod yalnızca var olan kaydı bulmak için okunur (K-017) | Sistem engeller / otomatik yapar |
| PLT-İK-37 | Kod biçimi ana veride `ÖNEK-0001`, dönemsel kayıtta (denetim, bulgu, DÖF, kanıt, tatbikat vb.) `ÖNEK-YYYY-0001` olur. Kod bir kez verilir ve değişmez. Dokümanın kodu ayrı kalıpla üretilir (bkz. Bölüm 08) | Sistem otomatik yapar |
| PLT-İK-38 | Silme uç noktası yoktur. Sunucu yalnızca GET, POST ve PATCH işler. Kayıt durum alanıyla kapatılır (K-009) | Sistem engeller |
| PLT-İK-39 | Değiştirilemez olarak tanımlanan 35 tabloda güncelleme ve silme veritabanı tetikleyicisiyle reddedilir | Sistem engeller (409 "Bu kayıt değiştirilemez ve silinemez (denetim kanıtı)") |
| PLT-İK-40 | Her yazma denetim izine düşer. `content_base64`, `password`, `current_password`, `new_password` ve `api_key` alanları "gizlendi" olarak maskelenir. Açıklama 600 karakterde kesilir; 20.000 karakteri aşan değişiklik gövdesi yerine yalnızca alan adları yazılır | Sistem otomatik yapar |
| PLT-İK-41 | Denetim izi yalnızca listelenir; Yönetici, Tedarikçi Yöneticisi ve Denetçi okur. İzde değişikliğin yeni değerleri vardır, eski değerler yoktur | Sistem engeller / otomatik yapar |
| PLT-İK-42 | Alan sınırları: metin en çok 20.000 karakter; tamsayı ±2^62; ondalık en çok 10^15; para (`DECIMAL`) 2 haneye yuvarlanır; tarih `YYYY-AA-GG`; zaman damgası saat dilimli girilir ve UTC'ye saniye hassasiyetinde çevrilir | Sistem engeller |
| PLT-İK-43 | Bilinmeyen alan, seçenek dışı değer ve eksik zorunlu alan kaydı reddeder | Sistem engeller |
| PLT-İK-44 | Okuma yetkisi olmayan kayda doğrudan erişim ve güncelleme 404 döner | Sistem engeller |
| PLT-İK-45 | Liste varsayılan 200, en çok 1000 satır döner. Süzgeçler: eşitlik, `__gte`, `__lte`, `__ne`, `__in` (en çok 1000 değer), `__null`. Arama Türkçe harf katlamalıdır (`tdr_fold`) | Sistem otomatik yapar |
| PLT-İK-46 | Güncelleme isteği `If-Match` başlığında kaydın okunduğu andaki `updated_at` değerini taşıyabilir; hiç güncellenmemiş kayıtta (`updated_at` boş) değer `none` olur. Kayıt o andan sonra değişmişse güncelleme yapılmaz; sürüm denetimi alan doğrulamasından önce yapılır. Arayüzdeki kayıt formu başlığı her zaman gönderir. Başlıksız API isteğinde son yazan kazanır. Zaman damgası saniye duyarlıdır (K-062) | Sistem engeller (409 "Kayıt siz düzenlerken başka biri tarafından değiştirildi; sayfayı yenileyip değişikliği yeniden yapın") |
| PLT-İK-47 | Tekrar koruma anahtarı kullanıcıya bağlıdır. Aynı kullanıcı aynı istekle yeniden gelirse ilk yanıt döner; farklı istekle veya başka kimlikle gelirse reddedilir. Yalnızca nesne yanıtları 24 saat saklanır; gizli alanlar saklanmaz (K-045) | Sistem otomatik yapar / engeller |
| PLT-İK-47a | Arayüz, süren bir isteği (aynı yöntem, adres, gövde) ikinci kez göndermez. POST isteğine işlem anahtarı ekler. Aynı istek 10 saniye içinde yinelenirse aynı anahtarla gider ve sunucu ilk yanıtı döndürür; çift tıklama çift kayıt üretmez (K-062) | Sistem otomatik yapar |
| PLT-İK-48 | Her istek tek veritabanı işlemidir. PostgreSQL'de sorgu süresi 30 saniyeyle sınırlıdır | Sistem otomatik yapar |
| PLT-İK-49 | Açılışta şema bildirimsel tanımla eşitlenir. Boş bırakılabilir yeni sütun kendiliğinden eklenir; zorunlu veya tekil yeni sütun açık göç gerektirir. Sürümlü göçler `tdr_schema_migrations` içinde tutulur | Sistem otomatik yapar / engeller |

Kod önekleri (61 kaynak):

| Alan | Önekler |
| --- | --- |
| Ana veri ve firma | FRM firma, ANG angajman, SOZ sözleşme, URN katalog kalemi, TIP tedarikçi türü, BRM birim, SRK şirket |
| Risk | RSK risk, RIF risk aksiyonu, RIS risk iştahı, RKT risk kataloğu, KRI gösterge, RDD risk döngüsü (yıllık), ROD RCSA kampanyası, OLY kayıp olayı (yıllık) |
| Kontrol ve uyum | KTL kontrol, KHD kontrol hedefi, KGR kontrol görevi (yıllık), IST istisna (yıllık), ERG erişim gözden geçirme (yıllık), YKM yükümlülük, OKB okundu beyanı kampanyası |
| Denetim ve güvence | DPL denetim planı, DEV denetim evreni, SRT sertifika; yıllık: DNT denetim, CKG çalışma kâğıdı, KTT kanıt talebi, KNT kanıt, BLG bulgu, DOF DÖF |
| Platform | PEG platform erişim gözden geçirmesi (yıllık) |
| İş sürekliliği | BIA, BSP plan, TAT tatbikat (yıllık), KRZ kriz (yıllık) |
| Süreç, doküman, CMDB | SRC süreç, SKT süreç kategorisi, SGC süreç akışı, DOK doküman (ayrı kalıp), KLS klasör, CI yapılandırma öğesi |
| Performans ve anket | SLA, KRT değerlendirme kriteri, KMP anket kampanyası, SAB anket şablonu |
| Veri yönetişimi | VA alan, VK kaynak, TRM terim, TKB kayıt kümesi, VKK kalite kuralı, AKS soy işi, TPL toplayıcı, YZS yapay zekâ sistemi |
| Kişisel veri | IF işleme faaliyeti, VKED, SS saklama kuralı; yıllık: VT veri talebi, IHL ihlal, IKB ilgili kişi başvurusu, IMH imha çalıştırması |

Değiştirilemez tablolar (35) şunlardır: denetim izi; denetim planı geçmişi, denetim düzeltmeleri ve rapor sürümleri; bulgu geçmişi; risk değerlendirmeleri ve risk kararları; KRİ değerleri; nicel risk çalıştırmaları; kontrol testleri ve test kanıtları; kanıt dosyaları ve içerikleri; doküman dosyaları, içerikleri, sürümleri ve olayları; kriz günlüğü; içe aktarım satırları; iş akışı geçmişi; mevzuat değerlendirme geçmişi; SLA ölçüm düzeltmeleri; zamanlanmış iş çalıştırmaları; CMDB senkron çalıştırmaları; katalog içe aktarımları ve değişiklikleri; toplayıcı ve soy olayları; kalite profilleri, sonuçları ve tablo istatistikleri; terim sürümleri; yapay zekâ sınıflandırmaları; veri yönetişimi gösterge anlık görüntüleri; sağlık puanı anlık görüntüleri (K-062). Tekrar koruma kayıtları değiştirilemez değildir; 24 saatlik önbellektir (K-045).

### Kabuller
- `PLT-KB-12` Hiçbir uç nokta kayıt silmez; kapatma durum alanıyla yapılır. Kişisel verinin silinmesi veya anonimleştirilmesi ayrı ele alınır (K-009, bkz. Bölüm 10).
- `PLT-KB-13` Kayıt kodu insan müdahalesine kapalıdır. Dış tanımlayıcılar kod sayılmaz: standart referansı, madde numarası, politika parametresi anahtarı (K-017).
- `PLT-KB-14` Değiştirilemezlik uygulama katmanında değil veritabanı tetikleyicisiyle sağlanır. Tetikleyiciyi açılıştaki eşitleme kurar (K-009).
- `PLT-KB-15` Tablolar `tdr_` önekini, uç noktalar `/api/tdr` ad alanını kullanır. Kimlik tabloları bunun tek istisnasıdır (K-003, K-013).
- `PLT-KB-16` Kod iki veritabanında aynı çalışır: üretimde PostgreSQL, geliştirmede SQLite (K-011).
- `PLT-KB-17` Beklenmeyen hata kullanıcıya ayrıntı sızdırmaz; "Beklenmeyen işlem hatası" döner ve ayrıntı sunucu günlüğüne yazılır.

### Varsayımlar
- `PLT-V-09` Aynı kaydın aynı anda iki kişi tarafından düzenlenmesi seyrektir. Geçersizse: son kaydeden öncekinin değişikliğini uyarı olmadan ezer; denetim izinde iki güncelleme görünür ama ilkinin kaybolduğu anlaşılmaz.
- `PLT-V-10` Sunucu saati doğrudur ve sunucu tarihi kurum takvimiyle aynı günü gösterir. Geçersizse: yıllık kodlar yılbaşı çevresinde yanlış yıla yazılır; tarih karşılaştırmalı kurallar bir gün kayar.
- `PLT-V-11` İstemciler tekrar koruma anahtarını rastgele ve kişiye özel üretir. Geçersizse: tahmin edilebilir anahtar başka kullanıcının saklanan yanıtını döndürebilir (PLT-AN-15).

### İstisnalar ve hata durumları
| Durum | HTTP | İleti |
| --- | --- | --- |
| Kayıt yok veya okuma yetkisi yok | 404 | "Bulunamadı" veya kaynağa özgü ileti |
| Yetki yok | 403 | "Bu işlem için yetkiniz yok" ve benzerleri |
| İş kuralı çakışması | 409 | Kurala özgü ileti |
| Tekillik, yabancı anahtar ihlali veya değiştirilemez kayda yazma | 409 | "Kayıt çakışması veya geçersiz ilişki" |
| Eksik alan | 400 | "Eksik veya geçersiz alan: …" |
| Doğrulama hatası | 400 | Kuralın Türkçe iletisi (350 karakterde kesilir) |
| Beklenmeyen hata | 500 | "Beklenmeyen işlem hatası" |

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
| --- | --- | --- | --- |
| Denetim İzi (`tdr_audit_log`) | Her yazmanın kaydı | `occurred_at`, `actor`, `auth_type`, `method`, `object_type`, `object_id`, `description`, `changes_json` | Değişmez; kod yok |
| Sayaçlar (`tdr_sequences`) | Kod sayaçları | ad, son değer | Sistem tablosu |
| Tekrar koruma (`tdr_idempotency`) | Saklanan yanıtlar | anahtar özeti (kullanıcıya bağlı), rota, istek özeti, yanıt | Önbellek; 24 saat sonra silinir (K-045) |
| Şema göçleri (`tdr_schema_migrations`) | Uygulanan sürümlü göçler | sürüm, karar | Sistem tablosu |

### Kontroller, izlenebilirlik ve raporlama
Denetim İzi ekranı (Yönetim menüsü) kayıtları listeler; genel liste süzgeçleri (alan eşitliği, tarih aralığı) kullanılabilir. Kullanılan yöntem kodları şunlardır: `CREATE`, `UPDATE`, `IMPORT`, `EXPORT`, `LINK`, `DECIDE`, `DOWNLOAD`, `PASSWORD`, `RESET_PASSWORD`, `TEST`, `SEND`, `AI`, `BOOTSTRAP`, `GENERATE`, `LAUNCH`, `REMEDIATE`, `COMPLETE`. Değiştirilemez kayıtlar kanıt bütünlüğünü sağlar. Düzeltme, eski kaydı değiştirerek değil yeni kayıtla yapılır. Kod sayacı kilit altında arttığı için eşzamanlı eklemede aynı kod üretilmez.

### Diğer süreçlerle bağ ve entegrasyon
Bütün bölümlerin kayıtları bu hattan geçer. Bölümlerdeki iş kuralları bu hattın `before_save`, iş akışı ve özel uç nokta adımlarında çalışır. İçe aktarım her satırda aynı ekleme ve güncelleme işlevini kullanır (1.6). MCP uygulaması aynı genel uç noktalara yazar; denetim izinde kimlik türü `api_key` olarak görünür (1.5).

### Açık noktalar ve öneriler
- `PLT-AN-15` **[Risk]** Tekrar koruması saklanan yanıtı rotanın yetki denetiminden önce döndürür ve anahtarı kullanıcıya bağlamaz. Anahtarı ve istek gövdesini bilen başka bir kimlik ilk yanıtı alabilir. Kullanıcı açma veya parola sıfırlama yanıtında bu yanıt geçici parolayı da içerir. Kayıtlar değiştirilemez olduğu için hiç silinmez. Öneri: anahtarı kullanıcı ve rota ile birleştirin; yanıtı yetki denetiminden sonra döndürün; gizli alanları saklamayın; saklama süresi tanımlayın. **Giderildi (2026-12-07):** Tekrar koruması kullanıcıya bağlı ve 24 saatlik bir önbellek oldu (K-045, göç 7). Başka kimlik aynı anahtarla 409 alır. Gizli alanlar (geçici parola, anahtar) saklanmaz; tekrar yanıtında `secrets_withheld` işareti döner.
- `PLT-AN-16` **[Eksik]** Güncellemede iyimser eşzamanlılık denetimi yoktur. Öneri: `updated_at` veya sürüm alanıyla koşullu güncelleme yapın ve uyuşmazlıkta 409 "Kayıt siz düzenlerken değişti" döndürün. **Giderildi (2026-12-08):** Güncelleme isteği `If-Match` başlığında kaydın okunduğu andaki `updated_at` değerini taşır. Kayıt arada değişmişse 409 "Kayıt siz düzenlerken başka biri tarafından değiştirildi; …" döner. Arayüzdeki kayıt formu başlığı her zaman gönderir; başlıksız API istemcisinin davranışı değişmez (PLT-İK-46, K-062 md. 8).
- `PLT-AN-17` **[Risk]** Denetim izi güncellemede yalnızca gönderilen yeni değerleri tutar; önceki değerler yoktur. Neyin neyden neye değiştiği izden çıkarılamaz. Öneri: değişen alanların önceki değerlerini de yazın. **Giderildi (2026-12-07):** Genel güncelleme ve kullanıcı değişikliği izine değişen alanların önceki değerleri de yazılır (`önceki` / `yeni`); gizli alanlar maskelenir (K-048).
- `PLT-AN-18` **[Eksik]** Değiştirilemez kayda güncelleme denemesinde kullanıcı tetikleyicinin "Bu kayıt değiştirilemez ve silinemez (denetim kanıtı)" iletisini değil, genel "Kayıt çakışması veya geçersiz ilişki" iletisini görür. Öneri: tetikleyici iletisini 409 yanıtına taşıyın. **Giderildi (2026-12-08):** Tetikleyici iletisi Ö3'te 409 yanıtına taşınmıştı: "Bu kayıt değiştirilemez ve silinemez (denetim kanıtı)". Bunu artık bir test denetler (PLT-İK-39, K-062 md. 10).
- `PLT-AN-19` **[Eksik]** Arayüz POST isteklerinde tekrar koruma anahtarı göndermez. Çift tıklama veya ağ yinelemesi çift kayıt üretebilir. Öneri: kayıt ve karar düğmelerinde istemci anahtar üretsin. **Giderildi (2026-12-08):** Arayüz, süren bir isteği ikinci kez göndermez. POST isteklerine işlem anahtarı ekler; aynı istek 10 saniye içinde yinelenirse aynı anahtarla gider ve sunucu ilk yanıtı döndürür (PLT-İK-47a, K-062 md. 9).

## 1.4 Politika parametreleri

- **Amaç.** Süreç kurallarındaki süre, eşik ve sıklık değerlerini koddan ayırmak. Yönetici bu değerleri kod değişmeden kuruma göre ayarlar.
- **Kapsam.** Dahil: Politika Parametreleri ekranı (`tdr_policies`), açılıştaki varsayılan değerler, değer doğrulayıcıları ve modüllerin parametreyi okuması. Hariç: parametrenin kullanıldığı iş kuralının ayrıntısı (ilgili bölüm).
- **Dayanak.** K-006 (süreç kuralı parametreleri `policies` tablosunda), K-017 (parametre anahtarı kod değildir), proje kuralı "süreç kuralını koda gömme".
- **Tetikleyiciler.** Kurumun süre veya eşik kararını değiştirmesi; denetim veya mevzuat gereği. Uygulamanın açılışı, eksik varsayılanları ekler.
- **Girdiler / çıktılar.** Girdi: parametre anahtarı ("Parametre"), JSON değer ("Değer (JSON)"), açıklama. Çıktı: modüllerin okuduğu değer; denetim izi.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
| --- | --- | --- |
| Yönetici | Parametre değerini değiştirir, yeni parametre ekler | `admin` seviyesi |
| Diğer roller | Parametreleri görüntüler | Okuma (seviye 1) |
| Sistem | Açılışta eksik varsayılanları ekler; modüller değeri okur | `ON CONFLICT DO NOTHING` ile ekler, var olanı ezmez |

### Süreç akışı
```mermaid
flowchart TD
  A["Sistem: açılışta eksik varsayılan parametreleri ekler"] --> B["Yönetici: Politika Parametreleri ekranında parametreyi açar"]
  B --> C["Yönetici: Değer (JSON) alanını değiştirir"]
  C --> D{"Değer geçerli JSON mı?"}
  D -->|Hayır| X1["Sistem: kaydı reddeder"]
  D -->|Evet| E{"Değer, kodun doğrulayıcısındaki tür ve aralıkta mı?"}
  E -->|Hayır| X2["Sistem: beklenen yapıyı ve aralığı söyleyen iletiyle reddeder"]
  E -->|Evet| R{"Değişiklik gerekçesi en az 10 karakter mi?"}
  R -->|Hayır| X3["Sistem: gerekçe ister"]
  R -->|Evet| DC{"Kod policy.dual_control listesinde mi?"}
  DC -->|Hayır| G["Sistem: kaydeder; önceki değer, yeni değer ve gerekçe denetim izine düşer"]
  DC -->|Evet| PD["Sistem: değeri 'onay bekliyor' olarak saklar; eski değer geçerli kalır"]
  PD --> AP{"Başka bir Yönetici onaylıyor mu?"}
  AP -->|Onaylar| G
  AP -->|Reddeder, gerekçe yazar| RJ["Sistem: öneriyi kaldırır; önerene bildirim gider"]
  G --> H["Modül: sonraki istekte veya periyodik işte yeni değeri okur"]
  H --> I{"Parametre kaydı var mı?"}
  I -->|Hayır| J["Modül: koddaki varsayılanı kullanır"]
  I -->|Evet| K["Modül: kayıttaki değeri kullanır"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
| --- | --- | --- | --- |
| 1 | Sistem | Açılışta varsayılanları yazar | Yalnızca eksik kodu ekler; Yöneticinin değiştirdiği değer korunur |
| 2 | Yönetici | Değeri değiştirir ve "Değişiklik gerekçesi" yazar | Değer geçerli JSON olmalıdır. Her kodun doğrulayıcısı tür ve aralığı denetler. Kişi var olan değeri değiştirirken en az 10 karakterlik gerekçe yazar; kurulum, demo ve göç gibi sistem işlemleri gerekçe istemez |
| 3 | Sistem | Değişikliği kaydeder | `policy.dual_control` listesindeki kodda yeni değer "onay bekliyor" (`pending_value_json`, `pending_reason`, `pending_by`, `pending_at`) olarak saklanır ve eski değer geçerli kalır; diğer kodlarda değer hemen geçerli olur. Denetim izine `UPDATE policies` önceki değer ve gerekçeyle yazılır |
| 3a | İkinci Yönetici | Bekleyen öneriyi onaylar veya reddeder | Öneren kendi önerisini onaylayamaz; yalnızca geri çekebilir. Red gerekçe ister. Karar önerene `policy.change_requested` bildirimiyle iletilir |
| 4 | Modül | Değeri okur | Kayıt yoksa modül kendi varsayılanını kullanır. Değer her kullanımda okunur, önbellek yoktur |

### İş kuralları
| No | Kural | Uygulama |
| --- | --- | --- |
| PLT-İK-50 | Parametre değeri geçerli JSON olmalıdır ("Değer geçerli JSON olmalı (ör. 3 veya {"critical": 6})") | Sistem engeller |
| PLT-İK-51 | Her parametrenin tür ve aralık doğrulayıcısı vardır. Doğrulayıcısız yeni parametre eklenemez; bunu bir test denetler. Mevzuat süreleri yasal üst sınırla sınırlıdır: ihlal bildirimi en çok 72 saat, ilgili kişi başvurusu en çok 30 gün, standart sözleşme bildirimi en çok 5 iş günü, periyodik imha en çok 6 ay (K-062) | Sistem engeller (aşağıdaki tablo) |
| PLT-İK-51a | Kişi (kullanıcı oturumu) var olan bir parametrenin değerini değiştirirken en az 10 karakterlik değişiklik gerekçesi (`change_reason`) yazar. Gerekçe kayıtta ve denetim izinde önceki değerle birlikte durur. Doküman kuralları ekranından yapılan toplu değişiklik de gerekçe ister | Sistem engeller ("Değişiklik gerekçesi en az 10 karakter olmalı") |
| PLT-İK-51b | `policy.dual_control` listesindeki parametrenin yeni değeri ikinci bir Yöneticinin onayıyla geçerli olur. Öneren onaylayamaz; red gerekçe ister. Listenin kendisi her zaman ikinci onaya tabidir. Varsayılan liste: `privacy.notification_hours`, `privacy.subject_request_days`, `privacy.transfer_notice_business_days`, `privacy.holidays` | Politika parametresi (`policy.dual_control`; hangi parametrenin listeye gireceği kurumun seçimidir) |
| PLT-İK-52 | Parametre kaydı yoksa modül koddaki varsayılanı kullanır | Sistem otomatik yapar |
| PLT-İK-53 | Bildirim olay–kanal eşlemesi (`notify.events`) açılışta yazılmaz; Bildirimler ekranında ilk kayıtta oluşur | Sistem otomatik yapar |

Parametre kodları (165): açılışta etkin modüllerin varsayılanları yazılır; `notify.events` Bildirimler ekranında ilk kayıtta oluşur. Her kodun doğrulayıcısı vardır (PLT-İK-51); "Doğrulama" sütunu doğrulayıcının kabul ettiği yapıyı özetler. Bölüm 02–10'daki işlevlerle gelen kodlarda "Anlamı" sütunu parametre ekranındaki açıklamadır; aralık ve izinli değerler kodu kullanan bölümde anlatılır.

| Kod | Anlamı | Varsayılan | Doğrulama | Kullanan |
| --- | --- | --- | --- | --- |
| `access_review.remediation_separation` | true: kaldırma/değiştirme kararını veren kişi 'Uygulandı' işaretini koyamaz; uygulamayı başka bir ikinci hat kullanıcısı teyit eder (KNT-AN-36). | `true` | Mantıksal | Bölüm 05 |
| `access_review.reminder_days` | Erişim gözden geçirmesinin son tarihinden bu kadar gün önce gözden geçirene hatırlatma gider; son tarih geçince haftada bir gözden geçirene ve açana g… | `3` | Tamsayı (aralık kuralda) | Bölüm 05 |
| `access_review.reviewer_roles` | Erişim gözden geçireni olabilecek roller. Gözden geçiren etkin bir iç kullanıcı olmalıdır; dış denetçi hiçbir zaman olamaz (KNT-AN-35). | `["ADMIN", "SUPPLIER_MANAGER", "UNIT_USER", "AUDITOR", "CO…` | Liste (bilinen değerler) | Bölüm 05 |
| `action.verification_requires_test` | Bu öncelikteki düzeltici faaliyetin etkinliği yalnızca başarılı yeniden test sonucu seçilerek doğrulanır (DNT-AN-32). Boş liste: test bağı isteğe bağl… | `[]` | Liste (bilinen değerler) | Bölüm 06 |
| `ai.act_timeline` | AB Yapay Zekâ Tüzüğü uygulama takvimi (md. 113): {date, scope, text} listesi. scope: prohibited (yasaklı uygulamalar), gpai (genel amaçlı modeller), a… | `[{"date": "2025-02-02", "scope": "prohibited", "text": "Y…` | Liste (bilinen değerler) | Bölüm 10 |
| `ai.classification_approval` | Yapay zekâ sınıflandırmasının uyum onayına gideceği durum: derogation (Ek III alanı veya md. 6(3) istisnası seçilip yüksek risk dışı çıkan sonuç), all… | `"derogation"` | derogation, all veya none | Bölüm 10 |
| `attestation.auto_close_days` | Okundu beyanı kampanyası son tarihten bu kadar gün sonra kendiliğinden kapanır ve sonuç kanıtı üretilir. 0: kendiliğinden kapanmaz (KNT-AN-31). | `30` | Tamsayı (aralık kuralda) | Bölüm 05 |
| `attestation.reminder_days` | Okundu beyanı son tarihinden bu kadar gün önce beyan vermeyenlere hatırlatma gider; son tarih geçince kişiye ve birim yöneticisine üst bildirim gider… | `3` | Tamsayı (aralık kuralda) | Bölüm 05 |
| `audit.external_read_log` | Dış denetçinin her başarılı okuması (liste, kayıt, bağlam, rapor) iz kaydına yazılır; indirme ayrıca kaydedilir (DNT-AN-48). | `true` | Mantıksal | Bölüm 06 |
| `audit.external_soa` | Dış denetçi, atandığı denetimin kapsamındaki standartların SoA'sını salt okunur görür (DNT-AN-41). Varsayılan kapalı. | `false` | Mantıksal | Bölüm 06 |
| `audit.independence` | Denetim ekibinde tarafsızlık çakışması (denetlenen sürecin sahibi, birimi, kapsamdaki kontrolün sahibi veya uygulayıcısı) bulunursa: warn uyarır, bloc… | `"warn"` | Seçenek | Bölüm 06 |
| `audit.require_workpaper_review` | Gözden geçirilmemiş çalışma kâğıdı varken denetim tamamlanamaz | `true` | Mantıksal | Bölüm 06 |
| `audit.results_require_start` | Test sonucu yalnızca başlatılmış (Devam ediyor) denetime kaydedilir; Planlandı durumundaki denetime sonuç yazılmaz (DNT-AN-14). | `true` | Mantıksal | Bölüm 06 |
| `audit.transitions` | Denetim durum geçiş tablosu: her durumdan geçilebilecek durumlar. Tabloda olmayan geçiş reddedilir; sonuçlandırılmış denetim yeniden açılmaz (DNT-AN-1… | `{"planned": ["in_progress", "cancelled"], "in_progress": …` | Anahtarlı değerler | Bölüm 06 |
| `audit.untested_requires_reason` | Planlanan kontrollerden bu denetimde test edilmeyenler varsa denetim ancak test edilmeme gerekçesiyle (en az 20 karakter) tamamlanır; gerekçe raporda … | `true` | Mantıksal | Bölüm 05, 06 |
| `audit_plan.selection` | Plan önerisi: denetimi gelmemiş öğenin plana girmesi için en düşük puan, bir öneride en çok kalem ve süresi yazılmamış kalemin varsayılan adam-günü (D… | `{"min_score": 45, "max_items": 12, "default_days": 10}` | Anahtarlı değerler | Bölüm 06 |
| `audit_plan.weights` | Denetim önceliği puanı ağırlıkları: doğal risk derecesi başına puan, en yüksek açık riskin (25 üzerinden) en çok puanı, açık bulgu başına puan ve üst… | `{"inherent": 8, "risk": 30, "finding": 3, "finding_max": …` | Anahtarlı değerler | Bölüm 06 |
| `auth.local_mfa` | Yerel modda ikinci etken (TOTP): off kapalı, optional kullanıcı isterse açar ve açan kullanıcı girişte kod verir, required TOTP'si olmayan yerel hesap kurmadan çalışamaz; Entra, dev ve makine anahtarları etkilenmez | `"optional"` | off, optional veya required; required için sır saklama anahtarı gerekir | 1.1 |
| `auth.password_history` | Yeni parola son bu kadar paroladan (şimdiki dahil) biri olamaz | `5` | 1–24 tamsayı | 1.1 |
| `auth.temp_password_hours` | Yöneticinin verdiği geçici parolanın geçerlilik süresi (saat); süresi dolan geçici parolayla giriş yapılamaz, Yönetici yeni parola verir | `72` | 1–720 tamsayı | 1.1 |
| `bcm.criticality_hours` | Azami kabul edilebilir kesinti süresine göre kritiklik sınırları (saat) | `{"critical":4,"high":24,"medium":72}` | critical, high, medium → saat, tamsayı | Bölüm 07 |
| `bcm.exercise_finding_roles` | Tatbikattan GRC bulgusu açabilen roller. Bulgu uyum modülünde açılır ve DÖF akışına girer; DÖF doğrulamasını yine Yönetici veya Denetçi yapar (K-069) | `["ADMIN", "AUDITOR", "SUPPLIER_MANAGER"]` | Liste (bilinen değerler) | Bölüm 07 |
| `bcm.exercise_months` | Planın en geç tatbik aralığı (ay) | `12` | 1–36 tamsayı | Bölüm 07, 1.7 |
| `bcm.intolerable_level` | BİA'da tolere edilemez etki seviyesi (1–5) | `4` | 1–5 tamsayı | Bölüm 07 |
| `bcm.offline_copy_days` | Kriz el kitabının (onaylı planların çevrimdışı kopyası) en geç kaç günde bir yenilenmesi gerektiği; sonra onaylanan plan varsa da yenileme uyarısı ver… | `90` | 1–365 tamsayı | Bölüm 07 |
| `bcm.plan_bia_required_types` | Kapsamında en az bir onaylı BİA bulunması gereken plan türleri; bu türlerde BİA uygulamaları ile planın kurtarılacak uygulamaları da karşılaştırılır (… | `["bcp", "drp", "pandemic"]` | Liste (bilinen değerler) | Bölüm 07 |
| `bcm.plan_required_fields` | Süreklilik planı onaya gönderilmeden önce dolu olması gereken alanlar (ISO 22301 8.4). Seçenekler: scope, activation_criteria, strategy, team, communi… | `["scope", "activation_criteria", "strategy", "team", "com…` | Liste (bilinen değerler) | Bölüm 07 |
| `bcm.review_months` | Onaylı BİA ve planın gözden geçirme aralığı (ay, 1–36) | `12` | 1–36 tamsayı | Bölüm 07 |
| `bcm.single_valid_bia` | Aynı süreç ve şirket için tek geçerli BİA: yeni BİA onaylanınca önceki onaylı BİA "Yerini aldı" olur ve yenisine bağlanır; süreç haritası ve raporlar… | `true` | Mantıksal | Bölüm 07 |
| `certification.warning_days` | Sertifika bitişinden önce hatırlatma (gün) | `90` | 1–365 tamsayı | Bölüm 06 |
| `cmdb.full_sync_days` | Gece CMDB senkronu artımlıdır; son başarılı tam senkron bu kadar günden eskiyse tam senkron yapılır ve ServiceNow'da görülmeyen (emekliye ayrılan) CI'… | `7` | 1–90 tamsayı | Bölüm 08 |
| `cmdb.mcp` | ServiceNow MCP aracı ve argüman şablonu | Araç `query_table`, sayfa 200 | Yapı denetimli sözlük | Bölüm 08 |
| `cmdb.rules` | CI risk kuralları (ortam, sınıf, gün, olasılık, risk sahibi) | Kural nesnesi | Kural yapısı ve değer aralıkları (ortam, sınıf, gün, olasılık) | Bölüm 08 |
| `cmdb.servicenow` | ServiceNow CMDB tablo ve alan eşlemesi | Eşleme nesnesi | Yapı denetimli sözlük | Bölüm 08 |
| `cmdb.sync_max_age_days` | Son başarılı CMDB senkronu (Table API, MCP aracı veya MCP itmesi) bu kadar günden eskiyse ya da son çalıştırma kısmen başarılı / başarısızsa sağlık ko… | `3` | Tamsayı (aralık kuralda) | Bölüm 08 |
| `company.end_relation_on_change` | Şirketin firma bağı veya türü değişince eski firmadaki Müşteri / Grup şirketi ilişkisi sona erdirilir (önceki dönem geçmişte kalır). false: ilişki ell… | `true` | Mantıksal | Bölüm 02 |
| `contract.auto_status` | Günlük iş sözleşme durumunu tarihe göre günceller: Aktif → Süresi doluyor (uyarı penceresi) → Süresi doldu (bitiş geçti). false: durum elle değişir, u… | `true` | Mantıksal | Bölüm 02 |
| `contract.warning_days` | Sözleşme uyarı ufku (gün): ihbar son gününden (bitiş − fesih ihbar süresi) bu kadar gün önce sözleşme Süresi doluyor olur; sorumlulara bildirim ve İşl… | `90` | Tamsayı (aralık kuralda) | Bölüm 02 |
| `control_task.event_due_days` | Olaya bağlı kontrol görevinin süresi (gün) | `5` | 1–90 tamsayı | Bölüm 05 |
| `control_task.event_requires_trigger` | true: olaya bağlı görev yalnızca görev üretimi 'Olaya bağlı' veya 'Sıklığa göre dönemsel' olan kontrolde başlatılır; false: görev üretimi kapalı manue… | `true` | Mantıksal | Bölüm 05 |
| `control_task.four_eyes_criticality` | Bu kritiklikteki kontrollerde icra her zaman ikinci kişinin onayına gider: kontrol sahibi kendi icrasını tek başına tamamlamaz, onaylayan yoksa Yöneti… | `["critical","high"]` | İzinli değerlerden liste | Bölüm 05 |
| `control_task.note_required_results` | Bu icra sonuçlarında icra notu (gerekçe) zorunludur (KNT-AN-13). not_applicable: dönemde işlem yoksa nedeni kısaca yazılır. | `["exceptions", "not_performed", "not_applicable"]` | Liste (bilinen değerler) | Bölüm 05 |
| `control_task.person_roles` | Kontrol sahibi, uygulayıcı ve görev devralacak kişi bu rollerden birinde etkin kullanıcı olmalı (KNT-AN-06, KNT-AN-14). Boş liste rol denetimini kapat… | `["ADMIN", "AUDITOR", "SUPPLIER_MANAGER", "UNIT_USER"]` | Liste (bilinen değerler) | Bölüm 05 |
| `control_task.reassign_on_change` | true: kontrolün sahibi veya uygulayıcısı değişince açık görevler yeni kişiye, onay bekleyen icralar yeni sahibe geçer ve görev geçmişine yazılır. Elle… | `true` | Mantıksal | Bölüm 05 |
| `control_task.review_days` | İcranın kontrol sahibince onay süresi (gün) | `5` | 1–90 tamsayı | Bölüm 05 |
| `control_test.independence` | Kontrolün sahibi, uygulayıcısı veya örneklemdeki icrayı yapan ya da onaylayan kişi o kontrolün testini (kontrol sonucu) elle kaydedemez; üçüncü hat ba… | `true` | Mantıksal | Bölüm 05, 06 |
| `control_test.sample_sizes` | Denetçi testinde kontrol sıklığına göre önerilen örnek büyüklüğü (icra kaydı sayısı); popülasyondan büyükse popülasyon kadar önerilir. on_demand: ihti… | `{"daily": 25, "weekly": 10, "monthly": 2, "quarterly": 2,…` | Anahtarlı değerler | Bölüm 05 |
| `core.default_company` | Şirketsiz açılan kaydın bağlanacağı kendi şirketimizin kodu | `"SRK-0001"` | Etkin kendi şirketimizin kodu | Çekirdek, risk (bkz. Bölüm 02, 04) |
| `datagov.catalog_ci_classes` | Katalog kapsamasında sayılan CMDB sınıfları | `["business_app","application","database"]` | İzinli değerlerden liste | Bölüm 09 |
| `datagov.catalog_stale_days` | Etkin toplayıcısı olmayan (elle içe aktarılan) kaynağın kataloğu bu kadar gün yenilenmezse sağlık kontrolünde 'Kataloğu eskimiş veri kaynakları' altın… | `90` | Tamsayı (aralık kuralda) | Bölüm 09 |
| `datagov.collector_key_max_days` | Toplayıcı anahtarının en uzun kullanım süresi (gün). Daha eski anahtar sağlık kontrolünde ve toplayıcı ekranında yenilenmesi gereken anahtar olarak gö… | `365` | Tamsayı (aralık kuralda) | Bölüm 09 |
| `datagov.collector_max_removal_pct` | Toplayıcı gönderiminde en yüksek kaldırma oranı (%) | `30` | 0–100 sayı | Bölüm 09 |
| `datagov.collector_overdue_factor` | Toplayıcı gecikme katsayısı | `1.5` | 1–10 sayı | Bölüm 09 |
| `datagov.dq_finding_due_days` | Veri kalitesi bulgusu ve düzeltici faaliyetinin termin süresi (gün), kuralın önemine göre: kritik, yüksek, orta, düşük. | `{"critical": 15, "high": 30, "medium": 60, "low": 90}` | Anahtarlı değerler | Bölüm 09, Bölüm 11 |
| `datagov.dq_manual_evidence` | Elle girilen kalite sonucu için kanıt kaydı (KNT-) zorunlu mu. | `true` | Mantıksal | Bölüm 09 |
| `datagov.dq_manual_four_eyes` | Kontrole bağlı kuralın elle girilen sonucunu giren dışında ikinci bir kişi teyit etmeden sonuç yazılmaz (dört göz). | `true` | Mantıksal | Bölüm 09 |
| `datagov.dq_stale_days` | Çalışmayan kalite kuralı eşiği (gün) | `7` | 1–365 tamsayı | Bölüm 09 |
| `datagov.dq_volume_change_pct` | Hacim anomalisi eşiği (%) | `50` | 1–1000 sayı | Bölüm 09 |
| `datagov.impact_followup_days` | Etki bildirimindeki planlanan tarihten bu kadar gün sonra katalogda şema değişikliği görülmezse bildirim 'değişiklik görülmedi' olur ve gönderene ilet… | `7` | Tamsayı (aralık kuralda) | Bölüm 09 |
| `datagov.kpi_alert_users` | Gösterge hedefin altına (kırmızı) düştüğünde bildirim alacak kullanıcı adları. Boş liste: Yönetici rolündeki kullanıcılar. Veri alanı göstergesi düşün… | `[]` | Liste (bilinen değerler) | Bölüm 09 |
| `datagov.kpi_domain_targets` | Veri alanına özel gösterge hedefleri (%): {"alan kodu": {"gösterge": hedef}}. Tanımlanmayan alan ve gösterge genel hedefi (datagov.kpi_targets) kullan… | `{}` | Anahtarlı değerler | Bölüm 09 |
| `datagov.kpi_targets` | Veri yönetişimi gösterge hedefleri (%) | 8 hedef (ör. katalog kapsaması 90) | Gösterge → 0–100 | Bölüm 09 |
| `datagov.lineage_stale_days` | OpenLineage veya dbt ile gelen bağlantı bu kadar gündür yeniden görülmediyse sağlık kontrolünde 'eskimiş bağlantı' olarak listelenir (K-071). | `90` | Tamsayı (aralık kuralda) | Bölüm 09 |
| `datagov.ownership_attest_months` | Veri alanı sahibinin sahipliğini teyit etme sıklığı (ay). Süre dolmadan 30 gün önce İşlerim'de ve GRC Takvimi'nde görünür; geçince sağlık kontrolüne d… | `12` | Tamsayı (aralık kuralda) | Bölüm 09 |
| `datagov.telemetry_retention_days` | Değiştirilemez ölçüm kayıtlarının saklama süresi (gün, 90–3650): toplayıcı çalıştırmaları, kalite sonuçları, kolon profilleri, tablo hacim ölçümleri,… | `{"collector_events": 365, "dq_results": 730, "dq_profiles…` | Anahtarlı değerler | Bölüm 09 |
| `documents.archive_retention_years` | Arşiv saklama süresi (yıl) | `10` | 0–100 yıl, tamsayı | Bölüm 08 |
| `documents.attestation_renewal` | Okundu beyanı istenmiş dokümanın yeni revizyonu yayımlanınca: ask onaylayana sorulur (varsayılan: evet), auto taslak kampanya kendiliğinden açılır, of… | `"ask"` | Seçenek | Bölüm 08 |
| `documents.check_step` | Onaydan önce kontrol eden zorunlu | `true` | Mantıksal | Bölüm 08 |
| `documents.code_format` | Doküman kodu kalıbı | `{"pattern":"{type}-{process}-{seq}","digits":3,"no_process":"GNL"}` | Kalıp, 2–6 hane | Bölüm 08 |
| `documents.flow_days` | Onay akışında hedef bekleme süresi (gün, 1–90): in_check kontrolde, in_review onayda. Süre aşılınca bekleyen kişiye bir kez bildirim gider, İşlerim'de… | `{"in_check": 5, "in_review": 5}` | Anahtarlı değerler | Bölüm 08 |
| `documents.protected_levels` | Süreç bazlı erişimin uygulandığı gizlilik düzeyleri | `["confidential","restricted"]` | İzinli değerlerden liste | Bölüm 08 |
| `documents.retention_start` | Arşiv dokümanının saklama süresinin başlangıcı: archive arşivlendiği gün, effective son revizyonun yürürlük tarihi (yoksa arşiv günü). Süre dolunca im… | `"archive"` | Seçenek | Bölüm 08 |
| `documents.types` | Doküman türleri, kısaltmaları ve üst türleri | 10 tür (POL, SUR, PR, TL, FR, PL, STD, RH, SZ, KY) | Tür yapısı (kısaltma, üst türler) | Bölüm 08 |
| `engagement.customer_company_required` | Müşteriye sunulan hizmette Müşteri türündeki şirket kaydı seçilmelidir; müşteri adı şirketten gelir. false: müşteri adı yazmak yeterlidir (FRM-AN-24) | `true` | Mantıksal | Bölüm 02 |
| `engagement.review_months` | Kritikliğe göre angajmanın iş sahibi tarafından gözden geçirilme sıklığı (ay); tarih yaklaşınca İşlerim'de görünür | `{"critical":6,"high":12,"medium":12,"low":24}` | Kritiklik → 1–60 ay | Bölüm 02 |
| `engagement.supplier_statuses` | Yeni angajman açılabilecek tedarikçi durumları (prospect: Aday, active: Aktif, suspended: Askıda); Sona erdi ve Çıkış sürecindeki tedarikçiye açılmaz | `["prospect","active","suspended"]` | İzinli değerlerden liste | Bölüm 02 |
| `evidence_request.default_days` | Kanıt talebi varsayılan teslim süresi (gün) | `10` | 1–365 tamsayı | Bölüm 06 |
| `exceptions.expiry_followup` | Süresi dolan ve yenilenmeyen istisnada sahipten kapanış teyidi istenir; konu görev üreten manuel bir kontrolse ayrıca olaya bağlı kontrol görevi açılı… | `true` | Mantıksal | Bölüm 05 |
| `exceptions.max_days` | İstisnanın en uzun süresi (gün) | `365` | 1–1095 tamsayı | Bölüm 05 |
| `exceptions.max_renewals` | En çok yenileme sayısı | `2` | 0–10 tamsayı | Bölüm 05 |
| `exceptions.warning_days` | İstisna bitiş hatırlatması (gün) | `14` | 1–180 tamsayı | Bölüm 05 |
| `external.compliance_view` | true: dış denetçi izlenebilirliği ve Uyum Panosunu yalnızca atandığı denetimlerin standartları, maddeleri ve kontrolleriyle süzülmüş görür; risk, dokü… | `false` | Mantıksal | Bölüm 05 |
| `finding.closure_requires_action` | Bu önemdeki bulgu, doğrulanmış (tamamlanmış) en az bir düzeltici faaliyet olmadan kapatılamaz; DÖF'süz kapanışta gerekçe (en az 20 karakter) zorunludu… | `["high","critical"]` | İzinli değerlerden liste | Bölüm 05, 06 |
| `finding.closure_requires_root_cause` | Bu önemdeki bulgu kök neden yazılmadan kapatılamaz (ISO 9001 md. 10.2.1, DNT-AN-25). Boş liste kuralı kapatır. | `["low", "medium", "high", "critical"]` | Liste (bilinen değerler) | Bölüm 06 |
| `finding.disagreement_escalation` | Bulgu sahibi "Katılmıyor" yanıtı verince bulgu Yöneticinin kararına yükselir: bulgu sürdürülür veya risk kabul edilir (DNT-AN-27). | `true` | Mantıksal | Bölüm 06 |
| `finding.due_days` | Başarısız testin açtığı bulgunun önem derecesine göre hedef süresi (gün) (DNT-AN-27). | `{"critical": 15, "high": 30, "medium": 60, "low": 90}` | Anahtarlı değerler | Bölüm 06 |
| `finding.response_days` | Yönetim yanıtı istenirken varsayılan yanıt süresi (gün); süre geçince bulgu sahibine her gün hatırlatılır (DNT-AN-27). | `14` | Tamsayı (aralık kuralda) | Bölüm 06 |
| `firm.tax_id_check` | Türkiye'deki firmada (ülke boş veya Türkiye) VKN 10, şahıs firmasında TCKN 11 haneli sayı olmalı. false: biçim denetlenmez (FRM-AN-12) | `true` | Mantıksal | Bölüm 02 |
| `grc.evidence_warning_days` | Kanıt geçerlilik sonu uyarısı (gün) | `30` | 1–365 tamsayı | Bölüm 05, 06 |
| `health.thresholds` | Sağlık kontrolü eşikleri: finding_no_action_days düzeltici faaliyeti olmayan açık bulgu (gün), core_process_audit_months denetlenmemiş ana süreç (ay) | `{"finding_no_action_days":14,"core_process_audit_months":12}` | finding_no_action_days 1–365 gün, core_process_audit_months 1–60 ay | 1.7 |
| `health.weights` | Sağlık puanında madde önemine göre ağırlık (0–10; 0: o önemdeki maddeler puana katılmaz) | `{"critical":4,"high":3,"medium":2,"low":1}` | critical, high, medium, low → 0–10 tamsayı | 1.7 |
| `jobs.max_age_hours` | Zamanlanmış işin en geç kaç saatte bir başarıyla çalışması beklenir (iş adı → saat; 0: izlenmez) | Sözlük (7 anahtar) | Bilinen iş → saat | 1.8 |
| `kri.grace_days` | KRİ ölçüm dönemi bittikten sonra ölçüm için tanınan süre (gün, 0–60); aşılınca ölçüm gecikmiş sayılır | `10` | Tamsayı (aralık kuralda) | Bölüm 04 |
| `loss.analysis_days` | Kök nedeni yazılmadan açık kalan kayıp olayı bu kadar günden sonra sağlık kontrolünde listelenir (1–365). | `30` | Tamsayı (aralık kuralda) | Bölüm 04 |
| `loss.notify_threshold` | Bu tutarın (TL karşılığı net kayıp) üstündeki kayıp olayı Yöneticilere ve bağlı riskin sahibine bildirilir (0: her kayıp). | `1000000` | Tamsayı (aralık kuralda) | Bölüm 04 |
| `notify.events` | Olay başına e-posta ve Teams açık/kapalı | İlk kayıtta oluşur | Olay → e-posta / Teams açık-kapalı | 1.5 |
| `obligation.review_warning_days` | Yükümlülüğün gözden geçirme tarihinden bu kadar gün önce ve tarih geçince sahibine günlük hatırlatma gider (KNT-AN-24). | `14` | Tamsayı (aralık kuralda) | Bölüm 05 |
| `obligation.stale_test_unassessed` | true: testi sıklığına göre gecikmiş kontrolün eski sonucu yükümlülüğün uyum durumunda sayılmaz (değerlendirilmedi gibi) (KNT-AN-25). | `true` | Mantıksal | Bölüm 05 |
| `people.require_user` | Kişi alanlarına (sahip, sorumlu, gözden geçiren...) yalnızca platform kullanıcısı yazılır; değer kullanıcı adına çevrilir. false: eşleşmeyen metin kab… | `true` | Mantıksal | 1.3 |
| `platform_access.apply_separation` | Platform erişim gözden geçirmesinde "Değiştirilsin" kararını veren kişi o kararı uygulayamaz; başka bir Yönetici uygular (K-054) | `true` | Mantıksal | 1.2 |
| `platform_access.dormant_days` | "Uzun süredir giriş yok" eşiği (gün) | `90` | 1–730 tamsayı | 1.2 |
| `platform_access.flag_days` | Platform erişim işaretlerinin eşikleri (gün): never_logged_in hiç giriş yapmadı (açılıştan sonra), temp_password geçici parola değiştirilmedi (açılışt… | `{"never_logged_in":14,"temp_password":7,"expiring":30}` | never_logged_in, temp_password, expiring → 1–365 gün | 1.2 |
| `platform_access.privileged_review_months` | Ayrıcalıklı hesap gözden geçirme sıklığı (ay) | `3` | 1–24 tamsayı | 1.2 |
| `platform_access.review_months` | Tüm hesaplar gözden geçirme sıklığı (ay) | `6` | 1–24 tamsayı | 1.2 |
| `policy.dual_control` | Değeri ikinci bir Yönetici onayıyla değişen parametreler (varsayılan: mevzuat süreleri) | Liste (4 öğe) | Bilinen parametre kodlarından liste (en çok 50) | 1.4 |
| `privacy.discovery_on_import` | Katalog içe aktarımı veya toplayıcı gönderimi bitince o kaynakta kişisel veri keşfi kendiliğinden çalışır (yalnızca öneri üretir; karar veri yöneticis… | `true` | Mantıksal | Bölüm 10 |
| `privacy.disposal_completion_control` | Periyodik imhayı tamamlama denetimi: four_eyes (tamamlayan, imha kaydının sorumlusu ve kalem sonuçlarını giren kişilerden farklıdır), evidence (imha t… | `"four_eyes"` | Seçenek | Bölüm 10 |
| `privacy.disposal_failed_action_days` | Yapılamayan imha kalemi için açılan düzeltici faaliyetin süresi (gün, 1–180) | `30` | 1–180 tamsayı | Bölüm 10 |
| `privacy.disposal_interval_months` | Periyodik imha aralığı (ay) | `6` | 1–6 tamsayı; yasal üst sınır (imha yönetmeliği md. 11) | Bölüm 10 |
| `privacy.dpia_residual_risk` | Artık riski bu düzeylerde olan VKED onaylanınca kurumsal risk kaydı açılır; değer açılacak riskin olasılık ve etkisidir (1–5). Boş sözlük risk kaydını… | `{"high": {"likelihood": 3, "impact": 4}, "critical": {"li…` | Anahtarlı değerler | Bölüm 10 |
| `privacy.dpia_review_months` | Onaylanan VKED'nin gözden geçirme aralığı (ay, 1–36). Onayda gözden geçirme tarihi bu aralıkla hesaplanır (KVY-AN-30). | `12` | Tamsayı (aralık kuralda) | Bölüm 10 |
| `privacy.holidays` | İş günü hesabında atlanan resmî tatil günleri (YYYY-AA-GG listesi; ör. ["2027-01-01", "2027-04-23"]) | `[]` | YYYY-AA-GG tarih listesi (en çok 400) | Bölüm 10 |
| `privacy.min_class_personal` | Kişisel veri kolonunun en düşük gizlilik sınıfı | `"confidential"` | İzinli değerlerden biri | Bölüm 10 |
| `privacy.min_class_special` | Özel nitelikli verinin en düşük sınıfı | `"restricted"` | İzinli değerlerden biri | Bölüm 10 |
| `privacy.notification_hours` | Kişisel veri ihlali bildirim süresi (saat) | `72` | 1–72 tamsayı; yasal üst sınır (Kurul kararı) | Bölüm 04, 10 |
| `privacy.own_record_retention_months` | Platformun kendi kişisel veri kayıtlarının (ilgili kişi başvurusu ve kişisel veri ihlali) kapanıştan sonra saklama süresi (ay, 0–600). 0: anonimleştir… | `0` | Tamsayı (aralık kuralda) | Bölüm 10 |
| `privacy.request_end_kinds` | Bitiş tarihi zorunlu veri talebi türleri. Bitişte teknik sorumluya erişimi geri alma (veya kopyayı silme) görevi düşer (KVY-AN-18). | `["access", "extract"]` | Liste (bilinen değerler) | Bölüm 10 |
| `privacy.request_methods` | Veri talebi türü başına yeterli sayılan uygulama yöntemleri. Talep uygulanırken yöntem bu listeden seçilir; listede olmayan yöntem (ör. anonimleştirme… | `{"access": ["role_grant"], "extract": ["secure_copy"], "m…` | Anahtarlı değerler | Bölüm 10 |
| `privacy.risk_volume_buckets` | Satır sayısına göre hacim puanı sınırları | `[1000,100000,1000000,10000000]` | Artan 4 pozitif tamsayı | Bölüm 10 |
| `privacy.sample_threshold` | Örnek doğrulamada öneri oranı | `0.6` | 0.05–1 sayı | Bölüm 10 |
| `privacy.subject_request_days` | İlgili kişi başvurusu yanıt süresi (gün) | `30` | 1–30 tamsayı; yasal üst sınır (KVKK md. 13) | Bölüm 10 |
| `privacy.subject_text_checks` | İlgili kişi başvurusunun içerik, kişi referansı ve yanıt özetinde engellenen kişisel veri türleri (tckn, iban, card, email, phone, ipv4) | `["tckn","iban","card","email","phone"]` | İzinli değerlerden liste | Bölüm 10 |
| `privacy.transfer_notice_business_days` | Standart sözleşme bildirim süresi (iş günü) | `5` | 1–5 tamsayı; yasal üst sınır (yönetmelik) | Bölüm 10 |
| `process.review_months` | Süreç tanımının dönemsel gözden geçirme sıklığı (ay, 1–60). Yeni süreçte ve "Gözden geçirildi" kaydında sonraki tarih bu kadar ay ileri alınır; tarih… | `12` | Tamsayı (aralık kuralda) | Bölüm 08 |
| `quant.iterations` | Nicel risk benzetim sayısı | `10000` | 1.000–50.000 tamsayı | Bölüm 04 |
| `quant.portfolio_max` | Risk Panosu portföy benzetimine giren en çok risk (beklenen yıllık kayba göre en yüksekler, 1–100); dışarıda kalan risk sayısı ve kaybı panoda gösteri… | `25` | 1–100 tamsayı | Bölüm 04, 10 |
| `rcsa.divergence_threshold` | Öz değerlendirmede olasılık × etki puanının resmî değerlendirmeden bu kadar ya da daha çok sapması 'sapma' sayılır; risk yeniden değerlendirilmeli işa… | `6` | Tamsayı (aralık kuralda) | Bölüm 04 |
| `rcsa.finding_due_days` | Öz değerlendirmede etkin olmadığı belirtilen kontrol için açılan bulgunun hedef süresi (gün, 1–365). | `60` | Tamsayı (aralık kuralda) | Bölüm 04 |
| `rcsa.reminder_days` | Öz değerlendirme son tarihinden kaç gün önce yanıtlamayanlara hatırlatma gider (1–30). | `3` | Tamsayı (aralık kuralda) | Bölüm 04 |
| `regulation.reassess_months` | Mevzuat maddesi değerlendirmesinin geçerlilik süresi (ay, 1–60); süre geçince 'yeniden değerlendirme gerekli' işareti çıkar | `12` | 1–60 tamsayı | Bölüm 05 |
| `review.approval_outcomes` | Hangi sonuç kararında tamamlanan performans değerlendirmesi dört göz onayı bekler (continue, improve, warning, exit); boş liste onay adımını kaldırır | `["improve","warning","exit"]` | İzinli değerlerden liste | Bölüm 03 |
| `review.cadence_months` | Kritikliğe göre performans değerlendirme sıklığı (ay) | `{"critical":6,"important":12,"standard":24}` | Kritiklik seviyesi → 1–60 ay | Bölüm 03 |
| `review.require_all_criteria` | Performans değerlendirmesi tüm etkin kriterler puanlanmadan tamamlanamaz; false: en az bir puan yeter | `true` | Mantıksal | Bölüm 03 |
| `risk.above_tolerance_acceptance` | Artık riski kategorinin toleransını aşan riskin kabulü: block (kabul edilemez, risk işlenir) veya senior_approval (değerlendirmeyi yapandan farklı Yön… | `"block"` | Seçenek | Bölüm 04 |
| `risk.acceptance_expiry` | Kabul edilmiş riskin gözden geçirme tarihi geçince (RSK-AN-26, K-074): remind (yalnızca gözden geçirme hatırlatması; risk kabul edilmiş kalır), flag (… | `"flag"` | Seçenek | Bölüm 04 |
| `risk.categories` | Risk kategorileri (sıralı liste): code kod, label ekrandaki ad, active etkin mi. Yerleşik ve bir kez kaydedilmiş kod çıkarılamaz, pasif yapılır; pasif… | `[{"code": "strategic", "label": "Stratejik", "active": tr…` | Liste (bilinen değerler) | Bölüm 04 |
| `risk.confidential_companies` | Riskleri gizli tutulan şirketlerin kodları (ör. müşteri şirketleri). Bu şirketlerin riskleri ve alt kayıtları yalnızca Yönetici, Tedarikçi Yöneticisi,… | `[]` | Liste (bilinen değerler) | Bölüm 04 |
| `risk.default_appetite` | İştah beyanı olmayan kategoride iştah eşiği | `9` | 1–25 tamsayı | Bölüm 04 |
| `risk.levels` | Risk seviyesi üst sınırları (olasılık × etki) | `{"low":4,"medium":9,"high":15,"critical":25}` | Dört seviyenin artan üst sınırı (1–25) | Bölüm 04 |
| `risk.max_mitigation_pct` | Değerlendirmede azaltıcı önlemlerin toplam katkısının üst sınırı (%, 1–100): artık risk önlem beyanıyla bu orandan fazla düşürülemez | `80` | 1–100 tamsayı | Bölüm 04 |
| `risk.mitigation_weights` | Değerlendirmede azaltıcı önlem katkıları (%): düşük, orta, yüksek katkılı önlem ve kısmen etkili önlemin aldığı oran (partial_pct). 1–100, düşük ≤ ort… | `{"low": 20, "medium": 40, "high": 60, "partial_pct": 50}` | Anahtarlı değerler | Bölüm 04 |
| `risk.review_months` | Risk seviyesine göre en uzun gözden geçirme aralığı (ay, 1–36; kritik ≤ yüksek ≤ orta ≤ düşük). Yeni riskin varsayılan gözden geçirme tarihi ve 'değiş… | `{"low": 12, "medium": 12, "high": 6, "critical": 3}` | Anahtarlı değerler | Bölüm 04 |
| `risk.review_notice_days` | Risk gözden geçirme tarihinden kaç gün önce sahibine bildirim gider (1–90) | `14` | Tamsayı (aralık kuralda) | Bölüm 04 |
| `roles.auditor_second_line` | Denetçi ikinci hat kayıtlarını (yükümlülük envanteri, uygulama erişim gözden geçirmesi) yazabilir mi. false (önerilen): bu işleri Uyum Sorumlusu ve Yö… | `false` | Mantıksal | Bölüm 05 |
| `schedule.warning_days` | "Yaklaşan iş" sayılan gün | `30` | 1–365 tamsayı | Değerlendirme takvimi (bkz. Bölüm 03) |
| `servicenow.tasks` | DÖF'ün ServiceNow görevi olarak açılması | `{"enabled":false,"table":"task","assignment_group":"","short_description_prefix":"[GRC]"}` | Yapı denetimli sözlük | Bölüm 06, 1.5 |
| `session.idle_minutes` | Hareketsiz oturumun kapanacağı süre (dakika, 5–480) | `30` | 5–480 tamsayı | 1.1 |
| `session.max_hours` | Oturumun en uzun süresi (saat, 1–12) | `12` | 1–12 tamsayı | 1.1 |
| `sla.missed_event` | Hedefi tutmayan SLA ölçümü olay günlüğüne kendiliğinden "SLA ihlali" olayı yazar; false: yalnızca bildirim gider | `true` | Mantıksal | Bölüm 03 |
| `sla.rate_thresholds` | SLA başarı oranının renk eşikleri (%): good ve üstü yeşil, warn ve üstü sarı, altı kırmızı. Firma 360 "Son 12 ay" göstergesi ve Genel Bakış SLA kartı… | `{"good": 95, "warn": 85}` | Anahtarlı değerler | Bölüm 03, Bölüm 11 |
| `soa.stale_tests_partial` | SoA'da test sıklığı geçmiş (gecikmiş) kontrolün son başarılı sonucu yeterli sayılmaz; madde "Kısmen" olur (DNT-AN-40). | `true` | Mantıksal | Bölüm 06 |
| `source_refs.stale_days` | Bu kadar gündür kaynak sistem aktarımında görülmeyen eşleme sağlık kontrolünde listelenir (FRM-AN-39) | `365` | Tamsayı (aralık kuralda) | Bölüm 02 |
| `sourcing.currencies` | Teklifte kabul edilen para birimleri (ISO 4217 kodları; FRM-AN-42) | `["TRY", "USD", "EUR", "GBP"]` | Liste (bilinen değerler) | Bölüm 02 |
| `sourcing.min_quotes` | En az teklif sayısı (kaynak bulma modülü kapalı) | `3` | 1–10 tamsayı | Bölüm 02 |
| `supplier.activation_requirements` | Aday veya Sona erdi durumundan Aktif'e geçişin ön koşulları: owner ilişki sahibi, tier_basis kritiklik dayanağı, risk değerlendirilmiş risk kaydı, con… | `["owner", "tier_basis"]` | Liste (bilinen değerler) | Bölüm 02 |
| `supplier.offboarding_block` | true: kontrol listesi tamamlanmadan veya açık angajman / sözleşme varken tedarikçi Sona erdi durumuna geçirilemez. false (varsayılan): açık maddeler u… | `false` | Mantıksal | Bölüm 02 |
| `supplier.offboarding_checklist` | Çıkış sürecinde işaretlenecek maddeler (anahtar, ad). Açık angajman, sözleşme, SLA, risk ve kişisel veri işleme bağları ayrıca kendiliğinden listeleni… | `[{"key": "access_revoked", "label": "Sistem, tesis ve uza…` | Liste (bilinen değerler) | Bölüm 02 |
| `supplier.status_approval` | Bu durumlara geçişi yalnızca Yönetici yapar (ör. terminated: tedarikçi ilişkisinin sona erdirilmesi). Boş liste: Tedarikçi Yöneticisi tüm geçişleri ya… | `["terminated"]` | Liste (bilinen değerler) | Bölüm 02 |
| `supplier.status_reason_statuses` | Bu durumlara geçişte en az 10 karakter gerekçe istenir; gerekçe firmada ve denetim izinde saklanır (FRM-AN-18) | `["suspended", "offboarding", "terminated"]` | Liste (bilinen değerler) | Bölüm 02 |
| `supplier.status_transitions` | Tedarikçi durumu → geçilebilecek durumlar (prospect Aday, active Aktif, suspended Askıda, offboarding Çıkış sürecinde, terminated Sona erdi). Sona erm… | `{"prospect": ["active", "terminated"], "active": ["suspen…` | Anahtarlı değerler | Bölüm 02 |
| `supplier.tier_criteria` | Kritiklik seviyesi ölçütleri (anahtar, ad, puan), seviye eşikleri (critical, important: en az puan) ve angajman kritikliğinin gerektirdiği en düşük se… | `{"criteria": [{"key": "critical_service", "label": "Kriti…` | Anahtarlı değerler | Bölüm 02 |
| `survey.cadence_months` | Kritikliğe göre anket sıklığı (ay) | `{"critical":12,"important":12,"standard":24}` | Kritiklik seviyesi → 1–60 ay | Bölüm 03 |
| `survey.reminder_days` | Açık anket kampanyasında yanıtlamamış davetliye kapanıştan kaç gün önce hatırlatma gideceği (0 hatırlatmayı kapatır) | `3` | 0–30 tamsayı | Bölüm 03 |
| `survey.signal_min_responses` | Bir tedarikçide risk sinyali oluşması ve sinyalden risk açılabilmesi için gereken en az gönderilmiş yanıt sayısı (1–100); anonim kampanyada kampanyanı… | `3` | 1–100 tamsayı | Bölüm 03 |
| `unit_scope.descendants` | true: Birim Kullanıcısı kendi birimlerinin bütün alt birimlerinin (Birimler ekranındaki Üst birim zinciri) kayıtlarını da değiştirebilir. false (varsa… | `false` | Mantıksal | 1.1 |

### Kabuller
- `PLT-KB-18` Süreç kuralının sayısal değerleri `policies` tablosunda tutulur. Kural mantığı kodda, değeri veridedir (K-006).
- `PLT-KB-19` Açılış varsayılanları yalnızca eksikse yazılır; sürüm yükseltmesi Yöneticinin değerini ezmez.
- `PLT-KB-20` Parametre değeri her kullanımda veritabanından okunur. Değişiklik yeniden başlatma gerektirmez. Tek istisna Entra ayarıdır (1.5).

### Varsayımlar
- `PLT-V-12` Yönetici JSON biçimini ve parametrenin beklediği yapıyı bilir. Geçersizse: değer kaydedilmez; doğrulayıcının iletisi beklenen yapıyı ve aralığı söyler.
- `PLT-V-13` İkinci onay listesi (`policy.dual_control`) kurumun dört göz istediği parametreleri kapsar; listede olmayan parametrenin değişikliği kurumun yetkili kararına dayanır. Geçersizse: listede olmayan bir süre veya eşik tek Yöneticinin gerekçeli işlemiyle değişir; gerekçe ve önceki değer denetim izindedir.

### İstisnalar ve hata durumları
"Değer geçerli JSON olmalı (ör. 3 veya {"critical": 6})". "Değişiklik gerekçesi en az 10 karakter olmalı (…)". "Bilinmeyen parametre kodu: …" (`policy.dual_control`). "Bu parametrede onay bekleyen bir değişiklik var; önce o değişiklik karara bağlanmalı" (409). "Değişikliği öneren onaylayamaz veya reddedemez; başka bir Yönetici karar verir" (403). "Red gerekçesi en az 10 karakter olmalı". Aralık iletileri: "Sıklık (ay) 1–24 arasında tamsayı olmalı"; "Gün sayısı 1–730 arasında tamsayı olmalı"; "En uzun süre (gün) 1–1095 arasında tamsayı olmalı"; "Saklama süresi 0–100 yıl olmalı". Aynı kodla ikinci parametre tekillik ihlalidir (409). Parametre kodu değiştirilirse modül eski kodu bulamaz ve sessizce varsayılana döner. Ekran uyarmaz.

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
| --- | --- | --- | --- |
| Politika Parametreleri (`tdr_policies`) | Süreç kuralı değerleri | `code` ("Parametre", tekil), `value_json` ("Değer (JSON)"), `description`, `change_reason` ("Değişiklik gerekçesi"), onay bekleyen öneri (`pending_value_json`, `pending_reason`, `pending_by`, `pending_at`) | Değişebilir; kod öneki yok (anahtar dış tanımlayıcıdır) |

### Kontroller, izlenebilirlik ve raporlama
Her değişiklik denetim izine önceki değer, yeni değer ve gerekçeyle düşer; ikinci onay bekleyen öneri, onay ve ret ayrıca yazılır. Parametrenin etkisi ilgili ekranlarda görünür: sağlık kontrolü, takvim, hatırlatmalar.

### Diğer süreçlerle bağ ve entegrasyon
Tablodaki "Kullanan" sütunu, parametreyi okuyan bölümü gösterir. Parametrenin iş kuralına etkisi o bölümde anlatılır. `servicenow.tasks` ve `cmdb.*` parametreleri ServiceNow entegrasyonunu yönlendirir (1.5, bkz. Bölüm 06, 08).

### Açık noktalar ve öneriler
- `PLT-AN-20` **[Eksik]** 47 parametreden yalnızca 13'ünde değer doğrulayıcı vardır. Doğrulayıcısı olmayanların bir kısmı kullanım anında tamsayıya çevrilerek okunur; yanlış türde değer ilgili ekranı veya periyodik işi 500 hatasıyla durdurabilir. Öneri: her parametreye şema ve aralık doğrulayıcısı ekleyin. Önce `risk.levels`, `bcm.*`, `privacy.*` ve `cmdb.rules`. **Giderildi (2026-12-08):** 76 parametrenin her birinin tür ve aralık doğrulayıcısı vardır. Doğrulayıcısız yeni parametre eklenemez; bunu bir test denetler. Mevzuat süreleri yasal üst sınırla sınırlıdır (72 saat, 30 gün, 5 iş günü, 6 ay) (PLT-İK-51, K-062 md. 6).
- `PLT-AN-21` **[Risk]** Parametre kodu ("Parametre" alanı) değiştirilebilir ve bilinmeyen kodla yeni parametre eklenebilir. Yeniden adlandırılan kod kullanılmaz ve modül uyarısız olarak varsayılana döner. Öneri: `code` alanını salt okunur yapın ve yalnızca bilinen kodlara izin verin. **Giderildi (2026-12-07):** Politika parametresinin kodu değiştirilemez; düzenleme formunda kod alanı yoktur (K-051). Yeni parametre yalnızca modüllerin tanıdığı bir kodla açılır; bilinmeyen kod reddedilir. Böylece parametre adı yanlışlıkla kopup değer sessizce varsayılana dönmez.
- `PLT-AN-22` **[Eksik]** Bazı süreç eşikleri kodda sabittir: sağlık kontrolünde sertifika bitişi 90 gün (`certification.warning_days` parametresi kullanılmaz); aksiyonsuz bulgu 14 gün; denetlenmemiş çekirdek süreç 12 ay; İşlerim'de "yakında" 30 gün (`schedule.warning_days` kullanılmaz); platform erişim işaretleri 14, 7 ve 30 gün; oturum süresi 12 saat. Öneri: mevcut parametreleri kullanın veya yeni parametre tanımlayın. **Giderildi (2026-12-08):** Sağlık kontrolündeki sertifika eşiği `certification.warning_days` parametresini kullanır. İşlerim'deki "yakında" sınırı `schedule.warning_days` ile aynıdır. Aksiyonsuz bulgu ve denetlenmemiş ana süreç eşikleri `health.thresholds`, platform erişim işaretleri `platform_access.flag_days`, oturum süreleri `session.*` parametrelerindedir (PLT-İK-10, 31, 80, 85; K-062 md. 1, 4).
- `PLT-AN-23` **[Eksik]** Parametre değişikliğinde gerekçe, önceki değer ve ikinci onay tutulmaz. Öneri: gerekçe alanı ekleyin, önceki değeri denetim izine yazın, mevzuat süreli parametrelerde ikinci Yönetici onayı isteyin. **Giderildi (2026-12-08):** Kişi var olan parametreyi değiştirirken en az 10 karakterlik gerekçe yazar. Gerekçe kayıtta ve denetim izinde önceki değerle birlikte durur. `policy.dual_control` listesindeki parametrelerin (varsayılan: dört mevzuat süresi) yeni değeri ikinci bir Yönetici onaylayınca geçerli olur (PLT-İK-51a, 51b; K-062 md. 7). Listeye hangi parametrenin gireceği kurumun seçimidir.
- `PLT-AN-24` **[Çelişki]** Ekranın adı "Politika Parametreleri"dir. Oysa üç yerde "Sistem parametreleri" adı geçer: CMDB MCP parametresinin açıklaması, erişim gözden geçirme hata iletisi ve operasyon ekranı. K-017 de "sistem parametresi anahtarı" der. Öneri: tek ad kullanın. **Giderildi (2026-12-08):** CMDB MCP parametresinin açıklaması, erişim gözden geçirme hata iletisi, operasyon ekranı ve bildirim modülü açıklaması "Politika Parametreleri" adını kullanır; K-017'deki ifade K-060 md. 2 ile bu ada bağlandı. Metin düzeltmesi; davranış değişmedi.

## 1.5 Bildirimler ve entegrasyonlar

- **Amaç.** Modüllerin ürettiği olayları ilgili kişilere e-posta ve Teams ile güvenilir biçimde iletmek. Dış sistem bağlantılarını sırları koruyarak tek yerden tanımlayıp sınamak.
- **Kapsam.** Dahil: Entegrasyonlar ekranı: e-posta (SMTP), Microsoft Teams, Entra ID, ServiceNow Table API, ServiceNow MCP ve yapay zekâ; sır saklama; Bildirimler ekranı: olay–kanal eşlemesi, kuyruk, "Şimdi gönder"; gönderim ve sabah özeti; yapay zekâ yardımı (K-025); MCP uygulamasıyla REST sözleşmesi. Hariç: CMDB senkronunun eşleme ve risk kuralları (bkz. Bölüm 08); DÖF'ün ServiceNow görevine dönüşmesinin iş kuralı (bkz. Bölüm 06); toplayıcı (bkz. Bölüm 09).
- **Dayanak.** ISO/IEC 27001 A.8.24 Kriptografi kullanımı. Kararlar: K-008, K-021, K-024, K-025, K-027.
- **Tetikleyiciler.** Modülde olay oluşması (atama, gecikme, karar, kriz vb.). Zamanlanmış gönderim (10 dakikada bir) ve sabah özeti (günlük). Yöneticinin bağlantıyı kaydetmesi veya sınaması. Kullanıcının yapay zekâ önerisi istemesi.
- **Girdiler / çıktılar.** Girdi: bağlantı ayarları ve sırlar; olay türü, alıcı, konu, metin ve bağlantı. Çıktı: bildirim kaydı ve durumu, gönderilen ileti, sınama sonucu, yapay zekâ önerisi, denetim izi.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
| --- | --- | --- |
| Yönetici | Bağlantıları tanımlar, sınar, etkinleştirir; olay–kanal eşlemesini belirler; kuyruğu izler ve "Şimdi gönder" der | Entegrasyonlar ve Bildirimler ekranları yalnızca Yöneticiye açıktır |
| Tüm kullanıcılar | Kendilerine atanan işlerin e-postasını ve sabah özetini alır | Kullanıcı kaydında e-posta adresi gerekir |
| Kayıt düzeyindeki alıcılar (sahip, gözden geçiren, uygulayıcı vb.) | Olayın alıcısıdır | Sistem rolü değildir; alıcı kaydın alanından belirlenir |
| Kullanıcı (yapay zekâ önerisinde) | Öneriyi inceler, "Uygula" der | Öneri kendiliğinden uygulanmaz; uygulama normal yetkiyle yapılır |
| MCP uygulaması (makine) | Dış sistemden okuduğu veriyi REST API'ye yazar | MCP anahtarı; `machine` izni olan kaynaklar |
| Sunucu işletmeni | Kurulum dosyasıyla bağlantı verir, sır anahtarı dosyasını korur | Kurulum dosyasıyla verilen bağlantı arayüzden değiştirilemez |

### Süreç akışı
```mermaid
flowchart TD
  A["Yönetici: Entegrasyonlar ekranında bağlantıyı tanımlar"] --> B{"Bağlantı kurulum dosyasıyla mı verilmiş?"}
  B -->|Evet| X1["Sistem: 409 arayüzden değiştirilemez"]
  B -->|Hayır| C["Sistem: adresi doğrular, sırları şifreler"]
  C --> D["Yönetici: Sına ile dener, etkinleştirir"]
  D --> E["Yönetici: Bildirimler ekranında olay ve kanal seçer"]
  E --> F["Modül: olay üretir"]
  F --> G{"Kanal o an etkin mi?"}
  G -->|Hayır| X2["Sistem: bildirim kaydı oluşturmaz"]
  G -->|Evet| H{"E-posta alıcısının adresi var mı?"}
  H -->|Hayır| X3["Sistem: Atlandı olarak yazar"]
  H -->|Evet| I["Sistem: Kuyrukta olarak yazar"]
  I --> J["Zamanlanmış iş: 10 dakikada bir en çok 200 iletiyi gönderir"]
  J --> K{"Gönderim başarılı mı?"}
  K -->|Evet| L["Sistem: Gönderildi"]
  K -->|Hayır| M{"5 deneme doldu mu?"}
  M -->|Hayır| I
  M -->|Evet| N["Sistem: Gönderilemedi, son hata yazılır"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
| --- | --- | --- | --- |
| 1 | Yönetici | Bağlantı ayarlarını ve sırları girer, kaydeder | Adres HTTPS olmalıdır; yerel ve bağlantı-yerel adresler reddedilir. Sırlar Fernet ile şifrelenir. Gönderilmeyen sır korunur, boş gönderilen sır silinir. Etkinleştirmek için gerekli sırlar dolu olmalıdır. Denetim izine yalnızca değişen sırların adı yazılır |
| 2 | Yönetici | "Sına" der | Önce ayar kaydedilmiş olmalıdır. Sınama gerçek bağlantıyı dener ama veri yazmaz. Sonuç kayda ve denetim izine (`TEST`) yazılır |
| 3 | Yönetici | Bildirimler ekranında her olay için e-posta ve Teams seçimini yapar | `notify.events` parametresine yazılır |
| 4 | Modül | Olayı kuyruğa ekler | Kanal kapalıysa kayıt oluşmaz. E-posta, kullanıcı kaydındaki adrese gider; adres yoksa ve kullanıcı adı "@" içeriyorsa kullanıcı adına gider; ikisi de yoksa ileti "Atlandı" olur. Teams'te kanala tek kart gider. Tekrar anahtarı aynı olayın iki kez kuyruğa girmesini önler |
| 5 | Zamanlanmış iş | Kuyruğu gönderir | Kilit altında, çalıştırma başına en çok 200 ileti gönderilir. Hata sayacı artar; 5. hatada ileti "Gönderilemedi" olur |
| 6 | Zamanlanmış iş | Sabah özetini üretir | Önce modül hatırlatmalarını çalıştırır. Sonra etkin her kullanıcı için İşlerim içeriğini hesaplar; iş yoksa ileti üretmez; günlük tekrar anahtarı kullanır. Ardından kuyruğu gönderir |
| 7 | Kullanıcı | Risk ifadesi kalite denetimi, kanıt–kontrol eşleme veya denetim raporu taslağı ister | Kural tabanlı sonuç her zaman üretilir. Yapay zekâ bağlantısı etkinse ve SDK kuruluysa model önerisi eklenir; kısıtlı kanıt gönderilmez. Her çağrı denetim izine `AI` olarak yazılır |
| 8 | MCP uygulaması | Dış sistemden okuduğu veriyi REST API'ye yazar | Kaynakta `machine` izni ve genel kayıt kuralları (1.3) uygulanır |

### Durumlar ve geçişler
```mermaid
stateDiagram-v2
  state "Kuyrukta" as queued
  state "Gönderildi" as sent
  state "Gönderilemedi" as failed
  state "Atlandı" as skipped
  [*] --> queued : Olay kuyruğa yazılır
  [*] --> skipped : E-posta adresi yok
  queued --> sent : Gönderim başarılı
  queued --> queued : Hata, deneme sayısı artar
  queued --> failed : Beşinci hata
  queued --> skipped : Kanal gönderim anında kapalı
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
| --- | --- | --- | --- |
| Kuyrukta | Gönderilmeyi bekler | Sistem | Kanal olay anında etkindir |
| Gönderildi | Sunucu veya Teams kabul etti | Zamanlanmış iş veya "Şimdi gönder" | Gönderilme zamanı yazılır |
| Gönderilemedi | 5 denemede gönderilemedi | Sistem | Son hata yazılır. Yönetici "Gönderilemeyenleri yeniden dene" ile iletiyi deneme sayısı sıfırlanmış olarak Kuyrukta durumuna geri alır (PLT-İK-60a) |
| Atlandı | Gönderilmedi | Sistem | Alıcının adresi yoktur veya kanal gönderim anında kapalıdır |

### İş kuralları
| No | Kural | Uygulama |
| --- | --- | --- |
| PLT-İK-54 | Uygulama istek sırasında dışarıya bağlanmaz; bildirim kuyruğa yazılır, zamanlanmış iş gönderir (K-024) | Sistem otomatik yapar |
| PLT-İK-55 | Bağlantı adresleri yalnızca HTTPS olabilir. Yerel ve bağlantı-yerel adresler yasaktır. Yönlendirme izlenmez. Geliştirmede `TEDARIK_SN_ALLOW_HTTP` ile ServiceNow ve MCP adreslerinde HTTP'ye izin verilebilir | Sistem engeller |
| PLT-İK-56 | Sırlar Fernet ile şifreli saklanır. Anahtar veritabanı dışındaki dosyadadır (`TEDARIK_SECRET_KEY_FILE`). Sır API'den geri dönmez ve denetim izinde maskelenir | Sistem otomatik yapar |
| PLT-İK-57 | Kurulum dosyasıyla verilen Entra, ServiceNow ve ServiceNow MCP bağlantısı önceliklidir ve arayüzden değiştirilemez | Sistem engeller (409) |
| PLT-İK-57a | Arayüzden kaydedilen Entra ID ayarı uygulama yeniden başlatıldığında geçerli olur; kaydetme sonrasında ekran bunu "Yeniden başlatma gerekiyor" iletisiyle söyler (K-062) | Sistem uyarır |
| PLT-İK-58 | Etkinleştirmek için bağlantının zorunlu sırları dolu olmalıdır | Sistem engeller ("Etkinleştirmek için sır gerekli: …") |
| PLT-İK-59 | Olay–kanal eşlemesi Yöneticinin seçimidir. Varsayılanda Teams yalnızca şu olaylarda açıktır: istisna bitişi, sertifika bitişi, kişisel veri ihlali, kriz, ilgili kişi başvurusu süresi, toplayıcı | Yöneticinin tanımladığı veri (`notify.events`) |
| PLT-İK-60 | Gönderim 10 dakikada bir, en çok 200 iletiyle yapılır; ileti en çok 5 kez denenir | Sistem otomatik yapar (kodda sabit) |
| PLT-İK-60a | "Gönderilemedi" iletileri yalnızca Yönetici, kullanıcı oturumuyla yeniden kuyruğa alır (tümü veya seçili iletiler, tek işlemde en çok 500). Gönderilmiş veya atlanmış ileti etkilenmez. İşlem denetim izine `RETRY` olarak yazılır; isteğe bağlı olarak hemen gönderim tetiklenir (K-060) | Sistem engeller (yalnızca Yönetici) |
| PLT-İK-61 | Sabah özeti etkin her kullanıcıya İşlerim içeriğinden günde bir kez gider. İşi olmayana gitmez | Sistem otomatik yapar |
| PLT-İK-61a | Bulgu veya DÖF açılınca ya da sahibi değişince yeni sahibe "… size atandı" bildirimi gider (`finding.assigned`, `action.assigned`). Yönetim yanıtı verilince bulguyu açana `finding.responded` gider. Kişinin kendine atadığı iş ile demo ve göç gibi sistem işlemleri bildirim üretmez (K-062) | Sistem otomatik yapar |
| PLT-İK-62 | Yapay zekâ önerisi kendiliğinden uygulanmaz. Kural tabanlı sonuç her zaman üretilir. Kişi adı, kısıtlı kanıt ve dosya içeriği gönderilmez. Kurum veri işleme onayı referansı (`data_approval`) zorunludur (K-025). Yapay zekâ durum bilgisi (`/ai/status`) okuma yetkisi ister | Sistem engeller / Prosedürel ("Uygula") |
| PLT-İK-63 | Yapay zekâ model seçenekleri `claude-opus-5-5`, `claude-sonnet-5-5` ve `claude-haiku-5-5`'tir; varsayılan `claude-opus-5-5` ve orta çabadır. Ret durumunda sunucu tarafında yedek model kullanılır | Yöneticinin tanımladığı veri |
| PLT-İK-64 | Platform MCP sunucusu değildir. Dış MCP uygulaması REST API'ye MCP anahtarıyla yazar (K-008). Platform yalnızca ServiceNow MCP sunucusuna istemci olarak bağlanır (K-021) | Sistem otomatik yapar |
| PLT-İK-65 | ServiceNow'a yazma tek durumda yapılır: `servicenow.tasks` etkinse DÖF görev olarak açılır (K-027) | Politika parametresi (`servicenow.tasks`, kapalı; Yönetici açar) |

Bildirim olayları (79): sabah özeti; kanıt talebi; kontrol görevi; doküman gözden geçirme, hedef süre aşımı, imha kararı ve yeni revizyonun okundu beyanı; CMDB maruziyeti ve gecikmiş senkron; bulgu ve DÖF (sahibi atandı / değişti, yönetim yanıtı istendi / verildi / gecikti, katılmama nedeniyle Yönetici kararı, doğrulamadan iade); denetim raporu yayımı; çalışma kâğıdı; istisna; okundu beyanı; mevzuat değişikliği incelemesi; erişim gözden geçirme; platform erişim gözden geçirmesi ve erişim sonu yaklaşan hesap; ayrıcalıklı rol verilmesi; parametre değişikliği onayı; sözleşme bitişi ve fesih ihbarı; RCSA; risk (KRİ kırmızı eşiği, iştah uygulaması ve onayı, yeniden değerlendirme, gözden geçirme zamanı, aksiyon ataması ve gecikmesi, önemli kayıp, kapanmış riskin sinyali); sertifika; kişisel veri ihlali; kriz, kriz görevi ve BİA / plan onayı, başarısız tatbikat; sözlük; veri talebi, başvurudan açılan görev ve süreli erişimin bitişi; işleme faaliyeti gözden geçirmesi; ilgili kişi başvurusu; katalog değişikliği ve etkisi; toplayıcı; veri kalitesi; veri yönetişimi göstergesi; yapay zekâ sınıflandırması, yasaklı uygulama ve VKED kararı; zamanlanmış iş hatası; SLA hedefi tutmadı ve performans değerlendirmesi onayı; anket daveti, hatırlatması ve kendiliğinden kapanma. Olayların iş kuralı ilgili bölümdedir.

### Kabuller
- `PLT-KB-21` Bildirimler kuyrukla gider; dış sistem yavaşlığı kullanıcı isteğini bekletmez (K-024).
- `PLT-KB-22` Sırların anahtarı veritabanı dışındadır; veritabanı yedeği tek başına sırları açmaz (K-024).
- `PLT-KB-23` Yapay zekâ SDK'sı (`anthropic`) bağımlılık listesinde yoktur ve isteğe bağlı kurulur. Kurulu değilse yalnızca kural tabanlı sonuç üretilir (K-025).
- `PLT-KB-24` Platform kaynak sistemlere kendisi yazmaz; DÖF görevi bunun bilinçli istisnasıdır (K-008, K-027).
- `PLT-KB-25` Teams iletisi kişiye değil, yapılandırılan kanala tek kart olarak gider.

### Varsayımlar
- `PLT-V-14` `TEDARIK_PUBLIC_URL` tanımlıdır. Geçersizse: e-posta ve Teams iletilerindeki "Platformda aç" bağlantısı mutlak olmaz ve çalışmaz.
- `PLT-V-15` Her kullanıcı kaydında geçerli e-posta adresi vardır. Entra kullanıcıları için bu adres elle girilir. Geçersizse: atama ve hatırlatma iletileri "Atlandı" olur ve kişi işini yalnızca İşlerim'den görür.
- `PLT-V-16` Sır anahtarı dosyası veritabanı yedeğinden ayrı yedeklenir. Geçersizse: anahtar kaybında bütün bağlantı sırları yeniden girilmelidir; "Kayıtlı sır çözülemedi" hatası alınır.
- `PLT-V-17` Kurum e-posta sunucusu STARTTLS (587) veya SSL (465) ile kimlik doğrulamalı gönderime izin verir. Geçersizse: e-posta kanalı sınanamaz ve kullanılamaz.

### İstisnalar ve hata durumları
"Bu bağlantı sunucu kurulum dosyasıyla yapılandırılmış; arayüzden değiştirilemez" (409). "Önce ayarları kaydedin" (sınamadan önce). "Etkinleştirmek için sır gerekli: …". "Sır saklama anahtarı yapılandırılmamış…". "Kayıtlı sır çözülemedi (anahtar değişmiş olabilir); sırrı yeniden girin". "Kullanıcının e-posta adresi yok" (Atlandı), "Kanal kapalı" (Atlandı). Entra ayarı arayüzden değiştirildiğinde yeni değer uygulama yeniden başlatılınca geçerli olur. Yapay zekâ çağrısı reddedilir veya yanıt sınırı dolarsa kullanıcı yalnızca kural tabanlı sonucu görür.

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
| --- | --- | --- | --- |
| Entegrasyonlar (`tdr_integrations`) | Bağlantı ayarı ve şifreli sırlar | `kind` (email, teams, entra, servicenow, servicenow_mcp, ai), ayarlar, şifreli sırlar, etkinlik, son sınama sonucu | Değişebilir; yalnızca Yönetici okur |
| Bildirimler (`tdr_notifications`) | Bildirim kutusu | "Kanal", "Alıcı", "Kullanıcı", "Olay", "Konu", durum, deneme sayısı, son hata, "Gönderilme zamanı", tekrar anahtarı (tekil) | Sistem yazar; yalnızca Yönetici okur |
| Politika parametresi `notify.events` (`tdr_policies`) | Olay–kanal eşlemesi | Olay başına e-posta ve Teams | Değişebilir |

### Kontroller, izlenebilirlik ve raporlama
Bağlantı değişikliği (`UPDATE integrations`, yalnızca değişen sır adlarıyla), sınama (`TEST`) ve yapay zekâ çağrısı (`AI`, amaç ve model) denetim izine yazılır. Bildirimler ekranı kutudaki iletileri durum, kanal ve olayıyla listeler. "Gönderilemedi" kayıtları son hatayı gösterir. MCP anahtarıyla yapılan yazmalar denetim izinde `api_key` kimlik türüyle ayrışır.

### Diğer süreçlerle bağ ve entegrasyon
E-posta ve Teams olaylarını iş modülleri üretir (Bölüm 02–10). İçerik ve alıcı kuralı ilgili bölümdedir. ServiceNow Table API ve ServiceNow MCP CMDB'yi beslemek için okunur (bkz. Bölüm 08). DÖF görevi yazılır (bkz. Bölüm 06). MCP uygulamasının yazabildiği kaynaklar SLA ölçümü, performans olayı (bkz. Bölüm 03), KRİ değeri ve kayıp olayıdır (bkz. Bölüm 04). Kontrol testi ve kanıt yükleme için ayrı MCP yolları vardır (bkz. Bölüm 05), CMDB toplu yükleme için de (bkz. Bölüm 08). Yapay zekâ önerisinin kullanıldığı yerler: risk ifadesi kalitesi (bkz. Bölüm 04), kanıt–kontrol eşleme (bkz. Bölüm 05), denetim raporu taslağı (bkz. Bölüm 06). Yapay zekâ sistemleri envanteri ayrı konudur (bkz. Bölüm 10).

### Açık noktalar ve öneriler
- `PLT-AN-25` **[Çelişki]** Yönetici kılavuzu, hata alan iletinin yeniden denenebileceğini söyler. Oysa "Gönderilemedi" iletisini yeniden kuyruğa alan bir işlem yoktur; "Şimdi gönder" yalnızca kuyruktakileri gönderir. Öneri: seçili iletiler için "Yeniden dene" işlemi ekleyin veya kılavuzu düzeltin. **Giderildi (2026-12-08):** Bildirimler ekranına "Gönderilemeyenleri yeniden dene" düğmesi eklendi. Yönetici, kullanıcı oturumuyla, "Gönderilemedi" iletilerini (tümü veya seçili kimlikler, en çok 500) deneme sayısı sıfırlanmış olarak yeniden kuyruğa alır; gönderilmiş ve atlanmış ileti etkilenmez, işlem denetim izine `RETRY` yazılır (PLT-İK-60a, K-060 md. 3). Test: `tests/test_bolum01_05_celiski.py` (BildirimYenidenDeneme).
- `PLT-AN-26` **[Risk]** Kanal olay anında kapalıysa bildirim hiç kaydedilmez. Kanal sonradan açılsa da ileti kaybolmuştur ve bunun izi yoktur. Öneri: olayı "Atlandı — kanal kapalı" olarak kaydedin. **Giderildi (2026-12-07):** Olay anında kanalı kapalı olan bildirim kutuya "Atlandı — kanal kapalı" olarak yazılır. Kanal sonradan açılıp olay yeniden oluşursa normal kuyruğa girer (K-049).
- `PLT-AN-27` **[Eksik]** Entra hesabının e-posta adresi girişte doldurulmaz. Yönetici adresi elle girmezse Entra kullanıcısına giden bütün e-postalar "Atlandı" olur. Öneri: ilk girişte belirteçteki e-posta talebini kaydedin. **Giderildi (2026-12-08):** Hesabın e-postası boşsa, doğrulanmış kimlik belirtecindeki `email` talebi (yoksa e-posta biçimindeki `preferred_username`) Entra girişinde yazılır. Yöneticinin yazdığı adres değişmez; kopya modül değişmedi (PLT-İK-13a, K-062 md. 11).
- `PLT-AN-28` **[Risk]** Sabah özetinin kimlik hesabı oturumdakinden farklıdır: erişim süresi dolmuş hesap ayıklanmaz. Rol yalnızca `tdr_user_roles`'tan okunur; Entra kullanıcısı Görüntüleyici sayılır. Dış denetçi kısıtı uygulanmaz. Dış denetçi, Denetçi rolüyle bütün denetimlerin "doğrulanacak DÖF" ve "gözden geçirilecek kanıt" başlıklarını alabilir. Öneri: özeti oturumdaki gibi erişim süresi, son uygulama rolü ve denetim atamasıyla hesaplayın. **Giderildi (2026-12-07):** Oturum ve sabah özeti aynı kimlik hesabını kullanır (`auth.principal_of`): Entra'da son oturumdaki uygulama rolü, erişim süresi, birim ve dış denetçi kapsamı. Süresi dolmuş veya rolsüz hesaba özet gitmez.
- `PLT-AN-29` **[Eksik]** `action.assigned` (DÖF atandı) olayı tanımlıdır ama hiçbir yerde üretilmez. `finding.assigned` ("Bulgu atandı") ise yalnızca yönetim yanıtı verildiğinde bulguyu açan kişiye gider; ad içerikle uyuşmaz. Öneri: DÖF sahibi atandığında `action.assigned` üretin ve olay adını düzeltin (bkz. Bölüm 06). **Giderildi (2026-12-08):** DÖF açılınca veya sahibi değişince yeni sahibe `action.assigned` gider. Bulgu açılınca veya sahibi değişince bulgu sahibine `finding.assigned` gider. Yönetim yanıtı bildirimi yeni `finding.responded` olayıdır. Kişinin kendine atadığı iş ve sistem işlemi bildirim üretmez (PLT-İK-61a, K-062 md. 12).
- `PLT-AN-30` **[Çelişki]** K-025 ve Entegrasyonlar ekranındaki yapay zekâ kartı, madde eşleme önerisinde yapay zekânın kullanıldığını söyler. Madde eşleme önerisi ise yalnızca kural tabanlıdır. Öneri: kartı ve kararı düzeltin veya özelliği tamamlayın. **Giderildi (2026-12-08):** Yapay zekâ kartı madde eşleme önerisinin yalnızca kural tabanlı olduğunu söyler; K-025'e ilişkin açıklama K-060 md. 4'te düzeltildi. Metin düzeltmesi; davranış değişmedi.
- `PLT-AN-31` **[Eksik]** Yapay zekâ durum uç noktası (`/ai/status`) yetki denetimi çağırmaz; oturum açmış olmak yeter. Öneri: okuma seviyesi denetimi ekleyin. **Giderildi (2026-12-08):** `/ai/status` okuma yetkisi ister (`authz.require`) (K-062 md. 13).
- `PLT-AN-32` **[Çelişki]** ServiceNow istemcisinin açıklaması "ServiceNow'a yazmaz" der, oysa DÖF görevi açan bir işlevi vardır. Ayrıca MCP sözleşmesi belgesi kayıp olaylarındaki makine yazma iznini listelemez. Öneri: iki belgeyi koda uydurun. **Giderildi (2026-12-08):** ServiceNow istemcisinin açıklaması tek yazma işlemini (K-027 kapsamındaki DÖF görevi) anlatır; MCP sözleşmesi kayıp olayı satırını listeler. Kodda da MCP anahtarı yalnızca kaynağı MCP olan kayıp olayını günceller, kullanıcı kaydında 403 alır (PLT-İK-25a, K-060 md. 4). Test: `tests/test_bolum01_05_celiski.py` (MakineKayipOlayi).
- `PLT-AN-33` **[Eksik]** Entra ayarının arayüzden değiştirilmesi ancak yeniden başlatmada geçerli olur ve ekran bunu söylemez. Öneri: kaydetme sonrasında uyarı gösterin. **Giderildi (2026-12-08):** Entra ayarı kaydedilince ekran "Yeniden başlatma gerekiyor" iletisiyle ayarın uygulama yeniden başlatıldığında geçerli olacağını söyler (PLT-İK-57a, K-062 md. 13).

## 1.6 Veri aktarımı

- **Amaç.** Kaynak sistemlerden gelen ana veriyi çoğaltmadan ve platformda düzeltilmiş değeri ezmeden yüklemek. Kayıtları Excel ve CSV olarak dışa vermek. Kurulumlar arasında veri taşımak.
- **Kapsam.** Dahil: Aktarım ekranı: şablon, deneme, uygulama; İçe Aktarım Kayıtları; eşleştirme sırası; kaynak başına ve tüm portal dışa aktarma; komut satırıyla veri taşıma (K-037). Hariç: katalog içe aktarımı ve toplayıcı (bkz. Bölüm 09); CMDB senkronu (bkz. Bölüm 08); firma modelinin eşleştirme ayrıntısı (bkz. Bölüm 02).
- **Dayanak.** K-007 (tek içe aktarma hattı), K-017, K-037, K-044.
- **Tetikleyiciler.** İlk kurulumda veri yükleme; kaynak sistemden (SAP, CRM, dış kaynak yönetimi, ServiceNow) dönemsel Excel; rapor veya analiz için dışa aktarma; kurulum değişikliği.
- **Girdiler / çıktılar.** Girdi: XLSX veya CSV dosyası, kayıt türü, kaynak sistem. Çıktı: parti kaydı (deneme veya uygulama), satır sonuçları, oluşan ve güncellenen kayıtlar, dışa aktarma dosyası, taşıma dökümü (`tedarik.data.v1`).

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
| --- | --- | --- |
| Tedarikçi Yöneticisi, Yönetici | Şablon indirir, dosya dener ve uygular, kaynak başına ve tüm portal dışa aktarır | `manage` seviyesi ve kullanıcı oturumu; dışa aktarmada kaynağı okuma yetkisi |
| Birim Kullanıcısı, Denetçi, Görüntüleyici | Aktarım ve dışa aktarma yapamaz | Yok |
| Sunucu işletmeni | Veri taşıma dökümünü alır ve yükler | Komut satırı; yalnızca boş kuruluma yükler |

### Süreç akışı
```mermaid
flowchart TD
  A["Tedarikçi Yöneticisi: Aktarım ekranında kayıt türünü seçer"] --> B["Tedarikçi Yöneticisi: şablonu indirir ve doldurur"]
  B --> C["Tedarikçi Yöneticisi: dosyayı yükler, Dene der"]
  C --> D{"Dosya biçimi ve boyutu geçerli mi?"}
  D -->|Hayır| X1["Sistem: dosyayı reddeder"]
  D -->|Evet| E["Sistem: başlıkları alanlara eşler"]
  E --> F["Sistem: her satır için var olan kaydı arar"]
  F --> G["Sistem: satır sonucunu yazar, veri yazmaz"]
  G --> H{"Sonuç kabul edilebilir mi?"}
  H -->|Hayır| B
  H -->|Evet| I["Tedarikçi Yöneticisi: Uygula der"]
  I --> J["Sistem: hatasız satırları yazar, hatalıları atlar"]
  J --> K["Sistem: İçe Aktarım Kaydı ve denetim izi yazar"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
| --- | --- | --- | --- |
| 1 | Tedarikçi Yöneticisi | "Şablonu indir: …" der | "Veri" sayfasında zorunlu sütunlar `*` ile işaretlidir; "Açıklama" sayfası alanları anlatır |
| 2 | Tedarikçi Yöneticisi | Dosyayı yükler ve "Dene (kayıt yazmaz)" der | XLSX en çok 12 MB, 5000 satır ve 60 sütun olabilir; formül ve makro içeremez. CSV UTF-8 olmalıdır; ayraç (`,` `;` sekme) kendiliğinden bulunur |
| 3 | Sistem | Başlıkları eşler | Alan adı, Türkçe etiket veya kaynak sistem eş adı kabul edilir. Büyük-küçük harf, Türkçe karakter ve `*` yok sayılır |
| 4 | Sistem | Değerleri çevirir | Başvurular şu sırayla çözülür: kod, ad veya başlık, sayısal kimlik. Seçenekler kod veya Türkçe etiketle verilebilir. Mantıksal değerler: evet/hayır, var/yok, aktif/pasif. Sayılar Türkçe biçimde, tarihler `GG.AA.YYYY` veya Excel tarih sayısı olarak okunur |
| 5 | Sistem | Var olan kaydı bulur | Tedarikçide sıra şöyledir: kaynak sistem ve dış kimlik, kod, vergi numarası, ad benzerliği. Ad benzerliği birleştirmez, "İnceleme" sonucu verir. Diğer türlerde doğal anahtar kullanılır |
| 6 | Sistem | Deneme sonucunu gösterir | Satırlar gerçekten yazılır ve işlemin sonunda hepsi geri alınır; iş verisi kalmaz. Tekillik, birim kapsamı, kayıt öncesi ve sonrası kurallar ile güncellenecek satırın kuralları denemede de çalışır. Parti ve satır sonuçları saklanır; yeni kaydın kimliği gösterilmez (K-062) |
| 7 | Tedarikçi Yöneticisi | "Uygula" der | Hatalı satır varsa onay istenir. Her satır kendi kayıt noktasında çalışır; hatalı satır geri alınır, diğerleri yazılır |
| 8 | Sistem | Var olan kaydı günceller | Yalnızca boş alanları doldurur; dolu değer için "Portaldaki değer korundu: …" yazar |
| 9 | Tedarikçi Yöneticisi | Kaynak ekranında veya "Tedarikçi ve risk tabloları (tek Excel)" ile dışa aktarır | CSV (`;` ayraçlı, BOM'lu, formül enjeksiyonuna karşı korumalı) veya XLSX üretilir. Kayıt sayısı 5000'i aşarsa dosya kesilir: XLSX'e "Uyarı" sayfası eklenir, ekran "Dışa aktarım kesildi" iletisi gösterir. Denetim izine `EXPORT` (kesildiyse toplam satır sayısıyla) yazılır |
| 10 | Sunucu işletmeni | `python -m tedarik.dataio export` / `import` çalıştırır | Döküm gzip JSON biçimindedir. Hesaplar, atamalar, tekrar koruma kayıtları, entegrasyonlar, toplayıcı anahtarları ve bildirimler dökümde yoktur. Yükleme yalnızca iş kaydı olmayan kuruluma, tek işlemde yapılır |

### Durumlar ve geçişler
Her deneme ve uygulama ayrı bir parti kaydı açar; parti durumu "Deneme (yazılmadı)" (`dry_run`) veya "Uygulandı" (`applied`) olur ve arayüzden değiştirilemez. Satır sonuçları şunlardır:

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
| --- | --- | --- | --- |
| Yeni | Kayıt oluşturulur | Sistem | Eşleşen kayıt yoktur ve satır geçerlidir |
| Güncellenir | Var olan kaydın boş alanları dolar | Sistem | Eşleşen kayıt vardır ve doldurulacak boş alan vardır |
| Değişmez | Var olan kayıtta yapılacak değişiklik yoktur | Sistem | Bütün değerler aynıdır veya dolu alan korunmuştur |
| İnceleme | Elle karar gerekir | Sistem | Ad benzerliği eşleşmesi vardır; otomatik birleştirme yapılmaz |
| Hata | Satır yazılmaz | Sistem | Doğrulama, kural, başvuru hatası veya dosyada tekrar eden anahtar |

### İş kuralları
| No | Kural | Uygulama |
| --- | --- | --- |
| PLT-İK-66 | Tüm kaynaklar aynı hattan geçer: eşleme, eşleştirme, deneme, satır sonucu (K-007) | Sistem otomatik yapar |
| PLT-İK-67 | İçe aktarılabilen türler: birimler, tedarikçi türleri, katalog kalemleri, firmalar, angajmanlar, sözleşmeler ve SLA tanımları | Sistem engeller (diğer türler yok) |
| PLT-İK-68 | Kaynak veri yalnızca boş alanı doldurur; platformda girilmiş değer korunur | Sistem otomatik yapar |
| PLT-İK-69 | Dosyadaki kod yalnızca var olan kaydı bulmak için okunur. Bilinmeyen kod yeni kayda yazılmaz; ileti "kod sunucuda üretilir" der (K-017) | Sistem engeller |
| PLT-İK-70 | Ad benzerliği otomatik birleştirmez; satır "İnceleme" olur | Sistem uyarır / işaretler |
| PLT-İK-71 | Aynı doğal anahtar dosyada ikinci kez geçerse satır hata alır ("Bu anahtar dosyada daha önce geçti") | Sistem engeller |
| PLT-İK-72 | Bir dosyada en çok 5000 satır olabilir. XLSX en çok 12 MB ve 60 sütundur; formül ve makro içeremez | Sistem engeller |
| PLT-İK-73 | Tedarikçide kaynak sistem bağı (`source_refs`) her aktarımda güncellenir. Kaynak sistemler: SAP, CRM, dış kaynak yönetimi, ServiceNow, elle | Sistem otomatik yapar |
| PLT-İK-74 | İçe ve dışa aktarma yalnızca kullanıcı oturumuyla ve `manage` seviyesiyle yapılır | Sistem engeller |
| PLT-İK-75 | Denetim izi ve İçe Aktarım Kayıtları dışa aktarılamaz | Sistem engeller |
| PLT-İK-76 | Dışa aktarma kaynak başına en çok 5000 satır verir; bu, tek dosyada içe aktarılabilen satır sayısıyla aynıdır. Kesilen dışa aktarmada XLSX'in "Uyarı" sayfası ve yanıt başlığı (`X-Export-Truncated`) kesildiğini, toplam satır sayısını ve süzgeç önerisini söyler; ekran ileti gösterir; denetim izine kesilme yazılır (K-062) | Sistem otomatik yapar / uyarır |
| PLT-İK-77 | Veri taşıma yalnızca iş kaydı olmayan kuruluma yapılır. Kimlikler korunur, başlangıç kayıtları dökümdekilerle değiştirilir. Başka tablonun başvurduğu değiştirilemez başlangıç kaydı varsa yükleme hata verir | Sistem engeller / otomatik yapar |

### Kabuller
- `PLT-KB-26` Tekrar aktarım çoğaltma üretmez; portalda düzeltilen veri ezilmez. Kaynakta değişen değerin portala yansıması için "kaynak öncelikli alan" ayarı yoktur (K-007).
- `PLT-KB-27` Denetim izine parti başına tek `IMPORT` satırı yazılır. Satır düzeyindeki sonuç değiştirilemez İçe Aktarım Kayıtlarındadır.
- `PLT-KB-28` Veri taşıma kullanıcısızdır. Hesaplar, rol atamaları, entegrasyon sırları ve tekrar koruma kayıtları taşınmaz; kullanıcılar hedefte yeniden açılır (K-037).
- `PLT-KB-29` SAP ve Dynamics başlık eş adları tanımlıdır ama gerçek dosyayla doğrulanmamıştır.

### Varsayımlar
- `PLT-V-18` Kaynak sistemlerden gelen dosyalar 5000 satırı aşmaz veya parçalara bölünür. Geçersizse: dosya reddedilir; dışa aktarmada fazla satırlar dosyaya girmez, kesilme dosyada ve ekranda bildirilir.
- `PLT-V-19` Taşıma sonrasında hedefte aynı kullanıcı adları açılır. Geçersizse: kayıt düzeyindeki sahip alanları hiçbir hesapla eşleşmez; İşlerim boş, bildirimler alıcısız kalır.
- `PLT-V-20` Vergi numarası tüzel kişiyi tekil tanımlar. Geçersizse: aynı vergi numaralı şube veya grup şirketleri tek firmaya eşleşir (bkz. Bölüm 02).

### İstisnalar ve hata durumları
Dosya biçimi, boyutu, formül veya makro nedeniyle reddedilebilir; satır sınırı aşılırsa da reddedilir. "'X' kodlu kayıt yok; yeni kayıtta kod boş bırakılır (kod sunucuda üretilir)". "Bu anahtar dosyada daha önce geçti". "Portaldaki değer korundu: …" (bilgi iletisi). Veri taşımada "Hedef kurulumda iş verisi var …" iletisiyle yükleme durur. Deneme sonucu temiz olsa da uygulamada şu hatalar çıkabilir: tekillik ihlali, birim kapsamı, kayıt sonrası kural. Bu yüzden deneme ile uygulama sonucu farklı olabilir.

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
| --- | --- | --- | --- |
| İçe Aktarım Kayıtları (`tdr_import_batches`) | Parti kaydı | `kind`, `source_system`, `filename`, `status` ("Deneme (yazılmadı)" / "Uygulandı"), `summary_json`, `created_by` | Yalnızca liste ve görüntüleme; kod yok |
| İçe aktarım satırı (`tdr_import_rows`) | Satır sonucu ve satırın ham değerleri | `batch_id`, `row_no`, `payload_json`, `action`, `message`, `target_id` | Değişmez |
| Kaynak sistem bağı (`tdr_source_refs`) | Firma ile kaynak sistem kimliği eşlemesi | kaynak sistem, dış kimlik, firma | Değişebilir (bkz. Bölüm 02) |

### Kontroller, izlenebilirlik ve raporlama
Her parti ve dışa aktarma denetim izine yazılır (`IMPORT`, `EXPORT`). İçe Aktarım Kayıtları ekranı kim, ne zaman, hangi dosyayla, kaç yeni, güncelleme ve hata ürettiğini gösterir. Veri taşıma, denetim izine "veri-tasima" aktörüyle `IMPORT` yazar.

### Diğer süreçlerle bağ ve entegrasyon
Firma, angajman ve sözleşme (bkz. Bölüm 02) ile SLA tanımı (bkz. Bölüm 03) bu hattın hedef kayıtlarıdır. "Tedarikçi ve risk tabloları (tek Excel)" çıktısı (eski adı "Tüm portal") 14 tabloyu kapsar: birimler, tedarikçi türleri, katalog kalemleri, firmalar, firma kişileri, kaynak sistem bağları, angajmanlar, sorumluluklar, sözleşmeler, SLA tanımları, SLA ölçümleri, performans olayları, riskler ve risk aksiyonları. Veri taşıma tüm etkin kaynak tablolarını kapsar; platform erişim gözden geçirmeleri hariçtir (1.2). Tek Excel çıktısı yedek değildir; bütün verinin yedeği veritabanı yedeğidir (1.8, K-060).

### Açık noktalar ve öneriler
- `PLT-AN-34` **[Çelişki]** Yönetici kılavuzu "Tüm portal (tek Excel)" çıktısını bütün verinin yedeği olarak anlatır. Çıktı ise yalnızca 14 tedarikçi ve risk tablosunu içerir. Öneri: kılavuzu düzeltin ve yedek için veritabanı yedeğine (1.8) yönlendirin. **Giderildi (2026-12-08):** Düğmenin adı "Tedarikçi ve risk tabloları (tek Excel)" oldu; Yönetici kılavuzu bunun yedek olmadığını, bütün verinin yedeğinin gecelik veritabanı yedeği olduğunu (1.8) söyler (K-060 md. 4). Metin düzeltmesi; davranış değişmedi.
- `PLT-AN-35` **[Risk]** Kaynak başına dışa aktarma, listelemedeki satır süzgecini ve kayıt okuma kuralını uygulamaz. Tedarikçi Yöneticisi kısıtlı kanıtın başlığını ve diğer kişilerin okundu beyanlarını indirebilir; bu, K-022 ile çelişir. Öneri: dışa aktarmada listeleme ile aynı süzgeci kullanın. **Giderildi (2026-12-07):** Tek kaynak ve toplu dışa aktarma satır süzgecini ve kayıt okuma kuralını uygular. Toplu dışa aktarma okunamayan kaynağı içermez (K-045).
- `PLT-AN-36` **[Eksik]** Dışa aktarma 5000 satırda uyarısız keser. Öneri: kesildiğini dosyada ve ekranda bildirin veya sayfalı üretin. **Giderildi (2026-12-08):** Sınır 5000 satır olarak kaldı. Kesilen dışa aktarmada XLSX'in "Uyarı" sayfası ve `X-Export-Truncated` başlığı toplam satır sayısını ve süzgeç önerisini verir. Ekran "Dışa aktarım kesildi" iletisi gösterir; denetim izine kesilme yazılır (PLT-İK-76, K-062 md. 14).
- `PLT-AN-37` **[Eksik]** Deneme çalıştırması yeni satırda tekillik, birim kapsamı ve kayıt sonrası kuralları denemez; güncellenecek satırda hiçbir kural denenmez. Öneri: denemeyi gerçek yazmayla yapıp kayıt noktasında geri alın. **Giderildi (2026-12-08):** Deneme satırları gerçekten yazar ve işlemin sonunda hepsini geri alır. Tekillik, birim kapsamı, kayıt öncesi ve sonrası kurallar ile güncellenecek satırın kuralları denemede de çalışır (1.6 adım 6, K-062 md. 15).
- `PLT-AN-38` **[Risk]** Başvuru sütununda sayısal değer kayıt kimliği olarak da eşleşir. Adı "12" olmayan bir hücre, kimliği 12 olan kayda bağlanabilir. Öneri: kimlikle eşlemeyi kapatın veya ayrı, açık bir sütun isteyin. **Giderildi (2026-12-07):** İçe aktarımda bağ sütunundaki düz değer önce kodla, sonra adla eşlenir; kayıt numarasıyla eşleme yalnızca `#12` biçimiyle yapılır (K-051). Dışa aktarımda kodu olmayan bağ da `#12` biçiminde yazılır; dışa aktarılan dosya aynen geri yüklenebilir. Şablondaki ipucu ve hata iletisi biçimi anlatır.
- `PLT-AN-39` **[Eksik]** Parti durumu ekranda Türkçe etiket almaz (`dry_run`, `applied`). Öneri: etiket ekleyin. **Giderildi (2026-12-08):** Parti durumu "Deneme (yazılmadı)" ve "Uygulandı" etiketlerini alır (K-062 md. 16).

## 1.7 İş takibi ve izleme

- **Amaç.** Kullanıcıya sorumlu olduğu işleri, yönetime GRC programının durumunu ve boşluklarını tek yerden göstermek.
- **Kapsam.** Dahil: Genel Bakış, İşlerim, GRC Takvimi, GRC Sağlık Kontrolü, genel arama ("Kayıt veya sayfa ara", Ctrl K), İlişki Haritası. Hariç: değerlendirme takviminin kuralları (bkz. Bölüm 03); Süreç Haritası (bkz. Bölüm 08); modül panoları (ilgili bölüm).
- **Dayanak.** K-022 (kısıtlı kanıt görünürlüğü), K-038 (kontrol görevleri), K-043 (görünürlük).
- **Tetikleyiciler.** Kullanıcının oturum açması; ekranı açması veya yenilemesi; sabah özeti (İşlerim ile aynı kaynak, 1.5).
- **Girdiler / çıktılar.** Girdi: modüllerin kayıtları, kayıt düzeyindeki görev alanları, politika parametreleri. Çıktı: iş listesi, takvim olayları, sağlık puanı ve bulguları, arama sonuçları, veri modeli haritası.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
| --- | --- | --- |
| Tüm iç kullanıcılar | Kendi işlerini, takvimi ve sağlık kontrolünü izler | Okuma seviyesi. Her bölüm yalnızca okunabilen kaynak ve açık modülden hesaplanır |
| Yönetici, Denetçi | Ek olarak doğrulanacak DÖF, gözden geçirilecek kanıt ve çalışma kâğıdını görür. Yönetici onay bekleyen istisnaları da görür | Rol koşullu İşlerim bölümleri |
| Tedarikçi Yöneticisi ve üstü | Onay bekleyen BİA'ları görür | `manage` |
| Dış denetçi | Genel Bakış yerine Denetimler ekranına yönlenir | Dış denetçi yol kısıtı |
| Kayıt düzeyindeki görevler (risk sahibi, kontrol sahibi, aksiyon sahibi, gözden geçiren, uygulayıcı vb.) | İşlerim'de kendi adına düşen kayıtları görür | Sistem rolü değildir; eşleşme ad alanıyla yapılır |

### Süreç akışı
```mermaid
flowchart TD
  A["Kullanıcı: oturum açar"] --> B{"Dış denetçi mi?"}
  B -->|Evet| C["Sistem: Denetimler ekranına yönlendirir"]
  B -->|Hayır| D["Sistem: Genel Bakış göstergelerini okunabilen modüllerden hesaplar"]
  D --> E["Kullanıcı: İşlerim ekranını açar"]
  E --> F["Sistem: görev alanlarını kullanıcı adı ve görünen adla eşler"]
  F --> G["Kullanıcı: geciken veya yaklaşan işi açıp tamamlar"]
  D --> H["Kullanıcı: GRC Takvimi'nde dönem seçer"]
  D --> I["Kullanıcı: GRC Sağlık Kontrolü'nde boşlukları görür"]
  I --> J["Kullanıcı: maddeye tıklayıp ilgili kaydı düzeltir"]
  D --> K["Kullanıcı: Ctrl K ile kayıt veya sayfa arar"]
  D --> L["Kullanıcı: İlişki Haritası'nda veri modelini inceler"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
| --- | --- | --- | --- |
| 1 | Kullanıcı | Genel Bakış'ı açar | Firma, angajman, sözleşme, risk ve anket özetlerini; 90 gün içinde biten sözleşmeleri; ayrıca risk, uyum, iş sürekliliği, doküman ve CMDB özetlerini, sağlık kontrolünü, İşlerim'i ve takvimi bir arada gösterir. Firma sayısı yalnızca tedarikçi ilişkisi olan firmaları sayar (K-044) |
| 2 | Kullanıcı | İşlerim'i açar | Kullanıcı oturumu gerekir. Bölümler: riskler, risk aksiyonları, DÖF'ler, bulgular, dokümanlar, BİA, tatbikat, kontroller ve kontrol görevleri, kanıt talepleri, RCSA, erişim gözden geçirmeleri, platform erişimi, ihlaller, kriz görevleri, okundu beyanları, veri yönetişimi işleri, anketler. Her iş gecikmiş veya "yakında" (30 gün) olarak işaretlenir; toplam ve geciken sayısı verilir |
| 3 | Sistem | İşlerim açılırken kontrol görevlerini üretir | Dönemi gelen kontrol görevleri bu istekte oluşturulur (bkz. Bölüm 05) |
| 4 | Kullanıcı | GRC Takvimi'nde dönem seçer | Varsayılan aralık içinde bulunulan ayın ilk gününden başlayan 41 gündür; en çok 400 gün seçilebilir, bitiş başlangıçtan önce olamaz. Olay türleri: denetim, tatbikat, risk döngüsü ve gözden geçirmesi, aksiyon, kontrol testi, DÖF, bulgu, doküman, BİA ve plan gözden geçirmesi, kanıt geçerlilik sonu, sözleşme bitişi, anket, değerlendirme, kanıt talebi, sertifika, istisna bitişi, okundu beyanı, erişim gözden geçirmeleri, yükümlülük, RCSA, ihlal süresi, sözlük, imha, kontrol görevi, ilgili kişi başvurusu, işleme faaliyeti |
| 5 | Kullanıcı | GRC Sağlık Kontrolü'nü açar | Her kontrol, sayıyı ve en çok 25 örnek kaydı verir. Ağırlıklar: kritik 4, yüksek 3, orta 2, düşük 1. Puan, ağırlıklı karşılanma oranının yüzdesidir |
| 6 | Kullanıcı | Ctrl K ile arama yapar | En az 2 karakter gerekir. Kod, ad ve başlıkta Türkçe harf katlamalı arama yapılır; kaynak başına 5, toplam 60 sonuç döner. Denetim izi, içe aktarım satırları, politika parametreleri, veri kolonları, katalog içe aktarımları ve değişiklikleri ve yol haritası aramaya girmez |
| 7 | Kullanıcı | İlişki Haritası'nı açar | Varlıklar, yabancı anahtarlardan 1:N ilişkiler, bağ tablolarından N:M ilişkiler ve kayıt sayıları gösterilir |

Sağlık kontrolü maddeleri (ağırlık: K kritik, Y yüksek, O orta, D düşük):
- **Uyum (bkz. Bölüm 05):** kontrol hedefine bağlı olmayan kontrol (O), hiçbir standart maddesine eşlenmemiş kontrol (D); geciken kontrol görevi (Y), kontrol sahibinin onayını uzun süredir bekleyen icra (O), dönemsel icra görevi üretilmeyen manuel kontrol (D); kontrolsüz hedef (Y), kontrolle karşılanmayan uygulanabilir madde (O), kontrolsüz yükümlülük (Y); süresi geçmiş açık istisna (O).
- **Denetim (bkz. Bölüm 06):** `certification.warning_days` (90) gün içinde süresi dolan sertifika (Y); `health.thresholds.finding_no_action_days` (14) günden eski ve düzeltici faaliyeti olmayan açık bulgu (Y); geciken DÖF (Y); son `health.thresholds.core_process_audit_months` (12) ayda denetlenmemiş ana süreç (O). Madde başlıkları parametredeki değeri yazar.
- **Risk (bkz. Bölüm 04):** kontrolü veya işleme faaliyeti olmayan yüksek/kritik risk (K), iştah üstünde kalan ve kabul edilmemiş risk (K); değerlendirilmemiş risk (O), gözden geçirmesi geciken risk (O); süreç, tedarikçi veya varlık bağı olmayan risk (D).
- **CMDB (bkz. Bölüm 08):** şirketi eşlenmemiş CI (O), etkilenen CI'ı kalmayan CMDB riski (D).
- **İş sürekliliği (bkz. Bölüm 07):** onaylı BİA'sı olmayan ana süreç (Y); onaylı planı olmayan kritik veya yüksek BİA (K); `bcm.exercise_months` süresince tatbik edilmemiş plan (Y).
- **Doküman ve süreç (bkz. Bölüm 08):** gözden geçirmesi geciken doküman (O), süreçsiz doküman (D), sahipsiz süreç (O).
- **Veri yönetişimi ve kişisel veri (bkz. Bölüm 09, 10):** 18 madde.

### İş kuralları
| No | Kural | Uygulama |
| --- | --- | --- |
| PLT-İK-78 | Takvim, sağlık kontrolü ve İşlerim bölümleri yalnızca açık modüllerden ve kullanıcının okuyabildiği kaynaklardan hesaplanır | Sistem otomatik yapar |
| PLT-İK-79 | İşlerim'de kişiye düşen iş, kayıt alanındaki kullanıcı adı veya görünen adla eşleşmeyle bulunur | Sistem otomatik yapar |
| PLT-İK-80 | İşlerim'de "yakında" eşiği takvimdeki yaklaşan iş eşiğiyle aynıdır (K-062) | Politika parametresi (`schedule.warning_days` 30; 1–365) |
| PLT-İK-81 | Görev ayrılığı İşlerim'e de yansır: kişi kendi DÖF'ünü doğrulama listesinde görmez | Sistem otomatik yapar |
| PLT-İK-82 | Takvim aralığı en çok 400 gündür | Sistem engeller ("Aralık en çok 400 gün olmalı") |
| PLT-İK-83 | Takvimdeki kanıt geçerlilik olayları kanıt görünürlük süzgecinden geçer | Sistem otomatik yapar (K-022) |
| PLT-İK-84 | Sağlık puanı = 100 × Σ ağırlık × (1 − bulgu sayısı / kapsam) / Σ ağırlık. Ağırlığı 0 olan önemdeki maddeler puana katılmaz; ekran kullanılan ağırlıkları gösterir | Politika parametresi (`health.weights`: kritik 4, yüksek 3, orta 2, düşük 1; 0–10) |
| PLT-İK-85 | Sağlık eşikleri parametredir: plan tatbikatı `bcm.exercise_months`, sertifika bitişi `certification.warning_days`, düzeltici faaliyeti olmayan bulgu ve denetlenmemiş ana süreç `health.thresholds` (K-062) | Politika parametresi (`bcm.exercise_months` 12; `certification.warning_days` 90; `health.thresholds` 14 gün, 12 ay) |
| PLT-İK-86 | Genel arama ve İşlerim kullanıcı oturumu ister; makine anahtarıyla çağrılamaz | Sistem engeller |
| PLT-İK-86a | Günlük iç kontroller işi (`grc.run`) sağlık puanını ve madde sayılarını Yönetici görünümüyle günde bir kez değiştirilemez anlık görüntü olarak yazar (`tdr_health_snapshots`). Sağlık kontrolü ekranı yönetim yetkisi olanlara ve Denetçiye son 30 günün eğilimini "Son 30 gün (kurum geneli)" başlığıyla gösterir (K-062) | Sistem otomatik yapar |

### Kabuller
- `PLT-KB-30` Göstergeler saklanmaz; her açılışta kayıtlardan anlık hesaplanır.
- `PLT-KB-31` İşlerim ve sabah özeti aynı hesaplamayı kullanır (K-024).
- `PLT-KB-32` Kayıt düzeyindeki görevler kullanıcı hesabına yabancı anahtarla bağlanmaz; metin olarak tutulur.

### Varsayımlar
- `PLT-V-21` Kayıt düzeyindeki görev alanlarında kişiler kullanıcı adı veya hesaptaki görünen adla aynı yazımla anılır. Geçersizse: işler İşlerim'de görünmez veya aynı ada sahip başka kişiye görünür.
- `PLT-V-22` Sağlık kontrolü ağırlıkları kurumun önceliklerini yansıtır. Geçersizse: puan yönetimi yanlış yönlendirir; ağırlık değiştirmek kod değişikliği ister.

### İstisnalar ve hata durumları
Arama 2 karakterden kısaysa sonuç dönmez. Takvimde 400 günden uzun aralık reddedilir. Kapalı modülün maddeleri ve okunamayan kaynakların kontrolleri listede görünmez; puan kalan kontrollerden hesaplanır.

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
| --- | --- | --- | --- |
| Kalıcı iş kaydı yok | Ekranlar modüllerin tablolarından hesaplanır | — | — |
| Sağlık puanı geçmişi (`tdr_health_snapshots`) | Günlük sağlık puanı ve madde sayıları (K-062) | `snapshot_date` (tekil), `score`, `checks_json` | Değişmez; kod yok |
| Kontrol görevleri (`tdr_control_tasks`) | İşlerim açılırken üretilebilir | bkz. Bölüm 05 | KGR (yıllık) |

### Kontroller, izlenebilirlik ve raporlama
Sağlık kontrolü, GRC programının iç izleme aracıdır. Her madde ilgili kayda bağlantı verir. İşlerim gecikmiş iş sayısını gösterir ve sabah özetiyle e-postaya taşır. Ekranlar yalnızca okuma yapar; İşlerim'deki kontrol görevi üretimi bunun tek istisnasıdır.

### Diğer süreçlerle bağ ve entegrasyon
Bütün bölümlerin tarihli kayıtları takvime, açık ve sahipli kayıtları İşlerim'e, boşlukları sağlık kontrolüne taşınır. Değerlendirme takvimi (bkz. Bölüm 03), Süreç Haritası (bkz. Bölüm 08), veri yönetişimi göstergeleri (bkz. Bölüm 09) ayrı ekranlardır.

### Açık noktalar ve öneriler
- `PLT-AN-40` **[Risk]** Genel arama kanıt görünürlük süzgecini ve kaynakların satır süzgecini uygulamaz. Kısıtlı kanıtın kodu ve başlığı Görüntüleyici dahil herkese görünür. Görüntüleyici kılavuzu "kısıtlı gizlilikteki kanıtlar görünmez" der; bu, K-022 ile çelişir. Öneri: aramada `evidence_filter` ve satır süzgeçlerini uygulayın. **Giderildi (2026-12-07):** Genel arama, listedeki satır süzgecini ve kayıt okuma kuralını uygular; kısıtlı kanıt aramada görünmez (K-045).
- `PLT-AN-41` **[Risk]** İşlerim'in okuma isteği kontrol görevlerini üretir; GET isteği veri yazar. Eşzamanlı açılışta kilitlenme ve yük oluşabilir. Öneri: görev üretimini yalnızca periyodik işe bırakın (1.8). **Giderildi (2026-12-07):** İşlerim, Kontrol Görevleri ve kontrol ayrıntısı görev üretmez; okuma istekleri veri yazmaz (K-051). Görevler zamanlanmış işte, **Görevleri şimdi üret** düğmesiyle ve kontrol kaydedildiğinde üretilir. Kontrol eklenince veya görev alanlarından biri değişince yalnızca o kontrolün vadesi gelmiş görevi açılır (`Resource.after_update` kancası).
- `PLT-AN-42` **[Risk]** Görev eşleşmesi serbest metne dayanır. Görünen ad değişince geçmiş işler kişiden kopar; eş adlı iki kişi birbirinin işini görür. Öneri: kayıt düzeyindeki görev alanlarını kullanıcı kimliğine bağlayın ve eski metinleri göçle eşleyin. **Giderildi (2026-12-07):** Kişi alanları (sahip, sorumlu, gözden geçiren, onaylayan, iş sahibi, veri yöneticisi...) platform kullanıcısının kullanıcı adını tutar (K-050). Kayıt yazılırken değer kullanıcı adına çevrilir. Görünen ad yazılırsa büyük/küçük harf ve Türkçe harf farkı gözetilmez; değer yalnızca tek bir etkin kullanıcıyla eşleşiyorsa çevrilir. Eşleşmeyen, eş adlı, devre dışı veya erişimi bitmiş kullanıcı kişinin işleminde reddedilir (`people.require_user`). İşlerim, kontrol görevleri, dokümanlar, veri yönetişimi ve RCSA yalnızca kullanıcı adıyla eşleşir; eş adlı kişi başkasının işini görmez. Eski görünen ad metinleri açılışta göçle kullanıcı adına çevrilir; belirsiz olanlar sağlık kontrolünde listelenir. Değişmez ve kilitli kayıtlar tarihsel olarak korunur. Ekranda görünen ad gösterilir.
- `PLT-AN-43` **[Eksik]** Sağlık puanının geçmişi saklanmaz; eğilim ve dönemsel raporlama yapılamaz. Öneri: günlük puan ve madde sayılarını anlık görüntü olarak saklayın; veri yönetişimi göstergelerinde bu zaten vardır. **Giderildi (2026-12-08):** Yeni değiştirilemez tablo `tdr_health_snapshots`. Günlük iç kontroller işi puanı ve madde sayılarını günde bir kez yazar. Sağlık kontrolü ekranı son 30 günün eğilimini gösterir (PLT-İK-86a, K-062 md. 17).
- `PLT-AN-44` **[Eksik]** Sağlık ağırlıkları ve eşikleri (14 gün, 12 ay, 90 gün) kodda sabittir (PLT-AN-22). Öneri: `health.*` parametreleri tanımlayın. **Giderildi (2026-12-08):** Ağırlıklar `health.weights`, eşikler `health.thresholds` parametresindedir. Sertifika eşiği `certification.warning_days`'tir. Ekran kullanılan ağırlıkları gösterir (PLT-İK-84, 85; K-062 md. 4).

## 1.8 Periyodik işler, uygulama içi yol haritası ve yardım

- **Amaç.** Zamana bağlı kuralları (hatırlatma, süre dolumu, görev üretimi, senkron, yedek) kullanıcı müdahalesi olmadan çalıştırmak. Ürünün gelişim planını ve kullanım kılavuzunu uygulama içinde sunmak.
- **Kapsam.** Dahil: sunucu zamanlayıcısı işleri, hatırlatma listesi, yol haritası (`tdr_roadmap_items`), Kullanım Kılavuzu ve bağlama duyarlı yardım. Hariç: her hatırlatmanın iş kuralı (ilgili bölüm); CMDB senkronu (bkz. Bölüm 08); otomatik kontrol çalıştırması (bkz. Bölüm 05).
- **Dayanak.** ISO/IEC 27001 A.8.13 Bilgi yedekleme. Kararlar: K-024, K-028, K-036.
- **Tetikleyiciler.** Sunucu zamanlayıcısı (cron); uygulamanın açılışı (yol haritası eşitlemesi); kullanıcının yardım istemesi.
- **Girdiler / çıktılar.** Girdi: kayıtlar, politika parametreleri, sürüm dosyası `tedarik/data/roadmap.json`, kılavuz dosyaları. Çıktı: bildirimler, durum değişiklikleri, üretilen görevler, yedek dosyası, yol haritası görünümü, yardım içeriği.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
| --- | --- | --- |
| Sunucu işletmeni | Zamanlayıcıyı kurar ve yedekleri korur | Sunucu erişimi |
| Sistem (`SYSTEM`) | Periyodik işleri çalıştırır | Kod içinden yazar |
| Yönetici | Yol haritasına kurum maddesi ekler; sürüm maddesinin hedef dönemini ve kurum notunu düzenler | `roadmap_items` yazma rol listesi yalnızca Yöneticidir |
| Tüm kullanıcılar | Yol haritasını ve kılavuzları okur | Okuma seviyesi ve kullanıcı oturumu |

### Süreç akışı
```mermaid
flowchart TD
  A["Zamanlayıcı: 02:17 veritabanı yedeği"] --> B["Zamanlayıcı: 04:23 CMDB senkronu"]
  B --> C["Zamanlayıcı: 04:41 hatırlatmaları çalıştırır"]
  C --> D["Sistem: istisna sürelerini bitirir, kontrol görevlerini üretir, gösterge anlık görüntüsü alır"]
  D --> E["Sistem: kişi başına sabah özeti üretir"]
  E --> F["Sistem: kuyruğu gönderir"]
  F --> G["Zamanlayıcı: 05:43 otomatik kontrolleri çalıştırır"]
  H["Zamanlayıcı: 10 dakikada bir kuyruğu gönderir"]
  I["Sistem: her açılışta yol haritasını sürüm dosyasıyla eşitler"] --> J["Yönetici: hedef dönem ve kurum notu girer"]
  K["Kullanıcı: Kullanım Kılavuzu veya ? ile yardım açar"] --> L["Sistem: rolüne göre kılavuz ve ekranın bölümünü gösterir"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
| --- | --- | --- | --- |
| 1 | Zamanlayıcı (02:17) | Veritabanı yedeğini alır | PostgreSQL özel biçimde yedeklenir, SHA-256 özeti yazılır. Aynı sunucuda tutulur; 14 günden eski yedek silinir. Kurulum öncesinde ayrıca yedek alınır |
| 2 | Zamanlayıcı (04:23) | CMDB senkronunu çalıştırır | bkz. Bölüm 08 |
| 3 | Zamanlayıcı (04:41) | Sabah özeti işini başlatır | Önce hatırlatmalar çalışır: geciken kanıt talepleri, sertifika bitişleri, toplayıcı gecikmesi, istisna hatırlatması ve süre dolumu, kontrol görevi üretimi ve gecikmesi, veri yönetişimi gösterge anlık görüntüsü, ihlal süresi, platform erişim gözden geçirmesi, kişisel veri hatırlatmaları. Ardından sabah özeti üretilir ve kuyruk gönderilir |
| 4 | Zamanlayıcı (05:43) | Otomatik kontrolleri çalıştırır | bkz. Bölüm 05 |
| 5 | Zamanlayıcı (10 dakikada bir) | Kuyruğu gönderir | 1.5 |
| 6 | Sistem | Açılışta yol haritasını eşitler | Sürüm maddeleri eklenir veya güncellenir. Dosyadan kalkan madde "Ertelendi" olur. Kurumun girdiği hedef ve not korunur |
| 7 | Yönetici | "+ Kurum maddesi" ekler veya sürüm maddesinde hedef ve not girer | Sürüm maddesinin diğer alanları değiştirilemez. "Tamamlandı" yapılan maddeye tamamlanma tarihi kendiliğinden yazılır |
| 8 | Kullanıcı | Kullanım Kılavuzu'nu veya "?" ile açık ekranın yardımını açar | Rolüne göre kılavuzlar önerilir; Türkçe katlamalı arama vardır. Kapalı modülün kılavuzu listelenmez. Ekran–bölüm eşlemesi koddadır |

Saatler sunucu saatine göredir. Sunucu UTC'de çalışıyorsa sabah özeti 07:41 TSİ'de gider.

### Durumlar ve geçişler
Yol haritası maddesi (`tdr_roadmap_items`):

```mermaid
stateDiagram-v2
  state "Planlandı" as planned
  state "Yapılıyor" as in_progress
  state "Bilgi bekleniyor" as blocked
  state "Tamamlandı" as done
  state "Ertelendi" as deferred
  [*] --> planned
  planned --> in_progress
  in_progress --> blocked
  blocked --> in_progress
  in_progress --> done
  planned --> deferred
  deferred --> planned
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
| --- | --- | --- | --- |
| Planlandı | Sıradaki geliştirme | Sürüm dosyası; kurum maddesinde Yönetici | Sürüm maddesinin durumu dosyadan gelir |
| Yapılıyor | Geliştirmede | Sürüm dosyası / Yönetici | Aynı |
| Bilgi bekleniyor | Kurumdan bilgi veya karar gerekir ("Kurumdan beklenen") | Sürüm dosyası / Yönetici | Aynı |
| Tamamlandı | Sürüme girdi | Sürüm dosyası / Yönetici | Tamamlanma tarihi kendiliğinden yazılır |
| Ertelendi | Ertelendi veya sürüm dosyasından kalktı | Sistem / Yönetici | Dosyadan kalkan madde silinmez |

Geçişlerde sırayı zorlayan bir kural yoktur. Kurum maddesinde her durum seçilebilir.

### İş kuralları
| No | Kural | Uygulama |
| --- | --- | --- |
| PLT-İK-87 | İstisnanın süresinin dolması ve kontrol görevlerinin dönemsel üretimi günlük sabah özeti işinde yapılır (bkz. Bölüm 05) | Sistem otomatik yapar (zamanlayıcıya bağlı) |
| PLT-İK-88 | Hatırlatmalar tekrar anahtarıyla yazılır; aynı anahtarlı hatırlatma ikinci kez kuyruğa girmez. Anahtar olaya göre gün, ay veya son tarihi içerir | Sistem otomatik yapar |
| PLT-İK-89 | Sürüm maddesinde yalnızca "Hedef dönem" ve "Kurum notu" değiştirilebilir | Sistem engeller ("Sürümle gelen maddede yalnızca hedef ve kurum notu değiştirilebilir; kendi maddenizi ekleyebilirsiniz") |
| PLT-İK-90 | Kılavuzu oturum açmış iç kullanıcı ve dış denetçi okur (K-036); makine ve toplayıcı anahtarı okuyamaz | Sistem engeller |
| PLT-İK-91 | Yedekler 14 gün tutulur | Sistem otomatik yapar (betikte sabit) |

### Kabuller
- `PLT-KB-33` Kılavuzlar uygulamayla aynı sürümde dağıtılır. Ekran davranışını değiştiren her değişiklik kılavuzu da günceller (K-036).
- `PLT-KB-34` Yol haritası sürüm dosyasından eşitlenir. Kurum sürüm maddelerinin içeriğini değiştiremez, kendi maddesini ekler (K-028).
- `PLT-KB-35` Periyodik işler uygulama içinde değil, sunucu zamanlayıcısında tanımlıdır; kurulum betiği kurar.

### Varsayımlar
- `PLT-V-23` Sunucu zamanlayıcısı kurulu ve çalışır durumdadır; sunucu saati UTC'dir. Geçersizse: hatırlatma, süre dolumu ve özet hiç çalışmaz veya kurum saatine göre yanlış saatte çalışır.
- `PLT-V-24` Veritabanı yedeği sunucu dışına kurum tarafından kopyalanır, sır anahtarı dosyası da ayrıca yedeklenir. Geçersizse: sunucu kaybında hem veri hem bağlantı sırları kaybolur.

### İstisnalar ve hata durumları
Periyodik iş çıktısı atılır; hata kullanıcıya veya Yöneticiye ulaşmaz. Zamanlayıcı çalışmazsa süresi geçen istisna "Onaylandı" görünmeye devam eder; sağlık kontrolü bunu "süresi geçmiş açık istisna" olarak işaretler. Yedek boş çıkarsa iptal edilir ("Yedek boş; iptal").

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
| --- | --- | --- | --- |
| Yol Haritası (`tdr_roadmap_items`) | Özellik planı | `key` ("Anahtar"), `module`, `phase` ("Faz"), `title` ("Özellik"), `status`, `needs` ("Kurumdan beklenen"), `decision` ("Karar kaydı"), `completed_on`, `target` ("Hedef dönem"), `note` ("Kurum notu"), `source` ("Sürümle gelen" / "Kurum maddesi") | Değişebilir; `key`, `source`, sıra salt okunur |
| Kılavuzlar (`tedarik/data/kilavuz/`) | Kullanım kılavuzu | Markdown dosyaları | Sürümle gelir; tablo değildir |

### Kontroller, izlenebilirlik ve raporlama
Hatırlatmalar bildirim kutusunda izlenir (1.5). Yol haritası faz, ilerleme ve "Kurumdan beklenen" listesini verir. Yol haritası genel aramaya girmez; kılavuzun kendi Türkçe katlamalı araması vardır.

### Diğer süreçlerle bağ ve entegrasyon
Hatırlatmaların iş kuralı ilgili bölümdedir: kanıt talebi ve sertifika (bkz. Bölüm 06), istisna ve kontrol görevi (bkz. Bölüm 05), ihlal (bkz. Bölüm 04, Bölüm 10), toplayıcı ve göstergeler (bkz. Bölüm 09), kişisel veri (bkz. Bölüm 10). Otomatik kontrol işi kontrol test sonuçlarını üretir (bkz. Bölüm 05). CMDB senkronu CI risklerini üretir (bkz. Bölüm 08).

### Açık noktalar ve öneriler
- `PLT-AN-45` **[Risk]** Periyodik işlerin çıktısı atılır ve çalışıp çalışmadıkları izlenmez. İstisna süre dolumu ve kontrol görevi üretimi bu işlere bağlıdır. Otomatik kontroller sabah özetinden sonra çalıştığı için o günün kontrol sonuçları özete girmez. Öneri: her işin son çalışma zamanını ve sonucunu kaydedin; sağlık kontrolüne "periyodik iş gecikti" maddesi ekleyin; otomatik kontrolü özetten önceye alın. **Giderildi (2026-12-07):** Her zamanlanmış iş (bildirim gönderimi, hatırlatma ve özet, otomatik kontroller, CMDB, yedek, sunucu dışı kopya, geri yükleme denemesi) çalışmasını değiştirilemez `job_runs` kaydına yazar: süre, durum, özet ve hata. Hata veren iş Yöneticilere bildirilir. **Yönetim → Zamanlanmış İşler** ekranı her işin son durumunu gösterir; hata veren, `jobs.max_age_hours` politikasındaki süreden eski veya hiç çalışmamış iş sağlık kontrolünde yüksek önemde görünür. Sıra değişti: CMDB 06:53 → otomatik kontroller 07:13 → özet 07:41 (TSİ); özet o sabahın sonuçlarını içerir (K-049).
- `PLT-AN-46` **[Çelişki]** K-036 dış denetçinin kılavuzları okuyabildiğini söyler, ancak dış denetçinin izinli yolları yardım yollarını içermez ve dış denetçi 403 alır. Öneri: yardım yollarını dış denetçinin izinli yollarına ekleyin. **Giderildi (2026-12-08):** Dış denetçinin izinli yollarına kılavuz uçları (`/help`, `/help/search`, `/help/guide`) eklendi; dış denetçi kılavuzu okur, yazma yolu açılmadı (PLT-İK-26, PLT-İK-90, K-060 md. 4). Test: `tests/test_bolum01_05_celiski.py` (DisDenetciKilavuz).
- `PLT-AN-47` **[Risk]** Yedek yalnızca aynı sunucuda ve 14 gün tutulur. Sır anahtarı dosyası yedeğe girmez. Geri yüklemenin sınandığına dair bir kayıt yoktur. Öneri: sunucu dışı ve şifreli kopya alın, anahtarı ayrı saklayın, dönemsel geri yükleme denemesini kayda bağlayın. **Giderildi (2026-12-07):** Yedekten sonra yedek, özeti ve sır anahtarı tek pakette kurumun sertifikasına şifrelenir (CMS, AES-256) ve `scp` ile başka sunucuya gönderilir; sunucuda yalnızca açık anahtar durur, hedefin sunucu kimliği sabittir. Ayda bir en son yedek ağsız geçici bir PostgreSQL konteynerine yüklenip tablo ve kayıt sayıları okunur; sonuç `restore.test` iş kaydıdır. Kopya yapılandırılmamışsa iş "atlandı" görünür (K-049, `docs/DAGITIM.md`).

## 1.9 İzlenebilirlik

| Alt süreç | Kod (modül / kaynak) | Kararlar | Kılavuz |
| --- | --- | --- | --- |
| 1.1 Kimlik doğrulama ve oturum | `tedarik/auth.py`, `tedarik/session.py` (`tedarik/vendor/identity.py`, `tedarik/vendor/entra_auth.py`), `tedarik/login.py`, `tedarik/mfa.py`, `tedarik/qr.py`, `tedarik/http.py`, `tedarik/config.py`, `tedarik/bootstrap.py`; `users`, `auth_sessions`, `entra_subjects`, `tdr_user_totp`, `tdr_login_challenges` | K-010, K-012, K-013, K-024, K-062, K-073 | 00-baslarken, 30-sss |
| 1.2 Kullanıcı ve rol yönetimi, birim kapsamı | `tedarik/auth.py`, `tedarik/roles.py`, `tedarik/accounts.py`, `tedarik/login.py`, `tedarik/crud.py` (`check_scope`), `tedarik/modules/platform_access.py`; `tdr_user_roles`, `tdr_user_units`, `tdr_user_access`, `tdr_user_audits`, `tdr_platform_access_reviews`, `tdr_platform_access_items` | K-004, K-012, K-035, K-042, K-062 | 10-yonetici, 30-sss |
| 1.3 Ortak kayıt kuralları | `tedarik/schema.py`, `tedarik/crud.py`, `tedarik/http.py`, `tedarik/audit.py`, `tedarik/migrate.py`; `tdr_audit_log`, `tdr_sequences`, `tdr_idempotency`, `tdr_schema_migrations` | K-003, K-004, K-009, K-011, K-017, K-045, K-062 | 10-yonetici, 30-sss |
| 1.4 Politika parametreleri | `tedarik/modules/core.py` (`POLICIES`, `DEFAULT_POLICIES`, `POLICY_RULES`) ve modüllerin `policy(...)` çağrıları; `tdr_policies` | K-006, K-017, K-062 | 10-yonetici |
| 1.5 Bildirimler ve entegrasyonlar | `tedarik/notify.py`, `tedarik/modules/integrations.py`, `tedarik/ai.py`, `tedarik/servicenow.py`, `tedarik/mcp_client.py`, `tedarik/secretbox.py`; `tdr_integrations`, `tdr_notifications` | K-008, K-021, K-024, K-025, K-027, K-062 | 10-yonetici, 30-sss |
| 1.6 Veri aktarımı | `tedarik/modules/transfer.py`, `tedarik/vendor/xlsx_io.py`, `tedarik/dataio.py`; `tdr_import_batches`, `tdr_import_rows`, `tdr_source_refs` | K-007, K-017, K-037, K-044, K-062 | 00-baslarken, 10-yonetici, 30-sss |
| 1.7 İş takibi ve izleme | `tedarik/modules/dashboard.py`, `tedarik/modules/insights.py` (`calendar`, `my_work`, `health`, `snapshot_health`, `search`, `model`); `tdr_health_snapshots` | K-022, K-038, K-043, K-044, K-062 | 00-baslarken, 14-goruntuleyici |
| 1.8 Periyodik işler, yol haritası ve yardım | `deploy/deploy.sh`, `deploy/backup.sh`, `tedarik/notify.py` (`REMINDERS`), `tedarik/grc_run.py`, `tedarik/cmdb_sync.py`, `tedarik/modules/core.py` (`roadmap_items`), `tedarik/help.py`, `tedarik/data/kilavuz/` | K-024, K-028, K-036 | 10-yonetici |
