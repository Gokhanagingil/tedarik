# Sık sorulanlar ve sorun giderme

> Kimler için: herkes. Sorununuz burada yoksa yöneticinize başvurun.

## Giriş ve hesap

**Giriş yapamıyorum, "Giriş başarısız" diyor.**
Kullanıcı adınızı kontrol edin. Üst üste 8 hatalı denemeden sonra 5 dakika beklemeniz gerekir. Parolanızı unuttuysanız yöneticiden geçici parola isteyin.

**Hesabımın süresi doldu.**
Bitiş tarihi olan hesaplar (ör. dış denetçi) tarih geçince açılmaz. Yöneticiniz Kullanıcılar → Erişim süresi ekranından uzatabilir.

**Kurumsal girişte (Microsoft) "yetkiniz yok" görüyorum.**
Entra ID'de size uygulama rolü atanmamış olabilir. BT biriminden `KS.TDR.*` rollerinden birinin atanmasını isteyin.

**Şirket ağından açılmıyor, "Access Blocked" / "Web Page Blocked" sayfası çıkıyor.**
Kurumun güvenlik duvarı sınıflandırılmamış adresleri engelliyor olabilir. BT biriminden adresin izin listesine alınmasını isteyin; kurum alan adı altında bir adres kullanıldığında sorun genelde ortadan kalkar.

## Yetki

**Bir düğme veya menü görünmüyor.**
Rolünüz o işlemi yapmaya yetkili değildir. Hangi rolün ne yapabildiğini Yönetici, Denetçi ve Uyum Sorumlusu Rol ve Yetki Matrisi'nde görür.

**"Yalnızca kendi biriminizin kayıtlarını değiştirebilirsiniz."**
Birim Kullanıcısı yalnızca atandığı birimin kaydına yazar. Kayıttaki birimi kontrol edin veya yöneticiden birim ataması isteyin. SLA ölçümü, performans olayı ve değerlendirmesinde birim, angajmanın satın alan birimidir; angajmanı yalnızca kullanan birim bu kayıtları giremez.

**"Bu işlem yalnızca kullanıcı oturumuyla yapılabilir."**
İşlem bir entegrasyon anahtarıyla değil, oturum açmış bir kişiyle yapılmalıdır (onaylar, kararlar).

**Kendi kaydımı onaylayamıyorum.**
Dört göz ilkesi: hazırlayan veya öneren onaylayamaz. Başka bir yetkiliye yönlendirin.

**Platform kullanıcılarını Erişim Gözden Geçirmeleri ekranına yükleyemiyorum.**
Bu platformun kullanıcıları Yönetim → Platform Erişim Gözden Geçirmesi ekranında gözden geçirilir; Erişim Gözden Geçirmeleri diğer sistemler içindir.

**Platform erişim gözden geçirmesinde kendi hesabıma karar veremiyorum.**
Dört göz ilkesi: kendi erişiminizi başka bir Yönetici veya Denetçi gözden geçirir.

**Denetçiyim; yükümlülük ekleyemiyor, erişim gözden geçirmesi açamıyorum.**
Bunlar ikinci hat (uyum fonksiyonu) işidir ve Uyum Sorumlusu veya Yönetici yazar; iç denetimin yönetim faaliyetini üstlenmemesi için Denetçi okur ve test eder. Atandığınız erişim gözden geçirmesinde karar vermeye devam edersiniz. Kurum Denetçinin de yazmasını isterse Yönetici `roles.auditor_second_line` politikasını açar.

**Platform erişim gözden geçirmesinde "gerekçeyi yazın" uyarısı alıyorum.**
Atanan gözden geçiren siz değilsiniz; Yönetici olarak onun yerine karar veriyorsunuz. Vekâleten karar (uygun dahil) gerekçe ister ve kanıtta "Vekâleten" işaretlenir.

**Verdiğim "değiştirilsin" kararını uygulayamıyorum.**
Kararı veren ile uygulayan farklı kişi olmalıdır; başka bir Yönetici uygular (`platform_access.apply_separation`).

