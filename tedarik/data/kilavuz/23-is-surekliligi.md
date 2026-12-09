# İş sürekliliği (ISO 22301)

> Menü: İş sürekliliği. Kimler için: süreç sahipleri, iş sürekliliği koordinatörü, kriz ekibi.

## Akış

```
Süreç → İş etki analizi (BİA) → Strateji seçenekleri → Süreklilik planı → Tatbikat programı → Tatbikat → Bulgular ve dersler
                                                              ↓                                    ↓
                                                    Kriz yönetimi (gerçek olay)      Plan gözden geçirme / revizyon
```

**[Süreklilik Panosu](#/bcm)** kritik süreçlerin BİA, plan ve tatbikatla karşılanıp karşılanmadığını gösterir. Panoda ayrıca **Gözden geçirmesi geciken** (onaylı BİA ve plan), **Onaylı plan** (onay bekleyen plan sayısıyla), **Çevrimdışı kopya** göstergeleri, **Tatbikat programları** ve **Bu yıl iptal edilen tatbikatlar** (gerekçesiyle) bulunur.

## İş etki analizi (BİA)

1. **İş Etki Analizleri → + Yeni BİA**: süreç, şirket, birim, sahip.
2. **Etki matrisini düzenle:** kesintinin etkisini zaman aralıklarına göre (1, 4 ve 8 saat; 1 ve 3 gün; 1 ve 2 hafta; 1 ay) ve etki türlerine göre (finansal, operasyonel, müşteri, itibar, yasal) 1–5 puanlayın.
3. **MTPD** (azami tolere edilebilir kesinti süresi) matristen türetilir. **RTO** (kurtarma süresi hedefi) MTPD'yi aşamaz; **RPO** (kabul edilebilir veri kaybı) ve asgari hizmet seviyesini yazın.
4. **Bağımlılıklar** sekmesi: kullanılan uygulamalar (CMDB'den, gereken RTO ile), tedarikçiler ve riskler.
   - Tedarikçi bağında angajman yalnızca o tedarikçinin angajmanlarından seçilir. **Tedarikçinin RTO taahhüdü** (saat) ve **Alternatif tedarikçi** (yok / var, hazırlık gerekir / var, hazır) girilir.
   - Uygulamanın CMDB'deki **Destek veren tedarikçisi**, doğrudan bağlı değilse **Dolaylı tedarikçi bağımlılıkları** altında görünür.
   - **Risk aç**, BİA'dan kaynağı "İş etki analizi" olan bir risk açar: süreç, şirket ve birim BİA'dan gelir, risk BİA'ya bağlanır. **+ Risk bağla** var olan riski bağlar. Riskin ekranında **İlgili BİA'lar** görünür.
   - Yanlış eklenen bağ silinmez: satırdaki **Kaldır** ile "Kaldırıldı" olur ve **Kaldırılanlar** listesinden **Geri al** ile döner. Aynı uygulama, tedarikçi veya risk ikinci kez eklenmez. Bağın BİA'sı sonradan değiştirilemez.
5. **Kaynaklar** sekmesi (ISO 22301 8.2.2): personel, konum / tesis, ekipman, hayati kayıt ve diğer kaynaklar; miktar ve kaç saat içinde gerektiği. Hayati kayıt veri kataloğundaki tabloya bağlanabilir (veri yönetişimi modülü açıksa). Kaynak satırları da kaldırılıp geri alınır.
6. **Özet** sekmesindeki **Açıklar** bölümünü sistem hesaplar:
   - açık CI riski (destek bitişi, yama) ve açık tedarikçi riski (dolaylı tedarikçi dahil);
   - uygulamanın gereken RTO'su BİA RTO'sundan uzun;
   - uygulamanın CMDB'deki **yedekleme aralığı** RPO'dan uzun veya tanımsız;
   - tedarikçinin RTO taahhüdü BİA RTO'sundan uzun;
   - kritik / yüksek süreçte alternatifi olmayan tek kaynak tedarikçi;
   - onaylı BİA'yı kapsayan plan yok.
7. **Onaya gönder**. BİA **Onayda** iken içeriği, etki matrisi ve bağları değiştirilmez. **Hazırlayan veya sahibi onaylayamaz**; Yönetici veya Tedarikçi Yöneticisi rolündeki başka bir kişi **Onayla** der ya da **İade et** ile gerekçe yazarak (en az 10 karakter) taslağa geri gönderir. İade gerekçesi BİA'nın Özet sekmesinde görünür; hazırlayan ve sahibe bildirim gider. Onaya gönderilen BİA onaylayıcılara bildirilir ve İşlerim'e düşer. Kişi kullanıcı adıyla da görünen adıyla da yazılmış olsa aynı kişi sayılır.
8. Her onayda **sürüm numarası** artar ve o anki içerik (etki matrisi, bağımlılıklar, kaynaklar dahil) değiştirilemez bir görüntü olarak saklanır. **Sürümler** sekmesinde her sürüm açılıp okunur. Onaylı BİA değişecekse **Revizyona al**.
9. **Tek geçerli BİA:** aynı süreç ve şirket için yeni bir BİA onaylanınca önceki onaylı BİA **Yerini yenisi aldı** durumuna geçer ve yenisine bağlanır. Eski kayıt silinmez ve değiştirilmez; Özet sekmesi yerini alan BİA'ya bağlantı verir, yeni BİA'da **Önceki BİA'lar** listelenir. Süreç haritası, planlar, tatbikat hedef süresi ve kriz ekranı geçerli BİA'yı kullanır. Kurum birden çok geçerli BİA istiyorsa Yönetici bu kuralı `bcm.single_valid_bia` parametresiyle kapatabilir.
10. **Sonraki gözden geçirme** tarihini sistem yazar: onayda onay gününe gözden geçirme aralığı (politika `bcm.review_months`, varsayılan 12 ay) eklenir. Formdan tarih girilmez.
11. Tarihi gelen BİA İşlerim'e düşer. İçerik değişmeden yeniden değerlendirildiyse kayıt ekranındaki **Onay ve gözden geçirme** bölümünden **Gözden geçirildi** deyin ve en az 10 karakterlik bir not yazın: sonraki tarih bugünden itibaren yeniden hesaplanır, notunuz kayıt geçmişine girer. Bu işlemi BİA sahibi (en az Yazma seviyesi) veya yönetim seviyesindeki bir kullanıcı yapar. İçerik değişecekse **Revizyona al** kullanın.

## Süreklilik planları

**İş Sürekliliği Planları → + Yeni**: tür (iş sürekliliği, BT felaket kurtarma, kriz yönetimi, kriz iletişimi, salgın), kapsam, devreye alma ölçütü, strateji, ekip ve iletişim. Plan ekranının sekmeleri:

- **Adımlar:** aşamalara ayrılır (**devreye alma, müdahale, kurtarma, normale dönüş**); her adımın sorumlusu ve hedef süresi vardır. Sıra **↑ / ↓** ile değişir. Yanlış adım **Kaldır** ile çıkarılır; sıra kendiliğinden yeniden numaralanır, **Geri al** ile dönen adım aşamanın sonuna eklenir. Kaldırılan adım krizde görev olmaz.
- **Kapsam:** kapsadığı BİA'lar (**BİA seç**) ve kurtarılacak uygulamalar (kurtarma sırası ve hedef RTO). Aynı kurtarma sırası iki uygulamaya verilmez. Uygulama satırları da kaldırılıp geri alınır.
- **Strateji** (ISO 22301 8.3): **+ Seçenek** ile strateji ve çözüm seçenekleri (alternatif yerleşke, uzaktan çalışma, elle geçici yöntem, yedekli altyapı, yedekten geri yükleme, alternatif tedarikçi, sigorta…), kurtarma süresi, tahmini maliyet, kaynak gereksinimi ve karar (önerildi / seçildi / reddedildi). Seçilen ve reddedilen seçenek gerekçe ister; seçenek yalnızca planın kapsadığı bir BİA'ya bağlanır.
- **Tatbikatlar** ve **Sürümler** (her onayın içerik görüntüsü).

Özet sekmesindeki **Tutarlılık uyarıları**: kapsamdaki BİA'nın uygulama bağımlılığı planda kurtarılacak uygulama değil; uygulamanın hedef RTO'su BİA gereksiniminden uzun; seçilen stratejinin kurtarma süresi en kısa RTO'dan uzun; kapsamdaki BİA'nın yerini yenisi aldı (plan revizyona alınıp kapsam güncellenmeli).

- **Onay akışı:** taslak plan **Onaya gönder** ile **Onayda** durumuna geçer; Onayda planın içeriği, adımları ve kapsamı değiştirilmez. Yönetici veya Tedarikçi Yöneticisi **Onayla** ya da gerekçeyle **İade et** der; hazırlayan ve plan sahibi onaylayamaz veya iade edemez. Onay bekleyen planlar onaylayıcıların İşlerim ekranında **Onay bekleyen süreklilik planları** altında görünür ve bildirim gider; onay ve iade hazırlayana ve sahibe bildirilir.
- **Onay ön koşulları** (ISO 22301 8.4): kapsam, devreye alma ölçütü, strateji, ekip ve iletişim dolu; en az bir adım; iş sürekliliği, felaket kurtarma ve salgın planlarında kapsamda en az bir onaylı BİA. Eksikler plan ekranında **Onaydan önce tamamlayın** uyarısında listelenir. Zorunlu alanlar (`bcm.plan_required_fields`; bağlı doküman ve seçilmiş strateji seçeneği de eklenebilir) ve BİA istenen plan türleri (`bcm.plan_bia_required_types`) kurumun değiştirebileceği politika parametreleridir.
- **Onaylı plan** içeriği, adımları ve uygulamaları değiştirilmez. İçerik değişecekse **Revizyona al**: yeni kayıt açılmaz; aynı plan taslağa döner, sürüm numarası artar (1.0 → 1.1) ve plan yeniden onaya gider. Önceki onaylı içerik **Sürümler** sekmesinde okunur. Onaylı planda yalnızca **Bağlı doküman** düğmesiyle doküman bağlantısı güncellenebilir.
- Gözden geçirme tarihi BİA'daki gibi onayda hesaplanır; plan sahibi veya yönetim seviyesindeki bir kullanıcı **Gözden geçirildi** diyerek tarihi yeniler. Tarihi gelen planlar sahibinin İşlerim ekranına düşer.
- **Yürürlükten kalkmış** plan salt okunurdur: alanları, adımları, uygulamaları ve kapsadığı BİA'lar değiştirilmez (kayıt geçmişi için korunur).

### Çevrimdışı kopya (kriz el kitabı)

Kriz anında platforma erişilemeyebilir. Bu yüzden onaylı planların platform dışında saklanan güncel bir kopyası tutulur:

- **Süreklilik Panosu → Kriz el kitabı (çevrimdışı)** (yönetim seviyesi): tüm onaylı planları tek bir HTML dosyasında indirir. Dosya tarayıcıda açılır ve yazdırılabilir; her planın devreye alma ölçütünü, kapsamını, ekibini, iletişim planını, kapsanan BİA'ları ve hedef sürelerini, kurtarma sırasını ve aşamalara göre adımlarını içerir.
- Tek bir onaylı plan için plan ekranındaki **Çevrimdışı kopya** düğmesi kullanılır (okuma yetkisi yeter).
- Her indirme kayıt geçmişine "dışa aktarım" olarak yazılır. Panodaki **Çevrimdışı kopya** göstergesi son el kitabının tarihini gösterir; kopya `bcm.offline_copy_days` (varsayılan 90) günden eskiyse veya o tarihten sonra yeni bir plan onaylandıysa **yenilenmeli** uyarısı verir.
- Dosyayı kurumun belirlediği platform dışı yerde (ör. şifreli taşınabilir bellek, kriz ekibinin cihazları, basılı nüsha) saklayın.

## Tatbikatlar

**[Tatbikat Programları](#/r/bc_exercise_programs)** (ISO 22301 8.5): dönem (genellikle bir yıl), sorumlu, hedefler ve en az kaç farklı tatbikat türü yapılacağı. Panodaki **+ Tatbikat programı** veya listeden açılır. Program ekranı onaylı planların programdaki kapsamasını (sınanan, planlanan ve **programda tatbikatı olmayan** planlar), tür çeşitliliğini ve çağrı ağacı yanıt oranını gösterir; **+ Tatbikat** programa tatbikat ekler. Programın dönemi dışındaki tarihe tatbikat bağlanmaz; **Kapandı** durumundaki programa tatbikat eklenmez, yalnızca notu güncellenir.

1. **+ Tatbikat planla** (plan ekranının Tatbikatlar sekmesinden): tür (masa başı, adım adım gözden geçirme, simülasyon, işlevsel test, tam ölçekli DR testi, çağrı ağacı), program, senaryo, tarih, hedef kurtarma süresi. Tatbikat yalnızca **onaylı** plana açılır. Hedef boş bırakılırsa planın kapsadığı (geçerli) BİA'ların en kısa hedef kurtarma süresi (RTO) yazılır.
2. **+ Katılımcı**: katılımcı, ekipteki rolü, iletişim yolu, yanıtı (bekleniyor, yanıt verdi, yanıt vermedi, ulaşılamadı) ve yanıt süresi (dakika, yalnızca yanıt verende). Tatbikat ekranı yanıt oranını, ortalama ve en uzun yanıt süresini gösterir. Tatbikat sonuçlanınca katılımcılar değiştirilmez.
3. **Sonuçlandır → Tatbikatı tamamla**: gerçekleşen tarih ve süre, sonuç (başarılı, kısmen başarılı, başarısız), alınan dersler. Gerçekleşen süre hedefi aştıysa sonuç "Başarılı" seçilemez.
4. Sonuç başarılı değilse plan sahibine **"plan gözden geçirilmeli"** bildirimi gider; plan, sahibinin İşlerim ekranında **Tatbikat sonrası gözden geçirilecek planlarım** altında ve plan ekranında uyarı olarak görünür. Plan **Gözden geçirildi** ile (ders plana gerekmiyorsa) veya **Revizyona al** ile (içerik değişecekse) bu listeden çıkar.
5. **+ Bulgu** tatbikattan uyum modülünde bulgu açar ve DÖF akışına bağlar; süreç planın en kısa RTO'lu BİA'sından, şirket plandan önerilir. Bulgu açabilen roller `bcm.exercise_finding_roles` politikasındadır (varsayılan Yönetici, Denetçi ve Tedarikçi Yöneticisi).
6. Planlanan tatbikat yapılmayacaksa **İptal et** deyin ve gerekçeyi yazın (en az 10 karakter). İptal edilen tatbikat silinmez: panoda, GRC Takvimi'nde ("İptal:" önekiyle) ve programda gerekçesiyle görünür. Yeni tarih için yeni tatbikat planlayın.

## Kriz yönetimi

Gerçek bir kesinti veya kriz olduğunda **İş sürekliliği → [Kriz Yönetimi](#/crisis)**:

1. **Kriz ilan et** (Yönetici ve Tedarikçi Yöneticisi): başlık, durum, önem, kriz lideri, etkilenen şirket, ITSM / olay kaydı numarası, devreye alınacak planlar ve plan dışında etkilenen süreçler (onaylı BİA). Seçilen planların adımları görev listesine dönüşür; planların kapsadığı geçerli BİA'lar etkilenen süreçlere kendiliğinden eklenir. **Kriz lideri** listeden kullanıcı adıyla seçilir; boş bırakılırsa ilan eden kişi lider olur. Lider en az Yazma seviyesinde etkin bir kullanıcı olmalıdır.
2. Her görevin **hedef zamanı** ilan (veya görevin eklendiği) an + hedef süredir. Görev sorumlusu bir platform kullanıcısıysa **atama bildirimi** alır (rol adıyla yazılmış sorumluya bildirim gitmez). Hedef zamanı geçen açık görevde gecikme süresi ("0 sa 45 dk gecikti") kırmızı işaretle görünür; sorumluya ve kriz liderine bir kez acil uyarı gider (bildirim iletiminde, yaklaşık 10 dakikada bir denetlenir). Kriz ekranındaki **Geciken görev** kutusu sayıyı gösterir.
3. Görev sorumluları kendi görevlerini **Başladım** ve **Tamamlandı** ile ilerletir (sorumlunun en az Yazma seviyesi olmalı; İzleyici rolündeki kişiler görev ilerletemez). Kriz görevleri sorumlunun İşlerim ekranında hedef zamanıyla görünür.
4. Kriz ekibi ve lider **+ Görev** ile plan dışı görev ekler (yapılacak iş, sorumlu, aşama, hedef süre) ve açık görevi **Yeniden ata** ile başka bir sorumluya verir. **Güncelle** ile kriz lideri devredilir, önem ve durum açıklaması değişir, etkilenen süreçler, şirket, kayıp olayı ve ITSM kaydı güncellenir. Lider devri, önem ve açıklama değişikliği, plan dışı görev ve yeniden atama günlüğe kendiliğinden yazılır.
5. **Etkilenen süreçler** paneli her BİA için RTO geri sayımını gösterir (ilandan itibaren; normale dönüşte durur).
6. Kararlar ve iletişim **değiştirilemez kriz günlüğüne** yazılır (günlüğe kriz ekibi yazar). İletişim kaydında **hedef kitle** (çalışanlar, müşteriler, düzenleyici kurum, basın / kamuoyu, tedarikçiler, diğer) seçilir. Kriz kapandıktan sonra günlüğe yazılmaz; değerlendirme tatbikat kayıtlarında sürer.
7. **Kriz lideri**, yönetim seviyesindeki kriz ekibiyle birlikte kendi krizinde durum geçişlerini yapar, görev ekler, yeniden atar ve görevleri ilerletebilir.
8. Hizmetler kurtarıldığında **Normale dönüşe geç** deyin: **kurtarma süresi** ilandan bu ana kadar ölçülür ve kriz ekranındaki **Kurtarma** kutusunda görünür. Bu adım atlanıp doğrudan kapatılan krizde kurtarma süresi kapanış anına kadar sayılır; **Yeniden etkin** krizi yeniden etkin yapar ve kurtarma zamanını temizler.
9. Ardından **Krizi kapat**. Kapanışta yalnızca olay sonrası rapor ve alınan dersler kaydedilir; bulgu kapanış formunda açılmaz, oluşan tatbikat kaydından **+ Bulgu** ile ayrıca açılır. **Devreye alınan her plan** için ayrı bir "gerçek olay" tatbikatı açılır ve planın tatbikat geçmişine girer: o planın tüm görevleri tamamlandıysa (veya atlandıysa) ve kurtarma süresi planın kapsadığı BİA'ların en kısa hedef kurtarma süresini (RTO) aşmadıysa "Başarılı", aksi hâlde "Kısmen başarılı" sayılır. Kriz ekranındaki **Olay sonrası** bölümü her planın tatbikatına bağlantı verir. Kapanmış krizde **Kayıp olayı / ITSM kaydı** düğmesiyle yalnızca kayıp olayı ve dış kayıt numarası bağlanır (kayıp hesabı olaydan sonra netleşir).

Etkin kriz varken her ekranın üstünde **KRİZ MODU** bandı görünür; banda tıklayarak kriz ekranına dönersiniz.

## Tedarikçi ve CMDB tarafı

- **Firma 360 → Süreklilik** sekmesi tedarikçiye doğrudan veya (CMDB'deki destek veren tedarikçi üzerinden) dolaylı bağımlı BİA'ları, süreçleri, kritikliği, en kısa RTO'yu ve bu BİA'ları kapsayan onaylı planları gösterir.
- CMDB öğesinde **Yedekleme aralığı (saat)** platformda girilen yerel bir alandır (ServiceNow'dan gelmez); BİA'daki RPO ile karşılaştırılır. CI ekranındaki BİA listesi her BİA'nın RTO ve RPO'sunu, yedekleme RPO'yu karşılamıyorsa uyarıyı gösterir.

## İpuçları

- RTO'yu MTPD'den kısa tutun. CMDB'deki uygulama kaydında kurtarma hedefi alanı yoktur; BİA'daki RTO'yu uygulamanın planındaki hedef RTO, adım hedef süreleri ve tatbikatta gerçekleşen kurtarma süresiyle karşılaştırın.
- Kritik tedarikçi bağımlılığı varsa tedarikçinin sözleşmesinde süreklilik ve denetim hakkı maddesi olduğundan emin olun. Sistem sözleşme metnini tutmaz; GRC Sağlık Kontrolü "Kritik / yüksek BİA'ya bağımlı, etkin sözleşmesi olmayan tedarikçiler" kuralıyla sözleşme kaydının varlığını ve geçerliliğini izler, maddeyi sözleşme metninde siz doğrularsınız.
- GRC Sağlık Kontrolü "BİA'sı olmayan ana süreçleri" listeler.
