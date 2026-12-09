# 10. Kişisel veri (KVKK/GDPR) ve yapay zekâ yönetişimi

> Özet: Bölüm; kişisel verinin katalogda bulunmasını (keşif), işleme envanterini (VERBİS), saklama ve periyodik imhayı, kurum içi veri taleplerini, ilgili kişi başvurularını, kişisel veri ihlalini, veri koruma etki değerlendirmesini (VKED), KVKK ve GDPR boşluk analizini ve yapay zekâ sistemleri envanterini kapsar. Tüm süreçler veri kataloğuna (Bölüm 09) dayanır; ham veri platforma gelmez. Dayanak 6698 sayılı KVKK, GDPR ve AB Yapay Zekâ Tüzüğü (2024/1689) maddeleri ile K-027, K-029, K-033 ve K-034 kararlarıdır.

## 10.0 Bölüm bağlamı

| No | Alt süreç | Ana kayıt (`tdr_`) | Komşu bölüm bağı |
|---|---|---|---|
| 10.1 | Kişisel veri keşfi | `pii_suggestions`, `column_categories` | Bölüm 09 (kolon, terim, soy kütüğü, toplayıcı) |
| 10.2 | İşleme envanteri (VERBİS) | `processing_activities` ve eşleme tabloları | Bölüm 02 (veri işleyen), 04 (veri varlığı riski), 08 (aydınlatma metni) |
| 10.3 | Saklama ve imha | `retention_rules`, `disposal_runs`, `disposal_items` | Bölüm 06 (imha kanıtı), 09 (tablo) |
| 10.4 | Veri talepleri | `data_requests` | Bölüm 09 (veri sahibi, teknik sorumlu) |
| 10.5 | İlgili kişi başvuruları | `subject_requests` | 10.2 (kişi grubu → tablolar) |
| 10.6 | Kişisel veri ihlali | `privacy_breaches`, `breach_data_tables` | Bölüm 04 (kayıp olayı) |
| 10.7 | VKED | `dpias` | 10.2, 10.9 |
| 10.8 | KVKK ve GDPR boşluk analizi | `regulation_assessments` | Bölüm 05 (madde, kontrol), 06 (bulgu, DÖF) |
| 10.9 | Yapay zekâ sistemleri envanteri | `ai_systems`, `ai_system_tables` | Bölüm 02, 08 (CMDB öğesi), 09 (etki analizi) |

- Alt süreçler `datagov` modülündedir; ihlal kaydı `risks` modülündedir ve ihlal–veri varlığı bağı iki modül birlikte açıkken çalışır. Menüde "Kişisel veri (KVKK)" grubu; Yapay Zekâ Envanteri "Veri yönetişimi" grubunda; Kişisel Veri Kategorileri ve İlgili Kişi Grupları "Yönetim" altındadır.
- Ham veri platforma gelmez (K-028, K-029). Örnek değer doğrulaması tarayıcıda, `python -m tedarik.pii` komutuyla veya toplayıcıda çalışır; sunucuya yalnızca sayı gider.
- Sistem rolleri Yönetici, Tedarikçi Yöneticisi, Birim Kullanıcısı, Denetçi ve Görüntüleyicidir. Kayıt düzeyindeki görevler (veri sahibi, veri yöneticisi, teknik sorumlu, faaliyet sahibi, başvuru ve ihlal sorumlusu, imha sorumlusu, VKED hazırlayanı, talep eden, yapay zekâ sisteminin iş sahibi) sistem rolü değildir; kayıttaki kullanıcı adı veya görünen adla eşleşir. Veri sahibi ve teknik sorumlu tablodan veri alanı zinciriyle devralınır (bkz. Bölüm 09).
- Kodda "veri yönetişimi yöneticisi" `manage` seviyesidir: Tedarikçi Yöneticisi ve Yönetici. Veri koruma sorumlusu ve uyum sorumlusu ayrı rol değildir; Tedarikçi Yöneticisi rolüyle yürür (K-027, K-033). MCP anahtarının bu bölümün kaynaklarına erişimi yoktur; özel uç noktaların çoğu kullanıcı oturumu ister ("Bu işlem yalnızca kullanıcı oturumuyla yapılabilir").
- Kayıt kodları sunucuda üretilir (K-017); silme uç noktası yoktur; her yazma denetim izine gider (K-009).

Bölümün politika parametreleri (Yönetici değiştirir, bkz. Bölüm 01):

| Kod | Varsayılan | Kullanıldığı yer |
|---|---|---|
| `privacy.min_class_personal` / `privacy.min_class_special` | `confidential` (Gizli) / `restricted` (Çok gizli) | 10.1 kabul edilen kategoride sınıf tabanı |
| `privacy.sample_threshold` | 0,6 | 10.1 örnek doğrulama eşiği |
| `privacy.transfer_notice_business_days` | 5 | 10.2 faaliyet ekranındaki Kurula bildirim son günü |
| `privacy.risk_volume_buckets` | 1.000 / 100.000 / 1.000.000 / 10.000.000 | 10.2 veri varlığı risk puanı hacim sınırları |
| `privacy.disposal_interval_months` | 6 | 10.3 periyodik imha aralığı |
| `privacy.subject_request_days` | 30 | 10.5 başvuru yanıt süresi |
| `privacy.notification_hours` | 72 | 10.6 ihlal bildirim süresi |
| `privacy.discovery_on_import` | Açık (`true`) | 10.1 katalog içe aktarımı ve toplayıcı gönderiminden sonra kendiliğinden keşif |
| `privacy.disposal_completion_control` | `four_eyes` (dört göz) | 10.3 periyodik imhayı tamamlama denetimi (`four_eyes`, `evidence`, `both`, `none`) |
| `privacy.request_end_kinds` | Erişim, Veri çıkarma | 10.4 bitiş tarihi zorunlu talep türleri |
| `privacy.request_methods` | Tür başına yöntem listesi | 10.4 uygulamada seçilebilen yeterli yöntemler |
| `privacy.own_record_retention_months` | 0 (kapalı) | 10.5 ve 10.6 kapanmış başvuru ve ihlal kaydının saklama süresi; süre dolunca anonimleştirme |
| `privacy.dpia_review_months` | 12 | 10.7 onaylı VKED'nin gözden geçirme aralığı (1–36 ay) |
| `privacy.dpia_residual_risk` | Yüksek 3 × 4, Kritik 4 × 5 | 10.7 artık riskte açılan kurumsal risk kaydının olasılık ve etkisi |
| `ai.act_timeline` | Tüzük md. 113'teki beş tarih | 10.9 uygulama takvimi; tarihi gelmemiş yükümlülüğün açık önemi |

```mermaid
flowchart LR
  B09["Bölüm 09: katalog, sözlük, sahiplik, soy kütüğü, toplayıcı"]
  B08["Bölüm 08: doküman, süreç, CMDB öğesi"]
  B02["Bölüm 02: firma ve tedarikçi"]
  B05["Bölüm 05: standart kütüphanesi, kontroller"]
  subgraph B10["Bölüm 10"]
    P1["10.1 Kişisel veri keşfi"]
    P2["10.2 İşleme envanteri"]
    P3["10.3 Saklama ve imha"]
    P4["10.4 Veri talepleri"]
    P5["10.5 İlgili kişi başvuruları"]
    P6["10.6 Kişisel veri ihlali"]
    P7["10.7 VKED"]
    P8["10.8 Boşluk analizi"]
    P9["10.9 Yapay zekâ envanteri"]
  end
  B04["Bölüm 04: risk kaydı, kayıp olayı"]
  B06["Bölüm 06: bulgu, DÖF, kanıt"]
  B01["Bölüm 01: İşlerim, takvim, sağlık kontrolü, bildirim"]
  B09 -->|"kolon, tablo, örnek sayıları"| P1
  P1 -->|"kategori, sınıf"| P2
  B08 -->|"aydınlatma metni, süreç"| P2
  B02 -->|"veri işleyen"| P2
  P2 -->|"saklama kuralı"| P3
  P2 -->|"amaç ve hukuki sebep"| P4
  P2 -->|"kişi grubu ve tablolar"| P5
  P2 -->|"gereklilik"| P7
  P9 -->|"faaliyet, VKED bağı"| P2
  P2 & P3 & P5 & P6 & P7 & P9 -->|"göstergeler"| P8
  B05 -->|"madde metni, kontrol sonucu"| P8
  P8 -->|"bulgu, DÖF"| B06
  B06 -->|"imha kanıtı"| P3
  P2 -->|"veri varlığı riski"| B04
  P6 -->|"kayıp olayı bağı"| B04
  B10 -.->|"İşlerim, takvim, sağlık kontrolü, hatırlatma"| B01
```

## 10.1 Kişisel veri keşfi

**Amaç.** Katalogdaki kolonlardan kişisel veri içerenleri bulmak, kişisel veri kategorisine bağlamak, kolonu kişisel veya özel nitelikli olarak işaretlemek ve gizlilik sınıfını politikadaki tabana çıkarmak.

**Kapsam.** Dahil: meta veriden öneri üretimi ("Keşfi çalıştır" ve içe aktarım sonrası kendiliğinden keşif), yerel örnek doğrulama ("Örnek veriyle doğrula", `python -m tedarik.pii`), toplayıcıdan gelen örnek sayılarının öneriye dönüşmesi, önerinin tekli ve toplu kabulü veya reddi, kolon kategorilerinin elle belirlenmesi, kategori sözlüğü. Hariç: katalog içe aktarımı, sözlük terimi, soy kütüğü ve toplayıcı yapılandırması (bkz. Bölüm 09).

**Dayanak.** KVKK md. 6 Özel nitelikli kişisel veri, md. 12 Veri güvenliği; K-028, K-029 (1)–(3), K-031 (6).

**Tetikleyiciler.** Kullanıcının "Keşfi çalıştır" demesi (tüm kaynaklar veya seçili kaynak); tablo ekranında örnek dosya yüklenmesi; toplayıcının örnek sayısı göndermesi; katalog içe aktarımının veya toplayıcı gönderiminin bitmesi (keşif o kaynakta kendiliğinden çalışır, KVY-İK-07a).

**Girdiler / çıktılar.** Girdi: etkin kolonlar (ad, iş adı, kaynaktaki açıklama), kategori sözlüğü, terim–kolon bağları, soy kütüğü, kolon başına örnek sayıları. Çıktı: öneriler, kolon kategorileri, kişisel veri işareti, yükseltilmiş gizlilik sınıfı.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Tedarikçi Yöneticisi | Keşfi çalıştırır, her kolonda karar verir, kategori sözlüğünü düzenler | `manage`; tüm kolonlar |
| Birim Kullanıcısı | Kendi biriminin veri alanındaki kolonlarda örnek doğrular, öneriye karar verir, kategori seçer | Kolon ve tablo yazma kapsamında; keşfi çalıştıramaz |
| Denetçi, Görüntüleyici | Önerileri ve kategorileri görür | Okur |
| Toplayıcı anahtarı | Kaynak yanında örnek sayılarını gönderir (bkz. Bölüm 09) | Yalnızca toplayıcı uç noktası |
| Veri yöneticisi (kayıt düzeyi) | K-029'a göre öneriye karar veren kişi | Ayrı denetim yok; yetki kolonun birim kapsamından gelir |

