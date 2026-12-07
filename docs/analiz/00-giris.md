# 00. Giriş, terimler, genel kabul ve varsayımlar

> Özet: Bu doküman GRC platformunun (çalışma adı "GRC Platformu", `TEDARIK_APP_NAME`) süreçlerini analiz düzeyinde
> anlatır. Her süreç için amaç, kapsam, roller, süreç akışı, durumlar, iş kuralları, kabuller, varsayımlar, istisnalar,
> veri, kontroller ve açık noktalar verilir. Kaynak, deponun bu sürümündeki koddur. Kullanım adımları için uygulama
> içindeki **Yardım** kılavuzlarına bakın.

## 0.1 Amaç ve okur

Bu doküman şu sorulara yanıt verir: sistem bugün hangi süreci hangi adımlarla yürütüyor, hangi kuralı sistem
zorunlu kılıyor, hangisi kullanıcıya bırakılmış, tasarım hangi kabullere ve kurum hakkındaki hangi varsayımlara
dayanıyor, iyi pratiğe göre nerede eksik var.

| Okur | Kullanım |
| --- | --- |
| Süreç sahibi, iş analisti | Sürecin sistemdeki karşılığını doğrulamak, kurum prosedürüyle karşılaştırmak, değişiklik talebi yazmak |
| İç denetçi, GRC uzmanı | Kontrol ve iz kayıtlarının neyi kanıtladığını, görev ayrılığının nerede zorunlu olduğunu görmek |
| Bilgi güvenliği, KVKK sorumlusu | Kişisel veri, yetki, kanıt erişimi ve entegrasyon kabullerini değerlendirmek |
| Geliştirici | Kuralların nerede uygulandığını ve hangi kararlara (K-0xx) dayandığını izlemek |

Kılavuzlar (`tedarik/data/kilavuz/`) "nasıl yapılır"ı, bu doküman "ne, neden, hangi kuralla"yı anlatır. İkisi
çeliştiğinde kod esastır; bölümlerde tespit edilen çelişkiler **Açık noktalar** altında listelenmiştir.

## 0.2 Kapsam

| Bölüm | Konu | Önek | Dayanak |
| --- | --- | --- | --- |
| [01](01-platform.md) | Platform ortak işleyişi: kimlik, rol ve yetki, birim kapsamı, ortak kayıt kuralları, politika parametreleri, bildirim ve entegrasyon, veri aktarımı, iş takibi | PLT | K-011 – K-013, K-017, K-024, K-025, K-035 – K-037 |
| [02](02-firma-ve-tedarikci.md) | Firma ve tedarikçi yönetimi | FRM | K-015, K-017, K-018, K-044 |
| [03](03-performans-ve-anket.md) | Tedarikçi performansı ve anketler | PRF | ISO/IEC 20000-1 md. 8.3.4 |
| [04](04-risk-yonetimi.md) | Kurumsal risk yönetimi | RSK | ISO 31000, K-015, K-018, K-027 |
| [05](05-kontrol-ve-uyum.md) | Kontrol yönetimi ve uyum çerçevesi | KNT | K-023, K-026, K-038, K-042, K-043 |
| [06](06-denetim-ve-guvence.md) | Denetim ve güvence | DNT | K-022, K-023, K-026 |
| [07](07-is-surekliligi.md) | İş sürekliliği ve kriz yönetimi | BCM | ISO 22301, K-020, K-027 |
| [08](08-surec-dokuman-cmdb.md) | Süreç kataloğu, doküman ve varlık (CMDB) yönetimi | SDV | ISO/IEC 20000-1, ISO 9001 md. 7.5, K-019, K-039, K-040 |
| [09](09-veri-yonetisimi.md) | Veri yönetişimi | VY | K-028, K-030 – K-032, K-041 |
| [10](10-kisisel-veri-ve-yz.md) | Kişisel veri (KVKK/GDPR) ve yapay zekâ yönetişimi | KVY | K-029, K-033, K-034 |
| [11](11-acik-noktalar.md) | Açık noktalar özeti, önerilen giderme sırası, karar bekleyen konular | — | Bölüm 01–10 |

**Kapsam dışı.** Kurulum ve işletim (bkz. `docs/DAGITIM.md`), ekran adım adım kullanımı (kılavuzlar), kaynak
kodun iç tasarımı (bkz. `docs/MIMARI.md`, `docs/VERI_MODELI.md`). Varsayılan olarak kapalı olan **kaynak bulma**
(`sourcing`) ve **genel iş akışı** (`workflow`) modülleri Bölüm 02'de yalnızca durumlarıyla anılır.

