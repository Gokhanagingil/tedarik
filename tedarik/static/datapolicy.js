'use strict';
/* Veri yönetişimi tanımları ve göstergeleri (K-041): kritiklik ve gizlilik tanımları sayfası (#/glossary/levels), paneldeki
   yönetişim göstergeleri (hedef, eğilim), kayıt düzeyi terim bağları (kayıt kümesi, kod tablosu eşleme) ve terim sayfasında
   veri kalitesi bölümü. datagov.js, quality.js ve app.js yardımcılarını kullanır; dış kütüphane ve satır içi stil yok (CSP). */

const critTone = position => Math.max(1, Math.min(4, Number(position) || 4));
function critPill(level) {
  return pill(level.name, ['bad', 'warn', 'purple', 'neutral'][critTone(level.position) - 1]);
}

// ------------------------------------------------------------------ göstergeler (veri yönetişimi paneli)
const KPI_LINKS = {catalog_coverage: 'r/cmdb_cis', cataloged_tables: 'catalog?f=uncataloged', linked_tables: 'catalog?f=unlinked',
  linked_columns: 'catalog?f=undocumented', documented_columns: 'catalog?f=undocumented', owned_tables: 'catalog?f=unowned', stewarded_tables: 'catalog?f=nosteward',
  critical_dq: 'health', approved_terms: 'glossary?s=draft'};
function kpiTrend(history, target) {
  const pts = history.filter(x => x.value !== null && x.value !== undefined);
  if (pts.length < 2) return h('span', {class: 'muted small', text: pts.length ? 'eğilim için en az iki gün' : '—'});
  const width = 132, height = 30; const y = v => (height - 3 - (v / 100) * (height - 6)).toFixed(1);
  const x = i => (i * (width - 4) / (pts.length - 1) + 2).toFixed(1);
  const svg = s('svg', {class: 'kpi-spark', viewBox: `0 0 ${width} ${height}`, width, height, role: 'img',
    'aria-label': `${fmt.date(pts[0].day)}: %${fmt.num(pts[0].value)} → ${fmt.date(pts[pts.length - 1].day)}: %${fmt.num(pts[pts.length - 1].value)}`});
  if (target !== null && target !== undefined) svg.append(s('line', {x1: 0, x2: width, y1: y(target), y2: y(target), class: 'kpi-target'}));
  svg.append(s('polyline', {points: pts.map((p, i) => `${x(i)},${y(p.value)}`).join(' '), class: 'kpi-line'}),
    s('circle', {cx: x(pts.length - 1), cy: y(pts[pts.length - 1].value), r: 2.6, class: 'kpi-dot'}));
  return svg;
}
function kpiPanel(k) {
  if (!k || !k.items) return null;
  const by = Object.fromEntries(k.items.map(x => [x.key, x]));
  const g = key => { const x = by[key]; const t = x.target ?? 75; return gauge(x.value, x.label, {suffix: '%', good: t, mid: t - 10, sub: x.denominator ? `${fmt.num(x.numerator)} / ${fmt.num(x.denominator)} · hedef %${fmt.num(x.target)}` : 'ölçülecek kayıt yok'}); };
  const label = {good: 'Hedefte', warn: 'Hedefe yakın', bad: 'Hedefin altında', neutral: '—'};
  const delta = d => d === null || d === undefined ? h('span', {class: 'muted', text: '—'}) : h('span', {class: d > 0 ? 'delta up' : d < 0 ? 'delta down' : 'delta', text: `${d > 0 ? '+' : ''}${fmt.num(d)} puan`});
  const rowsEl = k.items.map(x => h('tr', {class: 'link', title: x.description, onclick: () => Router.go(KPI_LINKS[x.key] || 'datagov')},
    h('td', {}, h('strong', {text: x.label}), h('div', {class: 'cell-sub', text: x.description})),
    h('td', {class: 'num'}, x.value === null ? h('span', {class: 'muted', text: '—'}) : h('strong', {text: `%${fmt.num(x.value)}`}), h('div', {class: 'cell-sub', text: x.denominator ? `${fmt.num(x.numerator)} / ${fmt.num(x.denominator)}` : ''})),
    h('td', {class: 'num', text: x.target === null || x.target === undefined ? '—' : `%${fmt.num(x.target)}`}),
    h('td', {}, pill(label[x.status], x.status)), h('td', {}, delta(x.delta_30)), h('td', {}, kpiTrend(x.history, x.target))));
  return h('div', {class: 'panel'},
    h('div', {class: 'panel-title'}, h('h3', {text: 'Yönetişim göstergeleri'}),
      h('span', {class: 'muted small', text: `Veri kümesi: katalogdaki tablo, görünüm veya varlık. Hedefler: Yönetim → Politikalar (datagov.kpi_targets). Katalog kapsamasında sayılan CMDB sınıfları: ${(k.ci_classes || []).map(c => META.option('cmdb_cis', 'ci_class', c)).join(', ')}.`})),
    h('div', {class: 'gauges five'}, g('catalog_coverage'), g('cataloged_tables'), g('linked_tables'), g('linked_columns'), g('stewarded_tables')),
    h('details', {class: 'kpi-details', open: true}, h('summary', {text: 'Tüm göstergeler, hedefler ve son 6 ayın eğilimi'}),
      h('div', {class: 'tablewrap plain'}, h('table', {class: 'kpi-table'},
        h('thead', {}, h('tr', {}, ['Gösterge', 'Değer', 'Hedef', 'Durum', '30 günde', 'Eğilim'].map(x => h('th', {text: x})))), h('tbody', {}, rowsEl))),
      h('p', {class: 'small muted', text: 'Değer güncel ölçümdür. Geçmiş ve eğilim, günlük zamanlanmış görevin her sabah aynı saatte yazdığı değiştirilemez ölçümlerden çizilir; panelin açılması geçmişe yazmaz. Satıra tıklayınca eksik kayıtların listesi açılır.'})));
}

