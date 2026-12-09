'use strict';
/* Doküman yönetimi (ISO 9001 7.5, K-020, K-040): Doküman Kütüphanesi (klasörler, süreçlere göre hiyerarşi, onay akışı,
   arşiv, kodlama ve hiyerarşi kuralları) ve doküman çekmecesi (yaşam döngüsü, hiyerarşi, revizyonlar, geçmiş, dosyalar).
   app.js ve pages.js yardımcılarını kullanır; satır içi stil yok. */

const DOC = {
  tone: {draft: 'neutral', in_check: 'purple', in_review: 'warn', published: 'good', active: 'good', archived: 'neutral', obsolete: 'neutral', retired: 'neutral', disposed: 'bad'},
  views: [['folders', 'Klasörler'], ['process', 'Süreçlere göre'], ['flow', 'Onay akışı'], ['archive', 'Arşiv'], ['rules', 'Kodlama ve hiyerarşi']],
  form: ['title', 'category', 'external', 'issuer', 'source_version', 'source_date', 'process_id', 'parent_id', 'folder_id', 'owner', 'reviewer', 'approver', 'org_unit_id', 'confidentiality',
    'review_period_months', 'retention_years', 'reference_url', 'description'],
  published: ['owner', 'reviewer', 'approver', 'process_id', 'parent_id', 'folder_id', 'org_unit_id', 'confidentiality', 'review_period_months', 'retention_years', 'description'],
  ended: new Set(['archived', 'obsolete', 'retired', 'disposed']),
  people: {},
};
/** Kullanıcı adını görünen ada çevirir (yanıtlardaki people eşlemesi); eşleşmeyen metin olduğu gibi kalır. */
const docWho = u => (u && DOC.people[u]) || u || '';
const docMe = p => !!p && (p === S.me.username || p === S.me.display_name);
const docStatus = s => pill(META.option('documents', 'status', s === 'active' ? 'published' : s), DOC.tone[s] || 'neutral');
const docType = t => h('span', {class: 'tag doc-type', text: META.option('documents', 'category', t)});
const docLive = d => !DOC.ended.has(d.status);
const docLock = d => d.locked ? h('span', {class: 'pill neutral doc-lock', title: 'Süreç bazlı erişim: dosyayı doküman sorumluları, süreç sahibi, süreç veya doküman birimi, okundu beyanı kampanyası, Yönetici ve iç denetçi açar', text: 'Erişim kısıtlı'}) : null;
const docLink = d => h('a', {href: '#/r/documents/' + d.id, text: `${d.code} · ${d.title}`});
/** Kart açıkken arkadaki liste ve kütüphane güncellenir (render() kartı kapatacağı için sayfa doğrudan çizilir). */
function docRefresh() {
  refreshList('documents'); invalidate('documents');
  const {parts, params} = Router.parse();
  if (parts[0] === 'document-library') PAGES['document-library'](parts, params).catch(e => toast(e.message, false));
}

/** Yeni doküman formu: kod önizlemesi, türe göre üst doküman seçenekleri, sürece göre önerilen klasör. */
async function newDocument(defaults = {}, onsaved) {
  const preview = h('div', {class: 'notice wide doc-code-preview', text: 'Kod kaydedilince türe ve sürece göre verilir.'});
  await Promise.all(['processes', 'document_folders', 'documents', 'org_units'].map(r => list(r).catch(() => [])));
  let rules = null;
  try { rules = (await api('documents-library')).rules; } catch (e) { /* kurallar okunamazsa süzme yapılmaz */ }
  await recordForm('documents', null, {defaults: {category: 'procedure', ...defaults}, only: DOC.form, extra: preview, title: 'Yeni doküman',
    onsaved: async r => { docRefresh(); if (onsaved) await onsaved(r); openRecord('documents', r.id); }});
  const form = preview.closest('form'); if (!form) return;
  const field = n => form.querySelector(`[name="${n}"]`);
  let folderTouched = !!defaults.folder_id;
  field('folder_id')?.addEventListener('change', () => { folderTouched = true; });
  const parentOptions = () => {
    const sel = field('parent_id'); if (!sel || !rules) return;
    const allowed = rules.types[field('category').value]?.parents || [];
    for (const o of sel.options) {
      if (!o.value) continue;
      const doc = (S.cache.documents || []).find(d => String(d.id) === o.value);
      o.hidden = o.disabled = !doc || !allowed.includes(doc.category) || DOC.ended.has(doc.status);
    }
    if (sel.selectedOptions[0]?.disabled) sel.value = '';
    sel.closest('.field').querySelector('span').firstChild.textContent = allowed.length ? 'Üst doküman (' + allowed.map(t => META.option('documents', 'category', t)).join(', ') + ')' : 'Üst doküman (bu tür en üst düzeydir)';
  };
  const refresh = debounce(async () => {
    parentOptions();
    const qs = new URLSearchParams({category: field('category').value});
    if (field('external')?.checked) qs.set('external', '1');
    const pid = field('process_id')?.value || (S.cache.documents || []).find(d => String(d.id) === field('parent_id')?.value)?.process_id;
    if (pid) qs.set('process_id', pid);
    try {
      const p = await api('documents-code-preview?' + qs);
      preview.textContent = `Kod önizlemesi: ${p.code}. Kesin kod kaydedilince verilir; ilk yayından sonra değişmez.`;
      if (!folderTouched && p.folder_id && field('folder_id')) field('folder_id').value = String(p.folder_id);
    } catch (e) { preview.textContent = 'Kod kaydedilince türe ve sürece göre verilir.'; }
  }, 120);
  for (const n of ['category', 'process_id', 'parent_id']) field(n)?.addEventListener('change', refresh);
  const externalFields = () => { const on = !!field('external')?.checked; for (const n of ['issuer', 'source_version', 'source_date']) field(n)?.closest('.field')?.classList.toggle('hidden', !on); };
  field('external')?.addEventListener('change', () => { externalFields(); refresh(); });
  externalFields(); refresh();
}
CREATE.documents = defaults => newDocument(defaults || {});

