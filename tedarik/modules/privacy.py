"""Veri yönetişimi Faz 2 — KVKK ve sınıflandırma (K-029). `datagov` modülünün parçasıdır.

- Kişisel veri keşfi: kolon adı, iş adı, kaynaktaki açıklama ve bağlı terim; kategori sözlüğü (anahtar kelimeler) veri
  yönetişimi ofisince düzenlenir. Örnek değer doğrulaması (TCKN, IBAN, kart, e-posta, telefon, IP) verinin bulunduğu yerde
  çalışır (tarayıcı veya `python -m tedarik.pii`); platforma yalnızca sayılar gelir. Sonuç öneridir; veri yöneticisi
  kabul eder veya reddeder. Kabul edilen kategori kolona işlenir, kolonun gizlilik sınıfı en az politikadaki düzeye çıkar.
- İşleme envanteri (VERBİS): faaliyet, amaç, hukuki sebep (KVKK md. 5; özel nitelikli için md. 6), kategoriler, ilgili kişi
  grupları, alıcılar, yurt dışı aktarım (md. 9), saklama kuralı, tedbirler, aydınlatma metni; kolon ve tablolara bağlı;
  veri işleyen tedarikçiler. Eksikler kural olarak hesaplanır.
- Saklama ve imha: kurallar (süre, başlangıç olayı, yöntem, dayanak); periyodik imha en çok politikadaki ay aralığıyla
  (yönetmelik: 6 ay), tamamlanan imha kaydı değiştirilemez.
- Veri varlığı risk puanı: hassasiyet × hacim (etki) ve yönetişim açıkları (olasılık); risk kaydına aktarılabilir.
- Veri talepleri (erişim, maskeleme, anonimleştirme, takma ad, veri çıkarma): talep eden onaylayamaz; kişisel veri için işleme
  faaliyeti (amaç ve hukuki sebep) zorunludur; onayı veri sahibi, uygulamayı teknik sorumlu yapar.
- İlgili kişi başvuruları (md. 11/13): en geç 30 gün; gecikme işaretlenir.
- Veri koruma etki değerlendirmesi (VKED): hazırlayan onaylayamaz.
- KVKK ihlal kaydına etkilenen veri varlıkları bağlanır; kategoriler ve özel nitelik bilgisi önerilir.
"""
import csv
import io
import json
import re
from collections import Counter, OrderedDict
from datetime import date, datetime, timedelta, timezone

from .. import audit, auth as authz, crud, people
from ..db import fold, one, rows, utcnow
from ..http import API, Raw
from ..labels import CHOICES
from ..schema import RESOURCES, Resource, fk
from . import reminder
from .core import POLICY_RULES, policy
from .datagov import COLUMNS, EFF_OWNER, EFFECTIVE, M, SOURCES, TABLES, TERMS, _effective, _ids, _me, _qualified, _same, _writable

PRIVACY_ROLES = {"ADMIN", "SUPPLIER_MANAGER"}
LEGAL_BASES = ("explicit_consent", "law", "vital_interest", "contract", "legal_obligation", "made_public", "legal_claims",
               "legitimate_interest")
SPECIAL_BASES = ("explicit_consent", "law", "vital_interest", "made_public", "legal_claims", "health_services",
                 "employment_social_security", "foundation_members")
TRANSFER = ("none", "adequacy", "standard_contract", "bcr", "undertaking", "incidental")
CLASS_ORDER = {"public": 0, "internal": 1, "confidential": 2, "restricted": 3}

DEFAULT_POLICIES = {
    "privacy.min_class_personal": ("confidential", "Kişisel veri kolonunun en düşük gizlilik sınıfı (kabul edilen öneri sınıfı yükseltir)."),
    "privacy.min_class_special": ("restricted", "Özel nitelikli kişisel veri kolonunun en düşük gizlilik sınıfı."),
    "privacy.sample_threshold": (0.6, "Örnek doğrulamada öneri için geçerli değer oranı (0–1)."),
    "privacy.disposal_interval_months": (6, "Periyodik imha aralığı (ay). Yönetmelik üst sınırı 6 aydır (1–6)."),
    "privacy.disposal_failed_action_days": (30, "Yapılamayan imha kalemi için açılan düzeltici faaliyetin süresi (gün, 1–180)."),
    "privacy.subject_text_checks": (["tckn", "iban", "card", "email", "phone"],
                                    "İlgili kişi başvurusunun içerik, kişi referansı ve yanıt özetinde engellenen kişisel veri "
                                    "türleri (tckn, iban, card, email, phone, ipv4, ipv6, passport, plate). Boş liste denetimi "
                                    "kapatır."),
    "privacy.discovery_on_import": (True, "Katalog içe aktarımı veya toplayıcı gönderimi bitince o kaynakta kişisel veri keşfi "
                                          "kendiliğinden çalışır (yalnızca öneri üretir; karar veri yöneticisinindir). "
                                          "false: keşif yalnızca elle çalışır (KVY-AN-01)."),
    "privacy.disposal_completion_control": ("four_eyes", "Periyodik imhayı tamamlama denetimi: four_eyes (tamamlayan, imha "
                                                         "kaydının sorumlusu ve kalem sonuçlarını giren kişilerden farklıdır), "
                                                         "evidence (imha tutanağı kanıt olarak bağlanmalı), both (ikisi), "
                                                         "none (denetim yok) (KVY-AN-10)."),
    "privacy.request_end_kinds": (["access", "extract"], "Bitiş tarihi zorunlu veri talebi türleri. Bitişte teknik sorumluya "
                                                         "erişimi geri alma (veya kopyayı silme) görevi düşer (KVY-AN-18)."),
    "privacy.request_methods": ({"access": ["role_grant"], "extract": ["secure_copy"],
                                 "masking": ["substitution", "static_masking", "dynamic_masking", "tokenization"],
                                 "anonymization": ["aggregation", "generalization", "suppression", "perturbation"],
                                 "pseudonymization": ["tokenization", "salted_hash", "encryption"],
                                 "erasure": ["deletion", "destruction", "anonymization"], "rectification": ["correction"]},
                                "Veri talebi türü başına yeterli sayılan uygulama yöntemleri. Talep uygulanırken yöntem bu "
                                "listeden seçilir; listede olmayan yöntem (ör. anonimleştirmede maskeleme) kabul edilmez "
                                "(KVY-AN-18)."),
    "privacy.dpia_review_months": (12, "Onaylanan VKED'nin gözden geçirme aralığı (ay, 1–36). Onayda gözden geçirme tarihi "
                                       "bu aralıkla hesaplanır (KVY-AN-30)."),
    "privacy.dpia_residual_risk": ({"high": {"likelihood": 3, "impact": 4}, "critical": {"likelihood": 4, "impact": 5}},
                                   "Artık riski bu düzeylerde olan VKED onaylanınca kurumsal risk kaydı açılır; değer açılacak "
                                   "riskin olasılık ve etkisidir (1–5). Boş sözlük risk kaydını kapatır (KVY-AN-30)."),
    "privacy.subject_request_days": (30, "İlgili kişi başvurusunun yanıt süresi (gün). KVKK md. 13: en geç 30 gün."),
    "privacy.transfer_notice_business_days": (5, "Standart sözleşmenin Kurula bildirim süresi (iş günü)."),
    "privacy.holidays": ([], "İş günü hesabında atlanan resmî tatil günleri (YYYY-AA-GG listesi; ör. "
                             "[\"2027-01-01\", \"2027-04-23\"]). Hafta sonu zaten atlanır."),
    "privacy.risk_volume_buckets": ([1000, 100000, 1000000, 10000000], "Satır sayısına göre hacim puanı sınırları (1–5)."),
}

CATEGORIES = Resource("personal_data_categories", "Kişisel Veri Kategorileri", {
    "name": "TEXT NOT NULL UNIQUE", "special": "INTEGER NOT NULL DEFAULT 0", "description": "TEXT", "keywords": "TEXT",
    "weak_keywords": "TEXT", "active": "INTEGER NOT NULL DEFAULT 1", "sort": "INTEGER", "created_at": "TIMESTAMP NOT NULL",
    "updated_at": "TIMESTAMP"}, module=M, write="manage", search=("name", "keywords"))