Standart ve mevzuat metinleri alıntılanmaz; yalnızca madde numarası ve kısa Türkçe başlık verilir. Platformda
tam metni bulunan standartlar yalnızca tam metniyle dağıtılabilenlerdir (bkz. Bölüm 05).

## 0.3 Nasıl okunur

Her bölüm bir **bağlam** alt bölümüyle açılır, ardından her alt süreç aynı iskeletle anlatılır:

| Başlık | İçerik |
| --- | --- |
| Amaç, Kapsam, Dayanak, Tetikleyiciler, Girdiler/çıktılar | Sürecin sınırı ve neden var olduğu |
| Roller | Sistem rolü ile kayıt düzeyindeki görevin ayrı ayrı sorumluluğu ve yetkisi |
| Süreç akışı | Akış diyagramı ve adım tablosu (kim, ne yapar, sistem ne denetler) |
| Durumlar ve geçişler | Kaydın durum alanı varsa durum diyagramı ve geçiş koşulları |
| İş kuralları | Numaralı kurallar ve her kuralın nasıl uygulandığı |
| Kabuller, Varsayımlar | Aşağıdaki tanımlarla |
| İstisnalar ve hata durumları | Kullanıcının göreceği retler, uç durumlar |
| Veri | Sürecin kayıtları, önemli alanlar, değişmezlik |
| Kontroller, izlenebilirlik ve raporlama | İz, dört göz, pano, hatırlatma |
| Diğer süreçlerle bağ | Hangi kaydın hangi bölüme ne aktardığı |
| Açık noktalar ve öneriler | Eksik, risk, çelişki veya karar bekleyen konu ve öneri |

**Kimlikler.** Her bölüm kendi önekiyle numaralanır: iş kuralı `ÖNEK-İK-nn`, kabul `ÖNEK-KB-nn`, varsayım
`ÖNEK-V-nn`, açık nokta `ÖNEK-AN-nn`. Bu bölümdeki genel kabul ve varsayımlar `GNL-` önekini taşır. `K-0xx`
biçimindeki atıflar `docs/KARARLAR.md` içindeki tasarım kararlarıdır.

**"Uygulama" sütunu.** İş kurallarının nasıl uygulandığı şu değerlerle belirtilir:

| Değer | Anlamı |
| --- | --- |
| Sistem engeller | Kurala aykırı kayıt veya geçiş reddedilir (HTTP 400/409 ve Türkçe ileti) |
| Sistem uyarır / işaretler | Kayıt kabul edilir; pano, sağlık kontrolü, İşlerim veya rozetle görünür kılınır |
| Sistem otomatik yapar | Kullanıcı eylemi olmadan hesaplanır, üretilir veya güncellenir |
| Politika parametresi | Değer `Politika Parametreleri` ekranındaki kodla yönetilir; varsayılan değer öneridir |
| Yöneticinin tanımladığı veri | Kural bir tanım tablosundan okunur (ör. risk kriterleri, kritiklik seviyeleri) |
| Prosedürel | Sistem denetlemez; kurum prosedürüne ve kullanıcıya bırakılmıştır |

**Kabul ve varsayım.** *Kabul*, tasarımda bilerek alınmış ve sistemin ona göre çalıştığı karardır; değiştirmek
kod değişikliği ister. *Varsayım*, kurum, ortam veya kullanıcı davranışı hakkında doğru kabul edilen önermedir;
her varsayımın sonunda "Geçersizse" ile yanlış çıkarsa etkisi yazılıdır. Analiz çalıştaylarında önce varsayımlar
doğrulanmalıdır.

**Diyagramlar.** Akış ve durum diyagramları Mermaid ile yazılmıştır; GitHub ve Mermaid destekleyen
düzenleyicilerde çizim olarak görünür.

## 0.4 Platformun bağlamı

Platform; tedarikçi yönetimi portalı olarak başlamış, kurumsal risk, uyum ve denetim, iş sürekliliği, doküman,
CMDB, veri yönetişimi ve kişisel veri yönetimini kapsayan tek kiracılı bir GRC platformuna dönüşmüştür (K-016).
Tüm modüller tek veritabanını ve tek yetki modelini paylaşır; bir kayıt (ör. firma, süreç, CI, veri tablosu)
birden çok sürecin ortak nesnesidir.