// ------------------------------------------------------------------ kütüphane ekranı
PAGES['document-library'] = async function documentLibrary(parts, params) {
  const L = await api('documents-library');
  Object.assign(DOC.people, L.people || {});
  const view = DOC.views.some(v => v[0] === params.get('v')) ? params.get('v') : 'folders';
  const live = L.documents.filter(docLive), archived = L.documents.filter(d => !docLive(d));
  const byId = new Map(L.documents.map(d => [d.id, d]));
  const procs = new Map(L.processes.map(p => [p.id, p]));
  const waiting = live.filter(d => ['in_check', 'in_review'].includes(d.status));
  const mineWaiting = waiting.filter(d => !docMe(d.prepared_by) && (d.status === 'in_check' ? docMe(d.reviewer)
    : !docMe(d.checked_by) && (d.approver ? docMe(d.approver) : META.can('manage'))));
  const published = live.filter(d => ['published', 'active'].includes(d.status));
  const overdue = published.filter(d => d.review_date && d.review_date < L.today);
  const canNew = canWrite('documents');
  setPage('Doküman Kütüphanesi', 'ISO 9001 7.5 dokümante edilmiş bilgi: klasörler, süreçlere göre doküman hiyerarşisi (politika → süreç tanımı → prosedür → talimat → form), hazırlayan – kontrol eden – onaylayan akışı ve arşiv. Doküman koduna tür ve süreç kısaltması girer (ör. PR-OLY-001).',
    [canNew ? btn('+ Doküman', () => newDocument({})) : null]);
  const strip = statStrip([['Yürürlükte', fmt.num(published.length, 0)], ['Hazırlıkta', fmt.num(live.filter(d => d.status === 'draft').length, 0)],
    ['Kontrolde / onayda', fmt.num(waiting.length, 0), waiting.length ? 'warn' : ''], ['Kontrolümü / onayımı bekleyen', fmt.num(mineWaiting.length, 0), mineWaiting.length ? 'warn' : ''],
    ['Gözden geçirmesi geçen', fmt.num(overdue.length, 0), overdue.length ? 'bad' : 'good'], ['Arşivde', fmt.num(archived.length, 0)]]);
  const search = h('input', {type: 'search', class: 'searchbar', placeholder: 'Kod, başlık, süreç veya kişi ara', 'aria-label': 'Dokümanlarda ara', value: params.get('q') || ''});
  const match = d => {
    const q = search.value.trim().toLocaleLowerCase(TR); if (!q) return true;
    const p = procs.get(d.process_id);
    return [d.code, d.title, d.owner, d.reviewer, d.approver, docWho(d.owner), docWho(d.reviewer), docWho(d.approver), p && p.name, p && p.abbreviation].some(x => String(x || '').toLocaleLowerCase(TR).includes(q));
  };
  const table = (items, {folder = false, empty: none = 'Doküman yok'} = {}) => items.length ? h('div', {class: 'tablewrap'}, h('table', {},
    h('thead', {}, h('tr', {}, ['Doküman', 'Tür', 'Süreç', folder ? 'Klasör' : null, 'Durum', 'Gözden geçirme'].filter(Boolean).map(t => h('th', {text: t})))),
    h('tbody', {}, items.map(d => {
      const parent = byId.get(d.parent_id); const p = procs.get(d.process_id);
      return h('tr', {class: 'clickable', tabindex: '0', onclick: () => openRecord('documents', d.id), onkeydown: e => { if (e.key === 'Enter') openRecord('documents', d.id); }},
        h('td', {class: 'cell-primary'}, h('span', {class: 'mono', text: d.code}), ' ', d.title, docLock(d),
          parent ? h('span', {class: 'cell-sub', text: `↳ ${parent.code} · ${parent.title}`}) : null),
        h('td', {}, docType(d.category)), h('td', {}, p ? p.name : h('span', {class: 'muted', text: '—'})),
        folder ? h('td', {class: 'small', text: folderPath(d.folder_id) || '—'}) : null,
        h('td', {}, docStatus(d.status), d.version ? h('span', {class: 'cell-sub', text: d.version}) : null),
        h('td', {class: late(d.review_date) && ['published', 'active'].includes(d.status) ? 'late' : '', text: fmt.date(d.review_date)}));
    })))) : empty(none, search.value ? 'Aramayı değiştirin.' : '');
  const folders = L.folders; const fById = new Map(folders.map(f => [f.id, f]));
  function folderPath(id) { const out = []; let f = fById.get(id); while (f && out.length < 8) { out.unshift(f.name); f = fById.get(f.parent_id); } return out.join(' / '); }
  const under = id => { const ids = new Set([id]); let grew = true; while (grew) { grew = false; for (const f of folders) if (ids.has(f.parent_id) && !ids.has(f.id)) { ids.add(f.id); grew = true; } } return ids; };

  // ---- klasörler
  let folderSel = params.get('f') ? (params.get('f') === 'none' ? 'none' : Number(params.get('f'))) : null;
  const folderView = () => {
    const host = h('div');
    const draw = () => {
      const counts = id => live.filter(d => under(id).has(d.folder_id)).length;
      const node = (f, depth) => {
        const kids = folders.filter(x => x.parent_id === f.id && (x.active || L.can_admin));
        return [h('button', {type: 'button', class: `cat-node d${Math.min(depth, 3)}` + (folderSel === f.id ? ' on' : '') + (f.active ? '' : ' off'), onclick: () => { folderSel = f.id; sync(); draw(); }},
          h('span', {class: 'doc-node'}, h('span', {text: f.name}), h('span', {class: 'count', text: String(counts(f.id))})),
          depth === 0 && f.doc_types ? h('span', {class: 'cell-sub', text: f.doc_types.split(',').map(t => META.option('documents', 'category', t)).join(', ')}) : null),
        kids.map(k => node(k, depth + 1))];
      };
      const orphan = live.filter(d => !d.folder_id || !fById.has(d.folder_id));
      const tree = h('nav', {class: 'cat-tree', 'aria-label': 'Klasörler'},
        h('button', {type: 'button', class: 'cat-node' + (folderSel === null ? ' on' : ''), onclick: () => { folderSel = null; sync(); draw(); }},
          h('span', {class: 'doc-node'}, h('strong', {text: 'Tüm dokümanlar'}), h('span', {class: 'count', text: String(live.length)}))),
        folders.filter(f => !f.parent_id && (f.active || L.can_admin)).map(f => node(f, 0)),
        orphan.length ? h('button', {type: 'button', class: 'cat-node' + (folderSel === 'none' ? ' on' : ''), onclick: () => { folderSel = 'none'; sync(); draw(); }},
          h('span', {class: 'doc-node'}, h('span', {text: 'Klasörsüz'}), h('span', {class: 'count', text: String(orphan.length)}))) : null,
        L.can_admin ? h('div', {class: 'doc-tree-actions'}, btn('+ Klasör', () => folderForm(null, {parent_id: typeof folderSel === 'number' ? folderSel : null}), 'ghost small')) : null);
      const f = typeof folderSel === 'number' ? fById.get(folderSel) : null;
      const items = (folderSel === null ? live : folderSel === 'none' ? orphan : live.filter(d => under(folderSel).has(d.folder_id))).filter(match);
      const head = f ? h('div', {class: 'doc-folder-head'},
        h('div', {}, h('div', {class: 'small muted', text: folderPath(f.parent_id) || 'Kök klasör'}), h('h3', {text: f.name}), f.description ? h('p', {class: 'muted small', text: f.description}) : null,
          f.category_id ? h('div', {class: 'chips'}, pill('Süreç kategorisi: ' + (L.categories.find(c => c.id === f.category_id)?.name || '—'), 'purple')) : null),
        h('div', {class: 'section-actions'}, canNew && f.active ? btn('+ Doküman', () => newDocument({folder_id: f.id}), 'secondary small') : null,
          L.can_admin ? btn('+ Alt klasör', () => folderForm(null, {parent_id: f.id}), 'ghost small') : null,
          L.can_admin ? btn('Klasörü düzenle', () => folderForm(f), 'ghost small') : null))
        : h('div', {class: 'doc-folder-head'}, h('div', {}, h('h3', {text: folderSel === 'none' ? 'Klasörsüz dokümanlar' : 'Tüm dokümanlar'}),
          h('p', {class: 'muted small', text: folderSel === 'none' ? 'Bir klasöre yerleştirilmemiş dokümanlar. Doküman kartından Düzenle ile klasör seçin.' : 'Yürürlükteki ve hazırlıktaki bütün dokümanlar; arşiv ayrı sekmededir.'})));
      fillEl(host, h('div', {class: 'catalog-layout'}, h('div', {class: 'panel tree-panel'}, tree),
        h('div', {class: 'panel'}, head, table(items, {folder: folderSel === null || (f && folders.some(x => x.parent_id === f.id)), empty: 'Bu klasörde doküman yok'}))));
    };
    search.addEventListener('input', debounce(draw, 150));
    draw();
    const missing = (L.categories_without_folder || {}).categories || [];
    const hint = missing.length && L.can_admin ? h('div', {class: 'notice warn'}, h('strong', {text: `${missing.length} süreç kategorisinin klasörü yok. `}),
      'Bu kategorilerdeki süreçlerin dokümanları türün genel klasörüne yerleşir. ', h('span', {class: 'toolbar'}, missing.map(c => btn('Klasör aç: ' + [c.clause, c.name].filter(Boolean).join(' '),
        () => folderForm(null, {name: c.name, category_id: c.id, parent_id: L.categories_without_folder.parent_id}), 'ghost small')))) : null;
    return h('div', {}, h('div', {class: 'toolbar'}, search), hint, host);
  };

  // ---- süreçlere göre
  const processView = () => {
    const host = h('div'); const onlyWith = h('input', {type: 'checkbox', id: 'docOnly', checked: true});
    const cats = L.categories; const cById = new Map(cats.map(c => [c.id, c]));
    const topOf = id => { let c = cById.get(id); while (c && c.parent_id && cById.get(c.parent_id)) c = cById.get(c.parent_id); return c ? c.id : null; };
    const draw = () => {
      const groups = new Map();
      for (const p of L.processes.filter(p => p.active)) {
        const docs = live.filter(d => d.process_id === p.id);
        const shown = docs.filter(match);
        if ((onlyWith.checked && !docs.length) || (search.value && !shown.length && !String(p.name).toLocaleLowerCase(TR).includes(search.value.trim().toLocaleLowerCase(TR)))) continue;
        const key = topOf(p.category_id); if (!groups.has(key)) groups.set(key, []);
        groups.get(key).push({p, docs: search.value ? shown : docs});
      }
      const order = [...groups.keys()].sort((a, b) => (cById.get(a)?.position ?? 9999) - (cById.get(b)?.position ?? 9999));
      fillEl(host, order.length ? order.map(key => {
        const c = cById.get(key);
        return h('div', {class: 'doc-cat'}, h('div', {class: 'pc-head'}, c && c.clause ? h('span', {class: 'pc-clause', text: c.clause}) : null,
          h('strong', {text: c ? c.name : 'Kategorisi atanmamış süreçler'}), h('span', {class: 'count', text: `${groups.get(key).length} süreç`})),
        h('div', {class: 'doc-proc-grid'}, groups.get(key).map(({p, docs}) => processCard(p, docs))));
      }) : empty('Gösterilecek süreç yok', onlyWith.checked ? 'Dokümanı olmayan süreçleri görmek için kutuyu kaldırın.' : ''));
    };
    const processCard = (p, docs) => {
      const ids = new Set(docs.map(d => d.id));
      const roots = docs.filter(d => !d.parent_id || !ids.has(d.parent_id));
      const rowsOut = [];
      const walk = (d, depth) => { rowsOut.push(docTreeRow(d, depth)); docs.filter(x => x.parent_id === d.id).forEach(x => walk(x, depth + 1)); };
      roots.sort((a, b) => TYPE_RANK(a.category) - TYPE_RANK(b.category) || a.code.localeCompare(b.code, TR)).forEach(d => walk(d, 0));
      return h('div', {class: 'panel doc-proc'}, h('div', {class: 'doc-proc-head'},
        h('div', {}, h('a', {href: '#/r/processes/' + p.id, text: p.name}), h('div', {class: 'cell-sub', text: [p.owner ? 'Sahip: ' + docWho(p.owner) : null, p.abbreviation ? 'Kod kısaltması: ' + p.abbreviation : null].filter(Boolean).join(' · ')})),
        canNew ? btn('+ Doküman', () => newDocument({process_id: p.id}), 'ghost small') : null),
      rowsOut.length ? h('div', {class: 'doc-tree'}, rowsOut) : h('div', {class: 'muted small', text: 'Doküman yok'}));
    };
    onlyWith.addEventListener('change', draw); search.addEventListener('input', debounce(draw, 150));
    draw();
    return h('div', {}, h('div', {class: 'toolbar'}, search, h('label', {class: 'toggle', for: 'docOnly'}, onlyWith, h('span', {text: 'Yalnızca dokümanı olan süreçler'}))),
      h('p', {class: 'muted small', text: 'Her sürecin dokümanları hiyerarşisiyle: süreç tanımı → prosedür → talimat → form. Gizli dokümanların dosyası süreç sahibine, süreç birimine ve doküman sorumlularına açıktır.'}), host);
  };

  // ---- onay akışı
  const flowView = () => {
    const host = h('div');
    const card = d => {
      const who = d.status === 'draft' ? ['Hazırlayan', docWho(d.prepared_by)] : d.status === 'in_check' ? ['Kontrol eden', docWho(d.reviewer)] : ['Onaylayan', docWho(d.approver) || 'Yönetici'];
      const mine = mineWaiting.includes(d) || (d.status === 'draft' && docMe(d.prepared_by));
      return h('button', {type: 'button', class: 'doc-card' + (mine ? ' mine' : ''), onclick: () => openRecord('documents', d.id)},
        h('span', {class: 'mono small', text: d.code}), h('strong', {text: d.title}),
        h('span', {class: 'chips'}, docType(d.category), d.revision_reason ? pill(META.option('documents', 'revision_reason', d.revision_reason), 'neutral') : null, mine ? pill('Sizde', 'warn') : null),
        d.pending_change ? h('span', {class: 'small muted', text: d.pending_change}) : null,
        h('span', {class: 'small', text: `${who[0]}: ${who[1] || '—'}`}),
        d.flow_due ? (d.flow_due < L.today ? pill('Hedef ' + fmt.date(d.flow_due) + ' · gecikti', 'bad') : h('span', {class: 'small muted', text: 'Hedef ' + fmt.date(d.flow_due)})) : null);
    };
    const draw = () => {
      const col = (status, title, hint) => {
        const items = live.filter(d => d.status === status && match(d));
        return h('div', {class: 'doc-col'}, h('div', {class: 'doc-col-head'}, h('strong', {text: title}), h('span', {class: 'count', text: String(items.length)})),
          h('div', {class: 'muted small', text: hint}), items.length ? items.map(card) : h('div', {class: 'muted small doc-col-empty', text: 'Yok'}));
      };
      const soon = published.filter(d => d.review_date && d.review_date <= iso(addDays(new Date(L.today + 'T00:00:00'), 30)) && match(d)).sort((a, b) => a.review_date.localeCompare(b.review_date));
      fillEl(host, h('div', {class: 'doc-flow'}, col('draft', 'Hazırlıkta', 'Hazırlayan dosyayı yükler ve gönderir'),
        col('in_check', 'Kontrolde', `Kontrol eden içeriği doğrular veya iade eder (hedef ${L.rules.flow_days.in_check} gün)`), col('in_review', 'Onayda', `Onaylayan yayımlar; kontrol eden onaylayamaz (hedef ${L.rules.flow_days.in_review} gün)`)),
      section(`Gözden geçirme zamanı gelen (${soon.length})`, table(soon, {empty: '30 gün içinde gözden geçirmesi gelen doküman yok'})));
    };
    search.addEventListener('input', debounce(draw, 150)); draw();
    return h('div', {}, h('div', {class: 'toolbar'}, search), host);
  };

  // ---- arşiv
  const archiveView = () => {
    const host = h('div');
    const draw = () => {
      const items = archived.filter(match).sort((a, b) => String(b.archived_at || '').localeCompare(String(a.archived_at || '')));
      fillEl(host, items.length ? h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Doküman', 'Tür', 'Arşivlenme', 'Gerekçe', 'Yerine geçen', 'Saklama bitişi'].map(t => h('th', {text: t})))),
        h('tbody', {}, items.map(d => {
          const next = byId.get(d.superseded_by); const expired = d.retain_until && d.retain_until < L.today;
          return h('tr', {class: 'clickable', tabindex: '0', onclick: () => openRecord('documents', d.id)},
            h('td', {class: 'cell-primary'}, h('span', {class: 'mono', text: d.code}), ' ', d.title, h('span', {class: 'cell-sub', text: d.version || 'Yayımlanmadan arşivlendi'})),
            h('td', {}, docType(d.category)), h('td', {}, fmt.date(d.archived_at), h('span', {class: 'cell-sub', text: docWho(d.archived_by)})),
            h('td', {class: 'small', text: d.archive_note || '—'}), h('td', {}, next ? h('a', {href: '#/r/documents/' + next.id, onclick: e => e.stopPropagation(), text: next.code}) : h('span', {class: 'muted', text: '—'})),
            h('td', {}, fmt.date(d.retain_until), d.status === 'disposed' ? pill('İmha edildi', 'bad') : d.disposal_action ? pill(d.disposal_action === 'extend' ? 'Süre uzatma önerildi' : 'İmha önerildi', 'purple')
              : expired ? pill('Saklama süresi doldu', 'warn') : null));
        })))) : empty('Arşivde doküman yok', 'Yürürlükten kaldırılan dokümanlar gerekçesi, tarihi ve saklama bitişiyle burada kalır; değiştirilemez.'));
    };
    search.addEventListener('input', debounce(draw, 150)); draw();
    return h('div', {}, h('div', {class: 'toolbar'}, search),
      h('p', {class: 'muted small', text: 'Arşivdeki doküman kullanımdan kalkmıştır: içeriği ve revizyon geçmişi saklanır, yeniden yayımlanmaz. Saklama süresi dolan doküman için Tedarikçi Yöneticisi veya Yönetici imha ya da süre uzatma önerir, öneriyi başka bir yönetici onaylar (dört göz). İmha edilen dokümanın dosyası açılmaz; kaydı ve geçmişi kalır.'}), host);
  };

  // ---- kurallar
  const rulesView = () => {
    const R = L.rules; const fmtR = R.code_format;
    const sample = t => fmtR.pattern.replace('{type}', R.types[t].abbr).replace('{process}', 'OLY').replace('{seq}', '1'.padStart(fmtR.digits, '0'));
    const used = t => L.documents.filter(d => d.category === t).length;
    const typesTable = h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Tür', 'Kısaltma', 'Bağlanabileceği üst türler', 'Örnek kod', 'Doküman'].map(t => h('th', {text: t})))),
      h('tbody', {}, Object.keys(R.types).map(t => h('tr', {}, h('td', {}, docType(t)), h('td', {class: 'mono', text: R.types[t].abbr}),
        h('td', {class: 'small', text: R.types[t].parents.length ? R.types[t].parents.map(p => META.option('documents', 'category', p)).join(', ') : 'En üst düzey'}),
        h('td', {class: 'mono', text: sample(t)}), h('td', {class: 'num', text: String(used(t))}))))));
    const levels = R.protected_levels.map(l => META.option('documents', 'confidentiality', l)).join(', ') || 'yok';
    const abbrRows = L.processes.filter(p => p.active).map(p => h('tr', {}, h('td', {}, h('a', {href: '#/r/processes/' + p.id, text: p.name})),
      h('td', {class: 'mono'}, p.abbreviation || h('span', {class: 'muted', text: 'İlk dokümanda addan üretilir'})),
      h('td', {class: 'num', text: String(L.documents.filter(d => d.process_id === p.id).length)}),
      L.can_admin ? h('td', {}, btn('Değiştir', () => recordForm('processes', p, {only: ['abbreviation'], title: 'Süreç kısaltması: ' + p.name, onsaved: () => render()}), 'ghost small')) : null));
    return h('div', {class: 'doc-rules'},
      section('Kod şeması', kv([['Biçim', h('span', {class: 'mono', text: fmtR.pattern})], ['Sıra numarası', `${fmtR.digits} hane, tür ve süreç başına ayrı sayaç`],
        ['Süreçsiz doküman', h('span', {class: 'mono', text: fmtR.no_process})], ['Örnek', h('span', {class: 'mono', text: sample('procedure') + ' (Olay Yönetimi süreci prosedürü)'})],
        ['Değişmezlik', 'Kod oluşturulurken verilir; hiç yayımlanmamış taslakta tür veya süreç değişirse yenilenir, ilk yayından sonra değişmez.']]),
      L.can_admin ? btn('Kuralları düzenle', () => rulesDialog(L), 'secondary small') : null),
      section('Doküman türleri ve hiyerarşi', h('div', {}, h('p', {class: 'muted small', text: 'Alt doküman yalnızca izin verilen üst türün altına bağlanır; süreci seçilmemişse üst dokümanın sürecini alır.'}), typesTable)),
      section('Onay ve erişim', kv([['Onay akışı', R.check_step ? 'Hazırlayan → kontrol eden → onaylayan (üç ayrı kişi; kontrol eden zorunlu)' : 'Hazırlayan → (atanmışsa kontrol eden) → onaylayan'],
        ['Süreç bazlı erişim', `${levels} dokümanların dosyası yalnızca süreç sahibine, süreç ve doküman birimine, doküman sorumlularına, Yöneticiye, iç denetçiye ve okundu beyanı istenen kişiye açılır.`],
        ['Arşiv saklama süresi', `${R.archive_retention_years} yıl (dokümanda saklama süresi varsa o geçerli)`]])),
      section(`Süreç kısaltmaları (${L.processes.filter(p => p.active).length})`, h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Süreç', 'Kısaltma', 'Doküman', L.can_admin ? '' : null].filter(x => x !== null).map(t => h('th', {text: t})))), h('tbody', {}, abbrRows)))));
  };

  const counts = {flow: waiting.length, archive: archived.length};
  const tabNode = tabs(DOC.views.map(([key, label]) => ({key, label, count: counts[key], render: () => ({folders: folderView, process: processView, flow: flowView, archive: archiveView, rules: rulesView}[key])()})),
    view, key => { history.replaceState(null, '', '#/document-library?v=' + key); });
  function sync() { history.replaceState(null, '', '#/document-library?v=folders' + (folderSel !== null ? '&f=' + folderSel : '')); }
  content(strip, h('div', {class: 'panel'}, tabNode));
};

