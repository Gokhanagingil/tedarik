'use strict';
/* Güvence ve uyum ekranları (K-026): kanıt talepleri, çalışma kâğıtları, yönetim yanıtı, denetim raporu, yıllık denetim
   planı, yükümlülük envanteri, politika istisnaları, okundu beyanı, uygulanabilirlik bildirimi (SoA), dış denetçi.
   app.js, pages.js ve grc.js yardımcılarını kullanır; satır içi stil yok (CSP). */

const isAssurance = () => ['ADMIN', 'AUDITOR'].includes(S.me.role) && !S.me.external;
const ymd = (n = 0) => today(n);

// ------------------------------------------------------------------ kanıt talepleri
async function requestEvidence(audit, controls, done) {
  const users = await api('directory').catch(() => []);
  const due = h('input', {type: 'date', id: 'erDue', value: ymd(10), min: ymd()});
  const rows = controls.map(k => {
    const sel = h('select', {'aria-label': 'Talep edilen kişi: ' + k.code}, h('option', {value: '', text: '— Kişi seçin —'}),
      users.map(u => h('option', {value: u.username, text: u.display_name || u.username, selected: u.username === k.owner})));
    const box = h('input', {type: 'checkbox', checked: true, 'aria-label': k.code});
    return {k, sel, box, node: h('div', {class: 'tree-row'}, h('label', {}, box, h('span', {}, h('b', {text: k.code}), ' ', k.name)), sel)};
  });
  Modal.open('Kanıt iste: ' + audit.code, h('div', {},
    h('p', {class: 'intro', text: 'Kontrol başına tek talep açılır. Talep metninde kanıtın hangi standart maddelerine sayılacağı yazılır; kişi aynı kanıtı her madde için ayrı ayrı sunmaz.'}),
    h('label', {class: 'field', for: 'erDue'}, 'Teslim tarihi', h('div', {class: 'control'}, due)),
    h('div', {class: 'choices tall'}, rows.map(r => r.node))), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Talepleri oluştur', async () => {
      const items = rows.filter(r => r.box.checked).map(r => ({control_id: r.k.id, assignee: r.sel.value || null}));
      if (!items.length) throw new Error('En az bir kontrol seçin');
      const out = await api('evidence_requests/bulk', {method: 'POST', body: {audit_id: audit.id, due_date: due.value, items}});
      Modal.close(); toast(`${out.created.length} talep oluşturuldu` + (out.skipped.length ? `, ${out.skipped.length} kontrolün açık talebi zaten var` : '')); done && done();
    })], true);
}
function requestSteps(status) {
  const steps = ['requested', 'submitted', 'accepted'];
  const at = status === 'rejected' ? 0 : steps.indexOf(status);
  return h('div', {class: 'steps'}, steps.map((st, i) => h('span', {class: 'step' + (i === at ? ' on' : i < at ? ' done' : '')},
    h('b', {text: i < at ? '✓' : String(i + 1)}), META.option('evidence_requests', 'status', st))));
}
async function submitEvidence(req, done) {
  const cands = await api(`evidence_requests/${req.id}/candidates`).catch(() => []);
  const file = h('input', {type: 'file', id: 'erFile'}); const note = h('textarea', {id: 'erNote', placeholder: 'Kanıt neyi gösteriyor, hangi dönemi kapsıyor?'});
  const conf = h('select', {id: 'erConf'}, ['internal', 'confidential', 'restricted'].map(v => h('option', {value: v, text: META.option('evidence', 'confidentiality', v)})));
  let picked = null;
  const list = cands.length ? h('div', {class: 'choices'}, cands.map(e => h('label', {}, h('input', {type: 'radio', name: 'erPick', onchange: () => { picked = e.id; }}),
    h('span', {}, h('b', {text: e.code}), ' ', e.title, h('span', {class: 'muted small', text: e.expires_at ? ` · geçerli ${fmt.date(e.expires_at)}` : ''}))))) : null;
  Modal.open('Kanıtı teslim et: ' + req.code, h('div', {},
    h('div', {class: 'notice small', text: req.description || req.title}),
    list ? section('Mevcut güncel kanıtı kullan (yeniden yüklemeden)', list) : null,
    section(list ? 'veya yeni dosya yükleyin' : 'Dosya', h('div', {class: 'formgrid'},
      h('label', {class: 'field wide', for: 'erFile'}, 'Dosya', h('div', {class: 'control'}, file)),
      h('label', {class: 'field', for: 'erConf'}, 'Gizlilik', h('div', {class: 'control'}, conf)))),
    h('label', {class: 'field', for: 'erNote'}, 'Not', h('div', {class: 'control'}, note))), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Teslim et', async () => {
      let body = {note: note.value.trim() || null};
      if (picked && !file.files[0]) body.evidence_id = picked;
      else { if (!file.files[0]) throw new Error('Dosya seçin veya mevcut kanıtı işaretleyin'); body = {...body, file_name: file.files[0].name, content_base64: await fileToBase64(file.files[0]), confidentiality: conf.value}; }
      await api(`evidence_requests/${req.id}/submit`, {method: 'POST', body}); Modal.close(); toast('Kanıt teslim edildi'); done();
    })], true);
}
DETAILS.evidence_requests = async function requestDetail(id) {
  await loadRefs('evidence_requests');
  let r; try { r = await api('evidence_requests/' + id); } catch (e) { toast(e.message, false); return; }
  const reload = () => { refreshList('evidence_requests'); DETAILS.evidence_requests(id); };
  const mine = r.assignee === S.me.username; const open = ['requested', 'rejected'].includes(r.status);
  // DNT-AN-18: incelenecek sürüm gösterilir; kabulde bu sürüm ve SHA-256 özeti talepte dondurulur
  const ev = r.evidence_id && isAssurance() && (r.status === 'submitted' || r.accepted_version)
    ? await api(`evidence/${r.evidence_id}/context`).catch(() => null) : null;
  const latest = ev && ev.files && ev.files[0];
  const fileCell = (version, sha, note) => h('span', {}, h('span', {text: `Sürüm ${version} · `}),
    h('span', {class: 'mono', text: `SHA-256 ${sha.slice(0, 16)}…`, title: sha}), ' ',
    btn('İndir', () => download(`evidence/${r.evidence_id}/files/${version}`, `kanit-s${version}`), 'ghost small'),
    note ? h('span', {class: 'muted small', text: ' ' + note}) : null);
  const newer = r.accepted_version && latest && latest.version !== r.accepted_version;
  const body = h('div', {}, requestSteps(r.status),
    r.status === 'rejected' ? h('div', {class: 'notice warn', text: 'İade edildi: ' + (r.review_note || '')}) : null,
    r.status === 'cancelled' && r.review_note ? h('div', {class: 'notice', text: 'İptal: ' + r.review_note}) : null,
    open && late(r.due_date) ? h('div', {class: 'notice bad', text: 'Teslim tarihi geçti.'}) : null,
    section('Talep', kv([['İstenen', h('div', {class: 'clause-text', text: r.description || r.title})], ['Talep edilen', r.assignee], ['Talep eden', r.requested_by],
      ['Teslim tarihi', fmt.date(r.due_date)], ['Denetim', r.audit_id ? h('a', {href: '#/audit/' + r.audit_id + '?tab=requests', text: titleOf(refRecord('audits', r.audit_id)) || '#' + r.audit_id}) : null],
      ['Kontrol', r.control_id ? h('a', {href: '#/r/controls/' + r.control_id, text: titleOf(refRecord('controls', r.control_id)) || '#' + r.control_id}) : null]])),
    r.evidence_id ? section('Teslim', kv([['Kanıt', h('a', {href: '#/r/evidence/' + r.evidence_id, text: 'Kanıtı aç'})], ['Not', r.response_note], ['Teslim eden', r.submitted_by], ['Teslim', fmt.datetime(r.submitted_at)],
      ...(r.status === 'submitted' && latest ? [['İncelenecek sürüm', fileCell(latest.version, latest.sha256)]] : []),
      ...(r.accepted_version ? [['Kabul edilen sürüm', fileCell(r.accepted_version, r.accepted_sha256)]] : []),
      ...(newer ? [['Kanıtın güncel sürümü', fileCell(latest.version, latest.sha256, '(kabulden sonra yüklendi)')]] : []),
      ['İnceleyen', r.reviewed_by], ['İnceleme notu', r.review_note]])) : null,
    r.accepted_version ? h('p', {class: 'muted small', text: 'Kabul edilen sürüm talepte dondurulmuştur; kanıta sonradan yüklenen sürümler bu kabulü değiştirmez.'}) : null);
  const buttons = [
    open && (mine || isAssurance()) ? btn('Kanıtı teslim et', () => submitEvidence(r, reload)) : null,
    r.status === 'submitted' && isAssurance() && !mine && r.submitted_by !== S.me.username ? btn('Kabul et', async () => { await api(`evidence_requests/${id}/review`, {method: 'POST', body: {decision: 'accept', ...(latest ? {version: latest.version} : {})}}); toast(latest ? `Kanıt kabul edildi; sürüm ${latest.version} talepte donduruldu` : 'Kanıt kabul edildi'); reload(); }) : null,
    r.status === 'submitted' && isAssurance() && !mine && r.submitted_by !== S.me.username ? btn('İade et', () => transition('Kanıtı iade et: ' + r.code, 'Neyin eksik olduğunu yazın; kişi aynı talebe yeniden teslim eder.', 'İade gerekçesi', 'İade et',
      note => api(`evidence_requests/${id}/review`, {method: 'POST', body: {decision: 'reject', note}}).then(reload)), 'secondary') : null,
    isAssurance() && !['accepted', 'cancelled'].includes(r.status) ? btn('İptal et', () => transition('Talebi iptal et', 'Gerekçe inceleme notuna yazılır.', 'Gerekçe', 'İptal et',
      note => api(`evidence_requests/${id}/cancel`, {method: 'POST', body: {note}}).then(reload), {required: false}), 'ghost') : null];
  Drawer.open(r.code + ' · ' + r.title, body, buttons, 'Kanıt talebi');
};

// ------------------------------------------------------------------ çalışma kâğıtları
const WP_FIELDS = ['title', 'control_id', 'objective', 'procedure', 'sample', 'sample_size', 'exceptions_found', 'result', 'conclusion'];
CREATE.workpapers = defaults => recordForm('workpapers', null, {only: WP_FIELDS.concat(['audit_id']), defaults,
  onsaved: r => { refreshList('workpapers'); openRecord('workpapers', r.id); if (defaults.audit_id) render(); }});
