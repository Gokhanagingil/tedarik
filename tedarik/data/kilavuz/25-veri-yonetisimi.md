# Veri yönetişimi

> Menü: Veri yönetişimi. Kimler için: veri sahipleri, veri yöneticileri (data steward), teknik sorumlular, raporlama ve analitik ekipleri.

Veri yönetişimi "hangi veri ne anlama geliyor, nerede duruyor, nereden gelip nereye gidiyor, ne kadar doğru ve kimin sorumluluğunda" sorularını yanıtlar. **Platform kaynak sistemlerdeki veriyi taşımaz**: yalnızca meta veri (tablo ve kolon adı, tip, açıklama, anahtar) ve sayılar (satır sayısı, hatalı kayıt sayısı) gelir.

## Veri kümesi

Katalogdaki her tablo, görünüm veya rapor bir **veri kümesidir** (dataset). Ekranlarda "tablo" ve "veri kümesi" aynı kaydı anlatır. Sahiplik, gizlilik sınıfı, sözlük terimi ve kalite kuralları veri kümesi ya da kolon düzeyinde atanır. Sözlük terimi veri kümesine, kolona veya bir koşulla tanımlanan kayıtlara (satır düzeyi) bağlanabilir.

## Roller (veri sorumlulukları)

| Sorumluluk | Kim | Ne yapar |
|---|---|---|
| Veri sahibi (A, hesap verir) | Verinin ait olduğu iş biriminin yöneticisi | Gizlilik sınıfına ve kritikliğe karar verir; erişim taleplerini ve erişim gözden geçirmesini onaylar; sorumlu olduğu sözlük terimlerini onaylar; kalite eşiklerini belirler. |
| Veri yöneticisi (R, yapar) | İş biriminde veriyi en iyi bilen uzman | İş adı ve açıklamayı yazar, sözlük terimine bağlar; terim tanımı önerir; kalite kurallarını tanımlar ve ihlalleri izler; kişisel veri ve kritik veri öğesi işaretlerini güncel tutar. |
| Teknik sorumlu (R, işletir) | Sistemi işleten BT ekibi veya veritabanı yöneticisi | Sistemi, yedeği ve teknik erişimi işletir; sahibin kararlarını uygular; toplayıcıyı kurar; şema değişikliklerini katalog taramasına yansıtır. |

Veri kümesinde boş bırakılan rol önce veri alanından (kendi alanı, sonra en yakından başlayarak üst alanları; en çok 10 düzey), o da yoksa kaynaktan **devralınır**. Teknik sorumlu yalnızca kaynaktan devralınır. Devralınan kişinin yanında "(veri alanından)" veya "(kaynaktan)" yazar. Tablo ekranı, katalog süzgeçleri ("Sahipsiz"), panodaki göstergeler, Sahiplik Matrisi ve sağlık kontrolü aynı kuralı kullanır; ekranda sahibi görünen tablo hiçbir yerde "sahipsiz" sayılmaz.