// K-071 (VY-AN-46): veri alanı kırılımı; alan hedefi yoksa genel hedef kullanılır
function domainKpiPanel(k) {
  if (!k || !k.domains || !k.domains.length) return null;
  const keys = Object.keys(k.labels);
  const cell = x => h('td', {class: 'num'}, x.value === null ? h('span', {class: 'muted', text: '—'}) : pill(`%${fmt.num(x.value)}`, x.status),
    h('div', {class: 'cell-sub', text: `hedef %${fmt.num(x.target)}${x.delta_30 !== null && x.delta_30 !== undefined ? ` · 30 günde ${x.delta_30 > 0 ? '+' : ''}${fmt.num(x.delta_30)}` : ''}`}));
  return h('details', {class: 'panel kpi-details domain-kpis'}, h('summary', {text: `Veri alanı bazında göstergeler (${k.domains.length} alan)`}),
    h('p', {class: 'small muted', text: 'Veri kümesi göstergelerinin sorumlu veri alanına göre kırılımı. Alan hedefi Yönetim → Politikalar: datagov.kpi_domain_targets ile verilir; verilmezse genel hedef geçerlidir. Gösterge hedefin 10 puandan fazla altına düşünce alanın sahibi ve veri yöneticisi bildirim alır.'}),
    h('div', {class: 'tablewrap plain'}, h('table', {class: 'kpi-table'},
      h('thead', {}, h('tr', {}, h('th', {text: 'Veri alanı'}), h('th', {class: 'num', text: 'Veri kümesi'}), keys.map(key => h('th', {class: 'num', text: k.labels[key]})))),
      h('tbody', {}, k.domains.map(x => h('tr', {class: 'link', onclick: () => openRecord('data_domains', x.id)},
        h('td', {}, h('strong', {text: x.name}), h('div', {class: 'cell-sub', text: [x.code, x.org_unit, x.owner ? 'sahip: ' + personName(x.owner) : null].filter(Boolean).join(' · ')})),
        h('td', {class: 'num', text: fmt.num(x.tables)}), keys.map(key => cell(x.items[key]))))))));
}