**İstisnayı onaylarken "Farkı kabul ederek onaylayın" uyarısı çıkıyor.**
İstisnaya bağlı riskin değerlendirilmiş düzeyi talepte beyan edilen düzeyden yüksektir. Farkı bilerek onaylıyorsanız onay penceresindeki kutuyu işaretleyin (kabul denetim izine yazılır); düzey yanlış beyan edildiyse talebi gerekçeyle reddedin.

**Günlük kontrolüm ertesi gün "testi geciken" görünüyor.**
Test durumu kontrolün test sıklığından hesaplanır; test sıklığı boşsa icra sıklığı kullanılır. Kontrol formunda **Test sıklığı (denetçi; boşsa icra sıklığı)** alanını (ör. Üç aylık) doldurun.

## Kayıtlar

**İstisnada hem kontrolü hem politikayı seçemiyorum.**
İstisna tek bir gereksinimden sapmadır. Birden çok gereksinimden sapılıyorsa her biri için ayrı istisna açın; kontrolün bağlı olduğu politika ve yükümlülükler istisna kaydında kendiliğinden görünür.

**Yüksek riskli istisnada "Risk kaydı gerekmez" seçeneği yok.**
Yüksek ve kritik istisna risk kaydıyla izlenir: mevcut riske bağlayın veya onayda risk kaydı açılsın.

**İstisnanın süresi yetmiyor.**
İstisna kaydında **Yenileme talebi** açın; yeniden onaylanır. Yenileme sayısı sınırlıdır (`exceptions.max_renewals`); sürekli ihtiyaç gereksinimin değiştirilmesini gerektirir.


**Sahip alanına ekip adını (ör. "SOC Ekibi") yazamıyorum.**
Kişi alanları bir platform kullanıcısını gösterir; hatırlatma, bildirim ve İşlerim listesi kişiye gider. Ekipten hesap veren bir kişiyi seçin. Kurum dışı bir kişiyse kayıtta açıklamaya yazın.

**"birden çok kullanıcıyla eşleşiyor" iletisi alıyorum.**
Aynı görünen adda birden fazla hesap var. Öneri listesinden kullanıcı adını seçin.

**İşlerim'de görmem gereken bir kayıt yok.**
İşlerim kayıttaki kullanıcı adınıza göre hazırlanır. Kayıt eski bir adla veya ekip adıyla yazılmışsa görünmez; Yönetici sağlık kontrolündeki "Kişi alanında platform kullanıcısı olmayan değer" maddesinden düzeltir.

**Kaydı nasıl silerim?**
Silme yoktur. Durumu "iptal", "kullanım dışı", "kapatıldı" veya "geçersiz" yapın; geçmiş ve denetim izi korunur.

**Kodu değiştirmek istiyorum.**
Kayıt kodları sistemce verilir ve değişmez. Kaynak sistemdeki numarayı kaydın açıklamasına veya varsa referans alanına yazın.

**Yanlış bir test sonucu / değerlendirme girdim.**
Bu kayıtlar değiştirilemez. Doğru değerle yeni bir sonuç veya değerlendirme girin; açıklamada düzeltme olduğunu belirtin. Eski kayıt iz olarak kalır.

**DÖF'te "Başla" / "Doğrulamaya gönder" düğmesi görünmüyor.**
Düzeltici faaliyeti yalnızca sahibi, Yönetici veya Denetçi başlatır ve doğrulamaya gönderir. Sahibi siz değilseniz faaliyet ekranı sahibin adını gösterir; sahibin değişmesi gerekiyorsa Denetçiye veya Yöneticiye başvurun. Sahipseniz düğmeler rolünüzden ve biriminizden bağımsız görünür.

