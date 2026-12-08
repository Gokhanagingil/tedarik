# İş sürekliliği (ISO 22301)

> Menü: İş sürekliliği. Kimler için: süreç sahipleri, iş sürekliliği koordinatörü, kriz ekibi.

## Akış

```
Süreç → İş etki analizi (BİA) → Süreklilik planı → Tatbikat → Bulgular ve dersler
                                        ↓
                                  Kriz yönetimi (gerçek olay)
```

**[Süreklilik Panosu](#/bcm)** kritik süreçlerin BİA, plan ve tatbikatla karşılanıp karşılanmadığını gösterir. Panoda ayrıca **Gözden geçirmesi geciken** (onaylı BİA ve plan), **Onaylı plan** ve **Çevrimdışı kopya** göstergeleri bulunur.

## İş etki analizi (BİA)

1. **İş Etki Analizleri → + Yeni BİA**: süreç, şirket, birim, sahip.
2. **Etki matrisini düzenle:** kesintinin etkisini zaman aralıklarına göre (1, 4 ve 8 saat; 1 ve 3 gün; 1 ve 2 hafta; 1 ay) ve etki türlerine göre (finansal, operasyonel, müşteri, itibar, yasal) 1–5 puanlayın.
3. **MTPD** (azami tolere edilebilir kesinti süresi) matristen türetilir. **RTO** (kurtarma süresi hedefi) MTPD'yi aşamaz; **RPO** (kabul edilebilir veri kaybı) ve asgari hizmet seviyesini yazın.
4. Bağımlılıklar: kullanılan uygulamalar (CMDB'den), tedarikçiler, personel, konum, hayati kayıtlar.
5. **Onaya gönder**. **Hazırlayan veya sahibi onaylayamaz**; başka bir yetkili **Onayla** der. Kişi kullanıcı adıyla da görünen adıyla da yazılmış olsa aynı kişi sayılır. Onaylı BİA değişecekse **Revizyona al**.
6. **Sonraki gözden geçirme** tarihini sistem yazar: onayda onay gününe gözden geçirme aralığı (politika `bcm.review_months`, varsayılan 12 ay) eklenir. Formdan tarih girilmez.
7. Tarihi gelen BİA İşlerim'e düşer. İçerik değişmeden yeniden değerlendirildiyse kayıt ekranındaki **Onay ve gözden geçirme** bölümünden **Gözden geçirildi** deyin ve en az 10 karakterlik bir not yazın: sonraki tarih bugünden itibaren yeniden hesaplanır, notunuz kayıt geçmişine girer. Bu işlemi BİA sahibi (en az Yazma seviyesi) veya yönetim seviyesindeki bir kullanıcı yapar. İçerik değişecekse **Revizyona al** kullanın.

## Süreklilik planları

**İş Sürekliliği Planları → + Yeni**: tür (iş sürekliliği, BT felaket kurtarma, kriz yönetimi, kriz iletişimi, salgın), kapsam, devreye alma ölçütü, kurtarılacak uygulamalar ve adımlar. Adımlar aşamalara ayrılır: **devreye alma, müdahale, kurtarma, normale dönüş**; her adımın sorumlusu ve hedef süresi vardır.

- Plan da dört gözle onaylanır: hazırlayan ve plan sahibi onaylayamaz.
- **Onaylı plan** içeriği, adımları ve uygulamaları değiştirilmez. İçerik değişecekse **Revizyona al**: yeni kayıt açılmaz; aynı plan taslağa döner, sürüm numarası artar (1.0 → 1.1) ve plan yeniden onaya gider. Önceki onaylı içeriğin ayrı bir kopyası saklanmaz; revizyon, onay ve alan değişiklikleri kaydın işlem izinde görünür. Onaylı planda yalnızca **Bağlı doküman** düğmesiyle doküman bağlantısı güncellenebilir.
- Gözden geçirme tarihi BİA'daki gibi onayda hesaplanır; plan sahibi veya yönetim seviyesindeki bir kullanıcı **Gözden geçirildi** diyerek tarihi yeniler. Tarihi gelen planlar sahibinin İşlerim ekranına düşer.
- **Yürürlükten kalkmış** plan salt okunurdur: alanları, adımları, uygulamaları ve kapsadığı BİA'lar değiştirilmez (kayıt geçmişi için korunur).

### Çevrimdışı kopya (kriz el kitabı)

Kriz anında platforma erişilemeyebilir. Bu yüzden onaylı planların platform dışında saklanan güncel bir kopyası tutulur:

- **Süreklilik Panosu → Kriz el kitabı (çevrimdışı)** (yönetim seviyesi): tüm onaylı planları tek bir HTML dosyasında indirir. Dosya tarayıcıda açılır ve yazdırılabilir; her planın devreye alma ölçütünü, kapsamını, ekibini, iletişim planını, kapsanan BİA'ları ve hedef sürelerini, kurtarma sırasını ve aşamalara göre adımlarını içerir.
- Tek bir onaylı plan için plan ekranındaki **Çevrimdışı kopya** düğmesi kullanılır (okuma yetkisi yeter).
- Her indirme kayıt geçmişine "dışa aktarım" olarak yazılır. Panodaki **Çevrimdışı kopya** göstergesi son el kitabının tarihini gösterir; kopya `bcm.offline_copy_days` (varsayılan 90) günden eskiyse veya o tarihten sonra yeni bir plan onaylandıysa **yenilenmeli** uyarısı verir.
- Dosyayı kurumun belirlediği platform dışı yerde (ör. şifreli taşınabilir bellek, kriz ekibinin cihazları, basılı nüsha) saklayın.

## Tatbikatlar

1. **+ Tatbikat planla**: plan, tür (masa başı, adım adım gözden geçirme, simülasyon, işlevsel test, tam ölçekli DR testi, çağrı ağacı), senaryo, tarih, hedef kurtarma süresi. Hedef boş bırakılırsa planın kapsadığı BİA'ların en kısa hedef kurtarma süresi (RTO) yazılır.
2. Tatbikat günü gerçekleşen süreleri ve gözlemleri girin.
3. **Tatbikatı tamamla**: sonuç (başarılı, kısmen başarılı, başarısız), alınan dersler. Gerçekleşen süre hedefi aştıysa sonuç "Başarılı" seçilemez. Bulgular DÖF'e dönüşür.

## Kriz yönetimi

Gerçek bir kesinti veya kriz olduğunda **İş sürekliliği → [Kriz Yönetimi](#/crisis)**:

1. **Kriz ilan et** (Yönetici ve Tedarikçi Yöneticisi): başlık, durum, önem, kriz lideri ve devreye alınacak planlar. Etkilenen süreçler ayrı bir alan değildir; seçilen planların kapsadığı BİA'lardan (ve onların süreçlerinden) anlaşılır. Seçilen planların adımları görev listesine dönüşür. **Kriz lideri** listeden kullanıcı adıyla seçilir; boş bırakılırsa ilan eden kişi lider olur. Lider en az Yazma seviyesinde etkin bir kullanıcı olmalıdır.
2. Görev sorumluları kendi görevlerini **Başladım** ve **Tamamlandı** ile ilerletir (sorumlunun en az Yazma seviyesi olmalı; İzleyici rolündeki kişiler görev ilerletemez); geçen süre ekranda görünür.
3. Kararlar ve iletişim **değiştirilemez kriz günlüğüne** yazılır (günlüğe kriz ekibi yazar). Kriz kapandıktan sonra günlüğe yazılmaz; değerlendirme tatbikat kayıtlarında sürer.
4. **Kriz lideri**, yönetim seviyesindeki kriz ekibiyle birlikte kendi krizinde durum geçişlerini yapar ve görevleri ilerletebilir.
5. Hizmetler kurtarıldığında **Normale dönüşe geç** deyin: **kurtarma süresi** ilandan bu ana kadar ölçülür ve kriz ekranındaki **Kurtarma** kutusunda görünür. Bu adım atlanıp doğrudan kapatılan krizde kurtarma süresi kapanış anına kadar sayılır; krizi yeniden **Etkin**e almak kurtarma zamanını temizler.
6. Ardından **Krizi kapat**. Kapanışta yalnızca olay sonrası rapor ve alınan dersler kaydedilir; bulgu kapanış formunda açılmaz, oluşan tatbikat kaydından **+ Bulgu** ile ayrıca açılır (tatbikatı yazabilen ve bulgu açabilen rol, yani Yönetici). **Devreye alınan her plan** için ayrı bir "gerçek olay" tatbikatı açılır ve planın tatbikat geçmişine girer: o planın tüm görevleri tamamlandıysa (veya atlandıysa) ve kurtarma süresi planın kapsadığı BİA'ların en kısa hedef kurtarma süresini (RTO) aşmadıysa "Başarılı", aksi hâlde "Kısmen başarılı" sayılır. Kriz ekranındaki **Olay sonrası** bölümü her planın tatbikatına bağlantı verir.

Etkin kriz varken her ekranın üstünde **KRİZ MODU** bandı görünür; banda tıklayarak kriz ekranına dönersiniz.

## İpuçları

- RTO'yu MTPD'den kısa tutun. CMDB'deki uygulama kaydında kurtarma hedefi alanı yoktur; BİA'daki RTO'yu uygulamanın planındaki adım hedef süreleri ve tatbikatta gerçekleşen kurtarma süresiyle karşılaştırın.
- Kritik tedarikçi bağımlılığı varsa tedarikçinin sözleşmesinde süreklilik ve denetim hakkı maddesi olduğundan emin olun. Sistem sözleşme metnini tutmaz; GRC Sağlık Kontrolü "Kritik / yüksek BİA'ya bağımlı, etkin sözleşmesi olmayan tedarikçiler" kuralıyla sözleşme kaydının varlığını ve geçerliliğini izler, maddeyi sözleşme metninde siz doğrularsınız.
- GRC Sağlık Kontrolü "BİA'sı olmayan ana süreçleri" listeler.
