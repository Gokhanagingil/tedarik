'use strict';
/* Risk, olay ve süreklilik ekranları (K-027): nicel risk (TL), kayıp olayları, KVKK ihlali (72 saat), öz değerlendirme
   (RCSA), erişim gözden geçirme, kriz odası ve üst uyarı bandı, DÖF → ServiceNow. Satır içi stil yok (CSP). */

const TL = v => v === null || v === undefined ? '—' : new Intl.NumberFormat(TR, {style: 'currency', currency: 'TRY', maximumFractionDigits: 0}).format(Number(v));
const TL_SHORT = v => { const n = Number(v || 0); return n >= 1e9 ? fmt.num(n / 1e9, 1) + ' Mr TL' : n >= 1e6 ? fmt.num(n / 1e6, 1) + ' M TL' : n >= 1e3 ? fmt.num(n / 1e3, 0) + ' B TL' : fmt.num(n, 0) + ' TL'; };

// ------------------------------------------------------------------ üst uyarı bandı (etkin kriz, ihlal süresi)
async function alertBand() {
  let band = document.getElementById('alertBand');
  if (!band) { band = h('div', {id: 'alertBand', class: 'alert-band hidden', role: 'alert'}); $('main').prepend(band); }
  const items = [];
  if (hasModule('continuity')) for (const k of await api('bc_incidents/active').catch(() => [])) items.push(h('a', {href: '#/crisis/' + k.id},
    h('strong', {text: 'KRİZ MODU'}), ` ${k.code} · ${k.title} · lider ${k.commander_name || k.commander} · ${META.option('bc_incidents', 'status', k.status)}`));
  if (META.def('privacy_breaches')) for (const b of await api('privacy_breaches/open').catch(() => [])) if (b.needs_action) items.push(h('a', {href: '#/r/privacy_breaches/' + b.id},
    h('strong', {text: 'KVKK İHLALİ'}), ` ${b.code} · ${b.title} · ` + (b.remaining_hours < 0 ? `bildirim süresi ${Math.round(-b.remaining_hours)} saat önce doldu` : `bildirim için ${Math.round(b.remaining_hours)} saat kaldı`)));
  band.replaceChildren(...items); band.classList.toggle('hidden', !items.length);
}
document.addEventListener('DOMContentLoaded', () => {
  const wait = setInterval(() => { if (S.meta) { clearInterval(wait); if (!S.me.external) { alertBand(); setInterval(alertBand, 60000); } } }, 200);
});

// ------------------------------------------------------------------ nicel risk sekmesi
function lecChart(curve) {
  const W = 520, H = 180, L = 46, B = 26; const maxX = curve[curve.length - 1][0] || 1;
  const x = v => L + (W - L - 10) * v / maxX; const y = p => 8 + (H - B - 8) * (1 - p);
  const path = curve.map(([v, p], i) => (i ? 'L' : 'M') + x(v).toFixed(1) + ' ' + y(p).toFixed(1)).join(' ');
  return s('svg', {viewBox: `0 0 ${W} ${H}`, class: 'chart lec', role: 'img', 'aria-label': 'Kayıp aşım eğrisi'},
    ...[0, 0.25, 0.5, 0.75, 1].map(p => s('g', {}, s('line', {x1: L, x2: W - 10, y1: y(p), y2: y(p), class: 'grid-line'}),
      s('text', {x: L - 6, y: y(p) + 4, 'text-anchor': 'end', class: 'axis'}, Math.round(p * 100) + '%'))),
    ...[0, 0.5, 1].map(f => s('text', {x: x(maxX * f), y: H - 6, 'text-anchor': f === 0 ? 'start' : f === 1 ? 'end' : 'middle', class: 'axis'}, TL_SHORT(maxX * f))),
    s('path', {d: path, class: 'lec-line'}));
}
const RISK_TABS = [{key: 'quant', label: 'Nicel (TL)', render: (r, reload) => {
  const box = h('div', {}, h('div', {class: 'muted small', text: 'Yükleniyor…'}));
  api(`supplier_risks/${r.id}/quant`).then(q => {
    const run = q.run; const i = run ? run.inputs : {}; const lb = q.loss_basis;
    const field = (key, label, step) => h('label', {class: 'field', for: 'q_' + key}, label, h('div', {class: 'control'}, h('input', {id: 'q_' + key, type: 'number', min: '0', step, value: i[key] ?? ''})));
    // RSK-AN-51 (K-066): girdilerin dayanağı ve gerekçesi zorunlu; kayıp olaylarından öneri alınabilir
    const basis = h('select', {id: 'q_basis'}, h('option', {value: '', text: 'Seçin…'}),
      (META.field('risk_quant_runs', 'basis')?.options || []).map(o => h('option', {value: o.value, text: o.label, selected: run && run.basis === o.value})));
    const rationale = h('textarea', {id: 'q_rationale', maxlength: '5000', placeholder: 'Hangi veri, hangi uzman, hangi varsayım? (en az 10 karakter)'}, run?.rationale || '');
    const suggest = lb ? btn('Kayıp olaylarından öner', () => {
      for (const k of ['freq_min', 'freq_likely', 'freq_max', 'loss_min', 'loss_likely', 'loss_max']) if (lb[k] !== null && lb[k] !== undefined) $('q_' + k).value = lb[k];
      if (!basis.value) basis.value = lb.with_loss ? 'loss_data' : 'mixed';
      if (!rationale.value.trim()) rationale.value = `${fmt.date(lb.since)} tarihinden bu yana ${lb.events} kayıp olayı (${lb.with_loss} tanesi kayıplı, ${fmt.num(lb.years, 1)} yıl).` +
        (lb.with_loss ? '' : ' Olay başı kayıp için veri yok; tutarları uzman görüşüyle girin.');
      toast('Öneri forma yazıldı; gözden geçirip Hesapla deyin');
    }, 'ghost small') : null;
    const form = h('div', {class: 'formgrid'},
      h('p', {class: 'intro wide', text: 'FAIR yaklaşımı: yılda kaç kez olabilir ve her olayda ne kadar kayıp doğurur? Üç nokta tahmini (en az / en olası / en çok) girin; Monte Carlo benzetimiyle yıllık kayıp dağılımı hesaplanır.'}),
      lb ? h('div', {class: 'notice wide'}, `Bu riske bağlı ${lb.events} kayıp olayı var (${fmt.date(lb.since)} – bugün, ${lb.with_loss} tanesi kayıplı). Yıllık sıklık ${fmt.num(lb.freq_min, 0)}–${fmt.num(lb.freq_max, 0)}, ortalama ${fmt.num(lb.freq_likely, 2)}` +
        (lb.with_loss ? `; olay başı net kayıp ${TL_SHORT(lb.loss_min)} – ${TL_SHORT(lb.loss_max)} (medyan ${TL_SHORT(lb.loss_likely)}).` : '.') + ' ', suggest) : null,
      field('freq_min', 'Yıllık sıklık — en az', '0.01'), field('freq_likely', 'Yıllık sıklık — en olası', '0.01'), field('freq_max', 'Yıllık sıklık — en çok', '0.01'),
      field('loss_min', 'Olay başı kayıp (TL) — en az', '1000'), field('loss_likely', 'Olay başı kayıp (TL) — en olası', '1000'), field('loss_max', 'Olay başı kayıp (TL) — en çok', '1000'),
      h('label', {class: 'field', for: 'q_basis'}, 'Girdilerin dayanağı', h('div', {class: 'control'}, basis)),
      h('label', {class: 'field wide', for: 'q_rationale'}, 'Gerekçe', h('div', {class: 'control'}, rationale)));
    const appetite = q.appetite_tl !== null && q.appetite_tl !== undefined;
    const result = run ? h('div', {}, statStrip([['Beklenen yıllık kayıp', TL_SHORT(run.mean_loss), 'bad'], ['Medyan yıl', TL_SHORT(run.p50)], ['%90 kötü yıl', TL_SHORT(run.p90)], ['%95 kötü yıl', TL_SHORT(run.p95)],
        appetite ? ['İştah eşiği (yıllık)', TL_SHORT(q.appetite_tl), q.above_appetite_tl ? 'bad' : 'good'] : null].filter(Boolean)),
      q.above_appetite_tl ? h('div', {class: 'notice bad', text: `Beklenen yıllık kayıp (${TL_SHORT(run.mean_loss)}) bu kategorinin onaylı risk iştahındaki ${TL_SHORT(q.appetite_tl)} eşiğini aşıyor. Riski azaltın veya iştah üstü kabulü karar kaydıyla gerekçelendirin.`}) : null,
      lecChart(run.curve),
      h('div', {class: 'muted small', text: `Kayıp aşım eğrisi: yatay eksendeki tutarın bir yılda aşılma olasılığı. Kayıpsız yıl olasılığı ${fmt.pct(100 * run.zero_share)}. ${run.iterations} benzetim · ${run.created_by} · ${fmt.datetime(run.created_at)}`}),
      run.basis || run.rationale ? kv([['Dayanak', run.basis ? META.option('risk_quant_runs', 'basis', run.basis) : '—'], ['Gerekçe', run.rationale || '—']]) : null) :
      h('div', {class: 'muted small', text: 'Henüz nicel analiz yok.' + (appetite ? ` Bu kategorinin onaylı iştah eşiği yıllık ${TL_SHORT(q.appetite_tl)}.` : '')});
    // RSK-AN-50 (K-066): kabul edilmiş veya kapatılmış riskte yeni analiz yapılmaz
    const locked = q.locked ? h('div', {class: 'notice', text: 'Risk kabul edildi veya kapatıldı; nicel analiz kilitli. Yeni analiz için riski gerekçeyle yeniden açın.'}) : null;
    box.replaceChildren(...[result, locked, canWrite('supplier_risks') && !q.locked ? h('div', {}, form, h('div', {class: 'toolbar'}, btn('Hesapla', async () => {
      const body = {basis: basis.value, rationale: rationale.value.trim()}; for (const k of ['freq_min', 'freq_likely', 'freq_max', 'loss_min', 'loss_likely', 'loss_max']) body[k] = Number($('q_' + k).value);
      const out = await api(`supplier_risks/${r.id}/quantify`, {method: 'POST', body});
      toast(out.above_appetite_tl ? 'Nicel analiz kaydedildi; beklenen kayıp iştah eşiğinin üstünde' : 'Nicel analiz kaydedildi', !out.above_appetite_tl); reload('quant');
    }))) : null].filter(Boolean));          // DOM replaceChildren null'ı "null" metni olarak yazar
  }).catch(e => box.replaceChildren(h('div', {class: 'notice bad', text: e.message})));
  return box;
}}];
// RSK-AN-43: döviz cinsinden kayıp kendi para biriminde ve olay tarihindeki kurla TL karşılığıyla gösterilir
const lossAmount = x => !x.currency || x.currency === 'TRY' ? TL(x.net_loss)
  : `${fmt.num(x.net_loss, 2)} ${x.currency}` + (x.net_loss_try === null || x.net_loss_try === undefined ? ' (kur yok)' : ` ≈ ${TL(x.net_loss_try)}`);
