# 04. Kurumsal risk yönetimi

> Özet: Bu bölüm platformun ISO 31000:2018'e göre işleyen kurumsal risk yönetimini anlatır: risk çerçevesinin kurulması, tek risk kaydında tanımlama, değerlendirme, işleme ve karar, anahtar risk göstergeleri (KRİ) ve gözden geçirme ile izleme, risk ve kontrol öz değerlendirmesi (RCSA), kayıp olayları, nicel (FAIR yaklaşımı, Monte Carlo) analiz ve raporlama. Tedarikçi riski ayrı bir kayıt değil, tedarikçi bağı olan kurumsal risktir (K-015, K-018); RCSA, kayıp olayı ve nicel risk K-027 ile eklenmiştir. Kurallar `tedarik/modules/risks.py` ve `tedarik/modules/incidents.py` içindedir.

## 4.0 Bölüm bağlamı

| No | Alt süreç | Temel kayıt | Bağı |
|---|---|---|---|
| 4.1 | Risk çerçevesi kurulumu | Risk Kriterleri, Risk İştahı, Risk Kataloğu, `risk.levels` | Diğer tüm alt süreçlerin parametresi |
| 4.2 | Risk tanımlama ve kayıt | Risk Kaydı (`tdr_supplier_risks`) | Bölüm 03, 05, 08, 09 kayıt üretir; 4.3'ü başlatır |
| 4.3 | Risk değerlendirme | Risk Değerlendirmeleri, Risk Değerlendirme Dönemleri | 4.4 kararlarının ön koşulu |
| 4.4 | Risk işleme | Risk Kararları, Risk İşleme Faaliyetleri | Kontroller ve istisnalar Bölüm 05'te |
| 4.5 | İzleme ve gözden geçirme | Anahtar Risk Göstergeleri, KRİ Ölçümleri | 4.3'e geri besleme (prosedürel) |
| 4.6 | Risk ve kontrol öz değerlendirmesi | Öz Değerlendirme (RCSA) ve kalemleri | Bulgu Bölüm 05/06'ya geçer |
| 4.7 | Kayıp olayları | Kayıp Olayları | KVKK ihlali bağı Bölüm 10 |
| 4.8 | Nicel risk analizi | Nicel Risk Analizleri | Kayıp olayları ile yan yana gösterilir |
| 4.9 | Risk raporlama | Risk Panosu, Genel Bakış, sağlık kontrolü | İşlerim, GRC Takvimi (Bölüm 01) |

Ortak puan modeli: içsel puan = olasılık × etki (1–25); artık puan = içsel × (1 − azaltıcı önlem katkısı); seviye `risk.levels` sınırlarından; iştah eşiği riskin kendi alanıdır (1–25).

Rol ayrımı: Bu bölümde "sistem rolü" Yönetici, Tedarikçi Yöneticisi, Birim Kullanıcısı, Denetçi ve Görüntüleyici'dir (yetkiyi bunlar belirler). Risk sahibi, değerlendiren, karar veren, faaliyet sorumlusu, KRİ sahibi, RCSA yanıtlayanı ve dönem sorumlusu "kayıt düzeyindeki görev"dir: kayıttaki bir alana yazılan addır ve kendiliğinden yetki vermez (tek istisna RCSA yanıtıdır, bkz. 4.6). Dış denetçi hesabı risk ekranlarına erişemez (bkz. Bölüm 01).

```mermaid
flowchart LR
  B02["Bölüm 02: şirket, birim, tedarikçi, angajman"] --> P41
  B01["Bölüm 01: politika parametreleri"] --> P41
  B03["Bölüm 03: anket risk sinyali"] --> P42
  B05["Bölüm 05: politika istisnası onayı"] --> P42
  B08["Bölüm 08: CMDB CI kuralları"] --> P42
  B09["Bölüm 09: veri varlığı riski"] --> P42
  B07["Bölüm 07: BİA risk bağı"] -.-> P42
  MCP["MCP anahtarı: KRİ ölçümü, kayıp olayı"] --> P45
  MCP --> P47
  B10["Bölüm 10: KVKK ihlali"] -.-> P47
  subgraph R04["Bölüm 04 Kurumsal risk yönetimi"]
    P41["4.1 Çerçeve"] --> P42["4.2 Tanımlama"]
    P42 --> P43["4.3 Değerlendirme"]
    P43 --> P44["4.4 İşleme ve karar"]
    P44 --> P45["4.5 İzleme"]
    P45 -.-> P43
    P46["4.6 RCSA"] -.-> P43
    P47["4.7 Kayıp olayları"] -.-> P48["4.8 Nicel analiz"]
    P43 --> P49["4.9 Raporlama"]
    P48 --> P49
  end
  P46 --> B0506["Bölüm 05/06: öz değerlendirme bulgusu"]
  P44 --> B05K["Bölüm 05: kontrol eşlemesi, istisnalar"]
  P49 --> B01R["Bölüm 01: İşlerim, GRC Takvimi, Sağlık Kontrolü, günlük özet"]
  P43 --> B06["Bölüm 06: denetim evreni önceliği"]
```

Kesikli oklar sistemin kendiliğinden yapmadığı, kullanıcıya bırakılmış geri beslemeleri gösterir.

## 4.1 Risk çerçevesi kurulumu

**Amaç.** Risklerin aynı ölçü ve eşiklerle tanımlanıp karşılaştırılabilmesi için ortak kriterleri, risk seviyelerini, kategori bazında iştah ve toleransı, yeniden kullanılabilir senaryoları ve riskin ait olduğu şirket kuralını kurmak.

**Kapsam.** Dahil: Risk Kriterleri (olasılık ve etki tanımları), `risk.levels` ve `risk.default_appetite` politika parametreleri, Risk İştahı beyanları, Risk Kataloğu, riskin şirkete bağlanma kuralı. Hariç: Şirketler ve Birimler ana verisi (bkz. Bölüm 02), Politika Parametreleri ekranının genel işleyişi (bkz. Bölüm 01).

**Dayanak.** ISO 31000:2018 md. 6.3 Kapsam, bağlam ve kriterler; md. 6.3.4 Risk kriterlerinin tanımlanması. K-005, K-017, K-018.

**Tetikleyiciler.** Kurulum (modülün başlangıç verisi), Yöneticinin kriter, seviye sınırı veya iştah değişikliği, yeni senaryo ihtiyacı. İştah beyanının gözden geçirme tarihi GRC Takvimi'nde ve sağlık kontrolünde izlenir (K-066).

**Girdiler / çıktılar.** Girdi: kurumun risk politikası ve iştah beyanı, Şirketler kaydı. Çıktı: kriter satırları, iştah beyanları (RIS-), senaryolar (RKT-), seviye sınırları; bunlar yeni riskin iştahını, seviyesini ve panolardaki sınıflandırmayı belirler.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Kriterleri, seviye sınırlarını, varsayılan iştahı, iştah beyanlarını, şirketleri ve varsayılan şirketi tanımlar | Risk Kriterleri, Risk İştahı, Politika Parametreleri, Şirketler yalnızca Yönetici tarafından yazılır |
| Tedarikçi Yöneticisi | Risk Kataloğu senaryolarını tanımlar | Risk Kataloğu: Tedarikçi Yöneticisi ve Yönetici |
| Birim Kullanıcısı, Denetçi, Görüntüleyici | Çerçeveyi okur; Birim Kullanıcısı katalogdan risk açabilir (4.2) | Okuma |
| İkinci Yönetici | Hazırlayanın iştah beyanı taslağını veya onaylı beyandaki değişiklik önerisini onaylar, iade eder ya da reddeder | Yönetici; beyanı hazırlayan veya değişikliği öneren kendi beyanına karar veremez (K-066) |

### Süreç akışı
```mermaid
flowchart TD
  A["Sistem: tablo boşsa öneri ölçeği ve politika değerlerini ekler"] --> B["Yönetici: Risk Kriterleri tanımlarını kuruma uyarlar"]
  B --> C["Yönetici: risk.levels, risk.default_appetite ve risk.categories parametrelerini belirler"]
  C --> D["Yönetici: kategori başına Risk İştahı beyanı girer"]
  D --> E{"Sistem: iştah ve tolerans 1-25 ve tolerans iştahtan küçük değil mi?"}
  E -->|Hayır| D
  E -->|Evet| E2["Sistem: beyanı Taslak kaydeder, öteki Yöneticilere bildirir"]
  E2 --> E3{"İkinci Yönetici: onaylıyor mu?"}
  E3 -->|İade veya red| D
  E3 -->|Onay| E4["Sistem: beyan Onaylı, sürüm değiştirilemez kayıt olarak yazılır"]
  E4 --> F["Tedarikçi Yöneticisi: Risk Kataloğu senaryolarını tanımlar"]
  F --> G["Yönetici: Şirketler ve core.default_company ayarını doğrular"]
  G --> H["Sistem: yeni riskte iştah, seviye ve şirketi bu çerçeveden belirler"]
```
| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Sistem | Kurulumda 5 olasılık ve 5 etki seviyesini, `risk.levels` ve `risk.default_appetite` değerlerini ekler | Kriter tablosu doluysa ve parametre varsa dokunmaz |
| 2 | Yönetici | Risk Kriterleri'nde seviye adı, sıklık karşılığı, finansal, operasyonel, itibar ve yasal etki tanımlarını düzenler | Boyut ve seviye birlikte tekil |
| 3 | Yönetici | Politika Parametreleri'nde seviye üst sınırlarını, varsayılan iştahı, önlem ağırlıklarını (`risk.mitigation_weights`), tolerans üstü kabul kuralını, gözden geçirme aralıklarını ve kurumun risk taksonomisini (`risk.categories`: kategori ekleme, ad değiştirme, pasif yapma) belirler | Değer JSON olarak saklanır ve parametrenin doğrulayıcısıyla denetlenir; kategori listesi için RSK-İK-13b (K-075) |
| 4 | Yönetici | Kategori başına iştah, tolerans, TL cinsinden yıllık kayıp eşiği, beyan metni, yönetim kararının dayanağı ve gözden geçirme tarihi girer | 1–25 aralığı, tolerans ≥ iştah, kategori tekil, kod RIS-; beyan Taslak kaydedilir ve etki doğurmaz (K-066) |
| 4a | İkinci Yönetici | Taslağı veya onaylı beyandaki değişiklik önerisini **Onayla**, **İade et** ya da **Reddet** ile sonuçlandırır; öneren **Önerimi geri çek** ile önerisini geri alır | Hazırlayan veya öneren karar veremez; red ve iade en az 10 karakter gerekçe ister; onayda yeni sürüm değiştirilemez kayıt olarak yazılır (K-066) |
| 5 | Tedarikçi Yöneticisi | Senaryo ekler: kategori, neden, risk olayı, iş etkisi, öneri olasılık ve etki | Kod RKT-; neden, olay, etki zorunlu; olasılık ve etki 1–5 (K-066) |
| 6 | Yönetici | Kendi şirketlerini ve müşterileri, varsayılan şirketi tanımlar | Bkz. Bölüm 02 |

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| RSK-İK-01 | Olasılık ve etki 1–5 tamsayıdır; içsel puan olasılık × etki (1–25). Ölçek boyutu kodda sabittir. | Sistem engeller |
| RSK-İK-02 | Aynı boyut (Olasılık / Etki) ve seviye için ikinci kriter tanımlanamaz; seviye 1–5 tamsayıdır (K-066). | Sistem engeller (tekillik) |
| RSK-İK-03 | Öneri ölçek: olasılık "Çok düşük" (10 yılda bir veya daha seyrek) ile "Çok yüksek" (yılda birden çok) arası; etki "Önemsiz" (100 bin TL altı, kesinti yok) ile "Çok büyük" (50 M TL üstü, 3 günü aşan kesinti, kalıcı itibar kaybı, faaliyet izni riski) arası. | Sistem otomatik yapar (yalnızca boş tabloda); sonra Yöneticinin tanımladığı veri |
| RSK-İK-04 | Kriter metinleri puan hesabına girmez; değerlendirmede ortak dil sağlar. | Prosedürel |
| RSK-İK-05 | Seviye, puanın `risk.levels` üst sınırlarına göre belirlenir: Düşük ≤ 4, Orta ≤ 9, Yüksek ≤ 15, Kritik ≤ 25. Değerlendirilmiş riskte artık, değerlendirilmemişte içsel puan kullanılır. | Politika parametresi (`risk.levels`, yukarıdaki değerler, Yönetici değiştirir) |
| RSK-İK-06 | İştah beyanı kategori başına tektir; iştah ve tolerans 1–25 aralığındadır; tolerans iştahtan düşük olamaz; beyan metni zorunludur; TL cinsinden eşik negatif olamaz. Kişinin açtığı beyan Taslak'tır ve etki doğurmaz; hazırlayandan farklı bir Yönetici onaylayınca geçerli olur, onaylayan ve onay tarihi onaydan yazılır. Onaylı beyandaki değişiklik öneri olarak bekler (beklerken ikinci öneri yapılamaz) ve onaylanınca yeni sürüm olur; her onaylı sürüm değiştirilemez kayıttır. Kurulum, demo ve göç gibi sistem işlemleri beyanı onaylı yazar (K-066). | Sistem engeller; dört göz |
| RSK-İK-07 | Yeni riskte iştah verilmemişse kategorinin etkin ve onaylı beyanındaki iştah, etkin beyan yoksa varsayılan iştah atanır. | Sistem otomatik yapar; Politika parametresi (`risk.default_appetite`, 9) |
| RSK-İK-08 | İştah riske yalnızca ilk kayıtta kopyalanır; beyanın veya riskin kategorisinin sonradan değişmesi mevcut riskin iştahını değiştirmez. | Sistem otomatik yapar |
| RSK-İK-09 | Tolerans iştahın üst sınırıdır. Artık riski kategorinin onaylı beyanındaki toleransı aşan riskin kabulü `risk.above_tolerance_acceptance` politikasına göre ya engellenir (`block`, varsayılan; risk işlenip yeniden değerlendirilir) ya da değerlendirmeyi yapandan farklı bir Yönetici üst yönetim onayının dayanağını (karar numarası ve tarihi) yazarak verir (`senior_approval`); tolerans ve dayanak karar kaydına yazılır. Risk ayrıntısı, Risk Panosu ve risk raporu tolerans aşımını ayrıca gösterir (K-066). | Sistem engeller; Politika parametresi (`risk.above_tolerance_acceptance`, block) |
| RSK-İK-10 | Senaryoda başlık, kategori, neden, risk olayı ve iş etkisi zorunludur; olasılık ve etki 1–5 tamsayıdır, varsayılanı 3'tür (K-066). | Sistem engeller |
| RSK-İK-11 | "Bu senaryodan risk aç" senaryonun başlık, kategori, neden, olay, etki, olasılık ve etkisini yeni risk formuna taşır; risk "Katalog şablonu" ile senaryoya bağlanır. Senaryonun sonraki değişikliği riske yansımaz. Pasif senaryoda düğme görünmez; pasif senaryoya bağlı yeni risk reddedilir (K-066). | Sistem otomatik yapar (arayüz) / engeller |
| RSK-İK-12 | Her risk bir şirkete bağlıdır. Şirket verilmezse `core.default_company` kodundaki etkin kendi şirketi, o yoksa tek etkin kendi şirketi atanır; ikisi de yoksa kayıt reddedilir. | Sistem engeller; Politika parametresi (`core.default_company`, `SRK-0001`) |
| RSK-İK-13 | Senaryo (RKT-) ve iştah beyanı (RIS-) kodları sunucuda üretilir. | Sistem otomatik yapar (K-017) |
| RSK-İK-13b | Risk kategorileri `risk.categories` politikasındaki sıralı listedir (`code` kod, `label` ekrandaki ad, `active` etkin mi). Varsayılan bugünkü 15 kategori ve adlarıdır, hepsi etkindir. Kod küçük harfle başlar, küçük harf, rakam ve alt çizgiden oluşur (2–40 karakter) ve tekildir; ad 2–60 karakter ve büyük/küçük harf farkı gözetmeden tekildir; en az bir kategori etkin olmalıdır. Yerleşik 15 kod (modüller bu kodlarla risk açar), politikaya bir kez kaydedilmiş kod ve kayıtlarda (risk, senaryo, iştah beyanı, anket sorusu) kullanılan kod listeden çıkarılamaz, yalnızca pasif yapılır. Pasif kategori yeni riskte, senaryoda, iştah beyanında ve anket sorusunda seçilemez, kategorisi değiştirilen kayıtta da seçilemez; kayıtlı kayıt kategorisini korur ve başka alanı değiştirilebilir. Modülün kendiliğinden açtığı risk (anket sinyali, CMDB kuralı, politika istisnası, veri varlığı, VKED) yerleşik kodu pasif olsa da açılır. Formlar, süzgeçler, Risk Panosu, risk raporu (mühürlü raporda o günkü adlar), dışa ve içe aktarım (ad veya kod), iştah beyanları, İşlerim, GRC Takvimi ve sağlık kontrolü kategorinin adını bu listeden alır. Taksonominin içeriği kurumun kararıdır (K-075). | Politika parametresi (`risk.categories`, Yönetici değiştirir); Sistem engeller |
| RSK-İK-13a | Onaylı ve etkin iştah beyanının gözden geçirme tarihi GRC Takvimi'nde "Risk iştahı gözden geçirme" olayıdır; tarihi geçen beyan GRC Sağlık Kontrolü'nde "Gözden geçirme tarihi geçmiş risk iştahı beyanları" (orta) maddesinde listelenir. Onay bekleyen taslak ve öneriler, hazırlayan dışındaki Yöneticilerin İşlerim'inde "Onayımı bekleyen iştah beyanları" olarak görünür ve `risk_appetite.approval` bildirimi gider (K-066). | Sistem uyarır |

### Kabuller
- `RSK-KB-01` Risk ölçeği 5×5'tir ve puan çarpımsaldır; kurum ölçeği değiştiremez, yalnızca seviye tanımlarını ve seviye sınırlarını değiştirir (K-005, K-018).
- `RSK-KB-02` İştah kategori düzeyinde beyan edilir, ancak kararlar riskin kendi "Risk iştahı eşiği" alanına göre işler; beyan yalnızca başlangıç değerini verir.
- `RSK-KB-03` Kategori listesi `risk.categories` politikasından gelir; varsayılanı 15 kategoridir (Stratejik'ten Çıkış'a). Kurum kategori ekler, adını değiştirir veya pasif yapar; yerleşik kodları çıkaramaz (RSK-İK-13b, K-075). Etki alanı listesi (7 alan) kodda sabittir. Anket sorusunun risk kategorisi aynı listeden, anketle ölçülen yerleşik 9 kategori ve kurumun eklediği kategorilerden seçilir.
- `RSK-KB-04` Tek kiracı içinde birden çok şirket vardır; risk "Kendi şirketimiz" veya "Müşteri" türündeki şirkete bağlanabilir (K-018).

### Varsayımlar
- `RSK-V-01` Tüm risk türleri için tek bir 5×5 ölçek ve çarpımsal puan yeterli ayrım sağlar. Geçersizse: farklı ölçek isteyen alanlar için puan ve seviye hesabı kodda değişmeli.
- `RSK-V-02` Kategori başına tek iştah eşiği yeterlidir. Geçersizse: şirket, birim veya süreç bazında iştah için beyan tekilliği ve iştah ataması yeniden tasarlanmalı.
- `RSK-V-03` `core.default_company` değeri (`SRK-0001`) kurulumda açılan kendi şirketimizi gösterir. Geçersizse: birden çok kendi şirketi olan kurulumda şirket verilmeden açılan riskler (anket sinyali, veri varlığı aktarımı) reddedilir.

### İstisnalar ve hata durumları
- "İştah ve tolerans 1–25 arasında olmalı", "Tolerans, iştahtan düşük olamaz"; aynı kategoriye ikinci beyan veya aynı boyut ve seviyeye ikinci kriter: "Kayıt çakışması veya geçersiz ilişki" (409).
- "Şirket seçin (riskin ait olduğu kendi şirketimiz veya müşteri)": varsayılan şirket belirlenemediğinde.
- Beyanı pasife alınan, taslak veya iade edilmiş kategoride yeni riskler varsayılan iştahı (9) alır.
- İştah beyanı (K-066): "Beyanı hazırlayan veya değişikliği öneren onaylayamaz ya da reddedemez; başka bir Yönetici karar verir" (403), "Bu beyanda onay bekleyen bir değişiklik var; önce o değişiklik onaylanır, reddedilir veya geri çekilir" (409), "Onaylı beyanda değişiklik yok", "Red gerekçesi en az 10 karakter olmalı", "TL cinsinden iştah eşiği negatif olamaz".
- Senaryo ve kriter (K-066): "Senaryonun olasılık ve etkisi 1–5 arasında tamsayı olmalı", "Kriter seviyesi 1–5 arasında tamsayı olmalı (5×5 ölçek)", "Pasif senaryodan risk açılamaz; senaryoyu etkinleştirin veya başka senaryo seçin".

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Risk Kriterleri (`tdr_risk_criteria`) | Ölçek seviyelerinin kurumdaki anlamı | Boyut, Seviye, Ad, Sıklık karşılığı, Finansal etki, Operasyonel etki, İtibar etkisi, Yasal / düzenleyici etki | Değişebilir; kodu yok |
| Risk İştahı (`tdr_risk_appetites`) | Kategori bazında iştah ve tolerans beyanı | Kategori (tekil), Risk iştahı eşiği, Tolerans eşiği, TL cinsinden yıllık iştah, İştah beyanı, Onay dayanağı, durum (Taslak, İade edildi, Onaylı), sürüm, Hazırlayan, Onaylayan, Onay tarihi, inceleme notu, onay bekleyen değişiklik, Gözden geçirme tarihi, etkin | Onaylı beyan yalnızca onaylanan öneriyle değişir; RIS- |
| Risk İştahı Sürümleri (`tdr_risk_appetite_versions`) | Onaylı beyanın her sürümü (K-066) | beyan, sürüm, kategori, iştah, tolerans, TL eşiği, beyan metni, dayanak, gözden geçirme tarihi, hazırlayan, onaylayan, onay zamanı, not | Değişmez; kodu yok |
| Risk Kataloğu (`tdr_risk_catalog`) | Yeniden kullanılabilir senaryolar | Başlık, kategori, Neden, Risk olayı, İş etkisi, olasılık, etki, etkin | Değişebilir; RKT- |
| Politika Parametreleri (`tdr_policies`) | `risk.levels`, `risk.default_appetite`, `core.default_company`, `risk.above_tolerance_acceptance` (K-066), `risk.categories` (K-075) | Parametre, değer | Değişebilir; kod yerine parametre anahtarı |

### Kontroller, izlenebilirlik ve raporlama
- Her ekleme ve güncelleme denetim izine düşer (kim, ne zaman, hangi alanlar). İştah beyanı kararları "DECIDE" olarak (karar, hazırlayan, öneri, not) yazılır; beyan ayrıntısı sürüm geçmişini gösterir (K-066).
- Seviye sınırları Risk Panosu'nda seviye dağılımı açıklamasında ve risk ayrıntısında gösterilir (4.9).

### Diğer süreçlerle bağ ve entegrasyon
- Şirketler, Birimler: Bölüm 02. Politika Parametreleri ekranı: Bölüm 01.
- Anket sorusunun risk kategorisi `risk.categories` listesinden seçilir (bkz. Bölüm 03).
- `risk.levels` veri varlığı risk puanının seviyesinde de kullanılır (bkz. Bölüm 09).

