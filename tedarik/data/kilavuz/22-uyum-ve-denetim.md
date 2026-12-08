# Uyum ve denetim

> Menü: Uyum, Denetim. Kimler için: uyum ekibi (Uyum Sorumlusu), kontrol sahipleri, denetçiler, bulgu ve faaliyet sahipleri. Denetimin adım adım yürütülmesi "Denetçi kılavuzu"ndadır.

Uyum modülü "hangi kurala uymamız gerekiyor, bunu hangi kontrolle sağlıyoruz ve kontrol gerçekten işliyor mu" sorularını yanıtlar.

## Yapı taşları

```
Standart / mevzuat  →  Madde  ⇄  Kontrol  →  Kontrol görevi (icra, 1. hat)
                                    │                 │
                                    └→  Test sonucu (denetçi, 3. hat)  →  Bulgu  →  Düzeltici faaliyet (DÖF)
                                    ↕
                   Süreç · Risk · Kontrol hedefi · Doküman · Kanıt
```

| Kavram | Açıklama |
|---|---|
| Standart | ISO/IEC 27001, NIST CSF, KVKK gibi uyulacak çerçeve. Kütüphaneden kurulur veya lisanslı kopyadan içe aktarılır. |
| Madde | Standardın gereksinimi. Kapsam dışı bırakılan madde gerekçe ister (uygulanabilirlik bildirimi). |
| Kontrol | Gereksinimi karşılayan kurum uygulaması: yöntem, sıklık, kritiklik, sahip, beklenen sonuç. Manuel veya otomatik. |
| Kontrol hedefi | Kontrolün hangi riski ele aldığını gösteren hedef. |
| Kontrol görevi (icra) | Kontrol sahibinin veya uygulayıcının kontrolü dönem dönem (ya da bir olay olduğunda) yapıp sonucunu kaydetmesi. Birinci hat işidir. |
| Test sonucu | Denetçinin kontrolün işleyip işlemediğini bağımsız olarak sınaması: başarılı, başarısız, belirsiz, uygulanamaz. Değiştirilemez. |
| Bulgu | Uyumsuzluk veya zayıflık; denetim, kontrol testi, tatbikat, öz değerlendirme, veri kalitesi gibi kaynaklardan doğar. |
| DÖF | Bulguyu gideren düzeltici/önleyici faaliyet. |

## Uyum Panosu

