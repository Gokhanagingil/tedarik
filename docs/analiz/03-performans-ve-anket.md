# 03. Tedarikçi performansı ve anketler

> Özet: Bu bölüm tedarikçinin hizmet ve ilişki performansının nasıl ölçüldüğünü anlatır. Kapsam: angajman bazında SLA
> tanımı ve dönemsel ölçüm (elle veya MCP ile), performans olay günlüğü, kriter ağırlıklı dönemsel değerlendirme ve skor
> kartı, kritikliğe bağlı değerlendirme ve anket takvimi, anket motoru (şablon, sürüm, koşullu soru, puanlama, kampanya,
> davet, anonimlik, sonuç) ve anket sonucundan risk kaydına aktarılan risk sinyali. Dayanak kararlar K-002 (performans
> angajmana bağlanır), K-006 (sıklıklar politikada), K-008 (MCP REST API'ye yazar), K-015 (iç otomatik kontroller),
> K-017 (kodlar sunucuda) ve K-044'tür (sayımlar yalnızca tedarikçi ilişkisini kapsar).

## 3.0 Bölüm bağlamı

| Alt süreç | Ne üretir | Bağlı olduğu |
|---|---|---|
| 3.1 SLA tanımı ve ölçümü | Angajman bazında hedef ve dönemlik "Hedef tuttu" sonucu | Angajman (Bölüm 02), MCP uygulaması |
| 3.2 Performans olay günlüğü | SLA ihlali, kesinti, gecikme, eskalasyon ve takdir kayıtları | Tedarikçi ve angajman (Bölüm 02), MCP uygulaması |
| 3.3 Dönemsel performans değerlendirmesi | Kriter bazında 1–5 puan, ağırlıklı skor, değerlendirme takvimi | Firma kritikliği (Bölüm 02), politika parametreleri (Bölüm 01) |
| 3.4 Anket şablonu tasarımı | Sürümlü, yayımlanınca donan soru seti | — |
| 3.5 Anket kampanyası ve dağıtım | Hedefler (tedarikçi / angajman), davetler, açık kampanya | 3.4, firma kritikliği |
| 3.6 Yanıt toplama, sonuç ve risk sinyali | 0–100 puanlı yanıtlar, sonuç analizi, risk sinyali | 3.5, Risk Kaydı (Bölüm 04) |

3.1–3.3 tedarikçinin nesnel ve dönemsel performansını, 3.4–3.6 iç kullanıcıların algısını ölçer; sonuçlar Firma 360'ta
(skor kartı, Anketler sekmesi) birleşir, değerlendirme ve anket sıklığı aynı takvimde izlenir. SLA, değerlendirme ve
anket kapsamı iç otomatik kontrollere veri sağlar (bkz. Bölüm 05); sinyalden açılan riskin kuralları Bölüm 04'tedir.

```mermaid
flowchart LR
  ANG["Angajman ve firma kritikliği - Bölüm 02"] --> P31
  ANG --> P33
  POL["Politika parametreleri - Bölüm 01"] --> P33
  POL --> P35
  MCP["MCP uygulaması - ServiceNow kaynaklı"] --> P31
  MCP --> P32
  XLS["Aktarım ekranı - SLA tanımı dosyası"] --> P31
  P31["3.1 SLA tanımı ve ölçümü"] --> SC["Firma 360 skor kartı ve Genel Bakış"]
  P32["3.2 Performans olay günlüğü"] --> SC
  P33["3.3 Dönemsel performans değerlendirmesi"] --> SC
  P33 --> TK["Değerlendirme takvimi ve GRC Takvimi"]
  P34["3.4 Anket şablonu tasarımı"] --> P35["3.5 Anket kampanyası ve dağıtım"]
  P35 --> IS["Anketlerim, İşlerim, günlük iş özeti"]
  P35 --> P36["3.6 Yanıt toplama, sonuç ve risk sinyali"]
  P36 --> TK
  P36 --> F360["Firma 360 Anketler sekmesi"]
  P36 --> RSK["Risk Kaydı - Bölüm 04"]
  P31 --> OTK["İç otomatik kontroller - Bölüm 05"]
  P33 --> OTK
  P36 --> OTK
```

Rol ayrımı (bölümün tamamında geçerli): **sistem rolleri** (Yönetici, Tedarikçi Yöneticisi, Birim Kullanıcısı,
Denetçi, Görüntüleyici) ve makine kimliği (MCP anahtarı) yetkiyi belirler. **Kayıt düzeyindeki görevler** (değerlendiren,
kaydeden, kampanya sahibi, yanıtlayan, ilişki sahibi) kayıttaki bir alandır ve kendi başına yetki vermez. Bu bölümde tek
istisna kampanya sahibidir: sahip, sistem rolü yetmese de kendi kampanyasının sonuçlarını görür (3.6).

---

## 3.1 SLA tanımı ve ölçümü

**Amaç.** Tedarikçiden alınan her hizmet için ölçülebilir hedef koymak, hedefin her dönem tutup tutmadığını sunucuda
nesnel biçimde hesaplamak ve sonucu skor kartına, panoya ve otomatik kontrole taşımak.

**Kapsam.** Dahil: SLA tanımı (`tdr_sla_definitions`), dönemlik ölçüm (`tdr_sla_measurements`), elle giriş, MCP ile
yazma, SLA tanımının dosyadan içe aktarımı, "Hedef tuttu" hesabı, SLA başarı oranı. Hariç: angajman ve sözleşme kaydı
(bkz. Bölüm 02), otomatik kontrolün bulgu açması (bkz. Bölüm 05), içe aktarma hattının genel kuralları (bkz. Bölüm 01).

**Dayanak.** ISO/IEC 20000-1 md. 8.3.3 Hizmet seviyesi yönetimi, md. 8.3.4 Tedarikçi yönetimi; ISO/IEC 27001 Ek A 5.22
Tedarikçi hizmetlerinin izlenmesi ve gözden geçirilmesi. K-002, K-007, K-008, K-009, K-017.

**Tetikleyiciler.** Yeni angajman veya sözleşmeyle hizmet seviyesinin belirlenmesi (kullanıcı); dönem sonu (aylık, üç
aylık, yıllık; takvim tetiklemesi yoktur, kullanıcı veya MCP uygulaması başlatır); MCP uygulamasının zamanlanmış
çalışması (entegrasyon).

**Girdiler / çıktılar.**
- Girdi: angajman, hedef değer, ölçü birimi, yön, dönem; dönem başlangıcı ve gerçekleşen değer; SLA tanımı dosyası.
- Çıktı: SLA kaydı (`SLA-0001`), ölçüm ve "Hedef tuttu" sonucu, Firma 360 "Son 12 ay" SLA başarısı, Genel Bakış "SLA
  başarısı (son 3 ay)", "SLA hedefleri art arda kaçırılmıyor" otomatik kontrolünün girdisi.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | SLA tanımlar, ölçüm girer ve düzeltir | SLA tanımı ve ölçüm yazma (tüm birimler) |
| Tedarikçi Yöneticisi | SLA tanımlarını açar, pasifleştirir, dosyadan içe aktarır; ölçüm girer | SLA tanımı yazma (`manage`), ölçüm yazma, Aktarım ekranı |
| Birim Kullanıcısı | Kendi biriminin aldığı hizmetin ölçümünü girer | SLA tanımını okur; ölçümü yalnızca SLA'nın angajmanının satın alan birimi kendi birimiyse yazar |
| Denetçi | Ölçümleri ve başarı oranını inceler | Salt okuma |
| Görüntüleyici | İzler | Salt okuma |
| MCP anahtarı (makine) | Kaynak sistemde dönemin değerini hesaplayıp yazar | SLA tanımı okuma; ölçüm okuma ve yazma, yalnızca `source=mcp` ile |
| Kaydeden (kayıt görevi, `recorded_by`) | Ölçümü son kaydeden kişi veya `mcp` | Sunucu yazar; yetki vermez |

### Süreç akışı

```mermaid
flowchart TD
  A["Tedarikçi Yöneticisi: angajman için SLA tanımı açar veya dosyadan içe aktarır"] --> B["Sistem: SLA kodunu üretir, birim, yön ve dönemi denetler"]
  B --> C{"Ölçüm nasıl gelir?"}
  C -->|Elle| D["Birim Kullanıcısı: dönem başlangıcını ve gerçekleşen değeri girer"]
  C -->|MCP| E["MCP uygulaması: değeri kaynakta hesaplar ve MCP kaynağıyla yazar"]
  D --> F["Sistem: birim kapsamını, SLA-dönem tekilliğini, etkin SLA, dönem hizası ve değer aralığını denetler"]
  E --> G["Sistem: kaynak beyanını ve tekrar korumasını denetler"]
  G --> F
  F --> H{"Yön Yüksek daha iyi mi?"}
  H -->|Evet| I["Sistem: gerçekleşen hedefe eşit veya büyükse Hedef tuttu"]
  H -->|Hayır| J["Sistem: gerçekleşen hedefe eşit veya küçükse Hedef tuttu"]
  I --> K["Sistem: kaydedeni, kayıt zamanını ve denetim izini yazar"]
  J --> K
  K --> M{"Hedef tuttu mu?"}
  M -->|Hayır| N["Sistem: olay günlüğüne SLA ihlali yazar, iş sahibine ve ilişki sahibine bildirir"]
  M -->|Evet| L["Sistem: skor kartı, pano ve otomatik kontrolde kullanır"]
  N --> L
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Tedarikçi Yöneticisi / Yönetici | Firmalar ve tedarikçiler → SLA Tanımları → + Yeni: Angajman, Ad, Birim (ölçü), Hedef değer, Yön, Dönem | Kodu `SLA-nnnn` olarak üretir; seçim listelerini ve zorunlu alanları denetler; denetim izine `CREATE` yazar |
| 1a | Tedarikçi Yöneticisi / Yönetici | (Alternatif) Yönetim → Aktarım → SLA Tanımları şablonunu doldurup önce deneme, sonra uygulama | Doğal anahtar (Angajman, Ad) ile eşleştirir; var olan kayıtta yalnızca boş alanları doldurur; satır sonuçlarını İçe Aktarım Kayıtları'nda saklar |
| 2 | MCP uygulaması | Ölçülecek SLA'ları okur (`active=1` süzgeciyle) | MCP anahtarına yalnızca okuma izni verir |
| 3a | Birim Kullanıcısı / Tedarikçi Yöneticisi / Yönetici | SLA Ölçümleri → + Yeni: SLA, Dönem başlangıcı, Gerçekleşen değer, Not | Birim kapsamını, tarih biçimini ve (SLA, dönem) tekilliğini denetler; SLA etkin, dönem başlangıcı SLA dönemine hizalı ve başlamış, değer birimin aralığında olmalı (PRF-İK-12) |
| 3b | MCP uygulaması | Ölçümü `source=mcp` ve işlem anahtarıyla gönderir | Kaynak beyanını denetler; aynı anahtar ve içerikle tekrar edilen istek ikinci kayıt üretmez |
| 4 | Sistem | — | "Hedef tuttu" alanını hesaplar; Kaydeden ve Kayıt zamanı alanlarını yazar; denetim izine yazar |
| 4a | Sistem | — | Hedef tutmadıysa olay günlüğüne "SLA ihlali" olayı yazar ve angajmanın iş sahibine ve tedarikçinin ilişki sahibine `sla.missed` bildirimi gönderir; düzeltmeyle hedefin altına düşen ölçümde de aynısı olur (PRF-İK-12a) |
| 5 | Kaydı yazabilen kullanıcı | Hatalı ölçümü düzenler | Hesabı SLA'nın o anki hedef ve yönüyle yeniler; Kaydeden'i güncelleyen kişi yapar |
| 6 | Tedarikçi Yöneticisi | Artık izlenmeyen SLA'da Aktif alanını kapatır | Kayıt silinmez; MCP listesinde (`active=1`) ve otomatik kontrolde dışarıda kalır; geçmiş ölçümler skor kartında sayılmaya devam eder |
| 7 | Sistem | — | Firma 360 "Son 12 ay" SLA başarısı, Genel Bakış "SLA başarısı (son 3 ay)", otomatik kontrol "SLA hedefleri art arda kaçırılmıyor" |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| PRF-İK-01 | SLA tanımı bir angajmana bağlıdır; Angajman, Ad ve Hedef değer zorunludur. Tedarikçiye doğrudan SLA tanımlanmaz. | Sistem engeller (K-002) |
| PRF-İK-02 | SLA kodu sunucuda `SLA-0001` biçiminde üretilir; istekte kod gönderilirse istek reddedilir. | Sistem otomatik yapar / engeller (K-017) |
| PRF-İK-03 | Birim (ölçü) Yüzde, Saat, Dakika, Adet; Yön Yüksek daha iyi, Düşük daha iyi; Dönem Aylık, Üç aylık, Yıllık değerlerinden biridir. Varsayılanlar Yüzde, Yüksek daha iyi, Aylık. | Sistem engeller |
| PRF-İK-04 | SLA tanımını yalnızca Tedarikçi Yöneticisi ve Yönetici yazar. | Sistem engeller |
| PRF-İK-05 | Bir SLA için aynı dönem başlangıcına ikinci ölçüm girilemez. | Sistem engeller (409) |
| PRF-İK-06 | "Hedef tuttu" sunucuda hesaplanır: Yüksek daha iyi ise gerçekleşen ≥ hedef, Düşük daha iyi ise gerçekleşen ≤ hedef. Hedefe eşit değer tutmuş sayılır. Alan istemciden yazılamaz. | Sistem otomatik yapar |
| PRF-İK-07 | Hesap kaydetme anındaki hedef ve yönle yapılır. SLA tanımı sonradan değişirse eski ölçümler yeniden hesaplanmaz; yalnızca güncellenen ölçüm yeni tanımla hesaplanır. | Sistem otomatik yapar |
| PRF-İK-08 | Kaydeden ve Kayıt zamanı her kaydetmede (ekleme ve güncelleme) sunucuda yazılır; kayıt son güncelleyeni gösterir. | Sistem otomatik yapar |
| PRF-İK-09 | MCP anahtarı ölçümü yalnızca `source=mcp` beyanıyla ekler veya günceller; aksi 403. SLA tanımını yazamaz. | Sistem engeller (K-008) |
| PRF-İK-10 | Birim Kullanıcısı yalnızca SLA'nın bağlı olduğu angajmanın satın alan birimi kendi birimlerinden biriyse ölçüm yazar. Angajmanı kullanan diğer birimler bu kapsama girmez. | Sistem engeller |
| PRF-İK-11 | SLA tanımları Aktarım ile XLSX/CSV dosyasından içe alınır (en çok 5000 satır; veri yazmayan deneme çalıştırması seçeneğiyle). Var olan kayıtta portalda girilmiş değer ezilmez. SLA ölçümü için içe aktarım yoktur. | Sistem otomatik yapar (K-007) |
| PRF-İK-12 | Ölçümün dönem başlangıcı SLA dönemine hizalıdır: Aylık SLA'da ayın, Üç aylık SLA'da çeyreğin (1 Ocak, 1 Nisan, 1 Temmuz, 1 Ekim), Yıllık SLA'da yılın ilk günü. Henüz başlamamış döneme ve pasif SLA'ya ölçüm girilmez. Değer eksi olamaz; Yüzde biriminde 0–100 aralığındadır. Değer aralığı SLA hedef değerine ve ölçüm düzeltmesine de uygulanır. | Sistem engeller (K-065) |
| PRF-İK-12a | Hedefi tutmayan ölçüm (yeni kayıtta veya düzeltmeyle hedefin altına düştüğünde) `sla.missed_event` açıksa (varsayılan) olay günlüğüne tür SLA ihlali, Önem Orta, referans `<SLA kodu>:<dönem başlangıcı>` olan bir olay yazar; aynı referansla ikinci olay açılmaz. Angajmanın iş sahibine ve tedarikçinin ilişki sahibine `sla.missed` bildirimi gider (işlemi yapan kişi hariç). Sistem yolu (demo yüklemesi, geçmiş veri) olayı yazar, bildirim göndermez. | Sistem otomatik yapar / Politika parametresi (K-065) |
| PRF-İK-13 | SLA ve ölçüm silinmez; SLA Aktif alanıyla pasifleştirilir. | Sistem engeller (silme uç noktası yok, K-009) |
| PRF-İK-14 | Etkin bir SLA'nın dönem başlangıcına göre son iki ölçümünün ikisi de hedefi tutmamışsa "SLA hedefleri art arda kaçırılmıyor" otomatik kontrolü başarısız olur. | Sistem uyarır / işaretler (kontrol çalıştırıldığında, K-015) |
| PRF-İK-15 | SLA başarı oranı = hedef tutan ölçüm / toplam ölçüm × 100 (bir basamak). Skor kartında dönem başlangıcı son 12 ay içinde olan, Genel Bakış'ta son 3 ay içinde olan ölçümler sayılır; pasif SLA'ların ölçümleri dahildir. | Sistem otomatik yapar |

### Kabuller

- `PRF-KB-01` SLA angajman düzeyinde tanımlanır ve tedarikçi düzeyinde yalnızca özetlenir; aynı tedarikçinin farklı
  birimlere verdiği hizmetler ayrı hedeflerle izlenir (K-002).
- `PRF-KB-02` Portal kaynak sisteme bağlanmaz; otomatik ölçümün hesaplanması ve kaynak veri kalitesi MCP uygulamasının
  sorumluluğundadır. Eksik veya hatalı kaynak verisi ölçüm olarak yazılmaz, insan incelemesine aktarılır (K-008,
  MCP sözleşmesi Akış 1).
- `PRF-KB-03` "Hedef tuttu" ikili bir sonuçtur; tolerans bandı, kısmi uyum veya ceza hesabı yoktur.
- `PRF-KB-04` Ölçüm, değiştirilemez kayıt değildir; düzeltme kaydın güncellenmesiyle yapılır ve denetim izinde görünür.

### Varsayımlar

- `PRF-V-01` Kaynak sistemdeki SLA hesabı onaylı bir sorguyla dönem başına tek değer üretir. Geçersizse: MCP aynı dönem
  için ikinci değer gönderdiğinde 409 alır; düzeltme insan müdahalesi ister ve portaldaki değer kaynakla uyuşmaz.
- `PRF-V-02` Elle ölçüm girenler dönem başlangıcını SLA dönemine uygun (ayın, çeyreğin veya yılın ilk günü) girer.
  Geçersizse: aynı dönem farklı tarihlerle iki kez girilebilir, tekillik kuralı devreye girmez ve başarı oranı bozulur.
  K-065 ile sistem hizalamayı denetler (PRF-İK-12).
- `PRF-V-03` Her hizmet hedefi tek bir sayı ve yönle ifade edilebilir. Geçersizse: aralık hedefi (ör. "2 ile 4 saat
  arası") veya çok bileşenli hedef bugünkü modelle tanımlanamaz.

### İstisnalar ve hata durumları

- Zorunlu alan boşsa "Zorunlu alan eksik: …"; seçim listesi dışı değer için "unit şunlardan biri olmalı: …" (aynı
  biçim `direction`, `period`, `source` için).
- Kod, Hedef tuttu, Kaydeden veya Kayıt zamanı istekte gönderilirse "Bu alanlar sunucu tarafından yazılır: …" (400).
- Aynı SLA ve dönem için ikinci ölçüm: "Kayıt çakışması veya geçersiz ilişki" (409). Geri dönüş: var olan ölçümü açıp
  düzenlemek.
- Tarih biçimi hatası: "period_start: tarih YYYY-AA-GG biçiminde olmalı".
- Dönem hizası: "period_start: Aylık SLA'da dönem başlangıcı ayın ilk günü olmalı (ör. 2026-10-01)" (Üç aylık ve Yıllık için çeyreğin veya yılın ilk günü); gelecek dönem: "period_start: Henüz başlamamış döneme ölçüm girilmez"; pasif SLA: "sla_id: SLA-0001 pasif; pasif SLA'ya ölçüm girilmez …"; aralık dışı değer: "actual_value: Yüzde biriminde değer 0–100 arasında olmalı" veya "actual_value: değer eksi olamaz" (400).
- Birim Kullanıcısı başka birimin SLA'sına ölçüm girerse "Yalnızca kendi biriminizin kayıtlarını değiştirebilirsiniz"
  (403); SLA tanımı yazmaya çalışırsa "Bu işlem için yetkiniz yok".
- MCP anahtarı `source=mcp` olmadan yazarsa "MCP anahtarı yalnızca source=mcp ile kayıt yazabilir"; SLA tanımı yazarsa
  "MCP anahtarı bu işleme yetkili değil" (403).
- MCP aynı işlem anahtarını farklı içerikle tekrar gönderirse "Bu işlem anahtarı farklı bir istek için zaten
  kullanılmış" (409); aynı içerikle tekrar 200 ve `replayed: true` döner.
- İçe aktarımda hatalı satır diğer satırları durdurmaz; satır "hata" olarak ve iletisiyle kaydedilir.

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| SLA Tanımları (`tdr_sla_definitions`) | Angajman bazında hizmet seviyesi hedefi | `engagement_id`, `name`, `unit`, `target_value`, `direction`, `period`, `active`; (angajman, kod) tekil | Değiştirilebilir / `SLA-` |
| SLA Ölçümleri (`tdr_sla_measurements`) | Dönemlik gerçekleşen değer ve sonuç | `sla_id`, `period_start`, `actual_value`, `met` (sunucu), `source` (Elle, İçe aktarım, MCP), `note`, `recorded_by`, `recorded_at`; (SLA, dönem) tekil | Değiştirilebilir, silinemez / kodsuz |
| İçe Aktarım Kayıtları ve Satırları (`tdr_import_batches`, `tdr_import_rows`) | SLA tanımı aktarımının sonucu | tür, dosya, özet, satır sonucu | Satırlar değişmez (bkz. Bölüm 01) |
| Politika Parametreleri (`tdr_policies`) | Hedef tutmayan ölçümde olay | `sla.missed_event` (varsayılan açık) | Yönetici değiştirir (bkz. Bölüm 01) |
| Politika Parametreleri (`tdr_policies`) | SLA başarı oranı renk eşikleri | `sla.rate_thresholds` (varsayılan yeşil 95, sarı 85; K-074) | Yönetici değiştirir (bkz. Bölüm 01) |

### Kontroller, izlenebilirlik ve raporlama

- Denetim izi: her ekleme ve güncelleme `CREATE` / `UPDATE` (kişi veya `mcp`, gövdeyle); içe aktarım `IMPORT`.
- Kaynak izi: ölçümde `source` ve `note` (MCP sözleşmesinde onaylı sorgu adı) tutulur.
- Göstergeler: Firma 360 → Özet → "Son 12 ay" bölümünde "SLA başarısı" göstergesi (≥ %95 iyi, ≥ %85 orta; eşikler
  arayüzde sabit); Genel Bakış → Tedarikçi yönetimi → "SLA başarısı (son 3 ay)" kartı (aynı eşikler, tıklanınca SLA
  Ölçümleri listesi).
- Liste süzgeçleri: SLA Tanımları'nda Angajman; SLA Ölçümleri'nde SLA ve Hedef tuttu.
- Otomatik kontrol: "SLA hedefleri art arda kaçırılmıyor" (`supplier.sla`, PRF-İK-14); sonuç, sorgu özetiyle kanıt
  olarak kaydedilir (bkz. Bölüm 05).
- Hedef tutmayan ölçüm olay günlüğüne "SLA ihlali" olayı yazar ve `sla.missed` bildirimi üretir (PRF-İK-12a); İşlerim kaydı üretmez.

### Diğer süreçlerle bağ ve entegrasyon

- Angajman (Bölüm 02) SLA'nın tek bağıdır; angajman ayrıntısında SLA Tanımları, SLA ayrıntısında SLA Ölçümleri ilişkili
  liste olarak görünür.
- MCP (K-008): Akış 1'de MCP uygulaması `sla_definitions` okur, `sla_measurements` yazar; tekrar koruması işlem anahtarıyla
  sağlanır.
- Aktarım (K-007): yalnızca SLA tanımı içe alınır; SLA tanımı ve ölçümleri dışa aktarım listesindedir.
- Skor kartı (3.3) ve otomatik kontroller (Bölüm 05) ölçümleri okur.
- Performans olay günlüğü (3.2): hedefi tutmayan ölçüm "SLA ihlali" olayını kendiliğinden yazar.

### Açık noktalar ve öneriler

- `PRF-AN-01` **[Çelişki]** Tedarikçi yönetimi kılavuzu ölçümlerin "dosyayla (Yönetim → Aktarım)" gelebileceğini
  söyler; Aktarım ekranı yalnızca SLA tanımını içe alır, `source=import` değeri hiçbir yolda üretilmez. Öneri: SLA kodu
  ve dönem başlangıcı doğal anahtarlı ölçüm içe aktarımı ekleyin (kaynak sunucuda "İçe aktarım" yazılsın) veya
  kılavuzu düzeltin. **Giderildi (2026-12-08):** Kılavuz ölçümlerin elle veya MCP ile girildiğini, Aktarım ekranının yalnızca SLA tanımını aldığını söyler; ölçüm içe aktarımı eklenmedi (K-060 md. 20). Metin düzeltmesi; davranış değişmedi.
- `PRF-AN-02` **[Risk]** Ölçüm her zaman güncellenebilir; Kaydeden alanı son güncelleyenle değişir ve MCP anahtarı
  `source=mcp` vererek elle girilmiş bir ölçümü değiştirebilir. Öneri: ölçümü KRİ değerleri gibi değişmez yapın;
  düzeltme gerekçeli yeni kayıt veya ayrı düzeltme kaydıyla yapılsın; MCP yalnızca kendi kaynağındaki ölçüme dokunsun. **Giderildi (2026-12-07):** SLA ölçümü kaydedildikten sonra değiştirilmez; genel güncelleme ucu kaldırıldı (K-052). Düzeltme ölçüm kartındaki **Düzelt** düğmesiyle (API: `POST /sla_measurements/{id}/correct`) yeni değer ve en az 20 karakter gerekçeyle yapılır. "Karşılandı" yeniden hesaplanır. Eski ve yeni değer, hedef sonucu, kaynak, gerekçe, düzelten ve zaman değişmez `sla_measurement_corrections` satırına yazılır. Kaydeden alanı korunur; ölçümde düzelten ve düzeltme zamanı görünür. MCP anahtarı yalnızca kendi yazdığı ölçümü düzeltir; kişinin düzelttiği ölçümün kaynağı Elle olur ve MCP onu artık değiştiremez.
- `PRF-AN-03` **[Risk]** Kaynak (Elle, İçe aktarım, MCP) insan kullanıcı için doğrulanmaz; kullanıcı formda "MCP"
  seçebilir ve kaynak izi güvenilmez olur. Öneri: kullanıcı oturumundaki kayıtta kaynağı sunucuda "Elle" yazın. **Giderildi (2026-12-07):** Kaynak sunucuda yazılır (K-052). Kullanıcı oturumundaki yeni ölçüm ve olayda kaynak Elle olur; kullanıcı MCP veya İçe aktarım gönderirse kayıt reddedilir. Arayüz kaynak alanını formda göstermez. MCP anahtarı yalnızca `source=mcp` ile yazar ve yalnızca kendi yazdığı kaydı değiştirir. Var olan kaydın kaynağı değiştirilemez.
- `PRF-AN-04` **[Eksik]** Dönem başlangıcının SLA dönemine hizalanması, gelecekteki dönem, pasif SLA'ya ölçüm ve Yüzde
  biriminde 0–100 aralığı denetlenmez. Öneri: `before_save` kancasında bu dört kuralı uygulayın. **Giderildi (2026-12-09):** Pasif SLA'ya ve henüz başlamamış döneme ölçüm girilmez; dönem başlangıcı SLA dönemine hizalı olmalıdır (ayın, çeyreğin veya yılın ilk günü). Değer eksi olamaz, Yüzde biriminde 0–100 arasındadır; aynı aralık SLA hedef değerine ve ölçüm düzeltmesine de uygulanır (K-065 md. 1).
- `PRF-AN-05` **[Eksik]** Hedef tutmayan ölçüm yalnızca otomatik kontrol çalıştırıldığında görünür; olay günlüğüne
  "SLA ihlali" düşmez, angajmanın iş sahibine bildirim gitmez. Öneri: hedef tutmayan ölçümde olay kaydı önerisi ve
  bildirim olayı (ör. `sla.missed`) ekleyin. **Giderildi (2026-12-09):** Hedefi tutmayan ölçüm (düzeltmeyle hedefin altına düşen dahil) olay günlüğüne kendiliğinden "SLA ihlali" olayı yazar; referans SLA kodu ve dönemdir, aynı dönem için ikinci olay açılmaz. Angajmanın iş sahibine ve tedarikçinin ilişki sahibine yeni `sla.missed` bildirimi gider. Kurum olay yazmayı `sla.missed_event` parametresiyle kapatabilir; bildirim yine gider (K-065 md. 2).
- `PRF-AN-06` **[Karar bekliyor]** SLA başarı göstergesinin renk eşikleri (%95, %85) arayüz kodunda sabittir; proje
  kuralı süreç eşiklerinin `policies` tablosunda tutulmasını ister. Öneri: `sla.rate_thresholds` politika parametresi. **Giderildi (2026-12-09):** Eşikler `sla.rate_thresholds` politikasındadır (varsayılan yeşil %95, sarı %85; sarı < yeşil doğrulanır). Firma 360 SLA göstergesi ve Genel Bakış SLA kartı eşikleri sunucudan alır. Kurum eşikleri Politika Parametreleri'nden değiştirir (K-074 md. 1).

---

## 3.2 Performans olay günlüğü

**Amaç.** Tedarikçiyle yaşanan olumlu ve olumsuz olayları (SLA ihlali, kesinti, gecikme, eskalasyon, takdir) tarih,
önem ve referansla kaydetmek; olay sayılarını skor kartına ve panoya taşımak.

**Kapsam.** Dahil: Performans Olayları (`tdr_performance_events`) kaydı, elle ve MCP ile yazma, olay sayımları. Hariç:
ITSM olay yönetimi ve kurumsal olay/kayıp kaydı (bkz. Bölüm 04), iş sürekliliği krizi (bkz. Bölüm 07).

**Dayanak.** ISO/IEC 27001 Ek A 5.22 Tedarikçi hizmetlerinin izlenmesi ve gözden geçirilmesi; ISO/IEC 20000-1 md. 8.3.4
Tedarikçi yönetimi. K-008, K-009.

**Tetikleyiciler.** Tedarikçi kaynaklı bir olayın yaşanması veya takdir edilmesi (kullanıcı); ITSM'de tedarikçiye bağlı
olay kaydı (MCP entegrasyonu).

**Girdiler / çıktılar.**
- Girdi: tedarikçi, isteğe bağlı angajman, olay türü, önem, olay zamanı, açıklama, referans (ör. olay numarası).
- Çıktı: olay kaydı; skor kartında son 12 ay olay sayısı (türe göre); pano yanıtında son 90 gün olay sayısı.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Tedarikçi Yöneticisi | Olay kaydeder, düzeltir | Yazma (tüm birimler) |
| Birim Kullanıcısı | Kendi biriminin tedarikçi olaylarını kaydeder | Yazma; angajman seçiliyse angajmanın satın alan birimi, seçili değilse tedarikçinin herhangi bir angajmanının satın alan birimi kendi birimi olmalı |
| Denetçi, Görüntüleyici | İnceler | Salt okuma |
| MCP anahtarı | ITSM olaylarını aktarır | Okuma ve yazma, yalnızca `source=mcp` ile |
| Kaydeden (kayıt görevi, `recorded_by`) | Olayı ilk kaydeden | Sunucu ilk kayıtta yazar, değişmez |

### Süreç akışı

```mermaid
flowchart TD
  A["Kullanıcı veya MCP: tedarikçi olayını fark eder"] --> B{"Kaynak MCP mi?"}
  B -->|Evet| C["MCP uygulaması: tedarikçiyi kaynak sistem kimliğiyle eşler"]
  C --> D["MCP uygulaması: olayı MCP kaynağı ve işlem anahtarıyla yazar"]
  B -->|Hayır| E["Birim Kullanıcısı: Performans Olayları ekranında olay açar"]
  D --> F["Sistem: tür, önem, saat dilimli zaman, kaynak beyanını ve referans tekilliğini denetler"]
  S["Sistem: hedefi tutmayan SLA ölçümünden SLA ihlali olayı - 3.1"] --> F
  E --> G["Sistem: birim kapsamını denetler"]
  G --> F
  F --> H["Sistem: Kaydeden alanını yazar ve denetim izine kaydeder"]
  H --> I["Sistem: skor kartında ve pano yanıtında türe göre sayar"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | MCP uygulaması | Kaynak sistemdeki tedarikçi numarasıyla Kaynak sistem kimlikleri (`source_refs`) kaydından portal tedarikçisini bulur | MCP'ye okuma izni |
| 2 | MCP uygulaması | `performance_events` kaydını `source=mcp` ve işlem anahtarıyla yazar | Kaynak beyanı, tekrar koruması, alan denetimi; aynı tedarikçide aynı referanslı olay varsa 409 ve var olan olayın numarası (PRF-İK-22a) |
| 3 | Birim Kullanıcısı / Tedarikçi Yöneticisi / Yönetici | Firmalar ve tedarikçiler → Performans Olayları → + Yeni: Tedarikçi, Angajman, Olay türü, Önem, Olay zamanı, Açıklama, Referans | Tedarikçi seçicisinde yalnızca tedarikçi ilişkisi olan firmalar listelenir (arayüz); sunucu birim kapsamını denetler |
| 4 | Sistem | — | Zamanı UTC'ye çevirir; Kaydeden'i yazar; denetim izine `CREATE` yazar |
| 5 | Kaydı yazabilen kullanıcı | Gerekirse olayı düzenler | Kaydeden değişmez; değişiklik `UPDATE` olarak izlenir |
| 6 | Sistem | — | Skor kartı son 12 ay olay sayılarını türe ve öneme göre, pano yanıtı son 90 gün olay sayılarını türe göre döndürür; Firma 360 "Son 12 ay" bölümü olay özetini gösterir |
| 7 | Sistem | — | Hedefi tutmayan SLA ölçümünden "SLA ihlali" olayını kendiliğinden yazar (Kaydeden `system`, kaynak ölçümün kaynağı; PRF-İK-22) |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| PRF-İK-16 | Olay bir tedarikçiye bağlıdır; Tedarikçi, Olay türü, Olay zamanı ve Açıklama zorunludur; Angajman isteğe bağlıdır. | Sistem engeller |
| PRF-İK-17 | Olay türü SLA ihlali, Olay / kesinti, Teslim gecikmesi, Eskalasyon, Takdir, Diğer; Önem Düşük, Orta, Yüksek, Kritik (varsayılan Orta). | Sistem engeller |
| PRF-İK-18 | Olay zamanı saat dilimli ISO 8601 olmalıdır ve UTC'ye çevrilerek saklanır; yalnızca tarih verilirse günün başı (UTC) alınır. | Sistem engeller / otomatik yapar |
| PRF-İK-19 | Kaydeden ilk kayıtta oturumdaki kullanıcıdır (MCP'de `mcp`), sonradan değiştirilemez. | Sistem otomatik yapar |
| PRF-İK-20 | MCP anahtarı olayı yalnızca `source=mcp` beyanıyla ekler veya günceller. | Sistem engeller (K-008) |
| PRF-İK-21 | Birim Kullanıcısı kapsamı: angajman seçiliyse angajmanın satın alan birimi, seçilmemişse tedarikçinin angajmanlarının satın alan birimleri. Angajmanı olmayan tedarikçiye Birim Kullanıcısı olay giremez. | Sistem engeller |
| PRF-İK-22 | Hedefi tutmayan SLA ölçümü "SLA ihlali" olayını kendiliğinden yazar (referans `<SLA kodu>:<dönem başlangıcı>`, Önem Orta, Kaydeden `system`); `sla.missed_event` kapalıysa olayı açmak kullanıcıya kalır (bkz. PRF-İK-12a). | Sistem otomatik yapar / Politika parametresi (K-065) |
| PRF-İK-22a | Dış referans (ör. ITSM olay numarası) aynı tedarikçide tekildir; büyük/küçük harf ve Türkçe karakter farkı gözetilmez. Kaynağı ne olursa olsun (Elle, MCP) aynı referansla ikinci olay kaydedilmez; yanıt var olan olayın numarasını verir. Referanssız olay ve başka tedarikçideki aynı referans serbesttir. | Sistem engeller (409, K-065) |
| PRF-İK-23 | Olay silinmez. | Sistem engeller (K-009) |

### Kabuller

- `PRF-KB-05` Olay günlüğü olumlu (Takdir) ve olumsuz olayları aynı kayıtta tutar; olaylar puana dönüşmez, yalnızca
  türe göre sayılır.
- `PRF-KB-06` Olay kaydının durum, kök neden veya çözüm alanı yoktur; olayın yönetimi kaynak sistemde (ITSM) yürür,
  portal yalnızca tedarikçi performansı açısından iz tutar (K-008).

### Varsayımlar

- `PRF-V-04` Tedarikçi kaynaklı olayların çoğu ITSM'den MCP ile gelir ve elle girenler aynı olayı ikinci kez girmez.
  Geçersizse: aynı referans iki kez sayılır, skor kartındaki olay sayıları şişer. K-065 ile aynı referans ikinci kez
  kaydedilmez (PRF-İK-22a).
- `PRF-V-05` Kaynak sistemdeki tedarikçi kimlikleri Kaynak sistem kimlikleri kaydında eşlenmiştir. Geçersizse: MCP
  olayı tedarikçiye bağlayamaz ve yazamaz; olay portalda görünmez.

### İstisnalar ve hata durumları

- Saat dilimsiz zaman: "occurred_at: zaman saat dilimli ISO 8601 olmalı (ör. 2026-11-13T09:00:00+03:00)".
- Geçersiz tür veya önem: "event_type şunlardan biri olmalı: …".
- Birim dışı kayıt: "Yalnızca kendi biriminizin kayıtlarını değiştirebilirsiniz" (403).
- Kaydeden gönderilirse: "Bu alanlar sunucu tarafından yazılır: recorded_by".
- MCP kaynak beyanı eksik: "MCP anahtarı yalnızca source=mcp ile kayıt yazabilir" (403).
- Aynı referans: "Bu tedarikçide INC0042 referanslı olay zaten var (olay #12); aynı olayı ikinci kez kaydetmeyin, var olan kaydı güncelleyin" (409). Geri dönüş: iletideki olayı açıp güncellemek.

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Performans Olayları (`tdr_performance_events`) | Tedarikçi olay günlüğü | `supplier_id`, `engagement_id`, `event_type`, `severity`, `occurred_at`, `description`, `reference`, `source`, `recorded_by` | Değiştirilebilir, silinemez / kodsuz |

### Kontroller, izlenebilirlik ve raporlama

- Denetim izi: `CREATE` / `UPDATE`; kaynak (`source`) ve dış referans (`reference`) alanları.
- Liste süzgeçleri: Tedarikçi, Olay türü, Önem; angajman ayrıntısında ilişkili liste.
- Skor kartı API'si son 12 ay olay sayılarını türe ve öneme göre (`events`, `events_by_severity`, `events_total`),
  pano yanıtı son 90 gün olay sayılarını türe göre döndürür. Firma 360 → Özet → "Son 12 ay" bölümü olay toplamını,
  önem ve tür kırılımını ve "Olayları listele" bağlantısını gösterir; Genel Bakış göstermez.

### Diğer süreçlerle bağ ve entegrasyon

- MCP sözleşmesi Akış 2 (olay yazma) ve Akış 3 (tedarikçi eşleme).
- Dışa aktarım listesinde yer alır; içe aktarımı yoktur.
- Kurumsal olay ve kayıp kayıtları ayrı süreçtir (bkz. Bölüm 04); aralarında kayıt bağı yoktur.

### Açık noktalar ve öneriler

- `PRF-AN-07` **[Risk]** Olayda (ve 3.3'te değerlendirmede) seçilen angajmanın kayıttaki tedarikçiye ait olduğu
  denetlenmez. Öneri: `before_save` kancasında angajmanın tedarikçisini doğrulayın veya tedarikçiyi angajmandan alın. **Giderildi (2026-12-07):** Performans olayında ve değerlendirmede angajman seçilirse, angajmanın kayıttaki tedarikçiye ait olduğu yeni kayıtta ve tedarikçi veya angajman değiştiğinde denetlenir (K-052). Başka tedarikçinin angajmanı seçilirse kayıt, angajmanın kodunu gösteren iletiyle reddedilir.
- `PRF-AN-08` **[Çelişki]** Tedarikçi yönetimi kılavuzu angajman, SLA, performans değerlendirmesi ve anketin "yalnızca
  bu ilişkisi olan firmada açılır" dediğini yazar; sunucu bunu yalnızca angajmanda denetler. Performans olayı,
  performans değerlendirmesi ve anket hedefi (seçerek ekleme) tedarikçi ilişkisi olmayan firmaya API ile açılabilir;
  süzme yalnızca arayüz seçicisindedir (K-044). Öneri: üç kaynakta `is_supplier` denetimi. **Giderildi (2026-12-07):**
  üç kaynak da sunucuda tedarikçi ilişkisi ister (`firms.require_supplier`).
- `PRF-AN-09` **[Eksik]** Aynı dış referansla (ör. aynı olay numarası) ikinci olay engellenmez. Öneri: (kaynak,
  referans) tekilliği veya MCP için `reference` ile eşleştirip güncelleme. **Giderildi (2026-12-09):** Dış referans aynı tedarikçide tekildir (büyük/küçük harf farkı gözetilmez); elle veya MCP ile aynı referansla ikinci olay 409 alır ve ileti var olan olayın numarasını verir. MCP bu numarayla var olan olayı günceller; referanssız olaylar ve başka tedarikçideki aynı referans etkilenmez (K-065 md. 3).
- `PRF-AN-10` **[Eksik]** Olay sayıları skor kartı ve pano yanıtında hesaplanır ama ekranda gösterilmez. Öneri: Firma 360
  "Son 12 ay" bölümüne önem ve türe göre olay özeti ekleyin. **Giderildi (2026-12-09):** Firma 360 → Özet → "Son 12 ay" bölümü son 12 ayın olay toplamını, öneme ve türe göre sayılarını ve olay listesine bağlantıyı gösterir. Skor kartı yanıtına `events_by_severity` ve `events_total` eklendi (K-065 md. 4).

---

## 3.3 Dönemsel performans değerlendirmesi

**Amaç.** Tedarikçiyi belirli bir dönem için kurumca tanımlanmış ağırlıklı kriterlerle 1–5 arası puanlamak, sonucu
skor kartında özetlemek ve değerlendirmenin kritikliğe göre zamanında yapılıp yapılmadığını izlemek.

**Kapsam.** Dahil: Değerlendirme Kriterleri (`tdr_review_criteria`), Performans Değerlendirmeleri
(`tdr_performance_reviews`), Değerlendirme Puanları (`tdr_review_scores`), tedarikçi skor kartı, değerlendirme takvimi
ve "Kritik tedarikçi değerlendirmeleri zamanında" otomatik kontrolü. Hariç: tedarikçi kritikliğinin belirlenmesi (bkz.
Bölüm 02), otomatik kontrolün bulgu yönetimi (bkz. Bölüm 05), politika parametresi yönetimi (bkz. Bölüm 01).

**Dayanak.** ISO 9001 md. 8.4 Dışarıdan sağlanan süreç, ürün ve hizmetlerin kontrolü; ISO/IEC 27001 Ek A 5.22
Tedarikçi hizmetlerinin izlenmesi ve gözden geçirilmesi; ISO/IEC 20000-1 md. 8.3.4 Tedarikçi yönetimi. K-006, K-015,
K-044.

**Tetikleyiciler.** Değerlendirme takviminde vadenin yaklaşması veya geçmesi (politika sıklığı); kullanıcı kararı;
"Kritik tedarikçi değerlendirmeleri zamanında" kontrolünün başarısız olması.

**Girdiler / çıktılar.**
- Girdi: kriterler ve ağırlıklar, tedarikçi, isteğe bağlı angajman, dönem başı ve sonu, kriter başına puan ve not,
  yorum, sonuç kararı ve eylem; `review.cadence_months`, `schedule.warning_days`, `review.require_all_criteria`,
  `review.approval_outcomes`.
- Çıktı: değerlendirme kaydı, ağırlıklı değerlendirme puanı (skor kartı), takvim satırı (Gecikti / Yaklaşıyor /
  Zamanında), GRC Takvimi'nde "Tedarikçi değerlendirmesi" olayı, otomatik kontrol sonucu.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Kriterleri ve ağırlıkları tanımlar; sıklık, tamamlama ve onay politikasını belirler; değerlendirme yapar; başkasının onaya gönderdiği değerlendirmeyi onaylar veya iade eder | Kriter yazma (`admin`), politika yazma, değerlendirme ve puan yazma |
| Tedarikçi Yöneticisi | Takvimi izler, değerlendirme girer; başkasının onaya gönderdiği değerlendirmeyi onaylar veya iade eder | Değerlendirme ve puan yazma; onay ve iade (`manage`, kendi değerlendirmesi hariç); kriter ve politika okuma |
| Birim Kullanıcısı | Kendi biriminin tedarikçisini değerlendirir | Değerlendirme ve puan yazma; kapsam angajmanın veya tedarikçinin angajmanlarının satın alan birimi |
| Denetçi, Görüntüleyici | Değerlendirmeleri ve takvimi inceler | Salt okuma |
| MCP anahtarı | Takvimi okur | Takvim (`/schedule`) ve skor kartı okuma; değerlendirme kaynaklarına erişimi yok |
| Değerlendiren (kayıt görevi, `reviewer`) | Değerlendirmeyi açan kişi | Sunucu ilk kayıtta yazar, değişmez; yetki vermez |
| İlişki sahibi (firma kaydı görevi, `owner`) | Takvimde tedarikçinin sorumlusu olarak görünür; vadesi gelen değerlendirme İşlerim'ine ve günlük özetine düşer | Yetki vermez; değerlendirmeyi yazma yetkisi olan herkes açabilir |
| Onaylayan (kayıt görevi, `approved_by`) | Onay bekleyen değerlendirmeyi onaylayan Tedarikçi Yöneticisi veya Yönetici | Sunucu yazar; değerlendirenden farklı olmalı (dört göz) |

### Süreç akışı

```mermaid
flowchart TD
  A["Yönetici: kriterleri ve ağırlıkları tanımlar"] --> B["Yönetici: kritikliğe göre değerlendirme sıklığını politikada belirler"]
  B --> C["Sistem: aktif tedarikçiler için vade ve durum hesaplar"]
  C --> D{"Vade geçti veya uyarı süresinde mi?"}
  D -->|Hayır| C
  D -->|Evet| E["Tedarikçi Yöneticisi: Değerlendirme takviminde satırı görür"]
  E --> F["Tedarikçi Yöneticisi veya Birim Kullanıcısı: Değerlendirme gir ile kaydı açar"]
  F --> G["Sistem: Değerlendiren alanını yazar, birim kapsamını denetler"]
  G --> H["Değerlendiren: her kriter için 1-5 puan ve not girer"]
  H --> I{"Puan 1-5 tamsayı ve kriter tekil mi?"}
  I -->|Hayır| H
  I -->|Evet| J["Sistem: puanı kaydeder ve denetim izine yazar"]
  J --> T["Değerlendiren: sonuç kararını seçer, gerekirse eylemi yazar ve Tamamla der"]
  T --> U{"Tüm etkin kriterler puanlı mı?"}
  U -->|Hayır| H
  U -->|Evet| V{"Karar onay istiyor mu?"}
  V -->|Hayır| K["Sistem: tamamlar; skor kartında ağırlıklı puanı, takvimde yeni vadeyi hesaplar"]
  V -->|Evet| W["Başka bir Tedarikçi Yöneticisi veya Yönetici: onaylar ya da gerekçeyle iade eder"]
  W -->|Onay| K
  W -->|İade| H
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Yönetici | Yönetim → Değerlendirme Kriterleri: Ad, Ağırlık, Aktif | Kodu `KRT-nnnn` olarak üretir; yalnızca Yönetici yazar; ağırlık 1–100 tamsayı. Kurulumda beş öneri kriter gelir |
| 2 | Yönetici | Yönetim → Politika Parametreleri → `review.cadence_months` ve `schedule.warning_days` | JSON biçimini denetler |
| 3 | Tedarikçi Yöneticisi | Firmalar ve tedarikçiler → Değerlendirme takvimi; varsayılan görünüm yalnızca geciken ve yaklaşanlar, "Tüm tedarikçiler" ile hepsi | Vade, kalan gün, durum, "Hiç yapılmadı" işareti, ilişki sahibi |
| 3a | İlişki sahibi | İşlerim → "Değerlendirme vadesi gelen tedarikçilerim" | Sorumlu olduğu tedarikçilerde vadesi geçmiş veya yaklaşan, taslağı ya da onay bekleyeni olmayan satırlar; günlük iş özetine de girer (PRF-İK-28c) |
| 4 | Tedarikçi Yöneticisi / Birim Kullanıcısı / Yönetici | Satırdaki "Değerlendirme gir" veya Performans Değerlendirmeleri → + Yeni: Tedarikçi, Angajman, Dönem başlangıcı, Dönem bitişi, Yorum | Değerlendiren'i yazar; birim kapsamını denetler; dönem bitişi başlangıçtan önce ve bugünden sonra olamaz; tedarikçi seçicisi yalnızca tedarikçileri listeler (arayüz) |
| 5 | Değerlendiren | Değerlendirme ayrıntısındaki Değerlendirme Puanları listesine kriter başına Puan ve Not ekler | 1–5 tamsayı; (değerlendirme, kriter) tekil; pasif kritere puan girilmez; kapsam değerlendirme üzerinden |
| 5a | Değerlendiren | **Tamamla**: Sonuç kararı (Devam, Geliştirme planı, Uyarı, Çıkış önerisi), Devam dışındaki kararda Eylem planı | Tüm etkin kriterler puanlı olmalı (`review.require_all_criteria`). Karar `review.approval_outcomes` listesindeyse durum Onay bekliyor olur, Tedarikçi Yöneticileri ve Yöneticilere `review.approval` bildirimi gider (`SUBMIT` izi); değilse tamamlanır (`COMPLETE` izi) |
| 5b | Başka bir Tedarikçi Yöneticisi / Yönetici | İşlerim → "Onayımı bekleyen performans değerlendirmeleri" → değerlendirmede **Onayla** veya **İade et** (iade gerekçesi en az 10 karakter) | Değerlendiren kendi değerlendirmesine karar veremez. Onayla tamamlanır, Onaylayan ve zamanı yazılır (`APPROVE`); iade ile taslağa döner, not değerlendirenin İşlerim'inde görünür (`RETURN`). Değerlendirene ve ilişki sahibine `review.approval` bildirimi gider |
| 6 | Sistem | — | Firma 360 "Son 12 ay" Değerlendirme puanı göstergesi; takvimde vade son tamamlanmış değerlendirmenin dönem bitişinden yeniden hesaplanır |
| 7 | Sistem (otomatik kontrol) | — | Kritik tedarikçide son değerlendirme politikadaki süreden eskiyse "Kritik tedarikçi değerlendirmeleri zamanında" başarısız (bkz. Bölüm 05) |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| PRF-İK-24 | Kriterleri ve ağırlıklarını yalnızca Yönetici tanımlar; kod `KRT-0001` biçiminde sunucuda üretilir. Kurulumda adla tekil beş öneri kriter eklenir: Hizmet ve Ürün Kalitesi (3), Zamanında Teslim (3), İletişim ve Çözüm Hızı (2), Ticari Uyum (1), Güvenlik ve Uyum (2). | Yöneticinin tanımladığı veri (K-017) |
| PRF-İK-24a | Kriter ağırlığı 1–100 aralığında tamsayıdır. Pasif kritere yeni puan girilmez; pasif kriter tamamlamada zorunlu sayılmaz, geçmiş puanlar korunur. | Sistem engeller (K-065) |
| PRF-İK-25 | Değerlendirme bir tedarikçiye bağlıdır; Tedarikçi, Dönem başlangıcı ve Dönem bitişi zorunlu, Angajman isteğe bağlıdır. Dönem bitişi başlangıçtan önce ve bugünden sonra olamaz (ileri tarihli bitiş vadeyi ötelerdi). | Sistem engeller (K-065) |
| PRF-İK-26 | Değerlendiren, kaydı açan oturum kullanıcısıdır; istemciden yazılamaz ve sonradan değişmez. | Sistem otomatik yapar |
| PRF-İK-27 | Puan 1–5 aralığında tamsayıdır. | Sistem engeller |
| PRF-İK-28 | Bir değerlendirmede her kriter en çok bir kez puanlanır. | Sistem engeller (409) |
| PRF-İK-28a | Tamamlama için sonuç kararı (Devam, Geliştirme planı, Uyarı, Çıkış önerisi) zorunludur; Devam dışındaki kararda en az 10 karakterlik eylem planı yazılır. `review.require_all_criteria` açıksa (varsayılan) tüm etkin kriterler puanlanmış olmalıdır; kapalıysa en az bir puan yeter. | Sistem engeller / Politika parametresi (K-065) |
| PRF-İK-28b | Karar `review.approval_outcomes` listesindeyse (varsayılan Geliştirme planı, Uyarı, Çıkış önerisi) değerlendirme Onay bekliyor olur; puanlar ve karar değişmez. Değerlendiren dışındaki bir Tedarikçi Yöneticisi veya Yönetici onaylar (tamamlanır) ya da en az 10 karakter gerekçeyle iade eder (taslağa döner). Takvim, skor kartı ve otomatik kontrol onay bekleyeni saymaz. Kurum listeyi değiştirebilir; boş liste onay adımını kaldırır. | Sistem engeller / Politika parametresi (K-065) |
| PRF-İK-28c | İşlerim ve günlük özet: ilişki sahibine sorumlu olduğu tedarikçilerin vadesi geçmiş veya yaklaşan değerlendirmeleri (taslağı ya da onay bekleyeni olmayanlar; vadesi geçenler gecikmiş sayısına girer), değerlendirene taslak ve iade edilen değerlendirmeleri, onaylayabilenlere başkasının onay bekleyen değerlendirmeleri. Bildirim `review.approval`: onaya gönderimde onaylayabilenlere, onay ve iadede değerlendirene ve ilişki sahibine. | Sistem otomatik yapar (K-065) |
| PRF-İK-29 | Birim Kullanıcısı kapsamı: değerlendirmede angajman seçiliyse angajmanın satın alan birimi, değilse tedarikçinin angajmanlarının satın alan birimleri; puanın kapsamı bağlı olduğu değerlendirmeden gelir. | Sistem engeller |
| PRF-İK-30 | Skor kartı değerlendirme puanı = dönem bitişi son 12 ay içinde olan tüm değerlendirmelerin tüm puanları üzerinden Σ(puan × kriter ağırlığı) / Σ(kriter ağırlığı), iki basamak. Puanı olmayan değerlendirme sayılmaz. Firma 360 bu puanı 0–100 göstergeye (puan − 1) × 25 ile çevirir. | Sistem otomatik yapar |
| PRF-İK-31 | Değerlendirme sıklığı kritikliğe göre `review.cadence_months` politikasındadır: Kritik 6, Önemli 12, Standart 24 ay. Yönetici değiştirir; değer 0 veya boşsa o seviye takvime girmez. | Politika parametresi (K-006) |
| PRF-İK-32 | Vade = son değerlendirmenin en büyük dönem bitişi (hiç yoksa tedarikçi ilişkisinin başlangıcı, o da yoksa firmanın kayıt tarihi) + sıklık (takvim ayı; gün 28'i geçmeyecek biçimde). Vade geçtiyse "Gecikti", `schedule.warning_days` (30 gün) içindeyse "Yaklaşıyor", değilse "Zamanında". GRC Takvimi ile "Kritik tedarikçi değerlendirmeleri zamanında" ve "Kritik tedarikçiler periyodik ankete konu" otomatik kontrolleri aynı vade işlevini kullanır; otomatik kontrol yalnızca Kritik seviyede "Gecikti" olanlarda başarısız olur (K-060). | Sistem otomatik yapar / Politika parametresi |
| PRF-İK-33 | Takvim yalnızca tedarikçi ilişkisi olan ve tedarikçi durumu Aktif olan firmaları kapsar. | Sistem otomatik yapar (K-044) |
| PRF-İK-34 | "Kritik tedarikçi değerlendirmeleri zamanında" kontrolü: aktif ve kritik her tedarikçide en büyük dönem bitişi bugünden `review.cadence_months.critical` × 30,44 gün öncesinden eskiyse veya hiç değerlendirme yoksa başarısız. | Sistem uyarır / işaretler (K-015) |
| PRF-İK-35 | Değerlendirme ve puan silinmez. | Sistem engeller (K-009) |

### Kabuller

- `PRF-KB-07` Kriterler kurum genelinde tek listedir; tedarikçi tipine, kritikliğe veya hizmet türüne göre ayrı kriter
  seti yoktur. Pasif kritere yeni puan girilmez (K-065).
- `PRF-KB-08` Değerlendirme ve anket sıklığı kodda değil politikadadır; kural değişikliği kod değişikliği istemez
  (K-006).
- `PRF-KB-09` Tedarikçiye özgü takvim ve sayımlar yalnızca tedarikçi ilişkisi olan firmaları kapsar (K-044).
- `PRF-KB-10` Değerlendirme taslak açılır; tamamlanan değerlendirme ve puanları değişmez (K-048). Sonuç kararına göre
  dört göz onayı vardır; onay bekleyen değerlendirme de değişmez (PRF-İK-28b, K-065).

### Varsayımlar

- `PRF-V-06` Başlangıç kriterleri ve ağırlıkları öneridir; kurum kendi kriterlerini tanımlayacaktır (DURUM.md
  varsayımları). Geçersizse: skor kartı puanı kurumun öncelikleriyle örtüşmez.
- `PRF-V-07` Firmanın kritiklik seviyesi güncel tutulur. Geçersizse: takvim yanlış sıklık uygular; kritik tedarikçi
  standart sıklıkla (24 ay) izlenir.
- `PRF-V-08` Değerlendirmeyi tedarikçiyle doğrudan çalışan tek kişi yapabilir. Geçersizse: birden çok birimin görüşünü
  birleştirmek için ayrı değerlendirme kayıtları açılır ve skor kartı bunları kriter ağırlıklı olarak birleştirir;
  birim ağırlığı yoktur.

### İstisnalar ve hata durumları

- Geçersiz puan: "Puan 1-5 aralığında tamsayı olmalı" (400).
- Tamamlama: "outcome: Sonuç kararını seçin: …", "action_plan: Uyarı kararında yapılacak eylemi yazın (en az 10 karakter) …", "Tamamlamadan önce tüm etkin kriterleri puanlayın; eksik: …" (400).
- Onay: onay bekleyen değerlendirmede değişiklik "Onay bekleyen değerlendirme ve puanları değiştirilemez …" (409); değerlendiren kendi değerlendirmesine karar verirse "… onaylayamaz veya iade edemez (dört göz) …" (403); iade notu kısa ise "note: İade gerekçesini yazın (en az 10 karakter) …" (400); onay beklemeyen değerlendirmeye karar 409.
- Kriter ve dönem: "weight: Ağırlık 1–100 arasında tamsayı olmalı", "criterion_id: «…» kriteri pasif; pasif kritere puan girilmez", "period_end: Dönem bitişi dönem başlangıcından önce olamaz", "period_end: Dönem bitişi bugünden sonra olamaz …" (400).
- Aynı kriter ikinci kez: "Kayıt çakışması veya geçersiz ilişki" (409); geri dönüş var olan puanı düzenlemek.
- Tedarikçi Yöneticisi kriter yazarsa "Bu işlem için yetkiniz yok" (403).
- Birim Kullanıcısı, angajmanı olmayan veya başka birimin tedarikçisini değerlendirirse "Yalnızca kendi biriminizin
  kayıtlarını değiştirebilirsiniz".
- Politika değeri bozuk JSON ise "Değer geçerli JSON olmalı (ör. 3 veya {"critical": 6})".

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Değerlendirme Kriterleri (`tdr_review_criteria`) | Ağırlıklı kriter listesi | `name`, `weight` (tamsayı, varsayılan 1), `active` | Değiştirilebilir / `KRT-` |
| Performans Değerlendirmeleri (`tdr_performance_reviews`) | Dönemlik değerlendirme | `supplier_id`, `engagement_id`, `period_start`, `period_end`, `comment`, `reviewer`, `status` (Taslak, Onay bekliyor, Tamamlandı), `outcome` (Devam, Geliştirme planı, Uyarı, Çıkış önerisi), `action_plan`, `submitted_at`, `approved_by`, `approved_at`, `return_note`, `completed_at`, `created_at` | Taslakta değişir; onay bekleyen ve tamamlanan değişmez, silinemez / kodsuz |
| Değerlendirme Puanları (`tdr_review_scores`) | Kriter başına puan | `review_id`, `criterion_id`, `score` (1–5), `note`; (değerlendirme, kriter) tekil | Değiştirilebilir / kodsuz |
| Politika Parametreleri (`tdr_policies`) | Sıklık, uyarı süresi, tamamlama ve onay | `review.cadence_months`, `schedule.warning_days`, `review.require_all_criteria` (açık), `review.approval_outcomes` (`["improve","warning","exit"]`) | Yönetici değiştirir (bkz. Bölüm 01) |

### Kontroller, izlenebilirlik ve raporlama

- Denetim izi: değerlendirme ve puan için `CREATE` / `UPDATE`; tamamlama `COMPLETE` veya onaya gönderme `SUBMIT`
  (karar ve eylemle), `APPROVE`, `RETURN` (notla).
- Skor kartı (`GET /suppliers/{id}/scorecard`): son 12 ay SLA başarısı, ağırlıklı değerlendirme puanı ve değerlendirme
  sayısı, türe ve öneme göre olay sayıları, son anket kampanyası puanı (3.6). Firma 360 → Özet → "Son 12 ay" bölümü
  yalnızca tedarikçi ilişkisi olan firmada görünür.
- Değerlendirme takvimi (`GET /schedule`): üst kartlar "Geciken değerlendirme", "Geciken anket", "Gözden geçirmesi geçen
  risk"; tabloda Tedarikçi, Kritiklik, İş ("… ayda bir"), Son yapılan, Vade, Durum. Takvim MCP anahtarına da açıktır.
- GRC Takvimi: değerlendirme vadeleri "Tedarikçi değerlendirmesi" türüyle görünür (anket vadeleri görünmez).
- Otomatik kontrol: `supplier.reviews` (PRF-İK-34), sonuç ve sorgu özeti kanıt olarak (bkz. Bölüm 05).
- İşlerim: "Onayımı bekleyen performans değerlendirmeleri", "Taslak performans değerlendirmelerim" (iade notuyla),
  "Değerlendirme vadesi gelen tedarikçilerim" (ilişki sahibine); günlük iş özetinde aynı üç bölüm. Bildirim olayı
  `review.approval` (PRF-İK-28c).

### Diğer süreçlerle bağ ve entegrasyon

- Firma kritikliği ve tedarikçi durumu (Bölüm 02) sıklığı ve kapsamı belirler.
- Değerlendirme takvimi aynı ekranda anket vadelerini (3.5) ve gözden geçirme tarihi yaklaşan riskleri (bkz. Bölüm 04)
  gösterir.
- Otomatik kontrol sonucu uyum göstergelerine ve bulguya akar (Bölüm 05).

### Açık noktalar ve öneriler

- `PRF-AN-11` **[Çelişki]** Proje kuralı (CLAUDE.md) değerlendirme kayıtlarının `immutable=True` ile değişmez
  tanımlanmasını ister; Performans Değerlendirmeleri ve Değerlendirme Puanları değiştirilebilir ve kapsamdaki her yazma
  yetkilisi (değerlendirenden başkası da) puanı sonradan değiştirebilir. Öneri: "tamamlandı" adımı ekleyip tamamlanan
  değerlendirmeyi ve puanlarını değişmez yapın; düzeltme gerekçeli yeni değerlendirmeyle yapılsın. **Giderildi (2026-12-07):** Değerlendirme taslak açılır, değerlendiren (veya Yönetici) puanlar ve **Tamamla** ile kapatır; tamamlanan değerlendirme ve puanları veritabanında kilitlidir. Düzeltme, gerekçeli ve yerine geçen yeni değerlendirmedir (`supersedes_id`). Karne, takvim ve kural kontrolü yalnızca tamamlanmış ve yerine yenisi geçmemiş değerlendirmeleri sayar (K-048).
- `PRF-AN-12` **[Eksik]** Tamamlanma denetimi yok: puansız değerlendirme takvimdeki vadeyi sıfırlar; etkin kriterlerin
  tümünün puanlanması zorunlu değildir; dönem bitişinin başlangıçtan sonra olması ve gelecekte olmaması denetlenmez
  (ileri tarihli dönem bitişi vadeyi öteler). Öneri: takvim ve kontrol yalnızca tüm etkin kriterleri puanlanmış
  değerlendirmeyi saysın; tarih kuralları `before_save` kancasına eklensin. **Giderildi (2026-12-09):** Değerlendirme yalnızca tüm etkin kriterler puanlanınca tamamlanır; takvim, skor kartı ve kontrol yalnızca tamamlanmış değerlendirmeyi saydığından puansız veya eksik değerlendirme vadeyi sıfırlamaz. Dönem bitişi başlangıçtan önce ve bugünden sonra olamaz. Kurum `review.require_all_criteria` parametresini kapatırsa en az bir puan yeter (K-065 md. 5).
- `PRF-AN-13` **[Eksik]** Kriter ağırlığına alt sınır yoktur (0 veya eksi girilebilir) ve pasif kritere puan girilebilir.
  Öneri: ağırlık ≥ 1; pasif kriter yeni puanda reddedilsin. **Giderildi (2026-12-09):** Kriter ağırlığı 1–100 arasında tamsayı olmalıdır. Pasif kritere yeni puan girilmez; pasif kriter tamamlamada zorunlu sayılmaz, geçmiş puanlar korunur (K-065 md. 6).
- `PRF-AN-14` **[Eksik]** Değerlendirmede dört göz, onay veya sonuç kararı (ör. geliştirme planı, uyarı, çıkış önerisi)
  yoktur; değerlendirme kimseye atanmaz ve İşlerim'e düşmez. Öneri: ISO 9001 md. 8.4 gereği değerlendirme sonucuna göre
  eylem alanı, ilişki sahibine atama ve Tedarikçi Yöneticisi onayı. **Giderildi (2026-12-09):** Tamamlamada sonuç kararı (Devam, Geliştirme planı, Uyarı, Çıkış önerisi) zorunludur; Devam dışındaki kararda eylem planı yazılır. `review.approval_outcomes` listesindeki kararlar (varsayılan: Devam dışındakiler; kurum değiştirebilir) değerlendiren dışındaki bir Tedarikçi Yöneticisi veya Yöneticinin onayını bekler, iade gerekçeyle taslağa döner ve `review.approval` bildirimi gider. İlişki sahibinin İşlerim'inde sorumlu olduğu tedarikçilerin vadesi gelen değerlendirmeleri, onaylayabilenlerin İşlerim'inde onay bekleyenler görünür (K-065 md. 7).
- `PRF-AN-15` **[Risk]** `review.cadence_months`, `survey.cadence_months` ve `schedule.warning_days` için politika
  doğrulayıcısı yoktur; geçersiz biçim takvimi sessizce boşaltır veya hataya düşürür. Öneri: `POLICY_RULES` içine
  seviye anahtarlı, 1–60 ay tamsayı doğrulayıcısı. **Giderildi (2026-12-07):** `review.cadence_months` ve `survey.cadence_months` için doğrulayıcı eklendi: boş olmayan eşleme, anahtarlar `critical`, `important`, `standard`, değerler 1–60 tamsayı (K-052). `schedule.warning_days` 1–365 tamsayı olmalıdır. Geçersiz değer kaydedilmez; Yönetici kılavuzu biçimi anlatır.
- `PRF-AN-16` **[Çelişki]** Takvim vadeyi takvim ayı eklemesiyle (gün 28'e kırpılarak), otomatik kontrol 30,44 günlük
  ay yaklaşımıyla hesaplar; aynı tedarikçi birkaç gün boyunca birinde gecikmiş, ötekinde zamanında görünebilir. Ayrıca
  kontrol yalnızca kritik seviyeyi denetler. Öneri: ortak vade işlevi. **Giderildi (2026-12-08):** GRC Takvimi ve iki otomatik kontrol ("Kritik tedarikçi değerlendirmeleri zamanında", "Kritik tedarikçiler periyodik ankete konu") aynı vade işlevini (`dashboard.cadence_items`, takvim ayı) kullanır; otomatik kontrol Kritik seviyede "Gecikti" olanlarda başarısız olur ve iletisi vadeyi söyler. Kontrolün yalnızca kritik seviyeyi denetlemesi tasarımdır, açıklamasında belirtilir (PRF-İK-32, K-060 md. 8). Test: `tests/test_bolum01_05_celiski.py` (VadeTekKaynak).
- `PRF-AN-17` **[Çelişki]** Birim Kullanıcısı kılavuzu "Kayıtta birim alanı sizin biriminiz olmalıdır" der; SLA ölçümü,
  performans olayı ve değerlendirmesinde birim alanı yoktur, kapsam angajmanın satın alan biriminden türetilir.
  Angajmanı kullanan diğer birimler bu kayıtları giremez. Öneri: kılavuzu düzeltin; kullanan birimlerin değerlendirme
  hakkı için karar verin. **Giderildi (2026-12-08):** Birim Kullanıcısı kılavuzu ölçüm, olay ve değerlendirmede birimin angajmanın satın alan biriminden geldiğini söyler. Angajmanı yalnızca kullanan birimlere yazma hakkı tanınmadı: kayıt satın alan birimin sorumluluğundadır; kılavuz ve SSS bunu açıkça söyler (PRF-İK-10, K-060 md. 20). Metin düzeltmesi; davranış değişmedi.
- `PRF-AN-18` **[Çelişki]** Kılavuzlar kritikliğin risk gözden geçirme sıklığını da belirlediğini söyler; takvim
  riskleri yalnızca gözden geçirme tarihine göre listeler, kritikliğe bağlı risk sıklığı yoktur (bkz. Bölüm 04). **Giderildi (2026-12-07):** kılavuz 11 ve 20 düzeltildi; kritiklik yalnızca değerlendirme ve anket sıklığını belirler.

---

## 3.4 Anket şablonu tasarımı

**Amaç.** Memnuniyet, risk değerlendirme ve tedarikçiden bağımsız anketler için tek motorda; bölümlü, koşullu,
puanlanan ve risk eşiği taşıyan bir soru setini tasarlamak, yayımlayıp dondurmak ve sürümle değiştirmek.

**Kapsam.** Dahil: Anket Şablonları (`tdr_survey_templates`), Anket Bölümleri (`tdr_survey_sections`), Anket Soruları
(`tdr_survey_questions`); soru türleri, seçenek puanı, olumsuz soru, gösterim koşulu, ağırlık, risk kategorisi ve
eşiği, önizleme, yayımlama, yeni sürüm, kullanımdan kaldırma, başlangıç şablonları. Hariç: kampanya (3.5), yanıt ve
puanın hesaplanması (3.6).

**Dayanak.** K-004 (kurallar `before_save` kancasında), K-009, K-017.

**Tetikleyiciler.** Yeni ölçüm ihtiyacı (kullanıcı); mevcut sorularda değişiklik ihtiyacı (yeni sürüm); kampanya
açılışı (taslak şablonu kendiliğinden yayımlar).

**Girdiler / çıktılar.**
- Girdi: ad, amaç, açıklama, giriş ve kapanış metni; bölümler; soru metni, yardım metni, tür, zorunluluk, ağırlık,
  seçenekler ve puanları, koşul, risk kategorisi ve eşiği.
- Çıktı: `SAB-` kodlu, sürüm numaralı şablon; yayımlanmış (donmuş) soru seti; önizleme.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Tedarikçi Yöneticisi | Şablon, bölüm ve soru tasarlar; yayımlar; yeni sürüm açar | Yazma (`manage`); yayımlama, kopyalama, sıralama ve kullanımdan kaldırma yalnızca kullanıcı oturumuyla |
| Birim Kullanıcısı, Denetçi, Görüntüleyici | Şablonu ve önizlemeyi görür | Salt okuma |
| MCP anahtarı | — | Erişimi yok |

### Süreç akışı

```mermaid
flowchart TD
  A["Tedarikçi Yöneticisi: Anket Şablonları ekranında yeni şablon açar"] --> B["Sistem: SAB kodu, sürüm 1, Taslak durumu"]
  B --> C["Tedarikçi Yöneticisi: bölüm ve soru ekler, sıralar"]
  C --> D["Sistem: tür, seçenek, ağırlık, koşul ve risk eşiği kurallarını denetler"]
  D --> E["Tedarikçi Yöneticisi: Önizle ile yanıtlayan gibi görür"]
  E --> F{"Şablon hazır mı?"}
  F -->|Hayır| C
  F -->|Evet| G{"Yayımla mı, Kampanya başlat mı?"}
  G -->|Yayımla| H["Sistem: en az bir etkin soru varsa Yayında yapar"]
  G -->|Kampanya başlat| I["Sistem: kampanya açıldığında şablonu kendiliğinden yayımlar"]
  H --> J{"Değişiklik gerekiyor mu?"}
  I --> J
  J -->|Evet| K["Tedarikçi Yöneticisi: Yeni sürüm oluştur"]
  K --> L["Sistem: aynı kodla sürüm artırır, içeriği kopyalar, Taslak açar"]
  L --> C
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Tedarikçi Yöneticisi / Yönetici | Firmalar ve tedarikçiler → Anket Şablonları → + Yeni: Ad, Amaç, Açıklama, Giriş metni, Kapanış metni | `SAB-nnnn` kod, sürüm 1, durum Taslak; şablon kurucu ekranı açılır |
| 2 | Tedarikçi Yöneticisi | "+ Bölüm ekle": Başlık, Açıklama, Sıra | Bölüm yalnızca taslak şablona eklenir |
| 3 | Tedarikçi Yöneticisi | "+ Soru ekle" / "+ Soru": Soru, Yardım metni, Soru türü, Bölüm, Zorunlu, Ağırlık, seçenekler, "Olumsuz soru", Gösterim koşulu, Risk sinyali (kategori ve eşik) | Soru kodunu `S1, S2…` verir; tüm kuralları denetler (PRF-İK-39 – 46) |
| 4 | Tedarikçi Yöneticisi | Soruyu ↑ / ↓ ile taşır, bölümler arası taşır | Sıralama tek istekte; yalnızca bu şablonun etkin soruları |
| 5 | Tedarikçi Yöneticisi | "Kaldır" / "Geri al" | Soru silinmez; Kaldırıldı işaretlenir; kaldırılan soru yanıta, sonuca ve kopyaya girmez |
| 6 | Tedarikçi Yöneticisi | "Önizle" | Kaydetmeyen form; koşullar canlı uygulanır |
| 7 | Tedarikçi Yöneticisi | "Yayımla" (onay iletisiyle) veya "Kampanya başlat" | Yayımlama: yalnızca taslak ve en az bir etkin soru; `PUBLISH` izi. Aynı kodun yayımda önceki sürümü varsa pencerede "Önceki yayımlanmış sürümü kullanımdan kaldır" seçeneği çıkar (işaretli gelir; PRF-İK-49a). Kampanya açılışı da yayımlar (3.5) |
| 8 | Tedarikçi Yöneticisi | Yayımlanmış şablonda "Yeni sürüm oluştur" | Aynı kod, sürüm = en büyük + 1, Önceki sürüm bağı; bölümler, etkin sorular, koşullar ve risk ayarları kopyalanır; `COPY` izi |
| 9 | Tedarikçi Yöneticisi (yalnızca API) | Şablonu kullanımdan kaldırır | Durum Kullanımdan kalktı; `RETIRE` izi |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
  state "Taslak" as draft
  state "Yayında" as published
  state "Kullanımdan kalktı" as retired
  [*] --> draft : Yeni şablon veya yeni sürüm
  draft --> published : Yayımla veya kampanya açılışı
  draft --> retired : Kullanımdan kaldır
  published --> retired : Kullanımdan kaldır veya yeni sürüm yayımında seçenek
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Taslak | Şablon, bölüm ve sorular düzenlenebilir | Oluşturan (Tedarikçi Yöneticisi, Yönetici) | Yeni şablon ve her yeni sürüm taslak başlar |
| Yayında | Soru seti donmuştur; kampanyada kullanılır | Tedarikçi Yöneticisi, Yönetici ("Yayımla"); sistem (kampanya açılışı) | En az bir etkin (kaldırılmamış) soru |
| Kullanımdan kalktı | Yeni kampanyada kullanılamaz | Tedarikçi Yöneticisi, Yönetici (kurucudaki **Kullanımdan kaldır** düğmesi veya yeni sürümü yayımlarken "önceki sürümü kaldır" seçeneği) | Her durumdan geçilir; geri dönüş yolu yoktur |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| PRF-İK-36 | Şablon kodu `SAB-0001` biçiminde sunucuda üretilir; durum, sürüm ve önceki sürüm alanları istemciden yazılamaz. (kod, sürüm) tekildir. | Sistem otomatik yapar (K-017) |
| PRF-İK-37 | Amaç Memnuniyet, Risk değerlendirme veya Genel (bağımsız) olur; amaç puanlamayı veya risk sinyalini değiştirmez, sınıflandırma içindir. | Sistem engeller |
| PRF-İK-38 | Yalnızca Taslak şablon ve onun bölüm ve soruları değiştirilir. | Sistem engeller (409) |
| PRF-İK-39 | Soru türleri: 1–5 ölçek, Tavsiye (0–10), Evet / Hayır, Tek seçim, Çoklu seçim, Metin, Sayı, Tarih. Varsayılan 1–5 ölçek ve Zorunlu. | Sistem engeller |
| PRF-İK-40 | Ağırlık 0–100 aralığındadır (varsayılan 1); 0 ağırlıklı soru puana katılmaz. | Sistem engeller |
| PRF-İK-41 | Seçenekler yalnızca Tek seçim, Çoklu seçim ve Evet / Hayır sorularında kullanılır; 1–50 seçenek; her seçeneğin etiketi olur; değer verilmezse etiket kullanılır; değerler tekrarlanmaz; seçenek puanı boş veya 0–100. Evet / Hayır sorusunda değerler `yes` ve `no` olmalıdır; seçenek verilmezse Evet 100, Hayır 0 puan alır. | Sistem engeller / otomatik yapar |
| PRF-İK-42 | "Olumsuz soru" işaretli Evet / Hayır sorusunda Evet 0, Hayır 100 puan alır. | Yöneticinin tanımladığı veri (şablon tasarımı) |
| PRF-İK-43 | Soru kodu verilmezse sunucu şablondaki sıradaki boş `S{n}` kodunu verir; kod şablon içinde tekildir. Soru başka şablona taşınamaz; bölüm aynı şablona ait olmalıdır. | Sistem otomatik yapar / engeller |
| PRF-İK-44 | Gösterim koşulu `{"question": <kod>, "equals" / "in" / "min" / "max": değer}` biçimindedir; kaynak soru aynı şablonda, kaldırılmamış ve sorunun kendisi dışında bir soru olmalıdır. Arayüz yalnızca önceki soruları kaynak olarak sunar. | Sistem engeller |
| PRF-İK-45 | Risk kategorisi (Süreklilik, Bilgi güvenliği, Uyum, Finansal, Yoğunlaşma, Performans, Kişisel veri, İtibar, Çıkış) yalnızca puanlanan türlerde seçilir; risk eşiği 0–100 aralığındadır ve risk kategorisi ister. Arayüzde eşik varsayılanı 50'dir. | Sistem engeller |
| PRF-İK-46 | Soru silinmez; Kaldırıldı işaretlenir ve yalnızca taslakta geri alınır. Kaldırılan soru kurucuda görünür, yanıt formuna, sonuca ve yeni sürüme girmez. | Sistem otomatik yapar |
| PRF-İK-47 | Yayımlama yalnızca Taslak şablonda ve en az bir etkin soru varken yapılır. | Sistem engeller |
| PRF-İK-48 | Kampanya açılışı, bağlı taslak şablonu kendiliğinden yayımlar (dondurur). | Sistem otomatik yapar |
| PRF-İK-49 | Yeni sürüm aynı kodu, en büyük sürüm + 1 numarasını ve önceki sürüm bağını alır; içerik kopyalanır, yeni sürüm Taslak açılır. Önceki sürüm Yayında kalır. "Farklı şablon olarak kopyala" (`as_new`) sunucuda üretilen yeni kodla sürüm 1 açar; istekte kod gönderilirse reddedilir (K-017, K-060). | Sistem otomatik yapar |
| PRF-İK-49a | Yeni sürüm yayımlanırken "önceki sürümü kullanımdan kaldır" seçilirse (`retire_previous: true`) aynı kodun daha küçük numaralı yayımda sürümleri Kullanımdan kalktı olur; her birine yerine geçen sürümle `RETIRE` izi yazılır, açık kampanyaları sürer (PRF-İK-50). Seçilmezse önceki sürüm Yayında kalır; pencerede seçenek işaretli gelir. | Sistem otomatik yapar (K-065) |
| PRF-İK-50 | Kullanımdan kalkmış şablonla kampanya oluşturulamaz ve bu şablona bağlı kampanya kaydedilemez (açık kampanyanın düzenlenmesi dahil). | Sistem engeller |
| PRF-İK-51 | Yayımlama, yeni sürüm, sıralama ve kullanımdan kaldırma yalnızca kullanıcı oturumuyla ve Tedarikçi Yöneticisi / Yönetici yetkisiyle yapılır. | Sistem engeller |
| PRF-İK-52 | Kurulumda iki başlangıç şablonu adla tekil olarak Taslak eklenir: "Tedarikçi Memnuniyet Anketi" (Memnuniyet; 2 bölüm, 6 soru; "Taahhüt edilen sürelere uyum" Performans < 50 risk eşikli, bir tavsiye ve bir isteğe bağlı metin sorusu) ve "Tedarikçi Risk Değerlendirme Anketi" (Risk değerlendirme; 2 bölüm, 5 soru; tümü Süreklilik, Yoğunlaşma, Bilgi güvenliği veya Uyum kategorili, eşik 50; biri olumsuz soru). | Sistem otomatik yapar (öneri; düzenlenebilir) |

### Kabuller

- `PRF-KB-11` Üç kullanım (memnuniyet, risk değerlendirme, bağımsız anket) tek motordan yürür; fark amaç etiketi ve
  kampanyanın konusundadır.
- `PRF-KB-12` Yayımlanan şablon donar; değişiklik yeni sürümle yapılır ve geçmiş yanıtlar verildikleri sürümün
  sorularıyla kalır.
- `PRF-KB-13` Soru kodu (`S1`, `S2`…) şablon içi tanımlayıcıdır ve koşullarda kullanılır; K-017 kapsamındaki kayıt kodu
  değildir, istemci verebilir.
- `PRF-KB-14` Puan ölçeği her soru türü için 0–100'e normalleştirilir; böylece farklı türler aynı ortalamaya girer.

### Varsayımlar

- `PRF-V-09` Şablonu tasarlayan kişi ağırlık, seçenek puanı ve risk eşiğinin puana etkisini bilir. Geçersizse:
  yanlış ağırlık veya eşik gereksiz risk sinyali üretir ya da gerçek riski gizler; sistem tasarımı sınamaz.
- `PRF-V-10` Başlangıç şablonları kurumun ihtiyacına göre düzenlenecektir. Geçersizse: varsayılan eşik (50) ve
  kategoriler kurum risk kriterleriyle uyuşmayabilir.

### İstisnalar ve hata durumları

- Donmuş şablonda değişiklik: "Yayımlanmış şablon değiştirilemez; yeni sürüm oluşturun" (409).
- Yayımlama: "Yalnızca taslak şablon yayımlanır" (409), "Yayımlamak için en az bir soru ekleyin" (400).
- Seçenek: "Seçenekler yalnızca seçimli sorularda kullanılır", "Seçimli soru için 1–50 seçenek gerekli", "Her
  seçeneğin bir etiketi olmalı", "Seçenek değerleri tekrarlanamaz", "Seçenek puanı 0–100 aralığında olmalı",
  "Evet/Hayır sorusunda seçenek değerleri yes ve no olmalı".
- Soru: "Soru başka şablona taşınamaz", "Bölüm bu şablona ait değil", "Ağırlık 0–100 aralığında olmalı", "Risk eşiği
  0–100 aralığında olmalı", "Risk eşiği için risk kategorisi seçin", "Risk kategorisi yalnızca puanlanan sorularda
  kullanılır".
- Koşul: "Koşul biçimi: {"question": "S1", "equals" | "in" | "min" | "max": ...}", "Koşuldaki soru bu şablonda
  bulunamadı".
- Sıralama: "questions listesi gerekli", "Liste yalnızca bu şablonun sorularını içerebilir".
- MCP veya toplayıcı ile şablon işlemi: "Bu işlem yalnızca kullanıcı oturumuyla yapılabilir" (403).

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Anket Şablonları (`tdr_survey_templates`) | Soru setinin kabı ve sürümü | `code`, `name`, `purpose`, `intro`, `outro`, `status`, `version`, `parent_id`; (kod, sürüm) tekil | Yayımlanınca uygulama kuralıyla donar / `SAB-` |
| Anket Bölümleri (`tdr_survey_sections`) | Soru gruplaması | `template_id`, `position`, `title`, `description` | Şablon taslakken değişir / kodsuz |
| Anket Soruları (`tdr_survey_questions`) | Soru tanımı | `template_id`, `section_id`, `position`, `code`, `text`, `help`, `kind`, `required`, `weight`, `options_json`, `show_if_json`, `risk_category`, `risk_threshold`, `disabled`; (şablon, kod) tekil | Şablon taslakken değişir / şablon içi `S{n}` |

### Kontroller, izlenebilirlik ve raporlama

- Denetim izi: şablon, bölüm, soru ekleme ve güncellemesi `CREATE` / `UPDATE`; özel işlemler `PUBLISH`, `COPY`
  (kaynak ve sürüm bilgisiyle), `REORDER`, `RETIRE` (yeni sürümle kaldırmada yerine geçen şablonla).
- Sürüm izi: Önceki sürüm (`parent_id`) bağı ve kurucudaki "Önceki sürüm" bağlantısı.
- Kurucu göstergeleri: durum, amaç, etkin soru sayısı; soru kartında tür, Zorunlu / İsteğe bağlı, Ağırlık, Koşul,
  "Risk: «kategori» < «eşik»", Kaldırıldı rozetleri.

### Diğer süreçlerle bağ ve entegrasyon

- Kampanya (3.5) şablonu kullanır ve açılışta dondurur.
- Risk kategorisi listesi Risk Kaydı kategorileriyle aynı değer kümesindendir (bkz. Bölüm 04); sinyal 3.6'da üretilir.

### Açık noktalar ve öneriler

- `PRF-AN-19` **[Çelişki]** Yeni sürüm uç noktası istekte `code` alırsa yeni kodlu şablon (sürüm 1) açar; K-017 ve proje
  kuralı API'den kod alınmasını yasaklar. Arayüz kod göndermez. Öneri: "farklı şablon olarak kopyala" seçeneğinde kodu
  sunucuda üretin, `code` gövde alanını reddedin. **Giderildi (2026-12-08):** Yeni sürüm uç noktası gövdede `code` alırsa 400 döner; "farklı şablon olarak kopyala" `as_new=true` ile sunucuda üretilen yeni kodla sürüm 1 açar, iz kodu da yazar (PRF-İK-49, K-017, K-060 md. 9). Test: `tests/test_bolum01_05_celiski.py` (SablonKopyasi).
- `PRF-AN-20` **[Risk]** Koşul denetimi ileriye dönük ve döngüsel bağımlılığı engellemez; kaynak soru sonradan
  kaldırılır veya kodu değiştirilirse bağımlı soru hiçbir zaman gösterilmez. Yayımlamada koşul bütünlüğü sınanmaz.
  Öneri: yayımlamada koşul grafiği denetimi (kaynak önce gelmeli, etkin olmalı); soru kodunu ilk kayıttan sonra
  salt okunur yapın. **Giderildi (2026-12-07):** Koşulun kaynağı aynı şablonda etkin ve yanıtlayana daha önce gösterilen soru olmalıdır (bölüm sırası, bölümsüz sorular en sonda, sonra soru sırası); kaynak hep önce geldiği için döngü oluşamaz (K-052). Başka bir sorunun koşulunda kullanılan soru kaldırılamaz; soru kodu ilk kayıttan sonra değişmez. Sıralama yeni koşul hatası doğuramaz. Yayımlama ve taslak şablonla kampanya açılışı koşulları yeniden denetler ve sorunlu soruyu iletide gösterir.
- `PRF-AN-21` **[Eksik]** Yeni sürüm yayımlanınca önceki sürüm kendiliğinden kullanımdan kalkmaz; aynı kodun birden çok
  yayımda sürümü kampanya seçicisinde yan yana görünür. Öneri: yeni sürüm yayımlanırken öncekini kullanımdan kaldırma
  seçeneği. **Giderildi (2026-12-09):** Aynı kodun yayımda olan önceki sürümü varsa Yayımla penceresi "önceki yayımlanmış sürümü kullanımdan kaldır" seçeneğini işaretli gösterir; seçilirse önceki sürümler Kullanımdan kalktı olur ve denetim izine yerine geçen sürümle yazılır. Seçenek kaldırılırsa (API'de `retire_previous` verilmezse) önceki sürüm Yayında kalır; açık kampanyalar her durumda sürer (K-065 md. 8).
- `PRF-AN-22` **[Risk]** Kullanımdan kaldırma arayüzde yoktur (yalnızca API). Kaldırılan şablona bağlı açık kampanya
  düzenlenemez (ör. kapanış tarihi uzatılamaz), buna karşılık taslak kampanya kaldırılmış şablonla açılabilir; durum
  kontrolü yapılmadan kaldırılmış şablon yeniden "kaldırılır". Öneri: kural tutarlı olsun (kaldırma yalnızca yeni
  kampanyayı engellesin), arayüze düğme eklensin. **Giderildi (2026-12-07):** Şablon kurucusuna onaylı **Kullanımdan kaldır** düğmesi eklendi (K-052). Kaldırma yalnızca yeni veri toplamayı durdurur: kaldırılmış şablonla yeni kampanya açılmaz ve taslak kampanya başlatılmaz; taslakta yeni sürüm seçilebilir. Açık kampanya sürer ve kapanış tarihi gibi alanları düzenlenebilir. Kaldırılmış şablonu yeniden kaldırmak reddedilir. Denetim izine açık ve taslak kampanya sayıları yazılır; kampanya ekranı uyarı gösterir.

---

## 3.5 Anket kampanyası ve dağıtım

**Amaç.** Bir şablonu belirli bir dönem, değerlendirilen tedarikçi veya angajman kümesi ve katılımcı kitlesiyle
uygulamak; anonimliği ve yanıt süresini belirlemek; kritik tedarikçilerin politika sıklığında ankete konu olmasını
izlemek.

**Kapsam.** Dahil: Anket Kampanyaları (`tdr_survey_campaigns`), Değerlendirilen Tedarikçiler (`tdr_survey_targets`),
Anket Davetleri (`tdr_survey_invitations`); konu, katılım, anonimlik, en az yanıt eşiği, tarih aralığı, hedefleme,
davet, açma ve kapama, anket takvimi, İşlerim ve günlük özet. Hariç: yanıtlama ve sonuç (3.6), bildirim altyapısı
(bkz. Bölüm 01).

**Dayanak.** ISO 9001 md. 8.4 Dışarıdan sağlanan süreç, ürün ve hizmetlerin kontrolü (dış sağlayıcının izlenmesi);
K-002, K-006, K-017, K-024, K-044.

**Tetikleyiciler.** Anket takviminde vadesi gelen tedarikçi (`survey.cadence_months`); "Kritik tedarikçiler periyodik
ankete konu" kontrolünün başarısız olması; kurumun dönemsel memnuniyet veya risk taraması kararı; şablon kurucusundan
"Kampanya başlat".

**Girdiler / çıktılar.**
- Girdi: şablon, ad, açıklama, konu (Değerlendirilen), katılım, anonimlik, sonuç için en az yanıt, açılış ve kapanış
  tarihi, dönem başı ve sonu, sahip; hedef tedarikçiler/angajmanlar; davet edilecek kullanıcı adları.
- Çıktı: `KMP-` kodlu açık kampanya, hedef ve davet kayıtları, Anketlerim ve İşlerim girişleri, GRC Takvimi'nde "Anket
  kampanyası" olayı.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Tedarikçi Yöneticisi | Kampanya açar, hedefler, davet eder, açar ve kapatır | Kampanya, hedef ve davet yazma (`manage`); toplu hedef, toplu davet, açma ve kapama yalnızca kullanıcı oturumuyla |
| Birim Kullanıcısı, Denetçi, Görüntüleyici | Kampanyayı, hedefleri ve davet listesini görür; davetliyse yanıtlar (3.6) | Salt okuma |
| MCP anahtarı | Anket takvimini okur | Yalnızca `/schedule`; anket kaynaklarına erişimi yok |
| Kampanya sahibi (kayıt görevi, `owner`) | Kampanyanın sorumlusu; varsayılan oluşturan | Kendi kampanyasının sonuçlarını görür (3.6); yazma yetkisi vermez |
| Davetli / yanıtlayan (kayıt görevi, `respondent`) | Anketi yanıtlar | Yanıt yetkisi davet kaydından gelir |
| İlişki sahibi (firma kaydı görevi) | Takvimde tedarikçinin sorumlusu olarak görünür | Yetki vermez |

### Süreç akışı

```mermaid
flowchart TD
  A["Tedarikçi Yöneticisi: takvimde vadesi gelen tedarikçileri görür"] --> B["Tedarikçi Yöneticisi: şablondan kampanya oluşturur"]
  B --> C["Sistem: KMP kodu, sahip, anonimlik tuzu, Taslak durumu"]
  C --> D{"Değerlendirilen Yok mu?"}
  D -->|Hayır| E["Tedarikçi Yöneticisi: tedarikçi veya angajman hedeflerini seçer ya da süzgeçle toplu ekler"]
  D -->|Evet| F{"Katılım davetli mi?"}
  E --> F
  F -->|Evet| G["Tedarikçi Yöneticisi: kullanıcıları hedeflere davet eder"]
  F -->|Hayır| H["Tedarikçi Yöneticisi: Kampanyayı aç"]
  G --> H
  H --> I{"Şablonda soru, gereken hedef ve davet var mı?"}
  I -->|Hayır| E
  I -->|Evet| J["Sistem: taslak şablonu yayımlar, kampanyayı Açık yapar"]
  J --> K["Sistem: davetlilere davet bildirimi gönderir; Anketlerim, İşlerim ve günlük özette gösterir; kapanıştan önce hatırlatır"]
  K --> L["Tedarikçi Yöneticisi: süre bitince Kampanyayı kapat"]
  L --> M["Sistem: Kapalı yapar, yanıt kabul etmez, sonuçları korur"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Tedarikçi Yöneticisi | Değerlendirme takviminde "Memnuniyet anketi" satırlarını görür ("Kampanyalar" bağlantısı) | Vade: son gönderilmiş anket yanıtı (yoksa kayıt tarihi) + `survey.cadence_months` |
| 2 | Tedarikçi Yöneticisi / Yönetici | Anket Kampanyaları → + Yeni veya şablonda "Kampanya başlat": Ad, Şablon, Değerlendirilen, Katılım, Anonim, Sonuç için en az yanıt, Açılış ve Kapanış tarihi, Dönem başı ve sonu, Sahip, Açıklama | Kullanımdan kalkmış şablonu listelemez ve reddeder; tarih ve eşik kuralları; `KMP-nnnn`, gizli tuz |
| 3 | Tedarikçi Yöneticisi | Değerlendirilenler sekmesi: "+ Seçerek ekle", "+ Süzgeçle ekle" (tedarikçi kritikliği, segment, tedarikçi tipi, satın alan / kullanan birim, angajman kritikliği, anket vadesi; "Eşleşenleri göster" ile ön izleme), "Tüm kritik tedarikçiler" / "Tüm önemli tedarikçiler" veya "Anket vadesi gelenler" | Seçicide yalnızca aktif tedarikçiler (arayüz); süzgeçle eklemede sunucu tedarikçi ilişkisini ve Aktif durumu süzer (PRF-İK-57); var olan hedef atlanır, "n eklendi, m zaten vardı" |
| 4 | Tedarikçi Yöneticisi | Davetliler sekmesi → "+ Davet et": kişi dizininden seçim ve/veya elle kullanıcı adları; değerlendirecekleri tedarikçiler (seçilmezse tümü) | Davetli etkin platform kullanıcısı olmalı, biri bile eşleşmezse hiçbir davet eklenmez (PRF-İK-59); kişi × hedef başına davet; birim verilmezse kişinin tek birimi; yinelenen atlanır; `INVITE` izi; kampanya açıksa yeni davetliye `survey.invited` |
| 5 | Tedarikçi Yöneticisi | "Kampanyayı aç" (onay iletisi: şablon dondurulur) | Açılış koşulları (PRF-İK-61); taslak şablonu yayımlar; `OPEN` izi; bekleyen davetlilere `survey.invited` bildirimi (PRF-İK-65a) |
| 6 | Sistem | — | Davetliye Anketlerim'de "Yeni" kartı, İşlerim'de "Yanıt bekleyen anketler", günlük iş özetinde "Anketler" bölümü; kapanışa `survey.reminder_days` gün kala yanıtlamamış davetliye `survey.reminder` |
| 7 | Tedarikçi Yöneticisi | Açıkken Ayarlar → Düzenle: yalnızca Ad, Açıklama, Kapanış tarihi, Sahip, Sonuç için en az yanıt; gerekirse yeni hedef ve davet ekler | Diğer alanlar 409 ile reddedilir |
| 8 | Tedarikçi Yöneticisi | "Kampanyayı kapat" (onay iletisi) | Yalnızca Açık kampanya; `CLOSE` izi; yanıtlar ve sonuçlar korunur |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
  state "Taslak" as draft
  state "Açık" as open
  state "Kapalı" as closed
  [*] --> draft : Kampanya oluşturuldu
  draft --> open : Kampanyayı aç
  open --> closed : Kampanyayı kapat
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Taslak | Ayarlar, hedefler ve davetler hazırlanır; yanıt alınmaz | Oluşturan | Tüm alanlar değişebilir |
| Açık | Yanıt alınır (tarih aralığında) | Tedarikçi Yöneticisi, Yönetici | Şablonda etkin soru; konu varsa en az bir hedef; davetli katılımda en az bir davet. Yalnızca ad, açıklama, kapanış, sahip ve en az yanıt değişir |
| Kapalı | Yanıt alınmaz, hedef ve davet eklenmez; sonuç görünür | Tedarikçi Yöneticisi, Yönetici | Yalnızca Açık kampanya kapatılır; kendiliğinden kapanma yoktur; geri açma yoktur |

Davet durumları: **Bekliyor** (davet oluşturuldu) → **Yanıtlandı** (davetli yanıtı gönderdi; Yanıt zamanı yazılır).
Geçişi yalnızca sistem yapar.

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| PRF-İK-53 | Kampanya kodu `KMP-0001` biçiminde sunucuda üretilir; sahip verilmezse oluşturan yazılır; her kampanyaya özgü gizli anonimlik tuzu sunucuda üretilir. Durum, açılış ve kapanış zamanı ve tuz istemciden yazılamaz. | Sistem otomatik yapar (K-017) |
| PRF-İK-54 | Değerlendirilen: Yok (bağımsız anket), Tedarikçi, Angajman (sunucu varsayılanı Yok, arayüz varsayılanı Tedarikçi). Katılım: Yalnızca davetliler, Tüm kullanıcılar. Anonim 0 veya 1. Sonuç için en az yanıt 1–100 (varsayılan 3). Kapanış tarihi açılıştan önce, dönem sonu dönem başından önce olamaz. | Sistem engeller (dönem: K-065) |
| PRF-İK-55 | Açılmış kampanyada yalnızca Ad, Açıklama, Kapanış tarihi, Sahip ve Sonuç için en az yanıt değişir; Kapalı kampanya arayüzde düzenlenemez. | Sistem engeller |
| PRF-İK-56 | Hedef kuralları: Kapalı kampanyaya hedef eklenmez; bağımsız ankette hedef olmaz; Angajman konulu kampanyada angajman zorunludur ve tedarikçi angajmandan alınır; Tedarikçi konulu kampanyada angajman seçilmez; aynı hedef ikinci kez eklenmez. | Sistem engeller |
| PRF-İK-57 | Toplu hedefleme: seçili tedarikçi veya angajman listesi ve/veya süzgeç. Süzgeçler birlikte (VE) uygulanır: tedarikçi kritikliği (`tier`), segment, tedarikçi tipi (`type_id`), satın alan veya kullanan birim (`org_unit_id`: angajmanın birimi ya da angajmanı kullanan birim), angajman kritikliği (`criticality`) ve `due` (değerlendirme takviminde anket vadesi geçmiş veya `schedule.warning_days` içinde). Tedarikçi konusunda tedarikçi ilişkisi olan ve tedarikçi durumu Aktif firmalar alınır; birim ve angajman kritikliği tedarikçinin bitmemiş bir angajmanında aranır. Angajman konusunda eşleşen tedarikçilerin Aktif angajmanları alınır. `preview: true` eklemeden eşleşenleri döner. Var olan hedef atlanır ve sayısı döner. | Sistem otomatik yapar (K-044, K-065) |
| PRF-İK-58 | Davet: kullanıcı adı listesi × hedefler (hedef seçilmezse kampanyanın tüm hedefleri); konu varsa hedefsiz davet olmaz, bağımsız ankette hedefli davet olmaz; hedef kampanyaya ait olmalıdır; Kapalı kampanyaya davet eklenmez; aynı kişi aynı hedef için ikinci kez davet edilmez (toplu davette atlanır). | Sistem engeller / otomatik yapar |
| PRF-İK-59 | Davetli etkin bir platform kullanıcısı olmalıdır; görünen ad veya e-posta kullanıcı adına çevrilir. Listede bir kişi bile eşleşmezse (yok, devre dışı, birden çok eşleşme) hiçbir davet eklenmez ve ileti kişileri sayar. Davette birim verilmezse kişinin tek birimi yazılır (birden çok birimi varsa boş kalır); birim, sonuçtaki birim kırılımında kullanılır (3.6). | Sistem engeller / otomatik yapar (K-065) |
| PRF-İK-60 | Hedef ve davet, kampanya Taslak veya Açık iken eklenebilir. | Sistem otomatik yapar |
| PRF-İK-61 | Açılış yalnızca Taslak kampanyada; şablonda etkin soru, konu varsa en az bir hedef, davetli katılımda en az bir davet gerekir. | Sistem engeller |
| PRF-İK-62 | Kampanya Açık durumda ve bugün açılış tarihi ile kapanış tarihi (dahil) arasındaysa yanıtlanabilir; tarih verilmemişse sınır yoktur. Kapanış tarihi geçince durum Açık kalır ama yanıt kabul edilmez. | Sistem engeller |
| PRF-İK-63 | Kapatma elle yapılır ve yalnızca Açık kampanyada geçerlidir. | Sistem engeller |
| PRF-İK-64 | Anonim kampanyada yanıt kişiyle ve davetle bağlanmaz; davet durumu (kim yanıtladı) görünür. Kişi anahtarı kampanya tuzu, kullanıcı adı ve hedeften SHA-256 ile üretilir. | Sistem otomatik yapar |
| PRF-İK-65 | Davetli katılımda, Açık kampanyadaki bekleyen davetler davetlinin İşlerim listesinde ve günlük iş özetinde ("Anketler") görünür. Tüm kullanıcılar katılımlı kampanya İşlerim'e girmez, yalnızca Anketlerim'de ve menü sayacında görünür. | Sistem otomatik yapar (K-024) |
| PRF-İK-65a | Davet bildirimi `survey.invited`: kampanya açılınca bekleyen davetlilere, açık kampanyaya sonradan eklenen davetliye; kişi başına bir ileti (birden çok hedef olsa da), açılış ileride ise başlama tarihiyle. Taslak kampanyada ileti gitmez. Hatırlatma `survey.reminder`: davetli katılımlı açık kampanyada kapanışa `survey.reminder_days` gün (varsayılan 3; 0 kapatır) veya daha az kala, yanıtlamamış davetliye sabah işinde; kişi ve kapanış tarihi başına bir kez, kapanış uzatılırsa yeniden. | Sistem otomatik yapar / Politika parametresi (K-065) |
| PRF-İK-66 | Anket sıklığı kritikliğe göre `survey.cadence_months` politikasındadır: Kritik 12, Önemli 12, Standart 24 ay. Vade, tedarikçiyi hedef alan son gönderilmiş yanıttan (amaçtan bağımsız: memnuniyet, risk değerlendirme veya başka amaçlı her anket sayılır; yoksa ilişkinin başlangıcından) hesaplanır; durum kuralları PRF-İK-32 ile aynıdır. Takvimde iş "Tedarikçi anketi", parametre açıklaması "tedarikçi anketi sıklığı" adını taşır (K-060). | Politika parametresi (K-006) |
| PRF-İK-67 | "Kritik tedarikçiler periyodik ankete konu" kontrolü: aktif ve kritik her tedarikçide son `survey.cadence_months.critical` × 30,44 gün içinde gönderilmiş anket yanıtı yoksa başarısız. | Sistem uyarır / işaretler (K-015) |

### Kabuller

- `PRF-KB-15` Kampanya şablonun bir uygulamasıdır; aynı şablondan birçok kampanya açılabilir ve açılan kampanya
  şablonu dondurur.
- `PRF-KB-16` Anketi tedarikçi değil, tedarikçiyle çalışan iç kullanıcılar yanıtlar; "değerlendirilen" tedarikçi veya
  angajmandır, yanıtlayan kurum çalışanıdır.
- `PRF-KB-17` Hedefleme elle seçimle veya süzgeçle (kritiklik, segment, tip, birim, angajman kritikliği, anket vadesi)
  yapılır; anket takvimi kampanyayı kendiliğinden açmaz, "Anket vadesi gelenler" yalnızca hedef ekler.
- `PRF-KB-18` Anonimlik yanıt içeriğinin kişiyle eşleşmemesidir; katılım (kimin yanıtladığı) yanıt oranı ve takip için
  görünür kalır (arayüz bunu Davetliler sekmesinde belirtir).

### Varsayımlar

- `PRF-V-11` Portalı ve anketleri yalnızca iç kullanıcılar yanıtlar (DURUM.md varsayımları). Geçersizse: tedarikçinin
  kendisinden öz değerlendirme veya soru formu toplamak için dış kullanıcı, bağlantıyla yanıt ve kimlik doğrulama
  gerekir; bugünkü model bunu desteklemez. Kurum bu varsayımı 2026-12-09'da doğruladı (K-077 md. 1): anketleri
  tedarikçinin şirket içindeki sahibi ve paydaşları yanıtlar.
- `PRF-V-12` Davet edilen kullanıcı adları platform kullanıcı adlarıyla birebir aynıdır (Entra'da dizinden seçilen ad).
  Geçersizse: davetli anketi Anketlerim'de göremez, yanıt oranı yapay olarak düşer ve hata iletisi üretilmez. K-065
  ile davette doğrulanır (PRF-İK-59).
- `PRF-V-13` Kampanya sahibi süreyi izler ve kampanyayı kapatır. Geçersizse: kampanyalar Açık kalır, bekleyen davetler
  kapanış tarihinden sonra da İşlerim'de ve günlük özette görünür.

### İstisnalar ve hata durumları

- Açık kampanyada izin dışı alan: "Açılmış kampanyada yalnızca ad, açıklama, kapanış tarihi ve sahip değişir" (409;
  ileti en az yanıt alanını saymaz ama alan değiştirilebilir).
- "Kullanımdan kalkmış şablonla kampanya açılamaz", "En az yanıt sayısı 1–100 olmalı", "Anonim 0 veya 1 olmalı",
  "Kapanış tarihi açılıştan önce olamaz".
- Hedef: "Kapalı kampanyaya hedef eklenemez" (409), "Bağımsız ankette değerlendirilen tedarikçi olmaz", "Angajman
  anketinde angajman seçilmeli", "Tedarikçi anketinde angajman seçilmez", "Bu hedef kampanyada zaten var" (tekil
  eklemede 409, toplu eklemede atlanır).
- Davet: "respondents kullanıcı adları listesi olmalı", "Önce değerlendirilecek tedarikçileri ekleyin", "Kapalı
  kampanyaya davet eklenemez", "Tedarikçi anketinde davet bir hedefe bağlanır (target_id)", "Bağımsız ankette hedef
  olmaz", "Hedef bu kampanyaya ait değil", "Bu kişi bu hedef için zaten davetli", "respondents: Davet edilemeyen
  kişiler: …; hiçbir davet eklenmedi." (400).
- Süzgeç: "segment şunlardan biri olmalı: …" (aynı biçim `tier`, `criticality`), "type_id kayıt numarası olmalı",
  "Hedef seçin: tedarikçi / angajman listesi veya süzgeç …" (400). Dönem: "period_end: Değerlendirilen dönemin sonu
  başından önce olamaz".
- Açma: "Kampanya '«durum»' durumunda; açılamaz", "Şablonda soru yok", "Değerlendirilecek en az bir tedarikçi ekleyin",
  "Davetli katılımda en az bir kişiyi davet edin". Arayüz taslak kampanyada eksikleri "Açmadan önce: …" notuyla
  listeler.
- Kapama: "Yalnızca açık kampanya kapatılır".

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Anket Kampanyaları (`tdr_survey_campaigns`) | Şablonun uygulanması | `template_id`, `subject`, `audience`, `anonymous`, `min_responses`, `opens_on`, `closes_on`, `period_start`, `period_end`, `owner`, `status`, `opened_at`, `closed_at`, `salt` | Açıldıktan sonra sınırlı değişir / `KMP-` |
| Değerlendirilen Tedarikçiler (`tdr_survey_targets`) | Kampanyanın değerlendirdiği tedarikçi veya angajman | `campaign_id`, `supplier_id`, `engagement_id` | Güncelleme uç noktası yok / kodsuz |
| Anket Davetleri (`tdr_survey_invitations`) | Kişi × hedef daveti | `campaign_id`, `respondent`, `target_id`, `org_unit_id`, `status` (Bekliyor, Yanıtlandı), `answered_at` | Güncelleme uç noktası yok; durumu sistem değiştirir / kodsuz |
| Politika Parametreleri (`tdr_policies`) | Anket sıklığı ve hatırlatma | `survey.cadence_months`, `schedule.warning_days`, `survey.reminder_days` (3) | Yönetici değiştirir |

### Kontroller, izlenebilirlik ve raporlama

- Denetim izi: kampanya `CREATE` / `UPDATE`; `TARGETS` (eklenen/atlanan sayısı), `INVITE` (oluşturulan/atlanan),
  `OPEN`, `CLOSE`.
- Kampanya ekranı üst kartları: Durum (kapanış tarihi), Değerlendirilen sayısı, Katılım (yanıtlanan / davet),
  Gönderilen yanıt (taslak sayısı, anonim işareti); sekmeler Sonuçlar, Değerlendirilenler, Davetliler, Ayarlar.
- Anketlerim: menüde yanıt bekleyen anket sayacı; kartta "Yeni", "Taslak", "Gönderildi", "Kapandı".
- İşlerim "Yanıt bekleyen anketler" ve günlük iş özeti (K-024).
- GRC Takvimi: Taslak ve Açık kampanyalar "Anket kampanyası" olayı olarak (açılıştan kapanış tarihine).
- Değerlendirme takvimi: "Geciken anket" kartı ve "Memnuniyet anketi · n ayda bir" satırları.
- Otomatik kontrol `supplier.surveys` (PRF-İK-67; bkz. Bölüm 05).
- Pano yanıtı toplam davet, yanıtlanan davet, açık kampanya ve gönderilen yanıt sayılarını döndürür; Genel Bakış bunları
  göstermez.

### Diğer süreçlerle bağ ve entegrasyon

- Firma kritikliği, tedarikçi durumu ve tedarikçi ilişkisi (Bölüm 02) hedeflemeyi belirler.
- Kişi dizini (`/directory`, bkz. Bölüm 01) davet penceresine kullanıcı listesini sağlar.
- Bildirim (kanal Bölüm 01): `survey.invited`, `survey.reminder` (PRF-İK-65a), `survey.closed` ve günlük iş özeti.
  MCP yalnızca takvimi okur.

### Açık noktalar ve öneriler

- `PRF-AN-23` **[Eksik]** Hedefleme yalnızca kritiklik ve elle seçimle yapılır; tedarikçi tipi, segment, satın alan
  birim, angajman kritikliği veya "anket vadesi gelenler" ile hedefleme yoktur; arayüz yalnızca kritik ve önemli
  kısayolunu sunar. Öneri: takvimden "vadesi gelenleri hedefle" ve tip/segment/birim süzgeçli toplu ekleme. **Giderildi (2026-12-09):** Değerlendirilenler sekmesindeki **+ Süzgeçle ekle** penceresi tedarikçi kritikliği, segment, tedarikçi tipi, satın alan veya kullanan birim, angajman kritikliği ve anket vadesiyle (birlikte uygulanır) toplu ekler; "Eşleşenleri göster" eklemeden önce listeyi gösterir. **Anket vadesi gelenler** düğmesi takvimde anket vadesi geçmiş veya yaklaşan tedarikçileri ekler; angajman konulu kampanyada toplu ekleme de düzeltildi (K-065 md. 9).
- `PRF-AN-24` **[Eksik]** Kampanya açıldığında davetliye ileti gitmez; kapanıştan önce hatırlatma yoktur; yanıt yalnızca
  günlük özette dolaylı hatırlatılır. Öneri: `survey.invited` ve `survey.reminder` bildirim olayları; hatırlatma
  günü politika parametresi (ör. kapanıştan 3 gün önce). **Giderildi (2026-12-09):** Kampanya açılınca bekleyen davetlilere, açık kampanyaya sonradan eklenen davetliye `survey.invited` bildirimi gider (kişi başına bir kez). Kapanışa `survey.reminder_days` gün (varsayılan 3; 0 kapatır, kurum değiştirebilir) kala yanıtlamamış davetliye sabah işinde `survey.reminder` hatırlatması gider; kapanış uzatılırsa yeniden hatırlatılır (K-065 md. 10).
- `PRF-AN-25` **[Risk]** Kapanış tarihi geçen kampanya Açık kalır; bekleyen davetler İşlerim'de ve günlük özette görünmeye
  devam eder, kullanıcı açınca "Anket şu anda yanıtlamaya açık değil" alır. Öneri: zamanlanmış görevde kapanış
  tarihinde otomatik kapatma veya İşlerim sorgusuna kapanış tarihi koşulu. **Giderildi (2026-12-07):** Kapanış tarihi geçen açık kampanya sabah hatırlatmalarında (günlük özetten önce) kendiliğinden kapanır (K-052). Denetim izine sistem adına "kendiliğinden kapandı" kaydı yazılır: kapanış tarihi, gönderilen yanıt, davet ve bekleyen davet sayısı. Kampanya sahibine `survey.closed` bildirimi gider. Kapanana kadar İşlerim kapanış tarihi geçmiş daveti göstermez; kampanya ekranı uyarır.
- `PRF-AN-26` **[Eksik]** Davet edilen kullanıcı adının varlığı ve etkinliği denetlenmez; davetteki birim alanı
  hiçbir sonuçta kullanılmaz; kampanyanın dönem başı ve sonu doğrulanmaz ve yalnızca Firma 360 verisinde döner.
  Öneri: davette kullanıcı doğrulaması; birim bazlı sonuç kırılımı veya alanın kaldırılması. **Giderildi (2026-12-09):** Davetli etkin bir platform kullanıcısı olmalıdır; eşleşmeyen veya devre dışı kişi varsa hiçbir davet eklenmez ve ileti kişileri sayar. Birim verilmezse kişinin tek birimi yazılır; Sonuçlar sekmesi birim bazında davet, yanıt oranı ve (anonim olmayan kampanyada) ortalama puan gösterir. Kampanyanın dönem sonu başından önce olamaz (K-065 md. 11).
- `PRF-AN-27` **[Çelişki]** Takvim ve otomatik kontrol amaçtan bağımsız her gönderilmiş yanıtı "anket yapıldı" sayar
  (risk değerlendirme anketi memnuniyet vadesini de sıfırlar); takvim bu işi "Memnuniyet anketi" olarak adlandırır,
  politika açıklaması da "memnuniyet anketi sıklığı" der. Öneri: amaca göre ayrı sıklık veya etiketi "Tedarikçi anketi"
  yapın. **Giderildi (2026-12-08):** Amaçtan bağımsız sayım korundu ve adlandırma buna uyduruldu: takvimde "Tedarikçi anketi", parametre açıklaması "tedarikçi anketi sıklığı; amacı ne olursa olsun gönderilmiş her anket yanıtı sayılır". Göç 8 açıklamayı yalnızca Yönetici değiştirmediyse günceller (PRF-İK-66, K-060 md. 8). Test: `tests/test_bolum01_05_celiski.py` (SablonKopyasi.test_anket_sikligi_aciklamasi).
- `PRF-AN-28` **[Karar bekliyor]** Tedarikçinin kendisinden anket (öz değerlendirme, güvenlik soru formu) toplama
  ihtiyacı varsayım gereği kapsam dışıdır (PRF-V-11). Kurum bu ihtiyacı doğrularsa dış katılımcı modeli için karar
  yazılmalıdır. **Giderildi (2026-12-09):** Kurum kararı (K-077 md. 1): tedarikçi anketlerini tedarikçinin kendisi değil, şirket içindeki sahibi ve paydaşları yanıtlar; dış katılımcı modeli kurulmaz ve PRF-V-11 kalıcı varsayım olur. Kişileri tek tek seçme yükünü kaldırmak için kampanyanın Davetliler sekmesine **Sahip ve paydaşları davet et** eklendi: seçilen (veya tüm) tedarikçiler için tedarikçi kartındaki sahip ile planlanan, aktif veya sona eren ilişkilerin iş sahibi kendi tedarikçisi adına davet edilir; ilişki hedefli kampanyada yalnızca o ilişkinin iş sahibi eklenir. Davetin birimi ilişkinin birimidir; kişi yalnızca firma sahibiyse kişinin tek birimi yazılır. Kullanıcı olarak bulunamayan veya devre dışı kişiler ve sahibi tanımsız tedarikçiler davet edilmez, sonuç iletisinde ad ad listelenir; zaten davetli kişi atlanır. Bağımsız ankette (tedarikçisiz) düğme görünmez. Test: `tests/test_k077.py`.

---

## 3.6 Yanıt toplama, sonuç analizi ve risk sinyali

**Amaç.** Yanıtları taslak ve gönderim aşamalarıyla güvenle toplamak, her yanıtı 0–100 puana çevirmek, kampanya, bölüm,
soru ve tedarikçi düzeyinde sonuç üretmek, anonimliği korumak ve eşiğin altında kalan risk sorularından tek adımda risk
kaydı açılmasını sağlamak.

**Kapsam.** Dahil: Anketlerim, yanıt başlatma, otomatik taslak kaydı, koşullu gösterim, zorunluluk, gönderim, puanlama,
sonuçlar, NPS, anonimlik eşiği, Firma 360 Anketler sekmesi, risk sinyali ve sinyalden risk açma. Hariç: açılan riskin
değerlendirmesi, işlenmesi ve kabulü (bkz. Bölüm 04).

**Dayanak.** ISO 31000 md. 6.4.2 Risk tanımlama (sinyalin risk kaydına aktarımı); K-009, K-015 (tek risk kaydı), K-018
(risk şirkete bağlı).

**Tetikleyiciler.** Kampanyanın açılması ve kullanıcının Anketlerim'de "Başla"; kampanya sonuçlarının incelenmesi;
sonuçlarda risk sinyali görülmesi.

**Girdiler / çıktılar.**
- Girdi: açık kampanya, davet veya herkese açık katılım, soru yanıtları.
- Çıktı: gönderilmiş yanıt ve puanı, davetin Yanıtlandı durumu, kampanya sonuçları, Firma 360 Anketler sekmesi, risk
  sinyalleri, anket kaynaklı risk kaydı (`origin_ref`, kaynak Anket).

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Kullanıcı oturumu olan her rol | Davetliyse veya katılım herkese açıksa anketi yanıtlar | Yanıt rolden bağımsızdır; yalnızca kendi yanıtını açar |
| Yönetici, Tedarikçi Yöneticisi | Sonuçları inceler, sinyalden risk açar | Sonuç görme; risk açma (risk yazma yetkisiyle) |
| Denetçi | Sonuçları inceler | Sonuç görme; risk açamaz |
| Birim Kullanıcısı | Kampanya sahibiyse sonuçları görür ve sinyalden risk açabilir | Sonuç yalnızca sahip olduğu kampanyada; risk yazma ve risk kapsamı Bölüm 04 kurallarıyla |
| Görüntüleyici | Firma 360 Anketler sekmesini görür | Kampanya sonuçlarını göremez |
| MCP anahtarı | — | Yanıt veremez, kampanya sonuçlarını okuyamaz; tedarikçi okuma iznine dayanarak Firma 360 anket özetini (`/suppliers/{id}/surveys`) okuyabilir |
| Yanıtlayan (kayıt görevi) | Kendi yanıtının sahibi | Yanıtı kişi anahtarıyla eşleşen kişi açar |
| Kampanya sahibi (kayıt görevi) | Sonuçların sorumlusu | Rol yetmese de kendi kampanyasının sonuçlarını görür |
| Risk sahibi (kayıt görevi) | Sinyalden açılan riskin sahibi; işlemi yapan kişi yazılır | Bölüm 04 |

### Süreç akışı

```mermaid
flowchart TD
  A["Yanıtlayan: Anketlerim ekranında Başla veya Devam et"] --> B{"Kampanya yanıta açık ve kişi davetli mi?"}
  B -->|Hayır| X["Sistem: yanıtı reddeder"]
  B -->|Evet| C["Sistem: kişi anahtarıyla tek taslak yanıt açar veya var olanı döner"]
  C --> D["Yanıtlayan: soruları yanıtlar, koşullu sorular açılır"]
  D --> E["Sistem: her değişikliği türüne göre denetleyip taslağa kaydeder"]
  E --> F["Yanıtlayan: Yanıtı gönder"]
  F --> G{"Görünen zorunlu soruların tümü yanıtlı mı?"}
  G -->|Hayır| D
  G -->|Evet| H["Sistem: gizli soru yanıtlarını siler, ağırlıklı puanı hesaplar, yanıtı dondurur"]
  H --> I["Sistem: daveti Yanıtlandı yapar, denetim izine yazar"]
  I --> J["Tedarikçi Yöneticisi: kampanya Sonuçlar sekmesini açar"]
  J --> K{"Anonim ve yanıt sayısı eşiğin altında mı?"}
  K -->|Evet| L["Sistem: ayrıntıyı gizler"]
  K -->|Hayır| M["Sistem: genel, bölüm, soru, tedarikçi puanı ve risk sinyallerini üretir"]
  M --> N{"Risk sinyali var mı?"}
  N -->|Evet| O["Tedarikçi Yöneticisi: sinyalleri seçip Seçilenler için risk aç"]
  O --> P["Sistem: her sinyal için tek risk kaydı açar - Bölüm 04"]
  N -->|Evet| Q["Tedarikçi Yöneticisi: sinyali aynı tedarikçi ve kategorideki açık riske kanıt olarak bağlar"]
  Q --> R["Sistem: değişmez bağlantı kaydı yazar, değerlendirilmiş riski yeniden değerlendirmeye işaretler"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Yanıtlayan | Genel → Anketlerim: "Yanıt bekleyen" ve "Diğer" kartları; "Başla" / "Devam et" / "Görüntüle" | Açık ve kapalı kampanyalarda kişinin davetlerini veya herkese açık hedefleri listeler; kapalı kampanyada yalnızca yanıtı olanları |
| 2 | Yanıtlayan | Anketi başlatır | Yanıta açıklık, hedef seçimi, davet varlığı; kişi anahtarı üzerinde kilit; tek taslak; `START` izi (PRF-İK-86f) |
| 3 | Yanıtlayan | Soruları yanıtlar | Arayüz değişiklikleri yaklaşık 0,7 saniye sonra toplu kaydeder ("Kaydedildi hh:mm"); sunucu her değeri tür kuralıyla denetler; boş değer yanıtı siler; taslak kaydı `DRAFT` izi |
| 4 | Yanıtlayan | "Yanıtı gönder" | Görünen zorunlu sorular yanıtlı olmalı; arayüz eksik soruları işaretler |
| 5 | Sistem | — | Koşulu sağlanmayan soruların yanıtını siler; yanıt puanını hesaplar; durumu Gönderildi yapar; davet Yanıtlandı; `ANSWER` izi (anonim işaretiyle); "Teşekkürler" ve kapanış metni |
| 6 | Tedarikçi Yöneticisi / Yönetici / Denetçi / kampanya sahibi | Kampanya → Sonuçlar | Göstergeler: Genel puan (0–100), Yanıt oranı, Tavsiye (NPS); önceki kampanyaya göre değişim; Bölüm puanları, Tedarikçi bazında grafik ve önceki puan; Birim bazında tablo; soru bazında dağılım, ortalama, metin yanıtları; **Excel'e aktar** |
| 7 | Tedarikçi Yöneticisi | "Risk sinyalleri" tablosunda risk kaydı olmayan sinyalleri seçer, "Seçilenler için risk aç" | Risk modülü açık, kullanıcı oturumu, risk yazma ve sonuç görme yetkisi; sinyali yeniden hesaplar; her referans için en çok bir risk; angajman sinyalinde risk angajmana bağlanır |
| 7a | Tedarikçi Yöneticisi | Riski olmayan sinyalde **Mevcut riske bağla**: aynı tedarikçi ve kategorideki açık risklerden birini seçer | Aynı yetkiler; değişmez bağlantı kaydı; değerlendirilmiş risk yeniden değerlendirilmeli olur; risk ayrıntısında "Anket sinyalleri" sekmesi (PRF-İK-86a) |
| 8 | Tüm roller | Firma 360 → Anketler sekmesi | Tedarikçinin hedef olduğu kampanyalar, amaç, dönem, durum, yanıt sayısı, puan; anonim ve eşik altında puan "gizli". Özet → "Son 12 ay" bölümünde son kampanyanın "Anket puanı" göstergesi ve önceki kampanyaya göre değişim |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
  state "Taslak" as draft
  state "Gönderildi" as submitted
  [*] --> draft : Başla
  draft --> draft : Otomatik kayıt
  draft --> submitted : Yanıtı gönder
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Taslak | Yanıt sürüyor; değerler kaydedilir ve silinebilir | Yanıtlayan | Kampanya yanıta açık; kişi başına kampanya ve hedef için tek yanıt |
| Gönderildi | Yanıt değişmez; sonuçlara girer | Yanıtlayan | Görünen zorunlu sorular yanıtlı; kampanya yanıta açık |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| PRF-İK-68 | Anketi yalnızca kullanıcı oturumu yanıtlar; MCP anahtarı yanıt veremez. | Sistem engeller |
| PRF-İK-69 | Davetli katılımda yalnızca (kampanya, kişi, hedef) için daveti olan kişi yanıt başlatır. Tüm kullanıcılar katılımında oturum açmış her kullanıcı her hedef için yanıt verebilir. Konu varsa yanıt bir hedefe bağlanır. | Sistem engeller |
| PRF-İK-70 | Kişi başına kampanya ve hedef için tek yanıt vardır; yanıt kişi anahtarıyla tekildir ve ikinci başlatma var olan yanıtı (gönderilmişse Gönderildi durumunu) döner. | Sistem engeller |
| PRF-İK-71 | Yanıtı yalnızca kişi anahtarı eşleşen kullanıcı açar ve kaydeder. | Sistem engeller |
| PRF-İK-72 | Gönderilmiş yanıt değiştirilemez; kampanya yanıta kapandıysa taslak da kaydedilemez. | Sistem engeller |
| PRF-İK-73 | Değer denetimi: 1–5 ölçek ve Tavsiye tamsayı ve aralıkta; Evet / Hayır ve Tek seçim seçeneklerden biri; Çoklu seçim en az bir, tekrarsız seçenek; Sayı sayısal; Tarih YYYY-AA-GG; Metin en çok 5000 karakter. | Sistem engeller |
| PRF-İK-74 | Koşul kaynağı sorunun yanıtı yoksa veya koşul sağlanmıyorsa soru gizlidir ve zorunlu sayılmaz; gönderimde gizli soruların yanıtları silinir. | Sistem otomatik yapar |
| PRF-İK-75 | Gönderim için görünen tüm zorunlu sorular yanıtlanmış olmalıdır. | Sistem engeller |
| PRF-İK-76 | Soru puanı (0–100): 1–5 ölçek (v − 1) × 25; Tavsiye v × 10; Evet / Hayır ve Tek seçim seçenek puanı; Çoklu seçim seçilen ve puanı olan seçeneklerin ortalaması; Metin, Sayı, Tarih ve puansız seçenek puanlanmaz. | Sistem otomatik yapar |
| PRF-İK-77 | Yanıt puanı = Σ(ağırlık × soru puanı) / Σ(ağırlık); ağırlığı 0 olan, puansız ve gizli sorular hariç; bir basamak. Puanlanacak soru yoksa yanıt puanı boştur. | Sistem otomatik yapar |
| PRF-İK-78 | Gönderimde davetli katılımda kişinin o hedefteki daveti Yanıtlandı olur ve Yanıt zamanı yazılır (anonim kampanyada da). | Sistem otomatik yapar |
| PRF-İK-79 | Kampanya sonuçlarını Tedarikçi Yöneticisi, Yönetici, Denetçi ve kampanya sahibi görür; MCP anahtarı göremez. Tedarikçi 360'taki kampanya puanları (`/suppliers/{id}/surveys`) da kampanya okuma izni ister; MCP anahtarı tedarikçiyi okuyabilse de anket puanını okuyamaz (K-060). | Sistem engeller |
| PRF-İK-80 | Anonim kampanyada gönderilmiş yanıt sayısı "Sonuç için en az yanıt" değerinin altındaysa yalnızca davet ve yanıt sayıları ile oran gösterilir, ayrıntı gizlenir. Eşik kampanya toplamına uygulanır. Firma 360 Anketler sekmesinde aynı eşik hedef bazında uygulanır. Anonim kampanyada yanıt kimlikleri sonuçta dönmez. | Sistem otomatik yapar |
| PRF-İK-81 | Sonuç ölçüleri: Yanıt oranı = Yanıtlandı davet / toplam davet × 100; Genel puan = gönderilmiş yanıt puanlarının ortalaması; Bölüm puanı = bölümdeki soru ortalama puanlarının ağırlıksız ortalaması; Tedarikçi bazında puan = hedefin yanıt puanlarının ortalaması; soru başına yanıt sayısı, ortalama, dağılım (sayı sorusunda en düşük ve en yüksek), metin ve tarih yanıtları (en çok 200). | Sistem otomatik yapar |
| PRF-İK-82 | NPS (Tavsiye sorusunda): 9–10 destekçi, 0–6 eleştirmen, 7–8 pasif; NPS = (destekçi − eleştirmen) / yanıt × 100, tamsayı. | Sistem otomatik yapar |
| PRF-İK-83 | Risk sinyali: risk kategorisi ve eşiği olan her soruda, her hedefin o sorudaki ortalama puanı eşiğin altındaysa sinyal oluşur. Sinyal referansı `survey:<kampanya kodu>:<soru kodu>:<tedarikçi kimliği>` biçimindedir; angajman konulu kampanyada sonuna `:e<angajman kimliği>` eklenir, aynı tedarikçinin iki angajmanı ayrı sinyaldir (K-065). O referansla açılmış ya da sinyalin kanıt olarak bağlandığı risk varsa sinyalde gösterilir. Bağımsız ankette hedef olmadığı için sinyal oluşmaz. | Sistem otomatik yapar |
| PRF-İK-84 | Sinyalden risk açma: risk modülü açık, kullanıcı oturumu, Risk Kaydı yazma yetkisi ve sonuç görme yetkisi gerekir. Aynı referansla ikinci risk açılmaz (zaten riski olan sinyal atlanır). | Sistem engeller |
| PRF-İK-85 | Açılan risk: Başlık "Anket sinyali: «soru»", tedarikçi, kategori sorudaki risk kategorisi, sahip işlemi yapan kullanıcı, risk iştahı istekte verilmezse 9, açıklama kampanya adı, ortalama ve eşik; neden, olay ve etki metinleri hazır yazılır; kaynak Anket; şirket verilmediği için `core.default_company` politikasındaki kendi şirketimiz; angajman konulu kampanyada sinyalin angajmanı (K-065). | Sistem otomatik yapar (K-015, K-018) |
| PRF-İK-86 | Risk açma isteği tümüyle değerlendirilir: seçilen referanslardan biri artık sinyal değilse (ör. yeni yanıtla ortalama eşiği geçtiyse) istek reddedilir ve hiçbir risk açılmaz. | Sistem engeller |
| PRF-İK-86a | Riski olmayan sinyal, aynı tedarikçi ve kategorideki açık bir riske kanıt olarak bağlanabilir (angajman sinyalinde riskin angajmanı boş veya aynı olmalı); sonuç ekranı bu riskleri önerir. Bağlantı değişmez kayıttır (`tdr_risk_signal_links`: özet, kampanya, bağlayan, zaman); değerlendirilmiş risk "yeniden değerlendirilmeli" işaretlenir. Bağlı sinyalden yeni risk açılmaz, aynı sinyal ikinci kez bağlanmaz, kapatılmış riske bağlanmaz. Yetki risk açmayla aynıdır; riskin birim kapsamı denetlenir. | Sistem engeller / otomatik yapar (K-065) |
| PRF-İK-86b | Sonuçlar Excel'e aktarılır (Özet, Sorular, Tedarikçiler, Birimler, Risk sinyalleri sayfaları). Yetki ve anonimlik kuralı sonuç ekranıyla aynıdır: gizli puan dökümde de gizlidir, sonuç gizliyse yalnızca Özet sayfası gelir; metin yanıtları ve kişi bilgisi yer almaz; `EXPORT` izi. | Sistem engeller / otomatik yapar (K-065) |
| PRF-İK-86c | Eğilim: aynı şablon kodunun (sürümden bağımsız) aynı konudaki bir önceki açılmış kampanyasının genel ve hedef bazında görünür puanı ile değişim gösterilir; anonim kampanyada eşik altı puan karşılaştırmaya girmez. | Sistem otomatik yapar (K-065) |
| PRF-İK-86d | Skor kartı (`/suppliers/{id}/scorecard`) tedarikçinin son 12 ayda yanıt almış en son kampanyasının puanını, yanıt sayısını ve aynı şablonun önceki kampanyasındaki puanını döner; kampanya okuma izni ister (MCP anahtarına dönmez); anonim kampanyada eşik altı puan gizlidir. | Sistem otomatik yapar (K-065) |
| PRF-İK-86e | Birim kırılımı: davetteki birime göre davet, yanıtlanan ve yanıt oranı; anonim olmayan kampanyada ayrıca birimin yanıt sayısı ve ortalama puanı. Anonim kampanyada yanıt davetle eşleşmediği için yalnızca katılım gösterilir. | Sistem otomatik yapar (K-065) |
| PRF-İK-86f | Yanıt başlatma `START` (yanıt ve hedef numarasıyla) ve gönderilmeden kaydedilen taslak `DRAFT` (yanıtlı soru sayısıyla) kampanya üzerine denetim izine yazılır. Anonim kampanyada iz kişi, yanıt ve hedef bilgisi taşımaz; işlemi yapan "anonim" görünür. | Sistem otomatik yapar (K-065) |

### Kabuller

- `PRF-KB-19` Bireysel yanıt yöneticilere gösterilmez; anonim olmayan kampanyada da sonuçlar topludur, yanıtı yalnızca
  sahibi açar.
- `PRF-KB-20` Risk sinyali risk kaydını kendiliğinden açmaz; yetkili kişi sinyali seçer. Açılan kayıt ayrı bir
  "tedarikçi riski" değil, tedarikçi bağı olan kurumsal risktir (K-015, K-018).
- `PRF-KB-21` Sinyal kampanya, soru ve tedarikçi (angajman konulu kampanyada angajman) düzeyindedir; aynı sinyal için
  en çok bir risk açılır veya bir riske bağlanır.
- `PRF-KB-22` Sonuçlar ve sinyaller kampanya Açık iken de hesaplanır; ara sonuçtan risk açılabilir.

### Varsayımlar

- `PRF-V-14` Bir hedefin risk sorusundaki ortalaması anlamlı sayıda yanıta dayanır. Geçersizse: anonim olmayan
  kampanyada tek yanıtla sinyal oluşur ve risk açılabilir; sistem en az yanıt şartını yalnızca anonimlikte uygular.
- `PRF-V-15` Veritabanına doğrudan erişim yetkili ve sınırlı kişilerdedir. Geçersizse: kampanya tuzu ve kullanıcı
  adlarıyla kişi anahtarı yeniden hesaplanarak anonim yanıt kişiye bağlanabilir.
- `PRF-V-16` Kampanya sahibi olarak atanan kişi sonuçları görmeye uygundur. Geçersizse: sahip alanına yazılan herhangi
  bir kullanıcı (Birim Kullanıcısı dahil) sonuçları ve metin yanıtlarını görür.

### İstisnalar ve hata durumları

- MCP ile yanıt: "Anketleri kullanıcılar yanıtlar" (403).
- Başlatma: "Anket şu anda yanıtlamaya açık değil" (409), "Değerlendirilecek tedarikçiyi seçin (target_id)", "Bu ankete
  davetli değilsiniz" (403).
- Yanıt erişimi: "Yanıt bulunamadı" (404), "Bu yanıt size ait değil" (403).
- Kaydetme: "Gönderilmiş yanıt değiştirilemez" (409), "Anket yanıtlamaya kapandı" (409), "answers liste olmalı",
  "Yanıt bu ankete ait olmayan bir soruya işaret ediyor".
- Değer: "'«soru»': 1–5 arasında bir değer seçin" (Tavsiye için 0–10), "seçeneklerden birini seçin", "seçeneklerden en
  az birini seçin", "sayı girin", "tarih YYYY-AA-GG olmalı", "en fazla 5000 karakter".
- Gönderim: "Zorunlu soruları yanıtlayın: …" (ilk beş soru); arayüzde "n zorunlu soru yanıtlanmadı".
- Otomatik kayıt hatası: arayüz "Kaydedilemedi: …" gösterir ve değişiklikleri bir sonraki kayıtta yeniden dener.
- Sonuç: "MCP anahtarı anket sonuçlarını okuyamaz", "Anket sonuçlarını görme yetkiniz yok" (403); anonim eşik altı
  "Anonimliği korumak için en az N yanıt gerekli".
- Risk açma: "Risk modülü kapalı" (404), "origin_refs listesi gerekli", "Sinyal bulunamadı veya artık eşiğin altında
  değil" (400); risk kaydının kendi kuralları (ör. iştah 1–25) Bölüm 04'te.

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Anket Yanıtları (`tdr_survey_responses`) | Kişi × kampanya × hedef yanıtı | `campaign_id`, `target_id`, `invitation_id` (anonimde boş), `respondent` (anonimde boş), `respondent_key`, `status` (Taslak, Gönderildi), `score`, `started_at`, `submitted_at`; (kampanya, kişi anahtarı) tekil | Gönderilince uygulama kuralıyla değişmez; genel API'si yok / kodsuz |
| Yanıt Ayrıntıları (`tdr_survey_answers`) | Soru yanıtı ve puanı | `response_id`, `question_id`, `value_text`, `value_number`, `values_json`, `score`; (yanıt, soru) tekil | Gönderilince değişmez; genel API'si yok / kodsuz |
| Risk Kaydı (`tdr_supplier_risks`) | Sinyalden açılan risk | `origin_ref`, `source` = Anket, `category`, `supplier_id`, `engagement_id` (angajman sinyalinde), `owner`, `appetite`, `needs_reassessment` | Bölüm 04 / `RSK-` |
| Riske Bağlanan Sinyaller (`tdr_risk_signal_links`) | Var olan riske kanıt olarak bağlanan anket sinyali | `risk_id`, `origin_ref`, `source` (Anket), `campaign_id`, `summary`, `linked_by`, `linked_at`; (risk, referans) tekil | Değişmez / kodsuz |

### Kontroller, izlenebilirlik ve raporlama

- Denetim izi: başlatma `START`, taslak `DRAFT` (anonimde kişisiz, PRF-İK-86f), gönderim `ANSWER` (kampanya ve anonim
  işaretiyle); sinyalden risk `CREATE` (referansla); riske bağlama `CREATE` (bağlantı) ve riskte `LINK_SIGNAL`;
  dışa aktarım `EXPORT`.
- İzlenebilirlik: risk kaydındaki "Kaynak (anket sinyali)" (`origin_ref`) kampanya, soru ve tedarikçiyi gösterir; sinyal
  tablosu riskin koduna bağlantı verir.
- Sonuç ekranı: Genel puan, Yanıt oranı (≥ %70 iyi, ≥ %40 orta), Tavsiye (NPS) göstergeleri; Tedarikçi bazında grafik
  (50 ve 75 puan eşikleriyle renklendirilir); önceki kampanyayla eğilim; "Birim bazında" tablosu; "Risk sinyalleri
  (n)" tablosu (Tedarikçi, Soru, Kategori, Puan / eşik, Risk; "Kanıt olarak bağlı" işareti, "Mevcut riske bağla");
  "Excel'e aktar".
- Firma 360 → Anketler sekmesi (`/suppliers/{id}/surveys`): Kampanya, Amaç, Dönem, Durum, Yanıt, Puan; Özet → "Son 12
  ay" bölümünde "Anket puanı" göstergesi (skor kartı, PRF-İK-86d).
- Risk ayrıntısı → "Anket sinyalleri" sekmesi: riske kanıt olarak bağlanan sinyaller (özet, bağlayan, zaman).

### Diğer süreçlerle bağ ve entegrasyon

- Risk Kaydı (Bölüm 04): sinyalden açılan risk kaynak "Anket" ile işaretlenir; değerlendirme, işleme ve kabul orada
  yürür.
- Firma 360 (Bölüm 02): Anketler sekmesi.
- İç otomatik kontroller (Bölüm 05): anket kapsamı kuralı.
- MCP: kampanya sonuçlarına erişemez; Firma 360 anket özeti tedarikçi okuma izniyle açıktır (bkz. PRF-AN-33).

### Açık noktalar ve öneriler

- `PRF-AN-29` **[Risk]** Anonim kampanyada en az yanıt eşiği kampanya toplamına uygulanır; tek yanıtı olan bir hedefin
  puanı, soru dağılımı ve metin yanıtları sonuçta görünür. Davet listesi kimin hangi tedarikçiyi değerlendirdiğini ve
  yanıtladığını gösterdiğinden bu puan kişiye bağlanabilir. Açık kampanyada eşik düşürülebilir. Öneri: eşiği hedef ve
  bölüm düzeyinde de uygulayın; açıldıktan sonra eşik yalnızca artırılabilsin; anonim kampanyada metin sorusu için
  tasarımcıya uyarı gösterin. **Giderildi (2026-12-07):** Eşik hedef ve soru düzeyinde de uygulanır. Az yanıtlı hedefin puanı ve risk sinyali, az yanıtlı sorunun dağılımı ve yanıtları gizlenir. Açılmış kampanyada eşik yalnızca artırılabilir. Anonim kampanyada metin sorusu varsa kampanya ekranında uyarı çıkar.
- `PRF-AN-30` **[Risk]** Kampanya tuzu "gizli" olarak tasarlanmıştır ama genel liste ve kayıt okuma uçlarında her
  okuma yetkilisine, dışa aktarımda Tedarikçi Yöneticisi ve Yöneticiye döner (yalnızca kampanya bağlamı gizler). Gönderim anı ayrıca
  davetin Yanıt zamanı ve denetim izindeki `ANSWER` kaydıyla saniye düzeyinde eşleşir. Öneri: tuzu tüm okuma ve dışa
  aktarım yanıtlarından çıkarın; anonim kampanyada davet ve iz zamanını güne yuvarlayın. **Giderildi (2026-12-07):** Tuz sunucuda kalan alan oldu (`Resource.private`): API, meta veri, dışa aktarma, filtre ve sıralamada yer almaz. Anonim kampanyada yanıtın ve davetin yanıt zamanı güne yuvarlanır (K-045).
- `PRF-AN-31` **[Risk]** Sinyalden risk açılırken iştah istekte yoksa 9 gönderilir; bu, risk modülünün kategori bazlı
  risk iştahı beyanını ve `risk.default_appetite` politikasını devre dışı bırakır (bkz. Bölüm 04). Öneri: iştahı
  istekte yoksa hiç göndermeyin. **Giderildi (2026-12-07):** Sinyalden risk açılırken iştah istekte açıkça verilmedikçe gönderilmez (K-052). Risk modülü kategorinin iştah beyanını, yoksa `risk.default_appetite` değerini kullanır. Bu sayede Yönetici olmayan kullanıcı da sinyalden risk açabilir; önceden sabit 9 değeri kategori iştahından farklıysa 403 alıyordu.
- `PRF-AN-32` **[Eksik]** Sinyal referansı kampanya kodunu içerdiğinden her yeni kampanya aynı tedarikçi ve kategori için
  yeni risk açabilir; var olan açık riske bağlama önerilmez. Angajman konulu kampanyada riskin angajman bağı kurulmaz
  ve aynı tedarikçinin iki angajmanı aynı referansı üretir (ikinci sinyal birincinin riskini gösterir). Öneri:
  referansa hedef kimliğini ekleyin; aynı tedarikçi ve kategoride açık risk varsa "mevcut riske kanıt olarak bağla"
  seçeneği sunun; angajmanı riske taşıyın. **Giderildi (2026-12-09):** Angajman konulu kampanyada sinyal referansı angajmanı da içerir; aynı tedarikçinin iki angajmanı ayrı sinyal ve ayrı risk üretir, açılan risk angajmana bağlanır. Riski olmayan sinyal, aynı tedarikçi ve kategorideki açık bir riske **Mevcut riske bağla** ile değişmez bağlantı kaydıyla kanıt olarak bağlanır; değerlendirilmiş risk yeniden değerlendirmeye düşer ve bağlı sinyal yeni risk açmaz (K-065 md. 12).
- `PRF-AN-33` **[Çelişki]** MCP sözleşmesi "anket sonuçları"nın MCP'ye kapalı olduğunu söyler; MCP anahtarı tedarikçi
  okuma iznine dayanarak `/suppliers/{id}/surveys` ile kampanya bazında tedarikçi puanlarını okuyabilir. Öneri: bu uç
  noktada makine kimliğini reddedin veya sözleşmeyi güncelleyin. **Giderildi (2026-12-08):** `/suppliers/{id}/surveys` tedarikçi okumanın yanında kampanya okuma iznini de ister; MCP anahtarı 403 alır, MCP sözleşmesiyle uyumludur (PRF-İK-79, K-060 md. 10). Test: `tests/test_bolum01_05_celiski.py` (SablonKopyasi.test_anket_sonucu_mcp_ile_okunmaz).
- `PRF-AN-34` **[Çelişki]** Tedarikçi yönetimi kılavuzu "Risk amaçlı anketlerde düşük puan risk kaydına aktarılabilir"
  der; kodda sinyal amaçtan bağımsızdır, risk eşiği olan her soru (memnuniyet başlangıç şablonundaki "Taahhüt edilen
  sürelere uyum" dahil) sinyal üretir. Öneri: kılavuzu "risk kategorisi ve eşiği olan sorularda" diye düzeltin. **Giderildi (2026-12-08):** Kılavuz "risk kategorisi ve eşiği olan her soru, anketin amacından bağımsız olarak sinyal üretir" der (K-060 md. 20). Metin düzeltmesi; davranış değişmedi.
- `PRF-AN-35` **[Eksik]** Yanıt başlatma ve taslak kaydı denetim izine yazılmaz; proje kuralı her yazma işleminde iz
  ister. Öneri: anonimliği bozmayacak biçimde (kişi bilgisi olmadan, kampanya düzeyinde) iz. **Giderildi (2026-12-09):** Yanıt başlatma `START`, gönderilmeden taslak kaydı `DRAFT` olarak kampanya üzerine denetim izine yazılır. Anonim kampanyada iz kişi, yanıt ve hedef bilgisi taşımaz; işlemi yapan "anonim" görünür (K-065 md. 13).
- `PRF-AN-36` **[Eksik]** Sonuç dışa aktarımı (Excel), önceki kampanyayla karşılaştırma (eğilim) ve skor kartında anket
  puanı yoktur; Firma 360 "Son 12 ay" bölümü yalnızca SLA ve değerlendirme puanını gösterir. Öneri: sonuç dışa
  aktarımı ve skor kartına son kampanya puanı. **Giderildi (2026-12-09):** Sonuçlar sekmesindeki **Excel'e aktar** sonuçları sonuç ekranıyla aynı yetki ve anonimlik kuralıyla dışa aktarır. Sonuç ekranı aynı şablonun önceki kampanyasına göre genel ve tedarikçi bazında değişimi gösterir. Firma 360 "Son 12 ay" bölümüne ve skor kartı yanıtına son kampanyanın anket puanı eklendi (K-065 md. 14).
- `PRF-AN-37` **[Risk]** Sinyal ve risk açma en az yanıt şartı olmadan çalışır (anonim olmayan kampanyada tek yanıt
  yeter) ve kampanya Açık iken ara sonuçtan risk açılabilir. Öneri: sinyal için en az yanıt sayısı politika parametresi
  (ör. `survey.signal_min_responses`). **Giderildi (2026-12-07):** Risk sinyali için tedarikçi başına en az `survey.signal_min_responses` yanıt gerekir (varsayılan 3, 1–100; K-052). Anonim kampanyada kampanyanın en az yanıt eşiği daha büyükse o geçerlidir. Sonuç ekranı eşiğin altında kalan tedarikçi sayısını ve ara sonuç olduğunu gösterir. Açık kampanyadan açılan riskin açıklamasına "Ara sonuç: kampanya açıkken N yanıtla açıldı" yazılır; ara sonuçtan risk açmak yasaklanmaz, iz bırakır.

---

## 3.7 İzlenebilirlik

| Alt süreç | Kod (modül / kaynak) | Kararlar | Kılavuz |
|---|---|---|---|
| 3.1 SLA tanımı ve ölçümü | `tedarik/modules/performance.py` (`sla_definitions`, `sla_measurements`, `_measurement`, `missed`, `value_problem`, `_machine_source`, `scorecard`); `tedarik/modules/transfer.py` (`IMPORTABLE`); `tedarik/modules/grc.py` (`_rule_sla`); `tedarik/modules/dashboard.py` (`summary`); `docs/MCP_SOZLESMESI.md` Akış 1 | K-002, K-007, K-008, K-009, K-015, K-017, K-065 | `20-tedarikci-yonetimi.md` Hizmet seviyesi (SLA); `11-tedarikci-yoneticisi.md` Tedarikçi yaşam döngüsü; `12-birim-kullanicisi.md` Biriminizde açabileceğiniz kayıtlar |
| 3.2 Performans olay günlüğü | `tedarik/modules/performance.py` (`performance_events`, `_event`, `_same_reference`, `scorecard`); `tedarik/modules/dashboard.py` (`summary`); `docs/MCP_SOZLESMESI.md` Akış 2–3 | K-008, K-009, K-065 | `20-tedarikci-yonetimi.md` Performans |
| 3.3 Dönemsel performans değerlendirmesi | `tedarik/modules/performance.py` (`review_criteria`, `performance_reviews`, `review_scores`, `_score`, `_criterion`, `complete_review`, `approve_review`, `return_review`, `scorecard`, `seed`); `tedarik/modules/dashboard.py` (`schedule`); `tedarik/modules/core.py` (`DEFAULT_POLICIES`, `engagement_or_supplier`); `tedarik/modules/grc.py` (`_rule_reviews`); `tedarik/modules/firms.py` (`supplier_only`); `tedarik/modules/insights.py` (GRC Takvimi `supplier_review`) | K-006, K-015, K-044, K-065 | `20-tedarikci-yonetimi.md` Performans, Firma 360; `11-tedarikci-yoneticisi.md` Günlük işler |
| 3.4 Anket şablonu tasarımı | `tedarik/modules/surveys.py` (`survey_templates`, `survey_sections`, `survey_questions`, `_options`, `_question_rules`, `publish` (`retire_previous`), `retire`, `copy_template`, `reorder`, `STARTERS`); `tedarik/static/app.js` (`templateBuilder`, `questionEditor`, `previewTemplate`) | K-004, K-009, K-017, K-065 | `20-tedarikci-yonetimi.md` Anketler |
| 3.5 Anket kampanyası ve dağıtım | `tedarik/modules/surveys.py` (`survey_campaigns`, `survey_targets`, `survey_invitations`, `_campaign_rules`, `_target_rules`, `_invite_rules`, `add_targets`, `target_candidates`, `remind_pending_invitations`, `invite`, `open_campaign`, `close_campaign`); `tedarik/modules/dashboard.py` (`schedule`); `tedarik/modules/grc.py` (`_rule_surveys`); `tedarik/modules/insights.py` (İşlerim `surveys`, GRC Takvimi `survey`); `tedarik/notify.py` (`digest`); `tedarik/static/app.js` (`campaignPage`, `campaignTargets`, `campaignInvites`) | K-006, K-015, K-017, K-024, K-044, K-065 | `20-tedarikci-yonetimi.md` Anketler; `12-birim-kullanicisi.md` İşlerim |
| 3.6 Yanıt toplama, sonuç analizi ve risk sinyali | `tedarik/modules/surveys.py` (`my_surveys`, `start_response`, `save_answers`, `check_value`, `visible`, `results`, `_question_stats`, `apply_signals`, `link_signal`, `export_results`, `latest_supplier_score`, `_trail`, `supplier_surveys`); `tedarik/modules/risks.py` (`_risk_fields`: kaynak Anket, varsayılan şirket); `tedarik/static/app.js` (`mySurveys`, `respond`, `surveyForm`, `campaignResults`) | K-009, K-015, K-018, K-065 | `20-tedarikci-yonetimi.md` Anketler, Tedarikçi riski; `12-birim-kullanicisi.md` Anket yanıtlamak |