const TYPE_ORDER = ['policy', 'process', 'procedure', 'instruction', 'form', 'record', 'plan', 'standard', 'guideline', 'contract_clause'];
const TYPE_RANK = t => { const i = TYPE_ORDER.indexOf(t); return i < 0 ? 99 : i; };
function docTreeRow(d, depth) {
  return h('div', {class: `doc-tree-row d${Math.min(depth, 4)}`},
    h('button', {type: 'button', class: 'tree-open', onclick: () => openRecord('documents', d.id)}, docType(d.category), h('span', {class: 'mono small', text: d.code}), h('span', {text: d.title})),
    h('span', {class: 'tree-tags'}, docLock(d), docStatus(d.status)));
}

function folderForm(folder, defaults = {}) {
  recordForm('document_folders', folder, {defaults, only: ['name', 'parent_id', 'category_id', 'doc_types', 'external', 'description', 'position', 'active'],
    title: folder ? 'Klasörü düzenle: ' + folder.name : 'Yeni klasör',
    extra: h('div', {class: 'notice wide', text: 'Türler virgülle yazılır (ör. form veya procedure,instruction). Bu türden yeni doküman, klasör seçilmezse buraya yerleşir; süreç kategorisi bağlı alt klasör varsa oraya. "Dış kaynaklı" işaretli klasör, dış kaynaklı dokümanların (standart, mevzuat, müşteri şartnamesi) varsayılan yeridir. Kendisinde veya alt klasörlerinde doküman bulunan klasör pasifleştirilemez; pasifleşen klasörün alt klasörleri de pasifleşir.'}),
    onsaved: () => { invalidate('document_folders'); Drawer.close(); render(); }});
}

