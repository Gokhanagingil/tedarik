'use strict';
/* Kontrol görevleri (K-038): kontrol sahibinin dönemsel icrası. Ekran (Uyum → Kontrol Görevleri), görev çekmecesi, icra
   penceresi, onay / iade, devretme, iptal, olaya bağlı görev başlatma ve Yönetici için görev üretimini açma.
   Denetçinin testi ayrıdır (kontrol çekmecesi → Test sonuçları). app.js ve pages.js yardımcılarını kullanır; satır içi stil yok. */

const KG = {
  views: [['mine', 'Bana atanan'], ['review', 'Onayımı bekleyen'], ['open', 'Açık'], ['overdue', 'Geciken'], ['done', 'Sonuçlanan'], ['all', 'Tümü']],
  reviewDays: 5,
  tone: {open: 'warn', submitted: 'purple', returned: 'bad', completed: 'good', cancelled: 'neutral'},
  resultTone: {effective: 'good', exceptions: 'warn', not_performed: 'bad', not_applicable: 'neutral'},
  results: [
    ['effective', 'Kontrol yapıldı, istisna yok', 'Kontrol adımları uygulandı; beklenen sonuç sağlandı.'],
    ['exceptions', 'İstisna bulundu', 'Kontrol yapıldı ama bazı kayıtlar beklenen sonucu karşılamadı. Ne bulunduğunu ve nasıl giderildiğini yazın.'],
    ['not_performed', 'Kontrol yapılamadı', 'Bu dönem kontrol uygulanamadı (ör. sistem erişimi yok). Nedeni yazılır ve bulgu açılır.'],
    ['not_applicable', 'Dönemde işlem yok', 'Kontrol edilecek işlem oluşmadı (ör. bu ay ayrılan personel yok).']],
};
const kgMe = p => !!p && (p === S.me.username || p === S.me.display_name);
const kgStatus = t => pill(META.option('control_tasks', 'status', t.status), KG.tone[t.status] || 'neutral');
const kgResult = r => r ? pill(META.option('control_tasks', 'result', r), KG.resultTone[r] || 'neutral') : null;
const kgPeriod = t => t.trigger === 'event' ? 'Olay: ' + (t.trigger_note || '') : t.period_start ? `${fmt.date(t.period_start)} – ${fmt.date(t.period_end)}` : '—';
function kgDue(t) {
  const open = ['open', 'returned'].includes(t.status);       // onay bekleyen icra gecikme sayılmaz (K-038)
  return h('span', {class: open && late(t.due_date) ? 'late' : ''}, fmt.date(t.due_date), open ? h('span', {class: 'cell-sub', text: dueText(t.due_date)}) : null);
}