const lossesOf = r => {
  const box = h('div', {}, h('div', {class: 'muted small', text: 'Yükleniyor…'}));
  api(`loss_events?risk_id=${r.id}&order=-occurred_on`).then(items => box.replaceChildren(
    items.length ? h('div', {}, statStrip([['Olay', String(items.length)], ['Toplam net kayıp (TL karşılığı)', TL_SHORT(items.reduce((n, x) => n + Number(x.net_loss_try || 0), 0)), 'bad']]),
      items.some(x => x.net_loss_try === null || x.net_loss_try === undefined) ? h('div', {class: 'notice warn', text: 'Kuru girilmemiş döviz cinsinden kayıp toplama katılmadı; kaydı düzenleyip kuru girin.'}) : null,
      recordList('loss_events', items, {sub: x => `${fmt.date(x.occurred_on)} · ${lossAmount(x)}`, chips: x => [display('loss_events', 'event_type', x.event_type)]})) : h('div', {class: 'muted small', text: 'Bu riske bağlı kayıp olayı yok.'}),
    META.def('loss_events')?.can_write ? btn('+ Kayıp olayı', () => createRecord('loss_events', {risk_id: r.id, company_id: r.company_id, process_id: r.process_id, occurred_on: today()}), 'ghost small') : null))
    .catch(e => box.replaceChildren(h('div', {class: 'notice bad', text: e.message})));
  return box;
};
// RSK-AN-45 (K-066): kapanmış kayıp olayı kilitlidir; tutar düzeltmesi veya yeniden açma gerekçeyle yapılır, önceki değer denetim izinde
FORM_SKIP.loss_events = ['change_reason'];
LOCKED.loss_events = e => e.status === 'closed' ? 'Olay kapandı. Tutarı düzeltmek veya olayı yeniden açmak için "Düzelt / yeniden aç" ile gerekçe yazın; önceki değerler denetim izinde kalır.' : null;
EXTRA_ACTIONS.loss_events = e => e.status === 'closed' && META.def('loss_events')?.can_write ? [btn('Düzelt / yeniden aç', () => correctLoss(e), 'secondary')] : [];
function correctLoss(e) {
  const field = (id, label, control, req) => h('label', {class: 'field', for: id}, h('span', {}, label, req ? h('span', {class: 'req', text: ' *'}) : null), h('div', {class: 'control'}, control));
  const num = (id, v) => h('input', {id, type: 'number', min: '0', step: 'any', value: v ?? ''});
  const gross = num('leGross', e.gross_loss), recovery = num('leRecovery', e.recovery), fx = num('leFx', e.fx_rate);
  const currency = h('select', {id: 'leCurrency'}, META.field('loss_events', 'currency').options.map(o => h('option', {value: o.value, text: o.label, selected: o.value === e.currency})));
  const status = h('select', {id: 'leStatus'}, META.field('loss_events', 'status').options.map(o => h('option', {value: o.value, text: o.label, selected: o.value === e.status})));
  const cause = h('textarea', {id: 'leCause', rows: 2}, e.root_cause || '');
  const reason = h('textarea', {id: 'leReason', rows: 3, placeholder: 'Neden değişiyor? Örn. sigorta tazminatı kesinleşti, kur düzeltildi, yeni bilgi geldi.'});
  Modal.open('Kayıp olayını düzelt: ' + e.code, h('div', {},
    h('p', {class: 'intro', text: `Kayıtlı tutar: brüt ${fmt.num(e.gross_loss, 2)}, geri kazanım ${fmt.num(e.recovery, 2)} ${e.currency}. Tutarı değiştirmek veya olayı yeniden açmak gerekçe ister; önceki değerler ve gerekçe denetim izinde kalır.`}),
    h('div', {class: 'formgrid'}, field('leGross', 'Brüt kayıp', gross, true), field('leRecovery', 'Geri kazanım', recovery, true), field('leCurrency', 'Para birimi', currency, true),
      field('leFx', 'Kur (olay tarihindeki)', fx), field('leStatus', 'Durum', status, true)),
    h('label', {class: 'field wide', for: 'leCause'}, 'Kök neden', h('div', {class: 'control'}, cause)),
    h('label', {class: 'field wide', for: 'leReason'}, h('span', {}, 'Değişiklik gerekçesi (en az 10 karakter)', h('span', {class: 'req', text: ' *'})), h('div', {class: 'control'}, reason))), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Kaydet', async () => {
      if (reason.value.trim().length < 10) { reason.focus(); throw new Error('Değişiklik gerekçesi en az 10 karakter olmalı'); }
      const body = {gross_loss: Number(gross.value), recovery: Number(recovery.value), currency: currency.value, status: status.value, root_cause: cause.value.trim() || null, change_reason: reason.value.trim()};
      if (currency.value !== 'TRY') body.fx_rate = fx.value === '' ? null : Number(fx.value);
      await api(`loss_events/${e.id}`, {method: 'PATCH', body}); Modal.close();
      toast(status.value === 'closed' ? 'Kayıp olayı düzeltildi' : 'Kayıp olayı yeniden açıldı'); refreshList('loss_events'); openRecord('loss_events', e.id);
    })]);
}
RISK_TABS[0].label = 'Nicel ve kayıplar';
const quantOnly = RISK_TABS[0].render;
RISK_TABS[0].render = (r, reload) => h('div', {}, quantOnly(r, reload), section('Gerçekleşen kayıp olayları', lossesOf(r)));

