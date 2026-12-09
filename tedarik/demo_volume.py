"""Demo verisinin hacim bölümleri: liste, pano, takvim ve eğilim grafiklerinin dolu görünmesi için 12–18 aya yayılan
geçmiş kayıtlar (denetim geçmişi ve planları, yükümlülükler, sertifikalar, okundu beyanları, erişim gözden geçirmeleri,
kayıp olayları, kişisel veri ihlalleri, öz değerlendirmeler, KRİ geçmişi, işleme faaliyetleri, VKED, ilgili kişi
başvuruları, tatbikat ve kriz geçmişi, anket kampanyaları).

demo_platform.py ile aynı ilkeler: her bölüm boş veritabanında (diğer bölümlerden sonra) ve önceki sürümle yüklenmiş
demoda çalışır; başvurduğu kayıtları adla veya kodla bulur, bulamadığını atlar; bir kez yüklenir. Kayıtlar mümkün olduğunca
kaynağın kurallarından (before_save) geçirilerek yazılır; iş akışı geçişleri mevcut demo bölümlerindeki gibi doğrudan
güncellenir. Kodları sunucu üretir (K-017); geçmiş yıla ait kayıt o yılın sayacından numara alır. Tüm veriler sentetiktir;
kişi ve kurum adları kurgudur.
"""
import json
import random
from datetime import date, timedelta

from .auth import Principal
from .db import one, rows

PEOPLE = ["okan.yildiz", "mehmet.kaya", "kerem.aksoy", "zeynep.demir", "deniz.koc", "ayse.yilmaz"]
UNIT_OF = {"okan.yildiz": "Bilgi Güvenliği", "mehmet.kaya": "BT Altyapı ve Operasyon", "kerem.aksoy": "Operasyon",
           "zeynep.demir": "Müşteri Hizmetleri", "deniz.koc": "Uygulama Geliştirme", "ayse.yilmaz": "Satın Alma"}

PASS_DETAILS = ["Örneklemdeki 25 kayıtta istisna bulunmadı; onay ve zaman damgaları tutarlı.",
                "Kontrol tasarımı ve işleyişi örneklemde doğrulandı; kanıt dosyası incelendi.",
                "Dönem boyunca kontrol çıktıları eksiksiz; sahibiyle görüşülerek doğrulandı.",
                "Sistem raporu ile kaynak kayıtlar mutabık; sapma yok."]
FAIL_DETAILS = ["Örneklemdeki kayıtların bir kısmında onay adımı atlanmış.",
                "Kontrol çıktısı iki dönem üretilmemiş; telafi edici kayıt bulunamadı.",
                "Eşik aşımlarında eskalasyon süresi hedefin üzerinde.",
                "Kayıtların bir kısmında sorumlu ataması yok; kapanış kanıtı eksik.",
                "Prosedürdeki adım ile uygulama arasında fark var; kayıtlar prosedürü yansıtmıyor."]
WORKPAPERS = [
    ("Kontrol tasarımının değerlendirilmesi", "Kontrolün riski karşılayacak biçimde tasarlandığını doğrulamak.",
     "1. Prosedür ve süreç tanımı incelendi.\n2. Kontrol sahibiyle yürüyüş testi yapıldı.\n3. Tasarım boşlukları not edildi.",
     "Süreç tanımı ve son revizyon", 1),
    ("Dönemsel işleyiş testi", "Kontrolün dönem boyunca tutarlı işlediğini doğrulamak.",
     "1. Dönem kayıtlarından rastgele örnek seçildi.\n2. Her örnekte onay, zaman damgası ve kanıt incelendi.\n"
     "3. Sapmalar sahibiyle doğrulandı.", "Son iki çeyreğin kayıtları", 25),
    ("Yeniden uygulama (re-performance)", "Kontrolü denetçi olarak yeniden uygulayıp sonucu karşılaştırmak.",
     "1. Kaynak sistemden bağımsız rapor alındı.\n2. Kontrol adımları denetçi tarafından yeniden uygulandı.\n"
     "3. Sonuçlar kontrol çıktısıyla karşılaştırıldı.", "Bağımsız sistem raporu", 15),
    ("Önceki bulguların izlenmesi", "Önceki denetim bulgularına ait düzeltici faaliyetlerin etkinliğini doğrulamak.",
     "1. Önceki bulgu ve DÖF listesi alındı.\n2. Kapanış kanıtları incelendi.\n3. Yeniden test yapıldı.",
     "Önceki denetimin bulguları", 8),
]

# anahtar, ad, tür, [(standart, [madde])], [süreç], başlangıç (gün önce; eksi = gelecekte), bitiş, durum, görüş,
# hata oranı, denetim evrenindeki karşılığı, ek
AUDITS = [
    ("iso20000", "ISO/IEC 20000-1:2018 hizmet yönetim sistemi iç denetimi", "internal",
     [("ISO/IEC 20000-1", ["8.1", "8.2.4", "8.2.5", "8.3.3", "8.6.1", "8.6.3", "9.1", "9.2", "10.1"])],
     ["Olay Yönetimi", "Problem Yönetimi", "Hizmet Seviyesi Yönetimi"], 560, 548, "closed", "effective", 0.12,
     "Olay Yönetimi", {}),
    ("cis", "CIS Controls v8.1 güvenlik kontrol değerlendirmesi", "internal",
     [("CIS Controls", ["1.1", "1.2", "2.1", "4.1", "4.8", "5.1", "6.1", "6.3", "8.1", "8.2"])],
     ["Bilgi Güvenliği", "Varlık Yönetimi"], 470, 458, "closed", "partially_effective", 0.3,
     "Demo Teknoloji A.Ş. — genel BT kontrolleri", {}),
    ("kvkk", "KVKK ve GDPR kişisel veri güvenliği denetimi", "internal",
     [("KVKK", ["md. 9", "md. 12"]), ("GDPR", ["Art. 28", "Art. 32", "Art. 33", "Art. 46"])], ["Bilgi Güvenliği"],
     420, 409, "closed", "partially_effective", 0.35, "KVKK uyum programı", {}),
    ("cert", "ISO/IEC 27001 gözetim denetimi (belgelendirme kuruluşu)", "certification",
     [("ISO/IEC 27001", ["A.5.19", "A.5.20", "A.5.21", "A.5.22", "A.5.23", "A.5.31", "A.5.34"])], ["Bilgi Güvenliği"],
     380, 377, "closed", "effective", 0.0, "Bilgi güvenliği yönetim sistemi (ISO/IEC 27001)",
     {"lead": "Örnek Belgelendirme A.Ş. (baş denetçi)"}),
    ("change", "Değişiklik ve sürüm yönetimi süreç denetimi", "internal",
     [("ISO/IEC 20000-1", ["8.5.1", "8.5.1.1", "8.5.1.2", "8.5.1.3", "8.5.2", "8.5.3"])],
     ["Değişiklik Yönetimi", "Sürüm ve Dağıtım Yönetimi"], 250, 238, "closed", "partially_effective", 0.3,
     "Değişiklik Yönetimi", {}),
    ("access", "Erişim yönetimi denetimi", "internal", [("CIS Controls", ["5.1", "6.1", "6.3", "6.5"])],
     ["Kimlik ve Erişim Yönetimi"], 200, 190, "cancelled", None, 0, "Kimlik ve Erişim Yönetimi", {}),
    ("bcm", "Hizmet sürekliliği ve yedekleme denetimi", "internal",
     [("ISO/IEC 20000-1", ["8.7.2", "8.7.3.2", "8.7.3.3"]), ("CIS Controls", ["11.1", "11.2", "11.3", "11.5"])],
     ["Hizmet Sürekliliği", "Kapasite Yönetimi"], 150, 138, "completed", "partially_effective", 0.4,
     "Hizmet Sürekliliği", {}),
    ("supplier", "uzaktan tedarikçi denetimi", "supplier",
     [("ISO/IEC 27001", ["A.5.19", "A.5.20", "A.5.21", "A.5.22"])], ["Tedarikçi Yönetimi"], 105, 101, "completed",
     "partially_effective", 0.25, None, {"supplier": 1}),
    ("external", "Bağımsız dış denetim: BT genel kontrolleri", "external",
     [("ISO/IEC 20000-1", ["8.6.1", "8.6.3"]), ("CIS Controls", ["5.1", "6.1", "6.3", "6.5"])],
     ["Kimlik ve Erişim Yönetimi", "Olay Yönetimi"], 75, 62, "completed", "effective", 0.1,
     "Demo Ödeme Hizmetleri A.Ş. — genel BT kontrolleri",
     {"company": "Demo Ödeme Hizmetleri A.Ş.", "lead": "Kurgu Bağımsız Denetim A.Ş. (sorumlu denetçi)"}),
    ("vuln", "Zafiyet ve yama yönetimi denetimi", "internal", [("CIS Controls", ["7.1", "7.2", "7.3", "7.5"])],
     ["Zafiyet Yönetimi"], 9, -12, "in_progress", None, 0.35, "Zafiyet Yönetimi", {}),
    ("incident", "Olay ve problem yönetimi süreç denetimi", "internal",
     [("ISO/IEC 20000-1", ["8.6.1", "8.6.3"]), ("CIS Controls", ["17.1", "17.2"])],
     ["Olay Yönetimi", "Problem Yönetimi", "Major Incident Yönetimi"], -35, -48, "planned", None, 0, "Problem Yönetimi", {}),
    ("onsite", "yerinde tedarikçi denetimi", "supplier", [("ISO/IEC 27001", ["A.5.19", "A.5.20", "A.5.22"])],
     ["Tedarikçi Yönetimi"], -62, -64, "planned", None, 0, None, {"supplier": 2}),
    ("recert", "ISO/IEC 27001 yeniden belgelendirme denetimi", "certification",
     [("ISO/IEC 27001", ["A.5.19", "A.5.20", "A.5.21", "A.5.22", "A.5.23", "A.5.31", "A.5.34"])], ["Bilgi Güvenliği"],
     -40, -44, "planned", None, 0, "Bilgi güvenliği yönetim sistemi (ISO/IEC 27001)",
     {"lead": "Örnek Belgelendirme A.Ş. (baş denetçi)"}),
]

# ad, tür, süreç adı, şirket adı, birim adı, doğal puan, sıklık (ay)
UNIVERSE = [
    ("Kimlik ve Erişim Yönetimi", "process", "Kimlik ve Erişim Yönetimi", None, None, 5, 12),
    ("Zafiyet Yönetimi", "process", "Zafiyet Yönetimi", None, None, 4, 12),
    ("Hizmet Sürekliliği", "process", "Hizmet Sürekliliği", None, None, 4, 12),
    ("Problem Yönetimi", "process", "Problem Yönetimi", None, None, 3, 24),
    ("Sürüm ve Dağıtım Yönetimi", "process", "Sürüm ve Dağıtım Yönetimi", None, None, 3, 24),
    ("Uyum Yönetimi", "process", "Uyum Yönetimi", None, None, 3, 24),
    ("Finans ve Muhasebe", "process", "Finans ve Muhasebe", None, None, 4, 12),
    ("KVKK uyum programı", "other", None, None, "Hukuk ve Uyum", 4, 12),
    ("SAP S/4HANA (ERP) uygulama kontrolleri", "application", None, "Demo Teknoloji A.Ş.", None, 4, 12),
    ("Ödeme ağ geçidi uygulama kontrolleri", "application", None, "Demo Ödeme Hizmetleri A.Ş.", None, 5, 12),
    ("Satın Alma birimi", "org_unit", None, None, "Satın Alma", 3, 24),
]

# başlık, kaynak türü, kaynak, madde, düzenleyici, kritiklik, özet, [kontrol adı parçası], [(standart, madde)], süreç,
# uygulanabilirlik, durum, yürürlük (gün önce), gözden geçirme (gün sonra; eksi = gecikmiş), yaptırım
OBLIGATIONS = [
    ("Kişisel veri işleme envanterinin hazırlanması", "law", "6698 sayılı KVKK ve Veri Sorumluları Sicili Yönetmeliği",
     "Madde 16 ve Yönetmelik md. 5", "kvkk", "high", "Veri sorumlusu kişisel veri işleme envanterini hazırlar ve sicile "
     "kayıtlı bilgilerle tutarlı tutar (özet).", [], [("KVKK", "md. 12")], "Uyum Yönetimi", "applicable", "active", 900, 40,
     "İdari para cezası (Kanun md. 18)"),
    ("Aydınlatma yükümlülüğü", "law", "6698 sayılı KVKK ve Aydınlatma Yükümlülüğü Tebliği", "Madde 10", "kvkk", "high",
     "Kişisel veri elde edilirken veri sorumlusunun kimliği, işleme amacı, aktarım ve hukuki sebep bildirilir (özet).", [],
     [], "Satış ve Sipariş Yönetimi", "applicable", "active", 900, 75, "İdari para cezası (Kanun md. 18)"),
    ("İlgili kişi başvurularının 30 gün içinde yanıtlanması", "law", "6698 sayılı KVKK ve Başvuru Usul Tebliği", "Madde 13",
     "kvkk", "high", "Başvurular en geç 30 gün içinde ücretsiz sonuçlandırılır; ret gerekçeli bildirilir (özet).", [],
     [], "Uyum Yönetimi", "applicable", "active", 900, 20, None),
    ("Kişisel verilerin silinmesi, yok edilmesi veya anonim hâle getirilmesi", "regulation",
     "Kişisel Verilerin Silinmesi, Yok Edilmesi veya Anonim Hale Getirilmesi Hakkında Yönetmelik", "Madde 11",
     "kvkk", "medium", "Saklama ve imha politikası hazırlanır; periyodik imha en geç 6 ayda bir yapılır (özet).",
     ["Merkezi log saklama"], [], "Bilgi Güvenliği", "applicable", "active", 900, -12, None),
    ("Bilgi sistemlerinde kimlik doğrulama ve erişim yönetimi", "regulation",
     "Bankaların Bilgi Sistemleri ve Elektronik Bankacılık Hizmetleri Hakkında Yönetmelik", "Kimlik doğrulama hükümleri",
     "bddk", "critical", "Ayrıcalıklı erişimler sınırlandırılır, çok faktörlü doğrulama ve periyodik gözden geçirme "
     "uygulanır (Demo Banka A.Ş. sözleşmesiyle üstlenilen) (özet).",
     ["İmtiyazlı hesaplarda MFA", "Yönetici hesaplarına erişim"], [("ISO/IEC 27001", "A.5.22")], "Kimlik ve Erişim Yönetimi",
     "applicable", "active", 700, 60, "Sözleşmesel cezai şart ve hizmet sözleşmesinin feshi"),
    ("Bilgi sistemleri iş sürekliliği ve felaket kurtarma", "regulation",
     "Bankaların Bilgi Sistemleri ve Elektronik Bankacılık Hizmetleri Hakkında Yönetmelik", "İş sürekliliği hükümleri",
     "bddk", "high", "Kritik hizmetler için felaket kurtarma merkezi, yıllık test ve RTO/RPO hedefleri (özet).",
     ["geri yükleme testi", "Yedekleme başarısız"], [("ISO/IEC 20000-1", "8.7.2")], "Hizmet Sürekliliği", "applicable",
     "active", 700, 35, None),
    ("Ödeme hizmetlerinde olay bildirimi", "regulation",
     "Ödeme ve Elektronik Para Kuruluşlarının Bilgi Sistemleri Yönetimine İlişkin Yönetmelik", "Olay yönetimi hükümleri",
     "tcmb", "high", "Önemli bilgi güvenliği olayları belirlenen süre içinde Merkez Bankasına bildirilir (özet).",
     ["Güvenlik olayı bildirim", "P1/P2 olaylarında"], [], "Ödeme İşlemleri", "applicable", "active", 600, 90, None),
    ("Ödeme sistemlerinde dış hizmet alımı bildirimi", "regulation",
     "Ödeme ve Elektronik Para Kuruluşlarının Bilgi Sistemleri Yönetimine İlişkin Yönetmelik", "Dış hizmet hükümleri",
     "tcmb", "medium", "Kritik dış hizmet alımı öncesi risk değerlendirmesi yapılır ve kayıt altına alınır (özet).",
     ["Kritik tedarikçi sözleşmelerinde"], [("ISO/IEC 27001", "A.5.19")], "Tedarikçi Yönetimi", "applicable", "active",
     600, 150, None),
    ("Bilgi sistemleri bağımsız denetimi", "communique", "SPK Bilgi Sistemleri Yönetimi Tebliği (VII-128.9)",
     "Bağımsız denetim hükümleri", "spk", "medium", "Grup şirketinin halka açık iştiraki için bilgi sistemleri "
     "denetimi yapılır; bulgular yönetim kuruluna raporlanır (özet).", ["İç denetim bağımsızlığı"], [],
     "İç Denetim ve İyileştirme", "under_review", "active", 500, 25, None),
    ("Elektronik haberleşme sektöründe ağ ve bilgi güvenliği", "regulation",
     "Elektronik Haberleşme Sektöründe Ağ ve Bilgi Güvenliği Yönetmeliği", "Genel hükümler", "btk", "low",
     "Yalnızca işletmeci lisansı olan grup şirketleri için geçerlidir; mevcut yapıda kapsam dışıdır (özet).", [], [],
     None, "not_applicable", "active", 800, 300, None),
    ("Şüpheli işlem bildirimi ve kayıtların saklanması", "law", "5549 sayılı Kanun ve ilgili yönetmelik",
     "Madde 4 ve 8", "masak", "critical", "Şüpheli işlemler bildirilir; işlem belgeleri 8 yıl saklanır (özet).",
     ["Dynamics sipariş dönüşümlerinin"], [], "Ödeme İşlemleri", "applicable", "active", 900, 110,
     "İdari para cezası ve adli yaptırım"),
    ("İşyerinde iş sağlığı ve güvenliği risk değerlendirmesi", "law", "6331 sayılı İş Sağlığı ve Güvenliği Kanunu",
     "Madde 10", "sgk", "medium", "İşveren risk değerlendirmesi yapar veya yaptırır; tehlike sınıfına göre yenilenir (özet).",
     [], [], "İnsan Kaynakları", "applicable", "active", 900, 140, None),
    ("Elektronik defter ve belge saklama", "communique", "Vergi Usul Kanunu Genel Tebliği (e-Defter)", "İlgili hükümler",
     "other", "medium", "e-Defter ve e-Fatura kayıtları mevzuattaki süre boyunca bütünlüğü korunarak saklanır (özet).",
     ["Merkezi log saklama"], [], "Finans ve Muhasebe", "applicable", "active", 900, 200, None),
    ("Müşteri verilerinin Türkiye'de barındırılması", "contract", "Demo Banka A.Ş. hizmet sözleşmesi", "Ek-4 madde 2",
     "customer", "critical", "Müşteri verileri ve yedekleri yalnızca Türkiye'deki veri merkezlerinde tutulur "
     "(sentetik sözleşme).", ["Bulut tedarikçilerinde veri yerleşimi"], [("ISO/IEC 27001", "A.5.23")],
     "Tedarikçi Yönetimi", "applicable", "active", 450, 45, "Sözleşmesel cezai şart"),
    ("Kritik olayların 1 saat içinde bildirilmesi", "contract", "Örnek Sigorta A.Ş. çerçeve sözleşmesi", "Madde 7.2",
     "customer", "high", "P1 olaylar 1 saat içinde müşteri irtibat kişisine bildirilir (sentetik sözleşme).",
     ["Major Incident paydaş iletişimi", "P1/P2 olaylarında"], [], "Major Incident Yönetimi", "applicable", "active",
     400, 80, "Hizmet kredisi"),
    ("Mağaza sistemlerinde yama ve destek süresi", "contract", "Kurgu Perakende A.Ş. işletim sözleşmesi", "Ek-1 madde 3",
     "customer", "medium", "Desteklenen işletim sistemi sürümleri kullanılır; kritik yamalar 30 günde uygulanır "
     "(sentetik sözleşme).", ["Kritik güvenlik yamalarının"], [], "Zafiyet Yönetimi", "applicable", "active", 300, -5,
     None),
    ("ISO/IEC 27001 belgesinin geçerliliğinin sürdürülmesi", "standard", "ISO/IEC 27001:2022", "Madde 9.2 ve 9.3",
     "other", "high", "Yıllık iç denetim ve yönetim gözden geçirmesi yapılır; gözetim denetimleri zamanında tamamlanır.",
     ["İç denetim bağımsızlığı"], [("ISO/IEC 27001", "A.5.31")], "İç Denetim ve İyileştirme", "applicable", "active",
     1000, 70, None),
    ("Bilgi güvenliği politikasının yıllık gözden geçirilmesi", "internal", "Bilgi Güvenliği Politikası", "Bölüm 9",
     "other", "medium", "Politika yılda en az bir kez gözden geçirilir ve tüm çalışanlardan okundu beyanı alınır.",
     [], [], "Bilgi Güvenliği", "applicable", "active", 420, 15, None),
    ("Tedarikçi performans değerlendirmelerinin yıllık yapılması", "internal", "Tedarikçi Yönetimi Politikası", "Bölüm 6",
     "other", "medium", "Kritik ve önemli tedarikçiler yılda en az bir kez değerlendirilir.",
     ["Kritik tedarikçi performans değerlendirmeleri"], [], "Tedarikçi Yönetimi", "applicable", "active", 500, 120, None),
    ("Kâğıt ortamdaki müşteri formlarının 10 yıl saklanması", "internal", "Eski Kayıt Saklama Talimatı (2019)", "Madde 4",
     "other", "low", "Dijital arşive geçişle yürürlükten kaldırıldı; yerine Saklama ve İmha Politikası geçerlidir.", [], [],
     None, "applicable", "retired", 2000, -400, None),
]

LOSSES = [
    ("Kart işlem sisteminde 45 dakikalık kesinti", "systems", 520, 185000, 0, "Ödeme İşlemleri", "BT Altyapı ve Operasyon", True),
    ("Hatalı kur tablosuyla fiyatlandırılan siparişler", "execution_process", 505, 42000, 15000, "Satış ve Sipariş Yönetimi", "Finans", False),
    ("Çalışan tarafından yetkisiz indirim tanımlanması", "internal_fraud", 490, 67000, 40000, "Satış ve Sipariş Yönetimi", "Operasyon", False),
    ("Kimlik avı e-postasıyla ele geçirilen kullanıcı hesabı (önlendi)", "external_fraud", 470, 0, 0, "Bilgi Güvenliği", "Bilgi Güvenliği", False),
    ("Veri merkezi UPS arızası", "physical_assets", 455, 38000, 30000, "Hizmet Sürekliliği", "BT Altyapı ve Operasyon", True),
    ("Müşteri sözleşmesindeki SLA taahhüdü nedeniyle cezai şart", "clients_products", 430, 120000, 0, "Hizmet Seviyesi Yönetimi", "Müşteri Hizmetleri", False),
    ("İş sağlığı ve güvenliği denetiminde idari para cezası", "employment", 410, 28500, 0, "İnsan Kaynakları", "İnsan Kaynakları", False),
    ("Yanlış hesaba yapılan tedarikçi ödemesi", "execution_process", 395, 215000, 215000, "Finans ve Muhasebe", "Finans", False),
    ("DDoS saldırısı nedeniyle müşteri portalına erişilememesi", "external_fraud", 372, 76000, 0, "Bilgi Güvenliği", "Bilgi Güvenliği", True),
    ("Lisans uyumsuzluğu nedeniyle üretici denetim bedeli", "execution_process", 350, 310000, 0, "Varlık Yönetimi", "Satın Alma", False),
    ("Yedeği alınmayan veritabanında kayıt kaybı", "systems", 330, 54000, 0, "Hizmet Sürekliliği", "BT Altyapı ve Operasyon", True),
    ("Çağrı merkezinde yetkisiz müşteri bilgisi sorgulama", "internal_fraud", 315, 12000, 0, "Satış ve Sipariş Yönetimi", "Müşteri Hizmetleri", False),
    ("Toplu e-postada yanlış ek gönderimi (önlendi)", "execution_process", 300, 0, 0, "Bilgi Güvenliği", "Müşteri Hizmetleri", False),
    ("Tedarikçinin iflası nedeniyle yarım kalan entegrasyon projesi", "execution_process", 288, 450000, 90000, "Tedarikçi Yönetimi", "Satın Alma", False),
    ("Depremde Ankara ofisinde hasar", "physical_assets", 270, 95000, 80000, "Hizmet Sürekliliği", "Operasyon", False),
    ("Hatalı yapılandırma değişikliğiyle kapanan ödeme kanalı", "systems", 255, 132000, 0, "Değişiklik Yönetimi", "Uygulama Geliştirme", True),
    ("Sahte fatura ile ödeme girişimi (önlendi)", "external_fraud", 240, 0, 0, "Finans ve Muhasebe", "Finans", False),
    ("Eski çalışanın açtığı işe iade davası tazminatı", "employment", 228, 84000, 0, "İnsan Kaynakları", "İnsan Kaynakları", False),
    ("Kişisel veri ihlali nedeniyle idari para cezası", "clients_products", 212, 175000, 0, "Bilgi Güvenliği", "Hukuk ve Uyum", False),
    ("Bulut sağlayıcının bölgesel kesintisi", "systems", 196, 98000, 45000, "Hizmet Sürekliliği", "BT Altyapı ve Operasyon", True),
    ("Gece işleminde mükerrer çalışan toplu ödeme dosyası", "execution_process", 180, 64000, 64000, "Ödeme İşlemleri", "Operasyon", True),
    ("Sunucu odasında su sızıntısı", "physical_assets", 165, 22000, 0, "Hizmet Sürekliliği", "BT Altyapı ve Operasyon", False),
    ("Müşteri verisi içeren raporun yanlış kişiye gönderilmesi", "clients_products", 150, 15000, 0, "Satış ve Sipariş Yönetimi", "Müşteri Hizmetleri", False),
    ("Zararlı yazılım bulaşmış dizüstü bilgisayar (karantinaya alındı)", "external_fraud", 138, 0, 0, "Bilgi Güvenliği", "Bilgi Güvenliği", True),
    ("Sertifika süresinin dolmasıyla API kesintisi", "systems", 125, 47000, 0, "Değişiklik Yönetimi", "Uygulama Geliştirme", True),
    ("Kampanya kurgusundaki hata nedeniyle fazla indirim", "execution_process", 110, 58000, 0, "Satış ve Sipariş Yönetimi", "Operasyon", False),
    ("Tedarikçi çalışanının yetkisiz veri kopyalaması", "external_fraud", 88, 35000, 35000, "Tedarikçi Yönetimi", "Bilgi Güvenliği", False),
    ("Kampanya gününde kapasite yetersizliğinden yavaşlama", "systems", 52, 72000, 0, "Kapasite Yönetimi", "BT Altyapı ve Operasyon", True),
    ("Yanlış teslim adresi nedeniyle iade maliyeti", "execution_process", 33, 9500, 0, "Satış ve Sipariş Yönetimi", "Operasyon", False),
    ("Yetkisiz kişinin veri merkezine girişi (önlendi)", "physical_assets", 21, 0, 0, "Bilgi Güvenliği", "Bilgi Güvenliği", False),
    ("Hatalı vergi beyannamesi nedeniyle gecikme faizi", "execution_process", 12, 18700, 0, "Finans ve Muhasebe", "Finans", False),
    ("Kritik tedarikçide grev nedeniyle hizmet aksaması", "employment", 6, 41000, 0, "Tedarikçi Yönetimi", "Satın Alma", False),
]
ROOT_CAUSES = {
    "systems": "Değişiklik öncesi etki analizi ve izleme eşikleri yetersizdi; otomatik geri dönüş kuruldu.",
    "execution_process": "Süreç adımında ikinci göz kontrolü yoktu; onay adımı eklendi ve eğitim verildi.",
    "internal_fraud": "Yetki matrisi görevler ayrılığını sağlamıyordu; roller ayrıştırıldı ve izleme raporu eklendi.",
    "external_fraud": "Farkındalık ve teknik filtreleme birlikte çalıştı; kural seti güncellendi.",
    "physical_assets": "Bakım sözleşmesi ve sensör kapsamı yetersizdi; önleyici bakım takvimi güncellendi.",
    "clients_products": "Sözleşme ve iletişim adımlarında kontrol listesi kullanılmıyordu; şablon güncellendi.",
    "employment": "İK süreçlerinde mevzuat takibi zayıftı; hukuk birimiyle aylık gözden geçirme başladı.",
}

# ad, risk başlığı, birim, yön, sarı, kırmızı, sahip, başlangıç değeri, aylık eğilim, gürültü, ondalık, sıklık, MCP
KRIS = [
    ("Kritik yamaların ortalama uygulanma süresi", "Kritik yamaları geçilmemiş sistemler — Demo Teknoloji A.Ş.", "gün",
     "higher_worse", 20, 30, "okan.yildiz", 14, 0.8, 2.5, 0, "monthly", True),
    ("Destek dışı işletim sistemli sunucu sayısı", "İşletim sistemi destek süresi bitmiş sunucular — Demo Teknoloji A.Ş.",
     "adet", "higher_worse", 10, 20, "okan.yildiz", 27, -1.2, 1.5, 0, "monthly", True),
    ("Acil değişikliklerin toplam değişikliğe oranı", "Yetkisiz üretim değişikliği", "%", "higher_worse", 8, 12,
     "mehmet.kaya", 6.5, 0.15, 1.4, 1, "monthly", True),
    ("P1 olayların ortalama çözüm süresi", "Yapay zekâ destekli olay sınıflandırma ile çözüm süresinin kısalması", "saat",
     "higher_worse", 4, 6, "zeynep.demir", 5.2, -0.12, 0.5, 1, "monthly", True),
    ("Gecikmiş düzenleyici rapor sayısı", "Düzenleyici raporların gecikmesi", "adet", "higher_worse", 1, 2, "selin.aydin",
     0, 0.15, 0.9, 0, "quarterly", False),
    ("Kilit BT personeli yıllık devir oranı", "Bulut dönüşümünde yetkin personel eksikliği", "%", "higher_worse", 12, 18,
     "selin.aydin", 9, 0.45, 1.2, 1, "monthly", False),
    ("Lisans bütçesinde kur kaynaklı sapma", "Kur artışının lisans maliyetlerine etkisi", "%", "higher_worse", 10, 20,
     "ayse.yilmaz", 4, 0.9, 2.0, 1, "monthly", False),
    ("Saklama süresi aşılmış kayıt sayısı", "Kişisel verilerin saklama süresinin aşılması", "bin kayıt", "higher_worse",
     50, 100, "okan.yildiz", 120, -6.5, 9, 0, "monthly", True),
    ("Kart işlem sistemi aylık kullanılabilirlik", "Kart işlem sisteminde sözleşmesel RTO'nun aşılması", "%",
     "lower_worse", 99.9, 99.5, "kerem.aksoy", 99.95, -0.01, 0.06, 2, "monthly", True),
    ("Poliçe veritabanı doluluk oranı", "Poliçe sistemi veritabanı kapasite yetersizliği", "%", "higher_worse", 80, 90,
     "mehmet.kaya", 66, 1.3, 1.5, 1, "monthly", True),
    ("İmzasız yazılım bileşeniyle yayımlanan sürüm sayısı", "Tedarik zincirinde yazılım bileşeni bütünlüğünün bozulması",
     "adet", "higher_worse", 2, 4, "deniz.koc", 4, -0.25, 1.0, 0, "monthly", False),
    ("Geri yükleme testi başarı oranı", "Yedekten geri dönüş", "%", "lower_worse", 95, 90, "mehmet.kaya", 93, 0.35, 2.0,
     1, "monthly", True),
    ("Destek dışı mağaza sistemi oranı", "Mağaza sistemlerinde destek dışı işletim sistemi", "%", "higher_worse", 15, 25,
     "mehmet.kaya", 31, -0.9, 1.8, 1, "monthly", False),
    ("Dolandırıcılık nedeniyle iade edilen işlem tutarı", "Ödeme işlemlerinde dolandırıcılık artışı", "bin TL",
     "higher_worse", 250, 400, "ayse.yilmaz", 180, 9, 35, 0, "monthly", True),
]

# başlık, sistem, kontrol adı parçası, gözden geçiren, son tarih (gün; eksi = geçmiş), durum, başlatma (gün önce),
# tamamlanma (gün önce), hesap havuzu
ACCESS_REVIEWS = [
    ("SAP S/4HANA kritik roller — birinci yarıyıl", "SAP S/4HANA Üretim (kritik roller)", "Yönetici hesaplarına erişim",
     "okan.yildiz", -170, "completed", 200, 172, "sap"),
    ("Oracle veritabanları DBA hesapları — üçüncü çeyrek", "Oracle veritabanları (DBA yetkileri)",
     "Yönetici hesaplarına erişim", "mehmet.kaya", -75, "completed", 95, 78, "oracle"),
    ("Tedarikçi VPN hesapları — üçüncü çeyrek", "Uzak erişim VPN (tedarikçi hesapları)",
     "Tedarikçi personeli erişimlerinin", "okan.yildiz", -60, "completed", 80, 64, "vpn"),
    ("ServiceNow yönetici rolleri — yıllık", "ServiceNow ITSM (admin ve itil_admin rolleri)",
     "Yönetici hesaplarına erişim", "zeynep.demir", -6, "open", 25, None, "snow"),
    ("Güvenlik duvarı yönetim konsolu — dördüncü çeyrek", "Güvenlik duvarı yönetim konsolu", "Yönetici hesaplarına erişim",
     "okan.yildiz", 12, "open", 4, None, "firewall"),
    ("Bulut abonelikleri sahip ve katkıda bulunan rolleri", "Bulut abonelikleri (Owner/Contributor)",
     "Yönetici hesaplarına erişim", "kerem.aksoy", 30, "draft", None, None, "cloud"),
    ("Ödeme ağ geçidi operasyon paneli — dördüncü çeyrek", "Ödeme ağ geçidi operasyon paneli",
     "Yönetici hesaplarına erişim", "kerem.aksoy", 20, "open", 7, None, "payment"),
]
# hesap, kişi, yetki, son giriş (gün önce), tamamlanmış gözden geçirmedeki karar, açıklama
ACCOUNTS = {
    "sap": [("SAP_BASIS01", "Murat Ergin", "SAP_ALL (sistem yönetimi)", 2, "keep", None),
            ("FI_ONAY_02", "Ayla Çetin", "Muhasebe kaydı onayı (F_BKPF_BUK)", 1, "keep", None),
            ("MM_SATIN_05", "Ayşe Yılmaz", "Satın alma siparişi (ME21N)", 3, "keep", None),
            ("SD_SATIS_11", "Burak Aydemir", "Sipariş girişi (VA01)", 1, "keep", None),
            ("HR_BORDRO_03", "Nazlı Er", "Özlük bilgisi bakımı (PA30)", 4, "keep", None),
            ("RFC_ENTEG", "Entegrasyon hizmet hesabı", "Sistemler arası çağrı (S_RFC)", 0, "modify",
             "Yalnızca gerekli fonksiyon gruplarıyla sınırlansın"),
            ("FIREFIGHTER1", "Acil durum hesabı", "SAP_ALL (acil durum)", 46, "keep", "Kasada; her kullanım kayıt altında"),
            ("DEV_TEST04", "Gizem Önal", "Üretimde program çalıştırma (SE38)", 12, "revoke", "Geliştiriciye üretimde gerek yok"),
            ("ESKI_DANISMAN7", "Ayrılan danışman", "SAP_ALL", 140, "revoke", "Proje bitti; hesap kapatılmalı"),
            ("FI_RAPOR_09", "Tuncay Bilgin", "Mali rapor görüntüleme", 9, "keep", None)],
    "oracle": [("SYS", "Sistem hesabı (parola kasasında)", "SYSDBA", 30, "keep", "Kasadan kontrollü kullanım"),
               ("A_YALCIN_DBA", "Ahmet Yalçın", "DBA", 1, "keep", None),
               ("M_KAYA_DBA", "Mehmet Kaya", "DBA", 5, "keep", None),
               ("APP_RAPOR_RO", "Raporlama hizmet hesabı", "SELECT ANY TABLE", 0, "modify", "Yalnızca rapor şemasına okuma"),
               ("CEYHAN_DBA", "Ceyhan Bilişim bakım ekibi", "DBA (süreli)", 63, "revoke", "Bakım sözleşmesi dönemi bitti"),
               ("YEDEK_SVC", "Yedekleme hizmet hesabı", "SYSBACKUP", 0, "keep", None),
               ("T_ESKI_DBA", "Ayrılan çalışan", "DBA", 180, "revoke", "İşten ayrılmış")],
    "vpn": [("vpn-ceyhan-01", "Ceyhan Bilişim bakım mühendisi", "Sunucu ağına tam erişim", 3, "modify",
             "Yalnızca bakım penceresinde etkin olsun"),
            ("vpn-munzur-02", "Munzur Siber güvenlik analisti", "SOC izleme ağı", 1, "keep", None),
            ("vpn-palandoken-03", "Palandöken Dijital destek uzmanı", "Bulut yönetim ağı", 22, "keep", None),
            ("vpn-karadeniz-04", "Karadeniz Veri Merkezi teknisyeni", "Veri merkezi yönetim ağı", 95, "revoke",
             "90 günden uzun süredir kullanılmıyor"),
            ("vpn-uludag-05", "Uludağ İK dış kaynak personeli", "İK uygulama ağı", 8, "keep", None),
            ("vpn-suphan-06", "Süphan Bilişim proje ekibi", "Geliştirme ağı", 40, "revoke", "Proje tamamlandı")],
    "snow": [("snow.admin.zeynep", "Zeynep Demir", "admin", 1, None, None),
             ("snow.admin.kerem", "Kerem Aksoy", "admin", 3, None, None),
             ("itil.admin.murat", "Murat Ergin", "itil_admin", 2, None, None),
             ("snow.entegrasyon", "MCP entegrasyon hesabı", "rest_api_explorer, itil", 0, None, None),
             ("itil.admin.eski", "Ayrılan ekip lideri", "itil_admin", 120, None, None),
             ("snow.admin.tedarikci", "Süphan Bilişim geliştirici", "admin", 15, None, None)],
    "firewall": [("fw-okan", "Okan Yıldız", "Süper yönetici", 0, None, None),
                 ("fw-munzur-soc", "Munzur Siber SOC ekibi", "Salt okunur izleme", 1, None, None),
                 ("fw-net-ops", "Ağ operasyon ekibi (ortak hesap)", "Kural yönetimi", 2, None, None),
                 ("fw-yedek", "Yapılandırma yedekleme hesabı", "Yapılandırma okuma", 0, None, None),
                 ("fw-eski-danisman", "Eski ağ danışmanı", "Süper yönetici", 210, None, None)],
    "cloud": [("kerem.aksoy (bulut)", "Kerem Aksoy", "Owner — üretim aboneliği", 1, None, None),
              ("mehmet.kaya (bulut)", "Mehmet Kaya", "Contributor — üretim aboneliği", 2, None, None),
              ("pipeline-sp", "Dağıtım hizmet sorumlusu", "Contributor — üretim aboneliği", 0, None, None),
              ("palandoken-destek", "Palandöken Dijital destek", "Owner — test aboneliği", 18, None, None),
              ("deniz.koc (bulut)", "Deniz Koç", "Owner — geliştirme aboneliği", 4, None, None)],
    "payment": [("op.ayla", "Ayla Çetin", "İade onayı", 1, None, None),
                ("op.burak", "Burak Aydemir", "İşlem sorgulama", 2, None, None),
                ("op.tuncay", "Tuncay Bilgin", "Limit tanımlama", 6, None, None),
                ("op.vardiya1", "Gece vardiyası (ortak hesap)", "İşlem sorgulama, iade başlatma", 0, None, None),
                ("op.eski", "Ayrılan operasyon uzmanı", "İade onayı", 75, None, None),
                ("op.kerem", "Kerem Aksoy", "Yönetici", 3, None, None)],
}

# doküman, başlık, beyan, hedef birimler (boşsa herkes), başlatma (gün önce; None taslak), son tarih (gün; eksi geçmiş),
# kapanış (gün önce), beyan oranı
ATTESTATIONS = [
    ("Bilgi Güvenliği Politikası", "Bilgi Güvenliği Politikası — yıllık okundu beyanı (geçen yıl)",
     "Bilgi Güvenliği Politikasını okudum, anladım; kurallara uyacağımı beyan ederim.", [], 400, -370, 365, 0.95),
    ("Kurumsal Risk Yönetimi Politikası", "Kurumsal Risk Yönetimi Politikası — yönetici beyanı",
     "Politikadaki rol ve sorumluluklarımı okudum ve anladım.", ["BT Altyapı ve Operasyon", "Bilgi Güvenliği", "Finans",
                                                                 "Satın Alma", "Operasyon", "Müşteri Hizmetleri"],
     240, -215, 210, 1.0),
    ("İş Sürekliliği ve Felaket Kurtarma Prosedürü", "İş sürekliliği prosedürü — kriz ekibi beyanı",
     "Kriz ve kurtarma ekibindeki rolümü okudum; tatbikatlara katılacağım.", ["BT Altyapı ve Operasyon", "Operasyon",
                                                                               "Bilgi Güvenliği", "Uygulama Geliştirme"],
     130, -110, 100, 0.85),
    ("Tedarikçi Erişim Yönetimi Talimatı", "Tedarikçi Erişim Yönetimi Talimatı — ilgili birimler",
     "Tedarikçi erişimlerinin talep, onay ve kapatma adımlarını okudum.", ["Satın Alma", "Bilgi Güvenliği",
                                                                          "BT Altyapı ve Operasyon"], 20, -2, None, 0.6),
    ("Veri Yönetişimi Politikası", "Veri Yönetişimi Politikası — veri sahipleri ve sorumluları",
     "Veri sahibi ve veri sorumlusu rollerini ve yükümlülüklerimi okudum.", [], 6, 21, None, 0.35),
    ("Kullanıcı Erişim Yönetimi Prosedürü", "Kullanıcı Erişim Yönetimi Prosedürü — yıllık beyan",
     "Prosedürü okudum ve uygulayacağım.", [], None, 45, None, 0),
]

# başlık, standart kodu, şirket, kuruluş, numara, veriliş (gün), bitiş (gün), gözetim (gün), durum, kapsam
CERTIFICATIONS = [
    ("ISO 9001:2015 kalite yönetim sistemi", None, "Demo Teknoloji A.Ş.", "Kurgu Sertifikasyon Ltd.", "DEMO-9001-112",
     -700, 395, 30, "active", "Yazılım geliştirme ve BT hizmetleri"),
    ("ISO/IEC 27701:2019 kişisel veri yönetim sistemi", None, "Demo Teknoloji A.Ş.", "Örnek Belgelendirme A.Ş.",
     "DEMO-27701-021", -300, 795, 65, "active", "Müşteri ve çalışan verisi işleme faaliyetleri"),
    ("PCI DSS v4.0 uyum belgesi (AoC)", None, "Demo Ödeme Hizmetleri A.Ş.", "Kurgu QSA Danışmanlık A.Ş.",
     "DEMO-PCI-2026", -330, 35, None, "active", "Kart verisi işleyen ödeme ağ geçidi ortamı"),
    ("ISO/IEC 27001:2022 sertifikası", "ISO/IEC 27001", "Demo Ödeme Hizmetleri A.Ş.", "Örnek Belgelendirme A.Ş.",
     "DEMO-27001-088", -500, 595, 140, "active", "Ödeme hizmetleri ve destek süreçleri"),
    ("ISO 22301:2019 sertifikası", None, "Demo Ödeme Hizmetleri A.Ş.", "Kurgu Sertifikasyon Ltd.", "DEMO-22301-031",
     -1150, -55, None, "expired", "Ödeme hizmetleri iş sürekliliği"),
    ("ISO/IEC 20000-1:2018 sertifikası", "ISO/IEC 20000-1", "Demo Holding A.Ş.", "Örnek Belgelendirme A.Ş.",
     "DEMO-20000-040", -600, 495, 20, "suspended", "Grup paylaşılan hizmet merkezi"),
    ("ISO 14001:2015 çevre yönetim sistemi", None, "Demo Holding A.Ş.", "Kurgu Sertifikasyon Ltd.", "DEMO-14001-007",
     -1400, -300, None, "withdrawn", "Merkez yerleşke (kapsam daraltıldı)"),
    ("CSA STAR Seviye 2 belgesi", None, "Demo Teknoloji A.Ş.", "Örnek Belgelendirme A.Ş.", "DEMO-STAR-005", -120, 975,
     245, "active", "Yönetilen bulut hizmetleri"),
    ("ISO 45001:2018 iş sağlığı ve güvenliği", None, "Demo Teknoloji A.Ş.", "Kurgu Sertifikasyon Ltd.", "DEMO-45001-019",
     -1080, 18, 5, "active", "Merkez ofis ve veri merkezi operasyonları"),
]


def _month_start(months_ago):
    year, month = date.today().year, date.today().month - months_ago
    while month <= 0:
        month += 12
        year -= 1
    return date(year, month, 1).isoformat()


class VolumeSections:
    """Seeder'a karışan hacim bölümleri (demo.py). self.db, self.add ve demo_platform yardımcıları kullanılır."""

    # -------------------------------------------------------------- yardımcılar
    def _vcode(self, res, when):
        """K-017: kodu sunucu sayacı üretir; yıllık kodlu kaynakta kaydın tarihindeki yılın sayacı kullanılır."""
        from . import crud
        prefix = res.code_prefix + (f"-{str(when)[:4]}" if res.code_yearly else "")
        return crud.next_number(self.db, res.table, prefix + "-", 4, name=prefix)

    def _backdate(self, table, record_id, days_ago, hour=10):
        from .demo_platform import stamp
        self.db.execute(f"UPDATE tdr_{table} SET created_at=? WHERE id=?", (stamp(days_ago, hour), record_id))

    def _vol_evidence(self, title, filename, content, by, days_ago, controls=(), audits=(), conf="internal",
                      period_days=90):
        from . import crud
        from .demo_platform import TAG, day, stamp
        from .modules.grc import store_file
        from .schema import RESOURCES
        db = self.db
        evidence_id = crud.insert(db, RESOURCES["evidence"], {
            "title": title[:300], "description": TAG, "created_by": by, "confidentiality": conf,
            "period_start": day(-days_ago - period_days), "period_end": day(-days_ago)}, None)
        db.execute("UPDATE tdr_evidence SET created_at=? WHERE id=?", (stamp(days_ago), evidence_id))
        store_file(db, evidence_id, filename, content, by, stamp(days_ago))
        for control_id in dict.fromkeys(c for c in controls if c):
            db.execute("INSERT INTO tdr_evidence_controls (evidence_id, control_id) VALUES (?,?) ON CONFLICT DO NOTHING",
                       (evidence_id, control_id))
        for audit_id in dict.fromkeys(a for a in audits if a):
            db.execute("INSERT INTO tdr_evidence_audits (evidence_id, audit_id) VALUES (?,?) ON CONFLICT DO NOTHING",
                       (evidence_id, audit_id))
        return evidence_id

    def _control_like(self, fragment):
        row = one(self.db, "SELECT id FROM tdr_controls WHERE name LIKE ? ORDER BY id LIMIT 1", (f"%{fragment}%",))
        return row["id"] if row else None

    # -------------------------------------------------------------- denetim geçmişi, kanıt talepleri, çalışma kâğıtları
    def volume_audits(self):
        from . import crud
        from .demo_platform import MACHINE, TAG, TODAY, day, stamp
        from .modules import assurance as A, grc as G
        from .schema import RESOURCES
        db, r = self.db, random.Random(20261201)
        auditor = Principal("can.ozturk", "AUDITOR", "system", "Can Öztürk")
        admin = Principal("selin.aydin", "ADMIN", "system", "Selin Aydın")
        suppliers = rows(db, "SELECT id, name FROM tdr_suppliers WHERE tier='critical' AND status='active' ORDER BY id")
        # denetim evreni: eksik süreç, uygulama ve birim kalemleri
        for name, kind, process, company, unit, rating, freq in UNIVERSE:
            if not one(db, "SELECT id FROM tdr_audit_universe WHERE name=?", (name,)):
                crud.insert(db, A.UNIVERSE, {"name": name, "entity_type": kind, "process_id": self._process(process),
                                             "company_id": self._company(company), "org_unit_id": self._unit(unit),
                                             "inherent_rating": rating, "frequency_months": freq, "owner": "Can Öztürk",
                                             "description": TAG}, auditor)
        universe = {u["name"]: u["id"] for u in rows(db, "SELECT id, name FROM tdr_audit_universe")}
        # önceki yılların kapanmış planları (geçmiş denetimler aşağıda bu planlara bağlanır)
        plans = {p["year"]: p["id"] for p in rows(db, "SELECT id, year FROM tdr_audit_plans")}
        for back, capacity in ((2, 190), (1, 205)):
            year = TODAY.year - back
            if year in plans:
                continue
            plans[year] = crud.insert(db, A.PLANS, {"year": year, "title": f"{year} yılı iç denetim planı",
                                                    "capacity_days": capacity, "notes": TAG}, auditor)
            db.execute("UPDATE tdr_audit_plans SET status='closed', approved_by='selin.aydin', approved_at=?, created_at=? "
                       "WHERE id=?", (f"{year - 1}-12-18T10:00:00+00:00", f"{year - 1}-11-20T10:00:00+00:00", plans[year]))
            if back == 2:            # platform öncesi yıl: kalemler kayıtlı, raporlar doküman arşivinde
                for i, uname in enumerate(["Olay Yönetimi", "Değişiklik Yönetimi", "Ödeme İşlemleri", "Kimlik ve Erişim Yönetimi",
                                           "Finans ve Muhasebe", "Satın Alma birimi"]):
                    if uname in universe:
                        db.execute("INSERT INTO tdr_audit_plan_items (plan_id, universe_id, quarter, status, priority_score, "
                                   "planned_days, rationale, created_at) VALUES (?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING",
                                   (plans[year], universe[uname], ("Q1", "Q2", "Q3", "Q4")[i % 4],
                                    "deferred" if i == 5 else "planned", 75 - 5 * i, 12,
                                    "Denetim platform öncesinde yürütüldü; rapor doküman arşivinde." if i != 5 else
                                    "Kaynak yetersizliği nedeniyle sonraki yıla ertelendi.", f"{year - 1}-11-20T10:00:00+00:00"))
        people = list(PEOPLE)

        def clause_ids(scope):
            out = []
            for std_code, codes in scope:
                std_id = self._by("standards", "code", std_code)
                ids = [c for c in (self._clause(std_code, code) for code in codes) if c]
                if std_id and ids:
                    out.append((std_id, ids))
            return out

        def make_requests(audit_id, controls, states, base_ago):
            for i, (cid, state) in enumerate(zip(controls, states)):
                k = crud.get(db, RESOURCES["controls"], cid)
                who = people[(cid + i) % len(people)]
                due = -base_ago + 8 + i if state != "overdue" else -4
                rid = crud.insert(db, A.REQUESTS, {
                    "code": self._vcode(A.REQUESTS, day(-base_ago)), "title": f"Kanıt: {k['name']}"[:300],
                    "description": A._request_text(db, k, audit_id), "audit_id": audit_id, "control_id": cid,
                    "assignee": who, "org_unit_id": self._unit(UNIT_OF[who]), "due_date": day(due)}, auditor)
                self._backdate("evidence_requests", rid, base_ago)
                if state in ("requested", "overdue"):
                    continue
                if state == "cancelled":
                    db.execute("UPDATE tdr_evidence_requests SET status='cancelled', review_note=?, reviewed_by='can.ozturk', "
                               "reviewed_at=? WHERE id=?", ("Kapsam daraltıldı; bu kontrol örnekleme alınmadı.",
                                                            stamp(max(base_ago - 3, 0)), rid))
                    continue
                answered = max(base_ago - 5 - i, 0)
                evidence_id = self._vol_evidence(f"{k['name']} — dönem kayıtları", f"kanit-{k['code'].lower()}-{rid}.txt",
                                                 f"Sentetik kanit: {k['code']} {TAG}\n".encode("utf-8"), who, answered,
                                                 controls=[cid], audits=[audit_id])
                reviewed = state != "submitted"
                db.execute("UPDATE tdr_evidence_requests SET status=?, evidence_id=?, response_note=?, submitted_at=?, "
                           "reviewed_by=?, reviewed_at=?, review_note=? WHERE id=?",
                           (state, evidence_id, r.choice(["Dönem kayıtları ektedir.", "Sistem raporu ve onay kayıtları ekte.",
                                                          "Talep edilen örneklem listesi ve kanıtlar yüklendi."]),
                            stamp(answered), "can.ozturk" if reviewed else None,
                            stamp(max(answered - 1, 0)) if reviewed else None,
                            "Dönemin son ayı eksik; tam dönemi ekleyin." if state == "rejected" else
                            ("Yeterli." if state == "accepted" else None), rid))

        def make_workpapers(audit_id, controls, states, base_ago, has_fail):
            for i, state in enumerate(states):
                title, objective, procedure, sample, size = WORKPAPERS[i % len(WORKPAPERS)]
                result = None if state == "draft" else ("fail" if has_fail and i == 1 else "pass")
                exceptions = 0 if result != "fail" else min(size, r.randint(1, 4))
                wid = crud.insert(db, A.WORKPAPERS, {
                    "code": self._vcode(A.WORKPAPERS, day(-base_ago)), "audit_id": audit_id,
                    "control_id": controls[i % len(controls)] if controls else None, "title": title,
                    "objective": objective, "procedure": procedure, "sample": sample, "sample_size": size,
                    "exceptions_found": exceptions if result else None, "result": result,
                    "conclusion": None if not result else ("Kontrol etkin." if result == "pass" else
                                                           f"{exceptions} örnekte sapma bulundu; bulgu açıldı.")}, auditor)
                self._backdate("workpapers", wid, base_ago)
                if state == "draft":
                    continue
                prepared = max(base_ago - 4 - i, 0)
                db.execute("UPDATE tdr_workpapers SET status=?, prepared_at=?, reviewer=?, reviewed_at=?, review_note=? "
                           "WHERE id=?", (state, stamp(prepared), "selin.aydin" if state in ("reviewed", "returned") else None,
                                          stamp(max(prepared - 1, 0)) if state in ("reviewed", "returned") else None,
                                          {"reviewed": "Örneklem ve sonuç yeterli.",
                                           "returned": "Örneklem seçim yöntemi açıklanmalı; sapmaların kök nedeni eklenmeli."}
                                          .get(state), wid))

        def run_tests(audit_id, fail_rate, base_ago, coverage):
            findings = []
            for n, link in enumerate(sorted({p["control_id"] for p in G.planned_controls(db, audit_id)})):
                control = crud.get(db, RESOURCES["controls"], link)
                if not control["active"] or r.random() > coverage:
                    continue
                failed = r.random() < fail_rate
                body = {"control_id": link, "audit_id": audit_id, "status": "fail" if failed else "pass",
                        "executed_at": stamp(max(base_ago - 2 - n % 7, 0), 9 + n % 8), "sample_size": 25,
                        "exceptions": r.randint(1, 4) if failed else 0,
                        "details": r.choice(FAIL_DETAILS) if failed else r.choice(PASS_DETAILS)}
                if failed:
                    body["severity"] = r.choice(["low", "medium", "medium", "high"])
                if control["execution_mode"] == "automatic" and not control["automation"]:
                    body.update(source="mcp", provenance={"collection_status": "complete",
                                                          "query": "approved-query:" + control["code"].lower() + ":v1"})
                    result = G.record_execution(db, MACHINE, body)
                else:
                    result = G.record_execution(db, auditor, body)
                if result["finding_id"] and not result["finding_repeated"]:
                    findings.append(result["finding_id"])
            return findings

        created = {}
        for (key, name, kind, scope, processes, start, end, status, opinion, fail_rate, universe_name, extra) in AUDITS:
            supplier = None
            if "supplier" in extra:
                if len(suppliers) <= extra["supplier"]:
                    continue
                supplier = suppliers[extra["supplier"]]
                universe_name = supplier["name"]
                full_name = f"{supplier['name']} — {name}"
            else:
                full_name = f"{name} — {day(-start)[:4]}"
            scope_ids = clause_ids(scope)
            if not scope_ids or one(db, "SELECT id FROM tdr_audits WHERE name=?", (full_name,)):
                continue
            auditees = ", ".join(processes)
            data = {"code": self._vcode(G.AUDITS, day(-start)), "name": full_name, "kind": kind,
                    "supplier_id": supplier["id"] if supplier else None,
                    "company_id": self._company(extra.get("company")) if extra.get("company") else None,
                    "audit_objective": {"certification": "Yönetim sisteminin standardın şartlarına uygunluğunu ve "
                                                         "belgenin sürdürülebilirliğini doğrulamak.",
                                        "external": "Bağımsız denetçi tarafından BT genel kontrollerinin etkinliğini "
                                                    "değerlendirmek (finansal tablo denetimi kapsamında).",
                                        "supplier": "Tedarikçinin sözleşmesel güvenlik, süreklilik ve hizmet "
                                                    "taahhütlerini doğrulamak."}.get(kind, "Kontrollerin tasarım ve "
                                                                                          "işleyiş etkinliğini değerlendirmek."),
                    "scope": f"{auditees}. {TAG}", "planned_start": day(-start), "planned_end": day(-end),
                    "lead_auditor": extra.get("lead", "Can Öztürk"),
                    "auditors": "Can Öztürk, Elif Şahin (gözlemci)" if kind == "internal" else "Can Öztürk (refakatçi)",
                    "auditees": auditees, "status": "planned", "revision": 0, "created_at": stamp(max(start, 0) + 25)}
            data = {k: v for k, v in data.items() if v is not None}
            audit_id = db.execute(f"INSERT INTO tdr_audits ({', '.join(data)}) VALUES ({', '.join('?' * len(data))})",
                                  tuple(data.values())).lastrowid
            created[key] = audit_id
            for std_id, ids in scope_ids:
                db.execute("INSERT INTO tdr_audit_standards (audit_id, standard_id) VALUES (?,?) ON CONFLICT DO NOTHING",
                           (audit_id, std_id))
                for cid in ids:
                    db.execute("INSERT INTO tdr_audit_clauses (audit_id, clause_id) VALUES (?,?) ON CONFLICT DO NOTHING",
                               (audit_id, cid))
            for p in processes:
                pid = self._process(p)
                if pid:
                    db.execute("INSERT INTO tdr_audit_processes (audit_id, process_id) VALUES (?,?) ON CONFLICT DO NOTHING",
                               (audit_id, pid))
            year = int(day(-start)[:4])
            if universe_name in universe and year in plans and not one(
                    db, "SELECT id FROM tdr_audit_plan_items WHERE plan_id=? AND universe_id=?", (plans[year], universe[universe_name])):
                month = int(day(-start)[5:7])
                db.execute("INSERT INTO tdr_audit_plan_items (plan_id, universe_id, quarter, audit_id, status, priority_score, "
                           "planned_days, rationale, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                           (plans[year], universe[universe_name], f"Q{(month - 1) // 3 + 1}", audit_id,
                            "cancelled" if status == "cancelled" else "planned", round(r.uniform(55, 90), 1),
                            max(abs(start - end), 3) + 2, "Risk temelli önceliklendirme (doğal puan ve son denetimden "
                                                          "geçen süre).", stamp(max(start, 0) + 30)))
            controls = sorted({p["control_id"] for p in G.planned_controls(db, audit_id)})
            if status == "planned":
                if key == "incident" and controls:          # denetim öncesi doküman talebi
                    make_requests(audit_id, controls[:2], ["requested", "requested"], 5)
                continue
            if status == "cancelled":
                db.execute("UPDATE tdr_audits SET status='cancelled', conclusion=? WHERE id=?",
                           ("Kimlik yönetimi platform geçişi nedeniyle iptal edildi; kapsam bir sonraki yılın planına "
                            "aktarıldı.", audit_id))
                continue
            db.execute("UPDATE tdr_audits SET status='in_progress', actual_start=? WHERE id=?", (day(-start), audit_id))
            finished = status in ("completed", "closed")
            if finished:
                make_requests(audit_id, controls[:4], ["accepted", "accepted", "accepted", "cancelled"], start - 1)
            else:
                make_requests(audit_id, controls[:5], ["overdue", "requested", "submitted", "rejected", "accepted"], start - 1)
            findings = run_tests(audit_id, fail_rate, max(end, 1) if finished else max(start - 3, 1),
                                 1.0 if finished else 0.5)
            make_workpapers(audit_id, controls, ["reviewed"] * 3 if finished else ["reviewed", "ready", "returned", "draft"],
                            max(end, 1) + 3 if finished else max(start - 2, 1), bool(findings))
            if not finished:
                continue
            for link in G.planned_controls(db, audit_id):
                db.execute("INSERT INTO tdr_audit_plan (audit_id, clause_id, control_id) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                           (audit_id, link["clause_id"], link["control_id"]))
            passed = len(controls) - len(findings)
            summary = (f"{len(controls)} kontrol test edildi; {passed} kontrol etkin, {len(findings)} kontrolde sapma bulundu. "
                       + ("Sapmalar için düzeltici faaliyetler tamamlandı." if status == "closed" else
                          "Düzeltici faaliyetler yönetim yanıtlarıyla takip ediliyor."))
            db.execute("UPDATE tdr_audits SET status=?, actual_end=?, opinion=?, conclusion=?, executive_summary=?, "
                       "plan_captured_at=? WHERE id=?",
                       (status, day(-end), opinion, {"effective": "Kontroller etkin biçimde tasarlanmış ve işliyor.",
                                                     "partially_effective": "Kontroller büyük ölçüde işliyor; belirli "
                                                     "alanlarda iyileştirme gerekli."}.get(opinion, ""), summary,
                        stamp(max(end, 0)), audit_id))
            for i, finding_id in enumerate(findings):
                owner = people[i % len(people)]
                cause = r.choice(list(ROOT_CAUSES.values()))
                if status == "closed":
                    closed_ago = max(end - r.randint(35, 90), 2)
                    db.execute("UPDATE tdr_findings SET status='closed', owner=?, root_cause=?, closure_note=?, closed_at=?, "
                               "created_at=?, response_status='agreed', management_response=?, responded_by=?, "
                               "responded_at=? WHERE id=?",
                               (owner, cause, "Düzeltici faaliyet uygulandı; yeniden testte sapma görülmedi.",
                                stamp(closed_ago), stamp(max(end + 2, 0)), "Katılıyoruz; süreç adımı güncellenecek.",
                                owner, stamp(max(end - 5, 0)), finding_id))
                    continue
                response = ["agreed", "partially_agreed", "pending", "agreed", "disagreed"][i % 5]
                db.execute("UPDATE tdr_findings SET status='in_progress', owner=?, root_cause=?, created_at=?, response_status=?, "
                           "management_response=?, response_due=?, responded_by=?, responded_at=? WHERE id=?",
                           (owner, cause, stamp(max(end + 2, 0)), response,
                            {"agreed": "Katılıyoruz. Eylem planı DÖF olarak açıldı; hedef 60 gün.",
                             "partially_agreed": "Kısmen katılıyoruz: örneklerin bir kısmı planlı bakım penceresinde; diğerleri "
                                                 "için prosedür güncellenecek.",
                             "disagreed": "Katılmıyoruz: telafi edici kontrol (aylık mutabakat) riski karşılıyor; kanıt ekte."
                             }.get(response), day(-end + 15), owner if response != "pending" else None,
                            stamp(max(end - 8, 0)) if response != "pending" else None, finding_id))
                if response in ("agreed", "partially_agreed"):
                    crud.insert(db, G.ACTIONS, {
                        "code": self._vcode(G.ACTIONS, day(-end)), "title": r.choice(
                            ["Prosedür güncellemesi ve eğitim", "Otomatik uyarı kurulması", "Eksik kayıtların tamamlanması",
                             "Onay adımının sisteme eklenmesi"]), "finding_id": finding_id, "owner": owner,
                        "org_unit_id": self._unit(UNIT_OF[owner]), "due_date": day(r.choice([-10, 25, 50, 80])),
                        "priority": r.choice(["medium", "high"]), "status": r.choice(["open", "in_progress"]),
                        "description": TAG}, admin)
        if "cert" in created:              # belgelendirme kuruluşunun minör uygunsuzluğu
            finding_id = crud.insert(db, G.FINDINGS, {
                "code": self._vcode(G.FINDINGS, day(-377)), "title": "Minör uygunsuzluk: tedarikçi değerlendirme kayıtlarında "
                "onay imzası eksik", "audit_id": created["cert"], "source": "external", "severity": "low",
                "status": "open", "owner": "ayse.yilmaz", "due_date": day(-300),
                "description": f"Belgelendirme kuruluşunun gözetim denetimi raporundan. {TAG}"}, auditor)
            db.execute("UPDATE tdr_findings SET status='closed', closure_note=?, closed_at=?, created_at=? WHERE id=?",
                       ("Değerlendirme formu e-onay akışına taşındı; belgelendirme kuruluşu kapanışı kabul etti.",
                        stamp(320), stamp(377), finding_id))
            db.execute("UPDATE tdr_certifications SET last_audit_id=? WHERE certificate_no='DEMO-27001-001'", (created["cert"],))
        # sonraki yılın taslak planına öncelikli kalemler
        draft_plan = plans.get(TODAY.year + 1)
        if draft_plan:
            for i, uname in enumerate(["Kimlik ve Erişim Yönetimi", "Ödeme ağ geçidi uygulama kontrolleri", "Zafiyet Yönetimi",
                                       "SAP S/4HANA (ERP) uygulama kontrolleri", "KVKK uyum programı", "Hizmet Sürekliliği",
                                       "Finans ve Muhasebe", "Satın Alma birimi"]):
                if uname in universe and not one(db, "SELECT id FROM tdr_audit_plan_items WHERE plan_id=? AND universe_id=?",
                                                 (draft_plan, universe[uname])):
                    db.execute("INSERT INTO tdr_audit_plan_items (plan_id, universe_id, quarter, status, priority_score, "
                               "planned_days, rationale, created_at) VALUES (?,?,?,?,?,?,?,?)",
                               (draft_plan, universe[uname], ("Q1", "Q2", "Q3", "Q4")[i % 4], "planned", 88 - 4 * i,
                                10 + 2 * (i % 3), "Öncelik skoru: doğal risk, son denetimden geçen süre ve açık bulgular.",
                                stamp(10)))

    # -------------------------------------------------------------- yükümlülük, sertifika, okundu beyanı, erişim gözden geçirme
    def volume_compliance(self):
        import csv
        import io
        from . import crud
        from .demo_platform import TAG, day, stamp
        from .modules import access_reviews as AR, assurance as A, compliance as C
        from .schema import RESOURCES
        db, r = self.db, random.Random(20261202)
        admin = Principal("selin.aydin", "ADMIN", "system", "Selin Aydın")
        second_line = Principal("nur.celik", "COMPLIANCE", "system", "Nur Çelik")   # K-054: ikinci hat
        owners = ["selin.aydin", "okan.yildiz", "ayse.yilmaz", "kerem.aksoy", "mehmet.kaya"]
        for i, (title, kind, source, article, reg, crit, desc, controls, clauses, process, applicability, status,
                effective, review, penalty) in enumerate(OBLIGATIONS):
            if one(db, "SELECT id FROM tdr_obligations WHERE title=?", (title,)):
                continue
            oid = crud.insert(db, C.OBLIGATIONS, {
                "title": title, "source_type": kind, "source": source, "article": article, "regulator": reg,
                "criticality": crit, "description": f"{desc} {TAG}", "owner": owners[i % len(owners)],
                "process_id": self._process(process), "company_id": self._company(
                    "Demo Ödeme Hizmetleri A.Ş." if reg in ("tcmb", "masak") else "Demo Teknoloji A.Ş."),
                "applicability": applicability, "status": status, "effective_date": day(-effective),
                "review_date": day(review), "penalty": penalty}, admin)
            self._backdate("obligations", oid, min(effective, 400))
            for cid in dict.fromkeys(filter(None, (self._control_like(n) for n in controls))):
                db.execute("INSERT INTO tdr_obligation_controls (obligation_id, control_id) VALUES (?,?) ON CONFLICT DO NOTHING",
                           (oid, cid))
            for clid in dict.fromkeys(filter(None, (self._clause(s, c) for s, c in clauses))):
                db.execute("INSERT INTO tdr_obligation_clauses (obligation_id, clause_id) VALUES (?,?) ON CONFLICT DO NOTHING",
                           (oid, clid))
        # sertifikalar
        for title, std, company, body, number, issued, expires, surveillance, status, scope in CERTIFICATIONS:
            if one(db, "SELECT id FROM tdr_certifications WHERE certificate_no=?", (number,)):
                continue
            cid = crud.insert(db, A.CERTIFICATIONS, {
                "title": title, "standard_id": self._by("standards", "code", std) if std else None,
                "company_id": self._company(company), "certification_body": body, "certificate_no": number,
                "scope": f"{scope}; {TAG}", "issued_on": day(issued), "expires_on": day(expires),
                "next_surveillance": day(surveillance) if surveillance is not None else None, "status": status,
                "owner": r.choice(["selin.aydin", "okan.yildiz"]),
                "notes": {"suspended": "Gözetim denetimi ertelendiği için belgelendirme kuruluşu askıya aldı; "
                                       "yeniden denetim planlandı.",
                          "withdrawn": "Kapsam daraltıldı; belge kurum talebiyle geri çekildi.",
                          "expired": "Yeniden belgelendirme yapılmadı; yerine kurumsal ISO 22301 programı kuruluyor."}
                .get(status)}, admin)
            self._backdate("certifications", cid, max(-issued, 1))
        # okundu beyanları
        for doc_title, title, statement, units, launched, due, closed, share in ATTESTATIONS:
            doc = one(db, "SELECT id, status, current_revision FROM tdr_documents WHERE title=?", (doc_title,))
            if not doc or doc["status"] not in ("published", "active") or \
                    one(db, "SELECT id FROM tdr_attestation_campaigns WHERE title=?", (title,)):
                continue
            camp_id = crud.insert(db, C.CAMPAIGNS, {"title": title, "document_id": doc["id"], "statement": statement,
                                                    "audience": "units" if units else "all", "due_date": day(due)}, admin)
            self._backdate("attestation_campaigns", camp_id, (launched or 3) + 2)
            for unit in units:
                uid = self._unit(unit)
                if uid:
                    db.execute("INSERT INTO tdr_attestation_units (campaign_id, org_unit_id) VALUES (?,?) ON CONFLICT DO NOTHING",
                               (camp_id, uid))
            if launched is None:
                continue
            people = C._audience(db, crud.get(db, C.CAMPAIGNS, camp_id))
            if not people:
                continue
            floor = (closed or 0) + 1
            for p in people:
                acked = r.random() < share
                db.execute("INSERT INTO tdr_attestations (campaign_id, username, display_name, status, acknowledged_at, "
                           "revision, created_at) VALUES (?,?,?,?,?,?,?) ON CONFLICT DO NOTHING",
                           (camp_id, p["username"], p["display_name"], "acknowledged" if acked else "pending",
                            stamp(r.randint(floor, max(launched - 1, floor)), r.randint(8, 18)) if acked else None,
                            doc["current_revision"], stamp(launched)))
            db.execute("UPDATE tdr_attestation_campaigns SET status='open', revision=?, launched_at=? WHERE id=?",
                       (doc["current_revision"], stamp(launched), camp_id))
            if closed is None:
                continue
            listing = rows(db, "SELECT username, display_name, status, acknowledged_at, revision FROM tdr_attestations "
                               "WHERE campaign_id=? ORDER BY username", (camp_id,))
            buffer = io.StringIO()
            writer = csv.writer(buffer, delimiter=";")
            writer.writerow(["Kullanıcı", "Ad", "Durum", "Beyan zamanı", "Doküman revizyonu"])
            for p in listing:
                writer.writerow([p["username"], p["display_name"] or "", "Okudu, kabul etti" if p["status"] == "acknowledged"
                                 else "Beyan vermedi", p["acknowledged_at"] or "", p["revision"] or ""])
            done = sum(1 for p in listing if p["status"] == "acknowledged")
            code = one(db, "SELECT code FROM tdr_attestation_campaigns WHERE id=?", (camp_id,))["code"]
            controls = [x["control_id"] for x in rows(db, "SELECT control_id FROM tdr_control_documents WHERE document_id=?",
                                                       (doc["id"],))]
            evidence_id = self._vol_evidence(f"Okundu beyanı sonuçları — {doc_title} ({code})", f"okundu-beyani-{code}.csv",
                                             ("﻿" + buffer.getvalue()).encode("utf-8"), "selin.aydin", closed,
                                             controls=controls, period_days=max(launched - closed, 1))
            db.execute("UPDATE tdr_evidence SET source='system', description=? WHERE id=?",
                       (f"{len(listing)} kişiden {done} beyan ({round(100 * done / len(listing))}%). {TAG}", evidence_id))
            db.execute("UPDATE tdr_attestation_campaigns SET status='closed', closed_at=?, evidence_id=? WHERE id=?",
                       (stamp(closed, 17), evidence_id, camp_id))
        # erişim gözden geçirmeleri (platform dışı sistemler)
        for title, system, control, reviewer, due, status, launched, completed, pool in ACCESS_REVIEWS:
            if one(db, "SELECT id FROM tdr_access_reviews WHERE title=?", (title,)):
                continue
            created_ago = (launched or 2) + 3
            review_id = crud.insert(db, AR.REVIEWS, {
                "code": self._vcode(AR.REVIEWS, day(-created_ago)), "title": title, "system": system,
                "control_id": self._control_like(control), "reviewer": reviewer, "due_date": day(due),
                "instructions": "Her hesap için iş gereksinimini doğrulayın; kullanılmayan ve ayrılan kişilere ait "
                                "hesapları kaldırın. " + TAG}, second_line)
            self._backdate("access_reviews", review_id, created_ago)
            accounts = ACCOUNTS[pool]
            for j, (account, person, entitlement, login_ago, decision, comment) in enumerate(accounts):
                if status == "completed":
                    final = decision or "keep"
                elif status == "open":
                    final = "revoke" if login_ago > 60 else ("keep" if j % 3 == 1 else "pending")
                    comment = "90 günden uzun süredir kullanılmıyor" if final == "revoke" else None
                else:
                    final = "pending"
                decided_ago = (completed or 0) + 2 + j % 5 if status == "completed" else max((launched or 1) - 1 - j, 0)
                remediated = 1 if status == "completed" and final in ("revoke", "modify") else 0
                db.execute("INSERT INTO tdr_access_review_items (review_id, account, person, entitlement, last_login, decision, "
                           "comment, decided_by, decided_at, remediated, remediated_at, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                           (review_id, account, person, entitlement, day(-login_ago - (launched or 0)), final,
                            comment if final != "pending" else None, reviewer if final != "pending" else None,
                            stamp(decided_ago) if final != "pending" else None, remediated,
                            stamp(max((completed or 0) - 1, 0)) if remediated else None, stamp(created_ago)))
            if status == "draft":
                continue
            db.execute("UPDATE tdr_access_reviews SET status='open', launched_at=? WHERE id=?", (stamp(launched), review_id))
            if status != "completed":
                continue
            items = rows(db, "SELECT * FROM tdr_access_review_items WHERE review_id=? ORDER BY account", (review_id,))
            buffer = io.StringIO()
            writer = csv.writer(buffer, delimiter=";")
            writer.writerow(["Hesap", "Kişi", "Yetki", "Son giriş", "Karar", "Açıklama", "Karar veren", "Karar zamanı",
                             "Uygulandı"])
            labels = {"keep": "Kalsın", "revoke": "Kaldırılsın", "modify": "Değiştirilsin"}
            for i in items:
                writer.writerow([i["account"], i["person"] or "", i["entitlement"], i["last_login"] or "",
                                 labels[i["decision"]], i["comment"] or "", i["decided_by"], i["decided_at"],
                                 "Evet" if i["remediated"] else ""])
            code = one(db, "SELECT code FROM tdr_access_reviews WHERE id=?", (review_id,))["code"]
            evidence_id = self._vol_evidence(f"Erişim gözden geçirmesi — {system} ({code})", f"erisim-gozden-gecirme-{code}.csv",
                                             ("﻿" + buffer.getvalue()).encode("utf-8"), reviewer, completed,
                                             controls=[self._control_like(control)], conf="confidential",
                                             period_days=max(launched - completed, 1))
            db.execute("UPDATE tdr_evidence SET source='system' WHERE id=?", (evidence_id,))
            db.execute("UPDATE tdr_access_reviews SET status='completed', completed_at=?, evidence_id=? WHERE id=?",
                       (stamp(completed, 16), evidence_id, review_id))

    # -------------------------------------------------------------- kayıp olayları, ihlaller, RCSA, KRİ geçmişi
    def volume_risk_events(self):
        from datetime import datetime, timezone
        from . import crud
        from .demo_platform import MACHINE, TAG, TODAY, day, stamp
        from .modules import incidents as I
        from .schema import RESOURCES
        db, r = self.db, random.Random(20261203)
        admin = Principal("selin.aydin", "ADMIN", "system", "Selin Aydın")
        companies = {"Ödeme": self._company("Demo Ödeme Hizmetleri A.Ş."), "Teknoloji": self._company("Demo Teknoloji A.Ş."),
                     "Holding": self._company("Demo Holding A.Ş.")}
        suppliers = [s["id"] for s in rows(db, "SELECT id FROM tdr_suppliers WHERE status='active' ORDER BY id")]
        process_risk = {}
        for risk in rows(db, "SELECT id, process_id FROM tdr_supplier_risks WHERE supplier_id IS NULL AND process_id IS NOT NULL "
                             "AND status IN ('open','in_treatment') ORDER BY id"):
            process_risk.setdefault(risk["process_id"], risk["id"])
        loss_ids = {}
        for k, (title, kind, ago, gross, recovery, process, unit, from_itsm) in enumerate(LOSSES):
            if one(db, "SELECT id FROM tdr_loss_events WHERE title=?", (title,)):
                continue
            process_id = self._process(process)
            status = "closed" if ago > 90 else "analysis" if ago > 30 else "open"
            company = companies["Ödeme"] if process == "Ödeme İşlemleri" or "Ödeme" in title else \
                companies["Holding"] if process in ("İnsan Kaynakları", "Finans ve Muhasebe") else companies["Teknoloji"]
            supplier = suppliers[k % len(suppliers)] if suppliers and (process == "Tedarikçi Yönetimi" or "Bulut" in title) else None
            ref = f"INC{18000 + 37 * k:07d}" if from_itsm else None
            linked = process_risk.get(process_id)            # K-066 (RSK-AN-46): olayın şirketi bağlı riskinkiyle aynı
            if linked:
                company = one(db, "SELECT company_id FROM tdr_supplier_risks WHERE id=?", (linked,))["company_id"] or company
            loss_ids[title] = crud.insert(db, I.LOSS_EVENTS, {
                "code": self._vcode(I.LOSS_EVENTS, day(-ago)), "title": title, "event_type": kind,
                "occurred_on": day(-ago), "discovered_on": day(-ago + (0 if from_itsm else r.choice([0, 1, 3, 7]))),
                "gross_loss": gross, "recovery": recovery, "near_miss": 1 if gross == 0 else 0,
                "risk_id": process_risk.get(process_id), "company_id": company, "process_id": process_id,
                "org_unit_id": self._unit(unit), "supplier_id": supplier, "external_ref": ref,
                "source": "servicenow" if ref else "manual", "status": status,
                "root_cause": ROOT_CAUSES[kind] if status == "closed" else None, "description": TAG}, admin)
            self._backdate("loss_events", loss_ids[title], max(ago - 1, 0))
        # kişisel veri ihlalleri
        now = datetime.now(timezone.utc)

        def at(hours_ago):
            return (now - timedelta(hours=hours_ago)).isoformat(timespec="seconds")
        breaches = [
            ("Bordro e-postasının yanlış alıcıya gönderilmesi", "Demo Holding A.Ş.", 400 * 24, 3, "Özlük, finans", 1,
             "Çalışan", "notify", 60, None, True, "closed",
             "Alıcıdan silme teyidi alındı; bordro dağıtımı şifreli portala taşındı."),
            ("Tedarikçi sisteminde fidye yazılımı (müşteri iletişim verisi)", "Demo Teknoloji A.Ş.", 300 * 24, 30,
             "Kimlik, iletişim", 5400, "Müşteri yetkilileri", "notify", 96,
             "Etkilenen kayıtların kapsamı tedarikçiden 80. saatte alınabildi; adli inceleme raporu beklendi.", True,
             "closed", "Tedarikçi bağlantısı kesildi, şifreler sıfırlandı; tedarikçi denetimi yapıldı."),
            ("Arşiv dolabının mesai sonrası kilitsiz bırakılması", "Demo Holding A.Ş.", 240 * 24, 12, "Kimlik, özlük", 60,
             "Çalışan", "not_required", None, None, False, "closed", "Kamera kaydında erişim görülmedi; kilit kartlı "
             "sisteme geçildi."),
            ("Web başvuru formunda başka kullanıcının başvurusunun görüntülenmesi", "Demo Ödeme Hizmetleri A.Ş.", 150 * 24,
             6, "Kimlik, iletişim, müşteri işlem", 37, "Ürün veya hizmet kullanıcıları", "notify", 30, None, True,
             "closed", "Oturum yönetimi hatası giderildi; sızma testiyle doğrulandı."),
            ("Çağrı merkezi tabletinin çalınması (şifreli cihaz)", "Demo Teknoloji A.Ş.", 70 * 24, 10, "İletişim", 0,
             "Müşteri", "not_required", None, None, False, "closed", "Cihaz uzaktan silindi; tam disk şifreleme "
             "doğrulandı."),
            ("Pazarlama listesinin bulut paylaşımında herkese açık kalması", "Demo Teknoloji A.Ş.", 20 * 24, 72,
             "İletişim, pazarlama", 2150, "Potansiyel müşteri", "notify", 50, None, False, "open",
             "Bağlantı kapatıldı; erişim kayıtları inceleniyor."),
            ("Yazıcıda unutulan müşteri sözleşmeleri", "Demo Ödeme Hizmetleri A.Ş.", 30, 2, "Kimlik, finans", 8,
             "Müşteri", "pending", None, None, False, "open", None),
        ]
        for (title, company, detected_h, lag_h, categories, count, groups, decision, notified_h, delay, subjects,
             status, measures) in breaches:
            if one(db, "SELECT id FROM tdr_privacy_breaches WHERE title=?", (title,)):
                continue
            detected = at(detected_h)
            data = {"code": self._vcode(I.BREACHES, detected[:10]), "title": title, "company_id": self._company(company),
                    "owner": r.choice(["selin.aydin", "okan.yildiz"]), "detected_at": detected,
                    "occurred_at": at(detected_h + lag_h), "description": f"{title}. {TAG}",
                    "data_categories": categories, "subjects_count": count, "subject_groups": groups,
                    "consequences": "Kimlik avı ve dolandırıcılık riski; itibar kaybı", "measures": measures,
                    "notify_decision": decision, "status": status,
                    "decision_rationale": {"notify": "Kişiler için risk oluşma olasılığı yüksek; Kurula ve ilgili kişilere "
                                                     "bildirim yapılacak.",
                                           "not_required": "Veriye yetkisiz erişim gerçekleşmedi; kişiler için risk "
                                                           "öngörülmüyor."}.get(decision)}
            if notified_h is not None:
                data.update(authority_notified_at=at(detected_h - notified_h), delay_reason=delay,
                            authority_reference=f"KVKK-IHL-{detected[:4]}-{100 + count % 900}")
            if subjects:                     # KVY-AN-27 (K-072): ilgili kişi bildirimi ayrı ve gerekçeli karardır
                data.update(subjects_notify_decision="notify", subjects_notified_at=at(detected_h - (notified_h or 24) - 12),
                            subjects_decision_rationale="Kimlik ve iletişim verisi açığa çıktı; kişilerin kimlik avına karşı "
                                                        "uyarılması ve alabilecekleri önlemlerin anlatılması gerekiyor.")
            elif decision == "not_required" or status == "closed":
                data.update(subjects_notify_decision="not_required",
                            subjects_decision_rationale="Veriye yetkisiz erişim kanıtı yok ve veri şifreliydi; ilgili kişiler "
                                                        "için yüksek risk öngörülmüyor.")
            if title.startswith("Tedarikçi sisteminde"):
                data["loss_event_id"] = self._by("loss_events", "title", "Kişisel veri ihlali nedeniyle idari para cezası")
            final = data.pop("status")       # kapalı kayıt kilitlenir (KVY-AN-25): önce geriye tarihlenir, sonra kapanır
            breach_id = crud.insert(db, I.BREACHES, {**data, "status": "notified" if notified_h is not None else "open"},
                                    admin)
            if decision != "pending":
                db.execute("UPDATE tdr_privacy_breaches SET decided_by='selin.aydin', decided_at=? WHERE id=?",
                           (at(detected_h - 20), breach_id))
            if data.get("subjects_notify_decision"):
                db.execute("UPDATE tdr_privacy_breaches SET subjects_decided_by='selin.aydin', subjects_decided_at=? WHERE id=?",
                           (at(detected_h - 30), breach_id))
            db.execute("UPDATE tdr_privacy_breaches SET created_at=? WHERE id=?", (detected, breach_id))
            if final == "closed":
                db.execute("UPDATE tdr_privacy_breaches SET status='closed', closed_at=? WHERE id=?",
                           (at(detected_h // 2), breach_id))
        # öz değerlendirme (RCSA) kampanyaları
        # (süreç, şirket): kapsam; kalemler rcsa_launch ile aynı kuralla seçilir (süreç ve/veya şirket)
        campaigns = [
            ("Değişiklik Yönetimi", None, "half", 380, 360, 352, 1.0),
            (None, "Demo Teknoloji A.Ş.", "half", 330, 310, 300, 0.95),
            ("Olay Yönetimi", None, "half", 200, 182, 172, 1.0),
            (None, "Demo Ödeme Hizmetleri A.Ş.", "quarter", 120, 100, 95, 0.9),
            ("Bilgi Güvenliği", None, "half", 10, -10, None, 0.45),
            ("Tedarikçi Yönetimi", None, "half", None, -60, None, 0),
        ]
        for process, company, span, launched, due, closed, share in campaigns:
            proc, company_id = self._process(process), self._company(company)
            start = date.fromisoformat(day(-(launched if launched is not None else -45)))
            year = start.year
            half = f"Q{(start.month - 1) // 3 + 1}" if span == "quarter" else ("H1" if start.month <= 6 else "H2")
            label = {"H1": "1. yarıyıl", "H2": "2. yarıyıl"}.get(half) or f"{half[1]}. çeyrek"
            title = f"{year} {label} öz değerlendirmesi — {process or company}"
            if not (proc or company_id) or one(db, "SELECT id FROM tdr_rcsa_campaigns WHERE title=?", (title,)):
                continue
            camp = crud.insert(db, I.RCSA_CAMPAIGNS, {
                "title": title, "period": f"{year}-{half}", "process_id": proc, "company_id": company_id,
                "due_date": day(-due), "instructions": "Risklerinizin olasılık ve etkisini, kontrollerinizin son dönemdeki "
                                                      "işleyişini değerlendirin; etkin olmayan kontrolde açıklama yazın."},
                admin)
            self._backdate("rcsa_campaigns", camp, (launched or 0) + 4)
            if launched is None:
                continue
            where, args = ("process_id=?", [proc]) if proc else ("company_id=?", [company_id])
            risks = rows(db, "SELECT id, owner, likelihood, impact FROM tdr_supplier_risks WHERE status IN ('open','in_treatment') "
                             f"AND {where} ORDER BY id LIMIT 10", args)
            controls = []
            if self.enabled("grc"):
                controls = rows(db, "SELECT k.id, k.owner FROM tdr_controls k WHERE k.active=1 AND k.execution_mode='manual'"
                                + (" AND k.id IN (SELECT control_id FROM tdr_control_processes WHERE process_id=?)" if proc else "")
                                + " ORDER BY k.id LIMIT 6", [proc] if proc else [])
            for i, risk in enumerate(risks):
                done = r.random() < share
                lk = min(5, max(1, (risk["likelihood"] or 3) + r.choice([-1, 0, 0, 1, 2]))) if done else None
                im = min(5, max(1, (risk["impact"] or 3) + r.choice([-1, 0, 0, 1]))) if done else None
                db.execute("INSERT INTO tdr_rcsa_items (campaign_id, item_type, risk_id, respondent, status, likelihood, impact, "
                           "comment, submitted_at, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                           (camp, "risk", risk["id"], risk["owner"] or "zeynep.demir", "submitted" if done else "pending",
                            lk, im, r.choice([None, "Son dönemde olay sayısı arttı.", "Yeni kontrolle olasılık azaldı.",
                                              "Tedarikçi değişikliği etkiyi artırdı."]) if done else None,
                            stamp(r.randint((closed or 0) + 1, max(launched - 1, (closed or 0) + 1))) if done else None,
                            stamp(launched)))
            for i, control in enumerate(controls):
                done = r.random() < share
                effectiveness = r.choice(["effective", "effective", "partially_effective", "ineffective"]) if done else None
                db.execute("INSERT INTO tdr_rcsa_items (campaign_id, item_type, control_id, respondent, status, effectiveness, "
                           "comment, submitted_at, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                           (camp, "control", control["id"], PEOPLE[(control["id"] + i) % len(PEOPLE)],
                            "submitted" if done else "pending", effectiveness,
                            "Kontrol iki dönem uygulanmadı; sorumlu personel değişti." if effectiveness == "ineffective" else
                            ("Kanıt saklama düzensiz." if effectiveness == "partially_effective" else None),
                            stamp(r.randint((closed or 0) + 1, max(launched - 1, (closed or 0) + 1))) if done else None,
                            stamp(launched)))
            db.execute("UPDATE tdr_rcsa_campaigns SET status=?, launched_at=?, closed_at=? WHERE id=?",
                       ("closed" if closed is not None else "open", stamp(launched),
                        stamp(closed, 17) if closed is not None else None, camp))
        # KRİ'ler: yeni göstergeler ve mevcutların geçmişi
        for (name, risk_title, unit, direction, amber, red, owner, base, trend, noise, digits, freq, from_mcp) in KRIS:
            risk_id = self._risk(risk_title)
            if not risk_id or one(db, "SELECT id FROM tdr_kris WHERE name=?", (name,)):
                continue
            kri_id = self.add("kris", {"risk_id": risk_id, "name": name, "unit": unit, "direction": direction,
                                       "threshold_amber": amber, "threshold_red": red, "owner": owner, "frequency": freq,
                                       "description": ("Kaynak: izleme sistemleri, MCP ile iletilir. " if from_mcp else
                                                       "Kaynak: birim raporu, elle girilir. ") + TAG})
            months = list(range(15, -1, -1)) if freq == "monthly" else list(range(15, -1, -3))
            for k, back in enumerate(months):
                value = base + trend * (k if freq == "monthly" else 3 * k) + r.gauss(0, noise)
                value = round(max(value, 0), digits) if digits else int(round(max(value, 0)))
                if unit == "%" and direction == "lower_worse":
                    value = min(value, 100)
                crud.insert(db, RESOURCES["kri_values"], {"kri_id": kri_id, "period": _month_start(back), "value": value,
                                                          "note": None}, MACHINE if from_mcp else None)
        for kri in rows(db, "SELECT id, unit, frequency, direction FROM tdr_kris ORDER BY id"):
            values = rows(db, "SELECT period, value FROM tdr_kri_values WHERE kri_id=? ORDER BY period", (kri["id"],))
            if not values or len(values) >= 12 or kri["frequency"] != "monthly":
                continue
            first = date.fromisoformat(str(values[0]["period"])[:10])
            anchor = float(values[0]["value"])
            step = 0.04 * (abs(anchor) or 1)
            for n in range(1, 16 - len(values)):
                y, m = first.year, first.month - n
                while m <= 0:
                    m += 12
                    y -= 1
                drift = anchor - step * n * (1 if kri["direction"] == "higher_worse" else -1) + r.gauss(0, step)
                value = int(round(max(drift, 0))) if kri["unit"] == "adet" else round(max(drift, 0), 2)
                if kri["unit"] == "%":
                    value = min(value, 100)
                crud.insert(db, RESOURCES["kri_values"], {"kri_id": kri["id"], "period": date(y, m, 1).isoformat(),
                                                          "value": value, "note": "Geçmiş dönem (aktarım)"}, None)

    # -------------------------------------------------------------- KVKK: işleme faaliyetleri, VKED, ilgili kişi başvuruları
    def volume_privacy(self):
        from .demo_platform import TAG, day, stamp
        db, r = self.db, random.Random(20261204)
        if not one(db, "SELECT id FROM tdr_personal_data_categories LIMIT 1"):
            return
        cats = {x["name"]: x["id"] for x in rows(db, "SELECT id, name FROM tdr_personal_data_categories")}
        groups = {x["name"]: x["id"] for x in rows(db, "SELECT id, name FROM tdr_data_subject_groups")}
        rules = {x["name"]: x["id"] for x in rows(db, "SELECT id, name FROM tdr_retention_rules")}
        note = "Örnek süre (sentetik demo): kurumunuzun saklama ve imha politikasıyla ve hukuk birimiyle doğrulayın."
        for name, value, unit, trigger, method, ref in (
                ("Kamera kayıtları", 30, "day", "Kaydın oluşması", "deletion", "Örnek: kurum güvenlik politikası"),
                ("Ziyaretçi giriş kayıtları", 2, "year", "Ziyaret tarihi", "destruction", "Örnek: kurum saklama politikası"),
                ("Çalışan adayı başvuruları", 1, "year", "İşe alım sürecinin sonuçlanması", "deletion",
                 "Örnek: kurum saklama politikası"),
                ("Çağrı merkezi ses kayıtları", 2, "year", "Görüşme tarihi", "deletion", "Örnek: tüketici mevzuatı ve kurum politikası"),
                ("Ödeme işlem kayıtları", 8, "year", "İşlem tarihi", "destruction", "Örnek: 5549 sayılı Kanun md. 8")):
            if name not in rules:
                rules[name] = self.add("retention_rules", {"name": name, "period_value": value, "period_unit": unit,
                                                           "trigger_event": trigger, "disposal_method": method,
                                                           "legal_reference": ref, "description": note,
                                                           "owner": "selin.aydin"})

        def table(source, name):
            row = one(db, "SELECT t.id FROM tdr_data_tables t JOIN tdr_data_sources s ON s.id=t.source_id "
                          "WHERE s.name=? AND t.name=?", (source, name))
            return row["id"] if row else None
        crm_like = one(db, "SELECT id FROM tdr_suppliers WHERE name LIKE ? ORDER BY id LIMIT 1", ("%Çağrı%",))
        security = one(db, "SELECT id FROM tdr_suppliers WHERE name LIKE ? ORDER BY id LIMIT 1", ("%Siber%",))
        hr_supplier = one(db, "SELECT id FROM tdr_suppliers WHERE name LIKE ? ORDER BY id LIMIT 1", ("%İnsan Kaynakları%",))
        activities = [
            ("Bina güvenliği için kamera ile izleme", "Fiziksel mekân güvenliğinin sağlanması", "Operasyon", "kerem.aksoy",
             "legitimate_interest", None, "Kolluk kuvvetleri (talep hâlinde)", 0, None, "Kamera kayıtları",
             "Kayıtlara erişim güvenlik birimiyle sınırlı; 30 gün sonra otomatik silme", (0, 1, 0), "active",
             ["Görsel ve İşitsel Kayıtlar", "Fiziksel Mekân Güvenliği"], ["Çalışan", "Ziyaretçi"], [], [(security, "processor", 1)]),
            ("Ziyaretçi kayıt ve giriş kartı", "Bina girişlerinin kontrolü ve ziyaretçi güvenliği", "Operasyon", "kerem.aksoy",
             "legitimate_interest", None, None, 0, None, "Ziyaretçi giriş kayıtları", "Kayıtlar resepsiyon sisteminde şifreli",
             (0, 0, 0), "active", ["Kimlik", "İletişim", "Fiziksel Mekân Güvenliği"], ["Ziyaretçi"], [], []),
            ("Çalışan adayı başvurularının değerlendirilmesi", "İşe alım süreçlerinin yürütülmesi", "İnsan Kaynakları",
             "Nazlı Er", "explicit_consent", None, "İşe alım danışmanlık firması", 0, None, "Çalışan adayı başvuruları",
             "Aday havuzuna yalnızca İK erişir; 1 yıl sonra silinir", (0, 0, 0), "active",
             ["Kimlik", "İletişim", "Mesleki Deneyim"], ["Çalışan Adayı"], [], [(hr_supplier, "processor", 1)]),
            ("Tedarikçi yetkili ve çalışan bilgileri", "Tedarikçi sözleşmelerinin yürütülmesi ve erişim yönetimi",
             "Satın Alma", "ayse.yilmaz", "contract", None, None, 0, None, "Müşteri ana verisi ve sözleşme kayıtları",
             "Tedarikçi portalında rol tabanlı erişim", (0, 0, 0), "active", ["Kimlik", "İletişim", "Mesleki Deneyim"],
             ["Tedarikçi Yetkilisi", "Tedarikçi Çalışanı"], [("SAP S/4HANA Üretim", "LFA1"), ("ServiceNow ITSM", "core_company")], []),
            ("Müşteri şikâyetleri ve çağrı merkezi ses kayıtları", "Taleplerin ve şikâyetlerin çözümü, hizmet kalitesi",
             "Müşteri Hizmetleri", "zeynep.demir", "legitimate_interest", None, "Çağrı merkezi hizmet sağlayıcısı", 0, None,
             "Çağrı merkezi ses kayıtları", "Ses kayıtları şifreli depolama; erişim kayıt altında", (0, 1, 0), "active",
             ["Kimlik", "İletişim", "Görsel ve İşitsel Kayıtlar", "Müşteri İşlem"], ["Müşteri"],
             [("ServiceNow ITSM", "incident")], [(crm_like, "processor", 1)]),
            ("İş sağlığı ve güvenliği kayıtları", "İSG yükümlülüklerinin yerine getirilmesi", "İnsan Kaynakları", "Nazlı Er",
             "legal_obligation", "health_services", "Ortak sağlık güvenlik birimi; SGK", 0, None, "Çalışan özlük kayıtları",
             "Sağlık verisine yalnızca işyeri hekimi erişir; ayrı şifreli klasör", (0, 0, 0), "active",
             ["Sağlık Bilgileri", "Kimlik"], ["Çalışan"], [], []),
            ("Veri merkezi biyometrik giriş kontrolü", "Yüksek güvenlikli alanlara erişimin doğrulanması", "BT Altyapı ve Operasyon",
             "mehmet.kaya", None, "explicit_consent", None, 0, None, None, "Şablonlar cihazda; merkezi sunucuya aktarılmıyor",
             (0, 0, 1), "draft", ["Biyometrik Veri"], ["Çalışan", "Tedarikçi Çalışanı"], [], []),
            ("Ödeme işlemlerinde dolandırıcılık izleme", "Dolandırıcılığın önlenmesi ve yasal yükümlülükler",
             "Operasyon", "ayse.yilmaz", "legal_obligation", None, "MASAK (yasal bildirim hâlinde)", 0, None,
             "Ödeme işlem kayıtları", "Kural motoru ve makine öğrenmesi modeli; kararlar insan onayında", (1, 1, 1), "active",
             ["Kimlik", "Finans", "Müşteri İşlem", "İşlem Güvenliği"], ["Müşteri", "Ürün veya Hizmet Kullanıcısı"], [], []),
            ("Sadakat programı ve kişiselleştirilmiş teklifler", "Sadakat puanlarının yönetimi ve teklif kişiselleştirme",
             "Operasyon", "kerem.aksoy", "explicit_consent", None, "Kampanya ortakları (rıza kapsamında)", 1,
             "Hollanda (analitik platformu)", "Pazarlama izinli iletişim listeleri", "Segmentler takma adla işlenir",
             (1, 1, 0), "active", ["İletişim", "Pazarlama", "Müşteri İşlem"], ["Müşteri"],
             [("SAP S/4HANA Üretim", "ZMUS_SADAKAT")], []),
            ("Web sitesi çerezleri ve ziyaret analitiği", "Site performansının ölçülmesi ve iyileştirilmesi", "Uygulama Geliştirme",
             "deniz.koc", "explicit_consent", None, "Analitik hizmet sağlayıcısı", 1, "ABD (analitik hizmeti)", None,
             "IP adresi kısaltılır; çerez tercih yönetimi", (1, 0, 0), "active", ["İşlem Güvenliği", "Pazarlama"],
             ["Ürün veya Hizmet Kullanıcısı", "Potansiyel Müşteri"], [], []),
            ("Faks ile sipariş alınması", "Eski sipariş kanalı", "Satış ve Sipariş Yönetimi", "zeynep.demir", "contract", None,
             None, 0, None, None, "Kanal kapatıldı", (0, 0, 0), "retired", ["Kimlik", "İletişim"], ["Müşteri"], [], []),
        ]
        acts = {}
        for (name, purpose, unit, owner, basis, special, recipients, foreign, countries, rule, measures, flags, status,
             cat_names, group_names, tables, processors) in activities:
            if one(db, "SELECT id FROM tdr_processing_activities WHERE name=?", (name,)):
                continue
            profiling, large, new_tech = flags
            values = {"name": name, "purpose": purpose, "org_unit_id": self._unit(unit), "owner": owner,
                      "legal_basis": basis, "special_legal_basis": special, "recipients": recipients,
                      "foreign_transfer": foreign, "transfer_countries": countries,
                      "transfer_mechanism": ("standard_contract" if "Hollanda" in (countries or "") else "none") if foreign else None,
                      "transfer_signed_on": day(-200) if foreign and "Hollanda" in (countries or "") else None,
                      "retention_rule_id": rules.get(rule), "security_measures": measures, "profiling": profiling,
                      "large_scale": large, "new_technology": new_tech, "description": TAG,
                      "status": status, "review_date": day(r.choice([-20, 45, 120, 200]))}
            aid = self.add("processing_activities", {k: v for k, v in values.items() if v is not None},
                           created_days_ago=r.randint(60, 400))
            acts[name] = aid
            for n in cat_names:
                if n in cats:
                    db.execute("INSERT INTO tdr_processing_categories (activity_id, category_id) VALUES (?,?) ON CONFLICT DO NOTHING",
                               (aid, cats[n]))
            for n in group_names:
                if n in groups:
                    db.execute("INSERT INTO tdr_processing_subjects (activity_id, subject_group_id) VALUES (?,?) "
                               "ON CONFLICT DO NOTHING", (aid, groups[n]))
            for source, tname in tables:
                tid = table(source, tname)
                if tid:
                    db.execute("INSERT INTO tdr_processing_tables (activity_id, table_id) VALUES (?,?) ON CONFLICT DO NOTHING",
                               (aid, tid))
            for supplier, role, dpa in processors:
                if supplier:
                    # KVY-AN-07 (K-072): DPA hükmü tedarikçinin en uzun süreli sözleşmesinde
                    contract = one(db, "SELECT id FROM tdr_contracts WHERE supplier_id=? ORDER BY end_date DESC LIMIT 1",
                                   (supplier["id"],)) if dpa else None
                    db.execute("INSERT INTO tdr_processing_processors (activity_id, supplier_id, role, dpa_signed, contract_id) VALUES "
                               "(?,?,?,?,?) ON CONFLICT DO NOTHING", (aid, supplier["id"], role, dpa, contract["id"] if contract else None))
        dpias = [
            ("Bina güvenliği için kamera ile izleme", "VKED: kamera ile izleme ve kayıt saklama", "medium",
             "proceed_with_measures", "approved", 150),
            ("Ödeme işlemlerinde dolandırıcılık izleme", "VKED: dolandırıcılık izleme modeli ve otomatik puanlama", "high",
             "proceed_with_measures", "approved", 95),
            ("Sadakat programı ve kişiselleştirilmiş teklifler", "VKED: sadakat programında profilleme ve yurt dışı analitik",
             "high", "proceed_with_measures", "in_review", 8),
            ("Veri merkezi biyometrik giriş kontrolü", "VKED: biyometrik giriş kontrolü", "critical", "do_not_proceed",
             "rejected", 40),
            ("Müşteri şikâyetleri ve çağrı merkezi ses kayıtları", "VKED: çağrı merkezi ses kayıtları ve kalite analizi",
             "medium", None, "draft", 3),
            ("İş sağlığı ve güvenliği kayıtları", "VKED: işyeri hekimliği sağlık verileri", "low", "proceed", "approved", 220),
        ]
        for activity, title, residual, decision, status, ago in dpias:
            aid = acts.get(activity) or self._by("processing_activities", "name", activity)
            if not aid or one(db, "SELECT id FROM tdr_dpias WHERE title=?", (title,)):
                continue
            did = self.add("dpias", {"activity_id": aid, "title": title,
                                     "necessity": "Amaç için gerekli ve ölçülü; daha az müdahaleci seçenekler değerlendirildi.",
                                     "risks": "Yetkisiz erişim, amaç dışı kullanım ve saklama süresinin aşılması riski.",
                                     "measures": "Erişim kısıtlama, şifreleme, kayıt izleme, saklama süresi sonunda otomatik "
                                                 "imha; ilgili kişilere aydınlatma.",
                                     "residual_risk": residual, "decision": decision}, created_days_ago=ago + 10)
            if status == "draft":
                db.execute("UPDATE tdr_dpias SET prepared_by='ayse.yilmaz' WHERE id=?", (did,))
                continue
            db.execute("UPDATE tdr_dpias SET status=?, prepared_by='ayse.yilmaz', submitted_at=?, approver=?, approved_at=?, "
                       "review_note=? WHERE id=?",
                       (status, stamp(ago + 3), None if status == "in_review" else "selin.aydin",
                        stamp(ago) if status == "approved" else None,
                        "Biyometrik veri için açık rıza dışında hukuki sebep yok; kartlı giriş ve PIN yeterli."
                        if status == "rejected" else None, did))
        # ilgili kişi başvuruları: 14 aya yayılan geçmiş ve açık kayıtlar
        kinds = ["access", "info", "erasure", "rectification", "objection", "purpose", "recipients", "notify_third_parties",
                 "compensation", "other"]
        channels = ["email", "kep", "web", "mail", "notary", "in_person", "web", "email"]
        group_names = [g for g in ("Müşteri", "Potansiyel Müşteri", "Çalışan", "Çalışan Adayı", "Ürün veya Hizmet Kullanıcısı")
                       if g in groups]
        summaries = {"access": "İşlenen veriler, amaçlar ve alıcı grupları yazılı olarak bildirildi.",
                     "info": "Veri işlenip işlenmediği bilgisi verildi.",
                     "erasure": "Hukuki saklama yükümlülüğü dışındaki veriler silindi; ilgiliye bildirildi.",
                     "rectification": "Hatalı adres ve telefon bilgisi düzeltildi; aktarılan taraflara bildirildi.",
                     "objection": "Profilleme sonucu kampanya listesinden çıkarıldı.",
                     "purpose": "İşleme amaçları ve hukuki sebepler açıklandı.",
                     "recipients": "Yurt içi ve yurt dışı alıcı grupları bildirildi.",
                     "notify_third_parties": "Düzeltme işlemi aktarılan üçüncü taraflara iletildi.",
                     "compensation": "Zarar iddiası hukuk birimine aktarıldı; yanıt verildi.",
                     "other": "Talep KVKK kapsamı dışında; ilgili birime yönlendirildi."}
        if one(db, "SELECT id FROM tdr_subject_requests WHERE subject_reference=?", ("WEB-VOL-0001",)):
            return
        for k in range(28):
            received_ago = 420 - k * 15 + r.randint(-4, 4)
            if received_ago < 1:
                received_ago = 1 + k % 3
            kind = kinds[(k * 3) % len(kinds)]
            verified = 0 if kind in ("info", "other") and k % 2 else 1
            sid = self.add("subject_requests", {
                "received_on": day(-received_ago), "request_type": kind, "channel": channels[k % len(channels)],
                "subject_group_id": groups.get(group_names[k % len(group_names)]) if group_names else None,
                "subject_reference": f"WEB-VOL-{k + 1:04d}", "identity_verified": verified,
                "description": f"Sentetik demo başvurusu ({TAG})", "owner": "ayse.yilmaz" if k % 3 else "selin.aydin"},
                created_days_ago=received_ago)
            if received_ago > 35 or (received_ago > 20 and k % 2):
                late = k % 9 == 4
                answered = received_ago - (r.randint(33, 38) if late else r.randint(5, 26))
                status = "rejected" if kind in ("compensation", "other") else "answered"
                if status == "answered" and kind in ("access", "erasure", "rectification") and not verified:
                    status = "rejected"
                db.execute("UPDATE tdr_subject_requests SET status=?, response_date=?, response_summary=? WHERE id=?",
                           (status, day(-max(answered, 0)), "Kimlik doğrulanamadığı için başvuru reddedildi; ilgiliye "
                            "gerekçe bildirildi." if status == "rejected" and kind not in ("compensation", "other")
                            else summaries[kind], sid))
            elif received_ago > 3:
                db.execute("UPDATE tdr_subject_requests SET status='in_progress' WHERE id=?", (sid,))
        overdue = self.add("subject_requests", {"received_on": day(-38), "request_type": "access", "channel": "kep",
                                                "subject_group_id": groups.get("Müşteri"), "subject_reference": "KEP-VOL-0099",
                                                "identity_verified": 1, "description": f"Sentetik demo başvurusu ({TAG}); "
                                                "veri sahibi birimden yanıt bekleniyor.", "owner": "ayse.yilmaz"},
                           created_days_ago=38)
        db.execute("UPDATE tdr_subject_requests SET status='in_progress' WHERE id=?", (overdue,))

    # -------------------------------------------------------------- iş sürekliliği: BİA, tatbikat ve kriz geçmişi
    def volume_continuity(self):
        from . import crud
        from .demo_platform import TAG, day, stamp
        from .modules import continuity as B, crisis as CR
        from .schema import RESOURCES
        db, r = self.db, random.Random(20261205)
        admin = Principal("selin.aydin", "ADMIN", "system", "Selin Aydın")
        plans = {p["title"]: p["id"] for p in rows(db, "SELECT id, title FROM tdr_bc_plans")}
        if not plans:
            return
        windows = list(B.WINDOWS)
        # BİA: henüz analizi olmayan süreçler
        for process, company, unit, owner, mtpd_index, rto, rpo, status, apps in (
                ("Kimlik ve Erişim Yönetimi", "Demo Teknoloji A.Ş.", "Bilgi Güvenliği", "okan.yildiz", 3, 8, 1, "approved",
                 ("Kimlik Yönetimi (IAM)",)),
                ("Finans ve Muhasebe", "Demo Holding A.Ş.", "Finans", "Ayla Çetin", 4, 24, 4, "approved", ("ERP Uygulaması",)),
                ("Satış ve Sipariş Yönetimi", "Demo Teknoloji A.Ş.", "Operasyon", "kerem.aksoy", 3, 12, 2, "in_review",
                 ("CRM Uygulaması", "Müşteri Portalı")),
                ("İnsan Kaynakları", "Demo Holding A.Ş.", "İnsan Kaynakları", "Nazlı Er", 6, 72, 24, "approved",
                 ("ERP Uygulaması",)),
                ("Günlük/Log Yönetimi", "Demo Teknoloji A.Ş.", "Bilgi Güvenliği", "okan.yildiz", 5, 48, 1, "draft",
                 ("SIEM ve Log Platformu",)),
                ("Zafiyet Yönetimi", "Demo Teknoloji A.Ş.", "Bilgi Güvenliği", "okan.yildiz", 6, 72, 24, "draft",
                 ("ITSM Platformu",))):
            process_id = self._process(process)
            if not process_id or one(db, "SELECT id FROM tdr_bias WHERE process_id=?", (process_id,)):
                continue
            bia_id = self.add("bias", {
                "title": f"{process} BİA", "process_id": process_id, "company_id": self._company(company),
                "org_unit_id": self._unit(unit), "owner": owner, "rto_hours": rto, "rpo_hours": rpo, "description": TAG,
                "peak_periods": "Ay sonu kapanışı ve kampanya dönemleri", "min_staff": r.randint(2, 6),
                "locations": "İstanbul merkez ofis; alternatif: uzaktan çalışma", "workaround": "Elle kayıt ve sonradan giriş",
                "vital_records": "Prosedürler, yetki matrisi, sistem yapılandırma kayıtları",
                "mbco": "Kritik işlemler öncelikli; diğer talepler sıraya alınır",
                "review_date": day(r.choice([60, 150, 240]))}, created_days_ago=r.randint(30, 260))
            for category in B.IMPACT_CATEGORIES:
                shift = r.choice([1, 2, 2, 3])
                for i, window in enumerate(windows):
                    level = min(5, max(1, i - mtpd_index + 4 - shift))
                    db.execute("INSERT INTO tdr_bia_impacts (bia_id, category, time_window, level, note) VALUES (?,?,?,?,?)",
                               (bia_id, category, window, level, None))
            mtpd_hours, criticality = B.derive(db, bia_id)
            db.execute("UPDATE tdr_bias SET mtpd_hours=?, criticality=?, prepared_by=? WHERE id=?",
                       (mtpd_hours, criticality, owner, bia_id))
            if status == "approved":
                db.execute("UPDATE tdr_bias SET status='approved', approved_by='selin.aydin', approved_at=? WHERE id=?",
                           (stamp(r.randint(15, 120)), bia_id))
            elif status == "in_review":
                db.execute("UPDATE tdr_bias SET status='in_review' WHERE id=?", (bia_id,))
            for name in apps:
                ci = self._by("cmdb_cis", "name", name)
                if ci:
                    db.execute("INSERT INTO tdr_bia_applications (bia_id, ci_id, required_rto_hours, note) VALUES (?,?,?,?) "
                               "ON CONFLICT DO NOTHING", (bia_id, ci, rto, "Süreç bu uygulama olmadan yürütülemez"))
        # tatbikat geçmişi ve takvimi
        exercises = [
            ("Çağrı ağacı testi — ilk yarıyıl", "call_tree", "Kriz İletişim Planı", 540, "completed", 30, 26, "successful",
             "Ekibin %92'sine 26 dakikada ulaşıldı; iki numara güncellendi."),
            ("Veri merkezi enerji kesintisi masa başı tatbikatı", "tabletop", "Veri Merkezi Felaket Kurtarma Planı", 500,
             "completed", None, None, "successful", "Karar yetkileri netleşti; jeneratör yakıt tedarik adımı eklendi."),
            ("Ödeme ağ geçidi yedek siteye geçiş", "functional", "Ödeme Hizmetleri Süreklilik Planı", 430, "completed", 120,
             175, "failed", "Yedek sitede sertifika süresi dolmuştu; geçiş hedefin 55 dakika üzerinde tamamlandı."),
            ("Pandemi senaryosu yürüyüş tatbikatı", "walkthrough", "Kurumsal İş Sürekliliği Planı", 380, "completed", None,
             None, "partially_successful", "Uzaktan çalışma kapasitesi yeterli; çağrı merkezi lisansları eksikti."),
            ("Çağrı ağacı testi — ikinci yarıyıl", "call_tree", "Kriz İletişim Planı", 330, "completed", 30, 34,
             "partially_successful", "Mesai dışı ulaşımda 8 dakika gecikme; yedek irtibat kişileri tanımlandı."),
            ("Yedekten veritabanı geri yükleme simülasyonu", "simulation", "Veri Merkezi Felaket Kurtarma Planı", 280,
             "completed", 240, 205, "successful", "Kritik veritabanı 3 saat 25 dakikada geri yüklendi."),
            ("Fidye yazılımı yönetim kurulu masa başı tatbikatı", "tabletop", "Kurumsal İş Sürekliliği Planı", 225,
             "cancelled", None, None, None, None),
            ("Ödeme ağ geçidi yedek siteye geçiş (tekrar)", "functional", "Ödeme Hizmetleri Süreklilik Planı", 190,
             "completed", 120, 98, "successful", "Önceki tatbikat bulguları kapatıldı; geçiş 98 dakikada tamamlandı."),
            ("Tedarikçi kesintisi senaryosu", "tabletop", "Kurumsal İş Sürekliliği Planı", 55, "completed", None, None,
             "partially_successful", "Alternatif tedarikçi sözleşmesi yok; satın alma eylem planı açıldı."),
            ("Kriz iletişimi basın açıklaması provası", "simulation", "Kriz İletişim Planı", -38, "planned", None, None, None,
             None),
            ("İkincil veri merkezinde tam geçiş", "full_scale", "Veri Merkezi Felaket Kurtarma Planı", -150, "planned", 240,
             None, None, None),
        ]
        scenarios = {"call_tree": "Mesai dışı kriz bildirimi; ekibe 30 dakika içinde ulaşılmalı.",
                     "tabletop": "Senaryo adım adım tartışılır; karar noktaları ve roller sınanır.",
                     "functional": "Birincil site kullanılamıyor; kritik hizmet yedek siteye taşınır.",
                     "walkthrough": "Plan adımları ilgili ekiplerle tek tek gözden geçirilir.",
                     "simulation": "Gerçekçi koşullarda kurtarma adımları canlı olmayan ortamda uygulanır.",
                     "full_scale": "Tüm kritik hizmetler ikincil veri merkezinden 24 saat sürdürülür."}
        for title, kind, plan, ago, status, target, achieved, outcome, lessons in exercises:
            if plan not in plans or one(db, "SELECT id FROM tdr_bc_exercises WHERE title=?", (title,)):
                continue
            data = {"code": self._vcode(RESOURCES["bc_exercises"], day(-ago)), "title": title, "exercise_type": kind,
                    "plan_id": plans[plan], "scenario": scenarios[kind], "planned_date": day(-ago),
                    "objectives": "Plan adımlarının, rollerin ve hedef sürelerin doğrulanması",
                    "facilitator": r.choice(["Kerem Aksoy", "Selin Aydın"]),
                    "participants": "BT Altyapı, Operasyon, Bilgi Güvenliği, Kurumsal İletişim",
                    "target_recovery_minutes": target}
            if status == "completed":
                data.update({"status": "completed", "actual_date": day(-ago), "achieved_recovery_minutes": achieved,
                             "outcome": outcome, "lessons_learned": lessons, "report": TAG})
            elif status == "cancelled":
                data.update({"status": "cancelled", "cancel_reason": "Yönetim kurulu takvimi nedeniyle iptal edildi; "
                                                                    "bir sonraki çeyreğe taşındı."})
            exercise_id = crud.insert(db, RESOURCES["bc_exercises"], {k: v for k, v in data.items() if v is not None}, None)
            self._backdate("bc_exercises", exercise_id, max(ago + 30, 5))
            if outcome in ("failed", "partially_successful") and ago < 400:
                finding_id = crud.insert(db, RESOURCES["findings"], {
                    "code": self._vcode(RESOURCES["findings"], day(-ago)), "title": f"Tatbikat bulgusu: {lessons.split(';')[0]}"[:200],
                    "source": "exercise", "severity": "high" if outcome == "failed" else "medium", "status": "open",
                    "owner": "mehmet.kaya", "due_date": day(-ago + 60), "process_id": self._process("Hizmet Sürekliliği"),
                    "description": f"{title} sırasında tespit edildi. {TAG}"}, None)
                db.execute("UPDATE tdr_findings SET created_by='kerem.aksoy', created_at=? WHERE id=?", (stamp(ago), finding_id))
                if ago > 120:
                    db.execute("UPDATE tdr_findings SET status='closed', closure_note=?, closed_at=? WHERE id=?",
                               ("Sonraki tatbikatta doğrulandı.", stamp(ago - 60), finding_id))
                db.execute("INSERT INTO tdr_bc_exercise_findings (exercise_id, finding_id) VALUES (?,?)", (exercise_id, finding_id))
        # kapanmış kriz geçmişi
        crises = [
            ("Ödeme ağ geçidine dağıtık hizmet engelleme saldırısı", "critical", "Ödeme Hizmetleri Süreklilik Planı",
             "Demo Ödeme Hizmetleri A.Ş.", 470, 6, "Kerem Aksoy",
             "Saldırı trafiği DDoS koruma hizmetine yönlendirildi; işlemler 2 saatte normale döndü.",
             "DDoS koruma hizmetinin otomatik devreye girme eşiği düşürüldü."),
            ("Fidye yazılımı şüphesi: dosya sunucusunda toplu şifreleme", "high", "Kurumsal İş Sürekliliği Planı",
             "Demo Teknoloji A.Ş.", 310, 20, "Okan Yıldız",
             "Etkilenen sunucu yalıtıldı; dosyalar değişmez yedekten geri yüklendi, veri kaybı 2 saatle sınırlı kaldı.",
             "Değişmez yedek kapsamı tüm dosya sunucularına genişletildi."),
            ("Çağrı merkezi binasında su baskını", "medium", "Kurumsal İş Sürekliliği Planı", "Demo Teknoloji A.Ş.", 205, 30,
             "Zeynep Demir", "Temsilciler 3 saat içinde uzaktan çalışmaya geçti; çağrı kaybı %6.",
             "Uzaktan çalışma kiti çağrı merkezi ekibinin tamamına dağıtıldı."),
            ("Bulut sağlayıcının bölgesel kesintisi", "high", "Veri Merkezi Felaket Kurtarma Planı", "Demo Teknoloji A.Ş.",
             196, 9, "Mehmet Kaya", "Kritik iş yükleri ikincil bölgeye taşındı; müşteri portalı 75 dakika kesintili.",
             "Bölgeler arası otomatik yük devri yapılandırıldı."),
        ]
        for title, severity, plan, company, ago, hours, commander, summary, lessons in crises:
            if plan not in plans or one(db, "SELECT id FROM tdr_bc_incidents WHERE title=?", (title,)):
                continue
            incident = crud.insert(db, CR.INCIDENTS, {
                "code": self._vcode(CR.INCIDENTS, day(-ago)), "title": title, "severity": severity, "status": "closed",
                "description": f"{title}. {TAG}", "company_id": self._company(company), "commander": commander,
                "declared_by": "kerem.aksoy", "declared_at": stamp(ago, 2)}, admin)
            db.execute("INSERT INTO tdr_bc_incident_plans (incident_id, plan_id) VALUES (?,?) ON CONFLICT DO NOTHING",
                       (incident, plans[plan]))
            for step in rows(db, "SELECT * FROM tdr_bc_plan_steps WHERE plan_id=? ORDER BY position", (plans[plan],)):
                db.execute("INSERT INTO tdr_bc_incident_tasks (incident_id, plan_id, phase, position, action, responsible, "
                           "target_minutes, status, done_at, done_by, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                           (incident, plans[plan], step["phase"], step["position"], step["action"], step["responsible"],
                            step["target_minutes"], "done" if step["position"] % 5 else "skipped",
                            stamp(ago, min(2 + step["position"], 22)), "kerem.aksoy", stamp(ago, 2)))
            end_hour = min(2 + hours, 23)
            for hour, kind, text in ((2, "status", "Kriz ilan edildi; plan devreye alındı."),
                                     (3, "decision", "Etkilenen hizmetler için geçici çözüm kararı verildi."),
                                     (4, "communication", "Müşterilere ve iş birimlerine ön bilgilendirme yapıldı."),
                                     (end_hour, "status", "Hizmetler normale döndü; izleme sürüyor.")):
                db.execute("INSERT INTO tdr_bc_incident_log (incident_id, kind, text, author, logged_at, audience) "
                           "VALUES (?,?,?,?,?,?)", (incident, kind, text, "kerem.aksoy", stamp(ago, min(hour, 23)),
                                                    "customers" if kind == "communication" else None))
            db.execute("UPDATE tdr_bc_incidents SET recovered_at=?, closed_at=?, summary=?, lessons_learned=?, created_at=? "
                       "WHERE id=?", (stamp(ago, end_hour), stamp(max(ago - 2, 0), 12), summary, lessons, stamp(ago, 2), incident))

    # -------------------------------------------------------------- anket kampanyaları (memnuniyet ve risk geçmişi)
    def _survey_answer(self, r, camp, target_id, username, level, submitted_ago, invitation=None):
        """Yanıtı uygulamanın kendi işlevleriyle (görünürlük, değer denetimi, puan) yazar ve gönderir."""
        import json as _json
        from .demo import COMMENTS
        from .demo_platform import stamp
        from .modules import surveys as SV
        db = self.db
        form = SV.structure(db, camp["template_id"])
        values, scored = {}, []
        for q in form["questions"]:
            if q["show_if"] and not SV.visible(q, {x["code"]: values.get(x["id"]) for x in form["questions"]
                                                   if x["id"] in values}):
                continue
            kind = q["kind"]
            if kind == "scale_1_5":
                value = max(1, min(5, round(r.gauss(1 + 4 * level, 0.7))))
            elif kind == "nps_0_10":
                value = max(0, min(10, round(r.gauss(10 * level, 1.5))))
            elif kind == "yes_no":
                good = [o["value"] for o in q["options"] if o["score"] == 100][0]
                value = good if r.random() < level else [o["value"] for o in q["options"] if o["value"] != good][0]
            elif kind == "text":
                if r.random() < 0.6:
                    continue
                value = r.choice(COMMENTS)
            else:
                continue
            values[q["id"]] = value
        response_id = db.execute(
            "INSERT INTO tdr_survey_responses (campaign_id, target_id, invitation_id, respondent, respondent_key, status, "
            "started_at) VALUES (?,?,?,?,?,'draft',?)",
            (camp["id"], target_id, None if camp["anonymous"] else invitation, None if camp["anonymous"] else username,
             SV._key(camp, username, target_id), stamp(submitted_ago + 1))).lastrowid
        by_id = {q["id"]: q for q in form["questions"]}
        for qid, value in values.items():
            text, number, many, score = SV.check_value(by_id[qid], value)
            db.execute("INSERT INTO tdr_survey_answers (response_id, question_id, value_text, value_number, values_json, "
                       "score) VALUES (?,?,?,?,?,?)", (response_id, qid, text, number, _json.dumps(many) if many else None,
                                                       score))
            if score is not None and by_id[qid]["weight"]:
                scored.append((by_id[qid]["weight"], score))
        total = sum(w for w, _ in scored)
        db.execute("UPDATE tdr_survey_responses SET status='submitted', score=?, submitted_at=? WHERE id=?",
                   (round(sum(w * s for w, s in scored) / total, 1) if total else None, stamp(submitted_ago), response_id))
        return response_id

    def volume_surveys(self):
        from . import crud
        from .demo_platform import TAG, day, stamp
        from .schema import RESOURCES
        db, r = self.db, random.Random(20261206)
        templates = {t["purpose"]: t["id"] for t in rows(db, "SELECT id, purpose FROM tdr_survey_templates WHERE status='published' "
                                                             "AND purpose IN ('satisfaction','risk') ORDER BY version, id")}
        if len(templates) < 2:
            return
        critical = rows(db, "SELECT id, name FROM tdr_suppliers WHERE tier='critical' AND status='active' ORDER BY id")
        important = rows(db, "SELECT id, name FROM tdr_suppliers WHERE tier='important' AND status='active' ORDER BY id LIMIT 6")
        cloud = rows(db, "SELECT DISTINCT s.id, s.name FROM tdr_suppliers s JOIN tdr_supplier_type_map m ON m.supplier_id=s.id "
                         "JOIN tdr_supplier_types t ON t.id=m.type_id WHERE s.status='active' AND t.name LIKE ? "
                         "ORDER BY s.id LIMIT 5", ("%Bulut%",)) or critical[:3]
        quality = {s["id"]: random.Random(s["id"] * 7919).uniform(0.4, 0.92) for s in critical + important + cloud}
        people = ["mehmet.kaya", "deniz.koc", "okan.yildiz", "zeynep.demir", "kerem.aksoy", "ayse.yilmaz"]

        def answer(camp, target_id, username, level, submitted_ago, invitation=None):
            self._survey_answer(r, camp, target_id, username, level, submitted_ago, invitation)

        def half(ago):
            when = date.fromisoformat(day(-ago))
            return when.year, 1 if when.month <= 6 else 2, (when.month - 1) // 3 + 1

        specs = []
        for ago in (540, 360):
            y, h, _ = half(ago + 30)
            specs.append((f"{y} {'ilk' if h == 1 else 'ikinci'} yarı tedarikçi memnuniyeti", "satisfaction", "supplier",
                          "invited", 0, ago, ago - 40, critical + important, 4, 0.8, 0.0))
        for ago in (430, 250, 160, 75):
            y, _, q = half(ago + 15)
            specs.append((f"{y} {q}. çeyrek kritik tedarikçi risk değerlendirmesi", "risk", "supplier", "invited", 0, ago,
                          ago - 30, critical, 3, 0.75, -0.1))
        y, _, _ = half(420)
        specs.append((f"{y} satın alma süreci iç müşteri memnuniyeti", "satisfaction", "none", "all", 1, 420, 390, [], 0, 1.0,
                      0.05))
        specs.append(("Bulut hizmet sağlayıcıları memnuniyet anketi", "satisfaction", "supplier", "invited", 0, 6, None,
                      cloud, 3, 0.45, 0.0))
        y, h, _ = half(-40)
        specs.append((f"{y} {'ilk' if h == 1 else 'ikinci'} yarı tedarikçi memnuniyeti", "satisfaction", "supplier",
                       "invited", 0, None, None, critical + important, 0, 0, 0))
        closing = []
        for name, purpose, subject, audience, anonymous, opened, closed, targets, per_target, rate, shift in specs:
            if one(db, "SELECT id FROM tdr_survey_campaigns WHERE name=?", (name,)):
                continue
            created_ago = (opened if opened is not None else 0) + 5
            campaign_id = self.add("survey_campaigns", {
                "name": name, "template_id": templates[purpose], "subject": subject, "audience": audience,
                "anonymous": anonymous, "min_responses": 3, "owner": "ayse.yilmaz", "description": TAG,
                "period_start": day(-created_ago - 180), "period_end": day(-created_ago)}, created_days_ago=created_ago)
            target_ids = [self.add("survey_targets", {"campaign_id": campaign_id, "supplier_id": s["id"]}) for s in targets]
            if opened is None:
                continue
            db.execute("UPDATE tdr_survey_campaigns SET status='open', opened_at=?, closes_on=? WHERE id=?",
                       (stamp(opened), day(-(closed if closed is not None else -20)), campaign_id))
            camp = crud.get(db, RESOURCES["survey_campaigns"], campaign_id)
            if subject == "none":
                for person in people + ["elif.sahin", "can.ozturk", "selin.aydin"]:
                    if r.random() < rate:
                        answer(camp, None, person, r.uniform(0.5, 0.88) + shift, r.randint(closed + 1, opened - 1))
            else:
                for target_id, s in zip(target_ids, targets):
                    for person in r.sample(people, per_target):
                        inv = self.add("survey_invitations", {"campaign_id": campaign_id, "respondent": person,
                                                              "target_id": target_id})
                        if r.random() < rate:
                            ago = r.randint((closed or 0) + 1, max(opened - 1, (closed or 0) + 1))
                            answer(camp, target_id, person, min(max(quality[s["id"]] + shift + r.uniform(-0.08, 0.08), 0.05),
                                                                0.98), ago, inv)
                            db.execute("UPDATE tdr_survey_invitations SET status='answered', answered_at=? WHERE id=?",
                                       (stamp(ago), inv))
            if closed is not None:
                closing.append((campaign_id, stamp(closed, 18)))
        for campaign_id, closed_at in closing:
            db.execute("UPDATE tdr_survey_campaigns SET status='closed', closed_at=? WHERE id=?", (closed_at, campaign_id))


    def volume_sla_corrections(self):
        """SLA ölçüm düzeltmeleri (K-052, PRF-AN-02/03). Entegrasyon (MCP) kendi yazdığı üç ölçümü kaynak rapor yeniden
        üretilince düzeltir. Tedarikçi Yöneticisi içe aktarılmış iki çözüm süresini tedarikçinin düzeltilmiş raporuyla
        düzeltir; kaynak "Elle" olur. Bir MCP ölçümü mutabakat toplantısı sonrası elle düzeltilir; MCP o ölçümü artık
        değiştiremez. Düzeltmeler uygulamanın kendi işleviyle yazılır (değişmez satır + denetim izi)."""
        from .modules import performance as P
        db, r = self.db, random.Random(20261207)
        mcp = Principal("mcp", "MACHINE", "api_key", "MCP")
        manager = Principal("ayse.yilmaz", "SUPPLIER_MANAGER", "session", "Ayşe Yılmaz")
        ops = Principal("mehmet.kaya", "SUPPLIER_MANAGER", "session", "Mehmet Kaya")
        base = """SELECT m.*, d.target_value, d.direction FROM tdr_sla_measurements m JOIN tdr_sla_definitions d
            ON d.id=m.sla_id WHERE m.corrected_at IS NULL AND m.source=? AND d.unit=? ORDER BY m.period_start DESC, m.id"""
        missed = [m for m in rows(db, base, ("mcp", "percent")) if not m["met"]][:4]
        imported = rows(db, base, ("import", "hours"))[:2]
        plan = []
        for m in missed[:3]:
            plan.append((mcp, m, round(min(99.99, m["target_value"] + r.uniform(0.05, 0.35)), 2),
                         "ServiceNow erişilebilirlik raporu yeniden üretildi; onaylı bakım penceresi yanlışlıkla kesinti "
                         "sayılmıştı (sentetik).", "approved-query:availability:v3"))
        for m in imported:
            plan.append((manager, m, round(m["actual_value"] + r.uniform(1.2, 2.4), 1),
                         "Tedarikçinin aylık hizmet raporunda P1 çözüm süresi yanlış aktarılmış; düzeltilmiş rapor "
                         "tedarikçiden e-postayla alındı (sentetik).", "Düzeltilmiş tedarikçi raporu, ek: aylık rapor v2"))
        if len(missed) > 3:
            m = missed[3]
            plan.append((ops, m, round(m["actual_value"] + 0.12, 2),
                         "Tedarikçiyle mutabakat toplantısında kesinti süresi 40 dakika olarak uzlaşıldı; ServiceNow "
                         "kaydı kapanmadığı için değer elle düzeltildi (sentetik).", None))
        for principal, m, value, reason, note in plan:
            if value != m["actual_value"]:
                P.apply_correction(db, principal, m, value, reason, note)

    def volume_survey_lifecycle(self):
        """Anket şablonu yaşam döngüsü ve kampanya kapanışı (K-052, PRF-AN-22/25/31/37).
        - Memnuniyet şablonunun 2. sürümü yayımlanır, taslak kampanyalar yeni sürüme alınır, 1. sürüm kullanımdan
          kaldırılır. Açık "Bulut hizmet sağlayıcıları" kampanyası sürer; eski sürüme bağlı bir taslak kampanya
          başlatılamaz (kampanya ekranında uyarı).
        - Kapanış tarihi geçen bir kampanya sabah işiyle kendiliğinden kapanır (denetim izi ve sahibine bildirim).
        - Süren çeyrek risk değerlendirmesinde yanıtı en az eşiğe ulaşan tedarikçi için ara sonuçla risk açılır;
          az yanıtlı tedarikçiler sinyal üretmez."""
        from types import SimpleNamespace
        from . import audit, crud
        from .demo_platform import TAG, day, stamp
        from .modules import surveys as SV
        from .schema import RESOURCES
        db, r = self.db, random.Random(20261208)
        campaigns = RESOURCES["survey_campaigns"]
        manager = Principal("ayse.yilmaz", "SUPPLIER_MANAGER", "session", "Ayşe Yılmaz")

        def ctx(record_id, body=None):
            return SimpleNamespace(db=db, principal=manager, params={"id": record_id}, body=body or {}, app=self.app,
                                   query={})
        old = one(db, "SELECT * FROM tdr_survey_templates WHERE purpose='satisfaction' AND status='published' "
                      "ORDER BY version, id LIMIT 1")
        risk_template = one(db, "SELECT * FROM tdr_survey_templates WHERE purpose='risk' AND status='published' "
                                "ORDER BY version DESC, id DESC LIMIT 1")
        if not old or not risk_template:
            return
        standard = rows(db, "SELECT id FROM tdr_suppliers WHERE tier='standard' AND status='active' ORDER BY id LIMIT 4")
        important = rows(db, "SELECT id FROM tdr_suppliers WHERE tier='important' AND status='active' ORDER BY id DESC "
                             "LIMIT 4")
        critical = rows(db, "SELECT id FROM tdr_suppliers WHERE tier='critical' AND status='active' ORDER BY id")
        people = ["mehmet.kaya", "deniz.koc", "okan.yildiz", "zeynep.demir", "kerem.aksoy", "ayse.yilmaz"]

        def campaign(name, template_id, targets, created_ago, description=TAG):
            camp = self.add("survey_campaigns", {
                "name": name, "template_id": template_id, "subject": "supplier", "audience": "invited", "anonymous": 0,
                "min_responses": 3, "owner": "ayse.yilmaz", "description": description,
                "period_start": day(-created_ago - 90), "period_end": day(-created_ago)}, created_days_ago=created_ago)
            return camp, [self.add("survey_targets", {"campaign_id": camp, "supplier_id": s["id"]}) for s in targets]

        def run(camp_id, target_ids, opened, closes_on, answers):
            db.execute("UPDATE tdr_survey_campaigns SET status='open', opened_at=?, closes_on=? WHERE id=?",
                       (stamp(opened), closes_on, camp_id))
            camp = crud.get(db, campaigns, camp_id)
            for target_id, (count, level) in zip(target_ids, answers):
                for i, person in enumerate(r.sample(people, 4)):
                    inv = self.add("survey_invitations", {"campaign_id": camp_id, "respondent": person,
                                                          "target_id": target_id})
                    if i < count:
                        ago = r.randint(1, max(opened - 1, 1))
                        self._survey_answer(r, camp, target_id, person, level + r.uniform(-0.05, 0.05), ago, inv)
                        db.execute("UPDATE tdr_survey_invitations SET status='answered', answered_at=? WHERE id=?",
                                   (stamp(ago), inv))
            return camp

        # 1) eski sürüme bağlı taslak (kaldırmadan önce açılır; kaldırıldıktan sonra başlatılamaz)
        campaign("Lojistik ve kurye hizmetleri memnuniyeti", old["id"], standard[:3], 20,
                 TAG + ". Şablonun kaldırılan 1. sürümüne bağlı; başlatmak için Ayarlar'dan 2. sürümü seçin.")
        # 2) 2. sürüm: kopyala, giriş metnini güncelle, yayımla; diğer taslakları yeni sürüme al
        _, copy = SV.copy_template(ctx(old["id"]))
        db.execute("UPDATE tdr_survey_templates SET intro=?, description=? WHERE id=?",
                   ("Anket yaklaşık 3 dakika sürer. Yanıtlarınız tedarikçi değerlendirmesinde kullanılır.",
                    (old["description"] or "") + " Sürüm 2: giriş metni eklendi (sentetik).", copy["id"]))
        SV.publish(ctx(copy["id"]))
        for k in rows(db, "SELECT id FROM tdr_survey_campaigns WHERE template_id=? AND status='draft' AND name<>?",
                      (old["id"], "Lojistik ve kurye hizmetleri memnuniyeti")):
            crud.update(db, campaigns, k["id"], {"template_id": copy["id"]}, manager)
            audit.log(db, manager, "UPDATE", campaigns.name, k["id"], {"template_id": [old["id"], copy["id"]]},
                      description="Taslak kampanya şablonun yeni sürümüne alındı")
        SV.retire(ctx(old["id"]))
        # 3) kapanış tarihi geçen kampanya: sabah işi kapatır, sahibine bildirir
        expired, targets = campaign("Ofis ve tesis hizmetleri yarıyıl memnuniyeti", copy["id"], important, 45)
        run(expired, targets, 38, day(-2), [(2, 0.7), (1, 0.6), (3, 0.8), (0, 0)])
        SV.close_expired_campaigns(db, self.app)
        # 4) süren çeyrek risk değerlendirmesi: ara sonuçla risk (en az yanıt eşiğine ulaşan tedarikçi)
        if critical and self.enabled("risks"):
            camp_id, targets = campaign("Kritik tedarikçiler güvenlik ve süreklilik ara değerlendirmesi",
                                        risk_template["id"], critical[:5], 14)
            run(camp_id, targets, 12, day(18), [(3, 0.18), (2, 0.3), (1, 0.85), (3, 0.82), (2, 0.6)][:len(targets)])
            signals = SV.results(ctx(camp_id)).get("risk_signals", [])
            picked = [s["origin_ref"] for s in signals if s["category"] == "security" and not s["risk"]][:1]
            if picked:
                SV.apply_signals(ctx(camp_id, {"origin_refs": picked}))
            # PRF-AN-32 (K-065): başka bir sinyal yeni risk açmadan tedarikçinin aynı kategorideki açık riskine bağlanır
            linkable = [s for s in SV.results(ctx(camp_id)).get("risk_signals", []) if not s["risk"] and s["open_risks"]]
            if linkable:
                SV.link_signal(ctx(camp_id, {"origin_ref": linkable[0]["origin_ref"],
                                             "risk_id": linkable[0]["open_risks"][0]["id"]}))

    # -------------------------------------------------------------- firmalar ve çoklu ilişki türü (K-044)
    def volume_firms(self):
        """Aynı firmayla birden çok ilişki: tedarikçi olan müşteri, müşterimiz de olan tedarikçi, iş ortağı, bayi,
        danışman, belgelendirme kuruluşu, bağımsız denetçi, düzenleyici; sona ermiş ve aday ilişkiler."""
        from . import crud
        from .demo_platform import TAG, day
        from .modules import firms
        from .schema import RESOURCES
        db, F = self.db, RESOURCES["suppliers"]

        def firm(name, kinds, **extra):
            found = one(db, "SELECT id FROM tdr_suppliers WHERE name=?", (name,))
            if found:
                for kind in kinds.split(","):
                    firms.add_relation(db, found["id"], kind)
                firms.refresh_kinds(db, found["id"])
                return found["id"]
            tax_id = str(self.rnd.randint(1000000000, 9999999999))
            while one(db, "SELECT id FROM tdr_suppliers WHERE tax_id=?", (tax_id,)):   # yeniden yüklemede sayı tekrar eder
                tax_id = str(self.rnd.randint(1000000000, 9999999999))
            data = {"name": name, "relation_kinds": kinds, "country": "Türkiye", "description": TAG,
                    "tax_id": tax_id, **extra}
            return crud.insert(db, F, data, None)

        def relation(firm_id, kind, owner=None, start=None, note=None, status=None, end=None):
            firms.add_relation(db, firm_id, kind)
            sets, args = ["owner=?", "start_date=?", "note=?"], [owner, day(start) if start is not None else None, note]
            if status and kind != "supplier":
                sets.append("status=?")
                args.append(status)
            if end is not None:
                sets.append("end_date=?")
                args.append(day(end))
            db.execute(f"UPDATE tdr_firm_relations SET {', '.join(sets)} WHERE supplier_id=? AND relation=?",
                       (*args, firm_id, kind))
            firms.refresh_kinds(db, firm_id)

        # belgelendirme kuruluşları (sertifika kayıtlarındaki adlarla aynı)
        for name, city in (("Örnek Belgelendirme A.Ş.", "İstanbul"), ("Kurgu Sertifikasyon Ltd.", "Ankara")):
            fid = firm(name, "certification_body", city=city, owner="selin.aydin")
            relation(fid, "certification_body", "selin.aydin", -900, "ISO/IEC 27001, 20000-1 ve 22301 belgelendirme ve "
                     "gözetim denetimleri; akreditasyon kapsamı yıllık doğrulanır.")
        audit_firm = firm("Örnek Bağımsız Denetim ve YMM A.Ş.", "auditor", city="İstanbul", owner="can.ozturk")
        relation(audit_firm, "auditor", "can.ozturk", -730, "Yıllık ISAE 3402 tip II güvence raporu ve BT genel kontrolleri "
                 "denetimi; bağımsızlık beyanı her yıl alınır.")
        regulator = firm("Kurgu Sektör Düzenleme ve Denetleme Kurumu", "regulator", city="Ankara", owner="selin.aydin")
        relation(regulator, "regulator", "selin.aydin", -1500, "Ödeme hizmetleri lisansı kapsamında raporlama ve yerinde "
                 "denetim; yazışmalar Uyum biriminden yürütülür.")
        consultant = firm("Demo Strateji Danışmanlık Ltd. Şti.", "consultant", city="İstanbul", owner="kerem.aksoy")
        relation(consultant, "consultant", "kerem.aksoy", -240, "İş sürekliliği programı olgunluk değerlendirmesi "
                 "(proje bazlı, sözleşme ile sınırlı erişim).")
        dealer = firm("Örnek Bölgesel Dağıtım A.Ş.", "dealer", city="İzmir", owner="zeynep.demir")
        relation(dealer, "dealer", "zeynep.demir", -420, "Ege bölgesinde yönetilen hizmet paketlerinin satışı ve ilk seviye destek.")
        old_dealer = firm("Kurgu Eski Bayi Ltd. Şti.", "dealer", city="Bursa", owner="zeynep.demir")
        relation(old_dealer, "dealer", "zeynep.demir", -1300, "Bayilik sözleşmesi yenilenmedi; açık hak ediş kalmadı.",
                 status="ended", end=-120)
        partner = firm("Kurgu Çözüm Ortaklığı A.Ş.", "partner,customer", city="İstanbul", owner="deniz.koc")
        relation(partner, "partner", "deniz.koc", -560, "Ortak teklif ve entegrasyon projeleri; gelir paylaşımlı iş ortaklığı.")
        relation(partner, "customer", "zeynep.demir", -300, "Kendi müşterileri için yönetilen izleme hizmeti alıyor.")
        prospect = firm("Kurgu Lojistik A.Ş.", "customer", city="Kocaeli", owner="zeynep.demir")
        relation(prospect, "customer", "zeynep.demir", -20, "Yönetilen bulut hizmeti için teklif aşamasında.", status="prospect")
        landlord = firm("Demo Gayrimenkul Yatırım A.Ş.", "other", city="İstanbul", owner="ayse.yilmaz")
        relation(landlord, "other", "ayse.yilmaz", -2000, "Genel müdürlük binasını kiraya veren; fiziksel güvenlik "
                 "ve bina sürekliliği yükümlülükleri kira sözleşmesinde.")
        # müşterimiz olan firma bize de hizmet veriyor (sigorta): tek kayıt, iki ilişki
        insurer = one(db, "SELECT id FROM tdr_suppliers WHERE name=?", ("Örnek Sigorta A.Ş.",))
        if insurer:
            db.execute("UPDATE tdr_suppliers SET tier='important', segment='routine', owner=COALESCE(owner, ?), "
                       "city=COALESCE(city, ?) WHERE id=?", ("ayse.yilmaz", "İstanbul", insurer["id"]))
            relation(insurer["id"], "supplier", "ayse.yilmaz", -700, "Mesleki sorumluluk ve siber risk sigortası poliçeleri.")
            relation(insurer["id"], "customer", "zeynep.demir", -1100, "Çekirdek sigortacılık uygulamalarının barındırılması.")
            if not one(db, "SELECT id FROM tdr_contracts WHERE supplier_id=?", (insurer["id"],)):
                crud.insert(db, RESOURCES["contracts"], {"supplier_id": insurer["id"], "title": "Siber risk sigorta poliçesi",
                                                         "start_date": day(-200), "end_date": day(165), "notice_days": 30,
                                                         "source_system": "manual"}, None)
        # tedarikçimiz olan firmalardan biri müşterimiz, biri iş ortağımız, biri bağımsız denetçimiz
        picks = rows(db, f"""SELECT id, name FROM tdr_suppliers s WHERE status='active' AND {firms.supplier_only("s")}
            AND NOT EXISTS (SELECT 1 FROM tdr_firm_relations r WHERE r.supplier_id=s.id AND r.relation<>'supplier')
            ORDER BY CASE tier WHEN 'critical' THEN 0 WHEN 'important' THEN 1 ELSE 2 END, id LIMIT 3""")
        if picks:
            both = picks[0]
            relation(both["id"], "customer", "zeynep.demir", -365, "Kendi şube ağı için bizden yönetilen ağ hizmeti alıyor.")
            if not one(db, "SELECT id FROM tdr_companies WHERE firm_id=?", (both["id"],)):
                crud.insert(db, RESOURCES["companies"], {"name": both["name"], "kind": "customer", "firm_id": both["id"],
                                                         "sector": "Bilgi teknolojileri", "country": "Türkiye",
                                                         "description": TAG}, None)
        if len(picks) > 1:
            relation(picks[1]["id"], "partner", "deniz.koc", -500, "Bulut pazar yeri üzerinden ortak çözüm sunumu.")
        if len(picks) > 2:
            relation(picks[2]["id"], "consultant", "kerem.aksoy", -150, "Sızma testi sonrası iyileştirme danışmanlığı.")


    # -------------------------------------------------------------- görev ayrılığı ve onay örnekleri (K-047)
    def volume_segregation(self):
        """Dört gözlü kritik kontrol icraları (Yönetici onayı bekleyen ve vekâleten onaylanan), uyum onayı bekleyen ve
        onaylanmış yapay zekâ sınıflandırmaları; önceki sürümde yüklenen kayıtlarda teslim eden, son düzenleyen ve onaya
        gönderen alanları doldurulur."""
        import json
        from . import crud
        from .demo_platform import TAG, day, stamp
        from .modules import ai_inventory as A, control_tasks as T
        from .schema import RESOURCES
        db = self.db

        def unit(name):
            return (one(db, "SELECT id FROM tdr_org_units WHERE name=?", (name,)) or {}).get("id")

        def control(name, owner, performer, criticality, condition, unit_name):
            found = one(db, "SELECT * FROM tdr_controls WHERE name=?", (name,))
            if found:
                return dict(found)
            cid = crud.insert(db, RESOURCES["controls"], {
                "name": name, "owner": owner, "performer": performer, "criticality": criticality,
                "execution_mode": "manual", "frequency": "on_demand", "task_trigger": "event", "task_condition": condition,
                "org_unit_id": unit(unit_name), "method": f"Talep kaydı, onay izi ve sistemdeki değişiklik karşılaştırılır. ({TAG})",
                "expected_result": "Her değişiklik onaylı ve kayıtla tutarlı."}, None)
            return dict(one(db, "SELECT * FROM tdr_controls WHERE id=?", (cid,)))

        def task(ctl, note, days_ago, **fields):
            tid = crud.insert(db, T.TASKS, {"control_id": ctl["id"], "trigger": "event", "title": f"{ctl['name']} — {note}",
                                            "trigger_note": note, "due_date": day(5 - days_ago),
                                            "assignee": ctl["performer"] or ctl["owner"], "reviewer": ctl["performer"] and ctl["owner"],
                                            "org_unit_id": ctl["org_unit_id"], "created_by": ctl["owner"]}, None)
            fields = {"created_at": stamp(days_ago, 9), "updated_at": stamp(max(days_ago - 1, 0), 15), **fields}
            sets = ", ".join(f"{k}=?" for k in fields)
            db.execute(f"UPDATE tdr_control_tasks SET {sets} WHERE id=?", (*fields.values(), tid))
            return tid

        # 1) kritik kontrol, uygulayıcı yok: sahibin icrası Yönetici onayını bekler (dört göz, ikinci kişi tanımlı değil)
        crit = control("Ayrıcalıklı hesap erişim talebi onayı", "okan.yildiz", None, "critical",
                       "Her ayrıcalıklı (yönetici) hesap talebinde", "Bilgi Güvenliği")
        task(crit, "Talep ERS-2041: veritabanı yönetici hesabı", 3, status="submitted", result="effective", population=1,
             exceptions=0, notes=f"Talep, yönetici onayı ve hesap açılışı karşılaştırıldı; uyumlu. ({TAG})",
             performed_by="okan.yildiz", performed_at=stamp(2, 11))
        done = task(crit, "Talep ERS-2017: güvenlik duvarı yönetici hesabı", 20, status="completed", result="effective",
                    population=1, exceptions=0, notes=f"Onay izi ve hesap yetkileri uyumlu. ({TAG})",
                    performed_by="okan.yildiz", performed_at=stamp(19, 11), reviewed_by="selin.aydin",
                    reviewed_at=stamp(18, 16), review_note="Dört göz: ikinci kişi tanımlı olmadığı için Yönetici onayladı.")
        # 2) yüksek kontrol, uygulayıcı var: sahip izindeyken Yönetici vekâleten onaylar (gerekçeli, işaretli)
        high = control("Yedekten geri yükleme doğrulaması", "mehmet.kaya", "kerem.aksoy", "high",
                       "Her kritik sistem geri yükleme testinde", "Operasyon")
        behalf = task(high, "Geri yükleme testi GYT-118: ERP veritabanı", 12, status="completed", result="effective",
                      population=3, exceptions=0, notes=f"Üç tablo karşılaştırıldı; kayıt sayıları ve sağlama toplamları aynı. ({TAG})",
                      performed_by="kerem.aksoy", performed_at=stamp(11, 14), reviewed_by="selin.aydin",
                      reviewed_at=stamp(9, 10), review_on_behalf=1,
                      review_note="Kontrol sahibi yıllık izinde; tutanak ve sağlama toplamları yeterli.")
        task(high, "Geri yükleme testi GYT-124: dosya sunucusu", 2, status="submitted", result="effective", population=2,
             exceptions=0, notes=f"İki klasör geri yüklendi, dosya sayısı tutarlı. ({TAG})", performed_by="kerem.aksoy",
             performed_at=stamp(1, 16))
        for tid, actor, when, extra in ((done, "selin.aydin", stamp(18, 16), None),
                                        (behalf, "selin.aydin", stamp(9, 10), "mehmet.kaya")):
            db.execute("INSERT INTO tdr_audit_log (occurred_at, actor, auth_type, method, object_type, object_id, description, "
                       "changes_json) VALUES (?,?,?,?,?,?,?,?)",
                       (when, actor, "system", "REVIEW", "control_tasks", str(tid), "approve",
                        json.dumps({"decision": "approve", "on_behalf_of": extra}, ensure_ascii=False)))

        # 3) yapay zekâ: istisna ile yüksek risk dışı çıkan sınıflandırmalar uyum onayına gider
        def ai(name, purpose, unit_name, owner, answers, by, days_ago, review=None):
            if one(db, "SELECT id FROM tdr_ai_systems WHERE name=?", (name,)):
                return
            sid = self.add("ai_systems", {"name": name, "purpose": purpose, "role": "deployer", "lifecycle": "pilot",
                                          "owner": owner, "org_unit_id": unit(unit_name), "review_date": day(150)}, days_ago + 5)
            result = A.classify(answers, "deployer")
            stored = {**result, "classified_by": by, "classified_at": stamp(days_ago, 11)}
            status = "approved" if review else "pending"
            db.execute("""UPDATE tdr_ai_systems SET risk_class=?, risk_basis=?, classification_json=?, classified_by=?,
                classified_at=?, classification_status=?, classification_reviewer=?, classification_reviewed_at=?,
                classification_note=? WHERE id=?""",
                       (result["risk_class"], "\n".join(result["basis"]), json.dumps(stored, ensure_ascii=False), by,
                        stamp(days_ago, 11), status, review and review[0], review and stamp(review[1], 15),
                        review and review[2], sid))
            history = [("submitted", by, None, days_ago, 11)]
            if review:
                history.append(("approved", review[0], review[2], review[1], 15))
            for event, actor, note, ago, hour in history:
                db.execute("""INSERT INTO tdr_ai_classifications (ai_system_id, event, risk_class, answers_json, actor, note,
                    created_at) VALUES (?,?,?,?,?,?,?)""", (sid, event, result["risk_class"],
                                                           json.dumps(result["answers"], ensure_ascii=False), actor, note,
                                                           stamp(ago, hour)))

        ai("Eğitim içerik önerici", "Çalışanlara rolüne göre eğitim modülü önerir; sınav sonucu veya terfi kararı vermez.",
           "İnsan Kaynakları", "deniz.koc",
           {"annex_iii": ["education"], "derogation": "preparatory"}, "deniz.koc", 2)
        ai("Aday ilanı metin düzenleyici", "İş ilanı metnini dil ve kapsayıcılık açısından düzenler; aday seçmez.",
           "İnsan Kaynakları", "zeynep.demir", {"annex_iii": ["employment"], "derogation": "narrow_procedural",
                                     "transparency": ["synthetic"]}, "zeynep.demir", 25,
           ("ayse.yilmaz", 21, "Aday değerlendirmesine girmediği ilan sürecinde doğrulandı; md. 6(4) kaydı dosyada."))

        # 4) önceki sürümde yüklenen kayıtlar: teslim eden, son düzenleyen ve onaya gönderen
        db.execute("UPDATE tdr_evidence_requests SET submitted_by=assignee WHERE submitted_by IS NULL "
                   "AND status IN ('submitted','accepted','rejected')")
        db.execute("UPDATE tdr_dpias SET last_edited_by=prepared_by WHERE last_edited_by IS NULL")
        db.execute("UPDATE tdr_dpias SET submitted_by=prepared_by WHERE submitted_by IS NULL "
                   "AND status IN ('in_review','approved','rejected')")

    # -------------------------------------------------------------- kayıt bütünlüğü örnekleri (K-048)
    def volume_integrity(self):
        """Sonuçlandırılmış denetimlerin mühürlü rapor sürümleri ve bir gerekçeli düzeltme; DÖF'süz kapanış
        gerekçesi; geç kaydedilen kontrol icraları; yeniden değerlendirilmesi gereken riskler; taslak ve düzeltme
        performans değerlendirmeleri; gerekçeli tarih düzeltmeleri (KVKK başvurusu, ihlal tespit zamanı)."""
        import json
        from types import SimpleNamespace
        from .demo_platform import TAG, day, stamp
        from .modules import assurance as AS
        db = self.db
        auditor = SimpleNamespace(username="selin.aydin", role="AUDITOR", auth_type="system", external=False)

        # 1) denetim: sonuçlandırılmış denetimlerin raporu sürüm 1 olarak mühürlenir; birinde gerekçeli düzeltme
        done = rows(db, "SELECT id, conclusion, actual_end FROM tdr_audits a WHERE status IN ('completed','closed') "
                        "AND NOT EXISTS (SELECT 1 FROM tdr_audit_report_versions v WHERE v.audit_id=a.id) ORDER BY id")
        for item in done:
            AS.seal_report(db, item["id"], auditor, "Denetim sonuçlandırıldı (demo: sürüm saklama öncesi kayıt)")
        target = next((a for a in reversed(done) if a["conclusion"]), None)
        if target:
            old = target["conclusion"]
            new = old.rstrip(". ") + ". Not: Örneklem 25 iş günü; iki istisna yönetim yanıtıyla kapatıldı."
            reason = "Sonuç metninde örneklem büyüklüğü ve istisnaların kapanışı eksik yazılmıştı."
            db.execute("UPDATE tdr_audits SET conclusion=?, revision=revision+1 WHERE id=?", (new, target["id"]))
            db.execute("INSERT INTO tdr_audit_corrections (audit_id, corrected_at, corrected_by, reason, changes_json) "
                       "VALUES (?,?,?,?,?)", (target["id"], stamp(3, 14), "selin.aydin", reason,
                                              json.dumps({"önceki": {"conclusion": old}, "yeni": {"conclusion": new}},
                                                         ensure_ascii=False)))
            AS.seal_report(db, target["id"], auditor, "Düzeltme: " + reason)
            db.execute("INSERT INTO tdr_audit_log (occurred_at, actor, auth_type, method, object_type, object_id, description, "
                       "changes_json) VALUES (?,?,?,?,?,?,?,?)",
                       (stamp(3, 14), "selin.aydin", "system", "CORRECT", "audits", str(target["id"]), TAG,
                        json.dumps({"önceki": {"conclusion": old}, "yeni": {"conclusion": new}, "reason": reason},
                                   ensure_ascii=False)))

        # 2) bulgu: tamamlanmış DÖF'ü olmadan kapanmış yüksek/kritik bulgulara kapanış gerekçesi
        for f in rows(db, """SELECT id FROM tdr_findings f WHERE status='closed' AND severity IN ('high','critical')
                AND no_action_reason IS NULL AND NOT EXISTS (SELECT 1 FROM tdr_grc_actions a WHERE a.finding_id=f.id
                AND a.status='completed') ORDER BY id"""):
            db.execute("UPDATE tdr_findings SET no_action_reason=? WHERE id=?",
                       ("Eksiklik denetim sırasında giderildi; düzeltme kanıtı çalışma kâğıdına eklendi, ayrı DÖF gerekmedi.",
                        f["id"]))

        # 3) kontrol görevleri: sisteme kayıt zamanı (eski kayıtlarda beyan tarihi); birkaçı son tarihten sonra kaydedilmiş
        db.execute("UPDATE tdr_control_tasks SET submitted_at=performed_at WHERE submitted_at IS NULL "
                   "AND performed_at IS NOT NULL AND status IN ('submitted','completed')")
        db.execute("UPDATE tdr_control_tasks SET cancelled_at=updated_at WHERE status='cancelled' AND cancelled_at IS NULL")
        late = rows(db, "SELECT id, due_date FROM tdr_control_tasks WHERE status='completed' AND due_date < ? "
                        "ORDER BY id DESC LIMIT 3", (day(-30),))
        for t in late:                   # son tarihten 2 gün sonra sisteme kaydedilmiş (KNT-AN-11: geç icra)
            db.execute("UPDATE tdr_control_tasks SET submitted_at=? WHERE id=?",
                       (stamp((date.today() - date.fromisoformat(str(t["due_date"])[:10])).days - 2, 10), t["id"]))

        # 4) risk: değerlendirmeden sonra olasılığı artan iki risk yeniden değerlendirme bekler
        for r in rows(db, """SELECT id, likelihood, impact FROM tdr_supplier_risks WHERE status IN ('open','in_treatment')
                AND residual_score IS NOT NULL AND likelihood < 5 AND needs_reassessment=0 ORDER BY id LIMIT 2"""):
            db.execute("UPDATE tdr_supplier_risks SET likelihood=?, inherent_score=?, needs_reassessment=1 WHERE id=?",
                       (r["likelihood"] + 1, (r["likelihood"] + 1) * r["impact"], r["id"]))

        # 5) performans: taslak değerlendirme (puanların bir kısmı girilmiş) ve önceki değerlendirmenin yerine geçen düzeltme
        if self.enabled("performance"):
            criteria = [c["id"] for c in rows(db, "SELECT id FROM tdr_review_criteria ORDER BY id")]
            picks = rows(db, """SELECT r.id, r.supplier_id, r.period_start, r.period_end FROM tdr_performance_reviews r
                JOIN tdr_suppliers s ON s.id=r.supplier_id WHERE r.status='completed' AND s.status='active'
                AND NOT EXISTS (SELECT 1 FROM tdr_performance_reviews n WHERE n.supersedes_id=r.id) ORDER BY r.period_end DESC LIMIT 2""")
            if len(picks) == 2 and criteria:
                draft = self.add("performance_reviews", {"supplier_id": picks[0]["supplier_id"], "period_start": day(-90),
                                                         "period_end": day(-1), "comment": f"Çeyrek değerlendirmesi; puanlama sürüyor. {TAG}"}, 2)
                db.execute("UPDATE tdr_performance_reviews SET reviewer='ayse.yilmaz' WHERE id=?", (draft,))
                for cid in criteria[:2]:
                    self.add("review_scores", {"review_id": draft, "criterion_id": cid, "score": 4})
                old = picks[1]
                fix = self.add("performance_reviews", {
                    "supplier_id": old["supplier_id"], "period_start": str(old["period_start"])[:10],
                    "period_end": str(old["period_end"])[:10], "supersedes_id": old["id"],
                    "comment": f"Teslimat raporu düzeltildikten sonra yeniden puanlandı. {TAG}",
                    "correction_reason": "Zamanında teslim puanı, sonradan düzeltilen teslimat raporuna göre girilmişti."}, 6)
                db.execute("UPDATE tdr_performance_reviews SET reviewer='mehmet.kaya' WHERE id=?", (fix,))
                for cid in criteria:
                    self.add("review_scores", {"review_id": fix, "criterion_id": cid, "score": 4 if cid == criteria[1] else 3})
                db.execute("UPDATE tdr_performance_reviews SET status='completed', completed_at=?, outcome='continue' "
                           "WHERE id=?", (stamp(5, 16), fix))

        # 6) KVKK: gerekçeli başvuru tarihi ve tespit zamanı düzeltmesi (açık kayıtlarda)
        req = one(db, "SELECT id FROM tdr_subject_requests WHERE status NOT IN ('answered','rejected') "
                      "AND date_change_reason IS NULL ORDER BY id LIMIT 1")
        if req:
            db.execute("UPDATE tdr_subject_requests SET date_change_reason=? WHERE id=?",
                       ("Başvuru KEP ile alındı; tarih KEP alındı bildirimine göre düzeltildi.", req["id"]))
        breach = one(db, "SELECT id FROM tdr_privacy_breaches WHERE status <> 'closed' "
                         "AND detected_at_change_reason IS NULL ORDER BY id LIMIT 1")
        if breach:
            db.execute("UPDATE tdr_privacy_breaches SET detected_at_change_reason=? WHERE id=?",
                       ("SOC kaydı incelendi: ilk alarm 40 dakika önce düşmüş, tespit zamanı alarm saatine çekildi.",
                        breach["id"]))

    def volume_operations(self):
        """Zamanlanmış işlerin son 35 günlük çalışma geçmişi (K-049): yedek, sunucu dışı kopya (yapılandırılmamış),
        aylık geri yükleme denemesi, CMDB kuralları, otomatik kontroller, sabah özeti ve son saatlerin gönderimleri.
        Bir gün otomatik kontroller kilit zaman aşımıyla hata vermiş, ertesi gün düzelmiştir."""
        from datetime import datetime, timezone
        db = self.db
        rng = random.Random(49)
        now = datetime.now(timezone.utc).replace(microsecond=0)
        controls = (one(db, "SELECT count(*) AS n FROM tdr_controls WHERE active=1 AND automation IS NOT NULL")
                    if self.enabled("grc") else None)
        auto = (controls or {}).get("n") or 14
        count = {t: one(db, f"SELECT count(*) AS n FROM {t}")["n"] for t in ("tdr_audit_log", "tdr_suppliers", "users")}
        runs = []

        def at(days_ago, hour, minute, seconds=0):
            moment = (now - timedelta(days=days_ago)).replace(hour=hour, minute=minute, second=0)
            return moment, moment + timedelta(seconds=seconds)

        size = 31.0
        for days_ago in range(35, -1, -1):
            size += rng.uniform(0.05, 0.4)
            start, end = at(days_ago, 2, 17, rng.randint(14, 26))
            if end <= now:
                dump = f"tedarik-{start.strftime('%Y%m%dT%H%M%SZ')}-daily.dump"
                runs.append(("backup", start, end, "ok", f"Yedek alındı: {dump} ({size:.0f}M)", None))
                runs.append(("backup.offsite", end, end + timedelta(seconds=1), "skipped",
                             "Sunucu dışı kopya yapılandırılmamış (secrets/backup_recipient.pem ve secrets/backup_offsite)", None))
                if start.day == 3:
                    r0, r1 = at(days_ago, 3, 7, rng.randint(16, 30))
                    runs.append(("restore.test", r0, r1, "ok",
                                 f"{dump} ({size:.0f}M) geri yüklendi: 188 tablo; {max(count['tdr_audit_log'] - days_ago * 9, 1)} "
                                 f"iz kaydı, {count['tdr_suppliers']} firma, {count['users']} kullanıcı; "
                                 f"{(r1 - r0).seconds} sn", None))
            start, end = at(days_ago, 3, 53, rng.randint(2, 6))
            if end <= now:
                runs.append(("cmdb.sync", start, end, "ok",
                             f"ServiceNow yapılandırılmadı; kurallar değerlendirildi: açık maruziyet {rng.randint(5, 9)}", None))
            start, end = at(days_ago, 4, 13, rng.randint(3, 9))
            if end <= now:
                if days_ago == 12:
                    runs.append(("grc.run", start, end, "failed", None,
                                 "OperationalError: canceling statement due to lock timeout"))
                else:
                    runs.append(("grc.run", start, end, "ok",
                                 f"{auto} otomatik kontrol çalıştı; {rng.randint(1, 4)} başarısız", None))
            start, end = at(days_ago, 4, 41, rng.randint(1, 4))
            if end <= now and start.weekday() < 5:
                runs.append(("notify.digest", start, end, "ok",
                             f"Hatırlatma: {rng.randint(3, 22)} ileti; özet: {rng.randint(18, 41)} ileti", None))
        for step in range(36, 0, -1):                      # son 6 saatin gönderimleri (10 dakikada bir)
            start = (now - timedelta(minutes=10 * step)).replace(second=0)
            sent = rng.choice((0, 0, 0, 1, 2, 4))
            runs.append(("notify.deliver", start, start + timedelta(seconds=1), "ok",
                         f"Gönderildi {sent}, hata 0, bekleyen 0", None))
        for job, start, end, status, summary, error in sorted(runs, key=lambda r: r[2]):
            db.execute("INSERT INTO tdr_job_runs (job, started_at, finished_at, status, summary, error) VALUES (?,?,?,?,?,?)",
                       (job, start.isoformat(), end.isoformat(), status, summary, error))


    def volume_people(self):
        """Kişi alanları kullanıcıya bağlanır (K-050): adı kayıtlarda geçen üç birim yöneticisine hesap açılır, ekip adıyla
        yazılmış sahipler kullanıcıya atanır (iki süreç ekip adıyla kalır), ayrılan personelin üzerinde birkaç açık iş
        bırakılır ve angajmanlara gözden geçirme takvimi verilir (FRM-AN-27): bir kısmı gecikmiş, bir kısmı yaklaşan."""
        from . import audit, people
        from .db import utcnow
        from .modules.core import next_engagement_review
        from .schema import RESOURCES
        from .session import provision
        db, now = self.db, utcnow()
        rng = random.Random(50)
        system = Principal("demo-seed", "ADMIN", "system", "Demo yükleyici")
        for username, name, role, unit in NEW_PEOPLE:
            if one(db, "SELECT id FROM users WHERE username=?", (username,)):
                continue
            provision(db, username, name)            # geçici parola kimseye verilmez; Yönetici gerekirse yeni parola verir
            user_id = one(db, "SELECT id FROM users WHERE username=?", (username,))["id"]
            db.execute("INSERT INTO tdr_user_roles (user_id, role, assigned_by, assigned_at) VALUES (?,?,?,?)",
                       (user_id, role, system.username, now))
            org = one(db, "SELECT id FROM tdr_org_units WHERE name=?", (unit,))
            if org:
                db.execute("INSERT INTO tdr_user_units (user_id, org_unit_id, assigned_by, assigned_at) VALUES (?,?,?,?) "
                           "ON CONFLICT DO NOTHING", (user_id, org["id"], system.username, now))
        users = {r["username"] for r in rows(db, "SELECT username FROM users")}
        remap = {k: v for k, v in PEOPLE_REMAP.items() if v in users}
        changed = {}
        for res in (RESOURCES[n] for n in people.FIELDS if n in RESOURCES):
            if not res.people or res.immutable or not self.enabled(res.module):
                continue
            lock = f" AND NOT ({res.locked_when.replace('OLD.', '')})" if res.locked_when else ""
            for name in res.people:
                for old, new in remap.items():
                    n = db.execute(f"UPDATE {res.table} SET {name}=? WHERE {name}=?{lock}", (new, old)).rowcount
                    if n:
                        changed[f"{res.name}.{name}"] = changed.get(f"{res.name}.{name}", 0) + n
        if self.enabled("cmdb"):
            row = one(db, "SELECT id, value_json FROM tdr_policies WHERE code='cmdb.rules'")
            value = json.loads(row["value_json"]) if row else None
            if value is not None and not people.lookup(db, value.get("risk_owner") or "")[0]:
                value["risk_owner"] = "okan.yildiz"
                db.execute("UPDATE tdr_policies SET value_json=? WHERE id=?", (json.dumps(value, ensure_ascii=False), row["id"]))
                changed["policies.cmdb.rules.risk_owner"] = 1
        changed.update(people.migrate(db, self.app.config.modules, system))
        # ayrılan personel (hesabı kapalı): üzerinde kalan açık işler sağlık kontrolünde "devre dışı kullanıcıya atanmış"
        if one(db, "SELECT id FROM users WHERE username='eski.personel' AND is_active=0"):
            for table, where in (("tdr_risk_actions", "status IN ('open','in_progress')"),
                                 ("tdr_glossary_terms", "status='approved'"), ("tdr_controls", "active=1")):
                res = RESOURCES.get(table[4:])
                if res is None or not self.enabled(res.module):
                    continue
                field = "steward" if table == "tdr_glossary_terms" else "performer" if table == "tdr_controls" else "owner"
                pick = one(db, f"SELECT id FROM {table} WHERE {where} AND {field} IS NOT NULL ORDER BY id DESC LIMIT 1")
                if pick:
                    db.execute(f"UPDATE {table} SET {field}='eski.personel' WHERE id=?", (pick["id"],))
                    changed[f"{res.name}.{field} (ayrılan personel)"] = 1
        # angajman gözden geçirme takvimi: üçte biri gecikmiş veya 30 gün içinde, kalanı son gözden geçirmeden ileri
        today = date.today()
        reviewable = rows(db, "SELECT id, criticality, business_owner FROM tdr_engagements WHERE status IN "
                              "('planned','active','ending') AND last_reviewed_at IS NULL ORDER BY id")
        for i, e in enumerate(reviewable):
            if i % 3 == 0:
                due, last = today + timedelta(days=rng.randint(-45, 28)), None
            else:
                last = today - timedelta(days=rng.randint(20, 150))
                due = date.fromisoformat(next_engagement_review(db, e["criticality"], last))
            db.execute("UPDATE tdr_engagements SET review_date=?, last_reviewed_at=?, last_reviewed_by=? WHERE id=?",
                       (due.isoformat(), f"{last.isoformat()}T09:30:00+00:00" if last else None,
                        e["business_owner"] if last else None, e["id"]))
        changed["engagements.review_date"] = len(reviewable)
        audit.log(db, system, "MIGRATE", "people", None, {"demo": changed}, description="Demo: kişi alanları "
                  "kullanıcıya bağlandı, angajman gözden geçirme takvimi (K-050)")

    def volume_supplier_lifecycle(self):
        """Tedarikçi yaşam döngüsü (K-051, FRM-AN-25): standart kritiklikte üç tedarikçi askıya alınır, çıkış sürecine
        girer ve sona erer. Sona erenin angajmanları kapanır; bu firmaya yeni angajman açılamadığı ekranda ve kabul
        testinde görülür."""
        from . import audit, crud
        from .schema import RESOURCES
        db = self.db
        system = Principal("demo-seed", "ADMIN", "system", "Demo yükleyici")
        today = date.today().isoformat()
        picks = rows(db, """SELECT s.id, s.name FROM tdr_suppliers s WHERE s.status='active' AND s.tier='standard'
            AND s.relation_kinds='supplier' AND (SELECT COUNT(*) FROM tdr_engagements e WHERE e.supplier_id=s.id) <= 2
            ORDER BY s.id DESC LIMIT 3""")
        changed = {}
        for firm, (status, note) in zip(picks, (
                ("suspended", "Bilgi güvenliği değerlendirmesinde kritik açık; düzeltme planı onaylanana kadar askıda (sentetik)."),
                ("offboarding", "Hizmet şirket içine alınıyor; devir planı yürütülüyor (sentetik)."),
                ("terminated", "Sözleşme süresi doldu, yenilenmedi; hizmet başka tedarikçiye devredildi (sentetik)."))):
            crud.update(db, RESOURCES["suppliers"], firm["id"], {"status": status, "status_reason": note}, system)
            if status in ("offboarding", "terminated"):     # K-064 (FRM-AN-19): çıkış kontrol listesi
                from .demo_platform import stamp
                from .modules.firm_ops import checklist_items
                items = checklist_items(db)
                for n, item in enumerate(items):
                    done = status == "terminated" or n < len(items) // 2
                    db.execute("""INSERT INTO tdr_offboarding_checks (supplier_id, item, label, done, note, checked_by,
                        checked_at) VALUES (?,?,?,?,?,?,?) ON CONFLICT DO NOTHING""", (firm["id"], item["key"], item["label"], int(done),
                                                                "Sentetik demo işareti" if done else None,
                                                                "ayse.yilmaz" if done else None,
                                                                stamp(20 - n) if done else None))
            if status == "terminated":
                for e in rows(db, "SELECT id FROM tdr_engagements WHERE supplier_id=? AND status<>'ended'", (firm["id"],)):
                    db.execute("UPDATE tdr_engagements SET status='ended', end_date=COALESCE(end_date, ?) WHERE id=?",
                               (today, e["id"]))
                db.execute("UPDATE tdr_contracts SET status='terminated' WHERE supplier_id=? AND status IN "
                           "('draft','active','expiring')", (firm["id"],))
            db.execute("UPDATE tdr_suppliers SET description=COALESCE(description || ' ', '') || ? WHERE id=?",
                       (note, firm["id"]))
            changed[firm["name"]] = status
        audit.log(db, system, "MIGRATE", "suppliers", None, {"demo": changed},
                  description="Demo: tedarikçi yaşam döngüsü (askıda, çıkış süreci, sona erdi)")

    def volume_access_apply(self):
        """Platform erişim kararlarının doğrulanmış uygulaması (K-051, PLT-AN-12): tamamlanmış gözden geçirmedeki uygulanmış
        kararlara doğrulanan fark yazılır; süren ayrıcalıklı gözden geçirmede bir "değiştirilsin" kararı Entra ID'de
        (platform dışında) yapılmış ve doğrulanmamış olarak, biri de uygulanmayı bekler halde bırakılır."""
        from . import audit
        from .modules import platform_access as P
        db = self.db
        system = Principal("demo-seed", "ADMIN", "system", "Demo yükleyici")
        stamp = lambda ago: (date.today() - timedelta(days=ago)).isoformat() + "T10:15:00+00:00"   # noqa: E731
        done = {"verified": 0, "outside": 0, "waiting": 0}
        for item in rows(db, "SELECT * FROM tdr_platform_access_items WHERE applied=1 AND apply_verified IS NULL"):
            changes = ["Hesap devre dışı"] if item["decision"] == "disable" else P._changes(item, *P._access_now(db, None, item["user_id"]))
            db.execute("UPDATE tdr_platform_access_items SET apply_changes=?, apply_verified=? WHERE id=?",
                       ("; ".join(changes) or None, 1 if changes else 0, item["id"]))
            done["verified" if changes else "outside"] += 1
        review = one(db, "SELECT id, reviewer FROM tdr_platform_access_reviews WHERE status='open' AND scope='privileged' "
                         "ORDER BY id LIMIT 1")
        if review:
            # Karar bekleyenler önce; yetmezse "uygun" kararlı, uygulanmamış hesaplar (sentetik kararın yerine geçer)
            pending = [i for i in rows(db, "SELECT * FROM tdr_platform_access_items WHERE review_id=? AND applied=0 "
                                           "AND decision IN ('pending', 'keep') ORDER BY CASE WHEN decision='pending' "
                                           "THEN 0 ELSE 1 END, username", (review["id"],))
                       if i["username"] != review["reviewer"]]
            if pending:
                item = pending[0]
                db.execute("UPDATE tdr_platform_access_items SET decision='modify', comment=?, decided_by=?, decided_at=?, "
                           "applied=1, applied_by='selin.aydin', applied_at=?, apply_note=?, apply_verified=0 WHERE id=?",
                           ("Yönetici rolü yalnızca Entra ID'deki ayrıcalıklı erişim grubu üzerinden verilsin (sentetik).",
                            review["reviewer"], stamp(2), stamp(1), "Entra ID ayrıcalıklı erişim grubu üyeliği süreli yapıldı",
                            item["id"]))
                done["outside"] += 1
            if len(pending) > 1:
                db.execute("UPDATE tdr_platform_access_items SET decision='modify', comment=?, decided_by=?, decided_at=? "
                           "WHERE id=?", ("Tedarikçi Yöneticisi rolü yerine Birim Kullanıcısı yeterli (sentetik).",
                                          review["reviewer"], stamp(1), pending[1]["id"]))
                done["waiting"] += 1
        audit.log(db, system, "MIGRATE", "platform_access_items", None, {"demo": done},
                  description="Demo: erişim kararlarının doğrulanmış uygulaması (K-051)")

    def volume_risk_assurance(self):
        """Risk güvencesi (K-053, Bölüm 04 risk maddeleri). Uygulamanın kendi işlevleriyle:
        - Risk komitesi siber güvenlik iştahını 8'den 6'ya indirir; Yönetici beyanı beyanı izleyen (eşiği 8 olan) açık
          risklere uygular; Yöneticinin daha önce bilinçli olarak farklı verdiği eşikler "Etkilenen riskler" listesinde
          kalır. Değerlendirilmiş riskler yeniden değerlendirilmeli işaretlenir, sahiplerine bildirim gider.
        - Kontrole dayanan önlemlerle değerlendirmeler: son testi başarısız kontrolün katkısı sayılmaz; önlem toplamı
          %80 üst sınırına takılan bir değerlendirme; iştahı değişen risklerin yeniden değerlendirmesi.
        - Grup geneli (şirketsiz) değerlendirme dönemi: kendi dönemi olan şirketin değerlendirmesi kendi dönemine,
          dönemi olmayan şirketinki grup dönemine bağlanır.
        - Döviz cinsinden kayıp olayları (olay tarihindeki kurla TL karşılığı).
        - Öz değerlendirmede etkin olmayan kontroller için kalem başına tek bulgu.
        - Birim Kullanıcısı kendi biriminin veri varlığı için risk açar (risk sahibi veri sahibi, kayıt onun adına).
        - Aynı tedarikçiyi paylaşan riskler için nicel analiz (portföyde ortak neden grubu)."""
        from types import SimpleNamespace
        from . import audit, crud
        from .demo_platform import TAG, day
        from .modules import incidents as I
        from .modules import risks as RK
        from .schema import RESOURCES
        db, r = self.db, random.Random(20261209)
        admin = Principal("selin.aydin", "ADMIN", "system", "Selin Aydın")
        manager = Principal("ayse.yilmaz", "SUPPLIER_MANAGER", "session", "Ayşe Yılmaz")

        def ctx(principal, record_id, body=None):
            return SimpleNamespace(db=db, principal=principal, params={"id": record_id}, body=body or {}, app=self.app,
                                   query={})
        tech = self._company("Demo Teknoloji A.Ş.")
        # önceki bölümlerin "yeniden değerlendirilmeli" bıraktığı riskler bu bölümde değerlendirilmez (hikâye korunur)
        flagged = {x["id"] for x in rows(db, "SELECT id FROM tdr_supplier_risks WHERE needs_reassessment=1")}
        # 1) grup geneli dönem (önce açılır ki aşağıdaki değerlendirmeler doğru döneme bağlansın)
        cycles = RESOURCES["risk_cycles"]
        group_cycle = crud.insert(db, cycles, {
            "name": "Grup geneli tedarik zinciri risk taraması", "period_start": day(-30), "period_end": day(60),
            "status": "open", "owner": "selin.aydin",
            "scope": "Kendi değerlendirme dönemi olmayan grup şirketlerinin tüm riskleri",
            "description": TAG + ". Şirkete özgü dönemi olan şirketlerin değerlendirmeleri kendi dönemlerine bağlanır."}, admin)
        audit.log(db, admin, "CREATE", cycles.name, group_cycle, {"company_id": None})
        self._backdate("risk_cycles", group_cycle, 31)
        # 2) iştah beyanı değişikliği ve uygulama
        appetites = RESOURCES["risk_appetites"]
        security = one(db, "SELECT * FROM tdr_risk_appetites WHERE category='security' AND active=1")
        applied = []
        if security:
            old = security["appetite"]
            new = max(1, old - 2)
            crud.update(db, appetites, security["id"], {
                "appetite": new, "approved_on": day(-3), "review_date": day(180),
                "statement": (security["statement"] or "") + " Risk komitesi kararıyla eşik sıkılaştırıldı (sentetik)."}, admin)
            audit.log(db, admin, "UPDATE", appetites.name, security["id"], {"appetite": {"eski": old, "yeni": new}})
            follow = [x["id"] for x in rows(db, "SELECT id FROM tdr_supplier_risks WHERE category='security' AND appetite=? "
                                                "AND status IN ('open','in_treatment') ORDER BY id", (old,))]
            if follow:
                applied = RK.apply_appetite(ctx(admin, security["id"], {"risk_ids": follow}))["risks"]
        # 3) kontrole dayanan önlemlerle değerlendirmeler
        ready = ("status IN ('open','in_treatment') AND owner IS NOT NULL AND cause IS NOT NULL AND risk_event IS NOT NULL "
                 "AND consequence IS NOT NULL AND review_date IS NOT NULL")
        linked = rows(db, f"""SELECT m.risk_id, k.id AS control_id, k.code, (SELECT x.status FROM tdr_executions x
            WHERE x.control_id=k.id ORDER BY x.executed_at DESC, x.id DESC LIMIT 1) AS last_status
            FROM tdr_control_risks m JOIN tdr_controls k ON k.id=m.control_id JOIN tdr_supplier_risks s ON s.id=m.risk_id
            WHERE k.active=1 AND s.{ready.replace(' AND ', ' AND s.')} ORDER BY m.risk_id, k.code""") \
            if self.enabled("grc") else []
        by_risk = {}
        for row in linked:
            if row["risk_id"] not in flagged:
                by_risk.setdefault(row["risk_id"], []).append(row)
        mixed = [rid for rid, ks in by_risk.items() if {k["last_status"] for k in ks} >= {"fail", "pass"}][:3]
        passing = [rid for rid, ks in by_risk.items() if rid not in mixed and any(k["last_status"] == "pass" for k in ks)][:2]
        assess = lambda rid, rationale, mitigations: RK.assess(ctx(manager, rid, {"rationale": rationale,
                                                                                  "mitigations": mitigations}))
        for rid in mixed:
            good = next(k for k in by_risk[rid] if k["last_status"] == "pass")
            bad = next(k for k in by_risk[rid] if k["last_status"] == "fail")
            assess(rid, "Çeyrek sonu değerlendirmesi: kontrol testleri sonuçlarına göre önlem katkıları yeniden "
                        "hesaplandı; son testi başarısız kontrolün katkısı sayılmadı (sentetik).", [
                {"title": f"{good['code']} kontrolü (son test başarılı)", "weight": "high", "effectiveness": "effective",
                 "control_id": good["control_id"]},
                {"title": f"{bad['code']} kontrolü (son test başarısız)", "weight": "medium", "effectiveness": "effective",
                 "control_id": bad["control_id"]},
                {"title": "Yedek tedarikçi ile ön anlaşma", "weight": "low", "effectiveness": "partial"}])
        for rid in passing:
            good = next(k for k in by_risk[rid] if k["last_status"] == "pass")
            assess(rid, "Önlemler güçlü görünse de toplam katkı politika üst sınırında (%80) sayıldı; artık risk "
                        "sıfırlanmaz (sentetik).", [
                {"title": f"{good['code']} kontrolü", "weight": "high", "effectiveness": "effective",
                 "control_id": good["control_id"]},
                {"title": "Çift veri merkezi mimarisi", "weight": "high", "effectiveness": "effective"},
                {"title": "Yıllık tatbikat", "weight": "medium", "effectiveness": "effective"}])
        for code in applied:
            risk = one(db, f"SELECT id FROM tdr_supplier_risks WHERE code=? AND needs_reassessment=1 AND {ready}", (code,))
            if risk and risk["id"] not in set(mixed + passing) | flagged and r.random() < 0.6:
                assess(risk["id"], "Siber güvenlik iştahı sıkılaştırıldıktan sonra yeniden değerlendirme (sentetik).", [
                    {"title": "Ayrıcalıklı erişim yönetimi", "weight": "medium", "effectiveness": "effective"},
                    {"title": "Güvenlik olay izleme", "weight": "medium", "effectiveness": "partial"}])
        # dönemi olmayan şirketin riski grup dönemine bağlanır
        other = one(db, f"""SELECT s.id FROM tdr_supplier_risks s WHERE s.{ready.replace(' AND ', ' AND s.')}
            AND s.company_id IS NOT NULL AND s.company_id<>? AND NOT EXISTS (SELECT 1 FROM tdr_risk_cycles k
            WHERE k.company_id=s.company_id AND k.status='open') AND s.needs_reassessment=0 ORDER BY s.id LIMIT 1""",
                    (tech or 0,))
        if other:
            assess(other["id"], "Grup geneli tedarik zinciri taramasında değerlendirildi (sentetik).", [
                {"title": "Sözleşmedeki hizmet seviyesi cezaları", "weight": "medium", "effectiveness": "effective"}])
        # 4) döviz cinsinden kayıplar
        loss_risk = {row["category"]: row["id"] for row in rows(
            db, "SELECT category, MIN(id) AS id FROM tdr_supplier_risks WHERE status IN ('open','in_treatment') "
                "AND supplier_id IS NOT NULL GROUP BY category")}
        for title, kind, ago, currency, gross, recovery, rate, category in (
                ("Yurt dışı bulut bölgesinde kesinti: geçici ek kapasite bedeli", "systems", 41, "USD", 18500, 4000,
                 34.85, "technology"),
                ("AB veri merkezi tedarikçisinin geç teslimi: proje gecikme cezası", "execution_process", 67, "EUR",
                 9200, 0, 37.4, "continuity"),
                ("Lisans uyum denetimi: geriye dönük lisans bedeli", "clients_products", 105, "USD", 42000, 6500, 34.1,
                 "compliance"),
                ("Yurt dışı danışmanlık sözleşmesinde çift faturalama (geri alındı)", "execution_process", 18, "GBP",
                 3100, 3100, 44.2, "financial")):
            if one(db, "SELECT id FROM tdr_loss_events WHERE title=?", (title,)):
                continue
            loss_id = crud.insert(db, I.LOSS_EVENTS, {
                "code": self._vcode(I.LOSS_EVENTS, day(-ago)), "title": title, "event_type": kind,
                "occurred_on": day(-ago), "discovered_on": day(-ago + 2), "gross_loss": gross, "recovery": recovery,
                "currency": currency, "fx_rate": rate, "risk_id": loss_risk.get(category),
                # RSK-AN-46 (K-066): bağlı riski olan olayın şirketi riskten gelir
                "company_id": None if loss_risk.get(category) else tech,
                "status": "closed" if ago > 90 else "analysis",
                "root_cause": "Lisans envanteri sözleşme kapsamıyla düzenli karşılaştırılmıyordu" if ago > 90 else None,
                "description": TAG + f". Tutar {currency}; kur olay tarihindeki TCMB döviz satış kuru (sentetik)."}, admin)
            audit.log(db, admin, "CREATE", I.LOSS_EVENTS.name, loss_id, {"currency": currency, "fx_rate": rate})
            self._backdate("loss_events", loss_id, max(ago - 2, 0))
        # 5) öz değerlendirmeden kalem başına tek bulgu
        if self.enabled("grc"):
            for item in rows(db, "SELECT id FROM tdr_rcsa_items WHERE item_type='control' AND finding_id IS NULL AND "
                                 "effectiveness IN ('ineffective','not_operating') ORDER BY id LIMIT 3"):
                I.rcsa_finding(ctx(admin, item["id"]))
        # 6) Birim Kullanıcısı kendi biriminin veri varlığı için risk açar
        if self.enabled("datagov"):
            from .modules import privacy as PV
            from .modules.datagov import _effective
            users = {}
            for u in rows(db, "SELECT u.username, u.display_name, m.org_unit_id FROM users u JOIN tdr_user_units m "
                              "ON m.user_id=u.id JOIN tdr_user_roles g ON g.user_id=u.id WHERE g.role='UNIT_USER' "
                              "AND u.is_active=1 ORDER BY u.username"):
                users.setdefault(u["org_unit_id"], u)
            raised = 0
            for t in rows(db, "SELECT t.* FROM tdr_data_tables t WHERE NOT EXISTS (SELECT 1 FROM tdr_risk_data_tables m "
                              "WHERE m.table_id=t.id) ORDER BY t.row_count DESC, t.id"):
                domain = _effective(db, t)[1]["domain"]
                user = users.get(domain["org_unit_id"]) if domain else None
                if not user:
                    continue
                person = Principal(user["username"], "UNIT_USER", "session", user["display_name"],
                                   units=frozenset({user["org_unit_id"]}))
                PV.raise_risk(ctx(person, t["id"]))
                raised += 1
                if raised == 2:
                    break
        # 7) aynı tedarikçiyi paylaşan riskler için nicel analiz
        shared = one(db, """SELECT supplier_id FROM tdr_supplier_risks s WHERE status IN ('open','in_treatment')
            AND supplier_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM tdr_risk_quant_runs q WHERE q.risk_id=s.id)
            GROUP BY supplier_id HAVING COUNT(*) >= 2 ORDER BY COUNT(*) DESC, supplier_id LIMIT 1""")
        if shared:
            for k, risk in enumerate(rows(db, "SELECT id FROM tdr_supplier_risks s WHERE supplier_id=? AND status IN "
                                              "('open','in_treatment') AND NOT EXISTS (SELECT 1 FROM tdr_risk_quant_runs q "
                                              "WHERE q.risk_id=s.id) ORDER BY id LIMIT 3", (shared["supplier_id"],))):
                I.quantify(ctx(manager, risk["id"], {
                    "freq_min": 0.1, "freq_likely": 0.4 + 0.2 * k, "freq_max": 1.5,
                    "loss_min": 150000, "loss_likely": 600000 + 250000 * k, "loss_max": 4000000 + 1000000 * k,
                    "basis": "expert" if k else "external",
                    "rationale": "Tedarikçi yoğunlaşması için sektör kesinti istatistiği ve BT operasyon ekibiyle tahmin "
                                 "çalıştayı (sentetik demo verisi)."}))

    def volume_second_line(self):
        """Kontrol ve uyum kuralları (K-054, Bölüm 05 risk maddeleri). Uygulamanın kendi işlevleriyle:
        - Günlük/haftalık/sürekli icra edilen kontrollere ayrı denetçi test sıklığı (çeyreklik/altı aylık).
        - Uyum Sorumlusu (ikinci hat) yeni yükümlülükleri kaydeder, kontrollere eşler ve platform dışı bir sistemin
          erişim gözden geçirmesini başlatır.
        - Bağlı riski beyandan yüksek düzeydeki iki istisna: biri karar bekler (izleme listesinde uyarı), birinde
          Yönetici farkı kabul ederek onaylar (kabul denetim izinde).
        - Süren platform erişim gözden geçirmesinde Yönetici gözden geçiren yerine gerekçeyle karar verir (vekâleten);
          "değiştirilsin" kararını kendisi verdiği için uygulamayı başka Yönetici yapar."""
        from types import SimpleNamespace
        from . import crud
        from .demo_platform import TAG, day
        from .modules import access_reviews as AR, compliance as C, grc as G
        db = self.db
        admin = Principal("selin.aydin", "ADMIN", "session", "Selin Aydın")
        second_line = Principal("nur.celik", "COMPLIANCE", "session", "Nur Çelik")
        okan = Principal("okan.yildiz", "SUPPLIER_MANAGER", "session", "Okan Yıldız")

        def ctx(principal, record_id, body=None):
            return SimpleNamespace(db=db, principal=principal, params={"id": record_id}, body=body or {}, app=self.app,
                                   query={})
        # 1) ayrı test sıklığı: sık icra edilen kontrolü denetçi örneklemle daha seyrek test eder
        plan = {"daily": "quarterly", "weekly": "quarterly", "continuous": "semiannual"}
        for k in rows(db, "SELECT id, frequency FROM tdr_controls WHERE frequency IN ('daily','weekly','continuous') "
                          "AND test_frequency IS NULL AND active=1 ORDER BY id LIMIT 12"):
            crud.update(db, G.CONTROLS, k["id"], {"test_frequency": plan[k["frequency"]]}, admin)
        # 2) Uyum Sorumlusu: yükümlülük envanteri ve erişim gözden geçirmesi
        if one(db, "SELECT id FROM users WHERE username='nur.celik'"):
            new = (("Uzaktan erişimde çok faktörlü kimlik doğrulama", "regulation", "Sentetik BT yönetmeliği", "Madde 14",
                    "bddk", "high", ("Yönetici hesaplarına erişim", "Merkezi log saklama")),
                   ("Kişisel veri ihlalinin 72 saat içinde bildirilmesi", "law", "Sentetik veri koruma kanunu", "Madde 12/5",
                    "kvkk", "critical", ("Merkezi log saklama",)),
                   ("Dış hizmet sağlayıcıların yıllık bağımsız denetimi", "communique", "Sentetik dış hizmet tebliği",
                    "Madde 9", "bddk", "medium", ("Kritik hizmetler için geri yükleme testi",)))
            for title, kind, source, article, reg, crit, controls in new:
                if one(db, "SELECT id FROM tdr_obligations WHERE title=?", (title,)):
                    continue
                oid = crud.insert(db, C.OBLIGATIONS, {
                    "title": title, "source_type": kind, "source": source, "article": article, "regulator": reg,
                    "criticality": crit, "owner": "nur.celik", "effective_date": day(-200), "review_date": day(160),
                    "description": "Uyum Sorumlusu envantere ekledi (ikinci hat, K-054). " + TAG}, second_line)
                ids = [i for i in dict.fromkeys(self._control_like(n) for n in controls) if i]
                if ids:
                    C.obligation_links(ctx(second_line, oid, {"controls": ids}))
            title = "Ödeme ağ geçidi yönetim konsolu — yarıyıl erişim gözden geçirmesi"
            if not one(db, "SELECT id FROM tdr_access_reviews WHERE title=?", (title,)):
                rid = crud.insert(db, AR.REVIEWS, {
                    "title": title, "system": "Ödeme ağ geçidi yönetim konsolu", "reviewer": "okan.yildiz", "due_date": day(12),
                    "control_id": self._control_like("Yönetici hesaplarına erişim"),
                    "instructions": "Konsol rollerini görev tanımıyla karşılaştırın; tedarikçi hesaplarını süreli tutun. " + TAG},
                    second_line)
                AR.load_items(ctx(second_line, rid, {"rows": [
                    {"account": "pg.admin1", "person": "Okan Yıldız", "entitlement": "Konsol yöneticisi", "last_login": day(-3)},
                    {"account": "pg.ops2", "person": "Kerem Aksoy", "entitlement": "İşlem izleme", "last_login": day(-11)},
                    {"account": "pg.vendor", "person": "Tedarikçi destek hesabı", "entitlement": "Konsol yöneticisi",
                     "last_login": day(-95)},
                    {"account": "pg.audit", "person": "Can Öztürk", "entitlement": "Salt okuma", "last_login": day(-40)}]}))
                AR.launch(ctx(second_line, rid))
        # 3) bağlı riski beyandan yüksek istisnalar (KNT-AN-28)
        high = one(db, "SELECT id FROM tdr_supplier_risks WHERE risk_level IN ('critical','high') AND status<>'closed' "
                       "ORDER BY CASE risk_level WHEN 'critical' THEN 0 ELSE 1 END, id LIMIT 1")
        unit = (one(db, "SELECT id FROM tdr_org_units WHERE name=?", ("BT Altyapı ve Operasyon",)) or {}).get("id")
        subject = self._control_like("Kritik güvenlik yamalarının süresinde") or self._control_like("Yönetici hesaplarına erişim")
        if high and subject:
            for title, declared, approve in (
                    ("Çağrı merkezi kayıt sunucusunda disk şifrelemesinin ertelenmesi", "low", False),
                    ("Raporlama sunucusunda yerel yönetici hesabının sürmesi", "medium", True)):
                if one(db, "SELECT id FROM tdr_policy_exceptions WHERE title=?", (title,)):
                    continue
                eid = crud.insert(db, C.EXCEPTIONS, {
                    "title": title, "subject_type": "control", "control_id": subject, "scope": "Tek sunucu (geçiş süresince)",
                    "justification": "Üretici desteği geçiş tamamlanana kadar değişikliğe izin vermiyor. " + TAG,
                    "compensating_controls": "Sunucuya erişim yalnızca ayrıcalıklı erişim aracından; oturumlar kaydediliyor.",
                    "risk_level": declared, "risk_link": "existing", "risk_id": high["id"], "owner": "okan.yildiz",
                    "org_unit_id": unit, "start_date": day(0), "end_date": day(60)}, okan)
                if approve:
                    C.decide_exception(ctx(admin, eid, {
                        "decision": "approve", "accept_level_gap": True,
                        "note": "Bağlı risk daha yüksek düzeyde; fark bilinerek kabul edildi, süre 60 günle sınırlı."}))
        # 4) platform erişimi: dış ve süreli hesaplar gözden geçirmesi; Yönetici gözden geçiren yerine gerekçeyle karar
        #    verir (vekâleten) ve "değiştirilsin" kararını kendisi verdiği için uygulamayı başka Yönetici yapar (KNT-AN-38)
        from .modules import platform_access as P
        if not one(db, "SELECT id FROM tdr_platform_access_reviews WHERE scope='external'") and \
                [u for u in P.platform_users(db, None) if P._in_scope(u, "external")]:
            rid = crud.insert(db, P.REVIEWS, {
                "title": "Dış ve süreli hesaplar — aylık gözden geçirme", "scope": "external", "reviewer": "can.ozturk",
                "due_date": day(6), "control_id": self._control_like("Yönetici hesaplarına erişim"),
                "instructions": "Dış denetçi ve süreli hesapların bitiş tarihini iş gereksinimiyle karşılaştırın. " + TAG}, admin)
            ctx_ = P.launch(ctx(admin, rid))
            for item in ctx_["items"]:
                if item["username"] in (admin.username, "can.ozturk"):
                    continue
                P.decide(ctx(admin, item["id"], {"decision": "modify", "comment":
                         "Vekâleten (gözden geçiren yıllık izinde, son tarih yakın): erişim bitişi denetim kapanış "
                         "toplantısına çekilsin. Kararı veren uygulayamaz; başka Yönetici uygular (sentetik)."}))
                break

    def volume_audit_closure(self):
        """Denetim ve güvence kuralları (K-055, Bölüm 06 risk maddeleri). Uygulamanın kendi işlevleriyle:
        - Süreklilik ve güvenlik olayı kontrolleri takip denetimi: kontrol sahibi kanıtları teslim eder; denetçi kabul ettiği dosya sürümünü
          dondurur, kabulden sonra yüklenen güncel sürüm kabulü değiştirmez. Planlı iki kontrol test edilmeden denetim
          test edilmeme gerekçesiyle tamamlanır (raporda kapsam sınırlaması); yanıt bekleyen iki talep (biri iade
          edilmiş) tamamlanınca kendiliğinden iptal olur.
        - Denetimin bulgusu DÖF doğrulanınca kapanır, takip testinde sapma sürünce gerekçeyle yeniden açılır (kapanış
          geçmişi); ikinci bulgunun riskini Yönetici kabul eder.
        - DÖF'leri sahipleri ilerletir: başka birimdeki birim kullanıcısı ve Görüntüleyici rolündeki yönetici kendi
          faaliyetini başlatır, doğrulamaya gönderir.
        - Kural öncesi kayıtlar: sonuçlanmış denetimlerde açık kalmış talepler günlük işle aynı yolla iptal edilir; tek
          dosya sürümlü kanıtla kabul edilmiş eski taleplere kabul edilen sürüm işlenir (başka sürüm olmadığı için kesin)."""
        import base64
        from types import SimpleNamespace
        from . import audit as audit_log, crud
        from .demo_platform import TAG, day
        from .modules import assurance as A, grc as G
        db = self.db
        auditor = Principal("can.ozturk", "AUDITOR", "session", "Can Öztürk")
        admin = Principal("selin.aydin", "ADMIN", "session", "Selin Aydın")

        def ctx(principal, record_id, body=None):
            return SimpleNamespace(db=db, principal=principal, params={"id": record_id}, body=body or {}, app=self.app,
                                   query={})

        def person(username):
            u = one(db, "SELECT u.id, u.display_name, r.role FROM users u JOIN tdr_user_roles r ON r.user_id=u.id "
                        "WHERE u.username=? AND u.is_active=1 ORDER BY r.id LIMIT 1", (username,))
            return Principal(username, u["role"], "session", u["display_name"], user_id=u["id"]) if u else None

        name = "Süreklilik ve güvenlik olayı kontrolleri takip denetimi — 2026 Q4"
        clauses = [c for c in (self._clause("ISO/IEC 20000-1", "8.7.2"), self._clause("ISO/IEC 20000-1", "8.7.3.3")) if c]
        standard = self._by("standards", "code", "ISO/IEC 20000-1")
        if clauses and standard and not one(db, "SELECT id FROM tdr_audits WHERE name=?", (name,)):
            process = self._process("Hizmet Sürekliliği ve Erişilebilirlik Yönetimi") or self._process("Hizmet Sürekliliği")
            audit_id = G._save_audit(ctx(auditor, None, {
                "name": name, "kind": "internal", "standard_ids": [standard], "clause_ids": clauses,
                "process_ids": [process] if process else [],
                "audit_objective": "Önceki denetimde açılan bulguların giderildiğini; hizmet sürekliliği ve bilgi "
                                   "güvenliği olayı kontrollerinin işlediğini doğrulamak (takip denetimi).",
                "scope": "Kritik hizmetlerin geri yükleme testleri, başarısız yedekleme işleri, güvenlik uyarılarının "
                         f"ele alınması ve olay bildirimi. {TAG}",
                "planned_start": day(-21), "planned_end": day(-1), "lead_auditor": "Can Öztürk",
                "auditors": "Can Öztürk", "auditees": "BT Altyapı ve Operasyon, Bilgi Güvenliği"}))["id"]
            G._save_audit(ctx(auditor, audit_id, {"status": "in_progress", "actual_start": day(-20)}), audit_id)
            controls = sorted({p["control_id"] for p in G.planned_controls(db, audit_id)})
            A.bulk_requests(ctx(auditor, None, {"audit_id": audit_id, "due_date": day(4),
                                                "items": [{"control_id": k} for k in controls]}))
            requests = rows(db, "SELECT id, control_id, assignee, title FROM tdr_evidence_requests WHERE audit_id=? "
                                "ORDER BY control_id", (audit_id,))
            tested = []
            for i, req in enumerate(requests):
                owner = person(req["assignee"])
                if owner is None or i >= 4:
                    continue
                if i == 2:                       # yanıt bekler; denetim tamamlanınca kendiliğinden iptal olur
                    continue
                code = one(db, "SELECT code FROM tdr_controls WHERE id=?", (req["control_id"],))["code"]
                content = f"Sentetik kanit: {code} donem kayitlari ve test tutanaklari, 2026 Q3-Q4.\n{TAG}\n"
                sub = A.submit(ctx(owner, req["id"], {
                    "file_name": f"{code.lower()}-kanit-2026q4.txt", "note": "Dönem kayıtları ve test tutanakları ektedir.",
                    "content_base64": base64.b64encode(content.encode("utf-8")).decode("ascii")}))
                if i == 3:                       # iade edilir; yeniden teslim beklerken denetim sonuçlanır
                    A.review(ctx(auditor, req["id"], {"decision": "reject", "note":
                                 "Dönemin son ayına ait başarısız iş kayıtları eksik; tam dönemi ekleyin."}))
                    continue
                A.review(ctx(auditor, req["id"], {"decision": "accept", "version": 1, "note": "Yeterli; örneklem dönemi tam."}))
                tested.append(req["control_id"])
                if i == 0:                       # kabulden sonra güncel sürüm yüklenir; kabul edilen sürüm 1'de kalır
                    G.store_file(db, sub["evidence_id"], f"{code.lower()}-kanit-2026q4-guncel.txt",
                                 (content + "Guncelleme: Aralik testleri eklendi (kabulden sonra).\n").encode("utf-8"),
                                 owner.username)
            finding_id = None
            names = {k["id"]: k["name"] for k in rows(db, "SELECT id, name FROM tdr_controls")}
            for n, control_id in enumerate(tested):
                result = G.record_execution(db, auditor, {
                    "control_id": control_id, "audit_id": audit_id, "status": "fail" if n == 0 else "pass",
                    "sample_size": 12, "exceptions": 2 if n == 0 else 0, **({"severity": "medium"} if n == 0 else {}),
                    "details": f"{names[control_id]}: 12 kayıtlık örneklemin 2'sinde hedef süre aşıldı; aşım yönetime "
                               "raporlanmamış." if n == 0 else
                               f"{names[control_id]}: 12 kayıtlık örneklemde sapma yok; süreler hedef içinde."})
                finding_id = finding_id or result["finding_id"]
            untested = G.untested_planned(db, audit_id)
            G._save_audit(ctx(auditor, audit_id, {
                "status": "completed", "actual_end": day(0), "opinion": "partially_effective",
                "conclusion": "Test edilen kontrollerden biri işliyor; diğerinde hedef süre aşımı yönetime raporlanmıyor. "
                              "Kapsam sınırlaması raporda belirtilmiştir.",
                "executive_summary": f"{len(tested)} kontrol test edildi; {len(untested)} planlı kontrol kapsam sınırlaması "
                                     "nedeniyle test edilmedi.",
                **({"untested_reason": "Olay kayıtlarının yeni hizmet yönetim aracına taşınması sürüyor; bu kontroller "
                                       "için dönem verisi eksik olduğundan test 2027 Q1 denetim planına aktarıldı."}
                   if untested else {})}), audit_id)
            mehmet = person("mehmet.kaya")
            if finding_id and mehmet:
                unit = (one(db, "SELECT org_unit_id FROM tdr_controls c JOIN tdr_findings f ON f.control_id=c.id "
                                "WHERE f.id=?", (finding_id,)) or {}).get("org_unit_id")
                crud.update(db, G.FINDINGS, finding_id, {"owner": "mehmet.kaya", "due_date": day(30)}, auditor)
                first = crud.insert(db, G.ACTIONS, {
                    "title": "Geri yükleme süre aşımlarının aylık yönetim raporuna eklenmesi", "finding_id": finding_id,
                    "owner": "mehmet.kaya", "org_unit_id": unit, "due_date": day(20), "priority": "medium",
                    "description": TAG}, auditor)
                G.progress_action(ctx(mehmet, first, {"status": "in_progress"}))
                G.progress_action(ctx(mehmet, first, {"status": "validation", "resolution":
                                  "Aylık hizmet raporuna geri yükleme süresi ve hedef aşımı satırı eklendi; Kasım raporu ekte."}))
                crud.update(db, G.ACTIONS, first, {"status": "completed", "verification_note":
                            "Kasım raporu incelendi; aşım satırı ve yönetim imzası mevcut."}, auditor)
                crud.update(db, G.FINDINGS, finding_id, {"status": "closed", "closure_note":
                            "DÖF doğrulandı; süre aşımları aylık raporda yönetime sunuluyor.", "root_cause":
                            "Geri yükleme süresi hizmet raporunda izlenmiyordu; aşım yönetime ulaşmıyordu."}, auditor)
                crud.update(db, G.FINDINGS, finding_id, {"status": "in_progress", "reopen_reason":
                            "Aralık takip testinde iki hizmette aşım yine raporlanmadı; kök neden giderilmemiş."}, auditor)
                for owner, title, step in (
                        ("zeynep.demir", "Müşteri kanalı hizmetleri için geri yükleme hedeflerinin yeniden belirlenmesi",
                         "in_progress"),
                        ("elif.sahin", "Süre aşımı raporunun yönetim gözden geçirmesine sunulması", "validation")):
                    who = person(owner)
                    if who is None:
                        continue
                    action = crud.insert(db, G.ACTIONS, {
                        "title": title, "finding_id": finding_id, "owner": owner, "org_unit_id": unit,
                        "due_date": day(35), "priority": "high", "description": "Sahibi kendi faaliyetini ilerletir "
                        f"(rolünden ve biriminden bağımsız, K-055). {TAG}"}, auditor)
                    G.progress_action(ctx(who, action, {"status": "in_progress"}))
                    if step == "validation":
                        G.progress_action(ctx(who, action, {"status": "validation", "resolution":
                                          "Aralık yönetim toplantısında aşım raporu sunuldu; tutanak ekte."}))
                accepted = crud.insert(db, G.FINDINGS, {
                    "title": "Arşiv sunucusunun geri yükleme testinin yıllık yerine iki yılda bir yapılması",
                    "audit_id": audit_id, "source": "audit", "severity": "low", "owner": "mehmet.kaya", "due_date": day(60),
                    "description": f"Sunucu 2027 Q2'de devreden çıkacak. {TAG}"}, auditor)
                crud.update(db, G.FINDINGS, accepted, {"status": "accepted", "closure_note":
                            "Sunucu 2027 Q2'de devreden çıkıyor; kalan süre için risk Yönetici tarafından kabul edildi."},
                            admin)
        # kural öncesi kayıtlar: sonuçlanmış denetimin açık talebi (günlük iş ile aynı yol)
        for a in rows(db, "SELECT DISTINCT a.id, a.status FROM tdr_audits a JOIN tdr_evidence_requests r ON r.audit_id=a.id "
                          "WHERE a.status IN ('completed','closed','cancelled') AND r.status IN ('requested','rejected','submitted')"):
            A.cancel_open_requests(db, a["id"], A.SYSTEM, a["status"])
        # tek dosya sürümlü kanıtla kabul edilmiş eski talepler: kabul edilen sürüm kesin olarak bilinir
        legacy = rows(db, """SELECT r.id, f.version, f.sha256 FROM tdr_evidence_requests r
            JOIN tdr_evidence_files f ON f.evidence_id=r.evidence_id
            WHERE r.status='accepted' AND r.accepted_version IS NULL
              AND (SELECT COUNT(*) FROM tdr_evidence_files x WHERE x.evidence_id=r.evidence_id)=1""")
        for x in legacy:
            db.execute("UPDATE tdr_evidence_requests SET accepted_version=?, accepted_sha256=? WHERE id=?",
                       (x["version"], x["sha256"], x["id"]))
        if legacy:
            audit_log.log(db, A.SYSTEM, "UPDATE", "evidence_requests", None,
                          {"accepted_version_backfill": len(legacy), "rule": "K-055 (tek sürümlü kanıt)"})

    # -------------------------------------------------------------- iş sürekliliği kuralları (K-056)
    def volume_bcm_controls(self):
        """İş sürekliliği kuralları (K-056, Bölüm 07 risk maddeleri). Uygulamanın kendi işlevleriyle:
        - Gözden geçirme: BİA ve plan sahipleri onaylı kayıtlarını "Gözden geçirildi" ile kaydeder (not zorunlu, sonraki
          tarih politikadan); sahibi adına bir gözden geçirmeyi Tedarikçi Yöneticisi yapar. Bir BİA'nın gözden geçirmesi
          gecikmiş kalır (Süreklilik Panosu ve sahibinin İşlerim listesi).
        - Kalkmış plan: eski veri merkezi taşınma planı dört gözle onaylanır, taşınma bitince yürürlükten kaldırılır
          (içeriği kilitli).
        - Çok planlı kriz: Birim Kullanıcısı lider (Zeynep Demir) iki planı yürütür; hizmetler 95 dakikada normale döner,
          olay sonrası rapor ertesi gün yazılır. Kapanışta her plan için ayrı gerçek olay tatbikatı açılır: kurumsal plan
          hedefi tuttu (Başarılı), ödeme planının 30 dakikalık hedefi aşıldı (Kısmen başarılı).
        - Kriz el kitabı: kriz ekibi (Tedarikçi Yöneticisi) onaylı planların çevrimdışı kopyasını indirir; plan sahibi
          kendi planının kopyasını alır.
        - Kural öncesi kayıtlar: kapanmış demo krizlerinde eksik plan bazında tatbikatlar uygulamanın kapanış işleviyle
          (ilan → kurtarma süresiyle) tamamlanır; tek tatbikatı olan eski kriz planına bağlanır; kriz lideri görünen
          adları kullanıcı adına eşlenir (K-050)."""
        from datetime import datetime
        from types import SimpleNamespace
        from . import audit as audit_log, crud, people
        from .demo_platform import TAG, day, stamp
        from .modules import continuity as B, crisis as CR
        db = self.db
        manager = Principal("ayse.yilmaz", "SUPPLIER_MANAGER", "session", "Ayşe Yılmaz")
        admin = Principal("selin.aydin", "ADMIN", "session", "Selin Aydın")
        system = Principal("system", "ADMIN", "system", "Demo verisi")

        def ctx(principal, record_id=None, body=None, kind=None):
            return SimpleNamespace(db=db, principal=principal, params={"id": record_id}, body=body or {}, app=self.app,
                                   query={}, path_kind=kind)

        def person(username):
            u = one(db, "SELECT u.id, u.display_name, r.role FROM users u JOIN tdr_user_roles r ON r.user_id=u.id "
                        "WHERE u.username=? AND u.is_active=1 ORDER BY r.id LIMIT 1", (username,))
            return Principal(username, u["role"], "session", u["display_name"], user_id=u["id"]) if u else None

        # 1) gözden geçirme: sahibi (en az Yazma) veya yönetim seviyesi adına; bir BİA gecikmiş kalır
        notes = ("Kapsam, etki matrisi ve RTO/RPO değerleri süreç sahibiyle birlikte kontrol edildi; değişiklik gerekmedi.",
                 "Uygulama ve tedarikçi bağımlılıkları CMDB ile karşılaştırıldı; içerik güncel.",
                 "Asgari personel ve alternatif lokasyon bilgisi doğrulandı; içerik hâlâ geçerli.")
        approved = rows(db, "SELECT * FROM tdr_bias WHERE status='approved' AND last_reviewed_at IS NULL ORDER BY code")
        done = 0
        for bia in approved:
            owner = person(bia["owner"])
            if done >= len(notes) or not owner or not owner.can("write"):
                continue
            B.review(ctx(owner, bia["id"], {"note": notes[done]}), B.BIAS, bia)
            done += 1
        rest = [b for b in rows(db, "SELECT * FROM tdr_bias WHERE status='approved' AND last_reviewed_at IS NULL ORDER BY code")]
        if rest:
            B.review(ctx(manager, rest[0]["id"], {"note": "Sahibi izinde olduğu için Süreklilik Ekibi ile birlikte gözden "
                                                          "geçirildi; içerik geçerli, sahip dönüşte bilgilendirilecek."}),
                     B.BIAS, rest[0])
        if len(rest) > 1:                      # gözden geçirmesi geciken BİA (pano ve İşlerim'de görünür)
            db.execute("UPDATE tdr_bias SET review_date=? WHERE id=?", (day(-9), rest[-1]["id"]))
        for title, note in (("Kurumsal İş Sürekliliği Planı", "Ekip, çağrı ağacı ve kurtarma sırası güncel; yangın tatbikatı "
                                                               "sonuçları bir sonraki revizyonda değerlendirilecek."),
                            ("Veri Merkezi Felaket Kurtarma Planı", "DR sitesindeki kapasite artışı plana yansıtıldı mı "
                                                                    "kontrol edildi; adımlar geçerli.")):
            plan = one(db, "SELECT * FROM tdr_bc_plans WHERE title=? AND status='approved'", (title,))
            owner = person(plan["owner"]) if plan else None
            if plan and owner and owner.can("write") and not plan["last_reviewed_at"]:
                B.review(ctx(owner, plan["id"], {"note": note}), B.PLANS, plan)

        # 2) kalkmış plan: onaylanır, sonra yürürlükten kaldırılır
        title = "Eski Veri Merkezi Taşınma Planı (2024)"
        # K-069: DR planı kapsamında onaylı BİA ister (BCM-AN-14); BİA'sı olmayan eski demoda plan eklenmez
        bia = one(db, "SELECT id FROM tdr_bias WHERE status='approved' ORDER BY CASE WHEN title=? THEN 0 ELSE 1 END, id "
                      "LIMIT 1", ("Değişiklik ve sürüm yönetimi BİA",))
        if bia and not one(db, "SELECT id FROM tdr_bc_plans WHERE title=?", (title,)):
            plan_id = crud.insert(db, B.PLANS, {
                "title": title, "plan_type": "drp", "owner": "mehmet.kaya", "company_id": self._company("Demo Teknoloji A.Ş."),
                "scope": "Eski veri merkezindeki sunucuların yeni yerleşkeye taşınması sırasında kesinti yönetimi",
                "activation_criteria": "Taşınma penceresinde kritik uygulamanın 2 saati aşan kesintisi",
                "strategy": "Taşınma sırası boyunca ikincil merkezden hizmet", "team": "BT altyapı, uygulama sahipleri, servis masası",
                "communication": "Taşınma köprüsü (telefon), servis masası duyurusu. " + TAG}, manager)
            for pos, (phase, action, who, minutes) in enumerate((
                    ("activation", "Taşınma penceresinin başlatılması ve köprü toplantısı", "BT Altyapı", 15),
                    ("recovery", "Uygulamaların ikincil merkezden ayağa kaldırılması", "BT Altyapı", 120),
                    ("resumption", "Yeni yerleşkeye geri geçiş ve doğrulama", "Uygulama sahipleri", 240)), start=1):
                crud.insert(db, B.STEPS, {"plan_id": plan_id, "phase": phase, "position": pos, "action": action,
                                          "responsible": who, "target_minutes": minutes}, manager)
            db.execute("INSERT INTO tdr_bc_plan_bias (plan_id, bia_id) VALUES (?,?) ON CONFLICT DO NOTHING", (plan_id, bia["id"]))
            B.transition(ctx(manager, plan_id, {"action": "submit"}, "plans"))
            B.transition(ctx(admin, plan_id, {"action": "approve"}, "plans"))
            B.transition(ctx(admin, plan_id, {"action": "archive"}, "plans"))

        # 3) çok planlı kriz: Birim Kullanıcısı lider, plan bazında gerçek olay tatbikatı
        crisis_title = "Ana yerleşkede yangın alarmı ve bina tahliyesi"
        plans = [one(db, "SELECT id, code FROM tdr_bc_plans WHERE title=? AND status='approved'", (t,))
                 for t in ("Kurumsal İş Sürekliliği Planı", "Ödeme Hizmetleri Süreklilik Planı")]
        if all(plans) and not one(db, "SELECT id FROM tdr_bc_incidents WHERE title=?", (crisis_title,)):
            ago = 34
            declared = stamp(ago, 9)
            at = lambda minutes: (datetime.fromisoformat(declared) + timedelta(minutes=minutes)).isoformat(timespec="seconds")
            incident = crud.insert(db, CR.INCIDENTS, {
                "code": self._vcode(CR.INCIDENTS, day(-ago)), "title": crisis_title, "severity": "critical", "status": "active",
                "description": "Ana yerleşkenin B blokunda yangın alarmı; bina tahliye edildi, çağrı merkezi ve ödeme operasyon "
                               "ekibi alternatif lokasyona geçti. " + TAG, "company_id": self._company("Demo Teknoloji A.Ş."),
                "commander": "zeynep.demir", "declared_by": "ayse.yilmaz", "declared_at": declared}, manager)
            for plan in plans:
                db.execute("INSERT INTO tdr_bc_incident_plans (incident_id, plan_id) VALUES (?,?)", (incident, plan["id"]))
                for step in rows(db, "SELECT * FROM tdr_bc_plan_steps WHERE plan_id=? ORDER BY position", (plan["id"],)):
                    skipped = step["phase"] == "resumption" and step["position"] % 2 == 0
                    db.execute("INSERT INTO tdr_bc_incident_tasks (incident_id, plan_id, phase, position, action, responsible, "
                               "target_minutes, status, done_at, done_by, note, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                               (incident, plan["id"], step["phase"], step["position"], step["action"], step["responsible"],
                                step["target_minutes"], "skipped" if skipped else "done", at(10 + 8 * step["position"]),
                                "zeynep.demir", "Bina tahliyesinde gerekmedi; veri merkezi etkilenmedi" if skipped else None,
                                declared))
            for minutes, kind, text, who in (
                    (0, "status", "Kriz ilan edildi (Ayşe Yılmaz). Devreye alınan planlar: " +
                     ", ".join(p["code"] for p in plans) + ". Kriz lideri: Zeynep Demir.", "ayse.yilmaz"),
                    (6, "decision", "Bina tahliyesi tamamlanana kadar çağrı merkezi uzaktan çalışmaya geçsin.", "zeynep.demir"),
                    (14, "communication", "Çalışanlara SMS ve Teams duyurusu; müşterilere IVR anonsu yayınlandı.", "zeynep.demir"),
                    (40, "decision", "Ödeme operasyonu Ankara ofisinden sürdürülsün; kuyruktaki işlemler elle onaylansın.",
                     "zeynep.demir"),
                    (95, "status", "Hizmetler kurtarıldı; normale dönüş aşaması.", "zeynep.demir"),
                    (260, "update", "İtfaiye binayı güvenli ilan etti; ekipler yerleşkeye döndü.", "zeynep.demir")):
                db.execute("INSERT INTO tdr_bc_incident_log (incident_id, kind, text, author, logged_at, audience) "
                           "VALUES (?,?,?,?,?,?)", (incident, kind, text, who, at(minutes),
                                                    "internal" if kind == "communication" else None))
            closed = stamp(ago - 1, 11)
            db.execute("UPDATE tdr_bc_incidents SET status='recovering', recovered_at=?, created_at=? WHERE id=?",
                       (at(95), declared, incident))
            summary = ("Yangın alarmı sensör arızasından kaynaklandı; tahliye 12 dakikada tamamlandı. Çağrı merkezi 25 dakikada "
                       "uzaktan çalışmaya geçti, ödeme operasyonu 95 dakikada Ankara ofisinden sürdü; 30 dakikalık ödeme "
                       "hedefi aşıldı.")
            lessons = ("Ödeme operasyonu için Ankara ofisinde sürekli hazır iki çalışma istasyonu tutulmalı; tahliye "
                       "listesine ödeme onay yetkilileri eklenmeli.")
            first = CR.close_exercises(db, crud.get(db, CR.INCIDENTS, incident), summary, lessons, closed)
            db.execute("INSERT INTO tdr_bc_incident_log (incident_id, kind, text, author, logged_at) VALUES (?,?,?,?,?)",
                       (incident, "status", "Kriz kapatıldı; olay sonrası rapor yazıldı.", "zeynep.demir", closed))
            db.execute("UPDATE tdr_bc_incidents SET status='closed', closed_at=?, summary=?, lessons_learned=?, exercise_id=?, "
                       "updated_at=? WHERE id=?", (closed, summary, lessons, first, closed, incident))
            audit_log.log(db, person("zeynep.demir") or system, "TRANSITION", "bc_incidents", incident,
                          {"status": "closed", "lider": "zeynep.demir"})

        # 4) kriz el kitabı ve tek planın çevrimdışı kopyası
        if not one(db, "SELECT id FROM tdr_audit_log WHERE method='EXPORT' AND object_type='bc_plans' AND object_id IS NULL"):
            B.offline_handbook(ctx(manager))
            plan = one(db, "SELECT id FROM tdr_bc_plans WHERE title='Kurumsal İş Sürekliliği Planı' AND status='approved'")
            owner = person("kerem.aksoy")
            if plan and owner:
                B.offline_plan(ctx(owner, plan["id"]))

        # 5) kural öncesi kayıtlar: plan bazında tatbikat ve kriz lideri kullanıcı adı
        linked = created = 0
        for k in rows(db, "SELECT * FROM tdr_bc_incidents WHERE status='closed' AND description LIKE ? ORDER BY id",
                      (f"%{TAG}%",)):
            if k["exercise_id"]:
                x = one(db, "SELECT plan_id FROM tdr_bc_exercises WHERE id=?", (k["exercise_id"],))
                linked += db.execute("UPDATE tdr_bc_incident_plans SET exercise_id=? WHERE incident_id=? AND plan_id=? "
                                     "AND exercise_id IS NULL", (k["exercise_id"], k["id"], (x or {}).get("plan_id"))).rowcount
            missing = one(db, "SELECT COUNT(*) AS n FROM tdr_bc_incident_plans WHERE incident_id=? AND exercise_id IS NULL",
                          (k["id"],))["n"]
            if missing and k["summary"] and k["closed_at"]:
                first = CR.close_exercises(db, k, k["summary"], k["lessons_learned"] or k["summary"], str(k["closed_at"]))
                created += missing
                if not k["exercise_id"]:
                    db.execute("UPDATE tdr_bc_incidents SET exercise_id=? WHERE id=?", (first, k["id"]))
        mapped = people.migrate(db, self.app.config.modules, system).get("bc_incidents.commander", 0)
        if linked or created:
            audit_log.log(db, system, "UPDATE", "bc_incidents", None,
                          {"plan_tatbikat_bagi": linked, "eksik_plan_tatbikati": created, "lider_eslenen": mapped,
                           "rule": "K-056 (plan bazında gerçek olay tatbikatı)"})

    def volume_doc_cmdb_controls(self):
        """Süreç, doküman ve CMDB kuralları (K-057, Bölüm 08 risk maddeleri). Uygulamanın kendi işlevleriyle:
        - Süreç bağı: "Aylık kapasite raporu" bağı rapor bir dönem durdurulunca pasifleştirilir, sonra yeni kayıt
          açılmadan aynı kayıt yeniden etkinleştirilir (geçmişi tek kayıtta).
        - Yeni revizyon: Tedarikçi Yöneticisi, sahibi Okan Yıldız olan erişim prosedüründe mevzuat değişikliği için yeni
          revizyon başlatır; sahibe bildirim gider, önceki revizyon yürürlükte kalır.
        - Saklama süresi 0: kampanya dönemine özel geçici form saklama süresi 0 yılla açılır ve kampanya bitince
          arşivlenir; saklama sonu arşiv günüdür.
        - MCP itmesi: göç için geçici açılan iki test sunucusu itilir; biri kapatılınca sonraki itmede `removed` ile
          bildirilir ve "eski" işaretlenir."""
        from types import SimpleNamespace
        from . import audit as audit_log, crud
        from .demo_platform import MACHINE, TAG
        from .schema import RESOURCES
        db = self.db
        manager = Principal("ayse.yilmaz", "SUPPLIER_MANAGER", "session", "Ayşe Yılmaz")
        admin = Principal("selin.aydin", "ADMIN", "session", "Selin Aydın")

        def ctx(principal, record_id=None, body=None):
            return SimpleNamespace(db=db, principal=principal, params={"id": record_id}, body=body or {}, app=self.app,
                                   query={})

        def process(name):
            row = one(db, "SELECT id FROM tdr_processes WHERE name=? ORDER BY id LIMIT 1", (name,))
            return row["id"] if row else None

        # 1) süreç bağı: pasifleştirilir, sonra aynı kayıt yeniden etkinleştirilir (SDV-AN-09)
        flows = RESOURCES["process_flows"]
        src, dst = process("Kapasite Yönetimi"), process("Hizmet Seviyesi Yönetimi")
        if src and dst and not one(db, "SELECT id FROM tdr_process_flows WHERE name=?", ("Aylık kapasite raporu",)):
            flow_id = crud.insert(db, flows, {"source_id": src, "target_id": dst, "name": "Aylık kapasite raporu",
                                              "kind": "document"}, admin)
            audit_log.log(db, admin, "CREATE", "process_flows", flow_id, {"name": "Aylık kapasite raporu"})
            for active, note in ((0, "Kapasite raporu yeni izleme aracına geçiş süresince durduruldu"),
                                 (1, "Rapor yeni araçtan yeniden üretiliyor; aynı bağ yeniden etkinleştirildi")):
                current = crud.get(db, flows, flow_id)
                crud.update(db, flows, flow_id, {"active": active}, admin)
                audit_log.log(db, admin, "UPDATE", "process_flows", flow_id,
                              {**audit_log.update_changes(current, {"active": active}), "not": note})

        if self.enabled("documents"):
            from .modules import documents as D
            # 2) yeni revizyonu sahip dışında yönetim seviyesi başlatır; sahibe bildirim (SDV-AN-25)
            doc = one(db, "SELECT * FROM tdr_documents WHERE title=? AND status='published'",
                      ("Kullanıcı Erişim Yönetimi Prosedürü",))
            if doc and doc["owner"] != manager.username:
                D.transition(ctx(manager, doc["id"], {"action": "revise", "reason": "regulation_change",
                                                      "note": "Ayrıcalıklı erişim gözden geçirme sıklığı yeni düzenlemeye "
                                                              "göre üç aydan bire indirilecek"}))
            # 3) saklama süresi 0 olan geçici form: arşiv günü saklama sonu (SDV-AN-22)
            title = "Yıl Sonu Kampanyası Duyuru Formu (geçici)"
            if not one(db, "SELECT id FROM tdr_documents WHERE title=?", (title,)):
                doc_id = crud.insert(db, D.DOCUMENTS, {
                    "title": title, "category": "form", "owner": "mehmet.kaya", "retention_years": 0,
                    "process_id": process("Satış ve Sipariş Yönetimi"),
                    "description": "Yalnızca kampanya dönemi için; doldurulmuş formlar kayıt tutulmaz. " + TAG}, manager)
                audit_log.log(db, manager, "CREATE", "documents", doc_id, {"title": title, "retention_years": 0})
                D.transition(ctx(manager, doc_id, {"action": "archive",
                                                   "note": "Kampanya dönemi bitti; form kullanımdan kalktı, saklama "
                                                           "gerekmiyor"}))

        if self.enabled("cmdb"):
            from .modules import cmdb as C
            # 4) MCP itmesinde kaldırma bilgisi (SDV-AN-32)
            if not one(db, "SELECT id FROM tdr_cmdb_cis WHERE sys_id=?", ("demo-gecis-sunucu-01",)):
                items = [{"sys_id": f"demo-gecis-sunucu-0{i}", "name": f"srv-gecis-0{i}", "ci_class": "server",
                          "environment": "test", "operational_status": "operational", "business_criticality": "low",
                          "company": "Demo Teknoloji A.Ş.", "os": "Ubuntu", "os_version": "24.04"} for i in (1, 2)]
                C.push_route(ctx(MACHINE, body={"items": items}))
                db.execute("UPDATE tdr_cmdb_cis SET description=? WHERE sys_id LIKE ?",       # yerel alan
                           ("Veri merkezi göçü için geçici açıldı. " + TAG, "demo-gecis-sunucu-%"))
                C.push_route(ctx(MACHINE, body={"items": [items[1]], "removed": ["demo-gecis-sunucu-01"]}))

    def volume_datagov_controls(self):
        """Veri yönetişimi kuralları (K-058, Bölüm 09 risk maddeleri). Uygulamanın kendi işlevleriyle:
        - Kritiklik seviyesi (dört göz): "Düşük" seviyenin gözden geçirme sıklığını 60 aya çıkarma önerisi reddedilir;
          "Orta" seviyede kalite kuralı zorunlu ve sıklık 18 ay önerisi onaylanır; "Yüksek" seviyeyi CDE sayma önerisi
          (BCBS 239) Selin Aydın'ın onayını bekler (İşlerim; etkilenecek terim sayısı seviye kartında).
        - Derin veri alanı: Finans → Mutabakat ve Kapanış → Banka Mutabakatı; en alttaki alana bağlı yeni kaynağın
          tablolarının sahibi üç düzey yukarıdan gelir; liste, gösterge ve sağlık kontrolü "sahipli" sayar.
        - Toplu kaldırma onayı: aynı kaynakta modül göçünden sonra tam kapsamlı içe aktarım 6 tablonun 3'ünü kaldırır;
          ön izleme uyarır, içe aktarım açık onayla yapılır ve iz kaydına onay yazılır.
        - Örnekleme: toplayıcının okuma sınırı 20.000 değere indirilen VKN biçim kuralının son sonucu örneklemedir
          (okunan / toplam değer)."""
        import base64
        from types import SimpleNamespace
        from . import audit as audit_log, crud
        from .demo_platform import TAG
        from .modules import data_policy as P, datagov as D, quality as Q
        db = self.db
        manager = Principal("ayse.yilmaz", "SUPPLIER_MANAGER", "session", "Ayşe Yılmaz")
        admin = Principal("selin.aydin", "ADMIN", "session", "Selin Aydın")

        def ctx(principal, record_id=None, body=None):
            return SimpleNamespace(db=db, principal=principal, params={"id": record_id}, body=body or {}, app=self.app,
                                   query={})

        # 1) kritiklik seviyesi değişiklikleri dört gözle (VY-AN-19)
        levels = {x["name"]: x for x in rows(db, "SELECT * FROM tdr_data_criticality_levels WHERE active=1")}

        def in_use(level):
            return level and one(db, "SELECT COUNT(*) AS n FROM tdr_glossary_terms WHERE criticality_id=? AND "
                                     "status<>'retired'", (level["id"],))["n"]
        if not one(db, "SELECT id FROM tdr_audit_log WHERE object_type='data_criticality_levels' AND method='PROPOSE'"):
            low, mid, high = levels.get("Düşük"), levels.get("Orta"), levels.get("Yüksek")
            if in_use(low) and low["review_months"] != 60:
                P.level_propose(ctx(manager, low["id"], {
                    "review_months": 60, "note": "Düşük kritiklikteki pazarlama terimleri nadiren değişiyor; gözden "
                                                 "geçirme yükünü azaltmak için beş yılda bir yeterli."}))
                P.level_decide(ctx(admin, low["id"], {
                    "decision": "reject", "note": "Veri yönetişimi politikası en uzun 36 ay öngörüyor; kampanya "
                                                  "tanımları her yıl değişebiliyor."}))
            if in_use(mid) and not mid["dq_required"]:
                P.level_propose(ctx(manager, mid["id"], {
                    "dq_required": 1, "review_months": 18,
                    "note": "Olay, öncelik ve değişiklik verisi aylık SLA raporuna giriyor; kalite kuralı zorunlu olsun ve "
                            "18 ayda bir gözden geçirilsin."}))
                P.level_decide(ctx(admin, mid["id"], {"decision": "approve",
                                                      "note": "SLA raporu yönetim kuruluna sunuluyor; uygun."}))
            if in_use(high) and not high["cde"]:
                P.level_propose(ctx(manager, high["id"], {
                    "cde": 1, "note": "BCBS 239 uyum projesi: müşteri iletişim ve sipariş verisi düzenleyici raporlamaya "
                                      "giriyor; 'Yüksek' seviyedeki terimler kritik veri öğesi (CDE) sayılsın."}))

        # 2) derin veri alanı hiyerarşisi ve 3) onaylı toplu kaldırma (VY-AN-09, VY-AN-02)
        finance = one(db, "SELECT id FROM tdr_data_domains WHERE name=?", ("Finans",))
        name = "Banka Mutabakat Uygulaması"
        if finance and not one(db, "SELECT id FROM tdr_data_sources WHERE name=?", (name,)):
            closing = one(db, "SELECT id FROM tdr_data_domains WHERE name=?", ("Mutabakat ve Kapanış",))
            closing_id = closing["id"] if closing else self.add("data_domains", {
                "name": "Mutabakat ve Kapanış", "parent_id": finance["id"],
                "description": "Ay sonu kapanış ve hesap mutabakatı verisi; sahiplik Finans alanından devralınır. " + TAG})
            bank = one(db, "SELECT id FROM tdr_data_domains WHERE name=?", ("Banka Mutabakatı",))
            bank_id = bank["id"] if bank else self.add("data_domains", {
                "name": "Banka Mutabakatı", "parent_id": closing_id,
                "description": "Banka ekstreleri ile defter kayıtlarının eşleştirilmesi. " + TAG})
            sid = self.add("data_sources", {
                "name": name, "platform": "sql_server", "domain_id": bank_id, "custodian": "mehmet.kaya",
                "description": "Banka ekstre eşleştirme uygulaması; tablo sahibi veri alanı hiyerarşisinden gelir. " + TAG})

            def upload(tables, **body):
                doc = {"format": "tedarik.catalog.v1", "tables": [
                    {"schema": "mutabakat", "name": t, "columns": [{"name": c, "data_type": typ} for c, typ in cols]}
                    for t, cols in tables]}
                raw = base64.b64encode(json.dumps(doc).encode()).decode()
                return D.import_structure(ctx(admin, sid, {"filename": "mutabakat_katalog.json", "content_base64": raw,
                                                           **body}))
            key = [("hesap_no", "VARCHAR"), ("banka_kodu", "VARCHAR")]
            tables = [("ekstre_satir", key + [("islem_tarihi", "DATE"), ("tutar", "DECIMAL"), ("aciklama", "VARCHAR")]),
                      ("defter_kaydi", key + [("belge_no", "VARCHAR"), ("tutar", "DECIMAL"), ("kayit_tarihi", "DATE")]),
                      ("eslesme", [("eslesme_id", "BIGINT"), ("ekstre_id", "BIGINT"), ("belge_no", "VARCHAR")]),
                      ("eslesme_kurali", [("kural_id", "INT"), ("ad", "VARCHAR"), ("oncelik", "INT")]),
                      ("acik_kalem", key + [("tutar", "DECIMAL"), ("yas_gun", "INT")]),
                      ("kur_farki", [("tarih", "DATE"), ("doviz", "VARCHAR"), ("fark", "DECIMAL")])]
            upload(tables)
            # eşleştirme modülü ERP'ye taşındı: kaynakta yalnızca ekstre ve defter tabloları kaldı
            after = [t for t in tables if t[0] in ("ekstre_satir", "defter_kaydi", "acik_kalem")]
            preview = upload(after, scope="full", dry_run=True)
            if preview.get("removal_guard"):
                upload(after, scope="full", confirm_removal=True)

        # 4) örneklemeli kalite sonucu (VY-AN-40)
        rule = one(db, """SELECT r.* FROM tdr_dq_rules r JOIN tdr_data_tables t ON t.id=r.table_id JOIN tdr_data_sources s
            ON s.id=t.source_id JOIN tdr_data_columns c ON c.id=r.column_id WHERE s.name=? AND t.name=? AND c.name=?
            AND r.rule_type='format'""", ("SAP S/4HANA Üretim", "KNA1", "STCD1"))
        if rule and not one(db, "SELECT id FROM tdr_dq_results WHERE rule_id=? AND sampled=1", (rule["id"],)):
            col = one(db, """SELECT c.id FROM tdr_data_collectors c JOIN tdr_data_tables t ON t.source_id=c.source_id
                WHERE t.id=? AND c.connector<>'openlineage' ORDER BY c.id LIMIT 1""", (rule["table_id"],))
            params = {**json.loads(rule["params_json"] or "{}"), "max_rows": 20000}
            current = crud.get(db, Q.RULES, rule["id"])
            crud.update(db, Q.RULES, rule["id"], {"params_json": json.dumps(params)}, admin)
            audit_log.log(db, admin, "UPDATE", "dq_rules", rule["id"], {
                **audit_log.update_changes(current, {"params_json": json.dumps(params)}),
                "not": "Gece penceresi kısaldı; toplayıcı bu kuralda en çok 20.000 değer okuyacak (sonuç örnekleme olur)"})
            total = int((one(db, "SELECT row_count FROM tdr_data_tables WHERE id=?", (rule["table_id"],)) or {}).get(
                "row_count") or 48000)
            population = max(20001, int(total * 0.97))
            checked = 19870
            Q.record_result(db, crud.get(db, Q.RULES, rule["id"]), checked=checked, failed=int(checked * 0.018),
                            source="collector" if col else "manual", principal=admin,
                            collector_id=col["id"] if col else None, sampled=True, sample_size=20000,
                            population=population)

    def volume_privacy_controls(self):
        """Kişisel veri ve yapay zekâ kuralları (K-059, Bölüm 10 risk maddeleri). Uygulamanın kendi işlevleriyle:
        - "İşleme yapılmamalı" VKED: etkin "Çağrı merkezi ses analitiği ve duygu skoru" faaliyetinde onaylanır (sahibe ve
          hazırlayana bildirim, yüksek önemli eksik); taslak "Saha ekiplerinde sürekli konum takibi" faaliyeti bu kararla
          etkinleştirilemez.
        - Ek periyodik imha: çağrı merkezi kayıtlarının imhası yedekten geri yükleme testi nedeniyle yapılamaz; tamamlamada
          bulgu (KVKK md. 7) ve DÖF açılır, DÖF kalemde görünür.
        - Boşluk analizi: göstergesi yüksek açık veren madde "Uyumlu" girilir (madde Uyumsuz sayılır, yeniden
          değerlendirme işareti); md. 13 değerlendirmesi 14 ay önce yapılmıştır (eskimiş, geçmişte iki kayıt).
        - Yapay zekâ: ses analitiği sistemi "İşleme yapılmamalı" VKED'ye bağlı; toplantı kayıtlarında çalışan duygu
          analizi fikri yasaklı sınıflanır (ileri aşamaya alınamaz); fatura okuma sisteminin amacı masraf fişlerini
          kapsayacak biçimde genişler (yeniden sınıflandırma gerekli).
        - Keşif: bekleyen özel nitelikli bir öneri gerekçeyle reddedilir."""
        from types import SimpleNamespace
        from . import audit as audit_log, crud
        from .demo_platform import TAG, day, stamp
        from .modules import ai_inventory as A, privacy as P, regulation as R
        db = self.db
        if not one(db, "SELECT id FROM tdr_personal_data_categories LIMIT 1"):
            return
        manager = Principal("ayse.yilmaz", "SUPPLIER_MANAGER", "session", "Ayşe Yılmaz")
        admin = Principal("selin.aydin", "ADMIN", "session", "Selin Aydın")

        def ctx(principal, record_id=None, body=None):
            return SimpleNamespace(db=db, principal=principal, params={"id": record_id}, body=body or {}, app=self.app,
                                   query={})

        def ref(sql, *args):
            row = one(db, sql, args)
            return row["id"] if row else None
        unit = lambda name: ref("SELECT id FROM tdr_org_units WHERE name=?", name)          # noqa: E731
        cat = lambda name: ref("SELECT id FROM tdr_personal_data_categories WHERE name=?", name)   # noqa: E731

        def dpia(activity_id, title, necessity, risks, measures):
            did = ref("SELECT id FROM tdr_dpias WHERE title=?", title)
            if did:
                return did
            did = self.add("dpias", {"activity_id": activity_id, "title": title, "necessity": necessity, "risks": risks,
                                     "measures": measures, "residual_risk": "high", "decision": "do_not_proceed"})
            db.execute("UPDATE tdr_dpias SET prepared_by='zeynep.demir', last_edited_by='zeynep.demir' WHERE id=?", (did,))
            P.dpia_action("submit")(ctx(manager, did))
            P.dpia_action("approve")(ctx(admin, did))
            return did

        # 1) "İşleme yapılmamalı" kararı (KVY-AN-28)
        voice = ref("SELECT id FROM tdr_processing_activities WHERE name=?", "Çağrı merkezi ses analitiği ve duygu skoru")
        if not voice:
            voice = self.add("processing_activities", {
                "name": "Çağrı merkezi ses analitiği ve duygu skoru", "org_unit_id": unit("Müşteri Hizmetleri"),
                "purpose": "Görüşme sesinden müşteri memnuniyeti ve duygu skoru üretip temsilci performansını ölçmek",
                "owner": "zeynep.demir", "legal_basis": "explicit_consent", "special_legal_basis": "explicit_consent",
                "security_measures": "Ses kayıtları şifreli; analiz sonuçlarına yalnızca kalite ekibi erişir",
                "profiling": 1, "new_technology": 1, "large_scale": 1, "status": "active",
                "description": "Pilot olarak başlatıldı; VKED sonucu bekleniyordu. " + TAG}, created_days_ago=35)
            for name in ("Görsel ve İşitsel Kayıtlar", "Biyometrik Veri", "İletişim"):
                if cat(name):
                    db.execute("INSERT INTO tdr_processing_categories (activity_id, category_id) VALUES (?,?) ON CONFLICT DO NOTHING",
                               (voice, cat(name)))
        voice_dpia = dpia(voice, "VKED: ses analitiği ile duygu skoru",
                          "Hizmet kalitesi anket ve örneklem dinlemeyle ölçülebiliyor; sesten duygu çıkarımı amaç için ölçülü değil.",
                          "Ses verisinden duygu çıkarımı biyometrik nitelikte; müşteri hattında verilen rızanın özgür iradeye "
                          "dayandığı şüpheli; yanlış skor temsilci değerlendirmesinde ayrımcı sonuç doğurabilir.",
                          "Değerlendirilen önlemler (yalnızca metin dökümü, anonim skor) artık riski kabul edilebilir düzeye indirmiyor.")
        field = ref("SELECT id FROM tdr_processing_activities WHERE name=?", "Saha ekiplerinde sürekli konum takibi")
        if not field:
            field = self.add("processing_activities", {
                "name": "Saha ekiplerinde sürekli konum takibi", "org_unit_id": unit("Operasyon"),
                "purpose": "Saha teknisyenlerinin mesai içinde ve dışında araç ve telefon konumunu sürekli izlemek",
                "owner": "kerem.aksoy", "legal_basis": "legitimate_interest",
                "legal_basis_note": "Denge testi VKED'de yapıldı; mesai dışı izleme menfaat dengesini aşıyor.",
                "status": "draft", "description": "Öneri aşamasında. " + TAG}, created_days_ago=20)
            if cat("Lokasyon"):
                db.execute("INSERT INTO tdr_processing_categories (activity_id, category_id) VALUES (?,?) ON CONFLICT DO NOTHING",
                           (field, cat("Lokasyon")))
        dpia(field, "VKED: saha ekiplerinde sürekli konum takibi",
             "Görev ataması için yalnızca mesai içinde ve iş emri açıkken konum yeterli; sürekli izleme gerekli değil.",
             "Mesai dışı konumdan özel yaşama ilişkin çıkarım; çalışan üzerinde orantısız gözetim.",
             "Sürekli izleme yerine iş emri süresince konum paylaşımı önerildi; bu hâliyle işleme yapılmamalı.")

        # 2) yapılamayan imha kalemi: bulgu ve DÖF (KVY-AN-14)
        title = "Ek imha: çağrı merkezi ve kampanya kayıtları"
        if self.app.enabled("grc") and not ref("SELECT id FROM tdr_disposal_runs WHERE title=?", title):
            run = self.add("disposal_runs", {"title": title, "planned_date": day(-12), "owner": "mehmet.kaya"},
                           created_days_ago=20)
            items = P.disposal_generate(ctx(admin, run))["items"]
            ops = Principal("mehmet.kaya", "UNIT_USER", "session", "Mehmet Kaya")
            failed = next((i for i in items if "incident" in i["table_name"].lower() or "cagri" in i["table_name"].lower()),
                          items[0] if items else None)
            for n, i in enumerate(items):
                if i is failed:
                    values = {"outcome": "failed", "note": "Yedekten geri yükleme testi sürdüğü için tablo yazmaya kilitli; "
                                                           "imha bir sonraki bakım penceresine kaldı."}
                elif n % 4 == 0:
                    values = {"outcome": "not_needed", "record_count": 0, "note": "Süresi dolan kayıt yok"}
                else:
                    values = {"outcome": "done", "record_count": 40 + (i["table_id"] * 53) % 1800}
                audit_log.log(db, ops, "UPDATE", "disposal_items", i["id"], audit_log.update_changes(i, values))
                crud.update(db, P.DISPOSAL_ITEMS, i["id"], values, ops)
            if items:
                P.disposal_complete(ctx(admin, run, {"summary": "Saklama süresi dolan çağrı merkezi ve kampanya kayıtları "
                                                                "silindi; kilitli tablonun imhası DÖF ile izleniyor (sentetik)."}))

        # 3) boşluk analizi: göstergeyle çelişen "Uyumlu" beyan ve eskimiş değerlendirme (KVY-AN-34)
        std = R._standard(db, "KVKK")
        if std and not one(db, "SELECT id FROM tdr_regulation_assessment_history LIMIT 1"):
            result = R.analysis(db, "KVKK")
            target = next((a for a in result["articles"] if a["applicable"] and a["auto_status"] == "non_compliant"
                           and not a["assessment"]), None)
            if target:
                R.assess(ctx(admin, None, {"clause_id": target["id"], "status": "compliant", "owner": "zeynep.demir",
                                           "note": "Birim beyanı: 2025 VERBİS güncellemesinde gözden geçirildi, uyumlu."}))
            md13 = one(db, """SELECT a.* FROM tdr_regulation_assessments a JOIN tdr_clauses c ON c.id=a.clause_id
                WHERE c.standard_id=? AND c.code='md. 13'""", (std["id"],))
            if md13:
                old, older = stamp(430), stamp(800)
                db.execute("UPDATE tdr_regulation_assessments SET assessed_at=?, assessed_by='zeynep.demir' WHERE id=?",
                           (old, md13["id"]))
                for when, status, note in ((older, "partial", "Başvuru yalnızca web formundan alınıyor; KEP ve yazılı "
                                                              "başvuru kanalı tanımlı değil."),
                                           (old, "compliant", None)):
                    db.execute("""INSERT INTO tdr_regulation_assessment_history (clause_id, standard_code, standard_version,
                        clause_code, event, status, note, owner, due_date, assessed_by, assessed_at, actor, created_at)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""", (md13["clause_id"], "KVKK", std["version"], "md. 13", "assess",
                                                                status, note, "zeynep.demir", None, "zeynep.demir", when,
                                                                "zeynep.demir", when))

        # 4) yapay zekâ envanteri (KVY-AN-40, KVY-AN-41)
        def system(name, values, answers):
            sid = ref("SELECT id FROM tdr_ai_systems WHERE name=?", name)
            if sid:
                return None
            sid = self.add("ai_systems", {"name": name, **values, "description": TAG}, created_days_ago=15)
            A.classify_route(ctx(admin, sid, {"answers": answers}))
            return sid
        system("Çağrı merkezi duygu skoru (ses analitiği)", {
            "purpose": "Görüşme sesinden müşteri duygu skorunu çıkarıp kalite puanına eklemek", "role": "deployer",
            "source_type": "vendor", "supplier_id": ref("SELECT id FROM tdr_suppliers WHERE name=?", "Süphan Yazılım A.Ş."),
            "model_type": "speech", "deployment": "saas", "lifecycle": "pilot", "owner": "zeynep.demir",
            "technical_owner": "can.ozturk", "org_unit_id": unit("Müşteri Hizmetleri"), "uses_personal_data": 1,
            "uses_special_data": 1, "human_oversight": "Skorlar kalite uzmanınca örneklemle doğrulanır", "transparency_notice": 1,
            "log_retention_months": 12, "activity_id": voice, "dpia_id": voice_dpia},
            {"annex_iii": ["biometrics"], "transparency": ["emotion"]})
        system("Toplantı kayıtlarında çalışan duygu analizi", {
            "purpose": "Ekip toplantılarının ses ve görüntü kaydından çalışanların motivasyon ve stres düzeyini ölçmek",
            "role": "deployer", "source_type": "vendor", "model_type": "deep_learning", "deployment": "saas", "lifecycle": "idea",
            "owner": "nazli.er" if one(db, "SELECT username FROM users WHERE username='nazli.er'") else "selin.aydin",
            "org_unit_id": unit("İnsan Kaynakları"), "uses_personal_data": 1, "uses_special_data": 1},
            {"prohibited": ["emotion_workplace"]})
        invoice = one(db, "SELECT * FROM tdr_ai_systems WHERE name=?", ("Tedarikçi faturası okuma ve hesap sınıflandırma",))
        if invoice and invoice["risk_class"] != "unassessed" and not invoice["reclassify_reason"]:
            change = {"purpose": "Gelen e-fatura ve PDF faturalarla birlikte çalışan masraf fişlerini okuyup muhasebe hesabı, "
                                 "masraf yeri ve masraf sahibini önermek", "uses_personal_data": 1}
            audit_log.log(db, manager, "UPDATE", "ai_systems", invoice["id"], audit_log.update_changes(invoice, change))
            crud.update(db, A.SYSTEMS, invoice["id"], change, manager)

        # 5) özel nitelikli öneri gerekçeyle reddedilir (KVY-AN-03): malzeme kartında "tıbbi sarf" mal grubu açıklaması
        #    sağlık verisi önerisi üretir; veri sorumlusu gerekçeyle reddeder
        matkl = one(db, """SELECT c.*, t.source_id FROM tdr_data_columns c JOIN tdr_data_tables t ON t.id=c.table_id
            JOIN tdr_data_sources s ON s.id=t.source_id WHERE s.name=? AND t.name='MARA' AND c.name='MATKL'""",
                    ("SAP S/4HANA Üretim",))
        if matkl and not one(db, "SELECT id FROM tdr_pii_suggestions WHERE column_id=?", (matkl["id"],)):
            change = {"business_name": "Mal grubu", "technical_description": "Mal grubu; tıbbi sarf malzemeleri ayrı grupta izlenir"}
            audit_log.log(db, manager, "UPDATE", "data_columns", matkl["id"], audit_log.update_changes(matkl, change))
            crud.update(db, P.COLUMNS, matkl["id"], change, manager)
            P.discover(db, matkl["source_id"])
        pending = one(db, """SELECT s.id, c.name AS column_name, k.name AS category FROM tdr_pii_suggestions s
            JOIN tdr_personal_data_categories k ON k.id=s.category_id JOIN tdr_data_columns c ON c.id=s.column_id
            WHERE s.status='pending' AND k.special=1 ORDER BY s.confidence, s.id LIMIT 1""")
        if pending:
            P.suggestion_reject(ctx(admin, pending["id"], {
                "note": f"{pending['column_name']} kolonu kişiye ait {pending['category'].lower()} taşımıyor: 'tıbbi sarf' bir "
                        "ürün grubudur, kolon iş kodu tutuyor (sentetik)."}))


    def volume_conflict_fixes(self):
        """Kod, kılavuz ve karar metinlerinin eşitlenmesi (K-060, Bölüm 01–05 çelişki maddeleri). Uygulamanın kendi
        işlevleriyle: değerlendirilmiş iki açık riske yeni anahtar risk göstergesi tanımlanır; son iki ayın ölçümü
        yeşil ve sarı, bu ayın ölçümü kırmızıdır. Kırmızıya geçişte risk "Yeniden değerlendirilmeli" işaretlenir, risk ve
        gösterge sahibine "KRİ kırmızı eşiği aştı" bildirimi kuyruğa girer, denetim izine KRI_RED yazılır (RSK-AN-28)."""
        from . import crud
        from .modules.core import add_months
        from .schema import RESOURCES
        db = self.db
        analyst = Principal("okan.yildiz", "SUPPLIER_MANAGER", "session", "Okan Yıldız")
        this_month = date.today().replace(day=1)
        months = [add_months(this_month, -n).isoformat() for n in (2, 1, 0)]
        risks = rows(db, """SELECT id, code, category FROM tdr_supplier_risks WHERE status IN ('open','in_treatment')
            AND residual_score IS NOT NULL AND needs_reassessment=0 AND category IN ('security','technology','operational')
            ORDER BY residual_score DESC, id""")
        plans = (("Kritik yaması 30 günü aşan sunucu oranı", "%", 5, 10, (3.2, 6.8, 12.4)),
                 ("Başarısız yedek geri yükleme testi", "adet", 1, 3, (0, 2, 4)))
        for risk, (name, unit, amber, red, values) in zip(risks, plans):
            kri_id = self.add("kris", {"risk_id": risk["id"], "name": name, "unit": unit, "direction": "higher_worse",
                                       "threshold_amber": amber, "threshold_red": red, "frequency": "monthly",
                                       "owner": "okan.yildiz",
                                       "description": "Aylık ölçülür; kırmızıda risk yeniden değerlendirilir (sentetik)."})
            for period, value in zip(months, values):
                crud.insert(db, RESOURCES["kri_values"], {"kri_id": kri_id, "period": period, "value": value,
                                                          "note": "Aylık ölçüm (sentetik)"}, analyst)

    def volume_conflict_continuity(self):
        """K-061 md. 8 (BCM-AN-36): onaylı yüksek kritiklikte yeni bir BİA, etkin sözleşmesi olmayan bir tedarikçiye
        bağımlıdır. GRC Sağlık Kontrolü "Kritik / yüksek BİA'ya bağımlı, etkin sözleşmesi olmayan tedarikçiler"
        kuralında bu tedarikçiyi gösterir. Bağımlılık BİA onaylanmadan önce eklenir (onaylı BİA kilitlidir)."""
        from .demo_platform import TAG, day, stamp
        from .modules import continuity as B
        db = self.db
        process = one(db, """SELECT p.id, p.name FROM tdr_processes p WHERE p.active=1 AND NOT EXISTS
            (SELECT 1 FROM tdr_bias b WHERE b.process_id=p.id) ORDER BY p.id LIMIT 1""")
        supplier = one(db, """SELECT s.id, s.name FROM tdr_suppliers s WHERE s.status='active' AND NOT EXISTS
            (SELECT 1 FROM tdr_contracts k WHERE k.supplier_id=s.id AND k.status IN ('active','expiring')
             AND (k.end_date IS NULL OR k.end_date >= ?)) ORDER BY CASE s.tier WHEN 'critical' THEN 0 WHEN 'high' THEN 1
             ELSE 2 END, s.id LIMIT 1""", (date.today().isoformat(),))
        if not process or not supplier or not one(db, "SELECT id FROM tdr_bias LIMIT 1"):
            return                                       # süreklilik temel verisi yoksa (eski demo) eklenmez
        bia_id = self.add("bias", {
            "title": f"{process['name']} BİA", "process_id": process["id"], "owner": "zeynep.demir", "rto_hours": 4,
            "rpo_hours": 1, "description": TAG + " Dış hizmet sağlayıcısına bağımlı; sözleşme kaydı henüz yok.",
            "workaround": "Elle kayıt ve sonradan giriş", "review_date": day(200)}, created_days_ago=20)
        windows = list(B.WINDOWS)
        for category in B.IMPACT_CATEGORIES:
            for i, window in enumerate(windows):
                db.execute("INSERT INTO tdr_bia_impacts (bia_id, category, time_window, level, note) VALUES (?,?,?,?,?)",
                           (bia_id, category, window, min(5, i + 2), None))     # MTPD 8 saat: Yüksek
        db.execute("INSERT INTO tdr_bia_suppliers (bia_id, supplier_id, note) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                   (bia_id, supplier["id"], "Barındırma ve işletim hizmeti; sözleşmede süreklilik ve denetim hakkı "
                                            "maddesi doğrulanmalı (sentetik)"))
        app = one(db, "SELECT id FROM tdr_cmdb_cis WHERE ci_class='business_app' ORDER BY id LIMIT 1")
        if app:
            db.execute("INSERT INTO tdr_bia_applications (bia_id, ci_id, required_rto_hours, note) VALUES (?,?,?,?) "
                       "ON CONFLICT DO NOTHING", (bia_id, app["id"], 4, "Süreç bu uygulama olmadan yürütülemez"))
        mtpd_hours, criticality = B.derive(db, bia_id)
        db.execute("UPDATE tdr_bias SET mtpd_hours=?, criticality=?, prepared_by='zeynep.demir' WHERE id=?",
                   (mtpd_hours, criticality, bia_id))
        db.execute("UPDATE tdr_bias SET status='approved', approved_by='selin.aydin', approved_at=? WHERE id=?",
                   (stamp(10), bia_id))

    def volume_bcm_k069(self):
        """K-069 (Bölüm 07 iş sürekliliği), uygulamanın kendi kuralları ve işlevleriyle:
        - Onaylı BİA ve planların sürüm numarası ve onay anındaki içerik görüntüsü (BCM-AN-02); "Ödeme İşlemleri"
          sürecinin önceki yıl BİA'sı yerini yenisine bırakmış geçmiş kayıttır (BCM-AN-10).
        - BİA kaynak gereksinimleri (personel, yer, ekipman, hayati kayıt; hayati kayıt veri kataloğundaki tabloya bağlı),
          tedarikçinin RTO taahhüdü ve alternatifi, uygulamaların yedekleme aralığı (BCM-AN-06/37/38, RPO açığı).
        - Strateji seçenekleri: seçilen, değerlendirilen ve gerekçesiyle reddedilen (BCM-AN-18).
        - Yıllık tatbikat programları (geçen yıl kapandı, bu yıl etkin, gelecek yıl taslak; BCM-AN-22) ve çağrı ağacı
          katılımcı yanıtları (BCM-AN-25).
        - Gerekçeyle iade edilmiş BİA, BİA'dan açılmış risk ve kaldırılmış bağ (BCM-AN-01/07/09); onayda bekleyen plan
          revizyonu: bir adım kaldırıldı, bir adım ve strateji seçenekleri eklendi (BCM-AN-13/17/18).
        - Krizlerde etkilenen BİA'lar, görev hedef zamanı, kayıp olayı ve ITSM kaydı (BCM-AN-30/32)."""
        import json as _json
        from types import SimpleNamespace
        from . import audit as audit_log, crud
        from .demo_platform import TAG, day, stamp
        from .modules import continuity as B, crisis as CR
        db, r = self.db, random.Random(20261209)
        if not one(db, "SELECT id FROM tdr_bias WHERE status='approved' LIMIT 1"):
            return                                       # süreklilik temel verisi yoksa (eski demo) eklenmez
        manager = Principal("ayse.yilmaz", "SUPPLIER_MANAGER", "session", "Ayşe Yılmaz")
        admin = Principal("selin.aydin", "ADMIN", "session", "Selin Aydın")
        system = Principal("system", "ADMIN", "system", "Demo verisi")

        def ctx(principal, record_id=None, body=None, kind=None):
            return SimpleNamespace(db=db, principal=principal, params={"id": record_id}, body=body or {}, app=self.app,
                                   query={}, path_kind=kind)

        def snapshot(res, record, version, approved_by, approved_at, patch=None):
            content = B.snapshot_content(db, res, record["id"])
            content["record"].update(patch or {})
            db.execute("INSERT INTO tdr_bcm_versions (object_type, object_id, version, approved_by, approved_at, "
                       "content_json, created_at) VALUES (?,?,?,?,?,?,?)",
                       (res.name, record["id"], str(version), approved_by or "selin.aydin", approved_at,
                        _json.dumps(content, default=str, ensure_ascii=False), approved_at))

        # 1) tedarikçinin RTO taahhüdü ve alternatifi; uygulamaların yedekleme aralığı (bazısı RPO'yu karşılamaz)
        for link in rows(db, """SELECT d.id, b.rto_hours FROM tdr_bia_suppliers d JOIN tdr_bias b ON b.id=d.bia_id
            WHERE d.status='active' AND d.committed_rto_hours IS NULL ORDER BY d.id"""):
            rto = link["rto_hours"]
            committed = None if rto is None else max(0.5, float(rto) * r.choice([0.5, 1, 1, 2, 4]))
            db.execute("UPDATE tdr_bia_suppliers SET committed_rto_hours=?, alternative=? WHERE id=?",
                       (committed, r.choice(["none", "possible", "possible", "ready"]), link["id"]))
        if "backup_interval_hours" in db.columns("tdr_cmdb_cis"):
            apps = rows(db, """SELECT ci.id, MIN(b.rpo_hours) AS rpo FROM tdr_bia_applications a JOIN tdr_cmdb_cis ci
                ON ci.id=a.ci_id JOIN tdr_bias b ON b.id=a.bia_id WHERE a.status='active' AND b.status NOT IN
                ('archived','superseded') AND ci.backup_interval_hours IS NULL GROUP BY ci.id ORDER BY ci.id""")
            for i, app in enumerate(apps):
                rpo = app["rpo"]
                interval = 24 if rpo is None else float(rpo) * 3 if i % 4 == 1 and rpo else max(float(rpo) / 2, 0.25)
                db.execute("UPDATE tdr_cmdb_cis SET backup_interval_hours=? WHERE id=?", (interval, app["id"]))

        # 2) kaynak gereksinimleri; hayati kayıt veri kataloğundaki tabloya bağlanır (veri yönetişimi açıksa)
        tables = {}
        if "id" in db.columns("tdr_data_tables"):
            for name in ("account", "KNA1", "PA0002", "incident"):
                t = one(db, "SELECT id FROM tdr_data_tables WHERE name=? AND status<>'removed' ORDER BY id LIMIT 1", (name,))
                if t:
                    tables[name] = t["id"]
        records = {"Ödeme İşlemleri": ("Müşteri ana verisi (SAP KNA1)", "KNA1"),
                   "Finans ve Muhasebe": ("Müşteri ana verisi (SAP KNA1)", "KNA1"),
                   "Satış ve Sipariş Yönetimi": ("CRM müşteri hesapları", "account"),
                   "İnsan Kaynakları": ("Personel özlük kayıtları (SAP PA0002)", "PA0002"),
                   "Olay Yönetimi": ("ITSM olay kayıtları", "incident")}
        for bia in rows(db, """SELECT b.*, p.name AS process_name FROM tdr_bias b LEFT JOIN tdr_processes p
            ON p.id=b.process_id WHERE b.status IN ('draft','in_review','approved') AND NOT EXISTS
            (SELECT 1 FROM tdr_bia_resources x WHERE x.bia_id=b.id) ORDER BY b.id"""):
            rto = float(bia["rto_hours"]) if bia["rto_hours"] is not None else 24
            staff = bia["min_staff"] or 3
            record, table = records.get(bia["process_name"], ("Süreç prosedürleri ve yetki matrisi", None))
            for kind, name, quantity, within, note, table_id in (
                    ("staff", "Süreci yürüten eğitimli personel", staff, rto, "Yedek personel listesi süreç sahibinde", None),
                    ("location", "Ankara ofisi alternatif çalışma alanı", None, max(rto, 4), "Uzaktan çalışma da kabul edilir",
                     None),
                    ("equipment", "VPN erişimli dizüstü bilgisayar", staff, rto, None, None),
                    ("vital_record", record, None, rto, "Son yedekten erişilebilir olmalı", tables.get(table))):
                data = {"bia_id": bia["id"], "resource_type": kind, "name": name, "quantity": quantity,
                        "needed_within_hours": within, "note": note, "data_table_id": table_id}
                if bia["status"] == "draft":
                    self.add("bia_resources", {k: v for k, v in data.items() if v is not None})
                else:                             # onaylı / onaydaki BİA kilitli: kaynaklar onaydan önce girilmişti
                    db.execute("INSERT INTO tdr_bia_resources (bia_id, resource_type, name, quantity, needed_within_hours, "
                               "data_table_id, note, status) VALUES (?,?,?,?,?,?,?,'active')",
                               (bia["id"], kind, name, quantity, within, table_id, note))

        # 3) strateji seçenekleri (onaylı planlarda onaydan önce değerlendirilmişti)
        strategies = {
            "Veri Merkezi Felaket Kurtarma Planı": (
                ("İkincil veri merkezinde sıcak yedek", "redundancy", 2, 1800000, "selected",
                 "Kritik uygulamaların 2 saatlik RTO hedefini karşılayan tek seçenek; bütçe yönetim kurulunca onaylandı."),
                ("Buluta yedekten geri yükleme", "backup_restore", 12, 350000, "rejected",
                 "Kurtarma süresi kritik uygulamaların RTO hedefini aşıyor; yalnızca arşiv sistemleri için uygun."),
                ("Barındırma sağlayıcısında soğuk site", "alternate_site", 48, 600000, "proposed", None)),
            "Kurumsal İş Sürekliliği Planı": (
                ("Uzaktan çalışma ve VPN kapasite artırımı", "remote_work", 4, 250000, "selected",
                 "Bina erişim kaybında personelin %90'ı 4 saat içinde uzaktan çalışabiliyor."),
                ("Ankara ofisinde ayrılmış alternatif çalışma alanı", "alternate_site", 8, 420000, "selected",
                 "Çağrı merkezi ve ödeme operasyonu uzaktan sürdürülemiyor; 40 masa ayrıldı."),
                ("İş kesintisi sigortası", "insurance", None, 90000, "proposed", None)),
            "Ödeme Hizmetleri Süreklilik Planı": (
                ("Yedek sanal POS sağlayıcısı", "alternate_supplier", 1, 150000, "selected",
                 "Birincil sağlayıcı kesintisinde trafik 1 saat içinde yedek sağlayıcıya yönlendiriliyor."),
                ("Elle onay ve sonradan işleme", "manual_workaround", 0.5, 20000, "rejected",
                 "Günlük işlem hacminde sürdürülebilir değil; yalnızca kritik müşteriler için geçici çözüm."))}
        for title, options in strategies.items():
            plan = one(db, "SELECT id, approved_at FROM tdr_bc_plans WHERE title=? AND status='approved'", (title,))
            if not plan or one(db, "SELECT id FROM tdr_bc_strategies WHERE plan_id=?", (plan["id"],)):
                continue
            first_bia = one(db, "SELECT bia_id FROM tdr_bc_plan_bias WHERE plan_id=? ORDER BY bia_id LIMIT 1", (plan["id"],))
            for i, (name, kind, hours, cost, decision, rationale) in enumerate(options):
                db.execute("INSERT INTO tdr_bc_strategies (plan_id, bia_id, title, strategy_type, description, recovery_hours, "
                           "estimated_cost, resource_needs, decision, rationale, created_at, updated_at) "
                           "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                           (plan["id"], first_bia["bia_id"] if first_bia and i == 0 else None, name, kind, TAG, hours, cost,
                            "Bütçe, sözleşme ve eğitim gereksinimi strateji çalıştayında belirlendi", decision, rationale,
                            stamp(220), stamp(200)))

        # 4) yerini yenisine bırakmış BİA ve onay görüntüleri (sürüm numarasıyla)
        current = one(db, "SELECT * FROM tdr_bias WHERE title='Ödeme işlemleri BİA' AND status='approved'")
        if current and not one(db, "SELECT id FROM tdr_bias WHERE superseded_by=?", (current["id"],)):
            old_id = self.add("bias", {
                "title": f"Ödeme işlemleri BİA ({(date.today() - timedelta(days=430)).year})", "process_id": current["process_id"],
                "company_id": current["company_id"], "org_unit_id": current["org_unit_id"], "owner": current["owner"],
                "rto_hours": 1, "rpo_hours": 0.5, "min_staff": 4,
                "description": TAG + " Önceki yılın analizi; yeni BİA onaylanınca yerini ona bıraktı.",
                "workaround": "Kritik ödemeler için elle onay ve telefonla teyit", "review_date": day(-60)},
                created_days_ago=430)
            for impact in rows(db, "SELECT category, time_window, level FROM tdr_bia_impacts WHERE bia_id=?", (current["id"],)):
                db.execute("INSERT INTO tdr_bia_impacts (bia_id, category, time_window, level, note) VALUES (?,?,?,?,?)",
                           (old_id, impact["category"], impact["time_window"], max(1, impact["level"] - 1), None))
            for app in rows(db, "SELECT ci_id, required_rto_hours FROM tdr_bia_applications WHERE bia_id=?", (current["id"],)):
                db.execute("INSERT INTO tdr_bia_applications (bia_id, ci_id, required_rto_hours, note) VALUES (?,?,?,?)",
                           (old_id, app["ci_id"], 1, "Süreç bu uygulama olmadan yürütülemez"))
            mtpd_hours, criticality = B.derive(db, old_id)
            db.execute("UPDATE tdr_bias SET mtpd_hours=?, criticality=?, prepared_by=?, status='approved', version=1, "
                       "approved_by='selin.aydin', approved_at=? WHERE id=?",
                       (mtpd_hours, criticality, current["owner"], stamp(420), old_id))
            snapshot(B.BIAS, {"id": old_id}, 1, "selin.aydin", stamp(420))
            db.execute("UPDATE tdr_bias SET status='superseded', superseded_by=?, updated_at=? WHERE id=?",
                       (current["id"], current["approved_at"], old_id))
            db.execute("UPDATE tdr_bias SET version=2 WHERE id=?", (current["id"],))
            audit_log.log(db, system, "SUPERSEDE", "bias", old_id, {"from": "approved", "to": "superseded",
                                                                     "superseded_by": current["code"]})
        for bia in rows(db, "SELECT * FROM tdr_bias WHERE status='approved' AND approved_at IS NOT NULL ORDER BY id"):
            if not one(db, "SELECT id FROM tdr_bcm_versions WHERE object_type='bias' AND object_id=?", (bia["id"],)):
                version = max(int(bia["version"] or 0), 1)
                db.execute("UPDATE tdr_bias SET version=? WHERE id=?", (version, bia["id"]))
                snapshot(B.BIAS, bia, version, bia["approved_by"], bia["approved_at"], {"version": version})
        for plan in rows(db, "SELECT * FROM tdr_bc_plans WHERE status='approved' AND approved_at IS NOT NULL ORDER BY id"):
            if not one(db, "SELECT id FROM tdr_bcm_versions WHERE object_type='bc_plans' AND object_id=?", (plan["id"],)):
                snapshot(B.PLANS, plan, plan["version"], plan["approved_by"], plan["approved_at"])

        # 5) tatbikat programları: dönemdeki tatbikatlar programa bağlanır (gerçek olay tatbikatları program dışında)
        year = date.today().year
        for y, status, objectives, min_types, note in (
                (year - 1, "closed", "Her onaylı plan yılda en az bir kez sınanır; çağrı ağacı yarıyılda bir.", 3,
                 "Dönem kapandı; sınanmayan planlar bu yılın programına taşındı."),
                (year, "active", "Her onaylı plan yılda en az bir kez sınanır; en az üç farklı tatbikat türü; çağrı ağacı "
                                 "yarıyılda bir; DR planı fonksiyonel tatbikatla.", 3, None),
                (year + 1, "draft", "Tam ölçekli tatbikat ve ödeme ağ geçidi geçişi öncelikli.", 4,
                 "Bütçe onayı bekleniyor.")):
            start, end = f"{y}-01-01", f"{y}-12-31"
            if one(db, "SELECT id FROM tdr_bc_exercise_programs WHERE period_start=?", (start,)):
                continue
            program_id = crud.insert(db, B.PROGRAMS, {
                "code": self._vcode(B.PROGRAMS, start), "title": f"{y} Tatbikat Programı", "period_start": start,
                "period_end": end, "owner": "zeynep.demir", "status": status, "objectives": objectives,
                "min_types": min_types, "note": note}, None)
            self._backdate("bc_exercise_programs", program_id, max((date.today() - date(y - 1, 12, 15)).days, 1))
            db.execute("UPDATE tdr_bc_exercises SET program_id=? WHERE program_id IS NULL AND exercise_type<>'real_incident' "
                       "AND planned_date>=? AND planned_date<=?", (program_id, start, end))

        # 6) çağrı ağacı katılımcıları: tamamlanan testte yanıtlar, yaklaşan testte bekleyen davet
        people = (("Kerem Aksoy", "Kriz yöneticisi", "responded", 3), ("Zeynep Demir", "Müşteri hizmetleri", "responded", 9),
                  ("Mehmet Kaya", "BT altyapı", "responded", 14), ("Okan Yıldız", "Bilgi güvenliği", "responded", 22),
                  ("Ayşe Yılmaz", "Tedarik yönetimi", "responded", 31), ("Deniz Koç", "Uygulama sahipleri", "no_response", None),
                  ("Emre Tan", "Hukuk", "responded", 34), ("Nazlı Er", "İnsan kaynakları", "unreachable", None))
        done = one(db, "SELECT id FROM tdr_bc_exercises WHERE title='Çağrı ağacı testi — ikinci yarıyıl' AND status='completed'")
        if done and not one(db, "SELECT id FROM tdr_bc_exercise_participants WHERE exercise_id=?", (done["id"],)):
            for level, (name, role, response, minutes) in enumerate(people):
                db.execute("INSERT INTO tdr_bc_exercise_participants (exercise_id, name, team_role, contact, response, "
                           "response_minutes, note) VALUES (?,?,?,?,?,?,?)",
                           (done["id"], name, role, f"Çağrı ağacı listesi, {level // 3 + 1}. seviye", response, minutes,
                            "Kayıtlı telefon numarası güncel değildi; liste güncellendi" if response == "unreachable" else
                            "Mesai dışı; yedek irtibat kişisine ulaşıldı" if response == "no_response" else None))
        upcoming = one(db, "SELECT id FROM tdr_bc_exercises WHERE title='Çağrı ağacı testi' AND status='planned'")
        if upcoming and not one(db, "SELECT id FROM tdr_bc_exercise_participants WHERE exercise_id=?", (upcoming["id"],)):
            for level, (name, role, _, _) in enumerate(people):
                crud.insert(db, B.PARTICIPANTS, {"exercise_id": upcoming["id"], "name": name, "team_role": role,
                                                 "contact": f"Çağrı ağacı listesi, {level // 3 + 1}. seviye"}, None)

        # 7) iade edilen BİA: gerekçe, BİA'dan açılan risk, yanlışlıkla eklenip kaldırılan uygulama bağı
        bia = one(db, "SELECT * FROM tdr_bias WHERE title='Problem yönetimi BİA' AND status='draft' AND return_note IS NULL")
        if bia:
            B.transition(ctx(manager, bia["id"], {"action": "submit"}, "bias"))
            B.transition(ctx(admin, bia["id"], {
                "action": "return", "note": "RTO 72 saat, bağlı ITSM Platformu'nun 8 saatlik kurtarma hedefiyle tutarsız; "
                                            "kök neden analizi için gereken personel ve kayıt kaynaklarını da ekleyin."}, "bias"))
            portal = self._by("cmdb_cis", "name", "Müşteri Portalı")
            if portal and not one(db, "SELECT id FROM tdr_bia_applications WHERE bia_id=? AND ci_id=?", (bia["id"], portal)):
                link = crud.insert(db, B.BIA_APPS, {"bia_id": bia["id"], "ci_id": portal, "required_rto_hours": 24}, manager)
                crud.update(db, B.BIA_APPS, link, {"status": "removed",
                                                   "note": "Süreç bu uygulamayı kullanmıyor; yanlışlıkla eklenmişti"}, manager)
            B.bia_risk(ctx(manager, bia["id"], {
                "title": "Problem kayıtlarının uzun kesintide izlenememesi", "category": "continuity", "likelihood": 2,
                "impact": 3, "owner": "kerem.aksoy", "cause": "ITSM Platformu'nun uzun süreli kesintisi",
                "risk_event": "Açık problem kayıtlarına ve kök neden analizlerine erişilemez",
                "consequence": "Tekrarlayan olayların kök nedeni geç bulunur; hizmet seviyesi düşer",
                "description": TAG}))

        # 8) onayda bekleyen plan revizyonu: bir adım kaldırıldı, bir adım ve strateji seçenekleri eklendi
        plan = one(db, "SELECT * FROM tdr_bc_plans WHERE title='Kriz İletişim Planı' AND status='approved'")
        if plan:
            B.transition(ctx(manager, plan["id"], {"action": "revise"}, "plans"))
            step = one(db, "SELECT id FROM tdr_bc_plan_steps WHERE plan_id=? AND action LIKE ? AND status='active'",
                       (plan["id"], "Alternatif çalışma yerine%"))
            if step:
                crud.update(db, B.STEPS, step["id"], {"status": "removed"}, manager)
            crud.insert(db, B.STEPS, {"plan_id": plan["id"], "phase": "response", "position": 2,
                                      "action": "Basın açıklaması taslağının hukuk ve üst yönetim onayına sunulması",
                                      "responsible": "Kurumsal iletişim", "target_minutes": 90}, manager)
            for name, kind, hours, cost, decision, rationale in (
                    ("Hazır açıklama şablonları ve onay zinciri", "manual_workaround", 1, 15000, "selected",
                     "İlk açıklama 1 saat içinde yayımlanabiliyor; hukuk onayı şablon üzerinden hızlanıyor."),
                    ("Dış iletişim ajansıyla kriz destek sözleşmesi", "alternate_supplier", 2, 180000, "proposed", None)):
                crud.insert(db, B.STRATEGIES, {"plan_id": plan["id"], "title": name, "strategy_type": kind,
                                               "recovery_hours": hours, "estimated_cost": cost, "decision": decision,
                                               "rationale": rationale, "description": TAG}, manager)
            B.transition(ctx(manager, plan["id"], {"action": "submit"}, "plans"))

        # 9) krizler: etkilenen BİA'lar, görev hedef zamanı, kayıp olayı ve ITSM kaydı
        linked = 0
        for k in rows(db, "SELECT * FROM tdr_bc_incidents ORDER BY id"):
            bia_ids = [x["bia_id"] for x in rows(db, """SELECT DISTINCT pb.bia_id FROM tdr_bc_incident_plans m
                JOIN tdr_bc_plan_bias pb ON pb.plan_id=m.plan_id JOIN tdr_bias b ON b.id=pb.bia_id
                WHERE m.incident_id=? AND b.status='approved'""", (k["id"],))]
            CR._set_bias(db, k["id"], bia_ids, "plan")
            for t in rows(db, "SELECT id, target_minutes, created_at FROM tdr_bc_incident_tasks WHERE incident_id=? "
                              "AND due_at IS NULL AND target_minutes IS NOT NULL", (k["id"],)):
                db.execute("UPDATE tdr_bc_incident_tasks SET due_at=? WHERE id=?",
                           (CR._due(k["declared_at"], t["target_minutes"]), t["id"]))
            linked += len(bia_ids)
        for title, loss, ref in (("Ödeme ağ geçidine dağıtık hizmet engelleme saldırısı", "DDoS saldırısı%", "INC0031907"),
                                 ("Bulut sağlayıcının bölgesel kesintisi", None, "INC0041872"),
                                 ("Ana yerleşkede yangın alarmı ve bina tahliyesi", None, "INC0045120")):
            k = one(db, "SELECT id FROM tdr_bc_incidents WHERE title=? AND external_ref IS NULL", (title,))
            if not k:
                continue
            event = one(db, "SELECT id FROM tdr_loss_events WHERE title LIKE ? ORDER BY id LIMIT 1", (loss,)) \
                if loss and "id" in db.columns("tdr_loss_events") else None
            db.execute("UPDATE tdr_bc_incidents SET external_ref=?, loss_event_id=? WHERE id=?",
                       (ref, event["id"] if event else None, k["id"]))
        audit_log.log(db, system, "UPDATE", "bc_incidents", None,
                      {"etkilenen_bia": linked, "rule": "K-069 (etkilenen BİA, görev hedef zamanı, kayıp olayı, ITSM kaydı)"})

    def volume_conflict_privacy(self):
        """K-061 md. 14–15 (KVY-AN-05, KVY-AN-13): Politika Parametreleri'nde resmî tatil listesi (yalnızca boşsa;
        sabit tarihli ulusal bayramlar 2026–2027 ve 2026 dinî bayramları; kurum Diyanet takvimiyle tamamlar) ve
        kullanımdan kaldırılmış (pasif) bir saklama kuralına bağlı kişisel veri tablosu. Boşluk analizinde saklama
        göstergesi bu tabloyu "Tabloya bağlı saklama ve imha kuralı pasif" diye gösterir; periyodik imha kapsamına girmez."""
        from .demo_platform import TAG
        db = self.db
        row = one(db, "SELECT id, value_json FROM tdr_policies WHERE code='privacy.holidays'")
        if row and json.loads(row["value_json"] or "[]") == []:
            holidays = ["2026-01-01", "2026-03-20", "2026-03-21", "2026-03-22", "2026-04-23", "2026-05-01", "2026-05-19",
                        "2026-05-27", "2026-05-28", "2026-05-29", "2026-05-30", "2026-07-15", "2026-08-30", "2026-10-29",
                        "2027-01-01", "2027-04-23", "2027-05-01", "2027-05-19", "2027-07-15", "2027-08-30", "2027-10-29"]
            db.execute("UPDATE tdr_policies SET value_json=? WHERE id=?", (json.dumps(holidays), row["id"]))
        table = one(db, """SELECT t.id FROM tdr_data_tables t WHERE t.status<>'removed' AND t.retention_rule_id IS NULL
            AND EXISTS (SELECT 1 FROM tdr_data_columns c WHERE c.table_id=t.id AND c.status='active'
                        AND c.personal_data IN ('personal','special')) ORDER BY t.id LIMIT 1""")
        if not table:
            return
        rule = self.add("retention_rules", {
            "name": "Eski kampanya katılım listeleri (kullanımdan kaldırıldı)", "period_value": 2, "period_unit": "year",
            "trigger_event": "Kampanya bitişi", "disposal_method": "destruction", "owner": "ayse.yilmaz",
            "legal_reference": "Örnek dayanak (sentetik)", "description": TAG + " Yerine yeni kural yazılmalı.",
            "active": 0})
        db.execute("UPDATE tdr_data_tables SET retention_rule_id=? WHERE id=?", (rule, table["id"]))

    def volume_health_history(self):
        """K-062 md. 17 (PLT-AN-43): Sağlık kontrolü ekranındaki 30 günlük eğilim için dünden geriye 30 günlük örnek
        puan. Bugünün puanını günlük iç kontroller işi (grc.run) yazar. Bugünkü puandan geriye doğru düşen, hafta
        sonları yatay giden sentetik bir iyileşme eğrisi; madde sayıları kaydedilmez (yalnızca puan örnektir)."""
        from types import SimpleNamespace
        from .demo_platform import TAG
        from .modules.insights import evaluate_health
        db = self.db
        system = Principal("system", "ADMIN", "system", "Demo")
        now = evaluate_health(SimpleNamespace(db=db, app=self.app, principal=system, query={}, params={}, body={}))
        if now["score"] is None:
            return
        rnd = random.Random(62)
        score = float(now["score"])
        today = date.today()
        for back in range(1, 31):
            day = today - timedelta(days=back)
            if day.weekday() < 5:
                score -= rnd.choice((0, 0.5, 1, 1, 1.5))
            value = max(0, min(100, round(score)))
            db.execute("INSERT INTO tdr_health_snapshots (snapshot_date, score, checks_json, created_at) "
                       "VALUES (?,?,?,?) ON CONFLICT (snapshot_date) DO NOTHING",
                       (day.isoformat(), value, json.dumps({"demo": TAG}), f"{day.isoformat()}T06:15:00+00:00"))

    def volume_risk_governance(self):
        """K-066 (Bölüm 04 [Eksik]) uygulamanın kendi işlevleriyle:
        - "Gözden geçirildi, değişiklik yok": değerlendirilmiş, işaretsiz dört riskte değiştirilemez gözden geçirme kaydı;
          sonraki tarih seviyenin politikadaki aralığından (`risk.review_months`) gelir (RSK-AN-32).
        - Risk iştahı: teknoloji beyanında Yöneticinin önerdiği eşik düşüşü ikinci Yöneticinin onayını bekler (RSK-AN-01).
        - İşleme faaliyeti: sahibi yapılanları yazıp etkinlik doğrulamasına gönderir; doğrulamayı faaliyet sahibinden farklı
          biri yapar (RSK-AN-24).
        - Yönetime sunulan risk raporu tarihli ve SHA-256 özetiyle saklanır (RSK-AN-55)."""
        from types import SimpleNamespace
        from . import audit, crud
        from .demo import USERS
        from .modules import risks as R
        db = self.db
        admin = Principal("selin.aydin", "ADMIN", "session", "Selin Aydın")
        roles = {u[0]: (u[1], u[2], u[3]) for u in USERS}

        def person(username):
            """Kişinin birim kapsamı girişteki gibi `tdr_user_units`'ten okunur. Hesap yoksa (veri dökümünden kurulmuş
            sistem) birimler adla çözülür: önceki sürümle yüklenmiş demoda birim kodları farklıdır."""
            name, role, codes = roles.get(username, (None, None, []))
            if role not in ("ADMIN", "SUPPLIER_MANAGER", "UNIT_USER"):
                return admin
            user = one(db, "SELECT id FROM users WHERE username=?", (username,))
            units = frozenset(r["org_unit_id"] for r in rows(db, "SELECT org_unit_id FROM tdr_user_units WHERE user_id=?",
                                                              (user["id"],))) if user else frozenset()
            if not units:
                units = frozenset(self.ids["unit"][c] for c in codes if c in self.ids.get("unit", {}))
            return Principal(username, role, "session", name, units=units)

        def ctx(principal, record_id=None, body=None):
            return SimpleNamespace(db=db, principal=principal, params={"id": record_id}, body=body or {}, app=self.app,
                                   query={})
        notes = ("Kontrol testleri, göstergeler ve olay kayıtları incelendi; olasılık ve etki değişmedi (sentetik).",
                 "Tedarikçinin aylık hizmet raporu ve sözleşme maddeleri gözden geçirildi; risk profili aynı (sentetik).")
        for k, risk in enumerate(rows(db, """SELECT r.id, r.owner, r.risk_level FROM tdr_supplier_risks r WHERE r.status IN
                ('open','in_treatment','accepted') AND r.residual_score IS NOT NULL AND r.needs_reassessment=0
                AND NOT EXISTS (SELECT 1 FROM tdr_risk_reviews v WHERE v.risk_id=r.id) ORDER BY r.id LIMIT 4""")):
            who = person(risk["owner"])
            try:
                R.review_risk(ctx(who, risk["id"], {"note": notes[k % 2], "next_review_date":
                                                    R.review_limit(db, risk["risk_level"]).isoformat()}))
            except crud.Forbidden:                       # sahibin birim kapsamı dışındaysa koordinatör kaydeder
                R.review_risk(ctx(admin, risk["id"], {"note": notes[k % 2], "next_review_date":
                                                      R.review_limit(db, risk["risk_level"]).isoformat()}))
        tech = one(db, "SELECT * FROM tdr_risk_appetites WHERE category='technology' AND status='approved' AND active=1 "
                       "AND pending_json IS NULL")
        if tech and tech["appetite"] > 1:
            change = {"appetite": tech["appetite"] - 1,
                      "approval_reference": "Risk Komitesi 2026/12 toplantısı önerisi (sentetik)"}
            crud.update(db, R.APPETITES, tech["id"], change, admin)
            audit.log(db, admin, "UPDATE", R.APPETITES.name, tech["id"], {"öneri": change})
        action = one(db, """SELECT a.id, a.owner FROM tdr_risk_actions a JOIN tdr_supplier_risks r ON r.id=a.risk_id
            WHERE a.status='in_progress' AND r.status IN ('open','in_treatment') AND a.owner<>r.owner
            ORDER BY a.due_date, a.id LIMIT 1""") or one(db, """SELECT a.id, a.owner FROM tdr_risk_actions a
            JOIN tdr_supplier_risks r ON r.id=a.risk_id WHERE a.status='in_progress' AND r.status IN ('open','in_treatment')
            ORDER BY a.due_date, a.id LIMIT 1""")
        if action:
            done = {"status": "validation", "resolution": "Önlem uygulandı; tedarikçinin yazılı teyidi ve test raporu "
                                                          "faaliyet kaydına eklendi (sentetik)."}
            who = person(action["owner"])
            try:
                crud.update(db, R.ACTIONS, action["id"], done, who)
            except crud.Forbidden:                       # sahibin birim kapsamı dışındaysa koordinatör kaydeder
                who = admin
                crud.update(db, R.ACTIONS, action["id"], done, who)
            audit.log(db, who, "UPDATE", R.ACTIONS.name, action["id"], done)
        R.seal_report(ctx(admin, None, {"title": "Yönetim Kurulu risk raporu — 4. çeyrek (sentetik)",
                                        "note": "Risk Komitesi toplantısına sunulan tarihli rapor."}))

    def volume_assurance_k068(self):
        """K-068 (Bölüm 06 denetim ve güvence), uygulamanın kendi işlevleriyle:
        - Denetçi yetkinlik kayıtları (DNT-AN-09); yıllık planın hedefleri, program riskleri, onay notu ve program gözden
          geçirmesi (DNT-AN-03/07); CMDB kaydına bağlı uygulama türünde denetlenebilir birim (DNT-AN-04).
        - Çalışma kâğıtları kontrolün aynı denetimdeki test sonucuna bağlı (DNT-AN-12).
        - Katılmama yanıtı Yönetici kararında (DNT-AN-27); doğrulamadan gerekçeyle iade edilmiş DÖF, faaliyet türü ve
          etkinlik kontrol tarihi (DNT-AN-31/33).
        - Mühürlü denetim raporunun dağıtımı (DNT-AN-36); dahil etme gerekçeleri ve onaylı SoA sürümü (DNT-AN-38);
          kısıtlı bir kanıt gerekçeyle dış denetçiye açık (DNT-AN-22)."""
        from datetime import timedelta
        from types import SimpleNamespace
        from . import crud
        from .demo_platform import TAG, day, stamp
        from .modules import assurance as A, compliance as C, grc as G
        db = self.db
        admin = Principal("selin.aydin", "ADMIN", "session", "Selin Aydın")
        auditor = Principal("can.ozturk", "AUDITOR", "session", "Can Öztürk")

        def ctx(principal, record_id=None, body=None):
            return SimpleNamespace(db=db, principal=principal, params={"id": record_id}, body=body or {}, app=self.app,
                                   query={})
        std = {r["code"]: r["id"] for r in rows(db, "SELECT id, code FROM tdr_standards WHERE code IN "
                                                    "('ISO/IEC 27001', 'ISO/IEC 20000-1') ORDER BY id")}
        for username, std_code, level, qualification, until in (
                ("can.ozturk", "ISO/IEC 27001", "lead_auditor", "ISO/IEC 27001 Baş Denetçi eğitimi ve sınavı (sentetik)", 420),
                ("can.ozturk", "ISO/IEC 20000-1", "auditor", "ISO/IEC 20000-1 İç Denetçi eğitimi (sentetik)", 150),
                ("selin.aydin", None, "auditor", "Mesleki iç denetim sertifikası (sentetik)", 700)):
            if std_code and std_code not in std:
                continue
            crud.insert(db, A.COMPETENCES, {"username": username, "standard_id": std.get(std_code), "competence": level,
                                            "qualification": qualification, "valid_until": day(until), "notes": TAG}, admin)
        year = date.today().year
        current = one(db, "SELECT id FROM tdr_audit_plans WHERE year=? AND status='approved'", (year,))
        if current:
            db.execute("UPDATE tdr_audit_plans SET objectives=?, program_risks=?, approval_note=? WHERE id=?", (
                "Yüksek riskli süreçlerin ve kritik tedarikçilerin en az bir kez denetlenmesi; önceki yıl bulgularının "
                "kapanışının doğrulanması; ISO/IEC 27001 gözetim denetimine hazırlık.",
                "Tek baş denetçiye bağımlılık; dördüncü çeyrekte yıl sonu kapanışı nedeniyle denetlenenlere erişim güçlüğü.",
                "Denetim Komitesi toplantısında onaylandı (sentetik).", current["id"]))
            A.review_plan(ctx(auditor, current["id"], {"note": "Üçüncü çeyrek gözden geçirmesi: dört kalem tamamlandı, bir "
                                                               "kalem kapasite nedeniyle ertelendi; dış kaynak desteği "
                                                               "gelecek yıl planına alındı (sentetik)."}))
        draft = one(db, "SELECT id FROM tdr_audit_plans WHERE year=? AND status='draft'", (year + 1,))
        if draft:
            crud.update(db, A.PLANS, draft["id"], {
                "objectives": "Bulut hizmet sağlayıcılarının ve ödeme süreçlerinin denetimi; SoA'daki kısmi maddelerin "
                              "kapatılması.",
                "program_risks": "Yeni denetçi adayının yetkinlik kaydı henüz yok; ikinci yarıda kapasite açığı."}, auditor)
        if "id" in db.columns("tdr_cmdb_cis"):
            ci = one(db, "SELECT id, name FROM tdr_cmdb_cis WHERE ci_class IN ('business_app', 'application') ORDER BY "
                         "CASE business_criticality WHEN 'critical' THEN 0 WHEN 'high' THEN 1 ELSE 2 END, id LIMIT 1")
            if ci and not one(db, "SELECT id FROM tdr_audit_universe WHERE ci_id=?", (ci["id"],)):
                crud.insert(db, A.UNIVERSE, {"name": f"{ci['name']} uygulaması", "entity_type": "application",
                                             "ci_id": ci["id"], "inherent_rating": 4, "frequency_months": 12,
                                             "description": "Kritik iş uygulaması; CMDB kaydındaki riskler önceliğe "
                                                            "sayılır. " + TAG}, auditor)
        for w in rows(db, "SELECT id, audit_id, control_id, result FROM tdr_workpapers WHERE execution_id IS NULL AND "
                          "result IS NOT NULL AND control_id IS NOT NULL"):
            x = one(db, "SELECT id, status FROM tdr_executions WHERE audit_id=? AND control_id=? ORDER BY executed_at DESC, "
                        "id DESC LIMIT 1", (w["audit_id"], w["control_id"]))
            if x and x["status"] == w["result"]:
                db.execute("UPDATE tdr_workpapers SET execution_id=? WHERE id=?", (x["id"], w["id"]))
        for k, f in enumerate(rows(db, "SELECT id FROM tdr_findings WHERE response_status='disagreed' AND status IN "
                                       "('open','in_progress') AND escalation_status IS NULL ORDER BY id")):
            db.execute("UPDATE tdr_findings SET escalation_status='pending' WHERE id=?", (f["id"],))
            if k:
                A.decide_escalation(ctx(admin, f["id"], {"decision": "maintain", "note": "Müşteri onaylı istisna yazısı "
                                                                                         "kontrol kapsamını değiştirmiyor; "
                                                                                         "bulgu sürdürülür (sentetik)."}))
        for a in rows(db, "SELECT id, closed_at FROM tdr_grc_actions WHERE status='completed' AND effectiveness_due IS NULL "
                          "ORDER BY id LIMIT 4"):
            closed = date.fromisoformat(str(a["closed_at"] or day(-30))[:10])
            db.execute("UPDATE tdr_grc_actions SET effectiveness_due=? WHERE id=?",
                       ((closed + timedelta(days=90)).isoformat(), a["id"]))
        for a in rows(db, "SELECT id FROM tdr_grc_actions WHERE status='open' AND action_type='corrective' ORDER BY id LIMIT 2"):
            db.execute("UPDATE tdr_grc_actions SET action_type='correction' WHERE id=?", (a["id"],))
        returned = one(db, "SELECT id FROM tdr_grc_actions WHERE status='validation' AND COALESCE(owner, '')<>'can.ozturk' "
                           "ORDER BY id LIMIT 1")
        if returned:
            G.return_action(ctx(auditor, returned["id"], {"note": "Örneklemdeki üç kayıtta onay hâlâ eksik; yeni süreç "
                                                                   "adımı uygulanmamış görünüyor (sentetik)."}))
        report = one(db, """SELECT a.id FROM tdr_audits a WHERE a.status IN ('completed','closed') AND a.kind='internal'
            AND EXISTS (SELECT 1 FROM tdr_audit_report_versions v WHERE v.audit_id=a.id)
            AND NOT EXISTS (SELECT 1 FROM tdr_audit_report_distributions d WHERE d.audit_id=a.id)
            ORDER BY COALESCE(a.actual_end, a.planned_end) DESC, a.id DESC LIMIT 1""")
        if report:
            A.publish_report(ctx(auditor, report["id"], {"recipients": ["selin.aydin", "Denetim Komitesi"],
                                                          "note": "Denetim Komitesi toplantısı öncesi dağıtım (sentetik)."}))
        if "ISO/IEC 27001" in std:
            for code, text in (("A.5.19", "Kritik tedarikçilerden kaynaklanan bilgi güvenliği riskleri risk işleme planında "
                                          "yer alıyor."),
                               ("A.5.23", "Bulut hizmetleri kullanılıyor; KVKK ve sözleşme yükümlülükleri gerektiriyor."),
                               ("A.5.30", "İş sürekliliği gereksinimleri BİA ile belirlendi; BT hazırlığı zorunlu.")):
                db.execute("UPDATE tdr_clauses SET inclusion_justification=? WHERE standard_id=? AND code=? AND applicable=1 "
                           "AND inclusion_justification IS NULL", (text + " (sentetik)", std["ISO/IEC 27001"], code))
            if not one(db, "SELECT id FROM tdr_soa_versions WHERE standard_id=?", (std["ISO/IEC 27001"],)):
                C.approve_soa(ctx(admin, std["ISO/IEC 27001"], {"note": "Yönetim gözden geçirmesinde onaylandı; risk işleme "
                                                                         "planı ile uyumlu (sentetik)."}))
        evidence = one(db, """SELECT e.id FROM tdr_evidence e WHERE e.confidentiality='restricted' AND e.external_visible=0
            AND EXISTS (SELECT 1 FROM tdr_evidence_audits m WHERE m.evidence_id=e.id) ORDER BY e.id LIMIT 1""")
        if evidence:
            G.external_access(ctx(admin, evidence["id"], {"open": True, "reason": "Gözetim denetiminde dış denetçinin "
                                                                                 "incelemesi gerekiyor (sentetik)."}))


# K-050: ekip ve eski görünen ad metinlerinin kullanıcı karşılığı (iki ekip adı sağlık kontrolünü göstermek için kalır)

    def volume_k070_process_docs(self):
        """K-070 (Bölüm 08 süreç, doküman, CMDB), uygulamanın kendi kuralları ve işlevleriyle:
        - Süreçlerin dönemsel gözden geçirmesi (SDV-AN-05): geçmiş gözden geçirme notları; "Olay Yönetimi" ve "Kapasite
          Yönetimi" süreçlerinin gözden geçirme tarihi geçti (sahiplerinin İşlerim'i ve sağlık kontrolü).
        - Dış taraf türü ve firması (SDV-AN-07): müşteri, tedarikçi ve düzenleyici kurum uçları; düzenleyici bağlar kayıtlı
          düzenleyici firmaya bağlı. "Doküman / rapor" bağları form dokümanlarına bağlı (SDV-AN-08).
        - Dış kaynaklı doküman (SDV-AN-10): ISO/IEC 27001:2022 yayımlayan, sürüm ve yayım tarihiyle.
        - Akış süresi (SDV-AN-19): kontrolde bekleyen form hedef süreyi aştı; onaydaki prosedür süresi içinde.
        - Revizyon nedeni kaydı (SDV-AN-20): Değişiklik Yönetimi Prosedürü bir denetim bulgusu nedeniyle revize ediliyor.
        - İmha kararı (SDV-AN-21): saklama süresi dolan geçici form için imha önerisi ikinci yöneticinin kararını bekliyor.
        - Elle CMDB ilişkisi (SDV-AN-33): ServiceNow dışında izlenen bulut e-posta hizmeti elle CI ve elle ilişkiyle."""
        from types import SimpleNamespace
        from . import audit as audit_log, crud
        from .demo_platform import TAG, day, stamp
        from .schema import RESOURCES
        db, r = self.db, random.Random(20261209 + 70)
        manager = Principal("ayse.yilmaz", "SUPPLIER_MANAGER", "session", "Ayşe Yılmaz")
        admin = Principal("selin.aydin", "ADMIN", "session", "Selin Aydın")

        def ctx(principal, record_id=None, body=None):
            return SimpleNamespace(db=db, principal=principal, params={"id": record_id}, body=body or {}, app=self.app,
                                   query={})

        def process(name):
            row = one(db, "SELECT id, owner FROM tdr_processes WHERE name=? AND active=1 ORDER BY id LIMIT 1", (name,))
            return row

        # 1) süreç gözden geçirmesi: (sonraki tarih gün farkı, son gözden geçirme kaç gün önce, not)
        if not one(db, "SELECT id FROM tdr_process_reviews LIMIT 1"):
            reviews = {
                "Olay Yönetimi": (-12, 377, "Olay kayıt formu, öncelik matrisi ve eskalasyon süreleri gözden geçirildi; "
                                            "değişiklik gerekmedi."),
                "Kapasite Yönetimi": (-3, 368, "Kapasite eşikleri ve aylık rapor akışı doğru; izleme aracı değişikliği "
                                               "sonraki gözden geçirmede ele alınacak."),
                "Değişiklik Yönetimi": (95, 270, "CAB toplantı sıklığı, acil değişiklik adımı ve RFC şablonu güncel; "
                                                 "girdi / çıktılar haritayla uyumlu."),
                "Bilgi Güvenliği": (150, 215, "Süreç amacı, sahibi ve SOC'tan gelen girdiler doğru; Zafiyet Yönetimi alt "
                                              "süreci eklendi."),
                "Satış ve Sipariş Yönetimi": (40, 325, "Teklif ve sözleşme akışı doğru; müşteri talep kanalı olarak portal "
                                                       "eklendi."),
                "Kurumsal Risk Yönetimi": (200, 165, "ISO 31000 çerçevesi, iştah beyanı ve KRİ girdileri güncel."),
            }
            for name, (next_in, ago, note) in reviews.items():
                row = process(name)
                if not row or not row["owner"] or not one(db, "SELECT id FROM users WHERE username=?", (row["owner"],)):
                    continue
                previous = day(-ago + 3)
                db.execute("INSERT INTO tdr_process_reviews (process_id, reviewed_by, reviewed_at, note, previous_review_date, "
                           "next_review_date) VALUES (?,?,?,?,?,?)", (row["id"], row["owner"], stamp(ago), note, previous,
                                                                      day(next_in)))
                db.execute("UPDATE tdr_processes SET review_date=?, last_reviewed_at=?, last_reviewed_by=? WHERE id=?",
                           (day(next_in), stamp(ago), row["owner"], row["id"]))
            for row in rows(db, "SELECT id FROM tdr_processes WHERE active=1 AND last_reviewed_at IS NULL ORDER BY id"):
                db.execute("UPDATE tdr_processes SET review_date=? WHERE id=?", (day(r.randint(30, 330)), row["id"]))

        # 2) dış taraf türü ve firması; bağın dokümanı
        flows = RESOURCES["process_flows"]
        kinds = {"Müşteri": "customer", "Tedarikçi": "supplier", "Düzenleyici kurum (BDDK, TCMB)": "regulator"}
        for side in ("source", "target"):
            for party, kind in kinds.items():
                db.execute(f"UPDATE tdr_process_flows SET {side}_party_kind=? WHERE {side}_party=? AND {side}_id IS NULL "
                           f"AND {side}_party_kind IS NULL", (kind, party))
        regulator = one(db, """SELECT s.id, s.name FROM tdr_suppliers s JOIN tdr_firm_relations f ON f.supplier_id=s.id
            WHERE f.relation='regulator' AND f.status='active' ORDER BY s.id LIMIT 1""")
        if regulator:
            for name, side in (("Mevzuat değişiklikleri ve düzenleyici talepler", "source"), ("Düzenleyici raporlama", "target")):
                flow = one(db, f"SELECT id, {side}_firm_id AS firm FROM tdr_process_flows WHERE name=? AND {side}_id IS NULL",
                           (name,))
                if flow and not flow["firm"]:
                    change = {f"{side}_firm_id": regulator["id"], f"{side}_party_kind": "regulator",
                              f"{side}_party": regulator["name"]}
                    crud.update(db, flows, flow["id"], change, admin)
                    audit_log.log(db, admin, "UPDATE", flows.name, flow["id"], change)
        if self.enabled("documents"):
            for name, title in (("Olay sonrası rapor", "Olay Sonrası Değerlendirme Formu"),
                                ("Erişim gözden geçirme sonuçları", "Erişim Gözden Geçirme Formu")):
                flow = one(db, "SELECT id, document_id FROM tdr_process_flows WHERE name=?", (name,))
                doc = one(db, "SELECT id FROM tdr_documents WHERE title=? AND status NOT IN "
                              "('archived','obsolete','retired','disposed')", (title,))
                if flow and doc and not flow["document_id"]:
                    crud.update(db, flows, flow["id"], {"document_id": doc["id"]}, admin)
                    audit_log.log(db, admin, "UPDATE", flows.name, flow["id"], {"document_id": doc["id"]})

        if self.enabled("documents"):
            from .modules import documents as D
            # 3) dış kaynaklı doküman
            title = "ISO/IEC 27001:2022 Bilgi Güvenliği Yönetim Sistemleri — Şartlar"
            security = process("Bilgi Güvenliği")
            if not one(db, "SELECT id FROM tdr_documents WHERE title=?", (title,)):
                doc_id = self.add("documents", {
                    "title": title, "category": "standard", "external": 1, "issuer": "ISO / TSE", "source_version": "2022",
                    "source_date": "2022-10-25", "process_id": security["id"] if security else None,
                    "owner": "okan.yildiz", "approver": "selin.aydin", "confidentiality": "internal",
                    "review_period_months": 36,
                    "description": "Dış kaynaklı doküman: kurum içinde değiştirilmez, yeni sürüm yayımlanınca yeni revizyon "
                                   "olarak alınır. " + TAG}, created_days_ago=100)
                self._publish(doc_id, [("Kurum kütüphanesine alındı (ISO/IEC 27001:2022)", "okan.yildiz", "selin.aydin", 90)], 36)
            # 4) akış süresi: kontrolde bekleyen form hedefi aştı, onaydaki prosedür süresi içinde
            for doc_title, status, ago in (("Olay Sonrası Değerlendirme Formu", "in_check", 8), ("Yama Yönetimi Prosedürü", "in_review", 2)):
                db.execute("UPDATE tdr_documents SET flow_since=? WHERE title=? AND status=? AND flow_since IS NULL",
                           (stamp(ago, 9), doc_title, status))
            # 5) revizyon nedeni kaydı: denetim bulgusu
            if "id" in db.columns("tdr_findings"):
                finding = one(db, "SELECT id FROM tdr_findings WHERE title LIKE ? ORDER BY id LIMIT 1",
                              ("Değişiklikte uygulama öncesi onay%",))
                if finding:
                    db.execute("UPDATE tdr_documents SET revision_ref_type='findings', revision_ref_id=? WHERE title=? AND "
                               "status='draft' AND revision_reason='audit_finding' AND revision_ref_id IS NULL",
                               (finding["id"], "Değişiklik Yönetimi Prosedürü"))
            # 6) saklama süresi dolan geçici form: imha önerisi ikinci yöneticinin kararını bekliyor
            temp = one(db, "SELECT * FROM tdr_documents WHERE title=? AND status='archived'",
                       ("Yıl Sonu Kampanyası Duyuru Formu (geçici)",))
            if temp and not temp["disposal_action"] and D._disposal_due(temp):
                D.transition(ctx(manager, temp["id"], {"action": "propose_disposal", "decision": "dispose",
                                                       "note": "Kampanya dönemi bitti; doldurulmuş form tutulmuyor, saklama "
                                                               "yükümlülüğü yok."}))

        if self.enabled("cmdb"):
            from .modules import cmdb as C
            # 7) ServiceNow dışında izlenen bulut hizmeti: elle CI ve elle ilişki
            name = "Bulut E-posta Hizmeti (SaaS)"
            itsm = one(db, "SELECT id FROM tdr_cmdb_cis WHERE name=? AND stale=0 ORDER BY id LIMIT 1", ("ITSM Platformu",))
            if itsm and not one(db, "SELECT id FROM tdr_cmdb_cis WHERE name=?", (name,)):
                company = one(db, "SELECT company_id FROM tdr_cmdb_cis WHERE id=?", (itsm["id"],))["company_id"]
                ci_id = crud.insert(db, C.CIS, {
                    "name": name, "ci_class": "business_app", "environment": "production", "business_criticality": "high",
                    "operational_status": "operational", "company_id": company, "owner": "Okan Yıldız",
                    "vendor": "Örnek Bulut Hizmetleri", "description": "ServiceNow CMDB'de izlenmeyen SaaS hizmeti; kayıt "
                                                                      "elle tutulur. " + TAG}, admin)
                audit_log.log(db, admin, "CREATE", C.CIS.name, ci_id, {"name": name})
                relation = {"parent_id": itsm["id"], "child_id": ci_id, "rel_type": "Depends on::Used by",
                            "note": "Bildirim e-postaları bu hizmet üzerinden gönderilir (uygulama ekibinin beyanı)."}
                rel_id = crud.insert(db, C.RELATIONS, relation, admin)
                audit_log.log(db, admin, "CREATE", C.RELATIONS.name, rel_id, relation)

    def volume_compliance_k067(self):
        """K-067 (Bölüm 05 [Eksik]) uygulamanın kendi işlevleriyle:
        - Uyum göstergesinin aylık görüntüsü: bu ay uygulamanın hesabıyla, önceki 11 ay sentetik iyileşme eğrisi (KNT-AN-43).
        - Denetçi testi: dönem aralığındaki popülasyondan rastgele örneklem ve ayrı tasarım değerlendirmesi; bir kontrolde
          tasarım yetersiz bulunur ve bulgu açılır (KNT-AN-08, KNT-AN-18).
        - Yönetici hatalı onaylanmış bir icrayı gerekçeyle yeniden açar; ilk icra geçmişte kalır (KNT-AN-16).
        - Uyum Sorumlusu bir yükümlülüğün değişiklik incelemesini sonuçlandırır, diğeri incelemede kalır (KNT-AN-24).
        - Süresi dolan istisnalarda kapanış teyidi istenir ve olaya bağlı kontrol görevi açılır; biri teyit edilir
          (KNT-AN-29).
        - Erişim gözden geçirme kalemleri platform kullanıcısıyla eşleşir; uygulandı işaretinde not ve işaretleyen
          kayıtlıdır (KNT-AN-35, KNT-AN-36)."""
        from types import SimpleNamespace
        from .demo_platform import TAG, day, stamp
        from .modules import access_reviews as AR, compliance as C, control_tasks as T, grc as G
        db = self.db
        admin = Principal("selin.aydin", "ADMIN", "session", "Selin Aydın")
        auditor = Principal("can.ozturk", "AUDITOR", "session", "Can Öztürk")
        second_line = Principal("nur.celik", "COMPLIANCE", "session", "Nur Çelik")
        system = Principal("system", "ADMIN", "system", "Demo")
        rnd = random.Random(67)

        def ctx(principal, record_id, body=None):
            return SimpleNamespace(db=db, principal=principal, params={"id": record_id}, body=body or {}, app=self.app,
                                   query={})
        # 1) aylık gösterge görüntüleri
        G.snapshot_compliance(db, system)
        now = one(db, "SELECT period, metrics_json FROM tdr_compliance_snapshots WHERE scope='all' ORDER BY period DESC "
                      "LIMIT 1")
        if now:
            base = json.loads(now["metrics_json"])
            year, month = int(now["period"][:4]), int(now["period"][5:7])
            for back in range(1, 12):
                m = month - back
                period = f"{year + (m - 1) // 12:04d}-{(m - 1) % 12 + 1:02d}"
                drift = back * rnd.choice((1.2, 1.6, 2.0))
                metrics = dict(base, demo=TAG)
                for key in ("completion_pct", "pass_pct", "task_on_time_pct"):
                    if base.get(key) is not None:
                        metrics[key] = round(max(0.0, base[key] - drift), 1)
                for key in ("findings_open", "findings_overdue", "actions_overdue", "overdue_tests", "task_overdue"):
                    if base.get(key) is not None:
                        metrics[key] = int(base[key] + round(back * rnd.choice((0.4, 0.6, 0.8))))
                db.execute("INSERT INTO tdr_compliance_snapshots (period, scope, standard_id, metrics_json, created_at) "
                           "VALUES (?,?,?,?,?) ON CONFLICT DO NOTHING",
                           (period, "all", None, json.dumps(metrics), f"{period}-01T06:15:00+00:00"))
        # 2) örneklemli denetçi testi ve tasarım değerlendirmesi
        start, end = day(-365), day(0)
        sampled_done = False
        for k in rows(db, """SELECT c.* FROM tdr_controls c WHERE c.active=1 AND c.execution_mode='manual' AND
                (SELECT COUNT(*) FROM tdr_control_tasks t WHERE t.control_id=c.id AND t.status='completed') >= 3
                ORDER BY c.code LIMIT 6"""):
            population = T.population_rows(db, k["id"], start, end)
            if len(population) < 3:
                continue
            size = max(1, T.suggested_sample(db, k, len(population)))
            chosen = sorted(t["id"] for t in rnd.sample(population, min(size, len(population))))
            if not sampled_done:
                G.record_execution(db, auditor, {
                    "control_id": k["id"], "status": "pass", "design_result": "effective", "executed_at": stamp(2),
                    "details": f"{len(population)} icralık popülasyondan {len(chosen)} icra rastgele seçildi; icra "
                               "notları ve kanıtlar beklenen sonuçla karşılaştırıldı, istisna yok. " + TAG,
                    "task_ids": chosen, "sampling": {"from": start, "to": end, "method": "random"}})
                sampled_done = True
                continue
            G.record_execution(db, auditor, {
                "control_id": k["id"], "status": "pass", "design_result": "deficient", "executed_at": stamp(1),
                "severity": "medium",
                "details": "İşleyiş testi başarılı; ancak kontrol yalnızca yeni hesapları kapsıyor, rol değişikliklerini "
                           "kapsamıyor: tasarım riski tam karşılamıyor. " + TAG,
                "task_ids": chosen[:1], "sampling": {"from": start, "to": end, "method": "judgmental"}})
            break
        # 3) hatalı onaylanmış icranın yeniden açılması
        task = one(db, """SELECT t.id FROM tdr_control_tasks t WHERE t.status='completed' AND t.reviewer IS NOT NULL
            AND t.reviewed_by IS NOT NULL AND t.finding_id IS NULL AND NOT EXISTS (SELECT 1 FROM
            tdr_control_task_reopenings r WHERE r.task_id=t.id) ORDER BY t.performed_at DESC, t.id DESC LIMIT 1""")
        if task:
            T.reopen(ctx(admin, task["id"], {"reason": "Onaylanan icrada önceki dönemin listesi kullanılmış; doğru "
                                                      "dönemin listesiyle yeniden yapılmalı (sentetik).",
                                             "due_date": day(5)}))
        # 4) mevzuat değişikliği incelemesi: biri sonuçlandı, biri sürüyor
        obligations = rows(db, """SELECT o.id FROM tdr_obligations o WHERE o.status='active' AND o.applicability='applicable'
            AND EXISTS (SELECT 1 FROM tdr_obligation_controls m WHERE m.obligation_id=o.id) ORDER BY o.code LIMIT 2""")
        for n, o in enumerate(obligations):
            C.change_review(ctx(second_line, o["id"], {"note": "Düzenleyici yeni rehber yayımladı: saklama süresi ve "
                                                               "raporlama sıklığı değişiyor (sentetik)."}))
            if n == 0:
                linked = rows(db, "SELECT control_id FROM tdr_obligation_controls WHERE obligation_id=? ORDER BY control_id "
                                  "LIMIT 1", (o["id"],))
                C.complete_review(ctx(second_line, o["id"], {
                    "applicability": "applicable", "effective_date": day(45), "review_date": day(365),
                    "note": "Değişiklik kurumu etkiliyor; ilgili kontrolün adımları ve saklama süresi güncellenecek "
                            "(sentetik).", "control_ids": [r["control_id"] for r in linked]}))
        # 5) süresi dolan istisnalar: kapanış teyidi ve olaya bağlı kontrol görevi. Görev üreten manuel bir kontrolde
        #    geçiş süresince onaylanmış iki istisnanın süresi dolmuştur; günlük iş onları "Süresi doldu" yapar.
        from . import crud
        subject = one(db, """SELECT id FROM tdr_controls WHERE active=1 AND execution_mode='manual' AND task_trigger<>'none'
            AND COALESCE(performer, owner) IS NOT NULL ORDER BY id LIMIT 1""")
        requester = Principal("okan.yildiz", "SUPPLIER_MANAGER", "system", "Okan Yıldız")
        for title, begun, ended in (
                ("Yedekleme sunucusunda eski işletim sistemi sürümünün geçiş süresince kullanılması", 100, 12),
                ("Muhasebe uygulamasında paylaşılan hizmet hesabının geçiş süresince kullanılması", 80, 5)):
            if not subject or one(db, "SELECT id FROM tdr_policy_exceptions WHERE title=?", (title,)):
                continue
            eid = crud.insert(db, C.EXCEPTIONS, {
                "title": title, "subject_type": "control", "control_id": subject["id"], "scope": "Tek sistem (geçiş süresince)",
                "justification": "Geçiş projesi tamamlanana kadar gereksinim uygulanamadı. " + TAG,
                "compensating_controls": "Erişim yalnızca ayrıcalıklı erişim aracından; oturumlar haftalık gözden geçirildi.",
                "risk_level": "low", "risk_link": "none", "owner": "okan.yildiz", "start_date": day(-begun),
                "end_date": day(-ended)}, requester)
            db.execute("UPDATE tdr_policy_exceptions SET status='approved', approver=?, decided_at=?, decision_note=?, "
                       "created_at=? WHERE id=?", (admin.username, stamp(begun), "Geçiş süresince onaylandı (sentetik).",
                                                   stamp(begun + 2), eid))
        C.expire_exceptions(db)
        expired = rows(db, "SELECT * FROM tdr_policy_exceptions WHERE status='expired' AND closure_confirmed_at IS NULL "
                           "ORDER BY id")
        for ex in expired:
            C._expiry_followup(db, ex)
        confirm = next((ex for ex in expired if not C.open_renewal(db, ex["id"])), None)
        if confirm and len(expired) > 1:
            C.confirm_closure(ctx(admin, confirm["id"], {"note": "Gereksinim yeniden uygulanıyor: telafi edici kontrol "
                                                                 "kaldırıldı, ana kontrol icra edildi (sentetik)."}))
        # 6) erişim gözden geçirme: hesap–kullanıcı eşleşmesi ve uygulama notu
        for item in rows(db, "SELECT id, account, person FROM tdr_access_review_items WHERE matched_user IS NULL"):
            who = AR.matched_user(db, item["account"], item["person"])
            if who:
                db.execute("UPDATE tdr_access_review_items SET matched_user=? WHERE id=?", (who, item["id"]))
        for k, item in enumerate(rows(db, "SELECT id, decided_by FROM tdr_access_review_items WHERE remediated=1 AND "
                                          "remediation_note IS NULL ORDER BY id")):
            by = "nur.celik" if item["decided_by"] != "nur.celik" else "selin.aydin"
            db.execute("UPDATE tdr_access_review_items SET remediated_by=?, remediation_note=? WHERE id=?",
                       (by, f"Hedef sistemde hesap kapatıldı / rol daraltıldı; talep REQ-{4100 + k} (sentetik).",
                        item["id"]))


# K-050: ekip ve eski görünen ad metinlerinin kullanıcı karşılığı (iki ekip adı sağlık kontrolünü göstermek için kalır)
PEOPLE_REMAP = {
    "Altyapı Planlama": "mehmet.kaya", "Altyapı ve CMDB": "mehmet.kaya", "BT Varlık": "mehmet.kaya",
    "Değişiklik Yönetimi": "kerem.aksoy", "Operasyon Merkezi": "kerem.aksoy", "Servis Masası": "kerem.aksoy",
    "Servis Yönetimi": "kerem.aksoy", "Hizmet Tasarım": "deniz.koc", "Uygulama Operasyon": "deniz.koc",
    "Yazılım Güvence": "deniz.koc", "IAM Ekibi": "okan.yildiz", "SOC": "okan.yildiz", "Zafiyet Yönetimi": "okan.yildiz",
    "Bilgi Güvenliği": "okan.yildiz", "Satın Alma": "ayse.yilmaz", "Tedarik Yönetimi": "ayse.yilmaz",
    "Ticari Operasyon": "ayse.yilmaz", "Süreklilik Ekibi": "zeynep.demir", "GRC Kontrol Otomasyonu": "mehmet.kaya",
    "BT Yönetişim / İç Denetim": "selin.aydin",
}
# Kurumsal hesabı sonradan açılan birim yöneticileri (birimleri ve kayıtları demo verisinde görünen adla duruyordu)
NEW_PEOPLE = (("ayla.cetin", "Ayla Çetin", "UNIT_USER", "Finans"), ("nazli.er", "Nazlı Er", "UNIT_USER", "İnsan Kaynakları"),
              ("emre.tan", "Emre Tan", "UNIT_USER", "Hukuk ve Uyum"))


VOLUME_SECTIONS = (("volume_audits", "grc"), ("volume_compliance", "grc"), ("volume_risk_events", "risks"),
                   ("volume_privacy", "datagov"), ("volume_continuity", "continuity"), ("volume_surveys", "surveys"),
                   ("volume_firms", "core"), ("volume_segregation", "grc"), ("volume_integrity", "grc"),
                   ("volume_operations", "core"), ("volume_people", "core"), ("volume_access_apply", "core"),
                   ("volume_supplier_lifecycle", "core"), ("volume_sla_corrections", "performance"),
                   ("volume_survey_lifecycle", "surveys"), ("volume_risk_assurance", "risks"),
                   ("volume_second_line", "grc"), ("volume_audit_closure", "grc"), ("volume_bcm_controls", "continuity"),
                   ("volume_doc_cmdb_controls", "core"), ("volume_datagov_controls", "datagov"),
                   ("volume_privacy_controls", "datagov"), ("volume_conflict_fixes", "risks"),
                   ("volume_conflict_continuity", "continuity"), ("volume_conflict_privacy", "datagov"),
                   ("volume_health_history", "insights"), ("volume_risk_governance", "risks"),
                   ("volume_bcm_k069", "continuity"), ("volume_k070_process_docs", "core"),
                   ("volume_compliance_k067", "grc"),
                   ("volume_assurance_k068", "grc"))
