# Denetçi kılavuzu

> Kimler için: iç denetçiler, uyum testlerini yapanlar ve dış denetçiler (rol: Denetçi).

Denetçi tüm kayıtları okur; denetim, kontrol testi sonucu, bulgu, kanıt ve kanıt talebi, sertifika ve denetim evreni kayıtlarını yazar. Düzeltici faaliyetin etkinliğini doğrular. Diğer kayıtlarda (tedarikçi, risk, doküman vb.) salt okurdur.

**Üçüncü hat bağımsızlığı.** Yükümlülük envanteri ve erişim gözden geçirmesi kampanyaları ikinci hat (uyum fonksiyonu) işidir; bunları **Uyum Sorumlusu** veya Yönetici yazar. Denetçi bu kayıtları okur, test eder ve atandığı erişim gözden geçirmesinde karar verir. Kurum küçükse ve Denetçinin de yazması isteniyorsa Yönetici `roles.auditor_second_line` politikasını açar.

**Test sıklığı.** Kontrolün "Test durumu" kontroldeki **test sıklığından** hesaplanır (boşsa icra sıklığından). Günlük icra edilen bir kontrolü çeyreklik örneklemle test ediyorsanız kontrol formunda test sıklığını "Üç aylık" yaptırın; böylece kontrol ertesi gün "testi geciken" görünmez.

## Denetim yaşam döngüsü

### 1. Yıllık plan