function rulesDialog(L) {
  const R = L.rules; const kinds = Object.keys(R.types);
  const abbr = {}, parents = {};
  const rowsEl = kinds.map(t => {
    abbr[t] = h('input', {type: 'text', value: R.types[t].abbr, maxlength: '6', class: 'mono doc-abbr', 'aria-label': 'Kısaltma: ' + META.option('documents', 'category', t)});
    parents[t] = kinds.map(p => { const id = `par_${t}_${p}`; const box = h('input', {type: 'checkbox', id, value: p, checked: R.types[t].parents.includes(p)}); return h('label', {class: 'toggle small', for: id}, box, h('span', {text: META.option('documents', 'category', p)})); });
    return h('tr', {}, h('td', {}, docType(t)), h('td', {}, abbr[t]), h('td', {}, h('div', {class: 'doc-parents'}, parents[t])));
  });
  const pattern = h('input', {type: 'text', id: 'rPattern', value: R.code_format.pattern, class: 'mono'});
  const digits = h('input', {type: 'number', id: 'rDigits', min: '2', max: '6', value: String(R.code_format.digits)});
  const general = h('input', {type: 'text', id: 'rGeneral', value: R.code_format.no_process, maxlength: '6', class: 'mono'});
  const check = h('input', {type: 'checkbox', id: 'rCheck', checked: R.check_step});
  const retention = h('input', {type: 'number', id: 'rRet', min: '0', max: '100', value: String(R.archive_retention_years)});
  const levels = ['public', 'internal', 'confidential', 'restricted'].map(l => { const box = h('input', {type: 'checkbox', id: 'lv_' + l, value: l, checked: R.protected_levels.includes(l)}); return h('label', {class: 'toggle small', for: 'lv_' + l}, box, h('span', {text: META.option('documents', 'confidentiality', l)})); });
  const err = h('div', {class: 'notice bad hidden', role: 'alert'});
  const reason = h('textarea', {id: 'rReason', placeholder: 'Neden değiştiriyorsunuz? (ör. yeni prosedür türü eklendi; kalite yönetim temsilcisinin talebi)'});
  const field = (label, control, id) => h('label', {class: 'field', for: id}, h('span', {text: label}), h('div', {class: 'control'}, control));
  Modal.open('Kodlama ve hiyerarşi kuralları', h('div', {},
    h('p', {class: 'intro', text: 'Değişiklik yeni kodlara ve yeni bağlara uygulanır; verilmiş kodlar ve mevcut bağlar değişmez. Kısaltma 1–6 büyük Latin harf veya rakamdır.'}), err,
    h('div', {class: 'formgrid'}, field('Kod biçimi ({type}, {process}, {seq})', pattern, 'rPattern'), field('Sıra numarası hanesi', digits, 'rDigits'),
      field('Süreçsiz doküman kısaltması', general, 'rGeneral'), field('Arşiv saklama süresi (yıl)', retention, 'rRet'),
      h('label', {class: 'toggle wide', for: 'rCheck'}, check, h('span', {text: 'Kontrol eden zorunlu (hazırlayan – kontrol eden – onaylayan)'})),
      h('div', {class: 'field wide'}, h('span', {text: 'Süreç bazlı erişim uygulanan gizlilik düzeyleri'}), h('div', {class: 'doc-parents'}, levels))),
    h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Tür', 'Kısaltma', 'Bağlanabileceği üst türler'].map(t => h('th', {text: t})))), h('tbody', {}, rowsEl))),
    h('label', {class: 'field', for: 'rReason'}, h('span', {}, 'Değişiklik gerekçesi', h('span', {class: 'req', text: ' *'})), h('div', {class: 'control'}, reason),
      h('span', {class: 'muted small', text: 'En az 10 karakter. Değişen her parametrenin denetim izine önceki değerle birlikte yazılır.'}))), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Kaydet', async () => {
      const types = {}; for (const t of kinds) types[t] = {abbr: abbr[t].value.trim().toUpperCase(), parents: parents[t].map(l => l.querySelector('input')).filter(b => b.checked).map(b => b.value)};
      const values = {'documents.types': types, 'documents.code_format': {pattern: pattern.value.trim(), digits: Number(digits.value), no_process: general.value.trim().toUpperCase()},
        'documents.check_step': check.checked, 'documents.archive_retention_years': Number(retention.value),
        'documents.protected_levels': levels.map(l => l.querySelector('input')).filter(b => b.checked).map(b => b.value)};
      let out;
      try {                                                  // tek işlem: biri hatalıysa hiçbiri kaydedilmez (K-057)
        out = await api('documents-rules', {method: 'POST', body: {values, reason: reason.value.trim()}});
      } catch (e) { err.textContent = e.message; err.classList.remove('hidden'); throw e; }
      invalidate('policies'); Modal.close(); render();
      if (out.pending?.length) await alertDialog('İkinci onay bekleniyor', `${out.pending.join(', ')} parametresi çift onaylıdır (policy.dual_control): değişiklik başka bir Yönetici onaylayınca geçerli olur. Yönetim → Politika Parametreleri ekranından izleyin.`);
      else toast(out.saved.length ? 'Kurallar kaydedildi' : 'Değişiklik yok');
    })], true);
}

