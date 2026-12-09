# Risk yönetimi (ISO 31000)

> Menü: Risk yönetimi. Kimler için: risk sahipleri, risk yönetimi ekibi, birim yöneticileri.

Kurumun tüm riskleri — operasyonel, bilgi güvenliği, tedarikçi, uyum, CMDB kaynaklı teknik riskler, müşteri riskleri — **tek risk kaydında** tutulur. Her risk bir şirkete (kendi grup şirketimiz veya müşterimiz) bağlıdır; Risk Panosu'nda şirket seçerek ayırabilirsiniz.

## Süreç

| ISO 31000 adımı | Platformda |
|---|---|
| Bağlam ve kriterler | Risk Kriterleri (olasılık/etki ölçekleri), Risk İştahı (kategori bazında) |
| Tanımlama | Risk Kaydı: neden → olay → etki, risk türü (tehdit/fırsat), kategori, şirket, birim, süreç |
| Analiz ve değerlendirme | Değerlendirme: içsel risk, kontrol katkısı, artık risk; iştahla karşılaştırma |
| İşleme | Strateji (azalt, kaçın, paylaş, üstlen, fırsatı değerlendir) ve Risk İşleme Faaliyetleri |
| İzleme ve gözden geçirme | Gözden geçirme tarihi, Risk Değerlendirme Dönemleri, Anahtar Risk Göstergeleri (KRİ) |
| Kayıt ve raporlama | Değiştirilemez değerlendirme ve kararlar, ısı haritası, Risk Panosu |

## Risk açmak

1. **Risk Kaydı → + Yeni** veya **Risk Kataloğu**'ndan bir senaryo seçip **Bu senaryodan risk aç**.
2. Risk ifadesini üç parçada yazın:
   - **Neden:** "Yedekleme işlerinin başarısını izleyen bir kontrol olmaması nedeniyle"
   - **Olay:** "kritik sistem verisinin geri yüklenememesi"
   - **Etki:** "hizmetin 24 saatten uzun kesilmesine ve sözleşme cezalarına yol açabilir."
3. **İfade kalitesi** düğmesi ifadeyi denetler (eksik neden/etki, belirsiz kelimeler) ve öneri verir.
4. Şirket, birim, süreç, kategori, sahip ve tedarikçi (varsa) seçin. Tedarikçisi olmayan risk "etkilenen varlık / hizmet" ister.

## Değerlendirmek

**Değerlendir**: risk ayrıntısındaki olasılık ve etki (1–5) içsel riski verir. Riski azaltan önlemleri ekleyin: her önlem için katkı ağırlığı (düşük %20, orta %40, yüksek %60) ve etkinlik (etkili, kısmen etkili = yarısı) seçin. Sistem artık riski hesaplar ve kategorinin iştahıyla karşılaştırır. Her değerlendirme **değiştirilemez** bir kayıttır ve o anki iştahı da saklar; risk değiştikçe yeniden değerlendirilir.

- **Önlemin dayandığı kontrol:** Uyum modülü açıksa önlem satırında kontrol seçebilirsiniz (önce riske bağlı kontroller ve son test sonucu listelenir). Kontrol **pasifse** ya da **son testi başarısızsa** o önlemin katkısı sayılmaz; değerlendirme kaydında önlem gerekçesiyle işaretlenir. Kontrole dayanmayan önlem beyan olarak sayılır.
- **Katkının üst sınırı:** önlemlerin toplam katkısı en çok **%80** sayılır (Yönetici `risk.max_mitigation_pct` politikasıyla değiştirebilir). Artık risk önlem beyanıyla sıfırlanamaz. Önizleme sınıra takıldığınızı ve sayılmayan önlemleri gösterir.

Değerlendirilmiş bir riskte olasılık, etki veya iştah eşiği sonradan değiştirilirse risk **Yeniden değerlendirilmeli** olarak işaretlenir: seviye hâlâ eski artık puana dayanır. Risk kartında uyarı, İşlerim'de "Yeniden değerlendirilmeli" etiketi ve GRC Sağlık Kontrolü'nde ayrı satır görünür. Yeni değerlendirme işareti kaldırır.

**İştah eşiği** riskin kategorisine ait iştah beyanından gelir (beyan yoksa kurum politikasındaki varsayılan). Eşiği yalnızca **Yönetici** değiştirebilir; diğer roller risk formunda bu alanı görmez. Böylece kişi kendi riskini iştah içine çekemez.