### Açık noktalar ve öneriler
- `RSK-AN-01` **[Eksik]** İştah beyanının onayı serbest metindir; dört göz ve sürüm yoktur, tek bir Yönetici beyanı değiştirebilir. Öneri: beyanı taslak–onaylı durumlarıyla, hazırlayandan farklı Yöneticinin onayıyla yönetmek ve onaylı beyanın geçmişini tutmak. **Giderildi (2026-12-09):** İştah beyanı Taslak, İade edildi ve Onaylı durumlarıyla dört göz onayından geçer: hazırlayan veya öneren karar veremez, onaylı beyandaki değişiklik öneri olarak bekler ve onaylanınca yeni sürüm olur. Her onaylı sürüm değiştirilemez `tdr_risk_appetite_versions` kaydıdır; onaylayan ve onay tarihi onaydan yazılır, risklerin eşiği yalnızca onaylı beyandan gelir (API: `POST /risk_appetites/{id}/decide`, `GET /risk_appetites/{id}/versions`). (K-066 md. 1).
- `RSK-AN-02` **[Eksik]** Tolerans hiçbir kuralda kullanılmaz. Öneri: toleransı aşan artık riskin kabulünü engellemek veya ayrı bir üst onaya bağlamak; panoda tolerans aşımını ayrı göstermek. **Giderildi (2026-12-09):** Toleransı aşan artık riskin kabulü `risk.above_tolerance_acceptance` politikasına bağlandı: `block` (varsayılan) reddeder, `senior_approval` değerlendirenden farklı Yönetici ve üst yönetim onayı dayanağı ister; tolerans ve dayanak karar kaydına yazılır. Risk Panosu, en yüksek riskler tablosu ve risk raporu tolerans aşımını ayrıca gösterir. (K-066 md. 2).
- `RSK-AN-03` **[Risk]** Beyan değişikliği ve kategori değişikliği mevcut risklerin iştahına yansımaz. Öneri: beyan değiştiğinde etkilenen açık riskleri listeleyip toplu güncelleme ve yeniden değerlendirme işareti sunmak. **Giderildi (2026-12-07):** İştah beyanı kaydında **Risklere uygula** (Yönetici; diğer roller için **Etkilenen riskler**) eşiği beyandan farklı olan açık, işlemdeki ve kabul edilmiş riskleri listeler (K-053; API: `GET /risk_appetites/{id}/affected`, `POST /risk_appetites/{id}/apply`). Yönetici seçtiği açık ve işlemdeki risklere yeni eşiği uygular. Değerlendirilmiş risk yeniden değerlendirilmeli işaretlenir, her risk için eski ve yeni eşik denetim izine yazılır, sahibine `risk.appetite_applied` bildirimi gider. Kabul edilmiş risk karar kaydıyla kilitli kalır; yeniden açılınca uygulanabilir. Kategori değişince eşik yeni kategorinin beyanından gelir (Yönetici aynı istekte farklı eşik verirse onunki). İştah eşiği değişikliği de yeniden değerlendirme işareti koyar; risk ayrıntısı eşik beyandan farklıysa uyarır.
- `RSK-AN-04` **[Risk]** `risk.levels` için doğrulama yoktur (sıralama, aralık, dört anahtar); değişiklik kayıtlı seviyeleri yeniden hesaplamaz, panolarda eski ve yeni sınırlarla hesaplanmış seviyeler bir arada kalır (yeniden açmaya etkisi için RSK-AN-21). Öneri: politika doğrulayıcısı ve değişiklikte açık risklerin seviyesini yeniden hesaplayan iş. **Giderildi (2026-12-07):** `risk.levels` doğrulanır: tam olarak `low`, `medium`, `high`, `critical` anahtarları; 1'den başlayan, kesin artan tamsayılar; kritik 25 (K-053). Politika kaydedilince bütün risklerin seviyesi yeni sınırlarla yeniden hesaplanır (artık puan, yoksa içsel puan) ve denetim izine `RELEVEL` yazılır. Politika değişikliğinin yan etkisi için çekirdekte `POLICY_EFFECTS` kancası eklendi.
- `RSK-AN-05` **[Eksik]** Senaryonun olasılık ve etkisi ile kriter seviye numarası 1–5 aralığında denetlenmez; aralık dışı senaryodan açılan risk kayıtta reddedilir. Pasif senaryoda "Bu senaryodan risk aç" düğmesi de gizlenmez. Öneri: aralık denetimi ve pasif senaryoda düğmenin kaldırılması. **Giderildi (2026-12-09):** Senaryonun olasılık ve etkisi ile kriter seviyesi 1–5 tamsayı olarak kayıtta denetlenir. Pasif senaryoda "Bu senaryodan risk aç" görünmez ve pasif senaryoya bağlı yeni risk sunucuda reddedilir. (K-066 md. 3).
- `RSK-AN-06` **[Eksik]** İştah beyanının gözden geçirme tarihi takvimde, İşlerim'de veya sağlık kontrolünde yer almaz. Öneri: GRC Takvimi olayı ve sağlık kontrolü maddesi. **Giderildi (2026-12-09):** Onaylı ve etkin beyanın gözden geçirme tarihi GRC Takvimi'nde "Risk iştahı gözden geçirme" olayıdır; tarihi geçen beyan sağlık kontrolünde `appetite_review_overdue` (orta) maddesindedir. Onay bekleyen beyanlar öteki Yöneticilerin İşlerim'inde listelenir ve `risk_appetite.approval` bildirimi gider. (K-066 md. 4).
- `RSK-AN-07` **[Karar bekliyor]** Kategori listesi kodda sabittir; kurumun risk taksonomisine göre düzenlenemez. Öneri: kategoriyi yönetilebilir tabloya taşımak veya sabit kalacağını karar olarak yazmak. **Giderildi (2026-12-09):** Kategori listesi `risk.categories` politikasına taşındı; varsayılanı bugünkü 15 kategoridir ve davranış değişmez. Taksonomi kurumun kararıdır: Yönetici Politika Parametreleri'nde kategori ekler, adını değiştirir veya pasif yapar; yerleşik ve kayıtlı kodlar çıkarılamaz, pasif kategori yeni kayıtta seçilemez (RSK-İK-13b). (K-075 md. 1).

## 4.2 Risk tanımlama ve kayıt

**Amaç.** Kurumun tüm risklerini (operasyonel, bilgi güvenliği, tedarikçi, uyum, teknik, müşteri) neden–olay–etki ifadesi, sahibi ve bağlamıyla tek risk kaydına almak.

**Kapsam.** Dahil: Risk Kaydı'nın elle açılması ve düzenlenmesi, diğer süreçlerden doğan riskler (anket sinyali, CMDB kuralı, politika istisnası, veri varlığı), risk ifadesi kalite denetimi, riske etkilenen CI bağlama. Hariç: kaynak süreçlerin kendi kuralları (bkz. Bölüm 03, 05, 08, 09), BİA (bkz. Bölüm 07), puanlama (4.3).

**Dayanak.** ISO 31000:2018 md. 6.4.2 Risk tanımlama; md. 6.2 İletişim ve danışma ("Danışılan paydaşlar" alanı). K-015, K-017, K-018, K-019, K-025, K-042.

**Tetikleyiciler.** Kullanıcı: Risk Kaydı listesinde "+ Yeni Risk", Risk Panosu'nda "+ Yeni risk", tedarikçi ayrıntısının risk sekmesinde "+ Risk aç", Risk Kataloğu'nda "Bu senaryodan risk aç". Başka süreç: anket sonuçlarında "Seçilenler için risk aç"; CMDB senkronu, MCP itmesi veya Yöneticinin kural değerlendirmesi; politika istisnasının onayı; veri varlığında "Risk kaydına aktar". Dosyadan içe aktarma yolu yoktur.

**Girdiler / çıktılar.** Girdi: başlık, şirket, risk türü, kategori, süreç, birim, tedarikçi/angajman veya etkilenen varlık, risk ifadesi, olasılık, etki, hedef olasılık ve etki, sahip, danışılan paydaşlar, yanıt stratejisi, işleme planı, gözden geçirme tarihi. Çıktı: "Açık" (veya "Aksiyon alınıyor") durumunda RSK- kodlu risk, içsel puan, seviye, kaynak; denetim izi.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Tedarikçi Yöneticisi | Risk açar, düzenler, CI bağlar | Risk Kaydı yazma; birim kısıtı yok |
| Birim Kullanıcısı | Kendi biriminin riskini açar ve düzenler | Yazma; birim kapsamı (RSK-İK-23) |
| Denetçi, Görüntüleyici | Riskleri okur | Okuma; tüm riskler, satır kısıtı yok |
| MCP anahtarı | Risk kaydını ve değerlendirmeleri okur | Yalnızca okuma |
| Risk sahibi (kayıt görevi) | Riskin hesap vereni; İşlerim, günlük özet ve RCSA ataması bu alana göre yapılır | Serbest metin; yetki vermez |
| Danışılan paydaşlar (kayıt görevi) | Tanımlamada görüşü alınanlar | Serbest metin |

### Süreç akışı
```mermaid
flowchart TD
  A["Kullanıcı: + Yeni risk veya senaryodan risk aç"] --> C
  A2["Kaynak süreç: anket sinyali, CMDB kuralı, istisna onayı, veri varlığı"] --> C
  C["Sistem: kod, şirket, iştah ve kaynak atar"] --> D{"Sistem: zorunlu alanlar ve iş kuralları sağlanıyor mu?"}
  D -->|Hayır| E["Sistem: kaydı reddeder ve iletiyi gösterir"]
  E --> A
  D -->|Evet| F{"Sistem: Birim Kullanıcısı ise risk kendi biriminde mi?"}
  F -->|Hayır| E
  F -->|Evet| G["Sistem: içsel puanı ve seviyeyi hesaplar, kaydeder"]
  G --> H["Sistem: denetim izine yazar"]
  H --> I["Risk sahibi: İfade kalitesi ile ifadeyi denetler"]
  I --> J["Risk sahibi: etkilenen CI'ları bağlar"]
  J --> K["Risk sahibi: değerlendirmeye geçer, bkz. 4.3"]
```
| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Kullanıcı veya kaynak süreç | Formu doldurur ya da kaynak kayıttan risk ister | Form tek kendi şirketi varsa onu önerir; senaryo alanlarını taşır |
| 2 | Sistem | Kod (RSK-), şirket, iştah ve kaynak atar | RSK-İK-12, İK-07, İK-21 |
| 3 | Sistem | Alanları denetler | RSK-İK-14 – İK-20 |
| 4 | Sistem | Birim kapsamını denetler | RSK-İK-23 |
| 5 | Sistem | İçsel puanı ve seviyeyi yazar, kaydı ve denetim izini oluşturur | Durum verilmezse "Açık" |
| 6 | Risk sahibi | "İfade kalitesi" ile neden–olay–etki yapısını denetler | Kural puanı; isteğe bağlı model önerisi kullanıcı onayıyla yazılır |
| 7 | Risk sahibi | "Varlıklar" sekmesinde "Etkilenen CI'ları seç" | Küme olarak bağlar; kural bağlarını korur |

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| RSK-İK-14 | Başlık, kategori ve risk sahibi zorunludur; olasılık ve etki verilmezse 3, durum verilmezse "Açık"tır. | Sistem engeller |
| RSK-İK-15 | Tedarikçi seçilmemişse "Etkilenen varlık / hizmet" zorunludur. | Sistem engeller |
| RSK-İK-16 | Angajman seçilip tedarikçi boşsa tedarikçi angajmandan doldurulur. | Sistem otomatik yapar |
| RSK-İK-17 | Neden, risk olayı veya iş etkisinden biri girilmişse risk sahibi, neden, olay ve etkinin dördü de dolu olmalıdır. | Sistem engeller |
| RSK-İK-18 | Hedef olasılık ve hedef etki 1–5 aralığındadır; hedef puan içsel puanı aşamaz. | Sistem engeller |
| RSK-İK-19 | "Fırsatı değerlendir" yanıtı yalnızca risk türü "Fırsat" olan riskte seçilir. | Sistem engeller |
| RSK-İK-20 | Yeni risk "Kabul edildi" veya "Kapalı" durumunda açılamaz (içe aktarımda da). Gözden geçirme tarihi verilmezse içsel seviyenin `risk.review_months` aralığı kadar sonrası atanır (K-066). | Sistem engeller / otomatik yapar |
| RSK-İK-21 | Kaynak sunucuda belirlenir: köken başvurusu `survey` ile başlıyorsa "Anket sinyali", `cmdb:` ise "CMDB kuralı", `exception:` ise "Politika istisnası", `data_table:` ise "Veri varlığı" (veri tablosundan aktarılan risk); değilse tedarikçi varsa "Tedarikçi", yoksa "Elle". Değer listesi yalnızca bu altı değerdir; üretilmeyen "Denetim bulgusu" ve "İş etki analizi" kaldırılmıştır (K-060). Kaynak, köken başvurusu, puanlar, seviye ve nicel alanlar API veya formdan yazılamaz. | Sistem otomatik yapar / engeller |
| RSK-İK-22 | İçsel puan her kayıtta olasılık × etki olarak yeniden yazılır; seviye değerlendirme yoksa içsel puandan hesaplanır. | Sistem otomatik yapar |
| RSK-İK-23 | Birim Kullanıcısı için riskin birimi: "Birim" alanı ile bağlı angajmanın birimi; angajman yoksa tedarikçinin tüm angajmanlarının birimleri. Bunlardan biri kullanıcının birimi değilse kayıt açılamaz ve değiştirilemez; birimi ve tedarikçisi olmayan riski Birim Kullanıcısı yazamaz. | Sistem engeller |
| RSK-İK-24 | Anket sinyali: risk kategorili sorunun tedarikçi ortalaması eşiğin altındadır; kampanya + soru + tedarikçi başına tek risk açılır, aynı köken başvurulu risk durumu ne olursa olsun varsa yenisi açılmaz. Sahip işlemi yapan kullanıcıdır; iştah istekte verilmezse kategorinin iştah beyanından, o da yoksa `risk.default_appetite` değerinden gelir (RSK-İK-07). Yalnızca kullanıcı oturumuyla. | Sistem otomatik yapar (bkz. Bölüm 03) |
| RSK-İK-25 | CMDB kuralı: kural × şirket başına tek risk; sahip `cmdb.rules` içindeki risk sahibi (varsayılan "Bilgi Güvenliği"), olasılık kuraldan, etki etkilenen CI'ların en yüksek iş kritikliğinden, gözden geçirme tarihi 30 gün sonrası; etkilenen CI'lar "CMDB kuralı" bağıyla bağlanır, kural kalkınca bağ kaldırılır, risk kendiliğinden kapanmaz. Şirketi eşlenmemiş CI risk açmaz. | Sistem otomatik yapar; Politika parametresi (`cmdb.rules`, bkz. Bölüm 08) |
| RSK-İK-26 | Politika istisnası "Onayda risk kaydı açılır" bağıyla onaylanınca risk açılır: kategori Uyum, olasılık × etki istisna düzeyinden (Düşük 2×2, Orta 3×3, Yüksek 3×5, Kritik 5×5), yanıt Üstlen, işleme planı telafi edici önlemler, gözden geçirme tarihi istisna bitişi. | Sistem otomatik yapar (K-042, bkz. Bölüm 05) |
| RSK-İK-27 | Veri varlığı aktarımı: tabloya bağlı "Kapalı" olmayan risk varsa yenisi açılmaz; kategori Kişisel veri, olasılık ve etki varlığın risk puanından. | Sistem engeller / otomatik yapar (bkz. Bölüm 09) |
| RSK-İK-28 | Riske elle CI bağlama küme olarak yapılır (en çok 500); kural bağları korunur; risk yazma yetkisi ve birim kapsamı gerekir. | Sistem engeller (bkz. Bölüm 08) |
| RSK-İK-29 | "İfade kalitesi": 100 puandan boş parça için 25, çok kısa parça, belirsiz başlık ve ölçülemeyen etki için 10, neden ile olayın aynı olması için 15, süreç bağı olmaması için 5 düşülür. Yapay zekâ yapılandırılmışsa model önerisi gösterilir ve yalnızca "Model önerisini uygula" ile kayda yazılır. | Sistem uyarır (K-025) |
| RSK-İK-30 | Risk kodu (RSK-) sunucuda üretilir; istekteki kod reddedilir. | Sistem otomatik yapar / engeller (K-017) |
| RSK-İK-30a | Risk Kaydı ve Risk İşleme Faaliyetleri "Aktarım" ekranından CSV veya XLSX ile içe aktarılır (K-007 hattı: şablon, deneme çalıştırması, satır sonuçları). Doğal anahtar riskte şirket ve başlık (şirket boşsa `core.default_company`), faaliyette risk (kod veya ad) ve başlıktır. Var olan kayıtta yalnızca boş alanlar doldurulur; yeni kayıtta risk ve faaliyet kuralları aynen uygulanır (K-066). | Sistem otomatik yapar / engeller |

### Kabuller
- `RSK-KB-05` Tek risk kaydı: tedarikçi riski, tedarikçi bağı olan kurumsal risktir; tablo ve uç nokta adı (`supplier_risks`) MCP sözleşmesi için korunur, ekranda "Risk Kaydı"dır (K-015, K-018).
- `RSK-KB-06` Risk sahibi kullanıcı hesabına bağlı değildir; serbest metindir ve İşlerim, günlük özet ve RCSA eşleşmesi kullanıcı adı veya görünen adla yapılır.
- `RSK-KB-07` Risk kaydını tüm roller okur; birim kapsamı yalnızca yazmayı sınırlar. Müşteri şirketlerinin riskleri de herkese görünür.
- `RSK-KB-08` BİA risk açmaz; BİA ekranı mevcut riski "BİA Riskleri" ile bağlar (bkz. Bölüm 07).
- `RSK-KB-09` Otomatik açılan risklerin (anket, CMDB, istisna, veri varlığı) puanı başlangıç önerisidir; açıklama metni puanın risk sahibince değerlendirileceğini belirtir.

### Varsayımlar
- `RSK-V-04` Risk sahibi alanına bir kullanıcının kullanıcı adı veya görünen adı yazılır. Geçersizse: risk İşlerim'e, günlük özete ve RCSA yanıtına hiç kimse için düşmez (ör. "Bilgi Güvenliği" gibi ekip adı).
- `RSK-V-05` Aynı risk birden çok kez elle açılmaz. Geçersizse: yinelenen kayıt denetimi olmadığından panolar ve portföy toplamları şişer.
- `RSK-V-06` Otomatik açılan riskleri sahipleri kısa sürede değerlendirir. Geçersizse: kural kaynaklı puanlar artık risk gibi raporlanmaz ama "Değerlendirilmemiş" sayısı birikir.

### İstisnalar ve hata durumları
- "Tedarikçi seçin ya da etkilenen varlık / hizmeti yazın", "Risk sahibi, neden, olay ve etki gerekli", "Olasılık ve etki 1–5 arasında olmalı", "Hedef olasılık ve etki 1–5 arasında olmalı", "Hedef risk, içsel riskten yüksek olamaz", "'Fırsatı değerlendir' yanıtı yalnızca fırsat türündeki risklerde seçilir", "Risk iştahı eşiği 1–25 aralığında tamsayı olmalı", "Gözden geçirme tarihi YYYY-AA-GG olmalı".
- "Kabul veya kapanış için kayıtlı değerlendirme ve karar gerekli" (yeni kayıtta terminal durum); "Bu alanlar sunucu tarafından yazılır: …" (kaynak, puan, kod gibi alan gönderildiğinde).
- "Yalnızca kendi biriminizin kayıtlarını değiştirebilirsiniz" (403): Birim Kullanıcısı kapsam dışı.
- Anket sinyali: "origin_refs listesi gerekli", "Sinyal bulunamadı veya artık eşiğin altında değil"; risk modülü kapalıysa "Risk modülü kapalı".
- Veri varlığı: "Bu veri varlığı için açık risk var: RSK-…" (409).

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Risk Kaydı (`tdr_supplier_risks`) | Tek kurumsal risk kaydı | Şirket, Risk türü (Tehdit/Fırsat), kategori, Süreç, Birim, tedarikçi, angajman, Etkilenen varlık / hizmet, Başlıca etki alanı, Neden, Risk olayı, İş etkisi, olasılık, etki, hedef olasılık ve etki, Risk iştahı eşiği, sahip, Danışılan paydaşlar, Yanıt stratejisi, Risk işleme planı, Gözden geçirme tarihi, Katalog şablonu, kaynak, köken başvurusu (`origin_ref`), İçsel ve Artık risk puanı, Risk seviyesi, Son değerlendirme, Beklenen yıllık kayıp, KS GRC risk kodu | Değişebilir (kararla kilitlenir, 4.4); RSK- |
| Risk–CI bağı (`tdr_risk_cis`) | Riskten etkilenen CI'lar | risk, CI, bağ kaynağı (kural / elle) | Küme olarak değişir |
| Riskin veri varlıkları (`tdr_risk_data_tables`) | Veri varlığından aktarılan risk bağı | risk, tablo | Bkz. Bölüm 09 |

### Kontroller, izlenebilirlik ve raporlama
- Elle açılışta "CREATE", otomatik açılışta köken başvurusuyla "CREATE", CMDB değerlendirmesinde ayrıca "EVALUATE", veri varlığında veri tablosu üzerinde "RAISE_RISK" denetim izi yazılır.
- GRC Sağlık Kontrolü: "Süreç, tedarikçi veya varlık bağı olmayan riskler" (süreç, tedarikçi ve köken başvurusu boş açık riskler), "Hiç değerlendirilmemiş açık riskler", CMDB açıksa "Etkilenen CI'ı kalmayan CMDB riskleri".
- Risk ayrıntısında kaynak "Elle" değilse kaynak etiketi gösterilir; alt başlık "Tedarikçi riski" veya "Kurumsal risk" ve şirket adıdır.

### Diğer süreçlerle bağ ve entegrasyon
- Bölüm 02: tedarikçi ayrıntısının risk sekmesi, angajman, şirket ve birim. Bölüm 03: anket risk sinyali. Bölüm 05: politika istisnası, kontrol eşlemesi (risk ayrıntısının "Kontroller" ve "İstisnalar" sekmeleri). Bölüm 07: BİA–risk bağı. Bölüm 08: CMDB kuralları, süreç bağı. Bölüm 09: veri varlığı riski.
- MCP: Risk Kaydı ve değerlendirmeler okunur; yazılamaz. Dışa aktarma: 4.9.

### Açık noktalar ve öneriler
- `RSK-AN-08` **[Risk]** Risk sahibi serbest metindir; CMDB riskleri ekip adıyla ("Bilgi Güvenliği") açılır ve hiçbir kullanıcının İşlerim'ine veya RCSA yanıtına düşmez. Öneri: sahibi kullanıcı (veya rol/ekip tablosu) seçimine çevirmek; `cmdb.rules` risk sahibini kullanıcı olarak doğrulamak. **Giderildi (2026-12-07):** Risk sahibi kullanıcı adıdır; ekip adı kişinin işleminde kabul edilmez (K-050). `cmdb.rules.risk_owner` varsayılanı boştur. Dolu değer etkin bir kullanıcı olmalıdır; aksi halde politika kaydedilmez. Kural riski açılırken sahip yoksa veya etkin değilse risk ilk etkin Yöneticiye atanır ve açıklamaya not düşülür. Eski sürümden kalan kullanıcı olmayan değer sağlık kontrolünde politika olarak listelenir.
- `RSK-AN-09` **[Eksik]** Risk Kaydı dosyadan içe aktarılamaz (yalnızca dışa aktarılır); K-015'in öngördüğü KS GRC Excel aktarımı yapılmamıştır. `core.default_company` açıklaması içe aktarımdan doğan risklerden söz eder. Öneri: risk ve faaliyet için aktarım hattına (K-007) doğal anahtarlı içe aktarma eklemek veya açıklamayı düzeltmek. **Giderildi (2026-12-09):** Risk Kaydı (doğal anahtar şirket + başlık, şirket boşsa `core.default_company`) ve Risk İşleme Faaliyetleri (risk + başlık) Aktarım ekranından CSV veya XLSX ile içe aktarılır; deneme çalıştırması ve satır sonuçları K-007 hattıyla aynıdır. Yeni kayıtta risk ve faaliyet kuralları aynen uygulanır, var olan kayıtta yalnızca boş alanlar doldurulur. (K-066 md. 5).
- `RSK-AN-10` **[Çelişki]** Kaynak listesinde "Denetim bulgusu" ve "İş etki analizi" vardır ama hiçbir yol bu değeri üretmez; veri varlığından aktarılan risk ise "Elle" görünür. Öneri: veri varlığı için ayrı kaynak değeri ve köken başvurusu; kullanılmayan değerleri kaldırmak ya da üreten yolu eklemek. **Giderildi (2026-12-08):** Veri varlığından aktarılan risk "Veri varlığı" kaynağı ve `data_table:` köken başvurusu taşır; göç 8 eski kayıtları düzeltti. Hiçbir yolun üretmediği "Denetim bulgusu" ve "İş etki analizi" değerleri listeden kaldırıldı (RSK-İK-21, K-060 md. 11). Test: `tests/test_bolum01_05_celiski.py` (VeriVarligiKaynagi).
- `RSK-AN-11` **[Çelişki]** Anket sinyalinden açılan risk iştahı istekte verilmezse 9 alır; kategorinin iştah beyanı ve `risk.default_appetite` atlanır. Öneri: iştahı göndermeyip RSK-İK-07 kuralını uygulamak. **Giderildi (2026-12-08):** Ö7'de giderilmişti (PRF-AN-31): iştah istekte verilmezse kategorinin iştah beyanı, o da yoksa `risk.default_appetite` uygulanır; RSK-İK-24 metni buna göre düzeltildi (K-060 md. 20). Test: `tests/test_bolum03_riskler.py` (SinyalVeIstah).
- `RSK-AN-12` **[Risk]** Veri varlığı aktarımı riski kullanıcı bilgisi olmadan kaydeder; Birim Kullanıcısı için birim kapsamı denetlenmez (bkz. Bölüm 09). Öneri: kaydı işlemi yapan kullanıcıyla açmak. **Giderildi (2026-12-07):** Veri varlığı riski genel kayıt yoluyla ve işlemi yapan kişinin kimliğiyle açılır; Birim Kullanıcısının birim kapsamı denetlenir (K-053). Risk sahibi veri sahibidir, kullanıcıya eşlenemiyorsa aktaran kişi olur. Denetim izine risk için `CREATE`, veri varlığı için `RAISE_RISK` yazılır.
- `RSK-AN-13` **[Risk]** Anket ve CMDB kökenli risk kapatılmış olsa bile aynı köken başvurusuyla yeniden kullanılır: sinyal tekrar oluştuğunda yeni risk açılmaz, CMDB kuralı CI'ları kapalı riske bağlamayı sürdürür. Öneri: kapalı riskte yeni risk açmak veya riski yeniden açma önerisiyle sahibine bildirmek. **Giderildi (2026-12-07):** Kapatılmış risk yeniden kullanılmaz. Anket sinyali seçilince ya da CMDB kuralı kapanıştan sonra yeniden tetiklenince yeni risk açılır (`köken#n`), CI'lar yeni riske bağlanır; eski riskin izine `RECUR` yazılır ve sahibine bildirim gider (`risk.signal_recurred`). Kapanışta süren maruziyet yeni risk açmaz; riskin kapanış zamanı (`closed_at`) tutulur (K-048).
- `RSK-AN-14` **[Karar bekliyor]** "KS GRC risk kodu" alanı K-016 sonrası işlevsizdir. Öneri: alanı formdan kaldırmak veya dış kayıt numarası olarak yeniden adlandırmak. **Giderildi (2026-12-09):** Alan kaldırılmadı, "Dış kayıt no (önceki sistem / ITSM)" olarak yeniden adlandırıldı ve risk aramasına eklendi; önceki sistemden veya ITSM aracından gelen numarayı taşır (K-074 md. 2).

