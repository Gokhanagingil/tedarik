# Birim Kullanıcısı kılavuzu

> Kimler için: kendi biriminin risklerini, faaliyetlerini, kanıtlarını ve kayıtlarını yürüten çalışanlar (rol: Birim Kullanıcısı).

Birim Kullanıcısı platformdaki kayıtların çoğunu **okur**, ancak **yalnızca atandığı birimin kayıtlarını açar ve günceller**. Hangi birimlere atandığınızı yöneticiniz Kullanıcılar ekranında belirler. Başka birimin kaydına yazmaya çalışırsanız "Yalnızca kendi biriminizin kayıtlarını değiştirebilirsiniz" iletisini görürsünüz.

Yönetici `unit_scope.descendants` politikasını açtıysa, atandığınız birimin **alt birimlerinin** kayıtlarına da yazarsınız (ör. "Bilgi Teknolojileri" biriminin kullanıcısı "Altyapı" alt biriminin kayıtlarını da günceller). Bu durumda ileti "Yalnızca kendi biriminizin ve alt birimlerinin kayıtlarını değiştirebilirsiniz" olur. Üst birimin kaydına yazamazsınız.

Okumak birim kapsamına bağlı değildir: kayıtlar kurum genelinde okunur. Bazı kayıtlar ise ayrı kurallarla korunur ve listede hiç görünmez: kısıtlı kanıt, korumalı doküman ve gizli müşterinin riskleri. Gizli müşteri riskini, riskin sahibiyseniz veya risk sizin biriminizdeyse görürsünüz.

## Güne başlarken: İşlerim

