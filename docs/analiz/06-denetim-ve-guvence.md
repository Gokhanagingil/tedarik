# 06. Denetim ve güvence

> Özet: Bu bölüm üçüncü hat güvence işlerini anlatır: denetim evreni ve risk bazlı yıllık plan, denetimin yürütülmesi (kapsam, entegre test planı, çalışma kâğıdı), kanıt talebi ve kanıt yönetimi, bulgu ve yönetim yanıtı, düzeltici faaliyet (DÖF), denetim raporu, uygulanabilirlik bildirgesi (SoA), sertifika takibi, dış denetçi erişimi ve denetim arşivi. Dayanak ISO 19011:2018 md. 5 ve 6, ISO 9001:2015 md. 9.2 ve 10.2, ISO/IEC 27001:2022 md. 6.1.3 d ile K-015, K-022, K-023, K-026 ve K-043 kararlarıdır. Kod `grc` modülündedir (`grc.py`, `assurance.py`, `grc_archive.py`, `grc_library.py`, `compliance.py`).

## 6.0 Bölüm bağlamı

- **6.1 Denetim evreni ve yıllık plan:** denetlenebilir birimleri risk sinyalleriyle sıralar; onaylı plan kalemi denetime dönüşür.
- **6.2 Denetim yürütme:** kapsam (standart, madde, süreç), entegre test planı, çalışma kâğıdı, tamamlama ve plan dondurma. Kontrol testi sonucunun kaydı ve icra örneklemesi Bölüm 05'tedir; burada yalnızca denetime bağı anlatılır.
- **6.3 Kanıt talebi ve kanıt yönetimi:** kontrol başına talep, teslim, inceleme; kanıt kaydı, değiştirilemez dosya sürümü, kısıtlı kanıt.
- **6.4 Bulgu yönetimi:** bulgunun kaynakları, önem, bulgu etkisi, yönetim yanıtı, kapanış ve risk kabulü.
- **6.5 DÖF ve takip:** düzeltici faaliyet, etkinlik doğrulaması, ServiceNow görevi.
- **6.6 Denetim raporu:** değiştirilemez sonuçlar ve canlı kayıtlardan üretilen, yazdırılabilir rapor.
- **6.7 Uygulanabilirlik bildirgesi (SoA):** madde bazında uygulanabilirlik ve türetilmiş uygulama durumu.
- **6.8 Sertifika yönetimi:** belge, geçerlilik ve gözetim tarihleri, hatırlatma.
- **6.9 Dış denetçi erişimi ve denetim arşivi:** süreli ve denetim kapsamlı salt okunur hesap; geçmiş denetim, sonuç ve kanıt araması.

**Rol ayrımı.** Bu bölümde "sistem rolü" Yönetici, Tedarikçi Yöneticisi, Birim Kullanıcısı, Denetçi ve Görüntüleyicidir (`auth.py` `ROLES`). Baş denetçi, bulgu sahibi, faaliyet sahibi, talep edilen kişi, hazırlayan ve gözden geçiren kayıt düzeyindeki görevlerdir: kayıtta kullanıcı adı veya serbest metin olarak tutulur ve kural olarak yetki vermez. Kodda iki bilinçli istisna vardır: talep edilen kişi rolünden bağımsız olarak kanıt teslim eder; bulgu sahibi rolünden bağımsız olarak yönetim yanıtı verir. "Dış denetçi" bir rol değil, hesaba konan süreli bayraktır (6.9).

```mermaid
flowchart LR
    RSK["Bölüm 04 Risk kaydı"] -->|"açık risk puanı"| P1["6.1 Denetim evreni ve yıllık plan"]
    ORG["Bölüm 02 ve 08 Tedarikçi, şirket, süreç"] --> P1
    P1 -->|"kalemden denetim"| P2["6.2 Denetim yürütme"]
    KNT["Bölüm 05 Kontrol, madde, kontrol testi"] --> P2
    P2 --> P3["6.3 Kanıt talebi ve kanıt"]
    P2 --> P4["6.4 Bulgu yönetimi"]
    KNT -->|"başarısız test, icra"| P4
    BCM["Bölüm 07 Tatbikat"] -->|"bulgu"| P4
    VY["Bölüm 09 ve 10 Veri kalitesi, KVKK boşluk analizi"] -->|"bulgu"| P4
    P4 --> P5["6.5 DÖF ve takip"]
    P5 -->|"görev"| SN["Bölüm 01 ServiceNow"]
    P2 --> P6["6.6 Denetim raporu"]
    P4 --> P6
    KNT --> P7["6.7 SoA"]
    P4 --> P7
    P2 --> P8["6.8 Sertifika"]
    P2 --> P9["6.9 Dış denetçi ve arşiv"]
    P3 --> P9
    P4 -->|"açık bulgu sayısı"| P1
```

## 6.1 Denetim evreni ve risk bazlı yıllık denetim planı

**Amaç.** Denetlenebilir birimleri (denetim evreni) risk sinyalleriyle önceliklendirmek, yıllık iç denetim planını hazırlayıp onaylatmak, plan kalemlerini denetime dönüştürmek ve plan–gerçekleşmeyi izlemek.

**Kapsam.** Dahil: Denetim Evreni, Yıllık Denetim Planları, Denetim Planı Kalemleri, öncelik puanı, plan onayı, kalemden denetim açma, "Denetim Planı" ekranı. Hariç: denetimin yürütülmesi (6.2), risk puanlarının üretimi (bkz. Bölüm 04), süreç kataloğu (bkz. Bölüm 08).

**Dayanak.** ISO 19011:2018 md. 5 Denetim programının yönetimi; ISO 9001:2015 md. 9.2.2 İç tetkik programı; K-026 (5).

**Tetikleyiciler.** Kullanıcı: "{yıl} planını oluştur", "Öncelikli birimleri ekle", "Planı onayla", "Denetim aç". Öncelik puanı her istekte yeniden hesaplanır; risk, bulgu veya tamamlanan denetim değişince sıralama kendiliğinden değişir.

**Girdiler / çıktılar.** Girdi: evren öğesinin doğal risk derecesi ve denetim sıklığı, bağlı açık risklerin puanı, açık bulgu sayısı, tamamlanmış denetimlerin bitiş tarihi. Çıktı: öncelik listesi ve gerekçesi, onaylı yıllık plan, plan kalemine bağlı "Planlandı" durumunda denetim, gerçekleşme oranı.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Evren ve plan bakımı; planın tek onaylayıcısı | Evren, plan, kalem yazar; onay ucu yalnızca Yöneticiye açık |
| Denetçi | Evren bakımı, plan taslağı, öncelikli kalem ekleme, kalemden denetim açma | Evren, plan, kalem yazar; planı onaylayamaz |
| Tedarikçi Yöneticisi, Birim Kullanıcısı, Görüntüleyici | Plan ve öncelik listesini izler | Yalnızca okuma |
| Planı hazırlayan (`created_by`, kayıt görevi) | Planı oluşturan kişi; sistem yazar | Kendi planını onaylayamaz |
| Evren sahibi (`owner`, kayıt görevi) | Denetlenebilir birimin sorumlusu (bilgi alanı) | Yetki vermez |

### Süreç akışı

