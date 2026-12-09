'use strict';
/* GRC platformu ekranları: genel bakış, İşlerim, GRC takvimi, sağlık kontrolü, risk / süreklilik / CMDB panoları,
   süreç haritası, ilişki haritası, komut paleti ve BİA, plan, tatbikat, doküman, CI, KRİ, dönem, süreç, hedef, madde
   detayları. app.js yardımcılarını kullanır; dış kütüphane yok, satır içi stil yok (CSP). */

// ------------------------------------------------------------------ ortak parçalar
const hasModule = m => S.meta.modules.includes(m);
const canWrite = res => !!META.def(res)?.can_write;
async function maybe(promise) { try { return await promise; } catch (e) { return null; } }
function iso(d) { return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; }
function addDays(d, n) { const x = new Date(d); x.setDate(x.getDate() + n); return x; }
function parseDay(v) { return new Date(String(v).slice(0, 10) + 'T00:00:00'); }
function levelOf(score, bounds) {
  if (score === null || score === undefined) return null;
  const b = bounds || {low: 4, medium: 9, high: 15, critical: 25};
  return score <= b.low ? 'low' : score <= b.medium ? 'medium' : score <= b.high ? 'high' : 'critical';
}
function levelPill(level) { return level ? pill(META.option('supplier_risks', 'risk_level', level), 'level-' + level) : pill('Değerlendirilmedi', 'neutral'); }
function sizeText(n) { if (n === null || n === undefined) return '—'; return n < 1024 ? `${n} bayt` : n < 1048576 ? `${fmt.num(n / 1024, 1)} KB` : `${fmt.num(n / 1048576, 1)} MB`; }
function late(d) { return d && String(d).slice(0, 10) < today(); }
function dueText(d) {
  if (!d) return '';
  const days = Math.round((parseDay(d) - parseDay(today())) / 86400000);
  return days === 0 ? 'bugün' : days < 0 ? `${-days} gün gecikti` : `${days} gün kaldı`;
}
function openAny(resource, id) {
  if (resource === 'audits') return Router.go('audit/' + id);
  if (resource === 'survey_campaigns') return Router.go('surveys/' + id);
  return openRecord(resource, id);
}
/** Kayıt listesi (detay panellerinde): her satır kaydı açar. */
function recordList(res, items, {sub, chips, none = 'Kayıt yok', open, actions} = {}) {
  if (!items || !items.length) return h('div', {class: 'muted small', text: none});
  return h('ul', {class: 'mini'}, items.map(it => {
    // satır düğmeleri (ör. Kaldır, Düzenle) satırı açmaz
    const bar = actions ? h('div', {class: 'row-buttons', onclick: e => e.stopPropagation(), onkeydown: e => e.stopPropagation()}, actions(it)) : null;
    const li = h('li', {class: 'link', tabindex: '0'}, h('strong', {text: [it.code, it.name || it.title].filter(Boolean).join(' · ')}),
      sub ? h('span', {class: 'cell-sub', text: sub(it)}) : null, chips ? h('div', {class: 'chips'}, chips(it)) : null, bar);
    const go = () => (open ? open(it) : it.resource === 'policies' ? Router.go('r/policies') : openRecord(it.resource || res, it.id));
    li.addEventListener('click', go); li.addEventListener('keydown', e => { if (e.key === 'Enter') go(); });
    return li;
  }));
}
function pickMany(title, items, selected, {label = titleOf, group, intro} = {}) {
  return new Promise(resolve => {
    const box = checklist(items, selected, {label, group});
    Modal.open(title, h('div', {}, intro ? h('p', {class: 'intro', text: intro}) : null, box.node), [
      btn('Vazgeç', () => { Modal.close(); resolve(null); }, 'secondary'),
      btn('Kaydet', () => { const v = box.value(); Modal.close(); resolve(v); })], true);
  });
}
function statStrip(items) {
  return h('div', {class: 'stat-strip'}, items.filter(Boolean).map(([label, value, cls]) =>
    h('div', {class: 'stat ' + (cls || '')}, h('span', {class: 'stat-value', text: value}), h('span', {class: 'stat-label', text: label}))));
}
function panel(title, body, action, sub) {
  return h('div', {class: 'panel'}, h('div', {class: 'panel-title'}, h('h3', {}, title, sub ? h('span', {class: 'sub', text: '  ' + sub}) : null), action || null), body);
}
function heatMap(heat, bounds, onclick, caption) {
  const grid = h('div', {class: 'heat', role: 'grid', 'aria-label': 'Risk ısı haritası'});
  for (let l = 5; l >= 1; l--) {
    grid.append(h('span', {class: 'ax', text: l}));
    for (let i = 1; i <= 5; i++) {
      const n = heat[l - 1][i - 1]; const level = levelOf(l * i, bounds);
      const cell = h(onclick && n ? 'button' : 'span', {class: `cell l-${level}${n ? '' : ' zero'}`, type: onclick && n ? 'button' : null,
        title: `Olasılık ${l} × etki ${i} = ${l * i}: ${n} risk`, text: n || '·'});
      if (onclick && n) cell.addEventListener('click', () => onclick(l, i));
      grid.append(cell);
    }
  }
  grid.append(h('span'));
  for (let i = 1; i <= 5; i++) grid.append(h('span', {class: 'ax', text: i}));
  return h('div', {}, grid, h('div', {class: 'heat-caption', text: caption || 'Dikey: olasılık · yatay: etki (içsel risk). Hücreye tıklayarak riskleri listeleyin.'}));
}
function sparkline(values, {amber, red, direction = 'higher_worse', width = 460, height = 120} = {}) {
  const pts = values.filter(v => v.value !== null && v.value !== undefined);
  if (!pts.length) return h('div', {class: 'muted small', text: 'Ölçüm yok'});
  const all = pts.map(p => Number(p.value)).concat([amber, red].filter(x => x !== undefined && x !== null).map(Number));
  let lo = Math.min(...all), hi = Math.max(...all); if (hi === lo) { hi += 1; lo -= 1; }
  const pad = (hi - lo) * 0.12; lo -= pad; hi += pad;
  const x = i => 30 + (pts.length === 1 ? (width - 40) / 2 : i * (width - 40) / (pts.length - 1));
  const y = v => 10 + (height - 30) * (1 - (v - lo) / (hi - lo));
  const svg = s('svg', {class: 'chart spark', viewBox: `0 0 ${width} ${height}`, role: 'img', 'aria-label': pts.map(p => `${fmt.date(p.period)}: ${p.value}`).join(', ')});
  for (const [v, cls, text] of [[amber, 'th-amber', 'sarı'], [red, 'th-red', 'kırmızı']]) {
    if (v === undefined || v === null) continue;
    svg.append(s('line', {x1: 26, x2: width - 6, y1: y(v), y2: y(v), class: cls}), s('text', {x: width - 8, y: y(v) - 4, 'text-anchor': 'end', class: 'th-label'}, `${text} ${fmt.num(v, 2)}`));
  }
  svg.append(s('polyline', {points: pts.map((p, i) => `${x(i)},${y(Number(p.value))}`).join(' '), class: 'spark-line'}));
  pts.forEach((p, i) => svg.append(s('circle', {cx: x(i), cy: y(Number(p.value)), r: 3.5, class: 'spark-dot s-' + (p.status || 'none')},
    s('title', {}, `${fmt.date(p.period)}: ${fmt.num(p.value, 2)}`))));
  svg.append(s('text', {x: 30, y: height - 4, class: 'th-label'}, fmt.date(pts[0].period)),
    s('text', {x: width - 10, y: height - 4, 'text-anchor': 'end', class: 'th-label'}, fmt.date(pts[pts.length - 1].period)));
  return svg;
}
const KRI_TONE = {green: 'good', amber: 'warn', red: 'bad'};
function nextPeriod(last) {           // ölçüm dönemi ayın ilk günü; bu ay ölçüldüyse sonraki ay önerilir
  const month = today().slice(0, 8) + '01';
  if (!last || String(last).slice(0, 10) < month) return month;
  const d = parseDay(String(last).slice(0, 10)); return iso(new Date(d.getFullYear(), d.getMonth() + 1, 1));
}
const KRI_TEXT = {green: 'Yeşil', amber: 'Sarı', red: 'Kırmızı'};

// ------------------------------------------------------------------ genel bakış (yönetici özeti)
PAGES.home = async function overview() {
  if (S.me.external) { Router.go('r/audits'); return; }       // dış denetçi: yalnızca atanmış denetimler
  setPage('Genel Bakış', 'Risk, uyum, iş sürekliliği, doküman, varlık ve tedarikçi alanlarının tek ekranda özeti. Kartlar ilgili ekranı açar.');
  content(h('div', {class: 'empty', text: 'Yükleniyor…'}));
  const start = today(); const end = today(30);
  const [sum, risk, grc, bcm, docs, cmdb, health, work, cal] = await Promise.all([
    hasModule('dashboard') ? maybe(api('dashboard/summary')) : null, hasModule('risks') ? maybe(api('risks/overview')) : null,
    hasModule('grc') ? maybe(api('grc/overview')) : null, hasModule('continuity') ? maybe(api('bcm/overview')) : null,
    hasModule('documents') ? maybe(api('documents-overview')) : null, hasModule('cmdb') ? maybe(api('cmdb/status')) : null,
    hasModule('insights') ? maybe(api('health-check')) : null, hasModule('insights') ? maybe(api('my-work')) : null,
    hasModule('insights') ? maybe(api(`calendar?from=${start}&to=${end}`)) : null]);
  const hour = new Date().getHours(); const name = (S.me.display_name || S.me.username).split(' ')[0];
  const hero = h('div', {class: 'hero'},
    h('div', {class: 'hero-text'}, h('div', {class: 'hero-kicker', text: new Date().toLocaleDateString(TR, {weekday: 'long', day: 'numeric', month: 'long', year: 'numeric'})}),
      h('h2', {text: `${hour < 12 ? 'Günaydın' : hour < 18 ? 'İyi günler' : 'İyi akşamlar'}, ${name}`}),
      h('p', {text: work ? (work.total ? `Size atanmış ${work.total} açık iş var${work.overdue ? `, ${work.overdue} tanesinin tarihi geçti` : ''}.` : 'Size atanmış açık iş yok.') : 'Kurumun GRC durumunun özeti aşağıda.'}),
      h('div', {class: 'filters'}, work ? btn('İşlerim', () => Router.go('my-work'), '') : null, hasModule('insights') ? btn('GRC takvimi', () => Router.go('calendar'), 'secondary') : null,
        btn('Hızlı arama  Ctrl K', () => openPalette(), 'secondary'))),
    health ? h('button', {type: 'button', class: 'hero-score', onclick: () => Router.go('health'), title: 'GRC sağlık kontrolünü aç'},
      gauge(health.score, 'GRC sağlık puanı', {good: 80, mid: 55, sub: `${health.checks.filter(c => c.count).length} kontrolde iyileştirme alanı`})) : null);
  const blocks = [hero];
  const domain = (title, cards) => { const c = cards.filter(Boolean); if (c.length) blocks.push(h('div', {class: 'domain', text: title}), h('div', {class: 'cards'}, c)); };
  if (risk) {
    const high = (risk.levels.high || 0) + (risk.levels.critical || 0); const red = (risk.kri.find(k => k.key === 'red') || {}).count || 0;
    domain('Kurumsal risk', [
      metric('Açık risk', fmt.num(risk.total, 0), `${risk.by_company.length} şirket · ${risk.opportunities} fırsat`, '', () => Router.go('risk')),
      metric('Yüksek ve kritik', fmt.num(high, 0), `${risk.levels.critical || 0} kritik seviyede`, high ? 'bad' : 'good', () => Router.go('r/supplier_risks?risk_level=critical')),
      metric('İştah üstü', fmt.num(risk.above_appetite, 0), `${risk.unassessed} risk değerlendirilmedi`, risk.above_appetite ? 'bad' : 'good', () => Router.go('risk')),
      metric('Kırmızı KRİ', fmt.num(red, 0), `${risk.actions_overdue} işleme faaliyeti gecikti`, red ? 'bad' : 'good', () => Router.go('r/kris?last_status=red'))]);
  }
  if (grc) domain('Uyum ve denetim', [
    metric('Kontrol başarı oranı', fmt.pct(grc.controls.pass_pct), `${grc.controls.completed} test · ${grc.controls.overdue_tests} gecikmiş`,
      grc.controls.pass_pct === null ? '' : grc.controls.pass_pct >= 85 ? 'good' : grc.controls.pass_pct >= 60 ? 'warn' : 'bad', () => Router.go('compliance')),
    metric('Açık bulgu', fmt.num(grc.findings_open, 0), `${grc.findings_overdue} hedef tarihi geçmiş`, grc.findings_open ? 'warn' : 'good', () => Router.go('r/findings')),
    metric('Geciken DÖF', fmt.num(grc.actions_overdue, 0), `${grc.actions_validation} etkinlik doğrulaması bekliyor`, grc.actions_overdue ? 'bad' : 'good', () => Router.go('r/grc_actions')),
    metric('Süren denetim', fmt.num(grc.audits_active.filter(x => x.status === 'in_progress').length, 0), `${grc.audits_active.length} planlı veya süren`, '', () => Router.go('r/audits'))]);
  if (bcm) domain('İş sürekliliği', [
    metric('BİA kapsamı', fmt.pct(bcm.coverage_pct), `${bcm.processes_with_bia} / ${bcm.processes} ana süreç`, bcm.coverage_pct >= 80 ? 'good' : bcm.coverage_pct >= 40 ? 'warn' : 'bad', () => Router.go('bcm')),
    metric('Tatbikatı geciken plan', fmt.num(bcm.plans_not_exercised.length, 0), `Son ${bcm.exercise_months} ayda tatbikat yok`, bcm.plans_not_exercised.length ? 'warn' : 'good', () => Router.go('bcm')),
    metric('RTO açığı', fmt.num(bcm.rto_gaps.length, 0), 'Tatbikatta hedef süre aşıldı', bcm.rto_gaps.length ? 'bad' : 'good', () => Router.go('r/bc_exercises?status=completed')),
    metric('Yaklaşan tatbikat', fmt.num(bcm.exercises_planned.length, 0), bcm.exercises_planned[0] ? `İlki ${fmt.date(bcm.exercises_planned[0].planned_date)}` : 'Planlı tatbikat yok', '', () => Router.go('r/bc_exercises?status=planned'))]);
  const docCount = docs ? Object.fromEntries(docs.by_status.map(x => [x.key, x.count])) : {};
  const exposures = cmdb ? cmdb.exposures.reduce((a, x) => a + x.count, 0) : 0;
  domain('Doküman ve varlık', [
    docs ? metric('Yürürlükteki doküman', fmt.num(docCount.published || 0, 0), `${docCount.draft || 0} taslak · ${(docCount.in_check || 0) + (docCount.in_review || 0)} kontrol / onayda`, '', () => Router.go('r/documents?status=published')) : null,
    docs ? metric('Gözden geçirmesi geçen', fmt.num(docs.review_overdue.length, 0), 'ISO 9001 7.5.2 gözden geçirme', docs.review_overdue.length ? 'warn' : 'good', () => Router.go(`r/documents?status=published&review_date__lte=${today(-1)}`)) : null,
    cmdb ? metric('Konfigürasyon öğesi', fmt.num(cmdb.total, 0), cmdb.servicenow.configured ? 'ServiceNow bağlı' : 'ServiceNow bağlantısı yapılandırılmadı', '', () => Router.go('cmdb')) : null,
    cmdb ? metric('Açık CI maruziyeti', fmt.num(exposures, 0), 'Destek dışı, yama, yeniden başlatma', exposures ? 'bad' : 'good', () => Router.go('r/ci_exposures?status=open')) : null]);
  if (sum) {
    const tier = Object.fromEntries(sum.suppliers.by_tier.map(x => [x.key, x.count]));
    domain('Tedarikçi yönetimi', [
      metric('Tedarikçiler', fmt.num(sum.suppliers.total, 0), `${tier.critical || 0} kritik · ${tier.important || 0} önemli`, '', () => Router.go('r/suppliers')),
      metric('Süresi dolmak üzere sözleşme', fmt.num(sum.contracts.ending, 0),
        `İhbar son gününe ${sum.contracts.warning_days} gün kala` + (sum.contracts.expired_open ? ` · ${sum.contracts.expired_open} bitişi geçmiş` : ''),
        sum.contracts.expired_open ? 'bad' : sum.contracts.ending ? 'warn' : 'good', () => Router.go('r/contracts?status=expiring')),
      sum.sla_90d ? metric('SLA başarısı (son 3 ay)', sum.sla_90d.rate === null ? '—' : fmt.pct(sum.sla_90d.rate), `${sum.sla_90d.met} / ${sum.sla_90d.total} ölçüm`,
        sum.sla_90d.rate === null ? '' : sum.sla_90d.rate >= (sum.sla_90d.thresholds?.good ?? 95) ? 'good' : sum.sla_90d.rate >= (sum.sla_90d.thresholds?.warn ?? 85) ? 'warn' : 'bad', () => Router.go('r/sla_measurements')) : null,
      metric('Sahibi olmayan tedarikçi', fmt.num(sum.suppliers.without_owner, 0), 'İlişki sahibi atanmalı', sum.suppliers.without_owner ? 'warn' : 'good', () => Router.go('r/suppliers?owner__null=1&status=active'))]);
  }
  const upcoming = cal ? cal.events.filter(e => (e.start || '') >= start).sort((a, b) => a.start.localeCompare(b.start)).slice(0, 9) : [];
  const agendaPanel = cal ? panel('Önümüzdeki 30 gün', upcoming.length ? h('ul', {class: 'agenda'}, upcoming.map(e => h('li', {onclick: () => openAny(e.resource, e.id)},
    h('span', {class: 'date', text: fmt.date(e.start)}), h('span', {}, h('i', {class: 'dot t-' + e.type}), e.title), h('span', {class: 'muted small', text: e.type_label}))))
    : empty('Yaklaşan iş yok', ''), btn('Takvim', () => Router.go('calendar'), 'ghost small')) : null;
  const checks = health ? health.checks.filter(c => c.count).slice(0, 7) : [];
  const healthPanel = health ? panel('Öncelikli iyileştirme alanları', checks.length ? h('ul', {class: 'attention'}, checks.map(c => h('li', {},
    h('span', {}, h('span', {class: `sevc sevc-${c.severity}`, text: c.count}), ' ', c.title), h('a', {href: '#/health?open=' + c.key, class: 'btn ghost small', text: 'Aç →'}))))
    : h('div', {class: 'notice success', text: 'Sağlık kontrollerinde açık konu yok.'}), btn('Tümü', () => Router.go('health'), 'ghost small')) : null;
  if (agendaPanel || healthPanel) blocks.push(h('div', {class: 'grid two'}, agendaPanel, healthPanel));
  if (risk) blocks.push(h('div', {class: 'grid two'},
    panel('Risk ısı haritası', heatMap(risk.heat, risk.level_bounds, (l, i) => Router.go(`r/supplier_risks?likelihood=${l}&impact=${i}`)), btn('Risk panosu', () => Router.go('risk'), 'ghost small')),
    panel('Şirket bazında açık risk', barChart(risk.by_company.map(c => ({label: c.name, value: c.count, color: c.kind === 'own' ? 0 : 4, id: c.id})),
      {format: v => fmt.num(v, 0), onclick: item => Router.go('risk?company_id=' + item.id)}), null, 'koyu: kendi şirketlerimiz · mor: müşteriler')));
  content(...blocks);
};

// ------------------------------------------------------------------ İşlerim
const WORK_GROUPS = [
  ['control_tasks', 'Kontrol görevlerim (icra)', 'control_tasks', r => [display('control_tasks', 'status', r.status), h('span', {class: 'chip', text: r.control_code})], 'due_date'],
  ['control_tasks_to_review', 'Onayımı bekleyen kontrol icraları', 'control_tasks', r => [pill(META.option('control_tasks', 'result', r.result), r.result === 'effective' ? 'good' : 'warn'), h('span', {class: 'chip', text: 'İcra eden: ' + (r.performed_by_name || personName(r.performed_by) || '—')})], 'due_date'],
  ['risks', 'Gözden geçirmem gereken riskler', 'supplier_risks', r => [levelPill(r.risk_level), r.last_assessed_at ? null : pill('Değerlendirilmedi', 'warn'), r.needs_reassessment ? pill('Yeniden değerlendirilmeli', 'warn') : null, r.needs_reassessment && r.reassessment_reason ? h('span', {class: 'chip', text: String(r.reassessment_reason).slice(0, 90)}) : null], 'review_date'],
  ['risk_actions', 'Risk işleme faaliyetlerim', 'risk_actions', r => [display('risk_actions', 'status', r.status)], 'due_date'],
  ['risk_actions_to_verify', 'Etkinlik doğrulamamı bekleyen risk faaliyetleri', 'risk_actions', r => [h('span', {class: 'chip', text: 'Sahibi: ' + personName(r.owner)}), h('span', {class: 'chip', text: r.risk_code})], 'due_date'],
  ['kris_overdue', 'Ölçümü geciken göstergelerim', 'kris', r => [pill('Ölçüm gecikti', 'warn'), h('span', {class: 'chip', text: r.risk_code})], 'due_date'],
  ['appetites_to_approve', 'Onayımı bekleyen risk iştahı beyanları', 'risk_appetites', r => [pill(r.status === 'approved' ? 'Değişiklik önerisi' : 'Yeni beyan', 'purple'), h('span', {class: 'chip', text: 'Hazırlayan: ' + personName((r.status === 'approved' ? r.pending_by : r.prepared_by) || '—')})], null],
  ['findings', 'Bana atanmış bulgular', 'findings', r => [display('findings', 'severity', r.severity), display('findings', 'status', r.status)], 'due_date'],
  ['capa', 'Düzeltici faaliyetlerim (DÖF)', 'grc_actions', r => [display('grc_actions', 'status', r.status)], 'due_date'],
  ['capa_validation', 'Etkinlik doğrulaması bekleyen DÖF', 'grc_actions', r => [h('span', {class: 'chip', text: 'Sahibi: ' + personName(r.owner)})], 'due_date'],
  ['documents_to_check', 'Kontrolümü bekleyen dokümanlar', 'documents', r => [h('span', {class: 'chip', text: 'Hazırlayan: ' + personName((r.prepared_by || '—'))})], 'due_date'],
  ['documents_to_approve', 'Onayımı bekleyen dokümanlar', 'documents', r => [h('span', {class: 'chip', text: 'Hazırlayan: ' + personName((r.prepared_by || '—'))}), r.checked_by ? h('span', {class: 'chip', text: 'Kontrol eden: ' + personName(r.checked_by)}) : null], 'due_date'],
  ['documents_to_review', 'Gözden geçirme zamanı gelen dokümanlarım', 'documents', () => [], 'review_date'],
  // K-070: saklama süresi dolan dokümanda imha / süre uzatma kararı (SDV-AN-21) ve süreç gözden geçirmesi (SDV-AN-05)
  ['documents_to_dispose', 'Kararımı bekleyen imha / süre uzatma önerileri', 'documents', r => [pill(r.disposal_action === 'extend' ? `Süre uzatma (+${r.disposal_years} yıl)` : 'İmha önerisi', r.disposal_action === 'extend' ? 'purple' : 'bad'),
    h('span', {class: 'chip', text: 'Öneren: ' + personName(r.disposal_proposed_by || '—')}), h('span', {class: 'chip', text: 'Saklama bitişi ' + fmt.date(r.retain_until)})], null],
  ['processes_to_review', 'Gözden geçirme zamanı gelen süreçlerim', 'processes', () => [], 'review_date'],
  ['bias_to_approve', 'Onay bekleyen İş Etki Analizleri', 'bias', r => [h('span', {class: 'chip', text: 'Sahibi: ' + personName(r.owner)})], null],
  ['bias_to_review', 'Gözden geçirme zamanı gelen BİA\'larım', 'bias', () => [], 'review_date'],
  ['plans_to_review', 'Gözden geçirme zamanı gelen süreklilik planlarım', 'bc_plans', () => [], 'review_date'],
  ['plans_to_approve', 'Onay bekleyen süreklilik planları', 'bc_plans', r => [display('bc_plans', 'plan_type', r.plan_type), h('span', {class: 'chip', text: 'Sahibi: ' + personName(r.owner)})], null],
  ['plans_after_exercise', 'Tatbikat sonrası gözden geçirilecek planlarım', 'bc_plans', r => [pill(META.option('bc_exercises', 'outcome', r.outcome), 'warn'), h('span', {class: 'chip', text: 'Tatbikat: ' + r.exercise_code})], 'due_date'],
  ['evidence_requests', 'Benden istenen kanıtlar', 'evidence_requests', r => [display('evidence_requests', 'status', r.status)], 'due_date'],
  ['finding_responses', 'Yönetim yanıtı beklenen bulgularım', 'findings', r => [display('findings', 'severity', r.severity)], 'due_date'],
  ['crisis_tasks', 'Kriz görevlerim', 'bc_incident_tasks', r => [pill(META.option('bc_incident_tasks', 'phase', r.phase), 'bad'), r.due_at ? h('span', {class: 'chip', text: 'Hedef ' + fmt.datetime(r.due_at)}) : null,
    r.due_at && new Date(r.due_at) < new Date() ? pill('Hedef zamanı geçti', 'bad') : null], null],
  ['breaches', 'Sorumlusu olduğum kişisel veri ihlalleri', 'privacy_breaches', () => [pill('72 saat', 'bad')], null],
  ['rcsa', 'Öz değerlendirme yanıtlarım', 'rcsa_items', r => [pill(META.option('rcsa_items', 'item_type', r.item_type), 'neutral')], 'due_date'],
  ['access_reviews', 'Erişim gözden geçirmelerim', 'access_reviews', r => [h('span', {class: 'chip', text: r.system})], 'due_date'],
  ['platform_access', 'Platform erişim gözden geçirmelerim', 'platform_access_reviews', r => [pill(`${r.pending} hesap karar bekliyor`, r.pending ? 'warn' : 'good')], 'due_date'],
  ['attestations', 'Okundu beyanı bekleyen politikalar', 'attestations', () => [pill('Beyan bekleniyor', 'warn')], 'due_date'],
  ['evidence_to_review', 'İncelememi bekleyen kanıtlar', 'evidence_requests', r => [h('span', {class: 'chip', text: 'Teslim eden: ' + personName((r.submitted_by || r.assignee))})], 'due_date'],
  ['workpapers_to_review', 'Gözden geçirmemi bekleyen çalışma kâğıtları', 'workpapers', r => [h('span', {class: 'chip', text: 'Hazırlayan: ' + personName((r.preparer || '—'))})], null],
  ['exceptions_to_approve', 'Onayımı bekleyen politika istisnaları', 'policy_exceptions', r => [display('policy_exceptions', 'risk_level', r.risk_level)], 'due_date'],
  // K-067 (Bölüm 05): süresi dolan istisnanın kapanış teyidi; incelemedeki / gözden geçirilecek yükümlülükler
  ['exceptions_to_confirm', 'Kapanış teyidimi bekleyen istisnalar', 'policy_exceptions', r => [pill('Süresi doldu, yenilenmedi', 'warn'), r.followup_task_id ? pill('Kontrol görevi açıldı', 'neutral') : null], 'due_date'],
  ['obligation_reviews', 'Gözden geçirmem gereken yükümlülükler', 'obligations', r => [r.applicability === 'under_review' ? pill('Değişiklik incelemesi', 'warn') : pill('Gözden geçirme zamanı', 'neutral')], 'due_date'],
  ['findings_escalated', 'Kararımı bekleyen katılmama yanıtları', 'findings', r => [display('findings', 'severity', r.severity), h('span', {class: 'chip', text: 'Sahip: ' + personName(r.owner || '—')})], null],
  ['glossary_to_approve', 'Onayımı bekleyen sözlük terimleri', 'glossary_terms', r => [pill(r.kind === 'change' ? 'Değişiklik önerisi' : 'Yeni terim', 'purple'), h('span', {class: 'chip', text: 'Öneren: ' + personName((r.proposer || '—'))})], null],
  ['levels_to_approve', 'Onayımı bekleyen kritiklik seviyesi değişiklikleri', 'data_criticality_levels', r => [pill('Dört göz', 'purple'), h('span', {class: 'chip', text: 'Öneren: ' + personName((r.proposer || '—'))})], null],
  ['glossary_returned', 'İade edilen sözlük terimlerim', 'glossary_terms', r => [h('span', {class: 'chip', text: (r.review_note || '').slice(0, 80)})], null],
  ['glossary_review', 'Gözden geçirme zamanı gelen terimlerim', 'glossary_terms', () => [], 'review_date'],
  ['subject_requests', 'İlgili kişi başvurularım (30 gün)', 'subject_requests', r => [display('subject_requests', 'request_type', r.title)], 'due_date'],
  ['data_requests_to_approve', 'Onayımı bekleyen veri talepleri', 'data_requests', r => [h('span', {class: 'chip', text: 'Talep eden: ' + personName((r.requested_by || '—'))})], null],
  ['data_requests_to_fulfill', 'Uygulamamı bekleyen veri talepleri', 'data_requests', () => [pill('Onaylandı', 'good')], null],
  ['data_requests_to_revoke', 'Erişimini geri almam gereken veri talepleri', 'data_requests', r => [pill(late(r.access_until) || r.access_until === today() ? 'Süre doldu' : 'Bitiş yaklaşıyor', late(r.access_until) || r.access_until === today() ? 'bad' : 'warn')], 'access_until'],
  ['activity_reviews', 'Gözden geçirme zamanı gelen işleme faaliyetlerim', 'processing_activities', () => [], 'review_date'],
  ['dpias_to_approve', 'Onayımı bekleyen VKED', 'dpias', () => [], null],
  ['disposals', 'Periyodik imha işlerim', 'disposal_runs', () => [], 'due_date'],
  ['pii_suggestions', 'Kişisel veri keşfi', 'pii_suggestions', () => [pill('Karar bekliyor', 'warn')], null],
  ['dq_failing', 'Başarısız veri kalitesi kurallarım', 'dq_rules', r => [pill(r.last_result === 'error' ? 'Çalışmadı' : 'Başarısız', 'bad'), r.last_message ? h('span', {class: 'chip', text: String(r.last_message).slice(0, 80)}) : null], null],
  ['collectors_attention', 'İlgilenmem gereken toplayıcılar', 'data_collectors', r => [pill(r.state === 'error' ? 'Hata' : r.state === 'overdue' ? 'Gecikti' : 'Uyarı', r.state === 'error' ? 'bad' : 'warn')], null],
  ['dq_to_confirm', 'Teyidimi bekleyen kalite sonuçları', 'dq_rules', r => [pill('Dört göz', 'purple'), h('span', {class: 'chip', text: 'Giren: ' + personName((r.entered_by || '—'))})], null],
  ['ownership_attest', 'Sahipliğini teyit etmem gereken veri alanları', 'data_domains', () => [pill('Dönemsel teyit', 'neutral')], 'due_date'],
  ['impact_responses', 'Yanıtımı bekleyen etki bildirimleri', 'impact_notices', () => [pill('Planlanan veri değişikliği', 'warn')], 'due_date'],
  ['ai_systems', 'Yapay zekâ sistemlerim', 'ai_systems', r => [h('span', {class: 'chip', text: String(r.detail || '').slice(0, 90)})], null],
  ['ai_classifications_to_review', 'Onayımı bekleyen yapay zekâ sınıflandırmaları', 'ai_systems', r => [display('ai_systems', 'risk_class', r.risk_class), h('span', {class: 'chip', text: 'Sınıflandıran: ' + personName((r.classified_by || '—'))})], null],
  ['exercises', 'Yöneteceğim tatbikatlar', 'bc_exercises', () => [], 'planned_date'],
  ['surveys', 'Yanıt bekleyen anketler', 'survey_campaigns', () => [], 'closes_on'],
  // PRF-AN-14 (K-065): performans değerlendirmesinde onay, taslak/iade ve sorumlu olunan tedarikçinin değerlendirme vadesi
  ['reviews_to_approve', 'Onayımı bekleyen performans değerlendirmeleri', 'performance_reviews', r => [display('performance_reviews', 'outcome', r.outcome), h('span', {class: 'chip', text: 'Değerlendiren: ' + personName(r.reviewer)})], null],
  ['reviews_draft', 'Taslak performans değerlendirmelerim', 'performance_reviews', r => [r.return_note ? pill('İade edildi', 'warn') : pill('Taslak', 'neutral'), r.return_note ? h('span', {class: 'chip', text: String(r.return_note).slice(0, 80)}) : null], null],
  ['reviews_due', 'Değerlendirme vadesi gelen tedarikçilerim', 'suppliers', r => [display('suppliers', 'tier', r.tier), r.never ? pill('Hiç değerlendirilmedi', 'warn') : null], 'due_date'],
  ['engagements', 'Gözden geçirmem gereken angajmanlar', 'engagements', r => [display('engagements', 'criticality', r.criticality), r.end_date && r.due_date === r.end_date ? pill('Bitiş yaklaşıyor', 'warn') : pill('Dönemsel gözden geçirme', 'neutral')], 'due_date'],
  ['contracts', 'Bitişi veya ihbar süresi yaklaşan sözleşmeler', 'contracts', r => [h('span', {class: 'chip', text: r.supplier}), r.due_state === 'expired' ? pill('Süresi doldu ' + fmt.date(r.end_date), 'bad')
    : pill('Bitiş ' + fmt.date(r.end_date) + (r.notice_days ? ` · ihbar ${r.notice_days} gün` : ''), 'warn')], 'due_date'],
  ['controls', 'Sahibi olduğum kontroller', 'controls', () => [], null],
];
PAGES['my-work'] = async function myWork() {
  setPage('İşlerim', 'Size atanmış açık işler: riskler, faaliyetler, bulgular, onaylar ve gözden geçirmeler. Tarihi geçenler kırmızıdır.');
  const w = await api('my-work'); S.myWork = w.total; navigation();
  const groups = WORK_GROUPS.filter(([key]) => (w[key] || []).length);
  const strip = statStrip([['Açık iş', fmt.num(w.total, 0)], ['Tarihi geçen', fmt.num(w.overdue, 0), w.overdue ? 'bad' : 'good'],
    ['Onay bekleyen', fmt.num(['control_tasks_to_review', 'risk_actions_to_verify', 'appetites_to_approve', 'documents_to_check', 'documents_to_approve', 'bias_to_approve', 'plans_to_approve', 'capa_validation', 'evidence_to_review', 'workpapers_to_review', 'exceptions_to_approve', 'glossary_to_approve', 'levels_to_approve', 'dq_to_confirm', 'data_requests_to_approve', 'dpias_to_approve', 'ai_classifications_to_review', 'reviews_to_approve', 'documents_to_dispose', 'findings_escalated'].reduce((n, k) => n + (w[k] || []).length, 0), 0)],
    ['Gözden geçirme', fmt.num((w.risks || []).length + (w.documents_to_review || []).length + (w.bias_to_review || []).length + (w.plans_to_review || []).length + (w.plans_after_exercise || []).length + (w.engagements || []).length + (w.activity_reviews || []).length + (w.reviews_due || []).length + (w.processes_to_review || []).length, 0)]]);
  if (!groups.length) { content(strip, empty('Bekleyen işiniz yok', 'Size atanmış açık bir kayıt bulunmuyor.')); return; }
  content(strip, h('div', {class: 'work'}, groups.map(([key, title, res, chips, dateKey]) => panel(title, h('ul', {class: 'mini'}, w[key].map(r => {
    const d = dateKey ? r[dateKey] : null;
    const li = h('li', {class: 'link', tabindex: '0'}, d ? h('span', {class: 'due' + (late(d) ? ' late' : ''), text: fmt.date(d) + ' · ' + dueText(d)}) : null,
      h('strong', {text: [r.code, r.title || r.name].filter(Boolean).join(' · ')}), h('div', {class: 'chips'}, chips(r)));
    const go = () => (res === 'survey_campaigns' ? Router.go('my-surveys') : res === 'attestations' && typeof acknowledgeDialog === 'function' ? acknowledgeDialog(r)
      : res === 'rcsa_items' && typeof rcsaRespond === 'function' ? rcsaRespond(r, render) : res === 'bc_incident_tasks' ? Router.go('crisis/' + r.incident_id)
      : res === 'pii_suggestions' ? Router.go('discovery') : res === 'data_criticality_levels' ? Router.go('glossary/levels')
      : res === 'data_domains' ? Router.go('stewardship') : res === 'impact_notices' ? Router.go('impact/' + r.table_id) : openRecord(res, r.id));
    li.addEventListener('click', go); li.addEventListener('keydown', e => { if (e.key === 'Enter') go(); });
    return li;
  })), null, String(w[key].length)))));
};

