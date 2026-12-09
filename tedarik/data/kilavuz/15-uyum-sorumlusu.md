# Uyum Sorumlusu kılavuzu

> Kimler için: uyum fonksiyonu (ikinci hat) çalışanları; mevzuat ve sözleşme yükümlülüklerini izleyen, erişim gözden geçirmelerini yürüten kişiler (rol: Uyum Sorumlusu).

Üç savunma hattında **birinci hat** kontrolü uygular (kontrol sahibi), **ikinci hat** uyum çerçevesini kurar ve izler (Uyum Sorumlusu), **üçüncü hat** ikisini bağımsız olarak denetler (Denetçi). Platform bu ayrımı rollerle korur: yükümlülük envanterini ve erişim gözden geçirmelerini siz yazarsınız; Denetçi bunları okur ve test eder ama yazmaz. Böylece iç denetim, sonradan denetleyeceği yönetim faaliyetini üstlenmez.

## Rolünüz ne yapar

| İş | Uyum Sorumlusu | Denetçi | Yönetici |
|---|---|---|---|
| Yükümlülük kaydı ve kontrol eşlemesi | Yazar | Okur (politika açıksa yazar) | Yazar |
| Mevzuat değişikliği incelemesi | Yazar | Okur | Yazar |
| Erişim gözden geçirmesi kampanyası (diğer sistemler) | Açar, listeyi yükler, başlatır, tamamlar | Atanırsa karar verir | Yazar |
| Kontrol tanımı, test sonucu, bulgu | Okur | Test eder, bulgu açar | Yazar |
| Politika istisnası onayı | Okur | Okur | Onaylar |

Diğer kayıtlarda (tedarikçi, risk, doküman, kontrol) Görüntüleyici gibi salt okursunuz. Kısıtlı kayıtlar (KVKK başvuruları ve ihlalleri, denetim izi, kısıtlı kanıtlar) görünmez.

Rolün hangi kayıt türüne yazabildiğini **Yönetim → [Rol ve Yetki Matrisi](#/roles)** gösterir. Kurumsal girişte (Entra ID) rolün uygulama rolü adı `KS.TDR.Compliance`'tır.

## Yükümlülük envanteri

1. **[Yükümlülükler](#/obligations)** → **+ Yeni yükümlülük**: başlık, kaynak türü (kanun, yönetmelik, tebliğ, sözleşme, standart, iç düzenleme), kaynak ve madde, düzenleyici kurum, kritiklik, sahip, yürürlük ve gözden geçirme tarihi.
2. Yükümlülük ekranında **Eşlemeler** ile yükümlülüğü karşılayan kontrolleri ve ilgili standart maddelerini seçin. Uyum durumu bu kontrollerin güncel test sonucundan ve açık bulgulardan türetilir: etkin kontrol veya güncel test yoksa "değerlendirilmedi", başarısız sonuç veya açık bulgu varsa "uyumsuz", geçerli istisna varsa "istisnalı". Testi gecikmiş kontrolün eski sonucu sayılmaz.
3. Mevzuat değiştiğinde yükümlülük ekranında **Değişiklik incelemesi** ile ne değiştiğini ve yürürlük tarihini yazın. Yükümlülük "İnceleniyor" olur, sahibine bildirim gider ve etkilenen kontroller ile süreçler ekranda listelenir. İnceleme bitince **İncelemeyi tamamla** ile sonucu (uygulanır / uygulanmaz), ne yapılacağını, yeni yürürlük ve sonraki gözden geçirme tarihini ve etkilenen kontrolleri yazın; etkilenen kontrollerin sahiplerine bildirim gider.
4. Gözden geçirme tarihi yaklaşınca ve geçince sahibine hatırlatma gider; incelemedeki ve tarihi yaklaşan yükümlülükler İşlerim'de **Gözden geçirmem gereken yükümlülükler** listesindedir.

Kontrolü olmayan veya uyumsuz yükümlülükler [Uyum Panosu](#/compliance)'nda ve yükümlülük özetinde görünür. Bir yükümlülüğe geçici olarak uyulamıyorsa sahibi **politika istisnası** talep eder; onayı Yönetici verir.

## Erişim gözden geçirmeleri

**[Erişim Gözden Geçirmeleri](#/r/access_reviews)** kurumun diğer sistemlerindeki (ERP, CRM, ağ ekipmanı, tedarikçi portalları) kullanıcı erişimlerinin dönemsel gözden geçirilmesidir. Bu platformun kendi kullanıcıları ayrı yerde, Yönetim altında gözden geçirilir.

1. **+ Yeni**: başlık, sistem, kanıtın bağlanacağı kontrol, gözden geçiren (listeden; `access_review.reviewer_roles` rollerinden etkin bir iç kullanıcı) ve son tarih.
2. **Liste yükle** ile kaynak sistemden alınan hesap–yetki listesini yükleyin (CSV veya Excel).
3. **Başlat**: gözden geçirene bildirim gider. Gözden geçiren her satır için **Kalsın**, **Değiştir** veya **Kaldır** der; kendi erişimine karar veremez.
4. Tüm kararlar verilince **Tamamla ve kanıt üret**: sonuç dosyası kontrole kanıt olarak bağlanır. Kaldırma kararlarının kaynak sistemde uygulandığını **Uygulandı** ile işaretleyin: ne yapıldığını yazın, isteğe bağlı kanıt bağlayın. Kararı veren kişi işaretleyemez; uygulamayı başka bir ikinci hat kullanıcısı teyit eder.

## Denetçi de yazsın mı?

Küçük kurumlarda uyum ve iç denetim aynı ekipte olabilir. Bu durumda Yönetici **Yönetim → Politika Parametreleri**'nde `roles.auditor_second_line` değerini `true` yapar; Denetçi yükümlülük ve erişim gözden geçirmesi kayıtlarını da yazar. Bu bir bağımsızlık tercihidir: açıldığında iç denetim raporunda ikinci hat işlerinin denetçi tarafından yürütüldüğü belirtilmelidir. Değişiklik denetim izine girer ve Rol ve Yetki Matrisi'nde görünür.

## Kontrol listesi: aylık

- [Yükümlülükler](#/obligations): gözden geçirme tarihi geçenleri ve "inceleniyor" durumunda bekleyenleri kapatın.
- [Uyum Panosu](#/compliance): kontrolü olmayan ve uyumsuz yükümlülükleri sahipleriyle konuşun.
- [Erişim Gözden Geçirmeleri](#/r/access_reviews): son tarihi yaklaşan ve tamamlanmamış kampanyaları izleyin.
