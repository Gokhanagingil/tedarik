# 05. Kontrol yönetimi ve uyum çerçevesi

> Özet: Bu bölüm standart ve madde kütüphanesini, kontrol hedefleri ve kontrol kütüphanesini, kontrolün birinci hatta dönemsel icrasını ve kontrol sahibinin onayını, iç denetçinin bağımsız testini ve ikinci hat uyum işlerini anlatır. İkinci hat işleri yükümlülük, politika istisnası, okundu beyanı, uygulama ve platform erişim gözden geçirmesidir. Akış K-015 (GRC iş modeli), K-023 (standart kütüphanesi), K-026 (güvence ve uyum), K-027 (erişim gözden geçirme), K-038 (kontrol görevleri), K-042 (istisna ve platform erişimi) ve K-043 (izlenebilirlik) kararlarına dayanır. Bölüm, kullanıcının "kontrol sahibi icra eder ve sonucunu kontrol eder; iç denetçi periyodik olarak denetler" talebinin sistemde nasıl karşılandığını ve görev ayrılığının nerede sistemce sağlandığını, nerede prosedüre bırakıldığını gösterir.

## 5.0 Bölüm bağlamı

Alt süreçler ve bağları:

- **5.1 Standart ve madde kütüphanesi, çapraz eşleme:** Kontrolün hangi gereksinimi karşıladığının dayanağıdır. Madde ilişkisi bulgu etkisini ve entegre denetim gruplamasını besler (bkz. Bölüm 06).
- **5.2 Kontrol hedefleri ve kontrol kütüphanesi:** Kontrolü madde, süreç, hedef, risk ve dokümanla eşler. Görev üretimi ve test sıklığı kontrolde tanımlanır.
- **5.3 Kontrol görevleri:** Birinci hat icrasıdır: uygulayıcı icra eder, kontrol sahibi onaylar.
- **5.4 Kontrol testi ve etkinlik değerlendirmesi:** Üçüncü hattın testidir. Denetçi icra kayıtlarını örnekler, değiştirilemez test sonucu yazar. Başarısız sonuç bulgu açar (bkz. Bölüm 06).
- **5.5–5.9 İkinci hat uyum işleri:** Yükümlülük, istisna, okundu beyanı ve erişim gözden geçirmesi. Sonuçları kontrole, kanıta ve riske bağlanır.
- **5.10 Uyum izlenebilirliği ve Uyum Panosu:** Madde → kontrol → hedef → risk → doküman → bulgu zincirini ve göstergeleri birleştirir.

Kayıt düzeyindeki görevler ile sistem rolleri ayrı kavramlardır. Sistem rolleri Yönetici, Tedarikçi Yöneticisi, Birim Kullanıcısı, Denetçi ve Görüntüleyicidir; bunlara MCP anahtarı ve toplayıcı anahtarı gibi makine kimlikleri eklenir. Kayıt düzeyindeki görevler kayıttaki bir kullanıcı adı alanıdır ve sistem rolü değildir: kontrol sahibi (`owner`), uygulayıcı (`performer`), onaylayacak (`reviewer`), gözden geçiren, istisna sahibi, yükümlülük sahibi.

Bir kişinin işlem yapabilmesi için hem kayıttaki görev alanında adının bulunması hem de rolünün o kaynağa yazma yetkisi taşıması gerekir. Bu bölümdeki tüm "Roller" tablolarında iki tür ayrı satırda gösterilir.

Savunma hatlarının sistemdeki karşılığı:

| Hat | Yanıtladığı soru | Kayıt | Yazan | Alt süreç |
|---|---|---|---|---|
| 1. hat (icra) | Kontrol bu dönemde yapıldı mı, istisna var mı? | Kontrol Görevleri (`tdr_control_tasks`, KGR-) | Uygulayıcı icra eder, kontrol sahibi onaylar | 5.3 |
| 2. hat (uyum gözetimi) | Hangi yükümlülük hangi kontrolle karşılanıyor, sapma onaylı mı, politika okundu mu, erişim uygun mu? | Yükümlülükler, Politika İstisnaları, Okundu Beyanı Kampanyaları, Erişim Gözden Geçirmeleri, Platform Erişim Gözden Geçirmeleri | Yönetici ve Denetçi; istisna talebi yazma yetkili her rol | 5.5–5.9 |
| 3. hat (bağımsız güvence) | Kontrol etkin mi? | Kontrol Sonuçları, ekranda "Test sonuçları" (`tdr_executions`, değiştirilemez) | Denetçi ve Yönetici; otomatik kontrolde MCP anahtarı veya sistem | 5.4 |

İkinci hat işlerini (yükümlülük envanteri, erişim gözden geçirmesi) **Uyum Sorumlusu** rolü yürütür; Yönetici de yazar. Denetçi bu kayıtları okur ve test eder; yazması `roles.auditor_second_line` politikasına bağlıdır (K-054; bkz. KNT-AN-20). Analizin ilk sürümünde ayrı ikinci hat rolü yoktu.

```mermaid
flowchart LR
  PLT["Bölüm 01 Platform: kullanıcı, rol, politika, bildirim"] --> S1
  S1["5.1 Standart ve madde kütüphanesi"] --> S2["5.2 Kontrol hedefleri ve kontroller"]
  SDV["Bölüm 08 Süreç ve doküman"] --> S2
  RSK["Bölüm 04 Risk kaydı"] --> S2
  S2 --> S3["5.3 Kontrol görevleri: icra ve onay"]
  S3 --> S4["5.4 Kontrol testi: denetçi"]
  S2 --> S4
  VY["Bölüm 09 Veri kalitesi kuralı"] --> S4
  S4 --> DNT["Bölüm 06 Denetim, kanıt, bulgu, DÖF"]
  S3 --> DNT
  S5["5.5 Yükümlülükler"] --> S2
  S6["5.6 Politika istisnası"] --> RSK
  S6 --> S2
  S7["5.7 Okundu beyanı"] --> DNT
  S8["5.8 Uygulama erişim gözden geçirmesi"] --> DNT
  S9["5.9 Platform erişim gözden geçirmesi"] --> DNT
  S9 --> PLT
  S1 --> S10["5.10 İzlenebilirlik ve Uyum Panosu"]
  S2 --> S10
  S3 --> S10
  S4 --> S10
  S5 --> S10
```

## 5.1 Standart ve madde kütüphanesi, çapraz eşleme

**Amaç.** Uyum kapsamındaki standart ve mevzuatı madde düzeyinde tek kütüphanede tutmak. Uygulanabilirlik kararını madde başına kaydetmek. Maddeler arasındaki ilişkiyi tür ve kaynağıyla tutarak bir maddedeki bulgunun başka maddelere etkisini ve entegre denetim gruplamasını hesaplatmak.

**Kapsam.** Dahil: standart kaydı ve kurum kapsamına alma; madde ağacı ve uygulanabilirlik kararı; kütüphane paketlerinin kurulumu ve güncellenmesi; lisanslı metnin içe aktarımı; madde ilişkileri (elle, çapraz eşleme tablosu, metin benzerliği önerisi); ilişki türleri rehberi ve bulgu etkisi hesabı; ortak kontrol oluşturma. Hariç: uygulanabilirlik bildirimi (SoA) raporu, entegre denetim planı ve bulgu kaydı (bkz. Bölüm 06); KVKK/GDPR boşluk analizi (bkz. Bölüm 10); süreç kategorilerinin ISO/IEC 20000-1 yapısı (bkz. Bölüm 08).

**Dayanak.** ISO/IEC 27001 md. 6.1.3 Bilgi güvenliği risk işleme (uygulanabilirlik bildirimi). NIST IR 8477 küme ilişkisi türleri. K-015, K-023, K-033, K-043, K-067.

**Tetikleyiciler.** Her dağıtımda çalışan kütüphane kurulum komutu. Yöneticinin Standart Kütüphanesi ekranında **Kur**, **Güncelle**, **Yeniden kur**, **Lisanslı metni içe aktar** ve **Çapraz eşleme içe aktar** işlemleri. Madde ekranında **+ İlişki** ve **Öneriler**.

**Girdiler / çıktılar.** Girdi: paket dosyaları (`tedarik/data/standards`, biçim `tedarik-standard/1`); kurumun lisanslı kopyasından Excel/CSV veya paket JSON; çapraz eşleme tablosu. Çıktı: Standartlar (`tdr_standards`), Maddeler (`tdr_clauses`) ve Madde İlişkileri (`tdr_clause_links`) kayıtları; ilişki başına bulgu etkisi; kontrol eşlemesinin dayanağı.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Paket kurar ve günceller. Standardı kapsama alır. Madde ve uygulanabilirlik kararını yazar. İlişki ekler ve pasifleştirir, içe aktarır, ortak kontrol oluşturur. | Standart, madde ve madde ilişkisi yazma yalnızca Yöneticidedir. Kurulum ve içe aktarma insan oturumu ister. |
| Tedarikçi Yöneticisi, Birim Kullanıcısı, Denetçi, Görüntüleyici | Kütüphaneyi, madde ağacını, ilişkileri ve ilişki etkisini görür. | Okuma |
| Dış denetçi (Denetçi rolünde dış hesap) | Standart ağacını, maddeyi ve kontrolü görür. | Dış denetçi izin listesindeki yollarla salt okuma |
| Dağıtım betiği | Her dağıtımda paketleri kurar ve günceller. | Komut satırı; denetim izine `INSTALL` yazılır |

Bu süreçte kayıt düzeyinde görev yoktur. İlişkiyi ekleyen kişi `created_by` alanında tutulur.

### Süreç akışı