// ------------------------------------------------------------------ GRC takvimi
S.calHidden = S.calHidden || new Set();
PAGES.calendar = async function calendarPage(parts, params) {
  const month = /^\d{4}-\d{2}$/.test(params.get('m') || '') ? params.get('m') : today().slice(0, 7);
  const view = params.get('v') === 'list' ? 'list' : 'month';
  const [y, m] = month.split('-').map(Number); const first = new Date(y, m - 1, 1);
  const gridStart = addDays(first, -((first.getDay() + 6) % 7)); const gridEnd = addDays(gridStart, 41);
  const go = (mm, v = view) => Router.go(`calendar?m=${mm}${v === 'list' ? '&v=list' : ''}`);
  const shift = n => { const d = new Date(y, m - 1 + n, 1); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`; };
  setPage('GRC Takvimi', 'Denetimler, tatbikatlar, risk değerlendirme dönemleri, kontrol testleri, gözden geçirmeler ve hedef tarihler tek takvimde.', [
    btn('Bugün', () => go(today().slice(0, 7)), 'secondary'), btn(view === 'list' ? 'Ay görünümü' : 'Liste görünümü', () => go(month, view === 'list' ? 'month' : 'list'), 'secondary')]);
  const data = await api(`calendar?from=${iso(gridStart)}&to=${iso(gridEnd)}`);
  const title = first.toLocaleDateString(TR, {month: 'long', year: 'numeric'});
  // Yalnızca bu dönemde kaydı olan türler etiket olarak görünür; boş türler kalabalık yapmasın.
  const counts = {}; for (const e of data.events) counts[e.type] = (counts[e.type] || 0) + 1;
  const present = data.types.filter(t => counts[t.key]);
  const chips = h('div', {class: 'chips'});
  const drawChips = () => {
    const anyHidden = present.some(t => S.calHidden.has(t.key));
    chips.replaceChildren(...present.map(t => {
      const on = !S.calHidden.has(t.key);
      return h('button', {type: 'button', class: 'chip type-chip' + (on ? ' on' : ''), 'aria-pressed': String(on),
        onclick: () => { if (on) S.calHidden.add(t.key); else S.calHidden.delete(t.key); drawChips(); draw(); }},
        h('i', {class: 'dot t-' + t.key}), `${t.label} (${counts[t.key]})`);
    }), anyHidden ? btn('Tümünü göster', () => { present.forEach(t => S.calHidden.delete(t.key)); drawChips(); draw(); }, 'ghost small') : null);
  };
  drawChips();
  const host = h('div');
  const head = h('div', {class: 'cal-head'}, h('div', {class: 'filters'}, btn('‹', () => go(shift(-1)), 'secondary small', {'aria-label': 'Önceki ay'}),
    h('h2', {text: title.charAt(0).toLocaleUpperCase(TR) + title.slice(1)}), btn('›', () => go(shift(1)), 'secondary small', {'aria-label': 'Sonraki ay'})),
    h('span', {class: 'muted small', text: present.length ? 'Türe göre süzmek için etiketlere tıklayın' : ''}));
  const evButton = (e, suffix = '') => h('button', {type: 'button', class: 'ev t-' + e.type, title: `${e.type_label}: ${e.title}${e.end && e.end !== e.start ? ` (${fmt.date(e.start)} – ${fmt.date(e.end)})` : ''}`,
    onclick: () => openAny(e.resource, e.id)}, e.title + suffix);
  function draw() {
    const events = data.events.filter(e => !S.calHidden.has(e.type));
    if (view === 'list') {
      const inMonth = events.filter(e => (e.start || '').slice(0, 7) === month || (e.end || '').slice(0, 7) === month || ((e.start || '') < month && (e.end || '') > month))
        .sort((a, b) => a.start.localeCompare(b.start));
      host.replaceChildren(inMonth.length ? h('ul', {class: 'agenda'}, inMonth.map(e => h('li', {onclick: () => openAny(e.resource, e.id)},
        h('span', {class: 'date', text: fmt.date(e.start) + (e.end && e.end !== e.start ? ' –' : '')}),
        h('span', {}, h('i', {class: 'dot t-' + e.type}), e.title, e.end && e.end !== e.start ? h('span', {class: 'cell-sub', text: 'Bitiş ' + fmt.date(e.end)}) : null),
        h('span', {class: 'muted small', text: e.type_label})))) : empty('Bu ayda kayıt yok', 'Önceki veya sonraki aya geçin ya da süzgeci değiştirin.'));
      return;
    }
    const byDay = {};
    for (const e of events) {
      const s0 = parseDay(e.start); const e0 = e.end ? parseDay(e.end) : s0; const span = Math.round((e0 - s0) / 86400000);
      const put = (d, suffix) => { const k = iso(d); (byDay[k] = byDay[k] || []).push([e, suffix]); };
      if (span <= 0) put(s0, '');
      else if (span <= 10) for (let i = 0; i <= span; i++) put(addDays(s0, i), i === 0 ? '' : ' (devam)');
      else { put(s0, ' · başlangıç'); put(e0, ' · bitiş'); }
    }
    const cal = h('div', {class: 'cal'}, ['Pzt', 'Sal', 'Çar', 'Per', 'Cum', 'Cmt', 'Paz'].map(d => h('div', {class: 'dow', text: d})));
    for (let i = 0; i < 42; i++) {
      const d = addDays(gridStart, i); const key = iso(d); const items = byDay[key] || [];
      const cell = h('div', {class: 'day' + (d.getMonth() !== m - 1 ? ' other' : '') + (key === today() ? ' today' : '')}, h('span', {class: 'num', text: d.getDate()}));
      items.slice(0, 4).forEach(([e, suffix]) => cell.append(evButton(e, suffix)));
      if (items.length > 4) cell.append(h('button', {type: 'button', class: 'more', text: `+${items.length - 4} daha`, onclick: () =>
        Modal.open(fmt.date(key), h('ul', {class: 'agenda'}, items.map(([e]) => h('li', {onclick: () => { Modal.close(); openAny(e.resource, e.id); }},
          h('span', {class: 'date', text: e.type_label}), h('span', {}, h('i', {class: 'dot t-' + e.type}), e.title), h('span')))))}));
      cal.append(cell);
    }
    host.replaceChildren(h('div', {class: 'cal-scroll'}, cal));
  }
  draw();
  content(h('div', {class: 'panel'}, head, chips, h('br'), host));
};

// ------------------------------------------------------------------ GRC sağlık kontrolü
const SEV_LABEL = {critical: 'Kritik', high: 'Yüksek', medium: 'Orta', low: 'Düşük'};
PAGES.health = async function healthPage(parts, params) {
  setPage('GRC Sağlık Kontrolü', 'Kayıtlar arasındaki ilişkilerin bütünlüğü: kontrolsüz yüksek riskler, BİA\'sı olmayan ana süreçler, eşlenmemiş kontroller, gecikmiş gözden geçirmeler. Her bulgu nedenini ve etkilenen kayıtları gösterir.');
  const d = await api('health-check'); const opened = params.get('open');
  const bySev = sev => d.checks.filter(c => c.count && c.severity === sev).length;
  const summary = h('div', {class: 'grid wide-left'},
    h('div', {class: 'panel'}, h('div', {class: 'health-top'}, gauge(d.score, 'Sağlık puanı', {good: 80, mid: 55, sub: d.weights ? `Ağırlıklar: kritik ${d.weights.critical}, yüksek ${d.weights.high}, orta ${d.weights.medium}, düşük ${d.weights.low}` : 'Ağırlıklı: kritik konular puanı daha çok düşürür'}),
      statStrip([['Kritik', bySev('critical'), bySev('critical') ? 'bad' : ''], ['Yüksek', bySev('high'), bySev('high') ? 'warn' : ''], ['Orta', bySev('medium')],
        ['Temiz', d.checks.filter(c => !c.count).length, 'good']]))),
    h('div', {class: 'panel'}, h('h3', {text: 'Nasıl okunur?'}), h('p', {class: 'intro', text: 'Her satır bir ilişki kuralıdır (ör. "yüksek risk en az bir kontrol veya işleme faaliyetiyle karşılanmalı"). Sayı, kuralı ihlal eden kayıt sayısıdır. Satırı açıp kayıtlara tıklayarak düzeltin; düzelttikçe puan yükselir.'})));
  const list = h('div');
  for (const c of d.checks.slice().sort((a, b) => (!!b.count - !!a.count) || (['critical', 'high', 'medium', 'low'].indexOf(a.severity) - ['critical', 'high', 'medium', 'low'].indexOf(b.severity)))) {
    const items = h('div', {class: 'items' + (opened === c.key && c.count ? '' : ' hidden')},
      c.items.length ? recordList(c.resource, c.items, {sub: it => it.detail || ''}) : null,
      c.count > c.items.length ? h('div', {class: 'muted small', text: `İlk ${c.items.length} kayıt gösteriliyor (toplam ${c.count}).`}) : null,
      c.link ? h('p', {}, h('a', {class: 'btn ghost small', href: '#/' + c.link, text: 'Listede aç →'})) : null);
    const head = h('button', {type: 'button', 'aria-expanded': String(!items.classList.contains('hidden'))},
      h('span', {class: 'count', text: c.count}), h('span', {class: 'check-text'}, h('strong', {text: c.title}), h('div', {class: 'why', text: c.why}),
        c.population ? h('div', {class: 'check-bar'}, progressBar(100 * (c.population - c.count) / c.population),
          h('span', {class: 'small muted', text: `${c.population - c.count} / ${c.population} uygun`})) : null),
      c.count ? pill(SEV_LABEL[c.severity] || c.severity, {critical: 'bad', high: 'warn', medium: 'neutral'}[c.severity] || 'neutral') : pill('Uygun', 'good'));
    head.addEventListener('click', () => { if (!c.count) return; items.classList.toggle('hidden'); head.setAttribute('aria-expanded', String(!items.classList.contains('hidden'))); });
    list.append(h('div', {class: `check sev-${c.severity}${c.count ? '' : ' ok'}`}, head, items));
  }
  // PLT-AN-43: günlük puan geçmişi (zamanlanmış iş Yönetici görünümüyle hesaplar; ekrandaki puan rolünüze göre farklı olabilir)
  const trend = d.history ? h('div', {class: 'panel'}, h('div', {class: 'panel-title'}, h('h3', {text: 'Son 30 gün (kurum geneli)'})),
    d.history.length === 1 ? h('p', {class: 'muted small', text: `İlk günlük puan ${fmt.date(d.history[0].snapshot_date)} tarihinde kaydedildi: ${d.history[0].score}. Eğilim çizgisi ikinci günden itibaren çizilir. Günlük puan her sabah iç otomatik kontrollerle birlikte tüm kayıtlar üzerinden hesaplanır; yukarıdaki puan yalnızca görebildiğiniz kayıtlara göredir.`})
    : d.history.length ? [sparkline(d.history.map(x => ({period: x.snapshot_date, value: x.score, status: x.score >= 80 ? 'green' : x.score >= 55 ? 'amber' : 'red'})), {direction: 'higher_better', height: 110}),
      h('p', {class: 'muted small', text: `Günlük puan her sabah iç otomatik kontrollerle birlikte tüm kayıtlar üzerinden hesaplanır (${d.history.length} gün). Yukarıdaki puan yalnızca görebildiğiniz kayıtlara göredir; ikisi farklı olabilir.`})]
      : h('p', {class: 'muted small', text: 'Henüz günlük puan yok. İlk puan, sabah çalışan iç otomatik kontrol işiyle kaydedilir.'})) : null;
  content(summary, trend, list);
  if (opened) list.querySelector('.items:not(.hidden)')?.scrollIntoView({block: 'center'});
};

// ------------------------------------------------------------------ ürün/hizmet kullanımı (FRM-AN-04)
/** Hangi ürün/hizmeti kimden alıyoruz, hangi birim alıyor, kimler kullanıyor, kime sunuluyor. Ekran ve Excel aynı sorgudan gelir. */
PAGES.usage = async function usagePage(parts, params) {
  const status = params.get('status') || 'open'; const q = (params.get('q') || '').trim();
  const query = `status=${encodeURIComponent(status)}${q ? '&q=' + encodeURIComponent(q) : ''}`;
  setPage('Ürün/hizmet kullanımı', 'Hangi ürün veya hizmeti hangi tedarikçiden, hangi birim alıyor; başka hangi birimler kullanıyor ve kime sunuluyor.',
    [btn('Excel indir', () => download('reports/usage?format=xlsx&' + query, 'urun-hizmet-kullanimi.xlsx'), 'secondary', {title: 'Filtrelenmiş listeyi Excel olarak indir'})]);
  const data = await api('reports/usage?' + query);
  const states = [['open', 'Süren angajmanlar'], ['all', 'Tümü'], ...(META.field('engagements', 'status')?.options || []).map(o => [o.value, o.label])];
  const pick = h('select', {class: 'compact', id: 'usageStatus', 'aria-label': 'Angajman durumu'}, states.map(([v, l]) => h('option', {value: v, text: l, selected: v === status})));
  const text = h('input', {class: 'searchbar', id: 'usageQ', type: 'search', value: q, placeholder: 'Ara: ürün, firma, birim, müşteri', autocomplete: 'off', 'aria-label': 'Listede ara'});
  const go = () => Router.go(`usage?status=${encodeURIComponent(pick.value)}${text.value.trim() ? '&q=' + encodeURIComponent(text.value.trim()) : ''}`);
  const form = h('form', {class: 'toolbar', onsubmit: e => { e.preventDefault(); go(); }},
    h('div', {class: 'filters'}, text, pick, h('button', {type: 'submit', class: 'btn secondary small', text: 'Ara'})));
  pick.addEventListener('change', go);
  const count = key => new Set(data.map(r => r[key])).size;
  const table = data.length ? h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Ürün / hizmet', 'Tedarikçi', 'Angajman', 'Satın alan birim', 'Kullanan birimler', 'Faydalanan', 'Kritiklik', 'Durum'].map(t => h('th', {text: t})))),
    h('tbody', {}, data.map(r => h('tr', {},
      h('td', {class: 'cell-primary'}, r.item_name, h('span', {class: 'cell-sub', text: [r.item_code, r.kind ? META.option('catalog_items', 'kind', r.kind) : null].filter(Boolean).join(' · ')})),
      h('td', {}, h('span', {text: r.supplier_name}), h('span', {class: 'cell-sub', text: r.supplier_code})),
      h('td', {}, h('a', {href: '#/r/engagements/' + r.engagement_id, text: r.engagement_code})),
      h('td', {text: r.buyer_unit}), h('td', {class: 'small', text: r.user_units || '—'}),
      h('td', {text: META.option('engagements', 'beneficiary', r.beneficiary) + (r.customer_name ? ' · ' + r.customer_name : '')}),
      h('td', {}, display('engagements', 'criticality', r.criticality)), h('td', {}, display('engagements', 'status', r.status)))))))
    : empty('Kayıt yok', q ? 'Aramayı değiştirin veya durum filtresini "Tümü" yapın.' : 'Angajman kaydı yok.');
  content(h('div', {class: 'panel'}, form, h('p', {class: 'muted small', text: `${data.length} angajman · ${count('item_code')} ürün/hizmet · ${count('supplier_code')} tedarikçi`}), table));
};

// ------------------------------------------------------------------ risk panosu
PAGES.risk = async function riskBoard(parts, params) {
  await list('companies');
  const company = params.get('company_id') || ''; const category = params.get('category') || '';
  const q = new URLSearchParams(); if (company) q.set('company_id', company); if (category) q.set('category', category);
  setPage('Risk Panosu', 'ISO 31000: risk profili, iştah ve tolerans, değerlendirme dönemleri ve anahtar risk göstergeleri. Şirket seçerek kendi şirketlerinizin veya müşterilerinizin risklerini ayırın.', [
    canWrite('supplier_risks') ? btn('+ Yeni risk', () => createRecord('supplier_risks', company ? {company_id: Number(company)} : {})) : null,
    btn('Risk kaydı', () => Router.go('r/supplier_risks' + (company ? '?company_id=' + company : '')), 'secondary'),
    btn('Risk raporu', () => Router.go('risk-report' + (company ? '?company_id=' + company : '')), 'secondary')]);
  const d = await api('risks/overview?' + q);
  const companies = S.cache.companies || [];
  const filter = h('div', {class: 'filters'},
    h('select', {class: 'compact', 'aria-label': 'Şirket', onchange: e => { const p = new URLSearchParams(q); if (e.target.value) p.set('company_id', e.target.value); else p.delete('company_id'); Router.go('risk?' + p); }},
      h('option', {value: '', text: 'Tüm şirketler'}),
      [['own', 'Kendi şirketlerimiz'], ['customer', 'Müşterilerimiz']].map(([kind, label]) => h('optgroup', {label}, companies.filter(c => c.kind === kind).map(c => h('option', {value: c.id, text: c.name, selected: String(c.id) === company}))))),
    h('select', {class: 'compact', 'aria-label': 'Kategori', onchange: e => { const p = new URLSearchParams(q); if (e.target.value) p.set('category', e.target.value); else p.delete('category'); Router.go('risk?' + p); }},
      h('option', {value: '', text: 'Tüm kategoriler'}), (META.field('supplier_risks', 'category').options).map(o => h('option', {value: o.value, text: o.active === false ? o.label + ' (pasif)' : o.label, selected: o.value === category}))));
  const base = 'r/supplier_risks?' + q + (q.toString() ? '&' : '');
  const cards = h('div', {class: 'cards five'},
    metric('Açık risk', fmt.num(d.total, 0), `${d.opportunities} fırsat`, '', () => Router.go(base.replace(/[?&]$/, ''))),
    metric('İştah üstü', fmt.num(d.above_appetite, 0), d.above_tolerance ? `${fmt.num(d.above_tolerance, 0)} tanesi toleransı da aşıyor` : 'Artık risk iştahı aşıyor', d.above_appetite ? 'bad' : 'good'),
    metric('Değerlendirilmemiş', fmt.num(d.unassessed, 0), 'Artık risk hesaplanmadı', d.unassessed ? 'warn' : 'good'),
    metric('Gözden geçirmesi geciken', fmt.num(d.review_overdue, 0), 'Gözden geçirme tarihi geçti', d.review_overdue ? 'warn' : 'good', () => Router.go(base + 'review_date__lte=' + today(-1))),
    metric('Geciken faaliyet', fmt.num(d.actions_overdue, 0), d.filtered ? 'Seçili risklerin faaliyetleri' : 'İşleme faaliyeti hedef tarihi', d.actions_overdue ? 'bad' : 'good', () => Router.go(`r/risk_actions?due_date__lte=${today(-1)}&status=open`)));
  const levels = Object.entries(d.levels).filter(([, v]) => v).map(([k, v]) => ({label: META.option('supplier_risks', 'risk_level', k), value: v, color: {low: 1, medium: 2, high: 6, critical: 3}[k]}));
  const kri = Object.fromEntries(d.kri.map(k => [k.key, k.count]));
  // RSK-AN-54 (K-066): içsel, artık ve hedef ısı haritası; artıkta etki korunur, olasılık artık puan ÷ etki
  const heatBox = h('div'); const heatAction = h('div', {class: 'chips no-print', role: 'group', 'aria-label': 'Isı haritası türü'});
  const drawHeat = () => {
    const view = S.heatView || 'inherent';
    heatAction.replaceChildren(...[['inherent', 'İçsel'], ['residual', 'Artık'], ['target', 'Hedef']].map(([k, l]) =>
      btn(l, () => { S.heatView = k; drawHeat(); }, k === view ? 'small' : 'ghost small', {'aria-pressed': String(k === view)})));
    heatBox.replaceChildren(view === 'residual'
      ? heatMap(d.heat_residual, d.level_bounds, null, `Dikey: artık olasılık · yatay: etki (artık risk). Önlemlerin olasılığı düşürdüğü varsayılır: hücre artık puan ÷ etki ile bulunur.${d.residual_missing ? ` Değerlendirilmemiş ${d.residual_missing} risk gösterilmez.` : ''}`)
      : view === 'target' ? heatMap(d.heat_target, d.level_bounds, null, `Dikey: hedef olasılık · yatay: hedef etki (işleme sonrası ulaşılmak istenen).${d.target_missing ? ` Hedefi girilmemiş ${d.target_missing} risk gösterilmez.` : ''}`)
      : heatMap(d.heat, d.level_bounds, (l, i) => Router.go(base + `likelihood=${l}&impact=${i}`)));
  };
  drawHeat();
  const history = (d.profile_history || []).length > 1 ? h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Dönem', 'Tarih', 'Açık risk', 'Kritik', 'Yüksek', 'Ort. artık', 'İştah üstü', 'Tolerans üstü'].map((t, i) => h('th', {class: i >= 2 ? 'num' : '', text: t})))),
    h('tbody', {}, d.profile_history.map(x => h('tr', {class: x.id ? 'clickable' : '', onclick: x.id ? () => openRecord('risk_cycles', x.id) : null},
      h('td', {class: 'cell-primary', text: x.code ? `${x.code} · ${x.name}` : x.name}), h('td', {text: fmt.date(x.as_of)}), h('td', {class: 'num', text: fmt.num(x.total, 0)}),
      h('td', {class: 'num', text: fmt.num((x.levels || {}).critical || 0, 0)}), h('td', {class: 'num', text: fmt.num((x.levels || {}).high || 0, 0)}),
      h('td', {class: 'num', text: x.avg_residual === null || x.avg_residual === undefined ? '—' : fmt.num(x.avg_residual, 2)}),
      h('td', {class: 'num', text: fmt.num(x.above_appetite || 0, 0)}), h('td', {class: 'num', text: fmt.num(x.above_tolerance || 0, 0)})))))) : null;
  const cycles = d.cycles.length ? h('ul', {class: 'mini'}, d.cycles.map(c => h('li', {class: 'link', onclick: () => openRecord('risk_cycles', c.id)},
    h('strong', {text: c.code + ' · ' + c.name}), h('span', {class: 'cell-sub', text: `${fmt.date(c.period_start)} – ${fmt.date(c.period_end)} · ${titleOf(refRecord('companies', c.company_id)) || 'Tüm şirketler'}`}),
    h('div', {class: 'progress-row'}, progressBar(c.progress_pct), h('span', {class: 'small', text: c.progress_pct === null ? '—' : `%${fmt.num(c.progress_pct, 0)} · ${c.assessed}/${c.in_scope}`})),
    display('risk_cycles', 'status', c.status)))) : empty('Açık veya planlı dönem yok', 'Dönemsel risk değerlendirmesi için bir dönem açın.',
    canWrite('risk_cycles') ? btn('+ Dönem', () => createRecord('risk_cycles')) : null);
  content(h('div', {class: 'toolbar'}, filter), cards,
    h('div', {class: 'grid two'},
      panel('Isı haritası', heatBox, heatAction),
      panel('Seviye dağılımı', h('div', {}, donut(levels, {center: String(d.total)}), h('p', {class: 'muted small', text: `Seviye sınırları (politika): düşük ≤ ${d.level_bounds.low}, orta ≤ ${d.level_bounds.medium}, yüksek ≤ ${d.level_bounds.high}; değerlendirilmişse artık, değilse içsel puan.`}),
        h('h3', {class: 'sub-title', text: 'Şirket bazında'}), barChart(d.by_company.map(c => ({label: c.name, value: c.count, color: c.kind === 'own' ? 0 : 4, id: c.id})),
          {format: v => fmt.num(v, 0), onclick: item => Router.go('risk?company_id=' + item.id)})), null, 'artık risk')),
    h('div', {class: 'grid two'},
      panel('Değerlendirme dönemleri', cycles, btn('Tümü', () => Router.go('r/risk_cycles'), 'ghost small')),
      panel('Anahtar risk göstergeleri', h('div', {}, statStrip([['Yeşil', kri.green || 0, 'good'], ['Sarı', kri.amber || 0, kri.amber ? 'warn' : ''], ['Kırmızı', kri.red || 0, kri.red ? 'bad' : '']]),
        h('p', {class: 'muted small', text: 'Göstergeler eşik aşımında riskin yeniden değerlendirilmesi gerektiğini erken bildirir. Ölçümler elle veya MCP ile girilir.'})),
      btn('KRİ listesi', () => Router.go('r/kris'), 'ghost small'))),
    h('div', {class: 'grid two'},
      panel('Kategoriye göre', barChart(d.by_category.map(c => ({label: META.option('supplier_risks', 'category', c.key), value: c.count, key: c.key})), {format: v => fmt.num(v, 0),
        onclick: item => { const p = new URLSearchParams(q); p.set('category', item.key); Router.go('risk?' + p); }})),
      panel('Kaynağa göre', barChart(d.by_source.map(c => ({label: META.option('supplier_risks', 'source', c.key), value: c.count, color: 4})), {format: v => fmt.num(v, 0)}), null, 'elle, tedarikçi, anket, CMDB kuralı')),
    history ? panel('Dönemler arası risk profili', h('div', {}, history, h('p', {class: 'muted small', text: 'Kapanan her dönemin profili kapanış anında dondurulur (değiştirilemez); son satır bugünkü durumdur.'}))) : null,
    panel('En yüksek riskler', d.top.length ? h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Kod', 'Risk', 'Şirket', 'Seviye', 'İçsel', 'Artık', 'İştah / tolerans', 'Durum'].map((t, i) => h('th', {class: i >= 4 && i <= 6 ? 'num' : '', text: t})))),
      h('tbody', {}, d.top.map(r => h('tr', {class: 'clickable', onclick: () => openRecord('supplier_risks', r.id)}, h('td', {class: 'cell-primary', text: r.code}), h('td', {text: r.title}),
        h('td', {text: titleOf(refRecord('companies', r.company_id)).replace(/^SRK-\d+ — /, '')}), h('td', {}, levelPill(r.risk_level)), h('td', {class: 'num', text: r.inherent_score}),
        h('td', {class: 'num' + (r.residual_score > r.appetite ? ' over' : ''), text: r.residual_score === null ? '—' : fmt.num(r.residual_score)}),
        h('td', {class: 'num'}, `${r.appetite}${r.tolerance ? ' / ' + r.tolerance : ''}`, r.above_tolerance ? h('span', {}, ' ', pill('Tolerans üstü', 'bad')) : null),
        h('td', {}, display('supplier_risks', 'status', r.status))))))) : empty('Risk yok', '')),
    typeof quantPanel === 'function' ? await quantPanel(q) : null);
};

// ------------------------------------------------------------------ risk raporu (RSK-AN-55, K-066)
const reportTL = v => v === null || v === undefined ? '—' : fmt.money(v) + ' TL';
function riskReportBody(d, seal) {
  const s = d.summary; const lvl = d.levels || {};
  const catLabel = v => (d.categories || {})[v] || META.option('supplier_risks', 'category', v);   // mühürlü raporda o günkü ad (K-075)
  const table = (cols, items, row, none) => items.length ? h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, cols.map(([t, num]) => h('th', {class: num ? 'num' : '', text: t})))),
    h('tbody', {}, items.map(row)))) : h('p', {class: 'muted small', text: none});
  const riskCols = [['Kod'], ['Risk'], ['Sahip'], ['Seviye'], ['Artık', true], ['İştah / tolerans', true]];
  const riskRow = r => h('tr', {}, h('td', {class: 'cell-primary', text: r.code}), h('td', {text: r.title}), h('td', {text: r.owner ? personName(r.owner) : '—'}), h('td', {}, levelPill(r.risk_level)),
    h('td', {class: 'num', text: r.residual_score === null || r.residual_score === undefined ? '—' : fmt.num(r.residual_score)}), h('td', {class: 'num', text: `${r.appetite}${r.tolerance ? ' / ' + r.tolerance : ''}`}));
  return h('article', {class: 'report'}, seal ? seal.notice : null,
    h('header', {class: 'report-head'}, h('div', {}, h('div', {class: 'muted small', text: 'ISO 31000 6.7 · kayıt ve raporlama'}), h('h2', {text: seal ? seal.title : 'Risk raporu'}),
      h('div', {class: 'small', text: `${d.company ? d.company.name : 'Tüm şirketler'} · ${fmt.date(d.as_of)}${seal ? ' · ' + seal.code : ''}`}))),
    statStrip([['Açık risk', fmt.num(s.total, 0)], ['İştah üstü', fmt.num(s.above_appetite, 0), s.above_appetite ? 'bad' : 'good'], ['Tolerans üstü', fmt.num(s.above_tolerance, 0), s.above_tolerance ? 'bad' : 'good'],
      ['Değerlendirilmemiş', fmt.num(s.unassessed, 0), s.unassessed ? 'warn' : ''], ['Yeniden değerlendirilecek', fmt.num(s.needs_reassessment, 0), s.needs_reassessment ? 'warn' : ''],
      ['Gözden geçirmesi geciken', fmt.num(s.review_overdue, 0), s.review_overdue ? 'warn' : '']]),
    h('div', {class: 'grid two'}, section('Artık risk ısı haritası', heatMap(d.heat_residual, d.level_bounds, null, 'Dikey: artık olasılık · yatay: etki (önlemlerin olasılığı düşürdüğü varsayılır). Değerlendirilmemiş risk gösterilmez.')),
      section('Seviye dağılımı', kv([['Kritik', fmt.num(lvl.critical || 0, 0)], ['Yüksek', fmt.num(lvl.high || 0, 0)], ['Orta', fmt.num(lvl.medium || 0, 0)], ['Düşük', fmt.num(lvl.low || 0, 0)],
        ['Kabul edilmiş', fmt.num(s.accepted, 0)], ['Fırsat', fmt.num(s.opportunities, 0)]]))),
    section(`Tolerans üstü riskler (${d.above_tolerance.length})`, table(riskCols, d.above_tolerance, riskRow, 'Toleransı aşan risk yok.')),
    section(`İştah üstü riskler (${d.above_appetite.length})`, table(riskCols, d.above_appetite, riskRow, 'İştahı aşan risk yok.')),
    section('En yüksek riskler', table(riskCols, d.top, riskRow, 'Açık risk yok.')),
    section(`Kabul edilmiş riskler (${d.accepted.length})`, table([['Kod'], ['Risk'], ['Karar veren'], ['Karar tarihi'], ['Gerekçe'], ['Gözden geçirme']], d.accepted,
      a => h('tr', {}, h('td', {class: 'cell-primary', text: a.code}), h('td', {text: a.title}), h('td', {text: personName(a.actor)}), h('td', {text: fmt.date(a.decided_at)}),
        h('td', {}, a.rationale, a.exception_rationale ? h('div', {class: 'small muted', text: 'İştah istisnası: ' + a.exception_rationale}) : null,
          a.tolerance_reference ? h('div', {class: 'small muted', text: 'Tolerans üstü kabul, üst onay: ' + a.tolerance_reference}) : null), h('td', {text: fmt.date(a.review_date)})), 'Kabul edilmiş risk yok.')),
    section('Risk iştahı beyanları (onaylı)', table([['Kategori'], ['İştah', true], ['Tolerans', true], ['Yıllık kayıp iştahı', true], ['Sürüm', true], ['Onaylayan'], ['Gözden geçirme']], d.appetite,
      a => h('tr', {}, h('td', {text: catLabel(a.category)}), h('td', {class: 'num', text: a.appetite}), h('td', {class: 'num', text: a.tolerance}),
        h('td', {class: 'num', text: reportTL(a.appetite_tl)}), h('td', {class: 'num', text: a.version || 1}), h('td', {text: a.approved_by ? personName(a.approved_by) : '—'}), h('td', {text: fmt.date(a.review_date)})), 'Onaylı iştah beyanı yok.')),
    section(`Hedef tarihi geçmiş işleme faaliyetleri (${d.actions_overdue.length})`, table([['Kod'], ['Faaliyet'], ['Risk'], ['Sahip'], ['Hedef tarih']], d.actions_overdue,
      a => h('tr', {}, h('td', {class: 'cell-primary', text: a.code}), h('td', {text: a.title}), h('td', {text: a.risk_code}), h('td', {text: personName(a.owner)}), h('td', {text: fmt.date(a.due_date)})), 'Geciken faaliyet yok.')),
    section(`Kırmızı göstergeler (${d.kri_red.length})`, table([['Kod'], ['Gösterge'], ['Risk'], ['Son değer', true], ['Ölçüm']], d.kri_red,
      k => h('tr', {}, h('td', {class: 'cell-primary', text: k.code}), h('td', {text: k.name}), h('td', {text: k.risk_code}), h('td', {class: 'num', text: `${fmt.num(k.last_value, 2)} ${k.unit || ''}`}), h('td', {text: fmt.date(k.last_measured_at)})), 'Kırmızı gösterge yok.')),
    section('Değerlendirme dönemleri', table([['Dönem'], ['Tarih'], ['İlerleme', true], ['Durum']], d.cycles,
      c => h('tr', {}, h('td', {text: `${c.code} · ${c.name}`}), h('td', {text: `${fmt.date(c.period_start)} – ${fmt.date(c.period_end)}`}),
        h('td', {class: 'num', text: c.progress_pct === null ? '—' : `%${fmt.num(c.progress_pct, 0)} (${c.assessed}/${c.in_scope})`}), h('td', {}, display('risk_cycles', 'status', c.status))), 'Dönem yok.')),
    d.quant.length ? section('Beklenen yıllık kayıp (nicel analiz)', table([['Kod'], ['Risk'], ['Kategori'], ['Beklenen yıllık kayıp', true]], d.quant,
      q => h('tr', {}, h('td', {class: 'cell-primary', text: q.code}), h('td', {text: q.title}), h('td', {text: catLabel(q.category)}), h('td', {class: 'num', text: reportTL(q.ale)})), '')) : null,
    h('footer', {class: 'muted small', text: `Üretim: ${fmt.datetime(d.generated_at)}.` + (seal ? ` SHA-256: ${seal.sha256}` : ' Canlı rapor: veriler değiştikçe değişir; yönetime sunulan hâli "Tarihli kaydet" ile saklayın.')}));
}
PAGES['risk-report'] = async function riskReport(parts, params) {
  await Promise.all([list('companies'), ensurePeople()]);
  const id = params.get('id'); const company = params.get('company_id') || '';
  const canSeal = !!META.def('risk_reports')?.can_write;
  let d, seal = null;
  if (id) {
    const r = await api(`risk_reports/${id}/content`); d = r.report;
    seal = {code: r.code, title: r.title, sha256: r.sha256, notice: h('div', {class: 'notice' + (r.valid ? '' : ' bad')},
      h('strong', {text: `Tarihli rapor ${r.code}`}), h('div', {class: 'small', text: `${fmt.datetime(r.created_at)} · ${personName(r.created_by)}${r.note ? ' · ' + r.note : ''}`}),
      h('div', {class: 'small mono', text: 'SHA-256: ' + r.sha256}),
      h('div', {class: 'small', text: r.valid ? 'Bütünlük doğrulandı: içerik saklandığı andan beri değişmedi.' : 'UYARI: içerik özetle uyuşmuyor; rapor saklandıktan sonra değiştirilmiş olabilir.'}))};
  } else {
    d = await api('risks/report' + (company ? '?company_id=' + company : ''));
  }
  setPage('Risk Raporu', id ? 'Yönetime sunulmuş tarihli risk raporu; içerik ve SHA-256 özeti değiştirilemez.' : 'Risk profili, iştah ve tolerans aşımları, kabul edilmiş riskler, geciken faaliyetler ve göstergeler. Yazdırın veya tarihli kaydedin.', [
    btn('Yazdır / PDF', () => window.print(), 'secondary'),
    !id && canSeal ? btn('Tarihli kaydet', () => {
      const title = h('input', {id: 'rrTitle', value: `Risk raporu ${fmt.date(d.as_of)}${d.company ? ' — ' + d.company.name : ''}`});
      const note = h('textarea', {id: 'rrNote', placeholder: 'Hangi toplantıya / kime sunuldu (isteğe bağlı)'});
      Modal.open('Raporu tarihli kaydet', h('div', {}, h('p', {class: 'intro', text: 'Raporun bugünkü içeriği SHA-256 özetiyle değiştirilemez kayıt olarak saklanır. Sonradan veri değişse de bu kayıt aynı kalır.'}),
        h('label', {class: 'field', for: 'rrTitle'}, 'Başlık', h('div', {class: 'control'}, title)), h('label', {class: 'field', for: 'rrNote'}, 'Not', h('div', {class: 'control'}, note))), [
        btn('Vazgeç', () => Modal.close(), 'secondary'),
        btn('Kaydet', async () => {
          const r = await api('risk_reports', {method: 'POST', body: {title: title.value.trim(), note: note.value.trim(), ...(company ? {company_id: Number(company)} : {})}});
          Modal.close(); toast(`Rapor ${r.code} kaydedildi`); Router.go('risk-report?id=' + r.id);
        })]);
    }) : null,
    id ? btn('Canlı rapor', () => Router.go('risk-report'), 'ghost') : btn('Risk Panosu', () => Router.go('risk' + (company ? '?company_id=' + company : '')), 'ghost')], [['Risk Panosu', 'risk']]);
  const companies = S.cache.companies || [];
  const filter = id ? null : h('div', {class: 'toolbar no-print'}, h('select', {class: 'compact', 'aria-label': 'Şirket', onchange: e => Router.go('risk-report' + (e.target.value ? '?company_id=' + e.target.value : ''))},
    h('option', {value: '', text: 'Tüm şirketler'}), companies.map(c => h('option', {value: c.id, text: c.name, selected: String(c.id) === company}))));
  const saved = META.def('risk_reports') ? await api('risk_reports?limit=50&order=-id').catch(() => []) : [];
  content(filter, riskReportBody(d, seal), saved.length ? h('div', {class: 'no-print'}, panel(`Tarihli raporlar (${saved.length})`, h('ul', {class: 'mini'}, saved.map(x => h('li', {class: 'link', tabindex: '0', onclick: () => Router.go('risk-report?id=' + x.id)},
    h('strong', {text: `${x.code} · ${x.title}`}), h('span', {class: 'cell-sub', text: `${fmt.datetime(x.created_at)} · ${personName(x.created_by)}`})))))) : null);
};

// ------------------------------------------------------------------ risk detayı (ISO 31000)
const RISK_FORM = ['title', 'company_id', 'risk_type', 'category', 'process_id', 'org_unit_id', 'supplier_id', 'engagement_id', 'entity_name', 'impact_area',
  'cause', 'risk_event', 'consequence', 'likelihood', 'impact', 'target_likelihood', 'target_impact', 'appetite', 'owner', 'consulted',
  'response_strategy', 'treatment', 'review_date', 'catalog_id', 'description'];
// iştah eşiğini yalnızca Yönetici değiştirir; diğer rollerde kategorinin iştah beyanından gelir (RSK-AN-23)
const riskForm = () => RISK_FORM.filter(f => f !== 'appetite' || S.me.role === 'ADMIN');
CREATE.supplier_risks = async defaults => {
  await list('companies');
  const own = (S.cache.companies || []).filter(c => c.kind === 'own' && c.active);
  const pre = own.length === 1 ? {company_id: own[0].id} : {};
  return recordForm('supplier_risks', null, {only: riskForm(), defaults: {likelihood: 3, impact: 3, owner: S.me.username, risk_type: 'threat', ...pre, ...defaults},
    onsaved: r => { refreshList('supplier_risks'); openRecord('supplier_risks', r.id); },
    extra: h('div', {class: 'notice wide', text: 'Risk ifadesi: "… nedeniyle (neden), … olabilir (olay), bu da … sonucunu doğurur (etki)". Şirket, riskin kime ait olduğunu belirler (kendi şirketimiz veya müşterimiz). İştah eşiği kategorinin iştah beyanından gelir; farklı eşiği yalnızca Yönetici girer. Hedef olasılık ve etki, işleme sonrası ulaşılmak istenen seviyedir.'})});
};
DETAILS.supplier_risks = async function riskDetail(id, tab) {
  await Promise.all(['suppliers', 'engagements', 'companies', 'processes', 'org_units'].map(r => list(r).catch(() => [])));
  let r; try { r = await api(`supplier_risks/${id}/context`); } catch (e) { toast(e.message, false); return; }
  const last = r.assessments[0]; const terminal = ['accepted', 'closed'].includes(r.status); const can = canWrite('supplier_risks');
  const above = r.above_appetite; /* tek tanım (RSK-AN-53) */ const reload = t => { refreshList('supplier_risks'); DETAILS.supplier_risks(id, t); };
  const company = refRecord('companies', r.company_id); const tol = r.appetite_statement?.tolerance;
  const scores = statStrip([['İçsel (O×E)', `${r.inherent_score} · ${r.likelihood}×${r.impact}`], ['Artık', last ? fmt.num(last.residual) : '—', !last ? 'warn' : above ? 'bad' : 'good'],
    ['Hedef', r.target_score ? `${r.target_score} · ${r.target_likelihood}×${r.target_impact}` : '—'], ['İştah / tolerans', `${r.appetite}${tol ? ' / ' + tol : ''}`]]);
  const summary = () => h('div', {},
    terminal ? h('div', {class: 'notice', text: 'Karar verilmiş risk değiştirilemez. Değişiklik için önce gerekçeyle yeniden açın.'}) : !last ? h('div', {class: 'notice warn', text: 'Bu risk henüz değerlendirilmedi: artık risk ve seviye içsel puana göre gösterilir.'}) : null,
    r.needs_reassessment && !terminal ? h('div', {class: 'notice warn', text: r.reassessment_reason ? `Yeniden değerlendirilmeli: ${r.reassessment_reason} Olasılık ve etkiyi gözden geçirip yeni değerlendirme kaydedin; değerlendirme işareti kaldırır.`
      : (r.kris || []).some(k => k.last_status === 'red') && last && last.inherent === r.inherent_score && Number(last.appetite) === Number(r.appetite)
      ? `Bağlı gösterge kırmızı eşiği aştı (${r.kris.filter(k => k.last_status === 'red').map(k => k.code).join(', ')}). Olasılık ve etkiyi gözden geçirip yeni değerlendirme kaydedin; değerlendirme işareti kaldırır.`
      : last && Number(last.appetite) !== Number(r.appetite) && last.inherent === r.inherent_score
      ? `İştah eşiği son değerlendirmeden sonra değişti (${last.appetite} → ${r.appetite}). İştah karşılaştırması eski eşiğe dayanıyor; kabul veya kapanıştan önce yeni değerlendirme kaydedin.`
      : `Olasılık, etki veya iştah eşiği son değerlendirmeden sonra değişti (içsel puan şimdi ${r.inherent_score}, eşik ${r.appetite}). Seviye ve artık risk eski değerlendirmeye dayanıyor; yeni değerlendirme kaydedin.`}) : null,
    above ? h('div', {class: 'notice bad', text: r.above_tolerance
      ? `Artık risk (${fmt.num(r.residual_score)}) iştah eşiğinin (${r.appetite}) ve kategorinin tolerans sınırının (${r.tolerance}) üstünde: ${r.tolerance_policy === 'senior_approval' ? 'işlenmeli; kabul ancak üst yönetim onayının dayanağı yazılarak, değerlendirmeyi yapandan farklı bir Yöneticiyle mümkündür.' : 'politika gereği kabul edilemez, işlenmelidir.'}`
      : `Artık risk (${fmt.num(r.residual_score)}) iştah eşiğinin (${r.appetite}) üstünde: işleme planı gerekli veya yetkili istisna kararı verilmeli.`}) : null,
    r.status === 'in_treatment' && !(r.actions || []).some(a => ['open', 'in_progress', 'validation'].includes(a.status)) ? h('div', {class: 'notice warn', text: 'Risk işlemde ama açık işleme faaliyeti yok. Faaliyet ekleyin ya da riski yeniden değerlendirip kabul / kapanış kararı verin.'}) : null,
    scores,
    section('Risk ifadesi', kv([['Neden', r.cause], ['Olay', r.risk_event], ['Sonuç / etki', r.consequence], ['Etki alanı', display('supplier_risks', 'impact_area', r.impact_area)]])),
    section('Bağlam (ISO 31000 6.3)', kv([['Şirket', company ? h('span', {}, company.name, ' ', pill(META.option('companies', 'kind', company.kind), company.kind === 'own' ? 'neutral' : 'purple')) : null],
      ['Süreç', r.process_id ? h('a', {href: '#/r/processes/' + r.process_id, text: titleOf(refRecord('processes', r.process_id))}) : null],
      ['Birim', display('supplier_risks', 'org_unit_id', r.org_unit_id)], ['Tedarikçi', display('supplier_risks', 'supplier_id', r.supplier_id)],
      ['Angajman', display('supplier_risks', 'engagement_id', r.engagement_id)], ['Etkilenen varlık / hizmet', r.entity_name],
      ['Risk sahibi', r.owner], ['Danışılan paydaşlar', r.consulted]])),
    section('İşleme (ISO 31000 6.5)', kv([['Yanıt stratejisi', display('supplier_risks', 'response_strategy', r.response_strategy)], ['İşleme planı', r.treatment],
      ['Gözden geçirme', r.review_date ? h('span', {}, fmt.date(r.review_date), late(r.review_date) && r.status !== 'closed' ? h('span', {}, ' ', pill('Gecikti', 'bad')) : null,
        h('span', {class: 'muted small', text: ` · bu seviyede en çok ${r.review_months} ay`})) : null],
      ['Son değerlendirme', fmt.datetime(r.last_assessed_at)], ['Kaynak', display('supplier_risks', 'source', r.source)], ['Açıklama', r.description]])),
    r.bias && r.bias.length ? section(`İlgili BİA'lar (${r.bias.length})`, recordList('bias', r.bias, {sub: b => (b.rto_hours !== null ? 'RTO ' + hours(b.rto_hours) : ''),
      chips: b => [b.criticality ? display('bias', 'criticality', b.criticality) : null, display('bias', 'status', b.status)]})) : null,
    r.appetite_statement ? section('İştah beyanı', h('div', {}, h('div', {class: 'notice', text: `${r.appetite_statement.code} · ${r.appetite_statement.statement} (iştah ${r.appetite_statement.appetite}, tolerans ${r.appetite_statement.tolerance})`}),
      Number(r.appetite) !== Number(r.appetite_statement.appetite) && !terminal ? h('div', {class: 'notice warn', text: `Bu riskin iştah eşiği (${r.appetite}) kategorinin güncel beyanından (${r.appetite_statement.appetite}) farklı. Yönetici, iştah beyanı kaydındaki "Risklere uygula" ile eşiği beyana çekebilir; değerlendirilmiş risk yeniden değerlendirilir.`}) : null)) : null);
  const assessments = () => r.assessments.length ? h('ul', {class: 'timeline'}, r.assessments.map(a => h('li', {},
    h('strong', {text: `${fmt.datetime(a.assessed_at)} · ${a.assessor}`}), h('div', {text: `İçsel ${a.inherent} → artık ${fmt.num(a.residual)} (iştah ${a.appetite}) · azaltım %${fmt.num(a.mitigation_pct)}`}),
    h('div', {class: 'muted', text: a.rationale}), (a.snapshot.mitigations || []).length ? h('div', {class: 'chips'}, a.snapshot.mitigations.map(m => m.excluded
      ? pill(`${m.title || 'Önlem'}${m.control_ref ? ' · ' + m.control_ref : ''} · ${m.excluded}`, 'bad')
      : h('span', {class: 'chip', title: m.control_ref ? `Kontrol ${m.control_ref}${m.control_last_status ? ' · son test: ' + META.option('executions', 'status', m.control_last_status) : ' · test sonucu yok'}` : '',
        text: `${m.title || 'Önlem'} · ${{low: 'düşük', medium: 'orta', high: 'yüksek'}[m.weight] || m.weight} katkı${m.effectiveness === 'partial' ? ' · kısmen etkili' : ''}${m.control_ref ? ' · ' + m.control_ref : ''}`}))) : null)))
    : empty('Değerlendirme yok', 'Olasılık ve etkiyi azaltan önlemlerle artık riski hesaplayın.', can && !terminal ? btn('Değerlendir', () => assessRisk(r, () => reload('assess'))) : null);
  const decisions = () => r.decisions.length ? h('ul', {class: 'timeline'}, r.decisions.map(d => h('li', {},
    h('strong', {text: `${META.option('supplier_risks', 'status', d.from_status)} → ${META.option('supplier_risks', 'status', d.to_status)}`}),
    h('div', {class: 'muted', text: `${fmt.datetime(d.decided_at)} · ${d.actor} (${roleLabel(d.actor_role)})`}), h('div', {text: d.rationale}),
    d.exception_rationale ? h('div', {class: 'notice warn', text: 'İştah istisnası: ' + d.exception_rationale}) : null,
    d.tolerance_reference ? h('div', {class: 'notice bad', text: `Tolerans üstü kabul (tolerans ${d.tolerance}) · üst yönetim onayı: ${d.tolerance_reference}`}) : null))) : h('div', {class: 'muted small', text: 'Karar yok'});
  // RSK-AN-32 (K-066): "değişiklik yok" gözden geçirmeleri değiştirilemez kayıttır
  const reviews = () => r.reviews.length ? h('ul', {class: 'timeline'}, r.reviews.map(v => h('li', {},
    h('strong', {text: `${fmt.datetime(v.reviewed_at)} · ${personName(v.reviewer)}`}),
    h('div', {class: 'muted', text: `Değişiklik yok · seviye ${META.option('supplier_risks', 'risk_level', v.risk_level) || '—'}${v.residual === null ? '' : ' · artık ' + fmt.num(v.residual)} · sonraki gözden geçirme ${fmt.date(v.next_review_date)}`}),
    h('div', {text: v.note})))) : h('div', {class: 'muted small', text: 'Gözden geçirme kaydı yok. Risk değişmediyse "Gözden geçirildi" ile kayıt bırakın; değiştiyse yeniden değerlendirin.'});
  const actions = () => h('div', {}, recordList('risk_actions', r.actions, {sub: a => `${a.owner} · ${fmt.date(a.due_date)}${late(a.due_date) && !['completed', 'cancelled'].includes(a.status) ? ' · gecikti' : ''}${a.verified_by ? ' · doğrulayan ' + personName(a.verified_by) : ''}`,
    chips: a => [display('risk_actions', 'priority', a.priority), display('risk_actions', 'status', a.status)], none: 'İşleme faaliyeti yok'}),
    can && !terminal && META.def('risk_actions')?.can_write ? h('p', {}, btn('+ Faaliyet', () => createRecord('risk_actions', {risk_id: id, owner: r.owner}), 'secondary small')) : null);
  const kris = () => h('div', {}, recordList('kris', r.kris, {sub: k => `${k.last_value === null ? 'Ölçüm yok' : fmt.num(k.last_value, 2) + ' ' + (k.unit || '')} · eşikler ${k.threshold_amber} / ${k.threshold_red}`,
    chips: k => [k.last_status ? pill(KRI_TEXT[k.last_status], KRI_TONE[k.last_status]) : pill('Ölçüm yok', 'neutral')], none: 'Bu riske bağlı gösterge yok'}),
    META.def('kris')?.can_write ? h('p', {}, btn('+ Gösterge (KRİ)', () => createRecord('kris', {risk_id: id, owner: r.owner}), 'secondary small')) : null);
  const controls = () => h('div', {}, recordList('controls', r.controls, {chips: k => [k.last_status ? resultPill(k.last_status) : pill('Test edilmedi', 'neutral')],
    sub: k => k.last_executed_at ? 'Son test ' + fmt.datetime(k.last_executed_at) : '', none: 'Bağlı kontrol yok. Kontrol eşlemesi kontrol ekranından yapılır.'}));
  const cis = () => h('div', {}, recordList('cmdb_cis', r.cis, {sub: c => [META.option('cmdb_cis', 'ci_class', c.ci_class), c.environment ? META.option('cmdb_cis', 'environment', c.environment) : null].filter(Boolean).join(' · '),
    chips: c => [pill(c.link_source === 'rule' ? 'CMDB kuralı' : 'Elle bağlandı', c.link_source === 'rule' ? 'purple' : 'neutral')], none: 'Bağlı konfigürasyon öğesi yok'}),
    can && hasModule('cmdb') ? h('p', {}, btn('Etkilenen CI\'ları seç', async () => {
      const all = await list('cmdb_cis', true); const manual = r.cis.filter(c => c.link_source !== 'rule').map(c => c.id);
      const ids = await pickMany('Etkilenen konfigürasyon öğeleri', all, manual, {label: c => `${c.code} · ${c.name} (${META.option('cmdb_cis', 'ci_class', c.ci_class)})`,
        intro: 'Bu riskten etkilenen uygulama ve sunucuları seçin. CMDB kuralının bağladıkları otomatik korunur.'});
      if (ids) { await api(`supplier_risks/${id}/cis`, {method: 'POST', body: {ci_ids: ids}}); toast('Bağlantılar kaydedildi'); reload('cis'); }
    }, 'secondary small')) : null);
  const history = () => h('div', {}, section('Değerlendirmeler', assessments()), section('Kararlar (değiştirilemez)', decisions()), section('Gözden geçirmeler (değiştirilemez)', reviews()));
  const items = [{key: 'summary', label: 'Özet', render: summary}, {key: 'assess', label: 'Değerlendirme ve kararlar', count: r.assessments.length + r.decisions.length + r.reviews.length, render: history},
    {key: 'actions', label: 'İşleme', count: r.actions.length, render: actions}];
  if (META.def('kris')) items.push({key: 'kris', label: 'KRİ', count: r.kris.length, render: kris});
  if (hasModule('grc')) items.push({key: 'controls', label: 'Kontroller', count: r.controls.length, render: controls});
  if (hasModule('grc') && r.exceptions.length) items.push({key: 'exceptions', label: 'İstisnalar', count: r.exceptions.filter(e => e.status === 'approved').length, render: () => h('div', {},
    h('p', {class: 'small muted', text: 'Bu riski süreli olarak kabul eden politika istisnaları. Geçerli istisna sona erince (süre, kapatma veya geri alma) riski yeniden değerlendirin.'}),
    recordList('policy_exceptions', r.exceptions, {sub: e => `${e.owner} · ${fmt.date(e.start_date)} – ${fmt.date(e.end_date)}`,
      chips: e => [display('policy_exceptions', 'status', e.status), display('policy_exceptions', 'risk_level', e.risk_level)]}))});
  if (hasModule('cmdb')) items.push({key: 'cis', label: 'Varlıklar', count: r.cis.length, render: cis});
  // PRF-AN-32 (K-065): anket sonuç ekranından bu riske kanıt olarak bağlanan sinyaller (değiştirilemez)
  if (r.signal_links?.length) items.push({key: 'signals', label: 'Anket sinyalleri', count: r.signal_links.length, render: () => h('div', {},
    h('p', {class: 'small muted', text: 'Anket sonuçlarında bu tedarikçi ve kategoride eşiğin altında kalan ve yeni risk açmak yerine bu riske kanıt olarak bağlanan sinyaller. Bağlantı değiştirilemez; riski bu kanıtla yeniden değerlendirin.'}),
    h('ul', {class: 'mini'}, r.signal_links.map(x => h('li', {class: x.campaign_id ? 'link' : '', tabindex: x.campaign_id ? '0' : null, onclick: x.campaign_id ? () => { Drawer.close(); Router.go('surveys/' + x.campaign_id); } : null},
      h('span', {text: x.summary}), h('span', {class: 'cell-sub', text: `${personName(x.linked_by)} · ${fmt.datetime(x.linked_at)}`})))))});
  for (const t of (typeof RISK_TABS === 'undefined' ? [] : RISK_TABS)) items.push({key: t.key, label: t.label, render: () => t.render(r, reload)});
  const body = h('div', {}, h('div', {class: 'chips'}, levelPill(r.risk_level), display('supplier_risks', 'status', r.status), display('supplier_risks', 'category', r.category),
    r.risk_type === 'opportunity' ? pill('Fırsat', 'good') : null, r.source && r.source !== 'manual' ? pill(META.option('supplier_risks', 'source', r.source), 'purple') : null), h('br'), tabs(items, tab));
  const reviewable = last && !r.needs_reassessment && ['open', 'in_treatment', 'accepted'].includes(r.status);
  const reviewBtn = reviewable ? btn('Gözden geçirildi', () => reviewRisk(r, () => reload('assess')), 'secondary', {title: 'Değişiklik yoksa gözden geçirmeyi kaydedin ve sonraki tarihi belirleyin'}) : null;
  Drawer.open(r.code + ' · ' + r.title, body, can ? (terminal ? [reviewBtn, btn('Yeniden aç', () => decision(r, 'open', () => reload()), 'secondary')] : [
    btn('Düzenle', () => recordForm('supplier_risks', r, {only: riskForm(), onsaved: () => reload()}), 'secondary'),
    typeof riskQuality === 'function' ? btn('İfade kalitesi', () => riskQuality(r, () => reload()), 'ghost', {title: 'Neden–olay–etki yapısını denetle; öneriyi onayla'}) : null,
    reviewBtn, last ? btn('Kapat', () => decision(r, 'closed', () => reload()), 'secondary') : null, last ? btn('Kabul et', () => decision(r, 'accepted', () => reload()), 'secondary') : null,
    btn('Değerlendir', () => assessRisk(r, () => reload('assess')))]) : [], (r.supplier_id ? 'Tedarikçi riski' : 'Kurumsal risk') + (company ? ' · ' + company.name : ''));
};