**[Sahiplik Matrisi](#/stewardship)** kişi bazında kimin neyden sorumlu olduğunu ve sahipsiz veri kümelerini gösterir; matris salt okunurdur. Toplu atama **Veri Kataloğu**'nda tabloları seçince açılan toplu işlem çubuğundan yapılır. Sayfanın üstündeki **Veri kümesi nedir, kim neden sorumludur?** bölümü bu tabloyu ekranda gösterir. Veri kümesi ekranındaki Sorumluluk panelinden de bu açıklamaya gidilir.

## 1. Kaynakları kataloğa almak

1. **Veri Alanları**: Müşteri, Satış, Finans gibi iş alanları; sorumlu birim, veri sahibi ve veri yöneticisi.
2. **Veri Kaynakları → + Veri kaynağı**: SAP HANA, ServiceNow, Dynamics 365, Power BI, PostgreSQL, SQL Server, dosya paylaşımı… Kaynağı veri alanına ve CMDB öğesine bağlayın.
3. Kaynak ekranında **İçe aktar**: platforma göre hazır sorguyu kopyalayıp kaynakta çalıştırın (yalnızca meta veri okur), çıktıyı (CSV, Excel veya JSON) yükleyin, ön izlemeyi kontrol edip uygulayın. Tanınan biçimler: SAP HANA kataloğu ve ABAP sözlüğü, ServiceNow sys_dictionary, Dynamics 365 EntityDefinitions, Power BI, information_schema (PostgreSQL, SQL Server, MySQL, Snowflake, BigQuery, Redshift), Oracle.
4. Yeniden yüklemede iş tanımları korunur; eklenen, kaldırılan ve tipi değişen nesneler değiştirilemez değişiklik geçmişine yazılır ve sahiplere bildirilir.
5. **Kapsam** dosyada olmayan nesnelerin ne olacağını belirler: "Yalnızca dosyadaki tablolar" yalnızca dosyadaki tabloların eksik kolonlarını kaldırır; "Dosyadaki şemaların tamamı" o şemalarda, "Kaynağın tamamı" bütün kaynakta dosyada olmayan tabloları da "Kaynakta kaldırıldı" yapar.
6. **Toplu kaldırma uyarısı:** dosya kaynağın etkin tablolarının %30'undan fazlasını (en az 2 tablo) veya gönderilen tabloların etkin kolonlarının %30'undan fazlasını (en az 3 kolon) kaldırılmış gösteriyorsa ön izleme uyarır. Bu çoğunlukla eksik yetkili bir hesapla alınmış dökümdür. Döküm gerçekten tamsa **Dökümün tam olduğunu doğruladım; kaldırmayı onaylıyorum** kutusunu işaretleyip içe aktarın; onay iz kaydına yazılır. Eşik toplayıcıyla ortaktır (`datagov.collector_max_removal_pct` politikası; 100 denetimi kapatır).

Tablo ve kolonlar **yalnızca içe aktarımla veya toplayıcıyla** oluşur; elle eklenmez. Böylece katalogdaki her nesne kaynakta görülmüştür ve değişiklik geçmişinde ilk görüldüğü yükleme bellidir. İş adı, açıklama, sınıf ve sorumlular ekranda düzenlenir.

Elle yükleme yerine **toplayıcı** ile otomatik toplama da yapılabilir (aşağıda).

## 2. Anlam vermek

- **[Veri Kataloğu](#/catalog)**: kaynak → şema → tablo (veri kümesi) → kolon. Bir kolon iş adı, iş açıklaması veya bağlı sözlük terimi varsa "tanımlı" sayılır.
- **Tablo ekranı**: kolonlar, ilişkiler (yabancı anahtar, SAP kontrol tablosu, ServiceNow referansı), sahiplik, gizlilik sınıfı, kalite, soy kütüğü ve kişisel veri bölümleri. Kolona tıklayınca "bu kolon ne anlama geliyor" paneli açılır.
- **Excel ile toplu tanım:** kaynak ekranındaki **Excel/CSV'ye aktar** ile kataloğu Excel'e alın (tablo ekranında dışa aktarma düğmesi yoktur; şema seçerek daraltabilirsiniz), iş adı ve açıklama sütunlarını doldurun, **İş açıklamalarını içe aktar** ile geri yükleyin.

## 3. İş sözlüğü

**[İş Sözlüğü](#/glossary)** kurumun ortak dilidir: her terimin onaylı tanımı, kısaltması, eş anlamlıları, hesaplama kuralı, örneği, sahibi ve kullanıldığı kolonlar.

1. **+ Terim**: tanımı yazın, veri alanını seçin.
2. **Onaya gönder**. **Onayla** veya **İade et** diyebilenler: terimin sahibi; terimin sahibi boşsa terimin veri alanının (alan boşsa üst alanların) sahibi; ayrıca yönetim seviyesi (Tedarikçi Yöneticisi, Yönetici). Veri yöneticisi (steward) yalnızca bu kişilerden biriyse onaylar. **Öneren kendi terimini onaylayamaz.**
   Onay ve kullanım dışı bırakma en az **Birim Kullanıcısı** rolü ister; sahip olarak yazılmış olsa da Denetçi veya Görüntüleyici onaylayamaz.
3. Onaylı terim doğrudan değiştirilmez: **Değişiklik öner** → onay. Her onaylı sürüm değiştirilemez geçmişte kalır; fark görünümü vardır.
4. Kullanımdan kalkan terim **Kullanım dışı bırak** ile işaretlenir.
5. Onaylı terimin **sahibi** sonraki değişikliklerin onaylayıcısıdır. Bu yüzden sahibi veri yöneticisi değiştiremez; yalnızca mevcut sahip başkasına devreder veya veri yönetişimi yöneticisi (Tedarikçi Yöneticisi ve üstü) atar.

Terimi kolonlara ve tablolara bağlayın: "bu terim nerede kullanılıyor" sorusunun yanıtı terim ekranında görünür.

### Kritiklik ve gizlilik tanımları

**İş Sözlüğü → Kritiklik ve gizlilik tanımları** ([aç](#/glossary/levels)) kurumun kritiklik seviyelerini ve gizlilik sınıflarını tek yerde gösterir. Platform iyi pratiklere (DAMA-DMBOK, BCBS 239) göre dört seviye ile gelir; adları, tanımları ve gereklilikleri kurumunuza göre düzenlenebilir.

| Seviye | Anlamı | Varsayılan gereklilik |
|---|---|---|
| Kritik | Yasal raporlama, finansal tablolar, düzenleyici bildirimler veya kurum çapındaki kararlar bu veriye dayanır. | Kritik veri öğesi (CDE), en az bir kalite kuralı, sorumlu veri yöneticisi, yılda bir gözden geçirme. |
| Yüksek | Ana süreçlerin işleyişi veya müşteriye dönük sonuçlar bu veriye bağlıdır. | Kalite kuralı, yılda bir gözden geçirme. |
| Orta | Birim içi raporlama ve operasyonel kararlar. | İki yılda bir gözden geçirme. |
| Düşük | Bilgi amaçlı, yeniden üretilebilir veri. | Üç yılda bir gözden geçirme. |

- Her seviye ve gizlilik sınıfı bir **politika veya prosedür dokümanına** bağlanabilir; böylece tanımın dayanağı ekranda görünür ve doküman revize edildiğinde tanımla birlikte izlenir.
- Terim formunda **Kritiklik** alanı seviyeyi seçer. "Kritik veri öğesi" işareti seviyeden gelir.
- Seviyede kullanımda (kullanım dışı olmayan) terim varsa **CDE işareti, kalite kuralı zorunluluğu ve gözden geçirme sıklığı dört gözle değişir.** Seviye kartında **Değişiklik öner** ile yeni değerleri ve gerekçeyi yazıp onaya gönderin; kart etkilenecek terim sayısını gösterir. Öneriyi öneren dışındaki bir yönetim yetkilisi (Tedarikçi Yöneticisi veya Yönetici) **Onayla** veya **Reddet** ile sonuçlandırır; öneren **Geri çek** diyebilir. Bekleyen öneri onaylayıcıların İşlerim listesine düşer; sonuçlanana kadar eski değerler geçerlidir. Onayda yeni değerler yürürlüğe girer; CDE işareti değiştiyse o seviyedeki terimlerin işareti güncellenir ve onaylı terimlerde gerekçeyi taşıyan yeni sürüm oluşur.
- Kritiklik seviyelerini ve gizlilik sınıfı tanımlarını yönetim seviyesi (Tedarikçi Yöneticisi ve Yönetici) düzenler; değişikliği öneren onaylayamaz.
- Ad, tanım, ölçüt, gereklilik, dayanak doküman ve sıra her zaman **Düzenle** ile değişir. Terimi olmayan seviyenin bütün alanları da doğrudan düzenlenir.
- Terim onaylandığında bir sonraki gözden geçirme tarihi seviyenin gözden geçirme süresine göre önerilir.
- Kullanılan bir seviye pasifleştirilemez; önce terimleri başka seviyeye taşıyın.
- Kolon panelinde kolona bağlı terimlerin en yüksek kritikliği görünür.

### Kayıt (satır) düzeyinde terim bağı

Bazı terimler bir tablonun tamamını değil, **belirli kayıtlarını** anlatır: "Yurt dışı müşteri" KNA1 tablosunda hesap grubu Z003 olan kayıtlardır; "Peşin ödeme" T052 tablosundaki 0001 kodlu ödeme koşuludur. Bunun için **kayıt kümesi** kullanılır:

1. Terim ekranında **Kullanıldığı yerler → + Kayıt kümesi bağla** veya tablo ekranında **Kayıt düzeyi terimler → + Kayıt kümesi**.
2. Tabloyu ve en çok üç koşul seçin: *şunlardan biri*, *şunlar dışında*, *aralıkta (alt ve üst)*, *şununla başlar*, *boş*, *dolu*. Koşullar "ve" ile birleşir.
3. Ön izleme koşulun okunur özetini ve kaynakta çalıştırılabilecek SQL sorgusunu gösterir. Platform kayıtları kendisi okumaz; sorgu yalnızca tanımın açık olması içindir.

**Kod tablosu eşle**: T052, TVKO gibi kod tablolarında her kodu bir terime bağlamak için tablo ekranında **Kod tablosu eşle**'yi açın, kod kolonunu seçin ve satır satır `değer;terim` yazın (terim kodu, adı veya kısaltması). Önce ön izleme gelir; aynı terim için var olan küme varsa yeni değer o kümeye eklenir.

Koşuldaki kolon kaynaktan kaldırılırsa küme "kopuk" olarak sağlık kontrolüne düşer.

## 4. Otomatik toplama (toplayıcı)

**[Toplayıcılar](#/collectors)**: kurum ağında çalışan küçük bir program kaynağın meta verisini okur ve platforma gönderir. Platform kaynağa bağlanmaz, kaynak parolası platformda durmaz.

1. **+ Toplayıcı ekle**: kaynak, bağlayıcı (PostgreSQL, SQLite, SQL sürücüsü, CSV klasörü, OpenLineage), beklenen sıklık, kapsam.
2. **Oluştur ve anahtarı göster**: anahtar **yalnızca bir kez** gösterilir. Anahtarı ayar dosyasına yazmayın: yalnızca toplayıcıyı çalıştıran hesabın okuyabildiği ayrı bir dosyaya (veya ortam değişkenine) koyun; ayar dosyası yalnızca bu anahtar dosyasının yolunu tutar.
3. **Toplayıcıyı indir (.pyz)**: Python 3.9+ olan bir makinede çalışır, ek paket gerekmez. Ekranda örnek ayar dosyası ve zamanlanmış görev komutları (Linux cron, Windows Görev Zamanlayıcı) hazırdır.
4. Önce `dene` komutuyla bağlantıyı sınayın, sonra zamanlanmış göreve ekleyin.

Geciken veya hata veren toplayıcı kaynağın teknik sorumlusuna, veri yöneticisine ve toplayıcıyı oluşturan kişiye bildirilir ve İşlerim'e düşer. Bir gönderim kaynağın etkin tablolarının %30'undan fazlasını (en az 2 tablo; küçük kaynaklarda da) ya da gönderilen tabloların etkin kolonlarının %30'undan fazlasını (en az 3 kolon; "Yalnızca gönderilen tablolar" kapsamında da) kaldırılmış gösteriyorsa platform gönderimi reddeder; değişiklik gerçekse eşiği toplayıcı kaydından geçici olarak yükseltin. Anahtar sızdıysa **Anahtarı yenile**. Teknik ayrıntı `docs/TOPLAYICI.md` belgesindedir.

## 5. Soy kütüğü ve etki analizi

**[Soy Kütüğü](#/lineage)** verinin kaynaktan rapora yolculuğunu tablo ve kolon düzeyinde tutar.

- **+ Bağlantı**: kaynak tablo[.kolon] → hedef tablo[.kolon], tür (doğrudan, dönüşüm, toplama, dolaylı), dönüşüm açıklaması, veri akış işi.
- **Excel/CSV içe aktar**: çok sayıda bağlantı için şablon.
- **dbt manifesti**: dbt projelerinin model bağımlılıkları.
- **OpenLineage alıcısı**: Airflow, Spark ve dbt işlerinden olaylar otomatik gelir.
- **Etki analizi**: bir tablo veya kolon değişirse aşağı akışta etkilenen tablolar, raporlar, süreçler (BİA), KVKK işleme faaliyetleri, kontroller, riskler, yapay zekâ sistemleri ve bildirilecek kişiler. **Etki raporu (CSV)** ve **Sahiplere bildir** ile planlanan değişikliği önceden duyurun.
- **Akış şeması**: soldan sağa görsel akış; düğüme tıklayınca ayrıntı.

## 6. Veri kalitesi

**[Veri Kalitesi](#/quality)**: kurallar verinin bulunduğu yerde çalışır, platforma yalnızca sayılar gelir.

1. **+ Kural** (veya tablo ekranındaki önerilerden tek tıkla): zorunlu, benzersiz, sayısal aralık, desen, izin verilen değerler, referans bütünlüğü, tazelik, satır sayısı, biçim (T.C. kimlik, VKN, IBAN, e-posta, telefon, kart, IPv4); eşik (en düşük geçme %), önem, sahip.
2. Toplayıcı varsa kural her çalışmada kurum ağında çalışır. Yoksa kural ekranındaki SQL'i kaynakta çalıştırıp **Sonuç gir**.
3. Toplayıcı biçim kurallarını (ve SQL Server'da desen kuralını) değerleri okuyarak kurum ağında denetler. Okuma sınırına (varsayılan 200.000 değer; kuralın `max_rows` parametresiyle değişir) ulaşılırsa sonuç **örneklemedir**: sonuç iletisi "örnekleme: okunan / toplam değer okundu (%)" yazar, kural geçmişinde **Örnekleme** etiketi görünür. Toplam okunamazsa "toplam bilinmiyor" yazar.
4. Eşiğin altında kalan kural **bulgu ve DÖF açar**; tekrarda bulgunun sayacı artar. Kural bir GRC kontrolüne bağlıysa kontrol test sonucu yazar.
5. Skor kartı: tamlık, geçerlilik, benzersizlik, tutarlılık, güncellik; kaynak ve veri alanı bazında. **Hacim anomalisi** (satır sayısında sıra dışı değişim) **Değerlendir** ile gerekçelendirilir.

**Kural ve terim:** kuralın **Sözlük terimi** alanı kuralın hangi iş tanımını koruduğunu gösterir. Kolonun tek bir terimi varsa yeni kural o terime kendiliğinden bağlanır. Terim ekranındaki **Veri kalitesi** paneli terimin bağlı kolonlarından hangilerinin kuralla korunduğunu gösterir; **Kolonlarına kural uygula** ile korunmayan kolonlara terime uygun kural (VKN, T.C. kimlik, e-posta biçimi veya zorunluluk) tek seferde eklenir. Kritiklik seviyesi kalite kuralı istiyorsa panel bunu belirtir.

## Göstergeler (KPI)

Veri yönetişimi panelindeki **Göstergeler** tablosu programın olgunluğunu ölçer. Her gösterge hedefle karşılaştırılır (yeşil: hedefte, sarı: hedefe 10 puandan yakın, kırmızı: uzak) ve son 180 günlük eğilimi çizilir. Güncel değer her açılışta canlı hesaplanır. Eğilim, her sabah 07:41'de (TSİ) günlük zamanlanmış görevin aldığı ölçümlerdir; panelin açılması kayıt yazmaz, böylece her gün aynı saatin değeri karşılaştırılır. Geçmiş değerler değiştirilemez.

| Gösterge | Nasıl hesaplanır |
|---|---|
| Katalogdaki sistemler (CMDB) | CMDB'de kullanımdaki üretim sistemlerinden (iş uygulaması, uygulama, veritabanı) veri kataloğunda kaynağı tanımlı olanların oranı. |
| Kataloglanmış veri kümeleri | İş adı veya açıklaması, veri sahibi ve gizlilik sınıfı belli veri kümelerinin (tablo, görünüm, varlık) oranı. |
| Sözlükle ilişkili veri kümeleri | Kendisi, bir kolonu veya belirli kayıtları onaylı bir terime bağlı veri kümelerinin oranı. |
| Sözlüğe bağlı kolonlar | Onaylı bir terime bağlı kolonların oranı. |
| Tanımlı kolonlar | İş adı, iş açıklaması veya terimi olan kolonların oranı. |
| Sahibi belli veri kümeleri | Doğrudan ya da veri alanından veya kaynaktan devralınan veri sahibi olan veri kümelerinin oranı. |
| Kalite kuralı olan kritik terimler | Kalite kuralı isteyen seviyedeki onaylı terimlerden, kendisine veya kolonlarına kalite kuralı tanımlı olanların oranı. |
| Onaylı terimler | Kullanımdaki terimlerden onaylı olanların oranı. |

"Veri kümesi" katalogdaki tablo, görünüm veya varlık demektir. Satıra tıklamak ilgili eksik listesini açar (örneğin sözlükle ilişkilendirilmemiş veri kümeleri). Hedefler **Yönetim → Politika Parametreleri → datagov.kpi_targets**, kataloglanmada sayılan CMDB sınıfları **datagov.catalog_ci_classes** ile değiştirilir. Panelin "Dikkat" bölümü katalogda kaynağı olmayan CMDB sistemlerini listeler.

## Sağlık kontrolleri

GRC Sağlık Kontrolü veri yönetişimi için de uyarır: sahibi olmayan tablolar, "Gizli" sınıfın altında kalan kişisel veri kolonları, uzun süredir onay bekleyen terimler, geciken toplayıcılar, kopuk soy bağlantıları, başarısız yüksek önemli kalite kuralları, kalite kuralı olmayan kritik terimler, sahibi veya veri yöneticisi eksik kritik veri öğeleri ve kolonu kaldırılmış kayıt kümeleri.