SUBJECT_GROUPS = Resource("data_subject_groups", "İlgili Kişi Grupları", {
    "name": "TEXT NOT NULL UNIQUE", "description": "TEXT", "active": "INTEGER NOT NULL DEFAULT 1",
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"}, module=M, write="manage", search=("name",))
Resource("column_categories", "Kolon kişisel veri kategorisi", {
    "column_id": fk("data_columns"), "category_id": fk("personal_data_categories"), "source": "TEXT NOT NULL DEFAULT 'manual'",
    "created_by": "TEXT", "created_at": "TIMESTAMP NOT NULL"}, module=M, unique=(("column_id", "category_id"),), api=(), search=())
SUGGESTIONS = Resource("pii_suggestions", "Kişisel Veri Önerileri", {
    "column_id": fk("data_columns"), "category_id": fk("personal_data_categories"), "confidence": "REAL NOT NULL",
    "method": "TEXT NOT NULL", "evidence": "TEXT", "status": "TEXT NOT NULL DEFAULT 'pending'", "decided_by": "TEXT",
    "decided_at": "TIMESTAMP", "decision_note": "TEXT", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, api=("list", "get"), unique=(("column_id", "category_id"),), search=("evidence",), write="manage",
    enums={"method": ("name", "description", "term", "sample", "lineage"), "status": ("pending", "accepted", "rejected")})

RETENTION = Resource("retention_rules", "Saklama ve İmha Kuralları", {
    "code": "TEXT UNIQUE", "name": "TEXT NOT NULL", "category_id": fk("personal_data_categories", False),
    "legal_reference": "TEXT", "period_value": "INTEGER NOT NULL", "period_unit": "TEXT NOT NULL DEFAULT 'year'",
    "trigger_event": "TEXT NOT NULL", "disposal_method": "TEXT NOT NULL DEFAULT 'deletion'", "owner": "TEXT",
    "description": "TEXT", "active": "INTEGER NOT NULL DEFAULT 1", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="SS", write="manage", search=("code", "name", "legal_reference"),
    enums={"period_unit": ("day", "month", "year"), "disposal_method": ("deletion", "destruction", "anonymization")})

ACTIVITIES = Resource("processing_activities", "İşleme Faaliyetleri (VERBİS)", {
    "code": "TEXT UNIQUE", "name": "TEXT NOT NULL", "purpose": "TEXT NOT NULL", "description": "TEXT",
    "process_id": fk("processes", False), "org_unit_id": fk("org_units", False), "domain_id": fk("data_domains", False),
    "owner": "TEXT", "legal_basis": "TEXT", "special_legal_basis": "TEXT", "legal_basis_note": "TEXT", "recipients": "TEXT",
    "foreign_transfer": "INTEGER NOT NULL DEFAULT 0", "transfer_countries": "TEXT", "transfer_mechanism": "TEXT",
    "transfer_signed_on": "DATE", "transfer_notified_on": "DATE", "retention_rule_id": fk("retention_rules", False),
    "security_measures": "TEXT", "notice_document_id": fk("documents", False), "profiling": "INTEGER NOT NULL DEFAULT 0",
    "large_scale": "INTEGER NOT NULL DEFAULT 0", "new_technology": "INTEGER NOT NULL DEFAULT 0",
    "status": "TEXT NOT NULL DEFAULT 'draft'", "review_date": "DATE", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="IF", write="write", search=("code", "name", "purpose"),
    enums={"legal_basis": LEGAL_BASES, "special_legal_basis": SPECIAL_BASES, "transfer_mechanism": TRANSFER,
           "status": ("draft", "active", "retired")})
for _name, _col, _target in (("processing_categories", "category_id", "personal_data_categories"),
                             ("processing_subjects", "subject_group_id", "data_subject_groups"),
                             ("processing_columns", "column_id", "data_columns"), ("processing_tables", "table_id", "data_tables")):
    Resource(_name, "İşleme faaliyeti eşlemesi", {"activity_id": fk("processing_activities"), _col: fk(_target)},
             module=M, unique=(("activity_id", _col),), api=(), search=())
Resource("processing_processors", "Veri işleyen / alıcı tedarikçi", {
    "activity_id": fk("processing_activities"), "supplier_id": fk("suppliers"), "role": "TEXT NOT NULL DEFAULT 'processor'",
    "dpa_signed": "INTEGER NOT NULL DEFAULT 0", "contract_id": fk("contracts", False), "note": "TEXT"},
    module=M, unique=(("activity_id", "supplier_id"),), api=(), search=(),
    enums={"role": ("processor", "joint_controller", "recipient")})

DPIAS = Resource("dpias", "Veri Koruma Etki Değerlendirmeleri", {
    "code": "TEXT UNIQUE", "activity_id": fk("processing_activities"), "title": "TEXT NOT NULL", "necessity": "TEXT",
    "risks": "TEXT", "measures": "TEXT", "residual_risk": "TEXT", "decision": "TEXT", "status": "TEXT NOT NULL DEFAULT 'draft'",
    "prepared_by": "TEXT", "last_edited_by": "TEXT", "submitted_by": "TEXT", "submitted_at": "TIMESTAMP", "approver": "TEXT",
    "approved_at": "TIMESTAMP", "review_note": "TEXT", "review_date": "DATE", "activity_snapshot": "TEXT",
    "risk_id": fk("supplier_risks", False), "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="VKED", write_roles=PRIVACY_ROLES, search=("code", "title"),
    readonly=("status", "prepared_by", "last_edited_by", "submitted_by", "submitted_at", "approver", "approved_at",
              "review_note", "review_date", "activity_snapshot", "risk_id"),
    enums={"residual_risk": ("low", "medium", "high", "critical"),
           "decision": ("proceed", "proceed_with_measures", "do_not_proceed"),
           "status": ("draft", "in_review", "approved", "rejected")})

DISPOSALS = Resource("disposal_runs", "Periyodik İmha", {
    "code": "TEXT UNIQUE", "title": "TEXT NOT NULL", "planned_date": "DATE NOT NULL", "owner": "TEXT",
    "status": "TEXT NOT NULL DEFAULT 'planned'", "summary": "TEXT", "evidence_id": fk("evidence", False),
    "performed_by": "TEXT", "completed_at": "TIMESTAMP", "cancel_reason": "TEXT", "cancelled_by": "TEXT",
    "cancelled_at": "TIMESTAMP", "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="IMH", code_yearly=True, write="manage", search=("code", "title"),
    readonly=("status", "performed_by", "completed_at", "cancel_reason", "cancelled_by", "cancelled_at"),
    locked_when="OLD.status IN ('completed', 'cancelled')",
    enums={"status": ("planned", "in_progress", "completed", "cancelled")})
DISPOSAL_ITEMS = Resource("disposal_items", "Periyodik imha kalemleri", {
    "run_id": fk("disposal_runs"), "table_id": fk("data_tables"), "rule_id": fk("retention_rules", False),
    "method": "TEXT", "outcome": "TEXT NOT NULL DEFAULT 'pending'", "record_count": "INTEGER", "note": "TEXT",
    "action_id": fk("grc_actions", False), "updated_by": "TEXT", "updated_at": "TIMESTAMP"},
    module=M, api=("list", "get", "update"), unique=(("run_id", "table_id"),), write="manage", search=("note",),
    readonly=("run_id", "table_id", "updated_by", "action_id"),
    locked_when="(SELECT status FROM tdr_disposal_runs WHERE id = OLD.run_id) IN ('completed', 'cancelled')",
    enums={"method": ("deletion", "destruction", "anonymization"), "outcome": ("pending", "done", "not_needed", "failed")})

REQUEST_KINDS = ("access", "extract", "masking", "anonymization", "pseudonymization", "erasure", "rectification")
FULFILLMENT_METHODS = ("role_grant", "secure_copy", "substitution", "static_masking", "dynamic_masking", "tokenization",
                       "salted_hash", "encryption", "aggregation", "generalization", "suppression", "perturbation",
                       "deletion", "destruction", "anonymization", "correction")
REQUESTS = Resource("data_requests", "Veri Talepleri", {
    "code": "TEXT UNIQUE", "kind": "TEXT NOT NULL", "table_id": fk("data_tables"), "org_unit_id": fk("org_units", False),
    "purpose": "TEXT NOT NULL", "activity_id": fk("processing_activities", False), "environment": "TEXT",
    "access_until": "DATE", "requested_by": "TEXT", "status": "TEXT NOT NULL DEFAULT 'requested'", "approver": "TEXT",
    "decided_at": "TIMESTAMP", "decision_note": "TEXT", "fulfilled_by": "TEXT", "fulfilled_at": "TIMESTAMP",
    "fulfillment_method": "TEXT", "fulfillment_note": "TEXT", "revoked_by": "TEXT", "revoked_at": "TIMESTAMP",
    "revocation_note": "TEXT", "subject_request_id": fk("subject_requests", False),
    "created_at": "TIMESTAMP NOT NULL", "updated_at": "TIMESTAMP"},
    module=M, code_prefix="VT", code_yearly=True, write="write", search=("code", "purpose"),
    readonly=("requested_by", "status", "approver", "decided_at", "decision_note", "fulfilled_by", "fulfilled_at",
              "fulfillment_method", "fulfillment_note", "revoked_by", "revoked_at", "revocation_note", "subject_request_id"),
    enums={"kind": REQUEST_KINDS, "fulfillment_method": FULFILLMENT_METHODS,
           "status": ("requested", "approved", "rejected", "fulfilled", "revoked", "cancelled")})
Resource("data_request_columns", "Talep edilen kolonlar", {"request_id": fk("data_requests"), "column_id": fk("data_columns")},
         module=M, unique=(("request_id", "column_id"),), api=(), search=())

SUBJECT_REQUESTS = Resource("subject_requests", "İlgili Kişi Başvuruları", {
    "code": "TEXT UNIQUE", "received_on": "DATE NOT NULL", "channel": "TEXT NOT NULL DEFAULT 'email'",
    "request_type": "TEXT NOT NULL", "subject_group_id": fk("data_subject_groups", False), "subject_reference": "TEXT",
    "identity_verified": "INTEGER NOT NULL DEFAULT 0", "description": "TEXT NOT NULL", "owner": "TEXT NOT NULL",
    "due_date": "DATE", "status": "TEXT NOT NULL DEFAULT 'received'", "response_date": "DATE", "response_summary": "TEXT",
    "date_change_reason": "TEXT", "anonymized_at": "TIMESTAMP", "created_by": "TEXT", "created_at": "TIMESTAMP NOT NULL",
    "updated_at": "TIMESTAMP"},
    module=M, code_prefix="IKB", code_yearly=True, write_roles=PRIVACY_ROLES, read_roles=PRIVACY_ROLES | {"AUDITOR"},
    search=("code", "subject_reference"), readonly=("due_date", "created_by", "anonymized_at"),
    locked_when="OLD.status IN ('answered', 'rejected')",
    # K-072 (KVY-AN-23): saklama süresi dolan kapalı başvurunun kişisel alanları bir kez anonimleştirilebilir; durum, kod ve
    # tarihler değişmez
    unlock_when="OLD.anonymized_at IS NULL AND NEW.anonymized_at IS NOT NULL AND NEW.status = OLD.status "
                "AND NEW.code = OLD.code AND NEW.received_on = OLD.received_on AND NEW.request_type = OLD.request_type",
    enums={"channel": ("email", "kep", "mail", "notary", "web", "in_person", "other"),
           "request_type": ("info", "access", "purpose", "recipients", "rectification", "erasure", "notify_third_parties",
                            "objection", "compensation", "other"),
           "status": ("received", "in_progress", "answered", "rejected")})
Resource("subject_request_tables", "Başvuruda incelenen veri varlıkları", {
    "request_id": fk("subject_requests"), "table_id": fk("data_tables")},
    module=M, unique=(("request_id", "table_id"),), api=(), search=())

Resource("breach_data_tables", "İhlalden etkilenen veri varlıkları", {
    "breach_id": fk("privacy_breaches"), "table_id": fk("data_tables"), "created_by": "TEXT", "created_at": "TIMESTAMP NOT NULL"},
    module=M, unique=(("breach_id", "table_id"),), api=(), search=())
Resource("risk_data_tables", "Riskle ilişkili veri varlıkları", {
    "risk_id": fk("supplier_risks"), "table_id": fk("data_tables"), "created_at": "TIMESTAMP NOT NULL"},
    module=M, unique=(("risk_id", "table_id"),), api=(), search=())

def _today():
    return date.today().isoformat()


def _day(value):
    return str(value)[:10] if value else None


def _notify(db, *args, **kw):
    from .. import notify
    return notify.enqueue(db, *args, **kw)


def _can_read(principal, res):
    return principal.role != "MACHINE" and (not res.read_roles or principal.role in res.read_roles)


def _scope_unit(db, record):
    return {record.get("org_unit_id")}


ACTIVITIES.scope = _scope_unit
REQUESTS.scope = _scope_unit


# ------------------------------------------------------------------ başlangıç verisi

CATEGORY_SEED = [
    ("Kimlik", 0, "Ad, soyad, T.C. kimlik numarası, doğum tarihi ve yeri, cinsiyet, uyruk, medeni hal, imza.",
     "tckn,tc_kimlik,tc_no,tcno,kimlik,kimlik_no,kimlikno,national_id,identity,identity_no,nufus,pasaport,passport,ehliyet,"
     "dogum,dogum_tarihi,birth,birthdate,birth_date,dob,gbdat,cinsiyet,gender,gendercode,gesch,uyruk,nationality,natio,"
     "medeni,medeni_hal,famst,marital,ad_soyad,adsoyad,fullname,full_name,firstname,first_name,lastname,last_name,soyad,"
     "soyadi,surname,vorna,nachn,stcd1", "ad,adi,isim,name,name1,name2"),
    ("İletişim", 0, "Telefon, e-posta, adres, KEP adresi.",
     "telefon,tel,telf,telf1,phone,telephone,telephone1,mobile,mobilephone,mobile_phone,cep,cep_telefonu,gsm,eposta,e_posta,"
     "email,emailaddress,emailaddress1,e_mail,smtp_addr,adres,address,address1,stras,sokak,posta_kodu,postcode,kep",
     "mail,fax,pstlz,zip"),
    ("Lokasyon", 0, "Konum ve hareket bilgisi.", "konum,location,lokasyon,latitude,longitude,gps,koordinat,coordinate",
     "sehir,city,ilce,ort01,address1_city,lat,lon,lng"),
    ("Özlük", 0, "Personel numarası, bordro, izin, performans ve özlük dosyası bilgileri.",
     "personel,personel_no,sicil,sicil_no,pernr,employee_id,employeeid,bordro,payroll,maas,salary,ucret,wage,izin,performans",
     "employee,unvan,departman,department"),
    ("Hukuki İşlem", 0, "Dava, icra ve yazışma bilgileri.", "dava,icra,ihtarname,mahkeme,court,lawsuit", ""),
    ("Müşteri İşlem", 0, "Sipariş, fatura, talep ve şikâyet kayıtları.", "sikayet,complaint,talep_gecmisi,siparis_gecmisi",
     "musteri,customer,kunnr,customerid,caller_id,parentcustomerid"),
    ("Fiziksel Mekân Güvenliği", 0, "Giriş-çıkış ve kamera kayıtları.", "giris_cikis,turnike,ziyaretci,visitor,cctv,kamera", ""),
    ("İşlem Güvenliği", 0, "IP adresi, kullanıcı hesabı, erişim ve işlem kayıtları.",
     "ip,ip_adresi,ip_address,ipaddress,mac_address,user_name,username,kullanici_adi,login,device_id,cihaz_id",
     "user,kullanici,usnam,log,mac"),
    ("Finans", 0, "IBAN, banka hesabı, kart, gelir ve borç bilgileri.",
     "iban,hesap_no,account_no,banka_hesap,kart_no,card_number,pan,kredi_karti,credit_card", "kart,card,banka,bank,gelir,income"),
    ("Mesleki Deneyim", 0, "Eğitim, sertifika, özgeçmiş.", "diploma,egitim,education,sertifika,ozgecmis,resume", "cv"),
    ("Pazarlama", 0, "Alışveriş geçmişi, kampanya, bülten ve çerez bilgileri.",
     "kampanya,campaign,bulten,newsletter,abonelik,subscription,cerez,cookie,ilgi_alani,leadsourcecode", "segment,anket,survey"),
    ("Görsel ve İşitsel Kayıtlar", 0, "Fotoğraf, video ve ses kaydı.",
     "foto,fotograf,photo,image,resim,video,ses_kaydi,voice,recording", ""),
    ("Sağlık Bilgileri", 1, "Sağlık durumu, engellilik, kan grubu, tanı ve rapor bilgileri.",
     "saglik,health,medical,tibbi,tani,diagnosis,hastalik,illness,engelli,disability,kan_grubu,blood_type", ""),
    ("Biyometrik Veri", 1, "Parmak izi, yüz tanıma, retina.", "biyometrik,biometric,parmak_izi,fingerprint,yuz_tanima,face_id,iris,retina", ""),
    ("Genetik Veri", 1, "Genetik ve DNA bilgisi.", "genetik,genetic,dna", ""),
    ("Ceza Mahkûmiyeti ve Güvenlik Tedbirleri", 1, "Adli sicil ve mahkûmiyet bilgisi.", "sabika,adli_sicil,criminal,mahkumiyet", "ceza"),
    ("Din, Mezhep ve Felsefi İnanç", 1, "", "din,religion,mezhep,inanc,belief", ""),
    ("Irk ve Etnik Köken", 1, "", "irk,race,etnik,ethnic", ""),
    ("Siyasi Düşünce", 1, "", "siyasi,political,parti_uyeligi", ""),
    ("Dernek, Vakıf ve Sendika Üyeliği", 1, "", "sendika,union_member,dernek,vakif", ""),
    ("Cinsel Hayat", 1, "", "cinsel,sexual", ""),
    ("Kılık ve Kıyafet", 1, "", "kilik_kiyafet,kiyafet", ""),
]
SUBJECT_SEED = ["Çalışan", "Çalışan Adayı", "Stajyer", "Müşteri", "Potansiyel Müşteri", "Tedarikçi Yetkilisi",
                "Tedarikçi Çalışanı", "Ziyaretçi", "Hissedar / Ortak", "Veli / Vasi / Temsilci", "İş Ortağı Yetkilisi",
                "Ürün veya Hizmet Kullanıcısı"]
DETECTORS = {"tckn": ("T.C. kimlik numarası", "Kimlik"), "iban": ("IBAN", "Finans"), "card": ("kart numarası", "Finans"),
             "email": ("e-posta adresi", "İletişim"), "phone": ("telefon numarası", "İletişim"),
             "ipv4": ("IP adresi", "İşlem Güvenliği"), "ipv6": ("IPv6 adresi", "İşlem Güvenliği"),     # KVY-AN-04 (K-072)
             "passport": ("pasaport numarası", "Kimlik"), "plate": ("araç plakası", "Fiziksel Mekân Güvenliği")}


def seed(db):
    now = utcnow()
    for order, (name, special, desc, strong, weak) in enumerate(CATEGORY_SEED):
        db.execute("""INSERT INTO tdr_personal_data_categories (name, special, description, keywords, weak_keywords, active,
            sort, created_at) VALUES (?,?,?,?,?,1,?,?) ON CONFLICT DO NOTHING""", (name, special, desc, strong, weak, order, now))
    for name in SUBJECT_SEED:
        db.execute("INSERT INTO tdr_data_subject_groups (name, active, created_at) VALUES (?,1,?) ON CONFLICT DO NOTHING",
                   (name, now))
    for code, (value, description) in DEFAULT_POLICIES.items():
        db.execute("INSERT INTO tdr_policies (code, value_json, description) VALUES (?,?,?) ON CONFLICT DO NOTHING",
                   (code, json.dumps(value), description))


# ------------------------------------------------------------------ kişisel veri keşfi

def _tokens(text):
    raw = re.sub(r"(?<=[a-zçğıöşü0-9])(?=[A-ZÇĞİÖŞÜ])", "_", str(text or ""))
    parts = [p for p in re.split(r"[^a-z0-9]+", fold(raw)) if p]
    out = set(parts)
    out |= {p.rstrip("0123456789") for p in parts if p.rstrip("0123456789")}
    return parts, out


def _keywords(text):
    return [k.strip() for k in fold(text or "").replace(" ", "_").split(",") if k.strip()]


def _match(text, keywords):
    parts, tokens = _tokens(text)
    joined = "_" + "_".join(parts) + "_"
    joined_nodigit = "_" + "_".join(p.rstrip("0123456789") or p for p in parts) + "_"
    for k in keywords:
        if k in tokens or ("_" in k and (f"_{k}_" in joined or f"_{k}_" in joined_nodigit)):
            return k
    return None


def categories(db):
    return rows(db, "SELECT * FROM tdr_personal_data_categories WHERE active=1 ORDER BY COALESCE(sort, 1000), name")


def _upsert_suggestion(db, column_id, category_id, confidence, method, evidence, now, counts):
    if one(db, "SELECT 1 AS x FROM tdr_column_categories WHERE column_id=? AND category_id=?", (column_id, category_id)):
        return
    cur = one(db, "SELECT * FROM tdr_pii_suggestions WHERE column_id=? AND category_id=?", (column_id, category_id))
    if cur is None:
        db.execute("""INSERT INTO tdr_pii_suggestions (column_id, category_id, confidence, method, evidence, status, created_at,
            updated_at) VALUES (?,?,?,?,?,'pending',?,?)""", (column_id, category_id, round(confidence, 2), method, evidence[:500], now, now))
        counts["new"] += 1
    elif cur["status"] == "pending" and confidence > float(cur["confidence"]) + 1e-9:
        db.execute("UPDATE tdr_pii_suggestions SET confidence=?, method=?, evidence=?, updated_at=? WHERE id=?",
                   (round(confidence, 2), method, evidence[:500], now, cur["id"]))
        counts["updated"] += 1


def discover(db, source_id=None):
    """Meta veriden öneri üretir. Zayıf anahtar kelime (ör. 'ad', 'name') yalnızca aynı tabloda güçlü bir eşleşme varsa
    öneri olur; böylece ürün adı gibi kolonlar gürültü yapmaz. Daha önce reddedilen öneri yeniden açılmaz."""
    cats = [(c, _keywords(c["keywords"]), _keywords(c["weak_keywords"])) for c in categories(db)]
    term_cats = {r["column_id"]: r for r in rows(db, """SELECT m.column_id, g.category_id, g.personal_data, g.name
        FROM tdr_term_columns m JOIN tdr_glossary_terms g ON g.id=m.term_id WHERE g.category_id IS NOT NULL
        AND g.status<>'retired'""")}
    where, args = ["c.status='active'", "t.status<>'removed'"], []
    if source_id:
        where.append("t.source_id=?")
        args.append(source_id)
    cols = rows(db, f"""SELECT c.id, c.table_id, c.name, c.business_name, c.technical_description, c.personal_data
        FROM tdr_data_columns c JOIN tdr_data_tables t ON t.id=c.table_id WHERE {' AND '.join(where)}
        ORDER BY c.table_id, c.id""", args)
    found = {}                                # column_id -> [(category, confidence, method, evidence, weak)]
    strong_tables = set()
    for col in cols:
        hits = []
        for cat, strong, weak in cats:
            key = _match(col["name"], strong)
            if key:
                hits.append((cat, 0.85, "name", f"Kolon adı '{col['name']}' → '{key}'", False))
                continue
            text = " ".join(x for x in (col["business_name"], col["technical_description"]) if x)
            key = _match(text, strong) if text else None
            if key:
                hits.append((cat, 0.7, "description", f"Açıklama '{text[:60]}' → '{key}'", False))
                continue
            key = _match(col["name"], weak) or (_match(text, weak) if text else None)
            if key:
                hits.append((cat, 0.45, "name", f"Zayıf eşleşme: '{col['name']}' → '{key}'", True))
        term = term_cats.get(col["id"])
        if term:
            cat = next((c for c, _, _ in cats if c["id"] == term["category_id"]), None)
            if cat:
                hits.append((cat, 0.95, "term", f"Bağlı terim '{term['name']}' bu kategoride", False))
        if any(not h[4] for h in hits):
            strong_tables.add(col["table_id"])
        if hits:
            found[col["id"]] = (col["table_id"], hits)
    now, counts = utcnow(), Counter()
    for column_id, (table_id, hits) in found.items():
        best = {}
        for cat, conf, method, evidence, weak in hits:
            if weak and table_id not in strong_tables:
                continue
            if cat["id"] not in best or conf > best[cat["id"]][1]:
                best[cat["id"]] = (cat, conf, method, evidence)
        for cat, conf, method, evidence in best.values():
            _upsert_suggestion(db, column_id, cat["id"], conf, method, evidence, now, counts)
    # Soy kütüğü (K-031): kategorisi belli kolondan doğrudan veya dönüşümle beslenen kolon aynı kategoride önerilir.
    lineage_where = "AND tt.source_id=?" if source_id else ""
    for r in rows(db, f"""SELECT e.target_column_id, cc.category_id, sc.name AS source_column, st.name AS source_table
            FROM tdr_lineage_edges e JOIN tdr_column_categories cc ON cc.column_id=e.source_column_id
            JOIN tdr_data_columns sc ON sc.id=e.source_column_id JOIN tdr_data_tables st ON st.id=e.source_table_id
            JOIN tdr_data_columns tc ON tc.id=e.target_column_id JOIN tdr_data_tables tt ON tt.id=e.target_table_id
            WHERE e.status='active' AND e.kind IN ('direct','transform') AND tc.status='active' {lineage_where}""",
                  (source_id,) if source_id else ()):
        _upsert_suggestion(db, r["target_column_id"], r["category_id"], 0.9, "lineage",
                           f"Soy kütüğü: {r['source_table']}.{r['source_column']} kolonundan geliyor", now, counts)
    return {"scanned_columns": len(cols), "new": counts["new"], "updated": counts["updated"]}


def discovery_run(c):
    authz.require_human(c.principal)
    authz.require(c.principal, "manage")
    source_id = c.body.get("source_id")
    if source_id is not None:
        crud.get(c.db, SOURCES, int(source_id))
    result = discover(c.db, int(source_id) if source_id else None)
    audit.log(c.db, c.principal, "DISCOVER", "data_sources", source_id or 0, result)
    return result


def discover_after_import(db, source_id, principal, via="import"):
    """KVY-AN-01 (K-072): katalog içe aktarımı veya toplayıcı gönderimi bitince keşif o kaynakta kendiliğinden çalışır.
    Yalnızca öneri üretir (kolon değişmez); `privacy.discovery_on_import` false ise çalışmaz. Dönüş: sayılar veya None."""
    if not policy(db, "privacy.discovery_on_import", True):
        return None
    result = discover(db, source_id)
    audit.log(db, principal, "DISCOVER", "data_sources", source_id, {**result, "auto": via})
    return result


def _min_class(db, special):
    return policy(db, "privacy.min_class_special" if special else "privacy.min_class_personal",
                  "restricted" if special else "confidential")


def apply_category(db, column, category, principal, source="manual"):
    """Kategoriyi kolona işler: kişisel veri işareti ve en düşük gizlilik sınıfı."""
    db.execute("INSERT INTO tdr_column_categories (column_id, category_id, source, created_by, created_at) VALUES (?,?,?,?,?) "
               "ON CONFLICT DO NOTHING", (column["id"], category["id"], source, principal.username if principal else "system", utcnow()))
    kind = "special" if category["special"] else "personal"
    sets = {}
    if column["personal_data"] != "special" and column["personal_data"] != kind:
        sets["personal_data"] = kind
    floor = _min_class(db, bool(category["special"]))
    table = one(db, "SELECT classification FROM tdr_data_tables WHERE id=?", (column["table_id"],))
    effective = column["classification"] or (table["classification"] if table else None)
    if CLASS_ORDER.get(effective, -1) < CLASS_ORDER.get(floor, 2):
        sets["classification"] = floor
    if sets:
        db.execute(f"UPDATE tdr_data_columns SET {', '.join(f'{k}=?' for k in sets)}, updated_at=? WHERE id=?",
                   (*sets.values(), utcnow(), column["id"]))
    return sets


def _decide(c, suggestion, accept, note=None):
    column = crud.get(c.db, COLUMNS, suggestion["column_id"])
    _writable(c, COLUMNS, column)
    if suggestion["status"] != "pending":
        raise crud.Conflict("Öneri zaten sonuçlandırılmış")
    now = utcnow()
    changes = {}
    category = crud.get(c.db, CATEGORIES, suggestion["category_id"])
    if accept:
        changes = apply_category(c.db, column, category, c.principal, source="suggestion")
    else:
        note = (note or "").strip()
        if category["special"] and len(note) < 5:
            # KVY-AN-03 (K-059): özel nitelikli veri olasılığı gerekçesiz kapanmaz
            raise crud.Invalid(f"Özel nitelikli kategori ({category['name']}) önerisini reddederken gerekçe yazın")
        note = note or "Kişisel veri değil"
    c.db.execute("UPDATE tdr_pii_suggestions SET status=?, decided_by=?, decided_at=?, decision_note=?, updated_at=? WHERE id=?",
                 ("accepted" if accept else "rejected", c.principal.username, now, (note or "")[:500] or None, now, suggestion["id"]))
    audit.log(c.db, c.principal, "ACCEPT" if accept else "REJECT", "pii_suggestions", suggestion["id"],
              {"column_id": column["id"], "category_id": suggestion["category_id"], "changes": changes})
    return changes


def suggestion_accept(c):
    s = crud.get(c.db, SUGGESTIONS, c.params["id"])
    return {"changes": _decide(c, s, True)}


def suggestion_reject(c):
    s = crud.get(c.db, SUGGESTIONS, c.params["id"])
    _decide(c, s, False, c.body.get("note"))
    return {"ok": True}


def suggestion_bulk(c):
    authz.require_human(c.principal)
    ids = _ids(c.body.get("ids"), "Öneri")
    action = c.body.get("action")
    if action not in ("accept", "reject") or not ids:
        raise crud.Invalid("Öneri seçin ve işlem belirtin")
    out = {"done": 0, "errors": []}
    for sid in ids[:1000]:
        try:
            with c.db.savepoint():
                _decide(c, crud.get(c.db, SUGGESTIONS, sid), action == "accept", c.body.get("note"))
            out["done"] += 1
        except (crud.Invalid, crud.Forbidden, crud.NotFound, crud.Conflict) as exc:
            if len(out["errors"]) < 50:
                out["errors"].append({"id": sid, "message": str(exc)})
    return out


def suggestion_list(c):
    authz.check(c.principal, SUGGESTIONS, "read")
    q = c.query
    where, args = ["c.status='active'"], []
    status = q.get("status") or "pending"
    if status != "all":
        where.append("s.status=?")
        args.append(status)
    if q.get("source_id"):
        where.append("t.source_id=?")
        args.append(int(q["source_id"]))
    if q.get("table_id"):
        where.append("t.id=?")
        args.append(int(q["table_id"]))
    if q.get("min_confidence"):
        where.append("s.confidence >= ?")
        args.append(float(q["min_confidence"]))
    items = rows(c.db, f"""SELECT s.*, k.name AS category_name, k.special, c.name AS column_name, c.business_name,
        c.data_type, c.personal_data, c.classification, t.id AS table_id, t.schema_name, t.name AS table_name,
        sr.id AS source_id, sr.name AS source_name FROM tdr_pii_suggestions s
        JOIN tdr_personal_data_categories k ON k.id=s.category_id JOIN tdr_data_columns c ON c.id=s.column_id
        JOIN tdr_data_tables t ON t.id=c.table_id JOIN tdr_data_sources sr ON sr.id=t.source_id
        WHERE {' AND '.join(where)} ORDER BY sr.name, t.name, s.confidence DESC, c.name LIMIT 1000""", args)
    counts = {r["status"]: r["n"] for r in rows(c.db, "SELECT status, COUNT(*) AS n FROM tdr_pii_suggestions GROUP BY status")}
    return {"items": items, "counts": counts}


def sample_stats(c):
    """Tarayıcıda (veya `python -m tedarik.pii` ile) hesaplanan örnek sayıları: değerler gönderilmez, yalnızca sayılar."""
    table = crud.get(c.db, TABLES, c.params["id"])
    _writable(c, TABLES, table)
    result = apply_sample_stats(c.db, table, c.body.get("columns"), c.principal, c.body.get("sample_size"))
    audit.log(c.db, c.principal, "SAMPLE_STATS", "data_tables", table["id"],
              {"sample_size": c.body.get("sample_size"), "findings": result["findings"]})
    return result


def apply_sample_stats(db, table, columns, principal, sample_size=None):
    """Örnek sayılarından öneri üretir (ekran, `python -m tedarik.pii` ve toplayıcı ortak yolu). Değer almaz."""
    if not isinstance(columns, dict) or not columns or len(columns) > 2000:
        raise crud.Invalid("Kolon istatistikleri bekleniyor")
    threshold = float(policy(db, "privacy.sample_threshold", 0.6))
    cats = {r["name"]: r for r in categories(db)}
    known = {r["name"].lower(): r for r in rows(db, "SELECT id, name FROM tdr_data_columns WHERE table_id=? AND status='active'",
                                                    (table["id"],))}
    now, counts, unknown, findings = utcnow(), Counter(), [], []
    for name, stat in columns.items():
        if not isinstance(stat, dict):
            raise crud.Invalid("Kolon istatistiği geçersiz")
        col = known.get(str(name).strip().lower())
        if col is None:
            unknown.append(str(name)[:80])
            continue
        try:
            non_empty = int(stat.get("non_empty") or 0)
            matches = {str(k): int(v) for k, v in (stat.get("matches") or {}).items()}
        except (TypeError, ValueError):
            raise crud.Invalid("İstatistikler tamsayı olmalı") from None
        if non_empty < 5:
            continue
        for key, hits in matches.items():
            if key not in DETECTORS or hits < 0 or hits > non_empty:
                continue
            ratio = hits / non_empty
            if ratio < threshold:
                continue
            label, cat_name = DETECTORS[key]
            cat = cats.get(cat_name)
            if not cat:
                continue
            evidence = f"Örnek: {non_empty} dolu değerin %{round(100 * ratio)}'i geçerli {label}"
            _upsert_suggestion(db, col["id"], cat["id"], min(0.99, 0.6 + 0.4 * ratio), "sample", evidence, now, counts)
            findings.append({"column": col["name"], "detector": key, "ratio": round(ratio, 3)})
    return {"new": counts["new"], "updated": counts["updated"], "findings": findings, "unknown_columns": unknown[:50]}


def column_categories(c):
    """Kolonun kişisel veri kategorilerini elle belirler (kümeyi değiştirir)."""
    column = crud.get(c.db, COLUMNS, c.params["id"])
    _writable(c, COLUMNS, column)
    ids = _ids(c.body.get("category_ids"), "Kategori")
    cats = {r["id"]: r for r in rows(c.db, f"SELECT * FROM tdr_personal_data_categories WHERE id IN ({','.join('?' * len(ids))})",
                                     ids)} if ids else {}
    if len(cats) != len(ids):
        raise crud.Invalid("Bulunamayan kategori seçildi")
    c.db.execute("DELETE FROM tdr_column_categories WHERE column_id=?", (column["id"],))
    for cid in ids:
        apply_category(c.db, crud.get(c.db, COLUMNS, column["id"]), cats[cid], c.principal)
    # KVY-AN-03 (K-059): işaret kümeden yeniden hesaplanır; özel nitelikli kategori çıkınca işaret düşer
    flag = "special" if any(cats[i]["special"] for i in ids) else ("personal" if ids else "none")
    after = crud.get(c.db, COLUMNS, column["id"])
    if after["personal_data"] != flag and (ids or after["personal_data"] in ("personal", "special")):
        c.db.execute("UPDATE tdr_data_columns SET personal_data=?, updated_at=? WHERE id=?", (flag, utcnow(), column["id"]))
    else:
        flag = after["personal_data"]
    # Gizlilik sınıfı kendiliğinden düşmez (koruma düzeyini düşürmek veri sahibinin kararıdır); işaret düştüğünde yeni
    # tabanın üstünde kalan sınıf ekrana bilgi olarak döner.
    rank = {"none": 0, "personal": 1, "special": 2}
    floor = _min_class(c.db, flag == "special") if flag in ("personal", "special") else None
    kept = after["classification"] if rank.get(flag, 0) < rank.get(column["personal_data"], 0) and after["classification"] \
        and CLASS_ORDER.get(after["classification"], -1) > CLASS_ORDER.get(floor, -1) else None
    c.db.execute("UPDATE tdr_pii_suggestions SET status='accepted', decided_by=?, decided_at=?, updated_at=? WHERE column_id=? "
                 f"AND status='pending' AND category_id IN ({','.join('?' * len(ids)) or 'NULL'})",
                 (c.principal.username, utcnow(), utcnow(), column["id"], *ids))
    audit.log(c.db, c.principal, "CATEGORIES", "data_columns", column["id"],
              {"category_ids": ids, "personal_data": {"from": column["personal_data"], "to": flag}})
    return {"category_ids": ids, "personal_data": flag, "class_kept": kept}


# ------------------------------------------------------------------ işleme envanteri

def _activity_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    if merged.get("foreign_transfer") and merged.get("status") == "active" and not merged.get("transfer_countries"):
        raise crud.Invalid("Yurt dışı aktarımda alıcı ülkeleri yazın")
    for key, label in (("transfer_signed_on", "Sözleşme tarihi"), ("transfer_notified_on", "Kurula bildirim tarihi"),
                       ("review_date", "Gözden geçirme tarihi")):
        value = merged.get(key)
        if value and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(value)[:10]):
            raise crud.Invalid(f"{label} geçerli bir tarih olmalı")
    before, after = (current or {}).get("status"), merged.get("status") or "draft"
    if before != after:                         # KVY-AN-06 (K-059): durum geçişleri iş akışıyla sınırlı
        # açılışta geçmiş (kalkmış) faaliyet de kaydedilebilir (aktarım); kalkmış faaliyet yeniden açılmaz
        allowed = {None: ("draft", "active", "retired"), "draft": ("active", "retired"), "active": ("retired",), "retired": ()}
        if after not in allowed.get(before, ()):
            raise crud.Invalid("Kullanımdan kalkmış faaliyet yeniden açılamaz; yeni faaliyet açın" if before == "retired" else
                               "Etkin faaliyet taslağa dönemez; değişikliği etkin faaliyette yapın")
    if after == "active" and not merged.get("legal_basis"):
        raise crud.Invalid("Etkin faaliyette hukuki sebep boş olamaz (KVKK md. 5)" if before == "active" else
                           "Faaliyeti etkinleştirmeden önce hukuki sebebi seçin (KVKK md. 5)")
    if current is not None and after == "active" and before != "active":
        d = dpia_verdict(db, current["id"])
        if d and d["decision"] == "do_not_proceed":           # KVY-AN-28 (K-059)
            raise crud.Invalid(f"Onaylı VKED ({d['code']}) 'İşleme yapılmamalı' kararı verdi; faaliyet etkinleştirilemez. "
                               "Önlemlerle yeni bir VKED onaylanmadan işleme başlamaz")


def dpia_verdict(db, activity_id):
    """Faaliyetin en son onaylanan VKED'si (karar bu kayıttan okunur; yeni onay eskisinin yerini alır)."""
    return one(db, """SELECT id, code, decision, approved_at, review_date, activity_snapshot FROM tdr_dpias
        WHERE activity_id=? AND status='approved' ORDER BY approved_at DESC, id DESC LIMIT 1""", (activity_id,))


def activity_snapshot(db, a):
    """KVY-AN-30 (K-072): VKED onaylandığı andaki faaliyet ölçütleri; sonradan eklenen risk artırıcı değişiklik bununla
    karşılaştırılır."""
    cats = activity_categories(db, a["id"]) + linked_column_categories(db, a["id"])
    return {"categories": sorted({k["id"] for k in cats}), "special": any(k["special"] for k in cats),
            "foreign_transfer": int(bool(a["foreign_transfer"])), "transfer_mechanism": a["transfer_mechanism"] or None,
            "profiling": int(bool(a["profiling"])), "large_scale": int(bool(a["large_scale"])),
            "new_technology": int(bool(a["new_technology"]))}


def dpia_changes(a, cats, snapshot):
    """Onaylı VKED'nin varsaydığı faaliyete göre risk artıran değişiklikler (yeni kategori, özel nitelik, yurt dışı aktarım
    veya mekanizması, profilleme, büyük ölçek, yeni teknoloji). Anlık görüntüsü olmayan (eski) VKED için boş liste."""
    if not snapshot:
        return []
    try:
        snap = json.loads(snapshot) if isinstance(snapshot, str) else snapshot
    except ValueError:
        return []
    out = []
    new = [k["name"] for k in {k["id"]: k for k in cats}.values() if k["id"] not in set(snap.get("categories") or [])]
    if new:
        out.append("yeni kategori (" + ", ".join(sorted(new)) + ")")
    if any(k["special"] for k in cats) and not snap.get("special"):
        out.append("özel nitelikli veri")
    if a["foreign_transfer"] and not snap.get("foreign_transfer"):
        out.append("yurt dışı aktarım")
    elif a["foreign_transfer"] and (a["transfer_mechanism"] or None) != snap.get("transfer_mechanism"):
        out.append("aktarım mekanizması değişti")
    for key, label in (("profiling", "profilleme / otomatik karar"), ("large_scale", "büyük ölçekli işleme"),
                       ("new_technology", "yeni teknoloji")):
        if a[key] and not snap.get(key):
            out.append(label)
    return out


ACTIVITIES.before_save = _activity_rules


def _holidays(db):
    value = policy(db, "privacy.holidays", [])
    return {str(x)[:10] for x in value} if isinstance(value, list) else set()


def _business_days(start, n, holidays=()):
    """KVY-AN-05: hafta sonu ve `privacy.holidays` politikasındaki resmî tatiller iş günü sayılmaz."""
    d = date.fromisoformat(_day(start))
    added = 0
    while added < n:
        d += timedelta(days=1)
        if d.weekday() < 5 and d.isoformat() not in holidays:
            added += 1
    return d.isoformat()


def transfer_notice_deadline(db, signed_on):
    return _business_days(signed_on, int(policy(db, "privacy.transfer_notice_business_days", 5)), _holidays(db))


PUBLISHED_DOCS = ("published", "active")
# KVY-AN-07 (K-072): tek "DPA eksik" tanımı. Veri işleyen satırında DPA işaretli değilse veya bağlı sözleşme kaydı süresi
# dolmuş ya da feshedilmişse sözleşme yok sayılır. Faaliyet açığı, veri varlığı risk puanı, Tedarikçi 360 ve KVKK md. 12
# göstergesi bu tanımı kullanır. Parametre: bugünün tarihi.
DPA_MISSING_SQL = ("p.role='processor' AND (p.dpa_signed=0 OR EXISTS (SELECT 1 FROM tdr_contracts k WHERE k.id=p.contract_id "
                   "AND (k.status IN ('expired','terminated') OR (k.end_date IS NOT NULL AND k.end_date < ?))))")


def processor_dpa(db, activity_id):
    """Faaliyetin veri işleyenleri ve DPA durumu: ok | missing | expired | unlinked (DPA işaretli, sözleşmeye bağlı değil).
    activity_id None ise tüm faaliyetlerinki (her satırda activity_id)."""
    where, args = ("WHERE p.activity_id=? ", (activity_id,)) if activity_id is not None else ("", ())
    out = rows(db, f"""SELECT p.*, s.code AS supplier_code, s.name AS supplier_name, k.code AS contract_code,
        k.title AS contract_title, k.status AS contract_status, k.end_date AS contract_end FROM tdr_processing_processors p
        JOIN tdr_suppliers s ON s.id=p.supplier_id LEFT JOIN tdr_contracts k ON k.id=p.contract_id
        {where}ORDER BY s.name""", args)
    for p in out:
        expired = p["contract_id"] and (p["contract_status"] in ("expired", "terminated")
                                         or (p["contract_end"] and _day(p["contract_end"]) < _today()))
        p["dpa_state"] = None if p["role"] != "processor" else "missing" if not p["dpa_signed"] else \
            "expired" if expired else "unlinked" if not p["contract_id"] else "ok"
    return out


def activity_categories(db, activity_id):
    return rows(db, """SELECT k.id, k.name, k.special FROM tdr_processing_categories m JOIN tdr_personal_data_categories k
        ON k.id=m.category_id WHERE m.activity_id=? ORDER BY k.sort, k.name""", (activity_id,))


def linked_column_categories(db, activity_id):
    """Faaliyete bağlı kolonlarda (doğrudan veya tablo üzerinden) görülen kategoriler."""
    return rows(db, """SELECT DISTINCT k.id, k.name, k.special FROM tdr_column_categories cc
        JOIN tdr_personal_data_categories k ON k.id=cc.category_id JOIN tdr_data_columns c ON c.id=cc.column_id
        WHERE c.status='active' AND (c.id IN (SELECT column_id FROM tdr_processing_columns WHERE activity_id=?)
        OR c.table_id IN (SELECT table_id FROM tdr_processing_tables WHERE activity_id=?)) ORDER BY k.name""",
                (activity_id, activity_id))


def active_retention_rules(db):
    """KVY-AN-13 (K-061): tek "etkin saklama kuralı" tanımı — kaydın kendisine bağlı ve etkin (active=1) kural.
    Risk puanı, boşluk göstergesi, imha kapsamı ve imha durumu bu tanımı kullanır; pasif kural yok sayılır."""
    return {r["id"] for r in rows(db, "SELECT id FROM tdr_retention_rules WHERE active=1")}


def gap_inputs(db):
    """activity_gaps girdileri tüm faaliyetler için beş sorguda (sağlık kontrolü faaliyet başına sorgu atmaz).
    Her sözlük faaliyet kimliğinden tekil sorgularla aynı biçim ve sıradaki listeye (VKED için tek kayda) gider."""
    def group(items, strip=True):
        out = {}
        for r in items:
            out.setdefault(r.pop("activity_id") if strip else r["activity_id"], []).append(r)
        return out
    verdicts = {}
    for d in rows(db, """SELECT activity_id, id, code, decision, approved_at, review_date, activity_snapshot FROM tdr_dpias
            WHERE status='approved' ORDER BY approved_at DESC, id DESC"""):
        verdicts.setdefault(d.pop("activity_id"), d)
    return {
        "cats": group(rows(db, """SELECT m.activity_id, k.id, k.name, k.special FROM tdr_processing_categories m
            JOIN tdr_personal_data_categories k ON k.id=m.category_id ORDER BY k.sort, k.name""")),
        "subjects": group(rows(db, "SELECT activity_id, subject_group_id FROM tdr_processing_subjects")),
        "observed": group(rows(db, """SELECT DISTINCT x.activity_id, k.id, k.name, k.special FROM (
            SELECT activity_id, column_id FROM tdr_processing_columns
            UNION SELECT pt.activity_id, c.id FROM tdr_processing_tables pt JOIN tdr_data_columns c ON c.table_id=pt.table_id
            ) x JOIN tdr_data_columns c ON c.id=x.column_id AND c.status='active'
            JOIN tdr_column_categories cc ON cc.column_id=c.id JOIN tdr_personal_data_categories k ON k.id=cc.category_id
            ORDER BY k.name""")),
        "processors": group(processor_dpa(db, None), strip=False),
        "verdicts": verdicts}


def activity_gaps(db, a, cats=None, subjects=None, pre=None):
    """Envanter açıkları: her madde kural, açıklama ve önem taşır. pre: gap_inputs(db) (birçok faaliyet birlikte)."""
    if pre is not None:
        cats = pre["cats"].get(a["id"], []) if cats is None else cats
        subjects = pre["subjects"].get(a["id"], []) if subjects is None else subjects
    cats = activity_categories(db, a["id"]) if cats is None else cats
    subjects = rows(db, "SELECT subject_group_id FROM tdr_processing_subjects WHERE activity_id=?", (a["id"],)) \
        if subjects is None else subjects
    observed = pre["observed"].get(a["id"], []) if pre is not None else linked_column_categories(db, a["id"])
    special = any(k["special"] for k in list(cats) + observed)       # bağlı kolonlarda görülen özel nitelik de sayılır
    gaps = []

    def gap(key, text, severity):
        gaps.append({"key": key, "text": text, "severity": severity})
    if not a["legal_basis"]:
        gap("legal_basis", "Hukuki sebep seçilmemiş (KVKK md. 5).", "high")
    elif a["legal_basis"] == "legitimate_interest" and not a["legal_basis_note"]:
        gap("balance_test", "Meşru menfaat dayanağında denge testi açıklaması yok.", "medium")
    if special and not a["special_legal_basis"]:
        gap("special_basis", "Özel nitelikli kişisel veri var, KVKK md. 6 hukuki sebebi seçilmemiş.", "high")
    if not cats:
        gap("categories", "Kişisel veri kategorisi seçilmemiş.", "medium")
    if not subjects:
        gap("subjects", "İlgili kişi grubu seçilmemiş.", "medium")
    if not a["retention_rule_id"]:
        gap("retention", "Saklama süresi (saklama ve imha kuralı) bağlanmamış.", "high")
    elif not one(db, "SELECT 1 AS x FROM tdr_retention_rules WHERE id=? AND active=1", (a["retention_rule_id"],)):
        gap("retention", "Bağlı saklama ve imha kuralı pasif; etkin bir kural bağlayın.", "high")     # KVY-AN-13
    if not a["notice_document_id"]:
        gap("notice", "Aydınlatma metni bağlanmamış (KVKK md. 10).", "medium")
    else:                                          # KVY-AN-07 (K-072): yayımlanmamış metin ilgili kişiye sunulmuş sayılmaz
        doc = one(db, "SELECT code, status FROM tdr_documents WHERE id=?", (a["notice_document_id"],))
        if doc and doc["status"] not in PUBLISHED_DOCS:
            gap("notice", f"Aydınlatma metni ({doc['code']}) yayımlanmamış (durum: "
                f"{_label('documents', 'status', doc['status'])}); yayımlanmış metin bağlayın (KVKK md. 10).", "medium")
    for p in pre["processors"].get(a["id"], []) if pre is not None else processor_dpa(db, a["id"]):
        if p["dpa_state"] == "missing":
            gap("dpa", f"Veri işleyen {p['supplier_name']} ile veri işleme sözleşmesi (DPA) yok (KVKK md. 12/2).", "medium")
        elif p["dpa_state"] == "expired":
            gap("dpa", f"Veri işleyen {p['supplier_name']} için bağlı sözleşme ({p['contract_code']}) geçerli değil "
                "(süresi dolmuş veya feshedilmiş); güncel sözleşmeyi bağlayın.", "medium")
        elif p["dpa_state"] == "unlinked":
            gap("dpa_contract", f"Veri işleyen {p['supplier_name']} için DPA işaretli ama sözleşme kaydına bağlı değil.", "low")
    if a["foreign_transfer"]:
        mech = a["transfer_mechanism"]
        if not mech or mech == "none":
            gap("transfer", "Yurt dışı aktarım var, aktarım mekanizması belirlenmemiş (KVKK md. 9).", "high")
        elif mech == "standard_contract":
            if not a["transfer_signed_on"] or not a["transfer_notified_on"]:
                gap("transfer_notice", "Standart sözleşme imza ve Kurula bildirim tarihleri girilmemiş.", "high")
            else:
                limit = transfer_notice_deadline(db, a["transfer_signed_on"])      # KVY-AN-05: ekranla aynı politika
                if _day(a["transfer_notified_on"]) > limit:
                    gap("transfer_late", f"Standart sözleşme Kurula geç bildirilmiş (son gün {limit}).", "medium")
    if not a["security_measures"]:
        gap("measures", "Teknik ve idari tedbirler yazılmamış (KVKK md. 12).", "low")
    verdict = pre["verdicts"].get(a["id"]) if pre is not None else dpia_verdict(db, a["id"])
    if verdict and verdict["decision"] == "do_not_proceed":       # KVY-AN-28 (K-059): bu karar eksiği kapatmaz
        gap("dpia_do_not_proceed", f"Onaylı VKED ({verdict['code']}) 'İşleme yapılmamalı' kararı verdi"
            + ("; faaliyet etkin, işlemeyi durdurun veya önlemlerle yeni VKED onaylatın." if a["status"] == "active" else "."), "high")
    elif dpia_required(a, list(cats) + observed) and not verdict:
        gap("dpia", "Bu faaliyet için onaylı veri koruma etki değerlendirmesi (VKED) yok.", "medium")
    elif verdict:                                  # KVY-AN-30 (K-072): onaylı VKED süresiz geçerli değildir
        changes = dpia_changes(a, list(cats) + observed, verdict.get("activity_snapshot"))
        if changes:
            gap("dpia_reassess", f"Onaylı VKED'den ({verdict['code']}) sonra faaliyette değişiklik var: {', '.join(changes)}. "
                "VKED'yi yeniden değerlendirin.", "medium")
        if verdict.get("review_date") and _day(verdict["review_date"]) < _today():
            gap("dpia_review", f"Onaylı VKED'nin ({verdict['code']}) gözden geçirme tarihi ({_day(verdict['review_date'])}) "
                "geçti.", "medium")
    if a["review_date"] and _day(a["review_date"]) < _today():
        gap("review", "Gözden geçirme tarihi geçmiş.", "low")
    missing = [k["name"] for k in observed if k["id"] not in {x["id"] for x in cats}]
    if missing:
        gap("categories_mismatch", "Bağlı kolonlarda envanterde olmayan kategori var: " + ", ".join(missing), "medium")
    order = {"high": 0, "medium": 1, "low": 2}
    return sorted(gaps, key=lambda g: order[g["severity"]])


def dpia_required(a, cats):
    return bool(any(k["special"] for k in cats) or a["profiling"] or a["large_scale"] or a["new_technology"] or
                (a["foreign_transfer"] and a["transfer_mechanism"] not in ("adequacy",)))


def activity_context(c):
    authz.check(c.principal, ACTIVITIES, "read")
    db = c.db
    a = crud.get(db, ACTIVITIES, c.params["id"])
    a["categories"] = activity_categories(db, a["id"])
    a["subjects"] = rows(db, """SELECT g.id, g.name FROM tdr_processing_subjects m JOIN tdr_data_subject_groups g
        ON g.id=m.subject_group_id WHERE m.activity_id=? ORDER BY g.name""", (a["id"],))
    a["columns"] = rows(db, """SELECT c.id, c.name, c.business_name, c.personal_data, t.id AS table_id, t.schema_name,
        t.name AS table_name, s.name AS source_name FROM tdr_processing_columns m JOIN tdr_data_columns c ON c.id=m.column_id
        JOIN tdr_data_tables t ON t.id=c.table_id JOIN tdr_data_sources s ON s.id=t.source_id WHERE m.activity_id=?
        ORDER BY s.name, t.name, c.name""", (a["id"],))
    a["tables"] = rows(db, """SELECT t.id, t.schema_name, t.name, t.business_name, s.name AS source_name, t.row_count
        FROM tdr_processing_tables m JOIN tdr_data_tables t ON t.id=m.table_id JOIN tdr_data_sources s ON s.id=t.source_id
        WHERE m.activity_id=? ORDER BY s.name, t.name""", (a["id"],))
    a["processors"] = processor_dpa(db, a["id"])
    a["observed_categories"] = linked_column_categories(db, a["id"])
    a["retention_rule"] = one(db, "SELECT * FROM tdr_retention_rules WHERE id=?", (a["retention_rule_id"],)) if a["retention_rule_id"] else None
    a["notice_document"] = one(db, "SELECT id, code, title, status FROM tdr_documents WHERE id=?", (a["notice_document_id"],)) \
        if a["notice_document_id"] else None
    a["dpias"] = rows(db, "SELECT id, code, title, status, residual_risk, decision, approved_at, review_date, risk_id "
                          "FROM tdr_dpias WHERE activity_id=? ORDER BY id DESC", (a["id"],))
    a["dpia_required"] = dpia_required(a, a["categories"] + a["observed_categories"])
    a["gaps"] = activity_gaps(db, a, a["categories"], a["subjects"])
    if a["transfer_mechanism"] == "standard_contract" and a["transfer_signed_on"]:
        a["transfer_notice_deadline"] = transfer_notice_deadline(db, a["transfer_signed_on"])
    try:
        crud.check_scope(db, ACTIVITIES, c.principal, a)
        a["can_edit"] = authz.can_write(c.principal, ACTIVITIES) and c.principal.auth_type != "api_key"
    except crud.Forbidden:
        a["can_edit"] = False
    return a


LINK_KEYS = {"categories": ("tdr_processing_categories", "category_id", "personal_data_categories"),
             "subjects": ("tdr_processing_subjects", "subject_group_id", "data_subject_groups"),
             "columns": ("tdr_processing_columns", "column_id", "data_columns"),
             "tables": ("tdr_processing_tables", "table_id", "data_tables")}


def activity_links(c):
    a = crud.get(c.db, ACTIVITIES, c.params["id"])
    _writable(c, ACTIVITIES, a)
    changed = {}
    for key, (table, col, target) in LINK_KEYS.items():
        if key not in c.body:
            continue
        ids = _ids(c.body[key], key)
        res = RESOURCES[target]
        if ids and len(rows(c.db, f"SELECT id FROM {res.table} WHERE id IN ({','.join('?' * len(ids))})", ids)) != len(ids):
            raise crud.Invalid(f"{res.label}: bulunamayan kayıt seçildi")
        c.db.execute(f"DELETE FROM {table} WHERE activity_id=?", (a["id"],))
        for target_id in ids:
            c.db.execute(f"INSERT INTO {table} (activity_id, {col}) VALUES (?,?)", (a["id"], target_id))
        changed[key] = ids
    if "processors" in c.body:
        items = c.body["processors"]
        if not isinstance(items, list) or len(items) > 200:
            raise crud.Invalid("Veri işleyen listesi bekleniyor")
        c.db.execute("DELETE FROM tdr_processing_processors WHERE activity_id=?", (a["id"],))
        seen = set()
        for it in items:
            sid = int(it.get("supplier_id") or 0)
            if sid in seen:
                continue
            seen.add(sid)
            crud.get(c.db, RESOURCES["suppliers"], sid)
            role = it.get("role") or "processor"
            if role not in ("processor", "joint_controller", "recipient"):
                raise crud.Invalid("Rol veri işleyen, ortak veri sorumlusu veya alıcı olmalı")
            contract = it.get("contract_id") or None
            if contract is not None:                      # KVY-AN-07 (K-072): DPA sözleşme kaydına (Bölüm 02) bağlanır
                k = one(c.db, "SELECT supplier_id FROM tdr_contracts WHERE id=?", (int(contract),))
                if not k or k["supplier_id"] != sid:
                    raise crud.Invalid("Sözleşme bu tedarikçinin sözleşmesi olmalı")
            c.db.execute("INSERT INTO tdr_processing_processors (activity_id, supplier_id, role, dpa_signed, contract_id, note) "
                         "VALUES (?,?,?,?,?,?)", (a["id"], sid, role, 1 if it.get("dpa_signed") else 0,
                                                  int(contract) if contract else None, (it.get("note") or "")[:500] or None))
        changed["processors"] = sorted(seen)
    if not changed:
        raise crud.Invalid("Değişiklik yok")
    audit.log(c.db, c.principal, "LINK", "processing_activities", a["id"], changed)
    return activity_context(c)


def adopt_observed(c):
    """Bağlı kolonlarda görülen kategorileri faaliyete ekler."""
    a = crud.get(c.db, ACTIVITIES, c.params["id"])
    _writable(c, ACTIVITIES, a)
    added = []
    for k in linked_column_categories(c.db, a["id"]):
        if not one(c.db, "SELECT 1 AS x FROM tdr_processing_categories WHERE activity_id=? AND category_id=?", (a["id"], k["id"])):
            c.db.execute("INSERT INTO tdr_processing_categories (activity_id, category_id) VALUES (?,?)", (a["id"], k["id"]))
            added.append(k["name"])
    audit.log(c.db, c.principal, "LINK", "processing_activities", a["id"], {"categories_added": added})
    return activity_context(c)


VERBIS_HEADERS = ["Kod", "İşleme faaliyeti", "Amaç", "Hukuki sebep (md. 5)", "Hukuki sebep (md. 6)", "Veri kategorileri",
                  "Özel nitelikli", "İlgili kişi grupları", "Alıcı grupları", "Veri işleyenler", "Yurt dışı aktarım",
                  "Ülkeler", "Aktarım mekanizması", "Saklama süresi", "İmha yöntemi", "Teknik ve idari tedbirler",
                  "Aydınlatma metni", "Sorumlu birim", "Sahip", "Durum"]


def _label(resource, name, value):
    if value in (None, ""):
        return ""
    table = CHOICES.get(f"{resource}.{name}") or CHOICES.get(name) or {}
    return table.get(value, value)


def verbis_rows(db):
    out = [VERBIS_HEADERS]
    for a in rows(db, """SELECT a.*, u.name AS unit_name, d.code AS doc_code, d.title AS doc_title FROM tdr_processing_activities a
            LEFT JOIN tdr_org_units u ON u.id=a.org_unit_id LEFT JOIN tdr_documents d ON d.id=a.notice_document_id
            WHERE a.status<>'retired' ORDER BY a.code"""):
        cats = activity_categories(db, a["id"])
        subjects = [r["name"] for r in rows(db, """SELECT g.name FROM tdr_processing_subjects m JOIN tdr_data_subject_groups g
            ON g.id=m.subject_group_id WHERE m.activity_id=? ORDER BY g.name""", (a["id"],))]
        processors = [f"{r['name']} ({_label('processing_processors', 'role', r['role'])})" for r in rows(db, """SELECT s.name,
            p.role FROM tdr_processing_processors p JOIN tdr_suppliers s ON s.id=p.supplier_id WHERE p.activity_id=?""", (a["id"],))]
        rule = one(db, "SELECT * FROM tdr_retention_rules WHERE id=?", (a["retention_rule_id"],)) if a["retention_rule_id"] else None
        out.append([a["code"], a["name"], a["purpose"], _label("processing_activities", "legal_basis", a["legal_basis"]),
                    _label("processing_activities", "special_legal_basis", a["special_legal_basis"]),
                    ", ".join(k["name"] for k in cats), "Evet" if any(k["special"] for k in cats) else "Hayır",
                    ", ".join(subjects), a["recipients"] or "", "; ".join(processors), "Evet" if a["foreign_transfer"] else "Hayır",
                    a["transfer_countries"] or "", _label("processing_activities", "transfer_mechanism", a["transfer_mechanism"]),
                    f"{rule['period_value']} {_label('retention_rules', 'period_unit', rule['period_unit'])} — {rule['trigger_event']}" if rule else "",
                    _label("retention_rules", "disposal_method", rule["disposal_method"]) if rule else "", a["security_measures"] or "",
                    f"{a['doc_code']} {a['doc_title']}" if a["doc_code"] else "", a["unit_name"] or "", a["owner"] or "",
                    _label("processing_activities", "status", a["status"])])
    return out


def verbis_export(c):
    authz.check(c.principal, ACTIVITIES, "read")
    data = verbis_rows(c.db)
    # KVY-AN-08 (K-072): kişisel veri envanterinin dışa aktarımı denetim izine yazılır (yapay zekâ envanteriyle aynı)
    audit.log(c.db, c.principal, "EXPORT", "processing_activities", None,
              {"format": "xlsx" if c.query.get("format") == "xlsx" else "csv", "rows": len(data) - 1})
    if c.query.get("format") == "xlsx":
        from .transfer import _xlsx
        return 200, Raw(_xlsx().make_xlsx(OrderedDict([("Envanter", data)])),
                        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "kisisel-veri-envanteri.xlsx")
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    for row in data:
        writer.writerow([("'" + v) if isinstance(v, str) and v[:1] in ("=", "+", "-", "@") else v for v in row])
    return 200, Raw(("﻿" + buf.getvalue()).encode("utf-8"), "text/csv; charset=utf-8", "kisisel-veri-envanteri.csv")


# ------------------------------------------------------------------ VKED

def _dpia_rules(db, data, current, principal):
    if current is None and principal is not None:
        data["prepared_by"] = principal.username
    if current and principal is not None and current["status"] in ("in_review", "approved"):
        raise crud.Invalid("Onaydaki veya onaylı VKED değiştirilemez; yeni değerlendirme açın")
    if principal is not None:
        data["last_edited_by"] = principal.username        # dört göz son düzenleyeni de dışlar (KVY-AN-29)


DPIAS.before_save = _dpia_rules


def dpia_action(action):
    def handler(c):
        authz.require_human(c.principal)
        authz.check(c.principal, DPIAS, "write")
        d = crud.get(c.db, DPIAS, c.params["id"])
        now = utcnow()
        if action == "submit":
            if d["status"] not in ("draft", "rejected"):
                raise crud.Conflict("VKED taslak değil")
            missing = [label for key, label in (("necessity", "gereklilik ve orantılılık"), ("risks", "riskler"),
                                                ("measures", "önlemler"), ("residual_risk", "artık risk"), ("decision", "karar"))
                       if not d[key]]
            if missing:
                raise crud.Invalid("Onaya göndermeden önce doldurun: " + ", ".join(missing))
            c.db.execute("UPDATE tdr_dpias SET status='in_review', submitted_by=?, submitted_at=?, review_note=NULL, "
                         "updated_at=? WHERE id=?", (c.principal.username, now, now, d["id"]))
        else:
            if d["status"] != "in_review":
                raise crud.Conflict("Onay bekleyen bir VKED değil")
            if {d["prepared_by"], d["last_edited_by"], d["submitted_by"]} & _me(c.principal):
                raise crud.Forbidden("VKED'yi hazırlayan, son düzenleyen veya onaya gönderen onaylayamaz (dört göz)")
            if action == "approve":
                # KVY-AN-30 (K-072): gözden geçirme tarihi ve faaliyetin onay anındaki ölçütleri kayda yazılır
                act = crud.get(c.db, ACTIVITIES, d["activity_id"])
                review = _add_months(date.fromisoformat(_today()), int(policy(c.db, "privacy.dpia_review_months", 12)))
                c.db.execute("UPDATE tdr_dpias SET status='approved', approver=?, approved_at=?, review_date=?, "
                             "activity_snapshot=?, updated_at=? WHERE id=?",
                             (c.principal.username, now, review, json.dumps(activity_snapshot(c.db, act)), now, d["id"]))
                risk = _dpia_residual_risk(c, d, act)
                if risk:
                    c.db.execute("UPDATE tdr_dpias SET risk_id=? WHERE id=?", (risk["id"], d["id"]))
                a = one(c.db, "SELECT id, code, name, owner, status FROM tdr_processing_activities WHERE id=?", (d["activity_id"],))
                if d["decision"] == "do_not_proceed" and a and a["status"] == "active":
                    # KVY-AN-28 (K-059): kayıt gerçeği yansıtır (faaliyet kendiliğinden kalkmaz); sahibe ve hazırlayana bildirilir
                    _notify(c.db, "dpia.do_not_proceed", f"VKED 'İşleme yapılmamalı' dedi: {a['code']} {a['name']}",
                            f"{d['code']} onaylandı. Faaliyet etkin; işlemeyi durdurun ve faaliyeti kullanımdan kaldırın veya "
                            "önlemlerle yeni bir VKED onaylatın.", users=[u for u in (a["owner"], d["prepared_by"]) if u],
                            link=f"#/activity/{a['id']}", object_type="processing_activities", object_id=a["id"])
            else:
                note = (c.body.get("note") or "").strip()
                if len(note) < 5:
                    raise crud.Invalid("İade gerekçesini yazın")
                c.db.execute("UPDATE tdr_dpias SET status='rejected', review_note=?, updated_at=? WHERE id=?", (note, now, d["id"]))
        audit.log(c.db, c.principal, action.upper(), "dpias", d["id"], {"note": c.body.get("note")})
        return crud.get(c.db, DPIAS, d["id"])
    return handler


def _add_months(d, months):
    import calendar
    month = d.month - 1 + months
    y, m = d.year + month // 12, month % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1])).isoformat()


def _dpia_residual_risk(c, d, act):
    """KVY-AN-30 (K-072): artık riski `privacy.dpia_residual_risk` politikasındaki düzeyde olan VKED onaylanınca kurumsal risk
    kaydı açılır (kaynak "VKED"). Olasılık ve etki politikadan; sahibi faaliyet sahibi (yoksa onaylayan)."""
    from .risks import recurrence_ref
    levels = policy(c.db, "privacy.dpia_residual_risk", {}) or {}
    level = levels.get(d["residual_risk"]) if isinstance(levels, dict) else None
    if not level or not c.app.enabled("risks"):
        return None
    risks = RESOURCES["supplier_risks"]
    owner, _problem = people.lookup(c.db, act["owner"]) if act["owner"] else (None, None)
    if not owner and act["owner"] and c.principal.auth_type not in people.STRICT_AUTH:
        owner = act["owner"]
    record = {"title": f"VKED artık riski: {act['code']} {act['name']}"[:300], "category": "privacy",
              "owner": owner or c.principal.username, "likelihood": level["likelihood"], "impact": level["impact"],
              "entity_name": f"İşleme faaliyeti {act['code']} {act['name']}"[:300],
              "cause": f"{d['code']} onaylandı; artık risk {_label('dpias', 'residual_risk', d['residual_risk'])} "
                       f"({_label('dpias', 'decision', d['decision'])}).",
              "risk_event": (d["risks"] or "İlgili kişilerin hak ve özgürlükleri için yüksek risk")[:2000],
              "consequence": ("Alınan önlemler: " + (d["measures"] or "—"))[:2000], "org_unit_id": act["org_unit_id"],
              "origin_ref": recurrence_ref(c.db, f"dpia:{d['id']}")}
    rid = crud.insert(c.db, risks, record, c.principal)
    audit.log(c.db, c.principal, "CREATE", risks.name, rid, {**record, "dpia": d["code"]})
    return crud.get(c.db, risks, rid)


# ------------------------------------------------------------------ saklama ve periyodik imha

def _disposal_rules(db, data, current, principal):
    if current and current["status"] in ("completed", "cancelled"):   # sistem yolları da (veritabanı kilidi ayrıca)
        raise crud.Conflict("Tamamlanan veya iptal edilen imha kaydı değiştirilemez (en az 3 yıl saklanır)")


def _disposal_item_rules(db, data, current, principal):
    run = one(db, "SELECT status FROM tdr_disposal_runs WHERE id=?", ((current or data).get("run_id"),))
    if run and run["status"] in ("completed", "cancelled"):
        raise crud.Conflict("Tamamlanan imha kaydının kalemleri değiştirilemez")
    if principal is not None:
        data["updated_by"] = principal.username
    if data.get("record_count") is not None and data["record_count"] < 0:
        raise crud.Invalid("Kayıt sayısı negatif olamaz")
    merged = {**(current or {}), **data}
    if merged.get("outcome") == "failed" and len(str(merged.get("note") or "").strip()) < 10:
        # KVY-AN-14 (K-059): yapılamayan imha nedeniyle kaydedilir; tamamlamada DÖF açılır
        raise crud.Invalid("İmha yapılamadıysa nedenini not olarak yazın (en az 10 karakter)")


PERIOD_LIMITS = {"day": 36500, "month": 1200, "year": 100}       # en çok 100 yıl


def _retention_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    value, unit = merged.get("period_value"), merged.get("period_unit") or "year"
    if "period_value" in data or "period_unit" in data or current is None:
        if type(value) is not int or not 1 <= value <= PERIOD_LIMITS.get(unit, 100):   # KVY-AN-14 (K-059)
            raise crud.Invalid(f"Saklama süresi 1–{PERIOD_LIMITS.get(unit, 100)} "
                               f"{ {'day': 'gün', 'month': 'ay', 'year': 'yıl'}.get(unit, 'yıl') } arasında tamsayı olmalı")


def _int_rule(low, high, label, hint=""):
    def check(value):
        if type(value) is not int or not low <= value <= high:
            raise crud.Invalid(f"{label} {low}–{high} arasında tamsayı olmalı{hint}")
    return check


def _subject_checks_rule(value):
    from ..pii import DETECTORS
    if not isinstance(value, list) or any(v not in DETECTORS for v in value) or len(set(value)) != len(value):
        raise crud.Invalid("Liste şunlardan oluşmalı: " + ", ".join(DETECTORS))


def _holidays_rule(value):
    """KVY-AN-05: resmî tatil listesi YYYY-AA-GG biçiminde, tekrarsız ve en çok 400 gün."""
    if not isinstance(value, list) or len(value) > 400:
        raise crud.Invalid("Resmî tatiller YYYY-AA-GG biçiminde tarih listesi olmalı (en çok 400 gün)")
    for v in value:
        try:
            ok = isinstance(v, str) and len(v) == 10 and date.fromisoformat(v).isoformat() == v
        except ValueError:
            ok = False
        if not ok:
            raise crud.Invalid(f"Geçersiz tatil günü: {str(v)[:20]} (YYYY-AA-GG biçiminde yazın)")
    if len(set(value)) != len(value):
        raise crud.Invalid("Tatil listesinde aynı gün iki kez var")


RETENTION.before_save = _retention_rules
POLICY_RULES.update({
    "privacy.holidays": _holidays_rule,
    "privacy.disposal_interval_months": _int_rule(1, 6, "Periyodik imha aralığı (ay)", " (imha yönetmeliği md. 11: en çok 6 ay)"),
    "privacy.disposal_failed_action_days": _int_rule(1, 180, "Yapılamayan imha DÖF süresi (gün)"),
    "privacy.subject_text_checks": _subject_checks_rule,
})


def _buckets_rule(value):
    if not isinstance(value, list) or len(value) != 4 or any(type(v) is not int or v < 1 for v in value) \
            or value != sorted(set(value)):
        raise crud.Invalid("Hacim sınırları artan 4 pozitif tamsayı olmalı (ör. [1000, 100000, 1000000, 10000000])")


def _methods_rule(value):
    """KVY-AN-18 (K-072): talep türü → yeterli yöntemler listesi."""
    if not isinstance(value, dict) or set(value) - set(REQUEST_KINDS):
        raise crud.Invalid("Talep türü → yöntem listesi sözlüğü olmalı; türler: " + ", ".join(REQUEST_KINDS))
    for kind, methods in value.items():
        if not isinstance(methods, list) or not methods or len(set(methods)) != len(methods) \
                or any(m not in FULFILLMENT_METHODS for m in methods):
            raise crud.Invalid(f"{kind}: en az bir yöntem içeren tekrarsız liste olmalı; yöntemler: "
                               + ", ".join(FULFILLMENT_METHODS))


def _residual_rule(value):
    """KVY-AN-30 (K-072): artık risk düzeyi → {likelihood, impact} (1–5)."""
    if not isinstance(value, dict) or set(value) - {"low", "medium", "high", "critical"}:
        raise crud.Invalid("Artık risk düzeyi (low, medium, high, critical) → {\"likelihood\": 1–5, \"impact\": 1–5} olmalı")
    for level, item in value.items():
        if not isinstance(item, dict) or set(item) != {"likelihood", "impact"} or \
                any(type(v) is not int or not 1 <= v <= 5 for v in item.values()):
            raise crud.Invalid(f"{level}: {{\"likelihood\": 1–5, \"impact\": 1–5}} olmalı")


def _register_policy_rules():                      # PLT-AN-20, K-062: her parametrenin doğrulayıcısı vardır
    from .core import bool_rule, choice_rule, int_rule, number_rule, subset_rule
    classes = tuple(CLASS_ORDER)
    POLICY_RULES.update({                          # K-072
        "privacy.discovery_on_import": bool_rule("İçe aktarımda keşif"),
        "privacy.disposal_completion_control": choice_rule(("four_eyes", "evidence", "both", "none"), "Tamamlama denetimi"),
        "privacy.request_end_kinds": subset_rule(REQUEST_KINDS, "Bitiş tarihi zorunlu talep türleri"),
        "privacy.request_methods": _methods_rule,
        "privacy.dpia_review_months": int_rule(1, 36, "VKED gözden geçirme aralığı (ay)"),
        "privacy.dpia_residual_risk": _residual_rule})
    POLICY_RULES.update({
        "privacy.min_class_personal": choice_rule(classes, "Gizlilik sınıfı"),
        "privacy.min_class_special": choice_rule(classes, "Gizlilik sınıfı"),
        "privacy.risk_volume_buckets": _buckets_rule,
        "privacy.sample_threshold": number_rule(0.05, 1, "Geçerli değer oranı"),
        # yasal üst sınırlar: KVKK md. 13 (30 gün), standart sözleşme bildirimi (5 iş günü)
        "privacy.subject_request_days": int_rule(1, 30, "Başvuru yanıt süresi (gün; KVKK md. 13: en çok 30)"),
        "privacy.transfer_notice_business_days": int_rule(1, 5, "Bildirim süresi (iş günü; yönetmelik: en çok 5)")})


_register_policy_rules()


DISPOSALS.before_save = _disposal_rules
DISPOSAL_ITEMS.before_save = _disposal_item_rules


def disposal_state(db):
    """Son tamamlanan periyodik imha ve bir sonraki son tarih (politikadaki ay aralığı)."""
    months = int(policy(db, "privacy.disposal_interval_months", 6))
    last = one(db, "SELECT id, code, completed_at FROM tdr_disposal_runs WHERE status='completed' ORDER BY completed_at DESC LIMIT 1")
    scope = one(db, """SELECT COUNT(*) AS n FROM tdr_data_tables t JOIN tdr_retention_rules r ON r.id=t.retention_rule_id
        WHERE t.status<>'removed' AND r.active=1""")["n"]                          # KVY-AN-13: kapsam oluşturmayla aynı
    if last:
        d = date.fromisoformat(_day(last["completed_at"]))
        month = d.month - 1 + months
        y, m = d.year + month // 12, month % 12 + 1
        import calendar
        due = date(y, m, min(d.day, calendar.monthrange(y, m)[1])).isoformat()
    else:
        due = None
    planned = one(db, "SELECT id, code, planned_date, status FROM tdr_disposal_runs WHERE status IN ('planned','in_progress') "
                      "ORDER BY planned_date LIMIT 1")
    return {"interval_months": months, "last": last, "next_due": due, "planned": planned, "tables_in_scope": scope,
            "overdue": bool(scope and due and due < _today()), "unplanned": bool(scope and not last and not planned)}


def disposal_generate(c):
    authz.require_human(c.principal)
    authz.check(c.principal, DISPOSALS, "write")
    run = crud.get(c.db, DISPOSALS, c.params["id"])
    if run["status"] not in ("planned", "in_progress"):
        raise crud.Conflict("Kalem yalnızca açık imha kaydına eklenir")
    added = 0
    for t in rows(c.db, """SELECT t.id, t.retention_rule_id, r.disposal_method FROM tdr_data_tables t JOIN tdr_retention_rules r
            ON r.id=t.retention_rule_id WHERE t.status<>'removed' AND r.active=1"""):
        if not one(c.db, "SELECT 1 AS x FROM tdr_disposal_items WHERE run_id=? AND table_id=?", (run["id"], t["id"])):
            c.db.execute("""INSERT INTO tdr_disposal_items (run_id, table_id, rule_id, method, outcome, updated_by, updated_at)
                VALUES (?,?,?,?,'pending',?,?)""", (run["id"], t["id"], t["retention_rule_id"], t["disposal_method"],
                                                     c.principal.username, utcnow()))
            added += 1
    if run["status"] == "planned":
        c.db.execute("UPDATE tdr_disposal_runs SET status='in_progress', updated_at=? WHERE id=?", (utcnow(), run["id"]))
    audit.log(c.db, c.principal, "GENERATE", "disposal_runs", run["id"], {"added": added})
    return disposal_context(c)


def disposal_complete(c):
    authz.require_human(c.principal)
    authz.check(c.principal, DISPOSALS, "write")
    run = crud.get(c.db, DISPOSALS, c.params["id"])
    if run["status"] not in ("planned", "in_progress"):
        raise crud.Conflict("İmha kaydı açık değil")
    items = rows(c.db, "SELECT outcome FROM tdr_disposal_items WHERE run_id=?", (run["id"],))
    if not items:
        raise crud.Invalid("Önce kapsamdaki tabloları ekleyin")
    if any(i["outcome"] == "pending" for i in items):
        raise crud.Invalid("Bekleyen kalem var: her tablo için sonucu girin")
    summary = (c.body.get("summary") or run["summary"] or "").strip()
    if len(summary) < 10:
        raise crud.Invalid("İmha özetini yazın (ne, hangi yöntemle, kim tarafından imha edildi)")
    completion_check(c.db, run, c.principal)
    now = utcnow()
    actions = _failed_disposal_actions(c, run) if c.app.enabled("grc") else []
    c.db.execute("""UPDATE tdr_disposal_runs SET status='completed', summary=?, performed_by=?, completed_at=?, updated_at=?
        WHERE id=?""", (summary, c.principal.username, now, now, run["id"]))
    audit.log(c.db, c.principal, "COMPLETE", "disposal_runs", run["id"], {"items": len(items), "actions": actions})
    out = disposal_context(c)
    out["created_actions"] = actions
    return out


def completion_control(db):
    value = policy(db, "privacy.disposal_completion_control", "four_eyes")
    return value if value in ("four_eyes", "evidence", "both", "none") else "four_eyes"


def completion_check(db, run, principal, raise_error=True):
    """KVY-AN-10 (K-072): periyodik imhayı tek kişi açıp kapatamaz. `privacy.disposal_completion_control`:
    four_eyes — tamamlayan, kaydın sorumlusu ve kalem sonuçlarını giren kişilerden farklıdır; evidence — imha tutanağı
    kanıt olarak bağlıdır; both — ikisi; none — denetim yok. raise_error=False: engel iletileri listesi (ekran için)."""
    mode = completion_control(db)
    problems = []
    if mode in ("evidence", "both") and not run.get("evidence_id"):
        problems.append("İmha tutanağını kanıt olarak bağlayın (Düzenle → Kanıt)")
    if mode in ("four_eyes", "both"):
        entered = {r["updated_by"] for r in rows(db, "SELECT DISTINCT updated_by FROM tdr_disposal_items WHERE run_id=? AND "
                                                     "outcome<>'pending' AND updated_by IS NOT NULL", (run["id"],))}
        involved = ({run.get("owner")} | entered) - {None, ""}
        if involved & _me(principal):
            problems.append("Dört göz: imha kaydının sorumlusu veya kalem sonuçlarını giren kişi tamamlayamaz; "
                            "başka bir veri koruma yetkilisi tamamlar")
    if problems and raise_error:
        raise crud.Forbidden("; ".join(problems))
    return problems


def disposal_cancel(c):
    """KVY-AN-11 (K-072): yanlış açılan veya gereksiz kalan imha kaydı gerekçeyle iptal edilir. İptal edilen kayıt
    değiştirilemez (kilit) ve "planlanmadı" uyarısını bastırmaz."""
    authz.require_human(c.principal)
    authz.check(c.principal, DISPOSALS, "write")
    run = crud.get(c.db, DISPOSALS, c.params["id"])
    if run["status"] not in ("planned", "in_progress"):
        raise crud.Conflict("Yalnızca açık imha kaydı iptal edilir")
    reason = str(c.body.get("reason") or "").strip()
    if len(reason) < 10:
        raise crud.Invalid("İptal gerekçesini yazın (en az 10 karakter)")
    now = utcnow()
    c.db.execute("""UPDATE tdr_disposal_runs SET status='cancelled', cancel_reason=?, cancelled_by=?, cancelled_at=?, updated_at=?
        WHERE id=?""", (reason[:2000], c.principal.username, now, now, run["id"]))
    audit.log(c.db, c.principal, "CANCEL", "disposal_runs", run["id"], {"from": run["status"], "reason": reason[:2000]})
    return disposal_context(c)


def _failed_disposal_actions(c, run):
    """KVY-AN-14 (K-059): "Yapılamadı" kalem başına öz değerlendirme bulgusu ve ona bağlı düzeltici faaliyet (DÖF) açar,
    DÖF'ü kaleme bağlar (DÖF bir bulguya bağlanır). Bulgu, KVKK kuruluysa md. 7'ye (silme, yok etme, anonim hâle
    getirme) bağlanır ve boşluk analizinde görünür. Kayıt kilitlenmeden (tamamlanmadan) önce çalışır. Sorumlu imha
    kaydının sorumlusu, yoksa tamamlayan; süre politikadan."""
    from .grc import ACTIONS, FINDINGS
    days = int(policy(c.db, "privacy.disposal_failed_action_days", 30))
    due = (date.fromisoformat(_today()) + timedelta(days=days)).isoformat()
    owner = run["owner"] or c.principal.username
    clause = one(c.db, """SELECT cl.id FROM tdr_clauses cl JOIN tdr_standards s ON s.id=cl.standard_id
        WHERE s.code='KVKK' AND cl.code='md. 7' ORDER BY s.id DESC LIMIT 1""")
    out = []
    for i in rows(c.db, """SELECT i.id, i.note, i.method, t.schema_name, t.name, r.code AS rule_code FROM tdr_disposal_items i
            JOIN tdr_data_tables t ON t.id=i.table_id LEFT JOIN tdr_retention_rules r ON r.id=i.rule_id
            WHERE i.run_id=? AND i.outcome='failed' AND i.action_id IS NULL ORDER BY t.name""", (run["id"],)):
        name = _qualified(i["schema_name"], i["name"])
        title = f"İmha yapılamadı: {name} ({run['code']})"[:300]
        text = (f"{run['code']} periyodik imhasında {name} tablosunun imhası yapılamadı"
                f"{' (kural ' + i['rule_code'] + ')' if i['rule_code'] else ''}. Neden: {i['note']}")
        fid = crud.insert(c.db, FINDINGS, {"title": title, "source": "self_assessment", "severity": "high", "owner": owner,
                                           "due_date": due, "description": text,
                                           "clause_id": clause["id"] if clause else None}, c.principal)
        audit.log(c.db, c.principal, "CREATE", "findings", fid, {"disposal_run": run["code"], "table": name})
        aid = crud.insert(c.db, ACTIONS, {
            "title": title, "finding_id": fid, "owner": owner, "due_date": due, "priority": "high",
            "description": text + "\nEngeli giderip imhayı yapın ve tutanağı bir sonraki periyodik imha kaydına ekleyin."}, c.principal)
        c.db.execute("UPDATE tdr_disposal_items SET action_id=? WHERE id=?", (aid, i["id"]))
        audit.log(c.db, c.principal, "CREATE", "grc_actions", aid, {"disposal_run": run["code"], "table": name, "finding_id": fid})
        out.append({"id": aid, "code": crud.get(c.db, ACTIONS, aid)["code"], "finding_id": fid,
                    "finding_code": crud.get(c.db, FINDINGS, fid)["code"], "table": name})
    return out


def disposal_context(c):
    authz.check(c.principal, DISPOSALS, "read")
    run = crud.get(c.db, DISPOSALS, c.params["id"])
    run["items"] = rows(c.db, """SELECT i.*, t.schema_name, t.name AS table_name, s.name AS source_name, r.code AS rule_code,
        r.name AS rule_name, r.period_value, r.period_unit, r.trigger_event FROM tdr_disposal_items i
        JOIN tdr_data_tables t ON t.id=i.table_id JOIN tdr_data_sources s ON s.id=t.source_id
        LEFT JOIN tdr_retention_rules r ON r.id=i.rule_id WHERE i.run_id=? ORDER BY s.name, t.name""", (run["id"],))
    linked = [i["action_id"] for i in run["items"] if i.get("action_id")]
    if linked and c.app.enabled("grc"):                          # K-059: "Yapılamadı" kalemin DÖF kodu
        codes = {a["id"]: a["code"] for a in rows(c.db, f"SELECT id, code FROM tdr_grc_actions WHERE id IN ({','.join('?' * len(linked))})", linked)}
        for i in run["items"]:
            i["action_code"] = codes.get(i.get("action_id"))
    run["evidence"] = one(c.db, "SELECT id, code, title FROM tdr_evidence WHERE id=?", (run["evidence_id"],)) if run["evidence_id"] else None
    run["state"] = disposal_state(c.db)
    run["can_edit"] = authz.can_write(c.principal, DISPOSALS) and run["status"] in ("planned", "in_progress") \
        and c.principal.auth_type not in ("api_key", "collector")
    run["completion_control"] = completion_control(c.db)                 # KVY-AN-10 (K-072)
    run["completion_blockers"] = completion_check(c.db, run, c.principal, raise_error=False) if run["can_edit"] else []
    return run


# ------------------------------------------------------------------ veri talepleri

def _request_rules(db, data, current, principal):
    if current is None and principal is not None:
        data["requested_by"] = principal.username
        if not data.get("org_unit_id") and principal.role == "UNIT_USER" and len(principal.units) == 1:
            data["org_unit_id"] = next(iter(principal.units))
    if current is not None and principal is not None and current["status"] != "requested":
        raise crud.Invalid("Sonuçlanan talep değiştirilemez")
    if current is None or current["status"] == "requested":
        check_request(db, {**(current or {}), **data})     # KVY-AN-16 (K-059): her kaydetmede birleşik kayıtla


def check_request(db, r):
    """Veri talebinin kuralları; açılışta, beklerken her değişiklikte ve onay anında aynı biçimde çalışır."""
    table = one(db, "SELECT id, schema_name, name FROM tdr_data_tables WHERE id=?", (r.get("table_id"),))
    if not table:
        raise crud.Invalid("Veri tablosu bulunamadı")
    personal = one(db, "SELECT COUNT(*) AS n FROM tdr_data_columns WHERE table_id=? AND status='active' AND "
                       "personal_data IN ('personal','special')", (table["id"],))["n"]
    if personal and r.get("kind") in ("access", "extract") and not r.get("activity_id"):
        raise crud.Invalid("Kişisel veri içeren tabloya erişim için işleme faaliyeti (amaç ve hukuki sebep) seçin")
    if r.get("kind") in end_kinds(db) and not r.get("access_until"):          # KVY-AN-18 (K-072): veri çıkarmada da
        raise crud.Invalid(f"{_label('data_requests', 'kind', r['kind'])} talebinde bitiş tarihi zorunlu"
                           + (" (çıkarılan kopyanın silineceği tarih)" if r["kind"] == "extract" else ""))
    if r.get("access_until") and _day(r["access_until"]) < _today():
        raise crud.Invalid("Erişim bitiş tarihi geçmiş olamaz")
    if r.get("activity_id"):                                  # KVY-AN-17 (K-059)
        a = one(db, "SELECT id, code, status FROM tdr_processing_activities WHERE id=?", (r["activity_id"],))
        if not a:
            raise crud.Invalid("İşleme faaliyeti bulunamadı")
        if a["status"] != "active":
            raise crud.Invalid(f"Seçilen işleme faaliyeti ({a['code']}) etkin değil; etkin bir faaliyet seçin")
        if not activity_covers(db, a["id"], table["id"]):
            raise crud.Invalid(f"Seçilen işleme faaliyeti ({a['code']}) {_qualified(table['schema_name'], table['name'])} "
                               "tablosunu kapsamıyor; tabloyu faaliyete bağlayın veya kapsayan faaliyeti seçin")


def end_kinds(db):
    value = policy(db, "privacy.request_end_kinds", ["access", "extract"])
    return set(value) if isinstance(value, list) else {"access", "extract"}


def allowed_methods(db, kind):
    """KVY-AN-18 (K-072): talep türü için yeterli sayılan uygulama yöntemleri (`privacy.request_methods`)."""
    value = policy(db, "privacy.request_methods", {}) or {}
    return list(value.get(kind) or []) if isinstance(value, dict) else []


def activity_covers(db, activity_id, table_id):
    """Faaliyet tabloyu kapsar: tablo faaliyete doğrudan veya kolonlarından biri üzerinden bağlıdır."""
    return bool(one(db, """SELECT 1 AS x FROM tdr_processing_tables WHERE activity_id=? AND table_id=?
        UNION SELECT 1 AS x FROM tdr_processing_columns m JOIN tdr_data_columns c ON c.id=m.column_id
        WHERE m.activity_id=? AND c.table_id=?""", (activity_id, table_id, activity_id, table_id)))


REQUESTS.before_save = _request_rules


def _table_people(db, table_id):
    t = crud.get(db, TABLES, table_id)
    _, eff = _effective(db, t)
    return eff


def request_action(action):
    def handler(c):
        authz.require_human(c.principal)
        authz.check(c.principal, REQUESTS, "write")      # en az yazma seviyesi; kişi kuralı ayrıca (analiz KVY-AN-15)
        r = crud.get(c.db, REQUESTS, c.params["id"])
        me, now = _me(c.principal), utcnow()
        eff = _table_people(c.db, r["table_id"])
        note = (c.body.get("note") or "").strip()
        if action in ("approve", "reject"):
            if r["status"] != "requested":
                raise crud.Conflict("Talep onay beklemiyor")
            if r["requested_by"] in me:
                raise crud.Forbidden("Talep eden kendi talebini onaylayamaz")
            if not (c.principal.can("manage") or (eff["owner"] and eff["owner"] in me)):
                raise crud.Forbidden(f"Talebi verinin sahibi ({eff['owner'] or 'atanmamış'}) veya veri yönetişimi yöneticisi onaylar")
            if action == "reject" and len(note) < 5:
                raise crud.Invalid("Ret gerekçesini yazın")
            if action == "approve":
                check_request(c.db, r)          # KVY-AN-16 (K-059): faaliyet bu arada kalkmış veya süre geçmiş olabilir
            c.db.execute("UPDATE tdr_data_requests SET status=?, approver=?, decided_at=?, decision_note=?, updated_at=? WHERE id=?",
                         ("approved" if action == "approve" else "rejected", c.principal.username, now, note or None, now, r["id"]))
            if r["requested_by"]:
                _notify(c.db, "data_request.decided", f"Veri talebi {'onaylandı' if action == 'approve' else 'reddedildi'}: {r['code']}",
                        note, users=[r["requested_by"]], link=f"#/r/data_requests/{r['id']}", object_type="data_requests", object_id=r["id"])
        elif action == "fulfill":
            if r["status"] != "approved":
                raise crud.Conflict("Yalnızca onaylı talep uygulanır")
            if not (c.principal.can("manage") or (eff["custodian"] and eff["custodian"] in me)):
                raise crud.Forbidden(f"Talebi teknik sorumlu ({eff['custodian'] or 'atanmamış'}) veya veri yönetişimi yöneticisi uygular")
            if len(note) < 5:
                raise crud.Invalid("Uygulamayı kısaca açıklayın (ör. maskeleme yöntemi, verilen yetki)")
            method = c.body.get("method") or None
            allowed = allowed_methods(c.db, r["kind"])
            if allowed and method not in allowed:                 # KVY-AN-18 (K-072): yöntem yapılandırılmış ve yeterli
                names = ", ".join(_label("data_requests", "fulfillment_method", m) for m in allowed)
                raise crud.Invalid(("Uygulama yöntemini seçin" if not method else
                                    f"{_label('data_requests', 'fulfillment_method', method)} "
                                    f"{_label('data_requests', 'kind', r['kind']).lower()} için yeterli yöntem değil")
                                   + f". Uygun yöntemler: {names}")
            if method is not None and method not in FULFILLMENT_METHODS:
                raise crud.Invalid("Tanımsız uygulama yöntemi")
            c.db.execute("""UPDATE tdr_data_requests SET status='fulfilled', fulfilled_by=?, fulfilled_at=?, fulfillment_method=?,
                fulfillment_note=?, updated_at=? WHERE id=?""", (c.principal.username, now, method, note, now, r["id"]))
        elif action == "revoke":
            # KVY-AN-18 (K-072): süreli erişim veya çıkarılan kopya bitişte geri alınır; kayıt bunun kanıtıdır
            if r["status"] != "fulfilled":
                raise crud.Conflict("Yalnızca uygulanmış talebin erişimi geri alınır")
            if not (r["access_until"] or r["kind"] in end_kinds(c.db)):
                raise crud.Conflict("Bu talepte geri alınacak süreli erişim veya kopya yok")
            if not (c.principal.can("manage") or (eff["custodian"] and eff["custodian"] in me)):
                raise crud.Forbidden(f"Erişimi teknik sorumlu ({eff['custodian'] or 'atanmamış'}) veya veri yönetişimi "
                                     "yöneticisi geri alır")
            if len(note) < 5:
                raise crud.Invalid("Nasıl geri alındığını yazın (ör. rol kaldırıldı, kopya silindi)")
            c.db.execute("""UPDATE tdr_data_requests SET status='revoked', revoked_by=?, revoked_at=?, revocation_note=?,
                updated_at=? WHERE id=?""", (c.principal.username, now, note, now, r["id"]))
        elif action == "cancel":
            if r["status"] not in ("requested", "approved"):
                raise crud.Conflict("Talep iptal edilemez")
            if r["requested_by"] not in me and not c.principal.can("manage"):
                raise crud.Forbidden("Talebi yalnızca talep eden iptal eder")
            c.db.execute("UPDATE tdr_data_requests SET status='cancelled', decision_note=?, updated_at=? WHERE id=?",
                         (note or None, now, r["id"]))
        audit.log(c.db, c.principal, action.upper(), "data_requests", r["id"],
                  {"note": note, **({"method": c.body.get("method")} if action == "fulfill" else {})})
        return request_context(c)
    return handler


def request_context(c):
    authz.check(c.principal, REQUESTS, "read")
    r = crud.get(c.db, REQUESTS, c.params["id"])
    t = crud.get(c.db, TABLES, r["table_id"])
    source, eff = _effective(c.db, t)
    r["table"] = {"id": t["id"], "name": _qualified(t["schema_name"], t["name"]), "source": source["name"]}
    r["people"] = {k: eff[k] for k in ("owner", "steward", "custodian")}
    r["columns"] = rows(c.db, """SELECT c.id, c.name, c.personal_data FROM tdr_data_request_columns m
        JOIN tdr_data_columns c ON c.id=m.column_id WHERE m.request_id=? ORDER BY c.name""", (r["id"],))
    r["personal_columns"] = rows(c.db, """SELECT id, name, personal_data FROM tdr_data_columns WHERE table_id=? AND status='active'
        AND personal_data IN ('personal','special') ORDER BY name""", (t["id"],))
    r["activity"] = one(c.db, "SELECT id, code, name, legal_basis FROM tdr_processing_activities WHERE id=?", (r["activity_id"],)) \
        if r["activity_id"] else None
    me = _me(c.principal)
    writer = authz.can_write(c.principal, REQUESTS) and c.principal.auth_type not in ("api_key", "collector")
    owner_ok = c.principal.can("manage") or bool(eff["owner"] and eff["owner"] in me)
    custodian_ok = c.principal.can("manage") or bool(eff["custodian"] and eff["custodian"] in me)
    r["can"] = {"decide": writer and r["status"] == "requested" and r["requested_by"] not in me and owner_ok,
                "fulfill": writer and r["status"] == "approved" and custodian_ok,
                "revoke": writer and r["status"] == "fulfilled" and custodian_ok and bool(r["access_until"] or r["kind"] in end_kinds(c.db)),
                "cancel": writer and r["status"] in ("requested", "approved") and (r["requested_by"] in me or c.principal.can("manage"))}
    r["methods"] = allowed_methods(c.db, r["kind"])                            # KVY-AN-18 (K-072)
    r["end_required"] = r["kind"] in end_kinds(c.db)
    r["access_ended"] = bool(r["status"] == "fulfilled" and r["access_until"] and _day(r["access_until"]) <= _today())
    r["subject_request"] = one(c.db, "SELECT id, code, request_type FROM tdr_subject_requests WHERE id=?",
                               (r["subject_request_id"],)) if r.get("subject_request_id") and _can_read(c.principal, SUBJECT_REQUESTS) else None
    return r


def request_columns(c):
    authz.check(c.principal, REQUESTS, "write")
    r = crud.get(c.db, REQUESTS, c.params["id"])
    if r["requested_by"] not in _me(c.principal) and not c.principal.can("manage"):
        raise crud.Forbidden("Kolonları talep eden belirler")
    if r["status"] != "requested":
        raise crud.Conflict("Sonuçlanan talep değiştirilemez")
    ids = _ids(c.body.get("column_ids"), "Kolon")
    if ids and len(rows(c.db, f"SELECT id FROM tdr_data_columns WHERE table_id=? AND id IN ({','.join('?' * len(ids))})",
                        [r["table_id"], *ids])) != len(ids):
        raise crud.Invalid("Kolonlar talep edilen tabloya ait olmalı")
    c.db.execute("DELETE FROM tdr_data_request_columns WHERE request_id=?", (r["id"],))
    for cid in ids:
        c.db.execute("INSERT INTO tdr_data_request_columns (request_id, column_id) VALUES (?,?)", (r["id"], cid))
    audit.log(c.db, c.principal, "LINK", "data_requests", r["id"], {"columns": ids})
    return request_context(c)


# ------------------------------------------------------------------ ilgili kişi başvuruları

SUBJECT_TEXT_FIELDS = (("description", "Başvuru içeriği"), ("subject_reference", "Kişi referansı"),
                       ("response_summary", "Yanıt özeti"))
PII_LABELS = {k: label for k, (label, _category) in DETECTORS.items()}


def _subject_text(db, data):
    """KVY-AN-21 (K-059): başvuru metinlerinde kimlik ve iletişim verisi tutulmaz (veri en aza indirme, KVKK md. 4).
    Yalnızca yazılan alanlar taranır; değer iletide tekrarlanmaz."""
    from ..pii import find_in_text
    kinds = policy(db, "privacy.subject_text_checks", ["tckn", "iban", "card", "email", "phone"]) or []
    if not kinds:                                        # boş liste denetimi kapatır
        return
    for key, label in SUBJECT_TEXT_FIELDS:
        found = find_in_text(data.get(key), kinds) if key in data else []
        if found:
            raise crud.Invalid(f"{label} alanında kişisel veri var ({', '.join(PII_LABELS[k] for k in found)}). Kimlik ve "
                               "iletişim bilgisini yazmayın; ilgili kişiyi başvuru veya dosya numarasıyla belirtin "
                               "(veri en aza indirme, KVKK md. 4).")


def _subject_rules(db, data, current, principal):
    merged = {**(current or {}), **data}
    if current is None and principal is not None:
        data["created_by"] = principal.username
    _subject_text(db, data)
    if current is not None and current["status"] in ("answered", "rejected"):
        # KVY-AN-20: kapanmış başvuru yeniden açılmaz; yeni talep yeni başvuru olarak kaydedilir
        raise crud.Conflict("Yanıtlanmış veya reddedilmiş başvuru değiştirilemez; yeni talep için yeni başvuru açın")
    reason = str(data.pop("date_change_reason", "") or "").strip()
    if current is not None and "received_on" in data and _day(data["received_on"]) != _day(current["received_on"]):
        # başvuru tarihi yasal süreyi (30 gün) belirler; değişikliği gerekçeli ve izlidir
        if len(reason) < 10:
            raise crud.Invalid("Başvuru tarihini değiştirmenin gerekçesini yazın (en az 10 karakter); "
                               "yasal yanıt süresi bu tarihten hesaplanır")
        data["date_change_reason"] = reason
    if "received_on" in data or current is None:
        received = _day(merged.get("received_on"))
        if received and received > _today():
            raise crud.Invalid("Başvuru tarihi gelecekte olamaz")
        days = int(policy(db, "privacy.subject_request_days", 30))
        data["due_date"] = (date.fromisoformat(received) + timedelta(days=days)).isoformat()
    if merged.get("status") in ("answered", "rejected"):
        if not merged.get("response_date") or not merged.get("response_summary"):
            raise crud.Invalid("Yanıt tarihi ve yanıt özeti olmadan başvuru kapatılamaz")
        if _day(merged["response_date"]) < _day(merged["received_on"]):
            raise crud.Invalid("Yanıt tarihi başvuru tarihinden önce olamaz")
        if merged.get("request_type") in ("access", "erasure", "rectification") and not merged.get("identity_verified") \
                and merged.get("status") == "answered":
            raise crud.Invalid("Kimlik doğrulanmadan bu başvuru yanıtlanamaz (kişisel veri yanlış kişiye verilmesin)")
        if current is not None and merged.get("status") == "answered" and merged.get("request_type") in TASK_KINDS:
            missing = subject_task_gaps(db, current["id"])                  # KVY-AN-22 (K-072)
            if missing:
                raise crud.Invalid(f"{_label('subject_requests', 'request_type', merged['request_type'])} başvurusu tablolardaki "
                                   "işlem sonuçlanmadan yanıtlanamaz: " + "; ".join(missing[:5])
                                   + (" …" if len(missing) > 5 else ""))


SUBJECT_REQUESTS.before_save = _subject_rules


def subject_state(record):
    due = _day(record["due_date"])
    closed = record["status"] in ("answered", "rejected")
    end = _day(record["response_date"]) if closed else _today()
    remaining = (date.fromisoformat(due) - date.fromisoformat(_today())).days if due and not closed else None
    return {"late": bool(due and end and end > due), "remaining_days": remaining}


TASK_KINDS = ("erasure", "rectification")
DONE_TASK = ("fulfilled", "revoked", "rejected")


def subject_task_gaps(db, request_id):
    """KVY-AN-22 (K-072): silme veya düzeltme başvurusunda incelenen her tablo için sonuçlanmış (uygulandı veya gerekçeyle
    reddedildi) bir görev olmalı. Dönüş: eksik tabloların açıklaması."""
    out = []
    for t in rows(db, """SELECT t.id, t.schema_name, t.name FROM tdr_subject_request_tables m JOIN tdr_data_tables t
            ON t.id=m.table_id WHERE m.request_id=? ORDER BY t.name""", (request_id,)):
        tasks = [x["status"] for x in rows(db, "SELECT status FROM tdr_data_requests WHERE subject_request_id=? AND table_id=? "
                                               "AND status<>'cancelled'", (request_id, t["id"]))]
        name = _qualified(t["schema_name"], t["name"])
        if not tasks:
            out.append(f"{name} için görev açılmadı")
        elif not any(s in DONE_TASK for s in tasks):
            out.append(f"{name} görevi sonuçlanmadı")
    return out


def subject_context(c):
    authz.check(c.principal, SUBJECT_REQUESTS, "read")
    r = crud.get(c.db, SUBJECT_REQUESTS, c.params["id"])
    r.update(subject_state(r))
    r["tables"] = rows(c.db, """SELECT t.id, t.schema_name, t.name, s.name AS source_name FROM tdr_subject_request_tables m
        JOIN tdr_data_tables t ON t.id=m.table_id JOIN tdr_data_sources s ON s.id=t.source_id WHERE m.request_id=?
        ORDER BY s.name, t.name""", (r["id"],))
    r["tasks"] = rows(c.db, """SELECT d.id, d.code, d.kind, d.status, d.table_id, d.approver, d.decision_note, d.fulfilled_by,
        d.fulfilled_at, d.fulfillment_method, t.schema_name, t.name AS table_name FROM tdr_data_requests d
        JOIN tdr_data_tables t ON t.id=d.table_id WHERE d.subject_request_id=? ORDER BY d.id""", (r["id"],))
    r["task_gaps"] = subject_task_gaps(c.db, r["id"]) if r["request_type"] in TASK_KINDS else []
    r["can_tasks"] = (r["request_type"] in TASK_KINDS and r["status"] in ("received", "in_progress")
                      and authz.can_write(c.principal, SUBJECT_REQUESTS) and authz.can_write(c.principal, REQUESTS)
                      and c.principal.auth_type not in ("api_key", "collector"))
    return r


def subject_tasks(c):
    """KVY-AN-22 (K-072): silme veya düzeltme başvurusundan incelenen her tablo için veri talebi (görev) açar. Görevi verinin
    sahibi onaylar (kanuni saklama yükümlülüğü varsa gerekçeyle reddeder), teknik sorumlu yöntemle uygular. Görevi olan
    tabloya ikinci görev açılmaz (iptal edilen hariç)."""
    authz.require_human(c.principal)
    authz.check(c.principal, SUBJECT_REQUESTS, "write")
    authz.check(c.principal, REQUESTS, "write")
    r = crud.get(c.db, SUBJECT_REQUESTS, c.params["id"])
    if r["request_type"] not in TASK_KINDS:
        raise crud.Invalid("Tablo görevi yalnızca silme ve düzeltme başvurusunda açılır")
    if r["status"] not in ("received", "in_progress"):
        raise crud.Conflict("Sonuçlanan başvuruya görev açılamaz")
    tables = rows(c.db, """SELECT t.id FROM tdr_subject_request_tables m JOIN tdr_data_tables t ON t.id=m.table_id
        WHERE m.request_id=? AND t.status<>'removed' ORDER BY t.id""", (r["id"],))
    if not tables:
        raise crud.Invalid("Önce başvuru sahibinin verisinin bulunduğu tabloları seçin")
    has = {x["table_id"] for x in rows(c.db, "SELECT table_id FROM tdr_data_requests WHERE subject_request_id=? AND "
                                             "status<>'cancelled'", (r["id"],))}
    label = _label("subject_requests", "request_type", r["request_type"])
    created = []
    for t in tables:
        if t["id"] in has:
            continue
        table = crud.get(c.db, TABLES, t["id"])
        _source, eff = _effective(c.db, table)
        record = {"kind": r["request_type"], "table_id": t["id"],
                  "purpose": f"{r['code']} ilgili kişi başvurusu ({label}): başvuru sahibinin bu tablodaki verisi için işlem. "
                             "Kanuni saklama yükümlülüğü varsa gerekçeyle reddedin.",
                  "org_unit_id": (eff["domain"] or {}).get("org_unit_id")}
        rid = crud.insert(c.db, REQUESTS, record, c.principal)
        c.db.execute("UPDATE tdr_data_requests SET subject_request_id=? WHERE id=?", (r["id"], rid))
        audit.log(c.db, c.principal, "CREATE", "data_requests", rid, {**record, "subject_request": r["code"]})
        created.append(rid)
        if eff["owner"]:
            _notify(c.db, "data_request.created", f"Veri talebi onayınızı bekliyor: {crud.get(c.db, REQUESTS, rid)['code']}",
                    f"{r['code']} ilgili kişi başvurusu ({label}) için {_qualified(table['schema_name'], table['name'])} "
                    "tablosunda işlem talebi.", users=[eff["owner"]], link=f"#/r/data_requests/{rid}",
                    object_type="data_requests", object_id=rid)
    if not created:
        raise crud.Conflict("Seçili tabloların hepsinde görev zaten var")
    if r["status"] == "received":
        c.db.execute("UPDATE tdr_subject_requests SET status='in_progress', updated_at=? WHERE id=?", (utcnow(), r["id"]))
    audit.log(c.db, c.principal, "TASKS", "subject_requests", r["id"], {"data_requests": created})
    return subject_context(c)


def subject_tables(c):
    authz.require_human(c.principal)
    authz.check(c.principal, SUBJECT_REQUESTS, "write")
    r = crud.get(c.db, SUBJECT_REQUESTS, c.params["id"])
    ids = _ids(c.body.get("table_ids"), "Tablo")
    c.db.execute("DELETE FROM tdr_subject_request_tables WHERE request_id=?", (r["id"],))
    for tid in ids:
        crud.get(c.db, TABLES, tid)
        c.db.execute("INSERT INTO tdr_subject_request_tables (request_id, table_id) VALUES (?,?)", (r["id"], tid))
    audit.log(c.db, c.principal, "LINK", "subject_requests", r["id"], {"tables": ids})
    return subject_context(c)


def subject_suggest_tables(c):
    """Başvuru türüne ve ilgili kişi grubuna göre bakılması gereken tablolar: grubu içeren faaliyetlerin tabloları."""
    authz.check(c.principal, SUBJECT_REQUESTS, "read")
    r = crud.get(c.db, SUBJECT_REQUESTS, c.params["id"])
    if not r["subject_group_id"]:
        return []
    return rows(c.db, """SELECT DISTINCT t.id, t.schema_name, t.name, s.name AS source_name FROM tdr_processing_subjects ps
        JOIN tdr_processing_activities a ON a.id=ps.activity_id AND a.status<>'retired'
        JOIN tdr_data_tables t ON t.id IN (SELECT table_id FROM tdr_processing_tables WHERE activity_id=a.id
            UNION SELECT c.table_id FROM tdr_processing_columns pc JOIN tdr_data_columns c ON c.id=pc.column_id WHERE pc.activity_id=a.id)
        JOIN tdr_data_sources s ON s.id=t.source_id WHERE ps.subject_group_id=? AND t.status<>'removed' ORDER BY s.name, t.name""",
                (r["subject_group_id"],))


# ------------------------------------------------------------------ veri varlığı risk puanı

def _volume_score(db, row_count, personal):
    if row_count is None:
        return 3 if personal else 2
    buckets = policy(db, "privacy.risk_volume_buckets", [1000, 100000, 1000000, 10000000])
    return 1 + sum(1 for b in buckets if row_count >= b)


def table_risks(db, table_ids=None):
    """Tablo başına risk puanı: etki = (2 × hassasiyet + hacim) / 3, olasılık = 1 + yönetişim açıkları (en çok 5)."""
    from .risks import level_of
    where, args = ["t.status<>'removed'"], []
    if table_ids is not None:
        if not table_ids:
            return {}
        where.append(f"t.id IN ({','.join('?' * len(table_ids))})")
        args += list(table_ids)
    tables = rows(db, f"""SELECT t.id, t.name, t.schema_name, t.row_count, t.classification, t.retention_rule_id, s.name AS source_name,
        {EFF_OWNER} AS eff_owner FROM tdr_data_tables t JOIN tdr_data_sources s ON s.id=t.source_id
        {EFFECTIVE} WHERE {' AND '.join(where)}""", args)
    if not tables:
        return {}
    ids = [t["id"] for t in tables]
    marks = ",".join("?" * len(ids))
    colstats = {r["table_id"]: r for r in rows(db, f"""SELECT table_id,
        SUM(CASE WHEN personal_data='special' THEN 1 ELSE 0 END) AS special,
        SUM(CASE WHEN personal_data IN ('personal','special') THEN 1 ELSE 0 END) AS personal,
        SUM(CASE WHEN is_critical=1 THEN 1 ELSE 0 END) AS critical,
        SUM(CASE WHEN classification IN ('confidential','restricted') THEN 1 ELSE 0 END) AS classified
        FROM tdr_data_columns WHERE status='active' AND table_id IN ({marks}) GROUP BY table_id""", ids)}
    low_class = {r["table_id"] for r in rows(db, f"""SELECT DISTINCT c.table_id FROM tdr_data_columns c JOIN tdr_data_tables t
        ON t.id=c.table_id WHERE c.status='active' AND c.personal_data IN ('personal','special') AND
        COALESCE(c.classification, t.classification, 'public') IN ('public','internal') AND c.table_id IN ({marks})""", ids)}
    covered = {r["table_id"] for r in rows(db, f"""SELECT table_id FROM tdr_processing_tables WHERE table_id IN ({marks})
        UNION SELECT c.table_id FROM tdr_processing_columns pc JOIN tdr_data_columns c ON c.id=pc.column_id
        WHERE c.table_id IN ({marks})""", ids + ids)}
    active_rules = active_retention_rules(db)                               # KVY-AN-13: faaliyetin kuralı sayılmaz
    no_dpa = {r["table_id"] for r in rows(db, f"""SELECT DISTINCT pt.table_id FROM tdr_processing_tables pt
        JOIN tdr_processing_processors p ON p.activity_id=pt.activity_id WHERE {DPA_MISSING_SQL}
        AND pt.table_id IN ({marks})""", (_today(), *ids))}                        # KVY-AN-07 (K-072): tek tanım
    bad_transfer = {r["table_id"] for r in rows(db, f"""SELECT DISTINCT pt.table_id FROM tdr_processing_tables pt
        JOIN tdr_processing_activities a ON a.id=pt.activity_id WHERE a.foreign_transfer=1 AND
        (a.transfer_mechanism IS NULL OR a.transfer_mechanism='none') AND pt.table_id IN ({marks})""", ids)}
    out = {}
    for t in tables:
        st = colstats.get(t["id"]) or {"special": 0, "personal": 0, "critical": 0, "classified": 0}
        personal = (st["personal"] or 0) > 0
        if st["special"]:
            sensitivity, why = 5, "özel nitelikli kişisel veri"
        elif personal and (st["critical"] or t["classification"] == "restricted"):
            sensitivity, why = 4, "kritik veya çok gizli kişisel veri"
        elif personal:
            sensitivity, why = 3, "kişisel veri"
        elif st["classified"] or t["classification"] in ("confidential", "restricted"):
            sensitivity, why = 2, "gizli veri"
        else:
            sensitivity, why = 1, "kişisel veya gizli veri işaretli değil"
        volume = _volume_score(db, t["row_count"], personal)
        impact = max(1, min(5, round((2 * sensitivity + volume) / 3)))
        factors = [f"Hassasiyet {sensitivity}/5: {why}",
                   f"Hacim {volume}/5: " + (f"{t['row_count']:,} satır".replace(",", ".") if t["row_count"] is not None else "satır sayısı bilinmiyor")]
        gaps = []
        if not t["eff_owner"]:
            gaps.append("veri sahibi yok")
        if personal:
            if t["id"] not in covered:
                gaps.append("işleme envanterinde değil")
            if t["id"] in low_class:
                gaps.append("kişisel veri 'Gizli' sınıfın altında")
            if t["retention_rule_id"] not in active_rules:
                gaps.append("saklama süresi yok")
            if t["id"] in no_dpa:
                gaps.append("veri işleyenle sözleşme (DPA) yok")
            if t["id"] in bad_transfer:
                gaps.append("yurt dışı aktarım mekanizmasız")
        likelihood = min(5, 1 + len(gaps))
        score = impact * likelihood
        out[t["id"]] = {"table_id": t["id"], "table": _qualified(t["schema_name"], t["name"]), "source_name": t["source_name"],
                        "impact": impact, "likelihood": likelihood, "score": score, "level": level_of(db, score),
                        "personal": personal, "special": bool(st["special"]), "factors": factors, "gaps": gaps}
    return out


def table_risk(c):
    authz.check(c.principal, TABLES, "read")
    t = crud.get(c.db, TABLES, c.params["id"])
    result = table_risks(c.db, [t["id"]])[t["id"]]
    if c.app.enabled("risks"):
        from .risks import visible_sql                     # RSK-AN-56 (K-075): gizli müşteri riski
        vis, vp = visible_sql(c.db, c.principal)
        result["risks"] = rows(c.db, f"""SELECT r.id, r.code, r.title, r.status, r.risk_level FROM tdr_risk_data_tables m
            JOIN tdr_supplier_risks r ON r.id=m.risk_id WHERE m.table_id=?{vis} ORDER BY r.id DESC""", (t["id"], *vp))
    else:
        result["risks"] = []
    result["activities"] = rows(c.db, """SELECT DISTINCT a.id, a.code, a.name, a.status FROM tdr_processing_activities a WHERE
        a.id IN (SELECT activity_id FROM tdr_processing_tables WHERE table_id=?) OR a.id IN (SELECT pc.activity_id FROM
        tdr_processing_columns pc JOIN tdr_data_columns c ON c.id=pc.column_id WHERE c.table_id=?) ORDER BY a.code""",
                                (t["id"], t["id"]))
    result["retention_rule"] = one(c.db, "SELECT id, code, name, period_value, period_unit, trigger_event FROM tdr_retention_rules "
                                         "WHERE id=?", (t["retention_rule_id"],)) if t.get("retention_rule_id") else None
    result["suggestions"] = one(c.db, """SELECT COUNT(*) AS n FROM tdr_pii_suggestions s JOIN tdr_data_columns c ON c.id=s.column_id
        WHERE c.table_id=? AND s.status='pending'""", (t["id"],))["n"]
    result["column_categories"] = rows(c.db, """SELECT cc.column_id, k.id, k.name, k.special FROM tdr_column_categories cc
        JOIN tdr_personal_data_categories k ON k.id=cc.category_id JOIN tdr_data_columns c ON c.id=cc.column_id
        WHERE c.table_id=? ORDER BY k.name""", (t["id"],))
    return result


def raise_risk(c):
    """Veri varlığı riskini kurumsal risk kaydına aktarır (tablo başına bir açık risk)."""
    from .risks import recurrence_ref
    if not c.app.enabled("risks"):
        raise crud.Invalid("Risk modülü kapalı")
    risks = RESOURCES["supplier_risks"]
    authz.require_human(c.principal)
    authz.check(c.principal, risks, "write")
    t = crud.get(c.db, TABLES, c.params["id"])
    existing = one(c.db, """SELECT r.id, r.code FROM tdr_risk_data_tables m JOIN tdr_supplier_risks r ON r.id=m.risk_id
        WHERE m.table_id=? AND r.status<>'closed'""", (t["id"],))
    if existing:
        from .risks import can_see                         # gizli riskin kodu görmeyen kişiye yazılmaz (K-075)
        raise crud.Conflict("Bu veri varlığı için açık risk var"
                            + (f": {existing['code']}" if can_see(c.db, c.principal, existing["id"]) else ""))
    score = table_risks(c.db, [t["id"]])[t["id"]]
    source, eff = _effective(c.db, t)
    domain = eff["domain"]
    unit = domain["org_unit_id"] if domain else None
    name = _qualified(t["schema_name"], t["name"])
    owner, _problem = people.lookup(c.db, eff["owner"]) if eff["owner"] else (None, None)
    if not owner and eff["owner"] and c.principal.auth_type not in people.STRICT_AUTH:
        owner = eff["owner"]           # yerel geliştirme kimliği: eşleşmeyen ad korunur (sağlık kontrolü listeler)
    record = {
        "title": f"Veri varlığı riski: {source['name']} / {name}", "category": "privacy",
        "owner": owner or c.principal.username, "likelihood": score["likelihood"], "impact": score["impact"],
        "cause": "Yönetişim açıkları: " + (", ".join(score["gaps"]) or "yok"),
        "risk_event": f"{name} tablosundaki verinin yetkisiz erişim, ifşa veya mevzuata aykırı işlenmesi",
        "consequence": "; ".join(score["factors"]), "org_unit_id": unit, "entity_name": source["name"],
        "origin_ref": recurrence_ref(c.db, f"data_table:{t['id']}")}     # kaynak "Veri varlığı" (RSK-AN-10, K-060)
    # RSK-AN-12: risk işlemi yapan kişiyle açılır; Birim Kullanıcısının birim kapsamı denetlenir (crud.check_scope)
    risk_id = crud.insert(c.db, risks, record, c.principal)
    c.db.execute("INSERT INTO tdr_risk_data_tables (risk_id, table_id, created_at) VALUES (?,?,?)", (risk_id, t["id"], utcnow()))
    audit.log(c.db, c.principal, "CREATE", risks.name, risk_id, {**record, "veri_varlığı": t["id"]})
    audit.log(c.db, c.principal, "RAISE_RISK", "data_tables", t["id"], {"risk_id": risk_id, "score": score["score"]})
    return {"risk_id": risk_id, "code": crud.get(c.db, risks, risk_id)["code"]}


# ------------------------------------------------------------------ KVKK ihlali ↔ veri varlıkları

def breach_assets(c):
    breach = crud.get(c.db, RESOURCES["privacy_breaches"], c.params["id"])
    authz.check(c.principal, RESOURCES["privacy_breaches"], "read")
    tables = rows(c.db, """SELECT t.id, t.schema_name, t.name, t.row_count, s.name AS source_name FROM tdr_breach_data_tables m
        JOIN tdr_data_tables t ON t.id=m.table_id JOIN tdr_data_sources s ON s.id=t.source_id WHERE m.breach_id=?
        ORDER BY s.name, t.name""", (breach["id"],))
    ids = [t["id"] for t in tables]
    cats, groups = [], []
    if ids:
        marks = ",".join("?" * len(ids))
        cats = rows(c.db, f"""SELECT DISTINCT k.id, k.name, k.special FROM tdr_column_categories cc
            JOIN tdr_personal_data_categories k ON k.id=cc.category_id JOIN tdr_data_columns c ON c.id=cc.column_id
            WHERE c.table_id IN ({marks}) AND c.status='active' ORDER BY k.name""", ids)
        groups = rows(c.db, f"""SELECT DISTINCT g.id, g.name FROM tdr_processing_subjects ps JOIN tdr_data_subject_groups g
            ON g.id=ps.subject_group_id WHERE ps.activity_id IN (SELECT activity_id FROM tdr_processing_tables WHERE table_id IN
            ({marks}) UNION SELECT pc.activity_id FROM tdr_processing_columns pc JOIN tdr_data_columns c ON c.id=pc.column_id
            WHERE c.table_id IN ({marks})) ORDER BY g.name""", ids + ids)
    rowsum = sum(t["row_count"] or 0 for t in tables)
    return {"tables": tables, "categories": cats, "special": any(k["special"] for k in cats), "subject_groups": groups,
            "max_rows": max([t["row_count"] or 0 for t in tables] or [0]), "total_rows": rowsum,
            "can_edit": authz.can_write(c.principal, RESOURCES["privacy_breaches"]) and c.principal.auth_type != "api_key"}


def breach_assets_set(c):
    authz.require_human(c.principal)
    breaches = RESOURCES["privacy_breaches"]
    authz.check(c.principal, breaches, "write")
    breach = crud.get(c.db, breaches, c.params["id"])
    ids = _ids(c.body.get("table_ids"), "Tablo")
    c.db.execute("DELETE FROM tdr_breach_data_tables WHERE breach_id=?", (breach["id"],))
    for tid in ids:
        crud.get(c.db, TABLES, tid)
        c.db.execute("INSERT INTO tdr_breach_data_tables (breach_id, table_id, created_by, created_at) VALUES (?,?,?,?)",
                     (breach["id"], tid, c.principal.username, utcnow()))
    audit.log(c.db, c.principal, "LINK", "privacy_breaches", breach["id"], {"data_tables": ids})
    return breach_assets(c)


# ------------------------------------------------------------------ KVKK panosu

def privacy_overview(c):
    authz.check(c.principal, TABLES, "read")
    db = c.db
    pc = one(db, """SELECT SUM(CASE WHEN c.personal_data IN ('personal','special') THEN 1 ELSE 0 END) AS personal,
        SUM(CASE WHEN c.personal_data='special' THEN 1 ELSE 0 END) AS special,
        SUM(CASE WHEN c.personal_data IS NULL THEN 1 ELSE 0 END) AS unassessed, COUNT(*) AS columns
        FROM tdr_data_columns c JOIN tdr_data_tables t ON t.id=c.table_id WHERE c.status='active' AND t.status<>'removed'""")
    uncovered = rows(db, """SELECT c.id, c.name, c.personal_data, t.id AS table_id, t.schema_name, t.name AS table_name,
        s.name AS source_name FROM tdr_data_columns c JOIN tdr_data_tables t ON t.id=c.table_id JOIN tdr_data_sources s
        ON s.id=t.source_id WHERE c.status='active' AND t.status<>'removed' AND c.personal_data IN ('personal','special')
        AND c.id NOT IN (SELECT column_id FROM tdr_processing_columns) AND c.table_id NOT IN (SELECT table_id FROM
        tdr_processing_tables) ORDER BY s.name, t.name, c.name LIMIT 500""")
    matrix = rows(db, """SELECT k.id AS category_id, k.name AS category, k.special, s.id AS source_id, s.name AS source,
        COUNT(DISTINCT cc.column_id) AS n FROM tdr_column_categories cc JOIN tdr_personal_data_categories k ON k.id=cc.category_id
        JOIN tdr_data_columns c ON c.id=cc.column_id JOIN tdr_data_tables t ON t.id=c.table_id JOIN tdr_data_sources s
        ON s.id=t.source_id WHERE c.status='active' AND t.status<>'removed' GROUP BY k.id, k.name, k.special, s.id, s.name""")
    activities, pre = [], gap_inputs(db)
    for a in rows(db, "SELECT * FROM tdr_processing_activities WHERE status<>'retired' ORDER BY code"):
        gaps = activity_gaps(db, a, pre=pre)
        activities.append({"id": a["id"], "code": a["code"], "name": a["name"], "status": a["status"], "gaps": gaps,
                           "high": sum(1 for g in gaps if g["severity"] == "high")})
    risks = sorted((r for r in table_risks(db).values() if r["personal"]), key=lambda r: (-r["score"], r["table"]))[:10]
    subjects = []
    if _can_read(c.principal, SUBJECT_REQUESTS):
        for r in rows(db, "SELECT * FROM tdr_subject_requests WHERE status IN ('received','in_progress') ORDER BY due_date"):
            subjects.append({k: r[k] for k in ("id", "code", "request_type", "owner", "received_on", "due_date", "status")}
                            | subject_state(r))
    requests = rows(db, """SELECT r.id, r.code, r.kind, r.status, r.requested_by, r.access_until, t.name AS table_name
        FROM tdr_data_requests r JOIN tdr_data_tables t ON t.id=r.table_id WHERE r.status IN ('requested','approved')
        OR (r.status='fulfilled' AND r.access_until IS NOT NULL AND r.access_until <= ?) ORDER BY r.id""", (_today(),))
    regulation = []
    if c.app.enabled("grc") and _can_read(c.principal, RESOURCES["clauses"]):
        from .regulation import overview_cards                 # KVY-AN-36 (K-072): KVKK / GDPR skoru panoda
        regulation = overview_cards(db)
    return {
        "columns": {"personal": pc["personal"] or 0, "special": pc["special"] or 0, "unassessed": pc["unassessed"] or 0,
                    "total": pc["columns"] or 0, "uncovered": len(uncovered)},
        "uncovered": uncovered[:50], "matrix": matrix, "activities": activities, "risks": risks,
        "suggestions": one(db, "SELECT COUNT(*) AS n FROM tdr_pii_suggestions WHERE status='pending'")["n"],
        "subject_requests": subjects, "data_requests": requests, "disposal": disposal_state(db),
        "dpias_pending": one(db, "SELECT COUNT(*) AS n FROM tdr_dpias WHERE status='in_review'")["n"],
        "regulation": regulation,
    }


def risk_list(c):
    authz.check(c.principal, TABLES, "read")
    items = sorted(table_risks(c.db).values(), key=lambda r: (-r["score"], r["table"]))
    if c.query.get("personal") == "1":
        items = [r for r in items if r["personal"]]
    return {"items": items[:200], "total": len(items)}


# ------------------------------------------------------------------ İşlerim, takvim, sağlık kontrolü, hatırlatma

def my_work_items(db, principal):
    me = _me(principal)
    names = sorted(me)
    marks = ",".join("?" * len(names))
    out = {}
    pending = rows(db, "SELECT * FROM tdr_data_requests WHERE status IN ('requested','approved') ORDER BY id") \
        if principal.can("write") else []                 # karar ve uygulama en az yazma seviyesi ister (KVY-AN-15)
    soon = (date.today() + timedelta(days=int(policy(db, "schedule.warning_days", 30)))).isoformat()
    week = (date.today() + timedelta(days=7)).isoformat()
    if principal.can("write"):                              # KVY-AN-18 (K-072): bitişte erişimi geri alma görevi
        pending += rows(db, "SELECT * FROM tdr_data_requests WHERE status='fulfilled' AND access_until IS NOT NULL AND "
                            "access_until <= ? ORDER BY access_until", (week,))
    to_decide, to_fulfill, to_revoke = [], [], []
    for r in pending:
        eff = _table_people(db, r["table_id"])
        item = {"id": r["id"], "code": r["code"], "title": f"{_label('data_requests', 'kind', r['kind'])}: {r['purpose'][:80]}",
                "requested_by": r["requested_by"]}
        if r["status"] == "requested" and r["requested_by"] not in me and (eff["owner"] in me or (principal.can("manage") and not eff["owner"])):
            to_decide.append(item)
        custodian = eff["custodian"] in me or (principal.can("manage") and not eff["custodian"])
        if r["status"] == "approved" and custodian:
            to_fulfill.append(item)
        if r["status"] == "fulfilled" and custodian:
            to_revoke.append({**item, "access_until": _day(r["access_until"])})
    out["data_requests_to_approve"], out["data_requests_to_fulfill"] = to_decide, to_fulfill
    out["data_requests_to_revoke"] = to_revoke
    # KVY-AN-08 (K-072): gözden geçirme tarihi gelen faaliyetler sahibinin işidir
    out["activity_reviews"] = rows(db, f"""SELECT id, code, name AS title, review_date FROM tdr_processing_activities
        WHERE status<>'retired' AND owner IN ({marks}) AND review_date IS NOT NULL AND review_date <= ? ORDER BY review_date""",
                                   (*names, soon))
    if principal.role in PRIVACY_ROLES:
        out["subject_requests"] = rows(db, f"""SELECT id, code, request_type AS title, due_date FROM tdr_subject_requests
            WHERE owner IN ({marks}) AND status IN ('received','in_progress') ORDER BY due_date""", names)
        out["dpias_to_approve"] = rows(db, f"""SELECT id, code, title FROM tdr_dpias WHERE status='in_review'
            AND COALESCE(prepared_by,'') NOT IN ({marks})""", names)
    out["disposals"] = rows(db, f"""SELECT id, code, title, planned_date AS due_date FROM tdr_disposal_runs WHERE owner IN ({marks})
        AND status IN ('planned','in_progress') ORDER BY planned_date""", names)
    if principal.can("manage"):
        n = one(db, "SELECT COUNT(*) AS n FROM tdr_pii_suggestions WHERE status='pending'")["n"]
        out["pii_suggestions"] = [{"id": 0, "code": "", "title": f"{n} kişisel veri önerisi karar bekliyor"}] if n else []
    return out


def calendar_events(db, add, readable):
    for r in rows(db, "SELECT id, code, title, planned_date, status FROM tdr_disposal_runs WHERE status IN ('planned','in_progress')"):
        add("disposal", f"{r['code']} {r['title']}", r["planned_date"], None, "disposal_runs", r["id"], r["status"])
    st = disposal_state(db)
    if st["next_due"] and st["last"]:
        add("disposal", f"Periyodik imha son tarihi (son: {st['last']['code']})", st["next_due"], None, "disposal_runs",
            st["last"]["id"], "due")
    if readable("subject_requests"):
        for r in rows(db, "SELECT id, code, request_type, due_date, status FROM tdr_subject_requests WHERE status IN "
                          "('received','in_progress')"):
            add("subject_request", f"{r['code']} {_label('subject_requests', 'request_type', r['request_type'])}", r["due_date"],
                None, "subject_requests", r["id"], r["status"])
    for r in rows(db, "SELECT id, code, name, review_date FROM tdr_processing_activities WHERE status='active' AND review_date IS NOT NULL"):
        add("activity_review", f"{r['code']} {r['name']}", r["review_date"], None, "processing_activities", r["id"], "active")


def health_checks(db, check, count, readable):
    personal = count(db, "SELECT COUNT(*) AS n FROM tdr_data_columns WHERE status='active' AND personal_data IN ('personal','special')")
    out = [
        check("personal_not_in_inventory", "İşleme envanterinde olmayan kişisel veri kolonları",
              "Her kişisel veri bir işleme faaliyetine (amaç, hukuki sebep, saklama süresi) bağlı olmalı (KVKK md. 4, md. 16 VERBİS).",
              "high", rows(db, """SELECT c.id, t.name AS code, c.name AS title FROM tdr_data_columns c JOIN tdr_data_tables t
              ON t.id=c.table_id WHERE c.status='active' AND t.status<>'removed' AND c.personal_data IN ('personal','special')
              AND c.id NOT IN (SELECT column_id FROM tdr_processing_columns) AND c.table_id NOT IN (SELECT table_id FROM
              tdr_processing_tables) ORDER BY t.name, c.name LIMIT 200"""), "data_columns", population=personal),
    ]
    acts = rows(db, "SELECT * FROM tdr_processing_activities WHERE status<>'retired'")
    bad, pre = [], gap_inputs(db) if acts else None
    for a in acts:
        high = [g for g in activity_gaps(db, a, pre=pre) if g["severity"] == "high"]
        if high:
            bad.append({"id": a["id"], "code": a["code"], "title": f"{a['name']} — {high[0]['text']}"})
    out.append(check("activity_gaps", "Yüksek önemli eksiği olan işleme faaliyetleri",
                     "Hukuki sebep, özel nitelikli veri dayanağı, saklama süresi veya yurt dışı aktarım mekanizması eksik.",
                     "high", bad, "processing_activities", population=len(acts)))
    st = disposal_state(db)
    if st["tables_in_scope"]:
        items = []
        if st["overdue"]:
            items.append({"id": st["last"]["id"], "code": st["last"]["code"], "title": f"Son tarih {st['next_due']} geçti"})
        elif st["unplanned"]:
            items.append({"id": 0, "code": "", "title": "Saklama kuralı bağlı tablolar var, periyodik imha hiç planlanmamış"})
        out.append(check("disposal_overdue", "Periyodik imha gecikti veya planlanmadı",
                         f"Yönetmelik gereği periyodik imha en çok {st['interval_months']} ayda bir yapılır.", "high", items,
                         "disposal_runs", population=1))
    if readable("subject_requests"):
        overdue = [r for r in rows(db, "SELECT id, code, request_type AS title, due_date FROM tdr_subject_requests WHERE "
                                       "status IN ('received','in_progress') AND due_date < ?", (_today(),))]
        out.append(check("subject_requests_overdue", "30 günü geçen ilgili kişi başvuruları",
                         "KVKK md. 13: başvuru en geç 30 gün içinde ücretsiz sonuçlandırılır.", "critical", overdue,
                         "subject_requests", population=count(db, "SELECT COUNT(*) AS n FROM tdr_subject_requests")))
    # KVY-AN-18 (K-072): bitiş tarihi geçmiş ama geri alınmamış erişim veya çıkarılmış kopya
    expired = rows(db, """SELECT r.id, r.code, r.purpose AS title, r.access_until FROM tdr_data_requests r WHERE r.status='fulfilled'
        AND r.access_until IS NOT NULL AND r.access_until < ? ORDER BY r.access_until""", (_today(),))
    out.append(check("data_requests_access_expired", "Bitiş tarihi geçtiği hâlde geri alınmamış veri erişimleri",
                     "Süreli erişim ve çıkarılan kopya bitişte teknik sorumluca geri alınır veya silinir; geri alındığı veri "
                     "talebinde kayıtlıdır (KVKK md. 4 ölçülülük, md. 12 veri güvenliği).", "high",
                     [{**r, "title": f"{r['title'][:80]} (bitiş {_day(r['access_until'])})"} for r in expired], "data_requests",
                     population=count(db, "SELECT COUNT(*) AS n FROM tdr_data_requests WHERE status IN ('fulfilled','revoked') "
                                          "AND access_until IS NOT NULL")))
    return out


@reminder
def privacy_reminders(db, app):
    if not app.enabled("datagov"):
        return 0
    n = 0
    for r in rows(db, "SELECT * FROM tdr_subject_requests WHERE status IN ('received','in_progress')"):
        st = subject_state(r)
        if st["remaining_days"] is not None and st["remaining_days"] <= 5:
            n += _notify(db, "subject_request.due", f"İlgili kişi başvurusu süresi doluyor: {r['code']}",
                         f"Son gün {_day(r['due_date'])} ({st['remaining_days']} gün).", users=[r["owner"]],
                         link=f"#/r/subject_requests/{r['id']}", object_type="subject_requests", object_id=r["id"],
                         dedupe=f"ikb:{r['id']}:{_today()}")
    # KVY-AN-08 (K-072): faaliyet sahibine gözden geçirme hatırlatması (yaklaşınca ve geçince birer kez)
    warn = int(policy(db, "schedule.warning_days", 30))
    for a in rows(db, "SELECT id, code, name, owner, review_date FROM tdr_processing_activities WHERE status<>'retired' AND "
                      "owner IS NOT NULL AND owner<>'' AND review_date IS NOT NULL AND review_date <= ?",
                  ((date.today() + timedelta(days=warn)).isoformat(),)):
        due = _day(a["review_date"])
        stage = "gecti" if due < _today() else "yaklasiyor"
        n += _notify(db, "processing_activity.review_due", f"İşleme faaliyeti gözden geçirme {'tarihi geçti' if stage == 'gecti' else 'zamanı'}: "
                     f"{a['code']} {a['name']}", f"Gözden geçirme tarihi {due}. Amaç, hukuki sebep, kategoriler, saklama süresi, "
                     "veri işleyenler ve aydınlatma metni hâlâ doğru mu? Gözden geçirdikten sonra yeni tarihi girin.",
                     users=[a["owner"]], link=f"#/activity/{a['id']}", object_type="processing_activities", object_id=a["id"],
                     dedupe=f"if:{a['id']}:{due}:{stage}")
    # KVY-AN-18 (K-072): süreli erişimin bitişi teknik sorumluya (geri alma görevi) ve talep edene bildirilir
    for r in rows(db, "SELECT * FROM tdr_data_requests WHERE status='fulfilled' AND access_until IS NOT NULL AND access_until <= ?",
                  ((date.today() + timedelta(days=3)).isoformat(),)):
        eff = _table_people(db, r["table_id"])
        due = _day(r["access_until"])
        stage = "doldu" if due <= _today() else "yaklasiyor"
        users = [u for u in (eff["custodian"], r["requested_by"]) if u] or authz.role_holders(db, ("ADMIN",))
        n += _notify(db, "data_request.access_expiring", f"Veri erişimi {'sona erdi' if stage == 'doldu' else 'sona eriyor'}: {r['code']}",
                     f"{_label('data_requests', 'kind', r['kind'])} talebinin bitiş tarihi {due}. Teknik sorumlu erişimi geri alır "
                     "veya çıkarılan kopyanın silindiğini doğrular ve talepte 'Erişim geri alındı' olarak kaydeder.",
                     users=users, link=f"#/r/data_requests/{r['id']}", object_type="data_requests", object_id=r["id"],
                     dedupe=f"vt:{r['id']}:{due}:{stage}")
    return n


def _system():
    from ..auth import Principal
    return Principal("system", "ADMIN", "system", "Zamanlanmış görev")


ANONYMIZED_TEXT = "Anonimleştirildi: platform kaydının saklama süresi doldu (K-072)."


@reminder
def subject_request_retention(db, app):
    """KVY-AN-23 (K-072): `privacy.own_record_retention_months` > 0 ise kapanışından (yanıt tarihi) bu süre geçen ilgili kişi
    başvurusunun kişisel alanları (içerik, kişi referansı, yanıt özeti, tarih değişikliği gerekçesi) anonimleştirilir. Kayıt,
    kodu, türü, tarihleri ve denetim izi kalır. Her çalışma denetim izine yazılır. Dönüş: 0 (ileti üretmez)."""
    if not app.enabled("datagov"):
        return 0
    months = int(policy(db, "privacy.own_record_retention_months", 0) or 0)
    if months <= 0:
        return 0
    limit = _add_months(date.today(), -months)
    found = rows(db, "SELECT id, code FROM tdr_subject_requests WHERE status IN ('answered','rejected') AND anonymized_at IS NULL "
                     "AND response_date IS NOT NULL AND response_date < ? ORDER BY id", (limit,))
    now = utcnow()
    for r in found:
        db.execute("""UPDATE tdr_subject_requests SET description=?, subject_reference=NULL, response_summary=?,
            date_change_reason=NULL, anonymized_at=? WHERE id=?""", (ANONYMIZED_TEXT, ANONYMIZED_TEXT, now, r["id"]))
    audit.log(db, _system(), "ANONYMIZE", "subject_requests", None,
              {"months": months, "closed_before": limit, "count": len(found), "codes": [r["code"] for r in found][:500]},
              description=f"Saklama süresi dolan {len(found)} ilgili kişi başvurusu anonimleştirildi")
    return 0


def column_privacy(c):
    authz.check(c.principal, COLUMNS, "read")
    col = crud.get(c.db, COLUMNS, c.params["id"])
    return {
        "categories": rows(c.db, """SELECT k.id, k.name, k.special, cc.source FROM tdr_column_categories cc
            JOIN tdr_personal_data_categories k ON k.id=cc.category_id WHERE cc.column_id=? ORDER BY k.name""", (col["id"],)),
        "suggestions": rows(c.db, """SELECT s.id, s.confidence, s.method, s.evidence, k.name AS category_name, k.special
            FROM tdr_pii_suggestions s JOIN tdr_personal_data_categories k ON k.id=s.category_id WHERE s.column_id=?
            AND s.status='pending' ORDER BY s.confidence DESC""", (col["id"],)),
        "activities": rows(c.db, """SELECT DISTINCT a.id, a.code, a.name, a.status FROM tdr_processing_activities a WHERE
            a.id IN (SELECT activity_id FROM tdr_processing_columns WHERE column_id=?) OR a.id IN (SELECT activity_id FROM
            tdr_processing_tables WHERE table_id=?) ORDER BY a.code""", (col["id"], col["table_id"])),
    }


def supplier_privacy(c):
    """Tedarikçi 360: tedarikçinin veri işleyen/alıcı olduğu faaliyetler ve barındırdığı veri kaynakları."""
    authz.check(c.principal, ACTIVITIES, "read")
    sid = c.params["id"]
    activities = rows(c.db, """SELECT a.id, a.code, a.name, a.status, a.foreign_transfer, a.transfer_countries, p.role, p.dpa_signed,
        p.id AS processor_id, p.contract_id, k.code AS contract_code, k.status AS contract_status, k.end_date AS contract_end
        FROM tdr_processing_processors p JOIN tdr_processing_activities a ON a.id=p.activity_id
        LEFT JOIN tdr_contracts k ON k.id=p.contract_id WHERE p.supplier_id=? ORDER BY a.code""", (sid,))
    for a in activities:
        a["categories"] = [k["name"] for k in activity_categories(c.db, a["id"])]
    sources = rows(c.db, "SELECT id, code, name, platform FROM tdr_data_sources WHERE supplier_id=? ORDER BY name", (sid,))
    missing = {r["id"] for r in rows(c.db, f"""SELECT p.id FROM tdr_processing_processors p WHERE p.supplier_id=? AND
        {DPA_MISSING_SQL}""", (sid, _today()))}                                  # KVY-AN-07 (K-072): tek tanım
    for a in activities:
        a["dpa_missing"] = a["processor_id"] in missing
        a["contract"] = {"id": a["contract_id"], "code": a["contract_code"], "status": a["contract_status"],
                         "end_date": a["contract_end"]} if a["contract_id"] else None
    return {"activities": activities, "sources": sources, "missing_dpa": len(missing)}


# ------------------------------------------------------------------ kayıt

def register(app):
    app.route("GET", API + "/datagov/privacy", privacy_overview)
    app.route("GET", API + "/datagov/risk", risk_list)
    app.route("POST", API + "/datagov/discovery/run", discovery_run)
    app.route("GET", API + "/datagov/discovery", suggestion_list)
    app.route("POST", API + "/datagov/discovery/bulk", suggestion_bulk)
    app.route("POST", API + "/pii_suggestions/{id}/accept", suggestion_accept)
    app.route("POST", API + "/pii_suggestions/{id}/reject", suggestion_reject)
    app.route("POST", API + "/data_tables/{id}/sample-stats", sample_stats)
    app.route("GET", API + "/data_tables/{id}/risk", table_risk)
    app.route("POST", API + "/data_tables/{id}/raise-risk", raise_risk)
    app.route("POST", API + "/data_columns/{id}/categories", column_categories)
    app.route("GET", API + "/data_columns/{id}/privacy", column_privacy)
    app.route("GET", API + "/suppliers/{id}/privacy", supplier_privacy)
    app.route("GET", API + "/processing_activities/{id}/context", activity_context)
    app.route("POST", API + "/processing_activities/{id}/links", activity_links)
    app.route("POST", API + "/processing_activities/{id}/adopt-categories", adopt_observed)
    app.route("GET", API + "/datagov/verbis-export", verbis_export)
    for action in ("submit", "approve", "reject"):
        app.route("POST", f"{API}/dpias/{{id}}/{action}", dpia_action(action))
    app.route("GET", API + "/disposal_runs/{id}/context", disposal_context)
    app.route("POST", API + "/disposal_runs/{id}/generate", disposal_generate)
    app.route("POST", API + "/disposal_runs/{id}/complete", disposal_complete)
    app.route("POST", API + "/disposal_runs/{id}/cancel", disposal_cancel)
    for action in ("approve", "reject", "fulfill", "revoke", "cancel"):
        app.route("POST", f"{API}/data_requests/{{id}}/{action}", request_action(action))
    app.route("GET", API + "/data_requests/{id}/context", request_context)
    app.route("POST", API + "/data_requests/{id}/columns", request_columns)
    app.route("GET", API + "/subject_requests/{id}/context", subject_context)
    app.route("POST", API + "/subject_requests/{id}/tables", subject_tables)
    app.route("GET", API + "/subject_requests/{id}/suggest-tables", subject_suggest_tables)
    app.route("POST", API + "/subject_requests/{id}/tasks", subject_tasks)
    if app.enabled("risks"):
        app.route("GET", API + "/privacy_breaches/{id}/data-assets", breach_assets)
        app.route("POST", API + "/privacy_breaches/{id}/data-assets", breach_assets_set)