// ------------------------------------------------------------------ ekran
PAGES['control-tasks'] = async function controlTasksPage(parts, params) {
  let view = KG.views.some(v => v[0] === params.get('view')) ? params.get('view') : 'mine';
  let first = await api('control_tasks/board?view=' + view);
  if (!params.get('view') && !first.summary.mine) {               // atanmış görev yoksa onay bekleyen ya da açık görevler
    view = first.summary.review ? 'review' : 'open';
    first = await api('control_tasks/board?view=' + view);
  }
  const s = first.summary; KG.reviewDays = s.review_days ?? KG.reviewDays; KG.eventRule = first.event_requires_trigger !== false;
  setPage('Kontrol Görevleri', 'Kontrol sahiplerinin dönemsel icrası: görev kontrolün sıklığına göre açılır, sahip veya uygulayıcı kontrolü yapar ve sonucunu kaydeder; uygulayıcının icrasını kontrol sahibi onaylar. Denetçinin bağımsız testi ayrıdır (kontrol → Test sonuçları).', [
    btn('Olaya bağlı görev başlat', () => startTaskDialog(null, render), 'secondary'),
    first.can_generate ? btn('Görevleri şimdi üret', async () => { const r = await api('control_tasks/generate', {method: 'POST', body: {}}); toast(r.created ? `${r.created} görev açıldı` : 'Açılacak yeni dönem görevi yok'); render(); }, 'ghost') : null],
    [['Uyum', 'compliance']]);
  const strip = statStrip([['Bana atanan', fmt.num(s.mine, 0), s.mine ? 'warn' : ''], ['Onayımı bekleyen', fmt.num(s.review, 0), s.review ? 'warn' : ''],
    ['Geciken', fmt.num(s.overdue, 0), s.overdue ? 'bad' : 'good'],
    ['Zamanında icra (12 ay)', s.on_time_pct === null ? '—' : '%' + fmt.num(s.on_time_pct), s.on_time_pct === null ? '' : s.on_time_pct >= 90 ? 'good' : s.on_time_pct >= 70 ? 'warn' : 'bad'],
    ['İstisnalı / yapılamayan (12 ay)', fmt.num(s.exceptions, 0), s.exceptions ? 'warn' : ''],
    ['İptal edilen (12 ay)', fmt.num(s.cancelled || 0, 0) + (s.cancelled_late ? ` · ${fmt.num(s.cancelled_late, 0)} son tarihten sonra` : ''), s.cancelled_late ? 'warn' : ''],
    ['Görev üreten kontrol: ' + `${fmt.num(s.scheduled, 0)} dönemsel, ${fmt.num(s.event, 0)} olaya bağlı`, fmt.num((s.scheduled || 0) + (s.event || 0), 0)]]);
  const host = h('div');
  let current = first;
  const filter = h('input', {type: 'search', class: 'searchbar', placeholder: 'Görev, kontrol veya kişi ara', 'aria-label': 'Görevlerde ara'});
  const draw = () => {
    const q = filter.value.trim().toLocaleLowerCase(TR);
    const items = current.items.filter(t => !q || [t.code, t.title, t.control_code, t.control_name, t.assignee, t.assignee_name].some(x => String(x || '').toLocaleLowerCase(TR).includes(q)));
    fillEl(host, items.length ? kgTable(items) : empty(
      {mine: 'Size atanmış açık görev yok', review: 'Onayınızı bekleyen icra yok', overdue: 'Geciken görev yok', open: 'Açık görev yok'}[current.view] || 'Görev yok',
      current.view === 'mine' ? 'Sahibi veya uygulayıcısı olduğunuz kontrollerin dönem görevleri burada görünür.' : ''));
  };
  filter.addEventListener('input', debounce(draw, 150));
  const tabsNode = tabs(KG.views.map(([key, label]) => ({key, label, count: key === 'mine' ? s.mine : key === 'review' ? s.review : key === 'overdue' ? s.overdue : undefined,
    render: async () => {
      if (key !== current.view) current = await api('control_tasks/board?view=' + key);
      draw();
      return h('div', {}, h('div', {class: 'toolbar'}, filter), host);
    }})), view, key => { history.replaceState(null, '', '#/control-tasks?view=' + key); });
  content(strip, kgSetup(first), h('div', {class: 'panel'}, tabsNode));
  if (params.get('task')) openTask(Number(params.get('task')));
};

/** compact: kontrol çekmecesinde (tek kontrol) kontrol sütunu ve uzun başlık gösterilmez. */
function kgTable(items, compact = false) {
  const heads = compact ? ['Görev', 'Dönem / olay', 'Son tarih', 'Durum'] : ['Görev', 'Kontrol', 'Dönem / olay', 'Son tarih', 'Atanan', 'Durum'];
  return h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, heads.map(t => h('th', {text: t})))),
    h('tbody', {}, items.map(t => {
      const tr = h('tr', {class: 'clickable', tabindex: '0'}, h('td', {class: 'cell-primary'}, t.code, h('span', {class: 'cell-sub', text: compact ? (t.assignee_name || personName(t.assignee)) : t.title})),
        compact ? null : h('td', {}, t.control_code, h('span', {class: 'cell-sub', text: t.control_name})),
        h('td', {class: 'small', text: compact && t.trigger !== 'event' ? (t.title.split(' — ').pop() || kgPeriod(t)) : kgPeriod(t)}), h('td', {}, kgDue(t)),
        compact ? null : h('td', {text: t.assignee_name || personName(t.assignee)}), h('td', {}, h('div', {class: 'chips'}, kgStatus(t), t.status === 'returned' ? null : kgResult(t.result),
          t.overdue ? pill('Gecikti', 'bad') : t.late ? pill('Geç icra', 'warn') : null,
          t.waiting_days > 0 ? pill(`${t.waiting_days} gündür onayda`, t.waiting_days > KG.reviewDays ? 'warn' : 'neutral') : null)));
      const go = () => openTask(t.id);
      tr.addEventListener('click', go); tr.addEventListener('keydown', e => { if (e.key === 'Enter') go(); });
      return tr;
    }))));
}

