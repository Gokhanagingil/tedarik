# Durum

Son güncelleme: 2026-12-09 · Aşama: uygulama tedarikçi portalından **GRC platformuna** dönüştü (K-016 – K-020; adı sonra belirlenecek, `TEDARIK_APP_NAME`). Test sunucusu: https://tedarik.204-168-247-101.sslip.io (sentetik demo verisi). KS GRC artık kullanılmıyor (K-016).
Bu dosya her çalışma oturumunun sonunda güncellenir: kararlar, yapılanlar, sıradaki adımlar.

## Kararlar (özet)

Ayrıntı `docs/KARARLAR.md` içinde.

- KS GRC (`control` reposu) ile aynı kurallar: Python 3.12, web çatısı yok, derlemesiz istemci (K-001).
- Veritabanı: üretimde PostgreSQL, geliştirme ve testte SQLite; kod iki motorda çalışır (K-011, 2026-11-13).
- Tedarikçi ve Angajman ayrı kayıtlar.
- Tablolar `tdr_` önekli, uç noktalar `/api/tdr` altında. İstisna: kimlik tabloları KS GRC ile ortak (K-013).
- Entra rol değerleri `KS.TDR.*`; `entra_auth.py` kopyasına tek, belgelenmiş yama (K-012).
- Süreçler veri olarak tanımlı; kaynak bulma modülü hazır ama kapalı.
- Entegrasyon: MCP uygulaması REST API'ye yazar.
- Test sunucusunda TLS: sslip.io adı, projeye ait Caddy, 443/TLS-ALPN-01; 80. porttaki uygulamaya dokunulmaz (K-014).
- KS GRC iş modeli bu altyapıda (`grc` modülü); kurumsal ve tedarikçi riskleri tek risk kaydında (K-015).
- KS GRC kullanılmıyor; bu uygulama GRC platformudur (K-016). Kayıt kodları sunucuda üretilir (K-017).
- Kurumsal risk yönetimi ISO 31000'e göre; her risk bir şirkete (kendi şirketimiz / müşteri) bağlı (K-018).
- CMDB: ServiceNow Table API'den salt okunur senkron veya MCP itmesi; CI kuralları kurumsal risk açar (K-019).
- İş sürekliliği ISO 22301'e, doküman yönetimi ISO 9001 7.5'e göre (K-020).
- Portal ServiceNow MCP sunucusuna standart MCP istemcisiyle bağlanabilir (K-021).
- Kısıtlı kanıt yalnızca Yönetici, Denetçi ve yükleyene açık; denetim arşivi (K-022).
- Standart kütüphanesi (yalnızca tam metniyle dağıtılabilenler: NIST), madde ilişkileri, bulgu etkisi, entegre denetim (K-023).
- Entegrasyonlar arayüzden tanımlanır, sırlar şifreli; bildirimler kuyrukla gider (K-024). Yapay zekâ insan onaylı, SDK isteğe bağlı (K-025).
- Güvence ve uyum iş akışları (K-026); olay, kayıp, KVKK ihlali, RCSA, nicel risk, erişim gözden geçirme, kriz, ServiceNow görev (K-027).
- Veri yönetişimi Faz 1: veri sözlüğü ve katalog; ham veri platforma gelmez; dosyayla içe aktarım ve şema değişikliği geçmişi;
  dört gözlü iş sözlüğü; uygulama içi yol haritası (K-028).
- Veri yönetişimi Faz 2: kişisel veri keşfi (yerel doğrulama, yalnızca sayılar), VERBİS envanteri, saklama/imha, risk puanı,
  veri talepleri, ilgili kişi başvuruları (30 gün), VKED, ihlal ↔ veri varlığı (K-029).
- Veri yönetişimi Faz 3: kurum ağında çalışan toplayıcı meta veriyi iter (platform kaynağa bağlanmaz, parola tutmaz); kaynak başına
  tek seferlik gösterilen anahtar; bağlayıcı geliştirme kiti; gecikme/hata ve şema değişikliği bildirimi; toplu kaldırma eşiği (K-030).
- Veri yönetişimi Faz 4: tablo/kolon düzeyi soy kütüğü (elle, Excel, dbt, OpenLineage), etki analizi ve planlanan değişiklik
  bildirimi, akış şeması, kişisel verinin soy kütüğü boyunca önerilmesi (K-031).
- Veri yönetişimi Faz 5: kodsuz kalite kuralları toplayıcıyla kurum ağında çalışır (yalnızca sayılar; SQL toplayıcıda kurulur,
  özel SQL yerel izinle), başarısızlık bulgu/DÖF veya GRC kontrol sonucu, profil, hacim anomalisi, skor kartı (K-032).
- Veri yönetişimi Faz 6: KVKK ve GDPR tam metni resmî kaynaktan; madde başına boşluk analizi (göstergeler, kontroller,
  değerlendirme, bulgu/DÖF), KVKK–GDPR eşlemesi (K-033). Yapay zekâ sistemleri envanteri ve AB Yapay Zekâ Tüzüğü risk
  sınıflandırma sihirbazı (sınıf elle girilmez), veriye ve KVKK envanterine bağlı açıklar (K-034).
- Rol ve yetki matrisi koddan hesaplanır (Yönetim → Kullanıcılar); kurulum birden çok alan adını birlikte sunar (K-035).
- Kılavuzlar uygulamanın parçası (K-036); veri taşıma kullanıcısız, motor bağımsız döküm (K-037).
- Kontrol görevleri: sahibin/uygulayıcının dönemsel veya olaya bağlı icrası, sahibin onayı; denetçinin testi ayrı ve icra
  kayıtlarını örnekler (K-038).
- Süreç kategorileri ISO/IEC 20000-1 madde yapısıyla önerilir, yönetici düzenler; süreçler arası girdi/çıktı kayıt olarak
  tutulur, Süreç Haritası'nda ilişki diyagramı ve kategori görünümü (K-039).
- Doküman yaşam döngüsü: klasörler, tür–süreç kodu (PR-OLY-001), hazırlayan–kontrol eden–onaylayan, revizyon nedeni,
  arşiv (yerine geçen, saklama bitişi), süreç–prosedür–talimat–form hiyerarşisi, süreç bazlı erişim (K-040).
- Veri yönetişimi tanımları: düzenlenebilir kritiklik seviyeleri (DAMA/BCBS 239 önerisi, CDE ve kalite kuralı gerekliliği,
  dayanak doküman) ve gizlilik sınıfı tanımları; kayıt (satır) düzeyinde terim bağı ve kod tablosu eşleme (platform kaydı
  okumaz); kalite kuralı ↔ terim; hedefli ve geçmişli göstergeler (CMDB'ye göre kataloglanma, sözlükle ilişkilendirme) (K-041).
- Firma modeli: bir tüzel kişi bir kez kaydedilir (`tdr_suppliers` = firma, ekranda "Firmalar"); tedarikçi, müşteri, iş
  ortağı, bayi, danışman, belgelendirme kuruluşu, bağımsız denetçi, düzenleyici, grup şirketi, diğer ilişkileri
  `tdr_firm_relations` satırlarıdır. Tedarikçi durumu, kritiklik ve segment tedarikçi ilişkisine aittir; tedarikçi sayımları
  yalnızca tedarikçi ilişkisini kapsar. Müşteri şirketi (risk kapsamı, K-018) firmaya bağlıdır. Yeni kodlar FRM-, eski TED-
  kodları korunur (K-044).
- Görünürlük kuralı (`row_filter`, `can_read`) her okuma yolunda aynı: liste, kayıt, arama, dışa aktarma, bağlam ucu, sabah
  özeti. İçe aktarma hedefin yazma yetkisini ister. Tekrar koruması kullanıcıya bağlı 24 saatlik önbellek; `Resource.private`
  alanı API'de yer almaz. Dış denetçi yalnızca Denetçi rolünde. Oturum ve zamanlanmış iş aynı kimliği kurar (K-045).
  Atanan kişi işlemleri (RCSA yanıtı, veri talebi kararı) en az Yazma seviyesi ister (K-046).
- Görev ayrılığı: onaylayan; hazırlayan, son düzenleyen, gönderen ve teslim edenden farklıdır. Kritik/yüksek kontrolde dört
  göz, Yöneticinin vekâleten onayı gerekçeli. Test bağımsızlığı, iştah eşiği yalnızca Yönetici, son Yönetici korunur;
  kapsamlar politikadan düzenlenir (K-047).
- Kayıt bütünlüğü: sonuçlanmış kayıt veritabanında kilitli (`Resource.locked_when`); sonuçlanmış denetim gerekçeli
  düzeltmeyle değişir ve rapor mühürlü sürüm olarak saklanır; göstergeler sunucu kayıt zamanına ve tamamlanmış kayda
  dayanır; kapatılmış risk yeniden kullanılmaz; giriş/çıkış ve önceki değerler izde (K-048).
- İşletim: her zamanlanmış iş `job_runs` kaydına yazar, hata Yöneticilere bildirilir, gecikme sağlık kontrolünde; yedeğin
  şifreli sunucu dışı kopyası ve aylık geri yükleme denemesi; kapalı kanal "atlandı" kaydı; rol alıcıları giriş rolünün
  kaynağından; geçici parola süreli, parola geçmişi (K-049).
- Kişi alanları (sahip, sorumlu, gözden geçiren...) kullanıcı adını tutar; yazılırken kullanıcıya çevrilir, eşleşmeyen ad
  kişinin işleminde reddedilir; İşlerim ve görev eşleşmesi yalnızca kullanıcı adıyla; eski metinler göçle eşlenir; angajman
  iş sahibince dönemsel gözden geçirilir (K-050).
- SLA ölçümü değişmez, gerekçeli düzeltme satırıyla düzeltilir; ölçüm ve olay kaynağı sunucuda yazılır; anket koşulu
  önce gösterilen etkin soruya bağlanır; kaldırılan şablon yalnızca yeni kampanyayı durdurur; süresi geçen kampanya sabah
  kapanır; risk sinyali için en az yanıt `survey.signal_min_responses` (K-052).
- Risk: iştah beyanı risklere Yönetici uygulamasıyla yansır; `risk.levels` doğrulanır ve değişince seviyeler yeniden
  hesaplanır; önlem katkısı %80 ile sınırlı, başarısız/pasif kontrole dayanan önlem sayılmaz; dövizli kayıp olay
  tarihindeki kurla TL karşılığından toplanır; RCSA kaleminden tek bulgu; portföy kapsamı ve ortak neden (K-053).
- Bölüm 01–10'daki açık [Risk] maddeleri K-054 – K-059, [Çelişki] maddeleri K-060 – K-061 ile kapandı. Ayrıntı her kararda ve
  "Yapılanlar"da.
- Platform ortak işleyişi: oturum süreleri ve eşikler politika parametresidir; her parametrenin doğrulayıcısı vardır;
  parametre değişikliği gerekçelidir; mevzuat süreleri dört gözle değişir; eşzamanlı düzenleme `If-Match` ile korunur;
  deneme çalıştırması gerçek kurallarla çalışır; sağlık puanının günlük geçmişi tutulur (K-062).
- Kurum sunucusu: ayarlar `/opt/tedarik/settings.env` içindedir. Erişim üç biçimde kurulur: yerleşik Caddy ile kurum
  sertifikası veya Let's Encrypt, ya da kurumsal ters vekil (`TEDARIK_PUBLIC_URL`, `TEDARIK_BIND`). Çıkış vekili ve modül
  seçimi de bu dosyadadır. Compose dosyası elle değiştirilmez (K-063).

## Varsayımlar (Gökhan Bey'in onayıyla)

- Hedef ortam KS GRC'nin kurumsal profiliyle aynı: Docker, TLS sonlandıran ters vekil, tek kiracılı Entra.
- Portalı yalnızca iç kullanıcılar kullanır; anketleri iç kullanıcılar yanıtlar.
- Tek kiracı; içinde birden çok şirket (grup şirketleri ve müşteriler) kayıtlıdır.
- SAP ve Dynamics sütun başlıkları tahminidir (`transfer.py` içindeki `ALIASES`).
- Başlangıç tedarikçi tipleri ve değerlendirme kriterleri öneridir.

## Yapılanlar

- Temel katman: yapılandırma, şema kaydı, veritabanı, ortak kayıt işlemleri, yönlendirici, güvenlik başlıkları, köken denetimi, tekrar koruması, denetim izi.
- Yetki: beş rol, en az yetkili MCP anahtarı. Anonim erişim açılmaz.
- Modüller: `core`, `performance`, `surveys`, `risks`, `documents`, `grc`, `cmdb`, `continuity`, `transfer`, `dashboard`, `insights`, `datagov` (açık); `workflow`, `sourcing` (kapalı).
- **Adım 1 (2026-11-13): KS GRC tam incelendi** (commit `7720f4b`). `docs/UYUM_SOZLESMESI.md` içindeki "Doğrulanacak" satırları kapatıldı. Düzeltilen farklar:
  - Tekrar koruması: anahtar biçimi `[A-Za-z0-9_.:-]{8,160}`, kanonik JSON özeti, alındı okunmadan önce yazma kilidi (eşzamanlı 8 tekrar tek kayıt üretir).
  - Denetim izi: KS GRC `activity_log` sütun adları (`occurred_at`, `method`, `object_type`, `object_id`, `description`); gizli alanlar maskelenir; anket yanıtı artık iz bırakıyor.
  - Risk: KS GRC alan adları ve kodları (`in_treatment`, `response_strategy`, `review_date`), risk ifadesi (neden, olay, etki), olasılık ve etki risk kaydında, değerlendirme anlık görüntüsü ve o anki iştah, ayrı ve değişmez `risk_decisions` tablosu, değişen riskte yeniden değerlendirme, yeniden açma kuralları, açık faaliyetle kapanış yasağı, iştah üstü kabulü yalnızca farklı bir Yönetici. Faaliyetler KS GRC `actions` yapısında.
  - Hata yanıtı: beklenmeyen hata ve SQL hatası 500 ile, ayrıntı sızdırılmadan.
  - `/api/health` kimlik ister (KS GRC gibi). Birden fazla `Origin` başlığı reddedilir.
- **Adım 2 (2026-11-13): Veritabanı temeli, PostgreSQL** (K-011).
  - `db.py`: motor bağımsız katman. PostgreSQL için bağlantı havuzu (`psycopg-pool`), UTC oturum saati, 30 saniye sorgu sınırı, isteğe bağlı şema (`TEDARIK_DB_SCHEMA`); `?` parametre çevirisi, `RETURNING id` ile eklenen kimlik, danışma kilidi (`db.lock`), ortak hata türleri, iki motorda aynı JSON çıktısı.
  - `schema.py`: tipli alanlar (`DATE`, `TIMESTAMP`, `DECIMAL`); PostgreSQL'de yerel tipler (DATE, TIMESTAMPTZ, NUMERIC(18,2), BIGINT kimlik), SQLite'ta KS GRC ile aynı tipler. Yabancı anahtar dizinleri kendiliğinden.
  - `migrate.py`: bildirimsel eşitleme + sürümlü göç kaydı (`tdr_schema_migrations`), açılış kilit altında, bağımlılık sırasıyla tablo açma; değişmez tablolarda iki motorda tetikleyici; KS GRC ile ortak kimlik tabloları (K-013).
  - Tüm tarih ve zaman alanları doğrulanır, zamanlar UTC'ye çevrilir. SQLite'a özgü SQL kaldırıldı.
  - Türkçe arama düzeltildi: `Örnek`, `ÖRNEK`, `ornek` aynı sonucu verir (önceden ASCII dışı büyük harfle başlayan arama iki motorda da boş dönüyordu). `%` ve `_` artık joker sayılmıyor.
  - `requirements.txt`: psycopg 3.3.9, psycopg-binary 3.3.9, psycopg-pool 3.3.3, typing-extensions 4.16.0; hash ile sabit, temiz ortamda doğrulandı.
  - CI: SQLite (ek paketsiz) ve PostgreSQL 16 matrisi.
- **Adım 3 (2026-11-13): Kimlik aktarımı.**
  - KS GRC `identity.py` (değiştirilmeden) ve `entra_auth.py` (K-012 yaması, 3 satır) `tedarik/vendor/` altında; test kaynakla farkı denetler. Uyarlama `session.py` içinde: çerez adları, ortam adları, rol listesi.
  - `local` modu: parola girişi, 5 dakikada 8 deneme sınırı, ilk girişte zorunlu parola değişimi, çıkış, `python -m tedarik.bootstrap create` ile ilk yönetici. Roller `tdr_user_roles` tablosunda.
  - `entra` modu: PKCE, MFA bağlamı, `KS.TDR.*` uygulama rolleri; kurumsal modda parola yolları ve kullanıcı açma kapalı; köken yapılandırılmış adresten.
  - Birim kapsamı: Birim Kullanıcısı yalnızca kendi biriminin angajmanına ve ona bağlı kayıtlara yazar (SLA, olay, değerlendirme, risk, faaliyet, ihtiyaç, teklif). Birimler `tdr_user_units`, yönetici atar.
  - `/api/me`, `/api/tdr/users` (liste, açma, güncelleme, devre dışı bırakma; devre dışı hesabın oturumu hemen kapanır). Anonim sayfa isteği `/login` sayfasına yönlenir.
  - Giriş ve parola sayfaları gerçek Chromium'da içerik güvenlik politikası altında denendi.
  - Belge: `docs/KIMLIK.md` (Entra kaydı, roller, davranış).
- **Adım 4 (2026-11-13): Excel.**
  - KS GRC `xlsx_io.py` değiştirilmeden kopyalandı; `defusedxml` aynı hashle.
  - Tek içe aktarma hattı XLSX ve CSV okur; Türkçe başlık ve seçim etiketi anlar; ilişkileri kodla çözer; GG.AA.YYYY ve Excel tarih sayısını tanır; her satır kendi geri alma noktasında (PostgreSQL'de hatalı satır işlemi bozmaz).
  - İçe aktarılabilenler: birimler, tedarikçi tipleri, ürün ve hizmetler, tedarikçiler (kaynak kimliği → kod → VKN → ad benzerliği), angajmanlar, sözleşmeler, SLA tanımları.
  - Uygulamanın ürettiği şablon: "Veri" sayfası (zorunlu sütunlar `*`) ve her sütunun izin verilen değerlerini anlatan "Açıklama" sayfası.
  - Dışa aktarım: kaynak bazında XLSX veya CSV, tüm portal tek çalışma kitabında; Türkçe başlık ve seçim, ilişkiler kodla; formül enjeksiyonu etkisizleştirilir.
  - `/api/tdr/metadata`: Türkçe alan ve seçim etiketleri, tipler, ilişkiler, kişinin yetkisi (arayüzün tek kaynağı). Her alanın etiketli olduğu testle denetlenir.
- **Adım 4a (2026-11-13): Anket motoru** (yeniden tasarlandı).
  - Üç kullanım: tedarikçi memnuniyeti, tedarikçi risk değerlendirmesi, bağımsız (tedarikçiden bağımsız) anketler.
  - Şablon: bölümler, 8 soru türü, ağırlık, seçenek puanı, koşullu gösterim, risk kategorisi ve eşiği; yayımlanınca donar, yeni sürüm kopyalanır; soru sırası tek istekte.
  - Kampanya: konu (yok / tedarikçi / angajman), katılım (davetli / herkes), anonimlik, tarih aralığı; toplu hedef (kritiklik seviyesiyle) ve toplu davet. Açılış şablonu dondurur.
  - Yanıt: "Anketlerim" listesi, taslak kaydetme, zorunlu ve koşullu soru denetimi, gönderilen yanıt değişmez.
  - Sonuç: yanıt oranı, genel, bölüm ve tedarikçi puanı, dağılımlar, NPS, metin yanıtları; anonimlikte en az yanıt eşiği; risk sinyalinden tek adımda tedarikçi riski; tedarikçi 360 için anket geçmişi.
  - İki örnek şablon taslak olarak gelir (öneridir, düzenlenebilir).
- **Adım 5 (2026-11-13): Arayüz.** KS GRC görsel diliyle (koyu kenar menü, aranabilir liste, sağda boyutlandırılabilir detay paneli), derlemesiz, dış kaynaksız, satır içi betik ve stil yok.
  - Genel bakış: göstergeler, "Dikkat gerektirenler" (tıklanınca filtreli liste), satır içi SVG grafikler.
  - Meta veriden üretilen liste, filtre, arama, sıralama, sayfalama, kayıt formu (alan bazında doğrulama ve sunucu hatası gösterimi), detay ve ilişkili kayıtlar; tüm kaynaklar için.
  - Tedarikçi 360: özet ve uyarılar, angajmanlar, son 12 ay göstergeleri, riskler, anket puanları, sözleşmeler, kişiler ve sorumluluklar.
  - Risk: puan kartları, değerlendirme penceresi (canlı artık risk hesabı), kabul, kapanış ve yeniden açma (iştah istisnası uyarısıyla), değerlendirme ve karar zaman çizelgesi.
  - Anket: şablon kurucu (bölüm, soru türü, seçenek puanı, koşul, risk eşiği, sıralama, kaldır/geri al, önizleme, yayımla, yeni sürüm), kampanya (değerlendirilenler, toplu davet, aç/kapat, sonuçlar, risk sinyalinden risk aç), Anketlerim ve yanıt formu (otomatik taslak kaydı, ilerleme, koşullu sorular, eksik soruya kaydırma).
  - Aktarım sihirbazı (tür → dosya → deneme → uygula, sürükle-bırak, şablon indirme), dışa aktarım, kullanıcı yönetimi (geçici parola bir kez gösterilir).
  - Klavye: `/` arama, `Esc` panel ve pencere kapatma, satırlarda Enter. Dar ekran düzeni.
  - `scripts/browser_smoke.py`: gerçek Chromium'da her ekran ve ana akışlar; konsol hatası kabul edilmez. CI'da ayrı iş.
- **Adım 6 (2026-11-13): Dağıtım.** `Dockerfile` (KS GRC düzeni), `deploy/compose.yaml` (PostgreSQL 16 iç ağda, uygulama yalnızca 127.0.0.1:18090, kaynak sınırları, salt okunur, root olmayan), `deploy/deploy.sh` (sırları sunucuda üretir, önce yedek, ilk yönetici, sağlık denetimi, diğer konteynerlerin değişmediğini doğrular), `deploy/backup.sh` (günlük pg_dump, özet, 14 gün), `.github/workflows/deploy.yml` (elle başlatılır, önce testler). Yan yana çalışan ilgisiz bir konteynerle prova edildi: kurulum, güncelleme, yedek, geri yükleme, Docker yeniden başlatması. Belge: `docs/DAGITIM.md`.
- **Adım 7 (2026-11-13): Periyodik işler.** `policies` tablosu çekirdeğe taşındı (her kurulumda var). Kritiklik seviyesine göre değerlendirme ve anket sıklığı (`review.cadence_months`, `survey.cadence_months`) ve uyarı süresi politikadır; yönetici arayüzden değiştirir. `GET /api/tdr/schedule` ve "Takvim" ekranı: geciken ve yaklaşan değerlendirme, anket ve risk gözden geçirmeleri; pano uyarıları. Not: hatırlatma e-postası yok (uygulama dışarıya ileti göndermez; KS GRC ile aynı ilke).
- CI düzeltildi: iş akışı dosyasındaki YAML hatası yüzünden adım 3'ten beri CI işleri hiç başlamamıştı. Paketsiz kurulumda Entra modu artık anlaşılır bir hatayla durur.
- **Test sunucusuna kurulum (2026-11-15):** 204.168.247.101 (Hetzner, Ubuntu 24.04). Sunucuda `tedarik-deploy` kullanıcısı (anahtarla giriş, parolasız sudo) açıldı; root girişi yalnızca anahtarla (varsayılan). Docker (Ubuntu paketleri) kuruldu. GitHub Actions "Deploy Tedarik (isolated)" işiyle kuruldu; sunucudaki mevcut nginx (80) ve yerel PostgreSQL (127.0.0.1:5432) uygulamasına dokunulmadı. Uygulama `127.0.0.1:18090`; ilk yönetici `tdradmin`.
- **TLS (2026-11-15, K-014):** `https://tedarik.204-168-247-101.sslip.io`. Let's Encrypt sertifikası (TLS-ALPN-01), HSTS, CSP, Secure çerez. Kurulum işi dışarıdan sertifika, başlık ve anonim 401 denetimi yapar. Sunucudaki diğer uygulama (nginx :80) etkilenmedi.
- **Demo verisi (2026-11-15):** `python -m tedarik.demo` (kurulumda `seed_demo`). Sentetik şirket: 10 birim, 28 ürün/hizmet, 45 tedarikçi (`DMO-` kodlu), 61 angajman, 57 sözleşme, 12 aylık SLA ölçümü, performans olayları ve değerlendirmeler, risk değerlendirme/karar/faaliyetleri, 3 anket kampanyası ve yanıtları; GRC: 3 standart (ISO/IEC 20000-1, CIS v8.1, ISO/IEC 27001 tedarikçi kontrolleri), 37 kontrol, 133 test sonucu, 4 denetim, 12 kanıt (dosyalı), 45 bulgu, 36 DÖF, 8 doküman, risk kataloğu ve 6 kurumsal risk. 9 demo kullanıcısı (her rol); geçici parolaları sunucuda yalnızca root'un okuyabildiği `/opt/tedarik/.demo-users` dosyasında. Yönetici, Kullanıcılar ekranından "Geçici parola ver" ile de yeni parola üretebilir. Demo yalnızca boş (veya yalnızca demo verisi olan) veritabanına yüklenir; iş kuralları uygulamanın kendi işlevleriyle uygulanır.
- **KS GRC taşıması (2026-11-15, K-015):** `tedarik/modules/grc.py`. Çerçeve (standart, madde + uygulanabilirlik bildirimi, süreç, hedef, doküman), kontrol ve eşlemeleri, değiştirilemez kontrol çalışmaları (dondurulmuş tanım, kaynak bilgisi, kanıt sürümü/SHA-256), denetim yaşam döngüsü (kapsam sürüm koruması, plan dondurma), kanıt dosya sürümleri (veritabanında, indirmede bütünlük doğrulaması), bulgu ve DÖF (doğrulama aşaması, görevler ayrılığı), uyum göstergesi (KS GRC anlamı), GRC genel bakış. İç otomatik kontroller portal verisini denetler (6 kural) ve her sabah çalışır (`/etc/cron.d/tedarik-grc`). MCP otomatik kontrol sonucu yazar (`POST /api/tdr/executions`). Tek risk kaydı (göç 1) ve risk kataloğu. Arayüz: Uyum Panosu, kontrol ayrıntısı (sonuç kaydet, şimdi çalıştır, eşlemeler), denetim çalışma alanı, kanıt sürümleri, bulgu ve DÖF akışları; genel bakışta uyum kartları.
- **Canlı kabul testi (2026-11-15):** `scripts/acceptance.py`, kurulum işinde `acceptance` girdisiyle HTTPS adrese karşı çalışır (23 senaryo: TLS ve güvenlik başlıkları, anonim erişim, tarayıcıda giriş ve zorunlu parola değişimi, 35 ekranın hatasız açılması, ana akışlar, hesap açma/sıfırlama, görüntüleyici sınırları, birim kapsamı, kanıt bütünlüğü, denetim → bulgu → DÖF → doğrulama → kapanış, iç otomatik kontrol, uyum göstergesi, risk, XSS, CSRF ve gövde sınırı, giriş hız sınırı, MCP en az yetki ve tekrar koruması, yanıt süreleri, telefon düzeni). Bulup düzelttikleri: telefonda filtre satırı yatay taşıyordu; vekil arkasında giriş hız sınırı tüm kullanıcıları tek adres sayıyordu (TEDARIK_TRUST_PROXY); yavaş ağda önceki ekranın geç yanıtı yeni ekranı eziyordu (yönlendiricide sıra numarası ve bekleyen yeniden çizim; tarayıcı testinde iki gerileme senaryosu). Son çalıştırma: 23/23 geçti (GitHub Actions çalıştırması 43710121994, 2026-11-15). Test sunucusunda "KABUL" işaretli birkaç kayıt (kanıt, bulgu, DÖF, risk, SLA ölçümü) ve devre dışı `kabul.*` hesapları bulunur; `kabul.yonetici` parolası kimsenin bilmediği rastgele bir değerdir.
- **GRC platformu dönüşümü (2026-11-15, K-016 – K-020).** Gökhan Bey'in 13 maddelik isteği:
  1. *Kontroller:* "Uyum ve denetim" menüsünde Kontroller, Kontrol Hedefleri, Denetimler, Bulgular, DÖF, Kanıtlar; kontrol hedefi detayında kontroller, etkinlik oranı ve ele aldığı riskler (eşleme düzenlenir).
  2. *Süreç haritası:* ISO 9001 süreç yaklaşımıyla yeniden çizildi (yönetim, ana değer zinciri, destek); her süreçte risk, kontrol (başarısız sayısı), doküman, BİA ve tedarikçi etiketi; süreç detayında girdi/çıktı, alt süreçler ve tüm bağlar. Süreçler artık çekirdekte (`process_type`, `parent_id`, `position`, `inputs`, `outputs`).
  3. *İlişkiler:* kontrol ↔ hedef ↔ süreç ↔ madde ↔ risk ↔ doküman ↔ bulgu ↔ BİA ↔ CI ↔ tedarikçi bağları; eksikler eklendi: hedef ↔ risk, doküman ↔ madde (`POST /documents/{id}/clauses`), bulgu → madde/süreç/risk/şirket ve kaynak, BİA → uygulama (CI)/tedarikçi/risk, plan → BİA/uygulama/doküman, tatbikat → bulgu. "İlişki Haritası" şemadan otomatik üretilir; "GRC Sağlık Kontrolü" 19 ilişki kuralını denetler (puan ihlal oranıyla).
  4/11. *Kurumsal risk (ISO 31000):* şirket (kendi/müşteri) zorunlu, süreç, birim, tehdit/fırsat, etki alanı, hedef risk, danışılan paydaşlar, kaynak (elle, tedarikçi, anket, CMDB kuralı); risk kriterleri (olasılık/etki ölçekleri), kategori iştahı ve toleransı, değerlendirme dönemleri (ilerleme), KRİ ve değişmez ölçümler, seviye (politika sınırlarıyla), Risk Panosu (ısı haritası, seviye, şirket, kategori, kaynak, dönem, KRİ, en yüksek riskler).
  5. *Menü:* tek sayfa uygulama; menü bir kez kurulur, tıklamada sayfa yenilenmez, kaydırma ve katlanmış gruplar korunur; etkin öğe görünür alana getirilir.
  6. *İş sürekliliği (ISO 22301):* BİA (etki matrisi → MTPD ve kritiklik, RTO ≤ MTPD, RPO, MBCO, uygulama/tedarikçi/risk bağımlılıkları, dört gözle onay), planlar (adımlar dört evrede, kurtarma sırası, kapsadığı BİA'lar, revizyon), tatbikatlar (hedef/gerçekleşen kurtarma süresi, sonuç, alınan dersler, bulgu → DÖF), Süreklilik Panosu.
  7. *GRC Takvimi:* denetim, tatbikat, risk dönemi, risk gözden geçirme ve faaliyet, kontrol testi, DÖF/bulgu hedefleri, doküman/BİA/plan gözden geçirme, kanıt geçerlilik sonu, sözleşme bitişi, anket ve tedarikçi değerlendirmesi; ay ve liste görünümü, tür süzgeci. Ayrıca "İşlerim".
  8. *Dokümanlar (ISO 9001 7.5):* taslak → onayda → yayımlandı → geçersiz; değişiklik özeti, atanmış onaylayan, dört göz, değişmez revizyon ve dosya (SHA-256), gözden geçirme sıklığı, gizlilik, saklama süresi, süreç ve madde bağı.
  9. *Arayüz:* Hetzner esintili açık tema (beyaz kenar menü, kırmızı vurgu), SVG ikonlar, üst çubuk ve Ctrl+K komut paleti (ekran ve kayıt araması), yönetici özeti (karşılama, sağlık puanı, alan kartları, 30 günlük ajanda, öncelikli iyileştirme alanları, ısı haritası), tüm detay panellerinde aynı düzen (durum çipleri, ölçü şeridi, sekmeler). Telefon düzeni denendi.
  10. *CMDB:* `tedarik/servicenow.py` (Table API, sayfalama, artımlı senkron, yeniden deneme), `python -m tedarik.cmdb_sync` (gece görevi), MCP itmesi, CI ilişkileri, CMDB Panosu ve CI detayı; BİA uygulamaları CMDB'den seçilir.
  11. *CI riskleri:* İS destek bitişi, uygulama destek bitişi, kritik yama, 100 günden uzun açık kalma; kural ve şirket başına kurumsal risk, etkilenen CI listesi, müşteri CI'ları müşteri riski olur.
  12. *Kodlar:* tüm kayıt kodları sunucuda üretilir ve değiştirilemez (K-017); içe aktarım ve ilişkiler ad veya kodla çözülür.
  13. *GRC incelemesi:* yukarıdaki ilişki eksikleri tamamlandı; ayrıca denetim kapsamına süreçler eklendi (ISO 9001 9.2; `process_ids`, "Son 12 ayda denetlenmemiş ana süreçler" kontrolü). Sağlık kontrolü 20 ilişki kuralını sürekli denetler.
  - Demo verisi genişledi: 6 şirket (3 grup şirketi, 3 müşteri), 30 süreçlik harita, 10 iştah beyanı, 4 risk dönemi, 10 yeni kurumsal risk (fırsat dahil), 7 KRİ, 39 CI (destek dışı, yama, açık kalma örnekleri), CMDB kural riskleri, 8 BİA, 4 plan, 5 tatbikat, revizyonlu ve dosyalı dokümanlar. Önceki sürümle yüklenmiş demoya bölüm bölüm eklenir (kullanıcılara dokunmaz).
  - Testler: 100 uçtan uca test (SQLite ve PostgreSQL 16), tarayıcı smoke testi (yeni ekranlar dahil) ve yerel kabul provası (23/23, 54 ekran).
  - Test sunucusuna dağıtıldı (commit `124cf98`): mevcut demoya yeni bölümler eklendi, göç 2 ve 3 uygulandı; canlı kabul testi 23/23 geçti, 54 ekran hatasız (GitHub Actions çalıştırması 43725941060, 2026-11-15).
- **Güvenlik, arşiv ve ServiceNow MCP (2026-11-15).** Gökhan Bey'in 4 maddelik isteği:
  1. *Güvenlik taraması:* bandit (orta ve üstü), pip-audit (sabitlenmiş bağımlılıklarda bilinen açık yok), detect-secrets
     (yalnızca incelenmiş yanlış pozitifler, `.secrets.baseline`) ve elle inceleme. Düzeltilenler: kısıtlı kanıt herkese
     açıktı (K-022); tatbikat uç noktası bulgu yazma yetkisini atlıyordu; ServiceNow istemcisi yönlendirmeyi izliyordu
     (Authorization başka sunucuya gidebilirdi) ve yanıt boyutu sınırsızdı; dış bağlantılar istemcide de http(s) ile
     sınırlandı. CI'a kalıcı `security` işi eklendi; CI PostgreSQL imajı özetle sabitlendi.
     *Entra ID + MFA:* PKCE, RS256/JWKS, kiracı, nonce ve Koşullu Erişim kimlik doğrulama bağlamı (`acrs`) zorunluluğu
     doğrulandı; olumsuz senaryo testleri eklendi (bağlamsız, başka kiracı/uygulama, süresi dolmuş, başka anahtarla
     imzalı belirteç). Sunucu Entra moduna geçebilir (`/opt/tedarik/entra.env` + sır dosyası), `python -m tedarik.entra_check`
     Microsoft uç noktalarını ve istemci sırrını gerçek ortamda denetler.
  2. *GRC uzmanı değerlendirmesi:* `docs/YOL_HARITASI.md`.
  3. *Denetim arşivi:* madde kodu (A.5.19, ISO 27001 5.22, 8.3.4) veya konu ile hangi denetimde hangi kontrolün test
     edildiği, sonucu ve o sonuca dondurulmuş kanıt sürümü (SHA-256); denetim dışı izleme sonuçları ve kanıt
     kütüphanesi. Denetim çalışma alanında "Bu kapsamın geçmişi" ve kontrol başına "Geçmiş"; madde ekranından arşive geçiş.
     Demo: önceki yıla ait, kanıtlı ve kapalı bir denetim.
  4. *ServiceNow MCP:* `tedarik/mcp_client.py` (Streamable HTTP, SSE, oturum, bearer veya OAuth istemci kimlik bilgisi);
     CMDB senkronu Table API veya MCP kanalından; "MCP bağlantısını sına" (araç listesi ve örnek kayıt). Sahte MCP
     sunucusuyla uçtan uca test edildi; gerçek sunucu adresi ve kimlik bilgisi bekleniyor.
  - Testler: 107 uçtan uca test (SQLite ve PostgreSQL 16, Entra testleri dahil), tarayıcı smoke testi.
  - Test sunucusuna dağıtıldı (commit `a9e2dd2`); canlı kabul testi 23/23 geçti, 55 ekran hatasız, görüntüleyici kısıtlı
    kanıtları göremiyor (GitHub Actions çalıştırması 43738880070, 2026-11-15).
- **Standartlar, entegrasyonlar ve GRC yol haritası (2026-11-15, K-023 – K-027).** Gökhan Bey'in 3 maddelik isteği:
  1. *Yol haritası maddeleri:* kanıt talepleri (kontrol başına tek talep, mevcut kanıtın yeniden kullanımı, kabul/iade),
     çalışma kâğıtları ve ikinci denetçi gözden geçirmesi, yönetim yanıtı, yazdırılabilir denetim raporu (yönetici özeti
     taslağı), risk bazlı denetim evreni ve yıllık plan, sertifikalar, süreli ve kapsamlı salt okunur dış denetçi hesabı,
     yükümlülük envanteri (KVKK/BDDK/TCMB/sözleşme), politika istisnaları, okundu beyanı, SoA raporu, RCSA, kayıp
     olayları, KVKK ihlal kaydı (72 saat geri sayımı), nicel risk (Monte Carlo, TL), erişim gözden geçirme, kriz modu
     (plan adımlarından görevler, günlük, gerçek olay tatbikatı), DÖF → ServiceNow görev, insan onaylı yapay zekâ
     (risk ifadesi, kanıt → kontrol, rapor özeti). Yönetim → Entegrasyonlar: e-posta (SMTP), Teams (Workflows web
     kancası), Entra ID + MFA, ServiceNow Table API, ServiceNow MCP, Claude; şifreli sırlar ve "Sına". Bildirim kutusu,
     olay → kanal tablosu, günlük iş özeti ve hatırlatmalar (zamanlanmış görev).
  2. *Standartlar:* NIST SP 800-53 Rev. 5.2.0 (1034 madde; 800-53A değerlendirme yöntemleri, 800-53B temel düzeyleri,
     2660 resmî ilişki) ve NIST CSF 2.0 (134 madde) tam metniyle kütüphanede; her kurulumda güncellenir. ISO ailesi,
     TS EN 50600 ve PCI DSS telif/lisans nedeniyle, CIS Controls kayıtlı lisans nedeniyle tam metin olarak bulunamadı ve
     isteğe uygun olarak hiç yüklenmedi; kurumun lisanslı kopyası Excel/CSV/JSON ile içe aktarılır. Madde ilişkileri
     (eşdeğer, alt küme, üst küme, kesişir, ilgili), çapraz eşleme içe aktarımı, metin benzerliğine dayalı öneri ve eşleme
     çalışma alanı; bulgunun başka standartlarda kesin/olası etkilediği maddeler; madde ekranında "ilişkili maddeler,
     ortak kontroller ve bu maddeyi etkileyen açık bulgular"; entegre denetim test planı (kontrol başına tek test ve tek
     kanıt; kontrolsüz ilişkili maddeler tek soru grubu → ortak kontrol). Demo: ISO/IEC 27001, 20000-1, CIS ve NIST
     arasında 36 örnek eşleme ve entegre bir denetim.
  3. *Sadeleştirme:* menü Uyum ve Denetim olarak ayrıldı, tedarikçi ve performans tek grupta; denetim çalışma alanı
     sekmeli (Özet, Test planı, Kanıt talepleri, Çalışma kâğıtları, Bulgular, Kanıtlar, Geçmiş); binlerce maddeye göre
     ağaçlı ve aranabilir madde seçici; büyük referanslarda aranarak seçim; İşlerim'e yeni iş türleri; takvime 8 yeni
     olay türü (yalnızca kaydı olan türler etiket olarak görünür); risk ayrıntısında 8 sekme 6'ya indi; sağlık
     kontrolüne 3 yeni kural; etkin kriz ve KVKK süresi için üst uyarı bandı.
  - Testler: 138 uçtan uca test (SQLite ve PostgreSQL 16), tarayıcı duman testi (89 denetim).
  - Test sunucusuna dağıtıldı (commit `8cd2880`): standart kütüphanesi kuruldu, demo verisine yeni bölümler eklendi;
    canlı kabul testi 23/23 geçti, 68 menü ekranı hatasız (GitHub Actions çalıştırması 43750698880, 2026-11-15).
    İlk denemede kabul betiği eski denetim ekranı metnini arıyordu; sekmeli test planına göre güncellendi.
- **Veri yönetişimi Faz 2 — KVKK ve sınıflandırma (2026-11-15, K-029).** Entegrasyon ve gerçek kaynak denemeleri sonraya bırakıldı.
  - *Kişisel veri keşfi:* düzenlenebilir kategori sözlüğüyle kolon adı, açıklama ve terimden öneri; tablo ekranında "Örnek veriyle
    doğrula" (TCKN, IBAN, kart, e-posta, telefon, IP tarayıcıda doğrulanır, yalnızca sayılar gönderilir; aynı tarama
    `python -m tedarik.pii` ile kaynağın yanında); öneri kabul/ret (toplu), kabul sınıfı en az Gizli/Çok gizli yapar.
  - *İşleme envanteri (VERBİS):* amaç, md. 5/md. 6 hukuki sebepler, kategoriler, ilgili kişi grupları, alıcılar, veri işleyenler ve
    DPA, yurt dışı aktarım (standart sözleşmede 5 iş günü bildirim kontrolü), saklama kuralı, tedbirler, aydınlatma metni; tablo ve
    kolon bağları; gözlenen ve beyan edilen kategori karşılaştırması; önem sırasıyla eksikler; VERBİS Excel/CSV.
  - *VKED:* gereklilik kuralı, dört göz. *Saklama ve imha:* kurallar, 6 aylık periyodik imha (kapsam oluşturma, kalem sonuçları,
    değiştirilemez tamamlanmış kayıt). *Risk puanı:* hassasiyet, hacim ve yönetişim açıklarından; risk kaydına aktarım.
  - *Veri talepleri:* erişim/çıkarma/maskeleme/anonimleştirme/takma ad; amaç sınırlaması, dört göz, sahip onayı, teknik sorumlu
    uygulaması. *İlgili kişi başvuruları:* 30 gün sayacı, kimlik doğrulama, incelenen tablolar (önerili), hatırlatma.
  - *Bağlantılar:* KVKK panosu (kişisel veri haritası, envanter dışı veri, riskli varlıklar, süreli işler); KVKK ihlal kaydında
    etkilenen tablolar ve önerilen kategoriler; Tedarikçi 360'ta "Kişisel veri" sekmesi; İşlerim, takvim, sağlık kontrolü.
  - Demo: keşif sonuçları (kabul, ret ve bekleyen), 5 işleme faaliyeti (eksikli ve eksiksiz), örnek saklama kuralları, tamamlanmış
    ve planlı periyodik imha, veri talepleri, başvurular (süresinde, süren, son günler), VKED'ler, ihlal bağlantısı, risk kaydı.
  - Testler: 153 uçtan uca test (SQLite ve PostgreSQL 16), tarayıcı duman testi KVKK akışıyla.
  - Test sunucusuna dağıtıldı (commit `8568ba0`): demo verisine KVKK bölümü eklendi; canlı kabul testi geçti (GitHub Actions
    çalıştırması 43761941759, 2026-11-15); CI (SQLite, PostgreSQL, tarayıcı, güvenlik) yeşil.
- **Veri yönetişimi Faz 3 — otomatik toplama (2026-11-15, K-030).** Gökhan Bey'den bilgi/onay bekleyen bağlayıcılar (SAP HANA,
  ServiceNow, Dynamics 365, Power BI gerçek bağlantısı) atlandı; yol haritasında "Bilgi bekleniyor".
  - *Toplayıcı:* `tedarik/collector.py`, platformdan tek dosya `tedarik-toplayici.pyz` (yalnızca Python standart kitaplığı).
    Komutlar: dene, topla (yalnızca yerel dosya), gonder (ön izlemeli), dosya-gonder, baglayicilar, ornek-ayar. HTTPS zorunlu,
    yeniden deneme, kaynak tarafındaki hata platforma bildirilir.
  - *Bağlayıcılar:* PostgreSQL (katalog, açıklama, birincil/yabancı anahtar, tahmini satır; oturum salt okunur), SQLite, genel SQL
    sürücüsü (kurumun DB-API sürücüsüyle platformdaki hazır sorgu: HANA, ABAP sözlüğü, SQL Server, Oracle, MySQL, Snowflake,
    Redshift; yer tutucu doldurulmadan çalışmaz), CSV klasörü (tip yerelde çıkarılır), hazır dışa aktarım dosyası; kurumun kendi
    bağlayıcısı tek `Connector` sınıfı (`docs/TOPLAYICI.md`). İsteğe bağlı yerel örnek doğrulama yalnızca sayıları gönderir.
  - *Kimlik ve güvenlik:* kaynak başına anahtar (bir kez gösterilir, SHA-256 özeti saklanır, yenileme/iptal); anahtar yalnızca
    `/api/tdr/collector/` uç noktalarını kullanır; oturum ve MCP anahtarı toplayıcı uç noktasına giremez. Gönderim etkin tabloların
    %30'undan fazlasını kaldıracaksa reddedilir (eşik toplayıcıda değiştirilebilir); boş gönderim reddedilir.
  - *Zamanlama ve bildirim:* beklenen sıklık (saatlik/günlük/haftalık/aylık/elle); cron ve Windows Görev Zamanlayıcı satırları
    ekranda hazır; gecikme ve hata teknik sorumluya bildirilir, sağlık kontrolü ve İşlerim'de görünür. Şema değişikliği
    (dosya veya toplayıcı) etkilenen tabloların veri sahibine ve veri yöneticisine kişi başına tek iletiyle gider; kişisel/kritik
    veri, terim bağı, onaylı veri setindeki kaldırma ve tip değişikliği "önemli"; kaynak başına tümü / yalnızca önemli / yok.
  - *Ekranlar:* kaynakta "Otomatik toplama" sekmesi, toplayıcı ekleme penceresi, anahtar penceresi (yalnızca bir kez), toplayıcı
    ekranı (durum, ayarlar, 5 adımlı kurulum, çalıştırma geçmişi), Toplayıcılar listesi (önce hatalı ve gecikmiş), panelde özet.
  - Demo: çalışan (S/4HANA, SQL sürücüsü), hata bildiren (Dynamics dışa aktarımı), gecikmiş (pazarlama paylaşımı) ve kurulumu
    bekleyen (ServiceNow) toplayıcılar.
  - Testler: 162 uçtan uca test (SQLite ve PostgreSQL 16; PostgreSQL bağlayıcısı gerçek katalogla), indirilen .pyz ayrı süreçte
    çalıştırılır; tarayıcı duman testi gerçek toplayıcıyı HTTP üzerinden çalıştırıp ekranda "Çalışıyor" durumunu doğrular.
  - Test sunucusuna dağıtıldı (commit `d8cb865`): demo verisine toplayıcı bölümü eklendi; canlı kabul testi geçti (GitHub Actions
    çalıştırması 43765676486, 2026-11-15); CI yeşil.