// ------------------------------------------------------------------ kritiklik ve gizlilik tanımları
async function dgDefinitionsPage() {
  const d = await api('datagov/definitions'); const reload = () => render();
  if (d.can_manage) await list('documents').catch(() => []);
  setPage('Kritiklik ve Gizlilik Tanımları', 'İş sözlüğündeki terimin kritiklik seviyesi ve veri varlığının gizlilik sınıfı bu tanımlara göre belirlenir. Tanımlar kurumun politika ve prosedürlerine bağlıdır; veri yönetişimi yöneticisi düzenler.', [
    d.can_manage ? btn('+ Kritiklik seviyesi', () => recordForm('data_criticality_levels', null, {onsaved: reload})) : null],
  [['Veri Yönetişimi', 'datagov'], ['İş Sözlüğü', 'glossary']]);
  const docLink = x => x.document_id ? h('button', {type: 'button', class: 'linklike', text: `${x.document_code} ${x.document_title}`, onclick: () => openRecord('documents', x.document_id)}) : h('span', {class: 'muted', text: 'Dayanak doküman bağlanmadı'});
  const levelCard = l => h('article', {class: 'def-card lv-' + critTone(l.position) + (l.active ? '' : ' inactive')},
    h('div', {class: 'def-head'}, h('span', {class: 'def-rank', text: l.position}), h('h3', {text: l.name}),
      h('div', {class: 'chips'}, l.cde ? pill('Kritik veri öğesi (CDE)', 'bad') : null, l.dq_required ? pill('Kalite kuralı zorunlu', 'warn') : null,
        l.review_months ? pill(`${l.review_months} ayda bir gözden geçirme`, 'neutral') : null, l.active ? null : pill('Kullanımda değil', 'neutral'))),
    h('p', {class: 'def-text', text: l.definition}),
    l.criteria ? h('div', {class: 'def-block'}, h('span', {class: 'def-label', text: 'Ne zaman seçilir'}), h('p', {text: l.criteria})) : null,
    l.requirements ? h('div', {class: 'def-block'}, h('span', {class: 'def-label', text: 'Gerektirdikleri'}), h('p', {text: l.requirements})) : null,
    l.question_list && l.question_list.length ? h('div', {class: 'def-block'}, h('span', {class: 'def-label', text: 'Seçim soruları'}), h('ul', {class: 'mini small'}, l.question_list.map(q => h('li', {text: q})))) : null,
    h('div', {class: 'def-basis small'}, h('span', {class: 'def-label', text: 'Dayanak'}), docLink(l)),
    l.pending ? levelPending(l, reload) : null,
    h('div', {class: 'def-foot'},
      h('a', {class: 'small', href: `#/glossary?k=${l.id}`, text: `${l.terms} terim (${l.approved_terms} onaylı)`}),
      d.can_manage ? h('div', {class: 'chips'},
        l.terms && !l.pending ? btn('Değişiklik öner', () => levelProposal(l, reload), 'ghost small', {title: 'CDE işareti, kalite kuralı zorunluluğu ve gözden geçirme sıklığı terimi olan seviyede dört gözle değişir'}) : null,
        btn('Düzenle', () => recordForm('data_criticality_levels', l, {title: 'Kritiklik seviyesi: ' + l.name, onsaved: reload,
          ...(l.terms ? {only: ['name', 'position', 'definition', 'criteria', 'requirements', 'questions', 'document_id', 'active']} : {})}), 'ghost small')) : null));
  const classCard = c => h('article', {class: 'def-card cls-' + c.classification},
    h('div', {class: 'def-head'}, h('h3', {}, pill(c.label, tone(c.classification))),
      h('span', {class: 'muted small', text: `${fmt.num(c.tables)} veri kümesi · ${fmt.num(c.columns)} kolon · ${fmt.num(c.terms)} terim`})),
    h('p', {class: 'def-text', text: c.definition || 'Tanım yazılmadı.'}),
    c.examples ? h('div', {class: 'def-block'}, h('span', {class: 'def-label', text: 'Örnekler'}), h('p', {text: c.examples})) : null,
    c.handling ? h('div', {class: 'def-block'}, h('span', {class: 'def-label', text: 'İşleme kuralları'}), h('p', {text: c.handling})) : null,
    h('div', {class: 'def-basis small'}, h('span', {class: 'def-label', text: 'Dayanak'}), docLink(c)),
    h('div', {class: 'def-foot'}, h('span', {class: 'muted small', text: 'Sınıf kodu sabittir'}),
      d.can_manage && c.id ? btn('Düzenle', () => recordForm('data_classification_levels', c, {only: ['definition', 'examples', 'handling', 'document_id'], title: 'Gizlilik sınıfı: ' + c.label, onsaved: reload}), 'ghost small') : null));
  const cls = META.option('data_tables', 'classification', d.policies.min_class_personal), special = META.option('data_tables', 'classification', d.policies.min_class_special);
  content(
    h('div', {class: 'panel'}, h('div', {class: 'panel-title'}, h('h3', {text: 'Kritiklik seviyeleri'}),
      h('span', {class: 'muted small', text: 'Sıra 1 en kritiktir. CDE seviyesindeki terimler kritik veri öğesi sayılır; kalite kuralı zorunlu seviyedeki onaylı terimin kuralı yoksa sağlık kontrolünde görünür.'})),
      d.levels.length ? h('div', {class: 'def-grid'}, d.levels.map(levelCard)) : empty('Seviye yok', 'Kritiklik seviyesi ekleyin.'),
      d.unrated_terms ? h('p', {class: 'small'}, h('a', {href: '#/glossary?k=none', text: `Kritiklik seviyesi belirlenmemiş ${d.unrated_terms} terim →`})) : null),
    h('div', {class: 'panel'}, h('div', {class: 'panel-title'}, h('h3', {text: 'Gizlilik sınıfları'}),
      h('span', {class: 'muted small', text: `Sınıflar sabittir; tanım, örnek, işleme kuralı ve dayanak doküman kuruma göre yazılır. Kişisel veri en az "${cls}", özel nitelikli kişisel veri en az "${special}" sınıfındadır (Yönetim → Politikalar).`})),
      h('div', {class: 'def-grid'}, d.classes.map(classCard))));
}

