"""Veri yönetişimi Faz 6 — yapay zekâ sistemleri envanteri ve AB Yapay Zekâ Tüzüğü risk sınıflandırması (K-034).
`datagov` modülünün parçasıdır.

- Envanter: kurumun geliştirdiği, satın aldığı veya hizmet olarak kullandığı her yapay zekâ sistemi; amaç, rol (sağlayıcı /
  kullanıcı), tedarikçi, model türü, genel amaçlı modele dayanma, yaşam döngüsü, sahip, süreç, birim, CMDB öğesi.
- Veri bağlantısı: eğitim, girdi, çıktı ve referans verisi katalogdaki veri varlıklarına bağlanır; bağlı tabloda kişisel
  veri varsa sistem kişisel veri işliyor sayılır (işaretsizse açık olarak gösterilir). Soy kütüğü etki analizi değişen
  tablonun yapay zekâ sistemlerini de listeler.
- Risk sınıfı sihirbazla belirlenir (Tüzük (AB) 2024/1689): md. 5 yasaklı uygulamalar → md. 6(1) ve Ek I ürün güvenliği
  bileşeni → Ek III yüksek riskli alanlar ve md. 6(3) istisnası (profil çıkarmada istisna yok) → md. 50 şeffaflık
  yükümlülükleri → asgari risk. Sonuç, dayanak maddeler ve role göre yükümlülük listesi kayda yazılır; sınıf elle
  girilmez. Sınıflandırma hukuki görüş değildir; tüzüğün yayımlanmış metnine dayanan ön değerlendirmedir.
- Açıklar kural olarak hesaplanır (sınıflandırılmamış, yasaklı ve kullanımda, insan gözetimsiz yüksek risk veya otomatik
  karar, şeffaflık bildirimi yok, kişisel veri işliyor ama işleme envanterinde yok, VKED yok, kayıtların saklama süresi
  6 ayın altında, değerlendirme eski). Sağlık kontrolü ve İşlerim bu açıkları kullanır.
- ISO/IEC 42001 eşlemesi lisanslı metin gerektirir; kurum metni standart kütüphanesine aktarınca maddeler kontrollere
  eşlenir (bu modül metni içermez).
"""
import io
import json
from datetime import date, timedelta

from .. import audit, auth as authz, crud
from ..db import one, rows, utcnow
from ..files import SafeCsv
from ..http import API, Raw
from ..labels import CHOICES
from ..schema import RESOURCES, Resource, fk
from .core import policy
from .datagov import M, _qualified

RISK_CLASSES = ("prohibited", "high", "limited", "minimal", "unassessed")
USAGES = ("training", "fine_tuning", "input", "output", "reference")

