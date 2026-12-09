'use strict';
/* Yönetim ekranları: Entegrasyonlar (e-posta, Teams, Entra/MFA, ServiceNow, MCP, yapay zekâ) ve Bildirimler;
   yapay zekâ önerisi pencereleri (insan onaylı). app.js ve pages.js yardımcılarını kullanır; satır içi stil yok. */

const INTEGRATION_STATE = {off: ['Tanımlı değil', 'neutral'], configured: ['Tanımlı · kapalı', 'warn'], enabled: ['Etkin', 'good'], env: ['Sunucu kurulumundan', 'purple']};

PAGES.integrations = async function integrationsPage() {
  const d = await api('integrations');
  setPage('Entegrasyonlar', 'Bağlantıları buradan tanımlayın ve sınayın. Sırlar şifreli saklanır, bir daha gösterilmez; her değişiklik denetim izine yazılır.');
  const groups = {};
  for (const it of d.integrations) (groups[it.group] = groups[it.group] || []).push(it);
  const card = it => {
    const [label, cls] = INTEGRATION_STATE[it.state] || [it.state, 'neutral'];
    const test = it.last_test_at ? h('div', {class: 'notice small ' + (it.last_test_ok ? 'good' : 'bad')},
      h('strong', {text: (it.last_test_ok ? 'Son sınama başarılı' : 'Son sınama başarısız') + ' · ' + fmt.datetime(it.last_test_at)}), h('div', {text: it.last_test_message || ''})) : null;
    const extra = [];
    if (it.kind === 'entra') extra.push(h('p', {class: 'small'}, h('strong', {text: 'Giriş modu: '}), it.active_login ? 'Entra ID (MFA zorunlu)' : 'Yerel parola',
      it.active_login ? null : h('span', {class: 'muted', text: ' — Ayarları sınadıktan sonra kurulum işinde giriş modunu Entra olarak seçin (auth_mode=entra). Ortam dosyası yoksa bu tanım kullanılır.'})));
    if (it.kind === 'ai' && !it.sdk) extra.push(h('div', {class: 'notice warn small', text: 'Claude SDK paketi (anthropic) sunucuda kurulu değil; kurulumu onay bekliyor. Bu sürede kural tabanlı öneriler çalışır.'}));
    if (it.env) extra.push(h('div', {class: 'notice small', text: 'Bu bağlantı sunucudaki kurulum dosyasıyla yapılandırılmış; burada yalnızca sınanabilir.'}));
    return h('div', {class: 'panel integration'},
      h('div', {class: 'panel-title'}, h('h3', {text: it.title}), pill(label, cls)),
      h('p', {class: 'small muted', text: it.description}), ...extra, test,
      it.updated_by ? h('div', {class: 'muted small', text: `Son değişiklik: ${it.updated_by} · ${fmt.datetime(it.updated_at)}`}) : null,
      h('div', {class: 'toolbar'},
        !it.env ? btn(it.state === 'off' ? 'Tanımla' : 'Ayarlar', () => integrationForm(it, d), it.state === 'off' ? '' : 'secondary') : null,
        it.state !== 'off' || it.env ? btn('Sına', async () => {
          const r = await api('integrations/test', {method: 'POST', body: {kind: it.kind}});
          Modal.open('Sınama: ' + it.title, h('ul', {class: 'mini'}, r.steps.map(s => h('li', {}, h('strong', {text: s.title}), ' ',
            pill({ok: 'Tamam', fail: 'Hata', info: 'Bilgi'}[s.status] || s.status, {ok: 'good', fail: 'bad'}[s.status] || 'neutral'), h('div', {class: 'small', text: s.detail})))),
          [btn('Kapat', () => { Modal.close(); render(); }, 'secondary')], true);
        }, 'secondary') : null,
        !it.env && it.state !== 'off' ? btn(it.enabled ? 'Kapat' : 'Etkinleştir', async () => {
          await api('integrations/save', {method: 'POST', body: {kind: it.kind, enabled: it.enabled ? 0 : 1}}); toast(it.enabled ? 'Kapatıldı' : 'Etkinleştirildi'); render();
        }, it.enabled ? 'ghost' : '') : null));
  };
  content(
    d.secrets_available ? null : h('div', {class: 'notice warn', text: 'Sır saklama anahtarı yapılandırılmamış (TEDARIK_SECRET_KEY_FILE): ayarlar kaydedilir ama parola, belirteç ve web kancası girilemez. Kurulum betiği anahtarı kendiliğinden üretir.'}),
    ...Object.entries(groups).map(([g, items]) => h('div', {}, h('h3', {class: 'group-title', text: g}), h('div', {class: 'grid two'}, items.map(card)))));
};

function integrationForm(it, d) {
  const form = h('form', {class: 'formgrid', novalidate: true});
  const inputs = {};
  for (const f of it.fields) {
    const id = 'ig_' + f.name; const value = it.settings[f.name] ?? '';
    const control = f.type === 'select' ? h('select', {id}, f.required ? null : h('option', {value: '', text: '—'}), f.options.map(o => h('option', {value: o.value, text: o.label, selected: String(o.value) === String(value)})))
      : h('input', {id, type: f.type === 'number' ? 'number' : f.type === 'email' ? 'email' : f.type === 'url' ? 'url' : 'text', value, placeholder: f.placeholder || '', autocomplete: 'off'});
    inputs[f.name] = control;
    form.append(h('label', {class: 'field', for: id}, h('span', {}, f.label, f.required ? h('span', {class: 'req', text: ' *'}) : null), h('div', {class: 'control'}, control),
      f.help ? h('span', {class: 'muted small', text: f.help}) : null));
  }
  const secrets = {};
  for (const sct of it.secrets) {
    const id = 'is_' + sct.name;
    const input = h('input', {id, type: 'password', autocomplete: 'new-password', placeholder: sct.set ? 'Kayıtlı — değiştirmek için yeni değer yazın' : 'Girilmedi', disabled: !d.secrets_available});
    const clearBox = sct.set ? h('input', {type: 'checkbox'}) : null;
    secrets[sct.name] = {input, clearBox};
    form.append(h('label', {class: 'field wide', for: id}, h('span', {}, sct.label, ' ', sct.set ? pill('Kayıtlı', 'good') : pill('Yok', 'neutral')), h('div', {class: 'control'}, input),
      sct.help ? h('span', {class: 'muted small', text: sct.help}) : null, clearBox ? h('label', {class: 'small'}, clearBox, ' Kayıtlı değeri sil') : null));
  }
  if (it.kind === 'entra' && !it.settings.redirect_uri) form.append(h('p', {class: 'wide muted small', text: `Dönüş adresi boşsa ${d.public_url ? d.public_url + '/auth/entra/callback' : 'uygulama adresinden'} kullanılır. Entra uygulama kaydında "Web" platformuna aynı adresi ekleyin; uygulama rollerini (KS.TDR.Admin, KS.TDR.Auditor …) ve MFA isteyen Koşullu Erişim kimlik doğrulama bağlamını tanımlayın.`}));
  const err = h('div', {class: 'notice bad wide hidden', role: 'alert'}); form.prepend(err);
  Modal.open(it.title, h('div', {}, h('p', {class: 'intro', text: it.description}), form), [
    btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Kaydet', async () => {
      const settings = {}; for (const [k, el] of Object.entries(inputs)) settings[k] = el.value.trim() === '' ? null : (el.type === 'number' ? Number(el.value) : el.value.trim());
      const sec = {}; for (const [k, s] of Object.entries(secrets)) { if (s.clearBox && s.clearBox.checked) sec[k] = null; else if (s.input.value) sec[k] = s.input.value; }
      let saved;
      try { saved = await api('integrations/save', {method: 'POST', body: {kind: it.kind, settings, secrets: sec}}); }
      catch (e) { err.textContent = e.message; err.classList.remove('hidden'); throw e; }
      Modal.close(); render();
      if (saved?.notice) await alertDialog('Yeniden başlatma gerekiyor', saved.notice);
      else toast('Kaydedildi; "Sına" ile bağlantıyı doğrulayın');
    })], true);
}