DETAILS.workpapers = async function workpaperDetail(id) {
  await loadRefs('workpapers');
  let w; try { w = await api('workpapers/' + id); } catch (e) { toast(e.message, false); return; }
  const reload = () => { refreshList('workpapers'); DETAILS.workpapers(id); };
  const editable = isAssurance() && ['draft', 'returned'].includes(w.status);
  // DNT-AN-12 (K-068): kâğıt aynı denetim ve kontroldeki test sonucuna bağlanır; sonuçlar çelişirse gönderilemez
  const x = w.execution_id ? await api('executions/' + w.execution_id).catch(() => null) : null;
  const clash = x && w.result && x.status !== w.result;
  const body = h('div', {}, h('div', {class: 'chips'}, display('workpapers', 'status', w.status), w.result ? resultPill(w.result) : null),
    w.status === 'returned' ? h('div', {class: 'notice warn', text: 'İade: ' + (w.review_note || '')}) : null,
    clash ? h('div', {class: 'notice bad', text: `Kâğıttaki sonuç (${META.option('workpapers', 'result', w.result)}) bağlı test sonucuyla (${META.option('executions', 'status', x.status)}) çelişiyor; sonucu veya bağlı testi düzeltin.`}) : null,
    section('Çalışma kâğıdı', kv([['Denetim', w.audit_id ? h('a', {href: '#/audit/' + w.audit_id + '?tab=workpapers', text: titleOf(refRecord('audits', w.audit_id))}) : null],
      ['Kontrol', display('workpapers', 'control_id', w.control_id)], ['Test amacı', w.objective], ['Test adımları', w.procedure ? h('div', {class: 'clause-text', text: w.procedure}) : null],
      ['Örneklem', w.sample], ['Örnek büyüklüğü', w.sample_size], ['Bulunan istisna', w.exceptions_found], ['Kanaat', w.conclusion],
      ['Bağlı test sonucu', x ? h('span', {}, resultPill(x.status), ' ', h('a', {href: '#', text: fmt.datetime(x.executed_at), onclick: ev => { ev.preventDefault(); showExecution(x.id); }}))
        : h('span', {class: 'muted small', text: 'Gönderilirken kontrolün bu denetimdeki son testine bağlanır'})]])),
    section('Gözden geçirme (IIA 2340)', kv([['Hazırlayan', w.preparer], ['Gönderilme', fmt.datetime(w.prepared_at)], ['Gözden geçiren', w.reviewer], ['Zaman', fmt.datetime(w.reviewed_at)], ['Not', w.review_note]])));
  const buttons = [
    editable ? btn('Düzenle', () => recordForm('workpapers', w, {only: WP_FIELDS, onsaved: reload}), 'secondary') : null,
    editable ? btn('Gözden geçirmeye gönder', async () => { await api(`workpapers/${id}/submit`, {method: 'POST', body: {}}); toast('Gözden geçirmeye gönderildi'); reload(); }) : null,
    w.status === 'ready' && isAssurance() && w.preparer !== S.me.username ? btn('Onayla', async () => { await api(`workpapers/${id}/review`, {method: 'POST', body: {decision: 'approve'}}); toast('Onaylandı'); reload(); }) : null,
    w.status === 'ready' && isAssurance() && w.preparer !== S.me.username ? btn('İade et', () => transition('Çalışma kâğıdını iade et', 'Neyin düzeltilmesi gerektiğini yazın.', 'Gerekçe', 'İade et',
      note => api(`workpapers/${id}/review`, {method: 'POST', body: {decision: 'return', note}}).then(reload)), 'secondary') : null,
    w.status === 'ready' && w.preparer === S.me.username ? h('span', {class: 'muted small', text: 'Kendi kâğıdınızı başka bir denetçi gözden geçirir'}) : null];
  Drawer.open(w.code + ' · ' + w.title, body, buttons, 'Çalışma kâğıdı');
};

// ------------------------------------------------------------------ denetim çalışma alanı sekmeleri
AUDIT_TABS.splice(2, 0,
  {key: 'requests', label: 'Kanıt talepleri', count: a => (a.requests || []).length, render: (a, ctx) => {
    const r = a.requests || []; const open = ['planned', 'in_progress'].includes(a.status);
    const by = s => r.filter(x => x.status === s).length;
    return h('div', {},
      statStrip([['Toplam', fmt.num(r.length, 0)], ['Bekleniyor', fmt.num(by('requested') + by('rejected'), 0), by('requested') + by('rejected') ? 'warn' : ''],
        ['İncelemede', fmt.num(by('submitted'), 0), by('submitted') ? 'warn' : ''], ['Kabul', fmt.num(by('accepted'), 0), 'good']]),
      h('div', {class: 'panel'}, h('div', {class: 'panel-title'}, h('h3', {text: 'Talepler'}),
        canWrite('evidence_requests') && open ? btn('Plan kontrolleri için kanıt iste', () => requestEvidence(a, a.controls.filter(c => c.planned && c.active), ctx.reload), 'secondary small') : null),
        r.length ? h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Kod', 'Kontrol', 'Talep edilen', 'Teslim', 'Durum'].map(t => h('th', {text: t})))),
          h('tbody', {}, r.map(x => h('tr', {class: 'clickable', onclick: () => openRecord('evidence_requests', x.id)}, h('td', {class: 'cell-primary', text: x.code}),
            h('td', {text: x.control_code || '—'}), h('td', {text: personName(x.assignee)}), h('td', {class: late(x.due_date) && ['requested', 'rejected'].includes(x.status) ? 'late' : '', text: fmt.date(x.due_date)}),
            h('td', {}, display('evidence_requests', 'status', x.status)))))))
          : empty('Kanıt talebi yok', 'Test planındaki her kontrol için tek talep açın; kanıt kontrolün eşlendiği tüm maddelere sayılır.')));
  }},
  {key: 'workpapers', label: 'Çalışma kâğıtları', count: a => (a.workpapers || []).length, render: a => {
    const w = a.workpapers || []; const open = ['planned', 'in_progress'].includes(a.status);
    return h('div', {class: 'panel'}, h('div', {class: 'panel-title'}, h('h3', {text: 'Çalışma kâğıtları'}),
      canWrite('workpapers') && open ? btn('+ Çalışma kâğıdı', () => createRecord('workpapers', {audit_id: a.id}), 'secondary small') : null),
      h('p', {class: 'muted small', text: 'Her kâğıt hazırlayandan farklı bir denetçi tarafından gözden geçirilir; gözden geçirilmemiş kâğıt varken denetim tamamlanamaz.'}),
      w.length ? h('ul', {class: 'mini'}, w.map(x => h('li', {class: 'link', onclick: () => openRecord('workpapers', x.id)}, h('strong', {text: `${x.code} · ${x.title}`}),
        h('span', {class: 'cell-sub', text: [x.control_code, 'hazırlayan ' + (x.preparer || '—'), x.reviewer ? 'gözden geçiren ' + x.reviewer : null].filter(Boolean).join(' · ')}),
        h('div', {class: 'chips'}, display('workpapers', 'status', x.status), x.result ? resultPill(x.result) : null, x.mismatch ? h('span', {class: 'pill bad', title: x.mismatch, text: 'Test sonucuyla çelişiyor'}) : null)))) : empty('Çalışma kâğıdı yok', ''));
  }});