// RSK-AN-32 (K-066): değişiklik yoksa gözden geçirme kaydı ve politikadaki aralıkla sonraki tarih
function reviewRisk(r, done) {
  const note = h('textarea', {id: 'reviewNote', placeholder: 'Neye bakıldı: kontroller, göstergeler, olaylar; neden değişiklik yok'});
  const next = h('input', {type: 'date', id: 'nextReview', value: r.review_limit, min: today(1), max: r.review_limit});
  Modal.open('Gözden geçirildi: ' + r.code, h('div', {},
    h('p', {class: 'intro', text: `Risk değişmediyse bu kaydı bırakın; olasılık, etki veya önlemler değiştiyse bunun yerine yeniden değerlendirin. ${META.option('supplier_risks', 'risk_level', r.risk_level) || 'Bu'} seviyede politikadaki en uzun aralık ${r.review_months} ay.`}),
    h('label', {class: 'field', for: 'reviewNote'}, h('span', {}, 'Gözden geçirme notu', h('span', {class: 'req', text: ' *'})), h('div', {class: 'control'}, note)),
    h('label', {class: 'field', for: 'nextReview'}, h('span', {}, 'Sonraki gözden geçirme', h('span', {class: 'req', text: ' *'})), h('div', {class: 'control'}, next))), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Kaydet', async () => {
      if (note.value.trim().length < 10) { note.focus(); throw new Error('Gözden geçirme notu en az 10 karakter olmalı'); }
      await api(`supplier_risks/${r.id}/review`, {method: 'POST', body: {note: note.value.trim(), next_review_date: next.value}});
      Modal.close(); toast('Gözden geçirme kaydedildi; sonraki tarih ' + fmt.date(next.value)); done();
    })]);
}