## 4.3 Risk değerlendirme

**Amaç.** Riskin içsel puanını, azaltıcı önlemlerin katkısını ve artık puanını hesaplayıp iştahla karşılaştırmak; sonucu değiştirilemez kayıt olarak saklamak ve dönemsel değerlendirme ilerlemesini izlemek.

**Kapsam.** Dahil: "Değerlendir" işlemi, değişmez Risk Değerlendirmeleri, riskin özet puanları, iştah aşımı, Risk Değerlendirme Dönemleri ve ilerlemesi. Hariç: kabul ve kapanış kararı (4.4), öz değerlendirme (4.6), nicel analiz (4.8).

**Dayanak.** ISO 31000:2018 md. 6.4 Risk değerlendirme; md. 6.4.3 Risk analizi; md. 6.4.4 Risk derecelendirme ve karşılaştırma. K-005, K-009, K-018.

**Tetikleyiciler.** Risk sahibinin veya yetkili kullanıcının "Değerlendir" işlemi; yeniden açılan risk (yeni değerlendirme zorunlu); kabul veya kapanış öncesi risk değişikliği; açık değerlendirme dönemi; gözden geçirme tarihi; kırmızı KRİ, riske eşlenmiş kontrolün başarısız testi, riske bağlanan yeni kayıp olayı ve RCSA sapması (sistem riski "yeniden değerlendirilmeli" işaretler ve sahibine bildirir, değerlendirmeyi kendisi yapmaz; K-066).

**Girdiler / çıktılar.** Girdi: riskin güncel olasılık ve etkisi, azaltıcı önlemler (başlık, ağırlık, etkinlik), gerekçe. Çıktı: değişmez değerlendirme (içsel, azaltım yüzdesi, artık, o anki iştah, anlık görüntü, dönem), riskin Artık risk puanı, Risk seviyesi ve Son değerlendirme alanları.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Tedarikçi Yöneticisi | Riski değerlendirir; dönem açar ve kapatır | Değerlendirme: yazma seviyesi; Risk Değerlendirme Dönemleri: Tedarikçi Yöneticisi ve Yönetici |
| Birim Kullanıcısı | Kendi biriminin riskini değerlendirir | Yazma; birim kapsamı riskten |
| Denetçi, Görüntüleyici | Değerlendirmeleri ve dönemleri okur | Okuma |
| MCP anahtarı | Değerlendirmeleri okur | Yalnızca okuma |
| Değerlendiren (kayıt görevi) | Değerlendirmeyi kaydeden kullanıcı; kaydın "Değerlendiren" alanı | Sunucu oturumdaki kullanıcıyı yazar; iştah üstü kabulde onaylayamaz (4.4) |
| Dönem sorumlusu (kayıt görevi) | Dönemin "Sorumlu" alanı | Serbest metin; yetki vermez |

### Süreç akışı
```mermaid
flowchart TD
  A["Kullanıcı: risk ayrıntısında Değerlendir"] --> B{"Sistem: risk Kabul edildi veya Kapalı mı?"}
  B -->|Evet| X["Sistem: reddeder, önce yeniden açılmalı"]
  B -->|Hayır| C{"Sistem: sahip, neden, olay, etki ve gözden geçirme tarihi dolu mu?"}
  C -->|Hayır| Y["Sistem: eksik alanları bildirir, kaydı engeller"]
  C -->|Evet| D["Kullanıcı: azaltıcı önlemleri ağırlık ve etkinlikle girer, gerekçe yazar"]
  D --> E["Sistem: katkıyı, içsel ve artık puanı hesaplar"]
  E --> F["Sistem: değişmez değerlendirmeyi anlık görüntü ve o anki iştahla yazar"]
  F --> G["Sistem: açık dönemi bulup değerlendirmeye bağlar"]
  G --> H["Sistem: riskin artık puanını, seviyesini, son değerlendirme zamanını günceller"]
  H --> I{"Sistem: artık puan iştahı aşıyor mu?"}
  I -->|Evet| J["Sistem: iştah üstünde uyarısı, karar için bkz. 4.4"]
  I -->|Hayır| K["Sistem: iştah içinde"]
```
| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Kullanıcı | "Değerlendir" düğmesine basar | Terminal durumu ve ön koşul alanlarını denetler; arayüz eksik alanları "Önce riski düzenleyip şu alanları doldurun" diye gösterip kaydı kapatır |
| 2 | Kullanıcı | Önlem ekler: ad, katkı ağırlığı (varsayılan Düşük %20, Orta %40, Yüksek %60; `risk.mitigation_weights`), etkinlik (Etkili, Kısmen etkili) | Arayüz artık puanı ve iştah durumunu sunucudaki ağırlıklarla anında önizler |
| 3 | Kullanıcı | Gerekçe yazar, "Değerlendirmeyi kaydet" | Gerekçe zorunlu, en çok 5.000 karakter |
| 4 | Sistem | Hesaplar ve değişmez kaydı yazar | Anlık görüntü: kod, başlık, tedarikçi, angajman, varlık, şirket, süreç, sahip, risk ifadesi, olasılık, etki, gözden geçirme tarihi, yanıt stratejisi, işleme planı, yöntem `weighted-v1`, önlemler |
| 5 | Sistem | Dönemi bağlar, risk özetini günceller, denetim izine "ASSESS" yazar | En son tarihli değerlendirme özeti belirler |
| 6 | Tedarikçi Yöneticisi | Dönem açar (ad, şirket, başlangıç, bitiş, sorumlu, kapsam), durumunu Planlandı → Açık → Kapalı sırasıyla ilerletir | Dönem kuralları (RSK-İK-38 – İK-40); kapanışta sonuç ve risk profili dondurulur (K-066) |

### Durumlar ve geçişler
Risk Değerlendirme Dönemi:
```mermaid
stateDiagram-v2
  state "Planlandı" as planned
  state "Açık" as open
  state "Kapalı" as closed
  [*] --> planned
  planned --> open : Kullanıcı durumu değiştirir
  open --> closed : Kullanıcı kapatır, sistem sonucu dondurur
```
| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Planlandı | Dönem tanımlı, değerlendirme bağlanmaz | Tedarikçi Yöneticisi, Yönetici | Varsayılan durum |
| Açık | Dönem içindeki değerlendirmeler bu döneme bağlanır | Tedarikçi Yöneticisi, Yönetici | Yalnızca Planlandı'dan (K-066) |
| Kapalı | Dönem kilitli | Tedarikçi Yöneticisi, Yönetici | Yalnızca Açık'tan; kapanışta kapsam, ilerleme, risk listesi ve dönem sonu risk profili dondurulur; yalnızca açıklama değişir; yeniden açılamaz (K-066) |

Risk kaydının durumları 4.4'te verilmiştir; değerlendirme durumu değiştirmez.

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| RSK-İK-31 | "Kabul edildi" veya "Kapalı" risk değerlendirilemez. | Sistem engeller |
| RSK-İK-32 | Değerlendirme için risk sahibi, neden, olay, etki ve gözden geçirme tarihi dolu olmalıdır. | Sistem engeller |
| RSK-İK-33 | Gerekçe zorunludur, en çok 5.000 karakter. | Sistem engeller |
| RSK-İK-34 | Önlem listesi en çok 50 öğedir. Ağırlıklar ve "Kısmen etkili" önlemin aldığı oran `risk.mitigation_weights` politikasındadır (varsayılan Düşük %20, Orta %40, Yüksek %60, kısmen etkili %50; değerler 1–100 ve düşük ≤ orta ≤ yüksek). Toplam katkı `risk.max_mitigation_pct` ile sınırlıdır (bkz. RSK-AN-15). Değerlendirme ekranı aynı değerlerle önizler (K-066). | Politika parametresi (`risk.mitigation_weights`) |
| RSK-İK-35 | İçsel = riskin güncel olasılık × etkisi; artık = içsel × (1 − katkı). Değerlendirme ekranında olasılık ve etki girilmez; değişiklik risk formunda yapılır. | Sistem otomatik yapar |
| RSK-İK-36 | Değerlendirme kaydı değiştirilemez ve silinemez; o anki iştahı ve riskin anlık görüntüsünü saklar. Düzeltme yeni değerlendirmeyle yapılır. | Sistem engeller (veritabanı tetikleyicisi) |
| RSK-İK-37 | Riskin Artık risk puanı, Risk seviyesi ve Son değerlendirme alanları en son tarihli değerlendirmeden yazılır; geçmiş tarihli değerlendirme özeti değiştirmez. | Sistem otomatik yapar |
| RSK-İK-38 | Değerlendirme, değerlendirme gününü kapsayan ve durumu "Açık" olan döneme bağlanır; dönemin şirketi boş veya riskin şirketiyle aynı olmalıdır; birden çok aday varsa şirkete özgü dönem önce gelir (bkz. RSK-AN-17). | Sistem otomatik yapar |
| RSK-İK-39 | Dönem bitişi başlangıçtan önce olamaz; "Kapalı" dönemde yalnızca açıklama değişir. Durum yalnızca Planlandı → Açık → Kapalı sırasıyla ilerler; yeni dönem Kapalı açılamaz. Aynı kapsamda (aynı şirket ya da tüm şirketler) tarihleri çakışan iki dönem olamaz (K-066). Dönem kodu RDD-yıl-sıra. | Sistem engeller |
| RSK-İK-40 | Dönem ilerlemesi: kapsam, dönemin şirketindeki (şirket boşsa, tarihleri çakışan kendi Açık veya Kapalı dönemi olan şirketler dışındaki) "Açık", "Aksiyon alınıyor" ve "Kabul edildi" riskler; değerlendirilen, bu döneme bağlı (`cycle_id`) en az bir değerlendirmesi olan risk; oran yüzde olarak. Kapanışta kapsam, ilerleme, risk listesi ve dönem sonu risk profili (seviye dağılımı, iştah ve tolerans üstü, ortalama artık, içsel ve artık ısı haritası) dondurulur; sonradan açılan, kapanan veya değişen risk kapalı dönemin sonucunu değiştirmez (K-066). | Sistem otomatik yapar |
| RSK-İK-41 | Artık puan iştahı aşarsa yanıt "iştah üstünde" işaretlenir, risk ayrıntısında uyarı çıkar; kabul için 4.4 kuralları uygulanır. | Sistem uyarır |
| RSK-İK-41a | Riske eşlenmiş kontrolün başarısız testi, riske bağlanan yeni kayıp olayı ve sapan öz değerlendirme yanıtı (kırmızı KRİ için RSK-İK-64a) değerlendirilmiş ve kapanmamış riski "yeniden değerlendirilmeli" işaretler, nedenini kayda yazar (denetim izinde "FLAG") ve risk sahibine `risk.reassessment_needed` bildirimi gönderir; risk sahibinin İşlerim'inde nedeniyle görünür. Olay riskin son değerlendirmesinden önce öğrenildiyse (o değerlendirmede bilinebilirdi) işaret konmaz; değerlendirilmemiş riskte yalnızca bildirim gider. Yeni değerlendirme işareti ve nedeni kaldırır (K-066). | Sistem otomatik yapar |

### Kabuller
- `RSK-KB-10` Değerlendirmeler ve kararlar değiştirilemez (K-009); güncel değerlendirme en son tarihli kayıttır.
- `RSK-KB-11` Değerlendiren risk sahibi olmak zorunda değildir; yazma yetkisi ve birim kapsamı yeterlidir.
- `RSK-KB-12` Katkı yöntemi KS GRC ile aynıdır (K-005): önlemler beyan edilir, bağlı kontrollerden veya test sonuçlarından türetilmez. Önleme kontrol kodu (`control_ref`) API ile yazılabilir, arayüz göndermez.
- `RSK-KB-13` Dönem ilerlemesi değerlendirmenin `cycle_id` bağından hesaplanır; kapanmış dönemin sonucu kapanıştaki anlık görüntüdür (K-066).

### Varsayımlar
- `RSK-V-07` `risk.mitigation_weights` ağırlıkları (varsayılan %20/%40/%60) önlemlerin gerçek etkisini yeterince temsil eder. Geçersizse: artık puanlar sistematik olarak düşük veya yüksek çıkar; kurum ağırlıkları parametrede düzeltir.
- `RSK-V-08` Değerlendirenler önlemleri kanıta dayanarak ve abartmadan girer. Geçersizse: iki "Yüksek" önlemle artık puan 0'a iner ve iştah denetimi anlamını yitirir.
- `RSK-V-09` Aynı anda tek bir açık dönem (şirket başına) kullanılır. Aynı kapsamda çakışan dönem artık açılamaz (K-066); şirkete özgü dönem ile genel dönem çakışırsa şirkete özgü dönem önce gelir (RSK-İK-38).

### İstisnalar ve hata durumları
- "Yeni değerlendirme için riski yeniden açın" (409), "Önce risk sahibini, neden, olay ve etkiyi ve gözden geçirme tarihini kaydedin", "Bir değerlendirme gerekçesi girin (en fazla 5.000 karakter)".
- API'de hatalı önlem listesi: "mitigations en fazla 50 öğelik liste olmalı", "Her önlem için weight: low | medium | high", "effectiveness: effective | partial" (teknik ileti; Türkçe karşılığı yok).
- Dönem: "Dönem bitişi başlangıçtan önce olamaz", "Kapanmış değerlendirme dönemi değiştirilemez" (409), "Dönem durumu yalnızca Planlandı → Açık → Kapalı sırasıyla ilerler" (409), "Aynı kapsamda tarihleri çakışan dönem var: …" (409), "Dönem Planlandı veya Açık olarak açılır; kapanış açık dönemden yapılır" (K-066).

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Risk Değerlendirmeleri (`tdr_risk_assessments`) | Değerlendirmenin kanıtı | risk, Değerlendirme zamanı, Değerlendiren, Gerekçe, İçsel risk, Azaltım (%), Artık risk, iştah, Anlık görüntü, Değerlendirme dönemi | Değişmez; kodu yok |
| Risk Değerlendirme Dönemleri (`tdr_risk_cycles`) | Dönemsel değerlendirme | Ad, şirket, başlangıç, bitiş, durum, sorumlu, kapsam, açıklama, kapanış zamanı, dondurulmuş sonuç (K-066) | Kapalıyken yalnızca açıklama değişir; RDD-yıl |
| Risk Kaydı özet alanları | Son durumun hızlı okunması | Artık risk puanı, Risk seviyesi, Son değerlendirme | Yalnızca sunucu yazar |

### Kontroller, izlenebilirlik ve raporlama
- Değerlendirme ve dönem kayıtları denetim izine düşer ("ASSESS", "CREATE", "UPDATE"); dönem kapanışında "FREEZE" (kapsam, değerlendirilen, ilerleme, profil özeti), yeniden değerlendirme işaretinde "FLAG" (neden) yazılır (K-066).
- Risk ayrıntısının "Değerlendirme ve kararlar" sekmesi tüm değerlendirmeleri önlemleriyle zaman çizelgesinde gösterir.
- Dönem ayrıntısı: ilerleme, kapsamdaki risk, değerlendirilen, bekleyen ve "Değerlendirme bekleyen riskler" listesi; kapalı dönemde "Dondurulmuş" etiketi ve "Dönem sonu risk profili" (K-066); Risk Panosu'nda Planlandı ve Açık dönemler ilerleme çubuğuyla (4.9). GRC Takvimi'nde "Risk değerlendirme dönemi".
- GRC Sağlık Kontrolü: "Hiç değerlendirilmemiş açık riskler"; İşlerim: hiç değerlendirilmemiş riskler sahibine.

### Diğer süreçlerle bağ ve entegrasyon
- Artık ya da içsel puan, Bölüm 06 denetim evreni öncelik puanına ve Bölüm 05 istisna izleme listesindeki "risk iştahı üstü" işaretine girdi olur.
- GRC iç otomatik kontrolü "Açık riskler değerlendirilmiş ve gözden geçirme tarihi geçmemiş" kuralı bu kayıtları okur (bkz. Bölüm 05); MCP değerlendirmeleri okuyabilir.

### Açık noktalar ve öneriler
- `RSK-AN-15` **[Risk]** Azaltıcı önlemler beyandır: bağlı kontrollerin son test sonucu, kanıt veya kontrol kodu istenmez; katkı %100'e kadar çıkabilir. Kılavuz "bağlı kontrollerin katkısını" hesapladığını söyler. Öneri: önlemi Kontrol kütüphanesinden seçtirmek, başarısız son testte katkıyı sıfırlamak ya da uyarmak, en yüksek toplam katkıyı politikaya bağlamak. **Giderildi (2026-12-07):** Önlemlerin toplam katkısı `risk.max_mitigation_pct` ile sınırlıdır (varsayılan %80); artık risk önlem beyanıyla sıfırlanamaz (K-053). Uyum modülü açıkken önlem satırında kontrol seçilir (önce riske bağlı kontroller ve son test sonucu). Pasif ya da son testi başarısız kontrolün katkısı sayılmaz ve değerlendirme kaydında gerekçesiyle işaretlenir; kayıtta kontrol kodu ve son test sonucu saklanır. Önizleme ve değerlendirme yanıtı üst sınırı ve sayılmayan önlemleri gösterir. Kılavuz düzeltildi.
- `RSK-AN-16` **[Eksik]** Ağırlıklar ve kısmen etkili oranı kodda sabittir (CLAUDE.md "süreç kuralını koda gömme"). Öneri: `risk.mitigation_weights` politika parametresi. **Giderildi (2026-12-09):** Ağırlıklar ve kısmen etkili oranı `risk.mitigation_weights` politikasına taşındı (varsayılan 20/40/60, %50; doğrulayıcı 1–100 ve düşük ≤ orta ≤ yüksek). Sunucu hesabı ve değerlendirme ekranının önizlemesi aynı değerleri kullanır. (K-066 md. 6).
- `RSK-AN-17` **[Risk]** Dönem seçimindeki "şirkete özgü önce" sıralaması boş şirket değerini motorlar farklı sıralar: PostgreSQL'de azalan sırada boş değer başa geldiği için üretimde genel dönem, SQLite'ta şirkete özgü dönem seçilir. Öneri: sıralamayı motor bağımsız yazmak (ör. önce şirket eşleşmesi koşulu) ve iki motorda test. **Giderildi (2026-12-07):** Dönem seçimi `CASE WHEN company_id IS NULL THEN 1 ELSE 0 END` koşuluyla sıralanır; iki motorda şirkete özgü dönem önce gelir (K-053). İki motorda test edildi; demo verisinde grup geneli bir dönem vardır.
- `RSK-AN-18` **[Eksik]** Dönem ilerlemesi canlı risk listesinden hesaplanır; kapanmış dönemin sonucu sonradan açılan veya kapatılan risklerle değişir ve `cycle_id` kullanılmaz. Durum geçiş sırası ve dönem çakışması denetlenmez. Öneri: kapanışta kapsamı ve sonucu dondurmak; ilerlemeyi `cycle_id` ile saymak; Planlandı → Açık → Kapalı sırasını zorunlu kılmak. **Giderildi (2026-12-09):** İlerleme `cycle_id` ile sayılır; durum yalnızca Planlandı → Açık → Kapalı ilerler ve aynı kapsamda tarihleri çakışan dönem reddedilir. Kapanışta kapsam, ilerleme, risk listesi ve dönem sonu risk profili `result_json` alanına dondurulur (denetim izinde `FREEZE`); kapalı dönemin bağlamı bu anlık görüntüden okunur. (K-066 md. 7).
- `RSK-AN-19` **[Risk]** Değerlendirmeden sonra olasılık veya etki değişirse içsel puan güncellenir ama seviye eski artık puana göre kalır; ısı haritası (içsel) ile seviye dağılımı (artık) birbirini tutmaz. Öneri: olasılık/etki değişikliğinde riski "yeniden değerlendirilmeli" olarak işaretlemek. **Giderildi (2026-12-07):** Değerlendirilmiş riskte olasılık veya etki değişince risk "yeniden değerlendirilmeli" işaretlenir; işaret yeni değerlendirmeyle kalkar. Risk kartında uyarı, İşlerim'de etiket ve sağlık kontrolünde ayrı satır görünür (K-048).
- `RSK-AN-20` **[Eksik]** Kırmızı KRİ, başarısız kontrol testi, yeni kayıp olayı veya RCSA sapması değerlendirme gerekliliği doğurmaz. Öneri: bu olaylarda risk sahibine bildirim ve İşlerim kalemi. **Giderildi (2026-12-09):** Kırmızı KRİ'ye ek olarak riske eşlenmiş kontrolün başarısız testi, riske bağlanan yeni kayıp olayı ve sapan RCSA yanıtı değerlendirilmiş riski "yeniden değerlendirilmeli" işaretler, nedeni `reassessment_reason` alanına yazar ve sahibine `risk.reassessment_needed` bildirimi gönderir. Olay son değerlendirmeden önce öğrenildiyse işaret konmaz; risk sahibinin İşlerim'inde neden görünür. (K-066 md. 8).

## 4.4 Risk işleme

**Amaç.** Değerlendirilen risk için yanıt stratejisini seçmek, işleme faaliyetlerini planlayıp izlemek ve kabul, kapanış ya da yeniden açma kararını gerekçeli ve değiştirilemez biçimde kayda almak.

**Kapsam.** Dahil: yanıt stratejisi ve işleme planı, Risk İşleme Faaliyetleri, kabul, kapanış ve yeniden açma kararları, iştah üstü kabul istisnası, birim kapsamı. Hariç: kontrol tasarımı ve risk–kontrol eşlemesi (bkz. Bölüm 05), politika istisnası süreci (bkz. Bölüm 05), denetim bulgusu ve DÖF (bkz. Bölüm 06).

**Dayanak.** ISO 31000:2018 md. 6.5 Risk işleme; md. 6.5.2 Risk işleme seçeneklerinin belirlenmesi; md. 6.5.3 Risk işleme planlarının hazırlanması ve uygulanması. K-005, K-009, K-015, K-042.

**Tetikleyiciler.** Değerlendirme sonucu (özellikle iştah üstü); sağlık kontrolünde "Kontrolü veya işleme faaliyeti olmayan yüksek/kritik riskler"; gözden geçirme tarihi; kabul süresinin dolması (yalnızca listelerde görünür); değişiklik ihtiyacı (karar verilmiş risk için yeniden açma).

**Girdiler / çıktılar.** Girdi: güncel değerlendirme, strateji, faaliyet bilgileri, karar gerekçesi, gerekirse iştah istisnası gerekçesi. Çıktı: risk durumu, değişmez karar kaydı, RIF- kodlu faaliyetler, denetim izi.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Tüm kararlar; iştah üstü riskin kabulünü değerlendirenden farklı kişi olarak onaylar | Risk ve faaliyet yazma; iştah üstü kabul yalnızca Yönetici |
| Tedarikçi Yöneticisi | Strateji, faaliyet, iştah içi kabul, kapanış, yeniden açma | Yazma; iştah üstü kabul edemez |
| Birim Kullanıcısı | Kendi biriminin riskinde aynı işlemler | Yazma; birim kapsamı (risk ve faaliyet) |
| Denetçi, Görüntüleyici | Kararları ve faaliyetleri okur | Okuma |
| Karar veren (kayıt görevi) | Kararı veren kullanıcı ve o anki rolü | Sunucu oturumdan yazar |
| Faaliyet sorumlusu (kayıt görevi) | Faaliyetin "Sorumlu" alanı; İşlerim ve günlük özete düşer | Serbest metin; yetki vermez |