**[Uyum Panosu](#/compliance)** kapsamdaki her standart için şunları gösterir:

- **Madde kapsaması:** uygulanabilir maddelerin kaçı en az bir kontrole eşlenmiş.
- **Test tamamlanma:** kontrollerin kaçının test sıklığına göre vadesi geçmemiş bir test sonucu var. Vadesi geçmiş eski test tamamlanmış sayılmaz; bu kontroller **Testi geciken** sayısında da görünür. Denetim bazlı görünümde denetimin kendi testleri sayılır.
- **Başarı:** son test sonuçlarında (vadesi geçmiş olanlar dahil) başarılı oranı.

Bu bir **ön göstergedir**, sertifikasyon veya standart uygunluk kararı değildir.

## Kontrol kütüphanesi

Kontrolleri Yönetici tanımlar (Uyum → Kontroller). Kontrol ekranında **Eşlemeler** ile kontrolü standart maddelerine, süreçlere, kontrol hedeflerine, risklere ve dokümanlara bağlayın. Bir kontrol birden çok standardın maddesine eşlenebilir; böylece tek test birden çok standartta güvence sağlar.

Kontrol formunda **Uygulayıcı**, **Görev üretimi**, **Ek süre** ve **Başlatma koşulu** alanları kontrolün icra görevlerini belirler (aşağıda).

**İcra sıklığı ve test sıklığı ayrıdır.** **İcra sıklığı** kontrolün ne sıklıkta uygulandığıdır (ör. günlük yedek izleme). **Test sıklığı** denetçinin kontrolü ne sıklıkta bağımsız test edeceğidir (ör. çeyreklik, örneklemle). Test sıklığı boşsa icra sıklığı kullanılır. Kontrolün "Test durumu" (zamanında / gecikmiş) ve Uyum Panosu'ndaki "Testi geciken" sayısı test sıklığından hesaplanır. Kontrol ekranı iki sıklık farklıysa başlıkta "Test: …" etiketini gösterir.

**Otomatik kontroller** portal verisinden (ör. "aktif tedarikçilerin sahibi atanmış mı") veya MCP entegrasyonuyla dış sistemden çalışır. Sonuç "sistem" kaynaklıdır ve sorgu özetini kanıt olarak taşır. Aynı kontrolde açık otomatik bulgu varsa yenisi açılmaz, tekrar sayısı artar.

## Kontrol görevleri (icra)

Kontrolü **kontrol sahibi uygular** ve sonucunu kontrol eder; **iç denetçi** bunu dönemsel olarak bağımsız test eder. Platform bu iki işi ayırır:

| | Kontrol görevi (icra) | Test sonucu |
|---|---|---|
| Kim | Kontrol sahibi veya uygulayıcı (1. hat) | Denetçi (3. hat) |
| Ne zaman | Kontrolün **icra sıklığına** göre her dönem ya da olay olunca | Kontrolün **test sıklığına** ve denetim planına göre, örnekleyerek |
| Nerede | **[Kontrol Görevleri](#/control-tasks)** ve İşlerim | Kontrol → **Test sonuçları**, Denetim çalışma alanı |
| Sonuç | Kontrol yapıldı / istisna bulundu / yapılamadı / dönemde işlem yok | Başarılı / başarısız / belirsiz / uygulanamaz |

### Görev nasıl açılır

Kontrolün **Görev üretimi** alanı üç değer alır:

- **Görev açılmaz:** varsayılan. Kontrolün icrası platformda izlenmez.
- **Sıklığa göre dönemsel:** kontrolün sıklığına göre her takvim döneminde (gün, hafta, ay, çeyrek, yarıyıl, yıl) bir görev açılır. Son tarih dönem sonu + **Ek süre** (gün) olur; ör. aylık kontrolde ek süre 5 ise Kasım görevinin son tarihi 5 Aralık'tır. Görev, **Görevlerin başlangıç tarihi**nden önceki dönemler için açılmaz.
- **Olaya bağlı:** ihtiyaca göre yapılan kontroller içindir (ör. her yeni personel girişinde erişim onayı, her Major Incident kapanışında paydaş iletişimi). **Başlatma koşulu** olayı tarif eder. Olay olduğunda kontrol ekranındaki **İcra (görevler)** sekmesinden veya Kontrol Görevleri ekranından **Olaya bağlı görev başlat** ile görev açılır; olayı (ör. personel no, değişiklik no) yazarsınız. Son tarih varsayılan olarak 5 gün sonradır (politika `control_task.event_due_days`).

Görev **Uygulayıcı**ya, uygulayıcı yoksa **kontrol sahibi**ne açılır ve kişiye bildirim gider. Otomatik kontroller görev üretmez; sonucu sistem veya MCP kaydeder.

**Görev ne zaman açılır?**
- Kontrol kaydedildiğinde (görev üretimi, sıklık, başlangıç tarihi, ek süre, sahip veya uygulayıcı değiştiğinde) içinde bulunulan dönemin görevi hemen açılır.
- Yeni dönemin görevleri her sabah çalışan zamanlanmış işle açılır. Yönetici, Kontrol Görevleri ekranındaki **Görevleri şimdi üret** düğmesiyle beklemeden de açabilir.
- İşlerim, Kontrol Görevleri ve kontrol ekranını açmak görev açmaz; ekranlar yalnızca okur.

Dönem görevleri ekran açıldığında ve her gün çalışan hatırlatma işinde kendiliğinden açılır; Yönetici **Görevleri şimdi üret** ile de açabilir.

### İcra etmek

1. [Kontrol Görevleri](#/control-tasks) → **Bana atanan** sekmesinde görevi açın (İşlerim'deki **Kontrol görevlerim (icra)** satırı da aynı görevi açar). Çekmecede yapılacak adımlar, beklenen sonuç ve aynı kontrolün önceki icraları görünür.
2. **İcra et ve sonucu kaydet**: sonucu seçin, icra tarihini, incelenen kayıt sayısını ve istisna sayısını, ne yaptığınızı yazın.
   - **Kontrol yapıldı, istisna yok:** beklenen sonuç sağlandı.
   - **İstisna bulundu:** bazı kayıtlar beklenen sonucu karşılamadı; ne bulunduğunu ve nasıl giderildiğini yazın. Düzeltici faaliyet gerekiyorsa **Bulgu açılsın** seçin.
   - **Kontrol yapılamadı:** nedeni yazılır; görev tamamlanınca **bulgu kendiliğinden açılır**.
   - **Dönemde işlem yok:** kontrol edilecek işlem oluşmadı (ör. bu ay ayrılan personel yok).
3. Kanıt: kontrolün güncel kanıtlarından seçin veya yeni dosya yükleyin. Yüklenen dosya kontrolün kanıtı olur ve denetçi de görür.
4. Kontrol sahibiyseniz **Kaydet ve tamamla**; uygulayıcıysanız **Kaydet ve onaya gönder**. Kontrolün kritikliği **Kritik** veya **Yüksek** ise (politika `control_task.four_eyes_criticality`) sahip de **Kaydet ve onaya gönder** görür: icra her zaman ikinci bir kişinin onayına gider (dört göz).

### Kontrol sahibinin onayı

Uygulayıcının kaydettiği icra **Onayımı bekleyen** sekmesine ve sahibin İşlerim'ine (**Onayımı bekleyen kontrol icraları**) düşer. Sahip sonucu kontrol eder:

- **Onayla:** görev tamamlanır; bulgu istenmişse bu anda açılır.
- **İade et:** gerekçe zorunludur; görev "İade edildi" olarak uygulayıcıya döner, uygulayıcı **Yeniden icra et** ile düzeltir.

Zamanında gönderilen icra onay beklerken **gecikmiş sayılmaz**. Zamanında icra oranı, icranın **sisteme kaydedildiği zamana** göre hesaplanır; formda yazdığınız icra tarihi beyandır ve görev kartında ayrıca **İcra tarihi (beyan)** olarak görünür. Son tarihten sonra sisteme kaydedilen icra "geç icra" sayılır. Onay 5 gün içinde verilmezse (politika `control_task.review_days`) sahibe her gün hatırlatma gider ve GRC Sağlık Kontrolü'nde "onayı uzun süredir bekleyen icralar" olarak görünür. Kişi kendi icrasını onaylayamaz. Sahip izindeyse görevi **Devret** ile başka birine aktarır; görev gerekmiyorsa (ör. kontrol bu dönem kapsam dışı) **İptal et** gerekçeyle kapatır. Devret ve İptal kontrol sahibi ile Yöneticiye açıktır. Son tarihi geçtikten sonra iptal edilen görev zamanında icra oranında "yapılmadı" sayılır; iptal oranı iyileştirmez. Son tarihten önce iptal edilen görev orana girmez.

**Kim onaylar (dört göz).** Onaylayıcı, görevin onaylayıcısı, yoksa kontrol sahibidir; icrayı yapan kişi olamaz. Kritik veya yüksek kontrolde ikinci kişi tanımlı değilse (uygulayıcı yok ya da sahiple aynı kişi) icra **Yöneticinin** onayına düşer ve Yöneticilerin İşlerim'ine gelir. Görev ekranındaki **Onaylayacak** satırı kimin onaylayacağını gösterir.

**Vekâleten onay.** Atanmış onaylayıcı yerinde değilse Yönetici **Vekâleten onayla** ile karar verebilir. Gerekçe zorunludur, kayıt "vekâleten" işaretlenir ve denetim izine kimin yerine onaylandığı yazılır.

**İkinci gözü olmayan kontroller.** GRC Sağlık Kontrolü, görev üreten ama icrasını onaylayacak ikinci kişisi tanımlı olmayan kontrolleri listeler. Kritik/yüksek olanlarda onay Yöneticiye düşer; diğerlerinde sahip icrayı tek başına tamamlar. Bu kontrollere uygulayıcı atayın.

### Ekran ve göstergeler

Sekmeler: **Bana atanan**, **Onayımı bekleyen**, **Açık**, **Geciken**, **Sonuçlanan**, **Tümü**. Üst şerit açık, geciken ve onay bekleyen görevleri, son 12 ayın **zamanında icra** oranını, **istisnalı / yapılamayan** icraları ve **İptal edilen (12 ay)** görevleri gösterir. Aynı oran Uyum Panosu'nda **Zamanında kontrol icrası (12 ay)** kartında, gecikenler GRC Sağlık Kontrolü'nde ve son tarihler GRC Takvimi'nde görünür. Geciken görevler için sorumluya günlük hatırlatma gider.

Herkes yalnızca kendisine atanan veya sahibi olduğu kontrollerin görevlerini icra eder; diğer kullanıcılar görevleri okur. Görevi ve kontrolü görebilen Denetçi tüm icra geçmişini izler.

### Yönetici: görev üretimini açmak

Kontrol Görevleri ekranındaki **Görev ayarları** kutusu görev üretimi kapalı manuel kontrolleri listeler. Kontrolleri seçin, başlangıç tarihi ve ek süreyi girip **Seçilenler için görev üretimini aç**. Pasif, otomatik, sıklığı dönemsel olmayan ve sahibi olmayan kontroller atlanır ve nedeni gösterilir. Tek bir kontrol için aynı ayarlar kontrol formunda (**Düzenle**) da yapılır.

### Denetçi: icra kayıtlarını test etmek

Kontrol ekranında **Test sonucu kaydet** formunda **Örnekleme alınan icra kayıtları** listesinden test ettiğiniz dönemleri işaretleyin. Seçilen icralar (kod, dönem, sonuç, icra eden, onaylayan) değiştirilemez test sonucunun kaynağına yazılır; böylece hangi icranın test edildiği kalıcı olarak görünür.

**Test bağımsızlığı.** Kontrolün sahibi, uygulayıcısı veya örnekleme alınan icrayı yapan ya da onaylayan kişi o kontrolün test sonucunu kaydedemez (üçüncü hat bağımsızlığı). Kural `control_test.independence` politikasıyla yönetilir; yalnızca küçük ekiplerde bilinçli bir kararla kapatılmalıdır.

## Standart kütüphanesi ve çapraz eşleme

**[Standart Kütüphanesi](#/library)** kurulu standartları ve kurulabilir paketleri gösterir. Standart ekranında madde ağacı, uygulanabilirlik ve **Uygulanabilirlik bildirimi (SoA)** (CSV ve yazdırma) bulunur.

Standartlar arası madde ilişkileri (eşdeğer, alt küme, üst küme, kesişir, ilgili) bir maddedeki bulgunun başka hangi standartları etkilediğini gösterir. **Eşleme çalışma alanı** iki standardı yan yana açar; öneriler metin benzerliğine dayanır ve yalnızca siz onaylayınca kaydedilir.

### İlişki ne işe yarar

Madde ilişkisi üç yerde sonuç doğurur:

1. **Bulgu etkisi.** Bir maddede veya kontrolde bulgu açıldığında ilişkili maddeler bulgu ekranında ve madde ekranında "kesin etkilenir" ya da "olası etki" olarak görünür.
2. **Entegre denetim.** İlişkili maddeler aynı soru grubunda toplanır. Kontrol bir kez test edilir, kanıt bir kez istenir ve sonuç gruptaki bütün maddelere sayılır.
3. **Ortak kontrol.** İlişkili maddelerden birine eşlenen kontrol, gruptaki diğer maddeler için de önerilir.

Madde ekranındaki her ilişkinin altında bu etkiler yazar:

- iki yönde bulgu etkisi (bu → karşı, karşı → bu),
- entegre denetimde aynı gruba girip girmediği,
- kaç denetimde birlikte test edildiği,
- karşı maddede kaç açık bulgu olduğu.

### İlişki türleri: hangisi ne zaman?

Madde ekranındaki **Türler rehberi** düğmesi aynı tabloyu örnekleriyle açar. İlişki ekleme penceresinde **Hangi türü seçmeliyim?** bölümü seçtiğiniz türü tabloda vurgular.

| Tür | Ne zaman seçilir | Bu maddede bulgu → karşı madde | Entegre denetim |
|---|---|---|---|
| Eşdeğer | Biri eksiksiz karşılanınca diğeri de karşılanıyorsa | Kesin etkilenir | Aynı soru grubu |
| Alt küme | Bu madde karşıdakinin bir parçasıysa; buradaki eksik orada da eksikse | Kesin etkilenir | Aynı soru grubu |
| Üst küme | Bu madde karşıdakini kapsıyor ve fazlasını istiyorsa | Olası etki | Aynı soru grubu |
| Kesişir | Kısmen örtüşüyorsa; emin olmadığınızda da bunu seçin | Olası etki | Aynı soru grubu |
| İlgili | Konu yakın ama gereksinim farklıysa; yalnızca yönlendirme için | Etkilenmez | Gruplanmaz |

İlişki yönsüzdür ve tek kayıt tutulur: karşı maddeden bakınca alt küme ile üst küme yer değiştirir. Yanlış ilişki silinmez, **Pasifleştir** ile etki hesabından çıkarılır. Standardın yayımcısından gelen **resmî** ilişkinin türü değiştirilemez; kurumunuz için geçersizse pasifleştirilebilir, ama gerekçe (en az 10 karakter) zorunludur. Gerekçe ilişkinin açıklamasına tarih ve adınızla eklenir ve denetim izine yazılır.

**İlişkinin kaynağı** sunucuda belirlenir ve sonradan değişmez:

| Kaynak | Nereden gelir |
|---|---|
| Resmî kaynak | Standart kütüphanesi kurulumu (yayımlayıcının eşleme tablosu); türü değiştirilemez, yalnızca pasifleştirilir |
| Çapraz eşleme tablosu | Eşleme dosyasının içe aktarımı |
| Elle | İlişki ekleme penceresi veya API |
| Onaylanmış öneri | Eşleme çalışma alanında onayladığınız benzerlik önerisi |

Formdan veya API'den "Resmî kaynak" ya da "Çapraz eşleme tablosu" gönderilemez; elle eklenen bir ilişki sonradan resmî görünemez.

## İzlenebilirlik

**[İzlenebilirlik](#/trace)** ekranı (Uyum menüsü; standart ekranındaki **İzlenebilirlik** düğmesi) bir standardın her maddesi için zinciri tek satırda gösterir:

**madde → karşılayan kontroller (son sonuçlarıyla) → kontrol hedefleri → ele alınan riskler → doküman ve açık bulgu.**

Risk, kontrole doğrudan veya kontrolün bağlı olduğu kontrol hedefi üzerinden bağlanır; satırda hangi bağdan geldiği yazar. Bölüm başlıkları satır değildir; yalnızca son düzey maddeler listelenir.

Durum sütunu boşlukları işaretler: **Kontrol yok**, **Kontrol hedefi yok**, **Risk bağı yok**, **Test edilmemiş**, **Son sonuç başarısız**. Kapsam dışı madde boşluk sayılmaz. Üstteki kartlara tıklayınca liste o boşluğa süzülür.

**CSV indir** ve **Excel indir** her madde × kontrol çifti için bir satır verir. Bu biçim Excel'de pivot ve süzme için uygundur; kontrolü olmayan madde tek satırdır.

## Yükümlülükler

**[Yükümlülükler](#/obligations)**: mevzuat ve sözleşme yükümlülükleri madde bazında. Uyum durumu eşlenen kontrollerin son sonucundan ve açık bulgulardan türetilir. Mevzuat değişince yükümlülük "inceleniyor" durumuna alınır.

Yükümlülük envanteri **ikinci hat** (uyum fonksiyonu) işidir: kaydı ve kontrol eşlemesini **Uyum Sorumlusu** veya Yönetici yazar. Denetçi (üçüncü hat) okur ve test eder; bağımsızlığı korumak için yazamaz. Kurum Denetçinin de yazmasını isterse Yönetici **Politika Parametreleri**'nde `roles.auditor_second_line` değerini açar (bkz. Uyum Sorumlusu kılavuzu).

## Politika istisnaları

**Amaç.** İstisna, **tek bir gereksinime** (bir kontrol, bir yükümlülük veya bir politika/prosedür) belirli bir kapsamda ve belirli bir süre uyulamayacağının **bilinçli ve onaylı kabulüdür**. Sapma kayda geçer, telafi edici önlem tanımlanır, risk sahibi bilgilendirilir ve süre sonunda ya uyum sağlanır ya da istisna yeniden onaylanır. Kalıcı ihtiyaç istisnayla değil, politikanın veya kontrolün değiştirilmesiyle karşılanır.

**Talep açmak:** [Politika İstisnaları](#/r/policy_exceptions) → **+ Yeni**. Form dört adımdır:

1. **Neden sapılıyor?** Sapılan gereksinimin türünü seçin (**Kontrol**, **Yükümlülük**, **Politika / prosedür**) ve tek kaydı seçin. İstisna yalnızca bir gereksinim için açılır; birden çok gereksinimden sapılıyorsa her biri için ayrı istisna açın.
2. **Kapsam ve gerekçe:** hangi sistem, birim veya süreçte sapıldığı ve nedeni; istisnanın sahibi ve birimi.
3. **Risk ve telafi:** risk düzeyi ve telafi edici önlemler. Önlemi bir kontrol karşılıyorsa **telafi edici kontrol** olarak seçin; son sonucu başarısız olursa istisna izleme listesinde uyarı verir. Risk bağı üç seçenektir:
   - **Mevcut riske bağla:** sapmanın etkilediği risk zaten kayıtlıysa onu seçin; onayda risk sahibine bildirim gider.
   - **Onayda risk kaydı açılsın:** onay anında "İstisna: …" başlıklı, kabul (accept) yanıtlı, gözden geçirme tarihi istisnanın bitişi olan bir risk açılır. Olasılık ve etki risk düzeyinden gelir; risk sahibi değerlendirir.
   - **Risk kaydı gerekmez:** yalnızca düşük ve orta istisnada seçilebilir. **Yüksek ve kritik istisna her zaman risk kaydıyla izlenir** ve telafi edici önlem zorunludur.
4. **Süre:** başlangıç ve bitiş (en çok `exceptions.max_days`, varsayılan 365 gün). Form gün sayısını gösterir.

**Onaya gönder** ile talep Yöneticiye düşer (bildirim gider).

**Düzey farkı.** Risk düzeyi talep edenin beyanıdır. Bağlı riskin değerlendirilmiş düzeyi beyan edilenden yüksekse (ör. beyan Orta, bağlı risk Kritik) istisna ekranı bunu uyarıyla gösterir ve **Onayla** penceresi farkı kabul etmenizi ister ("Farkı biliyorum ve kabul ediyorum"). Kabul etmeden onaylanmaz; kabul denetim izine yazılır. Düzey yanlış beyan edildiyse talebi gerekçeyle reddedin; talep eden düzeyi düzeltip yeniden gönderir.

| Durum | Kim | Ne yapar |
|---|---|---|
| Talep edildi | Talep eden / sahip / Yönetici | Karar verilene kadar **Düzenle** (yazma yetkiniz olsa da başkasının talebini düzenleyemezsiniz) |
| Talep edildi | Yönetici (talep eden ve sahip dışında) | **Onayla** veya **Reddet** (gerekçeyle). Bitişi geçmiş istisna onaylanmaz |
| Geçerli | Sahip veya Yönetici | Gereksinim karşılanınca **Uyum sağlandı, kapat** |
| Geçerli | Yönetici | Gerekirse **Geri al** (gerekçeyle) |
| Süresi doldu | Sistem | Bitiş tarihi geçince kendiliğinden; sahip ve risk sahibi bilgilendirilir |

**Yenileme.** Süre yetmiyorsa geçerli veya süresi dolmuş istisnada **Yenileme talebi**: aynı gereksinim için yeni bir talep açılır, öncekiyle zincirlenir ve yeniden onaylanır. Bir istisna en çok `exceptions.max_renewals` (varsayılan 2) kez yenilenir; daha uzun ihtiyaç gereksinimin değiştirilmesini gerektirir.

**İzleme.** Liste ekranının üstündeki şerit onay bekleyen, geçerli, yakında biten (`exceptions.warning_days`, varsayılan 14 gün), yüksek/kritik, risk kaydı olmayan, telafi edici kontrolü başarısız ve yenilenmiş istisnaları sayar; **İzlenecek istisnalar** paneli dikkat isteyenleri (bağlı riski beyandan yüksek düzeyde olanlar dahil) listeler. İstisna kaydı sapılan gereksinimi ve ona bağlı kayıtları (kontrolün dokümanları ve yükümlülükleri ya da yükümlülüğün/dokümanın kontrolleri), riski, telafi edici kontrolün son sonucunu ve yenileme zincirini gösterir. Risk kaydında da **İstisnalar** sekmesi bulunur.

## Okundu beyanı

Yönetici bir doküman için **Okundu Beyanı Kampanyası** açar ve **Hedef kitle**yi seçer: **Tüm kullanıcılar** (platformdaki tüm etkin hesaplar) veya **Seçilen birimler** (seçtiğiniz birimlere atanmış etkin kullanıcılar; birimler kampanya başlamadan seçilir). Kişiler İşlerim'den dokümanı okuyup **Beyan ver** der; beyan değiştirilemez. Kampanya kapanınca sonuç dosyası kanıt olarak kaydedilir.

## Sertifikalar

**Sertifikalar**: belgelendirme kuruluşu, kapsam, geçerlilik ve gözetim denetimi tarihleri. Yaklaşan tarihler GRC Takvimi'nde görünür.

## Bulgular ve düzeltici faaliyetler

| Durum | Kim | Ne yapar |
|---|---|---|
| Bulgu açık | Denetçi / Yönetici | Bulguyu açar, önem ve hedef tarih verir; **Yanıt iste** |
| Yönetim yanıtı | Bulgu sahibi | **Yanıt ver** / **Yanıtı güncelle**: katılıyorum / kısmen / katılmıyorum ve gerekçe |
| DÖF açık | Faaliyet sahibi (veya Yönetici / Denetçi) | **Başla**, çözümü yazar, **Doğrulamaya gönder**; sahip rolü ve biriminden bağımsız yürütür, başkası yürütemez |
| Doğrulama | Denetçi / Yönetici (sahipten farklı) | **Etkinliği doğrula** veya geri gönder |
| Bulgu kapanışı | Denetçi / Yönetici | Açık DÖF kalmayınca kapanış notuyla kapatır; yüksek ve kritik bulgu tamamlanmış DÖF yoksa DÖF'süz kapanış gerekçesi ister |
| Risk kabulü | Yalnızca Yönetici | Bulgu "kabul edildi" |

**Bildirimler (K-062).** Bulgu veya düzeltici faaliyet açılırken sahip yazıldığında ya da sahip değiştirildiğinde yeni sahibe "size atandı" bildirimi gider (olaylar: *Bulgu sahibi atandı / değişti*, *Düzeltici faaliyet sahibi atandı / değişti*). Kendinizi sahip yaptığınızda veya kaydı sistem (otomatik kontrol, aktarım işi) açtığında bildirim gitmez. Bulgu sahibi yönetim yanıtını verdiğinde bulguyu açan denetçiye *Bulguya yönetim yanıtı verildi* bildirimi gider.

Yüksek ve kritik bulguda hedef tarih boş bırakılamaz. Kapalı bulgu **Yeniden aç** ile açılırken ayrı bir **yeniden açma gerekçesi** (en az 10 karakter) yazılır; önceki kapanış notu silinmez, bulgunun **Kapanış geçmişi** bölümünde değiştirilemez kayıt olarak kalır.

Denetim tamamlanırken planda olup test edilmemiş kontrol varsa **test edilmeme gerekçesi** istenir (politika `audit.untested_requires_reason`); rapor bunu **Kapsam sınırlaması** olarak gösterir. Sonuçlanan denetimde yanıt bekleyen kanıt talepleri kendiliğinden iptal olur ve denetime kanıt bağı eklenip kaldırılamaz. Kabul edilen kanıtın sürümü ve SHA-256 özeti talepte dondurulur.

## Kanıtlar

**Kanıtlar** kontrolün işlediğini gösteren belgelerdir: başlık, gizlilik (iç, gizli, kısıtlı), geçerlilik dönemi ve dosya. Her dosya yüklemesi değiştirilemez bir sürümdür; SHA-256 özeti saklanır ve her indirmede yeniden doğrulanır. **Kısıtlı** kanıtı yalnızca yükleyen, Denetçi ve Yönetici görür; diğerleri listede görmez.

## Erişim gözden geçirmeleri

Bu ekran **kurumun diğer sistemlerindeki** (ERP, CRM, ağ ekipmanı, tedarikçi portalları vb.) kullanıcı erişimlerinin dönemsel gözden geçirilmesi içindir. **Bu platformun kendi kullanıcıları** burada değil, Yönetim → [Platform Erişim Gözden Geçirmesi](#/platform-access) ekranında gözden geçirilir (Yönetici kılavuzu).

1. Uyum Sorumlusu veya Yönetici kampanya açar: sistem, kontrol, gözden geçiren. (Erişim gözden geçirmesi ikinci hat faaliyetidir; Denetçi kampanya açmaz, yalnızca gözden geçiren olarak atanırsa karar verir. Politika: `roles.auditor_second_line`.)
2. Erişim listesi kaynak sistemden alınan dosyayla yüklenir.
3. Kampanyanın **tek gözden geçireni** (veya Yönetici) her satır için karar verir: **Kalsın**, **Kaldırılsın** veya **Değiştirilsin**. Kişi kendi erişimine karar veremez; kaldırma ve değişiklik kararı açıklama ister. Satır bazında farklı gözden geçiren (ör. kişinin yöneticisi) atanmaz; büyük listeleri birden çok kampanyaya bölün.
4. Tüm kararlar verilince **Tamamla ve kanıt üret**: sonuç dosyası kontrole kanıt olarak bağlanır. Kaldırma kararlarının kaynak sistemde uygulanması ayrı işaretlenir (**Uygulandı**).

## Denetim

Denetim yıllık plandan veya doğrudan açılır, kapsamı kontrol başına gruplanır, kanıt talepleri ve test sonuçlarıyla yürür, raporla kapanır. Adımlar "Denetçi kılavuzu"nda. **[Denetim Arşivi](#/archive)** geçmiş denetimleri madde veya konuyla arar.