// ------------------------------------------------------------------ KRİ ve risk değerlendirme dönemi
DETAILS.kris = async function kriDetail(id) {
  await list('supplier_risks');
  let k, values; try { [k, values] = await Promise.all([api(`kris/${id}`), api(`kri_values?kri_id=${id}&limit=200`)]); } catch (e) { toast(e.message, false); return; }
  Object.assign(k, await api(`kris/${id}/schedule`).catch(() => ({})));
  // RSK-AN-31 (K-074): ölçüm değişmez; geçerli değer en son gerekçeli düzeltmedir
  const fixes = META.def('kri_value_corrections') ? await api(`kri_value_corrections?kri_id=${id}&limit=500`).catch(() => []) : [];
  fixes.sort((a, b) => a.id - b.id);
  const lastFix = {}; fixes.forEach(f => { lastFix[f.value_id] = f; });
  values = values.map(v => lastFix[v.id] ? {...v, original: v.value, value: lastFix[v.id].value, status: lastFix[v.id].status, fix: lastFix[v.id]} : v);
  values.sort((a, b) => String(a.period).localeCompare(String(b.period)));
  const canFix = META.def('kri_value_corrections')?.can_write;
  const correct = v => recordForm('kri_value_corrections', null, {only: ['value', 'reason'], defaults: {value_id: v.id, value: v.value},
    title: `Ölçümü düzelt: ${fmt.date(v.period)} (geçerli değer ${fmt.num(v.value, 2)})`, onsaved: reload});
  const reload = () => { refreshList('kris'); DETAILS.kris(id); };
  const body = h('div', {}, h('div', {class: 'chips'}, k.last_status ? pill(KRI_TEXT[k.last_status], KRI_TONE[k.last_status]) : pill('Ölçüm yok', 'neutral'),
    display('kris', 'frequency', k.frequency), k.active ? null : pill('Pasif', 'neutral'), k.overdue ? pill('Ölçüm gecikti', 'bad') : null), h('br'),
    !k.active ? h('div', {class: 'notice', text: 'Gösterge pasif: ölçüm girilmez, gecikme izlenmez. Yeniden izlemek için Düzenle ile etkinleştirin.'})
      : k.due_date ? h('div', {class: 'notice' + (k.overdue ? ' bad' : ''), text: `Sonraki ölçüm en geç ${fmt.date(k.due_date)} (sıklık + ${k.grace_days} gün tolerans).${k.overdue ? ' Süre geçti; ölçümü girin.' : ''}`}) : null,
    statStrip([['Son değer', k.last_value === null ? '—' : `${fmt.num(k.last_value, 2)} ${k.unit || ''}`, KRI_TONE[k.last_status]], ['Sarı eşik', fmt.num(k.threshold_amber, 2)],
      ['Kırmızı eşik', fmt.num(k.threshold_red, 2)], ['Yön', k.direction === 'higher_worse' ? 'Yüksek kötü' : 'Düşük kötü']]),
    section('Eğilim', sparkline(values, {amber: k.threshold_amber, red: k.threshold_red, direction: k.direction})),
    section('Bilgiler', kv([['Risk', k.risk_id ? h('a', {href: '#/r/supplier_risks/' + k.risk_id, text: titleOf(refRecord('supplier_risks', k.risk_id))}) : null],
      ['Sahip', k.owner], ['Birim', k.unit], ['Açıklama', k.description]])),
    section(`Ölçümler (${values.length})`, values.length ? h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Dönem', 'Değer', 'Durum', 'Kaynak', 'Kaydeden', ''].map((t, i) => h('th', {class: i === 1 ? 'num' : '', text: t})))),
      h('tbody', {}, values.slice().reverse().map(v => h('tr', {}, h('td', {text: fmt.date(v.period)}),
        h('td', {class: 'num'}, v.fix ? h('span', {title: `Düzeltildi: ${v.fix.reason} (${v.fix.corrected_by}, ${fmt.datetime(v.fix.corrected_at)})`}, h('s', {class: 'muted', text: fmt.num(v.original, 2)}), ' ', fmt.num(v.value, 2)) : fmt.num(v.value, 2)),
        h('td', {}, pill(KRI_TEXT[v.status], KRI_TONE[v.status]), v.fix ? pill('Düzeltildi', 'purple') : null), h('td', {}, display('kri_values', 'source', v.source)), h('td', {text: v.recorded_by}),
        h('td', {}, canFix ? btn('Düzelt', () => correct(v), 'ghost') : null)))))) : h('div', {class: 'muted small', text: 'Ölçüm yok'})),
    fixes.length ? section(`Düzeltmeler (${fixes.length})`, h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Dönem', 'Önceki', 'Yeni', 'Gerekçe', 'Düzelten', 'Zaman'].map((t, i) => h('th', {class: i === 1 || i === 2 ? 'num' : '', text: t})))),
      h('tbody', {}, fixes.slice().reverse().map(f => h('tr', {}, h('td', {text: fmt.date(f.period)}), h('td', {class: 'num', text: fmt.num(f.previous_value, 2)}),
        h('td', {class: 'num', text: fmt.num(f.value, 2)}), h('td', {text: f.reason}), h('td', {text: f.corrected_by}), h('td', {text: fmt.datetime(f.corrected_at)}))))))) : null);
  Drawer.open(k.code + ' · ' + k.name, body, [
    META.def('kri_values')?.can_write && k.active ? btn('+ Ölçüm', () => recordForm('kri_values', null, {only: ['period', 'value', 'note'], defaults: {kri_id: id, period: nextPeriod(k.last_measured_at)},
      title: 'Yeni ölçüm: ' + k.name, onsaved: reload})) : null,
    canWrite('kris') ? btn('Düzenle', () => recordForm('kris', k, {onsaved: reload}), 'secondary') : null], 'Anahtar risk göstergesi');
};
DETAILS.risk_cycles = async function cycleDetail(id) {
  await list('companies');
  let c; try { c = await api(`risk_cycles/${id}/context`); } catch (e) { toast(e.message, false); return; }
  const reload = () => { refreshList('risk_cycles'); DETAILS.risk_cycles(id); };
  const pending = c.risks.filter(r => !r.assessed_in_cycle); const p = c.profile;
  const body = h('div', {}, h('div', {class: 'chips'}, display('risk_cycles', 'status', c.status), c.frozen ? pill('Sonuç donduruldu', 'purple') : null), h('br'),
    c.frozen ? h('div', {class: 'notice', text: `Dönem ${fmt.datetime(c.closed_at)} tarihinde kapandı; kapsam, ilerleme ve risk profili o anki hâliyle saklandı ve sonradan değişmez.`})
      : c.status === 'planned' ? h('div', {class: 'notice', text: 'Planlı dönem. Düzenle ile "Açık" durumuna alınınca değerlendirmeler bu döneme bağlanır; kapanınca sonuç dondurulur.'}) : null,
    statStrip([['İlerleme', c.progress_pct === null ? '—' : '%' + fmt.num(c.progress_pct, 0), c.progress_pct >= 90 ? 'good' : c.status === 'closed' ? 'warn' : ''],
      ['Kapsamdaki risk', c.in_scope], ['Değerlendirilen', c.assessed], ['Bekleyen', pending.length, pending.length ? 'warn' : 'good']]),
    h('div', {class: 'progress-row'}, progressBar(c.progress_pct)),
    section('Dönem', kv([['Şirket', c.company_id ? titleOf(refRecord('companies', c.company_id)) : 'Tüm şirketler'], ['Dönem', `${fmt.date(c.period_start)} – ${fmt.date(c.period_end)}`],
      ['Sorumlu', c.owner], ['Kapsam', c.scope], ['Açıklama', c.description]])),
    p ? section(`Dönem sonu risk profili (${fmt.date(p.as_of)})`, h('div', {}, statStrip([['Açık risk', fmt.num(p.total, 0)], ['Kritik', fmt.num(p.levels.critical || 0, 0), p.levels.critical ? 'bad' : ''],
      ['Yüksek', fmt.num(p.levels.high || 0, 0)], ['Ort. artık', p.avg_residual === null ? '—' : fmt.num(p.avg_residual, 2)], ['İştah üstü', fmt.num(p.above_appetite, 0), p.above_appetite ? 'bad' : 'good'], ['Tolerans üstü', fmt.num(p.above_tolerance, 0), p.above_tolerance ? 'bad' : 'good']]),
      heatMap(p.heat_residual, c.level_bounds, null, 'Dönem sonundaki artık risk dağılımı (her riskin dönem sonuna kadarki son değerlendirmesi).'))) : null,
    section(`Değerlendirme bekleyen riskler (${pending.length})`, recordList('supplier_risks', pending.slice(0, 60), {sub: r => r.owner, chips: r => [levelPill(r.risk_level)], none: 'Tüm riskler bu dönemde değerlendirildi'})),
    section(`Bu dönemde değerlendirilenler (${c.assessed})`, recordList('supplier_risks', c.risks.filter(r => r.assessed_in_cycle).slice(0, 60),
      {sub: r => `${r.owner} · ${fmt.datetime(r.assessed_in_cycle)}`, chips: r => [levelPill(r.risk_level)]})));
  Drawer.open(c.code + ' · ' + c.name, body, [canWrite('risk_cycles') && c.status !== 'closed' ? btn('Düzenle', () => recordForm('risk_cycles', c, {onsaved: reload}), 'secondary') : null], 'Risk değerlendirme dönemi');
};

// ------------------------------------------------------------------ iş sürekliliği panosu
const handbook = () => download('bc_plans/offline', `kriz-el-kitabi-${today()}.html`).then(() => toast('Kriz el kitabı indirildi; platform dışında güvenli bir yerde saklayın'));
function offlineCopyText(o) {
  if (!o.last_at) return o.plans ? 'Hiç alınmadı' : 'Onaylı plan yok';
  return `Son: ${fmt.date(o.last_at)} · ${personName(o.last_by)}` + (o.approved_after ? ` · sonra ${o.approved_after} plan onaylandı` : o.age_days > o.max_days ? ` · ${o.max_days} günü aştı` : '');
}
PAGES.bcm = async function bcmBoard() {
  setPage('Süreklilik Panosu', 'ISO 22301: iş etki analizleri (BİA), süreklilik planları ve tatbikatlar. Kritik süreçlerin plan ve tatbikatla karşılanıp karşılanmadığını gösterir.', [
    canWrite('bias') ? btn('+ Yeni BİA', () => createRecord('bias')) : null, canWrite('bc_exercises') ? btn('+ Tatbikat', () => createRecord('bc_exercises'), 'secondary') : null,
    canWrite('bc_exercise_programs') ? btn('+ Tatbikat programı', () => createRecord('bc_exercise_programs'), 'ghost') : null,
    META.can('manage') ? btn('Kriz el kitabı (çevrimdışı)', handbook, 'ghost') : null]);
  const d = await api('bcm/overview');
  const count = (arr, key) => (arr.find(x => x.key === key) || {}).count || 0;
  content(
    h('div', {class: 'cards'},
      metric('BİA kapsamı', fmt.pct(d.coverage_pct), `${d.processes_with_bia} / ${d.processes} ana süreç onaylı BİA ile`, d.coverage_pct >= 80 ? 'good' : d.coverage_pct >= 40 ? 'warn' : 'bad', () => Router.go('process-map')),
      metric('Onaylı BİA', fmt.num(count(d.bias, 'approved'), 0), `${count(d.bias, 'in_review')} onayda · ${count(d.bias, 'draft')} taslak`, '', () => Router.go('r/bias')),
      metric('Gözden geçirmesi geciken', fmt.num(d.bia_review_overdue + d.plan_review_overdue, 0), `${d.bia_review_overdue} BİA · ${d.plan_review_overdue} plan`, d.bia_review_overdue + d.plan_review_overdue ? 'warn' : 'good',
        () => Router.go(`r/bias?status=approved&review_date__lte=${today(-1)}`)),
      metric('Onaylı plan', fmt.num(d.plans_total, 0), d.plans_in_review ? `${d.plans_in_review} plan onay bekliyor` : 'Kriz anında devreye alınabilir', d.plans_in_review ? 'warn' : '',
        () => Router.go(d.plans_in_review ? 'r/bc_plans?status=in_review' : 'r/bc_plans?status=approved')),
      metric('Bu yıl tatbikat', fmt.num(d.exercises_year, 0), `${d.exercises_planned.length} planlı tatbikat`, d.exercises_year ? 'good' : 'warn', () => Router.go('r/bc_exercises')),
      metric('Çevrimdışı kopya', d.offline_copy.last_at ? fmt.date(d.offline_copy.last_at) : 'Yok', offlineCopyText(d.offline_copy), d.offline_copy.stale ? 'warn' : 'good',
        META.can('manage') ? handbook : null)),
    h('div', {class: 'grid two'},
      panel('Kritiklik dağılımı', donut(d.criticality.map(c => ({label: META.option('bias', 'criticality', c.key) || 'Belirlenmedi', value: c.count,
        color: {critical: 3, high: 6, medium: 2, low: 1}[c.key] ?? 5})), {center: String(d.criticality.reduce((a, x) => a + x.count, 0))}), null, 'MTPD\'ye göre'),
      panel('Yaklaşan tatbikatlar', recordList('bc_exercises', d.exercises_planned, {sub: x => `${fmt.date(x.planned_date)} · ${dueText(x.planned_date)}`,
        chips: x => [display('bc_exercises', 'exercise_type', x.exercise_type)], none: 'Planlı tatbikat yok'}))),
    h('div', {class: 'grid two'},
      panel('Tatbikatı yapılmamış veya geciken planlar', recordList('bc_plans', d.plans_not_exercised, {sub: p => p.last_exercise ? 'Son tatbikat ' + fmt.date(p.last_exercise) : 'Hiç tatbikat yapılmadı',
        chips: p => [display('bc_plans', 'status', p.status)], none: 'Tüm planlar son ' + d.exercise_months + ' ayda sınandı'}), null, `ISO 22301 8.5 · ${d.exercise_months} ay`),
      panel('RTO açıkları (tatbikat sonuçları)', recordList('bc_exercises', d.rto_gaps, {sub: x => `Hedef ${x.target_recovery_minutes} dk · gerçekleşen ${x.achieved_recovery_minutes} dk · ${x.plan_code || ''}`,
        chips: x => [pill(`+${x.achieved_recovery_minutes - x.target_recovery_minutes} dk`, 'bad')], none: 'Tatbikatlarda hedef süre aşılmadı'}))),
    h('div', {class: 'grid two'},
      panel('Planı olmayan kritik BİA\'lar', recordList('bias', d.critical_without_plan, {chips: b => [display('bias', 'criticality', b.criticality)], none: 'Kritik BİA\'ların hepsi bir planla karşılanıyor'})),
      panel('Destek dışı veya riskli uygulamaya bağımlı BİA\'lar', recordList('bias', d.eos_applications, {sub: b => `${b.ci_name} · ${META.option('ci_exposures', 'rule', b.rule)}`,
        none: 'Bağımlı uygulamalarda açık CMDB maruziyeti yok'}), null, 'CMDB maruziyetleri')),
    h('div', {class: 'grid two'},
      panel('Tatbikat programları', recordList('bc_exercise_programs', d.programs, {sub: g => `${fmt.date(g.period_start)} – ${fmt.date(g.period_end)}`,
        chips: g => [display('bc_exercise_programs', 'status', g.status)], none: 'Etkin veya taslak tatbikat programı yok'}), null, 'ISO 22301 8.5'),
      panel('Bu yıl iptal edilen tatbikatlar', recordList('bc_exercises', d.exercises_cancelled, {sub: x => `${fmt.date(x.planned_date)} · ${x.cancel_reason || 'gerekçe girilmemiş'}`,
        chips: () => [pill('İptal', 'warn')], none: 'Bu yıl iptal edilen tatbikat yok'}))));
};

// ------------------------------------------------------------------ BİA detayı
const WINDOW_LABEL = {h1: '1 saat', h4: '4 saat', h8: '8 saat', d1: '1 gün', d3: '3 gün', w1: '1 hafta', w2: '2 hafta', m1: '1 ay'};
const IMPACT_LEVELS = ['1 · Önemsiz', '2 · Düşük', '3 · Orta', '4 · Yüksek', '5 · Çok yüksek'];
function hours(v) { if (v === null || v === undefined) return '—'; const n = Number(v); return n >= 24 && n % 24 === 0 ? `${n / 24} gün` : `${fmt.num(n, n > 0 && n < 1 ? 2 : 1)} saat`; }
// Gözden geçirildi (K-056): onaylı içerik hâlâ geçerli; sonraki tarih politikaya göre ileri alınır. İçerik değişecekse revizyon.
function reviewDialog(res, id, record, done) {
  const note = h('textarea', {id: 'rvNote', name: 'note', placeholder: 'Neye bakıldı (kapsam, RTO/RPO, bağımlılıklar, ekip ve iletişim), içerik hâlâ geçerli mi?'});
  const kind = res === 'bias' ? 'BİA' : 'Plan';
  const body = h('div', {}, h('p', {class: 'intro', text: `${kind} içeriği değişmeden geçerliyse gözden geçirmeyi kaydedin; sonraki gözden geçirme tarihi Politika Parametreleri'ndeki aralık (bcm.review_months) kadar ileri alınır. İçerik değişecekse bunun yerine "Revizyona al" kullanın.`}),
    h('label', {class: 'field', for: 'rvNote'}, 'Gözden geçirme notu', h('div', {class: 'control'}, note)), h('div', {class: 'notice bad wide form-error hidden', role: 'alert'}));
  Modal.open(`Gözden geçirildi: ${record.code}`, body, [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Kaydet', async () => {
      if (note.value.trim().length < 10) { showErrors(body, {note: 'En az 10 karakter'}, 'Gözden geçirme notunu yazın'); return; }
      const r = await api(`${res}/${id}/transition`, {method: 'POST', body: {action: 'review', note: note.value.trim()}});
      Modal.close(); toast('Gözden geçirme kaydedildi; sonraki tarih ' + fmt.date(r.review_date)); done();
    })]);
}
// K-069 (BCM-AN-07/17): bağ ve satırlar silinmez; "Kaldır" ile geçmişte kalır, "Geri al" ile döner.
function linkStatus(res, linkId, status, done) {
  return btn(status === 'removed' ? 'Kaldır' : 'Geri al', async () => {
    await api(`${res}/${linkId}`, {method: 'PATCH', body: {status}}); invalidate(res);
    toast(status === 'removed' ? 'Kaldırıldı; "Kaldırılanlar" listesinden geri alınabilir' : 'Geri alındı'); done();
  }, 'ghost small');
}
function removedSection(groups, can, done) {
  const filled = groups.filter(([, , items]) => items.length);
  if (!filled.length) return null;
  const n = filled.reduce((a, [, , items]) => a + items.length, 0);
  return section(`Kaldırılanlar (${n})`, h('ul', {class: 'mini'}, filled.map(([label, res, items, name]) => items.map(it => h('li', {class: 'removed-row'},
    h('div', {class: 'test-head'}, h('span', {}, h('span', {class: 'muted small', text: label + ': '}), h('s', {text: name(it)})), can ? linkStatus(res, it.link_id, 'active', done) : null))))));
}
// Onay görüntüleri (BCM-AN-02): her onayda içerik değiştirilemez sürüm olarak saklanır
function versionsTab(res, record) {
  return h('div', {}, h('p', {class: 'intro', text: 'Her onayda içeriğin değiştirilemez görüntüsü saklanır (ISO 22301 7.5.3). Bir sürümü açarak onay anındaki içeriği görün; revizyonda yapılan değişiklikler önceki sürümü değiştirmez.'}),
    record.versions.length ? h('ul', {class: 'mini'}, record.versions.map(v => {
      const li = h('li', {class: 'link', tabindex: '0'}, h('strong', {text: `Sürüm ${v.version}`}), h('span', {class: 'cell-sub', text: `${fmt.datetime(v.approved_at)} · onaylayan ${personName(v.approved_by)}`}));
      const go = () => versionDialog(res, record, v);
      li.addEventListener('click', go); li.addEventListener('keydown', e => { if (e.key === 'Enter') go(); });
      return li;
    })) : h('div', {class: 'muted small', text: 'Henüz onaylanmış sürüm yok'}));
}
async function versionDialog(res, record, v) {
  const full = await api(`bcm_versions/${v.id}`); let c = {};
  try { c = JSON.parse(full.content_json || '{}'); } catch (e) { c = {}; }
  const r = c.record || {};
  const items = (title, rows, text) => rows && rows.length ? section(`${title} (${rows.length})`, h('ul', {class: 'mini plain'}, rows.map(i => h('li', {text: text(i)})))) : null;
  const body = res === 'bias' ? h('div', {},
    statStrip([['MTPD', hours(r.mtpd_hours)], ['RTO', hours(r.rto_hours)], ['RPO', hours(r.rpo_hours)], ['Kritiklik', r.criticality ? META.option('bias', 'criticality', r.criticality) : '—']]),
    section('Kapsam ve gereksinimler', kv([['Başlık', r.title], ['Sahip', personName(r.owner)], ['Asgari personel', r.min_staff], ['Asgari hizmet seviyesi (MBCO)', r.mbco],
      ['Hayati kayıtlar', r.vital_records], ['Geçici çözüm', r.workaround]])),
    items('Uygulamalar', c.applications, a => `${a.code} · ${a.name} — gerekli RTO ${hours(a.required_rto_hours)}`),
    items('Tedarikçiler', c.suppliers, s => `${s.code} · ${s.name}` + (s.committed_rto_hours !== null && s.committed_rto_hours !== undefined ? ` — RTO taahhüdü ${hours(s.committed_rto_hours)}` : '')),
    items('Riskler', c.risks, x => `${x.code} · ${x.title}`),
    items('Kaynak gereksinimleri', c.resources, x => `${META.option('bia_resources', 'resource_type', x.resource_type)}: ${x.name}` + (x.quantity !== null && x.quantity !== undefined ? ` (${x.quantity})` : '')),
    h('p', {class: 'muted small', text: `Etki matrisi: ${(c.impacts || []).length} hücre.`}))
    : h('div', {},
      section('Plan', kv([['Başlık', r.title], ['Tür', r.plan_type ? META.option('bc_plans', 'plan_type', r.plan_type) : null], ['Kapsam', r.scope], ['Devreye alma ölçütü', r.activation_criteria],
        ['Strateji', r.strategy], ['Ekip', r.team], ['İletişim', r.communication]])),
      items('Adımlar', c.steps, s => `${META.option('bc_plan_steps', 'phase', s.phase)} · ${s.position}. ${s.action}` + (s.responsible ? ` — ${s.responsible}` : '')),
      items('Kurtarılacak uygulamalar', c.applications, a => `${a.recovery_order}. ${a.name} — hedef RTO ${hours(a.target_rto_hours)}`),
      items("Kapsadığı BİA'lar", c.bias, b => `${b.code} · ${b.title} (RTO ${hours(b.rto_hours)})`),
      items('Strateji seçenekleri', c.strategies, s => `${s.title} — ${META.option('bc_strategies', 'decision', s.decision)}`));
  Modal.open(`${record.code} · sürüm ${v.version}`, h('div', {}, h('p', {class: 'intro', text: `${fmt.datetime(v.approved_at)} tarihinde ${personName(v.approved_by)} tarafından onaylanan içerik. Bu görüntü değiştirilemez.`}), body),
    [btn('Kapat', () => Modal.close(), 'secondary')], true);
}
const MANAGERS = ['ADMIN', 'SUPPLIER_MANAGER'];
FORM_SKIP.bia_applications = FORM_SKIP.bia_suppliers = FORM_SKIP.bia_risks = FORM_SKIP.bia_resources = ['status'];
FORM_SKIP.bc_plan_steps = FORM_SKIP.bc_plan_applications = ['status'];
FORM_SKIP.bc_exercises = ['status', 'cancel_reason', 'actual_date', 'achieved_recovery_minutes', 'outcome', 'lessons_learned', 'report'];

DETAILS.bias = async function biaDetail(id, tab) {
  await Promise.all(['processes', 'companies', 'org_units'].map(r => list(r).catch(() => [])));
  let b; try { b = await api(`bias/${id}/context`); } catch (e) { toast(e.message, false); return; }
  const can = canWrite('bias'); const editable = can && b.status === 'draft';
  const reload = t => { refreshList('bias'); DETAILS.bias(id, t); };
  const act = (action, note) => api(`bias/${id}/transition`, {method: 'POST', body: {action, note}}).then(() => { toast('Kaydedildi'); reload(); });
  const categories = META.field('bia_impacts', 'category').options; const windows = b.windows.map(w => w.key);
  const mtpdWindow = b.windows.find(w => w.hours === b.mtpd_hours)?.key;
  const level = (cat, win) => (b.impacts.find(i => i.category === cat && i.time_window === win) || {}).level;
  const matrix = (edit) => {
    const table = h('table', {class: 'matrix'}, h('thead', {}, h('tr', {}, h('th', {text: 'Etki kategorisi'}), windows.map(w => h('th', {text: WINDOW_LABEL[w] || w, class: w === mtpdWindow ? 'mtpd-col' : ''})))));
    const tbody = h('tbody');
    for (const c of categories) {
      tbody.append(h('tr', {}, h('th', {text: c.label}), windows.map(w => {
        const v = level(c.value, w);
        if (!edit) return h('td', {}, h('span', {class: `cellv lv${v || 0}${w === mtpdWindow && v >= b.intolerable_level ? ' mtpd' : ''}`, text: v || '—'}));
        const sel = h('select', {class: 'lv' + (v || 1), dataset: {cat: c.value, win: w}, 'aria-label': `${c.label} · ${WINDOW_LABEL[w]}`},
          IMPACT_LEVELS.map((t, i) => h('option', {value: i + 1, text: i + 1, title: t, selected: (v || 1) === i + 1})));
        sel.addEventListener('change', () => {          // etki zamanla azalamaz: sonraki hücreler en az bu değere çıkar, öncekiler en çok bu değere iner
          const row = [...sel.closest('tr').querySelectorAll('select')]; const at = row.indexOf(sel); const v = Number(sel.value);
          row.forEach((other, i) => { const ov = Number(other.value); if ((i > at && ov < v) || (i < at && ov > v)) other.value = String(v); other.className = 'lv' + other.value; });
        });
        return h('td', {}, sel);
      })));
    }
    table.append(tbody);
    return h('div', {class: 'tablewrap plain'}, table);
  };
  const impacts = () => h('div', {},
    h('p', {class: 'intro', text: `Her kategori için kesintinin süresine göre etki seviyesi (1–5). Seviyenin ilk kez ${b.intolerable_level} ve üstüne çıktığı süre MTPD'dir (en uzun katlanılabilir kesinti); RTO bu sürenin altında olmalıdır. Etki zamanla azalamaz.`}),
    matrix(false), h('div', {class: 'legend'}, IMPACT_LEVELS.map((t, i) => h('span', {}, h('i', {class: `cellv-dot lv${i + 1}`}), t))),
    editable ? h('p', {}, btn('Etki matrisini düzenle', () => {
      const m = matrix(true);
      Modal.open('Etki matrisi: ' + b.code, h('div', {}, h('p', {class: 'intro', text: 'Seviyeleri seçin. Kaydettiğinizde MTPD ve kritiklik yeniden hesaplanır.'}), m), [
        btn('Vazgeç', () => Modal.close(), 'secondary'),
        btn('Kaydet', async () => {
          const impacts = [...m.querySelectorAll('select')].map(sel => ({category: sel.dataset.cat, time_window: sel.dataset.win, level: Number(sel.value)}));
          await api(`bias/${id}/impacts`, {method: 'POST', body: {impacts}}); Modal.close(); toast('Etki matrisi kaydedildi'); reload('impacts');
        })], true);
    }, 'secondary small')) : b.status !== 'draft' && can ? h('div', {class: 'muted small', text: 'Onaya gönderilmiş veya onaylı BİA değiştirilmez; değişiklik için revizyona alın.'}) : null);
  // bağ ve kaynak formları: BİA'ya geri döner; bağın BİA'sı değiştirilmez
  const addLink = (res, defaults, t) => recordForm(res, null, {defaults: {bia_id: id, ...defaults}, skip: ['status', 'bia_id'], onsaved: () => reload(t)});
  const editLink = (res, linkId, t) => async () => recordForm(res, await api(`${res}/${linkId}`), {skip: ['status', 'bia_id'], onsaved: () => reload(t)});
  const rowActions = (res, t) => editable && META.def(res)?.can_write ? x => [btn('Düzenle', editLink(res, x.link_id, t), 'ghost small'), linkStatus(res, x.link_id, 'removed', () => reload(t))] : null;
  const rpoGap = a => b.rpo_hours !== null && (a.backup_interval_hours === null || Number(a.backup_interval_hours) > Number(b.rpo_hours));
  const openRisk = async () => {
    await ensurePeople();
    const names = ['title', 'category', 'cause', 'risk_event', 'consequence', 'likelihood', 'impact', 'owner'];
    const fields = names.map(n => META.field('supplier_risks', n)).filter(Boolean);
    const initial = {category: 'continuity', likelihood: 3, impact: 3, owner: b.owner};
    const form = h('form', {class: 'formgrid', novalidate: true}, h('div', {class: 'notice bad wide form-error hidden', role: 'alert'}), fields.map(f => inputFor('supplier_risks', f, initial[f.name] ?? null)));
    Modal.open('BİA\'dan risk aç: ' + b.code, h('div', {}, h('p', {class: 'intro', text: 'Risk kaydı "İş etki analizi" kaynağıyla açılır; süreç, şirket ve birim BİA\'dan gelir, etkilenen hizmet süreçtir ve risk bu BİA\'ya bağlanır. Değerlendirmeyi risk ekranından yapın.'}), form), [
      btn('Vazgeç', () => Modal.close(), 'secondary'),
      btn('Risk aç', async () => {
        const {data, errors} = readForm(form, 'supplier_risks', fields);
        if (Object.keys(errors).length) { showErrors(form, errors, 'Eksik veya hatalı alanları düzeltin'); return; }
        for (const k of Object.keys(data)) if (data[k] === null) delete data[k];
        try { await api(`bias/${id}/risk`, {method: 'POST', body: data}); } catch (e) { showErrors(form, {}, e.message); throw e; }
        Modal.close(); invalidate('supplier_risks'); toast('Risk açıldı ve BİA\'ya bağlandı'); reload('deps');
      })], true);
  };
  const deps = () => h('div', {},
    section(`Uygulama bağımlılıkları (${b.applications.length})`, recordList('cmdb_cis', b.applications, {
      sub: a => [`Gerekli RTO ${hours(a.required_rto_hours)}`, `yedekleme aralığı ${a.backup_interval_hours !== null ? hours(a.backup_interval_hours) : 'tanımsız'}`, META.option('cmdb_cis', 'ci_class', a.ci_class)].join(' · '),
      chips: a => [a.business_criticality ? display('cmdb_cis', 'business_criticality', a.business_criticality) : null, ...(a.exposures || []).map(x => pill(META.option('ci_exposures', 'rule', x.rule || x), 'bad')),
        rpoGap(a) ? pill('RPO doğrulanamıyor', 'warn') : null],
      actions: rowActions('bia_applications', 'deps'), none: 'CMDB\'den uygulama bağlanmadı'}),
      editable && META.def('bia_applications')?.can_write ? btn('+ Uygulama', () => addLink('bia_applications', {required_rto_hours: b.rto_hours}, 'deps'), 'ghost small') : null),
    section(`Tedarikçi bağımlılıkları (${b.suppliers.length})`, recordList('suppliers', b.suppliers, {
      sub: s => [s.committed_rto_hours !== null ? `RTO taahhüdü ${hours(s.committed_rto_hours)}` : 'RTO taahhüdü girilmedi',
        s.alternative ? 'alternatif: ' + META.option('bia_suppliers', 'alternative', s.alternative) : 'alternatif belirtilmedi', s.engagement_code, s.note].filter(Boolean).join(' · '),
      chips: s => [display('suppliers', 'tier', s.tier), s.open_risks ? pill(`${s.open_risks} açık risk`, 'warn') : null,
        b.rto_hours !== null && s.committed_rto_hours !== null && Number(s.committed_rto_hours) > Number(b.rto_hours) ? pill('Taahhüt RTO\'yu aşıyor', 'bad') : null],
      actions: rowActions('bia_suppliers', 'deps'), none: 'Tedarikçi bağımlılığı yok'}),
      editable && META.def('bia_suppliers')?.can_write ? btn('+ Tedarikçi', () => addLink('bia_suppliers', {}, 'deps'), 'ghost small') : null),
    b.indirect_suppliers.length ? section(`Dolaylı tedarikçi bağımlılıkları (${b.indirect_suppliers.length})`, h('div', {},
      h('p', {class: 'muted small', text: 'CMDB\'de bağımlı uygulamanın "Destek veren tedarikçi" alanından gelir; doğrudan bağımlılık olarak eklemek için "+ Tedarikçi" kullanın.'}),
      recordList('suppliers', b.indirect_suppliers, {sub: s => 'Uygulama üzerinden: ' + s.via.join(', '), chips: s => [display('suppliers', 'tier', s.tier), s.open_risks ? pill(`${s.open_risks} açık risk`, 'warn') : null]}))) : null,
    section(`İlgili riskler (${b.risks.length})`, recordList('supplier_risks', b.risks, {chips: r => [levelPill(r.risk_level), display('supplier_risks', 'status', r.status)],
      actions: editable && META.def('bia_risks')?.can_write ? r => [linkStatus('bia_risks', r.link_id, 'removed', () => reload('deps'))] : null, none: 'Bağlı risk yok'}),
      editable && META.def('bia_risks')?.can_write ? h('span', {class: 'toolbar'}, btn('+ Risk bağla', () => addLink('bia_risks', {}, 'deps'), 'ghost small'),
        canWrite('supplier_risks') ? btn('Risk aç', openRisk, 'ghost small') : null) : null),
    removedSection([['Uygulama', 'bia_applications', b.removed.applications, x => `${x.code} · ${x.name}`], ['Tedarikçi', 'bia_suppliers', b.removed.suppliers, x => `${x.code} · ${x.name}`],
      ['Risk', 'bia_risks', b.removed.risks, x => `${x.code} · ${x.title}`]], editable, () => reload('deps')));
  // kaynak gereksinimleri (BCM-AN-06): hayati kayıt veri kataloğundaki tabloya bağlanabilir
  const resourceForm = async x => {
    const catalog = hasModule('datagov');
    const tables = catalog ? (await api('data_tables?limit=1000').catch(() => [])).filter(t => t.status !== 'removed').sort((p, q) => String(p.name).localeCompare(String(q.name), TR)) : [];
    const sel = h('select', {id: 'brTable'}, h('option', {value: '', text: '— Bağlanmadı —'}),
      tables.map(t => h('option', {value: t.id, text: (t.business_name ? `${t.business_name} — ` : '') + (t.schema_name ? `${t.schema_name}.` : '') + t.name, selected: x && x.data_table_id === t.id})));
    const extra = catalog ? h('label', {class: 'field wide', for: 'brTable'}, 'Veri kataloğundaki tablo (hayati kayıt için)', h('div', {class: 'control'}, sel)) : null;
    recordForm('bia_resources', x, {defaults: {bia_id: id, resource_type: 'staff'}, skip: ['status', 'bia_id', 'data_table_id'], extra, title: x ? 'Kaynak gereksinimi: ' + x.name : 'Yeni kaynak gereksinimi',
      collect: () => (catalog ? {data_table_id: sel.value ? Number(sel.value) : null} : {}), onsaved: () => reload('resources')});
  };
  const resources = () => h('div', {}, h('p', {class: 'intro', text: 'Süreci MTPD içinde sürdürmek için gereken kaynaklar (ISO 22301 8.2.2): personel, çalışma yeri, ekipman ve hayati kayıtlar. Hayati kayıt veri kataloğundaki tabloya bağlanabilir.'}),
    META.field('bia_resources', 'resource_type').options.map(o => {
      const items = b.resources.filter(x => x.resource_type === o.value);
      return items.length ? section(`${o.label} (${items.length})`, recordList('bia_resources', items, {
        sub: x => [x.quantity !== null ? `miktar ${x.quantity}` : null, x.needed_within_hours !== null ? `${hours(x.needed_within_hours)} içinde` : null, x.data_table_name ? 'tablo: ' + x.data_table_name : null, x.note].filter(Boolean).join(' · '),
        open: x => (editable ? resourceForm(x) : null),
        actions: editable ? x => [linkStatus('bia_resources', x.id, 'removed', () => reload('resources'))] : null})) : null;
    }),
    !b.resources.length ? h('div', {class: 'muted small', text: 'Kaynak gereksinimi girilmedi'}) : null,
    editable && META.def('bia_resources')?.can_write ? h('p', {}, btn('+ Kaynak', () => resourceForm(null), 'ghost small')) : null,
    removedSection([['Kaynak', 'bia_resources', b.removed.resources, x => x.name]], editable, () => reload('resources')));
  const summary = () => h('div', {},
    b.status === 'draft' && b.return_note ? h('div', {class: 'notice warn'}, h('strong', {text: 'İade edildi: '}), b.return_note) : null,
    b.successor ? h('div', {class: 'notice'}, 'Bu BİA geçmiş kayıttır; yerini ', h('a', {href: '#/r/bias/' + b.successor.id, text: `${b.successor.code} · ${b.successor.title}`}),
      ' aldı. Süreç haritası, planlar ve raporlar geçerli BİA\'yı kullanır.') : null,
    statStrip([['MTPD', hours(b.mtpd_hours), b.mtpd_hours === null ? 'warn' : ''], ['RTO', hours(b.rto_hours), b.rto_hours === null ? 'warn' : ''], ['RPO', hours(b.rpo_hours)],
      ['Kritiklik', b.criticality ? META.option('bias', 'criticality', b.criticality) : '—', {critical: 'bad', high: 'warn'}[b.criticality] || ''], ['Sürüm', b.version ? 'v' + b.version : '—']]),
    b.rto_hours !== null && b.mtpd_hours !== null && Number(b.rto_hours) > Number(b.mtpd_hours) ? h('div', {class: 'notice bad', text: 'RTO, MTPD\'den büyük olamaz.'}) : null,
    section(`Açıklar (${b.gaps.length})`, b.gaps.length ? h('ul', {class: 'mini plain'}, b.gaps.map(g => h('li', {}, pill('Açık', 'warn'), ' ', g)))
      : h('div', {class: 'muted small', text: 'Bağımlılıklarda açık bulunmadı'})),
    section('Kapsam', kv([['Süreç', b.process_id ? h('a', {href: '#/r/processes/' + b.process_id, text: titleOf(refRecord('processes', b.process_id))}) : null],
      ['Şirket', display('bias', 'company_id', b.company_id)], ['Birim', display('bias', 'org_unit_id', b.org_unit_id)], ['Sahip', personName(b.owner)],
      ['Yoğun dönemler', b.peak_periods], ['Asgari personel', b.min_staff], ['Lokasyonlar', b.locations]])),
    section('Süreklilik gereksinimleri', kv([['Asgari hizmet seviyesi (MBCO)', b.mbco], ['Hayati kayıtlar', b.vital_records], ['Geçici çözüm', b.workaround], ['Açıklama', b.description]])),
    section('Onay ve gözden geçirme', kv([['Hazırlayan', personName(b.prepared_by)], ['Onaylayan', personName(b.approved_by)], ['Onay zamanı', fmt.datetime(b.approved_at)],
      ['Sonraki gözden geçirme', b.review_date ? h('span', {}, fmt.date(b.review_date), late(b.review_date) && b.status === 'approved' ? h('span', {}, ' ', pill('Gecikti', 'bad')) : null) : null],
      ['Son gözden geçirme', b.last_reviewed_at ? `${fmt.datetime(b.last_reviewed_at)} · ${personName(b.last_reviewed_by)}` : null]])),
    b.predecessors.length ? section(`Önceki BİA'lar (${b.predecessors.length})`, recordList('bias', b.predecessors, {sub: p => p.approved_at ? 'Onay ' + fmt.date(p.approved_at) : ''})) : null,
    section(`Kapsayan planlar (${b.plans.length})`, recordList('bc_plans', b.plans, {chips: p => [display('bc_plans', 'status', p.status), display('bc_plans', 'plan_type', p.plan_type)],
      none: 'Bu BİA henüz bir süreklilik planında yer almıyor'})));
  const items = [{key: 'summary', label: 'Özet', render: summary}, {key: 'impacts', label: 'Etki matrisi', render: impacts},
    {key: 'deps', label: 'Bağımlılıklar', count: b.applications.length + b.suppliers.length + b.risks.length, render: deps},
    {key: 'resources', label: 'Kaynaklar', count: b.resources.length, render: resources},
    {key: 'versions', label: 'Sürümler', count: b.versions.length, render: () => versionsTab('bias', b)}];
  const managers = MANAGERS.includes(S.me.role);
  Drawer.open(b.code + ' · ' + b.title, h('div', {}, h('div', {class: 'chips'}, display('bias', 'status', b.status), b.criticality ? display('bias', 'criticality', b.criticality) : null), h('br'), tabs(items, tab)), [
    editable ? btn('Düzenle', () => recordForm('bias', b, {onsaved: () => reload()}), 'secondary') : null,
    can && b.status === 'draft' ? btn('Onaya gönder', () => act('submit')) : null,
    managers && b.status === 'in_review' ? btn('Onayla', () => act('approve')) : null,
    managers && b.status === 'in_review' ? btn('İade et', () => transition('BİA\'yı iade et: ' + b.code, 'BİA taslağa döner; gerekçe hazırlayana ve sahibine iletilir. Hazırlayan ve sahip kendi kaydını onaylayamaz veya iade edemez.',
      'İade gerekçesi', 'İade et', note => act('return', note)), 'secondary') : null,
    b.status === 'approved' && (META.can('manage') || (b.owner === S.me.username && META.can('write'))) ? btn('Gözden geçirildi', () => reviewDialog('bias', id, b, reload), 'secondary') : null,
    can && b.status === 'approved' ? btn('Revizyona al', () => act('revise'), 'secondary') : null,
    META.can('manage') && !['archived', 'superseded'].includes(b.status) ? btn('Arşivle', () => confirmDialog('BİA arşivlensin mi?', 'Arşivlenen BİA kapsam ve raporlardan çıkar.', 'Arşivle', 'danger').then(ok => ok && act('archive')), 'ghost') : null],
  'İş etki analizi');
};
CREATE.bias = defaults => recordForm('bias', null, {defaults: {owner: S.me.username, ...defaults}, skip: ['mtpd_hours'],
  onsaved: r => { refreshList('bias'); openRecord('bias', r.id); },
  extra: h('div', {class: 'notice wide', text: 'Kaydettikten sonra etki matrisini doldurun: MTPD ve kritiklik matristen hesaplanır. RTO, MTPD\'yi aşamaz.'})});