async function quantPanel(q = '') {
  const d = await maybe(api('risks/quant-summary' + (String(q) ? '?' + q : '')));     // Risk Panosu süzgeci (RSK-AN-52)
  if (!d || !d.risks.length) return null;
  const cov = d.coverage || {}; const cc = d.portfolio.common_cause;
  return panel('TL cinsinden risk (nicel analiz)', h('div', {},
    statStrip([['Portföy beklenen yıllık kayıp', TL_SHORT(d.portfolio.mean), 'bad'], ['Portföy %95 (bağımsız)', TL_SHORT(d.portfolio.p95)],
      cc ? ['Portföy %95 (ortak neden)', TL_SHORT(cc.p95), cc.p95 > d.portfolio.p95 ? 'warn' : ''] : ['Portföy %90', TL_SHORT(d.portfolio.p90)],
      ['Son 12 ay gerçekleşen kayıp', TL_SHORT(d.actual_losses_12m)]]),
    // RSK-AN-48: portföyün kapsamı; dışarıda kalan nicel riskler ve nicel analizi olmayan açık riskler görünür
    h('div', {class: 'notice' + (cov.excluded_quantified || cov.unquantified ? ' warn' : ''), text: `Kapsam: ${cov.open_risks} açık riskin ${cov.quantified} tanesinin nicel analizi var; portföye en yüksek beklenen kayıplı ${cov.included} risk girdi (sınır ${cov.limit}).` +
      (cov.excluded_quantified ? ` Sınır nedeniyle dışarıda kalan ${cov.excluded_quantified} riskin beklenen yıllık kaybı ${TL_SHORT(cov.excluded_mean_loss)}.` : '') +
      (cov.unquantified ? ` ${cov.unquantified} açık risk henüz nicelleştirilmedi; portföy rakamına girmez.` : '') +
      (d.losses_without_rate ? ` Kuru girilmemiş ${d.losses_without_rate} döviz cinsinden kayıp gerçekleşen kayba katılmadı.` : '')}),
    h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Risk', 'Seviye', 'Beklenen yıllık', '%95'].map((t, i) => h('th', {class: i > 1 ? 'num' : '', text: t})))),
      h('tbody', {}, d.risks.map(r => h('tr', {class: 'clickable', onclick: () => DETAILS.supplier_risks(r.risk_id, 'quant')}, h('td', {class: 'cell-primary'}, r.code, h('span', {class: 'cell-sub', text: r.title})),
        h('td', {}, levelPill(r.risk_level)), h('td', {class: 'num', text: TL_SHORT(r.mean_loss)}), h('td', {class: 'num', text: TL_SHORT(r.p95)})))))),
    h('p', {class: 'muted small', text: `Portföy, en yüksek ${d.portfolio.risks} riskin birleşik benzetimidir. Bağımsız varsayım: riskler birbirinden bağımsız gerçekleşir (%90 ${TL_SHORT(d.portfolio.p90)}).` +
      (cc ? ` Ortak neden varsayımı: aynı tedarikçi, süreç veya yapılandırma öğesini paylaşan riskler aynı yıllarda birlikte kötüleşir (${cc.groups} grup, ${cc.linked_risks} risk; %90 ${TL_SHORT(cc.p90)}, %95 ${TL_SHORT(cc.p95)}). Beklenen kayıp iki varsayımda aynıdır; fark kuyruktadır.` : '')})));
}

// ------------------------------------------------------------------ KVKK ihlali
DETAILS.privacy_breaches = async function breachDetail(id) {
  await loadRefs('privacy_breaches');
  let b; try { b = await api(`privacy_breaches/${id}/context`); } catch (e) { toast(e.message, false); return; }
  const reload = () => { refreshList('privacy_breaches'); DETAILS.privacy_breaches(id); alertBand(); };
  const patch = body => api('privacy_breaches/' + id, {method: 'PATCH', body}).then(() => { toast('Kaydedildi'); reload(); });
  const can = canWrite('privacy_breaches'); const open = b.status !== 'closed';
  const hours = Math.round(b.remaining_hours);
  const clock = h('div', {class: 'countdown ' + (b.late || hours < 24 ? 'bad' : hours < 48 ? 'warn' : 'good')},
    h('span', {class: 'big', text: b.authority_notified_at ? 'Bildirildi' : b.notify_decision === 'not_required' ? 'Bildirim gerekmiyor' : hours >= 0 ? `${hours} saat` : `${-hours} saat gecikme`}),
    h('span', {text: `Kurula bildirim için son: ${fmt.datetime(b.deadline)} (tespitten itibaren 72 saat)`}));
  const decide = () => {
    const change = b.notify_decision !== 'pending';
    const sel = h('select', {id: 'pbDec'}, [['notify', 'Kurula bildirilecek'], ['not_required', 'Bildirim gerekmiyor (risk düşük)']].filter(([v]) => v !== b.notify_decision).map(([v, l]) => h('option', {value: v, text: l})));
    const why = h('textarea', {id: 'pbWhy', placeholder: 'Veri türü, kişi sayısı, olası sonuçlar ve alınan önlemlere göre değerlendirme'});
    Modal.open((change ? 'Bildirim kararını değiştir: ' : 'Bildirim kararı: ') + b.code, h('div', {},
      change ? h('div', {class: 'notice warn', text: `Mevcut karar: ${META.option('privacy_breaches', 'notify_decision', b.notify_decision)}. Kararı değiştirirken yeni kararın gerekçesini yazın; eski gerekçe yeni kararı açıklamaz. Önceki karar ve gerekçe denetim izinde kalır.`}) : null,
      h('label', {class: 'field', for: 'pbDec'}, 'Karar', h('div', {class: 'control'}, sel)), h('label', {class: 'field', for: 'pbWhy'}, h('span', {}, change ? 'Yeni gerekçe' : 'Gerekçe', h('span', {class: 'req', text: ' *'})), h('div', {class: 'control'}, why))),
      [btn('Vazgeç', () => Modal.close(), 'secondary'), btn('Kaydet', async () => { if (!why.value.trim()) { why.focus(); throw new Error('Gerekçe gerekli'); } await patch({notify_decision: sel.value, decision_rationale: why.value.trim()}); Modal.close(); })]);
  };
  const decideSubjects = () => {   // KVY-AN-27 (K-072): ilgili kişilere bildirim ayrı ve gerekçeli karardır
    const change = b.subjects_notify_decision !== 'pending';
    const sel = h('select', {id: 'pbSubDec'}, [['notify', 'İlgililere bildirilecek'], ['not_required', 'Bildirim gerekmiyor']].filter(([v]) => v !== b.subjects_notify_decision).map(([v, l]) => h('option', {value: v, text: l})));
    const why = h('textarea', {id: 'pbSubWhy', placeholder: 'Kişiler için olası sonuçlar, verinin şifreli olup olmadığı, ulaşılabilirlik; bildirilecekse kanal ve içerik (en az 10 karakter)'});
    Modal.open((change ? 'İlgili kişi bildirimi kararını değiştir: ' : 'İlgili kişilere bildirim kararı: ') + b.code, h('div', {},
      h('p', {class: 'intro', text: 'KVKK md. 12/5 ve Kurul kararı 2019/10: ihlalden etkilenen ilgili kişilere makul en kısa sürede doğrudan bildirim yapılır. Bildirim gerekmediğine karar veriyorsanız nedenini yazın.'}),
      change ? h('div', {class: 'notice warn', text: `Mevcut karar: ${META.option('privacy_breaches', 'subjects_notify_decision', b.subjects_notify_decision)}. Yeni kararın gerekçesini yazın; önceki karar denetim izinde kalır.`}) : null,
      h('label', {class: 'field', for: 'pbSubDec'}, 'Karar', h('div', {class: 'control'}, sel)), h('label', {class: 'field', for: 'pbSubWhy'}, h('span', {}, 'Gerekçe', h('span', {class: 'req', text: ' *'})), h('div', {class: 'control'}, why))),
      [btn('Vazgeç', () => Modal.close(), 'secondary'), btn('Kaydet', async () => { if (why.value.trim().length < 10) { why.focus(); throw new Error('Gerekçe en az 10 karakter olmalı'); } await patch({subjects_notify_decision: sel.value, subjects_decision_rationale: why.value.trim()}); Modal.close(); })]);
  };
  const fixDetected = () => {
    const at = h('input', {type: 'datetime-local', id: 'pbDet'}); const why = h('textarea', {id: 'pbDetWhy', placeholder: 'Neden düzeltiliyor? Doğru tespit zamanının kaynağı (en az 20 karakter)'});
    Modal.open('Tespit zamanını düzelt: ' + b.code, h('div', {},
      h('div', {class: 'notice warn', text: `Kayıtlı tespit zamanı: ${fmt.datetime(b.detected_at)}. 72 saatlik bildirim süresi bu zamandan başlar; düzeltme yalnızca Yönetici tarafından, gerekçeyle yapılır ve önceki değer denetim izinde kalır.`}),
      h('label', {class: 'field', for: 'pbDet'}, 'Doğru tespit zamanı', h('div', {class: 'control'}, at)),
      h('label', {class: 'field', for: 'pbDetWhy'}, h('span', {}, 'Gerekçe', h('span', {class: 'req', text: ' *'})), h('div', {class: 'control'}, why))),
      [btn('Vazgeç', () => Modal.close(), 'secondary'), btn('Düzelt', async () => {
        if (!at.value) throw new Error('Tespit zamanı gerekli');
        if (why.value.trim().length < 20) { why.focus(); throw new Error('Gerekçeyi yazın (en az 20 karakter)'); }
        await patch({detected_at: new Date(at.value).toISOString(), detected_at_change_reason: why.value.trim()}); Modal.close(); })]);
  };
  const notified = () => {
    const at = h('input', {type: 'datetime-local', id: 'pbAt'}); const ref = h('input', {id: 'pbRef', placeholder: 'Kurul bildirim formu / VERBİS referansı'});
    const delay = h('textarea', {id: 'pbDelay', placeholder: '72 saat aşıldıysa gecikme gerekçesi (zorunlu)'});
    Modal.open('Kurula bildirim: ' + b.code, h('div', {}, h('label', {class: 'field', for: 'pbAt'}, 'Bildirim zamanı', h('div', {class: 'control'}, at)),
      h('label', {class: 'field', for: 'pbRef'}, 'Referans', h('div', {class: 'control'}, ref)), h('label', {class: 'field', for: 'pbDelay'}, 'Gecikme gerekçesi', h('div', {class: 'control'}, delay))),
      [btn('Vazgeç', () => Modal.close(), 'secondary'), btn('Kaydet', async () => { if (!at.value) throw new Error('Zaman gerekli');
        await patch({authority_notified_at: new Date(at.value).toISOString(), authority_reference: ref.value.trim() || null, delay_reason: delay.value.trim() || null}); Modal.close(); })]);
  };
  const body = h('div', {}, open ? clock : h('div', {class: 'notice', text: 'Kapatılmış ihlal kaydı değiştirilemez; yeni bilgi için yeni ihlal kaydı açın.'}),
    h('div', {class: 'steps'}, [['Tespit', true], ['Karar', b.notify_decision !== 'pending'], ['Kurula bildirim', !!b.authority_notified_at || b.notify_decision === 'not_required'],
      ['İlgili kişiler', b.subjects_notify_decision === 'not_required' || !!b.subjects_notified_at], ['Kapanış', b.status === 'closed']]
      .map(([t, done], i) => h('span', {class: 'step' + (done ? ' done' : '')}, h('b', {text: done ? '✓' : String(i + 1)}), t))),
    section('İhlal', kv([['Açıklama', b.description], ['Tespit', fmt.datetime(b.detected_at)], b.detected_at_change_reason ? ['Tespit zamanı düzeltmesi', b.detected_at_change_reason] : null, ['İhlal zamanı', fmt.datetime(b.occurred_at)], ['Veri kategorileri', b.data_categories],
      ['Özel nitelikli veri', b.special_categories ? pill('Var', 'bad') : 'Yok'], ['Etkilenen kişi', b.subjects_count], ['Kişi grupları', b.subject_groups], ['Olası sonuçlar', b.consequences],
      ['Alınan önlemler', b.measures], ['Sorumlu', b.owner], ['Şirket', display('privacy_breaches', 'company_id', b.company_id)]])),
    section('Karar ve bildirim', kv([['Karar', display('privacy_breaches', 'notify_decision', b.notify_decision)], ['Gerekçe', b.decision_rationale], ['Karar veren', b.decided_by],
      ['Kurula bildirim', fmt.datetime(b.authority_notified_at)], ['Referans', b.authority_reference], ['Gecikme gerekçesi', b.delay_reason]])),
    section('İlgili kişilere bildirim', kv([['Karar', display('privacy_breaches', 'subjects_notify_decision', b.subjects_notify_decision)], ['Gerekçe', b.subjects_decision_rationale],
      ['Karar veren', b.subjects_decided_by ? `${b.subjects_decided_by} · ${fmt.datetime(b.subjects_decided_at)}` : null], ['Bildirim zamanı', fmt.datetime(b.subjects_notified_at)]])),
    b.anonymized_at ? h('div', {class: 'notice small', text: `Açıklama ve olası sonuçlar saklama süresi dolduğu için ${fmt.datetime(b.anonymized_at)} tarihinde anonimleştirildi (privacy.own_record_retention_months).`}) : null,
    typeof breachAssetsSection === 'function' && hasModule('datagov') ? breachAssetsSection(b, reload) : null);
  const buttons = !can || !open ? [] : [
    btn('Düzenle', () => recordForm('privacy_breaches', b, {skip: ['code', 'detected_at', 'detected_at_change_reason', 'notify_decision', 'decision_rationale', 'authority_notified_at', 'authority_reference', 'delay_reason', 'status',
      'subjects_notify_decision', 'subjects_decision_rationale', 'subjects_notified_at'], onsaved: reload}), 'secondary'),
    b.notify_decision === 'pending' ? btn('Bildirim kararı', decide) : null,
    b.notify_decision !== 'pending' && !b.authority_notified_at ? btn('Kararı değiştir', decide, 'ghost') : null,
    S.me.role === 'ADMIN' ? btn('Tespit zamanını düzelt', fixDetected, 'ghost') : null,
    b.notify_decision === 'notify' && !b.authority_notified_at ? btn('Kurula bildirildi', notified) : null,
    b.subjects_notify_decision === 'pending' ? btn('İlgili kişi kararı', decideSubjects, 'secondary') : null,
    b.subjects_notify_decision !== 'pending' && !b.subjects_notified_at ? btn('İlgili kişi kararını değiştir', decideSubjects, 'ghost') : null,
    b.subjects_notify_decision === 'notify' && !b.subjects_notified_at ? btn('İlgililere bildirildi', () => patch({subjects_notified_at: new Date().toISOString()}), 'ghost') : null,
    b.notify_decision !== 'pending' && b.subjects_notify_decision !== 'pending' ? btn('Kapat', () => transition('İhlal kaydını kapat: ' + b.code, b.measures ? 'Kayıtlı önlemler kutuda; kalıcı iyileştirmeleri ekleyerek güncelleyin.' : 'Alınan önlemleri ve kalıcı iyileştirmeleri yazın.', 'Alınan önlemler', 'Kapat',
      note => patch({status: 'closed', measures: note}), {value: b.measures}), 'secondary') : null];
  Drawer.open(b.code + ' · ' + b.title, body, buttons, 'Kişisel veri ihlali');
};
CREATE.privacy_breaches = defaults => recordForm('privacy_breaches', null, {only: ['title', 'company_id', 'owner', 'detected_at', 'occurred_at', 'description', 'data_categories', 'special_categories', 'subjects_count', 'subject_groups', 'consequences', 'measures', 'loss_event_id'],
  defaults: {detected_at: new Date().toISOString(), owner: S.me.username, ...defaults},
  extra: h('div', {class: 'notice wide warn', text: 'KVKK: ihlal tespitinden itibaren en geç 72 saat içinde Kurula bildirim yapılır. Kayıt açıldığında sorumluya ve yöneticilere bildirim gider.'}),
  onsaved: r => { refreshList('privacy_breaches'); openRecord('privacy_breaches', r.id); alertBand(); }});

