# Risk yönetimi (ISO 31000)

> Menü: Risk yönetimi. Kimler için: risk sahipleri, risk yönetimi ekibi, birim yöneticileri.

Kurumun tüm riskleri — operasyonel, bilgi güvenliği, tedarikçi, uyum, CMDB kaynaklı teknik riskler, müşteri riskleri — **tek risk kaydında** tutulur. Her risk bir şirkete (kendi grup şirketimiz veya müşterimiz) bağlıdır; Risk Panosu'nda şirket seçerek ayırabilirsiniz.

## Süreç

| ISO 31000 adımı | Platformda |
|---|---|
| Bağlam ve kriterler | Risk Kriterleri (olasılık/etki ölçekleri), Risk İştahı (kategori bazında, dört göz onaylı) |
| Tanımlama | Risk Kaydı: neden → olay → etki, risk türü (tehdit/fırsat), kategori, şirket, birim, süreç |
| Analiz ve değerlendirme | Değerlendirme: içsel risk, kontrol katkısı, artık risk; iştah ve toleransla karşılaştırma |
| İşleme | Strateji (azalt, kaçın, paylaş, üstlen, fırsatı değerlendir) ve Risk İşleme Faaliyetleri (etkinliği doğrulanarak kapanır) |
| İzleme ve gözden geçirme | Gözden geçirme tarihi ve kaydı, Risk Değerlendirme Dönemleri, Anahtar Risk Göstergeleri (KRİ) |
| Kayıt ve raporlama | Değiştirilemez değerlendirme ve kararlar, ısı haritaları, Risk Panosu, tarihli Risk Raporu |

## Risk kategorileri

Risk, senaryo, iştah beyanı ve anket sorusundaki kategori listesi `risk.categories` politikasındadır (Yönetim → Politika Parametreleri, K-075). Varsayılan liste 15 kategoridir (Uyum, Mali, Operasyonel, Bilgi güvenliği … Diğer). Her kategorinin bir **kodu**, bir **adı** ve **etkin** işareti vardır:

- Kurum yeni kategori ekleyebilir ve adları değiştirebilir. Ad formlarda, süzgeçlerde, Risk Panosu'nda, risk raporunda, iştah beyanlarında, İşlerim'de, GRC Takvimi'nde ve dışa aktarımda görünür.
- Bir kez kaydedilmiş ya da kayıtlarda kullanılan kategori listeden **silinemez**, yalnızca **pasif** yapılır. Yerleşik 15 kod da listede kalır, çünkü diğer modüller bu kodlarla risk açar.
- Pasif kategori yeni kayıtta ve kategori değişikliğinde seçilemez. Mevcut kayıt kategorisini korur; formda "(pasif)" ekiyle görünür. Diğer modüllerin kendiliğinden açtığı riskler (CMDB, istisna, veri varlığı, anket sinyali) pasif olsa da kendi kategorisiyle açılır.
- Excel aktarımında kategori sütununa adı veya kodu yazılabilir.

## İştah beyanı

**Risk İştahı → + Yeni** (Yönetici): kategori, iştah eşiği ve tolerans sınırı (1–25; tolerans iştahtan düşük olamaz), isteğe bağlı **yıllık kayıp iştahı (TL)**, beyan metni, yönetim kararının dayanağı (ör. "YK kararı 2026/14") ve gözden geçirme tarihi.