// K-058: kullanımda terimi olan seviyede CDE, kalite kuralı zorunluluğu ve gözden geçirme sıklığı dört gözle değişir
const LEVEL_FIELDS = {cde: 'Kritik veri öğesi (CDE)', dq_required: 'Kalite kuralı zorunlu', review_months: 'Gözden geçirme sıklığı (ay)'};
const levelValue = (f, v) => f === 'review_months' ? (v ? `${v} ay` : 'yok') : (v ? 'Evet' : 'Hayır');
const levelImpact = l => `${fmt.num(l.terms)} terim (${fmt.num(l.approved_terms)} onaylı) etkilenir.`;
function levelPending(l, reload) {
  const p = l.pending;
  return h('div', {class: 'notice warn small'},
    h('strong', {text: 'Onay bekleyen değişiklik'}),
    h('ul', {class: 'mini'}, p.changes.map(x => h('li', {text: `${x.label}: ${levelValue(x.field, x.old)} → ${levelValue(x.field, x.new)}`}))),
    h('p', {text: `${levelImpact(l)} Öneren: ${personName(p.by)} · ${fmt.datetime(p.at)}`}),
    p.note ? h('p', {text: 'Gerekçe: ' + p.note}) : null,
    p.can_decide || p.can_withdraw ? btn(p.can_decide ? 'Karar ver' : 'Geri çek', () => levelDecision(l, reload), 'small') :
      h('p', {class: 'muted', text: 'Başka bir veri yönetişimi yöneticisi onaylar.'}));
}
function levelProposal(l, reload) {
  const cde = h('input', {type: 'checkbox', id: 'lvCde', checked: !!l.cde});
  const dq = h('input', {type: 'checkbox', id: 'lvDq', checked: !!l.dq_required});
  const months = h('input', {type: 'number', id: 'lvMonths', min: 1, max: 120, value: l.review_months || ''});
  const note = h('textarea', {id: 'lvNote', rows: 3, placeholder: 'Değişikliğin gerekçesi (ör. yeni düzenleyici yükümlülük, politika revizyonu)'});
  Modal.open('Değişiklik öner: ' + l.name, h('div', {},
    h('p', {class: 'intro', text: `Bu seviyede ${levelImpact(l)} Değişikliği öneren dışında bir veri yönetişimi yöneticisi onaylar. CDE işareti değişirse işareti değişen onaylı terimlerde yeni sürüm oluşur.`}),
    h('label', {class: 'toggle', for: 'lvCde'}, cde, h('span', {text: LEVEL_FIELDS.cde})),
    h('label', {class: 'toggle', for: 'lvDq'}, dq, h('span', {text: LEVEL_FIELDS.dq_required})),
    h('label', {class: 'field', for: 'lvMonths'}, h('span', {text: LEVEL_FIELDS.review_months}), h('div', {class: 'control'}, months)),
    h('label', {class: 'field', for: 'lvNote'}, h('span', {text: 'Gerekçe'}), h('div', {class: 'control'}, note))),
  [btn('Vazgeç', () => Modal.close(), 'secondary'), btn('Onaya gönder', async () => {
    await api(`data_criticality_levels/${l.id}/propose`, {method: 'POST', body: {cde: cde.checked, dq_required: dq.checked,
      review_months: months.value ? Number(months.value) : null, note: note.value}});
    Modal.close(); toast('Değişiklik onaya gönderildi'); reload();
  })]);
}
function levelDecision(l, reload) {
  const p = l.pending;
  const note = h('textarea', {id: 'lvDecNote', rows: 2, placeholder: 'Not (isteğe bağlı)'});
  const decide = decision => async () => {
    const r = await api(`data_criticality_levels/${l.id}/decide`, {method: 'POST', body: {decision, note: note.value}});
    Modal.close();
    toast(decision === 'approve' ? `Değişiklik uygulandı${r.term_versions ? `; ${r.term_versions} terimde yeni sürüm` : ''}` : (p.can_withdraw ? 'Öneri geri çekildi' : 'Öneri reddedildi'));
    reload();
  };
  Modal.open('Seviye değişikliği: ' + l.name, h('div', {},
    h('ul', {class: 'mini'}, p.changes.map(x => h('li', {text: `${x.label}: ${levelValue(x.field, x.old)} → ${levelValue(x.field, x.new)}`}))),
    h('p', {class: 'intro', text: `${levelImpact(l)} Öneren: ${personName(p.by)}${p.note ? ' · Gerekçe: ' + p.note : ''}`}),
    h('label', {class: 'field', for: 'lvDecNote'}, h('span', {text: 'Not'}), h('div', {class: 'control'}, note))),
  [btn('Kapat', () => Modal.close(), 'secondary'),
    p.can_withdraw ? btn('Geri çek', decide('reject'), 'secondary') : null,
    p.can_decide ? btn('Reddet', decide('reject'), 'secondary') : null,
    p.can_decide ? btn('Onayla', decide('approve')) : null].filter(Boolean));
}