// ------------------------------------------------------------------ bulgu: yönetim yanıtı
function responseSection(f, reload) {
  const canRespond = f.owner === S.me.username || META.can('manage');
  const status = f.response_status;
  return section('Yönetim yanıtı', h('div', {},
    status ? h('div', {class: 'chips'}, display('findings', 'response_status', status), status === 'pending' && f.response_due ? pill('Son tarih ' + fmt.date(f.response_due), late(f.response_due) ? 'bad' : 'warn') : null) : h('div', {class: 'muted small', text: 'Yanıt istenmedi.'}),
    f.management_response ? h('p', {class: 'small', text: f.management_response}) : null,
    f.responded_by ? h('div', {class: 'muted small', text: `${f.responded_by} · ${fmt.datetime(f.responded_at)}`}) : null,
    f.escalation_status ? h('div', {class: 'notice' + (f.escalation_status === 'pending' ? ' warn' : '')},
      h('strong', {text: f.escalation_status === 'pending' ? 'Katılmama yanıtı Yönetici kararını bekliyor' : META.option('findings', 'escalation_status', f.escalation_status)}),
      f.escalation_note ? h('div', {class: 'small', text: f.escalation_note}) : null,
      f.escalation_by ? h('div', {class: 'muted small', text: `${personName(f.escalation_by)} · ${fmt.datetime(f.escalation_at)}`}) : null) : null),
    h('span', {class: 'toolbar'},
      f.escalation_status === 'pending' && S.me.role === 'ADMIN' && !S.me.external ? [
        btn('Bulguyu sürdür', () => escalationDialog(f, 'maintain', reload), 'small'),
        btn('Riski kabul et', () => escalationDialog(f, 'accept_risk', reload), 'secondary small')] : null,
      isAssurance() && !status ? btn('Yanıt iste', async () => { await api(`findings/${f.id}/request-response`, {method: 'POST', body: {}}); toast('Bulgu sahibinden yanıt istendi'); reload(); }, 'ghost small') : null,
      canRespond && ['open', 'in_progress'].includes(f.status) ? btn(f.management_response ? 'Yanıtı güncelle' : 'Yanıt ver', () => respondDialog(f, reload), 'ghost small') : null));
}
function escalationDialog(f, decision, done) {
  const keep = decision === 'maintain';
  transition((keep ? 'Bulguyu sürdür: ' : 'Riski kabul et: ') + f.code,
    keep ? 'Bulgu açık kalır; sahibine ve bulguyu açana kararınız bildirilir.' : 'Bulgu "Risk kabul edildi" olur; gerekçe kapanış geçmişine ve iz kaydına yazılır.',
    'Karar gerekçesi', keep ? 'Sürdür' : 'Riski kabul et', note => {
      if (note.length < 10) throw new Error('Karar gerekçesini yazın (en az 10 karakter)');
      return api(`findings/${f.id}/escalation`, {method: 'POST', body: {decision, note}}).then(() => { toast('Karar kaydedildi'); done(); });
    });
}
function respondDialog(f, done) {
  const st = h('select', {id: 'mrStatus'}, ['agreed', 'partially_agreed', 'disagreed'].map(v => h('option', {value: v, text: META.option('findings', 'response_status', v), selected: v === f.response_status})));
  const text = h('textarea', {id: 'mrText', value: f.management_response || '', placeholder: 'Katılıyorsanız eylem planı ve hedef tarih; katılmıyorsanız gerekçe.'});
  Modal.open('Yönetim yanıtı: ' + f.code, h('div', {}, h('p', {class: 'intro', text: f.title}),
    h('label', {class: 'field', for: 'mrStatus'}, 'Görüş', h('div', {class: 'control'}, st)), h('label', {class: 'field', for: 'mrText'}, 'Yanıt ve eylem planı', h('div', {class: 'control'}, text))), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Kaydet', async () => { await api(`findings/${f.id}/response`, {method: 'POST', body: {response_status: st.value, management_response: text.value.trim()}}); Modal.close(); toast('Yanıt kaydedildi'); done(); })]);
}

// ------------------------------------------------------------------ denetim raporu
PAGES['audit-report'] = async function auditReport(parts, params) {
  const id = Number(parts[1]);
  const d = await api(`audits/${id}/report` + (params && params.version ? `?version=${encodeURIComponent(params.version)}` : '')); const a = d.audit; const s = d.summary;
  const editable = d.live && !['completed', 'closed', 'cancelled'].includes(a.status) && isAssurance();
  const summary = h('textarea', {class: 'report-summary', value: a.executive_summary || '', 'aria-label': 'Yönetici özeti'});
  const latest = d.versions.length ? d.versions[0].version : null;
  setPage('Denetim raporu', `${a.code} · ${a.name}`, [btn('Yazdır / PDF', () => window.print(), 'secondary'),
    d.seal && isAssurance() && canWrite('audits') ? btn('Düzeltme kaydet', () => correctAudit(a.id, () => Router.go('audit-report/' + id)), 'secondary') : null,
    d.seal && isAssurance() && canWrite('audits') && !S.me.external ? btn('Raporu yayımla', () => publishReport(id, d.seal.version), 'secondary') : null,
    btn('Çalışma alanına dön', () => Router.go('audit/' + id), 'ghost')], [['Denetimler', 'r/audits'], [a.code, 'audit/' + id]]);
  const seal = d.seal ? h('div', {class: 'notice ' + (d.seal.verified ? '' : 'bad') + ' no-print-bg'},
    h('strong', {text: `Mühürlü rapor · sürüm ${d.seal.version}${d.seal.version !== latest ? ' (güncel sürüm ' + latest + ')' : ''}`}),
    h('div', {class: 'small', text: `${fmt.datetime(d.seal.created_at)} · ${d.seal.created_by} · ${d.seal.reason}`}),
    h('div', {class: 'small mono', text: 'SHA-256: ' + d.seal.sha256}),
    h('div', {class: 'small', text: d.seal.verified ? 'Bütünlük doğrulandı: içerik saklandığı andan beri değişmedi.' : 'UYARI: içerik özetle uyuşmuyor; rapor saklandıktan sonra değiştirilmiş olabilir.'}),
    d.versions.length > 1 ? h('div', {class: 'toolbar no-print'}, h('span', {class: 'muted small', text: 'Sürümler:'}),
      d.versions.map(v => btn(`${v.version}`, () => Router.go(`audit-report/${id}?version=${v.version}`), v.version === d.seal.version ? 'small' : 'ghost small', {title: `${fmt.datetime(v.created_at)} · ${v.reason}`}))) : null)
    : h('div', {class: 'notice warn no-print', text: d.disclaimer});
  const sev = s.findings_by_severity || {};
  const draftBtn = editable ? btn('Özet taslağı oluştur', async () => {
    const r = await api(`audits/${id}/report-draft`, {method: 'POST', body: {}});
    summary.value = r.ai ? r.ai.summary + (r.ai.key_messages.length ? '\n\n' + r.ai.key_messages.map(m => '• ' + m).join('\n') : '') : r.rules.summary;
    toast(r.ai ? 'Model taslağı hazır; gözden geçirip kaydedin' : 'Kural tabanlı taslak hazır' + (r.ai_note ? ' (' + r.ai_note + ')' : ''));
  }, 'ghost small') : null;
  content(h('article', {class: 'report'}, seal,
    h('header', {class: 'report-head'}, h('div', {}, h('div', {class: 'muted small', text: `${a.kind_label} · ${a.status_label}`}), h('h2', {text: a.name}),
      h('div', {class: 'small', text: `${a.code} · ${fmt.date(a.actual_start || a.planned_start)} – ${fmt.date(a.actual_end || a.planned_end)}`})),
      a.opinion_label ? h('div', {class: 'opinion'}, h('span', {class: 'muted small', text: 'Genel görüş'}), h('strong', {text: a.opinion_label})) : null),
    section('Yönetici özeti', h('div', {}, editable ? summary : h('p', {class: 'clause-text', text: a.executive_summary || '—'}),
      editable ? h('div', {class: 'toolbar no-print'}, draftBtn, btn('Özeti kaydet', async () => { await api(`audits/${id}`, {method: 'PATCH', body: {executive_summary: summary.value.trim() || null}}); toast('Özet kaydedildi'); }, 'small')) : null)),
    section('Amaç, kapsam ve ekip', kv([['Amaç', a.audit_objective], ['Kapsam', a.scope], ['Standartlar', d.standards.map(x => `${x.code} ${x.version || ''} (${x.clauses} madde)`).join(' · ')],
      ['Süreçler', d.processes.join(', ')], ['Baş denetçi', a.lead_auditor], ['Denetçiler', a.auditors], ['Denetlenenler', a.auditees]])),
    statStrip([['Planlı kontrol', fmt.num(s.tests, 0)], ['Başarılı', fmt.num(s.pass, 0), 'good'], ['Başarısız', fmt.num(s.fail, 0), s.fail ? 'bad' : ''],
      ['Test edilmeyen', fmt.num(s.untested, 0), s.untested ? 'warn' : ''], ['Bulgu', `${s.findings} (K${sev.critical || 0} · Y${sev.high || 0} · O${sev.medium || 0} · D${sev.low || 0})`]]),
    section(`Bulgular ve yönetim yanıtları (${d.findings.length})`, d.findings.length ? h('div', {}, d.findings.map(f => h('div', {class: 'report-finding'},
      h('div', {class: 'test-head'}, h('strong', {text: `${f.code} · ${f.title}`}), h('div', {class: 'chips'}, display('findings', 'severity', f.severity), display('findings', 'status', f.status))),
      f.description ? h('p', {class: 'small', text: f.description}) : null,
      kv([['Kök neden', f.root_cause], ['Etkilenen maddeler', f.clauses.join(', ')], ['Sorumlu / hedef', [f.owner, fmt.date(f.due_date)].filter(x => x && x !== '—').join(' · ')],
        ['Yönetim yanıtı', f.response_label ? `${f.response_label}: ${f.management_response || ''}` : 'Bekleniyor'],
        ['Düzeltici faaliyetler', f.actions.map(x => `${x.code} ${x.title} (${META.option('grc_actions', 'status', x.status)}, ${fmt.date(x.due_date)})`).join(' · ')]])))) : h('p', {class: 'muted', text: 'Bulgu yok.'})),
    section('Test sonuçları', testTable(d.tests)),
    (d.unplanned_tests || []).length ? section(`Plan dışı test edilen kontroller (${d.unplanned_tests.length})`, h('div', {},
      h('p', {class: 'muted small', text: 'Test planında olmayan, denetim sırasında ayrıca test edilen kontroller; plan kapsamı sayımlarına girmez.'}), testTable(d.unplanned_tests))) : null,
    s.untested ? section('Kapsam sınırlaması', h('div', {},
      h('p', {class: 'small', text: `${s.untested} planlı kontrol bu denetimde test edilmedi: ${d.tests.filter(t => t.result === 'untested').map(t => t.code).join(', ')}.`}),
      a.untested_reason ? h('p', {class: 'clause-text', text: a.untested_reason}) : h('p', {class: 'muted small', text: d.live ? 'Denetim tamamlanırken test edilmeme gerekçesi yazılır.' : 'Gerekçe yazılmamış.'}))) : null,
    a.conclusion ? section('Denetim sonucu', h('p', {text: a.conclusion})) : null,
    (d.distributions || []).length ? section(`Dağıtım (${d.distributions.length})`, h('ul', {class: 'mini'}, d.distributions.map(x => h('li', {},
      h('strong', {text: `Sürüm ${x.version} · ${fmt.datetime(x.published_at)} · ${personName(x.published_by)}`}),
      h('span', {class: 'cell-sub', text: x.recipients.map(r => r.username ? personName(r.username) : r.name).join(', ')}),
      x.note ? h('span', {class: 'cell-sub', text: x.note}) : null)))) : null,
    h('footer', {class: 'muted small', text: `${d.disclaimer} Üretim: ${fmt.datetime(d.generated_at)}.${d.seal ? ' SHA-256: ' + d.seal.sha256 : ''}`})));
};

function testTable(tests) {
  const ev = t => (t.evidence || []).length ? h('div', {class: 'chips'}, t.evidence.map(e => h('span', {class: 'chip mono', title: 'SHA-256 ' + e.sha256, text: `${e.code} s${e.version}`}))) : '—';
  return h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Kontrol', 'Sonuç', 'Test tarihi', 'Örnek', 'İstisna', 'Kanıt sürümleri'].map((t, i) => h('th', {class: [3, 4].includes(i) ? 'num' : '', text: t})))),
    h('tbody', {}, tests.map(t => h('tr', {}, h('td', {text: `${t.code} · ${t.name}`}), h('td', {}, resultPill(t.result)), h('td', {text: fmt.date(t.executed_at)}),
      h('td', {class: 'num', text: t.sample_size ?? '—'}), h('td', {class: 'num', text: t.exceptions ?? '—'}), h('td', {}, ev(t)))))));
}
/** DNT-AN-36 (K-068): mühürlü sürüm dağıtım listesiyle yayımlanır; platform kullanıcısı alıcılara bildirim gider. */
function publishReport(id, version) {
  const to = h('textarea', {id: 'rpTo', placeholder: 'Her satıra bir alıcı: kullanıcı adı veya kurum dışı alıcı (ör. Denetim Komitesi)'});
  const note = h('textarea', {id: 'rpNote', placeholder: 'Dağıtım notu (isteğe bağlı)'});
  Modal.open(`Raporu yayımla (sürüm ${version})`, h('div', {},
    h('p', {class: 'intro', text: 'Görüntülenen mühürlü sürüm, SHA-256 özetiyle birlikte dağıtım kaydına yazılır. Platformdaki alıcılara bildirim gider; kurum dışı alıcılar adıyla kaydedilir.'}),
    h('label', {class: 'field', for: 'rpTo'}, h('span', {}, 'Alıcılar', h('span', {class: 'req', text: ' *'})), h('div', {class: 'control'}, to)),
    h('label', {class: 'field', for: 'rpNote'}, 'Not', h('div', {class: 'control'}, note))), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Yayımla', async () => {
      const recipients = to.value.split(/[\n,;]+/).map(x => x.trim()).filter(Boolean);
      if (!recipients.length) { to.focus(); throw new Error('En az bir alıcı yazın'); }
      await api(`audits/${id}/report/publish`, {method: 'POST', body: {recipients, note: note.value.trim(), version}});
      Modal.close(); toast('Rapor yayımlandı'); render();
    })]);
}