```mermaid
flowchart TD
    A["Denetçi: denetlenebilir birim ekler veya günceller"] --> B["Sistem: öncelik puanını ve gerekçeyi hesaplar"]
    B --> C["Denetçi: yılın planını oluşturur"]
    C --> D["Denetçi: Öncelikli birimleri ekle"]
    D --> E{"Plan taslak mı?"}
    E -- "Hayır" --> X1["Sistem: reddeder"]
    E -- "Evet" --> F["Sistem: denetimi gelen veya eşiği geçen birimleri çeyreklere dağıtır"]
    F --> G["Yönetici: Planı onayla"]
    G --> H{"Onaylayan hazırlayan mı ya da plan boş mu?"}
    H -- "Evet" --> X2["Sistem: reddeder"]
    H -- "Hayır" --> I["Sistem: planı Onaylı yapar, onaylayanı ve zamanı yazar"]
    I --> J["Denetçi: kalemde Denetim aç"]
    J --> K["Sistem: Planlandı durumunda denetim açar, kaleme bağlar"]
    K --> L["Sistem: kalemin ilerlemesini denetim durumundan türetir"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Denetçi / Yönetici | "+ Denetlenebilir birim": ad, birim türü (Süreç, Şirket, Tedarikçi, Uygulama / sistem, Yönetim sistemi, Birim, Diğer), bağlı kayıt, doğal risk (1–5), denetim sıklığı (ay) | `DEV-` kodu üretir; öncelik listesine katar |
| 2 | Sistem | Ekran açılınca öncelik puanını hesaplar | Puanı ve gerekçeyi ("doğal risk 4/5 · 2 açık bulgu · son denetim …") listeler; "Denetim zamanı geldi" işaretler |
| 3 | Denetçi / Yönetici | "{yıl} planını oluştur" | `DPL-` kodlu taslak plan; hazırlayanı yazar |
| 4 | Denetçi / Yönetici | "Öncelikli birimleri ekle" | Yalnızca taslakta; planda olmayan, denetimi gelen veya puanı ≥ 45 birimleri, en çok 12 kalem, puan sırasıyla Q1–Q4'e eşit dağıtır; puan ve gerekçe kaleme yazılır |
| 5 | Yönetici | "Planı onayla" | Taslak, boş olmayan ve hazırlayanı başka biri olan planı Onaylı yapar |
| 6 | Denetçi / Yönetici | Onaylı planda kalemde "Denetim aç" | Denetimi açar (İK-10), kaleme bağlar, ekranı denetim çalışma alanına yönlendirir |
| 7 | Sistem | Plan–gerçekleşme | Kalem ilerlemesi: Başlamadı, Denetim açıldı, Sürüyor, Tamamlandı, Ertelendi, İptal; gerçekleşme yüzdesi |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
    state "Taslak" as draft
    state "Onaylı" as approved
    state "Kapandı" as closed
    [*] --> draft
    draft --> approved: Yönetici onaylar
    approved --> closed: durum güncellemesi
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Taslak | Kalem eklenebilir, alanlar değişir | Oluşturan | Yıl tekil |
| Onaylı | Plan yürürlükte; kalemden denetim açılır | Yönetici ("Planı onayla") | Hazırlayan onaylayamaz; boş plan onaylanmaz |
| Kapandı | Yıl kapandı | Yönetici veya Denetçi (genel güncelleme) | Kural yok |
| Kalem: Planda / Ertelendi / İptal | Kalemin plan içindeki durumu | Yönetici veya Denetçi | Ertelenen ve iptal kalemler gerçekleşme oranına girmez |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| DNT-İK-01 | Her yıl için tek plan vardır; bir birim aynı plana bir kez girer. | Sistem engeller (tekillik) |
| DNT-İK-02 | Öncelik puanı = doğal risk (8 × derece, 8–40) + bağlı en yüksek açık risk (30 × puan/25, 0–30) + açık bulgu (3 × sayı, en çok 15) + gecikme (hiç denetlenmediyse 15; değilse 15 × (geçen ay / sıklık − 0,5), 0–15). | Sistem otomatik yapar; ağırlıklar kodda sabit |
| DNT-İK-03 | Risk ve bulgu sinyali evren öğesinin süreç, şirket veya tedarikçi bağından okunur; risk puanı artık puan, yoksa doğal puandır; yalnızca "Açık" ve "Aksiyon alınıyor" riskler sayılır. | Sistem otomatik yapar |
| DNT-İK-04 | Son denetim tarihi: bağlı süreç, tedarikçi, şirket, standart veya bu birimin plan kalemi üzerinden bağlanan Tamamlandı/Kapalı denetimlerin gerçekleşen (yoksa planlanan) bitişinin en geç olanıdır. | Sistem otomatik yapar |
| DNT-İK-05 | Hiç denetlenmemiş veya geçen süre ≥ sıklık olan birim "Denetim zamanı geldi" sayılır. | Sistem uyarır / işaretler |
| DNT-İK-06 | Öncelikli kalem ekleme yalnızca taslak planda yapılır; eşik varsayılan 45, kalem sınırı varsayılan 12'dir. | Sistem engeller; eşik ve sınır istek parametresi (politika değil) |
| DNT-İK-07 | Planı yalnızca Yönetici onaylar; hazırlayan onaylayamaz; boş plan ve taslak olmayan plan onaylanmaz. | Sistem engeller (onay ucunda; bkz. DNT-AN-01) |
| DNT-İK-08 | Onaylı planda durum ve notlar dışındaki alanlar değişmez. | Sistem engeller |
| DNT-İK-09 | Bir kalemden yalnızca bir denetim açılır. | Sistem engeller |
| DNT-İK-10 | Kalemden açılan denetim: ad "{birim} denetimi — {yıl} {çeyrek}"; tedarikçi bağı varsa "Tedarikçi denetimi", değilse "İç denetim"; planlanan başlangıç çeyreğin ilk ayının 15'i, bitiş başlangıç + planlanan adam-gün (yoksa 10) + 4 gün; denetim amacı kalem gerekçesidir; süreç bağı denetlenen süreçlere kopyalanır; kapsam boş açılır. | Sistem otomatik yapar |
| DNT-İK-11 | Gerçekleşme = Tamamlandı kalem / (Ertelendi ve İptal dışındaki kalemler). | Sistem otomatik yapar |
| DNT-İK-12 | Son 12 ay içinde bitmiş veya biten (gerçekleşen bitiş, yoksa planlanan tarih) Devam ediyor, Tamamlandı ya da Kapalı bir denetimin süreçlerinde yer almayan etkin ana süreçler sağlık kontrolünde listelenir. | Sistem uyarır / işaretler |

### Kabuller

- `DNT-KB-01` Yıllık planın onayı denetim komitesi kararının sistemdeki karşılığı olarak Yönetici rolüne verilmiştir (K-026 (5)).
- `DNT-KB-02` Öncelik puanı saklanmaz, her istekte hesaplanır; kaleme eklenirken o anki puan ve gerekçe kaleme yazılır.
- `DNT-KB-03` Plan kaleminden açılan denetimin standart ve madde kapsamı denetim çalışma alanında sonradan seçilir.

### Varsayımlar

- `DNT-V-01` Doğal risk derecesi (1–5) kurum genelinde tek ölçekle verilir. Geçersizse: puanın en büyük bileşeni (8–40) birimler arasında karşılaştırılamaz, sıralama yanıltır.
- `DNT-V-02` Risk kaydındaki süreç, şirket ve tedarikçi bağları eksiksiz girilir. Geçersizse: risk bileşeni sıfır kalır, yüksek riskli birim geride sıralanır.
- `DNT-V-03` Kurumda planı hazırlayandan farklı en az bir Yönetici vardır. Geçersizse: tek Yöneticili kurumda Yöneticinin hazırladığı plan onaylanamaz; plan Denetçi tarafından hazırlanmalıdır.

### İstisnalar ve hata durumları

- "Yalnızca taslak plana kalem eklenir" — onaylı veya kapalı planda öncelikli ekleme. "Yıllık denetim planını Yönetici onaylar (denetim komitesi kararı)", "Plan taslak değil", "Planı hazırlayan onaylayamaz (dört göz)", "Boş plan onaylanamaz".
- "Onaylı planın kapsamı değiştirilemez; kalem durumlarını güncelleyin" — onaylı planda başlık, yıl, kapasite değişikliği. "Bu kalem için denetim zaten açılmış".
- Aynı yıl için ikinci plan tekillik hatasıyla reddedilir.

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Denetim Evreni (`tdr_audit_universe`) | Denetlenebilir birim | Birim türü, süreç/şirket/tedarikçi/standart/birim bağı, Sahip, Doğal risk (1–5, varsayılan 3), Denetim sıklığı (ay, varsayılan 12), Etkin | Değişebilir / `DEV-` |
| Yıllık Denetim Planları (`tdr_audit_plans`) | Yılın planı | Yıl (tekil), Başlık, Durum, Denetim kapasitesi (adam-gün), Onaylayan, Onay zamanı, Notlar, Hazırlayan | Onaydan sonra kısmen / `DPL-` |
| Denetim Planı Kalemleri (`tdr_audit_plan_items`) | Plandaki birim | Plan, Denetlenebilir birim, Çeyrek, Denetim, Durum, Öncelik puanı, Planlanan adam-gün, Gerekçe | Değişebilir / kodsuz |

### Kontroller, izlenebilirlik ve raporlama

- Denetim izi: kalem üretme (`GENERATE`, eklenen sayı), onay (`APPROVE`), kalemden denetim (`CREATE`, kalem kimliğiyle); genel kayıt işlemleri `CREATE`/`UPDATE`. Dört göz: hazırlayan ≠ onaylayan (rol ve yetki matrisinde "Denetim planını hazırlayan onaylayamaz").
- "Denetim Planı" ekranı: çeyrek panoları, kalem çipleri (ilerleme, puan, denetim kodu), şerit (Kalem, Tamamlanan, Süren, Başlamayan, Gerçekleşme), "Denetim evreni — öncelik sırası" tablosu (ilk 15). Sağlık kontrolü: "Son 12 ayda denetlenmemiş ana süreçler". GRC takvimi denetimleri planlanan tarihleriyle gösterir.

### Diğer süreçlerle bağ ve entegrasyon

- Bölüm 04 risk kaydından açık risk puanı; 6.4'ten açık bulgu sayısı; 6.2'den son denetim tarihi. Bölüm 02 tedarikçi ve şirket, Bölüm 08 süreç kayıtları evren öğesine bağlanır. Kalemden açılan denetim 6.2'ye geçer.

### Açık noktalar ve öneriler

- `DNT-AN-01` **[Risk]** Planın Durum alanı genel güncelleme ucunda yazılabilir: Denetçi kendi taslak planını genel kayıt güncellemesiyle "Onaylı" yapabilir; Yönetici ve dört göz denetimi atlanır, Onaylayan boş kalır (geçici veritabanında doğrulandı). Öneri: Durumu salt okunur yapın; geçişleri yalnızca onay ve kapatma uçlarına bağlayın. **Giderildi (2026-12-07):** Planın Durum alanı salt okunurdur; genel güncellemede gönderilirse reddedilir. Durum yalnızca **Planı onayla** (hazırlayan dışında) ve yeni **Planı kapat** (kapanış notu zorunlu) uçlarıyla değişir. Onaylı veya kapalı planda yalnızca not alanı değişir. Hazırlayan sunucuda `created_by` alanına yazılır (K-047).
- `DNT-AN-02` **[Risk]** Kalem kuralları onay ucunda değil kayıt düzeyinde eksik: onaylı plana genel uçtan kalem eklenebilir veya kalem değiştirilebilir; "Denetim aç" ucu plan durumunu ve kalem durumunu (Ertelendi, İptal) denetlemez, taslak plan kaleminden denetim açılabilir (doğrulandı). Öneri: kalem için `before_save` (plan taslak değilse yalnızca durum) ve açma ucunda "plan Onaylı ve kalem Planda" koşulu. **Giderildi (2026-12-07):** Kalem için `before_save` kuralı eklendi. Onaylı plana kalem eklenmez. Onaylı planda yalnızca kalem durumu (Planda, Ertelendi, İptal) değişir; kapalı planın kalemi değişmez. Kalem başka plana taşınamaz; denetimi açılmış kalem ertelenmez veya iptal edilmez. **Denetim aç** ucu "plan Onaylı ve kalem Planda" koşulunu arar (K-047).
- `DNT-AN-03` **[Eksik]** Denetim kapasitesi (adam-gün) planlanan adam-gün toplamıyla karşılaştırılmaz. Öneri: aşımda uyarı ve onayda gerekçe.
- `DNT-AN-04` **[Eksik]** Uygulama, Yönetim sistemi, Birim ve Diğer türündeki evren öğelerinde risk ve bulgu bileşeni hesaplanmaz (yalnızca süreç, şirket, tedarikçi bağı okunur); birim bağı son denetim hesabına da girmez. Öneri: birim için risk/bulgu sinyali, uygulama için CMDB bağı.
- `DNT-AN-05` **[Eksik]** Puan ağırlıkları, eşik (45) ve kalem sınırı (12) kodda sabittir; CLAUDE.md süreç kuralının `policies` tablosunda olmasını ister. Öneri: politika parametresine taşıyın. Doğal risk derecesi 1–5 aralığında doğrulanmıyor, yalnızca hesapta sınırlanıyor.
- `DNT-AN-06` **[Çelişki]** Denetçi kılavuzu "planı onaya gönderin … başka bir yetkili Planı onayla der" diyor; kodda onaya gönderme adımı yok, onay yalnızca Yöneticide. Öneri: kılavuzu kodla eşitleyin. **Giderildi (2026-12-08):** Kod doğru: onaya gönderme adımı yoktur, taslak planı Yönetici onaylar, planı hazırlayan onaylayamaz ve boş plan onaylanmaz. Denetçi kılavuzu bu akışı anlatır; plan ekranı Yöneticiye kendi hazırladığı planda "Planı siz hazırladınız; başka bir Yönetici onaylar (dört göz)", diğer rollere "Taslak planı Yönetici onaylar" der (K-061 md. 20).
- `DNT-AN-07` **[Eksik]** ISO 19011 md. 5'in program hedefleri, program riskleri, denetçi yetkinliği ve program gözden geçirmesi kayıt olarak tutulmaz. Öneri: plana hedef ve gözden geçirme notu, denetçi yetkinlik kaydı.

## 6.2 Denetim yürütme

**Amaç.** Denetimi kapsamıyla tanımlamak, kontrolleri bir kez test edilecek biçimde planlamak, test ve çalışma kâğıtlarıyla yürütmek, sonuç ve genel görüşle tamamlamak ve planı dondurmak.

**Kapsam.** Dahil: denetim kaydı ve kapsamı, eşzamanlı düzenleme koruması, entegre test planı ve ortak kontrol, çalışma kâğıdı ve gözden geçirmesi, tamamlama engelleri, plan dondurma, çalışma alanı sekmeleri. Hariç: test sonucunun kaydı, iç otomatik kontroller ve icra örneklemesi (bkz. Bölüm 05), kanıt (6.3), bulgu (6.4), rapor (6.6).

**Dayanak.** ISO 19011:2018 md. 6.3 Denetim faaliyetlerinin hazırlanması, md. 6.4 Denetim faaliyetlerinin yürütülmesi, md. 6.4.9 Denetim sonuçlarının belirlenmesi, md. 6.6 Denetimin tamamlanması; ISO 9001:2015 md. 9.2 İç tetkik; K-015 (denetim kuralları), K-023 (4) entegre denetim, K-026 (2) çalışma kâğıdı.

**Tetikleyiciler.** Kullanıcı ("+ Yeni" denetim formu veya plan kaleminden "Denetim aç"), "Denetimi başlat", "Tamamla", "Kapat", "İptal et"; çalışma kâğıdında "Gözden geçirmeye gönder".

**Girdiler / çıktılar.** Girdi: standart ve maddeler, kontrol–madde eşlemeleri, madde ilişkileri, süreçler, tedarikçi. Çıktı: denetim kaydı, entegre test planı, test sonuçları (Bölüm 05), çalışma kâğıtları, dondurulmuş plan, sonuç ve genel görüş.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Denetçi | Denetimi açar, kapsamı seçer, başlatır, tamamlar, kapatır, iptal eder; test eder; çalışma kâğıdı hazırlar ve gözden geçirir | Denetim ve çalışma kâğıdı yazar; denetim uçları yalnızca insan oturumuyla |
| Yönetici | Kontrolü olmayan madde grubundan ortak kontrol oluşturur | Kontrol kütüphanesi yalnızca Yöneticide |
| Tedarikçi Yöneticisi, Birim Kullanıcısı, Görüntüleyici | Çalışma alanını okur | Yalnızca okuma |
| MCP anahtarı | Otomatik kontrole denetim kimliğiyle sonuç yazabilir (bkz. Bölüm 05) | Denetim açamaz, değiştiremez |
| Baş denetçi, Denetçiler, Denetlenenler (kayıt görevi) | Denetim ekibi ve muhatapları (serbest metin) | Yetki vermez |
| Hazırlayan / Gözden geçiren (çalışma kâğıdı, kayıt görevi) | Kâğıdı oluşturan; onaylayan veya iade eden | Hazırlayan kendi kâğıdını gözden geçiremez |

### Süreç akışı

```mermaid
flowchart TD
    A["Denetçi: denetimi açar, standart, madde ve süreç seçer"] --> B["Denetçi: Denetimi başlat"]
    B --> C{"Her standardın kapsam maddesi var mı?"}
    C -- "Hayır" --> X1["Sistem: reddeder"]
    C -- "Evet" --> D["Sistem: Test planı sekmesinde kapsamı kontrol başına toplar"]
    D --> E["Denetçi: kontrolü test eder, kanıt ister"]
    D --> F["Yönetici: kontrolsüz madde grubundan ortak kontrol oluşturur"]
    E --> G["Denetçi: çalışma kâğıdı hazırlar, gözden geçirmeye gönderir"]
    G --> H["Başka denetçi: onaylar veya gerekçeyle iade eder"]
    H --> I["Denetçi: Tamamla, sonuç ve genel görüş"]
    I --> J{"Gözden geçirilmemiş kâğıt veya incelenmemiş teslim var mı?"}
    J -- "Evet" --> X2["Sistem: Denetim tamamlanamaz"]
    J -- "Hayır" --> K["Sistem: planı dondurur, denetimi Tamamlandı yapar"]
    K --> L["Denetçi: Kapat"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Denetçi / Yönetici | Denetim formu: Ad, Tür (İç denetim, Dış denetim, Belgelendirme, Tedarikçi denetimi), Denetlenen firma, Denetim amacı, Kapsam açıklaması, planlanan tarihler, Baş denetçi, Denetçiler, Denetlenenler; "Kapsam: standart maddeleri" ve "Denetlenen süreçler" seçicileri | `DNT-YYYY-` kodu; madde–standart uyumu, tarih kuralları |
| 2 | Denetçi / Yönetici | "Denetimi başlat" | Durum Devam ediyor, gerçekleşen başlangıç bugün; her standardın en az bir maddesi veya standartsız denetimde kapsam açıklaması aranır |
| 3 | Sistem | Test planı sekmesi | Kapsam maddelerini kontrol başına toplar; kapsam dışı da güvence verdiği maddeleri, güncel kanıt sayısını, denetimdeki son sonucu gösterir; kontrolü olmayan maddeleri ilişkilerine göre soru gruplarına ayırır |
| 4 | Denetçi / Yönetici | Kontrol kartında "Test et", "Kanıt iste", "Geçmiş (n)" | Test kaydı Bölüm 05 kurallarıyla; kanıt talebi 6.3; geçmiş 6.9 |
| 5 | Yönetici | "Ortak kontrol oluştur" / "{kod} kontrolüne ekle" | Yeni kontrolü gruptaki tüm maddelere eşler veya maddeleri mevcut kontrole ekler |
| 6 | Denetçi / Yönetici | "+ Çalışma kâğıdı": test amacı, test adımları, örneklem, örnek büyüklüğü, bulunan istisna, test sonucu, denetçi kanaati | `CKG-YYYY-` kodu; hazırlayanı yazar |
| 7 | Denetçi / Yönetici | "Gözden geçirmeye gönder" | Test adımları, sonuç ve kanaat dolu olmalı; durum Gözden geçirmede; diğer etkin Denetçilerden en çok beşine bildirim |
| 8 | Başka denetçi | "Onayla" veya "İade et" (gerekçe) | Gözden geçirilmiş kâğıt değişmez |
| 9 | Denetçi / Yönetici | "Tamamla": gerçekleşen bitiş, genel görüş (Etkin, Kısmen etkin, Etkin değil), denetim sonucu | Test edilmemiş planlı kontrol sayısı ve engeller uyarıda; engel varsa ret; test edilmemiş planlı kontrol varsa test edilmeme gerekçesi (en az 20 karakter) zorunlu (K-055); planı dondurur; yanıt bekleyen kanıt talepleri kendiliğinden iptal edilir |
| 10 | Denetçi / Yönetici | "Kapat" | Yalnızca Tamamlandı → Kapalı |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
    state "Planlandı" as planned
    state "Devam ediyor" as in_progress
    state "Tamamlandı" as completed
    state "Kapalı" as closed
    state "İptal" as cancelled
    [*] --> planned
    planned --> in_progress: Denetimi başlat
    in_progress --> completed: Tamamla
    completed --> closed: Kapat
    planned --> cancelled: İptal et
    in_progress --> cancelled: yalnızca API
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Planlandı | Kapsam hazırlanıyor | Oluşturan | Gerçekleşen tarih bulunamaz |
| Devam ediyor | Test ve kanıt toplanıyor | Yönetici, Denetçi | Gerçekleşen başlangıç; her standardın kapsam maddesi; gerçekleşen bitiş bulunamaz |
| Tamamlandı | Sonuç yazıldı, plan donduruldu | Yönetici, Denetçi | Gerçekleşen bitiş, sonuç, genel görüş; tamamlama engeli yok |
| Kapalı | Arşivlik | Yönetici, Denetçi | Yalnızca Tamamlandı'dan |
| İptal | Yapılmayacak | Yönetici, Denetçi | Arayüzde yalnızca Planlandı'dan, onay penceresiyle; plan bu durumda da dondurulur |
| Kâğıt: Taslak / İade edildi | Düzenlenebilir | Hazırlayan veya başka denetçi | — |
| Kâğıt: Gözden geçirmede | Gözden geçirme bekliyor | "Gözden geçirmeye gönder" | Test adımları, sonuç, kanaat dolu |
| Kâğıt: Gözden geçirildi | Kesinleşti | Hazırlayan dışındaki Yönetici/Denetçi | Değiştirilemez |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| DNT-İK-13 | Denetim adı zorunlu; tarihler YYYY-AA-GG; bitiş başlangıçtan önce olamaz; gerçekleşen bitiş için gerçekleşen başlangıç gerekir. | Sistem engeller |
| DNT-İK-14 | Durum–tarih uyumu: Planlandı'da gerçekleşen tarih yok; Devam ediyor'da gerçekleşen bitiş yok; Devam ediyor, Tamamlandı, Kapalı için gerçekleşen başlangıç; Tamamlandı ve Kapalı için gerçekleşen bitiş, denetim sonucu ve genel görüş. | Sistem engeller |
| DNT-İK-15 | Tedarikçi denetiminde denetlenen firma seçilir. | Sistem engeller |
| DNT-İK-16 | Her kapsam maddesi seçilen standartlardan birine aittir; başlamış denetimde her standardın en az bir maddesi olur; standartsız denetimde kapsam açıklaması yazılır. | Sistem engeller |
| DNT-İK-17 | Kapsam güncellemesinde standart ve madde listeleri birlikte gönderilir; kayıt sürümü (`revision`) eşleşmezse güncelleme reddedilir. | Sistem engeller |
| DNT-İK-18 | Dondurulmamış denetimin planı, kapsam maddelerine o an eşli etkin kontrollerdir; denetim Tamamlandı, Kapalı veya İptal olduğunda madde–kontrol çiftleri değiştirilemez plan olarak saklanır; bu denetimin Test planı sekmesi artık güncel eşlemeden değil dondurulmuş plandan üretilir ve ekran bunu belirtir (DNT-AN-11, K-061). | Sistem otomatik yapar |
| DNT-İK-19 | Sonuçlandırılmış denetim (Tamamlandı, Kapalı, İptal) yeniden açılamaz (yalnızca Tamamlandı → Kapalı), kapsamı ve süreçleri değişmez, yeni test sonucu almaz. | Sistem engeller |
| DNT-İK-20 | Tamamlama engelleri: gözden geçirilmemiş çalışma kâğıdı ve incelenmemiş teslim edilmiş kanıt. Test edilmemiş planlı kontrol varsa test edilmeme gerekçesi (en az 20 karakter) yazılır; gerekçe raporda "Kapsam sınırlaması" olarak görünür, tamamlandıktan sonra yalnızca gerekçeli düzeltmeyle değişir. | Politika parametresi (`audit.require_workpaper_review`, varsayılan açık; Yönetici değiştirir); kanıt engeli her zaman; gerekçe `audit.untested_requires_reason` (varsayılan açık, K-055) |
| DNT-İK-21 | Tamamlanma = (Başarılı + Başarısız) / planlanan kontrol; başarı oranı = Başarılı / (Başarılı + Başarısız); Belirsiz ve Uygulanamaz tamamlanmış sayılmaz; plan dışı testler ayrı listelenir. | Sistem otomatik yapar |
| DNT-İK-22 | Entegre test planı: her kontrol bir kez test edilir, sonucu eşlendiği tüm kapsam maddelerine sayılır; kontrolü olmayan maddeler eşdeğer, alt küme, üst küme, kesişir ilişkileriyle soru gruplarına toplanır; "Tekrar sorulmayan madde" = Σ(kontrol başına kapsam maddesi − 1) + Σ(grup maddesi − 1). | Sistem otomatik yapar (K-023 (4)) |
| DNT-İK-23 | Sonuçlanmış denetime çalışma kâğıdı eklenemez; gözden geçirilmiş kâğıt değişmez; sayılar negatif olamaz; bulunan istisna örnek büyüklüğünü aşamaz. | Sistem engeller |
| DNT-İK-24 | Gözden geçirmeye göndermek için test adımları, test sonucu ve denetçi kanaati gerekir; gözden geçiren hazırlayan olamaz; iade gerekçe ister. | Sistem engeller (K-026 (2)) |
| DNT-İK-25 | Test sonucuna örnekleme alınan icra kayıtları sonuçla dondurulur; örnek ve istisna sayısı negatif olamaz, istisna örneği aşamaz. | Sistem engeller (K-038; bkz. Bölüm 05) |
| DNT-İK-26 | Arayüz Planlandı durumundaki denetimde "Test et" sunmaz. | Prosedürel (API sınırlamaz) |

### Kabuller

- `DNT-KB-04` Tamamlanan denetimin planı dondurulur; sonraki eşleme değişiklikleri o denetimi etkilemez (K-015).
- `DNT-KB-05` Entegre denetimde kontrol birimdir: tek test, tek kanıt talebi, birden çok standardın maddesine sayılır (K-023, K-026 (1)).
- `DNT-KB-06` Denetim ekibi (baş denetçi, denetçiler, denetlenenler) serbest metindir; kullanıcı hesabına bağlanmaz.
- `DNT-KB-07` Çalışma kâğıdı hazırlayanı ilk oluşturan kişidir; başka denetçinin düzenlemesi hazırlayanı değiştirmez.

### Varsayımlar

- `DNT-V-04` Kurumda en az iki etkin Denetçi veya Yönetici vardır. Geçersizse: kâğıtlar gözden geçirilemez; politika açıkken denetim tamamlanamaz.
- `DNT-V-05` Kontrol–madde eşlemeleri ve madde ilişkileri günceldir. Geçersizse: test planı eksik kontrol içerir, soru grupları yanlış oluşur, "tekrar sorulmayan madde" yanıltır.
- `DNT-V-06` Denetimi tamamlayan, test edilmemiş planlı kontrolleri bilerek bırakır. Geçersizse: eksik kapsamla "Etkin" görüşü verilebilir (yalnızca uyarı var).

### İstisnalar ve hata durumları

- "Denetim değişmiş olabilir. Kaydı yenileyip tekrar deneyin." — eşzamanlı kapsam düzenlemesi. "Kapsam güncellemesinde standart ve madde listeleri birlikte gerekli", "Her madde seçilen standartlardan birine ait olmalı", "Her standart için en az bir kapsam maddesi seçin", "Standartsız denetimde iç kapsamı açıklayın".
- "Sonuçlandırılmış denetim tekrar açılamaz", "Sonuçlandırılmış denetimin kapsamı değiştirilemez", "Sonuçlandırılmış denetime yeni kontrol çalışması eklenemez". "Denetim tamamlanamaz: 2 çalışma kâğıdı gözden geçirilmedi; 1 teslim edilmiş kanıt incelenmedi".
- "Tamamlanan denetimde sonuç yazısı ve genel görüş gerekli", "Tedarikçi denetiminde tedarikçi seçilmeli". Çalışma kâğıdı: "Sonuçlanmış denetime çalışma kâğıdı eklenemez", "Gözden geçirilmiş çalışma kâğıdı değiştirilemez", "Gözden geçirmeye göndermeden önce test adımları, sonuç ve kanaat yazın", "Kendi hazırladığınız kâğıdı gözden geçiremezsiniz (IIA 2340)", "İade gerekçesi gerekli".
- Geri dönüş: iade edilen kâğıt düzenlenip yeniden gönderilir; yanlış test sonucu silinmez, yeni sonuç kaydedilir (Bölüm 05).

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Denetimler (`tdr_audits`) | Denetim | Tür, Denetlenen firma, Şirket, Denetim amacı, Kapsam açıklaması, planlanan/gerçekleşen tarihler, ekip, Durum, Denetim sonucu, Genel görüş, Yönetici özeti, Kayıt sürümü, Plan dondurma zamanı | Kısmen / `DNT-YYYY-` |
| Denetim standardı, maddesi, süreci (`tdr_audit_standards`, `tdr_audit_clauses`, `tdr_audit_processes`) | Kapsam | Denetim, standart / madde / süreç | Sonuçlanınca değişmez |
| Dondurulmuş denetim planı (`tdr_audit_plan`) | Tamamlamadaki madde–kontrol çiftleri | Denetim, madde, kontrol | Değişmez (tetikleyici) |
| Çalışma Kâğıtları (`tdr_workpapers`) | Test belgesi | Denetim, Kontrol, Test amacı, Test adımları, Örneklem açıklaması, Örnek büyüklüğü, Bulunan istisna, Test sonucu, Denetçi kanaati, Hazırlayan, Gözden geçiren, İnceleme notu | Gözden geçirilince değişmez / `CKG-YYYY-` |

### Kontroller, izlenebilirlik ve raporlama

- Denetim izi: denetim `CREATE`/`UPDATE` kaydı eklenen/çıkarılan standart, madde ve süreçleri ayrı tutar; kâğıt `SUBMIT`, `REVIEW` (karar, not). Görev ayrılığı: kâğıtta hazırlayan ≠ gözden geçiren. Değişmez kayıt: dondurulmuş plan, test sonuçları (Bölüm 05).
- Çalışma alanı sekmeleri: Özet (Durum, Planlanan kontrol, Tamamlanma, Başarı oranı, sonuç dağılımı), Test planı, Kanıt talepleri, Çalışma kâğıtları, Bulgular, Kanıtlar, Geçmiş. İşlerim ve günlük özet: Yönetici/Denetçi için "Gözden geçirilecek çalışma kâğıtları". Uyum Panosu: "Süren denetim". GRC takvimi: denetimler.

### Diğer süreçlerle bağ ve entegrasyon

- Bölüm 05: kontrol testi kaydı, iç otomatik kontroller, icra örneklemesi, madde ilişkileri ve ortak kontrol. 6.3 kanıt talepleri ve kanıtlar; 6.4 bulgular ("+ Bulgu" denetim, kaynak Denetim ve şirket ön dolu); 6.6 rapor; 6.9 geçmiş. Uyum göstergesi denetim seçildiğinde yalnızca dondurulmuş plana ve o denetimin sonuçlarına bakar (bkz. Bölüm 05).

### Açık noktalar ve öneriler

- `DNT-AN-08` **[Risk]** Sonuçlandırılmış denetimde yalnızca durum ve kapsam korunur; denetim sonucu, genel görüş, yönetici özeti, ad ve tarihler sonradan değiştirilebilir (doğrulandı). Öneri: Tamamlandı'dan sonra bu alanları kilitleyin; düzeltme gerekçeli ve izli ayrı işlem olsun. **Giderildi (2026-12-07):** Sonuçlandırılmış denetimde içerik alanları genel düzenlemeyle değişmez (409). Hata **Düzeltme kaydet** ile, sabit alan listesinde ve en az 20 karakterlik gerekçeyle düzeltilir; önceki ve yeni değer değiştirilemez `audit_corrections` kaydına yazılır, kartta **Düzeltmeler** sekmesinde görünür (K-048).
- `DNT-AN-09` **[Eksik]** Denetçi tarafsızlığı denetlenmez: ekip serbest metin, denetlenen süreç veya birimle çakışma aranmaz (ISO 9001 md. 9.2.2). Öneri: ekibi kullanıcıya bağlayın, süreç sahibi/birim çakışmasında uyarı.
- `DNT-AN-10` **[Risk]** Test edilmemiş planlı kontrol varken denetim tamamlanabilir; yalnızca uyarı gösterilir. Öneri: politika parametresi ("test edilmemiş kontrol için gerekçe zorunlu"). **Giderildi (2026-12-07):** Test edilmemiş planlı kontrol varken denetim ancak en az 20 karakterlik test edilmeme gerekçesiyle tamamlanır (politika `audit.untested_requires_reason`, varsayılan açık). Tamamla penceresi test edilmeyen kontrolleri listeler; gerekçe raporda "Kapsam sınırlaması" bölümünde kontrol kodlarıyla görünür, tamamlandıktan sonra yalnızca gerekçeli düzeltmeyle değişir (K-055).
- `DNT-AN-11` **[Çelişki]** Test planı sekmesi dondurulmuş planı değil güncel eşlemeyi (pasif kontroller dahil) gösterir; dondurulmuş plan yalnızca etkin kontrolleri içerir. Tamamlanmış denetimde iki görünüm ayrışabilir. Öneri: sonuçlanmış denetimde test planını dondurulmuş plandan üretin. **Giderildi (2026-12-08):** Plan zamanı kaydedilmiş denetimin Test planı sekmesi artık dondurulmuş plandan üretilir; sonradan eşlenen veya pasifleşen kontrol tamamlanmış denetimin planını değiştirmez. Ekran planın dondurulduğu zamanı gösterir (DNT-İK-18, K-061 md. 1). Test: `tests/test_bolum06_10_celiski.py` (DondurulmusPlan).
- `DNT-AN-12` **[Eksik]** Çalışma kâğıdı ile değiştirilemez test sonucu arasında bağ yoktur; kâğıttaki sonuç sonuç kaydıyla çelişebilir. Öneri: kâğıda test sonucu kimliği ve tutarlılık uyarısı.
- `DNT-AN-13` **[Risk]** Gözden geçirme bildirimi alıcıları `tdr_user_roles` içindeki Denetçilerdir; Entra modunda bu tablo kullanılmaz, bildirim alıcısız kalır. Günlük özet de rolü bu tablodan okur (bkz. Bölüm 01). Öneri: alıcıyı oturum rolü kaynağından belirleyin. **Giderildi (2026-12-07):** Rol alıcıları `auth.role_holders` ile, kullanıcının giriş rolünün kaynağından belirlenir: yerel hesapta rol tablosu, Entra hesabında son oturumun uygulama rolü. Çalışma kâğıdı, olay, yapay zekâ, kontrol görevi ve platform erişim bildirimleri bu kaynağı kullanır; devre dışı ve süresi geçmiş hesaplar alıcı olmaz (K-049).
- `DNT-AN-14` **[Eksik]** Durum geçişleri tabloyla sınırlanmaz: API'de Devam ediyor → İptal mümkün; Planlandı denetime test sonucu yazılabilir. Öneri: açık geçiş tablosu.
- `DNT-AN-15` **[Çelişki]** Denetçi kılavuzu "Kapsamı oluştur" düğmesinden söz eder; arayüzde böyle bir düğme yok, gruplama Test planı sekmesinde kendiliğinden yapılır. **Giderildi (2026-12-08):** Kod doğru: "Kapsamı oluştur" düğmesi yoktur; gruplama Test planı sekmesinde kendiliğinden yapılır. Denetçi kılavuzu düzeltildi (K-061 md. 20).

## 6.3 Kanıt talebi ve kanıt yönetimi

**Amaç.** Denetimde kontrol başına tek kanıt istemek, kanıtı kişiden toplamak ve incelemek; kanıtı değiştirilemez dosya sürümleriyle, bütünlüğü doğrulanarak ve gizliliğine göre erişimle saklamak.

**Kapsam.** Dahil: kanıt talebi (toplu ve tekil), teslim (yeni dosya veya mevcut güncel kanıt), inceleme, iptal, gecikme hatırlatması; kanıt kaydı, dosya sürümü, indirme, kanıt bağlantıları, kısıtlı kanıt görünürlüğü, geçerlilik uyarısı. Hariç: test sonucuna kanıt sürümünün dondurulması (bkz. Bölüm 05), kontrol görevlerinde kanıt (bkz. Bölüm 05), doküman dosyaları (bkz. Bölüm 08).

**Dayanak.** ISO 19011:2018 md. 6.4.7 Bilginin toplanması ve doğrulanması; K-015 (4a) dosyalar veritabanında, K-022 kısıtlı kanıt, K-026 (1) kanıt talebi.

**Tetikleyiciler.** Denetçi "Plan kontrolleri için kanıt iste" veya kontrol kartında "Kanıt iste"; kişi "Kanıtı teslim et"; zamanlanmış hatırlatma işi (geciken talep); kullanıcı veya MCP ile kanıt yükleme.

**Girdiler / çıktılar.** Girdi: denetimin planlı kontrolleri, kontrol sahibi, kontrolün eşlendiği maddeler, yöntem ve beklenen sonuç. Çıktı: `KTT-` talepleri, `KNT-` kanıtları ve sürümleri, kanıt–kontrol/denetim/madde bağları, bildirimler.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Denetçi | Talep açar, inceler (kabul/iade), iptal eder; kanıt yazar; kısıtlı kanıtı görür | Talep ve kanıt yazar |
| Tedarikçi Yöneticisi | Kanıt kaydı ve sürüm yükler | Kanıt yazar (birim sınırı yok) |
| Birim Kullanıcısı | Kendi birimi veya kendi biriminin tedarikçisi için kanıt yükler | Kanıt yazar (birim kapsamı) |
| Görüntüleyici | Kanıtları okur ve indirir (kısıtlı hariç) | Yalnızca okuma |
| MCP anahtarı | Kanıt yükler ve yeni sürüm ekler (kaynak MCP) | İndiremez |
| Talep edilen kişi (`assignee`, kayıt görevi) | Kanıtı teslim eder | Rolünden bağımsız teslim eder; kendi teslimini inceleyemez |
| Talep eden (`requested_by`) / İnceleyen (`reviewed_by`) | Talebi açan; kararı veren | Sistem yazar |
| Yükleyen (`created_by`) | Kanıtı oluşturan | Kendi kısıtlı kanıtını görür |

### Süreç akışı

```mermaid
flowchart TD
    A["Denetçi: planlı kontroller için kanıt ister, kişi ve teslim tarihi seçer"] --> B{"Kontrolün açık talebi var mı?"}
    B -- "Evet" --> S["Sistem: atlar ve bildirir"]
    B -- "Hayır" --> C["Sistem: talep açar, maddeleri metne yazar, kişiye bildirir"]
    C --> D["Talep edilen kişi: mevcut güncel kanıtı seçer veya dosya yükler"]
    D --> E["Sistem: dosyayı doğrular, sürüm ve SHA-256 yazar, kanıtı kontrol, denetim ve maddeye bağlar"]
    E --> F["Denetçi: teslimi inceler"]
    F --> G{"Karar"}
    G -- "Kabul et" --> H["Sistem: Kabul edildi, kişiye bildirir"]
    G -- "İade et" --> I["Sistem: İade edildi, gerekçeyi kişiye bildirir"]
    I --> D
    C --> J["Sistem: teslim tarihi geçince her gün hatırlatır"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Denetçi / Yönetici | "Kanıt iste": kontrolleri işaretler, kişi (varsayılan kontrol sahibi) ve teslim tarihi seçer | 1–300 kalem; açık talebi (Bekleniyor, Teslim edildi, İade edildi) olan kontrol atlanır; teslim tarihi verilmezse bugün + `evidence_request.default_days` |
| 2 | Sistem | Talep metni | "Kontrol: …", "İstenen: …" (kontrol adımları), "Beklenen: …", "Bu kanıt şu maddelerin hepsine sayılır: …"; kişiye `evidence_request.assigned` |
| 3 | Talep edilen kişi | "Kanıtı teslim et": "Mevcut güncel kanıtı kullan" (aynı kontrolün güncel, süresi geçmemiş ve görebildiği en çok 20 kanıtı) veya dosya + Gizlilik + Not | Yeni dosyada kanıt kaydı ve sürüm 1; kanıt henüz kontrole, denetime ve maddeye bağlanmaz; durum Teslim edildi; talep edene `evidence_request.reviewed` |
| 4 | Denetçi / Yönetici (talep edilen kişi dışında) | "Kabul et" veya "İade et" (gerekçe) | Durum Kabul edildi veya İade edildi; kişiye bildirim. Kabulde kanıt kontrole, denetime ve talebin maddelerine bağlanır; iade edilen kanıt bağlanmaz (DNT-AN-17, K-061) |
| 5 | Talep edilen kişi | İade sonrası yeniden teslim | Aynı talep yeniden Teslim edildi; önceki teslim edilen kanıt aday listesinde görünür ve düzeltilip yeniden gösterilebilir |
| 6 | Denetçi / Yönetici | "İptal et" (gerekçe isteğe bağlı) | Sonuçlanmamış talep İptal; gerekçe inceleme notuna |
| 7 | Sistem | Günlük hatırlatma | Bekleniyor veya İade edildi durumunda, teslim tarihi geçmiş talepler için kişiye günde bir `evidence_request.overdue` |
| 8 | Katkı verenler | Kanıtlar ekranında "Yeni kanıt", "+ Yeni sürüm", "İndir", bağlantıları "Düzenle", "Kontrol önerisi" | Bkz. İK-33–İK-39 |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
    state "Bekleniyor" as requested
    state "Teslim edildi" as submitted
    state "Kabul edildi" as accepted
    state "İade edildi" as rejected
    state "İptal" as cancelled
    [*] --> requested
    requested --> submitted: kişi teslim eder
    submitted --> accepted: denetçi kabul eder
    submitted --> rejected: denetçi iade eder
    rejected --> submitted: kişi yeniden teslim eder
    requested --> cancelled: denetçi iptal eder
    submitted --> cancelled: denetçi iptal eder
    rejected --> cancelled: denetçi iptal eder
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Bekleniyor | Kişiden kanıt bekleniyor | Sistem (açılışta) | Durum alanı API'den yazılamaz |
| Teslim edildi | İnceleme bekliyor; denetimin tamamlanmasını engeller | Talep edilen kişi, Yönetici, Denetçi | Yalnızca Bekleniyor veya İade edildi'den |
| İade edildi | Eksik; yeniden teslim beklenir | İnceleyen | Gerekçe zorunlu |
| Kabul edildi | Kesinleşti | İnceleyen | Talep bundan sonra değişmez |
| İptal | Gerek kalmadı | Yönetici, Denetçi | Kabul edilmiş veya iptal talep iptal edilmez |
| Kanıt: Güncel / Süresi dolmuş / Arşiv | Kanıtın kullanılabilirliği | Katkı verenler (elle) | Arşiv kanıta yeni sürüm eklenmez; durum kendiliğinden değişmez |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| DNT-İK-27 | Toplu talepte kontrol başına tek açık talep vardır; kontrol sahibi boş ve kişi seçilmemişse talep açılmaz. | Sistem engeller (yalnızca toplu uçta) |
| DNT-İK-28 | Kapalı veya iptal edilmiş denetime talep açılmaz; kabul edilmiş veya iptal edilmiş talep değişmez. Denetim Tamamlandı, Kapalı veya İptal olunca yanıt bekleyen talepler kendiliğinden iptal edilir, sonuçlanmış denetimin talebine teslim yapılmaz ve denetime kanıt bağı eklenip kaldırılamaz. | Sistem engeller / otomatik yapar (K-055) |
| DNT-İK-29 | Talebi yalnızca talep edilen kişi, Yönetici veya Denetçi yanıtlar; yalnızca Bekleniyor ve İade edildi durumunda. | Sistem engeller |
| DNT-İK-30 | Teslimle oluşan kanıtın birimi talebin birimidir; birim kapsamı talep ataması yerine geçer; yükleyen teslim edendir. | Sistem otomatik yapar |
| DNT-İK-31 | İncelemeyi yalnızca Yönetici veya Denetçi yapar; talep edilen kişi kendi teslimini inceleyemez; iade gerekçe ister. Kabulde kanıtın o anki son sürümü ve SHA-256 özeti talebe dondurulur; inceleme sırasında yeni sürüm yüklendiyse kabul reddedilir. | Sistem engeller / otomatik yapar (K-055) |
| DNT-İK-32 | Teslim edilmiş ama incelenmemiş talep denetimin tamamlanmasını engeller. | Sistem engeller |
| DNT-İK-33 | Dosya: güvenli ad (en çok 160 karakter), izinli uzantı (PDF, PNG, JPG, WebP, TXT, CSV, JSON, JSONL, LOG, XLSX, DOCX, PPTX, ZIP, EML, XML, MD), 1 bayt–12 MB, PDF/PNG/JPG/WebP imzası, arşivde en çok 1200 öğe ve 120 MB açılmış boyut, sıkıştırma oranı ≤ 300, Office dosyasında içerik türü bildirimi, metin dosyasında boş bayt yok. | Sistem engeller |
| DNT-İK-34 | Her yükleme yeni ve değiştirilemez sürümdür; SHA-256 sunucuda hesaplanır; içerik veritabanında saklanır; her indirmede özet yeniden doğrulanır, uyuşmazsa indirme reddedilir. | Sistem otomatik yapar / engeller (K-015 (4a)) |
| DNT-İK-35 | Gizliliği Kısıtlı kanıtın başlığı, ayrıntısı ve dosyası yalnızca Yönetici, Denetçi ve yükleyene görünür; diğerleri listede görmez, doğrudan erişimde "bulunamadı" alır; test sonucunda kanıtın varlığı ve SHA-256 özeti görünür, başlık "Kısıtlı kanıt" olur. | Sistem engeller (K-022) |
| DNT-İK-36 | Kanıt dönem bitişi başlangıçtan önce olamaz; referans bağlantısı http veya https ile başlar; MCP'nin yüklediği kanıtın kaynağı MCP olur. | Sistem engeller / otomatik yapar |
| DNT-İK-37 | Birim Kullanıcısı yalnızca kendi biriminin veya kendi birimine bağlı tedarikçinin kanıtını yazar, sürüm ekler ve bağlantısını değiştirir. | Sistem engeller (`scope`) |
| DNT-İK-38 | MCP anahtarı kanıt dosyası indiremez; her indirme denetim izine yazılır. | Sistem engeller / otomatik yapar |
| DNT-İK-39 | Geçerlilik sonu bugün + 30 gün içindeki güncel kanıt "Geçerlilik sonu yaklaşıyor" olarak işaretlenir. | Politika parametresi (`grc.evidence_warning_days`, 30) |

### Kabuller

- `DNT-KB-08` Kanıt dosyaları veritabanında tutulur; yedekle taşınır, en büyük dosya 12 MB (K-015 (4a)).
- `DNT-KB-09` Kişi aynı kanıtı her standart için yeniden yüklemez; mevcut güncel kanıtı gösterir (K-026 (1)).
- `DNT-KB-10` Kısıtlı kanıt görünürlüğü tüm uçlarda tek kuralla uygulanır (K-022).
- `DNT-KB-11` Kanıt teslimde değil denetçinin kabulünde denetime, kontrole ve maddeye bağlanır; iade edilen kanıt test planında güncel kanıt sayılmaz (K-061).

### Varsayımlar

- `DNT-V-07` Kontrol sahibi alanı gerçek bir kullanıcı adıyla doldurulur. Geçersizse: talep atanamaz veya bildirim e-posta adresi bulunamadığı için atlanır.
- `DNT-V-08` Kanıtı yükleyen gizlilik sınıfını doğru seçer (varsayılan Kurum içi). Geçersizse: sızma testi raporu gibi kanıt tüm okuyuculara açılır.
- `DNT-V-09` Kanıt dosyaları 12 MB'ı aşmaz. Geçersizse: büyük kanıt yalnızca referans bağlantısıyla tutulur, bütünlük doğrulaması yapılamaz.

### İstisnalar ve hata durumları

- Talep: "items: 1–300 kalem gerekli", "{kod}: talep edilen kişi gerekli (kontrol sahibi boş)", "Kapalı denetime kanıt talebi açılamaz", "Talebi yalnızca atanan kişi veya denetçi yanıtlayabilir", "Bu talep yanıt beklemiyor", "Kanıtı yalnızca denetçi veya yönetici inceler", "Kendi teslim ettiğiniz kanıtı inceleyemezsiniz", "İnceleme bekleyen bir yanıt yok", "İade gerekçesi gerekli", "Talep zaten sonuçlanmış", "Kabul edilmiş veya iptal edilmiş talep değiştirilemez". Dosya: "Geçersiz dosya adı", "Dosya türüne izin verilmiyor. PDF, Office, resim, metin ve ZIP desteklenir", "Dosya boyutu 1 bayt – 12 MB arasında olmalı", "PDF dosya imzası doğrulanamadı", "Şüpheli arşiv sıkıştırma oranı", "Office dosyası geçersiz", "Geçersiz dosya kodlaması".
- Kanıt: "Arşivlenmiş kanıta yeni sürüm eklenemez", "Kanıt dosyasının bütünlük doğrulaması başarısız", "MCP anahtarı kanıt dosyası indiremez", "Kanıt bulunamadı" (kısıtlı kanıta yetkisiz erişim), "Kanıt dönem bitişi başlangıçtan önce olamaz". Toplu talepte açık talebi olan kontroller hata değil, "… kontrolün açık talebi zaten var" bilgisiyle atlanır.

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Kanıt Talepleri (`tdr_evidence_requests`) | Kontrol başına kanıt isteği | Denetim, Kontrol, Madde, Talep edilen kişi, Birim, Teslim tarihi, Durum, Kanıt, Teslim notu, İnceleme notu, Talep eden, İnceleyen | Kabul/iptalde değişmez / `KTT-YYYY-` |
| Kanıtlar (`tdr_evidence`) | Kanıt kaydı | Başlık, Kaynak, Gizlilik (Kurum içi, Gizli, Kısıtlı), Durum, Dönem, Geçerlilik sonu, Tedarikçi, Birim, dosya özeti (salt okunur), Güncel dosya sürümü, Oluşturan | Değişebilir / `KNT-YYYY-` |
| Kanıt Dosya Sürümleri (`tdr_evidence_files`) | Sürüm üst verisi | Sürüm, Dosya adı, boyut, içerik türü, SHA-256, Yükleyen, Yükleme zamanı | Değişmez |
| Kanıt dosya içeriği (`tdr_evidence_blobs`) | Dosya baytları | Dosya, İçerik | Değişmez |
| Kanıt bağlantıları (`tdr_evidence_controls`, `_audits`, `_clauses`) | Kanıtın kontrol, denetim, madde bağı | Kanıt, hedef | Değişebilir |

### Kontroller, izlenebilirlik ve raporlama

- Denetim izi: toplu talep (`CREATE`, oluşan ve atlanan), `SUBMIT`, `REVIEW` (karar, not), `CANCEL`; kanıt `UPLOAD` (sürüm, SHA-256, dosya adı), `DOWNLOAD` (sürüm), `LINK`. Görev ayrılığı: talep edilen kişi kendi teslimini incelemez. Bütünlük: her indirmede SHA-256.
- İşlerim ve günlük özet: talep edilen kişiye "Kanıt talepleri"; Yönetici/Denetçiye incelenecek teslimler. GRC takvimi: kanıt talebi teslim tarihi, kanıt geçerlilik sonu. Uyum Panosu: geçerlilik sonu yaklaşan kanıt sayısı. Denetim çalışma alanı "Kanıt talepleri" sekmesi: Toplam, Bekleniyor, İncelemede, Kabul; gecikenler işaretli. "Kanıtlar" sekmesi: denetime bağlı ve görülebilen kanıtlar.

### Diğer süreçlerle bağ ve entegrasyon

- Bölüm 05: test sonucu kanıtın o anki sürümünü ve SHA-256'sını dondurur; kontrol görevi kanıtı kontrole bağlar. Bölüm 01: bildirim kuyruğu (e-posta/Teams), yapay zekâ "Kontrol önerisi" (insan onaylı bağlama, K-025), MCP ile kanıt yükleme. 6.9: kanıt kütüphanesi ve dondurulmuş sürümler arşivde aranır.

### Açık noktalar ve öneriler

- `DNT-AN-16` **[Risk]** Teslim eden kişi talep kaydında tutulmaz (yalnızca denetim izinde ve oluşan kanıtın yükleyeninde); denetçi kişi adına teslim ederse aynı denetçi inceleyebilir (kural yalnızca talep edilen kişiyi dışlar; veri modeli belgesi "teslim eden inceleyemez" der). Öneri: `submitted_by` alanı ve inceleyen ≠ teslim eden. **Giderildi (2026-12-07):** Talep kaydında `submitted_by` alanı var. Teslim eden veya talep edilen kişi kabul/iade kararı veremez. Teslim edilen talep, teslim eden denetçinin İşlerim inceleme listesine düşmez (K-047).
- `DNT-AN-17` **[Çelişki]** `assurance.py` açıklaması "kabul edilen kanıt denetime ve kontrole bağlanır" der; kod bağı teslimde kurar, iade edilen kanıt da bağlı kalır ve test planında "güncel kanıt" sayılır. Öneri: bağı kabulde kurun veya iadede kaldırın. **Giderildi (2026-12-08):** Bağ artık kabulde kurulur: teslim edilen kanıt kontrole, denetime ve maddelere denetçi kabul edince bağlanır; iade edilen kanıt bağlanmaz ve test planında güncel kanıt sayılmaz. Talebin önceki teslimi aday listesinde kalır (DNT-KB-11, K-061 md. 2). Test: `tests/test_bolum06_10_celiski.py` (KanitBagiKabulde) ve `tests/test_guvence.py`.
- `DNT-AN-18` **[Risk]** Kabul edilen kanıtın sürümü talepte saklanmaz; kabulden sonra yeni sürüm yüklenebilir. Öneri: kabulde sürüm ve SHA-256'yı talebe dondurun. **Giderildi (2026-12-07):** Kabulde kanıtın o anki son dosya sürümü ve SHA-256 özeti talepte (`accepted_version`, `accepted_sha256`) dondurulur ve denetim izine yazılır. İnceleyen ekranda gördüğü sürümü gönderir; inceleme sırasında yeni sürüm yüklendiyse kabul 409 ile durur. Kanıta sonradan sürüm eklenebilir, kabul edilen sürüm değişmez (K-055).
- `DNT-AN-19` **[Eksik]** "Kontrol başına tek açık talep" yalnızca toplu uçta uygulanır; tekil kayıt ucu aynı kontrole ikinci açık talep açar (doğrulandı). Öneri: kuralı `before_save` içine taşıyın.
- `DNT-AN-20` **[Risk]** Sonuçlanmış denetimin kanıt bağları sonradan eklenip çıkarılabilir; açık kalmış talebe denetim kapandıktan sonra teslim yapılabilir, gecikme hatırlatması sürer. Öneri: denetim sonuçlanınca açık talepleri kendiliğinden iptal edin, denetim bağını kilitleyin. **Giderildi (2026-12-07):** Denetim Tamamlandı, Kapalı veya İptal olunca yanıt bekleyen talepler (Bekleniyor, İade edildi, Teslim edildi) gerekçe notuyla kendiliğinden iptal edilir; gecikme hatırlatması durur, sonuçlanmış denetimin talebine teslim yapılmaz. Sonuçlanmış denetime kanıt bağı eklenmez, var olan bağ kaldırılmaz. Kuraldan önce açık kalmış talepler günlük işte aynı yolla iptal edilir (K-055).
- `DNT-AN-21` **[Eksik]** Kanıt durumu Süresi dolmuş'a kendiliğinden geçmez; yalnızca uyarı vardır. Mevcut kanıt gösterilirken sunucu kanıtın güncel, süresi geçmemiş ve aynı kontrole ait olduğunu denetlemez (yalnızca arayüz süzer). Öneri: günlük iş ve teslimde sunucu denetimi.
- `DNT-AN-22` **[Karar bekliyor]** Kısıtlı kanıt atanmış denetime bağlıysa dış denetçiye, hesabın rolü ne olursa olsun görünür ve indirilebilir (Görüntüleyici rolüyle doğrulandı); K-022 ve kılavuz "yalnızca yükleyen, Denetçi ve Yönetici" der. Öneri: dış denetçiye kısıtlı kanıt için ayrı açık izin.

## 6.4 Bulgu yönetimi

**Amaç.** Uygunsuzluk ve zayıflıkları tek kayıtta toplamak, önem ve hedef tarihle sahibine vermek, standartlar arası etkisini göstermek, yönetimin yanıtını almak ve bulguyu kapatmak ya da riskini kabul etmek.

**Kapsam.** Dahil: bulgu kaynakları, elle ve otomatik bulgu, tekrar sayacı, önem ve hedef tarih, bulgu etkisi, yönetim yanıtı, kapanış, risk kabulü, yeniden açma. Hariç: düzeltici faaliyet (6.5); bulguyu üreten süreçlerin kendisi (kontrol testi ve icra Bölüm 05, tatbikat Bölüm 07, RCSA Bölüm 04, veri kalitesi Bölüm 09, KVKK/GDPR boşluk analizi Bölüm 10).

**Dayanak.** ISO 19011:2018 md. 6.4.8 Denetim bulgularının oluşturulması; ISO 9001:2015 md. 10.2 Uygunsuzluk ve düzeltici faaliyet; K-015 (4b, 4c), K-023 (3) bulgu etkisi, K-026 (3) yönetim yanıtı, K-043 ilişki başına etki.

**Tetikleyiciler.** Denetçi "+ Bulgu"; başarısız test sonucu (otomatik); diğer modüllerin bulgu üretimi; "Yanıt iste".

**Girdiler / çıktılar.** Girdi: test sonucu, kontrol, madde, denetim, süreç, risk, şirket. Çıktı: `BLG-` bulgusu, etkilenen maddeler listesi, yönetim yanıtı, kapanış veya risk kabulü notu.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Bulgu açar, düzenler, kapatır, yeniden açar; riskini kabul eder; yanıt ister ve verebilir | Bulgu yazar; risk kabulü yalnızca Yöneticide |
| Denetçi | Bulgu açar, düzenler, kapatır, yeniden açar; yönetim yanıtı ister | Bulgu yazar |
| Tedarikçi Yöneticisi | Her bulguya yönetim yanıtı verebilir | Bulgu kaydını yazamaz; yanıt ucu "yönetim" seviyesine açık |
| Birim Kullanıcısı, Görüntüleyici | Okur | Yalnızca okuma (sahipse yanıt verir) |
| MCP anahtarı | Otomatik kontrolün başarısız sonucuyla dolaylı bulgu üretir | Bulgu kaynağını okuyamaz, yazamaz |
| Bulgu sahibi (`owner`, kayıt görevi) | Yönetim yanıtını verir; DÖF'ü planlar | Rolünden bağımsız yanıt verir |
| Bulguyu açan (`created_by`) | Yanıt verildiğinde bilgilendirilir | Sistem yazar |

### Süreç akışı

```mermaid
flowchart TD
    A["Kaynak: denetim, test, icra, tatbikat, öz değerlendirme, veri kalitesi"] --> B["Sistem veya Denetçi: bulgu açar"]
    B --> C{"Sistem veya MCP kaynaklı ve açık eş bulgu var mı?"}
    C -- "Evet" --> D["Sistem: tekrar sayısını artırır"]
    C -- "Hayır" --> E["Sistem: BLG kodu, önem, sahip, hedef tarih"]
    E --> F["Sistem: bulgu etkisini hesaplar"]
    F --> G["Denetçi: Yanıt iste"]
    G --> H["Bulgu sahibi: Katılıyor, Kısmen katılıyor veya Katılmıyor ve eylem planı"]
    H --> I["Sahip veya katkı veren: DÖF açar"]
    I --> J{"Açık DÖF kaldı mı?"}
    J -- "Evet" --> K["Sistem: kapanışı engeller"]
    J -- "Hayır" --> L["Denetçi: kapanış notuyla Kapat"]
    F --> M["Yönetici: gerekçeyle Riski kabul et"]
    L --> N["Denetçi: gerekçeyle Yeniden aç"]
    M --> N
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Denetçi / Yönetici | "+ Bulgu" (çalışma alanından: Denetim, kaynak Denetim, şirket ön dolu): başlık, önem, karşılanmayan madde, kontrol, süreç, ilgili risk, sahip, hedef tarih (varsayılan bugün + 60), kök neden | `BLG-YYYY-` kodu; açanı ve son görülme zamanını yazar |
| 2 | Sistem | Başarısız test sonucu | Önem: istenen değer veya kontrol kritikliği; hedef tarih Kritik 15, Yüksek 30, Orta 60, Düşük 90 gün; sahip kontrol sahibi; kaynak Kontrol testi; başlık "{kontrol} — test başarısız" |
| 3 | Sistem | Sistem/MCP kaynaklı tekrar | Aynı kontrol ve denetimde açık sistem/MCP bulgusu varsa yeni bulgu açılmaz; tekrar sayısı ve son görülme güncellenir |
| 4 | Sistem | Bulgu etkisi | Bulgu ekranında "Etkilenen standart maddeleri (n standart)": Doğrudan, Kesin etkilenir, Olası etki, İlgili |
| 5 | Denetçi / Yönetici | "Yanıt iste" | Sahip zorunlu; yanıt tarihi verilmezse bugün + 14; durum Bekleniyor; sahibe `finding.response_requested` |
| 6 | Bulgu sahibi, Tedarikçi Yöneticisi, Yönetici | "Yanıt ver" / "Yanıtı güncelle" | Görüş ve en az 10 karakter yanıt; yanıtlayan ve zaman yazılır; bulguyu açana bildirim |
| 7 | Denetçi / Yönetici | "Çalışmaya başla" | Durum Üzerinde çalışılıyor |
| 8 | Denetçi / Yönetici | "Kapat" (kapanış notu) | Açık DÖF yoksa Kapalı; kapanış zamanı |
| 9 | Yönetici | "Riski kabul et" (gerekçe) | Durum Kabul edildi; kapanış zamanı |
| 10 | Denetçi / Yönetici | "Yeniden aç" (yeniden açma gerekçesi, en az 10 karakter) | Gerekçe ayrı alana yazılır; kapanış notu, DÖF'süz kapanış gerekçesi ve kapanış zamanı temizlenir; önceki kapanış kapanış geçmişinde kalır (K-055) |

**Bulgu etkisi düzeyleri (hesaplanır, saklanmaz).**

| Düzey (ekranda) | Hangi maddeler |
|---|---|
| Doğrudan | Bulgunun maddesi; bulgunun kontrolünün eşlendiği maddeler |
| Kesin etkilenir | Doğrudan veya kesin maddeden eşdeğer ya da alt küme (karşı madde kapsayan) ilişkisiyle ulaşılan maddeler, en çok 3 adım |
| Olası etki | Üst küme veya kesişir ilişkisiyle ulaşılan maddeler; kesin olmayan maddeden geçen zincir; kontrolü olmayan bulguda, doğrudan maddeye eşli kontrollerin diğer maddeleri (ortak kontrol) |
| İlgili | İlgili ilişkisiyle ulaşılan maddeler (bilgi; etki sayılmaz) |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
    state "Açık" as open
    state "Üzerinde çalışılıyor" as in_progress
    state "Kapalı" as closed
    state "Kabul edildi" as accepted
    [*] --> open
    open --> in_progress: Çalışmaya başla
    open --> closed: Kapat
    in_progress --> closed: Kapat
    open --> accepted: Yönetici risk kabulü
    in_progress --> accepted: Yönetici risk kabulü
    closed --> open: Yeniden aç
    accepted --> open: Yeniden aç
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Açık | Giderilmedi | Sistem/oluşturan; yeniden açan | Yeniden açmada gerekçe |
| Üzerinde çalışılıyor | DÖF sürüyor | Yönetici, Denetçi | — |
| Kapalı | Giderildi | Yönetici, Denetçi | Kapanış notu; açık DÖF yok |
| Kabul edildi | Risk bilerek kabul edildi | Yalnızca Yönetici | Gerekçe kapanış notunda |
| Yönetim yanıtı: Bekleniyor / Katılıyor / Kısmen katılıyor / Katılmıyor | Yanıt durumu (ayrı alan) | Denetçi ister, sahip yanıtlar | Bulgunun durumunu değiştirmez |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| DNT-İK-40 | Bulguyu yalnızca Yönetici ve Denetçi yazar; kod sunucuda üretilir; test sonucu, tekrar, son görülme, kapanış zamanı, açan ve yanıt alanları formdan yazılamaz. | Sistem engeller |
| DNT-İK-41 | Açık veya üzerinde çalışılan yüksek ve kritik bulguda hedef tarih zorunludur: tarihsiz açılamaz, tarihsizken yüksek veya kritiğe çıkarılamaz, tarihi boşaltılamaz. Kural birleşik kayıt üzerinde uygulanır; eski tarihsiz kayıtta ilgisiz alan güncellemesi engellenmez. | Sistem engeller (DNT-AN-23, K-061) |
| DNT-İK-42 | Kapatmak için kapanış notu gerekir ve tamamlanmamış/iptal edilmemiş DÖF kalmamalıdır. | Sistem engeller |
| DNT-İK-43 | Bulgu riskini yalnızca Yönetici kabul eder; gerekçe kapanış notuna yazılır. | Sistem engeller (K-015 (4b)) |
| DNT-İK-44 | Kapalı veya kabul edilmiş bulgu yeniden açılırken ayrı yeniden açma gerekçesi (en az 10 karakter) yazılır; kapanış, risk kabulü ve yeniden açılış değiştirilemez kapanış geçmişine yazılır. | Sistem engeller / otomatik yapar (K-055) |
| DNT-İK-45 | Sistem/MCP kaynaklı başarısız sonuçta, aynı kontrol ve denetimde açık sistem/MCP bulgusu varsa yenisi açılmaz, tekrar sayısı artar. | Sistem otomatik yapar (K-015 (4c)) |
| DNT-İK-46 | Otomatik bulgu hedef süresi öneme göre 15/30/60/90 gündür; sahip kontrol sahibidir. | Sistem otomatik yapar (kodda sabit) |
| DNT-İK-47 | Bulgu etkisi madde ilişkilerinden ve kontrol eşlemelerinden her istekte hesaplanır; pasif ilişki sayılmaz. | Sistem otomatik yapar (K-023 (3)) |
| DNT-İK-48 | Yanıtı yalnızca Yönetici veya Denetçi ister; bulgunun sahibi yoksa istenemez; varsayılan süre 14 gündür. | Sistem engeller; süre kodda sabit |
| DNT-İK-49 | Yanıtı bulgu sahibi, Tedarikçi Yöneticisi veya Yönetici verir; görüş üç değerden biridir, yanıt en az 10 karakterdir; yanıt değiştirilebilir, her değişiklik iz bırakır. | Sistem engeller (K-026 (3)) |
| DNT-İK-50 | Arayüz yanıt düğmesini yalnızca Açık ve Üzerinde çalışılıyor bulguda gösterir. | Prosedürel (API sınırlamaz) |

### Kabuller

- `DNT-KB-12` Tüm kaynakların bulgusu tek kayıt türündedir; kaynak alanı ayırır (Denetim, Kontrol testi, Kontrol icrası, Tatbikat, Öz değerlendirme, Dış denetim / düzenleyici, Olay, Veri kalitesi kuralı).
- `DNT-KB-13` Bulgu etkisi saklanmaz; ilişki değişince geçmiş bulguların etkisi de değişir (K-023 (3)).
- `DNT-KB-14` Yönetim yanıtı bulgunun durumundan bağımsızdır; "Katılmıyor" yanıtı bulguyu kapatmaz.

### Varsayımlar

- `DNT-V-10` Bulgu sahibi alanına kullanıcı adı yazılır. Geçersizse: yanıt ucu sahibi tanımaz (yalnızca kullanıcı adıyla karşılaştırır), bildirim gitmez; İşlerim görünen adla da eşleştiği için liste gösterir ama yanıt reddedilir.
- `DNT-V-11` Kontrol kritikliği bulgu önemine uygun seçilir. Geçersizse: otomatik bulguların önemi ve hedef tarihi yanlış olur.

### İstisnalar ve hata durumları

- "Yüksek ve kritik bulguda hedef tarih boş bırakılamaz", "Bulguyu kapatmak için kapanış notu gerekli", "Bulgunun 2 açık düzeltici faaliyeti var; önce tamamlanmalı", "Bulgu riskini yalnızca Yönetici kabul edebilir", "Risk kabul gerekçesini kapanış notuna yazın", "Bulguyu yeniden açarken gerekçeyi kapanış notuna yazın". Yanıt: "Yönetim yanıtını denetçi ister", "Bulgunun sahibi yok; önce sorumluyu atayın", "Yönetim yanıtını bulgu sahibi veya yönetici verir", "Yanıt: katılıyor, kısmen katılıyor veya katılmıyor", "Yanıtı ve eylem planını (veya katılmama gerekçesini) yazın".
- Dış denetçi atanmadığı denetimin bulgusunda "Bulgu bulunamadı" alır.

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Bulgular (`tdr_findings`) | Uygunsuzluk / zayıflık | Bulgu kaynağı, Önem, Durum, Sahip, Hedef tarih, Kök neden, Kapanış / kabul notu, Tekrar sayısı, Son görülme, Kontrol, Kontrol sonucu, Denetim, Tedarikçi, Karşılanmayan madde, Süreç, İlgili risk, Şirket, Yönetim yanıtı, Yönetim yanıtı ve eylem planı, Yanıt için son tarih, Yanıtlayan | Değişebilir / `BLG-YYYY-` |

### Kontroller, izlenebilirlik ve raporlama

- Denetim izi: genel `CREATE`/`UPDATE`, `REQUEST_RESPONSE`, `RESPOND` (görüş ve metin); otomatik bulgu test sonucunun `EXECUTE` kaydında bulgu kimliğiyle. Görev ayrılığı: risk kabulü yalnızca Yönetici (rol ve yetki matrisinde listeli).
- İşlerim ve günlük özet: sahibine "Bulgular" ve yanıt bekleyen bulgular. Uyum Panosu: açık bulgu, önem dağılımı, hedef tarihi geçmiş. GRC takvimi: açık bulgu hedef tarihleri. Sağlık kontrolü: "14 günden eski ve düzeltici faaliyeti olmayan açık bulgular". Bulgu ekranı: tekrar çipi ("n kez tekrarladı"), "Hedef tarih geçti", kaynak test sonucu ("Test ayrıntısı"), DÖF listesi, etki bölümü. Madde ekranı ilişki başına karşı maddedeki açık bulgu sayısını gösterir (K-043).

### Diğer süreçlerle bağ ve entegrasyon

- Bulgu üreten süreçler: Bölüm 05 (kontrol testi, kontrol icrası), Bölüm 07 (tatbikat), Bölüm 04 (RCSA öz değerlendirmesi), Bölüm 09 (veri kalitesi), Bölüm 10 (KVKK/GDPR boşluk analizi). Bulgu → 6.5 DÖF; 6.6 rapor; 6.7 SoA (madde durumunu "Kısmen"e düşürür); 6.1 öncelik puanı; Bölüm 05 yükümlülük uyum durumu.

### Açık noktalar ve öneriler

- `DNT-AN-23` **[Çelişki]** Kılavuzlar "Yüksek ve kritik bulguda hedef tarih boş bırakılamaz / zorunludur" der; kod yalnızca güncellemede tarih açıkça boşaltılırsa engeller. Tarihsiz yüksek bulgu açılabilir, orta bulgu tarihsizken kritiğe yükseltilebilir (doğrulandı). Öneri: kuralı birleşik kayıt üzerinde her kayıtta uygulayın. **Giderildi (2026-12-08):** Kural birleşik kayıt üzerinde her kayıtta uygulanır: açık veya üzerinde çalışılan yüksek ve kritik bulgu tarihsiz açılamaz, tarihsizken yükseltilemez, tarihi boşaltılamaz; eski tarihsiz kayıtta ilgisiz güncelleme engellenmez. Bulgu formu kuralı söyler (DNT-İK-41, K-061 md. 3). Test: `tests/test_bolum06_10_celiski.py` (HedefTarih).
- `DNT-AN-24` **[Risk]** Bulgu hiç DÖF olmadan kapatılabilir (doğrulandı); arayüz metni "Kapanış, düzeltici faaliyetlerin etkinliğinin doğrulandığını gösterir" der. Öneri: yüksek/kritik bulguda en az bir tamamlanmış DÖF veya gerekçe zorunluluğu (politika). **Giderildi (2026-12-07):** `finding.closure_requires_action` politikasındaki önemde (varsayılan yüksek ve kritik) bulgu tamamlanmış DÖF olmadan ancak **DÖF'süz kapanış gerekçesi** (en az 20 karakter) ile kapanır; gerekçe ayrı alanda saklanır, yeniden açılışta silinir (K-048).
- `DNT-AN-25` **[Eksik]** Kök neden kapanış için zorunlu değildir (ISO 9001 md. 10.2.1). Öneri: kapanışta kök neden zorunlu.
- `DNT-AN-26` **[Eksik]** Bulgu açıldığında veya sahibi değiştiğinde bildirim gitmez; `finding.assigned` olayı yalnızca yönetim yanıtı verildiğinde, bulguyu açana kullanılır. Öneri: atamada sahibe bildirim; yanıt için ayrı olay adı.
- `DNT-AN-27` **[Eksik]** Yanıt süresi (14 gün) ve otomatik bulgu hedef süreleri kodda sabittir; yanıt gecikmesine hatırlatma yoktur; "Katılmıyor" yanıtı için yükseltme akışı yoktur. Öneri: politika parametreleri, gecikme hatırlatması, katılmama halinde Yönetici kararı.
- `DNT-AN-28` **[Risk]** Yeniden açma gerekçesi önceki kapanış notunun üzerine yazılır; önceki not yalnızca denetim izinde kalır. Öneri: ayrı yeniden açma gerekçesi ve kapanış geçmişi. **Giderildi (2026-12-07):** Yeniden açma gerekçesi ayrı alana (`reopen_reason`, en az 10 karakter) yazılır; kapanış notu yeniden açmada değiştirilemez, temizlenir. Kapanış, risk kabulü ve yeniden açılış değiştirilemez `finding_history` kaydına (önceki/yeni durum, not, DÖF'süz kapanış gerekçesi, kişi, zaman) yazılır ve bulgu ekranında "Kapanış geçmişi" olarak görünür (K-055).
- `DNT-AN-29` **[Çelişki]** Denetçi kılavuzu "kesişen ve ilgili maddeler olası etkilenir" der; kodda İlgili ayrı düzeydir ve etki sayılmaz (Uyum ve denetim kılavuzu kodla uyumlu). K-023 (3) de "ilgili … olası" der. Uyum ve denetim kılavuzu yanıt düğmesini "Yanıtla" diye anar; arayüzde "Yanıt ver" / "Yanıtı güncelle"dir. Öneri: kılavuz ve karar metnini kodla eşitleyin. **Giderildi (2026-12-08):** Kod doğru: İlgili ayrı düzeydir ve etki sayılmaz. Denetçi kılavuzu ve K-023 (3)'ün okunuşu (K-061 md. 4) kodla eşitlendi; yanıt düğmeleri kılavuzlarda "Yanıt ver" / "Yanıtı güncelle" diye anılır.

## 6.5 Düzeltici ve önleyici faaliyet (DÖF) ve takip

**Amaç.** Bulguyu veya kontrol zayıflığını gidermek için faaliyet planlamak, yürütmek ve etkinliğini sahibinden bağımsız biri doğrulamadan kapatmamak.

**Kapsam.** Dahil: DÖF kaydı, durumlar, doğrulama ve iptal, birim kapsamı, takip göstergeleri, ServiceNow görevi. Hariç: risk işleme faaliyetleri (ayrı kayıt, bkz. Bölüm 04); kontrol tasarımı değişikliği (bkz. Bölüm 05).

**Dayanak.** ISO 9001:2015 md. 10.2 Uygunsuzluk ve düzeltici faaliyet; ISO 19011:2018 md. 6.7 Denetim takibinin yapılması; K-015 (4b), K-027 (ServiceNow görev).

**Tetikleyiciler.** Bulgu ekranında "+ DÖF"; Düzeltici Faaliyetler ekranında "+ Yeni"; "Başla", "Doğrulamaya gönder", "Etkinliği doğrula", "İptal et"; ServiceNow görev açma.

**Girdiler / çıktılar.** Girdi: bulgu veya kontrol, sahip, hedef tarih. Çıktı: `DOF-` faaliyeti, çözüm açıklaması, doğrulayan ve doğrulama notu, ServiceNow görev numarası.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Denetçi | DÖF açar, düzenler; etkinliği doğrular (sahip değilse); iptal eder | DÖF yazar; doğrulama ve iptal yalnızca bu iki rolde |
| Tedarikçi Yöneticisi | DÖF açar, düzenler, doğrulamaya gönderir | DÖF yazar (birim sınırı yok) |
| Birim Kullanıcısı | Kendi biriminin DÖF'ünü açar, düzenler, doğrulamaya gönderir | DÖF yazar (birim kapsamı: faaliyetin veya kontrolün birimi) |
| Görüntüleyici | Okur | Yalnızca okuma |
| Faaliyet sahibi (`owner`, kayıt görevi) | İşi yapar, çözümü yazar | Yetki rolünden gelir; kendi faaliyetini doğrulayamaz |
| Doğrulayan (`verified_by`) | Etkinliği onaylayan | Sistem yazar |

### Süreç akışı

```mermaid
flowchart TD
    A["Katkı veren: bulgu veya kontrol için DÖF açar"] --> B{"Bulgu kapalı mı?"}
    B -- "Evet" --> X1["Sistem: reddeder"]
    B -- "Hayır" --> C["Sistem: DOF kodu, kontrolü bulgudan alır, Açık"]
    C --> D["Sahip: Başla"]
    D --> E["Sahip: yapılanları yazar, Doğrulamaya gönder"]
    E --> F["Denetçi veya Yönetici: etkinliği inceler"]
    F --> G{"Doğrulayan sahip mi?"}
    G -- "Evet" --> X2["Sistem: reddeder"]
    G -- "Hayır" --> H["Sistem: Tamamlandı, doğrulayan ve kapanış zamanı"]
    C --> I["Denetçi veya Yönetici: gerekçeyle İptal et"]
    C --> J["Katkı veren: ServiceNow görevi açar"]
    J --> K["Sistem: görev durumunu bilgi olarak çeker"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Katkı veren | "+ DÖF" (bulgudan: sahip ve hedef tarih bulgudan ön dolu) | Bulgu veya kontrol zorunlu; kapalı bulguya eklenmez; kontrol bulgudan alınır; yeni faaliyet Açık veya Üzerinde çalışılıyor başlar |
| 2 | Katkı veren | "Başla" | Durum Üzerinde çalışılıyor |
| 3 | Katkı veren | "Doğrulamaya gönder" (Yapılanlar) | Çözüm açıklaması zorunlu; durum Etkinlik doğrulaması |
| 4 | Yönetici / Denetçi (sahip dışında) | "Etkinliği doğrula" (Doğrulama notu) → "Doğrula ve tamamla" | Yalnızca Etkinlik doğrulaması'ndan; Tamamlandı, doğrulayan, kapanış zamanı |
| 5 | Yönetici / Denetçi | "İptal et" (gerekçe doğrulama notuna) | İptal, kapanış zamanı |
| 6 | Katkı veren | ServiceNow görevi aç; durum yenile | `servicenow.tasks` açıkken görev açar; görev numarası ve durumu DÖF'e yazılır; DÖF durumunu değiştirmez (bkz. Bölüm 01) |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
    state "Açık" as open
    state "Üzerinde çalışılıyor" as in_progress
    state "Etkinlik doğrulaması" as validation
    state "Tamamlandı" as completed
    state "İptal" as cancelled
    [*] --> open
    open --> in_progress: Başla
    open --> validation: Doğrulamaya gönder
    in_progress --> validation: Doğrulamaya gönder
    validation --> completed: Etkinliği doğrula
    validation --> in_progress: yalnızca API
    open --> cancelled: İptal et
    in_progress --> cancelled: İptal et
    validation --> cancelled: İptal et
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Açık | Planlandı | Açan | Yeni faaliyet Açık veya Üzerinde çalışılıyor başlar |
| Üzerinde çalışılıyor | Yürütülüyor | Katkı veren | — |
| Etkinlik doğrulaması | Yapıldı, doğrulama bekliyor | Katkı veren | Çözüm açıklaması zorunlu |
| Tamamlandı | Etkinliği doğrulandı | Yönetici, Denetçi (sahip dışında) | Yalnızca doğrulamadan; doğrulama notu |
| İptal | Gerek kalmadı | Yönetici, Denetçi | Gerekçe doğrulama notunda |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| DNT-İK-51 | DÖF bir bulguya veya kontrole bağlanır; bulgudan açılan DÖF'ün kontrolü boşsa bulgunun kontrolü alınır. | Sistem engeller / otomatik yapar |
| DNT-İK-52 | Kapalı veya kabul edilmiş bulguya DÖF eklenmez. | Sistem engeller |
| DNT-İK-53 | Sahip ve hedef tarih zorunludur; yeni faaliyet Açık veya Üzerinde çalışılıyor durumunda başlar. | Sistem engeller |
| DNT-İK-54 | Doğrulamaya göndermek için çözüm açıklaması yazılır. | Sistem engeller |
| DNT-İK-55 | Tamamlama yalnızca Etkinlik doğrulaması'ndan, yalnızca Yönetici veya Denetçi tarafından, faaliyet sahibi dışında biri ve doğrulama notuyla yapılır. | Sistem engeller (K-015 (4b); rol ve yetki matrisinde listeli) |
| DNT-İK-56 | İptali yalnızca Yönetici veya Denetçi, gerekçeyle yapar. | Sistem engeller |
| DNT-İK-57 | Tamamlanmış veya iptal edilmiş faaliyette doğrulama notu dışında alan değişmez. | Sistem engeller |
| DNT-İK-58 | Birim Kullanıcısı yalnızca faaliyetin veya bağlı kontrolün birimi kendi biriminse yazar. Başlatma ve doğrulamaya gönderme (ve doğrulamadan geri çekme) yalnızca sahibin, Yöneticinin veya Denetçinin işidir; sahip bu iki adımı rolünden ve biriminden bağımsız yapar; ServiceNow görevi açma ucu da birim kapsamını denetler. | Sistem engeller (`scope`; K-055) |
| DNT-İK-59 | Açık DÖF'ü olan bulgu kapanmaz (bkz. DNT-İK-42). | Sistem engeller |
| DNT-İK-60 | ServiceNow görevi bir DÖF için bir kez açılır; CMDB modülü ve görev eşlemesi açık olmalıdır; çekilen durum yalnızca bilgidir. | Sistem engeller / Politika parametresi (`servicenow.tasks`) |

### Kabuller

- `DNT-KB-15` DÖF "doğrulama" aşamasından geçer; etkinliği sahibinden farklı Yönetici/Denetçi doğrular (K-015 (4b)).
- `DNT-KB-16` DÖF kaydı düzeltme, düzeltici ve önleyici faaliyeti ayırmaz; tek tür "düzeltici faaliyet"tir.
- `DNT-KB-17` ServiceNow görevinin durumu DÖF durumunu değiştirmez; DÖF platformda kapanır (K-027).

### Varsayımlar

- `DNT-V-12` Faaliyet sahibi, DÖF'ü yazabilen bir rolde ve uygun birim kapsamındadır. Geçersizse: sahip kendi faaliyetini başlatamaz, doğrulamaya gönderemez; iş başkasına kalır.
- `DNT-V-13` Sahip alanı kullanıcı adıyla doldurulur. Geçersizse: görev ayrılığı denetimi kullanıcı adıyla karşılaştırdığı için görünen adla yazılmış sahip kendi faaliyetini doğrulayabilir.

### İstisnalar ve hata durumları

- "Düzeltici faaliyet bir bulguya veya kontrole bağlanır", "Kapalı bulguya faaliyet eklenemez; önce bulguyu yeniden açın", "Yeni faaliyet açık veya üzerinde çalışılıyor durumunda başlar". "Doğrulamaya göndermek için yapılanları çözüm açıklamasına yazın", "Faaliyet önce doğrulamaya gönderilir; etkinlik doğrulandıktan sonra tamamlanır", "Etkinliği yalnızca Yönetici veya Denetçi doğrular", "Faaliyet sahibi kendi faaliyetinin etkinliğini doğrulayamaz", "Doğrulama notu gerekli (etkinlik nasıl doğrulandı)".
- "Faaliyeti yalnızca Yönetici veya Denetçi iptal eder", "İptal gerekçesini doğrulama notuna yazın", "Tamamlanmış veya iptal edilmiş faaliyet değiştirilemez". ServiceNow: "ServiceNow bağlantısı için CMDB modülü açık olmalı", "ServiceNow görev eşlemesi kapalı (Sistem parametreleri → servicenow.tasks)", "Bu faaliyet ServiceNow'da zaten açık: …".

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Düzeltici Faaliyetler (`tdr_grc_actions`) | DÖF | Bulgu, Kontrol, Açıklama, Sahip, Birim, Hedef tarih, Öncelik, Durum, Çözüm, Doğrulayan, Doğrulama notu, Kapanış zamanı, ServiceNow no, ServiceNow durumu, ServiceNow eşitleme | Tamamlanınca/iptalde değişmez (not hariç) / `DOF-YYYY-` |

### Kontroller, izlenebilirlik ve raporlama

- Denetim izi: genel `CREATE`/`UPDATE`; ServiceNow görevi `EXPORT` (görev numarası, tablo). Görev ayrılığı: sahip ≠ doğrulayan.
- İşlerim ve günlük özet: sahibine "Düzeltici faaliyetler (DÖF)" (Açık, Üzerinde çalışılıyor); Yönetici/Denetçiye "Doğrulama bekleyen DÖF" (sahibi kendisi olmayanlar). Uyum Panosu: gecikmiş DÖF ve doğrulama bekleyen DÖF sayısı. GRC takvimi: DÖF hedef tarihleri. Sağlık kontrolü: "Hedef tarihi geçmiş düzeltici faaliyetler". Rapor: bulgu altında DÖF kodu, durumu, hedef tarihi.

### Diğer süreçlerle bağ ve entegrasyon

- 6.4 bulgunun kapanış koşulu; Bölüm 05 kontrol ekranında kontrolün DÖF'leri; Bölüm 01 ServiceNow görev eşlemesi ve bildirim.

### Açık noktalar ve öneriler

- `DNT-AN-30` **[Risk]** Faaliyet sahibi kayıt görevidir; yazma yetkisi rolüne ve birim kapsamına bağlıdır. Görüntüleyici rolündeki veya başka birimdeki sahip faaliyetini doğrulamaya gönderemez; kanıt talebi ve yönetim yanıtındaki "sahip yanıtlar" istisnası burada yoktur. Öneri: sahibe Başla ve Doğrulamaya gönder için kayıt düzeyinde izin. **Giderildi (2026-12-07):** Faaliyet sahibi Başla ve Doğrulamaya gönder adımlarını rolünden ve biriminden bağımsız olarak kayıt düzeyindeki izinle yapar (`POST /grc_actions/{id}/progress`); Görüntüleyici veya başka birimdeki sahip de kendi faaliyetini ilerletir. Dış denetçi yapamaz; tamamlama ve iptal kuralları değişmez (K-055).
- `DNT-AN-31` **[Çelişki]** Uyum ve denetim kılavuzu doğrulamada "veya geri gönder" der ve DÖF için "Çalışmaya başla" düğmesinden söz eder; arayüzde geri gönderme yoktur, düğme "Başla"dır. API durum alanıyla doğrulamadan Üzerinde çalışılıyor'a dönüşe izin verir (doğrulandı), ama rol, gerekçe ve iz kuralı yoktur. Öneri: "İade et" geçişi (Yönetici/Denetçi, gerekçe zorunlu). **Kısmen giderildi (2026-12-07):** Kılavuzlar düğmeyi arayüzdeki adıyla ("Başla") anar ve DÖF'ü yalnızca sahibin, Yöneticinin veya Denetçinin ilerlettiğini söyler (K-055). Doğrulamadan gerekçeli "İade et" geçişi henüz yoktur.
- `DNT-AN-32` **[Eksik]** Düzeltme / düzeltici / önleyici ayrımı, etkinlik gözden geçirme tarihi ve yeniden test bağı yoktur (ISO 9001 md. 10.2.1). Öneri: faaliyet türü, etkinlik kontrol tarihi, doğrulamada test sonucu bağı.
- `DNT-AN-33` **[Eksik]** DÖF açıldığında veya sahibi değiştiğinde bildirim gitmez; `action.assigned` olayı tanımlı ama hiç kullanılmıyor. Öneri: atamada sahibe bildirim.
- `DNT-AN-34` **[Risk]** Doğrulamaya gönderme ve diğer geçişler sahibe değil yazma yetkisine bağlıdır; birim kapsamındaki herhangi bir katkı veren başkasının faaliyetini doğrulamaya gönderebilir. ServiceNow görev açma ucunda birim kapsamı denetlenmez. Öneri: geçişi sahip veya Yönetici/Denetçi ile sınırlayın; uçta kapsam denetimi. **Giderildi (2026-12-07):** Başlatma, doğrulamaya gönderme ve doğrulamadan geri çekme yalnızca sahibin, Yöneticinin veya Denetçinin işidir; genel kayıt güncellemesinde de uygulanır, birim kapsamındaki başka bir katkı veren 403 alır (içerik düzenlemesi kapsam kuralına bağlı kalır). ServiceNow görevi açma ucu birim kapsamını denetler (K-055).

## 6.6 Denetim raporu

**Amaç.** Denetimin kapsamını, sonuçlarını, bulgularını, yönetim yanıtlarını ve genel görüşünü tek, yazdırılabilir raporda sunmak; yönetici özetini kural tabanlı veya yapay zekâ taslağından düzenletmek.

**Kapsam.** Dahil: rapor verisi, "Denetim raporu" ekranı, yönetici özeti taslağı ve kaydı, yazdırma. Hariç: yapay zekâ yapılandırması ve kullanım kaydı (bkz. Bölüm 01, K-025).

**Dayanak.** ISO 19011:2018 md. 6.5 Denetim raporunun hazırlanması ve dağıtılması; ISO 9001:2015 md. 9.2.2 (sonuçların ilgili yönetime raporlanması); K-026 (4).

**Tetikleyiciler.** Çalışma alanında "Rapor"; raporda "Özet taslağı oluştur", "Özeti kaydet", "Yazdır / PDF".

**Girdiler / çıktılar.** Girdi: denetim kaydı ve kapsamı, planlı kontrollerin denetimdeki son sonucu, bulgular, bulgu etkisi, DÖF'ler, yönetim yanıtları, çalışma kâğıdı ve talep sayıları. Çıktı: ekranda rapor, tarayıcı çıktısı, kayıtlı yönetici özeti.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Denetçi | Özet taslağı oluşturur, düzenler, kaydeder; rapor çıktısı alır | Denetim yazma; taslak ucu yalnızca insan oturumu |
| Tedarikçi Yöneticisi, Birim Kullanıcısı, Görüntüleyici | Raporu okur, yazdırır | Okuma |
| Dış denetçi (hesap bayrağı) | Atandığı denetimin raporunu okur | Okuma (yol izinli) |

### Süreç akışı

```mermaid
flowchart TD
    A["Kullanıcı: Rapor"] --> B["Sistem: rapor verisini kayıtlardan üretir"]
    B --> C{"Kullanıcı Yönetici veya Denetçi mi?"}
    C -- "Hayır" --> G["Kullanıcı: Yazdır / PDF"]
    C -- "Evet" --> D["Denetçi: Özet taslağı oluştur"]
    D --> E{"Yapay zekâ açık mı?"}
    E -- "Evet" --> F1["Sistem: model taslağı ve ana mesajlar"]
    E -- "Hayır" --> F2["Sistem: kural tabanlı taslak"]
    F1 --> H["Denetçi: düzenler, Özeti kaydet"]
    F2 --> H
    H --> G
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Okuma yetkili kullanıcı | "Rapor" | Rapor verisini her açılışta yeniden üretir; dış denetçide denetim ataması aranır |
| 2 | Yönetici / Denetçi | "Özet taslağı oluştur" | Yapay zekâ açıksa model, değilse kural tabanlı taslak; kayda yazmaz |
| 3 | Yönetici / Denetçi | Özeti düzenler, "Özeti kaydet" | Denetimin Yönetici özeti alanına yazar (denetim güncelleme kuralları) |
| 4 | Kullanıcı | "Yazdır / PDF" | Tarayıcı yazdırma; düğmeler çıktıda gizli |

**Rapor bölümleri.**

| Bölüm | İçerik |
|---|---|
| Başlık | Tür, durum, ad, kod, gerçekleşen (yoksa planlanan) tarih aralığı, Genel görüş |
| Yönetici özeti | Kayıtlı özet (yetkiliye düzenlenebilir alan) |
| Amaç, kapsam ve ekip | Amaç, Kapsam, Standartlar (madde sayısıyla), Süreçler, Baş denetçi, Denetçiler, Denetlenenler |
| Özet şeridi | Planlı kontrol, Başarılı, Başarısız, Test edilmeyen, Bulgu (K/Y/O/D dağılımı) |
| Bulgular ve yönetim yanıtları | Önem sırasıyla (Kritik → Düşük, sonra kod): açıklama, Kök neden, Etkilenen maddeler (yalnızca Doğrudan ve Kesin, en çok 20), Sorumlu / hedef, Yönetim yanıtı ("Bekleniyor"), Düzeltici faaliyetler |
| Test sonuçları | Yalnızca planlı kontroller ve denetimdeki son sonuç ("Test edilmedi") |
| Denetim sonucu | Sonuç metni |
| Dipnot | "Bu rapor platformdaki değiştirilemez test sonuçları ve kanıt kayıtlarından üretilmiştir." ve üretim zamanı |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| DNT-İK-61 | Rapor saklanmaz; her açılışta denetim kaydından, dondurulmuş veya güncel plandan ve canlı bulgu/DÖF kayıtlarından üretilir. | Sistem otomatik yapar |
| DNT-İK-62 | Bulgular önem sırasıyla dizilir; etkilenen maddeler yalnızca Doğrudan ve Kesin düzeydir. | Sistem otomatik yapar |
| DNT-İK-63 | Özet sayıları: yanıtı olmayan veya Bekleniyor bulgular "yanıt bekleyen"; gözden geçirilmiş kâğıt ve kabul edilmiş talep sayıları ayrıca verilir. | Sistem otomatik yapar |
| DNT-İK-64 | Yapay zekâ taslağı insan onayı olmadan kayda geçmez; kişi adı içermez; model kapalıysa kural tabanlı taslak döner. | Sistem otomatik yapar (K-025) |
| DNT-İK-65 | Dış denetçi yalnızca atandığı denetimin raporunu açar. | Sistem engeller |

### Kabuller

- `DNT-KB-18` Rapor dosya olarak üretilmez; PDF tarayıcının yazdırma işleviyle alınır.
- `DNT-KB-19` Yönetici özeti denetim kaydının alanıdır; raporun sürümü tutulmaz.

### Varsayımlar

- `DNT-V-14` Rapor denetim tamamlandıktan sonra dağıtılır ve dağıtılan çıktı kurum dışında saklanır. Geçersizse: rapor her açılışta güncel bulgu ve yanıt durumunu gösterdiği için dağıtılan sürüm yeniden üretilemez.

### İstisnalar ve hata durumları

- Atanmamış denetimde dış denetçi "Denetim bulunamadı" alır. Yetkisiz kullanıcı taslak ucunda "Bu işlem için yetkiniz yok" alır; MCP anahtarı "Bu işlem yalnızca kullanıcı oturumuyla yapılabilir".
- Yapay zekâ çağrısı başarısızsa kural tabanlı taslak ve neden notu döner.

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Denetimler (`tdr_audits`) | Yönetici özeti ve sonuç | Yönetici özeti, Denetim sonucu, Genel görüş | Bkz. DNT-AN-08 |
| (Okunan) Bulgular, Düzeltici Faaliyetler, Kontrol Sonuçları, Çalışma Kâğıtları, Kanıt Talepleri | Rapor içeriği | — | Rapor kaydı yok |

### Kontroller, izlenebilirlik ve raporlama

- Özet kaydı denetim `UPDATE` izine yazılır; yapay zekâ kullanımı Bölüm 01'deki kayıtla izlenir. Rapor, test sonuçları için değiştirilemez kayıtlara dayanır (Bölüm 05); bulgu, yanıt ve DÖF canlı kayıttır.

### Diğer süreçlerle bağ ve entegrasyon

- 6.2 denetim kaydı ve plan; 6.4 bulgu ve etki; 6.5 DÖF; Bölüm 05 test sonuçları; Bölüm 01 yapay zekâ.

### Açık noktalar ve öneriler

- `DNT-AN-35` **[Risk]** Rapor anlık hesaplanır, yayımlanmış sürüm saklanmaz; dipnot "değiştirilemez kayıtlardan üretilmiştir" der, ama bulgu, yanıt, DÖF, özet ve (DNT-AN-08) sonuç değişebilir. Öneri: tamamlamada rapor anlık görüntüsü ve SHA-256 ile değişmez kayıt. **Giderildi (2026-12-07):** Rapor, denetim ilk sonuçlandığında ve her düzeltmede yeni sürüm olarak `audit_report_versions` kaydına saklanır ve SHA-256 özetiyle mühürlenir. Rapor ekranı saklanan sürümü verir, mührün tuttuğunu gösterir, eski sürümler seçilerek açılır. Açık denetimin raporu "canlı taslak" dipnotuyla gösterilir (K-048).
- `DNT-AN-36` **[Eksik]** Rapor onayı, dağıtım listesi ve dağıtım kaydı yoktur (ISO 19011 md. 6.5.2). Öneri: "Raporu yayımla" adımı ve alıcı kaydı.
- `DNT-AN-37` **[Eksik]** Test sonuçları tablosu plan dışı test edilen kontrolleri, örnek/istisna sayılarını ve kanıt sürümlerini içermez. Öneri: ek bölüm.

## 6.7 Uygulanabilirlik bildirgesi (SoA)

**Amaç.** Bir standardın her maddesi için uygulanabilirliği, gerekçesini, karşılayan kontrolleri ve son sonuçlarını, istisnaları, dokümanları ve açık bulguları tek tabloda göstermek ve uygulama durumunu türetmek.

**Kapsam.** Dahil: madde uygulanabilirliği ve gerekçesi, SoA ekranı, CSV ve yazdırma, durum türetme. Hariç: madde kütüphanesi ve madde ilişkileri (bkz. Bölüm 05), politika istisnası yaşam döngüsü (bkz. Bölüm 05), izlenebilirlik ekranı (bkz. Bölüm 05, K-043).

**Dayanak.** ISO/IEC 27001:2022 md. 6.1.3 d Uygulanabilirlik bildirgesi; K-015 (madde SoA alanları), K-026 (9).

**Tetikleyiciler.** Standart ekranında "Uygulanabilirlik bildirimi (SoA)"; madde ekranında "Uygulanabilirlik"; "CSV indir", "Yazdır".

**Girdiler / çıktılar.** Girdi: maddeler (uygulanabilir, gerekçe), kontrol eşlemeleri ve son test sonuçları, aktif istisnalar, doküman–madde bağları, açık bulgular ve etkisi. Çıktı: madde başına durum, durum sayaçları, CSV dosyası.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Maddeyi kapsam dışı bırakır, gerekçe yazar | Madde yazma yalnızca Yöneticide |
| Denetçi, Tedarikçi Yöneticisi, Birim Kullanıcısı, Görüntüleyici | SoA'yı görüntüler, CSV alır, yazdırır | Madde okuma |
| Dış denetçi (hesap bayrağı) | — | SoA yolu izinli değil |

### Süreç akışı

```mermaid
flowchart TD
    A["Yönetici: maddeyi uygulanabilir değil işaretler"] --> B{"Gerekçe yazıldı mı?"}
    B -- "Hayır" --> X["Sistem: reddeder"]
    B -- "Evet" --> C["Sistem: maddeyi kaydeder"]
    C --> D["Kullanıcı: Uygulanabilirlik bildirimi açar"]
    D --> E["Sistem: başlık maddelerini atlar, her madde için durumu türetir"]
    E --> F["Kullanıcı: duruma göre süzer, maddeyi açar"]
    F --> G["Kullanıcı: CSV indir veya Yazdır"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Yönetici | Madde ekranında "Uygulanabilirlik": Uygulanabilir, Uygulanabilirlik gerekçesi | Uygulanabilir değilse gerekçe zorunlu |
| 2 | Kullanıcı | Standart ekranından SoA | Satırları ve sayaçları üretir; not: "sertifikasyon kararı değildir" |
| 3 | Kullanıcı | Sayaç düğmeleri (Uygulanıyor, Kısmen, Uygulanmıyor, Kapsam dışı) | Listeyi süzer |
| 4 | Kullanıcı | "CSV indir" | Noktalı virgüllü, UTF-8 BOM'lu `SoA-<kod>-<sürüm>.csv`: Madde, Başlık, Uygulanabilir, Gerekçe, Durum, Kontroller, Son sonuçlar, Dokümanlar, İstisnalar, Açık bulgu |

**Durum türetme.**

| Durum (ekranda) | Koşul |
|---|---|
| Kapsam dışı | Madde uygulanabilir değil |
| Uygulanmıyor | Uygulanabilir, etkin kontrolü yok |
| Uygulanıyor | Etkin kontrollerin hepsinin son sonucu Başarılı ve maddeyi Doğrudan/Kesin etkileyen açık bulgu yok |
| Kısmen | Diğer durumlar: test edilmemiş veya başarısız/belirsiz kontrol var, ya da Doğrudan/Kesin etkileyen açık bulgu var |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| DNT-İK-66 | Uygulanabilir olmayan madde gerekçe ister. | Sistem engeller |
| DNT-İK-67 | Alt maddesi olan ve türü boş, Kontrol ailesi, İşlev, Kategori veya Madde olan başlık maddeleri, kendilerine kontrol eşlenmemişse SoA satırı olmaz. | Sistem otomatik yapar |
| DNT-İK-68 | Yalnızca etkin kontroller sayılır; "son sonuç" kontrolün kaynağı ve denetimi ne olursa olsun en son test sonucudur. | Sistem otomatik yapar |
| DNT-İK-69 | Satırdaki açık bulgu sayısı maddeyi her düzeyde etkileyen açık bulgulardır; durum yalnızca Doğrudan ve Kesin etkide düşer. | Sistem otomatik yapar |
| DNT-İK-70 | İstisnalar, satırdaki kontrollerin geçerli politika istisnalarıdır. | Sistem otomatik yapar |
| DNT-İK-71 | Kütüphane yeniden kurulduğunda kurumun uygulanabilirlik kararları korunur. | Sistem otomatik yapar (K-023) |

### Kabuller

- `DNT-KB-20` SoA saklanmaz; her açılışta türetilir ve sertifikasyon kararı değildir (K-026 (9)).
- `DNT-KB-21` SoA standart başınadır; yalnızca ISO/IEC 27001 Ek A için değil her standart için üretilir.

### Varsayımlar

- `DNT-V-15` Kontroller düzenli test edilir. Geçersizse: yıllar önceki bir Başarılı sonuç maddeyi "Uygulanıyor" gösterir.

### İstisnalar ve hata durumları

- "Uygulanabilir olmayan madde için gerekçe yazın (uygulanabilirlik bildirimi)". Dış denetçi SoA'da "Dış denetçi hesabı bu işleme yetkili değil" alır.

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Maddeler (`tdr_clauses`) | SoA alanları | Uygulanabilir, Uygulanabilirlik gerekçesi, Madde türü, Üst madde | Değişebilir (Yönetici) |
| (Okunan) Kontrol eşlemesi, Kontrol Sonuçları, Dokümanın karşıladığı maddeler, Politika İstisnaları, Bulgular | Türetme girdisi | — | — |

### Kontroller, izlenebilirlik ve raporlama

- Uygulanabilirlik değişikliği madde `UPDATE` izine yazılır. Sağlık kontrolü: "Kontrolle karşılanmayan uygulanabilir maddeler". Uyum Panosu madde kapsamasında kapsam dışı maddeler sayılmaz (bkz. Bölüm 05).

### Diğer süreçlerle bağ ve entegrasyon

- Bölüm 05 kontrol, test sonucu, istisna, madde ilişkileri; Bölüm 08 doküman–madde bağı; 6.4 bulgu etkisi.

### Açık noktalar ve öneriler

- `DNT-AN-38` **[Eksik]** SoA'nın onayı, sürümü ve dahil etme gerekçesi alanı yoktur (ISO/IEC 27001 md. 6.1.3 d). Öneri: SoA anlık görüntüsü, onaylayan ve tarih; madde için dahil etme gerekçesi.
- `DNT-AN-39` **[Risk]** SoA CSV hücreleri formül enjeksiyonuna karşı korunmaz; izlenebilirlik CSV'si korunur (K-043). Öneri: aynı koruma işlevini kullanın. **Giderildi (2026-12-07):** SoA ve diğer bütün dışa verilen CSV'ler ortak `files.SafeCsv` yazıcısını kullanır.
- `DNT-AN-40` **[Eksik]** Son sonucun yaşı dikkate alınmaz; test sıklığı geçmiş kontrol de "Uygulanıyor" sayılır. Öneri: sıklığa göre gecikmiş testte "Kısmen".
- `DNT-AN-41` **[Karar bekliyor]** Dış denetçi SoA'yı göremez (yol listesinde yok); belgelendirme denetiminde SoA temel girdidir. Öneri: atanmış denetimin standartları için SoA yolunu açın.

## 6.8 Sertifika yönetimi

**Amaç.** Kurumun yönetim sistemi sertifikalarını (belgelendirme kuruluşu, kapsam, geçerlilik, gözetim denetimi) izlemek ve yaklaşan tarihleri hatırlatmak.

**Kapsam.** Dahil: Sertifikalar kaydı, tarih kuralları, hatırlatma, takvim ve sağlık kontrolü. Hariç: belgelendirme denetiminin yürütülmesi (6.2, tür "Belgelendirme").

**Tetikleyiciler.** Kullanıcı kaydı; günlük hatırlatma işi.

**Girdiler / çıktılar.** Girdi: belge bilgisi, sertifika belgesi (kanıt), son belgelendirme/gözetim denetimi. Çıktı: `SRT-` kaydı, hatırlatma, takvim olayları.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici, Denetçi | Sertifikayı kaydeder ve günceller | Sertifika yazar |
| Tedarikçi Yöneticisi, Birim Kullanıcısı, Görüntüleyici | Okur | Okuma |
| Dış denetçi (hesap bayrağı) | Tüm sertifikaları okur | Okuma (bkz. DNT-AN-45) |
| Sertifika sahibi (`owner`, kayıt görevi) | Hatırlatmayı alır, yenilemeyi izler | Yetki vermez |

### Süreç akışı

```mermaid
flowchart TD
    A["Denetçi: sertifikayı kaydeder"] --> B{"Tarihler geçerli mi?"}
    B -- "Hayır" --> X["Sistem: reddeder"]
    B -- "Evet" --> C["Sistem: SRT kodu, Geçerli"]
    C --> D["Sistem: günlük iş tarihleri tarar"]
    D --> E{"Geçerlilik sonu veya gözetim uyarı süresi içinde mi?"}
    E -- "Evet" --> F["Sistem: sahibine ayda bir hatırlatma"]
    E -- "Hayır" --> D
    C --> G["Sistem: takvimde geçerlilik sonu ve gözetim denetimi"]
    F --> H["Denetçi: yenilemede tarihleri ve durumu günceller"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Yönetici / Denetçi | Başlık, Standart, Şirket, Belgelendirme kuruluşu, Sertifika no, Kapsam, Veriliş tarihi, Geçerlilik sonu, Sonraki gözetim denetimi, Kanıt, Son belgelendirme / gözetim denetimi, Sahip | Tarih biçimi; geçerlilik sonu veriliş tarihinden sonra |
| 2 | Sistem | Günlük hatırlatma | Geçerli sertifikada geçerlilik sonu veya gözetim tarihi bugün + `certification.warning_days` içindeyse sahibine `certification.expiring` (tarih ve ay başına bir kez) |
| 3 | Sistem | Takvim ve sağlık | Geçerlilik sonu ve gözetim olayları; "{n} gün içinde süresi dolan sertifikalar" (n: `certification.warning_days`) |
| 4 | Yönetici / Denetçi | Yenileme, askıya alma, geri çekilme | Tarihleri ve durumu elle günceller |

### Durumlar ve geçişler

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Geçerli | Belge yürürlükte; hatırlatma ve takvime girer | Yönetici, Denetçi | — |
| Askıda | Belgelendirme kuruluşu askıya aldı | Yönetici, Denetçi | Kural yok |
| Süresi doldu | Geçerlilik sonu geçti | Yönetici, Denetçi | Kendiliğinden olmaz |
| Geri çekildi | Belge iptal | Yönetici, Denetçi | Kural yok |

Geçişler kısıtsızdır; durum diyagramı tanımlı değildir.

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| DNT-İK-72 | Geçerlilik sonu zorunludur; tarihler YYYY-AA-GG; geçerlilik sonu veriliş tarihinden sonra olmalıdır. | Sistem engeller |
| DNT-İK-73 | Geçerli sertifikada geçerlilik sonu veya gözetim tarihi uyarı süresine girince sahibine hatırlatma gider; aynı tarih için ayda bir. | Politika parametresi (`certification.warning_days`, 90) |
| DNT-İK-74 | Sağlık kontrolü uyarı süresi içinde süresi dolan geçerli sertifikaları listeler; süre hatırlatmayla aynı politikadır. | Sistem uyarır / politika parametresi (`certification.warning_days`, 90; DNT-AN-43) |
| DNT-İK-75 | Yalnızca Yönetici ve Denetçi yazar; kod sunucuda üretilir. | Sistem engeller |

### Kabuller

- `DNT-KB-22` Sertifika durumu elle izlenir; belgelendirme kuruluşundan otomatik bilgi alınmaz.

### Varsayımlar

- `DNT-V-16` Sertifika ve gözetim tarihleri belgelendirme kuruluşunun belgesinden doğru girilir ve sahibi atanır. Geçersizse: hatırlatma yanlış zamanda veya hiç gitmez (sahipsiz kayıtta e-posta gitmez; yalnızca Teams açıksa kanala düşer).

### İstisnalar ve hata durumları

- "Geçerlilik sonu geçerli bir YYYY-AA-GG tarihi olmalı", "Geçerlilik sonu veriliş tarihinden sonra olmalı", "Zorunlu alan eksik: expires_on".

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Sertifikalar (`tdr_certifications`) | Belge takibi | Standart, Şirket, Belgelendirme kuruluşu, Sertifika no, Kapsam, Veriliş tarihi, Geçerlilik sonu, Sonraki gözetim denetimi, Durum, Kanıt, Son belgelendirme / gözetim denetimi, Sahip, Notlar | Değişebilir / `SRT-` |

### Kontroller, izlenebilirlik ve raporlama

- Denetim izi: genel `CREATE`/`UPDATE`. GRC takvimi: "— geçerlilik sonu" ve "— gözetim denetimi" olayları. Sağlık kontrolü ve hatırlatma (e-posta ve varsayılan olarak Teams).

### Diğer süreçlerle bağ ve entegrasyon

- 6.3 kanıt (sertifika belgesi); 6.2 belgelendirme türündeki denetim (elle bağ); Bölüm 01 bildirim kuyruğu ve takvim.

### Açık noktalar ve öneriler

- `DNT-AN-42` **[Eksik]** Durum Süresi doldu'ya kendiliğinden geçmez; tarih geçtikten sonra da hatırlatma ayda bir sürer. Öneri: günlük işte durum güncellemesi.
- `DNT-AN-43` **[Çelişki]** Hatırlatma `certification.warning_days` politikasını, sağlık kontrolü sabit 90 günü kullanır. Öneri: ikisi de politikayı okusun. **Giderildi (2026-12-08):** Sağlık kontrolü de `certification.warning_days` politikasını okur; başlık süreyi gösterir (DNT-İK-74, K-061 md. 6). Test: `tests/test_bolum06_10_celiski.py` (SertifikaUyarisi).
- `DNT-AN-44` **[Eksik]** Gözetim tarihinin veriliş–geçerlilik aralığında olması, son denetimin "Belgelendirme" türünde olması ve kanıtın görünürlüğü denetlenmez; tamamlanan belgelendirme denetimi sertifikayı güncellemez. Öneri: tarih ve tür kuralları, denetim tamamlanınca sertifikaya bağ.

## 6.9 Dış denetçi erişimi ve denetim arşivi

**Amaç.** Dış denetçiye süreli, salt okunur ve yalnızca atandığı denetimlerle sınırlı erişim vermek; geçmiş denetimlerde hangi kontrolün test edildiğini, sonucunu ve sunulan kanıt sürümünü madde veya konuyla bulmak.

**Kapsam.** Dahil: dış denetçi bayrağı, erişim sonu, denetim ataması, yol ve satır sınırlaması, oturum geçersizleşmesi; "Denetim Arşivi" araması, denetim çalışma alanındaki "Geçmiş" sekmesi, kontrol başına geçmiş sonuçlar. Hariç: kullanıcı ve rol yönetimi genel kuralları, platform erişim gözden geçirmesi (bkz. Bölüm 01).

**Dayanak.** ISO 19011:2018 md. 6.6 Denetimin tamamlanması (denetim kayıtlarının saklanması); K-022 (arşiv), K-026 (10) (dış denetçi).

**Tetikleyiciler.** Yönetici "Erişim süresi / dış denetçi"; kullanıcı arşivde arama, madde ekranında "Denetim geçmişi", çalışma alanında "Geçmiş" sekmesi ve "Arşivde ara →"; erişim sonunun geçmesi.

**Girdiler / çıktılar.** Girdi: kullanıcı, erişim sonu, denetim listesi; arama metni, standart, madde, tarih aralığı. Çıktı: kapsamlı oturum; denetim kartları, sürekli izleme sonuçları, kanıt kütüphanesi, denetim dışı bulgular.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Hesabı dış denetçi yapar, erişim sonunu ve denetimleri atar | Kullanıcı yönetimi yalnızca Yöneticide |
| Dış denetçi (hesap bayrağı) | Atandığı denetimleri, bulgularını, kanıtlarını, talepleri, çalışma kâğıtlarını, raporu okur | Salt okunur; izinli yol listesi + satır süzgeci |
| Yönetici, Denetçi, Tedarikçi Yöneticisi, Birim Kullanıcısı, Görüntüleyici | Arşivde arar; geçmişi görür | Test sonucu okuma (tüm roller), insan oturumu |
| MCP anahtarı | — | Arşiv yalnızca insan oturumuyla |

### Süreç akışı

```mermaid
flowchart TD
    A["Yönetici: erişim sonu, dış denetçi işareti, denetimleri seçer"] --> B{"Erişim sonu var mı?"}
    B -- "Hayır" --> X["Sistem: Dış denetçi hesabı süreli olmalı"]
    B -- "Evet" --> C["Sistem: erişimi ve atamaları kaydeder"]
    C --> D["Dış denetçi: oturum açar, Denetimler ekranına yönlenir"]
    D --> E["Sistem: yalnızca izinli yollara ve atanmış denetimlere izin verir"]
    E --> F{"Erişim sonu geçti mi?"}
    F -- "Evet" --> G["Sistem: oturum açılamaz, açık oturum geçersiz"]
    F -- "Hayır" --> E
    H["Kullanıcı: arşivde madde kodu veya konu arar"] --> I["Sistem: maddeleri, eşli kontrolleri, sonuçları ve dondurulmuş kanıtları bulur"]
    I --> J["Sistem: denetim başına gruplar, kısıtlı kanıtı gizler"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Yönetici | Kullanıcılar → "Erişim süresi / dış denetçi": Erişim sonu, "Dış denetçi (salt okunur, denetim kapsamlı)", "Görebileceği denetimler" | Dış denetçi için erişim sonu zorunlu; kendi hesabına uygulanamaz; geçmiş tarih verilirse açık oturumlar silinir |
| 2 | Dış denetçi | Oturum açar | Kaynak dışı menü öğelerinden yalnızca Yardım görünür; kaynak menüleri ve düğmeler meta veriden çizilir, dış denetçi bayrağıyla süzülmez (bkz. DNT-AN-50) |
| 3 | Sistem | Her istek | GET dışı istek (çıkış ve parola değişimi hariç) ve izinli liste dışı yol 403; denetim, bulgu, test sonucu, talep ve kâğıt listeleri atanmış denetimle süzülür; kanıt yalnızca atanmış denetime bağlıysa görünür |
| 4 | Sistem | Erişim sonu | Ertesi gün oturum açma "Hesabınızın erişim süresi doldu; yöneticinize başvurun" ile reddedilir; açık oturum 401 alır |
| 5 | Kullanıcı | "Denetim Arşivi": madde kodu veya konu, standart süzgeci; örnek çipleri (A.5.19, ISO 27001 5.22, 8.3.4, yedekleme …) | Kod biçimi tanınırsa madde araması, değilse metin araması (İK-80) |
| 6 | Sistem | Sonuç | Şerit (Denetim, Test sonucu, Kanıt, Bulgu); "Eşleşen maddeler", denetim kartları (sonuçlar, dondurulmuş kanıt sürümü ve SHA-256, denetime bağlı diğer kanıtlar, bulgular), "Denetim dışı sürekli izleme sonuçları", "Kanıt kütüphanesi" (Kullanıldığı denetimler), "Denetim dışı bulgular" |
| 7 | Kullanıcı | Çalışma alanında "Geçmiş" sekmesi, kontrol kartında "Geçmiş (n)" | Aynı kapsamın önceki denetimleri ve kontrol başına geçmiş sonuçlar |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| DNT-İK-76 | Dış denetçi hesabı süreli olmalıdır; Yönetici kendi hesabını süreli veya dış denetçi yapamaz; erişim sonu geçen hesap oturum açamaz, açık oturumu geçersizdir. | Sistem engeller (K-026 (10)) |
| DNT-İK-77 | Dış denetçi yalnızca GET isteği yapar (çıkış ve parola değişimi hariç) ve yalnızca izinli yolları kullanır: denetim listesi, kaydı, bağlamı, raporu, entegre planı; bulgu, bağlamı, etkisi; kanıt, bağlamı, dosyası; test sonucu ve bağlamı; kanıt talepleri, çalışma kâğıtları, sertifikalar; standart, madde ağacı, madde, kontrol. Kontrollerden yalnızca atandığı denetimlerde geçenleri (test sonucu, dondurulmuş plan, kapsam maddesine eşleme, bulgu), sertifikalardan yalnızca son denetimi atandığı denetim olanları görür; çalışma alanındaki "Kapsamdaki diğer açık bulgular" ona boş döner (DNT-AN-46, K-061). | Sistem engeller (satır süzgeci) |
| DNT-İK-78 | Denetim, bulgu, test sonucu, kanıt talebi ve çalışma kâğıdı listeleri ve kayıtları yalnızca atanmış denetimlerin satırlarını verir; atanmamış kayıt "bulunamadı" döner. | Sistem engeller (satır süzgeci) |
| DNT-İK-79 | Dış denetçi kanıtı yalnızca atanmış denetime bağlıysa görür ve indirir (gizlilik sınıfına bakılmaz). | Sistem engeller / izin verir (bkz. DNT-AN-22) |
| DNT-İK-80 | Arşiv sorgusu: baştaki "madde", "md.", "clause", "kontrol" atılır; sondan geriye ilk kod biçimli parça madde kodu, öncesi standart metnidir; "A.5.19" ile "5.19" aynı maddeyi ve alt maddelerini bulur; standart metninin her parçası standart kodu veya adında geçmelidir; kod yoksa metin madde başlığı/metni, kontrol adı/açıklaması/kodu, test ayrıntısı, denetim adı/kapsamı/amacı/sonucu, bulgu başlığı ve kanıt başlığı/açıklamasında aranır. | Sistem otomatik yapar |
| DNT-İK-81 | Arşivde en az 2 karakterlik sorgu, standart veya madde gerekir; en çok 600 test sonucu, 300 kanıt, 300 bulgu, 200 metin eşleşen madde (yalnızca standart seçilince 400), 60 izleme sonucu, 100 denetim dışı bulgu döner; test sonucu sınırı aşılırsa uyarı verilir. Tarih süzgeci yalnızca test sonuçlarına uygulanır. | Sistem otomatik yapar |
| DNT-İK-82 | Arşivde kısıtlı kanıtın başlığı "Kısıtlı kanıt", dosya adı boş gösterilir; sürüm ve SHA-256 görünür; kanıt kütüphanesi görünürlük kuralıyla süzülür. | Sistem engeller (K-022) |
| DNT-İK-83 | Denetim geçmişi: aynı madde, süreç veya test edilen kontrolü paylaşan, iptal edilmemiş ve başlangıcı bu denetimden sonra olmayan en çok 30 denetim; kontrol başına diğer denetimlerden ve izlemeden en çok 8 sonuç. | Sistem otomatik yapar |
| DNT-İK-84 | Arşiv ve geçmiş yalnızca okur; dış denetçi arşiv ve geçmiş yollarını kullanamaz. | Sistem engeller |

### Kabuller

- `DNT-KB-23` Dış denetçi rol değil, hesaba konan bayraktır; yazma engeli yol düzeyinde uygulanır (K-026 (10)).
- `DNT-KB-24` Arşiv yeni kayıt tutmaz; değiştirilemez test sonuçları ve onlara dondurulmuş kanıt sürümlerinden okur (K-022).

### Varsayımlar

- `DNT-V-17` Yönetici dış denetçiye yalnızca gereken denetimleri ve kısa erişim süresi atar. Geçersizse: dış denetçi gereğinden çok denetimin bulgu ve kanıtına (kısıtlı dahil) erişir.
- `DNT-V-18` Kontroller maddelere eşlenmiştir. Geçersizse: madde kodu araması eşli kontrol bulamaz, geçmiş sonuçlar görünmez ("Madde kontrollerle eşlenmemişse sonuç görünmez").

### İstisnalar ve hata durumları

- "Dış denetçi hesabı bu işleme yetkili değil" (403), "Denetim bulunamadı", "Bulgu bulunamadı", "Kanıt bulunamadı". "Dış denetçi hesabı süreli olmalı (erişim sonu tarihi)", "Kendi hesabınızı süreli veya dış denetçi yapamazsınız", "Bulunamayan denetim seçildi", "Erişim sonu YYYY-AA-GG olmalı".
- Arşiv: "standard_id ve clause_id tamsayı olmalı", "Madde bulunamadı"; sonuç yoksa "Kayıt bulunamadı".

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Kullanıcı erişim süresi (`tdr_user_access`) | Süre ve dış denetçi bayrağı | Kullanıcı, Erişim sonu, Dış denetçi, Not, Güncelleyen | Değişebilir (Yönetici) |
| Dış denetçinin denetimleri (`tdr_user_audits`) | Atama | Kullanıcı, Denetim, Atayan, Atama zamanı | Değişebilir (küme yerine koyma) |
| (Okunan) Kontrol Sonuçları, Çalışmaya bağlı kanıt sürümleri, Denetimler, Kanıtlar, Bulgular | Arşiv içeriği | — | Test sonucu ve kanıt sürümü değişmez |

### Kontroller, izlenebilirlik ve raporlama

- Kullanıcı güncellemesi (erişim, bayrak, denetimler) `UPDATE` izine yazılır; dış denetçinin kanıt indirmesi `DOWNLOAD` olarak izlenir. Rol ve yetki matrisi dış denetçiyi özel kimlik olarak listeler; dış denetçi matrisi göremez. Platform erişim gözden geçirmesi dış denetçi hesaplarını işaretler (bkz. Bölüm 01).

### Diğer süreçlerle bağ ve entegrasyon

- 6.2–6.6 kayıtlarının okunması; Bölüm 01 kimlik, oturum ve erişim gözden geçirmesi; Bölüm 05 test sonuçları ve madde ekranındaki "Denetim geçmişi".

### Açık noktalar ve öneriler

- `DNT-AN-45` **[Risk]** Test sonucu bağlam ucu satır süzgecini uygulamaz: dış denetçi atanmadığı denetimin test sonucunu ayrıntı, tanım ve kaynak bilgisiyle okur; aynı kaydın düz ucu "bulunamadı" döner (doğrulandı). Öneri: bağlam ucunda `can_read` denetimi. **Giderildi (2026-12-07):** Bağlam ucu kayıt okuma kuralını uygular; dış denetçi atanmadığı denetimin test sonucunda "bulunamadı" alır.
- `DNT-AN-46` **[Çelişki]** K-026 (10) dış denetçinin göreceklerini sayar; kod ayrıca tüm sertifikaları ve kararda sayılmayan kontrol kütüphanesini (tüm kontroller) açar, çalışma alanındaki "Kapsamdaki diğer açık bulgular" başka denetimlerin bulgularını gösterir (doğrulandı). Denetçi kılavuzu "yalnızca atandığı denetimleri, kanıtlarını ve bulgularını görür" der. Öneri: sertifikaları ve diğer bulguları dış denetçide süzün veya kararı güncelleyin. **Giderildi (2026-12-08):** Dış denetçi kontrol kütüphanesinden yalnızca atandığı denetimlerde geçen kontrolleri, sertifikalardan yalnızca son denetimi atandığı denetim olanları görür; "Kapsamdaki diğer açık bulgular" ona boş döner ve ekranda gösterilmez. K-026 (10) K-061 md. 5 ile tamamlandı; Denetçi ve Yönetici kılavuzları görünürlük listesini verir (DNT-İK-77). Test: `tests/test_bolum06_10_celiski.py` (DisDenetciGorunurlugu).
- `DNT-AN-47` **[Risk]** Dış denetçi bayrağı role bağlı değildir; Görüntüleyici rolündeki hesap da dış denetçi olur (doğrulandı). Rol ve yetki matrisi "Denetçi rolüyle açılır" der. Öneri: bayrakta rolü Denetçi'ye sabitleyin. **Giderildi (2026-12-07):** İşaret yalnızca Denetçi rolüne verilir ve işaretli hesabın rolü değiştirilemez. Rolü Denetçi olmayan dış denetçi hesabı oturum açamaz (K-045).
- `DNT-AN-48` **[Eksik]** Dış denetçinin okuma işlemleri (indirme dışında) izlenmez; erişim sonu yaklaşırken hatırlatma yoktur. Öneri: dış denetçi için okuma izi ve süre bitimi bildirimi.
- `DNT-AN-49` **[Eksik]** Arşivde tarih süzgeci yalnızca test sonuçlarına uygulanır; denetimler, bulgular ve kanıtlar süzülmez. Sınır aşımı yalnızca test sonuçları için bildirilir. Öneri: süzgeci tüm bölümlere uygulayın, her bölümde kesilme uyarısı.
- `DNT-AN-50` **[Eksik]** Meta veri ucu dış denetçi bayrağını dikkate almaz: Denetçi rolündeki dış denetçiye kaynak menüleri (ör. Tedarikçiler, Riskler) ve yazma düğmeleri ("+ Yeni", "Düzenle") görünür, işlem sunucuda 403 ile reddedilir; arayüzdeki dış denetçi menü süzgeci yalnızca kaynak dışı ekranlara uygulanır. Öneri: meta veride dış denetçi için izinli kaynakları ve `can_write` yanlış değerini döndürün.

## 6.10 İzlenebilirlik

| Alt süreç | Kod (modül / kaynak) | Kararlar | Kılavuz |
|---|---|---|---|
| 6.1 Denetim evreni ve yıllık plan | `assurance.py`: `audit_universe`, `audit_plans`, `audit_plan_items`, `priorities`, `generate_plan`, `approve_plan`, `start_item`; `insights.py` sağlık kontrolü; `static/assurance.js` "Denetim Planı" | K-026 (5) | 13-denetci "1. Yıllık plan" |
| 6.2 Denetim yürütme | `grc.py`: `audits`, `audit_standards/clauses/processes`, `audit_plan`, `_save_audit`, `audit_context_data`, `planned_controls`; `grc_library.py`: `integrated_data`, `common_control`; `assurance.py`: `workpapers`, tamamlama engelleri; `static/grc.js` denetim çalışma alanı, `static/app.js` denetim formu | K-015, K-023 (4), K-026 (2), K-038 | 13-denetci "2. Denetimi kurmak", "4. Test etmek", "5. Çalışma kâğıtları"; 22 "Denetim" |
| 6.3 Kanıt talebi ve kanıt | `assurance.py`: `evidence_requests`, `bulk_requests`, `submit`, `review`, `cancel`, `overdue_requests`; `grc.py`: `evidence`, `evidence_files`, `evidence_blobs`, kanıt bağlantıları, `evidence_filter`, `store_file`, `download`; `files.py`; `static/assurance.js`, `static/app.js` | K-015 (4a), K-022, K-026 (1) | 13-denetci "3. Kanıt istemek"; 22 "Kanıtlar" |
| 6.4 Bulgu yönetimi | `grc.py`: `findings`, `_finding_rules`, `record_execution` (otomatik bulgu), `finding_context`; `grc_library.py`: `impact`, `finding_impact_data`, `findings_for_clause`; `assurance.py`: `request_response`, `respond`; `static/app.js`, `static/assurance.js`, `static/grc.js` | K-015 (4b, 4c), K-023 (3), K-026 (3), K-043 | 13-denetci "6. Bulgular"; 22 "Bulgular ve düzeltici faaliyetler" |
| 6.5 DÖF ve takip | `grc.py`: `grc_actions`, `_action_rules`, `_action_scope`; `access_reviews.py`: `push_action`, `pull_status`; `insights.py` İşlerim; `static/app.js` | K-015 (4b), K-027 | 13-denetci "7. DÖF"; 22 "Bulgular ve düzeltici faaliyetler" |
| 6.6 Denetim raporu | `assurance.py`: `report_data`, `report`, `report_draft`; `ai.py`: `report_draft`; `static/assurance.js` "Denetim raporu" | K-025, K-026 (4) | 13-denetci "8. Rapor ve tamamlama" |
| 6.7 SoA | `compliance.py`: `soa_data`, `soa`; `grc.py`: `clauses`, `_clause_rules`; `static/assurance.js` "Uygulanabilirlik Bildirimi" | K-015, K-023, K-026 (9) | 22 "Standart kütüphanesi ve çapraz eşleme"; 13-denetci "Uyum çalışmaları" |
| 6.8 Sertifika yönetimi | `assurance.py`: `certifications`, `_cert_rules`, `certification_reminders`; `insights.py` takvim ve sağlık kontrolü | — | 22 "Sertifikalar" |
| 6.9 Dış denetçi ve arşiv | `auth.py` (`external`, `access_of`, `require_audit`), `http.py` (`EXTERNAL_PATHS`), `accounts.py` (`user_access`, `user_audits`), `login.py` (`_set_access`), `grc.py` (`audit_scoped`, `evidence_visible`), `grc_archive.py` (`search`, `audit_history`); `static/pages.js` "Denetim Arşivi" | K-022, K-026 (10) | 13-denetci "Denetim arşivi", "Dış denetçi hesabı"; 22 "Denetim" |
