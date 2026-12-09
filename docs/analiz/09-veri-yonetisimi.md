# 09. Veri yönetişimi

> Özet: Bu bölüm, kurumun veri varlıklarının katalogda tanımlanmasını, sorumlularının atanmasını, iş sözlüğünün dört göz onayıyla yönetilmesini, kritiklik ve gizlilik tanımlarını, kod tablolarında kayıt düzeyinde terim bağını, meta verinin toplayıcıyla otomatik toplanmasını, soy kütüğü ve etki analizini, veri kalitesi kurallarını ve yönetişim göstergelerini anlatır. Platform kaynak sistemlere bağlanmaz ve iş verisini okumaz; yalnızca meta veri, ölçüm ve sonuç saklar. Dayanak DAMA-DMBOK2 bilgi alanları (veri yönetişimi, meta veri yönetimi, veri kalitesi) ve BCBS 239 ilkeleri; tasarım kararları K-028, K-030, K-031, K-032, K-041 ve K-043'tür.

## 9.0 Bölüm bağlamı
- **9.1 Veri kaynaklarını kataloglama:** veri alanı ve veri kaynağı tanımı; tablo ve kolon yapısının dosyayla içe aktarımı; iş açıklamalarının Excel/CSV ile dışa ve içe aktarımı; şema değişikliği geçmişi ve bildirimi. Diğer tüm alt süreçlerin nesnesi (tablo, kolon) burada oluşur.
- **9.2 Veri sahipliği ve roller:** veri sahibi, veri yöneticisi ve teknik sorumlu atamaları, devralma zinciri, Sahiplik Matrisi. 9.3, 9.6, 9.7 ve 9.8'deki onay ve bildirim alıcıları buradan belirlenir.
- **9.3 İş sözlüğü:** terim yaşam döngüsü (taslak, onay, sürüm, kullanım dışı), terimin kolon ve tablolara bağlanması.
- **9.4 Kritiklik ve gizlilik sınıfı tanımları:** kurumun düzenlediği kritiklik seviyeleri ve dört gizlilik sınıfının tanımları; terimin kritik veri öğesi (CDE) işareti ve gözden geçirme sıklığı buradan gelir.
- **9.5 Kayıt düzeyinde terim bağı ve kod tablosu eşleme:** bir tablonun belirli kayıtlarının (satırlarının) koşulla bir terime bağlanması.
- **9.6 Otomatik toplama:** kurum ağında çalışan toplayıcının meta veriyi, kalite sonuçlarını ve OpenLineage olaylarını göndermesi.
- **9.7 Soy kütüğü ve etki analizi:** tablo ve kolon arası veri akışı bağlantıları; bir değişikliğin aşağı akış etkisi.
- **9.8 Veri kalitesi:** kural tanımı, sonuç, skor kartı, hacim anomalisi; başarısızlıkta bulgu ve DÖF.
- **9.9 Göstergeler, sağlık kontrolleri ve raporlama:** Veri Yönetişimi Paneli, gösterge hedefleri ve günlük anlık görüntü, sağlık kontrolleri, İşlerim ve GRC takvimi.

**Rol ayrımı.** Sistem rolleri Yönetici, Tedarikçi Yöneticisi, Birim Kullanıcısı, Denetçi ve Görüntüleyici'dir; makine kimlikleri toplayıcı anahtarı ve MCP anahtarıdır. Veri sahibi, veri yöneticisi, teknik sorumlu, sistem sahibi, terim sahibi, kural sahibi ve iş sahibi **sistem rolü değildir**; kaydın serbest metin alanına yazılan kişi adıdır ve kişiye ek yetki vermez, yalnızca onay hakkı (9.3), bildirim ve İşlerim alıcılığı doğurur. Bu bölümde "yönetim yetkili kullanıcı", `manage` seviyesini taşıyan Tedarikçi Yöneticisi ve Yönetici'dir; ekrandaki iletilerde "veri yönetişimi yöneticisi" diye geçer. "Yazma yetkili kullanıcı" bunlara ek olarak Birim Kullanıcısı'dır (birim kapsamıyla sınırlı, bkz. Bölüm 01). Denetçi ve Görüntüleyici yalnızca okur. MCP anahtarı bu bölümdeki kayıtlara erişmez (kaynak tanımlarında makine erişimi açılmamıştır).

**Ortak ilke.** Platform kaynak sisteme bağlanmaz, sorgu çalıştırmaz, iş verisini (satırları) saklamaz. Yapı bilgisi kurumun kendi çalıştırdığı hazır sorgunun çıktısıyla veya kurum ağındaki toplayıcıyla gelir (K-028, K-030). Kişisel veri keşfi, kişisel veri kategorisi, saklama ve imha kuralları ve kişisel veri sınıf alt sınırları bu bölümün konusu değildir; bkz. Bölüm 10.

```mermaid
flowchart LR
  SRC["Kaynak sistem: hazır sorgu çıktısı"] --> K91["9.1 Kataloglama"]
  COL["Kurum ağındaki toplayıcı"] --> K96["9.6 Otomatik toplama"]
  K96 --> K91
  CMDB["Bölüm 08: CMDB öğesi, süreç, doküman"] --> K91
  K91 --> K92["9.2 Sahiplik"]
  K92 --> K93["9.3 İş sözlüğü"]
  K94["9.4 Kritiklik ve gizlilik tanımları"] --> K93
  K93 --> K95["9.5 Kayıt düzeyinde terim bağı"]
  K91 --> K97["9.7 Soy kütüğü ve etki"]
  K96 --> K97
  K93 --> K98["9.8 Veri kalitesi"]
  K96 --> K98
  K98 --> DNT["Bölüm 05 ve 06: kontrol sonucu, bulgu, DÖF"]
  K97 --> BCM["Bölüm 07 ve 04: BİA süreci, risk"]
  K91 --> KVY["Bölüm 10: kişisel veri, saklama"]
  K93 --> K99["9.9 Göstergeler ve sağlık kontrolü"]
  K98 --> K99
  K99 --> PLT["Bölüm 01: İşlerim, takvim, bildirim"]
```

## 9.1 Veri kaynaklarını kataloglama
**Amaç.** Kurumdaki veri kaynaklarının, şema, tablo (veri kümesi) ve kolonlarının tek katalogda, iş anlamı ve sınıfıyla birlikte tutulması; kaynakta olan yapı değişikliklerinin izlenmesi ve ilgililere bildirilmesi.

**Kapsam.** Dahil: veri alanı tanımı; veri kaynağı tanımı; yapı içe aktarımı (dosyayla); tablo ve kolon iş alanlarının elle, toplu veya Excel/CSV ile doldurulması; kaynak açıklamalarının benimsenmesi; şema değişikliği geçmişi ve bildirimi. Hariç: toplayıcıyla gönderim (9.6; aynı içe aktarım mantığını kullanır), sorumlu atamasının anlamı (9.2), terim bağı (9.3), kişisel veri keşfi ve saklama kuralı (bkz. Bölüm 10), CMDB öğesinin kendisi (bkz. Bölüm 08).

**Dayanak.** DAMA-DMBOK2 bl. 12 Meta veri yönetimi; BCBS 239 ilke 2 Veri mimarisi ve BT altyapısı; K-028 (katalog), K-030 (şema değişikliği bildirimi), K-043 (veri kümesi terimi).

