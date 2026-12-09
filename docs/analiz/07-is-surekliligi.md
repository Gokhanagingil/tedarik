# 07. İş sürekliliği ve kriz yönetimi

> Özet: Bu bölüm `continuity` modülünün beş alt sürecini anlatır: iş etki analizi (BİA), süreklilik stratejisi ve
> planları, tatbikat programı ve tatbikat bulguları, kriz yönetimi modu ve BİA üzerinden tedarikçi bağımlılığı.
> Süreçler ISO 22301:2019 md. 8.2.2, 8.2.3, 8.3, 8.4, 8.4.2, 8.5 ve 8.6'ya, tasarım kararları K-020 (iş sürekliliği) ve
> K-027 (kriz modu, ServiceNow görev eşlemesi) kararlarına dayanır. Kriz için ServiceNow'da görev açılmaz; ServiceNow'a
> yazma yalnızca tatbikat bulgusundan doğan DÖF üzerinden mümkündür.

## 7.0 Bölüm bağlamı

**Alt süreçler ve bağları**

- **7.1 İş etki analizi:** süreç bazında zamana bağlı etki matrisi; MTPD ve kritiklik türetilir, RTO/RPO/MBCO girilir;
  CMDB uygulaması, tedarikçi ve risk bağımlılıkları, yapılandırılmış kaynak gereksinimleri; dört gözle onay veya
  gerekçeli iade, onay anı sürüm görüntüsü, revizyon, yıllık gözden geçirme; süreç ve şirket başına tek geçerli BİA.
- **7.2 Süreklilik stratejisi ve planları:** plan türü, kapsadığı BİA'lar, strateji seçenekleri, kurtarılacak
  uygulamalar, dört aşamalı adımlar; onaya gönderme, dört gözle onay veya iade, onay anı sürüm görüntüsü; revizyonda
  sürüm artar.
- **7.3 Tatbikat programı ve bulgular:** dönemlik tatbikat programı; onaylı plan bazında tatbikat, BİA RTO'sundan
  türeyen hedef süre, katılımcı ve yanıt, sonuç ve alınan dersler, başarısız sonucun plana geri beslenmesi;
  tatbikattan GRC bulgusu (DÖF akışı Bölüm 06).
- **7.4 Kriz yönetimi:** onaylı planların adımları hedef zamanlı görevlere dönüşür; plan dışı görev, yeniden atama,
  atama ve gecikme bildirimi; etkilenen BİA'ların RTO geri sayımı; değiştirilemez kriz günlüğü, üst uyarı bandı,
  bildirim; kayıp olayı ve ITSM kaydı bağı; kapanışta olay sonrası rapor ve "gerçek olay" tatbikatı (7.3'e geri
  besleme).
- **7.5 Tedarikçi bağımlılığı:** BİA–tedarikçi bağı, tedarikçinin RTO taahhüdü ve alternatifi, açık riskleri, CI
  üzerinden dolaylı bağımlılık; Firma 360 "Süreklilik" sekmesi. Tedarikçi kaydı ve ilişki yönetimi bkz. Bölüm 02.

Komşu bölümler: süreç kataloğu, doküman ve CMDB (bkz. Bölüm 08), kurumsal risk kaydı (bkz. Bölüm 04), bulgu ve DÖF
(bkz. Bölüm 06), tedarikçi (bkz. Bölüm 02), ortak işleyiş: rol/yetki, politika parametreleri, bildirim, İşlerim, GRC
Takvimi, sağlık kontrolü (bkz. Bölüm 01), veri soy kütüğü etki analizi (bkz. Bölüm 09).

```mermaid
flowchart LR
    P08["Bölüm 08: süreç, CMDB CI ve maruziyet, doküman"] --> S71
    P04["Bölüm 04: risk kaydı"] --> S71
    P02["Bölüm 02: tedarikçi ve angajman"] --> S75
    S71["7.1 İş etki analizi"] --> S72["7.2 Süreklilik planları"]
    S75["7.5 Tedarikçi bağımlılığı"] --> S71
    S72 --> S73["7.3 Tatbikat ve bulgular"]
    S72 --> S74["7.4 Kriz yönetimi"]
    S74 -->|"gerçek olay tatbikatı"| S73
    S73 -->|"tatbikat bulgusu"| P06["Bölüm 06: bulgu ve DÖF"]
    P06 -->|"isteğe bağlı görev"| SN["ServiceNow görev tablosu"]
    S71 --> P01["Bölüm 01: İşlerim, GRC Takvimi, sağlık kontrolü, pano"]
    S72 --> P01
    S73 --> P01
    S74 -->|"e-posta, Teams, üst bant"| P01
    S71 -->|"BİA (uygulama) bağı"| P09["Bölüm 09: soy kütüğü etki analizi"]
```

**Ortak noktalar**

- Modül `continuity` adıyla açılır; CMDB (`cmdb`) ve GRC (`grc`) modülleri açık değilse uygulama başlamaz
  (`REQUIRES`). Kriz modu aynı modülün parçasıdır (`crisis.py`).
- Tüm süreklilik kayıtlarını her sistem rolü okur (kaynakta `read_roles` tanımlı değil). Dış denetçi hesabı bu
  ekranlara erişemez; MCP anahtarının hiçbir süreklilik kaynağında izni yoktur.
- Kayıt düzeyindeki görevler (sahip, hazırlayan, onaylayan, adım/görev sorumlusu, tatbikatı yöneten, kriz lideri)
  kayıttaki metin alanlarıdır; sistem rolü değildir. Yetkiyi sistem rolü belirler; kayıt düzeyindeki görev yalnızca
  dört göz denetiminde, İşlerim listelerinde ve kriz görevi güncellemesinde kullanılır.
- Silme uç noktası yoktur (K-009); kayıtlar durum alanıyla kapatılır.
- Bölümde kullanılan politika parametreleri (Yönetici, Sistem parametreleri ekranından değiştirir):

| Parametre | Varsayılan | Kullanıldığı yer |
|---|---|---|
| `bcm.intolerable_level` | 4 | MTPD türetimi (7.1) |
| `bcm.criticality_hours` | Kritik ≤ 4, Yüksek ≤ 24, Orta ≤ 72 saat | Süreç kritikliği (7.1) |
| `bcm.exercise_months` | 12 | Tatbikat aralığı (7.2, 7.3) |
| `bcm.review_months` | 12 ay (1–36) | BİA ve plan gözden geçirme aralığı (7.1, 7.2; K-056) |
| `bcm.offline_copy_days` | 90 gün | Kriz el kitabının tazeliği (7.2; K-056) |
| `bcm.single_valid_bia` | açık | Süreç ve şirket başına tek geçerli BİA (7.1; K-069) |
| `bcm.plan_required_fields` | kapsam, devreye alma ölçütü, strateji, ekip, iletişim | Plan onay ön koşulu (7.2; K-069) |
| `bcm.plan_bia_required_types` | İş sürekliliği, Felaket kurtarma, Salgın planı | Kapsamda onaylı BİA koşulu ve uygulama tutarlılığı uyarısı (7.2; K-069) |
| `bcm.exercise_finding_roles` | Yönetici, Denetçi, Tedarikçi Yöneticisi | Tatbikattan bulgu açabilen roller (7.3; K-069) |
| `notify.events` | `crisis.declared`, `crisis.closed`: e-posta ve Teams açık; `crisis.task_assigned`, `crisis.task_overdue`, `bcm.approval`, `bcm.exercise_feedback`: e-posta açık (K-069) | Kriz bildirimi (7.4), BİA ve plan onay akışı (7.1, 7.2), tatbikat geri beslemesi (7.3) |
| `servicenow.tasks` | kapalı | DÖF'ün ServiceNow görevi (bkz. Bölüm 06) |

## 7.1 İş etki analizi

**Amaç.** Bir sürecin kesintisinin zamanla büyüyen etkisini ölçmek; azami tolere edilebilir kesinti süresini (MTPD) ve
süreç kritikliğini türetmek; kurtarma süresi hedefi (RTO), kabul edilebilir veri kaybı (RPO) ve asgari hizmet
seviyesini (MBCO) belirlemek; sürecin uygulama ve risk bağımlılıklarını kaydetmek; analizi dört gözle onaylayıp
dönemsel gözden geçirmek.

**Kapsam.** Dahil: BİA kaydı, etki matrisi, uygulama (CMDB CI) ve risk bağımlılıkları, yapılandırılmış kaynak
gereksinimleri, onay/iade/revizyon/arşiv akışı, onay anı sürüm görüntüsü, tek geçerli BİA, BİA açıkları, gözden
geçirme takibi, Süreklilik Panosu göstergeleri. Hariç: tedarikçi bağımlılığı (7.5), sürecin ve CI'ın kendisi
(bkz. Bölüm 08), riskin değerlendirilmesi ve işlenmesi (bkz. Bölüm 04).

**Dayanak.** ISO 22301:2019 md. 8.2.2 İş etki analizi; md. 8.2.3 Risk değerlendirmesi. K-020, K-017, K-009, K-019,
K-035.

**Tetikleyiciler.**
- Kullanıcı: Süreklilik Panosu "+ Yeni BİA", İş Etki Analizleri listesi veya süreç detayında "+ BİA".
- GRC Sağlık Kontrolü "Onaylı BİA'sı olmayan ana süreçler" ve Süreklilik Panosu "BİA kapsamı" göstergesi.
- Takvim: onaylı BİA'nın gözden geçirme tarihine 30 gün kala sahibinin İşlerim listesine düşmesi; GRC Takvimi'nde
  "BİA gözden geçirme" olayı.
- Değişiklik ihtiyacı: onaylı BİA için "Revizyona al".

**Girdiler / çıktılar.**
- Girdiler: süreç, şirket, birim, sahip; etki seviyeleri; RTO, RPO, MBCO ve kaynak gereksinimleri; CMDB CI'ları ve
  açık CI maruziyetleri; risk kaydındaki riskler.
- Çıktılar: onaylı BİA; MTPD ve süreç kritikliği; plan kapsamı (7.2) ve tatbikat hedef süresi (7.3) için RTO;
  BİA açıkları; pano, sağlık kontrolü, İşlerim ve takvim kayıtları.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | BİA hazırlar, onaylar veya iade eder, arşivler | BİA, bağımlılık ve kaynak yazma (tüm birimler); onay ve iade; arşivleme; BİA'dan risk açma |
| Tedarikçi Yöneticisi | BİA hazırlar, onaylar veya iade eder, arşivler | Yönetici ile aynı |
| Birim Kullanıcısı | Kendi biriminin BİA'sını hazırlar, onaya gönderir, revizyona alır | BİA, etki matrisi, bağımlılık ve kaynak yazma yalnızca BİA'nın birimi kendi birimiyse; BİA'dan risk açma risk yazma yetkisi de ister; onaylayamaz, iade edemez, arşivleyemez |
| Denetçi | İnceler | Salt okur |
| Görüntüleyici | İnceler | Salt okur |
| BİA sahibi (kayıt düzeyi, Sahip) | İçerikten ve gözden geçirmeden sorumlu | Sistem rolü değil; kendi BİA'sını onaylayamaz; gözden geçirme İşlerim'ine düşer |
| Hazırlayan (kayıt düzeyi, sistem yazar) | Kaydı açan kişi | Kendi BİA'sını onaylayamaz |
| Onaylayan (kayıt düzeyi, sistem yazar) | Onayı veren kişi | Yönetici veya Tedarikçi Yöneticisi olmalı |

### Süreç akışı

