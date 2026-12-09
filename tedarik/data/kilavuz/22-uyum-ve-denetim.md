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

Kontrol tablosunda her kontrol için ayrıca:

- **Son test sonucu**; kontrolün geçerli (onaylı, süresi dolmamış) politika istisnası varsa yanında mor **İstisnalı** etiketi. Panonun üstündeki uyarı istisnalı kontrol sayısını verir.
- **Son dönem icrası:** kontrol görevinin (birinci hat) son sonucu: kontrol yapıldı, istisna bulundu, yapılamadı veya dönemde işlem yok.
- Testi gecikmiş veya hiç test edilmemiş kontrolde, son testten bu yana **istisnalı veya yapılamayan icralar** test durumunun altında listelenir. Bunlar denetçi için uyarıdır; örneklemde öncelik verin.

**Aylık eğilim.** Günlük iç kontroller işi her ayın ilk çalışmasında göstergelerin değiştirilemez bir görüntüsünü alır: kurum geneli (kontrol sayısı, test tamamlanma, başarı, testi geciken, açık ve geciken bulgu, geciken DÖF, zamanında kontrol icrası, yükümlülük durumları, geçerli istisna) ve uyum kapsamındaki her standart. Panodaki **Aylık eğilim (gösterge görüntüleri)** paneli son 13 ayı gösterir; yönetim gözden geçirmesinde dönemleri buradan karşılaştırın. Geçmiş görüntü değiştirilemez.

Bu bir **ön göstergedir**, sertifikasyon veya standart uygunluk kararı değildir.

## Kontrol kütüphanesi

Kontrolleri Yönetici tanımlar (Uyum → Kontroller). Kontrol ekranında **Eşlemeler** ile kontrolü standart maddelerine, süreçlere, kontrol hedeflerine, risklere ve dokümanlara bağlayın. Bir kontrol birden çok standardın maddesine eşlenebilir; böylece tek test birden çok standartta güvence sağlar.

Kontrol formunda **Uygulayıcı**, **Görev üretimi**, **Ek süre** ve **Başlatma koşulu** alanları kontrolün icra görevlerini belirler (aşağıda).

**Kontrol sahibi** ve **Uygulayıcı** listeden seçilir. Seçilen kişi kontrol görevi yazabilen rollerden birinde (varsayılan Yönetici, Denetçi, Tedarikçi Yöneticisi, Birim Kullanıcısı; politika `control_task.person_roles`) etkin bir iç kullanıcı olmalıdır. Görüntüleyici, dış denetçi ve devre dışı ya da erişim süresi bitmiş hesap seçilemez. Kayıtlı kişi sonradan rol değiştirirse kontrolün diğer alanları yine düzenlenebilir; kişi alanını değiştirdiğinizde kural yeniden uygulanır.

**İcra sıklığı ve test sıklığı ayrıdır.** **İcra sıklığı** kontrolün ne sıklıkta uygulandığıdır (ör. günlük yedek izleme). **Test sıklığı** denetçinin kontrolü ne sıklıkta bağımsız test edeceğidir (ör. çeyreklik, örneklemle). Test sıklığı boşsa icra sıklığı kullanılır. Kontrolün "Test durumu" (zamanında / gecikmiş) ve Uyum Panosu'ndaki "Testi geciken" sayısı test sıklığından hesaplanır. Kontrol ekranı iki sıklık farklıysa başlıkta "Test: …" etiketini gösterir.

**Otomatik kontroller** portal verisinden (ör. "aktif tedarikçilerin sahibi atanmış mı") veya MCP entegrasyonuyla dış sistemden çalışır. Sonuç "sistem" kaynaklıdır ve sorgu özetini kanıt olarak taşır. Aynı kontrolde açık otomatik bulgu varsa yenisi açılmaz, tekrar sayısı artar.