**Denetim → [Denetim Planı](#/audit-plan)** risk bazlı yıllık iç denetim planıdır. Denetim evrenindeki birimler (süreç, şirket, tedarikçi, uygulama, yönetim sistemi) öncelik puanına göre sıralanır:

- doğal risk (8–40) + bağlı en yüksek açık risk (0–30) + açık bulgular (0–15) + son denetimden geçen süre (0–15).

Ağırlıklar `audit_plan.weights` parametresindedir; ekran altındaki not geçerli ağırlıkları yazar. Risk ve bulgu sinyali birimin türüne göre okunur: süreçte sürecin kontrolleri, tedarikçide tedarikçinin riskleri, **birimde** birime bağlı riskler ve birimin kontrollerinin/süreçlerinin bulguları, **yönetim sisteminde** (standart) maddelere ve eşli kontrollere bağlı bulgu ve riskler, **uygulamada** CMDB kaydına bağlı riskler. Uygulama türündeki birimi formdaki **CMDB kaydı** alanıyla bağlayın (CMDB modülü açıksa); "Diğer" türü yalnızca doğal risk ve gecikmeyle puanlanır.

Taslak plana kalemleri **Öncelikli birimleri ekle** ile veya tek tek ekleyin. Öneriye denetimi gelen ya da puanı en az `min_score` olan birimler girer, bir seferde en çok `max_items` kalem eklenir (`audit_plan.selection`). Süresi yazılmamış kalem `default_days` adam-gün sayılır.

**Kapasite.** Plan ekranı planlanan iş yükünü (adam-gün) kapasiteyle karşılaştırır. Yük kapasiteyi aşıyorsa uyarı çıkar ve Yönetici planı ancak **onay notuna** aşımın gerekçesini (en az 10 karakter) yazarak onaylayabilir; not ve rakamlar plan kaydına ve denetim izine yazılır.

**Program hedefleri ve gözden geçirme (ISO 19011).** **Planı düzenle** ile programın hedeflerini ve risklerini yazın (onaylı planda yalnızca program riskleri ve notlar değişir). Onaylı veya kapanmış planda **Program gözden geçirmesi** (en az 20 karakter): hedeflere ulaşıldı mı, riskler gerçekleşti mi, kapasite yetti mi, neyi iyileştireceğiz. Son gözden geçirme plan ekranında, hepsi denetim izinde kalır. Denetçilerin standart bazında yetkinlik kayıtları **Denetçi yetkinlikleri** ekranındadır (kaydı Yönetici açar). Ayrı bir "onaya gönder" adımı yoktur: taslak planı **Yönetici** (denetim komitesi kararıyla) **Planı onayla** düğmesiyle onaylar. **Planı hazırlayan onaylayamaz**; planı bir Yönetici hazırladıysa başka bir Yönetici onaylar. Boş plan onaylanmaz. Plan kalemleri **Denetim aç** ile denetime dönüşür ve gerçekleşme izlenir.

Planın durumu yalnızca bu düğmelerle değişir (Taslak → Onaylı → Kapalı):

- **Taslak** planda kalem eklenir, çeyrek ve gün değiştirilir.
- **Onaylı** planda kapsam donar: yeni kalem eklenmez, kalemin yalnızca durumu (Planda, Ertelendi, İptal) değişir. Kapsam değişikliği yeni plan onayı ister. Denetimi açılmış kalem ertelenmez veya iptal edilmez; gerekiyorsa denetimi iptal edin. Ertelenen veya iptal edilen kalemden denetim açılmaz.
- Yıl sonunda **Planı kapat** gerçekleşmeyi ve ertelenen kalemleri anlatan bir kapanış notu ister. Kapalı planın kalemleri değişmez.

### 2. Denetimi kurmak

Denetim ekranında kapsamı belirleyin: standartlar ve maddeler, süreçler, tedarikçi (tedarikçi denetimiyse). Ayrı bir düğme yoktur: kapsamı kaydettiğinizde **Test planı** sekmesi kapsamdaki maddeleri kendiliğinden kontrol başına gruplar: her kontrol bir kez test edilir ve sonucu eşlendiği tüm standart maddelerine sayılır (entegre denetim). Kontrolü olmayan maddeler ilişkilerine göre soru gruplarına ayrılır.

**Ekip tarafsızlığı ve yetkinliği.** Özet sekmesi baş denetçi ve ekipteki kişileri (virgül veya noktalı virgülle ayrılmış adlar) platform kullanıcılarıyla eşler ve şunları uyarır: denetlenen sürecin sahibi veya biriminin çalışanı, kapsamdaki kontrolün sahibi veya uygulayıcısı, denetlenen tedarikçinin ilişki sahibi, denetlenenler arasında da yazan kişi. Platform kullanıcısı olan ekip üyesinin kapsamdaki standart için geçerli yetkinlik kaydı yoksa, baş denetçinin "Baş denetçi" yetkinliği yoksa ayrıca not düşülür. `audit.independence` parametresi `warn` (varsayılan) iken bunlar uyarıdır; `block` yapılırsa tarafsızlık çakışması giderilmeden denetim başlatılamaz ve tamamlanamaz.

**Denetimi başlat** ile denetim "devam ediyor" olur. Başlatılmamış (planlanan) denetime test sonucu yazılmaz (`audit.results_require_start`). Durum geçişleri `audit.transitions` tablosundadır: varsayılan olarak yalnızca planlanan denetim iptal edilir, devam eden denetim tamamlanır, tamamlanan kapanır; tabloda olmayan geçiş reddedilir ve düğmeler tabloya göre görünür. Çalışma alanında aynı kapsamın önceki denetimleri ve kontrol başına geçmiş sonuçlar görünür.

### 3. Kanıt istemek

- **Plan kontrolleri için kanıt iste** veya kontrol satırından **Kanıt iste**. Talep kontrol başına açılır ve kanıtın sayılacağı tüm standart maddelerini listeler; böylece aynı kanıt farklı standartlar için tekrar istenmez.
- Kişi yeni dosya yükler veya mevcut güncel kanıtı gösterir. Siz **Kabul et** veya gerekçeyle **İade et**. Kanıt denetime ve kontrole **kabulde** bağlanır; teslim edilip incelenmemiş veya iade edilmiş kanıt test planında "güncel kanıt" sayılmaz. İade edilen kanıt yeniden teslimde aday listesinde görünür. Talep ekranı incelediğiniz dosyanın **sürümünü**, SHA-256 özetinin başını ve **İndir** bağlantısını gösterir.
- **Kabul et** o anki son sürümü ve özetini talebe **dondurur** ("Kabul edilen sürüm"). Kanıta sonradan yeni sürüm yüklenmesi kabulü değiştirmez; raporda ve arşivde kabul ettiğiniz sürüm görünür. Siz incelerken kanıta yeni sürüm yüklendiyse kabul reddedilir; ekranı yenileyip yeni sürümü inceleyin.
- Kanıtı kişinin yerine siz yüklediyseniz (Teslim eden: siz) kabul/iade kararını **başka bir denetçi** verir; teslim ettiğiniz talep İşlerim'deki inceleme listenize düşmez.
- Bir denetimde aynı kontrol için açık (istendi, teslim edildi, iade edildi) ikinci talep açılmaz; mevcut talebi kullanın.
- Mevcut kanıtı gösterirken kanıt **güncel** ve geçerlilik sonu geçmemiş olmalı, talebin kontrolüne bağlı olmalıdır. Geçerlilik sonu geçen kanıt her sabah kendiliğinden **Süresi doldu** olur.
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

Kâğıt **Gözden geçirmeye gönder** dendiğinde kontrolün bu denetimdeki son test sonucuna bağlanır (ekranda **Bağlı test sonucu**). Kâğıttaki sonuç test sonucuyla çelişiyorsa (ör. kâğıtta "Başarısız", testte "Başarılı") kâğıt gönderilemez ve çalışma kâğıtları sekmesinde **Test sonucuyla çelişiyor** işareti görünür. Başka denetimin veya başka kontrolün test sonucu bağlanamaz.

### 6. Bulgular

Başarısız sonuçtan veya **+ Bulgu** ile bulgu açın: başlık, önem, madde, kontrol, sahip, hedef tarih. Yüksek ve kritik bulguda hedef tarih zorunludur. Başarısız testten kendiliğinden açılan bulgunun hedef tarihi öneme göre `finding.due_days` parametresinden gelir (varsayılan kritik 15, yüksek 30, orta 60, düşük 90 gün) ve kontrol sahibine *Bulgu sahibi atandı* bildirimi gider.

- **Yanıt iste:** bulgu sahibinden yönetim yanıtı istenir (katılıyorum / kısmen / katılmıyorum ve gerekçe); yanıt süresi `finding.response_days` (varsayılan 14 gün). Süre geçerse sahibine her sabah *Bulgu yönetim yanıtı gecikti* hatırlatması gider. Sahip yanıt verince size *Bulguya yönetim yanıtı verildi* bildirimi gelir.
- **Katılmama yanıtı:** sahip "Katılmıyorum" derse bulgu Yönetici kararına yükselir (`finding.disagreement_escalation`); Yöneticilere *Bulguya katılınmadı, Yönetici kararı* bildirimi gider ve kayıt İşlerim'de **Kararımı bekleyen katılmama yanıtları** listesine düşer. Yönetici bulgu ekranında gerekçeyle **Bulguyu sürdür** (bulgu açık kalır) veya **Riski kabul et** (bulgu "kabul edildi") der; karar sahibine ve bulguyu açana bildirilir.
- **Kök neden:** bulgu kök nedeni yazılmadan kapanmaz (ISO 9001 md. 10.2.1); kapatma penceresinde **Kök neden** alanı vardır. Hangi önemlerde zorunlu olduğu `finding.closure_requires_root_cause` parametresindedir (varsayılan tüm önemler).
- **Bulgu etkisi:** bulgunun maddesi ve kontrolünün eşlendiği maddeler doğrudan; eşdeğer ve kapsayan maddeler kesin; kesişen ve kapsanan (üst küme ilişkisindeki) maddeler olası etkilenir. **İlgili** ilişki etki sayılmaz; bulgu ekranında ayrı "İlgili" düzeyinde yalnızca yönlendirme için listelenir. Bulgu ekranında hangi standartların hangi maddelerinin etkilendiğini görürsünüz.
- Bulgu, açık düzeltici faaliyeti varken kapanmaz; kapatmak için kapanış notu gerekir. Bulgu riskinin kabulü yalnızca Yöneticidedir.
- Kapalı bulguyu **Yeniden aç** ile açarken en az 10 karakterlik **yeniden açma gerekçesi** yazılır. Yeniden açma önceki kapanış notunu ve DÖF'süz kapanış gerekçesini temizler, ama silinmez: her kapanış, kabul ve yeniden açma bulgu ekranındaki **Kapanış geçmişi** bölümünde değiştirilemez kayıt olarak kalır (kim, ne zaman, hangi not).
- Yüksek ve kritik bulgu, tamamlanmış (etkinliği doğrulanmış) bir DÖF olmadan ancak **DÖF'süz kapanış gerekçesi** (en az 20 karakter) yazılarak kapanır. Gerekçe bulguda ayrı alanda saklanır ve raporda görünür. Hangi önemlerin gerekçe isteyeceği `finding.closure_requires_action` parametresindedir.

### 7. Düzeltici faaliyetin (DÖF) etkinliğini doğrulamak

Sahip faaliyeti "doğrulama"ya gönderdiğinde İşlerim'e düşer. Etkinliği inceleyin ve **Etkinliği doğrula** veya **İade et** deyin. **Faaliyet sahibi kendi faaliyetini doğrulayamaz.**

- **İade et:** etkinlik doğrulanamadıysa neyin eksik olduğunu yazın (en az 10 karakter). Faaliyet "Üzerinde çalışılıyor" durumuna döner, gerekçe faaliyette görünür ve sahibine *Düzeltici faaliyet doğrulamadan iade edildi* bildirimi gider. Doğrulamadaki faaliyet başka yolla geri alınamaz.
- **Yeniden test:** doğrulama penceresinde kontrolün, faaliyet açıldıktan sonra yapılmış **başarılı** test sonucunu seçebilirsiniz. `action.verification_requires_test` parametresinde yazan önceliklerde (varsayılan boş) bu seçim zorunludur.
- Faaliyetin **türü** (düzeltme, düzeltici, önleyici) ve **etkinlik kontrol tarihi** (etkinliğin ne zaman yeniden bakılacağı) faaliyet formundadır.

### 8. Rapor ve tamamlama

**Rapor** düğmesi denetim raporunu gösterir: kapsam, sonuçlar, bulgular, görüş. Test sonuçları tablosunda test tarihi, örnek büyüklüğü, istisna sayısı ve sunulan kanıtların sürümleri (SHA-256 özeti üzerine gelince) yer alır; test planı dışında test edilen kontroller **Plan dışı test edilen kontroller** bölümünde ayrıca listelenir. Denetim açıkken rapor **canlı taslaktır**; kayıtlar değiştikçe değişir ve dipnotta bunu söyler. Yönetici özetini bu aşamada düzenleyin (yapay zekâ açıksa **Özet taslağı oluştur**), **Yazdır / PDF** ile çıktı alın.

**Tamamla** penceresi planda olup bu denetimde test sonucu girilmemiş kontrolleri listeler. Böyle kontrol varsa **Test edilmeme gerekçesi** (en az 20 karakter; ör. "süre yetmedi, bir sonraki denetime aktarıldı") yazmadan denetim tamamlanmaz (politika `audit.untested_requires_reason`). Gerekçe raporda **Kapsam sınırlaması** bölümünde test edilmeyen kontrollerle birlikte görünür; sonradan **Düzeltme kaydet** ile düzeltilebilir.

**Tamamla** denetimin planını dondurur ve raporu **1. sürüm** olarak saklar. Sonuçlanmış denetimde **Test planı** sekmesi dondurulmuş planı gösterir; kontrol eşlemelerindeki sonraki değişiklikler (sonradan eşlenen veya pasifleşen kontrol) bu denetime yansımaz. Sürümün içeriği SHA-256 özetiyle mühürlenir; rapor ekranı özetin tuttuğunu ("Mühür doğrulandı") gösterir ve sonraki açılışlarda canlı veri yerine bu sürümü verir.

**Raporu yayımla:** mühürlü rapor ekranında görüntülenen sürümü dağıtım listesiyle yayımlar. Her satıra bir alıcı yazın: platform kullanıcısının kullanıcı adı veya kurum dışı alıcının adı (ör. "Denetim Komitesi"). Sürüm, SHA-256 özeti, alıcılar ve not değiştirilemez dağıtım kaydına yazılır ve raporun **Dağıtım** bölümünde görünür; platformdaki alıcılara *Denetim raporu yayımlandı* bildirimi gider.

Sonuçlandırılmış (tamamlanmış veya kapanmış) denetimde ad, amaç, tarihler, kişiler, sonuç, görüş ve yönetici özeti **Düzenle** ile değişmez. Bir hata fark ederseniz denetim kartında **Düzeltme kaydet** düğmesini kullanın: alanı seçin, yeni değeri ve en az 20 karakterlik gerekçeyi yazın. Önceki ve yeni değer değiştirilemez düzeltme kaydına yazılır (**Düzeltmeler** sekmesi) ve rapor yeni sürüm olarak saklanır. Rapor ekranındaki sürüm düğmeleriyle eski sürümleri görebilirsiniz.

## Denetim arşivi

**Denetim → [Denetim Arşivi](#/archive)**: madde kodu (ör. `A.5.19`, `8.3.4`) veya konu (ör. "yedekleme", "erişim") yazın. Hangi denetimde hangi kontrolün test edildiğini, sonucunu ve sunulan kanıt sürümünü görürsünüz. Arşiv yalnızca okur.

Başlangıç ve bitiş tarihi süzgeci denetimlere (dönemi aralıkla kesişenler), test sonuçlarına, bulgulara ve kanıtlara (kayıt tarihi) birlikte uygulanır. Sonuç çoksa ekran hangi bölümlerde (denetimler, test sonuçları, kanıtlar, bulgular…) en yeni kayıtların gösterildiğini söyler; aramayı daraltın.

## Uyum çalışmaları

- **Uyum Panosu:** kontrol testlerine dayalı kapsama, test tamamlanma ve başarı oranı. Sertifikasyon kararı değil, ön göstergedir.
- **Uygulanabilirlik Bildirimi (SoA):** standart ekranından; CSV ve yazdırma. Uygulanabilir maddeye **dahil etme gerekçesi**, kapsam dışı maddeye hariç tutma gerekçesi yazılır (madde → **Uygulanabilirlik**). Test sıklığı geçmiş kontrolün eski başarılı sonucu yeterli sayılmaz; madde "Kısmen" olur ve kontrolde **test gecikti** yazar (`soa.stale_tests_partial`). Yönetici **SoA'yı onayla** ile o anki hâli değiştirilemez sürüm olarak saklar (SHA-256); sürüm düğmeleriyle onaylı sürümler açılır, sonradan değişen SoA'da "son onaylı sürümden bu yana değişti" uyarısı çıkar.
- **Sertifikalar:** belge, kapsam, geçerlilik ve gözetim denetimi tarihleri. Gözetim tarihi düzenleme ile bitiş arasında olmalıdır; **Son denetim** yalnızca belgelendirme türündeki denetim olabilir. Belgelendirme denetimi tamamlanınca aynı standart ve şirketin etkin sertifikasına son denetim olarak kendiliğinden bağlanır. Bitiş tarihi geçen sertifika her sabah **Süresi doldu** olur; sahibine bir kez bildirim gider, hatırlatmalar durur.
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
- **Kısıtlı** kanıtı görmez, indiremez; test sonucunda "Kısıtlı kanıt" olarak görünür. Kanıtı yükleyen, Denetçi veya Yönetici kanıt ekranında gerekçeyle **Dış denetçiye aç** derse kanıt yalnızca bağlı olduğu ve dış denetçinin atandığı denetimlerde görünür; **Dış denetçiye kapat** ile geri alınır. Her değişiklik denetim izine yazılır.
- Okuduğu her liste, kayıt, bağlam ve rapor denetim izine `READ` olarak yazılır (indirme ayrıca `DOWNLOAD`); `audit.external_read_log` ile kapatılabilir.
- Standartların SoA'sını yalnızca `audit.external_soa` açıksa ve standart atandığı denetimin kapsamındaysa görür (denetim özetindeki **SoA** bağlantısı); yalnızca atandığı denetimlerin kontrolleri listelenir, istisnalar gösterilmez.
- Hesabın bitiş tarihi vardır; tarih geçince giriş yapılamaz. Bitişten önce (`platform_access.flag_days` → `expiring`) hesabın sahibine ve Yöneticilere bir kez hatırlatma gider.
- Rol ve yetki matrisini ve denetim ekibinin tarafsızlık uyarılarını göremez.
