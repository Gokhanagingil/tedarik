# Yönetici kılavuzu

> Kimler için: platformu kuran ve yöneten kişiler (rol: Yönetici). Önce "Başlarken" kılavuzunu okuyun.

Yönetici her modülde okur ve yazar. Bu kılavuz yalnızca Yöneticiye özgü işleri anlatır; modüllerin günlük kullanımı modül kılavuzlarındadır.

## İlk kurulum sırası

1. **Şirketler** (Yönetim → Şirketler): kendi grup şirketlerinizi ve risklerini izlediğiniz müşterileri ekleyin. Her risk, BİA, plan ve CMDB öğesi bir şirkete bağlanır. Müşteri şirketi **firma kaydına** bağlanır (Firmalar ve tedarikçiler → Firmalar): firma seçmezseniz aynı vergi numaralı veya aynı adlı firma bulunup bağlanır, yoksa açılır; böylece aynı kurum hem tedarikçi hem müşteri olsa da bir kez kaydedilir.
2. **Birimler** (Yönetim → Birimler): iş birimlerini ekleyin. Birim Kullanıcıları yalnızca atandıkları birimin kayıtlarına yazar (`unit_scope.descendants` açıksa alt birimlerinkine de).
3. **Süreçler** (Mimari → Süreçler): yönetim, ana ve destek süreçleri, kategorileri ve aralarındaki girdi/çıktılar (aşağıda: Süreç kataloğu). Risk, kontrol, BİA ve dokümanlar sürece bağlanır; Süreç Haritası buradan çizilir.
4. **Kullanıcılar** (Yönetim → Kullanıcılar): hesapları açın, rol ve birim atayın (aşağıda).
5. **Politika Parametreleri** (Yönetim → Politika Parametreleri): değerlendirme sıklıkları, süreler, eşikler. Süreç kuralları kodda değil buradadır.
6. **Entegrasyonlar** (Yönetim → Entegrasyonlar): e-posta, Teams, Entra ID, ServiceNow ve yapay zekâ bağlantıları.
7. **Risk Kriterleri ve Risk İştahı** (Risk yönetimi menüsü): olasılık/etki ölçekleri ve kategori bazında iştah. İştah beyanı taslak kaydedilir; başka bir Yönetici onaylayınca yürürlüğe girer (dört göz).
8. **Standart Kütüphanesi** (Uyum menüsü): uyacağınız standart ve mevzuatı kurun veya içe aktarın.

## Süreç kataloğu: kategoriler ve girdi/çıktılar

**Kategoriler** (Mimari → Süreç Kategorileri) süreç kataloğunun iskeletidir. Kurulumda ISO/IEC 20000-1:2018 madde yapısıyla önerilir: yönetim sistemi (madde 4–7), operasyonel planlama (8.1), hizmet portföyü (8.2), ilişki ve anlaşma (8.3), arz ve talep (8.4), hizmet tasarımı, oluşturma ve geçiş (8.5), çözüm ve karşılama (8.6), hizmet güvencesi (8.7), performans değerlendirme ve iyileştirme (9–10) ve standart dışındaki kurum süreçleri. Kayıtlarda yalnızca madde numarası ve kısa Türkçe başlık vardır; standart metni yoktur. Kurumunuzun kataloğuna göre yeni kategori ekleyin, adını değiştirin veya **Aktif** işaretini kaldırarak gizleyin (silme yoktur). Bir kategori kendi alt kategorisinin altına bağlanamaz; süreçte de aynı kural geçerlidir: süreç kendisinin veya alt sürecinin altına (üst süreç olarak) bağlanamaz. Öneri yalnızca kategori tablosu boşken kurulur; düzenlediğiniz katalog yeniden yazılmaz. Kendisinde veya alt kategorilerinde aktif süreç olan kategori pasifleştirilemez; ileti süreçleri sayar, önce süreçleri başka kategoriye taşıyın. Boş bir kategori pasifleşince alt kategorileri de pasifleşir; pasif kategori sürece seçilemez ve pasif kategorinin altına kategori açılmaz.

Her sürecin kartında **Düzenle** ile **Süreç kategorisi (ISO/IEC 20000)** seçin. Süreç Haritası → Kategoriler sekmesi kategorisiz süreçleri ve hiçbir süreçle karşılanmayan alt kategorileri gösterir.

**Girdi ve çıktılar** (Süreç Haritası → **+ Girdi/çıktı**, süreç kartında **+ Girdi** / **+ Çıktı**) süreçler arasında neyin aktığını tanımlar: kaynak, akan şey (ör. "Değişiklik talebi (RFC)"), tür (bilgi/kayıt, talep/tetikleyici, doküman/rapor, hizmet/ürün, karar/onay) ve hedef. Uçlardan biri mutlaka süreçtir; öbür uç kurum dışındaysa süreç seçmeden dış tarafı yazın (ör. Müşteri, Tedarikçi, Düzenleyici kurum). Dış taraf kayıtlı bir firmaysa **Dış kaynağın türü / Dış hedefin türü** (firma ilişkisi: müşteri, tedarikçi, düzenleyici vb.) ve **Dış kaynak firma / Dış hedef firma** seçin: firmanın o türde etkin bir ilişkisi olmalıdır; dış taraf adını boş bırakırsanız firmanın adı yazılır. "Doküman / rapor" türündeki bağı, o bilgiyi taşıyan forma veya kayıt dokümanına **Bağlı doküman** ile bağlayın (arşivdeki doküman seçilmez). Uçtaki süreç aktif olmalıdır: pasif sürece yeni bağ tanımlanmaz, pasif bağ da pasif süreçle yeniden etkinleştirilmez. Aynı uçlar arasında aynı ad iki kez tanımlanamaz; pasif kayıtlar da sayılır. Artık geçerli olmayan bağın **Aktif** işaretini kaldırın; diyagramdan çıkar, geçmişi denetim izinde kalır. Bağ yeniden geçerli olursa yeni kayıt açmayın: ileti pasif kaydın kodunu söyler, o kaydı açıp **Aktif** işaretini yeniden verin. Kartın eski serbest metin girdi/çıktı alanları "Diğer girdiler / Diğer çıktılar" olarak durur; yapılandırılmış bağ tanımladıkça boşaltabilirsiniz.

## Doküman kütüphanesi kuralları