// ------------------------------------------------------------------ yıllık denetim planı
function closePlan(p) {
  const note = h('textarea', {id: 'planCloseNote', placeholder: 'Gerçekleşme özeti, ertelenen ve iptal edilen kalemlerin gerekçesi'});
  Modal.open(`Planı kapat: ${p.code}`, h('div', {},
    h('p', {class: 'intro', text: 'Kapanan planın kalemleri değiştirilemez ve plandan yeni denetim açılamaz. Not plan kaydına eklenir.'}),
    h('label', {class: 'field', for: 'planCloseNote'}, h('span', {}, 'Kapanış notu', h('span', {class: 'req', text: ' *'})), h('div', {class: 'control'}, note))), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Planı kapat', async () => {
      if (note.value.trim().length < 5) { note.focus(); throw new Error('Kapanış notunu yazın'); }
      await api(`audit_plans/${p.id}/close`, {method: 'POST', body: {note: note.value.trim()}}); Modal.close(); toast('Plan kapatıldı'); render();
    })]);
}
function approvePlan(p) {
  const note = h('textarea', {id: 'planApproveNote', placeholder: p.over_capacity ? 'Kapasite aşımının gerekçesi ve nasıl karşılanacağı (dış kaynak, erteleme, ek kadro)' : 'Onay notu (isteğe bağlı): komite kararı, toplantı tarihi'});
  Modal.open(`Planı onayla: ${p.code}`, h('div', {},
    p.over_capacity ? h('div', {class: 'notice warn', text: `Planlanan iş yükü ${p.planned_days} adam-gün; kapasite ${p.capacity_days} adam-gün (${p.capacity_gap} gün fazla). Onay için gerekçe zorunlu.`}) : null,
    h('p', {class: 'intro', text: 'Onaylanan planın kalemleri denetime dönüşür; kapsamı değiştirilemez.'}),
    h('label', {class: 'field', for: 'planApproveNote'}, h('span', {}, 'Onay notu', p.over_capacity ? h('span', {class: 'req', text: ' *'}) : null), h('div', {class: 'control'}, note))), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Planı onayla', async () => {
      if (p.over_capacity && note.value.trim().length < 10) { note.focus(); throw new Error('Kapasite aşımı gerekçesini yazın (en az 10 karakter)'); }
      await api(`audit_plans/${p.id}/approve`, {method: 'POST', body: {note: note.value.trim()}}); Modal.close(); toast('Plan onaylandı'); render();
    })]);
}
const priorityNote = p => {
  const w = p.weights; const s = p.selection;
  return `Puan = doğal risk × ${w.inherent} + en yüksek açık risk (en çok ${w.risk}) + açık bulgu × ${w.finding} (en çok ${w.finding_max}) + gecikme (en çok ${w.overdue}). ` +
    `Öneri: denetimi gelen veya puanı en az ${s.min_score} olan birimler, en çok ${s.max_items} kalem (politika: audit_plan.weights, audit_plan.selection).`;
};
function reviewPlan(p) {
  transition('Program gözden geçirmesi: ' + p.code, 'ISO 19011 md. 5.7: program hedeflerine ulaşıldı mı, program riskleri gerçekleşti mi, kapasite yetti mi, neyi iyileştireceğiz? Son gözden geçirme planda, hepsi iz kaydında saklanır.',
    'Gözden geçirme notu (en az 20 karakter)', 'Kaydet', note => {
      if (note.length < 20) throw new Error('Gözden geçirme notunu yazın (en az 20 karakter)');
      return api(`audit_plans/${p.id}/review`, {method: 'POST', body: {note}}).then(() => { toast('Gözden geçirme kaydedildi'); render(); });
    }, {value: p.review_note || ''});
}
// DNT-AN-04 (K-068): uygulama türündeki denetlenebilir birim CMDB kaydına bağlanır (CMDB modülü açıksa)
async function universeForm(record, done, defaults = {}) {
  const cmdb = hasModule('cmdb') && !!META.def('cmdb_cis');
  const cis = cmdb ? (await list('cmdb_cis').catch(() => [])).slice().sort((p, q) => String(p.name).localeCompare(String(q.name), TR)) : [];
  const sel = h('select', {id: 'auCi'}, h('option', {value: '', text: '— Bağlanmadı —'}),
    cis.map(c => h('option', {value: c.id, text: `${c.code} · ${c.name}`, selected: !!record && record.ci_id === c.id})));
  const extra = cmdb ? h('label', {class: 'field wide', for: 'auCi'}, 'CMDB kaydı (uygulama için)', h('div', {class: 'control'}, sel,
    h('div', {class: 'hint', text: 'Bağlanan öğenin riskleri önceliklendirmede sinyal olarak sayılır.'}))) : null;
  return recordForm('audit_universe', record, {defaults, skip: ['ci_id'], extra, collect: () => (cmdb ? {ci_id: sel.value ? Number(sel.value) : null} : {}), onsaved: done});
}
CREATE.audit_universe = defaults => universeForm(null, r => { refreshList('audit_universe'); if (Router.parse().parts[0] === 'audit-plan') render(); else openRecord('audit_universe', r.id); }, defaults);
EDIT.audit_universe = (record, done) => universeForm(record, done);
FORM_SKIP.audit_universe = ['ci_id'];
EXTRA_ACTIONS.audit_universe = u => (u.ci_id && hasModule('cmdb') && META.def('cmdb_cis') ? [btn('CMDB kaydını aç', () => openRecord('cmdb_cis', u.ci_id), 'ghost')] : []);
PAGES['audit-plan'] = async function auditPlanPage(parts, params) {
  const [plans, prios] = await Promise.all([api('audit_plans?order=-year'), api('audit_universe/priorities')]);
  const thisYear = new Date().getFullYear();
  const year = Number(params.get('year')) || (plans.some(p => p.year === thisYear) ? thisYear : plans[0] ? plans[0].year : thisYear);
  const plan = plans.find(p => p.year === year);
  const can = canWrite('audit_plans');
  setPage('Denetim Planı', 'Risk bazlı yıllık iç denetim planı: denetim evreni öncelik puanına göre sıralanır; plan kalemleri denetime dönüşür ve gerçekleşme izlenir.', [
    can ? btn('+ Denetlenebilir birim', () => createRecord('audit_universe'), 'secondary') : null,
    META.def('auditor_competences') ? btn('Denetçi yetkinlikleri', () => Router.go('r/auditor_competences'), 'ghost') : null,
    can && !plan ? btn(`${year} planını oluştur`, async () => { await api('audit_plans', {method: 'POST', body: {year, title: `${year} yılı iç denetim planı`}}); render(); }) : null]);
  let planNode = empty(`${year} planı yok`, 'Planı oluşturup öncelikli birimleri ekleyin.'); let planCtx = null;
  if (plan) {
    const p = await api(`audit_plans/${plan.id}/context`); planCtx = p;
    const PROG = {not_started: ['Başlamadı', 'neutral'], scheduled: ['Denetim açıldı', 'purple'], in_progress: ['Sürüyor', 'warn'], done: ['Tamamlandı', 'good'], deferred: ['Ertelendi', 'neutral'], cancelled: ['İptal', 'neutral']};
    const quarters = ['Q1', 'Q2', 'Q3', 'Q4'].map(q => h('div', {class: 'panel quarter'}, h('h3', {text: META.option('audit_plan_items', 'quarter', q)}),
      h('ul', {class: 'mini'}, p.items.filter(i => i.quarter === q).map(i => h('li', {}, h('strong', {text: i.universe_name}),
        h('span', {class: 'cell-sub', text: (i.rationale || '').slice(0, 160)}),
        h('div', {class: 'chips'}, pill(PROG[i.progress][0], PROG[i.progress][1]), pill('Puan ' + fmt.num(i.priority_score, 0), 'neutral'),
          i.audit_id ? h('a', {class: 'chip', href: '#/audit/' + i.audit_id, text: i.audit_code}) : can && p.status === 'approved' && i.status === 'planned' ? btn('Denetim aç', async () => {
            const r = await api(`audit_plan_items/${i.id}/start`, {method: 'POST', body: {}}); toast('Denetim açıldı; kapsamı seçin'); Router.go('audit/' + r.audit_id); }, 'ghost small') : null))))));
    planNode = h('div', {},
      h('div', {class: 'panel-title'}, h('h3', {}, `${p.code} · ${p.title} `, display('audit_plans', 'status', p.status)),
        h('div', {class: 'toolbar'}, can && p.status === 'draft' ? btn('Öncelikli birimleri ekle', async () => { const r = await api(`audit_plans/${p.id}/generate`, {method: 'POST', body: {}}); toast(`${r.added} kalem eklendi`); render(); }, 'secondary') : null,
          can && p.status !== 'closed' ? btn('Planı düzenle', () => recordForm('audit_plans', p, {only: p.status === 'draft' ? ['title', 'capacity_days', 'objectives', 'program_risks', 'notes'] : ['program_risks', 'notes'], onsaved: () => render()}), 'ghost') : null,
          can && p.status !== 'draft' ? btn('Program gözden geçirmesi', () => reviewPlan(p), 'ghost') : null,
          S.me.role === 'ADMIN' && p.status === 'draft' && p.items.length ? (p.created_by === S.me.username
            ? h('span', {class: 'muted small', text: 'Planı siz hazırladınız; başka bir Yönetici onaylar (dört göz).'})
            : btn('Planı onayla', () => approvePlan(p))) : null,
          S.me.role !== 'ADMIN' && p.status === 'draft' && p.items.length ? h('span', {class: 'muted small', text: 'Taslak planı Yönetici onaylar.'}) : null,
          can && p.status === 'approved' ? btn('Planı kapat', () => closePlan(p), 'ghost') : null)),
      p.approved_by ? h('div', {class: 'muted small', text: `Onaylayan: ${p.approved_by} · ${fmt.datetime(p.approved_at)}${p.approval_note ? ' · ' + p.approval_note : ''}`}) : null,
      p.over_capacity ? h('div', {class: 'notice warn', text: `Planlanan iş yükü (${p.planned_days} adam-gün) kapasiteyi (${p.capacity_days} adam-gün) ${p.capacity_gap} gün aşıyor.${p.status === 'draft' ? ' Onay için gerekçe yazılır veya kalemler azaltılır.' : ''}`}) : null,
      statStrip([['Kalem', fmt.num(p.items.length, 0)], ['Tamamlanan', fmt.num(p.counts.done || 0, 0), 'good'], ['Süren', fmt.num((p.counts.in_progress || 0) + (p.counts.scheduled || 0), 0)],
        ['Başlamayan', fmt.num(p.counts.not_started || 0, 0)], ['Gerçekleşme', fmt.pct(p.completion_pct)],
        ['İş yükü / kapasite', `${fmt.num(p.planned_days, 0)} / ${p.capacity_days ? fmt.num(p.capacity_days, 0) : '—'} gün`, p.over_capacity ? 'bad' : '']]),
      p.days_estimated ? h('p', {class: 'muted small', text: `${p.days_estimated} kalemin süresi yazılmadığı için ${p.default_days} adam-gün varsayıldı (politika: audit_plan.selection).`}) : null,
      p.objectives || p.program_risks || p.review_note ? h('div', {class: 'grid two'},
        p.objectives || p.program_risks ? section('Program hedefleri ve riskleri', kv([['Hedefler', p.objectives ? h('div', {class: 'clause-text', text: p.objectives}) : null],
          ['Program riskleri', p.program_risks ? h('div', {class: 'clause-text', text: p.program_risks}) : null]])) : null,
        p.review_note ? section('Son program gözden geçirmesi', kv([['Not', h('div', {class: 'clause-text', text: p.review_note})], ['Gözden geçiren', personName(p.reviewed_by)], ['Tarih', fmt.datetime(p.reviewed_at)]])) : null) : null,
      h('div', {class: 'grid four'}, quarters));
  }
  const top = prios.slice(0, 15);
  content(
    h('div', {class: 'filters'}, h('label', {}, 'Yıl ', h('select', {class: 'compact', onchange: e => Router.go('audit-plan?year=' + e.target.value)},
      [...new Set([...plans.map(p => p.year), year, thisYear + 1])].sort().map(y => h('option', {value: y, text: y, selected: y === year}))))),
    h('div', {class: 'panel'}, planNode),
    panel('Denetim evreni — öncelik sırası', h('div', {}, planCtx ? h('p', {class: 'muted small', text: priorityNote(planCtx)}) : null, top.length ? h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Birim', 'Tür', 'Puan', 'Gerekçe'].map((t, i) => h('th', {class: i === 2 ? 'num' : '', text: t})))),
      h('tbody', {}, top.map(u => h('tr', {class: 'clickable', onclick: () => openRecord('audit_universe', u.universe_id)}, h('td', {class: 'cell-primary'}, u.name, u.due ? h('span', {class: 'cell-sub', text: 'Denetim zamanı geldi'}) : null),
        h('td', {}, display('audit_universe', 'entity_type', u.entity_type)), h('td', {class: 'num'}, h('strong', {text: fmt.num(u.score, 0)}), progressBar(u.score)),
        h('td', {class: 'small', text: u.reasons.join(' · ')})))))) : empty('Denetim evreni boş', 'Süreç, şirket, tedarikçi ve uygulamaları denetlenebilir birim olarak ekleyin.')),
      h('a', {class: 'btn ghost small', href: '#/r/audit_universe', text: 'Tümü →'})));
};

// ------------------------------------------------------------------ yükümlülükler
const OBL_STATE = {compliant: ['Uyumlu', 'good'], partial: ['Kısmen', 'warn'], non_compliant: ['Uyumsuz', 'bad'], not_assessed: ['Değerlendirilmedi', 'neutral'],
  exception: ['İstisnalı', 'purple']};      // KNT-AN-25 (K-067): geçerli istisnası olan ve uyumsuz olmayan yükümlülük