// ------------------------------------------------------------------ kayıt düzeyi terim bağları
const RECORD_OPS = [['in', 'şunlardan biri'], ['not_in', 'şunlar dışında'], ['between', 'aralıkta (alt ve üst)'], ['prefix', 'şununla başlar'], ['empty', 'boş'], ['not_empty', 'dolu']];
function recordSetList(items, {reload, canEdit, show}) {
  return h('ul', {class: 'mini record-sets'}, items.map(r => {
    const broken = r.table_status === 'removed' || r.conditions.some(x => x.column_status !== 'active');
    return h('li', {class: r.status !== 'active' ? 'retired' : ''},
      h('div', {class: 'chips'}, h('span', {class: 'mono small', text: r.code}),
        show === 'term' ? h('a', {href: '#/glossary/' + r.term_id, class: 'strong', text: r.term_name}) : h('a', {href: '#/catalog/table/' + r.table_id, class: 'strong', text: `${r.source_name} / ${dgPath(r.schema_name, r.table_name)}`}),
        r.status !== 'active' ? pill('Kullanım dışı', 'neutral') : null, broken && r.status === 'active' ? pill('Koşuldaki kolon kaynakta yok', 'bad') : null),
      h('div', {class: 'record-cond', text: r.summary}), r.description ? h('div', {class: 'cell-sub', text: r.description}) : null,
      r.matched_at ? h('div', {class: 'cell-sub' + (r.matched_count === 0 && r.status === 'active' ? ' warn-text' : ''),
        text: `Toplayıcının son sayımı (${fmt.datetime(r.matched_at)}): ${fmt.num(r.matched_count)} kayıt${r.matched_count === 0 ? ' — hiçbir kayda uymuyor; kod değerleri değişmiş olabilir.' : ''}`}) : null,
      h('details', {}, h('summary', {class: 'small', text: 'Kaynakta doğrulama sorgusu'}), codeBlock(r.sql, `${r.source_name} (${META.option('data_sources', 'platform', r.platform)})`)),
      canEdit ? h('div', {class: 'toolbar'}, r.status === 'active' ? btn('Düzenle', () => recordSetDialog({record: r, reload}), 'ghost small') : null,
        btn(r.status === 'active' ? 'Kullanım dışı bırak' : 'Yeniden etkinleştir', async () => {
          await api(`term_record_sets/${r.id}`, {method: 'PATCH', body: {status: r.status === 'active' ? 'retired' : 'active'}}); toast('Kaydedildi'); reload();
        }, 'ghost small')) : null);
  }));
}
async function recordSetDialog({term, table, record, reload}) {
  const error = h('div', {class: 'notice bad hidden', role: 'alert'});
  const fail = e => { error.textContent = e.message; error.classList.remove('hidden'); };
  let ctx = table || null;
  if (record) ctx = await api(`data_tables/${record.table_id}/context`);
  const terms = term || record ? [] : (await api('datagov/glossary')).items.filter(x => x.status !== 'retired');
  const termSel = term || record ? null : h('select', {id: 'rsTerm'}, h('option', {value: '', text: '— Terim seçin —'}), terms.map(x => h('option', {value: x.id, text: `${x.name}${x.abbreviation ? ' (' + x.abbreviation + ')' : ''} · ${x.code}`})));
  const pick = ctx ? null : tablePicker('rsTable', 'Tablo ara (ör. KNA1, T052, musteri)', null);
  const conds = h('div', {class: 'cond-list'}); const preview = h('div', {class: 'record-preview'});
  const description = h('textarea', {id: 'rsDesc', placeholder: 'Ör. Kurumsal müşteri hesap grupları; satış organizasyonu yönergesi md. 4', value: record ? record.description || '' : ''});
  let columns = [];
  const addRow = (c = {}) => {
    const col = h('select', {'aria-label': 'Kolon'}, h('option', {value: '', text: '— Kolon —'}), columns.map(x => h('option', {value: x.id, text: x.business_name ? `${x.name} — ${x.business_name}` : x.name, selected: x.id === c.column_id})));
    const op = h('select', {'aria-label': 'Karşılaştırma'}, RECORD_OPS.map(([v, t]) => h('option', {value: v, text: t, selected: v === (c.operator || 'in')})));
    const vals = h('textarea', {'aria-label': 'Değerler', placeholder: 'Her satıra bir değer', value: (c.values || []).join('\n')});
    const row = h('div', {class: 'cond-row'}, col, op, vals, btn('Kaldır', () => { row.remove(); refresh(); }, 'ghost small'));
    const sync = () => { vals.classList.toggle('hidden', ['empty', 'not_empty'].includes(op.value)); refresh(); };
    op.addEventListener('change', sync); col.addEventListener('change', refresh); vals.addEventListener('input', refresh);
    conds.append(row); sync();
  };
  const read = () => [...conds.querySelectorAll('.cond-row')].map(r => { const [c, o, v] = r.querySelectorAll('select, textarea');
    return {column_id: Number(c.value) || null, operator: o.value, values: v.value.split('\n').map(x => x.trim()).filter(Boolean)}; });
  const refresh = debounce(async () => {
    const t = ctx || (pick && pick.state.table); const list_ = read();
    if (!t || !list_.length || list_.some(x => !x.column_id)) { preview.replaceChildren(h('span', {class: 'muted small', text: 'Kolon ve değerleri girince koşulun özeti ve kaynakta çalıştırılacak sorgu burada görünür.'})); return; }
    try { const p = await api('datagov/record-sets/preview', {method: 'POST', body: {table_id: t.id, conditions: list_}});
      preview.replaceChildren(h('div', {class: 'record-cond', text: p.summary}), codeBlock(p.sql, 'Doğrulama sorgusu')); error.classList.add('hidden');
    } catch (e) { preview.replaceChildren(h('div', {class: 'notice warn small', text: e.message})); }
  }, 300);
  const condArea = h('div', {});
  const drawConds = () => {
    conds.replaceChildren();
    for (const c of (record ? record.conditions : [{}])) addRow(c);
    condArea.replaceChildren(h('div', {class: 'field wide'}, h('span', {text: 'Koşullar (hepsi birlikte sağlanmalı; en çok 3)'}), conds,
      btn('+ Koşul', () => { if (conds.children.length < 3) addRow(); else toast('En çok 3 koşul', false); }, 'ghost small')), preview);
    refresh();
  };
  if (ctx) { columns = ctx.columns.filter(c => c.status === 'active' || (record && record.conditions.some(x => x.column_id === c.id))); drawConds(); }
  else {
    condArea.replaceChildren(h('p', {class: 'small muted', text: 'Önce tabloyu seçin; kolonlar tablodan gelir.'}));
    const wait = setInterval(() => { if (!document.body.contains(condArea)) { clearInterval(wait); return; }
      if (pick.state.table && pick.state.columns.length && columns !== pick.state.columns) { columns = pick.state.columns; drawConds(); } }, 300);
  }
  const save = async () => {
    try {
      const t = ctx || (pick && pick.state.table);
      if (!t) throw new Error('Tabloyu listeden seçin');
      const body = {conditions_json: JSON.stringify(read()), description: description.value.trim() || null};
      if (record) { await api(`term_record_sets/${record.id}`, {method: 'PATCH', body}); }
      else {
        const termId = term ? term.id : Number(termSel.value);
        if (!termId) throw new Error('Terimi seçin');
        await api('term_record_sets', {method: 'POST', body: {...body, term_id: termId, table_id: t.id}});
      }
      Modal.close(); toast('Kaydedildi'); reload();
    } catch (e) { fail(e); }
  };
  const title = record ? `Kayıt kümesi: ${record.code}` : term ? `Kayıt kümesi bağla: ${term.name}` : `Kayıt kümesi: ${dgPath(ctx.schema_name, ctx.name)}`;
  Modal.open(title, h('div', {class: 'wizard'},
    h('p', {class: 'intro', text: 'Terimin karşılık geldiği kayıtları koşulla tanımlayın. Ham veri platforma gelmez; koşul kaynağın SQL diliyle gösterilir, sorguyu kaynakta çalıştırarak doğrulayabilirsiniz.'}),
    error, termSel ? h('label', {class: 'field', for: 'rsTerm'}, h('span', {}, 'Terim', h('span', {class: 'req', text: ' *'})), h('div', {class: 'control'}, termSel)) : null,
    record ? h('p', {class: 'small'}, h('strong', {text: record.term_name}), ` · ${record.source_name} / ${dgPath(record.schema_name, record.table_name)}`) :
      pick ? h('div', {class: 'field'}, h('span', {}, 'Tablo', h('span', {class: 'req', text: ' *'})), pick.node) : h('p', {class: 'small'}, h('strong', {text: `${ctx.source.name} / ${dgPath(ctx.schema_name, ctx.name)}`})),
    condArea, h('label', {class: 'field wide', for: 'rsDesc'}, h('span', {text: 'Açıklama (isteğe bağlı)'}), h('div', {class: 'control'}, description))),
  [btn('Vazgeç', () => Modal.close(), 'secondary'), btn('Kaydet', save)], true);
}
function codeTableDialog(t, reload) {
  const active = t.columns.filter(c => c.status === 'active');
  // önerilen kod kolonu: üst birim (SAP MANDT, istemci) dışındaki ilk anahtar kolon
  const pick = active.find(c => c.is_primary_key && !/^clnt$/i.test(c.data_type || '') && !/^(mandt|client)$/i.test(c.name)) || active.find(c => c.is_primary_key) || active[0];
  const col = h('select', {id: 'ctCol'}, active.map(c => h('option', {value: c.id, text: c.business_name ? `${c.name} — ${c.business_name}` : c.name, selected: c === pick})));
  const text = h('textarea', {id: 'ctText', class: 'mono', rows: 10, placeholder: 'Z001;Kurumsal müşteri\nZ002;Kurumsal müşteri\nZ003;TRM-0012\n(değer;terim kodu, adı veya kısaltması — sekme ile ayrılmış Excel satırları da olur)'});
  const out = h('div', {});
  const run = async dry => {
    const r = await api(`data_tables/${t.id}/record-sets/bulk`, {method: 'POST', body: {column_id: Number(col.value), text: text.value, dry_run: dry}});
    const act = {create: ['Yeni kayıt kümesi', 'good'], update: ['Değer eklenecek', 'purple'], same: ['Değişiklik yok', 'neutral']};
    out.replaceChildren(
      r.plan.length ? h('div', {class: 'tablewrap plain'}, h('table', {}, h('thead', {}, h('tr', {}, ['Terim', 'Değerler', dry ? 'Yapılacak' : 'Yapılan'].map(x => h('th', {text: x})))),
        h('tbody', {}, r.plan.map(p => h('tr', {}, h('td', {text: p.term}), h('td', {class: 'small', text: `${p.values.length} değer${p.added && p.action === 'update' ? ` (+${p.added})` : ''}: ${p.values.slice(0, 8).join(', ')}${p.values.length > 8 ? '…' : ''}`}),
          h('td', {}, pill(...(act[p.action] || [p.action, 'neutral'])))))))) : h('div', {class: 'muted small', text: 'Eşleşen satır yok.'}),
      r.problems.length ? h('div', {class: 'notice warn small'}, h('strong', {text: `${r.problems.length} satır alınmadı: `}), r.problems.slice(0, 10).map(p => `${p.line}. satır: ${p.reason}`).join(' · ')) : null);
    if (!dry) { Modal.close(); toast(`${r.created} yeni, ${r.updated} güncellenen kayıt kümesi`); reload(); }
  };
  Modal.open('Kod tablosu eşle: ' + dgPath(t.schema_name, t.name), h('div', {class: 'wizard'},
    h('p', {class: 'intro', text: 'Kod tablosundaki her değeri bir sözlük terimine bağlayın. Aynı terime giden değerler tek kayıt kümesinde toplanır; terimin bu kolonda zaten kümesi varsa değerler ona eklenir. Önce önizleyin.'}),
    h('label', {class: 'field', for: 'ctCol'}, h('span', {text: 'Değerlerin bulunduğu kolon'}), h('div', {class: 'control'}, col)),
    h('label', {class: 'field wide', for: 'ctText'}, h('span', {text: 'Satırlar: değer;terim'}), h('div', {class: 'control'}, text)), out),
  [btn('Vazgeç', () => Modal.close(), 'secondary'), btn('Önizle', () => run(true).catch(e => toast(e.message, false)), 'secondary'), btn('Uygula', () => run(false).catch(e => toast(e.message, false)))], true);
}