- **Veri yönetişimi Faz 4 — soy kütüğü ve etki analizi (2026-11-15, K-031).** Power BI soy kütüğü (erişim) ve SQL ayrıştırma
  (sqlglot onayı) atlandı; yol haritasında "Bilgi bekleniyor".
  - *Model:* kaynak tablo[.kolon] → hedef tablo[.kolon]; tür (doğrudan, dönüşüm, toplama, dolaylı), dönüşüm açıklaması, veri akış
    işi (AKS-); kaynağı elle, Excel/CSV, OpenLineage veya dbt; aynı bağlantı tekil; otomatik bağlantı son görülme ile izlenir.
  - *Tanım yolları:* katalog aramalı "+ Bağlantı" penceresi (tablo ve kolon seçimi); Excel/CSV içe aktarım (ön izleme, satır
    hataları, şablon ve dışa aktarım); dbt manifest.json (bağımlılıklar, kaldırılan dbt bağlantısı, açıklama doldurma);
    OpenLineage alıcısı (toplayıcı anahtarı, `Authorization: Bearer`; columnLineage kolon düzeyi; eşlenemeyen veri setleri ve
    yeniden işleme; yalnızca veri seti adları saklanır).
  - *Etki analizi:* tablo veya kolon için aşağı akış (döngüye dayanıklı, kolon düzeyinde daralan); etkilenen tablolar ve yol,
    raporlar/anlamsal modeller, sistemler, BİA süreçleri, işleme faaliyetleri, kontroller (veri varlığına bağlanabilir), terimler,
    açık riskler, bildirilecek kişiler; CSV etki raporu; sahiplere "planlanan değişiklik" bildirimi.
  - *Akış şeması:* odak tablo veya kolon, 1–6 adım derinlik, katmanlı SVG; kutuya/bağlantıya tıklayınca ayrıntı (kolon eşlemeleri,
    işler). Tablo sayfasında "Soy kütüğü" bölümü (besleyen/beslediği, kontroller), kolon panelinde kaynak/hedef kolonlar.
  - *Bağlantılar:* şema değişikliği bildiriminde aşağı akışı olan kaldırma/tip değişikliği "önemli"; kaldırılan nesneye bağlı
    kopuk bağlantı sağlık kontrolünde; kategorisi belli kolondan beslenen kolon keşifte aynı kategoride önerilir.
  - Demo: sentetik "Kurumsal Veri Ambarı" (staging → dwh → mart), SAP → ambar (Excel ile), CRM eşitlemesi, dbt modeli (OpenLineage
    olaylarıyla), ambar → Power BI modeli (kolon düzeyinde), mutabakat kontrolü, eşlenemeyen bir S3 veri seti.
  - Testler: 170 uçtan uca test (SQLite ve PostgreSQL 16), tarayıcı duman testi soy kütüğü akışıyla (bağlantı → etki → şema).
  - Test sunucusuna dağıtıldı (commit `dfeab87`): demo verisine soy kütüğü bölümü eklendi; canlı kabul testi geçti (GitHub Actions
    çalıştırması 43768176088, 2026-11-15); CI (SQLite, PostgreSQL, tarayıcı, güvenlik) yeşil.
- **Veri taşıma ve test sunucusu dökümü (2026-11-26, K-037).** Gökhan Bey uygulamayı şirket içindeki bir sunucuya kurdu ve
  test sunucusundaki demo verisini (kullanıcılar ve parolalar hariç) depoda istedi; geliştirme bundan sonra şirket içinde
  sürecek, depo silinecek.
  - `tedarik.dataio export|import`: motor bağımsız gzip JSON (`tedarik.data.v1`), kimlik ve bağlantılar korunur; kullanıcılar,
    parolalar, oturumlar, rol/birim/erişim atamaları, tekrar koruma önbelleği, entegrasyon sırları, toplayıcı anahtarları ve
    bildirim kutusu hariç. Yükleme yalnızca boş kuruluma, tek işlemde; PostgreSQL kimlik sayaçları düzeltilir.
  - Kurulum işinin `data_export` girdisiyle döküm sunucuda alındı, denetlendi ve dala eklendi:
    `veri-dokumu/hetzner-demo.json.gz` (159 tablo, 10.779 satır; çalıştırma 45775367826). Ayrıca tarandı: parola özeti,
    geçici parola, anahtar, şifreli sır yok; e-postalar yalnızca `ornek.test` (ve NIST metnindeki kamu adresi). Boş SQLite
    kuruluma yüklenip ekranlar denetlendi. Yükleme adımları: `veri-dokumu/README.md`.
  - Testler: 193 (SQLite; PostgreSQL ve PostgreSQL→SQLite yönleri dahil).
- **Yönetici hesabı GitHub gizli değeriyle (2026-11-16).** `tedarik.bootstrap set KULLANICI --password-stdin` ve kurulum işinde
  `admin_account` girdisi: başlangıç parolası yalnızca `TEDARIK_ADMIN_INITIAL_PASSWORD` gizli değerinden, SSH standart girdisiyle
  gider; günlükte maskelenir; hesap Yönetici, süresiz, ilk girişte parola değişimi zorunlu, denetim izine yazılır. Gökhan Bey için
  `grc.yonetici` açıldı (çalıştırma 43863005510); gizli değer kullanımdan sonra silindi. Yeniden gerekirse aynı yol (DAGITIM.md).
