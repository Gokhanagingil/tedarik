# Denetçi kılavuzu

> Kimler için: iç denetçiler, uyum testlerini yapanlar ve dış denetçiler (rol: Denetçi).

Denetçi tüm kayıtları okur; denetim, kontrol testi sonucu, bulgu, kanıt ve kanıt talebi, sertifika ve denetim evreni kayıtlarını yazar. Düzeltici faaliyetin etkinliğini doğrular. Diğer kayıtlarda (tedarikçi, risk, doküman vb.) salt okurdur.

**Üçüncü hat bağımsızlığı.** Yükümlülük envanteri ve erişim gözden geçirmesi kampanyaları ikinci hat (uyum fonksiyonu) işidir; bunları **Uyum Sorumlusu** veya Yönetici yazar. Denetçi bu kayıtları okur, test eder ve atandığı erişim gözden geçirmesinde karar verir. Kurum küçükse ve Denetçinin de yazması isteniyorsa Yönetici `roles.auditor_second_line` politikasını açar.

**Test sıklığı.** Kontrolün "Test durumu" kontroldeki **test sıklığından** hesaplanır (boşsa icra sıklığından). Günlük icra edilen bir kontrolü çeyreklik örneklemle test ediyorsanız kontrol formunda test sıklığını "Üç aylık" yaptırın; böylece kontrol ertesi gün "testi geciken" görünmez.

## Denetim yaşam döngüsü

### 1. Yıllık plan