/** Görev üretimi kapalı manuel dönemsel kontroller: Yönetici seçip açar; diğer roller bilgilendirilir. */
function kgSetup(board) {
  const eligible = board.eligible || [];
  if (!eligible.length) return null;
  if (!board.can_generate) return h('div', {class: 'notice', text: `${eligible.length} manuel dönemsel kontrolde görev üretimi kapalı; bu kontrollerin icrası kayda geçmiyor. Yönetici bu ekrandan açabilir.`});
  const box = checklist(eligible, eligible.filter(k => k.owner || k.performer).map(k => k.id),
    {label: k => `${k.code} · ${k.name} — ${META.option('controls', 'frequency', k.frequency)} · ${k.performer || k.owner || 'sahibi yok'}`});
  const start = h('input', {type: 'date', id: 'kgStart', value: today()});
  const grace = h('input', {type: 'number', id: 'kgGrace', min: 0, max: 90, value: 5});
  const node = h('details', {class: 'panel kg-setup'}, h('summary', {}, h('strong', {text: `Görev üretimi kapalı ${eligible.length} manuel dönemsel kontrol`}),
    h('span', {class: 'muted small', text: ' — açınca her dönemin başında kontrol sahibine (veya uygulayıcıya) görev açılır'})),
    h('div', {class: 'formgrid'},
      h('label', {class: 'field', for: 'kgStart'}, 'Görevlerin başlangıç tarihi', h('div', {class: 'control'}, start)),
      h('label', {class: 'field', for: 'kgGrace'}, 'Ek süre (dönem sonundan sonra, gün)', h('div', {class: 'control'}, grace))),
    h('p', {class: 'small muted', text: 'Geçmiş dönemler için görev açılmaz; ilk görev içinde bulunulan dönem içindir. Sahibi olmayan kontroller atlanır.'}),
    box.node, h('div', {class: 'toolbar'}, btn('Seçilenler için görev üretimini aç', async () => {
      const ids = box.value(); if (!ids.length) throw new Error('En az bir kontrol seçin');
      const r = await api('control_tasks/enable', {method: 'POST', body: {control_ids: ids, task_start: start.value, task_due_days: Number(grace.value || 0)}});
      toast(`${r.enabled.length} kontrolde açıldı, ${r.created} görev oluşturuldu` + (r.skipped.length ? `; ${r.skipped.length} atlandı` : '')); invalidate('controls'); render();
    })));
  return node;
}

