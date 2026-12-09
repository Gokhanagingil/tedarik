# 08. Süreç kataloğu, doküman ve varlık (CMDB) yönetimi

> Özet: Bölüm üç konuyu kapsar. Birincisi süreç kataloğudur: ISO/IEC 20000-1:2018 madde yapısına paralel kategoriler, süreç sahibi ve kısaltması, süreçler arası girdi/çıktı ve Süreç Haritası. İkincisi dokümante bilginin yaşam döngüsüdür (ISO 9001:2015 md. 7.5): tür–süreç kodlaması, klasörleme, hazırlayan–kontrol eden–onaylayan akışı, revizyon, arşiv, hiyerarşi ve süreç bazlı erişim. Üçüncüsü konfigürasyon yönetimidir: ServiceNow CMDB senkronu, MCP itmesi, CI risk kuralları ve maruziyet. Dayanak kararlar: K-039 (kategoriler, girdi/çıktı), K-020 ve K-040 (doküman), K-019 ve K-021 (CMDB), K-017 (kodların sunucuda üretilmesi), K-070 (süreç gözden geçirmesi, imha kararı, akış hedef süresi, CMDB ilişkileri ve tazeliği gibi eksik işlevler).

## 8.0 Bölüm bağlamı

- **8.1 Süreç kataloğu ve kategoriler:** kategori iskeleti ile süreç ana verisi (tip, kategori, sahip, birim, kısaltma). Bölümün diğer alt süreçleri ile risk, kontrol, denetim ve BİA kayıtları bu ana veriye bağlanır.
- **8.2 Girdi/çıktı ve Süreç Haritası:** süreçler arasında ve dış taraflarla akanlar kayıt olarak tutulur. Harita bu kayıtlardan ve 8.1'den çizilir.
- **8.3 Doküman oluşturma, kodlama, klasörleme:** doküman kodu, 8.1'deki süreç kısaltmasından üretilir. Klasör önerisi, sürecin kategorisine göre yapılır.
- **8.4 Onay akışı** ve **8.5 Gözden geçirme, revizyon, arşiv:** 8.3'te açılan dokümanın yaşam döngüsü. 8.5'te başlatılan revizyon yeniden 8.4'ten geçer.
- **8.6 Hiyerarşi, süreç bazlı erişim, okundu beyanı bağı:** dokümanları süreç zincirine bağlar. Gizli dosyanın kimlere açılacağını 8.1'deki süreç sahibi ve birime göre belirler.
- **8.7 CMDB senkronu** ve **8.8 CI risk kuralları:** 8.7'nin getirdiği CI'lar 8.8'de değerlendirilir. 8.8, Bölüm 04'teki risk kaydına kural riski açar.

Komşu bölümler: yetki, politika parametresi, bildirim, İşlerim, sağlık kontrolü ve entegrasyon tanımı (Bölüm 01); kurumsal risk (Bölüm 04); okundu beyanı kampanyası, kontrol ve madde eşlemesi (Bölüm 05); denetim kapsamı ve bulgu (Bölüm 06); BİA ve plan (Bölüm 07); veri kaynağı, soy kütüğü işi ve yapay zekâ sistemine bağlanan CI'lar (Bölüm 09, 10). İlgili modüller: `core` (süreçler), `insights` (harita), `documents`, `grc` (okundu beyanı), `cmdb` (`risks` modülünü gerektirir).

**Rol ayrımı.** Bu bölümde iki ayrı kavram kullanılır. Sistem rolleri şunlardır: Yönetici, Tedarikçi Yöneticisi, Birim Kullanıcısı, Denetçi, Görüntüleyici; bunlara MCP anahtarı ve zamanlanmış görev kimliği eklenir. Kayıt düzeyindeki görevler ise şunlardır: süreç sahibi, doküman sahibi, hazırlayan, kontrol eden, onaylayan, CI sahibi, risk sahibi. Kayıt düzeyindeki görev, kayıttaki bir metin alanıdır (kullanıcı adı veya görünen ad) ve tek başına yetki vermez. Kodda yalnızca belirli kurallarda kullanılır: dört göz, süreç bazlı erişim, İşlerim eşleşmesi. Görevi yürüten kişi işlem yapabilmek için ayrıca uygun sistem rolüne sahip olmalıdır.

```mermaid
flowchart LR
  ISO["ISO/IEC 20000-1 kategori önerisi"] --> S81
  SN["ServiceNow CMDB: Table API veya MCP sunucusu"] --> S87
  MCPA["MCP uygulaması: CI itmesi"] --> S87
  subgraph B08["Bölüm 08"]
    S81["8.1 Süreç kataloğu ve kategoriler"]
    S82["8.2 Girdi/çıktı ve Süreç Haritası"]
    S83["8.3 Doküman oluşturma ve kodlama"]
    S84["8.4 Onay akışı"]
    S85["8.5 Gözden geçirme, revizyon, arşiv"]
    S86["8.6 Hiyerarşi ve süreç bazlı erişim"]
    S87["8.7 CMDB senkronu"]
    S88["8.8 CI risk kuralları"]
  end
  S81 --> S82
  S81 -->|"kısaltma, kategori"| S83
  S83 --> S84
  S84 --> S85
  S85 -->|"yeni revizyon"| S84
  S83 --> S86
  S87 --> S88
  S88 -->|"kural riski, etkilenen CI"| B04["Bölüm 04 Kurumsal risk"]
  S81 -->|"süreç seçimi"| B04
  S86 -->|"okundu beyanı, madde ve kontrol eşlemesi"| B05["Bölüm 05 Kontrol ve uyum"]
  S81 -->|"denetim kapsamı"| B06["Bölüm 06 Denetim"]
  S81 -->|"BİA süreci"| B07["Bölüm 07 İş sürekliliği"]
  S87 -->|"uygulama bağımlılığı"| B07
  S87 -->|"veri kaynağı, YZ sistemi"| B09["Bölüm 09 ve 10"]
  B01["Bölüm 01 Yetki, politika, bildirim, İşlerim"] -.-> S84
```

**Bölüme özgü politika parametreleri (K-070).** Kurulum varsayılanlarıdır; kurum Politika Parametreleri'nden değiştirir.

| Parametre | Varsayılan | Kullanıldığı yer |
|---|---|---|
| `process.review_months` | 12 ay (1–60) | Süreç tanımının gözden geçirme aralığı (8.1) |
| `documents.flow_days` | Kontrolde 5, Onayda 5 gün (1–90) | Onay akışı hedef süresi (8.4) |
| `documents.retention_start` | `archive` (arşiv günü); seçenek `effective` (son yürürlük tarihi) | Saklama süresinin başlangıcı (8.5) |
| `documents.attestation_renewal` | `ask` (onaylayana sorulur, varsayılan evet); seçenekler `auto`, `off` | Yeni revizyonda okundu beyanı taslağı (8.6) |
| `cmdb.sync_max_age_days` | 3 gün (1–30) | Senkron tazeliği (8.7) |
| `cmdb.rules` → `warning_days` | 90 gün (`os_eos`, `app_eos`) | Destek bitişi uyarısı (8.8) |
| `notify.events` | `document.overdue`, `document.disposal`, `document.attestation_renewal`, `cmdb.exposure`, `cmdb.sync_stale`: e-posta açık | Akış gecikmesi (8.4), imha kararı (8.5), beyan yenileme (8.6), senkron tazeliği (8.7), kural riski (8.8) |

## 8.1 Süreç kataloğu ve kategoriler

**Amaç.** Kurumun süreçlerini tek bir katalogda tanımlamak. Katalog, ISO/IEC 20000-1 madde yapısına paralel kategorilerle sınıflanır. Her süreç bir tip (yönetim, ana, destek), sahip, birim ve doküman koduna girecek bir kısaltma taşır.

**Kapsam.** Dahil: Süreç Kategorileri (`tdr_process_categories`), Süreçler (`tdr_processes`), kurulum önerisi, kısaltma kuralları, Süreç Haritası → Kategoriler (ISO/IEC 20000) sekmesi, süreç kartı. Hariç: girdi/çıktı (8.2), kısaltmanın koda girmesi (8.3), BİA (Bölüm 07), denetim evreni (Bölüm 06).

**Dayanak.** ISO/IEC 20000-1:2018 madde yapısı (md. 4–10); ISO 9001:2015 md. 4.4 Kalite yönetim sistemi ve süreçleri; K-039, K-017, K-040 (kısaltma).

**Tetikleyiciler.** Kurulum (modül başlangıç verisi, kategori tablosu boşsa); Yöneticinin katalog düzenlemesi; kısaltması olmayan sürece ilk doküman kodunun verilmesi (8.3).

**Girdiler / çıktılar.** Girdi: önerilen kategori iskeleti, kurumun süreç listesi, sahip ve birim bilgisi. Çıktı: kodlu kategori ve süreç kayıtları (SKT-, SRC-), süreç kısaltması, kapsam göstergeleri.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Kategori ve süreç ekler, adlandırır, pasifleştirir; kısaltma verir | Süreç Kategorileri ve Süreçler yalnızca Yönetici tarafından yazılır (`write="admin"`) |
| Tedarikçi Yöneticisi, Birim Kullanıcısı, Denetçi, Görüntüleyici | Kataloğu okur; risk, doküman, BİA gibi kayıtlarda süreç seçer | Okuma (okuma kısıtı yok) |
| MCP anahtarı | Kataloğu okur | `machine="r"` |
| Süreç sahibi (kayıt düzeyi, `owner` kişi alanı, K-050) | Süreçten hesap verir; süreç tanımını dönemsel olarak gözden geçirir; gizli doküman dosyasına erişir ve erişim için başvuru kişisidir (8.6) | Sistem rolü değildir. "Gözden geçirildi" kaydı için en az yazma seviyesinde rol gerekir (K-070) |
| Sistem (kurulum) | Kategori önerisini kurar, kısaltma türetir | Başlangıç verisi |

### Süreç akışı