```mermaid
flowchart TD
    A["Hazırlayan: BİA kaydını açar (süreç, şirket, birim, sahip)"] --> B["Sistem: kod, hazırlayan ve varsayılan şirketi yazar"]
    B --> C["Hazırlayan: etki matrisini doldurur"]
    C --> D["Sistem: MTPD ve kritikliği türetir"]
    D --> E["Hazırlayan: RTO, RPO, MBCO ve kaynak gereksinimlerini girer"]
    E --> F["Hazırlayan: uygulama, tedarikçi ve risk bağımlılıklarını ekler; gerekirse BİA'dan risk açar, yanlış bağı kaldırır"]
    F --> G{"RTO, RPO ve etki matrisi var mı?"}
    G -->|Hayır| E
    G -->|Evet| H["Hazırlayan: Onaya gönder; sistem içeriği kilitler, onaylayıcılara bildirir"]
    H --> I{"Onaylayan yönetim rolünde ve hazırlayan/sahip dışında mı?"}
    I -->|Hayır| J["Sistem: onayı ve iadeyi reddeder"]
    I -->|Evet| Q{"İçerik onaylanabilir mi?"}
    Q -->|Hayır| R["Onaylayan: İade et (gerekçe); kayıt taslağa döner, hazırlayana ve sahibe bildirilir"]
    R --> C
    Q -->|Evet| K["Onaylayan: Onayla"]
    K --> L["Sistem: onay bilgisi, sürüm numarası, içerik görüntüsü ve gözden geçirme tarihi; kayıt kilitlenir; aynı süreç ve şirketin önceki onaylı BİA'sı Yerini yenisi aldı olur"]
    L --> M{"Gözden geçirme zamanı geldi veya değişiklik gerekli mi?"}
    M -->|"İçerik değişecek"| N["Sahip veya yetkili: Revizyona al"]
    N --> C
    M -->|"İçerik geçerli"| P["Sahip veya yönetim seviyesi: Gözden geçirildi (not); sistem sonraki tarihi yeniden hesaplar"]
    P --> M
    M -->|"Kullanım dışı"| O["Yönetim seviyesi: gerekirse Arşivle"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Birim Kullanıcısı, Tedarikçi Yöneticisi veya Yönetici | "+ Yeni BİA": Başlık, Süreç, Şirket, Birim, Sahip ve diğer alanlar | Süreç, Başlık, Sahip zorunlu; kod `BIA-0001` biçiminde üretilir; Hazırlayan oturumdaki kullanıcı; şirket boşsa varsayılan şirket; Birim Kullanıcısında birim kendi birimi olmalı |
| 2 | Hazırlayan | "Etki matrisini düzenle": 5 kategori × 8 zaman aralığı, 1–5 | Satırlar toptan yazılır; seviye 1–5 tam sayı; kategori içinde zamanla azalamaz; MTPD ve kritiklik yeniden hesaplanır; RTO yeni MTPD'yi aşıyorsa kayıt reddedilir |
| 3 | Hazırlayan | "Düzenle": RTO, RPO, MBCO, yoğun dönemler, asgari personel, konumlar, hayati kayıtlar, geçici çalışma yöntemi | RTO ve RPO sıfır veya pozitif; RTO ≤ MTPD; gözden geçirme tarihi formdan girilmez (400, K-056) |
| 4 | Hazırlayan | "Bağımlılıklar" sekmesi: "+ Uygulama" (CMDB CI, Gereken RTO), "+ Tedarikçi" (7.5), "+ Risk bağla" | Aynı CI, tedarikçi veya risk bir BİA'ya bir kez (kaldırılmış bağ "Geri al" ile döner); Gereken RTO ≥ 0; bağın BİA'sı sonradan değiştirilemez; BİA taslak değilse reddedilir (K-069) |
| 5 | Hazırlayan | "Onaya gönder" | RTO, RPO ve en az bir etki satırı yoksa eksikler listelenerek reddedilir; durum Onayda; Onayda içerik, etki matrisi, bağlar ve kaynaklar kilitlidir (409); yönetim seviyesindeki kullanıcılara (hazırlayan, sahip ve gönderen hariç) `bcm.approval` bildirimi (K-069) |
| 6 | Yönetici veya Tedarikçi Yöneticisi | "Onayla" (İşlerim: "Onay bekleyen İş Etki Analizleri") | Rol, hazırlayan ve sahip denetimi (kullanıcı adı veya tek kullanıcıya eşleşen görünen ad); Onaylayan, Onay zamanı yazılır; gözden geçirme tarihi her onayda onay günü + `bcm.review_months` (varsayılan 12 ay) olarak yeniden hesaplanır (K-056); sürüm numarası bir artar ve içerik görüntüsü (etki matrisi, etkin bağımlılıklar ve kaynaklar dahil) değiştirilemez sürüm kaydına yazılır; `bcm.single_valid_bia` açıksa aynı süreç ve şirketin önceki onaylı BİA'sı "Yerini yenisi aldı" olur; hazırlayan ve sahibe bildirim (K-069) |
| 7 | Sahip veya BİA yazma yetkilisi | "Revizyona al" | Durum Taslak; Onaylayan ve Onay zamanı temizlenir; gözden geçirme tarihi yeni onayda yeniden hesaplanır |
| 8 | Yönetici veya Tedarikçi Yöneticisi | "Arşivle" | Yönetim seviyesi gerekir; arşiv son durumdur; kayıt pano ve kapsama hesaplarından çıkar |
| 9 | Sahip (en az Yazma seviyesi) veya yönetim seviyesi | Onaylı BİA'da "Gözden geçirildi": en az 10 karakterlik not | Kullanıcı oturumu; yalnızca Onaylı durumda; sonraki gözden geçirme bugün + `bcm.review_months`; Son gözden geçirme (kişi, zaman) yazılır; not denetim izine `REVIEW` olarak girer (K-056) |
| 10 | Yönetici veya Tedarikçi Yöneticisi | Onayda BİA'da "İade et": İade gerekçesi | Hazırlayan ve sahip iade edemez; gerekçe en az 10 karakter; durum Taslak; gerekçe Özet'te "İade gerekçesi" olarak görünür, yeni onayda silinir; hazırlayan ve sahibe `bcm.approval`; denetim izine `RETURN` (gerekçe açıklamada) (K-069) |
| 11 | Hazırlayan | "Kaynaklar" sekmesi, "+ Kaynak": Kaynak türü (Personel, Konum / tesis, Ekipman, Hayati kayıt, Diğer), Kaynak, Miktar / kişi sayısı, Gerektiği süre (saat), Veri kataloğundaki tablo, Not | Miktar ve süre negatif olamaz; tablo veri kataloğunda bulunmalı (veri yönetişimi modülü kapalıysa tablo bağlanamaz); BİA kilidine ve birim kapsamına tabi (K-069) |
| 12 | Hazırlayan (BİA ve risk yazma yetkisi) | Bağımlılıklar sekmesinde "Risk aç": risk formu | Kullanıcı oturumu; BİA taslak; birim kapsamı; risk kaynağı "İş etki analizi" (`origin_ref = bia:<kod>`); süreç, şirket ve birim BİA'dan; sahip boşsa BİA sahibi, etkilenen hizmet boşsa süreç adı; risk BİA'ya bağlanır (K-069) |
| 13 | Hazırlayan | Bağ veya kaynak satırında "Kaldır"; "Kaldırılanlar" listesinde "Geri al" | Satır silinmez, durumu Kaldırıldı olur; kaldırılmış satır BİA açıklarına, panoya, sağlık kontrolüne, CI ve soy kütüğü ekranlarına, Firma 360'a ve sürüm görüntüsüne girmez; BİA taslak olmalı (K-069) |
| 14 | Okuma yetkisi olan kullanıcı | "Sürümler" sekmesi | Her onayın içerik görüntüsü sürüm numarası, onaylayan ve onay zamanıyla okunur (K-069) |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
    state "Taslak" as draft
    state "Onayda" as in_review
    state "Onaylı" as approved
    state "Yerini yenisi aldı" as superseded
    state "Arşiv" as archived
    [*] --> draft: Yeni BİA
    draft --> in_review: Onaya gönder
    in_review --> approved: Onayla
    in_review --> draft: İade et (gerekçe)
    approved --> draft: Revizyona al
    approved --> superseded: Aynı süreç ve şirkette yeni BİA onaylandı (sistem)
    draft --> archived: Arşivle
    in_review --> archived: Arşivle
    approved --> archived: Arşivle
    superseded --> [*]
    archived --> [*]
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Taslak | Hazırlanıyor, revizyonda veya iade edildi | Kayıt açılınca; "Revizyona al" ile onaylıdan; "İade et" ile onaydan | Revizyon: BİA yazma yetkisi ve birim kapsamı; iade: yönetim seviyesi, hazırlayan/sahip değil, gerekçe ≥ 10 karakter (K-069) |
| Onayda | Onay bekliyor; içerik kilitli | BİA yazma yetkilisi ("Onaya gönder") | RTO, RPO ve etki matrisi dolu |
| Onaylı | Geçerli analiz; kilitli | Yönetici veya Tedarikçi Yöneticisi ("Onayla") | Onaylayan hazırlayan veya sahip değil; sürüm numarası artar, içerik görüntüsü saklanır (K-069) |
| Yerini yenisi aldı | Aynı süreç ve şirket için daha yeni bir BİA onaylandı; geçmiş kayıt | Sistem (yeni BİA'nın onayında) | `bcm.single_valid_bia` açık; kayıt yerini alan BİA'ya bağlanır; revizyona alınamaz, arşivlenemez, değişmez; son durum (K-069) |
| Arşiv | Kullanımdan kalktı; son durum | Yönetim seviyesi ("Arşivle") | Arşivden çıkış yok |

Durum alanı formdan değiştirilemez (sunucu yazar). Onayda olan BİA'yı onaylayıcı gerekçeyle taslağa iade eder; Taslak
dışındaki her durumda içerik, etki matrisi, bağlar ve kaynaklar sunucuda kilitlidir (K-069).

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| BCM-İK-01 | Her BİA bir sürece bağlıdır; Başlık ve Sahip zorunludur. | Sistem engeller |
| BCM-İK-02 | Kod sunucuda üretilir (`BIA-0001`); API veya formdan kod alınmaz. BİA yaşayan kayıt olduğu için kod yılsızdır: her yıl yeni BİA açılmaz, mevcut BİA gözden geçirilir. | Sistem otomatik yapar (K-017, K-061 md. 7) |
| BCM-İK-03 | Hazırlayan kaydı açan kullanıcıdır; Şirket boşsa varsayılan şirket atanır. | Sistem otomatik yapar |
| BCM-İK-04 | Etki matrisi 5 kategori (Finansal, Operasyonel, Müşteri, İtibar, Yasal / düzenleyici) ve 8 zaman aralığından (1, 4, 8 saat; 1, 3 gün; 1, 2 hafta; 1 ay) oluşur; seviye 1–5 tam sayıdır; aynı hücre iki kez verilemez. | Sistem engeller |
| BCM-İK-05 | Aynı kategoride sonraki zaman aralığının seviyesi öncekinden düşük olamaz. | Sistem engeller (arayüz seçimde komşu hücreleri kendiliğinden düzeltir) |
| BCM-İK-06 | MTPD, herhangi bir kategoride seviyenin ilk kez tolere edilemez seviyeye veya üstüne çıktığı zaman aralığının saatidir; hiçbir hücre eşiğe ulaşmazsa MTPD boştur. | Politika parametresi (`bcm.intolerable_level`, 4); sistem otomatik yapar |
| BCM-İK-07 | Süreç kritikliği MTPD'den türer: ≤ 4 saat Kritik, ≤ 24 saat Yüksek, ≤ 72 saat Orta, üstü Düşük; matris dolu fakat MTPD boşsa Düşük; matris boşsa belirlenmez. | Politika parametresi (`bcm.criticality_hours`); sistem otomatik yapar |
| BCM-İK-08 | MTPD ve kritiklik elle girilemez. | Sistem engeller (sunucu yazar) |
| BCM-İK-09 | RTO ve RPO sıfır veya pozitif saattir. | Sistem engeller |
| BCM-İK-10 | RTO, MTPD'den büyük olamaz; kural hem form kaydında hem etki matrisi kaydında denetlenir. | Sistem engeller |
| BCM-İK-11 | Onaya göndermek için RTO, RPO ve etki matrisi gereklidir. | Sistem engeller |
| BCM-İK-12 | Onayı ve iadeyi yalnızca Yönetici veya Tedarikçi Yöneticisi verir; hazırlayan veya sahip onaylayamaz, iade edemez (dört göz). | Sistem engeller |
| BCM-İK-13 | Gözden geçirme tarihini sistem yazar: her onayda ve "Gözden geçirildi" işleminde o güne gözden geçirme aralığı eklenir; formdan girilmez. "Gözden geçirildi" onaylı kayıtta sahip (en az Yazma) veya yönetim seviyesi tarafından, en az 10 karakterlik notla yapılır (K-056). | Politika parametresi (`bcm.review_months`, varsayılan 12 ay, 1–36) |
| BCM-İK-14 | Taslak dışındaki (Onayda, Onaylı, Yerini yenisi aldı, Arşiv) BİA'nın alanları, etki matrisi, bağımlılıkları ve kaynakları değiştirilemez; onaydaki kayıt iadeyle, onaylı kayıt revizyonla değişir (K-069). | Sistem engeller |
| BCM-İK-15 | Arşivleme yönetim seviyesi ister ve geri alınamaz. | Sistem engeller |
| BCM-İK-16 | Birim Kullanıcısı yalnızca birimi kendi birimi olan BİA'yı ve onun bağımlılıklarını yazar; birimi boş BİA'yı yazamaz. | Sistem engeller (`Resource.scope`) |
| BCM-İK-17 | Uygulama bağımlılığı bir CMDB CI'ıdır; aynı CI bir BİA'ya bir kez bağlanır; Gereken RTO sıfır veya pozitiftir (arayüz varsayılan olarak BİA'nın RTO'sunu önerir). Gereken RTO BİA RTO'sundan uzunsa ve CI'ın yedekleme aralığı RPO'dan uzunsa veya tanımsızsa BİA açığı olarak işaretlenir (K-069). | Sistem engeller; sistem uyarır / işaretler |
| BCM-İK-18 | Risk bağı risk kaydındaki bir risktir; aynı risk bir BİA'ya bir kez bağlanır. BİA'dan açılan riskin kaynağı "İş etki analizi"dir ve risk BİA'ya kendiliğinden bağlanır; risk ekranı bağlı BİA'ları gösterir (K-069). | Sistem engeller; sistem otomatik yapar |
| BCM-İK-19 | Kaynak gereksinimleri türüne göre (Personel, Konum / tesis, Ekipman, Hayati kayıt, Diğer) miktar ve gerektiği süreyle ayrı satırlarda tutulur; hayati kayıt veri kataloğundaki tabloya bağlanabilir. Eski serbest metin alanları (asgari personel, konumlar, hayati kayıtlar, geçici çalışma yöntemi, MBCO, yoğun dönemler) isteğe bağlı özet olarak kalır (K-069). | Sistem engeller (negatif miktar veya süre, bulunamayan tablo) |
| BCM-İK-20 | Onaylı BİA'nın gözden geçirme tarihine 30 gün kalınca kayıt sahibinin İşlerim listesine düşer. | Sistem uyarır / işaretler |
| BCM-İK-69 | Onayda olan BİA'yı onaylayıcı en az 10 karakterlik gerekçeyle taslağa iade eder; gerekçe kayıtta (`return_note`) ve denetim izinde durur, yeni onayda temizlenir (K-069). | Sistem engeller |
| BCM-İK-70 | Her onayda BİA'nın sürüm numarası bir artar; kayıt, etki matrisi, etkin bağımlılıklar ve kaynaklar değiştirilemez sürüm kaydına (`tdr_bcm_versions`) yazılır (K-069). | Sistem otomatik yapar (`immutable=True`) |
| BCM-İK-71 | Aynı süreç ve şirket için tek geçerli BİA vardır: yeni BİA onaylanınca önceki onaylı BİA "Yerini yenisi aldı" olur ve yenisine bağlanır; süreç haritası, plan hedef süresi, kriz ve plan uyarıları geçerli BİA'yı kullanır (K-069). | Politika parametresi (`bcm.single_valid_bia`, açık) |
| BCM-İK-72 | Bağ ve kaynak satırı silinmez, "Kaldırıldı" olur ve "Geri al" ile döner; aynı CI, tedarikçi veya risk yeniden eklenmez; bağın BİA'sı değiştirilemez; kaldırılmış satır hesaplara girmez (K-069). | Sistem engeller |
| BCM-İK-73 | BİA ve planın onaya gönderilmesi, onayı ve iadesi bildirim üretir: gönderimde yönetim seviyesindeki onaylayıcılara (hazırlayan, sahip ve gönderen hariç), onay ve iadede hazırlayan ve sahibe (K-069). | Politika parametresi (`notify.events`: `bcm.approval`) |

### Kabuller

- `BCM-KB-01` BİA süreç bazında yapılır; bir süreç için birden çok BİA açılabilir. Kapsama, sürecin en az bir onaylı
  BİA'sının olmasıyla ölçülür (K-020).
- `BCM-KB-02` Zaman aralıkları ve etki kategorileri kodda sabittir; kurum değiştiremez. Kurumun değiştirebildiği
  yalnızca tolere edilemez seviye ve kritiklik sınırlarıdır.
- `BCM-KB-03` MTPD girilmez, matristen türetilir; bu nedenle yalnızca sekiz ayrık değerden birini alır (1, 4, 8, 24,
  72, 168, 336, 720 saat).
- `BCM-KB-04` Revizyon yeni kayıt açmaz; aynı kayıt taslağa döner. Önceki onaylı içerik her onayda saklanan
  değiştirilemez sürüm görüntüsünden ("Sürümler" sekmesi) okunur (K-009, K-069).
- `BCM-KB-05` Onay yetkisi rol ve kişi koşuluna bağlıdır; atanmış bir onaylayıcı alanı yoktur. Görevler ayrılığı
  kuralı rol ve yetki matrisinde listelenir (K-035).
- `BCM-KB-06` Uygulama bağımlılıkları CMDB'deki CI'lara bağlanır; CI ServiceNow'dan çekilir veya elle girilir (K-019).

### Varsayımlar

- `BCM-V-01` Sahip alanı kullanıcı adıyla doldurulur (arayüz kullanıcı adı önerir, serbest metne de izin verir).
  Geçersizse: dört göz denetimi yalnızca kullanıcı adını karşılaştırdığından, görünen adla sahip yazılmış BİA'yı
  sahibi onaylayabilir.
- `BCM-V-02` 1–5 etki seviyeleri kurum genelinde aynı anlamla kullanılır (arayüz yalnızca "1 · Önemsiz … 5 · Çok
  yüksek" etiketini gösterir; kategori bazında ölçek tanımı yoktur). Geçersizse: MTPD ve kritiklik birimler arasında
  karşılaştırılamaz, Süreklilik Panosu kritiklik dağılımı yanıltıcı olur.
- `BCM-V-03` Kritik faaliyetler "Ana (operasyonel) süreç" tipindeki süreçlerdir. Geçersizse: BİA kapsamı göstergesi ve
  sağlık kontrolü yönetim ve destek süreçlerindeki kritik faaliyetleri saymaz.
- `BCM-V-04` Birim Kullanıcısının hazırladığı BİA'da Birim alanı doldurulur. Geçersizse: kayıt Birim Kullanıcısı
  tarafından açılamaz; birimsiz BİA'yı yalnızca Tedarikçi Yöneticisi ve Yönetici değiştirir.

### İstisnalar ve hata durumları

- "Onaylı BİA'nın içeriği değiştirilmez; önce revizyona alın" / "Onaylı BİA'nın bağımlılıkları değiştirilmez; önce
  revizyona alın" / "Onaylı BİA'nın etki matrisi değiştirilmez; önce revizyona alın".
- "Onaydaki BİA'nın içeriği değiştirilmez; değişiklik gerekiyorsa onaylayan iade eder" (bağımlılık ve etki matrisi
  için de); "Yerini yeni BİA'ya bırakmış BİA geçmiş kayıttır; değiştirilmez" (409, K-069).
- "RTO (… saat) MTPD'den (… saat) büyük olamaz"; matris kaydında: "Bu etkilerle MTPD … saat; mevcut RTO (… saat) bunu
  aşıyor. Önce RTO'yu düşürün" (matris kaydedilmez, işlem geri alınır).
- "RTO sıfır veya pozitif saat olmalı", "Gereken RTO sıfır veya pozitif saat olmalı", "Tarih YYYY-AA-GG olmalı".
- "Etki seviyesi 1–5 olmalı", "Geçersiz veya tekrarlanan etki satırı", "Etki zamanla azalamaz: aynı kategoride sonraki
  zaman aralığı daha düşük olamaz".
- "Göndermeden önce tamamlayın: RTO, RPO, etki matrisi" (eksik olanlar sayılır).
- "Onay ve iadeyi Yönetici veya Tedarikçi Yöneticisi yapar"; "Hazırlayan veya sahibi kendi kaydını onaylayamaz veya
  iade edemez (dört göz)"; "İade gerekçesi yazın (en az 10 karakter): neyin düzeltilmesi gerekiyor" (K-069).
- "Bu durumda bu işlem yapılamaz" (ör. taslaktaki BİA'yı onaylama veya iade etme, arşivdeki ya da yerini yenisine
  bırakmış BİA'yı revizyona alma).
- "Yalnızca kendi biriminizin kayıtlarını değiştirebilirsiniz" (Birim Kullanıcısı, başka birim veya birimsiz kayıt).
- Bağlar ve kaynaklar (K-069): "ci_id: Bu uygulama BİA'ya zaten bağlı" (tedarikçi ve risk için de; kaldırılmış satırda
  "Geri al" önerilir); "bia_id: bağın BİA'sı değiştirilmez; yanlış satırı kaldırıp doğru kayda yeniden ekleyin";
  "quantity: miktar negatif olamaz"; "Gerektiği süre sıfır veya pozitif saat olmalı"; "data_table_id: veri
  kataloğunda tablo bulunamadı" / "data_table_id: veri kataloğu (veri yönetişimi modülü) kapalı; tablo bağlanamaz".

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| İş Etki Analizi (`tdr_bias`) | Sürecin etki analizi | Süreç, Şirket, Birim, Sahip, Durum (Taslak, Onayda, Onaylı, Yerini yenisi aldı, Arşiv), MTPD (saat), RTO (saat), RPO (saat), Asgari hizmet seviyesi (MBCO), Süreç kritikliği, Yoğun dönemler, Asgari personel, Konumlar, Hayati kayıtlar, Geçici çalışma yöntemi, Hazırlayan, Onaylayan, Onay zamanı, Gözden geçirme tarihi, Son gözden geçirme, Son gözden geçiren, Onaylı sürüm no, İade gerekçesi, Yerini alan BİA | Taslak dışında kilitli; sürüm, iade gerekçesi ve yerini alan BİA sunucuda yazılır; `BIA` (yılsız) |
| BİA Etki Değerlendirmesi (`tdr_bia_impacts`) | Kategori × zaman aralığı seviyesi | Etki kategorisi, Zaman aralığı, Etki seviyesi (1–5), Not | Toptan değiştirilir; tekil: BİA + kategori + aralık |
| BİA Uygulama Bağımlılıkları (`tdr_bia_applications`) | Sürecin dayandığı CI | BİA, CI, Gereken RTO (saat), Not, Durum (Etkin, Kaldırıldı) | BİA kilidine tabi; silinmez; BİA'sı değişmez; tekil: BİA + CI |
| BİA Riskleri (`tdr_bia_risks`) | Sürece etki eden riskler | BİA, Risk, Not, Durum (Etkin, Kaldırıldı) | BİA kilidine tabi; silinmez; BİA'sı değişmez; tekil: BİA + risk |
| BİA Kaynak Gereksinimleri (`tdr_bia_resources`) | ISO 22301 md. 8.2.2 kaynak gereksinimleri | BİA, Kaynak türü, Kaynak, Miktar / kişi sayısı, Gerektiği süre (saat), Veri kataloğu tablosu, Not, Durum (Etkin, Kaldırıldı) | BİA kilidine tabi; silinmez; kod yok (K-069) |
| BİA ve Plan Sürümleri (`tdr_bcm_versions`) | Onay anındaki içerik görüntüsü | Kayıt türü (BİA, Süreklilik planı), Kayıt, Sürüm, Onaylayan, Onay zamanı, İçerik | Değiştirilemez (`immutable=True`); yalnızca onay işlemi yazar; kod yok (K-069) |

### Kontroller, izlenebilirlik ve raporlama

- **Denetim izi:** kayıt oluşturma ve güncelleme (`CREATE`, `UPDATE`, gönderilen alanlarla), etki matrisi kaydı
  (`UPDATE`: satır sayısı ve MTPD), geçişler (`SUBMIT`, `APPROVE` (sürüm ve yerini aldığı BİA'larla), `RETURN`
  (gerekçe), `REVISE`, `ARCHIVE`: önceki ve yeni durum), yerini yenisine bırakma (`SUPERSEDE`), BİA'dan açılan risk
  (`CREATE`, `origin_ref`), bağ ve kaynak kaldırma / geri alma (`UPDATE`, durum) (K-069).
- **Sürüm görüntüsü:** her onayın içeriği değiştirilemez sürüm kaydında; "Sürümler" sekmesinden okunur (K-069).
- **Dört göz:** onaylayan ≠ hazırlayan ve ≠ sahip; rol ve yetki matrisinin görevler ayrılığı listesinde yer alır.
- **Süreklilik Panosu:** "BİA kapsamı" (onaylı BİA'sı olan etkin ana süreçlerin oranı), "Onaylı BİA" (onayda ve taslak
  sayılarıyla), "Kritiklik dağılımı" (arşiv dışı), "Destek dışı veya riskli uygulamaya bağımlı BİA'lar" (açık CMDB
  maruziyeti olan CI'a bağlı, arşiv dışı BİA'lar). Genel Bakış'ta "BİA kapsamı" kartı.
- **Süreklilik Panosu (K-056):** "Gözden geçirmesi geciken" (onaylı BİA ve plan; tıklanınca geciken BİA listesi).
- **BİA ekranı:** Özet (MTPD, RTO, RPO, kritiklik; RTO > MTPD uyarısı; gözden geçirme tarihi geçtiyse "Gecikti";
  iade gerekçesi; yerini alan BİA veya önceki BİA'lar; "Açıklar" bölümü), "Onay ve gözden geçirme" bölümü (sonraki ve
  son gözden geçirme; sahip veya yönetim seviyesine "Gözden geçirildi"), Etki matrisi (MTPD sütunu vurgulu),
  Bağımlılıklar (CI'ın açık maruziyetleri, iş kritikliği ve yedekleme aralığı, tedarikçinin taahhüdü ve alternatifi,
  dolaylı tedarikçiler, riskin seviyesi, "Kaldırılanlar"), Kaynaklar, Kapsayan planlar, Sürümler (K-069).
- **BİA açıkları (Özet → Açıklar, K-069):** açık CI riski; açık tedarikçi riski (dolaylı dahil); gereken RTO > BİA
  RTO'su; yedekleme aralığı > RPO veya tanımsız; tedarikçinin RTO taahhüdü > BİA RTO'su; kritik / yüksek süreçte
  alternatifi olmayan veya belirtilmemiş tedarikçi (tek kaynak); onaylı BİA'yı kapsayan plan yok.
- **GRC Sağlık Kontrolü:** "Onaylı BİA'sı olmayan ana süreçler" (önem yüksek).
- **İşlerim:** "Onay bekleyen İş Etki Analizleri" (yönetim seviyesindeki kullanıcıya; sahibi veya hazırlayanı olduğu
  kayıtlar hariç); "Gözden geçirme zamanı gelen BİA'larım" (sahibe, 30 gün kala). Günlük e-posta özetinde "Onay
  bekleyen BİA" bölümü vardır; gözden geçirme bölümü yoktur.
- **Bildirim:** `bcm.approval` (onaya gönderme, onay, iade; e-posta) (K-069).
- **GRC Takvimi:** "BİA gözden geçirme" (onaylı BİA'ların gözden geçirme tarihi).
- **Diğer ekranlar:** süreç detayında İş etki analizleri listesi (onaylı BİA önce); süreç haritasında geçerli BİA'nın
  (onaylı olan öncelikli; yerini yenisine bırakmış ve arşiv BİA hariç) kritikliği ve RTO'su; CI detayında "Bu
  uygulamaya bağımlı BİA'lar" (RTO, RPO, yedekleme uyarısı; kaldırılmış bağ ve geçmiş BİA hariç); risk ekranında
  "İlgili BİA'lar" (K-069).

### Diğer süreçlerle bağ ve entegrasyon

- **Bölüm 08:** BİA süreç kataloğundaki sürece, uygulama bağımlılığı CMDB CI'ına bağlanır; CI'ın açık maruziyetleri
  (işletim sistemi/uygulama destek bitişi, kritik yama gecikmesi, uzun süre yeniden başlatılmama) BİA açığına ve
  panoya yansır. ServiceNow'dan yalnızca okunur (K-019). CI'ın platformda girilen yerel "Yedekleme aralığı (saat)"
  alanı RPO ile karşılaştırılır (K-069).
- **Bölüm 04:** BİA risk kaydındaki risklere bağlanır; risk ekranı "İlgili BİA'lar"ı gösterir. BİA'dan "Risk aç" ile
  açılan riskin kaynağı sunucuda "İş etki analizi" olur (K-069).
- **7.2 / 7.3:** onaylı BİA plan kapsamına alınır; RTO tatbikat hedef süresinin kaynağıdır.
- **Bölüm 09:** veri soy kütüğü etki analizi ve veri kaynağı ekranı, CI üzerinden "BİA (uygulama)" yoluyla etkilenen
  süreçleri listeler (kaldırılmış bağ ve geçmiş BİA hariç). Hayati kayıt kaynak gereksinimi veri kataloğundaki tabloya
  bağlanabilir (K-069).

### Açık noktalar ve öneriler

- `BCM-AN-01` **[Eksik]** Onayda olan BİA için iade (taslağa geri gönderme) işlemi yok; kayıt yalnızca onaylanabilir
  veya arşivlenebilir. Ayrıca sunucu Onayda durumundaki BİA'nın alanlarını ve etki matrisini değiştirmeye izin veriyor
  (arayüz düğmeyi gizliyor). Öneri: gerekçeli "İade et" işlemi ekleyin; Onayda durumunu da kilitleyin. **Giderildi (2026-12-09):** Onayda olan BİA'yı Yönetici veya Tedarikçi Yöneticisi (hazırlayan ve sahip dışında) "İade et" ile en az 10 karakterlik gerekçeyle taslağa döndürür; gerekçe Özet'te görünür, hazırlayan ve sahibe bildirilir, denetim izine `RETURN` olarak yazılır. Taslak dışındaki her durumda (Onayda dahil) alanlar, etki matrisi, bağlar ve kaynaklar sunucuda kilitlidir (409) (K-069 md. 1). Test: `tests/test_bolum07_eksik.py` (BiaOnayi).
- `BCM-AN-02` **[Eksik]** Onaylı BİA'nın sürüm numarası ve değiştirilemez anlık görüntüsü yok; revizyon aynı kaydın
  üzerine yazar. Öneri: onay anında içeriği (etki matrisi ve bağımlılıklar dahil) `immutable=True` bir geçmiş kaydına
  yazın ve sürüm numarası tutun (ISO 22301 md. 8.6 değerlendirme ve kanıt için). **Giderildi (2026-12-09):** Her onayda BİA'nın sürüm numarası bir artar (plan kendi sürüm numarasını kullanır) ve içerik (etki matrisi, etkin bağımlılıklar ve kaynaklar; planda adımlar, uygulamalar, kapsam ve strateji seçenekleri) değiştirilemez `tdr_bcm_versions` kaydına yazılır. "Sürümler" sekmesi her onaylı sürümü okur; revizyon önceki içeriği kaybettirmez (K-069 md. 2). Test: `tests/test_bolum07_eksik.py` (BiaOnayi, PlanOnayi).
- `BCM-AN-03` **[Risk]** Gözden geçirme döngüsü zayıf: "gözden geçirildi" işlemi yok; gelecekteki gözden geçirme
  tarihi onayda korunduğu için erken yapılan revizyon tarihi ileri almaz; taslakta tarih elle serbestçe (üst sınırsız)
  girilebilir; 365 gün kodda sabittir, politika değildir. Süreklilik Panosu verisinde hesaplanan gözden geçirmesi
  geciken BİA sayısı ekranda gösterilmez. Öneri: `bcm.review_months` politika parametresi, onayda tarihin her zaman
  yeniden hesaplanması, elle girilen tarihe üst sınır, panoda geciken BİA göstergesi. **Giderildi (2026-12-08):** Gözden geçirme aralığı `bcm.review_months` politikasıdır (varsayılan 12, 1–36 ay). Sonraki gözden geçirme tarihi formdan girilmez (400); her onayda yeniden hesaplanır. Onaylı BİA ve planda "Gözden geçirildi" işlemi eklendi: sahip (en az Yazma) veya yönetim seviyesi, en az 10 karakterlik not ister; tarihi bugünden yeniden hesaplar, kişi ve zamanı (`last_reviewed_by`, `last_reviewed_at`) yazar, notu denetim izine kaydeder. Süreklilik Panosu'nda "Gözden geçirmesi geciken" (BİA + plan) göstergesi var (K-056). Test: `tests/test_bolum07_sureklilik.py` (GozdenGecirme).
- `BCM-AN-04` **[Risk]** Dört göz denetimi sahip ve hazırlayanı yalnızca kullanıcı adıyla karşılaştırır (bkz. BCM-V-01);
  İşlerim ise görünen adı da dikkate alır. Öneri: Sahip alanını kullanıcı seçimiyle sınırlayın veya onayda görünen adı
  da karşılaştırın. **Giderildi (2026-12-08):** BİA ve plan onayında hazırlayan ve sahip, onaylayanın kullanıcı adıyla da tek bir etkin kullanıcıya eşleşen görünen adıyla da karşılaştırılır; görünen adla yazılmış sahip de onaylayamaz (K-056). Test: `tests/test_bolum07_sureklilik.py` (DortGoz).
- `BCM-AN-05` **[Eksik]** RTO tutarlılığı kısmi: uygulamanın Gereken RTO'su BİA RTO'sundan büyük olabilir; RPO hiçbir
  uygulama veya yedekleme bilgisiyle karşılaştırılmaz. Öneri: Gereken RTO > BİA RTO için uyarı; RPO için CI'da yedekleme
  sıklığı alanı ve karşılaştırma. **Giderildi (2026-12-09):** Uygulamanın Gereken RTO'su BİA RTO'sundan uzunsa BİA açığı olarak işaretlenir. CMDB öğesine platformda girilen yerel "Yedekleme aralığı (saat)" alanı eklendi; aralık RPO'dan uzunsa veya tanımsızsa açık üretilir, CI ekranındaki BİA listesi RTO ve RPO'yu yedekleme uyarısıyla gösterir (K-069 md. 3). Test: `tests/test_bolum07_eksik.py` (BiaAciklari).
- `BCM-AN-06` **[Eksik]** Kaynak gereksinimleri (personel, konum, hayati kayıtlar, BT dışı kaynaklar) serbest metin;
  ISO 22301 md. 8.2.2 kapsamındaki kaynak gereksinimleri yapılandırılmış değil, hayati kayıtlar veri kataloğuna bağlı
  değil. Öneri: kaynak türü bazında yapılandırılmış alt kayıt; hayati kayıtların veri kataloğu tablolarına bağlanması
  (bkz. Bölüm 09). **Giderildi (2026-12-09):** Yeni "Kaynaklar" sekmesi (`tdr_bia_resources`): kaynak türü (personel, konum / tesis, ekipman, hayati kayıt, diğer), miktar ve kaç saat içinde gerektiği ayrı satırlarda tutulur; hayati kayıt veri kataloğundaki tabloya bağlanabilir. Eski serbest metin alanları özet olarak kalır (K-069 md. 4). Test: `tests/test_bolum07_eksik.py` (BiaBaglari).
- `BCM-AN-07` **[Eksik]** Yanlış eklenen uygulama, tedarikçi veya risk bağı kaldırılamaz (silme yok, durum alanı da
  yok); ayrıca bağ kaydının BİA'sı güncellemeyle değiştirilirse yalnızca yeni BİA'nın kilidi denetlenir, eski (onaylı)
  BİA'dan bağ taşınabilir. Öneri: bağ kayıtlarına "Kaldırıldı" durumu ekleyin; `bia_id` alanını salt okunur yapın. **Giderildi (2026-12-09):** Uygulama, tedarikçi, risk ve kaynak bağlarına durum alanı eklendi: satır silinmez, "Kaldır" ile Kaldırıldı olur, "Geri al" ile döner; kaldırılmış bağ hesaplara ve onay görüntüsüne girmez, aynı bağ ikinci kez eklenmez. Bağın üst kaydı (`bia_id`) sonradan değiştirilemez (K-069 md. 5). Test: `tests/test_bolum07_eksik.py` (BiaBaglari).
- `BCM-AN-08` **[Eksik]** Sunucunun hesapladığı BİA açıkları listesi (açık CI riski, açık tedarikçi riski, planı
  olmayan onaylı BİA) BİA ekranında toplu gösterilmiyor. Öneri: Özet sekmesine "Açıklar" bölümü. **Giderildi (2026-12-09):** BİA Özet sekmesinde sunucunun hesapladığı "Açıklar" bölümü gösterilir: açık CI ve tedarikçi riski (dolaylı dahil), RTO ve RPO uyumsuzlukları, tedarikçi taahhüdü, tek kaynak ve onaylı BİA'yı kapsayan planın olmaması (K-069 md. 6). Test: `tests/test_bolum07_eksik.py` (BiaAciklari).
- `BCM-AN-09` **[Eksik]** Risk–BİA bağı tek yönlü; risk ekranında bağlı BİA'lar görünmez ve BİA'dan risk açılamaz.
  Öneri: risk detayına "İlgili BİA'lar" bölümü; BİA'dan kaynağı "İş etki analizi" olan risk açma kısayolu (bkz. Bölüm 04). **Giderildi (2026-12-09):** Risk ekranında "İlgili BİA'lar" bölümü var. Taslak BİA'nın Bağımlılıklar sekmesindeki "Risk aç" kaynağı "İş etki analizi" olan riski süreç, şirket ve birimi BİA'dan alarak açar ve BİA'ya bağlar; BİA ve risk yazma yetkisi birlikte aranır (K-069 md. 7). Test: `tests/test_bolum07_eksik.py` (BiaBaglari).
- `BCM-AN-10` **[Karar bekliyor]** Aynı süreç için birden çok onaylı BİA olabilir; süreç haritası yalnızca en son
  açılanı gösterir. Öneri: süreç ve şirket başına tek geçerli BİA kuralı veya "geçerli BİA" işareti. **Giderildi (2026-12-09):** Seçim politikaya bağlandı: `bcm.single_valid_bia` (varsayılan açık) ile aynı süreç ve şirket için yeni BİA onaylanınca önceki onaylı BİA "Yerini yenisi aldı" olur ve yenisine bağlanır; süreç haritası, plan hedef süresi, kriz ve plan uyarıları geçerli BİA'yı kullanır. Kurum birden çok geçerli BİA istiyorsa parametreyi kapatabilir (K-069 md. 8). Test: `tests/test_bolum07_eksik.py` (TekGecerliBia).
- `BCM-AN-11` **[Çelişki]** K-017 BİA'yı yıllık kodlu kayıtlar arasında sayar; kod yılsız (`BIA-0001`) üretilir
  (VERI_MODELI.md kodla uyumlu). Öneri: K-017 metnini veya kaynağın `code_yearly` ayarını eşitleyin. **Giderildi (2026-12-08):** Kod doğru: BİA yaşayan kayıttır ve kodu yılsızdır (`BIA-0001`). K-017'deki dönemsel kayıt listesi K-061 md. 7 ile düzeltildi (BCM-İK-02).
- `BCM-AN-12` **[Çelişki]** Kılavuz "Gözden geçirmeye gönder" der; düğmenin adı "Onaya gönder"dir. Kılavuz ayrıca
  "uygulamaların CMDB'deki kurtarma hedefleriyle karşılaştırın" der; CI kaydında kurtarma hedefi alanı yoktur. Öneri:
  kılavuzu düzeltin; CI'a kurtarma hedefi alanı eklenecekse karar yazın. **Giderildi (2026-12-08):** Kılavuz düğmeyi "Onaya gönder" diye anar ve CMDB'de kurtarma hedefi alanı olmadığını, RTO'nun plan adımlarının hedef süreleri ve tatbikatta gerçekleşen kurtarma süresiyle karşılaştırılacağını söyler (K-061 md. 20).

## 7.2 Süreklilik stratejisi ve planları

**Amaç.** Kritik süreçler için devreye alma ölçütü, strateji, ekip, iletişim, kurtarılacak uygulamalar ve dört aşamalı
adımlardan oluşan iş sürekliliği, felaket kurtarma, kriz, iletişim ve salgın planlarını hazırlamak, dört gözle
onaylamak, değişiklikte sürümlemek ve dönemsel olarak gözden geçirmek.

**Kapsam.** Dahil: plan kaydı, kapsadığı BİA'lar, strateji seçenekleri, kurtarılacak uygulamalar ve kurtarma sırası,
plan adımları, onaya gönderme, onay ve iade, onay anı sürüm görüntüsü, revizyon, yürürlükten kaldırma, bağlı doküman,
gözden geçirme takibi. Hariç: plan dokümanının yaşam döngüsü (bkz.
Bölüm 08), tatbikat (7.3), planın krizde devreye alınması (7.4).

**Dayanak.** ISO 22301:2019 md. 8.3 İş sürekliliği stratejileri ve çözümleri; md. 8.4 İş sürekliliği planları ve
prosedürleri. K-020, K-017, K-009.

**Tetikleyiciler.**
- Kullanıcı: İş Sürekliliği Planları listesinden yeni plan.
- Sağlık kontrolü ve Süreklilik Panosu "Onaylı planı olmayan kritik / yüksek BİA'lar" listesi.
- Takvim: GRC Takvimi'nde "Plan gözden geçirme"; Süreklilik Panosu'nda gözden geçirmesi geciken plan sayısı.
- Tatbikat veya kriz sonrası alınan dersler: sonucu başarılı olmayan tatbikat plan sahibine "plan gözden
  geçirilmeli" bildirimi ve İşlerim kaydı üretir (K-069); revizyon kararı plan sahibinindir.

**Girdiler / çıktılar.**
- Girdiler: onaylı veya hazırlanmakta olan BİA'lar ve RTO'ları, CMDB CI'ları, plan dokümanı, ekip ve iletişim
  bilgisi.
- Çıktılar: onaylı plan ve sürümü; kriz anında görev listesine dönüşen adımlar (7.4); tatbikatın bağlı olduğu plan
  (7.3); plan kapsamı göstergeleri.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Plan hazırlar, onaya gönderir, onaylar veya iade eder, revizyona alır, yürürlükten kaldırır | Plan, adım, uygulama, strateji seçeneği ve kapsam yazma (yönetim seviyesi); onay ve iade |
| Tedarikçi Yöneticisi | Yönetici ile aynı | Yönetici ile aynı |
| Birim Kullanıcısı | Planı inceler; plan adımında sorumlu olarak geçebilir | Salt okur (plan yazma yönetim seviyesi) |
| Denetçi | İnceler | Salt okur |
| Görüntüleyici | İnceler | Salt okur |
| Plan sahibi (kayıt düzeyi, Sahip) | Planın içeriği ve güncelliği; başarısız tatbikattan sonra gözden geçirme | Sistem rolü değil; kendi planını onaylayamaz, iade edemez |
| Hazırlayan (kayıt düzeyi, sistem yazar) | Kaydı açan | Kendi planını onaylayamaz, iade edemez |
| Adım sorumlusu (kayıt düzeyi, Sorumlu) | Adımı krizde yürütecek kişi veya ekip | Sistem rolü değil; krizde görev sorumlusu olur (7.4) |

### Süreç akışı

```mermaid
flowchart TD
    A["Hazırlayan (yönetim seviyesi): planı açar; tür, kapsam, aktivasyon ölçütü, strateji, ekip, iletişim"] --> B["Sistem: BSP kodu, sürüm 1.0, hazırlayan, varsayılan şirket"]
    B --> C["Hazırlayan: Kapsam sekmesinde BİA seçer"]
    C --> S["Hazırlayan: Strateji sekmesinde seçenekleri değerlendirir (seçim / ret gerekçeli)"]
    S --> D["Hazırlayan: aşama bazında adımları ekler, sıralar, gerekirse kaldırır"]
    D --> E["Hazırlayan: kurtarılacak uygulamaları ve sırasını ekler; tutarlılık uyarılarına bakar"]
    E --> F["Hazırlayan: gerekirse bağlı dokümanı seçer"]
    F --> G{"Zorunlu alanlar, en az bir adım ve gerekiyorsa onaylı BİA var mı?"}
    G -->|Hayır| D
    G -->|Evet| P["Hazırlayan: Onaya gönder; plan Onayda, içerik kilitli; onaylayıcılara bildirim"]
    P --> H{"Onaylayan yönetim rolünde ve hazırlayan/sahip dışında mı?"}
    H -->|Hayır| X["Sistem: onayı ve iadeyi reddeder"]
    H -->|Evet| Q{"İçerik onaylanabilir mi?"}
    Q -->|Hayır| Y["Onaylayan: İade et (gerekçe); plan taslağa döner"]
    Y --> C
    Q -->|Evet| I["Onaylayan: Onayla"]
    I --> J["Sistem: onay bilgisi, gözden geçirme tarihi ve sürüm görüntüsü; plan, adım, uygulama, strateji ve kapsam kilitlenir"]
    J --> K{"Değişiklik gerekli mi?"}
    K -->|Evet| L["Yönetim seviyesi: Revizyona al; sürüm küçük hanesi artar"]
    L --> C
    K -->|"Gözden geçirme zamanı, içerik geçerli"| R["Sahip veya yönetim seviyesi: Gözden geçirildi (not)"]
    R --> K
    K -->|Hayır| M["Yönetim seviyesi: gerekirse Yürürlükten kaldır; plan tamamen kilitlenir"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Tedarikçi Yöneticisi veya Yönetici | Yeni plan: Başlık, Plan türü, Şirket, Sahip, Kapsam açıklaması, Aktivasyon ölçütü, Strateji ve çözüm, Ekip ve roller, İletişim, Doküman | Başlık ve Sahip zorunlu; tür varsayılanı İş sürekliliği planı; kod `BSP-0001`; Sürüm 1.0; Hazırlayan yazılır; şirket boşsa varsayılan şirket |
| 2 | Hazırlayan | Kapsam sekmesi, "BİA seç" | Liste toptan değiştirilir; var olmayan BİA reddedilir; arayüz arşivdeki BİA'ları göstermez |
| 3 | Hazırlayan | Adımlar sekmesi, aşama başına "+ Adım": Yapılacak iş, Sorumlu, Sıra, Hedef süre (dk); "↑ / ↓" ile sıra | Aşama: Aktivasyon, Müdahale, Kurtarma, Normale dönüş; hedef süre negatif olamaz; sıra 1 veya büyük; sıralama etkin satırların tamamını alır (`ORDER`); plan Taslak değilse reddedilir (K-069) |
| 4 | Hazırlayan | Kapsam sekmesi, "+ Uygulama": CI, Kurtarma sırası, Hedef RTO (saat) | Aynı CI bir plana bir kez; kurtarma sırası 1 veya büyük ve etkin satırlarda tekil; Hedef RTO sıfır veya pozitif; plan Taslak değilse reddedilir (K-069) |
| 5 | Hazırlayan | Strateji sekmesi, "+ Seçenek": Seçenek, Strateji türü, Açıklama, BİA, Kurtarma süresi (saat), Tahmini maliyet, Kaynak gereksinimi, Karar, Seçim / ret gerekçesi | Karar: Önerildi, Seçildi, Reddedildi; seçim ve ret en az 10 karakterlik gerekçe ister; BİA yalnızca planın kapsadığı bir BİA olabilir; süre ve maliyet negatif olamaz; plan Taslak değilse reddedilir (K-069) |
| 6 | Hazırlayan | Adım veya uygulama satırında "Kaldır"; "Kaldırılanlar" listesinde "Geri al" | Satır silinmez, Kaldırıldı olur; etkin satırlar 1'den yeniden numaralanır, geri alınan satır sona eklenir; kaldırılan adım krizde göreve dönüşmez, sürüm görüntüsüne ve çevrimdışı kopyaya girmez (K-069) |
| 7 | Tedarikçi Yöneticisi veya Yönetici | "Onaya gönder" | Zorunlu alanlar (`bcm.plan_required_fields`), en az bir etkin adım ve `bcm.plan_bia_required_types` türlerinde kapsamda en az bir onaylı BİA; eksikler "Onaydan önce tamamlayın" uyarısında; durum Onayda; plan, adımlar, uygulamalar, strateji seçenekleri ve kapsam kilitlenir; onaylayıcılara `bcm.approval` (K-069) |
| 8 | Yönetici veya Tedarikçi Yöneticisi | "Onayla" (yalnızca Onayda; İşlerim: "Onay bekleyen süreklilik planları") | Rol, hazırlayan ve sahip denetimi (kullanıcı adı veya görünen ad); ön koşullar yeniden denetlenir; Onaylayan, Onay zamanı, gözden geçirme tarihi (BİA ile aynı kural, K-056); içerik görüntüsü planın sürüm numarasıyla saklanır; hazırlayan ve sahibe bildirim (K-069) |
| 9 | Yönetici veya Tedarikçi Yöneticisi | Onayda planda "İade et" (gerekçe) | BİA ile aynı kural (7.1 adım 10) (K-069) |
| 10 | Yönetim seviyesi | Onaylı planda "Bağlı doküman" | Onaylı planda formdan yalnızca bu alan değişir; gözden geçirme tarihi formdan girilmez |
| 11 | Yönetim seviyesi | "Revizyona al" | Durum Taslak; onay bilgisi temizlenir; Sürüm 1.0 → 1.1 (küçük hane artar) |
| 12 | Yönetim seviyesi | "Yürürlükten kaldır" (Taslak, Onayda veya Onaylı) | Durum Yürürlükten kalktı; son durum; alanlar, adımlar, uygulamalar, strateji seçenekleri ve BİA kapsamı kilitlenir (409, K-056) |
| 13 | Sahip (en az Yazma seviyesi) veya yönetim seviyesi | Onaylı planda "Gözden geçirildi" (not) | BİA ile aynı kural (7.1 adım 9) |
| 14 | Yönetim seviyesi | Süreklilik Panosu → "Kriz el kitabı (çevrimdışı)" | Tüm onaylı planlar tek, kendi içinde tam HTML dosyası; denetim izine `EXPORT`; panodaki "Çevrimdışı kopya" göstergesi tazelenir (K-056) |
| 15 | Okuma yetkisi olan kullanıcı | Onaylı plan ekranında "Çevrimdışı kopya" | Yalnızca onaylı plan (409); tek planlık HTML; denetim izine `EXPORT` |
| 16 | Okuma yetkisi olan kullanıcı | "Sürümler" sekmesi | Her onayın içerik görüntüsü (alanlar, etkin adımlar ve uygulamalar, kapsam BİA'ları, strateji seçenekleri) okunur (K-069) |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
    state "Taslak" as draft
    state "Onayda" as in_review
    state "Onaylı" as approved
    state "Yürürlükten kalktı" as retired
    [*] --> draft: Yeni plan
    draft --> in_review: Onaya gönder
    in_review --> approved: Onayla
    in_review --> draft: İade et (gerekçe)
    approved --> draft: Revizyona al
    draft --> retired: Yürürlükten kaldır
    in_review --> retired: Yürürlükten kaldır
    approved --> retired: Yürürlükten kaldır
    retired --> [*]
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Taslak | Hazırlanıyor, revizyonda veya iade edildi | Kayıt açılınca; "Revizyona al"; "İade et" | Revizyon: yönetim seviyesi; sürüm artar; iade: gerekçe ≥ 10 karakter (K-069) |
| Onayda | Onay bekliyor; içerik kilitli | Yönetim seviyesi ("Onaya gönder") | Onay ön koşulları (BCM-İK-26) (K-069) |
| Onaylı | Geçerli plan; krizde devreye alınabilir; tatbikat açılabilir | Yönetici veya Tedarikçi Yöneticisi ("Onayla") | Onaylayan hazırlayan/sahip değil; ön koşullar; içerik görüntüsü saklanır |
| Yürürlükten kalktı | Kullanılmıyor; son durum | Yönetim seviyesi | Panoda ve tatbikat hesaplarında sayılmaz |

Taslak plan "Onaya gönder" ile Onayda durumuna geçer; Onayda planın alanları, adımları, uygulamaları, strateji
seçenekleri ve kapsamı kilitlidir (K-069).

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| BCM-İK-21 | Plan türü: İş sürekliliği planı, Felaket kurtarma planı (BT), Kriz yönetim planı, Kriz iletişim planı, Salgın planı. | Sistem engeller (liste dışı değer) |
| BCM-İK-22 | Kod `BSP-0001` biçiminde sunucuda üretilir; ilk sürüm 1.0'dır. | Sistem otomatik yapar (K-017) |
| BCM-İK-23 | Plan, adım, kurtarılacak uygulama ve kapsamı yalnızca yönetim seviyesi (Tedarikçi Yöneticisi, Yönetici) yazar; birim kapsamı yoktur. | Sistem engeller |
| BCM-İK-24 | Adım aşamalardan birine aittir; ekranda ve krizde Aktivasyon → Müdahale → Kurtarma → Normale dönüş, aşama içinde Sıra ile sıralanır. | Sistem otomatik yapar |
| BCM-İK-25 | Adımın hedef süresi negatif olamaz. | Sistem engeller |
| BCM-İK-26 | Plan önce "Onaya gönder" ile Onayda durumuna geçer; onay ve iade yalnızca Onayda yapılır. Gönderim ve onay için `bcm.plan_required_fields` alanları dolu, en az bir etkin adım ve `bcm.plan_bia_required_types` türlerinde kapsamda en az bir onaylı BİA gerekir; onaylayan ve iade eden Yönetici veya Tedarikçi Yöneticisidir, hazırlayan veya sahip olamaz (K-069). | Sistem engeller; politika parametresi |
| BCM-İK-27 | Onaylı planda yalnızca gözden geçirme tarihi ("Gözden geçirildi" ile) ve bağlı doküman değişir; adımlar, uygulamalar, strateji seçenekleri ve BİA kapsamı değişmez. Onaydaki planda hiçbir alan ve satır değişmez (K-069). | Sistem engeller |
| BCM-İK-28 | Revizyon sürümün küçük hanesini bir artırır (1.0 → 1.1); küçük hane sayı değilse `<ana>.1` olur. | Sistem otomatik yapar |
| BCM-İK-29 | Onayda gözden geçirme tarihi BİA ile aynı kurala göre konur: onay günü + `bcm.review_months` (K-056). | Politika parametresi (`bcm.review_months`, 12 ay) |
| BCM-İK-30 | Onaylı ve kritikliği Kritik veya Yüksek olan BİA'nın onaylı bir planda yer almaması işaretlenir. | Sistem uyarır / işaretler (sağlık kontrolü, pano) |
| BCM-İK-31 | `bcm.plan_bia_required_types` türündeki planda kapsamda en az bir onaylı BİA aranır (BCM-İK-26). Plan ekranı tutarlılık uyarısı gösterir: kapsam BİA'sının uygulama bağımlılığı planda kurtarılacak uygulama değil; uygulamanın Hedef RTO'su BİA gereksiniminden (gereken RTO, yoksa BİA RTO'su) uzun (bu iki uyarı `bcm.plan_bia_required_types` türlerinde); seçilen stratejinin kurtarma süresi kapsamdaki en kısa RTO'dan uzun; kapsamdaki BİA'nın yerini yenisi aldı. Uyarılar onayı engellemez (K-069). | Sistem uyarır / işaretler |
| BCM-İK-74 | Kurtarılacak uygulamanın Hedef RTO'su sıfır veya pozitiftir; kurtarma sırası 1'den başlar ve etkin satırlarda tekrar etmez (K-069). | Sistem engeller |
| BCM-İK-75 | Adım ve uygulama satırı silinmez, "Kaldırıldı" olur; etkin satırlar her kaldırma ve geri almada 1'den yeniden numaralanır; sıra yalnızca taslakta "↑ / ↓" ile değişir; kaldırılan adım krizde göreve dönüşmez (K-069). | Sistem otomatik yapar; sistem engeller |
| BCM-İK-76 | Strateji seçeneği (ISO 22301 md. 8.3) plan altında tutulur; "Seçildi" ve "Reddedildi" en az 10 karakterlik gerekçe ister; seçenek yalnızca planın kapsadığı BİA'ya bağlanır; plan Taslak değilse değişmez (K-069). | Sistem engeller |
| BCM-İK-77 | Her plan onayında içerik görüntüsü (alanlar, etkin adımlar ve uygulamalar, kapsam BİA'ları, strateji seçenekleri) planın sürüm numarasıyla değiştirilemez sürüm kaydına yazılır (K-069). | Sistem otomatik yapar (`immutable=True`) |

### Kabuller

- `BCM-KB-07` Plan yönetim seviyesinde tutulur; birimlere dağıtılmış yazma yoktur (K-020).
- `BCM-KB-08` Planın ayrıntılı metni plan kaydının metin alanlarında veya bağlı dokümanda durur; doküman yaşam
  döngüsü ve onayı doküman yönetimindedir (bkz. Bölüm 08).
- `BCM-KB-09` Revizyon yeni kayıt açmaz; aynı kayıt taslağa döner ve sürüm artar. Önceki onaylı içerik "Sürümler"
  sekmesindeki değiştirilemez görüntüden okunur (K-069).
- `BCM-KB-10` Onaylı planda doküman bağı revizyonsuz güncellenebilir; bu alan planın içeriği sayılmaz. Gözden geçirme
  tarihi yalnızca onayda ve "Gözden geçirildi" işlemiyle ilerler (K-056).
- `BCM-KB-24` Çevrimdışı kopya platform dışında saklanır (şifreli taşınabilir bellek, kriz ekibinin cihazları, basılı
  nüsha); doküman yönetimine konmaz, çünkü platform kesintisinde de erişilebilir olmalıdır (K-056).

### Varsayımlar

- `BCM-V-05` Adımın Sorumlu alanı kullanıcı adı veya görünen adla yazılır. Geçersizse: krizde görev sorumlusuyla
  eşleşmez; görev "Kriz görevlerim" listesine düşmez ve yalnızca yönetim seviyesindeki kullanıcı günceller (7.4).
- `BCM-V-06` Strateji ve çözüm seçenekleri (ISO 22301 md. 8.3) planın Strateji sekmesinde değerlendirilir; "Strateji ve
  çözüm" alanı seçilen çözümün özetidir (K-069). Geçersizse: seçenek kaydedilmezse değerlendirme kanıtı yalnızca özet
  metinde kalır; kurum `bcm.plan_required_fields` listesine "seçilmiş strateji seçeneği"ni ekleyerek bunu zorunlu
  yapabilir.
- `BCM-V-07` Sürüm alanını kullanıcılar elle değiştirmez (alan taslakta formdan düzenlenebilir). Geçersizse: sürüm
  geçmişi ile revizyon sayısı uyuşmaz.

### İstisnalar ve hata durumları

- "Onaylı planda yalnızca bağlı doküman değişir; içerik için revizyona alın, gözden geçirme tarihi için "Gözden
  geçirildi" işlemini kullanın".
- "Yürürlükten kalkmış plan değiştirilmez"; "Yürürlükten kalkmış planın adımları ve uygulamaları değiştirilmez".
- "Bu alanlar sunucu tarafından yazılır: review_date" (formdan gözden geçirme tarihi).
- "Gözden geçirme notu gerekli (en az 10 karakter): neye bakıldı, içerik hâlâ geçerli mi"; "Yalnızca onaylı kayıt
  gözden geçirilir; taslak kayıt onayla güncellenir".
- "Onaylı planın adımları ve uygulamaları değiştirilmez; önce revizyona alın"; "Onaylı planın kapsamı değiştirilmez;
  önce revizyona alın".
- "Hedef süre negatif olamaz"; "Onaydan önce tamamlayın: kapsam, devreye alma ölçütü, strateji ve çözüm, ekip ve
  roller, iletişim, en az bir adım, kapsamda en az bir onaylı BİA" (eksik olanlar sayılır, K-069).
- "bia_ids tam sayı listesi olmalı"; "Bulunamayan BİA seçildi".
- "Onay ve iadeyi Yönetici veya Tedarikçi Yöneticisi yapar"; "Hazırlayan veya sahibi kendi kaydını onaylayamaz veya iade
  edemez (dört göz)"; "İade gerekçesi yazın (en az 10 karakter): neyin düzeltilmesi gerekiyor"; "Bu durumda bu işlem
  yapılamaz".
- "Onaydaki plan değiştirilmez; değişiklik gerekiyorsa onaylayan iade eder"; "Onaydaki planın adımları ve uygulamaları
  değiştirilmez; …" (strateji seçenekleri ve kapsam için de) (K-069).
- "recovery_order: kurtarma sırası 1 veya büyük olmalı"; "recovery_order: bu kurtarma sırası planda başka bir
  uygulamada; sırayı listedeki yukarı / aşağı düğmeleriyle değiştirin"; "Hedef RTO sıfır veya pozitif saat olmalı";
  "position: sıra 1 veya büyük olmalı"; "plan_id: satırın planı değiştirilmez; …"; "ids etkin satırların tamamı olmalı
  (her biri bir kez)" (K-069).
- "rationale: seçilen veya reddedilen seçenek için gerekçe yazın (en az 10 karakter)"; "bia_id: seçenek yalnızca planın
  kapsadığı bir BİA'ya bağlanır"; "estimated_cost: tahmini maliyet negatif olamaz" (K-069).
- Yürürlükten kalkmış planın alanları, adımları, uygulamaları ve kapsamı sunucuda kilitlidir; ekran planın kalktığını
  bildirir (K-056).

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| İş Sürekliliği Planı (`tdr_bc_plans`) | Plan üst bilgisi | Plan türü, Şirket, Sahip, Durum (Taslak, Onayda, Onaylı, Yürürlükten kalktı), Sürüm, Kapsam açıklaması, Aktivasyon ölçütü, Strateji ve çözüm, Ekip ve roller, İletişim, Doküman, Hazırlayan, Onaylayan, Onay zamanı, Gözden geçirme tarihi, Son gözden geçirme, Son gözden geçiren, İade gerekçesi | Onayda tamamen, onaylıda (doküman hariç) kilitli, kalkmışta tamamen kilitli; gözden geçirme alanları ve iade gerekçesi salt okunur; `BSP` |
| Planın Kapsadığı BİA'lar (`tdr_bc_plan_bias`) | Plan–BİA bağı | Plan, BİA | Toptan değiştirilir; taslak dışında kilitli; tekil: plan + BİA |
| Planda Kurtarılacak Uygulamalar (`tdr_bc_plan_applications`) | Kurtarma sırası | Plan, CI, Kurtarma sırası, Hedef RTO (saat), Not, Durum (Etkin, Kaldırıldı) | Taslak dışında kilitli; silinmez; kurtarma sırası etkin satırlarda tekil; tekil: plan + CI |
| Plan Adımları (`tdr_bc_plan_steps`) | Aşamalı eylem listesi | Plan, Aşama, Sıra, Yapılacak iş, Sorumlu, Hedef süre (dk), Durum (Etkin, Kaldırıldı) | Taslak dışında kilitli; silinmez |
| Strateji Seçenekleri (`tdr_bc_strategies`) | ISO 22301 md. 8.3 strateji ve çözüm seçenekleri | Plan, BİA, Seçenek, Strateji türü, Açıklama, Kurtarma süresi (saat), Tahmini maliyet, Kaynak gereksinimi, Karar, Seçim / ret gerekçesi | Taslak dışında kilitli; kod yok (K-069) |
| BİA ve Plan Sürümleri (`tdr_bcm_versions`, bkz. 7.1) | Onay anı görüntüsü | Kayıt türü, Kayıt, Sürüm, Onaylayan, Onay zamanı, İçerik | Değiştirilemez (K-069) |

### Kontroller, izlenebilirlik ve raporlama

- **Denetim izi:** plan, adım, uygulama ve strateji seçeneği için `CREATE`/`UPDATE` (kaldırma ve geri alma dahil);
  kapsam değişikliği `LINK` (BİA kimlikleri); sıralama `ORDER`; geçişler `SUBMIT`, `APPROVE` (sürüm), `RETURN`
  (gerekçe), `REVISE`, `ARCHIVE`; gözden geçirme `REVIEW` (önceki ve yeni tarih, not); çevrimdışı kopya `EXPORT` (el
  kitabında plan kodları) (K-069).
- **Dört göz:** onaylayan ≠ hazırlayan ve ≠ sahip (kullanıcı adı veya görünen ad; rol ve yetki matrisinde listelenir).
- **Plan ekranı:** Özet (sürüm, adım ve BİA sayısı, son tatbikat; tatbikat zamanı geçtiyse uyarı; iade gerekçesi;
  "Onaydan önce tamamlayın" eksikleri; "Tutarlılık uyarıları"; başarısız tatbikattan sonra "plan gözden
  geçirilmeli" uyarısı), Adımlar (aşama bazında, "↑ / ↓", "Kaldırılanlar"), Kapsam (BİA'ların RTO ve MTPD'si,
  kurtarılacak uygulamalar), Strateji, Tatbikatlar, Sürümler (K-069).
- **Süreklilik Panosu:** "Onaylı plan" (gözden geçirmesi geciken ve onay bekleyen plan sayısıyla, K-069), "Planı
  olmayan kritik BİA'lar",
  "Tatbikatı yapılmamış veya geciken planlar", "Çevrimdışı kopya" (son el kitabı tarihi; `bcm.offline_copy_days`
  günden eskiyse veya sonrasında plan onaylandıysa "yenilenmeli") (K-056).
- **GRC Sağlık Kontrolü:** "Onaylı planı olmayan kritik / yüksek BİA'lar" (önem kritik).
- **GRC Takvimi:** "Plan gözden geçirme". **İşlerim:** "Gözden geçirme zamanı gelen süreklilik planlarım" (sahibe,
  30 gün kala) (K-056); "Onay bekleyen süreklilik planları" (yönetim seviyesine, sahibi veya hazırlayanı olduğu planlar
  hariç); "Tatbikat sonrası gözden geçirilecek planlarım" (sahibe). Günlük e-posta özetinde "Onay bekleyen süreklilik
  planları" ve "Tatbikat sonrası gözden geçirilecek planlar" bölümleri (K-069).
- **Bildirim:** `bcm.approval` (onaya gönderme, onay, iade), `bcm.exercise_feedback` (plan sahibine) (K-069).
- **Doküman ekranı:** bağlı dokümanın İlişkiler sekmesinde "Süreklilik planları" (bkz. Bölüm 08).

### Diğer süreçlerle bağ ve entegrasyon

- **7.1:** plan kapsamı BİA'lardır; BİA ekranında "Kapsayan planlar" ve son tatbikat tarihi görünür.
- **7.3:** tatbikat onaylı bir plana bağlıdır; planın son tamamlanan tatbikatı tatbikat zamanını belirler; başarılı
  olmayan tatbikat plan sahibinden gözden geçirme ister (K-069).
- **7.4:** kriz ilanında yalnızca onaylı planlar seçilebilir; etkin adımlar görev listesine, kapsadığı geçerli BİA'lar
  etkilenen süreçlere kopyalanır.
- **Bölüm 08:** plan dokümana (`Doküman`) ve CMDB CI'larına bağlanır.

### Açık noktalar ve öneriler

- `BCM-AN-13` **[Eksik]** Plan onayında ara durum, onay kuyruğu ve bildirim yok: taslak plan İşlerim'e veya günlük özete
  düşmez; onaylayıcı planı kendisi bulmalıdır. Öneri: BİA'daki gibi "Onaya gönder" ve "Onay bekleyen planlar" listesi. **Giderildi (2026-12-09):** Planda da "Onaya gönder" ve Onayda ara durumu var; onaylayıcı onaylar veya gerekçeyle iade eder. Onay bekleyen planlar yönetim seviyesindeki kullanıcının İşlerim'inde ("Onay bekleyen süreklilik planları") ve günlük özetinde görünür; gönderim, onay ve iade `bcm.approval` bildirimi üretir, panoda onay bekleyen plan sayısı görünür (K-069 md. 9). Test: `tests/test_bolum07_eksik.py` (PlanOnayi).
- `BCM-AN-14` **[Eksik]** Onay ön koşulu yalnızca "en az bir adım"dır; kapsadığı BİA, aktivasyon ölçütü, ekip ve
  iletişim alanları boş bir plan onaylanabilir; kapsamdaki BİA'nın onaylı olması aranmaz. Öneri: ISO 22301 md. 8.4
  içeriğine göre zorunlu alan listesi ve en az bir onaylı BİA koşulu. **Giderildi (2026-12-09):** Gönderim ve onay için `bcm.plan_required_fields` alanları (varsayılan kapsam, devreye alma ölçütü, strateji, ekip, iletişim; bağlı doküman ve seçilmiş strateji seçeneği eklenebilir), en az bir etkin adım ve `bcm.plan_bia_required_types` türlerinde (varsayılan iş sürekliliği, felaket kurtarma, salgın) kapsamda en az bir onaylı BİA aranır; eksikler plan ekranında listelenir. Listeleri kurum Politika Parametreleri'nden değiştirebilir (K-069 md. 10). Test: `tests/test_bolum07_eksik.py` (PlanOnayi).
- `BCM-AN-15` **[Risk]** Onaylı planın gözden geçirme tarihi revizyonsuz ileri alınabilir; yürürlükten kalkmış plan
  sunucuda kilitli değildir. Öneri: gözden geçirme tarihini yalnızca "Gözden geçirildi" işlemiyle değiştirin; kalkmış
  planı da kilitleyin. **Giderildi (2026-12-08):** Onaylı planın gözden geçirme tarihi yalnızca "Gözden geçirildi" işlemiyle ilerler; onaylı planda formdan yalnızca bağlı doküman değişir. Yürürlükten kalkmış planın alanları, adımları, uygulamaları ve BİA kapsamı sunucuda kilitlidir (409) (K-056). Test: `tests/test_bolum07_sureklilik.py` (GozdenGecirme).
- `BCM-AN-16` **[Eksik]** Kurtarılacak uygulamalar kapsam BİA'larının uygulama bağımlılıklarıyla karşılaştırılmıyor;
  Hedef RTO negatiflik ve BİA RTO'su ile tutarlılık denetimi yok; kurtarma sırasında tekrar engellenmiyor. Öneri:
  plan ekranında "BİA'da olup planda olmayan uygulamalar" ve "Hedef RTO > BİA RTO" uyarıları. **Giderildi (2026-12-09):** Hedef RTO sıfır veya pozitif olmalıdır; kurtarma sırası etkin satırlarda tekrar edemez. Plan ekranının "Tutarlılık uyarıları" kapsam BİA'larında olup planda olmayan uygulamaları ve BİA gereksiniminden uzun Hedef RTO'yu gösterir (`bcm.plan_bia_required_types` türlerinde); uyarılar onayı engellemez (K-069 md. 11). Test: `tests/test_bolum07_eksik.py` (PlanIcerigi).
- `BCM-AN-17` **[Eksik]** Adım ve uygulama satırı kaldırılamaz (silme yok, durum yok); sıra yeniden numaralanmaz.
  Öneri: satıra "Kaldırıldı" durumu; sıralama düzenleyicisi. **Giderildi (2026-12-09):** Adım ve uygulama satırları "Kaldır" ile Kaldırıldı olur, "Geri al" ile döner; etkin satırlar her değişiklikte 1'den yeniden numaralanır ve taslakta "↑ / ↓" ile sıralanır. Kaldırılan adım krizde göreve dönüşmez (K-069 md. 12). Test: `tests/test_bolum07_eksik.py` (PlanIcerigi).
- `BCM-AN-18` **[Eksik]** Strateji ve çözümler (ISO 22301 md. 8.3) serbest metindir; seçenekler, maliyet, kaynak
  gereksinimi ve seçim gerekçesi yapılandırılmamış. Öneri: plan veya BİA altında strateji seçeneği kaydı. **Giderildi (2026-12-09):** Planın "Strateji" sekmesinde strateji seçenekleri (`tdr_bc_strategies`) tutulur: tür, kurtarma süresi, tahmini maliyet, kaynak gereksinimi, karar (önerildi / seçildi / reddedildi) ve gerekçe; seçim ve ret gerekçe ister, seçenek kapsamdaki BİA'ya bağlanabilir. Seçilen seçeneğin kurtarma süresi en kısa RTO'dan uzunsa plan uyarı verir (K-069 md. 13). Test: `tests/test_bolum07_eksik.py` (PlanIcerigi).
- `BCM-AN-19` **[Çelişki]** Kılavuz onaylı planda "yeni revizyon açılır" der; sistem yeni kayıt açmaz, aynı kaydı taslağa
  çevirip sürümü artırır ve önceki onaylı içeriği saklamaz (bkz. BCM-AN-02). Öneri: kılavuz metnini düzeltin veya plan
  için de onay anı görüntüsü tutun. **Giderildi (2026-12-08):** Kılavuz düzeltildi: Revizyona alınca yeni kayıt açılmaz; aynı plan taslağa döner, sürüm artar (1.0 → 1.1) ve önceki onaylı içeriğin kopyası tutulmaz; değişiklik denetim izinde görünür (K-061 md. 20). Onay anı görüntüsü ayrı açık noktadır (BCM-AN-02).

## 7.3 Tatbikat programı ve tatbikat bulguları

**Amaç.** Onaylı planların düzenli aralıklarla sınanmasını planlamak ve kaydetmek; hedef ve gerçekleşen kurtarma
süresini karşılaştırmak; sonucu ve alınan dersleri kayda geçirmek; tatbikatta görülen eksikleri GRC bulgusu olarak
açıp düzeltici faaliyet akışına sokmak.

**Kapsam.** Dahil: dönemlik tatbikat programı ve kapsaması, tatbikat kaydı, hedef sürenin türetilmesi, katılımcı ve
yanıt kaydı, sonuçlandırma, gerekçeli iptal, rapor güncellemesi, başarısız sonucun plana geri beslenmesi, tatbikat
bulgusu açma, tatbikat aralığı ve RTO açığı göstergeleri. Hariç: bulgu ve DÖF yaşam döngüsü (bkz. Bölüm 06), kriz
kapanışında otomatik açılan "Gerçek olay (kriz)" kaydının oluşumu (7.4).

**Dayanak.** ISO 22301:2019 md. 8.5 Tatbikat programı; md. 8.6 Belgelerin ve yeteneklerin değerlendirilmesi. K-020,
K-017, K-027 (gerçek olay tatbikatı).

**Tetikleyiciler.**
- Politika: `bcm.exercise_months` (12) ay içinde tamamlanmış tatbikatı olmayan onaylı plan sağlık kontrolünde ve
  panoda işaretlenir; plan ekranında "Tatbikat zamanı geçti" uyarısı.
- Kullanıcı: Süreklilik Panosu "+ Tatbikat" ve "+ Tatbikat programı", plan ekranında "+ Tatbikat planla", program
  ekranında "+ Tatbikat", Tatbikatlar ve Tatbikat Programları listeleri.
- Takvim: GRC Takvimi'nde "Tatbikat"; yöneten kişinin İşlerim'inde "Yöneteceğim tatbikatlar".
- Kriz kapanışı: gerçek olay tatbikatı (7.4).

**Girdiler / çıktılar.**
- Girdiler: onaylı plan; planın kapsadığı geçerli BİA'ların RTO'su; tatbikat programı; senaryo, hedefler,
  katılımcılar ve yanıtları.
- Çıktılar: tamamlanmış tatbikat (sonuç, gerçekleşen süre, alınan dersler, rapor); RTO açığı; yanıt oranı ve süresi;
  program kapsaması; tatbikata bağlı GRC bulguları; planın tatbikat tarihinin yenilenmesi; başarısız sonuçta plan
  sahibine gözden geçirme isteği.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Programı ve tatbikatı planlar, sonuçlandırır; tatbikattan bulgu açar | Program ve tatbikat yazma; tatbikattan bulgu açma (`bcm.exercise_finding_roles`) |
| Tedarikçi Yöneticisi | Programı ve tatbikatı planlar, sonuçlandırır; tatbikattan bulgu açar | Program ve tatbikat yazma (yönetim seviyesi); tatbikattan bulgu açma (varsayılan politikada, K-069) |
| Denetçi | Tatbikatı ve bulguları inceler; tatbikattan bulgu açar; bulguyu GRC'de izler (Bölüm 06) | Tatbikatta salt okur; tatbikattan bulgu açma (varsayılan politikada, K-069) |
| Birim Kullanıcısı | İnceler; katılımcı olabilir | Salt okur |
| Görüntüleyici | İnceler | Salt okur |
| Yöneten (kayıt düzeyi, Yöneten) | Tatbikatı yürütür | Sistem rolü değil; planlı tatbikat İşlerim'ine düşer |
| Katılımcılar (kayıt düzeyi, Tatbikat Katılımcıları satırı; serbest metin özeti de kalır) | Tatbikata katılır; çağrı ağacında yanıt verir | Sistem rolü değil; yanıt ve yanıt süresi kaydedilir; kurum dışından olabilir; iş ataması yok (K-069) |
| Program sorumlusu (kayıt düzeyi, Sorumlu) | Dönemin tatbikat programını yürütür | Sistem rolü değil (K-069) |
| Plan sahibi (kayıt düzeyi, 7.2) | Başarılı olmayan tatbikattan sonra planı gözden geçirir | `bcm.exercise_feedback` bildirimi ve İşlerim kaydı (K-069) |
| Bulgu sahibi (kayıt düzeyi, Sahip) | Bulguyu giderir | Bkz. Bölüm 06 |

### Süreç akışı

```mermaid
flowchart TD
    P0["Yönetim seviyesi: dönemlik tatbikat programı (dönem, sorumlu, hedefler, en az tür sayısı)"] --> A
    A["Yönetim seviyesi: + Tatbikat planla (onaylı plan, program, tür, senaryo, tarih)"] --> A2{"Plan onaylı ve tarih program dönemi içinde mi?"}
    A2 -->|Hayır| J0["Sistem: kaydı reddeder"]
    A2 -->|Evet| B{"Hedef kurtarma süresi girildi mi?"}
    B -->|Hayır| C["Sistem: planın geçerli BİA'larındaki en küçük RTO'dan hedefi türetir"]
    B -->|Evet| D["Sistem: TAT kodunu üretir, kaydı Planlandı açar"]
    C --> D
    D --> D2["Yönetim seviyesi: katılımcılar ve yanıtları (çağrı ağacı)"]
    D2 --> E["Yöneten: tatbikatı yürütür (İşlerim, GRC Takvimi)"]
    E --> F{"Tatbikat yapıldı mı?"}
    F -->|Hayır| G["Yönetim seviyesi: İptal et (gerekçe); kayıt panoda, takvimde ve programda kalır"]
    F -->|Evet| H["Yönetim seviyesi: Sonuçlandır (tarih, gerçekleşen süre, sonuç, dersler, rapor)"]
    H --> I{"Tarih, sonuç ve dersler tamam; hedef aşıldıysa sonuç Başarılı değil mi?"}
    I -->|Hayır| J["Sistem: kaydı reddeder"]
    I -->|Evet| K["Sistem: Tamamlandı; kayıt ve katılımcılar kilitlenir; planın tatbikat tarihi yenilenir"]
    K --> FB{"Sonuç Başarılı mı?"}
    FB -->|Hayır| FR["Sistem: plan sahibine 'plan gözden geçirilmeli' bildirimi ve İşlerim kaydı"]
    FR --> FS["Plan sahibi: Gözden geçirildi veya Revizyona al (7.2)"]
    K --> L{"Eksiklik var mı?"}
    L -->|Evet| M["Bulgu açabilen rol: + Bulgu (süreç ve şirket önerilir)"]
    M --> N["Sistem: kaynağı Tatbikat olan GRC bulgusu açar, tatbikata bağlar"]
    N --> O["Bulgu sahibi: DÖF akışı (Bölüm 06)"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Tedarikçi Yöneticisi veya Yönetici | Tatbikat Programları → yeni program: Başlık, Dönem başı, Dönem sonu, Sorumlu, Durum (Taslak, Yürürlükte, Kapandı), Hedefler, En az tatbikat türü sayısı, Not | Kod `TAP-YYYY-0001`; dönem sonu başlangıçtan önce olamaz; tür sayısı 1–7; Kapandı programda yalnızca not değişir; program ekranı onaylı planların kapsamasını (sınanan, planlanan, programda tatbikatı olmayan), tür çeşitliliğini, durum sayılarını ve yanıt oranını gösterir (K-069) |
| 2 | Tedarikçi Yöneticisi veya Yönetici | Yeni tatbikat: Başlık, Tatbikat türü, Plan, Tatbikat programı, Senaryo, Hedefler, Planlanan tarih, Yöneten, Katılımcılar, Hedef kurtarma (dk) | Başlık, Plan, Senaryo, Planlanan tarih zorunlu; plan onaylı olmalı (Gerçek olay türü hariç); program seçilirse planlanan tarih programın dönemi içinde, program Kapandı değil; tür varsayılanı Masa başı; kod `TAT-YYYY-0001`; hedef boşsa planın kapsadığı geçerli BİA'ların en küçük RTO'su × 60 dakika (K-069) |
| 3 | Yöneten | Tatbikatı yürütür | "Yöneteceğim tatbikatlar" (Planlandı durumundakiler); GRC Takvimi; Süreklilik Panosu "Yaklaşan tatbikatlar" (ilk 20) |
| 4 | Yönetim seviyesi | "+ Katılımcı": Katılımcı, Ekipteki rolü, İletişim, Yanıt, Yanıt süresi (dk), Not | Yanıt: Bekleniyor, Yanıt verdi, Yanıt vermedi, Ulaşılamadı; yanıt süresi yalnızca yanıt verende ve negatif değil; yalnızca Planlandı durumunda; ekran yanıt oranını (bekleyenler hariç), ortalama ve en uzun yanıt süresini gösterir (K-069) |
| 5 | Yönetim seviyesi | "Sonuçlandır" → "Tatbikatı tamamla": Gerçekleşen tarih, Gerçekleşen kurtarma (dk), Sonuç, Alınan dersler, Rapor | Gerçekleşen tarih zorunlu ve gelecekte olamaz; Sonuç ve Alınan dersler zorunlu; gerçekleşen > hedef ise Sonuç Başarılı olamaz; durum Tamamlandı; sonuç Başarılı değilse plan sahibine `bcm.exercise_feedback` (K-069) |
| 6 | Yönetim seviyesi | "İptal et": İptal gerekçesi | Gerekçe en az 10 karakter; iptal kaydı kilitlenir (Rapor ve Alınan dersler hariç); bu yılın iptalleri panoda gerekçesiyle, GRC Takvimi'nde "İptal:" önekiyle ve programda listelenir (K-069) |
| 7 | `bcm.exercise_finding_roles` rolleri (varsayılan Yönetici, Denetçi, Tedarikçi Yöneticisi) | "+ Bulgu": Başlık, Önem, Sahip, Hedef tarih, Açıklama | Kullanıcı oturumu ve tatbikat okuma yetkisi; rol politikada; iptal edilen tatbikattan açılmaz; bulgunun kaynağı Tatbikat; süreç (planın en kısa RTO'lu geçerli BİA'sının süreci) ve şirket (planın şirketi) önerilir; açıklamaya "Kaynak: «tatbikat kodu» — «başlık»" eklenir; bağ kaydı açılır (K-069) |
| 8 | Yönetim seviyesi | "Raporu güncelle" (tamamlanmış kayıtta) | Yalnızca Rapor ve Alınan dersler değişir |
| 9 | Plan sahibi | İşlerim "Tatbikat sonrası gözden geçirilecek planlarım" → plan ekranında "Gözden geçirildi" veya "Revizyona al" | Plan, onayından sonra yapılmış başarılı olmayan tatbikattan sonra gözden geçirilene veya revizyona alınana kadar listede ve plan ekranında uyarıda kalır (K-069) |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
    state "Planlandı" as planned
    state "Tamamlandı" as completed
    state "İptal" as cancelled
    [*] --> planned: Tatbikat planla
    [*] --> completed: Kriz kapanışı veya doğrudan tamamlanmış kayıt
    planned --> completed: Sonuçlandır
    planned --> cancelled: İptal et (gerekçe)
    completed --> [*]
    cancelled --> [*]
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Planlandı | Yapılacak tatbikat | Kayıt açılınca | Tüm alanlar düzenlenebilir |
| Tamamlandı | Sonuçlandı; kilitli (Rapor ve Alınan dersler hariç) | Yönetim seviyesi ("Sonuçlandır"); kriz kapanışında sistem | Tarih ≤ bugün; Sonuç ve Alınan dersler dolu; hedef aşıldıysa Başarılı değil |
| İptal | Yapılmayacak; kilitli (Rapor ve Alınan dersler hariç); panoda, takvimde ve programda görünür | Yönetim seviyesi ("İptal et") | İptal gerekçesi en az 10 karakter (K-069) |

Durum alanı sunucuda salt okunur değildir (API ile de değişebilir); kurallar durum değerine göre işler. Arayüz iptali
"İptal et", sonuçlandırmayı "Sonuçlandır" düğmesiyle yapar.

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| BCM-İK-32 | Tatbikat bir plana bağlıdır; Başlık, Senaryo ve Planlanan tarih zorunludur. | Sistem engeller |
| BCM-İK-33 | Tatbikat türü: Masa başı, Adım adım gözden geçirme, Simülasyon, İşlevsel test, Tam ölçekli (DR) test, Çağrı ağacı, Gerçek olay (kriz). | Sistem engeller (liste dışı değer) |
| BCM-İK-34 | Kod `TAT-YYYY-0001` biçiminde sunucuda üretilir. | Sistem otomatik yapar (K-017) |
| BCM-İK-35 | Hedef kurtarma süresi verilmezse, kayıt açılırken planın kapsadığı BİA'ların en küçük RTO'su dakikaya çevrilerek yazılır; yerini yenisine bırakmış BİA için geçerli BİA'nın RTO'su kullanılır (K-069). | Sistem otomatik yapar |
| BCM-İK-36 | Tamamlanan tatbikatta gerçekleşen tarih zorunludur ve bugünden sonra olamaz. | Sistem engeller |
| BCM-İK-37 | Tamamlanan tatbikatta Sonuç ve Alınan dersler zorunludur. | Sistem engeller |
| BCM-İK-38 | Gerçekleşen kurtarma süresi hedefi aşarsa Sonuç "Başarılı" olamaz. | Sistem engeller (bkz. BCM-AN-20 istisnası) |
| BCM-İK-39 | Tamamlanmış veya iptal edilmiş tatbikatta yalnızca Rapor ve Alınan dersler değişir. | Sistem engeller |
| BCM-İK-40 | Tatbikattan bulgu açabilen roller politikadadır (varsayılan Yönetici, Denetçi, Tedarikçi Yöneticisi; liste boş olamaz); kullanıcı oturumu ve tatbikat okuma yetkisi gerekir; iptal edilen tatbikattan bulgu açılmaz (K-069). | Politika parametresi (`bcm.exercise_finding_roles`); sistem engeller |
| BCM-İK-41 | Tatbikat bulgusunun kaynağı "Tatbikat"tır; açıklamaya tatbikat kodu eklenir; bulgu tatbikata bağlanır; süreç ve şirket plandan önerilir (gönderilmemişse yazılır) (K-069). | Sistem otomatik yapar |
| BCM-İK-42 | Onaylı plan, son `bcm.exercise_months` ayda (ay 30,44 gün sayılır) tamamlanmış bir tatbikatla sınanmamışsa işaretlenir; planın sonraki tatbikat tarihi son tamamlanan tatbikat tarihine bu süre eklenerek hesaplanır. | Politika parametresi (`bcm.exercise_months`, 12); sistem uyarır |
| BCM-İK-43 | Tamamlanmış tatbikatta gerçekleşen süre hedefi aştıysa RTO açığı olarak listelenir. | Sistem uyarır / işaretler |
| BCM-İK-44 | Tatbikat yalnızca onaylı plana açılır (plan sonradan değiştirilirse yeniden denetlenir); "Gerçek olay (kriz)" kaydı kriz kapanışında sistemce açılır ve bu koşula girmez (K-069). | Sistem engeller |
| BCM-İK-78 | Tatbikat programı dönemlik kayıttır (`TAP-YYYY-0001`); programa bağlı tatbikatın planlanan tarihi programın dönemi içinde olmalı; Kapandı programa tatbikat eklenmez ve programda yalnızca not değişir. Program kapsaması (sınanan, planlanan ve programda tatbikatı olmayan onaylı planlar), tür çeşitliliği ve yanıt oranı hesaplanır (K-069). | Sistem engeller; sistem otomatik yapar |
| BCM-İK-79 | Tatbikat iptali en az 10 karakterlik gerekçe ister; iptal edilen tatbikat silinmez, Süreklilik Panosu'nda (bu yıl), GRC Takvimi'nde ve programda gerekçesiyle görünür (K-069). | Sistem engeller |
| BCM-İK-80 | Sonucu Başarılı olmayan tamamlanmış tatbikat plan sahibine "plan gözden geçirilmeli" bildirimi üretir; plan onayından sonra yapılmış böyle bir tatbikatı olan onaylı plan, sahibi gözden geçirene veya plan revizyona alınana kadar İşlerim'de ve plan ekranında işaretlenir (K-069). | Politika parametresi (`notify.events`: `bcm.exercise_feedback`); sistem uyarır |
| BCM-İK-81 | Katılımcı ve yanıtı tatbikat Planlandı iken kaydedilir; yanıt süresi yalnızca yanıt veren katılımcıda girilir ve negatif olamaz; yanıt oranı yanıt bekleyenler hariç hesaplanır (K-069). | Sistem engeller; sistem otomatik yapar |

### Kabuller

- `BCM-KB-11` Tatbikat bulgusu ayrı bir kayıt türü değildir; GRC bulgusudur ve DÖF akışı denetim bulgularıyla ortaktır
  (K-020; bkz. Bölüm 06).
- `BCM-KB-12` Hedef kurtarma süresi plan düzeyindedir ve kapsamdaki en kritik (en küçük RTO'lu) BİA'ya göre türetilir.
- `BCM-KB-13` Kriz kapanışında açılan "Gerçek olay (kriz)" tatbikatı tatbikat sayılır; planın tatbikat aralığını
  yeniler (K-027).
- `BCM-KB-14` Tatbikat aralığı tek bir kurum geneli parametredir; plan türüne veya kritikliğe göre farklılaşmaz.

### Varsayımlar

- `BCM-V-08` Her tatbikat planın tamamını (en kritik BİA'yı) sınar. Geçersizse: yalnızca bir bileşeni sınayan
  tatbikat (ör. çağrı ağacı) en küçük RTO'ya göre hedef alır; RTO açığı yanlış üretilir ya da gizlenir.
- `BCM-V-09` Tatbikat eksiklerini `bcm.exercise_finding_roles` rollerinden biri bulgu olarak açar; varsayılan
  politikada tatbikatı yürüten Tedarikçi Yöneticisi bulguyu kendisi açar (K-069). Geçersizse: kurum listeyi daraltır ve
  listede kimse bulguyu açmazsa eksikler yalnızca "Alınan dersler" metninde kalır, DÖF'e dönüşmez.
- `BCM-V-10` "Gerçekleşen kurtarma (dk)" aynı ölçütle (kesintiden hizmetin geri gelmesine kadar) ölçülür. Geçersizse:
  RTO açığı göstergesi tatbikatlar arasında karşılaştırılamaz.

### İstisnalar ve hata durumları

- "Tamamlanan tatbikatta gerçekleşen tarih gerekli ve gelecekte olamaz".
- "Tamamlanan tatbikatta sonuç ve alınan dersler gerekli (ISO 22301 8.5)".
- "Gerçekleşen kurtarma süresi hedefi aştı; sonuç 'başarılı' olamaz".
- "Tamamlanmış veya iptal edilmiş tatbikat değiştirilmez".
- "Tarih YYYY-AA-GG olmalı".
- Tatbikat bulgusu: listede olmayan rol için "Tatbikat bulgusunu açma yetkiniz yok; yetkili roller Politika
  Parametreleri'ndeki bcm.exercise_finding_roles kaydındadır" (arayüz "+ Bulgu" düğmesini yalnızca bu rollere
  gösterir); "İptal edilen tatbikattan bulgu açılmaz" (K-069).
- "plan_id: tatbikat yalnızca onaylı plana açılır (ISO 22301 8.5); planı önce onaylatın" (K-069).
- Program: "planned_date: planlanan tarih programın dönemi içinde olmalı (…)"; "program_id: kapanmış programa
  tatbikat eklenmez"; "Kapanmış tatbikat programı değiştirilmez (yalnızca not)"; "period_end: dönem sonu
  başlangıçtan önce olamaz"; "min_types: en az tür sayısı 1–7 arasında olmalı" (K-069).
- "cancel_reason: iptal gerekçesi yazın (en az 10 karakter)" (K-069).
- Katılımcı: "Tamamlanmış veya iptal edilmiş tatbikatın katılımcıları değiştirilmez"; "response_minutes: yanıt süresi
  yalnızca yanıt veren katılımcıda girilir ve negatif olamaz" (K-069).
- Uç durum: hedef süre boş bırakılıp kayıt doğrudan Tamamlandı olarak açılırsa, türetilen hedef aynı işlemde "Başarılı
  olamaz" kuralına girmez (bkz. BCM-AN-20).

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Tatbikat Programları (`tdr_bc_exercise_programs`) | Dönemlik tatbikat programı (ISO 22301 md. 8.5) | Başlık, Dönem başı, Dönem sonu, Sorumlu, Durum, Hedefler, En az tatbikat türü sayısı, Not | Kapandı'da yalnızca not değişir; `TAP-YYYY` (K-069) |
| Tatbikat (`tdr_bc_exercises`) | Planın sınanması | Tatbikat türü, Plan, Tatbikat programı, Senaryo, Hedefler, Planlanan tarih, Gerçekleşen tarih, Durum, Yöneten, Katılımcılar (özet), Hedef kurtarma (dk), Gerçekleşen kurtarma (dk), Sonuç, Alınan dersler, Rapor, İptal gerekçesi | Tamamlandı/İptal'de kilitli (Rapor, Alınan dersler hariç); `TAT-YYYY` |
| Tatbikat Katılımcıları (`tdr_bc_exercise_participants`) | Katılımcı ve çağrı ağacı yanıtı | Tatbikat, Katılımcı, Ekipteki rolü, İletişim, Yanıt, Yanıt süresi (dk), Not | Tatbikat Planlandı değilse kilitli; tatbikatı değişmez; kod yok (K-069) |
| Tatbikat Bulguları (`tdr_bc_exercise_findings`) | Tatbikat–bulgu bağı | Tatbikat, Bulgu | Yalnızca uç nokta yazar; tekil: tatbikat + bulgu |
| Bulgu (`tdr_findings`, bkz. Bölüm 06) | Tatbikatta görülen eksik | Başlık, Önem, Sahip, Hedef tarih, Açıklama, Kaynak = Tatbikat | `BLG-YYYY` |

### Kontroller, izlenebilirlik ve raporlama

- **Denetim izi:** program, tatbikat ve katılımcı `CREATE`/`UPDATE` (gönderilen alanlarla; iptal gerekçesiyle);
  tatbikat bulgusu `CREATE` (bulgu kaydında, tatbikat kimliğiyle).
- **Tatbikat ekranı:** tarih, program, hedef ve gerçekleşen kurtarma, aşım varsa "Hedef … dk aşıldı" işareti, iptal
  gerekçesi, Sonuç (ISO 22301 8.5) bölümü, Katılımcılar (yanıt oranı, ortalama ve en uzun yanıt), bulgular (K-069).
- **Program ekranı:** onaylı planların kapsaması (sınanan, planlanan, programda tatbikatı olmayan), tür çeşitliliği ve
  en az tür hedefi, durum sayıları, yanıt oranı, programdaki tatbikatlar (K-069).
- **Süreklilik Panosu:** "Bu yıl tatbikat" (yıl başından bu yana tamamlanan), "Yaklaşan tatbikatlar", "Tatbikatı
  yapılmamış veya geciken planlar", "RTO açıkları (tatbikat sonuçları)", "Tatbikat programları" (kapanmamış), "Bu yıl
  iptal edilen tatbikatlar" (gerekçesiyle) (K-069). Genel Bakış: "Tatbikatı geciken plan", "RTO açığı", "Yaklaşan
  tatbikat".
- **GRC Sağlık Kontrolü:** "«ay» ay içinde tatbik edilmemiş onaylı planlar" (önem yüksek).
- **İşlerim ve günlük özet:** "Yöneteceğim tatbikatlar"; plan sahibine "Tatbikat sonrası gözden geçirilecek
  planlarım" (K-069); günlük e-posta özetinde "Tatbikatlar" ve "Tatbikat sonrası gözden geçirilecek planlar".
- **Bildirim:** `bcm.exercise_feedback` (plan sahibine, tatbikat başına bir kez) (K-069).
- **GRC Takvimi:** "Tatbikat" (iptal edilen "İptal:" önekiyle; gerçekleşen tarih varsa o, yoksa planlanan tarih)
  (K-069).

### Diğer süreçlerle bağ ve entegrasyon

- **7.2:** tatbikat onaylı plana bağlıdır; plan ekranının Tatbikatlar sekmesi ve son tatbikat tarihi buradan gelir;
  başarılı olmayan tatbikat planın gözden geçirilmesini ister (K-069).
- **7.4:** kriz kapanışı "Gerçek olay (kriz)" türünde tamamlanmış tatbikat açar.
- **Bölüm 06:** tatbikat bulgusu GRC bulgusu olarak açılır; DÖF, etkinlik doğrulaması ve kapanış orada yürür. Bulgu
  listesinde kaynağı "Tatbikat" olarak süzülebilir.
- **ServiceNow:** tatbikat ve tatbikat bulgusu ServiceNow'a yazılmaz. Bulgudan açılan DÖF, `servicenow.tasks.enabled`
  açıksa ve kullanıcı açıkça isterse ServiceNow'da görev olarak açılabilir; durum gece senkronunda ve istekle okunur,
  DÖF durumunu değiştirmez (K-027; bkz. Bölüm 06).

### Açık noktalar ve öneriler

- `BCM-AN-20` **[Risk]** Hedef kurtarma süresi otomatik türetildiğinde "hedef aşıldıysa Başarılı olamaz" kuralı aynı
  kayıtta denetlenmez: kural türetmeden önce birleştirilmiş veriye bakar. Sonuç: doğrudan tamamlanmış açılan kayıtta
  ve kriz kapanışının açtığı gerçek olay tatbikatında hedefi aşmış "Başarılı" kayıt oluşabilir; aynı kayıt panoda RTO
  açığı olarak da görünür. Öneri: türetilen hedefi kural denetiminden önce birleştirin; test ekleyin. **Giderildi (2026-12-07):** Türetilen hedef kurtarma süresi kural denetiminden önce birleştirilmiş veriye yazılır; hedef aşıldıysa "Başarılı" seçilemez. Gerçek olaydan oluşan tatbikat kaydı görevler bitse de hedef aşıldıysa "Kısmen başarılı" olur (K-048).
- `BCM-AN-21` **[Eksik]** Tatbikat bulgusunu yalnızca Yönetici açabilir: tatbikatı yöneten Tedarikçi Yöneticisinin bulgu
  yazma yetkisi, Denetçinin tatbikat yazma yetkisi yoktur. Kılavuz "Bulgular DÖF'e dönüşür" der ve sürecin kendiliğinden
  işlediği izlenimini verir. Öneri: tatbikat bulgusu uç noktasında Denetçiye izin (yalnızca bulgu yazma yetkisi) veya
  Tedarikçi Yöneticisinin "bulgu önerisi" açabilmesi; kılavuzu netleştirin. **Giderildi (2026-12-09):** Tatbikattan bulgu açabilen roller `bcm.exercise_finding_roles` politikasındadır (varsayılan Yönetici, Denetçi, Tedarikçi Yöneticisi); kurum listeyi değiştirebilir. Bulgu uyum modülünde açılır ve DÖF akışına girer; kılavuz bunu ve rolleri açıkça anlatır (K-069 md. 14). Test: `tests/test_bolum07_eksik.py` (Tatbikat).
- `BCM-AN-22` **[Eksik]** Yıllık tatbikat programı kaydı yok (ISO 22301 md. 8.5): program yalnızca tek tek tatbikat
  kayıtlarından ve "son tatbikat tarihi" kuralından oluşur; tür çeşitliliği, plan/senaryo kapsaması ve katılımcı
  kapsaması izlenmez; taslak veya kalkmış plana da tatbikat açılabilir. Öneri: dönemlik tatbikat programı kaydı ve
  "yalnızca onaylı plana tatbikat" kuralı. **Giderildi (2026-12-09):** Dönemlik tatbikat programı kaydı (`tdr_bc_exercise_programs`, `TAP-YYYY`) eklendi; program ekranı onaylı planların kapsamasını, tür çeşitliliğini ve katılımcı yanıt oranını gösterir. Tatbikat yalnızca onaylı plana açılır (gerçek olay kaydı hariç); programa bağlı tatbikatın tarihi dönem içinde olmalıdır (K-069 md. 15). Test: `tests/test_bolum07_eksik.py` (Tatbikat).
- `BCM-AN-23` **[Eksik]** İptal gerekçe istemez; iptal edilen tatbikat panodan ve takvimden iz bırakmadan düşer.
  Öneri: gerekçe zorunluluğu ve iptal sayısının panoda gösterimi. **Giderildi (2026-12-09):** "İptal et" en az 10 karakterlik gerekçe ister. İptal edilen tatbikat Süreklilik Panosu'nda ("Bu yıl iptal edilen tatbikatlar"), GRC Takvimi'nde ("İptal:" önekiyle) ve programda gerekçesiyle görünür (K-069 md. 16). Test: `tests/test_bolum07_eksik.py` (Tatbikat).
- `BCM-AN-24` **[Eksik]** Değerlendirme çıktısı plana geri beslenmiyor (ISO 22301 md. 8.6): Başarısız veya Kısmen
  başarılı tatbikat ya da alınan dersler planın revizyonunu veya gözden geçirmesini tetiklemez. Tatbikat bulgusuna
  süreç, şirket ve risk bağı da otomatik verilmez. Öneri: sonuç Başarılı değilse plan sahibine İşlerim kaydı; bulguya
  planın BİA'larından süreç ve şirket önerisi. **Giderildi (2026-12-09):** Sonucu başarılı olmayan tamamlanmış tatbikat plan sahibine `bcm.exercise_feedback` bildirimi gönderir; plan, sahibinin İşlerim'inde ("Tatbikat sonrası gözden geçirilecek planlarım") ve plan ekranında "Gözden geçirildi" veya revizyona kadar işaretli kalır. Tatbikat bulgusuna süreç (planın en kısa RTO'lu BİA'sı) ve şirket (planın şirketi) önerilir; risk bağı bulguda elle kurulur (K-069 md. 17). Test: `tests/test_bolum07_eksik.py` (Tatbikat).
- `BCM-AN-25` **[Eksik]** Tatbikat kayıtlarında katılımcılar serbest metindir; çağrı ağacı yanıt oranı gibi ölçümler
  tutulmaz (yol haritasında "çağrı ağacı yanıt takibi" geçer). Öneri: katılımcı ve yanıt alt kaydı. **Giderildi (2026-12-09):** Tatbikat katılımcıları ayrı satırlarda (`tdr_bc_exercise_participants`) tutulur: ekipteki rolü, iletişim yolu, yanıt (bekleniyor, yanıt verdi, yanıt vermedi, ulaşılamadı) ve yanıt süresi. Tatbikat ve program ekranı yanıt oranını, ortalama ve en uzun yanıt süresini gösterir; tatbikat sonuçlanınca katılımcılar kilitlenir (K-069 md. 18). Test: `tests/test_bolum07_eksik.py` (Tatbikat).

## 7.4 Kriz yönetimi

**Amaç.** Gerçek bir kesinti veya kriz anında onaylı planları devreye almak; plan adımlarını sorumlulara görev olarak
yürütmek; kararları, iletişimi ve durum değişikliklerini değiştirilemez günlüğe yazmak; krizi tüm kullanıcılara
duyurmak; kapanışta olay sonrası raporu ve alınan dersleri kaydedip planın gerçek olayla sınandığını göstermek.

**Kapsam.** Dahil: kriz ilanı, devreye alınan planlar, kriz görevleri (hedef zaman, plan dışı görev, yeniden atama,
atama ve gecikme bildirimi), etkilenen BİA'lar ve RTO geri sayımı, kriz bilgisinin güncellenmesi, kriz günlüğü (hedef
kitleli iletişim kaydı), üst uyarı bandı, kriz bildirimleri, durum geçişleri, kayıp olayı ve ITSM kaydı bağı, kapanış ve
gerçek olay tatbikatı. Hariç: kayıp olayının kendisi (bkz. Bölüm 04), ITSM'de kayıt açma veya okuma, kişisel veri ihlali
(bkz. Bölüm 10), DÖF ve ServiceNow görev eşlemesi (bkz. Bölüm 06).

**Dayanak.** ISO 22301:2019 md. 8.4 İş sürekliliği planları ve prosedürleri; md. 8.4.2 Olay müdahale yapısı;
md. 8.6 Belgelerin ve yeteneklerin değerlendirilmesi. K-027 (6) kriz modu, K-027 (7) ServiceNow görev eşlemesi,
K-024 (bildirim kuyruğu), K-009.

**Tetikleyiciler.**
- Gerçek kesinti veya kriz; planın "Aktivasyon ölçütü" alanı karşılanınca devreye alma kararı (prosedürel; sistem
  ölçütü değerlendirmez).
- Kullanıcı: İş sürekliliği → Kriz Yönetimi → "Kriz ilan et".

**Girdiler / çıktılar.**
- Girdiler: başlık, durum açıklaması, önem, kriz lideri, etkilenen şirket, ITSM / olay kaydı numarası, devreye
  alınacak onaylı planlar (en çok 20, isteğe bağlı), plan dışında etkilenen BİA'lar; kriz sürerken plan dışı görevler,
  yeniden atamalar, kayıp olayı.
- Çıktılar: kriz kaydı ve hedef zamanlı görev listesi; etkilenen BİA'ların RTO geri sayımı; değiştirilemez kriz
  günlüğü; ilan, kapanış, görev atama ve gecikme bildirimleri; olay sonrası rapor; plan varsa "Gerçek olay (kriz)"
  tatbikatı.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Yönetici | Krizi ilan eder, aşamasını değiştirir, kapatır; plan dışı görev ekler, görevi yeniden atar, kriz bilgisini günceller; tüm görevleri günceller; günlüğe yazar | İlan, geçiş, güncelleme ve kapanış (yönetim seviyesi, kullanıcı oturumu); görev ekleme ve atama; her görevi güncelleme; günlük |
| Tedarikçi Yöneticisi | Yönetici ile aynı (kılavuzda "kriz ekibi") | Yönetici ile aynı |
| Birim Kullanıcısı | Sorumlusu olduğu görevi yürütür; günlüğe karar, iletişim, durum notu yazar | Kendi görevi; günlüğe yazma |
| Denetçi | İzler | Salt okur; adına atanmış görevi de güncelleyemez; günlüğe yazamaz (K-056) |
| Görüntüleyici | İzler | Denetçi ile aynı |
| MCP anahtarı | — | Hiçbir kriz ucunu kullanamaz; etkin kriz listesi de rol ister (K-056) |
| Kriz lideri (kayıt düzeyi, Kriz lideri) | Krizi yönetir | Sistem rolü değil; en az Yazma seviyesinde etkin kullanıcı olmalı; kendi krizinde kriz ekibi yetkisi: durum geçişleri, kapanış, tüm görevler (K-056), görev ekleme, yeniden atama, kriz bilgisinin güncellenmesi ve liderliği devretme (K-069); gecikme uyarısı alır |
| İlan eden (kayıt düzeyi, sistem yazar) | Krizi açan kişi | — |
| Görev sorumlusu (kayıt düzeyi, Sorumlu; plan adımından veya kriz ekibinin atamasıyla gelir) | Görevi yürütür | Kendi görevinin durumunu değiştirir; "Kriz görevlerim" listesine düşer; kullanıcıya çevrilebiliyorsa atama ve gecikme bildirimi alır (K-069) |

### Süreç akışı

```mermaid
flowchart TD
    A["Yönetim seviyesi: Kriz ilan et (başlık, durum, önem, lider, planlar)"] --> B{"Seçilen planların hepsi onaylı mı?"}
    B -->|Hayır| X["Sistem: ilanı reddeder"]
    B -->|Evet| C["Sistem: KRZ kaydı, plan adımlarından hedef zamanlı görevler, etkilenen BİA'lar, günlüğe ilan kaydı"]
    C --> D["Sistem: tüm etkin kullanıcılara e-posta ve Teams; görev sorumlularına atama bildirimi; üst bantta KRİZ MODU"]
    D --> E["Görev sorumlusu: Başladım, Tamamlandı veya gerekçeyle Atla"]
    E --> F["Sistem: görev değişikliğini günlüğe yazar, ilerlemeyi hesaplar"]
    D --> G["Kriz ekibi: günlüğe karar, iletişim (hedef kitle), durum notu yazar"]
    D --> T["Kriz ekibi veya lider: + Görev, Yeniden ata, Güncelle (lider, önem, durum, etkilenen BİA, şirket, kayıp olayı, ITSM kaydı)"]
    T --> F
    D --> W["Sistem (her bildirim iletiminde): hedef zamanı geçen açık görev için sorumluya ve lidere bir kez gecikme uyarısı"]
    W --> E
    F --> H{"Hizmetler kurtarıldı mı?"}
    G --> H
    H -->|Hayır| E
    H -->|Evet| I["Kriz ekibi veya lider: Normale dönüşe geç (kurtarma zamanı)"]
    I --> J["Kriz ekibi veya lider: Krizi kapat (olay sonrası rapor, alınan dersler)"]
    J --> K{"Rapor en az 20 karakter ve dersler dolu mu?"}
    K -->|Hayır| Y["Sistem: kapanışı reddeder"]
    K -->|Evet| L["Sistem: kriz Kapalı; devreye alınan her plan için Gerçek olay tatbikatı; kapanış bildirimi"]
    L --> M["Yönetici: gerekirse tatbikat kaydından bulgu açar (7.3)"]
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Tedarikçi Yöneticisi veya Yönetici | "Kriz ilan et": Başlık, Durum (ne oldu, neyi etkiliyor), Önem, Kriz lideri, Etkilenen şirket, ITSM / olay kaydı numarası, Devreye alınacak onaylı planlar, Plan dışında etkilenen süreçler (onaylı BİA) | Kullanıcı oturumu ve yönetim seviyesi; Başlık ve Durum zorunlu; Önem Orta/Yüksek/Kritik (gönderilmezse Yüksek); lider listeden kullanıcı adıyla seçilir, boşsa ilan eden; lider en az Yazma seviyesinde etkin kullanıcı olmalı (K-056); planlar onaylı olmalı, en çok 20; plan seçmeden de ilan edilebilir; BİA'lar en çok 100, var olmalı; şirket ve kayıp olayı var olmalı (K-069) |
| 2 | Sistem | Kriz kaydı, görevler ve etkilenen BİA'lar | Kod `KRZ-YYYY-0001`; durum Etkin; İlan eden, İlan zamanı; her planın etkin adımları aşama ve sıra düzeninde Yapılacak durumunda göreve kopyalanır (sorumlu ve hedef süre dahil); hedef zaman = ilan anı + hedef süre; planların kapsadığı geçerli onaylı BİA'lar "Plandan", seçilenler "Elle eklendi" olarak bağlanır; günlüğe "Kriz ilan edildi …" (Durum değişikliği) (K-069) |
| 3 | Sistem | Duyuru | `crisis.declared`: tüm etkin kullanıcılara e-posta (adresi olanlara) ve Teams kanalına; üst bantta "KRİZ MODU" bağlantısı (dakikada bir yenilenir); sorumlusu kullanıcıya çevrilebilen görevler için kullanıcı başına bir `crisis.task_assigned` (K-069) |
| 4 | Görev sorumlusu, kriz lideri veya yönetim seviyesi | "Başladım", "Tamamlandı", "Atla" (gerekçe) | Sorumlu alanı kullanıcının adı veya görünen adıyla eşleşmeli ve kullanıcı en az Yazma seviyesinde olmalı, ya da kullanıcı kriz lideri veya yönetim seviyesinde olmalı (K-056); Atla gerekçe ister; Tamamlandı/Atlandı'da tamamlanma zamanı ve tamamlayan yazılır; günlüğe otomatik kayıt |
| 5 | Birim Kullanıcısı ve üstü | Kriz günlüğü: tür (Karar, İletişim, Durum notu), İletişimde hedef kitle, metin, "Ekle" | Metin zorunlu, en çok 4000 karakter; İletişim kaydı hedef kitle ister (Çalışanlar, Müşteriler, Düzenleyici kurum, Basın / kamuoyu, Tedarikçiler, Diğer), diğer türlerde seçilmez (K-069); kayıt değiştirilemez; kapanmış krizde reddedilir (409, K-056) |
| 6 | Yönetim seviyesi veya kriz lideri | "Normale dönüşe geç" | Durum Normale dönüş; Kurtarma zamanı yazılır (kurtarma süresi ilandan bu ana); günlüğe kayıt |
| 7 | Yönetim seviyesi veya kriz lideri | "Krizi kapat": Olay sonrası rapor, Alınan dersler | Rapor en az 20 karakter, dersler zorunlu; durum Kapalı, Kapanış zamanı; Kurtarma zamanı yoksa kapanış anı yazılır; devreye alınan her plan için (plan kodu sırasıyla) Gerçek olay tatbikatı ve krize bağı; günlüğe kayıt; `crisis.closed` bildirimi (K-056) |
| 8 | `bcm.exercise_finding_roles` rolleri | Kriz ekranının "Olay sonrası" bölümündeki plan tatbikatı bağlantısından tatbikata geçip "+ Bulgu" | 7.3 kuralları |
| 9 | Kriz ekibi (yönetim seviyesi) veya kriz lideri | "+ Görev": Yapılacak iş, Sorumlu, Aşama, Hedef süre (dk), Not | Kapanmamış kriz; yapılacak iş ve sorumlu zorunlu; hedef süre sıfır veya pozitif tamsayı; sorumlu kullanıcıya çevrilebiliyorsa kullanıcı adı, değilse rol adı; aşamanın sonuna eklenir; hedef zaman = eklenme anı + hedef süre; günlüğe "Plan dışı görev eklendi …" (Karar); atama bildirimi (K-069) |
| 10 | Kriz ekibi veya kriz lideri | Görev satırında "Yeniden ata": Sorumlu, Not | Kapanmamış kriz; Tamamlandı veya Atlandı görev yeniden atanmaz; aynı sorumluya atanmaz; günlüğe "Görev yeniden atandı …" (Karar); denetim izine `ASSIGN` (önceki ve yeni sorumlu); yeni sorumluya atama bildirimi (K-069) |
| 11 | Kriz ekibi veya kriz lideri | "Güncelle": Kriz lideri, Önem, Durum, Etkilenen süreçler, Şirket, Kayıp olayı, ITSM / olay kaydı numarası | Lider K-056 kuralına tabi; lider devri, önem ve açıklama değişikliği günlüğe kendiliğinden yazılır (lider ve önem Karar, diğerleri Durum notu); yeni lidere `crisis.task_assigned`; elle eklenen BİA'lar değiştirilir, plan kaynaklı olanlar kalır; kapanmış krizde düğme "Kayıp olayı / ITSM kaydı" olur ve yalnızca bu iki alan değişir; denetim izine `UPDATE` (önceki ve yeni değerler) (K-069) |
| 12 | Sistem (bildirim iletiminde, yaklaşık 10 dakikada bir) | Gecikme denetimi | Hedef zamanı geçmiş Yapılacak / Yapılıyor görev için sorumluya (kullanıcıysa) ve kriz liderine görev başına bir kez `crisis.task_overdue`; kriz odasında gecikme süresi ve "Geciken görev" sayısı (K-069) |
| 13 | Yönetim seviyesi veya kriz lideri | Normale dönüş'te "Yeniden etkin" | Durum Etkin; Kurtarma zamanı silinir, önceki an günlüğe yazılır; RTO geri sayımı sürer (K-056, K-069) |

### Durumlar ve geçişler

```mermaid
stateDiagram-v2
    state "Etkin" as active
    state "Normale dönüş" as recovering
    state "Kapalı" as closed
    [*] --> active: Kriz ilan et
    active --> recovering: Normale dönüşe geç
    recovering --> active: Yeniden etkin
    active --> closed: Krizi kapat
    recovering --> closed: Krizi kapat
    closed --> [*]
```

| Durum (ekrandaki ad) | Anlamı | Kim geçirir | Koşul / kural |
|---|---|---|---|
| Etkin | Müdahale sürüyor; üst bantta görünür | İlan ile; Normale dönüş'ten "Yeniden etkin" ile (K-069) | Yönetim seviyesi veya kriz lideri, kullanıcı oturumu; geri dönüşte Kurtarma zamanı silinir, önceki değer günlüğe yazılır (K-056) |
| Normale dönüş | Hizmetler kurtarıldı; üst bantta görünür | Yönetim seviyesi veya kriz lideri | Kurtarma zamanı yazılır |
| Kapalı | Kriz bitti; görevler, günlük ve kriz kaydı değişmez | Yönetim seviyesi veya kriz lideri | Olay sonrası rapor (≥ 20 karakter) ve alınan dersler |

Kriz görevi durumları: Yapılacak → Yapılıyor ("Başladım") → Tamamlandı / Atlandı (gerekçeli). Sunucu Yapılacak'a geri
almayı ("yeniden açıldı") kabul eder; arayüzde bunun düğmesi yoktur.

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| BCM-İK-45 | Kriz ilanı, görev ve günlük güncellemesi ve geçişler kullanıcı oturumu ister; MCP ve toplayıcı anahtarı yapamaz; etkin kriz listesi okuma yetkisi ister (MCP reddedilir) (K-056). | Sistem engeller |
| BCM-İK-46 | Krizi yalnızca yönetim seviyesi (Tedarikçi Yöneticisi, Yönetici) ilan eder; aşamasını değiştirmek ve kapatmak yönetim seviyesinin veya kendi krizinde kriz liderinin işidir. Kriz lideri en az Yazma seviyesinde etkin kullanıcıdır; boşsa ilan eden (K-056). | Sistem engeller |
| BCM-İK-47 | Başlık ve durum açıklaması zorunludur; önem Orta, Yüksek veya Kritik'tir. | Sistem engeller |
| BCM-İK-48 | Yalnızca onaylı planlar devreye alınır; en çok 20 plan; plansız ilan serbesttir. | Sistem engeller |
| BCM-İK-49 | İlanda seçilen planların adımları aşama sırası (Aktivasyon, Müdahale, Kurtarma, Normale dönüş) ve sıra numarasıyla göreve kopyalanır. | Sistem otomatik yapar |
| BCM-İK-50 | Kod `KRZ-YYYY-0001` biçiminde üretilir. | Sistem otomatik yapar (K-017) |
| BCM-İK-51 | İlan ve kapanış tüm etkin kullanıcılara e-posta ve Teams ile duyurulur; kanallar olay bazında açılıp kapatılabilir. | Politika parametresi (`notify.events`; varsayılan e-posta ve Teams açık) |
| BCM-İK-52 | Kapalı olmayan her kriz tüm kullanıcılara üst bantta gösterilir (dış denetçi hariç). | Sistem otomatik yapar |
| BCM-İK-53 | Görevi sorumlusu (kullanıcı adı veya görünen ad eşleşmesi, en az Yazma seviyesi; K-046 ile tutarlı), kriz lideri veya yönetim seviyesindeki kullanıcı günceller; kapanmış krizin görevi değişmez (K-056). | Sistem engeller |
| BCM-İK-54 | Atlanan görev gerekçe ister. | Sistem engeller |
| BCM-İK-55 | Her görev durum değişikliği ve her aşama geçişi günlüğe otomatik yazılır ("Durum notu" / "Durum değişikliği"). | Sistem otomatik yapar |
| BCM-İK-56 | Günlüğe Birim Kullanıcısı ve üstü yazar; kullanıcı türleri Karar, İletişim, Durum notu'dur; "Durum değişikliği" yalnızca sistemindir; kapanmış krizin günlüğüne yazılmaz (K-056). | Sistem engeller |
| BCM-İK-57 | Kriz günlüğü değiştirilemez ve silinemez. | Sistem engeller (`immutable=True`, veritabanı tetikleyicisi) |
| BCM-İK-58 | İzinli geçişler: Etkin → Normale dönüş veya Kapalı; Normale dönüş → Etkin veya Kapalı; Kapalı son durumdur. | Sistem engeller |
| BCM-İK-59 | Kapanış için olay sonrası rapor en az 20 karakter ve alınan dersler zorunludur; açık görev kapanışı engellemez. | Sistem engeller |
| BCM-İK-60 | Kapanışta devreye alınan her plan için (plan kodu sırasıyla) Tamamlandı durumunda "Gerçek olay (kriz)" tatbikatı açılır ve `bc_incident_plans.exercise_id` ile krize bağlanır: senaryo = kriz açıklaması, planlanan tarih = ilan günü, gerçekleşen tarih = kapanış günü, yöneten = kriz lideri, hedef = planın kapsadığı BİA'ların en kısa RTO'su, gerçekleşen kurtarma = ilan ile Kurtarma zamanı arası dakika, rapor = olay sonrası rapor, alınan dersler kriz kaydından; sonuç o planın görevleri tamamlanmış/atlanmışsa ve hedef aşılmadıysa Başarılı, değilse Kısmen başarılı (K-048, K-056). | Sistem otomatik yapar |
| BCM-İK-61 | İlerleme = (tamamlanan + atlanan görev) / toplam görev; geçen süre ilan anından (kapandıysa kapanışa kadar) dakika olarak hesaplanır; kurtarma süresi ilan ile Kurtarma zamanı (yoksa kapanış) arasıdır (K-056). | Sistem otomatik yapar |
| BCM-İK-82 | Kriz ekibi (yönetim seviyesi) ve kriz lideri kapanmamış krize plan dışı görev ekler (yapılacak iş ve sorumlu zorunlu; hedef süre sıfır veya pozitif tamsayı) ve tamamlanmamış görevi yeniden atar; sorumlu kullanıcıya çevrilebiliyorsa kullanıcı adı, değilse rol adı olarak yazılır; her ikisi günlüğe "Karar" olarak kendiliğinden yazılır (K-069). | Sistem engeller; sistem otomatik yapar |
| BCM-İK-83 | Kriz ekibi ve lider kapanmamış krizde lideri devreder, önemi ve durum açıklamasını değiştirir, etkilenen BİA'ları, şirketi, kayıp olayını ve ITSM kaydını günceller; lider, önem ve açıklama değişikliği günlüğe kendiliğinden yazılır ve yeni lidere bildirim gider. Kapanmış krizde yalnızca kayıp olayı ve dış kayıt numarası bağlanır; başlık değişmez (K-069). | Sistem engeller; sistem otomatik yapar |
| BCM-İK-84 | Görevin hedef zamanı ilan (plan dışı görevde eklenme) anı + hedef süredir. Görev sorumlusu platform kullanıcısıysa ilan, plan dışı görev ve yeniden atamada atama bildirimi alır. Hedef zamanı geçmiş açık görev için sorumluya ve kriz liderine görev başına bir kez gecikme uyarısı gider; uyarı günlük özeti beklemez, her bildirim iletiminde denetlenir (K-069). | Politika parametresi (`notify.events`: `crisis.task_assigned`, `crisis.task_overdue`; e-posta açık); sistem uyarır |
| BCM-İK-85 | Etkilenen BİA'lar: devreye alınan planların kapsadığı geçerli onaylı BİA'lar ilanda kendiliğinden, diğerleri elle eklenir (en çok 100); her BİA için RTO geri sayımı ilandan başlar ve kurtarma zamanında durur (K-069). | Sistem otomatik yapar |
| BCM-İK-86 | Günlükte İletişim kaydı hedef kitle ister (Çalışanlar, Müşteriler, Düzenleyici kurum, Basın / kamuoyu, Tedarikçiler, Diğer); diğer türlerde hedef kitle seçilmez (K-069). | Sistem engeller |

### Kabuller

- `BCM-KB-15` Kriz modu ayrı bir modül değil, `continuity` modülünün parçasıdır; planlar onaylı değilse devreye
  alınamaz (K-027).
- `BCM-KB-16` Kriz günlüğü değiştirilemez kayıttır; kararlar ve iletişim bu günlükle kanıtlanır (K-027, K-009).
- `BCM-KB-17` Kriz kapanınca devreye alınan her plan için "Gerçek olay (kriz)" tatbikatı açılır; her plan gerçek olayla
  sınanmış sayılır (K-027, K-056).
- `BCM-KB-18` Aynı anda birden çok kriz etkin olabilir; Kriz Yönetimi ekranı en son ilan edilen etkin krizi açar, üst bant hepsini
  listeler.
- `BCM-KB-19` Kriz, görev ve günlük ServiceNow'a yazılmaz. Portalın ServiceNow'a tek yazma yolu, kullanıcının açık
  isteğiyle DÖF'ün görev tablosunda açılmasıdır (K-027 (7), K-019). Krizdeki ITSM / olay kaydı numarası yalnızca
  başvuru amaçlı serbest metindir; ServiceNow'dan okunmaz (K-069).
- `BCM-KB-20` Kriz kaydının başlığı ilandan sonra değiştirilemez. Açıklama, önem, lider, etkilenen BİA'lar, şirket,
  kayıp olayı ve ITSM kaydı yalnızca "Güncelle" uç noktasıyla (kriz ekibi veya lider) değişir; genel kayıt
  güncellemesi kapalıdır; değişiklik günlüğe ve denetim izine yazılır (K-069).

### Varsayımlar

- `BCM-V-11` Kriz anında platform, veritabanı ve kimlik doğrulama erişilebilir durumdadır. Geçersizse: görev listesi ve
  günlük kullanılamaz; kriz modu en çok ihtiyaç duyulduğu anda işlemez. Azaltım: onaylı planların platform dışında
  saklanan çevrimdışı kriz el kitabı ve panodaki tazelik göstergesi (K-056).
- `BCM-V-12` Kullanıcıların e-posta adresleri ve e-posta/Teams entegrasyonu tanımlıdır. Geçersizse: ilan yalnızca
  oturum açmış kullanıcılara üst bantla duyurulur; adresi olmayan kullanıcı için ileti "atlandı" olarak kaydedilir.
- `BCM-V-13` Kriz, kesinti başladıktan kısa süre sonra ilan edilir ve "Normale dönüşe geç" hizmetlerin kurtarıldığı anda
  yapılır. Geçersizse: gerçek olay tatbikatındaki gerçekleşen kurtarma süresi gerçek kesinti süresinden sapar.
- `BCM-V-14` Kriz lideri kriz süresince erişilebilir ve yetkin bir kişidir (sistem yalnızca en az Yazma seviyesinde etkin
  kullanıcı olmasını denetler, K-056). Geçersizse: durum geçişleri ve kapanış yönetim seviyesindeki kriz ekibine kalır.

### İstisnalar ve hata durumları

- "Bu işlem yalnızca kullanıcı oturumuyla yapılabilir" (MCP veya toplayıcı anahtarı).
- "plan_ids tamsayı listesi olmalı"; "Yalnızca onaylı planlar devreye alınır"; "Kriz başlığı ve durumu gerekli".
- "Kapanmış krizin görevleri değişmez"; "Görevi sorumlusu (en az Yazma seviyesi), kriz lideri veya kriz ekibi (yönetim
  seviyesi) günceller"; "Geçersiz görev durumu"; "Atlanan görev için gerekçe yazın".
- "Kriz lideri en az Yazma seviyesinde (Birim Kullanıcısı ve üstü) etkin bir kullanıcı olmalı"; "Krizi kriz lideri veya
  kriz ekibi (yönetim seviyesi) yönetir".
- "Günlüğe kriz ekibi yazar" (Denetçi, Görüntüleyici); "Günlük türü ve metni gerekli".
- "Bu geçiş yapılamaz"; "Olay sonrası rapor (özet) ve alınan dersler gerekli".
- Plan seçilmeden ilan edilen krizde plandan gelen görev yoktur; ekranda "Görev yok — Plan seçilmeden ilan edildi; "+
  Görev" ile plan dışı görev ekleyin veya günlüğü kullanın." yazar; kapanışta tatbikat açılmaz.
- Görev ekleme ve atama (K-069): "action: yapılacak iş gerekli"; "responsible: görev sorumlusu gerekli";
  "target_minutes: hedef süre sıfır veya pozitif tamsayı (dakika) olmalı"; "Tamamlanmış veya atlanmış görev yeniden
  atanmaz; önce yeniden açın"; "Görev zaten bu sorumluda"; "Kapanmış krizin görevleri değişmez".
- Güncelleme (K-069): "Kapanmış krizde yalnızca kayıp olayı ve dış kayıt numarası bağlanır"; "Güncellenecek alan yok";
  "Değişiklik yok"; "description: kriz durumu boş bırakılamaz"; "loss_event_id: Kayıp olayı bulunamadı";
  "company_id: Şirket bulunamadı"; "bia_ids tamsayı listesi olmalı"; "Bulunamayan BİA seçildi".
- Günlük (K-069): "İletişim kaydında hedef kitle seçin: …"; "Hedef kitle yalnızca iletişim kaydında seçilir".
- "Kapanmış krizin günlüğüne yazılmaz; olay sonrası değerlendirme tatbikat kaydında sürer" (K-056).

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| Kriz (`tdr_bc_incidents`) | Kriz kaydı | Başlık, Önem, Durum, Durum (ne oldu, neyi etkiliyor), Şirket, Kriz lideri, İlan eden, İlan zamanı, Kurtarma zamanı, Kapanış zamanı, Olay sonrası rapor, Alınan dersler, Tatbikat, Kayıp olayı, Dış kayıt no (ITSM büyük olay) | Yalnızca uç noktalar yazar; `KRZ-YYYY` |
| Krizden etkilenen BİA'lar (`tdr_bc_incident_bias`) | Kriz–BİA bağı ve RTO geri sayımı | Kriz, BİA, Kaynak (Plandan, Elle eklendi) | Yalnızca uç noktalar yazar; tekil: kriz + BİA (K-069) |
| Krizde devreye alınan planlar (`tdr_bc_incident_plans`) | Kriz–plan bağı ve planın gerçek olay tatbikatı | Kriz, Plan, Tatbikat | API'de açılmaz; tekil: kriz + plan; tatbikat kapanışta yazılır (K-056) |
| Kriz Görevleri (`tdr_bc_incident_tasks`) | Plan adımlarından ve plan dışı görevler | Kriz, Plan (plan dışı görevde boş), Aşama, Sıra, Yapılacak iş, Sorumlu, Hedef süre (dk), Hedef zaman, Durum, Tamamlanma, Tamamlayan, Not | Yalnızca uç noktalar yazar; kriz kapanınca değişmez |
| Kriz Günlüğü (`tdr_bc_incident_log`) | Karar, iletişim ve durum kaydı | Kriz, Tür, Metin, Yazan, Zaman, Hedef kitle | Değiştirilemez (`immutable=True`) |

### Kontroller, izlenebilirlik ve raporlama

- **Değiştirilemez kayıt:** kriz günlüğü; veritabanı tetikleyicisi güncelleme ve silmeyi reddeder.
- **Denetim izi:** `DECLARE` (planlar, görev sayısı, etkilenen BİA'lar), görev `UPDATE` (durum, not), plan dışı görev
  `CREATE`, yeniden atama `ASSIGN` (önceki ve yeni sorumlu), kriz `UPDATE` (önceki ve yeni değerler, etkilenen
  BİA'lar), `LOG` (günlük türü, hedef kitle), `TRANSITION` (hedef durum) (K-069). Kapanışta açılan tatbikat için ayrı
  bir `CREATE` kaydı yazılmaz.
- **Kriz odası ekranı:** başlıkta lider (görünen adıyla), ilan zamanı ve geçen süre, ITSM kaydı ve kayıp olayı
  işaretleri; Durum, Görev (tamamlanan/toplam), İlerleme, Geciken görev, Kurtarma (süre veya "Sürüyor"), Planlar
  şeridi; aşama bazında görevler (sorumlu, hedef süre ve hedef zaman, gecikme süresi, plan kodu veya "plan dışı",
  tamamlayan, not, "Yeniden ata"); "Etkilenen süreçler" paneli (BİA, kritiklik, RTO geri sayımı); zaman sıralı günlük
  (iletişimde hedef kitle); "+ Görev", "Güncelle", "Yeniden etkin" düğmeleri (K-069); kapalıysa olay sonrası rapor ve
  her planın tatbikat kaydı (sonuç, hedef ve gerçekleşen süre) bağlantısı; etkin kriz yokken "Geçmiş krizler" listesi
  (son 50).
- **Üst uyarı bandı:** "KRİZ MODU · kod · başlık · lider · durum"; dakikada bir yenilenir; dış denetçiye gösterilmez.
- **Bildirim:** `crisis.declared`, `crisis.closed` (e-posta ve Teams kuyruğu, tekrar önleme anahtarıyla);
  `crisis.task_assigned` (görev atama, lider devri), `crisis.task_overdue` (acil uyarı: her bildirim iletiminde
  denetlenir, görev başına bir kez) (K-069).
- **İşlerim:** "Kriz görevlerim" (en az Yazma seviyesindeki kullanıcının sorumlusu olduğu, kapalı olmayan krizde
  Yapılacak/Yapılıyor görevler, hedef zamanıyla). Günlük e-posta özetinde "Kriz görevleriniz" bölümü vardır (K-069).
- **Süreklilik Panosu ve takvim:** kriz doğrudan gösterilmez; kapanıştan doğan tatbikat "Bu yıl tatbikat", tatbikat
  aralığı ve RTO açığı göstergelerine girer.

### Diğer süreçlerle bağ ve entegrasyon

- **7.2:** onaylı planın adımları görev listesinin kaynağıdır; planın "Ekip ve roller", "İletişim" ve "Aktivasyon
  ölçütü" alanları kriz ekranında gösterilmez, plan ekranından ve çevrimdışı kriz el kitabından okunur.
- **7.1:** etkilenen BİA'lar ve RTO geri sayımı; yerini yenisine bırakmış BİA'nın yerine geçerli BİA kullanılır
  (K-069).
- **7.3:** kapanışta devreye alınan her plan için Gerçek olay (kriz) tatbikatı; bulgu tatbikat kaydı üzerinden açılır.
- **Bölüm 01:** bildirim kuyruğu (e-posta, Teams), İşlerim, üst uyarı bandı (KVKK ihlali ile ortak bant).
- **ServiceNow görevi:** kriz için ServiceNow görevi açılmaz, ServiceNow olay kaydı okunmaz. Tek dolaylı yol: kriz →
  gerçek olay tatbikatı → tatbikat bulgusu (Yönetici) → DÖF → kullanıcının isteğiyle ServiceNow görevi (K-027 (7);
  bkz. Bölüm 06).
- **Bölüm 04:** kriz kaydı kayıp olayına bağlanır (`loss_event_id`; kapanıştan sonra da bağlanabilir, çünkü kayıp
  olaydan sonra netleşir). ITSM büyük olay numarası serbest metindir (`external_ref`); ServiceNow'dan okunmaz, oraya
  yazılmaz (K-069).

### Açık noktalar ve öneriler

- `BCM-AN-26` **[Karar bekliyor]** Kriz görevleri ServiceNow'da izlenmez; ServiceNow'a yazma K-027 (7) ile yalnızca
  DÖF'e açılmıştır. BT kurtarma adımları kurumda ITSM üzerinden yürütülüyorsa kriz görevleri iki yerde elle izlenir.
  Öneri: ihtiyaç varsa kriz görevlerinin isteğe bağlı ServiceNow görevi olması için yeni karar (K-0xx) ve aynı güvence
  kuralları (yalnızca görev tablosu, açık istek, tekrar denememe). **Giderildi (2026-12-09):** Kurum kararı (K-077 md. 2): kriz görevleri şimdilik ServiceNow'a yazılmaz; ServiceNow'a yazma yalnızca DÖF için açık kalır (K-027 md. 7). Kriz görevleri platformdaki kriz kaydında izlenir. İhtiyaç doğarsa öneri satırındaki güvence kurallarıyla yeni karar yazılır; kod değişikliği yoktur.
- `BCM-AN-27` **[Risk]** Gerçek olay tatbikatı yalnızca devreye alınan ilk plan için açılır (sıralama tanımsız);
  kapanış penceresi "plan bazında" tatbikat kaydına dönüşeceğini söyler. Diğer planlar sınanmamış görünür. Öneri: her
  devreye alınan plan için ayrı kayıt; ekran metnini kodla eşitleyin. **Giderildi (2026-12-08):** Kriz kapanışında devreye alınan her plan için ayrı "gerçek olay" tatbikatı açılır (plan koduna göre sırayla) ve `bc_incident_plans.exercise_id` ile krize bağlanır; her planın sonucu kendi görevlerinden ve kendi hedefinden (planın kapsadığı BİA'ların en kısa RTO'su) türetilir. Kapanış penceresi ve kriz ekranındaki "Olay sonrası" bölümü plan bazında tatbikatları listeler. Demo verisindeki eski krizler de plan bazında tamamlandı (K-056). Test: `tests/test_bolum07_sureklilik.py` (GercekOlay).
- `BCM-AN-28` **[Risk]** Gerçekleşen kurtarma süresi ilan ile kapanış arasından ölçülür; Kurtarma zamanı (Normale
  dönüş) kullanılmaz; olay sonrası raporun yazılma süresi de RTO'ya eklenir. Sonuç yalnızca görev tamamlanma oranından
  türetilir ve hedef aşımı denetlenmez (bkz. BCM-AN-20). Öneri: gerçekleşen kurtarmayı ilan–kurtarma arası ölçün;
  hedefi aşan gerçek olayı "Başarılı" saymayın. **Giderildi (2026-12-08):** Gerçekleşen kurtarma süresi ilan ile kurtarma zamanı ("Normale dönüşe geç") arasından ölçülür; bu adım atlanırsa kapanış anı kurtarma zamanı olur, olay sonrası rapor süresi eklenmez. Krizi yeniden Etkin'e almak kurtarma zamanını temizler. Hedefi aşan gerçek olay "Başarılı" sayılmaz (K-048, K-056). Kriz ekranında "Kurtarma" süresi görünür. Test: `tests/test_bolum07_sureklilik.py` (GercekOlay).
- `BCM-AN-29` **[Eksik]** Kriz sırasında plan dışı görev eklenemez, görev yeniden atanamaz; kriz lideri, önem ve
  açıklama değiştirilemez; Normale dönüş'ten Etkin'e dönüşün arayüzde düğmesi yok. Öneri: kriz ekibine görev ekleme ve
  atama; lider devri ve önem değişikliğinin günlüğe otomatik yazılması. **Giderildi (2026-12-09):** Kriz ekibi ve lider "+ Görev" ile plan dışı görev ekler, "Yeniden ata" ile açık görevi başka sorumluya verir; "Güncelle" lideri devreder, önemi, durum açıklamasını, etkilenen BİA'ları, şirketi, kayıp olayını ve ITSM kaydını değiştirir. Bu değişiklikler günlüğe kendiliğinden yazılır; Normale dönüş'ten Etkin'e dönüş için "Yeniden etkin" düğmesi var (K-069 md. 19). Test: `tests/test_bolum07_eksik.py` (KrizGorevleri).
- `BCM-AN-30` **[Eksik]** Görev sorumlusuna atama bildirimi gitmez (yalnızca herkese ilan bildirimi); hedef süre aşımı
  izlenmez, uyarı üretmez; kriz görevleri günlük özete girmez. Öneri: `crisis.task_assigned` ve hedef süre aşımı olayı;
  kriz odasında gecikme işareti. **Giderildi (2026-12-09):** Görevin hedef zamanı ilan veya eklenme anı + hedef süredir. Sorumlu kullanıcıysa ilan, plan dışı görev ve yeniden atamada `crisis.task_assigned` alır; hedefi geçen açık görev için sorumluya ve lidere bir kez `crisis.task_overdue` gider (günlük özeti beklemeyen, her bildirim iletiminde denetlenen acil uyarı). Kriz odası gecikmeyi ve geciken görev sayısını gösterir; günlük özette "Kriz görevleriniz" bölümü var (K-069 md. 20). Test: `tests/test_bolum07_eksik.py` (KrizGorevleri).
- `BCM-AN-31` **[Risk]** Yetki tutarsızlıkları: kriz liderinin sistemde ayrıcalığı yoktur (Birim Kullanıcısı lider ise
  krizi kapatamaz); Görüntüleyici ve Denetçi sorumlusu olduğu görevi güncelleyebilir (rol tanımı "salt okunur"); kapanmış
  krizin günlüğüne sunucu yazmaya izin verir; etkin kriz listesi rol denetimi yapmadan MCP anahtarı dahil her kimliğe
  döner. Öneri: lider için açık kural veya liderin yönetim seviyesinde olma şartı; salt okunur rollerin görev
  güncellemesi için karar; kapalı krizde günlüğü kilitleyin (gerekirse yalnızca "olay sonrası not" türü). **Giderildi (2026-12-08):** Kriz lideri kişi alanıdır; en az Yazma seviyesinde etkin bir kullanıcı olmalıdır (boşsa ilan eden). Lider kendi krizinde kriz ekibi yetkisi taşır (durum geçişleri, görevler). Görev sorumlusu görevi ancak en az Yazma seviyesindeyse ilerletir; Görüntüleyici ve Denetçi ilerletemez (K-046 ile tutarlı). Kapanmış krizin günlüğü kilitlidir (409). Etkin kriz listesi okuma yetkisi ister; MCP anahtarı reddedilir (K-056). Test: `tests/test_bolum07_sureklilik.py` (KrizYetkileri).
- `BCM-AN-32` **[Eksik]** Etkilenen süreç, hizmet, şirket ve konum kriz kaydında yapılandırılmış değil (Şirket alanı
  var ama ekranda girilmiyor); kriz kayıp olayına veya ITSM büyük olayına bağlanmıyor; paydaş iletişimi ve çağrı ağacı
  yanıt takibi yok. Öneri: kriz–süreç/BİA bağı (etkilenen BİA'ların RTO'su kriz ekranında geri sayım olarak), kayıp
  olayı bağı (bkz. Bölüm 04), iletişim kaydı alt türleri. **Giderildi (2026-12-09):** İlan ve "Güncelle" formunda etkilenen şirket, ITSM / olay kaydı numarası ve plan dışında etkilenen BİA'lar girilir; planların geçerli onaylı BİA'ları kendiliğinden eklenir ve kriz odasında her biri için RTO geri sayımı görünür (`tdr_bc_incident_bias`). Kriz kayıp olayına bağlanır (kapanıştan sonra da); günlükteki iletişim kaydı hedef kitle ister. Çağrı ağacı yanıt takibi tatbikat katılımcılarındadır (BCM-AN-25) (K-069 md. 21). Test: `tests/test_bolum07_eksik.py` (KrizGorevleri).
- `BCM-AN-33` **[Risk]** Platform kesintiden etkilenirse (bkz. BCM-V-11) planlara erişim için çevrimdışı çıktı yok.
  Öneri: onaylı planların ve iletişim listesinin dönemsel çevrimdışı dışa aktarımı (ör. onayda PDF), doküman
  yönetiminde saklanması. **Giderildi (2026-12-08):** Çevrimdışı kriz el kitabı eklendi: Süreklilik Panosu'ndan (yönetim seviyesi) tüm onaylı planlar, plan ekranından tek onaylı plan, kendi içinde tam ve yazdırılabilir HTML olarak indirilir (devreye alma ölçütü, kapsam, ekip, iletişim, BİA hedefleri, kurtarma sırası, aşamalara göre adımlar). Her indirme denetim izine "dışa aktarım" olarak yazılır; panodaki "Çevrimdışı kopya" göstergesi kopya `bcm.offline_copy_days` (90) günden eskiyse veya sonrasında plan onaylandıysa "yenilenmeli" der. Kopya, platform kesintisinde de erişilebilmesi için doküman yönetiminde değil platform dışında saklanır (K-056). Test: `tests/test_bolum07_sureklilik.py` (CevrimdisiKopya).
- `BCM-AN-34` **[Çelişki]** Kılavuz ilan formunda "etkilenen süreçler" alanından söz eder; form Başlık, Durum, Önem, Kriz
  lideri ve planlardan oluşur. Kılavuz "Kapanışta dersler ve bulgular kaydedilir" der; kapanış yalnızca olay sonrası
  rapor ve alınan dersleri alır, bulgu tatbikat kaydından ayrıca ve yalnızca Yönetici tarafından açılır. Öneri: kılavuzu
  düzeltin veya ilgili alanları ekleyin. **Giderildi (2026-12-08):** Kılavuz kriz ilanı formunu ekrandaki alanlarla (başlık, durum, önem, kriz lideri, planlar) anlatır; etkilenen süreçler seçilen planların BİA'larından anlaşılır. Kapanışta yalnızca rapor ve alınan dersler girilir; bulgu oluşan tatbikat kaydından ayrıca açılır (K-061 md. 20). **Ek (2026-12-09):** İlan formuna etkilenen şirket, ITSM / olay kaydı numarası ve plan dışında etkilenen süreçler (onaylı BİA) eklendi; planların BİA'ları da kendiliğinden etkilenen süreç olur. Kılavuz buna göre güncellendi (K-069 md. 21).

## 7.5 Tedarikçi bağımlılığı ve sürekliliği

**Amaç.** Kritik süreçlerin hangi tedarikçilere ve angajmanlara dayandığını BİA içinde kaydetmek; bağımlı tedarikçinin
kritiklik seviyesini, durumunu ve açık risklerini BİA ile birlikte görmek; tedarikçi kaynaklı süreklilik açığını
görünür kılmak.

**Kapsam.** Dahil: BİA–tedarikçi bağı, isteğe bağlı angajman, tedarikçinin RTO taahhüdü ve alternatif tedarikçi
durumu, tedarikçinin açık riskleri ve BİA açığına yansıması, CI'ın destek veren tedarikçisi üzerinden dolaylı bağımlılık,
Firma 360 "Süreklilik" sekmesi.
Hariç: tedarikçi kaydı, ilişki türleri, angajman ve sözleşme yönetimi (bkz. Bölüm 02), tedarikçi performansı ve anket
sinyali (bkz. Bölüm 03), tedarikçi riskinin değerlendirilmesi (bkz. Bölüm 04).

**Dayanak.** ISO 22301:2019 md. 8.2.2 İş etki analizi (bağımlılıklar ve kaynaklar); md. 8.3 İş sürekliliği
stratejileri ve çözümleri. K-020, K-018 (tedarikçi riski kurumsal risktir), K-044 (firma modeli).

**Tetikleyiciler.**
- BİA hazırlanması veya revizyonu (7.1): Bağımlılıklar sekmesinde "+ Tedarikçi".
- Tedarikçide yeni açık risk: BİA açıkları listesine yansır (sistem kendiliğinden hesaplar).
- CI'a destek veren tedarikçi atanması (Bölüm 08): dolaylı bağımlılık kendiliğinden görünür (K-069).

**Girdiler / çıktılar.**
- Girdiler: taslak BİA, tedarikçi, isteğe bağlı angajman, tedarikçinin RTO taahhüdü, alternatif tedarikçi durumu,
  not; uygulama bağımlılıklarındaki CI'ların destek veren tedarikçisi.
- Çıktılar: BİA'da doğrudan ve dolaylı tedarikçi bağımlılığı listesi (kritiklik seviyesi, durum, açık risk sayısı,
  taahhüt, alternatif); BİA açıkları; Firma 360'ta bağımlı süreçler.

### Roller

| Rol | Bu süreçteki sorumluluğu | Sistem yetkisi |
|---|---|---|
| Birim Kullanıcısı | Kendi biriminin BİA'sına tedarikçi bağımlılığı ekler | Yalnızca BİA'nın birimi kendi birimiyse; BİA taslakta |
| Tedarikçi Yöneticisi | Tüm BİA'lara bağımlılık ekler; tedarikçi kaydını yönetir (Bölüm 02) | Yazma (tüm birimler) |
| Yönetici | Tedarikçi Yöneticisi ile aynı | Yazma (tüm birimler) |
| Denetçi, Görüntüleyici | İnceler | Salt okur |
| BİA sahibi (kayıt düzeyi) | Bağımlılığın doğruluğu | Sistem rolü değil |
| İlişki sahibi (kayıt düzeyi, tedarikçi kaydında; bkz. Bölüm 02) | Tedarikçi ilişkisinin yönetimi; Firma 360 "Süreklilik" sekmesinden bağımlı süreçleri izler | Bu süreçte sistemde görevi yok |

### Süreç akışı

```mermaid
flowchart TD
    A["Hazırlayan: taslak BİA'da + Tedarikçi"] --> B["Hazırlayan: tedarikçi, isteğe bağlı angajman, RTO taahhüdü, alternatif, not"]
    B --> C{"BİA taslak, birim kapsamı uygun, tedarikçi daha önce eklenmemiş ve angajman bu tedarikçinin mi?"}
    C -->|Hayır| D["Sistem: kaydı reddeder"]
    C -->|Evet| E["Sistem: bağımlılığı kaydeder"]
    E --> F["Sistem: kritiklik seviyesi, durum, açık risk sayısı, taahhüt ve alternatif; uygulamaların destek veren tedarikçilerini dolaylı bağımlılık olarak gösterir"]
    F --> G{"Açık risk, RTO'yu aşan taahhüt veya kritik süreçte tek kaynak var mı?"}
    G -->|Evet| H["Sistem: BİA açıklarına ekler"]
    H --> I["Hazırlayan: gerekirse riski + Risk bağla veya Risk aç ile BİA'ya bağlar; strateji seçeneği değerlendirir (7.2)"]
    G -->|Hayır| J["Hazırlayan: BİA'yı onaya gönderir (7.1)"]
    I --> J
```

| Adım | Kim | Ne yapar | Sistem ne yapar / denetler |
|---|---|---|---|
| 1 | Birim Kullanıcısı, Tedarikçi Yöneticisi veya Yönetici | BİA Bağımlılıklar sekmesinde "+ Tedarikçi": Tedarikçi, Angajman (isteğe bağlı), Tedarikçinin RTO taahhüdü (saat), Alternatif tedarikçi (Yok (tek kaynak); Var, hazırlık gerekir; Var, hazır), Not | BİA Taslak değilse reddedilir; birim kapsamı BİA'nın biriminden; aynı tedarikçi bir BİA'ya bir kez; angajman seçilen tedarikçiye ait olmalı; taahhüt sıfır veya pozitif saat (K-069) |
| 2 | Sistem | Bağımlılık listesi | Tedarikçinin kodu, adı, Kritiklik seviyesi (Kritik, Önemli, Standart), durumu, "Açık" veya "Aksiyon alınıyor" durumundaki risk sayısı, RTO taahhüdü (BİA RTO'sunu aşıyorsa "Taahhüt RTO'yu aşıyor"), alternatif ve angajman kodu (K-069) |
| 3 | Sistem | BİA açıkları | Açık riski olan her tedarikçi için "«tedarikçi»: «n» açık tedarikçi riski"; taahhüt BİA RTO'sundan uzunsa "«tedarikçi»: tedarikçinin RTO taahhüdü (…) BİA RTO'sundan (…) uzun"; kritik / yüksek BİA'da alternatif yok veya belirtilmemişse tek kaynak açığı; dolaylı tedarikçinin açık riskleri (K-069) |
| 4 | Hazırlayan | Gerekirse ilgili riski "+ Risk bağla" ile bağlar veya "Risk aç" ile açar | 7.1 kuralları |
| 5 | Onaylayan | BİA onayı | Tedarikçi bağımlılıkları BİA ile birlikte kilitlenir; etkin bağımlılıklar sürüm görüntüsüne girer (K-069) |
| 6 | Sistem | Dolaylı tedarikçi bağımlılıkları | BİA'nın etkin uygulama bağlarındaki CI'ların "Destek veren tedarikçi"si, doğrudan bağlı değilse hangi uygulama üzerinden geldiğiyle "Dolaylı tedarikçi bağımlılıkları" altında listelenir (K-069) |
| 7 | Okuma yetkisi olan kullanıcı | Firma 360 → "Süreklilik" | Tedarikçiye doğrudan veya dolaylı bağımlı, arşivlenmemiş ve yerini yenisine bırakmamış BİA'lar (süreç, kritiklik, RTO, MTPD, taahhüt, alternatif, dolaylıda uygulama), kritik / yüksek BİA sayısı, en kısa onaylı RTO, bu BİA'ları kapsayan onaylı planlar (K-069) |
| 8 | Hazırlayan | Yanlış bağda "Kaldır", "Kaldırılanlar"da "Geri al" | 7.1 adım 13 (K-069) |

### İş kuralları

| No | Kural | Uygulama |
|---|---|---|
| BCM-İK-62 | Tedarikçi bağımlılığı bir BİA'ya ve bir tedarikçiye bağlıdır; aynı tedarikçi bir BİA'ya bir kez eklenir; kaldırılmış bağ yeniden eklenmez, "Geri al" ile döner (K-069). | Sistem engeller |
| BCM-İK-63 | Angajman isteğe bağlıdır; seçilirse seçilen tedarikçiye ait olmalıdır (K-069). | Sistem engeller |
| BCM-İK-64 | Bağımlılık BİA'nın kilidine tabidir: Taslak dışındaki BİA'da eklenemez, değiştirilemez, kaldırılamaz (K-069). | Sistem engeller |
| BCM-İK-65 | Birim Kullanıcısı yalnızca kendi biriminin BİA'sına bağımlılık yazar. | Sistem engeller (`Resource.scope`) |
| BCM-İK-66 | Bağımlı tedarikçinin "Açık" veya "Aksiyon alınıyor" durumundaki riskleri BİA açığı olarak hesaplanır. | Sistem uyarır / işaretler |
| BCM-İK-67 | Tedarikçinin kritiklik seviyesi ile BİA kritikliği arasında tutarlılık aranmaz. | Prosedürel |
| BCM-İK-87 | Tedarikçinin RTO taahhüdü (saat) sıfır veya pozitiftir; BİA RTO'sundan uzunsa BİA açığı olarak işaretlenir. Taahhüt SLA tanımlarıyla (Bölüm 03) otomatik eşleşmez; sözleşmeden elle girilir (K-069). | Sistem engeller; sistem uyarır / işaretler |
| BCM-İK-88 | Kritik veya Yüksek BİA'da alternatifi "Yok (tek kaynak)" olan veya alternatifi belirtilmemiş tedarikçi bağımlılığı tek kaynak açığı olarak işaretlenir (K-069). | Sistem uyarır / işaretler |
| BCM-İK-89 | BİA'nın uygulama bağımlılığındaki CI'ın "Destek veren tedarikçi"si, doğrudan bağlı değilse dolaylı bağımlılık olarak gösterilir; açık riskleri BİA açığına yansır; Firma 360 doğrudan ve dolaylı bağımlı BİA'ları listeler. Dolaylı bağımlılık kayıt açmaz (K-069). | Sistem otomatik yapar |
| BCM-İK-68 | Onaylı Kritik veya Yüksek BİA'ya bağımlı olup etkin ya da süresi dolmak üzere olan, bitiş tarihi geçmemiş sözleşmesi bulunmayan tedarikçi sağlık kontrolünde "Kritik / yüksek BİA'ya bağımlı, etkin sözleşmesi olmayan tedarikçiler" (yüksek) olarak listelenir. Sözleşme metnindeki süreklilik ve denetim hakkı maddesi platformda tutulmaz; kontrol sözleşmenin varlığını izler, maddeyi kullanıcı sözleşmede doğrular. | Sistem uyarır (BCM-AN-36, K-061 md. 8) |

### Kabuller

- `BCM-KB-21` Tedarikçi bağımlılığı BİA'nın parçasıdır; ayrı bir süreklilik kaydı veya tedarikçi BCP değerlendirmesi
  yoktur (K-020).
- `BCM-KB-22` Tedarikçi riski, tedarikçi bağı olan kurumsal risktir; BİA açığı bu risklerden hesaplanır (K-018).
- `BCM-KB-23` Bir firma tek kez kaydedilir; bağımlılık firmanın tedarikçi kaydına kurulur (K-044; bkz. Bölüm 02).

### Varsayımlar

- `BCM-V-15` Tedarikçinin Kritiklik seviyesi tedarikçi yönetiminde güncel tutulur. Geçersizse: BİA'daki tedarikçi
  bağımlılığı yanlış önemle görünür.
- `BCM-V-16` Tedarikçiye ilişkin süreklilik riskleri risk kaydında tedarikçiye bağlanarak açılır. Geçersizse: BİA
  açıkları tedarikçi kaynaklı riski göstermez.
- `BCM-V-17` CI'ın "Destek veren tedarikçi" alanı CMDB'de güncel tutulur; dolaylı bağımlılık buradan türetilir
  (K-069). Geçersizse: dolaylı tedarikçi bağımlılığı BİA'da ve Firma 360'ta eksik görünür. Dolaylı tedarikçinin RTO
  taahhüdü veya alternatifi kaydedilecekse tedarikçi BİA'ya doğrudan da eklenir.

### İstisnalar ve hata durumları

- "Onaylı BİA'nın bağımlılıkları değiştirilmez; önce revizyona alın"; "Onaydaki BİA'nın bağımlılıkları değiştirilmez;
  değişiklik gerekiyorsa onaylayan iade eder" (K-069).
- "Yalnızca kendi biriminizin kayıtlarını değiştirebilirsiniz".
- Aynı tedarikçi ikinci kez eklenirse "supplier_id: Bu tedarikçi BİA'ya zaten bağlı" (kaldırılmış bağda "Geri al"
  önerilir) (K-069).
- "engagement_id: Seçilen angajman bu tedarikçiye ait değil"; "Tedarikçinin RTO taahhüdü sıfır veya pozitif saat
  olmalı"; "bia_id: bağın BİA'sı değiştirilmez; yanlış satırı kaldırıp doğru kayda yeniden ekleyin" (K-069).
- Yanlış eklenen tedarikçi bağı "Kaldır" ile kaldırılır (bkz. BCM-AN-07).

### Veri

| Kayıt (ekrandaki ad, `tdr_tablo`) | Amaç | Önemli alanlar | Değişmez mi / kod öneki |
|---|---|---|---|
| BİA Tedarikçi Bağımlılıkları (`tdr_bia_suppliers`) | Sürecin dayandığı tedarikçi | BİA, Tedarikçi, Angajman, Tedarikçinin RTO taahhüdü (saat), Alternatif tedarikçi, Not, Durum (Etkin, Kaldırıldı) | BİA kilidine tabi; silinmez; BİA'sı değişmez; tekil: BİA + tedarikçi; kod yok |

### Kontroller, izlenebilirlik ve raporlama

- **Denetim izi:** bağımlılık `CREATE`/`UPDATE`.
- **BİA ekranı:** "Tedarikçi bağımlılıkları" bölümünde kritiklik seviyesi, "«n» açık risk", RTO taahhüdü ("Taahhüt
  RTO'yu aşıyor") ve alternatif; "Dolaylı tedarikçi bağımlılıkları" bölümü; Özet'te "Açıklar" (K-069).
- **Firma 360 → Süreklilik:** doğrudan ve dolaylı bağımlı BİA'lar, kritik / yüksek BİA sayısı, en kısa onaylı RTO,
  kapsayan onaylı planlar (K-069).
- Sağlık kontrolü "Kritik / yüksek BİA'ya bağımlı, etkin sözleşmesi olmayan tedarikçiler" (BCM-İK-68; kaldırılmış bağ sayılmaz); kayda tıklayınca tedarikçi açılır. Süreklilik Panosu, İşlerim ve takvimde tedarikçi bağımlılığına özgü gösterge yoktur.

### Diğer süreçlerle bağ ve entegrasyon

- **Bölüm 02:** tedarikçi ve angajman kayıtları; Firma 360 ekranının "Süreklilik" sekmesi doğrudan ve dolaylı bağımlı
  BİA'ları gösterir (K-069).
- **Bölüm 04:** tedarikçinin açık riskleri BİA açığına yansır.
- **Bölüm 08:** CI'ın "Destek veren tedarikçi" alanı BİA'da dolaylı tedarikçi bağımlılığı olarak görünür; doğrudan bağ
  kaydı açmaz (K-069).

### Açık noktalar ve öneriler

- `BCM-AN-35` **[Eksik]** Tedarikçi tarafından görünürlük yok: Firma 360 ekranında tedarikçiye bağımlı süreçler ve
  BİA'lar listelenmez; "hangi kritik süreçler bu tedarikçiye bağlı" sorusu yanıtlanamaz. Öneri: Firma 360'a
  "Süreklilik" sekmesi (BİA, kritiklik, RTO). **Giderildi (2026-12-09):** Firma 360'a "Süreklilik" sekmesi eklendi: tedarikçiye doğrudan veya CI'ın destek veren tedarikçisi üzerinden dolaylı bağımlı BİA'lar (süreç, kritiklik, RTO, MTPD, taahhüt, alternatif), kritik / yüksek BİA sayısı, en kısa onaylı RTO ve bu BİA'ları kapsayan onaylı planlar (K-069 md. 22). Test: `tests/test_bolum07_eksik.py` (BiaAciklari).
- `BCM-AN-36` **[Çelişki]** Modül açıklaması performans değerlendirmesinde "kritik tedarikçi bağımlılıklarını" sayar ve
  kılavuz, sözleşmedeki süreklilik ve denetim hakkı maddesini "otomatik kontrol bunu izler" der; Süreklilik Panosu ve
  sağlık kontrolünde tedarikçi bağımlılığı göstergesi, kodda da bu maddeyi BİA bağımlılığıyla ilişkilendiren bir
  denetim yoktur. Öneri: "Kritik/Yüksek BİA'ya bağlı, sözleşmesinde süreklilik maddesi olmayan tedarikçiler" sağlık
  kuralı; kılavuz metnini kodla eşitleyin. **Giderildi (2026-12-08):** Yeni sağlık kontrolü "Kritik / yüksek BİA'ya bağımlı, etkin sözleşmesi olmayan tedarikçiler" (yüksek): onaylı kritik veya yüksek BİA'ya bağımlı olup etkin ya da süresi dolmak üzere olan, bitiş tarihi geçmemiş sözleşmesi bulunmayan tedarikçileri listeler. Modül açıklaması ve kılavuz bu kontrole dayanır; sözleşme metnindeki madde kullanıcı tarafından doğrulanır (BCM-İK-68, K-061 md. 8). Test: `tests/test_bolum06_10_celiski.py` (KritikTedarikciSozlesmesi).
- `BCM-AN-37` **[Eksik]** Angajman ile tedarikçinin tutarlılığı denetlenmez (başka tedarikçinin angajmanı seçilebilir).
  Öneri: `before_save` kancasında angajmanın tedarikçisini doğrulayın. **Giderildi (2026-12-09):** Tedarikçi bağımlılığında seçilen angajman o tedarikçiye ait olmalıdır; değilse `before_save` kancası kaydı reddeder (K-069 md. 23). Test: `tests/test_bolum07_eksik.py` (BiaAciklari).
- `BCM-AN-38` **[Eksik]** Tedarikçinin kurtarma taahhüdü (SLA, RTO) BİA RTO'su ile karşılaştırılmıyor; tek kaynak /
  yoğunlaşma ve alternatif tedarikçi bilgisi tutulmuyor (ISO 22301 md. 8.3 çözüm seçimi). Öneri: bağımlılığa
  "tedarikçi RTO taahhüdü", "alternatif var mı" alanları ve RTO uyumsuzluk uyarısı (SLA tanımları için bkz. Bölüm 03). **Giderildi (2026-12-09):** Tedarikçi bağımlılığına "Tedarikçinin RTO taahhüdü (saat)" ve "Alternatif tedarikçi" (yok / var, hazırlık gerekir / var, hazır) alanları eklendi. Taahhüt BİA RTO'sundan uzunsa veya kritik / yüksek süreçte alternatif yoksa ya da belirtilmemişse (tek kaynak) BİA açığı üretilir; taahhüt SLA tanımlarıyla otomatik eşleşmez, sözleşmeden elle girilir (K-069 md. 24). Test: `tests/test_bolum07_eksik.py` (BiaAciklari).
- `BCM-AN-39` **[Eksik]** CI'ın "Destek veren tedarikçi" alanı üzerinden doğan dolaylı tedarikçi bağımlılığı BİA'ya
  yansımaz. Öneri: BİA ekranında uygulama bağımlılıklarından türeyen tedarikçileri "dolaylı" olarak gösterin. **Giderildi (2026-12-09):** BİA'nın etkin uygulama bağlarındaki CI'ların "Destek veren tedarikçi"si, doğrudan bağlı değilse Bağımlılıklar sekmesinde "Dolaylı tedarikçi bağımlılıkları" altında hangi uygulama üzerinden geldiğiyle listelenir; açık riskleri BİA açığına girer ve Firma 360 "Süreklilik" sekmesinde görünür (K-069 md. 25). Test: `tests/test_bolum07_eksik.py` (BiaAciklari).

## 7.6 İzlenebilirlik

| Alt süreç | Kod (modül / kaynak) | Kararlar | Kılavuz |
|---|---|---|---|
| 7.1 İş etki analizi | `tedarik/modules/continuity.py`: `bias`, `bia_impacts`, `bia_applications`, `bia_risks`, `bia_resources`, `bcm_versions`; `_bia_rules`, `_bia_lock`, `_child_of_bia`, `_fixed_parent`, `_no_duplicate`, `_bia_resource_rules`, `derive`, `set_impacts`, `transition`, `snapshot_content`, `_supersede`, `current_bia`, `_approval_notice`, `bia_context_data`, `_bia_gaps`, `bia_risk`, `risk_bias`, `overview`, `DEFAULT_POLICIES`; `tedarik/modules/insights.py`: `health` (`core_process_no_bia`), `my_work` (`bias_to_approve`, `bias_to_review`), `calendar` (`bia_review`), `process_map`, `process_context`; `tedarik/modules/risks.py`: `risk_context` (`bias`); `tedarik/modules/cmdb.py`: `backup_interval_hours`, `ci_context`; `tedarik/notify.py` (`bcm.approval`); `tedarik/static/pages.js`: `PAGES.bcm`, `DETAILS.bias`, `CREATE.bias`, `linkStatus`, `removedSection`, `versionsTab` | K-020, K-017, K-009, K-019, K-035, K-069 | `tedarik/data/kilavuz/23-is-surekliligi.md` (İş etki analizi), `12-birim-kullanicisi.md`, `21-risk-yonetimi.md`, `24-dokuman-ve-cmdb.md` |
| 7.2 Süreklilik planları | `continuity.py`: `bc_plans`, `bc_plan_bias`, `bc_plan_applications`, `bc_plan_steps`, `bc_strategies`; `_plan_rules`, `_plan_child`, `_plan_lock`, `_step_rules`, `_plan_app_rules`, `renumber`, `_strategy_rules`, `plan_missing`, `transition`, `plan_links`, `plan_order`, `plan_context_data`, `_plan_warnings`; `insights.py`: `health` (`critical_bia_no_plan`), `my_work` (`plans_to_approve`, `plans_after_exercise`), `calendar` (`plan_review`); `pages.js`: `DETAILS.bc_plans` | K-020, K-017, K-009, K-069 | `23-is-surekliligi.md` (Süreklilik planları), `11-tedarikci-yoneticisi.md` |
| 7.3 Tatbikat ve bulgular | `continuity.py`: `bc_exercise_programs`, `bc_exercises`, `bc_exercise_findings`, `bc_exercise_participants`; `_program_rules`, `_exercise_rules`, `_participant_rules`, `exercise_feedback`, `feedback_due`, `exercise_context`, `response_stats`, `finding_roles`, `_finding_defaults`, `exercise_finding`, `program_context`, `overview`; `tedarik/modules/grc.py`: `findings`; `tedarik/modules/access_reviews.py`: `push_action`, `pull_status` (DÖF → ServiceNow); `insights.py`: `health` (`plans_not_exercised`), `my_work` (`exercises`, `plans_after_exercise`), `calendar` (`exercise`); `notify.py` (`bcm.exercise_feedback`); `pages.js`: `DETAILS.bc_exercises`, `DETAILS.bc_exercise_programs`, `completeExercise` | K-020, K-017, K-027, K-069 | `23-is-surekliligi.md` (Tatbikatlar), `13-denetci.md` |
| 7.4 Kriz yönetimi | `tedarik/modules/crisis.py`: `bc_incidents`, `bc_incident_plans`, `bc_incident_bias`, `bc_incident_tasks`, `bc_incident_log`; `declare`, `context_data`, `active`, `task_status`, `add_task`, `assign_task`, `update`, `add_log`, `transition`, `overdue_tasks` (`@urgent`); `tedarik/modules/__init__.py` (`URGENT`, `urgent`); `tedarik/notify.py` (`crisis.declared`, `crisis.closed`, `crisis.task_assigned`, `crisis.task_overdue`, `urgent`, `DIGEST_SECTIONS`); `insights.py`: `my_work` (`crisis_tasks`); `tedarik/static/ops.js`: `alertBand`, `PAGES.crisis`; `tedarik/servicenow.py` (`Client.create` yalnızca DÖF için) | K-027, K-024, K-009, K-019, K-069 | `23-is-surekliligi.md` (Kriz yönetimi), `12-birim-kullanicisi.md` |
| 7.5 Tedarikçi bağımlılığı | `continuity.py`: `bia_suppliers`, `_child_of_bia`, `_bia_supplier_rules`, `bia_context_data` (doğrudan ve dolaylı tedarikçi, açık risk), `_bia_gaps`, `supplier_continuity`; `pages.js`: `DETAILS.bias` (Bağımlılıklar sekmesi), `SUPPLIER_TABS` (`continuity`, Firma 360 "Süreklilik") | K-020, K-018, K-044, K-069 | `23-is-surekliligi.md` (Tedarikçi ve CMDB tarafı, İpuçları), `20-tedarikci-yonetimi.md` |