Bir **veri kalitesi kuralı** kontrole bağlıysa kuralın sonucu kontrolün test sonuçlarına **Veri kalitesi (birinci hat ölçümü)** kaynağıyla yazılır. Bu bir ölçümdür, denetçinin bağımsız testi değildir; test sonuçları listesinde ve sonuç ekranında ayrı kaynakla görünür.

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
- **Olaya bağlı:** ihtiyaca göre yapılan kontroller içindir (ör. her yeni personel girişinde erişim onayı, her Major Incident kapanışında paydaş iletişimi). **Başlatma koşulu** olayı tarif eder. Olay olduğunda kontrol ekranındaki **İcra (görevler)** sekmesinden veya Kontrol Görevleri ekranından **Olaya bağlı görev başlat** ile görev açılır; olayı (ör. personel no, değişiklik no) yazarsınız. Son tarih varsayılan olarak 5 gün sonradır (politika `control_task.event_due_days`). Olaya bağlı görev yalnızca görev üretimi **Olaya bağlı** veya **Sıklığa göre dönemsel** olan kontrolde başlatılır; görev üretimi kapalı kontrolde düğme görünmez, Yönetici önce kontrolü düzenler (politika `control_task.event_requires_trigger`; `false` yapılırsa görev üretimi kapalı manuel kontrolde de başlatılabilir).

Görev **Uygulayıcı**ya, uygulayıcı yoksa **kontrol sahibi**ne açılır ve kişiye bildirim gider. Otomatik kontroller görev üretmez; sonucu sistem veya MCP kaydeder.

**Sahip veya uygulayıcı değişince.** Kontrolün sahibi veya uygulayıcısı değiştirildiğinde önceki kişiye açık olan görevler yeni uygulayıcıya (yoksa yeni sahibe) geçer; açık ve onay bekleyen görevlerin onaylayıcısı yeni sahip olur. Elle devredilmiş görev devralanda kalır. Her değişiklik görevin geçmişine "kontrolün sahibi / uygulayıcısı değişti" olarak yazılır ve yeni kişiye bildirim gider (politika `control_task.reassign_on_change`).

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
   - **Dönemde işlem yok:** kontrol edilecek işlem oluşmadı; nedenini kısaca yazın (ör. bu ay ayrılan personel yok).

   İstisna bulundu, yapılamadı ve dönemde işlem yok sonuçlarında not zorunludur (politika `control_task.note_required_results`).
3. Kanıt: kontrolün güncel kanıtlarından seçin veya yeni dosya yükleyin. Yüklenen dosya kontrolün kanıtı olur ve denetçi de görür.
4. Kontrol sahibiyseniz **Kaydet ve tamamla**; uygulayıcıysanız **Kaydet ve onaya gönder**. Kontrolün kritikliği **Kritik** veya **Yüksek** ise (politika `control_task.four_eyes_criticality`) sahip de **Kaydet ve onaya gönder** görür: icra her zaman ikinci bir kişinin onayına gider (dört göz).

### Kontrol sahibinin onayı

Uygulayıcının kaydettiği icra **Onayımı bekleyen** sekmesine ve sahibin İşlerim'ine (**Onayımı bekleyen kontrol icraları**) düşer. Sahip sonucu kontrol eder:

- **Onayla:** görev tamamlanır; bulgu istenmişse bu anda açılır.
- **İade et:** gerekçe zorunludur; görev "İade edildi" olarak uygulayıcıya döner, uygulayıcı **Yeniden icra et** ile düzeltir.

Zamanında gönderilen icra onay beklerken **gecikmiş sayılmaz**. Zamanında icra oranı, icranın **sisteme kaydedildiği zamana** göre hesaplanır; formda yazdığınız icra tarihi beyandır ve görev kartında ayrıca **İcra tarihi (beyan)** olarak görünür. Son tarihten sonra sisteme kaydedilen icra "geç icra" sayılır. Onay 5 gün içinde verilmezse (politika `control_task.review_days`) sahibe her gün hatırlatma gider ve GRC Sağlık Kontrolü'nde "onayı uzun süredir bekleyen icralar" olarak görünür. Kişi kendi icrasını onaylayamaz. Sahip izindeyse görevi **Devret** ile başka birine aktarır (devralan kişi kontrol görevi yazabilen etkin bir kullanıcı olmalıdır; Görüntüleyici, dış denetçi veya devre dışı hesaba devredilemez); görev gerekmiyorsa (ör. kontrol bu dönem kapsam dışı) **İptal et** gerekçeyle kapatır. Devret ve İptal kontrol sahibi ile Yöneticiye açıktır. Son tarihi geçtikten sonra iptal edilen görev zamanında icra oranında "yapılmadı" sayılır; iptal oranı iyileştirmez. Son tarihten önce iptal edilen görev orana girmez.