```mermaid
flowchart TD
  A["Sistem: kurulumda kategori tablosunu denetler"] --> B{"Tablo boş mu?"}
  B -->|Evet| C["Sistem: ISO/IEC 20000-1 iskeletini SKT- koduyla önerir"]
  B -->|Hayır| D["Sistem: mevcut kataloğa dokunmaz"]
  C --> E["Yönetici: kategorileri ekler, adlandırır, pasifleştirir"]
  D --> E
  E --> F["Yönetici: süreci tip, kategori, sahip, birim ve üst süreçle açar"]
  F --> G{"Kısaltma girildi mi?"}
  G -->|Evet| H["Sistem: biçim ve tekillik denetler"]
  G -->|Hayır| I["Sistem: ilk doküman kodunda addan türetip kaydeder"]
  H --> J["Kullanıcı: Kategoriler sekmesinde kapsamı izler"]
  I --> J
  J --> R["Sistem: gözden geçirme tarihi yaklaşınca süreci sahibin İşlerim listesine ekler"]
  R --> S["Süreç sahibi: Gözden geçirildi der, not yazar"]
  S --> T["Sistem: değiştirilemez gözden geçirme kaydı açar, sonraki tarihi ileri alır"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Sistem | Kurulumda kategori tablosunu denetler | Tablo boşsa 10 ana grup ve 32 alt kategori kurar. Her kayıtta madde no, kısa Türkçe başlık, "ISO/IEC 20000-1:2018" referansı ve sıra bulunur. Son grup "Kurum süreçleri (ISO/IEC 20000 kapsamı dışı)" adını taşır ve standarda bağlı değildir. Tablo doluysa hiçbir şey yazılmaz |
| 2 | Yönetici | Süreç Kategorileri listesinde kategori ekler, ad, Üst kategori ve Sıra verir, Aktif işaretini kaldırır | Ad boş olamaz ve kategori kendi alt dalına bağlanamaz; denetimler bunları sağlar. Kendisinde veya alt kategorilerinde aktif süreç olan kategori pasifleşmez; boş kategori alt kategorileriyle birlikte pasifleşir (SDV-İK-05a). Kod SKT- ile verilir, değişiklik denetim izine yazılır |
| 3 | Yönetici | Süreç açar: Ad, Süreç tipi, Süreç kategorisi (ISO/IEC 20000), Sahip, Birim, Üst süreç, Sıra, Süreç kısaltması (doküman kodu), Diğer girdiler/çıktılar (serbest metin) | Kod SRC- ile verilir. Tip izin verilen değerlerden biri olmalıdır. Üst süreç, sürecin kendisi veya alt süreci olamaz (SDV-İK-03). Kısaltmanın biçimi ve tekilliği denetlenir. Sahip etkin bir platform kullanıcısı olmalıdır (SDV-İK-12a); pasif kategori seçilemez. Sonraki gözden geçirme tarihi yazılır (SDV-İK-12b) |
| 4 | Sistem | Kısaltması boş sürece ilk doküman kodu verilirken kısaltma türetir | Türetilen kısaltma sürece yazılır, denetim izine "auto" işaretiyle girer (8.3) |
| 5 | Kullanıcı | Süreç Haritası → Kategoriler (ISO/IEC 20000) sekmesini açar | Kategori sayısını, karşılanan ISO/IEC 20000 alt kategorisi oranını, kategorisiz süreçleri ve aktif süreç sayısını gösterir |
| 6 | Kullanıcı | Süreç kartını açar | Kartta kategori, üst ve alt süreçler, girdi/çıktı (dış tarafın firması ve bağın dokümanıyla), riskler, angajmanlar, kontroller, kontrol hedefleri, denetimler, bulgular, dokümanlar, BİA'lar, gözden geçirme tarihi ve gözden geçirme geçmişi görünür. Kapalı modüle ait bölüm boş gelir |
| 7 | Sistem | Gözden geçirme zamanını izler | Tarihi yaklaşan (`schedule.warning_days`) veya geçen aktif süreç sahibin İşlerim listesine ("Gözden geçirme zamanı gelen süreçlerim") ve günlük özete girer. Tarihi geçen süreç kartta "Gözden geçirme gecikti" ile işaretlenir ve sağlık kontrolüne düşer |
| 8 | Süreç sahibi veya Yönetici | Süreç kartında "Gözden geçirildi" der ve not yazar | Not en az 10 karakterdir. Sonraki tarih bugün + `process.review_months` olur; değiştirilemez gözden geçirme kaydı ve denetim izine REVIEW yazılır (SDV-İK-12c). Süreçte değişiklik gerekiyorsa Yönetici süreci Düzenle ile günceller |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| SDV-İK-01 | Kategori tablosu boşsa kurulumda ISO/IEC 20000-1:2018 iskeleti (10 ana grup, 32 alt kategori) önerilir. Kayıtlarda yalnızca madde numarası ve kısa Türkçe başlık bulunur | Sistem otomatik yapar |
| SDV-İK-02 | Dolu kategori tablosuna öneri yeniden yazılmaz; yöneticinin düzenlediği katalog korunur | Sistem otomatik yapar |
| SDV-İK-03 | Kategori kendisinin veya alt kategorisinin altına bağlanamaz. Aynı kural süreçte de geçerlidir: süreç kendisinin veya alt sürecinin altına bağlanamaz (K-057) | Sistem engeller |
| SDV-İK-04 | Kategori adı boş olamaz | Sistem engeller |
| SDV-İK-05 | Kategori ve süreç silinmez. Kullanımdan kalkanın Aktif işareti kaldırılır | Sistem engeller (silme uç noktası yok) |
| SDV-İK-05a | Kendisinde veya alt kategorilerinde aktif süreç olan kategori pasifleştirilemez. Boş kategori pasifleşince alt kategorileri de pasifleşir (her biri denetim izine yazılır). Pasif kategori sürece seçilemez; pasif üst kategorinin altında kategori açılamaz veya etkinleştirilemez (K-070) | Sistem engeller / otomatik yapar |
| SDV-İK-06 | Süreç tipi şunlardan biridir: Yönetim süreci, Ana (operasyonel) süreç, Destek süreci. Varsayılan Ana süreçtir | Sistem engeller |
| SDV-İK-07 | Süreç tek bir kategoriye bağlanır. ISO 9001 süreç tipi bundan ayrı bir boyuttur | Sistem engeller (tek alan) |
| SDV-İK-08 | Süreç kısaltması 2–6 karakterdir ve yalnızca Latin harf ile rakam içerir. Küçük harf büyütülür, Türkçe karakter reddedilir. Kısaltma süreçler arasında tekildir | Sistem engeller |
| SDV-İK-09 | Kısaltması olmayan süreç için kısaltma, ilk doküman kodu verilirken addan türetilir. Kural şöyledir: "Ve, ile, yönetimi, süreci" gibi sözcükler atılır. Çok kelimeli adda baş harfler alınır (Hizmet Seviyesi → HS). Tek kelimede ilk harfe ardından gelen ünsüzler eklenir (Olay → OLY, Değişiklik → DGS). Aday doluysa başka harf, o da doluysa rakam eklenir | Sistem otomatik yapar |
| SDV-İK-10 | Kategori ve süreç kodları sunucuda verilir (SKT-, SRC-). API veya arayüzden kod kabul edilmez | Sistem engeller |
| SDV-İK-11 | Kategoriler sekmesi iki gösterge hesaplar. Karşılama oranı: referans standardı olan yaprak kategorilerden en az bir süreç atanmış olanların oranı. Kategorisiz süreç: kategorisi boş ya da pasif olan aktif süreç | Sistem uyarır / işaretler |
| SDV-İK-12 | Sahibi boş olan aktif süreç sağlık kontrolünde orta önemle listelenir | Sistem uyarır / işaretler |
| SDV-İK-12a | Süreç sahibi kullanıcı listesinden seçilen kişi alanıdır: platform kullanıcısı olmayan veya devre dışı kişi kaydedilmez, görünen ad kullanıcı adına çevrilir. Sonradan devre dışı kalan sahip "Devre dışı veya erişim süresi dolmuş kullanıcıya atanmış açık kayıt" sağlık maddesinde görünür (K-050) | Sistem engeller / uyarır |
| SDV-İK-12b | Aktif her sürecin sonraki gözden geçirme tarihi vardır. Yeni süreçte ve gözden geçirmede tarih bugün + `process.review_months` (varsayılan 12 ay) olur; alan eklenmeden önce açılmış aktif süreçlere başlangıçta bir kez yazılır. Tarihi geçen süreç "Gözden geçirme tarihi geçmiş süreçler" sağlık maddesinde orta önemle listelenir (K-070) | Politika parametresi / sistem uyarır |
| SDV-İK-12c | "Gözden geçirildi" kaydını süreç sahibi (en az yazma seviyesi) veya Yönetici, kullanıcı oturumuyla ve en az 10 karakterlik notla girer. Pasif süreç gözden geçirilmez. Her kayıt değiştirilemez gözden geçirme geçmişine yazılır; gözden geçirme alanları API'den yazılamaz (K-070) | Sistem engeller / otomatik yapar |

### Kabuller

- `SDV-KB-01` Kategoriler ISO/IEC 20000-1 madde yapısına paralel bir öneridir ve standart metni içermez. Yönetici ekler, adlandırır, pasifleştirir (K-039).
- `SDV-KB-02` Kategoriler, standart kütüphanesindeki maddelere yabancı anahtarla bağlanmaz. Referans standart ve madde metin alanıdır; böylece `grc` modülü kapalıyken de katalog çalışır (K-039).
- `SDV-KB-03` Süreç ana verisini yalnızca Yönetici yazar (10-yonetici kılavuzu: "şirket, birim, süreç ve politika ana verisi").
- `SDV-KB-04` Süreç sahibi K-050'den beri kullanıcı listesinden seçilen kişi alanıdır; kayıtta kullanıcı adı tutulur. Geçiş döneminde `people.require_user` kapatılırsa eşleşmeyen metin kaydedilir ve sağlık kontrolünde listelenir.
- `SDV-KB-04a` Süreç tanımının sürüm geçmişi tutulmaz; dönemsel gözden geçirme kaydı (kim, ne zaman, not, önceki ve sonraki tarih) ile denetim izi birlikte kanıttır (K-070).

### Varsayımlar

- `SDV-V-01` Kurumun süreç kataloğu ISO/IEC 20000-1 yapısıyla paraleldir (kullanıcı beyanı). Geçersizse: iskelet büyük ölçüde yeniden adlandırılır, süreçlerin çoğu "Kurum süreçleri" grubunda toplanır ve karşılama oranı anlamını yitirir.
- `SDV-V-02` Her sürece tek kategori yeterlidir. Geçersizse: birden çok maddeye hizmet eden birleşik bir süreç (ör. olay ve hizmet talebi tek süreçte) yalnızca bir kategoride sayılır ve karşılama oranı eksik görünür.
- `SDV-V-03` Süreç sahibi alanına kullanıcı adı veya kurumda tekil bir görünen ad yazılır. Geçersizse: süreç bazlı erişim (8.6) sahibi tanımaz ve gizli dosya sahibine kapalı kalır.

### İstisnalar ve hata durumları

- "Kategori kendisinin veya alt kategorisinin altına bağlanamaz"; "Süreç kendisinin veya alt sürecinin altına bağlanamaz"; "Kategori adı boş olamaz".
- "Süreç kısaltması 2–6 karakter olmalı; yalnızca Latin harf (Türkçe karaktersiz) ve rakam"; "OLY kısaltması başka bir süreçte kullanılıyor". İstekte kod gönderilirse "Bu alanlar sunucu tarafından yazılır: code".
- "Kategoride veya alt kategorilerinde 2 aktif süreç var (SRC-0004, SRC-0007); pasifleştirmeden önce süreçleri başka bir kategoriye taşıyın"; "Üst kategori pasif (SKT-0003 …); önce üst kategoriyi etkinleştirin veya başka bir üst kategori seçin". Pasif süreç Süreç Haritası'ndan çıkar ama kayıtlardaki bağları kalır.
- Sahip: "… platform kullanıcısı değil", "… devre dışı" (K-050). Gözden geçirme: "Gözden geçirme notunu yazın (en az 10 karakter): neye bakıldı, değişiklik gerekti mi"; "Pasif süreç gözden geçirilmez"; sahip veya Yönetici değilse "Bu işlem için yetkiniz yok".

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Süreç Kategorileri (`tdr_process_categories`) | Katalog iskeleti | Ad, Üst kategori, Referans standart, Standart maddesi, Açıklama, Sıra, Aktif | Değişir / SKT- |
| Süreçler (`tdr_processes`) | Süreç ana verisi | Ad, Süreç tipi (`process_type`), Süreç kategorisi, Sahip, Birim, Üst süreç, Sıra, Süreç kısaltması, Diğer girdiler/çıktılar, Açıklama, Aktif, Sonraki gözden geçirme (`review_date`), Son gözden geçirme zamanı ve kişisi (sistem yazar) | Değişir / SRC- |
| Süreç Gözden Geçirmeleri (`tdr_process_reviews`) | Dönemsel gözden geçirme kanıtı | Süreç, Gözden geçiren, Zaman, Not, Önceki ve sonraki tarih | Değişmez (K-070) |

### Kontroller, izlenebilirlik ve raporlama

- Her ekleme ve güncelleme denetim izine yazılır. Otomatik kısaltma da "Doküman kodlama" sistem kimliğiyle ya da işlemi yapan kullanıcıyla izlenir.
- GRC Sağlık Kontrolü'nde "Sahibi olmayan süreçler" ve "Gözden geçirme tarihi geçmiş süreçler" (orta önem) maddeleri bulunur. İşlerim'de "Gözden geçirme zamanı gelen süreçlerim" listesi yer alır ve günlük özete girer; gözden geçirme denetim izine REVIEW olarak yazılır (K-070). Ana süreçlere özgü iki madde daha vardır: "Son 12 ayda denetlenmemiş ana süreçler" (bkz. Bölüm 06) ve "Onaylı BİA'sı olmayan ana süreçler" (bkz. Bölüm 07).
- Süreç Haritası → Kategoriler sekmesinde şu göstergeler yer alır: Kategori, Karşılanan ISO/IEC 20000 alt kategorisi, Kategorisiz süreç, Süreç.

### Diğer süreçlerle bağ ve entegrasyon

Süreç; risk (Bölüm 04), kontrol ve kontrol hedefi (Bölüm 05), denetim kapsamı ve bulgu (Bölüm 06), BİA (Bölüm 07), angajman (Bölüm 02), doküman (8.3) ve yapay zekâ sistemi (Bölüm 10) kayıtlarında seçilir. Süreç kartı bu kayıtları tek yerde toplar. Kapalı modülün kayıtlarını getirmez.

### Açık noktalar ve öneriler

- `SDV-AN-01` **[Risk]** Üst süreç alanında döngü denetimi yoktur; kategori ve klasörde ise vardır. Bir süreç kendisinin veya alt sürecinin altına bağlanabilir. Süreç haritası yalnızca üst süreci olmayanları bantlara yerleştirdiği için döngüdeki süreçler haritadan kaybolur. Öneri: kategorideki döngü denetiminin aynısını süreç kuralına eklemek. **Giderildi (2026-12-08):** Süreç kendisinin veya alt sürecinin altına bağlanamaz (400, "Süreç kendisinin veya alt sürecinin altına bağlanamaz"). Kategorideki denetimle aynı ortak yardımcı kullanılır (K-057). Test: `tests/test_bolum08_surec_dokuman.py` (SurecVeAkis).
- `SDV-AN-02` **[Eksik]** Süreç sahibi serbest metindir. Etkin bir kullanıcıyla eşleşip eşleşmediği denetlenmez; ayrılan çalışana ait sahiplik sağlık kontrolünde görünmez. Öneri: sahibi kullanıcı listesinden seçtirmek ve eşleşmeyen sahibi sağlık kontrolünde işaretlemek. **Giderildi (2026-12-09):** Süreç sahibi K-050'den beri kullanıcı listesinden seçilen kişi alanıdır; kullanıcı olmayan veya devre dışı kişi kaydedilmez. Sonradan devre dışı kalan sahip sağlık kontrolünde görünür; davranış bu kararla testle sabitlendi (K-070 md. 1). Test: `tests/test_bolum08_eksik.py` (SurecSahibi).
- `SDV-AN-03` **[Eksik]** Kategori pasifleştirilirken bağlı süreçler ve klasörler denetlenmez; süreçler sessizce kategorisiz sayılır. Öneri: içinde aktif süreç olan kategorinin pasifleşmesini engellemek ya da en azından uyarmak. Klasörde bu kural zaten vardır. **Giderildi (2026-12-09):** Kendisinde veya alt kategorilerinde aktif süreç olan kategori pasifleşmez; ileti süreçleri sayar. Boş kategori alt kategorileriyle birlikte pasifleşir; pasif kategori sürece seçilemez (K-070 md. 2). Test: `tests/test_bolum08_eksik.py` (KategoriVeSurec).
- `SDV-AN-04` **[Çelişki]** Rol ve yetki matrisindeki Tedarikçi Yöneticisi açıklaması bu rolün "süreç" kayıtlarını yönettiğini söyler. Oysa kodda süreç, kategori ve girdi/çıktı yalnızca Yönetici tarafından yazılır; Yönetici kılavuzu da kodla uyumludur. Öneri: rol açıklamasını düzeltmek. **Giderildi (2026-12-08):** Rol ve Yetki Matrisi'ndeki Tedarikçi Yöneticisi açıklamasından "süreç" çıkarıldı; açıklama "süreç, süreç kategorisi ve süreç girdi/çıktısını Yönetici yazar" der (K-061 md. 20). Test: `tests/test_bolum06_10_celiski.py` (RolMatrisiMetni).
- `SDV-AN-05` **[Eksik]** Süreç tanımının dönemsel gözden geçirilmesi ve sürüm geçmişi yoktur; değişiklikler yalnızca denetim izinde görünür. Öneri: süreçte gözden geçirme tarihi alanı ve sahibin İşlerim listesine düşen bir madde eklemek. **Giderildi (2026-12-09):** Süreçte sonraki gözden geçirme tarihi (`process.review_months`, varsayılan 12 ay; kurum değiştirebilir) ve değiştirilemez gözden geçirme geçmişi (`tdr_process_reviews`) tutulur. Tarihi gelen süreç sahibin İşlerim listesine ve sağlık kontrolüne düşer; sahip kartta "Gözden geçirildi" der (K-070 md. 3). Test: `tests/test_bolum08_eksik.py` (KategoriVeSurec).

## 8.2 Süreçler arası girdi/çıktı ve Süreç Haritası

**Amaç.** Süreçler arasında ve süreçlerle dış taraflar arasında akan bilgi, talep, doküman, hizmet ve kararları yapılandırılmış kayıt olarak tutmak. Bu kayıtları Süreç Haritası'nda üç görünümle (bantlar, ilişki diyagramı, kategoriler) ve süreç kartında SIPOC biçiminde göstermek.

**Kapsam.** Dahil: Süreç Girdi ve Çıktıları (`tdr_process_flows`), Süreç Haritası ekranı (Süreç haritası, İlişki diyagramı ve Kategoriler sekmeleri), süreç kartının "Girdiler ve çıktılar" bölümü. Hariç: İlişki Haritası (kayıt türleri modeli, Bölüm 01), BİA bağımlılıkları (Bölüm 07), veri soy kütüğü (Bölüm 09).

**Dayanak.** ISO 9001:2015 md. 4.4 Kalite yönetim sistemi ve süreçleri; ISO/IEC 20000-1:2018 madde yapısı (kategori süzgeci); K-039.

**Tetikleyiciler.** Yönetici Süreç Haritası'nda "+ Girdi/çıktı" düğmesini veya süreç kartında "+ Girdi" / "+ Çıktı" düğmesini kullanır. Ekran her açılışta haritayı yeniden hesaplar.

**Girdiler / çıktılar.** Girdi: süreçler (8.1), dış taraf adları, akan şeyin adı ve türü. Çıktı: SGC- kodlu bağ kayıtları, ilişki diyagramı, süreç kartında girdi ve çıktı listeleri, haritada süreç başına GRC sayıları.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Girdi/çıktı tanımlar, düzenler, pasifleştirir | Süreç Girdi ve Çıktıları yalnızca Yönetici tarafından yazılır (`write="admin"`) |
| Tedarikçi Yöneticisi, Birim Kullanıcısı, Denetçi, Görüntüleyici | Haritayı, diyagramı ve süreç kartını okur | Okuma |
| MCP anahtarı | Bağları okur | `machine="r"` |
| Süreç sahibi (kayıt düzeyi) | Haritada ve diyagram yan panelinde adıyla görünür; bağ tanımlama yetkisi yoktur | Yetki vermez |

### Süreç akışı

```mermaid
flowchart TD
  A["Yönetici: kaynak, akan şey, tür ve hedefi girer"] --> B{"En az bir uç süreç ve uçlar farklı mı?"}
  B -->|Hayır| X["Sistem: kaydı reddeder"]
  B -->|Evet| C{"Süreç olmayan uçta dış taraf adı var mı?"}
  C -->|Hayır| X
  C -->|Evet| C2{"Uçtaki süreç aktif mi; firma ilişkisi ve doküman uygun mu?"}
  C2 -->|Hayır| X
  C2 -->|Evet| D{"Aynı uçlar arasında aynı ad var mı?"}
  D -->|Evet| X
  D -->|Hayır| E["Sistem: SGC- koduyla kaydeder, denetim izine yazar"]
  E --> F["Sistem: haritada ve süreç kartında gösterir"]
  F --> G["Kullanıcı: odak süreç, kategori ve dış taraf süzgeçleriyle inceler"]
  G --> H{"Bağ geçerliliğini yitirdi mi?"}
  H -->|Evet| I["Yönetici: Aktif işaretini kaldırır; bağ haritadan çıkar"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Yönetici | Kaynak süreç veya dış kaynak, Akan girdi/çıktı, Tür, Hedef süreç veya dış hedef, açıklama girer. Dış uçta isteğe bağlı olarak taraf türünü (firma ilişkisi) ve firmayı, "doküman / rapor" bağında bağlı dokümanı seçer | Metin boşlukları kırpılır, uç kuralları denetlenir (SDV-İK-13–16c) |
| 2 | Sistem | Tekillik denetimi yapar | Aynı uçlar arasında aynı ad varsa reddeder (SDV-İK-17). Çakışan kayıt pasifse ileti kaydın kodunu verir; Yönetici yeni kayıt açmak yerine o kaydı açıp Aktif işaretini yeniden verir |
| 3 | Sistem | Kaydeder | SGC- kodu verir, denetim izine yazar |
| 4 | Kullanıcı | Süreç haritası sekmesini açar | Aktif ve üst süreci olmayan süreçleri yönetim, ana ve destek bantlarına dizer. Her kartta kategori, risk, kontrol, doküman, BİA, tedarikçi ve girdi/çıktı etiketleri bulunur (SDV-İK-20) |
| 5 | Kullanıcı | İlişki diyagramı sekmesinde süzgeç seçer: Odak süreç, Kategori, Dış taraflar, Ekrana sığdır | Diyagramı istemcide katmanlı yerleşimle çizer. Girdi/çıktısı olmayan süreçleri ayrıca listeler |
| 6 | Kullanıcı | Sürece veya oka tıklar | Yan panelde girdileri ve çıktıları gösterir; Yönetici bu panelden "+ Girdi" ve "+ Çıktı" ekleyebilir |
| 7 | Yönetici | Geçersiz bağın Aktif işaretini kaldırır | Bağ haritadan ve süreç kartından çıkar; denetim izinde kalır. Bağ yeniden etkinleştirilirken uçtaki süreç aktif olmalıdır (SDV-İK-16a) |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| SDV-İK-13 | Kaynak ve hedeften en az biri süreç olmalıdır | Sistem engeller |
| SDV-İK-14 | Kaynak ve hedef aynı süreç olamaz | Sistem engeller |
| SDV-İK-15 | Süreç seçilmeyen uçta dış taraf adı zorunludur. Süreç seçilen uçtaki dış taraf adı ise kaydedilmez, silinir | Sistem engeller / otomatik yapar |
| SDV-İK-16 | Akan girdi/çıktının adı zorunludur | Sistem engeller |
| SDV-İK-16a | Yeni bağda, uç değişikliğinde ve pasif bağın yeniden etkinleştirilmesinde uçtaki süreç aktif olmalıdır (K-070) | Sistem engeller |
| SDV-İK-16b | Dış uç isteğe bağlı olarak firma ilişki türüne (müşteri, tedarikçi, düzenleyici vb.; `firm_relations` seçenekleri) ve firmaya bağlanır. Tür seçilmişse firmanın o türde sona ermemiş ilişkisi olmalıdır; dış taraf adı boşsa firmanın adı yazılır. Süreç seçilen uçta bu alanlar temizlenir (K-070) | Sistem engeller / otomatik yapar |
| SDV-İK-16c | Bağ isteğe bağlı olarak bir dokümana (form, kayıt) bağlanır. Doküman modülü kapalıysa seçilemez; yeni seçimde arşivdeki veya imha edilmiş doküman seçilemez. Alan yabancı anahtar değildir, kural denetler (K-070) | Sistem engeller |
| SDV-İK-17 | Aynı uçlar arasında aynı ad bir kez tanımlanır. Karşılaştırmada büyük/küçük harf ve Türkçe karakter farkı gözetilmez; pasif kayıtlar da hesaba katılır. Çakışan kayıt pasifse ileti bunu kodla belirtir ve kaydın yeniden etkinleştirilmesini önerir; bağın geçmişi tek kayıtta kalır (K-057) | Sistem engeller |
| SDV-İK-18 | Tür şunlardan biridir: Bilgi / kayıt, Talep / tetikleyici, Doküman / rapor, Hizmet / ürün, Karar / onay. Varsayılan Bilgi / kayıttır | Sistem engeller |
| SDV-İK-19 | Pasif bağ ve ucunda pasif süreç bulunan bağ haritaya ve süreç kartına girmez | Sistem otomatik yapar |
| SDV-İK-20 | Bantlardaki her süreç kartı şu sayıları taşır: açık ve işlemdeki riskler (yüksek ve kritik olanlar ayrıca), kontroller (son icrası başarısız olanlar ayrıca), yürürlükteki dokümanlar, arşivde olmayan son BİA, tedarikçi ve girdi/çıktı sayısı. BİA'sı olmayan ana süreç "BİA yok" ile işaretlenir | Sistem uyarır / işaretler |
| SDV-İK-21 | Diyagram şu yöntemle çizilir. Döngüler Eades–Lin–Smyth sıralamasıyla kırılır; dış taraftan beslenen süreç öne alınır. Geriye giden bağ "geri besleme" olarak alttan kesikli çizilir. Katmanlar en uzun yola göre kurulur, sıralama ağırlık merkezine göre yapılır. Dış kaynaklar solda, dış hedefler sağda yer alır | Sistem otomatik yapar (istemcide) |
| SDV-İK-22 | Kapalı modülün (`grc`, `documents`, `continuity`) sayıları haritada sıfır veya boş gelir | Sistem otomatik yapar |

### Kabuller

- `SDV-KB-05` Girdi/çıktı yapılandırılmış kayıttır. Sürecin eski serbest metin girdi/çıktı alanları "Diğer girdiler / Diğer çıktılar" adıyla korunur (K-039).
- `SDV-KB-06` Dış taraf serbest metin addır; isteğe bağlı olarak firma ilişki türüne ve firmaya bağlanır (K-070). Diyagramda büyük/küçük harf farkı gözetilmeden aynı ad tek düğüm olarak çizilir.
- `SDV-KB-07` Diyagram yeni bir bağımlılık kullanmadan istemcide hesaplanır (K-039).
- `SDV-KB-08` Bağ silinmez, pasifleştirilir. Değişiklikler denetim izinde kalır (K-039).

### Varsayımlar

- `SDV-V-04` Süreç ve bağ sayısı, tarayıcıda okunabilir bir diyagram çizilmesine izin verecek düzeydedir (onlarca süreç). Geçersizse: yüzlerce düğümde katmanlı diyagram okunamaz hâle gelir ve odak ile kategori süzgeci zorunlu çalışma yolu olur.
- `SDV-V-05` Dış taraf adları tutarlı yazılır. Geçersizse: "Müşteri" ile "Müşteriler" ayrı düğümler olur ve SIPOC dağınık görünür.

### İstisnalar ve hata durumları

- "Kaynak veya hedeften en az biri süreç olmalı"; "Kaynak ve hedef aynı süreç olamaz"; "Kaynak süreç seçin veya dış kaynağı yazın (ör. Müşteri, Tedarikçi)"; "Hedef süreç seçin veya dış hedefi yazın (ör. Müşteri, Düzenleyici kurum)".
- "Kaynak süreç pasif (SRC-0012 …); pasif sürece bağ tanımlanmaz, haritada görünmez. Aktif bir süreç seçin"; "Kaynak firma bulunamadı"; "Hedef firma … için etkin «Düzenleyici» ilişkisi yok; Firma 360'tan ilişkiyi ekleyin veya taraf türünü değiştirin"; "Doküman modülü açık değil; bağa doküman seçilemez"; "FR-OLY-002 arşivde; yürürlükteki veya hazırlanan bir doküman seçin".
- "Akan girdi/çıktının adını yazın (ör. Değişiklik talebi)"; "Aynı uçlar arasında bu ad zaten tanımlı (SGC-0007)". Çakışan kayıt pasifse: "Aynı uçlar arasında bu ad pasif bir kayıtta tanımlı (SGC-0007); yeni kayıt açmak yerine o kaydı açıp Aktif işaretini yeniden verin".
- Hiç bağ yoksa diyagram yerine "Süreçler arası girdi/çıktı tanımlı değil" görünür. Süzgeç sonucu boşsa "Bu seçimde gösterilecek bağ yok" görünür.

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Süreç Girdi ve Çıktıları (`tdr_process_flows`) | Süreçler arası bağ | Kaynak süreç / Dış kaynak (türü ve firması), Akan girdi/çıktı, Tür (`kind`), Hedef süreç / Dış hedef (türü ve firması), Açıklama, Bağlı doküman (`document_id`), Aktif | Değişir / SGC- |

### Kontroller, izlenebilirlik ve raporlama

- Bağın açılışı, düzenlenmesi ve pasifleştirilmesi denetim izine yazılır.
- İlişki diyagramı "Girdi/çıktısı tanımlanmamış N süreç" uyarısını gösterir. Bantlardaki kartlar riski, başarısız kontrolü ve eksik BİA'yı renklendirir.
- Diyagramın altındaki tablo aynı bağları liste olarak verir (Kaynak, Girdi / çıktı, Tür, Hedef).

### Diğer süreçlerle bağ ve entegrasyon

Harita kartındaki sayılar risk (Bölüm 04), kontrol (Bölüm 05), doküman (8.3–8.6) ve BİA (Bölüm 07) kayıtlarından okunur. Ekrandan yazma yapılmaz. Bağlar MCP anahtarına salt okunur açıktır.

### Açık noktalar ve öneriler

- `SDV-AN-06` **[Eksik]** Bağ kaydedilirken uçtaki sürecin aktif olup olmadığına bakılmaz. Pasif sürece bağ tanımlanabilir ve bu bağ haritada hiç görünmez. Öneri: yeni bağda pasif süreç seçimini engellemek. **Giderildi (2026-12-09):** Yeni bağda, uç değişikliğinde ve pasif bağın yeniden etkinleştirilmesinde uçtaki süreç aktif olmalıdır; pasif süreç seçilirse kayıt reddedilir (K-070 md. 4). Test: `tests/test_bolum08_eksik.py` (AkisUclari).
- `SDV-AN-07` **[Eksik]** Dış taraf, firma kaydına (Bölüm 02) veya şirkete bağlanmaz. Öneri: dış tarafı isteğe bağlı olarak firma ilişki türüne (müşteri, tedarikçi, düzenleyici) bağlamak. **Giderildi (2026-12-09):** Dış uç isteğe bağlı olarak firma ilişki türüne ve firmaya bağlanır; firmanın o türde etkin ilişkisi aranır, ad boşsa firmadan gelir. Süreç kartı firmanın adını gösterir (K-070 md. 4). Test: `tests/test_bolum08_eksik.py` (AkisUclari).
- `SDV-AN-08` **[Eksik]** "Doküman / rapor" türündeki bir bağın hangi form veya kayıt dokümanına karşılık geldiği tutulmaz; SIPOC ile 8.6'daki doküman hiyerarşisi kopuk kalır. Öneri: bağa isteğe bağlı doküman alanı eklemek. **Giderildi (2026-12-09):** Bağa isteğe bağlı "Bağlı doküman" (form veya kayıt) alanı eklendi; arşivdeki doküman seçilmez, doküman modülü kapalıyken alan kullanılmaz. Süreç kartındaki girdi/çıktı satırı dokümanı gösterir (K-070 md. 4). Test: `tests/test_bolum08_eksik.py` (AkisUclari).
- `SDV-AN-09` **[Risk]** Tekillik kontrolü pasif kayıtları da sayar. Pasifleştirilmiş bir bağ aynı adla yeniden açılamaz ve iletide çakışan kaydın pasif olduğu yazmaz. Öneri: iletiye "pasif kaydı yeniden etkinleştirin" bilgisini eklemek. **Giderildi (2026-12-08):** Tekillik pasif kaydı saymaya devam eder; bağın geçmişi tek kayıtta kalır. Çakışan kayıt pasifse ileti kaydın kodunu verir ve yeni kayıt yerine o kaydın Aktif işaretinin yeniden verilmesini önerir (K-057). Test: `tests/test_bolum08_surec_dokuman.py` (SurecVeAkis).

## 8.3 Doküman oluşturma, tür–süreç kodlaması ve klasörleme

**Amaç.** Dokümanı tanımlayıcı bilgileriyle kaydetmek: tür, süreç, klasör, birim, sahip, kişiler, gizlilik, gözden geçirme ve saklama süresi. Kodu sunucuda tür ve süreç kısaltmasından üretmek, dokümanı önerilen klasöre yerleştirmek, taslak dosyayı bütünlük özetiyle saklamak.

**Kapsam.** Dahil: "+ Doküman" formu, kod önizlemesi, kodlama politikaları, klasör yapısı ve öneri kuralı, taslak dosya yükleme, Doküman Kütüphanesi'nin Klasörler ve Kodlama ve hiyerarşi sekmeleri. Hariç: onay (8.4), revizyon ve arşiv (8.5), hiyerarşi ve erişim (8.6).

**Dayanak.** ISO 9001:2015 md. 7.5.2 Oluşturma ve güncelleme; md. 7.5.3 Kontrol; K-017, K-020, K-040.

**Tetikleyiciler.** Yeni doküman şu noktalardan açılabilir: Doküman Kütüphanesi'ndeki "+ Doküman", klasör başlığındaki "+ Doküman", "Süreçlere göre" görünümündeki süreç kutusu, süreç kartı ve doküman kartının Hiyerarşi sekmesindeki "+ Alt doküman". Kurulumda klasör önerisi ve doküman politikaları yazılır.

**Girdiler / çıktılar.** Girdi: tür, süreç (kısaltmasıyla), üst doküman, kişiler, dosya veya referans bağlantısı. Çıktı: Taslak durumunda kodlu doküman, "Oluşturuldu" olayı, SHA-256 özetli taslak dosya.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Birim Kullanıcısı | Doküman açar, düzenler, dosya yükler. Dokümanın birimi veya sürecinin birimi kendi birimlerinden biri olmalıdır | Yazma seviyesi + birim kapsamı (`Resource.scope`) |
| Tedarikçi Yöneticisi | Bütün dokümanları açar ve düzenler | Yazma seviyesi (kapsam aranmaz) |
| Yönetici | Aynı yetkiler; ek olarak Doküman Klasörleri'ni ve kodlama kurallarını düzenler | Klasörler ve politikalar `write="admin"` |
| Denetçi, Görüntüleyici | Künyeyi ve listeleri okur | Okuma |
| MCP anahtarı | Doküman kaynaklarına erişemez | `machine` boş |
| Hazırlayan (kayıt düzeyi) | Dokümanı açan kişidir; alanı sistem yazar | Yetki vermez |
| Doküman sahibi (kayıt düzeyi, Sahip) | İçerikten ve gözden geçirmeden sorumludur (8.5) | Yetki vermez |

### Süreç akışı

```mermaid
flowchart TD
  A["Kullanıcı: + Doküman ile formu açar"] --> B["Kullanıcı: tür, süreç ve üst doküman seçer"]
  B --> C["Sistem: kod önizlemesi ve klasör önerisi verir, sıra tüketilmez"]
  C --> D["Kullanıcı: künyeyi tamamlar ve kaydeder"]
  D --> E{"Alan, klasör ve hiyerarşi kuralları uygun mu?"}
  E -->|Hayır| X["Sistem: kaydı reddeder"]
  E -->|Evet| F["Sistem: hazırlayanı yazar, klasör boşsa önerir, kodu verir"]
  F --> G{"Birim kapsamı uygun mu?"}
  G -->|Hayır| X
  G -->|Evet| H["Sistem: Taslak açar, Oluşturuldu olayını yazar"]
  H --> I["Hazırlayan: dosya yükler"]
  I --> J{"Taslakta tür veya süreç değişti mi?"}
  J -->|"Evet, hiç yayımlanmadı"| K["Sistem: yeni kod verir"]
  J -->|Hayır| L["Hazırlayan: onaya gönderir, bkz. 8.4"]
  K --> L
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Kullanıcı | "+ Doküman" formunu açar: Başlık, Doküman türü, Süreç, Üst doküman, Klasör, Sahip, Kontrol eden (atanan), Onaylayan (atanan), Birim, Gizlilik, Gözden geçirme periyodu (ay), Saklama süresi (yıl), Referans bağlantısı, Açıklama, Dış kaynaklı doküman (işaretlenirse Yayımlayan kuruluş, Kaynaktaki sürüm, Kaynak yayın tarihi) | Formda üst doküman seçenekleri türe göre süzülür. Arşivdeki dokümanlar seçenek olarak gelmez. Dış kaynak alanları yalnızca işaret verilince görünür |
| 2 | Sistem | Tür, süreç veya üst doküman değiştikçe "Kod önizlemesi: PR-OLY-004" gösterir ve klasör önerir | Önizleme sıra sayacını ilerletmez. Süreç kısaltması boşsa önerilen kısaltmayı kaydetmeden kullanır. Dış kaynaklı işaretliyse "Dış kaynaklı" klasör önerilir |
| 3 | Kullanıcı | Kaydeder | Alan kuralları (SDV-İK-31–34a), klasör (SDV-İK-28) ve hiyerarşi (8.6) denetlenir |
| 4 | Sistem | Hazırlayanı oturumdaki kullanıcı olarak yazar; klasör seçilmemişse önerilen klasörü atar; kodu verir | Süreç kısaltması boşsa türetip sürece yazar (SDV-İK-09). Kodu tür + süreç öneki sayacından alır |
| 5 | Sistem | Birim kapsamını denetler | Birim Kullanıcısı için doküman birimi veya sürecin birimi kendi birimleriyle kesişmelidir |
| 6 | Sistem | Taslak açar | "Oluşturuldu" olayını "Kod: …" notuyla yazar, denetim izine CREATE kaydı ekler |
| 7 | Hazırlayan | Dosya yükler (Dosya yükle) | Yalnızca Taslak durumunda ve kullanıcı oturumuyla yapılabilir. Dosya türü, imzası ve en çok 12 MB boyutu denetlenir. SHA-256 özeti hesaplanır, değişmez dosya kaydı açılır ve son yüklenen dosya taslak dosya olur |
| 8 | Hazırlayan | Hiç yayımlanmamış taslakta tür veya süreci değiştirir | Yeni kod verilir; eski numara boşta kalır |

**Önerilen klasör yapısı (kurulum önerisi, K-040).** Klasör tablosu boşsa kurulumda bir kez yazılır, sonra Yönetici düzenler. "Süreç dokümanları" klasörünün alt klasörleri, kurulum anındaki aktif ana süreç kategorileriyle birebir eşleşir ve her biri ilgili kategoriye bağlıdır.

| Sıra | Klasör | Yerleşen türler | Alt klasörler |
|---|---|---|---|
| 10 | Politikalar ve yönetim sistemi | Politika | — |
| 20 | Süreç dokümanları | Süreç tanımı, Prosedür, Talimat, İç standart, Rehber | Her aktif ana kategori için bir alt klasör (öneride 10 adet: Hizmet yönetim sistemi … Kurum süreçleri) |
| 30 | Formlar ve şablonlar | Form | — |
| 40 | Planlar | Plan | — |
| 50 | Sözleşme ve anlaşma metinleri | Sözleşme maddesi | — |
| 60 | Kayıtlar | Kayıt | — |
| 70 | Dış kaynaklı dokümanlar | Tür atanmamış; "Dış kaynaklı" işaretli klasördür, dış kaynaklı işaretli doküman buraya önerilir (K-070) | — |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| SDV-İK-23 | Doküman kodu sunucuda verilir. API ve arayüz kod kabul etmez | Sistem engeller |
| SDV-İK-24 | Kod biçimi `documents.code_format` politikasında tutulur: desen `{type}-{process}-{seq}`, 3 hane, süreçsiz dokümanda `GNL`. Desen `{type}` içermeli ve `{seq}` ile bitmelidir. Ayraç olarak - . / _ kullanılabilir, hane sayısı 2–6 olmalıdır | Politika parametresi (varsayılan yukarıdaki gibi, Yönetici değiştirir) |
| SDV-İK-25 | Tür kısaltmaları `documents.types` politikasında tutulur: Politika POL, Süreç tanımı SUR, Prosedür PR, Talimat TL, Form FR, Plan PL, İç standart STD, Rehber RH, Sözleşme maddesi SZ, Kayıt KY. Kısaltma 1–6 büyük Latin harf veya rakamdır ve türler arasında tekildir | Politika parametresi |
| SDV-İK-26 | Sıra numarası, tür + süreç öneki başına ilerler ve geri dönmez. Sayaç ilk kullanımda tablodaki en büyük numaradan devam eder | Sistem otomatik yapar |
| SDV-İK-27 | Hiç yayımlanmamış taslakta tür veya süreç değişirse yeni kod verilir. Yayımlanmış dokümanın kodu değişmez; süreç kısaltması sonradan değişse bile değişmez | Sistem otomatik yapar |
| SDV-İK-28 | Pasif klasör seçilemez | Sistem engeller |
| SDV-İK-29 | Klasör önerisi şöyle yapılır. Önce, sıraya göre türü kabul eden ilk aktif klasör bulunur. Süreç seçilmişse sürecin kategorisi ve onun üst kategorileri sırayla bu klasörün altındaki klasörlerin bağlı kategorileriyle karşılaştırılır; ilk eşleşen alt klasör seçilir. Eşleşme yoksa bulunan ilk klasör, türü kabul eden klasör de yoksa "klasörsüz" kalır. Dış kaynaklı doküman, varsa "Dış kaynaklı" işaretli ilk aktif klasöre önerilir (K-070). Kullanıcı öneriyi değiştirebilir | Sistem otomatik yapar |
| SDV-İK-30 | Klasör adı boş olamaz. Klasör kendisinin veya alt klasörünün altına taşınamaz. "Bu klasöre yerleşen türler" alanına yalnızca bilinen türler yazılabilir. Kendisinde veya alt klasörlerinde arşivde olmayan doküman bulunan klasör pasifleştirilemez (K-070) | Sistem engeller |
| SDV-İK-30a | Boş klasör pasifleşince alt klasörleri de pasifleşir (her biri denetim izine yazılır). Pasif üst klasörün altında klasör açılamaz veya etkinleştirilemez (K-070) | Sistem otomatik yapar / engeller |
| SDV-İK-30b | En az bir klasör süreç kategorisine bağlıysa, etkin klasörü olmayan etkin ana kategoriler Klasörler sekmesinde ("Klasör aç", Yönetici) ve sağlık kontrolünde listelenir. Klasör kendiliğinden açılmaz (K-070) | Sistem uyarır |
| SDV-İK-31 | Gözden geçirme periyodu 1–60 ay (varsayılan 12), saklama süresi 0–100 yıl olmalıdır. Kayıt türündeki dokümanda saklama süresi zorunludur | Sistem engeller |
| SDV-İK-32 | Referans bağlantısı http:// veya https:// ile başlamalıdır | Sistem engeller |
| SDV-İK-33 | Gizlilik şunlardan biridir: Herkese açık, Kurum içi (varsayılan), Gizli, Kısıtlı | Sistem engeller |
| SDV-İK-34 | Birim Kullanıcısı yalnızca, dokümanın birimi veya sürecinin birimi kendi birimlerinden biri olan dokümanı açar ve değiştirir. İkisi de boşsa açamaz | Sistem engeller |
| SDV-İK-34a | Dış kaynaklı işaretli dokümanda yayımlayan kuruluş zorunludur; kaynak yayın tarihi ileri bir tarih olamaz. Kaynak bilgisi (yayımlayan, sürüm, tarih) yayımlanmış dokümanda künye düzenlemesiyle değişmez, yeni revizyonla değişir (K-070) | Sistem engeller |
| SDV-İK-35 | Dosya yalnızca Taslak dokümana ve kullanıcı oturumuyla yüklenir. Her yükleme değişmez bir dosya ve içerik kaydı açar | Sistem engeller / otomatik yapar |

### Kabuller

- `SDV-KB-09` Kod biçimi `{tür}-{süreç}-{sıra}` şeklindedir (ör. PR-OLY-001). K-017 korunur: kod sunucuda, `custom_code` kancasıyla üretilir (K-040). Önceki modelden kalan DOK- kodları göçte yenilenmez.
- `SDV-KB-10` Klasör yapısı yalnızca kurulum önerisidir. "Süreç dokümanları" alt klasörleri süreç kategorileriyle paralel kurulur (K-040). Sonradan eklenen kategori için alt klasör otomatik açılmaz; klasörü olmayan ana kategori listelenir ve Yönetici açar (K-070).
- `SDV-KB-11` Dosya içeriği veritabanında, değişmez kayıt olarak ve SHA-256 özetiyle saklanır (K-020).
- `SDV-KB-12` "Dış kaynaklı dokümanlar" klasörü hiçbir türe bağlı değildir. Dış kaynak ayrı bir tür değil, dokümandaki işarettir; dış kaynaklı işaretli doküman bu klasöre önerilir (K-070).

### Varsayımlar

- `SDV-V-06` Süreç kısaltmaları ilk dokümandan önce Yönetici tarafından kurumun yerleşik kısaltmalarıyla tanımlanır. Geçersizse: addan türetilen kısaltma (ör. OLY) yayımlanmış kodlara kalıcı olarak girer. Sonradan yapılan değişiklik yalnızca yeni dokümanları etkiler ve aynı süreç için iki kod ailesi oluşur.
- `SDV-V-07` Bir doküman sürümü tek bir dosya (veya tek bir bağlantı) ile temsil edilir. Geçersizse: çok dosyalı dokümanlarda yalnızca son yüklenen dosya revizyona girer, ekler revizyon dışında kalır.
- `SDV-V-08` Doküman hacmi dosyaların veritabanında saklanmasına uygundur. Geçersizse: veritabanı büyür; yedekleme ve veri taşıma (K-037) süreleri uzar.

### İstisnalar ve hata durumları

- "Gözden geçirme periyodu 1–60 ay olmalı"; "Saklama süresi 0–100 yıl olmalı"; "Kayıt türündeki dokümanda saklama süresi gerekli (ISO 9001 7.5.3.2)".
- "Referans bağlantısı http:// veya https:// ile başlamalı"; "Seçilen klasör pasif; başka bir klasör seçin".
- "Klasör adı boş olamaz"; "Klasör kendisinin veya alt klasörünün altına taşınamaz"; "Bilinmeyen doküman türü: …"; "Klasörde veya alt klasörlerinde 3 doküman var; pasifleştirmeden önce başka klasöre taşıyın"; "Üst klasör pasif (KLS-0002 …); önce üst klasörü etkinleştirin veya başka bir üst klasör seçin"; "issuer: Dış kaynaklı dokümanda yayımlayan kuruluşu yazın (ör. ISO, BDDK, müşteri adı)"; "source_date: Kaynak yayın tarihi ileri bir tarih olamaz"; "Yalnızca kendi biriminizin kayıtlarını değiştirebilirsiniz" (Birim Kullanıcısı, kapsam dışı).
- "Dosya yalnızca taslak dokümana yüklenir; yeni revizyon başlatın"; "Dosya türüne izin verilmiyor…"; "Dosya boyutu 1 bayt – 12 MB arasında olmalı"; "PDF dosya imzası doğrulanamadı".
- Kodlama politikası ihlalleri: "Kod biçimi {type} içermeli ve {seq} ile bitmeli…"; "{kısaltma} kısaltması iki türde kullanılıyor (…)". Önizleme ile kesin kod, araya başka bir kayıt girerse farklı olabilir. Arayüz bunu "Kesin kod kaydedilince verilir" uyarısıyla bildirir.

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Dokümanlar (`tdr_documents`) | Doküman künyesi ve durumu | Başlık, Doküman türü (`category`), Süreç, Klasör, Üst doküman, Birim, Sahip, Hazırlayan, Kontrol eden (atanan), Onaylayan (atanan), Gizlilik, Gözden geçirme periyodu, Saklama süresi, Referans bağlantısı, Durum, Taslak dosya, Dış kaynaklı (`external`), Yayımlayan kuruluş (`issuer`), Kaynaktaki sürüm, Kaynak yayın tarihi | Değişir (kurallı) / `{tür}-{süreç}-{sıra}` |
| Doküman Klasörleri (`tdr_document_folders`) | Klasör ağacı | Ad, Üst klasör, Süreç kategorisi, Bu klasöre yerleşen türler, Dış kaynaklı (`external`), Sıra, Aktif | Değişir / KLS- |
| Doküman Dosyaları (`tdr_document_files`) ve içerik (`tdr_document_blobs`) | Yüklenen dosya | Dosya adı, boyut, tür, SHA-256, yükleyen, zaman | Değişmez |
| Politika Parametreleri (`tdr_policies`) | Kodlama kuralları | `documents.code_format`, `documents.types`, `documents.check_step`, `documents.protected_levels`, `documents.archive_retention_years`. Kodlama ve hiyerarşi → Kuralları düzenle penceresi beşini tek işlemde kaydeder (`POST /documents-rules`, K-057) | Değişir |

### Kontroller, izlenebilirlik ve raporlama

- Açılış, düzenleme (CREATE, UPDATE) ve dosya yükleme (UPLOAD; dosya kimliği ve SHA-256 ile) denetim izine yazılır. "Oluşturuldu" olayı Doküman Geçmişi'ne girer.
- Kodlama ve hiyerarşi sekmesi şunları gösterir: kod biçimi, tür kısaltmaları, örnek kodlar, tür başına doküman sayısı, süreç kısaltmaları tablosu.
- Klasörler sekmesinde klasör başına doküman sayısı (alt klasörler dahil) ve "Klasörsüz" düğümü yer alır. Klasörü olmayan ana süreç kategorileri sekmenin üstünde ve GRC Sağlık Kontrolü'nde "Doküman klasörü olmayan ana süreç kategorileri" (düşük) maddesinde listelenir (K-070).
- Dış kaynaklı doküman kartında "Dış kaynaklı" etiketi ve kaynak bilgisi (yayımlayan, sürüm, tarih) görünür.

### Diğer süreçlerle bağ ve entegrasyon

Doküman, sürecin kısaltmasını ve kategorisini 8.1'den alır. Plan ve BİA gibi kayıtlar dokümana bağlanabilir (Bölüm 07); veri kritiklik seviyesi tanımlarının dayanak dokümanı da bu kayıtlardan seçilir (Bölüm 09). Dokümana MCP veya içe aktarım yoluyla yazılamaz.

### Açık noktalar ve öneriler

- `SDV-AN-10` **[Eksik]** "Dış kaynaklı dokümanlar" klasörünün açıklaması kaynağın ve geçerli sürümün izlendiğini söyler. Ancak dış kaynaklı doküman için ayrı bir tür, kaynak kuruluş veya kaynak sürüm alanı yoktur; klasöre otomatik yerleşim de yapılmaz. Öneri: "dış kaynaklı" türü veya işareti ile yayımlayan kuruluş ve sürüm alanları eklemek. **Giderildi (2026-12-09):** Dokümana "Dış kaynaklı" işareti ile yayımlayan kuruluş (zorunlu), kaynaktaki sürüm ve kaynak yayın tarihi eklendi; klasörde de "Dış kaynaklı" işareti var ve işaretli doküman bu klasöre önerilir. Kaynak bilgisi yayımlanmış dokümanda yeni revizyonla değişir (K-070 md. 5). Test: `tests/test_bolum08_eksik.py` (DisKaynakliVeKlasor).
- `SDV-AN-11` **[Eksik]** Klasör pasifleştirme denetimi yalnızca klasörün kendi dokümanlarına bakar, alt klasörlerdekileri saymaz. Üst klasör pasifleşince alt klasörler ve onlardaki dokümanlar aktif kalır, öneri kuralı da kökü bulamayabilir. Öneri: denetime alt klasörleri de katmak. **Giderildi (2026-12-09):** Pasifleştirme denetimi alt klasörlerdeki dokümanları da sayar; boş klasör alt klasörleriyle birlikte pasifleşir ve pasif üst klasörün altında klasör açılmaz (K-070 md. 6). Test: `tests/test_bolum08_eksik.py` (DisKaynakliVeKlasor).
- `SDV-AN-12` **[Eksik]** Yeni bir ana süreç kategorisi eklendiğinde "Süreç dokümanları" altında karşılık gelen klasör açılmaz; öneri kök klasöre düşer. Öneri: kategori eklenirken klasör önermek veya sağlık kontrolüne bir madde eklemek. **Giderildi (2026-12-09):** Klasörleri kategorilere bağlayan kurumda, klasörü olmayan etkin ana kategoriler Klasörler sekmesinde "Klasör aç" düğmesiyle ve sağlık kontrolünde listelenir. Klasör kendiliğinden açılmaz; Yönetici açar (K-070 md. 6). Test: `tests/test_bolum08_eksik.py` (DisKaynakliVeKlasor).
- `SDV-AN-13` **[Risk]** Kodlama kuralları arayüzden birden çok ayrı politika güncellemesiyle kaydedilir. Biri başarısız olursa öncekiler kaydedilmiş kalır. Öneri: kuralları tek bir işlemde kaydeden uç nokta. **Giderildi (2026-12-08):** "Kuralları düzenle" penceresi beş doküman politikasını tek işlemde kaydeden `POST /documents-rules` ucunu kullanır. Değerlerin hepsi önce doğrulanır; biri geçersizse hiçbiri yazılmaz (400, ileti politika koduyla başlar). Yalnızca değişen değerler yazılır ve denetim izine girer; yetki politika yazma yetkisidir (Yönetici, kullanıcı oturumu) (K-057). Test: `tests/test_bolum08_surec_dokuman.py` (KodlamaKurallari).

## 8.4 Doküman onay akışı (hazırlayan – kontrol eden – onaylayan; dört göz; değişmez revizyon)

**Amaç.** Doküman yayımlanmadan önce yeterlilik ve uygunluk açısından ayrı kişilerce kontrol edilip onaylansın. Her yayın değişmez bir revizyon kaydı bıraksın.

**Kapsam.** Dahil: Kontrole gönder / Onaya gönder, "Kontrol edildi, onaya gönder", "İade et", "Onayla ve yayımla"; kişi ayrılığı kuralları; revizyon kaydı; bildirim ve İşlerim; Doküman Kütüphanesi → Onay akışı sekmesi. Hariç: revizyon başlatma, gözden geçirme ve arşiv (8.5).

**Dayanak.** ISO 9001:2015 md. 7.5.2 Oluşturma ve güncelleme; md. 7.5.3 Kontrol; K-020, K-040.

**Tetikleyiciler.** Hazırlayanın göndermesi. Kontrol edenin ve onaylayanın işlemi. Bildirim (`document.review`) ve İşlerim maddeleri işin sıradaki kişiye geçtiğini haber verir. Takvim: hedef bekleme süresi (`documents.flow_days`) aşılınca günlük hatırlatma `document.overdue` bildirimi gönderir (K-070).

**Girdiler / çıktılar.** Girdi: taslak dosya veya referans bağlantısı, değişiklik özeti, atanmış kişiler. Çıktı: Yayımlandı durumu, "Rev. n" revizyon kaydı, yürürlük tarihi, sonraki gözden geçirme tarihi, geçmiş olayları, bildirimler.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Hazırlayan (kayıt düzeyi) | Değişiklik özetiyle gönderir; iade edilen dokümanı düzeltir | Yazma seviyesi + birim kapsamı (gönderimde denetlenir) |
| Kontrol eden (kayıt düzeyi, `reviewer`) | İçeriği doğrular veya iade eder | Atanmış kişi olmalıdır. Atamada etkin kullanıcı (K-050) ve yazma seviyesinde rol (Birim Kullanıcısı, Tedarikçi Yöneticisi, Yönetici) aranır (K-070); birim kapsamı aranmaz |
| Onaylayan (kayıt düzeyi, `approver`) | Yayımlar veya iade eder; okundu beyanı istenmiş dokümanda beyanın yenilenip yenilenmeyeceğini seçer (8.6) | Atanmış kişi olmalıdır. Atamada etkin kullanıcı ve yazma seviyesinde rol aranır (K-070) |
| Yönetici | Atanmış kontrol eden veya onaylayan yerine kontrol ve onay yapabilir; hazırlayan ya da kontrol eden kendisiyse yapamaz | ADMIN |
| Tedarikçi Yöneticisi | Onaylayan atanmamış dokümanı onaylar; Onayda durumundaki dokümanı iade edebilir | Yönetim seviyesi (`manage`) |
| Denetçi, Görüntüleyici, Uyum Sorumlusu | Akışı izler; kontrol eden veya onaylayan olarak atanamaz (K-070) | Okuma |

### Süreç akışı

```mermaid
flowchart TD
  A["Hazırlayan: dosya yükler veya referans bağlantısı girer"] --> B["Hazırlayan: değişiklik özetiyle gönderir"]
  B --> C{"Özet, dosya veya bağlantı ve kişi kuralları uygun mu?"}
  C -->|Hayır| X["Sistem: gönderimi reddeder"]
  C -->|Evet| D{"Kontrol eden atanmış mı?"}
  D -->|Evet| E["Sistem: Kontrolde durumuna alır, kontrol edene bildirir"]
  D -->|Hayır| F["Sistem: Onayda durumuna alır, onaylayana bildirir"]
  E --> G{"Kontrol eden: içerik uygun mu?"}
  G -->|Hayır| R["Kontrol eden: gerekçeyle iade eder"]
  G -->|Evet| H["Kontrol eden: Kontrol edildi, onaya gönderir"]
  H --> F
  F --> I{"Onaylayan: yayımlanabilir mi?"}
  I -->|Hayır| R2["Onaylayan: gerekçeyle iade eder"]
  I -->|Evet| J["Onaylayan: Onayla ve yayımla"]
  J --> K["Sistem: değişmez revizyonu yazar, tarihleri atar, hazırlayana bildirir"]
  R --> T["Sistem: Taslak durumuna döndürür, hazırlayana bildirir"]
  R2 --> T
  E -.-> O["Sistem: hedef süre aşılırsa bekleyen kişiye ve hazırlayana bir kez bildirir"]
  F -.-> O
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Hazırlayan | "Kontrole gönder" ya da kontrol adımı kapalıysa "Onaya gönder" der ve Değişiklik özeti yazar | Kullanıcı oturumu ve birim kapsamı denetlenir. Özet zorunludur. Taslak dosya veya referans bağlantısı bulunmalıdır. Kişi kuralları uygulanır (SDV-İK-38–39) |
| 2 | Sistem | Durumu belirler | Kontrol eden atanmışsa Kontrolde, değilse Onayda. Özet bekleyen değişiklik olarak saklanır, önceki kontrol bilgisi silinir. Bekleme başlangıcı (`flow_since`) yazılır. "Gönderildi" olayı yazılır, sıradaki kişiye bildirim gider |
| 3 | Kontrol eden | "Kontrol edildi, onaya gönder" der; not isteğe bağlıdır | Kontrol eden hazırlayan olamaz; işlemi atanmış kontrol eden veya Yönetici yapar. Gerçekleşen kontrol eden ve kontrol zamanı yazılır. Durum Onayda olur, bekleme başlangıcı yenilenir, "Kontrol edildi" olayı yazılır, onaylayana bildirim gider |
| 4 | Kontrol eden veya onaylayan | "İade et" der; gerekçe zorunludur | Doküman Taslak durumuna döner, kontrol bilgisi silinir, "İade edildi" olayı yazılır, hazırlayana bildirim gider |
| 5 | Onaylayan | "Onayla ve yayımla" der | Kişi kuralları uygulanır (SDV-İK-41). Revizyon numarası bir artar, değişmez revizyon kaydı yazılır (SDV-İK-43) |
| 6 | Sistem | Dokümanı yayımlar | Durum Yayımlandı olur. Sürüm "Rev. n" olarak, yürürlük ve onay tarihi bugün olarak, sonraki gözden geçirme tarihi bugün + periyot olarak yazılır. Bekleyen değişiklik ve revizyon nedeni temizlenir. "Onaylandı ve yayımlandı" olayı yazılır, hazırlayana bildirim gider. Önceki revizyon için okundu beyanı kampanyası yürütülmüşse SDV-İK-70a uygulanır |
| 7 | Sistem | Akış hedef süresini izler | Hedef tarih = bekleme başlangıcı + `documents.flow_days` (Kontrolde / Onayda). Hedef İşlerim'deki kontrol ve onay maddelerinin tarihidir; aşılınca bekleyen kişiye (Onayda ve onaylayan yoksa yönetim seviyesine) ve hazırlayana adım başına bir kez bildirim gider, doküman sağlık kontrolüne düşer (SDV-İK-47a) |
| 8 | Sahip veya yazma yetkilisi | Akıştaki dokümanda Düzenle ile kontrol eden veya onaylayanı değiştirir | Rol denetimi ve dört göz kuralları yeniden uygulanır; yeni kişiye bildirim gider (SDV-İK-39a) |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
  state "Taslak" as draft
  state "Kontrolde" as in_check
  state "Onayda" as in_review
  state "Yayımlandı" as published
  state "Arşivde" as archived
  [*] --> draft : Oluşturuldu
  draft --> in_check : Gönder, kontrol eden atanmış
  draft --> in_review : Gönder, kontrol eden yok
  in_check --> in_review : Kontrol edildi
  in_check --> draft : İade
  in_review --> published : Onayla ve yayımla
  in_review --> draft : İade
  published --> draft : Yeni revizyon, bkz. 8.5
  draft --> archived : Arşivle
  in_check --> archived : Arşivle
  in_review --> archived : Arşivle
  published --> archived : Arşivle
  archived --> [*]
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Taslak (`draft`) | Hazırlanıyor veya iade edildi. Daha önce yayımlanmışsa son revizyon yürürlükte kalır | Hazırlayan gönderir | Özet zorunlu; dosya veya bağlantı gerekli; kişi kuralları |
| Kontrolde (`in_check`) | Kontrol edenin doğrulamasını bekler | Atanmış kontrol eden veya Yönetici | Hazırlayan kontrol edemez; iadede gerekçe zorunlu |
| Onayda (`in_review`) | Onay bekler | Atanmış onaylayan veya Yönetici. Onaylayan atanmamışsa Tedarikçi Yöneticisi veya Yönetici | Hazırlayan ve gerçekleşen kontrol eden onaylayamaz |
| Yayımlandı (`published`; eski `active` de böyle gösterilir) | Yürürlükte | Revizyon ve gözden geçirme 8.5'te | Yalnızca künye alanları değişir (SDV-İK-46) |
| Arşivde (`archived`; eski `obsolete`/`retired` "Geçersiz (arşiv)") | Yürürlükten kalkmış | Tedarikçi Yöneticisi veya Yönetici (8.5) | Değişmez |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| SDV-İK-36 | Gönderim için Değişiklik özeti zorunludur (en çok 2000 karakter saklanır). Taslak dosya veya referans bağlantısı da bulunmalıdır | Sistem engeller |
| SDV-İK-37 | Kontrol eden atanmamış doküman gönderilemez. Bu kural `documents.check_step` açıkken geçerlidir | Politika parametresi (`documents.check_step`, varsayılan true, Yönetici değiştirir) |
| SDV-İK-38 | Kontrol eden atanmışsa doküman, kontrol adımı politikayla kapatılmış olsa bile önce Kontrolde durumuna gider. Doğrudan Onayda'ya yalnızca kontrol eden atanmamışsa geçer | Sistem otomatik yapar |
| SDV-İK-39 | Gönderimde üç koşul aranır: kontrol eden ≠ hazırlayan, onaylayan ≠ hazırlayan, kontrol eden ≠ onaylayan. Karşılaştırma kullanıcı adı veya tekil görünen adla yapılır | Sistem engeller |
| SDV-İK-39a | Kontrol eden ve onaylayan atanırken etkin platform kullanıcısı (K-050) ve yerel veya kurumsal oturumda yazma seviyesinde rol (Birim Kullanıcısı, Tedarikçi Yöneticisi, Yönetici) taşımalıdır. Kontrolde veya Onayda olan dokümanda kişi değişirse SDV-İK-39 yeniden uygulanır, Kontrolde iken kontrol eden boşaltılamaz, kontrol edilmiş dokümanda kontrol eden onaylayan olamaz; yeni kişiye `document.review` bildirimi gider (K-070) | Sistem engeller / bildirir |
| SDV-İK-40 | Kontrol işlemini yalnızca atanmış kontrol eden veya Yönetici yapar; hazırlayan kendi dokümanını kontrol edemez. Kontrol notu isteğe bağlıdır | Sistem engeller |
| SDV-İK-41 | Onayda dört koşul aranır. Hazırlayan onaylayamaz. Gerçekleşen kontrol eden onaylayamaz. Onaylayan atanmışsa yalnızca o kişi veya Yönetici onaylar. Onaylayan atanmamışsa Tedarikçi Yöneticisi veya Yönetici onaylar | Sistem engeller |
| SDV-İK-42 | İade gerekçesi zorunludur. Kontrolde durumundaki dokümanı kontrol yetkisi olan kişi, Onayda durumundaki dokümanı atanmış onaylayan, Tedarikçi Yöneticisi veya Yönetici iade eder | Sistem engeller |
| SDV-İK-43 | Her onay değişmez bir revizyon kaydı yazar. Kayıtta şunlar bulunur: revizyon numarası; değişiklik özeti (boşsa "İlk yayın"); hazırlayan; kontrol eden ve kontrol zamanı; onaylayan ve onay zamanı; yürürlük tarihi; dosya adı ve SHA-256; revizyon nedeni. Neden ilk revizyonda "İlk yayın", sonrakilerde başlatılan neden, başlatılmamışsa "Diğer" olur | Sistem otomatik yapar |
| SDV-İK-44 | Sonraki gözden geçirme tarihi = onay günü + periyot × 30,44 gün | Sistem otomatik yapar |
| SDV-İK-45 | Geçişler yalnızca kullanıcı oturumuyla yapılır. Her geçiş değişmez bir olay ve bir denetim izi kaydı bırakır (SUBMIT, CHECK, APPROVE, REJECT) | Sistem engeller / otomatik yapar |
| SDV-İK-46 | Yayımlanmış veya akıştaki dokümanda yalnızca künye alanları değişir: Sahip, Kontrol eden, Onaylayan, Süreç, Birim, Gizlilik, Gözden geçirme periyodu, Saklama süresi, Referans bağlantısı, Klasör, Üst doküman, Açıklama. Başlık ve tür değişmez | Sistem engeller |
| SDV-İK-47 | Bildirimler sıradaki kişiye gider (kontrol eden, onaylayan, hazırlayan). İşlemi yapan kişiye kendi işlemi için bildirim gitmez. Olay türü "Doküman kontrol / onay bekliyor, yayımlandı veya iade edildi"dir | Sistem otomatik yapar |
| SDV-İK-47a | Kontrolde ve Onayda bekleme için hedef süre `documents.flow_days` politikasındadır (`in_check`, `in_review`; 1–90 gün, varsayılan 5 ve 5). Hedefi aşan doküman Onay akışı sekmesinde "gecikti", kartta "Akış hedefi geçti" ile işaretlenir; günlük hatırlatma adım başına bir kez `document.overdue` bildirimi gönderir; "Onay akışında hedef süreyi aşan dokümanlar" sağlık maddesi (orta) listeler (K-070) | Politika parametresi / sistem uyarır |

### Kabuller

- `SDV-KB-13` Hazırlayan, kontrol eden ve onaylayan üç ayrı kişidir. Kontrol adımı politikayla kapatılabilir (K-040).
- `SDV-KB-14` Onaylayan atanmak zorunda değildir. Atanmamışsa onay yetkisi yönetim seviyesindedir (Tedarikçi Yöneticisi, Yönetici).
- `SDV-KB-15` Yönetici, atanmış kişilerin yerine kontrol ve onay yapabilir. Kendi hazırladığı veya kontrol ettiği dokümanda bu yetkiyi kullanamaz.
- `SDV-KB-16` Revizyon kaydı değiştirilemez ve silinemez (`immutable=True`, tetikleyici). Yayımlanan revizyon geçerli olur, öncekiler geçmişte kalır (K-020).
- `SDV-KB-17` Kişi alanları K-050'den beri kullanıcı listesinden seçilir; kayıtta kullanıcı adı tutulur, eski kayıtlarda eşleşme kullanıcı adıyla ya da etkin kullanıcılarda tekil görünen adla yapılır.

### Varsayımlar

- `SDV-V-09` Atanan kontrol eden ve onaylayan, akış boyunca rolünü korur. K-070 ile rol atamada denetlenir. Geçersizse (kişinin rolü atamadan sonra düşürülürse): kişi işlem yapamaz ("Bu işlem için yetkiniz yok"), doküman hedef süreyi aşınca bildirim ve sağlık kontrolüyle görünür ve kişi değiştirilerek ilerler.
- `SDV-V-10` Görünen adlar kurumda tekildir. Geçersizse: ad eşleşmesi kullanıcı adına çevrilemez, görev ayrılığı denetimi düz metin karşılaştırmasına düşer. Bu durumda aynı kişi farklı, farklı kişiler aynı sayılabilir.
- `SDV-V-11` E-posta veya Teams bildirimi yapılandırılmıştır (Bölüm 01). Geçersizse: bekleyen iş yalnızca İşlerim'de ve günlük özette görünür, onay süreleri uzar.

### İstisnalar ve hata durumları

- "Bu durumda bu işlem yapılamaz" (geçersiz durum geçişi); "Değişiklik özetini yazın (ne değişti, neden)"; "Göndermeden önce dosya yükleyin veya referans bağlantısı girin".
- "Kontrol eden atanmamış: dokümanı düzenleyip kontrol edecek kişiyi seçin"; "Kontrol eden, hazırlayandan farklı bir kişi olmalı"; "Onaylayan, hazırlayandan farklı bir kişi olmalı"; "Kontrol eden ile onaylayan farklı kişiler olmalı (hazırlayan – kontrol eden – onaylayan)".
- "Hazırlayan kendi dokümanını kontrol edemez"; "Bu dokümanı atanmış kontrol eden (…) veya Yönetici kontrol eder"; "Hazırlayan kendi dokümanını onaylayamaz (dört göz)"; "Dokümanı kontrol eden kişi onaylayamaz; onay başka bir kişidedir"; "Bu dokümanı atanmış onaylayan (…) veya Yönetici onaylar"; "Onay yetkiniz yok".
- Atama: "reviewer: Kontrol eden (…) en az Yazma yetkisi olan bir rol taşımalı (Birim Kullanıcısı, Tedarikçi Yöneticisi veya Yönetici); bu kişi akışta işlem yapamaz"; "reviewer: Kontrolde bekleyen dokümanın kontrol edeni boşaltılamaz; başka bir kişi seçin veya dokümanı iade edin"; "approver: Dokümanı kontrol eden kişi onaylayan olamaz; onay başka bir kişidedir".
- "İade gerekçesi gerekli"; "İade yetkiniz yok"; "Yayımlanmış veya onay akışındaki dokümanın içeriği değiştirilmez; yeni revizyon başlatın"; "Bu işlem yalnızca kullanıcı oturumuyla yapılabilir".

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Dokümanlar (`tdr_documents`) | Akış durumu | Durum, Bekleyen değişiklik özeti, Kontrol eden (gerçekleşen), Kontrol zamanı, Onaylayan, Onay tarihi, Yürürlük tarihi, Revizyon, Geçerli revizyon, Gözden geçirme tarihi, Akışta bekleme başlangıcı (`flow_since`) | Değişir (yalnızca geçiş uç noktası) |
| Doküman Revizyonları (`tdr_document_revisions`) | Yayımlanan her sürüm | Revizyon, Değişiklik özeti, Hazırlayan, Kontrol eden, Kontrol zamanı, Onaylayan, Onay zamanı, Yürürlük tarihi, dosya adı, SHA-256, Revizyon nedeni | Değişmez; (doküman, revizyon) tekil |
| Doküman Geçmişi (`tdr_document_events`) | Yaşam döngüsü olayları | Olay, Revizyon, işlemi yapan, Zaman, Not | Değişmez |

### Kontroller, izlenebilirlik ve raporlama

- Dört göz ve görev ayrılığı sunucuda uygulanır. Rol ve Yetki Matrisi'nin görev ayrılığı listesinde doküman satırı bulunur (K-035).
- Revizyon, olay ve dosya kayıtları değişmezdir (tetikleyiciyle korunur). Her geçiş denetim izine "önceki → yeni durum" ve notla yazılır.
- İşlerim'de "Kontrolünüzü bekleyen dokümanlar" ve "Onayınızı bekleyen dokümanlar" maddeleri yer alır; hazırlayan ve kontrol eden kendi dokümanını bu listelerde görmez. Maddelerin tarihi akışın hedef tarihidir; geçenler gecikmiş sayılır (K-070). Aynı maddeler günlük iş özetine de girer.
- Onay akışı sekmesinin sütun başlıkları hedef süreyi ("hedef N gün"), kartlar gecikmeyi gösterir. GRC Sağlık Kontrolü'nde "Onay akışında hedef süreyi aşan dokümanlar" maddesi bulunur (K-070).
- Doküman Kütüphanesi şunları gösterir: Hazırlıkta, Kontrolde ve Onayda sütunları ("Sizde" işareti), "Kontrolümü / onayımı bekleyen" sayısı. Doküman kartında yaşam döngüsü adımları (Hazırlayan, Kontrol eden, Onaylayan, Yayın) yer alır. Genel Bakış'ta "Yürürlükteki doküman" göstergesi bulunur.

### Diğer süreçlerle bağ ve entegrasyon

Bildirimler kuyruk üzerinden e-posta veya Teams kanalına gider (Bölüm 01). Okundu beyanı kampanyası yalnızca yayımlanmış dokümana açılır ve dokümanın geçerli revizyonunu kaydeder (8.6, Bölüm 05).

### Açık noktalar ve öneriler

- `SDV-AN-14` **[Risk]** Referans bağlantısı künye alanı sayıldığı için yayımlanmış dokümanda revizyon açılmadan değiştirilebilir. Revizyon kaydı bağlantıyı tutmaz. Dosyası olmayan, yalnızca bağlantıyla yayımlanmış bir dokümanda yürürlükteki içerik onaysız değişebilir. Öneri: bağlantıyı künye dışına almak veya revizyon kaydına yazmak. **Giderildi (2026-12-07):** Referans bağlantısı künye alanlarından çıkarıldı; yayımlanmış dokümanda yalnızca yeni revizyonla değişir. Revizyon kaydı bağlantıyı (`reference_url`) saklar ve Revizyonlar sekmesinde gösterir (K-048).
- `SDV-AN-15` **[Risk]** Son revizyon dosyasız (yalnızca bağlantıyla) yayımlandıysa doküman kartı, önceki revizyonun dosyasını "Yürürlükteki dosya" olarak gösterir. Öneri: yürürlükteki dosyayı yalnızca son revizyondan almak. **Giderildi (2026-12-07):** Yürürlükteki dosya yalnızca son revizyondan alınır; son revizyon yalnızca bağlantıyla yayımlandıysa kart **Yürürlükteki içerik** olarak o bağlantıyı gösterir (K-048).
- `SDV-AN-16` **[Eksik]** Kontrol eden ve onaylayan atanırken kişinin etkin bir kullanıcı olup olmadığı ve yazma yetkisi taşıyıp taşımadığı denetlenmez. Kişi kuralları yalnızca gönderimde uygulanır; akış sırasında künye düzenlemesiyle değişen kişiler yeniden denetlenmez. Öneri: kişiyi kullanıcı listesinden seçtirmek, rolünü denetlemek, akıştaki kişi değişikliğinde kuralları yeniden uygulamak. **Giderildi (2026-12-09):** Kontrol eden ve onaylayan kullanıcı listesinden seçilir (K-050) ve yazma seviyesinde rol taşımalıdır. Akıştaki dokümanda kişi değişince dört göz kuralları yeniden uygulanır ve yeni kişiye bildirim gider (K-070 md. 7). Test: `tests/test_bolum08_eksik.py` (KisiKurallari).
- `SDV-AN-17` **[Çelişki]** Kılavuz (24-dokuman-ve-cmdb) "kontrol adımı kapalıyken doküman doğrudan onaya gider" der. Kodda ise kontrol eden atanmışsa doküman politika kapalıyken de Kontrolde durumuna gider. Öneri: kılavuz metnini kodla uyumlu hâle getirmek. **Giderildi (2026-12-08):** Kod doğru: kontrol eden atanmışsa doküman `documents.check_step` kapalıyken de Kontrolde'ye gider; kapalıyken ve kontrol eden yoksa doğrudan onaya gider. Kılavuz bunu anlatır (K-061 md. 20).
- `SDV-AN-18` **[Çelişki]** Kılavuz yaşam döngüsünde "Yürürlükte" der, ekrandaki durum adı "Yayımlandı"dır. Kılavuz kural adlarında da ekrandan ayrılır ("dönemsel gözden geçirme" / ekranda "Periyodik gözden geçirme"). Rol matrisindeki görev ayrılığı satırı yalnızca "hazırlayan onaylayamaz" kuralını anar, kontrol eden kurallarını anmaz. Öneri: metinleri ekran adlarıyla hizalamak. **Giderildi (2026-12-08):** Kılavuz durum adını "Yayımlandı", kural adlarını ekrandaki gibi ("Periyodik gözden geçirme" vb.) kullanır; Rol ve Yetki Matrisi'ndeki doküman görev ayrılığı satırı hazırlayan, kontrol eden ve onaylayanın üç ayrı kişi olduğunu söyler (K-061 md. 20).
- `SDV-AN-19` **[Eksik]** Akış için hedef süre veya gecikme uyarısı yoktur. Kontrolde ya da Onayda bekleyen doküman yalnızca İşlerim'de görünür. Öneri: bekleme süresi politikası ve gecikme bildirimi. **Giderildi (2026-12-09):** Yeni politika `documents.flow_days` (varsayılan kontrolde 5, onayda 5 gün; kurum değiştirebilir). Hedefi aşan doküman İşlerim'de gecikmiş görünür, bekleyen kişiye ve hazırlayana bir kez `document.overdue` bildirimi gider ve sağlık kontrolüne düşer (K-070 md. 8). Test: `tests/test_bolum08_eksik.py` (AkisSuresi).

## 8.5 Gözden geçirme, revizyon ve arşiv (revizyon nedeni, yerine geçen doküman, saklama bitişi)

**Amaç.** Yayımlanmış dokümanın güncelliğini dönemsel gözden geçirmeyle sağlamak. Değişiklik gerekiyorsa gerekçeli yeni revizyon başlatmak. Kullanımdan kalkan dokümanı yerine geçen doküman ve saklama bitişiyle arşivlemek.

**Kapsam.** Dahil: "Gözden geçirildi", "Yeni revizyon başlat" (revizyon nedeni ve neden kaydı), "Arşivle" (gerekçe, yerine geçen doküman, saklama bitişi), saklama süresi dolan arşiv dokümanının dört gözlü imha veya süre uzatma kararı (K-070), Arşiv sekmesi, eski durumların göçü (göç 3 ve 4). Hariç: platform dışındaki nüshaların fiziksel imhası, okundu beyanı kampanyası (Bölüm 05).

**Dayanak.** ISO 9001:2015 md. 7.5.2 Oluşturma ve güncelleme; md. 7.5.3 Kontrol; K-040.

**Tetikleyiciler.** Takvim: gözden geçirme tarihine 30 gün kala doküman sahibinin İşlerim listesine düşer; GRC Takvimi'nde "Doküman gözden geçirme" olarak görünür; tarih geçince sağlık kontrolüne girer. Olay: süreç veya mevzuat değişikliği, denetim bulgusu, risk veya olay (kullanıcı kararıyla). Yeni dokümanın yürürlüğe girmesi eski dokümanın arşivini tetikler. Arşiv dokümanının saklama süresinin dolması imha veya süre uzatma kararını tetikler (K-070).

**Girdiler / çıktılar.** Girdi: gözden geçirme notu, revizyon nedeni, açıklaması ve isteğe bağlı neden kaydı, arşiv gerekçesi, yerine geçen doküman, imha / süre uzatma önerisi ve gerekçesi. Çıktı: ileri alınmış gözden geçirme tarihi, yeni revizyon taslağı, arşiv kaydı (arşivlenme zamanı, arşivleyen, gerekçe, yerine geçen, saklama bitişi), imha kararı (öneren, onaylayan, gerekçe, zaman) veya uzatılmış saklama bitişi, geçmiş olayları.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Doküman sahibi (kayıt düzeyi) | "Gözden geçirildi" kaydını girer | Sahip olmalı ve en az Birim Kullanıcısı rolüne sahip olmalı; ya da yönetim seviyesi |
| Birim Kullanıcısı (kapsamında), Tedarikçi Yöneticisi, Yönetici | Yeni revizyon başlatır; başlatan kişi yeni hazırlayan olur | Yazma seviyesi + birim kapsamı |
| Tedarikçi Yöneticisi, Yönetici | Arşivler; saklama süresi dolan arşiv dokümanı için imha veya süre uzatma önerir; başkasının önerisini onaylar veya reddeder | Yönetim seviyesi; öneren kendi önerisine karar veremez (K-070) |
| Denetçi, Görüntüleyici | Arşivi, revizyonları ve geçmişi okur | Okuma |

### Süreç akışı

```mermaid
flowchart TD
  A["Sistem: gözden geçirmeye 30 gün kala sahibin İşlerim listesine ekler"] --> B{"Doküman sahibi: değişiklik gerekiyor mu?"}
  B -->|Hayır| C["Doküman sahibi: Gözden geçirildi der, not yazar"]
  C --> D["Sistem: sonraki tarihi bugünden periyot kadar ileri alır, olay yazar"]
  B -->|Evet| E["Doküman sahibi veya Tedarikçi Yöneticisi / Yönetici: Yeni revizyon başlatır, revizyon nedenini seçer"]
  E --> F["Sistem: Taslak durumuna alır; yürürlükteki revizyon geçerli kalır"]
  F --> G["Hazırlayan: onay akışını yürütür, bkz. 8.4"]
  B -->|Yürürlükten kalkacak| H["Tedarikçi Yöneticisi veya Yönetici: gerekçe ve yerine geçen dokümanla arşivler"]
  H --> I{"Gerekçe var ve yerine geçen yayımlanmış başka doküman mı?"}
  I -->|Hayır| X["Sistem: reddeder"]
  I -->|Evet| J["Sistem: Arşivde durumuna alır, saklama bitişini hesaplar"]
  J --> K{"Saklama süresi doldu mu?"}
  K -->|Evet| L["Tedarikçi Yöneticisi / Yönetici: gerekçeyle imha veya süre uzatma önerir"]
  L --> M{"Başka bir yönetim seviyesi kullanıcısı: karar"}
  M -->|"İmhayı onayla"| N["Sistem: İmha edildi; dosyalar açılmaz, karar geçmişte kalır"]
  M -->|"Uzatmayı onayla"| O["Sistem: saklama bitişini ileri alır"]
  M -->|Reddet| P["Sistem: öneriyi kaldırır, gerekçe geçmişte kalır"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Sistem | Gözden geçirme zamanını izler | Gözden geçirme tarihi 30 gün içinde olan yayımlanmış doküman sahibin İşlerim listesine ("Gözden geçirilecek dokümanlar") ve kütüphanedeki "Gözden geçirme zamanı gelen" listesine girer. Tarihi geçen doküman kartta "Gözden geçirme gecikti" işaretini alır |
| 2a | Doküman sahibi | "Gözden geçirildi" der ve Gözden geçirme notu yazar | Yalnızca Yayımlandı durumunda yapılabilir; not zorunludur. Sonraki tarih bugün + periyot olur, revizyon açılmaz, "Gözden geçirildi (değişiklik yok)" olayı yazılır |
| 2b | Doküman sahibi veya Tedarikçi Yöneticisi / Yönetici | "Yeni revizyon başlat" der, Revizyon nedeni seçer, isteğe bağlı açıklama yazar ve isteğe bağlı neden kaydını (bulgu, DÖF, risk, kayıp olayı, kişisel veri ihlali, kriz, yükümlülük) seçer | Yalnızca Yayımlandı durumunda ve birim kapsamında yapılabilir; sahip veya yönetim seviyesi değilse 403 (düğme görünmez). Durum Taslak olur, başlatan kişi hazırlayan olur. Başlatan sahip değilse sahibe bildirim gider (K-057). Taslak dosya ve kontrol bilgisi silinir, Geçerli revizyon değişmez. "Yeni revizyon başlatıldı" olayı neden etiketiyle yazılır |
| 2c | Tedarikçi Yöneticisi / Yönetici | "Arşivle" der, Arşivleme gerekçesi yazar, isteğe bağlı Yerine geçen dokümanı seçer | Taslak, Kontrolde, Onayda veya Yayımlandı durumundan yapılabilir. Gerekçe zorunludur. Yerine geçen doküman yayımlanmış ve farklı bir doküman olmalıdır. Saklama bitişi hesaplanır ve "Arşivlendi" olayı yazılır. Alt dokümanı varsa arayüz uyarır |
| 3 | Kullanıcı | Arşiv sekmesini izler | Arşivlenme zamanı ve arşivleyen, gerekçe, yerine geçen ve saklama bitişi gösterilir. Bitişi geçenler "Saklama süresi doldu", bekleyen öneri "İmha önerildi" ile işaretlenir; imha edilenler "İmha edildi" görünür |
| 4 | Tedarikçi Yöneticisi / Yönetici | Saklama süresi dolan arşiv dokümanında "İmha / süre uzatma öner" der: İmha veya 1–100 yıl uzatma seçer, gerekçe yazar | Saklama bitişi bugün veya önce olmalı, bekleyen öneri olmamalıdır; gerekçe en az 10 karakterdir. Öneri kayda yazılır, "İmha / süre uzatma önerildi" olayı eklenir, diğer yönetim seviyesi kullanıcılarına `document.disposal` bildirimi gider ve öneri onların İşlerim listesine düşer (SDV-İK-57a) |
| 5 | Başka bir Tedarikçi Yöneticisi / Yönetici | "İmhayı onayla", "Süre uzatmayı onayla" veya gerekçeyle "Öneriyi reddet" der | Öneren karar veremez (403). İmhada durum İmha edildi olur, karar veren ve zaman yazılır; uzatmada saklama bitişi max(bitiş, bugün) + yıl olur; retle öneri kalkar. Olay geçmişe yazılır, önerene bildirim gider |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
  state "Yayımlandı" as published
  state "Taslak, yeni revizyon" as draft
  state "Arşivde" as archived
  state "İmha edildi" as disposed
  published --> published : Gözden geçirildi
  published --> draft : Yeni revizyon başlat
  draft --> published : Onay akışı, bkz. 8.4
  published --> archived : Arşivle
  draft --> archived : Arşivle
  archived --> archived : Süre uzatma onayı
  archived --> disposed : İmha onayı, dört göz
  disposed --> [*]
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Yayımlandı | Yürürlükte; gözden geçirme tarihi izlenir | Sahip veya yönetim seviyesi (gözden geçirme); kapsamdaki yazma yetkilisi (revizyon) | Gözden geçirmede not, revizyonda neden zorunlu |
| Taslak (yeni revizyon) | Yeni sürüm hazırlanıyor; önceki revizyon yürürlükte | Hazırlayan (8.4) | Yeni dosya veya bağlantı gerekli |
| Arşivde | Yürürlükten kalkmış, değişmez; geri dönüşü yoktur | Tedarikçi Yöneticisi, Yönetici | Gerekçe zorunlu; yerine geçen doküman yayımlanmış olmalı |
| İmha edildi (`disposed`) | Saklama süresi dolmuş ve imhası dört gözle onaylanmış; son durumdur. Künye, revizyonlar ve karar kalır, dosyalar açılmaz | Öneriyi yapandan farklı bir Tedarikçi Yöneticisi veya Yönetici | Saklama süresi dolmuş, öneri bekliyor (K-070) |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| SDV-İK-48 | Değişiklik gerekmeyen gözden geçirme revizyon açmaz. Not zorunludur; sonraki tarih bugünden itibaren periyot kadar ileri alınır | Sistem otomatik yapar / engeller |
| SDV-İK-49 | "Gözden geçirildi" kaydını yalnızca doküman sahibi veya Tedarikçi Yöneticisi/Yönetici girer | Sistem engeller |
| SDV-İK-50 | Revizyon nedeni zorunludur ve şunlardan biridir: Periyodik gözden geçirme, Süreç değişikliği, Mevzuat / standart değişikliği, Denetim bulgusu / DÖF, Risk veya olay sonrası, Organizasyon değişikliği, İyileştirme önerisi, Hata düzeltme, Diğer | Sistem engeller |
| SDV-İK-51 | Yeni revizyon yayımlanana kadar son yayımlanan revizyon yürürlükte kalır. Revizyon nedeni onayda revizyon kaydına yazılır | Sistem otomatik yapar |
| SDV-İK-50a | Yeni revizyon isteğe bağlı olarak nedenini oluşturan kayda bağlanır: bulgu, DÖF, risk, kayıp olayı, kişisel veri ihlali, kriz / olay, yükümlülük. Modülü kapalı tür seçilemez, kayıt var olmalıdır. Bağ dokümanda (`revision_ref_type`, `revision_ref_id`) durur, onayda değiştirilemez revizyon kaydına (`reason_ref_type`, `reason_ref_id`) yazılır; kaydın kartında "Bu kayıt nedeniyle revize edilen dokümanlar" listesi görünür (K-070) | Sistem engeller / otomatik yapar |
| SDV-İK-51a | Yeni revizyonu doküman sahibi veya yönetim seviyesi (Tedarikçi Yöneticisi, Yönetici) başlatır; birim kapsamı denetimi sürer. Başlatan sahip değilse sahibe "Dokümanınız için yeni revizyon başlatıldı" bildirimi gider (K-057) | Sistem engeller / bildirir |
| SDV-İK-52 | Arşivlemeyi yalnızca Tedarikçi Yöneticisi veya Yönetici yapar; gerekçe zorunludur (en çok 2000 karakter) | Sistem engeller |
| SDV-İK-53 | Yerine geçen doküman isteğe bağlıdır. Seçilirse yayımlanmış ve farklı bir doküman olmalıdır | Sistem engeller |
| SDV-İK-54 | Saklama bitişi = saklama başlangıcı + dokümanın saklama süresi; süre boşsa `documents.archive_retention_years` kullanılır. Başlangıç `documents.retention_start` politikasındadır: `archive` (varsayılan) arşiv günü, `effective` son revizyonun yürürlük tarihi (yoksa arşiv günü) (K-070). 0 yıl açık bir değerdir: saklama bitişi arşiv günüdür (K-057). 29 Şubat 28 Şubat'a çekilir | Politika parametresi (`documents.archive_retention_years`, 10 yıl) |
| SDV-İK-55 | Arşivdeki doküman değiştirilemez, üst doküman olarak seçilemez ve yeniden yayımlanamaz; standart maddesi eşlemesi de arşiv durum kümesinin tamamında (Arşivde ve eski Geçersiz durumları) API'de 409 ile reddedilir | Sistem engeller (SDV-AN-24) |
| SDV-İK-56 | Arşivlenen dokümanın alt dokümanları ona bağlı kalır. Arayüz arşivden önce ve alt dokümanın kartında yeni üst doküman seçilmesini ister. Üst dokümanı arşivde olan yürürlükteki dokümanlar sağlık kontrolünde (orta) listelenir (K-070) | Sistem uyarır |
| SDV-İK-57 | Saklama bitişi geçen arşiv dokümanı işaretlenir ve "Saklama süresi dolmuş, imha kararı verilmemiş arşiv dokümanları" sağlık maddesine düşer. Platform kaydı silmez; imha kararı SDV-İK-57a ile verilir (K-070) | Sistem uyarır |
| SDV-İK-57a | İmha veya süre uzatma kararı dört gözlüdür: yönetim seviyesi önerir (gerekçe en az 10 karakter; uzatma 1–100 yıl), öneriyi yapandan farklı bir yönetim seviyesi kullanıcısı onaylar veya gerekçeyle reddeder. İmhada doküman İmha edildi olur, dosyaları indirilemez (409); dosya içeriği değiştirilemez kayıt olduğu için veritabanında kalır. Öneri, ret, uzatma ve imha Doküman Geçmişi'ne ve denetim izine yazılır (K-070) | Sistem engeller / otomatik yapar |
| SDV-İK-58 | Göç 3, eski `active` dokümanı Yayımlandı durumuna Rev. 1 kaydıyla taşır. Göç 4, eski `obsolete`/`retired` dokümanı arşivlenme zamanı ve saklama bitişiyle Arşivde durumuna taşır | Sistem otomatik yapar (bir kez) |

### Kabuller

- `SDV-KB-18` Değişiklik gerekmeyen gözden geçirme revizyon açmadan kaydedilir; revizyon nedeni zorunlu sınıflandırmadır (K-040).
- `SDV-KB-19` Arşivden yayına geri dönüş yoktur. Kayıt silinmez (silme uç noktası yoktur). İmha kararı platformda dört gözle verilir ve kaydı tutulur; imha edilen dokümanın dosyası erişime kapanır ama değiştirilemez kayıt olarak veritabanında kalır. Basılı ve platform dışı nüshaların imhası kurum prosedürüdür; karar kaydı bunun kanıtıdır (K-070).
- `SDV-KB-20` Saklama süresinde dokümana özgü süre politikadaki varsayılandan önceliklidir (K-040).

### Varsayımlar

- `SDV-V-12` Doküman sahipleri İşlerim'i ve günlük özeti izler. Geçersizse: gözden geçirme gecikir ve yalnızca sağlık kontrolü ile Genel Bakış göstergesi uyarır.
- `SDV-V-13` Saklama süresi arşiv gününden veya son yürürlük tarihinden başlar (`documents.retention_start`, K-070). Geçersizse: saklama başlangıcı başka bir olaya bağlıysa (ör. kayıt türünde son kayıt tarihi) bitiş tarihi yanlış hesaplanır; süre dolduğunda süre uzatma kararıyla düzeltilir.
- `SDV-V-14` Revizyonu doküman sahibi veya sahibin bilgisi dahilindeki kişi başlatır. K-057 ile sistem bunu uygular: yalnızca sahip veya yönetim seviyesi başlatır, sahip dışında biri başlatırsa sahibe bildirim gider. Geçersizse (ör. sahip ayrılmışsa): sahibi değiştirilmeyen dokümanda revizyonu yalnızca yönetim seviyesi başlatabilir.

### İstisnalar ve hata durumları

- "Revizyon nedenini seçin"; "Gözden geçirmeyi doküman sahibi veya yönetici kaydeder"; "Gözden geçirme notunu yazın (neye bakıldı, neden değişiklik gerekmedi)".
- Neden kaydı: "ref_type: findings, grc_actions, … değerlerinden biri olmalı"; "ref_type: bu kayıt türünün modülü açık değil"; "ref_id: bağlanacak kayıt bulunamadı".
- İmha: "Saklama süresi dolmadı (2031-05-01); imha kararı süre dolunca verilir"; "Bu doküman için bekleyen bir imha / süre uzatma önerisi var; önce karara bağlanmalı"; "Gerekçe en az 10 karakter olmalı …"; "years: uzatma süresi 1–100 yıl arasında tamsayı olmalı"; "Öneriyi yapan kişi kendi önerisini onaylayamaz (dört göz); …"; "Ret gerekçesi en az 10 karakter olmalı"; indirmede "Doküman imha kararıyla imha edildi; dosyası açılmaz (karar geçmişte durur)".
- "Arşivleme gerekçesi gerekli"; "Yerine geçen doküman yürürlükte (yayımlanmış) başka bir doküman olmalı"; "Arşivdeki doküman değiştirilemez"; "Bu durumda bu işlem yapılamaz". Arşivden sonra alt dokümanın kartında "Üst doküman arşivde; Düzenle ile yeni bir üst doküman seçin" uyarısı görünür.

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Dokümanlar (`tdr_documents`) | Gözden geçirme ve arşiv bilgisi | Gözden geçirme tarihi, Gözden geçirme periyodu, Revizyon nedeni, Revizyon nedeninin kayıt türü ve kaydı, Arşivlenme zamanı, Arşivleyen, Arşivleme gerekçesi, Yerine geçen doküman, Saklama süresi, Saklama bitişi, Önerilen karar (imha / uzatma), Önerilen uzatma, Öneri gerekçesi, Öneren, Öneri zamanı, İmha zamanı, İmhayı onaylayan | Arşivden sonra yalnızca imha kararı alanları değişir |
| Doküman Geçmişi (`tdr_document_events`) | Revizyon başlatıldı, gözden geçirildi, arşivlendi, imha / süre uzatma önerildi, öneri reddedildi, saklama süresi uzatıldı, imha edildi olayları | Olay, Not, Revizyon | Değişmez |
| Doküman Revizyonları (`tdr_document_revisions`) | Revizyon nedeni ve özeti | Revizyon nedeni, Neden kaydının türü ve kimliği (`reason_ref_type`, `reason_ref_id`) | Değişmez |

### Kontroller, izlenebilirlik ve raporlama

- GRC Sağlık Kontrolü'nde "Gözden geçirme tarihi geçmiş yayımlanmış dokümanlar" maddesi orta önemle yer alır.
- Genel Bakış'ta "Gözden geçirmesi geçen" göstergesi, GRC Takvimi'nde "Doküman gözden geçirme" olayı bulunur. İşlerim'de "Gözden geçirilecek dokümanlar" maddesi yer alır ve günlük özete girer.
- Doküman kartında Revizyonlar sekmesi (neden, özet, kişiler, dosya) ve Geçmiş sekmesi bulunur. Yerine geçen ile yerine geçilen dokümanlar karşılıklı bağlantıyla görünür ("Yerine geçtiği arşiv dokümanları").
- REVISE, CONFIRM_REVIEW, ARCHIVE ve imha kararı geçişleri (PROPOSE_DISPOSAL, DECIDE_DISPOSAL) denetim izine yazılır.
- GRC Sağlık Kontrolü'nde "Saklama süresi dolmuş, imha kararı verilmemiş arşiv dokümanları" ve "Üst dokümanı arşivde olan yürürlükteki dokümanlar" maddeleri bulunur. İşlerim'de "Kararımı bekleyen imha / süre uzatma önerileri" listesi yer alır (öneren hariç yönetim seviyesine) ve günlük özete girer (K-070).

### Diğer süreçlerle bağ ve entegrasyon

Revizyon nedeni isteğe bağlı olarak bulgu ve DÖF (Bölüm 06), risk ve kayıp olayı (Bölüm 04), kişisel veri ihlali (Bölüm 10), kriz (Bölüm 07) veya yükümlülük (Bölüm 05) kaydına bağlanır; bulgu ve DÖF kartı bu kayıt nedeniyle revize edilen dokümanları gösterir (`GET /documents-linked`, K-070). Okundu beyanının yeni revizyonda yenilenmesi 8.6'dadır.

### Açık noktalar ve öneriler

- `SDV-AN-20` **[Eksik]** Revizyon nedeni ilgili bulgu, DÖF, olay veya mevzuat kaydına bağlanmaz; yalnızca serbest açıklama tutulur. Öneri: isteğe bağlı kayıt bağlantısı eklemek ve bunu Bölüm 06'nın izlenebilirlik görünümüne taşımak. **Giderildi (2026-12-09):** Yeni revizyon isteğe bağlı olarak bulgu, DÖF, risk, kayıp olayı, kişisel veri ihlali, kriz veya yükümlülük kaydına bağlanır ve bağ değiştirilemez revizyon kaydına yazılır. Bulgu ve DÖF kartı bu kayıt nedeniyle revize edilen dokümanları gösterir (K-070 md. 9). Test: `tests/test_bolum08_eksik.py` (RevizyonNedeni).
- `SDV-AN-21` **[Eksik]** Saklama süresi dolan arşiv dokümanı için imha veya süre uzatma kararı ve kaydı yoktur; yalnızca işaret konur. Öneri: dört gözlü bir imha kararı akışı eklemek ve saklama başlangıcını tanımlamak. **Giderildi (2026-12-09):** Saklama süresi dolan arşiv dokümanı için yönetim seviyesi imha veya süre uzatma önerir, başka bir kişi onaylar ya da reddeder; imhada doküman "İmha edildi" olur ve dosyası açılmaz. Saklama başlangıcı `documents.retention_start` ile seçilir (varsayılan arşiv günü; kurum değiştirebilir) (K-070 md. 10). Test: `tests/test_bolum08_eksik.py` (ImhaKarari).
- `SDV-AN-22` **[Risk]** Dokümanda saklama süresi 0 yıl girilirse arşivde 0 yerine politika süresi (10 yıl) uygulanır, çünkü 0 tanımsız değer gibi işlenir. Öneri: 0'ı açık bir değer olarak ele almak ya da alt sınırı 1 yapmak. **Giderildi (2026-12-08):** Saklama süresi 0 açık bir değerdir: arşivde saklama bitişi arşiv günü olur. Alan boşsa `documents.archive_retention_years` uygulanır (K-057). Test: `tests/test_bolum08_surec_dokuman.py` (DokumanKurallari).
- `SDV-AN-23` **[Eksik]** Arşivlenen üst dokümanın yürürlükteki alt dokümanları yalnızca kartta uyarıyla görünür; sağlık kontrolünde yer almaz. Öneri: "Üst dokümanı arşivde olan yürürlükteki dokümanlar" sağlık kontrolü maddesi. **Giderildi (2026-12-09):** "Üst dokümanı arşivde olan yürürlükteki dokümanlar" sağlık kontrolü maddesi eklendi (orta önem) (K-070 md. 11). Test: `tests/test_bolum08_eksik.py` (DokumanSagligi).
- `SDV-AN-24` **[Çelişki]** Arşivdeki doküman değiştirilemez kuralına karşın standart maddesi eşleme ucu yalnızca eski `obsolete`/`retired` durumlarını engeller; `archived` dokümanda madde eşlemesi API ile değişebilir. Arayüz bu düğmeyi gizler. Öneri: uçta arşiv durum kümesinin tamamını kullanmak. **Giderildi (2026-12-08):** Madde eşleme ucu arşiv durum kümesinin tamamını (`documents.ENDED`: Arşivde ve eski Geçersiz durumları) 409 ile reddeder (SDV-İK-55, K-061 md. 9). Test: `tests/test_bolum06_10_celiski.py` (ArsivVeErisim).
- `SDV-AN-25` **[Risk]** Yeni revizyonu başlatma yetkisi doküman sahibiyle sınırlı değildir ve başlatan kişi hazırlayan olur (SDV-V-14). Öneri: yetkiyi sahip veya yönetim seviyesiyle sınırlamak ya da sahibe bildirim göndermek. **Giderildi (2026-12-08):** Yeni revizyonu doküman sahibi veya yönetim seviyesi (Tedarikçi Yöneticisi, Yönetici) başlatır; diğer yazma yetkilileri 403 alır ve arayüzde düğme görünmez. Başlatan sahip değilse sahibe "Dokümanınız için yeni revizyon başlatıldı" bildirimi gider (K-057). Test: `tests/test_bolum08_surec_dokuman.py` (DokumanKurallari).

## 8.6 Doküman hiyerarşisi, süreç bazlı erişim ve okundu beyanı bağı

**Amaç.** Dokümanları politika → süreç tanımı → prosedür → talimat → form → kayıt zincirinde birbirine ve sürece bağlamak. Gizli ve kısıtlı dokümanların dosyasını yalnızca süreçle ilişkili kişilere açmak. Okundu beyanı kampanyası ile doküman arasında erişim ve kanıt bağını kurmak.

**Kapsam.** Dahil: Üst doküman, tür–üst tür kuralı, sürecin üst dokümandan devralınması, Hiyerarşi sekmesi, "Süreçlere göre" görünümü, süreç kartındaki doküman ağacı, süreç bazlı erişim kuralı ve dosya indirme, okundu beyanının dokümanla bağı. Hariç: kampanya yaşam döngüsü ve beyan (Bölüm 05), kanıt kaydı (Bölüm 06), kontrol ve madde eşlemesi (Bölüm 05).

**Dayanak.** ISO 9001:2015 md. 7.5.3 Kontrol; md. 4.4 Kalite yönetim sistemi ve süreçleri; K-040, K-039.

**Tetikleyiciler.** Kullanıcının üst doküman seçmesi veya türü değiştirmesi; dosya indirme isteği; Yöneticinin okundu beyanı kampanyası başlatması; önceki revizyonu için beyan istenmiş dokümanın yeni revizyonunun yayımlanması (K-070).

**Girdiler / çıktılar.** Girdi: üst doküman, gizlilik düzeyi, süreç sahibi ve birimi, kullanıcının birimleri, kampanya hedef listesi. Çıktı: hiyerarşi ağacı, "Erişim kısıtlı" işareti, indirilen dosya veya 403 ile birlikte başvuru kişisi, DOWNLOAD denetim izi.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Korunan dosyaları açar; `documents.types` ve `documents.protected_levels` politikalarını düzenler; okundu beyanı kampanyası açar | ADMIN; kampanyayı yalnızca Yönetici yazar |
| Denetçi (iç) | Korunan dosyaları açar | AUDITOR, dış denetçi değil |
| Dış denetçi | Erişim listesinde yer almaz; korunan dosyayı açamaz | Denetçi rolü, dış işaretli |
| Tedarikçi Yöneticisi, Birim Kullanıcısı, Görüntüleyici | Korunan dosyayı yalnızca aşağıdaki görev, birim veya kampanya bağlarından biri varsa açar | Okuma |
| Doküman kişileri (kayıt düzeyi: sahip, hazırlayan, kontrol eden, onaylayan; gerçekleşen kontrol eden ve onaylayan) | Korunan dosyayı açar | Kayıt düzeyi |
| Süreç sahibi (kayıt düzeyi) | Korunan dosyayı açar ve erişim için başvuru kişisidir | Kayıt düzeyi |
| Süreç veya doküman birimine üye kullanıcı | Korunan dosyayı açar | Kullanıcı–birim ataması |
| Okundu beyanı hedef kişisi | Korunan dosyayı kampanya açıkken açar | Açık ve revizyonu yürürlükte olan kampanyada beyan satırı |
| MCP anahtarı | Dosya indiremez, dokümanları okuyamaz | Yalnızca kullanıcı oturumu |

### Süreç akışı

```mermaid
flowchart TD
  A["Kullanıcı: doküman kartında dosyayı indirir"] --> B{"Okuma yetkisi ve kullanıcı oturumu var mı?"}
  B -->|Hayır| X1["Sistem: reddeder"]
  B -->|Evet| C{"Gizlilik korunan düzeyde mi?"}
  C -->|Hayır| H["Sistem: SHA-256 özetini doğrular"]
  C -->|Evet| D{"Yönetici veya iç Denetçi mi?"}
  D -->|Evet| H
  D -->|Hayır| E{"Doküman kişisi veya süreç sahibi mi?"}
  E -->|Evet| H
  E -->|Hayır| F{"Doküman veya süreç biriminin üyesi mi?"}
  F -->|Evet| H
  F -->|Hayır| G{"Dokümanın açık ve revizyonu yürürlükteki okundu beyanı kampanyasında mı?"}
  G -->|Evet| H
  G -->|Hayır| X2["Sistem: 403 döner, başvuru kişisini gösterir"]
  H --> I{"Özet eşleşiyor mu?"}
  I -->|Hayır| X3["Sistem: bütünlük hatası verir"]
  I -->|Evet| J["Sistem: dosyayı verir, denetim izine yazar"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Kullanıcı | Formda Üst doküman seçer veya Hiyerarşi sekmesinde "+ Alt doküman" der | Seçenekler türün izin verdiği üst türlerle süzülür. "+ Alt doküman" süreç, birim ve gizliliği üstten önerir |
| 2 | Sistem | Hiyerarşi kurallarını uygular | Döngü, arşivdeki üst ve tür uygunluğu denetlenir. Alt dokümanın süreci boşsa üstün süreci yazılır (SDV-İK-59–63) |
| 3 | Kullanıcı | Hiyerarşi sekmesini, "Süreçlere göre" görünümünü veya süreç kartını açar | Üst zincir (en çok 12 düzey) ve alt dokümanlar (en çok 8 kuşak) gösterilir. Süreç kartında yürürlükteki ağaç ile arşivdeki doküman sayısı yer alır |
| 4 | Sistem | Kartı ve kütüphaneyi hazırlar | Erişimi olmayan kullanıcıya künye, revizyon özeti ve geçmiş gösterilir; dosya listesi ve yürürlükteki dosya boş döner. Kütüphanede "Erişim kısıtlı" işareti görünür |
| 5 | Kullanıcı | Dosyayı indirir | Erişim kuralı ve bütünlük doğrulaması uygulanır (akış şeması). Başarılı indirme denetim izine yazılır |
| 6 | Yönetici | Yayımlanmış doküman için okundu beyanı kampanyası açar ve başlatır (Bölüm 05) | Başlatmada dokümanın geçerli revizyonu kampanyaya ve her beyana yazılır. Hedef kişiler korunan dosyaya erişim kazanır; erişim kampanya kapanınca veya yeni revizyon yayımlanınca biter (K-057) |
| 7 | Onaylayan / Sistem | Önceki revizyonu için kampanya yürütülmüş dokümanın yeni revizyonunu yayımlar | `documents.attestation_renewal` uygulanır: `ask` ise onay penceresinde "Okundu beyanını yenile" kutusu (varsayılan işaretli) sorulur, `auto` her zaman, `off` hiçbir zaman. Yenilenecekse son kampanyanın beyan metni, kitlesi ve birimleriyle taslak kampanya açılır ve Yöneticilere bildirilir; Yönetici gözden geçirip başlatır (SDV-İK-70a) |

**Tür–üst tür kuralı (`documents.types` varsayılanı).**

| Tür | Bağlanabileceği üst türler |
|---|---|
| Politika | Politika |
| Süreç tanımı | Politika |
| Prosedür | Süreç tanımı, Politika |
| Talimat | Prosedür, Süreç tanımı |
| Form | Talimat, Prosedür, Süreç tanımı |
| Kayıt | Form, Talimat, Prosedür |
| Plan, İç standart, Rehber | Politika, Süreç tanımı, Prosedür |
| Sözleşme maddesi | Politika, Prosedür |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| SDV-İK-59 | Doküman yalnızca türünün izin verdiği üst türlere bağlanır. Üst tür listesi boş olan tür en üst düzeydir | Politika parametresi (`documents.types`) + Sistem engeller |
| SDV-İK-60 | Doküman kendisinin veya alt dokümanının altına bağlanamaz (döngü) | Sistem engeller |
| SDV-İK-61 | Arşivdeki doküman üst doküman olarak seçilemez | Sistem engeller |
| SDV-İK-62 | Üst doküman bağlanırken alt dokümanın süreci boşsa üstün süreci yazılır. Bağdan sonraki süreç değişiklikleri birbirine yansımaz | Sistem otomatik yapar |
| SDV-İK-63 | Tür değişikliği, arşivde olmayan alt dokümanların üst tür kuralını bozuyorsa reddedilir | Sistem engeller |
| SDV-İK-63a | `documents.types` değiştikten sonra kurala aykırı kalan bağlar (arşivde olmayan alt dokümanın üst türü artık izin verilenler arasında değil) "Hiyerarşi kuralına aykırı doküman bağları" sağlık maddesinde düşük önemle listelenir; kayıtlar kendiliğinden değişmez (K-070) | Sistem uyarır |
| SDV-İK-64 | Süreç bazlı erişim, `documents.protected_levels` politikasındaki gizlilik düzeylerine uygulanır | Politika parametresi (varsayılan Gizli, Kısıtlı) |
| SDV-İK-65 | Korunan dosyayı şu kişiler açar: Yönetici; iç Denetçi; dokümanın sahibi, hazırlayanı, atanmış ve gerçekleşen kontrol edeni, atanmış ve gerçekleşen onaylayanı; sürecin sahibi; dokümanın veya sürecin birimine üye kullanıcılar; dokümanın açık okundu beyanı kampanyasında beyan satırı olan kullanıcılar (kampanyanın revizyonu dokümanın yürürlükteki revizyonu olmalıdır) | Sistem engeller |
| SDV-İK-66 | Okundu beyanı bağı yalnızca kampanya açıkken (`open`) ve kampanyanın revizyonu dokümanın yürürlükteki revizyonuyken geçerlidir; beyanın verilip verilmediği aranmaz (okuması istenen kişi beyan vermeden önce açabilmelidir). Kampanya kapanınca veya yeni revizyon yayımlanınca diğer erişim kuralları uygulanır; beyan kaydı değişmez (K-057). Bu bağ yalnızca `grc` modülü açıkken çalışır | Sistem otomatik yapar |
| SDV-İK-67 | Erişimi olmayan kullanıcı künyeyi görür. İndirme 403 döner; iletide başvuru kişisi olarak süreç sahibi, o yoksa doküman sahibi yazar | Sistem engeller |
| SDV-İK-68 | Her indirmede içerik SHA-256 ile doğrulanır; uyuşmazsa dosya verilmez | Sistem engeller |
| SDV-İK-69 | İndirme yalnızca kullanıcı oturumuyla yapılır ve denetim izine (DOWNLOAD, dosya kimliği) yazılır | Sistem engeller / otomatik yapar |
| SDV-İK-70 | Okundu beyanı kampanyası yalnızca yayımlanmış dokümana açılır. Başlatmada geçerli revizyon numarası kaydedilir | Sistem engeller / otomatik yapar |
| SDV-İK-70a | Önceki bir revizyonu için kampanya yürütülmüş doküman yeniden yayımlanınca `documents.attestation_renewal` (`ask` varsayılan, `auto`, `off`) uygulanır. Taslak kampanya son kampanyadan kopyalanır (beyan metni, hedef kitle, birimler; son tarih önceki kampanyanın süresiyle, 7–180 gün dışındaysa 30 gün). Dokümanın bekleyen taslak kampanyası varsa ikincisi açılmaz. Yöneticilere `document.attestation_renewal` bildirimi gider; kampanya modülü (`grc`) kapalıysa hiçbir şey yapılmaz (K-070) | Politika parametresi / sistem otomatik yapar |

### Kabuller

- `SDV-KB-21` Hiyerarşi kuralları politikadır. Politika değiştiğinde mevcut bağlar değişmez (arayüz: "mevcut bağlar değişmez") (K-040); kurala aykırı kalanlar sağlık kontrolünde raporlanır (K-070).
- `SDV-KB-22` Erişim kısıtı yalnızca dosya içeriğini kapsar. Künye, revizyon özeti, dosya adı ve SHA-256 okuma yetkisi olan herkese açıktır (K-040: "künyeyi ve başvuru kişisini görür").
- `SDV-KB-23` Yönetici ve iç denetçi korunan dosyaya her zaman erişir. Okundu beyanı kampanyasına dahil edilmek de kampanya süresince erişim verir (K-040, K-057).
- `SDV-KB-24` K-020'de okundu onayı kapsam dışıydı. Okundu beyanı sonradan uyum modülünde (`grc`) eklendi ve K-040 ile doküman erişimine bağlandı.

### Varsayımlar

- `SDV-V-15` Kullanıcı–birim atamaları güncel tutulur. Geçersizse: birimden ayrılan kişi korunan dosyalara erişmeye devam eder, yeni katılan kişi ise erişemez.
- `SDV-V-16` Gizlilik düzeyini doküman sahibi doğru seçer. Varsayılan "Kurum içi" düzeyi korunmaz. Geçersizse: gizli içerik "Kurum içi" işaretlenirse Görüntüleyici dahil okuma yetkisi olan herkes dosyayı indirir.
- `SDV-V-17` Süreçlerin sahibi ve birimi tanımlıdır. Geçersizse: korunan dosya yalnızca doküman kişilerine, doküman birimine ve Yönetici/iç Denetçi'ye açılır; süreç ekibi erişemez.

### İstisnalar ve hata durumları

- "Doküman kendisinin veya alt dokümanının altına bağlanamaz"; "Üst doküman bulunamadı"; "Arşivdeki doküman üst doküman olamaz".
- "Talimat yalnızca şu türlerin altına bağlanır: Prosedür, Süreç tanımı"; "Politika en üst düzey dokümandır; üst doküman seçilmez" (üst tür listesi boşaltılmışsa); "Tür değişirse alt doküman FR-OLY-002 (Form) bu dokümanın altında kalamaz".
- 403: "Bu doküman süreç bazlı erişimle korunuyor; dosyayı süreç sahibi, süreç birimi ve doküman sorumluları açar. Erişim için: …".
- "Doküman dosyasının bütünlük doğrulaması başarısız"; "Doküman dosyası bulunamadı"; "Yalnızca yayımlanmış doküman için okundu beyanı istenir".

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Dokümanlar (`tdr_documents`) | Hiyerarşi ve gizlilik | Üst doküman (`parent_id`), Süreç, Birim, Gizlilik | Değişir |
| Okundu Beyanı Kampanyaları (`tdr_attestation_campaigns`) | Dokümana bağlı beyan kampanyası (Bölüm 05) | Doküman, Revizyon, Hedef kitle, Son tarih, Durum | Başladıktan sonra yalnızca son tarih değişir / OKB- |
| Okundu Beyanları (`tdr_attestations`) | Kişi başına beyan ve erişim bağı | Kullanıcı, Durum, Beyan zamanı, Revizyon | Verilen beyan değişmez |
| Politika Parametreleri (`tdr_policies`) | Hiyerarşi, erişim ve beyan yenileme kuralı | `documents.types`, `documents.protected_levels`, `documents.attestation_renewal` (K-070) | Değişir |

### Kontroller, izlenebilirlik ve raporlama

- İndirme denetim izi; "Erişim kısıtlı" ve "Süreç bazlı erişim" işaretleri; doküman kartında kime başvurulacağı bilgisi.
- GRC Sağlık Kontrolü'nde "Sürece bağlı olmayan yayımlanmış dokümanlar" ve "Hiyerarşi kuralına aykırı doküman bağları" maddeleri düşük önemle yer alır (ikincisi K-070).
- Süreç kartı ve "Süreçlere göre" görünümü, her sürecin doküman ağacını tür sırasıyla gösterir: politika, süreç tanımı, prosedür, talimat, form, kayıt.

### Diğer süreçlerle bağ ve entegrasyon

Okundu beyanı kampanyası kapanınca sonuç dosyası kanıt olarak kaydedilir ve dokümana eşlenmiş kontrollere bağlanır (Bölüm 05). Yeni revizyonda açılan taslak kampanya Bölüm 05'teki kampanya yaşam döngüsüne girer. Dokümanın İlişkiler sekmesinde şunlar görünür: karşıladığı standart maddeleri ve bağlı kontroller (Bölüm 05), süreklilik planları (Bölüm 07).

### Açık noktalar ve öneriler

- `SDV-AN-26` **[Risk]** Okundu beyanı yoluyla verilen erişim süresizdir. Kampanya kapandıktan ve doküman yeni revizyona geçtikten sonra da sürer. Öneri: erişimi açık kampanyayla veya kampanyanın revizyonuyla sınırlamak. **Giderildi (2026-12-08):** Okundu beyanı yoluyla erişim yalnızca kampanya açıkken ve kampanyanın revizyonu dokümanın yürürlükteki revizyonuyken geçerlidir. Kampanya kapanınca veya yeni revizyon yayımlanınca diğer erişim kuralları uygulanır; beyan kaydı değişmez (K-057). Test: `tests/test_bolum08_surec_dokuman.py` (DokumanKurallari).
- `SDV-AN-27` **[Çelişki]** 403 iletisi ve kütüphanedeki ipucu metni erişimi yalnızca "süreç sahibi, süreç birimi ve doküman sorumluları" ile anlatır. Kodda ise doküman birimi, okundu beyanı, Yönetici ve iç Denetçi de erişir; kılavuz tam listeyi verir. Öneri: iletiyi kılavuzla hizalamak. **Giderildi (2026-12-08):** 403 iletisi, kilit simgesinin açıklaması ve kütüphane uyarısı tam erişim listesini verir: doküman sorumluları (sahip, hazırlayan, kontrol eden, onaylayan), süreç sahibi, süreç veya doküman birimi, açık okundu beyanı kampanyasındaki kişiler, Yönetici ve iç denetçi (K-061 md. 20). Test: `tests/test_bolum06_10_celiski.py` (ArsivVeErisim).
- `SDV-AN-28` **[Risk]** Korunan dokümanın dosya adları ve SHA-256 özetleri, Doküman Dosyaları ve Doküman Revizyonları liste uçlarından okuma yetkisi olan herkese açıktır. Öneri: korunan düzeyde bu listelere satır süzgeci uygulamak ya da bunu bilinçli kabul olarak kayda geçirmek. **Giderildi (2026-12-07):** İki liste korunan düzeydeki dokümanı yalnızca Yöneticiye ve iç Denetçiye gösterir. Diğer kullanıcılar dosyaya doküman kartından, erişim kuralıyla ulaşır.
- `SDV-AN-29` **[Eksik]** Yeni revizyon yayımlandığında önceki revizyona verilmiş okundu beyanları için uyarı veya yeni kampanya önerisi yoktur. Öneri: yayında "okundu beyanı yenilensin mi" sorusu ya da politika. **Giderildi (2026-12-09):** Yeni politika `documents.attestation_renewal` (varsayılan `ask`; kurum `auto` veya `off` seçebilir). Önceki revizyonu için kampanya yürütülmüş doküman yeniden yayımlanınca onaylayana "Okundu beyanını yenile" sorulur ve son kampanyanın kopyası taslak olarak açılıp Yöneticilere bildirilir (K-070 md. 12). Test: `tests/test_bolum08_eksik.py` (BeyanYenileme).
- `SDV-AN-30` **[Eksik]** Hiyerarşi politikası değiştikten sonra kurala aykırı kalan bağlar raporlanmaz. Öneri: sağlık kontrolü maddesi. **Giderildi (2026-12-09):** "Hiyerarşi kuralına aykırı doküman bağları" sağlık kontrolü maddesi eklendi; `documents.types` değiştikten sonra kurala aykırı kalan bağları listeler, kayıtları değiştirmez (K-070 md. 11). Test: `tests/test_bolum08_eksik.py` (DokumanSagligi).

## 8.7 CMDB senkronu (ServiceNow Table API, MCP itmesi, senkron çalıştırmaları)

**Amaç.** ServiceNow CMDB'deki uygulama ve altyapı CI'larını ve aralarındaki ilişkileri platforma salt okunur olarak almak. CI'ları şirkete eşlemek. Her senkronu değişmez bir çalıştırma kaydıyla kanıtlamak.

**Kapsam.** Dahil: Table API ile çekme (tam ve artımlı), ServiceNow MCP sunucusu kanalıyla çekme (K-021), MCP uygulamasının itmesi, elle CI, şirket eşlemesi, bayat işaretleme, ilişkilerin eski işaretlenmesi ve elle ilişki, senkron tazeliği (K-070), CMDB Senkron Çalıştırmaları, "MCP bağlantısını sına", gece görevi, CMDB Panosu. Hariç: bağlantı tanımı ve sırların saklanması (Bölüm 01, K-024), DÖF ile ServiceNow görev durumu eşlemesi (Bölüm 06), CI risk kuralları (8.8).

**Dayanak.** ISO/IEC 20000-1:2018 md. 8.2.5 Varlık yönetimi, md. 8.2.6 Konfigürasyon yönetimi; K-019, K-021, K-024, K-008.

**Tetikleyiciler.** Takvim: dağıtım betiği her gün 04:23'te `python -m tedarik.cmdb_sync` çalıştırır (artımlı; aynı kanalda son başarılı tam senkron `cmdb.full_sync_days` günden eskiyse tam, K-057). Kullanıcı: Yönetici CMDB Panosu'nda "ServiceNow'dan senkronize et" (artımlı) veya "Tam senkron" der. Entegrasyon: MCP uygulaması CI'ları iter. Yönetici elle CI ve elle CI için ilişki açabilir. Günlük hatırlatma senkron tazeliğini denetler (K-070).

**Girdiler / çıktılar.** Girdi: ServiceNow tablo kayıtları ve ilişkileri, MCP itme gövdesi, `cmdb.servicenow` ve `cmdb.mcp` eşlemesi, şirketlerin "ServiceNow şirket kimliği". Çıktı: CI- kodlu Konfigürasyon Öğeleri, CI İlişkileri, çalıştırma kaydı, kural değerlendirmesi (8.8).

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Senkronu başlatır, MCP bağlantısını sınar, elle CI ve elle ilişki açar, elle ilişkiyi kaldırır, yerel alanları (Şirket, Destek veren tedarikçi, Yedekleme aralığı, Açıklama) düzenler, eşleme politikalarını yönetir; senkron tazeliği bildirimini alır | Senkron ve sınama için kullanıcı oturumu + Yönetici; Konfigürasyon Öğeleri `write="admin"` |
| MCP anahtarı | CI ve ilişki iter; CI'ları ve ilişkileri okur | İtme ucu MCP anahtarını kabul eder; kaynakta `machine="r"` |
| Zamanlanmış görev (sistem kimliği "system", Yönetici seviyesi) | Gece senkronunu ve kural değerlendirmesini çalıştırır | Komut satırı görevi |
| Tedarikçi Yöneticisi, Denetçi | CI'ları ve senkron çalıştırmalarını okur | Çalıştırma kayıtlarının okuma rolleri: Yönetici, Denetçi, Tedarikçi Yöneticisi |
| Birim Kullanıcısı, Görüntüleyici | CI'ları ve panoyu okur; çalıştırma kayıtlarını göremez | Okuma |
| CI sahibi, destek grubu (kayıt düzeyi, ServiceNow'dan gelen metin) | Bilgi amaçlı görünür | Yetki vermez |

### Süreç akışı

```mermaid
flowchart TD
  T["Zamanlanmış görev veya Yönetici: senkronu başlatır"] --> K{"Bağlantı kanalı var mı?"}
  K -->|Hayır| R0["Sistem: yalnızca CI kurallarını değerlendirir"]
  K -->|Evet| L["Sistem: senkron kilidini alır, filigranı okur"]
  L --> M{"Filigran var, tam senkron istenmedi ve tam senkronun süresi gelmedi mi?"}
  M -->|Evet| N1["Sistem: artımlı okur"]
  M -->|Hayır| N2["Sistem: tam okur"]
  N1 --> O["Sistem: tabloları sayfa sayfa okur, alan, değer ve şirket eşler"]
  N2 --> O
  O --> P["Sistem: CI'ı sys_id ile ekler veya günceller, hatalı kaydı atlar"]
  P --> Q{"Tablo düzeyinde hata yok mu?"}
  Q -->|Evet| Q1["Sistem: ilişkileri okur; tam senkronda görülmeyen CI'ları ve ilişkileri eski işaretler"]
  Q -->|Hayır| S["Sistem: çalıştırma kaydını yazar"]
  Q1 --> S
  V["MCP uygulaması: CI ve ilişki iter; isteğe bağlı removed veya complete"] --> W["Sistem: sınırları ve sys_id'yi denetler, CI'ları yazar, kaldırılan MCP CI'larını ve tam kümede olmayan MCP ilişkilerini eski işaretler"]
  W --> S
  S --> U["Sistem: CI risk kurallarını değerlendirir, bkz. 8.8"]
  S -.-> Z["Sistem: son başarılı senkron eski veya son çalıştırma sorunluysa panoda, sağlık kontrolünde ve Yönetici bildiriminde gösterir"]
  E1["Yönetici: elle CI için elle ilişki girer veya kaldırır"] --> E2["Sistem: uçları ve kaynağı denetler, denetim izine yazar"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Zamanlanmış görev / Yönetici | Senkronu başlatır | Kanalı seçer: Table API önceliklidir, yoksa MCP sunucusu kullanılır. Bağlantı ortam değişkeninden, yoksa Yönetim → Entegrasyonlar tanımından okunur. Kanal yoksa gece görevi yalnızca kuralları çalıştırır, panodaki düğmeler ise pasif kalır. Gece görevi, aynı kanalda son başarılı tam senkron `cmdb.full_sync_days` (varsayılan 7) günden eskiyse veya hiç yoksa tam senkron ister. Panodaki "Tam senkron" düğmesi onay sorup tam senkron başlatır (K-057) |
| 2 | Sistem | Kilit alır ve filigranı okur | Senkron ve itme aynı kilitle sıraya girer. Filigran, aynı kanalın son başarılı çalıştırmasındaki en büyük `sys_updated_on` değeridir. Filigran varsa ve tam senkron istenmemişse okuma artımlı, değilse tam yapılır |
| 3 | Sistem | Tabloları okur | `cmdb.servicenow` eşlemesindeki tablolar sayfa sayfa, yalnızca GET ile okunur. Artımlı modda `sys_updated_on>=filigran` koşulu eklenir |
| 4 | Sistem | Kayıtları eşler ve yazar | Alan ve değer eşlemesi, şirket eşlemesi, tip dönüşümü yapılır. CI `sys_id` ile eklenir veya güncellenir. Değişen, değişmeyen ve yeni CI'lar sayılır; hatalı kayıt atlanıp hata listesine yazılır |
| 5 | Sistem | İlişkileri ve bayat CI'ları işler | Tablo hatası yoksa ilişki tablosu okunur. Tam senkronda ve tablo hatası yokken bu çalıştırmada görülmeyen ServiceNow kaynaklı CI'lar "Kaynakta artık yok" olarak işaretlenir. İlişki tablosu hatasız okunduysa aynı kanaldan gelip bu çalıştırmada görülmeyen ilişkiler "Kaynakta görülmedi" (`stale`) işaretlenir (SDV-İK-79a) |
| 6 | Sistem | Çalıştırma kaydını yazar | Durum, kip, sayılar, istek sayısı, filigran ve hatalar (en çok 50) yazılır. Denetim izine SYNC kaydı eklenir. Ardından kurallar değerlendirilir (8.8) |
| 7 | MCP uygulaması | `POST /api/tdr/cmdb/cis/bulk` ile öğe ve ilişki iter | En çok 5000 öğe ve 20000 ilişki kabul edilir; her öğede `sys_id` zorunludur. Kaynak "MCP" olarak yazılır ve kip "İtme (MCP)" olan bir çalıştırma kaydı açılır. İsteğe bağlı `removed` (kaldırılan `sys_id` listesi, en çok 5000) listedeki MCP CI'larını, `complete: true` (tam küme) ise kümede olmayan bütün MCP CI'larını eski işaretler; ikisi birlikte gönderilemez. Hatalı öğe varsa tam küme işaretlemesi yapılmaz (K-057). Hatasız tam kümede görülmeyen MCP ilişkileri de eski işaretlenir (K-070) |
| 8 | Yönetici | "MCP bağlantısını sına" der | Oturum açılır, araçlar listelenir, yapılandırılan araçla tek bir kayıt okunur. Veri yazılmaz; sonuç denetim izine TEST olarak girer |
| 9 | Yönetici | CI kartında Düzenle der | Senkronla gelen CI'da yalnızca yerel alanlar değişir. Elle açılan CI'da bütün alanlar değişebilir |
| 10 | Yönetici | CI kartında "+ Elle ilişki" der: yön, öbür öğe, ilişki türü, not | En az bir ucu elle açılmış CI olmalıdır; CI kendisiyle ilişkilendirilmez; aynı ilişki ikinci kez açılmaz. Kaynak "Elle" ve girişi yapan yazılır. Elle ilişki "Kaldır" ile gerekçe yazılarak pasifleştirilir (SDV-İK-79b) |
| 11 | Sistem | Senkron tazeliğini izler | Kanal yapılandırılmışsa veya daha önce çalıştırma varsa: son başarılı çalıştırma `cmdb.sync_max_age_days` günden eskiyse ya da son çalıştırma Kısmen başarılı / Başarısız ise panoda uyarı, sağlık kontrolünde yüksek önemli madde ve Yöneticilere günde bir `cmdb.sync_stale` bildirimi (SDV-İK-82a) |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
  state "Kaynakta var" as live
  state "Kaynakta artık yok, bayat" as stale
  [*] --> live : Senkron, itme veya elle açılış
  live --> stale : Tam senkronda görülmedi (ServiceNow)
  live --> stale : İtmede kaldırıldı veya tam kümede yok (MCP)
  stale --> live : Sonraki senkronda yeniden görüldü
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Kaynakta var (`stale=0`) | CI güncel kabul edilir; kurallara girer | Senkron / itme | — |
| Kaynakta artık yok (`stale=1`) | Kaynakta bulunamadı; silinmez, kurallar dışında kalır | ServiceNow CI: tam senkron. MCP CI: itmedeki `removed` / `complete` | Tam senkronda tablo düzeyinde hata olmamalı ve yalnızca ServiceNow kaynaklı CI'lar işaretlenir. İtmede yalnızca MCP kaynaklı CI'lar işaretlenir; `complete` hatalı öğe varken uygulanmaz |
| İlişki: Kaynakta görülmedi (`cmdb_relations.stale=1`) | Kaynak ilişkisi tam okumada görülmedi; silinmez, kartta işaretli görünür | ServiceNow ilişkisi: tam senkron. MCP ilişkisi: hatasız tam küme itmesi | Yeniden görülünce işaret kalkar; elle ilişkiler bu işaretlemeden etkilenmez (K-070) |
| Çalıştırma: Başarılı / Kısmen başarılı / Başarısız | Sonuç durumudur; geçiş yoktur | Sistem | Tablo hatası varsa ve hiç kayıt görülmediyse Başarısız; herhangi bir hata varsa Kısmen başarılı; aksi hâlde Başarılı. Filigran yalnızca Başarılı çalıştırmada ilerler |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| SDV-İK-71 | Portal ServiceNow CMDB'ye yazmaz; CMDB okumasında yalnızca GET isteği kullanılır | Sistem engeller |
| SDV-İK-72 | Tablo, alan ve değer eşlemesi `cmdb.servicenow` politikasında tutulur. Varsayılan tablolar: cmdb_ci_business_app → İş uygulaması, cmdb_ci_appl → Uygulama, cmdb_ci_server → Sunucu, cmdb_ci_db_instance → Veritabanı. Sorgu `install_status!=7`; `u_` önekli alanlar kuruma göre düzenlenir. İlişki tablosu cmdb_rel_ci'dir; varsayılan türler: Depends on::Used by, Runs on::Runs, Hosted on::Hosts. Sayfa boyutu 500'dür | Politika parametresi |
| SDV-İK-73 | MCP sunucusu kanalında araç adı, argüman şablonu, kayıt yolu ve sayfa boyutu `cmdb.mcp` politikasında tutulur (varsayılan araç `query_table`, sayfa 200) | Politika parametresi |
| SDV-İK-73a | `cmdb.servicenow`, `cmdb.mcp`, `cmdb.rules`, `cmdb.full_sync_days` ve `cmdb.sync_max_age_days` kaydedilirken biçimleri doğrulanır; hatalı yapı senkronda değil kayıtta reddedilir (K-057, K-062, K-070) | Sistem engeller |
| SDV-İK-74 | Artımlı senkronda filigran yalnızca Başarılı çalıştırmada ilerler; Kısmen başarılı veya Başarısız çalıştırmada önceki filigran korunur | Sistem otomatik yapar |
| SDV-İK-75 | CI silinmez. ServiceNow CI'ı yalnızca tam senkronda ve tablo düzeyinde hata yokken bayat işaretlenir. Gece görevi aynı kanalda son başarılı tam senkron `cmdb.full_sync_days` (1–90, varsayılan 7) günden eskiyse tam senkron yapar. MCP CI'ı itmedeki `removed` listesi veya `complete` bayrağıyla bayat işaretlenir; her kanal yalnızca kendi kaynağındaki CI'ları işaretler (K-057) | Sistem otomatik yapar / politika parametresi |
| SDV-İK-76 | Kaynaktan (ServiceNow veya MCP) gelen alanlar portalda değiştirilemez. Yerel alanlar Şirket, Destek veren tedarikçi ve Açıklama'dır | Sistem engeller |
| SDV-İK-77 | ServiceNow'daki şirket değeri (sys_id veya ad) aktif bir platform şirketinin "ServiceNow şirket kimliği" ya da adıyla büyük/küçük harf gözetmeden eşleşirse ve CI'ın şirketi boşsa şirket yazılır. Şirket yerel alandır: yöneticinin elle verdiği veya daha önce eşlenen şirketin üzerine senkron ve itme yazmaz; eşleşme yoksa mevcut şirket korunur | Sistem otomatik yapar (SDV-AN-34, K-061 md. 10) |
| SDV-İK-78 | Gelen kayıt şöyle dönüştürülür. Ad zorunludur. Tarihler gün biçimine, son açılış UTC'ye çevrilir. Eksik kritik yama negatif olamaz. Bilinmeyen CI sınıfı "Diğer", bilinmeyen seçim değeri boş olur. Metinler 500 karakterle sınırlıdır | Sistem engeller / otomatik yapar |
| SDV-İK-79 | İlişki yalnızca iki ucu da platformda bulunan CI'lar arasında kurulur ve (üst, alt, tür) üçlüsü tekildir. Mevcut ilişkide son görülme zamanı ve kaynağı güncellenir, eski işareti kalkar | Sistem otomatik yapar |
| SDV-İK-79a | İlişkinin kaynağı (`source`: ServiceNow, MCP, Elle) tutulur. Tam senkronda ilişki tablosu hatasız okunduysa o kanaldan gelip görülmeyen ilişkiler, hatasız tam küme MCP itmesinde görülmeyen MCP ilişkileri "Kaynakta görülmedi" işaretlenir; silinmez. "Kaynakta artık görülmeyen CI ilişkileri" sağlık maddesi (düşük) listeler (K-070) | Sistem otomatik yapar / uyarır |
| SDV-İK-79b | Elle ilişkiyi Yönetici, en az bir ucu elle açılmış CI olan öğeler arasında açar; iki ucu kaynaktan gelen ilişki kaynak sistemde girilir. Kaynaktan gelen ilişki portalda değişmez; elle ilişkinin uçları değişmez, kaldırma pasifleştirmedir (silme yok) (K-070) | Sistem engeller |
| SDV-İK-80 | ServiceNow istemcisi 429 ve 5xx yanıtlarında `Retry-After` değerini gözeterek en çok 3 kez yeniden dener. Yönlendirme izlenmez. Sayfa yanıtı en çok 64 MB, tablo başına en çok 2000 sayfa olabilir | Sistem otomatik yapar / engeller |
| SDV-İK-81 | Senkron ve bağlantı sınaması yalnızca Yönetici tarafından ve kullanıcı oturumuyla başlatılır. İtmeyi MCP anahtarı veya Yönetici yapar; Konfigürasyon Öğeleri'nde MCP izni okuma olsa da `/cmdb/cis/bulk` itmesi MCP'ye bilinçli yazma yoludur ve Rol ve Yetki Matrisi MCP sütununda "Okur; toplu itmeyle yazar (K-019)" görünür | Sistem engeller (SDV-AN-35) |
| SDV-İK-82 | Gece görevi CMDB modülü kapalıysa hiçbir şey yapmadan çıkar. Bağlantı kanalı yoksa yalnızca kuralları değerlendirir. Kanal varsa SDV-İK-75'e göre artımlı veya tam senkron yapar | Sistem otomatik yapar |
| SDV-İK-82a | Senkron tazeliği izlenir: kanal yapılandırılmışsa veya çalıştırma kaydı varsa, son başarılı çalıştırma (Table API, MCP aracı veya MCP itmesi) `cmdb.sync_max_age_days` (1–30, varsayılan 3) günden eskiyse, hiç yoksa ya da son çalıştırma Kısmen başarılı / Başarısız ise "CMDB senkronu gecikti veya son çalıştırma sorunlu" sağlık maddesi (yüksek), pano uyarısı ve Yöneticilere günde bir `cmdb.sync_stale` bildirimi oluşur (K-070) | Politika parametresi / sistem uyarır |

### Kabuller

- `SDV-KB-25` Portal ServiceNow'a yazmaz. CMDB, K-008'deki "portal kaynak sisteme bağlanmaz" ilkesinin bilinçli istisnasıdır (K-019).
- `SDV-KB-26` Çekme ve itme aynı CI tablosunda `sys_id` ile birleşir. "Kaynak" alanı son yazan kanalı gösterir. MCP sunucusu kanalıyla çekilen CI da "ServiceNow" kaynaklı sayılır; yalnızca MCP uygulamasının ittiği CI "MCP" kaynaklıdır.
- `SDV-KB-27` Eşleme politikadadır; kurumun özel alanları kurulumda tanımlanır (K-019). Testler sahte bir ServiceNow sunucusuyla çalışır. Gerçek bağlantı kurum adresi ve hesabı verildiğinde açılır.
- `SDV-KB-28` Bağlantı ortam değişkeniyle ya da arayüzden tanımlanabilir; ortam değişkeni önceliklidir. Arayüzden girilen sırlar şifreli saklanır (K-024, Bölüm 01).

### Varsayımlar

- `SDV-V-18` ServiceNow'daki `sys_updated_on` değeri güvenilirdir ve geriye gitmez. Geçersizse: artımlı senkron değişiklikleri kaçırır; bunları yalnızca tam senkron düzeltir.
- `SDV-V-19` Kurumun ServiceNow örneğinde destek bitişi, son yama, eksik kritik yama ve son açılış bilgisi (özel `u_` alanlarında) tutulur. Geçersizse: bu alanlar boş gelir, 8.8'deki kurallar tetiklenmez ve risk "yok" görünür.
- `SDV-V-20` ServiceNow şirketleri platform şirketleriyle ad veya sys_id üzerinden eşlenebilir. Geçersizse: CI'lar şirketsiz kalır ve kural riski açılmaz.
- `SDV-V-21` Senkron hesabının ServiceNow'da yalnızca okuma yetkisi vardır. Geçersizse: portal yazmasa da hesap bilgisi ele geçirilirse ServiceNow'a yazılabilir; bu kurumsal bir risktir.

### İstisnalar ve hata durumları

- "ServiceNow bağlantısı yapılandırılmadı (TEDARIK_SN_INSTANCE ve kimlik bilgisi dosyası)"; "ServiceNow bağlantısı yapılandırılmadı (Table API veya MCP)"; "ServiceNow MCP bağlantısı yapılandırılmadı (TEDARIK_SN_MCP_URL)"; "ServiceNow kimlik bilgisi dosyası okunamadı"; "ServiceNow kimlik bilgisi eksik (kullanıcı ve parola veya belirteç)"; "ServiceNow adresi https:// ile başlamalı"; "MCP OAuth istemci sırrı boş".
- "ServiceNow erişimi reddedildi (401); hesap ve tablo yetkisini denetleyin"; "ServiceNow'a bağlanılamadı: …"; "ServiceNow yanıtı çok büyük; sayfa boyutunu küçültün"; "…: sayfa sınırı aşıldı (2000)"; "MCP sayfalama sınırı aşıldı".
- İtme: "items (en çok 5000) ve relations (en çok 20000) liste olmalı"; "removed: kaynakta kaldırılan CI'ların sys_id listesi olmalı (en çok 5000)"; "complete true veya false olmalı"; "complete ve removed birlikte gönderilmez: tam kümede kaldırılanlar kendiliğinden bulunur"; öğe hatası "sys_id gerekli"; "CI adı gerekli". Hatalı öğe atlanır, çalıştırma Kısmen başarılı olur; `complete` ile gönderildiyse "Hatalı öğe olduğu için tam küme işaretlemesi yapılmadı" hatası eklenir.
- `cmdb.full_sync_days` için: "Tam senkron aralığı 1–90 gün arasında tamsayı olmalı"; `cmdb.sync_max_age_days` için: "CMDB senkron tazelik sınırı 1–30 gün arasında tamsayı olmalı"; `cmdb.servicenow` için ör. "Eşleme sözlük olmalı; anahtarlar: …".
- Elle ilişki: "Bu ilişki kaynak sistemden (ServiceNow / MCP) gelir; portalda değiştirilmez"; "İlişkinin uçları değiştirilmez; ilişkiyi pasifleştirip yenisini açın"; "rel_type: İlişki türünü yazın (ör. Depends on::Used by, Runs on::Runs)"; "Bir CI kendisiyle ilişkilendirilmez"; "İki ucu da ServiceNow / MCP kaynaklı CI'lar arasındaki ilişki kaynak sistemden gelir; …"; "Bu ilişki zaten kayıtlı".
- Yerel olmayan alan düzenlenirse: "Bu alanlar kaynak sistemden (ServiceNow / MCP) gelir; portalda değiştirilmez: …". Sınamada araç bulunamazsa adım hatası: "… yok (cmdb.mcp politikasında tool adını düzeltin)".

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Konfigürasyon Öğeleri (`tdr_cmdb_cis`) | CI | Ad, ServiceNow sys_id, CI sınıfı, ServiceNow sınıfı, Şirket, Ortam, Çalışma durumu, İş kritikliği, Sahip, Destek grubu, İşletim sistemi ve sürümü, Üretici, Sürüm, İS destek bitişi, Destek bitişi (uygulama / ürün), Son yama tarihi, Eksik kritik yama, Son yeniden başlatma, IP, FQDN, Konum, Kaynak, Son görülme, Kaynakta artık yok, Destek veren tedarikçi, Açıklama | Kaynak alanları senkronla değişir / CI- |
| CI İlişkileri (`tdr_cmdb_relations`) | CI bağımlılıkları | Üst CI, Alt CI, İlişki türü, sys_id, son görülme, Kaynak (`source`), Kaynakta artık görülmüyor (`stale`), Etkin, Not, Girişi yapan | Kaynak ilişkileri senkron ve itmeyle yazılır; elle ilişkiyi Yönetici açar ve pasifleştirir (K-070) |
| CMDB Senkron Çalıştırmaları (`tdr_cmdb_sync_runs`) | Çalıştırma kanıtı | Başlangıç, Bitiş, Durum, Kip, Kaynak, Başlatan, Yeni, Güncellenen, Değişmeyen, Eski işaretlenen, İlişki, İstek sayısı, Filigran, Hatalar | Değişmez |
| Politika Parametreleri (`tdr_policies`) | Eşleme, tam senkron aralığı ve tazelik sınırı | `cmdb.servicenow`, `cmdb.mcp`, `cmdb.full_sync_days` (K-057), `cmdb.sync_max_age_days` (K-070) | Değişir |

### Kontroller, izlenebilirlik ve raporlama

- Çalıştırma kaydı değişmezdir ve tetikleyiciyle korunur. SYNC ve TEST işlemleri denetim izine yazılır. Sırlar hata iletisine ve günlüğe yazılmaz.
- CMDB Panosu şunları gösterir: bağlantı durumu; Konfigürasyon öğesi (bayat sayısıyla); Açık maruziyet; Şirketi eşlenmemiş; Son senkron (alt satırda son tam senkronun tarihi; tam senkron süresi geçmişse uyarı rengi, K-057); Sınıfa göre öğeler; Son senkron çalıştırmaları (son 10, yalnızca okuma rolündekiler).
- Genel Bakış'ta "Konfigürasyon öğesi" göstergesi bulunur. GRC Sağlık Kontrolü'nde "Şirketi eşlenmemiş CI'lar" (orta), "CMDB senkronu gecikti veya son çalıştırma sorunlu" (yüksek) ve "Kaynakta artık görülmeyen CI ilişkileri" (düşük) maddeleri yer alır (son ikisi K-070).
- CMDB Panosu senkron tazeliği sorunluysa üstte uyarı gösterir; CI göstergesinin alt satırı eski ilişki sayısını verir. CI kartının Bağımlılıklar bölümünde ilişkiler "Kaynakta görülmedi" ve "Elle" etiketleriyle görünür (K-070).

### Diğer süreçlerle bağ ve entegrasyon

CI'lar şu kayıtlarda seçilir: BİA uygulama bağımlılığı ve planda kurtarılacak uygulama (Bölüm 07); risk kaydında etkilenen CI (8.8, Bölüm 04); veri kaynağı ve soy kütüğü işi (Bölüm 09); yapay zekâ sistemi (Bölüm 10). Gece görevi Table API kanalında ve `grc` açıkken DÖF ile ServiceNow görev durumunu da çeker (K-027, Bölüm 06).

### Açık noktalar ve öneriler

- `SDV-AN-31` **[Risk]** Bayat işaretleme yalnızca tam senkronda yapılır. Oysa gece görevi ve panodaki düğme artımlı çalışır; panoda tam senkron seçeneği yoktur. Varsayılan sorgu `install_status!=7` olduğu için ServiceNow'da emekliye ayrılan CI artımlı okumada hiç dönmez ve platformda "Çalışıyor" görünmeye devam eder. Bu CI kural değerlendirmesine de girmeye devam eder. Öneri: dağıtım görevine haftalık tam senkron (`--full`) eklemek ve panoya "Tam senkron" seçeneği koymak. **Giderildi (2026-12-08):** Yeni politika `cmdb.full_sync_days` (varsayılan 7, 1–90 gün). Gece görevi aynı kanalda son başarılı tam senkron bu süreden eskiyse veya hiç yoksa kendiliğinden tam senkron yapar ve görülmeyen ServiceNow CI'larını eski işaretler. CMDB Panosu'na onaylı "Tam senkron" düğmesi eklendi; "Son senkron" göstergesi son tam senkron tarihini gösterir, süresi geçmişse uyarır (K-057). Test: `tests/test_bolum08_surec_dokuman.py` (CmdbTamSenkron).
- `SDV-AN-32` **[Risk]** MCP ile itilen CI'lar hiçbir zaman bayat işaretlenmez; itme sözleşmesinde kaldırma bilgisi yoktur. Öneri: itmeye "tam küme" bayrağı veya kaldırılan `sys_id` listesi eklemek. **Giderildi (2026-12-08):** İtme sözleşmesine `removed` (kaldırılan `sys_id` listesi) ve `complete` (tam küme) alanları eklendi; ikisi birlikte gönderilemez. Yalnızca MCP kaynaklı CI'lar eski işaretlenir; hatalı öğe varken tam küme işaretlemesi yapılmaz. Eski sayısı yanıtta, çalıştırma kaydında ve denetim izinde yer alır (K-057, MCP sözleşmesi Akış 5). Test: `tests/test_bolum08_surec_dokuman.py` (McpItmesi).
- `SDV-AN-33` **[Eksik]** CI ilişkileri hiç kaldırılmaz; ServiceNow'da silinen ilişki platformda kalır. Elle açılan CI için ilişki tanımlanamaz. Öneri: tam senkronda görülmeyen ilişkiyi işaretlemek; elle ilişki girişini açmak. **Giderildi (2026-12-09):** İlişkinin kaynağı tutulur; tam senkronda veya tam küme MCP itmesinde görülmeyen ilişki silinmez, "Kaynakta görülmedi" işaretlenir ve sağlık kontrolünde listelenir. Yönetici elle açılan CI için CI kartından elle ilişki girer ve gerekçeyle kaldırır (K-070 md. 13). Test: `tests/test_bolum08_eksik.py` (CmdbIliskileri).
- `SDV-AN-34` **[Çelişki]** Şirket, K-019 ve veri modelinde "yerel alan" olarak tanımlıdır. Ancak ServiceNow'daki şirket değeri (itmede `company`) bir platform şirketiyle eşleşirse her senkron yöneticinin elle yaptığı düzeltmenin üzerine yazar. Öneri: elle eşlenen şirketi kilitlemek ya da kaynak önceliğini politikaya bağlamak. **Giderildi (2026-12-08):** Şirket yerel alan olarak uygulanır: senkron ve toplu itme yalnızca şirketi boş olan CI'a eşleşen şirketi yazar; elle verilen şirketin üzerine yazmaz (SDV-İK-77, K-061 md. 10). Test: `tests/test_bolum06_10_celiski.py` (CmdbSirketi).
- `SDV-AN-35` **[Çelişki]** Rol ve yetki matrisi MCP anahtarını "yalnızca kaynakta açıkça izin verilen" işlemi yapan ve "yalnızca otomatik kontrole sonuç yazabilen" bir kimlik olarak anlatır. Oysa Konfigürasyon Öğeleri'nde MCP izni salt okuma olduğu hâlde `/cmdb/cis/bulk` ucu MCP anahtarına yazma verir (K-019'un bilinçli yolu). Öneri: matris metnine ve MCP sütununa CMDB itmesini eklemek. **Giderildi (2026-12-08):** Davranış korunur (K-019'un bilinçli yolu). Rol ve Yetki Matrisi MCP sütunu Konfigürasyon Öğeleri için "Okur; toplu itmeyle yazar (K-019)" gösterir (ekran ve CSV), MCP kimliği açıklaması `/api/tdr/cmdb/cis/bulk` ucunu anar (SDV-İK-81, K-061 md. 11). Test: `tests/test_bolum06_10_celiski.py` (RolMatrisiMetni).
- `SDV-AN-36` **[Eksik]** `cmdb.servicenow`, `cmdb.mcp` ve `cmdb.rules` politikaları için biçim doğrulayıcısı yoktur (doküman politikalarında vardır). Hatalı yapı ancak senkron ya da değerlendirme sırasında fark edilir. Öneri: politika doğrulayıcıları eklemek. **Kısmen giderildi (2026-12-08):** `cmdb.rules` için biçim doğrulayıcısı K-057 (SDV-AN-40) ile eklendi; `cmdb.servicenow` ve `cmdb.mcp` için doğrulayıcı yok. Test: `tests/test_bolum08_surec_dokuman.py` (CmdbKurallari). **Giderildi (2026-12-09):** `cmdb.servicenow` ve `cmdb.mcp` biçim doğrulayıcıları K-062 (PLT-AN-20) ile eklenmişti; üç CMDB politikası da artık kayıtta doğrulanır, hatalı yapı senkrondan önce reddedilir. Yeni `cmdb.sync_max_age_days` parametresinin de doğrulayıcısı var (K-070 md. 14). Test: `tests/test_bolum08_eksik.py` (CmdbPolitikaVeTazelik).
- `SDV-AN-37` **[Eksik]** Başarısız veya uzun süredir çalışmayan senkron için bildirim ya da sağlık kontrolü maddesi yoktur. Öneri: "son başarılı senkron N günden eski" maddesi ve Yöneticiye bildirim. **Giderildi (2026-12-09):** Yeni politika `cmdb.sync_max_age_days` (varsayılan 3 gün; kurum değiştirebilir). Son başarılı senkron eskiyse veya son çalıştırma sorunluysa panoda uyarı, sağlık kontrolünde yüksek önemli madde ve Yöneticilere günde bir `cmdb.sync_stale` bildirimi oluşur (K-070 md. 15). Test: `tests/test_bolum08_eksik.py` (CmdbPolitikaVeTazelik).

## 8.8 CI risk kuralları ve maruziyet (destek dışı işletim sistemi/uygulama, yama, yeniden başlatma; riske bağ)

**Amaç.** Üretimdeki çalışır CI'larda destek dışı yazılımı, yama gecikmesini ve uzun süre yeniden başlatılmamayı otomatik bulmak. Bulguları CI düzeyinde maruziyet olarak izlemek. Bunları şirket bazında bir kurumsal riskte toplayıp etkilenen CI'ları riske bağlamak.

**Kapsam.** Dahil: dört kural, maruziyetin yaşam döngüsü, kural riskinin açılması, CI–risk bağlarının eşitlenmesi, riske elle CI bağlama, ilgili sağlık kontrolü maddeleri. Hariç: riskin değerlendirilmesi, işlenmesi ve kapanması (ISO 31000; bkz. Bölüm 04).

**Dayanak.** ISO/IEC 20000-1:2018 md. 8.2.6 Konfigürasyon yönetimi, md. 8.7.3 Bilgi güvenliği yönetimi; K-019.

**Tetikleyiciler.** Her senkron ve itmenin sonunda değerlendirme yapılır. Gece görevi, bağlantı olmasa da değerlendirir. Yönetici CMDB Panosu'nda "Kuralları değerlendir" diyebilir.

**Girdiler / çıktılar.** Girdi: CI alanları (ortam, çalışma durumu, sınıf, destek bitişleri, yama bilgisi, son açılış, iş kritikliği, şirket), `cmdb.rules`. Çıktı: CI Risk Maruziyetleri, kural riski (kaynak "CMDB kuralı"), Riskten Etkilenen CI'lar, değerlendirme özeti ("N yeni maruziyet, N giderildi, N risk açıldı").

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | "Kuralları değerlendir" der; `cmdb.rules` politikasını yönetir | Kullanıcı oturumu + Yönetici |
| Sistem (senkron, zamanlanmış görev) | Değerlendirmeyi çalıştırır, maruziyet ve risk kaydı yazar | — |
| Risk sahibi (kayıt düzeyi; `cmdb.rules` → `risk_owner` kullanıcısı, boşsa ilk etkin Yönetici, K-050) | Yeni kural riski ve riske eklenen CI bildirimini alır; kural riskini değerlendirir, işler, kapatır (Bölüm 04); kritiklik artışıyla konan "yeniden değerlendirilmeli" işaretini yeni değerlendirmeyle kaldırır | Yetki vermez |
| Birim Kullanıcısı ve üstü (risk yazma yetkisi ve kapsamıyla) | Risk kartında "Etkilenen CI'ları seç" ile elle CI bağlar | Risk kaydında yazma seviyesi + birim kapsamı |
| Tüm roller, MCP anahtarı | Maruziyetleri ve CI–risk bağlarını okur | Okuma; `machine="r"` |

### Süreç akışı

```mermaid
flowchart TD
  A["Sistem: değerlendirmeyi başlatır"] --> B{"CI üretimde, çalışır ve bayat değil mi?"}
  B -->|Hayır| D["Sistem: CI'ın açık maruziyetlerini giderildi yapar"]
  B -->|Evet| E["Sistem: dört kuralı uygular"]
  E --> F{"Kural ihlali var mı?"}
  E -.-> V["Sistem: kuralın baktığı alanı boş CI'ı veri eksik sayar; maruziyet açmaz, gösterir"]
  F -->|Hayır| D
  F -->|Evet| G["Sistem: maruziyeti açar, yeniden açar veya ayrıntısını günceller"]
  G --> H{"CI'ın şirketi eşlenmiş mi?"}
  H -->|Hayır| I["Sistem: risk açmaz; sağlık kontrolünde gösterir"]
  H -->|Evet| J{"Kural ve şirket için risk var mı?"}
  J -->|Hayır| K["Sistem: kurumsal risk açar, puan önerir"]
  J -->|Evet| L["Sistem: mevcut riski kullanır"]
  K --> M["Sistem: kural bağlarını eşitler, maruziyete riski yazar"]
  L --> M
  M --> Q["Sistem: yeni risk veya yeni etkilenen CI için risk sahibine bildirir; daha kritik CI eklendiyse riski yeniden değerlendirilmeli işaretler"]
  Q --> N["Risk sahibi: riski değerlendirir ve işler, bkz. Bölüm 04"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Sistem | Her CI'ı kapsam açısından denetler | Ortam `environments` listesinde olmalı (varsayılan Üretim), Çalışma durumu "Çalışıyor" olmalı ve CI bayat olmamalıdır. Kapsam dışı CI'ın açık maruziyetleri Giderildi olur |
| 2 | Sistem | Kuralları uygular (aşağıdaki tablo) | Her (CI, kural) çifti için tek kayıt tutulur. Yeni ihlalde kayıt açılır; giderilmiş kayıt yeniden açılır ve tespit zamanı yenilenir; açık kayıtta ayrıntı ve son denetim zamanı güncellenir. İhlali kalmayan açık kayıt Giderildi olur |
| 3 | Sistem | Açık maruziyetleri (kural, şirket) çiftine göre gruplar | Şirketi eşlenmemiş CI'lar için risk açılmaz |
| 4 | Sistem | Risk yoksa açar | Risk `cmdb:{kural}:{şirket}` kaynak referansıyla açılır, kod RSK- ile verilir, açılış denetim izine yazılır (SDV-İK-87). Risk sahibine `cmdb.exposure` bildirimi gider (SDV-İK-87a) |
| 5 | Sistem | CI bağlarını eşitler | Kural kaynaklı bağlar eklenir veya kaldırılır; elle bağlar korunur. Açık maruziyetlere risk yazılır. Açık maruziyeti kalmayan kural riskinin kural bağları silinir. Açık riske yeni CI eklendiyse risk sahibine bildirim gider; eklenen CI daha kritikse risk yeniden değerlendirilmeli işaretlenir (SDV-İK-88a) |
| 6 | Risk sahibi | Riski değerlendirir | Bölüm 04 süreci uygulanır; puan ilk açılıştan sonra kuralla değişmez |
| 7 | Kullanıcı | Risk kartında "Etkilenen CI'ları seç" | Elle bağlar küme olarak değişir (en çok 500); denetim izine LINK kaydı eklenir |
| 8 | Sistem | Kural verisi eksik CI'ları bulur | Kapsamdaki CI'da kuralın baktığı alan boşsa CI o kural için "veri eksik" sayılır; panoda "Kural verisi eksik" göstergesi, CI kartında uyarı ve sağlık kontrolünde madde oluşur (SDV-İK-85) |

**Kurallar (`cmdb.rules` varsayılanı).**

| Kural (ekrandaki ad) | Varsayılan CI sınıfları | Tetiklenme koşulu | Önerilen olasılık | Risk kategorisi |
|---|---|---|---|---|
| İS destek bitişi (`os_eos`) | Sunucu | İS destek bitişi ≤ bugün + uyarı günü (90; K-070) | 4 | Teknoloji (BT) |
| Uygulama destek bitişi (`app_eos`) | İş uygulaması, Uygulama, Veritabanı | Destek bitişi (uygulama / ürün) ≤ bugün + uyarı günü (90; K-070) | 3 | Teknoloji (BT) |
| Kritik yama gecikmesi (`patch`) | Sunucu, Veritabanı | Eksik kritik yama > 0 veya son yamadan bu yana > 35 gün | 4 | Bilgi güvenliği |
| Uzun süre yeniden başlatılmama (`uptime`) | Sunucu | Son yeniden başlatmadan bu yana > 100 gün | 3 | Teknoloji (BT) |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
  state "Açık" as open
  state "Giderildi" as resolved
  [*] --> open : Kural ihlali bulundu
  open --> resolved : İhlal kalmadı veya CI kapsam dışına çıktı
  resolved --> open : İhlal yeniden bulundu
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Açık | CI kuralı ihlal ediyor; ayrıntı metni ve tespit zamanı tutulur | Sistem | Kapsamdaki CI'da kural koşulu sağlanıyor |
| Giderildi | İhlal sona erdi; giderilme zamanı tutulur | Sistem | Koşul kalktı; CI bayat, üretim dışı veya çalışmıyor |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| SDV-İK-83 | Kurallar yalnızca `environments` listesindeki ortamda bulunan, Çalışma durumu "Çalışıyor" olan ve bayat olmayan CI'lara uygulanır | Politika parametresi (`cmdb.rules`, varsayılan Üretim) |
| SDV-İK-84 | Kural eşikleri, sınıfları, açık/kapalı durumu ve önerilen olasılığı `cmdb.rules` içinde tutulur. Politika varsayılanla kural içinde anahtar düzeyinde birleşir: yazılmayan anahtar (ör. `enabled`, `classes`) varsayılandan gelir. Kayıtta biçim doğrulanır: bilinmeyen anahtar, ortam veya sınıf; `warning_days` 0–730, `max_days` 0–3650, `likelihood` 1–5 dışı değer; metin olmayan `risk_owner` reddedilir (K-057). Destek bitişi kurallarında `warning_days` varsayılanı 90 gündür; kurulumda yazılmış ve hiç değiştirilmemiş politika bir kez güncellenir, Yöneticinin kaydettiği değer korunur (K-070) | Politika parametresi / sistem engeller |
| SDV-İK-85 | İlgili alanı boş olan CI maruziyet açmaz ama uyumlu da sayılmaz: destek bitişi yok; yama tarihi ve eksik yama yok; son açılış yok ise CI o kural için "veri eksik" sayılır. "Kural verisi eksik CI'lar" sağlık maddesi (orta), pano göstergesi ve CI kartı uyarısı hangi alanın boş olduğunu gösterir (K-070) | Sistem otomatik yapar / uyarır |
| SDV-İK-86 | Her (CI, kural) çifti için tek maruziyet kaydı tutulur. Kayıt kullanıcı tarafından açılamaz, değiştirilemez | Sistem engeller / otomatik yapar |
| SDV-İK-87 | (Kural, şirket) başına tek kurumsal risk açılır. Başlık "{kural başlığı} — {şirket}" biçimindedir. Neden–olay–sonuç metni kuraldan gelir. Sahip `risk_owner` kullanıcısıdır (boşsa ilk etkin Yönetici; K-050). Olasılık kuraldan, etki en kritik etkilenen CI'ın iş kritikliğinden gelir (Kritik 5, Yüksek 4, Orta 3, Düşük 2, boş 3). Başlıca etki alanı Operasyonel, gözden geçirme tarihi bugün + 30 gün, kaynak "CMDB kuralı"dır | Sistem otomatik yapar |
| SDV-İK-87a | Kural yeni risk açtığında veya açık kural riskine yeni CI eklendiğinde risk sahibine `cmdb.exposure` bildirimi gider (risk ve gün başına bir kez, etkilenen CI'ların listesiyle). Kapalı riske bildirim gitmez (K-070) | Sistem bildirir |
| SDV-İK-88 | Puan yalnızca ilk açılışta önerilir; sonraki değerlendirmeler risk puanını değiştirmez | Sistem otomatik yapar |
| SDV-İK-88a | Açık riske eklenen CI'ın iş kritikliğinden gelen etki önerisi, önceki etkilenen CI'lardan ve riskin kayıtlı etkisinden yüksekse risk "yeniden değerlendirilmeli" işaretlenir (K-066 işareti); neden CI'ı, önerilen ve kayıtlı etkiyi yazar ve risk sahibine bildirilir. Puan kendiliğinden değişmez (K-070) | Sistem uyarır |
| SDV-İK-89 | Şirketi eşlenmemiş CI maruziyet açar ama risk açmaz | Sistem otomatik yapar / uyarır |
| SDV-İK-90 | (Kural, şirket) için risk varsa, durumu ne olursa olsun yeniden kullanılır | Sistem otomatik yapar |
| SDV-İK-91 | Kural bağları her değerlendirmede açık maruziyetlere göre eşitlenir. Elle bağlar korunur. Açık maruziyeti kalmayan kural riskinin kural bağları kaldırılır, risk açık kalır | Sistem otomatik yapar |
| SDV-İK-92 | Açık ve işlemdeki bir kural riskinde etkilenen CI kalmadıysa sağlık kontrolünde "Etkilenen CI'ı kalmayan CMDB riskleri" (düşük önem) olarak görünür; kapatma kararı risk sahibindedir | Sistem uyarır / Prosedürel |
| SDV-İK-93 | Riske elle CI bağlamak için risk kaydında yazma yetkisi ve birim kapsamı gerekir. Liste en çok 500 CI içerir ve bulunmayan CI reddedilir | Sistem engeller |

### Kabuller

- `SDV-KB-29` Kural riskleri CI başına değil, şirket × kural düzeyinde toplanır. Etkilenen CI'lar riske bağlanır (K-019).
- `SDV-KB-30` Kural yalnızca ilk puanı önerir; sonraki değerlendirme ISO 31000'e göre risk sahibine aittir (K-019, Bölüm 04). Kritiklik artışında puan değişmez, yalnızca işaret konur (K-070).
- `SDV-KB-31` Maruziyet sistem kaydıdır. Maruziyet kayıtlarına yazan bir uç nokta yoktur; geçmiş, tespit ve giderilme zamanlarıyla kayıtta kalır.

### Varsayımlar

- `SDV-V-22` `risk_owner` etkin bir kullanıcıdır; K-050'den beri politika kaydında kullanıcı olmayan değer reddedilir, boşsa ilk etkin Yönetici kullanılır. Geçersizse (kullanıcı sonradan devre dışı kalırsa): kural riskleri ve bildirimler devre dışı kişiye gider; kayıt "Devre dışı veya erişim süresi dolmuş kullanıcıya atanmış açık kayıt" sağlık maddesinde görünür.
- `SDV-V-23` ServiceNow'daki iş kritikliği güncel tutulur. Geçersizse: ilk etki puanı yanlış önerilir.
- `SDV-V-24` Değerlendirme en az günde bir kez çalışır (gece görevi). Geçersizse: zamana bağlı kurallar (destek bitişi, yama yaşı, açık kalma süresi) geç tetiklenir.

### İstisnalar ve hata durumları

- "ci_ids tam sayı listesi olmalı (en çok 500)"; "Bulunamayan CI seçildi"; "Yalnızca kendi biriminizin kayıtlarını değiştirebilirsiniz" (kural riskinin birimi olmadığından Birim Kullanıcısı kural riskine elle CI bağlayamaz).
- Değerlendirmeyi Yönetici dışındaki biri başlatırsa: "Bu işlem için yetkiniz yok". Şirketsiz CI hata vermez; risk açılmaz ve durum sağlık kontrolünde görünür.

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| CI Risk Maruziyetleri (`tdr_ci_exposures`) | CI × kural bulgusu | CI, Kural, Durum, Ayrıntı, Tespit, Giderilme, Son denetim, risk | Yalnızca sistem yazar; (CI, kural) tekil |
| Riskten Etkilenen CI'lar (`tdr_risk_cis`) | Risk ↔ CI bağı | risk, CI, Bağlantı kaynağı (Elle / CMDB kuralı) | Kural bağları sistemce eşitlenir; (risk, CI) tekil |
| Risk Kaydı (`tdr_supplier_risks`) | Kural riski (Bölüm 04) | kaynak referansı `cmdb:{kural}:{şirket}`, kaynak "CMDB kuralı" | RSK- |
| Politika Parametreleri (`tdr_policies`) | Kurallar | `cmdb.rules` | Değişir |

### Kontroller, izlenebilirlik ve raporlama

- GRC Sağlık Kontrolü'nde "Şirketi eşlenmemiş CI'lar" (orta), "Kural verisi eksik CI'lar" (orta, K-070) ve "Etkilenen CI'ı kalmayan CMDB riskleri" (düşük) maddeleri bulunur.
- CMDB Panosu'nda kural bazında açık maruziyet (kapalı kurallar "Kapalı" ile işaretlenir) ve kapsam ile eşik metni yer alır. Genel Bakış'ta "Açık CI maruziyeti" göstergesi bulunur.
- CI kartında açık maruziyet uyarısı, kural verisi eksik uyarısı (K-070), maruziyet geçmişi, bağlı riskler (CMDB kuralı / Elle) ve bağımlı BİA'lar görünür. CMDB Panosu'nda "Kural verisi eksik" göstergesi bulunur.
- Yeni kural riski ve riske eklenen CI risk sahibine `cmdb.exposure` olayıyla bildirilir; kritiklik artışı riskte "yeniden değerlendirilmeli" işareti ve nedeniyle görünür (K-070).
- Risk açılışı (CREATE), elle bağ (LINK) ve Yöneticinin değerlendirmesi (EVALUATE) denetim izine yazılır. Maruziyet durum değişiklikleri ayrı iz bırakmaz; kayıttaki zamanlarla izlenir.

### Diğer süreçlerle bağ ve entegrasyon

Kural riski Bölüm 04'teki risk kaydına girer ve Risk Panosu'nda kaynak "CMDB kuralı" olarak sayılır. BİA kartı, bağımlı uygulamalardaki açık maruziyetleri gösterir (Bölüm 07).

### Açık noktalar ve öneriler

- `SDV-AN-38` **[Risk]** Kapatılmış bir kural riski yeniden kullanılır. Aynı (kural, şirket) için yeni ihlal çıktığında CI'lar kapalı riske bağlanır; risk yeniden açılmaz ve kimse uyarılmaz. Öneri: kapalı riskte yeniden açma ya da yeni risk açma kuralı ve risk sahibine bildirim. **Giderildi (2026-12-07):** RSK-AN-13 ile birlikte giderildi: kapatılmış kural riski yeniden kullanılmaz, kural yeniden tetiklenince yeni risk açılır ve eski riskin sahibine bildirim gider (K-048).
- `SDV-AN-39` **[Eksik]** Verisi olmayan CI uyumlu sayılır: destek bitişi, yama veya son açılış alanı boşsa kural dışında kalır. Öneri: "kural verisi eksik CI" göstergesi ve sağlık kontrolü maddesi. **Giderildi (2026-12-09):** Kural kapsamındaki CI'da kuralın baktığı alan boşsa CI "veri eksik" sayılır; panoda "Kural verisi eksik" göstergesi, CI kartında uyarı ve "Kural verisi eksik CI'lar" sağlık maddesi eklendi (K-070 md. 16). Test: `tests/test_bolum08_eksik.py` (CmdbKuralRiskleri).
- `SDV-AN-40` **[Risk]** `cmdb.rules` varsayılanla yalnızca üst düzeyde birleştirilir. Politikada bir kural kısmen yazılırsa (ör. yalnızca `max_days`) `enabled` ve `classes` değerleri düşer ve kural sessizce kapanır. Öneri: kural düzeyinde derin birleştirme ve doğrulayıcı. **Giderildi (2026-12-08):** `cmdb.rules` varsayılanla kural içinde anahtar düzeyinde birleşir; yalnızca `max_days` yazılan kural `enabled` ve `classes` değerlerini varsayılandan alır. Politika kaydında biçim doğrulanır (bilinmeyen anahtar, ortam, sınıf ve sınır dışı değerler 400) (K-057). Test: `tests/test_bolum08_surec_dokuman.py` (CmdbKurallari).
- `SDV-AN-41` **[Eksik]** Yeni maruziyet veya yeni kural riski için bildirim yoktur. Risk sahibi metin olduğundan iş İşlerim'e de düşmeyebilir (SDV-V-22). Öneri: `risk_owner` için kullanıcı veya grup eşlemesi ve bildirim. **Giderildi (2026-12-09):** Risk sahibi K-050'den beri `risk_owner` kullanıcısıdır ve iş İşlerim'e düşer. Kural yeni risk açtığında veya açık riske yeni CI eklendiğinde risk sahibine `cmdb.exposure` bildirimi gider (K-070 md. 17). Test: `tests/test_bolum08_eksik.py` (CmdbKuralRiskleri).
- `SDV-AN-42` **[Eksik]** Destek bitişi kurallarında uyarı günü varsayılan olarak 0'dır; destek bitmeden önce tespit yapılmaz, ancak ayrıntı metni "yaklaşıyor" durumunu destekler. Öneri: varsayılanı 90 gün gibi bir değere çekmek. **Giderildi (2026-12-09):** Destek bitişi kurallarında `warning_days` varsayılanı 90 gün oldu; kurulumda yazılmış ve hiç değiştirilmemiş politika bir kez güncellenir, kurum değeri `cmdb.rules` içinde değiştirebilir (K-070 md. 18). Test: `tests/test_bolum08_eksik.py` (CmdbKuralRiskleri).
- `SDV-AN-43` **[Eksik]** Etki puanı yalnızca ilk açılışta önerilir. Riske daha kritik bir CI eklendiğinde öneri güncellenmez ve uyarı verilmez. Öneri: "etkilenen CI kritikliği arttı" işareti. **Giderildi (2026-12-09):** Açık riske önceki CI'lardan ve kayıtlı etkiden daha kritik bir CI eklenince risk "yeniden değerlendirilmeli" işaretlenir ve nedeni yazılır; puan kendiliğinden değişmez (K-070 md. 17). Test: `tests/test_bolum08_eksik.py` (CmdbKuralRiskleri).

## 8.9 İzlenebilirlik

| Alt süreç | Kod (modül / kaynak) | Kararlar | Kılavuz |
|---|---|---|---|
| 8.1 Süreç kataloğu ve kategoriler | `core.py`: `process_categories`, `processes`, `_category_rules`, `_process_rules`, `suggest_abbreviation`, `process_abbreviation`, `CATEGORY_SEED`, `seed_categories`, `category_subtree`, `_category_cascade`, `process_reviews`, `review_process`, `process_health_checks`, `processes_to_review`; `insights.py`: `process_context`, `health`, `my_work`; `static/pages.js`: `processCategoryView`, `DETAILS.processes` | K-039, K-017, K-040, K-050, K-070 | 10-yonetici (Süreç kataloğu), 24-dokuman-ve-cmdb (Süreç tanımının gözden geçirilmesi), 00-baslarken (Haritalar) |
| 8.2 Girdi/çıktı ve Süreç Haritası | `core.py`: `process_flows`, `_flow_rules`, `_flow_end_rules`, `_flow_document_rules`; `insights.py`: `_flow_links`; `insights.py`: `process_map`; `static/pages.js`: `PAGES['process-map']`, `processBands`, `layoutProcesses`, `drawProcessDiagram`, `flowForm`, `DETAILS.process_flows` | K-039, K-070 | 10-yonetici, 00-baslarken, 14-goruntuleyici |
| 8.3 Doküman oluşturma, kodlama, klasörleme | `documents.py`: `documents`, `document_folders`, `document_files`, `document_blobs`, `assign_code`, `suggest_folder`, `_document_rules`, `_folder_rules`, `preview_code`, `upload`, `FOLDER_SEED`, `DEFAULT_POLICIES`, `_external_rules`, `folder_subtree`, `categories_without_folder`; `crud.next_number`; `files.valid_file`; `static/documents.js`: `newDocument`, `folderForm`, `rulesDialog` | K-017, K-020, K-040, K-070 | 24-dokuman-ve-cmdb (Klasörler, Doküman kodu), 10-yonetici (Doküman kütüphanesi kuralları) |
| 8.4 Onay akışı | `documents.py`: `transition` (submit, check, approve, reject), `_people_rules`, `_assignee_rules`, `_may_check`, `_may_approve`, `flow_days`, `flow_due`, `flow_reminders`, `health_checks`, `document_revisions`, `document_events`; `insights.py`: `my_work`; `notify.py`: `document.review`, `document.overdue`, günlük özet; `roles.py`: görev ayrılığı; `static/documents.js`: `approveDialog` | K-020, K-040, K-035, K-070 | 24-dokuman-ve-cmdb (Yaşam döngüsü) |
| 8.5 Gözden geçirme, revizyon, arşiv | `documents.py`: `transition` (revise, confirm_review, archive, propose_disposal, decide_disposal), `_years_later`, `reason_ref`, `linked_revisions`, `_propose_disposal`, `_decide_disposal`, `my_work_items`; `migrate.py`: göç 3 ve 4; `insights.py`: `health`, `calendar`, `my_work`; `static/documents.js`: `reviseDialog`, `archiveDialog`, `disposalDialog`, `docLinkedSection`, arşiv görünümü | K-040, K-070 | 24-dokuman-ve-cmdb (Gözden geçirme ve revizyon, Arşiv) |
| 8.6 Hiyerarşi, erişim, okundu beyanı bağı | `documents.py`: `_hierarchy`, `access`, `download`, `context_data`, `library`, `attestation_prior`, `renew_attestation`, `health_checks`; `compliance.py`: `attestation_campaigns`, `attestations`, `_campaign_rules`, `launch`; `static/documents.js`: Hiyerarşi sekmesi, `processDocTree` | K-040, K-020, K-039, K-070 | 24-dokuman-ve-cmdb (Hiyerarşi, Süreç bazlı erişim, Okundu beyanı) |
| 8.7 CMDB senkronu | `cmdb.py`: `cmdb_cis`, `cmdb_relations`, `cmdb_sync_runs`, `sync_servicenow`, `push_route`, `upsert_ci`, `_ci_rules`, `_relation`, `_relation_rules`, `_stale_relations`, `sync_freshness`, `sync_reminders`, `health_checks`, `mcp_test`, `status`, `DEFAULT_MAPPING`; `servicenow.py`: `Client.table`; `mcp_client.py`: `McpTableSource`; `cmdb_sync.py`; `integrations.py`: `servicenow_config`; `deploy/deploy.sh` (gece görevi); `static/pages.js`: `PAGES.cmdb`, `DETAILS.cmdb_cis`, `ciRelationDialog` | K-019, K-021, K-024, K-008, K-027, K-062, K-070 | 24-dokuman-ve-cmdb (Varlıklar, Senkron), 10-yonetici (Entegrasyonlar) |
| 8.8 CI risk kuralları ve maruziyet | `cmdb.py`: `ci_exposures`, `risk_cis`, `DEFAULT_RULES`, `RULE_TEXT`, `_hits`, `evaluate_rules`, `evaluate_route`, `risk_links`, `data_gaps`, `gap_items`, `_exposure_notice`, `_criticality_check`; `risks.py`: kaynak "CMDB kuralı", `flag_reassessment`; `insights.py`: `health` (CMDB maddeleri) | K-019, K-050, K-066, K-070 | 24-dokuman-ve-cmdb (CMDB Panosu) |