// ------------------------------------------------------------------ öz değerlendirme (RCSA)
async function rcsaRespond(item, done) {
  const risk = item.item_type === 'risk';
  const again = item.status === 'submitted';
  const scale = (id, label, cur) => h('label', {class: 'field', for: id}, label, h('div', {class: 'control'}, h('select', {id}, [1, 2, 3, 4, 5].map(v => h('option', {value: v, text: v, selected: v === (cur || 3)})))));
  const eff = h('select', {id: 'rcEff'}, META.field('rcsa_items', 'effectiveness').options.map(o => h('option', {value: o.value, text: o.label, selected: o.value === item.effectiveness})));
  const comment = h('textarea', {id: 'rcCom', placeholder: risk ? 'Değerlendirmenizin dayanağı' : 'Kontrol nasıl işliyor? Etkin değilse neden?'}, again ? item.comment || '' : '');
  Modal.open((again ? 'Yanıtı değiştir: ' : 'Öz değerlendirme: ') + item.title, h('div', {}, h('p', {class: 'intro', text: risk ? 'Riskin bugünkü olasılık ve etkisini kendi alanınızdan değerlendirin (1 çok düşük – 5 çok yüksek).' : 'Kontrolün son dönemde gerçekten işleyip işlemediğini değerlendirin.'}),
    again ? h('div', {class: 'notice', text: 'Önceki yanıtınız denetim izinde kalır. Bu yanıttan bulgu açılır veya sonuç riske aktarılırsa yanıt kilitlenir.'}) : null,
    risk ? h('div', {class: 'formgrid'}, scale('rcL', 'Olasılık', again && item.likelihood), scale('rcI', 'Etki', again && item.impact)) : h('label', {class: 'field', for: 'rcEff'}, 'Etkinlik', h('div', {class: 'control'}, eff)),
    h('label', {class: 'field', for: 'rcCom'}, 'Açıklama', h('div', {class: 'control'}, comment))), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Gönder', async () => { const body = risk ? {likelihood: Number($('rcL').value), impact: Number($('rcI').value)} : {effectiveness: eff.value};
      await api(`rcsa_items/${item.id}/respond`, {method: 'POST', body: {...body, comment: comment.value.trim()}}); Modal.close(); toast(again ? 'Yanıtınız güncellendi' : 'Yanıtınız kaydedildi'); done && done(); })]);
}
DETAILS.rcsa_campaigns = async function rcsaDetail(id) {
  await loadRefs('rcsa_campaigns');
  let k; try { k = await api(`rcsa_campaigns/${id}/context`); } catch (e) { toast(e.message, false); return; }
  const reload = () => { refreshList('rcsa_campaigns'); DETAILS.rcsa_campaigns(id); };
  const can = canWrite('rcsa_campaigns'); const p = k.progress;
  const EFF = {effective: 'good', partially_effective: 'warn', ineffective: 'bad', not_operating: 'bad'};
  const body = h('div', {}, h('div', {class: 'chips'}, display('rcsa_campaigns', 'status', k.status), k.period ? h('span', {class: 'chip', text: k.period}) : null), h('br'),
    p.total ? statStrip([['Kalem', fmt.num(p.total, 0)], ['Yanıtlanan', `${p.submitted} (${fmt.pct(p.pct)})`], [`Resmî değerlendirmeden sapan risk (skor farkı ≥ ${p.divergence_threshold})`, fmt.num(p.divergent, 0), p.divergent ? 'warn' : ''],
      ['Etkin olmayan kontrol', fmt.num(p.ineffective, 0), p.ineffective ? 'bad' : '']]) : h('div', {class: 'notice', text: 'Başlatınca kapsamdaki açık riskler ve manuel kontroller sahiplerine atanır.' + (k.company_id ? ' Şirket seçili: kontrollerin şirket alanı olmadığından yalnızca bu şirketin açık risklerine eşlenmiş kontroller kapsama girer.' : '')}),
    k.status === 'closed' && k.unanswered_at_close ? h('div', {class: 'notice warn', text: `Kapanışta ${k.unanswered_at_close} kalem yanıtsızdı; listesi denetim izinde.`}) :
      k.status === 'open' && p.pending ? h('div', {class: 'muted small', text: `${p.pending} kalem yanıt bekliyor.` + (k.due_date ? ` Son tarih ${fmt.date(k.due_date)}.` : '')}) : null,
    section('Kapsam', kv([['Süreç', display('rcsa_campaigns', 'process_id', k.process_id)], ['Birim', display('rcsa_campaigns', 'org_unit_id', k.org_unit_id)], ['Şirket', display('rcsa_campaigns', 'company_id', k.company_id)], ['Son tarih', fmt.date(k.due_date)], ['Açıklama', k.instructions]])),
    k.items.length ? section('Kalemler', h('ul', {class: 'mini'}, k.items.map(i => h('li', {},
      h('strong', {text: i.item_type === 'risk' ? `${i.risk_code} · ${i.risk_title}` : `${i.control_code || ''} · ${i.control_name || ''}`}),
      h('span', {class: 'cell-sub', text: `${i.respondent}` + (i.comment ? ' · ' + i.comment : '')}),
      h('div', {class: 'chips'}, display('rcsa_items', 'status', i.status),
        i.item_type === 'risk' && i.status === 'submitted' ? pill(`Öz: ${i.likelihood}×${i.impact} · resmî ${i.official_likelihood}×${i.official_impact}`, i.divergent ? 'warn' : 'neutral') : null,
        i.revision ? h('span', {class: 'chip', text: `${i.revision}. revizyon`}) : null,
        i.applied_at ? h('span', {class: 'chip', text: `Riske aktarıldı · ${fmt.date(i.applied_at)}`}) : null,
        i.effectiveness ? pill(META.option('rcsa_items', 'effectiveness', i.effectiveness), EFF[i.effectiveness]) : null,
        i.status === 'pending' && k.status === 'open' && (i.respondent === S.me.username || S.me.role === 'ADMIN') ? btn('Yanıtla', () => rcsaRespond({...i, title: i.risk_title || i.control_name}, reload), 'ghost small') : null,
        i.status === 'submitted' && k.status === 'open' && !i.finding_id && !i.applied_at && (i.respondent === S.me.username || S.me.role === 'ADMIN') ? btn('Yanıtı değiştir', () => rcsaRespond({...i, title: i.risk_title || i.control_name}, reload), 'ghost small') : null,
        i.item_type === 'risk' && i.status === 'submitted' && i.divergent && !i.applied_at && canWrite('supplier_risks') ? btn('Riske aktar', async () => { if (await confirmDialog('Öz değerlendirme riske aktarılsın mı?',
          `Riskin olasılık ve etkisi ${i.official_likelihood}×${i.official_impact} yerine ${i.likelihood}×${i.impact} olarak güncellenir; değerlendirilmiş risk yeniden değerlendirilmeli işaretlenir. Kalemin yanıtı bundan sonra değiştirilemez.`,
          'Riske aktar')) { await api(`rcsa_items/${i.id}/apply`, {method: 'POST', body: {}}); toast('Öz değerlendirme riske aktarıldı'); reload(); } }, 'ghost small') : null,
        // RSK-AN-36: kalem başına tek bulgu; açılmışsa düğme yerine bulgunun kodu ve durumu görünür
        i.finding_id ? h('button', {type: 'button', class: 'chip', title: 'Bulguyu aç', onclick: () => openRecord('findings', i.finding_id)},
          `Bulgu ${i.finding_code || '#' + i.finding_id}` + (i.finding_status ? ' · ' + META.option('findings', 'status', i.finding_status) : '')) : null,
        !i.finding_id && ['ineffective', 'not_operating', 'partially_effective'].includes(i.effectiveness) && canWrite('findings') ? btn('Bulgu aç', async () => {
          const r = await api(`rcsa_items/${i.id}/finding`, {method: 'POST', body: {}}); toast('Bulgu açıldı'); openRecord('findings', r.finding_id); }, 'ghost small') : null))))) : null);
  const buttons = !can ? [] : [k.status === 'draft' ? btn('Düzenle', () => recordForm('rcsa_campaigns', k, {onsaved: reload}), 'secondary') : null,
    k.status === 'draft' ? btn('Başlat', async () => { await api(`rcsa_campaigns/${id}/launch`, {method: 'POST', body: {}}); toast('Öz değerlendirme başladı'); reload(); }) : null,
    k.status === 'open' ? btn('Kapat', async () => { await api(`rcsa_campaigns/${id}/close`, {method: 'POST', body: {}}); toast('Kapatıldı'); reload(); }, 'secondary') : null];
  Drawer.open(k.code + ' · ' + k.title, body, buttons, 'Risk ve kontrol öz değerlendirmesi');
};