PAGES.notifications = async function notificationsPage(parts, params) {
  const [cfg, items] = await Promise.all([api('notifications/settings'), api('notifications?limit=200')]);
  const status = params.get('status') || '';
  setPage('Bildirimler', 'E-posta ve Teams bildirim kutusu. İletiler zamanlanmış görevle gönderilir (10 dakikada bir; günlük iş özeti her sabah).', [
    (cfg.counts.failed || 0) ? btn('Gönderilemeyenleri yeniden dene', async () => {
      if (!await confirmDialog('Gönderilemeyen iletileri yeniden dene', `${cfg.counts.failed} ileti yeniden kuyruğa alınıp hemen gönderilmeye çalışılır. Önce hatanın nedenini (Not sütunu) Entegrasyonlar ekranında düzeltin; düzeltilmemiş kanal yeniden hata verir.`, 'Yeniden dene')) return;
      const r = await api('notifications/retry', {method: 'POST', body: {send_now: true}});
      toast(`${r.requeued} ileti yeniden denendi: ${r.sent || 0} gönderildi, ${r.failed || 0} hata, ${r.waiting || 0} bekliyor`); render(); }, 'secondary') : null,
    btn('Şimdi gönder', async () => { const r = await api('notifications/deliver', {method: 'POST', body: {}}); toast(`${r.sent} gönderildi, ${r.failed} hata, ${r.waiting} bekliyor`); render(); })]);
  const c = cfg.counts;
  const rowsTable = items.filter(n => !status || n.status === status);
  const table = rowsTable.length ? h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Zaman', 'Kanal', 'Alıcı', 'Konu', 'Durum', 'Not'].map(t => h('th', {text: t})))),
    h('tbody', {}, rowsTable.map(n => h('tr', {class: 'clickable', onclick: () => openRecord('notifications', n.id)}, h('td', {text: fmt.datetime(n.created_at)}), h('td', {}, display('notifications', 'channel', n.channel)),
      h('td', {text: n.recipient || '—'}), h('td', {class: 'cell-primary', text: n.subject}), h('td', {}, display('notifications', 'status', n.status)),
      h('td', {class: 'small muted', text: n.last_error || (n.attempts > 1 ? n.attempts + ' deneme' : '')})))))) : empty('İleti yok', 'Olaylar oluştukça burada görünür.');
  const draft = cfg.events.map(e => ({...e}));
  const matrix = h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Olay', 'E-posta', 'Teams'].map((t, i) => h('th', {class: i ? 'num' : '', text: t})))),
    h('tbody', {}, draft.map(e => h('tr', {}, h('td', {text: e.label}), ...['email', 'teams'].map(ch => h('td', {class: 'num'}, h('input', {type: 'checkbox', checked: e[ch], 'aria-label': `${e.label} — ${ch}`,
      onchange: ev => { e[ch] = ev.target.checked; }}))))))));
  content(
    !cfg.channels.email && !cfg.channels.teams ? h('div', {class: 'notice warn'}, 'E-posta ve Teams kapalı: olaylar gönderilmez, kutuya "Atlandı — kanal kapalı" olarak yazılır. ', h('a', {href: '#/integrations', text: 'Entegrasyonlar →'})) : null,
    statStrip([['Kuyrukta', fmt.num(c.queued || 0, 0), c.queued ? 'warn' : ''], ['Gönderildi', fmt.num(c.sent || 0, 0), 'good'], ['Gönderilemedi', fmt.num(c.failed || 0, 0), c.failed ? 'bad' : ''],
      ['Atlandı', fmt.num(c.skipped || 0, 0)], ['E-posta', cfg.channels.email ? 'Açık' : 'Kapalı'], ['Teams', cfg.channels.teams ? 'Açık' : 'Kapalı']]),
    h('div', {class: 'grid two'},
      panel('Bildirim kutusu', h('div', {}, h('div', {class: 'filters'}, h('select', {class: 'compact', 'aria-label': 'Durum', onchange: e => Router.go('notifications' + (e.target.value ? '?status=' + e.target.value : ''))},
        h('option', {value: '', text: 'Tüm durumlar'}), ['queued', 'sent', 'failed', 'skipped'].map(v => h('option', {value: v, text: META.option('notifications', 'status', v), selected: v === status})))), table)),
      panel('Hangi olay hangi kanala', h('div', {}, h('p', {class: 'muted small', text: 'Kişiye özel olaylar e-postayla kişiye, Teams işaretli olaylar kanala kart olarak gider. Günlük iş özeti açık işi olan herkese bir kez gönderilir.'}), matrix,
        h('div', {class: 'toolbar'}, btn('Kaydet', async () => { await api('notifications/settings', {method: 'POST', body: {events: draft}}); toast('Bildirim ayarları kaydedildi'); }))))));
};

// ------------------------------------------------------------------ yapay zekâ önerileri (insan onaylı)
function aiNotice(out) {
  return out.ai ? h('div', {class: 'notice small', text: 'Model önerisi (Claude). Uygulamadan önce gözden geçirin; uygulanan değişiklik denetim izine sizin adınızla yazılır.'})
    : h('div', {class: 'muted small', text: 'Kural tabanlı değerlendirme. ' + (out.ai_note || '')});
}
async function riskQuality(risk, done) {
  const out = await api('ai/risk-quality', {method: 'POST', body: {risk_id: risk.id}});
  const r = out.rules; const ai = out.ai;
  const apply = ai && canWrite('supplier_risks') ? btn('Model önerisini uygula', async () => {
    await api('supplier_risks/' + risk.id, {method: 'PATCH', body: {cause: ai.cause, risk_event: ai.risk_event, consequence: ai.consequence}});
    Modal.close(); toast('Risk ifadesi güncellendi'); done && done();
  }) : null;
  Modal.open('Risk ifadesi kalite denetimi', h('div', {},
    statStrip([['Kural puanı', String(r.score), r.score >= 80 ? 'good' : r.score >= 60 ? 'warn' : 'bad'], ai ? ['Model puanı', String(ai.score), ai.score >= 80 ? 'good' : ai.score >= 60 ? 'warn' : 'bad'] : null]),
    section('Eksikler', h('ul', {class: 'plain'}, (ai ? ai.issues : r.issues).map(i => h('li', {text: '• ' + i})))),
    ai ? section('Önerilen ifade', kv([['Neden', ai.cause], ['Risk olayı', ai.risk_event], ['İş etkisi', ai.consequence]])) : section('Kalıp', h('p', {class: 'small', text: r.template})),
    aiNotice(out)), [btn('Kapat', () => Modal.close(), 'secondary'), apply], true);
}
async function evidenceSuggestions(evidence, done) {
  const out = await api('ai/evidence-controls', {method: 'POST', body: {evidence_id: evidence.id}});
  const items = out.ai || out.rules;
  const link = async k => {
    const ctx = await api(`evidence/${evidence.id}/context`);
    const ids = [...new Set([...(ctx.controls || []).map(x => x.id), k.control_id])];
    await api(`evidence/${evidence.id}/links`, {method: 'POST', body: {controls: ids}}); toast(`${k.code} kontrolüne bağlandı`); Modal.close(); done && done();
  };
  Modal.open('Kanıt için kontrol önerisi', h('div', {},
    items.length ? h('ul', {class: 'mini'}, items.map(k => h('li', {}, h('strong', {text: `${k.code} · ${k.name}`}), h('span', {class: 'cell-sub', text: k.reason || ('Benzerlik ' + Math.round((k.score || 0) * 100) + '%')}),
      canWrite('evidence') ? btn('Bağla', () => link(k), 'ghost small') : null))) : h('div', {class: 'muted small', text: 'Uygun kontrol bulunamadı.'}),
    aiNotice(out)), [btn('Kapat', () => Modal.close(), 'secondary')], true);
}