### Süreç akışı
```mermaid
flowchart TD
  A["Risk sahibi: yanıt stratejisi ve işleme planını yazar"] --> B["Risk sahibi: + Faaliyet ile sorumlu, hedef tarih, öncelik girer"]
  B --> C["Faaliyet sorumlusu: faaliyeti yürütür, durumunu günceller"]
  C --> D{"Kullanıcı: hangi karar?"}
  D -->|Kabul et| E{"Sistem: güncel değerlendirme, değişmemiş risk, Üstlen stratejisi, geçerli gözden geçirme tarihi var mı?"}
  D -->|Kapat| F{"Sistem: güncel değerlendirme, değişmemiş risk var ve açık faaliyet yok mu?"}
  E -->|Hayır| R["Sistem: reddeder"]
  F -->|Hayır| R
  E -->|Evet| G{"Sistem: artık puan iştahı aşıyor mu?"}
  G -->|Hayır| H["Sistem: değişmez karar kaydını yazar, durum Kabul edildi"]
  G -->|Evet| I{"Sistem: karar veren değerlendirenden farklı Yönetici ve istisna gerekçesi var mı?"}
  I -->|Hayır| R
  I -->|Evet| H
  F -->|Evet| K["Sistem: değişmez karar kaydını yazar, durum Kapalı"]
  H --> L["Kullanıcı: değişiklik gerekirse gerekçeyle Yeniden aç"]
  K --> L
  L --> M["Sistem: karar kaydı yazar, durum Açık, yeni değerlendirme gerekir"]
```
| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Risk sahibi | "Düzenle" ile strateji ve işleme planını, gerekirse durumu "Aksiyon alınıyor" yapar | Açık ↔ Aksiyon alınıyor geçişi koşulsuz; karar kaydı yazılmaz; Açık riske ilk faaliyet eklenince arayüz bu geçişi önerir (K-066) |
| 2 | Risk sahibi | "İşleme" sekmesinde "+ Faaliyet" | Terminal riske faaliyet eklenemez; kod RIF- |
| 3 | Faaliyet sorumlusu | **Başla**; yapılanları çözüm alanına yazıp **Doğrulamaya gönder**; gerekirse **İptal et** | Çözüm yazılmadan doğrulamaya gidilmez; faaliyet atanınca ve hedef tarih geçince sahibine bildirim (K-066) |
| 3a | Risk sahibi, Tedarikçi Yöneticisi veya Yönetici (faaliyet sahibinden farklı) | **Etkinliği doğrula** (doğrulama notuyla) ya da **Geri gönder** | Tamamlandı yalnızca doğrulamadan; doğrulayan, doğrulama ve kapanış zamanı yazılır (K-066) |
| 4 | Kullanıcı | "Kabul et": gerekçe ve gözden geçirme tarihi (seviyenin `risk.review_months` aralığı içinde); iştah üstündeyse istisna gerekçesi; tolerans üstündeyse politikaya göre düğme kapalıdır ya da üst onay dayanağı istenir (K-066) | Arayüz stratejiyi "Üstlen" gönderir, tarihi mevcut tarih geçerliyse onunla, değilse 180 gün sonrasıyla önerir; düğme yalnızca değerlendirme varsa görünür |
| 5 | Kullanıcı | "Kapat": gerekçe | Açık faaliyet denetimi |
| 6 | Sistem | Kararı yazar, denetim izine "UPDATE" ve "DECIDE" | Karar kaydı değişmez |
| 7 | Kullanıcı | Terminal riskte "Yeniden aç": yalnızca gerekçe | Başka alan değişemez; sonraki karar için yeni değerlendirme |

### Durumlar ve geçişler
Risk Kaydı:
```mermaid
stateDiagram-v2
  state "Açık" as open
  state "Aksiyon alınıyor" as in_treatment
  state "Kabul edildi" as accepted
  state "Kapalı" as closed
  [*] --> open
  [*] --> in_treatment
  open --> in_treatment : Düzenleme
  in_treatment --> open : Düzenleme
  open --> accepted : Kabul kararı
  in_treatment --> accepted : Kabul kararı
  open --> closed : Kapanış kararı
  in_treatment --> closed : Kapanış kararı
  accepted --> open : Yeniden açma kararı
  closed --> open : Yeniden açma kararı
```
| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Açık | Tanımlanmış, işleme kararı verilmemiş | Yazma yetkilisi | Yeni riskin varsayılanı; yeniden açmanın tek hedefi |
| Aksiyon alınıyor | İşleme sürüyor | Yazma yetkilisi | Koşul yok; faaliyetlerden türemez |
| Kabul edildi | Artık risk üstlenildi | Yazma yetkilisi; iştah üstündeyse yalnızca farklı Yönetici | RSK-İK-45 – İK-47; kayıt kilitlenir |
| Kapalı | Risk sona erdi | Yazma yetkilisi | RSK-İK-48; kayıt kilitlenir |

Risk İşleme Faaliyeti (kişi işlemlerinde Tamamlandı yalnızca Etkinlik doğrulamasından gelir; diğer geçişler serbesttir, ayrı diyagram verilmez; tipik sıra Açık, Üzerinde çalışılıyor, Etkinlik doğrulaması, Tamamlandı, K-066):
| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Açık | Planlandı | Yazma yetkilisi (birim kapsamı) | Varsayılan; yeni faaliyet Açık veya Üzerinde çalışılıyor başlar |
| Üzerinde çalışılıyor | Yürütülüyor | Aynı | Sıra denetlenmez; buradan doğrudan Tamamlandı'ya geçilmez (K-066) |
| Etkinlik doğrulaması | Etkinlik kontrol ediliyor | Aynı | Çözüm açıklaması zorunlu (K-066) |
| Tamamlandı | Bitti | Faaliyet sahibinden farklı risk sahibi, Tedarikçi Yöneticisi veya Yönetici | Yalnızca Etkinlik doğrulamasından; doğrulama notu zorunlu; doğrulayan, doğrulama ve kapanış zamanı otomatik; başka duruma dönünce doğrulama bilgisi silinir (K-066) |
| İptal | Vazgeçildi | Aynı | Kapanış zamanı otomatik |

Kapalı riskin faaliyeti yalnızca Tamamlandı veya İptal olabilir.

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| RSK-İK-42 | Yanıt stratejileri: Azalt, Kaçın, Paylaş / devret, Üstlen (kabul et), Fırsatı değerlendir (yalnızca Fırsat türünde). | Sistem engeller (RSK-İK-19) |
| RSK-İK-43 | Açık ↔ Aksiyon alınıyor geçişi düzenlemeyle yapılır; karar alanları (değerlendirme, karar gerekçesi, istisna gerekçesi) bu geçişte gönderilemez. | Sistem engeller |
| RSK-İK-44 | Kabul ve kapanış için: en son değerlendirme seçilmiş olmalı; karar gerekçesi 1–5.000 karakter; risk sahibi ve risk ifadesi dolu; dolu olan sahip veya ifade boşaltılamaz. | Sistem engeller |
| RSK-İK-45 | Değerlendirmeden sonra tedarikçi, angajman, neden, olay, etki, olasılık, etki, sahip, şirket veya iştah değiştiyse kabul ve kapanış reddedilir; yeniden değerlendirme gerekir. | Sistem engeller |
| RSK-İK-46 | Kabulde strateji "Üstlen" ve gözden geçirme tarihi bugün veya sonrası olmalıdır. | Sistem engeller |
| RSK-İK-47 | Değerlendirmedeki artık puan, değerlendirmedeki iştahı aşıyorsa kabulü yalnızca değerlendirmeyi yapandan farklı bir Yönetici ayrı istisna gerekçesiyle verir. İştah içindeki kabulde istisna gerekçesi kabul edilmez. Geliştirme kimlik modunda "farklı kişi" denetimi uygulanmaz. | Sistem engeller |
| RSK-İK-47a | Değerlendirmedeki artık puan kategorinin onaylı beyanındaki toleransı aşıyorsa kabul `risk.above_tolerance_acceptance` politikasına bağlıdır: `block` (varsayılan) kabulü reddeder; `senior_approval` kabulü değerlendirmeyi yapandan farklı bir Yöneticiye ve üst yönetim onayının dayanağına (`tolerance_reference`) bağlar. Tolerans ve dayanak karar kaydına yazılır (K-066). | Sistem engeller; Politika parametresi |
| RSK-İK-48 | Durumu Tamamlandı veya İptal olmayan faaliyeti bulunan risk kapatılamaz. Kapanışta iştah koşulu yoktur. | Sistem engeller |
| RSK-İK-49 | Kabul edilmiş veya kapalı risk değiştirilemez; Kabul edildi → Kapalı ya da Aksiyon alınıyor doğrudan geçilemez; önce yeniden açılır. | Sistem engeller |
| RSK-İK-50 | Yeniden açma yalnızca "Açık" durumuna, başka alan değiştirmeden ve yalnızca karar gerekçesiyle yapılır; sonraki kabul veya kapanış yeni bir değerlendirme ister. | Sistem engeller |
| RSK-İK-51 | Karar kaydı değiştirilemez: önceki ve yeni durum, karar veren, rolü, zaman, gerekçe, istisna gerekçesi, değerlendirme, artık puan, iştah, gözden geçirme tarihi. | Sistem otomatik yapar; veritabanı tetikleyicisi engeller |
| RSK-İK-52 | Faaliyette başlık, risk, sorumlu ve hedef tarih zorunludur; öncelik varsayılanı Orta; kod RIF-. | Sistem engeller |
| RSK-İK-53 | Kabul edilmiş veya kapalı riske faaliyet eklenemez ve faaliyetin riski böyle bir riske ya da böyle bir riskten değiştirilemez. | Sistem engeller |
| RSK-İK-54 | Kapalı riskin faaliyeti yalnızca Tamamlandı veya İptal durumunda olabilir. | Sistem engeller |
| RSK-İK-55 | Faaliyet Tamamlandı veya İptal olunca kapanış zamanı yazılır, başka duruma dönünce silinir. | Sistem otomatik yapar |
| RSK-İK-55a | Kişi işlemlerinde: yeni faaliyet Açık veya Üzerinde çalışılıyor başlar; Etkinlik doğrulamasına veya Tamamlandı'ya çözüm açıklaması olmadan geçilmez; Tamamlandı yalnızca Etkinlik doğrulamasından, faaliyet sahibinden farklı ve risk sahibi, Tedarikçi Yöneticisi ya da Yönetici olan kişiyle ve doğrulama notuyla verilir. Doğrulayan ve doğrulama zamanı sunucuda yazılır. Sistem işlemleri (demo, göç) bu kurala tabi değildir (DÖF kuralı K-015 4b, K-066). | Sistem engeller |
| RSK-İK-55b | Faaliyet açılınca veya sahibi değişince yeni sahibe `risk_action.assigned` bildirimi gider (kişinin kendine atadığı iş ve sistem işlemi hariç). Hedef tarihi geçen Açık veya Üzerinde çalışılıyor faaliyetin sahibine `risk_action.overdue` bildirimi hedef tarih başına bir kez gider (günlük hatırlatma işi) (K-066). | Sistem otomatik yapar |
| RSK-İK-55c | Açık, Üzerinde çalışılıyor veya Etkinlik doğrulamasında faaliyeti olmayan "Aksiyon alınıyor" risk GRC Sağlık Kontrolü'nde "İşlemde olup açık işleme faaliyeti olmayan riskler" (düşük) maddesinde listelenir; risk ayrıntısı da uyarır (K-066). | Sistem uyarır |
| RSK-İK-56 | Birim Kullanıcısı faaliyeti yalnızca birim kapsamındaki risk için açar ve değiştirir; kararlar da aynı kapsamla sınırlıdır. | Sistem engeller |
| RSK-İK-57 | Riskin bağlı kontrolleri ve son test sonuçları "Kontroller" sekmesinde, bu riski kabul eden politika istisnaları "İstisnalar" sekmesinde gösterilir; eşleme kontrol ekranından yapılır. | Sistem uyarır / gösterir (bkz. Bölüm 05) |

### Kabuller
- `RSK-KB-14` Karar, riskten ayrı ve değiştirilemez bir kayıttır; kabul ve kapanış her zaman bir değerlendirmeye dayanır (K-005, K-009).
- `RSK-KB-15` İştah içindeki kabul ve her kapanış yazma yetkisi olan herhangi bir kullanıcı tarafından (Birim Kullanıcısı dahil, kapsamında) verilir; dört göz yalnızca iştah üstü kabulde vardır.
- `RSK-KB-16` "Aksiyon alınıyor" bilgi amaçlı durumdur; faaliyetlerden veya stratejiden türemez ve karar kaydı oluşturmaz. İlk faaliyette arayüz bu durumu önerir; açık faaliyeti olmayan "Aksiyon alınıyor" risk sağlık kontrolünde görünür (K-066).
- `RSK-KB-17` Kabulün gözden geçirme tarihi geçince risk kendiliğinden açılmaz; gecikme listelerde ve sağlık kontrolünde görünür.

### Varsayımlar
- `RSK-V-10` Kurulumda en az iki Yönetici vardır. Geçersizse: tek Yöneticinin kendisi değerlendirdiği iştah üstü riski kabul edilemez; başka bir kullanıcının yeniden değerlendirmesi gerekir.
- `RSK-V-11` Faaliyet sorumluları İşlerim'i veya günlük özeti izler. Faaliyet atanınca ve hedef tarih geçince ayrıca bildirim gider (K-066). Geçersizse: e-posta kanalı kapalı kurulumda faaliyet geç fark edilir.
- `RSK-V-12` Kapanış yalnızca risk gerçekten ortadan kalktığında kullanılır. Geçersizse: iştah üstü risk kabul yerine kapatılarak Yönetici onayı atlanır (RSK-AN-22).

### İstisnalar ve hata durumları
- "Karar alanları yalnızca kabul, kapanış veya yeniden açma işleminde kullanılabilir"; "Mevcut risk sahibi veya risk ifadesi boş bırakılamaz"; "Güncellenecek alan yok".
- 409: "Karar verilmiş riski değiştirmeden önce yeniden açın", "Önce artık risk değerlendirmesi kaydedilmeli", "Karar için güncel değerlendirmeyi seçin", "Yeniden açılan risk için yeni değerlendirme gerekli", "Risk değişti. Kabul veya kapanıştan önce yeniden değerlendirin", "Açık işleme faaliyeti olan risk kapatılamaz".
- "Önce yalnızca risk durumunu Açık olarak değiştirin", "Yeniden açma için yalnızca karar gerekçesi girin", "Karar gerekçesi gerekli (en fazla 5.000 karakter)", "Kabul stratejisini ve geçerli bir gözden geçirme tarihini seçin".
- 403: "Risk iştahı istisnasını değerlendirmeyi yapandan farklı bir yönetici onaylamalı"; ardından "Risk iştahının aşılması için ayrı istisna gerekçesi gerekli"; iştah içinde "İstisna yalnızca iştah üzerindeki riskin kabulünde kullanılabilir".
- Faaliyet: "Bağlantıyı değiştirmeden önce riski yeniden açın", "Faaliyeti açmadan önce riski yeniden açın" (409).
- Faaliyet doğrulaması (K-066): "Yeni faaliyet Açık veya Devam ediyor durumunda başlar; tamamlanması etkinlik doğrulamasından geçer", "Etkinlik doğrulamasına göndermek için yapılanları çözüm açıklamasına yazın", "Faaliyet önce etkinlik doğrulamasına gönderilir; etkinliği doğrulandıktan sonra tamamlanır" (409), "Faaliyet sahibi kendi faaliyetinin etkinliğini doğrulayamaz" (403), "Etkinliği risk sahibi, Tedarikçi Yöneticisi veya Yönetici doğrular" (403), "Doğrulama notu gerekli (etkinlik nasıl doğrulandı: yeniden test, gözlem, kanıt)".
- Tolerans (K-066): "Artık risk (…) kategorinin tolerans sınırını (…) aşıyor; tolerans üstü risk kabul edilemez. Riski işleyip yeniden değerlendirin" (409), "Tolerans üstü kabulü değerlendirmeyi yapandan farklı bir yönetici kaydeder" (403), "Tolerans üstü kabul için üst yönetim onayının dayanağını yazın (karar numarası ve tarihi)".

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Risk Kararları (`tdr_risk_decisions`) | Kabul, kapanış, yeniden açma kanıtı | Önceki durum, Yeni durum, Karar veren, Rolü, Karar zamanı, Gerekçe, İştah istisnası gerekçesi, Değerlendirme, artık, iştah, gözden geçirme tarihi, kabulde tolerans ve tolerans üstü kabulün üst onay dayanağı (K-066) | Değişmez; kodu yok; yalnızca risk güncelleme yoluyla yazılır |
| Risk İşleme Faaliyetleri (`tdr_risk_actions`) | İşleme planının adımları | Başlık, risk, açıklama, Sorumlu, Hedef tarih, Öncelik, durum, Çözüm, Doğrulama notu, Doğrulayan, Doğrulama zamanı (K-066), Kapanış zamanı | Değişebilir; RIF- |
| Risk Kaydı işleme alanları | Strateji ve plan | Yanıt stratejisi, Risk işleme planı, Hedef olasılık ve etki, Gözden geçirme tarihi | Kararla kilitlenir |

### Kontroller, izlenebilirlik ve raporlama
- Görev ayrılığı: iştah üstü (ve `senior_approval` ile tolerans üstü) kabulde değerlendiren ile onaylayan Yönetici farklı kişidir; faaliyetin etkinliğini faaliyet sahibinden farklı kişi doğrular (K-066); kural Rol ve yetki matrisinde "Görevler ayrılığı" altında listelenir.
- Denetim izi: kararlarda "UPDATE" ve "DECIDE" (karar kimliğiyle); faaliyetlerde "CREATE", "UPDATE".
- Risk ayrıntısı: "Değerlendirme ve kararlar" sekmesinde "Kararlar (değiştirilemez)"; iştah istisnası ayrı vurgulanır. Terminal riskte "Karar verilmiş risk değiştirilemez…" uyarısı ve yalnızca "Yeniden aç" düğmesi.
- İşlerim "Risk işleme faaliyetlerim" ve "Doğrulamamı bekleyen risk faaliyetleri" (K-066), günlük özet "Risk faaliyetleri", GRC Takvimi "Risk faaliyeti" (hedef tarihe göre), Risk Panosu "Geciken faaliyet".
- GRC Sağlık Kontrolü (uyum modülü açıkken): "Kontrolü veya işleme faaliyeti olmayan yüksek/kritik riskler" (kritik), "İştah üstünde kalan ve kabul edilmemiş riskler" (kritik).

### Diğer süreçlerle bağ ve entegrasyon
- Bölüm 05: risk–kontrol ve kontrol hedefi–risk eşlemesi; politika istisnası (risk bağı, istisna kapanınca risk sahibine bildirim).
- Bölüm 06: bulgu "İlgili risk" alanıyla riske bağlanabilir. Bölüm 07: BİA ekranında riskin seviyesi ve durumu gösterilir.

