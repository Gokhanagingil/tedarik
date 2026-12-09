# Başlarken

> Kimler için: platformu ilk kez kullanan herkes. Okuma süresi: 10 dakika.

Bu platform kurumun yönetişim, risk ve uyum (GRC) işlerini tek yerde toplar: tedarikçi yönetimi, kurumsal risk yönetimi (ISO 31000), uyum ve denetim, iş sürekliliği (ISO 22301), doküman yönetimi (ISO 9001), varlıklar (CMDB), veri yönetişimi ve kişisel verilerin korunması (KVKK/GDPR). Kayıtlar birbirine bağlıdır: bir risk bir sürece, bir kontrole, bir tedarikçiye ve bir iş etki analizine aynı anda bağlanabilir.

## Giriş

1. Kurumun size verdiği adresi tarayıcıda açın.
2. **Kurumsal giriş açıksa** "Microsoft ile giriş yap" düğmesine basın; Microsoft hesabınız ve çok adımlı doğrulama (MFA) ile girersiniz. Rolünüz Entra ID'deki uygulama rolünden gelir.
3. **Yerel hesap kullanılıyorsa** kullanıcı adınızı ve yöneticinin verdiği geçici parolayı girin. İlk girişte yeni parola belirlemeniz zorunludur; geçici parola bir kez kullanılır ve sınırlı süre (varsayılan 72 saat) geçerlidir. Süresi dolduysa yöneticiden yenisini isteyin. Yeni parolanız son 5 parolanızdan biri olamaz.
4. **İki adımlı doğrulama açıksa** parolanızdan sonra **Doğrulama kodu** sorulur: telefonunuzdaki kimlik doğrulama uygulamasının gösterdiği 6 haneli kodu yazıp **Doğrula ve oturum aç** deyin. Kod 30 saniyede bir değişir ve bir kez kullanılır. Kodu 5 dakika içinde girmezseniz veya 5 kez yanlış girerseniz kullanıcı adı ve parolayla baştan başlarsınız; yanlış kodlar da giriş deneme sınırına sayılır. Telefonunuzun saati otomatik ayarlı olmalıdır.

Çok sayıda giriş denemesi girişi kısa süreliğine durdurur: aynı bilgisayardan aynı kullanıcı adıyla 5 dakikada 8 deneme, tüm bilgisayarlardan aynı kullanıcı adıyla 5 dakikada 30 deneme. Sınır 5 dakika içinde kendiliğinden kalkar; başarılı giriş sayacı sıfırlar. Parolanızı unuttuysanız yöneticiden yeni geçici parola isteyin; yönetici parolanızı göremez, yalnızca yenisini verebilir.

Hesabınızın bir bitiş tarihi olabilir (ör. dış denetçi hesapları). Tarih geçince giriş yapılamaz. Bitişe 30 gün kala (süre Yöneticinin ayarıdır) size ve Yöneticilere bir kez bildirim gider; erişimin uzaması gerekiyorsa Yöneticiye başvurun.

**Oturum süresi.** Varsayılan olarak 30 dakika hiçbir işlem yapmazsanız veya oturumu açalı 12 saat olduysa oturum kendiliğinden kapanır (süreleri Yönetici ayarlar). Kapanınca giriş ekranı "Oturumunuz ... kapandı" iletisiyle açılır; yeniden giriş yapın. Kaydedilmemiş form bilgisi kaybolabilir, uzun metinleri ara ara kaydedin.

**Parolanızı değiştirmek (yerel hesap).** Sol alttaki **Parola** düğmesine basın, mevcut parolanızı ve en az 12 karakterli yeni parolanızı yazın. Yeni parola son kullandığınız parolalardan biri olamaz. Değişiklikten sonra diğer bilgisayarlardaki oturumlarınız kapanır. Kurumsal (Microsoft) girişte parola Microsoft hesabınızdan değiştirilir; bu düğme görünmez.

**İki adımlı doğrulama (yerel hesap).** Parolanız ele geçse bile hesabınıza girilemesin diye girişte telefonunuzdaki uygulamanın kodu da sorulabilir. Kurmak için:

1. Telefonunuza bir kimlik doğrulama uygulaması kurun (ör. Microsoft Authenticator, Google Authenticator).
2. Sol alttaki **İki adım** düğmesine basın, mevcut parolanızı yazıp **Kurulumu başlat** deyin.
3. Uygulamada yeni hesap ekleyip ekrandaki QR kodunu okutun ya da dörtlü gruplar hâlindeki anahtarı elle girin. Anahtar yalnızca bu ekranda bir kez gösterilir; kimseyle paylaşmayın, ekran görüntüsünü saklamayın.
4. Uygulamanın gösterdiği 6 haneli kodu yazıp **Doğrula ve aç** deyin.

Açık olduğunda **İki adım** düğmesinde yeşil nokta görünür. Kurum politikası isteğe bağlıysa aynı sayfada mevcut parolanız ve güncel bir kodla **İki adımlı doğrulamayı kapat** diyebilirsiniz. Kurum zorunlu kıldıysa ilk girişinizde (parola değişikliğinden sonra) bu sayfa kendiliğinden açılır ve kurmadan devam edemezsiniz; kapatılamaz. Telefonunuzu kaybeder veya değiştirirseniz Yöneticiden iki adımlı doğrulamanızı sıfırlamasını isteyin; Yönetici sırrınızı göremez, yalnızca kaydı siler, siz yeniden kurarsınız. Kurumsal (Microsoft) girişte çok adımlı doğrulama Microsoft hesabınızdadır; bu düğme görünmez.

## Ekranın bölümleri

| Bölüm | Ne işe yarar |
|---|---|
| Sol menü | Modüller ve ekranlar. Başlığa tıklayarak grubu açıp kapatabilirsiniz; tercih tarayıcınızda hatırlanır. Yetkiniz olmayan ekranlar görünmez. |
| Üst çubuk | Sayfanın yeri (Genel Bakış / … ), hızlı arama ve sayfaya özel düğmeler. |
| Kırmızı bant | Herkesin bilmesi gereken acil durum (ör. süresi işleyen kişisel veri ihlali). |
| Sağ çekmece | Bir kayda tıkladığınızda ayrıntısı sağda açılır; sayfadan ayrılmadan düzenleyebilirsiniz. |
| Sol alt köşe | Adınız, rolünüz, **Parola** (yerel hesapta kendi parolanızı değiştirme), **İki adım** (yerel hesapta iki adımlı doğrulamayı kurma veya kapatma) ve **Çıkış**. |

## Her gün kullanacağınız ekranlar