```mermaid
flowchart LR
    subgraph Kaynaklar["Dış kaynaklar"]
        SN["ServiceNow (CMDB, görev)"]
        MCP["MCP istemcileri"]
        TOP["Kurum ağındaki toplayıcı"]
        XLS["Excel / CSV"]
        ENT["Entra ID"]
    end
    subgraph Platform["GRC platformu"]
        ORT["01 Ortak işleyiş: kimlik, yetki, iz, politika, bildirim"]
        FRM["02 Firma ve tedarikçi"]
        PRF["03 Performans ve anket"]
        RSK["04 Risk"]
        KNT["05 Kontrol ve uyum"]
        DNT["06 Denetim ve güvence"]
        BCM["07 İş sürekliliği ve kriz"]
        SDV["08 Süreç, doküman, CMDB"]
        VY["09 Veri yönetişimi"]
        KVY["10 Kişisel veri ve yapay zekâ"]
    end
    ENT --> ORT
    XLS --> ORT
    SN --> SDV
    MCP --> PRF
    TOP --> VY
    FRM --> PRF
    PRF -- "risk sinyali" --> RSK
    SDV -- "CI kuralı" --> RSK
    BCM -- "BİA riski" --> RSK
    RSK --> KNT
    KNT --> DNT
    DNT -- "bulgu, DÖF" --> KNT
    VY -- "kalite sonucu" --> KNT
    VY --> KVY
    SDV --> BCM
    FRM --> BCM
```

**Üç savunma hattı.** Birinci hat (süreç ve kontrol sahipleri, uygulayıcılar) kayıtları girer, kontrolleri icra
eder; ikinci hat (risk, uyum, veri yönetişimi işlevleri; çoğunlukla Tedarikçi Yöneticisi ve Yönetici rolleri)
çerçeveyi tanımlar ve izler; üçüncü hat (iç denetim, Denetçi rolü) bağımsız olarak test eder ve denetim izini okur.
Platform bu ayrımı rol yetkileri ve kayıt düzeyinde görev ayrılığı kurallarıyla destekler; hangi kuralın sistemde
zorunlu olduğu ilgili bölümlerde belirtilmiştir.

## 0.5 Roller

Platformda iki tür rol vardır ve dokümanın her yerinde ayrı tutulur.

**Sistem rolleri** kullanıcının platformda neyi okuyup yazabileceğini belirler (bkz. Bölüm 01):

| Sistem rolü | Seviye | Özet |
| --- | --- | --- |
| Yönetici | tam | Tanımlar, kullanıcılar, politikalar, entegrasyonlar; tüm kayıtlar |
| Tedarikçi Yöneticisi | yönetim | Ana veri ve çoğu GRC kaydının yönetimi, içe/dışa aktarma, onaylar |
| Birim Kullanıcısı | yazma | Yalnızca kendi biriminin kapsamındaki kayıtlara yazar; okuma geniştir |
| Denetçi | okuma | Tüm kayıtları ve denetim izini okur; denetim ve test kayıtlarında kendi işini yürütür |
| Görüntüleyici | okuma | Kayıtları okur; denetim izini göremez |
| Makine kimlikleri | — | MCP anahtarı, toplayıcı anahtarı: yalnızca kaynağın açıkça izin verdiği işlemi yapar |

**Kayıt düzeyindeki görevler** bir kaydın alanında adı yazılı kişidir ve yetki vermez; yalnızca o kayıtta sorumluluk
ve bazı kurallarda görev ayrılığı doğurur. Örnekler: ilişki sahibi (firma), risk sahibi, kontrol sahibi ve
uygulayıcı, süreç sahibi, doküman hazırlayan / kontrol eden / onaylayan, veri sahibi ve veri sorumlusu, BİA ve plan
sahibi. Bir kullanıcının kayıt düzeyinde görev üstlenebilmesi için uygun sistem rolüne de sahip olması gerekir.

## 0.6 Genel kabuller

Aşağıdaki kabuller tüm bölümler için geçerlidir; bölümler yalnızca kendilerine özgü kabulleri ayrıca yazar.

- `GNL-KB-01` Platform tek kiracılıdır; içinde birden çok şirket (kendi şirketimiz, grup şirketleri, müşteri
  şirketleri) kayıt olarak tutulur. Risk ve süreç kayıtları şirkete bağlanır (K-018).
- `GNL-KB-02` Üretim veritabanı PostgreSQL, geliştirme ve test SQLite'tır; iş kuralları iki motorda aynı sonucu
  verir (K-011).
