# Uyum ve denetim

> Menü: Uyum, Denetim. Kimler için: uyum ekibi, kontrol sahipleri, denetçiler, bulgu ve faaliyet sahipleri. Denetimin adım adım yürütülmesi "Denetçi kılavuzu"ndadır.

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
- **Test tamamlanma:** kontrollerin kaçı sıklığına göre zamanında test edilmiş.
- **Başarı:** son test sonuçlarında başarılı oranı.

Bu bir **ön göstergedir**, sertifikasyon veya standart uygunluk kararı değildir.

## Kontrol kütüphanesi

Kontrolleri Yönetici tanımlar (Uyum → Kontroller). Kontrol ekranında **Eşlemeler** ile kontrolü standart maddelerine, süreçlere, kontrol hedeflerine, risklere ve dokümanlara bağlayın. Bir kontrol birden çok standardın maddesine eşlenebilir; böylece tek test birden çok standartta güvence sağlar.

Kontrol formunda **Uygulayıcı**, **Görev üretimi**, **Ek süre** ve **Başlatma koşulu** alanları kontrolün icra görevlerini belirler (aşağıda).

**Otomatik kontroller** portal verisinden (ör. "aktif tedarikçilerin sahibi atanmış mı") veya MCP entegrasyonuyla dış sistemden çalışır. Sonuç "sistem" kaynaklıdır ve sorgu özetini kanıt olarak taşır. Aynı kontrolde açık otomatik bulgu varsa yenisi açılmaz, tekrar sayısı artar.

## Kontrol görevleri (icra)

Kontrolü **kontrol sahibi uygular** ve sonucunu kontrol eder; **iç denetçi** bunu dönemsel olarak bağımsız test eder. Platform bu iki işi ayırır:

| | Kontrol görevi (icra) | Test sonucu |
|---|---|---|
| Kim | Kontrol sahibi veya uygulayıcı (1. hat) | Denetçi (3. hat) |
| Ne zaman | Kontrolün sıklığına göre her dönem ya da olay olunca | Denetim planına göre, örnekleyerek |
| Nerede | **[Kontrol Görevleri](#/control-tasks)** ve İşlerim | Kontrol → **Test sonuçları**, Denetim çalışma alanı |
| Sonuç | Kontrol yapıldı / istisna bulundu / yapılamadı / dönemde işlem yok | Başarılı / başarısız / belirsiz / uygulanamaz |

### Görev nasıl açılır

Kontrolün **Görev üretimi** alanı üç değer alır:

- **Görev açılmaz:** varsayılan. Kontrolün icrası platformda izlenmez.
- **Sıklığa göre dönemsel:** kontrolün sıklığına göre her takvim döneminde (gün, hafta, ay, çeyrek, yarıyıl, yıl) bir görev açılır. Son tarih dönem sonu + **Ek süre** (gün) olur; ör. aylık kontrolde ek süre 5 ise Kasım görevinin son tarihi 5 Aralık'tır. Görev, **Görevlerin başlangıç tarihi**nden önceki dönemler için açılmaz.
- **Olaya bağlı:** ihtiyaca göre yapılan kontroller içindir (ör. her yeni personel girişinde erişim onayı, her Major Incident kapanışında paydaş iletişimi). **Başlatma koşulu** olayı tarif eder. Olay olduğunda kontrol ekranındaki **İcra (görevler)** sekmesinden veya Kontrol Görevleri ekranından **Olaya bağlı görev başlat** ile görev açılır; olayı (ör. personel no, değişiklik no) yazarsınız. Son tarih varsayılan olarak 5 gün sonradır (politika `control_task.event_due_days`).

Görev **Uygulayıcı**ya, uygulayıcı yoksa **kontrol sahibi**ne açılır ve kişiye bildirim gider. Otomatik kontroller görev üretmez; sonucu sistem veya MCP kaydeder.

Dönem görevleri ekran açıldığında ve her gün çalışan hatırlatma işinde kendiliğinden açılır; Yönetici **Görevleri şimdi üret** ile de açabilir.

### İcra etmek

1. [Kontrol Görevleri](#/control-tasks) → **Bana atanan** sekmesinde görevi açın (İşlerim'deki **Kontrol görevlerim (icra)** satırı da aynı görevi açar). Çekmecede yapılacak adımlar, beklenen sonuç ve aynı kontrolün önceki icraları görünür.
2. **İcra et ve sonucu kaydet**: sonucu seçin, icra tarihini, incelenen kayıt sayısını ve istisna sayısını, ne yaptığınızı yazın.
   - **Kontrol yapıldı, istisna yok:** beklenen sonuç sağlandı.
   - **İstisna bulundu:** bazı kayıtlar beklenen sonucu karşılamadı; ne bulunduğunu ve nasıl giderildiğini yazın. Düzeltici faaliyet gerekiyorsa **Bulgu açılsın** seçin.
   - **Kontrol yapılamadı:** nedeni yazılır; görev tamamlanınca **bulgu kendiliğinden açılır**.
   - **Dönemde işlem yok:** kontrol edilecek işlem oluşmadı (ör. bu ay ayrılan personel yok).
3. Kanıt: kontrolün güncel kanıtlarından seçin veya yeni dosya yükleyin. Yüklenen dosya kontrolün kanıtı olur ve denetçi de görür.
4. Kontrol sahibiyseniz **Kaydet ve tamamla**; uygulayıcıysanız **Kaydet ve onaya gönder**.

### Kontrol sahibinin onayı

Uygulayıcının kaydettiği icra **Onayımı bekleyen** sekmesine ve sahibin İşlerim'ine (**Onayımı bekleyen kontrol icraları**) düşer. Sahip sonucu kontrol eder:

- **Onayla:** görev tamamlanır; bulgu istenmişse bu anda açılır.
- **İade et:** gerekçe zorunludur; görev "İade edildi" olarak uygulayıcıya döner, uygulayıcı **Yeniden icra et** ile düzeltir.

Zamanında gönderilen icra onay beklerken **gecikmiş sayılmaz**; zamanında icra oranı gönderim tarihine göre hesaplanır. Onay 5 gün içinde verilmezse (politika `control_task.review_days`) sahibe her gün hatırlatma gider ve GRC Sağlık Kontrolü'nde "onayı uzun süredir bekleyen icralar" olarak görünür. Kişi kendi icrasını onaylayamaz. Sahip izindeyse görevi **Devret** ile başka birine aktarır; görev gerekmiyorsa (ör. kontrol bu dönem kapsam dışı) **İptal et** gerekçeyle kapatır. Devret ve İptal kontrol sahibi ile Yöneticiye açıktır.

### Ekran ve göstergeler

Sekmeler: **Bana atanan**, **Onayımı bekleyen**, **Açık**, **Geciken**, **Sonuçlanan**, **Tümü**. Üst şerit açık, geciken ve onay bekleyen görevleri, son 12 ayın **zamanında icra** oranını ve **istisnalı / yapılamayan** icraları gösterir. Aynı oran Uyum Panosu'nda **Zamanında kontrol icrası (12 ay)** kartında, gecikenler GRC Sağlık Kontrolü'nde ve son tarihler GRC Takvimi'nde görünür. Geciken görevler için sorumluya günlük hatırlatma gider.

Herkes yalnızca kendisine atanan veya sahibi olduğu kontrollerin görevlerini icra eder; diğer kullanıcılar görevleri okur. Görevi ve kontrolü görebilen Denetçi tüm icra geçmişini izler.

### Yönetici: görev üretimini açmak

Kontrol Görevleri ekranındaki **Görev ayarları** kutusu görev üretimi kapalı manuel kontrolleri listeler. Kontrolleri seçin, başlangıç tarihi ve ek süreyi girip **Seçilenler için görev üretimini aç**. Pasif, otomatik, sıklığı dönemsel olmayan ve sahibi olmayan kontroller atlanır ve nedeni gösterilir. Tek bir kontrol için aynı ayarlar kontrol formunda (**Düzenle**) da yapılır.

### Denetçi: icra kayıtlarını test etmek

Kontrol ekranında **Test sonucu kaydet** formunda **Örnekleme alınan icra kayıtları** listesinden test ettiğiniz dönemleri işaretleyin. Seçilen icralar (kod, dönem, sonuç, icra eden, onaylayan) değiştirilemez test sonucunun kaynağına yazılır; böylece hangi icranın test edildiği kalıcı olarak görünür.

## Standart kütüphanesi ve çapraz eşleme

**[Standart Kütüphanesi](#/library)** kurulu standartları ve kurulabilir paketleri gösterir. Standart ekranında madde ağacı, uygulanabilirlik ve **Uygulanabilirlik bildirimi (SoA)** (CSV ve yazdırma) bulunur.

Standartlar arası madde ilişkileri (eşdeğer, alt küme, üst küme, kesişir, ilgili) bir maddedeki bulgunun başka hangi standartları etkilediğini gösterir. **Eşleme çalışma alanı** iki standardı yan yana açar; öneriler metin benzerliğine dayanır ve yalnızca siz onaylayınca kaydedilir.

## Yükümlülükler

**[Yükümlülükler](#/obligations)**: mevzuat ve sözleşme yükümlülükleri madde bazında. Uyum durumu eşlenen kontrollerin son sonucundan ve açık bulgulardan türetilir. Mevzuat değişince yükümlülük "inceleniyor" durumuna alınır.

## Politika istisnaları

Bir politikaya geçici olarak uyulamıyorsa **Politika İstisnaları → + Yeni**: gerekçe, kapsam, risk düzeyi, bitiş tarihi (en çok 365 gün). Yüksek ve kritik istisnada **telafi edici kontrol** zorunludur. **Talep eden veya istisnanın sahibi onaylayamaz.** Süresi dolan istisna kendiliğinden kapanır.

## Okundu beyanı

Yönetici bir doküman için **Okundu Beyanı Kampanyası** açar ve hedef birimleri seçer. Kişiler İşlerim'den dokümanı okuyup **Beyan ver** der; beyan değiştirilemez. Kampanya kapanınca sonuç dosyası kanıt olarak kaydedilir.

## Sertifikalar

**Sertifikalar**: belgelendirme kuruluşu, kapsam, geçerlilik ve gözetim denetimi tarihleri. Yaklaşan tarihler GRC Takvimi'nde görünür.

## Bulgular ve düzeltici faaliyetler

| Durum | Kim | Ne yapar |
|---|---|---|
| Bulgu açık | Denetçi / Yönetici | Bulguyu açar, önem ve hedef tarih verir; **Yanıt iste** |
| Yönetim yanıtı | Bulgu sahibi | **Yanıtla**: katılıyorum / kısmen / katılmıyorum ve gerekçe |
| DÖF açık | Faaliyet sahibi | **Çalışmaya başla**, çözümü yazar, **Doğrulamaya gönder** |
| Doğrulama | Denetçi / Yönetici (sahipten farklı) | **Etkinliği doğrula** veya geri gönder |
| Bulgu kapanışı | Denetçi / Yönetici | Açık DÖF kalmayınca kapanış notuyla kapatır |
| Risk kabulü | Yalnızca Yönetici | Bulgu "kabul edildi" |

Yüksek ve kritik bulguda hedef tarih boş bırakılamaz. Kapalı bulgu yeniden açılırken gerekçe yazılır.

## Kanıtlar

**Kanıtlar** kontrolün işlediğini gösteren belgelerdir: başlık, gizlilik (iç, gizli, kısıtlı), geçerlilik dönemi ve dosya. Her dosya yüklemesi değiştirilemez bir sürümdür; SHA-256 özeti saklanır ve her indirmede yeniden doğrulanır. **Kısıtlı** kanıtı yalnızca yükleyen, Denetçi ve Yönetici görür; diğerleri listede görmez.

## Erişim gözden geçirmeleri

1. Denetçi/Yönetici kampanya açar: sistem, kontrol, gözden geçirenler.
2. Liste dosyadan veya **Portal kullanıcılarını yükle** ile gelir.
3. Gözden geçirenler her satır için karar verir; kendi erişimine karar veremez, kaldırma gerekçe ister.
4. Tüm kararlar verilince **Tamamla ve kanıt üret**: sonuç dosyası kontrole kanıt olarak bağlanır. Kaldırma kararlarının uygulanması ayrı işaretlenir (**Uygulandı**).

## Denetim

Denetim yıllık plandan veya doğrudan açılır, kapsamı kontrol başına gruplanır, kanıt talepleri ve test sonuçlarıyla yürür, raporla kapanır. Adımlar "Denetçi kılavuzu"nda. **[Denetim Arşivi](#/archive)** geçmiş denetimleri madde veya konuyla arar.