### Açık noktalar ve öneriler
- `RSK-AN-21` **[Risk]** Kod okumasına göre `risk.levels` değiştirildikten sonra kayıtlı seviyesi yeni sınırlarla hesaplanandan farklı olan kabul edilmiş veya kapalı risk yeniden açılamaz: sunucu seviyeyi yeniden hesaplayıp alan değişikliği sayar ve "Önce yalnızca risk durumunu Açık olarak değiştirin" iletisiyle reddeder. Bu durum testle doğrulanmalı. Öneri: yeniden açma karşılaştırmasından sunucunun hesapladığı alanları çıkarmak. **Giderildi (2026-12-07):** Durum kararında (terminal kayıt düzenleme ve yeniden açma denetimi) sunucunun hesapladığı alanlar (seviye, puanlar, güncellenme zamanı vb.) karşılaştırmaya girmez (K-053). Seviye sınırları değiştikten sonra kabul edilmiş ve kapalı riskin yeniden açılabildiği testle doğrulandı.
- `RSK-AN-22` **[Risk]** İştah üstü risk "Kapat" kararıyla, Yönetici onayı ve istisna gerekçesi olmadan sonlandırılabilir. Öneri: iştah üstü riskin kapanışını da farklı Yönetici onayına bağlamak veya kapanış gerekçesi türü (risk ortadan kalktı, faaliyet devredildi) istemek. **Giderildi (2026-12-07):** İştah üstündeki riskin kapanışı, değerlendirmeyi yapandan farklı bir Yöneticinin kararını ister. Ayrıca listeden **kapanış nedeni** seçilir: ortadan kalktı, faaliyet sona erdi, devredildi, birleştirildi. Neden karar kaydına (`risk_decisions.closure_reason`) yazılır (K-047).
- `RSK-AN-23` **[Risk]** Riskin "Risk iştahı eşiği" alanı yazma yetkisi olan herkesçe (Birim Kullanıcısı dahil) değiştirilebilir; iştah yükseltilip yeniden değerlendirilen risk iştah içi sayılır ve Yönetici onayı gerekmez. Öneri: alanı yalnızca Yöneticinin değiştirebileceği ya da kategori beyanından okunan alana çevirmek. **Giderildi (2026-12-07):** İştah eşiği oluşturulurken kategorinin iştah beyanından, beyan yoksa `risk.default_appetite` politikasından türetilir. Eşiği yalnızca Yönetici değiştirebilir; diğer rollerin farklı değer göndermesi reddedilir ve alan formda gösterilmez (K-047).
- `RSK-AN-24` **[Eksik]** "Etkinlik doğrulaması" durumunun doğrulayanı, görev ayrılığı ve çözüm zorunluluğu yoktur (DÖF'te vardır, K-015 4b). Öneri: DÖF kuralını risk faaliyetine uygulamak; Tamamlandı için çözüm zorunlu. **Giderildi (2026-12-09):** Risk işleme faaliyeti DÖF kuralına bağlandı: Etkinlik doğrulamasına çözüm açıklamasıyla gidilir, Tamamlandı yalnızca doğrulamadan, faaliyet sahibinden farklı risk sahibi, Tedarikçi Yöneticisi veya Yönetici tarafından doğrulama notuyla verilir. Doğrulayan ve doğrulama zamanı sunucuda yazılır; arayüzde Başla, Doğrulamaya gönder, Etkinliği doğrula ve Geri gönder düğmeleri vardır. (K-066 md. 9).
- `RSK-AN-25` **[Eksik]** Faaliyet atanınca veya hedef tarih geçince anlık bildirim yoktur; yalnızca İşlerim ve günlük özet vardır. Öneri: `risk_action.assigned` ve `risk_action.overdue` bildirim olayları. **Giderildi (2026-12-09):** Faaliyet açılınca veya sahibi değişince `risk_action.assigned`, hedef tarih geçince hedef tarih başına bir kez `risk_action.overdue` bildirimi gider (günlük hatırlatma işi). (K-066 md. 9).
- `RSK-AN-26` **[Karar bekliyor]** Kabulün gözden geçirme tarihi geçince risk kabul edilmiş kalır. Öneri: süresi dolan kabulü kendiliğinden "Açık"a döndürmek veya kabulü süreli karar olarak yenilemek; karar olarak yazılmalı. **Giderildi (2026-12-09):** Davranış `risk.acceptance_expiry` politikasındadır: `flag` (varsayılan) tarihi geçen kabulü "yeniden değerlendirilmeli" işaretler ve sahibine bildirir, işaretli kabul "Gözden geçirildi" ile uzatılamaz; `reopen` riski sistem kararıyla Açık'a döndürür; `remind` yalnızca hatırlatır. Sağlık kontrolünde `risks_acceptance_expired` (yüksek) maddesi vardır. Seçim kurumundur (K-074 md. 3).
- `RSK-AN-27` **[Eksik]** "Aksiyon alınıyor" durumu faaliyet veya stratejiyle ilişkilendirilmemiştir; açık faaliyeti olmayan risk bu durumda kalabilir. Öneri: ilk faaliyet açılınca durumu önermek, faaliyetsiz "Aksiyon alınıyor" riski sağlık kontrolüne eklemek. **Giderildi (2026-12-09):** Açık riske ilk faaliyet eklenince arayüz riski "Aksiyon alınıyor" yapmayı önerir. Açık faaliyeti olmayan "Aksiyon alınıyor" risk risk ayrıntısında uyarılır ve sağlık kontrolünde `risks_treatment_no_action` (düşük) maddesinde listelenir. (K-066 md. 9).

## 4.5 İzleme ve gözden geçirme

**Amaç.** Risklerin zaman içindeki değişimini anahtar risk göstergeleri ve gözden geçirme tarihiyle izlemek, eşik aşımlarını ve geciken gözden geçirmeleri görünür kılmak.

**Kapsam.** Dahil: Anahtar Risk Göstergeleri (KRİ) tanımı, KRİ ölçümü (elle ve MCP), eşik ve durum hesabı, gözden geçirme tarihinin listelendiği ekranlar. Hariç: RCSA (4.6), raporlama ekranlarının genel işleyişi (4.9, Bölüm 01).

**Dayanak.** ISO 31000:2018 md. 6.6 İzleme ve gözden geçirme. K-008, K-018.

**Tetikleyiciler.** KRİ ölçüm sıklığı (Haftalık, Aylık, Üç aylık; sonraki ölçümün son günü sıklıktan ve `kri.grace_days`'ten hesaplanır, geciken ölçüm İşlerim'de, sağlık kontrolünde ve takvimde görünür, K-066); MCP uygulamasının ölçüm gönderimi; gözden geçirme tarihinin yaklaşması veya geçmesi; günlük özet.

**Girdiler / çıktılar.** Girdi: KRİ tanımı (risk, eşikler, yön), ölçüm dönemi ve değeri. Çıktı: değişmez ölçüm (Yeşil, Sarı, Kırmızı), KRİ'nin son değeri ve durumu; gözden geçirme listeleri.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Tedarikçi Yöneticisi | KRİ tanımlar, ölçüm girer | Yazma |
| Birim Kullanıcısı | Kendi biriminin riskine KRİ ve ölçüm girer | Yazma; kapsam KRİ'nin riskinden |
| Denetçi, Görüntüleyici | Göstergeleri ve ölçümleri okur | Okuma |
| MCP anahtarı | Göstergeleri okur, ölçüm yazar | KRİ: okuma; ölçüm: okuma ve ekleme |
| KRİ sahibi (kayıt görevi) | Göstergenin "Sahip" alanı | Serbest metin; yetki vermez |
| Risk sahibi (kayıt görevi) | Gözden geçirmeyi yapar | İşlerim ve günlük özette görür |

### Süreç akışı
```mermaid
flowchart TD
  A["Risk sahibi: risk ayrıntısında + Gösterge ile KRİ tanımlar"] --> B{"Sistem: eşikler yöne göre tutarlı mı?"}
  B -->|Hayır| A
  B -->|Evet| C["Kullanıcı veya MCP: dönem ve değerle ölçüm girer"]
  C --> D{"Sistem: bu KRİ için dönem daha önce girilmiş mi?"}
  D -->|Evet| E["Sistem: kaydı reddeder"]
  D -->|Hayır| F["Sistem: durumu Yeşil, Sarı veya Kırmızı hesaplar, kaydeden ve kaynağı yazar"]
  F --> G{"Sistem: ölçüm en yeni dönem mi?"}
  G -->|Evet| H["Sistem: KRİ son değer, durum ve dönemi günceller"]
  G -->|Hayır| I["Sistem: yalnızca geçmişe ekler"]
  H --> J["Risk sahibi: Kırmızı ise riski yeniden değerlendirir"]
  K["Sistem: gözden geçirme tarihi yaklaşan ve geçen riskleri listeler ve sahibine bildirir"] --> L["Risk sahibi: gözden geçirir, gerekirse 4.3 ve 4.4"]
  L --> M["Risk sahibi: değişiklik yoksa Gözden geçirildi kaydı ve sonraki tarih"]
```
| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Risk sahibi | KRİ: ad, birim, yön, sarı ve kırmızı eşik, sıklık, sahip, açıklama | Kod KRI-; eşik tutarlılığı |
| 2 | Kullanıcı | KRİ ayrıntısında "+ Ölçüm": dönem, değer, not | Arayüz dönem olarak ayın ilk gününü, bu ay ölçüldüyse sonraki ayı önerir |
| 3 | MCP uygulaması | `POST /api/tdr/kri_values` ile ölçüm gönderir | Kaynak "MCP" olur; tekrar koruma anahtarı desteklenir |
| 4 | Sistem | Durum, kaydeden ve zaman yazar; KRİ özetini günceller | Ölçüm değişmez |
| 5 | Risk sahibi | Kırmızı göstergede riski yeniden değerlendirir | Prosedürel |
| 6 | Sistem | Gözden geçirme tarihine göre listeler ve bildirir | İşlerim, günlük özet, GRC Takvimi, Değerlendirme takvimi, sağlık kontrolü; `risk.review_due` bildirimi (K-066) |
| 7 | Risk sahibi | Değişiklik yoksa risk ayrıntısında **Gözden geçirildi**: not ve sonraki gözden geçirme tarihi | Değiştirilemez gözden geçirme kaydı; sonraki tarih seviyenin `risk.review_months` aralığını aşamaz (K-066) |

### Durumlar ve geçişler
KRİ son durumu her yeni (en yeni dönemli) ölçümle yeniden hesaplanır; herhangi bir renkten herhangi bir renge geçilebilir (diyagram örnek geçişleri gösterir), elle geçiş yoktur.

```mermaid
stateDiagram-v2
  state "Ölçüm yok" as nodata
  state "Yeşil" as green
  state "Sarı" as amber
  state "Kırmızı" as red
  [*] --> nodata
  nodata --> green : Ölçüm
  nodata --> amber : Ölçüm
  nodata --> red : Ölçüm
  green --> amber : Yeni ölçüm sarı eşikte
  amber --> red : Yeni ölçüm kırmızı eşikte
  red --> green : Yeni ölçüm eşik altında
```
| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Ölçüm yok | Henüz ölçüm girilmedi | — | Son durum boş |
| Yeşil | Değer sarı eşiğin iyi tarafında | Sistem | RSK-İK-61 |
| Sarı | Değer sarı eşiğe ulaştı | Sistem | Eşitlik dahil |
| Kırmızı | Değer kırmızı eşiğe ulaştı | Sistem | Eşitlik dahil |

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| RSK-İK-58 | KRİ'de risk, ad, sarı ve kırmızı eşik zorunludur; yön varsayılanı "Yüksek değer kötü", sıklık varsayılanı "Aylık"; kod KRI-. | Sistem engeller |
| RSK-İK-59 | "Yüksek değer kötü" yönünde kırmızı eşik sarıdan düşük, "Düşük değer kötü" yönünde sarıdan yüksek olamaz. | Sistem engeller |
| RSK-İK-60 | Ölçümde dönem ve değer zorunludur; aynı KRİ için aynı dönem ikinci kez girilemez; pasif göstergeye ölçüm girilemez (K-066). | Sistem engeller |
| RSK-İK-61 | Durum sunucuda hesaplanır: yüksek değer kötü ise değer ≥ kırmızı eşik Kırmızı, ≥ sarı eşik Sarı, aksi Yeşil; düşük değer kötü ise ≤ ile. Durum, kaydeden ve kayıt zamanı API'den yazılamaz. | Sistem otomatik yapar |
| RSK-İK-62 | MCP anahtarıyla yazılan ölçümün kaynağı "MCP" olur; kullanıcı "MCP" kaynağını seçemez. | Sistem otomatik yapar / engeller |
| RSK-İK-63 | Ölçüm değiştirilemez ve silinemez. | Sistem engeller (veritabanı tetikleyicisi) |
| RSK-İK-63a | Hatalı ölçüm gerekçeli düzeltme kaydıyla (`tdr_kri_value_corrections`, değiştirilemez) düzeltilir: gerekçe en az 10 karakter, geçerli değerle aynı değer reddedilir, MCP anahtarı düzeltemez, Birim Kullanıcısı yalnızca kendi biriminin göstergesini düzeltir. Geçerli değer en son düzeltmedir; son dönem düzeltilince göstergenin son değeri ve durumu yenilenir, kırmızıya dönerse risk işaretlenir ve `kri.red` bildirimi gider (K-074). | Sistem engeller / otomatik yapar |
| RSK-İK-64 | KRİ'nin Son değer, Son durum, Son ölçüm dönemi alanları yalnızca dönemi mevcut en yeni dönemden küçük olmayan ölçümle güncellenir. | Sistem otomatik yapar |
| RSK-İK-64a | KRİ'nin son durumu Kırmızıya geçtiğinde (önceki son durum Kırmızı değilken): değerlendirilmiş ve kapanmamış risk "yeniden değerlendirilmeli" işaretlenir (yeni değerlendirme işareti kaldırır); risk sahibine ve KRİ sahibine "KRİ kırmızı eşiği aştı" bildirimi (`kri.red`, KRİ ve dönem başına bir kez) gider; denetim izine `KRI_RED` yazılır. Kırmızı sürdükçe yeni bildirim gitmez; geçmiş döneme girilen ölçüm tetiklemez (K-060). | Sistem otomatik yapar |
| RSK-İK-64b | KRİ'nin sarı veya kırmızı eşiği ya da yönü değişince son ölçümün durumu yeni eşiklerle yeniden yazılır; ölçüm kaydı değişmez, denetim izine `KRI_RESTATUS` (eski, yeni durum, değer) yazılır. Durum Kırmızıya dönerse RSK-İK-64a uygulanır (K-066). | Sistem otomatik yapar |
| RSK-İK-64c | Sonraki ölçümün son günü: son ölçüm döneminin başlangıcından iki dönem sonrası (hiç ölçüm yoksa göstergenin açıldığı günden bir dönem sonrası) artı `kri.grace_days` gün. Bu gün geçen etkin gösterge (kapanmamış riskte) KRİ sahibinin, sahibi yoksa risk sahibinin İşlerim'inde "Ölçümü geciken göstergeler", GRC Sağlık Kontrolü'nde "Ölçümü geciken anahtar risk göstergeleri" (orta) maddesindedir; GRC Takvimi "KRİ ölçüm son günü" olayını gösterir (K-066). | Politika parametresi (`kri.grace_days`, 10) |
| RSK-İK-65 | KRİ ve ölçüm yazımında Birim Kullanıcısının kapsamı KRİ'nin riskinden gelir. | Sistem engeller |
| RSK-İK-66 | Gözden geçirme tarihi değerlendirmenin ön koşuludur, kabulde bugün veya sonrası olmalı ve kişi işleminde seviyenin `risk.review_months` aralığını aşmamalıdır; yeni riskte verilmezse içsel seviyenin `risk.review_months` aralığı kadar sonrası atanır (varsayılan kritik 3, yüksek 6, orta ve düşük 12 ay; K-066); CMDB riskinde 30 gün sonrası, istisna riskinde istisna bitişi olarak atanır. | Sistem engeller / otomatik yapar |
| RSK-İK-67 | Sahibine İşlerim'de "Gözden geçirmem gereken riskler": Açık, Aksiyon alınıyor, Kabul edildi durumunda ve gözden geçirme tarihi `schedule.warning_days` gün içinde veya geçmiş, hiç değerlendirilmemiş ya da "yeniden değerlendirilmeli" işaretli riskler (işaretin nedeniyle, K-066). Aynı liste günlük özette "Gözden geçirilecek riskler". | Politika parametresi (`schedule.warning_days`, 30) |
| RSK-İK-68 | Değerlendirme takvimi ekranında "Risk gözden geçirmeleri": tarihi `schedule.warning_days` gün içinde olan veya geçen riskler, gecikme ve kalan gün ile. | Politika parametresi (`schedule.warning_days`, 30) |
| RSK-İK-69 | GRC Takvimi'nde "Risk gözden geçirme" olayı; GRC Sağlık Kontrolü'nde "Gözden geçirme tarihi geçmiş riskler" (orta önem). | Sistem uyarır |
| RSK-İK-69a | **Gözden geçirildi** (değişiklik yok): değerlendirilmiş, "yeniden değerlendirilmeli" işareti olmayan ve kapanmamış riskte (kabul edilmiş dahil; kabul kararı değişmez) en az 10 karakter not ve bugünden sonraki bir tarihle değiştirilemez gözden geçirme kaydı yazılır. Sonraki tarih verilmezse seviyenin aralığı kullanılır; aralığı aşan tarih reddedilir. Riskin gözden geçirme tarihi yeni tarih olur; denetim izine `REVIEW` yazılır (K-066). | Sistem engeller / otomatik yapar; Politika parametresi (`risk.review_months`) |
| RSK-İK-69b | Gözden geçirme tarihi `risk.review_notice_days` gün içine giren ve geçen Açık, Aksiyon alınıyor veya Kabul edildi risk için sahibine `risk.review_due` bildirimi tarih ve aşama (yaklaşıyor, geçti) başına bir kez gider (günlük hatırlatma işi) (K-066). | Politika parametresi (`risk.review_notice_days`, 14) |
| RSK-İK-69c | Kabul edilmiş riskin gözden geçirme tarihi geçince günlük iş `risk.acceptance_expiry` politikasını uygular: `flag` (varsayılan) riski "yeniden değerlendirilmeli" işaretler ve sahibine bildirir (işaretli kabul "Gözden geçirildi" ile uzatılamaz), `reopen` riski sistem kararıyla Açık'a döndürür, `remind` yalnızca hatırlatır. Sağlık kontrolü `risks_acceptance_expired` (yüksek) (K-074). | Politika parametresi (`risk.acceptance_expiry`, flag) |

### Kabuller
- `RSK-KB-18` KRİ uyarıcıdır: Kırmızı durum riskin puanını veya durumunu değiştirmez; değerlendirilmiş riski "yeniden değerlendirilmeli" işaretler ve bildirim üretir (RSK-İK-64a). Eşik değişikliği son durumu yeniden hesaplar (RSK-İK-64b, K-066).
- `RSK-KB-19` Ölçümler değiştirilemez; hatalı ölçüm, aynı dönem tekil olduğu için o dönem için düzeltilemez (yalnızca sonraki dönem girilebilir).
- `RSK-KB-20` MCP uygulaması ölçümü kurum sisteminden sorgular ve yazar; platform kaynak sisteme bağlanmaz (K-008).

### Varsayımlar
- `RSK-V-13` MCP uygulamasının ölçüm sorgusu onaylı ve doğrudur. Geçersizse: sistem durumu hatalı değerden hesaplar ve kayıt düzeltilemez.
- `RSK-V-14` Risk sahipleri İşlerim'i veya günlük özeti düzenli izler. Gözden geçirme, geciken ölçüm ve kırmızı KRİ için ayrıca bildirim gider (K-066). Geçersizse: e-posta kanalı kapalıysa uyarılar yalnızca ekranlarda kalır.
- `RSK-V-15` Ölçüm dönemi KRİ sıklığına uygun girilir (ör. aylıkta ayın ilk günü). Geçersizse: aynı aya iki farklı tarihle iki ölçüm girilebilir ve eğilim yanıltıcı olur.

### İstisnalar ve hata durumları
- "Kırmızı eşik sarı eşikten düşük olamaz (yüksek değer kötü)", "Kırmızı eşik sarı eşikten yüksek olamaz (düşük değer kötü)".
- Aynı dönemin ikinci ölçümü: "Kayıt çakışması veya geçersiz ilişki" (409).
- "MCP kaynaklı ölçümü yalnızca MCP anahtarı yazar"; MCP anahtarı KRİ tanımını değiştiremez: "MCP anahtarı bu işleme yetkili değil".
- "Pasif göstergeye ölçüm girilmez; önce göstergeyi etkinleştirin" (409, K-066).
- Gözden geçirme (K-066): "Kapatılmış risk gözden geçirilmez" (409), "Değerlendirilmemiş risk için önce değerlendirme kaydedin" (409), "Risk yeniden değerlendirilmeli işaretli; 'değişiklik yok' yerine yeni değerlendirme kaydedin" (409), "Gözden geçirme notu en az 10 karakter olmalı", "Sonraki gözden geçirme tarihi bugünden sonra olmalı", "Bu seviyedeki risk en geç … tarihinde yeniden gözden geçirilir (risk.review_months: … ay)".

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Anahtar Risk Göstergeleri (`tdr_kris`) | Riskin erken uyarı göstergesi | risk, ad, birim, Yön, Sarı eşik, Kırmızı eşik, Ölçüm sıklığı, sahip, açıklama, Son değer, Son durum, Son ölçüm dönemi, etkin | Değişebilir (son değer alanları yalnızca sunucu); KRI- |
| KRİ Ölçümleri (`tdr_kri_values`) | Dönemsel değer | KRİ, Ölçüm dönemi, Değer, durum, not, kaynak, Kaydeden, Kayıt zamanı | Değişmez; kodu yok |
| Risk Kaydı | Gözden geçirme | Gözden geçirme tarihi, yeniden değerlendirme işareti ve nedeni (K-066) | Kararla kilitlenir; "Gözden geçirildi" kabul edilmiş riskte de tarihi yeniler |
| Risk Gözden Geçirmeleri (`tdr_risk_reviews`) | "Gözden geçirildi, değişiklik yok" kanıtı (K-066) | risk, zaman, gözden geçiren, not, o anki durum, seviye ve artık puan, önceki ve sonraki gözden geçirme tarihi | Değişmez; kodu yok |

### Kontroller, izlenebilirlik ve raporlama
- Ölçüm ve KRİ yazımları denetim izine düşer; ölçümde kaydeden ve kaynak ayrıca kayıttadır.
- KRİ ayrıntısı: son değer, eşikler, yön, sonraki ölçümün son günü ve gecikme etiketi (K-066), eğilim grafiği (eşik çizgileriyle) ve ölçüm tablosu; pasif göstergede "+ Ölçüm" düğmesi görünmez.
- Risk ayrıntısı "Değerlendirme ve kararlar" sekmesinde gözden geçirme kayıtları (K-066).
- Risk ayrıntısı "KRİ" sekmesi; Risk Panosu "Anahtar risk göstergeleri" (Yeşil, Sarı, Kırmızı sayısı); Genel Bakış "Kırmızı KRİ" kartı.
- Gözden geçirme: RSK-İK-67 – İK-69; GRC iç otomatik kontrolü "risk gözden geçirme" kuralı (bkz. Bölüm 05).

### Diğer süreçlerle bağ ve entegrasyon
- MCP: Akış 6 (`docs/MCP_SOZLESMESI.md`): `GET /api/tdr/kris?active=1`, `POST /api/tdr/kri_values`.
- Bölüm 01: İşlerim, GRC Takvimi, günlük özet, sağlık kontrolü.

### Açık noktalar ve öneriler
- `RSK-AN-28` **[Çelişki]** Kılavuz "Kırmızı gösterge riskin yeniden değerlendirilmesi gerektiğini bildirir" der; kodda bildirim, İşlerim kalemi veya risk işareti yoktur, yalnızca durum gösterilir. Öneri: kırmızıya geçişte risk sahibine ve KRİ sahibine bildirim, riske "yeniden değerlendirilmeli" işareti. **Giderildi (2026-12-08):** KRİ'nin son ölçümü Kırmızıya geçince değerlendirilmiş açık risk "Yeniden değerlendirilmeli" işaretlenir, risk sahibine ve KRİ sahibine `kri.red` bildirimi (KRİ ve dönem başına bir kez) gider ve iz `KRI_RED` yazılır; risk ekranı uyarı gösterir. İşlerim'deki "Gözden geçirmem gereken riskler" işaretli riski zaten içerir (RSK-İK-64a, K-060 md. 12). Test: `tests/test_bolum01_05_celiski.py` (KirmiziKri).
- `RSK-AN-29` **[Eksik]** Ölçüm sıklığına göre geciken ölçüm hesaplanmaz; pasif KRİ'ye ölçüm girilmesi engellenmez. Öneri: sıklıktan beklenen dönemi hesaplayıp İşlerim ve sağlık kontrolüne eklemek; pasif KRİ'de ölçümü reddetmek. **Giderildi (2026-12-09):** Sonraki ölçümün son günü sıklıktan ve `kri.grace_days` (varsayılan 10) politikasından hesaplanır; geciken etkin gösterge İşlerim'de, sağlık kontrolünde (`kris_overdue`) ve GRC Takvimi'nde ("KRİ ölçüm son günü") görünür (API: `GET /kris/{id}/schedule`). Pasif göstergeye ölçüm girilmesi 409 ile reddedilir. (K-066 md. 10).
- `RSK-AN-30` **[Eksik]** Eşik veya yön değişince son durum yeniden hesaplanmaz. Öneri: KRİ güncellemesinde son ölçümün durumunu yeni eşiklerle yeniden yazmak (ölçüm kaydı değişmeden). **Giderildi (2026-12-09):** Sarı veya kırmızı eşik ya da yön değişince son ölçümün durumu yeni eşiklerle yeniden yazılır, ölçüm kaydı değişmez ve denetim izine `KRI_RESTATUS` düşer. Durum kırmızıya dönerse yeniden değerlendirme işareti ve bildirim uygulanır. (K-066 md. 10).
- `RSK-AN-31` **[Karar bekliyor]** Hatalı ölçümü düzeltmenin yolu yoktur (değişmez ve dönem tekil). Öneri: önceki ölçümü geçersiz kılan, gerekçeli "düzeltme" ölçümü tasarımı. **Giderildi (2026-12-09):** Ölçüm değişmez kalır; KRİ ayrıntısındaki **Düzelt** gerekçeli ve değiştirilemez düzeltme kaydı yazar (`tdr_kri_value_corrections`). Geçerli değer en son düzeltmedir; son dönem düzeltilirse göstergenin son değeri ve durumu yenilenir, kırmızıya dönerse risk işaretlenir; iz `KRI_CORRECT` (K-074 md. 4).
- `RSK-AN-32` **[Eksik]** Gözden geçirme sıklığı seviyeye bağlı politika değildir; gözden geçirme tarihi kullanıcının girdiği tarihtir ve gözden geçirmenin yapıldığını gösteren kayıt yoktur (yalnızca yeni değerlendirme). Öneri: seviyeye göre `risk.review_months` parametresi ve "gözden geçirildi, değişiklik yok" kaydı. **Giderildi (2026-12-09):** Gözden geçirme aralığı seviyeye bağlı `risk.review_months` politikasıdır (kritik 3, yüksek 6, orta ve düşük 12 ay); yeni riskin varsayılan tarihi ve kabuldeki en geç tarih buradan gelir. Risk ayrıntısındaki **Gözden geçirildi** değiştirilemez `tdr_risk_reviews` kaydı yazar ve tarihi yeniler (API: `POST /supplier_risks/{id}/review`). (K-066 md. 11).
- `RSK-AN-33` **[Eksik]** Gözden geçirme tarihi için olay bildirimi yoktur; yalnızca günlük özet vardır. Öneri: yaklaşan ve geçen gözden geçirme için bildirim olayı. **Giderildi (2026-12-09):** Gözden geçirme tarihi `risk.review_notice_days` (varsayılan 14) gün içine giren ve geçen risk için sahibine `risk.review_due` bildirimi tarih ve aşama başına bir kez gider (günlük hatırlatma işi). (K-066 md. 11).

## 4.6 Risk ve kontrol öz değerlendirmesi

**Amaç.** Süreç ve risk sahiplerinin risklerini ve manuel kontrollerin işleyişini dönemsel olarak kendilerinin değerlendirmesini sağlamak; sonucu resmî puanla karşılaştırmak ve etkin olmayan kontrolü bulguya dönüştürmek.

**Kapsam.** Dahil: Öz Değerlendirme (RCSA) kampanyası, kalemlerin atanması, yanıt, sapma hesabı, bulgu açma, kapanış. Hariç: bulgu ve DÖF yaşam döngüsü (bkz. Bölüm 05/06), kontrol görevleri (bkz. Bölüm 05).

**Dayanak.** ISO 31000:2018 md. 6.6 İzleme ve gözden geçirme; md. 6.2 İletişim ve danışma. K-027 (3).

**Tetikleyiciler.** Tedarikçi Yöneticisi veya Yöneticinin kampanya açıp "Başlat" demesi; kalemin İşlerim'e ve günlük özete düşmesi; kampanya son tarihi (GRC Takvimi'nde görünür; `rcsa.reminder_days` gün kala ve son tarih geçince yanıtlamayanlara hatırlatma gider, K-066).

**Girdiler / çıktılar.** Girdi: kampanya başlığı, dönem metni, kapsam (süreç, birim, şirket), son tarih, açıklama / yönerge. Çıktı: risk ve kontrol kalemleri, öz puanlar ve etkinlik yanıtları, sapma ve etkin olmayan kontrol sayıları, isteğe bağlı bulgular.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Kampanyayı yönetir; herhangi bir kalemi yanıtlayabilir; bulgu açar | Kampanya yazma; yanıt; bulgu (Yönetici ve Denetçi) |
| Tedarikçi Yöneticisi | Kampanya açar, düzenler, başlatır, kapatır | Kampanya yazma (yönetim seviyesi) |
| Denetçi | Kalemleri okur; etkin olmayan kontrol için bulgu açar | Okuma; bulgu yazma |
| Birim Kullanıcısı, Görüntüleyici | Kampanyaları okur; kendisine atanmış kalemi yanıtlar | Okuma; yanıt, rol denetimi olmadan atanmış olmaya bağlı |
| MCP anahtarı | — | Erişim yok |
| Yanıtlayan (kayıt görevi) | Kalemin atandığı kişi: risk sahibi veya kontrol sahibi, yoksa kampanyayı açan | Kullanıcı adı veya görünen ad eşleşirse yanıt verir |