- **Dört göz:** yeni beyan **Taslak** kaydedilir ve henüz etki doğurmaz. Hazırlayandan farklı bir Yönetici beyanı açıp **Onayla** der (ya da gerekçeyle **İade et**). Onaylayan ve onay tarihi onaydan yazılır. Onay bekleyen beyanlar öteki Yöneticilerin İşlerim'inde "Onayımı bekleyen risk iştahı beyanları" olarak görünür ve bildirim gider.
- **Değişiklik:** onaylı beyanda **Değişiklik öner** ile yeni değerleri girersiniz. Yürürlükteki beyan değişmez; öneri, yürürlükteki ve önerilen değerleri yan yana gösterir. Başka bir Yönetici **Onayla** derse yeni sürüm yürürlüğe girer, **Reddet** derse eski değerler kalır. Öneren **Önerimi geri çek** ile vazgeçebilir. Bir öneri beklerken ikinci öneri yapılamaz.
- **Sürümler:** her onaylı sürüm değiştirilemez kayıttır ve beyan ekranının "Sürümler" bölümünde (kim hazırladı, kim onayladı, ne zaman) listelenir.
- **Gözden geçirme tarihi** GRC Takvimi'nde "Risk iştahı gözden geçirme" olayıdır; tarihi geçen beyan GRC Sağlık Kontrolü'nde listelenir.
- **Tolerans** iştahın üst sınırıdır: artık riski toleransı aşan risk varsayılan olarak kabul edilemez (aşağıda "İşlemek").
- **Yıllık kayıp iştahı (TL)** girilirse nicel analizdeki beklenen yıllık kayıp bununla karşılaştırılır.

Kurulum, demo ve veri taşıma gibi sistem işlemleri beyanı onaylı yazar.

## Risk açmak

1. **Risk Kaydı → + Yeni** veya **Risk Kataloğu**'ndan bir senaryo seçip **Bu senaryodan risk aç**. Pasif senaryodan risk açılmaz; senaryonun olasılık ve etkisi 1–5 arasındadır.
2. Risk ifadesini üç parçada yazın:
   - **Neden:** "Yedekleme işlerinin başarısını izleyen bir kontrol olmaması nedeniyle"
   - **Olay:** "kritik sistem verisinin geri yüklenememesi"
   - **Etki:** "hizmetin 24 saatten uzun kesilmesine ve sözleşme cezalarına yol açabilir."
3. **İfade kalitesi** düğmesi ifadeyi denetler (eksik neden/etki, belirsiz kelimeler) ve öneri verir.
4. Şirket, birim, süreç, kategori, sahip ve tedarikçi (varsa) seçin. Tedarikçisi olmayan risk "etkilenen varlık / hizmet" ister.
5. Gözden geçirme tarihini boş bırakırsanız sistem risk seviyesine göre atar (`risk.review_months`: varsayılan kritik 3, yüksek 6, orta ve düşük 12 ay).

Yeni risk "Kabul edildi" veya "Kapalı" durumunda açılamaz.

**Toplu yükleme:** risk kaydını ve risk işleme faaliyetlerini **Yönetim → Aktarım** ekranından Excel veya CSV ile yükleyebilirsiniz (şablon, deneme, satır sonuçları). Risk şirket ve başlığıyla tanınır (şirket boşsa kurum varsayılanı); faaliyet risk (kod veya ad) ve başlığıyla tanınır. Var olan kayıtta yalnızca boş alanlar doldurulur; yeni kayıtlarda ekrandaki kurallar aynen uygulanır.

## Değerlendirmek

**Değerlendir**: risk ayrıntısındaki olasılık ve etki (1–5) içsel riski verir. Riski azaltan önlemleri ekleyin: her önlem için katkı ağırlığı (varsayılan düşük %20, orta %40, yüksek %60) ve etkinlik (etkili; kısmen etkili = ağırlığın yarısı) seçin. Ağırlıkları ve kısmen etkili oranını Yönetici `risk.mitigation_weights` politikasıyla değiştirir; değerlendirme ekranındaki önizleme aynı değerleri kullanır. Sistem artık riski hesaplar ve kategorinin iştahıyla karşılaştırır. Her değerlendirme **değiştirilemez** bir kayıttır ve o anki iştahı da saklar; risk değiştikçe yeniden değerlendirilir.

- **Önlemin dayandığı kontrol:** Uyum modülü açıksa önlem satırında kontrol seçebilirsiniz (önce riske bağlı kontroller ve son test sonucu listelenir). Kontrol **pasifse** ya da **son testi başarısızsa** o önlemin katkısı sayılmaz; değerlendirme kaydında önlem gerekçesiyle işaretlenir. Kontrole dayanmayan önlem beyan olarak sayılır.
- **Katkının üst sınırı:** önlemlerin toplam katkısı en çok **%80** sayılır (Yönetici `risk.max_mitigation_pct` politikasıyla değiştirebilir). Artık risk önlem beyanıyla sıfırlanamaz. Önizleme sınıra takıldığınızı ve sayılmayan önlemleri gösterir.

