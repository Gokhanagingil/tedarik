# 02. Firma ve tedarikçi yönetimi

> Özet: Bu bölüm kurumun çalıştığı tüzel kişilerin (firmaların) ve onlarla kurulan ilişkilerin yönetimini anlatır: organizasyon ana verisi, firma kaydı ve on ilişki türü, tedarikçi sınıflandırması ve yaşam döngüsü, birim–tedarikçi angajmanı ve sorumluluklar, sözleşme referansları ve ilgili kişiler, kaynak sistem eşlemesi ile varsayılan olarak kapalı kaynak bulma ve iş akışı motoru. Temel dayanak firma modelidir (K-044): bir tüzel kişi bir kez kaydedilir; tedarikçi, müşteri, iş ortağı gibi ilişkiler ayrı satırlardır. Tedarikçi–angajman ayrımı K-002, şirket (risk kapsamı) ayrımı K-018, sunucuda kod üretimi K-017, tek içe aktarma hattı K-007 kararına dayanır. İlgili standart maddeleri ISO 9001 md. 8.4, ISO/IEC 27001 Ek A 5.19–5.22 ve ISO/IEC 20000-1 md. 8.3'tür.

## 2.0 Bölüm bağlamı

**Terimler (bu bölümde).**

- **Firma:** tekil tüzel kişi ana kaydı (`tdr_suppliers`). Tablo ve `/api/tdr/suppliers` uç noktası tarihsel adıyla korunur (K-044); ekranda "Firmalar", ayrıntı ekranı "Firma 360".
- **Tedarikçi:** tedarikçi ilişkisi olan firma. "Tedarikçi durumu", "Kritiklik seviyesi" ve "Segment" bu ilişkiye aittir, ancak firma kaydının alanlarıdır.
- **Şirket:** risk, BİA, plan ve CI kapsamı olan kendi şirketimiz veya müşteri (`tdr_companies`, K-018). Müşteri şirketi bir firma kaydına bağlanır.
- **Angajman:** hangi birimin, hangi ürün/hizmeti, hangi tedarikçiden, kimin için ve kimin hesap verebilirliğinde aldığı.
- **Sistem rolü ve kayıt düzeyindeki görev ayrımı:** yetkiyi yalnızca sistem rolü (Yönetici, Tedarikçi Yöneticisi, Birim Kullanıcısı, Denetçi, Görüntüleyici) ve makine kimlikleri belirler (`tedarik/auth.py` `LEVELS`, `Resource.write`). Bu bölümde geçen "İlişki sahibi", "İş sahibi (hesap veren)", sorumluluk kaydındaki "Kişi", birim "Yönetici" alanı ve "Talep eden" kayıt düzeyindeki görevlerdir; serbest metin olarak tutulur, yetki vermez. Görevi taşıyan kişinin yapabileceğini kendi sistem rolü belirler.

| No | Alt süreç | Kısa tanım | Başlıca bağ |
| --- | --- | --- | --- |
| 2.1 | Organizasyon ana verisi | Şirketler, birimler, tedarikçi tipleri, ürün/hizmet kataloğu | 2.2 (müşteri şirketi–firma), 2.4 (birim, katalog), Bölüm 04 (şirket kapsamı) |
| 2.2 | Firma kaydı ve ilişki türleri | Tek tüzel kişi, on ilişki türü, mükerrer kontrolü, şirket bağı, geçiş | Tüm modüllerdeki firma bağı |
| 2.3 | Tedarikçi sınıflandırma ve yaşam döngüsü | Tedarikçi durumu, kritiklik, segment, tipler, tedarikçiye özgü sayımlar | Bölüm 03 (takvim, anket), Bölüm 05 (otomatik kontroller) |
| 2.4 | Angajman ve sorumluluklar | Birim–tedarikçi hizmet ilişkisi, birim kapsamı, RACI | Bölüm 03 (SLA, olay), 04 (risk), 07 (BİA), 08 (süreç) |
| 2.5 | Sözleşme referansları ve iletişim kişileri | Sözleşme künyesi ve bitiş izleme, firma kişileri | Bölüm 05 (otomatik kontrol), 10 (kişisel veri) |
| 2.6 | Kaynak sistem eşlemesi | Harici kimlikler ve içe aktarımda firma eşleştirme | Bölüm 01 (veri aktarımı), MCP |
| 2.7 | Kaynak bulma ve genel iş akışı motoru | İhtiyaç, aday, teklif, onay (kapalı modüller) | 2.4 (angajman), Bölüm 01 (politika) |

Diğer bölümlerle bağ: rol, birim kapsamı, politika parametreleri, aktarım ve pano altyapısı Bölüm 01'dedir. Kritiklik ve "yalnızca tedarikçiler" kümesi Bölüm 03'teki değerlendirme takvimini ve anket hedeflemesini besler. Firma; risk (Bölüm 04), denetim, kanıt ve bulgu (Bölüm 06), BİA tedarikçi bağımlılığı (Bölüm 07), CI ve veri kaynağı (Bölüm 08, 09), KVKK veri işleyeni ve yapay zekâ sağlayıcısı (Bölüm 10) kayıtlarının `supplier_id` bağının hedefidir.

```mermaid
flowchart LR
  subgraph B02["Bölüm 02 Firma ve tedarikçi yönetimi"]
    P21["2.1 Organizasyon ana verisi"]
    P22["2.2 Firma kaydı ve ilişki türleri"]
    P23["2.3 Tedarikçi sınıflandırma ve yaşam döngüsü"]
    P24["2.4 Angajman ve sorumluluklar"]
    P25["2.5 Sözleşme ve ilgili kişiler"]
    P26["2.6 Kaynak sistem eşlemesi"]
    P27["2.7 Kaynak bulma (kapalı)"]
  end
  B01["Bölüm 01: rol, birim kapsamı, politika, aktarım"] --> P21
  SRC["Kaynak sistemler: SAP, CRM, dış kaynak yönetimi (Excel veya CSV)"] --> P26
  MCP["MCP uygulaması (yalnızca okur)"] -.-> P26
  P21 -->|"Şirket, birim, katalog"| P22
  P26 -->|"Yeni veya eşleşen firma"| P22
  P22 -->|"Tedarikçi ilişkisi"| P23
  P23 --> P24
  P22 --> P25
  P27 -.->|"Seçilen tedarikçi, angajman elle"| P24
  P21 -->|"Şirket (risk kapsamı)"| B04["Bölüm 04 Kurumsal risk"]
  P23 -->|"Kritiklik, tedarikçi kümesi"| B03["Bölüm 03 Performans ve anket"]
  P24 -->|"SLA, olay, değerlendirme bağı"| B03
  P23 -->|"Otomatik kontrol verisi"| B05["Bölüm 05 Kontrol ve uyum"]
  P25 -->|"Biten sözleşme kontrolü"| B05
  P24 -->|"Tedarikçi bağımlılığı"| B07["Bölüm 07 İş sürekliliği"]
  P22 -->|"Firma bağı"| B06["Bölüm 06 Denetim"]
  P22 -->|"Veri işleyen, YZ sağlayıcısı"| B10["Bölüm 10 KVKK ve YZ"]
  P24 -->|"Süreç bağı"| B08["Bölüm 08 Süreç ve CMDB"]
```

## 2.1 Organizasyon ana verisi

**Amaç.** Firma, angajman, risk ve kullanıcı kapsamının dayandığı ortak ana veriyi (şirketler, birimler, tedarikçi tipleri, ürün ve hizmet kataloğu) tek yerde ve sunucuda üretilen kodlarla tutmak.

**Kapsam.** Dahil: Şirketler (`tdr_companies`, Kendi şirketimiz / Müşteri), Birimler (`tdr_org_units`), Tedarikçi Tipleri (`tdr_supplier_types`), Ürün ve Hizmetler (`tdr_catalog_items`), `core.default_company` politika parametresi, kurulum ekimi. Hariç: süreç kataloğu ve süreç kategorileri (bkz. Bölüm 08), kullanıcıya birim atanması ve rol yönetimi (bkz. Bölüm 01), müşteri şirketinin firmaya bağlanma kuralları (bkz. 2.2), firmaya tip atanması (bkz. 2.3).

**Dayanak.** ISO 31000 md. 6.3 Kapsam, bağlam ve kriterler (şirket kapsamı); K-002, K-017, K-018, K-044 (md. 5).

**Tetikleyiciler.** Kurulum ve her açılışta çalışan modül ekimi (`core.seed`); Yöneticinin kayıt açması veya düzenlemesi; Aktarım ekranından Birimler, Tedarikçi Tipleri ve Ürün ve Hizmetler içe aktarımı (bkz. Bölüm 01); yeni grup şirketi, müşteri, birim veya satın alınan kalem ihtiyacı.

**Girdiler / çıktılar.** Girdi: kurumun şirket ve müşteri listesi, birim yapısı, tedarikçi tipi listesi, satın alınan ürün ve hizmetler. Çıktı: kodlu ana veri kayıtları (SRK-, BRM-, TIP-, URN-); risk, BİA, CI ve angajman formlarındaki seçim listeleri; Birim Kullanıcısı kapsamının birim tabanı.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
| --- | --- | --- |
| Yönetici | Şirket, birim ve tedarikçi tipi kayıtlarını açar, düzenler, pasifleştirir; `core.default_company` değerini belirler | Şirketler, Birimler, Tedarikçi Tipleri ve Politika Parametreleri yalnızca Yönetici tarafından yazılır (`write="admin"`) |
| Tedarikçi Yöneticisi | Ürün ve hizmet kataloğunu tutar; ana veriyi dosyayla içe aktarır | Ürün ve Hizmetler: yazar (yönetim seviyesi). Şirket, birim, tip: okur (içe aktarım istisnası için bkz. FRM-AN-02) |
| Birim Kullanıcısı | Ana veriyi seçim listesi olarak kullanır | Okur |
| Denetçi, Görüntüleyici | Ana veriyi inceler | Okur |
| MCP anahtarı (makine kimliği) | Ana veriyi entegrasyon için okur | Şirketler, Birimler, Tedarikçi Tipleri, Ürün ve Hizmetler: okur (`machine="r"`); yazamaz |
| Birim yöneticisi (kayıt düzeyi görev) | Birimin sorumlusu olarak kayıtta görünür | Sistem rolü değil; Birimler kaydındaki "Yönetici" alanı serbest metindir, yetki vermez |

### Süreç akışı