- `GNL-KB-03` Kayıt kodları (ör. FRM-0001, RSK-0001) sunucuda, kayıt türüne özgü sayaçla üretilir; arayüz veya
  API'den kod alınmaz, verilen kod yok sayılır (K-017). Önek değişirse yeni seri başlar; eski kodlar korunur.
- `GNL-KB-04` Hiçbir kayıt silinmez; silme uç noktası yoktur. Kaydın ömrü durum alanıyla (pasif, kapalı, sona erdi,
  arşiv vb.) sonlandırılır.
- `GNL-KB-05` Değerlendirme, karar, iz, revizyon, geçmiş gibi kayıtlar değişmezdir; veritabanı tetikleyicisi
  güncellemeyi reddeder. Düzeltme yeni kayıtla yapılır.
- `GNL-KB-06` Her yazma işlemi denetim izine (kim, ne zaman, hangi kayıt, önceki ve sonraki değer özeti) yazılır.
  Denetim izini Yönetici ve Denetçi okur.
- `GNL-KB-07` Süreç kuralları (sıklık, eşik, süre) politika parametresi veya yöneticinin tanımladığı tablo olarak
  tutulur; varsayılan değerler iyi pratiğe dayalı öneridir ve kurum tarafından değiştirilir.
- `GNL-KB-08` Zaman damgaları UTC olarak saklanır; tarih alanları gün düzeyindedir. "Bugün" sunucunun yerel
  tarihidir. Ay ekleyerek hesaplanan vadelerde gün 28'i geçmez (ör. 31 Ocak + 1 ay → 28 Şubat).
- `GNL-KB-09` Para alanları ondalık (DECIMAL) tutulur; para birimi alanı olan kayıtlarda varsayılan TRY'dir.
  Kur çevrimi yapılmaz.
- `GNL-KB-10` Arayüz ve hata iletileri Türkçedir; arama Türkçe harf katlamayla (ı/i, ş/s …) yapılır.
- `GNL-KB-11` Arayüz dış kaynak (CDN, yazı tipi, betik) kullanmaz; grafikler satır içi SVG ile çizilir. İçerik
  güvenlik politikası bunu zorunlu kılar.
- `GNL-KB-12` Yapay zekâ yardımı yalnızca öneri üretir; kayda dönüşmesi insan onayı ister (K-025).
- `GNL-KB-13` Platform kaynak sistemlerdeki iş verisini (ham veri) okumaz ve saklamaz; veri yönetişimi ve kişisel
  veri keşfinde yalnızca meta veri ve sayılar gelir (K-028 – K-030).
- `GNL-KB-14` Standart ve mevzuat metni yalnızca tam ve dağıtılabilir metniyle yüklenir; tam metni olmayan
  çerçeveler madde numarası ve kısa Türkçe başlıkla tanımlanır (K-023).
- `GNL-KB-15` Listeler sayfa başına en çok 1000 kayıt döner; Excel dışa aktarımının satır sınırı vardır, büyük
  çıktı CSV ile alınır.
- `GNL-KB-16` Demo ve test verisi sentetiktir; gerçek kişi ve firma verisi depoya girmez.

## 0.7 Genel varsayımlar

- `GNL-V-01` Platformu yalnızca kurumun iç kullanıcıları kullanır; tedarikçiler ve müşteriler platforma giriş
  yapmaz, anketleri iç kullanıcılar yanıtlar. Geçersizse: dış kullanıcı için ayrı kimlik, kapsam ve veri ayrımı
  tasarımı gerekir.
- `GNL-V-02` Kurumsal kimlik tek kiracılı Entra ID'dir; MFA Entra tarafında zorunlu tutulur. Yerel hesap geçiş ve
  acil durum içindir. Geçersizse: oturum ve MFA kontrolünün platform içinde yeniden tasarlanması gerekir.
- `GNL-V-03` Kullanıcıların birim atamaları güncel tutulur. Birim kapsamı yetkisi bu atamaya dayanır. Geçersizse:
  Birim Kullanıcısı başka birimin kaydına yazamaz veya ayrılan kullanıcı eski biriminde yazmaya devam eder;
  platform erişim gözden geçirmesi bu riski azaltır (bkz. Bölüm 05).
- `GNL-V-04` Sunucunun yerel saat dilimi kurumun saat dilimidir (Türkiye). Geçersizse: gün sınırındaki vade ve
  gecikme hesapları bir gün kayabilir.
- `GNL-V-05` Kurum BT varlıkları ve operasyon görevleri için ServiceNow kullanır; CMDB ana kaynak ServiceNow'dur,
  platform salt okunur senkron alır. Geçersizse: CMDB verisi içe aktarma veya MCP itmesiyle beslenmelidir.