**Kim onaylar (dört göz).** Onaylayıcı, görevin onaylayıcısı, yoksa kontrol sahibidir; icrayı yapan kişi olamaz. Kritik veya yüksek kontrolde ikinci kişi tanımlı değilse (uygulayıcı yok ya da sahiple aynı kişi) icra **Yöneticinin** onayına düşer ve Yöneticilerin İşlerim'ine gelir. Görev ekranındaki **Onaylayacak** satırı kimin onaylayacağını gösterir.

**Vekâleten onay.** Atanmış onaylayıcı yerinde değilse Yönetici **Vekâleten onayla** ile karar verebilir. Gerekçe zorunludur, kayıt "vekâleten" işaretlenir ve denetim izine kimin yerine onaylandığı yazılır.

**Tamamlanmış görevi yeniden açmak.** Onaylanmış icra hatalıysa (ör. başka dönemin kanıtı onaylandı, icra eksik) Yönetici görev çekmecesinde **Yeniden aç** der; gerekçe (en az 10 karakter) ve isteğe bağlı yeni son tarih yazar. İlk icra (sonuç, sayılar, not, icra eden, onaylayan, kanıtlar) **Yeniden açma geçmişi** bölümünde değiştirilemez kayıt olarak kalır. Görev "İade edildi" durumunda atanana döner, kişiye bildirim gider; icra yeniden kaydedilir ve onaylanır. Görev için açılmış bulgu kalır; yeniden tamamlanınca ikinci bulgu açılmaz.

**İkinci gözü olmayan kontroller.** GRC Sağlık Kontrolü, görev üreten ama icrasını onaylayacak ikinci kişisi tanımlı olmayan kontrolleri listeler. Kritik/yüksek olanlarda onay Yöneticiye düşer; diğerlerinde sahip icrayı tek başına tamamlar. Bu kontrollere uygulayıcı atayın.

### Ekran ve göstergeler

Sekmeler: **Bana atanan**, **Onayımı bekleyen**, **Açık**, **Geciken**, **Sonuçlanan**, **Tümü**. Üst şerit açık, geciken ve onay bekleyen görevleri, son 12 ayın **zamanında icra** oranını, **istisnalı / yapılamayan** icraları ve **İptal edilen (12 ay)** görevleri gösterir. Aynı oran Uyum Panosu'nda **Zamanında kontrol icrası (12 ay)** kartında, gecikenler GRC Sağlık Kontrolü'nde ve son tarihler GRC Takvimi'nde görünür. Geciken görevler için sorumluya günlük hatırlatma gider.

Herkes yalnızca kendisine atanan veya sahibi olduğu kontrollerin görevlerini icra eder; diğer kullanıcılar görevleri okur. Görevi ve kontrolü görebilen Denetçi tüm icra geçmişini izler.

### Yönetici: görev üretimini açmak

Kontrol Görevleri ekranındaki **Görev ayarları** kutusu görev üretimi kapalı manuel kontrolleri listeler. Kontrolleri seçin, başlangıç tarihi ve ek süreyi girip **Seçilenler için görev üretimini aç**. Pasif, otomatik, sıklığı dönemsel olmayan ve sahibi olmayan kontroller atlanır ve nedeni gösterilir. Tek bir kontrol için aynı ayarlar kontrol formunda (**Düzenle**) da yapılır.

### Denetçi: icra kayıtlarını test etmek

Kontrol ekranında **Test sonucu kaydet** formu iki değerlendirmeyi ayrı tutar:

- **İşleyiş testi sonucu:** kontrol dönem içinde tasarlandığı gibi çalıştı mı (başarılı, başarısız, belirsiz, uygulanamaz).
- **Tasarım değerlendirmesi:** kontrol riski karşılayacak biçimde tasarlanmış mı (yeterli, yetersiz, değerlendirilmedi). Tasarım **yetersiz** ise neyin eksik olduğunu test sonucuna yazın; işleyiş başarılı olsa da "kontrol tasarımı yetersiz" bulgusu açılır.

**Örnekleme.** Kontrolün dönemsel icrası varsa formdaki **Örnekleme** bölümünde dönem aralığını (başlangıç, bitiş) seçip **Popülasyonu listele** deyin. Aralıktaki bütün tamamlanmış icralar, sonuç dağılımı ve kontrolün icra sıklığına göre **önerilen örnek büyüklüğü** görünür (politika `control_test.sample_sizes`; varsayılan günlük 25, haftalık 10, aylık ve çeyreklik 2, yarıyıllık ve yıllık 1, ihtiyaca göre 25; popülasyondan büyükse popülasyon kadar). **Rastgele seç** önerilen sayıda icrayı rastgele işaretler; dilerseniz kendiniz seçersiniz (denetçi seçimi).

Seçilen icralar (kod, dönem, sonuç, icra eden, onaylayan ve onay zamanı) ile dönem aralığı, popülasyon büyüklüğü, önerilen büyüklük ve seçim yöntemi değiştirilemez test sonucunun kaynağına yazılır; sonuç ekranında **Örneklem (dondurulmuş)** bölümünde görünür. Örnek büyüklüğünü boş bırakırsanız seçilen icra sayısı yazılır; seçilen sayıdan küçük girilemez. Seçim önerilenin altındaysa sonuç kaydedilir ama uyarı gösterilir; gerekçeyi test sonucuna yazın.

**Test bağımsızlığı.** Kontrolün sahibi, uygulayıcısı veya örnekleme alınan icrayı yapan ya da onaylayan kişi o kontrolün test sonucunu kaydedemez (üçüncü hat bağımsızlığı). Kural `control_test.independence` politikasıyla yönetilir; yalnızca küçük ekiplerde bilinçli bir kararla kapatılmalıdır.

## Standart kütüphanesi ve çapraz eşleme