**Denetimi tamamlarken "test edilmeme gerekçesi" isteniyor.**
Planda olup bu denetimde sonucu girilmemiş kontroller var. Ya bu kontrolleri test edin ya da neden test edilmediğini (en az 20 karakter) yazın; gerekçe raporda "Kapsam sınırlaması" olarak görünür. Gereksinim `audit.untested_requires_reason` politikasıyla kapatılabilir.

**Kanıt talebim "iptal edildi" görünüyor, teslim edemiyorum.**
Talebin ait olduğu denetim tamamlanmış, kapanmış veya iptal edilmiş; yanıt bekleyen talepler bu durumda kendiliğinden iptal olur ve hatırlatma da durur. Kanıtı kanıt kütüphanesine yine yükleyebilirsiniz; yeni bir denetim açılınca talep orada yeniden istenir.

**Kabul edilmiş kanıta yeni sürüm yükledim; denetim raporu hâlâ eski sürümü gösteriyor.**
Doğru davranış: denetçi kabul ettiği sürümü ve özetini talepte dondurur. Yeni sürüm kanıt kaydında güncel sürüm olur ama tamamlanmış denetimin kabulünü değiştirmez.

**Kapalı bulguyu yeniden açtım; eski kapanış notu nereye gitti?**
Yeniden açma kapanış notunu ve DÖF'süz kapanış gerekçesini bulgu kaydından temizler; ikisi de bulgu ekranındaki **Kapanış geçmişi** bölümünde değiştirilemez kayıt olarak durur. Yeniden açma gerekçesi ayrı alanda saklanır.

**Yanlış bir SLA ölçümü girdim / kaynak sistem değeri sonradan düzeldi.**
Ölçüm kartında **Düzelt** düğmesine basın; yeni değeri ve gerekçeyi (en az 20 karakter) yazın. "Karşılandı" yeniden hesaplanır, eski değer ve gerekçe değişmez düzeltme satırı olarak kalır.

**Anket kampanyası kendiliğinden kapandı.**
Kapanış tarihi geçen açık kampanya ertesi sabah kapanır ve sahibine bildirilir. Sürmesi gerekiyordu ise yeni kampanya açın; gelecekte tarih geçmeden kampanya **Ayarlar**'ından kapanış tarihini uzatın.

**Anket sonucunda tedarikçi için risk sinyali çıkmıyor.**
Sinyal için tedarikçi başına en az `survey.signal_min_responses` (varsayılan 3) yanıt gerekir; sonuç ekranında bu sayının altında kalan tedarikçi sayısı yazar. Tek tük yanıt riske dönüşmez.

**Şablonu kullanımdan kaldırdım; taslak kampanyamı başlatamıyorum.**
Kaldırılan şablonla taslak kampanya başlatılmaz. Kampanyanın **Ayarlar**'ında şablonun yeni sürümünü seçin. Açık kampanyalar etkilenmez.

**Önlemlerim güçlü ama artık risk sıfıra inmiyor.**
Önlemlerin toplam katkısı en çok %80 sayılır (Yönetici `risk.max_mitigation_pct` ile değiştirir). Artık risk yalnızca önlem beyanıyla sıfırlanamaz; riski ortadan kaldıran bir değişiklik olduysa olasılık veya etkiyi düşürün ya da riski kapatın.

**Değerlendirmede bir önlemin katkısı "sayılmadı" görünüyor.**
Önlemin dayandığı kontrol pasif ya da son testi başarısız. Kontrolü düzeltip yeniden test edin, sonra yeniden değerlendirin; o zamana kadar önlemi kontrole bağlamadan beyan olarak girmek artık riski olduğundan düşük gösterir.

**İştah beyanını değiştirdim, risklerin eşiği değişmedi.**
Beyan değişikliği mevcut risklere kendiliğinden yansımaz. İştah beyanı kaydında **Risklere uygula** ile farklı eşikli riskleri görün ve seçtiklerinize uygulayın. Kabul edilmiş risk yeniden açılmadan değişmez.