**Denetim → [Denetim Planı](#/audit-plan)** risk bazlı yıllık iç denetim planıdır. Denetim evrenindeki birimler (süreç, şirket, tedarikçi, uygulama, yönetim sistemi) öncelik puanına göre sıralanır:

- doğal risk (8–40) + bağlı en yüksek açık risk (0–30) + açık bulgular (0–15) + son denetimden geçen süre (0–15).

Taslak plana kalemleri **Öncelikli birimleri ekle** ile veya tek tek ekleyin. Ayrı bir "onaya gönder" adımı yoktur: taslak planı **Yönetici** (denetim komitesi kararıyla) **Planı onayla** düğmesiyle onaylar. **Planı hazırlayan onaylayamaz**; planı bir Yönetici hazırladıysa başka bir Yönetici onaylar. Boş plan onaylanmaz. Plan kalemleri **Denetim aç** ile denetime dönüşür ve gerçekleşme izlenir.

Planın durumu yalnızca bu düğmelerle değişir (Taslak → Onaylı → Kapalı):

- **Taslak** planda kalem eklenir, çeyrek ve gün değiştirilir.
- **Onaylı** planda kapsam donar: yeni kalem eklenmez, kalemin yalnızca durumu (Planda, Ertelendi, İptal) değişir. Kapsam değişikliği yeni plan onayı ister. Denetimi açılmış kalem ertelenmez veya iptal edilmez; gerekiyorsa denetimi iptal edin. Ertelenen veya iptal edilen kalemden denetim açılmaz.
- Yıl sonunda **Planı kapat** gerçekleşmeyi ve ertelenen kalemleri anlatan bir kapanış notu ister. Kapalı planın kalemleri değişmez.

### 2. Denetimi kurmak

Denetim ekranında kapsamı belirleyin: standartlar ve maddeler, süreçler, tedarikçi (tedarikçi denetimiyse). Ayrı bir düğme yoktur: kapsamı kaydettiğinizde **Test planı** sekmesi kapsamdaki maddeleri kendiliğinden kontrol başına gruplar: her kontrol bir kez test edilir ve sonucu eşlendiği tüm standart maddelerine sayılır (entegre denetim). Kontrolü olmayan maddeler ilişkilerine göre soru gruplarına ayrılır.

**Denetimi başlat** ile denetim "devam ediyor" olur. Çalışma alanında aynı kapsamın önceki denetimleri ve kontrol başına geçmiş sonuçlar görünür.

### 3. Kanıt istemek

- **Plan kontrolleri için kanıt iste** veya kontrol satırından **Kanıt iste**. Talep kontrol başına açılır ve kanıtın sayılacağı tüm standart maddelerini listeler; böylece aynı kanıt farklı standartlar için tekrar istenmez.
- Kişi yeni dosya yükler veya mevcut güncel kanıtı gösterir. Siz **Kabul et** veya gerekçeyle **İade et**. Kanıt denetime ve kontrole **kabulde** bağlanır; teslim edilip incelenmemiş veya iade edilmiş kanıt test planında "güncel kanıt" sayılmaz. İade edilen kanıt yeniden teslimde aday listesinde görünür. Talep ekranı incelediğiniz dosyanın **sürümünü**, SHA-256 özetinin başını ve **İndir** bağlantısını gösterir.
- **Kabul et** o anki son sürümü ve özetini talebe **dondurur** ("Kabul edilen sürüm"). Kanıta sonradan yeni sürüm yüklenmesi kabulü değiştirmez; raporda ve arşivde kabul ettiğiniz sürüm görünür. Siz incelerken kanıta yeni sürüm yüklendiyse kabul reddedilir; ekranı yenileyip yeni sürümü inceleyin.
- Kanıtı kişinin yerine siz yüklediyseniz (Teslim eden: siz) kabul/iade kararını **başka bir denetçi** verir; teslim ettiğiniz talep İşlerim'deki inceleme listenize düşmez.
- İncelenmemiş teslim varken denetim tamamlanamaz.
- Denetim **tamamlanınca, kapanınca veya iptal edilince** yanıt bekleyen talepler (istendi, iade edildi, teslim edildi) kendiliğinden **iptal edilir**; talep sahibine artık gecikme hatırlatması gitmez ve kanıt teslim edilemez. İptal notu talepte ve denetim izinde görünür.
- Sonuçlanmış denetime kanıt **bağlanamaz** ve bağlı kanıt kaldırılamaz; kanıt kaydının diğer alanları değişebilir.

### 4. Test etmek ve sonuç yazmak

Kontrol satırında sonucu kaydedin: **başarılı, başarısız, belirsiz, uygulanamaz** (işleyiş testi); ayrıca **tasarım değerlendirmesi** (yeterli, yetersiz, değerlendirilmedi), örneklem büyüklüğü, istisna sayısı, açıklama ve kanıt. Tasarım yetersizse işleyiş başarılı olsa da bulgu açılır. Sonuç **değiştirilemez** kayıttır: kontrolün o anki tanımı ve kanıt sürümleri (SHA-256) sonuçla birlikte dondurulur. Yanlış sonuç girdiyseniz yeni bir sonuç kaydedin; eski kayıt iz olarak kalır.

Otomatik kontroller (portal verisinden veya MCP ile) **Otomatik kontrolleri çalıştır** ile çalışır; sonuçları "sistem" kaynaklıdır.

Kontrol sahibi kontrolü dönem dönem icra ediyorsa (kontrol görevleri), kontrol ekranının **İcra (görevler)** sekmesi dönemlerin sonucunu, icra edeni, onaylayanı ve kanıtları gösterir. Bu kayıtlar sizin test popülasyonunuzdur: **Test sonucu kaydet** formunda dönem aralığını seçip **Popülasyonu listele** deyin: aralıktaki bütün tamamlanmış icralar ve sıklığa göre önerilen örnek büyüklüğü görünür. **Rastgele seç** önerilen sayıda icra seçer veya siz işaretlersiniz; aralık, popülasyon, seçim yöntemi ve seçilen icralar (onaylayan ve onay zamanıyla) test sonucuyla birlikte dondurulur. Önerilenin altındaki seçim uyarı verir. Zamanında yapılmayan, istisnalı veya "yapılamadı" icralar örneklem seçiminde öncelikli adaylardır.

Kontrolün sahibi, uygulayıcısı veya örneklemdeki icrayı yapan ya da onaylayan kişi o kontrolün test sonucunu kaydedemez (görev ayrılığı).

### 5. Çalışma kâğıtları

**+ Çalışma kâğıdı**: test adımları, örneklem, sonuç. Kâğıdı hazırlayandan **farklı bir denetçi** gözden geçirir (IIA 2340); gözden geçirilmiş kâğıt değişmez. Politika açıksa gözden geçirilmemiş kâğıt denetimin tamamlanmasını engeller.

### 6. Bulgular

Başarısız sonuçtan veya **+ Bulgu** ile bulgu açın: başlık, önem, madde, kontrol, sahip, hedef tarih. Yüksek ve kritik bulguda hedef tarih zorunludur.

- **Yanıt iste:** bulgu sahibinden yönetim yanıtı istenir (katılıyorum / kısmen / katılmıyorum ve gerekçe). Sahip yanıt verince size *Bulguya yönetim yanıtı verildi* bildirimi gelir.
- **Bulgu etkisi:** bulgunun maddesi ve kontrolünün eşlendiği maddeler doğrudan; eşdeğer ve kapsayan maddeler kesin; kesişen ve kapsanan (üst küme ilişkisindeki) maddeler olası etkilenir. **İlgili** ilişki etki sayılmaz; bulgu ekranında ayrı "İlgili" düzeyinde yalnızca yönlendirme için listelenir. Bulgu ekranında hangi standartların hangi maddelerinin etkilendiğini görürsünüz.
- Bulgu, açık düzeltici faaliyeti varken kapanmaz; kapatmak için kapanış notu gerekir. Bulgu riskinin kabulü yalnızca Yöneticidedir.
- Kapalı bulguyu **Yeniden aç** ile açarken en az 10 karakterlik **yeniden açma gerekçesi** yazılır. Yeniden açma önceki kapanış notunu ve DÖF'süz kapanış gerekçesini temizler, ama silinmez: her kapanış, kabul ve yeniden açma bulgu ekranındaki **Kapanış geçmişi** bölümünde değiştirilemez kayıt olarak kalır (kim, ne zaman, hangi not).
- Yüksek ve kritik bulgu, tamamlanmış (etkinliği doğrulanmış) bir DÖF olmadan ancak **DÖF'süz kapanış gerekçesi** (en az 20 karakter) yazılarak kapanır. Gerekçe bulguda ayrı alanda saklanır ve raporda görünür. Hangi önemlerin gerekçe isteyeceği `finding.closure_requires_action` parametresindedir.

### 7. Düzeltici faaliyetin (DÖF) etkinliğini doğrulamak

Sahip faaliyeti "doğrulama"ya gönderdiğinde İşlerim'e düşer. Etkinliği inceleyin ve **Etkinliği doğrula** veya geri gönderin. **Faaliyet sahibi kendi faaliyetini doğrulayamaz.**

### 8. Rapor ve tamamlama

**Rapor** düğmesi denetim raporunu gösterir: kapsam, sonuçlar, bulgular, görüş. Denetim açıkken rapor **canlı taslaktır**; kayıtlar değiştikçe değişir ve dipnotta bunu söyler. Yönetici özetini bu aşamada düzenleyin (yapay zekâ açıksa **Özet taslağı oluştur**), **Yazdır / PDF** ile çıktı alın.

**Tamamla** penceresi planda olup bu denetimde test sonucu girilmemiş kontrolleri listeler. Böyle kontrol varsa **Test edilmeme gerekçesi** (en az 20 karakter; ör. "süre yetmedi, bir sonraki denetime aktarıldı") yazmadan denetim tamamlanmaz (politika `audit.untested_requires_reason`). Gerekçe raporda **Kapsam sınırlaması** bölümünde test edilmeyen kontrollerle birlikte görünür; sonradan **Düzeltme kaydet** ile düzeltilebilir.

**Tamamla** denetimin planını dondurur ve raporu **1. sürüm** olarak saklar. Sonuçlanmış denetimde **Test planı** sekmesi dondurulmuş planı gösterir; kontrol eşlemelerindeki sonraki değişiklikler (sonradan eşlenen veya pasifleşen kontrol) bu denetime yansımaz. Sürümün içeriği SHA-256 özetiyle mühürlenir; rapor ekranı özetin tuttuğunu ("Mühür doğrulandı") gösterir ve sonraki açılışlarda canlı veri yerine bu sürümü verir.

Sonuçlandırılmış (tamamlanmış veya kapanmış) denetimde ad, amaç, tarihler, kişiler, sonuç, görüş ve yönetici özeti **Düzenle** ile değişmez. Bir hata fark ederseniz denetim kartında **Düzeltme kaydet** düğmesini kullanın: alanı seçin, yeni değeri ve en az 20 karakterlik gerekçeyi yazın. Önceki ve yeni değer değiştirilemez düzeltme kaydına yazılır (**Düzeltmeler** sekmesi) ve rapor yeni sürüm olarak saklanır. Rapor ekranındaki sürüm düğmeleriyle eski sürümleri görebilirsiniz.

## Denetim arşivi

**Denetim → [Denetim Arşivi](#/archive)**: madde kodu (ör. `A.5.19`, `8.3.4`) veya konu (ör. "yedekleme", "erişim") yazın. Hangi denetimde hangi kontrolün test edildiğini, sonucunu ve sunulan kanıt sürümünü görürsünüz. Arşiv yalnızca okur.

## Uyum çalışmaları

- **Uyum Panosu:** kontrol testlerine dayalı kapsama, test tamamlanma ve başarı oranı. Sertifikasyon kararı değil, ön göstergedir.
- **Uygulanabilirlik Bildirimi (SoA):** standart ekranından; CSV ve yazdırma.
- **Sertifikalar:** belge, kapsam, geçerlilik ve gözetim denetimi tarihleri.
- **Erişim gözden geçirmeleri:** diğer sistemler için kampanya açın, listeyi dosyadan yükleyin; kararlar tamamlanınca sonuç dosyası kanıt olarak kontrole bağlanır.
- **Platform erişim gözden geçirmesi** (Yönetim menüsü): bu platformun kullanıcılarını Yönetici atarsa siz gözden geçirirsiniz. Her hesap için **Uygun / Değiştir / Devre dışı** deyin; kendi hesabınıza karar veremezsiniz. Kararları Yönetici uygular; tamamlanınca sonuç dosyası kanıt olarak kontrole bağlanır. Dönemsel denetimde tamamlanmış gözden geçirmeleri, uygulanmamış karar kalıp kalmadığını ve sıklığa uyulup uyulmadığını (üstteki kartlar) kontrol edin.
- **Politika istisnaları:** her istisna tek bir gereksinimden sapmadır; yüksek ve kritik olanlar risk kaydıyla izlenir. Liste üstündeki şerit süresi yaklaşan, telafi edici kontrolü başarısız ve risk kaydı olmayan istisnaları gösterir; yenileme zinciri istisna kaydındadır.
- **KVKK / GDPR Boşluk Analizi:** maddelerin durumunu okursunuz ve açık maddeden **Bulgu aç** dersiniz (değerlendirmeyi uyum sorumlusu girer).

## Erişim tasarımını denetlemek

**Yönetim → Rol ve Yetki Matrisi** her rolün her kayıt türündeki yetkisini, görevler ayrılığı kurallarını ve rollere göre kullanıcıları gösterir. **CSV indir** ile çalışma kâğıdınıza kanıt olarak ekleyin. Denetim izi (Yönetim → Denetim İzi) her yazma işlemini değiştirilemez biçimde tutar.

## İş sürekliliğini denetlemek

İş sürekliliği kayıtlarını okursunuz, yazamazsınız. Denetimde şunlara bakın:

- **Gözden geçirme:** Süreklilik Panosu'ndaki **Gözden geçirmesi geciken** göstergesi; BİA ve plan ekranlarındaki **Son gözden geçirme** (kim, ne zaman) ve kayıt geçmişindeki gözden geçirme notları.
- **Dört göz ve onay geçmişi:** onaylayan kişinin hazırlayan ve sahip olmadığı; iade gerekçeleri kayıt geçmişinde. BİA ve plan ekranlarındaki **Sürümler** sekmesi her onaydaki içeriği (etki matrisi, bağımlılıklar, adımlar, strateji seçenekleri) değiştirilemez görüntü olarak gösterir. Yerini yenisine bırakmış BİA geçmiş kayıt olarak durur.
- **Tatbikat programı:** Tatbikat Programları ekranında onaylı planların dönem içindeki kapsaması, tür çeşitliliği, iptal edilen tatbikatlar (gerekçesiyle) ve çağrı ağacı yanıt oranı.
- **Tatbikat ve gerçek olaylar:** kapanmış her krizde devreye alınan her plan için bir "gerçek olay" tatbikatı bulunur; hedef ve gerçekleşen kurtarma süresi, sonuç ve dersler tatbikat kaydındadır. Kriz günlüğü lider devrini, plan dışı görevleri, yeniden atamaları ve iletişimin hedef kitlesini gösterir.
- **Çevrimdışı kopya:** panodaki gösterge son kriz el kitabının tarihini verir; indirmeler kayıt geçmişinde "dışa aktarım" olarak görünür.

## Dış denetçi hesabı

Dış denetçi işaretli hesaplar (yalnızca Denetçi rolünde açılır):

- **Salt okunurdur**; hiçbir kaydı yazamaz.
- **Yalnızca atandığı denetimleri** ve bu denetimlerin bulgularını, kanıtlarını, kanıt taleplerini, çalışma kâğıtlarını ve kontrollerini (plan, kapsam eşlemesi, test ve bulgu) görür; ayrıca son denetimi kendisine atanmış sertifikaları ve standart kütüphanesini okur. Diğer denetimler, başka denetimlerin bulguları ("Kapsamdaki diğer açık bulgular" boş görünür) ve kontrol kütüphanesinin geri kalanı görünmez.
- **İzlenebilirlik** ve **Uyum Panosu** kurum kararıyla açılır (Yönetici: Politika Parametreleri → `external.compliance_view`; varsayılan kapalı). Açıkken yalnızca atandığınız denetimlerin standartları ve kapsam maddeleri, bu denetimlerde planlanan kontroller, bu denetimlerdeki test sonuçları ve bulgular görünür; kontrol hedefi, risk, doküman, yükümlülük ve istisna bilgisi gelmez. Uyum Panosu yalnızca atandığınız denetimin denetim bazlı görünümüdür; kurum geneli özet görünmez.
- Hesabın bitiş tarihi vardır; tarih geçince giriş yapılamaz.
- Rol ve yetki matrisini göremez.