const oblPill = s => pill(OBL_STATE[s][0], OBL_STATE[s][1]);
PAGES.obligations = async function obligationsPage() {
  const d = await api('obligations/summary');
  setPage('Yükümlülük Envanteri', 'Mevzuat ve sözleşme yükümlülükleri madde bazında; uyum durumu eşlenen kontrollerin son test sonucundan ve açık bulgulardan türetilir.',
    [canWrite('obligations') ? btn('+ Yeni yükümlülük', () => createRecord('obligations')) : null, btn('Liste görünümü', () => Router.go('r/obligations'), 'secondary')]);
  const c = d.counts;
  const regs = Object.entries(d.by_regulator).map(([reg, v]) => h('tr', {}, h('td', {class: 'cell-primary', text: META.option('obligations', 'regulator', reg)}),
    ...['compliant', 'partial', 'non_compliant', 'not_assessed', 'exception'].map(k => h('td', {class: 'num', text: v[k] || '·'}))));
  content(
    statStrip([['Uyumlu', fmt.num(c.compliant, 0), 'good'], ['Kısmen', fmt.num(c.partial, 0), c.partial ? 'warn' : ''], ['Uyumsuz', fmt.num(c.non_compliant, 0), c.non_compliant ? 'bad' : ''],
      ['Değerlendirilmedi', fmt.num(c.not_assessed, 0), c.not_assessed ? 'warn' : ''], ['İstisnalı', fmt.num(c.exception || 0, 0), c.exception ? 'warn' : ''],
      ['İnceleniyor', fmt.num(c.under_review || 0, 0), c.under_review ? 'warn' : '']]),
    (d.under_review || []).length ? panel(`Mevzuat değişikliği incelemesindeki yükümlülükler (${d.under_review.length})`, h('ul', {class: 'mini'}, d.under_review.map(o => h('li', {class: 'link', onclick: () => openRecord('obligations', o.id)},
      h('strong', {text: `${o.code} · ${o.title}`}), h('span', {class: 'cell-sub', text: `İnceleme başladı: ${fmt.date(o.updated_at)}${o.owner ? ' · sahibi ' + personName(o.owner) : ''}`}))))) : null,
    h('div', {class: 'grid two'},
      panel('Düzenleyiciye göre', regs.length ? h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Düzenleyici', 'Uyumlu', 'Kısmen', 'Uyumsuz', 'Bekleyen', 'İstisnalı'].map((t, i) => h('th', {class: i ? 'num' : '', text: t})))), h('tbody', {}, regs))) : empty('Yükümlülük yok', '')),
      panel('Dikkat gerektirenler', h('ul', {class: 'mini'}, d.items.filter(o => o.state !== 'compliant' || o.stale || o.inactive).slice(0, 12).map(o => h('li', {class: 'link', onclick: () => openRecord('obligations', o.id)},
        h('strong', {text: `${o.code} · ${o.title}`}), h('span', {class: 'cell-sub', text: `${o.source}${o.article ? ' ' + o.article : ''}`}), h('div', {class: 'chips'}, oblPill(o.state),
          o.findings ? pill(o.findings + ' açık bulgu', 'bad') : null, o.controls ? null : pill('Kontrol yok', 'warn'),
          o.stale ? pill(o.stale + ' kontrolün testi gecikmiş', 'warn') : null, o.inactive ? pill(o.inactive + ' pasif kontrol', 'neutral') : null)))))),
    panel(`Tüm yükümlülükler (${d.items.length})`, h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Kod', 'Yükümlülük', 'Kaynak', 'Düzenleyici', 'Kontrol', 'Durum'].map(t => h('th', {text: t})))),
      h('tbody', {}, d.items.map(o => h('tr', {class: 'clickable', onclick: () => openRecord('obligations', o.id)}, h('td', {class: 'cell-primary', text: o.code}), h('td', {text: o.title}),
        h('td', {class: 'small', text: `${o.source}${o.article ? ' · ' + o.article : ''}`}), h('td', {}, display('obligations', 'regulator', o.regulator)), h('td', {class: 'num', text: o.controls}), h('td', {}, oblPill(o.state)))))))));
};
DETAILS.obligations = async function obligationDetail(id) {
  let o; try { o = await api(`obligations/${id}/context`); } catch (e) { toast(e.message, false); return; }
  const reload = () => { refreshList('obligations'); DETAILS.obligations(id); };
  const can = canWrite('obligations');
  const editLinks = async () => {
    const controls = await list('controls', true);
    const picker = clausePicker(o.clauses.map(c => ({id: c.id})), {hint: 'Yükümlülüğün karşılığı olan standart maddeleri (ör. KVKK md.12 ↔ ISO/IEC 27701).'});
    const box = checklist(controls.filter(k => k.active), o.controls.map(k => k.id), {label: k => `${k.code} ${k.name}`});
    Modal.open('Eşlemeler: ' + o.code, tabs([{key: 'controls', label: 'Kontroller', render: () => box.node}, {key: 'clauses', label: 'Standart maddeleri', render: () => picker.node}]), [
      btn('Vazgeç', () => Modal.close(), 'secondary'),
      btn('Kaydet', async () => { await api(`obligations/${id}/links`, {method: 'POST', body: {controls: box.value(), clauses: picker.value()}}); Modal.close(); toast('Eşlemeler kaydedildi'); reload(); })], true);
  };
  const body = h('div', {}, h('div', {class: 'chips'}, oblPill(o.state), display('obligations', 'regulator', o.regulator), display('obligations', 'applicability', o.applicability), display('obligations', 'criticality', o.criticality)), h('br'),
    o.applicability === 'under_review' ? h('div', {class: 'notice warn', text: 'Mevzuat değişikliği nedeniyle inceleniyor: etkilenen kontrol, süreç ve dokümanlar aşağıda. Sonuçlandırmak için "İncelemeyi tamamla".'}) : null,
    o.state === 'exception' ? h('div', {class: 'notice', text: `Geçerli istisna nedeniyle "İstisnalı": istisna olmasaydı durum "${OBL_STATE[o.base_state][0]}" olurdu.`}) : null,
    (o.stale_controls || []).length ? h('div', {class: 'notice warn', text: `Testi sıklığına göre gecikmiş kontroller (eski sonuçları uyum durumunda sayılmaz): ${o.stale_controls.map(k => k.code).join(', ')}.`}) : null,
    (o.inactive_controls || []).length ? h('div', {class: 'notice warn', text: `Pasif kontroller yükümlülüğü karşılamaz: ${o.inactive_controls.map(k => k.code).join(', ')}. Eşlemeyi güncelleyin.`}) : null,
    section('Yükümlülük', kv([['Kaynak', `${o.source}${o.article ? ' · ' + o.article : ''}`], ['Türü', display('obligations', 'source_type', o.source_type)], ['Açıklama', o.description],
      ['Uymamanın sonucu', o.penalty], ['Sahip', o.owner], ['Şirket', display('obligations', 'company_id', o.company_id)], ['Yürürlük', fmt.date(o.effective_date)], ['Gözden geçirme', fmt.date(o.review_date)],
      ['Kaynak bağlantısı', o.reference_url ? extLink(o.reference_url) : null]])),
    section(`Karşılayan kontroller (${o.controls.length})`, recordList('controls', o.controls, {chips: k => [k.last_status ? resultPill(k.last_status) : pill('Test edilmedi', 'neutral')], none: 'Kontrol eşlenmedi'}),
      can ? btn('Eşlemeler', editLinks, 'ghost small') : null),
    o.clauses.length ? section(`Standart maddeleri (${o.clauses.length})`, h('div', {class: 'chips'}, o.clauses.map(c => h('a', {class: 'chip', href: '#', title: c.title, text: `${c.standard} ${c.code}`, onclick: e => { e.preventDefault(); DETAILS.clauses(c.id); }})))) : null,
    o.findings.length ? section(`Açık bulgular (${o.findings.length})`, recordList('findings', o.findings, {chips: f => [display('findings', 'severity', f.severity)]})) : null,
    o.exceptions.length ? section(`Geçerli istisnalar (${o.exceptions.length})`, recordList('policy_exceptions', o.exceptions, {sub: e => 'Bitiş ' + fmt.date(e.end_date)})) : null,
    o.processes.length ? section('Etkilenen süreçler', h('div', {class: 'chips'}, o.processes.map(p => h('a', {class: 'chip', href: '#/r/processes/' + p.id, text: p.name})))) : null,
    o.documents.length ? section('İlgili dokümanlar', recordList('documents', o.documents)) : null,
    (o.reviews || []).length ? section('İnceleme geçmişi', h('ul', {class: 'mini'}, o.reviews.map(r => h('li', {},
      h('strong', {text: `${fmt.datetime(r.occurred_at)} · ${personName(r.actor)} · ${r.method === 'REVIEW_COMPLETE' ? 'İnceleme tamamlandı' : 'Değişiklik incelemesi başladı'}`}),
      h('span', {class: 'cell-sub', text: [(r.changes || {}).note, (r.changes || {}).applicability ? 'Sonuç: ' + META.option('obligations', 'applicability', r.changes.applicability) : '',
        (r.changes || {}).effective_date ? 'Yeni yürürlük: ' + fmt.date(r.changes.effective_date) : '', ((r.changes || {}).affected_controls || []).length ? 'Etkilenen: ' + r.changes.affected_controls.join(', ') : ''].filter(Boolean).join(' · ')}))))) : null);
  const completeReview = () => {        // KNT-AN-24 (K-067)
    const result = h('select', {id: 'obResult'}, [['applicable', 'Uygulanır (kontroller güncellendi / güncellenecek)'], ['not_applicable', 'Uygulanmaz (değişiklik kurumu etkilemiyor)']].map(([v, l]) => h('option', {value: v, text: l})));
    const note = h('textarea', {id: 'obNote', placeholder: 'Ör. Yönetmelik değişikliği 30 günlük saklama süresini 60 güne çıkardı; yedekleme ve log kontrolleri güncellenecek.'});
    const eff = h('input', {type: 'date', id: 'obEff', value: o.effective_date || ''}); const rev = h('input', {type: 'date', id: 'obRev', value: o.review_date || ''});
    const box = o.controls.length ? checklist(o.controls, [], {label: k => `${k.code} ${k.name}`}) : null;
    Modal.open('İncelemeyi tamamla: ' + o.code, h('div', {class: 'formgrid'},
      h('p', {class: 'intro wide', text: 'İnceleme sonucu ve gerekçesi yükümlülüğün inceleme geçmişine yazılır; seçilen kontrollerin sahiplerine bildirim gider.'}),
      h('label', {class: 'field wide', for: 'obResult'}, h('span', {}, 'Sonuç', h('span', {class: 'req', text: ' *'})), h('div', {class: 'control'}, result)),
      h('label', {class: 'field wide', for: 'obNote'}, h('span', {}, 'Ne değişti, ne yapılacak?', h('span', {class: 'req', text: ' *'})), h('div', {class: 'control'}, note)),
      h('label', {class: 'field', for: 'obEff'}, 'Yeni yürürlük tarihi', h('div', {class: 'control'}, eff)), h('label', {class: 'field', for: 'obRev'}, 'Sonraki gözden geçirme', h('div', {class: 'control'}, rev)),
      box ? h('div', {class: 'field wide'}, 'Değişiklikten etkilenen kontroller', box.node) : null), [
      btn('Vazgeç', () => Modal.close(), 'secondary'),
      btn('Tamamla', async () => {
        if (note.value.trim().length < 10) { note.focus(); throw new Error('İnceleme sonucunu en az 10 karakterle açıklayın'); }
        await api(`obligations/${id}/complete-review`, {method: 'POST', body: {applicability: result.value, note: note.value.trim(), effective_date: eff.value || null, review_date: rev.value || null, control_ids: box ? box.value() : []}});
        Modal.close(); toast('İnceleme tamamlandı'); reload();
      })], true);
  };
  Drawer.open(`${o.code} · ${o.title}`, body, can ? [o.applicability === 'under_review' ? btn('İncelemeyi tamamla', completeReview) : null,
    o.applicability === 'under_review' ? null : btn('Değişiklik incelemesi', () => transition('Mevzuat değişikliği: ' + o.code, 'Ne değişti ve ne zaman yürürlüğe giriyor? Yükümlülük "inceleniyor" olur, sahibine bildirilir.', 'Değişiklik',
    'Kaydet', note => api(`obligations/${id}/change-review`, {method: 'POST', body: {note}}).then(reload)), 'ghost'),
    btn('Düzenle', () => recordForm('obligations', o, {onsaved: reload}), 'secondary')] : [], 'Yükümlülük');
};

// ------------------------------------------------------------------ politika istisnaları (K-042)
// İstisna: tek bir gereksinimden (kontrol, yükümlülük veya politika/prosedür) süreli, gerekçeli ve onaylı sapma.
// Risk bağı tanımlıdır: mevcut riske bağlanır, onayda risk açılır ya da (yalnızca düşük/orta) gerekmez.
const EX_SUBJECTS = [['control', 'Kontrol', 'Tanımlı bir kontrol uygulanamıyor (ör. MFA, yedekleme, log izleme).'],
  ['obligation', 'Yükümlülük', 'Mevzuat veya sözleşme maddesi bu süre boyunca karşılanamıyor.'],
  ['document', 'Politika / prosedür', 'Kontrole bağlanmamış bir doküman hükmü uygulanamıyor.']];
const EX_RISK = [['existing', 'Mevcut riske bağla', 'Sapma risk kaydındaki bir riski artırıyor; onayda risk sahibine bildirilir.'],
  ['new', 'Onayda risk kaydı aç', 'Onayla birlikte "İstisna: …" riski açılır; risk sahibi değerlendirir.'],
  ['none', 'Risk kaydı gerekmez', 'Yalnızca düşük ve orta düzeyde; sapma bu kayıtta izlenir.']];