- **Kullanım kılavuzları (2026-11-16, K-036).** Gökhan Bey'in isteği: kullanıcı kılavuzları.
  - 15 kılavuz (`tedarik/data/kilavuz/`, ~9.500 kelime): Başlarken; rol kılavuzları (Yönetici, Tedarikçi Yöneticisi, Birim
    Kullanıcısı, Denetçi ve dış denetçi, Görüntüleyici); modül kılavuzları (tedarikçi, risk, uyum ve denetim, iş sürekliliği,
    doküman ve CMDB, veri yönetişimi, KVKK/GDPR, yapay zekâ); sık sorulanlar ve sorun giderme. Ekran ve düğme adları uygulamadaki
    metinlerle eşitlendi; örnekler sentetik. Dizin: `docs/KILAVUZ.md`.
  - Uygulama içinde **Genel → Kullanım Kılavuzu**: rolüne göre "Sizin için", Türkçe katlamalı arama, içindekiler, önceki/sonraki,
    yazdırma/PDF; **Tümünü yazdır / PDF** tüm kılavuzu tek belgede verir (43 sayfa A4). Her ekranda üst çubuktaki **?** düğmesi ve
    `?` tuşu o ekranın kılavuz bölümünü açar (menüdeki tüm ekranlar eşli). Markdown sunucuda güvenli blok yapısına çevrilir,
    tarayıcı yalnızca metin düğümü yazar; dış bağlantı yok; dış denetçi okuyabilir, makine/toplayıcı anahtarı okuyamaz.
  - CLAUDE.md'ye kural: ekran davranışı veya düğme adı değişirse ilgili kılavuz aynı değişiklikte güncellenir.
  - Testler: 190 uçtan uca test; kılavuz testleri bölüm bağlantılarını, kılavuz içi bağlantıların gerçek ekranlara gittiğini ve
    menüdeki her ekranın yardım eşlemesini denetler; tarayıcı duman testi arama, bağlama duyarlı yardım ve `?` tuşunu yürütür.
  - Test sunucusuna dağıtıldı (commit `2a4548f`, kabul betiği düzeltmesi `4b0b6c5`): canlı kabul testi 25/25 geçti (yeni senaryo:
    görüntüleyiciyle kılavuz listesi, kılavuz ve arama) — GitHub Actions çalıştırması 43831419498 (2026-11-16). İlk çalıştırmada
    (43830590906) yalnızca kabul betiğindeki kodlanmamış arama adresi hata verdi; uygulama etkilenmedi.
- **Veri yönetişimi Faz 6 — mevzuat boşluk analizi, yapay zekâ envanteri; rol ve yetki matrisi (2026-11-16, K-033 – K-035).**
  Gökhan Bey'in isteği: Faz 6'nın kendisinden bilgi beklemeyen kısımları ve Kullanıcılar altında rol/yetki matrisi.
  - *Mevzuat metinleri:* KVKK 6698 (7499 değişiklikleriyle; mevzuat.gov.tr) ve GDPR 2016/679 (EUR-Lex, İngilizce; 99 madde,
    173 gerekçe) `scripts/build_standards.py kvkk|gdpr` ile resmî HTML'den üretildi; tüm maddeler doğrulanır, eksikse paket
    üretilmez; kaynak adresi ve SHA-256 kayıtlı. Kurum yükümlülüğü doğurmayan maddeler gerekçesiyle kapsam dışı.
  - *Boşluk analizi (KVKK Panosu → KVKK / GDPR Boşluk Analizi):* tek tıkla kurulum; madde başına durum = KVKK kayıtlarından 13
    gösterge (her biri etkilenen kayıtları bağlantılı listeler) + eşlenen kontrollerin son testi + uyum sorumlusunun değerlendirmesi;
    uyum göstergesi, bölüm bazında madde listesi, filtre ve arama, madde çekmecesinde tam metin; değerlendirme (kısmen/uyumsuzda açık
    zorunlu) ve bulgu + DÖF; KVKK–GDPR madde eşlemesi (26 ilişki, platform önerisi).
  - *Yapay zekâ envanteri (Veri yönetişimi → Yapay Zekâ Envanteri):* sistem kaydı (rol, kaynak, tedarikçi, model, yaşam döngüsü,
    sahip, birim, kişisel veri, otomatik karar, insan gözetimi, bildirim, log süresi, işleme faaliyeti, VKED, FRIA); yedi adımlı
    risk sınıflandırma sihirbazı (md. 5, md. 6/Ek I, Ek III ve md. 6(3), FRIA koşulları, md. 50, genel amaçlı model) ve role göre
    yükümlülük listesi; veri varlığı bağlantısı (tablo sayfasında ve soy kütüğü etki analizinde görünür); kural tabanlı açıklar,
    sağlık kontrolü (4 yeni madde), İşlerim, tedarikçi 360'ta "Yapay zekâ" sekmesi, CSV dışa aktarma.
  - *Rol ve yetki matrisi (Yönetim → Rol ve Yetki Matrisi; Kullanıcılar ekranından da):* rol kartları (açıklama, seviye, kullanıcı
    sayısı, Entra rolü), 120 kaynakta rol başına okuma/yazma (birimine yazar, ekler, okur, erişemez), yazma yolu, MCP erişimi;
    modül filtresi, arama, rol vurgulama; görevler ayrılığı kuralları, özel kimlikler, rollere göre kullanıcılar, CSV. Yönetici ve
    Denetçi görür.
  - *Kurum ağı erişimi:* şirket ağındaki FortiGuard filtresi sınıflandırılmamış ("Unrated") adresleri engelliyor; kurulum artık
    virgülle birden çok alan adını birlikte sunuyor (ilki ana adres). Kurum alan adı (A kaydı 204.168.247.101) veya BT izin listesi
    bekleniyor.
  - İşlerim'de önceki fazlardan sayılıp gösterilmeyen bölümler (başarısız kalite kuralları, toplayıcılar) eklendi.
  - Demo: KVKK (kapsamda) ve GDPR kurulu, eşleme, 4 kontrol maddelere bağlı, 5 değerlendirme (biri bulgu + DÖF); 6 yapay zekâ sistemi
    (sınırlı, asgari, yüksek risk, sınıflandırılmamış), 11 veri varlığı bağlantısı.
  - Testler: 186 uçtan uca test (SQLite ve PostgreSQL 16), tarayıcı duman testi mevzuat, yapay zekâ ve rol matrisi akışlarıyla.
  - Test sunucusuna dağıtıldı (commit `9ec036e`, ardından `725a597`): demo verisine mevzuat ve yapay zekâ bölümleri eklendi; yeni
    çoklu adres yapılandırmasıyla sertifika ve güvenlik başlıkları doğrulandı; canlı kabul testi 24/24 geçti (yeni senaryo: KVKK
    skoru 40, 5 uyumsuz madde, 6 yapay zekâ sistemi, matriste 120 kaynak; KVKK boşluk analizi uzaktan 926 ms) — GitHub Actions
    çalıştırmaları 43816656501 ve 43817393743 (2026-11-16); CI (SQLite, PostgreSQL, tarayıcı, güvenlik) yeşil.
- **Veri yönetişimi Faz 5 — veri kalitesi ve gözlenebilirlik (2026-11-16, K-032).**
  - *Kurallar:* zorunlu, benzersiz, aralık, desen, izin verilen değerler, referans bütünlüğü, tazelik, satır sayısı, biçim
    (T.C. kimlik, VKN, IBAN, e-posta, telefon, kart, IPv4) ve özel SQL; boyut, eşik, önem, sahip, isteğe bağlı GRC kontrolü.
  - *Çalıştırma:* toplayıcı her gönderimde (veya `kalite` komutuyla) kuralları kurum ağında çalıştırır; SQL'i platformdan almaz,
    `dq_sql` ile kendisi kurar (8 lehçe); biçim ve regex'siz lehçede desen değerleri yerelde sayılır; CSV klasöründe dosyada
    değerlendirilir; özel SQL yalnızca yerel `allow_custom_sql` ile. Toplayıcı yoksa SQL ekranda, sonuç elle girilir.
  - *GRC:* kontrole bağlı kural sistem kaynaklı kontrol sonucu yazar; değilse "veri kalitesi" bulgusu; yeni bulguda DÖF (sahip
    yoksa kuralı tanımlayana); tekrarda bulgu sayacı artar; sahibe ve veri yöneticisine bildirim.
  - *Profil ve öneri:* örnekte boş, farklı, uzunluk; hassas olmayan sayısal/tarih kolonda en küçük/en büyük; profil ve katalogdan
    kural önerisi (tek tıkla ekle). *Hacim anomalisi:* izlenen tablolarda ortancadan sapma veya sıfıra düşme.
  - *Ekranlar:* Veri Kalitesi panosu (skor kartı, boyutlar, 30 günlük eğilim, kaynak/veri alanı skorları, başarısız ve çalışmayan
    kurallar, anomaliler), kural ekranı (durum, SQL, sonuç geçmişi, bulgu/DÖF), kural ekleme penceresi, tablo sayfasında kalite
    bölümü (profil, öneriler, anomali), kolon panelinde profil; toplayıcıda profil ayarı.
  - Demo: SAP ve veri ambarında 9 kural, 14 günlük sonuç geçmişi, başarısız kurallardan bulgu ve DÖF, mutabakat kontrolüne bağlı
    kural, kolon profili, iki hacim anomalisi.
  - Testler: 178 uçtan uca test (SQLite ve PostgreSQL 16; kural SQL'leri gerçek PostgreSQL'de çalıştırılır), tarayıcı duman testi
    kalite akışıyla (kural → SQL → sonuç → bulgu/DÖF).
  - Test sunucusuna dağıtıldı (commit `b398327`): demo verisine kalite bölümü eklendi; canlı kabul testi geçti (GitHub Actions
    çalıştırması 43792632163, 2026-11-16); CI (SQLite, PostgreSQL, tarayıcı, güvenlik) yeşil.
- **Veri yönetişimi Faz 0–1 (2026-11-15, K-028).** Kurum bir teknoloji şirketi; öncelikli kaynaklar SAP HANA, ServiceNow, Dynamics 365
  ve Power BI.
  - *Yol haritası:* Yönetim → Yol Haritası; modül/faz kartları, ilerleme, "Bilgi bekleniyor" maddeleri ve kurumdan beklenenler;
    sürüm maddeleri `tedarik/data/roadmap.json` dosyasından eşitlenir, kurum maddesi eklenebilir.
  - *Katalog:* veri alanı → kaynak → şema → tablo/görünüm/varlık → kolon. İçe aktarım sihirbazı: platforma göre hazır sorgu
    (kopyala), dosya yükleme (CSV/Excel/JSON, büyük dosya tarayıcıda gzip), kapsam seçimi, ön izleme. Tanınan biçimler: SAP HANA
    kataloğu, SAP ABAP sözlüğü, ServiceNow sys_dictionary (JSON/CSV), Dynamics 365 EntityDefinitions, Power BI INFO.VIEW.COLUMNS,
    information_schema (PostgreSQL, SQL Server, MySQL, Snowflake, BigQuery, Redshift), Oracle ve `tedarik.catalog.v1`.
    Yeniden yüklemede iş tanımları korunur; eklenen/kaldırılan/geri gelen/tipi değişen nesneler değiştirilemez geçmişe yazılır.
  - *İş sözlüğü:* tanım, kısaltma, eş anlamlılar, biçim, hesaplama kuralı, örnek, dayanak, sınıf, kişisel/kritik işaretleri, üst ve
    ilişkili terimler; taslak → onayda → onaylı → kullanım dışı; öneren onaylayamaz; onaylı terim için değişiklik önerisi ve fark
    görünümü; değiştirilemez sürüm geçmişi; Türkçe alfabe dizini.
  - *Anlam ve kullanım:* "bu kolon ne anlama geliyor" paneli (iş açıklaması → terim tanımı → kaynaktaki açıklama sırasıyla), referans
    çözümleme (FK, SAP kontrol tablosu, ServiceNow referansı) ve bu kolona referans verenler; "bu terim nerede kullanılıyor"
    (kaynak → tablo → kolon). Katalog araması (terim, tablo, kolon).
  - *Sahiplik:* veri sahibi / veri yöneticisi / teknik sorumlu, devralma (tablo → veri alanı → üst alan → kaynak), kişi bazında
    sahiplik matrisi, sahipsiz tablolar, toplu atama (sahip, veri yöneticisi, teknik sorumlu, sınıf, veri alanı; kolonlarda sınıf,
    kişisel veri, kritik).
  - *Excel ile sözlük doldurma:* katalog CSV/Excel'e aktarılır, iş sütunları doldurulup geri yüklenir (ön izlemeli, satır hataları).
  - *GRC bağlantıları:* kaynak ↔ CMDB CI ↔ BİA ↔ süreç; İşlerim (onay bekleyen/iade edilen terim, gözden geçirme), GRC takvimi,
    sağlık kontrolü (sahipsiz tablo, 'Gizli' altında kalan kişisel veri, bekleyen terim), ilişki haritası; kişi alanlarında
    kullanıcı dizininden öneri (tüm formlarda).
  - Demo: SAP S/4HANA (ABAP sözlüğü, iki yükleme ve şema değişiklikleri), ServiceNow ITSM, Dynamics 365 CRM, Power BI modeli ve
    sahipsiz bir pazarlama dosya paylaşımı; 22 terim (onaylı, onayda, değişiklik önerisi, iade, taslak, kullanım dışı).
  - Testler: 145 uçtan uca test (SQLite ve PostgreSQL 16), tarayıcı duman testi veri yönetişimi akışıyla.
  - Test sunucusuna dağıtıldı (commit `cd239dd`): demo verisine veri yönetişimi bölümü eklendi; canlı kabul testi 23/23 geçti,
    75 menü ekranı hatasız (GitHub Actions çalıştırması 43758263978, 2026-11-15). Bulunan ve düzeltilen: kapanan çekmecenin eski
    form alanları DOM'da kalıyordu (gizli alana yazılabiliyordu); paketsiz kurulumda Excel dışa aktarımı 500 veriyordu.
- Yönetici geçici parola verebilir (`POST /api/tdr/users/{id}/reset-password`, yalnızca yerel hesap, kendi hesabı hariç).
- Testler: 78 uçtan uca test (GRC 15, demo 2 dahil); SQLite'ta, PostgreSQL 16'da ve paketsiz Python'da geçiyor. Tarayıcı testi GRC akışını da yürütüyor (kontrol → eşleme → başarısız sonuç → bulgu → DÖF → doğrulama; iç otomatik kontrol; denetim; uyum panosu).
- Önceki test sayısı: 61 uçtan uca test; SQLite'ta ve PostgreSQL 16'da tamamı geçiyor. Birim kapsamı ve Entra rol eşlemesi testlerinin hatayı yakaladığı kasıtlı bozmayla doğrulandı.
- Belgeler: `docs/MIMARI.md`, `docs/VERI_MODELI.md`, `docs/UYUM_SOZLESMESI.md`, `docs/KARARLAR.md`, `docs/TOPLAYICI.md`.

- **GRC geri bildirimi — Adım 1: Kontrol görevleri (2026-12-07, K-038).** Uyum → Kontrol Görevleri ekranı (bana atanan, onayımı
  bekleyen, açık, geciken, sonuçlanan); kontrol formunda uygulayıcı, görev üretimi (dönemsel / olaya bağlı), ek süre, başlatma
  koşulu; icra (sonuç, sayılar, kanıt, bulgu), sahibin onayı/iadesi, devretme, iptal; Yönetici toplu görev üretimi açma; kontrol
  çekmecesinde "İcra (görevler)" sekmesi; test sonucunda icra kaydı örneklemesi; İşlerim, takvim, sağlık kontrolü, Uyum Panosu
  göstergesi, günlük hatırlatma (geciken görev atanana, 5 günü aşan onay sahibine); demo bölümü (`control_tasks`; yüklü demoya
  `python -m tedarik.demo` eklenir); kılavuzlar güncellendi. Testler: 199 (SQLite ve PostgreSQL 16), tarayıcı duman testi geçti.
- **GRC geri bildirimi — Adım 2: Süreç kategorileri ve süreç ilişkileri (2026-12-07, K-039).** `process_categories` (SKT-,
  kurulumda ISO/IEC 20000-1:2018 iskeleti: 10 ana grup, 32 alt kategori; madde no + kısa Türkçe başlık), `processes.category_id`,
  `process_flows` (SGC-; süreç ↔ süreç / dış taraf; tür, açıklama, aktif). Süreç Haritası üç sekme: harita (kartta kategori ve
  girdi/çıktı sayısı), ilişki diyagramı (katmanlı yerleşim, geri besleme kavisleri, odak süreç, kategori süzgeci, dış taraflar,
  ekrana sığdırma, seçime göre girdi/çıktı paneli, liste), kategoriler (ISO/IEC 20000 karşılanma oranı, kategorisiz süreçler).
  Süreç kartında SIPOC biçiminde girdi/çıktı ve "+ Girdi / + Çıktı / Diyagramda göster". Menü: Mimari → Süreç Kategorileri.
  Demo bölümü `process_flows` (28 sürecin kategorisi, 45 akış). Kılavuz: Başlarken → Haritalar, Yönetici → Süreç kataloğu.
- **GRC geri bildirimi — Adım 3: Doküman yaşam döngüsü (2026-12-07, K-040).** Dokümanlar → Doküman Kütüphanesi: klasör ağacı,
  süreçlere göre doküman ağacı (süreç–prosedür–talimat–form), onay akışı panosu (hazırlıkta / kontrolde / onayda, gözden
  geçirmesi geçen), arşiv (yerine geçen, saklama bitişi), kodlama ve hiyerarşi kuralları (Yönetici düzenler; süreç kısaltmaları).
  `document_folders` (KLS-, kurulumda 7 kök klasör, süreç dokümanları altında ISO/IEC 20000 kategorileri), `document_events`
  (değişmez geçmiş), `processes.abbreviation`; dokümanda `folder_id`, `parent_id`, `reviewer`, `checked_by`, `revision_reason`,
  `superseded_by`, `retain_until`; durumlar `in_check` ve `archived` (eski geçersizler göç 4 ile arşive). Yeni doküman formunda
  canlı kod önizlemesi ve klasör önerisi; doküman kartında yaşam döngüsü adımları, Hiyerarşi / Revizyonlar / Geçmiş sekmeleri,
  Gözden geçirildi, revizyon nedeni, Arşivle. Gizli/çok gizli dokümanda süreç bazlı erişim (dosya yalnızca kişiler, süreç sahibi,
  süreç veya doküman birimi, beyan kampanyası, Yönetici, iç denetçi). İşlerim'de "kontrolümü bekleyen dokümanlar", günlük özette
  bölüm. Demo bölümü `document_library` (17 klasör, 8 yeni hiyerarşik doküman, kodlar tür–süreç biçimine geçer, kontrol edenler,
  bir arşiv ve bir açık revizyon). Kılavuzlar: Dokümanlar ve varlıklar, Yönetici, Birim kullanıcısı, Başlarken.
  Ekranlarda kişiler görünen adla. Bu adımda bulunan eski hata: betikler aynı genel kapsamı paylaştığı için `quality.js`
  içindeki `sparkline` ve `acknowledgeDialog` aynı adlı işlevleri eziyordu (İşlerim'de okundu beyanı satırı anomali
  penceresini açıyordu, KRİ eğiliminde eşik çizgileri yoktu); adlar ayrıldı, aynı adın iki betikte tanımlanmasını test
  engelliyor. Testler: 212 (SQLite ve PostgreSQL 16); tarayıcı duman testine doküman akışı eklendi, geçti.
- **GRC geri bildirimi — Adım 4: Veri yönetişimi tanımları ve göstergeleri (2026-12-07, K-041).** İş Sözlüğü → Kritiklik ve
  gizlilik tanımları ekranı (`#/glossary/levels`): dört kritiklik seviyesi kartı (tanım, ne zaman seçilir, gerektirdikleri,
  CDE / kalite kuralı zorunlu / gözden geçirme süresi, dayanak doküman, terim sayısı) ve dört gizlilik sınıfı (tanım, örnekler,
  işleme kuralları, dayanak); Yönetici düzenler. Yeni kaynaklar: `data_criticality_levels`, `data_classification_levels`,
  `term_record_sets` (TKB-), `datagov_kpi_snapshots` (değişmez); `glossary_terms.criticality_id`, `dq_rules.term_id`.
  Terimde "kritik" onay kutusu yerine seviye seçilir (CDE seviyeden gelir; eski kritikler kurulumda en üst seviyeye taşınır);
  onayda gözden geçirme tarihi seviyeden önerilir. Kayıt düzeyi bağ: terim ekranında "Kullanıldığı yer → Kayıt düzeyi",
  tablo ekranında "Kayıt düzeyi terimler" sekmesi; en çok üç koşul, canlı özet ve kaynağın SQL lehçesinde doğrulama sorgusu;
  "Kod tablosu eşle" ile `değer;terim` satırlarından toplu bağ (önce ön izleme). Terim ekranında Veri kalitesi paneli (bağlı
  kolonlardan hangileri kuralla korunuyor, seviye kural istiyorsa uyarı, "Kolonlarına kural uygula"). Panelde 8 gösterge
  (hedef, durum, 30 günlük değişim, 6 aylık eğilim; satır eksik listesine götürür), "Katalogda olmayan sistemler (CMDB)";
  hedefler `datagov.kpi_targets`, sayılan CMDB sınıfları `datagov.catalog_ci_classes`. Sağlık kontrolleri: kuralsız kritik
  terim, veri yöneticisiz CDE, kopuk kayıt kümesi. Demo bölümü `data_standards` (terimlere seviye, Veri Yönetişimi Politikası ve
  Veri Sınıflandırma ve Kritiklik Standardı dokümanları, T052/T077D kod tabloları, 7 kayıt düzeyi terim ve 8 kayıt kümesi,
  terime bağlı 5 kural, Müşteri Portalı veritabanı kaynağı, 13 haftalık gösterge geçmişi). Kılavuzlar: Veri yönetişimi,
  Yönetici, SSS. Bu adımda bulunan hata: yeni betikteki `levelPill` risk ekranlarındaki aynı adlı işlevi ezecekti; test
  yakaladı, ad `critPill` oldu. Testler: 221 (SQLite ve PostgreSQL 16); tarayıcı duman testine "veri_tanimlari" adımı eklendi, geçti.

- **GRC geri bildirimi — Adım 5: Politika istisnası tasarımı ve platform erişim gözden geçirmesi (2026-12-07, K-042).**
  İstisna artık **tek bir gereksinimden** (kontrol, yükümlülük veya politika/prosedür) sapmadır; risk bağı tanımlıdır (mevcut
  riske bağla / onayda risk kaydı açılsın / gerekmez; yüksek ve kritikte risk zorunlu). Onayda açılan risk "İstisna: …",
  kaynak `exception`, kabul yanıtlı, gözden geçirme tarihi = bitiş. Telafi edici kontrol kütüphaneden seçilebilir (son sonucu
  başarısızsa uyarı). Yaşam döngüsü: talep → onay/ret → geçerli → süresi doldu / uyum sağlandı (kapat) / geri alındı; yenileme
  zinciri (`renewal_of`, en çok `exceptions.max_renewals` = 2). Yeni form dört adımlı (Neden sapılıyor? · Kapsam ve gerekçe ·
  Risk ve telafi · Süre; canlı gün sayısı); istisna kartında yaşam döngüsü adımları, sapılan gereksinim ve bağlı kayıtları,
  risk ve telafi, yenileme zinciri; liste üstünde izleme şeridi ve "İzlenecek istisnalar"; risk kartında "İstisnalar" sekmesi.
  Göç 5: var olan istisnalara konu türü ve risk bağı (veri silinmez). **Yönetim → Platform Erişim Gözden Geçirmesi**
  (`platform_access_reviews` PEG-, `platform_access_items`): güncel erişim listesi ve risk işaretleri (süresi geçmiş ama aktif,
  rol yok, uzun süredir giriş yok, hiç giriş yok, geçici parola, birimsiz Birim Kullanıcısı, süresi yaklaşan, ayrıcalıklı, dış
  denetçi), CSV; sıklık kartları (tüm hesaplar 6 ay, ayrıcalıklı 3 ay; politika); başlat → karar (uygun / değiştir / devre dışı;
  kendi hesabına karar yok; işaretsizleri toplu uygun say) → Yönetici uygular (devre dışı hesap ve oturumları kapanır; değişiklik
  kullanıcı formunda) → tamamla ve kanıt (CSV, kontrole bağlı); hatırlatmalar, İşlerim ve takvim. Genel Erişim Gözden
  Geçirmeleri diğer sistemler için kaldı ("Portal kullanıcılarını yükle" kaldırıldı). Platform erişim kayıtları veri taşıma
  dökümüne girmez. Demo bölümleri `exception_lifecycle` (yükümlülük, politika ve kontrol konulu, yakında biten, telafi
  kontrolü başarısız, kapatılmış ve yenilenen istisnalar; onayda açılmış riskler) ve `platform_access` (parolasız sentetik
  hesaplar: ayrılan personel, birimsiz stajyer, süreli dış denetçi, uzun süredir girişsiz yönetici; kanıtlı tamamlanmış ve
  sürmekte olan iki gözden geçirme). Demo kullanıcıları artık bölümlerden önce açılır. Bu adımda bulunan hatalar: yeni
  çekirdek kaynakları geç içe aktarıldığı için taze kurulumda tabloları oluşmuyordu (modül yüklenirken içe aktarılıyor);
  demo risk kaynağını yeniden hesaplarken `exception` kaynağını eziyordu. Kılavuzlar: Uyum ve denetim, Yönetici, Denetçi, SSS.
  Testler: 230 (SQLite ve PostgreSQL 16); tarayıcı duman testine "politika_istisnasi" ve "platform_erisim" adımları eklendi.
- **GRC geri bildirimi — Adım 6: Görünürlük (2026-12-07, K-043).** Madde ekranındaki her ilişki artık iki yönlü bulgu
  etkisini, entegre denetimde aynı gruba girip girmediğini, kaç denetimde birlikte test edildiğini ve karşı maddedeki açık
  bulguyu gösterir; bölüm başında ilişkinin ne işe yaradığı yazar. **Türler rehberi** (madde ekranı) ve ilişki ekleme
  penceresindeki **Hangi türü seçmeliyim?** her tür için anlam, ne zaman seçileceği, örnek (madde no. ve kısa Türkçe özet),
  bulgu etkisi ve gruplamayı tek kaynaktan (`grc_trace.RELATION_GUIDE`, `GET /clause_links/guide`) gösterir. Yeni
  **İzlenebilirlik** ekranı (Uyum menüsü, `#/trace`, `GET /standards/{id}/traceability`): standardın her son düzey maddesi
  için madde → kontroller (son sonuç) → kontrol hedefleri → riskler (kontrolden veya hedeften) → doküman / açık bulgu;
  boşluklar (kontrol yok, hedef yok, risk bağı yok, test edilmemiş, başarısız) kartlarla ve süzgeçle; CSV ve Excel (madde ×
  kontrol satırı, formül enjeksiyonuna karşı korumalı). Veri yönetişiminde "veri kümesi" terimi (katalog, veri kümesi
  ekranı, Sahiplik Matrisi) ve Sahiplik Matrisi üstünde **Veri kümesi nedir, kim neden sorumludur?** (veri sahibi A, veri
  yöneticisi R, teknik sorumlu R; kim üstlenir, görevler, devralma sırası); veri kümesi ekranındaki Sorumluluk paneli bu
  açıklamaya bağlanır. Madde seçicide görünen "null" yazısı düzeltildi. Kılavuzlar: Uyum ve denetim (İlişki ne işe yarar,
  İlişki türleri, İzlenebilirlik), Veri yönetişimi (Veri kümesi, Roller), SSS. Testler: `test_izlenebilirlik` (7); tarayıcı
  duman testine "izlenebilirlik" adımı eklendi.
