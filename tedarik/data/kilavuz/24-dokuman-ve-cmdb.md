# Dokümanlar ve varlıklar (CMDB)

> Menü: Dokümanlar → Doküman Kütüphanesi; Varlıklar (CMDB). Kimler için: politika ve prosedür sahipleri, süreç sahipleri, BT varlık yöneticileri.

## Doküman yönetimi (ISO 9001 7.5)

Politika, süreç tanımı, prosedür, talimat, form, plan ve kayıtlar **[Doküman Kütüphanesi](#/document-library)** ekranında yönetilir. Dokümanın tüm yaşam döngüsü (oluşturma, kontrol, onay, yayın, gözden geçirme, revizyon, arşiv) tek kartta izlenir. Her yayın değiştirilemez bir **revizyon** bırakır; hangi tarihte hangi sürümün geçerli olduğu her zaman kanıtlanabilir.

### Doküman Kütüphanesi

Kütüphane beş görünümden oluşur:

| Sekme | Ne gösterir |
|---|---|
| Klasörler | Klasör ağacı ve her klasördeki dokümanlar; sayılar alt klasörleri de içerir. |
| Süreçlere göre | Her sürecin dokümanları, süreç–prosedür–talimat–form ağacı hâlinde. |
| Onay akışı | Hazırlıkta, Kontrolde ve Onayda sütunları; gözden geçirme zamanı geçen dokümanlar. |
| Arşiv | Arşivlenen dokümanlar, yerine geçen doküman ve saklama bitiş tarihi. |
| Kodlama ve hiyerarşi | Kod şeması, doküman türleri, hangi türün hangi türün altına bağlanacağı, süreç kısaltmaları. |

Üstteki arama kutusu kod, başlık, süreç veya kişiye göre süzer.

### Klasörler

Kurulumda şu klasör yapısı önerilir; Yönetici adını, sırasını ve kabul ettiği türleri değiştirebilir, alt klasör ekleyebilir:

- **Politikalar ve yönetim sistemi** — politika
- **Süreç dokümanları** — süreç tanımı, prosedür, talimat, iç standart, rehber. Alt klasörleri süreç kategorileriyle (ISO/IEC 20000-1) aynıdır.
- **Formlar ve şablonlar** — form
- **Planlar** — plan
- **Sözleşme ve anlaşma metinleri** — sözleşme maddesi
- **Kayıtlar** — kayıt sınıfları
- **Dış kaynaklı dokümanlar** — standart, mevzuat, müşteri ve tedarikçi dokümanları

Yeni dokümanda klasör kendiliğinden önerilir: türü kabul eden ilk klasör seçilir, sürecin kategorisine uyan alt klasör varsa oraya yerleşir. Öneriyi formda değiştirebilirsiniz. İçinde doküman olan klasör pasifleştirilemez; önce dokümanları taşıyın.

### Doküman kodu

Kod sunucuda, kaydedilirken verilir ve elle yazılmaz. Varsayılan şema `{tür}-{süreç}-{sıra}` biçimindedir:

| Örnek | Anlamı |
|---|---|
| PR-OLY-001 | Olay Yönetimi sürecinin 1. prosedürü |
| TL-HSY-002 | Hizmet Sürekliliği sürecinin 2. talimatı |
| POL-BGY-001 | Bilgi Güvenliği politikası |
| FR-GNL-001 | Sürece bağlı olmayan 1. form |

- Tür kısaltmaları (POL, SUR, PR, TL, FR, PL, STD, RH, SZ, KY) ve şema **Kodlama ve hiyerarşi → Kuralları düzenle** ile değiştirilir (Yönetici). Penceredeki kurallar tek işlemde kaydedilir: biri geçersizse hata iletisi hangi kural olduğunu söyler ve hiçbiri kaydedilmez.
- Süreç kısaltması süreç kartında tutulur (2–6 Latin büyük harf veya rakam, tekil). Boşsa adından türetilir (ör. Olay Yönetimi → OLY) ve kaydedilir.
- **Yeni doküman** formunda tür ve süreç seçildikçe verilecek kod önizlenir; önizleme sıra numarasını tüketmez.
- Hiç yayımlanmamış taslakta tür veya süreç değişirse kod yeniden verilir. Yayımlanmış dokümanın kodu değişmez.

### Doküman hiyerarşisi: süreç – prosedür – talimat – form

Her doküman bir **üst dokümana** bağlanabilir. Hangi türün hangi türlerin altına bağlanabileceği kurallarda tanımlıdır:

| Tür | Bağlanabileceği üst türler |
|---|---|
| Süreç tanımı | Politika |
| Prosedür | Süreç tanımı, Politika |
| Talimat | Prosedür, Süreç tanımı |
| Form | Talimat, Prosedür, Süreç tanımı |
| Kayıt | Form, Talimat, Prosedür |

- Alt doküman sürecini üst dokümandan alır.
- Arşivdeki bir doküman üst doküman olarak seçilemez; döngü kurulamaz.
- Doküman kartının **Hiyerarşi** sekmesi üst zinciri ve tüm alt dokümanları gösterir; **+ Alt doküman** ile alt doküman doğrudan açılır.
- Süreç kartının Dokümanlar bölümü aynı ağacı gösterir: o sürecin politikası, prosedürü, talimatları ve formları tek yerde.

### Yaşam döngüsü

```
Taslak → Kontrolde → Onayda → Yayımlandı → (yeni revizyon) → … → Arşivde
```

Üç kişi rol alır: **hazırlayan** (dokümanı açan), **kontrol eden** ve **onaylayan**. Kontrol eden onaylayan ile, ikisi de hazırlayan ile aynı kişi olamaz.

1. **Yeni doküman**: başlık, tür, süreç, klasör, üst doküman, sahip, kontrol eden, onaylayan, gizlilik, gözden geçirme sıklığı.
2. **Dosya yükle**: taslak dosyası (en çok 12 MB). Dosya özeti (SHA-256) saklanır ve her indirmede doğrulanır.
3. **Kontrole gönder**: değişiklik özetini yazın. Doküman kontrol edenin İşlerim listesine düşer.
4. Kontrol eden içeriği doğrular: **Kontrol edildi, onaya gönder** ya da gerekçeyle **İade et** (doküman taslağa döner).
5. Onaylayan **Onayla ve yayımla** der ya da gerekçeyle iade eder. Dokümanı kontrol eden kişi onaylayamaz.
6. Yayımlanınca yürürlük tarihi ve sonraki gözden geçirme tarihi atanır. Revizyonda hazırlayan, kontrol eden, onaylayan, revizyon nedeni, dosya ve **referans bağlantısı** kalıcı olarak saklanır.

Yayımlanmış dokümanda **Düzenle** yalnızca künye alanlarını (sahip, kişiler, süreç, birim, klasör, üst doküman, gizlilik, sıklıklar, açıklama) değiştirir. İçerik, tür ve **referans bağlantısı** yürürlükteki revizyonun parçasıdır; bunlar için yeni revizyon başlatın. Kartta **Yürürlükteki dosya** yalnızca son revizyonun dosyasıdır; son revizyon dosyasız, yalnızca bağlantıyla yayımlandıysa kart **Yürürlükteki içerik** olarak o bağlantıyı gösterir.

Kontrol adımı Yönetici tarafından kurallarda (`documents.check_step`) kapatılabilir. Kapalıyken kontrol eden zorunlu değildir: kontrol eden atanmamış doküman **Kontrole gönder** ile doğrudan Onayda durumuna geçer; kontrol eden atanmışsa adım kapalıyken de doküman önce Kontrolde durumuna gider.

### Gözden geçirme ve revizyon

- Gözden geçirme zamanı gelen doküman sahibin İşlerim listesine düşer.
- Değişiklik gerekmiyorsa sahip **Gözden geçirildi** der ve notunu yazar; sonraki gözden geçirme tarihi ileri alınır, revizyon açılmaz.
- Değişiklik gerekiyorsa **Yeni revizyon başlat** ve **revizyon nedenini** seçin: Periyodik gözden geçirme, Süreç değişikliği, Mevzuat / standart değişikliği, Denetim bulgusu / DÖF, Risk veya olay sonrası, Organizasyon değişikliği, İyileştirme önerisi, Hata düzeltme, Diğer. Yeni revizyon yayımlanana kadar son yayımlanan revizyon yürürlükte kalır.
- Yeni revizyonu doküman sahibi veya yönetim seviyesi (Tedarikçi Yöneticisi, Yönetici) başlatır; düğme yalnızca onlara görünür. Başlatan hazırlayan olur. Sahip dışında biri başlatırsa sahibe bildirim gider. Değişiklik öneren diğer kullanıcılar önerisini doküman sahibine iletir.
- **Revizyonlar** sekmesi tüm sürümleri (tarih, neden, değişiklik özeti, hazırlayan, kontrol eden, onaylayan, dosya) listeler. **Geçmiş** sekmesi her adımı (oluşturma, gönderme, kontrol, iade, onay, revizyon başlatma, gözden geçirme, arşiv) değiştirilemez şekilde gösterir.

### Arşiv

Artık kullanılmayacak doküman **Arşivle** ile gerekçe yazılarak arşive alınır. Yerine yayımlanmış başka bir doküman geçtiyse **Yerine geçen doküman** seçilir; iki doküman birbirine bağlı görünür. Saklama bitiş tarihi dokümandaki saklama süresinden, o boşsa kurallardaki arşiv saklama süresinden (varsayılan 10 yıl) hesaplanır. Saklama süresi 0 yıl girilen dokümanın saklama sonu arşiv günüdür. Arşivdeki doküman değiştirilemez, üst doküman olarak seçilemez; revizyonları ve dosyaları okunabilir kalır.

### Süreç bazlı erişim

Gizlilik düzeyi **Gizli** veya **Kısıtlı** olan dokümanların dosyalarını yalnızca şu kişiler açar:

- dokümanın sahibi, hazırlayanı, kontrol edeni ve onaylayanı;
- dokümanın bağlı olduğu sürecin sahibi;
- sürecin veya dokümanın birimine üye kullanıcılar;
- dokümanın açık okundu beyanı kampanyasına dahil edilen kullanıcılar (yalnızca kampanya açıkken ve kampanyanın revizyonu yürürlükteyken; kampanya kapanınca veya yeni revizyon yayımlanınca bu yoldan erişim biter);
- Yönetici ve iç denetçi.

Diğer kullanıcılar dokümanın künyesini görür, dosyasını göremez; kartta kime başvuracağı (süreç sahibi) yazar. Hangi gizlilik düzeylerinin korunacağı kurallardan değiştirilir.

### Okundu beyanı

Çalışanların bir politikayı okuduğunu kanıtlamak için Uyum → Okundu Beyanı Kampanyaları kullanılır (ayrıntı "Uyum ve denetim" kılavuzunda).

### Bağlantılar

Doküman kontrollere (kontrolün dayanağı), standart maddelerine (maddeyi karşılayan doküman), süreklilik planlarına ve süreçlere bağlanır; hepsi doküman kartının **İlişkiler** sekmesinde görünür.

## Varlıklar (CMDB)

CMDB uygulama ve altyapı öğelerini (CI) tutar. Kayıtlar ServiceNow CMDB'den salt okunur senkronla veya MCP entegrasyonuyla gelir; platform ServiceNow'a hiç yazmaz.

### CMDB Panosu

**[CMDB Panosu](#/cmdb)**: CI sayıları, türler, son senkron ve **risk kuralları**:

| Kural | Bulduğu |
|---|---|
| Destek dışı işletim sistemi | Üreticinin destek bitiş tarihi geçmiş İS |
| Destek dışı uygulama | Destek bitiş tarihi geçmiş yazılım |
| Eksik kritik yama | Kritik yama süresi aşılmış sunucular |
| Uzun süre yeniden başlatılmama | Eşikten uzun süredir açık kalan sunucular |

Eşikler ve kural risklerinin sahibi (`risk_owner`, bir kullanıcı adı) Yönetim → Politika Parametreleri → `cmdb.rules` içindedir; kullanıcı olmayan bir değer (ör. ekip adı) kaydedilmez. Bir kural için yalnızca değiştirmek istediğiniz anahtarı yazmanız yeterlidir (ör. `{"patch": {"max_days": 20}}`); yazılmayan anahtarlar (`enabled`, `classes` vb.) varsayılandan gelir. Bilinmeyen anahtar, sınıf veya ortam ve sınır dışı gün değerleri kaydedilmez. Kurallar her senkronun ardından ve Yönetici **Kuralları değerlendir** dediğinde çalışır; kural CI düzeyinde **maruziyet** kaydı açar ve şirket bazında bir kurumsal riskte toplar; etkilenen CI'lar riske bağlanır. Sorun giderilince maruziyet kendiliğinden kapanır. Kural riski kapatıldıktan sonra sorun yeniden oluşursa kapalı risk yeniden kullanılmaz: yeni risk açılır, CI'lar ona bağlanır ve eski riskin sahibine bildirim gider. Kapanış sırasında süren maruziyet yeni risk açmaz.

### CI'lar nerede kullanılır

- **BİA:** sürecin bağlı olduğu uygulamalar CMDB'den seçilir. CI'daki **Yedekleme aralığı (saat)** platformda girilen yerel alandır (ServiceNow'dan gelmez, senkron üzerine yazmaz); BİA'nın RPO'suyla karşılaştırılır ve aralık RPO'dan uzunsa veya girilmemişse BİA'nın Açıklar listesinde görünür. CI'ın **Destek veren tedarikçi**si BİA'da dolaylı tedarikçi bağımlılığı olarak listelenir.
- **Süreklilik planı:** kurtarılacak uygulamalar.
- **Risk:** etkilenen CI'lar.
- **Veri kaynakları:** veri kaynağının çalıştığı CI; soy kütüğü etki analizi bu bağdan BİA'lı süreçleri bulur.
- **Yapay zekâ sistemleri:** sistemin CMDB öğesi.

### Senkron

ServiceNow bağlantısı Yönetim → Entegrasyonlar'da tanımlanır. Her senkron değiştirilemez bir çalıştırma kaydı bırakır (Yönetim → CMDB Senkron Çalıştırmaları).

- **ServiceNow'dan senkronize et** son senkrondan bu yana değişen CI'ları alır (artımlı).
- **Tam senkron** tüm CI'ları yeniden okur. ServiceNow'da artık görünmeyen (ör. emekliye ayrılan) CI silinmez, **eski** işaretlenir ve kural değerlendirmesinden çıkar. Elle girilen ve MCP ile itilen CI'lar bu işaretlemeden etkilenmez.
- Gece görevi son başarılı tam senkron `cmdb.full_sync_days` (varsayılan 7) günden eskiyse kendiliğinden tam senkron yapar. Panodaki **Son senkron** göstergesi son tam senkronun tarihini gösterir; süresi geçmişse uyarı renginde görünür.
- MCP ile itilen CI'lar için kaldırma bilgisi itmeyle gelir (`removed` listesi veya `complete` bayrağı; MCP sözleşmesi). MCP sunucusu tanımlıysa Yönetici **MCP bağlantısını sına** ile bağlantıyı veri yazmadan dener.
