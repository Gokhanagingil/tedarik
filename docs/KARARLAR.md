# Mimari Kararlar

Her karar: bağlam, karar, sonuç. Yeni karar sona eklenir; eskisi değişirse "Yerini aldı: K-0xx" notu düşülür.

## K-001 KS GRC ile aynı teknoloji yığını
**Bağlam.** İlk öneri NestJS, React ve PostgreSQL idi. KS GRC ise Python 3.12, standart kütüphane HTTP sunucusu, SQLite ve derlemesiz istemciyle çalışıyor. İki uygulamanın birleşebilmesi isteniyor.
**Karar.** Tedarik portalı KS GRC ile aynı yığını kullanır. Yeni bağımlılık ancak yeni bir kararla eklenir.
**Sonuç.** Birleşme mekanik bir iş olur, tedarik zinciri riski düşük kalır. Bedeli: çatıların hazır sunduğu parçalar (yönlendirme, doğrulama) küçük ortak modüller olarak elde yazıldı.
*Veritabanı ve bağımlılık kısmının yerini aldı: K-011 (PostgreSQL).*

## K-002 Tedarikçi ve Angajman ayrımı
**Bağlam.** Aynı tedarikçiden farklı birimler farklı şeyler alıyor; bir kısmı şirkete, bir kısmı müşteriye sunuluyor.
**Karar.** Tedarikçi tekil tüzel kişidir (VKN ile). Birim, ürün/hizmet, faydalanan (şirket veya müşteri) ve hesap veren kişi Angajman kaydındadır. SLA, risk, anket ve sorumluluk angajmana bağlanır, tedarikçi kartında özetlenir.
**Sonuç.** "Hangi birim neyi kimden alıyor" ve "müşteriye sunulan hizmetler" tek sorguyla raporlanır.

## K-003 `tdr_` tablo öneki ve `/api/tdr` ad alanı
**Bağlam.** KS GRC'nin tabloları ve uç noktaları öneksiz; tam birleşmede ad çakışması olur.
**Karar.** Tüm tablolar `tdr_` ile başlar, tüm uç noktalar `/api/tdr` altındadır. Risk kaynağının adı `supplier_risks`'tir.
**Sonuç.** İki veritabanı tek dosyada, iki API tek sunucuda çakışmadan durabilir.

## K-004 Bildirimsel kaynak kaydı ve modüller
**Bağlam.** Portal büyüyecek; KS GRC'de tek `Handler` içinde uzayan koşul zincirleri bakım yükü oluşturuyor.
**Karar.** Her tablo bir `Resource` tanımıdır; liste, okuma, ekleme, güncelleme, doğrulama, yetki ve denetim izi bu tanımdan üretilir. Özel davranış modülün `register` işlevinde ve `before_save` kancasında yaşar. Modüller ortam değişkeniyle açılıp kapanır.
**Sonuç.** Yeni alan bir satır, yeni modül bir dosyadır.

## K-005 Risk modeli KS GRC ile aynı, kayıtlar ayrı
**Bağlam.** KS GRC kurumsal risk kaydını ve risk kataloğunu (içinde tedarikçi şablonu) tutuyor.
**Karar.** Tedarikçi riskleri aynı ölçek, aynı katkı hesabı ve aynı karar kurallarıyla portalda tutulur; `control_risk_ref` alanı KS GRC kaydına bağlar.
**Sonuç.** Bugün iki sistem bağımsız çalışır; birleşmede referans alanı yabancı anahtara döner. İki yerde aynı riskin çift kaydı disiplinle önlenmelidir (kurumsal etkisi olan risk KS GRC'de açılır, portalda referans verilir).

## K-006 Süreçler veri olarak tanımlanır
**Bağlam.** Bugün süreç değişmeyecek, yakında tasarlanmak isteniyor (ihtiyaç girişi, mevcut tedarikçiden seçim, en az üç teklif).
**Karar.** Durumlar ve geçişler `workflow_definitions` içinde sürüm numaralı JSON olarak durur. Kurallar adlı koruma işlevleridir, parametreleri `policies` tablosundan gelir. Kaynak bulma modülü bu motorun ilk kullanıcısıdır ve varsayılan olarak kapalıdır.
**Sonuç.** "En az 3 teklif" kuralı kod değişmeden 2 veya 5 yapılabilir; yeni süreç yeni tanımdır. Çalışan süreç, başladığı tanım sürümüyle devam eder.

## K-007 Tek içe aktarma hattı
**Bağlam.** Veri SAP, CRM ve dış kaynak yönetim sisteminden Excel ile gelecek; ileride entegrasyon olacak.
**Karar.** Tüm kaynaklar aynı hattan geçer: kanonik alanlara eşleme, kimlik → VKN → ad sırasıyla eşleştirme, deneme çalıştırması, satır bazında sonuç kaydı. Ad benzerliği otomatik birleştirmez. Kaynak veri yalnızca boş alanları doldurur.
**Sonuç.** Tekrar aktarım çoğaltma üretmez; portalda düzeltilen veri ezilmez. Kaynak sistemde değişen bir değerin portala yansıması için ileride "kaynak öncelikli alanlar" ayarı gerekebilir.

## K-008 Entegrasyon: MCP uygulaması REST API'ye yazar
**Bağlam.** KS GRC kaynak sistemlere doğrudan bağlanmıyor; mevcut MCP uygulaması sorgulayıp REST API'ye yazıyor.
**Karar.** Aynı model. Portal dış sisteme bağlantı açmaz; en az yetkili anahtarla yazılabilen dar bir API sunar.
**Sonuç.** Portalın saldırı yüzeyi küçük kalır, kimlik bilgileri portalda tutulmaz.

## K-009 Silme yok, denetim izi zorunlu
**Karar.** Hiçbir uç nokta kayıt silmez; kayıtlar durum alanıyla kapatılır. Her yazma işlemi `audit_log` tablosuna düşer. Risk değerlendirmeleri ve iş akışı geçmişi değiştirilemez.
**Sonuç.** Denetim kanıtı korunur. Kişisel veri (ilgili kişi kayıtları) için silme veya anonimleştirme ihtiyacı KVKK kapsamında ayrıca ele alınmalıdır.

## K-010 Derlemesiz istemci, dış kaynak yok
**Karar.** Arayüz KS GRC gibi derleme adımı olmadan sunulur. İçerik güvenlik politikası dış betik ve stile izin vermez; grafikler satır içi SVG ile çizilir.
**Sonuç.** Kurulum basit, tedarik zinciri riski düşük. Görsel dil KS GRC'nin `ui_v2.py` ve `ksgrc.js` dosyaları incelendikten sonra kurulacak.

## K-011 PostgreSQL birinci sınıf veritabanı
**Bağlam.** K-001 SQLite'ı KS GRC ile aynı olsun diye seçti; PostgreSQL "sonra geçilebilir" notuyla bırakıldı. Gökhan Bey (2026-11-13) portalın tüm iş birimlerine açılacağını, temelin şimdiden sağlam atılmasını istedi. SQLite tek yazıcıyla çalışır, ağ üzerinden erişilmez, çevrimiçi yedek ve satır kilidi sunmaz; sonradan geçiş, SQL'i ve veri tiplerini SQLite'a göre yazılmış bir kod tabanını yeniden elden geçirmek demektir.
**Karar.** Üretim hedefi PostgreSQL'dir. Veritabanı katmanı iki motoru da destekler: PostgreSQL üretim ve kurumsal profil, SQLite yerel geliştirme, hızlı test ve KS GRC ile tek dosyada birleşme yolu. Uygulama kodu motor bağımsız SQL yazar; motor farkları (`?` parametresi, kimlik sütunu, eklenen kaydın kimliği, tarih işlevleri, kilit, tetikleyici) yalnızca veritabanı katmanındadır. Test takımı her iki motorda çalışır. Sürücü: `psycopg` 3 ve `psycopg-pool`; KS GRC'deki gibi sürüm ve hash ile sabitlenir.
**Sonuç.** K-001'in "yeni bağımlılık yok" kuralının bu kapsamda yerini alır; diğer kısımları geçerlidir. Bedeli: ikinci motorun bakımı ve testi. KS GRC SQLite'ta kaldıkça tam birleşme, tedarik tablolarının KS GRC veritabanına taşınmasıyla değil KS GRC'nin de bu katmana geçmesiyle yapılır; ara aşamada iki uygulama ayrı veritabanında çalışır.

## K-012 Entra uygulama rolleri ve `entra_auth.py` yaması
**Bağlam.** KS GRC `entra_auth.verify` yalnızca `KS.GRC.Admin` ve `KS.GRC.Auditor` rollerini kabul eder; başka rolü olan tokenı reddeder. Tedarikin beş rolü vardır ve KS GRC denetçisi kayıt yazarken tedarik denetçisi salt okur.
**Karar.** Tedarik rol değerleri: `KS.TDR.Admin`, `KS.TDR.SupplierManager`, `KS.TDR.UnitUser`, `KS.TDR.Auditor`, `KS.TDR.Viewer`. `KS.GRC.*` rolleri tedarikte yetki vermez. `entra_auth.py` kopyası tek bir işaretli yamayla alınır: kabul edilen roller modül değişkenidir, `verify` öncelik sırasındaki ilk rolü döndürür. Yama `tedarik/vendor/PATCHES.md` içinde satır satır belgelenir ve KS GRC'ye öneri olarak verilir (UYUM_SOZLESMESI, "KS GRC'ye öneriler" 1).
**Sonuç.** "Kopya dosya değiştirilmez" kuralının tek istisnasıdır. KS GRC öneriyi alırsa yama kalkar. Rollerin aynı Entra uygulama kaydına mı ayrı kayda mı ekleneceği Gökhan Bey'in kararını bekler; kod iki durumda da çalışır.

## K-013 Kimlik tabloları KS GRC ile ortak
**Bağlam.** `identity.py` öneksiz `users`, `auth_sessions`, `entra_subjects` tablolarını kullanır. Tedarikte her tablo `tdr_` önekli olmalıydı (K-003).
**Karar.** Bu üç tablo KS GRC şemasıyla aynı adla ve aynı yapıyla açılır; tam birleşmede ortak kullanıcı tablosu olurlar. Tedarik rolleri ve birim kapsamı ayrı `tdr_user_roles` tablosundadır; KS GRC'nin `roles` ve `user_roles` tablolarına yazılmaz.
**Sonuç.** K-003'ün tek istisnasıdır. Ortak kullanıcı tablosu, iki uygulamanın aynı kişiyi aynı kimlikle görmesini sağlar.

## K-014 Test sunucusunda TLS: sslip.io adı ve Caddy (TLS-ALPN-01)
**Bağlam.** Gökhan Bey test sunucusunda (204.168.247.101) HTTPS istedi ve adı seçmeyi bize bıraktı. Sunucunun 80. portu ilgisiz bir uygulamanın nginx'ine ait; ona dokunulmamalı. Kurum DNS'i yok.
**Karar.** Ad `tedarik.204-168-247-101.sslip.io` (sslip.io adındaki IP'ye kendiliğinden çözümlenir). Yalnızca bu projeye ait Caddy konteyneri 443'ü açar, sertifikayı Let's Encrypt'ten TLS-ALPN-01 ile alır ve yeniler; HTTP doğrulaması ve 80→443 yönlendirmesi kapalıdır. Uygulama `TEDARIK_COOKIE_SECURE=1` ile çalışır (Secure çerez, HSTS, köken `https://`). Caddy erişim günlüğü yazmaz.
**Sonuç.** Kalıcı kurumsal adrese geçişte yalnızca `TEDARIK_DOMAIN` değişir (kurum DNS'i ve gerekirse kurum sertifikası). sslip.io üçüncü taraf bir DNS hizmetidir; üretimde kullanılmamalıdır. Test sunucusu internete açıktır; giriş, hız sınırı ve oturum kuralları KS GRC ile aynıdır, demo verisi sentetiktir.

## K-015 KS GRC iş modeli bu altyapıya taşındı; tek risk kaydı
**Bağlam.** Gökhan Bey (2026-11-15) control (KS GRC) reposundaki işlerin bu altyapıya taşınmasını istedi. KS GRC tek dosyalı SQLite uygulamasıdır; tedarik altyapısı PostgreSQL/SQLite, bildirimsel kaynak modeli, rol ve birim kapsamı, değiştirilemez kayıt tetikleyicileri ve tekrar koruması sunar. K-011'in öngördüğü birleşme yolu "KS GRC'nin bu katmana geçmesi"dir.
**Karar.**
1. `grc` modülü KS GRC kavramlarını aynı anlam ve kurallarla `Resource` olarak tanımlar: standart, madde (uygulanabilirlik bildirimi alanlarıyla), süreç, kontrol hedefi, doküman, kontrol ve eşlemeleri, denetim (kapsam, sürüm koruması, tamamlanınca plan dondurma), kanıt ve değiştirilemez dosya sürümleri, değiştirilemez kontrol çalışmaları (dondurulmuş tanım, kaynak bilgisi, kanıt sürümü), bulgu, düzeltici faaliyet ve uyum göstergesi. Kurallar `control@7720f4b` `execution_service.py`, `grc_plus.py`, `risk_management.py` ile aynıdır; farklar aşağıdadır.
2. **Tek risk kaydı.** Kurumsal ve tedarikçi riskleri ayrı kayıtlarda tutulmaz (ISO 31000: tek risk kaydı). `supplier_risks` tablosunda tedarikçi bağı isteğe bağlı olur (göç 1); tedarikçisiz risk "etkilenen varlık / hizmet" ister. Ad, MCP sözleşmesi bozulmasın diye korunur; arayüz etiketi "Risk Kaydı". KS GRC risk kataloğu `risk_catalog` olarak risks modülündedir.
3. **Rol eşlemesi.** Çerçeve ve kontrol kütüphanesini Yönetici; denetim, test sonucu ve bulguyu Yönetici ve Denetçi; kanıt ve düzeltici faaliyeti bunlara ek olarak Tedarikçi Yöneticisi ve (kendi birimi için) Birim Kullanıcısı yazar. Bunun için `Resource.write_roles` eklendi. Tedarikte Denetçi tedarikçi verisini salt okur; GRC kayıtlarında KS GRC'deki gibi yazar.
4. **Bilinçli farklar (iyileştirme).** (a) Kanıt dosyaları diskte değil veritabanındadır: yedekle birlikte taşınır, işlem bütünlüğü korunur, her indirmede SHA-256 yeniden doğrulanır; en büyük dosya 12 MB. (b) Düzeltici faaliyet "doğrulama" aşamasından geçer ve etkinliğini faaliyet sahibinden farklı bir Yönetici/Denetçi doğrular; açık faaliyeti olan bulgu kapanmaz; bulgu riskinin kabulü yalnızca Yöneticidedir. (c) İç otomatik kontroller: kontrolün `automation` alanı portal verisi üzerindeki tanımlı bir kuralı seçer (tedarikçi sahibi, kritik değerlendirme, risk gözden geçirme, sözleşme sorumlusu, ardışık SLA ihlali, anket kapsamı); sonuç "system" kaynağıyla, sorgu özeti (SHA-256) kanıtıyla kaydedilir. Aynı kontrolde açık otomatik bulgu varsa yenisi açılmaz, tekrar sayısı artar. (d) Uyum göstergesi KS GRC anlamını korur; "madde kapsaması" uygulanabilir olmayan maddeleri saymaz.
5. KS GRC'nin sentetik referans ve senaryo verisi (`seed/catalog.json`, `seed/operational_scenarios.json`) `tedarik/vendor/ks_grc/` altına değiştirilmeden kopyalandı; yalnızca demo yükleyici okur.
**Sonuç.** KS GRC kullanıcılarının iş akışı bu altyapıda çalışır; veri taşıma için KS GRC Excel dışa aktarımının içe aktarımı ayrı adımdır (henüz yapılmadı). KS GRC'nin `/api/executions` sözleşmesi `/api/tdr/executions` altında aynı alanlarla vardır. Bedeli: tedarik kod tabanı büyüdü; GRC modülü `TEDARIK_MODULES` ile kapatılabilir.

## K-016 KS GRC kullanılmayacak; bu uygulama GRC platformudur
**Bağlam.** Gökhan Bey (2026-11-15) KS GRC uygulamasını kullanmayacağını bildirdi ve bu uygulamanın kullanıcı dostu, iş ve teknik mimarisi sağlam bir GRC uygulamasına dönüşmesini istedi. Uygulamanın adı daha sonra belirlenecek.
**Karar.** Bu uygulama kurumun tek GRC platformudur: tedarikçi yönetimi, kurumsal risk yönetimi (ISO 31000), uyum ve denetim, iş sürekliliği (ISO 22301), doküman yönetimi (ISO 9001 7.5) ve CMDB bağlantısı aynı altyapıda. `docs/UYUM_SOZLESMESI.md` artık bağlayıcı değildir; tarihsel kayıt olarak durur. KS GRC'den alınmış kopya kodlar (`tedarik/vendor/`) çalıştıkları için korunur, yamalar belgeli kalır; bundan sonra yeni KS GRC sürümleriyle eşitleme yapılmaz. Tablo öneki (`tdr_`), `/api/tdr` ad alanı ve ortam değişkeni adları geriye uyum için değişmez. Arayüzdeki ad tek yerden gelir (`TEDARIK_APP_NAME`, varsayılan "GRC Platformu").
**Sonuç.** KS GRC uyumu gerekçesiyle konmuş kısıtlar (ör. Denetçi rolünün tedarikçi verisinde salt okur olması) yeniden değerlendirilebilir; değiştirilirse ayrı karar yazılır.

## K-017 Kayıt kodları sunucuda üretilir
**Bağlam.** Gökhan Bey tüm kayıt kodlarının otomatik üretilmesini ve insan müdahalesine kapalı olmasını istedi.
**Karar.** Kodu olan her iş kaydı (`Resource(code_prefix=...)`) kodunu sunucuda alır: ana veri `ÖNEK-0001`, dönemsel kayıt (denetim, bulgu, DÖF, kanıt, tatbikat, BİA) `ÖNEK-YIL-0001`. Sayaç `tdr_sequences` tablosunda, kilit altında ve geri dönmeden artar; ilk kullanımda var olan en büyük numaradan devam eder. API'de `code` gönderilirse istek reddedilir (400); arayüzde kod alanı düzenlenemez. İçe aktarımda kod yalnızca var olan kaydı bulmak için okunur, yeni kayda yazılmaz; ilişkiler kodla veya adla verilebilir.
İstisna, kaydın kendisine ait olmayan dış tanımlayıcılardır: standart referansı (ör. "ISO/IEC 27001"), madde numarası (ör. "A.5.19") ve sistem parametresi anahtarı (`policies`). Bunlar "kod" değil, kaynağından gelen tanımlayıcıdır; etiketleri buna göre değiştirildi.
**Sonuç.** Mevcut kayıtların kodu değişmez (kod bir kez verilir). Başlangıç verisi adla tekilleştirilir.

## K-018 Kurumsal risk yönetimi (ISO 31000) ve şirket ayrımı
**Bağlam.** Risk kaydı tedarikçi düzeyinde kalmıştı. İstenen: kurumsal risk yönetimi, ISO 31000 uyumu, CI kaynaklı riskler ve her riskte şirket seçimi (kendi şirketimiz / müşterimiz).
**Karar.** `companies` (Şirketler: kendi şirketlerimiz ve müşteriler) çekirdek ana veridir; her risk bir şirkete bağlıdır (mevcut riskler göçle varsayılan "kendi şirketimiz" kaydına bağlanır). Risk kaydı ISO 31000 sürecini izler: bağlam (şirket, birim, süreç, kategori), risk kriterleri (olasılık ve etki ölçekleri, risk seviyeleri; `risk_criteria`), risk iştahı (kategori bazında, onaylı beyan; `risk_appetites`), tanımlama (neden–olay–etki, risk türü tehdit/fırsat, kaynak), analiz ve değerlendirme (içsel, kontrol katkısı, artık; seviye ve iştah karşılaştırması; hedef risk), işleme (ISO 31000 seçenekleri, faaliyetler, bağlı kontroller), izleme ve gözden geçirme (gözden geçirme tarihi, değerlendirme dönemleri `risk_cycles`, anahtar risk göstergeleri `kris`), kayıt ve raporlama (değiştirilemez değerlendirme ve kararlar, ısı haritası). Risk ile süreç, kontrol hedefi, CI, BİA ve bulgu ilişkilidir.
**Sonuç.** Tedarikçi riski, tedarikçi bağı olan kurumsal risktir; ayrı kayıt yoktur (K-015 korunur).

## K-019 CMDB: ServiceNow'dan çekme altyapısı ve CI risk kuralları
**Bağlam.** K-008'e göre portal kaynak sistemlere bağlanmıyor, MCP uygulaması yazıyordu. Gökhan Bey BİA ve risklerde CMDB'deki uygulama ve CI'ların referans alınmasını ve ServiceNow CMDB'den veri çekebilen bir altyapı istedi.
**Karar.** `cmdb` modülü CI ve ilişkileri tutar. İki besleme yolu: (1) **çekme**: ServiceNow Table API (`/api/now/table/...`) üzerinden salt okur, sayfalı, `sys_updated_on` ile artımlı senkron; kimlik bilgileri dosyadan (`TEDARIK_SN_*`), alan eşlemesi politika parametresinde (kurumun özel `u_` alanları için düzenlenebilir); (2) **itme**: MCP uygulaması `POST /api/tdr/cmdb/cis/bulk` ile yazar (K-008 yolu korunur). Portal hiçbir zaman ServiceNow'a yazmaz. Her senkron değiştirilemez bir çalıştırma kaydı bırakır. CI risk kuralları (işletim sistemi ve uygulama destek bitişi, kritik yama gecikmesi, uzun süre yeniden başlatılmama; eşikler politikada) CI düzeyinde maruziyet kaydı açar ve şirket bazında birer kurumsal riskte toplar; etkilenen CI'lar riske bağlanır.
**Sonuç.** K-008'in "portal kaynak sisteme bağlanmaz" kısmının CMDB için istisnasıdır. Gerçek ServiceNow örneğine bağlantı, kurum adresi ve hesabı verildiğinde açılır; testler sahte bir ServiceNow sunucusuyla çalışır.

## K-020 İş sürekliliği (ISO 22301) ve doküman yönetimi (ISO 9001 7.5)
**Karar.** `continuity` modülü: BİA (süreç bazında, zaman aralığına göre etki matrisi, MTPD türetimi, RTO ≤ MTPD, RPO, asgari hizmet seviyesi; CMDB uygulamaları ve tedarikçi bağımlılıkları; onay ve yıllık gözden geçirme), iş sürekliliği planları (tür, kapsam, aktivasyon ölçütü, adımlar, kurtarılacak uygulamalar, onay), tatbikatlar (tür, senaryo, hedef ve gerçekleşen kurtarma süresi, sonuç, alınan dersler, bulgular → DÖF). `documents` modülü: belge tipi, süreç, sahip, onaylayan; revizyonlar değiştirilemez; hazırlayan ile onaylayan farklı olmak zorunda (dört göz); yayımlanan revizyon geçerli olur, öncekiler geçersiz; gözden geçirme periyodu; dosya SHA-256 ile saklanır. Karmaşıklık bilinçli olarak sınırlı tutuldu (okundu onayı, dağıtım listesi yok).

## K-021 ServiceNow MCP sunucusuna bağlanma (MCP istemcisi)
**Bağlam.** Gökhan Bey, platformun ServiceNow MCP'sine bağlanabileceğinden emin olunmasını istedi. K-019'da ServiceNow'a yalnızca Table API ile bağlanılıyor, MCP yalnızca portala yazıyordu (itme).
**Karar.** Portal standart bir MCP istemcisi içerir (`tedarik/mcp_client.py`): Streamable HTTP taşıma, JSON-RPC 2.0 (`initialize`, `notifications/initialized`, `tools/list`, `tools/call`), `application/json` ve `text/event-stream` (SSE) yanıtları, `Mcp-Session-Id` oturumu ve `MCP-Protocol-Version` başlığı; kimlik sabit bearer belirteci (dosyadan) veya OAuth 2.0 istemci kimlik bilgisi akışı. CMDB senkronu iki kanaldan çalışır: Table API (`TEDARIK_SN_INSTANCE`) veya MCP sunucusu (`TEDARIK_SN_MCP_URL`); eşleme, artımlı senkron, eski kayıt işaretleme ve CI risk kuralları aynıdır. Hangi MCP aracının çağrılacağı (ad, argüman şablonu, kayıt yolu, sayfa boyutu) `cmdb.mcp` politikasındadır, çünkü ServiceNow MCP sunucularında araç adları kuruma göre değişir. "MCP bağlantısını sına" (Yönetici) oturum açar, araçları ve parametrelerini listeler, yapılandırılan araçla tek kayıt okur; veri yazmaz. Adres yalnızca ayardan gelir ve HTTPS'tir; yönlendirme izlenmez; portal MCP üzerinden de ServiceNow'a yazmaz.
**Sonuç.** MCP uygulamasının portala itmesi (K-008, `POST /api/tdr/cmdb/cis/bulk`) aynen geçerlidir; iki yön birlikte kullanılabilir. Gerçek sunucuya bağlantı, kurum adresi ve kimlik bilgisi verildiğinde sınanır; testler sahte bir MCP sunucusuyla çalışır.

## K-022 Kısıtlı kanıt yalnızca bilmesi gerekene açık; denetim arşivi
**Bağlam.** Güvenlik incelemesinde "kısıtlı" gizlilikteki kanıtların (ör. sızma testi raporu) her okuyucuya açık olduğu ve indirilebildiği görüldü. Ayrıca geçmiş denetimlerde hangi kanıtların sunulduğunun madde veya konuyla bulunması istendi.
**Karar.** Gizliliği `restricted` olan kanıtın başlığı, ayrıntısı ve dosyası yalnızca Yönetici, Denetçi ve yükleyene görünür; diğerleri listede görmez, doğrudan erişimde 404 alır; kontrol sonucunda kanıtın varlığı ve SHA-256 özeti görünür, başlığı "Kısıtlı kanıt" olarak gizlenir. Denetim arşivi (`/api/tdr/assurance/search`, "Denetim Arşivi" ekranı) madde kodu veya konuyla geçmiş denetimleri, değiştirilemez test sonuçlarını, o sonuçlara dondurulmuş kanıt sürümlerini, denetim dışı izleme sonuçlarını ve kanıt kütüphanesini birlikte gösterir; denetim çalışma alanında aynı kapsamın önceki denetimleri ve kontrol başına geçmiş sonuçlar görünür.
**Sonuç.** Arşiv yalnızca okuma yapar; kanıt görünürlük kuralı tüm uç noktalarda ortaktır (`grc.evidence_filter`).

## K-023 Standart kütüphanesi, madde ilişkileri ve entegre denetim
**Bağlam.** Gökhan Bey 14 standardın (TS EN 50600, ISO 10002, 9001, 22301, 20000, 14001, 50001, 45001, 27701, 27017, 27001, PCI DSS, CIS, NIST) son sürümlerinin tam metniyle yüklenmesini, tam metnine ulaşılamayanların hiç yüklenmemesini; standart maddelerinin birbiriyle ilişkili olmasını (bir maddedeki bulgunun başka standardın hangi maddesini ihlal ettiğini görmek, denetçinin sorusunun başka standartları da karşıladığını bilmek) ve entegre denetimde aynı kanıtın tekrar tekrar istenmemesini istedi.
**Karar.** (1) Tam metniyle ve yasal olarak dağıtılabilen standartlar kütüphane paketi olarak gelir (`tedarik/data/standards`, `scripts/build_standards.py` NIST OSCAL kaynağından üretir; kaynak adresi ve SHA-256 saklanır): NIST SP 800-53 Rev. 5.2.0 (SP 800-53A değerlendirme prosedürleri ve SP 800-53B temel düzeyleriyle) ve NIST CSF 2.0. Geri çekilmiş kontroller yüklenmez. ISO ailesi, TS EN 50600 ve PCI DSS telif/lisans nedeniyle, CIS Controls kayıt gerektiren lisans nedeniyle pakete konmaz ve kısmi yüklenmez; kurum lisanslı kopyasını Excel/CSV veya paket JSON biçimiyle içe aktarır (`POST /standards/import`). Kütüphaneden kurulan standart başvuru amaçlıdır (`active=0`); kurum kapsamına aldığında uyum panosu ve sağlık kontrolünde sayılır. Kurulum her dağıtımda tekrarlanır; kurumun uygulanabilirlik kararları korunur. (2) `clause_links`: yönsüz madde ilişkisi, küme anlamıyla (NIST IR 8477): eşdeğer, alt küme, üst küme, kesişir, ilgili; kaynak resmî/çapraz eşleme/elle/onaylanmış öneri; silinmez, pasifleştirilir. Çapraz eşleme tablosu içe aktarılır; metin benzerliğine dayalı öneriler yalnızca onayla kayda geçer. (3) Bulgu etkisi hesaplanır, saklanmaz: bulgunun maddesi ve kontrolünün eşlendiği maddeler doğrudan; eşdeğer ve kapsayan maddeler (en çok 3 adım) kesin; kesişen, alt kümesi olan ve ilgili maddeler ile ortak kontrolün diğer maddeleri olası etkidir. (4) Entegre denetim test planı kapsam maddelerini kontrol başına toplar; her kontrol bir kez test edilir ve kanıtı tüm maddelere sayılır; kontrolü olmayan ilişkili maddeler tek soru grubunda toplanır ve tek adımda ortak kontrole dönüştürülür.
**Sonuç.** Madde seçen ekranlar binlerce maddeye göre yeniden yapıldı (ağaçlı, aranabilir seçici; listelerde eksik referanslar kimlikle yüklenir). Demo standartları (ISO/IEC 20000-1, CIS, ISO/IEC 27001 kısmı) yalnızca madde numarası ve kısa Türkçe başlık içerir; tam metin değildir ve lisans alanında belirtilir. Demo çapraz eşlemeleri örnektir. KVKK (6698 sayılı Kanun) ve GDPR (AB 2016/679) paketleri K-033 ile kütüphaneye eklendi; madde (1)'deki paket listesi bu ikisiyle birlikte okunur (KNT-AN-04, K-067).

## K-024 Entegrasyonlar arayüzden tanımlanır; bildirimler kuyrukla gider
**Bağlam.** Gökhan Bey MFA, Teams ve MCP gibi bağlantıların yönetim modülünde tanımlanıp entegrasyonun oradan yapılabilmesini; e-posta ve Teams için altyapının hazırlanmasını istedi.
**Karar.** Yönetim → Entegrasyonlar: e-posta (SMTP), Microsoft Teams (Workflows gelen web kancası), Entra ID + MFA, ServiceNow Table API, ServiceNow MCP ve yapay zekâ (Claude) tanımları `tdr_integrations` tablosundadır; gizli olmayan ayarlar düz, sırlar Fernet ile şifreli (`cryptography`, zaten sabitlenmiş bağımlılık) ve anahtar veritabanı dışında, kurulumun ürettiği `app_secret_key` dosyasında durur. Sır API'den geri dönmez, denetim izinde maskelenir. Kurulum dosyasıyla (ortam değişkeni) verilen bağlantı önceliklidir ve arayüzden değiştirilemez. Her bağlantı "Sına" ile uçtan uca denenir (SMTP oturumu ve deneme iletisi, Teams kartı, Entra OpenID/JWKS/istemci kimlik bilgisi, ServiceNow okuma, MCP oturumu ve araç listesi, Claude model erişimi); sınama veri yazmaz. Entra: giriş modu kurulum girdisiyle (`auth_mode`) seçilir; Entra modunda ortam dosyası yoksa ayarlar veritabanından okunur, tanım eksikse uygulama açılmaz (kapalı başarısızlık; yerel moda dönmek için `auth_mode=local`). Bildirimler: uygulama istek sırasında dışarıya bağlanmaz, olaylar `tdr_notifications` kutusuna yazılır; zamanlanmış görev 10 dakikada bir gönderir, her sabah kişiye açık işlerinin özetini (İşlerim ile aynı kaynak) ve modüllerin hatırlatmalarını oluşturur. Olay → kanal eşlemesi `notify.events` parametresindedir.
**Sonuç.** Bağlantı adresleri yalnızca HTTPS'tir (yerel adres yasak; geliştirmede `TEDARIK_SN_ALLOW_HTTP`), yönlendirme izlenmez. E-posta alıcısı kullanıcı kaydındaki adrestir.

## K-025 Yapay zekâ yardımı insan onaylıdır; SDK isteğe bağlıdır
**Karar.** Risk ifadesi kalite denetimi, kanıt–kontrol eşleme önerisi, madde eşleme önerisi ve denetim raporu taslağı önce kural tabanlı üretilir; Claude API etkinse model önerisi eklenir (resmî `anthropic` SDK, yapılandırılmış JSON çıktı, varsayılan model `claude-opus-5-5`, ret durumunda sunucu tarafı yedek model). Öneri kendiliğinden uygulanmaz; kullanıcı "Uygula" der ve normal uç nokta (yetki, kural, denetim izi) çalışır. Kişi adları, kısıtlı kanıt ve dosya içerikleri gönderilmez; her çağrı denetim izine yazılır; kurum veri işleme onayı referansı zorunludur. `anthropic` paketi CLAUDE.md gereği onaysız requirements.txt'e eklenmedi; kurulu değilse kural tabanlı öneriler çalışır ve Entegrasyonlar ekranı bunu gösterir.

## K-026 Güvence ve uyum iş akışları
**Karar.** (1) Kanıt talebi kontrol başına açılır; metni kanıtın sayılacağı tüm standart maddelerini sayar; kişi mevcut güncel kanıtı gösterebilir (yeniden yükleme yok); denetçi kabul eder veya gerekçeyle iade eder; incelenmemiş teslim varken denetim tamamlanmaz. (2) Çalışma kâğıdını hazırlayandan farklı bir denetçi gözden geçirir (IIA 2340); gözden geçirilmiş kâğıt değişmez; politika açıkken (`audit.require_workpaper_review`) gözden geçirilmemiş kâğıt denetimin tamamlanmasını engeller. (3) Yönetim yanıtı bulgu sahibi veya Tedarikçi Yöneticisi/Yönetici tarafından verilir; denetçi yanıt ister. (4) Denetim raporu değiştirilemez kayıtlardan üretilir, yazdırılır; yönetici özeti kural tabanlı veya yapay zekâ taslağından düzenlenir. (5) Yıllık plan: denetim evreni öncelik puanı = doğal risk (8–40) + bağlı en yüksek açık risk (0–30) + açık bulgu (0–15) + son denetimden geçen süre/sıklık (0–15); planı hazırlayan onaylayamaz. (6) Yükümlülük uyum durumu eşlenen kontrollerin son sonucundan ve açık bulgulardan türetilir; mevzuat değişikliği yükümlülüğü "inceleniyor"a alır. (7) Politika istisnası süreli (politika: en çok 365 gün), yüksek/kritikte telafi edici kontrol zorunlu, talep eden ve sahibi onaylayamaz, süresi dolan kendiliğinden kapanır. (8) Okundu beyanını kişi kendisi verir, verilen beyan değişmez; kampanya kapanınca sonuç dosyası kanıt olarak politikaya eşli kontrollere bağlanır. (9) SoA madde bazında uygulanabilirlik, kontroller, son sonuç, istisna, doküman ve açık bulgudan türetilir. (10) Dış denetçi hesabı süreli ve salt okunurdur; yalnızca atanmış denetimleri, bulgularını, kanıtlarını, kanıt talepleri ve çalışma kâğıtlarını ve standart kütüphanesini görür (sunucuda yol beyaz listesi + satır filtresi); süresi dolan hesap oturum açamaz, açık oturumu geçersiz olur.

## K-027 Olay, kayıp, kişisel veri ihlali, RCSA, nicel risk, erişim gözden geçirme, kriz modu, ServiceNow görev
**Karar.** (1) Kayıp olayları Basel II olay türleriyle tutulur; net kayıp sunucuda hesaplanır; ITSM büyük olayları MCP ile yazılabilir. (2) Kişisel veri ihlali: bildirim süresi tespitten itibaren 72 saattir (`privacy.notification_hours`); karar gerekçesiz verilemez ve geri alınamaz; süre aşımında gecikme gerekçesi zorunludur; karar ve önlem olmadan kapanmaz; kayıt açılınca ve süre 24 saatin altına inince/aşılınca sorumluya ve yöneticilere e-posta ve Teams bildirimi gider; açık ihlal herkesin göreceği üst bantta görünür. Kayıtları Yönetici, Tedarikçi Yöneticisi (veri koruma sorumlusu) ve Denetçi görür. (3) RCSA: kapsamdaki açık riskler ve manuel kontroller sahiplerine atanır; öz değerlendirme resmî değerlendirmeyle karşılaştırılır (6 puan ve üzeri sapma işaretlenir); etkin olmayan kontrol tek adımda "öz değerlendirme" kaynaklı bulguya dönüşür. (4) Nicel risk: FAIR yaklaşımı, üç nokta (PERT) sıklık ve olay başı kayıp, Poisson olay sayısı, 10.000 Monte Carlo benzetimi; sonuç değiştirilemez kayıttır ve aynı girdi aynı sonucu verir; portföy, en yüksek 25 riskin bağımsızlık varsayımıyla birleşik benzetimidir. (5) Erişim gözden geçirme: liste dosyadan veya portal kullanıcılarından yüklenir; kişi kendi erişimine karar veremez; kaldırma/değişiklik gerekçe ister; tüm kararlar verilince sonuç dosyası kanıt olarak kontrole bağlanır; uygulama ayrı işaretlenir. (6) Kriz modu: onaylı planların adımları görevleşir, günlük değiştirilemez, etkin kriz üst bantta görünür; kapanışta olay sonrası rapor zorunludur ve kriz "gerçek olay" türünde tatbikat kaydına dönüşür. (7) ServiceNow görev eşlemesi K-019'un "portal ServiceNow'a yazmaz" ilkesine tek istisnadır: yalnızca `servicenow.tasks.enabled` açıkken, yalnızca görev tablosuna ve yalnızca kullanıcının açık isteğiyle DÖF görev olarak açılır; yazma isteği tekrar denenmez (çift kayıt olmasın); durum gece senkronunda ve istekle okunur, DÖF durumunu değiştirmez.

## K-028 Veri yönetişimi modülü (Faz 1: veri sözlüğü ve katalog) ve uygulama içi yol haritası
**Bağlam.** Kurum bir teknoloji şirketi; en çok kullanılan sistemler SAP HANA (S/4HANA), ServiceNow, Dynamics 365 CRM ve Power BI. İstek: farklı platformlardan meta veriyi alan veya entegrasyon yokken dosyayla içeri alan, veri sözlüğü oluşturan ve "hangi veri ne anlama geliyor, nerede kullanılıyor" sorularını yanıtlayan bir modül; veri sözlüğünden başlanması ve fazların uygulamada görünmesi.
**Karar.** (1) `datagov` modülü (varsayılan açık, CMDB'ye bağlı): veri alanı → veri kaynağı → tablo/görünüm/varlık → kolon kataloğu ve iş sözlüğü. (2) **Ham veri platforma gelmez**: içe aktarım yalnızca meta veri taşır (ad, tip, uzunluk, anahtar, referans, kaynaktaki açıklama, satır sayısı). Profilleme ve kişisel veri taraması (Faz 2–5) verinin yanında çalışır, platforma yalnızca istatistik gelir. (3) Faz 1'de toplama dosyayla yapılır: platform başına hazır sorgular (SAP HANA kataloğu, SAP ABAP sözlüğü DD02T/DD03L/DD04T, information_schema, Oracle, Redshift, BigQuery, Snowflake), tarayıcıdan alınan ServiceNow sys_dictionary ve Dynamics EntityDefinitions JSON'u, Power BI `INFO.VIEW.COLUMNS()` çıktısı ve platformun kendi `tedarik.catalog.v1` JSON sözleşmesi. Biçim içerikten tanınır; büyük dosya tarayıcıda gzip'lenir (açılmış en çok 120 MB, sıkıştırma bombasına karşı sınır). Faz 3 toplayıcısı aynı JSON sözleşmesini iter. (4) Dosya kaynağın anlık görüntüsüdür; kapsam "yalnızca dosyadaki tablolar" (varsayılan), "dosyadaki şemalar" veya "kaynağın tamamı". Kapsamda olup dosyada olmayan tablo/kolon silinmez, "kaynakta kaldırıldı" olur; geri gelirse yeniden etkinleşir; tip değişince önceki tip saklanır. İlk yüklemeden sonraki tüm değişiklikler değiştirilemez `catalog_changes` kaydıdır; içe aktarımlar `catalog_imports` ile izlenir. İş tanımları (iş adı, açıklama, sınıf, terim bağı) yeniden yüklemede korunur. Ön izleme veri yazmaz. (5) Kaynaktaki açıklama (`technical_description`) iş tanımı sayılmaz; kolon "tanımlı" sayılır: iş adı, iş açıklaması veya sözlük terimi varsa. Veri yöneticisi kaynaktaki açıklamaları tek işlemle benimseyebilir. (6) Sahiplik: veri sahibi (hesap verir, terimi onaylar), veri yöneticisi (tanımı yürütür), teknik sorumlu (sistemi işletir). Etkin sahip tablo → tablonun veya kaynağın veri alanı → üst alan → kaynak sırasıyla devralınır; teknik sorumlu tablo → kaynak. (7) Yetki: veri alanı ve kaynak tanımı ile içe aktarım Tedarikçi Yöneticisi ve Yönetici (veri yönetişimi ofisi); tablo, kolon ve terim yazımı Birim Kullanıcısına da açıktır, kapsamı veri alanının sorumlu birimidir. Yeni rol eklenmedi. (8) İş sözlüğü: taslak → onayda → onaylı → kullanım dışı. Onaylayan, öneren dışında terimin sahibi (yoksa veri alanının sahibi) veya veri yönetişimi yöneticisidir. Onaylı terim doğrudan değiştirilmez; değişiklik önerilir, onaylanana kadar geçerli tanım değişmez, onay sürümü artırır ve değiştirilemez sürüm kaydı bırakır. Terim silinmez; kullanım dışı bırakılır, yerine geçen terim gösterilir. Aynı veri alanında aynı adlı ikinci terim açılamaz. (9) GRC bağlantısı: kaynak CMDB CI'ına, CI BİA'lar üzerinden süreçlere bağlanır; İşlerim (onay bekleyen ve iade edilen terimler, gözden geçirme), GRC takvimi (terim gözden geçirme), sağlık kontrolü (sahipsiz tablo, 'Gizli' altında kalan kişisel veri, bekleyen terim) ve ilişki haritası modülü kapsar. (10) Excel ile sözlük doldurma: katalog dışa aktarılır, iş sütunları doldurulup geri yüklenir; yalnızca dolu hücreler yazılır (Excel en çok 5000 satır; büyük kaynakta şema seçilir veya CSV). (11) Yol haritası: sürümle gelen maddeler `tedarik/data/roadmap.json` dosyasından her açılışta eşitlenir ve yalnızca hedef dönem ve kurum notu değiştirilebilir; kurum kendi maddelerini ekler; dosyadan çıkan madde silinmez, ertelenir. Faz 2: KVKK ve sınıflandırma; Faz 3: otomatik toplama (önce SAP HANA, ServiceNow, Dynamics 365, Power BI); Faz 4: soy kütüğü ve etki analizi; Faz 5: veri kalitesi; Faz 6: mevzuat, yapay zekâ yönetişimi ve ölçek.
**Sonuç.** Bağlayıcı ve ek bağımlılık olmadan ilk gün katalog kurulabilir. Sürücü gerektiren bağlayıcılar (SAP hdbcli, SQL Server, Oracle, Snowflake) Faz 3'te ayrı toplayıcı bağımlılığı olarak onaya sunulacak; ana uygulama hafif kalır. GraphQL ve olay kuyruğu ihtiyaç doğunca.

## K-029 Veri yönetişimi Faz 2: KVKK ve sınıflandırma
**Bağlam.** Gökhan Bey entegrasyon ve gerçek kaynak denemelerini sonraya bırakıp Faz 2'ye geçilmesini istedi.
**Karar.** (1) Kişisel veri keşfi iki kaynaktan öneri üretir: meta veri (kolon adı, iş adı, kaynaktaki açıklama, kategorisi olan sözlük terimi) ve yerel örnek doğrulama. Kategori sözlüğü (VERBİS kategorileri, güçlü ve zayıf anahtar kelimeler) `personal_data_categories` tablosunda durur ve veri yönetişimi ofisince düzenlenir; zayıf kelime yalnızca aynı tabloda güçlü bir eşleşme varsa öneri olur. (2) **Ham veri platforma gelmez:** TCKN (algoritma), IBAN (mod 97), kart (Luhn), e-posta, telefon ve IPv4 doğrulaması tarayıcıda (`privacy.js`) veya kaynağın yanında (`python -m tedarik.pii`) çalışır; sunucuya yalnızca kolon başına dolu değer ve geçerli bulunan sayısı gönderilir. Öneri eşiği politikadadır (`privacy.sample_threshold`). (3) Öneri karardır: veri yöneticisi (kapsam: veri alanının birimi) veya veri yönetişimi yöneticisi kabul/ret verir; kabul kategoriyi kolona işler, kolonu kişisel/özel nitelikli yapar ve sınıfı en az politikadaki düzeye (kişisel: Gizli, özel nitelikli: Çok gizli) yükseltir; reddedilen öneri yeniden açılmaz. (4) İşleme envanteri (VERBİS): faaliyet, amaç, KVKK md. 5 hukuki sebebi, özel nitelikli veride md. 6 hukuki sebebi (2024 değişikliğiyle), kategoriler, ilgili kişi grupları, alıcılar, veri işleyen/ortak sorumlu/alıcı tedarikçiler ve sözleşme (DPA), yurt dışı aktarım (md. 9: yeterlilik, standart sözleşme — imzadan itibaren 5 iş günü içinde Kurula bildirim, bağlayıcı şirket kuralları, taahhütname, arızi aktarım), saklama kuralı, tedbirler, aydınlatma metni (doküman). Faaliyet kolon ve tablolara bağlanır; bağlı kolonlarda görülen kategoriler envanterle karşılaştırılır. Eksikler kural olarak hesaplanır ve önem sırasıyla gösterilir; hukuki sebepsiz faaliyet etkinleştirilemez. VERBİS biçiminde Excel/CSV dışa aktarılır. (5) VKED: özel nitelikli veri, profilleme, büyük ölçek, yeni teknoloji veya yeterlilik kararı dışında yurt dışı aktarımda gerekli sayılır; hazırlayan onaylayamaz; onaylı VKED değişmez. (6) Saklama ve imha: kurallar süre, başlangıç olayı, yöntem ve dayanakla tutulur; tablolara ve faaliyetlere bağlanır. Periyodik imha en çok `privacy.disposal_interval_months` (6) ayda bir; kapsam saklama kuralı bağlı tablolardır; her tablo için sonuç girilmeden ve özet yazılmadan tamamlanmaz; tamamlanan kayıt ve kalemleri değiştirilemez (yönetmelik: kayıtlar en az 3 yıl). Gecikme ve hiç planlanmama sağlık kontrolüne düşer. Demo saklama süreleri örnektir ve öyle işaretlidir. (7) Veri varlığı risk puanı: etki = (2 × hassasiyet + hacim) / 3, olasılık = 1 + yönetişim açıkları (sahipsiz, envanter dışı, düşük sınıf, saklama süresiz, DPA'sız veri işleyen, mekanizmasız yurt dışı aktarım); seviye risk kriterlerinden; tablo başına bir açık risk kaydına aktarılabilir. (8) Veri talepleri (erişim, veri çıkarma, maskeleme, anonimleştirme, takma ad): kişisel veri içeren tabloya erişim ve veri çıkarmada işleme faaliyeti (amaç ve hukuki sebep) zorunlu; erişimde bitiş tarihi zorunlu; talep eden onaylayamaz; onay veri sahibinde, uygulama teknik sorumluda (atanmamışsa veri yönetişimi yöneticisi). (9) İlgili kişi başvuruları (md. 11): son gün başvurudan itibaren `privacy.subject_request_days` (30) gün; erişim, düzeltme ve silme başvurusu kimlik doğrulanmadan yanıtlanamaz; ad soyad yerine iç referans tutulur (veri en aza indirme); kayıtları yalnızca Yönetici, Tedarikçi Yöneticisi (veri koruma sorumlusu) ve Denetçi görür; 5 gün kala hatırlatma. (10) KVKK ihlal kaydına etkilenen tablolar bağlanır; kategoriler, özel nitelik, ilgili kişi grupları ve en büyük tablo satır sayısı önerilir ve tek tıkla kayda aktarılır. (11) Menü: "Kişisel veri (KVKK)" grubu; ihlal kaydı bu gruba taşındı; kategori ve ilgili kişi grubu listeleri Yönetim altında. Modül `datagov`, `grc`, `risks` ve `documents` modüllerine bağlıdır.
**Sonuç.** Bağlayıcı olmadan, veri platforma gelmeden KVKK envanteri, saklama/imha ve başvuru süreçleri yürütülebilir. ServiceNow görev bağlantısı ve otomatik tarama entegrasyon fazındadır.

## K-030 Veri yönetişimi Faz 3: otomatik toplama (toplayıcı, bağlayıcı geliştirme kiti, zamanlanmış tarama)
**Bağlam.** Gökhan Bey Faz 3'te kendisinden bilgi veya onay bekleyen maddelerin (SAP HANA, ServiceNow, Dynamics 365, Power BI ve sürücülü diğer kaynaklar için gerçek bağlantı) atlanmasını istedi. Platform kurum kaynaklarına ağdan erişemeyebilir; kaynak parolalarının platformda durması da istenmez. Yeni uygulama bağımlılığı eklenmez.
**Karar.** (1) **İtme modeli:** Toplayıcı verinin bulunduğu ağda çalışır (`tedarik/collector.py`; platformdan tek dosya `tedarik-toplayici.pyz` olarak indirilir, Python 3.9+ standart kitaplığı yeterlidir). Kaynağa kurumun salt okunur hesabıyla bağlanır, yalnızca meta veriyi okur ve `tedarik.catalog.v1` sözleşmesiyle (veya hazır sorgunun CSV çıktısıyla) platforma gönderir; platform aynı içe aktarım hattını (`apply_structure`) kullanır. Platform kaynağa bağlanmaz, kaynak parolası platformda tutulmaz. (2) **Kimlik:** Her toplayıcı tek bir kaynağa bağlıdır ve kendi anahtarını taşır (`X-Collector-Key`, `tdrc_` önekli, 256 bit). Anahtar yalnızca oluşturma ve yenilemede bir kez gösterilir; platform SHA-256 özetini `collector_keys` tablosunda tutar (API'de görünmez, denetim izine yazılmaz). Toplayıcı kimliği rol değildir (`COLLECTOR`): `http.py` bu kimliği yalnızca `/api/tdr/collector/` uç noktalarına geçirir, `auth.check` her kaynakta reddeder; oturum ve MCP anahtarı da toplayıcı uç noktalarını kullanamaz. İptal kalıcıdır; anahtar yenilenince eskisi hemen geçersiz olur. (3) **Merkezî ayar:** Kapsam, beklenen sıklık, örnek satır sayısı ve kaldırma eşiği platformdaki toplayıcı kaydındadır; toplayıcı çalışırken bunları okur (`whoami`). Bağlantı bilgisi kurum makinesinde, ortam değişkeninde durur; ayar dosyası yalnızca değişkenin adını taşır. Platform adresi HTTPS olmalıdır (yerel deneme hariç). (4) **Bağlayıcılar:** yerleşik PostgreSQL (psycopg; katalog, açıklama, birincil/yabancı anahtar, tahmini satır; oturum salt okunur), SQLite (dosya salt okunur), genel SQL sürücüsü (kurumun kurduğu DB-API sürücüsüyle hazır katalog sorgusu: SAP HANA, ABAP sözlüğü, SQL Server, Oracle, MySQL, Snowflake, Redshift; hazır sorgu platformdan gelir, yer tutucular doldurulmadan çalışmaz), CSV klasörü (tip yerelde çıkarılır) ve hazır dışa aktarım dosyası (`dosya-gonder`). Kurum kendi bağlayıcısını tek bir `Connector` sınıfıyla yazar (`docs/TOPLAYICI.md`). Sürücüler platforma eklenmez; toplayıcı makinesine kurum kurar. Toplayıcı uygulama çalışma zamanının parçası değildir: kaynak SQLite dosyasını okumak için `sqlite3` ve `PRAGMA` kullanır (CLAUDE.md'deki "yalnızca db.py ve migrate.py" kuralı platformun kendi veritabanı içindir; bu istisna yalnızca `tedarik/collector.py` içindir). (5) **Örnek doğrulama (isteğe bağlı):** tablo başına sınırlı satır yerelde okunur, K-029 doğrulayıcıları çalışır, platforma yalnızca kolon başına sayılar gider; değerler ağdan çıkmaz. (6) **Güvenlik eşiği:** Gönderim, kaynağın etkin tablolarının eşikten (`datagov.collector_max_removal_pct`, varsayılan %30; toplayıcıda ayrıca belirlenebilir) fazlasını "kaldırıldı" yapacaksa reddedilir, kayda ve teknik sorumluya bildirilir (yetkisi daraltılmış veya yanlış yapılandırılmış hesap kataloğu boşaltamaz). Boş gönderim reddedilir. (7) **Zamanlama:** Toplayıcı kurum tarafında zamanlanır (cron, systemd, Windows Görev Zamanlayıcı; satırlar ekranda hazır). Platform beklenen sıklığı bilir: son gönderimden bu yana sıklığın `datagov.collector_overdue_factor` (1,5) katı geçince toplayıcı "gecikti" olur; teknik sorumluya, veri yöneticisine ve toplayıcıyı tanımlayana bir kez (yeni gönderim gelene kadar) bildirim gider; sağlık kontrolü ve İşlerim'de görünür. Toplayıcı kendi tarafındaki hatayı (`status`) bildirir; hata ve ret de bildirilir. (8) **Şema değişikliği bildirimi:** İçe aktarım (dosya veya toplayıcı) değişiklik ürettiğinde etkilenen tabloların devralınan veri sahibine ve veri yöneticisine, kaynağın veri yöneticisine ve teknik sorumlusuna kişi başına tek ileti gider. Kişisel veri, kritik veri, sözlük terimi bağı veya onaylı veri seti içeren nesnede kaldırma ve tip değişikliği "önemli" işaretlenir ve önce listelenir. Kaynak başına "tümü / yalnızca önemli / yok" seçilir (`data_sources.change_notice`). (9) SAP HANA, ServiceNow, Dynamics 365, Power BI ve diğer sürücülü kaynaklar için gerçek bağlantı denemesi "Bilgi bekleniyor" durumundadır; ServiceNow ve Dynamics çıktıları o zamana kadar `dosya-gonder` ile zamanlanabilir.
**Sonuç.** Kaynak parolası platforma gelmeden ve platform kurum ağına bağlanmadan katalog güncel kalır; değişiklik sahiplerine ulaşır, toplayıcı arızası fark edilir. Yeni bağımlılık yok.

## K-031 Veri yönetişimi Faz 4: soy kütüğü ve etki analizi
**Bağlam.** Gökhan Bey Faz 3'te kendisinden bilgi bekleyen maddeler atlandıktan sonra Faz 4'e geçilmesini istedi. Power BI soy kütüğü (Scanner API erişimi) ve SQL ayrıştırma (sqlglot bağımlılığı) onay/bilgi bekliyor; bunlar yapılmadı.
**Karar.** (1) **Model:** bağlantı = kaynak tablo[.kolon] → hedef tablo[.kolon]; kolonlar ya iki uçta birlikte ya hiç (tablo düzeyi: hedefin tamamı etkilenir). Tür (doğrudan, dönüşüm, toplama, dolaylı, diğer), dönüşüm açıklaması, veri akış işi (`lineage_jobs`, AKS-). Kaynağı: elle, Excel/CSV, OpenLineage, dbt. Aynı bağlantı tekildir; otomatik gelen bağlantı her görüldüğünde `last_seen_at` güncellenir; dbt manifestinde artık olmayan dbt bağlantısı "kaldırıldı" olur (silinmez). Birim Kullanıcısı yalnızca hedef tablosu kendi biriminde olan bağlantıyı yazar. (2) **OpenLineage:** olaylar toplayıcı anahtarıyla gelir (`connector=openlineage`; OpenLineage HTTP aktarımının `api_key` kimlik doğrulaması `Authorization: Bearer` olarak kabul edilir); yalnızca OpenLineage alıcısı türündeki toplayıcı olay gönderebilir. Veri seti kataloğa kaynağın `lineage_namespace` değeri ve ad (db.şema.tablo / şema.tablo / tablo / dosya yolu) ile eşlenir; eşlenemezse alıcının bağlı olduğu kaynakta aranır. `columnLineage` kolon düzeyi bağlantı üretir (DIRECT/IDENTITY → doğrudan, TRANSFORMATION → dönüşüm, AGGREGATION → toplama, INDIRECT → dolaylı); kolon eşlemesi verilen girdi için ayrıca tablo düzeyinde bağlantı kurulmaz (etki analizi kolon düzeyinde kalır). FAIL/ABORT olayı yalnızca işin durumunu günceller. **Olayın yalnızca veri seti adları ve kolon eşlemesi saklanır**; SQL, şema, istatistik ve diğer yüzler saklanmaz. Eşlenemeyen veri setleri listelenir, eşleme tanımlanınca saklanan olaylar yeniden işlenir. (3) **dbt:** manifest.json'dan model/seed/snapshot/kaynak bağımlılıkları seçilen veri kaynağında (ambar) tablo düzeyinde; boş kaynak açıklamaları isteğe bağlı olarak dbt açıklamalarıyla doldurulur. (4) **Etki analizi:** aşağı akış genişlik öncelikli gezilir (döngüye dayanıklı); odak kolonsa yalnızca o kolondan çıkan kolon bağlantıları izlenir, tablo düzeyindeki bağlantı hedefin tamamını taşır. Sonuç: etkilenen tablolar (adım, yol, etkilenen kolonlar, kişisel veri, sorumlular), raporlar ve anlamsal modeller (nesne türü veya Power BI kaynağı), sistemler, BİA süreçleri (kaynağın CMDB öğesi) ve işleme faaliyetlerinin süreçleri, kontroller (veri varlığına bağlı veya ilgili süreçlerin kontrolleri), sözlük terimleri, açık riskler ve bildirilecek kişiler. Etki raporu CSV olarak alınır; yazma yetkili kullanıcı planlanan değişikliği bu kişilere bildirir (`catalog.impact`). (5) Şema değişikliği bildirimi (K-030) aşağı akışı olan kolonun kaldırılmasını veya tip değişikliğini "önemli" sayar; kaldırılan nesneye bağlı etkin bağlantı sağlık kontrolüne düşer. (6) **Kişisel veri:** kategorisi belli kolondan doğrudan veya dönüşümle beslenen kolon keşifte aynı kategoride önerilir (yöntem: soy kütüğü); dolaylı bağlantı öneri üretmez; karar veri yöneticisindedir. (7) Akış şeması sunucunun verdiği grafikten tarayıcıda satır içi SVG ile çizilir (dış kütüphane yok, CSP).
**Sonuç.** "Bu değişirse ne etkilenir" sorusu kolon düzeyinde yanıtlanır ve değişiklik öncesinde sahiplere ulaştırılır; soy kütüğü elle, Excel, dbt ve OpenLineage ile kurulur. Yeni bağımlılık yok.

## K-032 Veri yönetişimi Faz 5: veri kalitesi ve gözlenebilirlik
**Bağlam.** Gökhan Bey Faz 5'e geçilmesini istedi. Ham veri platforma gelmez (K-028/K-029); platform kaynaklara bağlanmaz (K-030).
**Karar.** (1) **Kural:** tablo[.kolon] üzerinde kodsuz şablon — zorunlu, benzersiz, sayısal aralık, desen (düzenli ifade, değerin tamamı), izin verilen değerler, referans bütünlüğü (aynı kaynakta), tazelik (en yeni kayıt en çok N saat önce), satır sayısı, biçim (T.C. kimlik, VKN, IBAN, e-posta, telefon, kart, IPv4) — veya özel SQL (`checked`, `failed` döndürür; yalnızca veri yönetişimi yöneticisi tanımlar). Boyut (tamlık, geçerlilik, benzersizlik, tutarlılık, güncellik) türden önerilir; eşik en düşük geçme oranıdır; sahip boşsa tablonun veri yöneticisidir. (2) **SQL üretimi** `tedarik/dq_sql.py` içindedir ve hem platform (gösterim) hem toplayıcı (çalıştırma) aynı kodu kullanır; **toplayıcı SQL'i platformdan almaz**, kural tanımından kendisi kurar (ad tırnaklanır, değişmez değer kaçışlanır). Lehçeler: PostgreSQL/Redshift, SQL Server, Oracle, MySQL, SAP HANA, Snowflake, BigQuery, ANSI. Düzenli ifadesi olmayan lehçede (SQL Server) desen ve tüm biçim denetimleri değerleri yerelde sayar; değerler gönderilmez. **Özel SQL kuralı toplayıcının yerel ayarında `allow_custom_sql: true` olmadıkça çalışmaz** (kurum kendi ağında hangi sorgunun çalışacağına kendisi karar verir); PostgreSQL oturumu salt okunurdur. CSV klasörü kuralları dosyada yerelde değerlendirilir. (3) **Değerlendirme platformdadır:** toplayıcı ve elle giriş yalnızca sayı (kontrol edilen, hatalı) veya ölçüm (en yeni zaman, satır sayısı) gönderir; geçme oranı, eşik, tazelik ve satır aralığı platformda hesaplanır. Toplayıcısı olmayan kaynakta kuralın SQL'i gösterilir, sonuç elle girilir. (4) **GRC:** GRC kontrolüne bağlı kural her çalışmada sistem kaynaklı kontrol sonucu yazar (bulgu ve tekrar sayacı GRC kuralıyla). Bağlı değilse ve "bulgu aç" seçiliyse başarısızlıkta "veri kalitesi" kaynaklı bulgu açılır; tekrar eden başarısızlık aynı açık bulgunun tekrar sayısını artırır. Yeni bulguda kural sahibine (yoksa kuralı tanımlayana) düzeltici faaliyet (DÖF) açılır. Kural sahibine ve tablonun veri yöneticisine bildirim gider. Kural sonucu bulguyu otomatik kapatmaz; DÖF doğrulamasıyla kapanır. (5) **Profil:** toplayıcı tablo başına sınırlı örnekte (toplayıcı ayarı) boş, farklı değer ve uzunluk sayar; kişisel veya gizli/çok gizli olmayan sayısal ve tarih kolonlarında en küçük ve en büyük değer de gider; değer listesi ve dağılım gönderilmez. Profil ve katalogdan kural önerilir (birincil anahtar, boş olmayan kolon, anahtar adlı tekil kolon, ad ipucuyla biçim, yabancı anahtar, satır sayısı). (6) **Hacim anomalisi:** izlenen tablolarda (kuralı olan veya onaylı veri seti) her katalog içe aktarımında ve satır sayısı kuralında satır sayısı kaydedilir; son ölçümlerin ortancasından `datagov.dq_volume_change_pct` (%50) fazla sapma veya sıfıra düşme anomali açar ve veri yöneticisine bildirilir; değerlendirme notuyla kapanır. (7) **Skor kartı:** etkin kuralların son geçme oranlarının önem ağırlıklı (düşük 1, orta 2, yüksek 3, kritik 4) ortalaması boyut bazında; genel skor boyutların ortalaması; kaynak, veri alanı ve tablo bazında; 30 günlük eğilim. (8) Sağlık kontrolü: başarısız yüksek/kritik kurallar ve `datagov.dq_stale_days` (7) gündür çalışmayan kurallar; İşlerim: sahibi olunan başarısız kurallar.
**Sonuç.** Veri kalitesi verinin bulunduğu yerde, kurumun denetiminde ölçülür; sonuç GRC'de kontrol, bulgu ve düzeltici faaliyet olarak yönetilir. Yeni bağımlılık yok.


## K-033 Veri yönetişimi Faz 6: KVKK ve GDPR boşluk analizi
**Bağlam.** Gökhan Bey Faz 6'nın kendisinden bilgi veya onay gerektirmeyen kısımlarının yapılmasını istedi. "Tam haline ulaşamadığın metni yükleme" kuralı geçerli.
**Karar.** (1) **Metin:** KVKK (6698 sayılı Kanun, 7499 sayılı Kanun değişiklikleriyle) mevzuat.gov.tr resmî metninden, GDPR (AB) 2016/679 EUR-Lex resmî İngilizce metninden `scripts/build_standards.py kvkk|gdpr` ile üretilir; kaynak adresi ve SHA-256 pakette ve standart kaydında saklanır. Paket tüm maddeleri doğrular (KVKK 33 madde + 3 geçici madde; GDPR 99 madde + 173 gerekçe), eksikse üretilmez. Kurum yükümlülüğü doğurmayan maddeler (tanımlar, Kurul teşkilatı, cezalar, yürürlük vb.) gerekçesiyle "kapsam dışı" işaretlidir; kurum değiştirebilir. Kamu metni olduğu için (FSEK md. 31; 2011/833/AB) dağıtılabilir. (2) **Durum üç kaynaktan:** (a) KVKK modülü kayıtlarından kural olarak hesaplanan göstergeler (hukuki sebep, özel nitelik dayanağı, saklama süresi, periyodik imha, yurt dışı aktarım, aydınlatma, DPA, kişisel verinin sınıfı ve tedbirler, 72 saat ihlal bildirimi, başvuru süresi, envanter kapsamı, VKED, insan gözetimsiz otomatik karar), her biri etkilenen kayıtları listeler; (b) maddeye eşlenen GRC kontrollerinin son test sonucu; (c) uyum sorumlusunun değerlendirmesi (durum, açık, sorumlu, hedef tarih). Değerlendirme durumu belirler; otomatik durum yan yana gösterilir. Veri yokken madde "değerlendirilmedi" olur, "uyumlu" sayılmaz. Gösterge puanı: uyumlu 1, kısmen 0,5; değerlendirilmeyen paydaya girmez. (3) Değerlendirmeyi Yönetici ve Tedarikçi Yöneticisi (uyum sorumlusu) yapar; kısmen/uyumsuzda açık yazılması zorunludur. Açık maddeden bulguyu Yönetici ve Denetçi açar (kaynak: öz değerlendirme); sorumlu ve hedef tarih varsa DÖF de açılır. (4) KVKK ↔ GDPR madde eşlemesi (26 ilişki, "kesişir") platform önerisidir, resmî değildir; kaynak `crosswalk` olarak işaretlenir, entegre denetimde ortak kontrolü mümkün kılar.
**Sonuç.** Kurum KVKK ve GDPR'a göre nerede durduğunu madde madde, kendi kayıtlarından türeyen kanıtla görür; ön göstergedir, hukuki görüş değildir. Yeni bağımlılık yok.

## K-034 Veri yönetişimi Faz 6: yapay zekâ sistemleri envanteri ve AB Yapay Zekâ Tüzüğü sınıflandırması
**Bağlam.** Yol haritasındaki "yapay zekâ model envanteri" ISO/IEC 42001 lisanslı metnini de istiyordu; bu kısım bilgi beklediği için ayrıldı (dg.6.iso42001).
**Karar.** (1) `ai_systems` (YZS-): amaç, kurumun rolü (sağlayıcı, kullanıcı, ithalatçı, dağıtıcı — Tüzük md. 3), kaynak (kurum içi, satın alınan, açık kaynak), tedarikçi, model türü, genel amaçlı modele dayanma, kurulum, yaşam döngüsü, iş sahibi ve teknik sorumlu, süreç, birim (Birim Kullanıcısı kapsamı), CMDB öğesi, kişisel/özel nitelikli veri, otomatik karar, insan gözetimi, şeffaflık bildirimi, log saklama süresi, işleme faaliyeti, VKED, FRIA tarihi, son değerlendirme ve izleme. `ai_system_tables`: eğitim, ince ayar, girdi, çıktı, referans verisi katalogdaki tablolara bağlanır; soy kütüğü etki analizi değişen tablonun yapay zekâ sistemlerini ve sahiplerini listeler. (2) **Risk sınıfı elle girilmez**; sihirbaz Tüzük (AB) 2024/1689 sırasıyla değerlendirir: md. 5 yasaklı uygulamalar → md. 6(1)/Ek I ürün güvenliği → Ek III alanları ve md. 6(3) istisnası (gerçek kişinin profilini çıkaran sistemde istisna yok) → md. 50 şeffaflık → asgari risk. Sonuç, dayanak maddeler ve role göre yükümlülükler (sağlayıcı: md. 9–17, 43, 49, 72, 73; kullanıcı: md. 26, 27 FRIA (kamu hizmeti, kredi değerliliği, hayat/sağlık sigortası), 86) ve yanıtlar kayda yazılır, denetim izine girer. Uygulama tarihleri md. 113'e göre gösterilir; erteleme önerileri için yürürlükteki metnin doğrulanması uyarısı vardır. (3) Açıklar kural olarak hesaplanır ve sağlık kontrolü (yasaklı ve kullanımda, sınıflandırılmamış, insan gözetimsiz yüksek risk/otomatik karar, envanter dışı kişisel veri) ile İşlerim'i besler; KVKK md. 11(1)(g) ve GDPR Art. 22 göstergesi otomatik karar veren sistemlerden hesaplanır. (4) Sınıflandırma hukuki görüş değildir; ön değerlendirmedir.
**Sonuç.** Kurumun yapay zekâ kullanımı tek yerde, veriye ve KVKK envanterine bağlı izlenir; ISO/IEC 42001 metni gelince maddeler aynı envantere ve kontrollere eşlenir. Yeni bağımlılık yok.

## K-035 Rol ve yetki matrisi; birden çok alan adı
**Bağlam.** Gökhan Bey Kullanıcılar menüsünün altına rol ve yetki matrisi istedi. Kurum ağındaki web filtresi (FortiGuard) sınıflandırılmamış adresleri engelliyor; test adresi `sslip.io` altında.
**Karar.** (1) Matris elle tutulmaz; çalışan koddaki `Resource` tanımlarından hesaplanır (okuma rolleri, yazma rol listesi veya seviyesi, birim kapsamı, yazma yolu: kayıt formu / iş akışı / değiştirilemez / sistem kaydı, MCP erişimi). Görevler ayrılığı kuralları ve özel kimlikler (dış denetçi, MCP anahtarı, toplayıcı) dayanaklarıyla listelenir; rollere göre kullanıcılar (Entra modunda son oturumdaki uygulama rolü) ve CSV çıktısı vardır. Erişim tasarımının denetimi için Yönetici ve Denetçi görür (dış denetçi görmez); matris yetki vermez. (2) Kurulum `domain` girdisi virgülle birden çok adres alır; Caddy her biri için sertifika alır, ilki ana adrestir (bildirim bağlantıları, Entra dönüşü). Kurum alan adına geçişte eski adres geçiş süresince çalışır.
**Sonuç.** Yetki tasarımı denetçiye kanıt olarak sunulabilir ve her sürümde günceldir. Kurum ağından erişim için kurum alan adı (A kaydı) veya BT izin listesi gerekir; kod hazır.

## K-036 Kullanım kılavuzları uygulamanın parçasıdır
**Bağlam.** Gökhan Bey kullanıcı kılavuzlarının hazırlanmasını istedi. Platform kurum ağında, dış kaynaklara erişimi kısıtlı ortamlarda kullanılır; içerik güvenlik politikası dış betik ve yazı tipine izin vermez.
**Karar.** (1) Kılavuzlar Markdown dosyalarıdır (`tedarik/data/kilavuz/`), uygulamayla aynı sürümde dağıtılır: başlarken, beş rol kılavuzu (Yönetici, Tedarikçi Yöneticisi, Birim Kullanıcısı, Denetçi/dış denetçi, Görüntüleyici), sekiz modül kılavuzu ve sık sorulanlar. (2) Sunucu Markdown'ın sınırlı bir alt kümesini JSON blok yapısına çevirir; tarayıcı yalnızca metin düğümleriyle çizer (HTML yorumlanmaz, yalnızca `#/` uygulama içi bağlantılar). Yeni bağımlılık yok. (3) Yardım ekranı: rolüne göre önerilen kılavuzlar, Türkçe katlamalı arama, içindekiler, önceki/sonraki gezinme, tek kılavuz veya tüm kılavuzlar için yazdırma/PDF görünümü. (4) Bağlama duyarlı yardım: üst çubuktaki "?" düğmesi ve `?` tuşu açık ekranın kılavuz bölümüne gider; ekran → bölüm eşlemesi `help.CONTEXT`'tedir; menüdeki her ekranın eşlemesi, bölüm kimlikleri ve kılavuz içi bağlantıların gerçek ekranlara gittiği testle denetlenir. (5) Kılavuzlar kişisel veya gizli bilgi içermez; oturum açmış her kullanıcı okur (dış denetçi dâhil), makine ve toplayıcı anahtarı okuyamaz. Kapalı modülün kılavuzu listelenmez.
**Sonuç.** Kılavuz ile ürün aynı sürümde kalır; ekran davranışı değişen her değişiklik ilgili kılavuzu da günceller (CLAUDE.md).

## K-037 Veri taşıma: kullanıcısız, motor bağımsız döküm
**Bağlam.** Gökhan Bey uygulamayı şirket içindeki bir sunucuya kurdu ve test sunucusundaki (Hetzner) demo verisinin oraya taşınmasını, kullanıcılar ve parolalar hariç tüm verinin depoya konmasını istedi; depo daha sonra silinecek, geliştirme şirket içinde sürecek. Veri sentetiktir (demo üreticisi ve kabul testleri).
**Karar.** (1) `tedarik.dataio`: `export` tüm etkin kaynak tablolarını sütun adlarıyla, kimlikleri koruyarak gzip JSON'a döker (`tedarik.data.v1`; ikili içerik base64). Dışarıda kalanlar: `users` ve oturumlar (kaynak tablo değildir), kullanıcı rol/birim/erişim/dış denetçi atamaları, tekrar koruma önbelleği (yanıt gövdesinde geçici parola olabilir), entegrasyonlar (şifreli sırlar), toplayıcı anahtarları, bildirim kutusu. (2) `import` yalnızca iş kaydı olmayan kuruluma, tek işlemde yükler: açılışın başlangıç kayıtları dökümdekilerle değiştirilir, tablolar bağımlılık sırasıyla yazılır, kendine başvuran alanlar ikinci geçişte güncellenir, PostgreSQL kimlik sayaçları en büyük kimliğe getirilir (`db.reset_identity`); başka tablonun başvurmadığı değiştirilemez bir tabloda (denetim izi) başlangıç kaydı varsa döküm satırları yeni kimlikle eklenir. Yükleme denetim izine yazılır. (3) Kurulum işinin `data_export` girdisi dökümü sunucuda alır, kullanıcı/parola/sır tablosu ve parola özeti içermediğini denetler ve dala ekler.
**Sonuç.** Demo verisi motor fark etmeksizin başka kuruluma birebir taşınır; kullanıcılar hedefte yeniden açılır. Depo herkese açık olduğu sürece döküm de açıktır; içerik sentetik olduğu için kabul edildi.

## K-038 Kontrol görevleri: birinci hattın dönemsel icrası, denetçinin testinden ayrı
**Bağlam.** Gökhan Bey GRC geri bildiriminde (1.4) kontrolün kime, ne zaman görev olarak düşeceğinin ve başlatma koşulunun tanımlanmasını istedi; netleştirmesi: "Kontrol sahibi kontrolü icra edecek ve sonuçlarını kontrol edecek. Periyodik olarak da iç denetçi bunları denetleyecek." Önceki modelde tek kayıt türü (değiştirilemez `executions`) hem icrayı hem testi taşıyordu ve yalnızca Denetçi/Yönetici yazabiliyordu.
**Karar.** (1) **İki ayrı kayıt:** `control_tasks` (KGR-) birinci hattın icrasıdır; `executions` denetçinin bağımsız testi olarak kalır (arayüzde "Test sonuçları"). (2) **Görev üretimi kontrolde tanımlanır:** `task_trigger` = görev açılmaz (varsayılan) / sıklığa göre dönemsel / olaya bağlı; `performer` (uygulayıcı; boşsa sahip), `task_start`, `task_due_days` (dönem sonundan sonra ek süre, 0–90), `task_condition` (olay tanımı). Otomatik kontrol görev üretmez; dönemsel görev günlük–yıllık sıklık ister; sahip veya uygulayıcı zorunludur. (3) **Dönemler takvimdir** (gün, ISO hafta, ay, çeyrek, yarıyıl, yıl); son tarih = dönem sonu + ek süre; `(control_id, period_key)` tekildir, aynı dönem iki kez açılmaz. Geçmiş dönemler için görev açılmaz. Üretim kilit altında ve tembeldir (ekran, İşlerim, kontrol açılınca) ve günlük hatırlatma işinde de çalışır; şirket sunucusunda zamanlayıcı kurulmamış olsa da görev açılır. Olaya bağlı görevi sahip, uygulayıcı veya Yönetici olayı yazarak başlatır; son tarih politika `control_task.event_due_days` (5 gün). (4) **Akış:** atanan kişi icra eder (sonuç: istisna yok / istisna bulundu / yapılamadı / dönemde işlem yok; incelenen ve istisna sayısı, not, kanıt seçimi veya yeni dosya). İcrayı sahip yaptıysa görev tamamlanır; uygulayıcı yaptıysa sahibin onayına gider (onay / gerekçeli iade); kişi kendi icrasını onaylayamaz. Devret ve gerekçeli iptal sahip ve Yöneticidedir. Gecikme icra edenin işidir: yalnızca açık veya iade edilmiş görevin son tarihi geçince "geciken" sayılır; zamanında gönderilip onay bekleyen icra gecikmiş sayılmaz, zamanında icra oranı gönderim tarihine göre hesaplanır (K-048: gönderim, sunucunun kayıt zamanıdır; son tarihten sonra iptal edilen görev paydada kalır); onay `control_task.review_days` (5 gün) aşılınca sahibe günlük hatırlatma gider ve sağlık kontrolünde görünür. "Yapılamadı" ve istenen durumlarda tamamlanınca `control_task` kaynaklı bulgu açılır (hedef tarih önem derecesine göre). (5) **Yetki kişi bazlıdır** ve birim kapsamından dardır: yalnızca atanan, sahip (ve Yönetici) yazar; diğer okuyabilen roller izler. Kayıt API'den doğrudan yazılmaz (`api=("list","get")`); tüm yazmalar iş akışı uç noktalarındadır ve denetim izine girer. (6) **Denetçi örneklemesi:** test sonucu kaydedilirken seçilen icra kayıtları (`task_ids`) değiştirilemez sonucun `provenance.sampled_tasks` alanına dondurulur. (7) Göstergeler: son 12 ay zamanında icra oranı ve istisnalı/yapılamayan sayısı (Uyum Panosu, ekran), geciken görevler (sağlık kontrolü, günlük hatırlatma), takvim, İşlerim (görevlerim, onayımı bekleyen).
**Sonuç.** Kontrolün "yapıldı mı" (1. hat) ve "etkin mi" (3. hat) soruları ayrı, birbirine bağlı kayıtlarla yanıtlanır; denetçi icra kayıtlarını test popülasyonu olarak kullanır. Yeni bağımlılık yok.
**Not (K-054).** Denetçi testinin aralığı kontroldeki ayrı `test_frequency` alanından gelir; alan boşsa icra sıklığı (`frequency`) kullanılır.

## K-039 Süreç kategorileri (ISO/IEC 20000-1) ve süreçler arası girdi/çıktı
**Bağlam.** Gökhan Bey GRC geri bildiriminde (5.1–5.2) süreç haritasının süreçler arası ilişkileri, girdi ve çıktıları ve süreç sahipliklerini gösteren bir ilişki diyagramı içermesini ve süreç kategorilerinin ISO 20000 referans alınarak belirlenmesini istedi; netleştirmesi: "ISO 2000 kategorileri ile kurumun süreç kataloğu paralellik gösteriyor." Önceki modelde süreç yalnızca ISO 9001 4.4 türünü (yönetim/ana/destek) ve serbest metin girdi/çıktıyı taşıyordu.
**Karar.** (1) `process_categories` (SKT-): ad, üst kategori, referans standart, madde no, açıklama, sıra, aktif. Kurulumda tablo boşsa ISO/IEC 20000-1:2018 madde yapısıyla önerilir (4–7 yönetim sistemi, 8.1–8.7 ve alt maddeleri, 9–10, standart dışı kurum süreçleri); kayıtlarda yalnızca madde numarası ve kısa Türkçe başlık vardır, standart metni yoktur. Yönetici ekler, adlandırır, pasifleştirir; öneri dolu tabloya yeniden yazılmaz; kategori kendi alt dalının altına bağlanamaz. GRC standart kütüphanesindeki maddelere yabancı anahtarla bağlanmaz (modül kapalı olabilir; lisanslı metin yok). (2) `processes.category_id` tek kategoridir; ISO 9001 türü (`process_type`) ayrı boyut olarak kalır. (3) `process_flows` (SGC-): kaynak ve hedef (süreç veya dış taraf adı), akan şey, tür (bilgi/kayıt, talep/tetikleyici, doküman/rapor, hizmet/ürün, karar/onay), açıklama, aktif. Uçlardan biri süreç olmalıdır; süreç seçilen uçta dış taraf adı tutulmaz; aynı uçlar arasında aynı ad (Türkçe katlamalı) tekildir; kaynak ve hedef aynı süreç olamaz. Pasif akış ve pasif sürece bağlı akış haritaya girmez. Yazma Yöneticidedir (süreç mimarisi ana verisi); silme yoktur, pasifleştirilir; değişiklikler denetim izine girer. (4) **Diyagram** istemcide hesaplanır, yeni bağımlılık yok: döngüler Eades–Lin–Smyth sıralamasıyla kırılır (dış taraftan beslenen süreç öne alınır), geri bağlar "geri besleme" olarak alttan kesikli çizilir; en uzun yol katmanlaması, ağırlık merkezi sıralaması; dış kaynaklar solda, dış hedefler sağda. Odak süreç (komşularıyla), kategori süzgeci, dış taraf ve ekrana sığdırma seçenekleri; süreç kartında SIPOC biçiminde girdi/çıktı. (5) Kategoriler sekmesi ISO/IEC 20000 alt kategorilerinin süreçle karşılanma oranını ve kategorisiz süreçleri gösterir.
**Sonuç.** Süreç kataloğu ISO/IEC 20000 yapısına paralel sınıflanır, süreçler arası bağımlılıklar kayıt olarak tutulur ve haritada izlenebilir. Doküman hiyerarşisi (süreç–prosedür–talimat–form, süreç bazlı erişim) Adım 3'te bu kataloğa bağlanacaktır.

## K-040 Doküman yaşam döngüsü: klasör, tür–süreç kodu, kontrol eden, arşiv, hiyerarşi ve süreç bazlı erişim
**Bağlam.** Gökhan Bey GRC geri bildiriminde (2.3) doküman yönetiminin tüm yaşam döngüsünü (oluşturma, revizyon başlatma, kontrol, onay, arşiv; tür, klasör yapısı, kod atama, revizyon geçmişi, revizyon nedeni), (5.3) süreç–prosedür–talimat–form ilişkilerini ve süreç bazlı erişimi istedi; klasör yapısının kurgusunu bize bıraktı. Önceki modelde tek onaylayan, `DOK-` sıralı kod, düz liste ve "geçersiz" durumu vardı.
**Karar.** (1) **Klasörler** `document_folders` (KLS-): ad, üst klasör, bağlı süreç kategorisi, kabul ettiği türler, sıra, aktif; yazma Yöneticide. Kurulumda tablo boşsa önerilir: Politikalar ve yönetim sistemi; Süreç dokümanları (alt klasörler ISO/IEC 20000 üst kategorileri, K-039); Formlar ve şablonlar; Planlar; Sözleşme ve anlaşma metinleri; Kayıtlar; Dış kaynaklı dokümanlar (ISO 9001 7.5.3.2). Yeni dokümanın klasörü türü kabul eden ilk klasörden, sürecin kategorisine uyan alt klasöre doğru önerilir. İçinde doküman olan klasör pasifleşmez. (2) **Kod** sunucuda verilir (K-017 korunur, `Resource.custom_code`): politika `documents.code_format` `{type}-{process}-{seq}`, 3 hane, süreçsizde `GNL`; tür kısaltmaları politika `documents.types` içinde (POL, SUR, PR, TL, FR, PL, STD, RH, SZ, KY). Sıra (tür, süreç) önekine göredir (`crud.next_number`). Süreç kısaltması `processes.abbreviation` (2–6 Latin büyük harf/rakam, tekil); boşsa addan türetilip kaydedilir. Hiç yayımlanmamış taslakta tür veya süreç değişirse kod yeniden verilir; yayımlanmış kod değişmez. Önizleme (`/documents-code-preview`) sırayı tüketmez. (3) **Hiyerarşi:** `documents.parent_id`; hangi türün hangi üst türlere bağlanacağı `documents.types` politikasındadır (süreç ← politika; prosedür ← süreç, politika; talimat ← prosedür, süreç; form ← talimat, prosedür, süreç; kayıt ← form, talimat, prosedür). Döngü, arşivdeki üst ve kuralı bozan tür değişikliği reddedilir; alt doküman süreci üstten alır. (4) **Üç kişi:** hazırlayan, kontrol eden (`reviewer`), onaylayan; üçü ayrı kişidir ve kontrol eden onaylayamaz. Durumlar: taslak → `in_check` (kontrolde) → `in_review` (onayda) → yayımlandı. Kontrol adımı politika `documents.check_step` ile kapatılabilir. Revizyon kaydı `checked_by`, `checked_at` ve `reason` taşır. (5) **Revizyon nedeni** zorunlu sınıflandırmadır (dönemsel gözden geçirme, süreç değişikliği, mevzuat değişikliği, denetim bulgusu, risk veya olay, organizasyon değişikliği, iyileştirme, düzeltme, diğer); değişiklik gerekmeyen gözden geçirme revizyon açmadan **Gözden geçirildi** olarak kaydedilir ve sonraki tarih ileri alınır. (6) **Arşiv** `archived` durumudur (eski `obsolete`/`retired` geçişle `archived`'a taşınır, göç 4): gerekçe, isteğe bağlı yerine geçen yayımlanmış doküman (`superseded_by`), saklama bitişi (`documents.archive_retention_years`, 10 yıl). Arşivdeki doküman değişmez ve üst doküman olamaz. Yayımlanmış veya akıştaki dokümanda yalnızca künye alanları (sahip, kişiler, süreç, birim, gizlilik, sıklık, saklama, klasör, üst, açıklama) değişir. (7) **Geçmiş** `document_events` değiştirilemez kayıttır (oluşturuldu, gönderildi, kontrol edildi, iade edildi, onaylandı, revizyon başlatıldı, gözden geçirildi, arşivlendi). (8) **Süreç bazlı erişim:** politika `documents.protected_levels` (varsayılan gizli ve kısıtlı) düzeyindeki dokümanın dosyasını dokümanın kişileri, sürecin sahibi, sürecin veya dokümanın birimine üye kullanıcılar, okundu beyanı kampanyasına dahil edilenler, Yönetici ve iç denetçi açar; diğerleri künyeyi ve başvuru kişisini görür, indirme 403 döner. (9) Arayüz: Doküman Kütüphanesi (klasörler, süreçlere göre ağaç, onay akışı panosu, arşiv, kodlama ve hiyerarşi kuralları), doküman kartında yaşam döngüsü adımları ve Hiyerarşi/Revizyonlar/Geçmiş sekmeleri, İşlerim'de "kontrolümü bekleyen dokümanlar", süreç kartında doküman ağacı.
**Sonuç.** Doküman ISO 9001 7.5.2–7.5.3 yaşam döngüsünü (tanımlama, gözden geçirme ve onay, dağıtım ve erişim, sürüm kontrolü, saklama ve elden çıkarma) kayıtla kanıtlar ve süreç kataloğuna bağlanır. Yeni bağımlılık yok.

## K-041 Veri yönetişimi tanımları: kritiklik seviyeleri, gizlilik sınıfı tanımları, kayıt düzeyinde terim bağı, kural–terim ve göstergeler
**Bağlam.** Gökhan Bey GRC geri bildiriminde (3) iş sözlüğünün sistem, tablo, kolon ve gerektiğinde **satır** düzeyinde ilişkilendirilmesini ("tablodaki her bir kayıt"), kritiklik seviyesi tanımlarının sözlükte yer alıp politika ve prosedürlerle uyumlu ve **düzenlenebilir** olmasını, kalite kurallarının hangi terim için geçerli olduğunun tanımlanmasını ve panelde kataloglanma ile sözlükle ilişkilendirilme oranı göstergelerini istedi. Önceki modelde terimde yalnızca "kritik" onay kutusu vardı; kural kolona bağlıydı; panelde göstergeler hedefsiz ve geçmişsizdi.
**Karar.** (1) **Kritiklik seviyeleri** `data_criticality_levels`: ad (tekil), sıra (1 en yüksek), tanım, ölçüt, gereklilikler, kritik veri öğesi (CDE) mi, kalite kuralı zorunlu mu, gözden geçirme süresi (ay), dayanak doküman, aktif; yazma Yöneticide. Kurulumda tablo boşsa DAMA-DMBOK ve BCBS 239 ilkelerine göre dört seviye önerilir (Kritik: CDE + kural + 12 ay; Yüksek: kural + 12 ay; Orta: 24 ay; Düşük: 36 ay). Terimde `criticality_id`; `is_critical` seviyeden türetilir ve seviyenin CDE ayarı değişince o seviyedeki terimler güncellenir. Kullanılan seviye pasifleşmez. Terim onayında sonraki gözden geçirme tarihi seviyenin süresinden önerilir. Eski "kritik" işaretli terimler kurulumda en üst seviyeye taşınır. (2) **Gizlilik sınıfı tanımları** `data_classification_levels`: dört sabit sınıfın (genel, iç, gizli, kısıtlı) tanımı, örnekleri, koruma kuralları ve dayanak dokümanı; sınıf kodu değişmez, yalnızca metin ve doküman düzenlenir. (3) **Kayıt (satır) düzeyinde bağ** `term_record_sets` (TKB-): terim + tablo + en çok üç koşul (şunlardan biri, şunlardan biri değil, arasında, şununla başlar, boş, dolu; VE ile). Koşullar sunucuda doğrulanır ve okunur özete çevrilir; ön izleme kaynağın lehçesinde (`dq_sql`) çalıştırılabilir SQL üretir. **Platform kayıtları okumaz**; yalnızca tanımı saklar. Tablo değiştirilemez, kullanım dışı terime ve kaldırılmış tabloya bağ kurulamaz, aynı tanım iki kez etkin olamaz; kolonu kaldırılmış küme sağlık kontrolüne "kopuk" düşer. **Kod tablosu eşleme**: `değer;terim` satırlarından (terim kodu, adı veya kısaltması) tek koşullu kümeler üretilir, aynı terim ve kolondaki kümeye eklenir; önce ön izleme. Birim kapsamı tablonun biriminden gelir. (4) **Kural–terim**: `dq_rules.term_id`; kolonun tek terimi varsa yeni kural ona bağlanır. Terim ekranında kalite paneli bağlı kolonlardan hangilerinin kuralla korunduğunu gösterir ve terime uygun şablonla (VKN, T.C. kimlik, e-posta, telefon biçimi; yoksa zorunluluk) korunmayan kolonlara kural önerir. (5) **Göstergeler**: CMDB'ye göre katalogdaki sistemler, kataloglanmış veri kümeleri (iş adı/açıklama + sahip + sınıf), sözlükle ilişkili veri kümeleri (tablo, kolon veya kayıt kümesi düzeyinde onaylı terim), sözlüğe bağlı ve tanımlı kolonlar, sahibi belli veri kümeleri, kalite kuralı olan kritik terimler, onaylı terimler. Hedefler politika `datagov.kpi_targets`, kataloglanmada sayılan CMDB sınıfları `datagov.catalog_ci_classes`. Günün ilk ölçümü değiştirilemez `datagov_kpi_snapshots` kaydına yazılır (panel açıldığında ve günlük hatırlatıcıda); eğilim ve 30 günlük değişim buradan çizilir. (6) Sağlık kontrolleri: kalite kuralı olmayan kritik terimler, veri yöneticisi olmayan CDE terimleri, kopuk kayıt kümeleri.
**Sonuç.** Sözlük; sistem, tablo, kolon ve kayıt düzeyinde bağlanır, kritiklik tanımı kurumun politikasına dayanır ve terimden kurala, kuraldan göstergeye izlenebilir. "Veri kümesi" katalogdaki tablo, görünüm veya varlık anlamında kullanılır. Yeni bağımlılık yok.

## K-042 Politika istisnası tasarımı ve platform erişim gözden geçirmesi
**Bağlam.** Gökhan Bey GRC geri bildiriminde politika istisnalarının amacının, tasarımının ve işleyişinin değerlendirilmesini, risk ve doküman ilişkisinin bağımsız seçiminin ve kullanım amacının netleşmesini; uygulamanın kendi erişim gözden geçirme fonksiyonunun genel erişim kontrollerinden ayrılıp yönetici panelinde konumlanmasını istedi. Önceki modelde istisna aynı anda doküman, kontrol ve risk alanlarını serbestçe taşıyordu (hangisinden sapıldığı belirsizdi), riskle bağ isteğe bağlıydı, kapanış ve yenileme yoktu; platform kullanıcıları diğer sistemlerle aynı "Erişim Gözden Geçirmeleri" kampanyasına "portal kullanıcılarını yükle" ile alınıyordu ve kararlar platformda uygulanmıyordu.
**Karar.** (1) **İstisna tek gereksinimden sapmadır:** `subject_type` = kontrol / yükümlülük / politika-prosedür ve yalnızca o hedef alan dolu; diğerleri sunucuda temizlenir. Eski istemci tek hedef gönderirse tür ondan çıkarılır, birden çok hedef reddedilir. Var olan kayıtlarda tür kontrol > yükümlülük > doküman önceliğiyle göçle atanır (göç 5); veri silinmez. Konunun bağlı kayıtları (kontrolün dokümanları ve yükümlülükleri; yükümlülüğün veya dokümanın kontrolleri) istisna bağlamında hesaplanarak gösterilir, ayrıca seçilmez. (2) **Risk bağı tanımlıdır** (`risk_link`): mevcut riske bağla (risk seçimi zorunlu; onayda risk sahibine bildirim) / onayda risk kaydı açılsın / gerekmez. Onayda açılan risk: "İstisna: …", kategori uyum, kaynak `exception`, olasılık × etki risk düzeyinden (düşük 2×2, orta 3×3, yüksek 3×5, kritik 5×5), yanıt kabul, işleme = telafi edici önlemler, gözden geçirme tarihi = istisna bitişi, `origin_ref = exception:<id>`. **Yüksek ve kritik istisna risk kaydı olmadan açılamaz** ve telafi edici önlem zorunludur. Risk modülü kapalıysa "onayda risk açılsın" onaylanamaz. (3) **Telafi edici kontrol** isteğe bağlı olarak kütüphanedeki bir kontrole bağlanır (konu kontrolden farklı olmalı); son sonucu başarısızsa izleme listesine düşer. (4) **Yaşam döngüsü:** talep edildi → onaylandı / reddedildi → süresi doldu (sistem) / kapatıldı (uyum sağlandı; sahip veya Yönetici) / geri alındı (Yönetici). Kapanış ve sona erme `closed_at` tutar ve risk sahibini bilgilendirir. Talep eden ve sahip onaylayamaz; bitişi geçmiş istisna onaylanmaz; karar verilmiş istisna değişmez. (5) **Yenileme** yeni talep olarak açılır (`renewal_of`): önceki onaylı veya süresi dolmuş olmalı, aynı konu, açık ikinci yenileme olamaz, zincir en çok `exceptions.max_renewals` (2) halka. Süre sınırı `exceptions.max_days` (365, 1–1095), uyarı `exceptions.warning_days` (14). (6) **İzleme:** liste üstü şerit ve "İzlenecek istisnalar" (onay bekleyen, geçerli, yakında biten, yüksek/kritik, risksiz, telafi edici kontrolü başarısız, risk iştahı üstü, yenilenmiş); risk kaydında "İstisnalar" sekmesi. (7) **Platform erişim gözden geçirmesi** Yönetim altında ayrı modüldür (`platform_access_reviews` PEG-, `platform_access_items`): Yönetici ve iç Denetçi görür, Yönetici başlatır ve uygular. Güncel erişim listesi her hesap için rol (yerel rol veya son Entra oturum rolü), birim, erişim süresi ve son girişten risk işaretleri hesaplar (süresi geçmiş ama aktif, rol yok, `platform_access.dormant_days` (90) gündür giriş yok, hiç giriş yok, geçici parola değiştirilmedi, birimsiz Birim Kullanıcısı, süresi yaklaşan, ayrıcalıklı, dış denetçi). Kapsam: tüm hesaplar / ayrıcalıklı (Yönetici, Tedarikçi Yöneticisi) / dış denetçi ve süreli hesaplar. Sıklık `platform_access.review_months` (6) ve `platform_access.privileged_review_months` (3); tüm hesaplar gözden geçirmesi ayrıcalıklıyı da karşılar; vadesi gelince Yöneticilere, son tarihi geçince gözden geçirene bildirim. Başlatınca kapsamdaki hesapların o anki erişimi donar; karar uygun / değiştir / devre dışı (son ikisi gerekçeli), kişi kendi hesabına karar veremez, işaretsiz hesaplar toplu onaylanabilir. Yönetici uygular: devre dışı hesabı kapatır ve oturumlarını siler; değişiklik kullanıcı formunda yapılıp not edilir; uygulanan karar değişmez. Tamamlanınca CSV sonuç kanıt olarak kaydedilir ve seçilen kontrole bağlanır. Genel "Erişim Gözden Geçirmeleri" diğer sistemler için kalır; platform kullanıcılarını oraya yükleme kaldırıldı. Platform erişim gözden geçirmeleri hesaplara bağlı olduğundan veri taşıma dökümüne girmez (K-037 hesapları taşımaz); sonuç dosyası kanıt olarak taşınır.
**Sonuç.** İstisnanın neyden sapma olduğu, riskinin nerede izlendiği ve nasıl sona erdiği kayıtla bellidir; platformun kendi erişimi ISO/IEC 27001 A.5.18 beklentisine uygun dönemsel, kanıtlı ve uygulanmış biçimde gözden geçirilir. Yeni bağımlılık yok.

## K-043 Görünürlük: madde ilişkisinin etkisi, ilişki türleri rehberi, uyum izlenebilirliği, veri kümesi ve rol tanımları
**Bağlam.** GRC geri bildiriminin 1.1–1.3 ve 3.1–3.2 maddeleri işlevin var olduğu ama görünmediği yerleri gösterdi. Madde ilişkileri bulgu etkisini ve entegre denetimi besliyor, ama madde ekranı bunu anlatmıyordu. İlişki türleri için yalnızca seçilen türe ait tek cümle vardı. Standart → madde → kontrol → kontrol hedefi → risk bilgisi dört ekrana dağılmıştı. Veri yönetişiminde "veri kümesi" kelimesi tutarlı kullanılmıyordu ve roller tek cümleyle anlatılıyordu.
**Karar.**
1. **İlişki türleri rehberi tek kaynaktan.** `grc_trace.RELATION_GUIDE` her tür için şunları tutar: anlamı, ne zaman seçileceği, örnek (madde numarası ve kısa Türkçe özet; standart metni değil), iki yönde bulgu etkisi ve entegre denetimde gruplanıp gruplanmadığı. Etki ve gruplama değerleri `IMPACT`, `INVERSE` ve `GROUPING`'den türetilir; metin hesapla ayrışamaz. Rehber üç yerden açılır: madde ekranındaki **Türler rehberi**, ilişki ekleme penceresindeki **Hangi türü seçmeliyim?** (seçilen tür tabloda vurgulanır) ve `GET /clause_links/guide`.
2. **İlişki başına etki.** Madde ekranındaki her ilişki şunları gösterir:
   - bu → karşı ve karşı → bu bulgu etkisi,
   - entegre denetimde aynı grup olup olmadığı,
   - dondurulmuş denetim planında iki maddenin birlikte bulunduğu denetim sayısı (yalnızca gruplanan türlerde),
   - karşı maddedeki açık bulgu sayısı (karşı maddeye bağlı bulgu veya yalnızca karşı maddeye eşli kontrole bağlı bulgu).
3. **İzlenebilirlik (`GET /standards/{id}/traceability`, `#/trace`).**
   - Standardın son düzey maddeleri belge sırasıyla listelenir; kardeşler konum, sonra doğal kod sırasıyla dizilir (5.2 < 5.10). Bölüm başlıkları satır değildir.
   - Her satır şu zinciri taşır: karşılayan kontroller ve son sonuçları → kontrol hedefleri → riskler (kontrole doğrudan veya hedef üzerinden; bağın kaynağı yazılır) → doküman → açık bulgu.
   - Boşluklar: kontrol yok, kontrol hedefi yok, risk bağı yok, test edilmemiş, son sonuç başarısız. Kapsam dışı madde boşluk sayılmaz.
   - Dışa aktarım CSV ve XLSX'tir; her madde × kontrol çifti bir satırdır; CSV hücreleri formül enjeksiyonuna karşı korunur.
   - Okuma için madde ve kontrol okuma yetkisi gerekir. Risk kaydını okuyamayan kullanıcıda risk sütunu gizlenir (`risks_hidden`). Dış denetçi yolu açılmadı.
4. **Veri kümesi ve roller.**
   - Katalogdaki tablo, görünüm ve rapor "veri kümesi" diye anılır (katalog, veri kümesi ekranı, Sahiplik Matrisi).
   - Sahiplik Matrisi'nin üstündeki **Veri kümesi nedir, kim neden sorumludur?** bölümü üç rolü anlatır: veri sahibi (A), veri yöneticisi (R), teknik sorumlu (R). Her rol için kimin üstlendiği, görevleri ve devralma sırası yazar. Henüz atama yoksa bölüm açık gelir. Veri kümesi ekranındaki Sorumluluk paneli bu açıklamaya bağlanır.
**Sonuç.** İlişkinin neden kurulduğu ve neyi etkilediği madde ekranında, bir standardın kontrol–hedef–risk kapsamı ve boşlukları tek ekranda ve tek dosyada görünür. Veri yönetişimindeki terim ve sorumluluklar ekranda tanımlıdır. Yeni tablo veya bağımlılık yok.

## K-044 Firma modeli: bir tüzel kişi, birden çok ilişki türü
**Bağlam.** GRC geri bildiriminin 4. bölümü ("Tedarikçi yerine firma; aynı firmayla birden çok ilişki türü"). Tedarikçiler ve Şirketler ayrı kayıtlardı. Hem tedarikçi hem müşteri olan kurum iki kez giriliyordu. İş ortağı, bayi, danışman, belgelendirme kuruluşu gibi ilişkiler kaydedilemiyordu. Tedarikçi kaydına bağlı 22 tablo vardı (angajman, sözleşme, risk, BİA, KVKK işleyen, CMDB, anket…); şirket kaydı da K-018 gereği risk, BİA ve CMDB kapsamıydı.
**Karar.**
1. **Firma ana kaydı.**
   - `tdr_suppliers` firma ana kaydıdır; ekranda "Firmalar", ayrıntıda "Firma 360".
   - Tablo ve `/suppliers` uç noktası adını korur. Böylece 22 tablonun bağı, MCP sözleşmesi, içe aktarım ve dış entegrasyonlar değişmez; fiziksel ad değişikliği riskine değmez.
   - Yeni firmalar `FRM-` koduyla açılır. Geçişten önceki `TED-` kodları dış sistemlerde ve belgelerde kullanılıyor olabileceği için değişmez (K-017: kod değişmez).
2. **İlişki kaydı.**
   - `tdr_firm_relations` alanları: firma, tür, durum, sahip, başlangıç/bitiş, açıklama. Bir firmada her türden bir satır olur.
   - Türler: tedarikçi, müşteri, iş ortağı, bayi/distribütör, danışman, belgelendirme kuruluşu, bağımsız denetçi, düzenleyici/denetleyici kurum, grup şirketi, diğer.
   - "Diğer" türünde açıklama zorunludur.
   - Satır silinmez, sona erdirilir; bitiş tarihi boşsa bugün yazılır. Firma ve tür sonradan değiştirilemez.
   - `suppliers.relation_kinds` sona ermemiş türlerin sunucuda tutulan özetidir (liste rozetleri ve `?relation=` süzgeci); API ile yazılamaz.
3. **Tedarikçi ilişkisi.**
   - Tedarikçi durumu, kritiklik ve segment tedarikçi ilişkisinin özelliğidir ve firma kaydında kalır. Böylece yaşam döngüsü iş akışı ve 30'dan fazla sorgu değişmez.
   - İlişki satırının durumu yaşam döngüsünden türetilir: aday, aktif, askıda ve çıkış sürecinde → sürüyor; sonlandırıldı → sona erdi. Elle değiştirilemez.
   - Tedarikçiye özgü sayımlar yalnızca tedarikçi ilişkisi olan firmaları kapsar (`firms.supplier_only`): pano, değerlendirme takvimi, otomatik kontroller, "tüm kritik tedarikçiler" anket hedefi.
   - Angajman yalnızca tedarikçi ilişkisi olan firmaya açılır (sunucu kuralı).
   - Arayüzde angajman, performans, anket hedefi, BİA bağımlılığı ve kaynak bulma seçicileri yalnızca tedarikçileri listeler. Sözleşme, risk, denetim ve KVKK işleyen her firmaya bağlanabilir.
4. **Aynı kurum iki kez girilmez.**
   - Vergi numarası tekildir.
   - Vergi numarası boş olan kayıtta aynı ad (Türkçe harf katlamalı) başka firmada olamaz; ileti var olan firmanın kodunu verir.
   - Farklı vergi numaralı aynı adlı iki kurum ayrı kaydedilebilir.
5. **Şirket bağı (K-018 korunur).**
   - Şirket, risk, BİA ve CMDB kapsamıdır; `companies.firm_id` ile firmaya bağlanır.
   - Müşteri şirketi firma seçilmeden açılırsa önce aynı vergi numaralı firma aranır, sonra aynı adlı tek firma. Bulunamazsa firma açılır ve müşteri ilişkisi eklenir.
   - Firmaya bağlanan kendi grup şirketimiz "grup şirketi" ilişkisini alır.
   - Bir firma tek şirkete bağlanır.
6. **Kanca.** `Resource.after_insert` her ekleme yolunda (API, içe aktarım, demo, göç) aynı işlem içinde çalışır. Firmanın ilk ilişkileri buradan açılır. `relation_kinds` verilmeyen eski istemci tedarikçi açar.
7. **Göç 6.**
   - İlişkisi olmayan her firmaya yaşam döngüsünden tedarikçi ilişkisi eklenir; başlangıç tarihi kayıt tarihidir, sonlandırılmışta bitiş tarihi göç günüdür.
   - Her bağsız müşteri şirketi firmaya bağlanır (vergi numarası veya ad eşleşmesiyle; yoksa yeni firma).
   - Kendi şirketimiz yalnızca vergi numarası eşleşirse bağlanır.
   - Veri silinmez; ikinci çalıştırma bir şey değiştirmez.
**Sonuç.** Bir kurumla tüm ilişkiler, riskler, sözleşmeler ve geçmiş tek kayıtta görünür. Belgelendirme kuruluşu, bağımsız denetçi, düzenleyici, iş ortağı ve bayi kaydedilebilir. Tedarikçi süreçleri (değerlendirme, anket, SLA, otomatik kontroller) yalnızca tedarikçileri kapsamaya devam eder. Yeni bağımlılık yok.
**Açık nokta.** Sertifika ve denetim kayıtlarındaki belgelendirme kuruluşu ve dış denetçi şimdilik metin alanıdır. Firma kaydına bağlanması, ilgili ekranların kullanım geri bildiriminden sonra değerlendirilecektir.

## K-045 Yetki ve veri görünürlüğü: aynı kural her yolda (analiz Ö1)
**Bağlam.** Süreç analizi (docs/analiz, Bölüm 11 Ö1) liste ve kayıt ekranında uygulanan görünürlük kurallarının genel arama, dışa aktarma, bağlam uçları ve zamanlanmış işlerde atlandığı yerleri buldu.
**Karar.**
1. **Tek görünürlük kuralı.** `Resource.row_filter` ve `Resource.can_read` her okuma yolunda uygulanır: liste ve kayıt uçları, genel arama (`/search`), tek kaynak ve toplu dışa aktarma, test sonucu bağlam ucu. Toplu dışa aktarma ve aktarım kataloğu, kullanıcının okuyamadığı kaynağı içermez.
2. **İçe aktarma hedefin yazma yetkisini ister.** Aktarım ekranı yönetim seviyesi ister; ayrıca hedef kaynağın yazma kuralı uygulanır (ör. birimleri yalnızca Yönetici yazar).
3. **Tekrar koruması bir önbellektir, iz değildir.** `tdr_idempotency` değiştirilemez kayıt olmaktan çıkar (göç 7 eski satırları ve tetikleyiciyi kaldırır). Satır isteği yapan kimliğe bağlıdır; başka kullanıcı aynı anahtarı kullanırsa 409 döner. Kayıt 24 saat geçerlidir. Geçici parola, anahtar ve benzeri gizli alanlar saklanmaz; tekrar yanıtında `secrets_withheld` işareti döner. İşlemin kendisi denetim izinde kalır.
4. **Sunucuda kalan alan.** `Resource(private=...)` alanı API yanıtı, meta veri, dışa aktarma, filtre ve sıralamada yer almaz. İlk kullanım anket kampanyasının tuzudur.
5. **Anonim anket.** En az yanıt eşiği kampanya toplamına, her hedefe ve her soruya uygulanır; açılmış kampanyada eşik yalnızca artırılır. Anonim kampanyada yanıt ve davetin yanıt zamanı güne yuvarlanır. Şablonda serbest metin sorusu varsa kampanya ekranında uyarı çıkar.
6. **Dış denetçi yalnızca Denetçi rolündedir.** İşaret başka role verilemez; işaretli hesabın rolü değiştirilemez. Oturumda ve zamanlanmış işlerde rol Denetçi değilse hesap geçersiz sayılır.
7. **Oturum ve zamanlanmış iş aynı kimliği kurar** (`auth.principal_of`): rol (Entra'da son oturumdaki uygulama rolü), birim kapsamı, erişim süresi ve dış denetçi kapsamı. Sabah özeti süresi dolmuş veya rolsüz hesaba gitmez.
8. **Gösterge kalemleri okuma yetkisine göre.** Mevzuat boşluk analizinde ihlal, başvuru, faaliyet ve tablo kalemleri okuyucunun ilgili kaynaktaki okuma yetkisine göre süzülür; yetkisiz okuyucu yalnızca sayıyı görür.
9. **Korunan doküman listeleri.** Doküman dosyası ve revizyon listeleri, korunan gizlilik düzeyindeki (`documents.protected_levels`) dokümanları yalnızca Yöneticiye ve iç Denetçiye gösterir; diğer kullanıcılar dosyaya doküman kartından erişim kuralıyla ulaşır.
10. **CSV formül koruması her dışa aktarımda.** Dışa verilen CSV'ler ortak `files.SafeCsv` yazıcısını kullanır (K-043'teki kural genelleşir).
11. **Kayıp olayı birim kapsamı.** Olayın birimi; yoksa bağlı riskin kapsamı; o da yoksa sürecin birimi. Birim Kullanıcısı birimsiz olay açamaz.
**Sonuç.** Bir kullanıcı bir kaydı listede göremiyorsa arama, dışa aktarma, bağlam ucu ve e-posta özetinde de göremez. Yeni bağımlılık yok.

## K-046 Atanan kişi işlemleri en az Yazma seviyesi ister
**Bağlam.** RCSA yanıtı ve veri talebi kararı/uygulaması "adı yazılı kişi" kuralıyla çalışıyordu; sistem rolü denetlenmediğinden Görüntüleyici veya Denetçi rolündeki kişi adı yazılıysa kayıt değiştirebiliyordu (analiz RSK-AN-37, KVY-AN-15).
**Karar.** Atanan kişi kuralı rol denetiminin yerine geçmez, ona eklenir. RCSA yanıtı, veri talebinin onayı, reddi, uygulanması, iptali ve kolon seçimi en az Yazma seviyesi (Birim Kullanıcısı ve üstü) ister. Görüntüleyici salt okurdur; Denetçi bağımsızlık gereği birinci hat işlemi yapmaz. Bu işler İşlerim ve sabah özetinde yalnızca yapabilecek kişiye listelenir.
**Sonuç.** RCSA kampanyasında risk veya kontrol sahibi Görüntüleyici rolündeyse yanıt veremez; sahibin rolü yükseltilir veya sahip değiştirilir.

## K-047 Görev ayrılığı ve onay: tek kişi aşamaz (analiz Ö2)
**Bağlam.** Analizin Ö2 grubu, onay ve dört göz kurallarının tek kişi tarafından aşılabildiği 14 noktayı listeledi. Örnekler: denetim planının durumu düzenleme ekranından değişebiliyordu; iştah üstü risk tek kişiyle kapanabiliyordu; kontrol sahibi kendi icrasını onaylayabiliyordu; kontrolü işleten kişi testini de kaydedebiliyordu; Yönetici kendi rolünü değiştirebiliyordu; yapay zekâ sınıflandırması onaysız tamamlanıyordu (DNT-AN-01/02/16, RSK-AN-22/23, KNT-AN-09/10/17, VY-AN-13/14, PLT-AN-08/09, KVY-AN-29/37).
**Karar.**
1. Durum alanları yalnızca iş akışı uçlarından değişir. Yıllık denetim planı onay ve "Planı kapat" uçlarıyla ilerler. Onaylı planda yalnızca not ve kalem durumu değişir; kapanmış plan donar. Denetimi açılmış kalem ertelenmez.
2. Onaylayan; hazırlayan, son düzenleyen, gönderen ve teslim eden kişiden farklıdır. Bu kural kanıt talebi incelemesi, VKED ve yapay zekâ sınıflandırması için geçerlidir. Sistem bu kişileri salt okunur alanlara kendisi yazar.
3. Politikadaki kritiklik düzeyinde (`control_task.four_eyes_criticality`, varsayılan kritik ve yüksek) kontrol icrası her zaman ikinci kişinin onayına gider. Onaylayan; görevin onaylayıcısı, yoksa kontrol sahibidir; icrayı yapan kişi olamaz. İkinci kişi yoksa onay Yöneticiye düşer. Yönetici atanmış onaylayıcının yerine karar verirse gerekçe yazar ve kayıt "vekâleten" işaretlenir. Sağlık kontrolü, ikinci gözü tanımlı olmayan kontrolleri listeler.
4. Kontrolün sahibi, uygulayıcısı veya örneklemdeki icrayı yapan ya da onaylayan kişi o kontrolün testini elle kaydedemez (`control_test.independence`, varsayılan açık).
5. Risk iştahı eşiği kategori beyanından veya `risk.default_appetite` politikasından gelir; yalnızca Yönetici değiştirir. İştah üstündeki riskin kapanışı, değerlendirmeyi yapandan farklı bir Yöneticinin onayını ve listeden seçilen bir kapanış nedenini ister.
6. Terim onayı ve kullanım dışı bırakma en az Yazma seviyesi ister. Onaylı terimin sahibini yalnızca mevcut sahip devreder veya veri yönetişimi yöneticisi atar.
7. Kullanıcı yönetimi:
   - Yönetici kendi rolünü değiştiremez.
   - Son etkin Yöneticinin rolü düşürülemez ve hesabı kapatılamaz.
   - Ayrıcalıklı rol (Yönetici, Tedarikçi Yöneticisi) verildiğinde diğer Yöneticilere bildirim gider.
   - Devre dışı hesaba parola verilmez. Yeniden etkinleştirme ayrı, gerekçeli bir işlemdir ve gerekçe denetim izine yazılır.
8. Yapay zekâ sınıflandırması `ai.classification_approval` politikasına göre uyum onayına gider. Varsayılan: Ek III alanı veya md. 6(3) istisnası seçilip yüksek risk dışında çıkan sonuç. Onayı sınıflandıran dışındaki yönetim yetkili kullanıcı verir. İade edilen sınıf "Belirlenmedi"ye döner. Sınıflandırma geçmişi değiştirilemez kayıttır (`ai_classifications`).
**Sonuç.**
- Küçük ekiplerde bu kurallar daha çok Yönetici onayı demektir.
- Dört gözün kapsamı, test bağımsızlığı ve yapay zekâ onay kapsamı politikadan düzenlenir. Gevşetme, bilinçli bir kurum kararıyla yapılmalıdır.
- Mevcut kayıtlar değişmez; kurallar yeni işlemlere uygulanır.

## K-048 Kayıt bütünlüğü: sonuçlanan kayıt değişmez, düzeltme izli, gösterge kurala göre (analiz Ö3)
**Bağlam.** Analizin Ö3 grubu, sonuçlanmış kaydın sessizce değişebildiği, izin eksik kaldığı veya bir göstergenin kurala aykırı biçimde iyileşebildiği 16 noktayı listeledi. Örnekler: sonuçlandırılmış denetimin sonucu ve görüşü değişebiliyordu; rapor her açılışta canlı hesaplanıyordu; yüksek önemdeki bulgu DÖF'süz kapanabiliyordu; görev iptali zamanında icra oranını iyileştiriyordu; kapanmış KVKK başvurusu ve ihlal kaydı değişebiliyordu; kapatılmış risk yeni sinyalde yeniden kullanılıyordu; giriş ve çıkış izde yoktu (PLT-AN-01/17, DNT-AN-08/24/35, KNT-AN-11/12, BCM-AN-20, KVY-AN-12/20/25, PRF-AN-11, SDV-AN-14, RSK-AN-13/19, SDV-AN-38).
**Karar.**
1. **Denetim izi.** Başarılı ve başarısız giriş (bilinmeyen kullanıcı adı dahil) ve çıkış izde tutulur. Genel güncellemede ve kullanıcı değişikliğinde değişen alanların önceki değerleri de yazılır (`önceki` / `yeni`).
2. **Sonuçlanmış kaydın veritabanı kilidi.** `Resource.locked_when` koşulu sağlanan satırı güncelleme ve silmeye karşı tetikleyiciyle kilitler. Kilit kullanıcı yolunu, sistem yolunu ve doğrudan veritabanı erişimini kapsar. Kapsam:
   - tamamlanmış veya iptal edilmiş imha çalıştırması ve kalemleri;
   - yanıtlanmış veya reddedilmiş ilgili kişi başvurusu;
   - kapatılmış kişisel veri ihlali;
   - tamamlanmış performans değerlendirmesi ve puanları.
   Yeni bilgi yeni kayıtla girilir.
3. **Denetim.**
   - Sonuçlandırılmış denetimde (tamamlandı / kapandı) içerik alanları genel düzenlemeyle değişmez.
   - Hata, **Düzeltme kaydet** ile düzeltilir. Düzeltilebilecek alanlar sabittir: ad, amaç, gerçekleşen tarihler, kişiler, sonuç, görüş, yönetici özeti. Gerekçe en az 20 karakterdir. Önceki ve yeni değerler değişmez `audit_corrections` kaydına yazılır.
   - Rapor, denetim ilk kez sonuçlandığında ve her düzeltmede yeni sürüm olarak saklanır (`audit_report_versions`). Her sürümün içeriği SHA-256 özetiyle mühürlenir. Ekran özetin tutup tutmadığını gösterir. Eski sürümler seçilerek görülür.
   - Açık denetimin raporu canlı taslaktır ve bunu dipnotta söyler.
4. **DÖF'süz bulgu kapanışı.** `finding.closure_requires_action` politikasındaki önemde (varsayılan yüksek ve kritik) bulgu tamamlanmış bir DÖF olmadan ancak gerekçeyle kapanır. Gerekçe en az 20 karakterdir ve bulguda ayrı alanda saklanır. Bulgu yeniden açılınca gerekçe silinir.
5. **Kontrol görevi göstergeleri.** K-038'i netleştirir:
   - Zamanında icra, sunucunun kayıt zamanına (`submitted_at`) göre ölçülür. Kişinin beyan ettiği icra tarihi ayrı gösterilir.
   - Son tarihten sonra iptal edilen görev paydada "zamanında yapılmadı" sayılır. Son tarihten önce iptal edilen görev paydaya girmez.
   - İptal sayısı ve oranı ayrıca gösterilir.
6. **KVKK.**
   - Yasal süreyi belirleyen başvuru tarihi gerekçeyle (en az 10 karakter) değişir.
   - İhlalin tespit zamanını yalnızca Yönetici değiştirir; gerekçe en az 20 karakterdir.
   - Verilmiş bildirim kararı ancak yeni kararı açıklayan yeni gerekçeyle değişir.
   - Gerekçeler kayıtta saklanır.
7. **Risk.**
   - Değerlendirilmiş riskte olasılık veya etki değişirse risk "yeniden değerlendirilmeli" işaretlenir. İşaret yeni değerlendirmeyle kalkar. İşaretli risk İşlerim'de ve sağlık kontrolünde görünür.
   - Riskin kapanış zamanı (`closed_at`) tutulur.
   - Kapatılmış risk yeni sinyalde yeniden kullanılmaz:
     - Anket sinyali seçilirse yeni risk açılır.
     - CMDB kuralı kapanıştan sonra yeniden tetiklenirse yeni risk açılır ve CI'lar ona bağlanır. Kapanıştan önce tespit edilip süren maruziyet yeni risk açmaz; kapalı riskin CI bağları olduğu gibi kalır.
     - Yeni riskin köken başvurusu `köken#n` biçimindedir.
     - Eski riskin izine `RECUR` yazılır ve sahibine bildirim gider (`risk.signal_recurred`).
8. **İş sürekliliği.**
   - Tatbikatın hedef kurtarma süresi BİA'dan türetildiğinde "hedef aşıldıysa Başarılı olamaz" kuralı türetilen değerle denetlenir.
   - Gerçek olaydan oluşan tatbikat kaydı görevler bitse de hedef aşıldıysa "Kısmen başarılı" olur.
9. **Performans değerlendirmesi.**
   - Değerlendirme taslak açılır. Taslağı yalnızca değerlendiren (veya Yönetici) puanlar ve **Tamamla** ile kapatır; en az bir puan gerekir.
   - Tamamlanan değerlendirme ve puanları değişmez.
   - Düzeltme, aynı tedarikçinin tamamlanmış değerlendirmesinin yerine geçen yeni değerlendirmedir (`supersedes_id`). Gerekçe en az 20 karakterdir. Bir değerlendirmenin tek düzeltmesi olur.
   - Karne, değerlendirme takvimi ve kural kontrolü yalnızca tamamlanmış ve yerine yenisi geçmemiş değerlendirmeleri sayar.
   - Sütun eklenmeden önceki kayıtlar tamamlanmış sayılır.
10. **Doküman bağlantısı.**
    - Referans bağlantısı yürürlükteki içeriğin parçasıdır. Yayımlanmış dokümanda yalnızca yeni revizyonla değişir.
    - Revizyon kaydı bağlantıyı saklar.
    - Yürürlükteki dosya yalnızca son revizyondan alınır. Son revizyon yalnızca bağlantıyla yayımlandıysa kart bu bağlantıyı gösterir (SDV-AN-15).
**Sonuç.**
- Raporlar ve göstergeler, sonuçlandığı andaki kayda ve kurala dayanır. Sonradan yapılan her değişiklik gerekçeli, izli ve görünürdür.
- Mevcut kayıtlar değişmez. Kurallar yeni işlemlere uygulanır.
- Kilit tetikleyicileri `migrate.sync` ile kurulur. Yeni bağımlılık yok.

## K-049 İşletim ve süreklilik: zamanlanmış işler görünür, yedek sunucu dışında ve denenmiş (analiz Ö4)
**Bağlam.** Analizin Ö4 grubu, sessiz kalan işletim açıklarını listeledi (PLT-AN-45, PLT-AN-47, PLT-AN-26, DNT-AN-13, PLT-AN-04):
- Zamanlanmış işler (bildirim, özet, otomatik kontroller, CMDB, yedek) hata verince kimse fark etmiyordu. Sabah özeti kontrol sonuçlarından önce üretiliyordu.
- Yedek yalnızca aynı diskte duruyordu ve geri yükleme hiç denenmiyordu.
- Kanal kapalıyken oluşan bildirim iz bırakmadan kayboluyordu.
- Rol alıcıları (ör. çalışma kâğıdını gözden geçirecek Denetçiler) yalnızca yerel rol tablosundan okunuyordu; Entra modunda alıcısız kalıyordu.
- Geçici parolanın süresi yoktu.

**Karar.**
1. **Çalışma kaydı.**
   - Her zamanlanmış iş çalışmasını değişmez `job_runs` kaydına yazar: başlangıç, bitiş, durum (`ok`, `failed`, `skipped`), özet, hata.
   - Python işleri `tedarik.jobs.run` ile sarılır. Beklenmedik hatada işin yarım kalan işlemi geri alınır, hata ayrı bağlantıda kaydedilir. "Sonuç hatalı" (`jobs.Failed`) durumunda yapılan değişiklikler (ör. senkronun kendi hata kaydı, deneme sayıları) korunur.
   - Kabuk betikleri (yedek, sunucu dışı kopya, geri yükleme denemesi) sonucunu `python -m tedarik.jobs note` ile yazar.
   - Hata veren iş Yöneticilere `job.failed` bildirimi gönderir (saat başına bir).
2. **Görünürlük.**
   - **Yönetim → Zamanlanmış İşler** ekranı her işin son durumunu gösterir: çalışıyor, hata verdi, gecikti, hiç çalışmadı, atlandı, izlenmiyor.
   - Gecikme eşiği `jobs.max_age_hours` politikasındadır (iş → saat; 0 izlemez).
   - Hata veren, geciken veya hiç çalışmamış iş sağlık kontrolünde yüksek önemde görünür (`jobs_late_or_failed`).
   - `python -m tedarik.jobs status` aynı durumu komut satırında verir; sorunda çıkış kodu 1'dir (dış izleme için).
3. **Sıra.** CMDB 06:53 → otomatik kontroller 07:13 → hatırlatma ve özet 07:41 (TSİ). Özet o sabahın sonuçlarını içerir.
4. **Şifreli sunucu dışı kopya.**
   - Yedekten sonra yedek, SHA-256 özeti ve uygulamanın sır anahtarı (`app_secret_key`) tek pakette CMS (AES-256) ile kurumun sertifikasına şifrelenir ve `scp` ile başka sunucuya gönderilir.
   - Sunucuda yalnızca açık anahtar durur. Paketi yalnızca kurumun özel anahtarı açar; sunucu ele geçirilse bile kopyalar okunamaz.
   - Hedefin sunucu kimliği sabittir (`known_hosts`, `StrictHostKeyChecking=yes`).
   - Yapılandırılmamışsa iş "atlandı" kaydı yazar. Kopyanın hatası yerel yedeği ve kurulumu durdurmaz; iş kaydında ve bildirimde görünür.
5. **Geri yükleme denemesi.**
   - Ayda bir (ve istenirse kurulumdan sonra) en son yedek, özeti doğrulanıp ağa bağlı olmayan geçici bir PostgreSQL konteynerine yüklenir.
   - Tablo, iz, firma ve kullanıcı sayıları okunur, konteyner ve verisi silinir. Canlı veritabanına dokunulmaz.
   - Sonuç `restore.test` iş kaydıdır.
6. **Kapalı kanal.** Olay anında kanalı kapalı olan bildirim kutuya "atlandı — kanal kapalı" olarak yazılır. Kanal açıldıktan sonra aynı olay yeniden oluşursa normal kuyruğa girer (ayrı tekilleştirme anahtarı).
7. **Rol alıcıları.**
   - Bildirim alıcısı olan rol sahipleri `auth.role_holders` ile belirlenir. Kaynak, kullanıcının giriş rolünün kaynağıdır: yerel hesapta rol tablosu, Entra hesabında son oturumun uygulama rolü.
   - Devre dışı ve erişim süresi geçmiş hesaplar alıcı olmaz. Dış denetçi yalnızca açıkça istenen yerde (platform erişim gözden geçirmesi) sayılır.
8. **Geçici parola süresi.**
   - Yöneticinin veya kurulum komutunun verdiği geçici parola `auth.temp_password_hours` (varsayılan 72, en çok 720) saat geçerlidir. Süresi dolan geçici parolayla giriş reddedilir ve izde nedeniyle görünür.
   - Yeni geçici parola süreyi baştan başlatır. Parola değişince süre kaydı kapanır.
   - Bu karardan önce verilmiş geçici parolaların süresi yoktur (kayıt yok); kullanıcı listesinde "süresiz geçici parola" olarak işaretlenir. Demo hesapları süresizdir.
9. **Parola geçmişi.**
   - Yeni parola son `auth.password_history` (varsayılan 5, şimdiki dahil) paroladan biri olamaz. Önceki parolaların yalnızca özetleri (PBKDF2) tutulur; fazlası silinir.
   - Geçici parolalar geçmişe girmez. Yönetici parolayı sıfırlarsa kullanıcının bıraktığı parola geçmişe girer; kullanıcı aynı parolaya dönemez.
   - Parola geçmişi, geçici parola kayıtları ve iş geçmişi veri taşımaya (K-037) girmez.
   - Sızmış parola listesi denetimi kapsam dışıdır: liste dış kaynak ve düzenli güncelleme ister; kurumsal girişte (Entra) parola politikası Entra'dadır.

**Sonuç.**
- Arka planda çalışan her iş izlenir; sessiz hata kalmaz.
- Yedeğin sunucu dışı şifreli kopyası ve düzenli geri yükleme kanıtı vardır.
- Yeni bağımlılık yok: şifreleme sunucudaki `openssl`, gönderim `scp` ile yapılır.

## K-050 Kişi alanları kullanıcıya bağlıdır (analiz Ö5)
**Bağlam.** Analizin Ö5 grubu (PLT-AN-42, RSK-AN-08, VY-AN-07, FRM-AN-27):
- Sahip, sorumlu, gözden geçiren gibi alanlar serbest metindi. İşlerim, kontrol görevleri, dokümanlar ve veri yönetişimi bu metni kullanıcı adıyla **veya görünen adla** eşleştiriyordu. Aynı görünen addaki iki kişi birbirinin işini görüyordu; görünen ad değişince iş kişiden kopuyordu.
- Ekip adı veya ayrılmış kişinin adı yazılmış kayıt kimsenin listesine düşmüyor, hatırlatma kimseye gitmiyordu.
- CMDB kural risklerinin sahibi politika varsayılanı "Bilgi Güvenliği" metniydi.
- Angajmanın iş sahibince dönemsel gözden geçirilmesi yoktu.

**Karar.**
1. **Tek kayıt.**
   - `tedarik/people.py` kişi alanlarını kaynak bazında listeler (`FIELDS`). `Resource.people` bu listeden gelir; arayüz alan listesini meta veriden alır.
   - Değer platform kullanıcısının **kullanıcı adıdır**.
2. **Yazarken doğrulama.**
   - `crud.insert` ve `crud.update`, doğrulamadan sonra ve `before_save` kancasından önce `people.normalize` çağırır.
   - Değer şu sırayla kullanıcı adına çevrilir:
     - kullanıcı adı aynen;
     - görünen ad veya kullanıcı adı (`tdr_fold` ile büyük/küçük harf ve Türkçe harf farkı gözetmeden) tek bir etkin kullanıcıyla eşleşirse o kullanıcı.
   - Eşleşmeyen, birden çok kullanıcıyla eşleşen, devre dışı veya erişim süresi dolmuş kullanıcıyı gösteren değer reddedilir. Bu ret, kişinin oturumla veya API/MCP anahtarıyla yaptığı işlemde ve `people.require_user` politikası (varsayılan `true`) açıkken uygulanır.
   - Sistem yolları reddetmez, yalnızca çevirebildiğini çevirir. Bu yollar: demo, veri taşıma, otomatik kurallar, toplayıcı ve yalnızca yerelde açılan geliştirici kimliği. Çevrilemeyen değer sağlık kontrolünde görünür.
   - Kayıt başka bir alanı için düzenlenirken değişmeyen eski değer yeniden denetlenmez.
   - Özel uç noktalar `people.require` kullanır: kontrol görevi devri ve olayla başlatma, mevzuat değerlendirmesi sorumlusu.
3. **Eşleştirme yalnızca kullanıcı adıyla.**
   - Şu ekranlar görünen adı eşleştirmez: İşlerim, kontrol görevleri, dokümanlar, veri yönetişimi ve RCSA yanıtlayıcısı.
   - Eski metin için görev ayrılığı karşılaştırması tek bir etkin kullanıcıya çevrilebilen görünen adı tanımaya devam eder. Böylece daha temkinli davranır.
4. **Göç.**
   - `people.migrate` uygulama açılışında ve demo yüklemesinde eski metinleri eşler. Görünen adı tek bir kullanıcıyla (etkin veya pasif) eşleşen değer kullanıcı adına çevrilir. Belirsiz ve eşleşmeyen değerler olduğu gibi kalır.
   - Değişmez kayıtlar ve `locked_when` ile kilitlenmiş satırlar değiştirilmez.
   - Değişiklik varsa tek bir denetim izi kaydı yazılır (`MIGRATE people`). Göç tekrar çalıştırılabilir.
5. **Sağlık kontrolü.** Yalnızca yönetim seviyesine iki madde eklenir. Maddeler kendi kaynağını taşır; okunamayan kaynak listelenmez.
   - `people_unlinked`: açık kayıtta kullanıcıya bağlı olmayan değer ve kullanıcı olmayan `cmdb.rules.risk_owner`.
   - `people_inactive`: devre dışı veya erişimi bitmiş kullanıcıya atanmış açık kayıt.
6. **Arayüz.**
   - `GET /people` (okuma seviyesi) kullanıcı adı, görünen ad ve etkinlik bilgisini verir.
   - Kişi alanında yalnızca etkin kullanıcılar önerilir.
   - Kayıtlarda ve listelerde görünen ad gösterilir; pasif hesabın yanında "(pasif)" yazar.
7. **CMDB.**
   - `cmdb.rules.risk_owner` varsayılanı boştur. Doludur ise etkin bir kullanıcı olmalıdır; politika kaydında veritabanına bakan doğrulayıcı (`POLICY_DB_RULES`) bunu denetler.
   - Kural riski açılırken sahip yoksa veya etkin değilse risk ilk etkin Yöneticiye atanır ve açıklamaya not düşülür.
8. **Angajman gözden geçirmesi (FRM-AN-27).**
   - `review_date`, `last_reviewed_at` ve `last_reviewed_by` alanları eklenir. Tarih açılışta kritikliğe göre verilir (`engagement.review_months`).
   - `POST /engagements/{id}/review` iş sahibi tarafından yapılır. Tedarikçi Yöneticisi veya Yönetici de yapabilir; bu durumda açıklama zorunludur ve birim kapsamı denetlenir. Gözden geçirme sonraki tarihi ileri alır ve denetim izine yazılır.
   - İşlerim, iş sahibine ve RACI "A" kişisine tarihe 30 gün kala veya bitişe 60 gün kala angajmanı gösterir.
9. **Kapsam dışı.** Şu alanlar kurum dışı kişi, rol veya dış sistem değeri tuttuğu için serbest metin kalır (`EXCLUDED`):
   - CMDB CI sahibi (ServiceNow);
   - erişim gözden geçirmesindeki dış sistem hesap sahibi;
   - anket yanıtlayıcısı;
   - süreklilik planı ve kriz adımı sorumlusu (rol);
   - denetimin baş denetçisi ve ekibi.

**Sonuç.**
- İş, görünen ad değişse de kişiden kopmaz; eş adlı kişiler birbirinin işini görmez.
- Ayrılan çalışanın üzerindeki açık işler listelenir.
- Ekip adıyla yazılmış sahiplik geçiş döneminde görünür kalır.
- Yeni bağımlılık yok.

## K-051 Platform ve firma kuralları: işaret doğrulanır, okuma yazmaz, kod kilitli (analiz Ö6)
**Bağlam.** Analizin Bölüm 01–02'sindeki açık [Risk] maddeleri (PLT-AN-12, PLT-AN-21, PLT-AN-38, PLT-AN-41, FRM-AN-06, FRM-AN-13, FRM-AN-25, FRM-AN-41):
- Platform erişim gözden geçirmesinde "değiştirilsin" kararı, hesapta hiçbir şey değişmeden "uygulandı" işaretlenebiliyordu.
- Politika parametresinin kodu değiştirilebiliyor, bilinmeyen kodla yeni parametre açılabiliyordu. Modüller parametreyi kodla okuduğu için değer sessizce varsayılana dönüyordu.
- İçe aktarımda düz sayı hem kayıt numarası hem kod olarak yorumlanıyordu; sayısal kodlu kayıt yanlış kayda bağlanabiliyordu.
- Kontrol görevleri İşlerim, Kontrol Görevleri ve kontrol ekranı açılırken üretiliyordu: okuma isteği veri yazıyordu.
- `core.default_company` doğrulanmıyordu; varsayılan şirket pasifleştirilebiliyor veya müşteriye çevrilebiliyordu.
- Aynı adlı iki firma eş zamanlı kayıtta mükerrer açılabiliyordu.
- Sona ermiş veya çıkış sürecindeki tedarikçiye yeni angajman açılabiliyordu.
- Kaynak bulmada ihtiyacı açan veya kazananı belirleyen kişi aynı süreci onaylayabiliyordu.

**Karar.**
1. **Erişim kararının uygulanması doğrulanır (PLT-AN-12).**
   - "Değiştirilsin" kalemi işaretlenirken platform hesabının şu anki durumu gözden geçirme başlangıcındaki görüntüyle karşılaştırılır: rol, birim, dış denetçi işareti, erişim sonu, hesap etkinliği.
   - Fark yoksa işaret 409 ile reddedilir. Değişiklik platform dışında (ör. Entra ID grubunda) yapıldıysa kullanıcı bunu açıkça belirtir (`outside`); kalem "doğrulanmadı" olarak kaydedilir.
   - Kalem `apply_changes` (bulunan farklar) ve `apply_verified` alanlarını taşır; ikisi denetim izine ve CSV dışa aktarımına yazılır.
2. **Parametre kodu kilitli (PLT-AN-21).**
   - Var olan parametrenin kodu değiştirilemez; arayüz kod alanını düzenleme formunda göstermez.
   - Yeni parametre yalnızca bilinen bir kodla açılır. Bilinen kodlar modüllerin `DEFAULT_POLICIES` tanımları, doğrulayıcı kayıtları (`POLICY_RULES`, `POLICY_DB_RULES`) ve `core.EXTRA_POLICY_CODES` listesidir.
3. **İçe aktarımda kayıt numarası `#12` biçimindedir (PLT-AN-38).**
   - Bağ sütununda düz değer önce kodla, sonra adla eşlenir. Kayıt numarasıyla eşleme yalnızca `#` önekiyle yapılır.
   - Dışa aktarımda kodu olmayan bağ `#12` biçiminde yazılır; böylece dışa aktarılan dosya yeniden içe aktarılabilir.
4. **Okuma veri yazmaz (PLT-AN-41).**
   - İşlerim, Kontrol Görevleri ve kontrol ayrıntısı görev üretmez.
   - Görevler zamanlanmış işte, **Görevleri şimdi üret** düğmesiyle ve kontrol kaydedildiğinde üretilir. Kontrol eklenince veya görev alanlarından biri (tetikleyici, başlangıç, süre, sıklık, etkinlik, icra biçimi, sahip, icracı) değişince yalnızca o kontrolün vadesi gelmiş görevi açılır.
   - Bunun için `Resource.after_update` kancası eklenir; `crud.update` güncellemeden sonra çağırır.
5. **Varsayılan şirket korunur (FRM-AN-06).**
   - `core.default_company` boş olabilir; doluysa etkin bir kendi şirketimizin kodu olmalıdır (`POLICY_DB_RULES`).
   - Parametrede gösterilen şirket pasifleştirilemez, müşteriye çevrilemez, kodu değiştirilemez; önce parametre başka şirkete alınır.
6. **Firma adı kilidi (FRM-AN-13).** Mükerrer ad denetimi `db.lock("firm-name")` altında yapılır; eş zamanlı iki kayıt aynı adı açamaz.
7. **Angajman yalnızca uygun durumdaki tedarikçiye (FRM-AN-25).**
   - Yeni angajman veya tedarikçisi değiştirilen angajman, firmanın tedarikçi durumu `engagement.supplier_statuses` parametresindeyse kaydedilir. Varsayılan: Aday, Aktif, Askıda.
   - Var olan angajmanın başka alanları düzenlenebilir; böylece çıkış sürecinde angajman kapatılabilir.
8. **Kaynak bulmada dört göz (FRM-AN-41).**
   - Onay geçişine `four_eyes` koruması eklenir: ihtiyacı açan kişi ve son "kazananı belirle" veya "mevcut tedarikçiyi seç" adımını yapan kişi onaylayamaz.
   - İş akışı korumaları artık işlemi yapan kişiyi (`principal`) alır.
   - Var olan `sourcing_default` sürümleri açılışta korumayla güncellenir. Rol ve Yetki Matrisi'nin görev ayrılığı bölümüne kural eklenir.

**Sonuç.**
- Gözden geçirme kanıtı, "değiştirildi" diyen işaretin gerçekten bir değişikliğe karşılık geldiğini gösterir.
- Parametre adı yanlışlıkla kopmaz; içe aktarım tek anlamlıdır.
- GET istekleri yan etki üretmez; görev üretimi denetim izinde iz bırakan yazma işlemlerine bağlıdır.
- Yeni bağımlılık yok.

## K-052 Performans ve anket kuralları: ölçüm düzeltmesi izli, kaynak sunucuda, koşul bütün, kampanya kendiliğinden kapanır (analiz Ö7)
**Bağlam.** Analizin Bölüm 03'ündeki açık [Risk] maddeleri (PRF-AN-02, 03, 07, 15, 20, 22, 25, 31, 37):
- SLA ölçümü her zaman güncellenebiliyordu. "Kaydeden" alanı son güncelleyenle değişiyor, MCP anahtarı `source=mcp` vererek elle girilmiş ölçümü değiştirebiliyordu.
- Kaynak (Elle, İçe aktarım, MCP) kullanıcı için doğrulanmıyordu; kullanıcı formda "MCP" seçebiliyordu.
- Performans olayında ve değerlendirmede seçilen angajmanın kayıttaki tedarikçiye ait olduğu denetlenmiyordu.
- `review.cadence_months`, `survey.cadence_months` ve `schedule.warning_days` parametrelerinin doğrulayıcısı yoktu; geçersiz değer takvimi sessizce boşaltıyordu.
- Anket koşulu sonra gelen soruya bağlanabiliyordu. Kaynak soru kaldırılabiliyor, kodu değiştirilebiliyordu. Yayımlamada koşul bütünlüğü sınanmıyordu.
- Kullanımdan kaldırma yalnızca API'deydi. Kaldırılmış şablona bağlı açık kampanya düzenlenemiyor, taslak kampanya ise açılabiliyordu; şablon ikinci kez "kaldırılabiliyordu".
- Kapanış tarihi geçen kampanya açık kalıyor, bekleyen davet İşlerim'de ve günlük özette görünmeye devam ediyordu.
- Sinyalden risk açılırken iştah istekte yoksa 9 gönderiliyordu: kategori iştah beyanı devre dışı kalıyor, Yönetici olmayan kullanıcı 403 alıyordu.
- Tek bir yanıt risk sinyali üretiyordu; açık kampanyanın ara sonucundan açılan risk bunu belirtmiyordu.

**Karar.**
1. **SLA ölçümü değiştirilmez, gerekçeyle düzeltilir (PRF-AN-02).**
   - `sla_measurements` kaynağında genel güncelleme yoktur (`api=("list","get","create")`).
   - Düzeltme `POST /sla_measurements/{id}/correct` ile yapılır: yeni değer, en az 20 karakter gerekçe, isteğe bağlı not. Değer aynıysa 409 döner.
   - "Karşılandı" yeniden hesaplanır. Eski ve yeni değer, hedef sonucu, eski ve yeni kaynak, gerekçe, düzelten ve zaman değişmez `sla_measurement_corrections` satırına yazılır. Ölçümde `corrected_by` ve `corrected_at` dolar; `recorded_by` korunur. Denetim izine `CORRECT` yazılır.
   - MCP anahtarı yalnızca `source=mcp` ölçümü düzeltir. Kişinin düzelttiği ölçümün kaynağı "Elle" olur; MCP o ölçümü artık değiştiremez.
2. **Kaynak sunucuda yazılır ve değişmez (PRF-AN-03).**
   - Kullanıcı oturumundaki yeni kayıtta kaynak "Elle" olur. Kullanıcı MCP veya İçe aktarım gönderirse kayıt reddedilir.
   - MCP anahtarı yalnızca `source=mcp` ile yazar ve yalnızca kendi yazdığı kaydı değiştirir. Ölçüm ve olay için dosya aktarımı yoktur; "İçe aktarım" kaynağını yalnızca sistem yolları (veri taşıma, demo) yazar.
   - Var olan kaydın kaynağı değişmez. Arayüz kaynak alanını formda göstermez.
3. **Angajman kayıttaki tedarikçiye ait olmalı (PRF-AN-07).** Performans olayında ve değerlendirmede angajman seçilirse, yeni kayıtta ve tedarikçi veya angajman değiştiğinde denetlenir.
4. **Takvim parametreleri doğrulanır (PRF-AN-15).**
   - `review.cadence_months` ve `survey.cadence_months`: boş olmayan eşleme; anahtarlar `critical`, `important`, `standard`; değerler 1–60 tamsayı.
   - `schedule.warning_days`: 1–365 tamsayı.
5. **Koşul bütünlüğü (PRF-AN-20).**
   - Koşulun kaynağı aynı şablonda etkin ve yanıtlayana *daha önce* gösterilen soru olmalıdır. Sıra: bölüm sırası (bölümsüz sorular en sonda), soru sırası, kayıt sırası. Kaynak hep önce geldiği için döngü oluşamaz.
   - Başka bir sorunun koşulunda kullanılan soru kaldırılamaz. Soru kodu ilk kayıttan sonra değişmez.
   - Sıralama yeni koşul hatası doğurmaz. Yayımlama ve taslak şablonla kampanya açılışı koşulları yeniden denetler.
6. **Kullanımdan kaldırma yalnızca yeni veri toplamayı durdurur (PRF-AN-22).**
   - Kaldırılmış şablonla yeni kampanya açılmaz, taslak kampanya başlatılmaz (409). Taslak kampanyada yeni sürüm seçilebilir.
   - Açık kampanya sürer ve izin verilen alanları düzenlenebilir (ör. kapanış tarihi).
   - Kaldırılmış şablonu yeniden kaldırmak 409 döner. Denetim izine önceki durum ile açık ve taslak kampanya sayıları yazılır.
   - Şablon kurucusuna onaylı **Kullanımdan kaldır** düğmesi eklenir. Kampanya ekranı kaldırılmış şablon için uyarı gösterir.
7. **Kapanış tarihi geçen kampanya kendiliğinden kapanır (PRF-AN-25).**
   - Sabah hatırlatmalarında (`notify.digest` öncesi) `closes_on` bugünden önce olan açık kampanya kapanır.
   - Denetim izine sistem adına `CLOSE` yazılır: kendiliğinden, kapanış tarihi, gönderilen yanıt, davet ve bekleyen davet sayısı.
   - Kampanya sahibine `survey.closed` olayı bildirilir.
   - Kapanana kadar İşlerim kapanış tarihi geçmiş daveti göstermez; kampanya ekranı uyarır.
8. **Sinyalden risk açarken iştah gönderilmez (PRF-AN-31).** İştah istekte açıkça verilmedikçe risk modülü kategori iştah beyanını veya `risk.default_appetite` değerini kullanır.
9. **Sinyal için en az yanıt; ara sonuç belirtilir (PRF-AN-37).**
   - Tedarikçi başına en az `survey.signal_min_responses` yanıt (varsayılan 3, 1–100) gerekir. Anonim kampanyada kampanyanın en az yanıt eşiği daha büyükse o geçerlidir.
   - Sonuç, eşiğin altında kalan tedarikçi sayısını ve ara sonuç olup olmadığını döner.
   - Açık kampanyadan açılan riskin açıklamasına "Ara sonuç: kampanya açıkken N yanıtla açıldı" yazılır. Ara sonuçtan risk açmak yasaklanmaz: erken uyarı değerlidir, ancak iz bırakır.

**Sonuç.**
- SLA ölçümünün ve performans olayının kaynağı güvenilir izdir. Düzeltme gerekçesiyle görünür ve geri izlenebilir.
- Yanıtlayanın göremeyeceği koşullu soru oluşmaz. Kaldırılan şablon açık işi kilitlemez.
- Süresi geçen davet kullanıcının iş listesini kirletmez. Tek yanıt risk kaydı doğurmaz.
- Yeni tablo `tdr_sla_measurement_corrections` (değişmez), yeni bildirim olayı `survey.closed`, yeni politika `survey.signal_min_responses`. Yeni bağımlılık yok.

## K-053 Risk kuralları: iştah beyanı uygulanır, seviye sınırları doğrulanır, önlem katkısı sınırlı ve kontrole dayalı, dövizli kayıp TL karşılığıyla (analiz Ö8)
**Bağlam.** Analizin Bölüm 04'ündeki açık [Risk] maddeleri (RSK-AN-03, 04, 12, 15, 17, 21, 36, 43, 48, 49):
- İştah beyanı değiştiğinde ve riskin kategorisi değiştiğinde mevcut risklerin iştah eşiği aynı kalıyordu.
- `risk.levels` doğrulanmıyordu; değişiklik kayıtlı seviyeleri yeniden hesaplamıyordu. Sınırlar değişince seviyesi yeni sınırlarla farklı çıkan kabul edilmiş veya kapalı risk yeniden açılamıyordu: sunucunun hesapladığı seviye "alan değişikliği" sayılıyordu.
- Veri varlığından risk aktarımı kaydı kullanıcı bilgisi olmadan açıyor, Birim Kullanıcısının birim kapsamını denetlemiyordu.
- Azaltıcı önlemler yalnızca beyandı: kontrol ve son test sonucu sorulmuyor, toplam katkı %100'e çıkabiliyordu. Kılavuz "bağlı kontrollerin katkısını" hesapladığını söylüyordu.
- Dönem seçimindeki "şirkete özgü önce" sıralaması boş şirket değerini PostgreSQL ve SQLite'ta farklı sıralıyordu.
- Öz değerlendirmede aynı kalemden birden çok bulgu açılabiliyordu.
- Farklı para birimli kayıplar dönüşümsüz toplanıyordu.
- Nicel portföy bağımsızlık varsayıyor, yalnızca 25 riski topluyor; dışarıda kalanlar görünmüyordu. `quant.iterations` doğrulanmıyordu; 0 değeri 500 hatası veriyordu.

**Karar.**
1. **İştah beyanı risklere uygulanır (RSK-AN-03).**
   - `GET /risk_appetites/{id}/affected` kategorideki açık, işlemdeki ve kabul edilmiş riskler arasından eşiği beyandan farklı olanları listeler.
   - `POST /risk_appetites/{id}/apply` (yalnızca Yönetici, oturumla) beyanın eşiğini açık ve işlemdeki risklere uygular; `risk_ids` ile seçim yapılabilir. Pasif beyan uygulanamaz (409).
   - Değerlendirilmiş risk "yeniden değerlendirilmeli" işaretlenir. Her risk için denetim izine eski ve yeni eşik yazılır, sahibine `risk.appetite_applied` bildirimi gider.
   - Kabul edilmiş risk karar kaydıyla kilitli kalır; listede görünür, yeniden açıldığında uygulanabilir.
   - Riskin kategorisi değişince eşik yeni kategorinin beyanından (yoksa `risk.default_appetite`) gelir. Yönetici aynı istekte farklı eşik verirse onunki geçerlidir.
   - İştah eşiğini değiştirmek değerlendirilmiş riski yeniden değerlendirilmeli işaretler.
   - Arayüz: iştah beyanı kaydında **Risklere uygula** (Yönetici) veya **Etkilenen riskler** düğmesi. Risk ayrıntısı eşik beyandan farklıysa uyarır.
2. **Seviye sınırları doğrulanır ve kayıtlı seviyeler yeniden hesaplanır (RSK-AN-04, RSK-AN-21).**
   - `risk.levels` tam olarak `low`, `medium`, `high`, `critical` anahtarlarını taşır. Değerler 1'den başlayan, kesin artan tamsayılardır; `critical` 25 olur.
   - Politika kaydedilince bütün risklerin seviyesi yeni sınırlarla yeniden hesaplanır (artık puan, yoksa içsel puan). Denetim izine `RELEVEL` yazılır: sınırlar, değişen risk sayısı ve kodları.
   - Politika değişikliğinin yan etkisi için çekirdekte `POLICY_EFFECTS` kancası eklenir: politika kaydı yazıldıktan sonra modülün işlevi çalışır.
   - Durum kararında (terminal kayıt düzenleme ve yeniden açma denetimi) sunucunun hesapladığı alanlar karşılaştırmaya girmez.
3. **Veri varlığı riski işlemi yapan kişiyle açılır (RSK-AN-12).** Kayıt genel kayıt yoluyla (`crud.insert`) ve işlemi yapanın kimliğiyle açılır. Birim Kullanıcısının birim kapsamı denetlenir. Risk sahibi veri sahibidir; kullanıcıya eşlenemiyorsa işlemi yapan kişi olur. Denetim izine `CREATE` (risk) ve `RAISE_RISK` (veri varlığı) yazılır.
4. **Önlem katkısı sınırlı ve kontrole dayanabilir (RSK-AN-15).**
   - Toplam önlem katkısı `risk.max_mitigation_pct` ile sınırlıdır (varsayılan %80, 1–100). Artık risk önlem beyanıyla sıfırlanamaz.
   - Uyum modülü açıkken önlem bir kontrole dayanabilir (`control_id` veya `control_ref`). Kontrol bulunmalıdır (yoksa 400).
   - Pasif kontrolün ve son testi başarısız kontrolün katkısı sayılmaz. Önlem değerlendirme kaydında gerekçesiyle işaretlenir; kayıtta kontrol kodu ve son test sonucu saklanır.
   - Değerlendirme yanıtı uygulanan üst sınırı, sınıra takılıp takılmadığını ve sayılmayan önlemleri döner.
   - Arayüz: önlem satırında kontrol seçimi (önce riske bağlı kontroller ve son test durumu); önizleme üst sınırı ve sayılmayan önlemleri gösterir.
5. **Dönem seçimi iki motorda aynıdır (RSK-AN-17).** Sıralama `CASE WHEN company_id IS NULL THEN 1 ELSE 0 END` koşuluyla yazılır: şirkete özgü dönem önce, genel dönem sonra.
6. **Öz değerlendirme kaleminden tek bulgu (RSK-AN-36).**
   - Kalemde `finding_id` saklanır. İkinci istek 409 döner ve iletide ilk bulgunun kodu yer alır; eşzamanlı istekler kalem kilidiyle sıralanır.
   - Önceki sürümde açılmış bulgular açılışta denetim izinden kaleme bağlanır.
   - Kampanya ekranı düğme yerine bulgunun kodunu ve durumunu gösterir.
7. **Dövizli kayıp TL karşılığıyla toplanır (RSK-AN-43).**
   - Para birimi TRY, USD, EUR, GBP veya CHF'dir. Döviz cinsinden kayıpta olay tarihindeki kur (`fx_rate`, 1 birim kaç TL) zorunludur. TRY için kur 1'dir.
   - Sunucu `net_loss_try` alanını hesaplar (salt okunur). Toplamlar, risk ayrıntısındaki kayıp listesi ve son 12 ay gerçekleşen kayıp bu alanı kullanır.
   - Var olan TRY kayıtları açılışta doldurulur. Kuru olmayan kayıt toplama girmez ve ekranda belirtilir.
8. **Portföy kapsamı ve ortak neden (RSK-AN-48).**
   - Portföye giren risk sayısı `quant.portfolio_max` politikasıyla belirlenir (varsayılan 25, 1–100).
   - Özet kapsamı döner: açık risk, nicel analizi olan, portföye giren, sınır nedeniyle dışarıda kalan (ve beklenen kayıpları) ve nicel analizi olmayan risk sayısı.
   - Bağımsız portföyün yanında ortak neden portföyü hesaplanır. Aynı tedarikçiyi, süreci veya (CMDB açıkken) yapılandırma öğesini paylaşan riskler aynı yıllarda birlikte kötüleşir; gruplar kendi aralarında bağımsızdır. Beklenen kayıp iki varsayımda aynıdır, fark kuyruktadır (%90, %95).
9. **Benzetim sayısı doğrulanır (RSK-AN-49).** `quant.iterations` 1.000–50.000 tamsayıdır. Geçersiz kayıtlı değer hesapta sınırlara çekilir; değer yoksa 10.000 kullanılır.

**Sonuç.**
- İştah beyanı ve seviye sınırları risk kaydına tutarlı yansır. Değişiklik izli ve bildirimlidir.
- Artık risk, önlem beyanıyla sıfırlanamaz ve başarısız kontrolün güvencesine dayanmaz.
- Kayıp toplamları para birimleri karışmadan TL cinsinden verilir. Portföy rakamının kapsamı ve varsayımı görünür.
- Yeni alanlar `loss_events.fx_rate`, `loss_events.net_loss_try`, `rcsa_items.finding_id`. Yeni politikalar `risk.max_mitigation_pct`, `quant.portfolio_max`. Yeni bildirim olayı `risk.appetite_applied`. Yeni bağımlılık yok.

## K-054 Kontrol ve uyum kuralları: ikinci hat rolü, ayrı test sıklığı, ilişki kaynağı sunucuda, istisnada düzey farkı, platform gözden geçirmesinde görev ayrılığı (analiz Ö9)
**Bağlam.** Analizin Bölüm 05'indeki açık [Risk] maddeleri (KNT-AN-01, 05, 20, 26, 28, 37, 38):
- İstemci madde ilişkisinin kaynağını "Resmî kaynak" gönderebiliyordu. Elle eklenen ilişki resmî ilişki gibi görünüyor ve türü değiştirilemiyordu.
- Kontrolün tek sıklık alanı hem icrayı hem denetçi testini belirliyordu. Günlük icra edilen kontrol her gün test bekliyor, ertesi gün "testi geciken" sayılıyordu.
- İkinci hat (uyum fonksiyonu) için rol yoktu. Yükümlülük envanterini ve uygulama erişim gözden geçirmelerini Denetçi yazıyor; iç denetim yönetim faaliyetini üstleniyordu.
- İstisnada risk düzeyi talep edenin beyanıydı; bağlı riskin değerlendirilmiş düzeyiyle karşılaştırılmıyordu.
- Platform erişim gözden geçirmesini aynı Yönetici başlatabiliyor, gözden geçiren olabiliyor, karar verip uygulayabiliyordu. Yöneticinin gözden geçiren yerine verdiği karar ayrıca işaretlenmiyordu.

**Karar.**
1. **İlişki kaynağı sunucuda (KNT-AN-01).** API ve formdan yalnızca "Elle" (`manual`) ve "Onaylanmış öneri" (`suggested`) kaynağı kabul edilir. "Resmî kaynak" yalnızca kütüphane kurulumunda, "Çapraz eşleme tablosu" yalnızca çapraz eşleme içe aktarımında yazılır. Var olan ilişkinin kaynağı API'den değiştirilemez.
2. **Ayrı test sıklığı (KNT-AN-05, K-038'e not).** Kontrolde isteğe bağlı `test_frequency` alanı vardır (icra sıklığıyla aynı seçenekler). Denetçi testinin sonraki tarihi ve "testi geciken" sayımı bu alandan hesaplanır; alan boşsa icra sıklığı kullanılır. Kontrol görevleri (birinci hat) icra sıklığıyla üretilmeye devam eder.
3. **İkinci hat rolü: Uyum Sorumlusu (KNT-AN-20, 26, 37).**
   - Yeni rol `COMPLIANCE` ("Uyum Sorumlusu"). Entra uygulama rolü `KS.TDR.Compliance`. Okuma yetkisi Görüntüleyiciyle aynıdır (seviye 1).
   - Yazma: Yükümlülükler (kayıt, eşleme, mevzuat değişikliği incelemesi) ve Uygulama Erişim Gözden Geçirmeleri (açma, liste yükleme, başlatma, uygulandı işareti). Yönetici bu işleri yapmaya devam eder.
   - Denetçinin bu ikinci hat kayıtlarını yazması politika `roles.auditor_second_line` ile belirlenir. Varsayılan `false`: iç denetimin bağımsızlığı korunur. İç denetimin uyum işini de yürüttüğü küçük kurum bunu `true` yapar; karar denetim izine yazılır.
   - Politikaya bağlı yazma yetkisi için kaynakta `write_guard` kancası tanımlanır. Genel kayıt uç noktaları, meta veri (`can_write`), rol ve yetki matrisi ve özel uç noktalar bu kancayı kullanır.
   - Gözden geçiren olarak atanmak (karar ve tamamlama) rolden bağımsız kalır.
4. **İstisnada düzey farkı (KNT-AN-28).** "Mevcut riske bağlı" istisnada bağlı riskin değerlendirilmiş düzeyi beyan edilen düzeyden yüksekse:
   - İstisna ekranı farkı uyarır.
   - Onay isteği farkın kabul edildiğini açıkça belirtmezse (`accept_level_gap`) 409 döner. Kabul edilen fark denetim izine yazılır.
5. **Platform erişim gözden geçirmesinde görev ayrılığı (KNT-AN-38).**
   - Gözden geçiren, gözden geçirmeyi oluşturan ve başlatan kişiden farklı olmalıdır.
   - Yöneticinin atanan gözden geçiren yerine verdiği karar (tekil veya toplu "uygun") gerekçe ister. Kalemde `decided_on_behalf` olarak işaretlenir ve kanıt CSV'sinde görünür.
   - Politika `platform_access.apply_separation` (varsayılan `true`) açıkken "Değiştirilsin" kararını veren kişi o kararı uygulayamaz; başka bir Yönetici uygular. "Devre dışı bırakılsın" kararı riski azalttığı için kapsam dışıdır.

**Sonuç.**
- Resmî ilişki taklit edilemez.
- Test planı icra sıklığından bağımsız tanımlanabilir.
- Uyum (ikinci hat) işi iç denetimden ayrılır. Ayrılamayan kurumda bu bilinçli ve izli bir politika kararıdır.
- Düşük beyanlı istisna fark görülmeden onaylanamaz. Platform erişim kararını veren, uygulayan ve başlatan ayrışır.
- Yeni alanlar `controls.test_frequency`, `platform_access_items.decided_on_behalf`. Yeni politikalar `roles.auditor_second_line`, `platform_access.apply_separation`. Yeni rol `COMPLIANCE`. Yeni bağımlılık yok.

## K-055 Denetim ve güvence kuralları: test edilmeyen kontrol gerekçesi, kabul edilen kanıt sürümü, sonuçlanan denetimde talep ve bağ, bulgu kapanış geçmişi, DÖF'te sahip geçişi (analiz Ö10)
**Bağlam.** Analizin Bölüm 06'sındaki açık [Risk] maddeleri (DNT-AN-10, 18, 20, 28, 30, 34):
- Planlanan kontrollerden bir kısmı hiç test edilmeden denetim tamamlanabiliyor, yalnızca uyarı gösteriliyordu. Rapor kapsam sınırlamasını söylemiyordu.
- Kabul edilen kanıtın hangi dosya sürümü olduğu talepte saklanmıyordu; kabulden sonra yüklenen sürüm "kabul edilmiş kanıt" gibi görünüyordu.
- Denetim sonuçlandıktan sonra açık kalan talebe teslim yapılabiliyor, gecikme hatırlatması sürüyor, sonuçlanmış denetimin kanıt bağları eklenip çıkarılabiliyordu.
- Bulgu yeniden açılırken gerekçe önceki kapanış notunun üzerine yazılıyor, önceki not yalnızca denetim izinde kalıyordu.
- DÖF'ü başlatma ve doğrulamaya gönderme sahibe değil yazma yetkisine bağlıydı: Görüntüleyici veya başka birimdeki sahip kendi faaliyetini ilerletemiyor, birim kapsamındaki herhangi bir katkı veren başkasının faaliyetini doğrulamaya gönderebiliyordu. ServiceNow görevi açma ucu birim kapsamını denetlemiyordu.

**Karar.**
1. **Test edilmeyen kontrol gerekçesi (DNT-AN-10).** Denetim tamamlanırken (Tamamlandı veya Kapandı) planlanan kontrollerden bu denetimde test sonucu olmayan varsa `untested_reason` (en az 20 karakter) zorunludur. Kural politika `audit.untested_requires_reason` (varsayılan `true`) ile yönetilir. Gerekçe raporda "Kapsam sınırlaması" bölümünde test edilmeyen kontrol kodlarıyla yer alır (IIA 2410). Alan yalnızca tamamlamada yazılır; tamamlandıktan sonra mühürlü alanlar gibi yalnızca gerekçeli düzeltmeyle (K-048) değişir. Tüm kontroller test edildiyse gönderilen gerekçe saklanmaz.
2. **Kabul edilen sürüm (DNT-AN-18).** Kanıt talebi kabul edilirken kanıtın o anki son dosya sürümü ve SHA-256 özeti talepte `accepted_version`, `accepted_sha256` olarak dondurulur ve denetim izine yazılır. İnceleyen ekranında gördüğü sürümü gönderir; inceleme sırasında yeni sürüm yüklendiyse kabul 409 ile durur. Kanıta sonradan sürüm eklenebilir; kabul edilen sürüm değişmez.
3. **Sonuçlanan denetim (DNT-AN-20).** Denetim tamamlanınca, kapanınca veya iptal edilince yanıt bekleyen (Bekleniyor, İade edildi, Teslim edildi) talepler kendiliğinden iptal edilir; inceleme notu ve denetim izi nedeni söyler. Sonuçlanmış denetimin talebine teslim yapılmaz. Sonuçlanmış denetime kanıt bağı eklenmez, var olan bağ kaldırılmaz (kanıtın diğer bağları değişebilir). Bu kuraldan önce açık kalmış talepler günlük işte aynı yolla iptal edilir.
4. **Bulgu kapanış geçmişi (DNT-AN-28).** Yeniden açmada gerekçe ayrı alana (`reopen_reason`, en az 10 karakter) yazılır; kapanış notu yeniden açma gerekçesi olarak kullanılamaz. Kapanış, risk kabulü ve yeniden açılış değiştirilemez `finding_history` kaydına (önceki ve yeni durum, not, DÖF'süz kapanış gerekçesi, kişi, zaman) yazılır. Yeniden açılan bulguda kapanış notu temizlenir; yeniden kapatırken yeni not yazılır.
5. **DÖF'te sahip geçişi ve kapsam (DNT-AN-30, 34).** Faaliyeti başlatma ve doğrulamaya gönderme (ve doğrulamadan geri çekme) yalnızca faaliyet sahibinin, Yöneticinin veya Denetçinin işidir; genel kayıt güncellemesinde de uygulanır. Sahip bu iki adımı rolünden ve biriminden bağımsız olarak `POST /grc_actions/{id}/progress` ile yapar (kanıt talebinde talep edilen kişinin yanıtlaması gibi kayıt düzeyinde izin). Dış denetçi yapamaz. Tamamlama ve iptal kuralları değişmez (K-015 (4b)). ServiceNow görevi açma ucu birim kapsamını denetler.

**Sonuç.**
- Test edilmeyen kontrol raporda açıkça kapsam sınırlaması olarak görünür; kurum isterse politikayla kapatır.
- Kabul kararı belirli bir dosyaya bağlanır. Sonuçlanmış denetimin kanıt seti ve talepleri değişmez.
- Bulgunun bütün kapanış ve yeniden açılış öyküsü kayıtta kalır.
- DÖF'ün ilerlemesi sahibinin sorumluluğundadır; başkası onun adına ilerletemez.
- Yeni alanlar `audits.untested_reason`, `evidence_requests.accepted_version`, `evidence_requests.accepted_sha256`, `findings.reopen_reason`. Yeni değişmez tablo `finding_history`. Yeni politika `audit.untested_requires_reason`. Yeni uç nokta `POST /grc_actions/{id}/progress`. Yeni bağımlılık yok.

## K-056 İş sürekliliği kuralları: gözden geçirme işlemi, dört gözde kişi eşleşmesi, kalkmış plan kilidi, plan bazında gerçek olay tatbikatı, kurtarma süresi, kriz yetkileri, çevrimdışı kopya (analiz Ö11)
**Bağlam.** Analizin Bölüm 07'sindeki açık [Risk] maddeleri (BCM-AN-03, 04, 15, 27, 28, 31, 33):
- BİA ve planda "gözden geçirildi" işlemi yoktu. Onayda gelecekteki tarih korunduğu için erken revizyon tarihi ileri almıyordu. Taslakta ve onaylı planda tarih elle, üst sınırsız değiştirilebiliyordu. 365 gün kodda sabitti. Panoda gözden geçirmesi geciken BİA görünmüyordu.
- Dört göz denetimi sahip ve hazırlayanı yalnızca kullanıcı adıyla karşılaştırıyordu; eski kayıtta görünen adla yazılmış sahip kendi kaydını onaylayabiliyordu.
- Yürürlükten kalkmış plan sunucuda kilitli değildi.
- Kriz kapanınca yalnızca devreye alınan ilk plan (sırası tanımsız) için gerçek olay tatbikatı açılıyordu; diğer planlar sınanmamış görünüyordu.
- Gerçekleşen kurtarma süresi ilan ile kapanış arasından ölçülüyordu; olay sonrası raporun yazılma süresi RTO'ya ekleniyordu.
- Kriz liderinin sistemde yetkisi yoktu. Görüntüleyici ve Denetçi sorumlusu olduğu görevi güncelleyebiliyordu. Kapanmış krizin günlüğüne yazılabiliyordu. Etkin kriz listesi rol denetimi yapmadan her kimliğe (MCP anahtarı dahil) dönüyordu.
- Platform kesintiden etkilenirse planlara erişmek için çevrimdışı kopya yoktu.

**Karar.**
1. **Gözden geçirme döngüsü (BCM-AN-03, 15).**
   - Süre politika `bcm.review_months` (varsayılan 12, 1–36 ay) ile yönetilir; BİA ve plan için ortaktır.
   - `review_date` sunucu yazar; formdan veya API'den gönderilemez. Onayda her zaman onay günü + `bcm.review_months` olarak yeniden hesaplanır. Erken revizyon da tarihi ileri alır.
   - Yeni "Gözden geçirildi" işlemi (`action: "review"`, not en az 10 karakter): yalnızca Onaylı kayıtta. Kaydın sahibi (en az Yazma seviyesi, K-046; BİA'da birim kapsamı) veya yönetim seviyesi yapar. İçerik değişmez, dört göz gerekmez. Sonraki tarih bugün + `bcm.review_months` olur. `last_reviewed_at` ve `last_reviewed_by` yazılır; not denetim izine (`REVIEW`) girer. İçerik değişecekse kayıt revizyona alınır.
   - Süreklilik Panosu gözden geçirmesi geciken BİA sayısını gösterir. İşlerim, plan sahibine de gözden geçirme tarihine 30 gün kala planı gösterir.
2. **Kalkmış plan kilidi (BCM-AN-15).** Yürürlükten kalkmış planın alanları, adımları, kurtarılacak uygulamaları ve BİA kapsamı değişmez (409). Onaylı planda formdan yalnızca bağlı doküman değişir.
3. **Dört gözde kişi eşleşmesi (BCM-AN-04).** BİA ve plan onayında hazırlayan ve sahip, kullanıcı adıyla ya da tek bir etkin kullanıcıya çevrilebilen görünen adla karşılaştırılır. K-050 (3)'teki temkinli kural burada da geçerlidir.
4. **Plan bazında gerçek olay tatbikatı (BCM-AN-27).**
   - Kapanışta devreye alınan her plan için, plan koduna göre sırayla ayrı bir "Gerçek olay (kriz)" tatbikatı açılır.
   - Hedef: o planın kapsadığı BİA'ların en kısa RTO'su.
   - Sonuç: o planın görevleri tamamlanmış veya atlanmışsa ve hedef aşılmamışsa Başarılı; değilse Kısmen başarılı (K-048).
   - Bağ `bc_incident_plans.exercise_id` alanında tutulur. Kriz kaydındaki `exercise_id` ilk planın tatbikatını göstermeye devam eder.
   - Kriz ekranı her planın tatbikatını sonucuyla listeler.
5. **Gerçekleşen kurtarma süresi (BCM-AN-28).**
   - İlan ile Kurtarma zamanı (Normale dönüşe geçiş) arasındaki dakikadır.
   - Kriz Normale dönüşe geçmeden kapatılırsa kapanış anı kurtarma zamanı sayılır ve kayda yazılır.
   - Kriz Normale dönüşten yeniden Etkin'e alınırsa kurtarma zamanı silinir; önceki an günlükte kalır.
6. **Kriz yetkileri (BCM-AN-31).**
   - Kriz lideri bir platform kullanıcısıdır (kişi alanı, K-050). İlanda etkin bir kullanıcı ve en az Yazma seviyesinde olmalıdır; Görüntüleyici ve Denetçi lider olamaz. Lider boşsa ilan eden kişi olur.
   - Lider, kendi krizinde yönetim seviyesiyle aynı işleri yapar: aşama geçişi, kapanış, tüm görevleri güncelleme, günlüğe yazma. Kriz ilanı yönetim seviyesinde kalır.
   - Görev sorumlusu görevini yalnızca en az Yazma seviyesindeyse günceller (K-046). Görüntüleyici ve Denetçi kriz görevlerini izler, güncellemez; İşlerim'de "Kriz görevlerim" de Yazma seviyesi ister.
   - Kapanmış krizin günlüğüne yazılmaz (409). Olay sonrası değerlendirme tatbikat kaydının raporunda ve alınan derslerde sürer.
   - Etkin kriz listesi kaynak okuma yetkisi ister (`authz.check`). MCP ve toplayıcı anahtarı alamaz; iç kullanıcıların hepsi görür.
7. **Çevrimdışı kopya (BCM-AN-33).**
   - "Kriz el kitabı" (`GET /bc_plans/offline`): onaylı planların tamamı tek, kendi içinde bütün bir HTML dosyasıdır. Dış kaynak kullanmaz; tarayıcıda açılır, yazdırılır veya PDF'e çevrilir.
   - İçerik her plan için şunlardır: kimlik ve onay bilgisi, gözden geçirme tarihi, kapsam, devreye alma ölçütü, strateji, ekip ve roller, iletişim (çağrı ağacı), kapsadığı BİA'lar (MTPD, RTO, RPO), kurtarma sırası ve adımlar.
   - El kitabını yalnızca yönetim seviyesi (kriz ekibi), kullanıcı oturumuyla indirir. Tek planın kopyası (`GET /bc_plans/{id}/offline`) yalnızca Onaylı planda ve plan okuma yetkisiyle alınır.
   - Her indirme denetim izine yazılır (`EXPORT`).
   - Süreklilik Panosu son el kitabı tarihini gösterir. Tarih politika `bcm.offline_copy_days` (varsayılan 90 gün) süresinden eskiyse veya ondan sonra onaylanan plan varsa uyarır.
   - Kopya bilerek platform dışında saklanır (basılı, şifreli taşınabilir ortam, kurumun ayrı dosya alanı): doküman yönetimi de aynı platformda olduğundan kesintide ona da erişilemez.

**Sonuç.**
- Gözden geçirme kanıtlanabilir bir işlem olur; tarih yalnızca onay veya gözden geçirme ile ilerler.
- Sahibi görünen adla yazılmış eski kayıtta da dört göz çalışır. Kalkmış plan değişmez.
- Krizdeki her plan sınanmış görünür; kurtarma süresi rapor yazımını içermez.
- Kriz liderinin yetkisi kayıtla tanımlıdır; salt okunur roller kriz kaydını değiştiremez.
- Platform kesintisinde planlar basılı veya dosya kopyasından okunur.
- Yeni alanlar: `bias.last_reviewed_at`, `bias.last_reviewed_by`, `bc_plans.last_reviewed_at`, `bc_plans.last_reviewed_by`, `bc_incident_plans.exercise_id`.
- Yeni politikalar: `bcm.review_months`, `bcm.offline_copy_days`.
- Yeni uç noktalar: `GET /bc_plans/offline`, `GET /bc_plans/{id}/offline`. Yeni bağımlılık yok.

## K-057 Süreç, doküman ve CMDB kuralları: süreç döngüsü, pasif bağ, tek işlemde kodlama kuralları, saklama süresi 0, revizyonu başlatma yetkisi, beyana dayalı erişim süresi, haftalık tam senkron, MCP kaldırma bilgisi, kural derin birleştirme (analiz Ö12)
**Bağlam.** Analizin Bölüm 08'indeki açık [Risk] maddeleri (SDV-AN-01, 09, 13, 22, 25, 26, 31, 32, 40):
- Üst süreç alanında döngü denetimi yoktu; döngüdeki süreçler süreç haritasından kayboluyordu.
- Süreç bağlarında tekillik pasif kayıtları da sayıyor, ileti çakışan kaydın pasif olduğunu söylemiyordu.
- Doküman kodlama kuralları arayüzden ayrı ayrı politika güncellemeleriyle kaydediliyordu; biri başarısız olursa öncekiler kayıtlı kalıyordu.
- Saklama süresi 0 yıl girilen dokümanda arşivde politika süresi (10 yıl) uygulanıyordu.
- Yeni revizyonu birim kapsamındaki her yazma yetkilisi başlatabiliyordu; sahibin haberi olmuyordu.
- Okundu beyanı yoluyla verilen erişim süresizdi; kampanya kapanıp doküman yeni revizyona geçtikten sonra da sürüyordu.
- Bayat (eski) CI işaretlemesi yalnızca tam senkronda yapılıyordu; gece görevi ve panodaki düğme artımlı çalışıyordu. ServiceNow'da emekliye ayrılan CI platformda çalışıyor görünüyor ve kural değerlendirmesine girmeye devam ediyordu.
- MCP ile itilen CI'lar hiçbir zaman bayat işaretlenmiyordu; itme sözleşmesinde kaldırma bilgisi yoktu.
- `cmdb.rules` varsayılanla yalnızca üst düzeyde birleşiyordu; kısmen yazılan bir kural `enabled` ve `classes` değerlerini kaybedip sessizce kapanıyordu.

**Karar.**
1. **Süreç döngüsü (SDV-AN-01).** Süreç kendisinin veya alt sürecinin altına bağlanamaz (400). Kategorideki denetimle aynı kural ortak bir yardımcıyla uygulanır.
2. **Pasif bağ (SDV-AN-09).** Tekillik pasif kayıtları saymaya devam eder: bağın geçmişi tek kayıtta kalır. Çakışan kayıt pasifse ileti bunu kodla belirtir ve yeni kayıt açmak yerine o kaydın yeniden etkinleştirilmesini önerir.
3. **Kodlama kuralları tek işlemde (SDV-AN-13).**
   - Yeni uç nokta `POST /documents-rules` beş doküman politikasını (`documents.types`, `documents.code_format`, `documents.check_step`, `documents.archive_retention_years`, `documents.protected_levels`) tek veritabanı işleminde kaydeder.
   - Yetki politika yazma yetkisiyle aynıdır (Yönetici). Değerlerin hepsi önce doğrulanır; biri geçersizse hiçbiri yazılmaz (400, ileti politika koduyla başlar).
   - Yalnızca değişen değerler yazılır; her biri denetim izine girer. Arayüzdeki "Kodlama kuralları" penceresi bu uç noktayı kullanır.
4. **Saklama süresi 0 (SDV-AN-22).** 0 açık bir değerdir: arşivlenen dokümanın saklama sonu arşiv günüdür. Alan boşsa politika süresi (`documents.archive_retention_years`) uygulanır.
5. **Revizyonu başlatma (SDV-AN-25).**
   - Yeni revizyonu doküman sahibi veya yönetim seviyesi (Tedarikçi Yöneticisi, Yönetici) başlatır. Birim kapsamı denetimi sürer. Diğer yazma yetkilileri 403 alır; ileti değişiklik önerisini sahibe iletmelerini söyler.
   - Başlatan sahip değilse sahibe bildirim gider. Başlatan kişi hazırlayan olur (SDV-V-14 değişmez).
6. **Beyana dayalı erişim (SDV-AN-26).** Okundu beyanı yoluyla verilen erişim yalnızca kampanya açıkken ve kampanyanın revizyonu dokümanın yürürlükteki revizyonuyken geçerlidir. Kampanya kapanınca veya yeni revizyon yayımlanınca diğer erişim kuralları uygulanır; beyan kaydı ve geçmişi değişmez.
7. **Haftalık tam senkron (SDV-AN-31).**
   - Yeni politika `cmdb.full_sync_days` (varsayılan 7, 1–90 gün).
   - Gece görevi (`tedarik.cmdb_sync`) aynı kanalda son başarılı tam senkron bu süreden eskiyse veya hiç yoksa kendiliğinden tam senkron yapar; `--full` seçeneği sürer.
   - CMDB Panosu'na yönetici için onaylı "Tam senkron" düğmesi eklenir; "Son senkron" göstergesi son tam senkronun tarihini gösterir ve süresi geçmişse uyarır.
   - Bayat işaretleme yalnızca kendi kaynağının (`servicenow`) kayıtlarına uygulanır; elle girilen ve MCP ile itilen CI'lar etkilenmez.
8. **MCP itme sözleşmesi (SDV-AN-32).**
   - `POST /cmdb/cis/bulk` iki isteğe bağlı alan alır: `removed` (ServiceNow'da kaldırılan `sys_id` listesi, en çok 5000) ve `complete` (gönderilen küme tam kümedir). İkisi birlikte gönderilemez (400).
   - `complete` ile gönderilen ve hatasız işlenen itmede, kümede olmayan MCP kaynaklı CI'lar eski işaretlenir. Hatalı satır varsa işaretleme yapılmaz ve yanıtta belirtilir.
   - `removed` listesindeki MCP kaynaklı CI'lar eski işaretlenir; aynı itmede gönderilen bir CI listede olsa da eski sayılmaz.
   - Eski sayısı yanıtta ve denetim izinde yer alır. Yalnızca MCP kaynaklı kayıtlar etkilenir.
9. **Kural derin birleştirme (SDV-AN-40).**
   - `cmdb.rules` her kural için varsayılanla anahtar düzeyinde birleştirilir: yalnızca `max_days` yazılan kural `enabled` ve `classes` değerlerini varsayılandan alır.
   - Politika kaydında biçim doğrulanır: bilinmeyen anahtar, ortam ve sınıf listesi dışında değer, gün ve olasılık sınırları dışında değer 400 ile reddedilir (ileti politika koduyla başlar).

**Sonuç.**
- Süreç hiyerarşisi döngüsüzdür; pasif bağ yeniden etkinleştirilerek geçmişiyle sürer.
- Kodlama kuralları ya hep birlikte ya hiç kaydedilir. Saklama süresi 0 anlamıyla uygulanır.
- Yürürlükteki dokümanın yeni revizyonu sahibin bilgisi dışında başlamaz; beyan erişimi kampanyayla sınırlıdır.
- ServiceNow'da emekliye ayrılan CI en geç bir hafta içinde, MCP ile itilen CI ise kaldırma bilgisiyle eski işaretlenir ve kural değerlendirmesinden çıkar.
- Kısmen yazılan CMDB kuralı sessizce kapanmaz; bozuk kural politikası kaydedilemez.
- Yeni politika: `cmdb.full_sync_days`. Yeni uç nokta: `POST /documents-rules`. Yeni itme alanları: `removed`, `complete`. Yeni bağımlılık yok.

## K-058 Veri yönetişimi kuralları: tablo ve kolonu yalnızca içe aktarım açar, toplu kaldırma denetimi (elle içe aktarım ve kolon düzeyi), tek etkin sorumlu tanımı, seviye değişikliğinde dört göz, kalite sonucunda örnekleme işareti, gösterge geçmişini yalnızca günlük görev yazar (analiz Ö13)
**Bağlam.** Analizin Bölüm 09'undaki açık [Risk] maddeleri (VY-AN-01, 02, 09, 19, 29, 40, 44):
- Veri Tabloları ve Veri Kolonları genel kayıt uç noktasıyla oluşturulabiliyordu; böyle bir kayıt içe aktarım ve şema değişikliği kaydı üretmiyor, kaynakta olmayan nesne katalogda görünebiliyordu.
- Toplu kaldırma eşiği yalnızca toplayıcıda vardı. Elle içe aktarımda "Kaynağın tamamı" kapsamıyla, eksik yetkili hesapla alınmış bir dosya tabloların çoğunu "Kaynakta kaldırıldı" yapabiliyordu.
- Toplayıcıdaki eşik 10 tablodan küçük kaynaklarda ve "Yalnızca gönderilen tablolar" kapsamında çalışmıyordu; gönderilen tabloların eksik kolonları eşiksiz kaldırılıyordu.
- Etkin sorumlu iki yolla hesaplanıyordu: tablo ekranı veri alanı zincirini 10 düzeye kadar geziyor; liste, süzgeç, gösterge ve sağlık kontrolü yalnızca alanı ve bir üstünü okuyordu. Üç ve daha derin hiyerarşide ekran "sahibi var" derken gösterge "sahipsiz" sayıyordu.
- Kritiklik seviyesinin CDE işareti, kalite kuralı zorunluluğu ve gözden geçirme sıklığı tek kullanıcının tek hamlesiyle değişiyor; etkilenen terimlerde sürüm üretilmiyordu.
- Toplayıcı Python ile değerlendirdiği kurallarda (biçim doğrulaması, SQL Server'da desen) en çok okuma sınırı kadar değer okuyordu; büyük tabloda sonuç örneklemeydi ama kayıt bunu ayırt etmiyordu.
- Gösterge geçmişine günün ilk ölçümü yazılıyordu; panelin sabah erken açılması günün kaydını belirliyordu.

**Karar.**
1. **Tablo ve kolonu içe aktarım açar (VY-AN-01).** Veri Tabloları ve Veri Kolonları için genel "oluştur" uç noktası kapatılır (API'de `list`, `get`, `update`). Bu kayıtları yalnızca yapı içe aktarımı ve toplayıcı oluşturur; her biri içe aktarım kaydı ve (ilk yükleme dışında) şema değişikliği kaydı bırakır. İş alanlarının düzenlenmesi aynen sürer.
2. **Tek toplu kaldırma denetimi (VY-AN-02, VY-AN-29).**
   - Elle içe aktarım ve toplayıcı aynı denetimi kullanır (`datagov.removal_check`).
   - Tablo düzeyi: kapsam "şemalar" veya "kaynağın tamamı" iken kaldırılacak tablo sayısı en az 2 ve kaynağın etkin tablolarına oranı eşikten büyükse eşik aşılmıştır. Önceki "en az 10 tablo" alt sınırı kalkar; küçük kaynak da korunur.
   - Kolon düzeyi (yeni, her kapsamda): gönderide yer alan var olan tabloların etkin kolonlarından kaldırılacak olanlar en az 3 ve oranı eşikten büyükse eşik aşılmıştır.
   - Eşik toplayıcıda toplayıcı kaydındaki değer, yoksa politika `datagov.collector_max_removal_pct` (30); elle içe aktarımda politika. 100 denetimi kapatır. Alt sınırlar (2 tablo, 3 kolon) tek nesnenin olağan kaldırılmasını engellememek içindir.
   - Toplayıcıda eşik aşımı gönderimi reddeder (409), ret olayı ve bildirimi sürer.
   - Elle içe aktarımda ön izleme aşımı uyarı olarak gösterir; içe aktarım ancak `confirm_removal` ile (arayüzde "Kaldırmayı onaylıyorum" kutusu) yapılır, aksi halde 409. Onaylı içe aktarım denetim izine sayılarla yazılır.
3. **Tek etkin sorumlu tanımı (VY-AN-09).** Etkin veri sahibi ve veri yöneticisi tablo → veri alanı zinciri (en çok 10 düzey) → kaynak sırasıyla belirlenir. Liste, süzgeç, gösterge, sağlık kontrolü ve Sahiplik Matrisi bunu SQL'de özyinelemeli sorguyla (`WITH RECURSIVE`, iki motorda) aynı kurala göre hesaplar; tablo ekranındaki hesap da aynı sıradadır. Boş metin değer sayılmaz.
4. **Seviye değişikliğinde dört göz (VY-AN-19).**
   - Kullanımda terimi olan seviyede (kullanım dışı olmayan en az bir terim) CDE işareti, kalite kuralı zorunluluğu ve gözden geçirme sıklığı doğrudan düzenlenemez (400). Değişiklik "Değişiklik öner" ile onaya gönderilir (`POST /data_criticality_levels/{id}/propose`).
   - Öneriyi öneren dışında yönetim yetkili başka bir kişi kullanıcı oturumuyla onaylar veya reddeder (`POST /data_criticality_levels/{id}/decide`); öneren önerisini geri çekebilir. Seviyede aynı anda tek öneri bekler.
   - Öneri ve onay ekranı etkilenen terim sayısını (ve onaylıları) gösterir. Bekleyen öneri yönetim yetkili kişilerin İşlerim listesinde görünür.
   - Onayla değişiklik uygulanır. CDE işareti değişirse seviyedeki terimlerin kritik işareti güncellenir; işareti değişen onaylı terimlerde yeni terim sürümü üretilir (öneren ve onaylayan sürümde yazılı).
   - Terimi olmayan seviye ve metin alanları (ad, sıra, tanım, ölçüt, gereklilik, dayanak) doğrudan düzenlenir. Öneri, onay, ret ve geri çekme denetim izine yazılır.
5. **Örnekleme işareti (VY-AN-40).**
   - Toplayıcı Python ile değerlendirdiği kuralda okuma sınırına ulaşırsa sonucu örnekleme olarak işaretler ve kolonun boş olmayan değer sayısını ayrı bir sayım sorgusuyla gönderir (`sampled`, `population`).
   - Platform bunları sonuçta saklar. İleti "örnekleme: okunan / toplam değer (%)" bilgisini taşır; kural ekranı sonucu "Örnekleme" olarak işaretler; kontrol sonucuna bağlanan kuralda bilgi kanıt kaynağında yer alır.
   - Alanı göndermeyen eski toplayıcının sonucu "örnekleme bilgisi yok" sayılır.
6. **Gösterge geçmişini günlük görev yazar (VY-AN-44).**
   - Gösterge geçmişi (değiştirilemez anlık görüntü) yalnızca günlük zamanlanmış görevle yazılır; panelin açılması geçmişe yazmaz. Görev sabit saatte çalışır (`tedarik-notify`, 07:41 TSİ); geçmiş her gün aynı anın ölçümüdür.
   - Panel güncel değeri canlı ölçer. Görevin çalışmadığı gün geçmişte boş kalır.

**Sonuç.**
- Katalogdaki her tablo ve kolon bir içe aktarıma dayanır.
- Eksik yetkiyle alınmış dökümün tabloları veya kolonları sessizce "Kaynakta kaldırıldı" yapması, elle içe aktarımda da onay ister.
- Sahiplik ekranda, listede, göstergede ve sağlık kontrolünde aynı sonucu verir.
- Kritik veri öğesi kümesi tek kişinin kararıyla değişmez; değişiklik terim sürümlerinde izlenir.
- Örneklemeyle elde edilen kalite sonucu ayırt edilir. Gösterge eğilimi günün hangi saatinde panel açıldığına bağlı değildir.
- Yeni uç noktalar: `POST /data_criticality_levels/{id}/propose`, `POST /data_criticality_levels/{id}/decide`. Yeni alanlar: seviye önerisi (`pending_*`), kalite sonucunda `sampled` ve `population`. Yeni bağımlılık yok.

## K-059 Kişisel veri ve yapay zekâ kuralları: işaret kümeden, faaliyet durum akışı, "İşleme yapılmamalı" kararı bağlar, imhada DÖF, veri talebinde etkin ve kapsayan faaliyet, başvuru metninde kişisel veri, değerlendirme geçmişi ve sürüm aktarımı, yasaklı ve yeniden sınıflandırma (analiz Ö14)
**Bağlam.** Analizin Bölüm 10'undaki açık [Risk] maddeleri (KVY-AN-03, 06, 14, 16, 17, 21, 26, 28, 34, 35, 40, 41):
- Kolonun kategori kümesinden özel nitelikli kategori çıkarılınca "Özel nitelikli" işareti kalıyordu. Özel nitelikli öneri gerekçesiz, toplu retle de kapanabiliyordu.
- Etkin faaliyette hukuki sebep boşaltılabiliyor, kullanımdan kalkmış faaliyet yeniden "Etkin" yapılabiliyordu.
- Periyodik imha aralığı ve saklama süresi doğrulanmıyordu (6 aydan uzun aralık, sıfır veya negatif süre). "Yapılamadı" kalemi olan imha kaydı takip kaydı açılmadan tamamlanıyordu.
- Veri talebinde faaliyet ve bitiş tarihi kuralı yalnızca açılışta çalışıyordu. Seçilen faaliyetin etkin olması ve tabloyu kapsaması aranmıyordu.
- İlgili kişi başvurusunun serbest metinlerine kimlik ve iletişim verisi yazılabiliyordu.
- İhlal kapatılırken "Alınan önlemler" boş kutudaki yazıyla değişiyor, önceki metin yalnızca denetim izinde kalıyordu.
- "İşleme yapılmamalı" kararlı onaylı VKED, faaliyet eksiğini kapatıyor ve faaliyet etkinleştirilebiliyordu.
- Mevzuat değerlendirmesi eskimiyor, gösterge yüksek açık verse de "Uyumlu" sayılıyordu. Yeni değerlendirme öncekini eziyordu. Mevzuatın yeni sürümünde önceki değerlendirmeler ve bulgu sayıları kayboluyordu.
- Yapay zekâ envanterinde faaliyet ve VKED açığı yalnızca bağın varlığına bakıyordu. Yasaklı sınıftaki sistem ileri aşamaya alınabiliyor; rol, amaç veya veri değişince sınıf sorgulanmıyordu.

**Karar.**
1. **Kişisel veri işareti kümeden (KVY-AN-03).**
   - "Kategoriler" kaydedilince işaret kümeden yeniden hesaplanır: özel nitelikli kategori varsa "Özel nitelikli", başka kategori varsa "Kişisel", küme boşsa "Kişisel veri değil".
   - Gizlilik sınıfı kendiliğinden düşmez; koruma düzeyini düşürmek veri sahibinin kararıdır. İşaret düştüğünde sınıf yeni tabanın üstünde kalıyorsa yanıt bunu bildirir (`class_kept`), ekran "sınıf X olarak kaldı" uyarısı gösterir.
   - Özel nitelikli kategori önerisi en az 5 karakterlik gerekçeyle reddedilir; tekil ve toplu retten önce gerekçe sorulur. Diğer önerilerde gerekçe boşsa "Kişisel veri değil" yazılır.
2. **Faaliyet durum akışı (KVY-AN-06).** Geçişler: açılışta Taslak, Etkin veya Kullanımdan kalktı (geçmiş faaliyetin aktarımı için); Taslak → Etkin veya Kalktı; Etkin → Kalktı. Kalkmış faaliyet yeniden açılmaz (yeni faaliyet açılır); Etkin faaliyet taslağa dönmez. Etkin faaliyette hukuki sebep boş olamaz (KVKK md. 5).
3. **"İşleme yapılmamalı" kararı bağlar (KVY-AN-28, KVY-AN-40).**
   - Faaliyetin kararı, en son onaylanan VKED'den okunur.
   - Karar "İşleme yapılmamalı" ise faaliyet etkinleştirilemez. Faaliyet zaten etkinse yüksek önemli eksik çıkar (`dpia_do_not_proceed`). Faaliyet kendiliğinden kalkmaz; kayıt gerçeği yansıtır.
   - Bu onayda faaliyet sahibine ve VKED'yi hazırlayana bildirim gider (`dpia.do_not_proceed`).
   - Önlemlerle yeni bir VKED onaylanınca karar ondan okunur. KVKK md. 12 ve GDPR md. 35 göstergeleri bu açığı da sayar.
   - Yapay zekâ envanterinde VKED açığı bağlı VKED onaylı değilse sürer. Faaliyet açığı bağlı faaliyet etkin değilse sürer. "İşleme yapılmamalı" kararlı VKED'ye bağlı sistemde yüksek önemli açık çıkar.
4. **Periyodik imha (KVY-AN-14).**
   - İmha aralığı politikası (`privacy.disposal_interval_months`) 1–6 ay doğrulanır (yönetmelik md. 11).
   - Saklama süresi tamsayı ve pozitiftir; birime göre üst sınırı 36500 gün, 1200 ay veya 100 yıldır.
   - "Yapılamadı" kalemi en az 10 karakterlik nedenle kaydedilir.
   - İmha kaydı tamamlanırken her "Yapılamadı" kalem için yüksek önemli bir öz değerlendirme bulgusu ve ona bağlı düzeltici faaliyet (DÖF) açılır. DÖF bir bulguya bağlanır (mevcut kural); KVKK kuruluysa bulgu md. 7'ye (silme, yok etme, anonim hâle getirme) bağlanır ve boşluk analizinde görünür.
   - DÖF kaleme bağlanır (`action_id`). Sorumlusu imha sorumlusu, yoksa tamamlayandır; önceliği yüksektir; süresi politika `privacy.disposal_failed_action_days` kadardır (varsayılan 30 gün, 1–180). Yanıt açılan bulgu ve DÖF'leri listeler.
5. **Veri talebi kuralları her kaydetmede (KVY-AN-16, KVY-AN-17).**
   - Kurallar açılışta, onay beklerken her değişiklikte birleşik kayıtla ve onay anında yeniden çalışır.
   - Kurallar: kişisel veri içeren tabloya erişim veya çıkarımda faaliyet zorunlu; erişimde bitiş tarihi zorunlu ve geçmiş olamaz.
   - Seçilen faaliyet etkin olmalı ve tabloyu kapsamalıdır (tablo faaliyete doğrudan veya kolonlarından biri üzerinden bağlı).
6. **Başvuru metninde kişisel veri yok (KVY-AN-21).**
   - Başvuru içeriği, kişi referansı ve yanıt özeti kaydedilirken T.C. kimlik numarası, IBAN, kart numarası, e-posta ve telefon biçimleri aranır. Adaylar Bölüm 10.1 doğrulayıcılarıyla onaylanır.
   - Bulunursa kayıt reddedilir (400). İleti hangi tür verinin bulunduğunu söyler ama değeri tekrarlamaz.
   - Analizdeki öneri uyarıydı; uyarı kaydı engellemediği için veri yine yazılırdı. Veri en aza indirme ilkesi (KVKK md. 4) gereği engelleme seçildi.
   - Denetlenen türler politikayla düzenlenir (`privacy.subject_text_checks`; boş liste denetimi kapatır).
7. **İhlal kapanışı (KVY-AN-26).** "Kapat" penceresi kayıtlı önlemlerle dolu açılır; kullanıcı metni kalıcı iyileştirmelerle günceller. Önceki metin boş kutuyla silinmez.
8. **Değerlendirme geçmişi ve yeniden değerlendirme (KVY-AN-34).**
   - Her değerlendirme ve sürüm aktarımı değişmez geçmişe yazılır (`regulation_assessment_history`): madde kodu, mevzuat sürümü, durum, not, sorumlu, hedef tarih, değerlendiren ve işlemi yapan.
   - Geçmiş tüm sürümlerde aynı kodlu madde için gösterilir (`GET /datagov/regulation/clauses/{id}/history`).
   - Maddede "yeniden değerlendirme gerekli" işareti üç durumda çıkar:
     - değerlendirme "Uyumlu" iken platform göstergesi yüksek önemli açık veya başarısız kontrol gösterir; bu durumda madde Uyumsuz sayılır;
     - son değerlendirme `regulation.reassess_months` aydan eskidir (varsayılan 12, 1–60);
     - değerlendirme önceki sürümden aktarılmış ve madde metni değişmiştir.
9. **Sürüm aktarımı (KVY-AN-35).**
   - Mevzuatın yeni sürümü kurulunca, değerlendirmesi olmayan ve önceki sürümde aynı kodlu maddesi değerlendirilmiş maddeler "Önceki sürümden aktar" ile aktarılır (`POST /datagov/regulation/carry-over`).
   - En yeni değerlendirme durum, not, sorumlu, hedef tarih, değerlendiren ve tarihiyle kopyalanır; kaynak madde `carried_from_id` ile saklanır. Aktarım geçmişe ve denetim izine yazılır.
   - Açık bulgular tüm sürümlerde aynı kodlu maddeden sayılır (bulgu kaydı değişmez).
10. **Yasaklı sınıf ve yeniden sınıflandırma (KVY-AN-41).**
    - Yasaklı uygulama olarak sınıflanan sistem geliştirme, pilot veya kullanım aşamasına alınamaz.
    - Zaten bu aşamalardaysa kendiliğinden "Kalktı" yapılmaz (kayıt gerçeği yansıtır); kritik açık sürer. Sahibine, teknik sahibine ve yöneticilere hemen bildirim gider (`ai.prohibited`).
    - Sınıflandırılmış sistemde rol, amaç, etkilenen kişiler, otomatik karar, kişisel veri, özel nitelikli veri veya genel amaçlı model alanı değişirse ya da kişisel veri içeren veri varlığı bağlanırsa gerekçe yazılır (`reclassify_reason`) ve yüksek önemli "Yeniden sınıflandırma gerekli" açığı çıkar.
    - Sınıf silinmez; yükümlülükler görünmeye devam eder. Sihirbaz yeniden çalıştırılınca işaret temizlenir.

**Sonuç.**
- Kişisel veri işareti kategori kümesiyle tutarlıdır. Özel nitelikli veri olasılığı gerekçesiz kapanmaz.
- Faaliyet yaşam döngüsü geri dönmez. "İşleme yapılmamalı" kararı uygulamada karşılık bulur.
- Yapılamayan imha takipsiz kalmaz.
- Veri talebi her adımda amaç sınırlamasına (etkin ve tabloyu kapsayan faaliyet) bağlıdır.
- Başvuru kaydı kişisel veri deposuna dönüşmez. Kapanışta önlem metni kaybolmaz.
- Mevzuat uyumu eskimeyen ve göstergeyle çelişen beyana dayanmaz; değerlendirme geçmişi ve sürüm geçişi izlenir.
- Yasaklı ve değişmiş yapay zekâ sistemleri görünür kalır.
- Yeni uç noktalar: `POST /datagov/regulation/carry-over`, `GET /datagov/regulation/clauses/{id}/history`.
- Yeni alanlar ve kaynaklar: değişmez `regulation_assessment_history`; değerlendirmede `carried_from_id`; imha kaleminde `action_id`; yapay zekâ sisteminde `reclassify_reason`.
- Yeni politikalar: `privacy.disposal_failed_action_days`, `privacy.subject_text_checks`, `regulation.reassess_months`.
- Yeni bildirimler: `dpia.do_not_proceed`, `ai.prohibited`. Yeni bağımlılık yok.

## K-060 Kod, kılavuz ve karar metinlerinin eşitlenmesi: giriş sınırı, bildirim yeniden deneme, tek kaynak (tedarikçi ilişki sahibi, vade, iştah üstü), risk panosu süzgeci, kırmızı KRİ, resmî ilişki, istisna düzenleme, test tamamlanma (analiz Ö15)
**Bağlam.** Analizin Bölüm 01–05'indeki açık [Çelişki] maddeleri (33 kalem): kod, kullanım kılavuzu, karar metni veya ekran metni birbirini tutmuyordu. Her maddede kod okundu. Kod doğruysa metin düzeltildi; kod yanlışsa kod düzeltildi ve testi yazıldı (`tests/test_bolum01_05_celiski.py`). Kurum seçimi gerektiren madde çıkmadı. Önceki kararlar değiştirilmedi; aşağıdaki ifadeler onları tamamlar veya düzeltir.

**Karar.**
1. **Giriş sınırı (PLT-AN-02).**
   - Sınır hesabı değil anahtarı kilitler. Aynı bilgisayar ve kullanıcı adı için 5 dakikada 8 deneme hakkı vardır. Ayrıca tüm bilgisayarlardan aynı kullanıcı adına 5 dakikada 30 deneme hakkı vardır; bu ikinci sınır dağıtık denemeye karşıdır.
   - Başarılı giriş iki sayacı da sıfırlar. Sayaçlar bellektedir; yeniden başlatma sıfırlar.
   - Tablo (512 anahtar) dolunca önce süresi geçenler, sonra en eski denemeli anahtar düşer. Yeni anahtar hiçbir zaman reddedilmez; eski tasarımda tablo doluyken kimse giriş yapamıyordu.
   - Kılavuz bu davranışı anlatır.
2. **Ad birliği (PLT-AN-24).** Ekranın adı "Politika Parametreleri"dir; hata iletileri ve açıklamalar bu adı kullanır. K-017'deki "sistem parametresi anahtarı" ifadesi aynı ekranı kasteder.
3. **Bildirim yeniden deneme (PLT-AN-25).**
   - Yönetici "Gönderilemedi" iletilerini **Gönderilemeyenleri yeniden dene** ile kuyruğa geri alır: deneme sayısı sıfırlanır ve hemen gönderilir.
   - Yeni uç nokta `POST /notifications/retry` yalnızca Yöneticiye ve kullanıcı oturumuna açıktır. Bir istekte en çok 500 ileti alınır ve yalnızca "Gönderilemedi" durumundakiler etkilenir. İşlem denetim izine `RETRY` olarak yazılır.
4. **Metin düzeltmeleri (PLT-AN-30, 32, 34, 46).**
   - K-025'teki madde eşleme önerisi kural tabanlıdır; yapay zekâ kullanmaz.
   - ServiceNow istemcisinin tek yazma işlemi K-027 (7) kapsamındaki DÖF görevidir.
   - MCP sözleşmesi kayıp olayı iznini listeler. MCP anahtarı yalnızca kendi açtığı kayıp olayını günceller; performans olayıyla aynı kuraldır.
   - "Tedarikçi ve risk tabloları (tek Excel)" yedek değildir; yedek gecelik veritabanı yedeğidir.
   - Dış denetçi kılavuz uçlarını (`/help`, `/help/search`, `/help/guide`) okur (K-036).
5. **Tedarikçi ilişkisinin sahibi tek değerdir (FRM-AN-22).**
   - Firmanın "İlişki sahibi" alanı ile tedarikçi ilişkisi satırının sahibi eşittir; biri değişince diğeri de değişir ve denetim izine yazılır.
   - Tedarikçi ilişkisi sahipsiz eklenirse firmadaki kişi yazılır. Diğer ilişki türlerinin sahibi ayrı kalır.
   - Göç 8 mevcut farkları firma alanına göre eşitler.
6. **Sözleşme sorumlusu (FRM-AN-33).** Sözleşme referansında sorumlu alanı yoktur. Sorumlu şu sırayla aranır: Sorumluluklar'daki "Sözleşme sahibi" rolü, angajmanın iş sahibi, firmanın ilişki sahibi. "Biten sözleşmenin sorumlusu belli" otomatik kontrolü de "Sözleşme sahibi" sorumluluğunu sayar.
7. **Benzer firma adı (FRM-AN-36).**
   - İçe aktarım ile yeni firma formu aynı ad benzerliği işlevini (`firms.norm_name`) kullanır: noktalama ve A.Ş., Ltd. Şti. gibi ekler atılır.
   - Formda benzer ad engellemeyen bir uyarıdır. Mükerrer kuralı değişmez: birebir aynı ad yalnızca vergi numarasıyla kaydedilir.
   - Yeni uç nokta `GET /suppliers/similar` firma açma yetkisi ve kullanıcı oturumu ister. Yalnızca kod ve ad döner.
   - İçe aktarım kullanıcı oturumu ister; MCP içe aktaramaz (FRM-AN-38).
8. **Periyodik işin vadesi (PRF-AN-16, PRF-AN-27).**
   - Takvim ve otomatik kontroller aynı işlevi kullanır (`dashboard.cadence_items`). Vade, son kayda takvim ayı eklenerek bulunur (gün 28'e kırpılır). Son kayıt yoksa taban tedarikçi ilişkisinin başlangıcıdır; eskiden kullanılan 30,44 günlük ay yaklaşımı bırakıldı.
   - Otomatik kontroller kritik tedarikçiyi denetlemeye devam eder; takvim tüm seviyeleri gösterir.
   - Amacı ne olursa olsun gönderilmiş her anket yanıtı anket vadesini yeniler. Bu nedenle ekran ve parametre açıklaması "Tedarikçi anketi" der. Amaca göre ayrı sıklık bugün gerekmiyor.
9. **Anket şablonu kodu (PRF-AN-19).** Yeni sürüm uç noktası gövdede `code` alırsa 400 döner (K-017). Farklı şablon olarak kopyalamak için `as_new=true` gönderilir; kod sunucuda üretilir ve sürüm 1 olur.
10. **Anket sonuçları MCP'ye kapalı (PRF-AN-33).** `/suppliers/{id}/surveys` tedarikçi okuma izninin yanında kampanya okuma iznini de ister. MCP anahtarı 403 alır; MCP sözleşmesiyle uyumludur.
11. **Risk kaynağı (RSK-AN-10, RSK-AN-42).**
    - Kaynak salt okunurdur ve sunucuda türetilir. Değerleri: Elle, Tedarikçi, Anket sinyali, CMDB kuralı, Politika istisnası, Veri varlığı.
    - Veri varlığından aktarılan risk "Veri varlığı" kaynağı ve `data_table:` köken başvurusu taşır; göç 8 eski kayıtları düzeltir.
    - Hiçbir yolun üretmediği "Denetim bulgusu" ve "İş etki analizi" değerleri listeden kaldırıldı.
12. **Kırmızı KRİ (RSK-AN-28).** Göstergenin son ölçümü kırmızıya geçtiğinde değerlendirilmiş açık risk "Yeniden değerlendirilmeli" işaretlenir; yeni değerlendirme işareti kaldırır. Risk sahibine ve gösterge sahibine `kri.red` bildirimi gider, denetim izine `KRI_RED` yazılır. Kırmızıda kalan göstergenin sonraki ölçümü yeniden bildirmez; geçmiş tarihli ölçüm son durumu değiştirmez.
13. **RCSA kapsamı (RSK-AN-38).** Kontrolün şirket alanı yoktur. Şirket seçili kampanyaya yalnızca o şirketin açık risklerine eşlenmiş manuel kontroller girer; ekran bunu söyler.
14. **Risk Panosu süzgeci (RSK-AN-52).** Şirket, kategori ve birim süzgeci panonun tüm göstergelerine uygulanır: geciken faaliyet, KRİ paneli, dönem paneli (seçili şirketin ve tüm şirketleri kapsayan dönemler) ve nicel panel (gerçekleşen kayıp, olayın kendi şirket ve birim alanından).
15. **"İştah üstü" tek tanım (RSK-AN-53).** Tanım: açık veya işlemdeki riskin artık riski (son değerlendirme) güncel iştah eşiğini aşar; kabul edilmiş risk sayılmaz. "Değerlendirilmemiş" ise açık veya işlemdeki riskin artık riski hiç hesaplanmamış demektir. Pano, Risk Panosu, sağlık kontrolü ve risk ekranı `risks.above_appetite_sql` ile `is_above_appetite` işlevlerini kullanır.
16. **Resmî madde ilişkisi (KNT-AN-02).** Resmî ilişkinin türü değişmez. İlişki kurum için geçersizse gerekçeyle (en az 10 karakter) pasifleştirilir veya yeniden etkinleştirilir. Gerekçe ilişkinin açıklamasına tarih ve adla eklenir; ekran düğmeyi resmî ilişkide de gösterir. K-023 bu kadarıyla tamamlanır.
17. **Görev ayrılığı listesi (KNT-AN-22).** Rol ve Yetki Matrisi'ndeki liste koddaki kurallarla eşitlendi: kendi icrasını onaylayamaz, okundu beyanını yalnızca kişi verir, platform erişim gözden geçirmesinde kendi hesabına karar ve uygulama yasağı. Uygulama erişim gözden geçirmesi kuralı `grc` modülü altında gösterilir.
18. **Onay bekleyen istisna (KNT-AN-27).** Talebi yalnızca talep eden, istisna sahibi veya Yönetici düzenler; diğer yazma yetkilileri 403 alır ve ekran düğmeyi göstermez.
19. **Test tamamlanma (KNT-AN-41).** Tamamlanmış test, sonucu olan ve test sıklığına göre vadesi geçmemiş testtir; denetim bazlı görünümde denetimin kendi testi sayılır. Başarı oranı, vadesi geçmiş olanlar dahil son sonuçlardan hesaplanır.
20. **Yalnızca kılavuz düzeltmeleri.**
    - SLA ölçümü dosyayla gelmez (PRF-AN-01).
    - SLA ölçümü, performans olayı ve değerlendirmesinde birim, angajmanın satın alan birimidir (PRF-AN-17).
    - Risk sinyali amaçtan bağımsızdır: risk kategorisi ve eşiği olan her soru sinyal üretir (PRF-AN-34).
    - RCSA düğmeleri **Başlat** ve **Kapat**'tır. Bulguya dönüşen kontroller: Kısmen etkin, Etkin değil, Çalışmıyor (RSK-AN-39).
    - Okundu beyanında "Tüm kullanıcılar" kitlesi de vardır (KNT-AN-33).
    - Erişim gözden geçirmesinde tek gözden geçiren vardır; değişiklik kararı da açıklama ister (KNT-AN-34).
    - PLT-AN-11 ve RSK-AN-11 daha önce giderilmişti (K-053, PRF-AN-31).

**Sonuç.**
- Kılavuz, karar ve ekran kodun davranışını anlatır.
- Aynı gösterge her ekranda aynı sayıyı verir: tedarikçi sahibi, vade, iştah üstü, test tamamlanma.
- Giriş sınırı dolan tabloda kimseyi dışarıda bırakmaz.
- Kod gövdeden alınmaz. Anket sonuçları MCP'ye kapalıdır.
- Kırmızı gösterge riske yansır. Resmî ilişki gerekçeyle yönetilebilir.
- Yeni uç noktalar: `POST /notifications/retry`, `GET /suppliers/similar`.
- Yeni bildirim: `kri.red`. Yeni risk kaynağı değeri: `data_asset`.
- Göç 8: tedarikçi ilişkisi sahibi, veri varlığı riski kaynağı, anket sıklığı parametresi açıklaması (yalnızca değiştirilmemişse).
- Yeni bağımlılık yok.

## K-061 Kod, kılavuz ve karar metinlerinin eşitlenmesi (Bölüm 06–10): dondurulmuş test planı, kanıt bağı kabulde, hedef tarih kuralı, dış denetçinin kontrol ve sertifika görünürlüğü, BİA kodu, CMDB şirketi, seviye yazma, saklama kuralı, ihlal bandı (analiz Ö16)
**Bağlam.** Analizin Bölüm 06–10'undaki açık [Çelişki] maddeleri (36 kalem): kod, kullanım kılavuzu, karar metni veya ekran metni birbirini tutmuyordu. Her maddede kod okundu. Kod doğruysa metin düzeltildi; kod yanlışsa kod düzeltildi ve testi yazıldı (`tests/test_bolum06_10_celiski.py`). Kurum seçimi gerektiren madde çıkmadı. Önceki kararlar değiştirilmedi; aşağıdaki ifadeler onları tamamlar veya düzeltir.

**Karar.**
1. **Dondurulmuş test planı (DNT-AN-11).** Plan zamanı kaydedilmiş (tamamlanmış) entegre denetimin Test planı sekmesi güncel madde eşlemesinden değil, denetimle dondurulan plandan üretilir; sonradan pasifleşen veya yeni eşlenen kontrol tamamlanmış denetimin planını değiştirmez. Ekran planın dondurulmuş olduğunu belirtir.
2. **Kanıt bağı kabulde kurulur (DNT-AN-17).** Kanıt talebine teslim edilen kanıt kontrole, denetime ve maddelere teslimde değil, denetçinin **kabulünde** bağlanır. İade edilen kanıt bağlanmaz ve test planında "güncel kanıt" sayılmaz. Talebin kendi önceki teslimi aday listesinde görünmeye devam eder; kişi düzelttiği kanıtı yeniden gösterebilir.
3. **Hedef tarih kuralı (DNT-AN-23).** Açık veya üzerinde çalışılan yüksek ve kritik bulguda hedef tarih zorunludur. Kural birleşik kayıt üzerinde her kayıtta uygulanır: yeni bulguda, önemin yüksek veya kritiğe çıkarıldığı güncellemede ve tarihin boşaltıldığı güncellemede. Kapanmış eski kayıtlardaki ilgisiz güncellemeler engellenmez.
4. **Etki düzeyleri (DNT-AN-29).** K-023 (3) şöyle okunur: eşdeğer ve alt küme ilişkisi kesin, kapsayan ve kesişen ilişki ile ortak kontrolün diğer maddeleri olası etkidir. **İlgili** ilişkisi ayrı bir düzeydir ve etki sayılmaz; ekranda ayrı grupta gösterilir.
5. **Dış denetçinin görünürlüğü (DNT-AN-46).** K-026 (10) şöyle tamamlanır: dış denetçi kontrol kütüphanesinin tamamını değil, yalnızca atandığı denetimlerde geçen kontrolleri (test sonucu, denetim planı, kapsam maddelerine eşlenen kontroller ve bulguların kontrolleri) görür. Sertifikalardan yalnızca son denetimi kendisine atanmış olanları görür. Çalışma alanındaki "Kapsamdaki diğer açık bulgular" listesi dış denetçiye boş döner; başka denetimin bulgusu dış denetçiye gösterilmez.
6. **Sertifika uyarı süresi (DNT-AN-43).** Sağlık kontrolü ve hatırlatma aynı politikayı (`certification.warning_days`) okur.
7. **BİA kodu (BCM-AN-11).** BİA yaşayan bir kayıttır: aynı süreç için her yıl yeni BİA açılmaz, mevcut BİA gözden geçirilir. Bu nedenle kodu yılsızdır (`BIA-0001`). K-017'deki "dönemsel kayıt" listesinden BİA çıkarılır; tatbikat yıllı kalır.
8. **Kritik tedarikçi bağımlılığı (BCM-AN-36).** Yeni sağlık kontrolü "Kritik / yüksek BİA'ya bağımlı, etkin sözleşmesi olmayan tedarikçiler" (yüksek önem): onaylı kritik veya yüksek BİA'da bağımlılık olarak geçen ve etkin ya da süresi dolmak üzere olan, bitiş tarihi geçmemiş sözleşmesi bulunmayan tedarikçiler. Modül açıklamasındaki performans değerlendirmesi maddesi bu kontrole dayanır.
9. **Arşivdeki doküman (SDV-AN-24).** Arşiv durum kümesindeki (`documents.ENDED`) dokümanın standart maddesi eşlemesi API'de de değişmez (409).
10. **CMDB şirketi yerel alandır (SDV-AN-34).** K-019'daki "yerel alan" ifadesi uygulanır: senkron ve toplu itme yalnızca şirketi boş olan öğeye kaynaktan eşleşen şirketi yazar; yöneticinin elle verdiği şirketin üzerine yazmaz.
11. **MCP ve CMDB itmesi (SDV-AN-35).** Rol ve Yetki Matrisi MCP sütunu Konfigürasyon Öğeleri için "Okur; toplu itmeyle yazar (K-019)" der; MCP kimliğinin açıklaması `/api/tdr/cmdb/cis/bulk` ucunu anar. Davranış değişmedi.
12. **Seviye ve sınıf tanımlarının yazılması (VY-AN-18).** K-041'deki "seviye yazma Yöneticide" ifadesi şöyle düzeltilir: kritiklik seviyelerini ve gizlilik sınıfı tanımlarını yönetim düzeyi (Tedarikçi Yöneticisi ve Yönetici) yazar; seviyede kullanımda terim varsa CDE işareti, kalite kuralı zorunluluğu ve gözden geçirme sıklığı dört gözle değişir (K-058'deki öneri–onay akışı). Kod değişmedi.
13. **Terim onaylayıcısı (VY-AN-12).** Terimi terimin sahibi; sahibi yoksa veri alanının veya üst veri alanının sahibi; ya da yönetim düzeyi onaylar. Veri yöneticisi ancak bunlardan biriyse onaylar. Kılavuz ve görev ayrılığı satırı bunu söyler.
14. **Etkin saklama kuralı (KVY-AN-13).** Tek tanım: kaydın (tablo veya faaliyet) kendisine bağlı ve **etkin** saklama kuralı. Pasif kural bağlı olsa da "saklama süresi yok" sayılır. Tablo risk puanı, boşluk analizinin saklama göstergesi, periyodik imhanın kapsam oluşturması ve imha durumu (kapsamdaki tablo sayısı) bu tanımı kullanır (`privacy.active_retention_rules`). Faaliyetin kuralı tablolarına kendiliğinden geçmez; risk puanı artık faaliyetin kuralını tablo için saymaz, çünkü imha tablo başına yapılır.
15. **İş günü ve resmî tatil (KVY-AN-05).** Standart sözleşmenin Kurula bildirimi için 5 iş günü hesabı hafta sonunu ve Politika Parametreleri'ndeki `privacy.holidays` listesindeki resmî tatilleri atlar. Liste boşsa yalnızca hafta sonu atlanır. Son gün boşluk listesinde ve faaliyet ekranında aynı işlevle (`privacy.transfer_notice_deadline`) hesaplanır.
16. **İhlal bildirim süresi göstergesi (KVY-AN-33).** Boşluk analizindeki ihlal göstergesi sabit 72 saati değil, ihlal kaydıyla aynı `privacy.notification_hours` politikasını kullanır.
17. **İhlal bandı (KVY-AN-24).** K-027 (2)'deki "herkesin göreceği üst bant" şöyle düzeltilir: band ihlal kaydını okuyabilen rollere (Yönetici, Tedarikçi Yöneticisi, Denetçi) ve yalnızca eylem bekleyen ihlalde (bildirim kararı verilmemiş ya da "Kurula bildirilecek" kararına karşın bildirim tarihi girilmemiş) gösterilir. Diğer rollere ayrıntısız uyarı gösterilmez; ihlalin varlığı gizli bilgidir ve ilgili roller bildirimle de uyarılır.
18. **VKED ve yurt dışı aktarım (KVY-AN-31).** Önceki karardaki ölçüt geçerlidir: yeterlilik kararı dışındaki her aktarım mekanizması (standart sözleşme, bağlayıcı şirket kuralları, taahhütname, istisna, mekanizmasız) VKED gerektirir. Kılavuz bu ölçütü anlatır.
19. **Asgari risk gerekçesi (KVY-AN-38).** Yapay zekâ sınıflandırmasında "Yasaklı uygulama, yüksek riskli alan veya şeffaflık yükümlülüğü işaretlenmedi" cümlesi yalnızca başka gerekçe yoksa yazılır; istisnayla asgari riske inen sistemde gerekçe istisnayı anlatır.
20. **Yalnızca metin düzeltmeleri.**
    - Denetim planını Yönetici onaylar; onaya gönderme adımı yoktur, planı hazırlayan onaylayamaz ve ekran bunu söyler (DNT-AN-06).
    - "Kapsamı oluştur" düğmesi yoktur; Test planı sekmesi kendiliğinden gruplar (DNT-AN-15). Yanıt düğmeleri "Yanıt ver" / "Yanıtı güncelle"dir (DNT-AN-29).
    - BİA düğmesi "Onaya gönder"dir (BCM-AN-12). Onaylı plan revize edilince aynı kayıt taslağa döner ve sürüm artar; eski sürüm kopyası tutulmaz (BCM-AN-19). Kriz ilanı formunun alanları kılavuzda ekrandaki gibidir (BCM-AN-34).
    - Süreç, süreç kategorisi ve girdi/çıktıyı Yönetici yazar; Tedarikçi Yöneticisi açıklamasından "süreç" çıkarıldı (SDV-AN-04). Kontrol eden atanmışsa doküman politika kapalıyken de Kontrolde'ye gider (SDV-AN-17). Durum adı "Yayımlandı"dır ve doküman görev ayrılığı üç ayrı kişiyi anar (SDV-AN-18). Kısıtlı doküman iletisi tam erişim listesini verir (SDV-AN-27).
    - Excel dışa aktarımı kaynak ekranındadır; Sahiplik Matrisi salt okunurdur ve toplu atama Veri Kataloğu'ndadır; ekran adları, işleçler, toplayıcı anahtarının yeri, bildirim alıcıları ve "Kolonlarına kural uygula" düğmesi kılavuzda ekrandaki gibidir (VY-AN-04, 08, 26, 27, 38).
    - Keşif önerisine kolonun veri alanı birimindeki Birim Kullanıcısı da karar verir (KVY-AN-02). KVKK Panosu "Süreli işler" periyodik imha, onay bekleyen VKED, başvuru ve veri taleplerini gösterir (KVY-AN-09). Kimlik doğrulama işareti erişim, silme ve düzeltme başvurusunun "Yanıtlandı" kapanışında aranır (KVY-AN-19).

**Sonuç.**
- Kılavuz, karar ve ekran kodun davranışını anlatır.
- Tamamlanmış denetimin test planı ve kanıt durumu sonradan değişmez; iade edilen kanıt güvence sayılmaz.
- Dış denetçi yalnızca atandığı denetimin kontrollerini ve sertifikalarını görür.
- Aynı "saklama süresi var" bilgisi risk puanında, boşluk analizinde ve periyodik imhada aynı sonucu verir.

## K-062 Platform ortak işleyişinin eksik işlevleri (Bölüm 01 [Eksik])

**Bağlam.** Analiz Bölüm 01'de 20 [Eksik] madde açıktı: oturum süresi ve kendi parolasını değiştirme, uygulama adı, kodda sabit eşikler, doğrulayıcısız parametreler, parametre değişikliğinin gerekçesi ve ikinci onayı, eşzamanlı düzenleme, çift gönderim, Entra e-postası, bildirim olayları, dışa aktarma sınırı, deneme çalıştırması ve sağlık puanının geçmişi. Kural değişikliği içerenler için karar gerekir.

**Karar.**
1. **Oturum süresi (PLT-AN-03, 22).** İki yeni politika: `session.idle_minutes` (hareketsizlik, varsayılan 30 dakika, 5–480) ve `session.max_hours` (oturumun en uzun süresi, varsayılan 12 saat, 1–12). Oturumun son etkinlik zamanı (`auth_sessions.last_seen_at`) en çok dakikada bir yazılır. Süre aşılınca oturum silinir ve denetim izine "Oturum süresi doldu" yazılır; tarayıcı giriş sayfasına "oturumunuz sona erdi" iletisiyle döner. Entra oturumunun bir saatlik üst sınırı aynen kalır.
2. **Kendi parolasını değiştirme (PLT-AN-05).** Yerel modda sol alttaki **Parola** düğmesi parola değiştirme sayfasını açar. Mevcut parola, parola geçmişi ve en az 12 karakter kuralı geçerlidir. Değişiklik bütün diğer oturumları kapatır.
3. **Uygulama adı (PLT-AN-07).** Giriş, parola ve Entra sayfaları uygulamanın kendisiyle aynı adı (`TEDARIK_APP_NAME`, varsayılan "GRC Platformu") ve alt başlığı kullanır.
4. **Kodda sabit eşikler politikaya taşınır (PLT-AN-13, 22, 44).**
   - `platform_access.flag_days`: "hiç giriş yapmadı" 14, "geçici parola değiştirilmedi" 7, "erişim sonu yaklaşıyor" 30 gün.
   - `health.thresholds`: "düzeltici faaliyeti olmayan bulgu" 14 gün, "denetlenmemiş ana süreç" 12 ay.
   - `health.weights`: sağlık puanındaki önem ağırlıkları (kritik 4, yüksek 3, orta 2, düşük 1).
   - İşlerim'deki "yakında" sınırı var olan `schedule.warning_days` parametresini kullanır. Sağlık kontrolü başlıkları parametredeki değeri yazar.
5. **Erişim sonu hatırlatması (PLT-AN-14).** Yeni olay `platform_access.expiring`. Erişim sonu `platform_access.flag_days.expiring` gün içine giren etkin hesap için kullanıcıya ve Yöneticilere bir kez (erişim sonu tarihi başına) hatırlatma yazılır. İş günlük hatırlatma işinde çalışır.
6. **Her parametrenin doğrulayıcısı vardır (PLT-AN-20).** Doğrulayıcısı olmayan 29 parametreye tür ve aralık doğrulayıcısı eklendi. Yeni parametre doğrulayıcısız eklenemez; bunu bir test denetler. Mevzuat süreleri yasal üst sınırla sınırlıdır: ihlal bildirimi en çok 72 saat, başvuru yanıtı en çok 30 gün, standart sözleşme bildirimi en çok 5 iş günü.
7. **Parametre değişikliğinin gerekçesi ve ikinci onayı (PLT-AN-23).**
   - Kişi (kullanıcı oturumu) var olan bir parametrenin değerini değiştirirken en az 10 karakterlik gerekçe yazar (`change_reason`). Gerekçe kayıtta ve denetim izinde önceki değerle birlikte durur. Kurulum, demo ve göç gibi sistem işlemleri gerekçe istemez.
   - `policy.dual_control` listesindeki parametrelerde (varsayılan: `privacy.notification_hours`, `privacy.subject_request_days`, `privacy.transfer_notice_business_days`, `privacy.holidays`) yeni değer hemen uygulanmaz. Değer "onay bekliyor" olarak saklanır ve başka bir Yönetici onaylayınca geçerli olur. Öneren kendi önerisini onaylayamaz; red gerekçe ister. `policy.dual_control` parametresinin kendisi her zaman ikinci onaya tabidir. Listeye hangi parametrenin gireceği kurumun seçimidir; liste parametrede düzenlenir.
8. **Eşzamanlı düzenleme (PLT-AN-16).** Genel güncelleme isteği `If-Match` başlığında kaydın okunduğu andaki `updated_at` değerini taşıyabilir. Kayıt o andan sonra değişmişse güncelleme yapılmaz; yanıt 409 "Kayıt siz düzenlerken değişti" olur. Hiç güncellenmemiş kayıtta (açılışta veya toplu yüklemede yazılmış, `updated_at` boş) istemci `none` gönderir; kayıt arada güncellenmişse yine 409 döner. Arayüzdeki kayıt formu bu başlığı her zaman gönderir. Başlığı göndermeyen API istemcisinin davranışı değişmez. Başlık adı harfe duyarsızdır; zaman damgası saniye duyarlıdır.
9. **Çift gönderim (PLT-AN-19).** Arayüz aynı isteği (yöntem, adres ve gövde aynı) sürerken ikinci kez göndermez. POST isteklerine işlem anahtarı ekler; aynı istek 10 saniye içinde yinelenirse aynı anahtarla gider ve sunucu ilk yanıtı döndürür.
10. **Değiştirilemez kayıt iletisi (PLT-AN-18).** Tetikleyicinin iletisi 409 yanıtına Ö3'te taşınmıştı. Bunu artık bir test denetler.
11. **Entra e-postası (PLT-AN-27).** Doğrulanmış kimlik belirtecindeki `email` (yoksa e-posta biçimindeki `preferred_username`) talebi, kullanıcının e-postası boşsa girişte yazılır. Yöneticinin yazdığı adres değiştirilmez. Belirteç önce kopya modülde doğrulanır; e-posta sarmalayıcıda (`session.py`) aynı belirteçten okunur. Kopya dosya değişmez.
12. **Bildirim olayları (PLT-AN-29).**
    - `action.assigned`: DÖF açılınca veya sahibi değişince yeni sahibe gider.
    - `finding.assigned`: bulgu açılınca veya sahibi değişince bulgu sahibine gider.
    - Yönetim yanıtı verildiğinde bulguyu açana giden ileti yeni `finding.responded` olayıdır.
    - Kişinin kendine atadığı iş ve sistem işlemi (demo, göç) bildirim üretmez.
13. **Yetki denetimi ve ekran uyarısı (PLT-AN-31, 33).** `/ai/status` okuma yetkisi ister. Entra ayarı kaydedilince ekran, ayarın uygulama yeniden başlatıldığında geçerli olacağını söyler.
14. **Dışa aktarma sınırı (PLT-AN-36).** Sınır 5.000 satır olarak kalır; bu, tek seferde içe aktarılabilecek satır sayısıyla aynıdır. Kesilen dışa aktarmada yanıt başlığı (`X-Export-Truncated`) ve Excel'deki "Uyarı" sayfası kesildiğini, toplam satır sayısını ve süzgeç önerisini söyler. Ekran da bunu ileti olarak gösterir. Denetim izine kesilme yazılır.
15. **Deneme çalıştırması (PLT-AN-37).** Deneme, satırları gerçekten yazar ve işlemin sonunda hepsini geri alır. Tekillik, birim kapsamı, kayıt öncesi ve sonrası kurallar ile güncellenecek satırın kuralları denemede de çalışır. Denemenin parti kaydı ve satır sonuçları saklanır; yeni kayıt kimliği gösterilmez.
16. **Parti durumu etiketi (PLT-AN-39).** "Deneme (yazılmadı)" / "Uygulandı".
17. **Sağlık puanı geçmişi (PLT-AN-43).** Yeni değiştirilemez tablo `tdr_health_snapshots`. Günlük iç kontroller işi (`grc.run`) Yönetici görünümüyle puanı ve madde sayılarını günde bir kez yazar. Sağlık kontrolü ekranı son 30 günün eğilimini gösterir.

**Sonuç.**
- Süreç eşikleri ve oturum süreleri Politika Parametreleri'ndedir; her parametrenin doğrulayıcısı vardır.
- Parametre değişikliği gerekçelidir. Mevzuat süreli parametreler dört gözle değişir.
- Eşzamanlı düzenleme ve çift gönderim kayıt kaybına veya çift kayda yol açmaz.
- Deneme çalıştırması gerçek uygulamayla aynı hataları gösterir.

## K-063 Kurum sunucusuna kurulum: kurum sertifikası, kurumsal ters vekil ve çıkış vekili

**Bağlam.** Geliştirme kurum sunucularına taşınacak. K-014 test sunucusu içindi: Caddy sertifikayı Let's Encrypt'ten alır ve uygulama portu yalnızca `127.0.0.1` üzerinde açıktır. Kurum sunucusu çoğu zaman internetten erişilemez (ACME çalışmaz), kurumun kendi sertifikası veya merkezî ters vekili (F5, nginx, IIS ARR vb.) vardır, dış bağlantılar kurum vekilinden geçer. Bu ayarlar şimdiye kadar elle compose dosyası değiştirmeden yapılamıyordu.

**Karar.**
1. **Kurulum ayarları tek dosyada.** `/opt/tedarik/settings.env` (yalnızca root) kurulumun kalıcı ayarlarını tutar; betik dosyadaki `TEDARIK_*` anahtarlarını okur. Kurulum girdisiyle gelen alan adı yalnızca `TEDARIK_DOMAIN` satırını değiştirir, diğer satırlar korunur.
2. **Üç erişim biçimi:**
   - *Yalnızca sunucu içi* (varsayılan): ayar yoksa uygulama `127.0.0.1:18090` üzerinde dinler. Davranış değişmez.
   - *Yerleşik Caddy* (`TEDARIK_DOMAIN`): Caddy 443'ü açar. `secrets/tls_cert.pem` (sunucu sertifikası ve ara sertifikalar) ile `secrets/tls_key.pem` doluysa kurum sertifikası kullanılır, ACME'ye çıkılmaz. Dosyalar boşsa Let's Encrypt kullanılır (K-014).
   - *Kurumsal ters vekil* (`TEDARIK_PUBLIC_URL`, alan adı yok): Caddy başlatılmaz. TLS'yi kurum vekili sonlandırır. Uygulama Secure çerezle ve vekilin eklediği son `X-Forwarded-For` ile çalışır. Vekil `Host` başlığını özgün haliyle iletmelidir; köken denetimi ve Entra dönüşü bu başlığa bakar.
3. **Dinleme adresi (`TEDARIK_BIND`).** Kurum vekili başka makinedeyse uygulama portu sunucunun iç ağ adresinde açılabilir. Bu, K-014'teki "yalnızca 127.0.0.1" kuralının istisnasıdır. Koşulları:
   - Değer yalnızca IPv4 adresidir; varsayılan `127.0.0.1`.
   - Port düz HTTP'dir. Bu yüzden sunucu güvenlik duvarında yalnızca vekilin adresine açılır; kurulum betiği bunu hatırlatır.
   - `0.0.0.0` kabul edilir ama uyarı verilir.
4. **Çıkış vekili.** `TEDARIK_OUTBOUND_PROXY` verilirse uygulamanın dış HTTPS istekleri bu vekilden gider (Entra, ServiceNow, Teams). `TEDARIK_NO_PROXY` ek muafiyetleri alır; `db` ve `localhost` her zaman muaftır. SMTP vekilden geçmez.
5. **Modül seçimi.** `TEDARIK_MODULES` ayarı compose'a geçer. Boş değer varsayılan modül listesi demektir; yalnızca çekirdek demek değildir.
7. **Yanıt sıkıştırma.** Yerleşik vekil (iki Caddyfile) JSON, HTML, JS ve CSS yanıtlarını `zstd` veya `gzip` ile sıkıştırır. Dosya indirmeleri sıkıştırılmaz. Neden: en büyük liste yanıtı (1.000 SLA ölçümü yaklaşık 215 KB) uzak istemcide 1,5 saniye sınırını aştı. Oturum çerezi `SameSite=Strict`'tir ve yanıtlarda CSRF belirteci yoktur; bu yüzden sıkıştırma BREACH türü saldırıya kapı açmaz. Kurumsal vekilde de sıkıştırma önerilir; nginx örneğinde açıktır.
6. **Kurulum sonu denetimi.** Sağlık denetimi ayrı bir Python imajı çekmez. Uygulamanın kendi imajıyla, dinlenen adres üzerinden yapılır. Böylece kurulum, internete çıkışı kısıtlı sunucuda da tamamlanır.

**Sonuç.**
- Test sunucusunun kurulumu aynen çalışır; `settings.env` içinde yalnızca alan adı var.
- Kurum sunucusunda compose dosyası değiştirilmez; ayarlar `settings.env` ve sır dosyalarındadır.
- TLS sonlandırma kurum vekilindeyse vekil ile uygulama arasındaki ağ kesimi kurumun sorumluluğundadır. Bunun için port yalnızca vekile açılır.
- TLS denetimi (SSL inspection) yapan çıkış vekilinde kurum kök sertifikasının uygulamaya eklenmesi henüz yok. Entra, ServiceNow ve Teams adresleri denetimden muaf tutulmalıdır.

## K-064 Firma ve tedarikçi yönetiminin eksik işlevleri (Bölüm 02 [Eksik])

**Bağlam.** Analiz Bölüm 02'de 24 [Eksik] madde açıktı, FRM-AN-42 kısmen giderilmişti. Açık maddeler şunlardı: ana veride döngü, pasif kayıt ve ad tekilliği; ürün/hizmet kullanımı ekranı; ilişki dönemleri; şirket–firma bağı; VKN biçimi; mükerrer firmayı birleştirme; toplu aktarım; tedarikçi yaşam döngüsü, çıkış ve kritiklik dayanağı; angajman ve sözleşme tarihleri; müşteri şirketi; kişiler; kaynak sistem eşlemesi; kaynak bulma. Süreç kuralı içerenler `policies` tablosuna alındı. Varsayılanlar öneridir; kurum Politika Parametreleri'nden değiştirir.

**Karar.**
1. **Ana veri bütünlüğü (FRM-AN-01, 03, 05).**
   - Birim ve şirket kendi alt kaydının altına bağlanamaz (süreç kategorisindeki döngü kuralı).
   - Pasif birim, ürün/hizmet, süreç ve tedarikçi tipi yeni bağda (yeni angajman, bağın değiştirilmesi, kullanan birim ve tip eklenmesi) reddedilir. Var olan bağ korunur. Seçim listeleri pasif kaydı göstermez; kayıtta seçili olan değer listede kalır.
   - Ürün/hizmet ve tedarikçi tipi adı Türkçe harf ve boşluk farkı gözetmeden tekildir; ileti çakışan kaydın kodunu ve pasifse bunu söyler.
2. **Ürün/hizmet kullanımı (FRM-AN-04).** Firmalar ve tedarikçiler menüsünde "Ürün/hizmet kullanımı" ekranı. Durum süzgeci (varsayılan: süren angajmanlar) ve ürün, firma, birim, müşteri araması vardır. Excel çıktısı ekranla aynı sorgudan gelir, yalnızca kişi oturumuna açıktır ve denetim izine EXPORT yazar.
3. **İlişki dönemleri, şirket bağı, VKN (FRM-AN-09, 11, 12).**
   - Sona ermiş ilişki yeniden başlatılınca (Müşteri, İş ortağı...; tedarikçide Sona erdi → Aday) önceki dönem yeni değiştirilemez tabloya (`tdr_firm_relation_periods`) yazılır. Bitiş tarihi temizlenir; başlangıç bugün olur. Firma 360 önceki dönemleri gösterir.
   - Şirketin firma bağı veya türü değişince eski firmadaki Müşteri / Grup şirketi ilişkisi sona erer (`company.end_relation_on_change`, varsayılan açık). Bir firma tek şirkete bağlanır. Adı veya VKN'si bağlı firmadan farklı şirket Firma 360'ta uyarı olur ve sağlık kontrolünde listelenir.
   - Ülkesi boş veya Türkiye olan firmada VKN 10, şahıs firmasında TCKN 11 haneli sayıdır (`firm.tax_id_check`, varsayılan açık). Boşluklar atılır. VKN çakışmasında ileti çakışan firmanın kodunu ve adını söyler (409).
4. **Firma birleştirme (FRM-AN-14).** Yönetici, mükerrer firmayı Firma 360'tan "Birleştir" ile kalacak firmaya birleştirir. Önce önizleme gösterilir, sonra en az 10 karakter gerekçe istenir.
   - Bağlı kayıtlar taşınır. Değiştirilemez kayıtlar, kilitli kayıtlar ve hedefte karşılığı olan tekil kayıtlar eski firmada kalır.
   - Hedefin boş kimlik alanları doldurulur; bağlı şirket kaydı hedefe geçer.
   - Eski firma kapanır: `merged_into_id` dolar, VKN boşalır, durum Sona erdi olur, ilişkileri sona erer. Kodu ve kaydı korunur; kişi değiştiremez ve yeni bağ alamaz.
   - Farklı VKN'li iki firma birleştirilmez; iki firma da şirkete bağlıysa önce bir bağ kaldırılır. İki firmanın denetim izine MERGE yazılır.
5. **Aktarım (FRM-AN-15, 37).** Firma İlişkileri ve Şirketler toplu dışa aktarımda Firmalar'dan hemen sonra gelir ve içe aktarılabilir. Doğal anahtar firma + ilişki türü ile şirket adıdır. Var olan firmada "İlişki türleri" sütunu okunmaz; ilişki Firma İlişkileri aktarımıyla veya Firma 360'tan eklenir.
6. **Tedarikçi yaşam döngüsü (FRM-AN-18).** Kişinin yaptığı her durum değişikliğinde (genel düzenleme dahil) sunucu şu kuralları uygular. Sistem işlemleri (göç, demo, içe aktarım) bu kuralları atlar.
   - Geçilebilecek durumlar `supplier.status_transitions` parametresindedir. Varsayılan: Aday → Aktif / Sona erdi; Aktif → Askıda / Çıkış sürecinde; Askıda → Aktif / Çıkış sürecinde; Çıkış sürecinde → Aktif / Sona erdi; Sona erdi → Aday.
   - `supplier.status_reason_statuses` parametresindeki durumlar (varsayılan Askıda, Çıkış sürecinde, Sona erdi) en az 10 karakter gerekçe ister. Gerekçe, değiştiren ve zaman firmada ve izde durur.
   - `supplier.status_approval` parametresindeki durumlara (varsayılan Sona erdi) yalnızca Yönetici geçirir.
   - Aday veya Sona erdi durumundan Aktif'e geçişin ön koşulları `supplier.activation_requirements` parametresindedir. Varsayılan: ilişki sahibi ve kritiklik dayanağı. Seçilebilecek diğer ön koşullar: değerlendirilmiş risk, sözleşme, imzalı veri işleme sözleşmesi.
   - Firma 360'ta "Durumu değiştir" penceresi izinli geçişleri, ön koşulları ve çıkış listesini gösterir. Genel düzenleme formunda durum alanı yoktur.
   - Yeni kayıt Aday veya Aktif açılır (var olan tedarikçilerin ilk kaydı için).
7. **Çıkış kontrol listesi (FRM-AN-19).** Çıkış sürecindeki veya sona ermiş tedarikçide `supplier.offboarding_checklist` maddeleri işaretlenir. Varsayılan maddeler: erişimler kapatıldı, veri iade/imha, varlık iadesi, hizmet devri. Her işaret notu, kim ve ne zaman bilgisiyle yeni `tdr_offboarding_checks` tablosunda durur ve izlenir.
   - Açık angajman ve sözleşmeler (engelleyici), etkin SLA'lar, açık riskler ve kişisel veri işleme faaliyetleri kendiliğinden listelenir.
   - `supplier.offboarding_block` açıksa (varsayılan kapalı) liste tamamlanmadan tedarikçi sona erdirilemez.
   - Sona ermiş tedarikçide açık angajman veya sözleşme sağlık kontrolünde listelenir.
8. **Kritiklik dayanağı (FRM-AN-20).** "Kritiklik belirle" penceresi `supplier.tier_criteria` ölçütlerini puanla sunar. Puan eşiklere göre seviye önerir (varsayılan: Kritik ≥ 6, Önemli ≥ 3).
   - Önerilenden farklı seçimde gerekçe zorunludur. Ölçüt, puan, gerekçe, belirleyen ve tarih firmada saklanır ve denetim izine (TIER) yazılır.
   - Dayanağı belirlenmiş tedarikçide seviye genel düzenlemeyle değişmez.
   - Süren angajmanların kritikliği en düşük seviyeyi belirler (`engagement_floor`; varsayılan: kritik angajman → Kritik, yüksek → Önemli). Altında kalan tedarikçi Firma 360'ta uyarı verir ve sağlık kontrolünde listelenir; bu seviyenin altını seçmek gerekçe ister.
9. **Angajman (FRM-AN-23, 24, 26).**
   - Bitiş başlangıçtan önce olamaz. Sona erdi yapılan angajmanın bitiş tarihi boşsa bugün yazılır. Bitişi geçmiş süren angajman sağlık kontrolünde listelenir.
   - Faydalanan Müşteri ise Müşteri türündeki etkin şirket seçilir (`engagement.customer_company_required`, varsayılan açık). Müşteri adı şirketten gelir. Yalnızca ad yazılırsa tek eşleşen müşteri şirketi bağlanır. Parametre kapalıyken ileti "Müşteri adı" etiketini kullanır.
   - Kullanan birim ve tedarikçi tipi değişikliğinin izi önceki ve yeni listeyi, eklenen ve çıkarılanları birlikte tutar. Düzenleme penceresi var olan listeyle açılır.
10. **Sözleşme takvimi (FRM-AN-29, 30, 31).**
    - Bitiş başlangıçtan önce olamaz; seçilen angajman aynı firmaya ait olmalıdır.
    - İhbar son günü bitiş − fesih ihbar süresidir. Uyarı ihbar son gününden `contract.warning_days` gün (varsayılan 90) önce başlar.
    - Günlük iş (`contract.auto_status`, varsayılan açık) durumu tarihe göre Aktif → Süresi doluyor → Süresi doldu yapar ve izler.
    - Sorumlulara (sözleşme sorumlusu RACI kaydı, angajmanın iş sahibi, ilişki sahibi) yeni `contract.ending` bildirimi bir kez gider; sözleşme İşlerim'de ve günlük özette görünür.
    - Pano, takvim, Firma 360, otomatik kontrol ve sağlık kontrolü aynı hesabı kullanır ve "Süresi doluyor" durumunu da izler.
11. **Kişiler ve kaynak sistem listesi (FRM-AN-34).** Firma başına tek birincil kişi vardır: yeni birincil, öncekini birincil olmaktan çıkarır. E-posta biçimi denetlenir. Sözleşmenin kaynak sistemi, eşlemedeki ortak listeden seçilir.
12. **Kaynak sistem eşlemesi (FRM-AN-35, 39).**
    - Firma 360'ta eşleme eklenir ve düzeltilir. Yanlış eşleme "Başka firmaya taşı" ile en az 10 karakter gerekçeyle taşınır; izde önceki ve yeni firma durur. Genel düzenleme firmayı değiştiremez.
    - `source_refs.stale_days` (varsayılan 365) gündür aktarımda görülmeyen eşleme ve aynı kaynak sistemde birden çok kimliği olan firma Firma 360'ta uyarı verir ve sağlık kontrolünde listelenir.
13. **Kaynak bulma (FRM-AN-42, 43, 44).**
    - Teklif veren ihtiyacın adayı olmalıdır. Geçerlilik sonu alınma tarihinden önce olamaz; tutar negatif olamaz. Para birimi `sourcing.currencies` listesindendir (varsayılan TRY, USD, EUR, GBP).
    - Sonlanmış (Tamamlandı / İptal) ihtiyaç, adayları ve teklifleri değiştirilemez.
    - "Mevcut tedarikçi" adayı tedarikçi ilişkisi ister; "Yeni tedarikçi" adayı kayıtlı herhangi bir firma olabilir.
    - Onayda kazanan firmada tedarikçi ilişkisi yoksa Aday olarak açılır. İhtiyaçta ürün/hizmet varsa ve aynı birimde açık angajman yoksa Planlandı durumunda angajman açılır; açılamazsa nedeni yanıtta döner.
    - `sourcing.min_quotes` 1–10 arası tamsayıdır.

**Sonuç.**
- Yeni tablolar: `tdr_firm_relation_periods` (değiştirilemez), `tdr_offboarding_checks`.
- Yeni firma alanları: durum gerekçesi, kim ve ne zaman; kritiklik dayanağı, puanı, gerekçesi, kim ve ne zaman; `merged_into_id`.
- Yeni uç noktalar: `/suppliers/{id}/lifecycle`, `/offboarding`, `/tier`, `/merge`; `/source_refs/{id}/move`; `GET /engagements/{id}/users`.
- Yeni bildirim olayı `contract.ending`; yeni sağlık kontrolü maddeleri ve İşlerim bölümü "Sözleşmeler".
- Varsayılan yaşam döngüsü kuralları sıkıdır (sona erme çıkış sürecinden geçer ve Yönetici işidir). Kurum daha esnek bir akış isterse parametreleri değiştirir; kural koda gömülü değildir.

## K-065 Performans ve anket sürecinin eksik işlevleri (Bölüm 03 [Eksik])

**Bağlam.** Analiz Bölüm 03'te 14 [Eksik] madde açıktı: SLA ölçümünde dönem, gelecek dönem, pasif SLA ve değer aralığı denetimi; hedefi tutmayan ölçümün olay günlüğüne ve iş sahibine ulaşmaması; aynı dış referansla ikinci olay; Firma 360'ta olay özeti; değerlendirmenin eksik puanla tamamlanması; kriter ağırlığı ve pasif kriter; değerlendirmede sonuç kararı, dört göz ve atama; şablonun yeni sürümü yayımlanınca öncekinin kalması; kampanyada süzgeçle hedefleme; davet ve hatırlatma iletisi; davetli doğrulaması ve birim kırılımı; sinyal başvurusu ve var olan riske bağlama; yanıt başlatma ve taslak izi; sonuç dışa aktarımı, eğilim ve skor kartında anket puanı. Kurumun seçimi olan değerler politika parametresine kondu; kurum Politika Parametreleri ekranından değiştirebilir.

**Karar.**
1. **Ölçüm kuralları (PRF-AN-04).** Ölçümün dönem başlangıcı SLA dönemine hizalıdır: Aylık SLA'da ayın, Üç aylık SLA'da çeyreğin (1 Ocak, 1 Nisan, 1 Temmuz, 1 Ekim), Yıllık SLA'da yılın ilk günü. Henüz başlamamış döneme ve pasif SLA'ya ölçüm girilmez. Değer eksi olamaz; Yüzde biriminde 0–100 arasındadır. Aynı aralık SLA hedef değerine ve ölçüm düzeltmesine de uygulanır. Kurallar `before_save` kancasındadır; MCP yazımı da aynı kurallara tabidir.
2. **Hedefi tutmayan ölçüm (PRF-AN-05).** Yeni politika `sla.missed_event` (varsayılan açık). Açıkken hedefi tutmayan ölçüm olay günlüğüne kendiliğinden "SLA ihlali" olayı yazar. Olayın referansı `<SLA kodu>:<dönem başlangıcı>`, önemi Orta, kaydedeni `system`, kaynağı ölçümün kaynağıdır. Aynı referansla ikinci olay açılmaz. Düzeltmeyle hedefin altına düşen ölçüm de olay açar. Yeni bildirim olayı `sla.missed` angajmanın iş sahibine ve tedarikçinin ilişki sahibine gider; işlemi yapan kişi kendine ileti almaz. Politika kapalıysa yalnızca bildirim gider. Sistem yolu (demo yüklemesi, geçmiş veri) olayı yazar, bildirim göndermez.
3. **Olay referansı (PRF-AN-09).** Dış referans aynı tedarikçide tekildir; büyük/küçük harf ve Türkçe karakter farkı gözetilmez. Elle veya MCP ile aynı referansla ikinci olay 409 alır; ileti var olan olayın numarasını verir ve MCP o kaydı günceller. Referanssız olay ve başka tedarikçideki aynı referans serbesttir. Eşzamanlı yazımda `db.lock` kullanılır.
4. **Olay özeti (PRF-AN-10).** Skor kartı yanıtına `events_by_severity` ve `events_total` eklendi. Firma 360 → Özet → "Son 12 ay" bölümü olay toplamını, önem ve tür kırılımını ve "Olayları listele" bağlantısını gösterir.
5. **Tamamlama denetimi (PRF-AN-12).** Yeni politika `review.require_all_criteria` (varsayılan açık): değerlendirme tüm etkin kriterler puanlanmadan tamamlanamaz; kapalıysa en az bir puan yeter. Takvim, skor kartı ve otomatik kontrol yalnızca tamamlanmış değerlendirmeyi saydığı için eksik değerlendirme vadeyi sıfırlamaz. Dönem bitişi başlangıçtan önce ve bugünden sonra olamaz.
6. **Kriter (PRF-AN-13).** Kriter ağırlığı 1–100 tamsayıdır. Pasif kritere yeni puan girilmez; pasif kriter tamamlamada zorunlu sayılmaz, geçmiş puanlar korunur.
7. **Sonuç kararı, dört göz ve atama (PRF-AN-14).**
   - Tamamlamada sonuç kararı zorunludur: Devam, Geliştirme planı, Uyarı, Çıkış önerisi (`outcome`). Devam dışındaki kararda en az 10 karakterlik eylem planı (`action_plan`) yazılır.
   - Yeni politika `review.approval_outcomes` (varsayılan Geliştirme planı, Uyarı, Çıkış önerisi): listedeki kararla tamamlanan değerlendirme "Onay bekliyor" (`submitted`) olur; puanlar ve karar değişmez. Değerlendiren dışındaki bir Tedarikçi Yöneticisi veya Yönetici onaylar (`POST /performance_reviews/{id}/approve`, tamamlanır) ya da en az 10 karakter gerekçeyle iade eder (`.../return`, taslağa döner). Boş liste onay adımını kaldırır.
   - Yeni alanlar: `outcome`, `action_plan`, `submitted_at`, `approved_by`, `approved_at`, `return_note`.
   - Yeni bildirim olayı `review.approval`: onaya gönderimde onaylayabilenlere; onay ve iadede değerlendirene ve ilişki sahibine.
   - İşlerim ve günlük özet: "Onayınızı bekleyen performans değerlendirmeleri", "Taslak veya iade edilen performans değerlendirmeleriniz" ve ilişki sahibine "Vadesi gelen performans değerlendirmeleri" (taslağı ya da onay bekleyeni olmayan; vadesi geçenler gecikmiş sayısına girer). Değerlendirmeyi kimin açacağı yine kısıtlanmaz.
8. **Şablon sürümü (PRF-AN-21).** `POST /survey_templates/{id}/publish` gövdesinde `retire_previous: true` gelirse aynı kodun daha küçük numaralı yayımda sürümleri Kullanımdan kalktı olur; her birine yerine geçen sürümle `RETIRE` izi yazılır, açık kampanyalar sürer. Yayımla penceresi seçeneği yalnızca yayımda önceki sürüm varsa ve işaretli gösterir. Seçenek verilmezse önceki sürüm Yayında kalır.
9. **Süzgeçle hedefleme (PRF-AN-23).** Toplu hedef ekleme `tier`, `segment`, `type_id`, `org_unit_id` (angajmanın birimi veya angajmanı kullanan birim), `criticality` (angajman kritikliği) ve `due` (takvimde anket vadesi geçmiş veya yaklaşan) süzgeçlerini birlikte (VE) uygular; `preview: true` eklemeden eşleşenleri döner. Arayüzde "+ Süzgeçle ekle" penceresi ve "Anket vadesi gelenler" düğmesi var. Angajman konulu kampanyada toplu eklemenin tedarikçiyi angajmandan alması düzeltildi.
10. **Davet ve hatırlatma (PRF-AN-24).** Yeni bildirim olayları `survey.invited` ve `survey.reminder`. Kampanya açılınca bekleyen davetlilere, açık kampanyaya sonradan eklenen davetliye davet iletisi gider (kişi başına bir kez). Yeni politika `survey.reminder_days` (varsayılan 3, 0–30; 0 kapatır): kapanışa bu kadar gün veya daha az kalan davetli katılımlı açık kampanyada yanıtlamamış davetliye sabah işinde hatırlatma gider; kişi ve kapanış tarihi başına bir kez, kapanış uzatılırsa yeniden.
11. **Davetli doğrulaması, birim ve dönem (PRF-AN-26).** Davetli etkin bir platform kullanıcısı olmalıdır (`people` doğrulaması; görünen ad veya e-posta kullanıcı adına çevrilir). Listede bir kişi bile eşleşmezse hiçbir davet eklenmez. Birim verilmezse kişinin tek birimi davete yazılır. Sonuçlar birim bazında davet, yanıt oranı ve anonim olmayan kampanyada yanıt sayısı ile ortalama puanı gösterir; anonim kampanyada yalnızca katılım gösterilir. Kampanyanın dönem sonu başından önce olamaz.
12. **Sinyal ve var olan risk (PRF-AN-32).**
    - Angajman konulu kampanyada sinyal referansının sonuna `:e<angajman kimliği>` eklenir; aynı tedarikçinin iki angajmanı ayrı sinyal ve ayrı risk üretir. Sinyalden açılan risk angajmana bağlanır. Tedarikçi kampanyasının referansı değişmedi.
    - Referans kampanya kodunu içermeye devam eder. Yeni kampanyanın sinyali için yeni risk açmak yerine, riski olmayan sinyal aynı tedarikçi ve kategorideki açık riske kanıt olarak bağlanabilir (`POST /survey_campaigns/{id}/risk-signals/link`). Sonuç ekranı bu riskleri önerir.
    - Yeni değiştirilemez tablo `tdr_risk_signal_links` (risk, referans, kampanya, özet, bağlayan, zaman; (risk, referans) tekil). Değerlendirilmiş risk "yeniden değerlendirilmeli" işaretlenir. Bağlı sinyalden yeni risk açılmaz, aynı sinyal ikinci kez bağlanmaz, kapatılmış riske bağlanmaz. Yetki risk açmayla aynıdır; riskin birim kapsamı denetlenir. Risk ayrıntısında "Anket sinyalleri" sekmesi bağlantıları gösterir.
13. **Yanıt izi (PRF-AN-35).** Yanıt başlatma `START`, gönderilmeden taslak kaydı `DRAFT` olarak kampanya üzerine denetim izine yazılır. Anonim kampanyada iz kişi, yanıt ve hedef bilgisi taşımaz; işlemi yapan "anonim" görünür.
14. **Dışa aktarım, eğilim ve skor kartı (PRF-AN-36).** `GET /survey_campaigns/{id}/results/export` sonuçları Excel'e aktarır (Özet, Sorular, Tedarikçiler, Birimler, Risk sinyalleri). Yetki ve anonimlik sonuç ekranıyla aynıdır; metin yanıtları ve kişi bilgisi yer almaz; `EXPORT` izi yazılır. Sonuç yanıtındaki `previous`, aynı şablon kodunun aynı konudaki bir önceki açılmış kampanyasının genel ve hedef bazında görünür puanını ve değişimi verir. Skor kartına `survey` (son 12 ayda yanıt almış en son kampanyanın puanı ve önceki kampanyadaki puanı) eklendi; kampanya okuma izni ister, MCP anahtarına dönmez. Firma 360 "Son 12 ay" bölümünde "Anket puanı" göstergesi olarak görünür.

**Sonuç.**
- Yeni politika parametreleri: `sla.missed_event`, `review.require_all_criteria`, `review.approval_outcomes`, `survey.reminder_days`; her birinin doğrulayıcısı vardır.
- Yeni bildirim olayları: `sla.missed`, `review.approval`, `survey.invited`, `survey.reminder`.
- Yeni tablo `tdr_risk_signal_links` (değişmez); `tdr_performance_reviews` tablosuna sonuç kararı ve onay alanları. Yeni bağımlılık yok.
- Varsayılanlar mevcut davranışı olabildiğince korur: Devam kararı onay istemez; tedarikçi kampanyasının sinyal referansı değişmedi.
- Tamamlama artık sonuç kararı ister; `POST /performance_reviews/{id}/complete` çağıran istemciler gövdeye `outcome` eklemelidir.

## K-066 Risk yönetiminin eksik işlevleri (Bölüm 04 [Eksik])

**Bağlam.** Analiz Bölüm 04'te 26 [Eksik] madde açıktı. İştah beyanının onayı serbest metindi, tolerans hiçbir kuralda kullanılmıyordu. Dönem sonucu canlı veriden hesaplanıyordu. Risk faaliyetinin etkinlik doğrulaması yoktu. KRİ gecikmesi, gözden geçirme kaydı ve hatırlatmaları eksikti. RCSA ve kayıp olayı sonuçları riske bağlanmıyordu. Nicel analizin dayanağı yoktu. Yönetim için tarihli bir risk raporu da yoktu. Önlem ağırlıkları, RCSA sapma eşiği ve bulgu süresi gibi değerler kodda sabitti (CLAUDE.md "süreç kuralını koda gömme").

**Karar.**
1. **İştah beyanı dört göz onayıyla yürürlüğe girer (RSK-AN-01).**
   - Kişinin açtığı beyan Taslak'tır ve etki doğurmaz. Hazırlayandan farklı bir Yönetici onaylar (`POST /risk_appetites/{id}/decide`: approve, reject, withdraw); red ve iade en az 10 karakter gerekçe ister.
   - Onaylı beyandaki değişiklik öneri olarak bekler (`pending_json`); beklerken ikinci öneri yapılamaz. Onaylanınca yeni sürüm olur.
   - Her onaylı sürüm değiştirilemez `tdr_risk_appetite_versions` kaydıdır. Onaylayan ve onay tarihi onaydan yazılır.
   - Risklerin iştah eşiği yalnızca onaylı ve etkin beyandan gelir. Kurulum, demo ve göç gibi sistem işlemleri beyanı onaylı yazar.
   - Bekleyen onay öteki Yöneticilerin İşlerim'inde listelenir ve `risk_appetite.approval` bildirimi gider.
2. **Tolerans kuralı (RSK-AN-02).** Artık riski onaylı beyandaki toleransı aşan riskin kabulü `risk.above_tolerance_acceptance` politikasına bağlıdır:
   - `block` (varsayılan): kabul reddedilir.
   - `senior_approval`: değerlendirenden farklı bir Yönetici, üst yönetim onayının dayanağını (`tolerance_reference`) yazarak kabul eder.
   - Tolerans ve dayanak karar kaydına yazılır. Pano, en yüksek riskler tablosu ve risk raporu tolerans aşımını ayrıca gösterir.
3. **Senaryo ve kriter aralığı (RSK-AN-05).** Senaryonun olasılık ve etkisi ile kriter seviyesi 1–5 tamsayıdır. Pasif senaryodan risk açılmaz.
4. **İştah gözden geçirmesi izlenir (RSK-AN-06).** GRC Takvimi'nde `appetite_review` olayı vardır. Sağlık kontrolüne `appetite_review_overdue` (orta) maddesi eklendi.
5. **Risk ve faaliyet içe aktarımı (RSK-AN-09).** `supplier_risks` (şirket + başlık; şirket boşsa `core.default_company`, `KEY_DEFAULTS`) ve `risk_actions` (risk + başlık) K-007 aktarım hattına eklendi. Yeni kayıtta kaynağın bütün kuralları uygulanır.
6. **Önlem ağırlıkları politikada (RSK-AN-16).** `risk.mitigation_weights` = `{"low": 20, "medium": 40, "high": 60, "partial_pct": 50}`. Değerler 1–100 tamsayıdır ve düşük ≤ orta ≤ yüksek olmalıdır. Sunucu hesabı ve önizleme aynı değeri kullanır.
7. **Değerlendirme dönemi (RSK-AN-18).**
   - Durum yalnızca Planlandı → Açık → Kapalı ilerler; aynı kapsamda tarihleri çakışan dönem reddedilir.
   - İlerleme `cycle_id` ile sayılır.
   - Kapanışta kapsam, ilerleme, risk listesi ve dönem sonu risk profili `result_json` alanına dondurulur (`closed_at`, denetim izinde `FREEZE`). Kapalı dönemin bağlamı bu anlık görüntüden okunur.
8. **Yeniden değerlendirme tetikleyicileri (RSK-AN-20).** Ortak işlev `flag_reassessment` şunlarda çalışır: kırmızı KRİ, riske eşlenmiş kontrolün başarısız testi, riske bağlanan yeni kayıp olayı ve sapan RCSA yanıtı.
   - Değerlendirilmiş riski işaretler ve nedeni `reassessment_reason` alanına yazar.
   - Sahibine `risk.reassessment_needed` bildirimi gönderir.
   - Olay son değerlendirmeden önce öğrenildiyse (`since`) işaret konmaz.
9. **Risk işleme faaliyeti (RSK-AN-24, 25, 27).**
   - DÖF kuralı (K-015 4b) uygulanır: Etkinlik doğrulamasına çözüm açıklamasıyla gidilir. Tamamlandı yalnızca doğrulamadan verilir. Doğrulayan faaliyet sahibinden farklı bir risk sahibi, Tedarikçi Yöneticisi veya Yönetici'dir ve not yazar (`verification_note`, `verified_by`, `verified_at`).
   - `risk_action.assigned` ve `risk_action.overdue` bildirimleri eklendi.
   - İlk faaliyette arayüz riski "Aksiyon alınıyor" yapmayı önerir. Açık faaliyeti olmayan işlemdeki risk sağlık kontrolünde (`risks_treatment_no_action`, düşük) görünür.
10. **KRİ takvimi (RSK-AN-29, 30).**
    - Sonraki ölçümün son günü sıklıktan ve `kri.grace_days` (varsayılan 10) politikasından hesaplanır (`GET /kris/{id}/schedule`). Geciken ölçüm İşlerim, sağlık kontrolü (`kris_overdue`) ve takvimde (`kri_due`) görünür.
    - Pasif göstergeye ölçüm girilmez.
    - Eşik veya yön değişince son ölçümün durumu yeniden yazılır (`KRI_RESTATUS`); ölçüm kaydı değişmez.
11. **Gözden geçirme (RSK-AN-32, 33).**
    - `risk.review_months` (kritik 3, yüksek 6, orta ve düşük 12 ay) yeni riskin varsayılan tarihini ve kabuldeki en geç tarihi belirler.
    - **Gözden geçirildi** (`POST /supplier_risks/{id}/review`) değiştirilemez `tdr_risk_reviews` kaydı yazar ve tarihi yeniler. Yeniden değerlendirilmeli riskte kullanılamaz.
    - `risk.review_notice_days` (varsayılan 14) içinde ve tarih geçince `risk.review_due` bildirimi gider.
12. **Öz değerlendirme (RSK-AN-34, 35, 40).**
    - Sapma eşiği `rcsa.divergence_threshold` (6), bulgu süresi `rcsa.finding_due_days` (60) politikadır.
    - Sapan yanıt riski işaretler. **Riske aktar** (`POST /rcsa_items/{id}/apply`) öz değerlendirmeyi kalem başına bir kez riske yazar.
    - Yanıt revizyonla değişir (`revision`); bulgu açıldıktan veya riske aktarıldıktan sonra kilitlenir.
    - `rcsa.reminder_days` (3) içinde ve son tarih geçince `rcsa.due` hatırlatması gider. Kapanışta yanıtsız kalem sayısı `unanswered_at_close` alanına yazılır.
13. **Kayıp olayları (RSK-AN-44, 45, 46).**
    - Riske bağlanan olay riski işaretler ve nicel analize öneri (`loss_basis`) verir.
    - Kapalı olayda tutar değişikliği ve yeniden açma gerekçe (`change_reason`, en az 10 karakter) ister.
    - `loss.notify_threshold` (1.000.000 TL) eşiğini ilk kez aşan olay için `loss.threshold` bildirimi gider. `loss.analysis_days` (30) günden uzun kök nedensiz olay sağlık kontrolüne (`losses_no_root_cause`) düşer.
    - Riske bağlı olayın şirketi riskin şirketidir.
14. **Nicel analiz (RSK-AN-47, 50, 51).**
    - İştah beyanına TL cinsinden yıllık kayıp eşiği (`appetite_tl`) eklendi; beklenen yıllık kayıp bununla karşılaştırılır ve aşım `QUANTIFY` izine yazılır.
    - Kabul edilmiş veya kapalı riskte analiz 409 ile reddedilir.
    - Girdilerin dayanağı (`basis`) ve gerekçesi (`rationale`) zorunludur.
15. **Isı haritaları ve dönemler arası profil (RSK-AN-54).** Risk Panosu içsel, artık ve hedef ısı haritasını gösterir. Artık görünümde etki korunur, olasılık = artık / etki. "Dönemler arası risk profili" son altı kapalı dönemin dondurulmuş profilini bugünle karşılaştırır.
16. **Risk raporu (RSK-AN-55, ISO 31000 6.7).**
    - **Risk Raporu** ekranı (`GET /risks/report`) canlı raporu üretir ve yazdırılır.
    - **Tarihli kaydet** (`POST /risk_reports`, yönetim seviyesi, yalnızca kullanıcı oturumu) içeriği SHA-256 özetiyle değiştirilemez `tdr_risk_reports` kaydına (RRP-yıl) mühürler. `GET /risk_reports/{id}/content` bütünlüğü yeniden doğrular.

**Sonuç.**
- Yeni politikalar (hepsi doğrulayıcılı):
  - `risk.mitigation_weights`, `risk.above_tolerance_acceptance`, `risk.review_months`, `risk.review_notice_days`
  - `kri.grace_days`
  - `rcsa.divergence_threshold`, `rcsa.finding_due_days`, `rcsa.reminder_days`
  - `loss.notify_threshold`, `loss.analysis_days`
- Yeni değiştirilemez tablolar: `tdr_risk_appetite_versions`, `tdr_risk_reviews`, `tdr_risk_reports`.
- Yeni alanlar:
  - İştah: `status`, `version`, `appetite_tl`, `approval_reference`, `prepared_by`, `pending_*`, `review_note`.
  - Risk: `reassessment_reason`. Karar: `tolerance`, `tolerance_reference`. Faaliyet: doğrulama alanları.
  - Dönem: `closed_at`, `result_json`. KRİ: `created_at`.
  - RCSA kalemi: `revision`, `applied_at`, `applied_by`. Kampanya: `unanswered_at_close`.
  - Kayıp olayı: `change_reason`. Nicel çalıştırma: `basis`, `rationale`.
- Yeni bildirim olayları: `risk_appetite.approval`, `risk.reassessment_needed`, `risk.review_due`, `risk_action.assigned`, `risk_action.overdue`, `rcsa.due`, `loss.threshold`. Günlük hatırlatma işleri: `risk_review_reminders`, `risk_action_reminders`, `rcsa_reminders`.
- Demo beyanları sistem işlemiyle onaylı yazılır. Demoda teknoloji beyanında Yöneticinin önerdiği bir eşik düşüşü onay bekler. Demoda tek Yönetici olduğundan bu öneriyi yalnızca geliştirme kimlik modu (`dev`) onaylayabilir. Gerçek kurulumda beyanı onaylamak için en az iki Yönetici gerekir.
- Önceden kaydedilmiş değerlendirme, ölçüm ve nicel çalıştırmalar değişmez. Yeni kurallar bundan sonraki işlemlere uygulanır.
- Var olan kapalı dönemler için dondurulmuş sonuç yoktur. Bu dönemlerin bağlamı eskisi gibi canlı hesaplanır.

## K-067 Kontrol ve uyumun eksik işlevleri (Bölüm 05 [Eksik])

**Bağlam.** Analiz Bölüm 05'te 24 [Eksik] ve 2 [Karar bekliyor] madde açıktı:
- Kontrol sahibi, uygulayıcı, devralan ve erişim gözden geçireni serbest metindi. Görev Görüntüleyiciye veya ayrılmış kişiye düşebiliyordu.
- Kontrolün sahibi değişince açık görevler eski kişide kalıyordu. Tamamlanmış görev düzeltilemiyordu.
- Denetçi testi tasarım ile işleyişi ayırmıyordu. Örneklem son 12 icrayla sınırlıydı; dondurulan örneklemde onaylayan yoktu.
- Birinci hat sonuçları, geçerli istisnalar ve yükümlülükler panoda ve izlenebilirlikte görünmüyordu. Yükümlülük durumu yıllar önceki testi geçerli sayıyordu.
- Değişiklik incelemesi, süresi dolan istisna, okundu beyanı ve erişim gözden geçirmesinde son adım veya hatırlatma yoktu.
- Göstergelerin geçmişi saklanmıyordu. Dış denetçi izlenebilirliği hiç göremiyordu.

**Karar.**
1. **Kütüphane ekranı (KNT-AN-03, 04).**
   - Kütüphane yanıtı her paketin resmî ilişki türlerini (`link_types`) verir. Ekran, NIST SP 800-53'ün 3509 resmî ilişkisinin tamamının "İlgili" olduğunu ve bu türün bulgu etkisi ve entegre denetim gruplaması üretmediğini yazar.
   - Paketler standartlar arası resmî çapraz eşleme içermez; ekran bunu söyler (`crosswalk_note`). Yayımlanmış bir eşleme (ör. NIST CSF 2.0 ↔ SP 800-53) kurumun kopyasından **Çapraz eşleme içe aktar** ile Eşdeğer, Alt küme, Üst küme veya Kesişir türüyle yüklenir.
   - Hangi resmî eşlemenin pakete konacağı kurumun kararıdır. Karar verilirse eşleme paket üretim betiğine (`scripts/build_standards.py`) eklenir. KNT-AN-03 [Karar bekliyor] olarak kalır.
   - K-023'ün sonucuna KVKK ve GDPR paketlerinin K-033 ile eklendiği yazıldı. Kılavuzdaki paket listesi güncellendi.
2. **Kontrol kişileri (KNT-AN-06, 14).**
   - Kontrol sahibi, uygulayıcı, görevi devralan ve olaya bağlı görevde seçilen atanan `control_task.person_roles` rollerinden (varsayılan Yönetici, Denetçi, Tedarikçi Yöneticisi, Birim Kullanıcısı) etkin, erişim süresi dolmamış bir iç kullanıcı olmalıdır. Form kişiyi listeden seçtirir.
   - Kural kişi alanı değiştiğinde uygulanır. Sonradan rolü değişen kayıtlı kişi, kontrolün diğer alanlarının düzenlenmesini engellemez.
   - Sistem işlemleri ve geliştirme kimlik modu bu denetime girmez (K-050 kişi alanlarıyla aynı). Boş liste denetimi kapatır.
3. **Açık görevlerin yeniden atanması (KNT-AN-07).** `control_task.reassign_on_change` (varsayılan açık):
   - Kontrolün sahibi veya uygulayıcısı değişince, önceki varsayılan kişiye açık olan görevler yeni uygulayıcıya, yoksa yeni sahibe geçer. Elle devredilmiş görev devralanda kalır.
   - Açık ve onay bekleyen görevlerin onaylayıcısı yeni sahip olur.
   - Her değişiklik görev geçmişine `ASSIGN` olarak yazılır. Görevi alan kişiye bildirim gider.
4. **İcra notu ve olaya bağlı görev (KNT-AN-13, 15).**
   - `control_task.note_required_results` (varsayılan istisna bulundu, yapılamadı, dönemde işlem yok) sonuçlarında icra notu zorunludur.
   - `control_task.event_requires_trigger` (varsayılan açık): olaya bağlı görev yalnızca görev üretimi "Olaya bağlı" veya "Sıklığa göre dönemsel" olan kontrolde başlatılır. Ekran düğmeyi diğer kontrollerde göstermez.
5. **Tamamlanmış görevi yeniden açma (KNT-AN-16).**
   - Yönetici `POST /control_tasks/{id}/reopen` ile tamamlanmış görevi açar: gerekçe en az 10 karakter, isteğe bağlı yeni son tarih geçmişte olamaz. Görev "İade edildi" olarak atanana döner; kişiye bildirim gider.
   - İlk icra (sonuç, sayılar, not, icra eden, onaylayan, zamanlar, kanıtlar) değiştirilemez `tdr_control_task_reopenings` kaydına yazılır. Denetim izine `REOPEN` yazılır.
   - Görevden açılmış bulgu kalır. Görev yeniden tamamlanınca ikinci bulgu açılmaz.
6. **Tasarım ve işleyiş ayrımı (KNT-AN-08).** Test sonucuna `design_result` (yeterli, yetersiz, değerlendirilmedi) eklendi; `status` işleyiş testidir. Tasarım yetersizse açıklama zorunludur ve işleyiş başarılı olsa da `control_test` bulgusu açılır.
7. **Örnekleme (KNT-AN-18).**
   - `GET /controls/{id}/population?from&to` aralıktaki bütün tamamlanmış icraları (en çok 1000), sonuç dağılımını ve önerilen örnek büyüklüğünü verir.
   - Öneri `control_test.sample_sizes` politikasından icra sıklığına göre gelir: günlük 25, haftalık 10, aylık 2, çeyreklik 2, yarıyıllık 1, yıllık 1, ihtiyaca göre 25. Popülasyondan büyükse popülasyon kadardır.
   - Ekranda **Rastgele seç** ve denetçi seçimi vardır. Test kaydı `sampling` (aralık ve yöntem) alır. Sunucu popülasyonu yeniden sayar, seçilen icraların aralıkta olmasını denetler. Aralık, popülasyon, önerilen ve seçilen sayı ve yöntem kaynağa dondurulur; seçilen icralarda onaylayan ve onay zamanı da dondurulur.
   - Örnek büyüklüğü seçilen icra sayısından küçük olamaz; boşsa seçilen sayı yazılır. Önerilenin altındaki seçim kaydedilir, uyarı verilir ve `below_suggested` olarak işaretlenir.
8. **Birinci hat sonucu ve istisnalar panoda (KNT-AN-19, 30).**
   - Uyum Panosunun kontrol tablosu her kontrolün son dönem icra sonucunu (`task_result`) ve geçerli istisnalarını gösterir. İstisnalı kontrol mor **İstisnalı** etiketi taşır; pano istisnalı kontrol sayısını verir.
   - Testi gecikmiş veya hiç test edilmemiş kontrolde son testten (test yoksa son 12 aydan) bu yana "İstisna bulundu" ve "Kontrol yapılamadı" icraları denetçiye uyarı olarak listelenir (`task_alerts`, en çok 10).
   - Yükümlülük durumu (md. 11) ve izlenebilirlik (md. 13) geçerli istisnayı ayrıca gösterir. Uygulanabilirlik bildiriminin "İstisnalar" sütunu zaten vardı; değişmedi.
9. **Veri kalitesi sonucu (KNT-AN-21).** Kontrole bağlı veri kalitesi kuralının sonucu yeni `data_quality` kaynağıyla ("Veri kalitesi (birinci hat ölçümü)") yazılır. Bu sonuç denetçi testinden ve iç otomatik çalıştırmadan ayrı görünür. Bu kaynak yalnızca veri kalitesi işleminden gelir; API ile gönderilemez.
10. **Yükümlülük incelemesi (KNT-AN-23, 24).**
    - Değişiklik incelemesi ve yükümlülük hatırlatmaları yeni `obligation.change_review` olayıyla gider.
    - **İncelemeyi tamamla** (`POST /obligations/{id}/complete-review`) yalnızca "İnceleniyor" yükümlülükte çalışır: sonuç (uygulanır / uygulanmaz), en az 10 karakter açıklama, isteğe bağlı yeni yürürlük ve sonraki gözden geçirme tarihi, yükümlülüğe eşli kontrollerden etkilenenler. Etkilenen kontrollerin sahiplerine bildirim gider. Sonuç denetim izine `REVIEW_COMPLETE` olarak yazılır ve yükümlülük ekranında **İnceleme geçmişi** olarak görünür. Yazma yetkisi değişiklik incelemesiyle aynıdır.
    - Envanter özeti "İnceleniyor" sayısını ve incelemedeki yükümlülükleri gösterir. Sahibin İşlerim'inde **Gözden geçirmem gereken yükümlülükler** listesi vardır.
    - Günlük iş, gözden geçirme tarihi `obligation.review_warning_days` (varsayılan 14) içine girince ve tarih geçince sahibine birer kez hatırlatır. Sağlık kontrolü `obligations_review_overdue` (orta) tarihi geçmiş veya 30 günden uzun süredir incelemede olan yükümlülükleri listeler.
11. **Yükümlülük durumu (KNT-AN-25).**
    - Durum yalnızca etkin kontrollerden hesaplanır. Etkin kontrol yoksa veya hiçbirinin güncel sonucu yoksa "Değerlendirilmedi"; başarısız sonuç veya açık bulgu varsa "Uyumsuz"; hepsi güncel testle başarılıysa "Uyumlu"; diğer durumlarda "Kısmen".
    - `obligation.stale_test_unassessed` (varsayılan açık): test sıklığına göre gecikmiş testin sonucu sayılmaz.
    - Uyumsuz olmayan ve kendisinin veya kontrollerinden birinin geçerli istisnası olan yükümlülük "İstisnalı"dır (`exception`). İstisnasız durum `base_state` olarak ekranda yazılır.
    - Ekran pasif ve testi gecikmiş kontrolleri ayrıca uyarır.
12. **Süresi dolan istisna (KNT-AN-29).**
    - Süresi dolan ve açık yenilemesi olmayan istisna, sahibi kapanışı teyit edene kadar sahibin İşlerim'inde ve `exceptions_expired_open` sağlık maddesinde kalır.
    - **Kapanışı teyit et** (`POST /policy_exceptions/{id}/confirm-closure`): sahip veya Yönetici gereksinimin nasıl yeniden uygulandığını yazar (en az 10 karakter). Yeni salt okunur alanlar `closure_confirmed_by`, `closure_confirmed_at`, `closure_note`; denetim izine `CONFIRM_CLOSURE` yazılır.
    - `exceptions.expiry_followup` (varsayılan açık): konu, olaya bağlı görev başlatılabilen manuel bir kontrolse süre dolunca kontrolün uygulayıcısına (yoksa sahibine) olaya bağlı kontrol görevi açılır (`followup_task_id`). Sahibe kapanış teyidi bildirimi her durumda gider.
13. **İzlenebilirlikte yükümlülük ve istisna (KNT-AN-42, 30).**
    - İzlenebilirlik zincirine **Yükümlülük / istisna** sütunu eklendi. Sütunda maddeye veya kontrollerine bağlı etkin yükümlülükler ile kontrollerin ve bu yükümlülüklerin geçerli istisnaları görünür.
    - Süzgeçte **Geçerli istisnası olan** ve **Yükümlülüğe bağlı** seçenekleri, özette bu satırların sayısı (`with_obligations`, `with_exceptions`) vardır. Dışa aktarımda **Yükümlülükler** ve **Geçerli istisnalar** sütunları vardır.
14. **Okundu beyanı (KNT-AN-31, 32).**
    - `attestation.reminder_days` (varsayılan 3): son tarihten önce beyan vermeyenlere bir kez hatırlatma gider. Son tarih geçince yeni `attestation.overdue` olayıyla kişiye, birim yöneticisine ve kampanyayı açana bir kez bildirim gider.
    - `attestation.auto_close_days` (varsayılan 30; 0 kapatmaz): kampanya son tarihten bu kadar gün sonra sistemce kapanır. Sonuç dosyası kanıt olur; kanıt açıklaması kampanyanın kendiliğinden kapandığını yazar.
    - **Yeni katılanları ekle** (`POST /attestation_campaigns/{id}/add-members`): açık kampanyaya, başlatmadan sonra işe başlayan veya hedef birime katılan etkin kişileri ekler ve bildirir. Kampanya ekranı bu kişileri sayar.
    - Doküman yeni revizyona geçtiyse kampanya ekranı uyarır (`revision_changed`). Sağlık kontrolü `attestations_outdated` (düşük), son beyan kampanyası eski revizyonda kalan politikaları listeler. Eski beyanlar silinmez; yeni kampanya önerilir.
15. **Erişim gözden geçireni (KNT-AN-35).**
    - Gözden geçiren `access_review.reviewer_roles` (varsayılan bütün roller) rollerinden etkin bir iç kullanıcı olmalıdır; dış denetçi olamaz. Form kişiyi listeden seçtirir.
    - Liste yüklenirken her satırın hesap adı veya kişisi platform kullanıcısıyla (kullanıcı adı veya tek eşleşen görünen ad) eşleştirilir ve `matched_user` alanına yazılır. Kendine karar yasağı hesap adına ve eşleşen kullanıcıya uygulanır; toplu "kalsın" bu satırları atlar.
16. **Erişim gözden geçirmesinin takibi ve uygulanması (KNT-AN-36).**
    - Yeni `access_review.due` olayı: son tarihten `access_review.reminder_days` (varsayılan 3) gün önce gözden geçirene bir kez, son tarih geçince haftada bir gözden geçirene ve açana. Sağlık kontrolü `access_reviews_overdue` (yüksek).
    - **Uygulandı** işareti not (`remediation_note`, en az 5 karakter) ister, isteğe bağlı kanıt (`remediation_evidence_id`) alır ve işaretleyeni (`remediated_by`) yazar.
    - `access_review.remediation_separation` (varsayılan açık): kararı veren kişi uygulandı işaretini koyamaz. Sonuç dosyasında **Uygulama notu** sütunu vardır.
17. **Platform erişim gözden geçirmesi (KNT-AN-39, 40).**
    - "Değiştirilsin" kararı uygulandı işaretlenirken hesabın güncel rolü, birimi, dış denetçi işareti, erişim sonu ve etkinliği başlangıç görüntüsüyle karşılaştırılır; fark yoksa işaret reddedilir. Bu kural K-051 md. 1 ile gelmişti (PLT-AN-12); KNT-AN-39 için ayrıca test eklendi.
    - Kişinin gözden geçireni olduğu açık platform erişim gözden geçirmeleri günlük özet e-postasında ayrı bölümdür.
18. **Gösterge geçmişi (KNT-AN-43).**
    - GRC günlük işi her ayın ilk çalışmasında göstergelerin görüntüsünü değiştirilemez `tdr_compliance_snapshots` kaydına yazar. Kurum geneli görüntü: kontrol sayısı, test tamamlanma, başarı, testi geciken, açık ve geciken bulgu, geciken DÖF, zamanında icra ve geciken görev, yükümlülük durumları, geçerli istisna. Kapsamdaki her standart için ayrı görüntü alınır. (Dönem, kapsam) tekildir.
    - Uyum Panosu ve GRC genel görünümü son 13 ayın eğilimini gösterir. Tablo genel API'de yalnızca listelenir.
19. **Dış denetçinin uyum görünümü (KNT-AN-44).** Yeni politika `external.compliance_view` (varsayılan kapalı). Kapalıyken dış denetçi izlenebilirlik ve Uyum Panosu yollarında 403 alır (önceki davranış). Açıkken:
    - `GET /grc/external-scope` atandığı denetimleri ve bu denetimlerin standartlarını verir.
    - İzlenebilirlik yalnızca bu standartlarda ve denetimlerin kapsam maddelerinde açılır. Kontroller denetimlerde planlananlardır; son sonuç ve açık bulgu yalnızca bu denetimlerin test sonuçları ve bulgularından gelir. Kontrol hedefi, risk, doküman, yükümlülük ve istisna boş döner ve dışa aktarıma girmez.
    - Uyum Panosu yalnızca atanmış bir denetimle (denetim bazlı görünüm) açılır; süreç süzgeci ve birinci hat bilgisi yoktur. Kurum geneli özet (`/grc/overview`) ve diğer iç uç noktalar kapalı kalır.
    - Denetim ataması kalkınca görünüm de kapanır.
    - Açıp açmamak kurumun kararıdır; değer Yönetim → Politika Parametreleri'nden değiştirilir. KNT-AN-44 [Karar bekliyor] olarak kalır.

**Sonuç.**
- Yeni politikalar (hepsi doğrulayıcılı):
  - `control_task.person_roles`, `control_task.note_required_results`, `control_task.event_requires_trigger`, `control_task.reassign_on_change`, `control_test.sample_sizes`
  - `obligation.stale_test_unassessed`, `obligation.review_warning_days`, `exceptions.expiry_followup`
  - `attestation.reminder_days`, `attestation.auto_close_days`
  - `access_review.reviewer_roles`, `access_review.reminder_days`, `access_review.remediation_separation`
  - `external.compliance_view`
- Yeni değiştirilemez tablolar: `tdr_control_task_reopenings`, `tdr_compliance_snapshots` (genel API'de yalnızca okunur).
- Yeni alanlar:
  - Test sonucu: `design_result`; kaynakta `data_quality`; `provenance.sampling`.
  - İstisna: `closure_confirmed_by`, `closure_confirmed_at`, `closure_note`, `followup_task_id`.
  - Erişim gözden geçirme kalemi: `matched_user`, `remediation_note`, `remediated_by`, `remediation_evidence_id`.
- Yeni uç noktalar: `POST /control_tasks/{id}/reopen`, `GET /controls/{id}/population`, `POST /obligations/{id}/complete-review`, `POST /policy_exceptions/{id}/confirm-closure`, `POST /attestation_campaigns/{id}/add-members`, `GET /grc/external-scope`.
- Yeni bildirim olayları: `obligation.change_review`, `attestation.overdue`, `access_review.due`. Günlük hatırlatma işleri: `obligation_reminders`, `attestation_reminders`, `access_review_reminders`. Aylık gösterge görüntüsü GRC günlük işinde alınır.
- Günlük özette yeni bölümler: platform erişim gözden geçirmeleri, kapanış teyidi bekleyen istisnalar, gözden geçirilecek yükümlülükler. İşlerim'de yeni listeler: kapanış teyidi bekleyen istisnalar, gözden geçirilecek yükümlülükler.
- Yeni sağlık maddeleri: `obligations_review_overdue`, `access_reviews_overdue`, `attestations_outdated`. `exceptions_expired_open` artık istisna "Süresi doldu" olunca boşalmaz.
- Değişen davranış nedeniyle yeni engeller:
  - Görüntüleyici, dış denetçi veya devre dışı kişi kontrol sahibi, uygulayıcı, görevi devralan ve erişim gözden geçireni olamaz.
  - "Dönemde işlem yok" sonucu not ister.
  - Görev üretimi kapalı kontrolde olaya bağlı görev başlatılamaz.
  - Erişim kararını veren kişi uygulandı işaretleyemez.

  Var olan kayıtlar değişmez; kurallar kişi alanı değiştiğinde ve yeni işlemlerde uygulanır.
- Yükümlülüklerin durumu yeni hesapla değişebilir: testi gecikmiş kontrolün sonucu artık sayılmaz, geçerli istisna "İstisnalı" gösterilir.
- Demo verisinde (sentetik) aylık gösterge görüntüleri, örneklemli ve tasarım değerlendirmeli testler, yeniden açılmış bir görev, sonuçlanmış ve süren değişiklik incelemesi, kapanış teyidi bekleyen ve teyit edilmiş istisnalar ve erişim kalemlerinde platform kullanıcısı eşleşmesi vardır.

## K-068 Denetim ve güvencenin eksik işlevleri (Bölüm 06 [Eksik])

**Bağlam.** Analiz Bölüm 06'da 23 [Eksik] madde açıktı. Ayrıca bir [Çelişki] kısmen giderilmişti (DNT-AN-31) ve iki [Karar bekliyor] madde vardı (DNT-AN-22, DNT-AN-41). Plan kapasitesi denetlenmiyordu; puan ağırlıkları ve plan eşikleri kodda sabitti. Program hedefi, gözden geçirmesi ve denetçi yetkinliği kayıt olarak tutulmuyordu. Ekip tarafsızlığı aranmıyordu ve durum geçişleri tabloyla sınırlanmıyordu. Çalışma kâğıdı test sonucuna bağlı değildi. Kök neden, yanıt gecikmesi ve katılmama kararı da eksikti. DÖF'te tür, etkinlik tarihi ve iade yoktu. Rapor yayımlanmıyor, SoA onaylanmıyordu. Sertifika süresi kendiliğinden dolmuyordu. Dış denetçinin okumaları izlenmiyordu, arşivin tarih süzgeci ise yalnızca test sonuçlarına uygulanıyordu. CLAUDE.md süreç kuralının politikada olmasını ister.

**Karar.**
1. **Plan kapasitesi (DNT-AN-03).** Planlanan iş yükü kapasiteyle karşılaştırılır. Süresi yazılmamış kalem `audit_plan.selection.default_days` (10) adam-günle sayılır. Kapasiteyi aşan plan ancak en az 10 karakterlik onay gerekçesiyle onaylanır; gerekçe `audit_plans.approval_note` alanına ve onay izine yazılır.
2. **Evren sinyalleri (DNT-AN-04).** Risk ve bulgu sinyali şu bağlardan gelir:
   - Birim: birimin riskleri ile birimin kontrol ve süreçlerinin bulguları.
   - Standart: maddelerine ve eşli kontrollerine bağlı bulgu ve riskler.
   - Uygulama: `audit_universe.ci_id` ile bağlanan CMDB kaydından etkilenen riskler ve onların bulguları. CMDB modülü kapalıyken bağ kurulamaz.

   Birim bağı son denetim hesabına da girer. "Diğer" türünde yalnızca doğal risk ve gecikme bileşeni vardır.
3. **Puan ve seçim politikada (DNT-AN-05).**
   - `audit_plan.weights`: inherent 8, risk 30, finding 3, finding_max 15, overdue 15; her biri 0–100.
   - `audit_plan.selection`: min_score 45, max_items 12, default_days 10.
   - İstek tek bir öneri için eşiği ve sınırı değiştirebilir.
   - Doğal risk 1–5, denetim sıklığı 1–120 ay dışında kaydedilmez.
4. **Program yönetimi (DNT-AN-07).**
   - Planda `objectives` (program hedefleri) ve `program_risks` (program riskleri) alanları vardır. Program riskleri onaydan sonra da güncellenir.
   - Onaylı veya kapanmış planda "Program gözden geçirmesi" (`POST /audit_plans/{id}/review`) en az 20 karakterlik not ister. Son gözden geçirme planda kalır, hepsi `REVIEW` izine yazılır (ISO 19011 md. 5.7).
   - Yeni tablo `tdr_auditor_competences`: kişi, standart (boşsa genel), yetkinlik (Baş denetçi, Denetçi, Teknik uzman, Aday denetçi), nitelik, geçerlilik sonu ve etkin alanları. Yalnızca Yönetici yazar. Kayıt uyarı üretir, engellemez.
5. **Ekip tarafsızlığı ve yetkinlik (DNT-AN-09).**
   - Baş denetçi ve denetçiler serbest metin kalır; adlar platform kullanıcısına çözülür.
   - Şu kişiler çakışma sayılır: denetlenen sürecin sahibi veya birim çalışanı, kapsamdaki kontrolün sahibi veya uygulayıcısı, tedarikçinin ilişki sahibi, denetlenenler arasında da yer alan kişi.
   - Çakışma ve geçerli yetkinlik kaydı eksikliği denetim özetinde gösterilir. Bu bilgi dış denetçiye gösterilmez.
   - `audit.independence`: `warn` (varsayılan) yalnızca uyarır. `block` ise çakışma varken denetim başlatılamaz ve tamamlanamaz.
6. **Kâğıt ve test sonucu (DNT-AN-12).**
   - `workpapers.execution_id` aynı denetimin ve kâğıdın kontrolünün test sonucunu gösterir.
   - Gözden geçirmeye gönderirken bağ yoksa kontrolün bu denetimdeki son sonucu bağlanır.
   - Kâğıttaki sonuç bağlı test sonucuyla çelişirse gönderim reddedilir. Çalışma alanı çelişkiyi işaretler.
7. **Durum geçişleri (DNT-AN-14).**
   - `audit.transitions` politikası her denetim durumundan geçilebilecek durumları listeler. Varsayılan geçişler: Planlandı → Devam ediyor veya İptal; Devam ediyor → Tamamlandı; Tamamlandı → Kapalı.
   - Doğrulayıcı sonuçlandırılmış denetimi yeniden açan ve başlamış denetimi Planlandı'ya döndüren tabloyu reddeder.
   - `audit.results_require_start` (açık): Planlandı durumundaki denetime test sonucu yazılmaz.
   - Çalışma alanı yalnızca izinli geçiş düğmelerini gösterir.
8. **Tek açık talep (DNT-AN-19).** "Denetimde kontrol başına tek açık talep" kuralı kanıt talebinin kayıt öncesi kuralındadır. Tekil kayıtta, toplu talepte ve güncellemede uygulanır.
9. **Kanıt süresi (DNT-AN-21).**
   - Günlük iş geçerlilik sonu geçen güncel kanıtı Süresi dolmuş yapar ve izine sistem olarak yazar.
   - Teslimde gösterilen mevcut kanıtı sunucu da denetler: güncel ve süresi geçmemiş olmalı, talebin kontrolüne bağlı ya da bu talebe daha önce teslim edilmiş olmalıdır.
10. **Kısıtlı kanıt ve dış denetçi (DNT-AN-22).**
    - Kısıtlı kanıt dış denetçiye varsayılan olarak görünmez.
    - Yükleyen, Denetçi veya Yönetici `POST /evidence/{id}/external-access` ile kanıtı açar veya kapatır. Açarken en az 10 karakter gerekçe yazılır; yeni alan `evidence.external_visible`, iz kaydı `EXTERNAL_ACCESS`.
    - Açılan kanıt yalnızca bağlı olduğu atanmış denetimin dış denetçisine görünür.
    - Hangi kanıtın açılacağı kurumun kararıdır. Madde [Karar bekliyor] olarak kalır.
11. **Kök neden (DNT-AN-25).** `finding.closure_requires_root_cause` (varsayılan bütün önemler) listesindeki önemde bulgu kök neden yazılmadan kapatılamaz (ISO 9001 md. 10.2.1). Boş liste kuralı kapatır.
12. **Atama bildirimleri (DNT-AN-26, DNT-AN-33).**
    - Bulgu ve DÖF atama bildirimleri K-062 md. 12 ile vardır.
    - Başarısız testin kendiliğinden açtığı bulgu da kontrol sahibine `finding.assigned` ile bildirilir.
13. **Yanıt süresi ve katılmama (DNT-AN-27).**
    - `finding.response_days` (14 gün, 1–180) yanıt süresini, `finding.due_days` (15/30/60/90 gün, önem azaldıkça artan) otomatik bulgunun hedef süresini verir.
    - Yanıt tarihi geçen bulgunun sahibine her gün `finding.response_overdue` hatırlatması gider.
    - `finding.disagreement_escalation` (açık): "Katılmıyor" yanıtı bulguyu Yönetici kararına yükseltir (`findings.escalation_*`). Yöneticilere `finding.escalated` gider ve karar İşlerim'de listelenir.
    - Yönetici `POST /findings/{id}/escalation` ile en az 10 karakterlik gerekçeyle karar verir: bulguyu sürdürür veya riski kabul eder. Risk kabulü bulguyu Kabul edildi yapar ve kapanış geçmişine yazar. Karar verilmiş bulgu yeniden yükselmez.
14. **DÖF iadesi (DNT-AN-31).**
    - Doğrulamadaki faaliyeti Yönetici veya Denetçi `POST /grc_actions/{id}/return` ile en az 10 karakterlik gerekçe yazarak iade eder.
    - Durum Üzerinde çalışılıyor olur. Gerekçe `return_note` alanında ve `RETURN` izinde kalır; sahibine `action.returned` gider.
    - Genel güncellemeyle doğrulamadan geri dönüş reddedilir. K-055 md. 5'teki "doğrulamadan geri çekme" de bu yola bağlanır; sahip geri çekmek isterse Denetçiden iade ister.
15. **DÖF türü ve etkinlik (DNT-AN-32).**
    - Yeni alanlar `action_type` (Düzeltme, Düzeltici faaliyet, Önleyici faaliyet; varsayılan Düzeltici), `effectiveness_due` ve `verification_execution_id`.
    - Seçilen yeniden test sonucu faaliyetin kontrolünde, faaliyet açıldıktan sonra kaydedilmiş ve Başarılı olmalıdır.
    - `action.verification_requires_test` (varsayılan boş) listesindeki öncelikte bu seçim zorunludur.
16. **Rapor yayımlama (DNT-AN-36).**
    - `POST /audits/{id}/report/publish` yalnızca sonuçlandırılmış denetimde ve mühürlü rapor sürümünden (K-048) çalışır. Yönetici veya Denetçi yayımlar; dağıtım listesi 1–50 alıcıdır.
    - Alıcı kullanıcı adı veya kurum dışı alıcının adı olabilir.
    - Yayım, değiştirilemez yeni tablo `tdr_audit_report_distributions` kaydına sürüm ve SHA-256 ile yazılır.
    - Platform kullanıcısı alıcılara `audit.report_published` gider. Dağıtım listesi dış denetçiye gösterilmez.
17. **Rapor ayrıntıları (DNT-AN-37).**
    - Test sonuçlarında test tarihi, örnek ve istisna sayısı ile sonuca dondurulmuş kanıt sürümleri (kod, sürüm, SHA-256) gösterilir.
    - Plan dışı test edilen kontroller ayrı bölümdür ve özet şeridinde sayılır.
18. **SoA onayı (DNT-AN-38).**
    - Yeni alan `clauses.inclusion_justification` (dahil etme gerekçesi). SoA gerekçesi boş uygulanabilir madde sayısını gösterir.
    - Yönetici `POST /standards/{id}/soa/approve` ile en az 10 karakterlik notla onaylar. İçerik (standart, satırlar, sayımlar) değiştirilemez yeni tablo `tdr_soa_versions` kaydına SHA-256 ile saklanır.
    - `GET /standards/{id}/soa?version=N` onaylı sürümü mühür doğrulamasıyla açar; CSV'ye mühür satırı eklenir.
    - Son onaydan sonra değişen SoA uyarıyla gösterilir.
19. **Gecikmiş test (DNT-AN-40).** `soa.stale_tests_partial` (açık): test sıklığına göre gecikmiş kontrolün Başarılı sonucu maddeyi "Uygulanıyor" yapmaz, madde "Kısmen" olur. Satır "test gecikti" işareti, CSV "Testi gecikmiş" sütunu taşır.
20. **Dış denetçi ve SoA (DNT-AN-41).**
    - `audit.external_soa` varsayılan olarak kapalıdır. Açılınca dış denetçi atandığı denetimin kapsamındaki standartların SoA'sını salt okunur görür.
    - Satırda yalnızca atandığı denetimlerde geçen kontroller listelenir; istisna ve gecikme ayrıntısı gizlenir.
    - Seçim kurumundur. Madde [Karar bekliyor] olarak kalır.
21. **Sertifika süresi (DNT-AN-42).** Günlük iş geçerlilik sonu geçen Geçerli veya Askıda sertifikayı Süresi doldu yapar, iz kaydına yazar ve sahibine bir kez bildirir. Süresi doldu sertifikaya hatırlatma gitmez.
22. **Sertifika kuralları (DNT-AN-44).**
    - Gözetim tarihi veriliş tarihiyle geçerlilik sonu arasında olmalıdır.
    - Son denetim Belgelendirme türünde olmalıdır.
    - Kanıt kaydı yapanın görebildiği kanıtlardan seçilir.
    - Belgelendirme denetimi tamamlanınca kapsamındaki standardın Geçerli veya Askıdaki sertifikasında son denetim kendiliğinden bu denetim olur. Sertifikada şirket seçiliyse aynı şirketin denetimi aranır.
23. **Dış denetçi okuma izi (DNT-AN-48).**
    - `audit.external_read_log` (açık): dış denetçinin başarılı her GET isteği `READ` olarak, yol ve sorguyla iz kaydına yazılır. Meta veri, kılavuz ve oturum bilgisi sayılmaz; dosya indirme `DOWNLOAD` olarak kalır.
    - Erişim sonu hatırlatması K-062 md. 5 ile vardır (`platform_access.expiring`).
24. **Arşiv süzgeci (DNT-AN-49).**
    - Tarih süzgeci denetimlere (dönemi aralıkla kesişen), bulgulara ve kanıtlara (kayıt tarihi) da uygulanır. Tarih YYYY-AA-GG biçiminde olmalıdır.
    - Sınıra takılan bölümler `summary.truncated_sections` içinde döner ve ekranda ayrı ayrı uyarılır.
25. **Dış denetçinin meta verisi (DNT-AN-50).** Meta veri dış denetçiye yalnızca izinli yollardaki kaynakları döner. `can_write` yanlıştır ve yalnızca okuma izni vardır. Menü ve düğmeler buna göre çizilir.

**Sonuç.**
- Bölüm 06'daki [Eksik] maddelerin tamamı ve DNT-AN-31 giderildi. DNT-AN-22 ve DNT-AN-41'de seçim kurumundur: kısıtlı kanıt kanıt ekranındaki "Dış denetçiye aç / kapat" düğmesiyle, SoA erişimi Yönetim → Politika Parametreleri → `audit.external_soa` ile açılır.
- Yeni süreç seçimleri Politika Parametreleri'ndedir ve her birinin doğrulayıcısı vardır: `audit_plan.weights`, `audit_plan.selection`, `audit.independence`, `audit.transitions`, `audit.results_require_start`, `finding.closure_requires_root_cause`, `finding.due_days`, `finding.response_days`, `finding.disagreement_escalation`, `action.verification_requires_test`, `soa.stale_tests_partial`, `audit.external_soa`, `audit.external_read_log`.
- Yeni değiştirilemez kayıtlar `tdr_audit_report_distributions` ve `tdr_soa_versions`'tır. Yeni olaylar `finding.response_overdue`, `finding.escalated`, `action.returned` ve `audit.report_published`'tır.
- Değişen davranış nedeniyle yeni engeller var:
  - Varsayılan bütün önemlerde bulgu kök nedensiz kapanmaz.
  - Devam eden denetim iptal edilmez.
  - Planlandı durumundaki denetime test sonucu yazılmaz.
  - Doğrulamadaki DÖF yalnızca gerekçeli iadeyle geri döner.
  - Kısıtlı kanıt dış denetçiye ayrı izinle açılır.
  - Kapasiteyi aşan plan gerekçesiz onaylanmaz.

  Mevcut kurulumlarda kural istemeyen kurum ilgili politikayı değiştirir.

## K-069 İş sürekliliği ve kriz yönetiminin eksik işlevleri (Bölüm 07 [Eksik])

**Bağlam.** Analiz Bölüm 07'de 24 [Eksik] madde açıktı. Bir madde de (BCM-AN-10) [Karar bekliyor] durumundaydı. Açık konular:
- BİA ve planda iade, onay kuyruğu ve sürüm görüntüsü;
- yapılandırılmış kaynak gereksinimleri ve bağların kaldırılması;
- RTO/RPO ve tedarikçi taahhüdü tutarlılığı; strateji seçenekleri;
- tatbikat programı, katılımcılar ve plana geri besleme;
- kriz görevlerinin atanması, gecikmesi ve etkilenen süreçler;
- tedarikçi tarafından görünürlük.

Kural değişikliği içeren maddeler için karar gerekir. Kurum seçimi gerektiren noktalar, kurumun değiştirebileceği politika parametrelerine bağlandı.

**Karar.**
1. **BİA iadesi ve Onayda kilidi (BCM-AN-01).**
   - Onayda olan BİA'yı Yönetici veya Tedarikçi Yöneticisi "İade et" ile taslağa döndürür. Hazırlayan ve sahip iade edemez.
   - En az 10 karakterlik gerekçe istenir. Gerekçe kayıtta (`return_note`) ve denetim izinde (`RETURN`) durur, yeni onayda temizlenir. Hazırlayana ve sahibe bildirim gider.
   - Taslak dışındaki her durumda BİA'nın alanları, etki matrisi, bağları ve kaynakları sunucuda kilitlidir (409).
2. **Sürüm görüntüsü (BCM-AN-02).** Her onayda içerik değiştirilemez `tdr_bcm_versions` kaydına yazılır.
   - BİA için: kayıt, etki matrisi, etkin uygulama, tedarikçi, risk ve kaynak bağları.
   - Plan için: kayıt, etkin adımlar ve uygulamalar, kapsam BİA'ları ve strateji seçenekleri.
   - BİA'nın sürüm numarası (`version`) her onayda bir artar; plan kendi "1.0, 1.1" sürümünü kullanır.
   - Kayıt ekranında "Sürümler" sekmesi bulunur. Bu karardan önce onaylanmış kayıtların görüntüsü yoktur; ilk görüntü sonraki onayda oluşur.
3. **RTO ve RPO tutarlılığı (BCM-AN-05).** CMDB öğesine yerel `backup_interval_hours` (Yedekleme aralığı, saat) alanı eklenir; senkron bu alanı değiştirmez. Şu durumlar BİA açığıdır:
   - gereken RTO, BİA RTO'sundan uzun;
   - yedekleme aralığı RPO'dan uzun veya tanımsız.

   Açık bir uyarıdır, kaydı engellemez.
4. **Kaynak gereksinimleri (BCM-AN-06).** Yeni tablo `tdr_bia_resources`.
   - Alanlar: tür (personel, konum / tesis, ekipman, hayati kayıt, diğer), ad, miktar, gerektiği süre (saat), not.
   - Hayati kayıt veri kataloğundaki tabloya (`data_table_id`) bağlanabilir. Veri yönetişimi modülü kapalı olabileceği için bu bağ düz tamsayıdır; varlığı kayıtta denetlenir.
   - Eski serbest metin alanları özet olarak kalır.
5. **Bağ ve satır kaldırma (BCM-AN-07, 17).** Şu tablolara `status` (`active`, `removed`) eklenir: `bia_applications`, `bia_suppliers`, `bia_risks`, `bia_resources`, `bc_plan_steps`, `bc_plan_applications`. Silme uç noktası eklenmez (K-009).
   - Kaldırılmış satır şuralara girmez: açıklar, pano, sağlık kontrolü, CI ve soy kütüğü ekranları, Firma 360, sürüm görüntüsü, kriz görevleri. "Geri al" ile döner.
   - Aynı bağ ikinci kez eklenmez.
   - Satırın üst kaydı (`bia_id`, `plan_id`, `exercise_id`) değiştirilemez; böylece eski kaydın kilidi aşılamaz.
6. **BİA açıkları (BCM-AN-08).** Özet sekmesinde "Açıklar" bölümü şunları gösterir:
   - açık CI riski;
   - açık tedarikçi riski (dolaylı dahil);
   - md. 3 ve md. 24'teki uyumsuzluklar;
   - onaylı BİA'yı kapsayan planın olmaması.
7. **BİA'dan risk (BCM-AN-09).** `POST /bias/{id}/risk` taslak BİA'dan risk açar.
   - Riskin kaynağı "İş etki analizi"dir (`source = bia`, `origin_ref = bia:<kod>`).
   - Süreç, şirket ve birim BİA'dan gelir. Sahip boşsa BİA sahibi, etkilenen hizmet boşsa süreç adı yazılır.
   - Risk BİA'ya bağlanır.
   - BİA ve risk yazma yetkisi ile BİA'nın birim kapsamı birlikte aranır.
   - Risk ekranında "İlgili BİA'lar" bölümü bulunur.
8. **Tek geçerli BİA (BCM-AN-10).** Yeni politika `bcm.single_valid_bia` (varsayılan açık).
   - Aynı süreç ve şirket için yeni BİA onaylanınca önceki onaylı BİA "Yerini yenisi aldı" (`superseded`) olur. `superseded_by` yenisini gösterir; denetim izine `SUPERSEDE` yazılır.
   - Bu durum son durumdur ve kayıt değişmez.
   - Geçerli BİA'yı kullananlar: süreç haritası, plan hedef süresi, krizin etkilenen BİA'ları ve plan uyarıları. Pano, kritiklik ve maruziyet listelerinde eski BİA sayılmaz.
   - Kurum birden çok geçerli BİA istiyorsa parametreyi kapatır.
9. **Plan onay akışı (BCM-AN-13).** Planda "Onaya gönder" ile `in_review` durumu açılır.
   - Onay ve gerekçeli iade yalnızca bu durumda, BİA ile aynı dört göz kuralıyla yapılır.
   - Onaydaki planın kendisi, adımları, uygulamaları, strateji seçenekleri ve kapsamı kilitlidir.
   - İşlerim'de "Onay bekleyen süreklilik planları" listelenir (yönetim seviyesine; kendi kayıtları hariç). Günlük özette aynı bölüm, panoda onay bekleyen plan sayısı görünür.
   - Yeni olay `bcm.approval` (varsayılan e-posta). Gönderimde onaylayıcılara, onay ve iadede hazırlayan ve sahibe gider. BİA için de geçerlidir.
10. **Plan ön koşulları (BCM-AN-14).** Gönderim ve onayda şunlar aranır:
    - `bcm.plan_required_fields` alanları. Varsayılan: kapsam, devreye alma ölçütü, strateji, ekip, iletişim. Seçilebilecek diğerleri: bağlı doküman ve `selected_strategy` (en az bir seçilmiş strateji seçeneği).
    - En az bir etkin adım (her zaman).
    - `bcm.plan_bia_required_types` türlerinde (varsayılan `bcp`, `drp`, `pandemic`) kapsamda en az bir onaylı BİA.

    Eksikler plan ekranında listelenir. İki liste de kurumun seçimidir.
11. **Kurtarılacak uygulamalar (BCM-AN-16).** Hedef RTO ≥ 0 olmalıdır. Kurtarma sırası 1'den başlar ve etkin satırlarda tekildir. Plan ekranındaki "Tutarlılık uyarıları":
    - kapsam BİA'sının uygulama bağımlılığı planda yok;
    - uygulamanın hedef RTO'su BİA gereksiniminden (gereken RTO, yoksa BİA RTO'su) uzun;
    - kapsamdaki BİA'nın yerini yenisi aldı.

    Uygulama karşılaştırması `bcm.plan_bia_required_types` türlerinde yapılır. Uyarılar onayı engellemez.
12. **Adım ve uygulama sırası (BCM-AN-17).**
    - Etkin satırlar kaldırma ve geri almada 1'den yeniden numaralanır; geri alınan satır sona eklenir.
    - `POST /bc_plans/{id}/order` sırayı değiştirir: yalnızca taslakta, etkin satırların tamamıyla. Denetim izine `ORDER` yazılır.
    - Kaldırılan adım krizde göreve dönüşmez.
13. **Strateji seçenekleri (BCM-AN-18).** Yeni tablo `tdr_bc_strategies`.
    - Alanlar: plan, isteğe bağlı kapsam BİA'sı, başlık, tür, açıklama, kurtarma süresi (saat), tahmini maliyet (`DECIMAL`), kaynak gereksinimi, karar (önerildi, seçildi, reddedildi), gerekçe.
    - Seçim ve ret en az 10 karakterlik gerekçe ister.
    - Seçenek yalnızca taslak planda değişir.
    - Seçilen seçeneğin kurtarma süresi kapsamdaki en kısa RTO'dan uzunsa uyarı verilir.
14. **Tatbikat bulgusu rolleri (BCM-AN-21).** Yeni politika `bcm.exercise_finding_roles` (varsayılan Yönetici, Denetçi, Tedarikçi Yöneticisi; liste boş olamaz).
    - Bulgu ucu kullanıcı oturumu ve tatbikat okuma yetkisi ister.
    - İptal edilen tatbikattan bulgu açılmaz.
    - Bulgu GRC'de açılır; DÖF akışı ve etkinlik doğrulaması Bölüm 06 kurallarıyla sürer.
15. **Tatbikat programı (BCM-AN-22).** Yeni tablo `tdr_bc_exercise_programs` (`TAP-YYYY`).
    - Alanlar: dönem, sorumlu, durum (taslak, yürürlükte, kapandı), hedefler, en az tür sayısı.
    - Tatbikat `program_id` ile programa bağlanır. Tarihi dönem içinde olmalıdır. Kapanmış programa tatbikat eklenmez; kapanmış programda yalnızca not değişir.
    - `GET /bc_exercise_programs/{id}/context` kapsamayı hesaplar: sınanan, planlanan ve programda tatbikatı olmayan onaylı planlar, tür çeşitliliği, yanıt oranı.
    - Tatbikat yalnızca onaylı plana açılır. Gerçek olay kaydı kriz kapanışında sistemce açılır ve bu koşula girmez.
16. **İptal gerekçesi (BCM-AN-23).** `cancel_reason` en az 10 karakterdir. İptal edilen tatbikat şuralarda görünür: panoda (bu yıl), GRC Takvimi'nde ("İptal:" önekiyle) ve programda.
17. **Plana geri besleme (BCM-AN-24).**
    - Başarılı olmayan tamamlanmış tatbikat, plan sahibine `bcm.exercise_feedback` (varsayılan e-posta) gönderir.
    - Plan onayından sonra böyle bir tatbikatı olan onaylı plan, "Gözden geçirildi" veya revizyona kadar sahibin İşlerim'inde ("Tatbikat sonrası gözden geçirilecek planlarım") ve plan ekranında kalır. Günlük özette de bu bölüm vardır.
    - Tatbikat bulgusuna süreç önerilir: planın en kısa RTO'lu geçerli BİA'sının süreci. Şirket önerisi planın şirketidir.
    - Risk bağı otomatik verilmez.
18. **Katılımcılar (BCM-AN-25).** Yeni tablo `tdr_bc_exercise_participants`.
    - Alanlar: ad, ekipteki rol, iletişim, yanıt, yanıt süresi (dk), not.
    - Tatbikat Planlandı değilse kayıt değişmez.
    - Yanıt oranı, yanıt bekleyenler hariç hesaplanır.
    - Katılımcı kurum dışından olabileceği için kişi alanı değildir.
19. **Kriz görevi ekleme, atama ve güncelleme (BCM-AN-29).** Kriz ekibi (yönetim seviyesi) ve kriz lideri şu uçları kullanır:
    - `POST /bc_incidents/{id}/tasks`: plan dışı görev ekler.
    - `POST /bc_incident_tasks/{id}/assign`: tamamlanmamış görevi yeniden atar.
    - `POST /bc_incidents/{id}/update`: lider, önem, açıklama, etkilenen BİA'lar, şirket, kayıp olayı ve ITSM kaydını değiştirir.

    Kurallar:
    - Lider devri, önem ve açıklama değişikliği, plan dışı görev ve atama günlüğe kendiliğinden yazılır. Yeni lidere bildirim gider.
    - Başlık değişmez.
    - Kapanmış krizde yalnızca kayıp olayı ve dış kayıt numarası bağlanır.
    - "Yeniden etkin" arayüzde bir düğmedir.
20. **Atama bildirimi ve gecikme (BCM-AN-30).**
    - Görevin hedef zamanı (`due_at`), ilan ya da eklenme anı ile hedef sürenin toplamıdır.
    - Yeni olaylar: `crisis.task_assigned` ve `crisis.task_overdue` (varsayılan e-posta).
    - Sorumlu bir kullanıcıya çevrilebiliyorsa atama bildirimi gider; rol adına gitmez.
    - Gecikme uyarısı sorumluya ve lidere, görev başına bir kez gider. Günlük özeti beklemez: yeni acil uyarı kaydı (`modules.urgent`), her bildirim iletiminde (yaklaşık 10 dakikada bir) iletimden önce çalışır.
    - Kriz odasında gecikme süresi ve "Geciken görev" sayısı görünür. Günlük özette "Kriz görevleriniz" bölümü vardır.
21. **Etkilenen süreçler, kayıp olayı, ITSM kaydı ve hedef kitle (BCM-AN-32, 34).**
    - Yeni tablo `tdr_bc_incident_bias`. Planların kapsadığı geçerli onaylı BİA'lar ilanda kendiliğinden (`plan`), diğerleri elle (`manual`) eklenir.
    - Kriz odasında her BİA için RTO geri sayımı görünür: ilandan başlar, kurtarma anında durur.
    - Krize `loss_event_id` (kayıp olayı) ve `external_ref` (ITSM büyük olay numarası, serbest metin) eklenir. ITSM kaydı ServiceNow'dan okunmaz, oraya yazılmaz; K-027 (7) değişmez.
    - Günlükte İletişim kaydı `audience` ister: çalışanlar, müşteriler, düzenleyici kurum, basın / kamuoyu, tedarikçiler, diğer.
    - Çağrı ağacı yanıt takibi tatbikat katılımcılarında tutulur (md. 18).
22. **Firma 360 Süreklilik sekmesi (BCM-AN-35).** `GET /suppliers/{id}/continuity` ve Firma 360'taki "Süreklilik" sekmesi şunları gösterir:
    - tedarikçiye doğrudan veya dolaylı (md. 25) bağımlı BİA'lar (arşivlenmemiş ve yerini yenisine bırakmamış olanlar);
    - her BİA'nın kritikliği, RTO'su, MTPD'si, taahhüdü ve alternatifi;
    - kritik / yüksek BİA sayısı ve en kısa onaylı RTO;
    - bu BİA'ları kapsayan onaylı planlar.
23. **Angajman tutarlılığı (BCM-AN-37).** Tedarikçi bağımlılığında seçilen angajman o tedarikçiye ait olmalıdır; `before_save` kancası denetler.
24. **Tedarikçi taahhüdü ve tek kaynak (BCM-AN-38).** `bia_suppliers` tablosuna `committed_rto_hours` (≥ 0) ve `alternative` (`none`, `possible`, `ready`) eklenir. Şu durumlar BİA açığıdır:
    - taahhüt BİA RTO'sundan uzun;
    - kritik / yüksek BİA'da alternatif yok ya da belirtilmemiş.

    SLA tanımlarıyla (Bölüm 03) otomatik eşleme yapılmaz; taahhüt sözleşmeden elle girilir.
25. **Dolaylı tedarikçi (BCM-AN-39).** BİA'nın etkin uygulama bağlarındaki CI'ların "Destek veren tedarikçi"si (`cmdb_cis.supplier_id`), doğrudan bağlı değilse dolaylı bağımlılık olarak gösterilir. Açık riskleri BİA açığına girer. Dolaylı bağımlılık kayıt açmaz; taahhüt veya alternatif kaydedilecekse tedarikçi doğrudan eklenir.

BCM-AN-26 (kriz görevlerinin ServiceNow'da izlenmesi) bu kararın dışındadır ve karar beklemeye devam eder.

**Sonuç.**
- BİA ve plan dört gözle onaylanır veya gerekçeyle iade edilir. Her onaylı sürüm değiştirilemez görüntüyle okunur.
- Bağ ve satırlar silinmeden kaldırılır; kayıt geçmişi bozulmaz (K-009). Eski verideki bağlar ve satırlar "Etkin" sayılır.
- Kurum seçimleri politika parametrelerindedir ve her birinin doğrulayıcısı vardır: `bcm.single_valid_bia`, `bcm.plan_required_fields`, `bcm.plan_bia_required_types`, `bcm.exercise_finding_roles`.
- Yeni bildirim olayları (varsayılan e-posta): `bcm.approval`, `bcm.exercise_feedback`, `crisis.task_assigned`, `crisis.task_overdue`. Kriz görevi gecikmesi günlük özeti beklemez.
- Yeni tablolar:
  - `tdr_bia_resources`
  - `tdr_bc_strategies`
  - `tdr_bc_exercise_programs`
  - `tdr_bc_exercise_participants`
  - `tdr_bcm_versions` (değiştirilemez)
  - `tdr_bc_incident_bias`
- Yeni alanlar:
  - `bias.version`, `return_note`, `superseded_by`
  - `bc_plans.return_note`
  - `bia_suppliers.committed_rto_hours`, `alternative`
  - `status` (altı bağ / satır tablosunda)
  - `bc_exercises.program_id`, `cancel_reason`
  - `bc_incidents.loss_event_id`, `external_ref`
  - `bc_incident_tasks.due_at`
  - `bc_incident_log.audience`
  - `cmdb_cis.backup_interval_hours`
- Yeni uç noktalar:
  - `POST /bias/{id}/risk`
  - `POST /bc_plans/{id}/order`
  - `GET /bc_exercise_programs/{id}/context`
  - `GET /suppliers/{id}/continuity`
  - `POST /bc_incidents/{id}/tasks`
  - `POST /bc_incidents/{id}/update`
  - `POST /bc_incident_tasks/{id}/assign`
- Kriz görevleri ServiceNow'a yazılmaz; ITSM kaydı numarası yalnızca başvurudur.
- Kurallar `tests/test_bolum07_eksik.py` ile denetlenir. Kullanım kılavuzu (`23-is-surekliligi.md` ve rol kılavuzları) ve demo verisi bu kararla birlikte güncellendi.

## K-070 Süreç, doküman ve CMDB yönetiminin eksik işlevleri (Bölüm 08 [Eksik])

**Bağlam.** Analiz Bölüm 08'de 22 [Eksik] madde açıktı; bir madde (SDV-AN-36) kısmen giderilmişti. Açık konular:
- süreç sahibinin kullanıcıya bağlanması, kategori pasifleştirme, süreç tanımının dönemsel gözden geçirilmesi;
- girdi/çıktı bağlarının pasif süreç, dış taraf firması ve dokümanla tutarlılığı;
- dış kaynaklı doküman, klasör ağacı ve kategori klasörleri;
- onay akışında kişi kuralları ve hedef süre; revizyon nedeninin kayda bağlanması; okundu beyanının yenilenmesi;
- saklama süresi dolan arşiv dokümanı için imha kararı; doküman hiyerarşisinin sağlık kontrolü;
- CMDB ilişkilerinin kaldırılması ve elle ilişki; senkron tazeliği; kural verisi eksik CI; kural riski bildirimi, kritiklik artışı ve destek bitişi uyarı süresi.

Kurum seçimi gerektiren noktalar, kurumun değiştirebileceği politika parametrelerine bağlandı.

**Karar.**
1. **Süreç sahibi (SDV-AN-02).** Kod değişikliği gerekmedi. Süreç sahibi K-050'den beri kullanıcı listesinden seçilen kişi alanıdır: platform kullanıcısı olmayan veya devre dışı kişi kaydedilmez, görünen ad kullanıcı adına çevrilir. Sonradan devre dışı kalan sahip "Devre dışı veya erişim süresi dolmuş kullanıcıya atanmış açık kayıt" sağlık maddesinde görünür. Davranış testle sabitlendi.
2. **Kategori pasifleştirme (SDV-AN-03).**
   - Kendisinde veya alt kategorilerinde aktif süreç olan kategori pasifleşmez (400; ileti süreçleri sayar).
   - Boş kategori pasifleşince alt kategorileri de pasifleşir; her biri denetim izine yazılır.
   - Pasif kategori sürece seçilmez; pasif üst kategorinin altında kategori açılmaz veya etkinleştirilmez.
3. **Süreç tanımının gözden geçirilmesi (SDV-AN-05).**
   - Süreçte `review_date` (sonraki gözden geçirme), `last_reviewed_at`, `last_reviewed_by` alanları; değiştirilemez yeni tablo `tdr_process_reviews` (kim, ne zaman, not, önceki ve sonraki tarih).
   - Yeni politika `process.review_months` (1–60 ay, varsayılan 12). Yeni sürecin ilk tarihi buradan gelir; alan eklenmeden önce açılmış aktif süreçlere başlangıçta bir kez tarih yazılır.
   - `POST /api/tdr/processes/{id}/review`: süreç sahibi (en az yazma seviyesi) veya Yönetici, en az 10 karakterlik notla. Sonraki tarih ileri alınır, denetim izine `REVIEW` yazılır.
   - Tarihi yaklaşan veya geçen süreç sahibin İşlerim'inde (`processes_to_review`) ve günlük özette; tarihi geçen süreç "Gözden geçirme tarihi geçmiş süreçler" sağlık maddesinde. Süreç kartında "Gözden geçirildi" düğmesi ve "Gözden geçirme geçmişi" bölümü bulunur.
4. **Girdi/çıktı bağının uçları (SDV-AN-06, 07, 08).**
   - Yeni bağda ve pasif bağın yeniden etkinleştirilmesinde uçtaki süreç aktif olmalıdır.
   - Dış uç isteğe bağlı olarak firma ilişki türüne (`source_party_kind`, `target_party_kind`: müşteri, tedarikçi, düzenleyici vb.) ve firmaya (`source_firm_id`, `target_firm_id`) bağlanır. Firmanın o türde etkin ilişkisi olmalıdır; dış taraf adı boşsa firmanın adı yazılır. Süreç seçilen uçta bu alanlar temizlenir.
   - Bağ isteğe bağlı olarak bir dokümana (`document_id`, form veya kayıt) bağlanır. Doküman modülü kapalı olabileceği için alan düz tamsayıdır; varlığı ve arşivde olmadığı kayıtta denetlenir. Süreç kartında bağın dokümanı ve firması görünür.
5. **Dış kaynaklı doküman (SDV-AN-10).**
   - Dokümanda `external` işareti, `issuer` (yayımlayan kuruluş, işaretliyse zorunlu), `source_version`, `source_date` (ileri tarih olamaz).
   - Klasörde `external` işareti; kurulumdaki "Dış kaynaklı dokümanlar" klasörü bir kez işaretlenir. Dış kaynaklı doküman bu klasöre önerilir (kod önizlemesi `external=1` alır).
   - Kaynak bilgisi yayımlanmış dokümanda künye düzenlemesiyle değişmez; yeni revizyonla değişir.
6. **Klasör ağacı ve kategori klasörü (SDV-AN-11, 12).**
   - Klasör pasifleştirme denetimi alt klasörlerdeki dokümanları da sayar. Boş klasör pasifleşince alt klasörleri de pasifleşir; pasif üst klasörün altında klasör açılmaz.
   - Kurum klasörleri süreç kategorilerine bağlıyorsa, etkin klasörü olmayan etkin ana kategoriler Klasörler sekmesinde ("Klasör aç" düğmesiyle, Yönetici) ve "Doküman klasörü olmayan ana süreç kategorileri" sağlık maddesinde listelenir. Klasör kendiliğinden açılmaz.
7. **Kontrol eden ve onaylayan (SDV-AN-16).**
   - Kişi K-050 kişi alanıdır (etkin kullanıcı). Ek olarak yerel veya kurumsal oturumda en az yazma seviyesinde rol (Birim Kullanıcısı, Tedarikçi Yöneticisi, Yönetici) taşımalıdır.
   - Kontrolde veya Onayda olan dokümanda kişi değişirse dört göz kuralları yeniden uygulanır, Kontrolde iken kontrol eden boşaltılamaz ve yeni kişiye bildirim gider.
8. **Akış hedef süresi (SDV-AN-19).**
   - Yeni politika `documents.flow_days` (`in_check`, `in_review`; 1–90 gün, varsayılan 5 ve 5). Bekleme başlangıcı `flow_since` adıma geçişte yazılır.
   - Hedef tarih İşlerim'deki kontrol ve onay maddelerinin tarihidir; Onay akışı sekmesi ve doküman kartı gecikmeyi gösterir.
   - Günlük hatırlatma, hedefi aşan dokümanda bekleyen kişiye ve hazırlayana adım başına bir kez bildirim gönderir (yeni olay `document.overdue`). Sağlık maddesi: "Onay akışında hedef süreyi aşan dokümanlar".
9. **Revizyon nedeni kaydı (SDV-AN-20).**
   - Yeni revizyonda isteğe bağlı `ref_type` (bulgu, DÖF, risk, kayıp olayı, kişisel veri ihlali, kriz, yükümlülük) ve `ref_id`. Dokümanda `revision_ref_type`/`revision_ref_id`, değiştirilemez revizyon kaydında `reason_ref_type`/`reason_ref_id` olarak durur. Modülü kapalı tür seçilmez; kaydın varlığı denetlenir.
   - `GET /api/tdr/documents-linked?ref_type=&ref_id=`: bir kayda bağlı hazırlanan ve yayımlanan revizyonlar. Bulgu ve DÖF kartında "Bu kayıt nedeniyle revize edilen dokümanlar" bölümü bulunur (Bölüm 06 izlenebilirliği).
10. **İmha veya süre uzatma kararı (SDV-AN-21).**
    - Yeni politika `documents.retention_start` (`archive` varsayılan: arşiv günü; `effective`: son revizyonun yürürlük tarihi).
    - Saklama süresi dolan arşiv dokümanında yönetim seviyesi `propose_disposal` ile imha veya 1–100 yıl uzatma önerir (gerekçe en az 10 karakter). Başka bir yönetim seviyesi kullanıcısı `decide_disposal` ile onaylar veya gerekçeyle reddeder; öneren karar veremez.
    - İmha onayında doküman yeni son durum `disposed` (İmha edildi) olur; dosyaları açılmaz, künye, revizyonlar ve karar (öneren, onaylayan, gerekçe) geçmişte kalır. Dosya içeriği değiştirilemez kayıt olduğundan fiziksel olarak silinmez. Uzatmada saklama sonu ileri alınır.
    - Olaylar Doküman Geçmişi'ne yazılır (`disposal_proposed`, `disposal_rejected`, `retention_extended`, `disposed`). Karar bekleyen öneri İşlerim'de (`documents_to_dispose`); yeni olay `document.disposal`. Sağlık maddesi: "Saklama süresi dolmuş, imha kararı verilmemiş arşiv dokümanları".
11. **Doküman hiyerarşisi sağlığı (SDV-AN-23, 30).** İki sağlık maddesi: "Üst dokümanı arşivde olan yürürlükteki dokümanlar" ve "Hiyerarşi kuralına aykırı doküman bağları" (`documents.types` değiştikten sonra kurala aykırı kalan bağ).
12. **Okundu beyanının yenilenmesi (SDV-AN-29).**
    - Yeni politika `documents.attestation_renewal`: `ask` (varsayılan; onay penceresinde varsayılan işaretli "Okundu beyanını yenile" kutusu), `auto`, `off`.
    - Önceki bir revizyonu için kampanya yürütülmüş doküman yayımlanınca son kampanyanın beyan metni, kitlesi ve birimleriyle taslak kampanya açılır; bekleyen taslak varsa ikincisi açılmaz. Yöneticilere bildirim gider (yeni olay `document.attestation_renewal`); kampanyayı Yönetici başlatır.
13. **CI ilişkileri (SDV-AN-33).**
    - `tdr_cmdb_relations`'a `source` (servicenow, mcp, manual), `stale`, `active`, `note`, `created_by` eklenir; mevcut ilişkiler kaynağını CI'dan alır.
    - Tam senkronda (veya tam küme MCP itmesinde) görülmeyen kaynak ilişkisi silinmez, `stale` işaretlenir; yeniden görülünce işaret kalkar. Sağlık maddesi: "Kaynakta artık görülmeyen CI ilişkileri".
    - Yönetici, en az bir ucu elle açılmış CI olan ilişkiyi `cmdb_relations` oluşturma ucuyla girer (CI kartında "+ Elle ilişki"). Kaynak ilişkisi portalda değişmez; elle ilişkinin uçları değişmez, kaldırma pasifleştirmedir.
14. **CMDB politika doğrulayıcıları (SDV-AN-36).** `cmdb.servicenow` ve `cmdb.mcp` doğrulayıcıları K-062 (PLT-AN-20) ile eklenmişti; `cmdb.rules` doğrulayıcısı K-057'den gelir. Bu kararda yeni parametre `cmdb.sync_max_age_days`'e de doğrulayıcı eklendi; davranış testle sabitlendi.
15. **Senkron tazeliği (SDV-AN-37).** Yeni politika `cmdb.sync_max_age_days` (1–30 gün, varsayılan 3). Kanal yapılandırılmışsa veya daha önce senkron yapıldıysa, son başarılı çalıştırma eskiyse ya da son çalıştırma kısmen başarılı veya başarısızsa:
    - CMDB Panosu uyarı gösterir;
    - "CMDB senkronu gecikti veya son çalıştırma sorunlu" sağlık maddesi yüksek önemle çıkar;
    - Yöneticilere günde bir bildirim gider (yeni olay `cmdb.sync_stale`).
16. **Kural verisi eksik CI (SDV-AN-39).** Kural kapsamındaki (sınıf, ortam, çalışır durum, eski değil) bir CI'da kuralın baktığı alan boşsa CI uyumlu sayılmaz, "veri eksik" sayılır. Panoda gösterge, CI kartında (`/cmdb_cis/{id}/context` → `data_gaps`) uyarı ve "Kural verisi eksik CI'lar" sağlık maddesi bulunur. Maruziyet açılmaz.
17. **Kural riski bildirimi ve kritiklik artışı (SDV-AN-41, 43).**
    - Risk sahibi K-050'den beri `cmdb.rules` → `risk_owner` kullanıcısıdır. Kural yeni risk açtığında veya açık kural riskine yeni CI eklendiğinde risk sahibine günde bir bildirim gider (yeni olay `cmdb.exposure`).
    - Riske, önceki etkilenen CI'lardan ve kayıtlı etkiden daha kritik bir CI eklenince risk K-066 kuralıyla "yeniden değerlendirilmeli" işaretlenir; nedeni (CI, önerilen ve kayıtlı etki) yazılır. Puan kendiliğinden değişmez.
18. **Destek bitişi uyarısı (SDV-AN-42).** `os_eos` ve `app_eos` kurallarında `warning_days` varsayılanı 90 gündür. Kurulumda yazılmış ve hiç değiştirilmemiş kural politikası bir kez güncellenir; Yöneticinin kaydettiği değer korunur.

**Sonuç.**
- Süreç tanımı, doküman yaşam döngüsü ve CMDB verisinin eksik adımları kayda geçer; hatırlatma, İşlerim ve sağlık kontrolüyle izlenir.
- Yeni süreç seçimleri Politika Parametreleri'ndedir: `process.review_months`, `documents.flow_days`, `documents.retention_start`, `documents.attestation_renewal`, `cmdb.sync_max_age_days`. Her birinin doğrulayıcısı vardır.
- Yeni bildirim olayları: `document.overdue`, `document.disposal`, `document.attestation_renewal`, `cmdb.exposure`, `cmdb.sync_stale`.
- Değişen davranış nedeniyle yeni engeller var:
  - aktif süreci olan kategori ve dokümanı olan klasör ağacı pasifleşmez;
  - pasif sürece girdi/çıktı bağı tanımlanmaz;
  - kontrol eden ve onaylayan yazma yetkili olmalıdır;
  - dış kaynaklı dokümanda yayımlayan kuruluş zorunludur.

  Mevcut kurulumlarda kurala aykırı eski kayıtlar engellenmez, sağlık kontrolünde görünür.
- İmha edilen dokümanın dosya içeriği veritabanında kalır (değiştirilemez kayıt); fiziksel silme kurumun yedek ve saklama prosedürüne bırakıldı.

## K-071 Veri yönetişiminin eksik işlevleri (Bölüm 09 [Eksik])

**Bağlam.** Analiz Bölüm 09'da 29 [Eksik] madde açıktı: yeniden adlandırılan tablonun iş tanımının kaybolması, kataloğun ve soy kütüğünün tazeliğinin ölçülmemesi, sahipliğin teyit edilmemesi, rol görevlerinin ekrana bağlanmaması, terim sürümü ve gözden geçirme izi, kullanım dışı terimin etkin bağları, kritiklik seçiminin gerekçesizliği, kayıt kümelerinin sayılmaması, etki bildiriminin izlenmemesi, toplayıcı anahtarı ve sunucusu, ölçüm kayıtlarının süresiz büyümesi, elle kalite sonucunun kanıtsızlığı, kural kapatma yetkisi ve göstergelerin veri alanı kırılımı ile uyarısı. VY-AN-39 (bulgu termini) [Karar bekliyor] olarak kalır; süreler politikaya taşındı, değerleri kurum seçer.

**Karar.**
1. **Yeniden adlandırma (VY-AN-03).** Aynı kolon kümesiyle (en az iki kolon, büyük/küçük harf duyarsız) kaldırılıp eklenen tablo çifti içe aktarım sonucunda (`renames`) ve yeni tablonun sayfasında "yeniden adlandırılmış olabilir" diye gösterilir. `POST /data_tables/{id}/carry-over` eski tablonun iş alanlarını, kolon açıklamalarını, terim bağlarını, kayıt kümelerini ve kalite kurallarını yeni tabloya taşır; yalnızca yeni kayıtta boş olan alan doldurulur. Kolon ad değişikliği önerilmez.
2. **Kaldırılmış tablo (VY-AN-05).** "Kaynakta kaldırıldı" durumuna giriş ve çıkış yalnızca içe aktarımladır.
3. **Katalog tazeliği (VY-AN-06).** `datagov.catalog_stale_days` (90 gün, 1–3650). Zamanlanmış katalog toplayıcısı olmayan etkin kaynak bu süreden uzun süre yenilenmezse kaynak ekranında uyarı ve "Kataloğu eskimiş veri kaynakları" sağlık kontrolü.
4. **Sahiplik teyidi (VY-AN-10).** `data_domains.ownership_confirmed_at/by`; yalnızca alanın sahibi oturumla `POST /data_domains/{id}/confirm-ownership` ile teyit eder. Sıklık `datagov.ownership_attest_months` (12 ay, 1–60). Tarihe 30 gün kala İşlerim ve GRC Takvimi (`ownership_attest`); geçince "Sahiplik teyidi gecikmiş veri alanları" sağlık kontrolü.
5. **Rol görevleri (VY-AN-11).** Rol açıklaması sunucudan gelir (`GET /datagov/stewardship` → `roles`); her görev karşılandığı ekrana bağlanır, ekranı olmayan görev (kalite eşiği kararı, sistem işletimi) "Prosedür" notuyla kurum prosedürüne bırakılır.
6. **Sorumluluk sürümü (VY-AN-15).** Onaylı terimde sahip, veri yöneticisi veya gözden geçirme tarihi değişince sürüm artar ve "Sorumluluk değişikliği" notlu yeni sürüm yazılır.
7. **Gözden geçirildi (VY-AN-16).** `POST /glossary_terms/{id}/reviewed`: not zorunlu; sonraki tarih seviyenin sıklığından veya girilen gelecek tarihten; sürüm ve `REVIEWED` izi. Terimin sahibi, veri yöneticisi veya yönetim seviyesi yapar.
8. **Kullanım dışı terimin bağları (VY-AN-17, VY-AN-24).** Etkin kolon, tablo, kayıt kümesi ve kalite kuralı bağları terim sayfasında sayılır ve "Kullanım dışı terime bağlı etkin …" sağlık kontrolüne düşer. `POST /glossary_terms/{id}/move-links` bağları yerine geçen onaylı terime taşır; hedefte aynı koşullu etkin küme varsa eskisi kullanım dışı olur.
9. **Kritiklik seçim soruları (VY-AN-20).** `data_criticality_levels.questions` (satır başına bir soru; önerilen seviyelere varsayılan sorular). `POST /datagov/criticality-suggest` "evet" denen soruların en kritik seviyesini gerekçesiyle önerir; öneri bağlayıcı değildir.
10. **CDE gerekleri (VY-AN-21).** "Hiçbir kolona bağlanmamış kritik veri öğeleri" ve "Soy kütüğü belgelenmemiş kritik veri öğeleri" sağlık kontrolleri (BCBS 239 ilke 2).
11. **Kayıt kümesi sayımı (VY-AN-22, VY-AN-23).** Toplayıcının kalite planına kayıt kümeleri girer; toplayıcı tek sorguyla toplam, küme başına eşleşen ve hiçbir kümeye girmeyen kayıt sayısını gönderir (değer gelmez). `term_record_sets.matched_count/at`, `data_tables.unmapped_count/total/at` salt okunurdur; 0 eşleşen küme sağlık kontrolüne düşer. Koşul SQL'ini platform ve toplayıcı aynı üreticiden (`dq_sql.condition_sql`) alır.
12. **Etki analizi (VY-AN-25, VY-AN-35).** Etkilenen tablolardaki etkin kayıt kümelerinin terimleri bağ türüyle listelenir. Kişilere değişen tablonun etkin sahibi, veri yöneticisi ve teknik sorumlusu ile etkilenen terimlerin sahibi ve veri yöneticisi eklenir; gönderen kendine bildirim almaz.
13. **Anahtar yaşı (VY-AN-28).** `datagov.collector_key_max_days` (365 gün, 30–1825); daha eski anahtar toplayıcı ekranında, "Anahtarı yenilenmemiş toplayıcılar" sağlık kontrolünde ve İşlerim'de.
14. **Bağlayıcı ve sunucu (VY-AN-30, VY-AN-31).** `connector` oluşturulduktan sonra salt okunurdur. İlk gönderimin sunucusu `expected_host` olarak sabitlenir; farklı sunucudan gelen gönderim kabul edilir ama `unexpected_host` ile işaretlenir, sorumlulara `collector.host_changed` bildirimi gider (sunucu ve gün başına bir kez), sağlık kontrolü ve İşlerim'de görünür. Yönetici beklenen sunucuyu güncelleyince işaret kalkar.
15. **Ölçüm kayıtlarının saklanması (VY-AN-32).** `datagov.telemetry_retention_days` (toplayıcı çalıştırmaları 365, kalite sonuçları 730, kolon profilleri 365, hacim ölçümleri 730, OpenLineage olayları 365 gün; 90–3650). Günlük görev süresi dolan kayıtları anahtar başına özetleyip değiştirilemez `tdr_telemetry_archives` kaydına yazar ve siler; her anahtarın en yeni kaydı (hacim ölçümünde 11 kayıt) korunur. Değiştirilemez kayıtta silme, `Resource(retention=...)` ile kurulan tetikleyicide yalnızca aynı işlem içinde açılıp kapanan `tdr_purge_windows` penceresinde ve kesimden eski satırda geçer; `PURGE` izi yazılır.
16. **Soy kütüğü tazeliği ve izi (VY-AN-33, VY-AN-34).** `datagov.lineage_stale_days` (90 gün, 7–3650) ve "Uzun süredir görülmeyen OpenLineage bağlantıları" sağlık kontrolü; bağlantı otomatik kaldırılmaz. Her OpenLineage alımı özet sayılarla `LINEAGE` iziyle yazılır.
17. **Etki bildirimi kaydı (VY-AN-36).** `tdr_impact_notices` (ETB-) ve değiştirilemez `tdr_impact_notice_responses`. Alıcı "Bilgi alındı" veya gerekçeli (en az 10 karakter) "İtiraz" ile yanıtlar; itiraz gönderene `catalog.impact_followup` ile iletilir. Değişiklik kaydı serbest metin referanstır (`change_ref`), çünkü platformda ayrı değişiklik kaydı yoktur. Günlük görev planlanan tarihte katalog değişiklikleriyle karşılaştırır: "Gerçekleşti" veya `datagov.impact_followup_days` (7 gün, 1–90) sonra "Değişiklik görülmedi"; sonuç gönderene bildirilir. İşlerim (`impact_responses`) ve GRC Takvimi (`impact_planned`).
18. **Kök neden görünümü (VY-AN-37).** `GET /data_tables/{id}/upstream-quality`: besleyen tablolar derinlik sırasıyla, kural, başarısız kural ve açık anomali sayısıyla (BCBS 239 ilke 3); kural ekranında "Kök neden (yukarı akış)" sekmesi.
19. **Bulgu termini (VY-AN-39).** Süreler `datagov.dq_finding_due_days` politikasından gelir (varsayılan 15/30/60/90 gün; dört önem, 1–365, önem azaldıkça artan). Değerlerin seçimi kurumun kararıdır. Diğer [Karar bekliyor] maddeleri gibi düzenlenebilir varsayılanla giderildi sayılır; etiket korunur.
20. **Düzelme sinyali (VY-AN-41).** `dq_rules.pass_streak`; açık bulgunun açıklamasına ardışık geçen sonuç sayısı not olarak düşülür, başarısızlıkta kalkar. Bulgu kendiliğinden kapanmaz.
21. **Elle sonuçta kanıt ve dört göz (VY-AN-42).** `datagov.dq_manual_evidence` (açık): elle sonuç geçerli bir kanıt kaydı ister. `datagov.dq_manual_four_eyes` (açık): kontrole bağlı kuralda elle sonuç teyit bekler (`pending_result_json`); giren dışındaki yazma yetkili kişi `POST /dq_rules/{id}/results/confirm` ile onaylar veya gerekçeyle reddeder, yeni `dq.confirm` olayıyla bildirilir. Sonuçta giren, teyit eden ve kanıt saklanır. Elle sonuç yalnızca kullanıcı oturumuyla girilir.
22. **Kural durumu (VY-AN-43).** Durum değişikliği en az 10 karakterlik gerekçe (`status_reason`) ister. CDE terimine bağlı etkin kuralı taslağa veya kullanım dışına yalnızca terimin onaylayıcısı (sahibi; yoksa veri alanı sahibi) veya yönetim seviyesi alır; onay adımı yerine yetki sınırı seçildi, çünkü kapatma kararını veren kişi işlemi kendisi yapar ve iz tek kayıtta kalır.
23. **Veri yöneticisi göstergesi (VY-AN-45).** "Veri yöneticisi atanmış veri kümeleri" (`stewarded_tables`, hedef %90) gösterge listesine ve günlük anlık görüntüye girer; katalogda "Veri yöneticisi yok" süzgeci.
24. **Veri alanı kırılımı (VY-AN-46).** Dört veri kümesi göstergesi veri alanına göre ölçülür ve değiştirilemez `tdr_datagov_domain_kpi_snapshots` geçmişine günlük görevle yazılır. Alan hedefi `datagov.kpi_domain_targets` (yoksa genel hedef).
25. **Gösterge uyarısı (VY-AN-47).** Günlük görev, önceki ölçümde kötü olmayan göstergenin kötüye düştüğünü görürse `datagov.kpi_bad` bildirimi gönderir: genel göstergede `datagov.kpi_alert_users` (boşsa Yönetici rolü), alan göstergesinde alanın sahibi ve veri yöneticisi; gün başına bir kez.

**Sonuç.**
- Bölüm 09'daki [Eksik] maddelerin tamamı giderildi; VY-AN-39'da yalnızca sürelerin değeri kurum kararıdır.
- Yeni süreler ve eşikler politika parametresidir ve her birinin doğrulayıcısı vardır.
- Değiştirilemez ölçüm kayıtları süresiz büyümez; silinen kayıtların özeti arşivde kalır ve silme denetim izine yazılır.
- Elle kalite sonucu kanıtlıdır; kontrole bağlı kuralda tek kişi kontrol sonucu yazamaz. Kanıt ve dört göz politikadan kapatılabilir.
- Etki bildirimi, sahiplik teyidi ve kalite teyidi İşlerim'e ve (tarihli olanlar) GRC Takvimi'ne düşer.

## K-072 Kişisel veri ve yapay zekâ yönetişiminin eksik işlevleri (Bölüm 10 [Eksik])

**Bağlam.** Analiz Bölüm 10'da 13 [Eksik] madde açıktı. Bunlar keşif, sözleşme ve gözden geçirme, imha denetimi, veri talebinin bitişi, başvurudan silme görevi, ihlalde ilgili kişi kararı, VKED geçerliliği, panodaki uyum skoru ve Tüzük rol ve takvimiyle ilgiliydi. KVY-AN-23 ise platformun kendi kişisel veri kayıtlarının saklama süresi için kurum kararı bekliyordu. Süreç kuralı içeren maddeler, değiştirilebilir politika parametresiyle eklenir (CLAUDE.md).

**Karar.**
1. **İçe aktarımda keşif (KVY-AN-01).** Katalog içe aktarımı (`import_structure`) ve toplayıcı gönderimi (`collector_push`) bitince keşif o kaynakta kendiliğinden çalışır. Keşif yalnızca öneri üretir; kolonu değiştirmez, kararı veri yöneticisi verir. Denetim izine `DISCOVER` kaydı `auto: import | collector` alanıyla yazılır. Yeni politika `privacy.discovery_on_import` (açık) davranışı kapatabilir.
2. **Yeni doğrulayıcılar ve sınır notu (KVY-AN-04).**
   - Örnek doğrulamaya IPv6 (RFC 4291 metin biçimi), Türkiye pasaportu (bir harf ve 8 rakam) ve Türkiye araç plakası (il kodu 01–81 ve harf–rakam grubu) eklendi.
   - Kategoriler: IPv6 → İşlem Güvenliği, pasaport → Kimlik, plaka → Fiziksel Mekân Güvenliği.
   - Aynı doğrulayıcılar tarayıcıda, `python -m tedarik.pii` komutunda ve başvuru metni denetiminde (`privacy.subject_text_checks`) seçilebilir.
   - "Örnek veriyle doğrula" penceresi ve komutun açıklaması iki sınırı söyler: özel nitelikli veri değerden tanınamaz; pasaport ve plaka biçimi başka kodlarla çakışabilir.
3. **DPA sözleşmeye bağlı, aydınlatma metni yayımlanmış (KVY-AN-07).**
   - Veri işleyen satırına DPA hükmünü içeren sözleşme kaydı (`processing_processors.contract_id`, aynı tedarikçinin sözleşmesi) bağlanır.
   - Tek "DPA eksik" tanımı (`privacy.DPA_MISSING_SQL`): DPA işaretsiz, ya da bağlı sözleşme Süresi doldu veya Sona erdi durumunda ya da bitiş tarihi geçmiş. Faaliyet eksiği (`dpa`), veri varlığı risk puanı, Firma 360 ve KVKK md. 12 göstergesi bu tanımı kullanır.
   - DPA işaretli ama sözleşmeye bağlı olmayan satır düşük önemli `dpa_contract` eksiğidir.
   - Bağlı aydınlatma metni Yayımlandı durumunda değilse `notice` eksiği çıkar.
4. **Faaliyetin gözden geçirilmesi ve VERBİS izi (KVY-AN-08).**
   - Yeni olay `processing_activity.review_due`. Faaliyet sahibine gözden geçirme tarihinden `schedule.warning_days` gün önce ve tarih geçince birer hatırlatma gider.
   - İşlerim'de "Gözden geçirme zamanı gelen işleme faaliyetlerim" satırı (`activity_reviews`) eklendi.
   - VERBİS dışa aktarımı denetim izine `EXPORT` olarak (biçim ve satır sayısıyla) yazılır.
5. **İmha tamamlamada dört göz (KVY-AN-10).** Yeni politika `privacy.disposal_completion_control`:
   - `four_eyes` (varsayılan): tamamlayan, kaydın sorumlusu ve kalem sonucu giren kişilerden farklıdır;
   - `evidence`: imha tutanağı kanıt olarak bağlıdır;
   - `both`: ikisi birden;
   - `none`: denetim yok.

   Engeller "Tamamla" penceresinde önceden gösterilir (`completion_blockers`). Kurum seçimi bu parametrede değiştirir.
6. **İmha kaydının iptali (KVY-AN-11).**
   - Yeni uç nokta `POST /disposal_runs/{id}/cancel`. Planlandı veya Yürütülüyor kayıt en az 10 karakterlik gerekçeyle İptal olur.
   - `cancel_reason`, `cancelled_by` ve `cancelled_at` sunucuda yazılır ve denetim izine `CANCEL` düşer.
   - İptal edilen kayıt kilitlidir ve periyodik imha takvimini karşılamaz.
7. **Veri talebinin bitişi ve yöntemi (KVY-AN-18).**
   - `privacy.request_end_kinds` (Erişim, Veri çıkarma) bitiş tarihini zorunlu kılar; veri çıkarmada bu, kopyanın silineceği tarihtir.
   - Uygulamada yöntem (`fulfillment_method`) seçilir. Seçilen yöntem `privacy.request_methods` politikasında o tür için listelenmiş olmalıdır; örneğin anonimleştirmede maskeleme yetmez.
   - Yeni durum "Erişim geri alındı" (`revoked`) ve uç nokta `POST /data_requests/{id}/revoke`. Teknik sorumlu veya veri yönetişimi yöneticisi, bitiş tarihli uygulanmış talepte kaldırmayı notuyla kaydeder.
   - Yeni olay `data_request.access_expiring`: bitişten 3 gün önce ve bitişte teknik sorumluya ve talep edene gider.
   - İşlerim'de "Erişimini geri almam gereken veri talepleri" satırı eklendi.
   - Yüksek önemli sağlık kontrolü `data_requests_access_expired` eklendi.
   - KVKK Panosu'nda bitişi gelmiş talep "Erişim süresi doldu · geri alın" ile gösterilir.
8. **Başvurudan tablo görevi (KVY-AN-22).**
   - Yeni uç nokta `POST /subject_requests/{id}/tasks`. Silme veya düzeltme başvurusunda incelenen her tablo için Silme (başvurudan) veya Düzeltme (başvurudan) türünde veri talebi açar; talep başvuruya bağlanır (`subject_request_id`).
   - Yeni olay `data_request.created` ile veri sahibine bildirilir.
   - Görevi veri sahibi onaylar; kanuni saklama yükümlülüğü varsa gerekçeyle reddeder. Teknik sorumlu yöntemiyle uygular.
   - Başvuru, incelenen her tablonun görevi uygulanmadan veya reddedilmeden "Yanıtlandı" yapılamaz.
9. **Platformun kendi kayıtlarının saklanması (KVY-AN-23).** Kurum kararı bekleyen madde; mekanizma kuruldu, varsayılanı kapalıdır.
   - Yeni politika `privacy.own_record_retention_months` (0–600 ay, varsayılan 0 = kapalı).
   - Süre girilince günlük sabah işi (`notify.digest` içindeki hatırlatmalar) kapanışından bu süre geçen kayıtları anonimleştirir:
     - Yanıtlandı veya Reddedildi ilgili kişi başvurusunda içerik, kişi referansı, yanıt özeti ve tarih değişikliği gerekçesi (süre yanıt tarihinden başlar);
     - Kapalı ihlal kaydında açıklama ve olası sonuçlar (süre yeni `closed_at` alanından başlar).
   - Kayıt, kodu, türü, tarihleri ve kararları kalır; `anonymized_at` yazılır.
   - Her çalışma, bulunan kayıt olmasa da, denetim izine `ANONYMIZE` (süre, sınır tarihi, sayı ve kodlar) yazar.
   - Kapanmış kayıt kilidinin tek istisnası bu anonimleştirmedir. Yeni `Resource(unlock_when=...)` seçeneği tetikleyicide yalnızca `anonymized_at` boşken yapılan, durum, kod ve tarihleri değiştirmeyen tek güncellemeyi geçirir.
   - Denetim izi değiştirilemez kayıttır; eski değerler orada kalır.
   - Süreyi kurum kendi saklama ve imha politikasına göre seçer ve Yönetim → Politika Parametreleri ekranından değiştirir. Madde [Karar bekliyor] olarak kalır.
10. **İhlalde ilgili kişi kararı (KVY-AN-27).**
    - Yeni alanlar `subjects_notify_decision` (Karar bekleniyor, İlgililere bildirilecek, Bildirim gerekmiyor), `subjects_decision_rationale`, `subjects_decided_by` ve `subjects_decided_at`.
    - Gerekçe en az 10 karakterdir. Verilen karar "Karar bekleniyor"a dönmez; yalnızca yeni gerekçeyle değişir.
    - İlgililere bildirim zamanı yalnızca "bildirilecek" kararında girilir.
    - İhlal iki karar verilmeden ve "bildirilecek" kararında ilgililere bildirim zamanı girilmeden kapatılamaz; kapanış zamanı `closed_at` yazılır.
    - Kritik sağlık kontrolü `privacy_breaches_overdue`: bildirim süresi aşılmış ve Kurul kararı ya da Kurula bildirimi bekleyen açık ihlal.
11. **VKED'nin geçerliliği (KVY-AN-30).**
    - Onayda gözden geçirme tarihi (`review_date`, `privacy.dpia_review_months`, 12 ay) ve faaliyetin onay anındaki ölçütleri (`activity_snapshot`) yazılır.
    - Sonradan yeni kategori, özel nitelikli veri, yurt dışı aktarım veya mekanizma değişikliği, profilleme, büyük ölçek ya da yeni teknoloji eklenirse faaliyette `dpia_reassess` eksiği çıkar. Tarih geçince `dpia_review` eksiği çıkar. İkisi de GDPR md. 35 göstergesine girer.
    - Artık riski `privacy.dpia_residual_risk` politikasındaki düzeyde (varsayılan Yüksek 3 × 4, Kritik 4 × 5) olan VKED onaylanınca, risk modülü açıksa kurumsal risk kaydı açılır. Kaydın kaynağı "VKED"dir (`supplier_risks.source = dpia`) ve VKED'ye bağlanır (`risk_id`).
12. **Panoda uyum skoru (KVY-AN-36).** KVKK Panosu kurulu KVKK ve GDPR için `overview_cards` skorlarını kart olarak gösterir; kart boşluk analizini açar. Kartlar GRC modülü açıkken ve madde okuma yetkisi olan kullanıcıya görünür.
13. **İthalatçı ve dağıtıcı (KVY-AN-39).**
    - Yüksek riskli sistemde ithalatçıya Tüzük md. 23, dağıtıcıya md. 24 yükümlülükleri ve ikisine md. 25(1) rol değişimi uyarısı yazılır.
    - Kullanıcı yükümlülükleri (md. 26) ve FRIA (md. 27) yalnızca kullanıcı ile sağlayıcı ve kullanıcı rollerine düşer; sihirbaz ve `fria` açığı aynı kuralı izler.
14. **Uygulama takvimi politikada (KVY-AN-42).**
    - Yeni politika `ai.act_timeline` (md. 113'teki beş madde). Her maddede tarih, kapsam (`prohibited`, `gpai`, `annex_iii`, `transparency`, `annex_i`) ve açıklama vardır; doğrulayıcı biçimi denetler.
    - Kapsamının uygulama tarihi gelmemiş açık (`prohibited`, `transparency`; yüksek riskte `oversight`, `logs`, `fria`, `evaluation`) düşük önemle ve "Uygulama tarihi" ekiyle gösterilir ve sağlık kontrolüne girmez.
    - Ek I ürün güvenliği dayanaklı yüksek riskli sistemde Ek I tarihi esas alınır.

**Sonuç.**
- Keşif, DPA, imha, veri talebi, başvuru, ihlal ve VKED süreçlerinde ikinci kişi, bitiş ve yeniden değerlendirme adımları kayda geçer ve hatırlatma, İşlerim ve sağlık kontrolüyle izlenir.
- Yeni süreç seçimleri Politika Parametreleri'ndedir. Bunlar: `privacy.discovery_on_import`, `privacy.disposal_completion_control`, `privacy.request_end_kinds`, `privacy.request_methods`, `privacy.own_record_retention_months`, `privacy.dpia_review_months`, `privacy.dpia_residual_risk` ve `ai.act_timeline`. Her birinin doğrulayıcısı vardır.
- Platformun kendi kayıtlarının saklama süresi kurumun kararıdır; varsayılan davranış (anonimleştirme yok) değişmedi.
- Değişen davranış nedeniyle iki yeni engel var:
  - dört göz varsayılanında periyodik imhayı kaydın sorumlusu kapatamaz;
  - ihlal ilgili kişi kararı olmadan kapanmaz.

  Mevcut kurulumlarda açık imha ve ihlal kayıtları bu kurallara göre tamamlanır.

## K-073 Yerel modda isteğe bağlı TOTP ikinci etkeni (PLT-AN-06)

**Bağlam.** Analiz Bölüm 01'deki PLT-AN-06 [Karar bekliyor] maddesine göre yerel modda (kullanıcı adı ve parola) çok etkenli doğrulama yoktu. Kurumsal girişte MFA Entra ID koşullu erişimindedir (K-012, K-024); Entra'ya bağlanmamış veya geçiş sürecindeki kurulumlar yalnızca parolaya dayanıyordu. Bu, ISO/IEC 27001 A.8.5 Güvenli kimlik doğrulama beklentisini karşılamaz. Analiz iki seçenek sunuyordu: üretimde yalnızca Entra modu veya yerel moda TOTP. Bu karar ikinci seçeneği uygular, birincisini kapatmaz.

**Karar.**
1. **Algoritma.** İkinci etken RFC 6238 TOTP'dir: HMAC-SHA1, 30 saniyelik adım, 6 hane, 160 bitlik sır. Yalnızca standart kütüphane kullanılır; yeni bağımlılık yoktur. Doğrulamada şimdiki adım ve iki yanındaki birer adım kabul edilir (±30 saniye saat kayması). Karşılaştırma sabit zamanlıdır. Kabul edilen adım hesapta saklanır; o adım ve daha eskileri bir daha kabul edilmez (tekrar oynatma koruması). Adım koşullu güncellemeyle yazılır, aynı kodla eşzamanlı iki istekten yalnızca biri geçer.
2. **Politika `auth.local_mfa`.**
   - `off`: ikinci etken yoktur, kurulum kapalıdır. Kayıtlı TOTP'ler silinmez; politika yeniden açılınca geçerli olur.
   - `optional` (varsayılan): kullanıcı isterse açar; açan kullanıcı girişte kod verir. Başka kimse etkilenmez.
   - `required`: TOTP'si olmayan yerel hesap, parola adımından (gerekiyorsa parola değişiminden) sonra İki adımlı doğrulama sayfasına yönlenir. Kurmadan yalnızca `/api/me`, `/api/logout` ve kurulum yollarını kullanabilir; Yönetici de dahildir.

   Entra, `dev`, MCP anahtarı ve toplayıcı anahtarı hiçbir değerde etkilenmez. Doğrulayıcı yalnızca bu üç değeri kabul eder. Sunucuda sır saklama anahtarı yoksa `required` kaydedilmez. Varsayılan `optional`, mevcut kurulumlarda hiçbir girişi değiştirmez.
3. **Sırrın saklanması.** Sır `secretbox` ile (K-024 anahtarı, `TEDARIK_SECRET_KEY_FILE`) şifreli saklanır (`tdr_user_totp.secret_sealed`). Yalnızca kurulum yanıtında bir kez döner: dörtlü gruplar, `otpauth://totp/...` adresi (yayıncı `TEDARIK_APP_NAME`) ve QR kodu. Hiçbir uç nokta, kullanıcı listesi, denetim izi, günlük veya tekrar koruması önbelleği sırrı içermez; Yönetici de göremez. Anahtar yoksa kurulum 503 ve `TEDARIK_SECRET_KEY_FILE` ayarını anan Türkçe iletiyle durur. Anahtar değişmiş ve sır çözülemiyorsa giriş 503 döner; kullanıcı Yöneticiden sıfırlama ister. Tablolar API'siz kimlik tablolarıdır ve veri taşıma dökümüne girmez.
4. **Giriş.** TOTP'si açık hesapta doğru parola oturum açmaz. Sunucu kullanıcıya bağlı, 5 dakikalık, tek kullanımlık bir bekleyen giriş açar (`tdr_login_challenges`; belirtecin yalnızca özeti tutulur, yeni parola adımı eskisini geçersiz kılar). Kod ikinci istekte (`POST /api/login/verify`) belirteç ve kullanıcı adıyla gelir. Her kod denemesi PLT-İK-04 deneme sınırlarına sayılır; parola adımı sayaçları sıfırlamaz. Bekleyen giriş başına 5 yanlış koddan sonra parola adımı yinelenir. Yanlış, kullanılmış veya süresi dolmuş kod `LOGIN_FAILED` olarak nedeniyle yazılır. Doğru kodda hesap, rol ve erişim sonu yeniden denetlenir, `LOGIN` "Parola ve doğrulama kodu (TOTP) ile giriş" olarak yazılır. Son giriş zamanı ancak bu adımda değişir.
5. **Kurulum sayfası (`/mfa`).** Sır dörtlü gruplar ve `otpauth://` adresiyle gösterilir. QR kodu bağımlılıksız bir kodlayıcıyla (`tedarik/qr.py`: bayt kipi, M düzeyi, sürüm 1–40) SVG veri adresi olarak üretilir; dış kaynak yoktur. Kodlayıcı standardın tablolarıyla ve testteki bağımsız çözücüyle sınanır. Kurulum, uygulamadaki ilk kod doğrulanınca açılır; o zamana kadar kayıt "bekliyor" durumundadır ve girişi etkilemez.
6. **Kişinin kendi yönetimi.** Yerel modda sol alttaki **İki adım** düğmesi sayfayı açar; iki adım açıkken düğmede yeşil nokta vardır. İsteğe bağlı kurulum mevcut parolayı ister; böylece ele geçirilmiş bir oturumla hesaba başkasının ikinci etkeni bağlanamaz. Zorunlu kurulum parola adımının hemen ardından geldiği için parola istemez. Kapatma, politika `required` değilse mevcut parola ve geçerli bir kodla yapılır. Kurulum ve kapatma denemeleri kişi başına 5 dakikada 8'dir. Olaylar: `MFA_SETUP`, `MFA_ENABLE`, `MFA_DISABLE`.
7. **Yönetici sıfırlaması.** Kullanıcılar ekranı her yerel hesabın iki adım durumunu gösterir. Yönetici başka bir yerel hesabın kaydını onay ve en az 10 karakterlik gerekçeyle sıfırlar (`POST /api/tdr/users/{id}/reset-mfa`). Hesabın oturumları ve bekleyen girişleri kapanır; denetim izine `MFA_RESET` gerekçe ve önceki durumla yazılır. Entra hesabında ve kişinin kendi hesabında sıfırlama yoktur. Tek Yöneticinin kurtarma yolu sunucuda `python -m tedarik.bootstrap reset-mfa KULLANICI --force` komutudur (iz `MFA_RESET`, SİSTEM). Parola ve zorunlu parola değişikliği bu işlemlerde değişmez.
8. **Erişim gözden geçirmesi.** Platform Erişim Gözden Geçirmesinin güncel görünümü, dondurulan kalemler (`tdr_platform_access_items.second_factor`) ve CSV'ler girişteki ikinci etkeni gösterir: "TOTP", "Yok" veya "Entra ID". Politika `off` ise TOTP'li hesap da "Yok" görünür. Yeni risk işareti eklenmedi; gözden geçiren sütunu görür.
9. **Kurumun seçimi.** "Yalnızca Entra" ile "TOTP'li yerel mod" arasındaki seçim kurumundur. Entra için kurulumda `TEDARIK_AUTH_MODE=entra` seçilir; MFA Entra koşullu erişimindedir. Yerel modda üretim için sır saklama anahtarı dosyası ve `auth.local_mfa` = `required` önerilir (`docs/DAGITIM.md`). PLT-AN-06'nın [Karar bekliyor] etiketi bu nedenle kalır.
10. **Kapsam dışı ve yollar.** SMS, e-posta kodu, kurtarma kodları ve donanım anahtarı (WebAuthn) yoktur; kurtarma Yöneticinin sıfırlamasıdır. Kişinin kendi kimlik yolları (`/api/login/verify`, `/mfa`, `/api/mfa/*`) var olan `/api/login` ve `/api/change-password` gibi `/api/tdr` dışındadır; Yönetici yolu `/api/tdr/users` altındadır. Silme uç noktası yoktur.

**Sonuç.**
- Yerel modda ikinci etken vardır. Varsayılan `optional` mevcut kullanıcıların girişini değiştirmez.
- Zorunlu kılmak tek ve gerekçeli bir parametre değişikliğidir; anahtar dosyası olmadan zorunlu yapılamaz.
- Sır şifreli durur ve bir kez gösterilir. Yönetici sıfırlar ama sırrı göremez.
- Yeni tablolar: `tdr_user_totp`, `tdr_login_challenges`. Yeni sütun: `tdr_platform_access_items.second_factor`. Yeni olaylar: `MFA_SETUP`, `MFA_ENABLE`, `MFA_DISABLE`, `MFA_RESET`.

## K-074 Karar bekleyen maddelerde kurum seçimine bırakılan varsayılanlar (Bölüm 01–04)

**Bağlam.** Analizin karar bekleyen maddelerinden bir kısmı (11.3) kurumun seçimini gerektirir ama seçim yapılana kadar sistemin bir varsayılanla çalışması gerekir. Bu karar, kurumun değiştirebileceği politika parametreleri ve açık ayarlarla bu maddeleri kapatır; seçim Yönetim → Politika Parametreleri veya ortam değişkeniyle değişir. Maddelerin `[Karar bekliyor]` etiketi kurumun son sözü için kalır.

**Karar.**
1. **SLA renk eşikleri (PRF-AN-06).**
   - Yeni politika `sla.rate_thresholds` (varsayılan `{"good": 95, "warn": 85}`): good ve üstü yeşil, warn ve üstü sarı, altı kırmızı.
   - Doğrulayıcı: iki anahtar, 0'dan büyük en çok 100 yüzde, warn < good.
   - Eşikler sunucudan yanıtla gelir: Firma 360 "Son 12 ay" SLA göstergesi (`/suppliers/{id}/scorecard` → `sla.thresholds`) ve Genel Bakış SLA kartı (`/dashboard/summary` → `sla_90d.thresholds`). Arayüzde sabit değer kalmadı.
2. **Risk dış kayıt numarası (RSK-AN-14).**
   - "KS GRC risk kodu" alanı (`control_risk_ref`) kaldırılmadı; "Dış kayıt no (önceki sistem / ITSM)" olarak yeniden adlandırıldı. Önceki sistemden veya ITSM aracından gelen risk numarasını taşır.
   - Alan risk listesinde aranabilir (`q`). Veri modeli değişmedi; mevcut değerler korunur.
3. **Süresi dolan risk kabulü (RSK-AN-26).**
   - Yeni politika `risk.acceptance_expiry`: `remind`, `flag` (varsayılan) veya `reopen`.
   - `remind`: bugünkü davranış. Yalnızca gözden geçirme hatırlatması (`risk.review_due`) gider; risk kabul edilmiş kalır.
   - `flag`: günlük hatırlatma işi gözden geçirme tarihi geçmiş kabul edilmiş riski "yeniden değerlendirilmeli" işaretler ve nedeni yazar ("Kabulün gözden geçirme tarihi (…) geçti"). Risk sahibine `risk.reassessment_needed` bildirimi tarih başına bir kez gider.
     - İşaretli kabul "Gözden geçirildi, değişiklik yok" kaydıyla uzatılamaz. Risk yeniden açılır, değerlendirilir ve yeni kararla yeniden kabul edilir ya da işlenir.
     - Tarih geçmeden yapılan "Gözden geçirildi" kaydı kabulü yeni tarihe taşır; bu, kabulün yenilenmesidir.
   - `reopen`: iş riski sistem kararıyla Açık durumuna döndürür. Değiştirilemez karar kaydı (`actor` system, gerekçede politika adı) yazılır, `DECIDE` izi düşer ve risk işaretlenir.
   - Yeni sağlık kontrolü maddesi `risks_acceptance_expired` (yüksek): gözden geçirme tarihi geçmiş kabul edilmiş riskler.
   - Varsayılan `flag`'dir, çünkü kabul süreli bir karardır (ISO 31000 6.5.3, 6.6). Riskin durumu kendiliğinden değişmez; kurum isterse `remind` ile bugünkü davranışa döner.
4. **KRİ ölçüm düzeltmesi (RSK-AN-31).**
   - Ölçüm değişmez ve dönem tekil kalır. Hatalı ölçüm yeni değiştirilemez kayıtla düzeltilir: `tdr_kri_value_corrections` (`POST /kri_value_corrections`; alanlar: ölçüm, düzeltilmiş değer, gerekçe).
   - Sunucu şunları yazar: KRİ, dönem, önceki geçerli değer, yeni değerin eşiklere göre durumu, düzelten ve zaman.
   - Gerekçe en az 10 karakterdir. Geçerli değerle aynı değer reddedilir. MCP anahtarı düzeltme yapamaz. Birim Kullanıcısı yalnızca kendi biriminin riskine bağlı göstergeyi düzeltir.
   - Ölçümün geçerli değeri en son düzeltmedir; düzeltme zinciri izde kalır.
   - Düzeltilen ölçüm göstergenin son dönemi ise son değer ve durum yenilenir. Durum kırmızıya dönerse risk işareti ve `kri.red` bildirimi uygulanır. İz `KRI_CORRECT` (önceki ve yeni değer, gerekçe) yazılır.
   - KRİ ayrıntısında her ölçümün yanında **Düzelt** düğmesi vardır. Düzeltilen değer eski değerin üstü çizili hâliyle ve "Düzeltildi" etiketiyle görünür. Eğilim grafiği geçerli değerleri kullanır. "Düzeltmeler" tablosu gerekçeleri listeler.
5. **Arayüzü tamamlanmamış modüller (FRM-AN-40).**
   - `workflow` ve `sourcing` modülleri `local` ve `entra` kimlik modlarında yalnızca `TEDARIK_PREVIEW_MODULES=1` ile açılabilir; aksi halde uygulama açık bir iletiyle başlamaz.
   - `dev` modu ve testler etkilenmez. Kurulum dosyası (`deploy/compose.yaml`) değişkeni geçirir.
   - Ekranlar tamamlanınca (DURUM.md adım 12) koruma kaldırılır.
6. **Anonim anket gönderim izi.**
   - Anonim kampanyada yanıtın gönderilmesi (`ANSWER`) de başlatma ve taslak gibi (PRF-AN-35, K-065) kişi taşımayan "anonim yanıtlayan" izine yazılır.
   - Kimin yanıtladığı yalnızca hatırlatma için davet durumunda kalır ve yanıtla eşlenmez.
7. **Arayüz düzeltmeleri.**
   - Tedarikçi ve angajman alanı birlikte olan formlarda (BİA tedarikçi bağımlılığı, sorumluluk, değerlendirme, risk) angajman seçici yalnızca seçilen tedarikçinin angajmanlarını gösterir.
   - Ayrıntı panelinde sekme çubuğu dar ekranda alt satıra kayar (süreklilik planı ayrıntısı 1500 px).

**Sonuç.**
- PRF-AN-06, RSK-AN-14, RSK-AN-26, RSK-AN-31 ve FRM-AN-40 kurumun değiştirebileceği varsayılanlarla kapandı.
- Varsayılan davranış değişikliği: süresi dolan risk kabulü artık işaretlenir (`risk.acceptance_expiry=flag`). Önceki davranış için parametre `remind` yapılır.
- PRF-AN-28 (tedarikçinin dış katılımcı olarak anket yanıtlaması) bu kararın kapsamı dışında kaldı: dış kimlik ve erişim modeli gerektirir, kurum ihtiyacı doğrulayınca ayrı karar yazılır.

## K-075 Risk taksonomisi, müşteri riski gizliliği ve hiyerarşik birim kapsamı (kurum kararına bağlı seçenekler)

**Bağlam.** Analizde üç madde kurumun kararını bekliyordu. RSK-AN-07: risk kategorileri kodda sabit 15 değerdi; kurum kendi risk taksonomisini kullanamıyordu. RSK-AN-56: müşteri şirketlerinin riskleri her role açıktı; müşteri gizliliği isteyen kurum bunu kısıtlayamıyordu. PLT-AN-10: birim kapsamı okumayı sınırlamıyor ve birim hiyerarşisini izlemiyordu, ama bunun karar kaydı yoktu. Üç konuda da seçim kurumundur. Bu yüzden her yetenek bir politika parametresinin arkasına kondu; varsayılan değer bugünkü davranışı korur. Üç madde de [Karar bekliyor] etiketini korur.

**Karar.**
1. **Düzenlenebilir risk taksonomisi (RSK-AN-07).**
   - Yeni politika `risk.categories`. Değeri sıralı bir listedir; her öğe `{"code", "label", "active"}` taşır. Varsayılan, bugünkü 15 kategori ve bugünkü Türkçe adlardır; hepsi etkindir.
   - Doğrulayıcı şunları ister:
     - kod küçük harfle başlar; küçük harf, rakam ve alt çizgiden oluşur (2–40 karakter) ve tekildir;
     - ad 2–60 karakterdir ve büyük/küçük harf farkı gözetmeden tekildir (içe aktarım adla da eşleştirir);
     - en az bir kategori etkindir;
     - yerleşik 15 kod listede kalır, çünkü modüller bu kodlarla risk açar (istisna → `compliance`, VKED ve veri varlığı → `privacy`, CMDB kuralı → `technology`, anket sorusu, demo).
   - Veritabanı doğrulayıcısı (`POLICY_DB_RULES`) iki tür kodun listeden çıkarılmasını engeller: politikaya bir kez kaydedilmiş kodlar ve kayıtlarda kullanılan kodlar (risk, senaryo, iştah beyanı, anket sorusu). Bu kodlar yalnızca pasif yapılabilir.
   - Pasif kategori nerede seçilemez: yeni riskte, senaryoda, iştah beyanında (kategori başına tek beyan kuralı aynen geçerli) ve anket sorusunda; kategorisi değiştirilen kayıtta da. Kontrol sunucudadır: `crud.validate` mevcut kaydı bilir.
   - Kayıtlı kayıt kategorisini korur ve başka alanları değişebilir.
   - Modülün kendiliğinden açtığı risk, yerleşik kodu pasif olsa da açılır (`origin_ref`: anket sinyali, `cmdb:`, `exception:`, `data_table:`, `dpia:`). BİA'dan açılan riskte kategoriyi kişi seçer; o risk etkin kategori ister.
   - Genel mekanizma: `Resource.choices` (alan → `işlev(db)` → `[{"value", "label", "active"}]`) ve isteğe bağlı `Resource.inactive_ok`. Aşağıdaki yerler listeyi buradan okur:
     - `crud.options` ve `crud.option_label`;
     - `crud.validate` (yalnızca `db` verilince; insert ve update her zaman verir);
     - `/metadata` (pasif değer `active: false` taşır);
     - içe ve dışa aktarım (ad veya kod; şablon ipucu yalnızca etkin adlar).

     Risk, senaryo, iştah beyanı ve sürümleri ile anket sorusu (`risk_category`) bu sağlayıcıyı kullanır. Anket sorusu, anketle ölçülen 9 yerleşik kategoriyle kurumun eklediği kategorileri sunar. `enums` yerleşik değerler olarak kalır.
   - Kategori adını politikadan alan yerler: formlar ve süzgeçler, Risk Panosu süzgeci ve kategori grafiği, ısı haritasının liste bağlantısı, risk ayrıntısı (`category_label`), risk raporu, iştah beyanları, İşlerim, GRC Takvimi, sağlık kontrolü ve dışa aktarım. Rapor o günkü adları `categories` ile içeriğe yazar; mühürlü rapor kendi adlarını gösterir.
   - Arayüzde pasif değer yeni seçimde listelenmez. Kayıtta zaten varsa "(pasif)" ekiyle görünür; süzgeçlerde de "(pasif)" ekiyle kalır.
2. **Gizli müşteri riski (RSK-AN-56).**
   - Yeni politika `risk.confidential_companies`: şirket kodları listesi. Varsayılan boştur; bu durumda kural kapalıdır ve bugünkü davranış sürer. Doğrulayıcı listedeki her kodun Şirketler'de var olmasını ister.
   - Kural açıkken bu şirketlerin risklerini şu kişiler görür: Yönetici ve Tedarikçi Yöneticisi (risk yöneticisi rolü), riskin sahibi, riskin biriminin kullanıcıları (`unit_scope.descendants` açıksa üst birimlerin kullanıcıları da). Sahibi olmayan gizli risk de gizlidir. Görüntüleyici, Denetçi, Uyum Sorumlusu, başka birimin kullanıcısı ve MCP anahtarı görmez.
   - Aynı kural riskin içeriğini gösteren alt kayıtlara da uygulanır:
     - değerlendirme, karar, işleme faaliyeti, KRİ ve ölçümü, gözden geçirme, anket sinyali bağı, nicel analiz;
     - riske bağlı kayıp olayı, öz değerlendirme kalemi;
     - CI, BİA, kontrol, hedef ve veri varlığı bağı;
     - denetim izinde riskin ve doğrudan alt kayıtlarının satırları.
   - Bulgu, politika istisnası, CI maruziyeti ve VKED bağımsız kayıtlardır ve görünür kalır. İstisna ayrıntısı gizli riskin bilgisini ve düzey farkını göstermez.
   - Uygulama:
     - `Resource.row_filter` artık isteğe bağlı olarak bağlantıyı da alır (`needs_db`, `crud.row_filter`). Listeleme, arama, dışa aktarım ve ilişki modeli sayıları bu süzgeci kullanır.
     - Tek kayıt okuma `can_read` ile yapılır. Diğer modüllerin riske bağlı kaynakları `guard_linked` ile otomatik korunur.
     - Bağlanma ve yazma denemeleri `before_save` sarmalayıcısıyla korunur. Kural açıkken gizli risk ile var olmayan risk aynı yanıtı alır (404 "…: kayıt bulunamadı"), yani yazma hatası da varlığı sızdırmaz.
   - Sayılar ve toplamlar yalnızca kişinin görebildiği risklerden hesaplanır; gizli riskler sayılardan çıkarılmaz, hiç sayılmaz. Toplam "gizli N risk var" diye bir bilgi vermez. Risk Panosu yanıtı yalnızca `limited` işaretini taşır.
   - Bazı içerikler sonradan süzülemez. Bunlar için kurallar:
     - Mühürlü risk raporu: tüm şirketleri kapsayan veya gizli şirketin raporu kural açıkken yalnızca Yönetici ve Tedarikçi Yöneticisine açıktır.
     - Kapanmış dönemin dondurulmuş sonucu: ilerleme ve profil, gizli olmayan tek şirketin dönemi değilse sınırlı kişiye gösterilmez.
     - Saklanan ortak çıktı: iç otomatik kontrol `supplier.risk_reviews` sonucu, icra anındaki kontrol tanımı ve BİA onay içeriği herkesin görünümüyle yazılır; gizli risk bunlara hiç girmez.
     - Günlük sağlık puanı geçmişi Yönetici görünümüyle hesaplanır ve yalnızca puan olarak gösterilir.
   - Denetlenen uçlar ve ekranlar. Hepsi `tests/test_karar_bekliyor_gorunurluk.py` içinde, iki motorda sınandı.
     - Kaynak uçları (liste ve tek kayıt): `supplier_risks`, `risk_assessments`, `risk_decisions`, `risk_actions`, `kris`, `kri_values`, `loss_events`, `rcsa_items`, `bia_risks`, `risk_reports`, `audit_log`.
     - Risk bağlamı ve işlemleri: `supplier_risks/{id}/context`, `quant`, `quantify`, `assessments`, `review`, PATCH, `kris/{id}/schedule`.
     - Panolar ve raporlar: `risks/overview`, `risks/report`, `risk_reports/{id}/content`, `risks/quant-summary`, `dashboard/summary`, `schedule`.
     - Arama, takvim ve İşlerim: `search`, `calendar`, `my-work`.
     - Sağlık, süreç ve model: `health-check`, `processes/{id}/context`, `processes-map`, `model`.
     - Bağlam ekranları: `controls/{id}/context`, `objectives/{id}/context`, `bias/{id}/context`, `cmdb_cis/{id}/context`, `rcsa_campaigns/{id}/context`.
     - Dışa aktarım ve MCP: `export/supplier_risks` (yalnızca yönetim seviyesi) ve MCP anahtarıyla liste ve tek kayıt.
     - Testi yazılmadan kodda süzülenler: dönem bağlamı, iştah beyanından etkilenen riskler, Firma 360 çıkış listesi, denetim evreni önceliği ve plan üretimi, uyum izlenebilirliği, soy kütüğü etki analizi ve dışa aktarımı, veri varlığı riski, anket sinyali aday riskleri ve sinyal bağlama, CI bağlama, öz değerlendirme yanıt, aktarım ve kapanışı, istisna ayrıntısı ve özeti.
   - Anket sinyalinin kendi riski (anketten açılan risk) sinyal ekranında kodla görünmeye devam eder.
   - Firma kaydının etkinleştirme ön koşulu ("değerlendirilmiş risk var mı") tüm riskler üzerinden evet/hayır olarak hesaplanır; durum geçişi kişiye göre değişmez.
3. **Okuma kapsamı ve hiyerarşik yazma kapsamı (PLT-AN-10).**
   - Okuma tasarım gereği kurum geneli açıktır. Gerekçe GRC şeffaflığıdır: riskler, kontroller ve bulgular birimler arası görülür ve karşılaştırılır.
   - Hassas veri birim kapsamıyla değil, ayrı satır kurallarıyla korunur: kısıtlı kanıt, korumalı doküman ve gizli müşteri riski (madde 2).
   - Yeni politika `unit_scope.descendants`. Varsayılan `false`: Birim Kullanıcısı yalnızca atandığı birimin kaydına yazar (bugünkü davranış). `true`: atandığı birimlerin bütün alt birimlerinin (`tdr_org_units.parent_id` zinciri) kayıtlarına da yazar.
   - Hiyerarşik kapsam aşağıdan yukarı yazma izni vermez.
   - Hesap `crud.unit_reach` işlevindedir ve ziyaret edilen birimleri tutar. Eski veride döngü olsa da her birim bir kez sayılır, sonsuz döngü olmaz.
   - Bu hesabı kullananlar:
     - `crud.check_scope`;
     - veri tablosu, veri kalitesi ve yapay zekâ sistemi ekranlarının "düzenleyebilir" işaretleri;
     - gizli müşteri riskinin birim koşulu.
   - Hata iletisi kural açıkken "Yalnızca kendi biriminizin ve alt birimlerinin kayıtlarını değiştirebilirsiniz" olur. `/metadata` `unit_scope_descendants` döndürür; form uyarısı buna göre yazılır.

**Sonuç.**
- Üç yetenek de Politika Parametreleri'nden açılır: `risk.categories`, `risk.confidential_companies`, `unit_scope.descendants`. Varsayılanlarla davranış değişmez. Seçim kurumundur ve maddeler [Karar bekliyor] etiketini korur.
- Kurumun eklediği kategori, risk ve senaryo kayıtlarında, iştah beyanlarında ve anket sorularında kullanılır. Pasif kategori geçmiş kayıtları bozmaz.
- Gizlilik kuralı açıkken yetkisiz kişi gizli riskin varlığını liste, sayı, arama, takvim, bağlam ekranı, hata iletisi veya denetim izi yoluyla öğrenmez. Denetçinin de bu riskleri görmesi gerekiyorsa kurum, iç denetim görevini Tedarikçi Yöneticisi rolüyle yürütür ya da kuralı kapatır.
- Veri modeli değişmedi: yeni tablo veya sütun yok, yalnızca politika parametreleri eklendi.

## K-076 Kurum kararları: gizli risk çemberi ve ikinci etkensiz yerel hesap (2026-12-09)

**Bağlam.** K-075 ve K-073 uygulanırken üç soru kurumun seçimine bırakılmıştı: (a) iç Denetçi gizli müşteri risklerini görsün mü; (b) gizli riskte yetki çemberi dışındaki faaliyet veya KRİ sahibi kendi kaydını görsün mü; (c) platform erişim gözden geçirmesi, ikinci etkeni olmayan yerel hesabı risk olarak işaretlesin mi. Kurum 2026-12-09'da yanıtladı.

**Karar.**
1. Denetçi gizli müşteri risklerini görmez. Çember K-075 md. 2'deki gibi kalır: Yönetici, Tedarikçi Yöneticisi, riskin sahibi ve riskin biriminin kullanıcıları. Gizli müşteri riskini kapsayan bir iç denetim gerekirse görev Tedarikçi Yöneticisi rolüyle yürütülür ya da `risk.confidential_companies` denetim süresince boşaltılır (değişiklik gerekçeli ve denetim izindedir).
2. Gizli riskin faaliyet veya KRİ sahibi çember dışındaysa kendi kaydını da görmez. Kayıt riskin içeriğini taşır; sahiplik tek başına çembere girme gerekçesi sayılmaz. Bu durumda faaliyet veya KRİ çember içindeki birine atanır; sahibine bildirim gitmez çünkü kayıt kendisine görünmez. Riskin sahibi çember içindedir (md. 1).
3. Yerel girişli kurulumda (`TEDARIK_AUTH_MODE=local`) iki adımlı doğrulaması (TOTP) açık olmayan etkin yerel hesap erişim listesinde **"İkinci etken yok (yerel hesap)"** (`no_second_factor`, sıralama ağırlığı 3) ile işaretlenir. İşaret `auth.local_mfa` değerinden bağımsızdır: parametre `off` iken de hesap yalnızca parolayla girer ve işaretlenir. Entra ID hesapları ve geliştirme kipi işaretlenmez. İşaretli hesap "İşaretsiz N hesabı uygun say" toplu onayına girmez; gözden geçiren tek tek karar verir. Gözden geçirme başlatılınca işaret kalemde donar ve CSV kanıtında görünür.

**Sonuç.**
- (a) ve (b) davranış değişikliği getirmez; K-075'teki varsayılan kalıcı kurum kararıdır.
- (c) ile erişim gözden geçirmesi ISO/IEC 27001 A.5.17 ve A.8.5 (güvenli kimlik doğrulama) için kanıt üretir. TOTP'yi herkese zorunlu kılmak için `auth.local_mfa` = `required` seçilir (K-073); o durumda işaret yalnızca henüz kaydolmamış hesaplarda görünür.

## K-077 Kurum kararları: kalan üç madde ve yerel iki adımlı giriş (2026-12-09)

**Bağlam.** Analizin 450 açık noktasından üçü kurumun kararını bekliyordu: tedarikçi anketini kimin yanıtlayacağı (PRF-AN-28), kriz görevlerinin ServiceNow'da izlenip izlenmeyeceği (BCM-AN-26) ve ISO/IEC 42001 eşlemesi (KVY-AN-43). K-073'te yerel iki adımlı girişin zorunlu olup olmayacağı (`auth.local_mfa`) da kuruma bırakılmıştı. Kurum 2026-12-09'da yanıtladı.

**Karar.**
1. *PRF-AN-28.* Tedarikçi anketlerini (memnuniyet, öz değerlendirme, güvenlik soru formu) tedarikçinin kendisi yanıtlamaz; şirket içindeki sahibi ve paydaşları yanıtlar. Dış katılımcı, bağlantıyla yanıt ve tedarikçi hesabı açılmaz; PRF-V-11 varsayımı kalıcıdır. Kararı ekranda karşılamak için kampanyanın Davetliler sekmesine **Sahip ve paydaşları davet et** eklenir (`POST /survey_campaigns/{id}/invite` gövdesinde `"respondents": "owners"`):
   - Her hedefe firmanın sahibi (`suppliers.owner`) ve süren (planlı, aktif, sona eriyor) angajmanlarının iş sahipleri (`engagements.business_owner`) davet edilir. Angajman anketinde yalnızca o angajmanın iş sahibi ve firma sahibi davet edilir.
   - Kişi yalnızca sahibi veya paydaşı olduğu hedef için davet edilir. Davetin birimi angajmanın birimidir; yalnızca firma sahibiyse kişinin tek birimi yazılır (PRF-AN-26).
   - Kullanıcıya bağlı olmayan, devre dışı veya erişim süresi dolmuş kişi atlanır. Sahibi ve paydaşı olmayan hedef yanıtta ve iletide listelenir. Diğer davetler eklenir (elle davetteki "hepsi veya hiçbiri" kuralı bu kipte uygulanmaz). Zaten davetli olan atlanır. Denetim izine `mode: owners` ile yazılır.
   - Bağımsız ankette (`subject = none`) tedarikçi olmadığı için bu kip reddedilir.
2. *BCM-AN-26.* Kriz görevleri şimdilik ServiceNow'a yazılmaz. ServiceNow'a yazma K-027 (7) ile yalnızca DÖF'te kalır. İhtiyaç doğarsa yeni karar yazılır.
3. *KVY-AN-43.* ISO/IEC 42001 eşlemesi lisanslı metin sağlandığında yapılır. Lisanslı metin dış bağımlılıktır; madde bu bağımlılık giderilene kadar açık kalır. Yapay zekâ envanteri bugün AB Yapay Zekâ Tüzüğü'ne göre değerlendirir.
4. *Yerel iki adımlı giriş.* `auth.local_mfa` varsayılanı `optional` kalır; yerel hesaplarda TOTP zorunlu değildir. Kurum Entra ID bağlantısı kurulunca girişi `TEDARIK_AUTH_MODE=entra` yapar. Bu kipte yerel parola ve TOTP yolları kapanır; ilk kurulumda açılan yerel yönetici hesabı Kullanıcılar ekranından devre dışı bırakılır. K-076 md. 3 geçerlidir: geçiş tamamlanana kadar erişim gözden geçirmesi ikinci etkeni olmayan yerel hesabı işaretler.

**Sonuç.**
- Analizde açık nokta: 450'den 449'u giderildi. Yalnızca KVY-AN-43 lisanslı metin beklediği için açık kalır.
- Analiz bölüm üreticisi (`scripts/analiz_acik_noktalar.py`) yeni bir not türünü tanır: `**Karar verildi (tarih):**`. Bu nottaki kalem açık sayılır ama "kurum kararı bekleyen" tablosundan çıkar ve "karara bağlandı, dış girdi bekliyor" olarak ayrıca listelenir.
- Kurulum belgeleri `auth.local_mfa` için "üretimde `required` önerilir" yerine bu kararı anlatır.
- Test: `tests/test_k077.py`.

## K-078 Depodan eksiksiz kurulum: herkese açık veri dökümü, tek adımda yükleme ve demo hesapları (2026-12-09)

**Bağlam.** Test sunucusundaki (Hetzner) verinin bir bölümü yalnızca sunucuda bulunur: önceki sürümlerle yüklenmiş ve sonradan bölüm eklenmiş demo kayıtları, kabul testlerinin kayıtları, veri yönetişimi kataloğu ve kanıt dosyaları. Kurum kodu GitHub'dan çekip kurduğunda bu veri gelmiyordu. K-037 dökümü vardı ama elle yükleniyordu, demo kişileri hesap olarak gelmiyordu ve döküm bir gün eskiydi. Ayrıca depo herkese açıktır. Denetim izindeki giriş, çıkış ve başarısız giriş olayları istemci IP adresini ve girişte yazılan kullanıcı adını taşır (PLT-AN-01, K-048). Bu bilgiler herkese açık dökümde bulunmamalıdır.

**Karar.**
1. *Herkese açık döküm.* `python -m tedarik.dataio export --public` denetim izinden hesap olaylarını çıkarır. Bunlar `object_type = users` olan satırlardır: giriş, başarısız giriş, çıkış, parola değişimi ve sıfırlama, iki adımlı doğrulama, hesap açma ve güncelleme. Hesaplar zaten taşınmadığı için (K-037, K-042) bu satırların hedef kurulumda anlamı yoktur. Döküm `public: true` ve çıkarılan satır sayısını (`dropped`) taşır. Kurum içi taşıma dökümü (`--public` olmadan) değişmez.
2. *Kurulum işinin dökümü.* `data_export` girdisi dökümü `--public` ile alır. Kabul testi istendiyse döküm kabul bittikten sonra alınır, böylece kabul kayıtları da dökümde olur. Dala eklemeden önce şunlar denetlenir: döküm herkese açık kipte olmalı, hesap ve sır tabloları ile parola özeti bulunmamalı, denetim izinde hesap olayı kalmamalı. E-posta adresleri yalnızca sentetik test alanlarında (`.test`, `example.*`) veya standart metinlerinin alanlarında (`.gov`) bulunabilir. Aykırılıkta döküm eklenmez; günlüğe değer değil yalnızca sayı yazılır.
3. *Tek adımda yükleme.* `settings.env` dosyasına (veya ortama) `TEDARIK_LOAD_DUMP=1` yazılırsa `deploy.sh` kapsayıcılar açıldıktan sonra `veri-dokumu/hetzner-demo.json.gz` dosyasını yükler. Değer bir dosya yolu da olabilir. Yükleme standart kütüphanesi kurulmadan önce yapılır, böylece kütüphane dökümün üzerine güncellenir.
   - Yükleme `import --if-empty` ile yapılır. Kurulumda iş verisi varsa (GUARD tabloları) döküm yüklenmez, kurulum hata vermeden sürer (`DATA_PRESENT`). Ayar kalıcı olabilir ve her güncellemede güvenlidir.
   - Yükleme tek işlemdir. Hata ayrıntısı (Python izi) günlüğe değil, yalnızca root'un okuyabildiği `/opt/tedarik/.data-import.err` dosyasına yazılır.
4. *Demo hesapları.* Yerel girişte, döküm yüklendikten hemen sonra `python -m tedarik.demo accounts` çalışır. Bu komut `demo.USERS` listesindeki sentetik kişilerin hesaplarını açar ve her hesaba rolünü ve birimini atar. Birimler dökümdeki birim adlarıyla eşlenir.
   - Geçici parolalar yalnızca `/opt/tedarik/.demo-users` dosyasına eklenir ve ilk girişte değiştirilir. Var olan hesaba dokunulmaz.
   - Komut yalnızca demo verisi olan kurulumda çalışır. Kurumsal girişte (Entra ID) çalışmaz, çünkü kişiler Entra'dan gelir.
   - Gerçek hesap veya kabul hesapları (`kabul.*`) dökümden açılmaz.
5. *Üretim.* Varsayılan `TEDARIK_LOAD_DUMP=0`'dır. Döküm gösterim, eğitim ve kabul sunucusu içindir. Döküm yüklenmiş kurulum, gerçek veri girilmeden önce sıfırlanmalıdır (`KURULUM.md` 7).

**Sonuç.**
- Kurulum belgesi: `KURULUM.md` (depo kökünde, adım adım; `docs/DAGITIM.md` başvuru belgesi olarak kalır).
- Testler: `tests/test_k078.py` (herkese açık döküm, `--if-empty`, demo hesapları) ve `tests/test_kurulum.py` (betik akışı; parola ve hata izi günlüğe gitmez).