**[Standart Kütüphanesi](#/library)** kurulu standartları ve kurulabilir paketleri gösterir. Standart ekranında madde ağacı, uygulanabilirlik ve **Uygulanabilirlik bildirimi (SoA)** (CSV ve yazdırma) bulunur.

Kütüphanede tam metniyle hazır gelen paketler:

- **NIST SP 800-53 Rev. 5** (800-53A değerlendirme prosedürleri ve 800-53B temel düzeyleriyle),
- **NIST CSF 2.0**,
- **KVKK** (6698 sayılı Kanun) ve **GDPR** (AB 2016/679): K-033 ile eklendi; ikisi arasındaki "kesişir" ilişkileri platformun önerisidir (çapraz eşleme), resmî değildir.

ISO ailesi, TS EN 50600, PCI DSS ve CIS Controls lisans nedeniyle paket olarak gelmez; kurumun lisanslı kopyasından içe aktarılır.

**Resmî ilişkilerin türü.** NIST SP 800-53 paketindeki resmî ilişkilerin (kontrollerin "ilgili kontroller" listesi) tamamı **İlgili** türündedir. İlgili ilişki bulgu etkisi ve entegre denetim gruplaması üretmez; kütüphane kartı bunu açıkça yazar. Paketler standartlar arası resmî çapraz eşleme (ör. NIST CSF 2.0 ↔ NIST SP 800-53) içermez. Yayımlanmış bir eşlemeyi kullanmak için kurumunuzun kopyasını **Çapraz eşleme içe aktar** ile Eşdeğer, Alt küme, Üst küme veya Kesişir türüyle yükleyin. Hangi resmî eşlemenin pakete konacağı kurumun kararıdır.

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

**madde → karşılayan kontroller (son sonuçlarıyla) → kontrol hedefleri → ele alınan riskler → yükümlülük ve geçerli istisna → doküman ve açık bulgu.**

Risk, kontrole doğrudan veya kontrolün bağlı olduğu kontrol hedefi üzerinden bağlanır; satırda hangi bağdan geldiği yazar. Bölüm başlıkları satır değildir; yalnızca son düzey maddeler listelenir.

Durum sütunu boşlukları işaretler: **Kontrol yok**, **Kontrol hedefi yok**, **Risk bağı yok**, **Test edilmemiş**, **Son sonuç başarısız**. Kapsam dışı madde boşluk sayılmaz. Üstteki kartlara tıklayınca liste o boşluğa süzülür.

**Yükümlülük / istisna** sütunu maddeye veya kontrollerine bağlı etkin yükümlülükleri ve kontrollerin (ya da bu yükümlülüklerin) geçerli politika istisnalarını gösterir; geçerli istisnası olan kontrol mor **İstisnalı** etiketi taşır. Süzgeçteki **Geçerli istisnası olan** ve **Yükümlülüğe bağlı** seçenekleri bu satırları listeler.

**CSV indir** ve **Excel indir** her madde × kontrol çifti için bir satır verir. Bu biçim Excel'de pivot ve süzme için uygundur; kontrolü olmayan madde tek satırdır. Dışa aktarımda **Yükümlülükler** ve **Geçerli istisnalar** sütunları da vardır.

Dış denetçi bu ekranı yalnızca kurum açtıysa ve yalnızca atandığı denetimlerin kapsamıyla görür (Denetçi kılavuzu, "Dış denetçi hesabı").

## Yükümlülükler

**[Yükümlülükler](#/obligations)**: mevzuat ve sözleşme yükümlülükleri madde bazında. Uyum durumu eşlenen **etkin** kontrollerin geçerli test sonucundan ve açık bulgulardan türetilir:

| Durum | Ne zaman |
|---|---|
| Uyumlu | Etkin kontrollerin hepsinin test sıklığına göre güncel sonucu başarılı; açık bulgu yok |
| Kısmen | En az bir etkin kontrolün güncel sonucu var ama hepsi güncel testle başarılı değil (test edilmemiş, testi gecikmiş, Belirsiz veya Uygulanamaz) |
| Uyumsuz | Başarısız son sonuç veya açık bulgu var (istisna bunu örtmez) |
| İstisnalı | Uyumsuz değil ama yükümlülüğün veya kontrollerinden birinin geçerli politika istisnası var; ekran istisna olmasaydı durumun ne olacağını da yazar |
| Değerlendirilmedi | Etkin kontrol yok ya da hiçbirinin güncel test sonucu yok |

Testi sıklığına göre gecikmiş kontrolün eski sonucu durumu belirlemez (politika `obligation.stale_test_unassessed`). Yükümlülük ekranı testi gecikmiş ve pasif kontrolleri ayrıca uyarır; listede bunlar etiketle görünür.

**Değişiklik incelemesi.** Mevzuat değişince yükümlülük ekranında **Değişiklik incelemesi** ile ne değiştiğini yazın; yükümlülük "İnceleniyor" olur ve sahibine *Mevzuat değişikliği incelemesi* bildirimi gider. İncelemedeki yükümlülükler özetteki **İnceleniyor** sayısında ve incelemedeki yükümlülükler panelinde görünür, sahibinin İşlerim'inde **Gözden geçirmem gereken yükümlülükler** listesindedir. İnceleme **İncelemeyi tamamla** ile kapanır: sonuç (uygulanır / uygulanmaz), ne değiştiği ve ne yapılacağı, yeni yürürlük tarihi, sonraki gözden geçirme tarihi ve yükümlülüğe eşli kontrollerden etkilenenler. Etkilenen kontrollerin sahiplerine bildirim gider; sonuç yükümlülüğün **İnceleme geçmişi** bölümünde kalır.

**Gözden geçirme tarihi.** Tarih `obligation.review_warning_days` (varsayılan 14) gün içine girince ve tarih geçince sahibine birer kez hatırlatma gider; yükümlülük sahibinin İşlerim'ine düşer. Tarihi geçen veya 30 günden uzun süredir incelemede bekleyen yükümlülükler GRC Sağlık Kontrolü'nde görünür.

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
| Süresi doldu | Sistem | Bitiş tarihi geçince kendiliğinden; sahip ve risk sahibi bilgilendirilir, sahipten kapanış teyidi istenir |
| Süresi doldu | Sahip veya Yönetici | **Kapanışı teyit et**: gereksinimin yeniden nasıl uygulandığını yazar (en az 10 karakter) |

**Süre sonu takibi.** Süresi dolan ve yenilenmeyen istisna, sahibi kapanışı teyit edene veya yenileme talebi açılana kadar sahibin İşlerim'inde (**Kapanış teyidimi bekleyen istisnalar**) ve GRC Sağlık Kontrolü'nde kalır. Konu, görev üreten manuel bir kontrolse aynı anda kontrolün uygulayıcısına (yoksa sahibine) olaya bağlı bir kontrol görevi açılır; gereksinimin yeniden uygulandığı icrayla kanıtlanır (politika `exceptions.expiry_followup`). İstisna ekranının **Süre sonu takibi** bölümü açılan görevi ve teyidi gösterir.

**Yenileme.** Süre yetmiyorsa geçerli veya süresi dolmuş istisnada **Yenileme talebi**: aynı gereksinim için yeni bir talep açılır, öncekiyle zincirlenir ve yeniden onaylanır. Bir istisna en çok `exceptions.max_renewals` (varsayılan 2) kez yenilenir; daha uzun ihtiyaç gereksinimin değiştirilmesini gerektirir.

**İzleme.** Liste ekranının üstündeki şerit onay bekleyen, geçerli, yakında biten (`exceptions.warning_days`, varsayılan 14 gün), yüksek/kritik, risk kaydı olmayan, telafi edici kontrolü başarısız ve yenilenmiş istisnaları sayar; **İzlenecek istisnalar** paneli dikkat isteyenleri (bağlı riski beyandan yüksek düzeyde olanlar dahil) listeler. İstisna kaydı sapılan gereksinimi ve ona bağlı kayıtları (kontrolün dokümanları ve yükümlülükleri ya da yükümlülüğün/dokümanın kontrolleri), riski, telafi edici kontrolün son sonucunu ve yenileme zincirini gösterir. Risk kaydında da **İstisnalar** sekmesi bulunur.

## Okundu beyanı

Yönetici bir doküman için **Okundu Beyanı Kampanyası** açar ve **Hedef kitle**yi seçer: **Tüm kullanıcılar** (platformdaki tüm etkin hesaplar) veya **Seçilen birimler** (seçtiğiniz birimlere atanmış etkin kullanıcılar; birimler kampanya başlamadan seçilir). Kişiler İşlerim'den dokümanı okuyup **Beyan ver** der; beyan değiştirilemez. Kampanya kapanınca sonuç dosyası kanıt olarak kaydedilir.

- **Hatırlatma ve üst bildirim:** son tarihten `attestation.reminder_days` (varsayılan 3) gün önce beyan vermeyenlere hatırlatma gider. Son tarih geçince beyan vermeyen kişiye, birim yöneticisine ve kampanyayı açana bir kez *Okundu beyanı gecikti* bildirimi gider.
- **Kendiliğinden kapanış:** kampanya son tarihten `attestation.auto_close_days` (varsayılan 30; 0 kapatmaz) gün sonra kendiliğinden kapanır ve sonuç dosyası kanıt olur.
- **Yeni katılanlar:** kampanya başladıktan sonra işe başlayan veya hedef birime katılan kişiler kampanya ekranında sayılır; **Yeni katılanları ekle** onları listeye ekler ve bildirim gönderir.
- **Yeni revizyon:** doküman yeni revizyona geçtiyse kampanya ekranı uyarır, GRC Sağlık Kontrolü "okundu beyanı eski revizyonda kalan politikaları" listeler. Yeni revizyon için yeni kampanya başlatın.

## Sertifikalar

**Sertifikalar**: belgelendirme kuruluşu, kapsam, geçerlilik ve gözetim denetimi tarihleri. Yaklaşan tarihler GRC Takvimi'nde görünür. Gözetim tarihi geçerlilik dönemi içinde olmalı; son denetim belgelendirme türünde bir denetimdir ve tamamlanınca sertifikaya kendiliğinden bağlanır. Bitiş tarihi geçen sertifika **Süresi doldu** olur ve hatırlatmalar durur.

## Bulgular ve düzeltici faaliyetler

| Durum | Kim | Ne yapar |
|---|---|---|
| Bulgu açık | Denetçi / Yönetici | Bulguyu açar, önem ve hedef tarih verir; **Yanıt iste** |
| Yönetim yanıtı | Bulgu sahibi | **Yanıt ver** / **Yanıtı güncelle**: katılıyorum / kısmen / katılmıyorum ve gerekçe |
| DÖF açık | Faaliyet sahibi (veya Yönetici / Denetçi) | **Başla**, çözümü yazar, **Doğrulamaya gönder**; sahip rolü ve biriminden bağımsız yürütür, başkası yürütemez |
| Doğrulama | Denetçi / Yönetici (sahipten farklı) | **Etkinliği doğrula** (isteğe bağlı yeniden test seçerek) veya gerekçeyle **İade et** |
| Katılmama kararı | Yalnızca Yönetici | Sahip "Katılmıyorum" dediyse **Bulguyu sürdür** veya **Riski kabul et** |
| Bulgu kapanışı | Denetçi / Yönetici | Açık DÖF kalmayınca kapanış notu ve kök nedenle kapatır; yüksek ve kritik bulgu tamamlanmış DÖF yoksa DÖF'süz kapanış gerekçesi ister |
| Risk kabulü | Yalnızca Yönetici | Bulgu "kabul edildi" |

**Bildirimler (K-062).** Bulgu veya düzeltici faaliyet açılırken sahip yazıldığında ya da sahip değiştirildiğinde yeni sahibe "size atandı" bildirimi gider (olaylar: *Bulgu sahibi atandı / değişti*, *Düzeltici faaliyet sahibi atandı / değişti*). Kendinizi sahip yaptığınızda veya kaydı sistem (otomatik kontrol, aktarım işi) açtığında bildirim gitmez. Bulgu sahibi yönetim yanıtını verdiğinde bulguyu açan denetçiye *Bulguya yönetim yanıtı verildi* bildirimi gider.

**K-068 ile eklenenler.** Başarısız testten açılan bulgunun sahibi (kontrol sahibi) bildirim alır; hedef tarih `finding.due_days` parametresinden gelir. Yanıt süresi geçen bulgunun sahibine her sabah *Bulgu yönetim yanıtı gecikti* hatırlatması gider. "Katılmıyorum" yanıtı Yönetici kararına yükselir (*Bulguya katılınmadı, Yönetici kararı*). Bulgu kök nedeni yazılmadan kapanmaz (`finding.closure_requires_root_cause`). Doğrulamadan iade edilen faaliyetin sahibine *Düzeltici faaliyet doğrulamadan iade edildi* bildirimi gider. Faaliyetin türü (düzeltme, düzeltici, önleyici) ve etkinlik kontrol tarihi faaliyet formundadır.

Yüksek ve kritik bulguda hedef tarih boş bırakılamaz. Kapalı bulgu **Yeniden aç** ile açılırken ayrı bir **yeniden açma gerekçesi** (en az 10 karakter) yazılır; önceki kapanış notu silinmez, bulgunun **Kapanış geçmişi** bölümünde değiştirilemez kayıt olarak kalır.

Denetim tamamlanırken planda olup test edilmemiş kontrol varsa **test edilmeme gerekçesi** istenir (politika `audit.untested_requires_reason`); rapor bunu **Kapsam sınırlaması** olarak gösterir. Sonuçlanan denetimde yanıt bekleyen kanıt talepleri kendiliğinden iptal olur ve denetime kanıt bağı eklenip kaldırılamaz. Kabul edilen kanıtın sürümü ve SHA-256 özeti talepte dondurulur.

## Kanıtlar

**Kanıtlar** kontrolün işlediğini gösteren belgelerdir: başlık, gizlilik (iç, gizli, kısıtlı), geçerlilik dönemi ve dosya. Her dosya yüklemesi değiştirilemez bir sürümdür; SHA-256 özeti saklanır ve her indirmede yeniden doğrulanır. **Kısıtlı** kanıtı yalnızca yükleyen, Denetçi ve Yönetici görür; diğerleri listede görmez. Dış denetçi kısıtlı kanıtı, yükleyen ya da bir Denetçi veya Yönetici kanıt ekranında gerekçeyle **Dış denetçiye aç** demedikçe görmez (K-068). Geçerlilik sonu geçen kanıt her sabah **Süresi doldu** olur ve kanıt talebine gösterilemez.

## Erişim gözden geçirmeleri

Bu ekran **kurumun diğer sistemlerindeki** (ERP, CRM, ağ ekipmanı, tedarikçi portalları vb.) kullanıcı erişimlerinin dönemsel gözden geçirilmesi içindir. **Bu platformun kendi kullanıcıları** burada değil, Yönetim → [Platform Erişim Gözden Geçirmesi](#/platform-access) ekranında gözden geçirilir (Yönetici kılavuzu).

1. Uyum Sorumlusu veya Yönetici kampanya açar: sistem, kontrol, gözden geçiren. Gözden geçiren listeden seçilir; `access_review.reviewer_roles` politikasındaki rollerden etkin bir iç kullanıcı olmalıdır (dış denetçi hiçbir zaman olamaz). (Erişim gözden geçirmesi ikinci hat faaliyetidir; Denetçi kampanya açmaz, yalnızca gözden geçiren olarak atanırsa karar verir. Politika: `roles.auditor_second_line`.)
2. Erişim listesi kaynak sistemden alınan dosyayla yüklenir.
3. Kampanyanın **tek gözden geçireni** (veya Yönetici) her satır için karar verir: **Kalsın**, **Kaldırılsın** veya **Değiştirilsin**. Kişi kendi erişimine karar veremez: satırdaki hesap adı veya kişi bir platform kullanıcısıyla eşleşiyorsa (kullanıcı adı veya görünen ad; eş adlı birden çok kullanıcı varsa eşleşmez) satırda **Platform kullanıcısı** yazar ve o kullanıcı bu satıra karar veremez. Kaldırma ve değişiklik kararı açıklama ister. Satır bazında farklı gözden geçiren (ör. kişinin yöneticisi) atanmaz; büyük listeleri birden çok kampanyaya bölün.
4. Tüm kararlar verilince **Tamamla ve kanıt üret**: sonuç dosyası kontrole kanıt olarak bağlanır. Kaldırma kararlarının kaynak sistemde uygulanması ayrı işaretlenir (**Uygulandı**): hedef sistemde ne yapıldığı (ör. talep numarası, kaldırılan rol) yazılır, isteğe bağlı kanıt bağlanır. Kararı veren kişi uygulandı işaretini koyamaz; uygulamayı başka bir ikinci hat kullanıcısı teyit eder (politika `access_review.remediation_separation`). Not sonuç dosyasında **Uygulama notu** sütunundadır.
5. Son tarihten `access_review.reminder_days` (varsayılan 3) gün önce gözden geçirene hatırlatma, son tarih geçince haftada bir gözden geçirene ve kampanyayı açana gecikme bildirimi gider. Son tarihi geçmiş gözden geçirmeler GRC Sağlık Kontrolü'nde görünür.

## Denetim

Denetim yıllık plandan veya doğrudan açılır, kapsamı kontrol başına gruplanır, kanıt talepleri ve test sonuçlarıyla yürür, raporla kapanır. Adımlar "Denetçi kılavuzu"nda. **[Denetim Arşivi](#/archive)** geçmiş denetimleri madde veya konuyla arar.