### Süreç akışı
```mermaid
flowchart TD
  A["Tedarikçi Yöneticisi: + Yeni ile kampanya açar, kapsam ve son tarih girer"] --> B["Sistem: kampanyayı Taslak olarak kaydeder"]
  B --> C["Tedarikçi Yöneticisi: Başlat"]
  C --> D{"Sistem: kapsamda açık risk veya manuel kontrol var mı?"}
  D -->|Hayır| E["Sistem: başlatmayı reddeder"]
  D -->|Evet| F["Sistem: kalemleri sahiplerine atar, kampanyayı Açık yapar, bildirim kuyruğa alır"]
  F --> G["Yanıtlayan: İşlerim veya kampanyadan Yanıtla"]
  G --> H{"Kalem türü?"}
  H -->|Risk| I["Yanıtlayan: olasılık ve etki 1-5 girer"]
  H -->|Kontrol| J["Yanıtlayan: etkinlik seçer, etkin değilse açıklama yazar"]
  I --> K["Sistem: öz puanı riskin güncel puanıyla karşılaştırır, rcsa.divergence_threshold ve üzeri sapmada riski yeniden değerlendirilmeli işaretler"]
  K --> K2["Risk yazma yetkilisi: gerekirse Riske aktar"]
  J --> L{"Denetçi veya Yönetici: bulgu açılsın mı?"}
  L -->|Evet| M["Sistem: Öz değerlendirme kaynaklı bulgu açar"]
  K --> N["Tedarikçi Yöneticisi: Kapat"]
  L -->|Hayır| N
  M --> N
  N --> O["Sistem: kampanyayı Kapandı yapar"]
```
| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Tedarikçi Yöneticisi | Başlık, dönem, süreç, birim, şirket, son tarih, açıklama / yönerge | Kod ROD-; durum her zaman Taslak; açan kişi yazılır |
| 2 | Tedarikçi Yöneticisi | Taslakta "Düzenle", sonra "Başlat" | Yalnızca Taslak başlatılır; yalnızca kullanıcı oturumuyla |
| 3 | Sistem | Kapsamdaki riskleri ve kontrolleri kalem yapar | RSK-İK-72, İK-73 |
| 4 | Sistem | Sahiplere "Öz değerlendirme atandı" bildirimini kuyruğa alır; denetim izine "LAUNCH" | Bağlantı İşlerim'e gider |
| 5 | Yanıtlayan | "Öz değerlendirme yanıtlarım" ya da kampanya ayrıntısından yanıtlar | Kampanya Açık olmalı; atanmış kişi veya Yönetici |
| 6 | Sistem | Sapma ve sayıları hesaplar | Kalem, Yanıtlanan, Resmî değerlendirmeden sapan risk (eşikle), Etkin olmayan kontrol; sapan yanıtta risk "yeniden değerlendirilmeli" işaretlenir ve sahibine bildirim gider (K-066) |
| 6a | Risk yazma yetkilisi | Sapan yanıtlanmış risk kaleminde **Riske aktar** | Riskin olasılık ve etkisi öz değerlendirmeyle güncellenir; kalem başına bir kez; kabul edilmiş veya kapalı riske aktarılmaz (K-066) |
| 7 | Denetçi veya Yönetici | Etkin olmayan kontrol kaleminde "Bulgu aç" | Uyum modülü açık olmalı |
| 8 | Tedarikçi Yöneticisi | "Kapat" | Yalnızca Açık kampanya; yanıtsız kalem engel değil; yanıtsız kalem sayısı kayda, listesi denetim izine yazılır (K-066) |

### Durumlar ve geçişler
```mermaid
stateDiagram-v2
  state "Taslak" as draft
  state "Açık" as open
  state "Kapandı" as closed
  [*] --> draft
  draft --> open : Başlat
  open --> closed : Kapat
```
| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Taslak | Kapsam hazırlanıyor, kalem yok | Sistem (açılışta) | Tüm alanlar değişebilir |
| Açık | Kalemler atandı, yanıt alınıyor | Tedarikçi Yöneticisi, Yönetici ("Başlat") | Kapsamda en az bir kalem; yalnızca son tarih ve açıklama değişir |
| Kapandı | Yanıt alınmaz | Tedarikçi Yöneticisi, Yönetici ("Kapat") | Yalnızca son tarih ve açıklama değişir |

Kalem durumları: "Bekliyor" (atandı) → "Yanıtlandı" (yanıt gönderildi). Kampanya Açık olduğu sürece yanıtlanmış kalem **Yanıtı değiştir** ile yeniden yanıtlanır; revizyon numarası artar ve önceki yanıt denetim izinde kalır. Kalemden bulgu açıldıysa veya sonuç riske aktarıldıysa yanıt kilitlenir (K-066).

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| RSK-İK-70 | Kampanyada başlık ve son tarih zorunludur; yeni kampanya her zaman Taslak açılır; durum, başlama ve kapanış zamanı ile açan kişi API'den yazılamaz. Kod ROD-. | Sistem otomatik yapar / engeller |
| RSK-İK-71 | Başlamış (Açık veya Kapandı) kampanyada yalnızca son tarih ve açıklama değişir. | Sistem engeller |
| RSK-İK-72 | Risk kalemleri: durumu Açık veya Aksiyon alınıyor olan ve kampanyada dolu olan süreç, birim ve şirket alanlarının tümüyle eşleşen riskler; yanıtlayan risk sahibi. Kabul edilmiş riskler kapsama girmez. | Sistem otomatik yapar |
| RSK-İK-73 | Kontrol kalemleri (uyum modülü açıksa): etkin ve manuel kontroller; süreç verilmişse kontrol–süreç eşlemesiyle, birim verilmişse kontrolün birimiyle süzülür; kontrolün şirket alanı olmadığından şirket verilmişse yalnızca o şirketin Açık veya Aksiyon alınıyor risklerine eşlenmiş kontroller girer (K-060). Yanıtlayan kontrol sahibi, yoksa kampanyayı açan. | Sistem otomatik yapar |
| RSK-İK-74 | Kapsamda hiç kalem yoksa başlatma reddedilir. | Sistem engeller |
| RSK-İK-75 | Başlatmada risk ve kontrol sahiplerine "Öz değerlendirme atandı" bildirimi kuyruğa alınır. | Sistem otomatik yapar (bkz. Bölüm 01, bildirim ayarları) |
| RSK-İK-76 | Yanıtı yalnızca kalemin yanıtlayanı (kullanıcı adı veya görünen ad) ya da Yönetici verir; kampanya Açık olmalıdır; yalnızca kullanıcı oturumuyla. | Sistem engeller |
| RSK-İK-77 | Risk kaleminde olasılık ve etki 1–5 zorunludur; kontrol kaleminde etkinlik (Etkin, Kısmen etkin, Etkin değil, Çalışmıyor) zorunludur; "Etkin değil" ve "Çalışmıyor" için en az 10 karakter açıklama gerekir. | Sistem engeller |
| RSK-İK-78 | Sapma = öz puan (olasılık × etki) − riskin güncel olasılık × etkisi; mutlak değeri `rcsa.divergence_threshold` (varsayılan 6, 1–24) veya üzeri olan kalem "Resmî değerlendirmeden sapan risk" sayılır. Sapan yanıt değerlendirilmiş riski "yeniden değerlendirilmeli" işaretler ve risk sahibine bildirim gönderir (RSK-İK-41a, K-066). | Politika parametresi; Sistem uyarır |
| RSK-İK-79 | Bulgu yalnızca kontrol kalemi için ve etkinlik Etkin değil, Çalışmıyor veya Kısmen etkin ise açılır; önem Yüksek (Kısmen etkinde Orta), hedef tarih `rcsa.finding_due_days` (varsayılan 60) gün sonra (K-066), kaynak "Öz değerlendirme", sahip yanıtlayan. Uyum modülü kapalıysa açılmaz. | Sistem otomatik yapar / engeller (bkz. Bölüm 05/06) |
| RSK-İK-80 | Kapatma yalnızca Açık kampanyada yapılır; yanıtsız kalemler Bekliyor olarak kalır, sayıları kampanyaya (`unanswered_at_close`), listeleri (kalem, kişi, risk veya kontrol) denetim izine yazılır ve kampanya ekranında gösterilir (K-066). | Sistem engeller / otomatik yapar |
| RSK-İK-81 | Öz değerlendirme yanıtı risk kaydını kendiliğinden değiştirmez. Risk yazma yetkilisi yanıtlanmış risk kalemini **Riske aktar** ile riske yazar: olasılık ve etki güncellenir (kalem başına bir kez; kabul edilmiş veya kapalı riske değil; değer aynıysa reddedilir), değerlendirilmiş risk yeniden değerlendirilmeli işaretlenir, aktaran ve zaman kalemde, önceki değer denetim izinde kalır (K-066). | Sistem engeller / otomatik yapar |
| RSK-İK-81a | Açık kampanyanın son tarihine `rcsa.reminder_days` (varsayılan 3) gün kala ve son tarih geçince yanıt bekleyen kalemi olan kişilere `rcsa.due` hatırlatması kampanya, kişi ve aşama başına bir kez gider (günlük hatırlatma işi) (K-066). | Politika parametresi |

### Kabuller
- `RSK-KB-21` Kapsam başlatma anında belirlenir; sonradan açılan risk veya kontrol kampanyaya eklenmez (K-027).
- `RSK-KB-22` "Resmî değerlendirme" karşılaştırması riskin kayıttaki güncel olasılık × etkisiyle (içsel puan) yapılır; değişmez değerlendirme kaydının artık puanıyla değil.
- `RSK-KB-23` Yanıt yetkisi rolden değil atanmış olmaktan gelir; Görüntüleyici veya Denetçi rolündeki kişi de kendisine atanmış kalemi yanıtlar.

### Varsayımlar
- `RSK-V-16` Risk ve kontrol sahibi alanları gerçek kullanıcı adlarını taşır. Geçersizse: kalem kimsenin İşlerim'ine düşmez ve yalnızca Yönetici yanıtlayabilir.
- `RSK-V-17` Sapma eşiği (`rcsa.divergence_threshold`, varsayılan 6) anlamlı farkı yakalar. Geçersizse: küçük puanlı risklerde sapma hiç işaretlenmez, büyüklerde fazla işaretlenir; kurum eşiği parametrede değiştirir.

### İstisnalar ve hata durumları
- "Başlamış öz değerlendirmede yalnızca son tarih ve açıklama değişir" (409), "Öz değerlendirme zaten başlamış" (409), "Kapsamda açık risk veya manuel kontrol yok".
- "Bu kalemi yalnızca atanan kişi yanıtlar" (403), "Öz değerlendirme açık değil" (409), "Olasılık ve etki 1–5 olmalı", "Kontrol etkinliği seçin", "Etkin olmayan kontrol için açıklama gerekli".
- "Bu yanıttan bulgu açıldı veya sonuç riske aktarıldı; yanıt artık değiştirilemez" (409); riske aktarımda "Yalnızca yanıtlanmış risk kalemi riske aktarılır", "Bu kalemin sonucu riske zaten aktarıldı" (409), "Kabul edilmiş veya kapatılmış riske aktarılmaz; önce riski yeniden açın" (409), "Öz değerlendirme riskin kayıtlı olasılık ve etkisiyle aynı" (409) (K-066).
- "Yalnızca açık öz değerlendirme kapatılır" (409); "Uyum modülü kapalı" (409); "Bulgu yalnızca etkin olmayan kontrol için açılır"; MCP anahtarıyla başlatma, yanıt, bulgu veya kapanış: "Bu işlem yalnızca kullanıcı oturumuyla yapılabilir".

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Öz Değerlendirme (RCSA) (`tdr_rcsa_campaigns`) | Kampanya | Başlık, dönem, süreç, birim, şirket, son tarih, Açıklama / yönerge, durum, başlama ve kapanış zamanı, kapanışta yanıtsız kalem sayısı (K-066), açan | Başladıktan sonra yalnızca son tarih ve açıklama; ROD- |
| Öz Değerlendirme Kalemleri (`tdr_rcsa_items`) | Risk veya kontrol başına yanıt | kampanya, Kalem türü, risk, kontrol, Yanıtlayan, durum, olasılık, etki, Kontrol etkinliği (öz değerlendirme), yorum, gönderim zamanı, revizyon, riske aktarım zamanı ve aktaran (K-066) | Yalnızca başlatma ve yanıt uç noktası yazar; kodu yok |

### Kontroller, izlenebilirlik ve raporlama
- Denetim izi: "LAUNCH" (risk ve kontrol sayısı), "RESPOND" (yanıt, yorum, revizyon ve önceki yanıt), "CLOSE" (yanıtsız kalemler), bulguda "CREATE" (kalem kimliğiyle), riske aktarımda risk üzerinde "UPDATE" (önceki ve yeni değer, kaynak kalem) (K-066).
- Kampanya ayrıntısı: Kalem, Yanıtlanan (yüzde), Resmî değerlendirmeden sapan risk (eşikle), Etkin olmayan kontrol; kalem başına "Öz: O×E · resmî O×E" etiketi, revizyon ve "Riske aktarıldı" etiketi; açıkken yanıt bekleyen kalem sayısı, kapanınca yanıtsız kalan sayısı (K-066).
- İşlerim "Öz değerlendirme yanıtlarım", günlük özet "Öz değerlendirmeler", GRC Takvimi "Öz değerlendirme" (Taslak ve Açık kampanyanın son tarihi).

### Diğer süreçlerle bağ ve entegrasyon
- Bölüm 05: manuel kontrol kapsamı, kontrol–süreç eşlemesi. Bölüm 05/06: "Öz değerlendirme" kaynaklı bulgu ve sonrası.
- Bölüm 01: bildirim kuyruğu (`rcsa.assigned`), İşlerim, takvim.

### Açık noktalar ve öneriler
- `RSK-AN-34` **[Eksik]** Öz değerlendirme sonucu riske aktarılmaz; sapan risk için değerlendirme talebi, faaliyet veya bildirim oluşmaz. Öneri: sapan kalemde risk sahibine "yeniden değerlendir" görevi ve sonuçları riske aktarma seçeneği. **Giderildi (2026-12-09):** Sapan yanıt değerlendirilmiş riski "yeniden değerlendirilmeli" işaretler ve sahibine bildirim gönderir. Risk yazma yetkilisi **Riske aktar** ile öz değerlendirmenin olasılık ve etkisini riske yazar (kalem başına bir kez, kabul edilmiş veya kapalı riske değil; API: `POST /rcsa_items/{id}/apply`). (K-066 md. 12).
- `RSK-AN-35` **[Eksik]** Sapma eşiği (6) ve bulgu hedef süresi (60 gün) kodda sabittir. Öneri: `rcsa.divergence_threshold` ve `rcsa.finding_due_days` politika parametreleri. **Giderildi (2026-12-09):** Sapma eşiği `rcsa.divergence_threshold` (varsayılan 6, 1–24) ve bulgu hedef süresi `rcsa.finding_due_days` (varsayılan 60) politika parametreleridir; kampanya ekranı eşiği gösterir. (K-066 md. 12).
- `RSK-AN-36` **[Risk]** Aynı kalemden birden çok bulgu açılabilir; tekrar denetimi yoktur. Öneri: kalemde bulgu bağını saklayıp ikinciyi engellemek. **Giderildi (2026-12-07):** Kalemde `finding_id` saklanır; ikinci istek 409 döner ve iletide ilk bulgunun kodu yer alır. Eşzamanlı istekler kalem kilidiyle sıralanır (K-053). Önceki sürümde açılmış bulgular açılışta denetim izinden kaleme bağlanır. Kampanya ekranı düğme yerine bulgunun kodunu ve durumunu gösterir.
- `RSK-AN-37` **[Karar bekliyor]** Yanıt uç noktası rol denetimi yapmaz (CLAUDE.md her uç noktada `authz.check` ister); Görüntüleyici yanıt yazabilir. Bilinçli tasarım ise karar olarak yazılmalı; değilse en az okuma ve "yazma" seviyesi istenmeli. **Giderildi (2026-12-07):** Karar K-046: yanıt en az yazma seviyesi ister. Görüntüleyici ve Denetçi yanıt veremez; bu kalemler onların İşlerim ekranında görünmez.
- `RSK-AN-38` **[Çelişki]** Kampanyanın şirket alanı kontrol kalemlerine uygulanmaz; yalnızca şirket seçilen kampanya tüm şirketlerin manuel kontrollerini kapsar. Öneri: kontrolde şirket bağı yoksa bunu kampanya ekranında açıkça belirtmek ya da şirket süzgecini kontrol sürecinin şirketinden uygulamak. **Giderildi (2026-12-08):** Şirket seçili kampanyada yalnızca o şirketin Açık veya Aksiyon alınıyor risklerine eşlenmiş manuel kontroller kapsama girer; kampanya ekranı bunu açıklar (RSK-İK-73, K-060 md. 13). Test: `tests/test_bolum01_05_celiski.py` (SirketKapsamliRcsa).
- `RSK-AN-39` **[Çelişki]** Kılavuz "Kampanyayı aç" ve "Kampanyayı kapat" der; RCSA ekranında düğmeler "Başlat" ve "Kapat"tır. Kılavuz ayrıca yalnızca "Etkin değil" kontrolün bulguya döndüğünü söyler; kod "Kısmen etkin" ve "Çalışmıyor" için de izin verir. Öneri: kılavuzu kodla eşitlemek (K-036). **Giderildi (2026-12-08):** Kılavuz **Başlat** ve **Kapat** düğmelerini ve bulguya dönüşen üç etkinlik değerini (Kısmen etkin, Etkin değil, Çalışmıyor) anlatır (RSK-İK-79, K-060 md. 20). Metin düzeltmesi; davranış değişmedi.
- `RSK-AN-40` **[Eksik]** Son tarih yaklaşınca veya geçince hatırlatma yoktur; kapanışta yanıtsız kalemler raporlanmaz ve yanıt yanıtlanmışken değiştirilebilir. Öneri: son tarih bildirimi, kapanışta yanıtsız kalem özeti, yanıt sonrası kilit veya revizyon izi. **Giderildi (2026-12-09):** Son tarihe `rcsa.reminder_days` (varsayılan 3) gün kala ve son tarih geçince yanıtlamayanlara `rcsa.due` hatırlatması gider. Kapanışta yanıtsız kalem sayısı `unanswered_at_close` alanına, listesi denetim izine yazılır ve ekranda gösterilir. Yanıt kampanya açıkken revizyonla değişir, bulgu açıldıktan veya riske aktarıldıktan sonra kilitlenir. (K-066 md. 12).

## 4.7 Kayıp olayları

**Amaç.** Gerçekleşen operasyonel olayları ve kayıplarını (brüt, geri kazanım, net) olay türüyle kaydetmek, kök nedenini analiz etmek ve ilgili riskle ilişkilendirmek.

**Kapsam.** Dahil: Kayıp Olayları kaydı, tutar kuralları, kök neden ve kapanış, riske ve diğer kayıtlara bağ, MCP ile yazım. Hariç: KVKK ihlali süreci (bkz. Bölüm 10), kriz yönetimi (bkz. Bölüm 07), performans olay günlüğü (bkz. Bölüm 03).

**Dayanak.** Basel II operasyonel risk olay türleri (7 tür); ISO 31000:2018 md. 6.6 İzleme ve gözden geçirme ve md. 6.7 Kayıt ve raporlama. K-027 (1).

**Tetikleyiciler.** Olayın fark edilmesi (kullanıcı); risk ayrıntısının "Nicel ve kayıplar" sekmesinde "+ Kayıp olayı"; MCP uygulamasının ITSM büyük olayını yazması.

**Girdiler / çıktılar.** Girdi: başlık, olay türü, olay ve fark edilme tarihi, şirket, birim, süreç, risk, tedarikçi, brüt kayıp, geri kazanım, para birimi, ramak kala, açıklama, kök neden, dış kayıt no. Çıktı: OLY-yıl kodlu olay, sunucuda hesaplanan net kayıp, risk ve panolarda kayıp toplamları.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Tedarikçi Yöneticisi | Olay kaydeder, analiz eder, kapatır | Yazma |
| Birim Kullanıcısı | Olay kaydeder ve günceller | Yazma; birim kapsamı tanımlı değil, tüm olaylar |
| Denetçi, Görüntüleyici | Olayları okur | Okuma |
| MCP anahtarı | Olay okur, açar ve günceller | Okuma ve yazma; kaynak "MCP" olur |
| Kaydeden (kayıt görevi) | Olayı açan kullanıcı | Sunucu yazar |

### Süreç akışı
```mermaid
flowchart TD
  A["Kullanıcı veya MCP: kayıp olayını kaydeder"] --> B{"Sistem: tutarlar ve tarihler geçerli mi?"}
  B -->|Hayır| C["Sistem: reddeder"]
  B -->|Evet| D["Sistem: net kaybı hesaplar, kodu ve kaydedeni yazar"]
  D --> D2["Sistem: riske bağlıysa riski yeniden değerlendirilmeli işaretler; eşik üstü kayıpta Yöneticilere bildirir"]
  D2 --> E["Kullanıcı: olayı riske, sürece, tedarikçiye bağlar"]
  E --> F["Kullanıcı: durumu Kök neden analizinde yapar"]
  F --> G["Kullanıcı: kök nedeni yazar"]
  G --> H{"Sistem: kapanışta kök neden dolu mu?"}
  H -->|Hayır| I["Sistem: kapanışı reddeder"]
  H -->|Evet| J["Sistem: durum Kapalı"]
  J --> K["Risk sahibi: riski yeniden değerlendirir, bkz. 4.3 ve 4.8"]
```
| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Kullanıcı / MCP | Olayı girer; risk ayrıntısından açılırsa risk, şirket, süreç ve bugünün tarihi önceden dolar | Kod OLY-yıl; kaydeden; MCP ise kaynak MCP |
| 2 | Sistem | Net kaybı hesaplar | Brüt − geri kazanım, 2 basamak |
| 3 | Kullanıcı | Bağları ve açıklamayı tamamlar | Bağlar isteğe bağlı |
| 4 | Kullanıcı | Analiz ve kök neden | Durum serbest değişir |
| 5 | Kullanıcı | Kapatır | Kök neden zorunlu |

### Durumlar ve geçişler
```mermaid
stateDiagram-v2
  state "Açık" as open
  state "Kök neden analizinde" as analysis
  state "Kapalı" as closed
  [*] --> open
  open --> analysis
  analysis --> closed : Kök neden dolu
  open --> closed : Kök neden dolu
  closed --> analysis : Gerekçeyle yeniden açma
```
| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Açık | Olay kaydedildi | Yazma yetkilisi, MCP | Varsayılan |
| Kök neden analizinde | Analiz sürüyor | Yazma yetkilisi, MCP | Koşul yok |
| Kapalı | Olay sonuçlandı | Yazma yetkilisi, MCP | Kök neden zorunlu; tutar değişikliği ve yeniden açma en az 10 karakter gerekçe ister; arayüzde kayıt kilitlidir, **Düzelt / yeniden aç** ile değişir (K-066) |

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| RSK-İK-82 | Başlık, olay türü ve olay tarihi zorunludur; olay türü varsayılanı "İş kesintisi ve sistem hatası"; kod OLY-yıl-sıra. | Sistem engeller / otomatik yapar |
| RSK-İK-83 | Olay türleri: İç dolandırıcılık, Dış dolandırıcılık, Çalışan ve iş güvenliği, Müşteri ürün ve iş uygulamaları, Fiziksel varlık hasarı, İş kesintisi ve sistem hatası, Süreç yönetimi ve işlem hatası. | Sistem engeller (seçim listesi) |
| RSK-İK-84 | Brüt kayıp ve geri kazanım negatif olamaz; geri kazanım brüt kayıptan büyük olamaz. | Sistem engeller |
| RSK-İK-85 | Net kayıp = brüt kayıp − geri kazanım; her kayıtta sunucuda yazılır, elle girilemez. | Sistem otomatik yapar |
| RSK-İK-86 | Fark edilme tarihi olay tarihinden önce olamaz. | Sistem engeller |
| RSK-İK-87 | Kapalı durum için kök neden zorunludur. | Sistem engeller |
| RSK-İK-87a | Kapanmış olayda brüt kayıp, geri kazanım, para birimi veya kur değişikliği ya da olayın yeniden açılması en az 10 karakter gerekçe (`change_reason`) ister; gerekçe kayıtta, önceki değer denetim izinde kalır. Diğer alanlar (başlık, açıklama gibi) gerekçesiz değişir (K-066). | Sistem engeller |
| RSK-İK-88 | Kaydeden sunucuda yazılır; MCP anahtarıyla açılan olayın kaynağı "MCP" olur. | Sistem otomatik yapar |
| RSK-İK-89 | Para birimi varsayılanı TRY'dir; risk ve panolardaki toplamlar para birimine bakmadan net kaybı toplar. | Sistem otomatik yapar |
| RSK-İK-90a | Olay bir riske bağlanınca (açılışta veya sonradan) değerlendirilmiş risk "yeniden değerlendirilmeli" işaretlenir ve risk sahibine bildirim gider; olay riskin son değerlendirmesinden önce öğrenildiyse işaret konmaz (RSK-İK-41a). Nicel analiz ekranı riske bağlı olaylardan sıklık ve olay başı kayıp önerir (RSK-İK-91a). Kullanıcı oturumu olmayan sistem işlemleri işaret ve bildirim üretmez (K-066). | Sistem otomatik yapar |
| RSK-İK-90b | TL karşılığı net kaybı `loss.notify_threshold` (varsayılan 1.000.000 TL; 0 her kayıp) eşiğini ilk kez aşan olay Yöneticilere ve bağlı riskin sahibine `loss.threshold` bildirimi olarak gider. Kök nedeni yazılmadan `loss.analysis_days` (varsayılan 30) günden uzun Açık veya Kök neden analizinde kalan olay (fark edilme, yoksa olay tarihinden) GRC Sağlık Kontrolü'nde "Kök nedeni yazılmadan bekleyen kayıp olayları" (orta) maddesindedir (K-066). | Politika parametresi |
| RSK-İK-90c | Riske bağlı olayın şirketi riskin şirketidir: boş bırakılırsa riskten gelir, farklıysa kayıt reddedilir (K-066). | Sistem engeller / otomatik yapar |
| RSK-İK-90 | Olay bir riske bağlanırsa risk ayrıntısının "Nicel ve kayıplar" sekmesinde olay sayısı ve toplam net kayıpla listelenir; Risk Panosu nicel panelinde son 365 günün net kayıp toplamı "Son 12 ay gerçekleşen kayıp" olarak gösterilir. | Sistem otomatik yapar |