// ------------------------------------------------------------------ görev çekmecesi
function kgSteps(t) {
  const steps = t.reviewer || t.four_eyes ? ['open', 'submitted', 'completed'] : ['open', 'completed'];
  const at = t.status === 'returned' ? 0 : t.status === 'cancelled' ? -1 : steps.indexOf(t.status);
  return h('div', {class: 'steps'}, steps.map((st, i) => h('span', {class: 'step' + (i === at ? ' on' : i < at || (t.status === 'completed' && i === at) ? ' done' : '')},
    h('b', {text: i < at || t.status === 'completed' ? '✓' : String(i + 1)}), META.option('control_tasks', 'status', st))));
}
async function openTask(id) {
  let t; try { t = await api(`control_tasks/${id}/context`); } catch (e) { toast(e.message, false); return; }
  const reload = () => { openTask(id); if (Router.parse().parts[0] === 'control-tasks') PAGES['control-tasks'](Router.parse().parts, Router.parse().params).catch(() => {}); };
  const k = t.control || {};
  const body = h('div', {}, kgSteps(t),
    t.overdue ? h('div', {class: 'notice bad', text: `Son tarih geçti (${dueText(t.due_date)}).`}) : null,
    t.status === 'submitted' ? h('div', {class: 'notice' + (t.waiting_days > t.review_days ? ' warn' : ''),
      text: `İcra ${fmt.date(t.submitted_at || t.performed_at)} tarihinde ${t.late ? 'son tarihten sonra' : 'zamanında'} gönderildi; ${t.waiting_days ? t.waiting_days + ' gündür ' : ''}${t.approver ? (t.approver_name || t.approver) + ' onayını' : 'Yönetici onayını'} bekliyor` +
        (t.waiting_days > t.review_days ? ` (onay süresi ${t.review_days} gün).` : '.')}) : null,
    t.status === 'returned' ? h('div', {class: 'notice warn', text: 'İade edildi: ' + (t.status_note || '')}) : null,
    t.status === 'cancelled' ? h('div', {class: 'notice', text: 'İptal edildi: ' + (t.status_note || '')}) : null,
    section('Yapılacak', kv([['Kontrol', h('a', {href: '#/r/controls/' + k.id, text: `${k.code} · ${k.name}`})],
      ['Kontrol adımları', k.method ? h('div', {class: 'clause-text', text: k.method}) : null], ['Beklenen sonuç', k.expected_result],
      t.trigger === 'event' ? ['Olay', t.trigger_note] : ['Dönem', kgPeriod(t)], k.task_condition ? ['Başlatma koşulu', k.task_condition] : null,
      ['Son tarih', kgDue(t)], ['Atanan', t.assignee_name || t.assignee], ['Onaylayacak', t.approver_name || t.reviewer_name || t.reviewer || (t.four_eyes ? 'Yönetici (kritik kontrolde dört göz; ikinci kişi tanımlı değil)' : 'Gerekmiyor (icrayı kontrol sahibi yapıyor)')]])),
    t.performed_at ? section('İcra kaydı', kv([['Sonuç', kgResult(t.result)], ['İncelenen / istisna', t.population === null && t.exceptions === null ? null : `${t.population ?? '—'} / ${t.exceptions ?? 0}`],
      ['Not', t.notes ? h('div', {class: 'clause-text', text: t.notes}) : null], ['İcra eden', t.performed_by_name || t.performed_by], ['İcra tarihi (beyan)', fmt.date(t.performed_at)],
      ['Sisteme kayıt', t.submitted_at ? fmt.datetime(t.submitted_at) + (t.late ? ' · son tarihten sonra' : '') : null],
      ['Kanıtlar', t.evidence.length ? h('div', {class: 'chips'}, t.evidence.map(e => h('button', {type: 'button', class: 'chip link', text: e.code, title: e.title, onclick: () => openRecord('evidence', e.id)}))) : null],
      ['Bulgu', t.finding ? h('a', {href: '#/r/findings/' + t.finding.id, text: t.finding.code}) : t.raise_finding && t.status === 'submitted' ? 'Onaylanınca açılacak' : null]])) : null,
    t.reviewed_at && t.reviewed_by !== t.performed_by ? section((t.status === 'returned' ? 'İade' : 'Onay') + (t.review_on_behalf ? ' (Yönetici, vekâleten)' : ''), kv([[t.status === 'returned' ? 'İade eden' : 'Onaylayan', t.reviewed_by_name || t.reviewed_by], ['Zaman', fmt.datetime(t.reviewed_at)], [t.review_on_behalf ? 'Vekâlet gerekçesi' : 'Not', t.review_note]])) : null,
    (t.reopenings || []).length ? section('Yeniden açma geçmişi', h('ul', {class: 'mini'}, t.reopenings.map(r => h('li', {},
      h('strong', {text: `${fmt.datetime(r.reopened_at)} · ${r.reopened_by_name || r.reopened_by}`}), h('span', {class: 'cell-sub', text: 'Gerekçe: ' + r.reason}),
      r.previous ? h('div', {class: 'chips'}, kgResult(r.previous.result), h('span', {class: 'chip', text: 'İcra ' + fmt.date(r.previous.performed_at)}),
        r.previous.reviewed_by ? h('span', {class: 'chip', text: 'Onaylayan ' + (r.previous.reviewed_by_name || r.previous.reviewed_by)}) : null) : null)))) : null,
    t.previous.length ? section('Önceki icralar', h('ul', {class: 'mini'}, t.previous.map(p => h('li', {class: 'link', onclick: () => openTask(p.id)},
      h('strong', {text: `${p.code} · ${p.title}`}), h('div', {class: 'chips'}, kgResult(p.result), h('span', {class: 'chip', text: fmt.date(p.performed_at)})))))) : null,
    t.history.length ? section('İşlem geçmişi', h('ul', {class: 'mini'}, t.history.map(x => h('li', {}, h('strong', {text: `${fmt.datetime(x.occurred_at)} · ${x.actor_name || x.actor}`}),
      h('span', {class: 'cell-sub', text: {PERFORM: 'İcra kaydı', REVIEW: 'Onay / iade', ASSIGN: /değişti/.test(x.description || '') ? 'Kontrol sahibi / uygulayıcısı değişti, yeniden atandı' : 'Devredildi', CANCEL: 'İptal', CREATE: 'Görev başlatıldı', REOPEN: 'Yeniden açıldı'}[x.method] || x.method}))))) : null);
  Drawer.open(`${t.code} · ${t.title}`, body, [
    t.can_perform ? btn(t.status === 'returned' ? 'Yeniden icra et' : 'İcra et ve sonucu kaydet', () => performDialog(t, reload)) : null,
    t.can_review && !t.review_on_behalf_needed ? btn('Onayla', async () => { const r = await api(`control_tasks/${id}/review`, {method: 'POST', body: {decision: 'approve'}}); toast(r.finding_created ? 'Onaylandı; bulgu açıldı' : 'Onaylandı'); invalidate('findings'); reload(); }) : null,
    t.can_review && t.review_on_behalf_needed ? btn('Vekâleten onayla', () => transition('Vekâleten onay: ' + t.code, `Onay ${t.approver_name || t.approver} kişisine ait. Yönetici olarak onun yerine onaylıyorsunuz; gerekçe kayda "vekâleten onay" olarak yazılır.`, 'Vekâlet gerekçesi', 'Onayla',
      note => api(`control_tasks/${id}/review`, {method: 'POST', body: {decision: 'approve', note}}).then(r => { toast(r.finding_created ? 'Onaylandı; bulgu açıldı' : 'Onaylandı'); invalidate('findings'); reload(); }))) : null,
    t.can_review ? btn('İade et', () => transition('İcrayı iade et: ' + t.code, 'Neyin eksik veya hatalı olduğunu yazın; görev uygulayıcıya geri döner.', 'İade gerekçesi', 'İade et',
      note => api(`control_tasks/${id}/review`, {method: 'POST', body: {decision: 'return', note}}).then(reload)), 'secondary') : null,
    t.can_manage && ['open', 'returned'].includes(t.status) ? btn('Devret', () => assignDialog(t, reload), 'secondary') : null,
    t.can_reopen ? btn('Yeniden aç', () => reopenDialog(t, reload), 'secondary') : null,
    t.can_manage ? btn('İptal et', () => transition('Görevi iptal et: ' + t.code, 'Örneğin kontrol bu dönem kapsam dışıysa. Gerekçe görev geçmişine yazılır.', 'Gerekçe', 'İptal et',
      note => api(`control_tasks/${id}/cancel`, {method: 'POST', body: {note}}).then(reload)), 'ghost') : null,
    t.status === 'submitted' && !t.can_review && kgMe(t.performed_by) ? h('span', {class: 'muted small', text: t.approver ? 'Kontrol sahibinin onayı bekleniyor' : 'Yönetici onayı bekleniyor'}) : null], 'Kontrol görevi');
}
DETAILS.control_tasks = id => openTask(id);