// ------------------------------------------------------------------ süreklilik planı ve tatbikat
const PHASES = [['activation', 'Devreye alma'], ['response', 'Müdahale'], ['recovery', 'Kurtarma'], ['resumption', 'Normale dönüş']];
DETAILS.bc_plans = async function planDetail(id, tab) {
  await list('companies');
  let p; try { p = await api(`bc_plans/${id}/context`); } catch (e) { toast(e.message, false); return; }
  const can = canWrite('bc_plans'); const draft = p.status === 'draft'; const editable = draft && can;
  const reload = t => { refreshList('bc_plans'); DETAILS.bc_plans(id, t); };
  const act = (action, note) => api(`bc_plans/${id}/transition`, {method: 'POST', body: {action, note}}).then(() => { toast('Kaydedildi'); reload(); });
  // sıralama (BCM-AN-17): yukarı / aşağı; sunucu etkin satırları 1'den numaralar
  const move = async (kind, phase, rows, i, d) => {
    const ids = rows.map(x => (kind === 'steps' ? x.id : x.link_id)); [ids[i], ids[i + d]] = [ids[i + d], ids[i]];
    await api(`bc_plans/${id}/order`, {method: 'POST', body: {kind, phase, ids}}); invalidate(kind === 'steps' ? 'bc_plan_steps' : 'bc_plan_applications');
    reload(kind === 'steps' ? 'steps' : 'scope');
  };
  const rowTools = (kind, phase, rows, i, res, linkId, extra) => editable ? h('span', {class: 'toolbar', onclick: e => e.stopPropagation()},
    btn('↑', () => move(kind, phase, rows, i, -1), 'ghost small', {disabled: i === 0, title: 'Yukarı taşı', 'aria-label': 'Yukarı taşı'}),
    btn('↓', () => move(kind, phase, rows, i, 1), 'ghost small', {disabled: i === rows.length - 1, title: 'Aşağı taşı', 'aria-label': 'Aşağı taşı'}),
    extra || null, linkStatus(res, linkId, 'removed', () => reload(kind === 'steps' ? 'steps' : 'scope'))) : null;
  const stepForm = (x, defaults) => recordForm('bc_plan_steps', x, {defaults, skip: ['status', 'plan_id', 'position'], onsaved: () => reload('steps')});
  const steps = () => h('div', {}, PHASES.map(([phase, label]) => {
    const items = p.steps.filter(x => x.phase === phase);
    return section(`${label} (${items.length})`, items.length ? h('ol', {class: 'steps-list'}, items.map((x, i) => h('li', {class: editable ? 'link' : '', onclick: editable ? () => stepForm(x) : null},
      h('div', {class: 'test-head'}, h('strong', {text: x.action}), rowTools('steps', phase, items, i, 'bc_plan_steps', x.id)),
      h('span', {class: 'cell-sub', text: [x.responsible, x.target_minutes ? `hedef ${x.target_minutes} dk` : null].filter(Boolean).join(' · ')}))))
      : h('div', {class: 'muted small', text: 'Adım yok'}), editable ? btn('+ Adım', () => stepForm(null, {plan_id: id, phase, position: items.length + 1}), 'ghost small') : null);
  }), removedSection([['Adım', 'bc_plan_steps', p.removed.steps.map(x => ({...x, link_id: x.id})), x => `${META.option('bc_plan_steps', 'phase', x.phase)} · ${x.action}`]], editable, () => reload('steps')),
  !draft ? h('div', {class: 'muted small', text: 'Onaya gönderilmiş veya onaylı planın adımları değiştirilmez; değişiklik için revizyona alın.'}) : null);
  const appForm = async linkId => recordForm('bc_plan_applications', await api(`bc_plan_applications/${linkId}`), {skip: ['status', 'plan_id', 'ci_id', 'recovery_order'], onsaved: () => reload('scope')});
  const scope = () => h('div', {},
    section(`Kapsadığı BİA'lar (${p.bias.length})`, recordList('bias', p.bias, {sub: b => `RTO ${hours(b.rto_hours)} · MTPD ${hours(b.mtpd_hours)}`,
      chips: b => [b.criticality ? display('bias', 'criticality', b.criticality) : null, display('bias', 'status', b.status)], none: 'BİA bağlanmadı'}), editable ? btn('BİA seç', async () => {
      const all = await list('bias', true);
      const ids = await pickMany('Planın kapsadığı BİA\'lar', all.filter(x => !['archived', 'superseded'].includes(x.status) || p.bias.some(y => y.id === x.id)), p.bias.map(x => x.id),
        {label: x => `${x.code} · ${x.title} (${META.option('bias', 'status', x.status)})`, intro: 'BCP, DRP ve pandemi planı onay için kapsamda en az bir onaylı BİA ister (bcm.plan_bia_required_types).'});
      if (ids) { await api(`bc_plans/${id}/bias`, {method: 'POST', body: {bia_ids: ids}}); toast('Kapsam kaydedildi'); reload('scope'); }
    }, 'ghost small') : null),
    section(`Kurtarılacak uygulamalar (${p.applications.length})`, p.applications.length ? h('ol', {class: 'steps-list'}, p.applications.map((a, i) => h('li', {class: 'link', onclick: () => openRecord('cmdb_cis', a.id)},
      h('div', {class: 'test-head'}, h('strong', {text: `${a.recovery_order}. ${a.name}`}), rowTools('applications', null, p.applications, i, 'bc_plan_applications', a.link_id, btn('Düzenle', () => appForm(a.link_id), 'ghost small'))),
      h('span', {class: 'cell-sub', text: `${a.code} · hedef RTO ${hours(a.target_rto_hours)}`})))) : h('div', {class: 'muted small', text: 'Uygulama yok'}),
      editable && META.def('bc_plan_applications')?.can_write ? btn('+ Uygulama', () => recordForm('bc_plan_applications', null, {defaults: {plan_id: id, recovery_order: p.applications.length + 1}, skip: ['status', 'plan_id', 'recovery_order'], onsaved: () => reload('scope')}), 'ghost small') : null),
    removedSection([['Uygulama', 'bc_plan_applications', p.removed.applications, x => `${x.code} · ${x.name}`]], editable, () => reload('scope')));
  const strategyForm = x => recordForm('bc_strategies', x, {defaults: {plan_id: id, decision: 'proposed'}, skip: ['plan_id'], title: x ? 'Strateji seçeneği: ' + x.title : 'Yeni strateji seçeneği',
    extra: h('div', {class: 'notice wide', text: 'BİA yalnızca planın kapsadığı BİA\'lardan seçilir. Seçilen veya reddedilen seçenek gerekçe ister.'}), onsaved: () => reload('strategies')});
  const strategies = () => h('div', {}, h('p', {class: 'intro', text: 'ISO 22301 8.3: kurtarma için değerlendirilen seçenekler, kurtarma süresi ve maliyetiyle. Seçilen seçeneğin kurtarma süresi kapsamdaki en kısa RTO\'yu aşmamalıdır; aşarsa planda uyarı görünür.'}),
    recordList('bc_strategies', p.strategies, {
      sub: s => [META.option('bc_strategies', 'strategy_type', s.strategy_type), s.recovery_hours !== null ? `kurtarma ${hours(s.recovery_hours)}` : null,
        s.estimated_cost !== null ? `maliyet ${fmt.num(Number(s.estimated_cost), 0)}` : null, s.bia_code, s.rationale].filter(Boolean).join(' · '),
      chips: s => [pill(META.option('bc_strategies', 'decision', s.decision), {selected: 'good', rejected: 'neutral', proposed: 'warn'}[s.decision] || 'neutral')],
      open: s => (editable ? strategyForm(s) : null), none: 'Strateji seçeneği girilmedi'}),
    editable && META.def('bc_strategies')?.can_write ? h('p', {}, btn('+ Seçenek', () => strategyForm(null), 'ghost small')) : null);
  const exercises = () => h('div', {}, recordList('bc_exercises', p.exercises, {sub: x => [fmt.date(x.actual_date || x.planned_date), META.option('bc_exercises', 'exercise_type', x.exercise_type), x.cancel_reason ? 'İptal: ' + x.cancel_reason : null].filter(Boolean).join(' · '),
    chips: x => [display('bc_exercises', 'status', x.status), x.outcome ? display('bc_exercises', 'outcome', x.outcome) : null], none: 'Tatbikat yok'}),
    canWrite('bc_exercises') && p.status === 'approved' ? h('p', {}, btn('+ Tatbikat planla', () => createRecord('bc_exercises', {plan_id: id}), 'secondary small')) : null,
    canWrite('bc_exercises') && p.status !== 'approved' ? h('div', {class: 'muted small', text: 'Tatbikat yalnızca onaylı plana açılır (ISO 22301 8.5).'}) : null);
  const fb = p.feedback_exercise;
  const summary = () => h('div', {},
    p.status === 'draft' && p.return_note ? h('div', {class: 'notice warn'}, h('strong', {text: 'İade edildi: '}), p.return_note) : null,
    p.missing.length ? h('div', {class: 'notice warn'}, h('strong', {text: 'Onaydan önce tamamlayın: '}), p.missing.join(', ')) : null,
    p.warnings.length ? h('div', {class: 'notice warn'}, h('strong', {text: 'Tutarlılık uyarıları'}), h('ul', {}, p.warnings.map(w => h('li', {text: w})))) : null,
    fb ? h('div', {class: 'notice bad'}, h('strong', {text: 'Tatbikat sonrası gözden geçirme: '}), `${fb.code} ${fb.title} sonucu "${META.option('bc_exercises', 'outcome', fb.outcome)}". `,
      'Planı gözden geçirin; içerik değişecekse revizyona alın (ISO 22301 8.6).') : null,
    statStrip([['Sürüm', p.version], ['Adım', p.steps.length], ['BİA', p.bias.length], ['Strateji', p.strategies.length], ['Son tatbikat', p.last_exercise ? fmt.date(p.last_exercise.actual_date) : 'Yok', p.last_exercise ? '' : 'warn']]),
    p.exercise_due && p.exercise_due < today() ? h('div', {class: 'notice warn', text: `Tatbikat zamanı geçti (${fmt.date(p.exercise_due)}).`}) : null,
    section('Plan', kv([['Tür', display('bc_plans', 'plan_type', p.plan_type)], ['Şirket', display('bc_plans', 'company_id', p.company_id)], ['Sahip', personName(p.owner)],
      ['Kapsam', p.scope], ['Devreye alma ölçütü', p.activation_criteria], ['Strateji', p.strategy], ['Ekip', p.team], ['İletişim', p.communication],
      ['Bağlı doküman', p.document ? h('a', {href: '#/r/documents/' + p.document.id, text: `${p.document.code} · ${p.document.title}`}) : null]])),
    p.status === 'retired' ? h('div', {class: 'notice', text: 'Plan yürürlükten kalktı; içeriği değiştirilemez ve krizde devreye alınamaz.'}) : null,
    section('Onay ve gözden geçirme', kv([['Hazırlayan', personName(p.prepared_by)], ['Onaylayan', personName(p.approved_by)], ['Onay zamanı', fmt.datetime(p.approved_at)],
      ['Sonraki gözden geçirme', p.review_date ? h('span', {}, fmt.date(p.review_date), late(p.review_date) && p.status === 'approved' ? h('span', {}, ' ', pill('Gecikti', 'bad')) : null) : null],
      ['Son gözden geçirme', p.last_reviewed_at ? `${fmt.datetime(p.last_reviewed_at)} · ${personName(p.last_reviewed_by)}` : null]])));
  const managers = MANAGERS.includes(S.me.role);
  Drawer.open(p.code + ' · ' + p.title, h('div', {}, h('div', {class: 'chips'}, display('bc_plans', 'status', p.status), display('bc_plans', 'plan_type', p.plan_type)), h('br'),
    tabs([{key: 'summary', label: 'Özet', render: summary}, {key: 'steps', label: 'Adımlar', count: p.steps.length, render: steps},
      {key: 'scope', label: 'Kapsam', count: p.bias.length + p.applications.length, render: scope}, {key: 'strategies', label: 'Strateji', count: p.strategies.length, render: strategies},
      {key: 'exercises', label: 'Tatbikatlar', count: p.exercises.length, render: exercises}, {key: 'versions', label: 'Sürümler', count: p.versions.length, render: () => versionsTab('bc_plans', p)}], tab)), [
    editable ? btn('Düzenle', () => recordForm('bc_plans', p, {onsaved: () => reload()}), 'secondary') : null,
    editable ? btn('Onaya gönder', () => act('submit'), '', p.missing.length ? {title: 'Eksik: ' + p.missing.join(', ')} : {}) : null,
    managers && p.status === 'in_review' ? btn('Onayla', () => act('approve')) : null,
    managers && p.status === 'in_review' ? btn('İade et', () => transition('Planı iade et: ' + p.code, 'Plan taslağa döner; gerekçe hazırlayana ve sahibine iletilir. Hazırlayan ve sahip kendi planını onaylayamaz veya iade edemez.',
      'İade gerekçesi', 'İade et', note => act('return', note)), 'secondary') : null,
    p.status === 'approved' && (META.can('manage') || (p.owner === S.me.username && META.can('write'))) ? btn('Gözden geçirildi', () => reviewDialog('bc_plans', id, p, reload), 'secondary') : null,
    p.status === 'approved' && can ? btn('Revizyona al', () => act('revise'), 'secondary') : null,
    p.status === 'approved' ? btn('Çevrimdışı kopya', () => download(`bc_plans/${id}/offline`, `${p.code}-v${p.version}.html`), 'ghost') : null,
    p.status === 'approved' && can ? btn('Bağlı doküman', () => recordForm('bc_plans', p, {only: ['document_id'], title: 'Bağlı doküman', onsaved: () => reload()}), 'ghost') : null,
    META.can('manage') && p.status !== 'retired' ? btn('Yürürlükten kaldır', () => confirmDialog('Plan yürürlükten kaldırılsın mı?', 'Kaldırılan plan tatbikat ve kapsam hesaplarından çıkar.', 'Kaldır', 'danger').then(ok => ok && act('archive')), 'ghost') : null],
  'Süreklilik planı');
};
const EXERCISE_EDIT_SKIP = FORM_SKIP.bc_exercises;
DETAILS.bc_exercises = async function exerciseDetail(id) {
  let x; try { x = await api(`bc_exercises/${id}/context`); } catch (e) { toast(e.message, false); return; }
  const can = canWrite('bc_exercises'); const planned = x.status === 'planned'; const reload = () => { refreshList('bc_exercises'); DETAILS.bc_exercises(id); };
  const r = x.response;
  const participantForm = p => recordForm('bc_exercise_participants', p, {defaults: {exercise_id: id, response: 'pending'}, skip: ['exercise_id'], title: p ? 'Katılımcı: ' + p.name : 'Yeni katılımcı', onsaved: reload});
  const body = h('div', {}, h('div', {class: 'chips'}, display('bc_exercises', 'status', x.status), display('bc_exercises', 'exercise_type', x.exercise_type),
    x.outcome ? display('bc_exercises', 'outcome', x.outcome) : null, x.gap_minutes > 0 ? pill(`Hedef ${x.gap_minutes} dk aşıldı`, 'bad') : null), h('br'),
    x.status === 'cancelled' ? h('div', {class: 'notice warn'}, h('strong', {text: 'İptal edildi: '}), x.cancel_reason || '—') : null,
    statStrip([['Tarih', fmt.date(x.actual_date || x.planned_date)], ['Hedef kurtarma', x.target_recovery_minutes ? x.target_recovery_minutes + ' dk' : '—'],
      ['Gerçekleşen', x.achieved_recovery_minutes ? x.achieved_recovery_minutes + ' dk' : '—', x.gap_minutes > 0 ? 'bad' : x.gap_minutes !== null ? 'good' : ''], ['Bulgu', x.findings.length]]),
    section('Tatbikat', kv([['Plan', x.plan ? h('a', {href: '#/r/bc_plans/' + x.plan.id, text: `${x.plan.code} · ${x.plan.title}`}) : null],
      ['Program', x.program ? h('a', {href: '#/r/bc_exercise_programs/' + x.program.id, text: `${x.program.code} · ${x.program.title}`}) : null], ['Senaryo', x.scenario], ['Amaçlar', x.objectives],
      ['Yöneten', x.facilitator], ['Katılımcı grupları', x.participants]])),
    x.status === 'completed' ? section('Sonuç (ISO 22301 8.5)', kv([['Sonuç', display('bc_exercises', 'outcome', x.outcome)], ['Alınan dersler', x.lessons_learned], ['Rapor', x.report]])) : null,
    section(`Katılımcılar ve yanıtlar (${x.participants_list.length})`, h('div', {},
      x.participants_list.length ? statStrip([['Yanıt oranı', r.rate_pct !== null ? fmt.pct(r.rate_pct) : '—', r.rate_pct !== null && r.rate_pct < 90 ? 'warn' : r.rate_pct !== null ? 'good' : ''],
        ['Yanıt veren', `${r.responded}/${r.asked}`], ['Ortalama yanıt', r.avg_minutes !== null ? fmt.num(r.avg_minutes, 1) + ' dk' : '—'], ['En uzun', r.max_minutes !== null ? r.max_minutes + ' dk' : '—'],
        r.pending ? ['Bekleyen', r.pending, 'warn'] : null]) : null,
      recordList('bc_exercise_participants', x.participants_list, {sub: p => [p.team_role, p.contact, p.response_minutes !== null ? `${p.response_minutes} dk` : null, p.note].filter(Boolean).join(' · '),
        chips: p => [display('bc_exercise_participants', 'response', p.response)], open: p => (can && planned ? participantForm(p) : null),
        none: 'Katılımcı girilmedi; çağrı ağacı ve tam ölçekli tatbikatta yanıt oranı ve süresi katılımcılardan hesaplanır'})),
      can && planned ? btn('+ Katılımcı', () => participantForm(null), 'ghost small') : null),
    section(`Bulgular (${x.findings.length})`, recordList('findings', x.findings, {chips: f => [display('findings', 'severity', f.severity), display('findings', 'status', f.status)], none: 'Bulgu yok'}),
      x.can_open_finding ? btn('+ Bulgu', () => {
        const names = ['title', 'severity', 'owner', 'due_date', 'description'];
        const form = h('form', {class: 'formgrid'}, ...names.map(n => inputFor('findings', META.field('findings', n), n === 'severity' ? 'medium' : n === 'due_date' ? today(30) : null)));
        Modal.open('Tatbikat bulgusu: ' + x.code, h('div', {}, h('p', {class: 'intro', text: 'Bulgu uyum modülünde açılır ve DÖF akışına girer; tatbikata bağlı kalır. Süreç planın en kısa RTO\'lu BİA\'sından, şirket plandan önerilir.'}), form), [btn('Vazgeç', () => Modal.close(), 'secondary'),
          btn('Bulgu aç', async () => {
            const {data} = readForm(form, 'findings', names.map(n => META.field('findings', n)));
            if (!data.title) { showErrors(form, {title: 'Bu alan zorunlu'}, 'Başlık gerekli'); return; }
            for (const k of Object.keys(data)) if (data[k] === null) delete data[k];
            await api(`bc_exercises/${id}/findings`, {method: 'POST', body: data}); Modal.close(); toast('Bulgu açıldı'); reload();
          })]);
      }, 'ghost small') : null));
  Drawer.open(x.code + ' · ' + x.title, body, [
    can && planned ? btn('Düzenle', () => recordForm('bc_exercises', x, {skip: EXERCISE_EDIT_SKIP, onsaved: reload}), 'secondary') : null,
    can && planned ? btn('Sonuçlandır', () => completeExercise(x, reload)) : null,
    can && planned ? btn('İptal et', () => transition('Tatbikatı iptal et: ' + x.code, 'İptal edilen tatbikat silinmez; panoda, takvimde ve programda gerekçesiyle görünür. Yeni tarih için yeni tatbikat planlayın.',
      'İptal gerekçesi', 'İptal et', note => api(`bc_exercises/${id}`, {method: 'PATCH', body: {status: 'cancelled', cancel_reason: note}, headers: versionHeader(x)}).then(() => { toast('Tatbikat iptal edildi'); reload(); })), 'ghost') : null,
    can && x.status === 'completed' ? btn('Raporu güncelle', () => recordForm('bc_exercises', x, {only: ['report', 'lessons_learned'], onsaved: reload}), 'secondary') : null], 'Tatbikat');
};

function completeExercise(x, done) {
  const names = ['actual_date', 'achieved_recovery_minutes', 'outcome', 'lessons_learned', 'report'];
  const fields = names.map(n => META.field('bc_exercises', n));
  const values = {actual_date: x.planned_date <= today() ? x.planned_date : today(), outcome: 'successful'};
  const form = h('form', {class: 'formgrid'}, fields.map(f => inputFor('bc_exercises', f, values[f.name] ?? x[f.name])), h('div', {class: 'notice bad wide form-error hidden', role: 'alert'}));
  Modal.open('Tatbikatı sonuçlandır: ' + x.code, h('div', {}, h('p', {class: 'intro', text: `Hedef kurtarma süresi ${x.target_recovery_minutes ? x.target_recovery_minutes + ' dakika' : 'tanımlı değil'}. Sonuç ve alınan dersler zorunludur (ISO 22301 8.5); hedef aşıldıysa sonuç "başarılı" olamaz. Sonuç başarılı değilse plan sahibine "planı gözden geçir" bildirimi gider. Tamamlanan tatbikat değiştirilemez.`}), form), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Tatbikatı tamamla', async () => {
      const {data} = readForm(form, 'bc_exercises', fields);
      if (!data.lessons_learned) { showErrors(form, {lessons_learned: 'Bu alan zorunlu'}, 'Alınan dersleri yazın'); return; }
      for (const k of Object.keys(data)) if (data[k] === null) delete data[k];
      try { await api(`bc_exercises/${x.id}`, {method: 'PATCH', body: {...data, status: 'completed'}}); }
      catch (e) { showErrors(form, {}, e.message); throw e; }
      Modal.close(); toast('Tatbikat tamamlandı'); done();
    })], true);
}

// Tatbikat programı (BCM-AN-22): dönemdeki tatbikatlar, plan kapsaması, tür çeşitliliği ve yanıt oranı
DETAILS.bc_exercise_programs = async function programDetail(id) {
  let g; try { g = await api(`bc_exercise_programs/${id}/context`); } catch (e) { toast(e.message, false); return; }
  const can = canWrite('bc_exercise_programs'); const reload = () => { refreshList('bc_exercise_programs'); DETAILS.bc_exercise_programs(id); };
  const r = g.response; const open = g.status !== 'closed';
  const body = h('div', {}, h('div', {class: 'chips'}, display('bc_exercise_programs', 'status', g.status)), h('br'),
    statStrip([['Plan kapsaması', g.coverage_pct !== null ? fmt.pct(g.coverage_pct) : '—', g.coverage_pct === null ? '' : g.coverage_pct >= 100 ? 'good' : g.coverage_pct >= 50 ? 'warn' : 'bad'],
      ['Tatbikat', g.exercises.length], ['Tamamlanan', g.counts.completed || 0], ['İptal', g.counts.cancelled || 0, g.counts.cancelled ? 'warn' : ''],
      ['Tür çeşitliliği', `${g.types.length}${g.min_types ? ' / ' + g.min_types : ''}`, g.min_types && g.types.length < g.min_types ? 'warn' : ''], ['Yanıt oranı', r.rate_pct !== null ? fmt.pct(r.rate_pct) : '—']]),
    section('Program', kv([['Dönem', `${fmt.date(g.period_start)} – ${fmt.date(g.period_end)}`], ['Sorumlu', personName(g.owner)], ['Hedefler', g.objectives],
      ['Sınanan türler', g.types.map(t => META.option('bc_exercises', 'exercise_type', t)).join(', ') || null], ['Not', g.note]])),
    g.plans_missing.length ? section(`Programda tatbikatı olmayan onaylı planlar (${g.plans_missing.length})`, recordList('bc_plans', g.plans_missing, {chips: p => [display('bc_plans', 'plan_type', p.plan_type)]}))
      : h('div', {class: 'notice success', text: 'Tüm onaylı planlar bu programda en az bir tatbikatla yer alıyor.'}),
    section(`Tatbikatlar (${g.exercises.length})`, recordList('bc_exercises', g.exercises, {
      sub: x => [fmt.date(x.actual_date || x.planned_date), META.option('bc_exercises', 'exercise_type', x.exercise_type), x.plan_code, x.cancel_reason ? 'İptal: ' + x.cancel_reason : null].filter(Boolean).join(' · '),
      chips: x => [display('bc_exercises', 'status', x.status), x.outcome ? display('bc_exercises', 'outcome', x.outcome) : null], none: 'Programa bağlı tatbikat yok'}),
      open && canWrite('bc_exercises') ? btn('+ Tatbikat', () => createRecord('bc_exercises', {program_id: id}), 'ghost small') : null),
    g.plans_tested.length ? section(`Sınanan planlar (${g.plans_tested.length})`, recordList('bc_plans', g.plans_tested)) : null,
    g.plans_planned.length ? section(`Tatbikatı planlanan planlar (${g.plans_planned.length})`, recordList('bc_plans', g.plans_planned)) : null);
  Drawer.open(g.code + ' · ' + g.title, body, [can && open ? btn('Düzenle', () => recordForm('bc_exercise_programs', g, {onsaved: reload}), 'secondary') : null,
    can && !open ? btn('Not ekle', () => recordForm('bc_exercise_programs', g, {only: ['note'], title: 'Program notu', onsaved: reload}), 'secondary') : null], 'Tatbikat programı');
};