```mermaid
flowchart TD
  A["Dağıtım betiği: paketleri kurar veya günceller"] --> B["Sistem: yeni standardı başvuru amaçlı kaydeder"]
  B --> C{"Yönetici: kurum kapsamına alınsın mı?"}
  C -- "Hayır" --> D["Sistem: standart panoda ve sağlık kontrolünde sayılmaz"]
  C -- "Evet" --> E["Yönetici: Uyum kapsamına al"]
  F["Yönetici: lisanslı metni içe aktarır (önce deneme)"] --> E
  E --> G["Yönetici: uygulanmayan maddeyi gerekçeyle işaretler"]
  G --> H["Yönetici: ilişki ekler, çapraz eşleme içe aktarır veya öneriyi onaylar"]
  H --> I{"Sistem: ilişki kurala uygun mu?"}
  I -- "Hayır" --> J["Sistem: ret iletisi verir"]
  I -- "Evet" --> K["Sistem: ilişkiyi kaydeder, etkiyi ve gruplamayı hesaplar"]
  K --> L["Yönetici: ortak kontrol oluşturur veya maddeyi kontrole eşler (5.2)"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Dağıtım betiği veya Yönetici | Paketi kurar veya günceller. | Paketi doğrular, kütüphane kilidini alır. İlk kurulumda standardı kapsam dışı açar. Güncellemede metni yeniler, kurumun uygulanabilirlik kararını korur. Pakette olmayan maddeyi silmez. Yalnızca yeni madde çiftine resmî ilişki ekler. |
| 2 | Yönetici | Lisanslı kopyayı içe aktarır. | "Madde kodu" ve "Başlık" sütunlarını arar. Deneme çalıştırması veri yazmaz. İçe aktarılan standart doğrudan kapsamdadır. |
| 3 | Yönetici | **Uyum kapsamına al** veya **Kapsamdan çıkar** der. | Kapsamdaki standart Uyum Panosu, sağlık kontrolü ve izlenebilirlik hesaplarına girer. |
| 4 | Yönetici | Maddeyi "uygulanmaz" yapar. | Gerekçe ister. Madde kapsama oranından ve boşluk listesinden düşer. |
| 5 | Yönetici | İlişki ekler, içe aktarır veya **Öneriler** listesinden seçer. | İlişkiyi tür ve kaynakla kaydeder. Çift ve kendine bağ denetimi yapar. Öneri kendiliğinden kaydedilmez. |
| 6 | Herkes (okuma) | Madde ekranında ilişkileri ve **Türler rehberi**ni görür. | İki yönde bulgu etkisini, gruplamayı ve karşı maddedeki açık bulguyu hesaplar. |
| 7 | Yönetici | **Ortak kontrol** oluşturur. | Seçilen maddelere bağlı yeni kontrol açar (sıklık varsayılanı yıllık) veya var olan kontrole madde ekler. |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| KNT-İK-01 | Standart (kod, sürüm) çifti tekildir. Madde kodu standart içinde tekildir. | Sistem engeller |
| KNT-İK-02 | Üst madde aynı standarda ait başka bir madde olmalıdır. | Sistem engeller |
| KNT-İK-03 | Uygulanmayan madde için gerekçe zorunludur. İçe aktarımda "hayır" satırı gerekçesizse satır reddedilir. | Sistem engeller |
| KNT-İK-04 | Kütüphaneden ilk kurulan standart "başvuru amaçlı"dır (`active=0`): maddeleri görülür ve eşlenir, ama pano, madde kapsaması ve sağlık kontrolünde sayılmaz. İçe aktarılan standart doğrudan kapsamdadır. Güncelleme kapsam kararını ve maddenin uygulanabilirlik kararını değiştirmez. Pakette olmayan madde silinmez. | Sistem otomatik yapar |
| KNT-İK-05 | Paketten gelen künye alanları (`library_key`, `source_sha256`, `installed_at`) elle değiştirilemez. | Sistem engeller |
| KNT-İK-06 | Yalnızca tam metniyle yasal olarak dağıtılabilen standartlar pakettedir: NIST SP 800-53 Rev. 5.2.0 (1034 madde, 3509 resmî ilişki), NIST CSF 2.0 (134 madde), KVKK (43 madde), GDPR (284 madde). ISO ailesi, TS EN 50600, PCI DSS ve CIS Controls kütüphane listesinde "yüklenemez" olarak gerekçesiyle görünür. NIST SP 800-53'ün resmî ilişkilerinin tamamı "İlgili" türündedir; kütüphane kartı bunu ve paketlerde standartlar arası resmî çapraz eşleme bulunmadığını yazar (K-067). | Sistem otomatik yapar (paket içeriği sabittir) |
| KNT-İK-07 | Lisanslı metin içe aktarımı en çok 20000 madde alır. Zorunlu sütun yoksa "Zorunlu sütun bulunamadı" iletisi verilir. | Sistem engeller |
| KNT-İK-08 | Aynı iki madde arasında, hangi yönde olursa olsun, ikinci ilişki açılmaz. Madde kendisiyle ilişkilendirilemez. | Sistem engeller |
| KNT-İK-09 | Var olan ilişkinin maddeleri değiştirilemez. Yanlış ilişki pasifleştirilir, yenisi eklenir. | Sistem engeller |
| KNT-İK-10 | Resmî kaynaktan gelen ilişkinin türü ve kaynağı değiştirilemez. Resmî ilişki **Pasifleştir** düğmesiyle pasifleştirilir veya yeniden etkinleştirilir; en az 10 karakterlik yeni gerekçe zorunludur ve tarih, kişi ve gerekçe ilişkinin açıklamasına eklenir (resmî metin korunur; K-060). | Sistem engeller |
| KNT-İK-11 | Çapraz eşleme içe aktarımında resmî ilişkiyle aynı satır atlanır. Diğer satırlar güncellenir veya "Çapraz eşleme tablosu" kaynağıyla eklenir. | Sistem otomatik yapar |
| KNT-İK-12 | İlişki türünün bulgu etkisi sabittir (aşağıdaki tablo). Kesin etki zinciri en çok 3 adım izlenir. Zincirde doğrudan veya kesin olmayan bir halka varsa sonuç "olası"ya düşer. | Sistem otomatik yapar |
| KNT-İK-13 | Metin benzerliği önerisi (eşik 0,12) kaydedilmez. Yönetici seçerse "Onaylanmış öneri" kaynağıyla kaydedilir. | Prosedürel (onay kullanıcıda) |

İlişki türlerinin etkisi (A maddesinden B maddesine kayıt):

| İlişki (ekrandaki ad) | A'daki bulgunun B'ye etkisi | B'deki bulgunun A'ya etkisi | Entegre denetimde aynı grup |
|---|---|---|---|
| Eşdeğer | Kesin | Kesin | Evet |
| Alt küme (A ⊂ B) | Kesin | Olası | Evet |
| Üst küme (A ⊃ B) | Olası | Kesin | Evet |
| Kesişir | Olası | Olası | Evet |
| İlgili | Etkilenmez (yalnızca bilgi) | Etkilenmez (yalnızca bilgi) | Hayır |

### Kabuller

- `KNT-KB-01` Telifli standartların metni pakete konmaz ve kısmi yüklenmez. Kurum kendi lisanslı kopyasını içe aktarır (K-023).
- `KNT-KB-02` Kütüphane kurulumu her dağıtımda tekrarlanır ve kurumun uygulanabilirlik kararları korunur. Güncelleme veri silmez (K-023).
- `KNT-KB-03` Madde ilişkisi yönsüz tek kayıttır. Etkinin yönü ilişki türünden ve tersinden (alt küme ↔ üst küme) hesaplanır (K-023, K-043).
- `KNT-KB-04` İlişki türleri rehberi, etki ve gruplama değerleri tek kaynaktan türetilir; metin hesaptan ayrışamaz (K-043).

### Varsayımlar

- `KNT-V-01` Yönetici, lisanslı kopyanın kurum içinde içe aktarılma hakkına sahip olduğunu doğrular. Geçersizse: lisans ihlali sistemce fark edilmez; lisans alanı yalnızca bilgi taşır.
- `KNT-V-02` Resmî paket ilişkileri doğrudur ve kurum bunları düzeltmez. Geçersizse: yanlış resmî ilişkinin türü değiştirilemez; yalnızca API ile pasifleştirilebilir, arayüzde bu düğme yoktur.

### İstisnalar ve hata durumları

Ret iletileri: "Üst madde aynı standarda ait başka bir madde olmalı." "Uygulanabilir olmayan madde için gerekçe yazın (uygulanabilirlik bildirimi)." "Bu iki madde arasında zaten bir ilişki var; onu düzenleyin." "Bir madde kendisiyle ilişkilendirilemez." "İlişkinin maddeleri değiştirilemez; yanlış ilişkiyi pasifleştirip yenisini ekleyin." "Resmî kaynaktan gelen ilişkinin türü değiştirilemez (pasifleştirilebilir)."

- Çapraz eşleme içe aktarımında satır hataları: "Standart bulunamadı", "… içinde '…' maddesi yok", "İlişki türü tanımsız".
- Lisanslı metin içe aktarımında hatalar "N. satır: …" biçiminde listelenir; deneme çalıştırması veri yazmaz.

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Standartlar (`tdr_standards`) | Standart veya mevzuat künyesi | `code`, `version`, `issuer`, `active`, `library_key`, `license`, `language`, `source_url`, `source_sha256` | Değişebilir; kod öneki yok (kod kullanıcı verisidir) |
| Maddeler (`tdr_clauses`) | Madde ağacı ve uygulanabilirlik | `standard_id`, `code`, `title`, `parent_id`, `clause_type` (aile, kontrol, geliştirme, işlev, kategori, alt kategori, madde, ek, gereksinim, kanun maddesi), `applicable`, `justification`, `guidance`, `assessment` | Değişebilir; silme yok |
| Madde İlişkileri (`tdr_clause_links`) | İki madde arasındaki küme ilişkisi | `from_clause_id`, `to_clause_id`, `relation`, `source` (Resmî kaynak, Çapraz eşleme tablosu, Elle, Onaylanmış öneri), `rationale`, `active`, `created_by` | Maddeleri değişmez; resmî ilişkinin türü değişmez |

### Kontroller, izlenebilirlik ve raporlama

Kurulum (`INSTALL`), içe aktarma (`IMPORT`) ve kayıt değişiklikleri (`CREATE`, `UPDATE`) denetim izine yazılır. Paketin kaynak adresi ve SHA-256 değeri standartta saklanır. Madde ekranı her ilişki için şunları gösterir: iki yönlü etkiyi; entegre denetimde aynı grupta olup olmadığını; dondurulmuş denetim planlarında iki maddenin birlikte bulunduğu denetim sayısını; karşı maddedeki açık bulgu sayısını. Sağlık kontrolü "Kontrolle karşılanmayan uygulanabilir maddeler" (`clauses_uncovered`, orta) maddesinde kapsamdaki standartların uygulanabilir son düzey maddelerini sayar. Eşleme çalışma alanı iki standardın maddelerini ve var olan ilişkileri yan yana gösterir.

### Diğer süreçlerle bağ ve entegrasyon

Madde → kontrol eşlemesi 5.2'de yapılır. Doküman → madde bağı doküman ekranından yazılır (bkz. Bölüm 08). Bulgu etkisi ve entegre denetimde aynı kanıtın tek talep edilmesi madde ilişkisini kullanır (bkz. Bölüm 06). KVKK ve GDPR paketleri boşluk analizinin dayanağıdır (bkz. Bölüm 10).

### Açık noktalar ve öneriler

- `KNT-AN-01` **[Risk]** İlişki eklenirken istemci `source` alanına "Resmî kaynak" değerini gönderebilir. Bu durumda elle eklenmiş ilişkinin türü sonradan değiştirilemez ve resmî ilişki gibi görünür. Öneri: `official` kaynağını yalnızca kütüphane kurulumuna bırakın; API ve formdan gelen değeri reddedin. **Giderildi (2026-12-07):** İlişkinin kaynağı sunucuda belirlenir (K-054). API ve form yalnızca "Elle" (`manual`) veya "Onaylanmış öneri" (`suggested`) kaynağı kabul eder; "Resmî kaynak" ve "Çapraz eşleme tablosu" gönderilirse kayıt reddedilir (400). Bu iki kaynak yalnızca kütüphane kurulumu ve eşleme içe aktarımıyla yazılır. Kaydedilmiş ilişkinin kaynağı değiştirilemez; elle eklenen ilişki sonradan resmî görünemez. Test: `tests/test_bolum05_kontrol.py` (IliskiKaynagi).
- `KNT-AN-02` **[Çelişki]** Resmî ilişki kodda pasifleştirilebilir, arayüz bu düğmeyi gizler. KNT-V-02 geçersiz olduğunda kurum yanlış resmî ilişkiyi arayüzden kapatamaz. Öneri: pasifleştirmeyi gerekçe zorunlu olarak arayüze açın veya koddan da kaldırın; karar K-023'e eklensin. **Giderildi (2026-12-08):** Resmî ilişkide **Pasifleştir** düğmesi gösterilir; pasifleştirme ve yeniden etkinleştirme en az 10 karakterlik yeni gerekçe ister, gerekçe tarih ve kişiyle ilişkinin açıklamasına eklenir; türü yine değişmez (KNT-İK-10, K-060 md. 16). Test: `tests/test_bolum01_05_celiski.py` (ResmiIliski).
- `KNT-AN-03` **[Karar bekliyor]** NIST SP 800-53 paketindeki 3509 resmî ilişkinin tamamı "İlgili" türündedir. Bu tür bulgu etkisi ve entegre denetim gruplaması üretmez; standartlar arası etki yalnızca kurumun elle veya tabloyla eklediği ilişkilerden gelir. Öneri: kullanıcıya bu durum kütüphane ekranında açıkça söylensin. NIST CSF ↔ SP 800-53 gibi resmî çapraz eşlemeler kesin/olası türlerle paketlensin. **Giderildi (2026-12-09):** Kütüphane ekranı NIST SP 800-53 paketindeki resmî ilişkilerin tamamının "İlgili" olduğunu, bu türün bulgu etkisi ve entegre denetim gruplaması üretmediğini ve paketlerde standartlar arası resmî çapraz eşleme bulunmadığını açıkça yazar. Resmî eşlemeyi pakete koymak kurumun kararıdır; karar verilirse eşleme `scripts/build_standards.py` ile pakete eklenir, o zamana kadar yayımlanmış eşleme **Çapraz eşleme içe aktar** ile türüyle yüklenir (K-067 md. 1).
- `KNT-AN-04` **[Eksik]** K-023 metni kütüphanede yalnızca NIST paketlerini sayar. KVKK ve GDPR paketleri K-033 ile eklenmiştir. Öneri: K-023'e K-033 atfı eklensin; kılavuzdaki kütüphane listesi de güncellensin. **Giderildi (2026-12-09):** K-023'ün sonucuna KVKK ve GDPR paketlerinin K-033 ile eklendiği yazıldı. Kılavuz 22'deki kütüphane bölümü dört paketi (NIST SP 800-53, NIST CSF 2.0, KVKK, GDPR) ve lisans nedeniyle gelmeyenleri sayar (K-067 md. 1).

## 5.2 Kontrol hedefleri ve kontrol kütüphanesi

**Amaç.** Kurumun kontrollerini tek kütüphanede tanımlamak. Her kontrolün sahibini, tasarımını, sıklığını, test yöntemini ve görev üretim kuralını kaydetmek. Kontrolü madde, süreç, kontrol hedefi, risk ve dokümanla eşleyerek uyum ve risk hesaplarına dayanak yapmak.

**Kapsam.** Dahil: Kontrol Hedefleri (`tdr_objectives`); Kontroller (`tdr_controls`) ve eşlemeleri; iç otomatik kural seçimi; görev üretimi tanımı (ayrıntısı 5.3); hedef–risk bağı; ortak kontrol. Hariç: risk kaydı ve risk değerlendirmesi (bkz. Bölüm 04); süreç ve doküman kaydı (bkz. Bölüm 08); denetim kapsamına kontrol alma (bkz. Bölüm 06).

**Dayanak.** ISO 31000 md. 6.5 Risk işleme. ISO/IEC 27001 md. 6.1.3 Bilgi güvenliği risk işleme. K-015, K-038, K-043, K-067.

**Tetikleyiciler.** Yöneticinin yeni kontrol veya hedef tanımlaması. Risk işleme kararı (bkz. Bölüm 04). Sağlık kontrolünün hedefsiz kontrol, kontrolsüz hedef veya kontrolsüz yüksek risk uyarısı. Madde ekranından ortak kontrol oluşturma.

**Girdiler / çıktılar.** Girdi: standart maddeleri, süreçler, riskler, dokümanlar. Çıktı: kontrol ve hedef kayıtları; eşleme tabloları; görev üretimi ve test takvimi için sıklık; izlenebilirlik zincirinin orta halkası.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Kontrol ve hedef tanımlar, eşlemeleri kaydeder, kontrolü pasifleştirir. Görev üretimini açar (5.3). | Kontroller, Kontrol Hedefleri ve eşleme yazma yalnızca Yöneticidedir |
| Tedarikçi Yöneticisi, Birim Kullanıcısı, Denetçi, Görüntüleyici | Kontrol kartını, eşlemeleri, görevleri ve test sonuçlarını görür. | Okuma; doküman–madde bağını doküman yazma yetkisiyle kurabilir |
| MCP anahtarı | Kontrol tanımını okur. | Makine okuma (`machine="r"`) |
| Kontrol sahibi (kayıt düzeyi, `owner`) | Kontrolün tasarımından ve sonucundan sorumludur. Görevin onaylayıcısıdır (5.3). Bulgu sahibi olarak atanır (5.4). | Sistem rolü değildir; listeden seçilen, `control_task.person_roles` rollerinden etkin bir iç kullanıcı (KNT-İK-17a) |
| Uygulayıcı (kayıt düzeyi, `performer`) | Görevin kime açılacağını belirler. Boşsa görev sahibe açılır. | Sistem rolü değildir; sahiple aynı kural (KNT-İK-17a) |
| Hedef sahibi (kayıt düzeyi) | Kontrol hedefinden sorumlu kişi | Sistem rolü değildir; yetki vermez |

### Süreç akışı

```mermaid
flowchart TD
  A["Yönetici: kontrol hedefi tanımlar (KHD)"] --> B["Yönetici: hedefi risklere bağlar"]
  C["Yönetici: kontrol tanımlar (KTL)"] --> D{"Uygulama şekli otomatik mi?"}
  D -- "Evet" --> E["Yönetici: iç otomatik kuralı seçer, görev üretimi kapalı kalır"]
  D -- "Hayır" --> F["Yönetici: sahip, uygulayıcı, sıklık, görev üretimi ve ek süreyi girer"]
  E --> G{"Sistem: tanım kurala uygun mu?"}
  F --> G
  G -- "Hayır" --> H["Sistem: ret iletisi verir"]
  G -- "Evet" --> I["Sistem: KTL kodunu verir, kaydeder"]
  I --> J["Yönetici: Eşlemeler ile madde, süreç, hedef, risk ve doküman bağlar"]
  J --> K["Sistem: eşleme kümesini değiştirir, denetim izine yazar"]
  K --> L["Sistem: sağlık kontrolü ve izlenebilirlikte boşlukları günceller"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Yönetici | Kontrol hedefi açar (ad, açıklama, süreç, sahip). | KHD kodunu verir. |
| 2 | Yönetici | Hedef kartından hedefi risklere bağlar. | Bağ kümesini değiştirir, denetim izine yazar. |
| 3 | Yönetici | Kontrolü tanımlar: **Uygulama şekli**, **Kontrol yaklaşımı**, **Sıklık (icra ve test)**, **Kritiklik**, **Test yöntemi**, **Kontrol / test adımları**, **Beklenen sonuç**, sahip, birim. | İç otomatik kuralı ve görev üretim kurallarını denetler, KTL kodunu verir. |
| 4 | Yönetici | Elle yapılan dönemsel kontrolde **Görev üretimi**, **Uygulayıcı (görev kime açılır)**, **Görev başlangıç tarihi**, **Ek süre (dönem sonundan sonra, gün)** ve **Başlatma koşulu / olay tanımı** alanlarını doldurur. | Görev üretim kurallarını uygular (5.3). |
| 5 | Yönetici | Kontrol kartında **Eşlemeler** ile madde, süreç, hedef, risk ve dokümanları seçer. | Her bağ türünde kümeyi tümüyle değiştirir. Denetim izine `LINK` yazar. |
| 6 | Herkes (okuma) | Kontrol kartını açar. | Bağları, son 25 test sonucunu, test durumunu, bulguları, DÖF'leri, kanıtları ve görevleri gösterir. Gerekirse görev üretir (5.3). |
| 7 | Sistem | Sahip veya uygulayıcı değişince açık görevleri yeni kişilere geçirir. | KNT-İK-40c (5.3). |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| KNT-İK-14 | Kontrol ve hedef kodu sunucuda verilir (KTL-, KHD-). | Sistem otomatik yapar |
| KNT-İK-15 | İç otomatik kural yalnızca tanımlı kurallardan seçilir ve yalnızca otomatik kontrolde seçilebilir. Tanımlı kurallar: tedarikçi sahibi, tedarikçi değerlendirmesi, tedarikçi risk gözden geçirmesi, sözleşme, SLA, anket. | Sistem engeller |
| KNT-İK-16 | Otomatik kontrol görev üretmez. | Sistem engeller |
| KNT-İK-17 | Görev üretimi açık kontrolde kontrol sahibi veya uygulayıcı zorunludur. | Sistem engeller |
| KNT-İK-17a | Kontrol sahibi, uygulayıcı ve görevi devralan kişi `control_task.person_roles` rollerinden (varsayılan Yönetici, Denetçi, Tedarikçi Yöneticisi, Birim Kullanıcısı) etkin, erişim süresi dolmamış bir iç kullanıcı olmalıdır. Kural kişi alanı değiştiğinde uygulanır; sistem işlemleri ve geliştirme kimlik modu denetlenmez (K-050, K-067). | Sistem engeller (politika parametresi; boş liste denetimi kapatır) |
| KNT-İK-18 | "Sıklığa göre dönemsel" görev üretimi günlük, haftalık, aylık, üç aylık, altı aylık veya yıllık sıklık ister. İhtiyaca göre ve sürekli sıklıkta "Olaya bağlı" seçilir. | Sistem engeller |
| KNT-İK-19 | Ek süre 0–90 gündür. | Sistem engeller |
| KNT-İK-20 | Sıklık hem görev dönemini hem denetçinin test aralığını belirler. Test aralıkları: sürekli ve günlük 1, haftalık 7, aylık 31, üç aylık 92, altı aylık 183, yıllık 366 gün. İhtiyaca göre kontrolün aralığı yoktur. | Sistem otomatik yapar |
| KNT-İK-21 | Eşleme kaydı tüm kümeyi değiştirir. Eşleme yazma Yöneticidedir. | Sistem engeller |
| KNT-İK-22 | Kontrol silinmez, pasifleştirilir. Pasif kontrol görev üretmez, test kaydı almaz, uyum hesabına girmez. | Sistem engeller |
| KNT-İK-23 | Ortak kontrol seçilen maddelerle yeni kontrol açar (sıklık varsayılanı yıllık) veya var olan kontrole madde ekler. | Sistem otomatik yapar |

### Kabuller

- `KNT-KB-05` Çerçeve ve kontrol kütüphanesini yalnızca Yönetici yazar (K-015 rol eşlemesi).
- `KNT-KB-06` Kontrolün tek sıklık alanı vardır ve icra dönemini ve test aralığını birlikte belirler; ekrandaki adı "Sıklık (icra ve test)" bunu söyler (K-038).
- `KNT-KB-07` Kontrol tanımı test anında test sonucuna dondurulur. Kontrol sonradan değişse de geçmiş test kendi tanımını taşır (K-015).

### Varsayımlar

- `KNT-V-03` Kontrol sahibi ve uygulayıcı alanına platformdaki kullanıcı adı veya tek bir kullanıcıyla eşleşen görünen ad yazılır. Geçersizse: görev atanamaz veya bildirim gitmez; sahibin onay ve devretme yetkisi çalışmaz; aynı görünen adı taşıyan iki kullanıcıda eşleme başarısız olur. K-067 ile alan listeden seçilir ve doğrulanır (KNT-İK-17a).
- `KNT-V-04` Kontrolün sahibi işten ayrıldığında Yönetici kontrolü günceller. Geçersizse: açık görevlerin onaylayıcısı eski kişide kalır, onay bekleyen icra yalnızca Yöneticiyle sonuçlanır. K-067 ile sahip değişince açık görevler ve onaylayıcı kendiliğinden güncellenir (KNT-İK-40c).

### İstisnalar ve hata durumları

Ret iletileri: "Tanımsız otomatik kural: …" "İç otomatik kural yalnızca otomatik kontrolde seçilir." "Otomatik kontrol görev üretmez; sonucu sistem veya MCP kaydeder." "Görev üretimi için kontrol sahibi veya uygulayıcı gerekli." "Dönemsel görev için sıklık günlük, … yıllık olmalı; ihtiyaca göre yapılan kontrolde 'olaya bağlı' seçin." "Ek süre 0–90 gün olmalı." "Kontrol sahibi: «…» kontrol görevi yazabilen etkin bir kullanıcı değil (izin verilen roller: …; dış denetçi olamaz). Listeden başka bir kullanıcı seçin."

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Kontrol Hedefleri (`tdr_objectives`) | Kontrolün hizmet ettiği hedef | `code`, `name`, `process_id`, `owner` | Değişebilir / KHD |
| Kontroller (`tdr_controls`) | Kontrol tanımı | `execution_mode`, `nature`, `frequency`, `criticality`, `method_type`, `method`, `expected_result`, `owner`, `performer`, `org_unit_id`, `automation`, `task_trigger`, `task_start`, `task_due_days`, `task_condition`, `active` | Değişebilir / KTL |
| Eşleme tabloları (kontrol–madde, kontrol–süreç, kontrol–hedef, kontrol–risk, kontrol–doküman, hedef–risk, doküman–madde) | Çoka çok bağ | iki yabancı anahtar | Genel API'ye kapalı; özel uç noktayla küme olarak yazılır |

### Kontroller, izlenebilirlik ve raporlama

Kontrol ve hedef değişiklikleri `CREATE` ve `UPDATE`, eşlemeler `LINK` olarak denetim izine yazılır. Sağlık kontrolü şu maddeleri gösterir: "Kontrol hedefine bağlı olmayan kontroller" (`controls_no_objective`, orta); "Hiçbir standart maddesine eşlenmemiş kontroller" (`controls_no_clause`, düşük); "Kontrolü olmayan kontrol hedefleri" (`objectives_no_control`, yüksek); "Kontrolü veya işleme faaliyeti olmayan yüksek/kritik riskler" (`high_risks_no_control`, kritik). Kontrol hedefi kartı hedefe bağlı kontrollerin kaçının test edildiğini ve kaçının başarılı olduğunu gösterir. İşlerim ekranı kullanıcının sahibi olduğu kontrolleri listeler. GRC Takvimi test vadesini (`control_test`) gösterir.

### Diğer süreçlerle bağ ve entegrasyon

Kontrol–risk bağı risk kaydındaki kontrol etkinliğini besler (bkz. Bölüm 04). Kontrol–süreç ve kontrol–doküman bağları süreç ve doküman ekranlarında görünür (bkz. Bölüm 08). Okundu beyanı sonucu dokümana eşli kontrollere kanıt olur (5.7). Denetim planına alınan kontroller denetimde dondurulur (bkz. Bölüm 06). MCP anahtarı kontrol tanımını okur ve otomatik kontrole sonuç yazar (5.4).

### Açık noktalar ve öneriler

- `KNT-AN-05` **[Risk]** Tek sıklık alanı denetçinin test aralığını da belirler. Günlük icra edilen bir kontrol her gün test bekler ve son testten bir gün sonra "Testi geciken" sayılır. Oysa üçüncü hat testi genellikle yıllık veya denetim döngüsüne bağlıdır. Öneri: kontrol tanımına ayrı "test sıklığı" alanı ekleyin; boşsa icra sıklığı kullanılsın. Karar K-038'e eklensin. **Giderildi (2026-12-07):** Kontrol tanımına ayrı **Test sıklığı** alanı eklendi (`controls.test_frequency`; K-054, K-038'e not). Boşsa icra sıklığı kullanılır. Test durumu ve Uyum Panosu'ndaki "Testi geciken" sayısı test sıklığından hesaplanır. Kontrol ekranı iki sıklık farklıysa "Test: …" etiketini gösterir. Demo verisinde günlük, haftalık ve sürekli icra edilen 12 kontrol çeyreklik veya altı aylık test edilir. Test: `tests/test_bolum05_kontrol.py` (TestSikligi).
- `KNT-AN-06` **[Eksik]** Kontrol sahibi ve uygulayıcı serbest metindir. Kullanıcı seçicisi ve var olma/rol denetimi yoktur. Öneri: alanları kullanıcı seçicisine bağlayın. Etkin ve yazma yetkili kullanıcı olmayan değeri reddedin. **Giderildi (2026-12-09):** Kontrol sahibi ve uygulayıcı listeden seçilir; kişi `control_task.person_roles` rollerinden etkin bir iç kullanıcı olmalıdır, Görüntüleyici, dış denetçi ve devre dışı hesap reddedilir. Kural kişi alanı değiştiğinde uygulanır (K-067 md. 2).
- `KNT-AN-07` **[Eksik]** Kontrolün sahibi, uygulayıcısı veya görev üretimi değiştiğinde açık görevlerin atananı ve onaylayıcısı güncellenmez; görevde eski değer kalır. Öneri: kontrol güncellenince açık görevleri listeleyip devretme önerin veya otomatik yeniden atayın; değişikliği görev geçmişine yazın. **Giderildi (2026-12-09):** Kontrolün sahibi veya uygulayıcısı değişince önceki kişideki açık görevler yeni kişiye geçer, açık ve onay bekleyen görevlerin onaylayıcısı yeni sahip olur; elle devredilmiş görev devralanda kalır. Değişiklik görev geçmişine yazılır ve yeni kişiye bildirim gider (`control_task.reassign_on_change`) (K-067 md. 3).
- `KNT-AN-08` **[Eksik]** Kontrol tasarım etkinliği (tasarım yeterli mi) ile işleyiş etkinliği ayrı kaydedilmez. Test sonucu tek alanda tutulur. Öneri: test kaydına "tasarım değerlendirmesi" ve "işleyiş testi" ayrımı eklensin. **Giderildi (2026-12-09):** Test sonucuna ayrı **Tasarım değerlendirmesi** (yeterli, yetersiz, değerlendirilmedi) eklendi; var olan sonuç alanı işleyiş testidir. Tasarım yetersizse açıklama zorunludur ve işleyiş başarılı olsa da bulgu açılır (K-067 md. 6).

## 5.3 Kontrol görevleri: icra ve kontrol sahibinin onayı

**Amaç.** Elle yapılan kontrolün her dönemde veya olay olduğunda kime, hangi son tarihle düşeceğini belirlemek. Uygulayıcının icrasını sonuç, sayı, not ve kanıtla kaydetmek. İcrayı kontrol sahibinin onayından geçirmek. Böylece "kontrol yapıldı mı" sorusu birinci hat kaydıyla yanıtlanır (K-038).

**Kapsam.** Dahil: dönemsel ve olaya bağlı görev üretimi, atama, icra, onay ve iade, devretme, iptal, icradan bulgu açılması, gecikme ve onay bekleme takibi, zamanında icra göstergesi. Hariç: otomatik kontrollerin sonucu (5.4), denetçinin testi (5.4), bulgu ve DÖF yaşam döngüsü (bkz. Bölüm 06).

**Dayanak.** ISO/IEC 27001 md. 8.1 Operasyonel planlama ve kontrol; md. 9.1 İzleme, ölçme, analiz ve değerlendirme. K-038, K-067.

**Tetikleyiciler.** Takvim: dönemsel görev Kontrol Görevleri ekranı, İşlerim veya kontrol kartı açıldığında ve günlük hatırlatma işinde üretilir. Olay: kontrol sahibi, uygulayıcı veya Yönetici **Olaya bağlı görev başlat** ile olayı yazar. Yönetici işlemleri: **Görevleri şimdi üret** (elle üretim) ve **Seçilenler için görev üretimini aç** (kontrollerde dönemsel üretimi topluca açma).

**Girdiler / çıktılar.** Girdi: kontrol tanımı (sahip, uygulayıcı, sıklık, görev üretimi, başlangıç, ek süre, olay tanımı) ve kontrolün güncel kanıtları. Çıktı: Kontrol Görevleri kaydı (`tdr_control_tasks`, KGR-) ve görev–kanıt bağı; gerektiğinde `control_task` kaynaklı bulgu; zamanında icra göstergesi; denetçinin örneklem popülasyonu (5.4).

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Görev üretimini açar ve elle üretir. Her görevi onaylayabilir (kendi icrası hariç), devreder, iptal eder, olaya bağlı görev başlatır. Tamamlanmış görevi gerekçeyle yeniden açar (K-067). | Görev yazma rolü. Elle üretim ve toplu açma yalnızca Yöneticide. |
| Tedarikçi Yöneticisi, Birim Kullanıcısı, Denetçi | Kayıtta atanan veya kontrol sahibi olduklarında icra eder ya da onaylar. Diğer görevleri izler. | Görev yazma rolü (Yönetici, Denetçi, Tedarikçi Yöneticisi, Birim Kullanıcısı). Yetki birim kapsamıyla değil, kişiyle sınırlıdır. |
| Görüntüleyici | Görevleri izler. Kontrol sahibi, uygulayıcı veya devralan olamaz (KNT-İK-17a). | Okuma |
| Dış denetçi, MCP anahtarı, toplayıcı anahtarı | İşlem yapamaz. Dış denetçi görev ekranına erişemez. | Uç noktalar insan oturumu ister; dış denetçi reddedilir |
| Uygulayıcı / atanan (kayıt düzeyi, `assignee`) | Görevi icra eder, sonucu ve kanıtı kaydeder. | Sistem rolü değildir |
| Kontrol sahibi / onaylayacak (kayıt düzeyi, `reviewer`) | Uygulayıcının icrasını onaylar veya gerekçeyle iade eder. Kendisi de icra edebilir. Görevi devreder ve iptal eder. | Sistem rolü değildir |

### Süreç akışı