SYSTEMS = Resource("ai_systems", "Yapay Zekâ Sistemleri", {
    "code": "TEXT UNIQUE", "name": "TEXT NOT NULL", "purpose": "TEXT NOT NULL", "description": "TEXT",
    "role": "TEXT NOT NULL DEFAULT 'deployer'", "source_type": "TEXT NOT NULL DEFAULT 'vendor'",
    "supplier_id": fk("suppliers", False), "model_type": "TEXT", "gpai_based": "INTEGER NOT NULL DEFAULT 0",
    "deployment": "TEXT", "lifecycle": "TEXT NOT NULL DEFAULT 'idea'", "owner": "TEXT", "technical_owner": "TEXT",
    "process_id": fk("processes", False), "org_unit_id": fk("org_units", False), "ci_id": fk("cmdb_cis", False),
    "affected_persons": "TEXT", "risk_class": "TEXT NOT NULL DEFAULT 'unassessed'", "risk_basis": "TEXT",
    "classification_json": "TEXT", "classified_by": "TEXT", "classified_at": "TIMESTAMP",
    "classification_status": "TEXT", "classification_reviewer": "TEXT", "classification_reviewed_at": "TIMESTAMP",
    "classification_note": "TEXT", "reclassify_reason": "TEXT",
    "uses_personal_data": "INTEGER NOT NULL DEFAULT 0", "uses_special_data": "INTEGER NOT NULL DEFAULT 0",
    "automated_decision": "INTEGER NOT NULL DEFAULT 0", "human_oversight": "TEXT",
    "transparency_notice": "INTEGER NOT NULL DEFAULT 0", "log_retention_months": "INTEGER",
    "activity_id": fk("processing_activities", False), "dpia_id": fk("dpias", False), "fria_done_on": "DATE",
    "last_evaluated_on": "DATE", "evaluation_summary": "TEXT", "monitoring": "TEXT", "review_date": "DATE",
    "created_by": "TEXT", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="YZS", write="write", search=("code", "name", "purpose"),
    readonly=("risk_class", "risk_basis", "classification_json", "classified_by", "classified_at", "classification_status",
              "classification_reviewer", "classification_reviewed_at", "classification_note", "reclassify_reason", "created_by"),
    enums={"role": ("provider", "deployer", "provider_deployer", "importer", "distributor"),
           "source_type": ("in_house", "vendor", "open_source"),
           "model_type": ("classical_ml", "deep_learning", "llm", "computer_vision", "speech", "recommendation", "rules", "other"),
           "deployment": ("saas", "cloud", "on_prem", "hybrid", "edge"),
           "lifecycle": ("idea", "development", "pilot", "production", "retired"), "risk_class": RISK_CLASSES,
           "classification_status": ("pending", "approved", "returned")})
CLASSIFICATIONS = Resource("ai_classifications", "Yapay zekâ sınıflandırma geçmişi", {
    "ai_system_id": fk("ai_systems"), "event": "TEXT NOT NULL", "risk_class": "TEXT NOT NULL", "answers_json": "TEXT",
    "actor": "TEXT NOT NULL", "note": "TEXT", "created_at": "TIMESTAMP NOT NULL"},
    module=M, write="admin", api=("list", "get"), search=(), immutable=True,
    enums={"event": ("classified", "submitted", "approved", "returned"), "risk_class": RISK_CLASSES})
SYSTEM_TABLES = Resource("ai_system_tables", "Yapay zekâ sisteminin veri varlıkları", {
    "ai_system_id": fk("ai_systems"), "table_id": fk("data_tables"), "usage": "TEXT NOT NULL DEFAULT 'input'", "note": "TEXT",
    "created_by": "TEXT", "created_at": "TIMESTAMP NOT NULL"},
    module=M, unique=(("ai_system_id", "table_id"),), api=(), search=(), enums={"usage": USAGES})


# ------------------------------------------------------------------ sınıflandırma (Tüzük (AB) 2024/1689)

PROHIBITED = {   # md. 5(1)
    "manipulation": ("a", "Bilinçaltı, kasıtlı manipülatif veya aldatıcı tekniklerle kişinin davranışını önemli ölçüde bozarak zarar vermesi muhtemel karar aldırmak"),
    "vulnerability": ("b", "Yaş, engellilik veya sosyal/ekonomik durumdan kaynaklanan kırılganlıkları istismar ederek davranışı bozmak"),
    "social_scoring": ("c", "Kişileri sosyal davranış veya kişisel özelliklere göre puanlayıp ilgisiz bağlamda ya da orantısız olumsuz muamele (sosyal puanlama)"),
    "crime_prediction": ("d", "Yalnızca profil çıkarma veya kişilik özelliklerine dayanarak kişinin suç işleme riskini tahmin etmek"),
    "face_scraping": ("e", "İnternetten veya kamera kayıtlarından hedefsiz yüz görüntüsü toplayarak yüz tanıma veritabanı oluşturmak"),
    "emotion_workplace": ("f", "İş yerinde veya eğitim kurumunda duygu tanıma (tıbbi veya güvenlik amacı hariç)"),
    "biometric_categorisation": ("g", "Biyometrik veriden ırk, siyasi görüş, sendika üyeliği, din, cinsel yaşam veya yönelim çıkaran sınıflandırma"),
    "realtime_biometric": ("h", "Kamuya açık alanda kolluk amacıyla gerçek zamanlı uzaktan biyometrik tanımlama"),
}
ANNEX_III = {   # Ek III
    "biometrics": ("1", "Biyometri: uzaktan biyometrik tanımlama, hassas özelliklere göre biyometrik sınıflandırma, duygu tanıma"),
    "critical_infrastructure": ("2", "Kritik altyapı (dijital altyapı, trafik, su, gaz, ısınma, elektrik) yönetimi ve işletiminde güvenlik bileşeni"),
    "education": ("3", "Eğitim: kabul ve yerleştirme, öğrenme çıktısını değerlendirme, sınavda kopya izleme"),
    "employment": ("4", "İstihdam: işe alım ve aday eleme, terfi, iş akdinin sona ermesi, görev dağıtımı, performans ve davranış izleme"),
    "public_benefits": ("5(a)", "Kamu yardım ve hizmetlerine uygunluğun değerlendirilmesi, verilmesi veya geri alınması"),
    "credit": ("5(b)", "Kişilerin kredi değerliliğinin veya kredi puanının belirlenmesi (dolandırıcılık tespiti hariç)"),
    "insurance": ("5(c)", "Hayat ve sağlık sigortasında risk değerlendirmesi ve fiyatlama"),
    "emergency": ("5(d)", "Acil çağrıların değerlendirilmesi, acil müdahale birimlerinin yönlendirilmesi ve önceliklendirilmesi, acil hasta triyajı"),
    "law_enforcement": ("6", "Kolluk: mağduriyet riski, delil güvenilirliği, suç veya tekrar suç riski, profil çıkarma"),
    "migration": ("7", "Göç, iltica ve sınır kontrolü: risk değerlendirmesi, başvuru inceleme, kişi tespiti"),
    "justice": ("8", "Yargı ve demokratik süreçler: hukuki araştırma ve yorumda yargıya destek, seçim veya oy davranışını etkileme"),
}
DEROGATIONS = {   # md. 6(3)
    "narrow_procedural": "Dar kapsamlı usule ilişkin bir görevi yerine getiriyor",
    "improve_human": "Önceden tamamlanmış bir insan faaliyetinin sonucunu iyileştiriyor",
    "pattern_detection": "Karar örüntülerini veya sapmaları tespit ediyor; uygun insan incelemesi olmadan insan değerlendirmesinin yerini almıyor",
    "preparatory": "Ek III'teki bir değerlendirme için hazırlık görevi görüyor",
}
TRANSPARENCY = {   # md. 50
    "interacts": ("50(1)", "Kişilerle doğrudan etkileşime giriyor (sohbet botu, sesli asistan)"),
    "synthetic": ("50(2)", "Sentetik ses, görüntü, video veya metin üretiyor"),
    "emotion": ("50(3)", "Duygu tanıma veya biyometrik sınıflandırma yapıyor (yasaklı olmayan bağlamda)"),
    "deepfake": ("50(4)", "Gerçek kişi, nesne veya olaya benzeyen derin sahte (deepfake) içerik üretiyor"),
    "public_text": ("50(4)", "Kamuoyunu ilgilendiren konularda yayımlanan metin üretiyor (insan editör denetimi yoksa)"),
}
OBLIGATIONS = {
    "all": [("md. 4", "Yapay zekâ okuryazarlığı: sistemi işleten ve kullanan personelin yeterli bilgi ve beceriye sahip olmasını sağlayın.")],
    "prohibited": [("md. 5", "Yasaklı uygulama: sistem piyasaya arz edilemez, hizmete sunulamaz ve kullanılamaz; kullanımı durdurun.")],
    "high_provider": [
        ("md. 9", "Yaşam döngüsü boyunca risk yönetim sistemi kurun ve belgeleyin."),
        ("md. 10", "Eğitim, doğrulama ve test verisinde veri yönetişimi: temsil, hata ve yanlılık incelemesi."),
        ("md. 11", "Teknik dokümantasyonu (Ek IV) piyasaya arzdan önce hazırlayın ve güncel tutun."),
        ("md. 12", "Olayların otomatik kaydını (log) sağlayın."),
        ("md. 13", "Kullanıcıya şeffaflık ve kullanım talimatı verin."),
        ("md. 14", "Etkili insan gözetimini tasarımda sağlayın."),
        ("md. 15", "Doğruluk, sağlamlık ve siber güvenlik düzeyini belirleyin ve beyan edin."),
        ("md. 17", "Kalite yönetim sistemi kurun."),
        ("md. 43", "Uygunluk değerlendirmesini yapın; AB uygunluk beyanı (md. 47) ve CE işareti (md. 48)."),
        ("md. 49", "Sistemi AB veritabanına kaydedin."),
        ("md. 72", "Piyasaya arz sonrası izleme planı işletin."),
        ("md. 73", "Ciddi olayları piyasa gözetim otoritesine bildirin."),
    ],
    "high_deployer": [
        ("md. 26(1)", "Sistemi sağlayıcının kullanım talimatına uygun kullanın; teknik ve organizasyonel tedbirleri alın."),
        ("md. 26(2)", "İnsan gözetimini yetkin, eğitimli ve yetkili kişilere atayın."),
        ("md. 26(4)", "Kontrolünüzdeki girdi verisinin amaca uygun ve yeterince temsil edici olmasını sağlayın."),
        ("md. 26(5)", "Çalışmayı izleyin; risk veya ciddi olayda sağlayıcıyı ve otoriteyi bilgilendirin, kullanımı askıya alın."),
        ("md. 26(6)", "Otomatik üretilen kayıtları en az 6 ay saklayın."),
        ("md. 26(7)", "İş yerinde kullanmadan önce çalışanları ve temsilcilerini bilgilendirin."),
        ("md. 26(11)", "Hakkında karar verilen kişileri yüksek riskli sistem kullanıldığı konusunda bilgilendirin."),
        ("md. 86", "Kişinin, karara ilişkin açıklama isteme hakkını karşılayacak süreci kurun."),
    ],
    "fria": [("md. 27", "Kullanıma başlamadan önce temel haklara etki değerlendirmesi (FRIA) yapın ve sonucu otoriteye bildirin.")],
    # KVY-AN-39 (K-072): ithalatçı ve dağıtıcının yüksek riskli sistemdeki kendi yükümlülükleri; FRIA (md. 27) yalnızca kullanıcıya düşer
    "high_importer": [
        ("md. 23(1)", "Piyasaya arzdan önce sağlayıcının uygunluk değerlendirmesini (md. 43), teknik dokümantasyonu (Ek IV), CE "
                      "işaretini, AB uygunluk beyanını ve kullanım talimatını; AB dışındaki sağlayıcının yetkili temsilci atadığını "
                      "doğrulayın."),
        ("md. 23(2)", "Sistemin Tüzüğe uymadığından veya belgelerin sahte olduğundan şüpheleniyorsanız uygun hâle gelene kadar piyasaya "
                      "arz etmeyin; risk varsa sağlayıcıyı, yetkili temsilciyi ve piyasa gözetim otoritesini bilgilendirin."),
        ("md. 23(3)", "Adınızı, ticari unvanınızı ve iletişim adresinizi sistemin ambalajında veya belgelerinde belirtin."),
        ("md. 23(4)", "Sorumluluğunuzdaki depolama ve taşıma koşullarının sistemin uygunluğunu bozmamasını sağlayın."),
        ("md. 23(5)", "Onaylanmış kuruluş sertifikasının, kullanım talimatının ve AB uygunluk beyanının bir kopyasını piyasaya "
                      "arzdan sonra 10 yıl saklayın."),
        ("md. 23(6), 23(7)", "Yetkili otoritenin istediği bilgi ve belgeleri sağlayın; riskleri azaltmak için otoriteyle iş birliği "
                             "yapın."),
    ],
    "high_distributor": [
        ("md. 24(1)", "Piyasada bulundurmadan önce CE işaretini, AB uygunluk beyanının kopyasını ve kullanım talimatını; sağlayıcının "
                      "ve ithalatçının yükümlülüklerini yerine getirdiğini doğrulayın."),
        ("md. 24(2)", "Sistemin gerekliliklere uymadığından şüpheleniyorsanız uygun hâle gelene kadar piyasada bulundurmayın; risk "
                      "varsa sağlayıcıyı veya ithalatçıyı bilgilendirin."),
        ("md. 24(3)", "Sorumluluğunuzdaki depolama ve taşıma koşullarının sistemin uygunluğunu bozmamasını sağlayın."),
        ("md. 24(4)", "Piyasada bulundurduğunuz sistemin uymadığını düşünüyorsanız düzeltici önlem alın, geri çekin veya geri çağırın "
                      "ya da sağlayıcının veya ithalatçının bunu yapmasını sağlayın; risk varsa yetkili otoriteyi bilgilendirin."),
        ("md. 24(5), 24(6)", "Yetkili otoritenin istediği bilgi ve belgeleri sağlayın; otoriteyle iş birliği yapın."),
    ],
    "role_shift": [("md. 25(1)", "Sisteme kendi adınızı veya markanızı koyar, önemli değişiklik yapar ya da amacını değiştirip yüksek "
                                 "riskli hâle getirirseniz sağlayıcı sayılırsınız ve sağlayıcı yükümlülükleri (md. 16) size geçer. "
                                 "Sistemi kendi işinizde de kullanıyorsanız kullanıcı yükümlülükleri (md. 26) ayrıca geçerlidir.")],
    "derogation": [("md. 6(4)", "Ek III kapsamında olup yüksek riskli sayılmadığına ilişkin değerlendirmeyi piyasaya arzdan önce belgeleyin; "
                                "sağlayıcı olarak sistemi kaydedin (md. 49(2)).")],
    "minimal": [("md. 95", "Asgari risk: zorunlu yükümlülük yok; gönüllü davranış kurallarını uygulayabilirsiniz.")],
    "gpai_provider": [("md. 53", "Genel amaçlı model sağlayıcısı: teknik dokümantasyon, alt sağlayıcıya bilgi, telif politikası ve eğitim "
                                 "içeriği özeti.")],
}
TRANSPARENCY_OBLIGATION = {
    "interacts": "Kişilere bir yapay zekâ sistemiyle etkileşimde olduklarını bildirin (bağlamdan açık değilse).",
    "synthetic": "Üretilen içeriği makinece okunabilir biçimde yapay olarak işaretleyin (sağlayıcı).",
    "emotion": "Maruz kalan kişileri sistemin çalıştığı konusunda bilgilendirin; kişisel veriyi KVKK/GDPR'a uygun işleyin.",
    "deepfake": "İçeriğin yapay olarak üretildiğini veya değiştirildiğini açıklayın.",
    "public_text": "Metnin yapay zekâ ile üretildiğini açıklayın (insan editör denetimi ve sorumluluğu yoksa).",
}
# KVY-AN-42 (K-072): uygulama takvimi `ai.act_timeline` politikasındadır; kapsam anahtarı açık önemini tarihe bağlar
TIMELINE_SCOPES = {"prohibited": "Yasaklı uygulamalar ve okuryazarlık", "gpai": "Genel amaçlı modeller",
                   "annex_iii": "Ek III yüksek riskli sistemler", "transparency": "Şeffaflık (md. 50)",
                   "annex_i": "Ek I ürün güvenliği yüksek riskli sistemler"}
TIMELINE = [
    {"date": "2025-02-02", "scope": "prohibited", "text": "Yasaklı uygulamalar (md. 5) ve yapay zekâ okuryazarlığı (md. 4) uygulanıyor."},
    {"date": "2025-08-02", "scope": "gpai", "text": "Genel amaçlı yapay zekâ modeli yükümlülükleri ve yaptırımlar uygulanıyor."},
    {"date": "2026-08-02", "scope": "annex_iii", "text": "Ek III yüksek riskli sistemler dâhil genel uygulama tarihi."},
    {"date": "2026-08-02", "scope": "transparency", "text": "Şeffaflık yükümlülükleri (md. 50) uygulanıyor."},
    {"date": "2027-08-02", "scope": "annex_i", "text": "Ek I kapsamındaki ürünlerin güvenlik bileşeni olan yüksek riskli sistemler (md. 6(1))."},
]
TIMELINE_NOTE = ("Tarihler Tüzüğün yayımlanmış metnine (md. 113) göredir ve Politika Parametreleri'ndeki ai.act_timeline "
                 "parametresinden gelir. Uygulama tarihi değişirse yönetici parametreyi günceller; yürürlükteki metni Resmî Gazete'den "
                 "(EUR-Lex) doğrulayın. Uygulama tarihi gelmemiş yükümlülüğün açığı düşük önemle gösterilir ve sağlık kontrolüne girmez.")
# Açık anahtarı → takvim kapsamı. Yüksek risk açıklarında kapsam sistemin dayanağına göre seçilir (Ek III / Ek I).
GAP_SCOPE = {"prohibited": "prohibited", "transparency": "transparency", "oversight": "high", "logs": "high", "fria": "high",
             "evaluation": "high"}


def timeline(db):
    value = policy(db, "ai.act_timeline", None)
    return value if isinstance(value, list) and value else TIMELINE


def applies_from(db, scope, tl=None):
    """Kapsamın uygulama tarihi (ISO). Takvimde yoksa None: yükümlülük hemen uygulanır sayılır."""
    dates = [str(t["date"]) for t in (tl or timeline(db)) if t.get("scope") == scope]
    return min(dates) if dates else None


def _selected(values, allowed, label):
    if values in (None, ""):
        return []
    if not isinstance(values, list) or any(v not in allowed for v in values):
        raise crud.Invalid(f"{label}: tanımsız seçenek")
    return sorted(set(values), key=list(allowed).index)


def classify(answers, role="deployer"):
    """Sihirbaz yanıtlarından risk sınıfı, dayanak ve yükümlülükler. Saf işlev (test edilebilir)."""
    if not isinstance(answers, dict):
        raise crud.Invalid("Yanıtlar nesne olmalı")
    prohibited = _selected(answers.get("prohibited"), PROHIBITED, "Yasaklı uygulamalar")
    annex = _selected(answers.get("annex_iii"), ANNEX_III, "Ek III alanları")
    transparency = _selected(answers.get("transparency"), TRANSPARENCY, "Şeffaflık")
    derogation = answers.get("derogation") or None
    if derogation is not None and derogation not in DEROGATIONS:
        raise crud.Invalid("md. 6(3) istisnası tanımsız")
    product, profiling, public = bool(answers.get("product_safety")), bool(answers.get("profiling")), bool(answers.get("public_service"))
    provider = role in ("provider", "provider_deployer")
    deployer = role in ("deployer", "provider_deployer")             # KVY-AN-39: ithalatçı / dağıtıcı kendi listesini alır
    basis, obligations, fria = [], list(OBLIGATIONS["all"]), False
    if prohibited:
        risk = "prohibited"
        basis += [f"md. 5(1)({PROHIBITED[k][0]}): {PROHIBITED[k][1]}" for k in prohibited]
        obligations += OBLIGATIONS["prohibited"]
    else:
        high = False
        if product:
            high = True
            basis.append("md. 6(1) ve Ek I: üçüncü taraf uygunluk değerlendirmesine tabi bir ürünün güvenlik bileşeni veya ürünün kendisi")
        if annex:
            basis += [f"Ek III madde {ANNEX_III[k][0]}: {ANNEX_III[k][1]}" for k in annex]
            if derogation and not profiling:
                basis.append(f"md. 6(3) istisnası: {DEROGATIONS[derogation]}; önemli zarar riski yok, profil çıkarma yok")
                obligations += OBLIGATIONS["derogation"]
            else:
                if derogation and profiling:
                    basis.append("md. 6(3) istisnası uygulanamaz: sistem gerçek kişilerin profilini çıkarıyor")
                high = True
        if high:
            risk = "high"
            if provider:
                obligations += OBLIGATIONS["high_provider"]
            if deployer:
                obligations += OBLIGATIONS["high_deployer"]
                fria = public or bool({"credit", "insurance"} & set(annex))
                if fria:
                    obligations += OBLIGATIONS["fria"]
            if role in ("importer", "distributor"):
                obligations += OBLIGATIONS["high_" + role] + OBLIGATIONS["role_shift"]
        elif transparency:
            risk = "limited"
        else:
            risk = "minimal"
    if transparency and risk != "prohibited":
        basis += [f"md. {TRANSPARENCY[k][0]}: {TRANSPARENCY[k][1]}" for k in transparency]
        obligations += [(f"md. {TRANSPARENCY[k][0]}", TRANSPARENCY_OBLIGATION[k]) for k in transparency]
    if risk == "minimal":
        # KVY-AN-38: Ek III alanı md. 6(3) istisnasıyla asgariye indiyse "işaretlenmedi" cümlesi dayanakla çelişir
        if not basis:
            basis.append("Yasaklı uygulama, yüksek riskli alan veya şeffaflık yükümlülüğü tetikleyen kullanım işaretlenmedi")
        obligations += OBLIGATIONS["minimal"]
    if answers.get("gpai_provider"):
        obligations += OBLIGATIONS["gpai_provider"]
    seen, unique = set(), []
    for ref, text in obligations:
        if (ref, text) not in seen:
            seen.add((ref, text))
            unique.append({"ref": ref, "text": text})
    return {"risk_class": risk, "basis": basis, "obligations": unique, "fria_required": fria,
            "answers": {"prohibited": prohibited, "product_safety": product, "annex_iii": annex, "derogation": derogation,
                        "profiling": profiling, "public_service": public, "transparency": transparency,
                        "gpai_provider": bool(answers.get("gpai_provider"))}}


def questions(db=None):
    return {"prohibited": [{"key": k, "ref": f"md. 5(1)({v[0]})", "text": v[1]} for k, v in PROHIBITED.items()],
            "annex_iii": [{"key": k, "ref": f"Ek III {v[0]}", "text": v[1]} for k, v in ANNEX_III.items()],
            "derogation": [{"key": k, "text": v} for k, v in DEROGATIONS.items()],
            "transparency": [{"key": k, "ref": f"md. {v[0]}", "text": v[1]} for k, v in TRANSPARENCY.items()],
            "timeline": sorted(timeline(db) if db is not None else TIMELINE, key=lambda t: str(t["date"])),
            "timeline_scopes": TIMELINE_SCOPES, "timeline_note": TIMELINE_NOTE}


# ------------------------------------------------------------------ açıklar

def _personal_tables(db, system_id):
    return rows(db, """SELECT DISTINCT t.id, t.schema_name, t.name, m.usage,
        SUM(CASE WHEN c.personal_data='special' THEN 1 ELSE 0 END) AS special,
        SUM(CASE WHEN c.personal_data IN ('personal','special') THEN 1 ELSE 0 END) AS personal
        FROM tdr_ai_system_tables m JOIN tdr_data_tables t ON t.id=m.table_id
        LEFT JOIN tdr_data_columns c ON c.table_id=t.id AND c.status='active'
        WHERE m.ai_system_id=? GROUP BY t.id, t.schema_name, t.name, m.usage ORDER BY t.name""", (system_id,))


def gaps(db, s, tables=None):
    """Sistemin açıkları: her madde kural, açıklama, önem ve dayanak taşır."""
    tables = _personal_tables(db, s["id"]) if tables is None else tables
    out = []

    def gap(key, text, severity, ref=None):
        out.append({"key": key, "text": text, "severity": severity, "ref": ref})
    active = s["lifecycle"] != "retired"
    risk = s["risk_class"]
    personal = bool(s["uses_personal_data"]) or any(t["personal"] for t in tables)
    if not active:
        return out
    if risk == "unassessed":
        gap("unassessed", "Risk sınıfı belirlenmemiş; sınıflandırma sihirbazını çalıştırın.", "high", "Tüzük md. 6")
    if s.get("reclassify_reason") and risk != "unassessed":       # KVY-AN-41 (K-059)
        gap("reclassify", f"Yeniden sınıflandırma gerekli: {s['reclassify_reason']}. Sihirbazı yeniden çalıştırın.", "high",
            "Tüzük md. 6")
    if s.get("classification_status") == "pending":
        gap("classification_pending", "Sınıflandırma uyum onayı bekliyor (Ek III alanı veya md. 6(3) istisnasıyla yüksek "
            "risk dışı sonuç).", "high", "Tüzük md. 6(3), 6(4)")
    if risk == "prohibited":
        gap("prohibited", "Yasaklı uygulama olarak sınıflandı; sistem kullanılamaz.", "critical", "Tüzük md. 5")
    if not (s["owner"] or "").strip():
        gap("owner", "Sistemin iş sahibi atanmamış.", "medium")
    if risk == "high" and not (s["human_oversight"] or "").strip():
        gap("oversight", "Yüksek riskli sistemde insan gözetimi (kim, nasıl müdahale eder) tanımlı değil.", "high", "Tüzük md. 14, 26(2)")
    if s["automated_decision"] and not (s["human_oversight"] or "").strip():
        gap("automated", "Kişi hakkında otomatik karar veriyor; insan müdahalesi ve itiraz yolu tanımlı değil.", "high",
            "KVKK md. 11(1)(g), GDPR Art. 22")
    if risk == "high" and (s["log_retention_months"] is None or s["log_retention_months"] < 6):
        gap("logs", "Otomatik üretilen kayıtların saklama süresi 6 aydan az veya belirtilmemiş.", "medium", "Tüzük md. 26(6)")
    if risk == "high" and s["role"] in ("deployer", "provider_deployer") and not s["fria_done_on"]:
        cls = json.loads(s["classification_json"] or "{}")
        if cls.get("fria_required"):
            gap("fria", "Temel haklara etki değerlendirmesi (FRIA) yapılmamış.", "high", "Tüzük md. 27")
    if risk in ("high", "limited") and not s["transparency_notice"]:
        gap("transparency", "Kişilere yapay zekâ kullanıldığı bildirilmiyor (bildirim işaretli değil).", "medium",
            "Tüzük md. 50, 26(11)")
    if risk == "high" and (not s["last_evaluated_on"] or str(s["last_evaluated_on"])[:10] < (date.today() - timedelta(days=366)).isoformat()):
        gap("evaluation", "Son 12 ayda doğruluk, sağlamlık ve yanlılık değerlendirmesi kaydı yok.", "medium", "Tüzük md. 9, 15, 26(5)")
    if personal and not s["uses_personal_data"]:
        names = ", ".join(_qualified(t["schema_name"], t["name"]) for t in tables if t["personal"])[:300]
        gap("personal_flag", f"Bağlı veri varlıklarında kişisel veri var ({names}); sistem kişisel veri işliyor olarak işaretli değil.",
            "medium")
    act = one(db, "SELECT code, status FROM tdr_processing_activities WHERE id=?", (s["activity_id"],)) if s["activity_id"] else None
    if personal and not act:
        gap("activity", "Kişisel veri işliyor; işleme envanterinde (VERBİS) faaliyete bağlı değil.", "high", "KVKK md. 16, GDPR Art. 30")
    elif personal and act["status"] != "active":                    # KVY-AN-40 (K-059): faaliyet etkin olmalı
        gap("activity", f"Bağlı işleme faaliyeti ({act['code']}) etkin değil ({ACTIVITY_STATUS.get(act['status'], act['status'])}); "
            "etkin faaliyete bağlayın.", "high", "KVKK md. 16, GDPR Art. 30")
    dpia = one(db, "SELECT code, status, decision FROM tdr_dpias WHERE id=?", (s["dpia_id"],)) if s["dpia_id"] else None
    if dpia and dpia["status"] == "approved" and dpia["decision"] == "do_not_proceed":
        gap("dpia_do_not_proceed", f"Bağlı VKED ({dpia['code']}) 'İşleme yapılmamalı' kararı verdi; sistem bu veriyle kullanılamaz.",
            "high", "GDPR Art. 35, 36")
    elif personal and (risk == "high" or s["automated_decision"] or s["uses_special_data"]):
        if not dpia:
            gap("dpia", "Kişisel veri, yüksek risk veya otomatik kararda veri koruma etki değerlendirmesi (VKED) bağlı değil.",
                "medium", "GDPR Art. 35")
        elif dpia["status"] != "approved":                          # KVY-AN-40 (K-059): VKED onaylı olmalı
            gap("dpia", f"Bağlı VKED ({dpia['code']}) onaylı değil; onay sonuçlanınca açık kapanır.", "medium", "GDPR Art. 35")
    if s["source_type"] == "vendor" and not s["supplier_id"]:
        gap("supplier", "Satın alınan sistemin tedarikçisi seçilmemiş (sözleşme, DPA ve tedarikçi riski izlenemez).", "low")
    if s["lifecycle"] in ("pilot", "production") and not tables:
        gap("data", "Sistemin eğitim veya girdi verisi katalogdaki veri varlıklarına bağlanmamış.", "low", "Tüzük md. 10")
    if s["review_date"] and str(s["review_date"])[:10] < date.today().isoformat():
        gap("review", "Gözden geçirme tarihi geçmiş.", "low")
    # KVY-AN-42 (K-072): uygulama tarihi gelmemiş yükümlülüğün açığı düşük önemlidir ve tarihi taşır
    tl, today = timeline(db), date.today().isoformat()
    cls_answers = json.loads(s.get("classification_json") or "{}").get("answers") or {}
    high_scope = "annex_i" if cls_answers.get("product_safety") and not cls_answers.get("annex_iii") else "annex_iii"
    for g in out:
        scope = GAP_SCOPE.get(g["key"])
        start = applies_from(db, high_scope if scope == "high" else scope, tl) if scope else None
        if start and start > today:
            g.update(severity="low", applies_from=start, text=f"{g['text']} Uygulama tarihi: {_tr_date(start)}.")
    order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    return sorted(out, key=lambda g: order[g["severity"]])


def _tr_date(iso):
    y, m, d = str(iso)[:10].split("-")
    return f"{d}.{m}.{y}"


# ------------------------------------------------------------------ kurallar

ACTIVITY_STATUS = {"draft": "Taslak", "active": "Etkin", "retired": "Kullanımdan kalktı"}
ACTIVE_STAGES = ("development", "pilot", "production")
# Sınıflandırmayı etkileyen alanlar: değişince sınıf yeniden değerlendirilir (KVY-AN-41, K-059)
CLASSIFYING = {"role": "rol", "purpose": "amaç", "affected_persons": "etkilenen kişiler", "automated_decision": "otomatik karar",
               "uses_personal_data": "kişisel veri", "uses_special_data": "özel nitelikli veri", "gpai_based": "genel amaçlı model"}


def _norm(value):
    return str(value if value is not None else "").strip()


def mark_reclassify(db, system, reasons):
    """Sınıfı silmeden (yükümlülükler görünmeye devam eder) 'yeniden sınıflandırma gerekli' gerekçesini birleştirir."""
    have = [r for r in (system.get("reclassify_reason") or "").split("; ") if r]
    merged = have + [r for r in reasons if r not in have]
    return "; ".join(merged)[:500]


def _rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    if current is None:
        data["created_by"] = principal.username if principal else "system"
    if merged.get("uses_special_data") and not merged.get("uses_personal_data"):
        data["uses_personal_data"] = 1
    stage = data.get("lifecycle")
    if merged.get("risk_class") == "prohibited" and stage in ACTIVE_STAGES and stage != (current or {}).get("lifecycle"):
        # KVY-AN-41 (K-059): yasaklı uygulama ileri aşamaya alınamaz; kayıt gerçeği yansıtır, mevcut aşama korunur
        raise crud.Invalid("Yasaklı uygulama olarak sınıflanan sistem geliştirme, pilot veya kullanım aşamasına alınamaz "
                           "(Tüzük md. 5). Sınıflandırma yanlışsa sihirbazı yeniden çalıştırın.")
    if current is not None and current.get("risk_class") not in (None, "unassessed"):
        changed = [f"{label} değişti" for key, label in CLASSIFYING.items()
                   if key in data and _norm(data[key]) != _norm(current.get(key))]
        if changed:
            data["reclassify_reason"] = mark_reclassify(db, current, changed)
    if merged.get("log_retention_months") is not None and not 0 <= merged["log_retention_months"] <= 600:
        raise crud.Invalid("Kayıt saklama süresi 0–600 ay olmalı")
    if merged.get("dpia_id") and merged.get("activity_id"):
        d = one(db, "SELECT activity_id FROM tdr_dpias WHERE id=?", (merged["dpia_id"],))
        if d and d["activity_id"] != merged["activity_id"]:
            raise crud.Invalid("Seçilen VKED başka bir işleme faaliyetine ait")


def _scope(db, record):
    return [record.get("org_unit_id")]


SYSTEMS.before_save = _rules
SYSTEMS.scope = _scope


# ------------------------------------------------------------------ uç noktalar

def _can_write(principal, record=None, db=None):
    if principal.auth_type in ("api_key", "collector") or not authz.can_write(principal, SYSTEMS):
        return False
    if record is not None and principal.role == "UNIT_USER":
        units = crud.unit_reach(db, principal) if db is not None else principal.units      # PLT-AN-10 (K-075)
        return record.get("org_unit_id") in units
    return True


def _summary(db):
    systems = rows(db, "SELECT * FROM tdr_ai_systems ORDER BY code")
    links = {}
    for t in rows(db, """SELECT m.ai_system_id, t.id, t.schema_name, t.name, m.usage,
            SUM(CASE WHEN c.personal_data='special' THEN 1 ELSE 0 END) AS special,
            SUM(CASE WHEN c.personal_data IN ('personal','special') THEN 1 ELSE 0 END) AS personal
            FROM tdr_ai_system_tables m JOIN tdr_data_tables t ON t.id=m.table_id
            LEFT JOIN tdr_data_columns c ON c.table_id=t.id AND c.status='active'
            GROUP BY m.ai_system_id, t.id, t.schema_name, t.name, m.usage"""):
        links.setdefault(t["ai_system_id"], []).append(t)
    out = []
    for s in systems:
        g = gaps(db, s, links.get(s["id"], []))
        out.append({**s, "gaps": g, "gap_count": len(g), "top_severity": g[0]["severity"] if g else None,
                    "tables": len(links.get(s["id"], [])), "personal": bool(s["uses_personal_data"]) or any(
                        t["personal"] for t in links.get(s["id"], []))})
    return out


def overview(c):
    authz.check(c.principal, SYSTEMS, "read")
    systems = _summary(c.db)
    active = [s for s in systems if s["lifecycle"] != "retired"]
    by_class = {k: sum(1 for s in active if s["risk_class"] == k) for k in RISK_CLASSES}
    suppliers = {r["id"]: r["name"] for r in rows(c.db, "SELECT id, name FROM tdr_suppliers WHERE id IN (SELECT supplier_id FROM "
                                                        "tdr_ai_systems WHERE supplier_id IS NOT NULL)")}
    for s in systems:
        s["supplier_name"] = suppliers.get(s["supplier_id"])
    return {"systems": systems, "by_class": by_class, "active": len(active),
            "gaps": sum(s["gap_count"] for s in active), "personal": sum(1 for s in active if s["personal"]),
            "automated": sum(1 for s in active if s["automated_decision"]),
            "gpai": sum(1 for s in active if s["gpai_based"]), "questions": questions(c.db),
            "can_write": _can_write(c.principal)}


def context(c):
    authz.check(c.principal, SYSTEMS, "read")
    db = c.db
    s = crud.get(db, SYSTEMS, c.params["id"])
    tables = _personal_tables(db, s["id"])
    detail = rows(db, """SELECT m.table_id, m.usage, m.note, t.schema_name, t.name, t.business_name, t.classification,
        t.row_count, ds.id AS source_id, ds.name AS source_name FROM tdr_ai_system_tables m JOIN tdr_data_tables t ON t.id=m.table_id
        JOIN tdr_data_sources ds ON ds.id=t.source_id WHERE m.ai_system_id=? ORDER BY m.usage, ds.name, t.name""", (s["id"],))
    flags = {t["id"]: t for t in tables}
    for d in detail:
        f = flags.get(d["table_id"]) or {}
        d["personal"], d["special"] = f.get("personal") or 0, f.get("special") or 0
    cls = json.loads(s["classification_json"]) if s["classification_json"] else None

    def ref(table, rid, cols="id, code, name"):
        return one(db, f"SELECT {cols} FROM {table} WHERE id=?", (rid,)) if rid else None
    return {"system": s, "gaps": gaps(db, s, tables), "classification": cls, "questions": questions(db), "tables": detail,
            "supplier": ref("tdr_suppliers", s["supplier_id"]), "process": ref("tdr_processes", s["process_id"]),
            "org_unit": ref("tdr_org_units", s["org_unit_id"], "id, name"), "ci": ref("tdr_cmdb_cis", s["ci_id"], "id, name"),
            "activity": ref("tdr_processing_activities", s["activity_id"], "id, code, name, legal_basis, status"),
            "dpia": ref("tdr_dpias", s["dpia_id"], "id, code, title, status"),
            "history": rows(db, "SELECT event, risk_class, actor, note, created_at FROM tdr_ai_classifications "
                                "WHERE ai_system_id=? ORDER BY id DESC LIMIT 20", (s["id"],)),
            "can_review": can_review(c.principal, s) and c.principal.auth_type not in ("api_key", "collector"),
            "can_write": _can_write(c.principal, s, c.db)}


def needs_approval(db, result):
    """Sonuç uyum onayına gider mi (politika `ai.classification_approval`): derogation (varsayılan) Ek III alanı veya
    md. 6(3) istisnası seçilip yüksek risk dışı çıkan sonuç; all her sınıflandırma; none hiçbiri (KVY-AN-37)."""
    scope = policy(db, "ai.classification_approval", "derogation")
    if scope == "all":
        return True
    if scope == "none":
        return False
    a = result["answers"]
    return result["risk_class"] not in ("high", "prohibited") and bool(a.get("annex_iii") or a.get("derogation"))


def _history(db, system_id, event, risk_class, actor, note=None, answers=None):
    db.execute("""INSERT INTO tdr_ai_classifications (ai_system_id, event, risk_class, answers_json, actor, note, created_at)
        VALUES (?,?,?,?,?,?,?)""", (system_id, event, risk_class, json.dumps(answers, ensure_ascii=False) if answers else None,
                                    actor, note, utcnow()))


def classify_route(c):
    authz.require_human(c.principal)
    authz.check(c.principal, SYSTEMS, "write")
    db = c.db
    s = crud.get(db, SYSTEMS, c.params["id"])
    crud.check_scope(db, SYSTEMS, c.principal, s)
    result = classify(c.body.get("answers") or {}, s["role"])
    now = utcnow()
    pending = needs_approval(db, result)
    status = "pending" if pending else "approved"
    stored = {**result, "classified_by": c.principal.username, "classified_at": now}
    db.execute("""UPDATE tdr_ai_systems SET risk_class=?, risk_basis=?, classification_json=?, classified_by=?, classified_at=?,
        classification_status=?, classification_reviewer=NULL, classification_reviewed_at=NULL, classification_note=NULL,
        reclassify_reason=NULL, updated_at=? WHERE id=?""", (result["risk_class"], "\n".join(result["basis"])[:4000], json.dumps(stored, ensure_ascii=False),
                                     c.principal.username, now, status, now, s["id"]))
    _history(db, s["id"], "submitted" if pending else "classified", result["risk_class"], c.principal.username,
             answers=result["answers"])
    audit.log(db, c.principal, "CLASSIFY", "ai_systems", s["id"], {"from": s["risk_class"], "to": result["risk_class"],
                                                                     "answers": result["answers"], "status": status})
    if result["risk_class"] == "prohibited" and s["lifecycle"] in ACTIVE_STAGES:
        # KVY-AN-41 (K-059): kullanımda olan sistem kendiliğinden "kalktı" yapılmaz (kayıt gerçeği yansıtır); kritik açık
        # sürer, sahiplere ve yöneticilere hemen bildirilir
        from ..notify import enqueue
        enqueue(db, "ai.prohibited", f"Yasaklı yapay zekâ uygulaması: {s['code']} {s['name']}",
                "Sınıflandırma sonucu Tüzük md. 5 kapsamında yasaklı uygulama. Sistemi durdurun, sonra yaşam döngüsünü "
                "'Kullanımdan kalktı' yapın; sınıflandırma yanlışsa sihirbazı yeniden çalıştırın.",
                users=list(dict.fromkeys(u for u in (s["owner"], s["technical_owner"], *authz.role_holders(db, ("ADMIN",))) if u)),
                link=f"#/aisystem/{s['id']}", object_type="ai_systems", object_id=s["id"])
    if pending:
        from ..notify import enqueue
        enqueue(db, "ai.classification_review", f"Yapay zekâ sınıflandırması onay bekliyor: {s['code']} {s['name']}",
                f"{c.principal.username} sistemi '{result['risk_class']}' olarak sınıflandırdı; Ek III alanı veya md. 6(3) "
                "istisnası seçildiği için uyum onayı gerekiyor.", users=[u for u in _reviewers(db) if u != c.principal.username],
                link=f"#/aisystem/{s['id']}", object_type="ai_systems", object_id=s["id"])
    return {**result, "classification_status": status}


def _reviewers(db):
    """Sınıflandırmayı onaylayabilecekler: Yönetici ve Tedarikçi Yöneticisi (yönetim seviyesi)."""
    return authz.role_holders(db, ("ADMIN", "SUPPLIER_MANAGER"))     # Entra'da oturum rolü (DNT-AN-13)


def can_review(principal, s):
    return (s.get("classification_status") == "pending" and principal.auth_type not in ("api_key", "collector")
            and not principal.external and principal.can("manage") and principal.username != s.get("classified_by"))


def review_route(c):
    """{decision: approve|return, note}: uyum onayı. Sınıflandıran onaylayamaz; iade edilen sınıf 'belirlenmedi'ye döner."""
    authz.require_human(c.principal)
    db = c.db
    s = crud.get(db, SYSTEMS, c.params["id"])
    if s["classification_status"] != "pending":
        raise crud.Conflict("Onay bekleyen bir sınıflandırma yok")
    if not c.principal.can("manage") or c.principal.external:
        raise crud.Forbidden("Sınıflandırmayı yönetim yetkili kullanıcı (uyum sorumlusu) onaylar")
    if c.principal.username == s["classified_by"]:
        raise crud.Forbidden("Sınıflandırmayı yapan onaylayamaz (dört göz)")
    decision, note = c.body.get("decision"), str(c.body.get("note") or "").strip()[:2000]
    if decision not in ("approve", "return"):
        raise crud.Invalid("decision: approve veya return")
    if decision == "return" and len(note) < 5:
        raise crud.Invalid("İade gerekçesini yazın")
    now = utcnow()
    if decision == "approve":
        db.execute("""UPDATE tdr_ai_systems SET classification_status='approved', classification_reviewer=?,
            classification_reviewed_at=?, classification_note=?, updated_at=? WHERE id=?""",
                   (c.principal.username, now, note or None, now, s["id"]))
    else:
        db.execute("""UPDATE tdr_ai_systems SET risk_class='unassessed', classification_status='returned',
            classification_reviewer=?, classification_reviewed_at=?, classification_note=?, updated_at=? WHERE id=?""",
                   (c.principal.username, now, note, now, s["id"]))
    _history(db, s["id"], "approved" if decision == "approve" else "returned", s["risk_class"], c.principal.username, note or None)
    audit.log(db, c.principal, "REVIEW", "ai_systems", s["id"], {"decision": decision, "note": note,
                                                                   "risk_class": s["risk_class"]})
    from ..notify import enqueue
    enqueue(db, "ai.classification_review", f"Yapay zekâ sınıflandırması {'onaylandı' if decision == 'approve' else 'iade edildi'}: "
            f"{s['code']} {s['name']}", note or "Sınıflandırma onaylandı.", users=[s["classified_by"]],
            link=f"#/aisystem/{s['id']}", object_type="ai_systems", object_id=s["id"])
    return context_data(c, s["id"])


def context_data(c, system_id):
    c.params = {**c.params, "id": system_id}
    return context(c)


def tables_route(c):
    """Sistemin veri varlıklarını verilen listeyle eşitler: [{table_id, usage, note}]."""
    authz.require_human(c.principal)
    authz.check(c.principal, SYSTEMS, "write")
    db = c.db
    s = crud.get(db, SYSTEMS, c.params["id"])
    crud.check_scope(db, SYSTEMS, c.principal, s)
    items = c.body.get("items")
    if not isinstance(items, list) or len(items) > 200:
        raise crud.Invalid("items: en çok 200 veri varlığı listesi olmalı")
    wanted = {}
    for it in items:
        tid = it.get("table_id") if isinstance(it, dict) else None
        usage = (it or {}).get("usage") or "input"
        if type(tid) is not int or usage not in USAGES:
            raise crud.Invalid("Her kalemde table_id (tamsayı) ve geçerli kullanım gerekli")
        if not one(db, "SELECT 1 AS x FROM tdr_data_tables WHERE id=? AND status<>'removed'", (tid,)):
            raise crud.Invalid(f"Veri varlığı bulunamadı: {tid}")
        wanted[tid] = (usage, str(it.get("note") or "").strip()[:500] or None)
    current = {r["table_id"]: r for r in rows(db, "SELECT * FROM tdr_ai_system_tables WHERE ai_system_id=?", (s["id"],))}
    now = utcnow()
    added = [t for t in wanted if t not in current]
    if added and s["risk_class"] != "unassessed":                     # KVY-AN-41 (K-059): veri değişince sınıf sorgulanır
        personal = rows(db, f"""SELECT DISTINCT t.schema_name, t.name FROM tdr_data_tables t JOIN tdr_data_columns c ON c.table_id=t.id
            WHERE t.id IN ({','.join('?' * len(added))}) AND c.status='active' AND c.personal_data IN ('personal','special')
            ORDER BY t.name""", added)
        if personal:
            reason = "kişisel veri içeren veri varlığı bağlandı (" + ", ".join(
                _qualified(t["schema_name"], t["name"]) for t in personal[:3]) + (" …" if len(personal) > 3 else "") + ")"
            db.execute("UPDATE tdr_ai_systems SET reclassify_reason=? WHERE id=?", (mark_reclassify(db, s, [reason]), s["id"]))
    for tid in set(current) - set(wanted):
        db.execute("DELETE FROM tdr_ai_system_tables WHERE ai_system_id=? AND table_id=?", (s["id"], tid))
    for tid, (usage, note) in wanted.items():
        if tid in current:
            if (current[tid]["usage"], current[tid]["note"]) != (usage, note):
                db.execute("UPDATE tdr_ai_system_tables SET usage=?, note=? WHERE ai_system_id=? AND table_id=?",
                           (usage, note, s["id"], tid))
        else:
            db.execute("INSERT INTO tdr_ai_system_tables (ai_system_id, table_id, usage, note, created_by, created_at) "
                       "VALUES (?,?,?,?,?,?)", (s["id"], tid, usage, note, c.principal.username, now))
    db.execute("UPDATE tdr_ai_systems SET updated_at=? WHERE id=?", (now, s["id"]))
    audit.log(db, c.principal, "LINK", "ai_systems", s["id"], {"tables": {str(k): v[0] for k, v in wanted.items()}})
    c.params = {"id": s["id"]}
    return context(c)


def table_systems(c):
    authz.check(c.principal, SYSTEMS, "read")
    crud.get(c.db, RESOURCES["data_tables"], c.params["id"])
    return rows(c.db, """SELECT s.id, s.code, s.name, s.risk_class, s.lifecycle, s.owner, m.usage FROM tdr_ai_system_tables m
        JOIN tdr_ai_systems s ON s.id=m.ai_system_id WHERE m.table_id=? ORDER BY s.code""", (c.params["id"],))


def export(c):
    authz.check(c.principal, SYSTEMS, "read")
    buf = io.StringIO()
    w = SafeCsv(buf)
    w.writerow(["Kod", "Ad", "Amaç", "Rol", "Kaynak", "Tedarikçi", "Model türü", "Genel amaçlı modele dayanıyor", "Yaşam döngüsü",
                "Sahip", "Risk sınıfı", "Dayanak", "Kişisel veri", "Otomatik karar", "İnsan gözetimi", "Açık sayısı", "Açıklar"])
    lab = lambda key, v: CHOICES.get(f"ai_systems.{key}", CHOICES.get(key, {})).get(v, v or "")   # noqa: E731
    for s in overview(c)["systems"]:
        w.writerow([s["code"], s["name"], s["purpose"], lab("role", s["role"]), lab("source_type", s["source_type"]),
                    s["supplier_name"] or "", lab("model_type", s["model_type"]), "Evet" if s["gpai_based"] else "Hayır",
                    lab("lifecycle", s["lifecycle"]), s["owner"] or "", lab("risk_class", s["risk_class"]),
                    (s["risk_basis"] or "").replace("\n", " | "), "Evet" if s["personal"] else "Hayır",
                    "Evet" if s["automated_decision"] else "Hayır", s["human_oversight"] or "", s["gap_count"],
                    " | ".join(g["text"] for g in s["gaps"])])
    audit.log(c.db, c.principal, "EXPORT", "ai_systems", None, {"format": "csv"})
    return 200, Raw(("﻿" + buf.getvalue()).encode("utf-8"), "text/csv; charset=utf-8", "yapay-zeka-envanteri.csv")


def impact_systems(db, table_ids):
    """Soy kütüğü etki analizi için: tablolardan veri alan yapay zekâ sistemleri."""
    if not table_ids:
        return []
    marks = ",".join("?" * len(table_ids))
    return rows(db, f"""SELECT DISTINCT s.id, s.code, s.name, s.risk_class, s.owner, s.lifecycle FROM tdr_ai_system_tables m
        JOIN tdr_ai_systems s ON s.id=m.ai_system_id WHERE m.table_id IN ({marks}) AND s.lifecycle<>'retired' ORDER BY s.code""",
                table_ids)


DEFAULT_POLICIES = {
    "ai.classification_approval": ("derogation", "Yapay zekâ sınıflandırmasının uyum onayına gideceği durum: derogation "
                                                 "(Ek III alanı veya md. 6(3) istisnası seçilip yüksek risk dışı çıkan sonuç), "
                                                 "all (her sınıflandırma), none (onay yok). Onaylayan yönetim yetkili ve "
                                                 "sınıflandırandan farklı kişidir (KVY-AN-37)."),
    "ai.act_timeline": (TIMELINE, "AB Yapay Zekâ Tüzüğü uygulama takvimi (md. 113): {date, scope, text} listesi. scope: prohibited "
                                  "(yasaklı uygulamalar), gpai (genel amaçlı modeller), annex_iii (Ek III yüksek risk), transparency "
                                  "(md. 50), annex_i (Ek I ürün güvenliği). Tarihi gelmemiş kapsamın açıkları düşük önemle gösterilir "
                                  "ve sağlık kontrolüne girmez (KVY-AN-42)."),
}


def seed(db):
    for code, (value, description) in DEFAULT_POLICIES.items():
        db.execute("INSERT INTO tdr_policies (code, value_json, description) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                   (code, json.dumps(value), description))


def my_work_items(db, principal, names):
    marks = ",".join("?" * len(names))
    soon = (date.today() + timedelta(days=30)).isoformat()
    items = []
    for s in rows(db, f"""SELECT * FROM tdr_ai_systems WHERE lifecycle<>'retired' AND (owner IN ({marks})
            OR technical_owner IN ({marks})) ORDER BY code""", (*names, *names)):
        g = [x for x in gaps(db, s) if x["severity"] in ("critical", "high")]
        due = s["review_date"] and str(s["review_date"])[:10] <= soon
        if g or due:
            items.append({"id": s["id"], "code": s["code"], "title": s["name"],
                          "detail": g[0]["text"] if g else f"Gözden geçirme {str(s['review_date'])[:10]}"})
    review = [{"id": s["id"], "code": s["code"], "title": s["name"], "risk_class": s["risk_class"],
               "classified_by": s["classified_by"]}
              for s in rows(db, "SELECT * FROM tdr_ai_systems WHERE classification_status='pending' ORDER BY classified_at")
              if can_review(principal, s)]
    return {"ai_systems": items, "ai_classifications_to_review": review}


def health_checks(db, check, count, readable=lambda name: True):
    if not readable("ai_systems"):
        return []
    population = count(db, "SELECT COUNT(*) AS n FROM tdr_ai_systems WHERE lifecycle<>'retired'")
    active = rows(db, "SELECT * FROM tdr_ai_systems WHERE lifecycle<>'retired' ORDER BY code")
    found = {k: [] for k in ("unassessed", "prohibited", "oversight", "activity")}
    for s in active:
        keys = {g["key"] for g in gaps(db, s) if not g.get("applies_from")}     # KVY-AN-42: tarihi gelmemiş yükümlülük
        for k in found:
            if k in keys or (k == "oversight" and "automated" in keys):
                found[k].append({"id": s["id"], "code": s["code"], "title": s["name"]})
    return [
        check("ai_prohibited", "Yasaklı uygulama olarak sınıflanan ve kullanımdan kalkmamış yapay zekâ sistemleri",
              "AB Yapay Zekâ Tüzüğü md. 5'teki uygulamalar 2 Şubat 2025'ten beri yasaktır; en yüksek idari para cezası bu gruptadır.",
              "critical", found["prohibited"], "ai_systems", link="ai", population=population),
        check("ai_unassessed", "Risk sınıfı belirlenmemiş yapay zekâ sistemleri",
              "Sınıf belirlenmeden yükümlülükler (insan gözetimi, şeffaflık, kayıt, FRIA) bilinemez.",
              "medium", found["unassessed"], "ai_systems", link="ai", population=population),
        check("ai_oversight", "İnsan gözetimi tanımlanmamış yüksek riskli veya otomatik karar veren yapay zekâ sistemleri",
              "Yüksek riskli sistemde insan gözetimi zorunludur (Tüzük md. 14, 26); kişi hakkında otomatik kararda itiraz ve insan "
              "müdahalesi hakkı vardır (KVKK md. 11, GDPR Art. 22).", "high", found["oversight"], "ai_systems", link="ai",
              population=population),
        check("ai_personal_no_activity", "Kişisel veri işleyip işleme envanterinde olmayan yapay zekâ sistemleri",
              "Yapay zekâ sisteminin kişisel veri işlemesi de bir işleme faaliyetidir; amaç ve hukuki sebep envanterde olmalı.",
              "high", found["activity"], "ai_systems", link="ai", population=population),
    ]


def register(app):
    app.route("GET", API + "/datagov/ai", overview)
    app.route("GET", API + "/datagov/ai/export", export)
    app.route("GET", API + "/ai_systems/{id}/context", context)
    app.route("POST", API + "/ai_systems/{id}/classify", classify_route)
    app.route("POST", API + "/ai_systems/{id}/classification-review", review_route)
    app.route("POST", API + "/ai_systems/{id}/tables", tables_route)
    app.route("GET", API + "/data_tables/{id}/ai-systems", table_systems)


def _register_policy_rules():                      # PLT-AN-20, K-062: her parametrenin doğrulayıcısı vardır
    from .core import POLICY_RULES, choice_rule
    POLICY_RULES["ai.classification_approval"] = choice_rule(("derogation", "all", "none"), "Onay kapsamı")
    POLICY_RULES["ai.act_timeline"] = _timeline_rule


def _timeline_rule(value):
    if not isinstance(value, list) or not 1 <= len(value) <= 20:
        raise crud.Invalid("Uygulama takvimi 1–20 maddelik liste olmalı")
    for item in value:
        if not isinstance(item, dict) or set(item) - {"date", "scope", "text"}:
            raise crud.Invalid("Takvimin her maddesi yalnızca date, scope ve text alanlarını taşıyan nesne olmalı")
        try:
            date.fromisoformat(str(item.get("date")))
        except ValueError:
            raise crud.Invalid("Takvimdeki her tarih YYYY-AA-GG biçiminde olmalı") from None
        if item.get("scope") not in (None, *TIMELINE_SCOPES):
            raise crud.Invalid(f"Takvim kapsamı şunlardan biri olmalı: {', '.join(TIMELINE_SCOPES)}")
        if not isinstance(item.get("text"), str) or not 5 <= len(item["text"].strip()) <= 300:
            raise crud.Invalid("Takvimin her maddesinde 5–300 karakter açıklama olmalı")


_register_policy_rules()