**Tetikleyiciler.** Yeni bir sistemin devreye alınması; panelde "katalogda olmayan sistem" uyarısı (CMDB'deki üretim sistemi için kaynak yok); kaynakta şema değişikliği; kurumun dönemsel yeniden içe aktarımı (prosedürel); toplayıcı gönderimi (9.6).

**Girdiler / çıktılar.** Girdi: kaynağın hazır sorgu çıktısı (CSV, TSV, TXT, XLSX, JSON) veya iş açıklamaları dosyası. Çıktı: Veri Kaynakları, Veri Tabloları, Veri Kolonları, Katalog İçe Aktarımları ve Şema Değişiklikleri kayıtları; `catalog.changed` bildirimi; hacim ölçümü (9.8).

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Tedarikçi Yöneticisi | Veri alanı ve kaynak tanımlar; yapıyı ve iş açıklamalarını içe aktarır | Veri Alanları ve Veri Kaynakları yazma (`manage`); içe aktarım yalnızca kullanıcı oturumuyla |
| Birim Kullanıcısı | Kendi biriminin veri alanındaki tablo ve kolonların iş alanlarını doldurur | Veri Tabloları ve Veri Kolonları yazma, birim kapsamıyla; içe aktaramaz |
| Denetçi, Görüntüleyici | Kataloğu inceler; Excel/CSV'ye aktarır | Okuma |
| Sistem sahibi (kayıt görevi) | Kaynağın iş tarafındaki sahibi | Ek yetki yok |
| Veri yöneticisi, teknik sorumlu (kayıt görevi) | Şema değişikliği bildirimini alır, tanımları yazar | Ek yetki yok; bildirim alıcısı |

### Süreç akışı
```mermaid
flowchart TD
  A["Yönetim yetkili kullanıcı: veri alanını tanımlar"] --> B["Yönetim yetkili kullanıcı: veri kaynağını tanımlar"]
  B --> C["Kurum: kaynakta hazır sorguyu çalıştırır"]
  C --> D["Yönetim yetkili kullanıcı: dosyayı yükler, kapsamı seçer, Ön izle"]
  D --> E{"Biçim ve sayılar doğru mu?"}
  E -- Hayır --> C
  E -- Evet --> E2{"Toplu kaldırma uyarısı var mı?"}
  E2 -- "Var, döküm eksik" --> C
  E2 -- "Var, döküm tam" --> E3["Yönetim yetkili kullanıcı: kaldırmayı onaylar"]
  E2 -- Yok --> F["Yönetim yetkili kullanıcı: İçe aktar"]
  E3 --> F
  F --> G["Sistem: tablo ve kolonları ekler, günceller, kaldırıldı işaretler"]
  G --> H{"İlk yükleme mi?"}
  H -- Hayır --> I["Sistem: şema değişikliklerini yazar ve bildirir"]
  H -- Evet --> J["Yazma yetkili kullanıcı: iş adı, açıklama, sınıf, sorumlu alanlarını doldurur"]
  I --> J
  J --> K["Yazma yetkili kullanıcı: Veri Kataloğu süzgeçleriyle eksikleri izler"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Yönetim yetkili kullanıcı | Veri Alanları'nda alan açar: ad, üst veri alanı, sorumlu birim, veri sahibi, veri yöneticisi | VA- kodu üretir; ad tekildir; alan kendi altına bağlanamaz |
| 2 | Yönetim yetkili kullanıcı | "+ Veri kaynağı": ad, platform, ortam, veri alanı, CMDB öğesi (CI), tedarikçi, sunucu / örnek adı, sistem sahibi, veri yöneticisi, teknik sorumlu, şema değişikliği bildirimi | VK- kodu üretir; ad tekildir; konum alanında parola veya belirteç kalıbını reddeder |
| 3 | Kurum (kaynak tarafı) | Kaynak ekranındaki "Nasıl içe aktarılır" sekmesinden platforma uygun hazır sorguyu alır ve kendi aracıyla çalıştırır | Platform sorguyu yalnızca gösterir; çalıştırmaz |
| 4 | Yönetim yetkili kullanıcı | "İçe aktar" sihirbazında dosyayı, varsayılan şemayı ve kapsamı seçer; "Ön izle" | Biçimi içerikten tanır; eklenecek, değişecek ve kaldırılacak nesneleri hesaplar; hiçbir şey yazmaz. Toplu kaldırma eşiği aşılıyorsa (VY-İK-06a) "Toplu kaldırma uyarısı" ve onay kutusu gösterir (K-058) |
| 5 | Yönetim yetkili kullanıcı | "İçe aktar"; uyarı varsa önce "Dökümün tam olduğunu doğruladım; kaldırmayı onaylıyorum" kutusunu işaretler | Uyarı varken onay yoksa içe aktarmaz (409). Yapıyı uygular; içe aktarım kaydı ve değişiklik kayıtları yazar; kaynağın son içe aktarım zamanını günceller; denetim izine `IMPORT` yazar, onaylı kaldırmada eşik ve oranlarla birlikte `removal_confirmed` (K-058) |
| 6 | Sistem | — | İlk yükleme değilse değişiklikleri sorumlulara bildirir; izlenen tabloların satır sayısını hacim ölçümüne yazar (9.8) |
| 7 | Yazma yetkili kullanıcı | Tablo ekranında "Düzenle": iş adı, açıklama, veri alanı, sorumlular, gizlilik sınıfı, saklama ve imha kuralı, onaylı veri seti, durum; kolon için iş adı, açıklama, sınıf, kişisel veri, kritik veri öğesi | Birim kapsamını ve tablo kurallarını denetler |
| 8 | Yazma yetkili kullanıcı | "Kaynak açıklamalarını benimse" | Yalnızca iş açıklaması boş kolon ve tabloya kaynaktaki açıklamayı yazar; `ADOPT_DESCRIPTIONS` izi |
| 9 | Herkes (okuma) | Kaynak ekranında "Excel/CSV'ye aktar" | Kaynağın tablo ve kolonlarını iş alanlarıyla verir; isteğe bağlı şema veya yalnızca tanımsızlar süzgeci |
| 10 | Yönetim yetkili kullanıcı | Doldurulmuş dosyayı "İş açıklamalarını içe aktar" ile yükler | Her satırı ayrı günceller; boş hücre değeri değiştirmez; hatalı satırları listeler, diğerlerini işler |
| 11 | Yazma yetkili kullanıcı | Veri Kataloğu'nda süzgeç ve toplu işlem kullanır | Süzgeçler: Tümü, Eksik tanımlı, Kataloglanmamış, Sözlüğe bağlanmamış, Sahipsiz, Kişisel veri, Kritik veri, Onaylı veri seti, Değişen, Kaynakta kaldırılan |

### Durumlar ve geçişler
```mermaid
stateDiagram-v2
  state "Kullanımda" as active
  state "Kullanım dışı" as deprecated
  state "Kaynakta kaldırıldı" as removed
  [*] --> active : İçe aktarımda ilk görülme
  active --> deprecated : Kullanıcı düzenler
  deprecated --> active : Kullanıcı düzenler
  active --> removed : İçe aktarımda bulunamadı
  deprecated --> removed : İçe aktarımda bulunamadı
  removed --> active : İçe aktarımda yeniden görüldü
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Kullanımda | Kaynakta var ve kullanılıyor | İçe aktarım veya yazma yetkili kullanıcı | Varsayılan |
| Kullanım dışı | Kaynakta var, kurum kullanmıyor | Yazma yetkili kullanıcı | Birim kapsamı |
| Kaynakta kaldırıldı | Son içe aktarımda kapsam içinde bulunamadı | Yalnızca içe aktarım | Kullanıcı bu durumu seçemez; kayıt silinmez, kaldırılma zamanı yazılır |

Kolonun durumu (Kullanımda, Kaynakta kaldırıldı) yalnızca içe aktarımla değişir; kullanıcı düzenleyemez. Veri kaynağının durumu Kullanımda veya Kullanımdan kalktı'dır.

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| VY-İK-01 | Veri alanı ve veri kaynağı adı tekildir; veri alanı kendisinin veya alt alanının altına bağlanamaz. | Sistem engeller |
| VY-İK-02 | Kaynağın konum alanına parola, secret veya token ataması yazılamaz; yalnızca sunucu veya örnek adı yazılır. | Sistem engeller |
| VY-İK-03 | Yapı ve iş açıklaması içe aktarımı yalnızca yönetim yetkili kullanıcının oturumuyla yapılır; API anahtarı ve toplayıcı anahtarı bu uç noktaları kullanamaz. | Sistem engeller |
| VY-İK-04 | Dosya biçimi içerikten tanınır: hazır sorgu çıktısı, genel CSV/TSV/XLSX, ServiceNow sözlük çıktısı, Dynamics 365 varlık tanımları, SAP DDIC, Power BI kolon listesi ve platformun kendi JSON biçimi. Tablo ve kolon başlıkları bulunamazsa dosya reddedilir. | Sistem engeller |
| VY-İK-05 | Dosya UTF-8 olmalıdır (Windows Türkçe kod sayfası yedek olarak denenir); sıkıştırılmamış boyut 120 MB, tablo sayısı 50.000, kolon sayısı 300.000 ile sınırlıdır. | Sistem engeller |
| VY-İK-06 | Kapsam "Yalnızca dosyadaki tablolar" ise yalnızca dosyadaki tabloların eksik kolonları kaldırılır; "Dosyadaki şemaların tamamı" ise o şemalardaki eksik tablolar da; "Kaynağın tamamı" ise kaynaktaki tüm eksik tablolar "Kaynakta kaldırıldı" olur. | Sistem otomatik yapar |
| VY-İK-06a | Toplu kaldırma denetimi (elle içe aktarım ve toplayıcıda ortak, K-058): kapsam şema veya tam ise kaldırılacak tablo sayısı en az 2 ve kaynağın etkin tablolarına oranı eşiği aşıyorsa; her kapsamda gönderilen tabloların kaldırılacak kolon sayısı en az 3 ve bu tabloların etkin kolonlarına oranı eşiği aşıyorsa uyarı verilir. Elle içe aktarımda ön izleme uyarır, içe aktarım açık onay ister (`confirm_removal`); onay iz kaydına yazılır. Toplayıcı gönderimi reddeder (9.6). | Politika parametresi (`datagov.collector_max_removal_pct`, %30; 100 kapatır) |
| VY-İK-06b | Tablo ve kolon yalnızca yapı içe aktarımı veya toplayıcı gönderimiyle oluşur; genel kayıt uç noktasında oluşturma yoktur, arayüzde "+ Yeni" görünmez. Ekranda yalnızca iş alanları düzenlenir (K-058). | Sistem engeller |
| VY-İK-07 | Kaynakta tipi değişen kolonun önceki tipi saklanır ve "Tip değişti" kaydı yazılır; kaldırılan nesne yeniden görülürse "geri geldi" kaydı yazılır. | Sistem otomatik yapar |
| VY-İK-08 | İçe aktarım iş alanlarını (iş adı, açıklama, sınıf, sorumlular, terim bağları) hiçbir zaman ezmez; yalnızca teknik alanları (kaynaktaki açıklama, nesne türü, veri tipi, satır sayısı) günceller. | Sistem otomatik yapar |
| VY-İK-09 | Kaynakta hiç tablosu olmayan ilk yüklemede şema değişikliği kaydı ve bildirimi üretilmez. | Sistem otomatik yapar |
| VY-İK-10 | Ön izleme hiçbir kayıt yazmaz. | Sistem otomatik yapar |
| VY-İK-11 | Tablonun kaynağı değiştirilemez; "Kaynakta kaldırıldı" durumunu kullanıcı seçemez ve bu durumdan çıkaramaz: tablo kaynakta yeniden görülünce içe aktarım "Kullanımda" yapar (K-071). | Sistem engeller |
| VY-İK-12 | Şema değişikliği bildirimi kaynağın "Şema değişikliği bildirimi" alanına göre gönderilir: Tüm değişiklikler (varsayılan), Yalnızca önemli değişiklikler, Bildirim yok. Önemli sayılan: kişisel veri, kritik veri öğesi, terim bağı veya aşağı akış bağlantısı taşıyan kolonun kaldırılması veya tip değişikliği; böyle kolon taşıyan veya onaylı veri seti olan tablonun kaldırılması. | Yöneticinin tanımladığı veri (kaynak başına) |
| VY-İK-13 | Bildirim etkilenen her tablonun etkin veri sahibi ve veri yöneticisine, ayrıca kaynağın veri yöneticisi ve teknik sorumlusuna gider; kişi başına içe aktarım başına tek ileti, önemli değişiklikler önce, en çok 40 satır. | Sistem otomatik yapar |
| VY-İK-14 | İş açıklamaları dosyasında "Tablo" başlığı zorunludur; boş hücre mevcut değeri değiştirmez; terimler yalnızca kolon satırına, kod veya adla ve kullanım dışı olmayan terimle bağlanır; her satır kayıt kurallarından ve birim kapsamından geçer; hatalı satır diğerlerini durdurmaz (en çok 100 hata listelenir). | Sistem engeller (satır bazında) |
| VY-İK-15 | CSV dışa aktarımında hücreler formül enjeksiyonuna karşı korunur; XLSX dışa aktarımı açıklama sayfası içerir. | Sistem otomatik yapar |
| VY-İK-16 | "Kaynak açıklamalarını benimse" yalnızca iş açıklaması boş olan kolon ve tabloya yazar. | Sistem otomatik yapar |

### Kabuller
- `VY-KB-01` Platform kaynak sisteme bağlanmaz; yapı bilgisi kurumun çalıştırdığı sorgunun çıktısıyla veya toplayıcıyla gelir (K-028, K-030).
- `VY-KB-02` Katalogdaki tablo, görünüm, varlık, anlamsal model ve rapor "veri kümesi" diye anılır (K-043).
- `VY-KB-03` Kaynakta kaybolan nesne silinmez, "Kaynakta kaldırıldı" olarak işaretlenir; geçmiş ve bağlar korunur.
- `VY-KB-04` Teknik alanlar kaynağa, iş alanları kuruma aittir; içe aktarım iş alanına dokunmaz.

### Varsayımlar
- `VY-V-01` Kurum hazır sorguyu katalog okuma yetkisi tam olan hesapla çalıştırır. Geçersizse: eksik görünen tablolar "Kaynakta kaldırıldı" olur ve yanlış şema değişikliği bildirimi gider. K-058 ile toplu kaldırma denetimi (VY-İK-06a) elle içe aktarımda da çalışır: eşiği aşan dosya ön izlemede uyarı verir ve açık onay olmadan uygulanmaz. Eşiğin altında kalan küçük eksiklik (ör. 10 tablodan 2'si) uyarısız uygulanır; yeniden doğru dökümle içe aktarılınca tablolar "geri geldi" olur.
- `VY-V-02` Şema ve tablo adı kaynakta kalıcıdır; yeniden adlandırma seyrektir. Geçersizse: yeniden adlandırılan tablo "kaldırıldı" ve "eklendi" olarak görünür, iş alanları ve terim bağları yeni kayda taşınmaz.
- `VY-V-03` Bir kaynak tek bir fiziksel sistemi (veya örneği) temsil eder. Geçersizse: farklı sistemlerin aynı şema adları tek kaynakta çakışır.

### İstisnalar ve hata durumları
- "Dosya UTF-8 olmalı (Excel'de 'CSV UTF-8' olarak kaydedin)", "Dosya 120 MB sınırını aşıyor; kaynağı şemalara bölün", "Dosyada tablo bulunamadı": dosya düzeltilip yeniden yüklenir. "Konum alanına parola veya belirteç yazmayın; yalnızca sunucu veya örnek adı": kayıt reddedilir.
- "'Kaldırıldı' durumunu içe aktarım belirler; kullanılmayan tablo için 'Kullanım dışı' seçin" ve "Tablonun kaynağı değiştirilemez". "Yalnızca kendi biriminizin kayıtlarını değiştirebilirsiniz": Birim Kullanıcısı, veri alanının (veya kaynağın veri alanının) sorumlu birimi kendi birimi değilse; veri alanı yoksa hiçbir Birim Kullanıcısı yazamaz.
- Yanlış kapsamla yapılan içe aktarım geri alınamaz; doğru kapsamla yeniden içe aktarılınca tablolar "geri geldi" olur.
- "Bu yükleme kaynağın N etkin tablosundan M tanesi (%P) [ve gönderilen tabloların … kolonundan …] kaldırılmış gösteriyor; toplu kaldırma eşiği %L. Dosyanın kaynağın tam dökümü olduğunu … doğruladıysanız kaldırmayı onaylayarak yeniden içe aktarın." (409): onaysız içe aktarım; döküm tam yetkili hesapla yeniden alınır ya da onay kutusu işaretlenir (K-058).
- Genel uçtan tablo veya kolon oluşturma isteği karşılık bulmaz (yol yok); nesne içe aktarımla gelir (K-058).

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Veri Alanları (`tdr_data_domains`) | İş alanı hiyerarşisi; sorumluluk ve birim kapsamı kaynağı | ad, üst veri alanı, sorumlu birim, veri sahibi, veri yöneticisi, kullanımda | Değişebilir / VA- |
| Veri Kaynakları (`tdr_data_sources`) | Sistem, veritabanı, dosya kaynağı | platform, ortam, CMDB öğesi (CI), tedarikçi, sunucu / örnek adı, sistem sahibi, veri yöneticisi, teknik sorumlu, durum, son içe aktarım, şema değişikliği bildirimi, soy kütüğü ad alanı | Değişebilir / VK- |
| Veri Tabloları (`tdr_data_tables`) | Veri kümesi | şema, ad, nesne türü, kaynaktaki açıklama, iş adı, açıklama, veri alanı, sorumlular, gizlilik sınıfı, onaylı veri seti, durum, satır sayısı, saklama ve imha kuralı, ilk/son görülme | Değişebilir / kod yok; kaynak+şema+ad tekil |
| Veri Kolonları (`tdr_data_columns`) | Kolon | ad, sıra, veri tipi, uzunluk, birincil anahtar, referans, iş adı, açıklama, sınıf, kişisel veri, kritik veri öğesi, durum, önceki tip | Değişebilir / kod yok; tablo+ad tekil |
| Katalog İçe Aktarımları (`tdr_catalog_imports`) | Her içe aktarımın özeti | kaynak, tür (yapı / iş açıklamaları), biçim, dosya adı, kapsam, özet, toplayıcı | Değişmez |
| Şema Değişiklikleri (`tdr_catalog_changes`) | Nesne düzeyinde değişiklik geçmişi | içe aktarım, tablo, kolon, değişiklik, nesne, ayrıntı | Değişmez |

### Kontroller, izlenebilirlik ve raporlama
- Kaynak ve alan yazmaları `CREATE` / `UPDATE`, tablo ve kolon iş alanı yazmaları `UPDATE`, içe aktarımlar `IMPORT` (onaylı toplu kaldırmada `removal_confirmed`: eşik, tablo ve kolon oranları) ve `IMPORT_DESCRIPTIONS`, benimseme `ADOPT_DESCRIPTIONS` olarak denetim izine yazılır. İçe aktarım ve şema değişikliği kayıtları değiştirilemez; kaynak ekranında geçmiş olarak listelenir.
- Panelde "katalogda olmayan sistem" uyarısı ve "Katalogdaki sistemler (CMDB)" göstergesi kapsamı ölçer (9.9).

### Diğer süreçlerle bağ ve entegrasyon
- Kaynak bir CMDB öğesine ve süreç kataloğuna bağlanır (bkz. Bölüm 08); bu bağ etki analizinde BİA sürecine ulaşmayı sağlar (9.7). Kaynak bir tedarikçiye bağlanabilir (bkz. Bölüm 02).
- Tablonun saklama ve imha kuralı, kolonun kişisel veri işareti ve kişisel veri keşfi: bkz. Bölüm 10. İçe aktarım sonrası hacim ölçümü veri kalitesine (9.8), aşağı akış bilgisi bildirime (9.7) bağlanır.

### Açık noktalar ve öneriler
- `VY-AN-01` **[Risk]** Veri Tabloları ve Veri Kolonları genel kayıt uç noktasıyla yazma yetkili kullanıcı tarafından doğrudan oluşturulabilir; böyle bir kayıt içe aktarım ve şema değişikliği kaydı üretmez, kaynakta olmayan nesne katalogda görünebilir. Öneri: tablo ve kolon oluşturmayı yalnızca içe aktarıma açmak (uç noktalardan "create" kaldırmak). **Giderildi (2026-12-08):** Veri Tabloları ve Veri Kolonları genel uçta yalnızca listeleme, okuma ve güncelleme sunar; oluşturma yoktur, arayüzde "+ Yeni" görünmez. Tablo ve kolon yalnızca yapı içe aktarımı veya toplayıcı gönderimiyle oluşur; böylece her nesnenin içe aktarım ve şema değişikliği kaydı vardır (VY-İK-06b, K-058). Test: `tests/test_bolum09_veri_yonetisimi.py` (YalnizIceAktarim).
- `VY-AN-02` **[Risk]** Elle içe aktarımda "Kaynağın tamamı" kapsamı için toplu kaldırma eşiği yoktur (toplayıcıda vardır, 9.6); eksik yetkili bir hesapla alınmış dosya tabloların çoğunu "Kaynakta kaldırıldı" yapar. Öneri: aynı eşiği ön izlemede uyarı, içe aktarımda onay olarak uygulamak. **Giderildi (2026-12-08):** Elle içe aktarım toplayıcıyla aynı toplu kaldırma denetimini kullanır (VY-İK-06a): ön izleme "Toplu kaldırma uyarısı" ve onay kutusu gösterir; onaysız içe aktarım 409 ile reddedilir; açık onayla (`confirm_removal`) yapılan içe aktarım `IMPORT` izine eşik ve oranlarla `removal_confirmed` yazar. Eşik `datagov.collector_max_removal_pct` politikasıdır (K-058). Test: `tests/test_bolum09_veri_yonetisimi.py` (ElleIceAktarimEsigi).
- `VY-AN-03` **[Eksik]** Tablo veya kolon yeniden adlandırması tanınmaz (VY-V-02). Öneri: ön izlemede aynı kolon kümesine sahip kaldırılan/eklenen tablo çiftlerini "yeniden adlandırma olabilir" diye işaretleyip iş alanlarını taşıma seçeneği sunmak. **Giderildi (2026-12-09):** İçe aktarım, aynı kolon kümesiyle (en az iki kolon) kaldırılıp yeni adla eklenen tablo çiftini sonuçta ve yeni tablonun sayfasında "yeniden adlandırılmış olabilir" diye gösterir. **Önceki tablodan taşı** (`POST /data_tables/{id}/carry-over`) iş adı ve açıklamasını, sorumluları, sınıfı, kolon açıklamalarını, terim bağlarını, kayıt kümelerini ve kalite kurallarını yalnızca yeni kayıtta boş alanları doldurarak taşır ve `CARRY_OVER` iziyle kaydeder. Kolon düzeyindeki ad değişikliği ad dışında ayırt edici bilgi taşımadığı için önerilmez (K-071 md. 1).
- `VY-AN-04` **[Çelişki]** Kılavuz Excel dışa aktarımının "tablo veya kaynak ekranından" alındığını söyler; kodda düğme yalnızca kaynak ekranındadır. Öneri: kılavuzu düzeltmek. **Giderildi (2026-12-08):** Kılavuz düzeltildi: Excel dışa aktarımı kaynak ekranındaki "Excel/CSV'ye aktar" düğmesindedir (K-061 md. 20).
- `VY-AN-05` **[Eksik]** Kullanıcı "Kaynakta kaldırıldı" tabloyu "Kullanımda" durumuna geri alabilir (yalnızca kaldırıldı seçimi engellenir). Öneri: bu durumdan çıkışı da yalnızca içe aktarıma bırakmak. **Giderildi (2026-12-09):** "Kaynakta kaldırıldı" durumundan çıkış da yalnızca içe aktarımla olur: tablo kaynakta yeniden görülünce "Kullanımda" olur, elle durum değişikliği hata iletisiyle reddedilir (VY-İK-11, K-071 md. 2).
- `VY-AN-06` **[Eksik]** Kaynaklar için katalog tazeliği ölçülmez (son içe aktarımdan bu yana geçen süre için eşik ve sağlık kontrolü yok; toplayıcıda gecikme vardır). Öneri: `datagov.catalog_stale_days` politikasıyla elle içe aktarılan kaynakları da izlemek. **Giderildi (2026-12-09):** `datagov.catalog_stale_days` (varsayılan 90 gün) politikası eklendi. Zamanlanmış katalog toplayıcısı olmayan etkin kaynağın kataloğu bu süreden uzun süredir yenilenmediyse kaynak ekranı uyarır ve kaynak "Kataloğu eskimiş veri kaynakları" sağlık kontrolünde listelenir; toplayıcılı kaynağı gecikme uyarısı izler (K-071 md. 3).

## 9.2 Veri sahipliği ve roller
**Amaç.** Her veri kümesi için hesap veren (veri sahibi), tanımları yazan (veri yöneticisi) ve sistemi işleten (teknik sorumlu) kişinin belli olması; atama boşluklarının görünür olması.

**Kapsam.** Dahil: veri alanı, kaynak ve tablo düzeyindeki sorumlu alanları; devralma zinciri; Veri Kataloğu'ndan toplu atama; iş açıklamaları dosyasıyla atama; Sahiplik Matrisi ve rol açıklaması. Hariç: terim sahipliğinin onay sonucu (9.3), kural sahibi (9.8), akış işi sahibi (9.7), sistem rolü ve birim tanımı (bkz. Bölüm 01).

**Dayanak.** DAMA-DMBOK2 bl. 3 Veri yönetişimi; DAMA-DMBOK2 bl. 16 Veri yönetimi organizasyonu ve rol beklentileri; BCBS 239 ilke 1 Yönetişim; K-028, K-043.

**Tetikleyiciler.** Yeni kaynak veya tablo; panelde "sahipsiz tablo" uyarısı; "Sahibi olmayan veri tabloları" sağlık kontrolü; personel değişikliği (prosedürel).

**Girdiler / çıktılar.** Girdi: kişi adları (kullanıcı adı veya görünen ad). Çıktı: tablo başına etkin veri sahibi, veri yöneticisi ve teknik sorumlu; Sahiplik Matrisi; bildirim ve İşlerim alıcıları.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Tedarikçi Yöneticisi | Alan ve kaynak sorumlularını atar; toplu atama yapar | Veri Alanları, Veri Kaynakları ve tablolar üzerinde yazma |
| Birim Kullanıcısı | Kendi birimindeki tabloların sorumlularını atar | Tablo yazma, birim kapsamıyla |
| Denetçi, Görüntüleyici | Sahiplik Matrisi'ni inceler | Okuma |
| Veri sahibi (kayıt görevi) | Veri kümesinden hesap verir; terim onaylayıcısı olabilir (9.3) | Ek yetki yok |
| Veri yöneticisi (kayıt görevi) | Tanımları yazar ve günceller; kalite ve şema bildirimlerini alır | Ek yetki yok |
| Teknik sorumlu (kayıt görevi) | Sistemi işletir; toplayıcı ve şema bildirimlerini alır | Ek yetki yok |

### Süreç akışı
```mermaid
flowchart TD
  A["Yönetim yetkili kullanıcı: veri alanına veri sahibi ve veri yöneticisi yazar"] --> B["Yönetim yetkili kullanıcı: kaynağa sistem sahibi, veri yöneticisi, teknik sorumlu yazar"]
  B --> C{"Tabloya özel sorumlu gerekli mi?"}
  C -- Evet --> D["Yazma yetkili kullanıcı: tabloya tek tek veya toplu atar"]
  C -- Hayır --> E["Sistem: alan ve kaynaktan devralır"]
  D --> F["Sistem: etkin sorumluları hesaplar"]
  E --> F
  F --> G["Herkes: Sahiplik Matrisi'nde boşlukları görür"]
  G --> H{"Sahipsiz tablo var mı?"}
  H -- Evet --> D
  H -- Hayır --> I["Sistem: bildirim ve İşlerim alıcılarını etkin sorumludan belirler"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Yönetim yetkili kullanıcı | Veri alanına veri sahibi ve veri yöneticisi yazar | Alan değiştirilebilir kayıt; denetim izi |
| 2 | Yönetim yetkili kullanıcı | Kaynağa sistem sahibi, veri yöneticisi, teknik sorumlu yazar | Aynı |
| 3 | Yazma yetkili kullanıcı | Veri Kataloğu'nda tabloları seçer; "Sahip ata", "Veri yöneticisi ata", "Teknik sorumlu ata", "Sınıf", "Veri alanı" | Seçim başına en çok 1000 kayıt; her kayıt ayrı kayıt noktasında kurallardan ve birim kapsamından geçer; başarısızlar listelenir |
| 4 | Yönetim yetkili kullanıcı | İsterse sorumluları iş açıklamaları dosyasıyla yükler (9.1) | Satır bazında doğrulama |
| 5 | Sistem | — | Etkin sorumluyu hesaplar ve kaynağını (tablo, veri alanı, kaynak) gösterir. Tablo ekranı, katalog süzgeçleri, panodaki sayılar ve göstergeler, Sahiplik Matrisi, kalite kuralının varsayılan sahibi, KVKK listeleri ve sağlık kontrolü aynı tanımı kullanır (VY-İK-17, K-058) |
| 6 | Herkes (okuma) | Sahiplik Matrisi'nde kişi başına sorumlulukları, sahipsiz ve veri yöneticisi olmayan tablo sayılarını görür | Ekran salt okunurdur; atama buradan yapılmaz |

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| VY-İK-17 | Etkin veri sahibi ve veri yöneticisi sırasıyla tablodan, tablonun (yoksa kaynağın) veri alanından, en yakından başlayarak üst veri alanlarından (alan dahil en çok 10 düzey), en son kaynaktan devralınır; boş metin "atanmamış" sayılır. Teknik sorumlu yalnızca tablodan, yoksa kaynaktan gelir. Tanım tektir: ekranlar Python'da zinciri gezerek, listeler ve göstergeler aynı derinlikte özyinelemeli sorguyla (`WITH RECURSIVE`) hesaplar; iki yol aynı sonucu verir (K-058). | Sistem otomatik yapar |
| VY-İK-18 | Sorumlu alanları serbest metindir; kişi eşleşmesi kullanıcı adı veya görünen adla yapılır. | Sistem otomatik yapar (eşleşmeyen ad sessizce kimseye ulaşmaz) |
| VY-İK-19 | Toplu güncelleme tablolarda veri sahibi, veri yöneticisi, teknik sorumlu, sınıf, veri alanı, onaylı veri seti ve durumu; kolonlarda sınıf, kişisel veri ve kritik veri öğesi alanlarını kapsar; en çok 1000 kayıt. | Sistem engeller (sınır ve kapsam) |
| VY-İK-20 | Birim Kullanıcısı yalnızca veri alanının (yoksa kaynağın veri alanının) sorumlu birimi veya üst alanlarının sorumlu birimi kendi birimi olan tabloya atama yapar. | Sistem engeller |
| VY-İK-21 | Veri alanı ve kaynağı yalnızca yönetim yetkili kullanıcı değiştirir; dolayısıyla devralınan sorumluyu Birim Kullanıcısı değiştiremez. | Sistem engeller |
| VY-İK-22 | Sahiplik Matrisi'ndeki rol açıklaması (veri sahibi hesap verir, veri yöneticisi uygular, teknik sorumlu işletir) bilgilendirme amaçlıdır; görevlerin yerine getirilmesini sistem denetlemez. | Prosedürel |
| VY-İK-23 | "Sahibi olmayan veri tabloları" sağlık kontrolü etkin sahibi (VY-İK-17) olmayan ve kaldırılmamış tabloları listeler (önem: orta). "Sahipsiz" süzgeci, panodaki sahipsiz tablo listesi, Sahiplik Matrisi sayısı ve "Sahibi belli veri kümeleri" göstergesi aynı kümeyi sayar (K-058). | Sistem uyarır / işaretler |

### Kabuller
- `VY-KB-05` Veri sahibi, veri yöneticisi ve teknik sorumlu sistem rolü değil, kayıt düzeyinde görevdir; erişim yetkisi sistem rolünden gelir (K-028, K-043).
- `VY-KB-06` Sorumluluk alt düzeyde boşsa üst düzeyden devralınır; böylece her tabloya tek tek atama gerekmez (K-043, devralma sırası).

### Varsayımlar
- `VY-V-04` Sorumlu alanları platform kullanıcısının kullanıcı adını tutar; değer kaydedilirken kullanıcıya çevrilir, eşleşmeyen ad reddedilir (K-050). Geçersizse (ör. `people.require_user` kapatılmış, eski kayıt): onay hakkı (9.3), İşlerim kalemleri ve bildirimler o kişiye ulaşmaz; değer sağlık kontrolünde "kullanıcıya bağlı olmayan değer" olarak görünür.
- `VY-V-05` Veri alanı hiyerarşisi kurumun organizasyonuyla uyumludur ve 10 düzeyden derin değildir. Geçersizse: devralınan sahip yanlış kişi olur ve Birim Kullanıcısı kapsamı yanlış birime açılır; 10 düzeyden yukarıdaki alanın sahibi devralınmaz (tablo "sahipsiz" sayılır, bütün ekranlarda aynı şekilde).

### İstisnalar ve hata durumları
- Toplu işlemde kapsam dışı veya kurala takılan kayıtlar atlanır ve gerekçesiyle listelenir; diğerleri kaydedilir. Görünen adı değişen kullanıcı, eski adla yazılmış kayıtlarda sorumlu sayılmaz; kayıtların elle güncellenmesi gerekir.

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Veri Alanları (`tdr_data_domains`) | Devralma ve birim kapsamı kaynağı | veri sahibi, veri yöneticisi, sorumlu birim, üst veri alanı | Değişebilir / VA- |
| Veri Kaynakları (`tdr_data_sources`) | Son devralma düzeyi | sistem sahibi, veri yöneticisi, teknik sorumlu | Değişebilir / VK- |
| Veri Tabloları (`tdr_data_tables`) | Tabloya özel atama | veri sahibi, veri yöneticisi, teknik sorumlu | Değişebilir |

### Kontroller, izlenebilirlik ve raporlama
- Her atama `UPDATE` olarak denetim izine yazılır; toplu işlem tek iz kaydında seçilen kayıtları taşır. Panelde sahipsiz tablo sayısı, "Sahibi belli veri kümeleri" göstergesi (hedef %95) ve "Veri yöneticisi atanmış" göstergesi (yalnızca anlık, saklanmaz) yer alır (9.9).
- Sağlık kontrolü: "Sahibi olmayan veri tabloları" (orta), "Sahibi veya veri yöneticisi eksik kritik veri öğeleri" (orta, 9.4).

### Diğer süreçlerle bağ ve entegrasyon
- Etkin sorumlular şema değişikliği (9.1), toplayıcı (9.6), etki analizi (9.7) ve kalite (9.8) bildirimlerinin alıcısıdır; varsayılan kural sahibi etkin veri yöneticisidir. Veri alanının sorumlu birimi Birim Kullanıcısı kapsamını belirler (bkz. Bölüm 01).

### Açık noktalar ve öneriler
- `VY-AN-07` **[Risk]** Sorumlu alanları kullanıcı kaydına bağlı değildir (VY-V-04); yazım hatası onayı ve bildirimi sessizce düşürür, ayrılan personel sorumlu olarak kalır. Öneri: alanı kullanıcı seçimiyle doldurmak veya kaydederken eşleşmeyen adı uyarmak; pasif kullanıcıyı sağlık kontrolüne almak. **Giderildi (2026-12-07):** Sahip, veri yöneticisi ve teknik sorumlu alanları kaydedilirken kullanıcıya çevrilir; eşleşmeyen veya belirsiz ad reddedilir, öneri listesi yalnızca etkin kullanıcıları gösterir (K-050). Sağlık kontrolüne iki madde eklendi: kullanıcıya bağlı olmayan değer ile devre dışı veya erişimi bitmiş kullanıcıya atanmış açık kayıt. Ayrılan personel sorumlu olarak sessizce kalmaz.
- `VY-AN-08` **[Çelişki]** Kılavuz Sahiplik Matrisi'nden "toplu atama yapılır" der; kodda matris salt okunurdur, toplu atama Veri Kataloğu'nun toplu işlem çubuğundadır. Öneri: kılavuzu düzeltmek veya matrise atama eklemek. **Giderildi (2026-12-08):** Kılavuz düzeltildi: Sahiplik Matrisi salt okunurdur; toplu atama Veri Kataloğu'nun toplu işlem çubuğundadır (K-061 md. 20).
- `VY-AN-09` **[Risk]** Etkin sorumlu iki farklı yolla hesaplanır: tablo ekranı ve sağlık kontrolleri dışındaki ayrıntı ekranları 10 düzeye kadar üst veri alanı gezer; liste, süzgeç, gösterge ve sağlık kontrolü sorguları yalnızca alan ve bir üst alanı okur. Üç ve daha derin hiyerarşide ekran "sahibi var" derken gösterge ve sağlık kontrolü "sahipsiz" sayar. Öneri: iki hesabı tek tanıma indirmek. **Giderildi (2026-12-08):** Etkin sahip ve veri yöneticisi tek tanımdır: liste, süzgeç, pano sayıları, göstergeler, Sahiplik Matrisi, kalite kuralının varsayılan sahibi, KVKK listeleri ve sağlık kontrolü ekranla aynı derinlikte (10 düzey) özyinelemeli sorgu kullanır; boş metin atanmamış sayılır (VY-İK-17, K-058). Üç düzeyli hiyerarşide ekran, süzgeç, gösterge ve sağlık kontrolü aynı sonucu verir. Test: `tests/test_bolum09_veri_yonetisimi.py` (EtkinSorumlu).
- `VY-AN-10` **[Eksik]** Sahipliğin dönemsel teyidi (yeniden onay) yoktur. Öneri: veri sahibinden yıllık sahiplik teyidi isteyen bir görev ve takvim olayı eklemek (DAMA-DMBOK2 bl. 3). **Giderildi (2026-12-09):** Veri alanına son sahiplik teyidi (`ownership_confirmed_at`, `ownership_confirmed_by`) eklendi; yalnızca alanın sahibi oturumla **Sahipliği teyit et** der (`POST /data_domains/{id}/confirm-ownership`, `CONFIRM_OWNERSHIP` izi). Sıklık `datagov.ownership_attest_months` (varsayılan 12 ay); tarihe 30 gün kala İşlerim'e ve GRC Takvimi'ne düşer, geçince "Sahiplik teyidi gecikmiş veri alanları" sağlık kontrolünde görünür (K-071 md. 4).
- `VY-AN-11` **[Eksik]** Rol açıklamasındaki görevler (erişim kararı, kalite eşiği belirleme) sistemde bir onay veya görev olarak karşılık bulmaz. Öneri: hangi görevin hangi ekranda karşılandığını rol açıklamasına bağlamak; karşılığı olmayanları prosedür dokümanına taşımak. **Giderildi (2026-12-09):** Sahiplik Matrisi'ndeki rol açıklaması her görevi karşılandığı ekrana (bağlantıyla) bağlar; ekranı olmayan görevler (kalite eşiğine karar, sistemi işletme) "Prosedür" notuyla kurum prosedürüne bırakılır. Görev listesi sunucudan gelir (`GET /datagov/stewardship` → `roles`) ve kılavuz aynı ayrımı anlatır (K-071 md. 5).

## 9.3 İş sözlüğü
**Amaç.** Kurumun iş terimlerinin tek, onaylı ve sürümlü tanımını tutmak; terimi veriyi taşıyan kolon ve tablolara bağlayarak verinin anlamını kataloğa taşımak.

**Kapsam.** Dahil: terim oluşturma ve düzenleme, onaya gönderme, onay ve iade, geri çekme, onaylı terimde değişiklik önerisi, kullanım dışı bırakma ve yerine geçen terim, sürüm geçmişi, kolon ve tablo bağları, ilişkili terimler, gözden geçirme tarihi. Hariç: kritiklik seviyesinin tanımı (9.4), kayıt düzeyinde bağ (9.5), terimden kalite kuralı üretimi (9.8), kişisel veri kategorisi (bkz. Bölüm 10).

**Dayanak.** DAMA-DMBOK2 bl. 12 Meta veri yönetimi (iş meta verisi); DAMA-DMBOK2 bl. 3 Veri yönetişimi; BCBS 239 ilke 1 Yönetişim, ilke 9 Açıklık ve kullanışlılık; K-028, K-041.

**Tetikleyiciler.** Yeni terim ihtiyacı; tanım değişikliği; gözden geçirme tarihinin yaklaşması (İşlerim, takvim); "Sözlüğe bağlanmamış" kolon süzgeci; 14 günden uzun onay bekleyen terim sağlık kontrolü.

**Girdiler / çıktılar.** Girdi: ad, kısaltma, eş anlamlılar, tanım, veri alanı, üst terim, örnek, biçim / standart, hesaplama kuralı, dayanak, sınıf, kişisel veri, kritiklik seviyesi, kişisel veri kategorisi, terim sahibi, veri yöneticisi. Çıktı: onaylı terim, sürüm kaydı, kolon ve tablo bağları, bildirimler.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yazma yetkili kullanıcı (Birim Kullanıcısı dahil) | Terim taslağı yazar, onaya gönderir, değişiklik önerir, kolon ve tablo bağlar | İş Sözlüğü yazma; Birim Kullanıcısı yalnızca kendi biriminin veri alanındaki terimde |
| Yönetici, Tedarikçi Yöneticisi | Her terimi onaylayabilir (öneren değilse), iade eder, kullanım dışı bırakır, sorumluları değiştirir | `manage` |
| Denetçi, Görüntüleyici | Sözlüğü ve sürüm geçmişini okur | Okuma |
| Terim sahibi (kayıt görevi) | Terimi onaylar veya iade eder, kullanım dışı bırakır | Ek yetki yok; onay hakkı kişi eşleşmesinden gelir |
| Veri alanı sahibi (kayıt görevi) | Terimin sahibi boşsa onaylayıcıdır | Aynı |
| Veri yöneticisi (kayıt görevi) | Tanımı yazar; onaylı terimde sorumluları ve gözden geçirme tarihini günceller | Onaylayamaz |

### Süreç akışı
```mermaid
flowchart TD
  A["Yazma yetkili kullanıcı: + Terim ile taslak yazar"] --> B["Yazma yetkili kullanıcı: Onaya gönder"]
  B --> C["Sistem: onaylayıcılara bildirim gönderir"]
  C --> D{"Onaylayıcı: tanım uygun mu?"}
  D -- Hayır --> E["Onaylayıcı: İade et, gerekçe yazar"]
  E --> A
  D -- Evet --> F["Onaylayıcı: Onayla"]
  F --> G["Sistem: sürüm kaydı yazar, boşsa gözden geçirme tarihini yazar"]
  G --> H["Yazma yetkili kullanıcı: kolon, tablo ve kayıt kümesi bağlar"]
  H --> I{"Tanım değişmeli mi?"}
  I -- Evet --> J["Yazma yetkili kullanıcı: Değişiklik öner"]
  J --> D
  I -- Terim gereksiz --> K["Terim sahibi veya yönetim yetkili kullanıcı: Kullanım dışı bırak"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Yazma yetkili kullanıcı | "+ Terim" ile taslak oluşturur, "Düzenle" ile günceller | TRM- kodu; durum Taslak; aynı veri alanında aynı adlı (büyük/küçük harf ve Türkçe karakter katlamalı) etkin terim varsa reddeder; üst terim döngüsünü engeller |
| 2 | Yazma yetkili kullanıcı | "Onaya gönder" | Durum Onayda; gönderen kaydedilir; onaylayıcılara (gönderen hariç) `glossary.review` bildirimi |
| 3 | Gönderen veya yönetim yetkili kullanıcı | Gerekirse "Onaydan geri çek" | Durum Taslak |
| 4a | Onaylayıcı | "Onayla" (isteğe bağlı not) | Gönderen onaylayamaz; durum Onaylı, sürüm +1; sürüm kaydı (not yoksa "İlk onay"); gözden geçirme tarihi boşsa seviyenin sıklığından hesaplanıp yazılır |
| 4b | Onaylayıcı | "İade et" (en az 5 karakter gerekçe) | Durum Taslak; iade notu kaydedilir; gönderene bildirim |
| 5 | Yazma yetkili kullanıcı | Onaylı terimde "Değişiklik öner" (gerekçe en az 5 karakter) | Yalnızca tanım niteliğindeki alanlar önerilebilir; öneri terime bekleyen değişiklik olarak yazılır; terim Onaylı kalır; onaylayıcılara bildirim |
| 6 | Onaylayıcı | "Değişikliği onayla" veya "İade et" | Onayda öneri yeniden doğrulanır, uygulanır, sürüm +1 ve sürüm kaydı yazılır; iadede öneri silinir, önerene bildirim |
| 7 | Terim sahibi, veri yöneticisi veya yönetim yetkili kullanıcı | Onaylı terimde "Sorumlular": terim sahibi, veri yöneticisi, gözden geçirme tarihi | Sürüm üretmeden kaydedilir; denetim izi |
| 8 | Yazma yetkili kullanıcı | "Kullanıldığı yerler" sekmesinde "+ Kolon bağla", "+ Tablo bağla", "+ Kayıt kümesi bağla"; "İlişkili terimler" | Her hedefte birim kapsamı denetlenir; `LINK` izi |
| 9 | Terim sahibi veya yönetim yetkili kullanıcı | "Kullanım dışı bırak" (gerekçe, isteğe bağlı yerine geçen terim) | Durum Kullanım dışı; bekleyen öneri silinir; yerine geçen terim onaylı başka terim olmalı |

### Durumlar ve geçişler
```mermaid
stateDiagram-v2
  state "Taslak" as draft
  state "Onayda" as in_review
  state "Onaylı" as approved
  state "Kullanım dışı" as retired
  [*] --> draft : + Terim
  draft --> in_review : Onaya gönder
  in_review --> draft : İade et veya Onaydan geri çek
  in_review --> approved : Onayla
  approved --> approved : Değişikliği onayla, yeni sürüm
  approved --> retired : Kullanım dışı bırak
  draft --> retired : Kullanım dışı bırak
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Taslak | Düzenlenebilir tanım | Yazma yetkili kullanıcı (oluşturur, geri çekilince veya iade edilince döner) | Birim kapsamı |
| Onayda | Onay bekliyor; düzenlenemez | Yazma yetkili kullanıcı gönderir | Yalnızca taslaktan |
| Onaylı | Geçerli tanım; tanım alanları kilitli | Onaylayıcı | Gönderen dışında terim sahibi; terim sahibi yoksa veri alanı (veya üst alan) sahibi; ya da yönetim yetkili kullanıcı |
| Kullanım dışı | Yeni bağa kapalı tarihsel tanım | Onaylayıcı tanımındaki kişi veya yönetim yetkili kullanıcı | Onaylı veya taslaktan; gerekçe zorunlu; geri dönüş yolu yok |

"Değişiklik önerisi" ayrı bir durum değildir; onaylı terimde bekleyen öneri olarak görünür (sözlükte "Değişiklik önerisi" süzgeci).

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| VY-İK-24 | Durum, sürüm, gönderen, onaylayan ve bekleyen öneri alanları yalnızca iş akışı işlemleriyle değişir; kayıt formundan yazılamaz. | Sistem engeller |
| VY-İK-25 | Onaylayan, gönderen veya önerenle aynı kişi olamaz (dört göz). | Sistem engeller |
| VY-İK-26 | Onaylayıcı: terim sahibi; terim sahibi boşsa veri alanının, o da boşsa üst veri alanlarının sahibi; her durumda yönetim yetkili kullanıcı. Veri yöneticisi onaylayamaz. API anahtarıyla onay verilemez. | Sistem engeller |
| VY-İK-27 | Onaydaki terim hiçbir alanda düzenlenemez. | Sistem engeller |
| VY-İK-28 | Onaylı veya kullanım dışı terimin tanım niteliğindeki alanları (ad, kısaltma, eş anlamlılar, tanım, veri alanı, üst terim, örnek, biçim, hesaplama, dayanak, sınıf, kişisel veri, kritik veri öğesi, kritiklik seviyesi, kişisel veri kategorisi) doğrudan değiştirilemez; yalnızca öneri ve onayla değişir. | Sistem engeller |
| VY-İK-29 | Onaylı terimde terim sahibi, veri yöneticisi ve gözden geçirme tarihini yalnızca terimin sahibi, veri yöneticisi veya yönetim yetkili kullanıcı değiştirir. | Sistem engeller |
| VY-İK-30 | Bir terimde aynı anda tek bekleyen öneri olabilir; öneri mevcut değerle aynıysa reddedilir. | Sistem engeller |
| VY-İK-31 | Aynı veri alanında, kullanım dışı olmayan terimler arasında ad tekildir (Türkçe karakter ve büyük/küçük harf katlamalı). | Sistem engeller |
| VY-İK-32 | İade, kullanım dışı bırakma ve öneri gerekçesi en az 5 karakterdir. | Sistem engeller |
| VY-İK-33 | Her onay (ilk onay ve değişiklik onayı) terimin tüm tanım alanlarını, sahibini, veri yöneticisini ve gözden geçirme tarihini içeren değiştirilemez bir sürüm kaydı üretir. | Sistem otomatik yapar |
| VY-İK-34 | Onayda gözden geçirme tarihi boşsa onay gününe terimin kritiklik seviyesindeki gözden geçirme sıklığı (ay) eklenerek yazılır (ayın günü en çok 28); dolu tarih değiştirilmez. | Yöneticinin tanımladığı veri (9.4) |
| VY-İK-35 | Kullanım dışı terim yeni kolona, tabloya veya kayıt kümesine bağlanamaz; yerine geçen terim onaylı başka bir terim olmalıdır. Mevcut bağlar korunur. | Sistem engeller |
| VY-İK-36 | Kolon ve tablo bağı terimin tanımını değiştirmez ve onay gerektirmez; hedef kaydın birim kapsamı denetlenir. | Sistem engeller (kapsam) |
| VY-İK-37 | Kolonun ekrandaki anlamı sırasıyla kolonun iş açıklaması, bağlı onaylı terimin tanımı, kaynaktaki açıklamadır. | Sistem otomatik yapar |
| VY-İK-38 | Onay bekleyen terim 14 günü aşarsa sağlık kontrolüne düşer (önem: düşük). | Sistem uyarır / işaretler |

### Kabuller
- `VY-KB-07` Terim tanımı dört gözle onaylanır; öneren onaylayamaz (K-028; rol–yetki matrisindeki görev ayrılığı satırı).
- `VY-KB-08` Onaylı terim yerinde değişmez; değişiklik öneri olarak bekler, onayla yeni sürüm olur. Önceki sürümler değiştirilemez kayıttır.
- `VY-KB-09` Terim silinmez; kullanım dışı bırakılır ve gerekirse yerine geçen terim gösterilir.

### Varsayımlar
- `VY-V-06` Her veri alanında veya terimde onaylayabilecek bir sahip tanımlıdır. Geçersizse: onay yalnızca yönetim yetkili kullanıcıda kalır ve terimler onayda birikir.
- `VY-V-07` Terim sahibi iş tarafında tanımı onaylayacak yetkinlikte kişidir. Geçersizse: dört göz biçimsel kalır, tanım kalitesi güvence altına alınmaz.

### İstisnalar ve hata durumları
- "Onaylı terim doğrudan değiştirilemez; 'Değişiklik öner' ile önerin, onaylanınca yeni sürüm olur". "Onaydaki terim düzenlenemez; önce onaydan geri çekin".
- "Bu terimi onaylayamazsınız: onaylayan, öneren dışında terimin (veya veri alanının) sahibi ya da veri yönetişimi yöneticisi olmalı". "Bu terim için onay bekleyen bir değişiklik var; önce o sonuçlanmalı"; "Önerilen değerler mevcut tanımla aynı".
- "Bu veri alanında aynı adlı terim var: TRM-…"; "Terim kendisinin üst terimi olamaz". "Talebi yalnızca gönderen veya veri yönetişimi yöneticisi geri çekebilir"; "Bu talebi yalnızca onaylayabilecek kişi iade edebilir".
- "Kullanım dışı terim yeni kolona bağlanamaz"; "Yerine geçen terim onaylı başka bir terim olmalı". Değişiklik onayı anında öneri yeniden doğrulanır; arada başka terim aynı adı almışsa onay reddedilir ve öneri bekler.

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| İş Sözlüğü (`tdr_glossary_terms`) | Terim | ad, kısaltma, eş anlamlılar, tanım, veri alanı, üst terim, terim sahibi, veri yöneticisi, kritiklik seviyesi, kritik veri öğesi, sınıf, kişisel veri, gözden geçirme tarihi, durum, sürüm, onaya gönderen, onaylayan, önerilen değişiklik, son iade notu, yerine geçen terim | Değişebilir (iş akışıyla) / TRM- |
| Terim Sürümleri (`tdr_glossary_term_versions`) | Her onaylı sürümün içeriği | terim, sürüm, sürüm içeriği, değişiklik notu, öneren, onaylayan | Değişmez; terim+sürüm tekil |
| Terim–kolon, terim–tablo bağları (`tdr_term_columns`, `tdr_term_tables`) | Terimin taşındığı yer | terim, kolon veya tablo, oluşturan | İç tablo; yalnızca bağ işlemleriyle |
| İlişkili terimler (`tdr_term_relations`) | Terimler arası ilişki | terim, ilişkili terim | İç tablo |

### Kontroller, izlenebilirlik ve raporlama
- Denetim izi: `SUBMIT`, `WITHDRAW`, `APPROVE`, `APPROVE_CHANGE`, `REJECT`, `PROPOSE`, `RETIRE`, `LINK`, `CREATE`, `UPDATE`. Görev ayrılığı: öneren ile onaylayan ayrıdır; sürüm kaydı değiştirilemez.
- İşlerim: onayınızı bekleyen terimler, iade edilen terimleriniz, sahibi olduğunuz ve gözden geçirme tarihi 30 gün içinde olan onaylı terimler. GRC takvimi: gözden geçirme tarihi olan onaylı terimler.
- Bildirim: `glossary.review` (onaylayıcılara), iade bildirimi (gönderene). Sözlük ekranı süzgeçleri: Kullanımdaki, Onaylı, Onayda, Değişiklik önerisi, Taslak, Kullanım dışı; kritiklik şeridi; A–Z dizini.

### Diğer süreçlerle bağ ve entegrasyon
- Terimin kritiklik seviyesi 9.4'ten gelir; kayıt kümesi bağı 9.5'te; terimden kalite kuralı ve kritik terim kalite kapsamı 9.8'de. Terimin kişisel veri kategorisi ve kişisel veri işareti: bkz. Bölüm 10.
- Etki analizi etkilenen tabloların terimlerini listeler (9.7).

### Açık noktalar ve öneriler
- `VY-AN-12` **[Çelişki]** Kılavuz "terimin veya veri alanının sahibi ya da veri yöneticisi Onayla/İade et" der; kodda veri yöneticisi onaylayamaz, veri alanı sahibi yalnızca terimin sahibi boşsa onaylar. Rol–yetki matrisindeki görev ayrılığı metni de aynı belirsizliği taşır. Öneri: kılavuz ve matris metnini koda göre düzeltmek. **Giderildi (2026-12-08):** Kod doğru. Kılavuz ve Rol ve Yetki Matrisi'ndeki görev ayrılığı satırı onaylayıcıyı koddaki gibi anlatır: terimin sahibi; sahibi yoksa veri alanının veya üst veri alanının sahibi; ya da yönetim düzeyi. Veri yöneticisi ancak bunlardan biriyse onaylar (VY-İK-26, K-061 md. 13).
- `VY-AN-13` **[Risk]** Onay hakkı sistem rolüne bakmaz: terim sahibi olarak yazılmış bir Denetçi veya Görüntüleyici terimi onaylayabilir ve kullanım dışı bırakabilir. Öneri: onaylayıcıda en az yazma yetkisi aramak veya bunu bilinçli kabul olarak karar kaydına yazmak. **Giderildi (2026-12-07):** Terim onayı, iadesi ve kullanım dışı bırakma en az Yazma seviyesi ister. Sahip olarak yazılmış Denetçi veya Görüntüleyici onaylayamaz; makine anahtarları da onaylayamaz (K-047).
- `VY-AN-14` **[Risk]** Onaylı terimin veri yöneticisi, sürüm ve onay gerektirmeden terim sahibini değiştirebilir; kendini sahip yaparak sonraki önerilerin onaylayıcısı olur. Öneri: sahip değişikliğini önerilebilir alana almak veya yalnızca yönetim yetkili kullanıcıya bırakmak. **Giderildi (2026-12-07):** Onaylı terimin sahibini yalnızca mevcut sahip devreder veya veri yönetişimi yöneticisi (yönetim seviyesi) atar. Veri yöneticisinin sahibi değiştirmesi reddedilir (K-047).
- `VY-AN-15` **[Eksik]** Sahip, veri yöneticisi ve gözden geçirme tarihi değişikliği sürüm kaydı üretmez (yalnızca denetim izinde görünür); sürüm içeriği bu alanları onay anındaki haliyle tutar. Öneri: sorumluluk değişikliğini de sürüm geçmişine işlemek. **Giderildi (2026-12-09):** Onaylı terimde sahip, veri yöneticisi veya gözden geçirme tarihi değişince sürüm numarası artar ve "Sorumluluk değişikliği: … → …" notlu yeni sürüm yazılır; sürüm içeriği değişiklik sonrası hâlidir (K-071 md. 6).
- `VY-AN-16` **[Eksik]** Gözden geçirme tarihi geldiğinde "gözden geçirildi, değişiklik yok" diye kayıt düşmenin bir yolu yoktur; tarih elle ileri alınır ve sürüm oluşmaz. Öneri: "Gözden geçirildi" işlemiyle tarih yenilemesini ve izini eklemek. **Giderildi (2026-12-09):** Terim sayfasına **Gözden geçirildi** eklendi (`POST /glossary_terms/{id}/reviewed`): not zorunludur, sonraki tarih seviyenin sıklığından veya girilen gelecek tarihten gelir; kayıt sürüm geçmişine ve `REVIEWED` iziyle denetim izine yazılır. Terimin sahibi, veri yöneticisi veya veri yönetişimi yöneticisi yapar; bekleyen öneri varken yapılamaz (K-071 md. 7).
- `VY-AN-17` **[Eksik]** Terim kullanım dışı bırakıldığında bağlı kolon, kayıt kümesi ve kalite kuralları işaretlenmez; yerine geçen terime taşıma yardımı yoktur. Öneri: kullanım dışı terime bağlı etkin nesneleri sağlık kontrolüne almak ve toplu taşıma sunmak. **Giderildi (2026-12-09):** Kullanım dışı terimin etkin kolon, tablo, kayıt kümesi ve kalite kuralı bağları terim sayfasında sayılır ve "Kullanım dışı terime bağlı etkin kolon, tablo, kayıt kümesi veya kalite kuralı" sağlık kontrolüne düşer. **Bağları taşı** (`POST /glossary_terms/{id}/move-links`) seçilen bağları yerine geçen onaylı terime toplu taşır ve `MOVE_LINKS` iziyle kaydeder (K-071 md. 8).

## 9.4 Kritiklik ve gizlilik sınıfı tanımları
**Amaç.** Terimin ne kadar kritik olduğunu ve verinin hangi gizlilik sınıfında işleneceğini kurumun kendi düzenlediği tanımlara bağlamak; kritik veri öğelerinde (CDE) kalite kuralı ve gözden geçirme sıklığı beklentisini ölçülebilir kılmak.

**Kapsam.** Dahil: kritiklik seviyelerinin tanımı, sırası, CDE ve kalite zorunluluğu işaretleri, gözden geçirme sıklığı, dayanak doküman, kullanım durumu; ilk kurulumdaki varsayılan seviyeler; dört gizlilik sınıfının tanımı, örnekleri, işleme kuralları ve dayanak dokümanı; terimin seviyeden CDE işareti alması. Hariç: kişisel veri için en düşük sınıf politikaları ve "Gizli sınıfın altında kalan kişisel veri" kontrolü (bkz. Bölüm 10); dokümanın kendisi (bkz. Bölüm 08).

**Dayanak.** BCBS 239 ilke 3 Doğruluk ve bütünlük, ilke 6 Uyarlanabilirlik; DAMA-DMBOK2 bl. 13 Veri kalitesi (kritik veri belirleme), bl. 7 Veri güvenliği (sınıflandırma); K-041.

**Tetikleyiciler.** İlk kurulum (tablo boşsa varsayılan seviyeler ve sınıf tanımları yüklenir); kurumun veri politikasının değişmesi; terime seviye atanması.

**Girdiler / çıktılar.** Girdi: seviye adı, sıra, tanım, kriterler, gereklilikler, CDE, kalite kuralı zorunluluğu, gözden geçirme sıklığı, dayanak doküman. Çıktı: terimin kritik veri öğesi işareti ve gözden geçirme tarihi; kolonun kritikliği; sağlık kontrolleri ve "Kalite kuralı olan kritik terimler" göstergesi.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Tedarikçi Yöneticisi | Seviyeleri ve sınıf tanımlarını düzenler, yeni seviye ekler, seviyeyi kullanımdan kaldırır | `manage`; yalnızca kullanıcı oturumuyla düzenleme düğmeleri görünür |
| Birim Kullanıcısı | Terime seviye seçer (terim yaşam döngüsü içinde) | İş Sözlüğü yazma |
| Denetçi, Görüntüleyici | "Kritiklik ve Gizlilik Tanımları" ekranını okur | Okuma |
| Terim sahibi (kayıt görevi) | Terimin seviye değişikliğini öneri olarak onaylar (9.3) | Ek yetki yok |
| İkinci yönetim yetkili kullanıcı (onaylayıcı) | Kullanımdaki seviyenin CDE, kalite zorunluluğu veya gözden geçirme sıklığı önerisini onaylar ya da reddeder (K-058) | `manage`, kullanıcı oturumu; öneren olamaz |

### Süreç akışı
```mermaid
flowchart TD
  A["Sistem: ilk kurulumda dört seviye ve dört sınıf tanımı yükler"] --> B["Yönetim yetkili kullanıcı: tanımları kurum politikasına göre düzenler"]
  B --> P{"CDE, kalite zorunluluğu veya sıklık değişiyor ve seviyede terim var mı?"}
  P -- Evet --> P1["Yönetim yetkili kullanıcı: Değişiklik öner (gerekçe)"]
  P1 --> P2{"Başka yönetim yetkili kullanıcı: karar"}
  P2 -- Onay --> P3["Sistem: değerleri uygular; CDE değiştiyse onaylı terimlerde sürüm"]
  P2 -- "Red / geri çekme" --> B
  P -- Hayır --> C{"Yeni seviye gerekli mi?"}
  P3 --> C
  C -- Evet --> D["Yönetim yetkili kullanıcı: + Kritiklik seviyesi"]
  C -- Hayır --> E["Yazma yetkili kullanıcı: terime seviye seçer"]
  D --> E
  E --> F["Sistem: CDE işaretini seviyeden alır"]
  F --> G["Onaylayıcı: terimi onaylar"]
  G --> H["Sistem: boşsa gözden geçirme tarihini yazar"]
  H --> I["Sistem: kalite kuralı ve sorumlu eksiklerini sağlık kontrolünde gösterir"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Sistem | — | Seviye tablosu boşsa Kritik, Yüksek, Orta, Düşük seviyelerini; sınıf tablosu boşsa Genel, İç, Gizli, Çok gizli tanımlarını yükler; önceden "kritik" işaretli terimleri CDE olan en üst seviyeye alır |
| 2 | Yönetim yetkili kullanıcı | İş Sözlüğü'nde "Kritiklik ve gizlilik tanımları" ekranını açar; seviyede "Düzenle" | Sıra 1–20, gözden geçirme sıklığı 1–120 ay; seviye adı tekil |
| 3 | Yönetim yetkili kullanıcı | "+ Kritiklik seviyesi" ile seviye ekler | Aynı doğrulamalar |
| 4 | Yönetim yetkili kullanıcı | Kullanımda (kullanım dışı olmayan) terimi olmayan seviyede CDE, kalite zorunluluğu veya sıklığı "Düzenle" ile değiştirir | Doğrudan uygular; CDE değiştiyse seviyedeki (kullanım dışı) terimlerin işaretini günceller. Seviyede kullanımda terim varsa bu üç alan "Düzenle" formunda görünmez; API'den gelirse reddeder (400, VY-İK-41a) |
| 4a | Yönetim yetkili kullanıcı (öneren) | Seviye kartında "Değişiklik öner": yeni CDE / kalite zorunluluğu / sıklık ve gerekçe | Gerekçe zorunlu, en az bir değer değişmeli; seviyede kullanımda terim yoksa "Düzenle ile doğrudan yapın" (409); bekleyen öneri varsa 409. Öneriyi seviyeye yazar (`pending_*`), eski değerler yürürlükte kalır; `PROPOSE` izi (değişiklikler, terim ve onaylı terim sayısı, gerekçe) |
| 4b | Sistem | — | Kart öneriyi "eski → yeni" ve etkilenecek terim sayısıyla gösterir; öneren dışındaki yönetim yetkili kullanıcıların İşlerim listesine "Onayımı bekleyen kritiklik seviyesi değişiklikleri" kalemi düşer |
| 4c | Başka yönetim yetkili kullanıcı | "Onayla" veya "Reddet" (isteğe bağlı not); öneren "Geri çek" | Öneren onaylayamaz (403). Onayda değerleri uygular, öneriyi temizler; CDE değiştiyse seviyedeki bütün terimlerin işaretini günceller ve işareti değişen onaylı terimlerde gerekçeyi taşıyan yeni sürüm (sürüm +1, öneren ve onaylayan kayıtlı) üretir. Ret ve geri çekmede değerler değişmez. İz: `APPROVE_CHANGE`, `REJECT_CHANGE`, `WITHDRAW_CHANGE` |
| 5 | Yönetim yetkili kullanıcı | Seviyeyi kullanımdan kaldırır | Seviyede kullanım dışı olmayan terim varsa reddeder |
| 6 | Yönetim yetkili kullanıcı | Gizlilik sınıfında tanım, örnekler, işleme kuralları, dayanak dokümanı düzenler | Sınıf kodu değiştirilemez; yeni sınıf eklenemez |
| 7 | Yazma yetkili kullanıcı | Terim taslağında kritiklik seviyesi seçer; onaylı terimde öneriyle değiştirir | Pasif seviye seçilemez; CDE işareti seviyeden gelir |

### Varsayılan seviyeler (ilk kurulum önerisi, düzenlenebilir)
| Seviye | Sıra | CDE | Kalite kuralı zorunlu | Gözden geçirme | Kısa kriter |
|---|---|---|---|---|---|
| Kritik | 1 | Evet | Evet | 12 ay | Düzenleyici bildirim, denetlenen finansal rapor, yasal yükümlülük veya üst yönetim kararını doğrudan etkiler |
| Yüksek | 2 | Hayır | Evet | 12 ay | Birden çok süreç veya sistemce paylaşılan ana ve işlem verisi |
| Orta | 3 | Hayır | Hayır | 24 ay | Tek süreç veya birimde kullanılan operasyonel veri |
| Düşük | 4 | Hayır | Hayır | 36 ay | Etkisi sınırlı, kolayca yeniden üretilebilen veri |

Her seviyenin "Gereklilikler" metni (ör. Kritik için onaylı tanım, terim sahibi ve veri yöneticisi, kolon bağı, en az bir kalite kuralı, belgelenmiş soy kütüğü, yıllık gözden geçirme) kurum için yazılı beklentidir; bunlardan sistemin ölçtükleri İş kuralları tablosunda ayrıca belirtilmiştir.

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| VY-İK-39 | Kritiklik seviyeleri, sırası (1 en kritik), CDE ve kalite zorunluluğu işaretleri ve gözden geçirme sıklığı kurum tarafından düzenlenir; sistem yalnızca ilk kurulumda öneri yükler. Seviyeleri ve gizlilik sınıfı tanımlarını yönetim düzeyi (Tedarikçi Yöneticisi ve Yönetici) yazar; kullanımda terimi olan seviyede kritik alanlar dört gözle değişir (VY-İK-41a). K-041'deki "Yöneticide" ifadesi K-061 ile bu şekilde düzeltildi. | Yönetim düzeyinin tanımladığı veri (VY-AN-18) |
| VY-İK-40 | Seviyesi seçilmiş terimde kritik veri öğesi işareti seviyenin CDE işaretinden gelir; elle verilen değer yok sayılır. Seviye boşaltılınca işaret kalkar. Kolonun kendi "Kritik veri öğesi" alanı ayrıca elle (tek tek veya toplu) işaretlenir. | Sistem otomatik yapar |
| VY-İK-41 | Seviyenin CDE işareti değişince o seviyedeki terimlerin işareti güncellenir. Seviyede kullanımda terim varsa değişiklik yalnızca onaylanan öneriyle olur ve işareti değişen onaylı terimlerde yeni sürüm üretilir; terimi olmayan seviyede doğrudan uygulanır (K-058). | Sistem otomatik yapar |
| VY-İK-41a | Kullanımda (kullanım dışı olmayan) terimi olan seviyede CDE işareti, kalite kuralı zorunluluğu ve gözden geçirme sıklığı dört gözle değişir: yönetim yetkili bir kullanıcı gerekçeyle önerir, öneren dışındaki yönetim yetkili bir kullanıcı onaylar veya reddeder; öneren geri çekebilir. Seviyede aynı anda tek öneri bekler. Ad, tanım, kriterler, gereklilikler, dayanak doküman ve sıra doğrudan düzenlenir (K-058). | Sistem engeller |
| VY-İK-41b | Onaylanan sıklık değişikliği mevcut terimlerin gözden geçirme tarihini değiştirmez; tarih boşsa onayda yeni sıklıkla doldurulur (VY-İK-44). Kalite zorunluluğu değişikliği sağlık kontrolüne ve göstergeye bir sonraki ölçümde yansır. | Sistem otomatik yapar |
| VY-İK-42 | Kullanım dışı olmayan terimi bulunan seviye kullanımdan kaldırılamaz; pasif seviye terime seçilemez. | Sistem engeller |
| VY-İK-43 | Sıra 1–20, gözden geçirme sıklığı 1–120 ay aralığındadır. | Sistem engeller |
| VY-İK-44 | Onaylanan terimin gözden geçirme tarihi boşsa seviyenin sıklığıyla doldurulur (VY-İK-34). | Sistem otomatik yapar |
| VY-İK-45 | Kolonun kritikliği, bağlı kullanım dışı olmayan terimlerin en kritik (sırası en küçük) seviyesidir. | Sistem otomatik yapar |
| VY-İK-46 | Kalite kuralı zorunlu seviyedeki onaylı terimin, terime veya bağlı kolonuna bağlı etkin kalite kuralı yoksa "Kalite kuralı olmayan kritik terimler" sağlık kontrolüne düşer (önem: orta). | Sistem uyarır / işaretler |
| VY-İK-47 | CDE seviyesindeki onaylı terimin sahibi veya veri yöneticisi boşsa "Sahibi veya veri yöneticisi eksik kritik veri öğeleri" sağlık kontrolüne düşer (önem: orta). | Sistem uyarır / işaretler |
| VY-İK-48 | Gizlilik sınıfları dört sabit koddur (Genel, İç, Gizli, Çok gizli); yalnızca tanım, örnek, işleme kuralı ve dayanak doküman düzenlenir. | Sistem engeller (yeni sınıf yok) |
| VY-İK-49 | Kişisel ve özel nitelikli kişisel veri taşıyan kolon için en düşük gizlilik sınıfı politikaları bu ekranda bilgi olarak gösterilir; kuralın kendisi Bölüm 10'dadır. | Politika parametresi (bkz. Bölüm 10) |

### Kabuller
- `VY-KB-10` Kritiklik politikası koda gömülmez; seviye tablosu kurumun düzenlediği veridir. Varsayılan dört seviye DAMA-DMBOK ve BCBS 239 iyi uygulamasına göre öneridir (K-041).
- `VY-KB-11` CDE işareti terimin bir özelliği değil, seviyenin sonucudur; tek kaynaktan yönetilir (K-041).
- `VY-KB-12` Gizlilik sınıfı kümesi sabittir; kurum yalnızca sınıfların anlamını ve işleme kuralını yazar (K-041).

### Varsayımlar
- `VY-V-08` Kurumun kritiklik politikası seviye tablosuna sığar (tek boyutlu sıra; CDE ve kalite zorunluluğu iki işaret). Geçersizse: etki türüne göre (düzenleyici, finansal, müşteri) ayrı ölçüt isteyen kurum bunu yalnızca metin olarak yazabilir; sistem ölçemez.
- `VY-V-09` Dört gizlilik sınıfı kurumun bilgi sınıflandırma politikasıyla eşleşir. Geçersizse: beş veya üç sınıflı politikada eşleme tablosu gerekir, sınıf adları ekranda kurum diliyle uyuşmaz.

### İstisnalar ve hata durumları
- "Sıra 1 ile 20 arasında olmalı (1 en kritik)". "Bu seviyede {n} terim var; önce terimleri başka seviyeye taşıyın".
- "Kritiklik seviyesi bulunamadı veya kullanımda değil". Seviye değişikliği onaylı terimde tanım değişikliğidir; öneri ve onay gerekir (9.3).
- K-058: "Bu seviyede {n} terim var: CDE işareti, kalite kuralı zorunluluğu ve gözden geçirme sıklığı dört gözle değişir. 'Değişiklik öner' ile onaya gönderin" (400); "Bu seviyede onay bekleyen bir değişiklik var; önce onu sonuçlandırın" (409); "Değişikliğin gerekçesini yazın" (400); "Değişiklik yok: … en az birini değiştirin" (400); "Bu seviyede kullanımda terim yok; değişikliği 'Düzenle' ile doğrudan yapın" (409); "Kendi önerinizi onaylayamazsınız; seviye değişikliğini başka bir yönetici onaylar" (403); "Bu seviyede onay bekleyen değişiklik yok" (409).

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Kritiklik Seviyeleri (`tdr_data_criticality_levels`) | Kurumun kritiklik politikası | seviye (tekil), sıra, tanım, kriterler, gereklilikler, CDE, kalite kuralı zorunlu, gözden geçirme sıklığı, dayanak politika / prosedür, kullanımda; bekleyen öneri (`pending_json`, `pending_by`, `pending_note`, `pending_at`; salt okunur, K-058) | Değişebilir / kod yok |
| Gizlilik Sınıfı Tanımları (`tdr_data_classification_levels`) | Sınıfın anlamı ve işleme kuralı | gizlilik sınıfı (salt okunur, tekil), tanım, örnekler, işleme kuralları, dayanak politika / prosedür | Değişebilir (yalnızca güncelleme) / kod yok |

### Kontroller, izlenebilirlik ve raporlama
- Seviye ve sınıf düzenlemeleri `CREATE` / `UPDATE`, seviye önerisi ve kararı `PROPOSE`, `APPROVE_CHANGE`, `REJECT_CHANGE`, `WITHDRAW_CHANGE` (eski → yeni değerler, öneren, not, üretilen terim sürümü sayısı) olarak denetim izine yazılır (K-058); onayla değişen terimin sürüm kaydı gerekçeyi taşır. Sağlık kontrolleri: "Kalite kuralı olmayan kritik terimler" (orta), "Sahibi veya veri yöneticisi eksik kritik veri öğeleri" (orta).
- Gösterge: "Kalite kuralı olan kritik terimler" (hedef %100, 9.9). Sözlükte kritiklik şeridi seviye başına terim sayısını gösterir.

### Diğer süreçlerle bağ ve entegrasyon
- Seviye bir dokümana (politika / prosedür) bağlanır (bkz. Bölüm 08). Kişisel veri sınıf alt sınırı ve kişisel veri kategorisi: bkz. Bölüm 10.

### Açık noktalar ve öneriler
- `VY-AN-18` **[Çelişki]** K-041 "seviye yazma Yöneticide" der; kodda yazma seviyesi `manage` olduğu için Tedarikçi Yöneticisi de seviye ve sınıf tanımı değiştirir. Öneri: kaynağı yalnızca Yönetici'ye açmak veya kararı güncellemek. **Giderildi (2026-12-08):** Kod korunur: seviye ve sınıf tanımlarını yönetim düzeyi (Tedarikçi Yöneticisi ve Yönetici) yazar; kullanımda terimi olan seviyede kritik alanlar dört gözle değişir (K-058). K-041'deki "Yöneticide" ifadesi K-061 md. 12 ile düzeltildi; kılavuz aynı şeyi söyler (VY-İK-39).
- `VY-AN-19` **[Risk]** Seviyenin CDE işareti veya gözden geçirme sıklığı değiştirildiğinde etkilenen terimlerde sürüm üretilmez ve onay aranmaz; tek kullanıcı bir hamlede tüm kritik veri öğesi kümesini değiştirebilir. Öneri: seviye değişikliğini dört göze bağlamak ve etkilenen terim sayısını onay ekranında göstermek. **Giderildi (2026-12-08):** Kullanımda terimi olan seviyede CDE işareti, kalite kuralı zorunluluğu ve gözden geçirme sıklığı dört gözle değişir (VY-İK-41a): "Değişiklik öner" gerekçe ister; kart eski → yeni değerleri ve etkilenecek terim sayısını gösterir; öneri öneren dışındaki yönetim yetkililerinin İşlerim listesine düşer; öneren onaylayamaz (403), geri çekebilir. Onayda CDE değiştiyse işareti değişen onaylı terimlerde gerekçeyi taşıyan yeni sürüm oluşur (K-058). Test: `tests/test_bolum09_veri_yonetisimi.py` (SeviyeDortGoz).
- `VY-AN-20` **[Eksik]** Seviye kriterleri serbest metindir; terime seviye seçerken kriter soruları (düzenleyici rapor, finansal tablo, çok sistemli kullanım, müşteri etkisi) yanıtlatılmaz. Öneri: kriterleri soru listesi olarak tanımlayıp yanıtlardan seviye önermek (seçim yine düzenlenebilir kalır). **Giderildi (2026-12-09):** Kritiklik seviyesine seçim soruları (`questions`, satır başına bir) eklendi; önerilen dört seviyeye varsayılan sorular gelir. Terim sayfasındaki **Kritiklik öner** soruları yanıtlatır ve "evet" denen soruların en kritik seviyesini gerekçesiyle önerir (`POST /datagov/criticality-suggest`); seçim terim formunda değiştirilebilir kalır (K-071 md. 9).
- `VY-AN-21` **[Eksik]** Gereklilik metnindeki "soy kütüğü belgelenir" ve "kolonlar sözlüğe bağlanır" beklentileri ölçülmez. Öneri: CDE terimi için bağlı kolonu olmayan ve bağlı kolonunda yukarı akış bağlantısı olmayan durumları sağlık kontrolüne eklemek (BCBS 239 ilke 2). **Giderildi (2026-12-09):** İki sağlık kontrolü eklendi: "Hiçbir kolona bağlanmamış kritik veri öğeleri" ve "Soy kütüğü belgelenmemiş kritik veri öğeleri" (bağlı kolonlarının hiçbirinin tablosunda etkin soy bağlantısı yok) (K-071 md. 10).

## 9.5 Kayıt düzeyinde terim bağı ve kod tablosu eşleme
**Amaç.** Kod tablosu, parametre tablosu gibi tablolarda kolon değil tek tek kayıtlar (satırlar) iş anlamı taşır; bir tablonun belirli kayıtlarını koşulla bir terime bağlamak (ör. ödeme koşulu tablosunda "kod 30, 60, 90" kayıtları "Vadeli ödeme" terimi).

**Kapsam.** Dahil: kayıt kümesi tanımı (koşul, terim, tablo), kaynak dilinde doğrulama sorgusu üretimi, kod tablosu eşleme (değer;terim listesi), kayıt kümesini düzenleme ve kullanım dışı bırakma. Hariç: koşulun kaynakta çalıştırılması (platform çalıştırmaz), kolon ve tablo düzeyinde terim bağı (9.3).

**Dayanak.** DAMA-DMBOK2 bl. 10 Referans ve ana veri; DAMA-DMBOK2 bl. 12 Meta veri yönetimi; K-041.

**Tetikleyiciler.** Yeni kod tablosunun kataloğa girmesi; terimin anlamını belirli kod değerlerinin taşıması; "Kaynakta kaldırılan kolona veya tabloya dayanan kayıt düzeyi terim bağları" sağlık kontrolü.

**Girdiler / çıktılar.** Girdi: tablo, terim, en çok üç koşul (kolon, işleç, değerler) veya "değer;terim" satırları. Çıktı: kayıt kümesi, okunur koşul özeti, kaynak dilinde doğrulama sorgusu; terimin ve tablonun "Kayıt düzeyi terimler" listesi.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yazma yetkili kullanıcı (Birim Kullanıcısı dahil) | Kayıt kümesi tanımlar, kod tablosu eşler, düzenler, kullanım dışı bırakır | Kayıt Düzeyi Terim Bağları yazma; Birim Kullanıcısı yalnızca kendi biriminin tablosunda |
| Yönetici, Tedarikçi Yöneticisi | Aynı | Aynı, kapsam sınırı yok |
| Denetçi, Görüntüleyici | Tanımları ve doğrulama sorgusunu görür | Okuma (ön izleme dahil) |
| Veri yöneticisi (kayıt görevi) | Doğrulama sorgusunu kaynakta çalıştırıp sonucu teyit eder | Prosedürel; sistem yetkisi yok |

### Süreç akışı
```mermaid
flowchart TD
  A["Yazma yetkili kullanıcı: tablo ekranında Kayıt düzeyi terimler sekmesini açar"] --> B{"Çok sayıda kod mu eşlenecek?"}
  B -- Hayır --> C["Yazma yetkili kullanıcı: + Kayıt kümesi ile terim ve koşul seçer"]
  B -- Evet --> D["Yazma yetkili kullanıcı: Kod tablosu eşle, kolon seçer, değer;terim satırlarını yapıştırır"]
  C --> E["Sistem: koşulu doğrular, özet ve doğrulama sorgusu üretir"]
  D --> F["Yazma yetkili kullanıcı: Önizle"]
  F --> G{"Plan doğru mu?"}
  G -- Hayır --> D
  G -- Evet --> H["Yazma yetkili kullanıcı: Uygula"]
  H --> E
  E --> I["Veri yöneticisi: doğrulama sorgusunu kaynakta çalıştırır"]
  I --> J{"Kayıtlar beklenen mi?"}
  J -- Hayır --> K["Yazma yetkili kullanıcı: Düzenle veya Kullanım dışı bırak"]
  J -- Evet --> L["Sistem: bağ göstergelere ve terimin kullanıldığı yerlere yansır"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Yazma yetkili kullanıcı | Tablo ekranında "+ Kayıt kümesi" veya terim ekranında "+ Kayıt kümesi bağla" | Tablonun birim kapsamını denetler |
| 2 | Yazma yetkili kullanıcı | Terim, en çok üç koşul ("+ Koşul"), açıklama girer; işleçler: şunlardan biri, şunlar dışında, aralıkta (alt ve üst), şununla başlar, boş, dolu | Kolonun tabloya ait olduğunu, değer sayısını ve uzunluğunu denetler; koşul özetini üretir |
| 3 | Herkes (okuma) | "Kaynakta doğrulama sorgusu" bölümünü açar | Kaynağın platformuna uygun SQL lehçesinde, tabloyu koşulla süzen sorguyu gösterir; çalıştırmaz |
| 4 | Yazma yetkili kullanıcı | "Kod tablosu eşle": kolon seçer, her satıra "değer;terim" (veya sekmeyle) yazar, "Önizle" | Terimi kod, ad veya kısaltmayla bulur; terim başına tek "şunlardan biri" kümesi planlar; aynı kolondaki tek koşullu mevcut kümeye ekler; hiçbir şey yazmaz |
| 5 | Yazma yetkili kullanıcı | "Uygula" | Kümeleri oluşturur veya günceller; açıklama "Kod tablosu eşlemesiyle oluşturuldu"; `RECORD_MAP` izi |
| 6 | Veri yöneticisi | Sorguyu kaynakta kendi yetkisiyle çalıştırır, sonucu yorumlar | Prosedürel |
| 7 | Yazma yetkili kullanıcı | "Düzenle" veya "Kullanım dışı bırak" / "Yeniden etkinleştir" | Kuralları yeniden uygular; denetim izi |

### Durumlar ve geçişler
```mermaid
stateDiagram-v2
  state "Etkin" as active
  state "Kullanım dışı" as retired
  [*] --> active : Kayıt kümesi oluşturulur
  active --> retired : Kullanım dışı bırak
  retired --> active : Yeniden etkinleştir
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Etkin | Bağ geçerli; göstergelerde sayılır | Yazma yetkili kullanıcı | Terim kullanım dışı olmamalı; aynı tanımda başka etkin küme olmamalı |
| Kullanım dışı | Tarihsel bağ | Yazma yetkili kullanıcı | Birim kapsamı |

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| VY-İK-50 | Platform kayıtları okumaz; kayıt kümesi yalnızca koşul tanımıdır. Hangi kayıtların eşleştiği kaynakta doğrulama sorgusuyla görülür. | Sistem otomatik yapar (sorgu üretir) / Prosedürel (çalıştırma) |
| VY-İK-51 | Bir kümede en az 1, en çok 3 koşul vardır; koşullar "ve" ile birleşir; aynı kolon ve işleç iki kez kullanılamaz. | Sistem engeller |
| VY-İK-52 | Koşul kolonu kümenin tablosuna ait olmalıdır; "aralıkta" tam iki değer ister; değerler tekilleştirilir, en çok 500 değer ve değer başına 200 karakter. | Sistem engeller |
| VY-İK-53 | Kümenin tablosu sonradan değiştirilemez. | Sistem engeller |
| VY-İK-54 | Kullanım dışı terim yeni kümeye bağlanamaz ve kullanım dışı terimin kümesi yeniden etkinleştirilemez. | Sistem engeller |
| VY-İK-55 | Kaynakta kaldırılmış tabloya yeni küme kurulamaz. | Sistem engeller |
| VY-İK-56 | Aynı terim, aynı tabloda aynı koşulla iki kez etkin bağlanamaz. | Sistem engeller |
| VY-İK-57 | Kod tablosu eşlemesinde en çok 5000 satır; terim kodu, adı veya kısaltmasıyla kullanım dışı olmayan terimlerde aranır; birden çok terim eşleşirse satır reddedilir; terim başına en çok 500 değer. | Sistem engeller |
| VY-İK-58 | Tablo veya koşul kolonu kaynakta kaldırılırsa küme "Koşuldaki kolon kaynakta yok" olarak işaretlenir ve sağlık kontrolüne düşer (önem: düşük). | Sistem uyarır / işaretler |
| VY-İK-59 | Etkin kayıt kümesi, tablonun "Sözlükle ilişkili veri kümeleri" göstergesinde sayılmasını sağlar. | Sistem otomatik yapar |

### Kabuller
- `VY-KB-13` Kayıt düzeyinde bağ, iş verisini platforma almadan koşul tanımı olarak tutulur; doğrulama kaynakta, kurumun yetkisiyle yapılır (K-041, K-028).
- `VY-KB-14` Kayıt kümesi bağı terimin tanımını değiştirmez; onay gerektirmez (kolon bağı gibi).

### Varsayımlar
- `VY-V-10` Kod tablolarındaki anlam birkaç kolon üzerinde "ve" ile birleşen basit koşullarla ifade edilebilir. Geçersizse: "veya" gerektiren veya dört ve daha fazla kolonlu anlamlar birden çok kümeye bölünmek zorunda kalır.
- `VY-V-11` Kaynaktaki kod değerleri kararlıdır. Geçersizse: kaynakta yeni kod eklendiğinde veya kod anlamı değiştiğinde küme sessizce eksik kalır; sistem fark etmez.

### İstisnalar ve hata durumları
- "Kayıt kümesinin tablosu değiştirilemez; yeni bağ oluşturun". "Kullanım dışı terim yeni kayıtlara bağlanamaz"; "Kaynakta kaldırılmış tabloya bağ kurulamaz".
- "Bu terim aynı koşulla zaten bağlı: TKB-…". "Birden çok terim eşleşti, terim kodunu yazın" (kod tablosu eşleme satırı).

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Kayıt Düzeyi Terim Bağları (`tdr_term_record_sets`) | Tablonun belirli kayıtlarını terime bağlar | terim, tablo, koşullar, kayıt koşulu (özet, salt okunur), açıklama, durum, oluşturan | Değişebilir / TKB- |

### Kontroller, izlenebilirlik ve raporlama
- Oluşturma ve güncelleme `CREATE` / `UPDATE`, kod tablosu eşleme `RECORD_MAP` olarak denetim izine yazılır. Sağlık kontrolü: "Kaynakta kaldırılan kolona veya tabloya dayanan kayıt düzeyi terim bağları" (düşük).
- Terim ekranındaki "Kullanıldığı yerler" ve tablo ekranındaki "Kayıt düzeyi terimler" sekmesi bağları listeler.

### Diğer süreçlerle bağ ve entegrasyon
- Doğrulama sorgusu kalite kurallarıyla aynı SQL lehçe üretecini kullanır (9.8); toplayıcı kayıt kümesini değerlendirmez. Etki analizi terimleri tablo ve kolon bağı üzerinden listeler; kayıt kümesi bağı etki listesine girmez (9.7).

### Açık noktalar ve öneriler
- `VY-AN-22` **[Eksik]** Eşleşen kayıt sayısı hiçbir zaman ölçülmez; boş dönen (artık hiçbir kayda uymayan) küme fark edilmez (VY-V-11). Öneri: toplayıcının kalite planına kayıt kümesi başına yalnızca sayı döndüren sorgu eklemek; sıfır sonuç sağlık kontrolüne düşsün (değer gelmez, yalnızca sayı). **Giderildi (2026-12-09):** Toplayıcının kalite planına kayıt kümeleri eklendi; toplayıcı koşulları kurum ağında tek sorguda sayar ve yalnızca sayıları gönderir (`dq_sql.record_counts_sql`). Eşleşen kayıt sayısı kümede (`matched_count`) saklanır; 0 dönen küme "Hiçbir kayda uymayan kayıt düzeyi terim bağları" sağlık kontrolüne düşer (K-071 md. 11).
- `VY-AN-23` **[Eksik]** Kod tablosunda hiçbir terime bağlanmamış değerler raporlanamaz. Öneri: aynı sayım yöntemiyle "kümeye girmeyen kayıt sayısı"nı ölçmek. **Giderildi (2026-12-09):** Aynı sayımda hiçbir kümeye girmeyen kayıt sayısı ve toplam kayıt tabloda (`unmapped_count`, `unmapped_total`) saklanır ve tablo ekranında görünür; değer okunmaz (K-071 md. 11).
- `VY-AN-24` **[Eksik]** Terim kullanım dışı bırakıldığında etkin kümeleri değişmez ve işaretlenmez (VY-AN-17 ile ilişkili). Öneri: kümeyi sağlık kontrolüne almak veya yerine geçen terime taşımayı önermek. **Giderildi (2026-12-09):** Kullanım dışı terimin etkin kayıt kümeleri VY-AN-17'deki sağlık kontrolüne ve **Bağları taşı** işlemine girer; hedefte aynı koşullu etkin küme varsa eski küme kullanım dışı bırakılır (K-071 md. 8).
- `VY-AN-25` **[Eksik]** Etki analizi kayıt kümesi bağını görmez; kod tablosu kolonundaki değişiklik o kodla anlam kazanan terimleri listelemez. Öneri: etki sonucuna kayıt kümesi terimlerini eklemek. **Giderildi (2026-12-09):** Etki analizi, etkilenen tablolardaki etkin kayıt kümelerinin terimlerini de listeler ve her terimin yanında bağ türünü (tablo, kolon, kayıt kümesi) yazar; kolon odaklı analizde odak tablodaki küme yalnızca koşulu o kolonu kullanıyorsa "kolon koşulu" olarak işaretlenir (K-071 md. 12).
- `VY-AN-26` **[Çelişki]** Kılavuz bazı ekran adlarında koddan ayrılır: terim sekmesi "Kullanıldığı yer" (ekranda "Kullanıldığı yerler"); işleçler "şunlardan biri değil" ve "arasında" (ekranda "şunlar dışında" ve "aralıkta (alt ve üst)"); sağlık kontrolü "veri yöneticisi olmayan kritik veri öğeleri" (kod sahibi veya veri yöneticisi eksik olanları sayar); toplayıcı hatası yalnızca teknik sorumluya gider gibi anlatılır (kod veri yöneticisine ve oluşturana da gönderir). Öneri: kılavuzu ekran metinleriyle eşitlemek (K-036). **Giderildi (2026-12-08):** Kılavuz ekran metinleriyle eşitlendi: "Kullanıldığı yerler", işleçler "şunlar dışında" ve "aralıkta (alt ve üst)", sağlık kontrolü "sahibi veya veri yöneticisi eksik kritik veri öğeleri", toplayıcı hatası teknik sorumluya, veri yöneticisine ve toplayıcıyı oluşturana gider (K-061 md. 20).

## 9.6 Otomatik toplama
**Amaç.** Katalog, kalite sonucu, kolon profili ve OpenLineage olaylarını kurum ağında çalışan toplayıcıyla, platformun kaynağa bağlanmasına gerek kalmadan, zamanlanmış ve izlenebilir biçimde göndermek.

**Kapsam.** Dahil: toplayıcı tanımı, anahtarın üretilmesi, yenilenmesi ve iptali; toplayıcı paketinin indirilmesi ve kurulum bilgisi; katalog gönderimi ve ön izleme; toplu kaldırma eşiği; gecikme ve hata izleme, bildirim; çalıştırma geçmişi. Hariç: gönderilen yapının işlenmesi (9.1 ile aynı mantık), kalite sonucunun değerlendirilmesi (9.8), OpenLineage olayının işlenmesi (9.7), örnek doğrulama ve kişisel veri keşfi (bkz. Bölüm 10).

**Dayanak.** BCBS 239 ilke 2 Veri mimarisi ve BT altyapısı, ilke 5 Zamanlılık; DAMA-DMBOK2 bl. 12 Meta veri yönetimi (meta veri toplama); K-030.

**Tetikleyiciler.** Kurumun zamanlayıcısı (cron, Windows görev zamanlayıcı) veya elle çalıştırma; OpenLineage üreten araçların iş çalıştırması; günlük hatırlatma görevi (gecikme).

**Girdiler / çıktılar.** Girdi: toplayıcının kaynaktan okuduğu katalog (salt okunur bağlantı), kalite sorgu sonuçları, profil sayıları. Çıktı: içe aktarım ve şema değişikliği kayıtları, toplayıcı olayları, durum, bildirimler.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Tedarikçi Yöneticisi | Toplayıcı tanımlar, anahtarı alır, yeniler, iptal eder, ayarları düzenler | Toplayıcılar yazma (`manage`); anahtar işlemleri yalnızca kullanıcı oturumuyla |
| Yazma ve okuma yetkili kullanıcılar | Toplayıcı listesini, durumunu, geçmişini görür; paketi indirir | Okuma; paket indirme yalnızca kullanıcı oturumuyla |
| Toplayıcı anahtarı (makine kimliği) | Yalnızca kendi kaynağına katalog, durum, kalite sonucu ve (OpenLineage alıcısıysa) olay gönderir | Başka hiçbir uç noktaya erişemez |
| Teknik sorumlu (kayıt görevi) | Toplayıcıyı kurum sunucusunda kurar, zamanlar, hatayı giderir | Ek yetki yok; hata ve gecikme bildirimi alıcısı |
| Veri yöneticisi (kayıt görevi) | Hata ve gecikmeden haberdar olur | Ek yetki yok; bildirim alıcısı |

### Süreç akışı
```mermaid
flowchart TD
  A["Yönetim yetkili kullanıcı: kaynakta + Toplayıcı ekle"] --> B["Sistem: anahtarı bir kez gösterir, yalnızca özetini saklar"]
  B --> C["Teknik sorumlu: paketi indirir, anahtarı ayrı dosyaya veya ortam değişkenine koyar, zamanlar"]
  C --> D["Toplayıcı: kaynağı salt okunur okur ve gönderir"]
  D --> E{"Kaynak kullanımda ve gönderimde tablo var mı?"}
  E -- Hayır --> F["Sistem: reddeder, hata olayı ve bildirim"]
  E -- Evet --> G{"Kaldırılacak tablo veya kolon oranı eşiği aşıyor mu?"}
  G -- Evet --> H["Sistem: gönderimi reddeder, reddedildi olayı ve bildirim"]
  G -- Hayır --> I["Sistem: yapıyı uygular, değişiklikleri bildirir"]
  I --> J["Toplayıcı: kalite kurallarını ve profili çalıştırıp sonuç gönderir"]
  F --> K["Teknik sorumlu: hatayı giderir"]
  H --> K
  K --> D
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Yönetim yetkili kullanıcı | Kaynak ekranının "Otomatik toplama" sekmesinde "+ Toplayıcı ekle": ad, bağlayıcı, beklenen çalışma sıklığı, kapsam, örnek doğrulama, veri kalitesi profili; "Oluştur ve anahtarı göster" | TPL- kodu; kullanımdan kalkmış kaynağa toplayıcı eklenmez; anahtar bir kez gösterilir; yalnızca özeti ve ilk 9 ile son 4 karakterden oluşan ipucu saklanır; `CREATE` izi |
| 2 | Teknik sorumlu | "Toplayıcıyı indir (.pyz)"; "Kurulum ve zamanlama" sekmesindeki ayar dosyasını ve zamanlama komutunu kullanır | Paket toplayıcı, kişisel veri tarayıcı ve SQL üreticiyi içerir; indirme `DOWNLOAD` izi |
| 3 | Teknik sorumlu | Anahtarı ayrı, yalnızca sahibince okunur dosyaya veya ortam değişkenine koyar; kaynak parolasını ortam değişkeninde tutar | Prosedürel; toplayıcı platform adresinin https olmasını şart koşar (yerel adres hariç) |
| 4 | Toplayıcı | Kimliğini doğrular; ayarını ve kalite planını alır | Anahtarın özetini karşılaştırır; iptal edilmiş anahtarı reddeder |
| 5 | Toplayıcı | Kataloğu okur (PostgreSQL oturumu salt okunur ve zaman aşımlı; SQLite salt okunur kipte) ve gönderir; isterse ön izleme | Ön izlemede yazmaz; aksi halde 9.1'deki içe aktarımı uygular; `COLLECT` izi; olay kaydı |
| 6 | Sistem | — | Toplu kaldırma denetimini (VY-İK-64: tablo ve kolon oranı, küçük kaynakta da), kaynak durumunu ve boş gönderimi denetler; reddederse "rejected" olayı ve bildirim üretir (K-058) |
| 7 | Toplayıcı | Ön izleme dışındaki her gönderimden sonra kural veya profil varsa kaliteyi çalıştırır ve sonucu gönderir (9.8) | Sonuçları işler |
| 8 | Toplayıcı | Yerel hatayı durum olarak bildirir | Hata olayı ve bildirim |
| 9 | Yönetim yetkili kullanıcı | "Anahtarı yenile" veya "İptal et" | Eski anahtar hemen geçersiz; iptal edilmiş toplayıcı değiştirilemez; `ROTATE_KEY`, `REVOKE` izi |

### Durumlar ve geçişler
Kayıt durumu Etkin ve İptal edildi'dir (iptal geri alınmaz). Ekran ayrıca tablodaki çalışma durumlarını hesaplar; bu bir kayıt alanı değildir, son sonuç ve zamandan türetilir.

```mermaid
stateDiagram-v2
  state "Etkin" as active
  state "İptal edildi" as revoked
  [*] --> active : Toplayıcı ekle
  active --> revoked : İptal et
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| İlk gönderim bekleniyor | Anahtar verildi, gönderim yok | Sistem | Henüz başarılı gönderim yok |
| Çalışıyor | Son sonuç başarılı ve süre içinde | Sistem | — |
| Gecikti | Beklenen süre içinde gönderim yok | Sistem | Son gönderim (yoksa anahtar zamanı) + en büyük (sıklık × katsayı, sıklık + 1 saat); "Elle" sıklıkta hesaplanmaz |
| Hata / Gönderim reddedildi | Son gönderim hatalı veya reddedildi | Sistem | Sonraki başarılı gönderimle düzelir |
| İptal edildi | Anahtar geçersiz; kayıt değiştirilemez | Yönetim yetkili kullanıcı | Geri dönüşü yok; yeni toplayıcı eklenir |

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| VY-İK-60 | Toplayıcı anahtarı yalnızca oluşturma ve yenileme anında gösterilir; platformda yalnızca SHA-256 özeti saklanır; yenileme eski anahtarı hemen geçersiz kılar. | Sistem otomatik yapar |
| VY-İK-61 | Toplayıcı anahtarı yalnızca kendi kaynağının katalog, durum, kalite ve (OpenLineage alıcısıysa) olay uç noktalarını kullanır; diğer tüm uç noktalarda reddedilir. | Sistem engeller |
| VY-İK-62 | Kullanımdan kalkmış kaynağa toplayıcı eklenmez ve gönderim kabul edilmez. | Sistem engeller |
| VY-İK-63 | Tablo içermeyen gönderim reddedilir ve hata olarak kaydedilir. | Sistem engeller |
| VY-İK-64 | Toplu kaldırma eşiği (VY-İK-06a ile ortak denetim, K-058): kapsam şema veya tam ise kaldırılacak tablo en az 2 ve kaynağın etkin tablolarına oranı eşikten fazlaysa; her kapsamda (Yalnızca gönderilen tablolar dahil) gönderilen tabloların kaldırılacak kolonu en az 3 ve bu tabloların etkin kolonlarına oranı eşikten fazlaysa gönderim reddedilir (409). Kaynağın tablo sayısı alt sınırı yoktur. Eşik toplayıcıda tanımlıysa o, değilse politika; 100 denetimi kapatır. | Politika parametresi (`datagov.collector_max_removal_pct`, 30) |
| VY-İK-65 | Gecikme süresi çalışma sıklığı ile katsayının çarpımıdır (en az sıklık + 1 saat). | Politika parametresi (`datagov.collector_overdue_factor`, 1,5) |
| VY-İK-66 | Hata veya ret bildirimi (`collector.failed`) kaynağın teknik sorumlusuna, veri yöneticisine ve toplayıcıyı oluşturana gider; toplayıcı, tür ve gün başına bir kez. | Sistem otomatik yapar |
| VY-İK-67 | Gecikme bildirimi (`collector.overdue`) günlük hatırlatmada bir kez gönderilir; yeni gönderim gelene kadar tekrarlanmaz. | Sistem otomatik yapar |
| VY-İK-68 | Toplayıcı platform adresi https değilse anahtarı göndermez (127.0.0.1 ve localhost hariç); sıkıştırılmış gönderim 13 MB ile sınırlıdır; ağ ve sunucu hatasında 3 kez dener. | Sistem engeller (toplayıcı tarafında) |
| VY-İK-69 | Toplayıcı kaynağa salt okunur bağlanır; özel SQL kalite kuralı yalnızca kurumun yerel ayarında açıkça izin verilmişse çalışır. | Sistem engeller (toplayıcı tarafında) |
| VY-İK-70 | OpenLineage alıcısı türündeki toplayıcının beklenen sıklığı varsayılan olarak "Elle"dir; katalog göndermesi beklenmez. | Sistem otomatik yapar |

### Kabuller
- `VY-KB-15` Platform kaynağa bağlanmaz; bağlantı ve kimlik bilgisi kurum ağında, toplayıcıda kalır (K-030).
- `VY-KB-16` Toplayıcı anahtarı bir kez gösterilir; platformda yalnızca özeti saklanır (K-030; rol–yetki matrisindeki görev ayrılığı satırı).
- `VY-KB-17` Toplayıcıyla gelen yapı, elle içe aktarımla aynı kurallardan geçer; fark yalnızca kimlik ve kaldırma eşiğidir.

### Varsayımlar
- `VY-V-12` Kurum toplayıcıyı zamanlar ve sunucusunun saatini doğru tutar. Geçersizse: gecikme uyarıları yanlış zamanda üretilir veya hiç üretilmez ("Elle" seçilirse).
- `VY-V-13` Toplayıcının kaynak hesabı tüm kapsamdaki şemaları ve kolonları görebilir. Geçersizse: tablolar veya kolonlar kaldırılmış sayılır; K-058 ile eşik her kaynak büyüklüğünde ve "Yalnızca gönderilen tablolar" kapsamında kolon oranıyla korur. Eşiğin altında kalan küçük eksiklik (ör. bir tablonun 2 kolonu) uyarısız uygulanır; sonraki tam gönderimde nesne "geri geldi" olur.
- `VY-V-14` Anahtar dosyası kurum sunucusunda yalnızca toplayıcı hesabınca okunur. Geçersizse: anahtarı ele geçiren kişi kaynağın kataloğunu değiştirebilir (tabloları kaldırılmış gösterebilir, sahte kalite sonucu gönderebilir).

### İstisnalar ve hata durumları
- "Toplayıcı anahtarı yalnızca toplayıcı uç noktalarını kullanır" ve "Toplayıcı anahtarı yalnızca katalog gönderebilir" (diğer uç noktalar). "Veri kaynağı kullanımdan kalkmış; gönderim kabul edilmez".
- "Gönderimde tablo yok; toplayıcı hesabının katalog okuma yetkisini denetleyin". Kaldırma eşiği aşımı: gönderim reddedilir; olay "Reddedildi"; teknik sorumlu kapsamı ve yetkiyi düzeltir veya yönetim yetkili kullanıcı eşiği toplayıcı düzeyinde değiştirir.
- "İptal edilmiş toplayıcı değiştirilemez; yeni toplayıcı ekleyin". "Platform adresi https:// ile başlamalı (anahtar şifresiz bağlantıda gönderilmez)" (toplayıcı tarafında).

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Toplayıcılar (`tdr_data_collectors`) | Toplayıcı tanımı ve son durum | veri kaynağı (salt okunur), bağlayıcı, kapsam, beklenen çalışma sıklığı, kaldırma eşiği (%), örnek satır, profil satırı, durum, anahtar ipucu, son görülme, son gönderim, son sonuç, istemci sürümü ve sunucusu, iptal eden | Değişebilir (iptal sonrası değişmez) / TPL- |
| Toplayıcı anahtarları (`tdr_collector_keys`) | Anahtar özeti | toplayıcı, özet | İç tablo; API'de yok |
| Toplayıcı çalıştırmaları (`tdr_collector_events`) | Her gönderim, ön izleme, hata, ret | olay, açıklama, içe aktarım, sayılar, bağlayıcı, istemci sürümü | Değişmez |

### Kontroller, izlenebilirlik ve raporlama
- Denetim izi: `CREATE`, `ROTATE_KEY` (yalnızca ipucu), `REVOKE`, `DOWNLOAD`, `COLLECT`, `COLLECT_QUALITY`. Toplayıcı ekranında "Çalıştırma geçmişi"; Toplayıcılar listesinde durum.
- Sağlık kontrolü: "Gecikmiş veya hata veren toplayıcılar" (orta). İşlerim: kaynağın teknik sorumlusu, veri yöneticisi ve toplayıcıyı oluşturan için aynı liste. Panelde toplayıcı özeti (çalışan, geciken, hatalı).

### Diğer süreçlerle bağ ve entegrasyon
- Gönderilen yapı 9.1'deki içe aktarımı ve şema değişikliği bildirimini tetikler; kalite sonuçları 9.8'e, OpenLineage olayları 9.7'ye gider. Örnek satır doğrulaması ve kişisel veri keşfi sonuçları: bkz. Bölüm 10.

### Açık noktalar ve öneriler
- `VY-AN-27` **[Çelişki]** Kılavuz anahtarın "toplayıcının ayar dosyasına" yazılmasını söyler; ekran ve toplayıcı belgesi anahtarı ayrı, yalnızca sahibince okunur dosyada veya ortam değişkeninde ister (ayar dosyası yalnızca anahtar dosyasının yolunu tutar). Öneri: kılavuzu düzeltmek. **Giderildi (2026-12-08):** Kılavuz düzeltildi: anahtar ayrı ve yalnızca sahibince okunur bir dosyada veya ortam değişkeninde tutulur; ayar dosyası yalnızca anahtar dosyasının yolunu taşır (K-061 md. 20).
- `VY-AN-28` **[Eksik]** Toplayıcı anahtarının geçerlilik süresi ve dönemsel yenileme zorunluluğu yoktur. Öneri: anahtar yaşı için politika (ör. `datagov.collector_key_max_days`) ve sağlık kontrolü eklemek. **Giderildi (2026-12-09):** `datagov.collector_key_max_days` (varsayılan 365 gün) politikası eklendi. Bu süreden eski anahtar toplayıcı ekranında "Anahtar yenilenmeli" uyarısıyla, "Anahtarı yenilenmemiş toplayıcılar" sağlık kontrolünde ve sorumluların İşlerim'inde görünür (K-071 md. 13).
- `VY-AN-29` **[Risk]** Kaldırma eşiği küçük kaynaklarda (10 tablodan az) ve "Yalnızca gönderilen tablolar" kapsamında çalışmaz; bu kapsamda gönderilen tabloların eksik kolonları eşiksiz kaldırılır. Öneri: kolon düzeyinde de oran denetimi eklemek. **Giderildi (2026-12-08):** Toplu kaldırma denetiminde 10 tablo alt sınırı kaldırıldı (en az 2 tablo yeter) ve kolon oranı eklendi: her kapsamda, "Yalnızca gönderilen tablolar" dahil, gönderilen tabloların etkin kolonlarının eşikten fazlası (en az 3 kolon) kaldırılacaksa gönderim reddedilir (VY-İK-64, K-058). Test: `tests/test_bolum09_veri_yonetisimi.py` (ToplayiciEsigi, ElleIceAktarimEsigi).
- `VY-AN-30` **[Eksik]** Toplayıcının bağlayıcı türü oluşturulduktan sonra düzenlenebilir; OpenLineage alıcısına çevrilen bir katalog toplayıcısının geçmişi karışır. Öneri: bağlayıcıyı salt okunur yapmak. **Giderildi (2026-12-09):** Bağlayıcı (`connector`) oluşturulduktan sonra salt okunurdur; değiştirme isteği hata iletisiyle reddedilir ve ekrandaki düzenleme formunda yer almaz (K-071 md. 14).
- `VY-AN-31` **[Eksik]** Gelen gönderimin kaynağı (istemci sunucusu) yalnızca kaydedilir; beklenen sunucuyla karşılaştırılmaz. Öneri: ilk gönderimdeki sunucuyu sabitleyip farklı sunucudan gelen gönderimi işaretlemek. **Giderildi (2026-12-09):** İlk gönderimin sunucu adı toplayıcıya beklenen sunucu (`expected_host`) olarak sabitlenir. Farklı sunucudan gelen gönderim kabul edilir ama işaretlenir: olay iletisine not düşülür, sorumlulara `collector.host_changed` bildirimi gider, toplayıcı "Beklenmeyen sunucudan bağlanan toplayıcılar" sağlık kontrolüne ve İşlerim'e düşer; yönetici beklenen sunucuyu güncelleyince işaret kalkar (K-071 md. 14).
- `VY-AN-32` **[Eksik]** Toplayıcı çalıştırmaları, kalite sonuçları, kolon profilleri, hacim ölçümleri ve OpenLineage olayları değiştirilemez kayıttır; bunlar için saklama süresi veya arşivleme tanımlı değildir, saatlik toplayıcıda tablolar sürekli büyür. Öneri: kayıt türü başına saklama süresi politikası ve özet tutarak arşivleme. **Giderildi (2026-12-09):** `datagov.telemetry_retention_days` politikası beş kayıt türü için saklama süresi tutar (varsayılan 365/730 gün, 90–3650). Günlük görev süresi dolan kayıtları anahtar başına özetleyip değiştirilemez arşiv kaydına (`tdr_telemetry_archives`) yazar ve aynı işlem içinde açılıp kapanan saklama penceresiyle siler; her anahtarın en yeni kaydı korunur, pencere dışında silme tetikleyiciyle engellenmeye devam eder. Toplayıcılar sayfası boyutu ve son arşivleri gösterir (K-071 md. 15).

## 9.7 Soy kütüğü ve etki analizi
**Amaç.** Verinin hangi tablodan (ve kolondan) hangisine, hangi iş ve dönüşümle aktığını belgelemek; planlanan bir değişikliğin aşağı akışta hangi tablo, rapor, sistem, süreç, kontrol, terim, risk ve kişiyi etkilediğini çıkarmak ve ilgililere bildirmek.

**Kapsam.** Dahil: veri akış işleri; tablo ve kolon düzeyinde bağlantılar; elle, Excel/CSV, dbt manifesti ve OpenLineage ile bağlantı oluşturma; eşlenemeyen veri setleri ve yeniden işleme; tablo–kontrol bağı; akış şeması; etki analizi, etki raporu ve "Sahiplere bildir". Hariç: kişisel veri kategorisinin soy kütüğüyle önerilmesi ve işleme faaliyetleri (bkz. Bölüm 10); BİA ve kontrolün kendisi (bkz. Bölüm 07, 05); yapay zekâ sistemleri (bkz. Bölüm 10).

**Dayanak.** BCBS 239 ilke 2 Veri mimarisi ve BT altyapısı, ilke 6 Uyarlanabilirlik; DAMA-DMBOK2 bl. 12 Meta veri yönetimi (soy kütüğü ve etki analizi); DAMA-DMBOK2 bl. 8 Veri entegrasyonu ve birlikte çalışabilirlik; K-031.

**Tetikleyiciler.** Yeni entegrasyon veya rapor; dbt projesinin derlenmesi; OpenLineage üreten işin çalışması; kaynakta planlanan şema değişikliği; "Kaynakta kaldırılmış nesneye bağlı soy kütüğü bağlantıları" sağlık kontrolü.

**Girdiler / çıktılar.** Girdi: kaynak ve hedef tablo/kolon, bağlantı türü, dönüşüm, iş; dbt `manifest.json`; OpenLineage olayları; Excel/CSV. Çıktı: bağlantılar, akış şeması, etki sonucu ve CSV raporu, `catalog.impact` bildirimi.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Tedarikçi Yöneticisi | Veri akış işlerini yönetir; dbt içe aktarır; OpenLineage eşlemesini yeniden işler | Veri Akış İşleri yazma (`manage`) |
| Yazma yetkili kullanıcı (Birim Kullanıcısı dahil) | Bağlantı ekler, Excel/CSV içe aktarır, tabloya kontrol bağlar, etki bildirir | Bağlantı yazma; Birim Kullanıcısı yalnızca hedef tablosu kendi biriminde olan bağlantıyı |
| Denetçi, Görüntüleyici | Akış şemasını ve etki analizini görür, etki raporunu indirir | Okuma |
| Toplayıcı anahtarı (OpenLineage alıcısı) | OpenLineage olayı gönderir | Yalnızca alıcı türündeki toplayıcı |
| İş sahibi (kayıt görevi) | Veri akış işinin sahibi | Ek yetki yok |
| Etkilenen tabloların veri sahibi, veri yöneticisi, teknik sorumlusu; kontrol sahibi; yapay zekâ sistemi sahibi (kayıt görevleri) | Etki bildirimini alır | Ek yetki yok |

### Süreç akışı
```mermaid
flowchart TD
  A{"Bağlantı nereden gelir?"} -- Elle --> B["Yazma yetkili kullanıcı: + Bağlantı"]
  A -- Excel/CSV --> C["Yazma yetkili kullanıcı: Excel/CSV içe aktar, ön izle, uygula"]
  A -- dbt --> D["Yönetim yetkili kullanıcı: dbt manifesti yükler"]
  A -- OpenLineage --> E["Toplayıcı: olay gönderir"]
  E --> F{"Veri seti katalogla eşlendi mi?"}
  F -- Hayır --> G["Yönetim yetkili kullanıcı: ad alanı tanımlar, Yeniden işle"]
  G --> F
  F -- Evet --> H["Sistem: bağlantıyı yazar veya son görülmeyi günceller"]
  B --> H
  C --> H
  D --> H
  H --> I["Yazma yetkili kullanıcı: tabloda Etki analizi açar"]
  I --> J["Sistem: aşağı akışı gezer, etkilenenleri listeler"]
  J --> K{"Planlı değişiklik bildirilecek mi?"}
  K -- Evet --> L["Yazma yetkili kullanıcı: Sahiplere bildir"]
  K -- Hayır --> M["Herkes: Etki raporu CSV indirir"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Yönetim yetkili kullanıcı | Veri akış işi tanımlar: ad, sistem / araç, ad alanı, iş sahibi, CMDB öğesi, ilgili süreç | AKS- kodu; ad alanı + ad tekil |
| 2 | Yazma yetkili kullanıcı | "+ Bağlantı": kaynak tablo[.kolon], hedef tablo[.kolon], tür (Doğrudan aktarım, Dönüşüm, Toplama / özet, Dolaylı, Diğer), dönüşüm, iş, not | Tablo ve kolon varlığı, kolonun tabloya aitliği, kaynak≠hedef, kolonların iki uçta birlikte olması, tekillik; hedef tablonun birim kapsamı |
| 3 | Yazma yetkili kullanıcı | "Excel/CSV içe aktar" (Kaynak sistem/şema/tablo/kolon, Hedef …, Tür, Dönüşüm, Veri akış işi, Not) | Satır başına hedef kapsamı; eksik iş oluşturulur; ön izleme yazmaz; `IMPORT` izi |
| 4 | Yönetim yetkili kullanıcı | "dbt manifesti": ambar kaynağını seçer, dosyayı yükler; isterse boş kaynak açıklamalarını doldurur | Model, seed, snapshot ve kaynak bağımlılıklarından tablo düzeyinde "Dönüşüm" bağlantıları; manifestte artık olmayan dbt bağlantısı "Kaldırıldı"; `IMPORT_DBT` izi |
| 5 | Toplayıcı (OpenLineage alıcısı) | En çok 500 olay gönderir | Veri setini kaynağın soy kütüğü ad alanıyla, yoksa alıcının kaynağında arar; kolon eşlemesinden kolon bağlantısı; FAIL/ABORT yalnızca iş durumunu günceller; yalnızca veri seti adları ve kolon eşlemesi saklanır |
| 6 | Yönetim yetkili kullanıcı | "OpenLineage alıcısı" ekranında eşlenemeyenleri görür, ad alanını tanımlar, "Yeniden işle" | Saklanan olayları yeniden eşler; `REPROCESS` izi |
| 7 | Yazma yetkili kullanıcı | Tablonun "Soy kütüğü" panelinde "Kontroller"i düzenler | Tablonun birim kapsamı; `CONTROLS` izi |
| 8 | Herkes (okuma) | "Akış şeması" (derinlik 1–6, en çok 150 düğüm) ve "Etki analizi" | Aşağı akışı genişlik öncelikli, döngüye dayanıklı gezer (en çok 2000 nesne) |
| 9 | Herkes (okuma) | "Etki raporu (CSV)" | `EXPORT` izi |
| 10 | Yazma yetkili kullanıcı | "Sahiplere bildir": planlanan değişiklik (en az 10 karakter), planlanan tarih, isteğe bağlı değişiklik kaydı | Odak tablonun birim kapsamı; etki bildirimi kaydı (ETB-); etkilenen kişilere, değişen tablonun ve terimlerin sorumlularına `catalog.impact` (gönderen hariç); `IMPACT_NOTICE` izi |
| 11 | Bildirim alıcısı | Etki ekranında veya İşlerim'de "Bilgi alındı" ya da gerekçeli "İtiraz et" | Değiştirilemez yanıt kaydı; itiraz gönderene `catalog.impact_followup`; `IMPACT_RESPONSE` izi |
| 12 | Sistem | — | Planlanan tarihte katalog değişiklikleriyle karşılaştırır: "Gerçekleşti" veya süre sonunda "Değişiklik görülmedi"; gönderene `catalog.impact_followup`; `IMPACT_FOLLOWUP` izi |

### Durumlar ve geçişler
Bağlantı durumu Etkin veya Kaldırıldı'dır. dbt manifestinde artık olmayan dbt bağlantısı sistemce "Kaldırıldı" olur; yeniden görülürse etkinleşir. Elle bağlantı genel düzenleme ile durum değiştirir. Veri akış işinin durumu Etkin veya Kullanımdan kalktı'dır. Ayrı bir durum diyagramı gerekmez.

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| VY-İK-71 | Bağlantının kaynağı ve hedefi aynı olamaz; kolon düzeyinde kaynak ve hedef kolon birlikte seçilir, tablo düzeyinde ikisi de boş kalır; aynı bağlantı tekildir. | Sistem engeller |
| VY-İK-72 | Birim Kullanıcısı yalnızca hedef tablosu kendi biriminde olan bağlantıyı yazar ve içe aktarır. | Sistem engeller |
| VY-İK-73 | Otomatik gelen bağlantı her görüldüğünde son görülme zamanı güncellenir; bağlantının "Kaynağı" (Elle, Excel / CSV, OpenLineage, dbt manifesti) sistemce yazılır. | Sistem otomatik yapar |
| VY-İK-74 | Yalnızca OpenLineage alıcısı türündeki toplayıcı olay gönderebilir; kolon eşlemesi verilen girdi için ayrıca tablo düzeyinde bağlantı kurulmaz. | Sistem engeller / otomatik yapar |
| VY-İK-75 | OpenLineage olayından yalnızca veri seti adları ve kolon eşlemesi saklanır; SQL, şema ve istatistik saklanmaz. | Sistem otomatik yapar |
| VY-İK-76 | Odak kolonsa yalnızca o kolondan çıkan kolon bağlantıları izlenir; tablo düzeyi bağlantı hedefin tamamını etkilenmiş sayar. | Sistem otomatik yapar |
| VY-İK-77 | Etki sonucu: etkilenen tablolar (adım, yol, kolonlar, kişisel veri, sorumlular), raporlar ve anlamsal modeller, sistemler, BİA süreçleri, işleme faaliyetlerinin süreçleri, kontroller (tabloya bağlı veya ilgili süreçlerin), sözlük terimleri, açık riskler, yapay zekâ sistemleri ve bildirilecek kişiler. | Sistem otomatik yapar |
| VY-İK-78 | Bildirilecek kişiler: etkilenen tabloların veri sahibi, veri yöneticisi ve teknik sorumlusu, etkilenen kontrollerin sahibi ve yapay zekâ sistemlerinin sahibi. | Sistem otomatik yapar |
| VY-İK-79 | Etki bildirimi için planlanan değişiklik açıklaması en az 10 karakterdir. | Sistem engeller |
| VY-İK-80 | Aşağı akışı olan kolonun kaldırılması veya tip değişikliği şema değişikliği bildiriminde "önemli" sayılır (9.1). | Sistem otomatik yapar |
| VY-İK-81 | Kaynakta kaldırılmış tabloya veya kolona bağlı etkin bağlantı "Kaynakta kaldırılmış nesneye bağlı soy kütüğü bağlantıları" sağlık kontrolüne düşer (önem: orta). | Sistem uyarır / işaretler |

### Kabuller
- `VY-KB-18` Bağlantı modeli kaynak tablo[.kolon] → hedef tablo[.kolon]'dur; tablo düzeyi bağlantı hedefin tamamını etkiler (K-031).
- `VY-KB-19` Bağlantılar silinmez; otomatik kaynaktan artık gelmeyen bağlantı "Kaldırıldı" olur (yalnızca dbt için otomatik; OpenLineage için son görülme tutulur) (K-031).
- `VY-KB-20` Akış şeması sunucudan gelen grafikle tarayıcıda dış kütüphane olmadan çizilir (K-031, içerik güvenlik politikası).

### Varsayımlar
- `VY-V-15` OpenLineage veri seti adları kaynağın ad alanı ve şema.tablo adlarıyla eşleşir. Geçersizse: olaylar eşlenemeyenlerde birikir; soy kütüğü eksik kalır ve etki analizi yanlış güven verir.
- `VY-V-16` Elle ve Excel ile girilen bağlantılar güncel tutulur. Geçersizse: kaldırılmış bir entegrasyon etki analizinde görünmeye devam eder; yeni entegrasyon görünmez.

### İstisnalar ve hata durumları
- "Kaynak ve hedef aynı olamaz"; "Kolon düzeyinde bağlantıda kaynak ve hedef kolon birlikte seçilir; tablo düzeyinde ikisi de boş kalır"; "Bu bağlantı zaten var". "Bu toplayıcı OpenLineage alıcısı değil; …".
- "Planlanan değişikliği açıklayın (en az 10 karakter)". Etki sonucu üst sınırı (2000 nesne) aşılırsa sonuç kesilir; akış şeması 150 düğümle sınırlıdır.
- dbt manifesti geçersizse yükleme reddedilir; ön izleme ile önce denenir.

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Veri Akış İşleri (`tdr_lineage_jobs`) | ETL/ELT işi, rapor yenilemesi | iş adı, sistem / araç, ad alanı, iş sahibi, CMDB öğesi, ilgili süreç, son çalışma ve durumu, durum | Değişebilir / AKS- |
| Soy Kütüğü Bağlantıları (`tdr_lineage_edges`) | Kaynak → hedef akışı | kaynak tablo, kaynak kolon, hedef tablo, hedef kolon, bağlantı türü, dönüşüm, iş, kaynağı, durum, not, ilk/son görülme | Değişebilir / kod yok |
| OpenLineage Olayları (`tdr_lineage_events`) | Ham olayın asgari özeti | veri seti adları, kolon eşlemesi | Değişmez |
| Tablo–kontrol bağı (`tdr_data_table_controls`) | Veri kümesini koruyan kontrol | tablo, kontrol | İç tablo; tablo ekranından |

### Kontroller, izlenebilirlik ve raporlama
- Denetim izi: `CREATE` / `UPDATE`, `IMPORT`, `IMPORT_DBT`, `LINEAGE` (yalnızca yeni bağlantı oluştuğunda), `REPROCESS`, `CONTROLS`, `EXPORT`, `IMPACT_NOTICE`. Sağlık kontrolü: "Kaynakta kaldırılmış nesneye bağlı soy kütüğü bağlantıları" (orta).
- Etki raporu CSV; dışa aktarım (Excel/CSV) bağlantı listesi.

### Diğer süreçlerle bağ ve entegrasyon
- Etki sonucu BİA süreçlerini (kaynağın CMDB öğesi üzerinden, bkz. Bölüm 07), kontrolleri (bkz. Bölüm 05), açık riskleri (risk–veri tablosu bağı, bkz. Bölüm 04), işleme faaliyetleri ve yapay zekâ sistemlerini (bkz. Bölüm 10) toplar. Akış işi bir sürece ve CMDB öğesine bağlanır (bkz. Bölüm 08).

### Açık noktalar ve öneriler
- `VY-AN-33` **[Eksik]** OpenLineage bağlantıları kaynaktan artık gelmediğinde "Kaldırıldı" olmaz (dbt'de olur); eski bağlantı süresiz etkin kalır. Öneri: son görülme yaşı için politika eşiği ve sağlık kontrolü eklemek. **Giderildi (2026-12-09):** `datagov.lineage_stale_days` (varsayılan 90 gün) politikası ve "Uzun süredir görülmeyen OpenLineage bağlantıları" sağlık kontrolü eklendi; bağlantı otomatik kaldırılmaz, kullanıcı "Kaldırıldı" yapar (K-071 md. 16).
- `VY-AN-34` **[Eksik]** OpenLineage alımı yalnızca yeni bağlantı oluştuğunda denetim izine yazılır; eşlenemeyen veya yalnızca güncellenen olaylar izde yoktur (olay kaydı vardır). Öneri: her alımı özet sayılarla izlemek. **Giderildi (2026-12-09):** Her OpenLineage alımı (yeni bağlantı getirmese de) kabul edilen olay, yeni ve yeniden görülen bağlantı, eşlenemeyen veri seti sayısı ve örnekleriyle `LINEAGE` iziyle denetim izine yazılır (K-071 md. 16).
- `VY-AN-35` **[Eksik]** Etki bildirimi odak tablonun kendi sahiplerini ve etkilenen terimlerin sahiplerini alıcıya katmaz. Öneri: terim sahiplerini ve odak tablonun sorumlularını alıcılara eklemek. **Giderildi (2026-12-09):** Etki analizindeki kişilere değişen tablonun etkin veri sahibi, veri yöneticisi ve teknik sorumlusu ile etkilenen terimlerin sahibi ve veri yöneticisi rol adlarıyla eklendi; bildirimi gönderen kendisine bildirim almaz (K-071 md. 12).
- `VY-AN-36` **[Eksik]** Etki bildiriminin yanıtı (onay, itiraz) ve planlanan tarihte değişikliğin gerçekleşip gerçekleşmediği izlenmez. Öneri: bildirimi bir değişiklik kaydına bağlamak (bkz. Bölüm 08 değişiklik süreci, varsa) ve planlanan tarihte şema değişikliğiyle karşılaştırmak. **Giderildi (2026-12-09):** **Sahiplere bildir** artık bir etki bildirimi kaydı (`tdr_impact_notices`, ETB-) oluşturur: planlanan tarih, isteğe bağlı değişiklik kaydı numarası ve alıcılar saklanır. Alıcılar İşlerim'de ve etki ekranında **Bilgi alındı** veya gerekçeli **İtiraz et** ile yanıtlar (değiştirilemez yanıt kaydı; itiraz gönderene bildirilir). Planlanan tarihte günlük görev katalog değişiklikleriyle karşılaştırır: değişiklik görüldüyse "Gerçekleşti", `datagov.impact_followup_days` (varsayılan 7) gün sonra hâlâ görülmediyse "Değişiklik görülmedi" olur ve gönderene bildirilir (K-071 md. 17).
- `VY-AN-37` **[Eksik]** Yukarı akış (kök neden) analizi raporu yoktur; yalnızca panelde "Besleyen (yukarı akış)" listesi vardır. Öneri: kalite hatasında yukarı akış tablolarının son kalite sonuçlarını gösteren görünüm (BCBS 239 ilke 3). **Giderildi (2026-12-09):** Kalite kuralı ekranına **Kök neden (yukarı akış)** sekmesi eklendi (`GET /data_tables/{id}/upstream-quality`): kuralın tablosunu besleyen tablolar soy kütüğüne göre derinlik sırasıyla, kural sayısı, başarısız kurallar ve açık hacim anomalileriyle listelenir; başarısız sonuçta sekme kendiliğinden açılır (K-071 md. 18).

## 9.8 Veri kalitesi
**Amaç.** Veri kümeleri için ölçülebilir kalite kuralları tanımlamak, kurum ağında çalıştırılan sonuçları toplamak, skor kartıyla izlemek; başarısızlıkta GRC kontrol sonucu, bulgu ve DÖF üretmek; hacim anomalilerini yakalamak.

**Kapsam.** Dahil: kural tanımı ve türleri, kaynak dilinde sorgu üretimi, toplayıcı planı ve sonuçları, elle sonuç girişi, profil ve öneriler, terimden kural üretimi, skor kartı, hacim anomalisi ve değerlendirmesi, bildirim. Hariç: bulgu ve DÖF'ün kendi yaşam döngüsü (bkz. Bölüm 06), kontrol sonucunun değerlendirilmesi (bkz. Bölüm 05), hassas kolon için kişisel veri kuralı (bkz. Bölüm 10).

**Dayanak.** DAMA-DMBOK2 bl. 13 Veri kalitesi; BCBS 239 ilke 3 Doğruluk ve bütünlük, ilke 4 Eksiksizlik, ilke 5 Zamanlılık; K-032, K-041 (kural–terim bağı).

**Tetikleyiciler.** Toplayıcının her gönderim sonrası kalite çalıştırması; elle "Sonuç gir"; katalog içe aktarımında satır sayısı ölçümü; kritik terim için "Kalite kuralı olmayan kritik terimler" sağlık kontrolü; tablo ekranındaki "Önerilen kurallar".

**Girdiler / çıktılar.** Girdi: kural parametreleri, toplayıcının ölçtüğü sayılar (kontrol edilen, hatalı, ölçüm), profil sayıları. Çıktı: kural sonucu ve geçme oranı, skor kartı, kontrol sonucu, bulgu ve DÖF, anomali, `dq.failed` ve `dq.anomaly` bildirimleri.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yazma yetkili kullanıcı (Birim Kullanıcısı dahil) | Kural tanımlar, önerilen kuralı ekler, terimden kural üretir, elle sonuç girer, anomaliyi değerlendirir | Veri Kalitesi Kuralları yazma; Birim Kullanıcısı yalnızca kendi biriminin tablosunda |
| Yönetici, Tedarikçi Yöneticisi | Ek olarak "Özel SQL" kuralı tanımlar | `manage` |
| Denetçi, Görüntüleyici | Skor kartı, sonuç geçmişi | Okuma |
| Toplayıcı anahtarı | Kalite planını alır, sonuç ve profil gönderir | Yalnızca kendi kaynağı |
| Sistem kimliği "veri-kalitesi" | Bağlı kontrol için kontrol sonucunu kaydeder | Sistem içi; kullanıcı değil |
| Kural sahibi (kayıt görevi) | Başarısızlıkta bildirim ve DÖF sorumlusu | Ek yetki yok |
| Veri sahibi, veri yöneticisi, teknik sorumlu (kayıt görevleri) | Hata ve anomali bildirimlerini alır | Ek yetki yok |

### Süreç akışı
```mermaid
flowchart TD
  A["Yazma yetkili kullanıcı: + Kural veya Önerilen kurallar veya Kolonlarına kural uygula"] --> B["Sistem: kuralı doğrular, kaynak dilinde sorguyu hazırlar"]
  B --> C["Yazma yetkili kullanıcı: kuralı Etkin yapar"]
  C --> D{"Sonuç nasıl gelir?"}
  D -- Toplayıcı --> E["Toplayıcı: sorguyu kaynakta çalıştırır, sayıları gönderir"]
  D -- Elle --> F["Yazma yetkili kullanıcı: Sonuç gir"]
  E --> G["Sistem: geçme oranını eşikle karşılaştırır"]
  F --> G
  G --> H{"Başarısız mı?"}
  H -- Hayır --> I["Sistem: sonucu ve skor kartını günceller"]
  H -- Evet --> J{"Kural bir GRC kontrolüne bağlı mı?"}
  J -- Evet --> K["Sistem: kontrol sonucu kaydeder; bulgu ve DÖF kontrol süreciyle açılır"]
  J -- Hayır --> L{"Başarısızlıkta bulgu ve DÖF aç seçili mi?"}
  L -- Evet --> M["Sistem: bulgu açar veya tekrarını artırır, kural sahibine DÖF açar"]
  L -- Hayır --> N["Sistem: yalnızca bildirir"]
  K --> N
  M --> N
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Yazma yetkili kullanıcı | "+ Kural": tablo, kolon, kural türü, parametreler, eşik (en düşük geçme %), önem, kural sahibi, bağlı GRC kontrolü, "Başarısızlıkta bulgu ve DÖF aç", sözlük terimi | VKK- kodu; ad otomatik; kolon tabloya ait; parametreler sorgu üreticiden geçer; boyut türden önerilir; kural sahibi boşsa etkin veri yöneticisi, o da yoksa veri sahibi; terim boşsa ve kolonun tek etkin terimi varsa o bağlanır |
| 2 | Yazma yetkili kullanıcı | Tablo ekranında "Önerilen kurallar" listesinden "Ekle" | Öneriler: birincil anahtar için zorunlu ve benzersiz, profilden çıkanlar, ada göre biçim (e-posta, telefon, kimlik no, IBAN, vergi no), yabancı anahtar için referans, satır sayısı alt sınırı |
| 3 | Yazma yetkili kullanıcı | Terim ekranında "Kolonlarına kural uygula": şablon seçer (zorunlu, benzersiz, aralık, desen, izin verilen değerler, biçim), "Kuralları ekle" | Terime bağlı kolonlara aynı türde kuralı olmayanlar için kural üretir; `DQ_TERM_RULES` izi |
| 4 | Toplayıcı | Planı alır (etkin tablolardaki etkin kurallar, hassas kolon listesi, profil tabloları); sorguları kaynakta çalıştırır; yalnızca sayıları gönderir | En çok 5000 sonuç; geçersiz sonuç "Çalışmadı" olarak kaydedilir; profiller saklanır; `COLLECT_QUALITY` izi |
| 5 | Yazma yetkili kullanıcı | Kural ekranında "Sonuç gir": sayılar ve kanıt (KNT-) | Yalnızca etkin kural ve kullanıcı oturumu; kanıt politikayla zorunlu; kontrole bağlı kuralda sonuç teyit bekler (`DQ_RESULT_SUBMIT`), giren dışındaki yazma yetkili kişi "Sonucu teyit et" ile onaylar (`DQ_RESULT_CONFIRM`) veya gerekçeyle reddeder (`DQ_RESULT_REJECT`); doğrudan yazılan sonuçta `DQ_RESULT` izi |
| 6 | Sistem | — | Geçme oranı = (kontrol edilen − hatalı) / kontrol edilen; kontrol edilen 0 ise geçti; tazelik ve satır sayısı ölçümle karşılaştırılır |
| 7 | Sistem | — | Kontrol bağlıysa ve etkinse kontrol sonucu kaydedilir (bkz. Bölüm 05); değilse ve bulgu seçiliyse bulgu ve DÖF açılır veya tekrarı artırılır (bkz. Bölüm 06) |
| 8 | Sistem | — | Başarısız veya çalışmayan sonuçta kural sahibine, etkin veri yöneticisine ve veri sahibine `dq.failed` (kural ve gün başına bir kez) |
| 9 | Sistem | — | Katalog içe aktarımında izlenen tabloların satır sayısını kaydeder; medyandan sapmayı denetler; anomali açar ve bildirir |
| 10 | Yazma yetkili kullanıcı | Anomalide "Değerlendir" (not en az 5 karakter) | Tablonun birim kapsamı; durum Değerlendirildi; `ACKNOWLEDGE` izi |

### Durumlar ve geçişler
```mermaid
stateDiagram-v2
  state "Taslak" as draft
  state "Etkin" as active
  state "Kullanım dışı" as retired
  [*] --> draft : + Kural
  draft --> active : Düzenle
  active --> retired : Düzenle
  retired --> active : Düzenle
  active --> draft : Düzenle
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Taslak | Tanımlanıyor; toplayıcı çalıştırmaz | Yazma yetkili kullanıcı | Birim kapsamı |
| Etkin | Toplayıcı planına girer; elle sonuç girilebilir | Yazma yetkili kullanıcı | Kural doğrulamasından geçmeli |
| Kullanım dışı | Çalışmaz; geçmiş korunur | Yazma yetkili kullanıcı | — |

Hacim anomalisinin durumu Açık veya Değerlendirildi'dir; değerlendirme geri alınmaz.

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| VY-İK-82 | Kural türleri: Zorunlu (boş olamaz), Benzersiz, Sayısal aralık, Desen (düzenli ifade), İzin verilen değerler, Referans bütünlüğü, Tazelik, Satır sayısı, Biçim doğrulama, Özel SQL. Boyutlar: Tamlık, Geçerlilik, Benzersizlik, Tutarlılık, Zamanlılık. | Sistem otomatik yapar (boyut önerisi) |
| VY-İK-83 | Özel SQL kuralını yalnızca yönetim yetkili kullanıcı tanımlar; sorgu SELECT veya WITH ile başlamalıdır; toplayıcı yalnızca kurumun yerel ayarında izin varsa çalıştırır. | Sistem engeller |
| VY-İK-84 | Referans kolon aynı veri kaynağında olmalıdır; tazelik en çok yaş (saat), satır sayısı alt veya üst sınır ister; kullanım dışı terim kurala bağlanamaz. | Sistem engeller |
| VY-İK-85 | Sorgu kaynağın lehçesinde (PostgreSQL, SQL Server, Oracle, MySQL, SAP HANA, Snowflake, BigQuery, ANSI) ad ve değer kaçışlarıyla üretilir; biçim doğrulaması ve SQL Server'da desen toplayıcıda Python ile, en çok kuralın `max_rows` parametresi kadar (varsayılan 200.000) değer okunarak yapılır. | Sistem otomatik yapar |
| VY-İK-85a | Okuma sınırına ulaşılan sonuç örneklemedir: toplayıcı `sampled`, okunan değer sayısı ve ayrı bir `COUNT(kolon)` sorgusuyla toplam değer sayısını gönderir; platform sonucu "Örnekleme" olarak işaretler (`sampled`, `population`) ve iletiye "örnekleme: okunan / toplam değer okundu (%oran)" yazar; toplam okunamazsa "toplam bilinmiyor" yazar. Geçersiz örnekleme bilgisi sonucu "Çalışmadı" yapar. Eşik karşılaştırması okunan değerler üzerindendir (K-058). | Sistem otomatik yapar |
| VY-İK-86 | Toplayıcı yalnızca sayıları gönderir; hassas kolonlarda (kişisel veri veya Gizli / Çok gizli) profil en küçük ve en büyük değer göndermez. | Sistem otomatik yapar |
| VY-İK-87 | Eşik (en düşük geçme %) 0–100'dür, varsayılan 100; önem varsayılan Orta. | Sistem engeller / varsayılan |
| VY-İK-88 | Kontrole bağlı kuralın sonucu kontrol sonucu olarak kaydedilir; bulgu ve DÖF kontrol sürecinin kurallarıyla açılır. | Sistem otomatik yapar |
| VY-İK-89 | Kontrole bağlı olmayan, "Başarısızlıkta bulgu ve DÖF aç" seçili kural başarısız olursa: kuralın açık bulgusu varsa tekrar sayısı artar; yoksa yeni bulgu açılır ve kural sahibine (yoksa oluşturana) DÖF atanır. Bulgu ve DÖF termin süresi öneme göre politikadan gelir (varsayılan Kritik 15, Yüksek 30, Orta 60, Düşük 90 gün). Kural sonradan art arda geçerse açık bulguya düzelme notu düşülür; bulgu kendiliğinden kapanmaz (K-071). | Sistem otomatik yapar; süreler politika parametresi (`datagov.dq_finding_due_days`, değerleri kurum belirler) |
| VY-İK-90 | Kural sonucu bulguyu kapatmaz; bulgu ve DÖF kendi sürecinde kapanır. | Sistem otomatik yapar |
| VY-İK-91 | Hacim anomalisi: onaylı veri seti olan veya etkin kuralı bulunan tabloda, önceki en az 4 (en çok 10) ölçümün medyanından sapma eşiği aşarsa veya satır sayısı sıfıra düşerse açılır; tablo başına tek açık anomali. | Politika parametresi (`datagov.dq_volume_change_pct`, 50) |
| VY-İK-92 | Anomali bildirimi (`dq.anomaly`) veri yöneticisi, veri sahibi ve teknik sorumluya gider. | Sistem otomatik yapar |
| VY-İK-93 | Etkin kural belirli gün sayısından uzun süre sonuç almazsa "Uzun süredir çalışmayan veri kalitesi kuralları" sağlık kontrolüne düşer (önem: düşük). | Politika parametresi (`datagov.dq_stale_days`, 7) |
| VY-İK-94 | Yüksek ve kritik önemli kuralın son sonucu başarısızsa "Başarısız yüksek ve kritik önemli veri kalitesi kuralları" sağlık kontrolüne düşer (önem: yüksek). Önemi ne olursa olsun son sonucu Başarısız veya Çalışmadı olan etkin kural, kural sahibinin İşlerim listesine düşer. | Sistem uyarır / işaretler |
| VY-İK-95 | Skor kartı: kural ağırlığı öneme göre 1–4; boyut puanı ağırlıklı ortalama; genel puan boyut puanlarının ortalaması; kaynak, veri alanı ve tablo kırılımı; 30 günlük eğilim. | Sistem otomatik yapar |
| VY-İK-96 | Elle sonuç girişi yalnızca etkin kuralda ve kullanıcı oturumuyla yapılır. | Sistem engeller |

### Kabuller
- `VY-KB-21` Ham veri platforma gelmez; kural kaynakta çalışır, platforma yalnızca sayılar ve profil özetleri gelir (K-032).
- `VY-KB-22` Kalite kuralı bir otomatik kontroldür; kontrole bağlanırsa sonucu kontrol sonucu olarak sayılır (K-032).
- `VY-KB-23` Kural, terimin kalite beklentisinin ölçümüdür; terime bağlanır ve kritik terimin kalite kapsamı buradan hesaplanır (K-041).

### Varsayımlar
- `VY-V-17` Toplayıcı kurulu ve zamanlıdır ya da sonuç düzenli olarak elle girilir. Geçersizse: kurallar "çalışmadı" kalır, kritik terim kapsamı kâğıt üzerinde tamam görünür.
- `VY-V-18` Kural sahibi platform kullanıcısıdır (VY-V-04). Geçersizse: DÖF atanacak kişi bulunamaz, bildirim gitmez.
- `VY-V-19` Satır sayısı katalog içe aktarımıyla düzenli gelir. Geçersizse: hacim anomalisi için yeterli ölçüm (en az 4) birikmez.

### İstisnalar ve hata durumları
- "Özel SQL kuralını yalnızca veri yönetişimi yöneticisi tanımlar". "Referans kolon aynı veri kaynağında olmalı …".
- Sorgu üretilemeyen parametre (geçersiz düzenli ifade, eksik sınır) kayıtta reddedilir. Toplayıcıdan gelen geçersiz sonuç "Çalışmadı" sayılır ve bildirim üretir.
- Kural sahibi ve oluşturan yoksa DÖF açılmaz; bulgu açılır.

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Veri Kalitesi Kuralları (`tdr_dq_rules`) | Kural tanımı ve son sonuç | tablo, kolon, kural türü, kalite boyutu, kural parametreleri, referans kolon, eşik, önem, kural sahibi, bağlı GRC kontrolü, bulgu ve DÖF aç, sözlük terimi, durum, son çalışma, son sonuç, geçme oranı | Değişebilir / VKK- |
| Kalite Kuralı Sonuçları (`tdr_dq_results`) | Her çalıştırma | sonuç, kontrol edilen, hatalı satır, ölçüm, geçme oranı, kaynağı (Toplayıcı / Elle girildi), kontrol sonucu, örnekleme ve toplam değer (K-058) | Değişmez |
| Kolon Profilleri (`tdr_dq_profiles`) | Boş, farklı değer, uzunluk sayıları | kolon, sayılar | Değişmez |
| Tablo Hacim Ölçümleri (`tdr_dq_table_stats`) | Satır sayısı geçmişi | tablo, satır sayısı, ölçüm kaynağı | Değişmez |
| Veri Anomalileri (`tdr_dq_anomalies`) | Hacim sapması | tablo, anomali türü, beklenen, sapma (%), durum, değerlendiren, değerlendirme notu | Değişebilir (yalnızca değerlendirme) |

### Kontroller, izlenebilirlik ve raporlama
- Denetim izi: `CREATE` / `UPDATE`, `DQ_TERM_RULES`, `COLLECT_QUALITY`, `DQ_RESULT`, `ACKNOWLEDGE`; sistem kimliğiyle kontrol sonucu. "Veri Kalitesi" ekranı: Skor kartı, Etkin kural, Başarısız / çalışmadı, Uzun süredir çalışmayan, Açık hacim anomalisi; kural ekranında "Nasıl çalışır" ve "Sonuç geçmişi".
- Sağlık kontrolleri: VY-İK-93, VY-İK-94; ayrıca "Kalite kuralı olmayan kritik terimler" (9.4).

### Diğer süreçlerle bağ ve entegrasyon
- Kontrol sonucu (bkz. Bölüm 05), bulgu ve DÖF (bkz. Bölüm 06) üretir; bulgunun kaynağı "Veri kalitesi kuralı" olarak görünür. Terimin kalite görünümü 9.3 ekranında; kritik terim kapsamı 9.4 ve 9.9'da.

### Açık noktalar ve öneriler
- `VY-AN-38` **[Çelişki]** Kılavuz terim ekranında "Kural öner" düğmesinden söz eder; ekrandaki düğme "Kolonlarına kural uygula"dır. Öneri: kılavuzu düzeltmek. **Giderildi (2026-12-08):** Kılavuz düğmeyi ekrandaki adıyla ("Kolonlarına kural uygula") anar (K-061 md. 20).
- `VY-AN-39` **[Karar bekliyor]** Bulgu termin süreleri (15/30/60/90 gün) kodda sabittir; proje kuralı süreç kuralının politikalar tablosunda tutulmasını ister. Öneri: `datagov.dq_finding_due_days` politikasına taşımak. **Giderildi (2026-12-09):** Termin süreleri `datagov.dq_finding_due_days` politikasına taşındı (doğrulayıcı: dört önem, 1–365 gün, önem azaldıkça artan; varsayılan 15/30/60/90). Değerlerin seçimi kurumun kararıdır; Yönetim → Politika Parametreleri → `datagov.dq_finding_due_days` ile değiştirilir (K-071 md. 19).
- `VY-AN-40` **[Risk]** Biçim doğrulaması ve SQL Server'da desen kuralı toplayıcıda en çok yerel satır sınırı kadar değeri okur; büyük tabloda sonuç örnekleme olur ama "kontrol edilen" sayısı bunu ayırt etmez. Öneri: sonuçta örnekleme işareti ve oranı göstermek. **Giderildi (2026-12-08):** Okuma sınırına ulaşan sonuç örnekleme olarak işaretlenir (VY-İK-85a): toplayıcı okunan değer sayısını ve ayrı `COUNT` sorgusuyla toplamı gönderir; sonuç kaydı `sampled` ve `population` alanlarını taşır, ileti "örnekleme: okunan / toplam değer okundu (%oran)" yazar, kural geçmişinde "Örnekleme" etiketi görünür; toplam okunamazsa "toplam bilinmiyor" yazar (K-058). Test: `tests/test_bolum09_veri_yonetisimi.py` (Ornekleme).
- `VY-AN-41` **[Eksik]** Kalite sonucu başarıya döndüğünde açık bulgu için "düzeldi" sinyali yoktur. Öneri: ardışık geçen sonuç sayısını bulguya not olarak işlemek; kapanış kararı yine DÖF sürecinde kalsın. **Giderildi (2026-12-09):** Kurala son başarısızlıktan beri art arda geçen sonuç sayısı (`pass_streak`) eklendi; açık bulgunun açıklamasına "Düzelme sinyali: … art arda N kez geçti" notu düşülür, yeni başarısızlıkta not kalkar. Bulgu kendiliğinden kapanmaz; kapanış DÖF sürecinde kalır (K-071 md. 20).
- `VY-AN-42` **[Eksik]** Elle girilen sonuç için kanıt eki veya ikinci kişi teyidi yoktur. Öneri: elle sonuçta kanıt zorunluluğu (bkz. Bölüm 06 kanıt) ve kontrole bağlı kuralda dört göz. **Giderildi (2026-12-09):** Elle sonuç geçerli bir kanıt kaydı (KNT-) ister (`datagov.dq_manual_evidence`, varsayılan açık). Kontrole bağlı kuralda elle sonuç teyit bekler; giren dışındaki yazma yetkili kişi **Sonucu teyit et** ile onaylar veya gerekçeyle reddeder, ancak onayda sonuç ve kontrol sonucu yazılır (`datagov.dq_manual_four_eyes`, varsayılan açık). Sonuçta giren, teyit eden ve kanıt saklanır; bekleyen teyit İşlerim'e düşer (K-071 md. 21).
- `VY-AN-43` **[Eksik]** Kural durumu (Etkin, Kullanım dışı) genel düzenlemeyle ve gerekçesiz değişir; kritik terime bağlı kuralın kapatılması onay istemez. Öneri: CDE terimine bağlı kuralın kullanım dışı bırakılmasını terim sahibinin onayına bağlamak. **Giderildi (2026-12-09):** Kural durumu yalnızca en az 10 karakterlik gerekçeyle değişir; gerekçe (`status_reason`) kural ekranında görünür ve denetim izine girer. CDE terimine bağlı etkin kuralı taslağa veya kullanım dışına yalnızca terimin sahibi (onaylayıcısı) ya da veri yönetişimi yöneticisi alır; ekrandaki **Durumu değiştir** gerekçe ister (K-071 md. 22).

## 9.9 Göstergeler, sağlık kontrolleri ve raporlama
**Amaç.** Veri yönetişiminin kapsamını ve olgunluğunu ölçülebilir göstergelerle, hedefe göre ve zaman içinde izlemek; eksikleri sağlık kontrolü, İşlerim ve takvim üzerinden sorumlusuna taşımak.

**Kapsam.** Dahil: Veri Yönetişimi Paneli (toplamlar, kapsam, dikkat gerektirenler, son değişiklikler ve içe aktarımlar, toplayıcı özeti), sekiz yönetişim göstergesi ve hedefleri, günlük anlık görüntü ve 180 günlük geçmiş, veri yönetişimi sağlık kontrolleri, İşlerim kalemleri, GRC takvimi olayları, dışa aktarımlar. Hariç: platform genel sağlık kontrolü ve pano çerçevesi (bkz. Bölüm 01), kişisel veri sağlık kontrolleri (bkz. Bölüm 10).

**Dayanak.** BCBS 239 ilke 1 Yönetişim, ilke 8 Kapsamlılık, ilke 10 Sıklık; DAMA-DMBOK2 bl. 3 Veri yönetişimi (ölçütler), bl. 15 Veri yönetimi olgunluk değerlendirmesi; K-041.

**Tetikleyiciler.** Panelin açılması (değerler canlı ölçülür, kayıt yazılmaz); günlük hatırlatma görevi, her sabah 07:41 TSİ (anlık görüntü, gecikme ve gözden geçirme kontrolleri); kullanıcının İşlerim veya sağlık kontrolü ekranını açması.

**Girdiler / çıktılar.** Girdi: 9.1–9.8'in kayıtları, CMDB öğeleri, politika parametreleri. Çıktı: gösterge değerleri, durum (iyi, uyarı, kötü, nötr), 30 günlük değişim, eğilim, sağlık kontrolü listeleri, İşlerim kalemleri, takvim olayları.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Gösterge hedeflerini ve katalog kapsamı CMDB sınıflarını politika olarak belirler | Politika yönetimi (bkz. Bölüm 01) |
| Tedarikçi Yöneticisi | Paneli izler, eksikleri sorumlulara yönlendirir | Okuma ve veri yönetişimi kayıtlarında `manage` |
| Birim Kullanıcısı, Denetçi, Görüntüleyici | Paneli ve göstergeleri görür | Okuma (her gösterge kaydı okuma yetkisine bağlı) |
| Veri sahibi, veri yöneticisi, terim sahibi, kural sahibi (kayıt görevleri) | İşlerim'deki kalemleri kapatır | Ek yetki yok |

### Süreç akışı
```mermaid
flowchart TD
  A["Sistem: günlük görev (07:41 TSİ) göstergeleri ölçer ve anlık görüntü yazar"] --> B["Kullanıcı: Veri Yönetişimi Paneli'ni açar"]
  B --> C["Sistem: güncel değeri canlı ölçer, hedefle karşılaştırır; eğilimi anlık görüntülerden çizer"]
  C --> D{"Gösterge hedefin altında mı?"}
  D -- Evet --> E["Kullanıcı: ilgili süzgece veya sağlık kontrolüne gider"]
  D -- Hayır --> F["Kullanıcı: eğilimi izler"]
  E --> G["Sorumlu: İşlerim'deki kalemi kapatır"]
  G --> A
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Sistem | Günlük hatırlatma (07:41 TSİ) | Göstergeleri hesaplar; gün ve gösterge başına tek değiştirilemez kayıt yazar. Anlık görüntüyü yalnızca bu görev yazar (K-058) |
| 2 | Kullanıcı | Paneli açar | Toplamlar, kapsam, dikkat gerektirenler (onay bekleyen terimler, sahipsiz tablolar, Genel veya İç sınıfta kalan kişisel veri kolonları, gözden geçirme tarihi geçmiş terimler, katalogda olmayan sistemler), son şema değişiklikleri ve içe aktarımlar, toplayıcı özeti; "Yönetişim göstergeleri" |
| 3 | Kullanıcı | "Tüm göstergeler, hedefler ve son 6 ayın eğilimi" tablosunu açar | 180 günlük geçmiş, 30 günlük değişim |
| 4 | Kullanıcı | Sağlık kontrolü ve İşlerim ekranlarını kullanır | Yalnızca kaynağı okuyabilen kullanıcıya ilgili kontrolü gösterir |

### Göstergeler
| Gösterge (ekrandaki ad) | Pay / payda | Varsayılan hedef (%) |
|---|---|---|
| Katalogdaki sistemler (CMDB) | Politikadaki sınıflardan, kullanımdan kalkmamış, üretim ortamındaki CMDB öğelerinden etkin veri kaynağına bağlı olanlar | 90 |
| Kataloglanmış veri kümeleri | İş adı veya açıklaması, etkin sahibi ve gizlilik sınıfı olan tablolar / kaldırılmamış tablolar | 80 |
| Sözlükle ilişkili veri kümeleri | Tablo, etkin kolon veya etkin kayıt kümesi üzerinden onaylı terime bağlı tablolar | 70 |
| Sözlüğe bağlı kolonlar | Onaylı terime bağlı etkin kolonlar | 60 |
| Tanımlı kolonlar | İş adı, açıklama veya terimi olan etkin kolonlar | 80 |
| Sahibi belli veri kümeleri | Etkin sahibi olan kaldırılmamış tablolar | 95 |
| Kalite kuralı olan kritik terimler | Kalite kuralı zorunlu seviyedeki onaylı terimlerden etkin kuralı olanlar | 100 |
| Veri yöneticisi atanmış veri kümeleri | Etkin veri yöneticisi olan kaldırılmamış tablolar | 90 |
| Onaylı terimler | Kullanım dışı olmayan terimlerden onaylı olanlar | 90 |

Payda sıfırsa gösterge değeri boş kalır. Kataloglanmış, sözlükle ilişkili, sahibi belli ve veri yöneticisi atanmış veri kümeleri ayrıca veri alanı kırılımında ölçülür ve saklanır; alan hedefi `datagov.kpi_domain_targets` ile verilir, verilmezse genel hedef geçerlidir. Günlük ölçümde kötüye yeni düşen gösterge `datagov.kpi_bad` bildirimi üretir (K-071).

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| VY-İK-97 | Gösterge hedefleri 0–100 aralığında politika olarak tutulur. | Politika parametresi (`datagov.kpi_targets`, yukarıdaki tablo) |
| VY-İK-98 | Katalog kapsamına giren CMDB sınıfları politikadır; izin verilen değerler: iş uygulaması, uygulama, sunucu, veritabanı, ağ, bulut, diğer. | Politika parametresi (`datagov.catalog_ci_classes`, iş uygulaması, uygulama, veritabanı) |
| VY-İK-99 | Durum: değer ≥ hedef iyi; hedef − 10 ≤ değer < hedef uyarı; altı kötü; değer veya hedef yoksa nötr. | Sistem otomatik yapar |
| VY-İK-100 | Anlık görüntü gün ve gösterge başına tektir ve yalnızca günlük zamanlanmış görev (07:41 TSİ) yazar; panelin açılması kayıt yazmaz. Böylece geçmiş her gün aynı saatin ölçümüdür; gün içindeki düzeltmeler ertesi sabahın kaydına yansır. Görev aynı gün yeniden çalışırsa kayıt değişmez (K-058). | Sistem otomatik yapar |
| VY-İK-101 | Veri yönetişimi sağlık kontrolleri: Sahibi olmayan veri tabloları (orta), 14 günden uzun süredir onay bekleyen sözlük terimleri (düşük), Kalite kuralı olmayan kritik terimler (orta), Sahibi veya veri yöneticisi eksik kritik veri öğeleri (orta), Kaynakta kaldırılan kolona veya tabloya dayanan kayıt düzeyi terim bağları (düşük), Gecikmiş veya hata veren toplayıcılar (orta), Kaynakta kaldırılmış nesneye bağlı soy kütüğü bağlantıları (orta), Başarısız yüksek ve kritik önemli veri kalitesi kuralları (yüksek), Uzun süredir çalışmayan veri kalitesi kuralları (düşük). K-071 ile: Kataloğu eskimiş veri kaynakları (düşük), Sahiplik teyidi gecikmiş veri alanları (düşük), Kullanım dışı terime bağlı etkin kolon, tablo, kayıt kümesi veya kalite kuralı (orta), Hiçbir kolona bağlanmamış kritik veri öğeleri (orta), Soy kütüğü belgelenmemiş kritik veri öğeleri (düşük), Hiçbir kayda uymayan kayıt düzeyi terim bağları (düşük), Uzun süredir görülmeyen OpenLineage bağlantıları (düşük), Anahtarı yenilenmemiş toplayıcılar (düşük), Beklenmeyen sunucudan bağlanan toplayıcılar (orta). Kişisel veri sınıfı kontrolü: bkz. Bölüm 10. | Sistem uyarır / işaretler |
| VY-İK-102 | İşlerim kalemleri: onayınızı bekleyen terimler, iade edilen terimleriniz, 30 gün içinde gözden geçirilecek terimleriniz, gecikmiş, hatalı, beklenmeyen sunucudan bağlanan veya anahtarı eskimiş toplayıcılar (kaynağın teknik sorumlusu, veri yöneticisi, oluşturan), son sonucu Başarısız veya Çalışmadı olan etkin kurallar (kural sahibi), sahiplik teyidi 30 gün içinde gelen veya geçen veri alanları (alanın sahibi), teyidinizi bekleyen elle kalite sonuçları (girenden başka kural sahibi ve tablonun sorumluları), yanıtınızı bekleyen etki bildirimleri (alıcılar). | Sistem otomatik yapar |
| VY-İK-103 | GRC takvimi: onaylı terimlerin gözden geçirme tarihleri, veri alanlarının sahiplik teyidi tarihleri, etki bildirimlerindeki planlanan veri değişiklikleri (K-071). | Sistem otomatik yapar |
| VY-İK-104 | Her sağlık kontrolü yalnızca ilgili kaydı okuyabilen kullanıcıya gösterilir; göstergeler paneli okuyabilen herkese görünür. | Sistem engeller |

### Kabuller
- `VY-KB-24` Göstergeler ve hedefler koda gömülmez; hedefler politikadır, geçmiş değiştirilemez anlık görüntüdür (K-041).
- `VY-KB-25` Panel her açıldığında güncel değer hesaplanır; tarihsel seri günde bir değerle tutulur.

### Varsayımlar
- `VY-V-20` CMDB'deki sistem kayıtları (sınıf, ortam, durum) doğrudur. Geçersizse: "Katalogdaki sistemler (CMDB)" göstergesi yanlış kapsamı ölçer (bkz. Bölüm 08).
- `VY-V-21` Panel veya günlük görev her gün çalışır. Geçersizse: eğilimde boşluk oluşur; 30 günlük değişim eksik veriyle hesaplanır.

### İstisnalar ve hata durumları
- Hedef politikası 0–100 dışında bir değer veya tanımsız gösterge anahtarı içerirse politika kaydı reddedilir. Payda sıfırsa değer boş kalır, durum "nötr" gösterilir ve anlık görüntüde değer boş yazılır (eğilime girmez).

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Veri Yönetişimi Gösterge Geçmişi (`tdr_datagov_kpi_snapshots`) | Günlük ölçüm | gün, gösterge, pay, payda, değer (%) | Değişmez; gün+gösterge tekil |
| Veri Alanı Gösterge Geçmişi (`tdr_datagov_domain_kpi_snapshots`) | Veri alanı kırılımında günlük ölçüm (K-071) | gün, veri alanı, gösterge, pay, payda, değer (%) | Değişmez; gün+alan+gösterge tekil |
| Politikalar (`tdr_policies`) | Hedef, CMDB sınıfları, eşikler, süreler | `datagov.kpi_targets`, `datagov.kpi_domain_targets`, `datagov.kpi_alert_users`, `datagov.catalog_ci_classes`, `datagov.catalog_stale_days`, `datagov.ownership_attest_months`, `datagov.collector_max_removal_pct`, `datagov.collector_overdue_factor`, `datagov.collector_key_max_days`, `datagov.telemetry_retention_days`, `datagov.lineage_stale_days`, `datagov.impact_followup_days`, `datagov.dq_volume_change_pct`, `datagov.dq_stale_days`, `datagov.dq_finding_due_days`, `datagov.dq_manual_evidence`, `datagov.dq_manual_four_eyes` | Değişebilir; her parametrenin doğrulayıcısı vardır (bkz. Bölüm 01) |

### Kontroller, izlenebilirlik ve raporlama
- Anlık görüntü değiştirilemez; geçmiş gösterge değeri sonradan düzeltilemez. Dışa aktarımlar: kaynak kataloğu (Excel/CSV, 9.1), soy kütüğü bağlantıları ve etki raporu (9.7), yapay zekâ envanteri (bkz. Bölüm 10).
- Panel, İşlerim ve sağlık kontrolü platform ortak çerçevesini kullanır (bkz. Bölüm 01).

### Diğer süreçlerle bağ ve entegrasyon
- "Katalogdaki sistemler (CMDB)" CMDB öğelerinden (bkz. Bölüm 08) hesaplanır. Sağlık kontrolleri platformun sağlık kontrolü ekranında diğer bölümlerinkilerle birlikte listelenir (bkz. Bölüm 01).

### Açık noktalar ve öneriler
- `VY-AN-44` **[Risk]** Günün ilk ölçümü saklandığı için gün içinde yapılan düzeltmeler o günün kaydına yansımaz; panel sabah erken açılırsa gün sonu durumu hiç kaydedilmez. Öneri: anlık görüntüyü yalnızca günlük görevle, sabit saatte yazmak veya günün son değerini güncellemek. **Giderildi (2026-12-08):** Anlık görüntüyü yalnızca günlük zamanlanmış görev (07:41 TSİ) yazar; panelin açılması kayıt yazmaz, güncel değer canlı hesaplanır. Geçmiş her gün aynı saatin ölçümüdür (VY-İK-100, K-058). Test: `tests/test_bolum09_veri_yonetisimi.py` (GostergeAnlikGoruntu), `tests/test_veri_tanimlari.py`.
- `VY-AN-45` **[Eksik]** "Veri yöneticisi atanmış" göstergesi panelde gösterilir ama hedefi ve geçmişi yoktur. Öneri: sekiz göstergeye eklemek. **Giderildi (2026-12-09):** "Veri yöneticisi atanmış veri kümeleri" gösterge listesine (hedef %90, `datagov.kpi_targets`) ve günlük anlık görüntüye alındı; katalogda "Veri yöneticisi yok" süzgeci eklendi (K-071 md. 23).
- `VY-AN-46` **[Eksik]** Göstergeler veri alanı veya birim kırılımında hedeflenemez; sorumlu birimin kendi hedefini izleme yolu yoktur. Öneri: gösterge geçmişine veri alanı boyutu eklemek. **Giderildi (2026-12-09):** Kataloglanmış, sözlükle ilişkili, sahibi belli ve veri yöneticisi atanmış göstergeleri veri alanı kırılımında ölçülür ve günlük görevle değiştirilemez geçmişe (`tdr_datagov_domain_kpi_snapshots`) yazılır. Panelde alan başına değer, hedef ve 30 günlük değişim görünür; alan hedefi `datagov.kpi_domain_targets` ile verilir (K-071 md. 24).
- `VY-AN-47` **[Eksik]** Gösterge hedef altına düştüğünde bildirim veya İşlerim kalemi üretilmez. Öneri: "kötü" duruma geçişte yönetişim sorumlusuna bildirim (BCBS 239 ilke 1 yönetim raporlaması). **Giderildi (2026-12-09):** Günlük görev, önceki ölçümde kötü olmayan bir göstergenin kötüye düştüğünü görürse `datagov.kpi_bad` bildirimi gönderir: genel göstergede `datagov.kpi_alert_users` listesine (boşsa Yönetici rolüne), veri alanı göstergesinde alanın sahibi ve veri yöneticisine; aynı gün yinelenmez (K-071 md. 25).

## 9.10 İzlenebilirlik
| Alt süreç | Kod (modül / kaynak) | Kararlar | Kılavuz |
|---|---|---|---|
| 9.1 Veri kaynaklarını kataloglama | `datagov` (`data_domains`, `data_sources`, `data_tables`, `data_columns`, `catalog_imports`, `catalog_changes`); `collection` (şema değişikliği bildirimi) | K-028, K-030, K-043 | 25-veri-yonetisimi.md |
| 9.2 Veri sahipliği ve roller | `datagov` (sorumlu alanları, toplu güncelleme, Sahiplik Matrisi) | K-028, K-043 | 25-veri-yonetisimi.md |
| 9.3 İş sözlüğü | `datagov` (`glossary_terms`, `glossary_term_versions`, `term_columns`, `term_tables`, `term_relations`) | K-028, K-041 | 25-veri-yonetisimi.md |
| 9.4 Kritiklik ve gizlilik sınıfı tanımları | `data_policy` (`data_criticality_levels`, `data_classification_levels`) | K-041 | 25-veri-yonetisimi.md |
| 9.5 Kayıt düzeyinde terim bağı ve kod tablosu eşleme | `data_policy` (`term_record_sets`); `dq_sql` (doğrulama sorgusu) | K-041 | 25-veri-yonetisimi.md |
| 9.6 Otomatik toplama | `collection` (`data_collectors`, `collector_keys`, `collector_events`); toplayıcı paketi | K-030 | 25-veri-yonetisimi.md |
| 9.7 Soy kütüğü ve etki analizi | `lineage` (`lineage_jobs`, `lineage_edges`, `lineage_events`, `data_table_controls`) | K-031 | 25-veri-yonetisimi.md |
| 9.8 Veri kalitesi | `quality` (`dq_rules`, `dq_results`, `dq_profiles`, `dq_table_stats`, `dq_anomalies`); `dq_sql` | K-032, K-041 | 25-veri-yonetisimi.md |
| 9.9 Göstergeler, sağlık kontrolleri ve raporlama | `data_policy` (`datagov_kpi_snapshots`, göstergeler); sağlık kontrolü ve İşlerim işlevleri: `datagov`, `data_policy`, `collection`, `lineage`, `quality` | K-041 | 25-veri-yonetisimi.md |