// Firma 360 "Süreklilik" sekmesi (BCM-AN-35): tedarikçiye doğrudan veya uygulama üzerinden dolaylı bağımlı süreçler
SUPPLIER_TABS.push({key: 'continuity', label: 'Süreklilik', visible: () => hasModule('continuity') && !!META.def('bias'), render: async id => {
  const d = await api(`suppliers/${id}/continuity`);
  const base = b => [b.process_name, b.rto_hours !== null ? 'RTO ' + hours(b.rto_hours) : null, b.mtpd_hours !== null ? 'MTPD ' + hours(b.mtpd_hours) : null];
  const chips = b => [b.criticality ? display('bias', 'criticality', b.criticality) : null, display('bias', 'status', b.status)];
  return h('div', {},
    statStrip([['Bağımlı BİA', d.direct.length + d.indirect.length], ['Kritik / yüksek', d.critical, d.critical ? 'warn' : ''], ['En kısa RTO', d.min_rto_hours !== null ? hours(d.min_rto_hours) : '—'], ['Plan', d.plans.length]]),
    section(`Doğrudan bağımlı BİA'lar (${d.direct.length})`, recordList('bias', d.direct, {
      sub: b => [...base(b), b.committed_rto_hours !== null ? 'tedarikçinin RTO taahhüdü ' + hours(b.committed_rto_hours) : 'RTO taahhüdü girilmedi',
        b.alternative ? 'alternatif: ' + META.option('bia_suppliers', 'alternative', b.alternative) : null].filter(Boolean).join(' · '),
      chips: b => [...chips(b), b.rto_hours !== null && b.committed_rto_hours !== null && Number(b.committed_rto_hours) > Number(b.rto_hours) ? pill('Taahhüt RTO\'yu aşıyor', 'bad') : null],
      none: 'Bu tedarikçiye doğrudan bağımlı BİA yok'})),
    section(`Uygulama üzerinden dolaylı (${d.indirect.length})`, recordList('bias', d.indirect, {sub: b => [...base(b), 'uygulama: ' + b.ci_name].filter(Boolean).join(' · '), chips,
      none: 'CMDB\'de bu tedarikçinin destek verdiği uygulamaya bağımlı BİA yok'})),
    section(`İlgili süreklilik planları (${d.plans.length})`, recordList('bc_plans', d.plans, {none: 'Bu bağımlılıkları kapsayan onaylı plan yok'})));
}});

// Doküman yönetimi (ISO 9001 7.5): kütüphane ekranı ve doküman çekmecesi documents.js içinde (K-040).

// ------------------------------------------------------------------ CMDB
const RULE_INFO = {os_eos: 'İşletim sistemi destek süresi bitti', app_eos: 'Uygulama / ürün destek süresi bitti', patch: 'Kritik yama eksik veya gecikmiş', uptime: 'Uzun süredir yeniden başlatılmadı'};
async function cmdbSync(full) {
  const r = await api('cmdb/sync', {method: 'POST', body: full ? {full: true} : {}});
  toast(`${full ? 'Tam senkron' : 'Senkron'} (${r.channel === 'mcp' ? 'MCP' : 'Table API'}): ${r.created || 0} yeni, ${r.updated || 0} güncellendi${r.stale ? ', ' + r.stale + ' eski işaretlendi' : ''}${r.errors && r.errors.length ? ', ' + r.errors.length + ' hata' : ''}`, r.status !== 'failed');
  PAGES.cmdb();
}

PAGES.cmdb = async function cmdbBoard() {
  const admin = S.me.role === 'ADMIN';
  setPage('CMDB Panosu', 'ServiceNow CMDB\'den gelen uygulama ve altyapı öğeleri. Kurallar destek dışı işletim sistemi ve uygulamaları, eksik kritik yamaları ve uzun süredir yeniden başlatılmayan sunucuları bulur, şirket bazında kurumsal risk açar.');
  const d = await api('cmdb/status');
  setPage('CMDB Panosu', 'ServiceNow CMDB\'den gelen uygulama ve altyapı öğeleri. Kurallar destek dışı işletim sistemi ve uygulamaları, eksik kritik yamaları ve uzun süredir yeniden başlatılmayan sunucuları bulur, şirket bazında kurumsal risk açar.', [
    admin ? btn('ServiceNow\'dan senkronize et', () => cmdbSync(false), '', {disabled: !d.channel, title: d.channel ? 'Son senkrondan bu yana değişenleri alır' : 'ServiceNow bağlantısı yapılandırılmadı'}) : null,
    admin ? btn('Tam senkron', () => confirmDialog('Tam senkron yapılsın mı?', `Tüm CI'lar yeniden okunur; ServiceNow'da artık görünmeyen (emekliye ayrılan) CI'lar "eski" işaretlenir ve kural değerlendirmesinden çıkar. Gece görevi tam senkronu ${d.full_sync_days} günde bir kendiliğinden yapar.`, 'Tam senkron').then(ok => ok && cmdbSync(true)), 'secondary', {disabled: !d.channel, title: d.channel ? '' : 'ServiceNow bağlantısı yapılandırılmadı'}) : null,
    admin && d.mcp && d.mcp.configured ? btn('MCP bağlantısını sına', () => mcpTest(), 'secondary') : null,
    admin ? btn('Kuralları değerlendir', async () => { const r = await api('cmdb/evaluate', {method: 'POST', body: {}}); toast(`${r.opened} yeni maruziyet, ${r.resolved} giderildi, ${r.risks_created} risk açıldı`); PAGES.cmdb(); }, 'secondary') : null]);
  const exp = Object.fromEntries(d.exposures.map(x => [x.key, x.count]));
  const conn = d.servicenow.configured
    ? h('div', {class: 'notice success', text: `ServiceNow bağlı (Table API): ${d.servicenow.instance} (${d.servicenow.auth === 'token' ? 'belirteç' : 'kullanıcı'} ile). Senkron her gece zamanlanmış görevle de çalışır.`})
    : d.mcp && d.mcp.configured
      ? h('div', {class: 'notice success', text: `ServiceNow MCP sunucusu yapılandırıldı: ${d.mcp.host} (${d.mcp.auth === 'oauth' ? 'OAuth istemci kimlik bilgisi' : 'bearer belirteç'}), CMDB aracı "${d.mcp.tool}". Senkron her gece zamanlanmış görevle de çalışır; "MCP bağlantısını sına" sunucudaki araçları gösterir.`})
      : h('div', {class: 'notice warn'}, h('strong', {text: 'ServiceNow bağlantısı yapılandırılmadı. '}),
        'Gösterilen öğeler MCP ile itilen veya elle girilen kayıtlardır. İki bağlantı yolu vardır: ServiceNow Table API (TEDARIK_SN_INSTANCE) veya ServiceNow MCP sunucusu (TEDARIK_SN_MCP_URL). Eşleme ve kurallar Politika Parametreleri\'nde (cmdb.servicenow, cmdb.mcp, cmdb.rules) durur; ayrıntı docs/DAGITIM.md.');
  const runs = d.last_runs.length ? h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Başlangıç', 'Kaynak', 'Mod', 'Durum', 'Yeni', 'Güncellenen', 'Değişmeyen', 'Bayat'].map((t, i) => h('th', {class: i > 3 ? 'num' : '', text: t})))),
    h('tbody', {}, d.last_runs.map(r => h('tr', {class: 'clickable', onclick: () => openRecord('cmdb_sync_runs', r.id)}, h('td', {text: fmt.datetime(r.started_at)}), h('td', {}, display('cmdb_sync_runs', 'source', r.source)),
      h('td', {}, display('cmdb_sync_runs', 'mode', r.mode)), h('td', {}, display('cmdb_sync_runs', 'status', r.status)),
      ...['created', 'updated', 'unchanged', 'stale_marked'].map(k => h('td', {class: 'num', text: r[k]}))))))) : empty('Senkron çalıştırması yok', '');
  const rules = d.rules; const env = (rules.environments || []).map(e => META.option('cmdb_cis', 'environment', e)).join(', ');
  // SDV-AN-37 (K-070): son başarılı senkron eski veya son çalıştırma sorunlu
  const fresh = d.freshness && d.freshness.problem ? h('div', {class: 'notice bad'}, h('strong', {text: 'CMDB verisi güncel olmayabilir. '}),
    `${d.freshness.problem}. Kurallar eski veriyle çalışır; son çalıştırmanın hatalarına bakın. Sınır ${d.freshness.max_age_days} gün (cmdb.sync_max_age_days); Yöneticilere günlük bildirim gider.`) : null;
  content(conn, fresh,
    h('div', {class: 'cards'},
      metric('Konfigürasyon öğesi', fmt.num(d.total, 0), `${d.stale} bayat (kaynakta bulunamadı)${d.stale_relations ? ` · ${d.stale_relations} eski ilişki` : ''}`, d.stale || d.stale_relations ? 'warn' : '', () => Router.go('r/cmdb_cis')),
      metric('Kural verisi eksik', fmt.num(d.data_gaps || 0, 0), 'Destek bitişi, yama veya açılış alanı boş', d.data_gaps ? 'warn' : 'good', hasModule('insights') ? () => Router.go('health?open=cis_rule_data_missing') : null),
      metric('Açık maruziyet', fmt.num(d.exposures.reduce((a, x) => a + x.count, 0), 0), 'Kurallarla bulunan riskli CI', d.exposures.length ? 'bad' : 'good', () => Router.go('r/ci_exposures?status=open')),
      metric('Şirketi eşlenmemiş', fmt.num(d.unmapped_company, 0), 'Risk açılamaz; şirket eşleyin', d.unmapped_company ? 'warn' : 'good', () => Router.go('r/cmdb_cis?company_id__null=1')),
      metric('Son senkron', d.last_runs[0] ? fmt.date(d.last_runs[0].started_at) : '—', d.last_runs[0] ? META.option('cmdb_sync_runs', 'status', d.last_runs[0].status) + (d.channel ? ` · son tam senkron ${d.last_full ? fmt.date(d.last_full) : 'yok'}` : '') : 'Henüz çalışmadı', d.channel && (!d.last_full || (Date.now() - new Date(d.last_full).getTime()) / 864e5 > d.full_sync_days + 1) ? 'warn' : '', () => Router.go('r/cmdb_sync_runs'))),
    h('div', {class: 'grid two'},
      panel('Kural bazında maruziyet', h('div', {}, ['os_eos', 'app_eos', 'patch', 'uptime'].map(k => h('button', {type: 'button', class: 'rule-row', onclick: () => Router.go(`r/ci_exposures?status=open&rule=${k}`)},
        h('span', {class: 'rule-count' + (exp[k] ? ' bad' : ''), text: exp[k] || 0}), h('span', {}, h('strong', {text: META.option('ci_exposures', 'rule', k)}), h('span', {class: 'cell-sub', text: RULE_INFO[k]})),
        rules[k]?.enabled === false ? pill('Kapalı', 'neutral') : null)),
      h('p', {class: 'muted small', text: `Kapsam: ${env || 'üretim'} ortamı, çalışır durumdaki öğeler. Yama eşiği ${rules.patch?.max_days ?? 35} gün, yeniden başlatma eşiği ${rules.uptime?.max_days ?? 100} gün.`}))),
      panel('Sınıfa göre öğeler', barChart(d.counts.map(c => ({label: META.option('cmdb_cis', 'ci_class', c.key), value: c.count, key: c.key})), {format: v => fmt.num(v, 0),
        onclick: item => Router.go('r/cmdb_cis?ci_class=' + item.key)}))),
    panel('Son senkron çalıştırmaları', runs));
};
async function mcpTest() {
  Modal.open('ServiceNow MCP bağlantı sınaması', h('div', {class: 'empty', text: 'Sunucuya bağlanılıyor…'}));
  let r; try { r = await api('cmdb/mcp/test', {method: 'POST', body: {}}); } catch (e) { Modal.close(); toast(e.message, false); return; }
  Modal.open('ServiceNow MCP bağlantı sınaması', h('div', {},
    h('div', {class: 'notice ' + (r.ok ? 'success' : 'bad'), text: r.ok ? `Bağlantı kuruldu: ${r.url_host}${r.server && r.server.info.name ? ' · ' + r.server.info.name : ''}` : `Bağlantı sınaması başarısız: ${r.url_host}`}),
    h('ul', {class: 'mini'}, r.steps.map(x => h('li', {}, pill(x.ok ? 'Uygun' : 'Hata', x.ok ? 'good' : 'bad'), ' ', h('strong', {text: x.step}), h('span', {class: 'cell-sub', text: x.detail})))),
    r.tools.length ? section(`Sunucudaki araçlar (${r.tools.length})`, h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Araç', 'Parametreler', 'Açıklama'].map(t => h('th', {text: t})))),
      h('tbody', {}, r.tools.map(t => h('tr', {class: t.name === r.tool ? 'selected' : ''}, h('td', {class: 'cell-primary', text: t.name}), h('td', {text: t.parameters.join(', ')}), h('td', {text: t.description}))))))) : null,
    h('p', {class: 'muted small', text: 'Kullanılacak araç, argüman şablonu ve kayıt yolu Politika Parametreleri\'nde cmdb.mcp kaydındadır. Sınama veri yazmaz.'})), [], true);
}
DETAILS.cmdb_cis = async function ciDetail(id) {
  await Promise.all(['companies', 'suppliers'].map(r => list(r).catch(() => [])));
  let c; try { c = await api(`cmdb_cis/${id}/context`); } catch (e) { toast(e.message, false); return; }
  const reload = () => { refreshList('cmdb_cis'); DETAILS.cmdb_cis(id); };
  const synced = ['servicenow', 'mcp'].includes(c.source);
  const eos = (label, d) => d ? h('span', {}, fmt.date(d), ' ', d < today() ? pill('Destek bitti', 'bad') : pill(dueText(d), 'neutral')) : null;
  // SDV-AN-33 (K-070): kaynaktan gelen ilişki salt okunur ve tam senkronda görülmezse "eski"; elle ilişki pasifleştirilerek kaldırılır
  const canRel = canWrite('cmdb_relations');
  const relChips = x => [x.relation_stale ? pill('Kaynakta görülmedi', 'warn') : null, x.relation_source === 'manual' ? pill('Elle', 'neutral') : null];
  const removeRelation = x => transition('İlişkiyi kaldır: ' + x.rel_type, 'Elle girilen ilişki silinmez, pasifleştirilir; kayıt ve gerekçe saklanır.', 'Gerekçe', 'Kaldır',
    note => api(`cmdb_relations/${x.relation_id}`, {method: 'PATCH', body: {active: 0, note}}).then(() => { toast('İlişki kaldırıldı'); reload(); }));
  const relActions = canRel ? x => (x.relation_source === 'manual' ? [btn('Kaldır', () => removeRelation(x), 'ghost small')] : []) : null;
  const body = h('div', {}, h('div', {class: 'chips'}, display('cmdb_cis', 'ci_class', c.ci_class), c.environment ? display('cmdb_cis', 'environment', c.environment) : null,
    c.business_criticality ? display('cmdb_cis', 'business_criticality', c.business_criticality) : null, display('cmdb_cis', 'operational_status', c.operational_status),
    c.stale ? pill('Kaynakta bulunamadı', 'warn') : null, pill(META.option('cmdb_cis', 'source', c.source), 'purple')), h('br'),
    c.exposures.filter(x => x.status === 'open').length ? h('div', {class: 'notice bad'}, c.exposures.filter(x => x.status === 'open').map(x => h('div', {text: `${META.option('ci_exposures', 'rule', x.rule)}: ${x.detail}`}))) : null,
    (c.data_gaps || []).length ? h('div', {class: 'notice warn', text: `Kural verisi eksik: ${c.data_gaps.map(g => g.label).join(', ')}. Bu öğe ${c.data_gaps.map(g => META.option('ci_exposures', 'rule', g.rule)).join(', ')} kuralı için değerlendirilemiyor ve uyumlu görünür; alanı kaynakta (ServiceNow) doldurun veya eşlemeyi düzeltin.`}) : null,
    section('Kimlik', kv([['Şirket', display('cmdb_cis', 'company_id', c.company_id)], ['Sahip', c.owner], ['Destek grubu', c.support_group], ['Tedarikçi', display('cmdb_cis', 'supplier_id', c.supplier_id)],
      ['FQDN / IP', [c.fqdn, c.ip_address].filter(Boolean).join(' · ')], ['Lokasyon', c.location], ['ServiceNow sys_id', c.sys_id ? h('span', {class: 'mono', text: c.sys_id}) : null], ['Açıklama', c.description]])),
    section('Yaşam döngüsü ve bakım', kv([['İşletim sistemi', [c.os, c.os_version].filter(Boolean).join(' ')], ['İS destek bitişi', eos('İS', c.os_eos_date)],
      ['Ürün / sürüm', [c.vendor, c.version].filter(Boolean).join(' ')], ['Ürün destek bitişi', eos('Ürün', c.eos_date)],
      ['Son yama', c.last_patch_date ? `${fmt.date(c.last_patch_date)} (${-Math.round((parseDay(c.last_patch_date) - parseDay(today())) / 86400000)} gün önce)` : null],
      ['Eksik kritik yama', c.missing_critical_patches], ['Son açılış', c.last_boot_at ? `${fmt.datetime(c.last_boot_at)} (${Math.round((Date.now() - new Date(c.last_boot_at)) / 86400000)} gün)` : null],
      ['Son görülme', fmt.datetime(c.last_seen_at)], ['Yedekleme aralığı', c.backup_interval_hours !== null && c.backup_interval_hours !== undefined ? hours(c.backup_interval_hours) : null]])),
    section(`Bağımlılıklar`, h('div', {}, c.parents.length ? h('div', {class: 'small muted', text: 'Bu öğeyi kullananlar'}) : null, recordList('cmdb_cis', c.parents, {sub: x => [x.rel_type, x.relation_note].filter(Boolean).join(' · '), chips: relChips, actions: relActions, none: ''}),
      c.children.length ? h('div', {class: 'small muted', text: 'Bu öğenin bağımlı olduğu öğeler'}) : null, recordList('cmdb_cis', c.children, {sub: x => [x.rel_type, x.relation_note].filter(Boolean).join(' · '), chips: relChips, actions: relActions, none: c.parents.length ? '' : 'İlişki kaydı yok'})),
      canRel ? btn('+ Elle ilişki', () => ciRelationDialog(c, reload), 'ghost small') : null),
    section(`Riskler (${c.risks.length})`, recordList('supplier_risks', c.risks, {chips: r => [levelPill(r.risk_level), pill(r.link_source === 'rule' ? 'CMDB kuralı' : 'Elle', r.link_source === 'rule' ? 'purple' : 'neutral')], none: 'Bağlı risk yok'})),
    section(`Bu uygulamaya bağımlı BİA'lar (${c.bias.length})`, recordList('bias', c.bias, {sub: b => [b.rto_hours !== null ? 'RTO ' + hours(b.rto_hours) : null, b.rpo_hours !== null ? 'RPO ' + hours(b.rpo_hours) : null].filter(Boolean).join(' · '),
      chips: b => [b.criticality ? display('bias', 'criticality', b.criticality) : null, b.rpo_hours !== null && (c.backup_interval_hours === null || Number(c.backup_interval_hours) > Number(b.rpo_hours)) ? pill('Yedekleme RPO\'yu karşılamıyor', 'warn') : null],
      none: 'BİA bağımlılığı yok'})),
    section(`Maruziyet geçmişi (${c.exposures.length})`, recordList('ci_exposures', c.exposures.map(x => ({...x, title: META.option('ci_exposures', 'rule', x.rule)})),
      {sub: x => `${x.detail || ''} · tespit ${fmt.date(x.detected_at)}${x.resolved_at ? ' · giderildi ' + fmt.date(x.resolved_at) : ''}`, chips: x => [display('ci_exposures', 'status', x.status)], none: 'Maruziyet yok'})));
  Drawer.open(c.code + ' · ' + c.name, body, [canWrite('cmdb_cis') ? btn('Düzenle', () => recordForm('cmdb_cis', c, {only: synced ? ['company_id', 'supplier_id', 'backup_interval_hours', 'description'] : undefined, onsaved: reload,
    extra: synced ? h('div', {class: 'notice wide', text: 'Kaynaktan gelen alanlar senkronla güncellenir; burada yalnızca yerel alanlar (şirket, tedarikçi, yedekleme aralığı, açıklama) değişir.'}) : null}), 'secondary') : null], 'Konfigürasyon öğesi');
};

/** SDV-AN-33 (K-070): elle ilişki. En az bir ucu elle açılmış CI olmalı; iki ucu kaynaktan gelen ilişki ServiceNow'da girilir. */
async function ciRelationDialog(c, reload) {
  const all = (await list('cmdb_cis', true)).filter(x => x.id !== c.id && !x.stale).sort((a, b) => String(a.name).localeCompare(String(b.name), TR));
  const dir = h('select', {id: 'relDir'}, h('option', {value: 'child', text: `${c.name} şu öğeye bağımlı (çalışır, kullanır)`}), h('option', {value: 'parent', text: `Şu öğe ${c.name} öğesine bağımlı`}));
  const other = h('select', {id: 'relOther'}, h('option', {value: '', text: '— CI seçin —'}),
    all.map(x => h('option', {value: x.id, text: `${x.code} · ${x.name}${x.source === 'manual' ? '' : ' (' + META.option('cmdb_cis', 'source', x.source) + ')'}`})));
  const type = h('input', {type: 'text', id: 'relType', list: 'relTypes', placeholder: 'Ör. Depends on::Used by'});
  const types = h('datalist', {id: 'relTypes'}, ['Depends on::Used by', 'Runs on::Runs', 'Hosted on::Hosts', 'Uses::Used by', 'Connects to::Connected by'].map(t => h('option', {value: t})));
  const note = h('textarea', {id: 'relNote', rows: 2, placeholder: 'Ör. ServiceNow dışında izlenen bulut hizmeti; uygulama ekibinin beyanı'});
  const field = (label, control, id, req) => h('label', {class: 'field', for: id}, h('span', {}, label, req ? h('span', {class: 'req', text: ' *'}) : null), h('div', {class: 'control'}, control));
  Modal.open('Elle ilişki ekle: ' + c.name, h('div', {},
    h('p', {class: 'intro', text: 'Kaynak sistemde (ServiceNow) bulunmayan bağımlılığı kaydedin. En az bir ucu elle açılmış CI olmalı; iki ucu kaynaktan gelen ilişki ServiceNow\'da girilir ve senkronla gelir. Yanlış ilişki silinmez, kaldırılınca pasifleşir.'}),
    field('Yön', dir, 'relDir', true), field('Öbür öğe', other, 'relOther', true), field('İlişki türü', type, 'relType', true), types, field('Not', note, 'relNote')), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Ekle', async () => {
      if (!other.value) { other.focus(); throw new Error('Öbür öğeyi seçin'); }
      const ends = dir.value === 'child' ? {parent_id: c.id, child_id: Number(other.value)} : {parent_id: Number(other.value), child_id: c.id};
      await api('cmdb_relations', {method: 'POST', body: {...ends, rel_type: type.value.trim(), note: note.value.trim() || null}});
      Modal.close(); toast('İlişki eklendi'); reload();
    })]);
}

// ------------------------------------------------------------------ süreç haritası (ISO 9001 4.4), süreç ilişkileri ve kategoriler (K-039)
const BANDS = [['management', 'Yönetim süreçleri', 'Yön verir, izler ve iyileştirir'], ['core', 'Ana (değer) süreçler', 'Müşteriye değer üretir'], ['support', 'Destek süreçleri', 'Kaynak ve altyapı sağlar']];
const PF = {w: 200, h: 62, ew: 146, gap: 78, vgap: 20, pad: 18, head: 26};
const PF_RANK = {management: 0, core: 1, support: 2};
function categoryLabel(c) { return c ? [c.clause, c.name].filter(Boolean).join(' ') : ''; }
function categoryTree(categories, id) {
  const out = new Set([id]); let grew = true;
  while (grew) { grew = false; for (const c of categories) if (c.parent_id && out.has(c.parent_id) && !out.has(c.id)) { out.add(c.id); grew = true; } }
  return out;
}
function cut(text, n) { text = text || ''; return text.length > n ? text.slice(0, n - 1) + '…' : text; }
function flowEnd(f, side) {
  const id = side === 'source' ? f.source_id : f.target_id;
  if (id) return (side === 'source' ? f.source_name : f.target_name) || '#' + id;
  const kind = f[side + '_party_kind'];
  return `${f[side + '_firm_name'] || f[side + '_party']} (${kind ? META.option('process_flows', side + '_party_kind', kind).toLocaleLowerCase(TR) : 'dış taraf'})`;
}
/** Girdi / çıktı formu. SDV-AN-07/08 (K-070): dış taraf isteğe bağlı firma ve ilişki türüyle; "doküman / rapor" bağı form veya kayıt dokümanına bağlanır. */
async function flowForm(defaults = {}, after, record = null) {
  const withDocs = hasModule('documents') && !!META.def('documents');
  const current = record ? record.document_id : defaults.document_id;
  const docs = withDocs ? (await list('documents').catch(() => [])).filter(d => !['archived', 'obsolete', 'retired', 'disposed'].includes(d.status) || d.id === current)
    .sort((a, b) => String(a.code).localeCompare(String(b.code), TR)) : [];
  const sel = withDocs ? h('select', {id: 'pfDocument'}, h('option', {value: '', text: '— Bağlanmadı —'}), docs.map(d => h('option', {value: d.id, text: `${d.code} · ${d.title}`, selected: d.id === current}))) : null;
  const extra = h('div', {class: 'wide'}, h('div', {class: 'notice', text: 'Bir uç süreç olmalıdır. Öbür uç kurum dışındaysa süreç seçmeden dış tarafı yazın (ör. Müşteri, Tedarikçi, Düzenleyici kurum); taraf kayıtlı bir firmaysa firmayı ve ilişki türünü seçin, ad firmadan gelir. Ad, akan şeydir: ör. "Değişiklik talebi (RFC)".'}),
    sel ? h('label', {class: 'field', for: 'pfDocument'}, h('span', {text: 'Bağlı doküman (form, kayıt veya rapor)'}), h('div', {class: 'control'}, sel)) : null);
  return recordForm('process_flows', record, {defaults: {kind: 'information', ...defaults}, skip: ['document_id'], title: record ? 'Girdi/çıktı: ' + record.name : 'Yeni süreç girdi/çıktısı', extra,
    collect: () => (sel ? {document_id: sel.value ? Number(sel.value) : null} : {}),
    onsaved: async r => { if (after) await after(r); else openRecord('process_flows', r.id); }});
}
CREATE.process_flows = defaults => flowForm(defaults, r => { refreshList('process_flows'); openRecord('process_flows', r.id); });
DETAILS.process_flows = async function flowDetail(id) {
  await loadRefs('process_flows');
  let f; try { f = await api(`process_flows/${id}`); } catch (e) { toast(e.message, false); return; }
  const doc = f.document_id && hasModule('documents') ? await api(`documents/${f.document_id}`).catch(() => null) : null;
  const reload = () => { refreshList('process_flows'); DETAILS.process_flows(id); };
  const end = side => {
    if (f[side + '_id']) return h('a', {href: '#/r/processes/' + f[side + '_id'], text: titleOf(refRecord('processes', f[side + '_id'])) || '#' + f[side + '_id']});
    const kind = f[side + '_party_kind'];
    return h('span', {}, f[side + '_firm_id'] ? h('a', {href: '#/r/suppliers/' + f[side + '_firm_id'], text: f[side + '_party'] || display('process_flows', side + '_firm_id', f[side + '_firm_id'])}) : f[side + '_party'] || '—',
      ' ', pill(kind ? META.option('process_flows', side + '_party_kind', kind) : 'Dış taraf', 'neutral'));
  };
  const body = h('div', {}, h('div', {class: 'chips'}, display('process_flows', 'kind', f.kind), f.active ? null : pill('Pasif', 'neutral')), h('br'),
    section('Girdi / çıktı', kv([['Kaynak', end('source')], ['Hedef', end('target')], ['Akan', f.name], ['Açıklama', f.description],
      ['Bağlı doküman', doc ? h('a', {href: '#/r/documents/' + doc.id, text: `${doc.code} · ${doc.title}`}) : f.document_id ? '#' + f.document_id : null]])));
  Drawer.open((f.code ? f.code + ' · ' : '') + f.name, body, [canWrite('process_flows') ? btn('Düzenle', () => flowForm({}, reload, f), 'secondary') : null], 'Süreç girdi/çıktısı');
};

PAGES['process-map'] = async function processMap(parts, params) {
  const d = await api('processes-map');
  const view = ['map', 'diagram', 'categories'].includes(params.get('v')) ? params.get('v') : 'map';
  setPage('Süreç Haritası', 'Süreç yaklaşımı (ISO 9001 4.4) ve süreç kataloğu (ISO/IEC 20000-1): yönetim, ana ve destek süreçleri, aralarındaki girdi/çıktı bağları ve kategoriler. Bir sürece tıklayarak ayrıntısını açın.', [
    d.can_edit ? btn('+ Girdi/çıktı', () => flowForm({}, () => render())) : null,
    canWrite('processes') ? btn('+ Süreç', () => createRecord('processes'), 'secondary') : null, btn('Süreç listesi', () => Router.go('r/processes'), 'secondary')]);
  const catIds = new Set(d.categories.map(c => c.id));
  const loose = d.processes.filter(p => !p.category_id || !catIds.has(p.category_id)).length;
  content(tabs([
    {key: 'map', label: 'Süreç haritası', render: () => processBands(d)},
    {key: 'diagram', label: 'İlişki diyagramı', count: d.flows.length, render: () => processDiagram(d, params)},
    {key: 'categories', label: 'Kategoriler (ISO/IEC 20000)', count: loose || undefined, render: () => processCategoryView(d)}], view,
  key => history.replaceState(null, '', '#/process-map' + (key === 'map' ? '' : '?v=' + key))));
};

