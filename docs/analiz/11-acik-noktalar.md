# 11. Açık noktalar özeti ve öncelikler

> Özet: Bölüm 01–10'da 450 açık nokta kayıtlıdır; 229 tanesi tamamen, 3 tanesi kısmen giderildi (giderme tarihi kalemin notundadır). Bu bölüm açık noktaları türe ve bölüme göre sayar, giderilmesi önerilen sırayı verir ve tam listeyi tek tabloda toplar. Ayrıntı, kabul ve öneri metni ilgili bölümdedir.

## 11.1 Dağılım

| Bölüm | Risk | Eksik | Çelişki | Karar bekliyor | Toplam | Giderildi |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [01. Platform ortak işleyişi](01-platform.md) | 17 | 20 | 8 | 2 | 47 | 45 |
| [02. Firma ve tedarikçi yönetimi](02-firma-ve-tedarikci.md) | 8 | 27 | 8 | 1 | 44 | 19 |
| [03. Tedarikçi performansı ve anketler](03-performans-ve-anket.md) | 11 | 14 | 10 | 2 | 37 | 21 |
| [04. Kurumsal risk yönetimi](04-risk-yonetimi.md) | 16 | 26 | 8 | 6 | 56 | 25 |
| [05. Kontrol yönetimi ve uyum çerçevesi](05-kontrol-ve-uyum.md) | 11 | 24 | 7 | 2 | 44 | 18 |
| [06. Denetim ve güvence](06-denetim-ve-guvence.md) | 16 | 23 | 9 | 2 | 50 | 25 |
| [07. İş sürekliliği ve kriz yönetimi](07-is-surekliligi.md) | 8 | 24 | 5 | 2 | 39 | 13 |
| [08. Süreç kataloğu, doküman ve varlık (CMDB) yönetimi](08-surec-dokuman-cmdb.md) | 13 | 23 | 7 | 0 | 43 | 21 |
| [09. Veri yönetişimi](09-veri-yonetisimi.md) | 10 | 29 | 7 | 1 | 47 | 17 |
| [10. Kişisel veri (KVKK/GDPR) ve yapay zekâ yönetişimi](10-kisisel-veri-ve-yz.md) | 19 | 13 | 9 | 2 | 43 | 28 |
| **Toplam** | **129** | **223** | **78** | **20** | **450** | **232** |

Türler: **Risk** kuralın aşılabildiği veya verinin yanlış kişiye ulaşabildiği durum; **Eksik** iyi pratiğe göre bulunması beklenen ama olmayan işlev; **Çelişki** kılavuz, karar metni veya ekran ile kodun farklı söylediği yer (kod esastır); **Karar bekliyor** kurumun seçmesi gereken tasarım konusu. "Giderildi" sütunu tamamen veya kısmen giderilenleri sayar.

## 11.2 Önerilen giderme sırası

Sıra, etkinin büyüklüğüne ve giderme maliyetine göre önerilmiştir. Gruplar art arda ele alınabilir; her grup testleri, kılavuz güncellemesi ve dağıtımla birlikte tek adımda kapatılacak büyüklüktedir. Listede olmayan açık noktalar bölüm sırasıyla, kullanıcı geri bildirimine göre ele alınır.

### Ö1. Yetki ve veri görünürlüğü

Rol, birim kapsamı veya dış denetçi sınırının dışına veri çıkıyor ya da yetki denetimi atlanıyor. Kurumda gerçek veriyle kullanılmadan önce kapatılmalı.

Durum: 15 kalemden 15 tanesi giderildi.

| Kimlik | Tür | Konu | Öneri | Durum |
| --- | --- | --- | --- | --- |
| [PLT-AN-15](01-platform.md) | Risk | Tekrar koruması saklanan yanıtı rotanın yetki denetiminden önce döndürür ve anahtarı kullanıcıya bağlamaz. | Anahtarı kullanıcı ve rota ile birleştirin; yanıtı yetki denetiminden sonra döndürün; gizli alanları saklamayın; saklama süresi tanımlayın. | Giderildi |
| [PLT-AN-40](01-platform.md) | Risk | Genel arama kanıt görünürlük süzgecini ve kaynakların satır süzgecini uygulamaz. | Aramada `evidence_filter` ve satır süzgeçlerini uygulayın. | Giderildi |
| [PLT-AN-35](01-platform.md) | Risk | Kaynak başına dışa aktarma, listelemedeki satır süzgecini ve kayıt okuma kuralını uygulamaz. | Dışa aktarmada listeleme ile aynı süzgeci kullanın. | Giderildi |
| [DNT-AN-45](06-denetim-ve-guvence.md) | Risk | Test sonucu bağlam ucu satır süzgecini uygulamaz: dış denetçi atanmadığı denetimin test sonucunu ayrıntı, tanım ve kaynak bilgisiyle okur; aynı kaydın düz ucu "bulunamadı" döner (doğrulandı). | Bağlam ucunda `can_read` denetimi. | Giderildi |
| [DNT-AN-47](06-denetim-ve-guvence.md) | Risk | Dış denetçi bayrağı role bağlı değildir; Görüntüleyici rolündeki hesap da dış denetçi olur (doğrulandı). | Bayrakta rolü Denetçi'ye sabitleyin. | Giderildi |
| [PRF-AN-30](03-performans-ve-anket.md) | Risk | Kampanya tuzu "gizli" olarak tasarlanmıştır ama genel liste ve kayıt okuma uçlarında her okuma yetkilisine, dışa aktarımda Tedarikçi Yöneticisi ve Yöneticiye döner (yalnızca kampanya bağlamı gizler). | Tuzu tüm okuma ve dışa aktarım yanıtlarından çıkarın; anonim kampanyada davet ve iz zamanını güne yuvarlayın. | Giderildi |
| [PRF-AN-29](03-performans-ve-anket.md) | Risk | Anonim kampanyada en az yanıt eşiği kampanya toplamına uygulanır; tek yanıtı olan bir hedefin puanı, soru dağılımı ve metin yanıtları sonuçta görünür. | Eşiği hedef ve bölüm düzeyinde de uygulayın; açıldıktan sonra eşik yalnızca artırılabilsin; anonim kampanyada metin sorusu için tasarımcıya uyarı gösterin. | Giderildi |
| [SDV-AN-28](08-surec-dokuman-cmdb.md) | Risk | Korunan dokümanın dosya adları ve SHA-256 özetleri, Doküman Dosyaları ve Doküman Revizyonları liste uçlarından okuma yetkisi olan herkese açıktır. | Korunan düzeyde bu listelere satır süzgeci uygulamak ya da bunu bilinçli kabul olarak kayda geçirmek. | Giderildi |
| [KVY-AN-15](10-kisisel-veri-ve-yz.md) | Risk | Karar ve uygulama uç noktaları sistem rolünü denetlemez (`authz.check` yok); veri sahibi olarak adı yazılı Görüntüleyici veya Denetçi karar verebilir. | Ayrımı `docs/KARARLAR.md`'ye yazmak veya en az yazma seviyesi istemek. | Giderildi |
| [KVY-AN-32](10-kisisel-veri-ve-yz.md) | Risk | Gösterge kalemleri, madde okuyabilen tüm rollere (Birim Kullanıcısı ve Görüntüleyici dâhil) ihlal kodu ve başlığını, başvuru kodunu gösterir; bu kayıtların okuma kısıtı bu ekranda aşılır. | Kalemleri okuyucunun ilgili kaynaktaki yetkisine göre süzmek, yetkisize yalnızca sayı göstermek. | Giderildi |
| [RSK-AN-41](04-risk-yonetimi.md) | Risk | Kayıp olaylarında birim kapsamı tanımlı değildir; Birim Kullanıcısı tüm birimlerin olaylarını değiştirebilir (CLAUDE.md: Birim Kullanıcısının yazdığı her kaynak `scope` tanımlar). | Kapsamı olayın birimi, yoksa bağlı riskin kapsamından tanımlamak. | Giderildi |
| [RSK-AN-37](04-risk-yonetimi.md) | Karar bekliyor | Yanıt uç noktası rol denetimi yapmaz (CLAUDE.md her uç noktada `authz.check` ister); Görüntüleyici yanıt yazabilir. | Bkz. bölüm. | Giderildi |
| [FRM-AN-02](02-firma-ve-tedarikci.md) | Risk | Aktarım uç noktaları yalnızca yönetim seviyesini (`authz.require(..., "manage")`) ister, hedef kaynağın yazma yetkisini denetlemez; Tedarikçi Yöneticisi dosyayla Birim ve Tedarikçi Tipi açıp güncelleyebilir, oysa bu kaynaklar formda yalnızca Yöneticiye açıktır. | İçe aktarımda `authz.check(principal, res, "write")` çağrılsın; Aktarım ekranı yalnızca yazılabilir kaynakları listelesin. | Giderildi |
| [DNT-AN-39](06-denetim-ve-guvence.md) | Risk | SoA CSV hücreleri formül enjeksiyonuna karşı korunmaz; izlenebilirlik CSV'si korunur (K-043). | Aynı koruma işlevini kullanın. | Giderildi |
| [PLT-AN-28](01-platform.md) | Risk | Sabah özetinin kimlik hesabı oturumdakinden farklıdır: erişim süresi dolmuş hesap ayıklanmaz. | Özeti oturumdaki gibi erişim süresi, son uygulama rolü ve denetim atamasıyla hesaplayın. | Giderildi |

### Ö2. Görev ayrılığı ve onay

Onay, dört göz veya hat bağımsızlığı tek kişi tarafından aşılabiliyor. Denetimde kontrol tasarımının etkinliği sorgulanır.

Durum: 14 kalemden 14 tanesi giderildi.

| Kimlik | Tür | Konu | Öneri | Durum |
| --- | --- | --- | --- | --- |
| [DNT-AN-01](06-denetim-ve-guvence.md) | Risk | Planın Durum alanı genel güncelleme ucunda yazılabilir: Denetçi kendi taslak planını genel kayıt güncellemesiyle "Onaylı" yapabilir; Yönetici ve dört göz denetimi atlanır, Onaylayan boş kalır (geçici veritabanında doğrulandı). | Durumu salt okunur yapın; geçişleri yalnızca onay ve kapatma uçlarına bağlayın. | Giderildi |
| [DNT-AN-02](06-denetim-ve-guvence.md) | Risk | Kalem kuralları onay ucunda değil kayıt düzeyinde eksik: onaylı plana genel uçtan kalem eklenebilir veya kalem değiştirilebilir; "Denetim aç" ucu plan durumunu ve kalem durumunu (Ertelendi, İptal) denetlemez, taslak plan kaleminden denetim açılabilir (doğrulandı). | Kalem için `before_save` (plan taslak değilse yalnızca durum) ve açma ucunda "plan Onaylı ve kalem Planda" koşulu. | Giderildi |
| [RSK-AN-22](04-risk-yonetimi.md) | Risk | İştah üstü risk "Kapat" kararıyla, Yönetici onayı ve istisna gerekçesi olmadan sonlandırılabilir. | İştah üstü riskin kapanışını da farklı Yönetici onayına bağlamak veya kapanış gerekçesi türü (risk ortadan kalktı, faaliyet devredildi) istemek. | Giderildi |
| [RSK-AN-23](04-risk-yonetimi.md) | Risk | Riskin "Risk iştahı eşiği" alanı yazma yetkisi olan herkesçe (Birim Kullanıcısı dahil) değiştirilebilir; iştah yükseltilip yeniden değerlendirilen risk iştah içi sayılır ve Yönetici onayı gerekmez. | Alanı yalnızca Yöneticinin değiştirebileceği ya da kategori beyanından okunan alana çevirmek. | Giderildi |
| [KNT-AN-09](05-kontrol-ve-uyum.md) | Risk | Kontrolde uygulayıcı tanımlı değilse veya uygulayıcı sahiple aynıysa görev onaysız tamamlanır. | Kritik ve yüksek kontrollerde "uygulayıcı ≠ sahip" kuralını politika parametresiyle zorunlu kılın. | Giderildi |
| [KNT-AN-10](05-kontrol-ve-uyum.md) | Risk | Yönetici her görevde onaylayıcının yerine onay verebilir. | Yönetici onayında gerekçe isteyin ve kayıtta "vekâleten onay" olarak ayırın. | Giderildi |
| [KNT-AN-17](05-kontrol-ve-uyum.md) | Risk | Üçüncü hattın birinci hattan bağımsızlığı sistemce sağlanmaz. | Test kaydında kaydedenin kontrol sahibi, uygulayıcı veya örneklemdeki icrayı yapan ya da onaylayan olmasını reddedin. | Giderildi |
| [VY-AN-13](09-veri-yonetisimi.md) | Risk | Onay hakkı sistem rolüne bakmaz: terim sahibi olarak yazılmış bir Denetçi veya Görüntüleyici terimi onaylayabilir ve kullanım dışı bırakabilir. | Onaylayıcıda en az yazma yetkisi aramak veya bunu bilinçli kabul olarak karar kaydına yazmak. | Giderildi |
| [VY-AN-14](09-veri-yonetisimi.md) | Risk | Onaylı terimin veri yöneticisi, sürüm ve onay gerektirmeden terim sahibini değiştirebilir; kendini sahip yaparak sonraki önerilerin onaylayıcısı olur. | Sahip değişikliğini önerilebilir alana almak veya yalnızca yönetim yetkili kullanıcıya bırakmak. | Giderildi |
| [PLT-AN-08](01-platform.md) | Risk | Son etkin Yöneticinin rolünün düşürülmesini veya devre dışı bırakılmasını engelleyen kural yoktur; Yönetici kendi rolünü de düşürebilir. | "en az bir etkin Yönetici" kuralı ekleyin. | Giderildi |
| [PLT-AN-09](01-platform.md) | Risk | "Geçici parola ver" işlemi devre dışı hesabı yeniden etkinleştirir. | Parola sıfırlama etkinlik durumunu değiştirmesin. | Giderildi |
| [KVY-AN-29](10-kisisel-veri-ve-yz.md) | Risk | Dört göz ilk açanı esas alır; içeriği başka bir veri koruma rolü yazsa da o kişi onaylayabilir. | Son düzenleyeni ve göndereni de onaydan dışlamak. | Giderildi |
| [KVY-AN-37](10-kisisel-veri-ve-yz.md) | Risk | Sınıflandırma tek kişiyle tamamlanır; onay yoktur; Birim Kullanıcısı kendi biriminin sistemini "Asgari risk" olarak kaydedebilir; geçmiş yalnızca denetim izindedir. | Ek III alanı veya istisna seçilip yüksek risk dışı çıkan sonuçta uyum sorumlusu onayı. | Giderildi |
| [DNT-AN-16](06-denetim-ve-guvence.md) | Risk | Teslim eden kişi talep kaydında tutulmaz (yalnızca denetim izinde ve oluşan kanıtın yükleyeninde); denetçi kişi adına teslim ederse aynı denetçi inceleyebilir (kural yalnızca talep edilen kişiyi dışlar; veri modeli belgesi "teslim eden inceleyemez" der). | `submitted_by` alanı ve inceleyen ≠ teslim eden. | Giderildi |

### Ö3. Kayıt bütünlüğü ve göstergelerin güvenilirliği

Sonuçlanmış kayıt değişebiliyor, iz eksik kalıyor veya bir gösterge kurala aykırı biçimde iyileştirilebiliyor. Raporların kanıt değeri bu kalemlere bağlı.

Durum: 16 kalemden 16 tanesi giderildi.

| Kimlik | Tür | Konu | Öneri | Durum |
| --- | --- | --- | --- | --- |
| [PLT-AN-01](01-platform.md) | Risk | Başarılı ve başarısız giriş ile çıkış denetim izine yazılmaz; yalnızca son giriş zamanı tutulur. | `LOGIN`, `LOGIN_FAILED`, `LOGOUT` olaylarını denetim izine yazın. | Giderildi |
| [PLT-AN-17](01-platform.md) | Risk | Denetim izi güncellemede yalnızca gönderilen yeni değerleri tutar; önceki değerler yoktur. | Değişen alanların önceki değerlerini de yazın. | Giderildi |
| [DNT-AN-08](06-denetim-ve-guvence.md) | Risk | Sonuçlandırılmış denetimde yalnızca durum ve kapsam korunur; denetim sonucu, genel görüş, yönetici özeti, ad ve tarihler sonradan değiştirilebilir (doğrulandı). | Tamamlandı'dan sonra bu alanları kilitleyin; düzeltme gerekçeli ve izli ayrı işlem olsun. | Giderildi |
| [DNT-AN-35](06-denetim-ve-guvence.md) | Risk | Rapor anlık hesaplanır, yayımlanmış sürüm saklanmaz; dipnot "değiştirilemez kayıtlardan üretilmiştir" der, ama bulgu, yanıt, DÖF, özet ve (DNT-AN-08) sonuç değişebilir. | Tamamlamada rapor anlık görüntüsü ve SHA-256 ile değişmez kayıt. | Giderildi |
| [DNT-AN-24](06-denetim-ve-guvence.md) | Risk | Bulgu hiç DÖF olmadan kapatılabilir (doğrulandı); arayüz metni "Kapanış, düzeltici faaliyetlerin etkinliğinin doğrulandığını gösterir" der. | Yüksek/kritik bulguda en az bir tamamlanmış DÖF veya gerekçe zorunluluğu (politika). | Giderildi |
| [KNT-AN-11](05-kontrol-ve-uyum.md) | Çelişki | K-038 ve kılavuz 22 zamanında icra oranının gönderim tarihine göre hesaplandığını söyler. | Oranı sunucu kayıt zamanına göre hesaplayın; beyan edilen icra tarihini ayrı alanda tutun. | Giderildi |
| [KNT-AN-12](05-kontrol-ve-uyum.md) | Risk | İptal edilen görev zamanında icra oranının paydasından çıkar ve aynı dönem için yeni görev açılmaz. | İptali paydada "yapılmadı" sayın veya iptal oranını ayrı gösterin. | Giderildi |
| [BCM-AN-20](07-is-surekliligi.md) | Risk | Hedef kurtarma süresi otomatik türetildiğinde "hedef aşıldıysa Başarılı olamaz" kuralı aynı kayıtta denetlenmez: kural türetmeden önce birleştirilmiş veriye bakar. | Türetilen hedefi kural denetiminden önce birleştirin; test ekleyin. | Giderildi |
| [KVY-AN-12](10-kisisel-veri-ve-yz.md) | Risk | Değişmezlik `immutable=True` tetikleyicisiyle değil, yalnızca kullanıcı adına çalışan kancayla sağlanır; sistem yolları ve doğrudan veritabanı erişimi kapsanmaz. | Tamamlanan kayıtları veritabanı tetikleyicisiyle korumak. | Giderildi |
| [KVY-AN-20](10-kisisel-veri-ve-yz.md) | Risk | Kapanmış başvuru API ile yeniden açılabilir; başvuru tarihi sonradan değiştirilip son gün kaydırılabilir (iz yalnızca denetim izinde). | Kapanış sonrası kilit; tarih değişikliğine gerekçe. | Giderildi |
| [KVY-AN-25](10-kisisel-veri-ve-yz.md) | Risk | Tespit zamanı "Düzenle" ile değiştirilebilir, son zaman kayar; API ile "Bildirilecek" kararı yeni gerekçe istenmeden "Bildirim gerekmiyor"a çevrilebilir (eski gerekçe yeterli sayılır); kapalı kayıt yeniden açılabilir. | Tespit zamanını kilitlemek; karar değişiminde yeni gerekçe; kapanış sonrası kilit. | Giderildi |
| [PRF-AN-11](03-performans-ve-anket.md) | Çelişki | Proje kuralı (CLAUDE.md) değerlendirme kayıtlarının `immutable=True` ile değişmez tanımlanmasını ister; Performans Değerlendirmeleri ve Değerlendirme Puanları değiştirilebilir ve kapsamdaki her yazma yetkilisi (değerlendirenden başkası da) puanı sonradan değiştirebilir. | "tamamlandı" adımı ekleyip tamamlanan değerlendirmeyi ve puanlarını değişmez yapın; düzeltme gerekçeli yeni değerlendirmeyle yapılsın. | Giderildi |
| [SDV-AN-14](08-surec-dokuman-cmdb.md) | Risk | Referans bağlantısı künye alanı sayıldığı için yayımlanmış dokümanda revizyon açılmadan değiştirilebilir. | Bağlantıyı künye dışına almak veya revizyon kaydına yazmak. | Giderildi |
| [RSK-AN-13](04-risk-yonetimi.md) | Risk | Anket ve CMDB kökenli risk kapatılmış olsa bile aynı köken başvurusuyla yeniden kullanılır: sinyal tekrar oluştuğunda yeni risk açılmaz, CMDB kuralı CI'ları kapalı riske bağlamayı sürdürür. | Kapalı riskte yeni risk açmak veya riski yeniden açma önerisiyle sahibine bildirmek. | Giderildi |
| [SDV-AN-38](08-surec-dokuman-cmdb.md) | Risk | Kapatılmış bir kural riski yeniden kullanılır. | Kapalı riskte yeniden açma ya da yeni risk açma kuralı ve risk sahibine bildirim. | Giderildi |
| [RSK-AN-19](04-risk-yonetimi.md) | Risk | Değerlendirmeden sonra olasılık veya etki değişirse içsel puan güncellenir ama seviye eski artık puana göre kalır; ısı haritası (içsel) ile seviye dağılımı (artık) birbirini tutmaz. | Olasılık/etki değişikliğinde riski "yeniden değerlendirilmeli" olarak işaretlemek. | Giderildi |