// ------------------------------------------------------------------ doküman çekmecesi
DETAILS.documents = async function documentDetail(id, tab) {
  await Promise.all(['processes', 'org_units', 'document_folders'].map(r => list(r).catch(() => [])));
  let d; try { d = await api(`documents/${id}/context`); } catch (e) { toast(e.message, false); return; }
  Object.assign(DOC.people, d.people || {});
  const can = canWrite('documents'); const reload = t => { docRefresh(); DETAILS.documents(id, t); };
  const act = body => api(`documents/${id}/transition`, {method: 'POST', body}).then(() => { toast('Kaydedildi'); reload(); });
  const status = d.status === 'active' ? 'published' : d.status; const ended = DOC.ended.has(status);
  const open = d.access.open; const gone = status === 'disposed';     // SDV-AN-21 (K-070): imha edilen dokümanın dosyası açılmaz
  const disposalLabel = d.disposal_action === 'extend' ? `Saklama süresini ${d.disposal_years} yıl uzatma` : 'İmha';
  const isApprover = d.approver ? docMe(d.approver) || S.me.role === 'ADMIN' : META.can('manage');
  const isReviewer = docMe(d.reviewer) || S.me.role === 'ADMIN';
  const fileRow = f => h('li', {class: 'file-row'}, h('span', {}, h('strong', {text: f.file_name}), h('span', {class: 'cell-sub mono', text: `${sizeText(f.file_size)} · SHA-256 ${String(f.sha256).slice(0, 16)}…`})),
    btn('İndir', () => download(`documents/${id}/files/${f.id || f.file_id}`, f.file_name), 'ghost small'));
  const steps = () => {
    const order = ['draft', 'in_check', 'in_review', 'published']; const at = ended ? -1 : order.indexOf(status);
    const rev = d.revisions[0];
    const step = (i, title, person, sub) => h('li', {class: 'doc-step' + (i < at || (status === 'published' && i === 3) ? ' done' : i === at ? ' now' : '') + (i === 1 && !d.check_step && !d.reviewer ? ' skip' : '')},
      h('strong', {text: title}), h('span', {text: person || '—'}), sub ? h('span', {class: 'cell-sub', text: sub}) : null);
    return h('ol', {class: 'doc-steps', 'aria-label': 'Yaşam döngüsü'},
      step(0, 'Hazırlayan', docWho(status === 'published' && rev ? rev.prepared_by : d.prepared_by), status === 'draft' && d.revision_reason ? META.option('documents', 'revision_reason', d.revision_reason) : null),
      step(1, 'Kontrol eden', docWho(status === 'published' && rev ? rev.checked_by || d.reviewer : d.checked_by || d.reviewer), d.checked_at ? fmt.datetime(d.checked_at) : status === 'in_check' ? 'Kontrol bekliyor' : null),
      step(2, 'Onaylayan', docWho(status === 'published' && rev ? rev.approved_by : d.approver) || 'Yönetici', status === 'in_review' ? 'Onay bekliyor' : null),
      step(3, 'Yayın', d.current_revision ? 'Rev. ' + d.current_revision : 'Yayımlanmadı', d.effective_date ? fmt.date(d.effective_date) : null));
  };
  const lateFlow = !!d.flow_due && d.flow_due < today();
  const flowDue = d.flow_due ? ` · hedef ${fmt.date(d.flow_due)}${lateFlow ? ', gecikti' : ''}` : '';
  const notices = [
    !open ? h('div', {class: 'notice warn', text: `Bu doküman süreç bazlı erişimle korunuyor; dosyayı doküman sorumluları (sahip, hazırlayan, kontrol eden, onaylayan), süreç sahibi, süreç veya doküman birimi, açık okundu beyanı kampanyasındaki kişiler, Yönetici ve iç denetçi açar. Erişim için: ${d.access.contact || 'doküman sahibi'}.`}) : null,
    gone ? h('div', {class: 'notice bad', text: `İmha edildi: ${fmt.date(d.disposed_at)} · ${docWho(d.disposed_by)}. Dosyalar artık açılmaz; kayıt, revizyon geçmişi ve olaylar saklanır.`}) : null,
    d.disposal_action ? h('div', {class: 'notice warn', text: `${disposalLabel} önerildi (${docWho(d.disposal_proposed_by)}, ${fmt.date(d.disposal_proposed_at)}): ${d.disposal_note}. Öneriyi yapan dışında bir Tedarikçi Yöneticisi veya Yönetici karar verir.`}) : null,
    status === 'archived' && d.disposal_due && !d.disposal_action ? h('div', {class: 'notice warn', text: `Saklama süresi doldu (${fmt.date(d.retain_until)}). Tedarikçi Yöneticisi veya Yönetici imha ya da süre uzatma önerir; öneriyi başka bir yönetici onaylar.`}) : null,
    ended && !gone ? h('div', {class: 'notice', text: `Arşivde: ${fmt.date(d.archived_at)}${d.archived_by ? ' · ' + docWho(d.archived_by) : ''}. Gerekçe: ${d.archive_note || '—'}. Saklama bitişi: ${fmt.date(d.retain_until)}.`},
      d.superseded_doc ? h('div', {}, 'Yerine geçen: ', docLink(d.superseded_doc)) : null) : null,
    status === 'in_check' ? h('div', {class: 'notice ' + (lateFlow ? 'bad' : 'warn'), text: `Kontrol bekliyor (kontrol eden: ${docWho(d.reviewer)}${flowDue}). Değişiklik: ${d.pending_change || '—'}`}) : null,
    status === 'in_review' ? h('div', {class: 'notice ' + (lateFlow ? 'bad' : 'warn'), text: `Onay bekliyor (onaylayan: ${docWho(d.approver) || 'Yönetici'}${flowDue}). Değişiklik: ${d.pending_change || '—'}`}) : null,
    status === 'draft' && d.current_revision ? h('div', {class: 'notice', text: `Yeni revizyon hazırlanıyor (${META.option('documents', 'revision_reason', d.revision_reason) || 'neden belirtilmedi'}${d.revision_ref ? ': ' + refText(d.revision_ref) : ''}). Yürürlükteki sürüm Rev. ${d.current_revision} olarak kalır.`}) : null,
    d.ancestors.some(a => DOC.ended.has(a.status)) ? h('div', {class: 'notice warn', text: 'Üst doküman arşivde; Düzenle ile yeni bir üst doküman seçin.'}) : null];
  const summary = () => h('div', {}, steps(), ...notices,
    statStrip([['Revizyon', d.current_revision ? 'Rev. ' + d.current_revision : '—'], ['Yürürlük', fmt.date(d.effective_date)],
      ['Gözden geçirme', fmt.date(d.review_date), d.review_overdue ? 'bad' : ''], ['Gizlilik', META.option('documents', 'confidentiality', d.confidentiality), d.access.protected ? 'warn' : '']]),
    d.current_file && !gone ? section('Yürürlükteki dosya', h('ul', {class: 'mini'}, fileRow({...d.current_file, id: d.current_file.file_id}))) : null,
    !d.current_file && d.current_link ? section('Yürürlükteki içerik', h('div', {}, extLink(d.current_link), h('div', {class: 'muted small', text: `Rev. ${d.current_revision} bu bağlantıyla yayımlandı.`}))) : null,
    section('Doküman', kv([['Tür', display('documents', 'category', d.category)],
      ['Dış kaynak', d.external ? [d.issuer, d.source_version ? 'sürüm ' + d.source_version : null, d.source_date ? fmt.date(d.source_date) : null].filter(Boolean).join(' · ') || 'Evet' : null],
      ['Süreç', d.process ? h('a', {href: '#/r/processes/' + d.process.id, text: d.process.name + (d.process.abbreviation ? ` (${d.process.abbreviation})` : '')}) : null],
      ['Klasör', d.folder ? h('a', {href: '#/document-library?v=folders&f=' + d.folder.id, text: d.folder.path.map(p => p.name).join(' / ')}) : null],
      ['Üst doküman', d.ancestors.length ? docLink(d.ancestors[d.ancestors.length - 1]) : null],
      ['Birim', display('documents', 'org_unit_id', d.org_unit_id)], ['Sahip', docWho(d.owner)], ['Kontrol eden (atanan)', docWho(d.reviewer)], ['Onaylayan (atanan)', docWho(d.approver)],
      ['Gözden geçirme sıklığı', d.review_period_months ? d.review_period_months + ' ay' : null], ['Saklama süresi', d.retention_years ? d.retention_years + ' yıl' : null],
      [status === 'published' ? 'Referans bağlantı' : 'Referans bağlantı (hazırlanan sürüm)', extLink(d.reference_url)], ['Açıklama', d.description]])));
  const hierarchy = () => {
    const ids = new Set([d.id, ...d.descendants.map(x => x.id)]);
    const rowsOut = d.ancestors.map((a, i) => docTreeRow({...a, locked: false}, i));
    const base = d.ancestors.length;
    rowsOut.push(h('div', {class: `doc-tree-row self d${Math.min(base, 4)}`}, h('span', {class: 'tree-open'}, docType(d.category), h('span', {class: 'mono small', text: d.code}), h('strong', {text: d.title})), h('span', {class: 'tree-tags'}, docStatus(status))));
    const walk = (parent, depth) => d.descendants.filter(x => x.parent_id === parent).sort((a, b) => TYPE_RANK(a.category) - TYPE_RANK(b.category) || a.code.localeCompare(b.code, TR)).forEach(x => { if (ids.has(x.id)) { rowsOut.push(docTreeRow(x, depth)); walk(x.id, depth + 1); } });
    walk(d.id, base + 1);
    const types = d.child_types.map(t => META.option('documents', 'category', t)).join(', ');
    return h('div', {}, h('p', {class: 'muted small', text: d.parent_types.length ? `${META.option('documents', 'category', d.category)} şu türlerin altına bağlanır: ${d.parent_types.map(t => META.option('documents', 'category', t)).join(', ')}.` : `${META.option('documents', 'category', d.category)} en üst düzey dokümandır.`}),
      h('div', {class: 'doc-tree'}, rowsOut),
      d.child_types.length ? h('p', {class: 'muted small', text: `Bu dokümanın altına bağlanabilecek türler: ${types}.`}) : null,
      can && !ended && d.child_types.length ? h('div', {class: 'section-actions'}, btn('+ Alt doküman', () => newDocument({parent_id: d.id, process_id: d.process_id, category: d.child_types[0], org_unit_id: d.org_unit_id, confidentiality: d.confidentiality}), 'secondary small')) : null,
      d.supersedes.length ? section('Yerine geçtiği arşiv dokümanları', recordList('documents', d.supersedes, {chips: x => [docStatus(x.status)]})) : null);
  };
  const revisions = () => d.revisions.length ? h('ul', {class: 'timeline'}, d.revisions.map(r => h('li', {},
    h('strong', {text: `Rev. ${r.revision} · ${fmt.date(r.effective_date)}`}), ' ', r.reason ? pill(META.option('documents', 'revision_reason', r.reason), 'neutral') : null,
    h('div', {text: r.change_summary}),
    r.reason_ref ? h('div', {class: 'small'}, 'Neden kaydı: ', h('a', {href: `#/r/${r.reason_ref.type}/${r.reason_ref.id}`, text: refText(r.reason_ref)})) : null,
    h('div', {class: 'muted small', text: `Hazırlayan ${docWho(r.prepared_by)}${r.checked_by ? ' · kontrol eden ' + docWho(r.checked_by) : ''} · onaylayan ${docWho(r.approved_by)} · ${fmt.datetime(r.approved_at)}`}),
    r.reference_url && open ? h('div', {class: 'small'}, 'Bağlantı: ', extLink(r.reference_url)) : null,
    r.file_id && open && !gone ? btn('Dosya: ' + r.file_name, () => download(`documents/${id}/files/${r.file_id}`, r.file_name), 'ghost small') : null)))
    : empty('Revizyon yok', 'İlk onayla Rev. 1 oluşur. Revizyon kayıtları değiştirilemez.');
  const history = () => d.events.length ? h('ul', {class: 'timeline'}, d.events.map(e => h('li', {},
    h('strong', {text: META.option('document_events', 'event', e.event)}), e.revision ? h('span', {class: 'muted small', text: ` · Rev. ${e.revision}`}) : null,
    e.note ? h('div', {text: e.note}) : null, h('div', {class: 'muted small', text: `${docWho(e.actor)} · ${fmt.datetime(e.occurred_at)}`}))))
    : empty('Geçmiş yok', 'Gönderme, kontrol, iade, onay, revizyon, gözden geçirme ve arşiv olayları burada değiştirilemez biçimde tutulur.');
  const filesTab = () => gone ? h('div', {class: 'notice', text: 'Doküman imha edildi; dosyalar açılmaz.'}) : !open ? h('div', {class: 'notice warn', text: 'Dosyalar süreç bazlı erişimle korunuyor.'}) : h('div', {}, d.files.length ? h('ul', {class: 'mini'}, d.files.map(fileRow)) : h('div', {class: 'muted small', text: 'Dosya yok'}),
    can && status === 'draft' ? h('p', {}, uploadButton()) : null);
  const relations = () => h('div', {},
    hasModule('grc') ? section(`Karşıladığı standart maddeleri (${d.clauses.length})`, recordList('clauses', d.clauses.map(c => ({...c, title: `${c.title} (${c.standard})`})), {none: 'Madde eşlemesi yok'}),
      can && !ended ? btn('Maddeleri seç', async () => {
        const ids = await pickClauses('Dokümanın karşıladığı maddeler', d.clauses.map(c => ({id: c.id, standard_id: c.standard_id})), {intro: 'Dokümanın karşıladığı standart maddelerini seçin.'});
        if (ids) { await api(`documents/${id}/clauses`, {method: 'POST', body: {clause_ids: ids}}); toast('Madde eşlemesi kaydedildi'); reload('relations'); }
      }, 'ghost small') : null) : null,
    hasModule('grc') ? section(`Bağlı kontroller (${d.controls.length})`, recordList('controls', d.controls, {none: 'Kontrol yok. Kontrol eşlemesi kontrol ekranından yapılır.'})) : null,
    hasModule('continuity') ? section(`Süreklilik planları (${d.plans.length})`, recordList('bc_plans', d.plans, {none: 'Plan yok'})) : null);
  function uploadButton() {
    const input = h('input', {type: 'file', accept: '.pdf,.docx,.xlsx,.pptx,.txt,.md,.png,.jpg', class: 'hidden'});
    input.addEventListener('change', async () => {
      const file = input.files[0]; if (!file) return;
      if (file.size > 12 * 1024 * 1024) { toast('Dosya 12 MB sınırını aşıyor', false); return; }
      try { await api(`documents/${id}/files`, {method: 'POST', body: {file_name: file.name, content_base64: await fileToBase64(file)}}); toast('Dosya yüklendi'); reload('files'); }
      catch (e) { toast(e.message, false); }
    });
    return h('span', {}, input, btn('Dosya yükle', () => input.click(), 'secondary small'));
  }
  const buttons = [];
  if (can && status === 'draft') {
    const toCheck = d.reviewer || d.check_step;
    buttons.push(btn('Düzenle', () => recordForm('documents', d, {only: DOC.form, onsaved: () => reload()}), 'secondary'), uploadButton(),
      btn(toCheck ? 'Kontrole gönder' : 'Onaya gönder', () => transition((toCheck ? 'Kontrole gönder: ' : 'Onaya gönder: ') + d.code,
        toCheck ? `Değişiklik özetini yazın (ne değişti, neden). Doküman önce kontrol edene (${docWho(d.reviewer) || 'atanmamış — önce Düzenle ile seçin'}), sonra onaylayana gider. Hazırlayan, kontrol eden ve onaylayan üç ayrı kişidir.`
          : 'Değişiklik özetini yazın (ne değişti, neden). Onaylayan kişi dokümanı inceleyip yayımlar; hazırlayan kendi dokümanını onaylayamaz.',
        'Değişiklik özeti', 'Gönder', note => act({action: 'submit', change_summary: note}))));
  }
  if (status === 'in_check' && isReviewer && !docMe(d.prepared_by)) buttons.push(
    btn('İade et', () => transition('İade et: ' + d.code, 'Doküman taslağa döner; gerekçe hazırlayana iletilir.', 'İade gerekçesi', 'İade et', note => act({action: 'reject', note})), 'secondary'),
    btn('Kontrol edildi, onaya gönder', () => transition('Kontrol edildi: ' + d.code, `İçeriği doğruladığınızı kaydedin. Doküman onaylayana (${docWho(d.approver) || 'Yönetici'}) gider; kontrol eden aynı dokümanı onaylayamaz.`, 'Kontrol notu', 'Onaya gönder', note => act({action: 'check', note}), {required: false})));
  if (status === 'in_review' && isApprover && !docMe(d.prepared_by) && !docMe(d.checked_by)) buttons.push(
    btn('İade et', () => transition('İade et: ' + d.code, 'Doküman taslağa döner; gerekçe hazırlayana iletilir.', 'İade gerekçesi', 'İade et', note => act({action: 'reject', note})), 'secondary'),
    btn('Onayla ve yayımla', () => approveDialog(d, act)));
  if (can && status === 'published') {
    buttons.push(btn('Düzenle', () => recordForm('documents', d, {only: DOC.published, title: 'Üst veriyi düzenle: ' + d.code,
      extra: h('div', {class: 'notice wide', text: 'Yayımlanmış dokümanın içeriği, türü ve referans bağlantısı değişmez; bunlar için ' + (docMe(d.owner) || META.can('manage') ? 'yeni revizyon başlatın' : 'doküman sahibinden yeni revizyon isteyin') + '. Kod sabittir.'}), onsaved: () => reload()}), 'secondary'),
    docMe(d.owner) || META.can('manage') ? btn('Yeni revizyon başlat', () => reviseDialog(d, act)) : null);
    if (docMe(d.owner) || META.can('manage')) buttons.push(btn('Gözden geçirildi', () => transition('Gözden geçirildi: ' + d.code,
      `Doküman değişiklik gerektirmeden gözden geçirildiyse kaydedin; sonraki gözden geçirme tarihi ${d.review_period_months || 12} ay ileri alınır. Değişiklik gerekiyorsa yeni revizyon başlatın.`,
      'Gözden geçirme notu', 'Kaydet', note => act({action: 'confirm_review', note})), 'ghost'));
  }
  if (META.can('manage') && !ended) buttons.push(btn('Arşivle', () => archiveDialog(d, act), 'ghost'));
  // SDV-AN-21 (K-070): saklama süresi dolan arşiv dokümanında imha / süre uzatma önerisi ve dört gözlü karar
  if (META.can('manage') && status === 'archived' && d.disposal_due && !d.disposal_action) buttons.push(btn('İmha / süre uzatma öner', () => disposalDialog(d, act), 'secondary'));
  if (META.can('manage') && d.disposal_action && !docMe(d.disposal_proposed_by)) buttons.push(
    btn('Öneriyi reddet', () => transition('Öneriyi reddet: ' + d.code, 'Öneri kalkar; gerekçe doküman geçmişine yazılır ve önerene iletilir.', 'Ret gerekçesi (en az 10 karakter)', 'Reddet',
      note => act({action: 'decide_disposal', approve: false, note})), 'secondary'),
    btn(d.disposal_action === 'extend' ? 'Süre uzatmayı onayla' : 'İmhayı onayla', () => confirmDialog(d.disposal_action === 'extend' ? 'Saklama süresi uzatılsın mı?' : 'Doküman imha edilsin mi?',
      d.disposal_action === 'extend' ? `Saklama bitişi ${d.disposal_years} yıl ileri alınır.` : 'Doküman "İmha edildi" olur: dosyaları artık açılmaz; kaydı, revizyon geçmişi ve olayları saklanır. Bu karar geri alınmaz.',
      'Onayla', d.disposal_action === 'extend' ? '' : 'danger').then(ok => ok && act({action: 'decide_disposal', approve: true}))));
  Drawer.open(d.code + ' · ' + d.title, h('div', {}, h('div', {class: 'chips'}, docStatus(status), display('documents', 'category', d.category),
    d.version ? h('span', {class: 'chip', text: d.version}) : null, d.access.protected ? pill(open ? 'Süreç bazlı erişim' : 'Erişim kısıtlı', open ? 'purple' : 'warn') : null,
    d.review_overdue ? pill('Gözden geçirme gecikti', 'bad') : null, d.external ? pill('Dış kaynaklı', 'purple') : null, lateFlow ? pill('Akış hedefi geçti', 'bad') : null), h('br'),
  tabs([{key: 'summary', label: 'Özet', render: summary}, {key: 'hierarchy', label: 'Hiyerarşi', count: d.ancestors.length + d.descendants.length, render: hierarchy},
    {key: 'revisions', label: 'Revizyonlar', count: d.revisions.length, render: revisions}, {key: 'history', label: 'Geçmiş', count: d.events.length, render: history},
    {key: 'files', label: 'Dosyalar', count: open ? d.files.length : undefined, render: filesTab}, {key: 'relations', label: 'İlişkiler', render: relations}], tab)), buttons, 'Doküman');
};