// ------------------------------------------------------------------ yol haritası (K-028)
function rmBar(v) {   // yol haritası ilerlemesi: tamamlananlar yeşil, süren mavi (kırmızı uyarı rengi kullanılmaz)
  const x = Math.max(0, Math.min(100, v || 0));
  return s('svg', {class: 'chart', viewBox: '0 0 100 4', preserveAspectRatio: 'none', role: 'img', 'aria-label': '%' + Math.round(x)},
    s('rect', {x: 0, y: 0, width: 100, height: 4, rx: 2, fill: '#eceef1'}), s('rect', {x: 0, y: 0, width: x, height: 4, rx: 2, fill: x >= 100 ? '#0f8a5f' : '#2b5fd9'}));
}
const RM_STATUS = {planned: ['Planlandı', 'neutral'], in_progress: ['Yapılıyor', 'purple'], blocked: ['Bilgi bekleniyor', 'warn'], done: ['Tamamlandı', 'good'], deferred: ['Ertelendi', 'neutral']};
PAGES.roadmap = async function roadmapPage(parts, params) {
  const d = await api('roadmap');
  const current = params.get('m') || d.modules[0].key;
  setPage('Yol Haritası', 'Modül ve faz bazında planlanan, yapılmakta olan ve tamamlanan özellikler. Sürümle gelen maddeler her güncellemede yenilenir; "Bilgi bekleniyor" maddeleri kurumdan bilgi veya onay gelince ilerler.', [
    d.can_edit ? btn('+ Kurum maddesi', () => recordForm('roadmap_items', null, {defaults: {module: current}, only: ['module', 'phase', 'title', 'description', 'status', 'target', 'needs', 'note'], onsaved: () => render()})) : null]);
  const mods = h('div', {class: 'rm-mods'}, d.modules.map(m => h('button', {type: 'button', class: 'rm-mod' + (m.key === current ? ' on' : ''), 'aria-pressed': String(m.key === current), onclick: () => Router.go('roadmap?m=' + m.key)},
    h('strong', {text: m.label}), h('span', {class: 'small muted', text: `${m.done}/${m.total} tamamlandı`}), rmBar(m.total ? 100 * m.done / m.total : 0))));
  // Kurumdan beklenenler: tüm modüller için tek, açılır kapanır özet (seçili modülün maddeleri fazların içinde de görünür)
  const needs = d.needs.length ? h('details', {class: 'panel rm-needbox'}, h('summary', {}, h('strong', {text: `Kurumdan beklenenler (${d.needs.length})`}),
    h('span', {class: 'muted small', text: ' · bu bilgiler gelince ilgili madde ilerler'})),
    h('div', {class: 'tablewrap plain'}, h('table', {}, h('thead', {}, h('tr', {}, ['Madde', 'Modül', 'Beklenen'].map(x => h('th', {text: x})))),
      h('tbody', {}, d.needs.map(n => h('tr', {class: 'link', onclick: () => Router.go('roadmap?m=' + n.module)}, h('td', {}, h('strong', {text: n.title})),
        h('td', {class: 'small', text: `${META.option('roadmap_items', 'module', n.module)} · Faz ${n.phase}`}), h('td', {class: 'small', text: n.needs}))))))) : null;
  const edit = it => {
    if (!d.can_edit) return null;
    const only = it.source === 'release' ? ['target', 'note'] : ['module', 'phase', 'title', 'description', 'status', 'target', 'needs', 'note'];
    return () => recordForm('roadmap_items', it, {only, title: it.source === 'release' ? 'Hedef ve kurum notu: ' + it.title : 'Düzenle: ' + it.title, onsaved: () => render()});
  };
  const phases = d.phases.filter(p => p.module === current);
  const phaseCard = p => {
    const [label, cls] = RM_STATUS[p.status] || [p.status, 'neutral'];
    return h('section', {class: 'rm-phase ' + p.status},
      h('div', {class: 'rm-head'}, h('div', {}, h('div', {class: 'rm-num', text: `Faz ${p.phase}`}), h('h3', {text: p.title})),
        h('div', {class: 'chips'}, pill(label, cls), p.total ? h('span', {class: 'small muted', text: `${p.done}/${p.total}`}) : null)),
      p.goal ? h('p', {class: 'small muted', text: p.goal}) : null,
      p.total ? rmBar(100 * p.done / p.total) : null,
      h('ul', {class: 'rm-items'}, p.items.map(it => {
        const open = edit(it);
        const li = h('li', {class: 'rm-item' + (open ? ' clickable' : ''), tabindex: open ? '0' : null, title: open ? (it.source === 'release' ? 'Hedef dönem ve kurum notu ekleyin' : 'Düzenle') : null},
          h('span', {class: 'rm-mark ' + it.status, 'aria-hidden': 'true', text: it.status === 'done' ? '✓' : ''}),
          h('div', {}, h('div', {class: 'chips'}, h('strong', {text: it.title}), it.status !== 'done' && it.status !== 'planned' ? pill(RM_STATUS[it.status][0], RM_STATUS[it.status][1]) : null,
            it.source === 'custom' ? pill('Kurum maddesi', 'neutral') : null, it.decision ? h('span', {class: 'chip', text: it.decision}) : null,
            it.target ? h('span', {class: 'chip', text: 'Hedef: ' + it.target}) : null, it.completed_on ? h('span', {class: 'small muted', text: fmt.date(it.completed_on)}) : null),
          it.description ? h('div', {class: 'small muted', text: it.description}) : null,
          it.needs && it.status !== 'done' ? h('div', {class: 'rm-need', text: 'Kurumdan beklenen: ' + it.needs}) : null,
          it.note ? h('div', {class: 'small', text: 'Kurum notu: ' + it.note}) : null));
        if (open) { li.addEventListener('click', open); li.addEventListener('keydown', e => { if (e.key === 'Enter') open(); }); }
        return li;
      })));
  };
  content(mods, needs, h('div', {class: 'rm-phases'}, phases.length ? phases.map(phaseCard) : empty('Bu modülde madde yok', '')));
};

