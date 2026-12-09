# Tedarikçi yönetimi

> Menü: Firmalar ve tedarikçiler. Kimler için: tedarikçi sahipleri, satın alma, birim sorumluları, müşteri ve iş ortağı ilişkisi yürütenler.

Bu modül kurumun çalıştığı firmaları tek listede tutar; kimden ne aldığınızı, hizmetin ne kadar iyi verildiğini ve tedarikçinin taşıdığı riskleri izler.

## Temel kavramlar

| Kavram | Anlamı | Örnek |
|---|---|---|
| Firma | Tekil tüzel kişi; bir kez kaydedilir. | Örnek Bilişim A.Ş. |
| İlişki türü | Firmayla kurulan ilişki: tedarikçi, müşteri, iş ortağı, bayi, danışman, belgelendirme kuruluşu, bağımsız denetçi, düzenleyici kurum, grup şirketi, diğer. Bir firmada birden çok ilişki olabilir. | Örnek Sigorta: hem müşteri hem tedarikçi (poliçe) |
| Tedarikçi | Tedarikçi ilişkisi olan firma. Kritiklik, segment ve tedarikçi durumu bu ilişkiye aittir. | Örnek Bilişim A.Ş. (kritik, aktif) |
| Ürün ve Hizmet | Satın alınan şeyin katalog tanımı. | Veri merkezi barındırma |
| Angajman | Hangi birim, hangi ürün/hizmeti, hangi tedarikçiden, kimin için (iç birim veya müşteri), kimin sahipliğinde alıyor. | BT Altyapı → barındırma → Örnek Bilişim, sahibi ayse.yilmaz |
| Sözleşme Referansı | Sözleşmenin numarası ve tarihleri; asıl belge kaynak sistemdedir. Sorumlusu kayıtta değil, Sorumluluklar'daki **Sözleşme sahibi** rolünden, yoksa angajmanın iş sahibinden veya firmanın ilişki sahibinden gelir. | SZL-2026-014, bitiş 31.12.2026 |
| SLA | Angajmana bağlı hizmet seviyesi hedefi. | Erişilebilirlik ≥ %99,9 (aylık) |

## Firmalar ve ilişki türleri

Aynı kurum bir kez kaydedilir. Bir firma hem tedarikçiniz hem müşteriniz olabilir; iş ortağı, bayi veya belgelendirme kuruluşu da aynı kayda ilişki olarak eklenir. Böylece bir firmayla ilgili riskler, sözleşmeler, kişiler ve geçmiş tek yerde görünür.

| İlişki türü | Ne zaman | Not |
|---|---|---|
| Tedarikçi | Firmadan ürün veya hizmet alıyorsanız. | Angajman, SLA, performans değerlendirmesi ve anket yalnızca bu ilişkisi olan firmada açılır. Durumu firmanın **tedarikçi durumundan** gelir. |
| Müşteri | Firmaya ürün veya hizmet veriyorsanız. | Risklerini izlediğiniz müşteri için risk kapsamı şirketi açılır (aşağıda). |
| İş ortağı | Ortak teklif, gelir paylaşımı, çözüm ortaklığı. | |
| Bayi / distribütör | Ürün veya hizmetinizi sizin adınıza satan firma. | |
| Danışman | Proje bazlı danışmanlık veren firma. | Hizmet sözleşmesiyle çalışıyorsa tedarikçi ilişkisi de eklenir. |
| Belgelendirme kuruluşu | ISO sertifikasyonu ve gözetim denetimi yapan kuruluş. | Sertifika kayıtlarındaki kuruluş adıyla aynı adı kullanın. |
| Bağımsız denetçi | Güvence raporu (ör. ISAE 3402) veya mali denetim yapan firma. | |
| Düzenleyici / denetleyici kurum | Lisans, raporlama veya yerinde denetimle bağlı olduğunuz kurum. | |
| Grup şirketi | Kendi grup şirketimiz aynı zamanda firma olarak geçiyorsa. | Yönetim → Şirketler'de firmaya bağlanınca kendiliğinden eklenir. |
| Diğer | Yukarıdakilere uymayan ilişki (ör. binayı kiraya veren). | Açıklama zorunludur. |