const EX_FIELD = {control: 'control_id', obligation: 'obligation_id', document: 'document_id'};
const EX_STEPS = [['requested', 'Talep'], ['approved', 'Onay'], ['active', 'Geçerli'], ['ended', 'Sona erdi']];
function exChoice(name, items, value, onchange, label) {
  const box = h('div', {class: 'choices ex-cards', role: 'radiogroup', 'aria-label': label});
  for (const [v, title, help] of items) {
    const radio = h('input', {type: 'radio', name, value: v, checked: v === value});
    const el = h('label', {class: v === value ? 'on' : ''}, radio, h('span', {}, h('strong', {text: title}), h('span', {class: 'cell-sub', text: help})));
    radio.addEventListener('change', () => { box.querySelectorAll('label').forEach(l => l.classList.toggle('on', l === el)); onchange(v); });
    box.append(el);
  }
  return box;
}
async function exceptionForm(record = null, defaults = {}) {
  const res = 'policy_exceptions';
  const all = editableFields(res, {skip: ['code']}); const by = Object.fromEntries(all.map(f => [f.name, f]));
  const [settings] = await Promise.all([api('policy_exceptions/settings').catch(() => ({max_days: 365, warning_days: 14, max_renewals: 2, risks_enabled: true})),
    loadRefs(res, all.map(f => f.name)), ensurePeople()]);
  const base = {start_date: ymd(), end_date: ymd(90), owner: S.me.username, risk_level: 'medium', subject_type: 'control', ...defaults, ...(record || {})};
  if (!base.risk_link) base.risk_link = base.risk_id ? 'existing' : (['high', 'critical'].includes(base.risk_level) ? 'new' : 'none');
  let subject = base.subject_type || 'control'; let link = base.risk_link;
  const input = name => by[name] ? inputFor(res, by[name], base[name]) : null;
  const form = h('form', {class: 'formgrid ex-form', novalidate: true}, h('div', {class: 'notice bad wide form-error hidden', role: 'alert'}));
  if (base.renewal_of) form.append(h('div', {class: 'notice wide', text: `Yenileme talebi: ${defaults.renewal_code || 'önceki istisna'} için yeni süre. Onaylanana kadar önceki istisna kendi bitişine göre işler; en çok ${settings.max_renewals} yenileme yapılır.`}));
  const subjectFields = Object.fromEntries(Object.entries(EX_FIELD).map(([k, f]) => [k, input(f)]));
  const subjectHint = h('span', {class: 'hint'});
  const subjectBox = h('div', {class: 'wide ex-subject'}, Object.values(subjectFields));
  const showSubject = () => { for (const [k, el] of Object.entries(subjectFields)) el?.classList.toggle('hidden', k !== subject); subjectHint.textContent = subject === 'document' ? 'Doküman bir kontrole bağlıysa istisnayı kontrol için açın; kontrolün bağlı olduğu politika ve yükümlülükler kendiliğinden görünür.' : ''; };
  const riskInput = input('risk_id'); const levelInput = input('risk_level');
  const riskCards = h('div', {class: 'wide'});
  const drawRisk = () => {
    const high = ['high', 'critical'].includes(form.querySelector('[name=risk_level]')?.value);
    if (high && link === 'none') link = 'new';
    const items = EX_RISK.filter(([v]) => (v !== 'none' || !high) && (v !== 'new' || settings.risks_enabled));
    riskCards.replaceChildren(exChoice('exRisk', items, link, v => { link = v; riskInput?.classList.toggle('hidden', link !== 'existing'); validate(false); }, 'Risk kaydı'),
      high ? h('span', {class: 'hint', text: 'Yüksek ve kritik istisna risk kaydıyla izlenir; telafi edici kontrol zorunludur.'}) : null);
    riskInput?.classList.toggle('hidden', link !== 'existing');
  };
  const days = h('span', {class: 'hint ex-days'});
  const head = text => h('div', {class: 'wide ex-head'}, h('h4', {text}));
  append(form, [
    head('1. Neden sapılıyor?'),
    h('div', {class: 'field wide'}, exChoice('exSubject', EX_SUBJECTS, subject, v => { subject = v; showSubject(); validate(false); }, 'İstisna konusu')),
    subjectBox, h('div', {class: 'wide'}, subjectHint),
    head('2. Kapsam ve gerekçe'), input('title'), input('owner'), input('scope'), input('org_unit_id'), input('justification'),
    head('3. Risk ve telafi'), levelInput, input('compensating_control_id'), input('compensating_controls'), riskCards, riskInput,
    head('4. Süre'), input('start_date'), input('end_date'), h('div', {class: 'wide'}, days)]);
  const read = () => {
    const fields = all.filter(f => form.querySelector(`[name="${f.name}"]`));
    const {data, errors} = readForm(form, res, fields);
    for (const [k, f] of Object.entries(EX_FIELD)) if (k !== subject) data[f] = null;
    data.subject_type = subject; data.risk_link = link; if (link !== 'existing') data.risk_id = null;
    if (!data[EX_FIELD[subject]]) errors[EX_FIELD[subject]] = 'İstisnanın konusu olan kaydı seçin';
    if (['high', 'critical'].includes(data.risk_level) && !data.compensating_controls) errors.compensating_controls = 'Yüksek ve kritik istisnada zorunlu';
    if (link === 'existing' && !data.risk_id) errors.risk_id = 'Bağlanacak riski seçin';
    if (data.compensating_control_id && data.compensating_control_id === data.control_id) errors.compensating_control_id = 'İstisna konusu kontrolden farklı olmalı';
    if (data.start_date && data.end_date) {
      const n = Math.round((parseDay(data.end_date) - parseDay(data.start_date)) / 86400000);
      days.textContent = n >= 0 ? `Süre ${n} gün · en çok ${settings.max_days} gün · bitişten ${settings.warning_days} gün önce hatırlatılır` : '';
      days.classList.toggle('late', n > settings.max_days);
      if (n < 0) errors.end_date = 'Bitiş başlangıçtan önce olamaz';
      else if (n > settings.max_days) errors.end_date = `En çok ${settings.max_days} gün; daha uzun ihtiyaç yenileme talebiyle onaylanır`;
    }
    if (base.renewal_of) data.renewal_of = base.renewal_of;
    return {data, errors};
  };
  let touched = false;
  const validate = (show = true) => { const r = read(); if (show || touched) showErrors(form, r.errors, Object.keys(r.errors).length && show ? 'Eksik veya hatalı alanları düzeltin' : ''); return r; };
  form.addEventListener('change', e => { if (e.target.name === 'risk_level') drawRisk(); touched = true; validate(false); });
  showSubject(); drawRisk(); read();
  const save = async () => {
    const {data, errors} = validate(true); if (Object.keys(errors).length) return;
    let payload = data;
    if (record) { payload = {}; for (const [k, v] of Object.entries(data)) if ((record[k] ?? null) !== v) payload[k] = v; if (!Object.keys(payload).length) { toast('Değişiklik yok'); return; } }
    else for (const k of Object.keys(payload)) if (payload[k] === null) delete payload[k];
    try {
      const out = record ? await api(`${res}/${record.id}`, {method: 'PATCH', body: payload}) : await api(res, {method: 'POST', body: payload});
      invalidate(res); toast(record ? 'Kaydedildi' : 'İstisna talebi açıldı; Yönetici onayına gönderildi');
      refreshList(res); DETAILS.policy_exceptions(record ? record.id : out.id);
    } catch (e) { showErrors(form, {}, e.message); throw e; }
  };
  form.addEventListener('submit', e => { e.preventDefault(); save(); });
  Drawer.open(record ? 'Düzenle: ' + record.code : (base.renewal_of ? 'Yenileme talebi' : 'Yeni politika istisnası'), form,
    [btn('Vazgeç', () => (record ? DETAILS.policy_exceptions(record.id) : Drawer.close()), 'secondary'), btn(record ? 'Kaydet' : 'Onaya gönder', save)], 'Politika istisnası');
}
CREATE.policy_exceptions = defaults => exceptionForm(null, defaults);
function exStage(x) {
  const s = x.effective_status;
  const at = s === 'requested' ? 1 : s === 'approved' ? 2 : 3;      // talep verildi, karar bekleniyor
  const end = {rejected: 'Reddedildi', expired: 'Süresi doldu', revoked: 'Geri alındı', closed: 'Uyum sağlandı'}[s];
  return h('ol', {class: 'ex-steps'}, EX_STEPS.map(([k, label], i) => {
    const text = i === 3 && end ? end : i === 1 && s === 'rejected' ? 'Reddedildi' : label;
    const cls = s === 'rejected' ? (i <= 1 ? (i === 1 ? 'bad' : 'done') : 'off') : i < at ? 'done' : i === at ? (i === 3 ? (s === 'closed' ? 'done' : 'end') : 'now') : 'off';
    return h('li', {class: cls}, h('span', {text}), i === 0 ? h('small', {text: fmt.date(x.created_at)}) : i === 1 && x.decided_at ? h('small', {text: fmt.date(x.decided_at)}) :
      i === 2 && s === 'approved' ? h('small', {text: `${x.days_left} gün kaldı`}) : i === 3 && x.closed_at ? h('small', {text: fmt.date(x.closed_at)}) : null);
  }));
}
/** Bağlı risk beyandan yüksek düzeydeyse onay, farkın açıkça kabul edilmesini ister (KNT-AN-28). */
function approveWithGap(x, reload) {
  const note = h('textarea', {id: 'gapNote'}); const ack = h('input', {type: 'checkbox', id: 'gapAck'});
  const g = x.level_gap;
  Modal.open('İstisnayı onayla: ' + x.code, h('div', {},
    h('div', {class: 'notice warn', text: `Talepte düzey ${META.option('policy_exceptions', 'risk_level', g.declared)} beyan edildi; bağlı risk ${g.risk_code} ${META.option('supplier_risks', 'risk_level', g.risk)} düzeyinde değerlendirilmiş.`}),
    h('label', {class: 'field', for: 'gapNote'}, h('span', {}, 'Gerekçe', h('span', {class: 'req', text: ' *'})), h('div', {class: 'control'}, note)),
    h('label', {class: 'toggle', for: 'gapAck'}, ack, 'Düzey farkını gördüm; istisnayı bağlı riskin düzeyiyle kabul ediyorum (denetim izine yazılır)')), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Onayla', async () => {
      if (!note.value.trim()) { note.focus(); throw new Error('Gerekçe gerekli'); }
      if (!ack.checked) { ack.focus(); throw new Error('Onaylamak için düzey farkını kabul edin'); }
      await api(`policy_exceptions/${x.id}/decide`, {method: 'POST', body: {decision: 'approve', note: note.value.trim(), accept_level_gap: true}});
      Modal.close(); reload(); })]);
}
DETAILS.policy_exceptions = async function exceptionDetail(id) {
  await loadRefs('policy_exceptions');
  let x; try { x = await api(`policy_exceptions/${id}/context`); } catch (e) { toast(e.message, false); return; }
  const reload = () => { refreshList('policy_exceptions'); DETAILS.policy_exceptions(id); };
  const subj = x.subject.record; const subjLink = {control: 'controls', obligation: 'obligations', document: 'documents'}[x.subject_type];
  const rel = {document: 'Politika', obligation: 'Yükümlülük', control: 'Kontrol'};
  const relRes = {document: 'documents', obligation: 'obligations', control: 'controls'};
  const lastPill = st => st ? resultPill(st) : pill('Test edilmedi', 'neutral');
  const r = x.risk; const kc = x.compensating_control;
  const warnings = [
    x.effective_status === 'approved' && x.days_left <= x.warning_days ? h('div', {class: 'notice warn', text: `İstisna ${x.days_left} gün içinde sona eriyor. Uyum sağlandıysa kapatın; sürmesi gerekiyorsa yenileme talebi açın.`}) : null,
    kc && kc.last_status === 'fail' ? h('div', {class: 'notice bad', text: 'Telafi edici kontrolün son testi başarısız: istisnanın dayanağı zayıfladı. Yöneticiye bildirin veya istisnayı geri aldırın.'}) : null,
    r && r.over_appetite ? h('div', {class: 'notice warn', text: `Bağlı riskin puanı (${fmt.num(r.score)}) risk iştahının (${r.appetite}) üzerinde; kabul risk sürecinde ayrıca gerekçelendirilmelidir.`}) : null,
    x.level_gap ? h('div', {class: 'notice warn', text: `Beyan edilen düzey ${META.option('policy_exceptions', 'risk_level', x.level_gap.declared)}, bağlı risk ${x.level_gap.risk_code} ise ${META.option('supplier_risks', 'risk_level', x.level_gap.risk)} düzeyinde. Onaylayan farkı açıkça kabul eder; düzey yanlışsa talebi reddedin, talep eden düzeyi düzeltip yeniden göndersin.`}) : null];
  const body = h('div', {},
    h('div', {class: 'chips'}, display('policy_exceptions', 'status', x.status), display('policy_exceptions', 'risk_level', x.risk_level),
      x.renewal_count ? pill(`${x.renewal_count}. yenileme`, 'purple') : null), h('br'),
    exStage(x), warnings.filter(Boolean).length ? h('div', {class: 'ex-warn'}, warnings) : null,
    section('Neden sapılıyor?', h('div', {},
      h('div', {class: 'ex-subject-card'}, h('span', {class: 'cell-sub', text: META.option('policy_exceptions', 'subject_type', x.subject_type) || '—'}),
        subj ? h('a', {href: `#/r/${subjLink}/${subj.id}`, class: 'cell-primary', text: `${subj.code} · ${subj.name}`}) : h('span', {class: 'muted', text: 'Konu seçilmemiş (eski kayıt)'}),
        x.subject_type === 'control' && subj ? h('span', {class: 'cell-sub'}, 'Son test: ', lastPill(subj.last_status)) : null),
      x.subject.related.length ? h('div', {class: 'small muted', text: x.subject_type === 'control' ? 'Bu kontrol aşağıdaki gereksinimleri karşılıyor; istisna süresince bunlar da etkilenir:' : 'Bu gereksinimi karşılayan kontroller:'}) : null,
      x.subject.related.length ? h('ul', {class: 'mini'}, x.subject.related.map(o => h('li', {class: 'link', onclick: () => Router.go(`r/${relRes[o.kind]}/${o.id}`)},
        h('span', {class: 'chip', text: rel[o.kind]}), ' ', h('strong', {text: o.code}), ' ', o.name))) : null)),
    section('Kapsam ve gerekçe', kv([['Kapsam', x.scope], ['Gerekçe', x.justification], ['Sahip', x.owner], ['Birim', display('policy_exceptions', 'org_unit_id', x.org_unit_id)],
      ['Süre', `${fmt.date(x.start_date)} – ${fmt.date(x.end_date)} (${x.duration_days} gün)`]])),
    section('Risk ve telafi', kv([
      ['Risk kaydı', r ? h('span', {}, h('a', {href: '#/r/supplier_risks/' + r.id, text: `${r.code} · ${r.title}`}),
        h('span', {class: 'cell-sub', text: [r.created_by_exception ? 'onayla açıldı' : 'mevcut risk', r.risk_level ? 'seviye ' + META.option('supplier_risks', 'risk_level', r.risk_level) : '', `iştah ${r.appetite}`].filter(Boolean).join(' · ')})) :
        h('span', {class: 'muted', text: {new: 'Onayda açılacak', none: 'Risk kaydı gerekmez (düşük/orta)', existing: '—'}[x.risk_link] || '—'})],
      ['Telafi edici kontroller', x.compensating_controls],
      ['Telafi edici kontrol kaydı', kc ? h('span', {}, h('a', {href: '#/r/controls/' + kc.id, text: `${kc.code} · ${kc.name}`}), ' ', lastPill(kc.last_status)) : null]])),
    x.renewals.length || x.renewed_by.length ? section('Yenileme zinciri', h('ul', {class: 'mini'},
      x.renewals.slice().reverse().map(o => h('li', {class: 'link', onclick: () => DETAILS.policy_exceptions(o.id)}, h('strong', {text: o.code}), ` ${fmt.date(o.start_date)} – ${fmt.date(o.end_date)} · `, display('policy_exceptions', 'status', o.status))),
      h('li', {class: 'ex-current'}, h('strong', {text: x.code}), ` ${fmt.date(x.start_date)} – ${fmt.date(x.end_date)} · bu kayıt`),
      x.renewed_by.map(o => h('li', {class: 'link', onclick: () => DETAILS.policy_exceptions(o.id)}, h('strong', {text: o.code}), ` ${fmt.date(o.start_date)} – ${fmt.date(o.end_date)} · `, display('policy_exceptions', 'status', o.status))))) : null,
    section('Karar', kv([['Talep eden', x.requested_by], ['Onaylayan', x.approver], ['Karar zamanı', fmt.datetime(x.decided_at)], ['Notlar', x.decision_note]])),
    x.needs_confirmation ? h('div', {class: 'notice warn', text: 'İstisnanın süresi doldu ve yenilenmedi. Gereksinim yeniden uygulanıyorsa sahibi "Kapanışı teyit et" ile ne yapıldığını yazar; teyit edilene kadar istisna İşlerim\'de ve sağlık kontrolünde kalır.'}) : null,
    x.closure_confirmed_at || x.followup_task ? section('Süre sonu takibi', kv([
      ['Açılan kontrol görevi', x.followup_task ? h('a', {href: '#/control-tasks?task=' + x.followup_task.id, text: x.followup_task.code}) : null],
      ['Görev durumu', x.followup_task ? display('control_tasks', 'status', x.followup_task.status) : null],
      ['Kapanışı teyit eden', x.closure_confirmed_by ? personName(x.closure_confirmed_by) : null], ['Teyit zamanı', fmt.datetime(x.closure_confirmed_at)], ['Teyit notu', x.closure_note]])) : null);
  const admin = S.me.role === 'ADMIN'; const self = [x.requested_by, x.owner].includes(S.me.username);
  const active = x.effective_status === 'approved'; const openRenewal = x.renewed_by.some(o => ['requested', 'approved'].includes(o.status));
  const canRenew = canWrite('policy_exceptions') && ['approved', 'expired'].includes(x.effective_status) && !openRenewal && x.renewal_count < x.max_renewals;
  const buttons = [
    x.status === 'requested' && canWrite('policy_exceptions') && (S.me.role === 'ADMIN' || [x.requested_by, x.owner].includes(S.me.username)) ? btn('Düzenle', () => exceptionForm(x), 'secondary') : null,
    x.status === 'requested' && admin && !self ? btn('Onayla', () => x.level_gap ? approveWithGap(x, reload) : transition('İstisnayı onayla: ' + x.code,
      x.risk_link === 'new' ? 'Onayla birlikte risk kaydında "İstisna" riski açılır. Gerekçe değiştirilemez denetim izine yazılır.' : 'Onay gerekçesi değiştirilemez denetim izine yazılır.', 'Gerekçe', 'Onayla',
      note => api(`policy_exceptions/${id}/decide`, {method: 'POST', body: {decision: 'approve', note}}).then(reload))) : null,
    x.status === 'requested' && admin && !self ? btn('Reddet', () => transition('İstisnayı reddet: ' + x.code, '', 'Gerekçe', 'Reddet',
      note => api(`policy_exceptions/${id}/decide`, {method: 'POST', body: {decision: 'reject', note}}).then(reload)), 'secondary') : null,
    x.status === 'requested' && admin && self ? h('span', {class: 'muted small', text: 'Kendi talebinizi onaylayamazsınız'}) : null,
    active && (admin || S.me.username === x.owner) ? btn('Uyum sağlandı, kapat', () => transition('İstisnayı kapat: ' + x.code, 'Sapma giderildi ve gereksinim yeniden uygulanıyor. Bağlı riskin sahibine yeniden değerlendirme bildirilir.', 'Ne yapıldı?', 'Kapat',
      note => api(`policy_exceptions/${id}/close`, {method: 'POST', body: {note}}).then(reload)), 'secondary') : null,
    canRenew ? btn('Yenileme talebi', () => exceptionForm(null, {...Object.fromEntries(['title', 'subject_type', 'control_id', 'obligation_id', 'document_id', 'scope', 'justification', 'risk_level', 'risk_link', 'risk_id', 'compensating_controls', 'compensating_control_id', 'owner', 'org_unit_id'].map(k => [k, x[k]])),
      risk_link: x.risk_id ? 'existing' : x.risk_link, renewal_of: x.id, renewal_code: x.code, start_date: x.end_date >= ymd() ? x.end_date : ymd(), end_date: ymd(Math.max(30, x.days_left + 90))}), 'secondary') : null,
    x.needs_confirmation && (admin || S.me.username === x.owner) ? btn('Kapanışı teyit et', () => transition('Kapanışı teyit et: ' + x.code, 'İstisnanın konusu olan gereksinim yeniden uygulanıyor mu? Ne yapıldığını yazın (ör. MFA tüm yönetici hesaplarında açıldı).', 'Ne yapıldı?', 'Teyit et',
      note => api(`policy_exceptions/${id}/confirm-closure`, {method: 'POST', body: {note}}).then(reload))) : null,
    active && admin ? btn('Geri al', () => transition('İstisnayı geri al: ' + x.code, 'İstisna hemen sona erer; bağlı riskin sahibine bildirilir.', 'Gerekçe', 'Geri al',
      note => api(`policy_exceptions/${id}/revoke`, {method: 'POST', body: {note}}).then(reload)), 'ghost') : null];
  Drawer.open(x.code + ' · ' + x.title, body, buttons, 'Politika istisnası');
};
LIST_TOP.policy_exceptions = async function exceptionMonitor(box) {
  const s = await api('policy_exceptions/summary');
  const filter = values => { S.filters.policy_exceptions = {q: '', values, sort: null, page: 0}; Router.go('r/policy_exceptions'); };
  const item = (label, value, cls, onclick, hint) => h(onclick ? 'button' : 'div', {class: 'stat ' + (value ? cls : ''), type: onclick ? 'button' : null, title: hint || null, onclick},
    h('span', {class: 'stat-value', text: fmt.num(value)}), h('span', {class: 'stat-label', text: label}));
  const watch = [...s.failing_compensating.map(e => [e, 'Telafi edici kontrol başarısız', 'bad']), ...s.over_appetite.map(e => [e, 'Bağlı risk iştah üstünde', 'warn']),
    ...(s.level_gap || []).map(e => [e, 'Bağlı risk beyandan yüksek düzeyde', 'warn']),
    ...s.expiring.map(e => [e, `Bitiş ${fmt.date(e.end_date)}`, 'warn'])];
  const grouped = new Map();      // aynı istisna tek satırda, nedenleri yan yana
  for (const [e, why, tone] of watch) { const g = grouped.get(e.id) || {e, reasons: []}; if (!g.reasons.some(([w]) => w === why)) g.reasons.push([why, tone]); grouped.set(e.id, g); }
  box.replaceChildren(...[h('div', {class: 'stat-strip'},
    item('Onay bekliyor', s.requested, 'warn', () => filter({status: 'requested'})), item('Geçerli', s.active, '', () => filter({status: 'approved'})),
    item('Yakında bitiyor', s.expiring.length, 'warn', null, 'Hatırlatma süresi içinde bitecek geçerli istisnalar'),
    item('Yüksek / kritik', s.high, 'bad'), item('Risk kaydı yok', s.no_risk, ''), item('Telafi kontrolü başarısız', s.failing_compensating.length, 'bad'),
    item('Yenilenmiş', s.renewed, '')),
  grouped.size ? h('div', {class: 'panel ex-watch'}, h('div', {class: 'panel-title'}, h('h3', {text: 'İzlenecek istisnalar'})), h('ul', {class: 'mini'}, [...grouped.values()]
    .map(({e, reasons}) => h('li', {class: 'link', onclick: () => openRecord('policy_exceptions', e.id)}, h('strong', {text: e.code}), ' ', e.title, ' ', ...reasons.map(([why, tone]) => pill(why, tone)))))) : null].filter(Boolean));
};