```mermaid
flowchart TD
  A["Sistem: kurulumda şirket yoksa Kendi Şirketimiz kaydını, başlangıç tedarikçi tiplerini ve politika önerilerini ekler"] --> B["Yönetici: Kendi Şirketimiz kaydının adını ve VKN bilgisini düzeltir"]
  B --> C["Yönetici: grup şirketlerini ve müşteri şirketlerini Şirketler ekranında açar"]
  C --> D{"Yönetici: şirket türü Müşteri mi?"}
  D -->|"Evet"| E["Sistem: müşteri şirketini firma kaydına bağlar (bkz. 2.2)"]
  D -->|"Hayır"| F["Yönetici: birimleri ve üst birim hiyerarşisini tanımlar"]
  E --> F
  F --> G["Yönetici: tedarikçi tiplerini kurumun listesine göre düzenler veya pasifleştirir"]
  G --> H["Tedarikçi Yöneticisi: ürün ve hizmet kataloğunu tanımlar"]
  H --> I["Yönetici: core.default_company politikasını kendi şirketimizin koduna ayarlar"]
  I --> J["Sistem: ana veriyi angajman, risk, BİA, CI ve kullanıcı birim atamasında seçilebilir kılar"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
| --- | --- | --- | --- |
| 1 | Sistem | Kurulum ekimi | Şirket tablosu boşsa "Kendi Şirketimiz" (Kendi şirketimiz) kaydını açar; sekiz başlangıç tedarikçi tipini adla tekil ekler; varsayılan politikaları yalnızca yoksa ekler |
| 2 | Yönetici | Şirketleri açar ve düzenler | Kodu SRK- önekiyle üretir; türü Kendi şirketimiz / Müşteri ile sınırlar; müşteri şirketinde firma bağını kurar (2.2) |
| 3 | Yönetici | Birimleri ve üst birimi tanımlar | Kodu BRM- önekiyle üretir; üst birim bağında döngü denetlemez |
| 4 | Yönetici | Tedarikçi tiplerini düzenler | Kodu TIP- önekiyle üretir |
| 5 | Tedarikçi Yöneticisi | Ürün ve hizmetleri tanımlar | Kodu URN- önekiyle üretir; türü Ürün / Hizmet ile sınırlar |
| 6 | Yönetici | `core.default_company` değerini ayarlar | Değeri JSON olarak kabul eder; kod için ayrıca doğrulama yapmaz |
| 7 | Tüm roller | Kayıtları pasifleştirir veya kullanır | Silme uç noktası yoktur; kayıt "Aktif" alanıyla kapatılır; her yazma denetim izine düşer |

### İş kuralları

| No | Kural | Uygulama |
| --- | --- | --- |
| FRM-İK-01 | Şirket, birim, tedarikçi tipi ve ürün/hizmet kodu sunucuda üretilir (SRK-, BRM-, TIP-, URN- ve dört haneli sıra); API'den kod gönderilemez, kod sonradan değişmez | Sistem engeller (K-017) |
| FRM-İK-02 | Şirket, birim ve tedarikçi tipi kaydını yalnızca Yönetici yazar; ürün ve hizmeti Tedarikçi Yöneticisi ve Yönetici yazar | Sistem engeller |
| FRM-İK-03 | Şirket türü yalnızca "Kendi şirketimiz" veya "Müşteri"; ürün/hizmet türü yalnızca "Ürün" veya "Hizmet" olabilir | Sistem engeller |
| FRM-İK-04 | Kurulumda hiç şirket yoksa "Kendi Şirketimiz" adlı bir kendi şirketimiz kaydı açılır; adı kurumca değiştirilir | Sistem otomatik yapar |
| FRM-İK-05 | Başlangıç tedarikçi tipleri (Donanım, Yazılım ve Lisans, Bulut Hizmeti, Danışmanlık, Dış Kaynak Personel, Bakım ve Destek, Telekom, Tesis ve Veri Merkezi) adla tekil eklenir; aynı adlı tip varsa yeniden eklenmez | Sistem otomatik yapar |
| FRM-İK-06 | Şirketi seçilmeden açılan kayıtlar (ör. anket sinyalinden veya içe aktarımdan doğan riskler) `core.default_company` kodlu aktif kendi şirketimize bağlanır; kod geçerli değilse ve tek aktif kendi şirketimiz varsa ona, yoksa şirketsiz kalır | Politika parametresi (`core.default_company`, varsayılan `SRK-0001`, Yönetici değiştirir) |
| FRM-İK-07 | Ana veri kaydı silinmez; kullanım dışı kayıt "Aktif" alanı kapatılarak pasifleştirilir | Sistem engeller (silme uç noktası yok, K-009) |
| FRM-İK-08 | Müşteri türündeki şirket bir firma kaydına bağlanır; bir firma tek şirkete bağlanabilir | Sistem otomatik yapar / Sistem engeller (ayrıntı 2.2) |
| FRM-İK-09 | Bir ürün/hizmet birden çok tedarikçiden, birden çok angajmanla alınabilir; katalog tedarikçiye bağlı değildir | Sistem otomatik yapar (veri modeli) |

### Kabuller

- `FRM-KB-01` Şirket (risk kapsamı) ile firma (tüzel kişi ana kaydı) ayrı kayıtlardır; müşteri şirketi ve tedarikçimiz de olan grup şirketi `firm_id` ile firmaya bağlanır (K-018, K-044 md. 5).
- `FRM-KB-02` Birim, Birim Kullanıcısının yazma kapsamının tabanıdır; angajmanın sahibi satın alan birimdir (bkz. 2.4).
- `FRM-KB-03` Başlangıç tedarikçi tipleri öneridir; kurumun gerçek listesiyle değiştirilecektir (DURUM.md, Varsayımlar).
- `FRM-KB-04` Ürün ve hizmet kataloğu tedarikçiden bağımsız ortak listedir; "kimden alınıyor" bilgisi angajmandadır (K-002).

### Varsayımlar

- `FRM-V-01` Tek kiracı vardır; grup şirketleri ve müşteriler aynı kurulumda şirket kaydı olarak tutulur (DURUM.md). Geçersizse: şirketler arası görünürlük ayrımı (satır düzeyi süzme) gerekir; bugün her rol tüm şirketlerin kaydını okur.
- `FRM-V-02` Kurumda kaydı şirketsiz açılabilen süreçler için tek bir "varsayılan" kendi şirketi yeterlidir. Geçersizse: anket sinyalinden ve içe aktarımdan doğan riskler yanlış şirkete bağlanır; kaynak bazında varsayılan şirket gerekir.
- `FRM-V-03` Birim yapısı görece durağandır. Geçersizse: birim değişikliğinde angajman, kullanıcı birim ataması ve bağlı kayıtların kapsamı elle taşınmak zorunda kalır; birim birleştirme/bölme işlemi yoktur.

### İstisnalar ve hata durumları

- Kod alanı gönderilirse: "Bu alanlar sunucu tarafından yazılır: code".
- Yönetici dışındaki bir rol şirket, birim veya tip açmaya çalışırsa: "Bu işlem için yetkiniz yok".
- Geçersiz tür değeri: "kind şunlardan biri olmalı: own, customer" (kod tanımlayıcılarıyla döner).
- Müşteri şirketinde seçilen firma başka şirkete bağlıysa: "firm_id: Bu firma zaten SRK-00nn şirketine bağlı".
- Pasif birim veya ürün/hizmet yeni angajmanda seçilmeye devam eder (bkz. FRM-AN-03); geri dönüş yolu kaydı yeniden "Aktif" yapmaktır.

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
| --- | --- | --- | --- |
| Şirketler (`tdr_companies`) | Risk, BİA, plan, CI ve risk dönemi kapsamı | Kod, Ad, Tür (Kendi şirketimiz / Müşteri), Bağlı olduğu grup şirketi, VKN, Sektör, Ülke, ServiceNow şirket kimliği, Firma kaydı (`firm_id`), Aktif | Değiştirilebilir, silinmez / SRK- |
| Birimler (`tdr_org_units`) | İş birimi hiyerarşisi ve yazma kapsamı | Kod, Ad, Üst birim, Yönetici (serbest metin), Aktif | Değiştirilebilir, silinmez / BRM- |
| Tedarikçi Tipleri (`tdr_supplier_types`) | Firmaların süzme ve raporlama sınıfı | Kod, Ad, Açıklama, Aktif | Değiştirilebilir, silinmez / TIP- |
| Ürün ve Hizmetler (`tdr_catalog_items`) | Satın alınan kalem kataloğu | Kod, Ad, Tür (Ürün / Hizmet), Kategori (serbest metin), Açıklama, Aktif | Değiştirilebilir, silinmez / URN- |
| Politika Parametreleri (`tdr_policies`) | `core.default_company` dahil süreç parametreleri | Parametre, Değer (JSON), Açıklama | Değiştirilebilir / kodsuz (anahtar) |

### Kontroller, izlenebilirlik ve raporlama

- Her ekleme ve güncelleme denetim izine (`audit_log`, CREATE/UPDATE) yazılır; içe aktarımda toplu iz ve satır sonuçları tutulur (bkz. Bölüm 01).
- Rol ve Yetki Matrisi bu kaynakların yazma seviyesini koddan hesaplayarak gösterir (K-035).
- Pano "tedarikçi tipine göre" dağılımı Tedarikçi Tipleri üzerinden sayar.
- `GET /api/tdr/reports/usage` ürün/hizmet bazında tedarikçi, satın alan birim, kullanan birimler, faydalanan ve iş sahibini döner; arayüzde bu raporun ekranı yoktur (bkz. FRM-AN-04).

### Diğer süreçlerle bağ ve entegrasyon

- Şirket; risk, BİA, süreklilik planı, CI ve risk dönemi kayıtlarının kapsamıdır (bkz. Bölüm 04, 07, 08). "ServiceNow şirket kimliği" CMDB senkronunda CI'ı şirkete eşlemek için kullanılır (bkz. Bölüm 08).
- Birim; kullanıcı–birim atamasının (bkz. Bölüm 01), angajmanın (2.4) ve kaynak bulma ihtiyacının (2.7) sahibidir.
- Ürün ve hizmet; angajmanın (2.4) ve iş ihtiyacının (2.7) konusudur.

### Açık noktalar ve öneriler

- `FRM-AN-01` **[Eksik]** Birim ve şirket hiyerarşisinde döngü denetimi yok; bir birim kendi alt biriminin altına bağlanabilir (süreç kategorilerinde bu denetim var). Öneri: üst birim ve üst şirket için aynı döngü kuralı `before_save` kancasıyla eklensin.
- `FRM-AN-02` **[Risk]** Aktarım uç noktaları yalnızca yönetim seviyesini (`authz.require(..., "manage")`) ister, hedef kaynağın yazma yetkisini denetlemez; Tedarikçi Yöneticisi dosyayla Birim ve Tedarikçi Tipi açıp güncelleyebilir, oysa bu kaynaklar formda yalnızca Yöneticiye açıktır. Öneri: içe aktarımda `authz.check(principal, res, "write")` çağrılsın; Aktarım ekranı yalnızca yazılabilir kaynakları listelesin. **Giderildi (2026-12-07):** İçe aktarma hedef kaynağın yazma yetkisini de ister. Aktarım kataloğu yalnızca yazılabilen içe aktarmaları ve okunabilen dışa aktarmaları listeler.
- `FRM-AN-03` **[Eksik]** Pasif birim, pasif ürün/hizmet ve pasif tedarikçi tipi yeni angajman ve tip atamasında seçilebiliyor; sunucu denetlemiyor. Öneri: yeni bağda pasif ana veri reddedilsin, var olan bağ korunsun.
- `FRM-AN-04` **[Eksik]** Ürün/hizmet kullanım raporu yalnızca API'de var. Öneri: Firmalar ve tedarikçiler menüsüne "Ürün/hizmet kullanımı" ekranı ve Excel çıktısı eklensin.
- `FRM-AN-05` **[Eksik]** Ürün/hizmet ve tedarikçi tipi adlarında tekillik yok (yalnızca kurulum ekimi adla tekil); içe aktarım adı doğal anahtar kabul ettiği için çift adlı kayıtta eşleşme belirsizleşir. Öneri: Türkçe harf katlamalı ad tekilliği eklensin.
- `FRM-AN-06` **[Risk]** `core.default_company` değeri için doğrulayıcı yok; yanlış kod girilirse kayıtlar sessizce tek aktif şirkete bağlanır veya şirketsiz kalır. Öneri: değer aktif bir kendi şirketimiz kodu olmalı kuralı `POLICY_RULES`'a eklensin. **Giderildi (2026-12-07):** `core.default_company` boş olabilir; doluysa etkin bir kendi şirketimizin kodu olmalıdır (K-051). Parametrede gösterilen şirket pasifleştirilemez, müşteriye çevrilemez ve kodu değiştirilemez; ileti önce parametrenin başka şirkete alınmasını söyler.

## 2.2 Firma kaydı ve ilişki türleri

**Amaç.** Her tüzel kişiyi bir kez kaydetmek; tedarikçi, müşteri, iş ortağı, belgelendirme kuruluşu gibi ilişkileri aynı firmaya ayrı satırlar olarak bağlamak; böylece bir kurumla ilgili risk, sözleşme, kişi ve geçmişi tek kayıtta toplamak.

**Kapsam.** Dahil: Firmalar (`tdr_suppliers`) ekleme ve düzenleme, Firma İlişkileri (`tdr_firm_relations`), mükerrer kayıt kontrolü, ilişki türü özeti (`relation_kinds`), müşteri şirketi ve grup şirketi bağı (`companies.firm_id`), Firma 360 "İlişkiler" bölümü, K-044 geçişi (göç 6). Hariç: tedarikçi durumu, kritiklik ve segmentin anlamı (bkz. 2.3); dosyayla eşleştirme ayrıntısı (bkz. 2.6); firmaya bağlı risk, denetim, KVKK kayıtları (bkz. Bölüm 04, 06, 10).

**Dayanak.** ISO/IEC 20000-1 md. 8.3.2 İş ilişkisi yönetimi; ISO/IEC 27001 Ek A 5.19 Tedarikçi ilişkilerinde bilgi güvenliği; K-044, K-017, K-018, K-009, K-007.

**Tetikleyiciler.** Tedarikçi Yöneticisinin yeni firma açması veya var olan firmaya ilişki eklemesi; Yöneticinin müşteri veya grup şirketi açması (firma bağı kendiliğinden kurulur); Firmalar içe aktarımı (2.6); K-044 göçünün ilk açılışta bir kez çalışması.

**Girdiler / çıktılar.** Girdi: firma adı, VKN, ülke/şehir, web sitesi, ilişki sahibi, ilişki türleri, açıklama; şirket kaydı. Çıktı: FRM- kodlu firma, her tür için ilişki satırı, sürmekte olan ilişki türleri özeti (liste rozetleri ve "İlişki türü" süzgeci), şirket–firma bağı, denetim izi.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
| --- | --- | --- |
| Tedarikçi Yöneticisi | Firmayı açar, düzenler; ilişki ekler, düzenler, sona erdirir | Firmalar ve Firma İlişkileri: yazar (yönetim seviyesi) |
| Yönetici | Tedarikçi Yöneticisinin işlerine ek olarak şirket kaydı açar ve firmaya bağlar; "Risk kapsamı için şirket kaydı aç" düğmesini kullanır | Tümünü yazar; Şirketler yalnızca Yöneticiye açık |
| Birim Kullanıcısı, Denetçi, Görüntüleyici | Firma 360'ı ve ilişkileri görüntüler | Okur (testle doğrulanmış: ilişki ekleme 403) |
| MCP anahtarı | Firma, ilişki ve şirket kayıtlarını okur | Okur (`machine="r"`); yazamaz |
| İlişki sahibi (kayıt düzeyi görev) | Firma kaydında ve her ilişki satırında ilişkiyi yürüten kişi olarak görünür | Sistem rolü değil; serbest metin, yetki vermez |

### Süreç akışı

Firma açma ve ilişki yönetimi:

```mermaid
flowchart TD
  A["Tedarikçi Yöneticisi: Firmalar ekranında + Yeni Firma formunu açar"] --> B["Tedarikçi Yöneticisi: ad, VKN, ülke, şehir, ilişki sahibi ve en az bir ilişki türü girer"]
  B --> C{"Sistem: VKN başka firmada var mı?"}
  C -->|"Evet"| C1["Sistem: kaydı reddeder (409)"]
  C -->|"Hayır"| D{"Sistem: aynı adla çakışan firma var mı?"}
  D -->|"Evet"| D1["Sistem: var olan firmanın koduyla reddeder"]
  D1 --> E["Tedarikçi Yöneticisi: var olan firmayı açar ve + İlişki ekle der"]
  D -->|"Hayır"| F{"Sistem: Diğer türü seçili ve açıklama boş mu?"}
  F -->|"Evet"| F1["Sistem: açıklama ister"]
  F -->|"Hayır"| G["Sistem: FRM kodu verir ve firmayı kaydeder"]
  G --> H["Sistem: her tür için ilişki satırı açar ve tür özetini günceller"]
  E --> J["Tedarikçi Yöneticisi: tür, ilişki sahibi, başlangıç tarihi ve açıklama girer"]
  J --> K{"Sistem: bu tür firmada zaten var mı?"}
  K -->|"Evet"| K1["Sistem: reddeder, var olan ilişki düzenlenir"]
  K -->|"Hayır"| H
  H --> L["Tedarikçi Yöneticisi: Firma 360 İlişkiler bölümünde ilişkiyi düzenler veya Sona erdi yapar"]
  L --> M["Sistem: bitiş tarihi boşsa bugünü yazar ve tür özetini günceller"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
| --- | --- | --- | --- |
| 1 | Tedarikçi Yöneticisi | + Yeni Firma formunu açar | Formda "İlişki türleri" onay kutuları gelir; Tedarikçi varsayılan işaretlidir; Tedarikçi işaretli değilse Tedarikçi durumu, Kritiklik seviyesi ve Segment alanları gizlenir |
| 2 | Tedarikçi Yöneticisi | Firma bilgilerini ve türleri girer | Arayüz en az bir tür ister ("En az bir ilişki türü seçin"); API'de tür verilmezse Tedarikçi açılır |
| 3 | Sistem | Mükerrer kontrolü | VKN veritabanında tekil; VKN'siz kayıtta aynı ad başka firmada olamaz; VKN'li kayıt yalnızca VKN'si boş aynı adlı firmayla çakışır |
| 4 | Sistem | "Diğer" türü kontrolü | Açıklama boşsa reddeder |
| 5 | Sistem | Kayıt | FRM- kodu üretir; aynı işlem içinde her tür için ilişki satırı açar (başlangıç tarihi bugün, ilişki sahibi firmanın ilişki sahibi, "Diğer" satırının açıklaması firma açıklaması); tür özetini yazar; her ilişki için ayrı denetim izi bırakır |
| 6 | Tedarikçi Yöneticisi | Var olan firmaya + İlişki ekle | Form yalnızca firmada bulunmayan türleri listeler; aynı türden ikinci satırı sunucu da reddeder |
| 7 | Tedarikçi Yöneticisi | İlişkiyi düzenler | Firma ve tür değiştirilemez; tedarikçi ilişkisinde durum alanı formda yoktur (2.3); bitiş tarihi başlangıçtan önce olamaz |
| 8 | Tedarikçi Yöneticisi | İlişkiyi sona erdirir | Durum "Sona erdi" olur, bitiş tarihi boşsa bugün yazılır; tür özetinden ve rozetlerden düşer, Firma 360'ta geçmiş olarak listenin sonunda kalır |

Müşteri şirketi ve grup şirketi bağı:

```mermaid
flowchart TD
  S1["Yönetici: Şirketler ekranında şirket açar"] --> S2{"Yönetici: Firma kaydı seçildi mi?"}
  S2 -->|"Evet"| S3{"Sistem: firma başka şirkete bağlı mı?"}
  S3 -->|"Evet"| S4["Sistem: reddeder"]
  S3 -->|"Hayır"| S5["Sistem: şirketi kaydeder, Müşteri türünde Müşteri, Kendi şirketimiz türünde Grup şirketi ilişkisi ekler"]
  S2 -->|"Hayır"| S6{"Sistem: şirket türü Müşteri mi?"}
  S6 -->|"Hayır"| S7["Sistem: şirketi firmasız kaydeder"]
  S6 -->|"Evet"| S8{"Sistem: aynı VKN ile veya aynı adla tek firma bulundu mu?"}
  S8 -->|"Hayır"| S9["Sistem: firmayı açar, açıklamaya şirket kodunu yazar"]
  S8 -->|"Evet"| S10{"Sistem: bulunan firma başka şirkete bağlı mı?"}
  S10 -->|"Evet"| S11["Sistem: şirketi bağsız bırakır, uyarı vermez"]
  S10 -->|"Hayır"| S12["Sistem: şirketi firmaya bağlar, Müşteri ilişkisi ekler"]
  S9 --> S12
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
| --- | --- | --- | --- |
| 1 | Yönetici | Şirket kaydı açar (veya Firma 360'ta "Risk kapsamı için şirket kaydı aç" der) | Düğme, Müşteri ilişkisi sürüyorsa, bağlı müşteri şirketi yoksa ve kullanıcı şirket yazabiliyorsa görünür; formu firma adı, VKN, ülke ve firma bağıyla doldurur |
| 2 | Sistem | Firma bağlıysa | Firma var mı, başka şirkete bağlı mı denetler; türüne göre Müşteri veya Grup şirketi ilişkisi ekler (yoksa) |
| 3 | Sistem | Firma bağsız müşteri şirketi | Önce VKN eşleşmesi, sonra VKN'si boş aynı adlı tek firma; bulunamazsa firma açar ("Müşteri şirket kaydından (SRK-…) oluşturuldu."); Müşteri ilişkisi ekler |
| 4 | Sistem | Şirket güncellenirse | Firma bağı veya tür değişince yeni türün ilişkisini ekler; eski ilişkiyi sona erdirmez (FRM-AN-11) |

### Durumlar ve geçişler

İlişki satırının "İlişki durumu" alanı. Tedarikçi ilişkisinin durumu türetilir (2.3); aşağıdaki geçişler diğer dokuz tür içindir.

```mermaid
stateDiagram-v2
  state "Aday" as prospect
  state "Sürüyor" as active
  state "Askıda" as suspended
  state "Sona erdi" as ended
  [*] --> active: İlişki eklenir
  prospect --> active
  active --> suspended
  suspended --> active
  prospect --> ended
  active --> ended
  suspended --> ended
  ended --> active: Düzenle ile yeniden başlatma
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
| --- | --- | --- | --- |
| Aday (`prospect`) | İlişki kurulma aşamasında | Tedarikçi Yöneticisi, Yönetici (düzenleme formu veya API) | Arayüzde ekleme formunda durum alanı yoktur; ilişki "Sürüyor" ile açılır, sonradan Aday yapılabilir |
| Sürüyor (`active`) | İlişki geçerli | Aynı | Varsayılan değer; rozet ve süzgeçte görünür |
| Askıda (`suspended`) | İlişki geçici durdurulmuş | Aynı | Rozet ve süzgeçte görünmeye devam eder |
| Sona erdi (`ended`) | İlişki bitti, kayıt geçmiş olarak durur | Aynı | Bitiş tarihi boşsa bugün yazılır; rozet ve süzgeçten düşer. Sistem geçiş sırasını denetlemez: her durumdan her duruma geçilebilir |

### İş kuralları

| No | Kural | Uygulama |
| --- | --- | --- |
| FRM-İK-10 | Bir tüzel kişi bir kez kaydedilir; ilişki türleri aynı firmaya ayrı satır olarak eklenir | Sistem engeller (mükerrer kontrolü, tekil satır) |
| FRM-İK-11 | Yeni firmalar FRM- koduyla açılır; geçişten önce açılmış TED- kodları değişmez | Sistem otomatik yapar (K-017, K-044) |
| FRM-İK-12 | VKN tekildir; boş VKN tekillik dışıdır | Sistem engeller (veritabanı tekilliği, 409) |
| FRM-İK-13 | VKN'siz firmada aynı ad (büyük/küçük harf ve Türkçe karakter farkı gözetilmeden) başka firmada olamaz; VKN'li firma yalnızca VKN'si boş aynı adlı firmayla çakışır; farklı VKN'li aynı adlı iki firma açılabilir. Kural ad veya VKN güncellemesinde de çalışır | Sistem engeller |
| FRM-İK-13a | Yeni firma formunda ad yazılınca, adı noktalama, Türkçe karakter ve yaygın şirket ekleri (A.Ş., Ltd., Şti., San., Tic. …) atılarak aynı olan firmalar "Benzer adlı firma var" uyarısıyla kod ve adla listelenir. Uyarı kaydı engellemez; içe aktarımdaki ad benzerliğiyle aynı işlevdir. Uyarıyı firma açma yetkisi olan kullanıcı oturumu görür; MCP anahtarı kullanamaz (K-060) | Sistem uyarır |
| FRM-İK-14 | İlişki türleri on değerle sınırlıdır: Tedarikçi, Müşteri, İş ortağı, Bayi / distribütör, Danışman, Belgelendirme kuruluşu, Bağımsız denetçi, Düzenleyici / denetleyici kurum, Grup şirketi, Diğer. Dosyadan Türkçe adlar da kabul edilir | Sistem engeller |
| FRM-İK-15 | Yeni firmada tür verilmezse Tedarikçi ilişkisi açılır (eski istemci uyumu); arayüz en az bir tür ister | Sistem otomatik yapar / arayüz engeller |
| FRM-İK-16 | "Diğer" türünde ilişkinin ne olduğu yazılmalıdır (firma açılışında Açıklama, ilişki satırında Açıklama) | Sistem engeller |
| FRM-İK-17 | Bir firmada her türden tek ilişki satırı olur; sona ermiş ilişki yeniden başlatılmak için düzenlenir | Sistem engeller |
| FRM-İK-18 | İlişkinin firması ve türü sonradan değiştirilemez | Sistem engeller |
| FRM-İK-19 | İlişki silinmez; "Sona erdi" yapılır ve bitiş tarihi boşsa bugün yazılır | Sistem engeller / Sistem otomatik yapar (K-009) |
| FRM-İK-20 | Bitiş tarihi başlangıç tarihinden önce olamaz | Sistem engeller |
| FRM-İK-21 | "İlişki türleri" özeti sona ermemiş türlerden sunucuda hesaplanır; firma güncellemesinde API ile yazılamaz, yalnızca yeni firmada başlangıç türlerini taşır | Sistem otomatik yapar / Sistem engeller |
| FRM-İK-22 | Liste "İlişki türü" süzgeci yalnızca sona ermemiş ilişkiye göre süzer | Sistem otomatik yapar |
| FRM-İK-23 | Firma bağsız açılan müşteri şirketi önce aynı VKN'li firmaya, yoksa VKN'si boş aynı adlı tek firmaya bağlanır; bulunamazsa firma açılır ve Müşteri ilişkisi eklenir | Sistem otomatik yapar |
| FRM-İK-24 | Firmaya bağlanan müşteri şirketi Müşteri, kendi şirketimiz Grup şirketi ilişkisini alır (yoksa) | Sistem otomatik yapar |
| FRM-İK-25 | Bir firma yalnızca bir şirkete bağlanabilir; eşleşen firma başka şirkete bağlıysa müşteri şirketi bağsız kalır | Sistem engeller (seçimle bağlamada) / Sistem otomatik yapar (eşleşmede, uyarısız) |
| FRM-İK-26 | Göç 6 (bir kez): ilişkisi olmayan her firmaya tedarikçi durumundan tedarikçi ilişkisi (başlangıç kayıt tarihi, sona ermişte bitiş göç günü, not "Firma modeline geçişte tedarikçi kaydından aktarıldı"); bağsız her müşteri şirketine firma; VKN'si olan kendi şirketimiz eşleşen bağsız firmaya Grup şirketi olarak bağlanır. Veri silinmez, tekrar çalışması sonucu değiştirmez | Sistem otomatik yapar |
| FRM-İK-27 | "Risk kapsamı için şirket kaydı aç" düğmesi yalnızca sürmekte olan Müşteri ilişkisinde, bağlı müşteri şirketi yokken ve şirket yazma yetkisi olan kullanıcıya görünür | Sistem otomatik yapar (arayüz) |

### Kabuller

- `FRM-KB-05` Bir tüzel kişi bir kez kaydedilir; tedarikçi, müşteri ve diğer ilişkiler `tdr_firm_relations` satırlarıdır (K-044 md. 1–2).
- `FRM-KB-06` Firma ana kaydı tarihsel `tdr_suppliers` tablosunda ve `/suppliers` uç noktasında durur; 22 tablonun firma bağı, MCP sözleşmesi ve içe aktarım bu sayede değişmez (K-044 md. 1).
- `FRM-KB-07` Ad benzerliği kaydı kendiliğinden birleştirmez; mükerrer kayıt ret iletisiyle önlenir, birleştirme işlemi yoktur (K-007, K-044 md. 4).
- `FRM-KB-08` Belgelendirme kuruluşu ve dış denetçi, sertifika ve denetim kayıtlarında şimdilik metin alanıdır; firma kaydına bağlanması kullanım geri bildiriminden sonra değerlendirilecektir (K-044, Açık nokta).
- `FRM-KB-09` `Resource.after_insert` kancası API, içe aktarım, demo ve göç yollarının hepsinde aynı işlem içinde çalışır; firmanın ilk ilişkileri buradan açılır (K-044 md. 6).

### Varsayımlar

- `FRM-V-04` VKN tüzel kişiyi tekil tanımlar. Geçersizse: aynı VKN'li şube veya bölüm ayrı firma olarak açılamaz; şube ayrımı için alt kayıt veya ek kimlik gerekir.
- `FRM-V-05` VKN'si olmayan (çoğunlukla yurt dışı) firmalarda ad yazımı tutarlıdır. Geçersizse: "A.Ş." ile "Anonim Şirketi" gibi yazım farkları mükerrer kayıt doğurur; firma kuralı yalnızca harf katlamalı tam ad eşitliğine bakar (içe aktarımdaki ad benzerliği daha geniştir, bkz. 2.6).
- `FRM-V-06` Bir firmayla aynı türden aynı anda tek ilişki yeterlidir. Geçersizse: farklı sahipli veya farklı dönemli paralel ilişkiler (ör. iki ayrı iş ortaklığı) ayrı izlenemez; geçmiş dönemin tarihleri yeniden başlatmada üzerine yazılır.
- `FRM-V-07` Bir tüzel kişi için tek risk kapsamı (şirket) yeterlidir. Geçersizse: aynı müşteri için farklı sözleşme veya hizmet bazında ayrı risk kapsamı açılamaz.

### İstisnalar ve hata durumları

- Aynı ad: "name: Bu adla kayıtlı firma var (FRM-00nn). Aynı firmaysa yeni kayıt açmayın, o firmaya ilişki ekleyin; farklı tüzel kişiyse vergi numarasını girin". VKN'li yeni kayıt VKN'siz aynı adlı firmayla çakıştığında da aynı ileti çıkar; çözüm var olan firmaya VKN girmektir (ileti bunu söylemez).
- VKN çakışması: "Kayıt çakışması veya geçersiz ilişki" (409); çakışan firmanın kodu verilmez.
- Bilinmeyen tür: "Bilinmeyen ilişki türü: …". "Diğer" türünde açıklama yok: "description: 'Diğer' ilişki türünde açıklamaya ilişkinin ne olduğunu yazın" (firma) veya "note: 'Diğer' ilişki türünde ilişkinin ne olduğunu açıklayın" (ilişki).
- Firma güncellemesinde tür özeti gönderilirse: "İlişkiler firmanın İlişkiler bölümünden eklenir veya sona erdirilir".
- Aynı tür ikinci kez: "Bu firmada bu ilişki türü zaten var; var olan ilişkinin durumunu güncelleyin". Arayüzde tüm türler doluysa: "Bu firmada tüm ilişki türleri kayıtlı".
- Firma veya tür değiştirme: "İlişkinin firması ve türü değiştirilemez; ilişkiyi sona erdirip yenisini ekleyin".
- Tarih: "end_date: Bitiş tarihi başlangıçtan önce olamaz".
- Şirket bağı: "firm_id: Bu firma zaten SRK-00nn şirketine bağlı".
- Silme isteği 404 döner (uç nokta yok).
- Uç durum: "Sona erdi" ilişkisi yeniden "Sürüyor" yapılınca eski bitiş tarihi kendiliğinden silinmez (yalnızca tedarikçi ilişkisinde silinir); kullanıcı elle temizlemezse Firma 360 aralığı bitmiş gibi gösterir (FRM-AN-09).
- Uç durum: VKN'siz müşteri şirketi açılırken aynı adlı birden çok firma varsa (farklı VKN'li), eşleşme yapılamaz, yeni firma açma denemesi mükerrer kuralına takılır ve şirket kaydı firma ad iletisiyle reddedilir (FRM-AN-10).

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
| --- | --- | --- | --- |
| Firmalar (`tdr_suppliers`) | Tekil tüzel kişi ana kaydı | Kod, Ad, Vergi kimlik no (VKN) (tekil), Ülke, Şehir, Web sitesi, İlişki sahibi, Açıklama, İlişki türleri (özet, sunucu yazar), tedarikçi alanları (2.3) | Değiştirilebilir, silinmez / FRM- (eski TED-) |
| Firma İlişkileri (`tdr_firm_relations`) | Firma ile kurulan her ilişki | Firma, İlişki türü, İlişki durumu, İlişki sahibi, Başlangıç tarihi, Bitiş tarihi, Açıklama; (firma, tür) tekil | Firma ve tür değişmez; satır silinmez / kodsuz |
| Şirketler (`tdr_companies`) | Risk kapsamı; firmaya bağ | Firma kaydı (`firm_id`), Tür | Değiştirilebilir / SRK- |