- `GNL-V-06` Kurum ağında platforma meta veri iten bir toplayıcı çalıştırılabilir. Geçersizse: veri kataloğu ve
  kalite sonuçları elle veya dosyayla beslenir; otomatik gözlem yapılamaz.
- `GNL-V-07` Kurum Türkiye'de yerleşiktir; kişisel veri süreçlerinde KVKK birincil, GDPR ikincil çerçevedir.
  Geçersizse: süreler (başvuru 30 gün, ihlal 72 saat) ve envanter yapısı yeniden değerlendirilmelidir.
- `GNL-V-08` Kurumun süreç kataloğu ISO/IEC 20000-1 madde yapısıyla paralellik gösterir; önerilen kategoriler
  yönetici tarafından kuruma uyarlanır (K-039). Geçersizse: kategori ağacı serbestçe yeniden kurulur, kod
  değişikliği gerekmez.
- `GNL-V-09` Tek para birimiyle raporlama yeterlidir. Geçersizse: kur tablosu ve çevrim kuralı gerekir.
- `GNL-V-10` İçe aktarmada kullanılan SAP ve Dynamics sütun başlıkları tahminidir; gerçek dosya örnekleriyle
  doğrulanmalıdır. Geçersizse: eşleşmeyen başlıklar elle eşlenir veya takma ad listesi güncellenir.

## 0.8 Terimler

| Terim | Anlamı |
| --- | --- |
| Firma | Platformda bir kez kaydedilen tüzel kişi; tedarikçi, müşteri, iş ortağı vb. ilişkileri ayrı satırlardır (K-044) |
| Tedarikçi | Tedarikçi ilişkisi olan firma; kritiklik, segment ve tedarikçi durumu bu ilişkiye aittir |
| Angajman | Bir birimin bir tedarikçiden aldığı ürün/hizmet ilişkisi; sahibi satın alan birimdir |
| Şirket | Risk ve süreç kapsamını belirleyen kayıt: kendi şirketimiz veya müşteri şirketi (K-018) |
| Birim kapsamı | Birim Kullanıcısının yalnızca kendi biriminin kayıtlarına yazabilmesi kuralı |
| Kontrol görevi | Bir kontrolün belirli dönem için icrası; uygulayıcı icra eder, kontrol sahibi onaylar (K-038) |
| Kontrol testi | Denetçinin kontrol etkinliğini bağımsız olarak sınaması; icradan ayrı kayıttır |
| DÖF | Düzeltici ve önleyici faaliyet |
| BİA | İş etki analizi |
| RTO / RPO / MTPD | Hedef kurtarma süresi / hedef kurtarma noktası / kabul edilebilir en uzun kesinti süresi |
| KRİ | Kilit risk göstergesi |
| RCSA | Risk ve kontrol öz değerlendirmesi |
| CI | Yapılandırma öğesi (CMDB kaydı) |
| CDE | Kritik veri öğesi |
| VERBİS | Veri Sorumluları Sicil Bilgi Sistemi |
| VKED | Veri koruma etki değerlendirmesi (DPIA) |
| SoA | Uygulanabilirlik bildirgesi |
| Politika parametresi | Yöneticinin değiştirebildiği süreç kuralı değeri (`Politika Parametreleri`) |
| Sağlık kontrolü | Eksik veya gecikmiş kayıtları kurala göre listeleyen izleme ekranı |
| İşlerim | Oturumdaki kullanıcıya düşen açık işlerin listesi |

## 0.9 Doküman yönetimi

- Kaynak: depodaki `docs/analiz/` klasörü; her bölüm ayrı dosyadır. Doküman kodla birlikte sürümlenir.
- Güncelleme kuralı: bir süreç davranışını değiştiren her değişiklik ilgili bölümü de günceller; yeni karar
  (K-0xx) ilgili bölümün Dayanak ve Kabuller kısmına işlenir.
- Bu sürüm firma modeli (K-044) ve ek düzeltmeleri dahil, 2026-12-07 tarihli kodu anlatır. Doküman
  hazırlanırken giderilen açık noktalar silinmemiş, yanına **Giderildi (tarih)** notu eklenmiştir; Bölüm 11
  bunları ayrı sayar.
- Açık nokta giderildiğinde ilgili bölümdeki maddeye aynı biçimde not eklenir, iş kuralı tablosu güncellenir ve
  Bölüm 11 yeniden üretilir.