**Yeniden değerlendirilmeli** işareti: değerlendirilmiş bir riskte aşağıdakilerden biri olursa risk işaretlenir, nedeni kayda yazılır ve risk sahibine bildirim gider:

- olasılık, etki veya iştah eşiği sonradan değiştirilir (seviye hâlâ eski artık puana dayanır);
- bağlı KRİ kırmızıya geçer;
- riske eşlenmiş bir kontrolün testi başarısız olur;
- riske yeni bir kayıp olayı bağlanır;
- öz değerlendirme (RCSA) resmî değerlendirmeden belirgin biçimde sapar.

Olay riskin son değerlendirmesinden önce öğrenildiyse (o değerlendirmede bilinebilirdi) işaret konmaz. Risk kartında uyarı, İşlerim'de nedeniyle birlikte "Yeniden değerlendirilmeli" etiketi ve GRC Sağlık Kontrolü'nde ayrı satır görünür. Yeni değerlendirme işareti kaldırır.

**İştah eşiği** riskin kategorisine ait onaylı iştah beyanından gelir (onaylı beyan yoksa kurum politikasındaki varsayılan). Eşiği yalnızca **Yönetici** değiştirebilir; diğer roller risk formunda bu alanı görmez. Böylece kişi kendi riskini iştah içine çekemez.

- **Kategori değişirse** eşik yeni kategorinin beyanından gelir; Yönetici aynı kayıtta farklı eşik girerse onunki geçerlidir.
- **İştah beyanı değişirse** mevcut riskler kendiliğinden değişmez. İştah beyanı kaydındaki **Risklere uygula** (Yönetici; diğer roller için **Etkilenen riskler**) eşiği beyandan farklı olan riskleri listeler. Yönetici seçtiği açık ve işlemdeki risklere yeni eşiği uygular: değerlendirilmiş riskler yeniden değerlendirilmeli işaretlenir, sahiplerine bildirim gider, her değişiklik denetim izine yazılır. Kabul edilmiş risk karar kaydıyla kilitlidir; listede görünür, yeniden açıldığında uygulanabilir. Risk ayrıntısı da eşik beyandan farklıysa uyarır.
- **Seviye sınırları** (`risk.levels`: düşük, orta, yüksek, kritik üst puanları) değiştirilince bütün risklerin seviyesi yeni sınırlarla yeniden hesaplanır ve denetim izine yazılır. Sınırlar artan sırada olmalı, kritik 25'te bitmelidir.

Ölçeklerin kurumunuzdaki anlamı **Risk Kriterleri** ekranındadır (ör. etki 4 için "bir günü aşan kesinti" gibi bir tanım; seviye 1–5). Değerlendirmeyi kişisel yoruma değil bu tanımlara göre yapın; böylece farklı kişilerin puanları karşılaştırılabilir olur.

## İşlemek