function processBands(d) {
  const top = d.processes.filter(p => !p.parent_id && p.active !== 0);
  const children = id => d.processes.filter(p => p.parent_id === id);
  const cats = Object.fromEntries(d.categories.map(c => [c.id, c]));
  const card = p => {
    const kids = children(p.id); const cat = cats[p.category_id];
    const ins = d.flows.filter(f => f.target_id === p.id).length, outs = d.flows.filter(f => f.source_id === p.id).length;
    const tags = [cat ? h('span', {class: 'tag cat', title: categoryLabel(cat), text: cat.clause || cut(cat.name, 18)}) : null,
      p.risks ? h('span', {class: 'tag' + (p.high_risks ? ' bad' : ''), text: `${p.risks} risk${p.high_risks ? ` (${p.high_risks} yüksek)` : ''}`}) : null,
      p.controls ? h('span', {class: 'tag' + (p.failing_controls ? ' warn' : ' good'), text: `${p.controls} kontrol${p.failing_controls ? ` · ${p.failing_controls} başarısız` : ''}`}) : null,
      p.documents ? h('span', {class: 'tag', text: `${p.documents} doküman`}) : null,
      p.bia ? h('span', {class: 'tag ' + (p.bia.status !== 'approved' ? 'warn' : {critical: 'bad', high: 'warn'}[p.bia.criticality] || 'good'),
        text: `BİA: ${p.bia.criticality ? META.option('bias', 'criticality', p.bia.criticality) : '—'}${p.bia.status !== 'approved' ? ' (' + META.option('bias', 'status', p.bia.status).toLocaleLowerCase(TR) + ')' : ''}${p.bia.rto_hours !== null ? ' · RTO ' + hours(p.bia.rto_hours) : ''}`})
        : p.process_type === 'core' ? h('span', {class: 'tag warn', text: 'BİA yok'}) : null,
      p.suppliers ? h('span', {class: 'tag', text: `${p.suppliers} tedarikçi`}) : null,
      ins + outs ? h('span', {class: 'tag', text: `${ins} girdi · ${outs} çıktı`}) : null].filter(Boolean);
    const b = h('button', {type: 'button', class: 'proc', title: [p.description, cat ? 'Kategori: ' + categoryLabel(cat) : null, p.inputs ? 'Diğer girdiler: ' + p.inputs : null, p.outputs ? 'Diğer çıktılar: ' + p.outputs : null].filter(Boolean).join('\n')},
      h('span', {class: 'proc-code', text: p.code}), h('strong', {text: p.name}), h('span', {class: 'cell-sub', text: p.owner ? personName(p.owner) : 'Sahip atanmadı'}),
      kids.length ? h('span', {class: 'cell-sub', text: 'Alt süreçler: ' + kids.map(k => k.name).join(', ')}) : null, h('div', {class: 'meta'}, tags));
    b.addEventListener('click', () => openRecord('processes', p.id));
    return b;
  };
  const bands = BANDS.map(([key, title, hint]) => {
    const items = top.filter(p => p.process_type === key).sort((a, b) => (a.position ?? 99) - (b.position ?? 99) || a.name.localeCompare(b.name, TR));
    return h('div', {class: 'band ' + key}, h('h3', {}, title, h('span', {class: 'band-hint', text: ' · ' + hint})),
      items.length ? h('div', {class: 'row'}, items.map(card)) : h('div', {class: 'muted small', text: 'Bu türde süreç yok'}));
  });
  return h('div', {}, h('div', {class: 'landscape'}, bands[0], h('div', {class: 'flow'}, h('span', {text: '◀ Müşteri ve ilgili taraf gereksinimleri'}), h('span', {text: 'Müşteri memnuniyeti ve çıktılar ▶'})), bands[1], bands[2]),
    h('div', {class: 'legend'}, h('span', {}, h('i', {class: 'c3'}), 'Yüksek risk veya kritik BİA'), h('span', {}, h('i', {class: 'c2'}), 'Başarısız kontrol veya eksik BİA'),
      h('span', {}, h('i', {class: 'c1'}), 'Kontroller başarılı'), h('span', {class: 'muted', text: 'İlk gri etiket ISO/IEC 20000 kategorisidir. Süreçler arası bağlar İlişki diyagramı sekmesindedir.'})));
}

// Katmanlı yerleşim: döngüler kırılır (geri besleme), en uzun yol katmanlaması, ağırlık merkezi sıralaması. Dış kaynaklar
// solda, dış hedefler sağda durur.
function layoutProcesses(nodes, links) {
  const keys = [...nodes.keys()]; const out = {}, inc = {}, extIn = {};
  for (const k of keys) { out[k] = []; inc[k] = []; extIn[k] = 0; }
  const isProc = k => nodes.get(k).kind === 'process';
  for (const l of links) {
    if (isProc(l.from) && isProc(l.to)) { out[l.from].push(l.to); inc[l.to].push(l.from); } else if (isProc(l.to)) extIn[l.to]++;
  }
  const pkeys = keys.filter(isProc);
  // Eades–Lin–Smyth: kaynaklar başa, havuzlar sona; kalanlardan çıktısı girdisinden fazla olan (dış taraftan beslenen
  // süreç öncelikli) öne alınır. Sırada geriye giden bağ geri beslemedir.
  const alive = new Set(pkeys), head = [], tail = [];
  const live = list => list.filter(w => alive.has(w)).length;
  while (alive.size) {
    let changed = true;
    while (changed) {
      changed = false;
      for (const v of [...alive]) if (!live(out[v])) { tail.unshift(v); alive.delete(v); changed = true; }
      for (const v of [...alive]) if (!live(inc[v])) { head.push(v); alive.delete(v); changed = true; }
    }
    if (!alive.size) break;
    let best = null, score = -Infinity;
    for (const v of alive) { const sc = live(out[v]) - live(inc[v]) + 2 * extIn[v]; if (sc > score) { score = sc; best = v; } }
    head.push(best); alive.delete(best);
  }
  const rankOf = Object.fromEntries([...head, ...tail].map((v, i) => [v, i]));
  const back = new Set();
  for (const v of pkeys) for (const w of out[v]) if (rankOf[v] > rankOf[w]) back.add(v + '>' + w);
  const fwd = (a, b) => !back.has(a + '>' + b);
  const layer = {}, indeg = {};
  for (const v of pkeys) { layer[v] = 0; indeg[v] = inc[v].filter(u => fwd(u, v)).length; }
  const topo = [], queue = pkeys.filter(v => !indeg[v]);
  while (queue.length) {
    const v = queue.shift(); topo.push(v);
    for (const w of out[v]) if (fwd(v, w)) { layer[w] = Math.max(layer[w], layer[v] + 1); if (!--indeg[w]) queue.push(w); }
  }
  for (const v of [...topo].reverse()) {          // yalnızca çıktı veren süreç, hedefinin hemen soluna yaklaşır
    const succ = out[v].filter(w => fwd(v, w));
    if (succ.length && !inc[v].some(u => fwd(u, v)) && !extIn[v]) layer[v] = Math.min(...succ.map(w => layer[w])) - 1;
  }
  const min = pkeys.length ? Math.min(...pkeys.map(v => layer[v])) : 0;
  const hasIn = keys.some(k => nodes.get(k).kind === 'in');
  for (const v of pkeys) layer[v] = layer[v] - min + (hasIn ? 1 : 0);
  const maxP = pkeys.length ? Math.max(...pkeys.map(v => layer[v])) : 0;
  for (const k of keys) { const kind = nodes.get(k).kind; if (kind === 'in') layer[k] = 0; if (kind === 'out') layer[k] = maxP + 1; }
  const count = Math.max(...keys.map(k => layer[k])) + 1;
  const layers = Array.from({length: count}, () => []);
  for (const k of keys) layers[layer[k]].push(k);
  const adj = {}; for (const k of keys) adj[k] = [];
  for (const l of links) { adj[l.from].push(l.to); adj[l.to].push(l.from); }
  for (let it = 0; it < 8; it++) {
    const down = it % 2 === 0;
    for (const i of (down ? layers.map((_, j) => j) : layers.map((_, j) => count - 1 - j))) {
      const at = {}; layers.forEach(ly => ly.forEach((k, j) => { at[k] = j - (ly.length - 1) / 2; }));
      const bary = {};
      for (const k of layers[i]) { const ns = adj[k].filter(o => (down ? layer[o] < i : layer[o] > i)); bary[k] = ns.length ? ns.reduce((sum, o) => sum + at[o], 0) / ns.length : at[k]; }
      layers[i].sort((a, b) => bary[a] - bary[b]);
    }
  }
  return {layer, layers, back};
}

function processDiagram(d, params) {
  const procs = new Map(d.processes.map(p => [p.id, p]));
  const cats = Object.fromEntries(d.categories.map(c => [c.id, c]));
  if (!d.flows.length) {
    return empty('Süreçler arası girdi/çıktı tanımlı değil', 'Hangi sürecin hangi sürece (veya müşteri, tedarikçi gibi dış taraflara) ne verdiğini tanımlayın; diyagram buradan çizilir.',
      d.can_edit ? btn('+ Girdi/çıktı', () => flowForm({}, () => render())) : null);
  }
  const linked = d.processes.filter(p => d.flows.some(f => f.source_id === p.id || f.target_id === p.id)).sort((a, b) => a.name.localeCompare(b.name, TR));
  const isolated = d.processes.filter(p => !linked.includes(p));
  const focusSel = h('select', {id: 'pfFocus'}, h('option', {value: '', text: 'Tüm süreçler'}), linked.map(p => h('option', {value: p.id, text: p.name})));
  const catSel = h('select', {id: 'pfCat'}, h('option', {value: '', text: 'Tüm kategoriler'}), d.categories.filter(c => !c.parent_id).map(c => h('option', {value: c.id, text: categoryLabel(c)})));
  const extChk = h('input', {type: 'checkbox', id: 'pfExt', checked: true});
  const fitChk = h('input', {type: 'checkbox', id: 'pfFit'});
  if (params.get('p') && linked.some(p => String(p.id) === params.get('p'))) focusSel.value = params.get('p');
  const box = h('div');
  const kindField = META.field('process_flows', 'kind');
  const tools = h('div', {class: 'toolbar flow-tools pf-tools'},
    h('label', {class: 'field inline', for: 'pfFocus'}, h('span', {text: 'Odak süreç'}), focusSel),
    h('label', {class: 'field inline', for: 'pfCat'}, h('span', {text: 'Kategori'}), catSel),
    h('label', {class: 'toggle', for: 'pfExt'}, extChk, h('span', {text: 'Dış taraflar'})),
    h('label', {class: 'toggle', for: 'pfFit'}, fitChk, h('span', {text: 'Ekrana sığdır'})),
    h('span', {class: 'flow-legend'}, (kindField?.options || []).map(o => [h('i', {class: 'lg pf-lg k-' + o.value}), o.label]),
      h('i', {class: 'lg pf-lg back'}), 'geri besleme'));
  const draw = () => {
    clear(box);
    append(box, [drawProcessDiagram(d, procs, cats, {focus: Number(focusSel.value) || null, category: Number(catSel.value) || null, external: extChk.checked, fit: fitChk.checked},
      key => { focusSel.value = key; catSel.value = ''; draw(); })]);
  };
  focusSel.addEventListener('change', () => { if (focusSel.value) catSel.value = ''; draw(); });
  catSel.addEventListener('change', () => { if (catSel.value) focusSel.value = ''; draw(); });
  extChk.addEventListener('change', draw);
  fitChk.addEventListener('change', () => box.querySelector('svg.pf')?.classList.toggle('fit', fitChk.checked));
  draw();
  return h('div', {}, tools, box,
    isolated.length ? h('div', {class: 'notice'}, h('strong', {text: `Girdi/çıktısı tanımlanmamış ${isolated.length} süreç: `}),
      isolated.map(p => h('button', {type: 'button', class: 'chip', text: p.name, onclick: () => openRecord('processes', p.id)}))) : null);
}
function nodeName(n) { return n.p ? n.p.name : n.label; }

function drawProcessDiagram(d, procs, cats, {focus, category, external, fit}, onfocus) {
  let members = null;
  if (focus) members = new Set([focus]);
  else if (category) { const tree = categoryTree(d.categories, category); members = new Set(d.processes.filter(p => tree.has(p.category_id)).map(p => p.id)); }
  const flows = d.flows.filter(f => (external || (f.source_id && f.target_id)) && (!members || members.has(f.source_id) || members.has(f.target_id)));
  const nodes = new Map(), links = new Map();
  const keyOf = (f, side) => {
    const id = side === 'source' ? f.source_id : f.target_id;
    if (id) return 'p' + id;
    return (side === 'source' ? 'in:' : 'out:') + (side === 'source' ? f.source_party : f.target_party).toLocaleLowerCase(TR).trim();
  };
  const add = (f, side) => {
    const k = keyOf(f, side); if (nodes.has(k)) return k;
    const id = side === 'source' ? f.source_id : f.target_id;
    nodes.set(k, id ? {key: k, kind: 'process', p: procs.get(id), member: !members || members.has(id)}
      : {key: k, kind: side === 'source' ? 'in' : 'out', label: side === 'source' ? f.source_party : f.target_party, member: true});
    return k;
  };
  for (const f of flows) {
    const a = add(f, 'source'), b = add(f, 'target'), lk = a + '>' + b;
    if (!links.has(lk)) links.set(lk, {key: lk, from: a, to: b, flows: []});
    links.get(lk).flows.push(f);
  }
  if (!nodes.size) return empty('Bu seçimde gösterilecek bağ yok', category ? 'Bu kategorideki süreçlerin girdi/çıktısı tanımlı değil.' : 'Filtreyi değiştirin.');
  const rank = n => n.kind === 'in' ? -1 : n.kind === 'out' ? 1e6 : (PF_RANK[n.p.process_type] ?? 1) * 1000 + (n.p.position ?? 999);
  const ordered = new Map([...nodes.entries()].sort(([, a], [, b]) => rank(a) - rank(b) || nodeName(a).localeCompare(nodeName(b), TR)));
  const {layer, layers, back} = layoutProcesses(ordered, [...links.values()]);
  const rowsMax = Math.max(...layers.map(l => l.length));
  const colX = i => PF.pad + i * (PF.w + PF.gap);
  const pos = {};
  layers.forEach((ly, i) => {
    const off = (rowsMax - ly.length) * (PF.h + PF.vgap) / 2;
    ly.forEach((k, j) => {
      const n = nodes.get(k); const w = n.kind === 'process' ? PF.w : PF.ew;
      pos[k] = {x: n.kind === 'in' ? colX(i) + PF.w - w : colX(i), y: PF.pad + PF.head + off + j * (PF.h + PF.vgap), w};
    });
  });
  const W = colX(layers.length - 1) + PF.w + PF.pad;
  const baseH = PF.pad + PF.head + rowsMax * (PF.h + PF.vgap) - PF.vgap;
  const backLinks = new Set([...links.values()].filter(l => layer[l.from] > layer[l.to] || back.has(l.key)).map(l => l.key));
  const H = baseH + (backLinks.size ? 30 + backLinks.size * 9 : 0) + PF.pad;
  const nProc = [...nodes.values()].filter(n => n.kind === 'process').length;
  const svg = s('svg', {class: 'pf' + (fit ? ' fit' : ''), viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: 'img',
    'aria-label': `Süreç ilişki diyagramı: ${nProc} süreç, ${flows.length} girdi/çıktı`});
  const kinds = ['information', 'request', 'document', 'service', 'approval', 'mixed'];
  svg.append(s('defs', {}, kinds.map(k => s('marker', {id: 'pfa-' + k, viewBox: '0 0 10 10', refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: 'auto-start-reverse'},
    s('path', {d: 'M0,0 L10,5 L0,10 z', class: 'pf-ah k-' + k})))));
  const head = (i, text) => s('text', {x: colX(i) + PF.w / 2, y: PF.pad + 10, class: 'pf-head', 'text-anchor': 'middle'}, text);
  if ([...nodes.values()].some(n => n.kind === 'in')) svg.append(head(0, 'DIŞ KAYNAKLAR'));
  if ([...nodes.values()].some(n => n.kind === 'out')) svg.append(head(layers.length - 1, 'DIŞ HEDEFLER'));
  const edgeLayer = s('g'), nodeLayer = s('g'); svg.append(edgeLayer, nodeLayer);
  const edgeEls = [], nodeEls = {};
  let lane = 0;
  for (const l of links.values()) {
    const a = pos[l.from], b = pos[l.to];
    const kind = l.flows.every(f => f.kind === l.flows[0].kind) ? l.flows[0].kind : 'mixed';
    const isBack = backLinks.has(l.key);
    let path, mx, my;
    if (!isBack && layer[l.from] < layer[l.to]) {
      const x1 = a.x + a.w, y1 = a.y + PF.h / 2, x2 = b.x, y2 = b.y + PF.h / 2, c = Math.max(40, (x2 - x1) / 2);
      path = `M${x1},${y1} C${x1 + c},${y1} ${x2 - c},${y2} ${x2},${y2}`; mx = (x1 + x2) / 2; my = (y1 + y2) / 2;
    } else if (!isBack) {                                     // aynı katman: sağdan kavis
      const x = a.x + a.w, y1 = a.y + PF.h / 2, y2 = b.y + PF.h / 2, bulge = 34 + Math.abs(y2 - y1) / 6;
      path = `M${x},${y1} C${x + bulge},${y1} ${x + bulge},${y2} ${x},${y2}`; mx = x + bulge * 0.75; my = (y1 + y2) / 2;
    } else {                                                   // geri besleme: diyagramın altından döner
      const y = baseH + 22 + (lane++) * 9, x1 = a.x + a.w / 2 + 12, y1 = a.y + PF.h, x2 = b.x + b.w / 2 - 12, y2 = b.y + PF.h;
      path = `M${x1},${y1} C${x1},${y} ${x2},${y} ${x2},${y2}`; mx = (x1 + x2) / 2; my = (y1 + 6 * y + y2) / 8;
    }
    const from = nodeName(nodes.get(l.from)), to = nodeName(nodes.get(l.to));
    const text = l.flows.length === 1 ? cut(l.flows[0].name, 30) : `${l.flows.length} akış: ${cut(l.flows.map(f => f.name).join(', '), 26)}`;
    const g = s('g', {class: `pf-edge k-${kind}${isBack ? ' back' : ''}`, tabindex: '0', role: 'button', 'aria-label': `${from} → ${to}: ${l.flows.map(f => f.name).join(', ')}`},
      s('title', {}, `${from} → ${to}\n${l.flows.map(f => '• ' + f.name + ' (' + META.option('process_flows', 'kind', f.kind) + ')').join('\n')}`),
      s('path', {d: path, class: 'pf-hit'}), s('path', {d: path, class: 'pf-line', 'marker-end': `url(#pfa-${kind})`}),
      s('text', {x: mx, y: my - 5, class: 'pf-label', 'text-anchor': 'middle'}, text));
    g.addEventListener('click', ev => { ev.stopPropagation(); select(l.key, 'edge'); });
    g.addEventListener('keydown', ev => { if (ev.key === 'Enter') select(l.key, 'edge'); });
    edgeEls.push({g, l}); edgeLayer.append(g);
  }
  for (const n of nodes.values()) {
    const p = pos[n.key]; const cat = n.p ? cats[n.p.category_id] : null;
    const cls = ['pf-node', n.kind, n.p ? 't-' + n.p.process_type : '', n.member ? '' : 'ctx', focus && n.p?.id === focus ? 'focus' : ''].filter(Boolean).join(' ');
    const g = s('g', {class: cls, transform: `translate(${p.x},${p.y})`, tabindex: '0', role: 'button', 'aria-label': nodeName(n)},
      s('title', {}, n.p ? `${n.p.code} · ${n.p.name}\nSahip: ${n.p.owner || 'atanmadı'}${cat ? '\nKategori: ' + categoryLabel(cat) : ''}\nÇift tıklama süreç kartını açar` : `${n.label} (dış taraf)`),
      s('rect', {width: p.w, height: PF.h, rx: n.kind === 'process' ? 8 : 26, class: 'pf-box'}),
      n.kind === 'process' ? s('rect', {width: 5, height: PF.h - 12, x: 0, y: 6, rx: 2, class: 'pf-bar'}) : null,
      ...(n.kind === 'process' ? [
        s('text', {x: 15, y: 21, class: 'pf-title'}, cut(n.p.name, 25)),
        s('text', {x: 15, y: 38, class: 'pf-sub'}, cut(n.p.owner || 'Sahip atanmadı', 30)),
        cat ? s('text', {x: 15, y: 53, class: 'pf-cat'}, cut(categoryLabel(cat), 32)) : null]
        : [s('text', {x: p.w / 2, y: 28, class: 'pf-title', 'text-anchor': 'middle'}, cut(n.label, 19)),
          s('text', {x: p.w / 2, y: 44, class: 'pf-sub', 'text-anchor': 'middle'}, n.kind === 'in' ? 'dış kaynak' : 'dış hedef')]));
    g.addEventListener('click', ev => { ev.stopPropagation(); select(n.key, 'node'); });
    g.addEventListener('dblclick', () => { if (n.p) openRecord('processes', n.p.id); });
    g.addEventListener('keydown', ev => { if (ev.key === 'Enter') select(n.key, 'node'); });
    g.addEventListener('mouseenter', () => { if (!selected) highlight(n.key, 'node'); });
    g.addEventListener('mouseleave', () => { if (!selected) highlight(null); });
    nodeEls[n.key] = g; nodeLayer.append(g);
  }
  const side = h('div', {class: 'panel map-side pf-side'});
  let selected = null;
  function highlight(key, type) {
    const near = new Set();
    for (const {g, l} of edgeEls) {
      const on = !!key && (type === 'edge' ? l.key === key : l.from === key || l.to === key);
      g.classList.toggle('on', on); g.classList.toggle('lbl', on && type === 'edge'); g.classList.toggle('dim', !!key && !on);
      if (on) { near.add(l.from); near.add(l.to); }
    }
    for (const [k, g] of Object.entries(nodeEls)) { g.classList.toggle('dim', !!key && !near.has(k) && k !== key); g.classList.toggle('sel', type === 'node' && k === key); }
  }
  const endName = (f, sideName) => { const id = sideName === 'source' ? f.source_id : f.target_id; return id ? procs.get(id)?.name || '#' + id : (sideName === 'source' ? f.source_party : f.target_party) + ' (dış)'; };
  const flowItem = (f, sub) => h('li', {class: 'link', onclick: () => openRecord('process_flows', f.id)},
    h('strong', {text: f.name}), h('span', {class: 'cell-sub', text: sub}), h('span', {class: 'cell-sub', text: META.option('process_flows', 'kind', f.kind) + (f.description ? ' · ' + cut(f.description, 90) : '')}));
  function fillSide(...kids) { clear(side); append(side, kids); }
  function describe(key, type) {
    if (!key) {
      fillSide(h('h3', {text: 'Süreç ilişkileri'}), h('p', {class: 'muted small', text: `${nProc} süreç · ${flows.length} girdi/çıktı · ${nodes.size - nProc} dış taraf`}),
        h('p', {class: 'small', text: 'Bir sürece tıklayın: girdileri (nereden, ne) ve çıktıları (nereye, ne) burada listelenir, bağlı oklar vurgulanır. Oka tıklayınca iki uç arasında akanlar görünür. Çift tıklama süreç kartını açar.'}),
        h('p', {class: 'muted small', text: 'Alttan dönen kesikli kavisler geri beslemedir: akış sırasında geriye, önceki bir sürece dönen girdi (ör. problemden olaya bilinen hata kaydı).'}));
      return;
    }
    if (type === 'edge') {
      const l = links.get(key);
      fillSide(h('h3', {text: `${nodeName(nodes.get(l.from))} → ${nodeName(nodes.get(l.to))}`}), h('p', {class: 'muted small', text: `${l.flows.length} girdi/çıktı`}),
        h('ul', {class: 'mini'}, l.flows.map(f => flowItem(f, f.code))));
      return;
    }
    const n = nodes.get(key);
    const ins = d.flows.filter(f => keyOf(f, 'target') === key), outs = d.flows.filter(f => keyOf(f, 'source') === key);
    const cat = n.p ? cats[n.p.category_id] : null;
    fillSide(h('h3', {text: nodeName(n)}),
      n.p ? kv([['Sahip', n.p.owner || null], ['Kategori', cat ? categoryLabel(cat) : null], ['Tür', META.option('processes', 'process_type', n.p.process_type)]])
        : h('p', {class: 'muted small', text: n.kind === 'in' ? 'Dış kaynak: kurum dışından gelen girdi' : 'Dış hedef: kurum dışına giden çıktı'}),
      section(`Girdiler (${ins.length})`, ins.length ? h('ul', {class: 'mini'}, ins.map(f => flowItem(f, 'kaynak: ' + endName(f, 'source')))) : h('div', {class: 'muted small', text: 'Girdi tanımlı değil'})),
      section(`Çıktılar (${outs.length})`, outs.length ? h('ul', {class: 'mini'}, outs.map(f => flowItem(f, 'hedef: ' + endName(f, 'target')))) : h('div', {class: 'muted small', text: 'Çıktı tanımlı değil'})),
      n.p ? h('div', {class: 'toolbar'}, btn('Süreç kartı', () => openRecord('processes', n.p.id), 'secondary small'),
        focus !== n.p.id ? btn('Bu sürece odaklan', () => onfocus(n.p.id), 'ghost small') : null,
        d.can_edit ? btn('+ Girdi', () => flowForm({target_id: n.p.id}, () => render()), 'ghost small') : null,
        d.can_edit ? btn('+ Çıktı', () => flowForm({source_id: n.p.id}, () => render()), 'ghost small') : null) : null);
  }
  function select(key, type) { selected = selected === key ? null : key; highlight(selected, type); describe(selected, type); }
  svg.addEventListener('click', () => { if (selected) select(selected); });
  if (focus && nodes.has('p' + focus)) select('p' + focus, 'node'); else describe(null);
  const table = h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Kaynak', 'Girdi / çıktı', 'Tür', 'Hedef'].map(t => h('th', {text: t})))),
    h('tbody', {}, flows.slice().sort((a, b) => endName(a, 'source').localeCompare(endName(b, 'source'), TR) || a.name.localeCompare(b.name, TR)).map(f => h('tr', {class: 'link', onclick: () => openRecord('process_flows', f.id)},
      h('td', {text: endName(f, 'source')}), h('td', {class: 'cell-primary'}, h('strong', {text: f.name}), f.description ? h('span', {class: 'cell-sub', text: cut(f.description, 120)}) : null),
      h('td', {}, h('span', {class: 'pill neutral pf-kind k-' + f.kind, text: META.option('process_flows', 'kind', f.kind)})), h('td', {text: endName(f, 'target')}))))));
  return h('div', {}, h('div', {class: 'map-layout'}, h('div', {class: 'map-wrap pf-wrap'}, svg), side),
    section(`Girdi ve çıktılar (${flows.length})`, table));
}

function processCategoryView(d) {
  const cats = d.categories; const ids = new Set(cats.map(c => c.id));
  const procsIn = id => d.processes.filter(p => p.category_id === id).sort((a, b) => a.name.localeCompare(b.name, TR));
  const isoLeaves = cats.filter(c => c.standard && !cats.some(x => x.parent_id === c.id));
  const covered = isoLeaves.filter(c => procsIn(c.id).length).length;
  const loose = d.processes.filter(p => !p.category_id || !ids.has(p.category_id));
  const chip = p => h('button', {type: 'button', class: 'chip', text: p.name, title: p.code + (p.owner ? ' · ' + p.owner : ''), onclick: () => openRecord('processes', p.id)});
  const none = text => h('span', {class: 'muted small', text});
  const group = c => {
    const subs = cats.filter(x => x.parent_id === c.id); const own = procsIn(c.id);
    const total = own.length + subs.reduce((n, x) => n + procsIn(x.id).length, 0);
    return h('div', {class: 'panel pc-group'},
      h('div', {class: 'pc-head'}, h('span', {class: 'pc-clause', text: c.clause || '—'}), h('a', {href: '#/r/process_categories/' + c.id, text: c.name}), h('span', {class: 'count', text: total})),
      own.length ? h('div', {class: 'chips'}, own.map(chip)) : null,
      subs.length ? h('div', {class: 'pc-rows'}, subs.map(x => {
        const ps = procsIn(x.id);
        return h('div', {class: 'pc-row' + (ps.length ? '' : ' none')}, h('span', {class: 'pc-clause', text: x.clause || ''}),
          h('div', {}, h('a', {href: '#/r/process_categories/' + x.id, text: x.name}), ps.length ? h('div', {class: 'chips'}, ps.map(chip)) : h('div', {}, none('Süreç atanmadı'))));
      })) : own.length ? null : none(c.description || 'Süreç atanmadı'));
  };
  return h('div', {},
    h('div', {class: 'grid four'}, metric('Kategori', fmt.num(cats.length, 0), `${cats.filter(c => !c.parent_id).length} ana grup`),
      metric('Karşılanan ISO/IEC 20000 alt kategorisi', `${covered} / ${isoLeaves.length}`, 'en az bir süreç atanmış', covered < isoLeaves.length ? 'warn' : 'good'),
      metric('Kategorisiz süreç', fmt.num(loose.length, 0), loose.length ? 'süreç kartından kategori seçin' : 'tümü sınıflandırılmış', loose.length ? 'warn' : 'good'),
      metric('Süreç', fmt.num(d.processes.length, 0), 'aktif')),
    loose.length ? h('div', {class: 'notice warn'}, h('strong', {text: `${loose.length} sürecin kategorisi yok. `}), 'Süreç kartında Düzenle ile kategori seçin: ', loose.map(chip)) : null,
    h('p', {class: 'muted small'}, 'Kategoriler kurulumda ISO/IEC 20000-1:2018 madde yapısıyla önerilir (madde numarası ve kısa başlık; standart metni değildir). Yönetici, Süreç Kategorileri listesinden kategori ekler, adlandırır veya pasifleştirir; standart dışındaki süreçler için ayrı grup vardır. ',
      canWrite('process_categories') ? h('a', {href: '#/r/process_categories', text: 'Kategorileri düzenle'}) : null),
    h('div', {class: 'pc-grid'}, cats.filter(c => !c.parent_id).map(group)));
}