// ------------------------------------------------------------------ rol ve yetki matrisi (K-035)
const RM_CELL = {full: ['Yazar', 'rx-full'], unit: ['Birimine yazar', 'rx-unit'], append: ['Ekler', 'rx-append'], none: ['Okur', 'rx-read']};
const RM_PATH = {form: ['Kayıt formu', 'neutral'], workflow: ['İş akışı', 'purple'], immutable: ['Değiştirilemez', 'warn'], system: ['Sistem kaydı', 'neutral']};
const RM_MCP = {r: 'Okur', rw: 'Okur, yazar'};
PAGES.roles = async function rolesPage(parts, params) {
  const d = await api('roles/matrix');
  const roleCodes = d.roles.map(r => r.code);
  const state = {module: params.get('m') || '', q: '', role: params.get('rol') || '', writable: false};
  setPage('Rol ve Yetki Matrisi', 'Kodda tanımlı yetkilerden hesaplanır; her sürümde gerçeği gösterir. Matris yetki vermez: erişimi değiştirmek için kullanıcının rolünü veya birimini değiştirin.', [
    btn('CSV indir', () => download('roles/matrix?format=csv', 'rol-yetki-matrisi.csv'), 'secondary'), META.can('admin') ? btn('Kullanıcılar', () => Router.go('users'), 'ghost') : null],
  META.can('admin') ? [['Kullanıcılar', 'users']] : []);
  const roleCard = r => h('button', {type: 'button', class: 'rx-role' + (state.role === r.code ? ' on' : ''), 'aria-pressed': String(state.role === r.code), onclick: () => { state.role = state.role === r.code ? '' : r.code; draw(); }},
    h('div', {class: 'chips'}, h('strong', {text: r.label}), h('span', {class: 'chip', text: `Seviye ${r.level}`})),
    h('p', {class: 'small muted', text: r.description}),
    h('div', {class: 'rx-stats'}, h('span', {}, h('b', {text: fmt.num(r.users)}), ' kullanıcı', r.external ? ` (${r.external} dış denetçi)` : ''),
      h('span', {}, h('b', {text: fmt.num(r.writable)}), ` / ${d.resources.length} kaynakta yazar`)),
    r.entra_role ? h('span', {class: 'cell-sub', text: 'Entra uygulama rolü: ' + r.entra_role}) : null);
  const cards = h('div', {class: 'rx-roles'});
  const legend = h('div', {class: 'rx-legend small'}, Object.values(RM_CELL).map(([label, cls]) => h('span', {}, h('span', {class: 'rx-cell ' + cls, text: label}))),
    h('span', {}, h('span', {class: 'rx-cell rx-none', text: '—'}), ' erişemez'), h('span', {class: 'muted', text: '"Birimine yazar": yalnızca atandığı birimin kaydı. "Ekler": kayıt eklenir, sonra değiştirilemez.'}));
  const moduleSel = h('select', {id: 'rxModule', 'aria-label': 'Modül'}, h('option', {value: '', text: 'Tüm modüller'}), d.modules.map(m => h('option', {value: m.code, text: m.label, selected: m.code === state.module})));
  const search = h('input', {id: 'rxSearch', type: 'search', placeholder: 'Kaynak ara (ör. bulgu, sözleşme, KVKK)', 'aria-label': 'Kaynak ara'});
  const onlyWrite = h('input', {type: 'checkbox', id: 'rxWrite'});
  moduleSel.addEventListener('change', () => { state.module = moduleSel.value; draw(); });
  search.addEventListener('input', () => { state.q = search.value.trim().toLocaleLowerCase(TR); draw(); });
  onlyWrite.addEventListener('change', () => { state.writable = onlyWrite.checked; draw(); });
  const tools = h('div', {class: 'toolbar rx-tools'}, moduleSel, search, h('label', {class: 'toggle', for: 'rxWrite'}, onlyWrite, 'Yalnızca seçili rolün yazdıkları'));
  const tableBox = h('div');
  const cell = c => !c.read ? h('span', {class: 'rx-cell rx-none', title: 'Erişemez', text: '—'}) : h('span', {class: 'rx-cell ' + RM_CELL[c.write][1], text: RM_CELL[c.write][0]});
  const draw = () => {
    fillEl(cards, ...d.roles.map(roleCard));
    const rowsShown = d.resources.filter(r => (!state.module || r.module === state.module) &&
      (!state.q || r.label.toLocaleLowerCase(TR).includes(state.q) || r.name.includes(state.q)) &&
      (!state.writable || !state.role || r.roles[state.role].write !== 'none'));
    const body = h('tbody');
    let current = null;
    for (const r of rowsShown) {
      if (r.module !== current) { current = r.module; body.append(h('tr', {class: 'rx-group'}, h('th', {colspan: String(roleCodes.length + 3), text: r.module_label}))); }
      const how = r.role_list ? 'Yalnızca listelenen roller' : (d.levels[r.level] || '');
      body.append(h('tr', {class: state.role && r.roles[state.role].write !== 'none' ? 'rx-hit' : ''},
        h('td', {class: 'cell-primary'}, r.label, h('span', {class: 'cell-sub', text: [how, r.unit_scoped ? 'birim kapsamlı' : '', r.restricted_read ? 'kısıtlı okuma' : '', r.policy_guarded ? 'ikinci hat: Denetçinin yazması politikaya bağlı (roles.auditor_second_line)' : ''].filter(Boolean).join(' · ')})),
        h('td', {}, pill(...RM_PATH[r.path])),
        roleCodes.map(code => h('td', {class: 'rx-td' + (state.role === code ? ' rx-col' : '')}, cell(r.roles[code]))),
        h('td', {class: 'small', text: r.machine_note || RM_MCP[r.machine] || '—'})));
    }
    fillEl(tableBox, rowsShown.length ? h('div', {class: 'tablewrap'}, h('table', {class: 'rx-table'},
      h('thead', {}, h('tr', {}, h('th', {text: 'Kaynak'}), h('th', {text: 'Yazma yolu'}), d.roles.map(r => h('th', {class: state.role === r.code ? 'rx-col' : '', text: r.label})), h('th', {text: 'MCP anahtarı'}))), body)) :
      empty('Eşleşen kaynak yok', 'Filtreyi değiştirin.'));
  };
  const usersTab = () => {
    const by = {}; for (const u of d.users) (by[u.role || ''] = by[u.role || ''] || []).push(u);
    return h('div', {class: 'grid two'}, d.roles.map(r => panel(r.label, (by[r.code] || []).length ? h('ul', {class: 'mini'}, by[r.code].map(u => h('li', {},
      h('strong', {text: u.display_name}), h('span', {class: 'cell-sub', text: [u.username, u.external ? 'dış denetçi' : '', u.units ? `${u.units} birim` : ''].filter(Boolean).join(' · ')})))) :
      h('div', {class: 'muted small', text: 'Bu rolde kullanıcı yok.'}), null, `${(by[r.code] || []).length} kullanıcı`)),
    d.unassigned ? panel('Rolü atanmamış', h('ul', {class: 'mini'}, (by[''] || []).concat(...Object.entries(by).filter(([k]) => k && !roleCodes.includes(k)).map(([, v]) => v)).map(u => h('li', {}, h('strong', {text: u.display_name}), h('span', {class: 'cell-sub', text: u.username})))),
      null, 'oturum açamaz') : null);
  };
  draw();
  content(cards, tabs([
    {key: 'matrix', label: 'Kaynak matrisi', count: d.resources.length, render: () => h('div', {class: 'panel'}, tools, legend, tableBox)},
    {key: 'sod', label: 'Görevler ayrılığı', count: d.segregation.length, render: () => panel('Kodda zorunlu dört göz ve görev ayrılığı kuralları',
      h('div', {class: 'tablewrap plain'}, h('table', {}, h('thead', {}, h('tr', {}, ['Modül', 'Kural', 'Dayanak'].map(x => h('th', {text: x})))),
        h('tbody', {}, d.segregation.map(s => h('tr', {}, h('td', {class: 'small', text: s.module_label}), h('td', {text: s.rule}), h('td', {class: 'small muted', text: s.basis})))))))},
    {key: 'special', label: 'Özel kimlikler', count: d.special.length, render: () => h('div', {class: 'grid three'}, d.special.map(s => panel(s.identity, h('p', {class: 'small', text: s.text}))))},
    {key: 'users', label: 'Rollere göre kullanıcılar', count: d.users.length, render: usersTab}]));
};