- **Kategori değişirse** eşik yeni kategorinin beyanından gelir; Yönetici aynı kayıtta farklı eşik girerse onunki geçerlidir.
- **İştah beyanı değişirse** mevcut riskler kendiliğinden değişmez. İştah beyanı kaydındaki **Risklere uygula** (Yönetici; diğer roller için **Etkilenen riskler**) eşiği beyandan farklı olan riskleri listeler. Yönetici seçtiği açık ve işlemdeki risklere yeni eşiği uygular: değerlendirilmiş riskler yeniden değerlendirilmeli işaretlenir, sahiplerine bildirim gider, her değişiklik denetim izine yazılır. Kabul edilmiş risk karar kaydıyla kilitlidir; listede görünür, yeniden açıldığında uygulanabilir. Risk ayrıntısı da eşik beyandan farklıysa uyarır.
- **Seviye sınırları** (`risk.levels`: düşük, orta, yüksek, kritik üst puanları) değiştirilince bütün risklerin seviyesi yeni sınırlarla yeniden hesaplanır ve denetim izine yazılır. Sınırlar artan sırada olmalı, kritik 25'te bitmelidir.

Ölçeklerin kurumunuzdaki anlamı **Risk Kriterleri** ekranındadır (ör. etki 4 için "bir günü aşan kesinti" gibi bir tanım). Değerlendirmeyi kişisel yoruma değil bu tanımlara göre yapın; böylece farklı kişilerin puanları karşılaştırılabilir olur.

## İşlemek

- **Strateji** seçin: azalt, kaçın, paylaş/devret, üstlen (kabul et), fırsatı değerlendir.
- **+ Faaliyet**: sorumlu, hedef tarih, açıklama. Faaliyetler İşlerim'e düşer.
- Riski kontrollerle ilişkilendirin; kontrol testi başarısız olursa risk değerlendirmesi yeniden ele alınmalıdır.
- **Riski kabul et:** gözden geçirme tarihi ister. Artık risk iştahın üzerindeyse kabulü, değerlendirmeyi yapandan **farklı bir Yönetici** onaylar.
- Açık faaliyeti olan risk kapanmaz.
- **İştah üstündeki riskin kapanışı** da değerlendirmeyi yapandan farklı bir Yöneticinin onayını ister. Kapatırken **kapanış nedeni** seçilir: risk kaynağı ortadan kalktı, faaliyet veya hizmet sona erdi, risk devredildi (sigorta, sözleşme) ya da başka bir riskle birleştirildi. Neden karar kaydında saklanır.

## İzlemek