/** Revizyon nedeninin bağlı olduğu kayıt: "BUL-2026-0004 · Başlık (Bulgu)". */
const refText = r => `${r.code || '#' + r.id} · ${r.title || ''} (${META.option('documents', 'revision_ref_type', r.type)})`;
/** SDV-AN-20 (K-070): bulgu / DÖF kartında "Bu kayıt nedeniyle revize edilen dokümanlar". */
function docLinkedSection(items) {
  if (!items || !items.length) return null;
  return section(`Bu kayıt nedeniyle revize edilen dokümanlar (${items.length})`, h('ul', {class: 'mini'}, items.map(x => h('li', {class: 'link', onclick: () => openRecord('documents', x.document_id)},
    h('strong', {text: `${x.code} · ${x.title}`}), h('span', {class: 'cell-sub', text: `Rev. ${x.revision} · ${x.status === 'published' ? 'yayımlandı ' + fmt.date(x.date) : 'hazırlanıyor'}`}),
    h('div', {class: 'chips'}, x.status === 'published' ? pill('Yayımlandı', 'good') : pill('Revizyon sürüyor', 'warn'))))));
}
function reviseDialog(d, act) {
  const reasons = (META.field('documents', 'revision_reason')?.options || []).filter(o => o.value !== 'new');
  const sel = h('select', {id: 'revReason'}, h('option', {value: '', text: '— Seçin —'}), reasons.map(o => h('option', {value: o.value, text: o.label})));
  const refTypes = (META.field('documents', 'revision_ref_type')?.options || []).filter(o => META.def(o.value));
  const refType = h('select', {id: 'revRefType'}, h('option', {value: '', text: '— Bağlanmadı —'}), refTypes.map(o => h('option', {value: o.value, text: o.label})));
  const refId = h('select', {id: 'revRefId'}, h('option', {value: '', text: '— Önce kayıt türünü seçin —'})); refId.disabled = true;
  refType.addEventListener('change', async () => {
    clear(refId); refId.disabled = !refType.value;
    if (!refType.value) { refId.append(h('option', {value: '', text: '— Önce kayıt türünü seçin —'})); return; }
    const items = await list(refType.value).catch(() => []);
    append(refId, [h('option', {value: '', text: '— Kayıt seçin —'}), items.map(x => h('option', {value: x.id, text: `${x.code || '#' + x.id} · ${x.title || x.name || ''}`}))]);
  });
  const note = h('textarea', {id: 'revNote', placeholder: 'Ör. BUL-2026-0004 bulgusu, yeni KVKK yönetmeliği, süreçte onay adımı değişti'});
  const err = h('div', {class: 'notice bad hidden', role: 'alert'});
  Modal.open('Yeni revizyon: ' + d.code, h('div', {}, h('p', {class: 'intro', text: `Doküman taslağa döner; siz hazırlayan olursunuz. Rev. ${d.current_revision} onaylanacak yeni revizyon yayımlanana kadar yürürlükte kalır. Revizyon nedeni revizyon geçmişine yazılır.`}), err,
    h('label', {class: 'field', for: 'revReason'}, h('span', {}, 'Revizyon nedeni', h('span', {class: 'req', text: ' *'})), h('div', {class: 'control'}, sel)),
    refTypes.length ? h('div', {class: 'formgrid'}, h('label', {class: 'field', for: 'revRefType'}, h('span', {text: 'Neden kaydı türü (isteğe bağlı)'}), h('div', {class: 'control'}, refType)),
      h('label', {class: 'field', for: 'revRefId'}, h('span', {text: 'Kayıt'}), h('div', {class: 'control'}, refId))) : null,
    h('label', {class: 'field', for: 'revNote'}, h('span', {text: 'Açıklama (bulgu, mevzuat, talep)'}), h('div', {class: 'control'}, note))), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Revizyonu başlat', async () => {
      if (!sel.value) { err.textContent = 'Revizyon nedenini seçin'; err.classList.remove('hidden'); sel.focus(); throw new Error('Revizyon nedeni gerekli'); }
      if (refType.value && !refId.value) { err.textContent = 'Bağlanacak kaydı seçin veya kayıt türünü boşaltın'; err.classList.remove('hidden'); refId.focus(); throw new Error('Kayıt seçilmedi'); }
      const ref = refType.value ? {ref_type: refType.value, ref_id: Number(refId.value)} : {};
      await act({action: 'revise', reason: sel.value, note: note.value.trim(), ...ref}); Modal.close();
    })]);
}