```mermaid
flowchart TD
  A["Sistem: dönem başladığında görev açar"] --> C["Sistem: atanana bildirim gönderir"]
  B["Sahip, uygulayıcı veya Yönetici: olaya bağlı görev başlatır"] --> C
  C --> D["Uygulayıcı: icra eder, sonucu, sayıları, notu ve kanıtı kaydeder"]
  D --> E{"Sistem: icra eden kontrol sahibi mi ya da onaylayıcı yok mu?"}
  E -- "Evet" --> F["Sistem: görevi Tamamlandı yapar"]
  E -- "Hayır" --> G["Sistem: görevi Onay bekliyor yapar, sahibe bildirir"]
  G --> H{"Kontrol sahibi: onaylar mı?"}
  H -- "Onayla" --> F
  H -- "İade et" --> I["Sistem: görevi İade edildi yapar, uygulayıcıya bildirir"]
  I --> D
  F -- "Yönetici yeniden açar (gerekçeli)" --> I
  F --> J{"Sistem: sonuç Kontrol yapılamadı mı ya da bulgu istendi mi?"}
  J -- "Evet" --> K["Sistem: control_task kaynaklı bulgu açar"]
  J -- "Hayır" --> L["Sistem: görev denetçinin örneklemine girebilir"]
  K --> L
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Sistem | Dönemsel görev açar. | Şu kontrolleri seçer: aktif, elle yapılan, "Sıklığa göre dönemsel", sıklığı dönemsel, sahibi veya uygulayıcısı olan ve başlangıç tarihi gelmiş. Görev yalnızca içinde bulunulan dönem için açılır. Son tarih dönem sonu + ek süredir. (kontrol, dönem) çifti tekildir. Kilit altında çalışır, `GENERATE` yazar. |
| 2 | Sistem | Atananı ve onaylayıcıyı belirler. | Atanan = uygulayıcı, boşsa sahip. Onaylayıcı = sahip, atanandan farklıysa; aynıysa onaylayıcı yoktur. Atanana "Yapılacak / Beklenen sonuç" içeren bildirim gider. |
| 3 | Sahip, uygulayıcı veya Yönetici | **Olaya bağlı görev başlat** ile olayı yazar. İsterse son tarih ve atanan seçer. | Olay metni zorunludur. Son tarih varsayılanı bugün + `control_task.event_due_days`; geçmiş tarih olamaz. Pasif veya otomatik kontrolde ve görev üretimi kapalı kontrolde reddeder (KNT-İK-40a). Seçilen atanan KNT-İK-17a'ya uymalıdır. Denetim izine `CREATE` yazılır. |
| 4 | Atanan veya kontrol sahibi | **İcra et ve sonucu kaydet** der. Sonuç, icra tarihi, incelenen ve istisna sayısı, not, kanıt seçimi veya yeni dosya, **Bulgu açılsın** ve **Bulgu önemi** girer. | Tutarlılığı denetler (KNT-İK-27–31). Yeni dosyayı kontrolün biriminde kanıt olarak açar, göreve ve kontrole bağlar. Denetim izine `PERFORM` yazar. |
| 5 | Sistem | Durumu belirler. | Sahip icra ettiyse veya onaylayıcı yoksa görev "Tamamlandı" olur; onaylayan alanına icra eden yazılır. Aksi halde "Onay bekliyor" olur ve onaylayıcıya bildirim gider. |
| 6 | Kontrol sahibi veya Yönetici | **Onayla** veya **İade et** (gerekçeli) der. | İcra edenin onaylamasını engeller. İadede gerekçe ister. Denetim izine yazar, icra edene bildirir. |
| 7 | Uygulayıcı | İade edilen görevi **Yeniden icra et** ile günceller. | Adım 4–5 tekrarlanır. |
| 8 | Kontrol sahibi veya Yönetici | **Devret** veya **İptal et** (gerekçeli) der. | Devir yalnızca icra bekleyen görevde ve KNT-İK-17a'ya uyan kişiye yapılır, onaylayıcı yeniden hesaplanır (`ASSIGN`). İptal sonuçlanmamış görevde yapılır (`CANCEL`). |
| 9 | Sistem | Tamamlanan görevden bulgu açar. | Koşul: "Kontrol yapılamadı" veya **Bulgu açılsın**. Bulgu önemi seçilen önem, yoksa kontrol kritikliği, yoksa orta. Hedef tarih: kritik 15, yüksek 30, orta 60, düşük 90 gün. Bulgu sahibi kontrol sahibidir, yoksa atanan (bkz. Bölüm 06). |
| 10 | Sistem | Günlük hatırlatma işi çalışır. | Görev üretir. Geciken görev için atanana günde bir hatırlatma gönderir. `control_task.review_days` aşan onay için onaylayıcıya hatırlatma gönderir. |
| 11 | Yönetici | Tamamlanmış görevde **Yeniden aç** der; gerekçe (en az 10 karakter) ve isteğe bağlı yeni son tarih yazar. | İlk icrayı değiştirilemez yeniden açma geçmişine yazar, görevi "İade edildi" yapar, atanana bildirir; denetim izine `REOPEN` yazar. Görevden açılmış bulgu kalır; yeniden tamamlanınca ikinci bulgu açılmaz (KNT-İK-40b). |
| 12 | Sistem | Kontrolün sahibi veya uygulayıcısı değişince açık görevleri yeniden atar. | Önceki varsayılan kişideki açık görevler yeni uygulayıcıya, yoksa yeni sahibe geçer; elle devredilmiş görev kalır. Açık ve onay bekleyen görevlerin onaylayıcısı yeni sahip olur. Görev geçmişine `ASSIGN` yazılır, yeni kişiye bildirim gider (KNT-İK-40c). |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
  [*] --> open: Üretim veya olay
  open --> submitted: Uygulayıcı icra eder
  open --> completed: Sahip icra eder veya onaylayıcı yok
  returned --> submitted: Yeniden icra
  returned --> completed: Sahip yeniden icra eder
  submitted --> completed: Sahip veya Yönetici onaylar
  submitted --> returned: Sahip veya Yönetici iade eder
  completed --> returned: Yönetici yeniden açar (gerekçeli)
  open --> cancelled: Sahip veya Yönetici iptal eder
  returned --> cancelled: İptal
  submitted --> cancelled: İptal
  completed --> [*]
  cancelled --> [*]
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| İcra bekliyor (`open`) | Görev açık, icra yapılmadı | Sistem; olayda sahip, uygulayıcı veya Yönetici | Son tarih geçince "geciken" sayılır |
| Onay bekliyor (`submitted`) | Uygulayıcı icra etti, sahip onayı bekleniyor | Atanan | Gecikme sayılmaz. `control_task.review_days` aşılınca hatırlatılır. |
| İade edildi (`returned`) | Sahip icrayı gerekçeyle geri gönderdi ya da Yönetici tamamlanmış görevi yeniden açtı | Kontrol sahibi veya Yönetici | Son tarih geçmişse hemen "geciken" sayılır |
| Tamamlandı (`completed`) | İcra kabul edildi | Sahip (kendi icrasında) veya onaylayan | Kapanış durumu. Yalnızca Yönetici gerekçeyle yeniden açar; ilk icra geçmişte kalır (KNT-İK-40b) |
| İptal (`cancelled`) | Görev gerekçeyle kapatıldı | Kontrol sahibi veya Yönetici | Aynı dönem için yeni görev açılmaz |

Sonuç seçenekleri: "Kontrol yapıldı, istisna yok", "İstisna bulundu", "Kontrol yapılamadı", "Dönemde işlem yok".

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| KNT-İK-24 | Dönemler takvime göredir: gün, ISO hafta, ay, çeyrek, yarıyıl, yıl. Geçmiş dönem için görev açılmaz. Başlangıç tarihi gelmemiş kontrol görev üretmez. | Sistem otomatik yapar |
| KNT-İK-25 | Aynı kontrol ve dönem için ikinci görev açılmaz. Olaya bağlı görevde dönem yoktur ve tekillik uygulanmaz. | Sistem engeller |
| KNT-İK-26 | Olaya bağlı görev için son tarih varsayılanı. | Politika parametresi (`control_task.event_due_days`, 5 gün, Yönetici değiştirir) |
| KNT-İK-27 | Görevi yalnızca atanan kişi veya kontrol sahibi icra eder. Yalnızca "İcra bekliyor" veya "İade edildi" görev icra edilir. | Sistem engeller |
| KNT-İK-28 | "İstisna bulundu", "Kontrol yapılamadı" ve "Dönemde işlem yok" sonuçları açıklama ister (K-067). | Politika parametresi (`control_task.note_required_results`, varsayılan bu üç sonuç, Yönetici değiştirir) |
| KNT-İK-29 | İstisna sayısı incelenen sayıyı aşamaz. İstisna sayısı sıfırdan büyükse sonuç "İstisna bulundu" olmalıdır. | Sistem engeller |
| KNT-İK-30 | İcra tarihi gelecekte olamaz. Dönemsel görevde dönem başından önce olamaz. Bugünden farklı tarihte icra zamanı o günün 12.00'si kaydedilir. | Sistem engeller |
| KNT-İK-31 | "Kontrol yapılamadı" sonucu her zaman bulgu açar. Diğer sonuçlarda **Bulgu açılsın** seçilirse bulgu açılır. Bulgu, görev tamamlandığında açılır. | Sistem otomatik yapar |
| KNT-İK-32 | Kontrol sahibi icra ederse veya görevde onaylayıcı yoksa görev onaysız tamamlanır. | Sistem otomatik yapar |
| KNT-İK-33 | Kişi kendi icra kaydını onaylayamaz. Onayı yalnızca onaylayıcı (sahip) veya Yönetici verir. | Sistem engeller |
| KNT-İK-34 | İade gerekçe ister. İptal gerekçe ister. | Sistem engeller |
| KNT-İK-35 | Devretme ve iptal yalnızca kontrol sahibi veya Yönetici tarafından yapılır. Devir yalnızca icra bekleyen görevde ve KNT-İK-17a'ya uyan kişiye yapılır (K-067). | Sistem engeller |
| KNT-İK-36 | Onay bekleme süresi. Aşılınca onaylayıcıya hatırlatma gider ve sağlık kontrolünde görünür. | Politika parametresi (`control_task.review_days`, 5 gün, Yönetici değiştirir) |
| KNT-İK-37 | Görev yalnızca "İcra bekliyor" veya "İade edildi" iken son tarihi geçmişse "geciken" sayılır. Onay bekleyen görev gecikmiş sayılmaz. | Sistem otomatik yapar |
| KNT-İK-38 | Zamanında icra oranı son 12 ayın görevlerinden hesaplanır. Pay, icra tarihi son tarihe eşit veya önce olan tamamlanmış ya da gönderilmiş görevlerdir. Payda, iptal edilmemiş ve son tarihi geçmiş ya da icra edilmiş görevlerdir. | Sistem otomatik yapar |
| KNT-İK-39 | Görev kaydı genel API'den yazılmaz. Tüm yazmalar iş akışı uç noktalarındadır ve denetim izine girer. | Sistem engeller |
| KNT-İK-40 | Toplu açmada pasif, otomatik, sıklığı dönemsel olmayan ve sahipsiz kontroller atlanır ve nedeni gösterilir. Ek süre 0–90 gündür. | Sistem engeller |
| KNT-İK-40a | Olaya bağlı görev yalnızca görev üretimi "Olaya bağlı" veya "Sıklığa göre dönemsel" olan kontrolde başlatılır; ekran düğmeyi diğerlerinde göstermez (K-067). | Politika parametresi (`control_task.event_requires_trigger`, açık, Yönetici değiştirir) |
| KNT-İK-40b | Tamamlanmış görevi yalnızca Yönetici gerekçeyle (en az 10 karakter) yeniden açar; yeni son tarih geçmişte olamaz. İlk icra değiştirilemez geçmişe yazılır, görev "İade edildi" olur, ikinci bulgu açılmaz (K-067). | Sistem engeller |
| KNT-İK-40c | Kontrolün sahibi veya uygulayıcısı değişince açık görevler ve onaylayıcı yeni kişilere geçer; elle devredilmiş görev devralanda kalır (K-067). | Politika parametresi (`control_task.reassign_on_change`, açık, Yönetici değiştirir) |

### Kabuller

- `KNT-KB-08` Birinci hat icrası (`tdr_control_tasks`) ile üçüncü hat testi (`tdr_executions`) ayrı kayıtlardır (K-038).
- `KNT-KB-09` Kontrol sahibinin kendi icrası ayrıca onaylanmaz. Kullanıcının "kontrol sahibi icra eder ve sonucunu kontrol eder" talebi bu tek adımla karşılanır. Dört göz yalnızca uygulayıcı ile sahip farklı kişiler olduğunda vardır (K-038).
- `KNT-KB-10` Görev üretimi tembeldir: ekran, İşlerim, kontrol kartı ve günlük iş üretimi tetikler. Zamanlayıcı kurulmamış sunucuda da görev açılır (K-038).
- `KNT-KB-11` Yetki kişi bazlıdır ve birim kapsamından dardır. Birim Kullanıcısı başka birimin kontrolünde atanmışsa icra eder (K-038).
- `KNT-KB-12` Gecikme icra edenin sorumluluğudur; onay bekleyen icra gecikme sayılmaz (K-038).

### Varsayımlar

- `KNT-V-05` Uygulayıcı ile kontrol sahibi, dört göz istenen kontrollerde farklı kişiler olarak tanımlanır. Geçersizse: görevler onaysız tamamlanır ve birinci hatta ikinci göz olmaz.
- `KNT-V-06` Uygulayıcı icra tarihini doğru beyan eder. Geçersizse: zamanında icra oranı geriye tarihli beyanla yüksek görünür (bkz. KNT-AN-11).
- `KNT-V-07` Atanan kişi görev yazma yetkili bir rolde etkin bir kullanıcıdır. Geçersizse: görev icra edilemez ve son tarih geçince geciken olarak kalır. Görüntüleyiciye atanan görev bu durumdadır. K-067 ile atama ve devir KNT-İK-17a ile denetlenir; varsayım yalnızca sonradan rolü değişen kişi için sürer.

### İstisnalar ve hata durumları

Ret iletileri: "Bu görev icra beklemiyor." "Görevi yalnızca atanan kişi veya kontrol sahibi icra eder." "Sonuç seçin: …" "İstisnaları veya kontrolün neden yapılamadığını açıklayın." "İstisna sayısı incelenen sayıyı aşamaz." "İstisna bulunduysa sonucu 'İstisna bulundu' seçin." "İcra tarihi YYYY-AA-GG olmalı ve gelecekte olmamalı." "İcra tarihi görev döneminden önce olamaz." "Onay bekleyen bir icra kaydı yok." "İcrayı kontrol sahibi veya Yönetici onaylar." "Kendi icra kaydınızı onaylayamazsınız." "İade gerekçesi gerekli." "Bu işlemi kontrol sahibi veya Yönetici yapar." "Yalnızca icra bekleyen görev devredilir." "Görev zaten sonuçlanmış." "İptal gerekçesi gerekli." "Pasif kontrol için görev başlatılamaz." "Otomatik kontrol görev üretmez; 'Şimdi çalıştır' kullanın." "Görevi kontrol sahibi, uygulayıcı veya Yönetici başlatır." "Görevi başlatan olayı yazın (ör. yeni personel girişi, sistem değişikliği)." "Dış denetçi kontrol görevi işlemi yapamaz." "Bu kontrolde görev üretimi kapalı; olaya bağlı görev yalnızca görev üretimi 'Olaya bağlı' … olan kontrolde başlatılır." "Tamamlanmış görevi yalnızca Yönetici yeniden açar." "Yalnızca tamamlanmış görev yeniden açılır." "Yeniden açma gerekçesini yazın (en az 10 karakter): ne hatalıydı, ne düzeltilecek?" "Yeni son tarih YYYY-AA-GG olmalı ve geçmişte olmamalı."

- Elle üretim ve toplu açmada: "Görevleri yalnızca Yönetici elle üretir", "Görev üretimini Yönetici açar".
- Geri dönüş: iade edilen görev yeniden icra edilir. Yanlış tamamlanan görevi Yönetici gerekçeyle yeniden açar (KNT-İK-40b).

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Kontrol Görevleri (`tdr_control_tasks`) | Birinci hat icra kaydı | `control_id`, `trigger`, `trigger_note`, `period_key`, `period_start`, `period_end`, `due_date`, `assignee`, `reviewer`, `status`, `result`, `population`, `exceptions`, `notes`, `raise_finding`, `finding_severity`, `finding_id`, `performed_by`, `performed_at`, `reviewed_by`, `reviewed_at`, `review_note`, `status_note` | Veritabanında değiştirilemez işaretli değil. Durum ve sonuç alanları salt okunur; yalnızca iş akışı uç noktaları yazar. Kod öneki KGR (yıllık). |
| Kontrol görevine bağlı kanıtlar (`tdr_control_task_evidence`) | Görev–kanıt bağı | `task_id`, `evidence_id` | Genel API'ye kapalı |
| Kontrol görevi yeniden açma geçmişi (`tdr_control_task_reopenings`) | Yeniden açılan görevin ilk icrası | `task_id`, `reason`, `previous_json` (sonuç, sayılar, not, icra eden, onaylayan, zamanlar, kanıtlar), `reopened_by`, `reopened_at` | Değiştirilemez; genel API'de yalnızca okunur (K-067) |

### Kontroller, izlenebilirlik ve raporlama

Görev ayrılığı kuralları, üç adımlı akışın tamamıyla birlikte 5.4'teki tabloda verilir.

- **Denetim izi.** `GENERATE`, `CREATE`, `PERFORM`, `REVIEW` (onay ve iade), `ASSIGN` (devir ve kontrol değişikliğinde yeniden atama), `CANCEL`, `REOPEN`, `TASKS_ENABLE`. Görev kartındaki **Geçmiş** bu izden gelir; kart önceki tamamlanmış görevleri de gösterir.
- **Kontrol Görevleri ekranı.** Sekmeler **Bana atanan**, **Onayımı bekleyen**, **Açık**, **Geciken**, **Sonuçlanan**, **Tümü**. Şeritte **Zamanında icra (12 ay)** ve **İstisnalı / yapılamayan (12 ay)**. Görev üretimi kapalı elle yapılan dönemsel kontroller kurulum kutusunda listelenir.
- **Uyum Panosu.** **Zamanında kontrol icrası (12 ay)** kartı.
- **İşlerim ve özet e-postası.** "Görevlerim" ve "Onayımı bekleyen" listeleri; onay için gösterilen son tarih = gönderim + `control_task.review_days`.
- **GRC Takvimi.** Görev son tarihleri `control_task` türüyle.
- **Sağlık kontrolü.** "Süresi geçmiş kontrol görevleri" (`control_tasks_overdue`, yüksek); "Kontrol sahibinin onayını uzun süredir bekleyen icralar" (`control_tasks_review_waiting`, orta); "Dönemsel icra görevi üretilmeyen manuel kontroller" (`controls_no_tasks`, düşük).
- **Bildirimler.** `control_task.assigned`, `control_task.review`, `control_task.overdue`.

### Diğer süreçlerle bağ ve entegrasyon

Tamamlanmış görevler denetçinin örneklem popülasyonudur (5.4). "Kontrol yapılamadı" veya istenen durumda açılan bulgu ve DÖF (bkz. Bölüm 06). Görevle yüklenen dosya kanıt kaydı olur ve kontrolün kanıtları arasına girer (bkz. Bölüm 06). E-posta ve Teams bildirimleri platformun bildirim kuyruğundan gider (bkz. Bölüm 01).

### Açık noktalar ve öneriler

- `KNT-AN-09` **[Risk]** Kontrolde uygulayıcı tanımlı değilse veya uygulayıcı sahiple aynıysa görev onaysız tamamlanır. Sistem hangi kontrollerde dört göz olmadığını raporlamaz. Öneri: kritik ve yüksek kontrollerde "uygulayıcı ≠ sahip" kuralını politika parametresiyle zorunlu kılın. Sağlık kontrolüne "ikinci gözsüz kritik kontrol" maddesi ekleyin. **Giderildi (2026-12-07):** `control_task.four_eyes_criticality` politikasındaki kritiklikte (varsayılan kritik ve yüksek) icra her zaman ikinci kişinin onayına gider. Onaylayan, görevin onaylayıcısı ya da kontrol sahibidir ve icrayı yapan kişi olamaz. İkinci kişi yoksa onay Yöneticiye düşer. GRC Sağlık Kontrolü'ne "İkinci gözü (onaylayıcısı) tanımlı olmayan kontroller" maddesi eklendi (K-047).
- `KNT-AN-10` **[Risk]** Yönetici her görevde onaylayıcının yerine onay verebilir. Onay kaydı Yöneticinin sahip yerine onayladığını ayrıca işaretlemez. Öneri: Yönetici onayında gerekçe isteyin ve kayıtta "vekâleten onay" olarak ayırın. **Giderildi (2026-12-07):** Yönetici atanmış onaylayıcının yerine karar verirse gerekçe (en az 5 karakter) zorunludur. Görev kaydı `review_on_behalf` ile işaretlenir; denetim izine kimin yerine onaylandığı (`on_behalf_of`) yazılır. Ekranda **Vekâleten onayla** düğmesi ayrıdır (K-047).
- `KNT-AN-11` **[Çelişki]** K-038 ve kılavuz 22 zamanında icra oranının gönderim tarihine göre hesaplandığını söyler. Kod ise kullanıcının beyan ettiği icra tarihini (`performed_at`) kullanır. Bu tarih geçmişe çekilebilir; olaya bağlı görevde alt sınır yoktur. Öneri: oranı sunucu kayıt zamanına göre hesaplayın; beyan edilen icra tarihini ayrı alanda tutun. **Giderildi (2026-12-07):** Zamanında icra oranı sunucunun kayıt zamanına (`submitted_at`) göre hesaplanır; beyan edilen icra tarihi kartta "İcra tarihi (beyan)" olarak ayrı görünür. K-038 metni ve kılavuz 22 güncellendi (K-048).
- `KNT-AN-12` **[Risk]** İptal edilen görev zamanında icra oranının paydasından çıkar ve aynı dönem için yeni görev açılmaz. Gecikmiş görevi iptal etmek oranı yükseltir. Öneri: iptali paydada "yapılmadı" sayın veya iptal oranını ayrı gösterin. Gecikmiş görevin iptalini Yöneticiye bırakın. **Giderildi (2026-12-07):** Son tarihten sonra iptal edilen görev paydada "zamanında yapılmadı" sayılır; son tarihten önce iptal edilen paydaya girmez. İptal sayısı ve oranı göstergede ayrıca verilir ("İptal edilen (12 ay)") (K-048).
- `KNT-AN-13` **[Eksik]** "Dönemde işlem yok" sonucu açıklama istemez ve kanıt gerektirmez. Öneri: bu sonuç için kısa gerekçe zorunlu olsun. **Giderildi (2026-12-09):** "Dönemde işlem yok" sonucu da not ister. Notun zorunlu olduğu sonuçlar `control_task.note_required_results` politikasındadır (K-067 md. 4).
- `KNT-AN-14` **[Eksik]** Devretmede hedef kişinin var olan, etkin ve görev yazma yetkili bir kullanıcı olduğu denetlenmez. Öneri: devri kullanıcı seçicisine bağlayın, yetkisiz kişiye devri reddedin. **Giderildi (2026-12-09):** Devir listeden seçilen kişiye yapılır; devralan `control_task.person_roles` rollerinden etkin bir iç kullanıcı değilse devir reddedilir. Aynı kural olaya bağlı görevde seçilen atanana da uygulanır (K-067 md. 2).
- `KNT-AN-15` **[Eksik]** Olaya bağlı görev, görev üretimi "Görev açılmaz" olan elle yapılan her kontrolde başlatılabilir. Öneri: yalnızca "Olaya bağlı" veya dönemsel kontrolde izin verin ya da bu durumu kılavuzda açıkça yazın. **Giderildi (2026-12-09):** Olaya bağlı görev yalnızca görev üretimi "Olaya bağlı" veya "Sıklığa göre dönemsel" olan kontrolde başlatılır; ekran düğmeyi diğer kontrollerde göstermez. Kural `control_task.event_requires_trigger` politikasıyla kapatılabilir (K-067 md. 4).
- `KNT-AN-16` **[Eksik]** Tamamlanmış görev geri açılamaz ve düzeltilemez. Hatalı onayın düzeltme yolu tanımlı değildir. Öneri: Yöneticiye gerekçeli "yeniden aç" işlemi ekleyin; ilk icra geçmişte korunsun. **Giderildi (2026-12-09):** Yönetici tamamlanmış görevi gerekçeyle yeniden açar (**Yeniden aç**); görev "İade edildi" olarak atanana döner. İlk icra değiştirilemez yeniden açma geçmişinde (`tdr_control_task_reopenings`) kalır; görevden açılan bulgu korunur, ikinci bulgu açılmaz (K-067 md. 5).

## 5.4 Kontrol testi ve etkinlik değerlendirmesi

**Amaç.** Kontrolün etkin olup olmadığını birinci hattan bağımsız bir testle değerlendirmek. Sonucu tanım, kanıt sürümü ve örneklemle birlikte değiştirilemez biçimde kaydetmek. Başarısız sonuçtan bulgu açmak. Test zamanının sıklığa göre gelip gelmediğini izlemek.

**Kapsam.** Dahil: elle test sonucu kaydı; icra kayıtlarının örneklemesi; otomatik kontrolün iç kuralla veya MCP ile çalıştırılması; veri kalitesi kuralından gelen sistem sonucu; test durumu ve bulguya bağlantı. Hariç: denetim planı, çalışma kâğıdı, kanıt talebi; bulgu ve DÖF yaşam döngüsü; denetim raporu. Hariç tutulan konular için bkz. Bölüm 06.

**Dayanak.** IIA Uluslararası Standartları (2017) md. 2310 Bilgiyi belirleme ve md. 2320 Analiz ve değerlendirme. ISO 19011 md. 6.4.7 Bilgi toplama ve doğrulama. K-015, K-038, K-067.

**Tetikleyiciler.** Test vadesi: son test + sıklık süresi. Denetim kapsamındaki kontroller (bkz. Bölüm 06). Kontrol kartında **Test sonucu kaydet** veya **Şimdi çalıştır**. Uyum Panosunda **Otomatik kontrolleri çalıştır**. MCP anahtarının sonuç göndermesi. Veri kalitesi kuralının kontrole bağlı sonucu.

**Girdiler / çıktılar.** Girdi: kontrol tanımı ve eşlemeleri, tamamlanmış görevler, kontrolün kanıtları, denetim (isteğe bağlı). Çıktı: değiştirilemez Kontrol Sonuçları kaydı (ekranda "Test sonuçları"); kanıt sürümü bağı; başarısız sonuçta `control_test` kaynaklı bulgu; test durumu.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Denetçi (iç) | Testi yapar, örneklemi seçer, sonucu ve kanıtı kaydeder, otomatik kontrolleri çalıştırır. | Test sonucu yazma (Yönetici ve Denetçi) |
| Yönetici | Denetçi ile aynı yetkiye sahiptir. | Test sonucu yazma |
| Tedarikçi Yöneticisi, Birim Kullanıcısı, Görüntüleyici | Test sonuçlarını ve test durumunu görür. | Okuma |
| Dış denetçi | Yalnızca atandığı denetimin sonuçlarını görür. | Salt okuma; kayıt süzgeci atanmış denetimlerle sınırlar |
| MCP anahtarı | Yalnızca otomatik kontrole MCP kaynaklı sonuç yazar. | Makine kimliği; elle sonuç yazamaz |
| Sistem (iç otomatik kural, veri kalitesi) | Sistem kaynaklı sonuç üretir. | Kullanıcı yetkisi değildir |
| Kontrol sahibi (kayıt düzeyi) | Başarısız testten açılan bulgunun sahibi olur. | Sistem rolü değildir |

### Süreç akışı

```mermaid
flowchart TD
  A["Sistem: test vadesini ve geciken testleri gösterir"] --> B{"Kontrol otomatik mi?"}
  B -- "Evet, iç kural" --> C["Denetçi veya Yönetici: Şimdi çalıştır"]
  B -- "Evet, MCP" --> D["MCP anahtarı: sonucu gönderir"]
  B -- "Hayır" --> E["Denetçi: dönem aralığındaki icra popülasyonunu listeler, örneklem seçer"]
  E --> F["Denetçi: işleyiş sonucunu, tasarım değerlendirmesini, örnek ve istisna sayısını, açıklamayı, kanıtı girer"]
  C --> G{"Sistem: kayıt kurala uygun mu?"}
  D --> G
  F --> G
  G -- "Hayır" --> H["Sistem: ret iletisi verir"]
  G -- "Evet" --> I["Sistem: tanımı, örneklemi ve kanıt sürümünü dondurur, değiştirilemez sonuç yazar"]
  I --> J{"Sonuç Başarısız mı ya da tasarım yetersiz mi?"}
  J -- "Hayır" --> K["Sistem: test durumunu Güncel yapar"]
  J -- "Evet" --> L["Sistem: bulgu açar veya otomatik bulgunun tekrarını artırır"]
  L --> M["Bölüm 06: bulgu ve DÖF süreci"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Sistem | Test durumunu hesaplar. | Durumlar: "Pasif", "İhtiyaca göre", "Hiç test edilmedi", "Testi gecikti", "Güncel". Vade = son test + sıklık süresi. |
| 2 | Denetçi | Kontrol kartında **Test sonucu kaydet** der. | Pencere beklenen sonucu ve kaydın değiştirilemeyeceğini gösterir. **Örnekleme** bölümünde dönem aralığındaki bütün tamamlanmış icraları (popülasyon, en çok 1000), sonuç dağılımını ve sıklığa göre önerilen örnek büyüklüğünü (`control_test.sample_sizes`) gösterir; **Rastgele seç** önerilen sayıda icra seçer (K-067). |
| 3 | Denetçi | İşleyiş testi sonucu (Başarılı, Başarısız, Belirsiz, Uygulanamaz), **Tasarım değerlendirmesi** (yeterli, yetersiz, değerlendirilmedi), kontrol zamanı, örnek büyüklüğü, istisna sayısı, test sonucu metni, bulgu önemi, kanıt seçimi veya yeni dosya girer. Örneklem alınan icra kayıtlarını işaretler. Denetimden açıldıysa denetim bağı eklenir. | KNT-İK-41–49 kurallarını uygular. Kontrol kilidini alır. |
| 4 | Sistem | Kaydı yazar. | Kontrol tanımını ve eşlemelerini `definition_json` alanına dondurur. Seçilen icra kayıtlarının kimlik, kod, dönem, sonuç, istisna, icra eden, icra zamanı, onaylayan ve onay zamanını `provenance.sampled_tasks` alanına; dönem aralığını, popülasyon büyüklüğünü, önerilen ve seçilen sayıyı ve seçim yöntemini `provenance.sampling` alanına dondurur (popülasyon sunucuda yeniden sayılır, K-067). Kanıtın sürümünü, SHA-256 değerini ve dosya adını kaydeder. Kanıtı kontrole ve denetime bağlar. Denetim izine `EXECUTE` yazar. |
| 5 | Sistem | Başarısız sonuçta bulgu açar. | Elle kayıtta her başarısız sonuç ve tasarımı yetersiz sonuç yeni bulgu açar. Sistem ve MCP kaynağında aynı kontrol ve denetimde açık otomatik bulgu varsa yeni bulgu açılmaz, tekrar sayısı artar. Bulgu: kaynak `control_test`, önem seçilen veya kontrol kritikliği, hedef tarih önem derecesine göre, sahip kontrol sahibi. |
| 6 | Denetçi veya Yönetici | Otomatik kontrolde **Şimdi çalıştır** veya panoda **Otomatik kontrolleri çalıştır** der. | İç kuralı portal verisi üzerinde çalıştırır. Sonuç kalemlerinin özetini (`result_sha256`) kaynağa yazar. İlgili modül kapalıysa sonuç "Belirsiz", veri toplama durumu "hata" olur. |
| 7 | MCP anahtarı | Otomatik kontrole sonuç gönderir. | Yalnızca otomatik kontrol ve MCP kaynağı kabul edilir. |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| KNT-İK-41 | Test sonucu yalnızca aktif kontrole yazılır. | Sistem engeller |
| KNT-İK-42 | MCP anahtarı yalnızca otomatik kontrole MCP kaynaklı sonuç yazar. İnsan MCP kaynağı gönderemez. Sistem kaynağı yalnızca iç çalıştırmayla oluşur. | Sistem engeller |
| KNT-İK-43 | Sonuçlandırılmış (tamamlanmış, kapanmış, iptal) denetime yeni test eklenemez. | Sistem engeller |
| KNT-İK-44 | Başarısız sonuç açıklama ister. | Sistem engeller |
| KNT-İK-45 | Örnek ve istisna sayısı negatif olmayan tam sayıdır. İstisna sayısı örnek büyüklüğünü aşamaz. | Sistem engeller |
| KNT-İK-46 | Kontrol zamanı saat dilimli olmalı ve gelecekte olmamalıdır (5 dakika tolerans). | Sistem engeller |
| KNT-İK-47 | Veri toplama "kısmi" veya "hata" ise sonuç yalnızca "Belirsiz" olabilir. Kaynak bilgisi en çok 32 KB'tır. | Sistem engeller |
| KNT-İK-48 | Örneklem en çok 200 icra kaydıdır. Kayıtlar aynı kontrolün tamamlanmış görevleri olmalıdır; dönem aralığı verilmişse bu aralıkta olmalıdır (K-067). | Sistem engeller |
| KNT-İK-49 | Kayıt değiştirilemez. Kontrol tanımı, örneklem ve kanıt sürümü kayıt anındaki haliyle dondurulur. | Sistem engeller (veritabanı tetikleyicisi) |
| KNT-İK-50 | Başarısız sonuçta bulgu açılır. Hedef tarih: kritik 15, yüksek 30, orta 60, düşük 90 gün. Otomatik kaynaklı tekrar eden başarısızlık yeni bulgu açmaz. | Sistem otomatik yapar |
| KNT-İK-51 | Test vadesi kontrol sıklığından hesaplanır. İhtiyaca göre kontrolün vadesi yoktur. | Sistem otomatik yapar |
| KNT-İK-52 | Örnek büyüklüğü işaretlenen icra kaydı sayısından küçük olamaz; boşsa seçilen sayı yazılır. Önerilen büyüklüğün altındaki seçim kaydedilir, uyarı verilir ve kaynağa işaretlenir (`below_suggested`). İstisnalı örneklemde "Başarılı" sonuç kabul edilir; tolerans kararı denetçidedir (K-067). | Sistem engeller (büyüklük); öneri politika parametresi (`control_test.sample_sizes`, Yönetici değiştirir) |
| KNT-İK-52a | Tasarım değerlendirmesi (`design_result`: yeterli, yetersiz, değerlendirilmedi) işleyiş sonucundan ayrı kaydedilir. Tasarım yetersizse açıklama zorunludur ve işleyiş sonucundan bağımsız olarak bulgu açılır (K-067). | Sistem engeller |
| KNT-İK-52b | Kontrole bağlı veri kalitesi kuralının sonucu "Veri kalitesi (birinci hat ölçümü)" kaynağıyla (`data_quality`) yazılır; bu kaynak yalnızca veri kalitesi işleminden gelir (K-067). | Sistem engeller |

### Kabuller

- `KNT-KB-13` Test sonucu değiştirilemez kayıttır. Düzeltme yeni test sonucuyla yapılır; son sonuç geçerlidir (K-015).
- `KNT-KB-14` Denetçi icra kayıtlarını test popülasyonu olarak kullanır. Örneklem test kaydına dondurulur, görev sonradan değişse de testin dayanağı korunur (K-038).
- `KNT-KB-15` Denetçi rolü GRC kayıtlarında yazar: test, denetim, bulgu. Tedarikçi verisinde salt okurdur (K-015).

### Varsayımlar

- `KNT-V-08` Testi kaydeden Denetçi, test ettiği kontrolün sahibi veya uygulayıcısı değildir. Geçersizse: aynı kişi icra eder, onaylar ve test eder; bağımsızlık sistemce yakalanmaz (bkz. KNT-AN-17).
- `KNT-V-09` Denetçi örneklem büyüklüğünü ve seçimini kurumun örnekleme yöntemine göre yapar. Geçersizse: denetçi seçimiyle örneklem yanlı olabilir. Sistem rastgele seçim ve önerilen büyüklük sunar, önerilenin altını işaretler ama engellemez (K-067).

### İstisnalar ve hata durumları

Ret iletileri: "Aktif ve geçerli kontrol gerekli." "MCP yalnızca otomatik kontrole MCP kaynaklı sonuç yazabilir." "MCP kaynaklı sonucu yalnızca MCP anahtarı yazar." "Sistem kaynaklı sonuç yalnızca iç otomatik çalıştırmayla oluşur." "Sonuçlandırılmış denetime yeni kontrol çalışması eklenemez." "Eksik veya hatalı veri toplama yalnızca belirsiz sonuç olarak kaydedilebilir." "Başarısız sonuç için test sonucunu (bulguyu) açıklayın." "Örnek ve istisna sayısı negatif olmayan tam sayı olmalı." "İstisna sayısı örnek büyüklüğünü aşamaz." "Kontrol zamanı saat dilimli ISO 8601 olmalı ve gelecekte olmamalı." "Örneklemdeki icra kayıtları bu kontrolün tamamlanmış görevleri olmalı." "Bilinmeyen alan: …" "Tasarım yetersizse neyin eksik olduğunu test sonucunda açıklayın." "Örnek büyüklüğü (…) örnekleme seçilen icra kaydı sayısından (…) küçük olamaz." "Örneklem için en az bir icra kaydı seçin." "Örneklemdeki icra kayıtları seçilen dönem aralığında olmalı." "Dönem aralığı YYYY-AA-GG olmalı ve başlangıç bitişten sonra olmamalı."

- Yanlış kaydedilmiş test silinemez ve düzeltilemez. Doğru sonuç yeni kayıtla girilir. Gereksiz açılan bulgu Bölüm 06'daki akışla kapatılır.

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Kontrol Sonuçları, ekranda "Test sonuçları" (`tdr_executions`) | Üçüncü hat testi veya otomatik sonuç | `control_id`, `audit_id`, `status` (işleyiş testi), `design_result` (tasarım değerlendirmesi), `source` (Elle, MCP, Sistem (iç otomatik), Veri kalitesi), `details`, `sample_size`, `exceptions`, `executed_at`, `recorded_at`, `recorded_by`, `definition_json`, `provenance_json` (`sampled_tasks`, `sampling`, `collection_status`, `result_sha256`) | Değiştirilemez; kod öneki yok |
| Sonuç–kanıt bağı (`tdr_execution_evidence`) | Testte kullanılan kanıt sürümü | `execution_id`, `evidence_id`, sürüm, `sha256`, dosya adı | Değiştirilemez |

### Kontroller, izlenebilirlik ve raporlama

Üç adımlı akışta görev ayrılığı (uygulayıcının icrası → kontrol sahibinin onayı → iç denetçinin testi):

| No | Adım | Ayrılık beklentisi | Sistemdeki durum | Uygulama |
|---|---|---|---|---|
| 1 | İcra → onay | Uygulayıcı kendi icrasını onaylamaz | Engellenir; kural Rol ve Yetki Matrisi ekranındaki görev ayrılığı listesinde de yer alır (K-060) | Sistem engeller |
| 2 | İcra → onay | Onayı yalnızca sahip veya Yönetici verir; Yönetici de kendi icrasını onaylayamaz | Engellenir. Yönetici her görevde sahibin yerine onaylayabilir (KNT-AN-10). | Sistem engeller |
| 3 | İcra → onay | Kontrol sahibi kendi icrasını ikinci kişiye onaylatır | Onaysız tamamlanır (K-038 tasarımı) | Sistem otomatik yapar |
| 4 | İcra → onay | Uygulayıcı ile kontrol sahibi farklı kişilerdir | Denetlenmez. Uygulayıcı boşsa veya sahiple aynıysa görev onaysız tamamlanır (KNT-V-05, KNT-AN-09). | Prosedürel (kontrol tanımına bağlı) |
| 5 | İcra → onay | Devretme ve iptal yalnızca sahip veya Yönetici; iptal gerekçeli | Engellenir | Sistem engeller |
| 6 | İcra → onay | Dış denetçi ve makine kimliği birinci hat işlemi yapamaz | Engellenir | Sistem engeller |
| 7 | Onay → test | Testi kaydeden, test ettiği kontrolün sahibi, uygulayıcısı veya onaylayanı değildir | Denetlenmez. Denetçi görev yazma rolündedir ve kontrol sahibi ya da uygulayıcı olabilir. | Prosedürel |
| 8 | Onay → test | Örneklemdeki icrayı yapan kişi testi kaydetmez | Denetlenmez | Prosedürel |
| 9 | Test | Test kaydı birinci hattan bağımsız rollerle sınırlıdır | Yalnızca Yönetici ve Denetçi yazar; birinci hat rolleri (Tedarikçi Yöneticisi, Birim Kullanıcısı) yazamaz | Sistem engeller |
| 10 | Test | Test kaydı sonradan değiştirilmez | Değiştirilemez kayıt | Sistem engeller |
| 11 | Test | Otomatik sonucu insan taklit edemez | MCP ve sistem kaynağı insan tarafından gönderilemez | Sistem engeller |

Raporlama ve izler:

- **Kontrol kartı.** Sekmeler: **Özet**, **İcra (görevler)**, **Test sonuçları**, **Bulgular**, **Kanıtlar**; **Test durumu** ve sonraki vade.
- **Uyum Panosu.** **Testi geciken** kartı "Testi gecikti" ve "Hiç test edilmedi" kontrolleri sayar. **Başarı oranı** ve standart bazında **Test tamamlanma** gösterilir (5.10).
- **GRC Takvimi.** Test vadesi `control_test` türüyle görünür.
- **Denetim izi.** Her sonuç `EXECUTE` olarak bulgu kimliğiyle denetim izine yazılır.
- **Değiştirilemezlik.** Sonuç kaydı, kanıt sürümü ve dondurulmuş tanım, denetim raporunun değiştirilemez dayanağıdır (bkz. Bölüm 06).

### Diğer süreçlerle bağ ve entegrasyon

Başarısız sonuç `control_test` kaynaklı bulgu açar; DÖF ve doğrulama Bölüm 06'dadır. Kontrole bağlı veri kalitesi kuralının "geçti" veya "kaldı" sonucu "Veri kalitesi (birinci hat ölçümü)" kaynaklı test sonucu olarak yazılır ve denetçi testinden ayrı görünür (K-067; bkz. Bölüm 09). MCP anahtarı ITSM veya izleme araçlarından otomatik kontrol sonucu yazar (bkz. Bölüm 01). Son test sonucu şu hesaplara girer: yükümlülük uyum durumu (5.5), istisnanın telafi edici kontrol izlemesi (5.6), izlenebilirlik boşlukları (5.10), risk kaydındaki kontrol etkinliği (bkz. Bölüm 04), uygulanabilirlik bildirimi (bkz. Bölüm 06).

### Açık noktalar ve öneriler

- `KNT-AN-17` **[Risk]** Üçüncü hattın birinci hattan bağımsızlığı sistemce sağlanmaz. Denetçi rolündeki kişi kontrol sahibi veya uygulayıcı olabilir; görevi icra edip onaylayabilir ve aynı kontrolün testini kaydedebilir. Yönetici de hem onaylayıcı hem test kaydedici olabilir. Öneri: test kaydında kaydedenin kontrol sahibi, uygulayıcı veya örneklemdeki icrayı yapan ya da onaylayan olmasını reddedin. Kural rol ve yetki matrisinin görev ayrılığı listesine eklensin. **Giderildi (2026-12-07):** Elle test kaydında kaydeden kişi kontrol sahibi, uygulayıcı ya da örneklemdeki icrayı yapan veya onaylayan kişiyse kayıt reddedilir. Kural `control_test.independence` politikasıyla yönetilir (varsayılan açık) ve rol/yetki matrisinin görev ayrılığı listesine eklendi (K-047).
- `KNT-AN-18` **[Eksik]** Örnekleme desteği sınırlıdır. Pencere yalnızca son 12 tamamlanmış görevi gösterir. Rastgele seçim, popülasyon büyüklüğü ve sıklığa göre önerilen örnek büyüklüğü yoktur. Örnek büyüklüğü işaretlenen görev sayısıyla karşılaştırılmaz. Dondurulan örneklem onaylayanı (`reviewed_by`) içermez; kılavuz 22 ise "onaylayan"ın donduğunu söyler. Öneri: dönem aralığına göre tüm popülasyonu listeleyin, rastgele seçim ve önerilen büyüklük ekleyin, onaylayanı ve onay zamanını dondurun. **Giderildi (2026-12-09):** Denetçi dönem aralığındaki bütün tamamlanmış icraları listeler; sıklığa göre önerilen örnek büyüklüğü (`control_test.sample_sizes`) ve **Rastgele seç** vardır. Örnek büyüklüğü seçilen icra sayısından küçük olamaz, önerilenin altı uyarı verir; aralık, popülasyon, yöntem, onaylayan ve onay zamanı test kaydına dondurulur (K-067 md. 7).
- `KNT-AN-19` **[Eksik]** Test sonucu birinci hat sonuçlarını kendiliğinden hesaba katmaz. Kontrol Görevlerinde "Kontrol yapılamadı" veya "İstisna bulundu" sonuçları yükümlülük durumu, uygulanabilirlik bildirimi ve izlenebilirliğe yalnızca açılan bulgu üzerinden yansır. Öneri: Uyum Panosunda kontrol bazında "son dönem icra sonucu" sütunu gösterin. Testi geciken kontrolde istisnalı icraları denetçiye uyarı olarak sunun. **Giderildi (2026-12-09):** Uyum Panosu her kontrol için **Son dönem icrası** sonucunu gösterir. Testi gecikmiş veya hiç test edilmemiş kontrolde son testten bu yana istisnalı ve yapılamayan icralar denetçiye uyarı olarak listelenir (K-067 md. 8).
- `KNT-AN-20` **[Risk]** Sistemde ikinci hat için ayrı rol yoktur. Denetçi rolü yükümlülük envanterini ve erişim gözden geçirmelerini de yazar (5.5, 5.8). İç denetimin yönetim faaliyetini üstlenmesi bağımsızlığı zayıflatır. Öneri: ikinci hat (uyum fonksiyonu) için ayrı rol veya yetki tanımı kararı verin (yeni K kararı). **Giderildi (2026-12-07):** İkinci hat için **Uyum Sorumlusu** rolü (`COMPLIANCE`, Entra `KS.TDR.Compliance`) eklendi (K-054). Rol yükümlülük envanterini, eşlemelerini, mevzuat değişikliği incelemesini ve diğer sistemlerin erişim gözden geçirmelerini yazar; diğer kayıtlarda salt okurdur. Denetçi bu kayıtları okur ve test eder; yazması yalnızca `roles.auditor_second_line` politikası (varsayılan kapalı) açılınca mümkündür. Kural kaynağın `write_guard` kancasıyla form, özel uç noktalar, meta veri (`can_write`) ve Rol ve Yetki Matrisi'nde ("politikaya bağlı") aynı şekilde uygulanır. Rol kılavuzu: "Uyum Sorumlusu kılavuzu". Test: `tests/test_bolum05_kontrol.py` (IkinciHat).
- `KNT-AN-21` **[Eksik]** Veri kalitesi kuralı, elle yapılan kontrole de sistem kaynaklı test sonucu yazar. Böylece birinci hat ölçümü üçüncü hat testi gibi görünür. Öneri: veri kalitesi bağını yalnızca otomatik kontrollere izin verin veya sonucu ayrı kaynak türüyle ("veri kalitesi") işaretleyin. **Giderildi (2026-12-09):** Veri kalitesi kuralının sonucu ayrı **Veri kalitesi (birinci hat ölçümü)** kaynağıyla (`data_quality`) yazılır. Bu sonuç denetçi testinden ve iç otomatik sonuçtan ayrı görünür ve API ile gönderilemez (K-067 md. 9).
- `KNT-AN-22` **[Çelişki]** Rol ve Yetki Matrisi ekranındaki görev ayrılığı listesinde şu kurallar yoktur: "kendi icrasını onaylayamaz" (5.3), platform erişim gözden geçirmesindeki kendi hesabına karar ve uygulama yasağı (5.9), okundu beyanını yalnızca kişinin kendisinin vermesi (5.7). Liste erişim gözden geçirme kuralını "risk" modülü altında gösterir; kod `grc` modülündedir. Öneri: listeyi koddaki kurallarla eşitleyin. **Giderildi (2026-12-08):** Rol ve Yetki Matrisi'ndeki görev ayrılığı listesine "kendi icra kaydını onaylayamaz", "okundu beyanını yalnızca kişinin kendisi verir" ve platform erişim gözden geçirmesinde "kimse kendi hesabı hakkında karar veremez" eklendi; uygulama erişim gözden geçirmesi kuralı Uyum modülüne taşındı (K-060 md. 17). Test: `tests/test_bolum01_05_celiski.py` (GorevAyriligiListesi).

## 5.5 Yükümlülük yönetimi

**Amaç.** Mevzuat, düzenleyici ve sözleşme yükümlülüklerini madde bazında envantere almak. Her yükümlülüğü karşılayan kontrollere ve standart maddelerine bağlamak. Uyum durumunu bu kontrollerin son test sonucundan ve açık bulgulardan türetmek.

**Kapsam.** Dahil: Yükümlülükler (`tdr_obligations`), kontrol ve madde eşlemesi, uyum durumu hesabı, mevzuat değişikliği incelemesi, Yükümlülük Envanteri ekranı. Hariç: KVKK/GDPR madde bazlı boşluk analizi (bkz. Bölüm 10); sözleşme kaydı (bkz. Bölüm 02).

**Dayanak.** ISO 37301 md. 4.5 Uyum yükümlülükleri. ISO/IEC 27001 md. 4.2 İlgili tarafların ihtiyaç ve beklentileri. K-026, K-067.

**Tetikleyiciler.** Yeni mevzuat, tebliğ veya sözleşme. Mevzuat değişikliği. Sağlık kontrolünün "Kontrolle karşılanmayan yükümlülükler" uyarısı. GRC Takviminde gözden geçirme tarihi.

**Girdiler / çıktılar.** Girdi: mevzuat kaynağı, madde numarası, düzenleyici, kontroller, standart maddeleri. Çıktı: yükümlülük kaydı (YKM-), uyum durumu, düzenleyiciye göre özet, değişiklik incelemesi kaydı.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Denetçi | Yükümlülük kaydeder, eşler, değişiklik incelemesi başlatır. | Yükümlülük yazma (yalnızca Yönetici ve Denetçi) |
| Tedarikçi Yöneticisi, Birim Kullanıcısı, Görüntüleyici | Envanteri ve durumu görür. | Okuma |
| Yükümlülük sahibi (kayıt düzeyi, `owner`) | Yükümlülüğün takibinden sorumludur; değişiklik bildirimini alır. | Sistem rolü değildir; yazma yetkisi vermez |

### Süreç akışı

```mermaid
flowchart TD
  A["Yönetici veya Denetçi: yükümlülüğü kaydeder"] --> B["Yönetici veya Denetçi: Eşlemeler ile kontrol ve madde bağlar"]
  B --> C{"Sistem: bağlı etkin kontrol var mı?"}
  C -- "Hayır" --> D["Sistem: Değerlendirilmedi; sağlık kontrolünde yüksek uyarı"]
  C -- "Evet" --> E{"Sistem: başarısız güncel sonuç veya açık bulgu var mı?"}
  E -- "Evet" --> F["Sistem: Uyumsuz"]
  E -- "Hayır" --> G{"Sistem: tüm etkin kontrollerin güncel sonucu başarılı mı?"}
  G -- "Evet" --> H["Sistem: Uyumlu"]
  G -- "Hayır" --> I["Sistem: Kısmen veya Değerlendirilmedi"]
  H --> X{"Sistem: geçerli istisna var mı?"}
  I --> X
  X -- "Evet" --> Y["Sistem: İstisnalı"]
  J["Yönetici veya Denetçi: Değişiklik incelemesi"] --> K["Sistem: uygulanabilirliği İnceleniyor yapar, sahibe bildirir"]
  K --> L["Uyum Sorumlusu veya Yönetici: İncelemeyi tamamla (sonuç, etkilenen kontroller, yeni tarihler)"]
  L --> M["Sistem: uygulanabilirliği yazar, etkilenen kontrol sahiplerine bildirir"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Yönetici veya Denetçi | Başlık, kaynak türü, kaynak, madde, düzenleyici, sahip, uygulanabilirlik, kritiklik, yürürlük ve gözden geçirme tarihi, uymamanın sonucu, kaynak bağlantısı girer. | YKM kodunu verir. Kaynak bağlantısının `https://` ile başlamasını denetler. |
| 2 | Yönetici veya Denetçi | **Eşlemeler** ile kontrolleri ve standart maddelerini seçer. | Kümeyi tümüyle değiştirir. Denetim izine `LINK` yazar. |
| 3 | Sistem | Uyum durumunu hesaplar. | Kart karşılayan kontrolleri ve son sonuçlarını gösterir. Ayrıca madde, açık bulgu, geçerli istisna, etkilenen süreç ve dokümanları listeler. Testi gecikmiş ve pasif kontrolleri ayrıca uyarır; durum "İstisnalı" ise istisnasız durumu da yazar (K-067). |
| 4 | Yönetici veya Denetçi | **Değişiklik incelemesi** ile değişikliği yazar. | En az 10 karakter ister. Uygulanabilirliği "İnceleniyor" yapar. Denetim izine `CHANGE_REVIEW` yazar, sahibe `obligation.change_review` bildirimi gönderir (K-067). |
| 5 | Uyum Sorumlusu veya Yönetici | İnceleme bitince **İncelemeyi tamamla** der: sonuç (uygulanır / uygulanmaz), açıklama, yeni yürürlük ve sonraki gözden geçirme tarihi, etkilenen kontroller. | KNT-İK-58a'yı uygular. Uygulanabilirliği ve tarihleri yazar, denetim izine `REVIEW_COMPLETE` yazar (**İnceleme geçmişi**), etkilenen kontrollerin sahiplerine `obligation.change_review` bildirimi gönderir (K-067). |
| 6 | Sistem | Günlük hatırlatma işi çalışır. | Gözden geçirme tarihi `obligation.review_warning_days` içine girince ve tarih geçince sahibine birer kez hatırlatma gönderir (KNT-İK-58b). |

### Durumlar ve geçişler

Yükümlülüğün iş akışı yoktur. Uyum durumu hesaplanır; uygulanabilirlik ve yürürlük alanları elle veya **İncelemeyi tamamla** ile değişir.

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Değerlendirilmedi | Bağlı etkin kontrol yok ya da hiçbirinin güncel (test sıklığına göre vadesi geçmemiş) sonucu yok | Sistem | Etkin kontrol eşlenip test edilince değişir |
| Uyumsuz | Bağlı etkin bir kontrolün güncel sonucu başarısız ya da bağlı kontrolde açık bulgu var | Sistem | Geçerli istisna durumu değiştirmez |
| Kısmen | En az bir etkin kontrolün güncel sonucu var; ama biri hiç test edilmemiş, testi gecikmiş ya da sonucu Belirsiz veya Uygulanamaz | Sistem | |
| Uyumlu | Tüm etkin bağlı kontrollerin güncel sonucu başarılı, açık bulgu yok | Sistem | |
| İstisnalı | Uyumsuz değil ve yükümlülüğün ya da bağlı kontrollerinden birinin geçerli politika istisnası var | Sistem | İstisnasız durum ayrıca gösterilir (`base_state`) (K-067) |
| Uygulanabilirlik: Uygulanır / Uygulanmaz / İnceleniyor | Yükümlülüğün kuruma uygulanıp uygulanmadığı | Yönetici, Denetçi; değişiklik incelemesi "İnceleniyor" yapar, **İncelemeyi tamamla** sonucu yazar | Özet sayımlara yalnızca "Uygulanır" ve "Yürürlükte" olanlar girer; "İnceleniyor" ayrıca sayılır (K-067) |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| KNT-İK-53 | Yükümlülük kodu sunucuda verilir (YKM-). Kaynak bağlantısı https olmalıdır. | Sistem engeller |
| KNT-İK-54 | Uyum durumu yukarıdaki tabloya göre yalnızca etkin kontrollerden hesaplanır. Test sıklığına göre vadesi geçmiş testin sonucu sayılmaz (K-067). | Politika parametresi (`obligation.stale_test_unassessed`, açık, Yönetici değiştirir) |
| KNT-İK-55 | Geçerli istisna yükümlülük kartında listelenir. Uyumsuz olmayan yükümlülüğü "İstisnalı" yapar; uyumsuzluğu örtmez (K-067). | Sistem otomatik yapar |
| KNT-İK-56 | Değişiklik incelemesi en az 10 karakterlik açıklama ister. Uygulanabilirliği "İnceleniyor" yapar. | Sistem engeller |
| KNT-İK-57 | Envanter özeti yalnızca yürürlükteki ve uygulanır yükümlülükleri sayar; incelemedeki yükümlülükler "İnceleniyor" olarak ayrıca sayılır ve listelenir (K-067). | Sistem otomatik yapar |
| KNT-İK-58 | Yükümlülük–kontrol ve yükümlülük–madde eşlemesi küme olarak yazılır. | Sistem otomatik yapar |
| KNT-İK-58a | İnceleme yalnızca "İnceleniyor" yükümlülükte tamamlanır. Sonuç uygulanır veya uygulanmaz olmalı, açıklama en az 10 karakterdir, etkilenen kontroller yükümlülüğe eşli kontrollerden seçilir (K-067). | Sistem engeller |
| KNT-İK-58b | Gözden geçirme hatırlatması tarihten önce ve tarih geçince birer kez gider. Tarihi geçmiş veya 30 günden uzun süredir incelemede olan yükümlülük sağlık kontrolünde görünür (K-067). | Politika parametresi (`obligation.review_warning_days`, 14 gün, aralık 1–180) |

### Kabuller

- `KNT-KB-16` Yükümlülüğün uyum durumu ayrıca beyan edilmez. Eşli kontrollerin test sonucundan ve açık bulgulardan türetilir (K-026).
- `KNT-KB-17` Yükümlülük envanterini Yönetici ve Denetçi yazar. Birinci hat rolleri envanteri yalnızca görür.

### Varsayımlar

- `KNT-V-10` Yükümlülüğü karşılayan kontrollerin tamamı eşlenir. Geçersizse: yalnızca bir kontrolün başarılı olması yükümlülüğü "Uyumlu" gösterir.

### İstisnalar ve hata durumları

Ret iletileri: "Kaynak bağlantısı https:// ile başlamalı." "Değişikliği kısaca açıklayın (ne değişti, yürürlük tarihi)." "Yükümlülük incelemede değil; önce değişiklik incelemesi başlatın." "İnceleme sonucunu seçin: uygulanır veya uygulanmaz." "İnceleme sonucunu açıklayın (en az 10 karakter): ne değişti, ne yapılacak?" "Etkilenen kontroller yükümlülüğe eşli kontrollerden seçilir; önce eşlemeyi güncelleyin."

Yükümlülük silinmez. Yürürlükten kalkan yükümlülük "Yürürlükten kalktı" yapılır.

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Yükümlülükler (`tdr_obligations`) | Mevzuat ve sözleşme yükümlülüğü | `source_type`, `source`, `article`, `regulator` (KVKK, BDDK, SPK, TCMB, BTK, EPDK, MASAK, SGK, müşteri, diğer), `company_id`, `process_id`, `owner`, `applicability`, `status`, `criticality`, `effective_date`, `review_date`, `penalty`, `reference_url` | Değişebilir / YKM |
| Yükümlülük–kontrol, yükümlülük–madde eşlemesi | Karşılayan kontrol ve madde | iki yabancı anahtar | Genel API'ye kapalı |

### Kontroller, izlenebilirlik ve raporlama

Yükümlülük Envanteri şunları gösterir: Uyumlu, Kısmen, Uyumsuz, İstisnalı, Değerlendirilmedi ve İnceleniyor sayıları; incelemedeki yükümlülükler; düzenleyiciye göre tablo; "Dikkat gerektirenler" listesi. Sağlık kontrolü "Kontrolle karşılanmayan yükümlülükler" (`obligations_no_control`, yüksek) ve "Gözden geçirme tarihi geçmiş veya incelemesi uzayan yükümlülükler" (`obligations_review_overdue`, orta) maddelerini taşır. GRC Takvimi gözden geçirme tarihini `obligation_review` türüyle gösterir. Sahibin İşlerim'inde ve günlük özetinde **Gözden geçirmem gereken yükümlülükler** listesi vardır. Bildirim olayı `obligation.change_review`. Değişiklikler denetim izine `CREATE`, `UPDATE`, `LINK`, `CHANGE_REVIEW` ve `REVIEW_COMPLETE` olarak yazılır.

### Diğer süreçlerle bağ ve entegrasyon

Yükümlülük politika istisnasının konusu olabilir (5.6). Bağlı kontrolün test sonucu durumu besler (5.4). Açık bulgu durumu "Uyumsuz" yapar (bkz. Bölüm 06). KVKK maddeleri standart kütüphanesinden eşlenebilir (bkz. Bölüm 10).

### Açık noktalar ve öneriler

- `KNT-AN-23` **[Eksik]** Değişiklik incelemesi bildirimi `exception.requested` (istisna talebi) olay türüyle gönderilir. Bildirim ayarları ve özet e-postası bu nedenle yanlış sınıflanır. Öneri: `obligation.change_review` olay türü tanımlayın. **Giderildi (2026-12-09):** Değişiklik incelemesi ve yükümlülük hatırlatmaları kendi olay türüyle (`obligation.change_review`) gider. Bildirim ayarları ve özet e-postası bunu ayrı sınıflar (K-067 md. 10).
- `KNT-AN-24` **[Eksik]** İncelemeyi sonuçlandıran bir adım yoktur. "İnceleniyor" yükümlülükler envanter özetinden düşer ve izlenmez. Gözden geçirme tarihi için hatırlatma gitmez; tarih yalnızca takvimde görünür. Öneri: "İncelemeyi tamamla" işlemi (sonuç, etkilenen kontroller, yeni yürürlük tarihi) ekleyin. Özette "İnceleniyor" sayısını gösterin. Gözden geçirme tarihi için günlük hatırlatma ekleyin. **Giderildi (2026-12-09):** **İncelemeyi tamamla** sonucu, açıklamayı, yeni yürürlük ve gözden geçirme tarihini ve etkilenen kontrolleri kaydeder; etkilenen kontrol sahiplerine bildirim gider, sonuç **İnceleme geçmişi**nde kalır. Özet "İnceleniyor" sayısını gösterir; gözden geçirme tarihi için hatırlatma (`obligation.review_warning_days`), İşlerim listesi ve sağlık maddesi eklendi (K-067 md. 10).
- `KNT-AN-25` **[Eksik]** Uyum durumu, sonucu çok eski olan testi de geçerli sayar ve geçerli istisnayı hesaba katmaz. Bağlı kontrollerin hepsi pasif olan yükümlülük "Kısmen" görünür. Öneri: testi gecikmiş kontrolü "değerlendirilmedi" sayın. Geçerli istisnası olan yükümlülüğü "istisnalı" olarak ayırın. Pasif kontrolleri ayrıca uyarın. **Giderildi (2026-12-09):** Durum yalnızca etkin kontrollerden hesaplanır; testi gecikmiş kontrolün eski sonucu sayılmaz (`obligation.stale_test_unassessed`). Geçerli istisnası olan ve uyumsuz olmayan yükümlülük "İstisnalı" görünür; pasif ve testi gecikmiş kontroller ayrıca uyarılır (K-067 md. 11).
- `KNT-AN-26` **[Risk]** Yükümlülük envanteri (ikinci hat) Denetçi rolüyle yazılır (bkz. KNT-AN-20). Öneri: ikinci hat rolü kararıyla birlikte ele alın. **Giderildi (2026-12-07):** Yükümlülük kaydı, kontrol/madde eşlemesi ve mevzuat değişikliği incelemesi Uyum Sorumlusu ve Yönetici tarafından yazılır; Denetçi yalnızca `roles.auditor_second_line` açıksa yazar (K-054, bkz. KNT-AN-20). Demo verisinde Uyum Sorumlusu (`nur.celik`) yeni yükümlülükleri kaydedip kontrollere eşler.

## 5.6 Politika istisnası

**Amaç.** Tek bir gereksinimden (kontrol, yükümlülük veya politika/prosedür) süreli, gerekçeli ve onaylı sapmayı kaydetmek. Sapmanın riskini risk kaydında izletmek. Sapmayı sona erdirmek veya yenilemek (K-042).

**Kapsam.** Dahil: talep, onay ve ret, risk bağı, telafi edici önlem ve kontrol, süre ve yenileme, kapanış, geri alma, otomatik sona erme, izleme şeridi. Hariç: risk değerlendirmesi ve risk iştahı tanımı (bkz. Bölüm 04); doküman yaşam döngüsü (bkz. Bölüm 08).

**Dayanak.** ISO/IEC 27001 md. 6.1.3 Bilgi güvenliği risk işleme. ISO 31000 md. 6.5.3 Risk işleme planlarının hazırlanması ve uygulanması. K-042, K-067.

**Tetikleyiciler.** Bir birimin bir gereksinimi belirli süre karşılayamaması. Yaklaşan bitiş tarihi (`exceptions.warning_days`). Süresi dolan istisna. Yenileme ihtiyacı.

**Girdiler / çıktılar.** Girdi: konu kaydı (kontrol, yükümlülük veya doküman), kapsam, gerekçe, risk düzeyi, telafi edici önlem, süre. Çıktı: istisna kaydı (IST-); onayda açılan veya bağlanan risk; bildirimler; izleme listesi.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Onaylar veya reddeder; geri alır; kapatır. | İstisna yazma. Onay ve geri alma yalnızca Yöneticide. |
| Tedarikçi Yöneticisi, Denetçi | Talep açar ve düzenler (karar öncesi), yenileme talebi açar. | İstisna yazma |
| Birim Kullanıcısı | Kendi birimi için talep açar ve düzenler. | İstisna yazma; birim kapsamı uygulanır |
| Görüntüleyici | Görür. | Okuma |
| Talep eden (kayıt düzeyi, `requested_by`) | Talebi açan kişi; onaylayamaz. | Sistem rolü değildir |
| İstisna sahibi (kayıt düzeyi, `owner`) | Sapmayı yönetir, kapatabilir; süresi dolan istisnanın kapanışını teyit eder; onaylayamaz. | Sistem rolü değildir; kapatma yetkisi verir |
| Risk sahibi (kayıt düzeyi) | Bağlanan riskin sahibi olarak bilgilendirilir. | Sistem rolü değildir |

### Süreç akışı

```mermaid
flowchart TD
  A["Talep eden: konu, kapsam, gerekçe, risk, telafi ve süreyi girer"] --> B{"Sistem: kurallara uygun mu?"}
  B -- "Hayır" --> C["Sistem: ret iletisi verir"]
  B -- "Evet" --> D["Sistem: Onay bekliyor; talep eden ve sahip dışındaki Yöneticilere bildirir"]
  D --> E{"Yönetici: onaylar mı?"}
  E -- "Reddet" --> F["Sistem: Reddedildi"]
  E -- "Onayla" --> G{"Risk bağı nedir?"}
  G -- "Onayda risk kaydı aç" --> H["Sistem: İstisna riski açar"]
  G -- "Mevcut riske bağlı" --> I["Sistem: risk sahibine bildirir"]
  G -- "Risk kaydı gerekmez" --> J["Sistem: Onaylı"]
  H --> J
  I --> J
  J --> K{"Ne oldu?"}
  K -- "Bitiş geçti" --> L["Sistem: Süresi doldu"]
  K -- "Uyum sağlandı" --> M["Sahip veya Yönetici: Kapatıldı"]
  K -- "Koşul bozuldu" --> N["Yönetici: Geri alındı"]
  L --> O["Talep eden: Yenileme talebi açar"]
  L --> P["Sahip veya Yönetici: Kapanışı teyit et"]
  L --> Q["Sistem: konu görev üreten kontrolse olaya bağlı kontrol görevi açar"]
  J --> O
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Talep eden | Formun dört adımını doldurur: "1. Neden sapılıyor?", "2. Kapsam ve gerekçe", "3. Risk ve telafi", "4. Süre". Sonra **Onaya gönder** der. | Tek konu kuralını, süreyi, risk bağını ve telafi kuralını denetler. Diğer konu alanlarını temizler. Talep edeni kaydeder. IST kodunu verir. |
| 2 | Sistem | Onaycıları bilgilendirir. | Talep eden ve sahip dışındaki Yöneticilere `exception.requested` gönderir. İşlerim'de onay bekleyen istisnalar listesi oluşur. |
| 3 | Yönetici | **Onayla** veya **Reddet** der, gerekçe yazar. | Dört gözü ve bitiş tarihini denetler. "Onayda risk kaydı aç" seçiliyse risk açar. Sahibe ve talep edene bildirir. |
| 4 | Sistem | Her gün süreyi izler. | `exceptions.warning_days` içinde biten istisna için sahibe ve onaylayana uyarı gönderir. Bitişi geçen onaylı istisnayı "Süresi doldu" yapar; sahibe kapanış teyidi bildirimi gönderir, konu görev üreten manuel kontrolse olaya bağlı kontrol görevi açar (KNT-İK-71a). |
| 5 | Sahip veya Yönetici | **Uyum sağlandı, kapat** der (gerekçeli). | Kapanış zamanını yazar. Bağlı risk sahibini bilgilendirir. |
| 6 | Yönetici | **Geri al** der (gerekçeli). | Kapanış zamanını yazar. Risk sahibini bilgilendirir. |
| 7 | Talep eden | **Yenileme talebi** açar. | Önceki kayda bağlı yeni talep oluşturur. Yenileme kurallarını uygular. |
| 8 | Sahip veya Yönetici | Süresi dolan istisnada **Kapanışı teyit et** der, gereksinimin nasıl yeniden uygulandığını yazar. | Yalnızca süresi dolmuş, teyit edilmemiş ve açık yenilemesi olmayan istisnada; en az 10 karakter. Teyit edeni, zamanı ve notu yazar; denetim izine `CONFIRM_CLOSURE` yazar. Teyit edilene veya yenileme açılana kadar istisna sahibin İşlerim'inde ve sağlık kontrolünde kalır (K-067). |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
  [*] --> requested: Onaya gönder
  requested --> approved: Yönetici onaylar
  requested --> rejected: Yönetici reddeder
  approved --> expired: Sistem, bitiş geçince
  approved --> closed: Sahip veya Yönetici kapatır
  approved --> revoked: Yönetici geri alır
  rejected --> [*]
  expired --> [*]
  closed --> [*]
  revoked --> [*]
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Onay bekliyor (`requested`) | Talep karar bekliyor | Talep eden | Yalnızca bu durumda düzenlenir |
| Onaylı (`approved`) | Sapma geçerli | Yönetici | Talep eden veya sahip olamaz. Bitiş geçmemiş olmalı. |
| Reddedildi (`rejected`) | Talep kabul edilmedi | Yönetici | Gerekçe zorunlu |
| Süresi doldu (`expired`) | Bitiş tarihi geçti | Sistem (günlük iş) | Yenilenebilir. Sahip veya Yönetici kapanışı teyit eder; durum değişmez, teyit alanları yazılır (K-067) |
| Kapatıldı (uyum sağlandı) (`closed`) | Gereksinim yeniden karşılanıyor | Sahip veya Yönetici | Geçerli istisnada; gerekçe zorunlu |
| Geri alındı (`revoked`) | Onay kaldırıldı | Yönetici | Geçerli istisnada; gerekçe zorunlu |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| KNT-İK-59 | İstisna tek bir gereksinim için açılır: kontrol, yükümlülük veya politika/prosedür. Birden çok hedef reddedilir. Seçilmeyen hedef alanları sunucuda temizlenir. | Sistem engeller |
| KNT-İK-60 | Karar verilmiş istisna değiştirilemez. Değişiklik yeni talep veya yenilemeyle yapılır. | Sistem engeller |
| KNT-İK-60a | "Onay bekliyor" durumundaki istisnayı yalnızca talep eden, istisna sahibi veya Yönetici düzenler; Birim Kullanıcısına ayrıca birim kapsamı uygulanır. Ekran **Düzenle** düğmesini yalnızca bu kişilere gösterir (K-060). | Sistem engeller (403) |
| KNT-İK-61 | Bitiş başlangıçtan önce olamaz. Süre üst sınırı. | Politika parametresi (`exceptions.max_days`, 365 gün, aralık 1–1095, Yönetici değiştirir) |
| KNT-İK-62 | Yüksek ve kritik istisnada telafi edici önlem metni zorunludur ve risk bağı "Risk kaydı gerekmez" olamaz. | Sistem engeller |
| KNT-İK-63 | "Mevcut riske bağlı" seçilirse risk kaydı seçilmelidir. Telafi edici kontrol konu kontrolden farklı olmalıdır. | Sistem engeller |
| KNT-İK-64 | Onayı yalnızca Yönetici verir. Talep eden veya istisna sahibi onaylayamaz (dört göz). Karar gerekçesi zorunludur. | Sistem engeller |
| KNT-İK-65 | Bitiş tarihi geçmiş istisna onaylanamaz. | Sistem engeller |
| KNT-İK-66 | "Onayda risk kaydı aç" seçilen istisna onaylanınca risk açılır. Risk alanları: başlık "İstisna: …", kategori uyum, sahip istisna sahibi, yanıt kabul, işleme telafi edici önlem, gözden geçirme tarihi istisna bitişi. Olasılık × etki risk düzeyinden gelir: düşük 2×2, orta 3×3, yüksek 3×5, kritik 5×5. Risk modülü kapalıysa onay reddedilir. | Sistem otomatik yapar |
| KNT-İK-67 | Yenileme yalnızca onaylı veya süresi dolmuş istisna için ve aynı konu için açılır. Açık ikinci yenileme olamaz. | Sistem engeller |
| KNT-İK-68 | Yenileme zinciri sınırı. | Politika parametresi (`exceptions.max_renewals`, 2, aralık 0–10, Yönetici değiştirir) |
| KNT-İK-69 | Bitişe yaklaşma uyarısı. | Politika parametresi (`exceptions.warning_days`, 14 gün, aralık 1–180, Yönetici değiştirir) |
| KNT-İK-70 | Bitişi geçen onaylı istisna her gün "Süresi doldu" yapılır. Kapanış zamanı yazılır. | Sistem otomatik yapar |
| KNT-İK-71 | Kapatma sahibin veya Yöneticinin, geri alma Yöneticinindir. İkisi de yalnızca geçerli istisnada yapılır ve gerekçe ister. | Sistem engeller |
| KNT-İK-71a | Süresi dolan ve yenilenmeyen istisnada sahipten kapanış teyidi istenir; teyidi sahip veya Yönetici gerekçeyle (en az 10 karakter) verir. Konu, olaya bağlı görev başlatılabilen manuel bir kontrolse süre dolunca kontrolün uygulayıcısına (yoksa sahibine) olaya bağlı kontrol görevi açılır (K-067). | Sistem engeller (teyit); görev politika parametresine bağlı (`exceptions.expiry_followup`, açık, Yönetici değiştirir) |

### Kabuller

- `KNT-KB-18` İstisna tek gereksinimden sapmadır. Konunun bağlı kayıtları istisna kartında hesaplanarak gösterilir, ayrıca seçilmez (K-042).
- `KNT-KB-19` Risk bağı açıkça seçilir. Yüksek ve kritik istisna risk kaydı olmadan onaylanmaz (K-042).
- `KNT-KB-20` Yenileme yeni talep olarak açılır ve yeniden onaylanır. Süre uzatma yoktur (K-042).

### Varsayımlar

- `KNT-V-11` Talep eden risk düzeyini doğru beyan eder. Geçersizse: düşük beyan edilen istisna risk kaydı ve telafi edici önlem olmadan onaylanabilir.
- `KNT-V-12` Kurumda talep eden ve sahip dışında en az bir Yönetici vardır. Geçersizse: istisna onaylanamaz.

### İstisnalar ve hata durumları

Talep ve düzenleme aşamasındaki ret iletileri: "Karar verilmiş istisna değiştirilemez; yeni talep veya yenileme açın." "İstisna tek bir gereksinim için açılır…" "İstisnanın neden sapma olduğunu seçin…" "İstisna konusu … seçilmedi." "İstisna en çok N gün olabilir; daha uzun ihtiyaç yenileme talebiyle yeniden onaylanır." "Yüksek ve kritik istisnada telafi edici kontrol zorunlu." "Bağlanacak risk kaydını seçin." "Yüksek ve kritik istisna risk kaydıyla izlenir…"

Karar aşamasındaki ret iletileri: "İstisnayı Yönetici onaylar." "İstisna karar beklemiyor." "Talep eden veya istisna sahibi onaylayamaz (dört göz)." "Karar gerekçesi gerekli." "Bitiş tarihi geçmiş istisna onaylanamaz; tarihleri düzeltin." "Risk modülü kapalı; …"

Yenileme aşamasındaki ret iletileri: "Bu istisna için açık bir yenileme talebi zaten var." "Yenileme aynı gereksinim için açılır…" "İstisna en çok N kez yenilenebilir; kalıcı çözüm veya politika değişikliği gerekir."

Kapanış teyidindeki ret iletileri: "Kapanışı istisna sahibi veya Yönetici teyit eder." "Yalnızca süresi dolmuş istisnanın kapanışı teyit edilir." "Kapanış zaten teyit edildi." "Açık yenileme talebi var; kapanış teyidi gerekmez." "Gereksinimin nasıl yeniden uygulandığını yazın (en az 10 karakter)."

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Politika İstisnaları (`tdr_policy_exceptions`) | Süreli ve onaylı sapma | `subject_type`, `control_id` / `obligation_id` / `document_id`, `scope`, `justification`, `risk_level`, `risk_link`, `risk_id`, `compensating_controls`, `compensating_control_id`, `owner`, `org_unit_id`, `start_date`, `end_date`, `renewal_of`, `status`, `requested_by`, `approver`, `decided_at`, `decision_note`, `closed_at`, `closure_confirmed_by`, `closure_confirmed_at`, `closure_note`, `followup_task_id` (K-067; salt okunur) | Kararla değişmez hale gelir (iş kuralı; tetikleyici yok) / IST (yıllık) |

### Kontroller, izlenebilirlik ve raporlama

- **Dört göz.** Talep eden ve istisna sahibi onaylayamaz. Yalnızca Yönetici karar verir.
- **İzleme şeridi.** Liste üstünde "Onay bekliyor", "Geçerli", "Yakında bitiyor", "Yüksek / kritik", "Risk kaydı yok", "Telafi kontrolü başarısız" ve "Yenilenmiş" sayıları gösterilir.
- **İzlenecek istisnalar.** Bu liste üç gerekçeyi bir arada gösterir: telafi edici kontrolün son test sonucu başarısız; bağlı risk iştah üstünde; bitiş yaklaşıyor.
- **İstisna kartı.** Kart şunları hesaplar: konunun bağlı kayıtlarını; risk iştahı karşılaştırmasını; telafi edici kontrolün son sonucunu; yenileme zincirini.
- **Bildirimler.** `exception.requested` ve `exception.expiring` olayları kullanılır.
- **İşlerim ve takvim.** İşlerim'de onay bekleyen istisnalar Yöneticiye, kapanış teyidi bekleyen istisnalar sahibine (**Kapanış teyidimi bekleyen istisnalar**, günlük özette de) listelenir. GRC Takviminde bitiş tarihi `exception_end` türüyle görünür.
- **Sağlık kontrolü.** "Süresi geçmiş, yenilenmemiş ve kapanışı teyit edilmemiş politika istisnaları" (`exceptions_expired_open`, orta) maddesini taşır; madde istisna "Süresi doldu" olunca boşalmaz (K-067).

### Diğer süreçlerle bağ ve entegrasyon

Onayda açılan veya bağlanan risk ve risk kaydındaki "İstisnalar" sekmesi (bkz. Bölüm 04). Konu kontrol (5.2), yükümlülük (5.5) veya doküman (bkz. Bölüm 08) olur. Telafi edici kontrolün test sonucu 5.4'ten gelir.

### Açık noktalar ve öneriler

- `KNT-AN-27` **[Çelişki]** Kılavuz 22, "Onay bekliyor" durumundaki istisnayı yalnızca talep eden veya sahibin düzenleyebileceğini söyler. Kod, istisna yazma yetkili her rolün düzenlemesine izin verir; Birim Kullanıcısı için birim kapsamı uygulanır. Öneri: düzenlemeyi talep eden, sahip ve Yöneticiyle sınırlayın. **Giderildi (2026-12-08):** "Onay bekliyor" istisnayı yalnızca talep eden, istisna sahibi veya Yönetici düzenler; diğer yazma yetkilileri 403 alır ve ekran **Düzenle** düğmesini göstermez (KNT-İK-60a, K-060 md. 18). Test: `tests/test_bolum01_05_celiski.py` (IstisnaDuzenleme).
- `KNT-AN-28` **[Risk]** Risk düzeyi talep edenin beyanıdır. Bağlı riskin değerlendirilmiş düzeyiyle karşılaştırılmaz; yalnızca iştah karşılaştırması izleme listesinde görünür. Öneri: bağlı riskin düzeyi beyan edilenden yüksekse onayda uyarı verin. **Giderildi (2026-12-07):** Bağlı riskin değerlendirilmiş düzeyi beyan edilen düzeyden yüksekse (K-054) istisna ekranı uyarı gösterir, izleme listesi ("Bağlı risk beyandan yüksek düzeyde") ve özet (`level_gap`) bunu sayar. **Onayla** farkın açıkça kabul edilmesini ister (`accept_level_gap`); kabul edilmeden onay 409 ile reddedilir. Kabul, karar kaydıyla birlikte denetim izine yazılır. Ret için kabul gerekmez. Test: `tests/test_bolum05_kontrol.py` (DuzeyFarki).
- `KNT-AN-29` **[Eksik]** "Süresi geçmiş ama kapanmamış" sağlık maddesi günlük iş çalıştığında boşalır. Süresi dolan istisnanın konusu yeniden uygulanıyor mu sorusu takip edilmez. Öneri: süresi dolan ve yenilenmeyen istisnalar için konu kontrolün bir sonraki testini veya görevini zorunlu kılın ya da sahibe kapanış teyidi görevi açın. **Giderildi (2026-12-09):** Süresi dolan ve yenilenmeyen istisna, sahibi **Kapanışı teyit et** ile gereksinimin nasıl yeniden uygulandığını yazana kadar İşlerim'de ve sağlık kontrolünde kalır. Konu görev üreten manuel bir kontrolse süre dolunca olaya bağlı kontrol görevi açılır (`exceptions.expiry_followup`) (K-067 md. 12).
- `KNT-AN-30` **[Eksik]** Onaylı istisna yükümlülük durumunu (5.5), uygulanabilirlik bildirimini ve izlenebilirliği (5.10) değiştirmez; yalnızca kartta listelenir. Öneri: istisnalı kontrolleri panoda ve izlenebilirlikte ayrı işaretleyin. **Giderildi (2026-12-09):** Geçerli istisnası olan kontrol Uyum Panosunda ve izlenebilirlikte mor **İstisnalı** etiketiyle işaretlenir; yükümlülük durumu "İstisnalı" olur. Uygulanabilirlik bildiriminin "İstisnalar" sütunu zaten vardı (K-067 md. 8, 11, 13).

## 5.7 Okundu beyanı kampanyaları

**Amaç.** Yayımlanmış bir politika veya prosedürün hedef kitlece okunduğunu ve uyulacağını kişi bazında beyanla kayıt altına almak. Sonucu kanıt olarak dokümana eşli kontrollere bağlamak.

**Kapsam.** Dahil: Okundu Beyanı Kampanyaları (`tdr_attestation_campaigns`), hedef kitle, beyan kaydı (`tdr_attestations`), kapanış ve kanıt. Hariç: doküman yaşam döngüsü ve korumalı dokümana erişim (bkz. Bölüm 08).

**Dayanak.** ISO/IEC 27001 md. 7.3 Farkındalık. ISO 9001 md. 7.5.3 Dokümante edilmiş bilginin kontrolü. K-026, K-067.

**Tetikleyiciler.** Politikanın yeni revizyonunun yayımlanması; dönemsel farkındalık programı; denetim kanıtı ihtiyacı.

**Girdiler / çıktılar.** Girdi: yayımlanmış doküman ve revizyonu, beyan metni, hedef kitle, son tarih. Çıktı: kampanya (OKB-), kişi başı beyan kaydı, CSV sonuç kanıtı.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Kampanyayı hazırlar, hedef birimleri seçer, başlatır ve kapatır. | Kampanya yazma yalnızca Yöneticide |
| Denetçi | Kampanyayı ve tüm beyanları görür. | Okuma; tüm beyan satırlarını görür |
| Tüm etkin kullanıcılar (hedef kitlede) | Kendi beyanını verir. | Yalnızca kendi beyan satırını görür ve verir |
| Doküman sahibi (kayıt düzeyi) | Bu süreçte sistemsel görevi yoktur. | Sistem rolü değildir |

### Süreç akışı

```mermaid
flowchart TD
  A["Yönetici: doküman, beyan metni, hedef kitle ve son tarihle taslak açar"] --> B{"Sistem: doküman yayımlanmış mı?"}
  B -- "Hayır" --> C["Sistem: reddeder"]
  B -- "Evet" --> D["Yönetici: Hedef birimler ve Başlat"]
  D --> E["Sistem: etkin kullanıcılara beyan satırı açar, revizyonu dondurur, bildirir"]
  E --> F["Kullanıcı: politikayı açar ve Beyan ver"]
  F --> G["Yönetici: Kapat ve kanıt üret"]
  G --> H["Sistem: CSV sonucu kanıt kaydeder, dokümana eşli kontrollere bağlar"]
  E --> R["Sistem: son tarihten önce hatırlatır; geçince kişiye, birim yöneticisine ve açana bildirir"]
  R --> S["Sistem: son tarihten N gün sonra kendiliğinden kapatır"]
  S --> H
  E --> T["Yönetici: Yeni katılanları ekle"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Yönetici | Kampanya açar: başlık, doküman, beyan metni, hedef kitle ("Tüm kullanıcılar" veya "Seçilen birimler"), son tarih. | Dokümanın yayımlanmış veya yürürlükte olmasını denetler. OKB kodunu verir. |
| 2 | Yönetici | **Hedef birimler** ile birimleri seçer. | Birimler yalnızca taslakta değişir. |
| 3 | Yönetici | **Başlat** der. | Hedef kitledeki etkin kullanıcılar için "bekliyor" satırları açar. Dokümanın güncel revizyonunu satıra yazar. `attestation.assigned` bildirimi gönderir. |
| 4 | Kullanıcı | İşlerim veya bildirimden açar. Politikayı okur, onay kutusunu işaretleyip **Beyan ver** der. | Yalnızca kişinin kendisi, açık kampanyada ve bir kez beyan verebilir. Beyan zamanını yazar. |
| 5 | Yönetici | **Kapat ve kanıt üret** der. | Kullanıcı, ad, durum, beyan zamanı ve doküman revizyonunu içeren CSV dosyasını sistem kaynaklı kanıt olarak kaydeder. Kanıtı dokümana eşli kontrollere bağlar. Kampanyayı kapatır. |
| 6 | Yönetici | Açık kampanyada **Yeni katılanları ekle** der. | Başlatmadan sonra işe başlayan veya hedef birime katılan etkin kullanıcılar için satır açar, revizyonu yazar, `attestation.assigned` gönderir; eklenecek kişi yoksa reddeder. Denetim izine `ADD_MEMBERS` yazar (K-067). |
| 7 | Sistem | Günlük hatırlatma işi çalışır. | Son tarihten `attestation.reminder_days` gün önce bekleyenlere bir kez hatırlatır. Son tarih geçince kişiye, birim yöneticisine ve kampanyayı açana bir kez `attestation.overdue` gönderir. Son tarih + `attestation.auto_close_days` gün sonra kampanyayı kapatır ve sonuç dosyasını kanıt yapar (K-067). |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> open: Başlat
  open --> closed: Kapat ve kanıt üret
  closed --> [*]
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Taslak | Hazırlanıyor | Yönetici | Tüm alanlar ve birimler değişir |
| Açık | Beyan toplanıyor | Yönetici (Başlat) | Hedef kitlede etkin kullanıcı olmalı. Yalnızca son tarih değişir; yeni katılanlar eklenebilir. |
| Kapandı | Sonuç kanıta dönüştü | Yönetici veya sistem (kendiliğinden kapanış) | Beyan verilemez |

Beyan satırının durumu "Bekliyor" veya "Okudu, kabul etti"dir.

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| KNT-İK-72 | Yalnızca yayımlanmış doküman için okundu beyanı istenir. | Sistem engeller |
| KNT-İK-73 | Başlamış kampanyada yalnızca son tarih değişir. Hedef birimler yalnızca taslakta değişir. | Sistem engeller |
| KNT-İK-74 | Hedef kitle başlatma anındaki etkin kullanıcılardır. Sonradan işe başlayan veya hedef birime katılan kullanıcıyı Yönetici açık kampanyaya **Yeni katılanları ekle** ile ekler (K-067). | Sistem otomatik yapar; ekleme elle |
| KNT-İK-75 | Beyanı yalnızca kişinin kendisi, açık kampanyada, bir kez ve onay kutusunu işaretleyerek verir. | Sistem engeller |
| KNT-İK-76 | Beyan satırı başlatma anındaki doküman revizyonunu taşır. | Sistem otomatik yapar |
| KNT-İK-77 | Yönetici ve Denetçi dışındaki kullanıcı yalnızca kendi beyan satırını görür. | Sistem engeller |
| KNT-İK-78 | Kapanışta sonuç dosyası kanıt olur ve dokümana eşli kontrollere bağlanır. | Sistem otomatik yapar |
| KNT-İK-79 | Son tarihten önce hatırlatma, son tarih geçince kişiye, birim yöneticisine ve açana gecikme bildirimi gider; kampanya son tarihten belirli gün sonra kendiliğinden kapanır (K-067). | Politika parametresi (`attestation.reminder_days`, 3 gün, 0–60; `attestation.auto_close_days`, 30 gün, 0–365, 0 kapatmaz) |
| KNT-İK-79a | Doküman kampanyadan sonra yeni revizyona geçtiyse kampanya ekranı uyarır; son kampanyası eski revizyonda kalan politika sağlık kontrolünde görünür. Eski beyanlar silinmez; yeni kampanya önerilir (K-067). | Sistem otomatik yapar (uyarı) |

### Kabuller

- `KNT-KB-21` Beyan kişiseldir; başkası adına beyan verilemez. Sonuç dosyası kanıt olarak kontrole bağlanır (K-026).

### Varsayımlar

- `KNT-V-13` Kullanıcı beyan vermeden önce dokümanı açıp okur. Geçersizse: beyan okumayı kanıtlamaz; sistem dokümanın açıldığını beyanla ilişkilendirmez.

### İstisnalar ve hata durumları

Ret iletileri: "Yalnızca yayımlanmış doküman için okundu beyanı istenir." "Başlamış kampanyada yalnızca son tarih değiştirilebilir." "Hedef kitlede etkin kullanıcı yok." "Beyanı yalnızca kişinin kendisi verir." "Kampanya açık değil." "Beyan zaten verildi." "Beyan onayı gerekli." "Yalnızca açık kampanyaya kişi eklenir." "Kampanyaya eklenecek yeni kişi yok; hedef kitledeki herkes listede."

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Okundu Beyanı Kampanyaları (`tdr_attestation_campaigns`) | Kampanya | `document_id`, `revision`, `statement`, `audience`, `due_date`, `status`, `launched_at`, `closed_at`, `evidence_id` | Başladıktan sonra yalnızca son tarih değişir / OKB |
| Okundu Beyanları (`tdr_attestations`) | Kişi başı beyan; (kampanya, kullanıcı) tekil | `campaign_id`, `username`, `display_name`, `status`, `acknowledged_at`, `revision` | Veritabanı düzeyinde değiştirilemez işaretli değil; genel API'den yalnızca Yönetici yazar |
| Kampanya–birim bağı | Hedef birimler | iki yabancı anahtar | Yalnızca taslakta |

### Kontroller, izlenebilirlik ve raporlama

Kampanya kartı hedef kişi, beyan veren, oran ve son tarihi gösterir. Kullanıcı tarafında: İşlerim ve günlük özet e-postası bekleyen beyanları listeler; GRC Takvimi son tarihi `attestation` türüyle gösterir; kişinin kendi beyanlarını döndüren ayrı bir uç nokta (`/my/attestations`) vardır. Başlatma, beyan, yeni katılan ekleme ve kapanış denetim izine yazılır. Sonuç CSV dosyası değiştirilemez kanıt sürümü olarak saklanır (bkz. Bölüm 06). Kampanya kartı yeni katılan sayısını ve revizyon uyarısını gösterir. Sağlık kontrolü "Okundu beyanı eski revizyonda kalan politikalar" (`attestations_outdated`, düşük) maddesini taşır. Bildirim olayları `attestation.assigned` ve `attestation.overdue` (K-067).

### Diğer süreçlerle bağ ve entegrasyon

Kampanyaya dahil edilen kişi, korumalı gizlilik düzeyindeki dokümanın dosyasını açabilir (bkz. Bölüm 08). Sonuç kanıtı dokümana eşli kontrollerin kanıtı olur. Denetçi bu kanıtı test sonucunda kullanabilir (5.4).

### Açık noktalar ve öneriler

- `KNT-AN-31` **[Eksik]** Son tarih yaklaşınca veya geçince beyan vermeyenlere hatırlatma ve yöneticilerine üst bildirim gitmez. Kampanya kendiliğinden kapanmaz. Öneri: son tarih hatırlatması ve gecikme üst bildirimi ekleyin. Son tarih + N gün sonra otomatik kapanışı politika parametresine bağlayın. **Giderildi (2026-12-09):** Son tarihten `attestation.reminder_days` gün önce hatırlatma, son tarih geçince kişiye, birim yöneticisine ve kampanyayı açana gecikme bildirimi gider. Kampanya son tarihten `attestation.auto_close_days` gün sonra kendiliğinden kapanır ve sonuç kanıt olur (K-067 md. 14).
- `KNT-AN-32` **[Eksik]** Kampanya başladıktan sonra işe başlayan veya birime katılan kullanıcı kapsama girmez. Doküman yeni revizyona geçince eski beyanlar geçersiz sayılmaz. Öneri: açık kampanyaya "yeni katılanları ekle" işlemi ekleyin. Revizyon yayımlandığında yeni kampanya öneren uyarı gösterin. **Giderildi (2026-12-09):** Açık kampanyada **Yeni katılanları ekle** sonradan işe başlayan veya hedef birime katılan kişileri ekler. Doküman yeni revizyona geçtiyse kampanya ekranı uyarır ve sağlık kontrolü eski revizyonda kalan politikaları listeler (K-067 md. 14).
- `KNT-AN-33` **[Çelişki]** Kılavuz 22 hedef birimlerin seçildiğini anlatır. Kod "Tüm kullanıcılar" kitlesini de destekler. Öneri: kılavuz güncellensin. **Giderildi (2026-12-08):** Kılavuz okundu beyanı kampanyasında hedef birimlerin yanında "Tüm kullanıcılar" kitlesini de anlatır (K-060 md. 20). Metin düzeltmesi; davranış değişmedi.

## 5.8 Uygulama erişim gözden geçirmesi

**Amaç.** Platform dışındaki sistemlerin (ERP, dizin hizmeti, veritabanı vb.) hesap–yetki listelerini dönemsel olarak gözden geçirtmek. Her erişim için "kalsın / kaldırılsın / değiştirilsin" kararını kayda almak. Sonucu kanıt olarak kontrole bağlamak (K-027).

**Kapsam.** Dahil: Erişim Gözden Geçirmeleri (`tdr_access_reviews`), liste yükleme, karar, toplu "kalsın", uygulandı işareti, tamamlanma ve kanıt. Hariç: platformun kendi kullanıcıları (5.9); ServiceNow görev aktarımı (bkz. Bölüm 01).

**Dayanak.** ISO/IEC 27001 Ek A md. 5.18 Erişim hakları. K-027, K-042, K-067.

**Tetikleyiciler.** Kontrolün sıklığı veya denetim talebi. Gözden geçirmeyi Yönetici veya Denetçi elle açar; sistem kendiliğinden açmaz.

**Girdiler / çıktılar.** Girdi: sistemin dışa aktardığı hesap–yetki listesi (CSV/XLSX: hesap, kişi, yetki, son giriş) veya JSON satırları; gözden geçiren, son tarih, kontrol. Çıktı: kalem başına karar ve açıklama, uygulandı işareti, gizli sınıfta CSV sonuç kanıtı (ERG-).

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Denetçi | Gözden geçirmeyi açar, listeyi yükler, başlatır, uygulandı işaretler. Yönetici gözden geçiren yerine karar verebilir ve tamamlayabilir. | Gözden geçirme yazma (Yönetici ve Denetçi) |
| Tedarikçi Yöneticisi, Birim Kullanıcısı, Görüntüleyici | Gözden geçiren olarak atanmışsa karar verir ve tamamlar. Değilse yalnızca görür. | Karar için yazma rolü aranmaz; atanmış olmak yeterlidir |
| Gözden geçiren (kayıt düzeyi, `reviewer`) | Kalemlere karar verir, gözden geçirmeyi tamamlar. | Sistem rolü değildir; tek kişidir. Listeden seçilen, `access_review.reviewer_roles` rollerinden etkin bir iç kullanıcı (KNT-İK-87a) |

### Süreç akışı

```mermaid
flowchart TD
  A["Yönetici veya Denetçi: taslak açar, gözden geçiren ve kontrolü seçer"] --> B["Yönetici veya Denetçi: Liste yükle"]
  B --> C["Yönetici veya Denetçi: Başlat"]
  C --> D["Sistem: gözden geçirene bildirir"]
  D --> E["Gözden geçiren: her kaleme Kalsın, Kaldır veya Değiştir der"]
  D --> R["Sistem: son tarih yaklaşınca ve geçince hatırlatır"]
  E --> F{"Bekleyen kalem kaldı mı?"}
  F -- "Evet" --> E
  F -- "Hayır" --> G["Gözden geçiren: Tamamla ve kanıt üret"]
  G --> H["Sistem: CSV kanıtı kontrole bağlar"]
  H --> I["Kararı vermeyen ikinci hat kullanıcısı: kaynak sistemde uygulanan kararı not ve kanıtla Uygulandı işaretler"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Yönetici veya Denetçi | Başlık, sistem, kontrol, şirket, gözden geçiren, son tarih, açıklama girer. | ERG kodunu verir. Gözden geçirenin `access_review.reviewer_roles` rollerinden etkin bir iç kullanıcı olmasını denetler (K-067). |
| 2 | Yönetici veya Denetçi | **Liste yükle** ile dosyayı yükler. | Yalnızca taslakta yükler. 1–20000 satır kabul eder; her satırda hesap ve yetki ister. Aynı (hesap, yetki) satırını atlar. Platform kullanıcı kaynağını reddeder. Her satırın hesap adını veya kişisini platform kullanıcısıyla eşleştirip `matched_user` alanına yazar (K-067). |
| 3 | Yönetici veya Denetçi | **Başlat** der. | Kalem yoksa reddeder. `access_review.assigned` bildirimi gönderir. |
| 4 | Gözden geçiren veya Yönetici | Kalem başına karar verir veya **Kalanlara "kalsın"** der. | Kaldırma ve değişiklik için açıklama ister. Kendi hesabına (hesap adı veya eşleşen platform kullanıcısı) karar vermeyi engeller; toplu kararda bu satırları atlar. |
| 5 | Gözden geçiren veya Yönetici | **Tamamla ve kanıt üret** der. | Bekleyen kalem varsa reddeder. Sonucu gizli sınıfta, sistem kaynaklı kanıt olarak kaydeder ve kontrole bağlar. |
| 6 | Uyum Sorumlusu veya Yönetici (kararı vermeyen) | Kaynak sistemde yapılan işlemi **Uygulandı** ile işaretler; ne yapıldığını yazar, isteğe bağlı kanıt bağlar. | Yalnızca kaldırma ve değişiklik kararında; not en az 5 karakter. Kararı veren kişi işaretleyemez (`access_review.remediation_separation`). Notu, işaretleyeni, kanıtı ve zamanı yazar (`REMEDIATE`) (K-067). |
| 7 | Sistem | Günlük hatırlatma işi çalışır. | Son tarihten `access_review.reminder_days` gün önce gözden geçirene bir kez, son tarih geçince haftada bir gözden geçirene ve açana `access_review.due` gönderir (K-067). |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> open: Başlat
  open --> completed: Tamamla ve kanıt üret
  completed --> [*]
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Taslak | Liste hazırlanıyor | Yönetici, Denetçi | Kalemler yalnızca burada yüklenir |
| Gözden geçiriliyor | Karar bekleniyor | Yönetici, Denetçi (Başlat) | Yalnızca son tarih ve açıklama değişir |
| Tamamlandı | Tüm kalemler karara bağlandı | Gözden geçiren veya Yönetici | Kanıt üretilir |

Kalem kararları: "Karar bekliyor", "Kalsın", "Kaldırılsın", "Değiştirilsin".

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| KNT-İK-80 | Kalemler yalnızca taslakta yüklenir. Platformun kendi kullanıcıları buraya yüklenmez. | Sistem engeller |
| KNT-İK-81 | (Gözden geçirme, hesap, yetki) üçlüsü tekildir. | Sistem engeller |
| KNT-İK-82 | Kararı atanan gözden geçiren veya Yönetici verir. Karar yalnızca açık gözden geçirmede verilir. | Sistem engeller |
| KNT-İK-83 | Kaldırma ve değişiklik kararı açıklama ister. | Sistem engeller |
| KNT-İK-84 | Kişi kendi hesabına karar veremez. Denetim, kalemdeki hesap adına ve hesap ya da kişinin eşleştiği platform kullanıcısına (kullanıcı adı veya tek eşleşen görünen ad) bakar (K-067). | Sistem engeller |
| KNT-İK-85 | Bekleyen kalem varken gözden geçirme tamamlanmaz. | Sistem engeller |
| KNT-İK-86 | Tamamlanınca sonuç gizli sınıfta kanıt olur ve seçilen kontrole bağlanır. | Sistem otomatik yapar |
| KNT-İK-87 | Kararın kaynak sistemde uygulanması platform dışındadır. "Uygulandı" işareti not ve isteğe bağlı kanıtla verilen beyandır; kararı veren kişi işaretleyemez (K-067). | Sistem engeller (not, ayrılık); politika parametresi (`access_review.remediation_separation`, açık) |
| KNT-İK-87a | Gözden geçiren `access_review.reviewer_roles` rollerinden etkin bir iç kullanıcıdır; dış denetçi olamaz (K-067). | Sistem engeller (politika parametresi, varsayılan bütün roller) |
| KNT-İK-87b | Son tarih hatırlatması ve gecikme bildirimi gider; son tarihi geçen gözden geçirme sağlık kontrolünde görünür (K-067). | Politika parametresi (`access_review.reminder_days`, 3 gün, 0–60) |

### Kabuller

- `KNT-KB-22` Diğer sistemlerin erişimi dışa aktarılan listeyle gözden geçirilir. Platform kararı kaynak sistemde uygulamaz. Platformun kendi hesapları ayrı süreçtedir (K-027, K-042).

### Varsayımlar

- `KNT-V-14` Yüklenen liste kaynak sistemin tam ve güncel dökümüdür. Geçersizse: eksik hesaplar gözden geçirilmeden "tamamlandı" kanıtı üretilir.
- `KNT-V-15` Gözden geçiren, listedeki hesapların sahibi değildir ve hesap adları platform kullanıcı adlarından farklı olsa da kendi hesabına karar vermez. Geçersizse: kendine onay sistemce yakalanmaz. K-067 ile eşleşen platform kullanıcısı da denetlenir; varsayım yalnızca eşleşmeyen hesap adı için sürer.

### İstisnalar ve hata durumları

Ret iletileri: "Kalemler yalnızca taslakta yüklenir." "Platform kullanıcıları Yönetim → Platform Erişim Gözden Geçirmesi ekranında gözden geçirilir." "1–20000 satır gerekli (hesap ve yetki sütunları)." "Her satırda hesap ve yetki gerekli." "Önce hesap–yetki listesini yükleyin." "Gözden geçirme zaten başlamış." "Kararı atanan gözden geçiren verir." "Gözden geçirme açık değil." "Kaldırma veya değişiklik için açıklama gerekli." "Kendi erişiminiz hakkında karar veremezsiniz." "Gözden geçirmeyi atanan kişi tamamlar." "N satırda karar bekleniyor." "Yalnızca kaldırma/değişiklik kararı uygulanır." "Başlamış gözden geçirmede yalnızca son tarih ve açıklama değişir." "Gözden geçiren: «…» bu işe atanamaz. Etkin bir iç kullanıcı ve şu rollerden biri …" "Bu kararın uygulandığı zaten işaretlendi." "Kararı veren kişi uygulandığını işaretleyemez; uygulamayı başka bir ikinci hat kullanıcısı teyit eder." "Hedef sistemde ne yapıldığını yazın (ör. talep numarası, kaldırılan rol)."

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Erişim Gözden Geçirmeleri (`tdr_access_reviews`) | Kampanya | `system`, `control_id`, `company_id`, `reviewer`, `due_date`, `status`, `source`, `instructions`, `launched_at`, `completed_at`, `evidence_id` | Başladıktan sonra yalnızca son tarih ve açıklama / ERG (yıllık) |
| Erişim Gözden Geçirme Kalemleri (`tdr_access_review_items`) | Hesap–yetki satırı ve kararı | `account`, `person`, `entitlement`, `last_login`, `decision`, `comment`, `decided_by`, `decided_at`, `remediated`, `remediated_at`, `remediated_by`, `remediation_note`, `remediation_evidence_id`, `matched_user` (K-067) | Karar açık gözden geçirmede değişebilir |

### Kontroller, izlenebilirlik ve raporlama

Gözden geçirme kartı erişim, bekleyen, kalsın, kaldır/değiştir sayılarını ve uygulanmamış kaldırma/değişiklik uyarısını gösterir. İşlerim ve günlük özet e-postası atanan gözden geçirmeleri listeler. GRC Takvimi son tarihi `access_review` türüyle gösterir. Kararlar, tamamlanma ve uygulandı işareti denetim izine yazılır. Sonuç CSV dosyası (uygulama notu sütunuyla) kanıt sürümü olarak saklanır. Sağlık kontrolü "Son tarihi geçmiş erişim gözden geçirmeleri" (`access_reviews_overdue`, yüksek) maddesini taşır. Bildirim olayları `access_review.assigned` ve `access_review.due` (K-067).

### Diğer süreçlerle bağ ve entegrasyon

Sonuç kanıtı seçilen kontrole bağlanır; denetçi testte kullanır (5.4, bkz. Bölüm 06). ServiceNow'a görev aktarımı Bölüm 01'dedir.

### Açık noktalar ve öneriler

- `KNT-AN-34` **[Çelişki]** Kılavuz 22 "gözden geçirenler" der ve yalnızca kaldırma için gerekçe istendiğini söyler. Kodda tek gözden geçiren vardır; değişiklik kararı da açıklama ister. Öneri: kılavuz düzeltilsin. Büyük listeler için kalem bazında gözden geçiren (ör. kişinin yöneticisi) atanması değerlendirilsin. **Giderildi (2026-12-08):** Kılavuz tek gözden geçireni ve değişiklik kararında da açıklama istendiğini anlatır. Kalem bazında gözden geçiren eklenmedi; kılavuz büyük listelerin birden çok kampanyaya bölünmesini önerir (K-060 md. 20). Metin düzeltmesi; davranış değişmedi.
- `KNT-AN-35` **[Eksik]** Gözden geçiren serbest metindir. Var olma, etkinlik ve rol denetimi yoktur. Kendi hesabı denetimi yalnızca hesap adı eşitliğine dayanır. Öneri: gözden geçireni kullanıcı seçicisine bağlayın. Kalemde "kişi" alanını kullanıcıyla eşleştirip kendine karar yasağını buna göre uygulayın. **Giderildi (2026-12-09):** Gözden geçiren listeden seçilir ve `access_review.reviewer_roles` rollerinden etkin bir iç kullanıcı olmalıdır. Kalemdeki hesap veya kişi platform kullanıcısıyla eşleştirilir (`matched_user`); kendine karar yasağı eşleşen kullanıcıya da uygulanır (K-067 md. 15).
- `KNT-AN-36` **[Eksik]** Son tarih yaklaşınca veya geçince hatırlatma gitmez; tamamlanmamış gözden geçirme sağlık kontrolünde görünmez. "Uygulandı" işareti kanıt veya not istemez ve kararı veren kişi tarafından da işaretlenebilir. Öneri: son tarih hatırlatması ve sağlık maddesi ekleyin; uygulandı işaretinde not ve isteğe bağlı kanıt isteyin. **Giderildi (2026-12-09):** Son tarih yaklaşınca ve geçince hatırlatma gider (`access_review.reminder_days`); son tarihi geçen gözden geçirme sağlık kontrolünde görünür. **Uygulandı** not ve isteğe bağlı kanıt ister; kararı veren kişi işaretleyemez (`access_review.remediation_separation`) (K-067 md. 16).
- `KNT-AN-37` **[Risk]** Gözden geçirmeyi Denetçi açar ve yürütür; bu ikinci hat faaliyetidir (bkz. KNT-AN-20). **Giderildi (2026-12-07):** Erişim gözden geçirmesi kampanyasını Uyum Sorumlusu veya Yönetici açar, listeyi yükler, başlatır ve tamamlar (K-054, bkz. KNT-AN-20). Denetçi atandığı gözden geçirmede gözden geçiren olarak karar verir; kampanya yazması `roles.auditor_second_line` ile açılır. Demo verisindeki erişim gözden geçirmeleri Uyum Sorumlusu adına açılmıştır.

## 5.9 Platform erişim gözden geçirmesi

**Amaç.** Platformun kendi kullanıcı hesaplarının rol, birim, süre ve son giriş bilgisini dönemsel olarak gözden geçirmek. Riskli hesapları işaretlemek. Kararı platformda uygulayıp kanıtlamak (K-042).

**Kapsam.** Dahil: Platform Erişim Gözden Geçirmesi ekranı (Yönetim menüsü), güncel erişim listesi ve risk işaretleri, sıklık takibi, gözden geçirme, karar, uygulama, kanıt. Hariç: kullanıcı, rol ve birim yönetimi; Entra ID ile kimlik doğrulama (bkz. Bölüm 01).

**Dayanak.** ISO/IEC 27001 Ek A md. 5.18 Erişim hakları ve md. 8.2 Ayrıcalıklı erişim hakları. K-042, K-051, K-067.

**Tetikleyiciler.** Sıklık politikası (`platform_access.review_months`, `platform_access.privileged_review_months`) dolduğunda Yöneticilere bildirim. Yöneticinin **+ Gözden geçirme başlat** işlemi.

**Girdiler / çıktılar.** Girdi: kullanıcılar, yerel roller veya son Entra oturum rolü, birimler, erişim sonu, son giriş, parola durumu. Çıktı: başlatma anında dondurulmuş hesap kalemleri, karar, uygulama notu, kapatılan hesaplar, CSV sonuç kanıtı ve özet (PEG-).

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Gözden geçirmeyi açar ve başlatır. Kararı uygular. Gözden geçiren yerine karar verebilir ve tamamlayabilir. | Yönetici yetkisi (`admin`) |
| Denetçi (iç) | Ekranı ve gözden geçirmeleri görür. Gözden geçiren olarak atanabilir. | Okuma; atanırsa karar ve tamamlama |
| Tedarikçi Yöneticisi, Birim Kullanıcısı, Görüntüleyici, dış denetçi | Erişimi yoktur. | Ekran ve uç noktalar reddeder |
| Gözden geçiren (kayıt düzeyi, `reviewer`) | Kalemlere karar verir, tamamlar. | Sistem rolü değildir; etkin, iç, Yönetici veya Denetçi rolünde olmalı |

### Süreç akışı

```mermaid
flowchart TD
  A["Sistem: sıklık dolunca Yöneticilere bildirir"] --> B["Yönetici: kapsam, gözden geçiren, son tarih ve kontrolle taslak oluşturur"]
  B --> C["Yönetici: Şimdi başlat"]
  C --> D["Sistem: kapsamdaki etkin hesapları işaretleriyle dondurur, gözden geçirene bildirir"]
  D --> E["Gözden geçiren: Uygun, Değiştirilsin veya Devre dışı bırakılsın der"]
  E --> F{"Karar değişiklik veya devre dışı mı?"}
  F -- "Evet" --> G["Yönetici: kararı uygular, not yazar"]
  F -- "Hayır" --> H{"Bekleyen hesap kaldı mı?"}
  G --> H
  H -- "Evet" --> E
  H -- "Hayır" --> I["Gözden geçiren: Tamamla ve kanıt üret"]
  I --> J["Sistem: CSV kanıtı ve özeti kaydeder, kontrole bağlar"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Sistem | Güncel erişim listesini ve sıklık durumunu hesaplar. | Hesap başına risk işaretlerini hesaplar (aşağıda). Kapsam başına durum: süren gözden geçirme var (`pending`), gecikti (`overdue`), vadesi geldi (`due`; hiç gözden geçirme yapılmamışsa da), güncel (`ok`). |
| 2 | Yönetici | Kapsam ("Tüm hesaplar", "Ayrıcalıklı hesaplar", "Dış denetçi ve süreli hesaplar"), gözden geçiren, son tarih, kanıtın bağlanacağı kontrol ve yönerge girer. | Gözden geçirenin etkin, iç, Yönetici veya Denetçi rolünde olmasını denetler. PEG kodunu verir. |
| 3 | Yönetici | **Şimdi başlat** veya **Oluştur ve başlat** der. | Kapsamdaki etkin hesapları rol, birim, erişim sonu, son giriş ve işaretleriyle dondurur. `platform_access.review` bildirimi gönderir. |
| 4 | Gözden geçiren veya Yönetici | Hesap başına karar verir veya işaretsiz hesapları **Uygun say** ile toplu onaylar. | Değişiklik ve devre dışı kararında açıklama ister (en çok 2000 karakter). Kendi hesabına kararı ve uygulanmış kararın değişmesini engeller. Toplu onay, ayrıcalıklı ve dış denetçi dışında bir risk işareti taşıyan hesapları ve kişinin kendi hesabını atlar. |
| 5 | Yönetici | Devre dışı kararında **Devre dışı bırak** der. Değişiklik kararını kullanıcı formunda yapar ve **Değişikliği uygulandı olarak işaretle** ile not yazar. | Kendi hesabına ilişkin kararı uygulamayı engeller. Değişiklik kararında hesabın güncel rolünü, birimini, dış denetçi işaretini, erişim sonunu ve etkinliğini başlangıç görüntüsüyle karşılaştırır; fark yoksa işareti reddeder (K-051). Devre dışı bırakmada hesabı kapatır ve açık oturumları siler. Denetim izine kullanıcı güncellemesi ve `REMEDIATE` yazar. |
| 6 | Gözden geçiren veya Yönetici | **Tamamla ve kanıt üret** der. | Bekleyen hesap varsa reddeder. GRC modülü açıksa CSV sonucu kanıt yapar ve kontrole bağlar. Özet sayıları kaydeder. |

Risk işaretleri (sıralama ağırlığı): Süresi geçmiş ama aktif (6); Rol atanmamış (4); Uzun süredir giriş yok, `platform_access.dormant_days` (4); Hiç giriş yapmadı, 14 günden eski hesap (3); Geçici parola değiştirilmedi, 7 günden uzun (3); İkinci etken yok, yerel girişte TOTP açılmamış hesap (3, K-076); Birim Kullanıcısı, birim yok (2); Erişim süresi yaklaşıyor, 30 gün (2); Ayrıcalıklı hesap: Yönetici, Tedarikçi Yöneticisi (1); Dış denetçi (1).

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
  [*] --> draft: Taslak oluştur
  draft --> open: Şimdi başlat
  open --> completed: Tamamla ve kanıt üret
  completed --> [*]
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Taslak | Hazırlanıyor | Yönetici | |
| Gözden geçiriliyor | Karar ve uygulama sürüyor | Yönetici | Kapsamda etkin hesap olmalı. Yalnızca son tarih ve yönerge değişir. |
| Tamamlandı | Tüm hesaplar karara bağlandı | Gözden geçiren veya Yönetici | Kanıt ve özet üretilir |

Kalem kararları: "Karar bekleyen", "Uygun", "Değiştirilsin", "Devre dışı bırakılsın". Uygulama ayrı işarettir.

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| KNT-İK-88 | Ekranı yalnızca Yönetici ve iç Denetçi görür. Başlatma ve uygulama Yöneticidedir. | Sistem engeller |
| KNT-İK-89 | Gözden geçiren etkin, iç, Yönetici veya Denetçi rolünde bir kullanıcı olmalıdır. | Sistem engeller |
| KNT-İK-90 | Başlatma anındaki erişim donar. Sonradan değişen rol, birim veya süre kartta "Sonradan değişti" olarak işaretlenir. | Sistem otomatik yapar |
| KNT-İK-91 | Değişiklik ve devre dışı kararı açıklama ister. Kişi kendi hesabına karar veremez. Uygulanmış karar değişmez. | Sistem engeller |
| KNT-İK-92 | Kararı Yönetici uygular. Kendi hesabına ilişkin kararı başka bir Yönetici uygular. Değişiklik kararı not ister ve hesapta değişiklik görülmeden uygulandı işaretlenemez (K-051). | Sistem engeller |
| KNT-İK-93 | Devre dışı kararı uygulanınca hesap kapanır ve oturumları silinir. | Sistem otomatik yapar |
| KNT-İK-94 | Tüm hesaplar gözden geçirme sıklığı. | Politika parametresi (`platform_access.review_months`, 6 ay, aralık 1–24, Yönetici değiştirir) |
| KNT-İK-95 | Ayrıcalıklı hesap gözden geçirme sıklığı. "Tüm hesaplar" gözden geçirmesi ayrıcalıklıyı da karşılar. Dış denetçi kapsamının sıklığı yoktur. | Politika parametresi (`platform_access.privileged_review_months`, 3 ay, aralık 1–24) |
| KNT-İK-96 | Uzun süredir giriş yapmama eşiği. | Politika parametresi (`platform_access.dormant_days`, 90 gün, aralık 1–730) |
| KNT-İK-97 | Son tarihi geçen açık gözden geçirme için gözden geçirene bir kez, vadesi gelen veya geçen sıklık için Yöneticilere ayda bir bildirim gider (günlük iş). | Sistem otomatik yapar |

### Kabuller

- `KNT-KB-23` Platform erişim gözden geçirmesi genel erişim gözden geçirmesinden ayrıdır, Yönetim altındadır ve GRC modülü kapalıyken de çalışır (`core`). Kanıt yalnızca GRC açıksa üretilir (K-042).
- `KNT-KB-24` Gözden geçirmeler hesaplara bağlı olduğundan veri taşıma dökümüne girmez; sonuç dosyası kanıt olarak taşınır (K-037, K-042).

### Varsayımlar

- `KNT-V-16` Entra modunda son oturum rolü hesabın gerçek rolünü yansıtır. Geçersizse: Entra'da rolü kaldırılmış ama giriş yapmamış hesap eski rolle görünür.

### İstisnalar ve hata durumları

Ret iletileri: "Platform erişimlerini Yönetici ve iç denetçi görür." "Gözden geçiren, Yönetici veya Denetçi rolünde etkin bir iç kullanıcı olmalı." "Seçilen kontrol bulunamadı." "Bu kapsamda gözden geçirilecek etkin hesap yok." "Gözden geçirme zaten başlamış." "Kararı atanan gözden geçiren verir." "Değişiklik veya devre dışı bırakma için ne yapılacağını yazın." "Açıklama en çok 2000 karakter." "Kendi hesabınız hakkında karar veremezsiniz." "Uygulanmış karar değiştirilemez." "Kendi hesabınıza ilişkin kararı başka bir Yönetici uygular." "Yapılan değişikliği kısaca yazın (ör. rol Görüntüleyici yapıldı)." "N hesapta karar bekleniyor."

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Platform Erişim Gözden Geçirmeleri (`tdr_platform_access_reviews`) | Gözden geçirme | `scope`, `reviewer`, `due_date`, `status`, `control_id`, `instructions`, `launched_at`, `completed_at`, `evidence_id`, `summary` | Başladıktan sonra yalnızca son tarih ve yönerge / PEG (yıllık) |
| Platform Erişim Gözden Geçirme Kalemleri (`tdr_platform_access_items`) | Dondurulmuş hesap ve karar | `user_id`, `username`, `account_kind`, `role`, `units`, `external`, `expires_on`, `last_login_at`, `flags`, `decision`, `comment`, `decided_by`, `applied`, `applied_by`, `applied_at`, `apply_note` | Uygulanan karar değişmez |

### Kontroller, izlenebilirlik ve raporlama

Görev ayrılığı: gözden geçiren kendi hesabına karar veremez. Yönetici kendi hesabına ilişkin kararı uygulayamaz. Gözden geçiren Yönetici veya Denetçi rolündedir. Ekran işaretli hesap sayısını, karar bekleyen ve uygulanacak sayılarını, sıklık durumunu ve son tamamlanan gözden geçirmeyi gösterir; güncel erişim listesi CSV olarak indirilir. İşlerim, GRC Takvimi (`platform_access`) ve günlük özet e-postası ("Platform erişim gözden geçirmeleri" bölümü, K-067) gözden geçirmeyi gösterir.

### Diğer süreçlerle bağ ve entegrasyon

Kullanıcı, rol, birim ve Entra oturum verisi Bölüm 01'dendir. Sonuç kanıtı seçilen kontrole bağlanır (5.4, bkz. Bölüm 06).

### Açık noktalar ve öneriler

- `KNT-AN-38` **[Risk]** Aynı Yönetici gözden geçirmeyi başlatabilir, gözden geçiren olabilir, karar verebilir ve kararı uygulayabilir; yalnızca kendi hesabı hariçtir. Yönetici ayrıca atanan gözden geçiren yerine karar verebilir. Öneri: gözden geçireni başlatandan farklı kişi yapın. Yönetici vekâleten kararında gerekçe isteyin. Devre dışı dışındaki kararlarda uygulayanın karar verenden farklı olmasını politika parametresine bağlayın. **Giderildi (2026-12-07):** Görev ayrılığı (K-054): gözden geçiren, gözden geçirmeyi oluşturan kişiden farklı olmalıdır ve gözden geçirmeyi başlatamaz. Yönetici atanan gözden geçiren yerine karar verirse "uygun" dahil her karar ve toplu onay gerekçe ister; kalem ve CSV kanıtı "Vekâleten" olarak işaretlenir (`decided_on_behalf`). "Değiştirilsin" kararını veren kişi o kararı uygulayamaz; kural `platform_access.apply_separation` (varsayılan açık) politikasındadır. Devre dışı bırakma riski azalttığı için kurala bağlı değildir. Test: `tests/test_bolum05_kontrol.py` (PlatformGorevAyriligi).
- `KNT-AN-39` **[Eksik]** "Değiştirilsin" kararı platformda değişikliği yapmaz. Yönetici kullanıcı formunda elle değiştirir ve not yazar. Notla gerçek değişiklik karşılaştırılmaz. Öneri: uygulandı işaretinde kullanıcının güncel rolünü ve birimini dondurulmuş değerle karşılaştırın; değişiklik yoksa uyarın. **Giderildi (2026-12-09):** "Değiştirilsin" kararı uygulandı işaretlenirken hesabın güncel rolü, birimi, dış denetçi işareti, erişim sonu ve etkinliği başlangıç görüntüsüyle karşılaştırılır; fark yoksa işaret reddedilir. Kural K-051 md. 1 ile gelmişti (PLT-AN-12); davranışı yeni bir test doğrular (K-067 md. 17).
- `KNT-AN-40` **[Eksik]** Platform erişim gözden geçirmesi günlük özet e-postasına girmez. Bildirim yalnızca başlatmada ve gecikmede gider. Öneri: özet e-postasına ekleyin. **Giderildi (2026-12-09):** Kişinin gözden geçireni olduğu açık platform erişim gözden geçirmeleri günlük özet e-postasında ayrı bölümdür (K-067 md. 17).

## 5.10 Uyum izlenebilirliği ve Uyum Panosu

**Amaç.** Standart maddesinden kontrole, kontrol hedefine, riske, yükümlülüğe ve geçerli istisnaya, dokümana ve açık bulguya uzanan zinciri tek ekranda göstermek ve boşlukları işaretlemek. Uyum durumunu kontrol ve test sonuçlarına dayalı göstergelerle özetlemek (K-043, K-015).

**Kapsam.** Dahil: İzlenebilirlik ekranı ve dışa aktarımı, Uyum Panosu, GRC genel görünümü, uyumla ilgili sağlık kontrolü maddeleri, GRC Takvimi ve İşlerim bağı. Hariç: uygulanabilirlik bildirimi (SoA) ve denetim raporu (bkz. Bölüm 06); ortak pano altyapısı (bkz. Bölüm 01).

**Dayanak.** ISO/IEC 27001 md. 9.1 İzleme, ölçme, analiz ve değerlendirme; md. 9.3 Yönetimin gözden geçirmesi. K-015, K-043, K-067.

**Tetikleyiciler.** Kullanıcının ekranı açması; yönetim gözden geçirmesi; denetim hazırlığı; **Otomatik kontrolleri çalıştır** işlemi.

**Girdiler / çıktılar.** Girdi: 5.1–5.9 kayıtları, bulgu ve DÖF (bkz. Bölüm 06), riskler (bkz. Bölüm 04), dokümanlar (bkz. Bölüm 08). Çıktı: hesaplanmış zincir ve boşluklar, göstergeler, CSV/XLSX dışa aktarım. Tek kalıcı kayıt aylık gösterge görüntüsüdür (`tdr_compliance_snapshots`, K-067).

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Tüm iç roller | İzlenebilirliği ve panoyu görür. Risk okuma yetkisi olmayan kullanıcıda risk halkası gizlenir. | Madde ve kontrol okuma |
| Yönetici, Denetçi | Panodan otomatik kontrolleri çalıştırır. | Test sonucu yazma (5.4) |
| Dış denetçi | Varsayılan olarak izlenebilirlik ve panoyu göremez. Kurum `external.compliance_view` politikasını açarsa yalnızca atandığı denetimlerle süzülmüş izlenebilirliği ve denetim bazlı panoyu görür (K-067). | Politikaya bağlı salt okuma; kurum geneli özet kapalı |
| MCP ve toplayıcı anahtarı | Dışa aktarım yapamaz. | Dışa aktarım insan oturumu ister |

### Süreç akışı

```mermaid
flowchart TD
  A["Kullanıcı: İzlenebilirlik ekranında standart seçer"] --> B["Sistem: son düzey maddeleri belge sırasıyla listeler"]
  B --> C["Sistem: madde başına kontrol, son sonuç, hedef, risk, yükümlülük, geçerli istisna, doküman ve açık bulgu zincirini kurar"]
  C --> D{"Sistem: uygulanabilir maddede boşluk var mı?"}
  D -- "Evet" --> E["Sistem: boşluğu işaretler"]
  D -- "Hayır" --> F["Sistem: tam zincir gösterir"]
  E --> G["Kullanıcı: CSV veya XLSX dışa aktarır"]
  F --> G
  H["Kullanıcı: Uyum Panosunu standart, süreç veya denetimle süzer"] --> I["Sistem: göstergeleri son test sonuçlarından hesaplar"]
  J["Sistem: her ayın ilk günlük işinde gösterge görüntüsünü saklar"] --> K["Kullanıcı: panoda aylık eğilimi görür"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Kullanıcı | **İzlenebilirlik** ekranında standart seçer. | Yapısal türleri (aile, işlev, kategori) satır yapmaz. Kardeşleri konum, sonra doğal kod sırasıyla dizer. |
| 2 | Sistem | Zinciri kurar. | Risk, kontrole doğrudan veya hedef üzerinden bağlıysa gelir; bağın kaynağı yazılır. Maddeye veya kontrollerine bağlı etkin yükümlülükler ile kontrollerin ve bu yükümlülüklerin geçerli istisnaları eklenir (KNT-İK-104a). |
| 3 | Sistem | Boşlukları işaretler. | Boşluk türleri: "Kontrol yok", "Kontrol hedefi yok", "Risk bağı yok", "Test edilmemiş", "Son sonuç başarısız". Uygulanmayan madde boşluk sayılmaz. |
| 4 | Kullanıcı | Dışa aktarır. | Madde × kontrol başına bir satır yazar. Hücreleri formül enjeksiyonuna karşı korur. |
| 5 | Kullanıcı | **Uyum Panosu**nu açar, süzer. | Aday kontroller ve göstergeler aşağıdaki kurallara göre hesaplanır. Pano uyarı metnini gösterir: "Kontrol ve kanıta dayalı ön gösterge; sertifikasyon veya standart uygunluğu kararı değildir." Kontrol tablosunda son dönem icrası, geçerli istisna (**İstisnalı**) ve testi gecikmiş kontrolde istisnalı veya yapılamayan icralar gösterilir (K-067). |
| 6 | Sistem | Her ayın ilk GRC günlük işinde gösterge görüntüsü alır. | KNT-İK-104b. Pano ve genel görünüm son 13 ayın eğilimini gösterir. |
| 7 | Dış denetçi | Politika açıksa atandığı denetimi seçip izlenebilirliği veya panoyu açar. | KNT-İK-104c. Politika kapalıyken veya atama yoksa reddeder. |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| KNT-İK-98 | Panonun aday kontrolleri aktif kontrollerdir. Denetim seçilirse adaylar denetim planındaki kontrollerdir ve yalnızca o denetimin sonuçları sayılır. | Sistem otomatik yapar |
| KNT-İK-99 | **Test tamamlanma** = zamanında test edilmiş kontrol / aday kontrol; zamanında test, en son sonucu Başarılı veya Başarısız olan ve test sıklığına göre vadesi geçmemiş testtir (denetim bazlı görünümde denetimin kendi testi sayılır). **Başarı oranı** = Başarılı / (Başarılı + Başarısız), testin yaşından bağımsız. **Gösterge** = Başarılı / aday kontrol. Her kontrolün yalnızca en son sonucu sayılır; Belirsiz ve Uygulanamaz tamamlanmış sayılmaz (K-060). | Sistem otomatik yapar |
| KNT-İK-100 | **Madde kapsaması** = aktif kontrole (denetimde plan kontrolüne) eşli uygulanabilir madde / uygulanabilir madde. | Sistem otomatik yapar |
| KNT-İK-101 | **Testi geciken** "Testi gecikti" ve "Hiç test edilmedi" kontrollerini sayar. | Sistem otomatik yapar |
| KNT-İK-102 | Standart bazında tablo yalnızca kapsamdaki standartları gösterir. Değerlendirme türü denetim seçilince "Denetim bazlı test", aksi halde "Çapraz kapsam ön değerlendirmesi"dir. | Sistem otomatik yapar |
| KNT-İK-103 | Süresi dolacak kanıt uyarı penceresi. | Politika parametresi (`grc.evidence_warning_days`, 30 gün, Yönetici değiştirir) |
| KNT-İK-104 | Boşluklar yalnızca uygulanabilir son düzey maddeler için hesaplanır. Risk okuma yetkisi olmayan kullanıcıda risk halkası gizlenir ve bu durum belirtilir. | Sistem otomatik yapar |
| KNT-İK-104a | İzlenebilirlik satırı maddeye veya kontrollerine bağlı etkin yükümlülükleri ve geçerli istisnaları taşır; süzgeçte "Geçerli istisnası olan" ve "Yükümlülüğe bağlı" seçenekleri, dışa aktarımda "Yükümlülükler" ve "Geçerli istisnalar" sütunları vardır (K-067). | Sistem otomatik yapar |
| KNT-İK-104b | Gösterge görüntüsü ayda bir, kurum geneli ve kapsamdaki her standart için alınır ve değiştirilmez; (dönem, kapsam) tekildir (K-067). | Sistem otomatik yapar |
| KNT-İK-104c | Dış denetçinin uyum görünümü kurumun kararıdır. Açıkken yalnızca atandığı denetimlerin standartları, kapsam maddeleri, planlanan kontrolleri, test sonuçları ve bulguları görünür; hedef, risk, doküman, yükümlülük, istisna, birinci hat bilgisi ve kurum geneli özet görünmez (K-067). | Politika parametresi (`external.compliance_view`, kapalı, Yönetici değiştirir) |

### Kabuller

- `KNT-KB-25` Pano sertifikasyon kararı değil, kontrol ve kanıta dayalı ön göstergedir (K-015).
- `KNT-KB-26` İzlenebilirlik kalıcı kayıt tutmaz; her açılışta güncel kayıtlardan hesaplanır (K-043).

### Varsayımlar

- `KNT-V-17` Kontrol–madde, kontrol–hedef ve kontrol–risk eşlemeleri güncel tutulur. Geçersizse: madde kapsaması ve izlenebilirlik, karşılanmayan maddeyi karşılanmış gösterir.

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Hesaplanan görünümün kaynakları: Maddeler, Kontroller, eşleme tabloları, Kontrol Sonuçları, Bulgular, Kontrol Hedefleri, Risk Kaydı, Dokümanlar, Kontrol Görevleri, Yükümlülükler, Politika İstisnaları | Hesaplanan görünüm | Madde, kontrol, son sonuç, hedef, risk, doküman, açık bulgu, boşluk kodları (`no_control`, `no_objective`, `no_risk`, `untested`, `failing`) | Uygulanmaz |
| Uyum Göstergesi Geçmişi (`tdr_compliance_snapshots`) | Aylık gösterge görüntüsü | `period` (YYYY-AA), `scope` (`all` veya `standard:<id>`), `standard_id`, `metrics_json`, `created_at` | Değiştirilemez; (dönem, kapsam) tekil; genel API'de yalnızca okunur (K-067) |

### Kontroller, izlenebilirlik ve raporlama

- **Uyum Panosu.** Kartlar: **Aktif kontrol**, **Testi geciken**, **Açık bulgu**, **DÖF**, **Zamanında kontrol icrası (12 ay)**, **Süresi dolan kanıt**, **Gözden geçirilecek doküman**, **Süren denetim**, **Başarı oranı**. "Standartlara göre" tablosu (**Madde kapsaması**, **Test tamamlanma**, **Başarı**) ve dört gösterge saati. Kontrol tablosunda **Son dönem icrası** ve **İstisnalı** etiketi; **Aylık eğilim (gösterge görüntüleri)** paneli (K-067).
- **GRC Sağlık Kontrolü.** Bu bölümle ilgili maddeler: `controls_no_objective`, `controls_no_clause`, `control_tasks_overdue`, `control_tasks_review_waiting`, `controls_no_tasks`, `objectives_no_control`, `clauses_uncovered`, `obligations_no_control`, `obligations_review_overdue`, `exceptions_expired_open`, `access_reviews_overdue`, `attestations_outdated`, `high_risks_no_control`.
- **GRC Takvimi.** Türler: `control_test`, `control_task`, `exception_end`, `attestation`, `access_review`, `platform_access`, `obligation_review`.
- **İşlerim.** Sahibi olunan kontroller, görevler, onay bekleyen icralar, onay bekleyen istisnalar, erişim gözden geçirmeleri, platform erişim gözden geçirmeleri, okundu beyanları, kapanış teyidi bekleyen istisnalar ve gözden geçirilecek yükümlülükler listelenir.

### Diğer süreçlerle bağ ve entegrasyon

Bulgu ve DÖF sayıları Bölüm 06'dan, risk zinciri Bölüm 04'ten, doküman gözden geçirme sayısı Bölüm 08'den gelir. Ortak pano ve İşlerim altyapısı Bölüm 01'dedir.

### Açık noktalar ve öneriler

- `KNT-AN-41` **[Çelişki]** Kılavuz 22, **Test tamamlanma**yı "kontrollerin kaçı sıklığına göre zamanında test edilmiş" diye tanımlar. Kod testin yaşına bakmaz; yıllar önceki başarılı sonuç da tamamlanmış sayılır. Zamanlama yalnızca **Testi geciken** kartındadır. Öneri: tamamlanmayı yalnızca vadesi geçmemiş testlerle hesaplayın veya kılavuzu düzeltin. **Giderildi (2026-12-08):** **Test tamamlanma** artık zamanında test edilmiş kontrolleri sayar: en son sonucu Başarılı veya Başarısız olan ve test sıklığına göre vadesi geçmemiş test; denetim bazlı görünümde denetimin kendi testi sayılır. **Başarı oranı** testin yaşından bağımsızdır ve yanıt test edilen sayısını (`tested`) da verir (KNT-İK-99, K-060 md. 19). Test: `tests/test_bolum01_05_celiski.py` (TestTamamlanma).
- `KNT-AN-42` **[Eksik]** İzlenebilirlik zincirinde yükümlülükler ve geçerli istisnalar yoktur; yükümlülük–madde bağı kayıtlı olduğu halde görünmez. Öneri: zincire "yükümlülük" ve "istisna" sütunlarını ekleyin. **Giderildi (2026-12-09):** İzlenebilirliğe **Yükümlülük / istisna** sütunu eklendi: maddeye veya kontrollerine bağlı etkin yükümlülükler ve geçerli istisnalar. Süzgeçte "Geçerli istisnası olan" ve "Yükümlülüğe bağlı" seçenekleri, dışa aktarımda **Yükümlülükler** ve **Geçerli istisnalar** sütunları vardır (K-067 md. 13).
- `KNT-AN-43` **[Eksik]** Göstergelerin geçmişi saklanmaz; dönemler arası eğilim ve yönetim gözden geçirmesi için anlık görüntü yoktur. Öneri: aylık gösterge anlık görüntüsü kaydedin ve panoda eğilim gösterin. **Giderildi (2026-12-09):** GRC günlük işi her ayın ilk çalışmasında kurum geneli ve kapsamdaki her standart için göstergelerin değiştirilemez görüntüsünü (`tdr_compliance_snapshots`) alır. Uyum Panosu son 13 ayın eğilimini **Aylık eğilim** panelinde gösterir (K-067 md. 18).
- `KNT-AN-44` **[Karar bekliyor]** Dış denetçi izlenebilirlik ve Uyum Panosu yollarına erişemez; yalnızca denetim kayıtlarını görür. Öneri: dış denetçinin atandığı denetimle süzülmüş izlenebilirliği görüp görmeyeceğine karar verin. **Giderildi (2026-12-09):** Yeni `external.compliance_view` politikası (varsayılan kapalı) açılırsa dış denetçi izlenebilirliği ve denetim bazlı Uyum Panosunu yalnızca atandığı denetimlerin standartları, kapsam maddeleri, planlanan kontrolleri, test sonuçları ve bulgularıyla görür; hedef, risk, doküman, yükümlülük ve istisna gizlenir, kurum geneli özet kapalı kalır. Açıp açmamak kurumun kararıdır; değer Yönetim → Politika Parametreleri'nden değiştirilir (K-067 md. 19).

## 5.11 İzlenebilirlik

| Alt süreç | Kod (modül / kaynak) | Kararlar | Kılavuz |
|---|---|---|---|
| 5.1 Standart ve madde kütüphanesi, çapraz eşleme | `tedarik/modules/grc.py` (`standards`, `clauses`, `clause_links`), `grc_library.py`, `grc_trace.py` (ilişki rehberi), `tedarik/data/standards/`, `tedarik/static/grc.js` | K-015, K-023, K-033, K-043, K-067 | 22-uyum-ve-denetim, 13-denetci |
| 5.2 Kontrol hedefleri ve kontrol kütüphanesi | `grc.py` (`objectives`, `controls`, eşleme tabloları, `AUTOMATIONS`), `grc_library.py` (ortak kontrol), `insights.py` (hedef bağlamı, sağlık), `tedarik/static/app.js` (kontrol kartı) | K-015, K-038, K-043, K-067 | 22-uyum-ve-denetim |
| 5.3 Kontrol görevleri | `tedarik/modules/control_tasks.py` (`control_tasks`), `tedarik/static/controltasks.js`, `insights.py`, `notify.py` | K-038, K-067 | 22-uyum-ve-denetim |
| 5.4 Kontrol testi ve etkinlik değerlendirmesi | `grc.py` (`executions`, `record_execution`, `test_state`, otomatik kurallar), `control_tasks.py` (örneklem), `quality.py` (sistem sonucu), `app.js` (Test sonucu kaydet) | K-015, K-038, K-067 | 22-uyum-ve-denetim, 13-denetci |
| 5.5 Yükümlülük yönetimi | `tedarik/modules/compliance.py` (`obligations`), `tedarik/static/assurance.js` | K-026, K-067 | 22-uyum-ve-denetim |
| 5.6 Politika istisnası | `compliance.py` (`policy_exceptions`), `assurance.js` | K-042, K-067 | 22-uyum-ve-denetim |
| 5.7 Okundu beyanı kampanyaları | `compliance.py` (`attestation_campaigns`, `attestations`), `assurance.js` | K-026, K-040, K-067 | 22-uyum-ve-denetim |
| 5.8 Uygulama erişim gözden geçirmesi | `tedarik/modules/access_reviews.py`, `tedarik/static/ops.js` | K-027, K-042, K-067 | 22-uyum-ve-denetim |
| 5.9 Platform erişim gözden geçirmesi | `tedarik/modules/platform_access.py` (`core` modülü), `tedarik/static/admin.js`, `core.py` (politikalar) | K-042, K-037, K-051, K-067 | 22-uyum-ve-denetim |
| 5.10 Uyum izlenebilirliği ve Uyum Panosu | `grc_trace.py` (izlenebilirlik), `grc.py` (`compliance_data`, genel görünüm), `insights.py` (takvim, İşlerim, sağlık), `grc.js` | K-015, K-043, K-067 | 22-uyum-ve-denetim |