Kurallar:

- **Aynı firma iki kez girilmez.** Vergi numarası tekildir; vergi numarası girilmemişse aynı adla (büyük/küçük harf ve Türkçe karakter farkı gözetilmeden) ikinci firma açılmaz. Aynı adlı ama farklı vergi numaralı iki tüzel kişi ayrı kaydedilebilir.
- **İlişki silinmez, sona erdirilir.** İlişkiyi düzenleyip durumunu *Sona erdi* yapın; bitiş tarihi boşsa bugün yazılır. Sona ermiş ilişki geçmiş olarak görünür, listedeki rozetlerde yer almaz.
- Bir firmada her ilişki türünden bir kayıt olur; sona ermiş ilişkiyi yeniden başlatmak için onu düzenleyin.
- **Tedarikçi ilişkisinin durumu** firmanın tedarikçi durumundan gelir (aday → Aday; aktif ve çıkış sürecinde → Sürüyor; askıda → Askıda; sona erdi → Sona erdi). Tedarikçi durumunu firmayı düzenleyerek değiştirin.
- **Tedarikçi ilişkisi sonradan eklenirse** *Aday* veya *Sürüyor* (aktif) durumunda başlar; kaydedince kritiklik ve segment sorulur. Tedarikçi durumu, kritiklik ve segment yalnızca tedarikçi ilişkisi olan firmada değiştirilebilir.
- Angajman, performans olayı ve değerlendirmesi, anket hedefi, BİA tedarikçi bağımlılığı, aday tedarikçi ve teklif yalnızca tedarikçi ilişkisi olan firmaya açılır; bu kural ekrandan da, programlı erişimden de geçerlidir.
- Yeni angajman yalnızca tedarikçi durumu **Aday**, **Aktif** veya **Askıda** olan firmaya açılır (parametre `engagement.supplier_statuses`). **Çıkış sürecinde** ve **Sona erdi** durumundaki tedarikçiye yeni angajman açılmaz; mevcut angajmanlar düzenlenebilir ve kapatılabilir.
- İlişkinin başlangıç tarihi boş bırakılırsa bugün yazılır. Değerlendirme takvimi, hiç değerlendirilmemiş tedarikçide süreyi tedarikçi ilişkisinin başlangıcından sayar.
- Panodaki tedarikçi sayıları, değerlendirme takvimi, otomatik kontroller ve "tüm kritik tedarikçiler" anket hedefi yalnızca tedarikçi ilişkisi olan firmaları sayar.
- Firma kodları sunucuda üretilir: yeni firmalar **FRM-** ile başlar. Firma modeline geçişten önce açılmış tedarikçiler eski **TED-** kodlarını korur, çünkü bu kodlar dış sistemlerde ve belgelerde kullanılıyor olabilir.

### Müşteri şirketi ve risk kapsamı

Yönetim → Şirketler'deki müşteri kaydı, risk, BİA, plan ve CMDB öğelerinin bağlandığı **risk kapsamıdır**. Her müşteri şirketi bir firmaya bağlıdır (Firma kaydı alanı):

- Müşteri şirketi firma seçilmeden açılırsa aynı vergi numaralı ya da (vergi numarası yoksa) aynı adlı firma bulunup bağlanır; bulunamazsa firma kendiliğinden açılır ve müşteri ilişkisi eklenir.
- Aynı adlı birden çok firma varsa sistem tahmin yürütmez: şirket firmasız kalır, bağı Firma kaydı alanından siz seçersiniz. Bu şirketler Genel → GRC Sağlık Kontrolü'nde *Firma kaydına bağlı olmayan müşteri şirketleri* olarak listelenir.
- Kendi grup şirketimiz yalnızca vergi numarası eşleşen firmaya kendiliğinden bağlanır.
- Firma 360'ta müşteri ilişkisinin altında bağlı şirket görünür; yoksa yönetici **Risk kapsamı için şirket kaydı aç** düğmesiyle açabilir.
- Bir firma tek şirkete bağlanır.

## Firma eklemek