- **Demo verisi zenginleştirildi (2026-12-07).** `demo_volume.py` altı yeni bölüm ekler (`volume_audits`,
  `volume_compliance`, `volume_risk_events`, `volume_privacy`, `volume_continuity`, `volume_surveys`); yüklü demoya
  `resume` ile eklenir. Taze demoda: denetim 6→19, çalışma kâğıdı 3→31, kanıt talebi 6→42, yükümlülük 7→27, sertifika
  3→12, okundu beyanı kampanyası 1→7, erişim gözden geçirmesi 2→9, kayıp olayı 8→40, KVKK ihlali 2→9, RCSA 1→7 (madde
  3→44), KRI 7→21 (ölçüm 52→308), işleme faaliyeti 5→16, VKED 2→8, ilgili kişi başvurusu 3→32, anket kampanyası 3→12,
  BİA 8→13, tatbikat 6→17, iş sürekliliği olayı 1→5. Tarihler 2025 ortasından 2027 başına yayılır; her alanda farklı
  durumlar (taslak, açık, kapalı, iptal, gecikmiş, reddedilmiş) vardır; canlı kriz yoktur (kriz bandı çıkmaz). Geçmiş yıla
  tarihli kayıtlar o yılın kod serisini alır (ör. `DNT-2025-000x`). Testler: `test_demo` yeni asgari sayılar, yaşam döngüsü
  denetimleri ve eski demoya hacim bölümlerinin eklenmesi.
- **Test sunucusuna dağıtım (2026-12-07).** GRC geri bildirimi Adım 1–5 (commit `6dff212`, çalışma 47805368541): demoya
  `process_flows, document_library, control_tasks, exception_lifecycle, platform_access, data_standards` eklendi; kabul testi
  geçti. Adım 6 ve demo zenginleştirme (commit `745d0ff`, çalışma 47808613442): altı hacim bölümü eklendi; kabul testi zengin
  veride üç senaryoda kaldı (çok eşleşen anket satırı, kontrol planı olmayan sürmekte denetim). `scripts/acceptance.py`
  veriye dayanıklı yapıldı, yerel provada (yerel giriş, taze zengin demo) 25/25; yeniden dağıtım (commit `15f42f1`, çalışma
  47810198990) demo zaten yüklü, canlı kabul testi 25/25.
- **GRC geri bildirimi — Adım 7: Firma modeli (2026-12-07, K-044).** "Tedarikçiler" artık **Firmalar** (menü: Firmalar ve
  tedarikçiler; ayrıntı: Firma 360). Bir firmaya birden çok ilişki eklenir (`tdr_firm_relations`: tür, durum, sahip,
  başlangıç/bitiş, açıklama; silinmez, sona erdirilir; her türden bir satır). Yeni firma formunda ilişki türleri işaretlenir;
  tedarikçi seçilmezse kritiklik/durum/segment gizlenir. Firma 360'ta İlişkiler bölümü (düzenle, + İlişki ekle, bağlı risk
  kapsamı şirketi veya "Risk kapsamı için şirket kaydı aç"). Listede ilişki rozetleri ve **İlişki türü** süzgeci
  (`?relation=`). Kurallar: aynı kurum iki kez girilmez (VKN tekil; VKN'siz kayıtta aynı ad reddedilir, ileti var olan kodu
  verir); tedarikçi ilişkisinin durumu yaşam döngüsünden gelir; angajman yalnızca tedarikçi ilişkisi olan firmaya açılır;
  pano, değerlendirme takvimi, otomatik kontroller ve "tüm kritik tedarikçiler" anket hedefi yalnızca tedarikçileri sayar;
  angajman/performans/anket/BİA seçicileri yalnızca tedarikçileri listeler. Şirketler: `firm_id`; firma seçilmeden açılan
  müşteri şirketi VKN veya adla firmaya bağlanır, yoksa firma açılır; kendi grup şirketimiz bağlanırsa "grup şirketi"
  ilişkisi. Yeni genel kanca `Resource.after_insert` (her ekleme yolunda, aynı işlemde). Göç 6: her firmaya yaşam
  döngüsünden tedarikçi ilişkisi, her müşteri şirketine firma bağı (veri silinmez; eski biçimli demo veritabanında
  denendi: 45 tedarikçi, 3 müşteri şirketi firmaya bağlandı). Excel içe aktarımında "İlişki türleri" sütunu Türkçe adları
  kabul eder. Demo `volume_firms`: belgelendirme kuruluşları (sertifika kayıtlarındaki adlarla), bağımsız denetçi,
  düzenleyici, danışman, bayi, sona ermiş bayilik, iş ortağı + müşteri, aday müşteri, kiraya veren (diğer); müşterimiz olan
  sigorta şirketi aynı zamanda tedarikçi (poliçe sözleşmesi); tedarikçilerden biri müşteri (risk kapsamı şirketiyle), biri iş
  ortağı, biri danışman. Kılavuzlar: Tedarikçi yönetimi (Firmalar ve ilişki türleri, Müşteri şirketi ve risk kapsamı, Firma
  eklemek, Firma 360), Tedarikçi Yöneticisi, Yönetici, SSS. Testler: `test_firma` (8), `test_demo` firma denetimleri; tarayıcı
  duman testine "firma_iliskileri" adımı; kabul testine "Firma: tek kayıt, birden çok ilişki türü" senaryosu (yerel prova
  26/26).
- **Açılışta şema eşitlemesi kilit almaz (2026-12-07).** Adım 7'nin ilk dağıtımı (çalışma 47816777327) demo yüklenirken
  PostgreSQL kilitlenmesiyle (deadlock) durdu: 10 dakikada bir çalışan bildirim işi uygulamayı açarken eşitleme her tabloda
  `CREATE INDEX IF NOT EXISTS` / `CREATE OR REPLACE TRIGGER` çalıştırıyordu; PostgreSQL bu komutlarda nesne varken de tabloyu
  kilitler ve kilitler işlem sonuna kadar tutulur. Artık eşitlemenin DDL'i ve göç listesinin parmak izi `tdr_schema_state`
  tablosunda (modül kümesi başına) saklanır; parmak izi aynıysa açılış yalnızca okur. Yerel PostgreSQL provası: açık yazma
  işlemi varken ikinci açılış 0,07 sn'de bitti (eski davranış kilidi bekliyordu). Test: `test_guncel_sema_acilista_ddl_calistirmaz`.
  Ayrıca CI'nin paketsiz SQLite işi Adım 6'dan beri izlenebilirlik testinin Excel beklentisi yüzünden kırmızıydı; test
  paketsiz kurulumda CSV önerisini sınayacak şekilde düzeltildi.
  Düzeltilmiş dağıtım (çalışma 47819680691): demo yüklü sunucuya `volume_firms` bölümü eklendi (parolalar değişmedi), kabul
  testi 26/26.
- **Firma modeli ek düzeltmeleri (2026-12-07, K-044 devamı).** Analiz çalışmasında bulunan açıklar kapatıldı:
  tedarikçi durumu/kritiklik/segment yalnızca tedarikçi ilişkisi olan firmada yazılır (eklemede sessizce atılır, güncellemede
  400); sonradan eklenen tedarikçi ilişkisi Aday veya Sürüyor başlar, firma durumu buna göre güncellenir ve arayüz ardından
  kritiklik/segment sorar; ilişki başlangıç tarihi boşsa bugün; değerlendirme takvimi tedarikçi ilişkisinin başlangıcından
  sayar. Performans olayı ve değerlendirmesi, anket hedefi, BİA tedarikçi bağımlılığı, aday tedarikçi ve teklif artık sunucuda
  tedarikçi ilişkisi ister (`firms.require_supplier`). Müşteri şirketi aynı adlı birden çok firmayla eşleşirse firma açılmaz;
  sağlık kontrolünde "Firma kaydına bağlı olmayan müşteri şirketleri" görünür; grup şirketi yalnızca VKN ile bağlanır. Firma
  360 alt listeleri kaynağın okuma iznine tabi. İlişki ekleme formunda önerilen durum seçilen türe göre değişir. Kılavuz 20
  güncellendi (kritikliğin risk gözden geçirme sıklığını belirlediği yanlış cümlesi düzeltildi). Testler: `test_firma` 13;
  tarayıcı duman testine sonradan tedarikçi ilişkisi ekleme adımı.
- **Süreç analiz dokümanı (2026-12-07).** `docs/analiz/` altında 12 bölüm, yaklaşık 12.000 satır: giriş ve genel kabuller
  (00), platform (01), firma ve tedarikçi (02), performans ve anket (03), risk (04), kontrol ve uyum (05), denetim ve güvence
  (06), iş sürekliliği (07), süreç-doküman-CMDB (08), veri yönetişimi (09), kişisel veri ve yapay zekâ (10), açık noktalar
  özeti ve öncelikler (11). Her alt süreç aynı iskeletle: amaç, kapsam, roller, akış diyagramı ve adım tablosu, durumlar,
  iş kuralları (nasıl uygulandığıyla), kabuller, varsayımlar, istisnalar, veri, kontroller, diğer süreçlerle bağ, açık
  noktalar. 141 Mermaid diyagramı (tamamı Mermaid 11 ile çizilerek denetlendi). Kaynak koddur; kılavuz veya karar metniyle
  çelişen yerler "Çelişki" açık noktası olarak yazıldı. 450 açık nokta (129 risk); 11'i doküman hazırlanırken giderildi
  (firma modeli düzeltmeleri, kılavuz 11 ve 20). Bölüm 11 `scripts/analiz_acik_noktalar.py` ile üretilir.
- **Ö1 — yetki ve veri görünürlüğü açıkları kapatıldı (2026-12-07, K-045, K-046).** Analiz Bölüm 11.2'nin ilk grubundaki 15
  kalemin tamamı giderildi:
  - *Arama ve dışa aktarma* listedeki satır süzgecini ve kayıt okuma kuralını uygular (PLT-AN-40, PLT-AN-35). Toplu dışa
    aktarma ve aktarım kataloğu yetkiye göre süzülür. İçe aktarma hedefin yazma yetkisini ister (FRM-AN-02).
  - *Tekrar koruması* (PLT-AN-15): kullanıcıya bağlı, 24 saatlik önbellek, gizli alan saklanmaz. Göç 7 eski satırları ve
    değiştirilemezlik tetikleyicisini kaldırır.
  - *Denetim*: test sonucu bağlam ucu dış denetçi kapsamını uygular (DNT-AN-45). Dış denetçi işareti yalnızca Denetçi rolüne
    verilir; rolü Denetçi olmayan işaretli hesap oturum açamaz (DNT-AN-47). Dışa verilen bütün CSV'ler ortak `files.SafeCsv`
    ile formül enjeksiyonuna karşı korunur (DNT-AN-39).
  - *Anonim anket*: kampanya tuzu `Resource.private` ile hiçbir yanıtta yok. Eşik hedef ve soru düzeyinde de uygulanır ve
    açılmış kampanyada düşürülemez. Anonim yanıt ve davet zamanı güne yuvarlanır. Metin sorusu uyarısı gösterilir
    (PRF-AN-29, PRF-AN-30).
  - *Doküman*: dosya ve revizyon listeleri korunan dokümanı yalnızca Yöneticiye ve iç Denetçiye gösterir (SDV-AN-28).
  - *KVKK*: veri talebi kararı en az yazma seviyesi ister (KVY-AN-15). Boşluk analizi kalemleri okuma yetkisine göre süzülür;
    yetkisize yalnızca sayı gösterilir (KVY-AN-32).
  - *Risk*: kayıp olayına birim kapsamı (olay birimi → risk → süreç; RSK-AN-41). RCSA yanıtı en az yazma seviyesi ister
    (RSK-AN-37).
  - *Sabah özeti* oturumla aynı kimlik hesabını kullanır (`auth.principal_of`; PLT-AN-28).
  - Kılavuzlar 10, 13, 14, 20, 21 ve 26 güncellendi. Analiz bölümlerine "Giderildi" notları eklendi; Bölüm 11'in öncelik
    tablolarına durum sütunu eklendi.
- **Ö2 — görev ayrılığı ve onay açıkları kapatıldı (2026-12-07, K-047).** 14 kalemin tamamı giderildi:
  - *Denetim planı* (DNT-AN-01/02): durum yalnızca onay ve yeni **Planı kapat** uçlarıyla değişir. Onaylı planda kapsam
    donar, yalnızca kalem durumu değişir. Kapalı plan donar. Denetim yalnızca onaylı planın "Planda" kaleminden açılır.
  - *Kanıt talebi* (DNT-AN-16): `submitted_by` tutulur; teslim eden veya talep edilen kişi kabul/iade kararı veremez.
  - *Risk* (RSK-AN-22/23): iştah eşiği kategori beyanından veya `risk.default_appetite` politikasından gelir ve yalnızca
    Yönetici değiştirir. İştah üstü riskin kapanışı farklı bir Yönetici ve kapanış nedeni ister.
  - *Kontrol görevleri* (KNT-AN-09/10): `control_task.four_eyes_criticality` (kritik, yüksek) kontrollerde icra her zaman
    ikinci kişiye gider; ikinci kişi yoksa Yönetici onaylar. Yöneticinin onaylayıcı yerine kararı gerekçeli ve "vekâleten"
    işaretlidir. Sağlık kontrolü ikinci gözü olmayan kontrolleri listeler.
  - *Test bağımsızlığı* (KNT-AN-17): kontrolün sahibi, uygulayıcısı, örneklemdeki icrayı yapan veya onaylayan test
    kaydedemez (`control_test.independence`). Rol matrisinin görev ayrılığı listesi genişledi.
  - *İş sözlüğü* (VY-AN-13/14): onay ve kullanım dışı bırakma en az Yazma seviyesi ister; onaylı terimin sahibini yalnızca
    mevcut sahip veya yönetici değiştirir.
  - *Kullanıcılar* (PLT-AN-08/09): kendi rolünü değiştirme yok, son etkin Yönetici korunur, ayrıcalıklı rol bildirimi;
    devre dışı hesaba parola verilmez, yeniden etkinleştirme gerekçeli ayrı işlemdir.
  - *VKED* (KVY-AN-29): son düzenleyen ve onaya gönderen de onaylayamaz.
  - *Yapay zekâ* (KVY-AN-37): istisna veya Ek III ile yüksek risk dışı çıkan sınıflandırma uyum onayı bekler
    (`ai.classification_approval`). İade sınıfı "Belirlenmedi"ye döndürür. Değişmez sınıflandırma geçmişi (`ai_classifications`)
    tutulur. İşlerim'de onay listesi var.
  - Kılavuzlar 10, 13, 21, 22, 25, 26 ve 27 güncellendi. Analiz notları eklendi; Bölüm 11'de giderilen sayısı 40.
  - Ö1 sunucu kabulünde bulunan iki hata da düzeltildi. **Sekmeli ekran adres hatası:** `tabs()` ilk açılışta da
    `onchange` çağırıyordu. Geç biten bir çizim (ör. Süreç Haritası) başka ekrana geçtikten sonra adresi eski ekrana
    döndürüyordu. Artık `onchange` yalnız kullanıcı sekme değiştirince çağrılır; tarayıcı testinde
    `sekmeli_ekran_adres_korumasi` senaryosu var. **Kabul betiği:** MCP SLA adımı ölçümü olmayan SLA'yı seçer;
    `kabul.*` hesapları gerekçeyle yeniden etkinleştirilir.
  - Demo: `volume_segregation` bölümü dört göz ve vekâleten onay örneklerini, yapay zekâ onay örneklerini ve geçmiş kanıt
    talepleri ile VKED'ler için hazırlayan/gönderen alanlarını ekler.
- **Ö3 — kayıt bütünlüğü ve göstergelerin güvenilirliği (2026-12-07, K-048).** 16 kalemin tamamı ve ek olarak SDV-AN-15
  giderildi:
  - *Denetim izi* (PLT-AN-01/17): giriş, başarısız giriş ve çıkış izde; güncellemelerde önceki değerler de yazılır.
  - *Veritabanı kilidi* (KVY-AN-12): `Resource.locked_when` koşullu tetikleyici kurar (`migrate._locked_ddl`, SQLite ve
    PostgreSQL). İmha çalıştırması/kalemi, kapanan başvuru, kapanan ihlal, tamamlanan performans değerlendirmesi ve puanları.
  - *Denetim* (DNT-AN-08/35): sonuçlandırılmış denetim kilitli; **Düzeltme kaydet** (`POST /audits/{id}/correct`,
    `audit_corrections`); rapor sürümleri (`audit_report_versions`, SHA-256 mühür, `?version=N`), açık denetimde canlı taslak.
  - *Bulgu* (DNT-AN-24): `finding.closure_requires_action` önemlerinde DÖF'süz kapanış gerekçesi (`no_action_reason`).
  - *Kontrol görevleri* (KNT-AN-11/12): oran `submitted_at`'e göre; geç iptal paydada; iptal sayısı ve oranı.
  - *İş sürekliliği* (BCM-AN-20): türetilen hedefle başarı kuralı; gerçek olay kaydı hedef aşıldıysa "kısmen başarılı".
  - *KVKK* (KVY-AN-20/25): başvuru tarihi gerekçesi, tespit zamanı yalnız Yönetici + gerekçe, karar değişikliği yeni gerekçe.
  - *Performans* (PRF-AN-11): taslak → **Tamamla** (`POST /performance_reviews/{id}/complete`), kilit, yerine geçen
    düzeltme (`supersedes_id`, `correction_reason`); karne, takvim ve kural kontrolü yalnız tamamlanmışı sayar.
  - *Doküman* (SDV-AN-14/15): bağlantı revizyonla değişir ve revizyonda saklanır; yürürlükteki içerik son revizyondur.
  - *Risk* (RSK-AN-13/19, SDV-AN-38): "yeniden değerlendirilmeli" işareti; `closed_at`; kapatılmış risk yeniden
    kullanılmaz (`köken#n`, `RECUR` izi, `risk.signal_recurred` bildirimi).
  - Veri taşıma yüklemesi kendine başvuran alanı, başvurulan kayıt yüklendiyse doğrudan yazar (kilitli kayda sonradan
    UPDATE yapmaz).
  - Kılavuzlar 10, 13, 20, 21, 22, 23, 24 ve 26 güncellendi. Analiz notları eklendi; Bölüm 11'de giderilen sayısı 57.
  - Demo: `volume_integrity` bölümü sonuçlanan denetimleri mühürler, bir gerekçeli düzeltme ve 2. rapor sürümü, DÖF'süz
    kapanış gerekçeleri, geç kaydedilen icralar, yeniden değerlendirilecek iki risk, taslak ve düzeltme değerlendirmesi,
    gerekçeli tarih düzeltmeleri ekler. Testler: `tests/test_kayit_butunlugu.py` ve ilgili modül testleri.
- **Ö4 — işletim ve süreklilik (2026-12-07, K-049).** 5 kalemin tamamı giderildi:
  - *Zamanlanmış işler* (PLT-AN-45): `tedarik/jobs.py` (`run`, `record`, `Skipped`, `Failed`, `note`/`status` komutları),
    `tedarik/modules/operations.py` (`job_runs` değişmez kaydı, `GET /jobs/status`, `jobs.max_age_hours` politikası),
    **Yönetim → Zamanlanmış İşler** ekranı, sağlık kontrolünde `jobs_late_or_failed`, `job.failed` bildirimi. Cron sırası
    (UTC): CMDB 03:53 → GRC 04:13 → özet 04:41; yedek 02:17; geri yükleme denemesi ayın 3'ü 03:07.
  - *Yedek* (PLT-AN-47): `deploy/backup.sh` şifreli sunucu dışı kopya (`secrets/backup_recipient.pem`, `backup_offsite`,
    `backup_ssh_key`, `backup_known_hosts`; yoksa "atlandı"); `deploy/restore_test.sh` ağsız geçici konteynerde geri
    yükleme denemesi; Actions kurulum işinde `restore_test` seçeneği. Test sunucusunda sunucu dışı hedef tanımlı değil.
  - *Kapalı kanal* (PLT-AN-26): bildirim "Atlandı — kanal kapalı" olarak yazılır (`:closed` tekilleştirme eki).
  - *Rol alıcıları* (DNT-AN-13): `auth.role_holders`; çalışma kâğıdı, olay, yapay zekâ, kontrol görevi, platform erişim.
  - *Parola* (PLT-AN-04): `tdr_temp_passwords` (`auth.temp_password_hours`, 72 saat), `tdr_password_history`
    (`auth.password_history`, 5); eski geçici parolalar "süresiz" işaretli; demo hesapları süresiz. Veri taşımaya girmez.
  - Kılavuzlar 00 ve 10 güncellendi (yeni bölüm "Zamanlanmış işler"); `docs/DAGITIM.md` yedek, kopya ve geri yükleme.
    Analiz notları eklendi; Bölüm 11'de giderilen sayısı 62.
  - Demo: `volume_operations` bölümü 35 günlük iş geçmişi ekler (bir otomatik kontrol hatası dahil).
    Testler: `tests/test_isletim.py`.
  - Test sunucusu (2026-12-07, `restore_test` seçeneğiyle): kurulum öncesi yedek ağsız geçici konteynere geri yüklendi
    (188 tablo, 58 firma, 19 kullanıcı); kabul 27/27, en yavaş yanıt 687 ms. Sunucu dışı kopya hedefi tanımlı değil
    (iş "atlandı"); kurum yedek sertifikası ve hedef sunucu verince açılır.
- **Ö5 — kişi alanlarının kullanıcıya bağlanması (2026-12-07, K-050).** 4 kalemin tamamı giderildi:
  - *Kişi alanları* (PLT-AN-42, VY-AN-07): `tedarik/people.py` (`FIELDS`, `EXCLUDED`, `lookup`, `normalize`, `require`,
    `migrate`, `health_items`, `policy_items`, `directory`); `Resource.people` özelliği; `crud.insert/update` doğrulamadan
    sonra `people.normalize` çağırır. Sıkı ret yalnızca oturum ve API anahtarı işleminde (`people.require_user`, varsayılan
    true); demo, aktarım, toplayıcı, sistem ve yerel geliştirici kimliği çevirir ama reddetmez. Eşleştirme yalnızca
    kullanıcı adıyla: İşlerim, kontrol görevleri, dokümanlar, veri yönetişimi, RCSA. Açılışta `people.migrate`
    (değişmez ve kilitli satırlar hariç, denetim izine `MIGRATE people`). Sağlık kontrolü: `people_unlinked`,
    `people_inactive` (yalnızca yönetim seviyesi). `GET /people`, meta veride `people`; arayüz görünen adı gösterir,
    pasif hesapta "(pasif)", öneri listesinde yalnızca etkin kullanıcılar.
  - *CMDB risk sahibi* (RSK-AN-08): `cmdb.rules.risk_owner` varsayılanı boş, doluysa etkin kullanıcı olmalı
    (`core.POLICY_DB_RULES`); yoksa ilk etkin Yönetici ve açıklamaya not.
  - *Angajman gözden geçirmesi* (FRM-AN-27): `review_date`, `last_reviewed_at`, `last_reviewed_by`;
    `engagement.review_months` politikası; `POST /engagements/{id}/review`; İşlerim'de "Gözden geçirmem gereken
    angajmanlar" (iş sahibi ve RACI "A", tarihe 30 gün veya bitişe 60 gün kala); angajman ayrıntısında **Gözden geçirdim**.
  - Kılavuzlar 00, 10, 12, 20, 21, 24 ve 30 güncellendi. Analiz notları eklendi (VY-V-04 varsayımı da); Bölüm 11'de
    giderilen sayısı 66.
  - Demo: `volume_people` bölümü üç birim yöneticisine hesap açar (ayla.cetin, nazli.er, emre.tan), ekip adlı sahipleri
    kullanıcıya atar (iki süreç ekip adıyla kalır), `cmdb.rules.risk_owner` → okan.yildiz, ayrılan personelin
    (eski.personel) üzerinde üç açık iş bırakır, angajmanlara gözden geçirme takvimi verir. Testler: `tests/test_kisiler.py`.
  - Test sunucusu (2026-12-07): `volume_people` bölümü yüklü demoya eklendi (parolalar değişmedi); kabul 28/28
    (22 kişi; kullanıcıya bağlı olmayan 2, pasif kullanıcıya atanmış 3 açık kayıt; eşleşmeyen ad reddedildi). En yavaş
    yanıt sağlık kontrolü 1090 ms (sınır 1,5 sn; diğer uçlar da ~1050 ms, uzak istemci gecikmesi baskın).
- **Ö6 — Bölüm 01–02 risk açık noktaları (2026-12-07, K-051).** 8 kalemin tamamı giderildi:
  - *Erişim kararı doğrulaması* (PLT-AN-12): `platform_access` kalemlerinde `apply_changes`, `apply_verified`;
    "değiştirilsin" işareti hesabın şimdiki durumunu başlangıç görüntüsüyle karşılaştırır (rol, birim, dış denetçi,
    erişim sonu, etkinlik); fark yoksa 409. Platform dışında yapılan değişiklik `outside` ile "doğrulanmadı" kaydedilir.
    CSV'de "Doğrulanan değişiklik" sütunu.
  - *Parametre kodu* (PLT-AN-21): kod değişmez, bilinmeyen kodla parametre açılmaz (`core.known_policy_codes`,
    `EXTRA_POLICY_CODES`); formda kod alanı gizli.
  - *Aktarım kimliği* (PLT-AN-38): düz değer kod/ad ile eşlenir, kayıt numarası yalnızca `#12`; dışa aktarım kodsuz bağı
    `#12` yazar.
  - *Okuma yazmaz* (PLT-AN-41): `control_tasks.ensure` kaldırıldı; İşlerim, görev panosu ve kontrol ayrıntısı görev üretmez.
    Kontrol eklenince/görev alanı değişince yalnızca o kontrolün görevi (`Resource.after_update` kancası, `crud.update`).
  - *Varsayılan şirket* (FRM-AN-06): `core.default_company` boş ya da etkin kendi şirketimiz; gösterilen şirket
    pasifleştirilemez, müşteriye çevrilemez, kodu değişmez.
  - *Firma adı kilidi* (FRM-AN-13): `db.lock("firm-name")`.
  - *Angajman tedarikçi durumu* (FRM-AN-25): `engagement.supplier_statuses` (varsayılan prospect, active, suspended);
    yalnızca yeni angajmanda veya tedarikçi değişiminde denetlenir.
  - *Kaynak bulmada dört göz* (FRM-AN-41): onay geçişinde `four_eyes` koruması (ihtiyacı açan ve kazananı belirleyen
    onaylayamaz); iş akışı korumaları `principal` alır; var olan `sourcing_default` sürümleri açılışta güncellenir;
    Rol ve Yetki Matrisi'ne iki görev ayrılığı kuralı.
  - Kılavuzlar 10, 20, 22 ve 30 güncellendi. Analiz notları eklendi; Bölüm 11'de giderilen sayısı 74.
  - Demo: `volume_access_apply` (uygulanan kalemlere doğrulama bilgisi; açık ayrıcalıklı gözden geçirmede bir
    "platform dışında, doğrulanmadı" ve bir bekleyen "değiştirilsin" kalemi), `volume_supplier_lifecycle` (üç tedarikçi
    askıda, çıkış sürecinde ve sona erdi; sona erenin angajmanları kapalı). Kabul betiğine `platform_rules` denetimi
    (yerel 29/29). Testler: `tests/test_acik_riskler.py`; `test_demo` iki bölümü de denetler.
  - Arayüz düzeltmesi: seçili filtre çipi fareyle üzerine gelinince beyaz zemin üzerinde beyaz yazıya dönüyordu (`app.css`).
  - Test sunucusu (2026-12-07): `volume_access_apply` ve `volume_supplier_lifecycle` yüklü demoya eklendi (parolalar
    değişmedi); kabul 29/29 (K-051 denetimi sunucuda 1 sona ermiş tedarikçi buldu). En yavaş yanıt sağlık kontrolü 936 ms.
