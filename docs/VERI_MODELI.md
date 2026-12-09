# Veri Modeli

Şemanın tek doğruluk kaynağı koddur: her modüldeki `Resource` tanımları. Bu belge neyin neden var olduğunu anlatır.

Ortak kurallar: tamsayı `id`, `code` ve `name` alanları, UTC ISO zaman damgası, İngilizce durum kodları (etiketler arayüzde Türkçe), tüm tablolar `tdr_` önekli.

## İlişkiler

```
org_units ──┐                      supplier_types
            │                            │ (çoktan çoğa)
catalog_items ──┐                        │
                ├── engagements ──── suppliers ──── source_refs (SAP, CRM, dış kaynak kimlikleri)
org_units ──────┘        │               │
(kullanan birimler)      │               ├── supplier_contacts
                         │               ├── contracts
        sla_definitions ─┤               ├── performance_reviews ── review_scores ── review_criteria
        sla_measurements │               ├── performance_events
        responsibilities ┘               ├── supplier_risks ── risk_assessments, risk_actions
                                         └── survey_campaigns ── survey_invitations ── survey_answers
```

## Çekirdek

| Kaynak | Amaç | Önemli alanlar |
| --- | --- | --- |
| `org_units` | İş birimleri (hiyerarşik) | `parent_id`, `manager`; `unit_scope.descendants` açıkken Birim Kullanıcısının yazma kapsamı alt birimleri de içerir (K-075) |
| `supplier_types` | Filtreleme için tipler; bir tedarikçi birden çok tipe girebilir | `code`, `name` |
| `catalog_items` | Alınan ürün ve hizmetler | `kind`: product, service |
| `suppliers` | Tekil tüzel kişi | `tax_id` (tekil; Türkiye'de 10/11 hane), `status`: prospect, active, suspended, offboarding, terminated; `tier`: critical, important, standard; `segment`: strategic, leverage, bottleneck, routine; `owner` (ilişki sahibi); K-064 alanları aşağıda |
| `engagements` | Kim, neyi, kimden, kimin için alıyor | `supplier_id`, `catalog_item_id`, `org_unit_id` (satın alan birim), `beneficiary`: internal, customer; `customer_company_id` (Müşteri türünde şirket; `customer_name` ondan dolar), `business_owner` (hesap veren), `criticality`; `end_date` ≥ `start_date` |
| `engagement_users` | Angajmanı kullanan diğer birimler | çoktan çoğa |
| `responsibilities` | Ek roller ve RACI | tedarikçiye veya angajmana bağlanır; `role`, `raci`, `person` |
| `contracts` | Sözleşme referansı (asıl kayıt SAP/CRM'de) | `source_system` (`source_refs` ile aynı liste: sap, crm, outsourcing, servicenow, manual), `external_id`, `end_date` ≥ `start_date`, `notice_days` (ihbar son günü = bitiş − ihbar süresi); `status` günlük işle tarihe göre güncellenir |
| `source_refs` | Aynı tedarikçinin farklı sistemlerdeki kimlikleri | (`source_system`, `external_id`) tekil |

Temel amaçların karşılığı:

- Tipe göre filtre: `GET /api/tdr/suppliers?type_id=`
- Ürün/hizmet ve kullanan birim raporu: `GET /api/tdr/reports/usage` (ekran `#/usage`, Excel `format=xlsx`)
- Şirkete mi müşteriye mi: `engagements.beneficiary`
- Sahiplik: `suppliers.owner`, `engagements.business_owner`, `responsibilities`; panoda sahibi olmayan kayıt sayısı

## Performans

| Kaynak | Amaç |
| --- | --- |
| `sla_definitions` | Angajman bazında hedef; `direction` ile yüksek mi düşük mü iyi |
| `sla_measurements` | Dönemlik ölçüm; `met` sunucuda hesaplanır; (SLA, dönem) tekil |
| `review_criteria` | Ağırlıklı değerlendirme kriterleri (yönetici tanımlar) |
| `performance_reviews`, `review_scores` | Dönemlik değerlendirme, kriter başına 1-5 puan. `status`: draft, submitted (onay bekliyor), completed; `outcome` (continue, improve, warning, exit) ve `action_plan`; dört göz onayı `submitted_at`, `approved_by`, `approved_at`, `return_note` (K-065) |
| `performance_events` | Olay günlüğü: SLA ihlali, olay, gecikme, eskalasyon, takdir. `reference` tedarikçide tekil (harf farkı gözetilmez); hedefi tutmayan ölçüm `sla_breach` olayını `<SLA kodu>:<dönem>` referansıyla kendiliğinden yazar (K-065) |

## Anket motoru

Üç kullanım tek motordan: tedarikçi memnuniyeti, tedarikçi risk değerlendirmesi, tedarikçiden bağımsız (genel) anketler.

| Kaynak | Amaç |
| --- | --- |
| `survey_templates` | Şablon: `purpose` (satisfaction, risk, general), giriş ve kapanış metni, `status` (draft, published, retired), `version`, `parent_id` (önceki sürüm). Yayımlanınca donar; değişiklik `POST .../copy` ile yeni sürümde |
| `survey_sections` | Bölümler (sıra, başlık, açıklama) |
| `survey_questions` | Soru: `kind` (scale_1_5, nps_0_10, yes_no, single_choice, multi_choice, text, number, date), `code` (S1, S2…), `required`, `weight`, `options_json` (`[{value, label, score}]`), `show_if_json` (`{"question": "S2", "equals" \| "in" \| "min" \| "max": ...}`), `risk_category`, `risk_threshold` (0–100) |
| `survey_campaigns` | Uygulama: `subject` (none = bağımsız, supplier, engagement), `audience` (invited, all), `anonymous`, `min_responses`, dönem, açılış ve kapanış tarihi, sahip, `status` (draft, open, closed) |
| `survey_targets` | Değerlendirilen tedarikçi veya angajman; toplu ekleme listeyle veya süzgeçle (`tier`, `segment`, `type_id`, `org_unit_id`, `criticality`, `due`; `preview`, K-065) |
| `survey_invitations` | Kişi × hedef daveti; `pending`, `answered`. `respondent` etkin platform kullanıcısı; `org_unit_id` verilmezse kişinin tek birimi, sonuçta birim kırılımı (K-065) |
| `survey_responses` | Yanıt: taslak veya gönderildi, 0–100 puan. Anonimde kişi ve davet bağlantısı tutulmaz; kişi anahtarı kampanyaya özgü tuzla özetlenir |
| `survey_answers` | Soru yanıtı ve 0–100 puanı |

Puan: 1–5 ölçek (v−1)×25, tavsiye v×10, seçimler seçenek puanıyla (olumsuz soruda "Evet" düşük puan alabilir), çoklu seçimde ortalama; yanıt puanı ağırlıklı ortalama. Sonuç: yanıt oranı, genel ve bölüm puanı, soru bazında dağılım, ortalama, NPS, metin yanıtları, tedarikçi bazında puan ve risk sinyali (risk kategorili sorunun hedef ortalaması eşiğin altında). Sinyalden `POST .../risk-signals` ile tedarikçi riski açılır; `supplier_risks.origin_ref` aynı sinyalin ikinci kez risk açmasını önler. Angajman konulu kampanyada referansın sonuna `:e<angajman>` eklenir ve risk angajmana bağlanır; sinyal `POST .../risk-signals/link` ile var olan açık riske de bağlanabilir (`risk_signal_links`). Sonuç `GET .../results/export` ile Excel'e aktarılır; sonuçta önceki kampanyaya göre eğilim (`previous`) ve birim kırılımı (`units`) döner (K-065). Anonim kampanyada yanıt sayısı `min_responses` altındaysa ayrıntı gösterilmez. Başlangıçta iki örnek şablon taslak olarak gelir: "Tedarikçi Memnuniyet Anketi" ve "Tedarikçi Risk Değerlendirme Anketi".

## Risk

Model ve kurallar KS GRC ile aynıdır (ayrıntı: `UYUM_SOZLESMESI.md`).

| Kaynak | Amaç |
| --- | --- |
| `supplier_risks` | Risk kaydı: tedarikçi ve isteğe bağlı angajman; risk ifadesi `cause`, `risk_event`, `consequence`; `likelihood`, `impact` (1-5), `appetite` (1-25), `owner`, `status` (open, in_treatment, accepted, closed), `response_strategy` (mitigate, avoid, transfer, accept), `treatment`, `review_date`, `control_risk_ref` (dış kayıt no: önceki sistemdeki veya ITSM aracındaki risk numarası; aranabilir, K-074) |
| `risk_assessments` | Değiştirilemez değerlendirme: `assessor`, `rationale`, `inherent`, `mitigation_pct`, `residual`, o anki `appetite` ve riskin anlık görüntüsü (`snapshot`, azaltıcı önlemler dahil: dayandığı kontrol, son test sonucu, sayılmadıysa gerekçesi). Toplam katkı `risk.max_mitigation_pct` ile sınırlı (K-053) |
| `risk_decisions` | Değiştirilemez karar: kabul, kapanış, yeniden açma; kim, hangi rolle, hangi değerlendirmeye dayanarak, gerekçe ve iştah istisnası gerekçesi; kabulde kategorinin toleransı (`tolerance`) ve tolerans üstü kabulde üst onay dayanağı (`tolerance_reference`, K-066) |
| `risk_actions` | İşleme faaliyeti: `code`, sahip, hedef tarih, öncelik, durum (open, in_progress, validation, completed, cancelled), çözüm, kapanış zamanı; tamamlanma doğrulamadan geçer: `verification_note`, `verified_by` (sahipten farklı), `verified_at` (K-066) |

Hesap: içsel = olasılık × etki; katkı düşük %20, orta %40, yüksek %60, kısmen etkili önlem yarısı (`risk.mitigation_weights`, K-066), toplam en çok `risk.max_mitigation_pct`; artık = içsel × (1 − katkı). Kabul ve kapanış `PATCH /api/tdr/supplier_risks/{id}` ile `assessment_id` (güncel değerlendirme) ve `decision_rationale` ister; değerlendirmeden sonra risk veya iştah değiştiyse yeniden değerlendirme gerekir. İştah üstü kabulü, değerlendirmeyi yapandan farklı bir Yönetici `exception_rationale` ile onaylar. Kabul edilmiş veya kapalı risk yalnızca gerekçeyle yeniden açılır ve yeni değerlendirme ister. Açık faaliyeti olan risk kapatılamaz.

## Uyum (GRC) — K-015

| Tablo | Amaç | Not |
| --- | --- | --- |
| `tdr_standards`, `tdr_clauses` | Standart ve maddeler (hiyerarşik) | `applicable` + `justification`: uygulanabilirlik bildirimi |
| `tdr_processes`, `tdr_objectives`, `tdr_documents` | Süreç, kontrol hedefi, politika/prosedür | Yürürlükteki doküman onay ister |
| `tdr_controls` | Kontrol kütüphanesi | `automation`: iç otomatik kural anahtarı; `performer`, `task_trigger`, `task_start`, `task_due_days`, `task_condition`: icra görevi üretimi (K-038); `test_frequency`: denetçi test sıklığı, boşsa `frequency` (K-054); `owner` ve `performer` kişi alanı: `control_task.person_roles` rollerinden etkin iç kullanıcı (K-067) |
| `tdr_control_{clauses,processes,objectives,risks,documents}` | Kontrol eşlemeleri | Küme olarak değişir (`POST /controls/{id}/links`) |
| `tdr_audits`, `tdr_audit_standards`, `tdr_audit_clauses`, `tdr_audit_processes` | Denetim ve kapsamı (standart, madde, süreç) | `revision` ile eşzamanlı düzenleme koruması; planlı kontrol test edilmeden tamamlanırsa `untested_reason` (`audit.untested_requires_reason`); sonuçlanınca açık kanıt talepleri iptal, kanıt bağı kilitli (K-055) |
| `tdr_audit_plan` | Tamamlanınca dondurulan plan | Değiştirilemez |
| `tdr_evidence`, `tdr_evidence_files`, `tdr_evidence_blobs` | Kanıt ve sürümleri | Dosya sürümleri ve içerik değiştirilemez; SHA-256 |
| `tdr_evidence_{controls,audits,clauses}` | Kanıt bağlantıları | |
| `tdr_executions`, `tdr_execution_evidence` | Kontrol test sonuçları (denetçi, sistem, veri kalitesi) | Değiştirilemez; tanım ve kaynak bilgisi JSON olarak dondurulur; örneklenen icra kayıtları (onaylayan ve onay zamanıyla) `provenance.sampled_tasks`, dönem aralığı, popülasyon, önerilen ve seçilen sayı, yöntem `provenance.sampling`; `status` işleyiş testi, `design_result` tasarım değerlendirmesi (effective, deficient, not_assessed); `source` manual, mcp, system, data_quality (veri kalitesi kuralı, birinci hat ölçümü) (K-067) |
| `tdr_control_tasks`, `tdr_control_task_evidence` | Kontrol görevleri: sahibin/uygulayıcının dönemsel veya olaya bağlı icrası (K-038) | `(control_id, period_key)` tekil; durum open → submitted → completed / returned / cancelled; Yönetici tamamlanmış görevi gerekçeyle yeniden açar (completed → returned, `POST /control_tasks/{id}/reopen`); kontrolün sahibi veya uygulayıcısı değişince açık görevler yeniden atanır (`control_task.reassign_on_change`); yalnızca iş akışı uç noktalarıyla yazılır (K-067) |
| `tdr_control_task_reopenings` | Kontrol görevi yeniden açma geçmişi: görev, gerekçe, ilk icranın görüntüsü (`previous_json`: sonuç, sayılar, not, icra eden, onaylayan, zamanlar, kanıtlar), açan, zaman | Değiştirilemez; genel API'de yalnızca okunur (K-067) |
| `tdr_compliance_snapshots` | Uyum göstergesinin aylık görüntüsü: `period` (YYYY-AA), `scope` (`all` veya `standard:<id>`), `standard_id`, `metrics_json` | Değiştirilemez; (dönem, kapsam) tekil; yalnızca GRC günlük işi yazar; genel API'de yalnızca okunur; panoda son 13 ay (K-067) |
| `tdr_findings`, `tdr_grc_actions` | Bulgu ve düzeltici faaliyet (DÖF) | Doğrulama aşaması, görevler ayrılığı; yeniden açma `reopen_reason` ister; DÖF'ü başlatma ve doğrulamaya gönderme yalnızca sahip, Yönetici, Denetçi (`POST /grc_actions/{id}/progress`) (K-055) |
| `tdr_finding_history` | Bulgu kapanış geçmişi: kapanış, risk kabulü, yeniden açılış (önceki/yeni durum, not, DÖF'süz kapanış gerekçesi, kişi, zaman) | Değiştirilemez (K-055) |
| `tdr_risk_catalog` | Risk senaryoları (risks modülü) | Risk kaydı `catalog_id` taşır |

`tdr_supplier_risks` tek risk kaydıdır: `supplier_id` isteğe bağlı, tedarikçisiz riskte `entity_name` zorunlu (göç 1).
`source` salt okunurdur ve `origin_ref`'ten türetilir: `manual`, `supplier`, `survey`, `cmdb_rule`, `exception`,
`data_asset` (`data_table:<id>`, veri varlığından aktarılan risk). KRİ son ölçümü kırmızıya geçince değerlendirilmiş risk
`needs_reassessment=1` olur ve `kri.red` bildirimi kuyruğa girer (K-060). Göç 8 (K-060): veri varlığı risklerinin kaynağı,
tedarikçi ilişkisi satırının sahibinin firmanın `owner` alanına eşitlenmesi (`tdr_firm_relations.owner`, `relation='supplier'`;
sonrasında iki alan birlikte değişir) ve `survey.cadence_months` açıklaması.

## GRC platformu (K-016 – K-020)

Kayıt kodları sunucuda üretilir (`Resource(code_prefix=...)`, `tdr_sequences`, K-017): SRK şirket, BRM birim, SRC süreç,
TED tedarikçi, ANG angajman, SOZ sözleşme, RSK risk, RIF risk faaliyeti, KRI gösterge, RDD-yıl risk dönemi, RIS iştah,
KHD kontrol hedefi, KTL kontrol, DNT-yıl denetim, KNT-yıl kanıt, BLG-yıl bulgu, DOF-yıl DÖF, DOK doküman, CI konfigürasyon
öğesi, BIA iş etki analizi, BSP süreklilik planı, TAP-yıl tatbikat programı, TAT-yıl tatbikat. Standart referansı, madde no ve politika kodu doğal
tanımlayıcıdır, elle girilir.

```
companies (kendi şirketimiz / müşteri, hiyerarşik)
   │
   ├── supplier_risks ── risk_assessments (değişmez, cycle_id) ── risk_decisions (değişmez)
   │      │   ├── risk_actions        ├── kris ── kri_values (değişmez)
   │      │   ├── risk_cis ── cmdb_cis ── cmdb_relations, ci_exposures (kural maruziyeti)
   │      │   ├── control_risks ── controls ── control_{clauses,processes,objectives,documents}
   │      │   └── objective_risks ── objectives ── processes
   │      └── process_id ── processes (yönetim / ana / destek, hiyerarşik; category_id ── process_categories;
   │                          process_flows: süreç ↔ süreç / dış taraf girdi-çıktı, firma ve doküman bağı;
   │                          process_reviews: dönemsel gözden geçirme, değişmez)
   ├── risk_cycles (dönemsel değerlendirme), risk_appetites (kategori iştahı/toleransı), risk_criteria (ölçekler)
   ├── bias ── bia_impacts (kategori × süre), bia_applications ── cmdb_cis, bia_suppliers, bia_risks, bia_resources
   │     │   superseded_by ── bias (tek geçerli BİA); bcm_versions (onay görüntüsü, değişmez; BİA ve plan)
   │     └── bc_plan_bias ── bc_plans ── bc_plan_steps, bc_plan_applications, bc_strategies,
   │                                     bc_exercises ── bc_exercise_findings ── findings, bc_exercise_participants
   │                                         └── program_id ── bc_exercise_programs (yıllık tatbikat programı)
   ├── cmdb_cis (ServiceNow'dan senkron veya MCP ile itilir)
   └── findings (kaynak: denetim, kontrol testi, tatbikat, ...; clause_id, process_id, risk_id)
documents ── document_revisions (değişmez), document_files + document_blobs (değişmez, SHA-256), document_clauses,
          document_events (değişmez), folder_id ── document_folders, parent_id ── documents (hiyerarşi), process_id ── processes (abbreviation),
          revision_ref_type/revision_ref_id ── bulgu, DÖF, risk, kayıp olayı, KVK ihlali, kriz, yükümlülük (revizyon nedeni)
```

| Kaynak | Amaç | Önemli alanlar |
| --- | --- | --- |
| `companies` | Riskin, BİA'nın, planın, CI'ın ait olduğu şirket | `kind`: own, customer; `parent_id`; `servicenow_ref` (CMDB eşlemesi) |
| `processes` | ISO 9001 süreç haritası | `process_type`: management, core, support; `category_id` (K-039), `parent_id` (döngüsüz, K-057), `position`, `inputs`/`outputs` (serbest metin: diğer girdi/çıktılar), `owner` (kişi alanı, K-050); `review_date` (sonraki gözden geçirme, `process.review_months`), `last_reviewed_at`, `last_reviewed_by` (salt okunur; `POST /processes/{id}/review`, K-070) |
| `process_categories` | Süreç kataloğu kategorileri (K-039) | SKT-; `parent_id`, `standard`, `clause`; kurulumda ISO/IEC 20000-1:2018 madde yapısıyla önerilir, yönetici düzenler. Aktif süreci olan (alt kategoriler dahil) kategori pasifleşmez; pasifleşen kategorinin alt kategorileri de pasifleşir (K-070) |
| `process_reviews` | Süreç tanımının dönemsel gözden geçirmesi (K-070) | Değiştirilemez; `process_id`, `reviewed_by`, `reviewed_at`, `note` (≥ 10 karakter), `previous_review_date`, `next_review_date` |
| `process_flows` | Süreçler arası girdi/çıktı (K-039) | SGC-; `source_id`/`source_party`, `target_id`/`target_party` (bir uç süreç), `name`, `kind`: information, request, document, service, approval; `active` (tekillik pasif kaydı da sayar; pasif bağ yeniden etkinleştirilir, K-057). Uçtaki süreç aktif olmalı; dış uçta `source_party_kind`/`target_party_kind` (firma ilişki türü) ve `source_firm_id`/`target_firm_id` (firmanın o türde etkin ilişkisi olmalı); `document_id` (form / kayıt dokümanı, düz tamsayı, arşivde olmayan) (K-070) |
| `supplier_risks` | Kurumsal risk kaydı (ISO 31000) | `company_id` (zorunlu; seçilmezse `core.default_company`), `process_id`, `org_unit_id`, `risk_type`: threat/opportunity, `source`, `impact_area`, `target_likelihood/impact`, `consulted`; özet: `inherent_score`, `residual_score`, `risk_level`, `last_assessed_at`. `category` değerleri `risk.categories` politikasındadır (kod, ad, etkin; pasif kod yeni ve değişen kayıtta seçilemez, K-075). `risk.confidential_companies` listesindeki şirketin riski ve alt kayıtları satır kuralıyla yalnızca Yönetici, Tedarikçi Yöneticisi, risk sahibi ve riskin biriminin kullanıcılarına görünür (K-075) |
| `risk_criteria`, `risk_appetites`, `risk_cycles` | Risk kriterleri, kategori iştahı ve toleransı, değerlendirme dönemleri | Dönem ilerlemesi döneme bağlı (`cycle_id`) değerlendirmelerden hesaplanır ve kapanışta dondurulur; dönem Planlandı → Açık → Kapalı ilerler, aynı kapsamda tarihleri çakışmaz (K-066); beyan eşiği risklere Yönetici uygulamasıyla yansır (`/risk_appetites/{id}/apply`); değerlendirme şirkete özgü açık döneme, yoksa genel döneme bağlanır (K-053) |
| `kris`, `kri_values` | Anahtar risk göstergeleri ve ölçümleri | Durum eşiklerle sunucuda hesaplanır; MCP ölçüm yazar |
| `kri_value_corrections` | Hatalı KRİ ölçümünün gerekçeli düzeltmesi (K-074) | Değişmez; `value_id`, `value`, `reason`; sunucu `kri_id`, `period`, `previous_value`, `status`, `corrected_by`, `corrected_at` yazar. Ölçümün geçerli değeri en son düzeltmedir; MCP yazamaz |
| `risk_signal_links` | Var olan riske kanıt olarak bağlanan anket sinyali (K-065) | Değişmez; `risk_id`, `origin_ref`, `source` (survey), `campaign_id`, `summary`, `linked_by`, `linked_at`; (risk, referans) tekil. Yalnızca `POST /survey_campaigns/{id}/risk-signals/link` yazar |
| `cmdb_cis`, `cmdb_relations`, `cmdb_sync_runs` | Konfigürasyon öğeleri, bağımlılıklar, değişmez senkron kayıtları | Kaynaktan gelen alanlar senkronla güncellenir; `company_id`, `supplier_id`, `description`, `backup_interval_hours` (yedekleme aralığı, saat; BİA RPO karşılaştırması, K-069) yereldir. Kaynakta kaldırılan CI silinmez, `stale=1` olur: ServiceNow CI'ı tam senkronda (gece görevi `cmdb.full_sync_days` günde bir), MCP CI'ı itmedeki `removed`/`complete` bilgisiyle (K-057). Çalıştırmanın `mode` alanı `full`, `delta` veya `push`tır. `cmdb_relations`: `source` (servicenow, mcp, manual), `stale` (tam okumada görülmeyen kaynak ilişkisi; yeniden görülünce 0), `active`, `note`, `created_by`; elle ilişkiyi Yönetici açar (en az bir ucu elle CI), kaynak ilişkisi portalda değişmez, kaldırma pasifleştirmedir (K-070) |
| `ci_exposures`, `risk_cis` | Kural maruziyetleri (os_eos, app_eos, patch, uptime) ve riskten etkilenen CI'lar | Kural riskleri (rule × şirket) `origin_ref = cmdb:{kural}:{şirket}` ile tekildir |
| `bias`, `bia_impacts`, `bia_applications`, `bia_suppliers`, `bia_risks`, `bia_resources` | İş etki analizi (ISO 22301 8.2.2) | MTPD ve kritiklik etki matrisinden; RTO ≤ MTPD; onay dört göz (hazırlayan ve sahip, kullanıcı adı veya görünen adla); `review_date` sunucuda: onayda ve `POST /bias/{id}/transition` `action: review` (not ≥ 10 karakter) ile `bcm.review_months` eklenir, `last_reviewed_at`, `last_reviewed_by` (K-056). Durum `draft`, `in_review`, `approved`, `superseded`, `archived`; Onayda iken kilitli, `action: return` gerekçeyle (`return_note` ≥ 10) taslağa döner; her onayda `version` artar; `bcm.single_valid_bia` açıkken aynı süreç ve şirketin önceki onaylı BİA'sı `superseded` olur, `superseded_by` yenisini gösterir. Bağ ve kaynak satırlarında `status` (`active`, `removed`): silinmez, kaldırılır ve geri alınır; üst kayıt (`bia_id`) değişmez. `bia_suppliers.committed_rto_hours` (tedarikçi taahhüdü), `alternative` (`none`, `possible`, `ready`); angajman o tedarikçiye ait olmalı. `bia_resources`: `resource_type` (staff, location, equipment, vital_record, other), `name`, `quantity`, `needed_within_hours`, `data_table_id` (veri kataloğu, düz tamsayı). Taslak BİA'dan risk `POST /bias/{id}/risk` (`source = bia`) (K-069) |
| `bc_plans`, `bc_plan_steps`, `bc_plan_applications`, `bc_plan_bias`, `bc_strategies` | Süreklilik ve felaket kurtarma planları (8.4) | Taslak → Onayda (`in_review`) → onaylı; Onayda kilitli, onay ve gerekçeli iade (`return_note`) dört gözle; gönderim ve onayda `bcm.plan_required_fields` ve `bcm.plan_bia_required_types` aranır; adım ve uygulama satırlarında `status` (`active`, `removed`), etkin satırlar 1'den numaralanır, sıra `POST /bc_plans/{id}/order` (yalnızca taslak); `bc_strategies`: strateji seçenekleri (`decision`: proposed, selected, rejected; seçim/ret gerekçeli, `estimated_cost` DECIMAL) (K-069). Onaylı plan değişmez (yalnızca `document_id`), revizyonla sürüm artar; yürürlükten kalkmış plan, adımları, uygulamaları ve BİA kapsamı kilitli (409); gözden geçirme BİA ile aynı (`review_date`, `last_reviewed_at`, `last_reviewed_by`); çevrimdışı kopya `GET /bc_plans/offline` (yönetim, tüm onaylı planlar) ve `GET /bc_plans/{id}/offline` (onaylı plan), indirme EXPORT olarak denetim izinde, tazelik `bcm.offline_copy_days` (K-056) |
| `bc_exercises`, `bc_exercise_findings` | Tatbikatlar (8.5) | Tamamlanınca sonuç ve alınan dersler zorunlu; hedef aşıldıysa "başarılı" olamaz. Yalnızca onaylı plana açılır (gerçek olay hariç); `program_id` (tarih dönem içinde, kapanmış programa eklenmez); iptalde `cancel_reason` ≥ 10 karakter; başarısız sonuç plan sahibine `bcm.exercise_feedback`; bulguyu `bcm.exercise_finding_roles` rolleri açar (K-069) |
| `bc_exercise_programs`, `bc_exercise_participants` | Yıllık tatbikat programı ve katılımcılar (8.5, K-069) | TAP-yıl; `period_start`/`period_end`, `owner`, `status` (draft, active, closed; kapanmışta yalnızca not), `objectives`, `min_types`; kapsama `GET /bc_exercise_programs/{id}/context`. Katılımcı: `name`, `team_role`, `contact`, `response` (pending, responded, no_response, unreachable), `response_minutes`; yalnızca Planlandı tatbikatta değişir |
| `bcm_versions` | BİA ve plan onay görüntüleri (K-069) | Değiştirilemez; `object_type` (bias, bc_plans), `object_id`, `version`, `content_json` (kayıt ve etkin bağlar), `approved_by`, `approved_at` |
| `documents`, `document_revisions`, `document_files`, `document_clauses` | Dokümante edilmiş bilgi (ISO 9001 7.5, K-040) | taslak → kontrolde (`in_check`) → onayda → yayımlandı → arşivde; kod `{tür}-{süreç}-{sıra}`; `folder_id`, `parent_id` (süreç–prosedür–talimat–form), `reviewer`/`checked_by`, `revision_reason`, `superseded_by`, `retain_until` (`retention_years` 0 ise arşiv günü, boşsa politika süresi); her yayın değişmez bir revizyon (`checked_by`, `reason`). Yeni revizyonu sahip veya yönetim seviyesi başlatır (K-057). Kodlama kuralları `POST /documents-rules` ile tek işlemde kaydedilir. K-070: `external`, `issuer` (dış kaynaklıysa zorunlu), `source_version`, `source_date`; `flow_since` (akışta bekleme başlangıcı, `documents.flow_days`); `revision_ref_type`/`revision_ref_id` → revizyonda `reason_ref_type`/`reason_ref_id` (`GET /documents-linked`); imha kararı `disposal_action` (dispose, extend), `disposal_years`, `disposal_note`, `disposal_proposed_by`, `disposal_proposed_at`, `disposed_at`, `disposed_by`; son durum `disposed` (dosya açılmaz); saklama başlangıcı `documents.retention_start` |
| `document_folders` | Doküman klasörleri (K-040) | KLS-; `parent_id`, `category_id` (süreç kategorisi), `doc_types`, `position`, `active`, `external` (dış kaynaklı dokümanların klasörü, K-070); kurulumda önerilir. Alt klasörlerinde doküman olan klasör pasifleşmez; pasifleşenin alt klasörleri de pasifleşir (K-070) |
| `document_events` | Doküman yaşam döngüsü geçmişi (K-040) | değişmez; `event`: created, submitted, checked, returned, approved, revision_started, review_confirmed, archived, disposal_proposed, disposal_rejected, retention_extended, disposed (son dördü K-070) |

## Standartlar, güvence, uyum, olay ve entegrasyon (K-023 – K-027)

| Tablo | Amaç | Kural |
| --- | --- | --- |
| `clause_links` | Standartlar arası madde ilişkisi (eşdeğer, alt küme, üst küme, kesişir, ilgili) | Yönsüz, çift başına tek kayıt; silinmez, pasifleşir; resmî ilişkinin türü değişmez; `source` sunucuda belirlenir (API/form yalnızca `manual`, `suggested`) ve değişmez (K-054) |
| `standards` (+ `library_key`, `license`, `source_sha256`) ve `clauses` (+ `clause_type`, `guidance`, `assessment`, `tags`, `position`) | Kütüphane paketleri ve lisanslı metin içe aktarımı | Kütüphaneden kurulan başvuru amaçlıdır (`active=0`) |
| `evidence_requests` | Kanıt talepleri (PBC) | Kontrol başına tek açık talep; teslim eden inceleyemez; kabulde dosya sürümü ve özeti dondurulur (`accepted_version`, `accepted_sha256`) ve kanıt kontrol, denetim ve maddelere ancak kabulde bağlanır (K-061); sonuçlanan denetimde açık talep iptal olur (K-055) |
| `workpapers` | Çalışma kâğıtları | Hazırlayan gözden geçiremez; gözden geçirilmiş kâğıt değişmez |
| `audit_universe`, `audit_plans`, `audit_plan_items` | Risk bazlı yıllık plan | Hazırlayan onaylayamaz; plan kaleminden denetim açılır |
| `certifications` | Belgelendirme ve gözetim denetimleri | Bitişten 90 gün önce hatırlatma |
| `obligations`, `obligation_controls`, `obligation_clauses` | Mevzuat ve sözleşme yükümlülükleri | Durum etkin kontrollerin güncel sonucundan türetilir (gecikmiş test sayılmaz, `obligation.stale_test_unassessed`; geçerli istisnada `exception`); ikinci hat kaydı: Uyum Sorumlusu ve Yönetici yazar, Denetçi `roles.auditor_second_line` ile (K-054); değişiklik incelemesi `POST /obligations/{id}/complete-review` ile sonuçlanır, sonuç denetim izinde (`REVIEW_COMPLETE`) (K-067) |
| `policy_exceptions` | Politika istisnaları | Tek gereksinim (`subject_type`: kontrol/yükümlülük/doküman); risk bağı (`risk_link`), yüksek/kritikte zorunlu; telafi edici kontrol; süreli (`exceptions.max_days`), dört göz, kapanış (`closed_at`), yenileme zinciri (`renewal_of`, en çok `exceptions.max_renewals`) (K-042); bağlı risk beyandan yüksekse onay `accept_level_gap` ister, kabul denetim izinde (K-054); süresi dolan istisnada kapanış teyidi `closure_confirmed_by`, `closure_confirmed_at`, `closure_note` (`POST /policy_exceptions/{id}/confirm-closure`) ve takip görevi `followup_task_id` (`exceptions.expiry_followup`), hepsi salt okunur (K-067) |
| `attestation_campaigns`, `attestation_units`, `attestations` | Okundu beyanı | Beyanı kişi verir, değişmez; kapanışta kanıt üretilir. Korunan dokümana beyan yoluyla erişim yalnızca kampanya açıkken ve `revision` yürürlükteki revizyonken geçerlidir (K-057). Açık kampanyaya yeni katılanlar `POST /attestation_campaigns/{id}/add-members` ile eklenir; son tarih + `attestation.auto_close_days` gün sonra sistem kapatır (K-067) |
| `user_access`, `user_audits` | Süreli hesap ve dış denetçi kapsamı | Süresi dolan oturum açamaz |
| `loss_events` | Kayıp olayları | Net kayıp sunucuda hesaplanır; para birimi TRY, USD, EUR, GBP, CHF; dövizde olay tarihindeki kur (`fx_rate`) zorunlu, TL karşılığı (`net_loss_try`) sunucuda hesaplanır ve toplamlarda kullanılır (K-053) |
| `privacy_breaches` | Kişisel veri ihlalleri | 72 saat; karar gerekçeli; gecikmede gerekçe zorunlu. İlgili kişilere bildirim ayrı karardır: `subjects_notify_decision` (pending, notify, not_required), `subjects_decision_rationale` (en az 10 karakter), `subjects_decided_by` ve `subjects_decided_at` (sunucu); iki karar verilmeden kapanmaz. `closed_at` kapanışta sunucuda yazılır; kapalı kayıt kilitlidir, saklama süresi (`privacy.own_record_retention_months`) dolunca açıklama ve olası sonuçlar bir kez anonimleştirilir, `anonymized_at` yazılır (`unlock_when`, K-072) |
| `rcsa_campaigns`, `rcsa_items` | Risk ve kontrol öz değerlendirmesi | Yanıtı atanan kişi verir; kalemden tek bulgu (`finding_id`, K-053) |
| `risk_quant_runs` | Nicel risk analizleri (Monte Carlo) | Değiştirilemez |
| `access_reviews`, `access_review_items` | Erişim gözden geçirme (diğer sistemler) | Kişi kendi erişimine karar veremez; kampanyayı Uyum Sorumlusu veya Yönetici açar (K-054). `reviewer` kişi alanı (`access_review.reviewer_roles`); kalemde eşleşen platform kullanıcısı `matched_user` (kendine karar yasağı buna da uygulanır); uygulandı işaretinde `remediation_note`, `remediated_by`, `remediation_evidence_id`, kararı veren işaretleyemez (`access_review.remediation_separation`) (K-067) |
| `platform_access_reviews` (PEG-), `platform_access_items` | Platform erişim gözden geçirmesi (çekirdek, Yönetim) | Kapsamdaki hesapların erişimi başlatınca donar; kişi kendi hesabına karar veremez; Yönetici uygular (devre dışı, değişiklik); tamamlanınca kanıt (K-042). Gözden geçiren oluşturan ve başlatandan farklı; vekâleten karar gerekçeli ve `decided_on_behalf` işaretli; değişikliği karar veren uygulayamaz (`platform_access.apply_separation`) (K-054) |
| `bc_incidents`, `bc_incident_plans`, `bc_incident_tasks`, `bc_incident_log`, `bc_incident_bias` | Kriz yönetimi | Günlük değiştirilemez, kapanmış krizin günlüğüne yazılmaz; `commander` kişi alanı (en az Yazma seviyesinde etkin kullanıcı, boşsa ilan eden), lider kendi krizinde kriz ekibi yetkisi taşır; kurtarma süresi ilan → `recovered_at` (yoksa kapanış); kapanışta devreye alınan her plan için gerçek olay tatbikatı (`bc_incident_plans.exercise_id`) (K-056). `loss_event_id` (kayıp olayı) ve `external_ref` (ITSM büyük olay no, serbest metin; ServiceNow'a yazılmaz); `bc_incident_bias` etkilenen BİA'lar (`source`: plan, manual; RTO geri sayımı); görevde `due_at` (gecikme uyarısı `crisis.task_overdue`, atama `crisis.task_assigned`), plan dışı görev `POST /bc_incidents/{id}/tasks`, atama `POST /bc_incident_tasks/{id}/assign`, kriz güncelleme `POST /bc_incidents/{id}/update`; İletişim günlüğünde `audience` zorunlu (K-069) |
| `integrations`, `notifications` | Entegrasyon tanımları ve bildirim kutusu | Sırlar Fernet ile şifreli, API'den dönmez |

## Veri yönetişimi ve yol haritası (K-028)

| Tablo | Amaç | Kural |
| --- | --- | --- |
| `data_domains` | Veri alanı (Müşteri, Satış, Finans...), sorumlu birim, veri sahibi ve veri yöneticisi | Alt alan üstten devralır; Birim Kullanıcısı kapsamı buradan gelir |
| `data_sources` | Sistem (SAP HANA, ServiceNow, Dynamics 365, Power BI, veritabanı, dosya); CI, tedarikçi, teknik sorumlu | Konum alanına sır yazılamaz |
| `data_tables` | Tablo, görünüm, CRM varlığı, anlamsal model, dosya | (kaynak, şema, ad) tekil; yalnızca içe aktarım veya toplayıcı oluşturur (K-058); "kaynakta kaldırıldı" yalnızca içe aktarımla; kaynak değiştirilemez |
| `data_columns` | Kolon: teknik meta veri, iş adı ve açıklama, sınıf, kişisel veri, kritik veri öğesi | (tablo, ad) tekil; yalnızca içe aktarım veya toplayıcı oluşturur (K-058); tip değişince önceki tip saklanır; silinmez |
| `glossary_terms` | İş sözlüğü | Dört göz; onaylı terim değişiklik önerisiyle değişir; kullanım dışı bırakılır, silinmez |
| `glossary_term_versions` | Terim sürümleri | Değiştirilemez; her onay bir sürüm |
| `term_columns`, `term_tables`, `term_relations` | Terim ↔ kolon, terim ↔ tablo, ilişkili terimler | Kullanım dışı terim yeni kolona bağlanamaz |
| `term_record_sets` | Kayıt (satır) düzeyinde terim bağı (K-041): terim + tablo + en çok üç koşul (`conditions_json`), okunur `summary` | TKB-; tablo değişmez; platform kaydı okumaz, yalnızca tanımı ve SQL'i üretir; kopuk küme sağlık kontrolünde |
| `data_criticality_levels` | Kritiklik seviyeleri (K-041): ad, sıra, tanım, ölçüt, gereklilikler, `cde`, `dq_required`, `review_months`, `document_id`; bekleyen öneri `pending_json`, `pending_by`, `pending_note`, `pending_at` (K-058) | Kurulumda dört seviye önerilir; kullanılan seviye pasifleşmez; kullanımda terimi olan seviyede `cde`, `dq_required`, `review_months` yalnızca öneri ve başka yöneticinin onayıyla değişir; onaylanan CDE değişikliği onaylı terimlerde sürüm üretir |
| `data_classification_levels` | Gizlilik sınıfı tanımları (K-041): tanım, örnekler, koruma kuralları, `document_id` | Dört sabit sınıf; yalnızca metin düzenlenir |
| `datagov_kpi_snapshots` | Gösterge geçmişi (K-041): gün, gösterge, pay, payda, değer | Değiştirilemez; (gün, gösterge) tekil; yalnızca günlük zamanlanmış görev yazar (K-058) |
| `glossary_terms.criticality_id` | Terimin kritiklik seviyesi | `is_critical` seviyeden türetilir |
| `catalog_imports` | İçe aktarım geçmişi (yapı ve iş açıklamaları) | Değiştirilemez |
| `catalog_changes` | Şema değişiklikleri (eklenen, kaldırılan, geri gelen, tipi değişen) | Değiştirilemez; ilk yüklemede yazılmaz |
| `roadmap_items` | Uygulama içi yol haritası | Sürüm maddesi dosyadan eşitlenir, yalnızca hedef ve kurum notu değişir |

## KVKK ve sınıflandırma (K-029)

| Tablo | Amaç | Kural |
| --- | --- | --- |
| `personal_data_categories` | VERBİS kategorileri ve keşif sözlüğü (güçlü/zayıf anahtar kelimeler) | Özel nitelikli işareti; veri yönetişimi ofisi düzenler |
| `data_subject_groups` | İlgili kişi grupları | Başlangıç listesi önerilir |
| `column_categories` | Kolonun kişisel veri kategorileri | Kategori kolonu kişisel/özel nitelikli yapar, sınıfı yükseltir |
| `pii_suggestions` | Keşif önerileri (yöntem, güven, gerekçe) | Kolon + kategori tekil; reddedilen yeniden açılmaz |
| `processing_activities` (+ `processing_categories`, `processing_subjects`, `processing_columns`, `processing_tables`, `processing_processors`) | İşleme envanteri (VERBİS) | Hukuki sebepsiz etkinleşmez; eksikler kural olarak hesaplanır. `processing_processors.contract_id`: DPA hükmünü içeren sözleşme (aynı tedarikçinin); süresi dolmuş veya sona ermiş sözleşme DPA eksiği sayılır (K-072) |
| `dpias` | Veri koruma etki değerlendirmesi | Hazırlayan onaylayamaz; onaylı değişmez. Onayda sunucu `review_date` (`privacy.dpia_review_months`), `activity_snapshot` (faaliyetin onay anındaki ölçütleri, JSON) ve artık risk politikadaki düzeydeyse açılan risk kaydını `risk_id` yazar (K-072) |
| `retention_rules` | Saklama ve imha kuralları | Tablolara (`data_tables.retention_rule_id`) ve faaliyetlere bağlanır |
| `disposal_runs`, `disposal_items` | Periyodik imha | En çok 6 ay (politika 1–6); tamamlanan değişmez; "Yapılamadı" kalem en az 10 karakter not ister, tamamlamada bulgu ve DÖF açılır, kalemde `action_id` (salt okunur, K-059). Tamamlama `privacy.disposal_completion_control` denetiminden geçer (varsayılan dört göz); açık kayıt gerekçeyle iptal edilir: `cancel_reason`, `cancelled_by`, `cancelled_at` (sunucu, K-072) |
| `data_requests`, `data_request_columns` | Veri talepleri | Talep eden onaylayamaz; kişisel veride işleme faaliyeti zorunlu. Türler erasure ve rectification (başvurudan) ile genişledi; `fulfillment_method` (`privacy.request_methods` listesinden), `revoked_by`, `revoked_at`, `revocation_note` (durum `revoked`: erişim geri alındı), `subject_request_id` (başvurudan açılan görev); hepsi sunucuda yazılır (K-072) |
| `subject_requests`, `subject_request_tables` | İlgili kişi başvuruları | 30 gün; kimlik doğrulaması; kısıtlı okuma. Silme ve düzeltmede her incelenen tablonun görevi (`data_requests.subject_request_id`) sonuçlanmadan yanıtlanmaz. Kapanmış kayıt kilitlidir; saklama süresi (`privacy.own_record_retention_months`) dolunca içerik, kişi referansı, yanıt özeti ve tarih gerekçesi bir kez anonimleştirilir, `anonymized_at` yazılır (`unlock_when`, K-072) |
| `breach_data_tables` | İhlalden etkilenen veri varlıkları | Kategoriler ve kişi grupları önerilir |
| `risk_data_tables` | Risk kaydına aktarılan veri varlıkları | Tablo başına bir açık risk |

## Otomatik toplama (K-030)

| Tablo | Amaç | Kural |
| --- | --- | --- |
| `data_collectors` | Toplayıcı: kaynak, bağlayıcı, beklenen sıklık, kapsam, örnek satır sayısı, kaldırma eşiği, son durum | Kod sunucuda (TPL-); iptal edilen değişmez ve yeniden etkinleşmez |
| `collector_keys` | Toplayıcı anahtarının SHA-256 özeti | API'de görünmez; anahtar yalnızca oluşturma/yenilemede bir kez döner |
| `collector_events` | Çalıştırma geçmişi (gönderim, ön izleme, hata, ret) | Değiştirilemez |
| `catalog_imports.collector_id` | İçe aktarımı yapan toplayıcı | Dosya yüklemesinde boş |
| `data_sources.change_notice` | Şema değişikliği bildirimi: tümü, yalnızca önemli, yok | Varsayılan tümü |

## Soy kütüğü ve etki analizi (K-031)

| Tablo | Amaç | Kural |
| --- | --- | --- |
| `lineage_edges` | Kaynak tablo[.kolon] → hedef tablo[.kolon]; tür, dönüşüm, iş, kaynağı (elle, Excel, OpenLineage, dbt) | İki uçta kolon birlikte veya hiç; aynı bağlantı tekil; kapsam hedef tablonun biriminden; otomatik bağlantı `last_seen_at` ile izlenir, silinmez |
| `lineage_jobs` | Veri akış işleri (ETL, Airflow görevi, dbt projesi) | Kod sunucuda (AKS-); ad alanı + ad tekil |
| `lineage_events` | OpenLineage olayları: yalnızca veri seti adları ve kolon eşlemesi | Değiştirilemez; eşlenemeyen veri setleri yeniden işlenebilir |
| `data_table_controls` | Veri varlığına bağlı kontroller | Etki analizinde listelenir |
| `data_sources.lineage_namespace` | OpenLineage ad alanları (virgülle) | Veri seti eşlemesi |
| `data_collectors.connector = openlineage` | OpenLineage alıcısı (toplayıcı anahtarı, `Authorization: Bearer`) | Yalnızca `/api/tdr/collector/openlineage` |

## Veri kalitesi (K-032)

| Tablo | Amaç | Kural |
| --- | --- | --- |
| `dq_rules` | Kalite kuralı: tablo[.kolon], tür, parametreler (JSON), boyut, eşik, önem, sahip, isteğe bağlı GRC kontrolü ve sözlük terimi (`term_id`, K-041) | Kod sunucuda (VKK-); tanım `dq_sql` ile doğrulanır; referans aynı kaynakta; özel SQL yalnızca yönetici; kapsam tablonun biriminden |
| `dq_results` | Kural sonuçları: kontrol edilen, hatalı, ölçüm, geçme oranı, kaynak (toplayıcı/elle), `sampled` ve `population` (K-058) | Değiştirilemez; değerlendirme platformda; örneklemede ileti okunan / toplam oranını taşır |
| `dq_profiles` | Kolon profili: örnek büyüklüğü, boş, farklı değer, uzunluk, (hassas olmayan) en küçük/en büyük | Değiştirilemez; değer listesi yok |
| `dq_table_stats` | Tablo satır sayısı ölçümleri (katalog, satır sayısı kuralı) | Değiştirilemez; hacim anomalisi tabanı |
| `dq_anomalies` | Hacim anomalisi | Değerlendirme notuyla kapanır |
| `data_collectors.profile_rows` | Toplayıcının profil örnek büyüklüğü | 0: kapalı |
| `findings.source = data_quality` | Kontrole bağlı olmayan kuralın bulgusu | Tekrar eden başarısızlık sayacı artırır |

## Veri yönetişimi açık noktaları (K-071)

| Tablo / alan | Amaç | Kural |
| --- | --- | --- |
| `impact_notices` | Etki bildirimi (ETB-): değişen tablo[.kolon], not, planlanan tarih, değişiklik kaydı (`change_ref`), alıcılar (`people_json`), etkilenen nesne sayısı, durum (planlandı, gerçekleşti, değişiklik görülmedi, iptal), sonuç notu | Yalnızca `POST /data_tables/{id}/impact/notify` oluşturur; durum ve sonucu günlük görev yazar (katalog değişiklikleriyle karşılaştırma); sonuçlanan bildirimin tarihi değişmez; silinmez |
| `impact_notice_responses` | Alıcının yanıtı: bilgi alındı (`ack`) veya gerekçeli itiraz (`objection`) | Değiştirilemez; kişi başına en yeni yanıt geçerli; itiraz gönderene bildirilir |
| `telemetry_archives` | Süresi dolan ölçüm kayıtlarının özeti: tür, kesim zamanı, satır sayısı, ilk/son zaman, anahtar başına özet (`summary_json`) | Değiştirilemez; günlük görev yazar; silme ve arşiv aynı işlemde |
| `purge_windows` | Saklama penceresi: tablo ve kesim zamanı | Yalnızca saklama görevi aynı işlem içinde açıp kapatır; değiştirilemez kayıtta silme yalnızca açık pencerede ve kesimden eski satırda geçer |
| `datagov_domain_kpi_snapshots` | Veri alanı gösterge geçmişi: gün, veri alanı, gösterge (katalog, sözlük bağı, sahip, veri yöneticisi), pay, payda, değer | Değiştirilemez; (gün, alan, gösterge) tekil; günlük görev yazar |
| `data_domains.ownership_confirmed_at`, `ownership_confirmed_by` | Veri sahibinin son sahiplik teyidi | Salt okunur; yalnızca alanın sahibi `POST /data_domains/{id}/confirm-ownership` ile yazar |
| `data_tables.unmapped_count`, `unmapped_total`, `unmapped_at` | Toplayıcının saydığı, hiçbir kayıt kümesine girmeyen kayıt ve toplam kayıt | Salt okunur; yalnızca sayı |
| `term_record_sets.matched_count`, `matched_at` | Toplayıcının saydığı, koşula uyan kayıt | Salt okunur; 0 ise sağlık kontrolünde |
| `data_criticality_levels.questions` | Seviye seçim soruları (satır başına bir) | Boşsa önerilen seviye adlarında öneri soruları |
| `data_collectors.expected_host`, `unexpected_host`, `unexpected_host_at` | İlk gönderimde sabitlenen sunucu ve farklı sunucudan gelen gönderim | `connector` oluşturulduktan sonra değişmez; beklenen sunucuyu yönetici değiştirir, işaret kalkar |
| `dq_rules.pass_streak`, `status_reason`, `pending_result_json`, `pending_by`, `pending_at` | Son başarısızlıktan beri art arda geçen sonuç, son durum değişikliğinin gerekçesi, teyit bekleyen elle sonuç | Durum değişikliği gerekçe ister; CDE terimine bağlı etkin kuralı terimin sahibi veya yönetici kapatır |
| `dq_results.evidence_id`, `confirmed_by` | Elle sonucun kanıtı (KNT-) ve dört göz teyidi | Kanıt politikayla zorunlu; kontrole bağlı kuralda giren teyit edemez |

Uç noktalar: `POST /data_tables/{id}/carry-over`, `POST /data_domains/{id}/confirm-ownership`, `POST /glossary_terms/{id}/reviewed`, `POST /glossary_terms/{id}/move-links`, `POST /datagov/criticality-suggest`, `POST /impact_notices/{id}/respond`, `POST /dq_rules/{id}/results/confirm`, `GET /data_tables/{id}/upstream-quality`, `GET /datagov/telemetry`. Değiştirilemez ölçüm kayıtları (`collector_events`, `dq_results`, `dq_profiles`, `dq_table_stats`, `lineage_events`) `datagov.telemetry_retention_days` süresinden sonra özetlenip silinir; her anahtarın en yeni kaydı korunur.

## Denetim ve güvence açık noktaları (K-068)

| Tablo / alan | Amaç | Kural |
| --- | --- | --- |
| `auditor_competences` | Denetçi yetkinliği: kullanıcı, standart (boşsa genel), düzey (`lead_auditor`, `auditor`, `technical_expert`, `trainee`), yeterlilik, geçerlilik, etkin | Yalnızca Yönetici yazar; `username` kişi alanıdır (`people.require_user`); denetim ekibi yetkinlik uyarıları buradan (ISO 19011 md. 7) |
| `audit_report_distributions` | Mühürlü rapor sürümünün dağıtımı: denetim, sürüm, SHA-256, alıcılar (`recipients` JSON: ad, kullanıcı adı), not, yayımlayan, zaman | Değiştirilemez; yalnızca `POST /audits/{id}/report/publish` yazar; sonuçlanmış denetimde ve mühürlü sürüm varken |
| `soa_versions` | Onaylı SoA sürümü: standart, sürüm, içerik (JSON), SHA-256, not, onaylayan, zaman | Değiştirilemez; (standart, sürüm) tekil; yalnızca Yönetici `POST /standards/{id}/soa/approve` ile yazar; `GET /standards/{id}/soa?version=N` mühürü doğrular |
| `clauses.inclusion_justification` | Uygulanabilir maddenin dahil etme gerekçesi | SoA'da ve CSV'de; boş olanlar `missing_inclusion` ile sayılır |
| `evidence.external_visible` | Kısıtlı kanıtın dış denetçiye ayrıca açılması | Salt okunur; yalnızca yükleyen, Denetçi veya Yönetici `POST /evidence/{id}/external-access` ile gerekçeli yazar; iz `EXTERNAL_ACCESS` |
| `findings.escalation_status`, `escalation_note`, `escalation_by`, `escalation_at` | Katılmama yanıtının Yönetici kararı (`pending`, `maintained`, `risk_accepted`) | Salt okunur; yanıt "katılmıyorum" olunca `pending` (`finding.disagreement_escalation`); karar `POST /findings/{id}/escalation` |
| `grc_actions.action_type`, `effectiveness_due`, `verification_execution_id`, `return_note` | DÖF türü (`correction`, `corrective`, `preventive`), etkinlik kontrol tarihi, doğrulamadaki yeniden test, iade gerekçesi | Yeniden test aynı kontrolün, faaliyetten sonraki başarılı sonucu; `action.verification_requires_test` önceliklerinde zorunlu; iade yalnızca `POST /grc_actions/{id}/return` |
| `workpapers.execution_id` | Kâğıdın dayandığı test sonucu | Aynı denetim ve kontrol; gönderimde son sonuç bağlanır, sonuç çelişirse gönderilemez |
| `audit_universe.ci_id` | Uygulama türündeki birimin CMDB kaydı | CMDB modülü kapalı olabileceği için yabancı anahtar değil; varlığı kayıtta doğrulanır |
| `audit_plans.objectives`, `program_risks`, `approval_note`, `review_note`, `reviewed_by`, `reviewed_at` | Program hedefleri ve riskleri, kapasite aşımında onay gerekçesi, son program gözden geçirmesi | Onaylı planda yalnızca `program_risks` ve `notes` değişir; gözden geçirme `POST /audit_plans/{id}/review` |

Kurallar politikadadır: `audit_plan.weights`, `audit_plan.selection`, `audit.transitions`, `audit.results_require_start`, `audit.independence`, `finding.due_days`, `finding.response_days`, `finding.disagreement_escalation`, `finding.closure_requires_root_cause`, `action.verification_requires_test`, `soa.stale_tests_partial`, `audit.external_soa`, `audit.external_read_log`. Bildirim olayları: `finding.response_overdue`, `finding.escalated`, `action.returned`, `audit.report_published`. Günlük görevler süresi geçen kanıtı `expired`, bitiş tarihi geçen sertifikayı `expired` yapar. Dış denetçinin başarılı okumaları denetim izine `READ` olarak yazılır.

## Mevzuat boşluk analizi ve yapay zekâ envanteri (K-033, K-034)

| Tablo | Amaç | Notlar |
|---|---|---|
| `regulation_assessments` | KVKK/GDPR maddesinin uyum değerlendirmesi | Madde başına tek kayıt (`clause_id` benzersiz); durum uyumlu, kısmen, uyumsuz, değerlendirilmedi; kısmen/uyumsuzda açık zorunlu; değerlendiren ve zaman sunucuda; yalnızca `POST /datagov/regulation/assess` ile yazılır; sürüm aktarımında `carried_from_id` önceki sürümdeki maddeyi gösterir (K-059) |
| `regulation_assessment_history` | Değerlendirme geçmişi (değiştirilemez) | Her değerlendirme ve sürüm aktarımı: madde kodu, mevzuat sürümü, işlem (`assess`, `carry_over`), durum, not, sorumlu, hedef tarih, değerlendiren, işlemi yapan (K-059) |
| `ai_systems` | Yapay zekâ sistemleri (YZS-) | Rol, kaynak, tedarikçi, model, yaşam döngüsü, sahip, birim (birim kapsamı), kişisel veri, otomatik karar, insan gözetimi, bildirim, log süresi, işleme faaliyeti, VKED, FRIA; `risk_class`, `risk_basis`, `classification_json` yalnızca sihirbazla (`POST /ai_systems/{id}/classify`) yazılır; sınıfı etkileyen alan değişince `reclassify_reason` (salt okunur) yazılır, sihirbaz temizler; yasaklı sınıfta geliştirme/pilot/kullanım aşamasına geçilmez (K-059) |
| `ai_system_tables` | Sistemin veri varlıkları | Kullanım: eğitim, ince ayar, girdi, çıktı, referans; `POST /ai_systems/{id}/tables` listeyle eşitler |

Uç noktalar: `GET /datagov/regulation?code=KVKK|GDPR` (madde, gösterge, kontrol, değerlendirme, özet), `POST /datagov/regulation/finding`, `POST /datagov/regulation/crosswalk`, `POST /datagov/regulation/carry-over`, `GET /datagov/regulation/clauses/{id}/history`, `GET /datagov/ai`, `GET /datagov/ai/export`, `GET /ai_systems/{id}/context`, `GET /data_tables/{id}/ai-systems`, `GET /roles/matrix[?format=csv]` (K-035). Mevzuat metinleri `tdr_standards`/`tdr_clauses` içindedir (kütüphane anahtarları `kvkk-6698`, `gdpr-2016-679`).

## İş akışı ve kaynak bulma (kapalı modüller)

| Kaynak | Amaç |
| --- | --- |
| `workflow_definitions` | Sürüm numaralı süreç tanımı (durumlar, geçişler, korumalar) |
| `workflow_instances`, `workflow_history` | Çalışan süreç ve değiştirilemez geçmişi |
| `policies` | Kural parametreleri, örneğin `sourcing.min_quotes = 3` |
| `needs` | İş ihtiyacı |
| `need_candidates` | Aday tedarikçiler; `origin`: existing, new; `selected` |
| `quotes` | Teklifler |

Varsayılan akış: Taslak → Aday İnceleme → (mevcut tedarikçi seçildiyse) Onay, değilse Teklif Toplama → (en az N teklif) Değerlendirme → (kazanan seçildi) Onay → Tamamlandı.

## Destek tabloları

`audit_log` (denetim izi; KS GRC `activity_log` ile aynı sütun adları), `idempotency` (tekrar koruması), `import_batches` (`status`: dry_run "Deneme (yazılmadı)", applied "Uygulandı") ve `import_rows` (aktarım geçmişi).

K-062 ile eklenenler:

| Kaynak / alan | Amaç |
| --- | --- |
| `policies.change_reason` | Son değer değişikliğinin gerekçesi (insan değişikliğinde en az 10 karakter, zorunlu) |
| `policies.pending_value_json`, `pending_reason`, `pending_by`, `pending_at` | Çift onaylı parametrede (`policy.dual_control`) ikinci Yönetici onayını bekleyen öneri; `POST /policies/{id}/decide` (approve, reject, withdraw) |
| `auth_sessions.last_seen_at` | Oturumun son etkinlik zamanı (en çok dakikada bir yazılır); `session.idle_minutes` ve `session.max_hours` buna ve `created_at`'e göre uygulanır |
| `health_snapshots` | Günlük sağlık puanı (değiştirilemez; `snapshot_date` tekil, `score`, `checks_json`); `grc.run` işi Yönetici görünümüyle yazar, sağlık ekranı son 30 günü gösterir |

K-064 ile eklenenler (Bölüm 02 firma ve tedarikçi):

| Kaynak / alan | Amaç |
| --- | --- |
| `suppliers.status_reason`, `status_changed_at`, `status_changed_by` | Son tedarikçi durumu değişikliğinin gerekçesi, zamanı ve yapanı; geçişler `supplier.status_transitions`, gerekçe `supplier.status_reason_statuses`, onay `supplier.status_approval`, Aktif ön koşulları `supplier.activation_requirements` parametrelerindedir (`GET /suppliers/{id}/lifecycle`) |
| `suppliers.tier_basis` (JSON ölçüt anahtarları), `tier_score`, `tier_reason`, `tier_assessed_at`, `tier_assessed_by` | Kritiklik dayanağı; ölçüt ve eşikler `supplier.tier_criteria`. Yalnızca `GET/POST /suppliers/{id}/tier` yazar |
| `suppliers.merged_into_id` | Birleştirilerek kapatılan firmanın kalan firması; dolu firmaya yeni bağ kurulmaz, kişi değiştiremez (`GET/POST /suppliers/{id}/merge`, yalnızca Yönetici) |
| `firm_relation_periods` | Değiştirilemez ilişki dönemi geçmişi: sona ermiş ilişki yeniden başlatılınca önceki dönem (`relation_id`, `relation`, `owner`, `start_date`, `end_date`, `note`, `recorded_by`) |
| `offboarding_checks` | Çıkış kontrol listesi işaretleri (`supplier_id`, `item` tekil çift, `label`, `done`, `note`, `checked_by`, `checked_at`); maddeler `supplier.offboarding_checklist`, engelleme `supplier.offboarding_block` (`GET/POST /suppliers/{id}/offboarding`) |
| `source_refs` taşıma | `POST /source_refs/{id}/move` (gerekçeli, MOVE izi); eskime eşiği `source_refs.stale_days` |
| `engagement_users` okuma | `GET /engagements/{id}/users` (düzenleme penceresi için mevcut liste) |
| `quotes.currency` | `sourcing.currencies` listesinden; teklif veren ihtiyacın adayı olmalı. Onayda kazanana Aday tedarikçi ilişkisi ve Planlandı angajman açılır |

Yeni parametreler: `firm.tax_id_check`, `company.end_relation_on_change`, `engagement.customer_company_required`, `contract.warning_days`, `contract.auto_status`, `source_refs.stale_days`, `sourcing.currencies` ve yukarıdaki `supplier.*` kodları. Yeni bildirim olayı: `contract.ending`. Firma İlişkileri (`firm_relations`) ve Şirketler (`companies`) toplu içe ve dışa aktarılır.

K-066 ile eklenenler (risk yönetimi):

| Kaynak / alan | Amaç |
| --- | --- |
| `risk_appetites.status` (draft, returned, approved), `version`, `prepared_by`, `approved_by`, `approved_on`, `review_note`, `pending_json`, `pending_by`, `pending_at` | İştah beyanında dört göz: kişinin açtığı beyan taslaktır, başka bir Yönetici onaylayınca geçerli olur (`POST /risk_appetites/{id}/decide`: approve, reject, withdraw); onaylı beyandaki değişiklik öneri olarak bekler. `approved_by` ve `approved_on` onaydan yazılır, elle girilmez |
| `risk_appetites.appetite_tl`, `approval_reference` | TL cinsinden yıllık kayıp eşiği (nicel analizde beklenen yıllık kayıpla karşılaştırılır); yönetim kararının numarası ve tarihi |
| `risk_appetite_versions` | Onaylı beyanın her sürümü (değiştirilemez; `appetite_id` + `version` tekil): eşikler, metin, hazırlayan, onaylayan, onay zamanı; `GET /risk_appetites/{id}/versions` |
| `supplier_risks.reassessment_reason` | "Yeniden değerlendirilmeli" işaretinin nedeni (kırmızı KRİ, başarısız kontrol testi, yeni kayıp olayı, öz değerlendirme sapması); yeni değerlendirme işareti ve nedeni kaldırır |
| `risk_reviews` | "Gözden geçirildi, değişiklik yok" kaydı (değiştirilemez): `reviewer`, `note`, o anki durum, seviye ve artık puan, önceki ve sonraki gözden geçirme tarihi; `POST /supplier_risks/{id}/review`, sonraki tarih `risk.review_months` sınırını aşamaz |
| `risk_cycles.closed_at`, `result_json` | Dönem kapanışında dondurulan kapsam, ilerleme, risk listesi ve dönem sonundaki risk profili (seviye dağılımı, iştah ve tolerans üstü, içsel ve artık ısı haritası) |
| `risk_reports` | Tarihli yönetim raporu (RRP-, değiştirilemez): `as_of`, `company_id`, `content_json`, `sha256`; `GET /risks/report` (canlı), `POST /risk_reports` (mühürle), `GET /risk_reports/{id}/content` (bütünlük denetimiyle) |
| `kris.created_at` | Ölçümü olmayan göstergede ilk ölçüm döneminin başlangıcı; sonraki ölçümün son günü `GET /kris/{id}/schedule` |
| `rcsa_items.revision`, `applied_at`, `applied_by` | Yanıt revizyonu (önceki yanıt denetim izinde); sapan sonucun riske aktarımı (`POST /rcsa_items/{id}/apply`, kalem başına bir kez) |
| `rcsa_campaigns.unanswered_at_close` | Kapanışta yanıtsız kalan kalem sayısı (liste denetim izinde) |
| `loss_events.change_reason` | Kapanmış olayın tutarı değiştiğinde veya olay yeniden açıldığında yazılan gerekçe |
| `risk_quant_runs.basis` (loss_data, expert, external, mixed), `rationale` | Nicel girdilerin dayanağı ve gerekçesi (zorunlu) |

K-073 ile eklenenler (yerel modda TOTP ikinci etkeni):

| Kaynak / alan | Amaç |
| --- | --- |
| `user_totp` | Yerel hesabın TOTP kaydı: `user_id` (tekil), `status` (pending: kurulum onay bekliyor, active), `secret_sealed` (Fernet ile şifreli sır; API'ye, listelere ve ize dönmez), `last_step` (son kabul edilen 30 saniyelik adım; tekrar oynatma koruması), `created_at`, `enabled_at`. API'si yoktur; kullanıcı `/api/mfa/*`, Yönetici `POST /users/{id}/reset-mfa` ile yönetir; kapatma ve sıfırlama kaydı siler. Veri taşıma dökümüne girmez |
| `login_challenges` | Parola adımı geçmiş, kod bekleyen giriş: `token_hash` (belirtecin SHA-256 özeti), `user_id`, `attempts` (en çok 5), `created_at`, `expires_at` (5 dakika). Tek kullanımlıktır; kullanılınca, süresi dolunca, hak bitince veya yeni parola adımında silinir. Veri taşıma dökümüne girmez |
| `platform_access_items.second_factor` | Gözden geçirme başlatıldığında hesabın girişteki ikinci etkeni: `totp`, `none` (politika `off` ise TOTP'li hesap da), `entra` |
| `policies` `auth.local_mfa` | `off`, `optional` (varsayılan), `required`; `required` sır saklama anahtarı olmadan kaydedilmez |