1. **Firmalar → + Yeni Firma**: ad, vergi numarası, ülke/şehir, ilişki sahibi. Adı yazıp alandan çıktığınızda benzer adlı firma varsa (ör. "Örnek Bilişim" ile "Örnek Bilişim A.Ş.": noktalama ve A.Ş., Ltd. Şti. gibi ekler yok sayılır) uyarı çıkar; kaydı engellemez. İçe aktarımda aynı kural satırı incelemeye düşürür. Birebir aynı ad yalnızca vergi numarası girilirse kaydedilir.
2. **İlişki türlerini** işaretleyin (en az bir). Tedarikçi işaretliyse tedarikçi durumu, kritiklik ve segment alanları görünür.
3. **Kritiklik** (yalnızca tedarikçi): *kritik*, *önemli* veya *standart*. Kritiklik, performans değerlendirmesi ve tedarikçi anketi sıklığını belirler (sıklıklar Yönetim → Politika Parametreleri'nde; takvim ve otomatik kontrol aynı vadeyi hesaplar: son kayıt, yoksa tedarikçi ilişkisinin başlangıcı + sıklık ayı; amacı memnuniyet, risk veya başka bir şey olsun, gönderilmiş her anket yanıtı anket vadesini yeniler); kritik tedarikçiler ayrıca iç otomatik kontrollerin ve "tüm kritik tedarikçiler" anket hedefinin kapsamındadır.
4. **Segment** (stratejik, kaldıraç, darboğaz, rutin) isteğe bağlıdır.
5. Tedarikçi durumu: aday → aktif → askıda / çıkış sürecinde → sona erdi.

Var olan firmaya yeni ilişki eklemek için Firma 360 → İlişkiler → **+ İlişki ekle**; ilişki türü, durum, ilişki sahibi, başlangıç tarihi ve açıklama girilir. Tedarikçi ilişkisi eklediğinizde ardından **Tedarikçi bilgileri** penceresi açılır: kritiklik ve segmenti girin. Tedarikçi ilişkisinin sahibi firmanın **İlişki sahibi** alanıyla aynıdır: birini değiştirdiğinizde diğeri de değişir (pano ve otomatik kontroller bu alana bakar); boş bırakırsanız firmadaki kişi yazılır. Diğer ilişki türlerinin (müşteri, iş ortağı…) sahibi ayrı tutulur.

Listede **İlişki türü** süzgeciyle yalnızca müşterileri, iş ortaklarını veya belgelendirme kuruluşlarını görebilirsiniz.

### Angajmanın dönemsel gözden geçirmesi

Her angajmanın bir **iş sahibi** (hesap veren kişi, platform kullanıcısı) ve **sonraki gözden geçirme** tarihi vardır. Tarih angajman açılırken kritikliğe göre verilir (`engagement.review_months`: kritik 6, yüksek ve orta 12, düşük 24 ay); isterseniz formda değiştirirsiniz.

1. Tarihe 30 gün kala veya angajmanın **bitiş tarihine** 60 gün kala angajman, iş sahibinin ve sorumluluklarda **A (hesap veren)** olarak yazılmış kişinin **[İşlerim](#/my-work)** → *Gözden geçirmem gereken angajmanlar* listesine gelir.
2. Angajmanı açın; hizmete hâlâ ihtiyaç var mı, iş sahibi, kritiklik, bitiş tarihi ve kullanan birimler doğru mu kontrol edin. Değişiklik gerekiyorsa önce **Düzenle** ile güncelleyin.
3. **Gözden geçirdim** düğmesine basın; isterseniz kısa bir açıklama yazın. Son gözden geçirme ve gözden geçiren kaydedilir, sonraki tarih kritikliğe göre ileri alınır; açıklama denetim izine yazılır.

İş sahibi dışında yalnızca Tedarikçi Yöneticisi ve Yönetici gözden geçirmeyi kaydedebilir; bu durumda açıklama zorunludur (kiminle görüşüldü, sonuç ne). Sona ermiş angajman gözden geçirilmez.

## Firma 360

Firmaya tıklayınca tüm bilgileri tek ekranda görürsünüz: özet ve **İlişkiler** (tür, durum, sahip, tarih aralığı, bağlı risk kapsamı şirketi), angajmanlar (tedarikçide), riskler, anketler (tedarikçide), sözleşmeler, kişiler, **kişisel veri** (veri işleyen veya alıcı olduğu KVKK işleme faaliyetleri ve veri işleme sözleşmesi (DPA) durumu) ve **yapay zekâ** (sağladığı yapay zekâ sistemleri). Tedarikçiye özgü uyarılar (ilişki sahibi yok, kritik tedarikçide risk yok) yalnızca tedarikçi ilişkisi olan firmada çıkar.

Tedarikçide Özet'teki **Son 12 ay** bölümü SLA başarısını, değerlendirme puanını, son anket kampanyasının **Anket puanını** (önceki kampanyaya göre değişimle; anonim kampanyada yanıt eşiğin altındaysa gizli) ve performans olaylarının özetini (toplam, öneme ve türe göre sayılar, **Olayları listele**) gösterir.

## Hizmet seviyesi (SLA)

1. **SLA Tanımları → + Yeni**: angajman, ad, birim (%, saat, dakika, adet), hedef, yön (yüksek iyi / düşük iyi), dönem.
2. **SLA Ölçümleri → + Yeni**: dönem başlangıcı ve gerçekleşen değer. "Karşılandı" sistemce hesaplanır.
   - Dönem başlangıcı SLA'nın dönemine uymalıdır: aylık SLA'da ayın, üç aylık SLA'da çeyreğin (1 Ocak, 1 Nisan, 1 Temmuz, 1 Ekim), yıllık SLA'da yılın ilk günü. Henüz başlamamış döneme ve pasif SLA'ya ölçüm girilmez.
   - Değer eksi olamaz; birim % ise 0–100 arasında olmalıdır (SLA hedefinde de).
   - Hedefi tutmayan ölçüm **Performans Olayları**'na kendiliğinden bir *SLA ihlali* olayı yazar (referans: SLA kodu ve dönem, ör. `SLA-0004:2026-10-01`) ve angajmanın iş sahibine ve tedarikçinin ilişki sahibine bildirim gönderir. Aynı ihlal için ayrıca olay girmeyin. Yönetici olay yazmayı `sla.missed_event` parametresiyle kapatabilir; bildirim yine gider. Ölçümler MCP entegrasyonuyla da gelebilir; SLA ölçümü için dosya aktarımı yoktur (dosyayla yalnızca SLA tanımları aktarılır).
   - **Kaynak** alanını sistem doldurur: ekrandan girilen ölçüm *Elle*, entegrasyonla gelen *MCP* olur. *İçe aktarım* kaynağı veri taşımasıyla gelen eski kayıtlarda görünür. Kaynak sonradan değişmez.
3. **Düzeltme.** Kaydedilen ölçüm düzenlenmez; yanlış değer, ölçüm kartındaki **Düzelt** düğmesiyle düzeltilir. Düzeltmeyle hedefin altına düşen ölçüm de SLA ihlali olayı açar.
   - Yeni değeri ve gerekçeyi yazın (en az 20 karakter: neden yanlıştı, doğru değer nereden geldi). İsterseniz notu güncelleyin.
   - "Karşılandı" yeniden hesaplanır. Eski ve yeni değer, hedef sonucu, kaynak ve gerekçe kartın **SLA Ölçüm Düzeltmeleri** bölümünde değişmez satır olarak kalır; ölçümde düzelten kişi ve zaman görünür.
   - Kişinin düzelttiği ölçümün kaynağı *Elle* olur. Entegrasyon (MCP) o ölçümü artık değiştiremez; yalnızca kendi yazdığı ölçümü gerekçeyle düzeltebilir.
4. Art arda kaçırılan SLA, uyum modülündeki otomatik kontrolde başarısızlık olarak görünür.

## Performans

- **Performans Olayları:** SLA ihlali, kesinti, gecikme, eskalasyon ve takdir kayıtları. Olayın kaynağı (Elle, İçe aktarım, MCP) sistemce yazılır ve değişmez; entegrasyonun yazdığı olayı entegrasyon, ekrandan girilen olayı kullanıcı günceller.
- **Referans** (ör. ITSM olay numarası) aynı tedarikçide bir kez kullanılır; büyük/küçük harf farkı gözetilmez. Aynı referansla ikinci olay girilirse kayıt reddedilir ve ileti var olan olayın numarasını verir; o olayı açıp güncelleyin.
- **Angajman seçimi:** olayda ve değerlendirmede angajman isteğe bağlıdır; seçilirse aynı tedarikçinin angajmanı olmalıdır. Başka tedarikçinin angajmanı seçilirse kayıt reddedilir.
- **Performans Değerlendirmeleri:** dönem başı ve sonu, kriter bazında puan (kriterler ve ağırlıkları Yönetim → Değerlendirme Kriterleri'nde) ve yorum. Dönem sonu başlangıçtan önce ve bugünden sonra olamaz; değerlendirme biten dönem için yapılır. Değerlendirme **Taslak** açılır; değerlendiren kişi kartta **Değerlendirme Puanları → + Ekle** ile puanları girer ve **Tamamla** ile kapatır. Taslağı yalnızca değerlendiren (veya Yönetici) değiştirir. Tamamlanan değerlendirme ve puanları **değişmez**.
  - **Tamamla** için tüm etkin kriterler puanlanmış olmalıdır (Yönetici `review.require_all_criteria` parametresiyle "en az bir puan yeter" yapabilir). Pasif kritere puan girilmez.
  - Açılan pencerede **Sonuç kararı** seçin: *Devam*, *Geliştirme planı*, *Uyarı* veya *Çıkış önerisi*. Devam dışındaki kararda **Eylem planı** yazın (ne yapılacak, kim, ne zamana kadar; en az 10 karakter).
  - *Geliştirme planı*, *Uyarı* ve *Çıkış önerisi* kararları (liste `review.approval_outcomes` parametresindedir) **Onay bekliyor** durumuna geçer; bu sırada değerlendirme ve puanlar değişmez. Değerlendiren dışındaki bir Tedarikçi Yöneticisi veya Yönetici kartta **Onayla** ya da **İade et** der; iade gerekçesi (en az 10 karakter) değerlendirene iletilir ve değerlendirme taslağa döner. *Devam* kararı doğrudan tamamlanır.
  - **İşlerim**'de onaylayabilenler **Onayımı bekleyen performans değerlendirmeleri**ni, değerlendiren **Taslak performans değerlendirmelerim** listesinde taslak ve iade edilen değerlendirmelerini (iade notuyla), ilişki sahibi **Değerlendirme vadesi gelen tedarikçilerim** listesinde sorumlu olduğu tedarikçilerin vadesi geçmiş veya yaklaşan değerlendirmelerini görür. Bunlar günlük iş özetine de girer; onaya gönderme, onay ve iade ayrıca bildirimle iletilir.
  - Hata varsa kartta **Düzeltme değerlendirmesi** ile aynı dönem için gerekçeli (en az 20 karakter) yeni değerlendirme açın; tamamlandığında karnede eskisinin yerine sayılır, eski kayıt iz için durur. Karne, değerlendirme takvimi ve otomatik kontrol yalnızca tamamlanmış değerlendirmeleri sayar.
- **[Değerlendirme takvimi](#/schedule):** kritiklik seviyesine göre zamanı gelen ve geciken değerlendirme ve anketler.

## Anketler

1. **Anket Şablonları → + Yeni**: amaç (memnuniyet, risk değerlendirme veya genel) ve sorular. **+ Soru ekle**: 1–5 ölçek, tavsiye (0–10), evet/hayır, tek seçim, çoklu seçim, metin, sayı, tarih. Seçeneklere puan verilebilir; "olumsuz soru" işaretli sorularda "Evet" düşük puan alır. **Önizle** ile katılımcının göreceği formu görün.
   - **Gösterim koşulu:** bir soru, kendisinden *önce* gösterilen bir sorunun yanıtına bağlanabilir. Sıra bölüm sırasına göredir; bölümsüz sorular en sonda gösterilir. Sonra gelen soruya bağlanan koşul, koşulu bozan sıralama ve başka bir sorunun koşulunda kullanılan sorunun kaldırılması reddedilir. Soru kodu (S1, S2…) ilk kayıttan sonra değişmez.
   - Yayımlarken ve kampanya açılırken koşullar yeniden denetlenir; bozuk koşul varsa hangi soruda olduğu yazılır.
2. **Kampanya başlat**: değerlendirilen tedarikçiler, davetliler veya herkese açık katılım, açılış ve kapanış tarihleri. Değerlendirilen dönemin sonu başından önce olamaz.
   - **Değerlendirilenler** sekmesi: **+ Seçerek ekle**, **+ Süzgeçle ekle**, kritikliğe göre toplu ekleme ve **Anket vadesi gelenler**. Süzgeç penceresinde tedarikçi kritikliği, segment, tedarikçi tipi, satın alan / kullanan birim, angajman kritikliği ve "yalnızca anket vadesi geçmiş veya yaklaşan" seçenekleri birlikte uygulanır; **Eşleşenleri göster** eklemeden önce listeyi gösterir. Zaten ekli olan atlanır.
   - **Davetliler** sekmesi → **+ Davet et**: davetli etkin bir platform kullanıcısı olmalıdır. Listede bulunamayan veya devre dışı kişi varsa hiçbir davet eklenmez ve ileti bu kişileri sayar. Birim seçmezseniz kişinin birimi (tek birimi varsa) yazılır; sonuçtaki birim kırılımı buna göre çıkar.
3. Kampanya açılınca davetlilere davet bildirimi gider; açık kampanyaya sonradan eklenen davetliye de gider. Kapanışa `survey.reminder_days` gün (varsayılan 3; 0 hatırlatmayı kapatır) kala, henüz yanıtlamamış davetliye sabah hatırlatma gider; kapanış tarihi uzatılırsa yeniden hatırlatılır.
   Davetliler **Anketlerim** ekranında yanıtlar; yanıt taslak olarak kaydedilir, gönderildikten sonra değişmez. Başlatma ve taslak kaydı işlem kaydına yazılır; anonim kampanyada bu kayıt kişi bilgisi taşımaz.
4. **Kapanış tarihi** geçince yanıt alınmaz; davet İşlerim'den düşer. Kampanya ertesi sabahki zamanlanmış işte kendiliğinden kapanır; kapanış denetim izine "kendiliğinden kapandı" olarak yazılır ve kampanya sahibine bildirim gider. Kampanyanın sürmesi gerekiyorsa tarih geçmeden **Ayarlar**'dan kapanış tarihini uzatın.
5. Kampanya ekranında yanıt oranı ve tedarikçi bazında sonuçlar görünür. Aynı şablonla daha önce yapılmış kampanya varsa genel ve tedarikçi puanının değişimi, **Birim bazında** tabloda birimlerin davet ve yanıt oranı (anonim olmayan kampanyada ortalama puanı da) gösterilir. **Excel'e aktar** sonuçları dosyaya indirir; dosyada kişi bilgisi ve metin yanıtları yoktur, gizli puan dosyada da gizlidir. Risk kategorisi ve eşiği tanımlı sorularda (anketin amacı ne olursa olsun; ör. memnuniyet şablonundaki "Taahhüt edilen sürelere uyum") eşiğin altındaki puan risk sinyali olur ve risk kaydına aktarılabilir: **Risk sinyalleri** tablosunda seçip **Seçilenler için risk aç**. Açık riski olan sinyal ikinci kez risk açmaz. Sinyalin riski **Kapatıldı** ise seçilebilir; kapatılmış risk yeniden kullanılmaz, yeni risk açılır ve eski riskin sahibine bildirim gider.
   - Bir tedarikçi için risk sinyali, en az **`survey.signal_min_responses`** (varsayılan 3) yanıt geldiğinde oluşur. Daha az yanıtı olan tedarikçi sayısı sonuç ekranında belirtilir. Anonim kampanyada kampanyanın en az yanıt eşiği daha büyükse o eşik geçerlidir.
   - Kampanya açıkken sonuçlar **ara sonuçtur**; ekranda belirtilir. Ara sonuçla açılan riskin açıklamasına "Ara sonuç: kampanya açıkken N yanıtla açıldı" yazılır; kapanmış kampanyadan açılan riskte yanıt sayısı yazılır.
   - Açılan riskin iştah eşiği, riskin kategorisi için yayımlanmış iştah beyanından (yoksa `risk.default_appetite` parametresinden) gelir; sinyalden risk açmak için Yönetici olmak gerekmez.
   - Aynı tedarikçi ve kategoride zaten açık bir risk varsa yeni risk açmak yerine sinyal satırındaki **Mevcut riske bağla** ile sinyali o riske kanıt olarak bağlayın. Bağlantı değiştirilemez; risk ayrıntısındaki **Anket sinyalleri** sekmesinde görünür. Risk daha önce değerlendirildiyse "yeniden değerlendirilmeli" işaretlenir ve sahibinin İşlerim'ine düşer. Bağlı sinyal "Kanıt olarak bağlı" görünür ve ondan yeni risk açılmaz.
   - Angajman konulu kampanyada her angajmanın sinyali ayrıdır; sinyalden açılan risk o angajmana bağlanır.

Şablon yayımlandıktan sonra değiştirilmez; değişiklik için **Yeni sürüm oluştur**. Yeni sürümü yayımlarken aynı şablonun yayımda önceki sürümü varsa **Yayımla** penceresinde "önceki yayımlanmış sürümü kullanımdan kaldır" seçeneği işaretli gelir: böylece kampanya açılırken yalnızca yeni sürüm seçilebilir. Önceki sürümle açık kampanyalar sürer. İki sürümü birlikte kullanmak istiyorsanız işareti kaldırın.

**Kullanımdan kaldırma.** Artık kullanılmayacak şablonda **Kullanımdan kaldır** düğmesine basın (onay istenir). Kaldırılan şablonla yeni kampanya açılamaz ve taslak kampanya başlatılamaz; taslak kampanyada **Ayarlar**'dan şablonun yeni sürümünü seçin. Açık kampanya sürer ve düzenlenebilir (ör. kapanış tarihi uzatılır); sonuçlar korunur. Kampanya ekranında şablonun kaldırıldığı uyarısı görünür.

**Anonim kampanya.** Kimin yanıtladığı (davet listesi) görünür, ne yanıtladığı hiçbir yerde kişiyle eşleşmez:

- **En az yanıt** eşiği üç düzeyde uygulanır: kampanya toplamı eşiğin altındaysa sonuç hiç gösterilmez; bir tedarikçinin yanıt sayısı eşiğin altındaysa o tedarikçinin puanı ve risk sinyali gizlenir; bir soruyu (ör. koşullu soru) eşikten az kişi yanıtladıysa o sorunun dağılımı ve yanıtları gizlenir.
- Kampanya açıldıktan sonra eşik düşürülemez, yalnızca artırılabilir.
- Yanıt ve davetteki yanıt zamanı güne yuvarlanır; işlem kaydındaki gönderim anıyla eşleştirilemez.
- Şablonda serbest metin sorusu varsa kampanya ekranında uyarı çıkar: metin yanıtları olduğu gibi gösterilir, üslup veya içerik yazanı belli edebilir.

## Tedarikçi riski

Tedarikçi riski ayrı bir kayıt değildir: Risk Kaydı'nda tedarikçi seçilen kurumsal risktir. Firma 360'taki **Riskler** sekmesinden görünür. Ayrıntı "Risk yönetimi" kılavuzundadır.

## Uyum bağlantıları

Tedarikçi yönetimi için tanımlı otomatik kontroller portal verisinden çalışır: aktif tedarikçinin sahibi atanmış mı, kritik tedarikçi değerlendirmesi zamanında mı, tedarikçi riskleri gözden geçirilmiş mi, biten sözleşmenin sorumlusu belli mi (Sözleşme sahibi sorumluluğu, angajmanın iş sahibi veya firmanın ilişki sahibi), SLA art arda kaçırılıyor mu, kritik tedarikçi ankete konu olmuş mu. Sonuçlar Uyum Panosu'nda görünür.

## Kaynak bulma (kapalı modül)

İş ihtiyaçları ve teklifler ekranları kurumun süreç onayından sonra açılacaktır. Onay adımı dört gözle çalışır: ihtiyacı açan kişi ve kazananı belirleyen (mevcut tedarikçiyi seçen veya teklifler arasından kazananı bildiren) kişi onaylayamaz; onayı başka bir yönetici verir.