### Kontroller, izlenebilirlik ve raporlama

- Firma açılışı (CREATE `suppliers`), her başlangıç ilişkisi (CREATE `firm_relations`), ilişki güncellemesi ve şirket bağıyla açılan firma (`from_company`) denetim izine yazılır. Göç 6 ise kullanıcısız çalışır ve denetim izine değil yalnızca göç kaydına (`tdr_schema_migrations`) düşer.
- Firma 360 özetinde sürmekte olan ilişki yoksa "Sürmekte olan ilişki yok; firma yalnızca geçmiş kayıtlar için tutuluyor." uyarısı çıkar.
- Pano firma toplamını (`firms`) tedarikçi sayısından ayrı verir.
- Rol ve Yetki Matrisi Firma İlişkileri kaynağını yönetim seviyesi olarak gösterir.

### Diğer süreçlerle bağ ve entegrasyon

- Firma; sözleşme, risk, denetim, kanıt, bulgu, denetim evreni, CI, veri kaynağı, kayıp olayı, KVKK veri işleyeni ve yapay zekâ sistemi kayıtlarına her ilişki türünde bağlanabilir (K-044 md. 3). Angajman yalnızca tedarikçi ilişkisi olan firmaya açılır (2.4).
- Firma 360 sekmeleri: Özet (İlişkiler, Kimlik, Kaynak sistem kimlikleri, son 12 ay performans özeti), Angajmanlar, Riskler, Anketler, Sözleşmeler, Kişiler; veri yönetişimi modülü açıkken "Kişisel veri" ve "Yapay zekâ" sekmeleri (bkz. Bölüm 10).
- MCP uygulaması firma, ilişki ve şirket kayıtlarını okur; yazamaz (bkz. Bölüm 01).

### Açık noktalar ve öneriler

- `FRM-AN-07` **[Çelişki]** K-044 ve göç açıklaması "kendi şirketimiz yalnızca vergi numarası eşleşirse bağlanır" der; kod (`match_firm`) VKN eşleşmesi yoksa VKN'si boş aynı adlı tek firmaya da bağlar. Öneri: kendi şirketimiz için yalnızca VKN eşleşmesi kullanılsın veya karar metni koda göre düzeltilsin. **Giderildi (2026-12-07):** Göç artık kendi şirketimizi yalnızca VKN eşleşmesiyle bağlar.
- `FRM-AN-08` **[Çelişki]** Kılavuz "her müşteri şirketi bir firmaya bağlıdır" der; eşleşen firma başka şirkete bağlıysa, şirket sonradan Müşteri türüne çevrilirse veya bağ kaldırılırsa müşteri şirketi bağsız kalır ve sistem uyarmaz. Öneri: bağsız müşteri şirketi GRC sağlık kontrolünde listelensin; eşleşme yapılamadığında kullanıcıya bilgi verilsin. **Giderildi (2026-12-07):** Bağsız müşteri şirketleri GRC Sağlık Kontrolü'nde "Firma kaydına bağlı olmayan müşteri şirketleri" olarak listelenir.
- `FRM-AN-09` **[Eksik]** Sona ermiş ilişki yeniden başlatıldığında eski bitiş tarihi kalır ve başlangıç tarihi önceki dönemi gösterir; dönem geçmişi tutulmaz. Öneri: yeniden başlatmada bitiş tarihi temizlensin; ilişki dönemleri ayrı değiştirilemez geçmiş kaydında tutulsun.
- `FRM-AN-10` **[Risk]** VKN'siz müşteri şirketi, aynı adlı birden çok firma varken açılırsa şirket kaydı firma ad iletisiyle reddedilir; göç 6 sırasında aynı durum göçü durdurabilir. Öneri: eşleşme belirsizse firma açmak yerine şirket bağsız kaydedilsin ve "elle bağlanacak" olarak işaretlensin. **Giderildi (2026-12-07):** Eşleşme belirsizse firma açılmaz; şirket bağsız kaydedilir ve sağlık kontrolünde görünür.
- `FRM-AN-11` **[Eksik]** Şirketin firma bağı değiştirildiğinde veya türü değiştiğinde eski firmadaki Müşteri / Grup şirketi ilişkisi sona erdirilmez; şirket adı ve VKN'si firma kaydıyla eşitlenmez. Öneri: bağ değişiminde eski ilişki için sona erdirme önerisi ve ad/VKN farkı uyarısı.
- `FRM-AN-12` **[Eksik]** VKN biçimi (10 hane VKN / 11 hane TCKN, sayısal) doğrulanmıyor; VKN çakışmasında çakışan firma söylenmiyor. Öneri: biçim denetimi ve "Bu VKN FRM-00nn firmasında kayıtlı" iletisi.
- `FRM-AN-13` **[Risk]** Ad tekilliği denetimi kilitsiz çalışır; aynı VKN'siz adla eşzamanlı iki istek ikisi de kabul edilebilir (VKN'li kayıtta veritabanı tekilliği korur). Öneri: denetim `db.lock("firm-name")` altında yapılsın. **Giderildi (2026-12-07):** Mükerrer firma adı denetimi veritabanı kilidi (`db.lock("firm-name")`) altında yapılır (K-051). PostgreSQL'de eş zamanlı iki kayıt aynı adı açamaz; ikincisi var olan firmanın koduyla reddedilir.
- `FRM-AN-14` **[Eksik]** Yanlışlıkla açılmış mükerrer firmayı birleştirme işlemi yok; bağlı kayıtlar elle taşınmalı. Öneri: Yönetici onaylı, denetim izli "firma birleştir" işlemi (kayıtlar taşınır, eski firma kapanır, kodu korunur).
- `FRM-AN-15` **[Eksik]** Firma İlişkileri ve Şirketler "Tümünü dışa aktar" Excel'inde ve içe aktarılabilir kaynaklarda yok (yalnızca tek kaynak dışa aktarımı ve tür özeti). Öneri: dışa aktarma sırasına `firm_relations` ve `companies` eklensin.

## 2.3 Tedarikçi sınıflandırma ve yaşam döngüsü

**Amaç.** Tedarikçi ilişkisi olan firmanın yaşam döngüsünü (aday → aktif → askıda / çıkış → sona erdi) izlemek; kritiklik, segment ve tiplerle sınıflandırmak; tedarikçiye özgü sayım, takvim ve kontrolleri yalnızca tedarikçilerle sınırlamak.

**Kapsam.** Dahil: Firmalar kaydındaki "Tedarikçi durumu", "Kritiklik seviyesi", "Segment" alanları; tedarikçi ilişkisinin türetilmiş durumu; Tedarikçi Tipleri ataması ("Tipler" düğmesi, `tdr_supplier_type_map`); "yalnızca tedarikçiler" kuralı (`firms.supplier_only`); Firma 360 tedarikçi uyarıları; pano tedarikçi kartları. Hariç: değerlendirme takvimi, performans değerlendirmesi ve anket işleyişi (bkz. Bölüm 03); otomatik kontrollerin işleyişi (bkz. Bölüm 05); tedarikçi riski (bkz. Bölüm 04).

**Dayanak.** ISO 9001 md. 8.4.1 Genel (dış sağlayıcıların değerlendirilmesi, seçimi ve izlenmesi); ISO/IEC 27001 Ek A 5.19 Tedarikçi ilişkilerinde bilgi güvenliği, Ek A 5.22 Tedarikçi hizmetlerinin izlenmesi, gözden geçirilmesi ve değişiklik yönetimi; ISO/IEC 20000-1 md. 8.3.4 Tedarikçi yönetimi; K-044 md. 3, K-002.

**Tetikleyiciler.** Tedarikçi ilişkili firma açılması; Tedarikçi Yöneticisinin durumu, kritikliği veya segmenti değiştirmesi; tip ataması; politika sıklıklarına göre zamanı gelen değerlendirme ve anket (bkz. Bölüm 03).