- **Ö7 — Bölüm 03 risk açık noktaları (2026-12-07, K-052).** 9 kalemin tamamı giderildi:
  - *SLA ölçüm düzeltmesi* (PRF-AN-02): ölçümde genel PATCH yok (`api=("list","get","create")`); `POST
    /sla_measurements/{id}/correct` (değer, ≥20 karakter gerekçe, not). Değişmez `sla_measurement_corrections` satırı
    (eski/yeni değer ve hedef sonucu, eski/yeni kaynak, gerekçe); ölçümde `corrected_by`, `corrected_at`; `recorded_by`
    korunur. MCP yalnızca `source=mcp` ölçümü düzeltir; kişinin düzelttiği ölçüm `manual` olur. Ortak yazım
    `performance.apply_correction` (demo da kullanır). Arayüz: ölçüm kartında **Düzelt** penceresi.
  - *Kaynak izi* (PRF-AN-03): `performance._source`; kullanıcı kaydında kaynak `manual` (MCP/İçe aktarım gönderirse 400),
    MCP yalnızca `source=mcp` ile ve yalnızca kendi kaydını değiştirir; kaynak sonradan değişmez; formda kaynak alanı yok.
  - *Angajman-tedarikçi uyumu* (PRF-AN-07): `performance._same_supplier` olay ve değerlendirmede.
  - *Takvim parametreleri* (PRF-AN-15): `review.cadence_months`, `survey.cadence_months` (seviye → 1–60 ay),
    `schedule.warning_days` (1–365) doğrulayıcıları `core.POLICY_RULES` içinde.
  - *Koşul bütünlüğü* (PRF-AN-20): `surveys.condition_problems` (kaynak etkin ve yanıtlayana önce gösterilir: bölüm sırası,
    bölümsüzler sonda); soru kodu değişmez; koşulda kullanılan soru kaldırılamaz; sıralama yeni hata doğurmaz; yayımlama ve
    taslak şablonla kampanya açılışı denetler. Soru düzenleyicide koşul kaynağı listesi gösterim sırasına göre.
  - *Kullanımdan kaldırma* (PRF-AN-22): yalnızca yeni kampanyayı ve taslak başlatmayı engeller (409); açık kampanya
    düzenlenir; ikinci kaldırma 409; denetim izinde açık/taslak sayıları; şablon kurucusunda onaylı düğme; kampanya
    ekranında uyarı ve başlatma düğmesi gizli.
  - *Kendiliğinden kapanış* (PRF-AN-25): `surveys.close_expired_campaigns` sabah hatırlatması; sistem adına `CLOSE` izi,
    sahibine `survey.closed`; İşlerim kapanış tarihi geçmiş daveti göstermez; kampanya ekranında uyarı.
  - *İştah* (PRF-AN-31): sinyalden risk açarken iştah yalnızca istekte verilirse gönderilir (Yönetici olmayanın 403'ü
    giderildi).
  - *Sinyal için en az yanıt* (PRF-AN-37): `survey.signal_min_responses` (varsayılan 3); sonuçta `signal_min_responses`,
    `signal_short_targets`, `interim`; açık kampanyadan açılan risk açıklamasında "Ara sonuç". `test_anket` tabanı
    eşiği 1 yapar (az yanıtlı senaryolar).
  - Kılavuzlar 10, 20 ve 30 ile MCP sözleşmesi güncellendi (SLA ölçümü için dosya aktarımı olmadığı da düzeltildi).
    Analiz notları eklendi; Bölüm 11'de giderilen sayısı 83.
  - Demo: `volume_sla_corrections` (MCP'nin üç, Tedarikçi Yöneticisinin iki düzeltmesi, bir MCP ölçümünün elle
    düzeltilmesi), `volume_survey_lifecycle` (memnuniyet şablonu 2. sürüm, 1. sürüm kaldırıldı; açık "Bulut" kampanyası
    sürer, eski sürüme bağlı taslak bekler; kapanış tarihi geçen kampanya kendiliğinden kapandı; süren ara
    değerlendirmede ara sonuçla açılmış risk). Testler: `tests/test_bolum03_riskler.py`; `test_demo` iki bölümü denetler.
  - Kabul betiğine `performance_rules` denetimi (veri yazmaz: düzeltme izi, ölçümde PATCH kapalı, kişi MCP kaynağı
    yazamaz, geçersiz takvim parametresi, kaldırılmış şablonu yeniden kaldırma 409, süresi geçmiş açık kampanya yok, açık
    kampanya ara sonuç). Yerel kabul 30/30.
  - Arayüz: ilgili kayıt listesinde düzeltme satırı "eski → yeni · düzelten · zaman · kaynak" olarak görünür
    (`RELATED_TITLE`); kaldırılmış şablonun notu ne anlama geldiğini yazar.
  - Test sunucusu (dağıtım 47901121860, `seed_demo` + `acceptance`): iki yeni demo bölümü yüklendi. Kabulün ilk
    denemesi 29/30 oldu: denetçinin `supplier.owner` otomatik kontrolünü çalıştırması bir kez 500 verdi. Yalnızca
    kabul işi yeniden çalıştırılınca 30/30 geçti (otomatik kontrol: 40 kayıt, 3 istisna; K-052 denetimi: 6 düzeltme,
    1 kaldırılmış şablon, süresi geçmiş açık kampanya 0, sinyal eşiği 3; en yavaş yanıt SLA ölçümleri 1291 ms).
    Hata yerel PostgreSQL demosunda yeniden üretilemedi. Olası nedenler eşzamanlı bir işin kilidi, havuz veya
    sorgu zaman aşımıdır; doğrulanmadı.
  - Bundan sonra kabul başarısız olursa iş akışı sunucu günlüğünden yalnızca uç nokta kalıbını ve hata sınıfı adını
    sayar (ileti, SQL ve veri basılmaz; depo herkese açık). Böylece geçici 500'lerin nedeni görülebilir.
    *İzlenecek:* SLA ölçüm listesi demo büyüdükçe yavaşlıyor (1,5 sn sınırına yaklaşıyor).
- **Ö8 — Bölüm 04 risk açık noktaları (2026-12-07, K-053).** 11.3'te kurum kararı bekleyenler (RSK-AN-07, 14, 26, 31,
  56) dışındaki 10 kalemin tamamı giderildi:
  - *İştah beyanı* (RSK-AN-03): `GET /risk_appetites/{id}/affected`, `POST /risk_appetites/{id}/apply` (Yönetici,
    oturum; `risk_ids` seçimi; pasif beyan 409). Değerlendirilmiş risk yeniden değerlendirilmeli; risk başına `UPDATE`
    izi, beyana `APPLY` izi; sahibine `risk.appetite_applied`. Kabul edilmiş risk listede, uygulanmaz. Kategori değişince
    eşik yeni beyandan (`risks.derived_appetite`); iştah değişikliği de yeniden değerlendirme işareti koyar. Arayüz:
    iştah beyanı kaydında **Risklere uygula** / **Etkilenen riskler** penceresi; risk ayrıntısında eşik farkı uyarısı.
  - *Seviye sınırları* (RSK-AN-04, 21): `risk.levels` doğrulayıcısı; çekirdekte yeni `core.POLICY_EFFECTS` kancası
    (politika yazıldıktan sonra modül işlevi) ile `risks.relevel` bütün riskleri yeniden seviyelendirir (`RELEVEL` izi).
    Durum kararında sunucu alanları (`SERVER_FIELDS`) karşılaştırılmaz; sınır değişince kabul/kapalı risk yeniden açılır.
  - *Veri varlığı riski* (RSK-AN-12): `privacy.raise_risk` `crud.insert` ile işlemi yapanın kimliğiyle ve birim
    kapsamıyla; sahip `people.lookup` ile (eşleşmezse yerel geliştirme kimliğinde ham ad, aksi halde işlemi yapan).
  - *Önlem katkısı* (RSK-AN-15): `risk.max_mitigation_pct` (varsayılan 80); `risks.contribution(mitigations, db, app)`
    kontrol (`control_id`/`control_ref`) çözer, pasif veya son testi `fail` kontrolün katkısını sıfırlar ve gerekçe yazar;
    değerlendirme yanıtında `max_mitigation_pct`, `capped`, `excluded`. Arayüz: önlem satırında kontrol seçimi
    (riske bağlı kontroller son test durumuyla, sonra diğer etkin kontroller), sınır ve sayılmayan önlem önizlemesi;
    değerlendirme geçmişinde önlem çipinde kontrol kodu ve sayılmama gerekçesi. Kılavuzdaki "bağlı kontrollerin katkısı"
    ifadesi düzeltildi.
  - *Dönem seçimi* (RSK-AN-17): `CASE WHEN company_id IS NULL THEN 1 ELSE 0 END` sıralaması (iki motorda test).
  - *RCSA tek bulgu* (RSK-AN-36): `rcsa_items.finding_id`; kalem kilidi; ikinci istek 409 (ilk bulgunun koduyla);
    açılışta izden geri doldurma; kampanya ekranında bulgu kodu ve durumu.
  - *Dövizli kayıp* (RSK-AN-43): `loss_events.fx_rate`, `net_loss_try` (salt okunur); para birimi listesi; dövizde kur
    zorunlu (para birimi değişirse aynı istekte yeni kur). Toplamlar `net_loss_try`; TRY kayıtları açılışta doldurulur.
    Liste ve risk ayrıntısı tutarı kendi para biriminde ve TL karşılığıyla gösterir.
  - *Portföy* (RSK-AN-48, 49): `quant.portfolio_max` (25), kapsam alanları, ortak neden portföyü
    (`incidents._cause_groups`: tedarikçi, süreç, CMDB açıkken CI birleşim kümeleri; grup içi eş sıralı benzetim);
    `quant.iterations` doğrulayıcısı ve `incidents.iterations_of` (1.000–50.000, yoksa 10.000). Panoda kapsam satırı ve
    ortak neden %95.
  - Kılavuzlar 10, 21 ve 30 ile `docs/VERI_MODELI.md` güncellendi; analiz notları eklendi, Bölüm 11'de giderilen 93.
  - Demo: `volume_risk_assurance` (siber güvenlik iştahı 8→6 ve beyanı izleyen risklere uygulama, Yöneticinin bilinçli
    farklı eşikleri listede kalır; başarısız kontrole dayanan önlemli ve %80 sınırına takılan değerlendirmeler; grup
    geneli dönem; USD, EUR, GBP kayıplar; üç RCSA kaleminden bulgu; Birim Kullanıcısının açtığı iki veri varlığı riski;
    aynı tedarikçiyi paylaşan üç riskin nicel analizi). Demo değerlendirmeleri de %80 sınırıyla hesaplanır.
    Testler: `tests/test_bolum04_riskler.py`; `test_demo` bölümü denetler; `test_tedarik` puanlama testi %80 sınırına
    güncellendi.
  - Kabul betiğine `risk_rules` denetimi (veri yazmaz: geçersiz seviye sınırı, benzetim sayısı ve katkı sınırı 400;
    beyan farkları; uygulanamaz risk kimliği 400; kursuz dövizli kayıp 400; dövizli kayıpların TL karşılığı; ikinci RCSA
    bulgusu 409; portföy kapsamı).
  - Sunucu (dağıtım 47917285673, demo bölümü yüklendi): kabulde 30/31; yalnız "Nicel risk özeti" 1.566 ms (sınır 1,5 sn).
    Neden: portföy her çağrıda bütün çalıştırmaları yeniden benzetiyordu. Düzeltme: `incidents._portfolio_sample`
    çalıştırma başına örneklemi süreç içinde saklar (değiştirilemez kayıt; tohum çalıştırma kimliği ve girdiden, panodaki
    sıradan bağımsız). Yerelde PostgreSQL'de ilk çağrı ~160 ms, sonrakiler ~15 ms; testte önbellek isabeti denetlenir.
    `test_demo` iz birleşiminde PostgreSQL için `CAST(m.risk_id AS TEXT)`.
  - Yeniden dağıtım 47920580120 (6b14a2d): kabul 31/31; en yavaş yanıtlar SLA ölçümleri 1.345 ms, risk kaydı ve
    bulgular 1.121 ms. Sunucuda 10 iştah beyanında 50 farklı eşikli risk, 4 dövizli kayıp, 8/8 nicel risk portföyde.