// ------------------------------------------------------------------ platform erişim gözden geçirmesi (K-042)
// Bu platformun kendi kullanıcıları: rol, birim, dış denetçi süresi, son giriş. Diğer sistemler Uyum → Erişim Gözden Geçirmeleri'nde.
const PA_DECISION = {pending: ['Karar bekliyor', 'neutral'], keep: ['Uygun', 'good'], modify: ['Değiştirilsin', 'warn'], disable: ['Devre dışı bırakılsın', 'bad']};
const PA_STATE = {ok: ['Güncel', 'good'], due: ['Zamanı geldi', 'warn'], overdue: ['Gecikti', 'bad'], pending: ['Sürüyor', 'neutral']};
const PA_FLAG_TONE = {expired_active: 'bad', no_role: 'bad', dormant: 'warn', never_logged_in: 'warn', temp_password: 'warn', unit_user_no_unit: 'warn', expiring: 'warn', privileged: 'purple', external: 'purple'};
const paFlags = (flags, labels) => flags.length ? h('div', {class: 'chips'}, flags.map(f => pill(labels[f] || f, PA_FLAG_TONE[f] || 'neutral'))) : h('span', {class: 'muted small', text: '—'});
const paLogin = v => v ? fmt.date(v) : h('span', {class: 'muted', text: 'Hiç'});
const PA_FACTOR_TONE = {totp: 'good', none: 'neutral', entra: 'purple'};      // K-073: girişteki ikinci etken
const paFactor = (code, labels) => code ? pill(labels[code] || code, PA_FACTOR_TONE[code] || 'neutral') : h('span', {class: 'muted small', text: '—'});
DETAILS.platform_access_reviews = id => Router.go('platform-access/' + id);
PAGES['platform-access'] = async function platformAccessPage(parts) {
  if (parts[1]) return platformReviewPage(Number(parts[1]));
  const d = await api('platform-access');
  const admin = S.me.role === 'ADMIN'; const labels = Object.fromEntries(d.flags.map(f => [f.code, f.label]));
  setPage('Platform Erişim Gözden Geçirmesi', 'Bu platformun kullanıcılarının rol, birim ve süre yetkilerinin dönemsel gözden geçirilmesi. Diğer sistemlerin (ERP, AD…) erişimleri Uyum → Erişim Gözden Geçirmeleri ekranındadır.', [
    admin ? btn('+ Gözden geçirme başlat', () => platformReviewForm(d)) : null,
    btn('Güncel erişim listesi (CSV)', () => download('platform-access?format=csv', 'platform-erisimleri.csv'), 'secondary'),
    admin ? btn('Kullanıcılar', () => Router.go('users'), 'ghost') : null]);
  const cadenceCard = key => {
    const c = d.cadence[key]; const [text, tone] = PA_STATE[c.state];
    return h('div', {class: 'panel pa-cadence ' + c.state}, h('div', {class: 'panel-title'}, h('h3', {}, c.label), pill(text, tone)),
      kv([['Sıklık', `${c.months} ayda bir`], ['Son tamamlanan', c.last ? h('a', {href: '#/platform-access/' + c.last.id, text: `${c.last.code} · ${fmt.date(c.last.completed_on)}`}) : h('span', {class: 'muted', text: 'Henüz yok'})],
        ['Sonraki', c.pending ? h('a', {href: '#/platform-access/' + c.pending.id, text: `${c.pending.code} sürüyor · son tarih ${fmt.date(c.pending.due_date)}`}) : fmt.date(c.next_due)]]),
      admin && ['due', 'overdue'].includes(c.state) ? h('div', {class: 'pa-cta'}, btn('Şimdi başlat', () => platformReviewForm(d, key), 'secondary small')) : null);
  };
  const state = {flag: '', q: ''};
  const tableBox = h('div');
  const search = h('input', {type: 'search', class: 'searchbar', placeholder: 'Kullanıcı ara', 'aria-label': 'Kullanıcı ara'});
  search.addEventListener('input', () => { state.q = search.value.trim().toLocaleLowerCase(TR); draw(); });
  const strip = h('div', {class: 'stat-strip'});
  const draw = () => {
    const stat = (code, label, value, cls) => h('button', {type: 'button', class: 'stat ' + (value ? cls : '') + (state.flag === code ? ' on' : ''), 'aria-pressed': String(state.flag === code),
      onclick: () => { state.flag = state.flag === code ? '' : code; draw(); }}, h('span', {class: 'stat-value', text: fmt.num(value)}), h('span', {class: 'stat-label', text: label}));
    fillEl(strip, stat('', 'Etkin hesap', d.users.length, ''), d.flags.filter(f => d.counts[f.code] || ['dormant', 'expired_active', 'privileged'].includes(f.code))
      .map(f => stat(f.code, f.label, d.counts[f.code], ['expired_active', 'no_role'].includes(f.code) ? 'bad' : ['privileged', 'external'].includes(f.code) ? '' : 'warn')));
    const shown = d.users.filter(u => (!state.flag || u.flags.includes(state.flag)) && (!state.q || (u.display_name + ' ' + u.username).toLocaleLowerCase(TR).includes(state.q)));
    fillEl(tableBox, shown.length ? h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Kullanıcı', 'Rol', 'Birimler', 'Erişim sonu', 'Son giriş', 'İkinci etken', 'İşaretler'].map(t => h('th', {text: t})))),
      h('tbody', {}, shown.map(u => h('tr', {class: u.risk >= 4 ? 'pa-risky' : ''},
        h('td', {class: 'cell-primary'}, u.display_name, h('span', {class: 'cell-sub', text: (u.account_kind === 'entra' ? 'Kurumsal · ' : '') + u.username})),
        h('td', {}, u.role_label || h('span', {class: 'muted', text: 'Rol yok'})), h('td', {class: 'small', text: u.units.join(', ') || '—'}),
        h('td', {}, u.expires_on ? h('span', {class: u.flags.includes('expired_active') ? 'late' : '', text: fmt.date(u.expires_on)}) : h('span', {class: 'muted', text: 'Süresiz'})),
        h('td', {class: u.flags.includes('dormant') ? 'late' : ''}, paLogin(u.last_login_at)), h('td', {}, paFactor(u.second_factor, d.second_factors)),
        h('td', {}, paFlags(u.flags, labels))))))) : empty('Eşleşen hesap yok', 'Filtreyi değiştirin.'));
  };
  draw();
  const reviewsTab = () => d.reviews.length ? h('div', {class: 'panel'}, h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Kod', 'Başlık', 'Kapsam', 'Gözden geçiren', 'Son tarih', 'İlerleme', 'Durum'].map(t => h('th', {text: t})))),
    h('tbody', {}, d.reviews.map(r => { const done = r.total ? Math.round((r.total - r.pending) / r.total * 100) : 0;
      return h('tr', {class: 'clickable', tabindex: '0', onclick: () => Router.go('platform-access/' + r.id)},
        h('td', {class: 'cell-primary', text: r.code}), h('td', {text: r.title}), h('td', {class: 'small', text: META.option('platform_access_reviews', 'scope', r.scope)}),
        h('td', {text: personName(r.reviewer)}), h('td', {class: r.status === 'open' && r.due_date < ymd() ? 'late' : '', text: fmt.date(r.due_date)}),
        h('td', {}, r.total ? h('div', {class: 'pa-progress'}, progressBar(done, done >= 100 ? '#0f8a5f' : '#64748b'), h('span', {class: 'cell-sub', text: `${r.total - r.pending}/${r.total} karar` + (r.unapplied ? ` · ${r.unapplied} uygulanacak` : '')})) : h('span', {class: 'muted small', text: 'Başlatılmadı'})),
        h('td', {}, display('platform_access_reviews', 'status', r.status))); }))))) :
    empty('Henüz gözden geçirme yok', 'İlk gözden geçirmeyi başlatın; o anki erişimler kaydedilir ve gözden geçirene atanır.', admin ? btn('+ Gözden geçirme başlat', () => platformReviewForm(d)) : null);
  const howTab = () => h('div', {class: 'grid three'},
    panel('1. Başlat', h('p', {class: 'small', text: 'Yönetici kapsamı (tüm hesaplar, ayrıcalıklı hesaplar veya dış denetçi ve süreli hesaplar), gözden geçireni ve son tarihi seçer. Başlatınca o anki rol, birim, süre ve son giriş bilgileri kaydedilir.'})),
    panel('2. Karar ver', h('p', {class: 'small', text: 'Gözden geçiren (Yönetici veya Denetçi; gözden geçirmeyi oluşturan ve başlatandan farklı kişi) her hesap için "uygun", "değiştirilsin" veya "devre dışı bırakılsın" der. Kendi hesabına karar veremez; risk işaretli hesaplar tek tek karar ister. Yönetici gözden geçiren yerine yalnızca gerekçeyle karar verir; karar "vekâleten" işaretlenir.'})),
    panel('3. Uygula ve kanıtla', h('p', {class: 'small', text: 'Yönetici kararları uygular: devre dışı hesap hemen kapanır, değişiklik Kullanıcılar ekranında yapılır. "Değiştirilsin" kararını veren kişi uygulayamaz (platform_access.apply_separation). Tamamlanınca sonuç dosyası kanıt olarak seçilen kontrole bağlanır.'})));
  content(h('div', {class: 'grid two'}, cadenceCard('all'), cadenceCard('privileged')), strip,
    tabs([{key: 'users', label: 'Güncel erişimler', count: d.users.length, render: () => h('div', {class: 'panel'}, h('div', {class: 'toolbar'}, search,
      h('span', {class: 'muted small', text: `"Uzun süredir giriş yok": ${d.dormant_days} gün (Politika Parametreleri → platform_access.dormant_days)`})), tableBox)},
    {key: 'reviews', label: 'Gözden geçirmeler', count: d.reviews.length, render: reviewsTab},
    {key: 'how', label: 'Nasıl çalışır', render: howTab}], d.reviews.some(r => r.status === 'open') ? 'reviews' : 'users'));
};
async function platformReviewForm(d, scope = 'all') {
  await Promise.all([ensurePeople(), S.meta.modules.includes('grc') ? list('controls').catch(() => []) : null]);
  const period = (() => { const t = new Date(); return `${t.getFullYear()} ${t.getMonth() < 6 ? '1' : '2'}. yarı`; })();
  const title = h('input', {id: 'paTitle', value: `Platform erişimleri — ${period}`});
  const scopeSel = h('select', {id: 'paScope'}, Object.entries(d.scopes).map(([k, v]) => h('option', {value: k, text: v, selected: k === scope})));
  const reviewer = h('input', {id: 'paReviewer', list: 'peopleList', autocomplete: 'off', placeholder: 'kullanıcı adı'});
  const due = h('input', {id: 'paDue', type: 'date', value: ymd(14)});
  const control = h('select', {id: 'paControl'}, h('option', {value: '', text: '— Yok —'}), (S.cache.controls || []).map(k => h('option', {value: k.id, text: titleOf(k), selected: /erişim|yetki/i.test(k.name) && /platform|uygulama|gözden/i.test(k.name)})));
  const notes = h('textarea', {id: 'paNotes', placeholder: 'Gözden geçirene yönerge (ör. ayrılan personel listesiyle karşılaştırın)'});
  const count = h('div', {class: 'notice wide'});
  const preview = () => { const n = d.users.filter(u => scopeSel.value === 'privileged' ? ['ADMIN', 'SUPPLIER_MANAGER'].includes(u.role) : scopeSel.value === 'external' ? (u.external || u.expires_on) : true).length;
    count.textContent = `Bu kapsamda ${n} etkin hesap var. Başlatınca o anki erişimleri kaydedilir; gözden geçirene bildirim gider.`; };
  scopeSel.addEventListener('change', preview); preview();
  const form = h('div', {class: 'formgrid'},
    h('label', {class: 'field wide', for: 'paTitle'}, 'Başlık', h('div', {class: 'control'}, title)),
    h('label', {class: 'field', for: 'paScope'}, 'Kapsam', h('div', {class: 'control'}, scopeSel)),
    h('label', {class: 'field', for: 'paReviewer'}, h('span', {}, 'Gözden geçiren', h('span', {class: 'req', text: ' *'})), h('div', {class: 'control'}, reviewer), h('span', {class: 'hint', text: 'Yönetici veya Denetçi rolünde, sizden farklı bir iç kullanıcı; kendi hesabına karar veremez.'})),
    h('label', {class: 'field', for: 'paDue'}, 'Son tarih', h('div', {class: 'control'}, due)),
    S.meta.modules.includes('grc') ? h('label', {class: 'field', for: 'paControl'}, 'Kanıtın bağlanacağı kontrol', h('div', {class: 'control'}, control)) : null,
    h('label', {class: 'field wide', for: 'paNotes'}, 'Yönerge', h('div', {class: 'control'}, notes)), count);
  Modal.open('Platform erişim gözden geçirmesi', form, [btn('Vazgeç', () => Modal.close(), 'secondary'),
    btn('Taslak oluştur', () => create(false), 'secondary'), btn('Oluştur ve başlat', () => create(true))]);
  async function create(start) {
    const body = {title: title.value.trim(), scope: scopeSel.value, reviewer: reviewer.value.trim(), due_date: due.value, instructions: notes.value.trim() || null};
    if (control.value) body.control_id = Number(control.value);
    const r = await api('platform_access_reviews', {method: 'POST', body});
    if (start) await api(`platform_access_reviews/${r.id}/launch`, {method: 'POST', body: {}});
    Modal.close(); toast(start ? 'Gözden geçirme başladı; gözden geçirene bildirildi' : 'Taslak oluşturuldu'); Router.go('platform-access/' + r.id);
  }
}
async function platformReviewPage(id, keepFilter = null) {
  const k = await api(`platform_access_reviews/${id}/context`);
  const admin = S.me.role === 'ADMIN'; const me = S.me.username; const decider = k.status === 'open' && (k.reviewer === me || admin);
  const behalf = decider && k.reviewer !== me;     // Yönetici atanan gözden geçiren yerine karar veriyor (gerekçe ister)
  const reload = () => platformReviewPage(id, current);      // seçili süzgeç yenilemede korunur
  const post = (path, body) => api(path, {method: 'POST', body}).then(out => { if (out && out.bulk) toast(`${out.bulk.kept} hesap uygun olarak işaretlendi` + (out.bulk.skipped ? `; ${out.bulk.skipped} işaretli hesap tek tek karar bekliyor` : '')); reload(); });
  const total = k.items.length; const decided = total - (k.counts.pending || 0);
  const cleanPending = k.items.filter(i => i.decision === 'pending' && i.username !== me && !i.flags.some(f => !['privileged', 'external'].includes(f)));
  setPage(`${k.code} · ${k.title}`, `${k.scope_label} · gözden geçiren ${k.reviewer} · son tarih ${fmt.date(k.due_date)}`, [
    k.status === 'draft' && admin && k.reviewer !== me ? btn(`Başlat (${k.preview} hesap)`, () => post(`platform_access_reviews/${id}/launch`, {})) : null,
    decider && cleanPending.length ? btn(`İşaretsiz ${cleanPending.length} hesabı uygun say`, async () => {
      if (behalf) return transition('Toplu karar (vekâleten)', `${cleanPending.length} hesap risk işareti taşımıyor. Atanan gözden geçiren ${k.reviewer}; onun yerine karar veriyorsunuz. Kararlar "vekâleten" işaretlenir.`, 'Gerekçe', 'Uygun say',
        reason => post(`platform_access_reviews/${id}/keep`, {item_ids: cleanPending.map(i => i.id), reason}));
      if (await confirmDialog('Toplu karar', `${cleanPending.length} hesap risk işareti taşımıyor. Listeyi gördünüz mü? Hepsi "uygun" olarak işaretlenecek; işaretli hesaplar tek tek karar bekler.`, 'Uygun say')) post(`platform_access_reviews/${id}/keep`, {item_ids: cleanPending.map(i => i.id)});
    }, 'secondary') : null,
    decider && total && !k.counts.pending ? btn('Tamamla ve kanıt üret', () => post(`platform_access_reviews/${id}/complete`, {})) : null,
    k.status !== 'draft' ? btn('CSV', () => download(`platform_access_reviews/${id}/export`, k.code + '.csv'), 'ghost') : null],
  [['Platform Erişim Gözden Geçirmesi', 'platform-access']]);
  if (k.status === 'draft') {
    content(h('div', {class: 'panel'}, h('div', {class: 'notice', text: `Taslak. Başlatıldığında kapsamdaki ${k.preview} etkin hesabın o anki rol, birim, süre ve son giriş bilgileri kaydedilir ve ${k.reviewer} kullanıcısına bildirim gider.` + (k.reviewer === me ? ' Gözden geçiren sizsiniz: başka bir Yönetici başlatır.' : '')}),
      h('br'), kv([['Kapsam', k.scope_label], ['Gözden geçiren', k.reviewer], ['Son tarih', fmt.date(k.due_date)], ['Kontrol', k.control ? `${k.control.code} · ${k.control.name}` : null], ['Yönerge', k.instructions]])));
    return;
  }
  const filters = {pending: 'Karar bekleyen', flagged: 'İşaretli', apply: 'Uygulanacak', all: 'Tümü'};
  const tableBox = h('div'); const chipBox = h('div', {class: 'chips'});
  const decide = (item, decision) => {
    const proxy = behalf ? ` Atanan gözden geçiren ${k.reviewer}; onun yerine karar veriyorsunuz, karar "vekâleten" işaretlenir.` : '';
    if (decision === 'keep' && !behalf) return post(`platform_access_items/${item.id}/decide`, {decision});
    transition(`${PA_DECISION[decision][0]}: ${item.display_name}`, (decision === 'disable' ? 'Hesap Yönetici uygulayınca kapanır ve açık oturumları düşer.' : decision === 'modify' ? 'Ne değişmeli? (ör. rol Görüntüleyici olsun, Satın Alma birimi kaldırılsın)' : 'Hesabın erişimi uygun bulunuyor.') + proxy,
      behalf ? 'Gerekçe ve açıklama' : 'Açıklama', PA_DECISION[decision][0], comment => post(`platform_access_items/${item.id}/decide`, {decision, comment}));
  };
  const applyItem = async item => {
    if (item.decision === 'disable') {
      if (await confirmDialog('Hesabı devre dışı bırak: ' + item.username, 'Hesap hemen kapanır ve açık oturumları sonlanır. Bu işlem denetim izine yazılır.', 'Devre dışı bırak', 'danger')) post(`platform_access_items/${item.id}/apply`, {});
      return;
    }
    const users = await api('users'); await list('org_units'); const user = users.find(u => u.id === item.user_id);
    if (user && typeof userForm === 'function') userForm(user, () => markModified(item));
  };
  // PLT-AN-12: sunucu hesabın güncel rol, birim, dış denetçi ve süre bilgisini gözden geçirme başındaki görüntüyle
  // karşılaştırır; fark yoksa işaret yalnızca "platform dışında yapıldı" seçilerek (doğrulanmamış) kaydedilir.
  const markModified = item => {
    const note = h('textarea', {id: 'paApplyNote'}); const outside = h('input', {type: 'checkbox', id: 'paOutside'});
    Modal.open('Değişikliği uygulandı olarak işaretle', h('div', {},
      h('p', {class: 'intro', text: `Karar: ${item.comment}`}),
      h('p', {class: 'small muted', text: 'Hesabın rolü, birimleri, dış denetçi işareti ve erişim sonu gözden geçirme başladığındaki görüntüyle karşılaştırılır; fark yoksa işaret kabul edilmez.'}),
      h('label', {class: 'field', for: 'paApplyNote'}, h('span', {}, 'Yapılan değişiklik', h('span', {class: 'req', text: ' *'})), h('div', {class: 'control'}, note)),
      h('label', {class: 'toggle', for: 'paOutside'}, outside, ' Değişiklik platform dışında yapıldı (ör. Entra ID grubunda); platformdaki rol ve birim aynı kalabilir')), [
      btn('Vazgeç', () => Modal.close(), 'secondary'),
      btn('İşaretle', async () => {
        if (!note.value.trim()) { note.focus(); throw new Error('Yapılan değişiklik gerekli'); }
        await post(`platform_access_items/${item.id}/apply`, {note: note.value.trim(), outside: outside.checked}); Modal.close();
      })]);
  };
  const row = i => {
    const own = i.username === me; const [dlabel, dtone] = PA_DECISION[i.decision];
    const actions = decider && !i.applied && !own ? h('div', {class: 'pa-actions'},
      ['keep', 'modify', 'disable'].map(dc => btn(dc === 'keep' ? 'Uygun' : dc === 'modify' ? 'Değiştir' : 'Devre dışı', () => decide(i, dc), i.decision === dc ? '' : 'ghost small'))) :
      own && decider ? h('span', {class: 'muted small', text: 'Kendi hesabınız: başka bir Yönetici karar verir'}) : null;
    const applied = i.applied ? h('span', {class: 'cell-sub', text: `Uygulandı: ${i.apply_note || ''} (${i.applied_by}, ${fmt.date(i.applied_at)})` +
      (i.apply_changes ? ` · ${i.apply_changes}` : i.apply_verified === 0 ? ' · platform dışında, doğrulanmadı' : '')}) :
      ['modify', 'disable'].includes(i.decision) ? (admin && i.username !== me && !(k.apply_separation && i.decision === 'modify' && i.decided_by === me) ? btn(i.decision === 'disable' ? 'Devre dışı bırak' : 'Değişikliği yap', () => applyItem(i), 'secondary small') :
        h('span', {class: 'cell-sub late', text: admin && i.decision === 'modify' && i.decided_by === me ? 'Kararı siz verdiniz: başka bir Yönetici uygular' : 'Uygulanmayı bekliyor'})) : null;
    return h('tr', {class: i.decision === 'pending' && i.flags.some(f => !['privileged', 'external'].includes(f)) ? 'pa-risky' : ''},
      h('td', {class: 'cell-primary'}, i.display_name || i.username, h('span', {class: 'cell-sub', text: i.username}), !i.now_active ? pill('Hesap kapalı', 'neutral') : null, i.changed ? pill('Sonradan değişti', 'purple') : null),
      h('td', {}, roleLabel(i.role) || h('span', {class: 'muted', text: 'Rol yok'}), h('span', {class: 'cell-sub', text: i.units || ''})),
      h('td', {}, paLogin(i.last_login_at), i.expires_on ? h('span', {class: 'cell-sub', text: 'Erişim sonu ' + fmt.date(i.expires_on)}) : null,
        i.second_factor ? h('span', {class: 'cell-sub', text: 'İkinci etken: ' + (k.second_factors[i.second_factor] || i.second_factor)}) : null),
      h('td', {}, paFlags(i.flags, k.flag_labels)),
      h('td', {}, pill(dlabel, dtone), i.decided_on_behalf ? pill('Vekâleten', 'purple') : null, i.comment ? h('span', {class: 'cell-sub', text: i.comment}) : null, i.decided_by ? h('span', {class: 'cell-sub', text: `${i.decided_by} · ${fmt.date(i.decided_at)}`}) : null, applied),
      h('td', {}, actions));
  };
  const match = {pending: i => i.decision === 'pending', flagged: i => i.flags.some(f => !['privileged', 'external'].includes(f)),
    apply: i => ['modify', 'disable'].includes(i.decision) && !i.applied, all: () => true};
  let current = keepFilter ? (k.items.some(match[keepFilter]) ? keepFilter : 'all') : k.counts.pending ? 'pending' : k.unapplied ? 'apply' : 'all';
  const draw = () => {
    fillEl(chipBox, Object.entries(filters).map(([key, label]) => h('button', {type: 'button', class: 'chip' + (current === key ? ' on' : ''), onclick: () => { current = key; draw(); }, text: `${label} (${k.items.filter(match[key]).length})`})));
    const shown = k.items.filter(match[current]);
    fillEl(tableBox, shown.length ? h('div', {class: 'tablewrap'}, h('table', {class: 'pa-table'}, h('thead', {}, h('tr', {}, ['Hesap', 'Rol ve birim', 'Son giriş', 'İşaretler', 'Karar', ''].map(t => h('th', {text: t})))),
      h('tbody', {}, shown.map(row)))) : empty(current === 'pending' ? 'Karar bekleyen hesap yok' : 'Bu filtrede hesap yok', current === 'pending' && k.status === 'open' ? 'Gözden geçirmeyi tamamlayabilirsiniz.' : ''));
  };
  draw();
  content(statStrip([['Hesap', fmt.num(total)], ['Karar verildi', `${decided}/${total}`, decided === total ? 'good' : ''], ['Uygun', fmt.num(k.counts.keep || 0)],
      ['Değiştirilsin', fmt.num(k.counts.modify || 0), k.counts.modify ? 'warn' : ''], ['Devre dışı', fmt.num(k.counts.disable || 0), k.counts.disable ? 'bad' : ''],
      ['Uygulanacak', fmt.num(k.unapplied), k.unapplied ? 'warn' : 'good'], k.on_behalf ? ['Vekâleten karar', fmt.num(k.on_behalf), 'warn'] : null]),
    k.status === 'completed' ? h('div', {class: 'notice ' + (k.unapplied ? 'warn' : 'success')}, `Tamamlandı (${fmt.date(k.completed_at)}). `,
      k.evidence_id ? h('a', {href: '#/r/evidence/' + k.evidence_id, text: 'Sonuç dosyası kanıt olarak kaydedildi'}) : 'Sonuç dosyasını CSV olarak indirebilirsiniz', k.control ? ` · ${k.control.code} kontrolüne bağlı` : '',
      k.unapplied ? ` · ${k.unapplied} karar henüz uygulanmadı.` : '') : null,
    k.instructions ? h('div', {class: 'notice'}, h('strong', {text: 'Yönerge: '}), k.instructions) : null,
    h('div', {class: 'panel'}, h('div', {class: 'toolbar'}, chipBox, h('span', {class: 'muted small', text: 'İşaretli hesaplar toplu "uygun" ile geçilemez; kendi hesabınıza karar veremezsiniz.'})), tableBox));
}