/** KNT-AN-16 (K-067): Yönetici tamamlanmış görevi gerekçeyle yeniden açar; ilk icra geçmişte dondurulmuş kalır. */
function reopenDialog(t, done) {
  const reason = h('textarea', {id: 'kgReopen', placeholder: 'Ör. Onaylanan icrada yanlış dönemin listesi kullanılmış; doğru listeyle yeniden yapılmalı.'});
  const due = h('input', {type: 'date', id: 'kgReopenDue', value: today(5), min: today()});
  Modal.open('Görevi yeniden aç: ' + t.code, h('div', {},
    h('p', {class: 'intro', text: 'Tamamlanmış icra hatalıysa görev uygulayıcıya "iade edildi" olarak geri döner. Önceki icra (sonuç, not, kanıt, onaylayan) yeniden açma geçmişinde değiştirilemez olarak saklanır; açılmış bulgu yeniden açılmaz.'}),
    h('label', {class: 'field', for: 'kgReopen'}, h('span', {}, 'Gerekçe', h('span', {class: 'req', text: ' *'})), h('div', {class: 'control'}, reason)),
    h('label', {class: 'field', for: 'kgReopenDue'}, 'Yeni son tarih', h('div', {class: 'control'}, due))), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Yeniden aç', async () => {
      if (reason.value.trim().length < 10) { reason.focus(); throw new Error('Gerekçeyi en az 10 karakterle yazın'); }
      await api(`control_tasks/${t.id}/reopen`, {method: 'POST', body: {reason: reason.value.trim(), due_date: due.value || null}});
      Modal.close(); toast('Görev yeniden açıldı; uygulayıcıya bildirildi'); done();
    })]);
}