**Girdiler / çıktılar.** Girdi: tedarikçi durumu, kritiklik seviyesi, segment, tipler, ilişki sahibi. Çıktı: tedarikçi ilişkisinin durumu ve tarihleri, tür özeti, pano sayıları (toplam, duruma ve kritikliğe göre, sahipsiz aktif tedarikçi), değerlendirme/anket takvimi kümesi, otomatik kontrol kümesi, Firma 360 uyarıları.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
| --- | --- | --- |
| Tedarikçi Yöneticisi | Tedarikçi durumunu, kritikliği, segmenti ve tipleri belirler; çıkışı yönetir | Firmalar: yazar (yönetim seviyesi); "Tipler" ataması (`POST /suppliers/{id}/types`) aynı yetkiyle |
| Yönetici | Aynı; kritiklik sıklık politikalarını belirler | Tümünü yazar; Politika Parametreleri yalnızca Yönetici |
| Birim Kullanıcısı, Denetçi, Görüntüleyici | Sınıflandırmayı görüntüler | Okur |
| MCP anahtarı | Tedarikçi durumu ve kritikliği okur (ör. kontrol sorgusu) | Okur |
| İlişki sahibi (kayıt düzeyi görev) | Aktif tedarikçinin sorumlusu; boşsa uyarı ve otomatik kontrol başarısızlığı doğar | Sistem rolü değil; serbest metin |

### Süreç akışı