- **Ö9 — Bölüm 05 (kontrol ve uyum) risk açık noktaları (2026-12-07, K-054).** 11.3'te kurum kararı bekleyenler (KNT-AN-03,
  44) dışındaki 7 kalem giderildi. İkinci hat rolü için en küçük güvenli tasarım seçildi (gerekçe K-054'te):
  - *İlişki kaynağı* (KNT-AN-01): `grc_library.CLIENT_SOURCES` (`manual`, `suggested`); `link_rules` yeni kayıtta resmî ve
    çapraz eşleme kaynağını reddeder (400), kaydedilmiş ilişkinin kaynağı değişmez. Resmî/çapraz eşleme yalnızca kurulum ve
    içe aktarımın doğrudan SQL'i ile yazılır.
  - *Test sıklığı* (KNT-AN-05): `controls.test_frequency` (seçenekler `frequency` ile aynı); `grc.test_frequency(control)`
    boşsa `frequency`. `test_state` ve uyum genel bakışı bunu kullanır. Kontrol formunda ipucu, ayrıntıda "Test: …"
    çipi, Tanım'da "Test sıklığı". K-038'e not eklendi.
  - *İkinci hat rolü* (KNT-AN-20, 26, 37): `COMPLIANCE` "Uyum Sorumlusu" (düzey 1, Entra `KS.TDR.Compliance`).
    `core.SECOND_LINE_ROLES` (ADMIN, COMPLIANCE, AUDITOR) yükümlülük ve erişim gözden geçirmesi kaynaklarının
    `write_roles`'u; yeni `Resource.write_guard` kancası (`core.second_line_guard`) Denetçiyi `roles.auditor_second_line`
    (varsayılan `false`) kapalıyken durdurur. Kanca `http.resource_routes` (oluştur/güncelle), `meta.describe`
    (`can_write`), `roles.cell` (matris; `policy_guarded` notu) ve özel uç noktalarda (`obligation_links`,
    `change_review`, erişim gözden geçirmesi yükle/başlat/uygulandı) çağrılır. Rol matrisi, rol kartı ve görev ayrılığı
    kuralları güncellendi; Rol ve Yetki Matrisi Uyum Sorumlusuna açık.
  - *Düzey farkı* (KNT-AN-28): `compliance.level_gap` (bağlı riskin `risk_level`'ı beyandan yüksekse); onay
    `accept_level_gap: true` olmadan 409; denetim izinde `level_gap`. Bağlam ve özet (`level_gap`, özet kalemlerinde
    `status`). Arayüz: uyarı kutusu, izleme listesi satırı, onayda kabul kutulu pencere (`approveWithGap`).
  - *Platform erişimi* (KNT-AN-38): gözden geçiren ≠ oluşturan (400) ve başlatan (403); Yönetici vekâleten karar ve toplu
    onayda gerekçe ister, `platform_access_items.decided_on_behalf`, CSV'de "Vekâleten" sütunu, bağlamda `on_behalf` ve
    `apply_separation`. "Değiştirilsin" kararını veren uygulayamaz (`platform_access.apply_separation`, varsayılan
    `true`); devre dışı bırakma kurala bağlı değil. Arayüz: gerekçe pencereleri, "Vekâleten" çipi, "Kararı siz verdiniz:
    başka bir Yönetici uygular" notu, gözden geçiren kendisiyse Başlat düğmesi gizli.
  - Kılavuzlar: yeni `15-uyum-sorumlusu.md` (Yardım'da Uyum Sorumlusuna önerilir); 10, 13, 22, 30 ve `docs/VERI_MODELI.md`
    güncellendi. Analiz notları eklendi, Bölüm 11'de giderilen 100.
  - Demo: yeni kullanıcı `nur.celik` (Uyum Sorumlusu). `resume()` artık eksik demo kullanıcılarını da ekler. Yeni
    kullanıcının geçici parolası `deploy.sh` tarafından `$BASE/.demo-users` dosyasına eklenir (umask 077, günlüğe basılmaz).
    Yeni `volume_second_line` bölümü: 12 kontrolde ayrı test sıklığı; Uyum Sorumlusunun üç yükümlülüğü (eşlemeleriyle) ve
    başlattığı ödeme ağ geçidi erişim gözden geçirmesi; bağlı riski beyandan yüksek iki istisna (biri karar bekler, birinde
    fark kabul edilerek onaylanır); dış ve süreli hesaplar platform gözden geçirmesinde Yöneticinin vekâleten "değiştirilsin"
    kararı (başka Yönetici uygular). Hacim demosundaki erişim gözden geçirmeleri artık Uyum Sorumlusu adına açılır.
    Testler: `tests/test_bolum05_kontrol.py`; `test_demo` (yeni kullanıcı eklenir), `test_istisna_erisim`,
    `test_mevzuat_yz` ve `test_aktarim` güncellendi.
  - Kabul betiğine `second_line_rules` denetimi (veri yazmaz: istemciden resmî kaynak 400; geçersiz politika 400; matriste
    Uyum Sorumlusu ve politika kısıtı; kabulsüz düzey farkı onayı 409; gerekçesiz vekâleten karar 400; vekâleten karar
    sayısı ve ayrı test sıklıklı kontroller).
  - Yerelde SQLite ve PostgreSQL 352 test, tarayıcı duman testi ve yerel kabul 32/32. Sunucu (dağıtım 47934635664,
    3a7630d): `volume_second_line` yüklendi, `nur.celik` parolası `/opt/tedarik/.demo-users` dosyasına eklendi (günlüğe
    basılmadı); kabul 32/32, en yavaş yanıtlar SLA ölçümleri 1.349 ms ve sağlık kontrolü 1.212 ms. Sunucuda düzey farklı
    2 istisna, 1 vekâleten karar, ayrı test sıklıklı 12 kontrol.
  - CI düzeltmesi (6a119b9): SQLite CI işi `defusedxml` kurmadığı için `test_acik_riskler` şablon testi Ö6'dan beri
    kalıyordu (yerel ortamda paket kurulu olduğundan görülmedi). Test artık iki kurulumu da sınar: paket varsa 200 ve
    açıklama, yoksa paketi anan 400. PostgreSQL CI işi 15 dakikalık sınırda zaman aşımıyla sık sık "iptal" görünüyordu
    (başarılı turlar 8–14,5 dk); sınır 30 dakikaya çıkarıldı. Bundan sonra her gönderimden sonra CI sonucu da izlenir.
- **Ö10 — Bölüm 06 (denetim ve güvence) risk açık noktaları (2026-12-07, K-055).** Bölüm 06'daki 6 açık [Risk] kalemi
  (DNT-AN-10, 18, 20, 28, 30, 34) giderildi; bölümde açık [Risk] kalmadı. DNT-AN-31 (Çelişki) kılavuz tarafında kısmen
  giderildi ("Başla" adı; "İade et" geçişi hâlâ yok).
  - *Test edilmeyen kontrol* (DNT-AN-10): `audits.untested_reason`; `grc.untested_planned` planlı ama bu denetimde sonucu
    olmayan kontrolleri verir. Tamamlarken (Tamamlandı/Kapalı) böyle kontrol varsa en az 20 karakterlik gerekçe zorunlu
    (politika `audit.untested_requires_reason`, varsayılan `true`); gerekçe açık denetimde yazılamaz, tamamlandıktan sonra
    yalnızca gerekçeli düzeltmeyle (`CORRECTABLE_AUDIT_FIELDS`) değişir; her şey test edildiyse saklanmaz. Bağlamda
    `untested_requires_reason`. Arayüz: Tamamla penceresi test edilmeyenleri listeler ve gerekçe ister; raporda "Kapsam
    sınırlaması" bölümü.
  - *Kabul edilen sürüm* (DNT-AN-18): `evidence_requests.accepted_version`, `accepted_sha256` (salt okunur). `review` kabulde
    son dosya sürümünü ve özetini dondurur; gönderilen `version` güncel sürümden farklıysa 409. Talep çekmecesi dosya
    sürümünü, kısa özeti ve İndir bağlantısını, kabulde dondurulan sürümü gösterir.
  - *Sonuçlanan denetim* (DNT-AN-20): yeni `grc.AUDIT_CONCLUDED_HOOKS` (sonuçlanmaya geçişte bir kez çağrılır);
    `assurance.cancel_open_requests` yanıt bekleyen talepleri gerekçe notu ve iz kaydıyla iptal eder. `submit`
    sonuçlanmış denetimin talebini reddeder (409); `overdue_requests` önce kural öncesi açık talepleri iptal eder, sonra
    hatırlatır. `_evidence_links` sonuçlanmış denetime bağ ekleme/kaldırmayı 409 ile durdurur.
  - *Kapanış geçmişi* (DNT-AN-28): `findings.reopen_reason` (en az 10 karakter, yalnızca yeniden açmada); yeni değişmez
    `finding_history` (kapanış, risk kabulü, yeniden açılış). Yeniden açmada kapanış notu, DÖF'süz kapanış gerekçesi ve
    kapanış zamanı temizlenir. Bulgu bağlamında `history`; ekranda "Kapanış geçmişi" ve "Yeniden açma gerekçesi".
  - *DÖF sahibi* (DNT-AN-30, 34): `grc.can_progress_action` (sahip, Yönetici, Denetçi; dış denetçi ve makine hayır) hem
    genel güncellemede (`_action_rules`: open/in_progress/validation geçişleri) hem yeni `POST /grc_actions/{id}/progress`
    ucunda (Başla, Doğrulamaya gönder; rol ve birimden bağımsız, iz kaydında `as_owner`). Arayüzde düğmeler sahibe yazma
    yetkisi olmasa da görünür; başkalarına sahibi söyleyen not. `access_reviews.push_action` (ServiceNow görevi) birim
    kapsamını denetler.
  - Görev ayrılığı kuralları (`roles.SEGREGATION`), kılavuzlar 11, 12, 13, 14, 22, 30 ve `docs/VERI_MODELI.md` güncellendi;
    analiz Bölüm 06'da süreç adımları ve iş kuralları (DNT-İK-20, 28, 31, 44, 58) yeni davranışla yazıldı, "Giderildi"
    notları eklendi; Bölüm 11'de giderilen 107.
  - Demo: yeni `volume_audit_closure` bölümü uygulamanın kendi işlevleriyle "Süreklilik ve güvenlik olayı kontrolleri takip
    denetimi — 2026 Q4" denetimini kurar: kontrol sahibinin teslim ettiği kanıtın kabulünde sürüm 1 dondurulur, kabulden sonra sürüm 2
    yüklenir; iki planlı kontrol test edilmeden denetim gerekçeyle tamamlanır, yanıt bekleyen ve iade edilmiş iki talep
    kendiliğinden iptal olur. Bulgu DÖF doğrulanınca kapanır, gerekçeyle yeniden açılır; ikinci bulgunun riskini Yönetici
    kabul eder (kapanış geçmişinde üç satır). Başka birimdeki birim kullanıcısı (`zeynep.demir`) ve Görüntüleyici
    (`elif.sahin`) kendi DÖF'lerini ilerletir. Kural öncesi kayıtlar: sonuçlanmış denetimlerdeki açık talepler iptal
    edilir; tek dosya sürümlü kanıtla kabul edilmiş eski taleplere kabul edilen sürüm işlenir (başka sürüm olmadığı için
    kesin). Testler: `tests/test_bolum06_denetim.py` (14), `test_demo` beklentileri; `test_guvence` ve
    `test_kayit_butunlugu` denetim tamamlama gövdeleri gerekçeyle güncellendi.
  - Kabul betiğine `audit_closure_rules` denetimi (veri yazmaz: kapsam sınırlamalı rapor, sonuçlanmış denetimde açık talep
    yok, sonuçlanmış denetime bağ 409, kabul edilen sürümlü talep sayısı, gerekçesiz yeniden açma 400, kapanış geçmişi,
    sahibi olmayan Görüntüleyicinin DÖF geçişi 403).
  - Ekran denetiminde bulunan ve düzeltilen: rapor özet şeridi planlı kontrol sayısını "Test edilen kontrol" diye
    gösteriyordu (artık "Planlı kontrol"); kural tabanlı yönetici özeti (`ai.report_rules`) aynı yanlışı yapıyordu ("N
    kontrol test edilerek"), artık planlı kontrol der ve gerekçe varsa kapsam sınırlamasını yazar. Talep çekmecesi kabul
    edilmiş talepte boş "İncelenecek sürüm" satırı göstermiyor; kabulden sonra yüklenen sürüm "Kanıtın güncel sürümü"
    olarak ayrıca görünür.
  - Yerelde SQLite ve PostgreSQL tam tur 365 test, paketsiz SQLite ilgili 55 test, tarayıcı duman testi ve yerel kabul
    33/33; CI dört iş yeşil (02acfbf). Sunucu (dağıtım 47949665957, 02acfbf): `volume_audit_closure` yüklendi, var olan
    parolalar değişmedi; kabul 33/33 (K-055 denetimi: kapsam sınırlamalı 1 denetim, sonuçlanmış 13 denetimde açık talep
    yok, kabul edilen sürümü dondurulmuş 28 talep). En yavaş yanıtlar SLA ölçümleri 1.374 ms, risk kaydı 1.210 ms.
- **Ö11 — Bölüm 07 (iş sürekliliği) risk açık noktaları (2026-12-08, K-056).** Bölüm 07'deki 7 açık [Risk] kalemi
  (BCM-AN-03, 04, 15, 27, 28, 31, 33) giderildi; bölümde açık [Risk] kalmadı. BCM-AN-10 ve 26 (kurum kararı, 11.3)
  dokunulmadı.
  - *Gözden geçirme* (BCM-AN-03, 15): politika `bcm.review_months` (12; 1–36). `review_date` BİA ve planda salt okunur;
    her onayda `continuity.review_due` ile yeniden hesaplanır. Yeni `action: review` geçişi (onaylı kayıt; sahip en az
    Yazma, diğerleri yönetim; not ≥ 10) tarihi bugünden yeniler, `last_reviewed_at`, `last_reviewed_by` yazar, denetim
    izine `REVIEW` (önceki/yeni tarih, not). Onaylı planda formdan yalnızca `document_id` değişir. Pano: "Gözden
    geçirmesi geciken" (BİA + plan); İşlerim: "Gözden geçirme zamanı gelen süreklilik planlarım".
  - *Kalkmış plan* (BCM-AN-15): yürürlükten kalkmış planın alanları, adımları, uygulamaları ve BİA kapsamı 409.
  - *Dört göz* (BCM-AN-04): `continuity._is_person` hazırlayan/sahibi kullanıcı adıyla ve tek kullanıcıya eşleşen görünen
    adla karşılaştırır.
  - *Gerçek olay* (BCM-AN-27, 28): `bc_incident_plans.exercise_id`; `crisis.close_exercises` devreye alınan her plan için
    (kod sırasıyla) tatbikat açar; hedef planın BİA'larının en kısa RTO'su, gerçekleşen ilan → `recovered_at`; kapanışta
    `recovered_at` yoksa kapanış anı; Etkin'e dönüş `recovered_at`'ı temizler. Kriz bağlamında `plans` (plan bazında
    tatbikat, sonuç, hedef/gerçekleşen) ve `progress.recovery_minutes`.
  - *Kriz yetkileri* (BCM-AN-31): `commander` kişi alanı (`people.FIELDS`), en az Yazma seviyesinde etkin kullanıcı, boşsa
    ilan eden; lider kendi krizinde kriz ekibi yetkisi (`crisis.leads`). Görev sorumlusu en az Yazma seviyesi ister
    (K-046 ile tutarlı); kapanmış krizin günlüğü 409; `bc_incidents/active` okuma yetkisi ister (MCP 403).
  - *Çevrimdışı kopya* (BCM-AN-33): `GET /bc_plans/offline` (yönetim, insan; tüm onaylı planlar) ve
    `GET /bc_plans/{id}/offline` (onaylı plan; okuma) kendi içinde tam, kaçışlı, yazdırılabilir HTML; ikisi de `EXPORT`
    yazar. `continuity.offline_status` pano göstergesi: son el kitabı, yaşı, sonrasında onaylanan plan (denetim izi
    kimliğine göre), `bcm.offline_copy_days` (90). Kopya platform dışında saklanır (BCM-KB-24).
  - Arayüz: BİA ve plan çekmecelerinde "Onay ve gözden geçirme" bölümü ve "Gözden geçirildi" penceresi; planda
    "Çevrimdışı kopya", "Bağlı doküman", kalkmış plan uyarısı; panoda "Kriz el kitabı (çevrimdışı)" düğmesi ve üç gösterge;
    kriz ilanında lider kullanıcı listesinden; kriz odasında "Kurtarma" süresi, plan bazında olay sonrası tatbikatlar,
    liderin geçiş ve görev düğmeleri.
  - Kılavuzlar 11, 12, 13, 14, 23, 30 ve `docs/VERI_MODELI.md` güncellendi; analiz Bölüm 07'de süreç akışları, adım
    tabloları, iş kuralları (BCM-İK-13, 46, 53, 56, 60, 61), kabuller ve varsayımlar yeni davranışla yazıldı, "Giderildi"
    notları eklendi; Bölüm 11'de giderilen 114.
  - Demo: yeni `volume_bcm_controls` bölümü: sahip ve yönetici gözden geçirmeleri, geciken BİA, Kurumsal İSP ve DR planı
    gözden geçirmesi, onaylanıp yürürlükten kaldırılan "Eski Veri Merkezi Taşınma Planı (2024)", lideri `zeynep.demir`
    olan "Ana yerleşkede yangın alarmı ve bina tahliyesi" krizi (iki plan, 95 dk kurtarma; İSP Başarılı 95/120, Ödeme
    planı Kısmen başarılı 95/30), el kitabı ve tek plan çevrimdışı kopyası. Kural öncesi kayıtlar: kapanmış eski krizlere
    plan bazında tatbikat, eski kriz liderleri kullanıcı adına çevrilir (`people.migrate`).
  - Testler: `tests/test_bolum07_sureklilik.py` (9), `test_demo` beklentileri. Kabul betiğine `bcm_rules` (veri yazmaz:
    formdan tarih 400, kalkmış plan 409, kapanmış krizlerde plan bazında tatbikat, kapanmış kriz günlüğü 409, Birim
    Kullanıcısına el kitabı 403, pano göstergeleri) ve MCP'nin etkin kriz listesine 403 denetimi.
  - Ekran denetiminde düzeltilen: BİA ve plan çekmecelerinde Sahip, Hazırlayan ve Onaylayan kullanıcı adı yerine görünen
    adla gösteriliyor; kriz el kitabının içindekiler listesi iki sütunda dengesiz bölünüyordu, tek sütun oldu.
  - Yerelde SQLite ve PostgreSQL tam tur 375 test, paketsiz SQLite ilgili 28 test, tarayıcı duman testi (139 denetim) ve
    yerel kabul 34/34; CI dört iş yeşil (c4aafc1). Sunucu (dağıtım 47964058664, c4aafc1): `volume_bcm_controls` yüklendi,
    var olan parolalar değişmedi; kabul 34/34 (K-056 denetimi: onaylı 3, kalkmış 1 plan; kapanmış 6 krizde 7 plan
    tatbikata bağlı; gözden geçirmesi geciken BİA 1; el kitabı 2026-12-08). En yavaş yanıtlar tedarikçi listesi 1.254 ms,
    SLA ölçümleri 1.236 ms. Analiz sayfası yeniden yayımlandı (sürüm 12).
- **Ö12 — Bölüm 08 (süreç, doküman, CMDB) risk açık noktaları (2026-12-08, K-057).** Bölüm 08'deki 9 açık [Risk]
  kalemi (SDV-AN-01, 09, 13, 22, 25, 26, 31, 32, 40) giderildi; bölümde açık [Risk] kalmadı. SDV-AN-36 kısmen giderildi
  (`cmdb.rules` doğrulayıcısı).
  - *Süreç* (SDV-AN-01, 09): `core._no_cycle` kategori ve süreçte ortak; süreç kendi alt dalına bağlanamaz (400). Süreç
    bağında pasif çakışma iletisi kaydın kodunu verir ve yeniden etkinleştirmeyi önerir (tekillik pasifleri saymaya devam
    eder).
  - *Doküman* (SDV-AN-13, 22, 25, 26): `POST /documents-rules` beş doküman politikasını tek işlemde, önce hepsini doğrulayarak
    yazar (Yönetici, insan; değişenler izlenir); "Kuralları düzenle" penceresi bunu kullanır. `retention_years=0` arşiv
    gününü saklama sonu yapar. Yeni revizyonu sahip veya yönetim seviyesi başlatır (403 + düğme gizli); sahip değilse
    sahibe bildirim. Beyana dayalı erişim yalnızca açık kampanyada ve kampanya revizyonu yürürlükteyken.
  - *CMDB* (SDV-AN-31, 32, 40): politika `cmdb.full_sync_days` (7; 1–90); `cmdb.full_sync_due` ile gece görevi süresi
    gelince tam senkron yapar; panoda onaylı "Tam senkron" düğmesi, "Son senkron" altında son tam senkron (süresi geçince
    uyarı). `cmdb/status` `full_sync_days`, `last_full` (kanala göre) verir. MCP itmesine `removed` (≤ 5000) ve `complete`
    eklendi (birlikte 400; yalnızca MCP kaynaklı CI; hatalı öğede tam küme uygulanmaz). `cmdb.effective_rules` kural
    düzeyinde derin birleştirir; `cmdb.rules` biçim doğrulayıcısı (`POLICY_RULES`).
  - Kılavuzlar 10, 12, 24, 30; `docs/MCP_SOZLESMESI.md` (Akış 5), `docs/DAGITIM.md`, `docs/VERI_MODELI.md` güncellendi.
    Analiz Bölüm 08'de süreç akışları, adım tabloları, durum tabloları, iş kuralları (SDV-İK-03, 17, 51a, 54, 65, 66, 75,
    82, 84), kabul ve varsayımlar (SDV-KB-23, SDV-V-14) yeni davranışla yazıldı, "Giderildi" notları eklendi; Bölüm 11'de
    giderilen 124 (121 tam, 3 kısmen).
  - Demo: yeni `volume_doc_cmdb_controls` bölümü: "Aylık kapasite raporu" bağı pasifleştirilip aynı kayıtta yeniden
    etkinleştirilir; Tedarikçi Yöneticisi "Kullanıcı Erişim Yönetimi Prosedürü"nde mevzuat değişikliği revizyonu başlatır
    (sahibi Okan Yıldız'a bildirim); saklama süresi 0 olan "Yıl Sonu Kampanyası Duyuru Formu (geçici)" arşivlenir; MCP
    iki geçici göç sunucusunu iter, biri sonraki itmede `removed` ile eski işaretlenir.
  - Testler: `tests/test_bolum08_surec_dokuman.py` (10), `test_demo` beklentileri. Kabul betiğine `doc_cmdb_rules` (veri
    yazmaz: süreç döngüsü 400, geçersiz kodlama kuralı 400 ve değer değişmez, Birim Kullanıcısına kural 403, başkasının
    dokümanında revizyon 403, pano tam senkron aralığı, çelişkili itme 400, bozuk `cmdb.rules` 400).
  - Yerelde SQLite ve PostgreSQL tam tur 385 test, paketsiz SQLite ilgili 32 test, tarayıcı duman testi ve yerel kabul
    35/35; CI dört iş yeşil (2b7c14f). Sunucu (dağıtım 47974346726, 2b7c14f): `volume_doc_cmdb_controls` yüklendi, var
    olan parolalar değişmedi; kabul 35/35 (K-057 denetimi: süreç döngüsü reddedildi, geçersiz kodlama kuralında değer
    değişmedi, başkasının dokümanında revizyon 403, tam senkron aralığı 7 gün, eski CI 1). En yavaş yanıtlar sağlık
    kontrolü 852 ms, SLA ölçümleri 830 ms. Analiz sayfası yeniden yayımlandı (sürüm 13).
- **Ö13 — Bölüm 09 (veri yönetişimi) risk açık noktaları (2026-12-08, K-058).** Bölüm 09'daki 7 açık [Risk] kalemi
  (VY-AN-01, 02, 09, 19, 29, 40, 44) giderildi; bölümde açık [Risk] kalmadı. Hiçbiri 11.3'e (kurum kararı) taşınmadı.
  - *Katalog* (VY-AN-01, 02, 29): `data_tables` ve `data_columns` genel uçta `create` yok (yalnızca içe aktarım ve
    toplayıcı oluşturur). `datagov.removal_check` elle içe aktarım ve toplayıcıda ortak: kapsam şema/tam ise tablo oranı
    (≥2 tablo), her kapsamda gönderilen tabloların kolon oranı (≥3 kolon); 10 tablo alt sınırı kalktı. Elle içe aktarımda
    ön izleme `removal_guard` döner, uygulama `confirm_removal: true` ister (yoksa 409), `IMPORT` izine `removal_confirmed`.
    Toplayıcı 409 + "rejected" olayı (eşik toplayıcı kaydı > politika `datagov.collector_max_removal_pct`).
  - *Etkin sorumlu* (VY-AN-09): `EFF_DOMAINS` özyinelemeli CTE (10 düzey, boş metin atanmamış) + `EFFECTIVE`, `EFF_OWNER`,
    `EFF_STEWARD`, `EFF_COLS`; süzgeçler, pano, matris, sağlık kontrolü, kalite kuralı varsayılan sahibi ve KVKK sorgusu
    aynı tanımı kullanır; Python `_effective` aynı derinlikte.
  - *Kritiklik seviyesi* (VY-AN-19): kullanımda terimi olan seviyede `cde`, `dq_required`, `review_months` doğrudan
    değişmez (400). `POST /data_criticality_levels/{id}/propose` (gerekçe zorunlu, insan, `manage`) ve `/decide`
    (approve/reject; öneren onaylayamaz 403, geri çekebilir). Onayda CDE değiştiyse işareti değişen onaylı terimlerde yeni
    sürüm. İşlerim `levels_to_approve`; seviye kartında "Değişiklik öner", "eski → yeni", etkilenen terim sayısı, Onayla /
    Reddet / Geri çek. Seviyeye `pending_json`, `pending_by`, `pending_note`, `pending_at`.
  - *Kalite* (VY-AN-40): `dq_results.sampled`, `population`; toplayıcı Python modunda okuma sınırına ulaşınca
    `sampled`, `sample_size` ve `dq_sql.population_sql` ile toplamı gönderir; ileti "örnekleme: X / Y değer okundu (%Z)";
    kural geçmişinde "Örnekleme" etiketi (oran Türkçe ondalıkla: "%43,0").
  - *Göstergeler* (VY-AN-44): panel anlık görüntü yazmaz; yalnızca günlük görev (`kpi_snapshot`, 07:41 TSİ).
  - Kılavuzlar 25 ve 30; `docs/TOPLAYICI.md`, `docs/VERI_MODELI.md` güncellendi. İçe aktarım sihirbazında kapsam
    açıklaması (eksik kolonlar) netleşti. Analiz Bölüm 09'da akışlar ve adım tabloları (9.1, 9.4, 9.6, 9.9), iş kuralları
    (VY-İK-06a, 06b, 17, 23, 41, 41a, 41b, 64, 85a, 100), varsayımlar (VY-V-01, 05, 13) yeni davranışla yazıldı, "Giderildi"
    notları eklendi; Bölüm 11'de giderilen 131.
  - Demo: yeni `volume_datagov_controls` bölümü: "Düşük" seviye sıklık önerisi reddedildi, "Orta" seviyede kalite
    zorunluluğu + 18 ay onaylandı, "Yüksek" seviyeyi CDE sayma önerisi (BCBS 239) Selin Aydın'ın onayını bekliyor;
    Finans → Mutabakat ve Kapanış → Banka Mutabakatı hiyerarşisi ve "Banka Mutabakat Uygulaması" (sahibi üç düzey yukarıdan);
    modül göçü sonrası tam kapsamlı içe aktarım 6 tablonun 3'ünü onayla kaldırdı; KNA1.STCD1 VKN kuralında örneklemeli sonuç.
  - Testler: `tests/test_bolum09_veri_yonetisimi.py` (9), `test_veri_tanimlari` (CDE önerisi, anlık görüntü görevi),
    `test_demo` beklentileri. Kabul betiğine `datagov_rules` (veri yazmaz: tablo/kolon POST yok, kullanımdaki seviyede
    yönetilen alan 400, gerekçesiz öneri 400, bekleyen öneride PATCH 409, Birim Kullanıcısı önerisi 403, sahipsiz tablo
    pano = süzgeç = sağlık kontrolü).
  - Arayüz düzeltmesi: kayıt formu ve açılır pencere ilk alana odağı 50/30 ms sonra veriyordu; kullanıcı (veya smoke)
    bu arada başka alana geçtiyse odak geri çekiliyor ve yazılan metin yanlış alana gidiyordu. Odak yalnızca form içinde
    etkin öğe yoksa verilir (`app.js`).
  - Sonuç: SQLite 394 test, PostgreSQL 394 test geçti; yeni Bölüm 09 testleri ve kalite testleri iki motorda; defusedxml
    olmadan ilgili alt küme 25 (5 atlandı); smoke 139 denetim; yerel kabul 36/36. Tarayıcıda gezildi (konsol hatası yok):
    seviye kartında bekleyen öneri, Karar ver / Geri çek, öneri penceresi, İşlerim, kural geçmişinde "Örnekleme",
    içe aktarım sihirbazında toplu kaldırma uyarısı (onaysız "Kaldırmayı onaylamadan içe aktarılamaz", onaylı
    "4 kolon kaldırıldı, 2 tablo kaldırıldı"). CI 4b1b143: sqlite, postgres, browser, security yeşil. Dağıtım
    47986522929 (seed_demo + acceptance): `volume_datagov_controls` eklendi, parolalar değişmedi; sunucu kabulü 36/36
    (K-058: 4 seviyede terim, 1 bekleyen öneri; sahipsiz tablo pano = süzgeç = sağlık kontrolü = 2); en yavaş yanıtlar
    sağlık kontrolü 950 ms, SLA ölçümleri 904 ms, denetim bağlamı 828 ms. Analiz sayfası 14. sürüm.
- **Ö14 — Bölüm 10 (KVKK ve yapay zekâ) risk açık noktaları (2026-12-08, K-059).** Bölüm 10'daki 12 açık [Risk] kalemi
  (KVY-AN-03, 06, 14, 16, 17, 21, 26, 28, 34, 35, 40, 41) giderildi. Hiçbiri 11.3'e taşınmadı. Böylece Bölüm 01–10'daki
  129 [Risk] kaleminin tamamı giderildi; açık kalanlar Eksik (219), Çelişki (69) ve Karar bekliyor (19) türündedir.
  - *Keşif* (KVY-AN-03): elle kategori kümesi kişisel veri işaretini yeniden hesaplar (`class_kept` ile sınıf korunur ve
    bildirilir); özel nitelikli öneri ≥5 karakter gerekçeyle reddedilir, toplu retle gerekçesiz özel öneri atlanır.
  - *Faaliyet* (KVY-AN-06, 28): durum geçişleri (`None→draft/active/retired`, `draft→active/retired`, `active→retired`);
    etkin faaliyette hukuki sebep boşalmaz; `dpia_verdict` (son onaylı VKED) "İşleme yapılmamalı" ise etkinleştirme 400,
    etkin faaliyette `dpia_do_not_proceed` yüksek eksik ve `dpia.do_not_proceed` bildirimi (sahip + hazırlayan).
    "Kullanımdan kaldır" onay penceresiyle.
  - *İmha* (KVY-AN-14): saklama süresi 1–(36 500 gün / 1 200 ay / 100 yıl) tamsayı; `privacy.disposal_interval_months`
    1–6 doğrulayıcı; "Yapılamadı" ≥10 karakter not; tamamlamada (GRC açıksa) kalem başına öz değerlendirme bulgusu
    (KVKK md. 7) + DÖF, `disposal_items.action_id`; süre `privacy.disposal_failed_action_days` (30). Ekranda DÖF bağlantısı.
  - *Veri talebi* (KVY-AN-16, 17): `check_request` açılışta, beklerken her PATCH'te ve onay anında; faaliyet Etkin ve
    tabloyu kapsamalı (`activity_covers`: tablo veya kolon bağı).
  - *Başvuru* (KVY-AN-21): içerik, kişi referansı ve yanıt özetinde `pii.find_in_text` (TCKN, IBAN, kart, e-posta,
    telefon) → 400, değer iletide yok; `privacy.subject_text_checks` (boş liste kapatır).
  - *İhlal* (KVY-AN-26): "Kapat" penceresi kayıtlı önlemleri kutuya getirir (`transition(..., {value})`).
  - *Mevzuat* (KVY-AN-34, 35): değişmez `regulation_assessment_history`; "yeniden değerlendirme gerekli" (Uyumlu ↔
    otomatik Uyumsuz çelişkisi → madde Uyumsuz sayılır; `regulation.reassess_months` 12; aktarılan maddenin metni
    değişti); `POST /datagov/regulation/carry-over`, `GET .../clauses/{id}/history`; açık bulgu sayısı tüm sürümlerde
    aynı kodlu maddeden. Ekranda sayaç, süzgeç, aktarım ve geçmiş.
  - *Yapay zekâ* (KVY-AN-40, 41): faaliyet açığı Etkin faaliyet, VKED açığı Onaylı VKED arar; `dpia_do_not_proceed`
    açığı; Yasaklı sınıfta geliştirme/pilot/kullanım aşamasına geçiş 400, sınıflandırma kullanımdaki sistemi Yasaklı
    bulursa `ai.prohibited` bildirimi; sınıflandırmayı etkileyen alan veya kişisel veri tablosu bağlanınca
    `reclassify_reason` (sunucu yazar) ve `reclassify` yüksek açığı; sihirbaz temizler.
  - Kılavuzlar 26-kvkk, 27-yapay-zeka, 30-sss; `docs/VERI_MODELI.md`. Analiz Bölüm 10'da akışlar, adım ve durum
    tabloları (10.1–10.9), iş kuralları (KVY-İK-09a, 11, 13, 13a, 13b, 25, 27, 30, 30a, 33, 34, 50, 55, 65, 65a, 71,
    71a, 71b, 85a, 85b), eksik ve açık tabloları yeni davranışla yazıldı; "Giderildi" notları eklendi; Bölüm 11'de
    giderilen 143.
  - Demo: yeni `volume_privacy_controls` bölümü: "Çağrı merkezi ses analitiği" etkin faaliyetinde onaylı VKED
    "İşleme yapılmamalı" (bildirim Zeynep Demir'e), "Saha ekiplerinde sürekli konum takibi" taslak faaliyeti aynı kararla
    etkinleştirilemiyor; "Ek imha" kaydında yapılamayan `incident` kalemi için bulgu ve DÖF; KVKK'da Uyumlu girilip
    göstergeyle çelişen madde ve 430 gün önce değerlendirilmiş md. 13 (2 geçmiş satırı); yasaklı "Toplantı kayıtlarında
    çalışan duygu analizi" (fikir aşamasında), "Tedarikçi faturası okuma" sisteminde amaç ve kişisel veri değişti
    (yeniden sınıflandırma); MARA.MATKL'da gerekçeyle reddedilmiş özel nitelikli öneri.
  - Testler: `tests/test_bolum10_kvkk_yz.py` (14), `test_kvkk`, `test_mevzuat_yz`, `test_demo` beklentileri. Kabul
    betiğine `privacy_rules` (veri yazmaz: politika doğrulayıcıları 400, TCKN'li başvuru 400, sıfır süre 400, VKED
    kararlı faaliyetin etkinleştirilmesi 400, etkin faaliyette hukuki sebep boşaltma ve taslağa dönüş 400, kalkmış
    faaliyetin açılması 400, taslak faaliyetle veri talebi 400, yasaklı/kalkmış sistemin pilota alınması 400, yeniden
    sınıflandırma ve yeniden değerlendirme sayıları).
  - Sonuç: SQLite 408 test (2 atlandı), PostgreSQL 408 test geçti; defusedxml olmadan ilgili alt küme 40 test; smoke 139
    denetim; yerel kabul 37/37. Tarayıcıda gezildi (konsol hatası yok): etkin faaliyette "İşleme yapılmamalı" eksiği ve
    "Kullanımdan kaldır" onay penceresi, taslak faaliyette etkinleştirme engeli iletisi, imha kaydında "Yapılamadı" sayacı ve
    DÖF bağlantısı, boşluk analizinde "Yeniden değerlendirilmeli (2)" süzgeci ve md. 13 çekmecesinde gerekçe + geçmiş,
    yapay zekâ sistemlerinde yeniden sınıflandırma / VKED / yasaklı açıkları, ihlal kapanış penceresinde kayıtlı önlemler.
    CI 6c3aef3: sqlite, postgres, browser, security yeşil. Dağıtım 48000358471 (seed_demo + acceptance):
    `volume_privacy_controls` eklendi, parolalar değişmedi; sunucu kabulü 37/37 (K-059: 1 faaliyet "İşleme yapılmamalı"
    kararıyla etkinleştirilemedi, 1 yasaklı ve 1 yeniden sınıflandırma bekleyen yapay zekâ sistemi, KVKK'da 2 madde yeniden
    değerlendirilmeli); en yavaş yanıtlar sağlık kontrolü 948 ms, SLA ölçümleri 922 ms, kontroller 812 ms, KVKK boşluk
    analizi 810 ms. Analiz sayfası 15. sürüm.
- **Ö15 — Bölüm 01–05 [Çelişki] açık noktaları (2026-12-08, K-060).** Bölüm 01–05'teki 33 açık [Çelişki] kalemi
  giderildi (01: PLT-AN-02, 11, 24, 25, 30, 32, 34, 46; 02: FRM-AN-22, 33, 36, 38; 03: PRF-AN-01, 16, 17, 19, 27, 33, 34;
  04: RSK-AN-10, 11, 28, 38, 39, 42, 52, 53; 05: KNT-AN-02, 22, 27, 33, 34, 41). Hiçbiri kurum seçimi gerektirmedi,
  11.3'e taşınan olmadı. Kodun yanlış olduğu yerlerde kod, doğru olduğu yerlerde kılavuz, karar veya ekran metni düzeldi.
  - *Giriş*: kullanıcı adı başına ikinci sınır (tüm adreslerden 5 dakikada 30); tablo dolunca en eski anahtar düşer, yeni
    deneme reddedilmez. Kılavuz "hesap kilitlenmez" der.
  - *Bildirim*: `POST /notifications/retry` (Yönetici, kullanıcı oturumu, en çok 500 kimlik, `RETRY` izi); Bildirimler
    ekranında "Gönderilemeyenleri yeniden dene". Yeni olay `kri.red`.
  - *Dış denetçi* kılavuz uçlarını okur; *MCP* yalnızca kendi açtığı kayıp olayını günceller; "Politika Parametreleri"
    adı her yerde; yapay zekâ kartı ve ServiceNow açıklaması düzeldi; tek Excel düğmesi "Tedarikçi ve risk tabloları".
  - *Firma*: tedarikçi ilişkisi sahibi = firmanın "İlişki sahibi" (iki yönlü eşitleme, iz; göç 8); otomatik sözleşme
    kontrolü Sorumluluklar'daki "Sözleşme sahibi"ni de sayar; yeni firma formunda engellemeyen "Benzer adlı firma var"
    uyarısı (`GET /suppliers/similar`, içe aktarımla aynı `firms.norm_name`).
  - *Performans ve anket*: takvim ve iki otomatik kontrol tek vade işlevi (`dashboard.cadence_items`); takvimde
    "Tedarikçi anketi" ve yeni parametre açıklaması (göç 8, yalnızca değiştirilmemişse); şablon kopyasında `code` 400,
    `as_new` sunucuda yeni kod; `/suppliers/{id}/surveys` kampanya okuma izni ister (MCP 403).
  - *Risk*: kaynak değerleri altı (`data_asset` eklendi; `audit`, `bia` kaldırıldı; göç 8 veri varlığı risklerini düzeltti);
    kırmızıya geçen KRİ riski "Yeniden değerlendirilmeli" işaretler, risk ve gösterge sahibine bildirir (`KRI_RED` izi);
    şirket seçili RCSA kampanyası yalnızca o şirketin risklerine eşlenmiş kontrolleri alır; Risk Panosu süzgeci KRİ,
    geciken faaliyet, dönem ve nicel panele uygulanır (`risks.overview_filter`; nicel özet de); "İştah üstü" ve
    "Değerlendirilmemiş" tek tanım (`above_appetite_sql`, `unassessed_sql`; pano, Risk Panosu, sağlık kontrolü, risk ekranı).
  - *Uyum*: resmî madde ilişkisi gerekçeyle (≥10 karakter) pasifleşir/yeniden etkinleşir, gerekçe tarih ve kişiyle eklenir;
    onay bekleyen istisnayı yalnızca talep eden, sahip veya Yönetici düzenler; "Test tamamlanma" zamanında testi sayar
    (`tested` ayrı); Rol ve Yetki Matrisi'nin görev ayrılığı listesi koddaki kurallarla eşitlendi.
  - Kılavuzlar 00, 10, 11, 12, 20, 21, 22, 30; `docs/MCP_SOZLESMESI.md`, `docs/VERI_MODELI.md`. Analiz Bölüm 01–05'te iş
    kuralları (PLT-İK-04, 25a, 26, 60a, 90; FRM-İK-13a, 33a, 53, 59; PRF-İK-32, 49, 66, 79; RSK-İK-21, 24, 64a, 73, 99, 100,
    105a; KNT-İK-10, 60a, 99) yeni davranışla yazıldı, "Giderildi" notları eklendi; Bölüm 11'de giderilen 176.
  - Demo: yeni `volume_conflict_fixes` bölümü: değerlendirilmiş iki açık riske yeni KRİ (son iki ay yeşil/sarı, bu ay
    kırmızı) — riskler "Yeniden değerlendirilmeli", Okan Yıldız'a bildirim ve `KRI_RED` izi. Taze demoda geçmiş KRİ
    ölçümleri de kırmızıya geçişte riskleri işaretler. Kabul betiğine `conflict_rules` (veri yazmaz).
  - Testler: `tests/test_bolum01_05_celiski.py` (25), `test_demo` beklentisi (kırmızı KRİ işaretleri).
  - Sonuç: SQLite 433 test (2 atlandı), PostgreSQL 433 test geçti (tam koşudaki tek hata eski `test_demo` beklentisiydi;
    düzeltmeden sonra `test_demo` ve yeni modül iki motorda yeniden koşuldu); defusedxml olmadan ilgili alt küme 29 test;
    smoke 139 denetim; yerel kabul 38/38. Tarayıcıda gezildi (konsol hatası yok): Bildirimler'de "Gönderilemeyenleri
    yeniden dene" onay penceresi ve sonuç iletisi, yeni firma formunda "Benzer adlı firma var" uyarısı, şirket süzgeçli
    Risk Panosu ("Seçili risklerin faaliyetleri"), kırmızı KRİ'li riskte "Bağlı gösterge kırmızı eşiği aştı" uyarısı,
    resmî ilişkide gerekçeli "Pasifleştir" penceresi, istisnada Düzenle düğmesi (sahibe var, ilgisiz Tedarikçi
    Yöneticisine yok), Rol ve Yetki Matrisi görev ayrılığı sekmesi, takvimde "Tedarikçi anketi", Veri aktarımında tek Excel
    düğmesi. CI bd12a98: sqlite, postgres, browser, security yeşil. Dağıtım 48015781824 (seed_demo + acceptance):
    `volume_conflict_fixes` eklendi, parolalar değişmedi; sunucu kabulü 38/38 (K-060: iştah üstü pano = Risk Panosu =
    sağlık kontrolü = 18; şirket süzgecinde 4 risk, 1 geciken faaliyet; test tamamlanma 32/40, test edilen 38; 3 kırmızı
    KRİ bildirimi, 6 risk yeniden değerlendirilmeli); en yavaş yanıtlar sağlık kontrolü 944 ms, SLA ölçümleri 753 ms,
    bulgular 751 ms, denetim bağlamı 696 ms. Analiz sayfası 16. sürüm.
- **Ö16 — Bölüm 06–10 [Çelişki] açık noktaları (2026-12-08, K-061).** Bölüm 06–10'daki 36 açık [Çelişki] kalemi
  giderildi (06: DNT-AN-06, 11, 15, 17, 23, 29, 43, 46; 07: BCM-AN-11, 12, 19, 34, 36; 08: SDV-AN-04, 17, 18, 24, 27, 34,
  35; 09: VY-AN-04, 08, 12, 18, 26, 27, 38; 10: KVY-AN-02, 05, 09, 13, 19, 24, 31, 33, 38). Kurum seçimi gerektiren madde
  çıkmadı. Bölüm 01–10'da açık [Çelişki] kalmadı (DNT-AN-31 "kısmen giderildi"; kalan kısmı "İade et" geçişi, [Eksik] niteliğinde).
  - *Denetim*: tamamlanan denetimin Test planı dondurulmuş plandan (ekranda tarihli uyarı); kanıt talebinde kanıt bağı
    teslimde değil kabulde kurulur, iade edilen kanıt bağlanmaz ve aday listesinde kalır; açık/çalışılan yüksek ve
    kritik bulguda hedef tarih her kayıtta zorunlu (yeni, yükseltme, boşaltma); sertifika sağlık kontrolü
    `certification.warning_days`; dış denetçi yalnızca atandığı denetimlerin kontrollerini ve son denetimi atandığı
    sertifikaları görür, "Kapsamdaki diğer açık bulgular" ona boş ve ekranda gizli. Plan onayı ipucu (dört göz).
  - *Süreklilik*: yeni sağlık kontrolü "Kritik / yüksek BİA'ya bağımlı, etkin sözleşmesi olmayan tedarikçiler" (yüksek);
    BİA kodu yılsız (K-017 düzeltmesi).
  - *Doküman ve CMDB*: arşivdeki dokümanın madde eşlemesi 409 (tüm `ENDED`); kısıtlı doküman iletisi tam erişim
    listesi; CMDB şirketi yerel alan (senkron/itme yalnızca boş şirketi doldurur); Rol ve Yetki Matrisi MCP sütununda
    "Okur; toplu itmeyle yazar (K-019)" (`machine_note`, CSV'de de), Tedarikçi Yöneticisi açıklamasında süreç yok.
  - *KVKK ve yapay zekâ*: yeni politika `privacy.holidays` (YYYY-AA-GG listesi, doğrulanır) iş günü hesabında atlanır;
    tek "etkin saklama kuralı" (`privacy.active_retention_rules`: risk puanı, boşluk göstergesi, imha kapsamı ve
    durumu; pasif kural yok sayılır, faaliyetin pasif kuralı açık olur); ihlal göstergesi `privacy.notification_hours`;
    md. 6(3) istisnasıyla asgariye inen sistemde çelişen "işaretlenmedi" cümlesi yazılmaz.
  - Kılavuzlar 10, 12, 13, 22, 23, 24, 25, 26; `docs/VERI_MODELI.md`. Analiz Bölüm 06–10'da iş kuralları (DNT-İK-18,
    41, 74, 77, DNT-KB-11; BCM-İK-02, yeni 68; SDV-İK-55, 77, 81; VY-İK-39; KVY-İK-17, 23, 26, 31, 78) yeni davranışla
    yazıldı, "Giderildi" notları eklendi; Bölüm 11'de giderilen 212 (Risk 129/129, Çelişki 77/78).
  - Demo: `volume_conflict_continuity` (onaylı yüksek BİA, sözleşmesiz tedarikçiye bağımlı; sağlık kontrolünde 1 kayıt),
    `volume_conflict_privacy` (boşsa resmî tatil listesi 2026–2027; pasif saklama kuralına bağlı kişisel veri tablosu).
    Kabul betiğine `conflict_rules_b` (veri yazmaz).
  - Testler: `tests/test_bolum06_10_celiski.py` (14); `test_guvence`, `test_continuity`, `test_izlenebilirlik`, `test_demo`
    beklentileri yeni kurallara göre.
  - Sonuç: SQLite 447 test (2 atlandı), PostgreSQL 447 test geçti (tam koşudaki tek hata eski `test_standartlar`
    beklentisiydi: tarihsiz yüksek bulgu artık reddedilir; testte hedef tarih verildi, modül iki motorda yeniden koşuldu);
    defusedxml olmadan ilgili alt küme 47 test; smoke 139 denetim; yerel kabul 39/39. Tarayıcıda gezildi (konsol hatası
    yok): tamamlanan denetimin Test planı sekmesinde dondurulmuş plan uyarısı, sağlık kontrolünde "90 gün içinde süresi
    dolan sertifikalar" ve yeni BİA tedarikçisi kontrolü, Rol ve Yetki Matrisi'nde CMDB "toplu itmeyle yazar" ve Tedarikçi
    Yöneticisi açıklaması, 2027 denetim planında Denetçiye "Taslak planı Yönetici onaylar", KVKK süreli işler, mevzuat
    göstergeleri, faaliyette VKED aktarım bildirimi, yapay zekâ sisteminde md. 6(3) metni, görüntüleyicide doküman listesi.
    CI 198f0bc: sqlite, postgres, browser, security yeşil. Dağıtım 48033174655 (seed_demo + acceptance):
    `volume_conflict_continuity` ve `volume_conflict_privacy` eklendi, parolalar değişmedi; sunucu kabulü 39/39 (K-061:
    sözleşmesiz kritik BİA tedarikçisi 1, sertifika uyarısı 90 gün/3 sertifika, 21 resmî tatil, tarihsiz yüksek bulgu
    reddedildi, 5 tamamlanmış denetimin test planı dondurulmuş plandan); en yavaş yanıtlar SLA ölçümleri 1296 ms, sağlık
    kontrolü 1168 ms, KVKK boşluk analizi 1160 ms, denetim bağlamı 1079 ms (sınır 1,5 sn; Ö15'e göre yükseldi, izlenecek).
    Analiz sayfası 17. sürüm.
- **Ö17 — Bölüm 01 [Eksik] açık noktaları (2026-12-08, K-062).** Bölüm 01'deki 20 [Eksik] kalemin tamamı giderildi
  (PLT-AN-03, 05, 07, 13, 14, 16, 18, 19, 20, 22, 23, 27, 29, 31, 33, 36, 37, 39, 43, 44); erteleme ve yeni bağımlılık yok.
  - *Oturum ve kimlik*: `session.idle_minutes` (30 dk) ve `session.max_hours` (12 sa) politikaları; süre dolunca giriş
    sayfası "oturumunuz sona erdi" der, denetim izine yazılır. Yerel modda sol altta **Parola** düğmesi (kendi parolasını
    değiştirme; diğer oturumlar kapanır). Giriş, parola ve Entra sayfaları `TEDARIK_APP_NAME` adını taşır. Entra girişinde
    boş e-posta belirteçten dolar (kopya modül değişmedi; `session.py`).
  - *Parametreler*: koddaki eşikler politikaya taşındı (`platform_access.flag_days`, `health.thresholds`,
    `health.weights`; İşlerim "yakında" sınırı `schedule.warning_days`). 29 parametreye doğrulayıcı; doğrulayıcısız
    parametreyi test yakalar (76 kod). Mevzuat süreleri yasal üst sınırlı. Kişinin yaptığı değişiklik en az 10 karakter
    gerekçe ister; `policy.dual_control` listesindekiler (KVKK süreleri, resmî tatiller) başka Yöneticinin onayıyla geçerli.
  - *Kayıt güvenliği*: kayıt formu `If-Match` (okunan `updated_at`; hiç güncellenmemiş kayıtta `none`) gönderir, arada
    değişen kayıt 409 "Kayıt siz düzenlerken değişti"; çift gönderim engeli ve POST işlem anahtarı (10 sn içinde aynı yanıt).
  - *Bildirim ve iş*: `platform_access.expiring` (erişim sonu hatırlatması), `action.assigned`, `finding.assigned`,
    `finding.responded` olayları. Dışa aktarma 5.000 satırda kesilirse başlık, Excel "Uyarı" sayfası ve ekran iletisi.
    Deneme çalıştırması satırları yazıp geri alır (tekillik, kapsam ve kurallar denemede de çalışır); parti durumu
    "Deneme (yazılmadı)" / "Uygulandı". `/ai/status` okuma yetkisi ister; Entra ayarı kaydında yeniden başlatma uyarısı.
  - *Sağlık puanı geçmişi*: değiştirilemez `tdr_health_snapshots`; günlük `grc.run` işi puanı yazar, Sağlık kontrolü
    ekranı 30 günlük eğilimi çizer (tek gün varsa "eğilim ikinci günden itibaren" iletisi). Demo: `volume_health_history`
    (dünden geriye 30 günlük sentetik puan; bugünü günlük iş yazar).
  - Kılavuzlar 00, 10, 13, 22; `docs/VERI_MODELI.md`. Analiz Bölüm 01'in parametre tablosu yeniden üretildi (76 satır),
    iş kuralları yeni davranışla yazıldı, 20 "Giderildi" notu; Bölüm 11'de giderilen 232, açık [Eksik] 199.
  - Kabul betiğine `platform_gaps` (veri yazmaz: oturum sonu sayfası, gerekçesiz/yanlış türde parametre 400, eski
    `If-Match` 409, ikinci onay listesi, sağlık ağırlıkları ve geçmişi, `/ai/status` yetkisi, parti durumu etiketleri).
  - Testler: `tests/test_bolum01_eksik.py` (16); politika güncelleyen testlere gerekçe; `test_demo` sağlık geçmişi.
  - Tarayıcıda gezildi: süre dolmuş oturum iletisi, Parola düğmesi ve "Vazgeç ve geri dön", ikinci onay bekleyen
    parametreyi başka Yöneticinin onaylaması, sağlık eğilimi, doküman kurallarında gerekçe. Smoke 139 denetim, yerel kabul
    40/40. Bulunup düzeltilenler: Firma 360'ta ilişki ekledikten sonra eski sürümle açılan form 409 veriyordu (form artık
    taze kaydı okur); giriş sayfasında favicon 404'ü.
  - CI `3fc94cd` yeşil (SQLite, PostgreSQL, tarayıcı, güvenlik). Test sunucusuna `ee5e7ae` ile kuruldu (çalıştırma
    48055363999): demo verisine sağlık puanı geçmişi eklendi, kullanıcı parolaları değişmedi.
- **Kurum sunucusuna teslim hazırlığı (2026-12-08, K-063).** Gökhan Bey geliştirmeyi şirket sunucularına çekecek; kurulum
  belgesi ve betik kurum ortamına göre tamamlandı.
  - `deploy/deploy.sh`: kalıcı ayarlar `/opt/tedarik/settings.env` içinde (`TEDARIK_*` anahtarları; kurulum girdisindeki
    alan adı yalnızca kendi satırını değiştirir). Kurum sertifikası (`secrets/tls_cert.pem`, `tls_key.pem` →
    `deploy/Caddyfile.cert`, ACME yok, 14 gün süre uyarısı); kurumsal ters vekil (`TEDARIK_PUBLIC_URL`, `TEDARIK_BIND`;
    Caddy başlatılmaz, eskisi kaldırılır, düz HTTP port uyarısı); çıkış vekili (`TEDARIK_OUTBOUND_PROXY`,
    `TEDARIK_NO_PROXY`); `TEDARIK_MODULES` compose'a geçer (boş = varsayılan). Entra dönüşü `TEDARIK_PUBLIC_URL`'den.
    Kurulum sonu sağlık denetimi ek Python imajı çekmez, uygulama imajıyla dinlenen adrese bakar.
  - `deploy/nginx-kurum.conf.example` (Host başlığı korunur, X-Forwarded-For, 20 MB gövde, erişim günlüğü kapalı).
  - `docs/DAGITIM.md` baştan düzenlendi: gereksinimler ve dış erişim tabloları, kurum vekili, `git clone` ile kurulum,
    dört erişim biçimi, ilk giriş, kurulum sonrası gözden geçirilecek parametreler, güncelleme ve geri dönüş, internetsiz
    sunucu, yedek. Düzeltilen eski hatalar: gerçek geri yüklemede `secrets/database_url` değiştirmek kalıcı değildi
    (betik her kurulumda yeniden yazar) → veritabanı yeniden adlandırma; `-f compose.yaml` ile verilen elle komutlar
    `TEDARIK_SECRETS` olmadan çalışmıyordu → `docker compose -p tedarik` ve `docker exec`. `README.md` güncel (GRC
    platformu, modüller, kodsuz API örneği, ortam değişkenleri).
  - Testler: `tests/test_kurulum.py` (9): betik sahte docker/chown/ss ile uçtan uca çalıştırılır; varsayılan kip,
    alan adı girdisinin diğer ayarları koruması, kurum sertifikası, eksik anahtar, kurumsal ters vekil, geçersiz ayarlar
    (compose'a gidilmeden durur), compose varsayılanları, boş modül listesi, yerleşik vekilin yanıt sıkıştırması.
  - Yerel Docker provası: 2026-11-13 sürümüyle kurulmuş veritabanı yeni sürüme güncellendi (göç ve güncelleme öncesi
    yedek), hazır imaj yolu (`TEDARIK_SKIP_BUILD=1`), kurum sertifikası kipinde Caddy kendi sertifikamızı sundu, ters vekil
    kipine geçişte eski Caddy kalktı ve nginx önünde köken denetimi (aynı köken 401, yabancı köken 403) ile güvenlik
    başlıkları doğrulandı, yedek yeniden adlandırma yoluyla geri yüklendi.
  - Test sunucusu (CI `ee5e7ae` yeşil; kurulum 48055363999): kurulum, geri yükleme denemesi (194 tablo) ve yalıtım
    denetimi tamam; veri dökümü yenilendi (`veri-dokumu/hetzner-demo.json.gz`, 177 tablo, 16.628 satır; kullanıcılar ve
    sırlar hariç). Kabul 39/40: 1.000 satırlık SLA ölçümleri listesi uzak istemcide 2.236 ms sürdü (sınır 1.500 ms),
    çünkü yanıtlar sıkıştırılmıyordu (221 KB).
  - Yanıt sıkıştırma (K-063 madde 7): iki Caddyfile'a `encode zstd gzip`, nginx örneğine `gzip on`. Kabul betiği tarayıcı
    gibi `Accept-Encoding: gzip` gönderir. Yerelde Caddy arkasında aynı liste 221 KB'tan 10 KB'a (gzip) indi. Oturum çerezi
    `SameSite=Strict`; yanıtta CSRF belirteci olmadığından BREACH riski yok. Yeniden kurulum (`2ab8ff1`, 48068654762):
    **kabul 40/40**; en yavaş: sağlık kontrolü 1.048 ms, SLA ölçümleri 974 ms, KVKK boşluk analizi 968 ms.
  - CI: PostgreSQL işi yavaş koşucuda 30 dk sınırına takıldı; iptal anına kadar çalışan 463 testin hepsi geçmişti.
    Yeniden çalıştırmada iş 29,5 dk sürdü; sınır 45 dk yapıldı. Kurulum dosyalarındaki eski "Tedarik Portalı" adı
    "GRC Platformu" oldu.

- **Ö18–Ö26 — Bölüm 02–10 [Eksik] açık noktaları (2026-12-09, K-064 – K-072).** Bölüm 02–10'daki 199 [Eksik] kalem ve
  2 "kısmen giderildi" kalemi kapandı. Yeni bağımlılık yok. Her bölüm kendi kararı, testi, kılavuz güncellemesi, demo
  bölümü ve analiz notlarıyla geldi. Kurum seçimi gerektiren yerler doğrulayıcılı politika parametresidir.
  - *Ö18 Bölüm 02, K-064*: firma yaşam döngüsü (gerekçe, kim, ne zaman), ilişki dönemleri (değiştirilemez), çıkış
    kontrol listesi, kademe ve kritiklik dayanağı, firma birleştirme, kaynak kaydı taşıma, sözleşme bitişi ve fesih
    ihbarı (`contract.ending`), kaynak bulmada teklif kuralları. Test: `tests/test_bolum02_eksik.py` (26).
  - *Ö19 Bölüm 03, K-065*: değerlendirme sonuç kararı ve onayı, SLA kaçırma olayı, anket daveti ve hatırlatması, risk
    sinyali bağları. Test: `tests/test_bolum03_eksik.py` (26).
  - *Ö20 Bölüm 04, K-066*: iştah beyanı sürümleri, risk gözden geçirmesi ve raporu (değiştirilemez), azaltma ağırlıkları,
    tolerans üstü kabul, KRİ ek süresi, RCSA sapma eşiği ve bulgusu, kayıp bildirim eşiği ve analiz süresi.
    Test: `tests/test_bolum04_eksik.py` (28).
  - *Ö21 Bölüm 05, K-067*: kontrol görevinde kişi rolleri, not zorunlu sonuçlar, olay tetikleyicisi ve devir; örneklem
    büyüklüğü; yükümlülük gözden geçirmesi; istisna bitiş takibi; okundu beyanı hatırlatma ve kendiliğinden kapanma;
    erişim gözden geçirmesinde gözden geçiren rolleri ve uygulama ayrılığı; dış denetçi için süzülmüş uyum görünümü
    (`external.compliance_view`, varsayılan kapalı). Test: `tests/test_bolum05_eksik.py` (30).
  - *Ö22 Bölüm 06, K-068*: plan kapasitesi, evren sinyalleri, puan ağırlıkları ve seçim eşikleri, program hedefi ve
    gözden geçirmesi, denetçi yetkinliği, ekip tarafsızlığı, durum geçiş tablosu, kâğıdın test sonucuna bağı, kök neden,
    yanıt süresi ve katılmama kararı, DÖF iadesi, türü ve etkinlik tarihi, rapor yayımı (değiştirilemez dağıtım kaydı),
    SoA onayı ve sürümü, sertifika süresinin kendiliğinden dolması, dış denetçi okuma izi, kısıtlı kanıtın dış denetçiye
    gerekçeyle açılması. Test: `tests/test_bolum06_eksik.py` (23).
  - *Ö23 Bölüm 07, K-069*: BİA ve planın dört gözle onayı ve sürüm görüntüsü, BİA kaynakları, kriz görevi ataması ve
    gecikme bildirimi, başarısız tatbikatın plan sahibine bildirimi. Test: `tests/test_bolum07_eksik.py` (26).
  - *Ö24 Bölüm 08, K-070*: süreç gözden geçirmesi, dış taraf türü, dış kaynaklı doküman, akış süresi, revizyon nedeni,
    imha kararı, yeni revizyonda okundu beyanı yenileme, elle CMDB ilişkisi, CMDB senkron tazeliği.
    Test: `tests/test_bolum08_eksik.py` (25).
  - *Ö25 Bölüm 09, K-071*: yeniden adlandırılan tablonun iş tanımının korunması, katalog ve soy kütüğü tazeliği, sahiplik
    teyidi, terim sürümü, kalite bulgusu termini, ölçüm kayıtlarının arşivlenmesi, elle kalite sonucunda kanıt ve dört
    göz. Test: `tests/test_bolum09_eksik.py` (26).
  - *Ö26 Bölüm 10, K-072*: keşif, DPA, imha, veri talebi, başvuru, ihlal ve VKED süreçlerinde ikinci kişi, bitiş ve
    yeniden değerlendirme adımları; AB Yapay Zekâ Tüzüğü takvimi parametresi. Test: `tests/test_bolum10_eksik.py` (20).
- **Ö27–Ö30 — [Karar bekliyor] maddeleri ve kurum kararları (2026-12-09, K-073 – K-076).**
  - *Ö27, K-073*: yerel modda isteğe bağlı TOTP ikinci etkeni (`auth.local_mfa`: off / optional / required; varsayılan
    optional). Sır şifreli saklanır ve bir kez gösterilir; Yönetici sıfırlar ama sırrı göremez. Test: `tests/test_mfa.py` (20).
  - *Ö28, K-075*: düzenlenebilir risk taksonomisi (`risk.categories`), müşteri riski gizliliği
    (`risk.confidential_companies`; liste, sayı, arama, takvim, bağlam, hata iletisi ve iz kaydında gizlenir; bağlı
    doküman revizyonunda da), hiyerarşik birim kapsamı (`unit_scope.descendants`). Varsayılanlarla davranış değişmez.
    Test: `tests/test_karar_bekliyor_gorunurluk.py` (17), `tests/test_karar_bekliyor_risk.py` (9).
  - *Ö29, K-074*: SLA eşikleri, dış kayıt numarası, risk kabul süresinin dolması (varsayılan `flag`: süresi dolan kabul
    işaretlenir), KRİ ölçüm düzeltmesi (değiştirilemez düzeltme kaydı), önizleme modülleri.
  - *Ö30, K-076*: Gökhan Bey'in kararları: Denetçi gizli müşteri risklerini görmez; yetki çemberi dışındaki faaliyet
    veya KRİ sahibi gizli riskteki kendi kaydını görmez; erişim gözden geçirmesi TOTP'si olmayan yerel hesabı "İkinci
    etken yok (yerel hesap)" diye işaretler ve toplu onaya katmaz. Parametre ekranında JSON değerler `\uXXXX` kaçışı
    olmadan okunur.
  - Analiz: Bölüm 01'in parametre tablosu 165 kodun tamamını, bildirim olayları satırı 79 olayı listeler. Bölüm 11
    üreticisi kalemin en son durum notunu esas alır. **450 açık noktadan 447'si giderildi**; kalan 3 madde kurum kararı
    veya girdisi bekler (aşağıda "Bilinen eksikler").
  - Birleştirme: dokuz bölüm paralel geliştirildi ve tek dala birleştirildi. Birleştirmede bulunan uyumsuzluklar
    düzeltildi: gizli risk süzgeci KRİ düzeltmelerine, sağlık kontrolüne, süreç bağlamına, doküman revizyon nedenine ve
    denetim evreni risk sinyaline uygulandı; kabul betiği ve demo bulguyu kök nedenle kapatır; Bölüm 05 testi denetimi
    başlatıp sonuç yazar. CI'ın SQLite işi yalnızca standart kütüphaneyle çalışır; TOTP bütünleşik testleri
    (`IkiAdim`) `cryptography` yoksa atlanır (sır şifreli saklandığı için).
    CI'ın PostgreSQL turu tek işte yavaş koşucuda 45 dk sınırını aştı (749 test, hata yoktu). Tur artık üç paralel
    işte koşar: `scripts/run_tests.py --shard N/3` modülleri test sayısına göre dengeler (her parça ~250 test);
    yerelde `python scripts/run_tests.py` bütün takımı çalıştırır. Test: `tests/test_ci_parcalar.py`.
  - Test sunucusu kurulumu (2026-12-09, `39d8302`): uygulama yeni sürümle ayağa kalktı, ama demo bölümleri eklenirken
    `volume_risk_governance` durdu. Önceki sürümle yüklenmiş demoda birim kodları farklı olduğu için kişinin birimi
    kodla bulunamıyordu. Demo yüklemesi tek işlemdir; veri değişmedi. Düzeltme: bölüm birimi hesabın
    `tdr_user_units` atamasından okur (yoksa adla), kapsam dışında koordinatör kaydeder. Sunucu verisinin dökümü
    (`veri-dokumu/`) boş veritabanına yüklenip demo bölümleri üzerine eklenerek denendi: altı bölüm de eklendi.
    `deploy.sh` demo hatasının Python izini CI günlüğüne değil root'un okuyabildiği `.demo-seed.err` dosyasına
    yazar. Test: `test_demo` (eski birim kodları), `test_kurulum` (iz ve parola günlüğe gitmez).
  - İkinci kurulum (2026-12-09, `14dc8a5`, çalıştırma 48286330832): altı demo bölümü eklendi
    (`data_followups`, `volume_risk_governance`, `volume_bcm_k069`, `volume_k070_process_docs`,
    `volume_compliance_k067`, `volume_assurance_k068`), var olan parolalar değişmedi; 102 menü ekranı hatasız. Canlı kabul
    testi 39/40: yalnızca "Yanıt süreleri" kaldı. Sağlık kontrolü uzak istemciden 1.652 ms sürdü (sınır 1.500 ms; önceki
    sürümlerde 1.050–1.170 ms). Neden: yeni maddelerle sorgu sayısı 265'ten 473'e çıkmıştı. Sunucuda sorgu başına
    ~2,5 ms gidiyor; her istekte ayrıca ~0,85 sn ağ ve TLS payı var.
  - Performans düzeltmesi:
    - `db.read_cache`: salt okunur hesaplamada aynı sorgu bir kez çalışır, her çağıran kendi kopyasını alır; yazma
      önbelleği boşaltır. Önbellek açıkken `policy()` tüm parametreleri tek sorguda okur.
    - `firm_ops.tier_floors`: kritiklik tabanı tüm firmalar için tek sorguda hesaplanır.
    - `privacy.gap_inputs`: KVKK faaliyet eksiklerinin girdileri beş sorguda okunur; sağlık kontrolü, KVKK panosu ve
      mevzuat boşluk analizi kullanır.
    - `people.health_items`: kişi alanları tek `UNION ALL` sorgusuyla okunur.
    - Sorgu sayıları: sağlık kontrolü 473 → 197, KVKK panosu 443 → 169, mevzuat boşluk analizi 143 → 46.
    - Sunucu verisinin kopyasında (PostgreSQL) dört uç noktanın yanıtı Yönetici, Denetçi, Görüntüleyici, Tedarikçi
      Yöneticisi ve Birim Kullanıcısı için eski kodla birebir aynı.
    - Test: `test_okuma_onbellegi` (önbellek kopya döner ve yazmada boşalır; sağlık kontrolü önbellekle aynı sonucu
      verir ve hiçbir sorguyu tekrarlamaz; toplu girdiler tekil hesapla aynı).
  - Üçüncü kurulum (2026-12-09, `ab35837`, çalıştırma 48293248521): canlı kabul testi **40/40 geçti**, 102 menü ekranı
    hatasız. En yavaş istekler: SLA ölçümleri 1.212 ms (tek sorgu; 1.000 satırlık yanıtın ağ payı), sağlık kontrolü
    1.190 ms (önce 1.652), denetim bağlamı 1.092 ms, risk kaydı 1.057 ms. Testler: SQLite 758 (2 atlandı), PostgreSQL üç
    parça 253 + 253 + 252, CI altı işin altısı yeşil.
  - Yeni varsayılanların getirdiği engeller (kurum istemezse parametreyi değiştirir):
    - Bulgu kök nedensiz kapanmaz.
    - Devam eden denetim iptal edilmez; başlamamış denetime test sonucu yazılmaz.
    - Kapasiteyi aşan plan gerekçesiz onaylanmaz.
    - Doğrulamadaki DÖF yalnızca gerekçeli "İade et" ile geri döner.
    - BİA ve plan dört gözle onaylanır.
    - Firma sona erdirme çıkış sürecinden geçer ve Yönetici işidir.
    - Değerlendirme sonuç kararı ister.
    - Aktif süreci olan kategori pasifleşmez.
    - Periyodik imhayı kaydın sorumlusu kapatamaz.
    - İhlal, ilgili kişi kararı olmadan kapanmaz.

    Ayrıca:
    - `access_review.reviewer_roles` varsayılanı bütün iç rollerdir (Görüntüleyici dahil).
    - `control_task.person_roles` Uyum Sorumlusu'nu kapsamaz.
    - Erişim düzeltmesindeki ayrılık Yöneticiye de uygulanır.

- **K-077 — kalan kurum kararları (2026-12-09).** Gökhan Bey'in yanıtları:
  - *PRF-AN-28:* Tedarikçi anketlerini tedarikçinin kendisi değil, şirket içindeki sahibi ve paydaşları yanıtlar.
    Dış katılımcı modeli kurulmaz. Kampanyanın Davetliler sekmesine **Sahip ve paydaşları davet et** eklendi:
    - Seçilen (veya tüm) hedef tedarikçiler için firma sahibi (`suppliers.owner`) ile süren angajmanların iş sahibi
      kendi tedarikçisi adına davet edilir. İlişki hedefli kampanyada yalnızca o ilişkinin iş sahibi davet edilir.
    - Kullanıcıya bağlı olmayan veya devre dışı kişiler ile sahibi olmayan tedarikçiler atlanır ve iletide listelenir.
    - Zaten davetli kişi atlanır. Bağımsız ankette düğme yoktur.
    - Kılavuz: `20-tedarikci-yonetimi.md`.
  - *BCM-AN-26:* Kriz görevleri ServiceNow'a yazılmaz. ServiceNow'a yazma yalnızca DÖF'te kalır.
  - *KVY-AN-43:* ISO/IEC 42001 eşlemesi lisanslı metin gelince yapılır. Madde "Karar verildi" notuyla açık kalır. Bölüm 11
    üreticisi bu notu tanır: kalem açık sayılır ama "kurum kararı bekleyen" tablosundan çıkar.
  - *Yerel iki adımlı giriş:* `auth.local_mfa` `optional` kalır. Entra bağlantısından sonra `TEDARIK_AUTH_MODE=entra` ile
    yerel giriş kapanır ve yerel yönetici devre dışı bırakılır. DAGITIM'deki "required önerilir" ifadesi bu kararla
    değiştirildi.
  - **Analiz: 450 açık noktadan 449'u giderildi**; yalnızca KVY-AN-43 lisanslı metni bekler.
  - Test: `tests/test_k077.py`.
- **K-078 — depodan eksiksiz kurulum (2026-12-09).** Gökhan Bey: "github'dan kodu çektiklerinde demo data ve metadata
  sistemde yer almayacak; eksiksiz olmalı."
  - *Herkese açık döküm:* `dataio export --public`, denetim izinin hesap olaylarını (`object_type = users`: giriş, çıkış,
    parola, TOTP; istemci IP adresi taşır) çıkarır.
  - *Döküm alma:* Kurulum işinin `data_export` girdisi dökümü `--public` ile ve kabul testi bittikten sonra alır.
    Dökümü dala eklemeden önce hesap olayı, gizli tablo, parola özeti ve sentetik olmayan e-posta adresi arar.
  - *Tek adımda yükleme:* `settings.env` dosyasına `TEDARIK_LOAD_DUMP=1` yazılırsa `deploy.sh` depodaki dökümü yalnızca
    boş kuruluma yükler (`import --if-empty`; doluysa atlar). Yerel girişte `python -m tedarik.demo accounts` ile 10 demo
    hesabını rolleri ve birimleriyle açar. Geçici parolalar yalnızca root'un okuduğu `.demo-users` dosyasına yazılır.
    Python izi günlüğe değil `.data-import.err` dosyasına gider.
  - *Kurulum belgesi:* Depo kökünde **`KURULUM.md`** (teknik ekip için adım adım). Belge erişim biçimi seçimini, demo
    seçeneklerini, ilk girişi, doğrulama listesini, demodan gerçek kullanıma geçişi (veritabanını yeniden adlandırarak
    boşaltma), Entra'ya geçişi, güncellemeyi ve sorun gidermeyi anlatır. `docs/DAGITIM.md` başvuru belgesi olarak kaldı;
    `veri-dokumu/README.md` ve README güncellendi.
  - *Yerel Docker provası:*
    - Çalışan kurulumun veritabanı KURULUM 7'deki adımlarla boşaltıldı.
    - `TEDARIK_LOAD_DUMP=1` ile kuruldu: döküm yüklendi (173 tablo, 16.628 satır) ve 10 demo hesabı açıldı.
    - Demo yöneticisi ve birim kullanıcısı girip parola değiştirdi. Ekranlar dolu geldi, sağlık puanı 79 oldu, İşlerim doldu.
    - İkinci kurulum dökümü atladı.
    - Çalışan kapsayıcıdan alınan `--public` dökümde 1.000 hesap olayı çıkarıldı ve IP adresi yoktu.
  - *Test sunucusu ve güncel döküm (2026-12-09):*
    - CI 6/6 yeşil (`718a154`) ve dağıtım tamamlandı (demo, kabul, döküm).
    - Kabul testi ilk denemede 39/40 geçti. Tek kalan denetim uzak istemciden yanıt süresiydi (risk listesi 1,64 sn; sınır
      1,5 sn). Aynı gün 10:56'daki çalıştırmada da başka bir ekranda tek seferlik aşım olmuştu. Kabul yeniden
      çalıştırıldı: 40/40, en yavaş istek 0,92 sn.
    - Döküm `--public` ile alındı: 200 tablo, 16.572 satır, 0,86 MB. 1.211 hesap olayı çıkarıldı; parola özeti ve izin
      dışı e-posta yok.
    - Yerelde boş PostgreSQL veritabanına `import --if-empty` ile yüklendi (191 tablo, 16.572 satır). 10 demo hesabı
      rolleriyle açıldı; ikinci yükleme atlandı.
  - Test: `tests/test_k078.py` (3), `tests/test_kurulum.py` (betik akışı; parola ve iz günlüğe gitmez).

## Bilinen eksikler

- **Analizde tek açık madde: KVY-AN-43** (ISO/IEC 42001 eşlemesi). Karar verildi (K-077 md. 3); lisanslı metin
  gelince yapılır. Diğer 449 madde giderildi.
- **SAP ve Dynamics başlıkları hâlâ tahmin** (`transfer.py` `ALIASES`); gerçek dışa aktarım bekleniyor. Portalın kendi şablonu bu tahmine bağlı değildir.
- **Entra akışı gerçek kiracıda denenmedi.** Testler sentetik token ve anahtarla; kurumsal kabul testleri KS GRC `docs/ENTRA_ID.md` tablosundaki gibi kiracıda yapılmalı.
- **Test adresi sslip.io üzerinde** (üçüncü taraf DNS); kurum ağındaki FortiGuard filtresi sınıflandırılmamış adres olarak
  engelliyor. Kurum alan adı gerekir (K-014, K-035); kurulum iki adresi birlikte sunmaya hazır.
- **KS GRC verisinin taşınması yapılmadı:** iş modeli taşındı; KS GRC'deki gerçek kayıtları (standart eşlemeleri, kontroller, denetimler, kanıt dosyaları) aktaracak içe aktarım henüz yok.
- **Konteyner imajı taraması (trivy) yok;** bandit, pip-audit ve sır taraması CI'da.
- **TLS denetimi yapan kurum çıkış vekili:** uygulamaya kurum kök sertifikası eklenemiyor (ServiceNow için yalnızca
  `TEDARIK_SN_CA_FILE` var). Entra, ServiceNow ve Teams adresleri denetimden muaf tutulmalı (K-063).
- **Çevrimdışı imaj taşıma:** `docker save`/`load` ile PostgreSQL ve Caddy imajlarının özeti klasik Docker imaj
  deposunda kaybolur; internetsiz sunucuda kurum kayıt deposu aynası önerilir (`docs/DAGITIM.md` 7.2).
- **ServiceNow bağlantısı gerçek kurumda denenmedi:** bağlayıcı sahte sunucuyla test edildi; özel alan adları (`u_os_end_of_support` vb.) kurumun CMDB'sine göre eşlenmeli. Test sunucusundaki CI'lar sentetik MCP itmesidir.
- **E-posta ve Teams bağlantıları tanımlanmadı:** altyapı ve sınama hazır; kurumun SMTP sunucusu/gönderici hesabı ve
  Teams kanalı web kancası girilince bildirimler gider.
- **Telifli standart metinleri yok:** ISO ailesi, TS EN 50600, PCI DSS ve CIS lisanslı kopyadan içe aktarılmalı; resmî
  çapraz eşleme tabloları (ör. NIST OLIR, ISO 27001 ↔ 27701) da kurum kopyasından içe aktarılmalı.
- **Claude SDK paketi kurulu değil:** yapay zekâ önerileri kural tabanlı çalışıyor; `anthropic` paketinin
  requirements.txt'e (sürüm ve hash ile) eklenmesi onay bekliyor.
- **Veri yönetişimi Faz 6'nın bilgi bekleyen kısımları:** ISO/IEC 42001 eşlemesi (lisanslı metin), yapay zekâ önerileri
  (anthropic onayı), GraphQL/olay kuyruğu (kullanacak dış sistem ve bağımlılık onayı). Yapay zekâ sınıflandırması ve mevzuat
  boşluk analizi ön göstergedir, hukuki görüş değildir. Kalite kuralları gerçek kurum kaynağında henüz çalıştırılmadı (SQLite, PostgreSQL ve CSV ile sınandı). Soy kütüğünde SQL'den kolon çıkarımı (sqlglot onayı) ve Power BI rapor soy kütüğü (Scanner API) yok. Hazır sorgular ve toplayıcının SQL sürücüsü yolu gerçek SAP, ServiceNow, Dynamics ve Power BI ortamında henüz
  denenmedi (sentetik dosyalar, SQLite ve PostgreSQL ile test edildi). ServiceNow, Dynamics ve Power BI'ya doğrudan API bağlantısı yok.

## Sıradaki adımlar (sırayla)

1. ~~**KS GRC'yi tam oku ve uyumu doğrula.**~~ Tamamlandı (2026-11-13).
2. ~~**Veritabanı temeli: PostgreSQL** (K-011).~~ Tamamlandı (2026-11-13).
3. ~~**Kimlik aktarımı.**~~ Tamamlandı (2026-11-13).
4. ~~**Excel.**~~ Tamamlandı (2026-11-13). Kalan: gerçek SAP/Dynamics başlıklarıyla `ALIASES` doğrulaması.
4a. ~~**Anket motoru**~~ Tamamlandı (2026-11-13). Not: anket tabloları değişti; eski iskelet veritabanı varsa silinip yeniden açılmalı (üretim verisi yok).
5. ~~**Arayüz.**~~ Tamamlandı (2026-11-13).
6. ~~**Dağıtım.**~~ Tamamlandı (2026-11-13). Kalan: CI'a gitleaks, trivy, bandit, pip-audit; kalıcı alan adı ve TLS.
7. ~~**Periyodik işler.**~~ Tamamlandı (2026-11-13).
8. ~~**MCP sözleşmesi.**~~ Tamamlandı (2026-11-13): `docs/MCP_SOZLESMESI.md`. Kalan: KS GRC tarafında örnek kontrollerin tanımlanması.
9. ~~**TLS, demo verisi, KS GRC taşıması.**~~ Tamamlandı (2026-11-15).
10. ~~**GRC platformu dönüşümü** (13 madde).~~ Tamamlandı (2026-11-15).
10a0. ~~**Güvenlik taraması, Entra MFA, denetim arşivi, ServiceNow MCP istemcisi.**~~ Tamamlandı (2026-11-15).
10a. **ServiceNow bağlantısı:** kurum adresi, salt okunur hizmet hesabı, özel alan eşlemesi; ilk senkron ve kural eşiklerinin kurumla belirlenmesi.
10b. ~~**Veri yönetişimi Faz 0–1:** yol haritası, veri sözlüğü ve katalog.~~ Tamamlandı (2026-11-15, K-028).
10d. ~~**Veri yönetişimi Faz 2 — KVKK ve sınıflandırma**~~ Tamamlandı (2026-11-15, K-029).
10e. ~~**Veri yönetişimi Faz 3 — otomatik toplama**~~ Gökhan Bey'den bilgi beklemeyen kısmı tamamlandı (2026-11-15, K-030).
10f. ~~**Veri yönetişimi Faz 4 — soy kütüğü ve etki analizi**~~ Bilgi/onay beklemeyen kısmı tamamlandı (2026-11-15, K-031).
10g. ~~**Veri yönetişimi Faz 5 — veri kalitesi**~~ Tamamlandı (2026-11-16, K-032). Sıradaki: Faz 6 (KVKK/GDPR boşluk analizi —
     kamuya açık tam metinler; yapay zekâ model envanteri ISO/IEC 42001 lisanslı metin, yapay zekâ önerileri anthropic onayı bekliyor).
     Eski not: kişisel veri keşfi (kolon adı sözlüğü, TCKN/VKN/IBAN/kart doğrulayıcıları;
     öneri → veri yöneticisi onayı), VERBİS uyumlu işleme envanteri (amaç, hukuki sebep, kategori, ilgili kişi grubu, alıcılar,
     yurt dışı aktarım, saklama süresi) kolonlara bağlı, saklama ve imha takvimi, veri varlığı risk puanı, maskeleme ve erişim
     talebi akışları, KVKK ihlal kaydında etkilenen veri varlıkları. Ardından Faz 3: SAP HANA, ServiceNow, Dynamics 365, Power BI
     bağlayıcıları (gerekenler aşağıda).
10h. ~~**Veri yönetişimi Faz 6**~~ Bilgi/onay beklemeyen kısmı tamamlandı (2026-11-16, K-033, K-034); rol ve yetki matrisi
     (K-035). Kalan: ISO/IEC 42001 eşlemesi, yapay zekâ önerileri, GraphQL/olay kuyruğu (aşağıdaki beklenenler).
10j. **Şirket içi kurulum (Gökhan Bey, 2026-12-08: geliştirme şirket sunucularına çekilecek, çalışma oradan sürecek):**
     `docs/DAGITIM.md` bölüm 1–9 adım adımdır (K-063). Sırası: gereksinimler ve dış erişim, kaynağı `git clone` ile
     `/opt/tedarik/releases/<ad>` altına alma, erişim biçimi (`settings.env`: kurum sertifikası, Let's Encrypt veya
     kurumsal ters vekil), `sudo sh deploy/deploy.sh`, ilk giriş, kurulum sonrası parametreler. Teknik ekip için kısa
     yol depo kökündeki `KURULUM.md` belgesidir (K-078). Test sunucusunun verisi `TEDARIK_LOAD_DUMP=1` ile depodaki
     dökümden gelir; demo hesapları da açılır. Üretimde demo verisi yüklenmez; demodan gerçek kullanıma geçiş KURULUM 7. Depo silinecekse bu dal
     (`claude/affectionate-dijkstra-e8jhza`) şirket içi depoya alınmalı; `main` dalında bu çalışma yok. Şirket
     sunucusunda geliştirme için: Python 3.12, `pip install --require-hashes -r requirements.txt` (PostgreSQL testleri
     için), testler `CLAUDE.md` komutlarıyla; tarayıcı testi Playwright ve Chromium ister (`scripts/browser_smoke.py`).
10i. **Kurum alan adına geçiş:** Gökhan Bey alan adını (A kaydı 204.168.247.101) bildirince kurulumu
     `domain=<yeni adres>,tedarik.204-168-247-101.sslip.io` ile çalıştır; gerekirse FortiGuard'a sınıflandırma isteği.
10c. **KS GRC veri aktarımı:** KS GRC Excel dışa aktarımını (standart, madde, süreç, hedef, kontrol, eşleme, denetim) içe aktarım hattına ekle; kanıt dosyaları için KS GRC yedeğinden SHA-256 doğrulamalı aktarım.
11. ~~**Yol haritası Faz 1–4** (`docs/YOL_HARITASI.md`).~~ Büyük ölçüde tamamlandı (2026-11-15, K-023 – K-027); kalanlar yol haritası belgesinde. Ayrıca konteyner imajı taraması (trivy).
11a. **GRC geri bildirimi (2026-12-07'de başlandı, sırayla; her adımdan sonra 30 dakika dönüş beklenir):**
     ~~1. Kontrol görevleri~~ (K-038) · ~~2. Süreç kategorileri (ISO/IEC 20000 süreç kataloğuyla paralel, düzenlenebilir) ve
     süreçler arası girdi/çıktı bağları ile diyagram~~ (K-039) · ~~3. Doküman klasörleri, tür/süreç bazlı kodlama, gözden geçiren adımı, arşiv,
     doküman hiyerarşisi~~ (K-040) · ~~4. Veri yönetişimi: kalite kuralı ↔ terim, düzenlenebilir kritiklik/sınıflandırma tanımları (politikaya
     bağlı), KPI'lar (sözlük bağlanma oranı, CMDB'ye göre katalog kapsaması, eğilim), kayıt (satır) düzeyinde terim bağı~~ (K-041) ·
     ~~5. Politika istisnası tasarımının netleştirilmesi; Yönetim altında platform erişim gözden geçirmesi~~ (K-042) · ~~6. Görünürlük: ilişki
     türü rehberi, izlenebilirlik görünümü, "veri kümesi" terimi ve rol açıklamaları~~ (K-043) · ~~7. Firma modeli (çoklu ilişki türü)~~ (K-044).
     ~~Süreç analiz dokümanı~~ (2026-12-07, `docs/analiz/`, aşağıda).
     Sırada (Gökhan Bey'den dönüş gelmezse): `docs/analiz/11-acik-noktalar.md` 11.2'deki öncelik grupları sırayla
     giderilir: ~~Ö1 (yetki ve veri görünürlüğü)~~ (K-045, K-046) → ~~Ö2 (görev ayrılığı ve onay)~~ (K-047) → ~~Ö3 (kayıt bütünlüğü ve göstergeler)~~ (K-048) → ~~Ö4 (işletim ve süreklilik)~~ (K-049) → ~~Ö5 (kişi alanlarının kullanıcıya bağlanması)~~ (K-050). Öncelik
     grupları tamamlandı. Sonra 11.2 dışındaki açık noktalar bölüm sırasıyla (önce [Risk] türündekiler):
     ~~Ö6 (Bölüm 01–02 riskleri)~~ (K-051) → ~~Ö7 (Bölüm 03 riskleri)~~ (K-052) → ~~Ö8 (Bölüm 04 riskleri)~~ (K-053) →
     ~~Ö9 (Bölüm 05 riskleri)~~ (K-054) → ~~Ö10 (Bölüm 06 riskleri)~~ (K-055) → ~~Ö11 (Bölüm 07 riskleri)~~ (K-056) →
     ~~Ö12 (Bölüm 08 riskleri)~~ (K-057) → ~~Ö13 (Bölüm 09 riskleri)~~ (K-058).
     → ~~Ö14 (Bölüm 10 riskleri)~~ (K-059). Bölüm 01–10'da açık [Risk] kalmadı.
     [Çelişki] maddeleri (69 kalem; kılavuz, karar metni veya ekranın kodla farklı söylediği yerler):
     ~~Ö15 (Bölüm 01–05, 33 kalem)~~ (K-060) → ~~Ö16 (Bölüm 06–10, 36 kalem)~~ (K-061). Açık [Çelişki] kalmadı.
     [Eksik] maddeleri: ~~Ö17 (Bölüm 01)~~ (K-062) → ~~Ö18–Ö26 (Bölüm 02–10, 199 kalem + 2 kısmen)~~ (K-064 – K-072).
     [Karar bekliyor] maddeleri: ~~Ö27 (TOTP)~~ (K-073) → ~~Ö28 (risk taksonomisi, müşteri riski gizliliği, birim
     hiyerarşisi)~~ (K-075) → ~~Ö29 (SLA eşikleri, kabul süresi, KRİ düzeltmesi vb.)~~ (K-074) → ~~Ö30 (kurum
     kararları)~~ (K-076) → ~~kalan üç madde ve yerel MFA kararı~~ (K-077). Bölüm 01–10'da 450 açık noktadan 449'u
     giderildi; KVY-AN-43 lisanslı ISO/IEC 42001 metnini bekler. Depodan eksiksiz kurulum ve `KURULUM.md` (K-078).
     Sıradaki karar numarası K-079.
     Şirket sunucusunda devam: kurulumdan sonra Yönetim → Politika Parametreleri'nde varsayılanlar kurumla gözden
     geçirilir (yukarıdaki Ö18–Ö30 "yeni varsayılanların getirdiği engeller"), ardından gerçek kullanıcı geri
     bildirimi. Kod esastır; kılavuz veya karar metni düzeltilir. Her değişiklik test, kılavuz, analiz notu, Bölüm 11'in
     yeniden üretilmesi (`python scripts/analiz_acik_noktalar.py`) ve dağıtımla kapanır.
     Gökhan Bey (2026-12-07): test sunucusuna dağıtım onaylandı; demo verisi bol olsun. 7. adımdan sonra kılavuz değil analiz
     niteliğinde bir doküman istendi (her süreç için süreç akışı, kabuller, varsayımlar ve analizde olması gereken bölümler).
12. **Kaynak bulma.** Süreç tasarımı onaylanınca `workflow,sourcing` modüllerini aç, ekranlarını yap.

## Gökhan Bey'den beklenenler

- Yeni varsayılan parametrelerin kurumla gözden geçirilmesi (özellikle denetim, DÖF, BİA ve KVKK süreçlerindeki
  engeller). Kurum kararları PRF-AN-28, BCM-AN-26 ve yerel MFA 2026-12-09'da verildi (K-077).
- Veri yönetişimi Faz 1'in gerçek kaynakla denenmesi: SAP (HANA kataloğu veya ABAP sözlüğü sorgusu), ServiceNow sys_dictionary,
  Dynamics EntityDefinitions ve Power BI `INFO.VIEW.COLUMNS()` çıktıları (yalnızca meta veri, veri içeriği yok).
- Faz 4 için: SQL ayrıştırıcı bağımlılığı (sqlglot, saf Python) onayı — dbt modelleri ve görünümlerden kolon düzeyi soy kütüğü;
  Power BI Scanner API izni (rapor ← anlamsal model ← kaynak).
- Faz 3 gerçek bağlantılar için: salt okunur SAP HANA kullanıcısı ve toplayıcı makinesine hdbcli kurulumu (toplayıcı hazır;
  `sql` bağlayıcısı ve `hana_catalog`/`sap_ddic` hazır sorguları); Power BI yönetici API izni ve hizmet sorumlusu; Dataverse'te
  salt okunur uygulama kullanıcısı (Entra uygulama kaydı); ServiceNow salt okunur hizmet hesabı. Toplayıcının çalışacağı sunucu
  (kaynaklara erişen, platforma HTTPS ile çıkabilen bir Linux veya Windows makine).
- `anthropic` paketinin bağımlılığa eklenmesi onayı (yapay zekâ önerileri için) ve Claude API anahtarı.
- SMTP sunucusu ve gönderici hesabı, Teams bildirim kanalı (Workflows web kancası).
- Lisanslı standart metinleri (ISO 27001/27017/27701/20000-1/9001/14001/22301/45001/50001/10002, TS EN 50600, PCI DSS,
  CIS) ve varsa resmî çapraz eşleme tabloları; içe aktarım şablonu uygulamada.
- Uygulamanın adı (şimdilik "GRC Platformu"; `TEDARIK_APP_NAME` ile değişir).
- ServiceNow örnek adresi ve salt okunur hizmet hesabı **veya** ServiceNow MCP sunucusunun adresi, kimlik doğrulama türü (bearer / OAuth istemci kimlik bilgisi) ve CMDB okuyan aracın adı; CMDB'deki destek bitişi, yama ve açılış alanlarının adları.
- Entra ID için kiracı ve uygulama kaydı (istemci kimliği), MFA'lı Koşullu Erişim ilkesinin bağlamı (c1–c99) ve istemci sırrının sunucuya güvenli aktarımı (`docs/KIMLIK.md`, `docs/DAGITIM.md`).

- SAP, Dynamics ve dış kaynak yönetim sisteminden örnek dışa aktarım (sütun başlıkları yeterli).
- Tedarikçi tipleri ve iş birimleri listesi.
- Yeni rollerin (`KS.TDR.*`) KS GRC'nin Entra uygulama kaydına mı, ayrı bir kayda mı ekleneceği.
- `tedarik` ve `control` repolarının görünürlüğü (şu an ikisi de herkese açık).
- Kalıcı kurumsal adres (alan adı) ve test sunucusunun internete açık kalıp kalmayacağı. **Acil:** şirket ağı (FortiGuard)
  sslip.io adresini "Unrated" olarak engelliyor; kurum alan adı altında bir alt adres (A kaydı 204.168.247.101) veya BT'den izin.
- ISO/IEC 42001 lisanslı metni (yapay zekâ yönetim sistemi eşlemesi için).
- Üretim PostgreSQL'inin nerede çalışacağı (şimdilik aynı sunucuda yalıtılmış konteyner): kurumun yönetilen PostgreSQL hizmeti mi, aynı sunucuda konteyner mi; sürüm (öneri 16 veya üzeri) ve yedekleme sorumlusu.