### Süreç akışı
```mermaid
flowchart TD
  A["Tedarikçi Yöneticisi: Keşfi çalıştır"] --> B["Sistem: ad, açıklama, terim ve soy kütüğünden öneri üretir"]
  M["Sistem: katalog içe aktarımı veya toplayıcı gönderimi bitti"] --> B
  C["Veri yöneticisi: Örnek veriyle doğrula ile CSV seçer"] --> D["Tarayıcı: değerleri yerelde doğrular, yalnızca sayıları gönderir"]
  E["Toplayıcı: örnek sayılarını gönderir"] --> F["Sistem: eşiği aşan orandan öneri üretir"]
  D --> F
  B --> G["Sistem: öneriyi Karar bekliyor olarak listeler"]
  F --> G
  G --> H{"Veri yöneticisi: öneri doğru mu?"}
  H -->|Evet| I["Sistem: kategoriyi kolona işler, işareti ve sınıfı yükseltir"]
  H -->|Hayır| K{"Özel nitelikli kategori mi?"}
  K -->|Evet| L["Veri yöneticisi: ret gerekçesini yazar (en az 5 karakter)"]
  K -->|Hayır| J["Sistem: öneriyi kapatır, bir daha açmaz"]
  L --> J
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Tedarikçi Yöneticisi / Yönetici | Kişisel Veri Keşfi veya KVKK Panosu'nda "Keşfi çalıştır" der | Kullanıcı oturumu ve `manage` ister; taranan kolon, yeni ve güncellenen öneri sayısını döner |
| 1a | Sistem | Katalog içe aktarımı veya toplayıcı gönderimi biter | Politika açıksa o kaynakta keşfi çalıştırır; yalnızca öneri üretir, kolonu değiştirmez; sayıları içe aktarım yanıtında döner (KVY-İK-07a) |
| 2 | Veri yöneticisi | Tablo ekranında "Örnek veriyle doğrula" ile CSV seçer, "Sayıları gönder ve öneri üret" der | Tarayıcı ilk 2000 satırı TCKN, IBAN, kart, e-posta, telefon, IPv4, IPv6, pasaport ve araç plakası doğrulayıcılarıyla tarar; pencere doğrulamanın sınırını belirtir (KVY-İK-07b); sunucu tablo yazma kapsamını denetler, eşik üstü orandan öneri üretir |
| 3 | Veri yöneticisi | Önerileri inceler; "Yalnızca güçlü (≥ %70)" süzgecini kullanabilir | Güveni, yöntemi ve gerekçeyi gösterir |
| 4 | Veri yöneticisi | "Kabul" / "Reddet" veya seçip toplu "Kabul et" / "Reddet" der; özel nitelikli öneriyi reddederken açılan pencereye gerekçe yazar | Her öneride kolon yazma kapsamını denetler; özel nitelikli öneride en az 5 karakterlik gerekçe ister (KVY-İK-09a); toplu işlemde hatalı kalemi atlar |
| 5 | Veri yöneticisi | Gerekirse kolon panelinde kategori kümesini elle belirler | Kümeyi değiştirir; kişisel veri işaretini kümeden yeniden hesaplar (KVY-İK-11); seçilen kategorilerdeki bekleyen önerileri kabul edilmiş sayar; işaret düştüğünde sınıfın korunduğunu bildirir |

### Durumlar ve geçişler
```mermaid
stateDiagram-v2
  state "Karar bekliyor" as pending
  state "Kabul edildi" as accepted
  state "Reddedildi" as rejected
  [*] --> pending : Keşif veya örnek sayısı
  pending --> pending : Daha yüksek güvenle yeniden bulundu
  pending --> accepted : Kabul veya elle kategori seçimi
  pending --> rejected : Reddet
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Karar bekliyor | Öneri üretildi | Sistem | Kolonda bu kategori yoksa ve daha önce öneri açılmadıysa |
| Kabul edildi | Kategori kolona işlendi | Kolon yazma kapsamı olan kullanıcı | Öneri bekliyor olmalı |
| Reddedildi | Kolonda bu kategori yok sayıldı | Kolon yazma kapsamı olan kullanıcı | Öneri bekliyor olmalı; özel nitelikli kategoride gerekçe zorunlu (en az 5 karakter); diğerlerinde not boşsa "Kişisel veri değil" yazılır |

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| KVY-İK-01 | Meta veri eşleşmesinin güveni: kolon adında güçlü kelime %85, iş adı veya kaynaktaki açıklamada %70, zayıf kelime %45, kategorisi olan sözlük terimi %95. Yalnızca etkin kolon, kaldırılmamış tablo ve etkin kategori taranır; kullanım dışı terim öneri üretmez. | Sistem otomatik yapar |
| KVY-İK-02 | Zayıf anahtar kelime (ör. `ad`, `name`) yalnızca aynı tabloda güçlü bir eşleşme varsa öneri olur. | Sistem otomatik yapar |
| KVY-İK-03 | Kategorisi belli kolondan doğrudan veya dönüşümle beslenen etkin hedef kolona aynı kategori %90 güvenle önerilir. | Sistem otomatik yapar |
| KVY-İK-04 | Kolonda bulunan kategori için öneri üretilmez; sonuçlanmış öneri yeniden açılmaz; bekleyen öneri yalnızca daha yüksek güvenle güncellenir. | Sistem otomatik yapar |
| KVY-İK-05 | Örnek doğrulamada sunucu değer almaz: kolon adı → dolu değer sayısı ve doğrulayıcı başına geçerli sayısı; en çok 2000 kolon; tamsayı. Dolu değeri 5'ten az kolon ve dolu değerden büyük geçerli sayısı yok sayılır. | Sistem engeller |
| KVY-İK-06 | Geçerli oranı eşiğin altındaki doğrulayıcı öneri üretmez. | Politika parametresi (`privacy.sample_threshold`, 0,6) |
| KVY-İK-07 | Doğrulayıcı → kategori: TCKN → Kimlik; IBAN ve kart → Finans; e-posta ve telefon → İletişim; IPv4 ve IPv6 → İşlem Güvenliği; pasaport → Kimlik; araç plakası → Fiziksel Mekân Güvenliği. Güven 0,6 + 0,4 × oran (en çok %99). Katalogda olmayan kolon adları yanıtta listelenir (en çok 50). | Sistem otomatik yapar |
| KVY-İK-07a | Katalog içe aktarımı ve toplayıcı gönderimi bitince keşif o kaynakta kendiliğinden çalışır (KVY-İK-01–04 aynen uygulanır); yalnızca öneri üretir, kararı veri yöneticisi verir. Denetim izine `DISCOVER` kaydı içe aktarım türüyle (`auto`: import veya collector) yazılır (K-072). | Politika parametresi (`privacy.discovery_on_import`, açık) |
| KVY-İK-07b | IPv6 doğrulayıcısı RFC 4291 metin biçimini, pasaport doğrulayıcısı Türkiye pasaportunu (bir harf ve 8 rakam; rakamların hepsi aynı olamaz), plaka doğrulayıcısı Türkiye plakasını (il kodu 01–81; 1 harfte 4–5, 2 harfte 3–4, 3 harfte 2–3 rakam) tanır. Özel nitelikli veri değerin biçiminden tanınamaz, yalnızca meta veriyle bulunur; "Örnek veriyle doğrula" penceresi ve `python -m tedarik.pii` bu sınırı ve pasaport ile plakanın başka kodlarla çakışabileceğini belirtir (K-072). | Sistem otomatik yapar |
| KVY-İK-08 | Kabul kategoriyi kolona işler, kolonu "Kişisel veri" veya "Özel nitelikli kişisel veri" yapar, etkin sınıfı (kolon, yoksa tablo) tabanın altındaysa tabana çıkarır. | Politika parametresi (`privacy.min_class_personal` Gizli, `privacy.min_class_special` Çok gizli) |
| KVY-İK-09 | Sonuçlanmış öneriye yeniden karar verilemez. | Sistem engeller |
| KVY-İK-09a | Özel nitelikli kategori önerisi en az 5 karakterlik gerekçeyle reddedilir; tekil ve toplu retten önce ekran gerekçe sorar, toplu retle gerekçesiz gelen özel nitelikli öneri atlanır (K-059). | Sistem engeller |
| KVY-İK-10 | Karar ve elle kategori seçimi kolonun yazma kapsamına bağlıdır: Birim Kullanıcısı yalnızca kendi biriminin veri alanındaki kolonda. | Sistem engeller |
| KVY-İK-11 | Elle seçim kolonun kategori kümesini değiştirir ve kişisel veri işaretini kümeden yeniden hesaplar: özel nitelikli kategori varsa "Özel nitelikli", başka kategori varsa "Kişisel", küme boşsa "Yok" (hiç sınıflanmamış kolon boş kümeyle "değerlendirilmedi" kalır). Gizlilik sınıfı kendiliğinden düşmez; işaret düştüğünde sınıf yeni tabanın üstünde kalıyorsa yanıt bunu bildirir (`class_kept`) ve ekran "sınıf … olarak kaldı" uyarısı gösterir (K-059). | Sistem otomatik yapar |
| KVY-İK-12 | Kategori sözlüğü (ad, özel nitelik, güçlü ve zayıf anahtar kelimeler) ve ilgili kişi grupları Tedarikçi Yöneticisi ve Yöneticinin listesidir; başlangıçta 22 kategori (10'u özel nitelikli) ve 12 grup yüklenir. | Yöneticinin tanımladığı veri |

### Kabuller
- `KVY-KB-01` Ham veri platforma gelmez; doğrulama verinin bulunduğu yerde çalışır (K-028, K-029 (2)).
- `KVY-KB-02` Öneri bir karardır; sistem kolonu kendiliğinden işaretlemez; karar veren ve zaman öneri kaydında tutulur (K-029 (3)).
- `KVY-KB-03` Sınıf yalnızca yükseltilir; taban politikadadır.

### Varsayımlar
- `KVY-V-01` Kolon adları ve açıklamaları içeriği yansıtır ve sözlükteki kelimelerle örtüşür. Geçersizse: kısaltılmış adlarda keşif eksik kalır; örnek doğrulama veya elle seçim gerekir.
- `KVY-V-02` Örnek dosyanın başlıkları katalogdaki kolon adlarıyla aynıdır ve ilk 2000 satır kolonu temsil eder. Geçersizse: sayılar eşleşmez veya seyrek kolonda oran eşiğin altında kalır.

### İstisnalar ve hata durumları
- "Öneri zaten sonuçlandırılmış"; toplu işlemde "Öneri seçin ve işlem belirtin" (en çok 1000 öneri; atlananlar sayılır, ilk 50 hata döner).
- Gerekçesiz özel nitelikli ret: "Özel nitelikli kategori (…) önerisini reddederken gerekçe yazın" (toplu retle bu öneri atlanır).
- Örnek gövdesi: "Kolon istatistikleri bekleniyor", "Kolon istatistiği geçersiz", "İstatistikler tamsayı olmalı". Ekranda 20 MB üstü dosya "Örnek dosya 20 MB'tan küçük olmalı; ilk 2000 satır yeterli" iletisiyle reddedilir; büyük tablo kaynağın yanında `python -m tedarik.pii` ile taranır.
- Elle seçim: "Bulunamayan kategori seçildi". Birim dışı kolon: "Yalnızca kendi biriminizin kayıtlarını değiştirebilirsiniz".

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Kişisel Veri Kategorileri (`tdr_personal_data_categories`) | Kategori ve keşif sözlüğü | `name` (tekil), `special`, `keywords`, `weak_keywords`, `active` | Değişir / kod yok |
| İlgili Kişi Grupları (`tdr_data_subject_groups`) | 10.2, 10.5, 10.6 kişi grubu listesi | `name` (tekil), `active` | Değişir / kod yok |
| Kolon kategorisi (`tdr_column_categories`) | Kolonun kategorileri | `column_id` + `category_id` (tekil), `source` (elle / öneri) | API'si yok; kabul ve elle seçimle yazılır |
| Kişisel Veri Önerileri (`tdr_pii_suggestions`) | Keşif önerisi | `confidence`, `method`, `evidence`, `status`, `decided_by`, `decided_at`, `decision_note` | Yalnızca okuma API'si / kod yok |

### Kontroller, izlenebilirlik ve raporlama
- Denetim izi: `DISCOVER` (elle veya içe aktarım sonrası, `auto` alanıyla), `ACCEPT` / `REJECT` (sınıf değişikliğiyle), `SAMPLE_STATS` (değer değil yalnızca kolon, doğrulayıcı ve oran), `CATEGORIES`.
- KVKK Panosu: "Kişisel veri kolonu", "Karar bekleyen öneri", kategori × kaynak "Kişisel veri haritası"; İşlerim'de `manage` seviyesine "Kişisel veri keşfi" satırı.
- Sağlık kontrolü "'Gizli' sınıfın altında kalan kişisel veri kolonları" (bkz. Bölüm 09).

### Diğer süreçlerle bağ ve entegrasyon
- Bölüm 09 kolon, terim, soy kütüğü ve toplayıcı girdisini sağlar. Kabul edilen kategoriler 10.2'de "Gözlenen kategoriler"i, 10.4'te faaliyet zorunluluğunu, 10.6 ve 10.9'da kişisel veri bilgisini besler.

### Açık noktalar ve öneriler
- `KVY-AN-01` **[Eksik]** Keşif yalnızca elle çalışır; içe aktarım veya toplayıcı gönderimi sonrası yeni kolonlar önerisiz kalır. Öneri: içe aktarım bitince ilgili kaynakta keşfi kendiliğinden çalıştırmak (yalnızca öneri ürettiği için güvenli). **Giderildi (2026-12-09):** Katalog içe aktarımı ve toplayıcı gönderimi bitince keşif o kaynakta kendiliğinden çalışır ve yalnızca öneri üretir; kararı yine veri yöneticisi verir. Kurum bu davranışı `privacy.discovery_on_import` politikasıyla kapatabilir (K-072 md. 1).
- `KVY-AN-02` **[Çelişki]** Kılavuz (26-kvkk "Kim ne yapar") keşif kararını Birim Kullanıcısına kapalı gösterir; kod kolonun veri alanı birimindeki Birim Kullanıcısına izin verir ve kişinin o kolonun veri yöneticisi olup olmadığına bakmaz. Öneri: kılavuzu düzeltmek; görev sınırı isteniyorsa kararı etkin veri yöneticisi veya sahiple sınırlamak. **Giderildi (2026-12-08):** Kod doğru: keşif önerisine kolonun veri alanı birimindeki Birim Kullanıcısı da karar verir (kolon yazma kapsamı). KVKK kılavuzundaki "Kim ne yapar" tablosu düzeltildi (K-061 md. 20). Görev sınırı (yalnızca veri yöneticisi) istenirse ayrı kurum kararıdır.
- `KVY-AN-03` **[Risk]** Elle kümeden özel nitelikli kategori çıkarılınca "Özel nitelikli" işareti ve yükseltilmiş sınıf düşmez; ret gerekçesi zorunlu değildir, özel nitelikli öneriler toplu retle gerekçesiz kapanabilir. Öneri: işareti kümeden yeniden hesaplamak; özel nitelikli öneri reddinde not zorunlu. **Giderildi (2026-12-08):** Elle kategori seçimi kolonun kişisel veri işaretini kümeden yeniden hesaplar (özel nitelikli kategori varsa Özel nitelikli, başka kategori varsa Kişisel, küme boşsa Yok). Gizlilik sınıfı kendiliğinden düşmez (sınıf yalnızca yükseltilir, KVY-KB-03); işaret düşüp sınıf tabanın üstünde kaldığında yanıt `class_kept` ile bunu bildirir ve ekran uyarır. Özel nitelikli öneri en az 5 karakterlik gerekçeyle reddedilir; toplu retle gerekçesiz gelen özel nitelikli öneri atlanır, ekran gerekçeyi önceden sorar (KVY-İK-09a, KVY-İK-11, K-059). Test: `tests/test_bolum10_kvkk_yz.py` (KategoriIsareti).
- `KVY-AN-04` **[Eksik]** Örnek doğrulama altı biçimle sınırlıdır; özel nitelikli veri yalnızca meta veriyle bulunur. Öneri: IPv6, pasaport, plaka gibi biçimler eklemek ve bu sınırı ekranda belirtmek. **Giderildi (2026-12-09):** Örnek doğrulamaya IPv6 adresi, Türkiye pasaport numarası ve araç plakası eklendi; aynı doğrulayıcılar tarayıcıda, `python -m tedarik.pii` komutunda ve başvuru metni denetiminde kullanılabilir. "Örnek veriyle doğrula" penceresi, özel nitelikli verinin değerden tanınamadığını ve pasaport ile plaka biçiminin başka kodlarla çakışabileceğini söyler (K-072 md. 2).

## 10.2 İşleme envanteri (VERBİS)

**Amaç.** Her kişisel veri işleme faaliyetini amacı, hukuki sebebi, kategorileri, kişi grupları, alıcıları, yurt dışı aktarımı, saklama süresi, tedbirleri ve aydınlatma metniyle kayda almak; katalogdaki tablo ve kolonlara bağlamak; eksikleri kural olarak göstermek ve VERBİS biçiminde dışa aktarmak.

**Kapsam.** Dahil: faaliyet kaydı ve durumu; kategori, kişi grubu, tablo, kolon ve veri işleyen/alıcı tedarikçi bağları; gözlenen kategorilerin benimsenmesi; envanter eksikleri; VERBİS Excel/CSV; KVKK Panosu; veri varlığı risk puanı ve risk kaydına aktarım; Firma 360 "Kişisel veri" sekmesi. Hariç: VERBİS'e çevrim içi gönderim (entegrasyon yok); aydınlatma metninin yazımı (bkz. Bölüm 08); sözleşme (bkz. Bölüm 02); risk değerlendirmesi (bkz. Bölüm 04).

**Dayanak.** KVKK md. 4 Genel ilkeler, md. 5 İşleme şartları, md. 6 Özel nitelikli veri, md. 10 Aydınlatma, md. 12 Veri güvenliği, md. 16 VERBİS; GDPR md. 30 İşleme faaliyetleri kaydı; K-029 (4), (7).

**Tetikleyiciler.** "+ İşleme faaliyeti"; KVKK Panosu veya sağlık kontrolünde envanter dışı kişisel veri; veri talebi (10.4) veya yapay zekâ sistemi (10.9) için faaliyet gereksinimi; takvimde gözden geçirme tarihi.

**Girdiler / çıktılar.** Girdi: kategori ve kişi grubu listeleri, tablo/kolonlar ve kategorileri (10.1), saklama kuralları (10.3), dokümanlar, tedarikçiler, süreçler, birimler. Çıktı: IF- kodlu faaliyet, eksik listesi, VERBİS dosyası, veri varlığı risk puanı, risk kaydı.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Tedarikçi Yöneticisi (veri koruma sorumlusu) | Tüm faaliyetleri yazar, bağlar, etkinleştirir | Yazar (tümü) |
| Birim Kullanıcısı | Sorumlu birimi kendi birimi olan faaliyeti açar, düzenler, bağlar | Yazar (yalnızca kendi birimi) |
| Denetçi, Görüntüleyici | Envanteri, eksikleri, risk puanını görür; VERBİS dosyası alır | Okur |
| Faaliyet sahibi (kayıt düzeyi, `owner`) | Faaliyet içeriğinden sorumlu; VERBİS "Sahip" sütunu | Sistem denetimi yok |
| Veri sahibi (kayıt düzeyi, tablodan) | Risk kaydına aktarılan veri varlığı riskinin sahibi olur | Sistem denetimi yok |

### Süreç akışı
```mermaid
flowchart TD
  A["Birim Kullanıcısı: + İşleme faaliyeti ile Taslak açar"] --> B["Kullanıcı: amaç, hukuki sebep, aktarım, saklama kuralı, aydınlatma metni girer"]
  B --> C["Kullanıcı: tablo, kolon, kategori, kişi grubu, veri işleyen bağlar"]
  C --> D["Sistem: eksikleri, gözlenen kategorileri, VKED gerekliliğini hesaplar"]
  D --> E{"VKED gerekli mi?"}
  E -->|Evet| F["Tedarikçi Yöneticisi: VKED başlat, bkz. 10.7"]
  E -->|Hayır| G["Kullanıcı: Etkinleştir"]
  F --> G
  G --> H{"Hukuki sebep seçili mi?"}
  H -->|Hayır| X["Sistem: etkinleştirmeyi reddeder"]
  H -->|Evet| V{"Son onaylı VKED 'İşleme yapılmamalı' mı?"}
  V -->|Evet| X
  V -->|Hayır| I["Sistem: durumu Etkin yapar"]
  I --> J["Okuyucu: VERBİS envanteri Excel olarak dışa aktarır"]
  I --> R["Kullanıcı: Kullanımdan kaldır (onaylı, geri alınmaz)"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Birim Kullanıcısı / Tedarikçi Yöneticisi | Ad, işleme amacı, sorumlu birim, faaliyet sahibi, hukuki sebepler, alıcı grupları, yurt dışı aktarım ve mekanizma, saklama ve imha kuralı, tedbirler, aydınlatma metni, profilleme / büyük ölçek / yeni teknoloji, gözden geçirme tarihi girer | IF- kodunu üretir; Taslak açar; birim kapsamını ve tarih biçimlerini denetler |
| 2 | Kullanıcı | "+ Tablo bağla", "+ Kolon bağla", kategori ve kişi grubu düzenleme, "Veri işleyenleri düzenle" (rol, "DPA imzalı", DPA hükmünü içeren sözleşme kaydı) | Listeyi verilenle eşitler; bulunamayan kaydı ve başka tedarikçinin sözleşmesini reddeder; DPA durumunu sözleşmeden hesaplar (KVY-İK-22b) |
| 3 | Kullanıcı | "Gözlenen kategoriler" sekmesinde "Eksik kategorileri envantere ekle" der | Bağlı kolonlarda görülüp envanterde olmayan kategorileri ekler |
| 4 | Tedarikçi Yöneticisi | Gerekliyse "VKED başlat" (10.7) | Gereklilik varken düğmeyi öne çıkarır |
| 5 | Kullanıcı | "Etkinleştir", sonra gerekirse "Kullanımdan kaldır" (ekran geri alınmayacağını söyleyip onay ister) | Hukuki sebep ve aktarımda ülke ister; son onaylı VKED "İşleme yapılmamalı" ise etkinleştirmeyi reddeder; durum geçişini denetler (KVY-İK-13a) |
| 6 | Okuma yetkili kullanıcı | KVKK Panosu'nda "VERBİS envanteri (Excel)" | Kullanımdan kalkmamış faaliyetleri 20 sütunla dışa aktarır; dışa aktarımı denetim izine yazar (`EXPORT`) |
| 7 | Faaliyet sahibi | Gözden geçirme zamanı gelince faaliyeti gözden geçirir, yeni tarihi girer | Tarihten `schedule.warning_days` gün önce ve tarih geçince sahibe birer hatırlatma gönderir; faaliyeti sahibin İşlerim'ine koyar (KVY-İK-22a) |

### Durumlar ve geçişler
```mermaid
stateDiagram-v2
  state "Taslak" as draft
  state "Etkin" as active
  state "Kullanımdan kalktı" as retired
  [*] --> draft : Faaliyet açıldı
  [*] --> active : Hukuki sebeple doğrudan
  [*] --> retired : Geçmiş faaliyetin aktarımı
  draft --> active : Etkinleştir
  draft --> retired : Kullanımdan kaldır
  active --> retired : Kullanımdan kaldır
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Taslak | Envanter hazırlanıyor | Yazma yetkili kullanıcı | Varsayılan |
| Etkin | Faaliyet yürürlükte; takvime girer | Yazma yetkili kullanıcı | Hukuki sebep zorunlu ve sonradan boşaltılamaz; yurt dışı aktarımda ülke zorunlu; son onaylı VKED "İşleme yapılmamalı" ise girilemez; taslağa dönmez |
| Kullanımdan kalktı | VERBİS dosyasına, panoya ve göstergelere girmez | Yazma yetkili kullanıcı | Son durumdur: yeniden açılmaz, aynı işleme için yeni faaliyet açılır; açılışta doğrudan bu durumda kaydedilebilir (geçmiş faaliyetin aktarımı) |

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| KVY-İK-13 | Faaliyet hukuki sebep (KVKK md. 5) seçilmeden "Etkin" yapılamaz; etkin faaliyette hukuki sebep boşaltılamaz (K-059). | Sistem engeller |
| KVY-İK-13a | Durum geçişleri: açılışta Taslak, Etkin veya Kullanımdan kalktı; Taslak → Etkin veya Kalktı; Etkin → Kalktı. Kalkmış faaliyet yeniden açılmaz, Etkin faaliyet taslağa dönmez (K-059). | Sistem engeller |
| KVY-İK-13b | Faaliyetin VKED kararı en son onaylanan VKED'den okunur. Karar "İşleme yapılmamalı" ise faaliyet etkinleştirilemez; zaten etkinse yüksek önemli "VKED 'İşleme yapılmamalı' kararı verdi" eksiği çıkar ve VKED eksiği kapanmaz. Önlemlerle onaylanan yeni VKED kararı değiştirir (K-059). | Sistem engeller ve işaretler |
| KVY-İK-14 | Yurt dışı aktarım işaretli ve "Etkin" faaliyette aktarılan ülkeler boş olamaz. | Sistem engeller |
| KVY-İK-15 | Standart sözleşme imza tarihi, Kurula bildirim tarihi ve gözden geçirme tarihi YYYY-AA-GG olmalıdır. | Sistem engeller |
| KVY-İK-16 | Envanter eksikleri her açılışta güncel veriden hesaplanır ve önem sırasıyla gösterilir (aşağıdaki tablo). | Sistem uyarır / işaretler |
| KVY-İK-17 | Standart sözleşmede Kurula bildirim son günü imzadan sonraki 5. iş günüdür; hafta sonu ve `privacy.holidays` listesindeki resmî tatiller atlanır. Faaliyet ekranı ve açık hesabı aynı işlevi ve aynı politikayı kullanır (KVY-AN-05, K-061 md. 15). | Politika parametresi (`privacy.transfer_notice_business_days`, 5; `privacy.holidays`, boş liste) |
| KVY-İK-18 | VKED gereklidir: beyan edilen veya bağlı kolonda gözlenen özel nitelikli kategori, profilleme, büyük ölçek, yeni teknoloji veya yeterlilik kararı dışındaki her mekanizmayla (belirlenmemiş dâhil) yurt dışı aktarım. | Sistem uyarır / işaretler |
| KVY-İK-19 | Gözlenen kategori: doğrudan bağlı kolonların ve bağlı tabloların tüm etkin kolonlarının kategorileri. | Sistem otomatik yapar |
| KVY-İK-20 | Bağlama her listeyi verilenle eşitler; bulunamayan kayıtta tüm işlem reddedilir; veri işleyen listesi en çok 200 satır, tedarikçi başına bir satır, rol Veri işleyen / Ortak veri sorumlusu / Alıcı; satıra bağlanan sözleşme kaydı o tedarikçinin sözleşmesi olmalıdır (K-072). | Sistem engeller |
| KVY-İK-21 | Birim Kullanıcısı yalnızca sorumlu birimi kendi birimi olan faaliyeti yazar ve bağlar; sorumlu birimi boş faaliyeti yazamaz. | Sistem engeller |
| KVY-İK-22 | VERBİS dışa aktarımı kullanımdan kalkmış faaliyetleri dışlar; CSV'de `=`, `+`, `-`, `@` ile başlayan hücrenin önüne kesme işareti konur. | Sistem otomatik yapar |
| KVY-İK-22a | Faaliyet sahibine gözden geçirme tarihinden `schedule.warning_days` (30) gün önce ve tarih geçince birer "İşleme faaliyetinin gözden geçirme zamanı geldi / geçti" hatırlatması gider; kullanımdan kalkmamış ve tarihi bu aralıkta olan faaliyet sahibin İşlerim'inde "Gözden geçirme zamanı gelen işleme faaliyetlerim" satırına düşer. VERBİS dışa aktarımı denetim izine `EXPORT` olarak (biçim ve satır sayısıyla) yazılır (K-072). | Sistem otomatik yapar |
| KVY-İK-22b | Tek "DPA eksik" tanımı: rolü Veri işleyen olan satırda "DPA imzalı" işaretsizse ya da bağlı sözleşme Süresi doldu veya Sona erdi durumundaysa ya da bitiş tarihi geçmişse DPA yok sayılır (`dpa`). Faaliyet eksiği, veri varlığı risk puanı, Firma 360 ve KVKK md. 12 göstergesi bu tanımı kullanır. DPA işaretli ama sözleşmeye bağlı olmayan satır düşük önemli `dpa_contract` eksiğidir (K-072). | Sistem uyarır / işaretler |
| KVY-İK-22c | Aydınlatma metni bağlı olsa da doküman Yayımlandı durumunda değilse `notice` eksiği çıkar (K-072). | Sistem uyarır / işaretler |
| KVY-İK-23 | Veri varlığı risk puanı: hassasiyet (5 özel nitelikli; 4 kritik kolonlu veya Çok gizli tablodaki kişisel veri; 3 kişisel; 2 sınıflı; 1 diğer), hacim (satır sayısından 1–5; bilinmiyorsa kişisel veride 3, değilse 2), etki = yuvarla((2 × hassasiyet + hacim) / 3), olasılık = 1 + yönetişim açığı (en çok 5), puan = etki × olasılık; seviye risk kriterlerinden (bkz. Bölüm 04). Açıklar: sahip yok; kişisel veride ayrıca envanterde değil, Gizli altında, etkin saklama kuralı yok (yalnızca tablonun kendi etkin kuralı sayılır; faaliyetin kuralı tabloya geçmez, KVY-AN-13), DPA'sız veri işleyen (KVY-İK-22b), mekanizmasız aktarım. | Politika parametresi (`privacy.risk_volume_buckets`) ve sistem otomatik yapar |
| KVY-İK-24 | "Risk kaydına aktar" risk modülü açıkken ve risk kaydı yazma yetkisiyle çalışır; tablo başına bir açık risk olabilir; risk puan, açıklar ve veri sahibiyle "privacy" kategorisinde açılır. | Sistem engeller |

Envanter eksikleri (KVY-İK-16):

| Anahtar | Koşul | Önem |
|---|---|---|
| `legal_basis` | Hukuki sebep seçilmemiş | Yüksek |
| `balance_test` | Meşru menfaat seçili, denge testi açıklaması boş | Orta |
| `special_basis` | Özel nitelikli kategori var, md. 6 hukuki sebebi yok | Yüksek |
| `categories` / `subjects` | Kategori / ilgili kişi grubu seçilmemiş | Orta |
| `retention` | Saklama ve imha kuralı bağlanmamış veya bağlı kural pasif | Yüksek |
| `notice` | Aydınlatma metni bağlanmamış veya bağlı doküman yayımlanmamış (KVY-İK-22c) | Orta |
| `dpa` | Veri işleyenle DPA yok veya bağlı sözleşmenin süresi dolmuş ya da sözleşme sona ermiş (KVY-İK-22b) | Orta |
| `dpa_contract` | DPA işaretli, sözleşme kaydına bağlı değil | Düşük |
| `transfer` | Yurt dışı aktarım var, mekanizma yok veya "Belirlenmedi" | Yüksek |
| `transfer_notice` | Standart sözleşmede imza veya Kurula bildirim tarihi yok | Yüksek |
| `transfer_late` | Kurula bildirim son günden sonra | Orta |
| `measures` | Teknik ve idari tedbirler yazılmamış | Düşük |
| `dpia` | VKED gerekli, onaylı VKED yok | Orta |
| `dpia_do_not_proceed` | Son onaylı VKED "İşleme yapılmamalı" dedi (K-059) | Yüksek |
| `dpia_reassess` | Onaylı VKED'den sonra faaliyete risk artıran değişiklik geldi (KVY-İK-65b) | Orta |
| `dpia_review` | Onaylı VKED'nin gözden geçirme tarihi geçti (KVY-İK-65b) | Orta |
| `review` | Gözden geçirme tarihi geçmiş | Düşük |
| `categories_mismatch` | Bağlı kolonlarda envanterde olmayan kategori | Orta |

### Kabuller
- `KVY-KB-04` Platform VERBİS'e gönderim yapmaz; dışa aktarım sütunları VERBİS alanlarını izler, kayıt elle aktarılır (K-029 (4)).
- `KVY-KB-05` Tabloya bağlanan faaliyet tablonun tüm kişisel veri kolonlarını kapsar; kolon bağı yalnızca o kolonu kapsar.
- `KVY-KB-06` DPA, faaliyet–tedarikçi satırında işaret ve DPA hükmünü içeren sözleşme kaydıyla (Bölüm 02) tutulur; DPA metninin içeriği platformda incelenmez, geçerlilik sözleşmenin durumundan ve bitiş tarihinden okunur (K-072).

### Varsayımlar
- `KVY-V-03` Kategori adları VERBİS kategorileriyle aynı tutulur. Geçersizse: VERBİS'e aktarımda yeniden eşleme gerekir.
- `KVY-V-04` Tablonun satır sayısı etkilenebilecek kişi sayısına yaklaşık göstergedir. Geçersizse: hacim puanı ve risk sıralaması yanıltır.
- `KVY-V-05` Sorumlu birim ve faaliyet sahibi gerçek sorumluluğu yansıtır. Geçersizse: Birim Kullanıcısı kapsamı yanlış birime düşer, gözden geçirme kimseye kalmaz.

### İstisnalar ve hata durumları
- "Faaliyeti etkinleştirmeden önce hukuki sebebi seçin (KVKK md. 5)"; "Etkin faaliyette hukuki sebep boş olamaz (KVKK md. 5)"; "Kullanımdan kalkmış faaliyet yeniden açılamaz; yeni faaliyet açın"; "Etkin faaliyet taslağa dönemez; değişikliği etkin faaliyette yapın"; "Onaylı VKED (kod) 'İşleme yapılmamalı' kararı verdi; faaliyet etkinleştirilemez…"; "Yurt dışı aktarımda alıcı ülkeleri yazın"; "Sözleşme tarihi geçerli bir tarih olmalı" (Kurula bildirim ve gözden geçirme tarihinde de).
- Bağlama: "(kaynak adı): bulunamayan kayıt seçildi", "Veri işleyen listesi bekleniyor", "Rol veri işleyen, ortak veri sorumlusu veya alıcı olmalı", "Değişiklik yok".
- Risk aktarımı: "Risk modülü kapalı", "Bu veri varlığı için açık risk var: (kod)".

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| İşleme Faaliyetleri (VERBİS) (`tdr_processing_activities`) | Faaliyet kaydı | `purpose`, `legal_basis`, `special_legal_basis`, `legal_basis_note`, `recipients`, `foreign_transfer`, `transfer_countries`, `transfer_mechanism`, `transfer_signed_on`, `transfer_notified_on`, `retention_rule_id`, `security_measures`, `notice_document_id`, `profiling`, `large_scale`, `new_technology`, `org_unit_id`, `owner`, `status`, `review_date` | Değişir / IF- |
| Eşleme tabloları (`tdr_processing_categories`, `_subjects`, `_columns`, `_tables`) | Faaliyet ↔ kategori, kişi grubu, kolon, tablo | `activity_id` + hedef (tekil) | API'si yok; bağlama uç noktasıyla |
| Veri işleyen / alıcı (`tdr_processing_processors`) | Faaliyetteki tedarikçi | `supplier_id`, `role`, `dpa_signed`, `contract_id` (DPA'yı içeren sözleşme, K-072), `note` | API'si yok |
| Riskle ilişkili veri varlıkları (`tdr_risk_data_tables`) | Risk kaydına aktarılan tablo | `risk_id`, `table_id` | API'si yok |

### Kontroller, izlenebilirlik ve raporlama
- Denetim izi: açma, güncelleme, `LINK` (bağlama, gözlenen kategori ekleme), `RAISE_RISK`, VERBİS dışa aktarımında `EXPORT`. Hatırlatma "İşleme faaliyetinin gözden geçirme zamanı geldi / geçti" (faaliyet sahibine).
- KVKK Panosu: "Envanter dışı kişisel veri", faaliyetlerin eksik sayısı, "En riskli veri varlıkları" (ilk 10 kişisel veri tablosu).
- Sağlık kontrolü: "İşleme envanterinde olmayan kişisel veri kolonları" ve "Yüksek önemli eksiği olan işleme faaliyetleri" (ikisi de yüksek). GRC takvimi: Etkin faaliyetin gözden geçirme tarihi; İşlerim "Gözden geçirme zamanı gelen işleme faaliyetlerim".
- Tablo ekranı "Kişisel veri ve risk" paneli; Firma 360 "Kişisel veri" sekmesi (faaliyetler, DPA durumu ve bağlı sözleşme, barındırılan veri kaynakları).

### Diğer süreçlerle bağ ve entegrasyon
- Bölüm 08 aydınlatma metni ve süreç; Bölüm 09 veri alanı, tablo, kolon ve sahiplik; Bölüm 02 veri işleyen tedarikçi; Bölüm 04 risk kaydı ve kriterleri.
- Bölüm içinde: 10.3 saklama kuralı, 10.4 talep amacı, 10.5 tablo önerisi, 10.6 kişi grupları, 10.7 VKED, 10.8 göstergeler, 10.9 sistemin faaliyet bağı.

### Açık noktalar ve öneriler
- `KVY-AN-05` **[Çelişki]** Bildirim son günü faaliyet ekranında politikadan, eksik hesabında sabit 5 iş gününden hesaplanır; iş günü hesabı resmî tatili atlamaz. Öneri: eksik hesabında politikayı kullanmak; tatil takvimini veri olarak tutmak. **Giderildi (2026-12-08):** İş günü hesabı hafta sonunun yanında `privacy.holidays` politikasındaki resmî tatilleri de atlar; liste YYYY-AA-GG biçiminde doğrulanır. Faaliyet ekranı ve açık hesabı aynı işlevi (`transfer_notice_deadline`) ve aynı süre politikasını kullanır (KVY-İK-17, K-061 md. 15). Test: `tests/test_bolum06_10_celiski.py` (ResmiTatil).
- `KVY-AN-06` **[Risk]** Etkin faaliyette hukuki sebep sonradan boşaltılabilir; kullanımdan kalkmış faaliyet API ile yeniden "Etkin" yapılabilir. Öneri: durum geçişlerini iş akışı korumasına almak; etkin faaliyette hukuki sebebin silinmesini engellemek. **Giderildi (2026-12-08):** Faaliyet durumu iş akışıyla sınırlıdır: açılışta Taslak, Etkin veya Kullanımdan kalktı (geçmiş faaliyet aktarımı); Taslak → Etkin veya Kalktı; Etkin → Kalktı. Kalkmış faaliyet yeniden açılmaz, Etkin faaliyet taslağa dönmez ve hukuki sebebi boşaltılamaz. Ekrandaki "Kullanımdan kaldır" geri alınmayacağını söyleyip onay ister (KVY-İK-13, KVY-İK-13a, K-059). Test: `tests/test_bolum10_kvkk_yz.py` (FaaliyetDurumu).
- `KVY-AN-07` **[Eksik]** DPA yalnızca onay kutusudur; aydınlatma metni eksiği yalnızca bağın varlığına bakar, dokümanın yayımlanmış olması aranmaz. Öneri: veri işleyen satırını sözleşme kaydına (Bölüm 02) bağlamak; yayımlanmamış dokümanı eksik saymak. **Giderildi (2026-12-09):** Veri işleyen satırı DPA hükmünü içeren tedarikçi sözleşmesine bağlanır; sözleşmenin süresi dolar veya sözleşme sona ererse DPA yok sayılır ve bu tek tanımı faaliyet eksiği, risk puanı, Firma 360 ve KVKK md. 12 göstergesi birlikte kullanır. Bağlı aydınlatma metni yayımlanmamışsa da `notice` eksiği çıkar; kurallar KVY-İK-22b ve 22c'dedir (K-072 md. 3).
- `KVY-AN-08` **[Eksik]** Gözden geçirme tarihi için hatırlatma ve İşlerim satırı yoktur; VERBİS dışa aktarımı denetim izine yazılmaz (yapay zekâ dışa aktarımı yazılır). Öneri: faaliyet sahibine hatırlatma; dışa aktarıma `EXPORT` kaydı. **Giderildi (2026-12-09):** Faaliyet sahibine gözden geçirme tarihi yaklaşınca ve geçince hatırlatma gider; faaliyet sahibin İşlerim'inde görünür. VERBİS dışa aktarımı denetim izine `EXPORT` olarak yazılır (K-072 md. 4).
- `KVY-AN-09` **[Çelişki]** Kılavuz (26-kvkk) KVKK Panosu "Süreli işler" bölümünde ihlallerin ve gözden geçirmelerin göründüğünü söyler; ekran yalnızca periyodik imha, onay bekleyen VKED, başvuru ve veri taleplerini gösterir. Öneri: kılavuzu düzeltmek veya ihlal ve gözden geçirme satırlarını eklemek. **Giderildi (2026-12-08):** Kılavuz düzeltildi: KVKK Panosu "Süreli işler" periyodik imhayı, onay bekleyen VKED'leri, ilgili kişi başvurularını ve kişisel veri taleplerini gösterir; ihlal süresi KVKK İHLALİ bandında ve ihlal kaydında izlenir (K-061 md. 20).

## 10.3 Saklama ve imha

**Amaç.** Kişisel veri için saklama sürelerini kural olarak tanımlamak, kuralları tablo ve faaliyetlere bağlamak, periyodik imhayı politikadaki aralıkla planlayıp sonucunu değiştirilemez biçimde kayda almak.

**Kapsam.** Dahil: saklama ve imha kuralları, tabloya ve faaliyete bağlama, periyodik imha kaydı, kapsam oluşturma, kalem sonuçları, dört göz denetimli tamamlama, gerekçeli iptal, gecikme izleme. Hariç: kaynak sistemdeki fiili silme, yok etme veya anonimleştirme (platform dışı); imha kanıtı (bkz. Bölüm 06); saklama ve imha politikası dokümanı (bkz. Bölüm 08).

**Dayanak.** KVKK md. 4 Genel ilkeler, md. 7 Silme, yok etme veya anonim hâle getirme; K-009, K-029 (6).

**Tetikleyiciler.** Yeni veri varlığı veya faaliyet; sağlık kontrolünde "Periyodik imha gecikti veya planlanmadı"; takvimde sonraki son tarih; "+ Periyodik imha".

**Girdiler / çıktılar.** Girdi: saklama kuralları, kurala bağlı tablolar, kalem sonuçları, imha özeti, isteğe bağlı kanıt. Çıktı: IMH- kodlu tamamlanmış imha kaydı, sonraki son tarih, imha edilen kayıt toplamı.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Tedarikçi Yöneticisi | Kural tanımlar; imha kaydı açar, kapsam oluşturur, kalem sonucu girer, tamamlar | Yazar (`manage`) |
| Birim Kullanıcısı | Kendi biriminin tablosuna (Bölüm 09) ve faaliyetine kural bağlar | Kural ve imha kaydı yazamaz; okur |
| Denetçi, Görüntüleyici | Kural ve imha kayıtlarını görür | Okur |
| İmha sorumlusu (kayıt düzeyi, `owner`) | Açık imha kaydını İşlerim'de görür | Sistem denetimi yok |

### Süreç akışı
```mermaid
flowchart TD
  A["Tedarikçi Yöneticisi: saklama ve imha kuralı tanımlar"] --> B["Veri sahibi: kuralı tabloya bağlar"]
  B --> C["Tedarikçi Yöneticisi: + Periyodik imha ile Planlandı kaydı açar"]
  C --> D["Tedarikçi Yöneticisi: Kapsamı oluştur"]
  D --> E["Sistem: etkin kurala bağlı tabloları kalem yapar, Yürütülüyor yapar"]
  E --> F["Kaynak sistem ekibi: süresi dolan kayıtları platform dışında imha eder"]
  F --> G["Tedarikçi Yöneticisi: her kalemde sonuç ve kayıt sayısı girer"]
  G --> H{"Bekleyen kalem var mı?"}
  H -->|Evet| G
  H -->|Hayır| Q{"Tamamlayan, kaydın sorumlusu ve sonuç giren kişiden farklı mı; politika istiyorsa tutanak bağlı mı?"}
  Q -->|Hayır| Y["Sistem: tamamlamayı reddeder; başka bir veri koruma yetkilisi tamamlar"]
  Q -->|Evet| I["İkinci veri koruma yetkilisi: imha özetini yazar, Tamamla"]
  I --> K{"Yapılamadı kalem var mı?"}
  K -->|Evet| L["Sistem: kalem başına bulgu (KVKK md. 7) ve DÖF açar, kaleme bağlar"]
  K -->|Hayır| J["Sistem: Tamamlandı yapar, kilitler, sonraki son tarihi hesaplar"]
  L --> J
  C -.-> Z["Tedarikçi Yöneticisi: yanlış açılan veya gereksiz kaydı İptal et, gerekçe"]
  Z --> Z2["Sistem: İptal yapar, kilitler; takvimi karşılamış saymaz"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Tedarikçi Yöneticisi | Saklama ve İmha Kuralları'nda ad, kategori, dayanak, süre ve birimi, süre başlangıcı (olay), imha yöntemi, sahip girer | Sürenin 1 ile üst sınır (100 yıl karşılığı) arasında tamsayı olduğunu denetler; SS- kodunu üretir |
| 2 | Yazma yetkili kullanıcı | Kuralı tabloya (tablo "Düzenle") ve faaliyete bağlar | Birim kapsamını denetler |
| 3 | Tedarikçi Yöneticisi | "+ Periyodik imha" ile başlık, planlanan tarih, sorumlu girer | IMH-YIL- kodunu üretir; durum Planlandı |
| 4 | Tedarikçi Yöneticisi | "Kapsamı oluştur" (açık kayıtta tekrarlanabilir) | Kaldırılmamış, etkin kurala bağlı her tabloyu bir kez kalem yapar; yöntemi kuraldan kopyalar; durumu Yürütülüyor yapar |
| 5 | Tedarikçi Yöneticisi | Kalemde sonuç, yöntem, kayıt sayısı, not girer | Sayının negatif olmadığını denetler; "Yapılamadı" sonucunda nedeni (not, en az 10 karakter) ister; güncelleyeni yazar |
| 6 | Kaydın sorumlusu ve sonuç girenler dışındaki veri koruma yetkilisi (varsayılan dört göz) | Kanıt bağlar (politika `evidence` veya `both` ise zorunlu); "Tamamla" der, özeti yazar (pencere tamamlama engellerini, yapılamayan kalemleri ve açılacak DÖF'leri önceden söyler) | Kalem varlığını, bekleyen kalem olmadığını, özet uzunluğunu ve tamamlama denetimini (KVY-İK-32) denetler; GRC modülü açıksa "Yapılamadı" kalem başına bulgu ve DÖF açar (KVY-İK-30a); gerçekleştireni ve zamanı yazar; açılan DÖF kodlarını bildirir |
| 7 | Tedarikçi Yöneticisi / Yönetici | Yanlış açılan veya gereksiz kalan açık kayıtta "İptal et", gerekçe (en az 10 karakter) | Yalnızca Planlandı veya Yürütülüyor kaydı İptal yapar; gerekçeyi, iptal edeni ve zamanı yazar; kayıt ve kalemleri kilitlenir (KVY-İK-29a) |

### Durumlar ve geçişler
```mermaid
stateDiagram-v2
  state "Planlandı" as planned
  state "Yürütülüyor" as in_progress
  state "Tamamlandı" as completed
  state "İptal" as cancelled
  [*] --> planned : Kayıt açıldı
  planned --> in_progress : Kapsamı oluştur
  in_progress --> completed : Tamamla
  planned --> cancelled : İptal et
  in_progress --> cancelled : İptal et
  cancelled --> [*]
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Planlandı | Kapsam yok | Sistem (açılış) | Durum alanı sunucuda yazılır |
| Yürütülüyor | Kalemler oluştu | Sistem ("Kapsamı oluştur") | Yalnızca açık kayıtta |
| Tamamlandı | İmha kayda geçti; değişmez | Tamamlama denetimini geçen yazma yetkili kullanıcı ("Tamamla") | En az bir kalem, bekleyen kalem yok, özet ≥ 10 karakter; KVY-İK-32 |
| İptal | Yanlış açılan veya gereksiz kalan kayıt kapatıldı; değişmez | Yazma yetkili kullanıcı ("İptal et") | Planlandı veya Yürütülüyor iken, gerekçe ≥ 10 karakter; takvimi karşılamaz (KVY-İK-29a) |

Kalem sonucu Bekliyor, İmha edildi, Süresi dolan kayıt yok veya Yapılamadı olur; kayıt tamamlanana kadar değişebilir. "Yapılamadı" kalemin Not sütununda tamamlamadan sonra açılan DÖF'ün bağlantısı görünür.

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| KVY-İK-25 | Saklama kuralında süre değeri, birimi (Gün, Ay, Yıl), süre başlangıcı ve imha yöntemi (Silme, Yok etme, Anonim hale getirme) zorunludur. Süre tamsayıdır ve 1 ile birimin üst sınırı (36 500 gün, 1 200 ay, 100 yıl) arasındadır (K-059). | Sistem engeller |
| KVY-İK-26 | Kapsam, kaldırılmamış ve etkin kurala bağlı tablolardır; tablo kayıtta bir kez kalem olur; faaliyetin kuralı kapsamı belirlemez. Bu "etkin saklama kuralı" tanımı risk puanı, boşluk göstergesi ve imha durumuyla ortaktır (`privacy.active_retention_rules`, K-061 md. 14). | Sistem otomatik yapar |
| KVY-İK-27 | Kalem yalnızca Planlandı veya Yürütülüyor kayda eklenir; kayıt sayısı negatif olamaz; "Yapılamadı" sonucu en az 10 karakterlik neden notu ister (K-059). | Sistem engeller |
| KVY-İK-28 | Kayıt; kalem yoksa, bekleyen kalem varsa veya özet 10 karakterden kısaysa tamamlanamaz. | Sistem engeller |
| KVY-İK-29 | Tamamlanan veya iptal edilen kayıt ve kalemleri değiştirilemez. | Sistem engeller (kaydetme kancası) |
| KVY-İK-29a | Açık (Planlandı veya Yürütülüyor) imha kaydı en az 10 karakterlik gerekçeyle iptal edilir; gerekçe, iptal eden ve zaman sunucuda yazılır. İptal edilen kayıt değiştirilemez ve "planlanmadı" uyarısını bastırmaz (K-072). | Sistem engeller |
| KVY-İK-30 | Sonraki son tarih = son tamamlanan imha + aralık (ay sonu taşması düzeltilir). Aralık 1–6 ay arasında tamsayıdır (imha yönetmeliği md. 11); politika ekranı aralık dışı değeri reddeder (K-059). | Politika parametresi (`privacy.disposal_interval_months`, 6) |
| KVY-İK-30a | GRC modülü açıksa tamamlamada her "Yapılamadı" kalem için yüksek önemli öz değerlendirme bulgusu (KVKK kuruluysa md. 7'ye bağlı) ve ona bağlı yüksek öncelikli DÖF açılır; sorumlu imha kaydının sorumlusu (yoksa tamamlayan), süre politikadan; DÖF kaleme bağlanır ve kayıt kilitlenmeden önce yazılır (K-059). | Sistem otomatik yapar; politika parametresi (`privacy.disposal_failed_action_days`, 30; 1–180) |
| KVY-İK-31 | Etkin saklama kuralı bağlı tablo varsa (pasif kurallı tablo kapsam sayılmaz): son tarih geçtiyse "gecikti", hiç tamamlanmış ve açık kayıt yoksa "planlanmadı"; ikisi de yüksek önemli sağlık kontrolüne düşer. | Sistem uyarır / işaretler |
| KVY-İK-32 | Tamamlama denetimi politikadan okunur: `four_eyes` (varsayılan) — tamamlayan, kaydın sorumlusu ve kalem sonucu giren kişilerden farklıdır; `evidence` — imha tutanağı kanıt olarak bağlıdır; `both` — ikisi; `none` — denetim yok. İmha ekranı engelleri "Tamamla" penceresinde önceden gösterir (K-072). | Sistem engeller; politika parametresi (`privacy.disposal_completion_control`, `four_eyes`) |

### Kabuller
- `KVY-KB-07` Platform imhayı yapmaz, kaydını tutar; fiili işlem kaynak sistemdedir (K-028, K-029).
- `KVY-KB-08` İmha birimi tablodur; tablo başına tek saklama kuralı vardır.
- `KVY-KB-09` Tamamlanan imha kaydı değişmez ve silinemez; ekrandaki "en az 3 yıl saklanır" ifadesi buna dayanır (K-009, K-029 (6)).

### Varsayımlar
- `KVY-V-06` Kalem sonucunu giren kişi fiili imhayı doğrulamıştır. Geçersizse: kayıt fiili durumu yansıtmaz; dört göz yalnızca kaydı kapatan kişiyi ayırır, kanıt politika `evidence` veya `both` değilse zorunlu olmadığından denetimde doğrulanamaz.
- `KVY-V-07` Bir tablodaki kayıtların saklama süresi tektir ve süre başlangıcı kaynakta izlenebilir. Geçersizse: farklı süreli kayıtlar tablo düzeyinde ayrılamaz; süresi dolan kayıt belirlenemez.

### İstisnalar ve hata durumları
- "Saklama süresi 1–100 yıl arasında tamsayı olmalı" (gün ve ay için kendi sınırıyla); "Periyodik imha aralığı (ay) 1–6 arasında tamsayı olmalı (imha yönetmeliği md. 11: en çok 6 ay)"; "İmha yapılamadıysa nedenini not olarak yazın (en az 10 karakter)".
- "Kalem yalnızca açık imha kaydına eklenir"; "İmha kaydı açık değil"; "Önce kapsamdaki tabloları ekleyin"; "Bekleyen kalem var: her tablo için sonucu girin"; "İmha özetini yazın (ne, hangi yöntemle, kim tarafından imha edildi)".
- "Tamamlanan veya iptal edilen imha kaydı değiştirilemez (en az 3 yıl saklanır)"; "Tamamlanan imha kaydının kalemleri değiştirilemez"; "Kayıt sayısı negatif olamaz".
- Tamamlama denetimi: "Dört göz: imha kaydının sorumlusu veya kalem sonuçlarını giren kişi tamamlayamaz; başka bir veri koruma yetkilisi tamamlar"; "İmha tutanağını kanıt olarak bağlayın (Düzenle → Kanıt)". İptal: "Yalnızca açık imha kaydı iptal edilir"; "İptal gerekçesini yazın (en az 10 karakter)".
- Kurala bağlı tablo yoksa "Kapsamı oluştur" kalem eklemeden kaydı Yürütülüyor yapar; kayıt kalemsiz tamamlanamaz.

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Saklama ve İmha Kuralları (`tdr_retention_rules`) | Süre ve yöntem | `category_id`, `legal_reference`, `period_value`, `period_unit`, `trigger_event`, `disposal_method`, `owner`, `active` | Değişir / SS- |
| Periyodik İmha (`tdr_disposal_runs`) | İmha dönemi | `planned_date`, `owner`, `status`, `summary`, `evidence_id`, `performed_by`, `completed_at`, `cancel_reason`, `cancelled_by`, `cancelled_at` (sunucu, K-072) | Tamamlanınca veya iptal edilince değişmez (tetikleyici) / IMH-YIL- |
| İmha kalemleri (`tdr_disposal_items`) | Tablo başına sonuç | `run_id` + `table_id` (tekil), `rule_id`, `method`, `outcome`, `record_count`, `note`, `action_id` (yapılamayan kalemin DÖF'ü), `updated_by` | Kayıt tamamlanınca değişmez / kod yok |

### Kontroller, izlenebilirlik ve raporlama
- Denetim izi: `GENERATE`, `COMPLETE` (açılan DÖF'lerle), `CANCEL` (gerekçeyle), kalem güncellemeleri; yapılamayan kalem için bulgu ve DÖF `CREATE` kayıtları. Sağlık kontrolü "Periyodik imha gecikti veya planlanmadı" (yüksek).
- Yapılamayan imha bulguları KVKK md. 7 maddesinde boşluk analizine (10.8) ve DÖF takibine (Bölüm 05) girer.
- GRC takvimi: planlanan tarih ve "Periyodik imha son tarihi"; İşlerim "Periyodik imha işlerim"; KVKK Panosu "Süreli işler"de imha durumu.
- İmha ekranı: kalem, bekleyen ve imha edilen kayıt toplamı; "Periyodik imha takvimi" paneli. Boşluk analizinde "Periyodik imha" ve saklama göstergeleri (10.8).

### Diğer süreçlerle bağ ve entegrasyon
- Bölüm 09 tabloya kural bağlama; Bölüm 06 kanıt; Bölüm 05 bulgu ve DÖF (yapılamayan kalem). 10.2'de kural envanter eksiğini ve VERBİS saklama sütunlarını besler. 10.5 silme başvurusu ile imha kaydı arasında bağ yoktur.

### Açık noktalar ve öneriler
- `KVY-AN-10` **[Eksik]** Tamamlamada dört göz yoktur ve kanıt zorunlu değildir; tek kişi kaydı açıp kapatabilir. Öneri: tamamlamayı sorumludan farklı bir veri koruma rolünün onayına bağlamak veya imha tutanağını zorunlu kılmak. **Giderildi (2026-12-09):** Periyodik imhayı kaydın sorumlusu veya kalem sonuçlarını giren kişi tamamlayamaz; başka bir veri koruma yetkilisi tamamlar. Kurum `privacy.disposal_completion_control` politikasıyla bunun yerine veya yanında imha tutanağını zorunlu kılabilir ya da `none` ile denetimi kapatabilir (K-072 md. 5).
- `KVY-AN-11` **[Eksik]** "İptal" durumu tanımlı ama ulaşılamaz; yanlış açılan kayıt açık kalır ve "planlanmadı" uyarısını bastırır. Öneri: gerekçeli iptal eylemi. **Giderildi (2026-12-09):** Açık imha kaydı "İptal et" ile en az 10 karakterlik gerekçeyle iptal edilir; gerekçe, iptal eden ve zaman kayda yazılır ve kayıt kilitlenir. İptal edilen kayıt periyodik imha takvimini karşılamaz (K-072 md. 6).
- `KVY-AN-12` **[Risk]** Değişmezlik `immutable=True` tetikleyicisiyle değil, yalnızca kullanıcı adına çalışan kancayla sağlanır; sistem yolları ve doğrudan veritabanı erişimi kapsanmaz. Öneri: tamamlanan kayıtları veritabanı tetikleyicisiyle korumak. **Giderildi (2026-12-07):** `Resource.locked_when` ile tamamlanmış veya iptal edilmiş imha çalıştırması ve kalemleri veritabanı tetikleyicisiyle kilitlenir; kilit sistem yollarını ve doğrudan veritabanı erişimini de kapsar (K-048).
- `KVY-AN-13` **[Çelişki]** "Saklama süresi var" üç yerde farklıdır: risk puanı bağlı faaliyetin kuralını da sayar; boşluk göstergesi ve imha kapsamı yalnızca tablonun kuralına bakar; imha durumu pasif kurallı tabloyu kapsamda sayar, kapsam oluşturma almaz. Öneri: tek "etkin saklama kuralı" tanımı. **Giderildi (2026-12-08):** Tek "etkin saklama kuralı" tanımı: kaydın kendisine bağlı ve etkin kural (`privacy.active_retention_rules`). Risk puanı faaliyetin kuralını artık tablo için saymaz; boşluk göstergesi, imha kapsamı ve imha durumu pasif kuralı yok sayar; faaliyetin pasif kuralı da açık olarak görünür (KVY-İK-23, 26, 31; K-061 md. 14). Test: `tests/test_bolum06_10_celiski.py` (EtkinSaklamaKurali).
- `KVY-AN-14` **[Risk]** Aralık politikası ve süre değeri doğrulanmaz (6 aydan uzun aralık, sıfır veya negatif süre girilebilir); "Yapılamadı" kalemle kayıt takip kaydı açılmadan tamamlanır. Öneri: politika doğrulayıcısı, pozitif süre denetimi, başarısız kalemde gerekçe ve DÖF. **Giderildi (2026-12-08):** Saklama süresi 1 ile birimin üst sınırı (36 500 gün, 1 200 ay, 100 yıl) arasında tamsayı olmalıdır; imha aralığı politikası 1–6 ay dışında reddedilir. "Yapılamadı" kalem en az 10 karakterlik neden ister; GRC modülü açıkken tamamlamada her yapılamayan kalem için KVKK md. 7'ye bağlı yüksek önemli öz değerlendirme bulgusu ve ona bağlı DÖF açılır, DÖF kaleme bağlanır ve imha ekranında görünür; süre `privacy.disposal_failed_action_days` politikasındadır (KVY-İK-25, 27, 30, 30a, K-059). Test: `tests/test_bolum10_kvkk_yz.py` (Imha).

## 10.4 Veri talepleri

**Amaç.** Katalogdaki bir tabloya erişim, veri çıkarma, maskeleme, anonimleştirme veya takma adlandırma isteklerini ve ilgili kişi başvurusundan doğan silme ve düzeltme görevlerini amaç sınırlaması ve dört gözle yönetmek.

**Kapsam.** Dahil: talep kaydı, kolon seçimi, veri sahibinin onayı veya reddi, teknik sorumlunun yöntemli uygulaması, bitişte erişimin geri alınması, iptal; başvurudan açılan silme ve düzeltme görevleri (10.5). Hariç: yetkinin veya kopyanın kaynakta fiilen verilmesi (platform dışı); erişim gözden geçirme (bkz. Bölüm 05); ilgili kişi başvuruları (10.5).

**Dayanak.** KVKK md. 4 Genel ilkeler, md. 5 İşleme şartları, md. 12 Veri güvenliği; K-029 (8).

**Tetikleyiciler.** Veri Talepleri ekranında "+ Yeni" veya tablo ekranında "Veri talebi" düğmesi; ilgili kişi başvurusunda "Tablo görevlerini aç" (10.5); bitiş tarihinin yaklaşması.

**Girdiler / çıktılar.** Girdi: tablo, tür, amaç, işleme faaliyeti, hedef ortam, erişim bitiş tarihi, kolonlar. Çıktı: VT- kodlu talep, karar, uygulama yöntemi ve notu, geri alma kaydı, talep edene bildirim.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Birim Kullanıcısı | Kendi birimi adına talep açar, kolon seçer, kendi talebini iptal eder | Yazar (kendi birimi; tek birimi varsa birim kendiliğinden atanır) |
| Tedarikçi Yöneticisi, Yönetici | Talep açar; kendi talebi dışındakilere karar verir; onaylı talebi uygular; iptal eder | Yazar; karar ve uygulama `manage` seviyesinden |
| Denetçi, Görüntüleyici | Talepleri görür | Okur; talep açamaz |
| Talep eden (`requested_by`) | Kolonları seçer, iptal eder; karar bildirimi alır | Sunucu yazar |
| Veri sahibi (tablonun etkin sahibi) | Onaylar veya reddeder | Ad eşleşmesiyle; sistem rolü aranmaz |
| Teknik sorumlu (tablonun etkin teknik sorumlusu) | Onaylı talebi uygular | Ad eşleşmesiyle; sistem rolü aranmaz |

### Süreç akışı
```mermaid
flowchart TD
  A["Talep eden: tablo, tür, amaç girer"] --> B{"Erişim veya çıkarma ve tabloda kişisel veri var mı?"}
  B -->|Evet| C{"İşleme faaliyeti seçildi mi?"}
  C -->|Hayır| X["Sistem: talebi reddeder"]
  C -->|Evet| E{"Faaliyet etkin ve tabloyu kapsıyor mu?"}
  E -->|Hayır| X
  E -->|Evet| D{"Erişim veya çıkarmada bitiş tarihi geçerli mi?"}
  B -->|Hayır| D
  D -->|Hayır| X
  D -->|Evet| F["Sistem: VT kodlu talebi Onay bekliyor açar"]
  F --> G["Talep eden: Kolonları seç"]
  G --> H{"Veri sahibi: onaylıyor mu?"}
  H -->|Hayır| I["Veri sahibi: Reddet, gerekçe"]
  H -->|Evet| J["Veri sahibi: Onayla (sistem kuralları yeniden denetler)"]
  I --> K["Sistem: talep edene bildirim gönderir"]
  J --> K
  J --> L["Teknik sorumlu: platform dışında uygular, yöntemi seçip Uygulandı der"]
  L --> M{"Bitiş tarihi var mı?"}
  M -->|Evet| N["Sistem: bitişten 3 gün önce ve bitişte teknik sorumluya ve talep edene hatırlatır"]
  N --> O["Teknik sorumlu: erişimi kaynakta kaldırır, Erişim geri alındı der"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Talep eden | Tür (Erişim, Veri çıkarma, Maskeleme, Anonimleştirme, Takma adlandırma; Silme ve Düzeltme başvurudan açılır, 10.5), tablo, amaç, işleme faaliyeti, hedef ortam, erişim bitiş tarihi, birim girer | Talep edeni yazar; faaliyet (zorunluluk, Etkin olma, tabloyu kapsama) ve bitiş tarihi kurallarını denetler; VT-YIL- kodunu üretir. Onay bekliyor iken her değişiklikte aynı kurallar birleşik kayıtta yeniden çalışır |
| 2 | Talep eden | "Kolonları seç" (seçmezse tüm tablo istenmiş görünür) | Talep eden veya `manage`; yalnızca Onay bekliyor iken; kolon tabloya ait olmalı |
| 3 | Veri sahibi / `manage` | "Onayla" (not isteğe bağlı) veya "Reddet" (gerekçe) | Talep edeni ve yetkisizi engeller; onayda 1. adımın kurallarını yeniden çalıştırır (faaliyet bu arada kullanımdan kalkmış veya tablo bağı kaldırılmışsa onay reddedilir); karar vereni ve zamanı yazar; bildirimi kuyruğa alır |
| 4 | Teknik sorumlu / `manage` | Kaynakta uygular, "Uygulandı" der, uygulama yöntemini seçer ve notu yazar | Yalnızca Onaylandı durumunda; yöntem talep türü için yeterli sayılanlardan biri olmalı (KVY-İK-37a); not ≥ 5 karakter |
| 4a | Teknik sorumlu / `manage` | Bitişte erişimi veya kopyayı kaynakta kaldırır, "Erişim geri alındı" der, nasıl kaldırıldığını yazar | Yalnızca Uygulandı ve bitiş tarihli talepte; not ≥ 5 karakter; geri alanı ve zamanı yazar (KVY-İK-37b) |
| 5 | Talep eden / `manage` | Gerekirse "İptal" | Onay bekliyor veya Onaylandı iken |

### Durumlar ve geçişler
```mermaid
stateDiagram-v2
  state "Onay bekliyor" as requested
  state "Onaylandı" as approved
  state "Reddedildi" as rejected
  state "Uygulandı" as fulfilled
  state "Erişim geri alındı" as revoked
  state "İptal" as cancelled
  [*] --> requested : Talep açıldı
  requested --> approved : Onayla
  requested --> rejected : Reddet
  requested --> cancelled : İptal
  approved --> fulfilled : Uygulandı
  fulfilled --> revoked : Erişim geri alındı
  approved --> cancelled : İptal
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Onay bekliyor | Karar bekleniyor | Sistem (açılış) | Alanlar ve kolonlar yalnızca bu durumda değişir |
| Onaylandı | Veri sahibi uygun buldu | Etkin veri sahibi veya `manage` | Talep eden onaylayamaz |
| Reddedildi | Talep kapandı | Etkin veri sahibi veya `manage` | Gerekçe ≥ 5 karakter |
| Uygulandı | Uygulandı | Etkin teknik sorumlu veya `manage` | Yeterli yöntem seçili; not ≥ 5 karakter |
| Erişim geri alındı | Süreli erişim kaldırıldı veya çıkarılan kopya silindi | Etkin teknik sorumlu veya `manage` | Uygulandı ve bitiş tarihli talep; not ≥ 5 karakter |
| İptal | Geri çekildi | Talep eden veya `manage` | Onay bekliyor veya Onaylandı iken |

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| KVY-İK-33 | Etkin kolonlarından biri kişisel veya özel nitelikli işaretli tabloya Erişim ve Veri çıkarma talebinde işleme faaliyeti zorunludur. Seçilen faaliyet (hangi türde olursa olsun) Etkin olmalı ve tabloyu kapsamalıdır: tablo faaliyete doğrudan veya kolonlarından biri üzerinden bağlıdır (K-059). | Sistem engeller |
| KVY-İK-34 | Erişim ve Veri çıkarma talebinde bitiş tarihi zorunludur (çıkarmada kopyanın silineceği tarih, K-072) ve geçmiş olamaz. KVY-İK-33 ve 34 açılışta, Onay bekliyor iken her değişiklikte (birleşik kayıtla) ve onay anında aynı biçimde çalışır (K-059). | Sistem engeller; politika parametresi (`privacy.request_end_kinds`, Erişim ve Veri çıkarma) |
| KVY-İK-35 | Talep eden kendi talebine karar veremez (dört göz). | Sistem engeller |
| KVY-İK-36 | Onay ve ret, tablonun etkin veri sahibinde (tablo → veri alanı zinciri → kaynak) veya `manage` seviyesindedir; uygulama, etkin teknik sorumluda (tablo → kaynak) veya `manage` seviyesindedir. | Sistem engeller |
| KVY-İK-37 | Ret gerekçesi ve uygulama notu en az 5 karakterdir; onay notu isteğe bağlıdır. | Sistem engeller |
| KVY-İK-37a | Uygulamada yöntem seçilir ve talep türü için politikada listelenen yöntemlerden biri olmalıdır (ör. anonimleştirmede toplulaştırma, genelleştirme, baskılama veya gürültü ekleme; maskeleme yetmez). Türün listesi yoksa yöntem isteğe bağlıdır (K-072). | Sistem engeller; politika parametresi (`privacy.request_methods`) |
| KVY-İK-37b | Uygulanmış ve bitiş tarihli (veya bitişi zorunlu türdeki) talepte etkin teknik sorumlu veya `manage` "Erişim geri alındı" ile kaldırmayı kaydeder; not en az 5 karakterdir; geri alan ve zaman sunucuda yazılır (K-072). | Sistem engeller |
| KVY-İK-37c | Bitişten 3 gün önce ve bitişte teknik sorumluya ve talep edene "Süreli veri erişimi sona eriyor / sona erdi" hatırlatması gider (teknik sorumlu ve talep eden yoksa Yöneticilere). Bitişi 7 gün içinde olan uygulanmış talep teknik sorumlunun İşlerim'inde "Erişimini geri almam gereken veri talepleri" satırına düşer; bitişi geçmiş ve geri alınmamış talep yüksek önemli sağlık kontrolüdür; KVKK Panosu "Süreli işler" bunları "Erişim süresi doldu · geri alın" ile gösterir (K-072). | Sistem otomatik yapar |
| KVY-İK-38 | Onay bekliyor dışındaki talep değiştirilemez; kolonları talep eden veya `manage` seçer. | Sistem engeller |
| KVY-İK-39 | Talep eden sunucuda yazılır; tek birimli Birim Kullanıcısında birim kendiliğinden atanır. | Sistem otomatik yapar |
| KVY-İK-40 | Karar verilince talep edene "Veri talebi onaylandı / reddedildi" bildirimi gider (varsayılan e-posta). | Sistem otomatik yapar |
| KVY-İK-41 | Sahip atanmamışsa karar, teknik sorumlu atanmamışsa uygulama İşlerim'de `manage` seviyesine düşer. | Sistem otomatik yapar |

### Kabuller
- `KVY-KB-10` Onay verinin sahibinde, uygulama teknik sorumludadır; atanmamışsa veri yönetişimi yöneticisi devralır (K-029 (8)).
- `KVY-KB-11` Uygulama platform dışında yapılır; platform kararı ve notu kayıt altına alır.

### Varsayımlar
- `KVY-V-08` Katalogdaki sahip ve teknik sorumlu kullanıcı adı veya görünen adla aynı yazılır. Geçersizse: sahip karar veremez; talep yalnızca Tedarikçi Yöneticisi ve Yöneticiye kalır.
- `KVY-V-09` Teknik sorumlu "Erişim geri alındı" kaydını yetkiyi kaynakta gerçekten kaldırdıktan sonra girer. Geçersizse: kayıt kaldırılmamış erişimi kapanmış gösterir; platform kaynak sistemi denetlemez, hatırlatma ve sağlık kontrolü yalnızca kaydı izler.

### İstisnalar ve hata durumları
- Açılış, değişiklik ve onay: "Veri tablosu bulunamadı"; "Kişisel veri içeren tabloya erişim için işleme faaliyeti (amaç ve hukuki sebep) seçin"; "(Tür) talebinde bitiş tarihi zorunlu" (veri çıkarmada "(çıkarılan kopyanın silineceği tarih)" ekiyle); "Erişim bitiş tarihi geçmiş olamaz"; "İşleme faaliyeti bulunamadı"; "Seçilen işleme faaliyeti (kod) etkin değil; etkin bir faaliyet seçin"; "Seçilen işleme faaliyeti (kod) (tablo) tablosunu kapsamıyor; tabloyu faaliyete bağlayın veya kapsayan faaliyeti seçin".
- Değişiklik: "Sonuçlanan talep değiştirilemez"; "Kolonlar talep edilen tabloya ait olmalı"; "Kolonları talep eden belirler".
- Karar: "Talep onay beklemiyor"; "Talep eden kendi talebini onaylayamaz"; "Talebi verinin sahibi (ad) veya veri yönetişimi yöneticisi onaylar"; "Ret gerekçesini yazın".
- Uygulama ve iptal: "Yalnızca onaylı talep uygulanır"; "Talebi teknik sorumlu (ad) veya veri yönetişimi yöneticisi uygular"; "Uygulama yöntemini seçin. Uygun yöntemler: …"; "(Yöntem) (tür) için yeterli yöntem değil. Uygun yöntemler: …"; "Talep iptal edilemez"; "Talebi yalnızca talep eden iptal eder".
- Geri alma: "Yalnızca uygulanmış talebin erişimi geri alınır"; "Bu talepte geri alınacak süreli erişim veya kopya yok"; "Erişimi teknik sorumlu (ad) veya veri yönetişimi yöneticisi geri alır"; "Nasıl geri alındığını yazın (ör. rol kaldırıldı, kopya silindi)".

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Veri Talepleri (`tdr_data_requests`) | Talep ve karar | `kind`, `table_id`, `org_unit_id`, `purpose`, `activity_id`, `environment`, `access_until`, `requested_by`, `status`, `approver`, `decided_at`, `decision_note`, `fulfilled_by`, `fulfilled_at`, `fulfillment_method`, `fulfillment_note`, `revoked_by`, `revoked_at`, `revocation_note`, `subject_request_id` (başvurudan açılan görev; sunucu, K-072) | Sonuçlanınca değişmez (kanca) / VT-YIL- |
| Talep edilen kolonlar (`tdr_data_request_columns`) | İstenen kolonlar | `request_id` + `column_id` (tekil) | API'si yok |

### Kontroller, izlenebilirlik ve raporlama
- Denetim izi: açma, `LINK` (kolon), `APPROVE`, `REJECT`, `FULFILL` (yöntemle), `REVOKE`, `CANCEL` (notla). Hatırlatma "Süreli veri erişimi sona eriyor / sona erdi"; sağlık kontrolü "Bitiş tarihi geçtiği hâlde geri alınmamış veri erişimleri" (yüksek).
- İşlerim "Onayımı bekleyen veri talepleri", "Uygulamamı bekleyen veri talepleri" ve "Erişimini geri almam gereken veri talepleri"; KVKK Panosu "Süreli işler"de açık talepler; çekmecede "Onaylayacak (veri sahibi)" ve "Uygulayacak (teknik sorumlu)".

### Diğer süreçlerle bağ ve entegrasyon
- Bölüm 09 tablonun etkin sahibi ve teknik sorumlusu; 10.1 kişisel veri işareti; 10.2 faaliyetin amaç ve hukuki sebebi; Bölüm 01 bildirim kuyruğu; 10.5 silme ve düzeltme başvurusunun tablo görevleri (`subject_request_id`).

### Açık noktalar ve öneriler
- `KVY-AN-15` **[Risk]** Karar ve uygulama uç noktaları sistem rolünü denetlemez (`authz.check` yok); veri sahibi olarak adı yazılı Görüntüleyici veya Denetçi karar verebilir. CLAUDE.md "her yeni uç nokta yetki denetimi yapar" kuralıyla çelişir. Öneri: ayrımı `docs/KARARLAR.md`'ye yazmak veya en az yazma seviyesi istemek. **Giderildi (2026-12-07):** Karar, uygulama, iptal ve kolon seçimi en az yazma seviyesi ister; kişi kuralı buna eklenir (K-046). İşlerim'de bu işler yalnızca yapabilecek kişiye listelenir.
- `KVY-AN-16` **[Risk]** Faaliyet ve bitiş tarihi kuralları yalnızca açılışta çalışır; Onay bekliyor iken tür PATCH ile "Erişim"e çevrilip faaliyetsiz ve bitiş tarihsiz onaya gidebilir. Öneri: kuralları her kaydetmede birleşik kayıtta çalıştırmak. **Giderildi (2026-12-08):** Faaliyet ve bitiş tarihi kuralları açılışta, Onay bekliyor iken her değişiklikte birleşik kayıtla ve onay anında aynı işlevle (`check_request`) çalışır; tür PATCH ile değiştirilse de faaliyetsiz veya bitiş tarihsiz talep onaya ulaşmaz (KVY-İK-34, K-059). Test: `tests/test_bolum10_kvkk_yz.py` (VeriTalebi).
- `KVY-AN-17` **[Risk]** Seçilen faaliyetin Etkin olması ve tabloyu kapsaması aranmaz. Öneri: Etkin ve tabloya bağlı faaliyet şartı. **Giderildi (2026-12-08):** Seçilen işleme faaliyeti Etkin olmalı ve tabloyu kapsamalıdır (tablo faaliyete doğrudan veya kolonlarından biri üzerinden bağlı); kural onay anında yeniden sınanır, faaliyet bu arada kalkmışsa onay reddedilir (KVY-İK-33, K-059). Test: `tests/test_bolum10_kvkk_yz.py` (VeriTalebi).
- `KVY-AN-18` **[Eksik]** Erişim bitişinde hatırlatma, kendiliğinden kapanış veya "erişim geri alındı" kaydı yoktur; Veri çıkarmada bitiş hiç istenmez; maskeleme ve anonimleştirme yönteminin yeterliliği değerlendirilmez. Öneri: bitişte teknik sorumluya geri alma görevi; yöntem için yapılandırılmış alan. **Giderildi (2026-12-09):** Veri çıkarmada da bitiş tarihi zorunludur; bitişten önce ve bitişte teknik sorumluya hatırlatma gider, talep İşlerim'e düşer ve geri alınmamış erişim yüksek önemli sağlık kontrolünde görünür. Teknik sorumlu kaldırmayı "Erişim geri alındı" ile notuyla kaydeder. Uygulamada talep türü için yeterli sayılan yöntem `privacy.request_methods` listesinden seçilir (K-072 md. 7).

## 10.5 İlgili kişi başvuruları

**Amaç.** İlgili kişinin KVKK haklarına dayanan başvurularını kayda almak, yasal sürede sonuçlandırmak, gecikmeyi işaretlemek ve kişinin verisinin arandığı veri varlıklarını belgelemek.

**Kapsam.** Dahil: başvuru kaydı, son gün hesabı, inceleme, yanıt veya ret, kimlik doğrulama işareti, incelenen tablolar ve öneri, silme ve düzeltme başvurusunda tablo başına görev (10.4), hatırlatma, kapanmış kaydın saklama süresi sonunda anonimleştirilmesi (politika açıksa). Hariç: yanıtın gönderimi ve kimlik doğrulamanın kendisi (platform dışı); silme veya düzeltmenin kaynak sistemde fiilen yapılması (platform görevi ve sonucunu tutar).

**Dayanak.** KVKK md. 11 İlgili kişinin hakları, md. 13 Veri sorumlusuna başvuru; K-029 (9).

**Tetikleyiciler.** Başvurunun herhangi bir kanaldan (e-posta, KEP, posta, noter, web formu, elden) gelmesi; son 5 gün hatırlatması; sağlık kontrolü.

**Girdiler / çıktılar.** Girdi: başvuru tarihi, kanal, tür, ilgili kişi grubu, iç referans, içerik, sorumlu. Çıktı: IKB- kodlu başvuru, son gün, yanıt tarihi ve özeti, incelenen tablolar.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Tedarikçi Yöneticisi (veri koruma sorumlusu), Yönetici | Kaydeder, incelemeye alır, yanıtlar veya reddeder, tablo bağlar | Yazar ve okur |
| Denetçi | Başvuruları ve süreleri görür | Okur |
| Birim Kullanıcısı, Görüntüleyici | — | Erişemez (panoda başvuru bölümü boş gelir) |
| Sorumlu (kayıt düzeyi, `owner`, zorunlu) | Başvuruyu yürütür; hatırlatma alır | İşlerim satırı yalnızca Yönetici ve Tedarikçi Yöneticisinde |

### Süreç akışı
```mermaid
flowchart TD
  A["Veri koruma sorumlusu: başvuruyu kaydeder"] --> P{"Metinde kimlik veya iletişim verisi var mı?"}
  P -->|Evet| X["Sistem: kaydı reddeder"]
  P -->|Hayır| B{"Başvuru tarihi gelecekte mi?"}
  B -->|Evet| X
  B -->|Hayır| C["Sistem: son günü başvuru tarihi artı 30 gün yazar"]
  C --> D["Sorumlu: İncelemeye al"]
  D --> E["Sorumlu: Tabloları seç, sistem kişi grubuna göre tablo önerir"]
  E --> T{"Silme veya düzeltme başvurusu mu?"}
  T -->|Evet| T1["Sorumlu: Tablo görevlerini aç; veri sahibi onaylar veya gerekçeyle reddeder, teknik sorumlu uygular (10.4)"]
  T1 --> F
  T -->|Hayır| F{"Sorumlu: başvuru karşılanacak mı?"}
  F -->|Evet| G["Sorumlu: Yanıtlandı, tarih, özet, kimlik işareti"]
  F -->|Hayır| H["Sorumlu: Reddet, tarih ve gerekçe"]
  G --> I{"Erişim, silme veya düzeltme ve kimlik doğrulanmamış mı?"}
  I -->|Evet| X2["Sistem: yanıtı reddeder"]
  I -->|Hayır| I2{"Silme veya düzeltmede her tablonun görevi sonuçlandı mı?"}
  I2 -->|Hayır| X2
  I2 -->|Evet| J["Sistem: kapatır, süresinde veya süre aşıldı işaretler"]
  H --> J
  J --> R["Sistem: saklama süresi politikası açıksa süre dolunca kişisel alanları anonimleştirir"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Veri koruma sorumlusu | "+ Yeni" ile başvuru tarihi, kanal, tür, kişi grubu, ad yerine iç referans, kimlik doğrulandı, içerik, sorumlu girer | İçerik ve kişi referansında kimlik ve iletişim verisini arar (KVY-İK-50); tarihi denetler; son günü hesaplar; oluşturanı yazar; IKB-YIL- kodunu üretir |
| 2 | Sorumlu | "İncelemeye al" | Durumu İnceleniyor yapar |
| 3 | Sorumlu | "Tabloları seç" | Kişi grubunu içeren kullanımdan kalkmamış faaliyetlerin tablolarını önerir; öneri yoksa katalog araması açılır; listeyi eşitler |
| 3a | Sorumlu | Silme veya düzeltme başvurusunda "Tablo görevlerini aç" | Seçili her tablo için türü Silme (başvurudan) veya Düzeltme (başvurudan) olan veri talebi açar ve veri sahibine bildirir; görevi olan tabloya ikinci görev açmaz; başvuruyu İnceleniyor yapar (KVY-İK-50a) |
| 4 | Sorumlu | Platform dışında inceler ve yanıtı gönderir | — |
| 5 | Sorumlu | "Yanıtlandı" veya "Reddet" ile yanıt tarihi, özet ve kimlik işaretini girer | Kapanış ve kimlik kurallarını denetler; silme ve düzeltmede her incelenen tablonun görevinin sonuçlandığını denetler (KVY-İK-50a); yanıt özetinde kimlik ve iletişim verisini arar |
| 6 | Sistem | — | Politika açıksa kapanıştan (yanıt tarihi) süre geçen başvurunun kişisel alanlarını günlük işte anonimleştirir (KVY-İK-50b) |

### Durumlar ve geçişler
```mermaid
stateDiagram-v2
  state "Alındı" as received
  state "İnceleniyor" as in_progress
  state "Yanıtlandı" as answered
  state "Reddedildi" as rejected
  [*] --> received : Başvuru kaydedildi
  received --> in_progress : İncelemeye al
  received --> answered : Yanıtlandı
  received --> rejected : Reddet
  in_progress --> answered : Yanıtlandı
  in_progress --> rejected : Reddet
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Alındı | Kayıtlı, süre işliyor | Veri koruma rolü | Başvuru tarihi bugün veya geçmiş |
| İnceleniyor | Sorumlu inceliyor | Veri koruma rolü | — |
| Yanıtlandı | Kişiye yanıt verildi | Veri koruma rolü | Yanıt tarihi ve özeti; tarih ≥ başvuru tarihi; erişim, silme, düzeltmede kimlik doğrulanmış; silme ve düzeltmede her incelenen tablonun görevi sonuçlanmış |
| Reddedildi | Başvuru reddedildi | Veri koruma rolü | Yanıt tarihi ve özeti (gerekçe) |

Yanıtlanmış veya reddedilmiş başvuru değiştirilemez; tek istisna, saklama süresi dolunca kişisel alanların bir kez anonimleştirilmesidir (KVY-İK-50b).

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| KVY-İK-42 | Başvuru tarihi gelecekte olamaz. | Sistem engeller |
| KVY-İK-43 | Son gün = başvuru tarihi + politika gün sayısı (takvim günü); sunucu yazar, başvuru tarihi değişince yeniden hesaplar. | Politika parametresi (`privacy.subject_request_days`, 30) |
| KVY-İK-44 | Yanıtlandı veya Reddedildi için yanıt tarihi ve özeti zorunludur; yanıt tarihi başvurudan önce olamaz. | Sistem engeller |
| KVY-İK-45 | "İşlenen verinin bilgisi / kopyası", "Silme / yok etme" ve "Düzeltme" başvurusu kimlik doğrulanmadan Yanıtlandı yapılamaz; diğer türlerde ve retde aranmaz. | Sistem engeller |
| KVY-İK-46 | Açık başvuruda bugün, kapanmışta yanıt tarihi son günü geçtiyse "süre aşıldı" sayılır. | Sistem uyarır / işaretler |
| KVY-İK-47 | Kalan süre 5 gün ve altındaki açık başvuruda (gecikenler dâhil) sorumluya günde bir hatırlatma gider. | Sistem otomatik yapar |
| KVY-İK-48 | Başvurular yalnızca Yönetici, Tedarikçi Yöneticisi ve Denetçiye görünür; yazma ilk ikisindedir. | Sistem engeller |
| KVY-İK-49 | Tablo önerisi: seçilen kişi grubunu içeren kullanımdan kalkmamış faaliyetlerin tablo bağları ve kolon bağlarının kaldırılmamış tabloları. | Sistem otomatik yapar |
| KVY-İK-50 | Ad soyad yerine iç referans yazılır (veri en aza indirme, KVKK md. 4). Başvuru içeriği, kişi referansı ve yanıt özeti kaydedilirken 10.1 doğrulayıcılarıyla (kontrol basamaklı T.C. kimlik numarası, IBAN, Luhn geçerli kart numarası, e-posta, telefon) taranır; eşleşme varsa kayıt reddedilir, ileti değeri tekrarlamaz, yalnızca türünü söyler. Ad soyad biçimsel olarak tanınamadığından prosedürel kalır (K-059). | Sistem engeller; politika parametresi (`privacy.subject_text_checks`, beş tür; IPv4, IPv6, pasaport ve plaka eklenebilir; boş liste denetimi kapatır) |
| KVY-İK-50a | Silme veya düzeltme başvurusunda "Tablo görevlerini aç", incelenen her kaldırılmamış tablo için Silme (başvurudan) veya Düzeltme (başvurudan) türünde, başvuruya bağlı veri talebi açar. Görevi tablonun veri sahibi onaylar (kanuni saklama yükümlülüğü varsa gerekçeyle reddeder), teknik sorumlu yöntemiyle (silme, yok etme, anonimleştirme; düzeltme) uygular. Başvuru, incelenen her tablonun görevi uygulanmadan veya reddedilmeden "Yanıtlandı" yapılamaz (K-072). | Sistem engeller ve otomatik yapar |
| KVY-İK-50b | `privacy.own_record_retention_months` 0'dan büyükse günlük iş, yanıt tarihinden bu süre geçen Yanıtlandı veya Reddedildi başvurunun içeriğini ve yanıt özetini "Anonimleştirildi…" metniyle değiştirir, kişi referansını ve tarih değişikliği gerekçesini boşaltır, `anonymized_at` yazar. Kod, tür, tarihler, sorumlu ve incelenen tablolar kalır; her çalışma denetim izine `ANONYMIZE` (sayı ve kodlarla) yazılır. Denetim izindeki eski kayıtlar değiştirilemez olduğundan olduğu gibi kalır. Varsayılan 0'dır (kapalı); süre seçimi kurumundur (KVY-AN-23, K-072). | Politika parametresi (`privacy.own_record_retention_months`, 0) |

Başvuru türleri: Verisi işleniyor mu?, İşlenen verinin bilgisi / kopyası, İşleme amacı, Aktarılan üçüncü kişiler, Düzeltme, Silme / yok etme, Üçüncü kişilere bildirim, Otomatik sonuca itiraz, Zararın giderilmesi, Diğer.

### Kabuller
- `KVY-KB-12` Süre başvurunun kuruma ulaştığı tarihten takvim günüyle işler; başvuru kaydı kişiyi doğrudan tanımlamaz, kayıtlar kısıtlı okunur (K-029 (9)).
- `KVY-KB-13` Kimlik doğrulama platform dışında yapılır; "Kimlik doğrulandı" sorumlunun beyanıdır.
- `KVY-KB-13a` Platformun kendi kişisel veri kayıtlarının (başvuru ve ihlal) saklama süresi kurumun saklama ve imha politikasına bağlıdır; platform süreyi seçmez, politikadaki süreyi uygular (KVY-AN-23, K-072).

### Varsayımlar
- `KVY-V-10` Başvuru tarihi, başvurunun kuruma ulaştığı gün olarak girilir. Geçersizse: son gün kayar, gecikme görünmez.
- `KVY-V-11` Sorumlu kullanıcı adıyla yazılır ve veri koruma rolündedir. Geçersizse: hatırlatma ulaşmaz, İşlerim satırı görünmez.
- `KVY-V-12` Envanterde kişi grupları ve tablo bağları eksiksizdir. Geçersizse: tablo önerisi eksik kalır, kişinin verisi bazı sistemlerde aranmaz.
- `KVY-V-12a` Başvuru metnine yazılan kimlik verisi büyük ölçüde biçimli numaralardır (T.C. kimlik, IBAN, kart, e-posta, telefon). Geçersizse: ad, adres gibi biçimsiz veri denetimden geçer; ekran uyarısı ve gözden geçirme tek önlem kalır.

### İstisnalar ve hata durumları
- "(Alan) alanında kişisel veri var (tür). Kimlik ve iletişim bilgisini yazmayın; ilgili kişiyi başvuru veya dosya numarasıyla belirtin (veri en aza indirme, KVKK md. 4)."; politikada geçersiz tür: "Liste şunlardan oluşmalı: …".
- "Başvuru tarihi gelecekte olamaz"; "Yanıt tarihi ve yanıt özeti olmadan başvuru kapatılamaz"; "Yanıt tarihi başvuru tarihinden önce olamaz".
- "Kimlik doğrulanmadan bu başvuru yanıtlanamaz (kişisel veri yanlış kişiye verilmesin)"; yetkisiz okuma: "Bu kaydı görüntüleme yetkiniz yok".
- Görevler: "Tablo görevi yalnızca silme ve düzeltme başvurusunda açılır"; "Sonuçlanan başvuruya görev açılamaz"; "Önce başvuru sahibinin verisinin bulunduğu tabloları seçin"; "Seçili tabloların hepsinde görev zaten var"; yanıtta "(Tür) başvurusu tablolardaki işlem sonuçlanmadan yanıtlanamaz: (tablo) için görev açılmadı / (tablo) görevi sonuçlanmadı".
- Kişi grubu seçilmemişse tablo önerisi boş döner.

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| İlgili Kişi Başvuruları (`tdr_subject_requests`) | Başvuru ve yanıt | `received_on`, `channel`, `request_type`, `subject_group_id`, `subject_reference`, `identity_verified`, `description`, `owner`, `due_date` (sunucu), `status`, `response_date`, `response_summary`, `date_change_reason`, `anonymized_at` (sunucu, K-072), `created_by` | Yanıtlanınca veya reddedilince değişmez (tetikleyici); saklama süresi dolunca bir kez anonimleştirilir / IKB-YIL- |
| Başvuruda incelenen veri varlıkları (`tdr_subject_request_tables`) | Verinin arandığı tablolar | `request_id` + `table_id` (tekil) | API'si yok |

### Kontroller, izlenebilirlik ve raporlama
- Denetim izi: açma, durum değişiklikleri, `LINK`, `TASKS` (açılan görevler), günlük işte `ANONYMIZE` (sayı ve kodlar). Hatırlatma "İlgili kişi başvurusunun süresi doluyor" (e-posta ve Teams).
- Sağlık kontrolü "30 günü geçen ilgili kişi başvuruları" (kritik); GRC takvimi ve İşlerim "İlgili kişi başvurularım (30 gün)"; KVKK Panosu göstergesi ve çekmecede gün sayacı.
- Boşluk analizi göstergesi "İlgili kişi başvurularının süresi" (10.8).

### Diğer süreçlerle bağ ve entegrasyon
- 10.2 kişi grubu → faaliyet → tablo zinciri tablo önerisini üretir; incelenen tablolar Bölüm 09 kayıtlarıdır. Silme ve düzeltme görevleri 10.4 veri talebi olarak yürür. "Otomatik sonuca itiraz" türü ile 10.9 otomatik karar alanı arasında bağ yoktur.

### Açık noktalar ve öneriler
- `KVY-AN-19` **[Çelişki]** Kılavuz (26-kvkk §5) yanıtta kimlik doğrulamayı her başvuruda zorunlu sayar; kod yalnızca erişim, silme ve düzeltmenin "Yanıtlandı" kapanışında arar. Öneri: kılavuzu düzeltmek veya kişiye özel bilgi veren tüm türlere genişletmek. **Giderildi (2026-12-08):** Kod doğru: kimlik doğrulama erişim, silme ve düzeltme başvurusunun "Yanıtlandı" kapanışında zorunludur; diğer türlerde ve retde aranmaz. Kılavuz düzeltildi (KVY-İK-45, K-061 md. 20).
- `KVY-AN-20` **[Risk]** Kapanmış başvuru API ile yeniden açılabilir; başvuru tarihi sonradan değiştirilip son gün kaydırılabilir (iz yalnızca denetim izinde). Öneri: kapanış sonrası kilit; tarih değişikliğine gerekçe. **Giderildi (2026-12-07):** Yanıtlanmış veya reddedilmiş başvuru değiştirilemez (API 409, veritabanı kilidi). Başvuru tarihi değişikliği en az 10 karakterlik gerekçe ister ve gerekçe kayıtta saklanır (K-048).
- `KVY-AN-21` **[Risk]** "Başvuru içeriği" zorunlu serbest metindir; kişisel veri girilmesine karşı denetim yoktur. Öneri: içerikte TCKN, e-posta, telefon biçimlerini 10.1 doğrulayıcılarıyla yakalayıp uyarmak. **Giderildi (2026-12-08):** Başvuru içeriği, kişi referansı ve yanıt özeti kaydedilirken 10.1 doğrulayıcılarıyla (T.C. kimlik, IBAN, kart, e-posta, telefon) taranır; eşleşme varsa kayıt reddedilir ve ileti değeri tekrarlamaz. Uyarı yerine engel seçildi (veri en aza indirme); denetlenecek türler `privacy.subject_text_checks` politikasındadır, boş liste denetimi kapatır (KVY-İK-50, K-059). Test: `tests/test_bolum10_kvkk_yz.py` (BasvuruMetni).
- `KVY-AN-22` **[Eksik]** Silme veya düzeltme başvurusu, tablolarda yapılacak işleme (10.4 talep, 10.3 imha) bağlanmaz; işlemin yapıldığı kanıtlanamaz. Öneri: başvurudan tablo başına görev veya veri talebi açmak. **Giderildi (2026-12-09):** Silme veya düzeltme başvurusunda "Tablo görevlerini aç", incelenen her tablo için başvuruya bağlı veri talebi açar; görevi veri sahibi onaylar veya gerekçeyle reddeder, teknik sorumlu yöntemiyle uygular. Her tablonun görevi sonuçlanmadan başvuru "Yanıtlandı" yapılamaz; görevler başvuru ekranında listelenir (K-072 md. 8).
- `KVY-AN-23` **[Karar bekliyor]** K-009 platformdaki kişisel verinin (ilgili kişi kayıtları) silinmesinin "ayrıca ele alınması" gerektiğini söyler; başvuru ve ihlal kayıtları için saklama süresi veya anonimleştirme yoktur. Öneri: platformun kendi kayıtları için saklama kuralı ve anonimleştirme kararı. **Giderildi (2026-12-09):** Kapanmış ilgili kişi başvurusu ve ihlal kaydı için saklama süresi `privacy.own_record_retention_months` politikasındadır; varsayılan 0'dır ve anonimleştirme kapalıdır. Süre girilince günlük iş, süresi dolan kaydın kişisel alanlarını (başvuruda içerik, kişi referansı, yanıt özeti, tarih gerekçesi; ihlalde açıklama ve olası sonuçlar) anonimleştirir, kayıt, kodu ve denetim izi kalır, her çalışma denetim izine yazılır. Sürenin seçimi kurumundur ve Yönetim → Politika Parametreleri ekranından değiştirilir (K-072 md. 9).

## 10.6 Kişisel veri ihlali

**Amaç.** İhlali tespit anından itibaren kayda almak, Kurula bildirim kararını süre içinde gerekçeli vermek, bildirim zamanlarını ve önlemleri belgelemek, etkilenen veri varlıklarından kategori ve kişi grubu bilgisini çıkarmak.

**Kapsam.** Dahil: ihlal kaydı, süre sayacı, Kurula ve ilgili kişilere bildirim kararları ve gerekçeleri, bildirim zamanları, kapanış, saklama süresi sonunda anonimleştirme (politika açıksa), etkilenen veri varlıkları, bildirimler ve üst bant. Hariç: kayıp olayı (bkz. Bölüm 04), olay ve kriz yönetimi (bkz. Bölüm 07), Kurula bildirim formunun gönderimi (platform dışı).

**Dayanak.** KVKK md. 12 Veri güvenliği (12/5 ihlal bildirimi); GDPR md. 33 İhlal bildirimi; K-027 (2), K-029 (10).

**Tetikleyiciler.** İhlalin tespiti üzerine kullanıcı kaydı; açılış bildirimi; kalan süre 24 saatin altına inince ve süre aşılınca hatırlatma; sağlık kontrolünde süresi aşılan ihlal.

**Girdiler / çıktılar.** Girdi: başlık, şirket, sorumlu, tespit ve ihlal zamanı, açıklama, kategoriler, özel nitelik, kişi sayısı ve grupları, sonuçlar, önlemler, kayıp olayı, etkilenen tablolar. Çıktı: IHL- kodlu kayıt, son bildirim zamanı, Kurul ve ilgili kişi kararları, Kurul referansı, kapanış zamanı.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Tedarikçi Yöneticisi (veri koruma sorumlusu), Yönetici | Kaydı açar, karar verir, bildirimleri girer, veri varlıklarını bağlar, kapatır; Yönetici açılış ve süre bildirimlerini de alır | Yazar ve okur |
| Denetçi | Kayıtları, süreleri ve üst bandı görür | Okur |
| Birim Kullanıcısı, Görüntüleyici | — | Erişemez; üst bant görünmez |
| Sorumlu (kayıt düzeyi, `owner`, zorunlu) | İhlali yürütür; bildirim ve hatırlatma alır | İşlerim satırı |

### Süreç akışı
```mermaid
flowchart TD
  A["Veri koruma sorumlusu: tespit zamanı ve açıklamayla kaydeder"] --> B["Sistem: son zamanı tespit artı 72 saat yazar, sorumluya ve Yöneticilere bildirir"]
  B --> C["Sorumlu: Tabloları seç, Kategorileri kayda aktar"]
  C --> D{"Sorumlu: Kurula bildirilecek mi?"}
  D -->|Evet| E["Sorumlu: Bildirim kararı Kurula bildirilecek, gerekçe"]
  D -->|Hayır| F["Sorumlu: Bildirim kararı Bildirim gerekmiyor, gerekçe"]
  E --> G["Sorumlu: Kurula bildirildi, zaman, referans, gerekirse gecikme gerekçesi"]
  G --> H["Sistem: durumu Kurula bildirildi yapar"]
  H --> K{"Sorumlu: İlgili kişi kararı, ilgililere bildirilecek mi? (gerekçe)"}
  F --> K
  K -->|Evet| K2["Sorumlu: kişilere bildirir, İlgililere bildirildi"]
  K -->|Hayır| L["Sorumlu: Kapat, alınan önlemler"]
  K2 --> L
  L --> M["Sistem: iki kararı, bildirimleri ve önlemleri denetleyip kapatır, kapanış zamanını yazar"]
  M --> R["Sistem: saklama süresi politikası açıksa süre dolunca kişisel alanları anonimleştirir"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Veri koruma sorumlusu | "+ Yeni" ile başlık, şirket, sorumlu, tespit zamanı (varsayılan şimdi), ihlal zamanı, açıklama, kategoriler, kişi sayısı ve grupları, sonuçlar, önlemler, kayıp olayı girer | Zamanları denetler; oluşturanı yazar; IHL-YIL- kodunu üretir; sorumluya ve tüm etkin Yöneticilere bildirim kuyruğa alır |
| 2 | Sorumlu | "Tabloları seç", "Kategorileri kayda aktar" | Kategorileri, özel niteliği, kişi gruplarını, en büyük ve toplam satır sayısını önerir; aktarımda kişi sayısı boşsa en büyük tablo satır sayısını yazar |
| 3 | Sorumlu | "Bildirim kararı": karar ve gerekçe | Gerekçe ister; karar vereni ve zamanı yazar |
| 4 | Sorumlu | "Kurula bildirildi": zaman, referans, gecikme gerekçesi | Karar "Bildirilecek" değilse reddeder; süre aşıldıysa gerekçe ister; Açık kaydı Kurula bildirildi yapar |
| 5 | Sorumlu | "İlgili kişi kararı": İlgililere bildirilecek veya Bildirim gerekmiyor ve gerekçe (en az 10 karakter); karar "bildirilecek" ise kişilere bildirim yapılınca "İlgililere bildirildi" | Karar vereni ve zamanı yazar; verilen karar yalnızca yeni gerekçeyle değişir; bildirim zamanını yalnızca "bildirilecek" kararında kabul eder (KVY-İK-56a) |
| 6 | Sorumlu | "Kapat": alınan önlemler (kutu kayıtlı önlem metniyle dolu gelir; kullanıcı kalıcı iyileştirmeleri ekleyerek günceller) | Kapanış koşullarını denetler; kapanış zamanını yazar |

### Durumlar ve geçişler
```mermaid
stateDiagram-v2
  state "Açık" as open
  state "Kurula bildirildi" as notified
  state "Kapalı" as closed
  [*] --> open : Kayıt açıldı
  open --> notified : Kurula bildirim zamanı girildi
  open --> closed : Bildirim gerekmiyor kararıyla kapat
  notified --> closed : Kapat
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Açık | İhlal yürütülüyor; süre işliyor | Veri koruma rolü | — |
| Kurula bildirildi | Kurula bildirim yapıldı | Sistem (bildirim zamanı girilince) | Karar "Bildirilecek"; süre aşımında gecikme gerekçesi |
| Kapalı | İhlal kapandı; değişmez | Veri koruma rolü | Kurul ve ilgili kişi kararları verilmiş; "Bildirilecek" ise Kurula, "İlgililere bildirilecek" ise ilgililere bildirim zamanı var; önlemler yazılmış |

Bildirim kararı Karar bekleniyor → Bildirilecek veya Bildirim gerekmiyor olur; geri dönüş yoktur. İlgili kişi kararı da aynı biçimde Karar bekleniyor → İlgililere bildirilecek veya Bildirim gerekmiyor olur. Kapalı kayıt değiştirilemez; tek istisna saklama süresi dolunca kişisel alanların bir kez anonimleştirilmesidir (KVY-İK-60b).

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| KVY-İK-51 | Tespit zamanı gelecekte olamaz (5 dakika tolerans); ihlal zamanı tespitten sonra olamaz. | Sistem engeller |
| KVY-İK-52 | Son bildirim zamanı = tespit zamanı + politika saati. | Politika parametresi (`privacy.notification_hours`, 72) |
| KVY-İK-53 | Karar değişirken gerekçe dolu olmalıdır; karar veren ve zaman sunucuda yazılır; verilen karar "Karar bekleniyor"a dönmez. | Sistem engeller / otomatik yapar |
| KVY-İK-54 | Kurula bildirim zamanı yalnızca "Bildirilecek" kararında girilir; son zamandan sonraki bildirimde gecikme gerekçesi zorunludur; bildirimle Açık kayıt Kurula bildirildi olur. | Sistem engeller / otomatik yapar |
| KVY-İK-55 | Kapanış için Kurul kararı, "Bildirilecek" kararında Kurula bildirim zamanı, ilgili kişi kararı, "İlgililere bildirilecek" kararında ilgililere bildirim zamanı ve alınan önlemler zorunludur; kapanış zamanı (`closed_at`) sunucuda yazılır (K-072). Kapanış penceresi kayıtlı önlem metnini kutuya getirir; metin farkında olmadan silinmez (K-059). | Sistem engeller; ekran önceki metni korur |
| KVY-İK-56 | Açılışta sorumluya ve tüm etkin Yöneticilere "Kişisel veri ihlali kaydedildi (72 saat)" bildirimi gider; eylem bekleyen ihlalde (karar bekleniyor veya bildirilecek olup bildirilmemiş) kalan süre 24 saatin altına inince ve süre aşılınca birer hatırlatma gider (e-posta ve Teams). | Sistem otomatik yapar |
| KVY-İK-56a | İlgili kişilere bildirim ayrı ve gerekçeli karardır: İlgililere bildirilecek veya Bildirim gerekmiyor, gerekçe en az 10 karakter; karar veren ve zaman sunucuda yazılır; verilen karar "Karar bekleniyor"a dönmez, yalnızca yeni gerekçeyle değişir; ilgililere bildirim zamanı yalnızca "bildirilecek" kararında girilir (KVKK md. 12/5, Kurul kararı 2019/10; K-072). | Sistem engeller / otomatik yapar |
| KVY-İK-57 | Eylem bekleyen ihlaller, ihlal kaydını okuyabilen kullanıcının ekranında "KVKK İHLALİ" üst bandında kalan veya aşılan süreyle görünür; bant dakikada bir yenilenir. | Sistem uyarır / işaretler |
| KVY-İK-58 | Gecikme: bildirildiyse bildirim zamanı, bildirilmediyse şimdi son zamandan sonra ve karar "Bildirim gerekmiyor" değil. | Sistem uyarır / işaretler |
| KVY-İK-59 | Etkilenen veri varlıkları listesi verilenle eşitlenir; öneri etkin kolon kategorilerinden ve tabloya bağlı faaliyetlerin kişi gruplarından üretilir. | Sistem otomatik yapar |
| KVY-İK-60 | İhlal kayıtları yalnızca Yönetici, Tedarikçi Yöneticisi ve Denetçiye görünür; yazma ilk ikisindedir. | Sistem engeller |
| KVY-İK-60a | Bildirim süresi aşılmış ve Kurul kararı ya da Kurula bildirimi bekleyen açık ihlal kritik önemli sağlık kontrolü maddesidir (K-072). | Sistem uyarır / işaretler |
| KVY-İK-60b | `privacy.own_record_retention_months` 0'dan büyükse günlük iş, kapanışından bu süre geçen ihlal kaydının açıklamasını "Anonimleştirildi…" metniyle değiştirir, olası sonuçları boşaltır ve `anonymized_at` yazar. Kod, kararlar, tarihler, önlemler, etkilenen veri varlıkları ve denetim izi kalır; her çalışma denetim izine `ANONYMIZE` yazılır. Varsayılan 0'dır (kapalı); süre seçimi kurumundur (KVY-AN-23, K-072). | Politika parametresi (`privacy.own_record_retention_months`, 0) |

### Kabuller
- `KVY-KB-14` Süre tespit zamanından başlar ve politika ile yönetilir; karar gerekçesiz verilmez ve geri alınmaz (K-027 (2)).
- `KVY-KB-15` İhlal kaydı risk modülündedir; veri varlığı bağı veri yönetişimi modülüyle birlikte açılır (K-029 (10)).
- `KVY-KB-16` Kurula ve ilgililere bildirim platform dışında yapılır; platform zamanı ve referansı kaydeder.

### Varsayımlar
- `KVY-V-13` Tespit zamanı ihlalin kurumca öğrenildiği an olarak girilir. Geçersizse: süre, gecikme ve hatırlatmalar yanlış hesaplanır.
- `KVY-V-14` Etkilenen tablonun satır sayısı etkilenen kişi sayısına yakındır. Geçersizse: "Kategorileri kayda aktar" kişi sayısını yanlış önerir.
- `KVY-V-15` Sorumlunun ve Yöneticilerin e-posta veya Teams kanalı tanımlıdır (bkz. Bölüm 01). Geçersizse: süre bildirimleri ulaşmaz; yalnızca üst bant ve İşlerim kalır.

### İstisnalar ve hata durumları
- "Tespit zamanı gelecekte olamaz"; "İhlal zamanı tespitten sonra olamaz".
- "Verilen bildirim kararı geri alınamaz; gerekçeyle değiştirin"; "Bildirim kararının gerekçesini yazın"; "Kurula bildirim için karar 'bildirilecek' olmalı"; "72 saatten sonra yapılan bildirimde gecikme gerekçesi zorunlu (Kurul kararı 2019/10)".
- "Bildirim kararı verilmeden ihlal kaydı kapatılamaz"; "Kurula bildirim zamanı girilmeden kapatılamaz"; "Alınan önlemleri yazın"; pencerede zaman boşsa "Zaman gerekli".
- İlgili kişi kararı: "Verilen ilgili kişi bildirimi kararı geri alınamaz; gerekçeyle değiştirin"; "İlgili kişilere bildirim kararının gerekçesini yazın (en az 10 karakter; karar değişiyorsa yeni gerekçe)"; "İlgili kişilere bildirim zamanı için önce 'ilgililere bildirilecek' kararını verin"; kapanışta "İlgili kişilere bildirim kararı verilmeden ihlal kaydı kapatılamaz" ve "İlgili kişilere bildirim zamanı girilmeden kapatılamaz".

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Kişisel Veri İhlalleri (`tdr_privacy_breaches`) | İhlal ve bildirim | `owner`, `detected_at`, `occurred_at`, `description`, `data_categories`, `special_categories`, `subjects_count`, `subject_groups`, `measures`, `loss_event_id`, `notify_decision`, `decision_rationale`, `decided_by`, `decided_at`, `authority_notified_at`, `authority_reference`, `delay_reason`, `subjects_notify_decision`, `subjects_decision_rationale`, `subjects_decided_by`, `subjects_decided_at`, `subjects_notified_at`, `status`, `closed_at`, `anonymized_at` (sunucu, K-072) | Kapanınca değişmez (tetikleyici); saklama süresi dolunca bir kez anonimleştirilir / IHL-YIL- |
| İhlalden etkilenen veri varlıkları (`tdr_breach_data_tables`) | Etkilenen tablolar | `breach_id` + `table_id` (tekil) | API'si yok |

### Kontroller, izlenebilirlik ve raporlama
- Denetim izi: açma, alan değişiklikleri (Kurul ve ilgili kişi kararları, bildirimler, kapanış), `LINK`, günlük işte `ANONYMIZE`. Bildirimler "Kişisel veri ihlali kaydedildi (72 saat)" ve "Kişisel veri ihlali bildirim süresi yaklaşıyor".
- "KVKK İHLALİ" üst bandı; çekmecede geri sayım, adım şeridi (Tespit, Karar, Kurula bildirim, İlgili kişiler, Kapanış) ve "İlgili kişilere bildirim" bölümü; İşlerim "Sorumlusu olduğum kişisel veri ihlalleri"; GRC takvimi "KVKK bildirim süresi".
- Boşluk analizi göstergesi "Kişisel veri ihlali bildirim süresi" (10.8; süre `privacy.notification_hours`). Sağlık kontrolü "Kurula bildirim süresi (72 saat) aşılan kişisel veri ihlalleri" (kritik; başlık politikadaki süreyi yazar).

### Diğer süreçlerle bağ ve entegrasyon
- Bölüm 04 kayıp olayı bağı; Bölüm 09 ve 10.1 etkilenen tabloların kategorileri; 10.2 kişi grupları; Bölüm 01 bildirim kuyruğu ve üst bant.

### Açık noktalar ve öneriler
- `KVY-AN-24` **[Çelişki]** Kılavuz (26-kvkk §6) ve K-027 bandın tüm kullanıcılara göründüğünü söyler; kod bandı yalnızca ihlal kaydını okuyabilen rollere ve yalnızca eylem bekleyen ihlallerde gösterir. Öneri: kılavuzu ve kararı düzeltmek ya da diğer rollere ayrıntısız uyarı göstermek. **Giderildi (2026-12-08):** Kod doğru: band ihlal kaydını okuyabilen rollere ve yalnızca eylem bekleyen ihlalde görünür; ihlalin varlığı gizli bilgi olduğundan diğer rollere ayrıntısız uyarı da gösterilmez. Kılavuz ve K-027 (2)'nin okunuşu K-061 md. 17 ile düzeltildi (KVY-İK-57).
- `KVY-AN-25` **[Risk]** Tespit zamanı "Düzenle" ile değiştirilebilir, son zaman kayar; API ile "Bildirilecek" kararı yeni gerekçe istenmeden "Bildirim gerekmiyor"a çevrilebilir (eski gerekçe yeterli sayılır); kapalı kayıt yeniden açılabilir. Öneri: tespit zamanını kilitlemek; karar değişiminde yeni gerekçe; kapanış sonrası kilit. **Giderildi (2026-12-07):** Tespit zamanı Düzenle formundan çıkarıldı; yalnızca Yönetici **Tespit zamanını düzelt** ile en az 20 karakterlik gerekçeyle değiştirir. Verilmiş bildirim kararı ancak yeni gerekçeyle değişir (**Kararı değiştir**). Kapatılan ihlal kaydı veritabanında kilitlidir (K-048).
- `KVY-AN-26` **[Risk]** "Kapat" penceresi "Alınan önlemler" alanını boş kutudaki yazıyla değiştirir; önceki metin yalnızca denetim izinde kalır. Öneri: kutuyu mevcut metinle doldurmak veya kapanış notunu ayrı tutmak. **Giderildi (2026-12-08):** "Kapat" penceresi kayıtlı "Alınan önlemler" metnini kutuya getirir ve kullanıcıdan kalıcı iyileştirmeleri ekleyerek güncellemesini ister; önceki metin farkında olmadan silinmez (KVY-İK-55, K-059). Yalnızca ekran davranışıdır; kılavuz 26-kvkk §6'da anlatılır ve tarayıcı denetiminde doğrulandı.
- `KVY-AN-27` **[Eksik]** İlgililere bildirimin gerekip gerekmediği kararı ve gerekçesi tutulmaz; sağlık kontrolünde süresi aşılan ihlal maddesi yoktur. Öneri: gerekçeli ilgili kişi bildirimi kararı; kritik sağlık kontrolü maddesi. **Giderildi (2026-12-09):** İlgili kişilere bildirim, Kurul kararından ayrı ve en az 10 karakter gerekçeli bir karardır; karar veren ve zaman kaydedilir, karar verilmeden ve "bildirilecek" kararında bildirim zamanı girilmeden ihlal kapatılamaz. Bildirim süresi aşılmış ve karar ya da Kurula bildirim bekleyen ihlal kritik önemli sağlık kontrolü maddesidir (K-072 md. 10).

## 10.7 VKED (veri koruma etki değerlendirmesi)

**Amaç.** Yüksek riskli işleme faaliyetleri için gereklilik ve orantılılığı, riskleri, önlemleri ve artık riski belgelemek; değerlendirmeyi hazırlayandan farklı bir kişinin onayına bağlamak.

**Kapsam.** Dahil: gerekliliğin faaliyetten hesaplanması (KVY-İK-18), VKED kaydı, onaya gönderme, onay ve iade, gözden geçirme tarihi ve faaliyet değişikliğinde yeniden değerlendirme işareti, yüksek artık riskte kurumsal risk kaydının açılması, faaliyet ve yapay zekâ sistemi bağı. Hariç: temel haklara etki değerlendirmesi (yalnızca tarih, 10.9); risk kaydının yönetimi (bkz. Bölüm 04); Kurula ön danışma (kodda yok).

**Dayanak.** GDPR md. 35 Veri koruma etki değerlendirmesi; KVKK md. 12 Veri güvenliği; K-029 (5).

**Tetikleyiciler.** Faaliyette gereklilik ve onaylı VKED yokluğu ("VKED başlat" öne çıkar, "dpia" eksiği); yapay zekâ sisteminin VKED açığı; onaydan sonra faaliyette risk artıran değişiklik veya gözden geçirme tarihinin geçmesi (`dpia_reassess`, `dpia_review`).

**Girdiler / çıktılar.** Girdi: faaliyet, gereklilik ve orantılılık, riskler, önlemler, artık risk, karar. Çıktı: VKED- kodlu onaylı değerlendirme, gözden geçirme tarihi ve faaliyetin onay anındaki ölçütleri; faaliyet eksiğinin kapanması; yüksek artık riskte RSK- kodlu risk kaydı.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Tedarikçi Yöneticisi (veri koruma sorumlusu), Yönetici | Hazırlar, onaya gönderir; başkasının hazırladığını onaylar veya iade eder | Yazar |
| Birim Kullanıcısı, Denetçi, Görüntüleyici | VKED'leri görür | Okur |
| Hazırlayan (`prepared_by`) | Kaydı açan; sunucu yazar | Kendi VKED'sini onaylayamaz |

### Süreç akışı
```mermaid
flowchart TD
  A["Veri koruma sorumlusu: VKED başlat ile Taslak açar"] --> B["Hazırlayan: gereklilik, riskler, önlemler, artık risk, karar girer"]
  B --> C["Hazırlayan: Onaya gönder"]
  C --> D{"Beş alan dolu mu?"}
  D -->|Hayır| B
  D -->|Evet| E["Sistem: Onayda yapar, değişikliği kilitler"]
  E --> F{"Başka bir veri koruma rolü: uygun mu?"}
  F -->|Evet| G["Onaylayan: Onayla"]
  F -->|Hayır| H["Onaylayan: İade et, gerekçe"]
  H --> B
  G --> I["Sistem: Onaylı yapar, gözden geçirme tarihini ve faaliyetin ölçütlerini yazar, kararı faaliyete yansıtır"]
  I --> J{"Karar 'İşleme yapılmamalı' mı?"}
  J -->|Hayır| K["Sistem: faaliyetin VKED eksiğini kapatır"]
  J -->|Evet| L["Sistem: faaliyeti etkinleştirmeyi engeller; etkinse yüksek önemli eksik ve sahibe bildirim"]
  I --> RR{"Artık risk politikadaki düzeyde mi (Yüksek, Kritik)?"}
  RR -->|Evet| RK["Sistem: kurumsal risk kaydı açar, VKED'ye bağlar"]
  K --> RV{"Faaliyette risk artıran değişiklik var veya gözden geçirme tarihi geçti mi?"}
  RV -->|Evet| RA["Sistem: yeniden değerlendirme eksiği; yeni VKED açılır"]
  RA --> A
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Veri koruma sorumlusu | Faaliyet ekranında "VKED başlat" | Faaliyeti ve "VKED: (faaliyet adı)" başlığını hazır getirir; hazırlayanı yazar; VKED- kodunu üretir |
| 2 | Hazırlayan | Gereklilik ve orantılılık, riskler, önlemler, artık risk (Düşük–Kritik), karar (İşleme yapılabilir, Önlemlerle yapılabilir, İşleme yapılmamalı) | Taslak veya İade edildi iken düzenlemeye izin verir |
| 3 | Veri koruma rolü | "Onaya gönder" | Beş alanı denetler; Onayda yapar; iade notunu temizler |
| 4 | Hazırlayan dışındaki veri koruma rolü | "Onayla" veya "İade et" (gerekçe) | Hazırlayanı engeller; onaylayanı ve zamanı veya iade notunu yazar; onayda gözden geçirme tarihini ve faaliyetin ölçütlerini yazar, artık risk politikadaki düzeydeyse risk kaydı açar (KVY-İK-65b, 65c); "İşleme yapılmamalı" kararı etkin faaliyette onaylanırsa faaliyet sahibine ve hazırlayana bildirim gönderir (KVY-İK-65a) |

### Durumlar ve geçişler
```mermaid
stateDiagram-v2
  state "Taslak" as draft
  state "Onayda" as in_review
  state "Onaylı" as approved
  state "İade edildi" as rejected
  [*] --> draft : VKED başlat
  draft --> in_review : Onaya gönder
  in_review --> approved : Onayla
  in_review --> rejected : İade et
  rejected --> in_review : Onaya gönder
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Taslak | Hazırlanıyor | Veri koruma rolü | Düzenlenebilir |
| Onayda | Onay bekliyor | Veri koruma rolü | Beş alan dolu; düzenlenemez |
| Onaylı | Geçerli değerlendirme | Hazırlayan dışındaki veri koruma rolü | Değiştirilemez; gözden geçirme tarihi geçince veya faaliyete risk artıran değişiklik gelince yeni VKED gerekir (KVY-İK-65b) |
| İade edildi | Düzeltme istendi | Hazırlayan dışındaki veri koruma rolü | Gerekçe ≥ 5 karakter; düzenlenip yeniden gönderilebilir |

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| KVY-İK-61 | Hazırlayan kaydı açan kullanıcıdır; durum, gönderim ve onay alanları sunucuda yazılır. | Sistem otomatik yapar |
| KVY-İK-62 | Onayda veya Onaylı VKED değiştirilemez; değişiklik için yeni değerlendirme açılır. | Sistem engeller |
| KVY-İK-63 | Onaya gönderme Taslak veya İade edildi durumunda ve beş alan doluyken yapılır. | Sistem engeller |
| KVY-İK-64 | Onay ve iade yalnızca Onayda durumunda; hazırlayan (kullanıcı adı veya görünen adı) karar veremez; iade gerekçesi en az 5 karakterdir. | Sistem engeller |
| KVY-İK-65 | Gerekli olup onaylı VKED'si olmayan faaliyette "dpia" eksiği (orta) çıkar. Faaliyetin kararı en son onaylanan VKED'den okunur; karar "İşleme yapılmamalı" ise "dpia" eksiği kapanmaz, yerine yüksek önemli "dpia_do_not_proceed" eksiği çıkar (K-059). | Sistem uyarır / işaretler |
| KVY-İK-65a | Son onaylı VKED "İşleme yapılmamalı" dediyse faaliyet etkinleştirilemez (KVY-İK-13b). Faaliyet zaten etkinse kendiliğinden kalkmaz (kayıt gerçeği yansıtır); faaliyet sahibine ve hazırlayana "VKED 'İşleme yapılmamalı' dedi" bildirimi gider. Faaliyete bağlı yapay zekâ sistemlerinde de aynı eksik çıkar (10.9). Önlemlerle onaylanan yeni VKED kararı değiştirir (K-059). | Sistem engeller, işaretler ve bildirir |
| KVY-İK-65b | Onayda VKED'ye gözden geçirme tarihi (onay günü + politika ayı) ve faaliyetin onay anındaki ölçütleri (kategoriler, özel nitelik, yurt dışı aktarım ve mekanizması, profilleme, büyük ölçek, yeni teknoloji) yazılır. Sonradan yeni kategori, özel nitelikli veri, yurt dışı aktarım veya mekanizma değişikliği, profilleme, büyük ölçek ya da yeni teknoloji eklenirse faaliyette orta önemli `dpia_reassess`, gözden geçirme tarihi geçince `dpia_review` eksiği çıkar; ikisi de GDPR md. 35 göstergesine girer ve yeni VKED onaylanınca kapanır. Ölçütleri kayıtlı olmayan eski VKED'de yalnızca tarih denetlenir (K-072). | Sistem uyarır / işaretler; politika parametresi (`privacy.dpia_review_months`, 12; 1–36) |
| KVY-İK-65c | Artık riski politikada listelenen düzeyde (varsayılan Yüksek ve Kritik) olan VKED onaylanınca, risk modülü açıksa "VKED artık riski: (faaliyet)" başlıklı, gizlilik kategorisinde kurumsal risk kaydı açılır; olasılık ve etki politikadan, sahibi faaliyet sahibi (yoksa onaylayan), kaynağı "VKED"dir; risk VKED'ye bağlanır (K-072). | Sistem otomatik yapar; politika parametresi (`privacy.dpia_residual_risk`; boş sözlük kapatır) |
| KVY-İK-66 | Yapay zekâ sistemine bağlanan VKED, sistemin işleme faaliyetine ait olmalıdır. | Sistem engeller |
| KVY-İK-67 | Onay bekleyen VKED, hazırlayan dışındaki veri koruma rollerinin İşlerim'ine ve KVKK Panosu'na düşer. | Sistem otomatik yapar |

### Kabuller
- `KVY-KB-17` Hazırlayan onaylayamaz; onaylı VKED değişmez (K-029 (5)).
- `KVY-KB-18` Gereklilik ölçütü kodda sabittir (KVY-İK-18). VKED kararı bağlayıcıdır: "İşleme yapılmamalı" kararı faaliyetin etkinleştirilmesini engeller; etkin faaliyeti kendiliğinden kaldırmaz, sorumluya karar bırakılır (K-059).

### Varsayımlar
- `KVY-V-16` Veri koruma rollerinde en az iki kişi vardır. Geçersizse: hazırlayan dışında onaylayan bulunmaz, VKED onaylanamaz.
- `KVY-V-17` Faaliyetteki profilleme, büyük ölçek ve yeni teknoloji işaretleri doğru girilir. Geçersizse: gereklilik hesaplanmaz, yüksek riskli faaliyet VKED'siz kalır.

### İstisnalar ve hata durumları
- "Onaydaki veya onaylı VKED değiştirilemez; yeni değerlendirme açın"; "VKED taslak değil"; "Onaya göndermeden önce doldurun: gereklilik ve orantılılık, riskler, önlemler, artık risk, karar" (eksik olanlar).
- "Onay bekleyen bir VKED değil"; "VKED'yi hazırlayan onaylayamaz (dört göz)"; "İade gerekçesini yazın"; "Seçilen VKED başka bir işleme faaliyetine ait" (10.9).

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Veri Koruma Etki Değerlendirmeleri (`tdr_dpias`) | Değerlendirme ve onay | `activity_id` (zorunlu), `necessity`, `risks`, `measures`, `residual_risk`, `decision`, `status`, `prepared_by`, `submitted_at`, `approver`, `approved_at`, `review_note`, `review_date`, `activity_snapshot`, `risk_id` (sunucu, K-072) | Onayda ve Onaylıyken değişmez (kanca) / VKED- |

### Kontroller, izlenebilirlik ve raporlama
- Denetim izi: açma, düzenleme, `SUBMIT`, `APPROVE`, `REJECT`; artık risk kaydının `CREATE` kaydı (VKED koduyla). Bildirim "VKED 'İşleme yapılmamalı' kararı etkin faaliyette onaylandı" (e-posta). İşlerim "Onayımı bekleyen VKED"; KVKK Panosu onay bekleyen sayısı; faaliyet ekranı "VKED" sekmesi (sonraki gözden geçirme ve artık risk kaydı bağlantısıyla); boşluk analizinde GDPR md. 35 göstergesi (10.8).

### Diğer süreçlerle bağ ve entegrasyon
- 10.2 gereklilik ve eksik; 10.9 yapay zekâ sisteminin VKED bağı; 10.8 gösterge; Bölüm 04 artık risk kaydı.

### Açık noktalar ve öneriler
- `KVY-AN-28` **[Risk]** "İşleme yapılmamalı" kararlı onaylı VKED de faaliyet eksiğini kapatır; faaliyet "Etkin" yapılabilir. Öneri: bu kararda etkinleştirmeyi engellemek veya yüksek önemli eksik üretmek. **Giderildi (2026-12-08):** Faaliyetin VKED kararı en son onaylanan VKED'den okunur. "İşleme yapılmamalı" kararı faaliyetin etkinleştirilmesini engeller; faaliyet zaten etkinse yüksek önemli `dpia_do_not_proceed` eksiği çıkar, VKED eksiği kapanmaz ve faaliyet sahibine ve hazırlayana bildirim gider; bağlı yapay zekâ sistemlerinde de aynı açık görünür (KVY-İK-13b, 65, 65a, K-059). Test: `tests/test_bolum10_kvkk_yz.py` (FaaliyetDurumu, YapayZeka).
- `KVY-AN-29` **[Risk]** Dört göz ilk açanı esas alır; içeriği başka bir veri koruma rolü yazsa da o kişi onaylayabilir. Öneri: son düzenleyeni ve göndereni de onaydan dışlamak. **Giderildi (2026-12-07):** VKED'de son düzenleyen (`last_edited_by`) ve onaya gönderen (`submitted_by`) de sunucuda tutulur. Hazırlayan, son düzenleyen ve gönderen onaylayamaz veya reddedemez; üçü VKED panelinde görünür (K-047).
- `KVY-AN-30` **[Eksik]** Onaylı VKED'nin gözden geçirme tarihi yoktur; faaliyete yeni kategori, aktarım veya profilleme eklenince geçerliliği sorgulanmaz; yüksek artık riskte ek onay veya risk kaydı yoktur. Öneri: gözden geçirme tarihi, önemli değişiklikte "yeniden değerlendirme gerekli" işareti, yüksek artık riskte risk kaydı. **Giderildi (2026-12-09):** Onaylanan VKED'ye gözden geçirme tarihi ve faaliyetin onay anındaki ölçütleri yazılır; sonradan yeni kategori, özel nitelikli veri, yurt dışı aktarım, profilleme, büyük ölçek veya yeni teknoloji eklenirse ya da tarih geçerse faaliyette yeniden değerlendirme eksiği çıkar. Artık riski Yüksek veya Kritik olan VKED onaylanınca kurumsal risk kaydı açılır. Aralık `privacy.dpia_review_months`, düzeyler ve olasılık–etki `privacy.dpia_residual_risk` politikasındadır (K-072 md. 11).
- `KVY-AN-31` **[Çelişki]** Kılavuz (26-kvkk) VKED'yi "güvencesiz yurt dışı aktarımda" gerekli sayar; kod yeterlilik kararı dışındaki her mekanizmada (standart sözleşme ve bağlayıcı şirket kuralları dâhil) gerekli sayar. Öneri: ölçütü kararla netleştirip kılavuz ile kodu eşitlemek. **Giderildi (2026-12-08):** Kod ve önceki karar doğru: yeterlilik kararı dışındaki her mekanizma (standart sözleşme ve bağlayıcı şirket kuralları dâhil) VKED gerektirir. Kılavuz bu ölçütü anlatır (KVY-İK-18, K-061 md. 18).

## 10.8 KVKK ve GDPR boşluk analizi

**Amaç.** KVKK ve GDPR'ı madde madde değerlendirmek; durumu platform göstergeleri, maddeye eşlenen kontrollerin son testleri ve uyum sorumlusunun değerlendirmesinden türetmek; açık maddeden bulgu ve DÖF açmak; iki mevzuat arasında madde eşlemesi kurmak.

**Kapsam.** Dahil: mevzuat kurulumuna yönlendirme, madde listesi, 13 platform göstergesi, otomatik durum, değerlendirme, uyum göstergesi, bulgu ve DÖF açma, KVKK–GDPR eşlemesi. Hariç: standart kütüphanesi, kapsam dışı işareti, kontrol ve kontrol testi (bkz. Bölüm 05); bulgu ve DÖF yaşam döngüsü (bkz. Bölüm 06).

**Dayanak.** Göstergelerin eşlendiği KVKK md. 4, 5, 6, 7, 10, 11, 12, 13, 16 ve GDPR md. 30 İşleme faaliyetleri kaydı, md. 33 İhlal bildirimi, md. 35 Etki değerlendirmesi (diğer eşlemeler gösterge tablosunda); K-023, K-033.

**Tetikleyiciler.** Ekranın açılması (göstergeler her açılışta hesaplanır); dönemsel değerlendirme (prosedürel); mevzuat değişikliği.

**Girdiler / çıktılar.** Girdi: kütüphanedeki KVKK ve GDPR maddeleri, 10.2–10.7 ve 10.9 kayıtları, eşlenen kontroller ve son testleri, açık bulgular. Çıktı: madde durumu, uyum göstergesi, değerlendirme, bulgu (BLG-) ve DÖF, madde ilişkileri.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Mevzuat metnini ve eşlemeyi kurar, değerlendirir, bulgu açar | Tüm işlemler |
| Tedarikçi Yöneticisi (uyum sorumlusu) | Maddeleri değerlendirir (durum, açık, sorumlu, hedef tarih) | Değerlendirme yazar; bulgu açamaz |
| Denetçi | Açık maddeden bulgu, sorumlu ve hedef tarih verirse DÖF açar | Bulgu ve DÖF yazar; değerlendiremez |
| Birim Kullanıcısı, Görüntüleyici | Analizi ve göstergeleri görür | Okur |
| Değerlendirme sorumlusu (kayıt düzeyi, `owner`) | Açığın giderilmesinden sorumlu; bulguya ve DÖF'e öntanımlı geçer | Sistem denetimi yok |

### Süreç akışı
```mermaid
flowchart TD
  A["Kullanıcı: KVKK / GDPR Boşluk Analizi ekranını açar"] --> B{"Mevzuat metni kurulu mu?"}
  B -->|Hayır| C["Yönetici: Kütüphaneden kur"]
  C --> D
  B -->|Evet| D["Sistem: göstergeleri, kontrolleri, değerlendirmeleri birleştirir, skoru hesaplar"]
  D --> T{"Yeni sürüm kuruldu, önceki sürümde değerlendirme var mı?"}
  T -->|Evet| U["Uyum sorumlusu: Önceki sürümden aktar"]
  U --> E
  T -->|Hayır| E["Yönetici: iki mevzuat kuruluysa Eşlemeyi kur"]
  E --> G["Uyum sorumlusu: Değerlendir, durum ve açık"]
  G --> H{"Durum Uyumlu dışında mı?"}
  H -->|Evet| J["Denetçi: Bulgu aç"]
  H -->|Hayır| K["Sistem: madde durumunu günceller, geçmişe yazar"]
  K --> R{"Gösterge yüksek açık veriyor, süre geçti veya metin değişti mi?"}
  R -->|Evet| S["Sistem: Yeniden değerlendirilmeli işareti"]
  S --> G
  J --> L{"Sorumlu ve hedef tarih var mı?"}
  L -->|Evet| M["Sistem: bulgu ve DÖF açar"]
  L -->|Hayır| N["Sistem: yalnızca bulgu açar"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Okuma yetkili kullanıcı | KVKK Panosu'ndan "KVKK / GDPR boşluk analizi"ni açar, KVKK veya GDPR seçer | Kurulu değilse kurulum bilgisini ve Yöneticiye "Kütüphaneden kur"u gösterir |
| 2 | Sistem | — | Her uygulanabilir maddede göstergeleri, eşlenen etkin kontrollerin son testini, değerlendirmeyi ve açık bulgu sayısını birleştirir |
| 3 | Yönetici | "Eşlemeyi kur" | 26 KVKK–GDPR ilişkisini ekler; var olana dokunmaz |
| 3a | Uyum sorumlusu / Yönetici | Yeni sürüm kurulduysa "Önceki sürümden aktar" | Bu sürümde değerlendirmesi olmayan maddelere önceki sürümlerdeki aynı kodlu maddenin en yeni değerlendirmesini (durum, not, sorumlu, hedef tarih, değerlendiren, tarih) aktarır; kaynak maddeyi kayda ve geçmişe yazar; tekrar çalıştırmak değerlendirilmiş maddeye dokunmaz |
| 4 | Uyum sorumlusu | Maddeyi açar, gösterge kalemlerini, tam metni ve değerlendirme geçmişini inceler, "Değerlendir" der | Kısmen veya uyumsuzda açığı zorunlu tutar; değerlendireni ve zamanı yazar; değerlendirmeyi değişmez geçmişe ekler |
| 4a | Sistem | — | Her açılışta değerlendirmenin geçerliliğini sınar (KVY-İK-71a); "Yeniden değerlendirilmeli" işaretli maddeleri sayaçta ve süzgeçte gösterir |
| 5 | Denetçi / Yönetici | "Bulgu aç" | Açıklamayı denetler; öz değerlendirme kaynaklı bulgu, koşul sağlanırsa DÖF açar |

### Durumlar ve geçişler
```mermaid
stateDiagram-v2
  state "Kapsam dışı" as not_applicable
  state "Değerlendirilmedi" as not_assessed
  state "Uyumsuz" as non_compliant
  state "Kısmen uyumlu" as partial
  state "Uyumlu" as compliant
  [*] --> not_applicable : Kütüphanede kapsam dışı
  [*] --> not_assessed : Veri ve değerlendirme yok
  not_assessed --> non_compliant : Yüksek açık veya başarısız kontrol
  not_assessed --> partial : Diğer açık
  not_assessed --> compliant : Kontroller geçti veya göstergelerde açık yok
  non_compliant --> compliant : Değerlendirme veya açığın kapanması
```

| Durum (ekrandaki ad) | Anlamı | Kim belirler | Koşul / kural |
|---|---|---|---|
| Kapsam dışı | Yükümlülük doğurmayan madde | Kütüphane işareti (Bölüm 05) | Değerlendirme olsa da bu gösterilir; skora girmez |
| Değerlendirilmedi | Veri veya değerlendirme yok | Sistem veya değerlendirme | Skora girmez |
| Uyumsuz / Kısmen uyumlu / Uyumlu | Açığın derecesi | Değerlendirme varsa o, yoksa otomatik durum | KVY-İK-70 |

Değerlendirme varsa madde durumu odur; otomatik durum ("Platform göstergesi") yan yana gösterilir.

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| KVY-İK-68 | Analiz yalnızca KVKK ve GDPR için çalışır; aynı koddaki en son kurulan sürüm kullanılır. | Sistem engeller |
| KVY-İK-69 | Listelenen birim "madde" türündeki kayıtlardır; kapsam dışı maddeler "Kapsam dışı maddeleri göster" seçilmedikçe gizlenir. | Sistem otomatik yapar |
| KVY-İK-70 | Otomatik durum: kapsam dışı → yüksek önemli göstergede açık varsa Uyumsuz → başka açık varsa Kısmen → kontrol varsa (biri başarısız Uyumsuz, hepsi geçti Uyumlu, aksi Kısmen) → kontrol yoksa tüm göstergelerde incelenen kayıt varsa Uyumlu → aksi Değerlendirilmedi. | Sistem otomatik yapar |
| KVY-İK-71 | Değerlendirme Uyumlu, Kısmen uyumlu, Uyumsuz veya Değerlendirilmedi olur; Kısmen ve Uyumsuzda açık en az 5 karakterdir. Madde başına tek güncel kayıt vardır, yenisi üzerine yazar; her değerlendirme ve aktarım ayrıca değişmez geçmişe (madde kodu ve mevzuat sürümüyle) yazılır; geçmiş aynı kodlu maddenin tüm sürümlerini kapsar (K-059). | Sistem engeller; geçmiş veritabanı tetikleyicisiyle değişmez |
| KVY-İK-71a | "Yeniden değerlendirme gerekli" işareti üç durumda çıkar: (1) değerlendirme Uyumlu, otomatik durum Uyumsuz (yüksek önemli göstergede açık veya başarısız kontrol) — bu durumda madde Uyumsuz sayılır ve skora öyle girer; (2) son değerlendirme politika süresinden eski; (3) değerlendirme önceki sürümden aktarıldı ve madde metni bu sürümde değişti (K-059). | Sistem uyarır / işaretler; politika parametresi (`regulation.reassess_months`, 12; 1–60) |
| KVY-İK-71b | Önceki sürümden aktarma, mevzuatın yeni sürümü kurulduğunda ve önceki sürümde aynı kodlu değerlendirilmiş madde varken önerilir; aktarım değerlendirme yazma yetkisi ve kullanıcı oturumu ister; aynı anda tek aktarım çalışır (kilit). Açık bulgu sayısı mevzuatın tüm sürümlerinde aynı kodlu maddeden sayılır; bulgu kaydı taşınmaz (K-059). | Sistem engeller / otomatik yapar |
| KVY-İK-72 | Uyum göstergesi = 100 × (Uyumlu + 0,5 × Kısmen) / (Uyumlu + Kısmen + Uyumsuz); değerlendirilen yoksa skor yoktur. Ekranda iyi ≥ 85, orta ≥ 60. Aynı skor KVKK Panosu'nda kurulu her mevzuat için "(kod) uyum skoru" kartıyla gösterilir; kart bu ekranı açar (K-072). | Sistem otomatik yapar |
| KVY-İK-73 | Bulgu açıklaması en az 10 karakterdir; önem verilmezse uyumsuzda Yüksek, aksi Orta; kaynak öz değerlendirme; başlık "(mevzuat) (madde) (başlık): uyum açığı". Sorumlu ve hedef tarih (yoksa değerlendirmeden) varsa ve kullanıcı DÖF yazabiliyorsa DÖF açılır. Maddedeki açık bulgu sayısı Açık ve İşlemde bulgulardır. | Sistem engeller / otomatik yapar |
| KVY-İK-74 | Eşleme iki mevzuat kuruluyken ve yalnızca Yönetici tarafından kurulur; 26 ilişki "kesişir" türünde, gerekçede "platform eşlemesi; resmî değildir" yazar. | Sistem engeller / otomatik yapar |
| KVY-İK-75 | Değerlendirme Yönetici ve Tedarikçi Yöneticisi, bulgu Yönetici ve Denetçi yetkisindedir; ikisi de kullanıcı oturumu ister. | Sistem engeller |
| KVY-İK-76 | Gösterge başına en çok 25 kayıt listelenir; kalanların sayısı belirtilir. | Sistem otomatik yapar |

Platform göstergeleri (KVY-İK-70):

| Gösterge (ekrandaki ad) | Önem | KVKK | GDPR (kod) | Açık sayılan kayıt |
|---|---|---|---|---|
| Hukuki sebebi olmayan işleme faaliyetleri | Yüksek | md. 5 | `Art. 6` | `legal_basis`, `balance_test` eksiği |
| Özel nitelikli veride md. 6 / Art. 9 dayanağı eksik | Yüksek | md. 6 | `Art. 9` | `special_basis` eksiği |
| Saklama süresi belirlenmemiş faaliyet ve kişisel veri tabloları | Yüksek | md. 4, 7 | `Art. 5`, `Art. 17` | Kuralsız veya pasif kurallı faaliyet; kendi etkin kuralı olmayan kişisel veri tablosu |
| Periyodik imha | Yüksek | md. 7 | `Art. 17` | Gecikmiş veya hiç planlanmamış imha |
| Yurt dışı aktarım mekanizması ve bildirim | Yüksek | md. 9 | `Art. 44`–`Art. 49` | `transfer`, `transfer_notice`, `transfer_late` |
| Aydınlatma metni bağlanmamış faaliyetler | Orta | md. 10 | `Art. 13`, `Art. 14` | `notice` (yayımlanmamış metin dâhil) |
| Veri işleme sözleşmesi olmayan veri işleyenler | Orta | md. 12 | `Art. 28` | DPA işaretsiz veya bağlı sözleşmesinin süresi dolmuş ya da sözleşmesi sona ermiş veri işleyen (KVY-İK-22b) |
| Kişisel verinin sınıfı ve teknik/idari tedbirler | Yüksek | md. 12 | `Art. 32` | Gizli altındaki kişisel kolon; `measures` |
| Kişisel veri ihlali bildirim süresi (`privacy.notification_hours`, varsayılan 72 saat) | Yüksek | md. 12 | `Art. 33`, `Art. 34` | Gerekçesiz geç bildirim; süresi dolmuş, bildirilmemiş açık ihlal (süre ihlal kaydıyla aynı politikadan, KVY-AN-33) |
| İlgili kişi başvurularının süresi | Yüksek | md. 11, 13 | `Art. 12`, `Art. 15`–`Art. 21` | Süresi geçen açık veya geç yanıtlanan başvuru |
| Envanter (VERBİS / işleme kayıtları) kapsamı | Orta | md. 16 | `Art. 30` | Faaliyete bağlı olmayan kişisel veri tablosu; kategori ve kişi grubu eksikleri |
| Veri koruma etki değerlendirmesi | Orta | — | `Art. 35` | `dpia`, `dpia_do_not_proceed`, `dpia_reassess`, `dpia_review` |
| Otomatik karar ve insan gözetimi (yapay zekâ) | Yüksek | md. 11 | `Art. 22` | Otomatik karar veren, gözetimsiz, kullanımdan kalkmamış sistem |

### Kabuller
- `KVY-KB-19` Sonuç ön göstergedir, hukuki görüş değildir; veri yokken madde "Değerlendirilmedi"dir, "Uyumlu" sayılmaz (K-033).
- `KVY-KB-20` Görev ayrılığı: değerlendirmeyi uyum sorumlusu, bulguyu Denetçi açar; Yönetici ikisini de yapabilir (K-033).
- `KVY-KB-21` Mevzuat metinleri resmî kaynaktan, kaynak adresi ve SHA-256 ile kurulur; KVKK–GDPR eşlemesi platform önerisidir (K-023, K-033).

### Varsayımlar
- `KVY-V-18` Göstergeleri besleyen kayıtlar (10.2–10.7, 10.9) güncel ve eksiksizdir. Geçersizse: kayıt girilmeyen alanda gösterge "açık yok" verir.
- `KVY-V-19` Maddeye eşlenen kontrollerin son testi maddenin gereğini temsil eder. Geçersizse: dar kapsamlı tek kontrolün geçmesi maddeyi "Uyumlu" gösterir.

### İstisnalar ve hata durumları
- "Mevzuat KVKK veya GDPR olmalı"; "Mevzuat maddesi bulunamadı"; Yönetici olmayan kullanıcıya "Kurulumu Yönetici yapar (Uyum → Standart kütüphanesi)".
- "Mevzuat kurulu değil" (aktarım); "Değerlendirme geçerlilik süresi 1–60 ay arasında tamsayı olmalı" (politika); geçmiş kaydı değiştirilemez ve API'den yazılamaz.
- "Durum: uyumlu, kısmen, uyumsuz veya değerlendirilmedi"; "Kısmen veya uyumsuz değerlendirmede açığı not olarak yazın"; "Açığı açıklayın (en az 10 karakter)"; "Önce KVKK ve GDPR metinlerini kütüphaneden kurun".

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Mevzuat Uyum Değerlendirmeleri (`tdr_regulation_assessments`) | Madde değerlendirmesi | `clause_id` (tekil), `status`, `note`, `owner`, `due_date`, `assessed_by`, `assessed_at`, `carried_from_id` (aktarıldığı önceki sürüm maddesi) | Üzerine yazılır; okuma API'si ve değerlendirme uç noktası / kod yok |
| Mevzuat değerlendirme geçmişi (`tdr_regulation_assessment_history`) | Her değerlendirme ve aktarımın izi | `clause_id`, `standard_code`, `standard_version`, `clause_code`, `event` (Değerlendirme, Sürüm aktarımı), `status`, `note`, `owner`, `due_date`, `assessed_by`, `assessed_at`, `actor` | Değişmez (`immutable`) / kod yok; okuma API'si ve madde geçmişi uç noktası |
| Madde, madde ilişkisi, bulgu, DÖF | Mevzuat metni, eşleme, açığın takibi | Bkz. Bölüm 05 ve 06 | BLG-YIL-, DOF-YIL- |

### Kontroller, izlenebilirlik ve raporlama
- Denetim izi: `ASSESS`, `CROSSWALK`, `CARRY_OVER`, bulgu ve DÖF `CREATE`; değerlendirme geçmişi ayrıca değişmez tabloda.
- KVKK Panosu: kurulu KVKK ve GDPR için uyum skoru kartları (GRC modülü açık ve madde okuma yetkisi varken).
- Ekran: "Uyum göstergesi", Uyumsuz / Kısmen uyumlu / Değerlendirilmedi / Yeniden değerlendirilmeli sayaçları, "Önceki sürümden aktar" ve eski değerlendirme uyarıları, "Platform göstergeleri" paneli, bölüm bazında madde listesi, süzgeç ve arama; madde çekmecesinde değerlendirme ve yeniden değerlendirme gerekçeleri, değerlendirme geçmişi, gösterge kalemleri (kayda bağlantılı), kontroller, tam metin, kaynak ve SHA-256.

### Diğer süreçlerle bağ ve entegrasyon
- Bölüm 05 madde metni, kapsam dışı işareti ve kontrol testleri; Bölüm 06 bulgu ve DÖF akışı; 10.2–10.7 ve 10.9 göstergelerin kaynağı.

### Açık noktalar ve öneriler
- `KVY-AN-32` **[Risk]** Gösterge kalemleri, madde okuyabilen tüm rollere (Birim Kullanıcısı ve Görüntüleyici dâhil) ihlal kodu ve başlığını, başvuru kodunu gösterir; bu kayıtların okuma kısıtı bu ekranda aşılır. Öneri: kalemleri okuyucunun ilgili kaynaktaki yetkisine göre süzmek, yetkisize yalnızca sayı göstermek. **Giderildi (2026-12-07):** Kalemler okuyucunun ilgili kaynaktaki okuma yetkisine göre süzülür; yetkisiz kalem yalnızca sayıda kalır (`hidden_items`).
- `KVY-AN-33` **[Çelişki]** İhlal göstergesi 72 saati sabit kullanır; ihlal kaydı süreyi `privacy.notification_hours` politikasından alır. Öneri: göstergede politikayı kullanmak. **Giderildi (2026-12-08):** Boşluk analizindeki ihlal göstergesi `privacy.notification_hours` politikasını kullanır; başlık ve ayrıntı süreyi gösterir (K-061 md. 16). Test: `tests/test_bolum06_10_celiski.py` (IhlalSuresiPolitikasi).
- `KVY-AN-34` **[Risk]** Değerlendirme eskimez ve geçmişi tutulmaz: "Uyumlu" girilen madde, gösterge sonradan yüksek açık verse de Uyumlu sayılır; yeni değerlendirme öncekini ezer (iz yalnızca denetim izinde). Öneri: yüksek açıkta veya süre geçince "yeniden değerlendirme gerekli" işareti; değişmez değerlendirme geçmişi. **Giderildi (2026-12-08):** Her değerlendirme değişmez `regulation_assessment_history` kaydına yazılır ve madde çekmecesinde listelenir. "Yeniden değerlendirme gerekli" işareti üç durumda çıkar: Uyumlu beyan ile Uyumsuz otomatik durum çelişirse (madde Uyumsuz sayılır), değerlendirme `regulation.reassess_months` süresinden eskiyse, önceki sürümden aktarılan maddenin metni değiştiyse (KVY-İK-71, 71a, K-059). Test: `tests/test_bolum10_kvkk_yz.py` (MevzuatDegerlendirmesi).
- `KVY-AN-35` **[Risk]** Mevzuatın yeni sürümü kurulunca önceki sürüm maddelerindeki değerlendirme ve bulgu bağları taşınmaz. Öneri: aynı madde kodunda değerlendirmeyi aktaran geçiş adımı. **Giderildi (2026-12-08):** Yeni sürüm kurulunca ekran "Önceki sürümden aktar" önerir; aktarım aynı kodlu maddenin en yeni değerlendirmesini (durum, not, sorumlu, hedef tarih, değerlendiren, tarih) kaynağıyla taşır ve geçmişe yazar; açık bulgu sayısı mevzuatın tüm sürümlerinde aynı kodlu maddeden sayılır (KVY-İK-71b, K-059). Test: `tests/test_bolum10_kvkk_yz.py` (MevzuatDegerlendirmesi).
- `KVY-AN-36` **[Eksik]** Mevzuat skoru kartı üreten işlev (`overview_cards`) tanımlı ama kullanılmıyor; KVKK Panosu'nda skor görünmez. Öneri: panoya eklemek veya işlevi kaldırmak. **Giderildi (2026-12-09):** KVKK Panosu, kurulu KVKK ve GDPR metinleri için uyum skoru kartlarını gösterir; renk eşikleri boşluk analiziyle aynıdır ve kart ilgili mevzuatın boşluk analizini açar. Kartlar GRC modülü açıkken ve madde okuma yetkisi olan kullanıcıya görünür (K-072 md. 12).

## 10.9 Yapay zekâ sistemleri envanteri ve sihirbaz

**Amaç.** Kurumun geliştirdiği, satın aldığı veya hizmet olarak kullandığı yapay zekâ sistemlerini kaydetmek; AB Yapay Zekâ Tüzüğü risk sınıfını sihirbazla belirleyip dayanak ve role göre yükümlülükleri yazmak; sistemi veri varlıklarına ve KVKK envanterine bağlayıp açıkları kural olarak göstermek.

**Kapsam.** Dahil: sistem kaydı, veri varlığı bağı, yedi adımlı "Risk sınıflandırma sihirbazı", role göre yükümlülük listesi, açıklar, sağlık kontrolü, İşlerim, CSV, politikadan okunan uygulama takvimi, tablo ekranı notu, Firma 360 "Yapay zekâ" sekmesi. Hariç: ISO/IEC 42001 eşlemesi (lisanslı metin bekliyor); FRIA ve performans değerlendirmesinin içeriği (yalnızca tarih ve özet); soy kütüğü etki analizi (bkz. Bölüm 09); platformun kendi yapay zekâ yardımı (K-025, bkz. Bölüm 01).

**Dayanak.** AB Yapay Zekâ Tüzüğü (2024/1689) md. 5 Yasak uygulamalar, md. 6 Yüksek riskli sınıflandırma, Ek III Yüksek riskli alanlar, md. 50 Şeffaflık; KVKK md. 11 İlgili kişinin hakları, md. 16 VERBİS; GDPR md. 30, md. 35; K-034.

**Tetikleyiciler.** Yeni sistem; sınıflandırılmamış sistem (açık ve sağlık kontrolü); yanıtların değişmesi (kullanıcı yeniden sınıflandırır); gözden geçirme tarihinin yaklaşması (İşlerim).

**Girdiler / çıktılar.** Girdi: sistem bilgileri, sihirbaz yanıtları, bağlı tablolar ve kişisel veri işaretleri, faaliyet, VKED. Çıktı: YZS- kodlu sistem, risk sınıfı, dayanak, yükümlülükler, açıklar, CSV.

### Roller
| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Birim Kullanıcısı | Kendi biriminin sistemini kaydeder, sınıflandırır, veri varlığı bağlar | Yazar (yalnızca kendi birimi) |
| Tedarikçi Yöneticisi, Yönetici | Tüm sistemleri yönetir ve sınıflandırır | Yazar (tümü) |
| Denetçi, Görüntüleyici | Envanteri, sınıfı, açıkları görür; CSV alır | Okur |
| İş sahibi ve teknik sorumlu (`owner`, `technical_owner`) | Yüksek önemli açıkları ve gözden geçirmeyi İşlerim'de görür | Sistem denetimi yok |

### Süreç akışı
```mermaid
flowchart TD
  A["Birim Kullanıcısı: sistemi kaydeder, veri varlıklarını bağlar"] --> C["Kullanıcı: Sınıflandır ile yedi adımı yanıtlar"]
  C --> S1{"Adım 1: md. 5 yasaklı uygulama işaretli mi?"}
  S1 -->|Evet| R1["Sistem: Yasaklı uygulama"]
  S1 -->|Hayır| S2{"Adım 2: Ek I ürün güvenliği bileşeni mi?"}
  S2 -->|Evet| R2["Sistem: Yüksek risk"]
  S2 -->|Hayır| S3{"Adım 3: Ek III alanı seçili mi?"}
  S3 -->|Evet| S4{"Adım 4: md. 6(3) istisnası var ve profil çıkarmıyor mu?"}
  S4 -->|Hayır| R2
  S4 -->|Evet| S6
  S3 -->|Hayır| S6{"Adım 6: md. 50 şeffaflık işaretli mi?"}
  S6 -->|Evet| R3["Sistem: Sınırlı risk"]
  S6 -->|Hayır| R4["Sistem: Asgari risk"]
  R2 --> F1{"Adım 5: kullanıcı rolü ve kamu hizmeti, kredi veya sigorta alanı mı?"}
  F1 -->|Evet| F2["Sistem: FRIA gerekli"]
  R2 --> IR{"Kurumun rolü ithalatçı veya dağıtıcı mı?"}
  IR -->|Evet| IR2["Sistem: md. 23 veya md. 24 yükümlülükleri ve md. 25(1) rol değişimi uyarısı; FRIA aranmaz"]
  R1 & R2 & R3 & R4 --> D["Sistem: sınıf, dayanak, yükümlülükleri yazar; açıkları hesaplar"]
  D --> E["İş sahibi: açıkları giderir"]
  D --> P{"Sınıf Yasaklı ve sistem geliştirme, pilot veya kullanımda mı?"}
  P -->|Evet| N["Sistem: iş sahibi, teknik sorumlu ve Yöneticilere bildirir"]
  E --> Q{"Rol, amaç, etkilenen kişiler, veri veya otomatik karar değişti mi?"}
  Q -->|Evet| W["Sistem: Yeniden sınıflandırma gerekli açığı"]
  W --> C
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Birim Kullanıcısı / Tedarikçi Yöneticisi | Ad, kullanım amacı, kurumun rolü, kaynağı, tedarikçi, model türü, kurulum, yaşam döngüsü, iş sahibi, teknik sorumlu, süreç, birim, CMDB öğesi, kişisel / özel nitelikli veri, otomatik karar, insan gözetimi, şeffaflık bildirimi, log süresi, faaliyet, VKED, FRIA tarihi, son değerlendirme, gözden geçirme girer | YZS- kodunu üretir; sınıfı "Sınıflandırılmadı" bırakır; birim kapsamını, log süresini, VKED–faaliyet tutarlılığını denetler |
| 2 | Kullanıcı | "Veri varlıkları": tablo ve kullanım (Eğitim verisi, İnce ayar verisi, Girdi, Çıktı, Referans) | Listeyi eşitler; tabloyu ve kullanımı denetler |
| 3 | Kullanıcı | "Sınıflandır": yedi adım, "Sınıflandır ve kaydet" | Seçenekleri doğrular; sınıf, dayanak, role göre yükümlülük ve FRIA gerekliliğini hesaplar; yanıtlarla kayda ve denetim izine yazar |
| 4 | İş sahibi | "Açıklar" panelindeki eksikleri giderir | Açıkları yeniden hesaplar; uygulama tarihi gelmemiş yükümlülüğün açığını düşük önemle ve tarihiyle gösterir (KVY-İK-89) |
| 5 | Kullanıcı | Sınıflandırmayı etkileyen alanı değiştirir veya kişisel veri içeren tablo bağlar | Sınıfı silmeden "Yeniden sınıflandırma gerekli" gerekçesini kayda yazar ve yüksek önemli açık üretir; sihirbaz yeniden çalışınca gerekçe temizlenir (KVY-İK-85b) |
| 6 | Kullanıcı | Yaşam döngüsünü değiştirir | Yasaklı sınıftaki sistemi geliştirme, pilot veya kullanım aşamasına almayı reddeder (KVY-İK-85a) |

### Durumlar ve geçişler
```mermaid
stateDiagram-v2
  state "Sınıflandırılmadı" as unassessed
  state "Yasaklı uygulama" as prohibited
  state "Yüksek risk" as high
  state "Sınırlı risk (şeffaflık)" as limited
  state "Asgari risk" as minimal
  [*] --> unassessed : Kayıt
  unassessed --> prohibited : Sihirbaz
  unassessed --> high : Sihirbaz
  unassessed --> limited : Sihirbaz
  unassessed --> minimal : Sihirbaz
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Sınıflandırılmadı | Sihirbaz çalışmadı | Sistem | Elle girilemez; geri dönülmez |
| Yasaklı uygulama / Yüksek risk / Sınırlı risk (şeffaflık) / Asgari risk | Tüzük sınıfı | Sihirbazı kaydeden yazma yetkili kullanıcı | Karar sırası yukarıda; sınıflar arasında her yöne yeniden sınıflandırmayla geçilir |

Yaşam döngüsü (Fikir / değerlendirme, Geliştirme, Pilot, Kullanımda, Kullanımdan kalktı) serbestçe değişir; tek kural, Yasaklı uygulama sınıfındaki sistemin Geliştirme, Pilot veya Kullanımda aşamasına alınamamasıdır. Zaten bu aşamalardaki sistem sınıflandırma Yasaklı çıkınca kendiliğinden kalkmaz (kayıt gerçeği yansıtır); kritik açık sürer ve bildirim gider (K-059).

### İş kuralları
| No | Kural | Uygulama |
|---|---|---|
| KVY-İK-77 | Risk sınıfı, dayanak, yanıtlar, sınıflandıran ve zaman yalnızca sihirbaz uç noktasıyla yazılır. | Sistem engeller |
| KVY-İK-78 | Sıra: yasaklı uygulama → Yasaklı; ürün güvenliği bileşeni veya istisnasız Ek III → Yüksek risk; şeffaflık → Sınırlı risk; aksi Asgari risk. md. 6(3) istisnası profil çıkaran sistemde uygulanmaz ve bu durum dayanağa yazılır. "Yasaklı uygulama, yüksek riskli alan veya şeffaflık yükümlülüğü işaretlenmedi" cümlesi yalnızca başka dayanak yoksa yazılır; istisnayla asgariye inen sistemde dayanak Ek III alanını ve istisnayı anlatır (KVY-AN-38). | Sistem otomatik yapar |
| KVY-İK-79 | Yükümlülükler: tümüne md. 4 (okuryazarlık); yasaklıya md. 5; yüksek riskte sağlayıcıya md. 9–17, 43, 49, 72, 73, kullanıcıya (ve sağlayıcı ve kullanıcıya) md. 26 bentleri ve md. 86, ithalatçıya md. 23, dağıtıcıya md. 24 bentleri ve ikisine md. 25(1) rol değişimi uyarısı (K-072); istisnada md. 6(4); şeffaflıkta md. 50 bentleri (yasaklı hariç); asgaride md. 95; genel amaçlı model sağlayıcısına md. 53. | Sistem otomatik yapar |
| KVY-İK-80 | FRIA (md. 27), yüksek riskte yalnızca kullanıcı ve sağlayıcı ve kullanıcı rolünde, kurum kamu hizmeti sunuyorsa veya kredi değerliliği ya da hayat/sağlık sigortası alanı seçiliyse gereklidir; ithalatçı ve dağıtıcıda gerekli sayılmaz, böylece sihirbaz ve `fria` açığı aynı kuralı izler (K-072). | Sistem otomatik yapar |
| KVY-İK-81 | Sihirbazda tanımsız seçenek reddedilir; sonuç (dayanak en çok 4000 karakter) önceki sınıfın üzerine yazılır; denetim izine önceki ve yeni sınıf ile yanıtlar düşer. | Sistem engeller / otomatik yapar |
| KVY-İK-82 | Özel nitelikli veri işareti kişisel veri işaretini açar; log saklama 0–600 ay olmalıdır; VKED sistemin faaliyetine ait olmalıdır. | Sistem engeller / otomatik yapar |
| KVY-İK-83 | Veri varlığı listesi en çok 200 kalemdir; tamsayı tablo kimliği, geçerli kullanım ve kaldırılmamış tablo gerekir; liste eşitlenir. | Sistem engeller |
| KVY-İK-84 | Sistem, işareti açıksa veya bağlı tablolardan birinde kişisel veri kolonu varsa kişisel veri işliyor sayılır. | Sistem otomatik yapar |
| KVY-İK-85 | Açıklar kullanımdan kalkmamış sistemde hesaplanır (aşağıdaki tablo). | Sistem uyarır / işaretler |
| KVY-İK-85a | Yasaklı uygulama sınıfındaki sistem Geliştirme, Pilot veya Kullanımda aşamasına alınamaz; sınıflandırma bu aşamalardaki sistemi Yasaklı bulursa iş sahibine, teknik sorumluya ve Yöneticilere "Yasaklı yapay zekâ uygulaması" bildirimi gider (K-059). | Sistem engeller ve bildirir |
| KVY-İK-85b | Sınıflandırılmış sistemde rol, amaç, etkilenen kişiler, otomatik karar, kişisel veri, özel nitelikli veri veya genel amaçlı model alanı değişirse ya da kişisel veri kolonu olan tablo bağlanırsa "Yeniden sınıflandırma gerekli" gerekçesi birikerek yazılır (en çok 500 karakter); sınıf ve yükümlülükler görünmeye devam eder; gerekçe yalnızca sihirbazla temizlenir ve formdan yazılamaz (K-059). | Sistem otomatik yapar |
| KVY-İK-86 | Sağlık kontrolü: yasaklı ve kullanımdan kalkmamış (kritik), sınıflandırılmamış (orta), insan gözetimsiz yüksek risk veya otomatik karar (yüksek), kişisel veri işleyip envanterde olmayan (yüksek). Uygulama tarihi gelmemiş yükümlülüğün açığı sağlık kontrolüne girmez (KVY-İK-89). | Sistem uyarır / işaretler |
| KVY-İK-87 | İş sahibi veya teknik sorumlunun İşlerim'ine kritik / yüksek açığı olan veya gözden geçirmesi 30 gün içinde olan sistemler düşer. | Sistem otomatik yapar |
| KVY-İK-88 | Birim Kullanıcısı yalnızca birimi kendi birimi olan sistemi yazar, sınıflandırır ve bağlar. | Sistem engeller |
| KVY-İK-89 | Uygulama takvimi (md. 113) politikadan okunur; her maddede tarih, kapsam (yasaklı uygulamalar, genel amaçlı modeller, Ek III yüksek risk, şeffaflık, Ek I ürün güvenliği) ve açıklama vardır; varsayılan beş madde 2025-02-02, 2025-08-02, 2026-08-02 (Ek III ve şeffaflık) ve 2027-08-02'dir. Kapsamının uygulama tarihi gelmemiş açık (`prohibited`, `transparency`; yüksek riskte `oversight`, `logs`, `fria`, `evaluation`, Ek I dayanaklı sistemde Ek I tarihine göre) düşük önemle ve "Uygulama tarihi: GG.AA.YYYY" ekiyle gösterilir ve sağlık kontrolüne girmez (K-072). | Politika parametresi (`ai.act_timeline`) |

Açıklar (KVY-İK-85):

| Anahtar | Koşul | Önem | Koddaki dayanak |
|---|---|---|---|
| `unassessed` | Sınıflandırılmadı | Yüksek | Tüzük md. 6 |
| `prohibited` | Yasaklı uygulama | Kritik | Tüzük md. 5 |
| `owner` | İş sahibi boş | Orta | — |
| `oversight` | Yüksek risk, insan gözetimi boş | Yüksek | Tüzük md. 14, 26(2) |
| `automated` | Otomatik karar, insan gözetimi boş | Yüksek | KVKK md. 11(1)(g), GDPR `Art. 22` |
| `logs` | Yüksek risk, log süresi yok veya 6 aydan az | Orta | Tüzük md. 26(6) |
| `fria` | Yüksek risk, kullanıcı veya sağlayıcı ve kullanıcı rolü, FRIA gerekli, tarih yok | Yüksek | Tüzük md. 27 |
| `transparency` | Yüksek veya sınırlı risk, şeffaflık bildirimi yok | Orta | Tüzük md. 50, 26(11) |
| `evaluation` | Yüksek risk, son 12 ayda değerlendirme yok | Orta | Tüzük md. 9, 15, 26(5) |
| `personal_flag` | Bağlı tabloda kişisel veri var, işaret kapalı | Orta | — |
| `reclassify` | Sınıflandırmayı etkileyen alan veya veri değişti (KVY-İK-85b) | Yüksek | Tüzük md. 6 |
| `activity` | Kişisel veri işliyor, faaliyet bağlı değil veya bağlı faaliyet Etkin değil (K-059) | Yüksek | KVKK md. 16, GDPR `Art. 30` |
| `dpia` | Kişisel veri ve (yüksek risk, otomatik karar veya özel nitelikli), VKED bağlı değil veya bağlı VKED Onaylı değil (K-059) | Orta | GDPR `Art. 35` |
| `dpia_do_not_proceed` | Bağlı VKED onaylı ve kararı "İşleme yapılmamalı" (K-059) | Yüksek | GDPR `Art. 35`, `Art. 36` |
| `supplier` / `data` | Satın alınan sistemde tedarikçi yok / Pilot veya Kullanımda sistemde veri varlığı yok | Düşük | — / Tüzük md. 10 |
| `review` | Gözden geçirme tarihi geçmiş | Düşük | — |

Kapsamının uygulama tarihi gelmemiş açık (`prohibited`, `transparency`, `oversight`, `logs`, `fria`, `evaluation`) önemi ne olursa olsun düşük önemle ve uygulama tarihiyle gösterilir (KVY-İK-89).

### Kabuller
- `KVY-KB-22` Sınıflandırma Tüzüğün yayımlanmış metnine dayanan ön değerlendirmedir; sınıf elle girilmez (K-034).
- `KVY-KB-23` İthalatçı ve dağıtıcı sihirbazda kendi yükümlülükleriyle (md. 23, md. 24) değerlendirilir; kurum sistemi kendi işinde de kullanıyorsa rol "Kullanıcı" veya "Sağlayıcı ve kullanıcı" seçilir, md. 25(1) uyarısı bunu hatırlatır (K-072).
- `KVY-KB-24` Kişisel veri işleyen sistem bir işleme faaliyetidir ve KVKK envanterine bağlanır; uygulama tarihleri `ai.act_timeline` politikasındadır, ekran yürürlükteki metnin doğrulanmasını önerir (K-034, K-072).

### Varsayımlar
- `KVY-V-20` Sihirbazı yanıtlayan kişi sistemin kullanım bağlamını ve Tüzük kavramlarını bilir. Geçersizse: yanlış sınıf ve eksik yükümlülük oluşur; onay adımı yoktur.
- `KVY-V-21` Bağlı tabloların kişisel veri işaretleri (10.1) günceldir. Geçersizse: kişisel veri, faaliyet ve VKED açıkları çıkmaz.
- `KVY-V-22` Yönetici Tüzük uygulama tarihlerindeki değişikliği `ai.act_timeline` politikasına işler. Geçersizse: takvim ve açık önemi eski tarihle hesaplanır; düzeltme politika değişikliğidir, kod değişikliği gerekmez.

### İstisnalar ve hata durumları
- Formda sınıf veya yeniden sınıflandırma gerekçesi gönderilirse "Bu alanlar sunucu tarafından yazılır: …".
- "Yasaklı uygulama olarak sınıflanan sistem geliştirme, pilot veya kullanım aşamasına alınamaz (Tüzük md. 5). Sınıflandırma yanlışsa sihirbazı yeniden çalıştırın."
- Sihirbaz: "Yanıtlar nesne olmalı"; "(adım adı): tanımsız seçenek"; "md. 6(3) istisnası tanımsız".
- "Kayıt saklama süresi 0–600 ay olmalı"; takvim politikasında "Uygulama takvimi 1–20 maddelik liste olmalı", "Takvimdeki her tarih YYYY-AA-GG biçiminde olmalı", "Takvim kapsamı şunlardan biri olmalı: …", "Takvimin her maddesinde 5–300 karakter açıklama olmalı"; "Seçilen VKED başka bir işleme faaliyetine ait"; "items: en çok 200 veri varlığı listesi olmalı"; "Her kalemde table_id (tamsayı) ve geçerli kullanım gerekli"; "Veri varlığı bulunamadı: (kimlik)".

### Veri
| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Yapay Zekâ Sistemleri (`tdr_ai_systems`) | Sistem, sınıf, yönetişim | `purpose`, `role`, `source_type`, `supplier_id`, `model_type`, `gpai_based`, `lifecycle`, `owner`, `technical_owner`, `org_unit_id`, `ci_id`, `risk_class`, `risk_basis`, `classification_json`, `classified_by`, `classified_at`, `reclassify_reason` (sunucu), `uses_personal_data`, `uses_special_data`, `automated_decision`, `human_oversight`, `transparency_notice`, `log_retention_months`, `activity_id`, `dpia_id`, `fria_done_on`, `last_evaluated_on`, `review_date` | Değişir; sınıf alanları yalnızca sihirbazla / YZS- |
| Sistemin veri varlıkları (`tdr_ai_system_tables`) | Sistem ↔ tablo ve kullanım | `ai_system_id` + `table_id` (tekil), `usage`, `note` | API'si yok |

### Kontroller, izlenebilirlik ve raporlama
- Denetim izi: açma, güncelleme, `CLASSIFY`, `LINK`, CSV `EXPORT`. Bildirim "Yasaklı yapay zekâ uygulaması" (KVY-İK-85a).
- Envanter ekranı: göstergeler, sınıf dağılımı süzgeci, arama, "Yalnızca açığı olanlar", "Uygulama takvimi (Tüzük md. 113)", "CSV indir". Sistem ekranı: "Açıklar" (uygulama tarihi gelmemiş açıkta "Uygulama (tarih)" etiketi), "AB Yapay Zekâ Tüzüğü", "Veri varlıkları", "KVKK / GDPR ve gözetim".
- Sağlık kontrolü dört madde; İşlerim "Yapay zekâ sistemlerim"; tablo ekranında "Yapay zekâ sistemleri bu tabloyu kullanıyor"; Firma 360 "Yapay zekâ" sekmesi.

### Diğer süreçlerle bağ ve entegrasyon
- Bölüm 09 veri varlıkları ve etki analizi (değişen tablonun sistemleri ve sahipleri); Bölüm 02 tedarikçi; Bölüm 08 süreç ve CMDB öğesi; 10.2 faaliyet, 10.7 VKED, 10.8 otomatik karar göstergesi.

### Açık noktalar ve öneriler
- `KVY-AN-37` **[Risk]** Sınıflandırma tek kişiyle tamamlanır; onay yoktur; Birim Kullanıcısı kendi biriminin sistemini "Asgari risk" olarak kaydedebilir; geçmiş yalnızca denetim izindedir. Öneri: Ek III alanı veya istisna seçilip yüksek risk dışı çıkan sonuçta uyum sorumlusu onayı. **Giderildi (2026-12-07):** Ek III alanı veya md. 6(3) istisnası seçilip yüksek risk dışında çıkan sınıflandırma uyum onayı bekler. Kapsam `ai.classification_approval` politikasıyla belirlenir: derogation, all veya none. Onayı sınıflandıran dışındaki yönetim yetkili kullanıcı verir; iade edilen sınıf "Belirlenmedi"ye döner. Geçmiş değiştirilemez `ai_classifications` kaydında tutulur (K-047).
- `KVY-AN-38` **[Çelişki]** Ek III alanı seçilip md. 6(3) istisnasıyla asgari çıkan sistemin dayanağına "yüksek riskli alan işaretlenmedi" anlamındaki asgari cümlesi de eklenir; iki dayanak satırı çelişir. Öneri: bu cümleyi yalnızca hiçbir seçim yokken eklemek. **Giderildi (2026-12-08):** "İşaretlenmedi" cümlesi yalnızca başka dayanak yoksa yazılır; md. 6(3) istisnasıyla asgariye inen sistemin dayanağı Ek III alanını ve istisnayı anlatır (KVY-İK-78, K-061 md. 19). Test: `tests/test_bolum06_10_celiski.py` (AsgariRiskGerekcesi).
- `KVY-AN-39` **[Eksik]** İthalatçı ve dağıtıcıya Tüzük'ün bu rollere özgü yükümlülükleri listelenmez; sihirbaz bu rollerde FRIA gerekli diyebilir, ama FRIA açığı yalnızca kullanıcı ve sağlayıcı ve kullanıcı rolünde hesaplanır. Öneri: rol başına yükümlülük listesi ve tutarlı FRIA kuralı. **Giderildi (2026-12-09):** Yüksek riskli sistemde ithalatçıya md. 23, dağıtıcıya md. 24 yükümlülükleri ve md. 25(1) rol değişimi uyarısı listelenir; kullanıcı yükümlülükleri (md. 26) yalnızca kullanıcı rollerine yazılır. FRIA yalnızca kullanıcı ve sağlayıcı ve kullanıcı rolünde gerekli sayılır; sihirbaz ve `fria` açığı aynı kuralı izler (K-072 md. 13).
- `KVY-AN-40` **[Risk]** VKED açığı bağlı VKED'nin Onaylı olmasını, faaliyet açığı faaliyetin Etkin olmasını aramaz. Öneri: Onaylı VKED ve Etkin faaliyet şartı. **Giderildi (2026-12-08):** Faaliyet açığı bağlı faaliyetin Etkin olmasını, VKED açığı bağlı VKED'nin Onaylı olmasını arar; onaylı VKED "İşleme yapılmamalı" dediyse yüksek önemli `dpia_do_not_proceed` açığı çıkar (K-059). Test: `tests/test_bolum10_kvkk_yz.py` (YapayZeka).
- `KVY-AN-41` **[Risk]** Yasaklı sınıftaki sistem "Kullanımda" kalabilir (yalnızca kritik açık ve sağlık kontrolü); rol, amaç veya veri değişince sınıf geçersizlenmez. Öneri: yasaklı sınıfta yaşam döngüsünü sınırlamak; önemli alan değişiminde yeniden sınıflandırma istemek. **Giderildi (2026-12-08):** Yasaklı sınıftaki sistem Geliştirme, Pilot veya Kullanımda aşamasına alınamaz; sınıflandırma bu aşamadaki sistemi Yasaklı bulursa iş sahibine, teknik sorumluya ve Yöneticilere bildirim gider. Rol, amaç, etkilenen kişiler, otomatik karar, kişisel veya özel nitelikli veri, genel amaçlı model değişince ya da kişisel veri içeren tablo bağlanınca sınıf silinmeden "Yeniden sınıflandırma gerekli" gerekçesi ve yüksek önemli açık çıkar; gerekçe yalnızca sihirbazla temizlenir (KVY-İK-85a, 85b, K-059). Test: `tests/test_bolum10_kvkk_yz.py` (YapayZeka).
- `KVY-AN-42` **[Eksik]** Uygulama takvimi kodda sabittir ve açık önemine yansımaz; CLAUDE.md süreç kuralını `policies` tablosunda tutmayı ister. Öneri: takvimi politika parametresine taşımak. **Giderildi (2026-12-09):** Uygulama takvimi `ai.act_timeline` politikasına taşındı; her maddenin kapsamı (yasaklı, genel amaçlı model, Ek III, şeffaflık, Ek I) vardır ve yönetici tarihi Politika Parametreleri'nden günceller. Kapsamının tarihi gelmemiş yükümlülüğün açığı düşük önemle, uygulama tarihiyle gösterilir ve sağlık kontrolüne girmez (K-072 md. 14).
- `KVY-AN-43` **[Karar bekliyor]** ISO/IEC 42001 eşlemesi lisanslı metin gelince yapılacaktır (DURUM.md bekleyenler); envanter bugün yalnızca Tüzük'e göre değerlendirir. **Karar verildi (2026-12-09):** Kurum kararı (K-077 md. 3): eşleme lisanslı ISO/IEC 42001 metni kuruma ulaştığında yapılır; standart metni lisanssız olarak repoya veya platforma alınmaz. Madde açık kalır ve kurumdan karar değil, lisanslı metin bekler.

## 10.10 İzlenebilirlik

| Alt süreç | Kod (modül / kaynak) | Kararlar | Kılavuz |
|---|---|---|---|
| 10.1 Kişisel veri keşfi | `tedarik/modules/privacy.py` (`pii_suggestions`, `column_categories`, `personal_data_categories`; `discover`, `discover_after_import`, `apply_sample_stats`, `apply_category`), `tedarik/modules/datagov.py` (`import_structure`), `tedarik/modules/collection.py` (`collector_push`), `tedarik/pii.py` (`is_ipv6`, `is_passport`, `is_plate`), `tedarik/static/privacy.js` | K-028, K-029, K-031, K-059, K-072 | 26-kvkk §1 |
| 10.2 İşleme envanteri | `privacy.py` (`processing_activities` ve eşleme tabloları; `activity_gaps`, `dpia_required`, VERBİS dışa aktarımı, `table_risks`, `raise_risk`, `privacy_overview`, `dpia_verdict`, `processor_dpa`, `DPA_MISSING_SQL`, `verbis_export`, `privacy_reminders`, `my_work_items`), `privacy.js`, `tedarik/static/pages.js` | K-029, K-059, K-072 | 26-kvkk §2 |
| 10.3 Saklama ve imha | `privacy.py` (`retention_rules`, `disposal_runs`, `disposal_items`; `disposal_state`, `disposal_generate`, `disposal_complete`, `completion_check`, `disposal_cancel`, `_failed_disposal_actions`), `privacy.js` | K-009, K-029, K-048, K-059, K-072 | 26-kvkk §3 |
| 10.4 Veri talepleri | `privacy.py` (`data_requests`, `data_request_columns`; `request_action`, `request_columns`, `check_request`, `activity_covers`, `end_kinds`, `allowed_methods`, `privacy_reminders`, `health_checks`, `my_work_items`), `privacy.js`, `pages.js` | K-029, K-046, K-059, K-072 | 26-kvkk §4 |
| 10.5 İlgili kişi başvuruları | `privacy.py` (`subject_requests`, `subject_request_tables`; `subject_state`, `subject_suggest_tables`, `privacy_reminders`, `_subject_text`, `subject_tasks`, `subject_task_gaps`, `subject_request_retention`), `tedarik/pii.py` (`find_in_text`), `tedarik/schema.py` ve `tedarik/migrate.py` (`unlock_when`) | K-009, K-029, K-048, K-059, K-072 | 26-kvkk §5 |
| 10.6 Kişisel veri ihlali | `tedarik/modules/incidents.py` (`privacy_breaches`, `breach_state`, `breach_reminders`, `health_checks`, `breach_retention`), `privacy.py` (`breach_data_tables`, `breach_assets`), `tedarik/static/ops.js`, `tedarik/static/app.js` (`transition`) | K-027, K-029, K-048, K-059, K-072 | 26-kvkk §6 |
| 10.7 VKED | `privacy.py` (`dpias`, `dpia_action`, `dpia_required`, `dpia_verdict`, `activity_snapshot`, `dpia_changes`, `_dpia_residual_risk`), `tedarik/modules/risks.py` (kaynak "VKED"), `privacy.js` | K-029, K-047, K-059, K-072 | 26-kvkk §2 |
| 10.8 Boşluk analizi | `tedarik/modules/regulation.py` (`regulation_assessments`, `DEFINITIONS`, `auto_status`, `assess`, `raise_finding`, `CROSSWALK`, `regulation_assessment_history`, `carry_over`, `history`, `overview_cards`, `ind_processors`, `ind_dpia`), `tedarik/static/regulation.js`, KVKK Panosu (`privacy.js`) | K-023, K-033, K-059, K-072 | 26-kvkk §7 |
| 10.9 Yapay zekâ envanteri | `tedarik/modules/ai_inventory.py` (`ai_systems`, `ai_system_tables`; `classify`, `gaps`, `health_checks`, `TIMELINE`, `timeline`, `applies_from`, `GAP_SCOPE`, `OBLIGATIONS`, `mark_reclassify`), `tedarik/static/aisystems.js` | K-025, K-034, K-047, K-059, K-072 | 27-yapay-zeka |