// ------------------------------------------------------------------ icra penceresi
async function performDialog(t, done) {
  const willComplete = (kgMe(t.control_owner) || !t.reviewer) && !t.four_eyes;
  let result = t.result || 'effective';
  const notes = h('textarea', {id: 'kgNotes', value: t.notes || ''});
  const population = h('input', {type: 'number', id: 'kgPop', min: 0, value: t.population ?? ''});
  const exceptions = h('input', {type: 'number', id: 'kgExc', min: 0, value: t.exceptions ?? ''});
  const when = h('input', {type: 'date', id: 'kgWhen', value: today(), max: today()});
  const finding = h('input', {type: 'checkbox', id: 'kgFinding', checked: !!t.raise_finding});
  const severity = h('select', {id: 'kgSev'}, h('option', {value: '', text: 'Kontrol kritikliğine göre'}), ['low', 'medium', 'high', 'critical'].map(v => h('option', {value: v, text: META.option('findings', 'severity', v)})));
  const file = h('input', {type: 'file', id: 'kgFile'});
  const evidence = (t.candidates || []).map(e => h('label', {}, h('input', {type: 'checkbox', value: e.id, checked: t.evidence.some(x => x.id === e.id)}), h('span', {}, h('b', {text: e.code}), ' ', e.title)));
  const findingBox = h('div', {class: 'formgrid wide'}, h('label', {class: 'toggle', for: 'kgFinding'}, finding, h('span', {text: 'Bulgu açılsın (düzeltici faaliyet gerekiyorsa)'})),
    h('label', {class: 'field', for: 'kgSev'}, 'Bulgu önemi', h('div', {class: 'control'}, severity)));
  const forced = h('div', {class: 'notice warn wide', text: 'Kontrol yapılamadığı için görev tamamlanınca bulgu kendiliğinden açılır.'});
  const options = h('div', {class: 'choices kg-results wide', role: 'radiogroup', 'aria-label': 'İcra sonucu'}, KG.results.map(([value, label, help]) => {
    const radio = h('input', {type: 'radio', name: 'kgResult', value, checked: value === result});
    const el = h('label', {class: value === result ? 'on' : ''}, radio, h('span', {}, h('strong', {text: label}), h('span', {class: 'cell-sub', text: help})));
    radio.addEventListener('change', () => { result = value; options.querySelectorAll('label').forEach(l => l.classList.toggle('on', l === el)); sync(); });
    return el;
  }));
  const sync = () => {
    findingBox.classList.toggle('hidden', result !== 'exceptions'); forced.classList.toggle('hidden', result !== 'not_performed');
    notes.placeholder = {effective: 'Ne kontrol edildi? (ör. 42 kullanıcı hesabı listeden karşılaştırıldı)', exceptions: 'Hangi kayıtlar beklenen sonucu karşılamadı, ne yapıldı?',
      not_performed: 'Kontrol neden yapılamadı, ne zaman yapılacak?', not_applicable: 'Neden işlem oluşmadı? (ör. bu ay ayrılan personel yok)'}[result];
  };
  sync();
  const k = t.control || {};
  Modal.open('İcra kaydı: ' + t.code, h('div', {class: 'formgrid'},
    h('div', {class: 'notice wide'}, h('strong', {text: `${k.code} · ${k.name}`}), k.method ? h('div', {class: 'small', text: 'Yapılacak: ' + k.method}) : null,
      k.expected_result ? h('div', {class: 'small', text: 'Beklenen: ' + k.expected_result}) : null, h('div', {class: 'small muted', text: kgPeriod(t) + ' · son tarih ' + fmt.date(t.due_date)})),
    h('div', {class: 'field wide'}, h('span', {}, 'Sonuç', h('span', {class: 'req', text: ' *'})), options),
    h('label', {class: 'field', for: 'kgWhen'}, 'İcra tarihi', h('div', {class: 'control'}, when)),
    h('label', {class: 'field', for: 'kgPop'}, 'İncelenen kayıt / işlem sayısı', h('div', {class: 'control'}, population)),
    h('label', {class: 'field', for: 'kgExc'}, 'İstisna sayısı', h('div', {class: 'control'}, exceptions)),
    h('label', {class: 'field wide', for: 'kgNotes'}, 'İcra notu', h('div', {class: 'control'}, notes)), findingBox, forced,
    evidence.length ? h('div', {class: 'field wide'}, 'Kontrolün güncel kanıtlarından bağla', h('div', {class: 'choices'}, evidence)) : null,
    h('label', {class: 'field wide', for: 'kgFile'}, 'Yeni kanıt dosyası (ekran görüntüsü, rapor, liste; isteğe bağlı)', h('div', {class: 'control'}, file)),
    h('p', {class: 'small muted wide', text: willComplete ? 'Kontrol sahibi olarak kaydettiğiniz icra doğrudan tamamlanır.' : t.four_eyes && (kgMe(t.control_owner) || !t.reviewer) ? 'Kontrolün kritikliği nedeniyle icra ikinci kişinin onayına gider (dört göz); onaylayıcı tanımlı değilse Yönetici onaylar.' : `Kayıt kontrol sahibinin (${t.reviewer}) onayına gider; sahip onaylar veya iade eder.`})), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn(willComplete ? 'Kaydet ve tamamla' : 'Kaydet ve onaya gönder', async () => {
      if ((t.note_required || ['exceptions', 'not_performed', 'not_applicable']).includes(result) && !notes.value.trim()) {
        notes.focus();
        throw new Error({exceptions: 'İstisnaları açıklayın', not_performed: 'Kontrolün neden yapılamadığını açıklayın',
          not_applicable: 'Dönemde neden işlem olmadığını kısaca yazın (ör. bu ay ayrılan personel yok)'}[result] || 'İcra notunu yazın');
      }
      const body = {result, notes: notes.value.trim() || null, performed_on: when.value || today(),
        evidence_ids: evidence.map(l => l.querySelector('input')).filter(i => i.checked).map(i => Number(i.value))};
      if (population.value !== '') body.population = Number(population.value);
      if (exceptions.value !== '') body.exceptions = Number(exceptions.value);
      if (result === 'exceptions' && finding.checked) { body.raise_finding = true; if (severity.value) body.finding_severity = severity.value; }
      if (file.files[0]) { body.file_name = file.files[0].name; body.content_base64 = await fileToBase64(file.files[0]); }
      const r = await api(`control_tasks/${t.id}/perform`, {method: 'POST', body});
      Modal.close(); invalidate('findings', 'evidence');
      toast(r.status === 'submitted' ? 'İcra kaydedildi; kontrol sahibinin onayına gönderildi' : r.finding_created ? 'İcra tamamlandı; bulgu açıldı' : 'İcra tamamlandı');
      done();
    })], true);
}