**[İşlerim](#/my-work)** size atanmış her şeyi tek listede gösterir:

- Kontrol görevleriniz (icra) ve onayınızı bekleyen kontrol icraları,
- Sahibi olduğunuz riskler ve risk işleme faaliyetleri,
- Size atanmış düzeltici faaliyetler (DÖF),
- Sizden istenen kanıtlar (kanıt talepleri),
- Yönetim yanıtı beklenen bulgular,
- Öz değerlendirme (RCSA) yanıtları, erişim gözden geçirmeleri, okundu beyanı bekleyen politikalar,
- Kontrolünüzü veya onayınızı bekleyen dokümanlar (tarih, akışın hedef tarihidir),
- Sahibi olduğunuz süreçlerin dönemsel gözden geçirmesi (süreç kartında **Gözden geçirildi**),
- İş sahibi olduğunuz angajmanların dönemsel gözden geçirmesi ve bitiş tarihi yaklaşanlar,
- Yanıt bekleyen anketler, gözden geçirme zamanı gelen kayıtlar.

Tarihi geçenler kırmızıdır. Bir satıra tıklayınca kayıt açılır. Liste kayıttaki **kullanıcı adınıza** göre hazırlanır; ekip adıyla veya başka bir adla yazılmış kayıt burada görünmez. Size ait olması gereken bir işi göremiyorsanız kaydın sahibinin siz olarak seçildiğini kontrol ettirin.

## Sık yaptığınız işler

### Kontrolü icra etmek (kontrol görevi)

Sahibi veya uygulayıcısı olduğunuz kontrolün dönemi geldiğinde görev İşlerim'e ve **[Kontrol Görevleri](#/control-tasks)** ekranına gelir.

1. Görevi açın; yapılacak adımları ve beklenen sonucu okuyun.
2. **İcra et ve sonucu kaydet**: sonucu (istisna yok / istisna bulundu / yapılamadı / dönemde işlem yok), incelenen ve istisna sayısını, ne yaptığınızı yazın; kanıt bağlayın veya yükleyin.
3. Kontrol sahibiyseniz kayıt tamamlanır. Uygulayıcıysanız kontrol sahibinin onayına gider; iade edilirse gerekçeyi okuyup **Yeniden icra et**.

Kontrol sahibiyseniz uygulayıcının icrasını **Onayla** veya gerekçeyle **İade et**; izindeyseniz görevi **Devret**. Ayrıntı "Uyum ve denetim" kılavuzunda (Kontrol görevleri).

### Kanıt teslim etmek

1. İşlerim → **Sizden istenen kanıtlar** satırını açın. Talep metni kanıtın hangi kontrol ve standart maddeleri için istendiğini yazar.
2. Yeni dosya yükleyin veya kanıt kütüphanesinde zaten bulunan güncel kanıtı gösterin (aynı belgeyi tekrar yüklemenize gerek yoktur).
3. **Kanıtı teslim et**. Denetçi kabul eder veya gerekçeyle iade eder; iade edilirse gerekçeyi okuyup yeniden teslim edin.

Dosyalar en çok 12 MB olabilir ve değiştirilemez sürüm olarak saklanır (SHA-256 özetiyle). "Kısıtlı" gizlilikteki kanıtı yalnızca yükleyen, Denetçi ve Yönetici görür.

### Düzeltici faaliyeti (DÖF) yürütmek

1. DÖF'ü açın, **Başla** ile durumu "devam ediyor" yapın.
2. Yaptığınız işi çözüm alanına yazın, gerekiyorsa kanıt bağlayın.
3. **Doğrulamaya gönder** (çözüm yazılmadan gönderilmez). Etkinliği sizden farklı bir kişi (Denetçi veya Yönetici) doğrular; doğrulanınca faaliyet tamamlanır.

Faaliyeti yalnızca **sahibi**, Yönetici veya Denetçi başlatır ve doğrulamaya gönderir. Sahibi sizseniz bu iki düğmeyi rolünüz veya biriminiz ne olursa olsun görürsünüz; başkasının DÖF'ünü yürütemezsiniz (içeriğini, yazma yetkiniz varsa düzenleyebilirsiniz). Çalışma bitince faaliyetin "doğrulamaya gönderildi" kaydı denetim izine sizin adınızla yazılır.

### Bulguya yönetim yanıtı vermek

Bulgunun sahibiyseniz bulgu ekranında **Yanıt ver** (yanıt verdiyseniz **Yanıtı güncelle**) ile katılıyorum / kısmen katılıyorum / katılmıyorum seçin ve gerekçenizi yazın. Denetçi yanıt istediğinde bulgu İşlerim'e düşer.

### Risk ve faaliyetleri güncellemek

Biriminizin riskini açın: risk ifadesini (neden → olay → etki) güncelleyin, **Değerlendirme gir** ile olasılık ve etkiyi işaretleyin, işleme faaliyeti ekleyin. Faaliyeti bitirince yapılanları yazıp **Doğrulamaya gönder** deyin; etkinliğini sizden farklı biri (risk sahibi veya risk ekibi) doğrular. Risk değişmediyse **Gözden geçirildi** ile kayıt bırakın. Anahtar risk göstergelerine (KRİ) dönemsel ölçüm girin; geciken ölçüm İşlerim'de görünür. Ayrıntı "Risk yönetimi" kılavuzunda.

### Öz değerlendirme (RCSA)

Kampanya açıldığında size düşen risk ve kontroller İşlerim'e gelir (öz değerlendirme kontrolün tasarımına ve genel işleyişine dair görüştür; dönemsel icra kaydı kontrol görevidir). Riskin olasılık ve etkisini, kontrolün işleyip işlemediğini işaretleyin, yorum yazın ve gönderin. Kampanya açıkken **Yanıtı değiştir** ile düzeltebilirsiniz; kalemden bulgu açıldıysa veya sonuç riske aktarıldıysa yanıt kilitlenir. Son tarih yaklaşınca yanıt bekleyen kalemleriniz için hatırlatma gelir. "Kısmen etkin", "Etkin değil" veya "Çalışmıyor" dediğiniz kontrol risk ekibince bulguya dönüştürülebilir; "Etkin değil" ve "Çalışmıyor" seçiminde en az 10 karakterlik yorum istenir.

### Anket yanıtlamak

**[Anketlerim](#/my-surveys)** ekranında anketi açın. Yanıtlarınız taslak olarak kendiliğinden kaydedilir; **Gönder** dedikten sonra değiştirilemez. Davet edildiğinizde bildirim alırsınız; yanıtlamadığınız anket kapanmak üzereyse (varsayılan son 3 gün) hatırlatma gelir.

### Dokümanı kontrol etmek veya onaylamak

Bir dokümanda **kontrol eden** olarak atandıysanız doküman kontrole gönderildiğinde İşlerim listenize düşer. Dosyayı ve değişiklik özetini inceleyin; uygunsa **Kontrol edildi, onaya gönder**, değilse gerekçe yazarak **İade et**. Onaylayan olarak atandığınız doküman kontrolden sonra size gelir: **Onayla ve yayımla** veya **İade et**. Dokümanı kontrol eden kişi aynı dokümanı onaylayamaz.

Sahibi olduğunuz dokümanın gözden geçirme zamanı geldiğinde dokümanı açın: değişiklik gerekmiyorsa **Gözden geçirildi**, gerekiyorsa **Yeni revizyon başlat** ve revizyon nedenini seçin. Ayrıntılar "Dokümanlar ve varlıklar" kılavuzundadır. Sahibi olmadığınız yayımlanmış dokümanda yeni revizyonu siz başlatamazsınız (düğme görünmez); değişiklik önerinizi doküman sahibine iletin.

### Okundu beyanı

Politika okundu beyanı istendiğinde dokümanı okuyup **Beyan ver**. Verilen beyan değiştirilemez. Gizli veya kısıtlı bir dokümanı yalnızca okundu beyanı için açabiliyorsanız bu erişim kampanya kapanınca veya doküman yeni revizyona geçince biter; sonra dokümana sahibi veya süreç sahibi aracılığıyla erişirsiniz.

### Erişim gözden geçirme

Size atanan her hesap–yetki satırı için **Kalsın** veya kaldırılsın kararı verin; kaldırma ve değişiklik gerekçe ister. Kendi erişiminiz hakkında karar veremezsiniz.

### İş sürekliliği

- Sahibi olduğunuz onaylı BİA veya süreklilik planının gözden geçirme zamanı gelince İşlerim'e düşer. İçerik hâlâ geçerliyse kayıt ekranında **Gözden geçirildi** deyip kısa bir not yazın; sonraki tarih sistemce yeniden hesaplanır. İçerik değişecekse **Revizyona al**.
- Sahibi olduğunuz planın tatbikatı başarılı olmazsa bildirim alırsınız ve plan İşlerim'de **Tatbikat sonrası gözden geçirilecek planlarım** altına düşer: dersler plana gerekmiyorsa **Gözden geçirildi**, içerik değişecekse **Revizyona al** deyin.
- Kriz sırasında size atanan görevler için bildirim alırsınız; görevler İşlerim'de hedef zamanıyla görünür. Kriz ekranında **Başladım** ve **Tamamlandı** ile ilerletirsiniz; hedef zamanı geçen görev için size ve kriz liderine uyarı gider. Kriz günlüğüne de yazabilirsiniz.
- **Kriz lideri** olarak atandıysanız kendi krizinizin durum geçişlerini (normale dönüş, kapanış) ve tüm görevlerini yönetirsiniz; **+ Görev** ile plan dışı görev ekler, **Yeniden ata** ile görevi başkasına verir, **Güncelle** ile liderliği devreder, önemi ve etkilenen süreçleri değiştirirsiniz.
- Onaylı bir planın çevrimdışı kopyasını plan ekranındaki **Çevrimdışı kopya** düğmesiyle indirebilirsiniz.

## Biriminizde açabileceğiniz kayıtlar

Risk, risk işleme faaliyeti, KRİ, angajman, SLA ölçümü, performans olayı ve değerlendirmesi, doküman, iş etki analizi (BİA), işleme faaliyeti (KVKK), veri talebi, kanıt, DÖF, politika istisnası talebi, yapay zekâ sistemi. Kayıtta **birim** alanı varsa sizin biriminiz olmalıdır. SLA ölçümü, performans olayı ve değerlendirmesinde birim alanı yoktur: kayıt, bağlı olduğu angajmanın **satın alan birimine** aittir. Angajmanı yalnızca kullanan birimler (angajmandaki "Kullanan diğer birimler") bu kayıtları açamaz; ölçümü veya değerlendirmeyi satın alan birim ya da Tedarikçi Yöneticisi girer.

## Dört göz kuralları

Hazırladığınız dokümanı kontrol edemez ve onaylayamazsınız; kontrol ettiğiniz dokümanı da onaylayamazsınız. Hazırladığınız BİA'yı, veri talebini veya politika istisnasını siz onaylayamazsınız; onay başka bir yetkiliye gider. Bu bir hata değil, denetim gereğidir.