function approveDialog(d, act) {
  const prior = d.attestation_prior || []; const ask = prior.length && d.attestation_renewal === 'ask';
  const box = h('input', {type: 'checkbox', id: 'apRenew', checked: true});
  Modal.open('Onayla ve yayımla: ' + d.code, h('div', {}, h('p', {class: 'intro', text: 'Yeni revizyon bugünden itibaren yürürlüğe girer; önceki revizyon geçmişte kalır.'}),
    ask ? h('label', {class: 'toggle', for: 'apRenew'}, box, h('span', {text: `Okundu beyanını yenile: önceki revizyon için "${prior[0].title}" kampanyası yürütüldü. Yeni revizyon için aynı kitleyle taslak kampanya açılır; Yönetici gözden geçirip başlatır.`})) : null,
    prior.length && d.attestation_renewal === 'auto' ? h('div', {class: 'notice', text: 'Önceki revizyona okundu beyanı istendiği için yeni revizyon için taslak kampanya kendiliğinden açılır.'}) : null), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Yayımla', async () => { await act({action: 'approve', ...(ask ? {renew_attestation: box.checked} : {})}); Modal.close(); })]);
}

function disposalDialog(d, act) {
  const decision = h('select', {id: 'dspDecision'}, h('option', {value: 'dispose', text: 'İmha'}), h('option', {value: 'extend', text: 'Saklama süresini uzat'}));
  const years = h('input', {type: 'number', id: 'dspYears', min: '1', max: '100', value: '1'});
  const note = h('textarea', {id: 'dspNote', placeholder: 'Ör. Saklama süresi doldu, yasal saklama yükümlülüğü yok / devam eden dava nedeniyle saklanmalı'});
  const yearsField = h('label', {class: 'field hidden', for: 'dspYears'}, h('span', {text: 'Uzatma (yıl)'}), h('div', {class: 'control'}, years));
  decision.addEventListener('change', () => yearsField.classList.toggle('hidden', decision.value !== 'extend'));
  Modal.open('İmha / süre uzatma öner: ' + d.code, h('div', {}, h('p', {class: 'intro', text: `Saklama süresi ${fmt.date(d.retain_until)} tarihinde doldu. Öneriyi başka bir Tedarikçi Yöneticisi veya Yönetici onaylar (dört göz). İmhada dosyalar artık açılmaz; kayıt ve geçmiş saklanır.`}),
    h('label', {class: 'field', for: 'dspDecision'}, h('span', {text: 'Öneri'}), h('div', {class: 'control'}, decision)), yearsField,
    h('label', {class: 'field', for: 'dspNote'}, h('span', {}, 'Gerekçe (en az 10 karakter)', h('span', {class: 'req', text: ' *'})), h('div', {class: 'control'}, note))), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Öner', async () => {
      await act({action: 'propose_disposal', decision: decision.value, note: note.value.trim(), ...(decision.value === 'extend' ? {years: Number(years.value)} : {})}); Modal.close();
    })]);
}