async function assignDialog(t, done) {
  const people = await api('directory').catch(() => []);
  const who = h('select', {id: 'kgWho'}, h('option', {value: '', text: '— Kişi seçin —'}), people.filter(p => p.username !== t.assignee)
    .map(p => h('option', {value: p.username, text: p.display_name || p.username})));
  const note = h('textarea', {id: 'kgAssignNote', placeholder: 'Ör. Kasım ayında izindeyim; kontrolü Mehmet Bey yapacak.'});
  Modal.open('Görevi devret: ' + t.code, h('div', {},
    h('p', {class: 'intro', text: 'Görev seçilen kişiye geçer ve kişiye bildirim gider. Kişi kontrol sahibi değilse icra kaydı sahibin onayına gelir. Görev yalnızca kontrol görevi yazabilen etkin bir kullanıcıya devredilir (Politika Parametreleri → control_task.person_roles).'}),
    h('label', {class: 'field', for: 'kgWho'}, h('span', {}, 'Devredilecek kişi', h('span', {class: 'req', text: ' *'})), h('div', {class: 'control'}, who)),
    h('label', {class: 'field', for: 'kgAssignNote'}, 'Not', h('div', {class: 'control'}, note))), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Devret', async () => {
      if (!who.value) { who.focus(); throw new Error('Kişi seçin'); }
      await api(`control_tasks/${t.id}/assign`, {method: 'POST', body: {assignee: who.value, note: note.value.trim() || null}});
      Modal.close(); toast('Görev devredildi'); done();
    })]);
}