### Ö4. İşletim ve süreklilik

Arka plan işleri, bildirimler ve yedek izlenmiyor; sessiz hata riski var.

Durum: 5 kalemden 5 tanesi giderildi.

| Kimlik | Tür | Konu | Öneri | Durum |
| --- | --- | --- | --- | --- |
| [PLT-AN-45](01-platform.md) | Risk | Periyodik işlerin çıktısı atılır ve çalışıp çalışmadıkları izlenmez. | Her işin son çalışma zamanını ve sonucunu kaydedin; sağlık kontrolüne "periyodik iş gecikti" maddesi ekleyin; otomatik kontrolü özetten önceye alın. | Giderildi |
| [PLT-AN-47](01-platform.md) | Risk | Yedek yalnızca aynı sunucuda ve 14 gün tutulur. | Sunucu dışı ve şifreli kopya alın, anahtarı ayrı saklayın, dönemsel geri yükleme denemesini kayda bağlayın. | Giderildi |
| [PLT-AN-26](01-platform.md) | Risk | Kanal olay anında kapalıysa bildirim hiç kaydedilmez. | Olayı "Atlandı — kanal kapalı" olarak kaydedin. | Giderildi |
| [DNT-AN-13](06-denetim-ve-guvence.md) | Risk | Gözden geçirme bildirimi alıcıları `tdr_user_roles` içindeki Denetçilerdir; Entra modunda bu tablo kullanılmaz, bildirim alıcısız kalır. | Alıcıyı oturum rolü kaynağından belirleyin. | Giderildi |
| [PLT-AN-04](01-platform.md) | Risk | Geçici parolanın geçerlilik süresi yoktur ve değiştirilene kadar tekrar tekrar kullanılabilir. | Geçici parolaya süre koyun (ör. 72 saat). | Giderildi |

### Ö5. Yapısal tema: kişi alanlarının kullanıcıya bağlanması

Sahip, sorumlu ve onaylayıcı alanlarının çoğu serbest metin. İşlerim, bildirim ve görev ayrılığı kuralları ad eşleşmesine dayanıyor. Tek bir ortak değişiklikle birçok açık nokta birlikte kapanır.

Durum: 4 kalemden 4 tanesi giderildi.

| Kimlik | Tür | Konu | Öneri | Durum |
| --- | --- | --- | --- | --- |
| [PLT-AN-42](01-platform.md) | Risk | Görev eşleşmesi serbest metne dayanır. | Kayıt düzeyindeki görev alanlarını kullanıcı kimliğine bağlayın ve eski metinleri göçle eşleyin. | Giderildi |
| [RSK-AN-08](04-risk-yonetimi.md) | Risk | Risk sahibi serbest metindir; CMDB riskleri ekip adıyla ("Bilgi Güvenliği") açılır ve hiçbir kullanıcının İşlerim'ine veya RCSA yanıtına düşmez. | Sahibi kullanıcı (veya rol/ekip tablosu) seçimine çevirmek; `cmdb.rules` risk sahibini kullanıcı olarak doğrulamak. | Giderildi |
| [VY-AN-07](09-veri-yonetisimi.md) | Risk | Sorumlu alanları kullanıcı kaydına bağlı değildir (VY-V-04); yazım hatası onayı ve bildirimi sessizce düşürür, ayrılan personel sorumlu olarak kalır. | Alanı kullanıcı seçimiyle doldurmak veya kaydederken eşleşmeyen adı uyarmak; pasif kullanıcıyı sağlık kontrolüne almak. | Giderildi |
| [FRM-AN-27](02-firma-ve-tedarikci.md) | Eksik | İş sahibi ve sorumluluk kişisi kullanıcı kaydına bağlı değil; İşlerim'de angajman veya sorumluluk görevi yok. | Kişi alanları kullanıcı seçicisiyle doldurulsun; sahibin angajman gözden geçirmesi İşlerim'e düşsün. | Giderildi |

## 11.3 Kurumun karar vermesi gereken konular

Aşağıdaki konular kod değişikliğinden önce kurum kararı ister. Karar verildiğinde `docs/KARARLAR.md` içine yeni bir K-0xx kaydı yazılır.

| Kimlik | Konu | Öneri |
| --- | --- | --- |
| [PLT-AN-06](01-platform.md) | Yerel modda çok etkenli doğrulama yoktur. | Üretimde yalnızca Entra modunu kabul edin veya yerel moda TOTP ekleyin. |
| [PLT-AN-10](01-platform.md) | Birim kapsamı okumayı sınırlamaz ve birim hiyerarşisini (`parent_id`) izlemez. | Okuma kapsamı ve üst birim yetkisi için `docs/KARARLAR.md`'ye karar yazın. |
| [FRM-AN-40](02-firma-ve-tedarikci.md) | Modüller kapalı ve arayüz eksik (ihtiyaç açma, ihtiyaç ekranı, geçiş düğmeleri yok); açılırsa süreç yalnızca API ile yürür. | Süreç tasarımı onaylanınca (DURUM.md adım 12) ekranlar yapılmadan modüller üretimde açılmasın. |
| [PRF-AN-06](03-performans-ve-anket.md) | SLA başarı göstergesinin renk eşikleri (%95, %85) arayüz kodunda sabittir; proje kuralı süreç eşiklerinin `policies` tablosunda tutulmasını ister. | `sla.rate_thresholds` politika parametresi. |
| [PRF-AN-28](03-performans-ve-anket.md) | Tedarikçinin kendisinden anket (öz değerlendirme, güvenlik soru formu) toplama ihtiyacı varsayım gereği kapsam dışıdır (PRF-V-11). |  |
| [RSK-AN-07](04-risk-yonetimi.md) | Kategori listesi kodda sabittir; kurumun risk taksonomisine göre düzenlenemez. | Kategoriyi yönetilebilir tabloya taşımak veya sabit kalacağını karar olarak yazmak. |
| [RSK-AN-14](04-risk-yonetimi.md) | "KS GRC risk kodu" alanı K-016 sonrası işlevsizdir. | Alanı formdan kaldırmak veya dış kayıt numarası olarak yeniden adlandırmak. |
| [RSK-AN-26](04-risk-yonetimi.md) | Kabulün gözden geçirme tarihi geçince risk kabul edilmiş kalır. | Süresi dolan kabulü kendiliğinden "Açık"a döndürmek veya kabulü süreli karar olarak yenilemek; karar olarak yazılmalı. |
| [RSK-AN-31](04-risk-yonetimi.md) | Hatalı ölçümü düzeltmenin yolu yoktur (değişmez ve dönem tekil). | Önceki ölçümü geçersiz kılan, gerekçeli "düzeltme" ölçümü tasarımı. |
| [RSK-AN-56](04-risk-yonetimi.md) | Müşteri şirketlerinin riskleri tüm rollere açıktır. |  |
| [KNT-AN-03](05-kontrol-ve-uyum.md) | NIST SP 800-53 paketindeki 3509 resmî ilişkinin tamamı "İlgili" türündedir. | Kullanıcıya bu durum kütüphane ekranında açıkça söylensin. |
| [KNT-AN-44](05-kontrol-ve-uyum.md) | Dış denetçi izlenebilirlik ve Uyum Panosu yollarına erişemez; yalnızca denetim kayıtlarını görür. | Dış denetçinin atandığı denetimle süzülmüş izlenebilirliği görüp görmeyeceğine karar verin. |
| [DNT-AN-22](06-denetim-ve-guvence.md) | Kısıtlı kanıt atanmış denetime bağlıysa dış denetçiye, hesabın rolü ne olursa olsun görünür ve indirilebilir (Görüntüleyici rolüyle doğrulandı); K-022 ve kılavuz "yalnızca yükleyen, Denetçi ve Yönetici" der. | Dış denetçiye kısıtlı kanıt için ayrı açık izin. |
| [DNT-AN-41](06-denetim-ve-guvence.md) | Dış denetçi SoA'yı göremez (yol listesinde yok); belgelendirme denetiminde SoA temel girdidir. | Atanmış denetimin standartları için SoA yolunu açın. |
| [BCM-AN-10](07-is-surekliligi.md) | Aynı süreç için birden çok onaylı BİA olabilir; süreç haritası yalnızca en son açılanı gösterir. | Süreç ve şirket başına tek geçerli BİA kuralı veya "geçerli BİA" işareti. |
| [BCM-AN-26](07-is-surekliligi.md) | Kriz görevleri ServiceNow'da izlenmez; ServiceNow'a yazma K-027 (7) ile yalnızca DÖF'e açılmıştır. | İhtiyaç varsa kriz görevlerinin isteğe bağlı ServiceNow görevi olması için yeni karar (K-0xx) ve aynı güvence kuralları (yalnızca görev tablosu, açık istek, tekrar denememe). |
| [VY-AN-39](09-veri-yonetisimi.md) | Bulgu termin süreleri (15/30/60/90 gün) kodda sabittir; proje kuralı süreç kuralının politikalar tablosunda tutulmasını ister. | `datagov.dq_finding_due_days` politikasına taşımak. |
| [KVY-AN-23](10-kisisel-veri-ve-yz.md) | K-009 platformdaki kişisel verinin (ilgili kişi kayıtları) silinmesinin "ayrıca ele alınması" gerektiğini söyler; başvuru ve ihlal kayıtları için saklama süresi veya anonimleştirme yoktur. | Platformun kendi kayıtları için saklama kuralı ve anonimleştirme kararı. |
| [KVY-AN-43](10-kisisel-veri-ve-yz.md) | ISO/IEC 42001 eşlemesi lisanslı metin gelince yapılacaktır (DURUM.md bekleyenler); envanter bugün yalnızca Tüzük'e göre değerlendirir. |  |

## 11.4 Tam liste

Konu sütunu açık noktanın ilk cümlesidir; öneri ve ayrıntı bölümdedir.

### 01. Platform ortak işleyişi

| Kimlik | Tür | Konu | Durum |
| --- | --- | --- | --- |
| [PLT-AN-01](01-platform.md) | Risk | Başarılı ve başarısız giriş ile çıkış denetim izine yazılmaz; yalnızca son giriş zamanı tutulur. | Giderildi |
| [PLT-AN-02](01-platform.md) | Çelişki | Başlarken kılavuzu "üst üste hatalı parola denemesi hesabı kısa süreliğine kilitler" der. | Giderildi |
| [PLT-AN-03](01-platform.md) | Eksik | Hareketsizlik zaman aşımı yoktur. | Giderildi |
| [PLT-AN-04](01-platform.md) | Risk | Geçici parolanın geçerlilik süresi yoktur ve değiştirilene kadar tekrar tekrar kullanılabilir. | Giderildi |
| [PLT-AN-05](01-platform.md) | Eksik | Kullanıcının kendi isteğiyle parola değiştireceği bir menü veya düğme yoktur. | Giderildi |
| [PLT-AN-06](01-platform.md) | Karar bekliyor | Yerel modda çok etkenli doğrulama yoktur. | Açık |
| [PLT-AN-07](01-platform.md) | Eksik | Giriş sayfasının sekme başlığı "Tedarik • Giriş", alt başlığı "Tedarikçi, angajman, performans ve risk yönetimi"dir. | Giderildi |
| [PLT-AN-08](01-platform.md) | Risk | Son etkin Yöneticinin rolünün düşürülmesini veya devre dışı bırakılmasını engelleyen kural yoktur; Yönetici kendi rolünü de düşürebilir. | Giderildi |
| [PLT-AN-09](01-platform.md) | Risk | "Geçici parola ver" işlemi devre dışı hesabı yeniden etkinleştirir. | Giderildi |
| [PLT-AN-10](01-platform.md) | Karar bekliyor | Birim kapsamı okumayı sınırlamaz ve birim hiyerarşisini (`parent_id`) izlemez. | Açık |
| [PLT-AN-11](01-platform.md) | Çelişki | Kayıp olayları (`loss_events`, OLY) `write` seviyesindedir ama birim kapsamı tanımlamaz. | Giderildi |
| [PLT-AN-12](01-platform.md) | Risk | "Değiştirilsin" kararını uygularken sistem yalnızca not alır; rol veya birimin gerçekten değiştiğini doğrulamaz. | Giderildi |
| [PLT-AN-13](01-platform.md) | Eksik | "Hiç giriş yapmadı" (14 gün), "Geçici parola değiştirilmedi" (7 gün) ve süresi yaklaşan (30 gün) eşikleri kodda sabittir. | Giderildi |
| [PLT-AN-14](01-platform.md) | Eksik | Erişim sonu yaklaşan hesap için ne Yöneticiye ne kullanıcıya otomatik bildirim gider; durum yalnızca gözden geçirmede işaretlenir. | Giderildi |
| [PLT-AN-15](01-platform.md) | Risk | Tekrar koruması saklanan yanıtı rotanın yetki denetiminden önce döndürür ve anahtarı kullanıcıya bağlamaz. | Giderildi |
| [PLT-AN-16](01-platform.md) | Eksik | Güncellemede iyimser eşzamanlılık denetimi yoktur. | Giderildi |
| [PLT-AN-17](01-platform.md) | Risk | Denetim izi güncellemede yalnızca gönderilen yeni değerleri tutar; önceki değerler yoktur. | Giderildi |
| [PLT-AN-18](01-platform.md) | Eksik | Değiştirilemez kayda güncelleme denemesinde kullanıcı tetikleyicinin "Bu kayıt değiştirilemez ve silinemez (denetim kanıtı)" iletisini değil, genel "Kayıt çakışması veya geçersiz ilişki" iletisini görür. | Giderildi |
| [PLT-AN-19](01-platform.md) | Eksik | Arayüz POST isteklerinde tekrar koruma anahtarı göndermez. | Giderildi |
| [PLT-AN-20](01-platform.md) | Eksik | 47 parametreden yalnızca 13'ünde değer doğrulayıcı vardır. | Giderildi |
| [PLT-AN-21](01-platform.md) | Risk | Parametre kodu ("Parametre" alanı) değiştirilebilir ve bilinmeyen kodla yeni parametre eklenebilir. | Giderildi |
| [PLT-AN-22](01-platform.md) | Eksik | Bazı süreç eşikleri kodda sabittir: sağlık kontrolünde sertifika bitişi 90 gün (`certification.warning_days` parametresi kullanılmaz); aksiyonsuz bulgu 14 gün; denetlenmemiş çekirdek süreç 12 ay; İşlerim'de "yakında" 30 gün (`schedule.warning_days` kullanılmaz); platform erişim işaretleri 14, 7 ve 30 gün; oturum süresi 12 saat. | Giderildi |
| [PLT-AN-23](01-platform.md) | Eksik | Parametre değişikliğinde gerekçe, önceki değer ve ikinci onay tutulmaz. | Giderildi |
| [PLT-AN-24](01-platform.md) | Çelişki | Ekranın adı "Politika Parametreleri"dir. | Giderildi |
| [PLT-AN-25](01-platform.md) | Çelişki | Yönetici kılavuzu, hata alan iletinin yeniden denenebileceğini söyler. | Giderildi |
| [PLT-AN-26](01-platform.md) | Risk | Kanal olay anında kapalıysa bildirim hiç kaydedilmez. | Giderildi |
| [PLT-AN-27](01-platform.md) | Eksik | Entra hesabının e-posta adresi girişte doldurulmaz. | Giderildi |
| [PLT-AN-28](01-platform.md) | Risk | Sabah özetinin kimlik hesabı oturumdakinden farklıdır: erişim süresi dolmuş hesap ayıklanmaz. | Giderildi |
| [PLT-AN-29](01-platform.md) | Eksik | `action.assigned` (DÖF atandı) olayı tanımlıdır ama hiçbir yerde üretilmez. | Giderildi |
| [PLT-AN-30](01-platform.md) | Çelişki | K-025 ve Entegrasyonlar ekranındaki yapay zekâ kartı, madde eşleme önerisinde yapay zekânın kullanıldığını söyler. | Giderildi |
| [PLT-AN-31](01-platform.md) | Eksik | Yapay zekâ durum uç noktası (`/ai/status`) yetki denetimi çağırmaz; oturum açmış olmak yeter. | Giderildi |
| [PLT-AN-32](01-platform.md) | Çelişki | ServiceNow istemcisinin açıklaması "ServiceNow'a yazmaz" der, oysa DÖF görevi açan bir işlevi vardır. | Giderildi |
| [PLT-AN-33](01-platform.md) | Eksik | Entra ayarının arayüzden değiştirilmesi ancak yeniden başlatmada geçerli olur ve ekran bunu söylemez. | Giderildi |
| [PLT-AN-34](01-platform.md) | Çelişki | Yönetici kılavuzu "Tüm portal (tek Excel)" çıktısını bütün verinin yedeği olarak anlatır. | Giderildi |
| [PLT-AN-35](01-platform.md) | Risk | Kaynak başına dışa aktarma, listelemedeki satır süzgecini ve kayıt okuma kuralını uygulamaz. | Giderildi |
| [PLT-AN-36](01-platform.md) | Eksik | Dışa aktarma 5000 satırda uyarısız keser. | Giderildi |
| [PLT-AN-37](01-platform.md) | Eksik | Deneme çalıştırması yeni satırda tekillik, birim kapsamı ve kayıt sonrası kuralları denemez; güncellenecek satırda hiçbir kural denenmez. | Giderildi |
| [PLT-AN-38](01-platform.md) | Risk | Başvuru sütununda sayısal değer kayıt kimliği olarak da eşleşir. | Giderildi |
| [PLT-AN-39](01-platform.md) | Eksik | Parti durumu ekranda Türkçe etiket almaz (`dry_run`, `applied`). | Giderildi |
| [PLT-AN-40](01-platform.md) | Risk | Genel arama kanıt görünürlük süzgecini ve kaynakların satır süzgecini uygulamaz. | Giderildi |
| [PLT-AN-41](01-platform.md) | Risk | İşlerim'in okuma isteği kontrol görevlerini üretir; GET isteği veri yazar. | Giderildi |
| [PLT-AN-42](01-platform.md) | Risk | Görev eşleşmesi serbest metne dayanır. | Giderildi |
| [PLT-AN-43](01-platform.md) | Eksik | Sağlık puanının geçmişi saklanmaz; eğilim ve dönemsel raporlama yapılamaz. | Giderildi |
| [PLT-AN-44](01-platform.md) | Eksik | Sağlık ağırlıkları ve eşikleri (14 gün, 12 ay, 90 gün) kodda sabittir (PLT-AN-22). | Giderildi |
| [PLT-AN-45](01-platform.md) | Risk | Periyodik işlerin çıktısı atılır ve çalışıp çalışmadıkları izlenmez. | Giderildi |
| [PLT-AN-46](01-platform.md) | Çelişki | K-036 dış denetçinin kılavuzları okuyabildiğini söyler, ancak dış denetçinin izinli yolları yardım yollarını içermez ve dış denetçi 403 alır. | Giderildi |
| [PLT-AN-47](01-platform.md) | Risk | Yedek yalnızca aynı sunucuda ve 14 gün tutulur. | Giderildi |