- **[Genel Bakış](#/home):** risk, uyum, süreklilik, doküman, varlık ve tedarikçi alanlarının özeti. Kartlar ilgili ekranı açar.
- **[İşlerim](#/my-work):** size atanmış açık işler — kontrol görevleri (icra), riskler, faaliyetler, bulgular, onay bekleyenler, kanıt talepleri, gözden geçirmeler, anketler. Tarihi geçenler kırmızıdır. Güne buradan başlayın.
- **[GRC Takvimi](#/calendar):** denetimler, tatbikatlar, değerlendirme dönemleri, kontrol görevleri, kontrol testleri ve hedef tarihler tek takvimde.
- **[GRC Sağlık Kontrolü](#/health):** kayıtlar arasındaki eksik bağlar (kontrolsüz yüksek risk, BİA'sı olmayan ana süreç, sahibi olmayan veri tablosu gibi). Her madde nedenini ve etkilenen kayıtları gösterir. Puan, görebildiğiniz kayıtlara göre hesaplanır; Yönetici, denetçi ve yöneticiler ayrıca **Son 30 gün (kurum geneli)** eğilimini görür (her sabah tüm kayıtlar üzerinden kaydedilen günlük puan).
- **[Anketlerim](#/my-surveys):** yanıtlamanız istenen anketler.

## Haritalar

- **[Süreç Haritası](#/process-map)** (Mimari menüsü) üç sekmedir:
  - **Süreç haritası:** yönetim, ana ve destek süreçleri; bir sürece tıklayınca riskleri, kontrolleri, dokümanları, iş etki analizi ve girdi/çıktıları açılır. Kartın ilk gri etiketi sürecin ISO/IEC 20000 kategorisidir.
  - **İlişki diyagramı:** süreçler arasındaki girdi ve çıktılar soldan sağa akış olarak çizilir; müşteri, tedarikçi ve düzenleyici gibi dış taraflar en sol (dış kaynak) ve en sağ (dış hedef) sütundadır. Kutunun sol çizgisi süreç türünü (koyu: yönetim, kırmızı: ana, gri: destek), okun rengi akan şeyin türünü gösterir; alttan dönen kesikli kavisler geri beslemedir (ör. problemden olaya bilinen hata kaydı). Bir sürece tıklayınca girdileri ve çıktıları sağda listelenir ve bağlı oklar vurgulanır; oka tıklayınca iki uç arasında akanlar görünür; çift tıklama süreç kartını açar. **Odak süreç** yalnızca o süreci ve komşularını, **Kategori** bir ISO/IEC 20000 grubunu gösterir; **Ekrana sığdır** tüm diyagramı tek ekrana küçültür. Altındaki tablo aynı bağları liste olarak verir.
  - **Kategoriler (ISO/IEC 20000):** süreç kataloğu kategorilere göre gruplanır; hangi ISO/IEC 20000 alt kategorisinin bir süreçle karşılandığı ve kategorisi olmayan süreçler görünür.
- **[İlişki Haritası](#/map)**: kayıt türleri (süreç, risk, kontrol, hedef, madde, bulgu, BİA, plan, CI, tedarikçi) ve aralarındaki bağlar. Bir kutunun üzerine gelince bağlı türler vurgulanır; çift tıklama listeyi açar.

## Listeler

Menüdeki kayıt ekranlarının çoğu aynı biçimde çalışır:

- **Arama:** listenin üstündeki kutuya yazın. Klavyede `/` tuşu arama kutusuna atlar.
- **Süzgeçler:** arama kutusunun yanındaki açılır listelerle durum, önem, birim gibi alanlara göre süzün.
- **Sıralama:** sütun başlığına tıklayın.
- **Yeni kayıt:** sağ üstteki **+ Yeni …** düğmesi. Yetkiniz yoksa düğme görünmez.
- **Excel:** yönetim yetkisi olanlar listeyi Excel olarak indirebilir.
- **Kayıt ayrıntısı:** satıra tıklayın; ayrıntı sağ çekmecede veya kendi sayfasında açılır.

## Kayıt formları

- Zorunlu alanlar işaretlidir; eksik alan kaydı engeller ve ileti Türkçe olarak neyin eksik olduğunu söyler.
- **Kayıt kodları (ör. RSK-0001, BLG-2026-0007) sistem tarafından verilir** ve değiştirilemez.
- **Kişi alanları** (sahip, sorumlu, gözden geçiren, onaylayan, iş sahibi, veri yöneticisi...) bir platform kullanıcısını gösterir. Yazmaya başladığınızda etkin kullanıcılar ad ve kullanıcı adıyla önerilir; listeden seçin. Görünen adı yazarsanız (büyük/küçük harf ve Türkçe harf farkı önemli değil) tek bir kullanıcıyla eşleşiyorsa kullanıcı adına çevrilir. Ekip adı, kurum dışı kişi, devre dışı veya erişim süresi bitmiş hesap kabul edilmez; aynı görünen adda iki kişi varsa kullanıcı adını seçmeniz istenir. Kayıtta kullanıcı adı saklanır, ekranda görünen ad gösterilir; hesabı kapatılmış kişinin adının yanında "(pasif)" yazar.
- Bazı alanlar yalnızca iş akışıyla değişir (ör. onay durumu, risk sınıfı, kapanış tarihi); formda görünmez veya kilitlidir.
- **Başkası aynı anda değiştirdiyse** kaydınız diğerinin değişikliğini ezmez: "Kayıt siz düzenlerken başka biri tarafından değiştirildi" iletisi çıkar. Kaydı yeniden açıp değişikliğinizi güncel hâlin üzerine yapın.
- Kaydet düğmesine art arda basmak çift kayıt açmaz; ilk istek bitene kadar ikinci basış beklenir ve aynı sonuç döner.
- **Değiştirilemez kayıtlar** vardır: kontrol test sonuçları, risk kararları, doküman revizyonları, tamamlanmış periyodik imha, denetim izi. Bunlar düzeltilmez; yeni kayıtla güncellenir. Bu, denetimde kanıt değeri taşır.

## Hızlı arama

Sağ üstteki **Hızlı arama** düğmesi (veya `Ctrl` + `K`) ekran adlarında ve kayıtlarda arar. Kod (ör. `BLG-2026`), ad veya konu yazın; sonuçtan ilgili ekrana gidin.

## Roller

| Rol | Kısaca |
|---|---|
| Yönetici | Her şeyi okur ve yazar; kullanıcıları, entegrasyonları ve politikaları yönetir. |
| Tedarikçi Yöneticisi | Tedarikçi, sözleşme, risk, süreç, doküman, KVKK ve veri yönetişimi kayıtlarını yönetir. Denetim sonucu yazamaz. |
| Birim Kullanıcısı | Her şeyi okur; yalnızca kendi biriminin kayıtlarını açar ve günceller. |
| Denetçi | Her şeyi okur; denetim, test sonucu, bulgu ve kanıt kayıtlarını yazar. |
| Görüntüleyici | Salt okur; kısıtlı kayıtları (ör. KVKK başvuruları) göremez. |

Rolünüze göre ayrıntılı kılavuz için Yardım ekranındaki **Rol kılavuzları** bölümüne bakın. Hangi rolün hangi kayıtta ne yapabildiğini Yönetici ve Denetçi **Yönetim → Rol ve Yetki Matrisi** ekranında görür.

## Bildirimler

Size bir iş atandığında (ör. bir bulgunun veya düzeltici faaliyetin sahibi yapıldığınızda), süre yaklaştığında veya onayınız gerektiğinde e-posta ve/veya Teams iletisi gider (kurum bu kanalları açtıysa). Kendinizi sahip yaptığınızda bildirim gitmez. Her sabah açık işlerinizin özeti gelir. İletideki bağlantı doğrudan ilgili kayda götürür.

## Güvenlik ve kişisel veri

- Ortak bilgisayarda işiniz bitince **Çıkış** yapın.
- Kişisel veri gerektirmeyen alanlara kişisel veri yazmayın. Örneğin ilgili kişi başvurusunda ad yerine iç referans numarası yazın.
- Platform kaynak sistemlerdeki ham veriyi taşımaz; veri yönetişimi ekranlarında yalnızca meta veri (tablo, kolon adı, tip) ve sayılar bulunur.
- Her yazma işlemi kimin, ne zaman, neyi değiştirdiğiyle denetim izine kaydedilir.

## Sık sorulanlar

**Bir düğmeyi göremiyorum.** Rolünüz o işlemi yapmaya yetkili değildir veya kayıt sizin biriminize ait değildir. Gerekirse yöneticinize başvurun.

**"Yalnızca kendi biriminizin kayıtlarını değiştirebilirsiniz" iletisi aldım.** Birim Kullanıcısıysanız kayıt sizin biriminize ait olmalıdır: birim alanı olan kayıtta bu alan sizin biriminizdir; SLA ölçümü, performans olayı ve değerlendirmesi gibi angajmana bağlı kayıtlarda birim alanı yoktur, kapsam angajmanın **satın alan birimidir** (angajmanı yalnızca kullanan birimler bu kayıtları giremez). Birim atamanız eksikse yönetici Kullanıcılar ekranından ekler.

**Kendi hazırladığım kaydı onaylayamıyorum.** Bu bilinçli bir kuraldır (dört göz ilkesi): doküman (hazırlayan, kontrol eden ve onaylayan üç ayrı kişidir), BİA, süreklilik planı, VKED, sözlük terimi, veri talebi, politika istisnası ve denetim planını hazırlayan kişi onaylayamaz.

**Bir kaydı silmek istiyorum.** Platformda silme yoktur; kayıtlar "kullanım dışı", "iptal", "kapatıldı" gibi durumlara alınır. Böylece geçmiş ve denetim izi korunur.

**Tarih ve saat hangi saat diliminde?** Ekranda tarayıcınızın saat dilimiyle gösterilir; sunucuda UTC olarak saklanır.