**Döviz cinsinden kayıp girerken "kuru girin" iletisi alıyorum.**
Döviz cinsinden kayıpta olay tarihindeki kur (1 birim kaç TL) zorunludur; toplamlar TL karşılığıyla yapılır.

**Öz değerlendirme kaleminde "Bulgu aç" düğmesi yok.**
Bu kalemden bulgu zaten açılmış; kalemde bulgunun kodu görünür, tıklayınca bulgu açılır. Her kalemden bir bulgu açılır.

**Dosya yükleyemiyorum.**
En büyük dosya 12 MB'tır. Kabul edilen türler: PDF, Word, Excel, PowerPoint, resim (PNG, JPG, WEBP), metin, CSV, JSON, XML, e-posta (.eml) ve ZIP. Uzantısı içeriğiyle uyuşmayan dosya reddedilir. Büyük belgeleri PDF olarak küçültün veya ZIP'leyin.

**"Zorunlu alan eksik" iletisi aldım.**
İletide eksik alanların adı yazar. Bazı alanlar duruma göre zorunlu olur (ör. yüksek önemli bulguda hedef tarih, kısmen uyumlu değerlendirmede açıklama).

**Bir standart maddesinin hangi kontrol, kontrol hedefi ve riskle bağlı olduğunu toplu nasıl görürüm?**
[İzlenebilirlik](#/trace) ekranı (Uyum menüsü) standardın her maddesi için zinciri tek satırda gösterir ve boşlukları işaretler. Excel veya CSV olarak da indirilebilir.

**Bir firma hem tedarikçimiz hem müşterimiz; iki kez mi kaydetmeliyim?**
Hayır. Firmayı bir kez kaydedin ve Firma 360 → İlişkiler → **+ İlişki ekle** ile ikinci ilişkiyi ekleyin. Aynı adla (vergi numarası olmadan) ikinci firma açılmaz; ileti var olan firmanın kodunu gösterir. Yine de iki kayıt açıldıysa Yönetici Firma 360 → **Birleştir** ile ikisini tek kayıtta toplar.

**Tedarikçinin durumunu neden Düzenle formunda değiştiremiyorum?**
Durum değişikliği gerekçe, onay ve ön koşul kurallarına bağlıdır. Firma 360 → **Durumu değiştir** penceresini kullanın; pencere izin verilen durumları ve eksik ön koşulları gösterir.

**Müşteri firmasına angajman açamıyorum.**
Angajman, firmadan ürün veya hizmet aldığınızı gösterir; yalnızca tedarikçi ilişkisi olan firmada açılır. Firmaya tedarikçi ilişkisi ekleyin veya hizmeti müşteriye sunduğunuz angajmanda faydalanan olarak Müşteri, **Müşteri şirket** alanında da Şirketler ekranındaki müşteri kaydını seçin.

**Neden bazı firma kodları TED-, bazıları FRM- ile başlıyor?**
Firma modeline geçişten önce açılan tedarikçiler TED- kodlarını korur (dış sistemlerde kullanılıyor olabilir); sonra açılan firmalar FRM- alır. İkisi de aynı türden kayıttır.

**İki madde arasında hangi ilişki türünü seçmeliyim?**
Madde ekranında **Türler rehberi** düğmesine basın. Emin değilseniz **Kesişir** seçin. **İlgili** türü bulgu etkisini ve entegre denetim gruplamasını etkilemez.

**BİA veya planda "Sonraki gözden geçirme" tarihini değiştiremiyorum.**
Tarihi sistem yazar: onayda ve **Gözden geçirildi** işleminde gözden geçirme aralığı (Yönetim → Politikalar, `bcm.review_months`) eklenerek hesaplanır. Kayıt hâlâ geçerliyse **Gözden geçirildi** deyip not yazın; içerik değişecekse **Revizyona al**.

**Onaya gönderdiğim BİA'yı veya planı düzeltemiyorum.**
Onaydaki kayıt kilitlidir. Onaylayıcıdan (Yönetici veya Tedarikçi Yöneticisi) **İade et** ile gerekçe yazarak taslağa geri göndermesini isteyin; iade gerekçesi kaydın Özet sekmesinde görünür.

**BİA'daki bir bağımlılığı yanlış ekledim, silemiyorum.**
Bağlar silinmez: satırdaki **Kaldır** ile "Kaldırıldı" olur, **Kaldırılanlar** listesinden **Geri al** ile döner. BİA onaylıysa önce **Revizyona al**.

**Yürürlükten kalkmış planı düzenleyemiyorum.**
Kalkmış plan geçmiş kaydıdır ve kilitlidir. Planı yeniden kullanmak istiyorsanız yeni bir plan açın veya onaylı sürümden revizyon alın.

**Kriz görevinde sorumlu benim ama "Başladım" düğmesi yok.**
Görevi ilerletmek için en az Yazma seviyesinde bir rol gerekir. Görüntüleyici iseniz kriz liderine veya kriz ekibine bildirin.

**Kapanmış krizin günlüğüne not ekleyemiyorum.**
Kapanmış krizin günlüğü değişmez. Olay sonrası değerlendirmeyi krizin **Olay sonrası** bölümündeki gerçek olay tatbikatı kayıtlarında sürdürün.

**Yayımlanmış dokümanda "Yeni revizyon başlat" düğmesini göremiyorum.**
Yeni revizyonu doküman sahibi veya yönetim seviyesi (Tedarikçi Yöneticisi, Yönetici) başlatır. Değişiklik önerinizi doküman sahibine iletin; sahip dışında biri başlatırsa sahibe bildirim gider.

**Okundu beyanı verdiğim gizli dokümanı artık açamıyorum.**
Beyan yoluyla verilen erişim yalnızca kampanya açıkken ve kampanyanın revizyonu yürürlükteyken geçerlidir. Beyanınız kayıtlıdır; dokümana yeniden erişmek için doküman kartında yazan kişiye (süreç sahibi) başvurun.

**Süreç girdi/çıktısını yeniden eklerken "pasif bir kayıtta tanımlı" iletisi alıyorum.**
Aynı bağ daha önce tanımlanıp pasifleştirilmiş. İletideki kodla kaydı açın ve **Aktif** işaretini yeniden verin; geçmişi aynı kayıtta sürer.

**ServiceNow'da emekliye ayrılan sunucu CMDB'de hâlâ çalışıyor görünüyor.**
Artımlı senkron kaldırılan CI'ları görmez. Gece görevi en geç `cmdb.full_sync_days` (varsayılan 7) günde bir tam senkron yapar ve görünmeyen CI'ları **eski** işaretler. Beklemek istemiyorsanız Yönetici CMDB Panosu'nda **Tam senkron** der.

## Aktarım

**Excel'den yüklediğim değer kaydı değiştirmedi.**
Aktarım var olan kayıtta yalnızca boş alanları doldurur; platformda girilmiş değeri korur. Değiştirmek için kaydı ekrandan düzenleyin.

**İçe aktarımda bazı satırlar hata verdi.**
**Dene (kayıt yazmaz)** sonucundaki satır numarası ve iletiyi okuyun; düzeltip yeniden deneyin. Hatalı satırlar yazılmaz, doğru satırlar uygulanır.

**Bağ sütununa kayıt numarası yazdım, "kayıt bulunamadı" dedi.**
Düz sayı kayıt numarası sayılmaz. Kaydın kodunu veya adını yazın; numarayla bağlamak için `#12` biçimini kullanın.

## Yönetim

**Erişim gözden geçirmesinde "değişiklik görünmüyor" uyarısı aldım.**
"Değiştirilsin" kararını işaretlemeden önce hesabın rolünü, birimini, dış denetçi işaretini veya erişim sonunu Kullanıcılar ekranında değiştirin. Değişikliği Entra ID'de yaptıysanız **Değişiklik platform dışında yapıldı** kutusunu işaretleyin; kalem doğrulanmamış olarak kaydedilir.

**Politika parametresinin kodunu değiştiremiyorum.**
Kod modüllerin parametreyi okuduğu addır; yalnızca değer değiştirilir.

**Tedarikçiye yeni angajman açamıyorum.**
Tedarikçi durumu Çıkış sürecinde veya Sona erdi ise yeni angajman açılmaz. Durumu doğrulayın; kurum kararı farklıysa Yönetici `engagement.supplier_statuses` parametresini değiştirir.

## Bildirimler

**E-posta gelmiyor.**
Kullanıcı kaydınızda e-posta adresi olmalı ve kurum e-posta bağlantısını açmış olmalıdır. İletiler 10 dakikada bir gönderilir.

## Veri yönetişimi

**"Veri kümesi" ile "tablo" aynı şey mi?**
Evet. Katalogdaki her tablo, görünüm veya rapor bir veri kümesidir; sahiplik ve sözlük bağı bu düzeyde atanır. Rollerin açıklaması [Sahiplik Matrisi](#/stewardship) ekranının üstündedir.

**Toplayıcı "toplu kaldırma eşiği" hatası veriyor.**
Gönderim kaynağın tablolarının veya gönderilen tabloların kolonlarının büyük kısmını kaldırılmış gösteriyor; çoğunlukla toplayıcı hesabının yetkisi veya kapsam ayarı değişmiştir. Değişiklik gerçekse toplayıcı kaydında eşiği geçici olarak yükseltin.

**Elle içe aktarımda "Toplu kaldırma uyarısı" çıkıyor.**
Dosya kaynaktaki nesnelerin çoğunu kaldırılmış gösteriyor. Dökümü tam yetkili bir hesapla yeniden alın; döküm gerçekten tamsa ön izlemedeki onay kutusunu işaretleyip içe aktarın.

**Katalogda "+ Yeni" ile tablo veya kolon ekleyemiyorum.**
Tablo ve kolonlar yalnızca içe aktarımla veya toplayıcıyla oluşur (K-058). Kaynağın kataloğunu içe aktarın; iş adı ve açıklamayı sonra ekranda girin.

**Kritiklik seviyesinde CDE kutusu "Düzenle" formunda yok.**
Seviyede kullanımda terim varsa CDE işareti, kalite kuralı zorunluluğu ve gözden geçirme sıklığı **Değişiklik öner** ile onaya gider; başka bir yönetici onaylar.

**Kalite sonucunda "örnekleme" yazıyor.**
Toplayıcı okuma sınırına ulaştı; sonuç okunan değerler üzerindendir. Oran iletide yazar. Tamamını denetlemek için kuralın `max_rows` parametresini artırın veya kuralı SQL ile ölçülen bir türe çevirin.

**Toplayıcı anahtarını kaybettim.**
Anahtar bir kez gösterilir ve platformda saklanmaz. Toplayıcı ekranında **Anahtarı yenile** ile yenisini alın; eskisi geçersiz olur.

**Kalite kuralı "çalışmadı" görünüyor.**
Toplayıcı kuralı çalıştıramamıştır (tablo adı değişmiş, yetki yok). Kural ekranındaki ileti nedeni yazar. Toplayıcı yoksa SQL'i kaynakta çalıştırıp sonucu elle girin.

**Terimin kritikliğini değiştiremiyorum, "Kritik veri öğesi" kutusu yok.**
CDE işareti kritiklik seviyesinden gelir. Terim formunda **Kritiklik** alanını seçin; onaylı terimde bu bir değişiklik önerisidir ve onaydan sonra geçerli olur.

**Kod tablosundaki her değeri bir terime nasıl bağlarım?**
Tablo ekranında **Kayıt düzeyi terimler → Kod tablosu eşle**. Kod kolonunu seçip satır satır `değer;terim` yazın, ön izlemeyi kontrol edip uygulayın.

**"Sözlükle ilişkili veri kümeleri" göstergesi düşük görünüyor.**
Yalnızca **onaylı** terimlere bağlar sayılır. Taslak veya onay bekleyen terimleri onaylatın; satıra tıklayınca bağlanmamış veri kümeleri listelenir.

## Kişisel veri

**İlgili kişi başvurusuna ad yazmalı mıyım?**
Hayır. Veri en aza indirme ilkesi gereği iç referans (ör. müşteri numarası) yazın.

**İhlal kaydında karar verdim, yanlışmış.**
Bildirim kararı geri alınamaz. Gerekçe ve önlem alanlarına durumu yazın; gerekiyorsa Kurula ek bildirim yapın ve tarihini girin.

**Başvuruyu kaydederken "alanında kişisel veri var" iletisi alıyorum.**
Başvuru içeriği, kişi referansı veya yanıt özetinde T.C. kimlik numarası, IBAN, kart numarası, e-posta ya da telefon numarası var. Bu bilgileri silin; kişiyi başvuru veya müşteri numarasıyla belirtin. İletide değer tekrarlanmaz, yalnızca türü yazılır.

**Özel nitelikli kategori önerisini reddedemiyorum.**
Özel nitelikli veri olasılığı gerekçesiz kapanmaz. Neden bu kolonun o kategoride veri taşımadığını en az 5 karakterle yazın (ör. "Kolon rapor numarası tutuyor").

**Kategoriyi kaldırdım ama kolon hâlâ "Çok gizli".**
Kişisel veri işareti kategori kümesinden hesaplanır. Gizlilik sınıfı ise kendiliğinden düşmez, çünkü koruma düzeyini düşürmek veri sahibinin kararıdır. Gerekiyorsa kolonu **Düzenle** ile daha düşük bir sınıfa alın.

**Faaliyeti yanlışlıkla kullanımdan kaldırdım; yeniden etkinleştiremiyorum.**
Kullanımdan kaldırma geri alınmaz; envanter geçmişi bozulmasın diye kalkmış faaliyet yeniden açılmaz. Aynı bilgilerle yeni bir faaliyet açın ve veri varlıklarını ona bağlayın.

**Faaliyeti etkinleştirince "İşleme yapılmamalı kararı verdi" iletisi alıyorum.**
Faaliyetin en son onaylanan VKED'si işlemeye karşı karar vermiş. Önlemleri ekleyip yeni bir VKED hazırlayın ve onaylatın; karar yeni VKED'den okunur.

**Veri talebinde "faaliyet tabloyu kapsamıyor" diyor.**
Talep yalnızca seçilen işleme amacının kapsadığı veriye açılır. Faaliyet ekranında **+ Tablo bağla** (veya **+ Kolon bağla**) ile tabloyu faaliyete bağlayın ya da tabloyu kapsayan başka bir etkin faaliyet seçin.

**İmhada "Yapılamadı" seçince not zorunlu oldu ve tamamlayınca DÖF açıldı.**
Yapılamayan imha nedeniyle kaydedilir ve takipsiz kalmaz. Her "Yapılamadı" kalem için bir bulgu ve DÖF açılır; DÖF kodu kalemin yanında görünür. Engel kalkınca imhayı yapın ve tutanağı bir sonraki periyodik imha kaydına ekleyin.

**Boşluk analizinde "Uyumlu" girdiğim madde "Uyumsuz" görünüyor.**
Platform göstergesi o maddede yüksek önemli açık ya da başarısız kontrol buluyor. Beyan göstergeyle çeliştiği için madde Uyumsuz sayılır ve "Yeniden değerlendirilmeli" işareti çıkar. Göstergedeki açığı giderin veya değerlendirmeyi güncelleyin.

**Yapay zekâ sistemini "Pilot" aşamasına alamıyorum.**
Sistem yasaklı uygulama olarak sınıflanmış (Tüzük md. 5). Sınıflandırma yanlışsa sihirbazı yeniden çalıştırın; doğruysa sistem kullanılamaz.