Dokümanlar → **[Doküman Kütüphanesi](#/document-library)** → **Kodlama ve hiyerarşi** sekmesinde **Kuralları düzenle** ile:

- **Kod şeması:** `{type}` (tür kısaltması), `{process}` (süreç kısaltması) ve `{seq}` (sıra numarası) parçalarından oluşur; varsayılanı `{type}-{process}-{seq}`, sıra numarası 3 hanedir. Sürece bağlı olmayan dokümanda süreç yerine "GNL" yazılır. Şema değişikliği yalnızca yeni dokümanlara uygulanır.
- **Doküman türleri:** her türün adı, kod kısaltması ve hangi üst türlere bağlanabileceği (süreç – prosedür – talimat – form hiyerarşisi).
- **Kontrol eden zorunlu:** açıkken doküman onaydan önce kontrol edenden geçer (hazırlayan – kontrol eden – onaylayan).
- **Süreç bazlı erişim uygulanan gizlilik düzeyleri:** varsayılan Gizli ve Kısıtlı.
- **Arşiv saklama süresi (yıl):** arşivlenen dokümanın saklama bitiş tarihini belirler.

Aynı sekmedeki tabloda süreç kısaltmaları görünür; kısaltmayı süreç kartında **Düzenle** ile değiştirin (2–6 Latin büyük harf veya rakam, tekil). Yayımlanmış dokümanların kodu kısaltma değişince değişmez.

**Klasörler** sekmesinde **+ Klasör**, **+ Alt klasör** ve **Klasörü düzenle** ile klasör yapısını kurumunuza uyarlayın: klasörün kabul ettiği doküman türleri, bağlı süreç kategorisi, **Dış kaynaklı** işareti (dış kaynaklı dokümanların yerleştiği klasör) ve sırası. Kendisinde veya alt klasörlerinde doküman olan klasör pasifleştirilemez; boş klasör alt klasörleriyle birlikte pasifleşir. Yeni bir ana süreç kategorisi açtığınızda kendi klasörü yoksa sekmenin üstünde **Klasör aç** düğmesiyle listelenir. Klasörler liste hâlinde Dokümanlar menüsünde (yalnızca Yönetici) de açılır.

## Kullanıcı yönetimi

**Yönetim → Kullanıcılar** ekranında:

- **+ Kullanıcı** ile yerel hesap açın: kullanıcı adı, görünen ad, rol ve birimler. Oluşturunca **geçici parola bir kez gösterilir**; kopyalayıp güvenli bir kanalla iletin. Kullanıcı ilk girişte parolasını değiştirmek zorundadır. Geçici parola `auth.temp_password_hours` (varsayılan 72) saat geçerlidir; ekranda bitiş zamanı yazar. Süresi dolan geçici parolayla giriş yapılamaz, kullanıcıya yeni geçici parola verilir. Kullanıcının yeni parolası son `auth.password_history` (varsayılan 5) parolasından biri olamaz; geçici parolalar bu sayıma girmez.
- Bir kullanıcıya tıklayıp rolünü, birimlerini ve e-posta adresini değiştirin. **Hesap aktif** işaretini kaldırmak açık oturumu hemen kapatır.
- **Görev ayrılığı kuralları:**
  - Kendi rolünüzü değiştiremezsiniz; başka bir Yönetici değiştirir.
  - Sistemde en az bir etkin Yönetici kalır; son Yöneticinin rolü düşürülemez, hesabı kapatılamaz.
  - Bir hesaba **Yönetici** veya **Tedarikçi Yöneticisi** rolü verildiğinde diğer Yöneticilere bildirim gider. Beklemediğiniz bir bildirim alırsanız Kullanıcılar ekranından ve denetim izinden doğrulayın.
- **Devre dışı hesap:** geçici parola verilemez; parola sıfırlama hesabı yeniden açmaz. Hesabı yeniden etkinleştirmek ayrı bir işlemdir: **Hesabı yeniden etkinleştir** gerekçe ister (en az 10 karakter) ve gerekçe denetim izine yazılır.
- **Geçici parola ver:** unutulan parola için. Eski parola ve açık oturumlar geçersiz olur; yeni parolanın süresi baştan başlar. Kendi hesabınıza veremezsiniz.
- **İki adımlı doğrulama (yerel hesap, K-073):** listenin **Tür** sütununda her yerel hesap için **Parola + iki adım**, **Parola (iki adım kurulumu yarım)** veya **Yalnızca parola** yazar; kullanıcı formunda da durum görünür. Telefonunu kaybeden veya değiştiren kullanıcı için formda **İki adımı sıfırla** deyin: onay ve en az 10 karakterlik gerekçe istenir, hesabın açık oturumları kapanır, kullanıcı yeniden kurar (politika zorunluysa sonraki girişinde). Kullanıcının sırrını göremezsiniz. Kendi iki adımlı doğrulamanızı sıfırlayamazsınız; başka bir Yönetici sıfırlar. Tek Yönetici iseniz sunucudaki `bootstrap reset-mfa` komutu kullanılır (`docs/DAGITIM.md`). Kurumsal (Entra) hesapta çok adımlı doğrulama Entra ID'dedir.
- Kullanıcı listesinin durum sütunu geçici parolası olan hesapları gösterir: **Geçici parola · son** (bitiş zamanı), **Geçici parolanın süresi doldu** veya **Süresiz geçici parola (yenileyin)**. Süresiz olanlar bu kural gelmeden verilmiş parolalardır; güvenlik için yeni geçici parola verin.
- **Erişim süresi / dış denetçi:** hesaba bitiş tarihi verin. "Dış denetçi" işaretli hesap salt okunurdur ve yalnızca atandığı denetimleri, bunların bulgu, kanıt ve kontrollerini, son denetimi atanmış sertifikaları ve standart kütüphanesini görür. İşaret yalnızca **Denetçi** rolündeki hesaba verilir; işaretli hesabın rolünü değiştirmek için önce işareti kaldırın. Kurumsal (Entra) hesapta rol Entra'dan gelir; Denetçi dışındaki bir uygulama rolüyle gelen dış denetçi hesabı oturum açamaz.

**Kişi alanları ve ayrılan çalışanlar (K-050).** Sahip, sorumlu, gözden geçiren gibi alanlar kullanıcı adını tutar; bu yüzden kişinin görünen adı değişse de işleri ondan kopmaz, eş adlı iki kişi birbirinin işini görmez. Bir çalışan ayrıldığında hesabını devre dışı bırakmadan önce (veya hemen ardından) [GRC Sağlık Kontrolü](#/health) → **Devre dışı veya erişim süresi dolmuş kullanıcıya atanmış açık kayıt** maddesini açın ve kayıtların sahibini değiştirin; hesabı yeniden açmak çözüm değildir. **Kişi alanında platform kullanıcısı olmayan değer** maddesi ekip adıyla veya eski bir adla yazılmış sahipleri listeler. Eski kayıtlardaki görünen adlar uygulama her açıldığında tek bir kullanıcıyla eşleşiyorsa kullanıcı adına çevrilir (denetim izine "Kişi alanları kullanıcı adına eşlendi" kaydı düşer); eşleşmeyenler bu listede kalır. Sonuçlanıp kilitlenmiş ve değiştirilemez kayıtlar tarihsel olduğu için değiştirilmez. Kurum dışı kişi veya rol tutan alanlar bilinçli olarak serbest metindir: CMDB'den gelen CI sahibi, erişim gözden geçirmesinde dış sistemin hesap sahibi, anket yanıtlayıcısı, süreklilik planı adımının sorumlusu (rol), denetimin baş denetçisi ve ekibi.

**Kurumsal giriş (Entra ID) açıksa** kullanıcı ilk girişte otomatik açılır; rol Entra uygulama rolünden gelir (`KS.TDR.Admin`, `KS.TDR.SupplierManager`, `KS.TDR.UnitUser`, `KS.TDR.Auditor`, `KS.TDR.Compliance`, `KS.TDR.Viewer`). Uyum Sorumlusu rolü için Entra uygulama kaydına `KS.TDR.Compliance` uygulama rolünü ekleyin. Burada yalnızca birim ataması yapılır ve hesap devre dışı bırakılır.

## Rol ve yetki matrisi

**Yönetim → Rol ve Yetki Matrisi** (Kullanıcılar ekranında da düğmesi var) her rolün her kayıt türünde ne yapabildiğini gösterir. Matris çalışan yazılımın yetki tanımlarından hesaplanır, yani her sürümde günceldir; yetki vermez, yalnızca gösterir.

- **Rol kartları:** rolün açıklaması, kullanıcı sayısı, kaç kayıt türüne yazabildiği ve Entra rol adı. Karta tıklamak o rolün sütununu vurgular.
- **Kaynak matrisi:** "Yazar", "Birimine yazar", "Ekler" (değiştirilemez kayıt), "Okur" ve "—" (erişemez). "Yazma yolu" kaydın formla mı, yalnızca iş akışıyla mı değiştiğini gösterir.
- **Görevler ayrılığı:** platformun zorunlu kıldığı dört göz kuralları ve dayanakları.
- **Politikaya bağlı yazma:** yükümlülük envanteri ve erişim gözden geçirmesi satırlarında "politikaya bağlı" notu görünür. Bu kayıtları **Uyum Sorumlusu** (ikinci hat) ve Yönetici yazar; Denetçinin yazması `roles.auditor_second_line` politikasıyla açılır ve matris politikanın o anki değerini gösterir.
- **Özel kimlikler:** dış denetçi, MCP anahtarı, veri toplayıcı anahtarı.
- **Aynı kural her yolda:** bir kullanıcının listede göremediği kayıt (ör. kısıtlı kanıt, atanmadığı denetim, korunan doküman dosyası) hızlı aramada, dışa aktarmada, bağlam ekranlarında ve sabah özeti e-postasında da görünmez. İçe aktarma, hedef kayıt türünün yazma yetkisini ister (ör. birimleri yalnızca Yönetici aktarır). Sabah özeti, oturumdaki gibi erişim süresi, rol ve dış denetçi kapsamıyla hesaplanır; süresi dolmuş veya rolü olmayan hesaba gitmez.
- **Rollere göre kullanıcılar** ve **CSV indir**: erişim gözden geçirmelerinde ve denetimde kanıt olarak kullanın.

## Platform erişim gözden geçirmesi

**Yönetim → [Platform Erişim Gözden Geçirmesi](#/platform-access)** bu platformun kullanıcılarının rol, birim ve erişim süresi yetkilerinin dönemsel gözden geçirilmesidir (ISO/IEC 27001 A.5.18). Diğer sistemlerin erişim gözden geçirmesi Uyum altındaki **Erişim Gözden Geçirmeleri** ekranında kalır. Ekranı Yönetici ve iç Denetçi görür; kararları uygulayan Yöneticidir.

**Güncel erişimler** sekmesi etkin hesapları en riskliden başlayarak listeler. İşaretler:

| İşaret | Anlamı |
|---|---|
| Süresi geçmiş ama aktif | Erişim bitiş tarihi geçmiş hesap |
| Rol atanmamış | Yerel hesapta rol yok |
| Uzun süredir giriş yok | `platform_access.dormant_days` (varsayılan 90) gündür giriş yok |
| Hiç giriş yapmadı | 14 günden eski hesap hiç giriş yapmamış |
| Geçici parola değiştirilmedi | 7 günden eski hesap ilk parolasını değiştirmemiş |
| İkinci etken yok (yerel hesap) | Yerel girişli kurulumda hesap iki adımlı doğrulamayı (TOTP) açmamış; yalnızca parolayla giriyor |
| Birim Kullanıcısı, birim yok | Birim Kullanıcısına birim atanmamış |
| Erişim süresi yaklaşıyor | Bitiş tarihi 30 gün içinde |
| Ayrıcalıklı hesap / Dış denetçi | Bilgi amaçlı: daha sık gözden geçirilir |

Listede her hesabın girişteki **ikinci etkeni** de görünür: **TOTP** (yerel hesapta iki adımlı doğrulama açık), **Yok** (yalnızca parola) veya **Entra ID**. Gözden geçirme başlatıldığında bu bilgi de donar ve CSV kanıtında **İkinci etken** sütunundadır. İkinci etkeni olmayan yerel hesap işaretli olduğu için **İşaretsiz N hesabı uygun say** kapsamında toplu onaylanmaz; gözden geçiren her birine ayrı karar verir (TOTP'yi zorunlu yapmak için `auth.local_mfa` = `required`).

Şeritteki bir işarete tıklamak listeyi süzer; **Güncel erişim listesi (CSV)** anlık listeyi indirir.

**Sıklık.** Tüm hesaplar `platform_access.review_months` (varsayılan 6), ayrıcalıklı hesaplar (Yönetici, Tedarikçi Yöneticisi) `platform_access.privileged_review_months` (varsayılan 3) ayda bir gözden geçirilir. Tüm hesapları kapsayan gözden geçirme ayrıcalıklı hesapları da karşılar. Üstteki kartlar son tamamlananı ve sıradaki tarihi gösterir; vadesi gelince Yöneticilere bildirim gider.

**Akış:**

1. **+ Gözden geçirme başlat**: başlık, kapsam (tüm hesaplar, ayrıcalıklı hesaplar, dış denetçi ve süreli hesaplar), gözden geçiren (etkin Yönetici veya iç Denetçi; **sizden farklı** bir kişi), son tarih ve kanıtın bağlanacağı kontrol. **Taslak oluştur** veya **Oluştur ve başlat**. Başlatınca kapsamdaki hesapların o anki rol, birim ve giriş bilgisi donar; gözden geçirene bildirim gider. Gözden geçiren gözden geçirmeyi oluşturamaz ve başlatamaz; başka bir Yönetici başlatır.
2. Gözden geçiren her hesap için **Uygun**, **Değiştir** veya **Devre dışı** der. Değiştir ve devre dışı gerekçe ister. **Kendi hesabınıza karar veremezsiniz.** İşaretsiz hesaplar **İşaretsiz N hesabı uygun say** ile toplu onaylanabilir; işaretli hesaplar tek tek incelenir.
   - **Vekâleten karar:** Yönetici, atanan gözden geçiren yerine (ör. izin, son tarih) karar verebilir; bu durumda "uygun" dahil her karar ve toplu onay **gerekçe** ister. Karar kalemde ve CSV kanıtında **Vekâleten** olarak işaretlenir; üst bilgide vekâleten karar sayısı görünür.
3. Yönetici kararları uygular: **Devre dışı bırak** hesabı hemen kapatır ve açık oturumları sonlandırır; **Değişikliği yap** kullanıcı formunu açar, kaydedince ne yapıldığı not edilir. Uygulanan karar değişmez.
   - **Değiştirilsin kararını veren kişi o kararı uygulayamaz**; başka bir Yönetici uygular (satırda "Kararı siz verdiniz: başka bir Yönetici uygular" yazar). Kural `platform_access.apply_separation` (varsayılan `true`) parametresindedir; tek Yöneticili küçük kurulumlarda `false` yapılabilir. Devre dışı bırakma kararı riski azalttığı için bu kurala bağlı değildir.
   - İşaretlerken sistem hesabın rolünü, birimlerini, dış denetçi işaretini ve erişim sonunu gözden geçirme başladığındaki görüntüyle karşılaştırır. Fark yoksa işaret kabul edilmez ("değişiklik görünmüyor"); önce Kullanıcılar ekranında değişikliği yapın.
   - Değişiklik platform dışında yapıldıysa (ör. Entra ID grubundan çıkarma; rol bir sonraki girişte yansır) **Değişiklik platform dışında yapıldı** kutusunu işaretleyin. Kalem "platform dışında, doğrulanmadı" olarak kaydedilir.
   - Bulunan fark (ör. *Rol: Tedarikçi Yöneticisi → Birim Kullanıcısı*) kalemde, CSV kanıtında (*Doğrulanan değişiklik* sütunu) ve denetim izinde görünür.
4. Tüm kararlar verilince **Tamamla ve kanıt üret**: sonuç dosyası (CSV) kanıt olarak kaydedilir ve seçilen kontrole bağlanır. Uygulanmamış karar kalırsa ekranda uyarı görünür.

Son tarihi geçen gözden geçirme için gözden geçirene hatırlatma gider; açık gözden geçirmeler İşlerim'de ve GRC Takvimi'nde görünür.

## Entegrasyonlar

**Yönetim → Entegrasyonlar** ekranında her bağlantı ayrı karttır. Bilgileri girin, **Sına** ile uçtan uca deneyin, sonra etkinleştirin.

| Bağlantı | Ne sağlar |
|---|---|
| E-posta (SMTP) | Atama, süre ve onay bildirimleri; günlük iş özeti. |
| Microsoft Teams | Kanal bildirimleri (Workflows web kancası). |
| Entra ID + MFA | Kurumsal giriş ve çok adımlı doğrulama. |
| ServiceNow (Table API veya MCP) | CMDB senkronu (salt okunur). |
| Yapay zekâ | Risk ifadesi, eşleme ve rapor taslağı önerileri (insan onaylı). |

Parola ve anahtarlar şifreli saklanır, ekranda bir daha gösterilmez. Sunucu kurulum dosyasıyla verilmiş bir bağlantı arayüzden değiştirilemez. **Entra ID** ayarları uygulama yeniden başlatıldığında geçerli olur; kaydettiğinizde bu uyarı çıkar, sistem yöneticisinden hizmeti yeniden başlatmasını isteyin. Kurumsal girişte kullanıcının e-posta alanı boşsa Microsoft kimlik belirtecindeki adres (doğrulanmış `email` veya e-posta biçimindeki kullanıcı adı) ilk girişte yazılır; elle girilmiş adresin üzerine yazılmaz.

## Bildirimler

**Yönetim → Bildirimler** gönderim kutusudur: bekleyen, gönderilen ve hata alan iletiler. İletiler 10 dakikada bir gönderilir. Bir ileti beş kez hata alırsa **Gönderilemedi** olur ve kendiliğinden yeniden denenmez; hatanın nedeni Not sütunundadır. Kanal ayarını Entegrasyonlar'da düzeltip **Gönderilemeyenleri yeniden dene** düğmesine basın: iletiler yeniden kuyruğa alınır ve hemen gönderilmeye çalışılır. **Şimdi gönder** yalnızca kuyruktaki iletileri gönderir.

Olay anında kanalı (e-posta veya Teams) kapalı olan bildirim kaybolmaz, kutuya **Atlandı — kanal kapalı** olarak yazılır. Böylece kanal kapalıyken kimin neyi almadığı görülür. Kanal açıldıktan sonra aynı olay yeniden oluşursa bildirim normal gönderilir.

Rol alıcıları (ör. çalışma kâğıdını gözden geçirecek Denetçiler, olay ve yapay zekâ kayıtlarını izleyen Yöneticiler) kullanıcının girişteki rolünden belirlenir: yerel hesapta Kullanıcılar ekranındaki rol, kurumsal (Entra) hesapta son girişteki uygulama rolü. Devre dışı ve erişim süresi geçmiş hesaplar alıcı olmaz.

## Zamanlanmış işler

**Yönetim → Zamanlanmış İşler** arka planda kendiliğinden çalışan işlerin son durumunu ve çalışma geçmişini gösterir:

| İş | Ne zaman (TSİ) | Ne yapar |
|---|---|---|
| Bildirim gönderimi | 10 dakikada bir | Kuyruktaki e-posta ve Teams iletilerini gönderir |
| CMDB senkronu ve CI risk kuralları | her sabah 06:53 | ServiceNow'dan CI'ları okur, CI risk kurallarını değerlendirir |
| İç otomatik kontroller | her sabah 07:13 | Portal verisinden çalışan otomatik kontrolleri çalıştırır |
| Hatırlatmalar ve günlük iş özeti | her sabah 07:41 | Süre hatırlatmalarını ve kişisel iş özetini kuyruğa yazar |
| Veritabanı yedeği | her gece 05:17 | PostgreSQL yedeği ve SHA-256 özeti (14 gün saklanır) |
| Yedeğin şifreli sunucu dışı kopyası | yedekten hemen sonra | Yedeği kurumun sertifikasıyla şifreleyip başka sunucuya gönderir |
| Yedekten geri yükleme denemesi | ayın 3'ü 06:07 | En son yedeği ağsız geçici bir veritabanına yükler, tablo ve kayıt sayılarını okur |

Sıra bilinçlidir: CMDB ve otomatik kontroller özetten önce çalışır; sabah özeti o sabahın sonuçlarını içerir.

Her işin durumu:

- **Çalışıyor:** son çalışma başarılı ve süresi içinde.
- **Hata verdi:** son çalışma hata verdi; hata metni satırda yazar. Hata anında Yöneticilere "Zamanlanmış iş hata verdi" bildirimi gider.
- **Gecikti:** son başarılı çalışma beklenen süreden eski. İş hiç çalışmıyor olabilir (ör. zamanlayıcı kurulmamış).
- **Hiç çalışmadı:** kayıt yok.
- **Atlandı:** iş çalıştı ama yapacak bir şey yoktu (ör. modül kapalı, sunucu dışı kopya hedefi tanımlı değil). Atlanan iş gecikme sayılmaz ama satırda neden yazar.
- **İzlenmiyor:** politika değeri 0.

Hata veren, geciken veya hiç çalışmamış iş [GRC Sağlık Kontrolü](#/health) ekranında yüksek önemde görünür. Bir işin satırına tıklamak çalışma geçmişini o işe süzer; geçmişteki bir satır çalışmanın ayrıntısını açar. Çalışma kayıtları değiştirilemez.

Bir işin "gecikti" sayılacağı süre (saat) `jobs.max_age_hours` politikasındadır (ör. `{"backup": 26, "restore.test": 840}`); 0 o işi izlemeden çıkarır.

**Sunucu dışı kopya ve geri yükleme** sunucu tarafında kurulur (yönetici kılavuzu değil, kurulum belgesi: `docs/DAGITIM.md`). Kopya; yedeği, özetini ve uygulamanın sır anahtarını kurumun açık anahtarıyla şifreler, özel anahtar sunucuda durmaz. Yapılandırılmamışsa iş "Atlandı" görünür.

## Politika parametreleri

**Yönetim → Politika Parametreleri** süreç kurallarını tutar: tedarikçi değerlendirme ve anket sıklıkları, uyarı süreleri, KVKK başvuru süresi (30 gün), periyodik imha aralığı (en çok 6 ay), veri kalitesi eşikleri gibi. Değerler JSON biçimindedir; açıklama sütunu her değerin anlamını yazar. Değişiklik denetim izine girer.

Parametreler modüllerle birlikte gelir: yalnızca **değeri** değiştirilir. Parametre kodu (ör. `schedule.warning_days`) düzenleme formunda görünmez ve değiştirilemez, çünkü modüller parametreyi bu kodla okur. Modüllerin tanımadığı bir kodla yeni parametre açılamaz. Her parametrenin bir doğrulama kuralı vardır (aralık, izin verilen seçenekler, anahtarlar); kurala uymayan değer neden reddedildiğini söyleyen iletiyle kaydedilmez. Yasal üst sınırlar da burada korunur: ihlal bildirimi en çok 72 saat, ilgili kişi başvurusu en çok 30 gün, yurt dışı aktarım bildirimi en çok 5 iş günü.

**Değişiklik gerekçesi ve ikinci onay (K-062).** Bir parametrenin değerini değiştirirken **Değişiklik gerekçesi** (en az 10 karakter) zorunludur; gerekçe önceki ve yeni değerle birlikte denetim izine yazılır ve kayıtta görünür. Yalnızca açıklamayı değiştirmek gerekçe istemez. `policy.dual_control` listesindeki parametreler (varsayılan: `privacy.notification_hours`, `privacy.subject_request_days`, `privacy.transfer_notice_business_days`, `privacy.holidays`; listenin kendisi her zaman) **çift onaylıdır**: kaydettiğinizde değer hemen değişmez, **Onay bekleyen değer** olarak durur ve diğer Yöneticilere bildirim gider. Başka bir Yönetici kaydı açıp **Onayla** (değer o an geçerli olur) veya gerekçeyle **Reddet** der; öneren onaylayamaz, yalnızca **Önerimi geri çek** diyebilir. Bekleyen öneri varken o parametre yeniden değiştirilemez. Sonuç önerene bildirilir. Doküman kütüphanesinin **Kodlama ve hiyerarşi kuralları** penceresi de aynı gerekçeyi ister.

**Oturum, erişim ve sağlık eşikleri (K-062).**
- `session.idle_minutes` (5–480; varsayılan 30): bu kadar dakika işlem yapılmazsa oturum kapanır. `session.max_hours` (1–12; varsayılan 12): oturum açıldıktan bu kadar saat sonra, kullanılıyor olsa da kapanır. Kapanan oturum denetim izine `LOGOUT` "Oturum süresi doldu" olarak yazılır.
- `platform_access.flag_days`: platform erişim gözden geçirmesindeki işaretlerin eşikleri (gün): `never_logged_in` (hiç giriş yapmadı; 14), `temp_password` (geçici parola değiştirilmedi; 7), `expiring` (erişim süresi yaklaşıyor; 30). `expiring` aynı zamanda bitiş hatırlatmasının ne kadar önce gideceğidir: süreli hesabın sahibine ve Yöneticilere her bitiş tarihi için bir kez bildirim gider (olay: *Süreli platform erişimi bitmek üzere*).
- `health.thresholds`: sağlık kontrolünde düzeltici faaliyeti olmayan bulgunun kaç gün sonra listeleneceği (`finding_no_action_days`, 14) ve ana süreçlerin kaç ayda bir denetlenmesi gerektiği (`core_process_audit_months`, 12). Madde başlıkları bu değerleri gösterir.
- `health.weights`: sağlık puanında madde önemine göre ağırlık (0–10; varsayılan kritik 4, yüksek 3, orta 2, düşük 1). 0 verilen önem puana katılmaz; ağırlıklar sağlık ekranındaki puan göstergesinin altında yazar.
- İşlerim ekranındaki "yaklaşan" penceresi de `schedule.warning_days` parametresini kullanır.
- `auth.local_mfa` (yalnızca yerel giriş; varsayılan `optional`): `off` iki adımlı doğrulamayı kapatır (kayıtlı kurulumlar silinmez, girişte kod sorulmaz); `optional` isteyen kullanıcının açmasına izin verir; `required` kurmamış her yerel hesabı (Yöneticiler dahil) girişten sonra kurulum ekranına yönlendirir. `required` yalnızca sunucuda sır saklama anahtarı varsa kaydedilir. Zorunlu yapmadan önce kendi iki adımlı doğrulamanızı kurun. Kurumsal (Entra) girişte bu parametre etkisizdir; çok adımlı doğrulama Entra ID koşullu erişimindedir.

Şirket seçilmeden açılan kayıtların (ör. anket sinyalinden doğan risk) bağlanacağı şirket `core.default_company` parametresindedir. Değer etkin bir **kendi şirketimiz** kaydının kodu olmalıdır (ör. `SRK-0001`). Boş bırakılırsa tek etkin kendi şirketimiz kullanılır. Bu parametrede yazılı şirket pasifleştirilemez ve müşteri türüne çevrilemez; önce parametreyi başka bir şirkete çevirin.

Yeni angajman açılabilecek tedarikçi durumları `engagement.supplier_statuses` parametresindedir (varsayılan Aday, Aktif ve Askıda). Çıkış sürecindeki ve sona ermiş tedarikçiye yeni angajman açılmaz; mevcut angajmanlar etkilenmez.

Firma ve tedarikçi parametreleri (K-064):
- `supplier.status_transitions`: tedarikçi durumu → geçilebilecek durumlar listesi (varsayılan Aday → Aktif/Sona erdi, Aktif → Askıda/Çıkış sürecinde, Askıda → Aktif/Çıkış sürecinde, Çıkış sürecinde → Aktif/Sona erdi, Sona erdi → Aday). Beş durum da anahtar olmalıdır.
- `supplier.status_reason_statuses`: gerekçe istenen hedef durumlar (varsayılan Askıda, Çıkış sürecinde, Sona erdi). `supplier.status_approval`: hedef durum → geçişi yapabilecek roller (varsayılan Sona erdi yalnızca Yönetici).
- `supplier.activation_requirements`: Aktif'e geçiş ön koşulları; `owner`, `tier_basis`, `risk`, `contract`, `dpa` değerlerinden seçilir (varsayılan `owner`, `tier_basis`).
- `supplier.offboarding_checklist`: çıkış kontrol listesi maddeleri (`key`, `label`). `supplier.offboarding_block` (varsayılan `false`): açıkken liste tamamlanmadan ve angajman/sözleşmeler kapanmadan tedarikçi sona erdirilemez.
- `supplier.tier_criteria`: kritiklik ölçütleri ve puanları, `thresholds` (critical, important) ve `engagement_floor` (angajman kritikliği → en düşük tedarikçi kritikliği).
- `firm.tax_id_check` (varsayılan `true`): Türkiye'deki firmada vergi numarası 10 (VKN) veya 11 (TCKN) hane olmalı.
- `company.end_relation_on_change` (varsayılan `true`): şirketin firma bağı veya türü değişince eski firmadaki ilişki sona erer. `engagement.customer_company_required` (varsayılan `true`): müşteriye sunulan angajmanda müşteri şirketi seçilmeli.
- `contract.warning_days` (varsayılan 90): fesih ihbar son gününden kaç gün önce uyarı başlar. `contract.auto_status` (varsayılan `true`): sözleşme durumu tarihe göre Süresi doluyor/Süresi doldu olarak güncellenir.
- `source_refs.stale_days` (varsayılan 365): aktarımda bu kadar gün görülmeyen kaynak sistem kimliği uyarı verir. `sourcing.currencies`: teklif para birimleri (varsayılan TRY, USD, EUR, GBP).

Risk ve birim kapsamı parametreleri (K-075):
- `risk.categories`: risk kategorileri listesi (`code`, `label`, `active`). Varsayılan bugünkü 15 kategoridir. Kod küçük harf, rakam ve alt çizgiden oluşur ve tekildir; ad 2–60 karakterdir; en az bir kategori etkin olmalıdır. Kaydedilmiş ve kullanılan kategori silinemez, yalnızca `"active": false` ile pasif yapılır. Ayrıntı "Risk yönetimi" kılavuzunda.
- `risk.confidential_companies` (varsayılan boş liste): gizli müşteri şirketlerinin kodları (ör. `["SRK-0004"]`). Bu şirketlerin riskleri yalnızca Yönetici, Tedarikçi Yöneticisi, risk sahibi ve riskin biriminin kullanıcılarına görünür.
- `unit_scope.descendants` (varsayılan `false`): `true` olunca Birim Kullanıcısı atandığı birimlerin bütün alt birimlerinin (Birimler ekranındaki üst birim zinciri) kayıtlarına da yazar. Okuma yetkisini değiştirmez: kayıtlar tasarım gereği kurum genelinde okunur, hassas veri ayrı kurallarla (kısıtlı kanıt, korumalı doküman, gizli müşteri riski) korunur. Hatalı veride döngü olsa da her birim bir kez sayılır.

Mükerrer firmaları birleştirmek yalnızca Yöneticinin işidir: kapanacak firmanın Firma 360 → **Birleştir** düğmesi (ayrıntı "Tedarikçi yönetimi" kılavuzunda).

Denetim ve güvence parametreleri (K-068):
- `audit_plan.weights`: denetim önceliği puanının ağırlıkları (`inherent`, `risk`, `finding`, `finding_max`, `overdue`). `audit_plan.selection`: plan önerisine girme eşiği (`min_score`), bir öneride en çok kalem (`max_items`, 1–200) ve süresi yazılmamış kalemin adam-günü (`default_days`, 1–365).
- `audit.transitions`: denetim durum geçiş tablosu (varsayılan: planlanan → devam ediyor/iptal; devam eden → tamamlandı; tamamlanan → kapalı). `audit.results_require_start` (varsayılan `true`): başlatılmamış denetime test sonucu yazılmaz.
- `audit.independence`: ekip tarafsızlık çakışmasında `warn` (varsayılan, uyarı) veya `block` (denetim başlatılamaz ve tamamlanamaz).
- `finding.due_days`: başarısız testten açılan bulgunun öneme göre hedef süresi (gün). `finding.response_days` (varsayılan 14): yönetim yanıtı süresi. `finding.disagreement_escalation` (varsayılan `true`): "Katılmıyorum" yanıtı Yönetici kararına yükselir. `finding.closure_requires_root_cause`: kök neden istenen önemler (varsayılan tümü).
- `action.verification_requires_test`: etkinlik doğrulamasında başarılı yeniden test seçilmesi zorunlu öncelikler (varsayılan boş).
- `soa.stale_tests_partial` (varsayılan `true`): test sıklığı geçmiş kontrolün maddesi SoA'da "Kısmen". `audit.external_soa` (varsayılan `false`): dış denetçi atandığı denetimin standartlarının SoA'sını görür. `audit.external_read_log` (varsayılan `true`): dış denetçinin okumaları denetim izine yazılır.
- **Denetçi yetkinlikleri** (Denetim Planı ekranından): kişi, standart (boşsa genel), yetkinlik düzeyi ve geçerlilik; denetim ekibi uyarıları buna göre üretilir. Kaydı Yönetici açar.
- SoA onayı (**SoA'yı onayla**), katılmama yanıtına karar (**Bulguyu sürdür / Riski kabul et**) ve kapasiteyi aşan planın gerekçeli onayı Yöneticinin işidir.

Kontrol ve uyum parametreleri (K-054):
- `roles.auditor_second_line` (varsayılan `false`): Denetçi yükümlülük envanterini ve erişim gözden geçirmelerini de yazsın mı. Kapalıyken bu kayıtları Uyum Sorumlusu ve Yönetici yazar (üçüncü hat bağımsızlığı).
- `platform_access.apply_separation` (varsayılan `true`): platform erişim gözden geçirmesinde "değiştirilsin" kararını veren Yönetici kararı uygulayamaz.

Kontrol ve uyum parametreleri (K-067):
- `control_task.person_roles` (varsayılan Yönetici, Denetçi, Tedarikçi Yöneticisi, Birim Kullanıcısı): kontrol sahibi, uygulayıcı ve görevi devralan kişinin olabileceği roller. Boş liste bu denetimi kapatır.
- `control_task.note_required_results` (varsayılan istisna bulundu, yapılamadı, dönemde işlem yok): icra notunun zorunlu olduğu sonuçlar.
- `control_task.event_requires_trigger` (varsayılan `true`): olaya bağlı görev yalnızca görev üretimi açık kontrolde başlatılır.
- `control_task.reassign_on_change` (varsayılan `true`): kontrolün sahibi veya uygulayıcısı değişince açık görevler yeni kişiye geçer.
- `control_test.sample_sizes`: denetçi testinde sıklığa göre önerilen örnek büyüklüğü (1–250; varsayılan günlük 25, haftalık 10, aylık ve çeyreklik 2, yarıyıllık ve yıllık 1, ihtiyaca göre 25).
- `obligation.stale_test_unassessed` (varsayılan `true`): testi gecikmiş kontrolün eski sonucu yükümlülük durumunda sayılmaz. `obligation.review_warning_days` (1–180; varsayılan 14): yükümlülük gözden geçirme hatırlatmasının ne kadar önce gideceği.
- `exceptions.expiry_followup` (varsayılan `true`): süresi dolan ve yenilenmeyen istisnanın konusu görev üreten bir kontrolse olaya bağlı kontrol görevi açılır; kapanış teyidi her durumda istenir.
- `attestation.reminder_days` (0–60; varsayılan 3) ve `attestation.auto_close_days` (0–365; varsayılan 30; 0 kendiliğinden kapanmaz): okundu beyanı hatırlatması ve kampanyanın kendiliğinden kapanışı.
- `access_review.reviewer_roles` (varsayılan bütün roller), `access_review.reminder_days` (0–60; varsayılan 3), `access_review.remediation_separation` (varsayılan `true`): erişim gözden geçireni olabilecek roller, son tarih hatırlatması ve "Uygulandı" işaretinde görev ayrılığı.
- `external.compliance_view` (varsayılan `false`): dış denetçi izlenebilirliği ve Uyum Panosunu atandığı denetimlerle süzülmüş olarak görsün mü. Kurumun kararıdır; açmadan önce dış denetimle anlaşılan kapsamı gözden geçirin.

Bu süreçlerin yeni bildirim olayları: `obligation.change_review` (değişiklik incelemesi, gözden geçirme zamanı, etkilenen kontrol), `attestation.overdue` (okundu beyanı gecikti, kampanya kendiliğinden kapandı), `access_review.due` (erişim gözden geçirmesi son tarihi yaklaştı / geçti). Platform erişim gözden geçirmeleri, kapanış teyidi bekleyen istisnalar ve gözden geçirilecek yükümlülükler günlük iş özetinde ayrı başlıktır.

Kişi alanlarının yalnızca platform kullanıcısı kabul etmesi `people.require_user` (varsayılan `true`) parametresindedir; geçiş döneminde `false` yapılırsa eşleşmeyen metin kaydedilir ve sağlık kontrolünde listelenir. Angajmanların iş sahibince gözden geçirilme sıklığı kritikliğe göre `engagement.review_months` (ay; varsayılan kritik 6, yüksek ve orta 12, düşük 24), CMDB kural risklerinin sahibi `cmdb.rules` → `risk_owner` (kullanıcı adı; boşsa ilk etkin Yönetici) parametresindedir.

Süreç, doküman ve CMDB parametreleri (K-070):
- `process.review_months` (1–60; varsayılan 12): süreç tanımının kaç ayda bir gözden geçirileceği. Yeni sürecin ve "Gözden geçirildi" kaydının sonraki tarihi buradan gelir; tarihi geçen süreç sahibin İşlerim listesinde ve sağlık kontrolündedir.
- `documents.flow_days` (varsayılan `{"in_check": 5, "in_review": 5}`; 1–90 gün): Kontrolde ve Onayda bekleme hedefi. Aşılınca bekleyen kişiye ve hazırlayana bir kez bildirim gider (olay: `document.overdue`).
- `documents.retention_start` (`archive` varsayılan, `effective`): arşiv saklama süresinin arşiv gününden mi, son revizyonun yürürlük tarihinden mi sayılacağı. Süresi dolan arşiv dokümanının imha veya süre uzatma kararı dört gözle verilir (olay: `document.disposal`).
- `documents.attestation_renewal` (`ask` varsayılan, `auto`, `off`): okundu beyanı istenmiş dokümanın yeni revizyonunda taslak kampanya açılıp açılmayacağı (olay: `document.attestation_renewal`, Yöneticilere).
- `cmdb.sync_max_age_days` (1–30; varsayılan 3): son başarılı CMDB senkronu bundan eskiyse veya son çalıştırma sorunluysa sağlık kontrolünde görünür ve Yöneticilere günde bir bildirim gider (olay: `cmdb.sync_stale`).
- `cmdb.rules` destek bitişi kurallarında `warning_days` varsayılanı 90 gündür. Kurulumda yazılmış ve hiç değiştirilmemiş eski değer (0) bir kez 90'a çekilir; sizin değiştirdiğiniz değer korunur. Yeni kural riski ve açık riske eklenen CI risk sahibine bildirilir (olay: `cmdb.exposure`).
- `cmdb.servicenow` (alan eşlemesi) ve `cmdb.mcp` (MCP aracı ve argümanları) kaydedilirken biçimleri doğrulanır; hatalı yapı senkronda değil kayıtta reddedilir.

Tedarikçi değerlendirme ve anket sıklıkları `review.cadence_months` ve `survey.cadence_months` parametrelerindedir. Değer kritiklik seviyesi → ay eşlemesidir (ör. `{"critical": 6, "important": 12, "standard": 24}`): seviyeler `critical`, `important`, `standard`; ay 1–60 arası tamsayı. Yazılmayan seviye takvime girmez; boş eşleme, bilinmeyen seviye veya geçersiz ay kaydedilmez. Yaklaşan iş penceresi `schedule.warning_days` (1–365 gün) parametresindedir. Anket sonucunda bir tedarikçi için risk sinyali oluşması için gereken en az yanıt `survey.signal_min_responses` (1–100; varsayılan 3) parametresindedir.

Performans ve anket süreci için kurumun seçebileceği diğer değerler:
- `sla.missed_event` (varsayılan `true`): hedefi tutmayan SLA ölçümü Performans Olayları'na kendiliğinden "SLA ihlali" olayı yazar. `false` yapılırsa olay yazılmaz; iş sahibine ve ilişki sahibine bildirim yine gider.
- `review.require_all_criteria` (varsayılan `true`): performans değerlendirmesi tüm etkin kriterler puanlanmadan tamamlanamaz. `false`: en az bir puan yeter.
- `review.approval_outcomes` (varsayılan `["improve", "warning", "exit"]`): hangi sonuç kararında değerlendirmenin değerlendiren dışındaki bir Tedarikçi Yöneticisi veya Yönetici onayını bekleyeceği. Değerler `continue` (Devam), `improve` (Geliştirme planı), `warning` (Uyarı), `exit` (Çıkış önerisi); boş liste `[]` onay adımını kaldırır.
- `survey.reminder_days` (0–30; varsayılan 3): açık anket kampanyasında yanıtlamamış davetliye kapanıştan kaç gün önce hatırlatma gideceği; 0 hatırlatmayı kapatır.

Bu süreçlerin bildirim olayları (Yönetim → Bildirimler): `sla.missed`, `review.approval`, `survey.invited`, `survey.reminder`.

Risk parametreleri:
- `risk.levels`: seviye sınırları, ör. `{"low": 4, "medium": 9, "high": 16, "critical": 25}`. Dört anahtar da olmalı; değerler 1'den başlayıp kesin artmalı, kritik 25 olmalıdır. Kaydedince bütün risklerin seviyesi yeni sınırlarla yeniden hesaplanır ve denetim izine `RELEVEL` yazılır.
- `risk.default_appetite`: iştah beyanı olmayan kategorideki yeni riskin iştah eşiği (1–25; varsayılan 9). Beyan değişikliğini mevcut risklere **İştah Beyanları → Risklere uygula** ile siz uygularsınız.
- `risk.max_mitigation_pct`: değerlendirmede önlemlerin toplam katkısının üst sınırı (%1–100; varsayılan 80).
- `risk.mitigation_weights`: önlem katkı ağırlıkları ve kısmen etkili önlemin aldığı oran, ör. `{"low": 20, "medium": 40, "high": 60, "partial_pct": 50}` (tamsayı %, 1–100; düşük ≤ orta ≤ yüksek). Yeni değerlendirmeler ve önizleme bu değerleri kullanır; kayıtlı değerlendirmeler değişmez.
- `risk.above_tolerance_acceptance`: artık riski kategorinin toleransını aşan riskin kabulü. `block` (varsayılan) kabulü engeller, risk işlenir; `senior_approval` kabulü değerlendirmeyi yapandan farklı bir Yöneticiye ve üst yönetim onayının dayanağına bağlar.
- `risk.review_months`: seviyeye göre en uzun gözden geçirme aralığı (ay, 1–36; varsayılan `{"critical": 3, "high": 6, "medium": 12, "low": 12}`, kritik ≤ yüksek ≤ orta ≤ düşük). Yeni riskin varsayılan gözden geçirme tarihi, kabulde ve "Gözden geçirildi" kaydında en geç sonraki tarih buradan gelir.
- `risk.review_notice_days`: gözden geçirme tarihinden kaç gün önce risk sahibine bildirim gider (1–90; varsayılan 14).
- `kri.grace_days`: KRİ ölçüm dönemi bittikten sonra ölçüm için tanınan ek süre (0–60 gün; varsayılan 10); aşılınca ölçüm gecikmiş sayılır.
- `rcsa.divergence_threshold`: öz değerlendirmenin resmî değerlendirmeden "sapan" sayıldığı puan farkı (1–24; varsayılan 6).
- `rcsa.finding_due_days`: öz değerlendirmeden açılan bulgunun hedef süresi (1–365 gün; varsayılan 60).
- `rcsa.reminder_days`: öz değerlendirme son tarihinden kaç gün önce yanıt vermeyenlere hatırlatma gider (1–30; varsayılan 3).
- `loss.notify_threshold`: Yöneticilere ve risk sahibine bildirilen kayıp olayının TL karşılığı net kayıp eşiği (varsayılan 1.000.000; 0 her kayıplı olayı bildirir).
- `loss.analysis_days`: kök nedeni yazılmadan açık kalan kayıp olayının sağlık kontrolüne düştüğü gün (1–365; varsayılan 30).
- `quant.iterations`: nicel analizde benzetim sayısı (1.000–50.000; varsayılan 10.000).
- `quant.portfolio_max`: Risk Panosu portföyüne giren en çok risk (1–100; varsayılan 25).

Veri yönetişimi göstergelerinin hedefleri `datagov.kpi_targets`, kataloglanma oranında sayılan CMDB sınıfları `datagov.catalog_ci_classes` parametresindedir. Kritiklik seviyeleri ve gizlilik sınıflarının tanımları ise parametre değil, **İş Sözlüğü → [Kritiklik ve gizlilik tanımları](#/glossary/levels)** ekranında düzenlenir ve kurumun veri politikası dokümanına bağlanır.

## Ana veri ekranları

Yönetim menüsündeki diğer ekranlar: **Tedarikçi Tipleri**, **Değerlendirme Kriterleri**, **Kişisel Veri Kategorileri** (KVKK keşif sözlüğü), **İlgili Kişi Grupları**, **İçe Aktarım Kayıtları**, **CMDB Senkron Çalıştırmaları**.

## Toplu aktarım

**Yönetim → Aktarım** Excel (XLSX) veya CSV ile içe ve dışa aktarır:

1. Kayıt türünü seçin, **Şablonu indir** ile başlıkları alın.
2. Dosyayı yükleyin ve **Dene (kayıt yazmaz)** ile sonucu görün: kaç kayıt eklenecek, güncellenecek, hangi satırlarda hata var. Deneme kayıtları gerçekten yazar ve sonunda tümünü geri alır; böylece benzersizlik, kurallar ve kod üretimi uygulamadaki sonucu verir. Eklenecek kayıtların numarası denemede gösterilmez.
3. Sonuç doğruysa **Uygula**. İçe Aktarım Kayıtları listesinde her çalıştırma **Deneme (yazılmadı)** veya **Uygulandı** olarak görünür.

Var olan kayıtta yalnızca boş alanlar doldurulur; platformda girilmiş değer korunur. Kodlar yalnızca var olan kaydı bulmak için okunur. **Tedarikçi ve risk tabloları (tek Excel)** birimleri, tedarikçi türlerini, katalog kalemlerini, tedarikçileri ve kişilerini, kaynak referanslarını, angajmanları, sorumlulukları, sözleşmeleri, SLA tanımlarını ve ölçümlerini, performans olaylarını, riskleri ve risk faaliyetlerini (14 sayfa; okuma yetkiniz olanlar) tek dosyada verir. Risk Kaydı ve Risk İşleme Faaliyetleri içe de aktarılır: risk şirket ve başlığıyla (şirket boşsa `core.default_company`), faaliyet risk ve başlığıyla tanınır. Bu dosya yedek değildir: denetim, kontrol, doküman, süreklilik, veri yönetişimi ve KVKK kayıtlarını içermez. Bütün verinin yedeği her gece alınan veritabanı yedeğidir (aşağıdaki zamanlanmış işler tablosu); tek kaynağın verisi aynı paneldeki listede **Excel** veya **CSV** düğmesiyle alınır. Dışa aktarımda her sayfaya en çok 5.000 kayıt yazılır; aşılırsa indirme sonrası **Dışa aktarım kesildi** uyarısı çıkar, Excel dosyasına eksikleri sayan bir **Uyarı** sayfası eklenir ve denetim izine kesilme yazılır.

Başka kayda bağlanan sütunlara (ör. *Tedarikçi (kod veya ad)*, *Birim (kod veya ad)*) kaydın **kodunu** veya **adını** yazın. Kayıt numarasıyla bağlamak için `#12` biçimini kullanın. Düz sayı (ör. `12`) kayıt numarası sayılmaz, kod veya ad olarak aranır. Böylece adı "12" olmayan bir hücre yanlışlıkla 12 numaralı kayda bağlanmaz. Dışa aktarılan dosyada kodu olmayan bağlar `#12` biçiminde yazılır ve aynı dosya geri yüklenebilir.

## Standart kütüphanesi

**Uyum → Standart Kütüphanesi**:

- **Kur:** tam metniyle dağıtılabilen paketler (NIST SP 800-53, NIST CSF 2.0, KVKK, GDPR). Kaynak adresi ve dosya özeti (SHA-256) kayıtlıdır; yeni sürüm gelince düğme **Güncelle** olur ve kurumun uygulanabilirlik kararları korunur.
- **Lisanslı metni içe aktar:** ISO, TS EN, PCI DSS, CIS gibi telifli standartları kurumun lisanslı kopyasından Excel/CSV ile yükleyin. Kısmi metin yüklemeyin.
- Kurulan standart başvuru amaçlıdır; uyum panosunda sayılması için standart ekranında **Uyum kapsamına al**'a basın.
- **Çapraz eşleme içe aktar** ve **Eşleme çalışma alanı:** standartlar arası madde ilişkileri.

## Denetim izi

**Yönetim → Denetim İzi** her yazma işlemini kim, ne zaman, hangi kayıtta, neyi değiştirdi bilgisiyle gösterir. Güncellemelerde değişen alanların **önceki** ve **yeni** değeri birlikte yazılır. Başarılı giriş (`LOGIN`), başarısız giriş (`LOGIN_FAILED`, var olmayan kullanıcı adı denemesi dahil) ve çıkış (`LOGOUT`) da izdedir; giriş yöntemi ve istemci adresi açıklamada görünür. Kayıtlar değiştirilemez; gizli alanlar maskelenir. Denetçi ve Tedarikçi Yöneticisi de okuyabilir.

Sonuçlanmış kayıtlar veritabanında kilitlidir: tamamlanan imha çalıştırması ve kalemleri, yanıtlanan veya reddedilen ilgili kişi başvurusu, kapatılan kişisel veri ihlali, tamamlanan performans değerlendirmesi ve puanları güncellenemez ve silinemez. Bu kilit veritabanına doğrudan erişimde de geçerlidir.

## Yol haritası

**Yönetim → Yol Haritası** platformun modül ve faz bazında planını gösterir. "Bilgi bekleniyor" maddeleri kurumdan bilgi veya onay gelince ilerler. **+ Kurum maddesi** ile kendi isteklerinizi ekleyebilirsiniz.

## Yalnızca Yöneticinin yapabildikleri

- Bulgu riskini kabul etmek (bulgu durumu "Kabul edildi") ve katılmama yanıtına karar vermek.
- SoA'yı onaylamak (değiştirilemez SoA sürümü) ve denetçi yetkinlik kayıtlarını tutmak.
- Kontrol ve kontrol hedefi kütüphanesini düzenlemek; manuel kontrollerde görev üretimini açmak ([Kontrol Görevleri](#/control-tasks) → Görev ayarları).
- CMDB öğelerini elle düzenlemek; şirket, birim, süreç ve politika ana verisi.
- Risk iştahı ve risk kriterleri.
- Okundu beyanı kampanyaları.

## Kontrol listesi: aylık

- [GRC Sağlık Kontrolü](#/health) ekranındaki yüksek önemli maddeleri gözden geçirin.
- [Kontrol Görevleri](#/control-tasks) → **Geciken** sekmesinde süresi geçmiş icraları kontrol sahipleriyle konuşun.
- Bildirimler kutusunda hata alan ileti var mı bakın.
- [Zamanlanmış İşler](#/jobs) ekranında hata veren veya geciken iş olmadığını, ayın geri yükleme denemesinin başarılı olduğunu doğrulayın.
- [Platform Erişim Gözden Geçirmesi](#/platform-access) → Güncel erişimler: işaretli hesapları (uzun süredir giriş yok, süresi geçmiş, birimsiz) inceleyin; ayrılan çalışanları devre dışı bırakın.
- Süresi dolacak dış denetçi hesaplarını kontrol edin.
- Sağlık kontrolünde kişi alanı maddeleri (kullanıcıya bağlı olmayan değer, devre dışı kullanıcıya atanmış açık kayıt) boş mu bakın; ayrılan çalışanların işlerini devredin.