// ------------------------------------------------------------------ erişim gözden geçirme
DETAILS.access_reviews = async function accessReviewDetail(id) {
  await loadRefs('access_reviews');
  let k; try { k = await api(`access_reviews/${id}/context`); } catch (e) { toast(e.message, false); return; }
  const reload = () => { refreshList('access_reviews'); DETAILS.access_reviews(id); };
  const can = canWrite('access_reviews'); const me = k.reviewer === S.me.username || S.me.role === 'ADMIN';
  const c = k.counts;
  const decideItem = (item, decision) => decision === 'keep' ? api(`access_review_items/${item.id}/decide`, {method: 'POST', body: {decision}}).then(reload)
    : transition(`${decision === 'revoke' ? 'Erişimi kaldır' : 'Erişimi değiştir'}: ${item.account}`, 'Kararın gerekçesi kanıt dosyasına yazılır.', 'Gerekçe', 'Kaydet',
      note => api(`access_review_items/${item.id}/decide`, {method: 'POST', body: {decision, comment: note}}).then(reload));
  const load = () => {
    const file = h('input', {type: 'file', id: 'arFile', accept: '.csv,.xlsx'});
    Modal.open('Hesap–yetki listesi', h('div', {}, h('p', {class: 'intro', text: 'Sütunlar: Hesap, Kişi, Yetki (rol), Son giriş. Sistemden (ERP, AD, veritabanı…) alınan dışa aktarımı yükleyin.'}),
      h('p', {class: 'small muted', text: 'Bu platformun kendi kullanıcıları burada değil, Yönetim → Platform Erişim Gözden Geçirmesi ekranında gözden geçirilir.'}),
      h('label', {class: 'field', for: 'arFile'}, 'Dosya', h('div', {class: 'control'}, file))), [
      btn('Vazgeç', () => Modal.close(), 'secondary'),
      btn('Dosyayı yükle', async () => { if (!file.files[0]) throw new Error('Dosya seçin');
        await api(`access_reviews/${id}/items`, {method: 'POST', body: {filename: file.files[0].name, content_base64: await fileToBase64(file.files[0])}}); Modal.close(); reload(); })], true);
  };
  const pending = k.items.filter(i => i.decision === 'pending');
  const body = h('div', {}, h('div', {class: 'chips'}, display('access_reviews', 'status', k.status), h('span', {class: 'chip', text: k.system})), h('br'),
    statStrip([['Erişim', fmt.num(k.items.length, 0)], ['Bekleyen', fmt.num(c.pending || 0, 0), c.pending ? 'warn' : ''], ['Kalsın', fmt.num(c.keep || 0, 0), 'good'],
      ['Kaldır / değiştir', fmt.num((c.revoke || 0) + (c.modify || 0), 0), c.revoke || c.modify ? 'bad' : '']]),
    k.overdue ? h('div', {class: 'notice bad', text: `Son tarih (${fmt.date(k.due_date)}) geçti; gözden geçirme tamamlanmadı.`}) : null,
    k.open_remediation ? h('div', {class: 'notice warn', text: `${k.open_remediation} kaldırma/değişiklik kararı henüz uygulanmadı.` + (k.remediation_separation ? ' Uygulandı işaretini kararı veren kişi koyamaz.' : '')}) : null,
    section('Gözden geçirme', kv([['Gözden geçiren', k.reviewer], ['Son tarih', fmt.date(k.due_date)], ['Kontrol', display('access_reviews', 'control_id', k.control_id)],
      ['Sonuç kanıtı', k.evidence_id ? h('a', {href: '#/r/evidence/' + k.evidence_id, text: 'Kanıtı aç'}) : null], ['Açıklama', k.instructions]])),
    k.items.length ? section('Erişimler', h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Hesap', 'Yetki', 'Son giriş', 'Karar', ''].map(t => h('th', {text: t})))),
      h('tbody', {}, k.items.map(i => h('tr', {}, h('td', {class: 'cell-primary'}, i.account, i.person ? h('span', {class: 'cell-sub', text: i.person}) : null), h('td', {text: i.entitlement}),
        h('td', {text: i.last_login || '—'}), h('td', {}, display('access_review_items', 'decision', i.decision), i.comment ? h('span', {class: 'cell-sub', text: i.comment}) : null,
          i.remediated ? pill('Uygulandı', 'good') : null,
          i.remediated && i.remediation_note ? h('span', {class: 'cell-sub', text: `${i.remediation_note} · ${personName(i.remediated_by)}`}) : null,
          i.matched_user && i.matched_user !== i.account ? h('span', {class: 'cell-sub', text: 'Platform kullanıcısı: ' + personName(i.matched_user)}) : null),
        h('td', {class: 'no-print row-actions'}, k.status === 'open' && me && i.account !== S.me.username && i.matched_user !== S.me.username ? [btn('Kalsın', () => decideItem(i, 'keep'), 'ghost small'), btn('Kaldır', () => decideItem(i, 'revoke'), 'ghost small'), btn('Değiştir', () => decideItem(i, 'modify'), 'ghost small')] : null,
          k.status === 'completed' && can && ['revoke', 'modify'].includes(i.decision) && !i.remediated && !(k.remediation_separation && i.decided_by === S.me.username)
            ? btn('Uygulandı', () => transition('Uygulandı: ' + i.account, 'Hedef sistemde ne yapıldığını yazın (ör. talep numarası, kaldırılan rol). Not kanıt dosyasına ve denetim izine yazılır.', 'Ne yapıldı?', 'Kaydet',
              note => api(`access_review_items/${i.id}/remediated`, {method: 'POST', body: {note}}).then(reload)), 'ghost small') : null))))))) : h('div', {class: 'muted small', text: 'Henüz erişim listesi yüklenmedi.'}));
  const buttons = [can && k.status === 'draft' ? btn('Liste yükle', load, 'secondary') : null,
    can && k.status === 'draft' && k.items.length ? btn('Başlat', async () => { await api(`access_reviews/${id}/launch`, {method: 'POST', body: {}}); toast('Gözden geçiren bilgilendirildi'); reload(); }) : null,
    k.status === 'open' && me && pending.length ? btn(`Kalanlara "kalsın" (${pending.length})`, async () => { if (!await confirmDialog('Toplu karar', `${pending.length} erişim için "kalsın" kararı verilecek. Listeyi gözden geçirdiğinizi onaylıyor musunuz?`, 'Onaylıyorum')) return;
      await api(`access_reviews/${id}/keep`, {method: 'POST', body: {item_ids: pending.map(i => i.id)}}); reload(); }, 'secondary') : null,
    k.status === 'open' && me && !pending.length ? btn('Tamamla ve kanıt üret', async () => { await api(`access_reviews/${id}/complete`, {method: 'POST', body: {}}); toast('Tamamlandı; kanıt kontrole bağlandı'); reload(); }) : null];
  Drawer.open(k.code + ' · ' + k.title, body, buttons, 'Erişim gözden geçirme');
};