async function archiveDialog(d, act) {
  const docs = await list('documents').catch(() => []);
  const options = docs.filter(x => x.id !== d.id && ['published', 'active'].includes(x.status)).sort((a, b) => a.code.localeCompare(b.code, TR));
  const sel = h('select', {id: 'arcNext'}, h('option', {value: '', text: '— Yok —'}), options.map(x => h('option', {value: x.id, text: `${x.code} · ${x.title}`})));
  const note = h('textarea', {id: 'arcNote', placeholder: 'Ör. Olay ve problem prosedürleri ayrıldı; yerine PR-OLY-002 geçti'});
  const kids = d.descendants.filter(x => x.parent_id === d.id && !DOC.ended.has(x.status));
  Modal.open('Arşivle: ' + d.code, h('div', {}, h('p', {class: 'intro', text: 'Doküman yürürlükten kalkar ve arşive geçer: içeriği, revizyon geçmişi ve dosyaları saklanır, değiştirilemez ve yeniden yayımlanmaz. Saklama bitişi dokümanın saklama süresinden veya arşiv politikasından hesaplanır.'}),
    kids.length ? h('div', {class: 'notice warn', text: `${kids.length} alt doküman bu dokümana bağlı (${kids.map(k => k.code).join(', ')}). Arşivden sonra bu dokümanlara yeni üst doküman seçin.`}) : null,
    h('label', {class: 'field', for: 'arcNote'}, h('span', {}, 'Arşivleme gerekçesi', h('span', {class: 'req', text: ' *'})), h('div', {class: 'control'}, note)),
    h('label', {class: 'field', for: 'arcNext'}, h('span', {text: 'Yerine geçen doküman (isteğe bağlı)'}), h('div', {class: 'control'}, sel))), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Arşivle', async () => {
      if (!note.value.trim()) { note.focus(); throw new Error('Arşivleme gerekçesi gerekli'); }
      await act({action: 'archive', note: note.value.trim(), superseded_by: sel.value ? Number(sel.value) : null}); Modal.close();
    }, 'danger')]);
}

/** Süreç kartındaki doküman ağacı: süreç tanımı → prosedür → talimat → form; arşivdekiler sayı olarak. */
function processDocTree(docs) {
  const live = docs.filter(docLive); const ended = docs.length - live.length;
  if (!live.length) return h('div', {class: 'muted small', text: ended ? `Yürürlükte doküman yok (${ended} arşivde)` : 'Doküman yok'});
  const ids = new Set(live.map(d => d.id)); const out = [];
  const walk = (d, depth) => { out.push(docTreeRow(d, depth)); live.filter(x => x.parent_id === d.id).sort((a, b) => TYPE_RANK(a.category) - TYPE_RANK(b.category) || a.code.localeCompare(b.code, TR)).forEach(x => walk(x, depth + 1)); };
  live.filter(d => !d.parent_id || !ids.has(d.parent_id)).sort((a, b) => TYPE_RANK(a.category) - TYPE_RANK(b.category) || a.code.localeCompare(b.code, TR)).forEach(d => walk(d, 0));
  return h('div', {}, h('div', {class: 'doc-tree'}, out), ended ? h('div', {class: 'muted small', text: `${ended} doküman arşivde (Doküman Kütüphanesi → Arşiv)`}) : null);
}