DETAILS.processes = async function processDetail(id) {
  await Promise.all([list('org_units'), list('processes')]);
  let p; try { p = await api(`processes/${id}/context`); } catch (e) { toast(e.message, false); return; }
  const reload = () => { refreshList('processes'); DETAILS.processes(id); };
  const canFlow = canWrite('process_flows');
  const flowLi = (f, side) => h('li', {class: 'link', onclick: () => openRecord('process_flows', f.id)}, h('strong', {text: f.name}),
    h('span', {class: 'cell-sub', text: `${side === 'source' ? 'kaynak' : 'hedef'}: ${flowEnd(f, side)} · ${META.option('process_flows', 'kind', f.kind)}`}),
    f.document ? h('span', {class: 'cell-sub', text: `Doküman: ${f.document.code} · ${f.document.title}`}) : null);
  // SDV-AN-05 (K-070): süreç sahibi (veya Yönetici) dönemsel olarak gözden geçirir; not zorunlu, geçmiş değiştirilemez
  const reviewLate = !!p.review_date && p.review_date < today();
  const canReview = !!p.active && META.can('write') && (p.owner === S.me.username || META.can('admin'));
  const review = () => transition('Gözden geçirildi: ' + p.name, 'Süreç tanımının (amaç, sahip, girdi / çıktılar, kategori, dokümanlar) hâlâ doğru olduğunu kaydedin. Not gözden geçirme geçmişine yazılır; sonraki tarih Politika Parametreleri\'ndeki sıklığa (process.review_months) göre ileri alınır. Değişiklik gerekiyorsa önce Düzenle ile süreci güncelleyin.',
    'Gözden geçirme notu (en az 10 karakter)', 'Kaydet', note => api(`processes/${id}/review`, {method: 'POST', body: {note}}).then(r => { toast('Kaydedildi; sonraki gözden geçirme ' + fmt.date(r.review_date)); reload(); }));
  const sipoc = h('div', {class: 'pf-sipoc'},
    h('div', {}, h('div', {class: 'small muted', text: 'Girdiler: nereden, ne geliyor'}),
      p.flows_in.length ? h('ul', {class: 'mini'}, p.flows_in.map(f => flowLi(f, 'source'))) : h('div', {class: 'muted small', text: 'Tanımlı girdi yok'}),
      p.inputs ? h('div', {class: 'small'}, h('span', {class: 'muted', text: 'Diğer girdiler: '}), p.inputs) : null),
    h('div', {}, h('div', {class: 'small muted', text: 'Çıktılar: nereye, ne gidiyor'}),
      p.flows_out.length ? h('ul', {class: 'mini'}, p.flows_out.map(f => flowLi(f, 'target'))) : h('div', {class: 'muted small', text: 'Tanımlı çıktı yok'}),
      p.outputs ? h('div', {class: 'small'}, h('span', {class: 'muted', text: 'Diğer çıktılar: '}), p.outputs) : null));
  const parentCat = p.category && p.category.parent_name ? ` (${categoryLabel({clause: p.category.parent_clause, name: p.category.parent_name})})` : '';
  const body = h('div', {}, h('div', {class: 'chips'}, display('processes', 'process_type', p.process_type), p.category ? pill(categoryLabel(p.category), 'purple') : pill('Kategori atanmadı', 'warn'), p.active ? null : pill('Pasif', 'neutral'),
      p.active && reviewLate ? pill('Gözden geçirme gecikti', 'bad') : null), h('br'),
    statStrip([['Risk', p.risks.length, p.risks.some(r => ['high', 'critical'].includes(r.risk_level)) ? 'bad' : ''], ['Kontrol', p.controls.length], ['Doküman', p.documents.length],
      ['BİA', p.bias.length, !p.bias.length && p.process_type === 'core' ? 'warn' : '']]),
    section('Süreç', kv([['Sahip', p.owner], ['Birim', display('processes', 'org_unit_id', p.org_unit_id)],
      ['Kategori', p.category ? h('a', {href: '#/r/process_categories/' + p.category.id, text: categoryLabel(p.category) + parentCat}) : null],
      ['Üst süreç', p.parent ? h('a', {href: '#/r/processes/' + p.parent.id, text: p.parent.name}) : null], ['Açıklama', p.description],
      ['Gözden geçirme', p.review_date ? h('span', {}, fmt.date(p.review_date), ' ', pill(dueText(p.review_date), reviewLate ? 'bad' : 'neutral')) : null],
      ['Son gözden geçirme', p.last_reviewed_at ? `${fmt.date(p.last_reviewed_at)} · ${personName(p.last_reviewed_by)}` : 'Yapılmadı']])),
    (p.reviews || []).length ? section(`Gözden geçirme geçmişi (${p.reviews.length})`, h('ul', {class: 'timeline'}, p.reviews.map(r => h('li', {},
      h('strong', {text: `${fmt.date(r.reviewed_at)} · ${personName(r.reviewed_by)}`}), h('div', {text: r.note}),
      h('div', {class: 'muted small', text: `Sonraki gözden geçirme ${fmt.date(r.next_review_date)}${r.previous_review_date ? ' (önceki hedef ' + fmt.date(r.previous_review_date) + ')' : ''}`}))))) : null,
    section(`Girdiler ve çıktılar (${p.flows_in.length + p.flows_out.length})`, sipoc, h('span', {class: 'section-actions'},
      btn('Diyagramda göster', () => { Drawer.close(); Router.go('process-map?v=diagram&p=' + id); }, 'ghost small'),
      canFlow ? btn('+ Girdi', () => flowForm({target_id: id}, reload), 'ghost small') : null, canFlow ? btn('+ Çıktı', () => flowForm({source_id: id}, reload), 'ghost small') : null)),
    p.children.length ? section(`Alt süreçler (${p.children.length})`, recordList('processes', p.children)) : null,
    section(`Kontrol hedefleri (${p.objectives.length})`, recordList('objectives', p.objectives, {none: 'Kontrol hedefi yok'})),
    section(`Kontroller (${p.controls.length})`, recordList('controls', p.controls, {chips: k => [k.last_status ? resultPill(k.last_status) : pill('Test edilmedi', 'neutral')], none: 'Kontrol yok'})),
    section(`Riskler (${p.risks.length})`, recordList('supplier_risks', p.risks, {chips: r => [levelPill(r.risk_level), display('supplier_risks', 'status', r.status)], none: 'Risk yok'}),
      canWrite('supplier_risks') ? btn('+ Risk', () => createRecord('supplier_risks', {process_id: id, entity_name: p.name}), 'ghost small') : null),
    hasModule('continuity') ? section(`İş etki analizleri (${p.bias.length})`, recordList('bias', p.bias, {chips: b => [b.criticality ? display('bias', 'criticality', b.criticality) : null, display('bias', 'status', b.status)],
      none: p.process_type === 'core' ? 'Ana süreç için BİA yapılmadı (ISO 22301 8.2.2)' : 'BİA yok'}), canWrite('bias') ? btn('+ BİA', () => createRecord('bias', {process_id: id, title: p.name + ' BİA'}), 'ghost small') : null) : null,
    section(`Dokümanlar (${p.documents.filter(d => !['archived', 'obsolete', 'retired', 'disposed'].includes(d.status)).length})`, processDocTree(p.documents), h('span', {class: 'section-actions'},
      btn('Kütüphanede göster', () => { Drawer.close(); Router.go('document-library?v=process&q=' + encodeURIComponent(p.name)); }, 'ghost small'),
      canWrite('documents') ? btn('+ Doküman', () => newDocument({process_id: id}), 'ghost small') : null)),
    hasModule('grc') ? section(`Denetimler (${p.audits.length})`, recordList('audits', p.audits, {sub: a => fmt.date(a.planned_start), chips: a => [display('audits', 'status', a.status)],
      open: a => Router.go('audit/' + a.id), none: p.process_type === 'core' ? 'Bu ana süreç henüz bir denetimin kapsamında değil (ISO 9001 9.2)' : 'Denetim yok'})) : null,
    p.findings.length ? section(`Bulgular (${p.findings.length})`, recordList('findings', p.findings, {chips: f => [display('findings', 'severity', f.severity), display('findings', 'status', f.status)]})) : null,
    p.engagements.length ? section(`Tedarikçi angajmanları (${p.engagements.length})`, recordList('engagements', p.engagements)) : null);
  Drawer.open(p.code + ' · ' + p.name, body, [canReview ? btn('Gözden geçirildi', review, reviewLate ? '' : 'ghost') : null,
    canWrite('processes') ? btn('Düzenle', () => recordForm('processes', p, {onsaved: reload}), 'secondary') : null], 'Süreç');
};
DETAILS.objectives = async function objectiveDetail(id) {
  await list('processes');
  let o; try { o = await api(`objectives/${id}/context`); } catch (e) { toast(e.message, false); return; }
  const reload = () => { refreshList('objectives'); DETAILS.objectives(id); }; const e = o.effectiveness;
  const pct = e.tested ? Math.round(100 * e.passed / e.tested) : null;
  const body = h('div', {},
    statStrip([['Kontrol', e.controls, e.controls ? '' : 'bad'], ['Test edilen', e.tested], ['Başarılı', e.passed, pct === null ? '' : pct >= 85 ? 'good' : 'warn'], ['Etkinlik', pct === null ? '—' : '%' + pct]]),
    !e.controls ? h('div', {class: 'notice bad', text: 'Bu hedefe hizmet eden kontrol yok: hedef karşılanmıyor. Kontrol ekranından eşleyin.'}) : null,
    section('Hedef', kv([['Süreç', o.process ? h('a', {href: '#/r/processes/' + o.process.id, text: `${o.process.code} · ${o.process.name}`}) : null], ['Sahip', o.owner], ['Açıklama', o.description]])),
    section(`Ele aldığı riskler (${o.risks.length})`, recordList('supplier_risks', o.risks, {chips: r => [levelPill(r.risk_level), display('supplier_risks', 'status', r.status)], none: 'Risk eşlemesi yok'}),
      canWrite('objectives') ? btn('Riskleri seç', async () => {
        const all = await list('supplier_risks', true);
        const ids = await pickMany('Kontrol hedefinin ele aldığı riskler', all.filter(r => r.status !== 'closed'), o.risks.map(r => r.id), {label: r => `${r.code} · ${r.title}`});
        if (ids) { await api(`objectives/${id}/risks`, {method: 'POST', body: {risk_ids: ids}}); toast('Risk eşlemesi kaydedildi'); reload(); }
      }, 'ghost small') : null),
    section(`Kontroller (${o.controls.length})`, recordList('controls', o.controls, {sub: k => `${META.option('controls', 'execution_mode', k.execution_mode)} · ${META.option('controls', 'frequency', k.frequency)}`,
      chips: k => [k.last_status ? resultPill(k.last_status) : pill('Test edilmedi', 'neutral'), k.active ? null : pill('Pasif', 'neutral')], none: 'Kontrol yok'})));
  Drawer.open(o.code + ' · ' + o.name, body, [canWrite('objectives') ? btn('Düzenle', () => recordForm('objectives', o, {onsaved: reload}), 'secondary') : null], 'Kontrol hedefi');
};
// madde detayı: grc.js (ilişkiler, etki, değerlendirme yöntemi)

// ------------------------------------------------------------------ ilişki haritası
PAGES.map = async function relationMap() {
  setPage('İlişki Haritası', 'Platformdaki kayıt türleri ve aralarındaki bağlar: süreç, risk, kontrol, hedef, madde, bulgu, BİA, plan, CI ve tedarikçi. Bir kutunun üzerine gelin veya tıklayın; bağlı olduğu türler vurgulanır. Çift tıklama listeyi açar.');
  const d = await api('model');
  const BOX_W = 158, BOX_H = 48, GAP = 18, ROW_H = 70, LEFT = 150, TOP = 14, PAD = 14;
  const avail = Math.max(720, ($('content').clientWidth || 1100) - (innerWidth > 1280 ? 316 : 0));
  const perRow = Math.max(3, Math.floor((avail - LEFT - 20) / (BOX_W + GAP)));
  const bands = d.groups.map(g => ({...g, items: d.entities.filter(e => e.position[0] === g.key).sort((a, b) => a.position[1] - b.position[1])})).filter(b => b.items.length);
  const pos = {}; let width = 0; let y0 = TOP;
  for (const b of bands) {
    b.y = y0; b.rows = Math.ceil(b.items.length / perRow); b.h = b.rows * ROW_H + PAD;
    b.items.forEach((e, i) => {
      const x = LEFT + (i % perRow) * (BOX_W + GAP); const y = y0 + PAD / 2 + Math.floor(i / perRow) * ROW_H + (ROW_H - BOX_H) / 2;
      pos[e.name] = {x, y, cx: x + BOX_W / 2, cy: y + BOX_H / 2, e}; width = Math.max(width, x + BOX_W + 16);
    });
    y0 += b.h + 8;
  }
  const height = y0 + 4;
  const svg = s('svg', {viewBox: `0 0 ${width} ${height}`, width, height, role: 'img', 'aria-label': 'Kayıt türleri arasındaki ilişkiler'});
  for (const b of bands) {
    const [main, extra] = b.label.split(' (');
    svg.append(s('rect', {x: 4, y: b.y, width: width - 8, height: b.h, rx: 10, class: 'map-band'}),
      s('text', {x: 16, y: b.y + b.h / 2 - (extra ? 3 : -4), class: 'map-band-label'}, main.toLocaleUpperCase(TR)),
      extra ? s('text', {x: 16, y: b.y + b.h / 2 + 12, class: 'map-band-sub'}, '(' + extra) : null);
  }
  const edgeLayer = s('g'); const boxLayer = s('g'); svg.append(edgeLayer, boxLayer);
  const edges = [];
  for (const r of d.relations) {
    const a = pos[r.from], b = pos[r.to]; if (!a || !b) continue;
    let path;
    if (r.from === r.to) path = `M${a.x + BOX_W} ${a.cy - 8} c 26 -18, 26 34, 0 16`;
    else if (Math.abs(a.cy - b.cy) < 2) { const lift = 26 + Math.abs(a.cx - b.cx) / 9; path = `M${a.cx} ${a.y} C ${a.cx} ${a.y - lift}, ${b.cx} ${b.y - lift}, ${b.cx} ${b.y}`; }
    else { const down = b.cy > a.cy; const y1 = down ? a.y + BOX_H : a.y; const y2 = down ? b.y : b.y + BOX_H; const m = (y1 + y2) / 2; path = `M${a.cx} ${y1} C ${a.cx} ${m}, ${b.cx} ${m}, ${b.cx} ${y2}`; }
    const el = s('path', {d: path, class: 'map-edge' + (r.kind === 'M:N' ? ' mn' : r.kind === 'hierarchy' ? ' hier' : '')}, s('title', {}, `${a.e.label} → ${b.e.label} (${r.kind}${r.via ? ', ' + r.via : ''})`));
    edges.push({el, r}); edgeLayer.append(el);
  }
  const info = h('div', {class: 'map-info'}, h('p', {class: 'muted small', text: 'Bir türü seçin: ilişkileri burada listelenir.'}));
  let selected = null;
  const highlight = name => {
    const near = new Set([name]);
    for (const {el, r} of edges) { const on = name && (r.from === name || r.to === name); el.classList.toggle('on', !!on); el.classList.toggle('dim', !!name && !on); if (on) { near.add(r.from); near.add(r.to); } }
    for (const p of Object.values(pos)) { p.node.classList.toggle('dim', !!name && !near.has(p.e.name)); p.node.classList.toggle('sel', p.e.name === name); }
  };
  const describe = name => {
    if (!name) { info.replaceChildren(h('p', {class: 'muted small', text: 'Bir türü seçin: ilişkileri burada listelenir.'})); return; }
    const e = pos[name].e; const rel = d.relations.filter(r => r.from === name || r.to === name);
    const kindText = {'1:N': 'bire çok', 'M:N': 'çoka çok', hierarchy: 'hiyerarşi'};
    info.replaceChildren(h('h3', {text: e.label}), h('p', {class: 'muted small', text: `${fmt.num(e.count, 0)} kayıt · ${rel.length} ilişki`}),
      h('ul', {class: 'mini'}, rel.map(r => { const other = r.from === name ? r.to : r.from; const o = pos[other]?.e;
        return h('li', {class: 'link', onclick: () => select(other)}, h('strong', {text: o ? o.label : other}),
          h('span', {class: 'cell-sub', text: `${r.from === name ? 'bağlandığı tür' : 'kendisine bağlanan tür'} · ${kindText[r.kind] || r.kind}${r.via ? ' · ' + r.via : ''}`})); })),
      h('p', {}, btn('Listeyi aç', () => Router.go('r/' + name), 'secondary small')));
  };
  const select = name => { selected = selected === name ? null : name; highlight(selected); describe(selected); };
  for (const p of Object.values(pos)) {
    const label = p.e.label.length > 24 ? p.e.label.slice(0, 23) + '…' : p.e.label;
    const g = s('g', {class: 'map-box', tabindex: '0', role: 'button', 'aria-label': `${p.e.label}: ${p.e.count} kayıt`},
      s('rect', {x: p.x, y: p.y, width: BOX_W, height: BOX_H, rx: 8}), s('text', {x: p.x + 12, y: p.y + 21}, label), s('text', {x: p.x + 12, y: p.y + 38, class: 'cnt'}, `${fmt.num(p.e.count, 0)} kayıt`));
    g.addEventListener('mouseenter', () => { if (!selected) highlight(p.e.name); });
    g.addEventListener('mouseleave', () => { if (!selected) highlight(null); });
    g.addEventListener('click', () => select(p.e.name));
    g.addEventListener('dblclick', () => Router.go('r/' + p.e.name));
    g.addEventListener('keydown', ev => { if (ev.key === 'Enter') select(p.e.name); });
    p.node = g; boxLayer.append(g);
  }
  if (pos.supplier_risks) select('supplier_risks');       // açılışta risk kaydının bağlantıları vurgulanır
  content(h('div', {class: 'map-layout'}, h('div', {class: 'map-wrap'}, svg), h('div', {class: 'panel map-side'}, info,
    h('div', {class: 'legend'}, h('span', {}, h('i', {class: 'line solid'}), 'Bire çok (yabancı anahtar)'), h('span', {}, h('i', {class: 'line dashed'}), 'Çoka çok (eşleme tablosu)'),
      h('span', {}, h('i', {class: 'line dotted'}), 'Hiyerarşi (üst kayıt)')))));
};


// ------------------------------------------------------------------ denetim arşivi (geçmiş denetim, sonuç ve kanıt)
function evidenceChip(e) {
  const label = `${e.code}${e.version ? ' · s' + e.version : ''} · ${e.title}`;
  const b = h('button', {type: 'button', class: 'chip ev-chip' + (e.restricted ? ' restricted' : ''), title: e.sha256 ? 'SHA-256 ' + e.sha256 : label,
    text: (e.restricted ? '🔒 ' : '') + label});
  b.addEventListener('click', () => (e.restricted ? toast('Kısıtlı kanıt: yalnızca Yönetici, Denetçi ve yükleyen görebilir', false) : openRecord('evidence', e.id)));
  return b;
}
function resultTable(results, {showAudit = false} = {}) {
  if (!results.length) return h('div', {class: 'muted small', text: 'Bu kapsamda kayıtlı test sonucu yok'});
  return h('div', {class: 'tablewrap'}, h('table', {class: 'archive-table'}, h('thead', {}, h('tr', {}, [showAudit ? 'Denetim' : null, 'Kontrol', 'Madde', 'Sonuç', 'Tarih', 'Sunulan kanıt']
    .filter(Boolean).map(t => h('th', {text: t})))),
  h('tbody', {}, results.map(r => h('tr', {},
    showAudit ? h('td', {}, r.audit_code ? h('a', {href: '#/audit/' + r.audit_id, text: r.audit_code}) : h('span', {class: 'muted', text: 'Denetim dışı'})) : null,
    h('td', {class: 'cell-primary'}, h('a', {href: '#/r/controls/' + r.control_id, text: r.control_code}), h('span', {class: 'cell-sub', text: r.control_name}),
      r.details ? h('span', {class: 'cell-sub detail-text', text: r.details}) : null),
    h('td', {}, r.clause_codes.length ? h('div', {class: 'chips'}, r.clause_codes.map(c => h('span', {class: 'chip', text: c}))) : h('span', {class: 'muted', text: '—'})),
    h('td', {}, resultPill(r.status), h('span', {class: 'cell-sub', text: META.option('executions', 'source', r.source)})),
    h('td', {}, fmt.date(r.executed_at), h('span', {class: 'cell-sub', text: r.recorded_by}), h('button', {type: 'button', class: 'btn ghost small', text: 'Ayrıntı', onclick: () => showExecution(r.execution_id)})),
    h('td', {}, r.evidence.length ? h('div', {class: 'chips'}, r.evidence.map(evidenceChip)) : h('span', {class: 'muted small', text: 'Kanıt bağlanmadı'})))))));
}
function auditCard(a) {
  const counts = Object.entries(a.counts || {}).map(([k, v]) => `${RESULT_LABEL[k] || k}: ${v}`).join(' · ');
  return h('div', {class: 'panel archive-audit'},
    h('div', {class: 'panel-title'}, h('div', {},
      h('h3', {}, h('a', {href: '#/audit/' + a.id, text: `${a.code} · ${a.name}`})),
      h('div', {class: 'chips'}, display('audits', 'status', a.status), display('audits', 'kind', a.kind), a.opinion ? display('audits', 'opinion', a.opinion) : null,
        h('span', {class: 'chip', text: `${fmt.date(a.actual_start || a.planned_start)} – ${fmt.date(a.actual_end || a.planned_end)}`}),
        a.lead_auditor ? h('span', {class: 'chip', text: 'Baş denetçi: ' + a.lead_auditor}) : null)),
      h('span', {class: 'muted small', text: counts})),
    a.conclusion ? h('p', {class: 'intro', text: 'Sonuç: ' + a.conclusion}) : null,
    resultTable(a.results),
    a.evidence.length ? h('div', {class: 'archive-extra'}, h('span', {class: 'muted small', text: 'Denetime bağlı diğer kanıtlar: '}), h('div', {class: 'chips'}, a.evidence.map(evidenceChip))) : null,
    a.findings.length ? h('div', {class: 'archive-extra'}, h('span', {class: 'muted small', text: 'Bulgular: '}), h('div', {class: 'chips'}, a.findings.map(f =>
      h('a', {class: 'chip', href: '#/r/findings/' + f.id, text: `${f.code} · ${f.title}`})))) : null);
}
PAGES.archive = async function archivePage(parts, params) {
  await list('standards');
  const q0 = params.get('q') || ''; const std0 = params.get('standard_id') || ''; const clause0 = params.get('clause_id') || '';
  const from0 = params.get('from') || ''; const to0 = params.get('to') || '';
  setPage('Denetim Arşivi', 'Bir standart maddesi (ör. A.5.19, 8.3.4, ISO 27001 5.22) veya konu (ör. yedekleme, erişim, sözleşme) yazın: hangi denetimde hangi kontrol test edildi, sonuç ne oldu ve hangi kanıt (hangi sürüm) sunuldu. Kayıtlar değiştirilemez sonuçlardan gelir.');
  const input = h('input', {type: 'search', class: 'searchbar archive-q', placeholder: 'Madde kodu veya konu…', value: q0, 'aria-label': 'Arşivde ara'});
  const std = h('select', {class: 'compact', 'aria-label': 'Standart'}, h('option', {value: '', text: 'Tüm standartlar'}),
    (S.cache.standards || []).map(x => h('option', {value: x.id, text: `${x.code} ${x.version || ''}`, selected: String(x.id) === std0})));
  const from = h('input', {type: 'date', class: 'compact', value: from0, 'aria-label': 'Başlangıç tarihi', title: 'Başlangıç'});
  const to = h('input', {type: 'date', class: 'compact', value: to0, 'aria-label': 'Bitiş tarihi', title: 'Bitiş'});
  const go = () => { const p = new URLSearchParams(); if (input.value.trim()) p.set('q', input.value.trim()); if (std.value) p.set('standard_id', std.value);
    if (clause0 && !input.value.trim()) p.set('clause_id', clause0); if (from.value) p.set('from', from.value); if (to.value) p.set('to', to.value); Router.go('archive' + (p.toString() ? '?' + p : '')); };
  input.addEventListener('keydown', e => { if (e.key === 'Enter') go(); });
  std.addEventListener('change', go); from.addEventListener('change', go); to.addEventListener('change', go);
  const examples = h('div', {class: 'chips'}, h('span', {class: 'muted small', text: 'Örnek: '}), ['A.5.19', 'ISO 27001 5.22', '8.3.4', 'yedekleme', 'erişim', 'sözleşme'].map(x =>
    h('button', {type: 'button', class: 'chip', text: x, onclick: () => { input.value = x; go(); }})));
  const head = h('div', {class: 'panel'}, h('div', {class: 'toolbar'}, h('div', {class: 'filters'}, input, std, from, to, btn('Ara', go)), examples));
  if (!q0 && !std0 && !clause0) { content(head, empty('Aramaya başlayın', 'Madde kodu veya konu yazın; geçmiş denetimler, test sonuçları ve sunulan kanıtlar burada listelenir.')); setTimeout(() => input.focus(), 30); return; }
  const query = new URLSearchParams(); if (q0) query.set('q', q0); if (std0) query.set('standard_id', std0); if (clause0) query.set('clause_id', clause0);
  if (from0) query.set('from', from0); if (to0) query.set('to', to0);
  content(head, h('div', {class: 'empty', text: 'Aranıyor…'}));
  const d = await api('assurance/search?' + query);
  const sm = d.summary;
  const blocks = [head, statStrip([['Denetim', sm.audits], ['Test sonucu', sm.results], ['Kanıt', sm.evidence], ['Bulgu', sm.findings]])];
  const CUT = {audits: 'denetimler', results: 'test sonuçları', monitoring: 'sürekli izleme', evidence: 'kanıtlar', findings: 'bulgular', other_findings: 'denetim dışı bulgular', clauses: 'maddeler'};
  const cut = sm.truncated_sections || (sm.truncated ? ['results'] : []);
  if (d.period) blocks.push(h('div', {class: 'notice small', text: `Dönem: ${d.period.from ? fmt.date(d.period.from) : 'başlangıç yok'} – ${d.period.to ? fmt.date(d.period.to) : 'bugün'}. Süzgeç denetimlere (dönemi kesişen), test sonuçlarına, bulgulara ve kanıtlara (kayıt tarihi) uygulanır.`}));
  if (cut.length) blocks.push(h('div', {class: 'notice warn', text: `Çok sayıda sonuç var; şu bölümlerde en yeni kayıtlar gösteriliyor: ${cut.map(k => CUT[k] || k).join(', ')}. Aramayı standart, madde veya tarih ile daraltın.`}));
  if (d.clauses.length) blocks.push(h('div', {class: 'panel'}, h('h3', {text: `Eşleşen maddeler (${d.clauses.length})`}), h('div', {class: 'chips'}, d.clauses.map(c =>
    h('a', {class: 'chip' + (c.applicable ? '' : ' muted'), href: '#/r/clauses/' + c.id, title: c.title, text: `${c.standard_code} ${c.code} · ${c.title}`}))),
    d.controls.length ? h('p', {class: 'muted small', text: `Eşli kontroller: ${d.controls.map(k => k.code).join(', ')}`}) : null));
  if (!sm.audits && !d.monitoring.length && !d.evidence.length) blocks.push(empty('Kayıt bulunamadı', 'Başka bir madde kodu veya konu deneyin. Madde kontrollerle eşlenmemişse sonuç görünmez.'));
  if (d.audits.length) blocks.push(h('div', {class: 'domain', text: 'Denetimler (en yeniden eskiye)'}), ...d.audits.map(auditCard));
  if (d.monitoring.length) blocks.push(h('div', {class: 'domain', text: 'Denetim dışı sürekli izleme sonuçları'}), h('div', {class: 'panel'}, resultTable(d.monitoring)));
  if (d.evidence.length) blocks.push(h('div', {class: 'domain', text: 'Kanıt kütüphanesi'}), h('div', {class: 'panel'}, h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Kanıt', 'Gizlilik', 'Sürüm', 'Dönem', 'Geçerlilik', 'Kullanıldığı denetimler'].map(t => h('th', {text: t})))),
    h('tbody', {}, d.evidence.map(e => h('tr', {class: 'clickable', onclick: () => openRecord('evidence', e.id)}, h('td', {class: 'cell-primary', text: `${e.code} · ${e.title}`}),
      h('td', {}, display('evidence', 'confidentiality', e.confidentiality)), h('td', {text: e.current_version ? 's' + e.current_version : '—'}),
      h('td', {text: e.period_start ? `${fmt.date(e.period_start)} – ${fmt.date(e.period_end)}` : '—'}),
      h('td', {}, e.expires_at ? h('span', {class: late(e.expires_at) ? 'over' : '', text: fmt.date(e.expires_at)}) : '—'),
      h('td', {}, e.audits.length ? h('div', {class: 'chips'}, e.audits.map(c => h('span', {class: 'chip', text: c}))) : h('span', {class: 'muted small', text: 'Denetimde kullanılmadı'})))))))));
  if (d.findings.length) blocks.push(h('div', {class: 'domain', text: 'Denetim dışı bulgular'}), h('div', {class: 'panel'}, recordList('findings', d.findings, {chips: f => [display('findings', 'severity', f.severity), display('findings', 'status', f.status)]})));
  content(...blocks);
};
async function auditHistoryPanel(audit) {
  const box = h('div', {class: 'panel'}, h('h3', {text: 'Bu kapsamın geçmişi'}), h('div', {class: 'muted small', text: 'Yükleniyor…'}));
  api(`audits/${audit.id}/history`).then(hist => {
    const prev = hist.previous;
    const controls = audit.controls.filter(c => (hist.controls[c.id] || []).length);
    box.replaceChildren(h('div', {class: 'panel-title'}, h('h3', {text: 'Bu kapsamın geçmişi'}),
      h('a', {class: 'btn ghost small', href: '#/archive?' + new URLSearchParams(audit.clauses.length === 1 ? {clause_id: audit.clauses[0].id} : {q: audit.name}), text: 'Arşivde ara →'})),
      prev.length ? h('ul', {class: 'mini'}, prev.map(p => h('li', {class: 'link', onclick: () => Router.go('audit/' + p.id)},
        h('strong', {text: `${p.code} · ${p.name}`}),
        h('span', {class: 'cell-sub', text: `${fmt.date(p.actual_start || p.planned_start)} · ortak: ${[p.overlap.clauses ? p.overlap.clauses + ' madde' : null, p.overlap.processes ? p.overlap.processes + ' süreç' : null, p.overlap.controls ? p.overlap.controls + ' kontrol' : null].filter(Boolean).join(', ')} · ${p.findings} bulgu`}),
        h('div', {class: 'chips'}, display('audits', 'status', p.status), p.opinion ? display('audits', 'opinion', p.opinion) : null,
          ...Object.entries(p.counts).map(([k, v]) => pill(`${RESULT_LABEL[k] || k} ${v}`, {pass: 'good', fail: 'bad'}[k] || 'neutral'))))))
        : h('div', {class: 'muted small', text: 'Bu kapsamı içeren önceki denetim yok.'}),
      controls.length ? h('p', {class: 'muted small', text: `${controls.length} kontrolün önceki sonuçları var; kontrol satırındaki "Geçmiş" düğmesi önceki sonuçları ve sunulan kanıtları gösterir.`}) : null);
    document.querySelectorAll('[data-history]').forEach(b => {
      const items = hist.controls[b.dataset.history] || [];
      b.classList.toggle('hidden', !items.length);
      b.addEventListener('click', () => Modal.open('Önceki sonuçlar: ' + items[0].control_code, h('div', {}, h('p', {class: 'intro', text: items[0].control_name}),
        resultTable(items.map(r => ({...r, clause_codes: r.clause_codes || []})), {showAudit: true})), [], true));
    });
  }).catch(e => box.replaceChildren(h('h3', {text: 'Bu kapsamın geçmişi'}), h('div', {class: 'notice bad', text: e.message})));
  return box;
}

// ------------------------------------------------------------------ komut paleti (Ctrl+K)
function openPalette() {
  if (!S.meta) return;
  const input = h('input', {class: 'pal-input', type: 'search', placeholder: 'Ekran veya kayıt arayın (en az 2 harf)…', 'aria-label': 'Ara', autocomplete: 'off'});
  const listEl = h('ul', {class: 'pal-list', role: 'listbox'});
  const pages = MENU.flatMap(([group, items]) => items.filter(navVisible).map(([key, ico, label]) => ({key, ico, group, label: label || META.def(key.slice(2))?.label || key})));
  let rows = []; let active = 0; let seq = 0;
  const fold = t => t.toLocaleLowerCase(TR).normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/ı/g, 'i');
  const draw = (records = []) => {
    const q = fold(input.value.trim());
    const pageHits = pages.filter(p => !q || fold(p.label + ' ' + p.group).includes(q)).slice(0, q ? 8 : 12);
    rows = [...pageHits.map(p => ({kind: 'page', ...p})), ...records.map(r => ({kind: 'record', ...r}))];
    active = Math.min(active, Math.max(0, rows.length - 1));
    clear(listEl);
    if (pageHits.length) listEl.append(h('li', {class: 'pal-group', text: 'Ekranlar'}));
    rows.forEach((r, i) => {
      if (r.kind === 'record' && (i === 0 || rows[i - 1].kind !== 'record')) listEl.append(h('li', {class: 'pal-group', text: 'Kayıtlar'}));
      const li = h('li', {class: i === active ? 'on' : '', role: 'option', 'aria-selected': String(i === active)},
        r.kind === 'page' ? icon(r.ico) : icon('file'), h('span', {text: r.kind === 'page' ? r.label : [r.code, r.title].filter(Boolean).join(' · ')}),
        h('span', {class: 'kind', text: r.kind === 'page' ? r.group : r.resource_label}));
      li.addEventListener('click', () => choose(r)); li.addEventListener('mousemove', () => { if (active !== i) { active = i; mark(); } });
      listEl.append(li);
    });
    if (!rows.length) listEl.append(h('li', {class: 'pal-group', text: q.length >= 2 ? 'Sonuç yok' : 'Yazmaya başlayın'}));
  };
  const mark = () => listEl.querySelectorAll('li[role=option]').forEach((li, i) => { li.classList.toggle('on', i === active); li.setAttribute('aria-selected', String(i === active)); if (i === active) li.scrollIntoView({block: 'nearest'}); });
  const choose = r => { Modal.close(); if (r.kind === 'page') Router.go(r.key); else Router.go(`r/${r.resource}/${r.id}`); };
  const search = debounce(async () => {
    const q = input.value.trim(); const mine = ++seq;
    if (q.length < 2 || !hasModule('insights')) { draw(); return; }
    const res = await maybe(api('search?q=' + encodeURIComponent(q)));
    if (mine === seq) draw(res ? res.results : []);
  }, 180);
  input.addEventListener('input', () => { active = 0; draw(rows.filter(r => r.kind === 'record')); search(); });
  input.addEventListener('keydown', e => {
    if (e.key === 'ArrowDown') { e.preventDefault(); active = Math.min(rows.length - 1, active + 1); mark(); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); active = Math.max(0, active - 1); mark(); }
    else if (e.key === 'Enter' && rows[active]) { e.preventDefault(); choose(rows[active]); }
  });
  Modal.open('Hızlı arama', h('div', {id: 'palette'}, input, listEl, h('div', {class: 'pal-foot muted small', text: '↑↓ seç · Enter aç · Esc kapat'})));
  draw();
  setTimeout(() => input.focus(), 40);
}