// zamanlanmış işler (K-049): her işin son çalışması, gecikme ve hata; geçmiş çalışmalar değişmez kayıttır
const JOB_STATE = {ok: ['Çalışıyor', 'good'], skipped: ['Atlandı', 'warn'], failed: ['Hata verdi', 'bad'], late: ['Gecikti', 'bad'],
  never: ['Hiç çalışmadı', 'warn'], off: ['İzlenmiyor', 'neutral']};
PAGES.jobs = async function jobsPage(parts, params) {
  const job = params.get('job') || '';
  const [d, runs] = await Promise.all([api('jobs/status'), api('job_runs?limit=100' + (job ? '&job=' + encodeURIComponent(job) : ''))]);
  setPage('Zamanlanmış İşler', 'Bildirim, hatırlatma, otomatik kontrol, CMDB senkronu, yedek ve geri yükleme denemesi arka planda çalışır. Her çalışma burada kayda geçer; geciken veya hata veren iş sağlık kontrolünde görünür, hata Yöneticilere bildirilir.');
  const count = s => d.jobs.filter(j => j.state === s).length;
  const span = r => { const ms = new Date(r.finished_at) - new Date(r.started_at); return ms > 0 ? (ms < 60000 ? Math.round(ms / 1000) + ' sn' : Math.round(ms / 60000) + ' dk') : '—'; };
  const jobsTable = h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['İş', 'Ne zaman', 'Durum', 'Son çalışma', 'Son başarılı', 'Son sonuç'].map(t => h('th', {text: t})))),
    h('tbody', {}, d.jobs.map(j => { const [label, cls] = JOB_STATE[j.state] || [j.state, 'neutral'];
      return h('tr', {class: 'clickable', onclick: () => Router.go('jobs?job=' + j.job)}, h('td', {class: 'cell-primary'}, h('div', {text: j.label}), h('div', {class: 'small muted', text: j.job})),
        h('td', {class: 'small', text: j.when + (j.max_age_hours ? ` · en geç ${j.max_age_hours} saatte bir` : '')}), h('td', {}, pill(label, cls)),
        h('td', {text: j.last_finished_at ? fmt.datetime(j.last_finished_at) : '—'}), h('td', {text: j.last_ok_at ? fmt.datetime(j.last_ok_at) : '—'}),
        h('td', {class: 'small' + (j.last_error ? ' bad' : ' muted'), text: (j.last_error || j.last_summary || '').slice(0, 160)}));
    }))));
  const runsTable = runs.length ? h('div', {class: 'tablewrap'}, h('table', {}, h('thead', {}, h('tr', {}, ['Bitiş', 'İş', 'Durum', 'Süre', 'Sonuç'].map(t => h('th', {text: t})))),
    h('tbody', {}, runs.map(r => h('tr', {class: 'clickable', onclick: () => openRecord('job_runs', r.id)}, h('td', {text: fmt.datetime(r.finished_at)}), h('td', {text: r.job}),
      h('td', {}, display('job_runs', 'status', r.status)), h('td', {class: 'num', text: span(r)}), h('td', {class: 'small', text: (r.error || r.summary || '').slice(0, 200)})))))) :
    empty('Çalışma kaydı yok', 'Zamanlanmış görevler sunucuda kurulduğunda (deploy.sh) ilk çalışmadan sonra burada görünür.');
  content(
    statStrip([['Çalışıyor', fmt.num(count('ok'), 0), 'good'], ['Gecikti', fmt.num(count('late'), 0), count('late') ? 'bad' : ''], ['Hata verdi', fmt.num(count('failed'), 0), count('failed') ? 'bad' : ''],
      ['Hiç çalışmadı', fmt.num(count('never'), 0), count('never') ? 'warn' : ''], ['Atlandı', fmt.num(count('skipped'), 0), count('skipped') ? 'warn' : '']]),
    panel('İşlerin durumu', h('div', {}, h('p', {class: 'muted small'}, 'Beklenen aralık ', h('a', {href: '#/r/policies?q=jobs.max_age_hours', text: 'jobs.max_age_hours'}), ' politikasındadır (0: izlenmez). Yedeğin sunucu dışı kopyası ve geri yükleme denemesi sunucu kurulumunda yapılandırılır (docs/DAGITIM.md).'), jobsTable)),
    panel(job ? `Çalışmalar: ${(d.jobs.find(j => j.job === job) || {}).label || job}` : 'Son çalışmalar', runsTable, job ? btn('Tümü', () => Router.go('jobs'), 'ghost small') : null));
};