// ------------------------------------------------------------------ okundu beyanı
DETAILS.attestation_campaigns = async function campaignDetail(id) {
  let k; try { k = await api(`attestation_campaigns/${id}/context`); } catch (e) { toast(e.message, false); return; }
  const reload = () => { refreshList('attestation_campaigns'); DETAILS.attestation_campaigns(id); };
  const can = canWrite('attestation_campaigns'); const p = k.progress;
  const body = h('div', {}, h('div', {class: 'chips'}, display('attestation_campaigns', 'status', k.status), display('attestation_campaigns', 'audience', k.audience)), h('br'),
    k.revision_changed ? h('div', {class: 'notice warn', text: `Politika bu kampanyadan sonra yeni revizyona geçti (kampanya revizyon ${k.revision_changed.campaign}, geçerli revizyon ${k.revision_changed.current}). Bu beyanlar eski metne aittir; yeni revizyon için yeni kampanya başlatın.`}) : null,
    k.new_eligible ? h('div', {class: 'notice', text: `Kampanya başladıktan sonra hedef kitleye ${k.new_eligible} kişi katıldı (işe başlayan veya birime eklenen). "Yeni katılanları ekle" ile beyan görevi atayın.`}) : null,
    k.status === 'open' && k.auto_close_days ? h('p', {class: 'small muted', text: `Son tarihten önce beyan vermeyenlere hatırlatma, son tarih geçince kişiye, birim yöneticisine ve kampanyayı açana bildirim gider; kampanya son tarihten ${k.auto_close_days} gün sonra kendiliğinden kapanır.`}) : null,
    p.total ? statStrip([['Hedef kişi', fmt.num(p.total, 0)], ['Beyan veren', fmt.num(p.acknowledged, 0), 'good'], ['Oran', fmt.pct(p.pct), p.pct >= 95 ? 'good' : 'warn'], ['Son tarih', fmt.date(k.due_date)]]) : null,
    section('Kampanya', kv([['Politika', k.document ? h('a', {href: '#/r/documents/' + k.document.id, text: `${k.document.code} · ${k.document.title}`}) : null], ['Revizyon', k.revision],
      ['Beyan metni', k.statement], ['Hedef birimler', k.units.map(u => u.name).join(', ')], ['Sonuç kanıtı', k.evidence_id ? h('a', {href: '#/r/evidence/' + k.evidence_id, text: 'Kanıtı aç'}) : null]])),
    k.people.length ? section('Kişiler', h('ul', {class: 'mini'}, k.people.slice(0, 200).map(x => h('li', {}, h('strong', {text: x.display_name || x.username}),
      h('div', {class: 'chips'}, display('attestations', 'status', x.status), x.acknowledged_at ? h('span', {class: 'muted small', text: fmt.datetime(x.acknowledged_at)}) : null))))) : null);
  const buttons = !can ? [] : [
    k.status === 'draft' ? btn('Düzenle', () => recordForm('attestation_campaigns', k, {onsaved: reload}), 'secondary') : null,
    k.status === 'draft' && k.audience === 'units' ? btn('Hedef birimler', async () => {
      const units = await list('org_units'); const ids = await pickMany('Hedef birimler', units, k.units.map(u => u.id));
      if (ids) { await api(`attestation_campaigns/${id}/units`, {method: 'POST', body: {org_unit_ids: ids}}); reload(); } }, 'secondary') : null,
    k.status === 'draft' ? btn('Başlat', async () => { if (!await confirmDialog('Kampanyayı başlat', 'Hedef kişilere beyan görevi atanır ve bildirim gider.', 'Başlat')) return;
      await api(`attestation_campaigns/${id}/launch`, {method: 'POST', body: {}}); toast('Kampanya başladı'); reload(); }) : null,
    k.status === 'open' && k.new_eligible ? btn(`Yeni katılanları ekle (${k.new_eligible})`, async () => {
      await api(`attestation_campaigns/${id}/add-members`, {method: 'POST', body: {}}); toast('Yeni katılanlara beyan görevi atandı'); reload(); }, 'secondary') : null,
    k.status === 'open' ? btn('Kapat ve kanıt üret', async () => { if (!await confirmDialog('Kampanyayı kapat', 'Sonuç dosyası kanıt olarak kaydedilir ve politikaya eşli kontrollere bağlanır.', 'Kapat')) return;
      await api(`attestation_campaigns/${id}/close`, {method: 'POST', body: {}}); toast('Kampanya kapandı'); reload(); }) : null];
  Drawer.open(k.code + ' · ' + k.title, body, buttons, 'Okundu beyanı');
};
function acknowledgeDialog(item) {
  const box = h('input', {type: 'checkbox', id: 'ackBox'});
  Modal.open('Okundu beyanı', h('div', {}, h('p', {class: 'intro', text: item.title}),
    h('p', {}, h('a', {href: '#/r/documents/' + item.document_id, text: 'Politikayı aç ve oku →', onclick: () => Modal.close()})),
    h('blockquote', {class: 'statement', text: item.statement}), h('label', {class: 'toggle', for: 'ackBox'}, box, h('span', {text: 'Okudum, anladım ve uyacağımı beyan ederim.'}))), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Beyan ver', async () => { if (!box.checked) throw new Error('Beyanı onaylayın'); await api(`attestations/${item.id}/acknowledge`, {method: 'POST', body: {confirm: true}}); Modal.close(); toast('Beyanınız kaydedildi'); render(); })]);
}

// ------------------------------------------------------------------ uygulanabilirlik bildirimi (SoA)
const SOA_STATE = {implemented: ['Uygulanıyor', 'good'], partial: ['Kısmen', 'warn'], not_implemented: ['Uygulanmıyor', 'bad'], not_applicable: ['Kapsam dışı', 'neutral']};
PAGES.soa = async function soaPage(parts, params) {
  const id = Number(parts[1]); const version = params.get('version');
  const d = await api(`standards/${id}/soa` + (version ? '?version=' + encodeURIComponent(version) : '')); const st = d.standard;
  const filter = params.get('state') || '';
  const q = version ? '?version=' + encodeURIComponent(version) : '';
  const go = extra => Router.go(`soa/${id}?` + new URLSearchParams({...(version ? {version} : {}), ...extra}));
  setPage('Uygulanabilirlik Bildirimi', `${st.code} ${st.version || ''} · ${st.name}`, [btn('CSV indir', () => download(`standards/${id}/soa${q ? q + '&' : '?'}format=csv`, 'soa.csv'), 'secondary'), btn('Yazdır', () => window.print(), 'secondary'),
    !version && S.me.role === 'ADMIN' && !S.me.external ? btn('SoA\'yı onayla', () => approveSoa(id), 'secondary') : null],
    S.me.external ? [] : [['Standart Kütüphanesi', 'library'], [stdName(st), 'standard/' + id]]);
  const rowsShown = d.rows.filter(r => !filter || r.state === filter);
  const seal = d.seal ? h('div', {class: 'notice' + (d.seal.verified ? '' : ' bad')},
    h('strong', {text: `Onaylı sürüm ${d.seal.version} · ${personName(d.seal.approved_by)} · ${fmt.datetime(d.seal.approved_at)}`}),
    d.seal.note ? h('div', {class: 'small', text: d.seal.note}) : null, h('div', {class: 'small mono', text: 'SHA-256: ' + d.seal.sha256}),
    h('div', {class: 'small', text: d.seal.verified ? 'Bütünlük doğrulandı: içerik onaylandığı andan beri değişmedi.' : 'UYARI: içerik özetle uyuşmuyor.'})) : null;
  const versions = (d.versions || []).length ? h('div', {class: 'toolbar no-print'}, h('span', {class: 'muted small', text: 'Onaylı sürümler:'}),
    btn('Güncel', () => Router.go('soa/' + id), version ? 'ghost small' : 'small'),
    d.versions.map(v => btn(String(v.version), () => Router.go(`soa/${id}?version=${v.version}`), String(v.version) === version ? 'small' : 'ghost small', {title: `${fmt.datetime(v.approved_at)} · ${v.approved_by}`}))) : null;
  content(seal || h('div', {class: 'notice small', text: d.note}), versions,
    d.changed_since_approval ? h('div', {class: 'notice warn', text: 'SoA son onaylı sürümden bu yana değişti (uygulanabilirlik, kontrol veya sonuçlar). Gözden geçirip yeniden onaylayın.'}) : null,
    !version && !S.me.external && !(d.versions || []).length ? h('div', {class: 'notice warn', text: 'Bu SoA henüz onaylanmadı. Yönetici onayladığında o anki hâl değişmez sürüm olarak saklanır (ISO/IEC 27001 md. 6.1.3 d).'}) : null,
    d.missing_inclusion ? h('p', {class: 'muted small', text: `${d.missing_inclusion} uygulanabilir maddede dahil etme gerekçesi yazılmadı (madde ayrıntısında "Dahil etme gerekçesi").`}) : null,
    h('div', {class: 'stat-strip'}, Object.entries(SOA_STATE).map(([k, [label, cls]]) => h('button', {type: 'button', class: 'stat ' + (filter === k ? 'on ' : '') + cls,
      onclick: () => go(filter === k ? {} : {state: k})}, h('span', {class: 'stat-value', text: fmt.num(d.counts[k], 0)}), h('span', {class: 'stat-label', text: label})))),
    h('div', {class: 'panel'}, h('div', {class: 'tablewrap'}, h('table', {class: 'soa'}, h('thead', {}, h('tr', {}, ['Madde', 'Uygulanabilir / gerekçe', 'Kontroller ve son sonuç', 'Durum'].map(t => h('th', {text: t})))),
      h('tbody', {}, rowsShown.map(r => h('tr', S.me.external ? {} : {class: 'clickable', onclick: () => DETAILS.clauses(r.id)},
        h('td', {class: 'cell-primary'}, r.code, h('span', {class: 'cell-sub', text: r.title})),
        h('td', {}, r.applicable ? h('span', {}, 'Evet', h('span', {class: 'cell-sub', text: r.inclusion_justification || ''})) : h('span', {}, 'Hayır', h('span', {class: 'cell-sub', text: r.justification || ''}))),
        h('td', {}, r.controls.length ? h('div', {class: 'chips'}, r.controls.map(k => h('span', {class: 'chip', title: k.name}, k.code, ' ', k.last_status ? resultPill(k.last_status) : pill('test yok', 'neutral'),
          k.test_state === 'overdue' ? pill('test gecikti', 'warn') : null))) : h('span', {class: 'muted', text: '—'}),
          r.exceptions.length ? h('div', {class: 'small', text: 'İstisna: ' + r.exceptions.join(', ')}) : null, r.documents.length ? h('div', {class: 'small muted', text: r.documents.join(' · ')}) : null),
        h('td', {}, pill(SOA_STATE[r.state][0], SOA_STATE[r.state][1]), r.open_findings ? h('span', {class: 'cell-sub', text: r.open_findings + ' açık bulgu'}) : null))))))));
};

function approveSoa(id) {
  transition('SoA\'yı onayla', 'SoA\'nın şu anki hâli (uygulanabilirlik, gerekçeler, kontroller ve sonuçlar) yeni onaylı sürüm olarak SHA-256 özetiyle saklanır; sonradan değiştirilemez.',
    'Onay notu (en az 10 karakter)', 'Onayla', note => {
      if (note.length < 10) throw new Error('Onay notunu yazın (en az 10 karakter)');
      return api(`standards/${id}/soa/approve`, {method: 'POST', body: {note}}).then(r => { toast(`SoA sürüm ${r.version} onaylandı`); render(); });
    });
}

// ------------------------------------------------------------------ kullanıcı formu: süreli erişim ve dış denetçi
async function accessForm(user, done) {
  const audits = await list('audits', true);
  const exp = h('input', {type: 'date', id: 'acExp', value: user.access_expires || '', min: ymd()});
  const ext = h('input', {type: 'checkbox', id: 'acExt', checked: !!user.external});
  const box = checklist(audits, user.audit_ids || [], {label: a => `${a.code} · ${a.name}`});
  Modal.open('Erişim süresi ve kapsam: ' + (user.display_name || user.username), h('div', {},
    h('p', {class: 'intro', text: 'Erişim sonu verilen hesap o tarihten sonra oturum açamaz. Dış denetçi hesabı salt okunurdur ve yalnızca seçilen denetimleri, onların bulgu ve kanıtlarını görür.'}),
    h('label', {class: 'field', for: 'acExp'}, 'Erişim sonu', h('div', {class: 'control'}, exp)),
    h('label', {class: 'toggle', for: 'acExt'}, ext, h('span', {text: 'Dış denetçi (salt okunur, denetim kapsamlı)'})),
    h('div', {class: 'field'}, 'Görebileceği denetimler', box.node)), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Kaydet', async () => { await api('users/' + user.id, {method: 'PATCH', body: {access_expires: exp.value || null, external: ext.checked ? 1 : 0, audit_ids: box.value()}}); Modal.close(); toast('Erişim kaydedildi'); done(); })], true);
}