### Kabuller
- `RSK-KB-24` Kayıp olayı ile risk bağı isteğe bağlıdır; olay riskin puanını veya nicel girdisini kendiliğinden değiştirmez, riski yeniden değerlendirilmeli işaretler ve nicel analize öneri verir (K-066).
- `RSK-KB-25` "Ramak kala" işaretli olaylar aynı tabloda tutulur; tutarları toplamlara olduğu gibi girer.
- `RSK-KB-26` ITSM büyük olayları MCP ile yazılır; platform ITSM'ye bağlanmaz (K-008, K-027).

### Varsayımlar
- `RSK-V-18` Tüm kayıplar TL cinsinden girilir. Geçersizse: farklı para birimli tutarlar dönüşümsüz toplanır ve portföy karşılaştırması yanlış olur.
- `RSK-V-19` Olaylar zamanında ve eksiksiz kaydedilir. Geçersizse: "Son 12 ay gerçekleşen kayıp" ve nicel tahminlerin kalibrasyonu eksik veriyle yapılır.

### İstisnalar ve hata durumları
- "Tutarlar negatif olamaz", "Geri kazanım brüt kayıptan büyük olamaz", "Fark edilme tarihi olay tarihinden önce olamaz", "Kapanış için kök neden gerekli".
- "Kapanmış kayıp olayının tutarını değiştirmek veya olayı yeniden açmak için gerekçe yazın (en az 10 karakter)", "Kayıp olayının şirketi bağlı riskin (RSK-…) şirketiyle aynı olmalı; şirketi boş bırakın veya riskin şirketini seçin" (K-066).
- Net kayıp veya kaydeden gönderilirse: "Bu alanlar sunucu tarafından yazılır: …".
- Aynı dış kayıt numarası için tekillik denetimi yoktur; MCP aynı olayı iki kez gönderirse tekrar koruma anahtarı kullanılmadıkça iki kayıt oluşur.

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Kayıp Olayları (`tdr_loss_events`) | Gerçekleşen olay ve kayıp | Başlık, Olay türü, Olay tarihi, Fark edilme tarihi, şirket, birim, süreç, risk, tedarikçi, Brüt kayıp (TL), Geri kazanım (TL), Net kayıp (TL), para birimi, Ramak kala, açıklama, kök neden, durum, kaynak, Dış kayıt no (ITSM), Değişiklik gerekçesi (K-066), kaydeden | Değişebilir; kapalıyken tutar ve durum gerekçeyle değişir; OLY-yıl |

### Kontroller, izlenebilirlik ve raporlama
- Denetim izi: "CREATE", "UPDATE"; kaydeden ve kaynak kayıttadır.
- Risk ayrıntısı "Nicel ve kayıplar" sekmesi: "Gerçekleşen kayıp olayları" (olay sayısı, toplam net kayıp, liste).
- Risk Panosu "TL cinsinden risk (nicel analiz)" panelinde gerçekleşen kayıp (4.9).
- GRC Sağlık Kontrolü: "Kök nedeni yazılmadan bekleyen kayıp olayları" (orta); eşik üstü olay bildirimi `loss.threshold` (K-066). Kayıp olayı için takvim veya İşlerim maddesi yoktur.

### Diğer süreçlerle bağ ve entegrasyon
- Bölüm 10: kişisel veri ihlali kaydı "Kayıp olayı" alanıyla bu kayda bağlanır. MCP: kayıp olayı okuma ve yazma; kaynak otomatik "MCP".
- Bölüm 02 ve 08: şirket, birim, süreç, tedarikçi bağları.

### Açık noktalar ve öneriler
- `RSK-AN-41` **[Risk]** Kayıp olaylarında birim kapsamı tanımlı değildir; Birim Kullanıcısı tüm birimlerin olaylarını değiştirebilir (CLAUDE.md: Birim Kullanıcısının yazdığı her kaynak `scope` tanımlar). Öneri: kapsamı olayın birimi, yoksa bağlı riskin kapsamından tanımlamak. **Giderildi (2026-12-07):** Kapsam olayın biriminden alınır; birim yoksa bağlı riskin kapsamından, o da yoksa sürecin biriminden. Birim Kullanıcısı birimsiz olay açamaz.
- `RSK-AN-42` **[Çelişki]** Kaynak alanı salt okunur değildir: kullanıcı "ServiceNow" veya "MCP" seçebilir; "ServiceNow" değerini üreten bir yol da yoktur. Öneri: kaynağı sunucuya bırakmak, ServiceNow aktarımı yoksa değeri kaldırmak. **Giderildi (2026-12-08):** Kaynak salt okunurdur ve sunucuda türetilir; "ServiceNow" ve "MCP" kaynak değeri yoktur, değer listesi altı değerdir (RSK-İK-21, K-060 md. 11). Test: `tests/test_bolum01_05_celiski.py` (VeriVarligiKaynagi).
- `RSK-AN-43` **[Risk]** Para birimi farklı tutarlar dönüşümsüz toplanır. Öneri: para birimini TRY ile sınırlamak veya kur alanı ile TL karşılığını saklamak. **Giderildi (2026-12-07):** Para birimi TRY, USD, EUR, GBP veya CHF'dir; döviz cinsinden kayıpta olay tarihindeki kur (`fx_rate`, 1 birim kaç TL) zorunludur (K-053). Sunucu `net_loss_try` alanını hesaplar; toplamlar (risk ayrıntısı, son 12 ay gerçekleşen kayıp) bu alanla yapılır. Var olan TRY kayıtları açılışta doldurulur; kuru olmayan kayıt toplama girmez ve ekranda belirtilir.
- `RSK-AN-44` **[Eksik]** Modül açıklaması kayıp olayının "risk değerlendirmesini gerçek veriyle beslediğini" söyler; kodda yalnızca yan yana gösterim vardır, nicel girdiye, değerlendirmeye veya KRİ'ye aktarım yoktur. Öneri: riske bağlı olay sıklığını ve kayıp dağılımını nicel analiz ekranında öneri girdi olarak sunmak; yeni olayda risk sahibine bildirim. **Giderildi (2026-12-09):** Olay riske bağlanınca değerlendirilmiş risk yeniden değerlendirilmeli işaretlenir ve nicel analiz ekranı riske bağlı olaylardan sıklık ve olay başı kayıp önerir (**Kayıp olaylarından öner**). (K-066 md. 13).
- `RSK-AN-45` **[Eksik]** Kapalı olay düzenlenebilir ve yeniden açılabilir; tutarlar kapanıştan sonra değişebilir (yalnızca denetim izi kalır). Öneri: kapalı olayda tutar değişikliğini gerekçeye bağlamak veya kilitlemek. **Giderildi (2026-12-09):** Kapanmış olayda tutar, para birimi veya kur değişikliği ve yeniden açma en az 10 karakter `change_reason` ister. Arayüzde kapalı olay kilitlidir ve **Düzelt / yeniden aç** ile değişir; önceki değer denetim izinde kalır. (K-066 md. 13).
- `RSK-AN-46` **[Eksik]** Eşik üstü kayıpta bildirim, olay için takvim veya sağlık kontrolü maddesi yoktur; olayın şirketi ile bağlı riskin şirketi tutarlılık açısından denetlenmez. Öneri: `loss.notify_threshold` politika parametresi ve tutarlılık kuralı. **Giderildi (2026-12-09):** Net kaybı `loss.notify_threshold` eşiğini ilk kez aşan olay Yöneticilere ve risk sahibine `loss.threshold` bildirimi olarak gider; `loss.analysis_days` günden uzun kök nedensiz olay sağlık kontrolünde (`losses_no_root_cause`) listelenir. Riske bağlı olayın şirketi boşsa riskten gelir, farklıysa reddedilir. (K-066 md. 13).

## 4.8 Nicel risk analizi

**Amaç.** Riskin yıllık kayıp dağılımını TL cinsinden tahmin etmek (beklenen yıllık kayıp ve yüzdelikler) ve en yüksek risklerin birleşik portföy kaybını göstermek.

**Kapsam.** Dahil: risk başına nicel çalıştırma (üç nokta tahmin, Monte Carlo), değişmez sonuç, riskin "Beklenen yıllık kayıp" alanı, portföy özeti. Hariç: nitel puanlama (4.3), kayıp olayı kaydı (4.7).

**Dayanak.** ISO 31000:2018 md. 6.4.3 Risk analizi. FAIR yaklaşımı (sıklık ve olay başı kayıp ayrımı). K-027 (4).

**Tetikleyiciler.** Kullanıcının risk ayrıntısında "Nicel ve kayıplar" sekmesinde "Hesapla" demesi; Risk Panosu'nun açılması (portföy her açılışta yeniden benzetilir).

**Girdiler / çıktılar.** Girdi: yıllık sıklık (en az, en olası, en çok), olay başı kayıp TL (en az, en olası, en çok), girdilerin dayanağı ve gerekçesi (K-066). Çıktı: değişmez çalıştırma kaydı (beklenen yıllık kayıp, medyan, %90, %95, %99, kayıpsız yıl olasılığı, kayıp aşım eğrisi), riskin "Beklenen yıllık kayıp" ve "Nicel analiz zamanı" alanları; portföy göstergeleri.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Tedarikçi Yöneticisi | Nicel analiz çalıştırır | Risk yazma yetkisi; yalnızca kullanıcı oturumu |
| Birim Kullanıcısı | Kendi biriminin riskinde çalıştırır | Yazma; birim kapsamı riskten |
| Denetçi, Görüntüleyici | Sonuçları ve portföyü okur | Okuma |
| MCP anahtarı | — | Çalıştıramaz; nicel kayıtlar MCP'ye açık değil |
| Çalıştıran (kayıt görevi) | Analizi yapan kullanıcı | Sunucu yazar |

### Süreç akışı
```mermaid
flowchart TD
  A["Kullanıcı: Nicel ve kayıplar sekmesinde altı tahmini, dayanağı ve gerekçeyi girer (isteğe bağlı: Kayıp olaylarından öner)"] --> B{"Sistem: risk kabul edilmiş veya kapalı değil, sayılar negatif değil, en az, en olası, en çok sıralı, sıklık en çok 365, dayanak ve gerekçe var mı?"}
  B -->|Hayır| C["Sistem: reddeder"]
  B -->|Evet| D["Sistem: tohumu risk ve girdilerden üretir"]
  D --> E["Sistem: quant.iterations kadar yıl benzetir"]
  E --> F["Sistem: ortalama, yüzdelikler, kayıpsız yıl oranı ve aşım eğrisini hesaplar"]
  F --> G["Sistem: değişmez çalıştırma kaydını yazar, riskin beklenen yıllık kaybını günceller"]
  G --> H["Kullanıcı: sonucu ve eğriyi inceler"]
  H --> I["Sistem: Risk Panosu açılınca portföy benzetimini yapar"]
```
| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Kullanıcı | Önceki çalıştırmanın girdileri, dayanağı ve gerekçesi formda önceden dolu gelir; riske bağlı kayıp olayı varsa **Kayıp olaylarından öner** sıklık ve kayıp aralığını forma yazar; "Hesapla" | Yetki, birim kapsamı, girdi denetimi; kabul edilmiş veya kapalı riskte form yerine kilit iletisi (K-066) |
| 2 | Sistem | Her benzetim yılı için olay sıklığını PERT dağılımından çeker, olay sayısını Poisson ile üretir, her olayın kaybını PERT'ten çeker | 30'dan büyük sıklıkta Poisson yerine normal yaklaşımı |
| 3 | Sistem | Sonuçları ve 21 noktalı aşım eğrisini hesaplar | Yüzdelik sıralı listeden |
| 4 | Sistem | Kaydı ve risk alanlarını yazar, denetim izine "QUANTIFY"; kategorinin TL cinsinden iştahıyla karşılaştırır | Kayıt değişmez; iştah aşımında uyarı (K-066) |
| 5 | Sistem | Panoda portföyü hesaplar | RSK-İK-97 |

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| RSK-İK-91 | Altı tahmin de sayı ve negatif olmayan değerdir; her üçlüde en az ≤ en olası ≤ en çok; yıllık sıklık en çok 365. | Sistem engeller |
| RSK-İK-91a | Girdilerin dayanağı (Kayıp verisi, Uzman görüşü, Dış veri / sektör, Karma) ve 10–5.000 karakter gerekçe zorunludur; çalıştırma kaydında saklanır. Riske bağlı kayıp olayı varsa öneri sunulur: sıklık için ilk olay yılından bu yana takvim yıllarındaki olay sayısının en azı ve en çoğu ile olay sayısı / geçen yıl (en olası); olay başı kayıp için kayıplı ve ramak kala olmayan olayların TL karşılığı net kaybının en azı, medyanı ve en çoğu (K-066). | Sistem engeller / öneri |
| RSK-İK-91b | Kabul edilmiş veya kapalı riskte nicel analiz reddedilir (409); risk gerekçeyle yeniden açılınca yapılır (K-066). | Sistem engeller |
| RSK-İK-92 | Benzetim sayısı politika değeridir; kodda en çok 50.000 ile sınırlanır. | Politika parametresi (`quant.iterations`, 10.000) |
| RSK-İK-93 | Tohum risk kimliği ve girdilerden türetilir: aynı risk ve aynı girdi her zaman aynı sonucu verir. | Sistem otomatik yapar |
| RSK-İK-94 | Sonuç: beklenen yıllık kayıp (ortalama), %50, %90, %95, %99 yıllık kayıp, kayıpsız yıl olasılığı, kayıp aşım eğrisi (en büyük kaybın 0–%100 aralığında 21 eşik için aşılma olasılığı). | Sistem otomatik yapar |
| RSK-İK-95 | Çalıştırma kaydı değiştirilemez; riskin "Beklenen yıllık kayıp" ve "Nicel analiz zamanı" alanları son çalıştırmadan yazılır ve API'den yazılamaz. | Sistem engeller / otomatik yapar |
| RSK-İK-96 | Risk ayrıntısı riskin en son çalıştırmasını gösterir. | Sistem otomatik yapar |
| RSK-İK-97 | Portföy: durumu Açık, Aksiyon alınıyor veya Kabul edildi olan risklerin son çalıştırmalarından beklenen kayba göre en yüksek 25'i; her biri 4.000 yıl, sabit tohumla benzetilir ve risklerin bağımsız olduğu varsayımıyla toplanır; ortalama, %50, %90, %95 verilir. Tabloda en yüksek 10 risk listelenir. | Sistem otomatik yapar (25, 4.000, 10 kodda sabit) |
| RSK-İK-98 | Nicel analiz riskin durumunu, olasılık ve etkisini veya seviyesini değiştirmez. Kategorinin onaylı iştah beyanında TL cinsinden yıllık kayıp eşiği (`appetite_tl`) varsa beklenen yıllık kayıp onunla karşılaştırılır: aşımda sonuç ve nicel sekme uyarır, denetim izindeki "QUANTIFY" kaydına eşik ve aşım yazılır (K-066). | Sistem uyarır |

### Kabuller
- `RSK-KB-27` Nicel analiz nitel puanlamanın yanında ek bilgidir; karar kuralları (4.4) yalnızca nitel artık puan ve iştahla işler.
- `RSK-KB-28` Portföy, riskler arasında bağımsızlık varsayar (K-027).
- `RSK-KB-29` Benzetim tekrarlanabilir olsun diye kriptografik olmayan, tohumlanmış rastgele sayı üreteci kullanılır.

### Varsayımlar
- `RSK-V-20` Kullanıcı üç nokta tahminleri kayıp verisine veya uzman görüşüne dayanarak girer. Geçersizse: sonuç sayısal görünse de dayanaksızdır; dayanak ve gerekçe zorunludur (K-066) ama doğruluklarını sistem denetleyemez.
- `RSK-V-21` Yıllık olay sayısı Poisson, sıklık ve olay başı kayıp PERT dağılımına uyar. Geçersizse: kalın kuyruklu kayıplarda %99 değeri olduğundan düşük çıkar.
- `RSK-V-22` En yüksek 25 risk portföyü temsil eder ve riskler bağımsızdır. Geçersizse: ortak nedenli (ör. aynı tedarikçi veya CI) risklerde portföy kuyruğu olduğundan düşük gösterilir.

### İstisnalar ve hata durumları
- "Sıklık ve kayıp tahminlerinin üçü de sayı olmalı", "Tahminler negatif olamaz", "En az ≤ en olası ≤ en çok olmalı", "Yıllık olay sıklığı en çok 365 olabilir".
- "Kabul edilmiş veya kapatılmış riskte nicel analiz yapılmaz; önce riski gerekçeyle yeniden açın" (409), "Girdilerin dayanağını seçin: …", "Tahminlerin gerekçesini yazın (10–5.000 karakter): hangi veri, hangi uzman, hangi varsayım" (K-066).
- "Bu işlem yalnızca kullanıcı oturumuyla yapılabilir" (MCP anahtarı); "Yalnızca kendi biriminizin kayıtlarını değiştirebilirsiniz".
- Hiç çalıştırma yoksa sekme "Henüz nicel analiz yok." der; panoda panel gösterilmez.

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Nicel Risk Analizleri (`tdr_risk_quant_runs`) | Çalıştırma kanıtı | risk, Girdiler, Benzetim sayısı, Beklenen yıllık kayıp (TL), Medyan, %90, %95, %99 yıllık kayıp, Kayıpsız yıl olasılığı, Kayıp aşım eğrisi, Girdilerin dayanağı, Gerekçe (K-066), çalıştıran, zaman | Değişmez; kodu yok |
| Risk Kaydı nicel alanları | Son sonuç | Beklenen yıllık kayıp (TL), Nicel analiz zamanı | Yalnızca sunucu yazar |

### Kontroller, izlenebilirlik ve raporlama
- Denetim izi "QUANTIFY": girdiler, dayanak, gerekçe, sonuçlar; TL iştah eşiği varsa eşik ve aşım (K-066).
- Risk ayrıntısı "Nicel ve kayıplar": Beklenen yıllık kayıp, Medyan yıl, %90 kötü yıl, %95 kötü yıl, İştah eşiği (yıllık, K-066), aşım eğrisi, dayanak ve gerekçe, kayıpsız yıl olasılığı, benzetim sayısı, çalıştıran ve zaman.
- Risk Panosu "TL cinsinden risk (nicel analiz)": Portföy beklenen yıllık kayıp, Portföy %90, Portföy %95, Son 12 ay gerçekleşen kayıp; en yüksek 10 risk.

### Diğer süreçlerle bağ ve entegrasyon
- 4.7: riskin kayıp olayları aynı sekmede gösterilir. Politika Parametreleri (Bölüm 01): `quant.iterations`.

### Açık noktalar ve öneriler
- `RSK-AN-47` **[Eksik]** Nicel sonuç nitel puan, seviye veya iştahla bağlantılı değildir; iştah TL cinsinden tanımlanamaz. Öneri: kategori iştahına TL eşik alanı ve beklenen yıllık kayıp eşiği aşımında uyarı. **Giderildi (2026-12-09):** İştah beyanına TL cinsinden yıllık kayıp eşiği (`appetite_tl`) eklendi; beklenen yıllık kayıp bu eşikle karşılaştırılır. Aşımda nicel sekme uyarır ve `QUANTIFY` denetim kaydına eşik ile aşım yazılır. (K-066 md. 14).
- `RSK-AN-48` **[Risk]** Portföy bağımsızlık varsayar ve yalnızca 25 riski toplar; bunun yönetime sunulan rakamı düşük gösterme etkisi ekranda tek satırla belirtilir. Öneri: ortak neden (tedarikçi, CI, süreç) bazında korelasyon seçeneği; kapsam dışı kalan risk sayısını göstermek. **Giderildi (2026-12-07):** Portföy sınırı `quant.portfolio_max` politikasındadır (varsayılan 25, 1–100). Özet kapsamı döner ve panoda gösterir: açık risk, nicel analizi olan, portföye giren, sınır nedeniyle dışarıda kalan (ve beklenen kayıpları), nicelleştirilmemiş (K-053). Bağımsız portföyün yanında ortak neden portföyü hesaplanır: aynı tedarikçiyi, süreci veya CI'ı paylaşan riskler aynı yıllarda birlikte kötüleşir. Beklenen kayıp aynı kalır, %90 ve %95 kuyruğu ayrı gösterilir.
- `RSK-AN-49` **[Risk]** `quant.iterations` doğrulanmaz; 0 veya negatif değer "Beklenmeyen işlem hatası" (500) üretir. Öneri: politika doğrulayıcısı (ör. 1.000–50.000). **Giderildi (2026-12-07):** `quant.iterations` 1.000–50.000 tamsayı olarak doğrulanır; geçersiz kayıtlı değer hesapta sınırlara çekilir, değer yoksa 10.000 kullanılır (K-053).
- `RSK-AN-50` **[Eksik]** Kabul edilmiş veya kapalı riskte çalıştırma engellenmez ve riskin nicel alanları kilitli kayıtta değişir. Öneri: terminal riskte çalıştırmayı reddetmek ya da yalnızca kayıt olarak saklayıp riski güncellememek. **Giderildi (2026-12-09):** Kabul edilmiş veya kapalı riskte nicel analiz 409 ile reddedilir; arayüz formu gizleyip kilit iletisi gösterir. (K-066 md. 14).
- `RSK-AN-51` **[Eksik]** Girdiler için gerekçe ve dayanak (kayıp verisi, uzman) alanı yoktur; kayıp olaylarıyla kalibrasyon yapılmaz. Öneri: gerekçe alanı ve riske bağlı olaylardan önerilen sıklık ve kayıp aralığı. **Giderildi (2026-12-09):** Çalıştırmada girdilerin dayanağı (`basis`: kayıp verisi, uzman görüşü, dış veri, karma) ve 10–5.000 karakter gerekçe (`rationale`) zorunludur. Riske bağlı kayıp olaylarından sıklık ve kayıp aralığı önerisi hesaplanır ve forma yazılabilir. (K-066 md. 14).

## 4.9 Risk raporlama

**Amaç.** Risk profilini, iştah aşımlarını, gecikmeleri, dönem ilerlemesini, KRİ durumunu ve TL cinsinden riski şirket ve kategori bazında yönetime ve risk sahiplerine görünür kılmak.

**Kapsam.** Dahil: Risk Panosu, Genel Bakış'taki "Kurumsal risk" kartları ve risk ısı haritası, Risk Kaydı listesi ve süzgeçleri, risk ayrıntısı sekmeleri, dışa aktarma, sağlık kontrolü ve takvimdeki risk maddeleri, panoya veri veren uç noktalar. Hariç: İşlerim, GRC Takvimi, GRC Sağlık Kontrolü ve günlük özetin genel işleyişi (bkz. Bölüm 01).

**Dayanak.** ISO 31000:2018 md. 6.7 Kayıt ve raporlama. K-018, K-027.

**Tetikleyiciler.** Kullanıcının ekranı açması (tüm göstergeler istek anında hesaplanır); günlük özetin oluşması; dışa aktarma isteği. Zamanlanmış rapor yoktur; tarihli rapor Risk Raporu ekranından elle mühürlenir (K-066).

**Girdiler / çıktılar.** Girdi: risk, değerlendirme, faaliyet, KRİ, dönem ve nicel kayıtları; şirket ve kategori süzgeci. Çıktı: pano göstergeleri, listeler, CSV/XLSX dışa aktarım.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Tedarikçi Yöneticisi | Panoyu kullanır, dışa aktarır | Okuma; dışa aktarma Tedarikçi Yöneticisi ve Yönetici, yalnızca kullanıcı oturumu |
| Birim Kullanıcısı, Denetçi, Görüntüleyici | Panoyu ve listeleri okur | Okuma (tüm şirketler ve birimler) |
| MCP anahtarı | Risk ve değerlendirme listelerini, `/api/tdr/schedule` takvimini okur | Okuma; pano uç noktası insan oturumu gerektirmez ama MCP için tanımlı akış yoktur |

