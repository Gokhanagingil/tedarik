# Tedarikçi Yöneticisi kılavuzu

> Kimler için: tedarikçi ilişkilerini, riskleri ve kişisel veri süreçlerini yöneten kişiler (rol: Tedarikçi Yöneticisi). Bu rol çoğu kurumda veri koruma sorumlusunu (KVKK) da kapsar.

Tedarikçi Yöneticisi yönetim seviyesindeki kayıtları yazar: tedarikçiler, sözleşmeler, ürün ve hizmetler, SLA tanımları, anketler, risk değerlendirme dönemleri, süreklilik planları, veri kaynakları, KVKK kayıtları. Denetim, kontrol testi ve bulgu kayıtlarını **okur ama yazamaz** (bunlar Denetçi ve Yöneticinin işidir); kanıt yükleyebilir, sahibi olduğu düzeltici faaliyeti yürütebilir (başlatır, doğrulamaya gönderir) ve sahibi veya uygulayıcısı olduğu kontrollerin dönemsel icrasını ([Kontrol Görevleri](#/control-tasks)) kaydedebilir.

## Günlük işler

1. **[İşlerim](#/my-work)**: onayınızı bekleyen performans değerlendirmeleri, onay bekleyen VKED ve veri talepleri, ilgili kişi başvurularının süreleri, kişisel veri ihlalleri, gecikmiş değerlendirmeler.
2. **[Değerlendirme takvimi](#/schedule)**: kritiklik seviyesine göre zamanı gelen tedarikçi değerlendirmeleri ve anketler.
3. Kırmızı bantta **KVKK ihlali** görünüyorsa 72 saatlik süre işliyordur; ihlal kaydını hemen açın (aşağıda).

## Tedarikçi yaşam döngüsü

| Adım | Ekran | Not |
|---|---|---|
| Kayıt | Firmalar ve tedarikçiler → Firmalar → **+ Yeni Firma** (ilişki türü: Tedarikçi) | Firma bir kez kaydedilir; aynı firma müşteri veya iş ortağıysa ilişki olarak eklenir. Vergi numarası tekildir. **Kritiklik** (kritik, önemli, standart) performans değerlendirmesi ve anket sıklığını belirler; dayanağını Firma 360 → **Kritiklik belirle** ile kaydedin. |
| Etkinleştirme | Firma 360 → **Durumu değiştir** → Aktif | Varsayılan ön koşullar: ilişki sahibi atanmış ve kritiklik dayanağı belirlenmiş olmalı. |
| Kullanım | Angajmanlar, **[Ürün/hizmet kullanımı](#/usage)** | Hangi birim, hangi ürün/hizmeti, kimin için (iç birim veya müşteri) ve kimin sahipliğinde alıyor. Kullanım ekranı bunu tek tabloda gösterir ve Excel'e indirir. |
| Sözleşme | Sözleşme Referansları | Asıl sözleşme kaynak sistemdedir; burada referans ve tarihler tutulur. Sözleşmenin ayrı sorumlu alanı yoktur: sorumlusu Sorumluluklar'daki **Sözleşme sahibi**, yoksa angajmanın iş sahibi, o da yoksa firmanın ilişki sahibidir. Fesih ihbar son gününden önce sorumluya bildirim gider ve sözleşme İşlerim'e düşer. |
| Hizmet seviyesi | SLA Tanımları, SLA Ölçümleri | Hedef ve dönem (aylık/çeyreklik/yıllık); ölçüm girildiğinde "karşılandı" sistemce hesaplanır. Hedefi tutmayan ölçüm kendiliğinden "SLA ihlali" olayı açar ve iş sahibine bildirilir. |
| Performans | Performans Olayları, Performans Değerlendirmeleri | İhlal, kesinti, eskalasyon ve takdir olayları (referans tedarikçide tekil); kriter bazında puanlı dönemsel değerlendirme ve sonuç kararı. Geliştirme planı, uyarı ve çıkış önerisi kararlarını değerlendiren dışındaki bir Tedarikçi Yöneticisi **Onayla** / **İade et** ile karara bağlar. |
| Memnuniyet | Anket Şablonları, Anket Kampanyaları | Ayrıntı "Tedarikçi yönetimi" kılavuzunda. |
| Çıkış | Firma 360 → **Durumu değiştir** (askıda, çıkış sürecinde, sona erdi) ve **Çıkış kontrol listesi** | Gerekçe yazılır; sona erdirmeyi Yönetici yapar. Kontrol listesi erişim, veri iadesi/imhası, varlık iadesi ve hizmet devrini, açık angajman, sözleşme, SLA, risk ve işleme faaliyetlerini gösterir. Kayıt silinmez; geçmiş korunur. |

Mükerrer açılmış firmayı Yönetici Firma 360 → **Birleştir** ile kalacak firmaya birleştirir. Firmaya tıkladığınızda **Firma 360** açılır: özet ve ilişkiler (önceki dönemlerle), kaynak sistem kimlikleri, angajmanlar, riskler, anketler, sözleşmeler, kişiler, kişisel veri (veri işleyen olduğu işleme faaliyetleri ve DPA durumu) yapay zekâ (sağladığı yapay zekâ sistemleri) ve süreklilik (tedarikçiye bağımlı BİA ve planlar) sekmeleri.

## Riskler

Tedarikçi riski, tedarikçi bağı olan kurumsal risktir; ayrı bir kayıt yoktur. Risk yönetimi → Risk Kaydı'nda tedarikçiyi seçerek risk açın. Değerlendirme, işleme faaliyetleri ve kabul kuralları "Risk yönetimi" kılavuzundadır. Risk iştahını aşan bir riski kabul etmek yalnızca Yöneticinin kararıdır; toleransı aşan risk politika izin vermedikçe kabul edilemez. Sahibi olmadığınız risk işleme faaliyetinin etkinliğini doğrularsınız (**Etkinliği doğrula**) ve [Risk Raporu](#/risk-report)'nu tarihli kaydedersiniz.

## Kişisel veri (KVKK) sorumlulukları

Bu rol KVKK kayıtlarının tamamına yazabilir. Ayrıntı "KVKK ve kişisel veri" kılavuzunda; özet:

- **İlgili kişi başvuruları:** en geç 30 gün içinde sonuçlandırılır. Ad yerine iç referans yazın.
- **Kişisel veri ihlalleri:** tespitten itibaren 72 saat içinde Kurula bildirim kararı verilir; karar gerekçesiz verilemez ve geri alınamaz.
- **VKED (veri koruma etki değerlendirmesi):** hazırlayan onaylayamaz; başka bir yetkili onaylar.
- **İşleme envanteri (VERBİS):** faaliyetlerin eksikleri faaliyet ekranında listelenir; **VERBİS envanteri (Excel)** ile dışa aktarılır.
- **KVKK / GDPR Boşluk Analizi:** madde madde değerlendirme girersiniz; bulgu açmak Denetçi ve Yöneticinin işidir.

## Süreklilik ve dokümanlar

İş sürekliliği planları ve tatbikatlar yönetim seviyesindedir; bu rol planı hazırlayabilir ve tatbikatı yürütebilir. Doküman, BİA ve planı **hazırlayan kişi ve sahibi onaylayamaz** (dört göz).

- Onaylı BİA ve planların gözden geçirme tarihini sistem yazar; içerik değişmeden yeniden değerlendirilen kayıtta **Gözden geçirildi** deyip not yazarsınız.
- **Süreklilik Panosu → Kriz el kitabı (çevrimdışı)** ile tüm onaylı planları tek dosyada indirir, platform dışında saklarsınız. Pano, kopya eskidiğinde veya sonrasında yeni plan onaylandığında "yenilenmeli" uyarısı verir.
- Onaya gönderilen BİA ve planlar size bildirilir; planlar İşlerim'de **Onay bekleyen süreklilik planları** altında görünür. **Onayla** ya da **İade et** (gerekçeyle) dersiniz; hazırladığınız veya sahibi olduğunuz kaydı onaylayamaz, iade edemezsiniz.
- Saklama süresi dolan arşiv dokümanı için **İmha / süre uzatma öner** dersiniz; öneriyi başka bir Tedarikçi Yöneticisi veya Yönetici onaylar ya da reddeder. Başkasının önerisi İşlerim'de **Kararımı bekleyen imha / süre uzatma önerileri** altında görünür.
- **Tatbikat Programları**'nda yıllık programı açar, onaylı planların programdaki kapsamasını izlersiniz. Tatbikattan **+ Bulgu** açabilirsiniz (yetkili roller `bcm.exercise_finding_roles` politikasındadır).
- Kriz ilan edebilir, kriz ekibi olarak durum geçişlerini ve görevleri yönetebilir, plan dışı görev ekleyip görevi yeniden atayabilirsiniz.

## Veri yönetişimi

Veri kaynaklarını, veri alanlarını, saklama kurallarını ve periyodik imhayı yönetirsiniz; toplayıcı ekleyebilir, kalite kuralı tanımlayabilirsiniz. Ayrıntı "Veri yönetişimi" kılavuzunda.

## Yapamadıklarınız

- Denetim açmak, kontrol testi sonucu ve bulgu yazmak (Denetçi/Yönetici).
- Kullanıcı, entegrasyon, politika parametresi, risk iştahı ve risk kriterleri (Yönetici).
- Kontrol kütüphanesini düzenlemek (Yönetici).
- Kendi hazırladığınız kaydı onaylamak.