// ------------------------------------------------------------------ terim sayfasında veri kalitesi
TERM_EXTRAS.push((t, reload) => {
  const host = h('div', {class: 'panel dq-panel'}, h('div', {class: 'muted small', text: 'Veri kalitesi yükleniyor…'}));
  api(`glossary_terms/${t.id}/quality`).then(q => {
    const sc = q.score;
    const title = h('h3', {}, 'Veri kalitesi ', sc.overall !== null && sc.overall !== undefined ? pill(fmt.num(sc.overall), sc.overall >= 95 ? 'good' : sc.overall >= 85 ? 'warn' : 'bad') : null,
      h('span', {class: 'sub', text: q.columns.length ? `  ${q.rules.length} kural · ${q.columns.length - q.uncovered}/${q.columns.length} kolonda kural var` : `  ${q.rules.length} kural`}));
    const need = q.required && !q.rules.some(r => r.status === 'active') ? h('div', {class: 'notice warn small'}, h('strong', {text: `${q.level} seviyesi kalite kuralı gerektirir. `}),
      q.columns.length ? 'Terimin kolonlarına kural uygulayın; kuralsız kritik terim sağlık kontrolünde görünür.'
        : 'Terim henüz bir kolona bağlı değil. Kolon bağlayıp kural uygulayın ya da Veri Kalitesi\'nde ilgili kuralın "Sözlük terimi" alanında bu terimi seçin.') : null;
    const rulesList = q.rules.length ? h('ul', {class: 'mini'}, q.rules.map(r => h('li', {class: 'link', onclick: () => Router.go('dqrule/' + r.id)},
      h('div', {class: 'chips'}, dqPill(r), h('strong', {text: r.name}), r.via === 'column' ? pill('kolon üzerinden', 'neutral') : null, r.status !== 'active' ? pill(META.option('dq_rules', 'status', r.status), 'neutral') : null),
      h('span', {class: 'cell-sub', text: [r.code, `${r.source_name} / ${dgPath(r.schema_name, r.table_name)}${r.column_name ? '.' + r.column_name : ''}`, dqDim(r.dimension), r.last_message].filter(Boolean).join(' · ')})))) :
      h('div', {class: 'muted small', text: 'Bu terim için kalite kuralı yok.'});
    const uncovered = q.columns.filter(c => !c.covered);
    fillEl(host, h('div', {class: 'panel-title'}, title, h('div', {class: 'toolbar'},
      q.can_edit && q.columns.length ? btn('Kolonlarına kural uygula', () => termRulesDialog(t, q, reload), 'ghost small') : null)),
    need, rulesList,
    uncovered.length ? h('p', {class: 'small muted', text: `Kuralı olmayan kolonlar: ${uncovered.slice(0, 8).map(c => `${c.table_name}.${c.name}`).join(', ')}${uncovered.length > 8 ? ` ve ${uncovered.length - 8} kolon daha` : ''}`}) : null);
  }).catch(() => host.remove());
  return host;
});
function termRulesDialog(t, q, reload) {
  const kinds = ['not_null', 'format', 'allowed_values', 'pattern', 'range', 'unique'];
  const kind = h('select', {id: 'trKind'}, kinds.map(k => h('option', {value: k, text: META.option('dq_rules', 'rule_type', k), selected: k === q.preset.rule_type})));
  const box = h('div', {class: 'dq-params'}); const f = {};
  const draw = () => {
    for (const key of Object.keys(f)) delete f[key];
    const k = kind.value;
    const field = (key, label, control) => { f[key] = control; return h('label', {class: 'field', for: control.id}, h('span', {text: label}), h('div', {class: 'control'}, control)); };
    box.replaceChildren(...({
      format: () => [field('format', 'Biçim', h('select', {id: 'trFormat'}, DQ.formats.map(([v, x]) => h('option', {value: v, text: x, selected: v === (q.preset.params || {}).format}))))],
      allowed_values: () => [field('values', 'İzin verilen değerler (her satıra bir değer)', h('textarea', {id: 'trValues'}))],
      pattern: () => [field('pattern', 'Düzenli ifade (değerin tamamı eşleşmeli)', h('input', {id: 'trPattern', type: 'text', placeholder: t.format_rule || 'Ör. [0-9]{10}'}))],
      range: () => [h('div', {class: 'formgrid'}, field('min', 'En küçük', h('input', {id: 'trMin', type: 'number', step: 'any'})), field('max', 'En büyük', h('input', {id: 'trMax', type: 'number', step: 'any'})))],
      not_null: () => [h('label', {class: 'toggle', for: 'trEmpty'}, (f.empty = h('input', {type: 'checkbox', id: 'trEmpty', checked: true})), h('span', {text: 'Boş metni ("") de boş say'}))],
      unique: () => [],
    }[k] || (() => []))());
  };
  kind.addEventListener('change', draw); draw();
  const boxes = q.columns.map(c => h('label', {class: 'toggle'}, h('input', {type: 'checkbox', value: c.id, checked: !c.covered}), h('span', {text: `${c.source_name} / ${dgPath(c.schema_name, c.table_name)}.${c.name}${c.covered ? ' (kuralı var)' : ''}`})));
  const severity = h('select', {id: 'trSev'}, ['low', 'medium', 'high', 'critical'].map(v => h('option', {value: v, text: META.option('dq_rules', 'severity', v), selected: v === (t.criticality && t.criticality.position <= 1 ? 'high' : 'medium')})));
  const threshold = h('input', {type: 'number', id: 'trThr', min: 0, max: 100, step: 'any', value: t.criticality && t.criticality.cde ? 99.5 : 98});
  const params = () => { const num = el => el && el.value !== '' ? Number(el.value) : null;
    return {not_null: () => ({empty_is_null: !!(f.empty && f.empty.checked)}), format: () => ({format: f.format.value}), allowed_values: () => ({values: f.values.value.split(/\n|,/).map(x => x.trim()).filter(Boolean)}),
      pattern: () => ({pattern: f.pattern.value.trim()}), range: () => ({min: num(f.min), max: num(f.max)}), unique: () => ({})}[kind.value](); };
  Modal.open('Kolonlarına kural uygula: ' + t.name, h('div', {class: 'wizard'},
    h('p', {class: 'intro', text: `Aynı kural şablonu seçilen her kolona ayrı kural olarak eklenir ve terime bağlanır. ${q.preset.reason}.`}),
    h('label', {class: 'field', for: 'trKind'}, h('span', {text: 'Kural türü'}), h('div', {class: 'control'}, kind)), box,
    h('div', {class: 'formgrid'}, h('label', {class: 'field', for: 'trThr'}, h('span', {text: 'Eşik: en düşük geçme oranı (%)'}), h('div', {class: 'control'}, threshold)),
      h('label', {class: 'field', for: 'trSev'}, h('span', {text: 'Önem'}), h('div', {class: 'control'}, severity))),
    h('div', {class: 'field wide'}, h('span', {text: 'Kolonlar'}), h('div', {class: 'checklist'}, boxes))),
  [btn('Vazgeç', () => Modal.close(), 'secondary'), btn('Kuralları ekle', async () => {
    const ids = boxes.map(b => b.querySelector('input')).filter(x => x.checked).map(x => Number(x.value));
    if (!ids.length) throw new Error('En az bir kolon seçin');
    const r = await api(`glossary_terms/${t.id}/dq-rules`, {method: 'POST', body: {rule_type: kind.value, params: params(), column_ids: ids, severity: severity.value, threshold_pct: Number(threshold.value || 100)}});
    Modal.close(); invalidate('dq_rules');
    toast(`${r.created.length} kural eklendi${r.skipped.length ? `, ${r.skipped.length} kolon atlandı (${r.skipped[0].reason})` : ''}`, !!r.created.length); reload();
  })], true);
}