- **Strateji** seçin: azalt, kaçın, paylaş/devret, üstlen (kabul et), fırsatı değerlendir.
- **+ Faaliyet**: sorumlu, hedef tarih, açıklama. Faaliyet atanınca sorumluya bildirim gider; faaliyetler İşlerim'e düşer. Açık riske ilk faaliyeti eklediğinizde sistem riski "Aksiyon alınıyor" durumuna almayı önerir.
- **Faaliyetin akışı:** sorumlu **Başla** der; iş bitince yapılanları yazıp **Doğrulamaya gönder** der. Etkinliği faaliyet sahibinden farklı biri (risk sahibi, Tedarikçi Yöneticisi veya Yönetici) **Etkinliği doğrula** ile doğrulama notu yazarak tamamlar ya da **Geri gönder** ile faaliyeti "Devam ediyor" durumuna döndürür. Tamamlandı yalnızca doğrulamadan gelir; doğrulayan ve zaman kayda yazılır. Doğrulamanızı bekleyen faaliyetler İşlerim'de "Etkinlik doğrulamamı bekleyen risk faaliyetleri" olarak görünür.
- Hedef tarihi geçen faaliyetin sorumlusuna bir kez gecikme bildirimi gider.
- "Aksiyon alınıyor" durumunda olup açık faaliyeti olmayan risk, risk ekranında uyarılır ve GRC Sağlık Kontrolü'nde listelenir.
- Riski kontrollerle ilişkilendirin; kontrol testi başarısız olursa risk yeniden değerlendirilmeli işaretlenir.
- **Riski kabul et:** gözden geçirme tarihi ister; tarih seviyenin gözden geçirme aralığını (`risk.review_months`) aşamaz. Kabul süreli bir karardır: tarih geçmeden **Gözden geçirildi** kaydıyla kabulü yeni tarihe taşıyın. Tarih geçerse risk varsayılan olarak "yeniden değerlendirilmeli" işaretlenir ve size bildirim gider; bu durumda riski gerekçeyle yeniden açıp değerlendirin ve yeniden kabul edin ya da işleyin. Kabul süresi dolan riskler GRC Sağlık Kontrolü'nde listelenir. Kurum bu davranışı `risk.acceptance_expiry` parametresiyle değiştirir (yalnızca hatırlatma veya riski kendiliğinden yeniden açma). Artık risk iştahın üzerindeyse kabulü, değerlendirmeyi yapandan **farklı bir Yönetici** onaylar.
- **Tolerans üstü risk:** artık risk kategorinin tolerans sınırını aşıyorsa kabul kurum politikasına (`risk.above_tolerance_acceptance`) bağlıdır. Varsayılan olarak kabul edilemez; risk işlenip yeniden değerlendirilir. Politika "üst yönetim onayı" ise kabulü değerlendirmeyi yapandan farklı bir Yönetici, üst yönetim kararının dayanağını (karar numarası ve tarihi) yazarak verir. Tolerans ve dayanak karar kaydına yazılır.
- Açık faaliyeti olan risk kapanmaz.
- **İştah üstündeki riskin kapanışı** da değerlendirmeyi yapandan farklı bir Yöneticinin onayını ister. Kapatırken **kapanış nedeni** seçilir: risk kaynağı ortadan kalktı, faaliyet veya hizmet sona erdi, risk devredildi (sigorta, sözleşme) ya da başka bir riskle birleştirildi. Neden karar kaydında saklanır.

## İzlemek