```mermaid
flowchart TD
  A["Tedarikçi Yöneticisi: firmayı Tedarikçi ilişkisiyle açar veya var olan firmaya Tedarikçi ilişkisi ekler"] --> B["Sistem: tedarikçi ilişkisinin durumunu firmanın tedarikçi durumundan türetir"]
  B --> C["Tedarikçi Yöneticisi: kritiklik seviyesi, segment ve tipleri belirler"]
  C --> D["Sistem: tedarikçiyi pano, takvim, otomatik kontrol ve anket hedefi kümesine alır"]
  D --> E{"Tedarikçi Yöneticisi: tedarikçi durumu değişiyor mu?"}
  E -->|"Hayır"| F["Sistem: aktif tedarikçide ilişki sahibi yoksa ve kritik tedarikçide risk yoksa Firma 360 uyarısı gösterir"]
  E -->|"Evet"| G["Tedarikçi Yöneticisi: Firma 360 Düzenle ile Tedarikçi durumunu seçer"]
  G --> H{"Sistem: yeni durum Sona erdi mi?"}
  H -->|"Evet"| I["Sistem: ilişkiyi Sona erdi yapar, bitiş tarihini yazar, tür özetinden çıkarır"]
  H -->|"Hayır"| J["Sistem: ilişkiyi Aday, Sürüyor veya Askıda yapar, yeniden başlamada bitiş tarihini siler"]
  I --> K["Sistem: firma ve bağlı kayıtlar silinmeden geçmiş olarak kalır"]
  J --> F
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
| --- | --- | --- | --- |
| 1 | Tedarikçi Yöneticisi | Tedarikçi ilişkisi kurar | Yeni ilişkinin durumu firmanın o anki tedarikçi durumundan gelir (varsayılan Aktif → Sürüyor) |
| 2 | Tedarikçi Yöneticisi | Kritiklik (Kritik, Önemli, Standart), segment (Stratejik, Kaldıraç, Darboğaz, Rutin) ve tipleri girer | Değerler seçim listesiyle sınırlıdır; tip ataması listeyi bütünüyle değiştirir ve "MAP" izi bırakır |
| 3 | Sistem | Kümeye alma | Tedarikçi ilişkisi olan firmalar (`supplier_only`) pano, takvim, otomatik kontrol ve "tüm kritik/önemli tedarikçiler" anket hedefine girer; takvim ve kontroller yalnızca Tedarikçi durumu "Aktif" olanları alır |
| 4 | Tedarikçi Yöneticisi | Durum değiştirir | Sistem geçiş sırası, gerekçe veya onay istemez |
| 5 | Sistem | İlişki durumunu türetir | Aday → Aday; Aktif → Sürüyor; Askıda → Askıda; Çıkış sürecinde → Sürüyor; Sona erdi → Sona erdi (bitiş tarihi boşsa bugün); yeniden aktifleşmede bitiş tarihi silinir |
| 6 | Sistem | Arayüz gösterimi | Tedarikçi ilişkisi olmayan firmada bu üç alan listede "—" görünür, Düzenle formunda gizlenir; "Tipler" düğmesi yalnızca tedarikçide görünür |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
  state "Aday" as prospect
  state "Aktif" as active
  state "Askıda" as suspended
  state "Çıkış sürecinde" as offboarding
  state "Sona erdi" as terminated
  [*] --> active: Firma açılır, varsayılan
  [*] --> prospect: Açılışta Aday seçilir
  prospect --> active
  active --> suspended
  suspended --> active
  active --> offboarding
  suspended --> offboarding
  offboarding --> terminated
  terminated --> active: Yeniden başlatma
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
| --- | --- | --- | --- |
| Aday (`prospect`) | Değerlendirme aşamasındaki tedarikçi | Tedarikçi Yöneticisi, Yönetici | İlişki durumu "Aday"; takvim ve otomatik kontrollere girmez |
| Aktif (`active`) | Hizmet alınan tedarikçi | Aynı | Varsayılan; ilişki "Sürüyor"; takvim, sahip kontrolü ve kritik tedarikçi kontrollerine girer |
| Askıda (`suspended`) | Geçici durdurulmuş | Aynı | İlişki "Askıda"; takvim ve "aktif" sayımlarına girmez |
| Çıkış sürecinde (`offboarding`) | Çıkış işlemleri sürüyor | Aynı | İlişki "Sürüyor" kalır (çıkış bitene dek ilişki sürer); takvime girmez |
| Sona erdi (`terminated`) | İlişki bitti | Aynı | İlişki "Sona erdi", bitiş tarihi yazılır; tür özetinden düşer. Diyagramdaki sıra olağan yoldur; sistem her durumdan her duruma geçişe izin verir |

### İş kuralları

| No | Kural | Uygulama |
| --- | --- | --- |
| FRM-İK-28 | Tedarikçi ilişkisinin durumu firmanın tedarikçi durumundan türetilir; ilişki satırında elle değiştirilemez | Sistem engeller / Sistem otomatik yapar (K-044 md. 3) |
| FRM-İK-29 | "Çıkış sürecinde" durumundaki tedarikçinin ilişkisi sürüyor sayılır; "Sona erdi" ilişkiyi bitirir ve bitiş tarihi boşsa bugünü yazar; yeniden aktif yapılınca bitiş tarihi silinir | Sistem otomatik yapar |
| FRM-İK-30 | Tedarikçi durumu, kritiklik ve segment seçim listeleriyle sınırlıdır (5, 3 ve 4 değer) | Sistem engeller |
| FRM-İK-31 | Tedarikçiye özgü sayım ve takvimler (pano toplamları, değerlendirme ve anket takvimi, otomatik kontroller, "tüm kritik tedarikçiler" anket hedefi) yalnızca tedarikçi ilişkisi olan firmaları kapsar | Sistem otomatik yapar (`supplier_only`) |
| FRM-İK-32 | Kritiklik seviyesi değerlendirme ve anket sıklığını belirler | Politika parametresi (`review.cadence_months` Kritik 6 / Önemli 12 / Standart 24 ay; `survey.cadence_months` 12 / 12 / 24 ay; `schedule.warning_days` 30 gün; bkz. Bölüm 03) |
| FRM-İK-33 | Aktif tedarikçide ilişki sahibi boşsa Firma 360 "İlişki sahibi atanmamış." uyarısı verir, pano sahipsiz sayısını artırır, "Aktif tedarikçilerin ilişki sahibi var" otomatik kontrolü başarısız olur | Sistem uyarır / işaretler |
| FRM-İK-33a | Tedarikçi ilişkisinin sahibi ile firmanın "İlişki sahibi" tek değerdir: firma alanı değişince tedarikçi ilişkisi satırı, tedarikçi ilişkisi satırının sahibi değişince firma alanı aynı işlemde güncellenir ve iki değişiklik de denetim izine yazılır. Sahipsiz açılan tedarikçi ilişkisi firmanın sahibini alır. Diğer ilişki türlerinin (müşteri, iş ortağı…) sahibi ayrıdır. Eski kayıtlar göç 8'de firma alanına eşitlenmiştir (K-060) | Sistem otomatik yapar |
| FRM-İK-34 | Kritik tedarikçide kayıtlı risk yoksa Firma 360 "Kritik tedarikçi için kayıtlı risk yok." uyarısı verir (risk modülü açıkken) | Sistem uyarır / işaretler |
| FRM-İK-35 | Tedarikçi tipi ataması listeyi bütünüyle değiştirir; bir firma birden çok tipe girebilir | Sistem otomatik yapar |
| FRM-İK-36 | Tedarikçi durumu değişikliği için gerekçe, onay veya ön koşul (ör. risk değerlendirmesi, sözleşme) aranmaz | Prosedürel |
| FRM-İK-37 | Segment yalnızca sınıflandırma ve süzme içindir; hiçbir hesap veya kural segmenti kullanmaz | Prosedürel |

### Kabuller

- `FRM-KB-10` Tedarikçi durumu, kritiklik ve segment tedarikçi ilişkisinin özelliğidir ancak firma kaydında kalır; böylece 30'dan fazla sorgu ve var olan ekranlar değişmez (K-044 md. 3).
- `FRM-KB-11` Tedarikçi yaşam döngüsü bir iş akışı makinesiyle değil serbest seçimli durum alanıyla yönetilir; geçiş disiplini kullanıcıya bırakılmıştır (kodda geçiş tablosu yok).
- `FRM-KB-12` Tedarikçi riski ayrı kayıt değildir; tedarikçi bağı olan kurumsal risktir (K-015, K-018; bkz. Bölüm 04).

### Varsayımlar

- `FRM-V-08` Kritiklik seviyesini Tedarikçi Yöneticisi kurum ölçütlerine göre doğru belirler. Geçersizse: değerlendirme ve anket sıklığı, kritik tedarikçi kontrolleri ve "tüm kritik tedarikçiler" anket hedefi yanlış kümeye uygulanır; kritiklik için kayıtlı ölçüt veya gerekçe yoktur.
- `FRM-V-09` Tedarikçi ilişkisi sonradan eklenen firmanın (ör. önce müşteri olan) gizli tedarikçi alanları varsayılan değerdedir (Aktif, Standart). Geçersizse: yeni tedarikçi Aday yerine Aktif başlar ve değerlendirme takvimi firma açılış tarihinden hesaplandığı için hemen gecikmiş görünebilir (FRM-AN-17).
- `FRM-V-10` Tedarikçi sona erdiğinde açık angajman, sözleşme ve SLA'lar kullanıcı tarafından ayrıca kapatılır. Geçersizse: sona ermiş tedarikçiye ait "Aktif" angajman ve sözleşmeler pano, takvim ve sözleşme kontrollerinde kalmaya devam eder.

### İstisnalar ve hata durumları

- Tedarikçi ilişkisinde durum değiştirilmeye çalışılırsa: "Tedarikçi ilişkisinin durumu firmanın tedarikçi durumundan gelir (firma → Düzenle → Tedarikçi durumu)".
- Geçersiz değer: "status şunlardan biri olmalı: prospect, active, suspended, offboarding, terminated" (benzeri tier, segment).
- Uç durum: tedarikçi ilişkisi olmayan firmada da tedarikçi durumu, kritiklik ve segment API ile yazılabilir; arayüz bunları gizler (FRM-AN-16).
- Uç durum: "Sona erdi" durumundaki firmaya yeni tedarikçi ilişkisi eklenirse ilişki hemen "Sona erdi" olarak açılır.

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
| --- | --- | --- | --- |
| Firmalar (`tdr_suppliers`) | Tedarikçi yaşam döngüsü ve sınıfı | Tedarikçi durumu (Aday, Aktif, Askıda, Çıkış sürecinde, Sona erdi), Kritiklik seviyesi (Kritik, Önemli, Standart), Segment (Stratejik, Kaldıraç, Darboğaz, Rutin), İlişki sahibi | Değiştirilebilir / FRM- |
| Firma İlişkileri (`tdr_firm_relations`), tür Tedarikçi | Tedarikçi ilişkisinin türetilmiş durumu ve tarihleri | İlişki durumu, Başlangıç, Bitiş | Durum sunucuda türetilir / kodsuz |
| Tedarikçi-Tip Eşlemesi (`tdr_supplier_type_map`) | Firma–tip çoktan çoğa bağı | Firma, Tip; (firma, tip) tekil | API'de doğrudan yazılmaz; atama uç noktasıyla bütün liste değişir / kodsuz |

### Kontroller, izlenebilirlik ve raporlama

- Durum, kritiklik ve segment değişiklikleri firma güncellemesi olarak denetim izine yazılır; türetilen ilişki durumu doğrudan SQL ile güncellenir, ilişki satırı için ayrı iz oluşmaz (değişiklik firma izinden izlenir).
- Pano (`/dashboard/summary`): tedarikçi toplamı, duruma ve kritikliğe göre dağılım, sahipsiz aktif tedarikçi, firma toplamı; tipe göre dağılım (tip eşlemesinden, tedarikçi süzgeci olmadan).
- Otomatik kontroller (bkz. Bölüm 05): "Aktif tedarikçilerin ilişki sahibi var", "Kritik tedarikçi değerlendirmeleri zamanında", "Kritik tedarikçiler periyodik ankete konu" yalnızca tedarikçi ilişkili ve Aktif firmaları sayar.
- Değerlendirme takvimi ve GRC takvimindeki "Tedarikçi değerlendirmesi" olayları kritikliğe göre hesaplanır (bkz. Bölüm 03).
- Liste süzgeçleri: İlişki türü, Kritiklik seviyesi, Tedarikçi durumu, Segment, Tedarikçi tipi.

### Diğer süreçlerle bağ ve entegrasyon

- Kritiklik ve "yalnızca tedarikçiler" kümesi Bölüm 03'ün değerlendirme takvimi ve anket hedeflemesine girdi verir.
- Firma 360 "Son 12 ay" bölümü (SLA başarısı, değerlendirme puanı) yalnızca tedarikçide gösterilir (bkz. Bölüm 03).
- Tedarikçi bağlı riskler Firma 360 "Riskler" sekmesinde görünür (bkz. Bölüm 04).

### Açık noktalar ve öneriler

- `FRM-AN-16` **[Eksik]** Tedarikçiye ait alanlar (`SUPPLIER_ONLY_FIELDS`) kodda tanımlı ama kullanılmıyor; tedarikçi ilişkisi olmayan firmaya API veya içe aktarımla kritiklik/durum yazılabiliyor ve tipe göre pano dağılımı bu firmaları da sayıyor. Öneri: tedarikçi ilişkisi yoksa bu alanların değiştirilmesi reddedilsin; tip dağılımı `supplier_only` ile süzülsün. **Giderildi (2026-12-07):** Tedarikçi durumu, kritiklik ve segment yalnızca tedarikçi ilişkisi olan firmada yazılır (eklemede atılır, güncellemede 400).
- `FRM-AN-17` **[Risk]** Var olan firmaya sonradan eklenen tedarikçi ilişkisi firmanın gizli varsayılanlarını (Aktif, Standart) devralır ve değerlendirme takvimi firma açılış tarihinden hesaplanır. Öneri: tedarikçi ilişkisi eklenirken tedarikçi durumu ve kritiklik formda zorunlu sorulsun; takvim tabanı ilişkinin başlangıç tarihi olsun. **Giderildi (2026-12-07):** Sonradan eklenen tedarikçi ilişkisi Aday veya Sürüyor başlar; arayüz kritiklik ve segmenti sorar; takvim ilişki başlangıcından sayar.
- `FRM-AN-18` **[Eksik]** Yaşam döngüsünde geçiş kuralı, gerekçe ve onay yok (ör. Aday → Aktif için risk değerlendirmesi, sözleşme veya veri işleme sözleşmesi ön koşulu; Sona erdi için gerekçe). Öneri: durum değişimi iş akışı korumasıyla (K-006) tanımlansın; ön koşullar `policies` tablosundan okunsun (ISO/IEC 27001 Ek A 5.19, 5.20).
- `FRM-AN-19` **[Eksik]** Çıkış (Çıkış sürecinde / Sona erdi) için görev listesi yok: açık angajman, sözleşme, SLA, erişim ve veri iadesi denetlenmiyor; sona eren tedarikçinin "Aktif" angajman ve sözleşmeleri kalır. Öneri: çıkış kontrol listesi ve sona erdirmede açık bağlı kayıtlar için uyarı.
- `FRM-AN-20` **[Eksik]** Kritiklik seviyesinin dayanağı (ölçüt, puan, gerekçe, son belirleme tarihi) tutulmuyor; angajman kritikliğiyle (4 seviye) tutarlılık denetlenmiyor (ör. kritik angajmanı olan Standart tedarikçi). Öneri: kritiklik ölçütleri yönetici tanımlı veri olsun; uyumsuzluk Firma 360'ta uyarı versin.
- `FRM-AN-21` **[Çelişki]** Kılavuz kritikliğin risk gözden geçirme sıklığını da belirlediğini söyler; kodda risk gözden geçirme tarihi kritikliğe bağlı değildir (yalnızca değerlendirme ve anket sıklığı). Kılavuz ayrıca son durumu "sonlandırıldı" diye anar, ekrandaki ad "Sona erdi"dir. Öneri: kılavuz düzeltilsin veya risk gözden geçirme sıklığı kritikliğe bağlansın. **Giderildi (2026-12-07):** Kılavuz 20 ve 11 düzeltildi (risk gözden geçirme sıklığı cümlesi kaldırıldı, "Sona erdi" adı kullanıldı).
- `FRM-AN-22` **[Çelişki]** Aynı sorumluluk üç yerde tutulur: firma "İlişki sahibi", her ilişki satırının "İlişki sahibi" ve Sorumluluklar kaydındaki "İlişki sahibi" rolü; pano ve otomatik kontrol yalnızca firma alanına bakar, firma sahibi değişince ilişki satırına yansımaz. Öneri: tedarikçi ilişkisinin sahibi tek kaynaktan gelsin (firma alanı ile tedarikçi ilişkisi satırı eşitlensin) ve kişi alanları kullanıcı kaydına bağlansın. **Giderildi (2026-12-08):** Tedarikçi ilişkisinin sahibi ile firmanın "İlişki sahibi" tek değerdir: biri değişince diğeri aynı işlemde değişir ve iz yazılır; sahipsiz eklenen tedarikçi ilişkisi firmanın sahibini alır; göç 8 eski farkları firma alanına göre eşitledi. Sorumluluklar kaydındaki "İlişki sahibi" rolü RACI bilgisi olarak kalır (FRM-İK-33a, K-060 md. 5). Test: `tests/test_bolum01_05_celiski.py` (IliskiSahibi).

## 2.4 Angajman ve sorumluluklar

**Amaç.** Hangi birimin, hangi ürün/hizmeti, hangi tedarikçiden, şirket içi kullanım için mi müşteri için mi, kimin hesap verebilirliğinde aldığını kaydetmek; SLA, olay, risk ve BİA bağımlılığını bu kayda bağlamak; tedarikçi ve angajman düzeyinde sorumlulukları (RACI) tutmak.

**Kapsam.** Dahil: Angajmanlar (`tdr_engagements`), Angajmanı Kullanan Birimler (`tdr_engagement_users`), Sorumluluklar (`tdr_responsibilities`), birim kapsamı (`engagement_units`, `supplier_units`, `engagement_or_supplier`). Hariç: SLA tanımı ve ölçümü, performans olayı ve değerlendirmesi (bkz. Bölüm 03); angajmana bağlı risk (bkz. Bölüm 04); BİA tedarikçi bağımlılığı (bkz. Bölüm 07); süreç kaydı (bkz. Bölüm 08).

**Dayanak.** ISO/IEC 20000-1 md. 8.3.4 Tedarikçi yönetimi, md. 8.3.3 Hizmet seviyesi yönetimi (angajmanın SLA tabanı olması); ISO 9001 md. 8.4.2 Kontrolün türü ve kapsamı; K-002, K-044 md. 3, K-017.

**Tetikleyiciler.** Bir birimin tedarikçiden yeni ürün/hizmet almaya başlaması; Firma 360 "Angajmanlar" sekmesinde "+ Angajman ekle"; Angajmanlar içe aktarımı; sorumlu kişi değişikliği.

**Girdiler / çıktılar.** Girdi: tedarikçi, ürün/hizmet, satın alan birim, faydalanan (Şirket içi / Müşteri), müşteri adı ve şirketi, süreç, iş sahibi, kritiklik, durum, tarihler; kullanan diğer birimler; sorumluluk rolü, RACI, kişi. Çıktı: ANG- kodlu angajman; Birim Kullanıcısı kapsamı; kullanım raporu; pano angajman kartları; SLA, olay, risk ve BİA bağ noktası.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
| --- | --- | --- |
| Birim Kullanıcısı | Kendi biriminin angajmanını açar ve günceller; kullanan birimleri ve sorumlulukları girer | Angajmanlar, Sorumluluklar: yazar, yalnızca kendi birimi kapsamında (`scope`); kullanan birim listesi aynı kapsamla |
| Tedarikçi Yöneticisi | Tüm birimlerin angajmanlarını ve sorumluluklarını yönetir | Yazar (birim sınırı yok) |
| Yönetici | Aynı | Yazar |
| Denetçi, Görüntüleyici | İnceler | Okur |
| MCP anahtarı | Angajmanları okur (SLA ölçüm eşlemesi için) | Angajmanlar: okur; Sorumluluklar: erişemez |
| İş sahibi (hesap veren) (kayıt düzeyi görev) | Angajmandan hesap veren kişi | Sistem rolü değil; serbest metin |
| Sorumluluk kaydındaki kişi (kayıt düzeyi görev) | İlişki sahibi, sözleşme sahibi, hizmet sahibi, teknik sahip, bilgi güvenliği, finans, hukuk, diğer; RACI harfiyle | Sistem rolü değil; serbest metin |

### Süreç akışı

```mermaid
flowchart TD
  A["Birim Kullanıcısı: Firma 360 Angajmanlar sekmesinde + Angajman ekle der"] --> B["Birim Kullanıcısı: ürün/hizmet, birim, faydalanan, iş sahibi, kritiklik ve tarihleri girer"]
  B --> C{"Sistem: firmanın tedarikçi ilişkisi var mı?"}
  C -->|"Hayır"| C1["Sistem: reddeder, önce tedarikçi ilişkisi eklenmeli"]
  C -->|"Evet"| D{"Sistem: faydalanan Müşteri ve müşteri adı boş mu?"}
  D -->|"Evet"| D1["Sistem: müşteri adını ister"]
  D -->|"Hayır"| E{"Sistem: birim kullanıcının kendi birimi mi?"}
  E -->|"Hayır"| E1["Sistem: reddeder (Birim Kullanıcısı için)"]
  E -->|"Evet"| F["Sistem: ANG kodu verir, angajmanı kaydeder"]
  F --> G["Birim Kullanıcısı: kullanan diğer birimleri seçer"]
  G --> H["Birim Kullanıcısı: tedarikçi veya angajman düzeyinde sorumluluk ve RACI girer"]
  H --> I{"Sistem: sorumluluk yalnızca birine mi bağlı?"}
  I -->|"Hayır"| I1["Sistem: reddeder"]
  I -->|"Evet"| J["Sistem: kaydeder, angajman SLA, olay, risk ve BİA kayıtlarına bağlanabilir hale gelir"]
  J --> K["Birim Kullanıcısı: hizmet biterken durumu Sona eriyor ve Sona erdi yapar"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
| --- | --- | --- | --- |
| 1 | Birim Kullanıcısı / Tedarikçi Yöneticisi | Angajman formunu açar | Tedarikçi seçicisi yalnızca tedarikçi ilişkili firmaları listeler (arayüz) |
| 2 | Aynı | Alanları girer | Tedarikçi, Ürün / hizmet ve Birim zorunlu; Faydalanan varsayılan "Şirket içi", Kritiklik "Orta", Durum "Aktif" |
| 3 | Sistem | Tedarikçi kuralı | Açılışta veya tedarikçi değiştirildiğinde firmanın tedarikçi ilişkisi aranır (durumuna bakılmaz) |
| 4 | Sistem | Müşteri kuralı | Faydalanan "Müşteri" ise Müşteri adı zorunlu; "Müşteri şirket" bağı isteğe bağlıdır |
| 5 | Sistem | Birim kapsamı | Birim Kullanıcısı yalnızca kendi birimini seçebilir; güncellemede hem eski hem yeni birim kendi birimi olmalı |
| 6 | Birim Kullanıcısı | Kullanan diğer birimleri seçer | Liste bütünüyle değişir (satın alan birim listede gösterilmez); kullanan birimlere yazma kapsamı vermez; "MAP" izi |
| 7 | Birim Kullanıcısı | Sorumluluk ekler | Sorumluluk ya firmaya ya angajmana bağlanır; firma düzeyinde kayıt, kullanıcının biriminin o firmayla angajmanı varsa yazılabilir |
| 8 | Birim Kullanıcısı | Durumu günceller | Planlandı, Aktif, Sona eriyor, Sona erdi arasında serbest seçim |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
  state "Planlandı" as planned
  state "Aktif" as active
  state "Sona eriyor" as ending
  state "Sona erdi" as ended
  [*] --> active: Varsayılan
  [*] --> planned
  planned --> active
  active --> ending
  ending --> ended
  active --> ended
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
| --- | --- | --- | --- |
| Planlandı (`planned`) | Hizmet henüz başlamadı | Birim Kullanıcısı (kendi birimi), Tedarikçi Yöneticisi, Yönetici | Koşul yok |
| Aktif (`active`) | Hizmet alınıyor | Aynı | Varsayılan; pano "iş sahibi olmayan aktif angajman" sayımına girer |
| Sona eriyor (`ending`) | Çıkış veya bitiş sürecinde | Aynı | Koşul yok |
| Sona erdi (`ended`) | Hizmet bitti; kayıt geçmiş olarak durur | Aynı | Koşul yok; bitiş tarihi zorunlu değil. Sistem geçiş sırasını denetlemez |

### İş kuralları

| No | Kural | Uygulama |
| --- | --- | --- |
| FRM-İK-38 | Angajman yalnızca tedarikçi ilişkisi olan firmaya açılır (açılışta ve tedarikçi değiştirildiğinde). Aynı kural performans olayı ve değerlendirmesi, anket hedefi, BİA tedarikçi bağımlılığı, aday tedarikçi ve teklifte de uygulanır (2026-12-07) | Sistem engeller (K-044 md. 3, `firms.require_supplier`) |
| FRM-İK-39 | Angajman kodu ANG- önekiyle sunucuda üretilir | Sistem otomatik yapar (K-017) |
| FRM-İK-40 | Tedarikçi, Ürün / hizmet ve Birim (satın alan birim) zorunludur | Sistem engeller |
| FRM-İK-41 | Faydalanan "Müşteri" ise Müşteri adı zorunludur | Sistem engeller |
| FRM-İK-42 | Birim Kullanıcısı yalnızca satın alan birimi kendi birimi olan angajmanı açar, günceller ve kullanan birim listesini değiştirir; angajmanı başka birime taşıyamaz | Sistem engeller (`ENGAGEMENTS.scope`) |
| FRM-İK-43 | Angajmana bağlı olmayan tedarikçi düzeyindeki kayıtlar (sorumluluk; Bölüm 03 ve 04'teki olay, değerlendirme, risk) Birim Kullanıcısının biriminin o tedarikçiyle angajmanı varsa yazılabilir | Sistem engeller (`supplier_units`) |
| FRM-İK-44 | Kullanan diğer birimler listesi her kayıtta bütünüyle değiştirilir; kullanan birimler yazma kapsamı kazanmaz | Sistem otomatik yapar |
| FRM-İK-45 | Sorumluluk ya firmaya ya angajmana bağlanır, ikisine birden veya hiçbirine bağlanamaz | Sistem engeller |
| FRM-İK-46 | Sorumluluk rolü (İlişki sahibi, Sözleşme sahibi, Hizmet sahibi, Teknik sahip, Bilgi güvenliği, Finans, Hukuk, Diğer) ve RACI (Sorumlu (R), Hesap veren (A), Danışılan (C), Bilgilendirilen (I)) seçim listesidir; RACI varsayılanı R | Sistem engeller |
| FRM-İK-47 | Angajman kritikliği (Kritik, Yüksek, Orta, Düşük) tedarikçi kritikliğinden bağımsız girilir | Prosedürel |
| FRM-İK-48 | Angajman ve sorumluluk silinmez; angajman "Sona erdi" ile kapatılır | Sistem engeller (K-009) |

### Kabuller

- `FRM-KB-13` Tedarikçi ile angajman ayrı kayıtlardır; birim, ürün/hizmet, faydalanan ve hesap veren angajmandadır (K-002).
- `FRM-KB-14` Angajmanın sahibi satın alan birimdir; birim kapsamı yalnızca bu alandan hesaplanır, kullanan birimler raporlama içindir.
- `FRM-KB-15` Angajman kuralı yalnızca tedarikçi ilişkisinin varlığına bakar; ilişkinin durumu (ör. Sona erdi) yeni angajmanı engellemez (kodda durum koşulu yok).

### Varsayımlar

- `FRM-V-11` Her angajmanın tek satın alan birimi vardır. Geçersizse: ortak satın alınan hizmetlerde yalnızca bir birim yazabilir; diğer birimler kayıtlarını güncelleyemez.
- `FRM-V-12` Müşteriye sunulan hizmette müşteri adı serbest metinle yeterince tanımlanır. Geçersizse: aynı müşteri farklı yazımlarla girilir; "müşteriye sunulan hizmetler" raporu müşteri şirketi (risk kapsamı) ile tutarlı birleşmez.
- `FRM-V-13` İş sahibi ve sorumluluk kişisi alanlarına kullanıcı adı yazılır. Geçersizse: İşlerim, bildirim ve sahip eşleşmesi yapılamaz (bu alanlar kullanıcı kaydına bağlı değildir).

### İstisnalar ve hata durumları

- Tedarikçi ilişkisi yok: "supplier_id: Angajman yalnızca tedarikçi ilişkisi olan firmaya açılır; önce firmaya tedarikçi ilişkisi ekleyin".
- Müşteri adı eksik: "Müşteriye sunulan hizmette customer_name zorunludur" (iletide alan kodu geçer).
- Başka birimin angajmanı: "Yalnızca kendi biriminizin kayıtlarını değiştirebilirsiniz".
- Sorumluluk bağı: "Sorumluluk ya tedarikçiye ya da angajmana bağlanır (yalnızca biri)".
- Kullanan birim listesi tamsayı listesi değilse: "org_unit_ids tamsayı listesi olmalı".
- Uç durum: Firma 360'ta "+ Sorumluluk" düğmesi Birim Kullanıcısına görünür; biriminin o firmayla angajmanı yoksa kayıt birim kapsamı iletisiyle reddedilir.

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
| --- | --- | --- | --- |
| Angajmanlar (`tdr_engagements`) | Birim–tedarikçi–ürün/hizmet ilişkisi | Tedarikçi, Ürün / hizmet, Birim, Faydalanan, Müşteri adı, Müşteri şirket, Süreç, İş sahibi (hesap veren), Kritiklik, Durum, Başlangıç/Bitiş tarihi, Açıklama | Değiştirilebilir, silinmez / ANG- |
| Angajmanı Kullanan Birimler (`tdr_engagement_users`) | Satın alan dışındaki kullanıcı birimler | Angajman, Birim; tekil çift | Liste bütünüyle değiştirilir (önceki satırlar silinir) / kodsuz |
| Sorumluluklar (`tdr_responsibilities`) | Tedarikçi veya angajman düzeyinde RACI | Firma veya Angajman, Rol, RACI, Kişi, Birim | Değiştirilebilir, silinmez / kodsuz |

### Kontroller, izlenebilirlik ve raporlama

- Angajman ve sorumluluk yazmaları CREATE/UPDATE, kullanan birim değişikliği "MAP" (yeni liste) olarak denetim izine düşer.
- Pano: faydalanana göre, birime göre angajman sayısı; iş sahibi olmayan aktif angajman sayısı.
- `GET /api/tdr/reports/usage` ürün/hizmet–tedarikçi–birim–kullanan birimler–faydalanan raporu (arayüz ekranı yok, FRM-AN-04).
- "Biten sözleşmelerin sorumlusu belli" otomatik kontrolü sözleşmenin angajmanındaki iş sahibine, yoksa firmanın ilişki sahibine bakar (bkz. 2.5, Bölüm 05).
- Süreç ekranı, bağlı angajmanları ve süreçteki tedarikçi sayısını gösterir (bkz. Bölüm 08).

### Diğer süreçlerle bağ ve entegrasyon

- Angajman; SLA tanımı, performans olayı, risk, sözleşme ve BİA tedarikçi bağımlılığı kayıtlarının bağ noktasıdır (bkz. Bölüm 03, 04, 07). Angajman ekranında bu kayıtlar ilgili listeler olarak görünür.
- Anket kampanyası "angajman" konulu olabilir; kritiklik süzgeci tedarikçi kritikliğinden alınır (bkz. Bölüm 03).
- MCP uygulaması angajmanı okuyarak SLA ölçümü ve performans olayı gönderir (bkz. Bölüm 01, 03).

### Açık noktalar ve öneriler

- `FRM-AN-23` **[Eksik]** Angajmanda bitiş tarihinin başlangıçtan sonra olması, "Sona erdi" durumunda bitiş tarihi ve tarih geçtiğinde durumun güncellenmesi denetlenmiyor. Öneri: tarih kuralı `before_save`'e eklensin; süresi geçen aktif angajman GRC sağlık kontrolünde listelensin.
- `FRM-AN-24` **[Eksik]** "Müşteri şirket" bağı isteğe bağlı, türü (Müşteri) denetlenmiyor ve müşteri adıyla ilişkilendirilmiyor; K-044'ün "aynı kurum iki kez girilmez" hedefi angajmanda serbest metinle delinir. Ret iletisi alan kodunu (`customer_name`) içerir. Öneri: faydalanan Müşteri ise müşteri şirketi zorunlu olsun ve yalnızca Müşteri türü seçilsin; müşteri adı şirketten doldurulsun; ileti "Müşteri adı" etiketini kullansın.
- `FRM-AN-25` **[Risk]** Tedarikçi ilişkisi sona ermiş (Sona erdi) firmaya yeni angajman açılabiliyor; kural yalnızca ilişkinin varlığına bakıyor. Öneri: yeni angajman için tedarikçi durumunun Aday, Aktif veya Askıda olması şartı politikaya bağlansın. **Giderildi (2026-12-07):** Yeni angajman veya tedarikçisi değiştirilen angajman yalnızca tedarikçi durumu `engagement.supplier_statuses` parametresinde olan firmaya açılır; varsayılan Aday, Aktif ve Askıda (K-051). Çıkış sürecinde veya sona ermiş tedarikçide ileti durumu ve parametreyi gösterir. Var olan angajmanın diğer alanları düzenlenebilir; çıkışta angajman kapatılabilir.
- `FRM-AN-26` **[Eksik]** Kullanan birim değişikliğinde önceki liste denetim izine yazılmıyor (yalnızca yeni liste); kim hangi birimi çıkardı ancak ardışık izlerden çıkarılabiliyor. Öneri: izde önceki ve yeni liste birlikte tutulsun.
- `FRM-AN-27` **[Eksik]** İş sahibi ve sorumluluk kişisi kullanıcı kaydına bağlı değil; İşlerim'de angajman veya sorumluluk görevi yok. Öneri: kişi alanları kullanıcı seçicisiyle doldurulsun; sahibin angajman gözden geçirmesi İşlerim'e düşsün. **Giderildi (2026-12-07):** İş sahibi ve sorumluluk kişisi kullanıcı seçimiyle doldurulur (K-050). Angajmana sonraki gözden geçirme tarihi eklendi; tarih kritikliğe göre verilir (`engagement.review_months`: kritik 6, yüksek ve orta 12, düşük 24 ay). Tarihe 30 gün kala veya bitişe 60 gün kala angajman, iş sahibinin ve RACI "A" kişisinin İşlerim listesine düşer. **Gözden geçirdim** düğmesi son gözden geçirmeyi ve gözden geçireni kaydeder, sonraki tarihi ileri alır ve açıklamayı denetim izine yazar. Sahip dışında Tedarikçi Yöneticisi veya Yönetici kaydedebilir; bu durumda açıklama zorunludur.
- `FRM-AN-28` **[Çelişki]** Kılavuz angajman, SLA, performans değerlendirmesi ve anketin yalnızca tedarikçi ilişkisi olan firmada açıldığını söyler; sunucu bu kuralı yalnızca angajmanda (dolayısıyla angajmana bağlı SLA'da) uygular. Performans olayı ve değerlendirmesi, açık firma listesiyle anket hedefi, BİA tedarikçi bağımlılığı, aday ve teklif kayıtlarında kısıt yalnızca arayüz seçicisindedir (`SUPPLIER_REFS`); API veya MCP (ör. performans olayı) bu kayıtları müşteri ya da iş ortağı firmaya açabilir. Öneri: `firms.is_supplier` denetimi bu kaynakların `before_save` kancasına da eklensin. **Giderildi (2026-12-07):** Performans olayı ve değerlendirmesi, anket hedefi, BİA tedarikçi bağımlılığı, aday ve teklif sunucuda tedarikçi ilişkisi ister (`firms.require_supplier`).

## 2.5 Sözleşme referansları ve iletişim kişileri

**Amaç.** Firmayla yapılan sözleşmelerin künyesini (kaynak sistemdeki numara, tarihler, ihbar süresi, durum) tutmak ve bitişleri izlemek; firmadaki ilgili kişileri kaydetmek. Asıl sözleşme belgesi kaynak sistemdedir.

**Kapsam.** Dahil: Sözleşme Referansları (`tdr_contracts`), Tedarikçi İlgili Kişileri (`tdr_supplier_contacts`), Firma 360 "Sözleşmeler" ve "Kişiler" sekmeleri, sözleşme bitiş göstergeleri. Hariç: sözleşme belgesi ve onayı (kaynak sistem), sözleşme maddesi dokümanları (bkz. Bölüm 08), veri işleme sözleşmesi durumu (bkz. Bölüm 10), "Biten sözleşmelerin sorumlusu belli" kontrolünün işleyişi (bkz. Bölüm 05).

**Dayanak.** ISO/IEC 27001 Ek A 5.20 Tedarikçi anlaşmalarında bilgi güvenliğinin ele alınması; ISO/IEC 20000-1 md. 8.3.4 Tedarikçi yönetimi; ISO 9001 md. 8.4.3 Dış sağlayıcılar için bilgi; K-017, K-044 md. 3.

**Tetikleyiciler.** Yeni sözleşme veya yenileme; Firma 360 "+ Sözleşme ekle" ve "+ Kişi"; Sözleşme Referansları içe aktarımı; yaklaşan bitiş (90 gün) göstergeleri.

**Girdiler / çıktılar.** Girdi: firma, isteğe bağlı angajman, başlık, kaynak sistem ve harici kimlik, başlangıç/bitiş, fesih ihbar süresi, durum; kişi adı, rolü, e-posta, telefon, birincil işareti. Çıktı: SOZ- kodlu sözleşme referansı; pano "90 gün içinde biten sözleşme" sayısı; GRC takvimi "Sözleşme bitişi" olayları; Firma 360 uyarısı; otomatik kontrol girdisi.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
| --- | --- | --- |
| Tedarikçi Yöneticisi | Sözleşme referansını ve ilgili kişileri girer, durumu günceller | Sözleşme Referansları, Tedarikçi İlgili Kişileri: yazar (yönetim seviyesi) |
| Yönetici | Aynı | Yazar |
| Birim Kullanıcısı, Denetçi, Görüntüleyici | Görüntüler | Okur |
| MCP anahtarı | Sözleşme referanslarını okur | Sözleşme: okur. İlgili kişiler kaynağına izni yok; ancak Firma 360 uç noktasından görür (FRM-AN-32) |
| İş sahibi / İlişki sahibi (kayıt düzeyi görev) | Biten sözleşmenin sorumlusu sayılır | Sistem rolü değil; angajman iş sahibi veya firma ilişki sahibi alanından okunur |

### Süreç akışı

```mermaid
flowchart TD
  A["Tedarikçi Yöneticisi: Firma 360 Sözleşmeler sekmesinde + Sözleşme ekle der"] --> B["Tedarikçi Yöneticisi: başlık, kaynak sistem, harici kimlik, tarihler, ihbar süresi ve isteğe bağlı angajmanı girer"]
  B --> C["Sistem: SOZ kodu verir, sözleşmeyi Aktif olarak kaydeder"]
  C --> D{"Sistem: aktif sözleşmenin bitişi 90 gün içinde mi?"}
  D -->|"Hayır"| E["Sistem: sözleşmeyi Firma 360 listesinde bitiş tarihine göre gösterir"]
  D -->|"Evet"| F["Sistem: pano sayısına, GRC takvimine ve Firma 360 uyarısına ekler"]
  F --> G{"Sistem: angajman iş sahibi veya firma ilişki sahibi var mı?"}
  G -->|"Hayır"| H["Sistem: Biten sözleşmelerin sorumlusu belli kontrolünü başarısız sayar"]
  G -->|"Evet"| I["Tedarikçi Yöneticisi: yenileme veya fesih kararını kaynak sistemde yürütür"]
  H --> I
  I --> J["Tedarikçi Yöneticisi: durumu Süresi doluyor, Süresi doldu veya Sona erdi yapar"]
  J --> K["Tedarikçi Yöneticisi: Kişiler sekmesinde ilgili kişiyi ekler ve birincil kişiyi işaretler"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
| --- | --- | --- | --- |
| 1 | Tedarikçi Yöneticisi | Sözleşme ekler | Firma ve başlık zorunlu; firma her ilişki türünde olabilir (tedarikçi şartı yok); kod SOZ- |
| 2 | Sistem | Bitiş izleme | Yalnızca durumu "Aktif" ve bitişi bugün ile 90 gün arasındaki sözleşmeler pano sayısına ve otomatik kontrole girer; GRC takviminde seçilen aralıktaki aktif sözleşmeler görünür; Firma 360 uyarısı "N sözleşme 90 gün içinde bitiyor." bitişi geçmiş aktif sözleşmeleri de sayar |
| 3 | Sistem | Sorumlu kontrolü | Angajmanın iş sahibi, yoksa firmanın ilişki sahibi boşsa kontrol başarısız (bkz. Bölüm 05) |
| 4 | Tedarikçi Yöneticisi | Durumu günceller | Taslak, Aktif, Süresi doluyor, Süresi doldu, Sona erdi arasında elle seçim; sistem durumu tarihe göre değiştirmez |
| 5 | Tedarikçi Yöneticisi | Kişi ekler | Ad zorunlu; rol serbest metin; birincil işareti için tekillik yok |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
  state "Taslak" as draft
  state "Aktif" as active
  state "Süresi doluyor" as expiring
  state "Süresi doldu" as expired
  state "Sona erdi" as terminated
  [*] --> active: Varsayılan
  [*] --> draft
  draft --> active
  active --> expiring
  expiring --> active: Yenilendi
  expiring --> expired
  active --> terminated
  expiring --> terminated
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
| --- | --- | --- | --- |
| Taslak (`draft`) | Henüz yürürlükte değil | Tedarikçi Yöneticisi, Yönetici | Koşul yok; bitiş göstergelerine girmez |
| Aktif (`active`) | Yürürlükte | Aynı | Varsayılan; bitiş göstergelerine yalnızca bu durum girer |
| Süresi doluyor (`expiring`) | Bitişe yaklaşıyor | Aynı | Elle seçilir; seçildiğinde pano, takvim ve kontrol bu sözleşmeyi artık izlemez |
| Süresi doldu (`expired`) | Bitiş tarihi geçti | Aynı | Elle seçilir; sistem tarihe göre kendiliğinden geçirmez |
| Sona erdi (`terminated`) | Feshedildi veya kapandı | Aynı | Elle seçilir. Sistem geçiş sırasını denetlemez |

### İş kuralları

| No | Kural | Uygulama |
| --- | --- | --- |
| FRM-İK-49 | Sözleşme referansı kodu SOZ- önekiyle sunucuda üretilir; firma ve başlık zorunludur | Sistem engeller / Sistem otomatik yapar (K-017) |
| FRM-İK-50 | Sözleşme her ilişki türündeki firmaya bağlanabilir; tedarikçi ilişkisi aranmaz | Sistem otomatik yapar (K-044 md. 3) |
| FRM-İK-51 | Durum seçim listesiyle sınırlıdır; durum tarihe göre kendiliğinden değişmez | Sistem engeller / Prosedürel |
| FRM-İK-52 | Aktif ve 90 gün içinde biten sözleşmeler pano, GRC takvimi ve Firma 360 uyarısında gösterilir | Sistem uyarır / işaretler (90 gün kodda sabit) |
| FRM-İK-53 | 90 gün içinde biten aktif sözleşmenin sorumlusu yoksa otomatik kontrol başarısız olur. Sorumlu sırasıyla: angajman iş sahibi, firma ilişki sahibi veya Sorumluluklar kaydındaki "Sözleşme sahibi" rolü (angajmana ya da angajmansız firmaya bağlı). Sözleşme kaydında ayrı sorumlu alanı yoktur (K-060) | Sistem uyarır / işaretler (bkz. Bölüm 05) |
| FRM-İK-54 | Firma 360 sözleşmeleri bitiş tarihine göre sıralar | Sistem otomatik yapar |
| FRM-İK-55 | İlgili kişide ad zorunludur; rol, e-posta, telefon serbesttir; "Birincil kişi" işareti birden çok kişide olabilir | Sistem engeller (ad) / Prosedürel |
| FRM-İK-56 | Sözleşme ve kişi kayıtları silinmez | Sistem engeller (K-009) |

### Kabuller

- `FRM-KB-16` Sözleşmenin asıl kaydı ve belgesi kaynak sistemdedir (SAP/CRM); platform yalnızca referans ve tarihleri tutar.
- `FRM-KB-17` Sözleşme, risk, denetim ve KVKK veri işleyeni her firmaya bağlanabilir; yalnızca tedarikçiye özgü süreçler tedarikçi ilişkisi ister (K-044 md. 3).
- `FRM-KB-18` İlgili kişiler firma düzeyindedir; birim kapsamı yoktur, yalnızca yönetim seviyesi yazar.

### Varsayımlar

- `FRM-V-14` Tedarikçi Yöneticisi sözleşme durumunu kaynak sistemle eşzamanlı günceller. Geçersizse: bitişi geçmiş sözleşme "Aktif" kalır, pano sayısından ve otomatik kontrolden düşer (90 gün aralığı geçmiş tarihleri kapsamaz); yalnızca Firma 360 uyarısında "90 gün içinde bitiyor" diye sayılır.
- `FRM-V-15` 90 günlük ufuk tüm sözleşmeler için yeterlidir. Geçersizse: uzun ihbar süreli sözleşmelerde fesih bildirimi kaçırılır; "Fesih ihbar süresi (gün)" alanı hiçbir hesapta kullanılmaz.
- `FRM-V-16` İlgili kişi kaydı iş iletişimi bilgisidir ve KVKK kapsamındaki saklama kuralı ayrıca uygulanır (bkz. Bölüm 10). Geçersizse: ilişki bittikten sonra kişisel veri süresiz kalır; silme yolu yoktur (K-009).

### İstisnalar ve hata durumları

- Zorunlu alan eksik: "Zorunlu alan eksik: title" (veya supplier_id).
- Tarih biçimi: "end_date: tarih YYYY-AA-GG biçiminde olmalı".
- Birim Kullanıcısı sözleşme veya kişi eklemeye çalışırsa: "Bu işlem için yetkiniz yok" (düğmeler zaten gizlenir).
- Uç durum: bitiş tarihi başlangıçtan önce olan sözleşme kabul edilir; angajmanı başka firmaya ait sözleşme kabul edilir (FRM-AN-30).

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
| --- | --- | --- | --- |
| Sözleşme Referansları (`tdr_contracts`) | Sözleşme künyesi ve bitiş izleme | Firma, Angajman, Başlık, Kaynak sistem (serbest metin), Harici kimlik, Başlangıç/Bitiş tarihi, Fesih ihbar süresi (gün), Durum | Değiştirilebilir, silinmez / SOZ- |
| Tedarikçi İlgili Kişileri (`tdr_supplier_contacts`) | Firmadaki iletişim kişileri | Firma, Ad, Rol, E-posta, Telefon, Birincil kişi | Değiştirilebilir, silinmez / kodsuz |

### Kontroller, izlenebilirlik ve raporlama

- Yazmalar denetim izine düşer.
- Pano: "90 gün içinde biten sözleşme" sayısı. GRC takvimi: "Sözleşme bitişi" olay türü (aktif sözleşmeler). Firma 360 uyarısı (90 gün).
- Otomatik kontrol "Biten sözleşmelerin sorumlusu belli" (bkz. Bölüm 05).
- İşlerim ve e-posta/Teams bildiriminde sözleşme bitişi yer almaz.

### Diğer süreçlerle bağ ve entegrasyon

- Angajman ekranı bağlı sözleşmeleri listeler (2.4). Sözleşmeler ve ilgili kişiler Excel ile dışa aktarılır; sözleşmeler (firma + başlık anahtarıyla) içe aktarılır (bkz. Bölüm 01).
- Firma 360 "Kişisel veri" sekmesi veri işleme sözleşmesi (DPA) durumunu ayrıca gösterir (bkz. Bölüm 10).

### Açık noktalar ve öneriler

- `FRM-AN-29` **[Eksik]** Sözleşme durumu tarihe göre güncellenmiyor ve göstergeler yalnızca "Aktif" durumu izliyor; bitişi geçmiş "Aktif" sözleşme pano ve otomatik kontrolde görünmüyor (Firma 360 uyarısı ise onu yanlış biçimde "90 gün içinde bitiyor" diye sayıyor), "Süresi doluyor" seçilen sözleşme izlemeden çıkıyor. Öneri: günlük işle "Aktif → Süresi doluyor → Süresi doldu" otomatik geçişi; bitişi geçmiş aktif sözleşme GRC sağlık kontrolüne eklensin; göstergeler "Süresi doluyor"u da kapsasın.
- `FRM-AN-30` **[Eksik]** Sözleşmede bitiş ≥ başlangıç ve seçilen angajmanın aynı firmaya ait olması denetlenmiyor. Öneri: iki kural `before_save` kancasıyla eklensin.
- `FRM-AN-31` **[Eksik]** "Fesih ihbar süresi (gün)" kullanılmıyor; 90 günlük ufuk sabit kodlu. Öneri: uyarı tarihi bitiş − ihbar süresi olarak hesaplansın; ufuk `policies` tablosuna alınsın; sözleşme sahibine İşlerim ve bildirim gitsin.
- `FRM-AN-32` **[Risk]** MCP anahtarının İlgili kişiler ve Sorumluluklar kaynaklarına izni yokken Firma 360 uç noktası (`GET /suppliers/{id}/context`) yalnızca firma okuma iznine bakar ve kişilerin ad, e-posta ve telefonunu döner. Öneri: uç nokta her alt liste için kaynağın okuma iznini ayrı denetlesin; makine kimliğine kişi verisi verilmesin. **Giderildi (2026-12-07):** Firma 360 her alt listeyi kaynağın okuma iznine göre döner.
- `FRM-AN-33` **[Çelişki]** Kılavuz (Temel kavramlar; Tedarikçi Yöneticisi kılavuzu) sözleşme referansında "sorumlu" tutulduğunu söyler; kayıtta sorumlu alanı yok, sorumlu angajman iş sahibinden veya firma ilişki sahibinden çıkarılır. Öneri: sözleşmeye "Sözleşme sahibi" alanı eklensin veya kılavuz düzeltilsin. **Giderildi (2026-12-08):** Sözleşmeye ayrı alan eklenmedi; sorumlu sırasıyla angajman iş sahibi, firma ilişki sahibi veya Sorumluluklar'daki "Sözleşme sahibi" rolüdür ve otomatik kontrol üçünü de dikkate alır. Kılavuzlar bunu anlatır (FRM-İK-53, K-060 md. 6). Test: `tests/test_bolum01_05_celiski.py` (SozlesmeSorumlusu).
- `FRM-AN-34` **[Eksik]** Birincil kişi tekil değil; e-posta biçimi denetlenmiyor; sözleşme kaynak sistemi serbest metin (Kaynak sistem eşlemesindeki seçim listesiyle uyumsuz). Öneri: firma başına tek birincil kişi, e-posta biçim denetimi, kaynak sistem için ortak seçim listesi.

## 2.6 Kaynak sistem eşlemesi

**Amaç.** Aynı firmanın SAP, CRM, dış kaynak yönetimi ve ServiceNow gibi sistemlerdeki kimliklerini platform firmasına bağlamak; tekrar eden dosya aktarımlarında firmanın çoğalmasını önlemek ve entegrasyonların firmayı kimlikle bulmasını sağlamak.

**Kapsam.** Dahil: Kaynak Sistem Eşlemeleri (`tdr_source_refs`), Firmalar içe aktarımındaki eşleştirme sırası ve sonuç türleri (firma açısından), Firma 360 "Kaynak sistem kimlikleri" bölümü, MCP ile firma eşleme okuması. Hariç: içe aktarma hattının genel işleyişi, dosya güvenliği, şablon ve dışa aktarma (bkz. Bölüm 01); ServiceNow CMDB senkronu (bkz. Bölüm 08).

**Dayanak.** K-007, K-008, K-044 md. 1 (uç nokta ve içe aktarım sözleşmesinin korunması).

**Tetikleyiciler.** Yönetim → Aktarım ekranında Firmalar dosyası yüklenmesi (kaynak sistem seçilerek, önce "Deneme"); eşlemenin elle eklenmesi veya düzeltilmesi (yalnızca API veya kaynak listesi adresi); MCP uygulamasının harici kimlikle firma araması.

**Girdiler / çıktılar.** Girdi: kaynak sistem (SAP, CRM (Dynamics), Dış kaynak yönetimi, ServiceNow, Elle), dosyadaki harici kimlik, kod, VKN, ad ve diğer firma alanları. Çıktı: yeni veya güncellenen firma; kaynak sistem eşlemesi (son görülme zamanı ve kaynaktaki ad güncellenir); satır bazında sonuç (oluşturuldu, güncellendi, atlandı, inceleme, hata).

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
| --- | --- | --- |
| Tedarikçi Yöneticisi | Firma dosyasını dener ve uygular; "inceleme" satırlarını elle çözer | İçe aktarım: yönetim seviyesi ve kullanıcı oturumu gerekir; Kaynak Sistem Eşlemeleri: yazar |
| Yönetici | Aynı | Aynı |
| Birim Kullanıcısı, Denetçi, Görüntüleyici | Firma 360'ta eşlemeleri görür | Okur; içe aktaramaz |
| MCP anahtarı | Harici kimlikle firma bulur (`source_refs?source_system=…&external_id=…`) | Eşlemeler ve firmalar: okur; içe aktaramaz, firma açamaz |

### Süreç akışı

```mermaid
flowchart TD
  A["Tedarikçi Yöneticisi: Aktarım ekranında Firmalar dosyasını ve kaynak sistemi seçer"] --> B["Tedarikçi Yöneticisi: önce Deneme ile çalıştırır"]
  B --> C["Sistem: başlıkları alan, Türkçe etiket veya kaynak sistem takma adlarıyla eşler"]
  C --> D{"Sistem: kaynak sistem ve harici kimlik eşleşmesi var mı?"}
  D -->|"Evet"| H["Sistem: var olan firmanın yalnızca boş alanlarını doldurur"]
  D -->|"Hayır"| E{"Sistem: kod veya VKN ile firma bulundu mu?"}
  E -->|"Evet"| H
  E -->|"Hayır"| F{"Sistem: benzer adlı firma var mı?"}
  F -->|"Evet"| G["Sistem: satırı inceleme olarak işaretler, yazmaz"]
  F -->|"Hayır"| I["Sistem: firma kurallarıyla yeni firma açar"]
  H --> J["Sistem: harici kimliği firmaya bağlar veya son görülme zamanını günceller"]
  I --> J
  J --> K["Tedarikçi Yöneticisi: satır sonuçlarını inceler ve Uygula der"]
  G --> L["Tedarikçi Yöneticisi: inceleme satırını VKN veya harici kimlikle doğrulayıp yeniden aktarır ya da elle düzeltir"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
| --- | --- | --- | --- |
| 1 | Tedarikçi Yöneticisi | Dosya ve kaynak sistem seçer | Kaynak sistem seçim listesiyle sınırlı; ad sütunu yoksa dosya reddedilir; en çok 5000 satır |
| 2 | Sistem | Eşleştirme sırası | Kaynak sistem + harici kimlik → kod (FRM- veya TED-) → VKN → ad benzerliği |
| 3 | Sistem | Ad benzerliği | Harf katlama, noktalama ve yaygın şirket eklerini (A.Ş., Ltd., Şti., San., Tic. vb.) atarak karşılaştırır; eşleşirse satırı "inceleme" yapar, kendiliğinden birleştirmez |
| 4 | Sistem | Var olan firma | Yalnızca boş alanları doldurur; dolu ve farklı değerler için "Portaldaki değer korundu: …" iletisi |
| 5 | Sistem | Yeni firma | Firma kuralları (mükerrer kontrolü, "İlişki türleri" sütunu; boşsa Tedarikçi) aynen uygulanır |
| 6 | Sistem | Eşleme yazımı | Harici kimlik varsa (kaynak sistem, harici kimlik) eşlemesini ekler; varsa kaynaktaki adı ve son görülme zamanını günceller, bağlı firmayı değiştirmez; yeni kimlik bağlanan "atlandı" satırı "güncellendi" sayılır |
| 7 | Sistem | Sonuç | Deneme veri yazmaz ama aktarım kaydı bırakır; her satır kendi geri alma noktasında işlenir |

### İş kuralları

| No | Kural | Uygulama |
| --- | --- | --- |
| FRM-İK-57 | (Kaynak sistem, harici kimlik) çifti tekildir; bir kimlik tek firmaya bağlıdır | Sistem engeller |
| FRM-İK-58 | Kaynak sistem SAP, CRM (Dynamics), Dış kaynak yönetimi, ServiceNow, Elle değerleriyle sınırlıdır | Sistem engeller |
| FRM-İK-59 | Firma içe aktarımında eşleştirme sırası: harici kimlik → kod → VKN → ad benzerliği; ad benzerliği yalnızca "inceleme" üretir. Benzerlik, yeni firma formundaki uyarıyla aynı işlevdir (FRM-İK-13a) | Sistem otomatik yapar (K-007) |
| FRM-İK-60 | Var olan firmada yalnızca boş alanlar doldurulur; portalda girilmiş değer ezilmez | Sistem otomatik yapar (K-007) |
| FRM-İK-61 | Yeni firma, form ile açılan firmayla aynı kurallardan geçer (kod, mükerrer kontrolü, ilk ilişkiler) | Sistem otomatik yapar (K-044 md. 6) |
| FRM-İK-62 | Var olan eşlemenin bağlı olduğu firma içe aktarımla değişmez; yalnızca kaynaktaki ad ve son görülme zamanı güncellenir | Sistem otomatik yapar |
| FRM-İK-63 | İçe aktarım yalnızca kullanıcı oturumu ve yönetim seviyesiyle yapılır; MCP anahtarı firma açamaz | Sistem engeller (K-008) |
| FRM-İK-64 | Deneme çalıştırması veri yazmaz; sonuç satır bazında saklanır | Sistem otomatik yapar |

### Kabuller

- `FRM-KB-19` Tüm kaynaklardan gelen firma verisi tek içe aktarma hattından geçer; ad benzerliği otomatik birleştirmez, kaynak veri yalnızca boş alanları doldurur (K-007).
- `FRM-KB-20` Platform dış sistemlere bağlanıp firma çekmez; MCP uygulaması yalnızca okur, yeni firma Excel aktarımı veya Tedarikçi Yöneticisiyle girilir (K-008, MCP sözleşmesi Akış 3).

### Varsayımlar

- `FRM-V-17` SAP (LFA1) ve Dynamics başlık takma adları doğrudur (DURUM.md: tahmin, gerçek dışa aktarım bekleniyor). Geçersizse: sütunlar eşlenmez, "eşlenmeyen sütunlar" listesine düşer; harici kimlik okunmazsa tekrar aktarımda eşleşme VKN ve ada kalır.
- `FRM-V-18` Kaynak sistemdeki tedarikçi numarası zamanla değişmez ve başka firmaya devredilmez. Geçersizse: eski eşleme yanlış firmaya bağlı kalır (içe aktarım bağı değiştirmez); düzeltme elle yapılmalıdır.
- `FRM-V-19` Kaynak sistemde değişen değerin platforma yansıması gerekmez. Geçersizse: adres, ad gibi güncellemeler portaldaki dolu alanı ezemediği için gelmez; "kaynak öncelikli alanlar" ayarı gerekir (K-007 Sonuç).

### İstisnalar ve hata durumları

- Ad sütunu yok: "Tedarikçi adı sütunu bulunamadı. Tanınan başlıklar: Ad, …".
- Boş ad: "Tedarikçi adı boş". Geçersiz kaynak sistem: "source_system: sap | crm | outsourcing | servicenow | manual".
- Benzer ad: satır "inceleme", ileti "Aynı ada sahip tedarikçi var; VKN veya harici kimlikle doğrulayın".
- Firma kuralına takılan satır "hata" olur (ör. aynı ad iletisi); diğer satırlar etkilenmez. Çakışmada: "Kayıt çakışması veya geçersiz ilişki".
- Uç durum: var olan firmanın tüm ilişkileri sona ermişse (tür özeti boş) ve dosyada "İlişki türleri" sütunu doluysa, boş alan doldurma kuralı özeti yazmaya çalışır ve satır "İlişkiler firmanın İlişkiler bölümünden eklenir veya sona erdirilir" hatası alır (şablon bu sütunun yalnızca yeni firmada okunduğunu söyler).

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
| --- | --- | --- | --- |
| Kaynak Sistem Eşlemeleri (`tdr_source_refs`) | Firmanın dış sistem kimlikleri | Firma, Kaynak sistem, Harici kimlik, Kaynak sistemdeki ad, Son görülme; (kaynak sistem, harici kimlik) tekil | Değiştirilebilir, silinmez / kodsuz |
| İçe Aktarım Kayıtları (`tdr_import_batches`), İçe Aktarım Satırları (`tdr_import_rows`) | Aktarım sonucu ve satır izi | Tür, Kaynak sistem, Dosya adı, Durum (deneme/uygulandı), Özet; satırda İşlem, Mesaj, Hedef kayıt | Satırlar değişmez (`immutable`) / kodsuz (bkz. Bölüm 01) |

### Kontroller, izlenebilirlik ve raporlama

- Her aktarım "IMPORT" denetim izi ve değiştirilemez satır sonuçları bırakır; eşleme satırları doğrudan SQL ile yazıldığı için ayrı denetim izi oluşmaz, aktarım kaydından izlenir.
- Firma 360 "Kaynak sistem kimlikleri" bölümü eşlemeleri listeler; eşleme yoksa "Kaynak sistem eşlemesi yok".
- Son görülme zamanı tutulur ama bayat eşlemeyi raporlayan gösterge yoktur.

### Diğer süreçlerle bağ ve entegrasyon

- MCP uygulaması ServiceNow vb. kaynaklardan gelen olay ve ölçümleri firmaya bağlamak için eşlemeyi okur (bkz. Bölüm 01, 03).
- Firmalar dışa aktarımında tür özeti, içe aktarma şablonunda "Harici kimlik" ve "İlişki türleri" sütunları bulunur.

### Açık noktalar ve öneriler

- `FRM-AN-35` **[Eksik]** Arayüzde eşleme ekleme, düzeltme veya başka firmaya taşıma yolu yok (Firma 360 yalnızca listeler; kaynak listesi menüde yok); içe aktarım da var olan bağı değiştirmiyor. Öneri: Firma 360'ta "Eşleme ekle / düzelt" ve denetim izli "eşlemeyi taşı" işlemi.
- `FRM-AN-36` **[Çelişki]** İçe aktarımdaki ad benzerliği (ekler atılarak) firma mükerrer kuralından (tam ad eşitliği) geniştir; formdan "Örnek Bilişim" ile "Örnek Bilişim A.Ş." ayrı açılabilirken dosyada aynı satır incelemeye düşer. Öneri: iki yol aynı benzerlik işlevini kullansın; formda benzer ad uyarısı (engellemeden) gösterilsin. **Giderildi (2026-12-08):** Yeni firma formu, ad yazılınca içe aktarımla aynı benzerlik işlevini (`firms.norm_name`) kullanan "Benzer adlı firma var" uyarısı gösterir; uyarı kaydı engellemez. Uç nokta firma açma yetkisi ve kullanıcı oturumu ister, yalnızca kod ve ad döner (FRM-İK-13a, FRM-İK-59, K-060 md. 7). Test: `tests/test_bolum01_05_celiski.py` (BenzerAd).
- `FRM-AN-37` **[Eksik]** Var olan firmada tüm ilişkiler sona ermişse "İlişki türleri" sütunu satır hatası üretir. Öneri: içe aktarım boş alan doldurmada `relation_kinds` alanını hiç yazmasın.
- `FRM-AN-38` **[Çelişki]** `transfer.py` açıklaması "Excel, MCP ve ileride konnektörler aynı hattı kullanır" der; içe aktarım kullanıcı oturumu ister, MCP kullanamaz (MCP sözleşmesi de içe aktarımı 403 sayar). Öneri: kod açıklaması sözleşmeye göre düzeltilsin. **Giderildi (2026-12-08):** `transfer.py` açıklaması içe aktarımın kullanıcı oturumu istediğini ve MCP anahtarının içe aktaramadığını (403) söyler; MCP sözleşmesiyle uyumludur (FRM-İK-63, K-060). Metin düzeltmesi; davranış değişmedi.
- `FRM-AN-39` **[Eksik]** Aynı firma aynı kaynak sistemde birden çok kimlik alabilir ve uzun süredir görülmeyen eşlemeler izlenmez. Öneri: son görülme zamanı politika eşiğini aşan eşlemeler raporlansın; aynı sistemde çoklu kimlik uyarı versin.

## 2.7 Kaynak bulma ve genel iş akışı motoru

> Bu alt süreçteki `workflow` ve `sourcing` modülleri **varsayılan olarak kapalıdır** (`DEFAULT_MODULES` içinde yok). `TEDARIK_MODULES` değişkenine `workflow,sourcing` eklenirse tabloları, uç noktaları ve başlangıç verisi açılır; `sourcing` `workflow` olmadan açılırsa uygulama başlamaz ("sourcing modülü workflow modülünü gerektirir"). DURUM.md'ye göre süreç tasarımı onaylanınca açılacak ve ekranları yapılacaktır.

**Amaç.** Bir birimin iş ihtiyacını kayda almak; ya mevcut tedarikçilerden birini seçmek ya da politika gereği en az N tedarikçiden teklif toplayıp değerlendirmek ve yönetim onayına bağlamak. Süreç adımları kodda değil iş akışı tanımında, kural parametreleri politika tablosunda durur.

**Kapsam.** Dahil: İş Akışı Tanımları, Örnekleri ve Geçmişi (`tdr_workflow_*`); İş İhtiyaçları (`tdr_needs`), Aday Tedarikçiler (`tdr_need_candidates`), Teklifler (`tdr_quotes`); `sourcing.min_quotes` politikası. Hariç: satın alma siparişi, bütçe, sözleşme imzası (platformda yok); seçilen tedarikçiyle angajman açılması (2.4, elle).

**Dayanak.** ISO 9001 md. 8.4.1 Genel (dış sağlayıcının seçimi); K-006, K-017.

**Tetikleyiciler.** Birim Kullanıcısının ihtiyaç açması (`POST /api/tdr/needs`); kullanıcıların geçiş işlemleri (`POST /api/tdr/needs/{id}/transition`); Yöneticinin akış tanımı veya politika değişikliği.

**Girdiler / çıktılar.** Girdi: ihtiyaç başlığı, açıklama, birim, ürün/hizmet, ihtiyaç tarihi; aday tedarikçiler (mevcut / yeni), teklifler (tutar, para birimi, alınma ve geçerlilik tarihi, belge referansı); geçiş işlemi ve yorum. Çıktı: IHT- kodlu ihtiyaç, akış örneği ve değiştirilemez geçiş geçmişi, seçilen tedarikçi, "Tamamlandı" veya "İptal" sonucu.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
| --- | --- | --- |
| Birim Kullanıcısı | Kendi birimi için ihtiyaç açar, aday ve teklif girer, gönderir, değerlendirmeye ve onaya taşır, iptal eder | İhtiyaç, Aday, Teklif: yazar, yalnızca ihtiyacın birimi kendi birimiyse; geçişler en az yazma seviyesi |
| Tedarikçi Yöneticisi | Onaylar veya aday incelemeye geri gönderir; tüm birimlerin ihtiyaçlarını yürütür | "Onayla" ve "Reddet" geçişleri yönetim seviyesi ister |
| Yönetici | Akış tanımlarını ve `sourcing.min_quotes` politikasını yönetir | İş Akışı Tanımları ve Politika Parametreleri yalnızca Yönetici |
| Denetçi, Görüntüleyici | İnceler | Okur |
| Talep eden (kayıt düzeyi görev) | İhtiyacı açan kullanıcı; sunucu oturumdaki kullanıcı adını yazar | Sistem rolü değil; değiştirilemez alan |

### Süreç akışı

```mermaid
flowchart TD
  A["Birim Kullanıcısı: iş ihtiyacını açar"] --> B["Sistem: IHT kodu verir, akışı Taslak aşamasında başlatır"]
  B --> C["Birim Kullanıcısı: gönderir"]
  C --> D["Birim Kullanıcısı: aday tedarikçileri ekler"]
  D --> E{"Birim Kullanıcısı: mevcut tedarikçiden seçim mi?"}
  E -->|"Evet"| F{"Sistem: tam olarak bir mevcut aday seçili mi?"}
  F -->|"Hayır"| F1["Sistem: geçişi reddeder"]
  F -->|"Evet"| K["Sistem: Onay aşamasına geçirir"]
  E -->|"Hayır"| G["Birim Kullanıcısı: teklif toplamayı başlatır ve teklifleri girer"]
  G --> H{"Sistem: en az N farklı tedarikçiden teklif var mı?"}
  H -->|"Hayır"| H1["Sistem: geçişi reddeder"]
  H -->|"Evet"| I["Birim Kullanıcısı: değerlendirir ve kazananı seçer"]
  I --> J{"Sistem: tek kazanan ve onun teklifi var mı?"}
  J -->|"Hayır"| J1["Sistem: geçişi reddeder"]
  J -->|"Evet"| K
  K --> L{"Tedarikçi Yöneticisi: onaylıyor mu?"}
  L -->|"Evet"| M["Sistem: Tamamlandı, geçmişe yazar"]
  L -->|"Hayır"| D
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
| --- | --- | --- | --- |
| 1 | Birim Kullanıcısı | İhtiyaç açar | Birim kapsamını denetler; talep edeni oturumdan yazar; en son aktif "Kaynak Bulma (varsayılan)" tanım sürümüyle örnek başlatır |
| 2 | Birim Kullanıcısı | "Gönder" (`submit`) | Taslak → Aday İnceleme |
| 3 | Birim Kullanıcısı | "Mevcuttan seç" (`select_existing`) | Koruma: kaynağı "Mevcut tedarikçi" olan tam bir seçili aday → Onay |
| 4 | Birim Kullanıcısı | "Teklif iste" (`request_quotes`) | Aday İnceleme → Teklif Toplama |
| 5 | Birim Kullanıcısı | "Değerlendir" (`evaluate`) | Koruma: farklı tedarikçiden en az `sourcing.min_quotes` teklif → Değerlendirme |
| 6 | Birim Kullanıcısı | "Kazananı belirle" (`award`) | Koruma: tam bir seçili aday ve onun teklifi → Onay |
| 7 | Tedarikçi Yöneticisi | "Onayla" (`approve`) veya "Reddet" (`reject`) | Yönetim seviyesi; Onay → Tamamlandı veya Aday İnceleme |
| 8 | Yazma yetkili kullanıcı | "İptal" (`cancel`) | Sonlanmamış her aşamadan → İptal |
| 9 | Sistem | Her geçiş | Geçmişe değiştirilemez satır (önceki/yeni aşama, işlem, kişi, zaman, yorum) ve denetim izi ("TRANSITION") |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
  state "Taslak" as draft
  state "Aday İnceleme" as candidate_review
  state "Teklif Toplama" as quoting
  state "Değerlendirme" as evaluation
  state "Onay" as approval
  state "Tamamlandı" as completed
  state "İptal" as cancelled
  [*] --> draft
  draft --> candidate_review: submit
  candidate_review --> approval: select_existing
  candidate_review --> quoting: request_quotes
  quoting --> evaluation: evaluate
  evaluation --> approval: award
  approval --> completed: approve
  approval --> candidate_review: reject
  draft --> cancelled: cancel
  candidate_review --> cancelled: cancel
  quoting --> cancelled: cancel
  evaluation --> cancelled: cancel
  approval --> cancelled: cancel
  completed --> [*]
  cancelled --> [*]
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
| --- | --- | --- | --- |
| Taslak | İhtiyaç kaydedildi | Birim Kullanıcısı ve üstü (kapsam içinde) | Başlangıç aşaması |
| Aday İnceleme | Adaylar belirleniyor | Aynı | "Reddet" sonrası da buraya dönülür |
| Teklif Toplama | Teklif bekleniyor | Aynı | — |
| Değerlendirme | Teklifler karşılaştırılıyor | Aynı | Girişte en az N farklı tedarikçi teklifi |
| Onay | Yönetim kararı bekleniyor | Aynı (giriş); Tedarikçi Yöneticisi, Yönetici (çıkış) | Girişte tek seçili aday (+ teklif) |
| Tamamlandı | Seçim onaylandı | Tedarikçi Yöneticisi, Yönetici | Son aşama; işlem listesi boş |
| İptal | Vazgeçildi | Yazma yetkili kullanıcı | Son aşama |

### İş kuralları

| No | Kural | Uygulama |
| --- | --- | --- |
| FRM-İK-65 | Süreç adımları ve geçişler sürüm numaralı JSON tanımdadır; yeni örnek en son aktif sürümle başlar, çalışan örnek başladığı tanımla sürer | Yöneticinin tanımladığı veri (K-006) |
| FRM-İK-66 | Tanım kaydedilirken başlangıç aşaması, aşamalar ve geçişler bulunmalı; geçişin hedefi tanımlı aşama, korumaları kayıtlı koruma adı olmalı | Sistem engeller |
| FRM-İK-67 | Mevcut tedarikçiden seçimde kaynağı "Mevcut tedarikçi" olan tam bir aday seçili olmalı | Sistem engeller (koruma `existing_selected`) |
| FRM-İK-68 | Teklif yolunda değerlendirmeye geçmek için farklı tedarikçilerden en az N teklif gerekir | Politika parametresi (`sourcing.min_quotes`, varsayılan 3, Yönetici değiştirir) |
| FRM-İK-69 | Onaya geçmek için tam bir seçili aday ve o adayın teklifi bulunmalı | Sistem engeller (koruma `winner_selected`) |
| FRM-İK-70 | Onaylama ve reddetme yönetim seviyesi ister; diğer geçişler yazma seviyesi | Sistem engeller |
| FRM-İK-71 | İhtiyaç, aday ve teklif yazmaları ihtiyacın birimi kapsamındadır | Sistem engeller (`scope`, `via("needs", …)`) |
| FRM-İK-72 | Geçiş geçmişi değiştirilemez; ihtiyaç kodu IHT- önekiyle sunucuda üretilir; talep eden ve akış bağı sunucu alanıdır | Sistem engeller / Sistem otomatik yapar |
| FRM-İK-73 | Sonlanmış (Tamamlandı, İptal) örnekte geçiş yapılamaz | Sistem engeller |

### Kabuller

- `FRM-KB-21` Süreç koda gömülmez; durum ve geçişler veri, kurallar adlı koruma işlevleri, parametreler politikadır (K-006).
- `FRM-KB-22` Kaynak bulma modülü süreç onayına kadar kapalı tutulur (DURUM.md, Kararlar özeti).
- `FRM-KB-23` Akış örneği konuyu tür + kimlik (`subject_type`, `subject_id`) ile tutar; motor başka süreçler için de kullanılabilir.

### Varsayımlar

- `FRM-V-20` Kurumun kaynak bulma kuralı "ya mevcut tedarikçi ya en az N teklif"tir. Geçersizse: tutar eşiğine, kategoriye veya kritikliğe göre farklı kural gerekir; bugün tek sayı parametresi vardır.
- `FRM-V-21` Onaylayan yönetici talep edenden farklıdır. Geçersizse: Tedarikçi Yöneticisi kendi açtığı ihtiyacı onaylayabilir (dört göz denetimi yok).
- `FRM-V-22` Aday ve teklif veren firmalar platformda firma olarak kayıtlıdır. Geçersizse: "Yeni tedarikçi" adayı için önce firma açılması gerekir; aday/teklif sunucuda tedarikçi ilişkisi aramaz.

### İstisnalar ve hata durumları

- Geçersiz geçiş: "'draft' durumunda 'award' işlemi yapılamaz" (iletide Türkçe aşama adı değil aşama ve işlem kodu geçer).
- Yetersiz yetki: "Bu geçiş için yetkiniz yok".
- Korumalar: "Mevcut tedarikçilerden tam olarak bir aday seçilmelidir"; "En az 3 farklı tedarikçiden teklif gerekli (mevcut: n)"; "Tam olarak bir kazanan aday seçilmelidir"; "Seçilen tedarikçinin teklifi bulunmuyor".
- Tanım hatası: "Tanım initial, states ve transitions içermeli"; "Geçersiz geçiş: … (bilinmeyen durum veya koruma)".
- Tanım bulunamazsa: "İş akışı tanımı bulunamadı: sourcing_default".
- Başka birimin ihtiyacı: "Yalnızca kendi biriminizin kayıtlarını değiştirebilirsiniz".

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
| --- | --- | --- | --- |
| İş Akışı Tanımları (`tdr_workflow_definitions`) | Süreç tanımı | Kod, Ad, Sürüm, Tanım (JSON), Aktif; (kod, sürüm) tekil | Değiştirilebilir / kod tanımlayıcıdır (`sourcing_default`) |
| İş Akışı Örnekleri (`tdr_workflow_instances`) | Çalışan süreç | Tanım, Konu türü, Konu, Aşama, Başlatan | API'den yalnızca okunur / kodsuz |
| İş Akışı Geçmişi (`tdr_workflow_history`) | Geçiş izi | Süreç, Önceki aşama, Yeni aşama, İşlem, Karar veren, Zaman, Yorum | Değişmez (`immutable`) / kodsuz |
| İş İhtiyaçları (`tdr_needs`) | İhtiyaç | Başlık, Açıklama, Birim, Ürün / hizmet, Talep eden, İhtiyaç tarihi, Süreç | Değiştirilebilir / IHT- |
| Aday Tedarikçiler (`tdr_need_candidates`) | İhtiyacın adayları | İhtiyaç, Firma, Kaynak (Mevcut / Yeni tedarikçi), Seçildi, Not; (ihtiyaç, firma) tekil | Değiştirilebilir / kodsuz |
| Teklifler (`tdr_quotes`) | Teklif | İhtiyaç, Firma, Tutar, Para birimi (varsayılan TRY), Alınma tarihi, Geçerlilik sonu, Belge referansı | Değiştirilebilir / kodsuz |

### Kontroller, izlenebilirlik ve raporlama

- Her geçiş değiştirilemez geçmişe ve denetim izine yazılır; ihtiyaç bağlamı (`/needs/{id}/context`) aşamayı, yapılabilecek işlemleri, geçmişi, adayları ve tutara göre sıralı teklifleri döner.
- Arayüzde yalnızca "Kaynak bulma" menüsünde İş İhtiyaçları ve Teklifler listeleri ile genel kayıt formu (teklif ekleme, ihtiyaç düzenleme) vardır; ihtiyaç açma düğmesi, aşama ve geçmişi gösteren ihtiyaç ekranı ve geçiş düğmeleri yoktur.
- Pano, İşlerim, takvim ve bildirimde kaynak bulma kaydı yer almaz.

### Diğer süreçlerle bağ ve entegrasyon

- Aday ve teklif seçicileri arayüzde yalnızca tedarikçi ilişkili firmaları listeler (2.2, K-044 md. 3).
- Politika `sourcing.min_quotes` Politika Parametreleri ekranından yönetilir (bkz. Bölüm 01).
- Tamamlanan seçimden angajman veya sözleşme kendiliğinden oluşmaz (2.4, 2.5).

### Açık noktalar ve öneriler

- `FRM-AN-40` **[Karar bekliyor]** Modüller kapalı ve arayüz eksik (ihtiyaç açma, ihtiyaç ekranı, geçiş düğmeleri yok); açılırsa süreç yalnızca API ile yürür. Öneri: süreç tasarımı onaylanınca (DURUM.md adım 12) ekranlar yapılmadan modüller üretimde açılmasın.
- `FRM-AN-41` **[Risk]** Onayda dört göz yok: talep eden Tedarikçi Yöneticisiyse kendi ihtiyacını onaylayabilir; kazananı seçen ile onaylayan aynı kişi olabilir. Öneri: `approve` geçişine "talep eden ve kazananı belirleyen onaylayamaz" koruması eklensin (Rol ve Yetki Matrisi görev ayrılığı listesine de). **Giderildi (2026-12-07):** Kaynak bulma onayına dört göz koruması eklendi (K-051): ihtiyacı açan kişi ve kazananı belirleyen veya mevcut tedarikçiyi seçen kişi onaylayamaz. İş akışı korumaları işlemi yapan kişiyi bilir; var olan iş akışı sürümleri açılışta güncellenir. Kural Rol ve Yetki Matrisi'nin görev ayrılığı bölümünde görünür.
- `FRM-AN-42` **[Eksik]** Aday ve teklif sunucuda tedarikçi ilişkisi, teklif verenin aday olması, geçerlilik sonu ≥ alınma tarihi ve para birimi listesi denetlenmiyor; ihtiyaç tamamlandıktan sonra da düzenlenebiliyor. Öneri: bu kurallar `before_save` kancasıyla eklensin; sonlanmış ihtiyaç kilitlensin. **Kısmen giderildi (2026-12-07):** Aday ve teklifte tedarikçi ilişkisi şartı eklendi; diğer kurallar açık.
- `FRM-AN-43` **[Eksik]** Tamamlanan seçimden angajman açılmıyor; "Yeni tedarikçi" adayı için tedarikçi ilişkisi ve Aday durumu oluşturulmuyor. Öneri: onayda seçilen firmaya tedarikçi ilişkisi (Aday) ve taslak angajman önerilsin.
- `FRM-AN-44` **[Eksik]** `sourcing.min_quotes` için politika doğrulayıcısı yok; sayı dışı değer geçişte tür hatasına yol açar. Öneri: 1–10 arası tamsayı kuralı `POLICY_RULES`'a eklensin.

## 2.8 İzlenebilirlik

| Alt süreç | Kod (modül / kaynak) | Kararlar | Kılavuz |
| --- | --- | --- | --- |
| 2.1 Organizasyon ana verisi | `tedarik/modules/core.py`: `companies`, `org_units`, `supplier_types`, `catalog_items`, `policies`, `default_company`, `seed`, `usage_report`; `tedarik/modules/transfer.py` (`IMPORTABLE`) | K-002, K-017, K-018, K-044 | 20-tedarikci-yonetimi.md (Temel kavramlar, Müşteri şirketi ve risk kapsamı) |
| 2.2 Firma kaydı ve ilişki türleri | `tedarik/modules/core.py`: `suppliers`, `supplier_context`; `tedarik/modules/firms.py`: `firm_relations`, `_firm_rules`, `_no_duplicate`, `_relation_rules`, `_company_rules`, `link_company`, `backfill`; `tedarik/migrate.py` göç 6; `tedarik/static/app.js`: `DETAILS.suppliers`, `CREATE.suppliers`, `firmRelations`, `addFirmRelation`, `editFirmRelation` | K-007, K-009, K-017, K-018, K-044 | 20-tedarikci-yonetimi.md (Firmalar ve ilişki türleri, Müşteri şirketi ve risk kapsamı, Firma eklemek, Firma 360); 11-tedarikci-yoneticisi.md |
| 2.3 Tedarikçi sınıflandırma ve yaşam döngüsü | `tedarik/modules/firms.py`: `SUPPLIER_STATUS`, `supplier_only`; `core.py`: `DEFAULT_POLICIES`, tip ataması; `dashboard.py`: `summary`, `schedule`; `grc.py`: `AUTOMATIONS`; `app.js`: `SUPPLIER_ONLY`, `editTypes` | K-002, K-015, K-018, K-044 | 20-tedarikci-yonetimi.md (Firma eklemek, Uyum bağlantıları); 11-tedarikci-yoneticisi.md (Tedarikçi yaşam döngüsü) |
| 2.4 Angajman ve sorumluluklar | `core.py`: `engagements`, `engagement_users`, `responsibilities`, `_engagement_rules`, `_responsibility_rules`, `engagement_or_supplier`, `supplier_units`; `firms.py`: `_engagement_supplier`; `app.js`: `SUPPLIER_REFS`, `editEngagementUsers` | K-002, K-017, K-044 | 20-tedarikci-yonetimi.md (Temel kavramlar); 12-birim-kullanicisi.md (Biriminizde açabileceğiniz kayıtlar) |
| 2.5 Sözleşme referansları ve iletişim kişileri | `core.py`: `contracts`, `supplier_contacts`; `dashboard.py` (`contracts_ending_90d`); `insights.py` (`contract_end`); `grc.py` (`_rule_contracts`) | K-017, K-044 | 20-tedarikci-yonetimi.md (Temel kavramlar, Firma 360); 11-tedarikci-yoneticisi.md |
| 2.6 Kaynak sistem eşlemesi | `core.py`: `source_refs`; `transfer.py`: `import_suppliers`, `norm_name`, `ALIASES`, `template`; `docs/MCP_SOZLESMESI.md` Akış 3 | K-007, K-008, K-044 | 20-tedarikci-yonetimi.md (Firma eklemek) |
| 2.7 Kaynak bulma ve genel iş akışı motoru | `tedarik/modules/workflow.py`; `tedarik/modules/sourcing.py` (`DEFINITION`, korumalar, `sourcing.min_quotes`); `tedarik/config.py` (`DEFAULT_MODULES`) | K-006, K-017 | 20-tedarikci-yonetimi.md (Kaynak bulma) |