/** Olaya bağlı görev: kontrol verilmezse sahibi / uygulayıcısı olunan manuel kontrollerden seçilir. */
async function startTaskDialog(control, done) {
  let choices = [];
  if (!control) {
    choices = (await list('controls', true).catch(() => [])).filter(k => k.active && k.execution_mode === 'manual' &&
      (S.me.role === 'ADMIN' || kgMe(k.owner) || kgMe(k.performer)) && (KG.eventRule === false || ['event', 'schedule'].includes(k.task_trigger)));
    if (!choices.length) { toast('Sahibi veya uygulayıcısı olduğunuz, görev üretimi açık (olaya bağlı veya dönemsel) aktif manuel kontrol yok', false); return; }
    choices.sort((a, b) => (b.task_trigger === 'event') - (a.task_trigger === 'event') || a.code.localeCompare(b.code, TR));
  }
  const pick = control ? null : h('select', {id: 'kgControl'}, choices.map(k => h('option', {value: k.id, text: `${k.code} · ${k.name}${k.task_trigger === 'event' ? ' (olaya bağlı)' : ''}`})));
  const hint = h('div', {class: 'small muted'});
  const showHint = () => { const k = control || choices.find(x => String(x.id) === pick.value); hint.textContent = k && k.task_condition ? 'Başlatma koşulu: ' + k.task_condition : ''; };
  const note = h('textarea', {id: 'kgEvent', placeholder: 'Ör. Yeni personel girişi: PRS-1042 · Üretim değişikliği CHG0031245 · Tedarikçi değişikliği'});
  const due = h('input', {type: 'date', id: 'kgDue', value: today(5), min: today()});
  if (pick) pick.addEventListener('change', showHint);
  showHint();
  Modal.open('Olaya bağlı kontrol görevi', h('div', {},
    h('p', {class: 'intro', text: 'İhtiyaca göre yapılan kontroller (ör. her yeni personel girişinde erişim onayı) için olay olduğunda görev başlatın. Görev kontrolün uygulayıcısına (yoksa sahibine) açılır.'}),
    pick ? h('label', {class: 'field', for: 'kgControl'}, 'Kontrol', h('div', {class: 'control'}, pick)) : h('div', {class: 'notice', text: `${control.code} · ${control.name}`}), hint,
    h('label', {class: 'field', for: 'kgEvent'}, h('span', {}, 'Olay', h('span', {class: 'req', text: ' *'})), h('div', {class: 'control'}, note)),
    h('label', {class: 'field', for: 'kgDue'}, 'Son tarih', h('div', {class: 'control'}, due))), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Görevi başlat', async () => {
      if (!note.value.trim()) { note.focus(); throw new Error('Görevi başlatan olayı yazın'); }
      const id = control ? control.id : Number(pick.value);
      const t = await api(`controls/${id}/tasks`, {method: 'POST', body: {trigger_note: note.value.trim(), due_date: due.value}});
      Modal.close(); toast(`${t.code} açıldı; ${t.assignee_name || t.assignee} kişisine atandı`); if (done) done();
    })]);
}

/** Kontrol çekmecesindeki "İcra" sekmesi. */
function controlTasksTab(c, reload) {
  const st = c.task_stats || {}; const tasks = c.tasks || [];
  const canStart = c.event_task_allowed !== false && c.active && c.execution_mode === 'manual' && (S.me.role === 'ADMIN' || kgMe(c.owner) || kgMe(c.performer)) && !S.me.external;
  const trigger = c.task_trigger || 'none';
  return h('div', {},
    statStrip([['Zamanında icra (12 ay)', st.on_time_pct === null || st.on_time_pct === undefined ? '—' : '%' + fmt.num(st.on_time_pct), st.on_time_pct >= 90 ? 'good' : st.on_time_pct >= 70 ? 'warn' : st.on_time_pct === null || st.on_time_pct === undefined ? '' : 'bad'],
      ['Tamamlanan', fmt.num(st.completed || 0, 0)], ['İstisnalı / yapılamayan', fmt.num(st.exceptions || 0, 0), st.exceptions ? 'warn' : ''], ['Geciken', fmt.num(st.overdue || 0, 0), st.overdue ? 'bad' : '']]),
    section('Görev ayarları', kv([['Görev üretimi', display('controls', 'task_trigger', trigger)], ['Uygulayıcı', c.performer || (c.owner ? c.owner + ' (kontrol sahibi)' : null)],
      trigger === 'schedule' ? ['Dönem', META.option('controls', 'frequency', c.frequency) + (c.task_start ? ` · ${fmt.date(c.task_start)} itibarıyla` : '')] : null,
      trigger === 'schedule' ? ['Ek süre', `${c.task_due_days || 0} gün (dönem sonundan sonra)`] : null, ['Başlatma koşulu', c.task_condition]])),
    trigger === 'none' && c.execution_mode === 'manual' ? h('div', {class: 'notice', text: 'Bu kontrolde görev üretimi kapalı: sahibin icrası kayda geçmiyor ve olaya bağlı görev başlatılamaz. ' +
      (META.def('controls').can_write ? '"Düzenle" ile Görev üretimi alanını "Sıklığa göre dönemsel" veya "Olaya bağlı" yapın.' : 'Yönetici açabilir.')}) : null,
    c.execution_mode === 'automatic' ? h('div', {class: 'notice', text: 'Otomatik kontrol görev üretmez; sonucu sistem veya MCP kaydeder.'}) : null,
    tasks.length ? kgTable(tasks.map(t => ({...t, control_code: c.code, control_name: c.name})), true) : empty('İcra kaydı yok', trigger === 'schedule' ? 'Dönem görevi açıldığında burada görünür.' : ''),
    canStart ? h('p', {}, btn('Olaya bağlı görev başlat', () => startTaskDialog(c, reload), 'secondary small')) : null);
}
