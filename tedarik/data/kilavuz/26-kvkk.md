# Kişisel veri (KVKK ve GDPR)

> Menü: Kişisel veri (KVKK). Kimler için: veri koruma sorumlusu, uyum ekibi, veri sahipleri, işleme faaliyeti sahipleri.

Bu bölüm 6698 sayılı KVKK ve (AB'de faaliyet varsa) GDPR yükümlülüklerini, veri kataloğuna bağlı olarak yürütür: kişisel veri nerede, hangi amaç ve hukuki sebeple işleniyor, ne kadar saklanıyor, kime aktarılıyor.

## KVKK Panosu

**[KVKK Panosu](#/privacy)**: kişisel veri içeren kolon ve tablolar, işleme faaliyetlerinin açıkları, periyodik imha durumu, kurulu KVKK ve GDPR için **uyum skoru** kartları (karta tıklayınca boşluk analizi açılır), süreli işler (periyodik imha, onay bekleyen VKED, ilgili kişi başvuruları, kişisel veri talepleri ve **Erişim süresi doldu · geri alın** etiketiyle bitişi gelmiş erişimler). İhlallerin süresi panoda değil, üstteki **KVKK İHLALİ** bandında ve ihlal kaydında izlenir. Üst düğmeler: **Keşfi çalıştır**, **VERBİS envanteri (Excel)**, **KVKK / GDPR boşluk analizi**, **+ İşleme faaliyeti**.

## 1. Kişisel veriyi bulmak (keşif)

1. **[Kişisel Veri Keşfi](#/discovery)** → **Keşfi çalıştır**: kolon adı, açıklama ve sözlük terimlerinden öneri üretilir (ör. `TCKN` → Kimlik, `CEP_TELEFONU` → İletişim, `SAGLIK_RAPORU` → Sağlık Bilgileri).
   - Katalog içe aktarımı veya toplayıcı gönderimi bitince keşif o kaynakta **kendiliğinden** de çalışır ve yalnızca öneri üretir; karar yine sizindir. Bu davranış Politika Parametreleri'ndeki `privacy.discovery_on_import` ile kapatılabilir.
2. Öneriyi **Kabul et** veya **Reddet**. Kabul edilen kategori kolona işlenir ve kolonun gizlilik sınıfı en az **Gizli** (özel nitelikli veride **Çok gizli**) olur.
   - **Özel nitelikli** kategori önerisi (sağlık, biyometrik, ceza mahkûmiyeti…) yalnızca **ret gerekçesiyle** (en az 5 karakter) reddedilir; ekran gerekçeyi sorar. Toplu retle birlikte seçilen özel nitelikli öneriler için de gerekçe istenir; gerekçe yazmadan toplu ret yapılırsa bu öneriler atlanır. Diğer önerilerde gerekçe isteğe bağlıdır (boşsa "Kişisel veri değil" yazılır).
   - Kolon panelindeki **Düzenle** ile kategori kümesini değiştirdiğinizde **kişisel veri işareti kümeden hesaplanır**: özel nitelikli kategori varsa "Özel nitelikli", başka kategori varsa "Kişisel veri", küme boşsa "Yok". İşaret düştüğünde **gizlilik sınıfı kendiliğinden düşmez**; ekran "sınıf … olarak kaldı" der, gerekiyorsa sınıfı kolondan siz düşürürsünüz.
3. **Örnek veriyle doğrulama** (tablo ekranında): örnek değerler bilgisayarınızda veya toplayıcıda kontrol edilir (T.C. kimlik, IBAN, kart, e-posta, telefon, IPv4, IPv6, pasaport numarası, araç plakası); platforma **yalnızca sayılar** gider, değerler gitmez.
   - **Sınır:** sağlık, din, biyometrik gibi özel nitelikli veri değerin biçiminden anlaşılmaz; kolon adı, açıklama ve sözlük terimleriyle (keşif) bulunur. Pasaport ve plaka biçimi ürün veya sipariş koduyla çakışabilir; öneriyi kabul etmeden önce kolonu kontrol edin.

Anahtar kelime sözlüğü Yönetim → Kişisel Veri Kategorileri'ndedir.

## 2. İşleme envanteri (VERBİS)

**İşleme Faaliyetleri → + Yeni**: amaç, hukuki sebep (KVKK md. 5; özel nitelikli veride md. 6), kategoriler, ilgili kişi grupları, alıcılar, yurt dışı aktarım (ülke ve mekanizma: yeterlilik, standart sözleşme, BCR…), saklama kuralı, teknik ve idari tedbirler, aydınlatma metni (doküman).

**Faaliyetin durumu tek yönde ilerler:** Taslak → **Etkinleştir** → Etkin → **Kullanımdan kaldır** → Kullanımdan kalktı.
- Etkinleştirmek için hukuki sebep seçilmiş olmalıdır; etkin faaliyette hukuki sebep boşaltılamaz.
- Etkin faaliyet taslağa dönmez; değişikliği etkin faaliyette yapın.
- Kullanımdan kaldırma **geri alınmaz** (ekran onay ister). Aynı işleme yeniden başlarsa yeni faaliyet açın. Geçmişte sona ermiş bir faaliyeti envantere aktarırken doğrudan "Kullanımdan kalktı" durumunda açabilirsiniz.

Faaliyet ekranında:

- **+ Tablo bağla / + Kolon bağla:** faaliyetin işlediği veri varlıkları.
- **Veri işleyenleri düzenle:** tedarikçiler ve rolleri (veri işleyen, ortak veri sorumlusu, alıcı), DPA imzalı mı ve DPA hükmünü içeren **sözleşme** (tedarikçinin sözleşme kayıtlarından). Bağlı sözleşmenin süresi dolar veya sözleşme sona ererse DPA yok sayılır ve açık çıkar; DPA işaretli ama sözleşme seçilmemişse düşük önemli açık görünür. Aynı tanım Firma 360 ve boşluk analizi göstergesinde de kullanılır.
- **Açıklar listesi:** hukuki sebep yok, saklama süresi yok, aydınlatma metni yok veya bağlı doküman **yayımlanmamış**, veri işleyenle DPA yok, aktarım mekanizması yok, standart sözleşme Kurula 5 iş günü içinde bildirilmemiş, VKED gerekli ama onaylı değil… İş günü hesabı hafta sonunu ve Politika Parametreleri'ndeki `privacy.holidays` listesine (YYYY-AA-GG) yazılan resmî tatilleri atlar; son gün faaliyet ekranında da görünür. Bağlı kolonlarda envanterde olmayan kategori görünürse **Eksik kategorileri envantere ekle**.
- **VKED başlat:** özel nitelikli veri, profilleme, büyük ölçek, yeni teknoloji veya yurt dışı aktarımda gerekir. Yurt dışı aktarımda yalnızca **yeterlilik kararına** dayanan aktarım VKED gerektirmez; standart sözleşme, bağlayıcı şirket kuralları, taahhütname, istisna veya mekanizmasız aktarımın tümü VKED ister (K-061).
- **VKED onayı (dört göz):** VKED hazırlanır, **Onaya gönder** ile onaya sunulur ve başka bir kişi **Onayla** veya **Reddet** der. Hazırlayan, **son düzenleyen** ve **onaya gönderen** onaylayamaz; üçü de VKED panelinde görünür. Onaylı VKED değiştirilemez.
- **VKED'nin geçerliliği:** onayda **Sonraki gözden geçirme** tarihi (varsayılan 12 ay, `privacy.dpia_review_months`) yazılır ve faaliyetin o anki durumu saklanır. Sonradan yeni veri kategorisi, özel nitelikli veri, yurt dışı aktarım, profilleme, büyük ölçek veya yeni teknoloji eklenirse ya da tarih geçerse faaliyette yeniden değerlendirme açığı çıkar; yeni VKED hazırlayın. Artık riski **Yüksek** veya **Kritik** olan VKED onaylanınca Risk Kaydı'nda bir risk açılır; VKED panelinde **Artık risk kaydı** bağlantısı görünür (düzeyler ve olasılık–etki `privacy.dpia_residual_risk`).
- **"İşleme yapılmamalı" kararı bağlar:** faaliyetin kararı en son onaylanan VKED'den okunur.
  - Bu karar onaylandıysa faaliyet **etkinleştirilemez** ve açıklarda yüksek önemli "VKED 'İşleme yapılmamalı' kararı verdi" görünür.
  - Faaliyet zaten etkinse kendiliğinden kalkmaz. Faaliyet sahibine ve VKED'yi hazırlayana bildirim gider. İşlemeyi durdurup faaliyeti kullanımdan kaldırın veya önlemlerle yeni bir VKED hazırlayıp onaylatın.

**Gözden geçirme tarihi:** faaliyet sahibine tarih yaklaşınca (30 gün kala) ve geçince hatırlatma gider; faaliyet sahibin İşlerim ekranında **Gözden geçirme zamanı gelen işleme faaliyetlerim** altında görünür. Gözden geçirdikten sonra yeni tarihi girin.

**VERBİS envanteri (Excel)** ile envanteri dışa aktarın; dışa aktarım denetim izine yazılır.

## 3. Saklama ve imha

- **Saklama ve İmha Kuralları:** süre, başlangıç olayı (ör. "sözleşme sonu"), imha yöntemi (silme, yok etme, anonimleştirme), dayanak. Kuralları tablolara ve faaliyetlere bağlayın.
  - **Etkin saklama kuralı** kaydın kendisine bağlı ve **etkin** kuraldır. Pasif kural bağlı olsa da "saklama süresi yok" sayılır; tablonun riski, boşluk analizi göstergesi, periyodik imha kapsamı ve imha durumu bu tek tanımı kullanır. Faaliyete bağlı kural, faaliyetin tablolarına kendiliğinden geçmez: tabloya ayrıca bağlayın.
  Süre pozitif bir tamsayıdır (en çok 100 yıl, 1200 ay veya 36500 gün).
- **Periyodik İmha** (en çok 6 ayda bir): **+ Yeni** → **Kapsamı oluştur** (etkin saklama kuralı olan tablolar kalem olur) → her kalemde sonuç ve kayıt sayısı → **Tamamla**. Tamamlanan kayıt değiştirilemez ve en az 3 yıl saklanır.
  - Aralık Politika Parametreleri'ndeki `privacy.disposal_interval_months` değeridir; 1–6 ay arasında olmalıdır (yönetmelik üst sınırı 6 ay).
  - **"Yapılamadı"** sonucu nedeniyle (en az 10 karakter) kaydedilir.
  - **Tamamla** dediğinizde her "Yapılamadı" kalem için yüksek önemli bir **bulgu** ve ona bağlı **düzeltici faaliyet (DÖF)** açılır. Bulgu, KVKK metni kuruluysa md. 7'ye bağlanır. DÖF'ün sorumlusu imha kaydının sorumlusudur; hedef tarihi `privacy.disposal_failed_action_days` gün sonrasıdır (varsayılan 30). DÖF kodu kalemin Not sütununda bağlantı olarak görünür.
  - **Dört göz:** kaydın sorumlusu ve kalem sonuçlarını giren kişi kaydı tamamlayamaz; başka bir veri koruma yetkilisi (Tedarikçi Yöneticisi veya Yönetici) **Tamamla** der. Tamamla penceresi engelleri önceden gösterir. Kurum Politika Parametreleri'ndeki `privacy.disposal_completion_control` ile bunun yerine veya yanında imha tutanağını kanıt olarak zorunlu kılabilir (`evidence`, `both`) ya da denetimi kapatabilir (`none`).
  - **İptal et:** yanlış açılan veya gereksiz kalan açık kayıt en az 10 karakterlik gerekçeyle iptal edilir. İptal edilen kayıt değiştirilemez ve periyodik imha takvimini karşılamaz; dönem için yeni kayıt açın.

## 4. Veri talepleri

**Veri Talepleri → + Yeni**: erişim, veri çıkarma, maskeleme, anonimleştirme veya takma adlandırma; tablo, istenen kolonlar, amaç ve (kişisel veride zorunlu) işleme faaliyeti. Silme ve düzeltme talepleri ilgili kişi başvurusundan açılır (bkz. 5).

- Seçilen işleme faaliyeti **Etkin** olmalı ve tabloyu **kapsamalıdır**: tablo veya kolonlarından biri faaliyete bağlı olmalıdır. Kapsamıyorsa faaliyet ekranında **+ Tablo bağla** ile bağlayın ya da kapsayan faaliyeti seçin.
- **Erişim** ve **veri çıkarma** talebinde bitiş tarihi zorunludur ve geçmiş olamaz; veri çıkarmada bu, kopyanın silineceği tarihtir. Zorunlu türler `privacy.request_end_kinds` parametresindedir.
- Bu kurallar talep açılırken, onay beklerken yapılan her değişiklikte ve **onay anında** yeniden denetlenir. Faaliyet bu arada kullanımdan kalkmışsa veya süre geçmişse onay verilmez.

- Onayı **veri sahibi** verir: **Onayla** veya **Reddet**. **Talep eden onaylayamaz.**
- Teknik sorumlu uyguladıktan sonra **Uygulandı** der, **Uygulama yöntemi**ni seçer ve notu yazar. Listede yalnızca talep türü için yeterli sayılan yöntemler çıkar (ör. anonimleştirmede toplulaştırma, genelleştirme, baskılama veya gürültü ekleme; maskeleme yetmez). Liste `privacy.request_methods` parametresindedir.
- **Bitiş:** bitişten 3 gün önce ve bitişte teknik sorumluya ve talep edene hatırlatma gider; talep teknik sorumlunun İşlerim ekranında **Erişimini geri almam gereken veri talepleri** altında görünür. Erişimi kaynakta kaldırınca (veya kopya silinince) teknik sorumlu **Erişim geri alındı** der ve nasıl kaldırıldığını yazar. Bitişi geçmiş ama geri alınmamış erişim Sağlık Kontrolü'nde yüksek önemli madde olur.
- Onay, ret, uygulama ve iptal en az **Birim Kullanıcısı** rolü ister: veri sahibi veya teknik sorumlu olarak adı yazılı olsa da Görüntüleyici ve Denetçi karar veremez; bu işler onların İşlerim ekranına da düşmez.

## 5. İlgili kişi başvuruları (md. 11)

1. **İlgili Kişi Başvuruları → + Yeni**: başvuru tarihi, kanal, tür (bilgi, erişim, düzeltme, silme, itiraz…), **ad yerine iç referans** (ör. CRM-48213), sorumlu.
   - **Başvuru içeriği**, **kişi referansı** ve **yanıt özeti** alanlarına T.C. kimlik numarası, IBAN, kart numarası, e-posta veya telefon yazılamaz; kayıt "… alanında kişisel veri var" iletisiyle reddedilir (veri en aza indirme, KVKK md. 4). Kişiyi başvuru veya dosya numarasıyla belirtin.
   - Denetlenen türler Politika Parametreleri'ndeki `privacy.subject_text_checks` ile düzenlenir (IPv4, IPv6, pasaport ve plaka da eklenebilir); boş liste denetimi kapatır.
2. Son tarih başvuru tarihinden itibaren **30 gün** olarak sistemce atanır. Kalan süre listede ve İşlerim'de görünür. Başvuru tarihi son günü belirlediği için sonradan **Düzenle** ile değiştirilirse **Tarih değişikliği gerekçesi** (en az 10 karakter) zorunludur; gerekçe kayıtta saklanır.
3. Başvuruda incelenen veri varlıklarını bağlayın; platform kişinin verisinin hangi tablolarda olabileceğini önerir.
   - **Silme veya düzeltme** başvurusunda tablolar seçildikten sonra **Tablo görevlerini aç** deyin: her tablo için başvuruya bağlı bir veri talebi açılır ve verinin sahibine bildirilir. Sahip onaylar (kanuni saklama yükümlülüğü varsa gerekçeyle reddeder), teknik sorumlu silme, yok etme, anonimleştirme veya düzeltme yöntemiyle uygular. Görevler başvuru ekranında listelenir.
4. Yanıtlarken yanıt tarihi ve yanıt özeti zorunludur. **Erişim, silme ve düzeltme** başvurusu **Yanıtlandı** olarak kapatılırken ayrıca **kimlik doğrulandı** işareti zorunludur; kişiye veri vermeyen veya veriyi değiştirmeyen türlerde (ör. bilgi, itiraz) ve **Reddedildi** kapanışında aranmaz. Silme ve düzeltme başvurusu, incelenen her tablonun görevi uygulanmadan veya reddedilmeden **Yanıtlandı** yapılamaz.
5. Yanıtlanan veya reddedilen başvuru **değiştirilemez** (veritabanı kilidi). Kişi yeni bir talepte bulunursa yeni başvuru açın.
6. **Saklama süresi:** Politika Parametreleri'ndeki `privacy.own_record_retention_months` 0'dan büyükse (varsayılan 0, kapalı) kapanışından bu kadar ay geçen başvurunun içeriği, kişi referansı, yanıt özeti ve tarih gerekçesi günlük işte anonimleştirilir; kayıt, kodu ve tarihleri kalır, kartta "anonimleştirildi" notu görünür. Süreyi kurumun saklama ve imha politikası belirler; aynı süre kişisel veri ihlali kayıtlarına da uygulanır.

Bu kayıtları yalnızca Yönetici, Tedarikçi Yöneticisi ve Denetçi görür.

## 6. Kişisel veri ihlalleri (md. 12/5)

1. **Kişisel Veri İhlalleri → + Yeni**: tespit zamanı, açıklama, kategoriler, etkilenen kişi sayısı, sorumlu. Kayıt açılınca sorumluya ve yöneticilere bildirim gider. Ekranın üstündeki **KVKK İHLALİ** bandı süreyi gösterir: band ihlal kaydını okuyabilen rollerde (Yönetici, Tedarikçi Yöneticisi, Denetçi) ve yalnızca eylem bekleyen ihlalde (bildirim kararı verilmemiş ya da "Kurula bildirilecek" denmiş ama bildirim tarihi girilmemiş) görünür; diğer rollere ve dış denetçiye gösterilmez (K-061).
2. **Bildirim kararı** (72 saat içinde): Kurula bildirilecek mi? Karar **gerekçesiz verilemez ve geri alınamaz**. Süre aşıldıysa gecikme gerekçesi zorunludur. Kurula bildirim yapılmadan önce karar **Kararı değiştir** ile değişebilir; bunun için yeni kararı açıklayan **yeni gerekçe** yazılır, önceki karar ve gerekçe denetim izinde kalır.
   - **Tespit zamanı** 72 saatlik sürenin başlangıcıdır; **Düzenle** formunda yer almaz. Yanlış girildiyse yalnızca Yönetici **Tespit zamanını düzelt** ile, en az 20 karakterlik gerekçeyle düzeltir; gerekçe kartta görünür.
3. **Kurula bildirildi** (tarih ve referans).
   - **İlgili kişi kararı:** ihlalden etkilenen kişilere bildirim yapılacak mı? **İlgililere bildirilecek** veya **Bildirim gerekmiyor**, en az 10 karakterlik gerekçeyle (ör. veri şifreliydi, kişiler için risk düşük). Karar **İlgili kişi kararını değiştir** ile yalnızca yeni gerekçeyle değişir. Karar "bildirilecek" ise kişilere bildirim yapılınca **İlgililere bildirildi** deyin.
4. Etkilenen veri varlıklarını bağlayın; kategoriler ve özel nitelik bilgisi önerilir.
5. Kurul kararı, ilgili kişi kararı (bildirilecekse bildirim zamanı) ve önlemler girilmeden ihlal kapanmaz; **Kapat** düğmesi iki karar verilince görünür. **Kapat** penceresi kayıtlı önlemlerle dolu açılır; metni kalıcı iyileştirmelerle güncelleyin (boş kutuyla önceki metin silinmez). Kapatılan ihlal kaydı **değiştirilemez**; sonradan gelen bilgi için yeni ihlal kaydı açın. Saklama süresi parametresi açıksa kapanıştan bu süre sonra açıklama ve olası sonuçlar anonimleştirilir; kararlar, tarihler ve önlemler kalır.
6. Bildirim süresi (72 saat) aşılmış ve karar ya da Kurula bildirim bekleyen ihlal **Sağlık Kontrolü**'nde kritik madde olarak görünür.

## 7. KVKK / GDPR boşluk analizi

**[KVKK / GDPR Boşluk Analizi](#/regulation)** kanun ve tüzüğü madde madde değerlendirir. Metinler resmî kaynaktan alınmıştır (KVKK: mevzuat.gov.tr; GDPR: EUR-Lex). Kurulu değilse Yönetici ekrandan **Kütüphaneden kur** der.

- **Platform göstergeleri** KVKK kayıtlarınızdan her açılışta hesaplanır: hukuki sebepsiz faaliyet, saklama süresiz kişisel veri, gecikmiş imha, mekanizmasız aktarım, aydınlatma metni, DPA'sız veri işleyen, düşük sınıflı kişisel veri, 72 saati aşan ihlal, süresi geçen başvuru, envanter dışı tablo, VKED, insan gözetimsiz otomatik karar. Göstergeye tıklayınca etkilenen kayıtlar bağlantılarıyla açılır. Okuma yetkiniz olmayan kayıtlar (ör. ihlal ve ilgili kişi başvurusu yalnızca Yönetici, Tedarikçi Yöneticisi ve Denetçiye açıktır) listelenmez, yalnızca sayısı gösterilir.
- Madde durumu: eşlenen kontrollerin son testi ve göstergeler **platform göstergesini**; uyum sorumlusunun **Değerlendir** ile girdiği durum (uyumlu, kısmen, uyumsuz) **madde durumunu** belirler. Kısmen ve uyumsuzda açığı yazmak zorunludur.
  - **İstisna:** "Uyumlu" girilmiş maddede platform göstergesi yüksek önemli açık veya başarısız kontrol gösteriyorsa madde **Uyumsuz** sayılır.
- **Yeniden değerlendirilmeli** işareti üç durumda çıkar; sayfanın üstündeki uyarıdan **Listele** ile bu maddeleri süzün:
  - "Uyumlu" beyan göstergeyle çelişiyor;
  - son değerlendirme `regulation.reassess_months` aydan (varsayılan 12) eski;
  - değerlendirme önceki sürümden aktarılmış ve madde metni değişmiş.
- **Değerlendirme geçmişi:** her değerlendirme ve sürüm aktarımı değişmez geçmişe yazılır. Madde panelinde mevzuatın tüm sürümlerindeki aynı kodlu maddeyle birlikte görünür.
- **Yeni sürüm:** mevzuatın yeni sürümü kurulunca, önceki sürümde değerlendirilmiş maddeler için **Önceki sürümden aktar** uyarısı çıkar. Aktarım durum, not, sorumlu ve hedef tarihi aynı kodlu maddeye taşır. Açık bulgular sürümden bağımsız, madde koduna göre sayılır.
- Açık maddeden **Bulgu aç** (Denetçi/Yönetici): sorumlu ve hedef tarih verilirse DÖF de açılır.
- KVKK ve GDPR birlikte kuruluysa **Eşlemeyi kur** ile eşdeğer maddeleri bağlayın; bir kontrol iki mevzuatta birden güvence sağlar.
- Kapsam dışı maddeler (tanımlar, Kurul teşkilatı, cezalar vb.) gerekçesiyle ayrı tutulur; "Kapsam dışı maddeleri göster" ile görünür.

- KVKK Panosu'nda kurulu her mevzuat için **uyum skoru** kartı görünür (iyi ≥ 85, orta ≥ 60); karta tıklayınca o mevzuatın boşluk analizi açılır.

Uyum göstergesi bir ön değerlendirmedir; hukuki görüş yerine geçmez.

## Kim ne yapar

| İş | Yönetici | Tedarikçi Yöneticisi | Birim Kullanıcısı | Denetçi |
|---|---|---|---|---|
| Keşif önerisine karar | ✓ | ✓ | kolonun veri alanı kendi biriminde ise | — |
| İşleme faaliyeti | ✓ | ✓ | kendi birimi | okur |
| Veri talebi açmak | ✓ | ✓ | kendi birimi | okur |
| İlgili kişi başvurusu, ihlal, VKED | ✓ | ✓ | — | okur |
| Boşluk analizi değerlendirmesi | ✓ | ✓ | — | okur, bulgu açar |