### 02. Firma ve tedarikçi yönetimi

| Kimlik | Tür | Konu | Durum |
| --- | --- | --- | --- |
| [FRM-AN-01](02-firma-ve-tedarikci.md) | Eksik | Birim ve şirket hiyerarşisinde döngü denetimi yok; bir birim kendi alt biriminin altına bağlanabilir (süreç kategorilerinde bu denetim var). | Açık |
| [FRM-AN-02](02-firma-ve-tedarikci.md) | Risk | Aktarım uç noktaları yalnızca yönetim seviyesini (`authz.require(..., "manage")`) ister, hedef kaynağın yazma yetkisini denetlemez; Tedarikçi Yöneticisi dosyayla Birim ve Tedarikçi Tipi açıp güncelleyebilir, oysa bu kaynaklar formda yalnızca Yöneticiye açıktır. | Giderildi |
| [FRM-AN-03](02-firma-ve-tedarikci.md) | Eksik | Pasif birim, pasif ürün/hizmet ve pasif tedarikçi tipi yeni angajman ve tip atamasında seçilebiliyor; sunucu denetlemiyor. | Açık |
| [FRM-AN-04](02-firma-ve-tedarikci.md) | Eksik | Ürün/hizmet kullanım raporu yalnızca API'de var. | Açık |
| [FRM-AN-05](02-firma-ve-tedarikci.md) | Eksik | Ürün/hizmet ve tedarikçi tipi adlarında tekillik yok (yalnızca kurulum ekimi adla tekil); içe aktarım adı doğal anahtar kabul ettiği için çift adlı kayıtta eşleşme belirsizleşir. | Açık |
| [FRM-AN-06](02-firma-ve-tedarikci.md) | Risk | `core.default_company` değeri için doğrulayıcı yok; yanlış kod girilirse kayıtlar sessizce tek aktif şirkete bağlanır veya şirketsiz kalır. | Giderildi |
| [FRM-AN-07](02-firma-ve-tedarikci.md) | Çelişki | K-044 ve göç açıklaması "kendi şirketimiz yalnızca vergi numarası eşleşirse bağlanır" der; kod (`match_firm`) VKN eşleşmesi yoksa VKN'si boş aynı adlı tek firmaya da bağlar. | Giderildi |
| [FRM-AN-08](02-firma-ve-tedarikci.md) | Çelişki | Kılavuz "her müşteri şirketi bir firmaya bağlıdır" der; eşleşen firma başka şirkete bağlıysa, şirket sonradan Müşteri türüne çevrilirse veya bağ kaldırılırsa müşteri şirketi bağsız kalır ve sistem uyarmaz. | Giderildi |
| [FRM-AN-09](02-firma-ve-tedarikci.md) | Eksik | Sona ermiş ilişki yeniden başlatıldığında eski bitiş tarihi kalır ve başlangıç tarihi önceki dönemi gösterir; dönem geçmişi tutulmaz. | Açık |
| [FRM-AN-10](02-firma-ve-tedarikci.md) | Risk | VKN'siz müşteri şirketi, aynı adlı birden çok firma varken açılırsa şirket kaydı firma ad iletisiyle reddedilir; göç 6 sırasında aynı durum göçü durdurabilir. | Giderildi |
| [FRM-AN-11](02-firma-ve-tedarikci.md) | Eksik | Şirketin firma bağı değiştirildiğinde veya türü değiştiğinde eski firmadaki Müşteri / Grup şirketi ilişkisi sona erdirilmez; şirket adı ve VKN'si firma kaydıyla eşitlenmez. | Açık |
| [FRM-AN-12](02-firma-ve-tedarikci.md) | Eksik | VKN biçimi (10 hane VKN / 11 hane TCKN, sayısal) doğrulanmıyor; VKN çakışmasında çakışan firma söylenmiyor. | Açık |
| [FRM-AN-13](02-firma-ve-tedarikci.md) | Risk | Ad tekilliği denetimi kilitsiz çalışır; aynı VKN'siz adla eşzamanlı iki istek ikisi de kabul edilebilir (VKN'li kayıtta veritabanı tekilliği korur). | Giderildi |
| [FRM-AN-14](02-firma-ve-tedarikci.md) | Eksik | Yanlışlıkla açılmış mükerrer firmayı birleştirme işlemi yok; bağlı kayıtlar elle taşınmalı. | Açık |
| [FRM-AN-15](02-firma-ve-tedarikci.md) | Eksik | Firma İlişkileri ve Şirketler "Tümünü dışa aktar" Excel'inde ve içe aktarılabilir kaynaklarda yok (yalnızca tek kaynak dışa aktarımı ve tür özeti). | Açık |
| [FRM-AN-16](02-firma-ve-tedarikci.md) | Eksik | Tedarikçiye ait alanlar (`SUPPLIER_ONLY_FIELDS`) kodda tanımlı ama kullanılmıyor; tedarikçi ilişkisi olmayan firmaya API veya içe aktarımla kritiklik/durum yazılabiliyor ve tipe göre pano dağılımı bu firmaları da sayıyor. | Giderildi |
| [FRM-AN-17](02-firma-ve-tedarikci.md) | Risk | Var olan firmaya sonradan eklenen tedarikçi ilişkisi firmanın gizli varsayılanlarını (Aktif, Standart) devralır ve değerlendirme takvimi firma açılış tarihinden hesaplanır. | Giderildi |
| [FRM-AN-18](02-firma-ve-tedarikci.md) | Eksik | Yaşam döngüsünde geçiş kuralı, gerekçe ve onay yok (ör. | Açık |
| [FRM-AN-19](02-firma-ve-tedarikci.md) | Eksik | Çıkış (Çıkış sürecinde / Sona erdi) için görev listesi yok: açık angajman, sözleşme, SLA, erişim ve veri iadesi denetlenmiyor; sona eren tedarikçinin "Aktif" angajman ve sözleşmeleri kalır. | Açık |
| [FRM-AN-20](02-firma-ve-tedarikci.md) | Eksik | Kritiklik seviyesinin dayanağı (ölçüt, puan, gerekçe, son belirleme tarihi) tutulmuyor; angajman kritikliğiyle (4 seviye) tutarlılık denetlenmiyor (ör. kritik angajmanı olan Standart tedarikçi). | Açık |
| [FRM-AN-21](02-firma-ve-tedarikci.md) | Çelişki | Kılavuz kritikliğin risk gözden geçirme sıklığını da belirlediğini söyler; kodda risk gözden geçirme tarihi kritikliğe bağlı değildir (yalnızca değerlendirme ve anket sıklığı). | Giderildi |
| [FRM-AN-22](02-firma-ve-tedarikci.md) | Çelişki | Aynı sorumluluk üç yerde tutulur: firma "İlişki sahibi", her ilişki satırının "İlişki sahibi" ve Sorumluluklar kaydındaki "İlişki sahibi" rolü; pano ve otomatik kontrol yalnızca firma alanına bakar, firma sahibi değişince ilişki satırına yansımaz. | Giderildi |
| [FRM-AN-23](02-firma-ve-tedarikci.md) | Eksik | Angajmanda bitiş tarihinin başlangıçtan sonra olması, "Sona erdi" durumunda bitiş tarihi ve tarih geçtiğinde durumun güncellenmesi denetlenmiyor. | Açık |
| [FRM-AN-24](02-firma-ve-tedarikci.md) | Eksik | "Müşteri şirket" bağı isteğe bağlı, türü (Müşteri) denetlenmiyor ve müşteri adıyla ilişkilendirilmiyor; K-044'ün "aynı kurum iki kez girilmez" hedefi angajmanda serbest metinle delinir. | Açık |
| [FRM-AN-25](02-firma-ve-tedarikci.md) | Risk | Tedarikçi ilişkisi sona ermiş (Sona erdi) firmaya yeni angajman açılabiliyor; kural yalnızca ilişkinin varlığına bakıyor. | Giderildi |
| [FRM-AN-26](02-firma-ve-tedarikci.md) | Eksik | Kullanan birim değişikliğinde önceki liste denetim izine yazılmıyor (yalnızca yeni liste); kim hangi birimi çıkardı ancak ardışık izlerden çıkarılabiliyor. | Açık |
| [FRM-AN-27](02-firma-ve-tedarikci.md) | Eksik | İş sahibi ve sorumluluk kişisi kullanıcı kaydına bağlı değil; İşlerim'de angajman veya sorumluluk görevi yok. | Giderildi |
| [FRM-AN-28](02-firma-ve-tedarikci.md) | Çelişki | Kılavuz angajman, SLA, performans değerlendirmesi ve anketin yalnızca tedarikçi ilişkisi olan firmada açıldığını söyler; sunucu bu kuralı yalnızca angajmanda (dolayısıyla angajmana bağlı SLA'da) uygular. | Giderildi |
| [FRM-AN-29](02-firma-ve-tedarikci.md) | Eksik | Sözleşme durumu tarihe göre güncellenmiyor ve göstergeler yalnızca "Aktif" durumu izliyor; bitişi geçmiş "Aktif" sözleşme pano ve otomatik kontrolde görünmüyor (Firma 360 uyarısı ise onu yanlış biçimde "90 gün içinde bitiyor" diye sayıyor), "Süresi doluyor" seçilen sözleşme izlemeden çıkıyor. | Açık |
| [FRM-AN-30](02-firma-ve-tedarikci.md) | Eksik | Sözleşmede bitiş ≥ başlangıç ve seçilen angajmanın aynı firmaya ait olması denetlenmiyor. | Açık |
| [FRM-AN-31](02-firma-ve-tedarikci.md) | Eksik | "Fesih ihbar süresi (gün)" kullanılmıyor; 90 günlük ufuk sabit kodlu. | Açık |
| [FRM-AN-32](02-firma-ve-tedarikci.md) | Risk | MCP anahtarının İlgili kişiler ve Sorumluluklar kaynaklarına izni yokken Firma 360 uç noktası (`GET /suppliers/{id}/context`) yalnızca firma okuma iznine bakar ve kişilerin ad, e-posta ve telefonunu döner. | Giderildi |
| [FRM-AN-33](02-firma-ve-tedarikci.md) | Çelişki | Kılavuz (Temel kavramlar; Tedarikçi Yöneticisi kılavuzu) sözleşme referansında "sorumlu" tutulduğunu söyler; kayıtta sorumlu alanı yok, sorumlu angajman iş sahibinden veya firma ilişki sahibinden çıkarılır. | Giderildi |
| [FRM-AN-34](02-firma-ve-tedarikci.md) | Eksik | Birincil kişi tekil değil; e-posta biçimi denetlenmiyor; sözleşme kaynak sistemi serbest metin (Kaynak sistem eşlemesindeki seçim listesiyle uyumsuz). | Açık |
| [FRM-AN-35](02-firma-ve-tedarikci.md) | Eksik | Arayüzde eşleme ekleme, düzeltme veya başka firmaya taşıma yolu yok (Firma 360 yalnızca listeler; kaynak listesi menüde yok); içe aktarım da var olan bağı değiştirmiyor. | Açık |
| [FRM-AN-36](02-firma-ve-tedarikci.md) | Çelişki | İçe aktarımdaki ad benzerliği (ekler atılarak) firma mükerrer kuralından (tam ad eşitliği) geniştir; formdan "Örnek Bilişim" ile "Örnek Bilişim A.Ş." ayrı açılabilirken dosyada aynı satır incelemeye düşer. | Giderildi |
| [FRM-AN-37](02-firma-ve-tedarikci.md) | Eksik | Var olan firmada tüm ilişkiler sona ermişse "İlişki türleri" sütunu satır hatası üretir. | Açık |
| [FRM-AN-38](02-firma-ve-tedarikci.md) | Çelişki | `transfer.py` açıklaması "Excel, MCP ve ileride konnektörler aynı hattı kullanır" der; içe aktarım kullanıcı oturumu ister, MCP kullanamaz (MCP sözleşmesi de içe aktarımı 403 sayar). | Giderildi |
| [FRM-AN-39](02-firma-ve-tedarikci.md) | Eksik | Aynı firma aynı kaynak sistemde birden çok kimlik alabilir ve uzun süredir görülmeyen eşlemeler izlenmez. | Açık |
| [FRM-AN-40](02-firma-ve-tedarikci.md) | Karar bekliyor | Modüller kapalı ve arayüz eksik (ihtiyaç açma, ihtiyaç ekranı, geçiş düğmeleri yok); açılırsa süreç yalnızca API ile yürür. | Açık |
| [FRM-AN-41](02-firma-ve-tedarikci.md) | Risk | Onayda dört göz yok: talep eden Tedarikçi Yöneticisiyse kendi ihtiyacını onaylayabilir; kazananı seçen ile onaylayan aynı kişi olabilir. | Giderildi |
| [FRM-AN-42](02-firma-ve-tedarikci.md) | Eksik | Aday ve teklif sunucuda tedarikçi ilişkisi, teklif verenin aday olması, geçerlilik sonu ≥ alınma tarihi ve para birimi listesi denetlenmiyor; ihtiyaç tamamlandıktan sonra da düzenlenebiliyor. | Kısmen giderildi |
| [FRM-AN-43](02-firma-ve-tedarikci.md) | Eksik | Tamamlanan seçimden angajman açılmıyor; "Yeni tedarikçi" adayı için tedarikçi ilişkisi ve Aday durumu oluşturulmuyor. | Açık |
| [FRM-AN-44](02-firma-ve-tedarikci.md) | Eksik | `sourcing.min_quotes` için politika doğrulayıcısı yok; sayı dışı değer geçişte tür hatasına yol açar. | Açık |

### 03. Tedarikçi performansı ve anketler

| Kimlik | Tür | Konu | Durum |
| --- | --- | --- | --- |
| [PRF-AN-01](03-performans-ve-anket.md) | Çelişki | Tedarikçi yönetimi kılavuzu ölçümlerin "dosyayla (Yönetim → Aktarım)" gelebileceğini söyler; Aktarım ekranı yalnızca SLA tanımını içe alır, `source=import` değeri hiçbir yolda üretilmez. | Giderildi |
| [PRF-AN-02](03-performans-ve-anket.md) | Risk | Ölçüm her zaman güncellenebilir; Kaydeden alanı son güncelleyenle değişir ve MCP anahtarı `source=mcp` vererek elle girilmiş bir ölçümü değiştirebilir. | Giderildi |
| [PRF-AN-03](03-performans-ve-anket.md) | Risk | Kaynak (Elle, İçe aktarım, MCP) insan kullanıcı için doğrulanmaz; kullanıcı formda "MCP" seçebilir ve kaynak izi güvenilmez olur. | Giderildi |
| [PRF-AN-04](03-performans-ve-anket.md) | Eksik | Dönem başlangıcının SLA dönemine hizalanması, gelecekteki dönem, pasif SLA'ya ölçüm ve Yüzde biriminde 0–100 aralığı denetlenmez. | Açık |
| [PRF-AN-05](03-performans-ve-anket.md) | Eksik | Hedef tutmayan ölçüm yalnızca otomatik kontrol çalıştırıldığında görünür; olay günlüğüne "SLA ihlali" düşmez, angajmanın iş sahibine bildirim gitmez. | Açık |
| [PRF-AN-06](03-performans-ve-anket.md) | Karar bekliyor | SLA başarı göstergesinin renk eşikleri (%95, %85) arayüz kodunda sabittir; proje kuralı süreç eşiklerinin `policies` tablosunda tutulmasını ister. | Açık |
| [PRF-AN-07](03-performans-ve-anket.md) | Risk | Olayda (ve 3.3'te değerlendirmede) seçilen angajmanın kayıttaki tedarikçiye ait olduğu denetlenmez. | Giderildi |
| [PRF-AN-08](03-performans-ve-anket.md) | Çelişki | Tedarikçi yönetimi kılavuzu angajman, SLA, performans değerlendirmesi ve anketin "yalnızca bu ilişkisi olan firmada açılır" dediğini yazar; sunucu bunu yalnızca angajmanda denetler. | Giderildi |
| [PRF-AN-09](03-performans-ve-anket.md) | Eksik | Aynı dış referansla (ör. aynı olay numarası) ikinci olay engellenmez. | Açık |
| [PRF-AN-10](03-performans-ve-anket.md) | Eksik | Olay sayıları skor kartı ve pano yanıtında hesaplanır ama ekranda gösterilmez. | Açık |
| [PRF-AN-11](03-performans-ve-anket.md) | Çelişki | Proje kuralı (CLAUDE.md) değerlendirme kayıtlarının `immutable=True` ile değişmez tanımlanmasını ister; Performans Değerlendirmeleri ve Değerlendirme Puanları değiştirilebilir ve kapsamdaki her yazma yetkilisi (değerlendirenden başkası da) puanı sonradan değiştirebilir. | Giderildi |
| [PRF-AN-12](03-performans-ve-anket.md) | Eksik | Tamamlanma denetimi yok: puansız değerlendirme takvimdeki vadeyi sıfırlar; etkin kriterlerin tümünün puanlanması zorunlu değildir; dönem bitişinin başlangıçtan sonra olması ve gelecekte olmaması denetlenmez (ileri tarihli dönem bitişi vadeyi öteler). | Açık |
| [PRF-AN-13](03-performans-ve-anket.md) | Eksik | Kriter ağırlığına alt sınır yoktur (0 veya eksi girilebilir) ve pasif kritere puan girilebilir. | Açık |
| [PRF-AN-14](03-performans-ve-anket.md) | Eksik | Değerlendirmede dört göz, onay veya sonuç kararı (ör. geliştirme planı, uyarı, çıkış önerisi) yoktur; değerlendirme kimseye atanmaz ve İşlerim'e düşmez. | Açık |
| [PRF-AN-15](03-performans-ve-anket.md) | Risk | `review.cadence_months`, `survey.cadence_months` ve `schedule.warning_days` için politika doğrulayıcısı yoktur; geçersiz biçim takvimi sessizce boşaltır veya hataya düşürür. | Giderildi |
| [PRF-AN-16](03-performans-ve-anket.md) | Çelişki | Takvim vadeyi takvim ayı eklemesiyle (gün 28'e kırpılarak), otomatik kontrol 30,44 günlük ay yaklaşımıyla hesaplar; aynı tedarikçi birkaç gün boyunca birinde gecikmiş, ötekinde zamanında görünebilir. | Giderildi |
| [PRF-AN-17](03-performans-ve-anket.md) | Çelişki | Birim Kullanıcısı kılavuzu "Kayıtta birim alanı sizin biriminiz olmalıdır" der; SLA ölçümü, performans olayı ve değerlendirmesinde birim alanı yoktur, kapsam angajmanın satın alan biriminden türetilir. | Giderildi |
| [PRF-AN-18](03-performans-ve-anket.md) | Çelişki | Kılavuzlar kritikliğin risk gözden geçirme sıklığını da belirlediğini söyler; takvim riskleri yalnızca gözden geçirme tarihine göre listeler, kritikliğe bağlı risk sıklığı yoktur (bkz. | Giderildi |
| [PRF-AN-19](03-performans-ve-anket.md) | Çelişki | Yeni sürüm uç noktası istekte `code` alırsa yeni kodlu şablon (sürüm 1) açar; K-017 ve proje kuralı API'den kod alınmasını yasaklar. | Giderildi |
| [PRF-AN-20](03-performans-ve-anket.md) | Risk | Koşul denetimi ileriye dönük ve döngüsel bağımlılığı engellemez; kaynak soru sonradan kaldırılır veya kodu değiştirilirse bağımlı soru hiçbir zaman gösterilmez. | Giderildi |
| [PRF-AN-21](03-performans-ve-anket.md) | Eksik | Yeni sürüm yayımlanınca önceki sürüm kendiliğinden kullanımdan kalkmaz; aynı kodun birden çok yayımda sürümü kampanya seçicisinde yan yana görünür. | Açık |
| [PRF-AN-22](03-performans-ve-anket.md) | Risk | Kullanımdan kaldırma arayüzde yoktur (yalnızca API). | Giderildi |
| [PRF-AN-23](03-performans-ve-anket.md) | Eksik | Hedefleme yalnızca kritiklik ve elle seçimle yapılır; tedarikçi tipi, segment, satın alan birim, angajman kritikliği veya "anket vadesi gelenler" ile hedefleme yoktur; arayüz yalnızca kritik ve önemli kısayolunu sunar. | Açık |
| [PRF-AN-24](03-performans-ve-anket.md) | Eksik | Kampanya açıldığında davetliye ileti gitmez; kapanıştan önce hatırlatma yoktur; yanıt yalnızca günlük özette dolaylı hatırlatılır. | Açık |
| [PRF-AN-25](03-performans-ve-anket.md) | Risk | Kapanış tarihi geçen kampanya Açık kalır; bekleyen davetler İşlerim'de ve günlük özette görünmeye devam eder, kullanıcı açınca "Anket şu anda yanıtlamaya açık değil" alır. | Giderildi |
| [PRF-AN-26](03-performans-ve-anket.md) | Eksik | Davet edilen kullanıcı adının varlığı ve etkinliği denetlenmez; davetteki birim alanı hiçbir sonuçta kullanılmaz; kampanyanın dönem başı ve sonu doğrulanmaz ve yalnızca Firma 360 verisinde döner. | Açık |
| [PRF-AN-27](03-performans-ve-anket.md) | Çelişki | Takvim ve otomatik kontrol amaçtan bağımsız her gönderilmiş yanıtı "anket yapıldı" sayar (risk değerlendirme anketi memnuniyet vadesini de sıfırlar); takvim bu işi "Memnuniyet anketi" olarak adlandırır, politika açıklaması da "memnuniyet anketi sıklığı" der. | Giderildi |
| [PRF-AN-28](03-performans-ve-anket.md) | Karar bekliyor | Tedarikçinin kendisinden anket (öz değerlendirme, güvenlik soru formu) toplama ihtiyacı varsayım gereği kapsam dışıdır (PRF-V-11). | Açık |
| [PRF-AN-29](03-performans-ve-anket.md) | Risk | Anonim kampanyada en az yanıt eşiği kampanya toplamına uygulanır; tek yanıtı olan bir hedefin puanı, soru dağılımı ve metin yanıtları sonuçta görünür. | Giderildi |
| [PRF-AN-30](03-performans-ve-anket.md) | Risk | Kampanya tuzu "gizli" olarak tasarlanmıştır ama genel liste ve kayıt okuma uçlarında her okuma yetkilisine, dışa aktarımda Tedarikçi Yöneticisi ve Yöneticiye döner (yalnızca kampanya bağlamı gizler). | Giderildi |
| [PRF-AN-31](03-performans-ve-anket.md) | Risk | Sinyalden risk açılırken iştah istekte yoksa 9 gönderilir; bu, risk modülünün kategori bazlı risk iştahı beyanını ve `risk.default_appetite` politikasını devre dışı bırakır (bkz. | Giderildi |
| [PRF-AN-32](03-performans-ve-anket.md) | Eksik | Sinyal referansı kampanya kodunu içerdiğinden her yeni kampanya aynı tedarikçi ve kategori için yeni risk açabilir; var olan açık riske bağlama önerilmez. | Açık |
| [PRF-AN-33](03-performans-ve-anket.md) | Çelişki | MCP sözleşmesi "anket sonuçları"nın MCP'ye kapalı olduğunu söyler; MCP anahtarı tedarikçi okuma iznine dayanarak `/suppliers/{id}/surveys` ile kampanya bazında tedarikçi puanlarını okuyabilir. | Giderildi |
| [PRF-AN-34](03-performans-ve-anket.md) | Çelişki | Tedarikçi yönetimi kılavuzu "Risk amaçlı anketlerde düşük puan risk kaydına aktarılabilir" der; kodda sinyal amaçtan bağımsızdır, risk eşiği olan her soru (memnuniyet başlangıç şablonundaki "Taahhüt edilen sürelere uyum" dahil) sinyal üretir. | Giderildi |
| [PRF-AN-35](03-performans-ve-anket.md) | Eksik | Yanıt başlatma ve taslak kaydı denetim izine yazılmaz; proje kuralı her yazma işleminde iz ister. | Açık |
| [PRF-AN-36](03-performans-ve-anket.md) | Eksik | Sonuç dışa aktarımı (Excel), önceki kampanyayla karşılaştırma (eğilim) ve skor kartında anket puanı yoktur; Firma 360 "Son 12 ay" bölümü yalnızca SLA ve değerlendirme puanını gösterir. | Açık |
| [PRF-AN-37](03-performans-ve-anket.md) | Risk | Sinyal ve risk açma en az yanıt şartı olmadan çalışır (anonim olmayan kampanyada tek yanıt yeter) ve kampanya Açık iken ara sonuçtan risk açılabilir. | Giderildi |

### 04. Kurumsal risk yönetimi

| Kimlik | Tür | Konu | Durum |
| --- | --- | --- | --- |
| [RSK-AN-01](04-risk-yonetimi.md) | Eksik | İştah beyanının onayı serbest metindir; dört göz ve sürüm yoktur, tek bir Yönetici beyanı değiştirebilir. | Açık |
| [RSK-AN-02](04-risk-yonetimi.md) | Eksik | Tolerans hiçbir kuralda kullanılmaz. | Açık |
| [RSK-AN-03](04-risk-yonetimi.md) | Risk | Beyan değişikliği ve kategori değişikliği mevcut risklerin iştahına yansımaz. | Giderildi |
| [RSK-AN-04](04-risk-yonetimi.md) | Risk | `risk.levels` için doğrulama yoktur (sıralama, aralık, dört anahtar); değişiklik kayıtlı seviyeleri yeniden hesaplamaz, panolarda eski ve yeni sınırlarla hesaplanmış seviyeler bir arada kalır (yeniden açmaya etkisi için RSK-AN-21). | Giderildi |
| [RSK-AN-05](04-risk-yonetimi.md) | Eksik | Senaryonun olasılık ve etkisi ile kriter seviye numarası 1–5 aralığında denetlenmez; aralık dışı senaryodan açılan risk kayıtta reddedilir. | Açık |
| [RSK-AN-06](04-risk-yonetimi.md) | Eksik | İştah beyanının gözden geçirme tarihi takvimde, İşlerim'de veya sağlık kontrolünde yer almaz. | Açık |
| [RSK-AN-07](04-risk-yonetimi.md) | Karar bekliyor | Kategori listesi kodda sabittir; kurumun risk taksonomisine göre düzenlenemez. | Açık |
| [RSK-AN-08](04-risk-yonetimi.md) | Risk | Risk sahibi serbest metindir; CMDB riskleri ekip adıyla ("Bilgi Güvenliği") açılır ve hiçbir kullanıcının İşlerim'ine veya RCSA yanıtına düşmez. | Giderildi |
| [RSK-AN-09](04-risk-yonetimi.md) | Eksik | Risk Kaydı dosyadan içe aktarılamaz (yalnızca dışa aktarılır); K-015'in öngördüğü KS GRC Excel aktarımı yapılmamıştır. | Açık |
| [RSK-AN-10](04-risk-yonetimi.md) | Çelişki | Kaynak listesinde "Denetim bulgusu" ve "İş etki analizi" vardır ama hiçbir yol bu değeri üretmez; veri varlığından aktarılan risk ise "Elle" görünür. | Giderildi |
| [RSK-AN-11](04-risk-yonetimi.md) | Çelişki | Anket sinyalinden açılan risk iştahı istekte verilmezse 9 alır; kategorinin iştah beyanı ve `risk.default_appetite` atlanır. | Giderildi |
| [RSK-AN-12](04-risk-yonetimi.md) | Risk | Veri varlığı aktarımı riski kullanıcı bilgisi olmadan kaydeder; Birim Kullanıcısı için birim kapsamı denetlenmez (bkz. | Giderildi |
| [RSK-AN-13](04-risk-yonetimi.md) | Risk | Anket ve CMDB kökenli risk kapatılmış olsa bile aynı köken başvurusuyla yeniden kullanılır: sinyal tekrar oluştuğunda yeni risk açılmaz, CMDB kuralı CI'ları kapalı riske bağlamayı sürdürür. | Giderildi |
| [RSK-AN-14](04-risk-yonetimi.md) | Karar bekliyor | "KS GRC risk kodu" alanı K-016 sonrası işlevsizdir. | Açık |
| [RSK-AN-15](04-risk-yonetimi.md) | Risk | Azaltıcı önlemler beyandır: bağlı kontrollerin son test sonucu, kanıt veya kontrol kodu istenmez; katkı %100'e kadar çıkabilir. | Giderildi |
| [RSK-AN-16](04-risk-yonetimi.md) | Eksik | Ağırlıklar ve kısmen etkili oranı kodda sabittir (CLAUDE.md "süreç kuralını koda gömme"). | Açık |
| [RSK-AN-17](04-risk-yonetimi.md) | Risk | Dönem seçimindeki "şirkete özgü önce" sıralaması boş şirket değerini motorlar farklı sıralar: PostgreSQL'de azalan sırada boş değer başa geldiği için üretimde genel dönem, SQLite'ta şirkete özgü dönem seçilir. | Giderildi |
| [RSK-AN-18](04-risk-yonetimi.md) | Eksik | Dönem ilerlemesi canlı risk listesinden hesaplanır; kapanmış dönemin sonucu sonradan açılan veya kapatılan risklerle değişir ve `cycle_id` kullanılmaz. | Açık |
| [RSK-AN-19](04-risk-yonetimi.md) | Risk | Değerlendirmeden sonra olasılık veya etki değişirse içsel puan güncellenir ama seviye eski artık puana göre kalır; ısı haritası (içsel) ile seviye dağılımı (artık) birbirini tutmaz. | Giderildi |
| [RSK-AN-20](04-risk-yonetimi.md) | Eksik | Kırmızı KRİ, başarısız kontrol testi, yeni kayıp olayı veya RCSA sapması değerlendirme gerekliliği doğurmaz. | Açık |
| [RSK-AN-21](04-risk-yonetimi.md) | Risk | Kod okumasına göre `risk.levels` değiştirildikten sonra kayıtlı seviyesi yeni sınırlarla hesaplanandan farklı olan kabul edilmiş veya kapalı risk yeniden açılamaz: sunucu seviyeyi yeniden hesaplayıp alan değişikliği sayar ve "Önce yalnızca risk durumunu Açık olarak değiştirin" iletisiyle reddeder. | Giderildi |
| [RSK-AN-22](04-risk-yonetimi.md) | Risk | İştah üstü risk "Kapat" kararıyla, Yönetici onayı ve istisna gerekçesi olmadan sonlandırılabilir. | Giderildi |
| [RSK-AN-23](04-risk-yonetimi.md) | Risk | Riskin "Risk iştahı eşiği" alanı yazma yetkisi olan herkesçe (Birim Kullanıcısı dahil) değiştirilebilir; iştah yükseltilip yeniden değerlendirilen risk iştah içi sayılır ve Yönetici onayı gerekmez. | Giderildi |
| [RSK-AN-24](04-risk-yonetimi.md) | Eksik | "Etkinlik doğrulaması" durumunun doğrulayanı, görev ayrılığı ve çözüm zorunluluğu yoktur (DÖF'te vardır, K-015 4b). | Açık |
| [RSK-AN-25](04-risk-yonetimi.md) | Eksik | Faaliyet atanınca veya hedef tarih geçince anlık bildirim yoktur; yalnızca İşlerim ve günlük özet vardır. | Açık |
| [RSK-AN-26](04-risk-yonetimi.md) | Karar bekliyor | Kabulün gözden geçirme tarihi geçince risk kabul edilmiş kalır. | Açık |
| [RSK-AN-27](04-risk-yonetimi.md) | Eksik | "Aksiyon alınıyor" durumu faaliyet veya stratejiyle ilişkilendirilmemiştir; açık faaliyeti olmayan risk bu durumda kalabilir. | Açık |
| [RSK-AN-28](04-risk-yonetimi.md) | Çelişki | Kılavuz "Kırmızı gösterge riskin yeniden değerlendirilmesi gerektiğini bildirir" der; kodda bildirim, İşlerim kalemi veya risk işareti yoktur, yalnızca durum gösterilir. | Giderildi |
| [RSK-AN-29](04-risk-yonetimi.md) | Eksik | Ölçüm sıklığına göre geciken ölçüm hesaplanmaz; pasif KRİ'ye ölçüm girilmesi engellenmez. | Açık |
| [RSK-AN-30](04-risk-yonetimi.md) | Eksik | Eşik veya yön değişince son durum yeniden hesaplanmaz. | Açık |
| [RSK-AN-31](04-risk-yonetimi.md) | Karar bekliyor | Hatalı ölçümü düzeltmenin yolu yoktur (değişmez ve dönem tekil). | Açık |
| [RSK-AN-32](04-risk-yonetimi.md) | Eksik | Gözden geçirme sıklığı seviyeye bağlı politika değildir; gözden geçirme tarihi kullanıcının girdiği tarihtir ve gözden geçirmenin yapıldığını gösteren kayıt yoktur (yalnızca yeni değerlendirme). | Açık |
| [RSK-AN-33](04-risk-yonetimi.md) | Eksik | Gözden geçirme tarihi için olay bildirimi yoktur; yalnızca günlük özet vardır. | Açık |
| [RSK-AN-34](04-risk-yonetimi.md) | Eksik | Öz değerlendirme sonucu riske aktarılmaz; sapan risk için değerlendirme talebi, faaliyet veya bildirim oluşmaz. | Açık |
| [RSK-AN-35](04-risk-yonetimi.md) | Eksik | Sapma eşiği (6) ve bulgu hedef süresi (60 gün) kodda sabittir. | Açık |
| [RSK-AN-36](04-risk-yonetimi.md) | Risk | Aynı kalemden birden çok bulgu açılabilir; tekrar denetimi yoktur. | Giderildi |
| [RSK-AN-37](04-risk-yonetimi.md) | Karar bekliyor | Yanıt uç noktası rol denetimi yapmaz (CLAUDE.md her uç noktada `authz.check` ister); Görüntüleyici yanıt yazabilir. | Giderildi |
| [RSK-AN-38](04-risk-yonetimi.md) | Çelişki | Kampanyanın şirket alanı kontrol kalemlerine uygulanmaz; yalnızca şirket seçilen kampanya tüm şirketlerin manuel kontrollerini kapsar. | Giderildi |
| [RSK-AN-39](04-risk-yonetimi.md) | Çelişki | Kılavuz "Kampanyayı aç" ve "Kampanyayı kapat" der; RCSA ekranında düğmeler "Başlat" ve "Kapat"tır. | Giderildi |
| [RSK-AN-40](04-risk-yonetimi.md) | Eksik | Son tarih yaklaşınca veya geçince hatırlatma yoktur; kapanışta yanıtsız kalemler raporlanmaz ve yanıt yanıtlanmışken değiştirilebilir. | Açık |
| [RSK-AN-41](04-risk-yonetimi.md) | Risk | Kayıp olaylarında birim kapsamı tanımlı değildir; Birim Kullanıcısı tüm birimlerin olaylarını değiştirebilir (CLAUDE.md: Birim Kullanıcısının yazdığı her kaynak `scope` tanımlar). | Giderildi |
| [RSK-AN-42](04-risk-yonetimi.md) | Çelişki | Kaynak alanı salt okunur değildir: kullanıcı "ServiceNow" veya "MCP" seçebilir; "ServiceNow" değerini üreten bir yol da yoktur. | Giderildi |
| [RSK-AN-43](04-risk-yonetimi.md) | Risk | Para birimi farklı tutarlar dönüşümsüz toplanır. | Giderildi |
| [RSK-AN-44](04-risk-yonetimi.md) | Eksik | Modül açıklaması kayıp olayının "risk değerlendirmesini gerçek veriyle beslediğini" söyler; kodda yalnızca yan yana gösterim vardır, nicel girdiye, değerlendirmeye veya KRİ'ye aktarım yoktur. | Açık |
| [RSK-AN-45](04-risk-yonetimi.md) | Eksik | Kapalı olay düzenlenebilir ve yeniden açılabilir; tutarlar kapanıştan sonra değişebilir (yalnızca denetim izi kalır). | Açık |
| [RSK-AN-46](04-risk-yonetimi.md) | Eksik | Eşik üstü kayıpta bildirim, olay için takvim veya sağlık kontrolü maddesi yoktur; olayın şirketi ile bağlı riskin şirketi tutarlılık açısından denetlenmez. | Açık |
| [RSK-AN-47](04-risk-yonetimi.md) | Eksik | Nicel sonuç nitel puan, seviye veya iştahla bağlantılı değildir; iştah TL cinsinden tanımlanamaz. | Açık |
| [RSK-AN-48](04-risk-yonetimi.md) | Risk | Portföy bağımsızlık varsayar ve yalnızca 25 riski toplar; bunun yönetime sunulan rakamı düşük gösterme etkisi ekranda tek satırla belirtilir. | Giderildi |
| [RSK-AN-49](04-risk-yonetimi.md) | Risk | `quant.iterations` doğrulanmaz; 0 veya negatif değer "Beklenmeyen işlem hatası" (500) üretir. | Giderildi |
| [RSK-AN-50](04-risk-yonetimi.md) | Eksik | Kabul edilmiş veya kapalı riskte çalıştırma engellenmez ve riskin nicel alanları kilitli kayıtta değişir. | Açık |
| [RSK-AN-51](04-risk-yonetimi.md) | Eksik | Girdiler için gerekçe ve dayanak (kayıp verisi, uzman) alanı yoktur; kayıp olaylarıyla kalibrasyon yapılmaz. | Açık |
| [RSK-AN-52](04-risk-yonetimi.md) | Çelişki | Risk Panosu'ndaki "Geciken faaliyet" kartı, KRİ paneli, dönem paneli ve nicel panel şirket ve kategori süzgecini uygulamaz; müşteri seçildiğinde de tüm kurumun değerlerini gösterir. | Giderildi |
| [RSK-AN-53](04-risk-yonetimi.md) | Çelişki | "İştah üstü" üç yerde farklı hesaplanır: Risk Panosu ve sağlık kontrolü riskin güncel iştahını, `dashboard/summary` en son değerlendirmedeki iştahı kullanır; "değerlendirilmemiş" de durum kapsamı bakımından farklıdır. | Giderildi |
| [RSK-AN-54](04-risk-yonetimi.md) | Eksik | Artık risk ısı haritası, hedef risk görünümü, tolerans aşımı ve zaman içindeki risk profili (dönemler arası karşılaştırma) yoktur. | Açık |
| [RSK-AN-55](04-risk-yonetimi.md) | Eksik | Yönetim için yazdırılabilir, tarihli risk raporu (ISO 31000 md. 6.7) yoktur; denetim raporundaki gibi değişmez kayıtlardan üretilen bir rapor önerilir. | Açık |
| [RSK-AN-56](04-risk-yonetimi.md) | Karar bekliyor | Müşteri şirketlerinin riskleri tüm rollere açıktır. | Açık |

### 05. Kontrol yönetimi ve uyum çerçevesi

| Kimlik | Tür | Konu | Durum |
| --- | --- | --- | --- |
| [KNT-AN-01](05-kontrol-ve-uyum.md) | Risk | İlişki eklenirken istemci `source` alanına "Resmî kaynak" değerini gönderebilir. | Giderildi |
| [KNT-AN-02](05-kontrol-ve-uyum.md) | Çelişki | Resmî ilişki kodda pasifleştirilebilir, arayüz bu düğmeyi gizler. | Giderildi |
| [KNT-AN-03](05-kontrol-ve-uyum.md) | Karar bekliyor | NIST SP 800-53 paketindeki 3509 resmî ilişkinin tamamı "İlgili" türündedir. | Açık |
| [KNT-AN-04](05-kontrol-ve-uyum.md) | Eksik | K-023 metni kütüphanede yalnızca NIST paketlerini sayar. | Açık |
| [KNT-AN-05](05-kontrol-ve-uyum.md) | Risk | Tek sıklık alanı denetçinin test aralığını da belirler. | Giderildi |
| [KNT-AN-06](05-kontrol-ve-uyum.md) | Eksik | Kontrol sahibi ve uygulayıcı serbest metindir. | Açık |
| [KNT-AN-07](05-kontrol-ve-uyum.md) | Eksik | Kontrolün sahibi, uygulayıcısı veya görev üretimi değiştiğinde açık görevlerin atananı ve onaylayıcısı güncellenmez; görevde eski değer kalır. | Açık |
| [KNT-AN-08](05-kontrol-ve-uyum.md) | Eksik | Kontrol tasarım etkinliği (tasarım yeterli mi) ile işleyiş etkinliği ayrı kaydedilmez. | Açık |
| [KNT-AN-09](05-kontrol-ve-uyum.md) | Risk | Kontrolde uygulayıcı tanımlı değilse veya uygulayıcı sahiple aynıysa görev onaysız tamamlanır. | Giderildi |
| [KNT-AN-10](05-kontrol-ve-uyum.md) | Risk | Yönetici her görevde onaylayıcının yerine onay verebilir. | Giderildi |
| [KNT-AN-11](05-kontrol-ve-uyum.md) | Çelişki | K-038 ve kılavuz 22 zamanında icra oranının gönderim tarihine göre hesaplandığını söyler. | Giderildi |
| [KNT-AN-12](05-kontrol-ve-uyum.md) | Risk | İptal edilen görev zamanında icra oranının paydasından çıkar ve aynı dönem için yeni görev açılmaz. | Giderildi |
| [KNT-AN-13](05-kontrol-ve-uyum.md) | Eksik | "Dönemde işlem yok" sonucu açıklama istemez ve kanıt gerektirmez. | Açık |
| [KNT-AN-14](05-kontrol-ve-uyum.md) | Eksik | Devretmede hedef kişinin var olan, etkin ve görev yazma yetkili bir kullanıcı olduğu denetlenmez. | Açık |
| [KNT-AN-15](05-kontrol-ve-uyum.md) | Eksik | Olaya bağlı görev, görev üretimi "Görev açılmaz" olan elle yapılan her kontrolde başlatılabilir. | Açık |
| [KNT-AN-16](05-kontrol-ve-uyum.md) | Eksik | Tamamlanmış görev geri açılamaz ve düzeltilemez. | Açık |
| [KNT-AN-17](05-kontrol-ve-uyum.md) | Risk | Üçüncü hattın birinci hattan bağımsızlığı sistemce sağlanmaz. | Giderildi |
| [KNT-AN-18](05-kontrol-ve-uyum.md) | Eksik | Örnekleme desteği sınırlıdır. | Açık |
| [KNT-AN-19](05-kontrol-ve-uyum.md) | Eksik | Test sonucu birinci hat sonuçlarını kendiliğinden hesaba katmaz. | Açık |
| [KNT-AN-20](05-kontrol-ve-uyum.md) | Risk | Sistemde ikinci hat için ayrı rol yoktur. | Giderildi |
| [KNT-AN-21](05-kontrol-ve-uyum.md) | Eksik | Veri kalitesi kuralı, elle yapılan kontrole de sistem kaynaklı test sonucu yazar. | Açık |
| [KNT-AN-22](05-kontrol-ve-uyum.md) | Çelişki | Rol ve Yetki Matrisi ekranındaki görev ayrılığı listesinde şu kurallar yoktur: "kendi icrasını onaylayamaz" (5.3), platform erişim gözden geçirmesindeki kendi hesabına karar ve uygulama yasağı (5.9), okundu beyanını yalnızca kişinin kendisinin vermesi (5.7). | Giderildi |
| [KNT-AN-23](05-kontrol-ve-uyum.md) | Eksik | Değişiklik incelemesi bildirimi `exception.requested` (istisna talebi) olay türüyle gönderilir. | Açık |
| [KNT-AN-24](05-kontrol-ve-uyum.md) | Eksik | İncelemeyi sonuçlandıran bir adım yoktur. | Açık |
| [KNT-AN-25](05-kontrol-ve-uyum.md) | Eksik | Uyum durumu, sonucu çok eski olan testi de geçerli sayar ve geçerli istisnayı hesaba katmaz. | Açık |
| [KNT-AN-26](05-kontrol-ve-uyum.md) | Risk | Yükümlülük envanteri (ikinci hat) Denetçi rolüyle yazılır (bkz. | Giderildi |
| [KNT-AN-27](05-kontrol-ve-uyum.md) | Çelişki | Kılavuz 22, "Onay bekliyor" durumundaki istisnayı yalnızca talep eden veya sahibin düzenleyebileceğini söyler. | Giderildi |
| [KNT-AN-28](05-kontrol-ve-uyum.md) | Risk | Risk düzeyi talep edenin beyanıdır. | Giderildi |
| [KNT-AN-29](05-kontrol-ve-uyum.md) | Eksik | "Süresi geçmiş ama kapanmamış" sağlık maddesi günlük iş çalıştığında boşalır. | Açık |
| [KNT-AN-30](05-kontrol-ve-uyum.md) | Eksik | Onaylı istisna yükümlülük durumunu (5.5), uygulanabilirlik bildirimini ve izlenebilirliği (5.10) değiştirmez; yalnızca kartta listelenir. | Açık |
| [KNT-AN-31](05-kontrol-ve-uyum.md) | Eksik | Son tarih yaklaşınca veya geçince beyan vermeyenlere hatırlatma ve yöneticilerine üst bildirim gitmez. | Açık |
| [KNT-AN-32](05-kontrol-ve-uyum.md) | Eksik | Kampanya başladıktan sonra işe başlayan veya birime katılan kullanıcı kapsama girmez. | Açık |
| [KNT-AN-33](05-kontrol-ve-uyum.md) | Çelişki | Kılavuz 22 hedef birimlerin seçildiğini anlatır. | Giderildi |
| [KNT-AN-34](05-kontrol-ve-uyum.md) | Çelişki | Kılavuz 22 "gözden geçirenler" der ve yalnızca kaldırma için gerekçe istendiğini söyler. | Giderildi |
| [KNT-AN-35](05-kontrol-ve-uyum.md) | Eksik | Gözden geçiren serbest metindir. | Açık |
| [KNT-AN-36](05-kontrol-ve-uyum.md) | Eksik | Son tarih yaklaşınca veya geçince hatırlatma gitmez; tamamlanmamış gözden geçirme sağlık kontrolünde görünmez. | Açık |
| [KNT-AN-37](05-kontrol-ve-uyum.md) | Risk | Gözden geçirmeyi Denetçi açar ve yürütür; bu ikinci hat faaliyetidir (bkz. | Giderildi |
| [KNT-AN-38](05-kontrol-ve-uyum.md) | Risk | Aynı Yönetici gözden geçirmeyi başlatabilir, gözden geçiren olabilir, karar verebilir ve kararı uygulayabilir; yalnızca kendi hesabı hariçtir. | Giderildi |
| [KNT-AN-39](05-kontrol-ve-uyum.md) | Eksik | "Değiştirilsin" kararı platformda değişikliği yapmaz. | Açık |
| [KNT-AN-40](05-kontrol-ve-uyum.md) | Eksik | Platform erişim gözden geçirmesi günlük özet e-postasına girmez. | Açık |
| [KNT-AN-41](05-kontrol-ve-uyum.md) | Çelişki | Kılavuz 22, **Test tamamlanma**yı "kontrollerin kaçı sıklığına göre zamanında test edilmiş" diye tanımlar. | Giderildi |
| [KNT-AN-42](05-kontrol-ve-uyum.md) | Eksik | İzlenebilirlik zincirinde yükümlülükler ve geçerli istisnalar yoktur; yükümlülük–madde bağı kayıtlı olduğu halde görünmez. | Açık |
| [KNT-AN-43](05-kontrol-ve-uyum.md) | Eksik | Göstergelerin geçmişi saklanmaz; dönemler arası eğilim ve yönetim gözden geçirmesi için anlık görüntü yoktur. | Açık |
| [KNT-AN-44](05-kontrol-ve-uyum.md) | Karar bekliyor | Dış denetçi izlenebilirlik ve Uyum Panosu yollarına erişemez; yalnızca denetim kayıtlarını görür. | Açık |

### 06. Denetim ve güvence

| Kimlik | Tür | Konu | Durum |
| --- | --- | --- | --- |
| [DNT-AN-01](06-denetim-ve-guvence.md) | Risk | Planın Durum alanı genel güncelleme ucunda yazılabilir: Denetçi kendi taslak planını genel kayıt güncellemesiyle "Onaylı" yapabilir; Yönetici ve dört göz denetimi atlanır, Onaylayan boş kalır (geçici veritabanında doğrulandı). | Giderildi |
| [DNT-AN-02](06-denetim-ve-guvence.md) | Risk | Kalem kuralları onay ucunda değil kayıt düzeyinde eksik: onaylı plana genel uçtan kalem eklenebilir veya kalem değiştirilebilir; "Denetim aç" ucu plan durumunu ve kalem durumunu (Ertelendi, İptal) denetlemez, taslak plan kaleminden denetim açılabilir (doğrulandı). | Giderildi |
| [DNT-AN-03](06-denetim-ve-guvence.md) | Eksik | Denetim kapasitesi (adam-gün) planlanan adam-gün toplamıyla karşılaştırılmaz. | Açık |
| [DNT-AN-04](06-denetim-ve-guvence.md) | Eksik | Uygulama, Yönetim sistemi, Birim ve Diğer türündeki evren öğelerinde risk ve bulgu bileşeni hesaplanmaz (yalnızca süreç, şirket, tedarikçi bağı okunur); birim bağı son denetim hesabına da girmez. | Açık |
| [DNT-AN-05](06-denetim-ve-guvence.md) | Eksik | Puan ağırlıkları, eşik (45) ve kalem sınırı (12) kodda sabittir; CLAUDE.md süreç kuralının `policies` tablosunda olmasını ister. | Açık |
| [DNT-AN-06](06-denetim-ve-guvence.md) | Çelişki | Denetçi kılavuzu "planı onaya gönderin … başka bir yetkili Planı onayla der" diyor; kodda onaya gönderme adımı yok, onay yalnızca Yöneticide. | Giderildi |
| [DNT-AN-07](06-denetim-ve-guvence.md) | Eksik | ISO 19011 md. 5'in program hedefleri, program riskleri, denetçi yetkinliği ve program gözden geçirmesi kayıt olarak tutulmaz. | Açık |
| [DNT-AN-08](06-denetim-ve-guvence.md) | Risk | Sonuçlandırılmış denetimde yalnızca durum ve kapsam korunur; denetim sonucu, genel görüş, yönetici özeti, ad ve tarihler sonradan değiştirilebilir (doğrulandı). | Giderildi |
| [DNT-AN-09](06-denetim-ve-guvence.md) | Eksik | Denetçi tarafsızlığı denetlenmez: ekip serbest metin, denetlenen süreç veya birimle çakışma aranmaz (ISO 9001 md. 9.2.2). | Açık |
| [DNT-AN-10](06-denetim-ve-guvence.md) | Risk | Test edilmemiş planlı kontrol varken denetim tamamlanabilir; yalnızca uyarı gösterilir. | Giderildi |
| [DNT-AN-11](06-denetim-ve-guvence.md) | Çelişki | Test planı sekmesi dondurulmuş planı değil güncel eşlemeyi (pasif kontroller dahil) gösterir; dondurulmuş plan yalnızca etkin kontrolleri içerir. | Giderildi |
| [DNT-AN-12](06-denetim-ve-guvence.md) | Eksik | Çalışma kâğıdı ile değiştirilemez test sonucu arasında bağ yoktur; kâğıttaki sonuç sonuç kaydıyla çelişebilir. | Açık |
| [DNT-AN-13](06-denetim-ve-guvence.md) | Risk | Gözden geçirme bildirimi alıcıları `tdr_user_roles` içindeki Denetçilerdir; Entra modunda bu tablo kullanılmaz, bildirim alıcısız kalır. | Giderildi |
| [DNT-AN-14](06-denetim-ve-guvence.md) | Eksik | Durum geçişleri tabloyla sınırlanmaz: API'de Devam ediyor → İptal mümkün; Planlandı denetime test sonucu yazılabilir. | Açık |
| [DNT-AN-15](06-denetim-ve-guvence.md) | Çelişki | Denetçi kılavuzu "Kapsamı oluştur" düğmesinden söz eder; arayüzde böyle bir düğme yok, gruplama Test planı sekmesinde kendiliğinden yapılır. | Giderildi |
| [DNT-AN-16](06-denetim-ve-guvence.md) | Risk | Teslim eden kişi talep kaydında tutulmaz (yalnızca denetim izinde ve oluşan kanıtın yükleyeninde); denetçi kişi adına teslim ederse aynı denetçi inceleyebilir (kural yalnızca talep edilen kişiyi dışlar; veri modeli belgesi "teslim eden inceleyemez" der). | Giderildi |
| [DNT-AN-17](06-denetim-ve-guvence.md) | Çelişki | `assurance.py` açıklaması "kabul edilen kanıt denetime ve kontrole bağlanır" der; kod bağı teslimde kurar, iade edilen kanıt da bağlı kalır ve test planında "güncel kanıt" sayılır. | Giderildi |
| [DNT-AN-18](06-denetim-ve-guvence.md) | Risk | Kabul edilen kanıtın sürümü talepte saklanmaz; kabulden sonra yeni sürüm yüklenebilir. | Giderildi |
| [DNT-AN-19](06-denetim-ve-guvence.md) | Eksik | "Kontrol başına tek açık talep" yalnızca toplu uçta uygulanır; tekil kayıt ucu aynı kontrole ikinci açık talep açar (doğrulandı). | Açık |
| [DNT-AN-20](06-denetim-ve-guvence.md) | Risk | Sonuçlanmış denetimin kanıt bağları sonradan eklenip çıkarılabilir; açık kalmış talebe denetim kapandıktan sonra teslim yapılabilir, gecikme hatırlatması sürer. | Giderildi |
| [DNT-AN-21](06-denetim-ve-guvence.md) | Eksik | Kanıt durumu Süresi dolmuş'a kendiliğinden geçmez; yalnızca uyarı vardır. | Açık |
| [DNT-AN-22](06-denetim-ve-guvence.md) | Karar bekliyor | Kısıtlı kanıt atanmış denetime bağlıysa dış denetçiye, hesabın rolü ne olursa olsun görünür ve indirilebilir (Görüntüleyici rolüyle doğrulandı); K-022 ve kılavuz "yalnızca yükleyen, Denetçi ve Yönetici" der. | Açık |
| [DNT-AN-23](06-denetim-ve-guvence.md) | Çelişki | Kılavuzlar "Yüksek ve kritik bulguda hedef tarih boş bırakılamaz / zorunludur" der; kod yalnızca güncellemede tarih açıkça boşaltılırsa engeller. | Giderildi |
| [DNT-AN-24](06-denetim-ve-guvence.md) | Risk | Bulgu hiç DÖF olmadan kapatılabilir (doğrulandı); arayüz metni "Kapanış, düzeltici faaliyetlerin etkinliğinin doğrulandığını gösterir" der. | Giderildi |
| [DNT-AN-25](06-denetim-ve-guvence.md) | Eksik | Kök neden kapanış için zorunlu değildir (ISO 9001 md. 10.2.1). | Açık |
| [DNT-AN-26](06-denetim-ve-guvence.md) | Eksik | Bulgu açıldığında veya sahibi değiştiğinde bildirim gitmez; `finding.assigned` olayı yalnızca yönetim yanıtı verildiğinde, bulguyu açana kullanılır. | Açık |
| [DNT-AN-27](06-denetim-ve-guvence.md) | Eksik | Yanıt süresi (14 gün) ve otomatik bulgu hedef süreleri kodda sabittir; yanıt gecikmesine hatırlatma yoktur; "Katılmıyor" yanıtı için yükseltme akışı yoktur. | Açık |
| [DNT-AN-28](06-denetim-ve-guvence.md) | Risk | Yeniden açma gerekçesi önceki kapanış notunun üzerine yazılır; önceki not yalnızca denetim izinde kalır. | Giderildi |
| [DNT-AN-29](06-denetim-ve-guvence.md) | Çelişki | Denetçi kılavuzu "kesişen ve ilgili maddeler olası etkilenir" der; kodda İlgili ayrı düzeydir ve etki sayılmaz (Uyum ve denetim kılavuzu kodla uyumlu). | Giderildi |
| [DNT-AN-30](06-denetim-ve-guvence.md) | Risk | Faaliyet sahibi kayıt görevidir; yazma yetkisi rolüne ve birim kapsamına bağlıdır. | Giderildi |
| [DNT-AN-31](06-denetim-ve-guvence.md) | Çelişki | Uyum ve denetim kılavuzu doğrulamada "veya geri gönder" der ve DÖF için "Çalışmaya başla" düğmesinden söz eder; arayüzde geri gönderme yoktur, düğme "Başla"dır. | Kısmen giderildi |
| [DNT-AN-32](06-denetim-ve-guvence.md) | Eksik | Düzeltme / düzeltici / önleyici ayrımı, etkinlik gözden geçirme tarihi ve yeniden test bağı yoktur (ISO 9001 md. 10.2.1). | Açık |
| [DNT-AN-33](06-denetim-ve-guvence.md) | Eksik | DÖF açıldığında veya sahibi değiştiğinde bildirim gitmez; `action.assigned` olayı tanımlı ama hiç kullanılmıyor. | Açık |
| [DNT-AN-34](06-denetim-ve-guvence.md) | Risk | Doğrulamaya gönderme ve diğer geçişler sahibe değil yazma yetkisine bağlıdır; birim kapsamındaki herhangi bir katkı veren başkasının faaliyetini doğrulamaya gönderebilir. | Giderildi |
| [DNT-AN-35](06-denetim-ve-guvence.md) | Risk | Rapor anlık hesaplanır, yayımlanmış sürüm saklanmaz; dipnot "değiştirilemez kayıtlardan üretilmiştir" der, ama bulgu, yanıt, DÖF, özet ve (DNT-AN-08) sonuç değişebilir. | Giderildi |
| [DNT-AN-36](06-denetim-ve-guvence.md) | Eksik | Rapor onayı, dağıtım listesi ve dağıtım kaydı yoktur (ISO 19011 md. 6.5.2). | Açık |
| [DNT-AN-37](06-denetim-ve-guvence.md) | Eksik | Test sonuçları tablosu plan dışı test edilen kontrolleri, örnek/istisna sayılarını ve kanıt sürümlerini içermez. | Açık |
| [DNT-AN-38](06-denetim-ve-guvence.md) | Eksik | SoA'nın onayı, sürümü ve dahil etme gerekçesi alanı yoktur (ISO/IEC 27001 md. 6.1.3 d). | Açık |
| [DNT-AN-39](06-denetim-ve-guvence.md) | Risk | SoA CSV hücreleri formül enjeksiyonuna karşı korunmaz; izlenebilirlik CSV'si korunur (K-043). | Giderildi |
| [DNT-AN-40](06-denetim-ve-guvence.md) | Eksik | Son sonucun yaşı dikkate alınmaz; test sıklığı geçmiş kontrol de "Uygulanıyor" sayılır. | Açık |
| [DNT-AN-41](06-denetim-ve-guvence.md) | Karar bekliyor | Dış denetçi SoA'yı göremez (yol listesinde yok); belgelendirme denetiminde SoA temel girdidir. | Açık |
| [DNT-AN-42](06-denetim-ve-guvence.md) | Eksik | Durum Süresi doldu'ya kendiliğinden geçmez; tarih geçtikten sonra da hatırlatma ayda bir sürer. | Açık |
| [DNT-AN-43](06-denetim-ve-guvence.md) | Çelişki | Hatırlatma `certification.warning_days` politikasını, sağlık kontrolü sabit 90 günü kullanır. | Giderildi |
| [DNT-AN-44](06-denetim-ve-guvence.md) | Eksik | Gözetim tarihinin veriliş–geçerlilik aralığında olması, son denetimin "Belgelendirme" türünde olması ve kanıtın görünürlüğü denetlenmez; tamamlanan belgelendirme denetimi sertifikayı güncellemez. | Açık |
| [DNT-AN-45](06-denetim-ve-guvence.md) | Risk | Test sonucu bağlam ucu satır süzgecini uygulamaz: dış denetçi atanmadığı denetimin test sonucunu ayrıntı, tanım ve kaynak bilgisiyle okur; aynı kaydın düz ucu "bulunamadı" döner (doğrulandı). | Giderildi |
| [DNT-AN-46](06-denetim-ve-guvence.md) | Çelişki | K-026 (10) dış denetçinin göreceklerini sayar; kod ayrıca tüm sertifikaları ve kararda sayılmayan kontrol kütüphanesini (tüm kontroller) açar, çalışma alanındaki "Kapsamdaki diğer açık bulgular" başka denetimlerin bulgularını gösterir (doğrulandı). | Giderildi |
| [DNT-AN-47](06-denetim-ve-guvence.md) | Risk | Dış denetçi bayrağı role bağlı değildir; Görüntüleyici rolündeki hesap da dış denetçi olur (doğrulandı). | Giderildi |
| [DNT-AN-48](06-denetim-ve-guvence.md) | Eksik | Dış denetçinin okuma işlemleri (indirme dışında) izlenmez; erişim sonu yaklaşırken hatırlatma yoktur. | Açık |
| [DNT-AN-49](06-denetim-ve-guvence.md) | Eksik | Arşivde tarih süzgeci yalnızca test sonuçlarına uygulanır; denetimler, bulgular ve kanıtlar süzülmez. | Açık |
| [DNT-AN-50](06-denetim-ve-guvence.md) | Eksik | Meta veri ucu dış denetçi bayrağını dikkate almaz: Denetçi rolündeki dış denetçiye kaynak menüleri (ör. | Açık |

### 07. İş sürekliliği ve kriz yönetimi

| Kimlik | Tür | Konu | Durum |
| --- | --- | --- | --- |
| [BCM-AN-01](07-is-surekliligi.md) | Eksik | Onayda olan BİA için iade (taslağa geri gönderme) işlemi yok; kayıt yalnızca onaylanabilir veya arşivlenebilir. | Açık |
| [BCM-AN-02](07-is-surekliligi.md) | Eksik | Onaylı BİA'nın sürüm numarası ve değiştirilemez anlık görüntüsü yok; revizyon aynı kaydın üzerine yazar. | Açık |
| [BCM-AN-03](07-is-surekliligi.md) | Risk | Gözden geçirme döngüsü zayıf: "gözden geçirildi" işlemi yok; gelecekteki gözden geçirme tarihi onayda korunduğu için erken yapılan revizyon tarihi ileri almaz; taslakta tarih elle serbestçe (üst sınırsız) girilebilir; 365 gün kodda sabittir, politika değildir. | Giderildi |
| [BCM-AN-04](07-is-surekliligi.md) | Risk | Dört göz denetimi sahip ve hazırlayanı yalnızca kullanıcı adıyla karşılaştırır (bkz. | Giderildi |
| [BCM-AN-05](07-is-surekliligi.md) | Eksik | RTO tutarlılığı kısmi: uygulamanın Gereken RTO'su BİA RTO'sundan büyük olabilir; RPO hiçbir uygulama veya yedekleme bilgisiyle karşılaştırılmaz. | Açık |
| [BCM-AN-06](07-is-surekliligi.md) | Eksik | Kaynak gereksinimleri (personel, konum, hayati kayıtlar, BT dışı kaynaklar) serbest metin; ISO 22301 md. 8.2.2 kapsamındaki kaynak gereksinimleri yapılandırılmış değil, hayati kayıtlar veri kataloğuna bağlı değil. | Açık |
| [BCM-AN-07](07-is-surekliligi.md) | Eksik | Yanlış eklenen uygulama, tedarikçi veya risk bağı kaldırılamaz (silme yok, durum alanı da yok); ayrıca bağ kaydının BİA'sı güncellemeyle değiştirilirse yalnızca yeni BİA'nın kilidi denetlenir, eski (onaylı) BİA'dan bağ taşınabilir. | Açık |
| [BCM-AN-08](07-is-surekliligi.md) | Eksik | Sunucunun hesapladığı BİA açıkları listesi (açık CI riski, açık tedarikçi riski, planı olmayan onaylı BİA) BİA ekranında toplu gösterilmiyor. | Açık |
| [BCM-AN-09](07-is-surekliligi.md) | Eksik | Risk–BİA bağı tek yönlü; risk ekranında bağlı BİA'lar görünmez ve BİA'dan risk açılamaz. | Açık |
| [BCM-AN-10](07-is-surekliligi.md) | Karar bekliyor | Aynı süreç için birden çok onaylı BİA olabilir; süreç haritası yalnızca en son açılanı gösterir. | Açık |
| [BCM-AN-11](07-is-surekliligi.md) | Çelişki | K-017 BİA'yı yıllık kodlu kayıtlar arasında sayar; kod yılsız (`BIA-0001`) üretilir (VERI_MODELI.md kodla uyumlu). | Giderildi |
| [BCM-AN-12](07-is-surekliligi.md) | Çelişki | Kılavuz "Gözden geçirmeye gönder" der; düğmenin adı "Onaya gönder"dir. | Giderildi |
| [BCM-AN-13](07-is-surekliligi.md) | Eksik | Plan onayında ara durum, onay kuyruğu ve bildirim yok: taslak plan İşlerim'e veya günlük özete düşmez; onaylayıcı planı kendisi bulmalıdır. | Açık |
| [BCM-AN-14](07-is-surekliligi.md) | Eksik | Onay ön koşulu yalnızca "en az bir adım"dır; kapsadığı BİA, aktivasyon ölçütü, ekip ve iletişim alanları boş bir plan onaylanabilir; kapsamdaki BİA'nın onaylı olması aranmaz. | Açık |
| [BCM-AN-15](07-is-surekliligi.md) | Risk | Onaylı planın gözden geçirme tarihi revizyonsuz ileri alınabilir; yürürlükten kalkmış plan sunucuda kilitli değildir. | Giderildi |
| [BCM-AN-16](07-is-surekliligi.md) | Eksik | Kurtarılacak uygulamalar kapsam BİA'larının uygulama bağımlılıklarıyla karşılaştırılmıyor; Hedef RTO negatiflik ve BİA RTO'su ile tutarlılık denetimi yok; kurtarma sırasında tekrar engellenmiyor. | Açık |
| [BCM-AN-17](07-is-surekliligi.md) | Eksik | Adım ve uygulama satırı kaldırılamaz (silme yok, durum yok); sıra yeniden numaralanmaz. | Açık |
| [BCM-AN-18](07-is-surekliligi.md) | Eksik | Strateji ve çözümler (ISO 22301 md. 8.3) serbest metindir; seçenekler, maliyet, kaynak gereksinimi ve seçim gerekçesi yapılandırılmamış. | Açık |
| [BCM-AN-19](07-is-surekliligi.md) | Çelişki | Kılavuz onaylı planda "yeni revizyon açılır" der; sistem yeni kayıt açmaz, aynı kaydı taslağa çevirip sürümü artırır ve önceki onaylı içeriği saklamaz (bkz. | Giderildi |
| [BCM-AN-20](07-is-surekliligi.md) | Risk | Hedef kurtarma süresi otomatik türetildiğinde "hedef aşıldıysa Başarılı olamaz" kuralı aynı kayıtta denetlenmez: kural türetmeden önce birleştirilmiş veriye bakar. | Giderildi |
| [BCM-AN-21](07-is-surekliligi.md) | Eksik | Tatbikat bulgusunu yalnızca Yönetici açabilir: tatbikatı yöneten Tedarikçi Yöneticisinin bulgu yazma yetkisi, Denetçinin tatbikat yazma yetkisi yoktur. | Açık |
| [BCM-AN-22](07-is-surekliligi.md) | Eksik | Yıllık tatbikat programı kaydı yok (ISO 22301 md. 8.5): program yalnızca tek tek tatbikat kayıtlarından ve "son tatbikat tarihi" kuralından oluşur; tür çeşitliliği, plan/senaryo kapsaması ve katılımcı kapsaması izlenmez; taslak veya kalkmış plana da tatbikat açılabilir. | Açık |
| [BCM-AN-23](07-is-surekliligi.md) | Eksik | İptal gerekçe istemez; iptal edilen tatbikat panodan ve takvimden iz bırakmadan düşer. | Açık |
| [BCM-AN-24](07-is-surekliligi.md) | Eksik | Değerlendirme çıktısı plana geri beslenmiyor (ISO 22301 md. 8.6): Başarısız veya Kısmen başarılı tatbikat ya da alınan dersler planın revizyonunu veya gözden geçirmesini tetiklemez. | Açık |
| [BCM-AN-25](07-is-surekliligi.md) | Eksik | Tatbikat kayıtlarında katılımcılar serbest metindir; çağrı ağacı yanıt oranı gibi ölçümler tutulmaz (yol haritasında "çağrı ağacı yanıt takibi" geçer). | Açık |
| [BCM-AN-26](07-is-surekliligi.md) | Karar bekliyor | Kriz görevleri ServiceNow'da izlenmez; ServiceNow'a yazma K-027 (7) ile yalnızca DÖF'e açılmıştır. | Açık |
| [BCM-AN-27](07-is-surekliligi.md) | Risk | Gerçek olay tatbikatı yalnızca devreye alınan ilk plan için açılır (sıralama tanımsız); kapanış penceresi "plan bazında" tatbikat kaydına dönüşeceğini söyler. | Giderildi |
| [BCM-AN-28](07-is-surekliligi.md) | Risk | Gerçekleşen kurtarma süresi ilan ile kapanış arasından ölçülür; Kurtarma zamanı (Normale dönüş) kullanılmaz; olay sonrası raporun yazılma süresi de RTO'ya eklenir. | Giderildi |
| [BCM-AN-29](07-is-surekliligi.md) | Eksik | Kriz sırasında plan dışı görev eklenemez, görev yeniden atanamaz; kriz lideri, önem ve açıklama değiştirilemez; Normale dönüş'ten Etkin'e dönüşün arayüzde düğmesi yok. | Açık |
| [BCM-AN-30](07-is-surekliligi.md) | Eksik | Görev sorumlusuna atama bildirimi gitmez (yalnızca herkese ilan bildirimi); hedef süre aşımı izlenmez, uyarı üretmez; kriz görevleri günlük özete girmez. | Açık |
| [BCM-AN-31](07-is-surekliligi.md) | Risk | Yetki tutarsızlıkları: kriz liderinin sistemde ayrıcalığı yoktur (Birim Kullanıcısı lider ise krizi kapatamaz); Görüntüleyici ve Denetçi sorumlusu olduğu görevi güncelleyebilir (rol tanımı "salt okunur"); kapanmış krizin günlüğüne sunucu yazmaya izin verir; etkin kriz listesi rol denetimi yapmadan MCP anahtarı dahil her kimliğe döner. | Giderildi |
| [BCM-AN-32](07-is-surekliligi.md) | Eksik | Etkilenen süreç, hizmet, şirket ve konum kriz kaydında yapılandırılmış değil (Şirket alanı var ama ekranda girilmiyor); kriz kayıp olayına veya ITSM büyük olayına bağlanmıyor; paydaş iletişimi ve çağrı ağacı yanıt takibi yok. | Açık |
| [BCM-AN-33](07-is-surekliligi.md) | Risk | Platform kesintiden etkilenirse (bkz. | Giderildi |
| [BCM-AN-34](07-is-surekliligi.md) | Çelişki | Kılavuz ilan formunda "etkilenen süreçler" alanından söz eder; form Başlık, Durum, Önem, Kriz lideri ve planlardan oluşur. | Giderildi |
| [BCM-AN-35](07-is-surekliligi.md) | Eksik | Tedarikçi tarafından görünürlük yok: Firma 360 ekranında tedarikçiye bağımlı süreçler ve BİA'lar listelenmez; "hangi kritik süreçler bu tedarikçiye bağlı" sorusu yanıtlanamaz. | Açık |
| [BCM-AN-36](07-is-surekliligi.md) | Çelişki | Modül açıklaması performans değerlendirmesinde "kritik tedarikçi bağımlılıklarını" sayar ve kılavuz, sözleşmedeki süreklilik ve denetim hakkı maddesini "otomatik kontrol bunu izler" der; Süreklilik Panosu ve sağlık kontrolünde tedarikçi bağımlılığı göstergesi, kodda da bu maddeyi BİA bağımlılığıyla ilişkilendiren bir denetim yoktur. | Giderildi |
| [BCM-AN-37](07-is-surekliligi.md) | Eksik | Angajman ile tedarikçinin tutarlılığı denetlenmez (başka tedarikçinin angajmanı seçilebilir). | Açık |
| [BCM-AN-38](07-is-surekliligi.md) | Eksik | Tedarikçinin kurtarma taahhüdü (SLA, RTO) BİA RTO'su ile karşılaştırılmıyor; tek kaynak / yoğunlaşma ve alternatif tedarikçi bilgisi tutulmuyor (ISO 22301 md. 8.3 çözüm seçimi). | Açık |
| [BCM-AN-39](07-is-surekliligi.md) | Eksik | CI'ın "Destek veren tedarikçi" alanı üzerinden doğan dolaylı tedarikçi bağımlılığı BİA'ya yansımaz. | Açık |

### 08. Süreç kataloğu, doküman ve varlık (CMDB) yönetimi

| Kimlik | Tür | Konu | Durum |
| --- | --- | --- | --- |
| [SDV-AN-01](08-surec-dokuman-cmdb.md) | Risk | Üst süreç alanında döngü denetimi yoktur; kategori ve klasörde ise vardır. | Giderildi |
| [SDV-AN-02](08-surec-dokuman-cmdb.md) | Eksik | Süreç sahibi serbest metindir. | Açık |
| [SDV-AN-03](08-surec-dokuman-cmdb.md) | Eksik | Kategori pasifleştirilirken bağlı süreçler ve klasörler denetlenmez; süreçler sessizce kategorisiz sayılır. | Açık |
| [SDV-AN-04](08-surec-dokuman-cmdb.md) | Çelişki | Rol ve yetki matrisindeki Tedarikçi Yöneticisi açıklaması bu rolün "süreç" kayıtlarını yönettiğini söyler. | Giderildi |
| [SDV-AN-05](08-surec-dokuman-cmdb.md) | Eksik | Süreç tanımının dönemsel gözden geçirilmesi ve sürüm geçmişi yoktur; değişiklikler yalnızca denetim izinde görünür. | Açık |
| [SDV-AN-06](08-surec-dokuman-cmdb.md) | Eksik | Bağ kaydedilirken uçtaki sürecin aktif olup olmadığına bakılmaz. | Açık |
| [SDV-AN-07](08-surec-dokuman-cmdb.md) | Eksik | Dış taraf, firma kaydına (Bölüm 02) veya şirkete bağlanmaz. | Açık |
| [SDV-AN-08](08-surec-dokuman-cmdb.md) | Eksik | "Doküman / rapor" türündeki bir bağın hangi form veya kayıt dokümanına karşılık geldiği tutulmaz; SIPOC ile 8.6'daki doküman hiyerarşisi kopuk kalır. | Açık |
| [SDV-AN-09](08-surec-dokuman-cmdb.md) | Risk | Tekillik kontrolü pasif kayıtları da sayar. | Giderildi |
| [SDV-AN-10](08-surec-dokuman-cmdb.md) | Eksik | "Dış kaynaklı dokümanlar" klasörünün açıklaması kaynağın ve geçerli sürümün izlendiğini söyler. | Açık |
| [SDV-AN-11](08-surec-dokuman-cmdb.md) | Eksik | Klasör pasifleştirme denetimi yalnızca klasörün kendi dokümanlarına bakar, alt klasörlerdekileri saymaz. | Açık |
| [SDV-AN-12](08-surec-dokuman-cmdb.md) | Eksik | Yeni bir ana süreç kategorisi eklendiğinde "Süreç dokümanları" altında karşılık gelen klasör açılmaz; öneri kök klasöre düşer. | Açık |
| [SDV-AN-13](08-surec-dokuman-cmdb.md) | Risk | Kodlama kuralları arayüzden birden çok ayrı politika güncellemesiyle kaydedilir. | Giderildi |
| [SDV-AN-14](08-surec-dokuman-cmdb.md) | Risk | Referans bağlantısı künye alanı sayıldığı için yayımlanmış dokümanda revizyon açılmadan değiştirilebilir. | Giderildi |
| [SDV-AN-15](08-surec-dokuman-cmdb.md) | Risk | Son revizyon dosyasız (yalnızca bağlantıyla) yayımlandıysa doküman kartı, önceki revizyonun dosyasını "Yürürlükteki dosya" olarak gösterir. | Giderildi |
| [SDV-AN-16](08-surec-dokuman-cmdb.md) | Eksik | Kontrol eden ve onaylayan atanırken kişinin etkin bir kullanıcı olup olmadığı ve yazma yetkisi taşıyıp taşımadığı denetlenmez. | Açık |
| [SDV-AN-17](08-surec-dokuman-cmdb.md) | Çelişki | Kılavuz (24-dokuman-ve-cmdb) "kontrol adımı kapalıyken doküman doğrudan onaya gider" der. | Giderildi |
| [SDV-AN-18](08-surec-dokuman-cmdb.md) | Çelişki | Kılavuz yaşam döngüsünde "Yürürlükte" der, ekrandaki durum adı "Yayımlandı"dır. | Giderildi |
| [SDV-AN-19](08-surec-dokuman-cmdb.md) | Eksik | Akış için hedef süre veya gecikme uyarısı yoktur. | Açık |
| [SDV-AN-20](08-surec-dokuman-cmdb.md) | Eksik | Revizyon nedeni ilgili bulgu, DÖF, olay veya mevzuat kaydına bağlanmaz; yalnızca serbest açıklama tutulur. | Açık |
| [SDV-AN-21](08-surec-dokuman-cmdb.md) | Eksik | Saklama süresi dolan arşiv dokümanı için imha veya süre uzatma kararı ve kaydı yoktur; yalnızca işaret konur. | Açık |
| [SDV-AN-22](08-surec-dokuman-cmdb.md) | Risk | Dokümanda saklama süresi 0 yıl girilirse arşivde 0 yerine politika süresi (10 yıl) uygulanır, çünkü 0 tanımsız değer gibi işlenir. | Giderildi |
| [SDV-AN-23](08-surec-dokuman-cmdb.md) | Eksik | Arşivlenen üst dokümanın yürürlükteki alt dokümanları yalnızca kartta uyarıyla görünür; sağlık kontrolünde yer almaz. | Açık |
| [SDV-AN-24](08-surec-dokuman-cmdb.md) | Çelişki | Arşivdeki doküman değiştirilemez kuralına karşın standart maddesi eşleme ucu yalnızca eski `obsolete`/`retired` durumlarını engeller; `archived` dokümanda madde eşlemesi API ile değişebilir. | Giderildi |
| [SDV-AN-25](08-surec-dokuman-cmdb.md) | Risk | Yeni revizyonu başlatma yetkisi doküman sahibiyle sınırlı değildir ve başlatan kişi hazırlayan olur (SDV-V-14). | Giderildi |
| [SDV-AN-26](08-surec-dokuman-cmdb.md) | Risk | Okundu beyanı yoluyla verilen erişim süresizdir. | Giderildi |
| [SDV-AN-27](08-surec-dokuman-cmdb.md) | Çelişki | 403 iletisi ve kütüphanedeki ipucu metni erişimi yalnızca "süreç sahibi, süreç birimi ve doküman sorumluları" ile anlatır. | Giderildi |
| [SDV-AN-28](08-surec-dokuman-cmdb.md) | Risk | Korunan dokümanın dosya adları ve SHA-256 özetleri, Doküman Dosyaları ve Doküman Revizyonları liste uçlarından okuma yetkisi olan herkese açıktır. | Giderildi |
| [SDV-AN-29](08-surec-dokuman-cmdb.md) | Eksik | Yeni revizyon yayımlandığında önceki revizyona verilmiş okundu beyanları için uyarı veya yeni kampanya önerisi yoktur. | Açık |
| [SDV-AN-30](08-surec-dokuman-cmdb.md) | Eksik | Hiyerarşi politikası değiştikten sonra kurala aykırı kalan bağlar raporlanmaz. | Açık |
| [SDV-AN-31](08-surec-dokuman-cmdb.md) | Risk | Bayat işaretleme yalnızca tam senkronda yapılır. | Giderildi |
| [SDV-AN-32](08-surec-dokuman-cmdb.md) | Risk | MCP ile itilen CI'lar hiçbir zaman bayat işaretlenmez; itme sözleşmesinde kaldırma bilgisi yoktur. | Giderildi |
| [SDV-AN-33](08-surec-dokuman-cmdb.md) | Eksik | CI ilişkileri hiç kaldırılmaz; ServiceNow'da silinen ilişki platformda kalır. | Açık |
| [SDV-AN-34](08-surec-dokuman-cmdb.md) | Çelişki | Şirket, K-019 ve veri modelinde "yerel alan" olarak tanımlıdır. | Giderildi |
| [SDV-AN-35](08-surec-dokuman-cmdb.md) | Çelişki | Rol ve yetki matrisi MCP anahtarını "yalnızca kaynakta açıkça izin verilen" işlemi yapan ve "yalnızca otomatik kontrole sonuç yazabilen" bir kimlik olarak anlatır. | Giderildi |
| [SDV-AN-36](08-surec-dokuman-cmdb.md) | Eksik | `cmdb.servicenow`, `cmdb.mcp` ve `cmdb.rules` politikaları için biçim doğrulayıcısı yoktur (doküman politikalarında vardır). | Kısmen giderildi |
| [SDV-AN-37](08-surec-dokuman-cmdb.md) | Eksik | Başarısız veya uzun süredir çalışmayan senkron için bildirim ya da sağlık kontrolü maddesi yoktur. | Açık |
| [SDV-AN-38](08-surec-dokuman-cmdb.md) | Risk | Kapatılmış bir kural riski yeniden kullanılır. | Giderildi |
| [SDV-AN-39](08-surec-dokuman-cmdb.md) | Eksik | Verisi olmayan CI uyumlu sayılır: destek bitişi, yama veya son açılış alanı boşsa kural dışında kalır. | Açık |
| [SDV-AN-40](08-surec-dokuman-cmdb.md) | Risk | `cmdb.rules` varsayılanla yalnızca üst düzeyde birleştirilir. | Giderildi |
| [SDV-AN-41](08-surec-dokuman-cmdb.md) | Eksik | Yeni maruziyet veya yeni kural riski için bildirim yoktur. | Açık |
| [SDV-AN-42](08-surec-dokuman-cmdb.md) | Eksik | Destek bitişi kurallarında uyarı günü varsayılan olarak 0'dır; destek bitmeden önce tespit yapılmaz, ancak ayrıntı metni "yaklaşıyor" durumunu destekler. | Açık |
| [SDV-AN-43](08-surec-dokuman-cmdb.md) | Eksik | Etki puanı yalnızca ilk açılışta önerilir. | Açık |

### 09. Veri yönetişimi

| Kimlik | Tür | Konu | Durum |
| --- | --- | --- | --- |
| [VY-AN-01](09-veri-yonetisimi.md) | Risk | Veri Tabloları ve Veri Kolonları genel kayıt uç noktasıyla yazma yetkili kullanıcı tarafından doğrudan oluşturulabilir; böyle bir kayıt içe aktarım ve şema değişikliği kaydı üretmez, kaynakta olmayan nesne katalogda görünebilir. | Giderildi |
| [VY-AN-02](09-veri-yonetisimi.md) | Risk | Elle içe aktarımda "Kaynağın tamamı" kapsamı için toplu kaldırma eşiği yoktur (toplayıcıda vardır, 9.6); eksik yetkili bir hesapla alınmış dosya tabloların çoğunu "Kaynakta kaldırıldı" yapar. | Giderildi |
| [VY-AN-03](09-veri-yonetisimi.md) | Eksik | Tablo veya kolon yeniden adlandırması tanınmaz (VY-V-02). | Açık |
| [VY-AN-04](09-veri-yonetisimi.md) | Çelişki | Kılavuz Excel dışa aktarımının "tablo veya kaynak ekranından" alındığını söyler; kodda düğme yalnızca kaynak ekranındadır. | Giderildi |
| [VY-AN-05](09-veri-yonetisimi.md) | Eksik | Kullanıcı "Kaynakta kaldırıldı" tabloyu "Kullanımda" durumuna geri alabilir (yalnızca kaldırıldı seçimi engellenir). | Açık |
| [VY-AN-06](09-veri-yonetisimi.md) | Eksik | Kaynaklar için katalog tazeliği ölçülmez (son içe aktarımdan bu yana geçen süre için eşik ve sağlık kontrolü yok; toplayıcıda gecikme vardır). | Açık |
| [VY-AN-07](09-veri-yonetisimi.md) | Risk | Sorumlu alanları kullanıcı kaydına bağlı değildir (VY-V-04); yazım hatası onayı ve bildirimi sessizce düşürür, ayrılan personel sorumlu olarak kalır. | Giderildi |
| [VY-AN-08](09-veri-yonetisimi.md) | Çelişki | Kılavuz Sahiplik Matrisi'nden "toplu atama yapılır" der; kodda matris salt okunurdur, toplu atama Veri Kataloğu'nun toplu işlem çubuğundadır. | Giderildi |
| [VY-AN-09](09-veri-yonetisimi.md) | Risk | Etkin sorumlu iki farklı yolla hesaplanır: tablo ekranı ve sağlık kontrolleri dışındaki ayrıntı ekranları 10 düzeye kadar üst veri alanı gezer; liste, süzgeç, gösterge ve sağlık kontrolü sorguları yalnızca alan ve bir üst alanı okur. | Giderildi |
| [VY-AN-10](09-veri-yonetisimi.md) | Eksik | Sahipliğin dönemsel teyidi (yeniden onay) yoktur. | Açık |
| [VY-AN-11](09-veri-yonetisimi.md) | Eksik | Rol açıklamasındaki görevler (erişim kararı, kalite eşiği belirleme) sistemde bir onay veya görev olarak karşılık bulmaz. | Açık |
| [VY-AN-12](09-veri-yonetisimi.md) | Çelişki | Kılavuz "terimin veya veri alanının sahibi ya da veri yöneticisi Onayla/İade et" der; kodda veri yöneticisi onaylayamaz, veri alanı sahibi yalnızca terimin sahibi boşsa onaylar. | Giderildi |
| [VY-AN-13](09-veri-yonetisimi.md) | Risk | Onay hakkı sistem rolüne bakmaz: terim sahibi olarak yazılmış bir Denetçi veya Görüntüleyici terimi onaylayabilir ve kullanım dışı bırakabilir. | Giderildi |
| [VY-AN-14](09-veri-yonetisimi.md) | Risk | Onaylı terimin veri yöneticisi, sürüm ve onay gerektirmeden terim sahibini değiştirebilir; kendini sahip yaparak sonraki önerilerin onaylayıcısı olur. | Giderildi |
| [VY-AN-15](09-veri-yonetisimi.md) | Eksik | Sahip, veri yöneticisi ve gözden geçirme tarihi değişikliği sürüm kaydı üretmez (yalnızca denetim izinde görünür); sürüm içeriği bu alanları onay anındaki haliyle tutar. | Açık |
| [VY-AN-16](09-veri-yonetisimi.md) | Eksik | Gözden geçirme tarihi geldiğinde "gözden geçirildi, değişiklik yok" diye kayıt düşmenin bir yolu yoktur; tarih elle ileri alınır ve sürüm oluşmaz. | Açık |
| [VY-AN-17](09-veri-yonetisimi.md) | Eksik | Terim kullanım dışı bırakıldığında bağlı kolon, kayıt kümesi ve kalite kuralları işaretlenmez; yerine geçen terime taşıma yardımı yoktur. | Açık |
| [VY-AN-18](09-veri-yonetisimi.md) | Çelişki | K-041 "seviye yazma Yöneticide" der; kodda yazma seviyesi `manage` olduğu için Tedarikçi Yöneticisi de seviye ve sınıf tanımı değiştirir. | Giderildi |
| [VY-AN-19](09-veri-yonetisimi.md) | Risk | Seviyenin CDE işareti veya gözden geçirme sıklığı değiştirildiğinde etkilenen terimlerde sürüm üretilmez ve onay aranmaz; tek kullanıcı bir hamlede tüm kritik veri öğesi kümesini değiştirebilir. | Giderildi |
| [VY-AN-20](09-veri-yonetisimi.md) | Eksik | Seviye kriterleri serbest metindir; terime seviye seçerken kriter soruları (düzenleyici rapor, finansal tablo, çok sistemli kullanım, müşteri etkisi) yanıtlatılmaz. | Açık |
| [VY-AN-21](09-veri-yonetisimi.md) | Eksik | Gereklilik metnindeki "soy kütüğü belgelenir" ve "kolonlar sözlüğe bağlanır" beklentileri ölçülmez. | Açık |
| [VY-AN-22](09-veri-yonetisimi.md) | Eksik | Eşleşen kayıt sayısı hiçbir zaman ölçülmez; boş dönen (artık hiçbir kayda uymayan) küme fark edilmez (VY-V-11). | Açık |
| [VY-AN-23](09-veri-yonetisimi.md) | Eksik | Kod tablosunda hiçbir terime bağlanmamış değerler raporlanamaz. | Açık |
| [VY-AN-24](09-veri-yonetisimi.md) | Eksik | Terim kullanım dışı bırakıldığında etkin kümeleri değişmez ve işaretlenmez (VY-AN-17 ile ilişkili). | Açık |
| [VY-AN-25](09-veri-yonetisimi.md) | Eksik | Etki analizi kayıt kümesi bağını görmez; kod tablosu kolonundaki değişiklik o kodla anlam kazanan terimleri listelemez. | Açık |
| [VY-AN-26](09-veri-yonetisimi.md) | Çelişki | Kılavuz bazı ekran adlarında koddan ayrılır: terim sekmesi "Kullanıldığı yer" (ekranda "Kullanıldığı yerler"); işleçler "şunlardan biri değil" ve "arasında" (ekranda "şunlar dışında" ve "aralıkta (alt ve üst)"); sağlık kontrolü "veri yöneticisi olmayan kritik veri öğeleri" (kod sahibi veya veri yöneticisi eksik olanları sayar); toplayıcı hatası yalnızca teknik sorumluya gider gibi anlatılır (kod veri yöneticisine ve oluşturana da gönderir). | Giderildi |
| [VY-AN-27](09-veri-yonetisimi.md) | Çelişki | Kılavuz anahtarın "toplayıcının ayar dosyasına" yazılmasını söyler; ekran ve toplayıcı belgesi anahtarı ayrı, yalnızca sahibince okunur dosyada veya ortam değişkeninde ister (ayar dosyası yalnızca anahtar dosyasının yolunu tutar). | Giderildi |
| [VY-AN-28](09-veri-yonetisimi.md) | Eksik | Toplayıcı anahtarının geçerlilik süresi ve dönemsel yenileme zorunluluğu yoktur. | Açık |
| [VY-AN-29](09-veri-yonetisimi.md) | Risk | Kaldırma eşiği küçük kaynaklarda (10 tablodan az) ve "Yalnızca gönderilen tablolar" kapsamında çalışmaz; bu kapsamda gönderilen tabloların eksik kolonları eşiksiz kaldırılır. | Giderildi |
| [VY-AN-30](09-veri-yonetisimi.md) | Eksik | Toplayıcının bağlayıcı türü oluşturulduktan sonra düzenlenebilir; OpenLineage alıcısına çevrilen bir katalog toplayıcısının geçmişi karışır. | Açık |
| [VY-AN-31](09-veri-yonetisimi.md) | Eksik | Gelen gönderimin kaynağı (istemci sunucusu) yalnızca kaydedilir; beklenen sunucuyla karşılaştırılmaz. | Açık |
| [VY-AN-32](09-veri-yonetisimi.md) | Eksik | Toplayıcı çalıştırmaları, kalite sonuçları, kolon profilleri, hacim ölçümleri ve OpenLineage olayları değiştirilemez kayıttır; bunlar için saklama süresi veya arşivleme tanımlı değildir, saatlik toplayıcıda tablolar sürekli büyür. | Açık |
| [VY-AN-33](09-veri-yonetisimi.md) | Eksik | OpenLineage bağlantıları kaynaktan artık gelmediğinde "Kaldırıldı" olmaz (dbt'de olur); eski bağlantı süresiz etkin kalır. | Açık |
| [VY-AN-34](09-veri-yonetisimi.md) | Eksik | OpenLineage alımı yalnızca yeni bağlantı oluştuğunda denetim izine yazılır; eşlenemeyen veya yalnızca güncellenen olaylar izde yoktur (olay kaydı vardır). | Açık |
| [VY-AN-35](09-veri-yonetisimi.md) | Eksik | Etki bildirimi odak tablonun kendi sahiplerini ve etkilenen terimlerin sahiplerini alıcıya katmaz. | Açık |
| [VY-AN-36](09-veri-yonetisimi.md) | Eksik | Etki bildiriminin yanıtı (onay, itiraz) ve planlanan tarihte değişikliğin gerçekleşip gerçekleşmediği izlenmez. | Açık |
| [VY-AN-37](09-veri-yonetisimi.md) | Eksik | Yukarı akış (kök neden) analizi raporu yoktur; yalnızca panelde "Besleyen (yukarı akış)" listesi vardır. | Açık |
| [VY-AN-38](09-veri-yonetisimi.md) | Çelişki | Kılavuz terim ekranında "Kural öner" düğmesinden söz eder; ekrandaki düğme "Kolonlarına kural uygula"dır. | Giderildi |
| [VY-AN-39](09-veri-yonetisimi.md) | Karar bekliyor | Bulgu termin süreleri (15/30/60/90 gün) kodda sabittir; proje kuralı süreç kuralının politikalar tablosunda tutulmasını ister. | Açık |
| [VY-AN-40](09-veri-yonetisimi.md) | Risk | Biçim doğrulaması ve SQL Server'da desen kuralı toplayıcıda en çok yerel satır sınırı kadar değeri okur; büyük tabloda sonuç örnekleme olur ama "kontrol edilen" sayısı bunu ayırt etmez. | Giderildi |
| [VY-AN-41](09-veri-yonetisimi.md) | Eksik | Kalite sonucu başarıya döndüğünde açık bulgu için "düzeldi" sinyali yoktur. | Açık |
| [VY-AN-42](09-veri-yonetisimi.md) | Eksik | Elle girilen sonuç için kanıt eki veya ikinci kişi teyidi yoktur. | Açık |
| [VY-AN-43](09-veri-yonetisimi.md) | Eksik | Kural durumu (Etkin, Kullanım dışı) genel düzenlemeyle ve gerekçesiz değişir; kritik terime bağlı kuralın kapatılması onay istemez. | Açık |
| [VY-AN-44](09-veri-yonetisimi.md) | Risk | Günün ilk ölçümü saklandığı için gün içinde yapılan düzeltmeler o günün kaydına yansımaz; panel sabah erken açılırsa gün sonu durumu hiç kaydedilmez. | Giderildi |
| [VY-AN-45](09-veri-yonetisimi.md) | Eksik | "Veri yöneticisi atanmış" göstergesi panelde gösterilir ama hedefi ve geçmişi yoktur. | Açık |
| [VY-AN-46](09-veri-yonetisimi.md) | Eksik | Göstergeler veri alanı veya birim kırılımında hedeflenemez; sorumlu birimin kendi hedefini izleme yolu yoktur. | Açık |
| [VY-AN-47](09-veri-yonetisimi.md) | Eksik | Gösterge hedef altına düştüğünde bildirim veya İşlerim kalemi üretilmez. | Açık |

### 10. Kişisel veri (KVKK/GDPR) ve yapay zekâ yönetişimi

| Kimlik | Tür | Konu | Durum |
| --- | --- | --- | --- |
| [KVY-AN-01](10-kisisel-veri-ve-yz.md) | Eksik | Keşif yalnızca elle çalışır; içe aktarım veya toplayıcı gönderimi sonrası yeni kolonlar önerisiz kalır. | Açık |
| [KVY-AN-02](10-kisisel-veri-ve-yz.md) | Çelişki | Kılavuz (26-kvkk "Kim ne yapar") keşif kararını Birim Kullanıcısına kapalı gösterir; kod kolonun veri alanı birimindeki Birim Kullanıcısına izin verir ve kişinin o kolonun veri yöneticisi olup olmadığına bakmaz. | Giderildi |
| [KVY-AN-03](10-kisisel-veri-ve-yz.md) | Risk | Elle kümeden özel nitelikli kategori çıkarılınca "Özel nitelikli" işareti ve yükseltilmiş sınıf düşmez; ret gerekçesi zorunlu değildir, özel nitelikli öneriler toplu retle gerekçesiz kapanabilir. | Giderildi |
| [KVY-AN-04](10-kisisel-veri-ve-yz.md) | Eksik | Örnek doğrulama altı biçimle sınırlıdır; özel nitelikli veri yalnızca meta veriyle bulunur. | Açık |
| [KVY-AN-05](10-kisisel-veri-ve-yz.md) | Çelişki | Bildirim son günü faaliyet ekranında politikadan, eksik hesabında sabit 5 iş gününden hesaplanır; iş günü hesabı resmî tatili atlamaz. | Giderildi |
| [KVY-AN-06](10-kisisel-veri-ve-yz.md) | Risk | Etkin faaliyette hukuki sebep sonradan boşaltılabilir; kullanımdan kalkmış faaliyet API ile yeniden "Etkin" yapılabilir. | Giderildi |
| [KVY-AN-07](10-kisisel-veri-ve-yz.md) | Eksik | DPA yalnızca onay kutusudur; aydınlatma metni eksiği yalnızca bağın varlığına bakar, dokümanın yayımlanmış olması aranmaz. | Açık |
| [KVY-AN-08](10-kisisel-veri-ve-yz.md) | Eksik | Gözden geçirme tarihi için hatırlatma ve İşlerim satırı yoktur; VERBİS dışa aktarımı denetim izine yazılmaz (yapay zekâ dışa aktarımı yazılır). | Açık |
| [KVY-AN-09](10-kisisel-veri-ve-yz.md) | Çelişki | Kılavuz (26-kvkk) KVKK Panosu "Süreli işler" bölümünde ihlallerin ve gözden geçirmelerin göründüğünü söyler; ekran yalnızca periyodik imha, onay bekleyen VKED, başvuru ve veri taleplerini gösterir. | Giderildi |
| [KVY-AN-10](10-kisisel-veri-ve-yz.md) | Eksik | Tamamlamada dört göz yoktur ve kanıt zorunlu değildir; tek kişi kaydı açıp kapatabilir. | Açık |
| [KVY-AN-11](10-kisisel-veri-ve-yz.md) | Eksik | "İptal" durumu tanımlı ama ulaşılamaz; yanlış açılan kayıt açık kalır ve "planlanmadı" uyarısını bastırır. | Açık |
| [KVY-AN-12](10-kisisel-veri-ve-yz.md) | Risk | Değişmezlik `immutable=True` tetikleyicisiyle değil, yalnızca kullanıcı adına çalışan kancayla sağlanır; sistem yolları ve doğrudan veritabanı erişimi kapsanmaz. | Giderildi |
| [KVY-AN-13](10-kisisel-veri-ve-yz.md) | Çelişki | "Saklama süresi var" üç yerde farklıdır: risk puanı bağlı faaliyetin kuralını da sayar; boşluk göstergesi ve imha kapsamı yalnızca tablonun kuralına bakar; imha durumu pasif kurallı tabloyu kapsamda sayar, kapsam oluşturma almaz. | Giderildi |
| [KVY-AN-14](10-kisisel-veri-ve-yz.md) | Risk | Aralık politikası ve süre değeri doğrulanmaz (6 aydan uzun aralık, sıfır veya negatif süre girilebilir); "Yapılamadı" kalemle kayıt takip kaydı açılmadan tamamlanır. | Giderildi |
| [KVY-AN-15](10-kisisel-veri-ve-yz.md) | Risk | Karar ve uygulama uç noktaları sistem rolünü denetlemez (`authz.check` yok); veri sahibi olarak adı yazılı Görüntüleyici veya Denetçi karar verebilir. | Giderildi |
| [KVY-AN-16](10-kisisel-veri-ve-yz.md) | Risk | Faaliyet ve bitiş tarihi kuralları yalnızca açılışta çalışır; Onay bekliyor iken tür PATCH ile "Erişim"e çevrilip faaliyetsiz ve bitiş tarihsiz onaya gidebilir. | Giderildi |
| [KVY-AN-17](10-kisisel-veri-ve-yz.md) | Risk | Seçilen faaliyetin Etkin olması ve tabloyu kapsaması aranmaz. | Giderildi |
| [KVY-AN-18](10-kisisel-veri-ve-yz.md) | Eksik | Erişim bitişinde hatırlatma, kendiliğinden kapanış veya "erişim geri alındı" kaydı yoktur; Veri çıkarmada bitiş hiç istenmez; maskeleme ve anonimleştirme yönteminin yeterliliği değerlendirilmez. | Açık |
| [KVY-AN-19](10-kisisel-veri-ve-yz.md) | Çelişki | Kılavuz (26-kvkk §5) yanıtta kimlik doğrulamayı her başvuruda zorunlu sayar; kod yalnızca erişim, silme ve düzeltmenin "Yanıtlandı" kapanışında arar. | Giderildi |
| [KVY-AN-20](10-kisisel-veri-ve-yz.md) | Risk | Kapanmış başvuru API ile yeniden açılabilir; başvuru tarihi sonradan değiştirilip son gün kaydırılabilir (iz yalnızca denetim izinde). | Giderildi |
| [KVY-AN-21](10-kisisel-veri-ve-yz.md) | Risk | "Başvuru içeriği" zorunlu serbest metindir; kişisel veri girilmesine karşı denetim yoktur. | Giderildi |
| [KVY-AN-22](10-kisisel-veri-ve-yz.md) | Eksik | Silme veya düzeltme başvurusu, tablolarda yapılacak işleme (10.4 talep, 10.3 imha) bağlanmaz; işlemin yapıldığı kanıtlanamaz. | Açık |
| [KVY-AN-23](10-kisisel-veri-ve-yz.md) | Karar bekliyor | K-009 platformdaki kişisel verinin (ilgili kişi kayıtları) silinmesinin "ayrıca ele alınması" gerektiğini söyler; başvuru ve ihlal kayıtları için saklama süresi veya anonimleştirme yoktur. | Açık |
| [KVY-AN-24](10-kisisel-veri-ve-yz.md) | Çelişki | Kılavuz (26-kvkk §6) ve K-027 bandın tüm kullanıcılara göründüğünü söyler; kod bandı yalnızca ihlal kaydını okuyabilen rollere ve yalnızca eylem bekleyen ihlallerde gösterir. | Giderildi |
| [KVY-AN-25](10-kisisel-veri-ve-yz.md) | Risk | Tespit zamanı "Düzenle" ile değiştirilebilir, son zaman kayar; API ile "Bildirilecek" kararı yeni gerekçe istenmeden "Bildirim gerekmiyor"a çevrilebilir (eski gerekçe yeterli sayılır); kapalı kayıt yeniden açılabilir. | Giderildi |
| [KVY-AN-26](10-kisisel-veri-ve-yz.md) | Risk | "Kapat" penceresi "Alınan önlemler" alanını boş kutudaki yazıyla değiştirir; önceki metin yalnızca denetim izinde kalır. | Giderildi |
| [KVY-AN-27](10-kisisel-veri-ve-yz.md) | Eksik | İlgililere bildirimin gerekip gerekmediği kararı ve gerekçesi tutulmaz; sağlık kontrolünde süresi aşılan ihlal maddesi yoktur. | Açık |
| [KVY-AN-28](10-kisisel-veri-ve-yz.md) | Risk | "İşleme yapılmamalı" kararlı onaylı VKED de faaliyet eksiğini kapatır; faaliyet "Etkin" yapılabilir. | Giderildi |
| [KVY-AN-29](10-kisisel-veri-ve-yz.md) | Risk | Dört göz ilk açanı esas alır; içeriği başka bir veri koruma rolü yazsa da o kişi onaylayabilir. | Giderildi |
| [KVY-AN-30](10-kisisel-veri-ve-yz.md) | Eksik | Onaylı VKED'nin gözden geçirme tarihi yoktur; faaliyete yeni kategori, aktarım veya profilleme eklenince geçerliliği sorgulanmaz; yüksek artık riskte ek onay veya risk kaydı yoktur. | Açık |
| [KVY-AN-31](10-kisisel-veri-ve-yz.md) | Çelişki | Kılavuz (26-kvkk) VKED'yi "güvencesiz yurt dışı aktarımda" gerekli sayar; kod yeterlilik kararı dışındaki her mekanizmada (standart sözleşme ve bağlayıcı şirket kuralları dâhil) gerekli sayar. | Giderildi |
| [KVY-AN-32](10-kisisel-veri-ve-yz.md) | Risk | Gösterge kalemleri, madde okuyabilen tüm rollere (Birim Kullanıcısı ve Görüntüleyici dâhil) ihlal kodu ve başlığını, başvuru kodunu gösterir; bu kayıtların okuma kısıtı bu ekranda aşılır. | Giderildi |
| [KVY-AN-33](10-kisisel-veri-ve-yz.md) | Çelişki | İhlal göstergesi 72 saati sabit kullanır; ihlal kaydı süreyi `privacy.notification_hours` politikasından alır. | Giderildi |
| [KVY-AN-34](10-kisisel-veri-ve-yz.md) | Risk | Değerlendirme eskimez ve geçmişi tutulmaz: "Uyumlu" girilen madde, gösterge sonradan yüksek açık verse de Uyumlu sayılır; yeni değerlendirme öncekini ezer (iz yalnızca denetim izinde). | Giderildi |
| [KVY-AN-35](10-kisisel-veri-ve-yz.md) | Risk | Mevzuatın yeni sürümü kurulunca önceki sürüm maddelerindeki değerlendirme ve bulgu bağları taşınmaz. | Giderildi |
| [KVY-AN-36](10-kisisel-veri-ve-yz.md) | Eksik | Mevzuat skoru kartı üreten işlev (`overview_cards`) tanımlı ama kullanılmıyor; KVKK Panosu'nda skor görünmez. | Açık |
| [KVY-AN-37](10-kisisel-veri-ve-yz.md) | Risk | Sınıflandırma tek kişiyle tamamlanır; onay yoktur; Birim Kullanıcısı kendi biriminin sistemini "Asgari risk" olarak kaydedebilir; geçmiş yalnızca denetim izindedir. | Giderildi |
| [KVY-AN-38](10-kisisel-veri-ve-yz.md) | Çelişki | Ek III alanı seçilip md. 6(3) istisnasıyla asgari çıkan sistemin dayanağına "yüksek riskli alan işaretlenmedi" anlamındaki asgari cümlesi de eklenir; iki dayanak satırı çelişir. | Giderildi |
| [KVY-AN-39](10-kisisel-veri-ve-yz.md) | Eksik | İthalatçı ve dağıtıcıya Tüzük'ün bu rollere özgü yükümlülükleri listelenmez; sihirbaz bu rollerde FRIA gerekli diyebilir, ama FRIA açığı yalnızca kullanıcı ve sağlayıcı ve kullanıcı rolünde hesaplanır. | Açık |
| [KVY-AN-40](10-kisisel-veri-ve-yz.md) | Risk | VKED açığı bağlı VKED'nin Onaylı olmasını, faaliyet açığı faaliyetin Etkin olmasını aramaz. | Giderildi |
| [KVY-AN-41](10-kisisel-veri-ve-yz.md) | Risk | Yasaklı sınıftaki sistem "Kullanımda" kalabilir (yalnızca kritik açık ve sağlık kontrolü); rol, amaç veya veri değişince sınıf geçersizlenmez. | Giderildi |
| [KVY-AN-42](10-kisisel-veri-ve-yz.md) | Eksik | Uygulama takvimi kodda sabittir ve açık önemine yansımaz; CLAUDE.md süreç kuralını `policies` tablosunda tutmayı ister. | Açık |
| [KVY-AN-43](10-kisisel-veri-ve-yz.md) | Karar bekliyor | ISO/IEC 42001 eşlemesi lisanslı metin gelince yapılacaktır (DURUM.md bekleyenler); envanter bugün yalnızca Tüzük'e göre değerlendirir. | Açık |