- **Anahtar Risk Göstergeleri (KRİ):** gösterge, sarı ve kırmızı eşik, ölçüm sıklığı. Ölçüm girildiğinde durum (yeşil/sarı/kırmızı) sistemce hesaplanır ve değiştirilemez. Son ölçüm kırmızıya geçtiğinde risk sahibine ve gösterge sahibine bildirim gider; değerlendirilmiş riske **Yeniden değerlendirilmeli** işareti konur (İşlerim'de ve risk ekranında görünür, yeni değerlendirme kaydedilince kalkar). Kırmızıda kalan göstergenin sonraki ölçümleri yeniden bildirim göndermez; geçmiş tarihli ölçüm son durumu değiştirmez.
- **Risk Değerlendirme Dönemleri:** ör. "2026 2. yarıyıl". Dönem içinde değerlendirilen riskler ilerlemeyi gösterir.
- **Gözden geçirme tarihi** geçen riskler İşlerim ve GRC Sağlık Kontrolü'nde görünür.

## Öz değerlendirme (RCSA)

1. **Öz Değerlendirme (RCSA) → + Yeni**: kapsam (süreç, birim, şirket), son tarih, talimat. Süreç ve birim hem riskleri hem manuel kontrolleri süzer. Kontrollerin şirket alanı yoktur: şirket seçilirse kapsama o şirketin açık risklerine eşlenmiş manuel kontroller girer (riske eşlenmemiş kontrol şirketli kampanyaya girmez).
2. **Başlat**: kapsamdaki açık riskler ve manuel kontroller sahiplerine atanır.
3. Sahipler riskin olasılık/etkisini ve kontrolün işleyişini değerlendirir. Yanıt vermek en az **Birim Kullanıcısı** rolü ister; Görüntüleyici veya Denetçi rolündeki sahip yanıt veremez (sahibi değiştirin veya rolünü yükseltin).
4. Öz değerlendirme resmî değerlendirmeyle karşılaştırılır; 6 puan ve üzeri sapma işaretlenir. "Kısmen etkin", "Etkin değil" veya "Çalışmıyor" denilen kontrol **Bulgu aç** ile tek adımda bulguya dönüştürülür (bulgunun önemi: kısmen etkinde orta, diğerlerinde yüksek). Her kalemden **bir bulgu** açılır; açıldıktan sonra kalemde düğme yerine bulgunun kodu ve durumu görünür (tıklayınca bulgu açılır).
5. **Kapat**.

## Kayıp olayları ve nicel risk

- **Kayıp Olayları:** gerçekleşen operasyonel olaylar (Basel II olay türleri), brüt kayıp, geri kazanım; net kayıp sistemce hesaplanır. Olayı ilgili riske bağlayın.
- **Döviz cinsinden kayıp:** para birimini (TL, ABD doları, euro, sterlin, İsviçre frangı) seçin ve **olay tarihindeki kuru** (1 birim kaç TL) girin; döviz cinsinden kayıpta kur zorunludur. Sistem **Net kayıp (TL karşılığı)** alanını hesaplar. Toplamlar (risk ayrıntısı, Risk Panosu'ndaki son 12 ay gerçekleşen kayıp) TL karşılığıyla yapılır; listede tutar kendi para biriminde ve TL karşılığıyla görünür. Birim Kullanıcısı yalnızca kendi biriminin olayını açar ve değiştirir: olayın birimi; birim seçilmemişse bağlı riskin birimi, o da yoksa sürecin birimi esas alınır.
- **Nicel analiz** (risk ekranında "Nicel ve kayıplar" sekmesi): yıllık olay sıklığı ve olay başı kayıp için en az / en olası / en çok tahmin girin, **Hesapla**. Platform FAIR yaklaşımıyla 10.000 senaryoluk Monte Carlo benzetimi yapar ve beklenen yıllık kaybı ile yüzdelikleri (ör. %95) gösterir. Sonuç değiştirilemez kayıttır; aynı girdi aynı sonucu verir. Senaryo sayısını Yönetici `quant.iterations` politikasıyla 1.000–50.000 arasında değiştirebilir.
- **Portföy** (Risk Panosu → TL cinsinden risk): beklenen yıllık kaybı en yüksek riskler (varsayılan 25, `quant.portfolio_max`) birleştirilir. İki varsayım gösterilir: **bağımsız** (riskler birbirinden bağımsız gerçekleşir) ve **ortak neden** (aynı tedarikçiyi, süreci veya yapılandırma öğesini paylaşan riskler aynı yıllarda birlikte kötüleşir). Beklenen kayıp iki varsayımda aynıdır; fark %90 ve %95 kuyruğundadır. Panodaki **Kapsam** satırı portföye giren, sınır nedeniyle dışarıda kalan (ve beklenen kayıpları) ve henüz nicelleştirilmemiş açık risk sayısını gösterir: portföy rakamını yönetime sunarken bu satırı da verin.

## Risk Panosu

**[Risk Panosu](#/risk)**: ısı haritası (hücreye tıklayınca riskler listelenir), iştah aşımları, kategori dağılımı, değerlendirme dönemleri, KRİ durumları. Şirket seçerek kendi şirketlerinizin veya müşterilerinizin risklerini ayırın.

## Diğer modüllerden gelen riskler

- **CMDB:** destek dışı yazılım, eksik kritik yama ve uzun süre yeniden başlatılmayan sunucular şirket bazında risk açar; etkilenen CI'lar riske bağlanır. Riskin sahibi `cmdb.rules` politikasındaki `risk_owner` kullanıcısıdır; politika boşsa veya kullanıcı etkin değilse risk ilk etkin Yöneticiye atanır, açıklamasına not düşülür ve sağlık kontrolü politikayı listeler. Riski açınca sahibini doğru kişiye devredin.
- **Anketler:** risk kategorisi ve eşiği olan sorularda eşiğin altındaki puan (risk sinyali) riske aktarılabilir. Aynı tedarikçi ve kategoride açık risk varsa sinyal, anket sonuç ekranındaki **Mevcut riske bağla** ile o riske kanıt olarak bağlanır; bağlantı risk ayrıntısındaki **Anket sinyalleri** sekmesinde görünür, değiştirilemez ve değerlendirilmiş riski "yeniden değerlendirilmeli" yapar.
- **Kapatılmış risk yeniden kullanılmaz.** CMDB kuralı, risk kapatıldıktan sonra yeniden tetiklenirse (giderilen sorun tekrar oluşursa) yeni risk açılır ve CI'lar ona bağlanır. Kapanış sırasında süren ve hâlâ devam eden maruziyet yeni risk açmaz; kapalı riskin CI listesi olduğu gibi kalır. Anket sinyalinin riski kapatılmışsa sinyal yeniden seçilebilir ve yeni risk açılır. Her iki durumda eski riskin sahibine bildirim gider ve eski riskin geçmişine işlenir.
- **Veri yönetişimi:** veri varlığının risk puanı **Risk kaydına aktar** ile riske dönüşür. Risk işlemi yapan kişinin adıyla açılır; Birim Kullanıcısı yalnızca kendi biriminin veri varlığı için aktarabilir. Risk sahibi veri sahibidir (kullanıcıya eşlenemiyorsa aktaran kişi). Riskin **Kaynak** alanı "Veri varlığı" olur.

Riskin **Kaynak** alanını sistem yazar ve değiştirilemez: elle açılan risk "Elle" (tedarikçi seçildiyse "Tedarikçi"), diğerleri "Anket sinyali", "CMDB kuralı", "Politika istisnası" veya "Veri varlığı"dır. Denetim bulgusundan veya BİA'dan otomatik risk açılmaz; bu kayıtlardan riske bağ elle kurulur.