// ------------------------------------------------------------------ kriz odası
PAGES.crisis = async function crisisPage(parts) {
  const id = Number(parts[1]) || null;
  const active = await api('bc_incidents/active');
  const target = id || (active[0] && active[0].id);
  const canManage = META.can('manage');
  const field = (fid, label, control, cls = 'field') => h('label', {class: cls, for: fid}, label, h('div', {class: 'control'}, control));
  const approvedBias = () => api('bias?status=approved&limit=500').then(r => r.sort((a, b) => a.code.localeCompare(b.code))).catch(() => []);
  const biaLabel = b => `${b.code} · ${b.title}${b.rto_hours !== null && b.rto_hours !== undefined ? ' · RTO ' + hours(b.rto_hours) : ''}`;
  const declare = async () => {
    await Promise.all([ensurePeople(), list('companies').catch(() => [])]);
    const plans = (await api('bc_plans?status=approved&limit=200')).sort((a, b) => a.code.localeCompare(b.code));
    const bias = await approvedBias();
    const title = h('input', {id: 'crT', placeholder: 'ör. Birincil veri merkezine erişim yok'}); const desc = h('textarea', {id: 'crD', placeholder: 'Ne oldu, ne zaman, hangi hizmetler etkileniyor?'});
    const sev = h('select', {id: 'crS'}, ['critical', 'high', 'medium'].map(v => h('option', {value: v, text: META.option('bc_incidents', 'severity', v)})));
    const lead = h('input', {id: 'crL', value: S.me.username, list: 'peopleList', autocomplete: 'off', placeholder: 'Kullanıcı seçin (Birim Kullanıcısı ve üstü)'});
    const company = h('select', {id: 'crC'}, h('option', {value: '', text: '— Seçin —'}), (S.cache.companies || []).map(c => h('option', {value: c.id, text: titleOf(c)})));
    const ref = h('input', {id: 'crR', placeholder: 'ör. INC0012345'});
    const box = checklist(plans, [], {label: p => `${p.code} · ${p.title}`});
    const biaBox = checklist(bias, [], {label: biaLabel});
    Modal.open('Kriz ilan et', h('div', {}, h('div', {class: 'notice warn', text: 'Kriz ilan edilince seçilen planların adımları görev listesine dönüşür, tüm kullanıcılar üst bantta görür ve e-posta/Teams bildirimi gider. Görev sorumlusu bir kullanıcıysa atama bildirimi alır.'}),
      field('crT', 'Başlık', title), field('crD', 'Durum', desc),
      h('div', {class: 'formgrid'}, field('crS', 'Önem', sev), field('crL', 'Kriz lideri', lead), field('crC', 'Etkilenen şirket', company), field('crR', 'ITSM / olay kaydı numarası', ref)),
      h('p', {class: 'muted small', text: 'Kriz lideri bu krizde aşama geçişi, kapanış, tüm görevler ve günlük için kriz ekibiyle aynı yetkiye sahip olur; Görüntüleyici ve Denetçi lider olamaz.'}),
      h('div', {class: 'field'}, 'Devreye alınacak onaylı planlar', box.node),
      h('div', {class: 'field'}, 'Plan dışında etkilenen süreçler (onaylı BİA)', h('p', {class: 'muted small', text: 'Seçilen planların BİA\'ları kendiliğinden eklenir; RTO geri sayımı kriz odasında görünür.'}), biaBox.node)), [
      btn('Vazgeç', () => Modal.close(), 'secondary'),
      btn('Kriz ilan et', async () => {
        const r = await api('bc_incidents/declare', {method: 'POST', body: {title: title.value.trim(), description: desc.value.trim(), severity: sev.value, commander: lead.value.trim(), plan_ids: box.value(),
          bia_ids: biaBox.value(), company_id: company.value ? Number(company.value) : null, external_ref: ref.value.trim() || null}});
        Modal.close(); alertBand(); Router.go('crisis/' + r.id);
      }, 'danger')], true);
  };
  if (!target) {
    const past = await api('bc_incidents?order=-declared_at&limit=50');
    setPage('Kriz Yönetimi', 'Etkin kriz yok. Kriz ilan edildiğinde planların adımları görev listesine dönüşür; kararlar ve iletişim değiştirilemez günlüğe yazılır.', [canManage ? btn('Kriz ilan et', declare, 'danger') : null]);
    content(panel('Geçmiş krizler', past.length ? h('ul', {class: 'mini'}, past.map(k => h('li', {class: 'link', onclick: () => Router.go('crisis/' + k.id)}, h('strong', {text: `${k.code} · ${k.title}`}),
      h('span', {class: 'cell-sub', text: `${fmt.datetime(k.declared_at)} – ${fmt.datetime(k.closed_at)} · lider ${personName(k.commander)}${k.external_ref ? ' · ' + k.external_ref : ''}`}), h('div', {class: 'chips'}, display('bc_incidents', 'status', k.status), display('bc_incidents', 'severity', k.severity))))) : empty('Kriz kaydı yok', '')));
    return;
  }
  await list('companies').catch(() => []);
  const k = await api(`bc_incidents/${target}/context`); const open = k.status !== 'closed';
  const reload = () => { alertBand(); render(); };
  const post = (path, body) => api(path, {method: 'POST', body});
  const team = canManage || (META.can('write') && k.commander === S.me.username);       // kriz ekibi veya bu krizin lideri (K-056)
  const span = m => `${Math.floor(m / 60)} sa ${m % 60} dk`;
  const PH = ['activation', 'response', 'recovery', 'resumption'];
  // BCM-AN-29/32 (K-069): lider, önem, durum, etkilenen BİA'lar, kayıp olayı ve ITSM kaydı
  const edit = async () => {
    await ensurePeople();
    const bias = open ? await approvedBias() : [];
    const losses = hasModule('risks') ? await api('loss_events?limit=500').catch(() => []) : [];
    const lead = h('input', {id: 'cuL', value: k.commander, list: 'peopleList', autocomplete: 'off'});
    const sev = h('select', {id: 'cuS'}, ['critical', 'high', 'medium'].map(v => h('option', {value: v, text: META.option('bc_incidents', 'severity', v), selected: v === k.severity})));
    const desc = h('textarea', {id: 'cuD'}); desc.value = k.description;
    const loss = h('select', {id: 'cuE'}, h('option', {value: '', text: '— Bağlanmadı —'}), losses.map(e => h('option', {value: e.id, text: `${e.code} · ${e.title}`, selected: e.id === k.loss_event_id})));
    const ref = h('input', {id: 'cuR', value: k.external_ref || '', placeholder: 'ör. INC0012345'});
    const fromPlan = new Set(k.bias.filter(b => b.source === 'plan').map(b => b.id));
    const box = checklist(bias.filter(b => !fromPlan.has(b.id)), k.bias.filter(b => b.source === 'manual').map(b => b.id), {label: biaLabel});
    Modal.open('Krizi güncelle: ' + k.code, h('div', {},
      h('p', {class: 'intro', text: open ? 'Lider devri, önem ve durum değişikliği günlüğe kendiliğinden yazılır; yeni lidere bildirim gider. Planlardan gelen BİA\'lar burada değişmez.' : 'Kapanmış krizde yalnızca kayıp olayı ve ITSM kaydı bağlanır (olay sonrası kayıp hesabı).'}),
      open ? h('div', {class: 'formgrid'}, field('cuL', 'Kriz lideri', lead), field('cuS', 'Önem', sev)) : null,
      open ? field('cuD', 'Durum', desc) : null,
      h('div', {class: 'formgrid'}, hasModule('risks') ? field('cuE', 'Kayıp olayı', loss) : null, field('cuR', 'ITSM / olay kaydı numarası', ref)),
      open ? h('div', {class: 'field'}, 'Plan dışında etkilenen süreçler (onaylı BİA)', box.node) : null), [
      btn('Vazgeç', () => Modal.close(), 'secondary'),
      btn('Kaydet', async () => {
        const body = {external_ref: ref.value.trim() || null};
        if (hasModule('risks')) body.loss_event_id = loss.value ? Number(loss.value) : null;
        if (open) Object.assign(body, {commander: lead.value.trim(), severity: sev.value, description: desc.value.trim(), bia_ids: box.value()});
        await post(`bc_incidents/${k.id}/update`, body); Modal.close(); toast('Kriz güncellendi'); reload();
      })], true);
  };
  const addTask = async () => {
    await ensurePeople();
    const action = h('textarea', {id: 'ctA', placeholder: 'Yapılacak iş'}); const who = h('input', {id: 'ctR', list: 'peopleList', autocomplete: 'off', placeholder: 'Kullanıcı veya ekip adı'});
    const phase = h('select', {id: 'ctP'}, PH.map(v => h('option', {value: v, text: META.option('bc_incident_tasks', 'phase', v), selected: v === 'response'})));
    const minutes = h('input', {id: 'ctM', type: 'number', min: '0', step: '1', placeholder: 'dakika'});
    Modal.open('Plan dışı görev ekle', h('div', {}, h('p', {class: 'intro', text: 'Görev günlüğe yazılır; sorumlu bir kullanıcıysa atama bildirimi gider. Hedef zamanı şimdi + hedef süredir; aşılırsa sorumluya ve kriz liderine uyarı gider.'}),
      field('ctA', 'Görev', action), h('div', {class: 'formgrid'}, field('ctR', 'Sorumlu', who), field('ctP', 'Aşama', phase), field('ctM', 'Hedef süre (dakika)', minutes))), [
      btn('Vazgeç', () => Modal.close(), 'secondary'),
      btn('Görevi ekle', async () => {
        await post(`bc_incidents/${k.id}/tasks`, {action: action.value.trim(), responsible: who.value.trim(), phase: phase.value, target_minutes: minutes.value === '' ? null : Number(minutes.value)});
        Modal.close(); toast('Görev eklendi'); reload();
      })]);
  };
  const reassign = async t => {
    await ensurePeople();
    const who = h('input', {id: 'caR', list: 'peopleList', autocomplete: 'off', placeholder: 'Kullanıcı veya ekip adı'}); const note = h('textarea', {id: 'caN', placeholder: 'Neden (isteğe bağlı)'});
    Modal.open('Görevi yeniden ata', h('div', {}, h('p', {class: 'intro', text: `${t.action} — şimdiki sorumlu: ${t.responsible || '—'}. Atama günlüğe yazılır; yeni sorumlu kullanıcıysa bildirim alır.`}),
      field('caR', 'Yeni sorumlu', who), field('caN', 'Not', note)), [
      btn('Vazgeç', () => Modal.close(), 'secondary'),
      btn('Ata', async () => { await post(`bc_incident_tasks/${t.id}/assign`, {responsible: who.value.trim(), note: note.value.trim()}); Modal.close(); toast('Görev yeniden atandı'); reload(); })]);
  };
  setPage(`${k.code} · ${k.title}`, `Lider: ${k.commander_name || k.commander} · ilan ${fmt.datetime(k.declared_at)} · ${span(k.progress.elapsed_minutes)}`, [
    open && team && k.status === 'active' ? btn('Normale dönüşe geç', () => post(`bc_incidents/${k.id}/transition`, {status: 'recovering'}).then(reload), 'secondary') : null,
    open && team && k.status === 'recovering' ? btn('Yeniden etkin', () => confirmDialog('Kriz yeniden etkin olsun mu?', 'Hizmet yeniden kesildiyse kullanın. Kurtarma zamanı silinir ve RTO geri sayımı sürer; önceki kurtarma anı günlükte kalır.', 'Yeniden etkin', 'danger')
      .then(ok => ok && post(`bc_incidents/${k.id}/transition`, {status: 'active'}).then(reload)), 'secondary') : null,
    open && team ? btn('+ Görev', addTask, 'secondary') : null,
    team ? btn(open ? 'Güncelle' : 'Kayıp olayı / ITSM kaydı', edit, 'secondary') : null,
    open && team ? btn('Krizi kapat', () => {
      const sum = h('textarea', {id: 'ckS', placeholder: 'Olay sonrası rapor: zaman çizelgesi, etki, kök neden, kurtarma'}); const les = h('textarea', {id: 'ckL', placeholder: 'Alınan dersler ve iyileştirmeler'});
      Modal.open('Krizi kapat', h('div', {}, h('p', {class: 'intro', text: 'Devreye alınan her plan için ayrı bir "gerçek olay" tatbikat kaydı açılır; alınan dersler planın gözden geçirilmesine girdi olur. Gerçekleşen kurtarma süresi ilandan normale dönüşe kadardır' + (k.recovered_at ? '.' : '; normale dönüşe geçilmediği için kapanış anı esas alınır.')}),
        field('ckS', 'Olay sonrası rapor', sum), field('ckL', 'Alınan dersler', les)), [
        btn('Vazgeç', () => Modal.close(), 'secondary'), btn('Kapat', async () => { await post(`bc_incidents/${k.id}/transition`, {status: 'closed', summary: sum.value.trim(), lessons_learned: les.value.trim()}); Modal.close(); reload(); })]);
    }, 'danger') : null,
    canManage && !open ? btn('Yeni kriz ilan et', declare, 'secondary') : null]);
  const phases = PH.map(ph => {
    const tasks = k.tasks.filter(t => t.phase === ph); if (!tasks.length) return null;
    return panel(META.option('bc_incident_tasks', 'phase', ph), h('ul', {class: 'mini crisis-tasks'}, tasks.map(t => {
      const mine = ([S.me.username, S.me.display_name].includes(t.responsible) && META.can('write')) || team;
      const pending = ['todo', 'doing'].includes(t.status);
      const lateText = t.overdue_minutes ? pill(pending ? `${span(t.overdue_minutes)} gecikti` : `${span(t.overdue_minutes)} geç tamamlandı`, pending ? 'bad' : 'warn') : null;
      return h('li', {class: 'task ' + t.status}, h('div', {class: 'test-head'}, h('strong', {text: t.action}), h('span', {class: 'chips'}, lateText, display('bc_incident_tasks', 'status', t.status))),
        h('span', {class: 'cell-sub', text: [personName(t.responsible), t.target_minutes !== null ? `hedef ${t.target_minutes} dk` : null, t.due_at ? 'hedef zamanı ' + fmt.datetime(t.due_at) : null,
          t.plan_code || 'plan dışı görev', t.done_by ? `${t.done_by} · ${fmt.datetime(t.done_at)}` : null, t.note].filter(Boolean).join(' · ')}),
        open && mine ? h('div', {class: 'toolbar'}, t.status === 'todo' ? btn('Başladım', () => post(`bc_incident_tasks/${t.id}/status`, {status: 'doing'}).then(reload), 'ghost small') : null,
          t.status !== 'done' ? btn('Tamamlandı', () => post(`bc_incident_tasks/${t.id}/status`, {status: 'done'}).then(reload), 'ghost small') : null,
          t.status !== 'skipped' && t.status !== 'done' ? btn('Atla', () => transition('Görevi atla', 'Neden atlandığını yazın.', 'Gerekçe', 'Atla', note => post(`bc_incident_tasks/${t.id}/status`, {status: 'skipped', note}).then(reload)), 'ghost small') : null,
          team && pending ? btn('Yeniden ata', () => reassign(t), 'ghost small') : null) : null);
    })));
  }).filter(Boolean);
  // BCM-AN-32: etkilenen BİA'lar ve RTO geri sayımı (ilandan itibaren; kurtarma anında durur)
  const countdown = b => b.remaining_minutes === null ? pill('RTO tanımsız', 'neutral') : b.remaining_minutes >= 0
    ? pill(`RTO'ya ${span(b.remaining_minutes)}`, b.remaining_minutes < 60 ? 'warn' : 'neutral') : pill(`RTO ${span(-b.remaining_minutes)} aşıldı`, 'bad');
  const biaPanel = panel(`Etkilenen süreçler (${k.bias.length})`, k.bias.length ? h('ul', {class: 'mini'}, k.bias.map(b => h('li', {class: 'link', tabindex: '0', onclick: () => openRecord('bias', b.id)},
    h('div', {class: 'test-head'}, h('strong', {text: `${b.code} · ${b.title}`}), countdown(b)),
    h('span', {class: 'cell-sub', text: [b.process_name, b.rto_hours !== null ? 'RTO ' + hours(b.rto_hours) : null, b.mtpd_hours !== null ? 'MTPD ' + hours(b.mtpd_hours) : null, b.source === 'manual' ? 'elle eklendi' : 'plandan'].filter(Boolean).join(' · ')}))))
    : h('div', {class: 'muted small', text: 'Etkilenen BİA yok. Planların BİA\'sı yoksa "Güncelle" ile ekleyin.'}), null, k.recovered_at ? 'geri sayım kurtarma anında durdu' : 'ilandan itibaren');
  const text = h('textarea', {id: 'clText', placeholder: 'Karar, iletişim veya durum notu…'}); const kind = h('select', {id: 'clKind', class: 'compact', 'aria-label': 'Kayıt türü'}, ['decision', 'communication', 'update'].map(v => h('option', {value: v, text: META.option('bc_incident_log', 'kind', v)})));
  const audience = h('select', {id: 'clAud', class: 'compact hidden', 'aria-label': 'Hedef kitle'}, h('option', {value: '', text: 'Hedef kitle…'}),
    META.field('bc_incident_log', 'audience').options.map(o => h('option', {value: o.value, text: o.label})));
  kind.addEventListener('change', () => audience.classList.toggle('hidden', kind.value !== 'communication'));
  const links = [k.company_id ? h('span', {class: 'chip', text: 'Şirket: ' + titleOf(refRecord('companies', k.company_id))}) : null,
    k.external_ref ? h('span', {class: 'chip', text: 'ITSM: ' + k.external_ref}) : null,
    k.loss_event ? h('a', {class: 'chip', href: '#/r/loss_events/' + k.loss_event.id, text: `Kayıp olayı: ${k.loss_event.code}`}) : null].filter(Boolean);
  content(
    h('div', {class: 'notice ' + (open ? 'bad' : ''), text: k.description}),
    links.length ? h('div', {class: 'chips'}, links) : null,
    statStrip([['Durum', META.option('bc_incidents', 'status', k.status), open ? 'bad' : 'good'], ['Görev', `${k.progress.done}/${k.progress.total}`], ['İlerleme', fmt.pct(k.progress.pct)],
      open ? ['Geciken görev', k.progress.overdue, k.progress.overdue ? 'bad' : 'good'] : null,
      ['Kurtarma', k.recovered_at ? span(k.progress.recovery_minutes) : 'Sürüyor', k.recovered_at ? '' : 'warn'], ['Planlar', k.plans.map(p => p.code).join(', ') || '—']]),
    k.summary ? panel('Olay sonrası rapor', h('div', {}, kv([['Özet', k.summary], ['Alınan dersler', k.lessons_learned]]),
      section('Gerçek olay tatbikatları (plan bazında)', k.plans.some(p => p.exercise_id) ? h('ul', {class: 'mini'}, k.plans.filter(p => p.exercise_id).map(p => h('li', {class: 'link', onclick: () => openRecord('bc_exercises', p.exercise_id)},
        h('strong', {text: `${p.exercise_code} · ${p.code} ${p.title}`}),
        h('span', {class: 'cell-sub', text: `Hedef ${p.target_recovery_minutes ?? '—'} dk · gerçekleşen ${p.achieved_recovery_minutes ?? '—'} dk`}),
        h('div', {class: 'chips'}, p.exercise_outcome ? display('bc_exercises', 'outcome', p.exercise_outcome) : null)))) : h('div', {class: 'muted small', text: 'Plan devreye alınmadığı için tatbikat kaydı açılmadı.'})))) : null,
    h('div', {class: 'grid two crisis'}, h('div', {}, phases.length ? phases : empty('Görev yok', 'Plan seçilmeden ilan edildi; "+ Görev" ile plan dışı görev ekleyin veya günlüğü kullanın.')),
      h('div', {}, biaPanel,
        panel('Kriz günlüğü', h('div', {}, open && META.can('write') ? h('div', {class: 'log-form'}, kind, audience, text, btn('Ekle', async () => {
          if (!text.value.trim()) return;
          if (kind.value === 'communication' && !audience.value) { audience.focus(); throw new Error('İletişim kaydında hedef kitleyi seçin'); }
          await post(`bc_incidents/${k.id}/log`, {kind: kind.value, text: text.value.trim(), audience: kind.value === 'communication' ? audience.value : null}); reload();
        }, 'small')) : null,
          h('ul', {class: 'timeline'}, k.log.map(l => h('li', {}, h('div', {class: 'chips'}, pill(META.option('bc_incident_log', 'kind', l.kind), {decision: 'purple', communication: 'warn', status: 'bad'}[l.kind] || 'neutral'),
            l.audience ? h('span', {class: 'chip', text: 'Hedef kitle: ' + META.option('bc_incident_log', 'audience', l.audience)}) : null,
            h('span', {class: 'muted small', text: `${fmt.datetime(l.logged_at)} · ${personName(l.author)}`})), h('div', {class: 'small', text: l.text})))))))));
};

// ------------------------------------------------------------------ DÖF → ServiceNow
function serviceNowSection(a, reload) {
  if (!hasModule('cmdb')) return null;
  return section('ServiceNow', a.external_number ? h('div', {}, kv([['Görev no', a.external_number], ['Durum', a.external_status], ['Eşitleme', fmt.datetime(a.external_synced_at)]]),
    btn('Durumu güncelle', async () => { await api(`grc_actions/${a.id}/servicenow/refresh`, {method: 'POST', body: {}}); reload(); }, 'ghost small')) :
    h('div', {}, h('div', {class: 'muted small', text: 'Bu faaliyet ServiceNow\'da açılmadı. (Görev eşlemesi Politika Parametreleri ekranındaki servicenow.tasks ile açılır.)'}),
      canWrite('grc_actions') ? btn('ServiceNow\'da görev aç', async () => { const r = await api(`grc_actions/${a.id}/servicenow`, {method: 'POST', body: {}}); toast('ServiceNow görevi: ' + r.external_number); reload(); }, 'ghost small') : null));
}