### Süreç akışı
```mermaid
flowchart TD
  A["Kullanıcı: Risk Panosu'nu açar"] --> B["Kullanıcı: şirket ve kategori seçer"]
  B --> C["Sistem: Açık, Aksiyon alınıyor ve Kabul edildi riskleri süzgeçle seçer"]
  C --> D["Sistem: kartları, ısı haritasını, seviye, şirket, kategori ve kaynak dağılımını hesaplar"]
  D --> E["Sistem: dönem ilerlemesini, dönemler arası profili, KRİ durumunu ve nicel portföyü ekler"]
  E --> F{"Kullanıcı: ayrıntıya inmek istiyor mu?"}
  F -->|Isı haritası hücresi| G["Sistem: Risk Kaydı listesini olasılık ve etkiyle süzer"]
  F -->|Kart veya tablo satırı| H["Sistem: ilgili liste veya risk ayrıntısını açar"]
  F -->|Hayır| I["Kullanıcı: gerekirse Aktarım ekranından dışa aktarır"]
```
| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Kullanıcı | Risk yönetimi menüsünden "Risk Panosu" | Okuma yetkisi |
| 2 | Kullanıcı | "Tüm şirketler" ya da "Kendi şirketlerimiz" / "Müşterilerimiz" grubundan şirket, kategori seçer | Süzgeç adres satırında saklanır |
| 3 | Sistem | Göstergeleri hesaplar | RSK-İK-99 – İK-107 |
| 4 | Kullanıcı | Ayrıntıya iner | Liste süzgeçleri: şirket, durum, seviye, kategori, kaynak, süreç; olasılık/etki |
| 5 | Kullanıcı | "Aktarım" ekranından Risk Kaydı veya Risk İşleme Faaliyetleri'ni dışa aktarır | CSV veya XLSX; denetim izine "EXPORT" |
| 6 | Kullanıcı | **Risk Raporu**: canlı raporu inceler, **Yazdır / PDF** ya da **Tarihli kaydet** | Mühürlü rapor değiştirilemez; içerik SHA-256 özetiyle saklanır (RSK-İK-108a, K-066) |

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| RSK-İK-99 | Pano kapsamı durumu Açık, Aksiyon alınıyor veya Kabul edildi olan risklerdir; şirket, kategori (arayüz) ve birim (yalnızca API) süzgeci panonun her göstergesine riskin alanlarından uygulanır: kartlar, ısı haritası, KRİ paneli (KRİ'nin riski), geciken faaliyet (faaliyetin riski), dönem paneli (seçili şirketin ve tüm şirketleri kapsayan dönemler; ilerleme süzgeçteki risklerle) ve nicel panel (riskler; gerçekleşen kayıp olayın kendi şirket ve birim alanıyla, kategori bağlı riskten). Süzgeç sayı olmayan kimlikle 400 döner (K-060). | Sistem otomatik yapar |
| RSK-İK-100 | Kartlar: "Açık risk" (kapsamdaki toplam ve fırsat sayısı), "İştah üstü" (Açık veya Aksiyon alınıyor riskin artık puanı > riskin güncel iştahı; Kabul edildi hariç), "Değerlendirilmemiş" (Açık veya Aksiyon alınıyor riskin artık puanı yok), "Gözden geçirmesi geciken" (tarih < bugün), "Geciken faaliyet" (Açık veya Üzerinde çalışılıyor ve hedef tarihi geçmiş). | Sistem otomatik yapar |
| RSK-İK-101 | Isı haritası riskin güncel olasılık × etkisini (içsel) 5×5 hücrede sayar; hücre tıklanınca liste o olasılık ve etkiyle açılır; renk sınırları `risk.levels`'tan. **İçsel / Artık / Hedef** seçimi artık görünümü (etki korunur, olasılık = artık puan / etki, yuvarlanır, 1 ile içsel olasılık arasında) ve hedef görünümü (hedef olasılık × hedef etki) gösterir; artık veya hedefi olmayan risk sayısı alt başlıkta yazılır (K-066). | Sistem otomatik yapar |
| RSK-İK-102 | Seviye dağılımı riskin kayıtlı seviyesini (değerlendirilmişse artık, değilse içsel) sayar; şirket bazında dağılım kendi şirketi ve müşteri ayrı renkle gösterilir. | Sistem otomatik yapar |
| RSK-İK-103 | "En yüksek riskler" tablosu artık puan, yoksa içsel puana göre ilk 10 riski kod, şirket, seviye, içsel, artık, iştah ve durumla gösterir; iştahı aşan artık vurgulanır. | Sistem otomatik yapar |
| RSK-İK-104 | "Değerlendirme dönemleri" paneli Planlandı ve Açık dönemleri ilerlemeyle; "Anahtar risk göstergeleri" etkin KRİ'lerin son durum sayılarını; "Kaynağa göre" kaynak dağılımını gösterir. "Dönemler arası risk profili" son altı kapalı dönemin kapanış anlık görüntüsünü ve bugünü (toplam, seviye dağılımı, iştah ve tolerans üstü, ortalama artık) karşılaştırır (K-066). | Sistem otomatik yapar |
| RSK-İK-104a | Tolerans üstü: değerlendirilmiş Açık, Aksiyon alınıyor veya Kabul edildi riskin artık puanı kategorinin onaylı beyanındaki toleransı aşar. "İştah üstü" kartının alt başlığında, "En yüksek riskler" tablosunun "İştah / tolerans" sütununda ve risk raporunda ayrıca gösterilir (K-066). | Sistem otomatik yapar |
| RSK-İK-105 | Genel Bakış "Kurumsal risk": Açık risk (şirket ve fırsat sayısı), Yüksek ve kritik, İştah üstü (ve değerlendirilmemiş sayısı), Kırmızı KRİ (ve geciken faaliyet); ayrıca "Risk ısı haritası" paneli. | Sistem otomatik yapar |
| RSK-İK-105a | "İştah üstü" ve "Değerlendirilmemiş" tek sunucu tanımından gelir; Genel Bakış, Risk Panosu, GRC Sağlık Kontrolü ve risk ayrıntısındaki uyarı aynı sayıyı verir (K-060). | Sistem otomatik yapar |
| RSK-İK-106 | GRC Sağlık Kontrolü risk maddeleri: "Hiç değerlendirilmemiş açık riskler" (orta), "Gözden geçirme tarihi geçmiş riskler" (orta), "Süreç, tedarikçi veya varlık bağı olmayan riskler" (düşük), "İştah üstünde kalan ve kabul edilmemiş riskler" (kritik), "Kontrolü veya işleme faaliyeti olmayan yüksek/kritik riskler" (kritik, uyum modülü açıkken), "Etkilenen CI'ı kalmayan CMDB riskleri" (düşük, CMDB açıkken). | Sistem uyarır |
| RSK-İK-107 | Dışa aktarma: Risk Kaydı ve Risk İşleme Faaliyetleri "Aktarım" ekranında, listelenebilen her risk kaynağı `/api/tdr/export/{kaynak}` ile CSV veya XLSX; Tedarikçi Yöneticisi ve Yönetici, yalnızca kullanıcı oturumu. | Sistem engeller / otomatik yapar |
| RSK-İK-108 | Kapalı modülün verisi panolarda yer almaz; nicel panel çalıştırma yoksa gösterilmez. | Sistem otomatik yapar |
| RSK-İK-108b | **Gizli müşteri riski** (K-075): `risk.confidential_companies` politikasında kodu yazılı şirketlerin riskleri ve riskin içeriğini gösteren alt kayıtları (değerlendirme, karar, işleme faaliyeti, KRİ ve ölçümü, gözden geçirme, anket sinyali bağı, nicel analiz, bağlı kayıp olayı, öz değerlendirme kalemi, CI, BİA, kontrol, hedef ve veri varlığı bağı, denetim izi satırı) yalnızca Yönetici, Tedarikçi Yöneticisi, riskin sahibi ve riskin biriminin kullanıcılarına (birim hiyerarşisi açıksa üst birimlerin kullanıcılarına da) görünür. Görmeyen kişi (Görüntüleyici, Denetçi, Uyum Sorumlusu, başka birimin kullanıcısı, MCP anahtarı) için risk yok sayılır: listede, aramada, takvimde, İşlerim'de, bağlam ekranlarında çıkmaz, tek kayıt ve bağlanma denemesi 404 döner; Genel Bakış, Risk Panosu, ısı haritası, sağlık kontrolü, süreç haritası, ilişki modeli, denetim evreni önceliği ve nicel özet sayıları yalnızca kişinin görebildiği risklerden hesaplanır. Tüm şirketleri kapsayan veya gizli şirketin mühürlü raporu ve dondurulmuş dönem sonucu yalnızca Yönetici ve Tedarikçi Yöneticisine açıktır. Saklanan ortak çıktıya (otomatik kontrol sonucu, icra anındaki kontrol tanımı, BİA onay içeriği) gizli risk hiç girmez. Varsayılan boş listedir: herkes her riski görür (bugünkü davranış). Hangi şirketin gizli olduğu kurumun kararıdır. | Politika parametresi (`risk.confidential_companies`, boş); Sistem engeller |
| RSK-İK-108a | **Risk Raporu** (ISO 31000 6.7): özet (açık, iştah ve tolerans üstü, değerlendirilmemiş, yeniden değerlendirilmeli, gözden geçirmesi geciken, kabul edilmiş, fırsat), seviye dağılımı, içsel ve artık ısı haritası, onaylı iştah beyanları, iştah ve tolerans üstü riskler, en yüksek 15 risk, kabul edilmiş riskler ve son kararları, geciken faaliyetler, kırmızı KRİ'ler, son altı dönem, beklenen yıllık kaybı en yüksek 10 risk; şirket süzgeci uygulanır. **Tarihli kaydet** (Tedarikçi Yöneticisi ve Yönetici, yalnızca kullanıcı oturumu) içeriği RRP-yıl kodlu, değiştirilemez kayıt olarak SHA-256 özetiyle saklar; mühürlü rapor açılınca özet yeniden hesaplanır ve bütünlük gösterilir (K-066). | Sistem otomatik yapar / engeller |

### Kabuller
- `RSK-KB-30` Göstergeler istek anında canlı veriden hesaplanır. Dönem kapanışında risk profili, tarihli raporda raporun içeriği değiştirilemez biçimde saklanır (K-066); bunun dışında geçmiş eğilim saklanmaz.
- `RSK-KB-31` Okuma kurum geneli açıktır: pano ve listeler tüm rollere tüm şirketlerin ve birimlerin risklerini gösterir; birim kapsamı yalnızca yazmayı sınırlar (K-075 md. 3). Tek istisna `risk.confidential_companies` ile gizli tutulan şirketlerin riskleridir (RSK-İK-108b).
- `RSK-KB-32` Isı haritası içsel, seviye dağılımı artık (yoksa içsel) puana dayanır; iki görünüm bilerek farklı ölçüler gösterir ve panel alt başlıkları bunu belirtir.

### Varsayımlar
- `RSK-V-23` Yönetim kurulu ve komite raporlaması Risk Raporu ekranının mühürlü raporuyla karşılanır (K-066). Geçersizse: kurum şablonuna (logo, imza sayfası) uygun rapor, dışa aktarılan veya yazdırılan içerikten elle hazırlanır.
- `RSK-V-24` Risk sayısı canlı hesaplamanın süresini sorun yapmayacak düzeydedir. Geçersizse: pano ve portföy benzetimi her açılışta yavaşlar.

### İstisnalar ve hata durumları
- Dışa aktarmada yetkisiz rol: "Bu işlem için yetkiniz yok"; MCP anahtarı: "Bu işlem yalnızca kullanıcı oturumuyla yapılabilir".
- Açık veya planlı dönem yoksa panel "Açık veya planlı dönem yok" der ve yetkiliye "+ Dönem" düğmesi sunar.

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Risk Kaydı (`tdr_supplier_risks`) | Panonun ana kaynağı | durum, şirket, kategori, kaynak, olasılık, etki, Risk seviyesi, Artık risk puanı, iştah, Gözden geçirme tarihi, Risk türü | 4.2 |
| Risk İşleme Faaliyetleri, KRİ, Dönemler, Nicel analizler | Kartlar ve paneller | Hedef tarih ve durum; son durum; dönem ve ilerleme; son çalıştırma | 4.3–4.8 |
| Denetim İzi (`tdr_audit_log`) | Dışa aktarma kaydı | "EXPORT", satır sayısı | Değişmez |
| Risk Raporları (`tdr_risk_reports`) | Tarihli yönetim raporu (K-066) | Kod, başlık, şirket, rapor tarihi, not, içerik (o günkü kategori adlarıyla, K-075), SHA-256 özeti, oluşturan, zaman | Değişmez; RRP-yıl |
| Politika Parametreleri (`tdr_policies`) | `risk.confidential_companies`: riskleri gizli tutulan şirket kodları (K-075) | Parametre, değer (şirket kodları listesi; boş: kural kapalı) | Değişebilir |

### Kontroller, izlenebilirlik ve raporlama
- Panolar yalnızca okur; dışa aktarma denetim izine yazılır.
- Pano verisi `GET /api/tdr/risks/overview` (şirket, kategori, birim süzgeçli), nicel özet `GET /api/tdr/risks/quant-summary`, risk bağlamı `GET /api/tdr/supplier_risks/{id}/context`, dönem bağlamı `GET /api/tdr/risk_cycles/{id}/context`, risk raporu `GET /api/tdr/risks/report` (canlı), `POST /api/tdr/risk_reports` (mühürle, yönetim seviyesi) ve `GET /api/tdr/risk_reports/{id}/content` (bütünlük denetimiyle) uç noktalarından gelir; hepsi yetki denetler. Mühürleme denetim izine "CREATE" ve SHA-256 özetiyle yazılır (K-066).
- `GET /api/tdr/dashboard/summary` ayrıca risk özeti döndürür (açık, iştah üstü, değerlendirilmemiş, gözden geçirmesi geciken); arayüzde kullanılmaz.

### Diğer süreçlerle bağ ve entegrasyon
- Bölüm 01: Genel Bakış, İşlerim, GRC Takvimi ("Risk değerlendirme dönemi", "Risk gözden geçirme", "Risk faaliyeti", "Öz değerlendirme", "Risk iştahı gözden geçirme", "KRİ ölçüm son günü"), GRC Sağlık Kontrolü, günlük özet.
- Bölüm 06: denetim evreni öncelik puanı açık risklerin en yüksek puanını kullanır. Bölüm 08: süreç ayrıntısı ve Süreç Haritası risk sayılarını gösterir. Bölüm 09: soy kütüğü etki analizi bağlı açık riskleri gösterir.
- MCP: `GET /api/tdr/supplier_risks`, `risk_assessments`, `schedule` (MCP sözleşmesi kontrol eşlemesi örnekleri).

### Açık noktalar ve öneriler
- `RSK-AN-52` **[Çelişki]** Risk Panosu'ndaki "Geciken faaliyet" kartı, KRİ paneli, dönem paneli ve nicel panel şirket ve kategori süzgecini uygulamaz; müşteri seçildiğinde de tüm kurumun değerlerini gösterir. Öneri: bu göstergeleri riskin şirket ve kategorisi üzerinden süzmek. **Giderildi (2026-12-08):** Şirket, kategori ve birim süzgeci Risk Panosu'nun her göstergesine riskin alanlarından uygulanır: geciken faaliyet, KRİ paneli, dönem paneli (seçili şirketin ve genel dönemler; ilerleme süzgeçteki risklerle) ve nicel panel (gerçekleşen kayıp olayın kendi şirket ve birim alanıyla); ekran süzgeç seçiliyken bunu belirtir (RSK-İK-99, K-060 md. 14). Test: `tests/test_bolum01_05_celiski.py` (PanoSuzgeci).
- `RSK-AN-53` **[Çelişki]** "İştah üstü" üç yerde farklı hesaplanır: Risk Panosu ve sağlık kontrolü riskin güncel iştahını, `dashboard/summary` en son değerlendirmedeki iştahı kullanır; "değerlendirilmemiş" de durum kapsamı bakımından farklıdır. Öneri: tek bir sunucu işlevinde tanımlayıp her yerde kullanmak. **Giderildi (2026-12-08):** "İştah üstü" ve "Değerlendirilmemiş" tek sunucu tanımından gelir (`risks.above_appetite_sql`, `unassessed_sql`): Açık veya Aksiyon alınıyor risk, artık puan > güncel iştah; Kabul edildi hariç. Genel Bakış, Risk Panosu, sağlık kontrolü ve risk ekranı aynı sayıyı verir (RSK-İK-100, RSK-İK-105a, K-060 md. 15). Test: `tests/test_bolum01_05_celiski.py` (IstahUstuTekTanim).
- `RSK-AN-54` **[Eksik]** Artık risk ısı haritası, hedef risk görünümü, tolerans aşımı ve zaman içindeki risk profili (dönemler arası karşılaştırma) yoktur. Öneri: dönem kapanışında anlık görüntü ve içsel–artık–hedef karşılaştırmalı ısı haritası. **Giderildi (2026-12-09):** Risk Panosu ısı haritasında **İçsel / Artık / Hedef** seçimi vardır. Dönem kapanışında profil dondurulur ve "Dönemler arası risk profili" son altı kapalı dönemi bugünle karşılaştırır; tolerans aşımı ayrı kartta ve tabloda gösterilir. (K-066 md. 15).
- `RSK-AN-55` **[Eksik]** Yönetim için yazdırılabilir, tarihli risk raporu (ISO 31000 md. 6.7) yoktur; denetim raporundaki gibi değişmez kayıtlardan üretilen bir rapor önerilir. **Giderildi (2026-12-09):** **Risk Raporu** ekranı canlı raporu üretir, yazdırılır ve **Tarihli kaydet** ile içeriği SHA-256 özetiyle değiştirilemez `tdr_risk_reports` kaydına (RRP-yıl) mühürler. Mühürlü rapor açılınca bütünlük yeniden doğrulanır (API: `GET /risks/report`, `POST /risk_reports`, `GET /risk_reports/{id}/content`). (K-066 md. 16).
- `RSK-AN-56` **[Karar bekliyor]** Müşteri şirketlerinin riskleri tüm rollere açıktır. Müşteri gizliliği gerekiyorsa şirket bazında satır görünürlüğü (`row_filter`) kararı yazılmalı. **Giderildi (2026-12-09):** İsteğe bağlı gizlilik kuralı eklendi: `risk.confidential_companies` politikasına kodu yazılan şirketlerin riskleri ve alt kayıtları yalnızca Yönetici, Tedarikçi Yöneticisi, risk sahibi ve riskin biriminin kullanıcılarına görünür; görmeyen kişi riskin varlığını hiçbir uçtan öğrenmez ve sayılar yalnızca görünen risklerden hesaplanır. Varsayılan boş listedir (bugünkü davranış); hangi şirketin gizli olacağı kurumun kararıdır ve Politika Parametreleri'nden değiştirilir (RSK-İK-108b). (K-075 md. 2). Kurum kararı: iç Denetçi ve çember dışındaki faaliyet veya KRİ sahibi gizli riski ve alt kaydını görmez (K-076 md. 1–2).

## 4.10 İzlenebilirlik

| Alt süreç | Kod (modül / kaynak) | Kararlar | Kılavuz |
|---|---|---|---|
| 4.1 Risk çerçevesi kurulumu | `risks.py`: `CRITERIA` (`risk_criteria`), `APPETITES` (`risk_appetites`), `CATALOG` (`risk_catalog`), `level_of`, `DEFAULT_POLICIES`, `seed`, `category_options`, `_categories_rule`, `_categories_db_rule` (K-075); `schema.py` `Resource.choices`, `crud.options` (K-075); `_appetite_rules`, `_record_version`, `decide_appetite`, `appetite_versions`, `APPETITE_VERSIONS` (`risk_appetite_versions`), `_catalog_rules`, `_criteria_rules`; `core.py`: `default_company`, `COMPANIES`; `static/app.js` `EXTRA_ACTIONS.risk_catalog`, `DETAILS.risk_appetites` | K-005, K-017, K-018, K-066 | `21-risk-yonetimi.md` "Süreç", "İştah beyanı", "Değerlendirmek" |
| 4.2 Risk tanımlama ve kayıt | `risks.py`: `RISKS` (`supplier_risks`), `_risk_fields`, `_risk_scores`, `RISKS.scope`; `surveys.py` `apply_signals`; `cmdb.py` `evaluate_rules`, `risk_links`; `compliance.py` `_open_risk`; `privacy.py` `raise_risk`; `continuity.py` `BIA_RISKS`; `ai.py` `risk_rules`; `transfer.py` `IMPORTABLE`, `KEY_DEFAULTS`; `static/pages.js` `CREATE.supplier_risks` | K-015, K-017, K-018, K-019, K-025, K-042, K-066 | "Risk açmak", "Diğer modüllerden gelen riskler" |
| 4.3 Risk değerlendirme | `risks.py`: `ASSESSMENTS` (`risk_assessments`), `assess`, `contribution`, `record_assessment`, `latest`, `CYCLES` (`risk_cycles`), `_cycle_rules`, `cycle_progress`, `cycle_context`, `freeze_cycle`, `profile_as_of`, `weights_of`, `flag_reassessment`; `grc.py` kontrol testi; `incidents.py` `_loss_saved`, `rcsa_respond`; `static/app.js` `assessRisk`; `static/pages.js` `DETAILS.risk_cycles` | K-005, K-009, K-018, K-066 | "Değerlendirmek", "İzlemek" |
| 4.4 Risk işleme | `risks.py`: `update_risk`, `decide`, `DECISIONS` (`risk_decisions`), `ACTIONS` (`risk_actions`), `_action_rules`, `_action_assigned`, `risk_action_reminders`, `risk_context`; `insights.py` `health` (`risks_treatment_no_action`); `static/app.js` `decision`, `DETAILS.risk_actions`, `CREATE.risk_actions`; `static/pages.js` `DETAILS.supplier_risks`; `roles.py` `SEGREGATION` | K-005, K-009, K-015, K-042, K-066 | "İşlemek" |
| 4.5 İzleme ve gözden geçirme | `risks.py`: `KRIS` (`kris`), `KRI_VALUES` (`kri_values`), `_kri_rules`, `_kri_value_rules`, `kri_due`, `overdue_kris`, `kri_schedule`, `review_limit`, `review_risk`, `REVIEWS` (`risk_reviews`), `risk_review_reminders`; `insights.py` `calendar`, `my_work`, `health`; `dashboard.py` `schedule`; `notify.py` `digest`; `static/pages.js` `DETAILS.kris`, `reviewRisk` | K-008, K-018, K-066 | "İzlemek" |
| 4.6 RCSA | `incidents.py`: `RCSA_CAMPAIGNS` (`rcsa_campaigns`), `RCSA_ITEMS` (`rcsa_items`), `_rcsa_rules`, `rcsa_launch`, `rcsa_respond`, `rcsa_context_data`, `rcsa_close`, `rcsa_finding`, `rcsa_apply`, `divergence_threshold`, `finding_days`, `rcsa_reminders`; `static/ops.js` `DETAILS.rcsa_campaigns`, `rcsaRespond` | K-027, K-066 | "Öz değerlendirme (RCSA)" |
| 4.7 Kayıp olayları | `incidents.py`: `LOSS_EVENTS` (`loss_events`), `_loss_rules`, `_loss_saved`; `insights.py` `health` (`losses_no_root_cause`); `static/ops.js` `lossesOf`, `correctLoss` | K-008, K-027, K-066 | "Kayıp olayları ve nicel risk" |
| 4.8 Nicel risk analizi | `incidents.py`: `QUANT_RUNS` (`risk_quant_runs`), `quantify`, `simulate`, `_pert`, `_poisson`, `quant_latest`, `quant_summary`, `appetite_tl`, `loss_basis`, `DEFAULT_POLICIES`; `static/ops.js` `RISK_TABS` | K-027, K-066 | "Kayıp olayları ve nicel risk" |
| 4.9 Risk raporlama | `risks.py` `overview`, `residual_cell`, `report_data`, `risk_report`, `seal_report`, `report_content`, `REPORTS` (`risk_reports`); `incidents.py` `quant_summary`; `dashboard.py` `summary`; `insights.py` `health`, `calendar`; `transfer.py` `exporter`, `EXPORT_ORDER`; `static/pages.js` `PAGES.risk`, `PAGES['risk-report']`, `PAGES.home`; gizli müşteri riski: `risks.py` `hidden_risks`, `visible_sql`, `shared_sql`, `require_visible`, `_risk_guard`, `guard_linked`, `_audit_filter`, `crud.row_filter` | K-018, K-027, K-066, K-075 | "Risk Panosu", "Risk raporu", "Gizli müşteri riskleri" |