- **Anahtar Risk Göstergeleri (KRİ):** gösterge, sarı ve kırmızı eşik, ölçüm sıklığı. Ölçüm girildiğinde durum (yeşil/sarı/kırmızı) sistemce hesaplanır ve değiştirilemez. Son ölçüm kırmızıya geçtiğinde risk sahibine ve gösterge sahibine bildirim gider; değerlendirilmiş riske **Yeniden değerlendirilmeli** işareti konur (İşlerim'de ve risk ekranında görünür, yeni değerlendirme kaydedilince kalkar). Kırmızıda kalan göstergenin sonraki ölçümleri yeniden bildirim göndermez; geçmiş tarihli ölçüm son durumu değiştirmez.
  - **Ölçüm düzeltme:** ölçüm silinmez ve değiştirilmez. Hatalı girilmiş bir ölçümü gösterge ekranındaki ölçüm satırında **Düzelt** ile düzeltin: doğru değeri ve gerekçeyi (en az 10 karakter: hata neydi, doğru değer nereden geldi) yazın. Düzeltme de değiştirilemez bir kayıttır; ölçümün geçerli değeri en son düzeltmedir. Eski değer üstü çizili, yeni değer "Düzeltildi" etiketiyle görünür ve eğilim grafiği yeni değeri kullanır. Son dönemin düzeltmesi göstergenin son değerini ve durumunu yeniler; kırmızıya dönerse risk yeniden değerlendirilmeli işaretlenir. Düzeltmeler "Düzeltmeler" tablosunda ve denetim izinde listelenir.
  - **Ölçüm takvimi:** gösterge ekranı sonraki ölçümün son gününü gösterir (son ölçüm döneminden sonraki dönemin bitişi artı `kri.grace_days`, varsayılan 10 gün). Geciken ölçüm "Ölçüm gecikti" etiketiyle, gösterge sahibinin İşlerim'inde "Ölçümü geciken göstergelerim" olarak, GRC Sağlık Kontrolü'nde ve GRC Takvimi'nde ("KRİ ölçüm son günü") görünür.
  - **Eşik değişirse** son ölçümün durumu yeni eşiklerle yeniden hesaplanır (ölçüm kaydı değişmez, denetim izine yazılır).
  - **Pasif gösterge**ye ölçüm girilmez ve gecikmesi izlenmez; yeniden izlemek için **Düzenle** ile etkinleştirin.
- **Risk Değerlendirme Dönemleri:** ör. "2026 2. yarıyıl". Dönem **Planlandı → Açık → Kapalı** sırasıyla ilerler. Aynı kapsamda (aynı şirket ya da tüm şirketler) tarihleri çakışan iki dönem açılamaz. Açık dönemde kaydedilen değerlendirmeler döneme bağlanır ve ilerlemeyi gösterir. Dönem kapanınca kapsam, ilerleme, risk listesi ve **dönem sonu risk profili** (seviye dağılımı, iştah ve tolerans üstü, ısı haritası) dondurulur; dönem ekranında "Sonuç donduruldu" görünür. Kapalı dönemde yalnızca açıklama değişir.
- **Gözden geçirme tarihi** yaklaşan (`risk.review_notice_days`, varsayılan 14 gün) ve geçen riskin sahibine bildirim gider; bu riskler İşlerim ve GRC Sağlık Kontrolü'nde görünür.
- **Gözden geçirildi:** risk değişmediyse risk ekranındaki **Gözden geçirildi** ile ne incelediğinizi (en az 10 karakter) ve sonraki gözden geçirme tarihini yazın. Değiştirilemez bir gözden geçirme kaydı oluşur ve riskin gözden geçirme tarihi yenilenir; kabul edilmiş riskte kabul kararı değişmez. Sonraki tarih seviyenin aralığını aşamaz. Olasılık, etki veya önlemler değiştiyse ya da risk "yeniden değerlendirilmeli" işaretliyse bunun yerine yeniden değerlendirin. Kayıtlar risk ekranının "Değerlendirme ve kararlar" sekmesindedir.

## Öz değerlendirme (RCSA)

1. **Öz Değerlendirme (RCSA) → + Yeni**: kapsam (süreç, birim, şirket), son tarih, talimat. Süreç ve birim hem riskleri hem manuel kontrolleri süzer. Kontrollerin şirket alanı yoktur: şirket seçilirse kapsama o şirketin açık risklerine eşlenmiş manuel kontroller girer (riske eşlenmemiş kontrol şirketli kampanyaya girmez).
2. **Başlat**: kapsamdaki açık riskler ve manuel kontroller sahiplerine atanır. Son tarihe `rcsa.reminder_days` (varsayılan 3) gün kala ve son tarih geçince yanıt vermeyenlere hatırlatma gider.
3. Sahipler riskin olasılık/etkisini ve kontrolün işleyişini değerlendirir. Yanıt vermek en az **Birim Kullanıcısı** rolü ister; Görüntüleyici veya Denetçi rolündeki sahip yanıt veremez (sahibi değiştirin veya rolünü yükseltin). Kampanya açıkken verilen yanıt **Yanıtı değiştir** ile düzeltilebilir (revizyon numarası artar, önceki yanıt denetim izinde kalır); kalemden bulgu açıldıysa veya sonuç riske aktarıldıysa yanıt kilitlenir.
4. Öz değerlendirme resmî değerlendirmeyle karşılaştırılır; `rcsa.divergence_threshold` (varsayılan 6) puan ve üzeri sapma işaretlenir, değerlendirilmiş risk "yeniden değerlendirilmeli" olur ve sahibine bildirim gider. Risk yazma yetkiniz varsa sapan kalemde **Riske aktar** ile öz değerlendirmenin olasılık ve etkisini riske yazabilirsiniz (kalem başına bir kez; kabul edilmiş veya kapalı riske aktarılmaz; önceki değer denetim izinde kalır).
5. "Kısmen etkin", "Etkin değil" veya "Çalışmıyor" denilen kontrol **Bulgu aç** ile tek adımda bulguya dönüştürülür (bulgunun önemi: kısmen etkinde orta, diğerlerinde yüksek; hedef tarih `rcsa.finding_due_days`, varsayılan 60 gün sonra). Her kalemden **bir bulgu** açılır; açıldıktan sonra kalemde düğme yerine bulgunun kodu ve durumu görünür (tıklayınca bulgu açılır).
6. **Kapat**. Yanıtsız kalemler kapanışı engellemez; sayıları kampanya ekranında, listeleri denetim izinde kalır.

## Kayıp olayları ve nicel risk

- **Kayıp Olayları:** gerçekleşen operasyonel olaylar (Basel II olay türleri), brüt kayıp, geri kazanım; net kayıp sistemce hesaplanır. Olayı ilgili riske bağlayın: değerlendirilmiş risk "yeniden değerlendirilmeli" işaretlenir ve sahibine bildirim gider. Riske bağlı olayın şirketi riskin şirketidir (boş bırakırsanız riskten gelir).
- **Döviz cinsinden kayıp:** para birimini (TL, ABD doları, euro, sterlin, İsviçre frangı) seçin ve **olay tarihindeki kuru** (1 birim kaç TL) girin; döviz cinsinden kayıpta kur zorunludur. Sistem **Net kayıp (TL karşılığı)** alanını hesaplar. Toplamlar (risk ayrıntısı, Risk Panosu'ndaki son 12 ay gerçekleşen kayıp) TL karşılığıyla yapılır; listede tutar kendi para biriminde ve TL karşılığıyla görünür. Birim Kullanıcısı yalnızca kendi biriminin olayını açar ve değiştirir: olayın birimi; birim seçilmemişse bağlı riskin birimi, o da yoksa sürecin birimi esas alınır.
- **Eşik üstü kayıp:** TL karşılığı net kaybı `loss.notify_threshold` (varsayılan 1.000.000 TL) eşiğine ulaşan olay Yöneticilere ve bağlı riskin sahibine bildirilir. Kök nedeni yazılmadan `loss.analysis_days` (varsayılan 30) günden uzun açık kalan olay GRC Sağlık Kontrolü'nde listelenir.
- **Kapanmış olay** kilitlidir: tutarı düzeltmek veya olayı yeniden açmak için **Düzelt / yeniden aç** kullanın ve gerekçe yazın (en az 10 karakter). Gerekçe kayıtta, önceki değer denetim izinde kalır.
- **Nicel analiz** (risk ekranında "Nicel ve kayıplar" sekmesi): yıllık olay sıklığı ve olay başı kayıp için en az / en olası / en çok tahmin girin, girdilerin **dayanağını** (kayıp verisi, uzman görüşü, dış veri / sektör, karma) seçin ve **gerekçesini** yazın, **Hesapla**. Riske bağlı kayıp olayı varsa **Kayıp olaylarından öner** sıklık ve kayıp aralığını forma yazar; gözden geçirip hesaplayın. Platform FAIR yaklaşımıyla 10.000 senaryoluk Monte Carlo benzetimi yapar ve beklenen yıllık kaybı ile yüzdelikleri (ör. %95) gösterir. Kategorinin iştah beyanında yıllık kayıp iştahı (TL) varsa beklenen kayıp onunla karşılaştırılır ve aşım uyarılır. Sonuç değiştirilemez kayıttır; aynı girdi aynı sonucu verir. Kabul edilmiş veya kapatılmış riskte analiz kilitlidir; yeni analiz için riski gerekçeyle yeniden açın. Senaryo sayısını Yönetici `quant.iterations` politikasıyla 1.000–50.000 arasında değiştirebilir.
- **Portföy** (Risk Panosu → TL cinsinden risk): beklenen yıllık kaybı en yüksek riskler (varsayılan 25, `quant.portfolio_max`) birleştirilir. İki varsayım gösterilir: **bağımsız** (riskler birbirinden bağımsız gerçekleşir) ve **ortak neden** (aynı tedarikçiyi, süreci veya yapılandırma öğesini paylaşan riskler aynı yıllarda birlikte kötüleşir). Beklenen kayıp iki varsayımda aynıdır; fark %90 ve %95 kuyruğundadır. Panodaki **Kapsam** satırı portföye giren, sınır nedeniyle dışarıda kalan (ve beklenen kayıpları) ve henüz nicelleştirilmemiş açık risk sayısını gösterir: portföy rakamını yönetime sunarken bu satırı da verin.

## Risk Panosu

**[Risk Panosu](#/risk)**: ısı haritası (hücreye tıklayınca riskler listelenir), iştah ve tolerans aşımları, kategori dağılımı, değerlendirme dönemleri, KRİ durumları. Şirket seçerek kendi şirketlerinizin veya müşterilerinizin risklerini ayırın.

- **Isı haritası türü:** **İçsel** (önlemsiz olasılık × etki), **Artık** (etki aynı kalır, olasılık artık puana göre düşer) ve **Hedef** (işleme sonrası ulaşılmak istenen olasılık × etki). Değerlendirilmemiş veya hedefi girilmemiş risk sayısı haritanın altında yazılır.
- **Dönemler arası risk profili:** son altı kapalı dönemin kapanışta dondurulan profili ile bugünkü durum (açık risk, kritik, yüksek, ortalama artık, iştah ve tolerans üstü) yan yana gösterilir.
- "En yüksek riskler" tablosu iştah ve tolerans sınırını birlikte gösterir; toleransı aşan risk ayrıca işaretlenir.

## Risk raporu

**[Risk Raporu](#/risk-report)** (ISO 31000 6.7) yönetim kurulu ve komiteler için tek sayfalık rapordur: özet sayılar, seviye dağılımı, içsel ve artık ısı haritası, onaylı iştah beyanları, iştah ve tolerans üstü riskler, en yüksek riskler, kabul edilmiş riskler ve son kararları, geciken faaliyetler, kırmızı göstergeler, son dönemler ve beklenen yıllık kaybı en yüksek riskler. Şirket seçerek daraltabilirsiniz.

- **Yazdır / PDF:** tarayıcının yazdırma penceresiyle PDF alın.
- **Tarihli kaydet** (Tedarikçi Yöneticisi ve Yönetici): raporun o anki içeriği, başlık ve isteğe bağlı notla ("hangi toplantıya sunuldu") değiştirilemez kayıt olarak SHA-256 özetiyle saklanır. Sonradan veri değişse de kayıt aynı kalır. Tarihli raporlar aynı ekranda listelenir; açıldığında özet yeniden hesaplanır ve "Bütünlük doğrulandı" ya da uyarı görünür.

## Gizli müşteri riskleri

Bazı müşteriler risklerinin kurum içinde geniş bir çevreye açılmasını istemez. Yönetici bu müşterilerin şirket kodlarını `risk.confidential_companies` politikasına yazar (varsayılan boş: bütün riskler bugünkü gibi her role açıktır). Listede bir şirket varsa o şirketin risklerini yalnızca şu kişiler görür:

- Yönetici ve Tedarikçi Yöneticisi,
- riskin sahibi,
- riskin biriminin Birim Kullanıcıları (hiyerarşik birim kapsamı açıksa üst birimlerin kullanıcıları da).

Diğer kullanıcılar (Görüntüleyici, Denetçi, Uyum Sorumlusu, başka birimin kullanıcısı, MCP anahtarı) bu riskleri ve riskin değerlendirmelerini, kararlarını, faaliyetlerini, KRİ'lerini, kayıp olaylarını ve bağlarını hiçbir yerde görmez. Bu yerler: listeler, hızlı arama, Risk Panosu ve ısı haritası, ana sayfa sayıları, İşlerim, GRC Takvimi, kontrol, hedef, BİA, CI ve öz değerlendirme ekranları, dışa aktarım ve denetim izi. Sayılar yalnızca kişinin görebildiği risklerden hesaplanır. Gizli riske bağ kurmaya çalışan kişi "kayıt bulunamadı" iletisini alır.

- Tüm şirketleri kapsayan veya gizli müşterinin tarihli risk raporunu ve kapanmış dönemlerin dondurulmuş profilini yalnızca Yönetici ve Tedarikçi Yöneticisi açar.
- Riske işleme faaliyeti veya KRİ sahibi olarak atanan kişi bu çevrede değilse kaydı göremez. Bu kişiyi riskin birimine atayın ya da sahibini çevreden seçin.
- Denetçinin bu riskleri incelemesi gerekiyorsa iç denetim görevi Tedarikçi Yöneticisi rolüyle yürütülür ya da kural kapatılır.

## Diğer modüllerden gelen riskler

- **CMDB:** destek dışı yazılım, eksik kritik yama ve uzun süre yeniden başlatılmayan sunucular şirket bazında risk açar; etkilenen CI'lar riske bağlanır. Riskin sahibi `cmdb.rules` politikasındaki `risk_owner` kullanıcısıdır; politika boşsa veya kullanıcı etkin değilse risk ilk etkin Yöneticiye atanır, açıklamasına not düşülür ve sağlık kontrolü politikayı listeler. Riski açınca sahibini doğru kişiye devredin.
- **Anketler:** risk kategorisi ve eşiği olan sorularda eşiğin altındaki puan (risk sinyali) riske aktarılabilir. Aynı tedarikçi ve kategoride açık risk varsa sinyal, anket sonuç ekranındaki **Mevcut riske bağla** ile o riske kanıt olarak bağlanır; bağlantı risk ayrıntısındaki **Anket sinyalleri** sekmesinde görünür, değiştirilemez ve değerlendirilmiş riski "yeniden değerlendirilmeli" yapar.
- **Kapatılmış risk yeniden kullanılmaz.** CMDB kuralı, risk kapatıldıktan sonra yeniden tetiklenirse (giderilen sorun tekrar oluşursa) yeni risk açılır ve CI'lar ona bağlanır. Kapanış sırasında süren ve hâlâ devam eden maruziyet yeni risk açmaz; kapalı riskin CI listesi olduğu gibi kalır. Anket sinyalinin riski kapatılmışsa sinyal yeniden seçilebilir ve yeni risk açılır. Her iki durumda eski riskin sahibine bildirim gider ve eski riskin geçmişine işlenir.
- **Veri yönetişimi:** veri varlığının risk puanı **Risk kaydına aktar** ile riske dönüşür. Risk işlemi yapan kişinin adıyla açılır; Birim Kullanıcısı yalnızca kendi biriminin veri varlığı için aktarabilir. Risk sahibi veri sahibidir (kullanıcıya eşlenemiyorsa aktaran kişi). Riskin **Kaynak** alanı "Veri varlığı" olur.

Riskin **Kaynak** alanını sistem yazar ve değiştirilemez: elle açılan risk "Elle" (tedarikçi seçildiyse "Tedarikçi"), diğerleri "Anket sinyali", "CMDB kuralı", "Politika istisnası", "Veri varlığı" veya "İş etki analizi"dir. BİA ekranının Bağımlılıklar sekmesindeki **Risk aç** düğmesi kaynağı "İş etki analizi" olan riski açar: süreç, şirket ve birim BİA'dan gelir, risk BİA'ya bağlanır ve risk ekranında **İlgili BİA'lar** altında görünür. Denetim bulgusundan otomatik risk açılmaz; bulgudan riske bağ elle kurulur.
