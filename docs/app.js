{
const WEB = window.NAVY_WEB; // the browser edition brings its own engine
const $ = s => document.querySelector(s), TOKEN = $('meta[name=navy]').content;
const e = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const usd = n => '$' + Number(n || 0).toLocaleString('en-US'), when = s => s ? new Date(s).toLocaleString('en-GB', {day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'}) : '';
const web = u => /^https?:\/\//.test(u) ? u : u ? 'http://' + u : '';
const PAGES = {office: 'Office', emails: 'Emails', sectors: 'Sectors', projects: 'Projects', money: 'Money', team: 'Team & points', markets: 'Markets', settings: 'Settings'};
let S, open = null, sure = null, last = {}, sureT, toastT;

const btn = (label, action, id = '', cls = '', ask) => { const k = action + id, y = sure === k; return `<button data-a="${action}" data-id="${e(id)}" data-t="${typeof id}" ${ask ? 'data-ask="1"' : ''} class="${y ? 'sure' : cls}">${y ? 'Sure?' : label}</button>`; };
const empty = (t, x) => `<div class="empty"><b>${t}</b>${x}</div>`;
const by = (...st) => S.leads.filter(l => st.includes(l.status));
const place = l => `${e(l.city)}, ${e(l.country)}`;
const TAG = {found: ['Found'], priced: ['Priced'], ready: ['Waiting for you', 'y'], queued: ['In the queue', 'y'], sending: ['Sending', 'y'], sent: ['Contacted'], replied: ['Answered', 'y'], interested: ['Convinced', 'g'], won: ['Client', 'g'], declined: ['Not interested', 'r'], rejected: ['Refused', 'r'], optout: ['No contact', 'r'], failed: ['Not sent', 'r']};
const tag = s => `<span class="tag ${TAG[s]?.[1] || ''}">${TAG[s]?.[0] || e(s)}</span>`;
const issues = l => { try { return JSON.parse(l.issues) } catch { return [] } };

const V = {
office() {
  const o = [...S.staff].sort((a, b) => b.busy - a.busy);
  return `<div class="wrap"><div class="figs"><div class="hi"><b>${usd(S.totals.month)}</b><small>Received this month</small></div><div><b>${usd(S.totals.due)}</b><small>Still to receive</small></div><div><b>${S.totals.contacted}</b><small>Companies contacted</small></div><div><b>${S.totals.convinced}</b><small>Convinced</small></div><div><b>${by('ready', 'replied').length}</b><small>Waiting for you</small></div></div></div>
<div class="wrap"><h2>The team</h2><div class="crew">${o.map(s => `<article class="${s.busy ? 'on' : ''}"><button class="who" data-go="${s.role}"><h3>${e(s.name)}</h3><span class="m">${e(s.title)}, ${e(s.rank_name)}</span></button><p class="say">${e(s.status)}</p><div class="bar"><i style="width:${s.next ? Math.min(100, s.points / s.next * 100) : 100}%"></i></div><small>${s.points}${s.next ? ' of ' + s.next : ''} points</small>${s.advice ? `<p class="tip ${s.advice.kind === 'fire' ? 'no' : ''}">CEO: ${e(s.advice.text)}</p>` : ''}<div class="two">${btn('Promote', 'promote', s.role)}${btn('Fire', 'fire', s.role, 'bad', 1)}</div></article>`).join('')}</div></div>
<div class="wrap cols"><section><h2>Office diary</h2><div class="list">${S.activity.slice(0, 9).map(a => `<div class="row"><div>${e(a.text)}</div><small>${e(S.staff.find(s => s.role === a.role)?.name)}, ${when(a.at)}</small></div>`).join('')}</div></section>
<section><h2>Free AI requests today</h2>${S.ai.length ? S.ai.map(q => `<p style="margin:8px 0 6px"><b>${e(q.name)}</b> ${q.used} of ${q.limit}</p><div class="bar"><i style="width:${q.limit ? Math.min(100, q.used / q.limit * 100) : 100}%"></i></div>`).join('') : '<p class="m">The demo office uses no AI requests.</p>'}</section></div>`;
},
emails() {
  const r = by('replied'), w = by('ready', 'failed'), q = by('queued', 'sending'), c = by('interested'), s = by('sent');
  const acts = l => `<div class="acts">${btn('Interested', 'interested', l.id, 'go')}${btn('Not interested', 'declined', l.id)}</div>`;
  return `${r.length ? `<div class="wrap"><h2>Answers to read</h2>${r.map(l => `<div class="mail"><div><h3>${e(l.name)}</h3><p class="m">${place(l)}, ${when(l.reply_at)}</p>${acts(l)}<p class="m" style="margin-top:12px">Answer them from your Gmail.</p></div><pre>${e(l.reply)}</pre></div>`).join('')}</div>` : ''}
${c.length ? `<div class="wrap"><h2>Convinced, waiting for the deposit</h2><div class="list">${c.map(l => `<div class="row"><div><h3>${e(l.name)}</h3><p class="m">${place(l)}. Deposit: ${usd(Math.round(l.price / 2))}, care ${usd(l.monthly)} a month</p></div>${l.next ? `<button data-next="${l.id}">Copy next message</button>` : ''}${btn('&minus;10', 'price_down', l.id)}<b>${usd(l.price)}</b>${btn('+10', 'price_up', l.id)}${btn('Deposit received', 'deposit', l.id, 'go', 1)}${btn('Lost', 'declined', l.id, 'bad', 1)}</div>`).join('')}</div></div>` : ''}
<div class="wrap"><h2>Emails approved by the CEO, waiting for you</h2>${w.length ? w.map(l => `<div class="mail"><div><h3>${e(l.name)}</h3><p class="m">${e(l.sector_name)}, ${place(l)}</p><ul>${issues(l).map(i => `<li>${e(i)}</li>`).join('')}</ul><p>${usd(l.price)}, then ${usd(l.monthly)} a month if they want</p><p class="m">In ${e(l.language)}. ${e(l.summary)}</p>${l.website ? `<a href="${e(web(l.website))}" target="_blank" rel="noreferrer">Open their website</a>` : ''}
${l.blocked || l.note ? `<p class="warn">${e(l.blocked || l.note)}</p>` : ''}<div class="acts">${l.gmail ? `<a class="btn go" target="_blank" rel="noreferrer" href="${e(l.gmail)}">Open in Gmail</a>` : btn(l.status === 'failed' ? 'Send again' : 'Approve', 'approve', l.id, 'go', l.status === 'failed')}${btn('Refuse', 'reject', l.id, 'bad')}<button data-copy="${l.id}">Copy text</button>${btn(l.gmail ? 'I sent it' : 'I contacted them', 'manual', l.id)}</div></div><pre><b>${e(l.subject)}</b>\n\n${e(l.body)}\n\n<i>${e(l.footer)}</i></pre></div>`).join('') : empty('Nothing is waiting', 'Press Start work and the team prepares new emails.')}</div>
${q.length ? `<div class="wrap"><h2>Sending queue</h2><div class="list">${q.map(l => `<div class="row"><div><h3>${e(l.name)}</h3><p class="m">${place(l)}</p></div>${tag(l.status)}${l.status === 'queued' ? btn('Take back', 'unqueue', l.id) : ''}</div>`).join('')}</div></div>` : ''}
<div class="wrap"><h2>Contacted, no answer yet</h2>${s.length ? `<div class="list">${s.map(l => `<div class="row"><div><h3>${e(l.name)}</h3><p class="m">${place(l)}, ${when(l.sent_at)}</p></div>${btn('Interested', 'interested', l.id)}${btn('Not interested', 'declined', l.id)}${WEB ? btn('Asked to stop', 'optout', l.id, 'bad', 1) : ''}</div>`).join('')}</div>` : empty('No open contacts', 'Companies you approve appear here after sending.')}</div>`;
},
sectors() {
  const mx = Math.max(1, ...S.sectors.map(s => s.contacted)), ls = S.leads.filter(l => !['found', 'priced'].includes(l.status));
  return `<div class="wrap"><table><thead><tr><th>Sector</th><th class="n hide">Found</th><th class="n">Contacted</th><th class="n">Convinced</th><th class="n">Working for</th></tr></thead><tbody>${S.sectors.map(s => `<tr><td><b>${e(s.name)}</b><div class="bar" style="margin-top:8px;max-width:420px"><i style="width:${s.contacted / mx * 100}%"></i></div></td><td class="n hide">${s.found}</td><td class="n">${s.contacted}</td><td class="n">${s.convinced}</td><td class="n"><b>${s.working}</b></td></tr>`).join('')}</tbody></table></div>
<div class="wrap"><h2>Companies</h2>${ls.length ? `<div class="list">${ls.slice(0, 80).map(l => `<div class="row"><div><h3>${e(l.name)}</h3><p class="m">${e(l.sector_name)}, ${place(l)}</p></div>${tag(l.status)}</div>`).join('')}</div>` : empty('No companies yet', 'The researcher adds them during a shift.')}</div>
<p class="wrap m">Business data &copy; OpenStreetMap contributors</p>`;
},
projects() {
  const n = {building: 1, review: 2, delivered: 3};
  return `<div class="wrap">${S.projects.length ? S.projects.map(p => { const done = p.paid >= p.price, f = '/clients/' + encodeURIComponent(p.folder); return `<div class="mail"><div><h2>${e(p.name)}</h2><p class="m">${e(p.city)}, ${e(p.country)}</p><div class="steps">${[1, 2, 3, 4].map(i => `<i class="${i <= n[p.status] + (done ? 1 : 0) ? 'on' : ''}"></i>`).join('')}</div>
<p style="margin-top:8px">${{building: 'The team builds the draft at the next shift', review: 'Draft ready. Make the final version, then deliver', delivered: done ? 'Delivered and paid' : 'Delivered, balance due'}[p.status]}</p>${p.note ? `<p class="warn">${e(p.note)}</p>` : ''}</div>
<div><p><b>${usd(p.paid)}</b> received of ${usd(p.price)}</p><p class="m">Monthly care ${usd(p.monthly)}: ${p.sub_active ? 'active' : 'not active'}</p><div class="acts">${p.draft ? `${WEB ? `<button data-file="draft:${p.id}">Open draft</button>` : `<a class="btn" target="_blank" href="${f}/draft/index.html">Open draft</a>`}<button data-brief="${p.id}">Copy brief for Claude</button>` : ''}${p.final ? `<a class="btn" target="_blank" href="${f}/final/index.html">Open final</a>` : ''}
${p.status === 'review' ? btn('New draft', 'redo', p.id) + btn('Client has it', 'deliver', p.id, 'go', 1) : ''}${p.status === 'delivered' ? (done ? '' : btn('Balance received', 'balance', p.id, 'go', 1)) + btn(p.sub_active ? 'Stop care' : 'Start care', 'care', p.id) + (p.sub_active && !p.month_paid ? btn('Month received', 'monthly', p.id, '', 1) : '') : ''}</div></div></div>`; }).join('') : empty('No client yet', 'When a deposit is received, the project starts here.')}</div>`;
},
money() {
  const mx = Math.max(1, ...S.months.map(m => m.total));
  return `<div class="wrap"><div class="figs"><div class="hi"><b>${usd(S.totals.month)}</b><small>This month</small></div><div><b>${usd(S.totals.all)}</b><small>Since the start</small></div><div><b>${usd(S.totals.due)}</b><small>Still to receive</small></div><div><b>${usd(S.totals.recurring)}</b><small>Active care per month</small></div></div></div>
<div class="wrap cols"><section><h2>Money received</h2><div class="chart">${S.months.map(m => `<div><b>${usd(m.total)}</b><i style="height:${m.total / mx * 72}%"></i>${new Date(m.month + '-02T12:00').toLocaleString('en-GB', {month: 'short'})}</div>`).join('')}</div></section>
<section><h2>Payments</h2>${S.payments.length ? `<div class="list">${S.payments.map((y, i) => `<div class="row"><div><h3>${usd(y.amount)}</h3><p class="m">${e(y.name)}, ${e(y.kind)}, ${when(y.at)}</p></div>${WEB ? `<button data-file="invoice:${y.id}">Invoice</button>` : `<a class="btn" target="_blank" href="/clients/${encodeURIComponent(y.folder)}/${encodeURIComponent(y.invoice)}">Invoice</a>`}${i ? '' : btn('Undo', 'undo_payment', y.id, 'bad', 1)}</div>`).join('')}</div>` : empty('No payment yet', 'Payments you confirm are listed here with an invoice.')}</section></div>
<p class="wrap m">NAVY does not see your PayPal account. These are the payments you confirmed.</p>`;
},
team() {
  return `<div class="wrap"><table><thead><tr><th>Employee</th><th>Rank</th><th class="n">Points</th><th class="hide">CEO's advice</th></tr></thead><tbody>${[...S.staff].sort((a, b) => b.points - a.points).map(s => `<tr><td><button class="who" style="all:unset;cursor:pointer" data-open="${s.role}"><b>${e(s.title)}</b><br><span class="m">${e(s.name)}</span></button></td><td>${e(s.rank_name)}</td><td class="n"><b>${s.points}</b></td><td class="hide">${s.advice ? e(s.advice.text) : 'Keep'}</td></tr>`).join('')}</tbody></table></div>
<div class="wrap cols"><section><h2>How points are earned</h2><table><tbody>${S.rules.map(r => `<tr><td><b>${e(r.label)}</b><br><small>${e(r.who)}</small></td><td class="n ${r.points > 0 ? 'plus' : 'minus'}">${r.points > 0 ? '+' : ''}${r.points}</td></tr>`).join('')}</tbody></table></section>
<section><h2>Ranks</h2><table><tbody>${S.ranks.map(r => `<tr><td><b>${e(r.name)}</b><br><small>Each researcher and salesperson: ${r.batch} companies a shift</small></td><td class="n">${r.points}</td></tr>`).join('')}</tbody></table>${S.former.length ? `<h2 style="margin:28px 0 8px">Fired</h2><div class="list">${S.former.map(f => `<div class="row"><div>${e(f.name)} <small>${e(S.staff.find(s => s.role === f.role)?.title)}</small></div><small>${f.points} points, ${when(f.left_at)}</small></div>`).join('')}</div>` : ''}</section></div>`;
},
markets() {
  const g = {}; S.markets.forEach(m => (g[m.region] ??= []).push(m));
  return `<div class="wrap"><p style="max-width:70ch">Morocco gets about 10% of the work and the other active markets share the rest. Rules for business emails differ by country. Where emails are locked, the team still prepares the text and you can use it yourself, for example on their contact form.</p></div>${Object.entries(g).map(([r, ms]) => `<div class="wrap"><h2>${e(r)}</h2><div class="list">${ms.map(m => `<div class="row"><div><h3>${e(m.name)}</h3><p class="m">${e(m.lang)}. Website ${usd(m.price[0])} to ${usd(m.price[1])}, care ${usd(m.monthly[0])} to ${usd(m.monthly[1])}. Contacted: ${m.contacted}</p></div><span class="tag ${m.open || m.ok ? 'g' : 'y'}">${m.open || m.ok ? 'Emails open' : 'Emails locked'}</span>${m.open ? '' : btn(m.ok ? 'Lock emails' : 'I checked the rules', 'rules', m.key, '', !m.ok)}${btn(m.on ? 'Switch off' : 'Switch on', 'market', m.key, m.on ? '' : 'go')}</div>`).join('')}</div></div>`).join('')}`;
},
settings() {
  if (WEB) return WEB.settings(e, btn);
  const m = S.mail, row = (t, x, ok, b = '', no = 'To do') => `<div class="row"><div><h3>${t}</h3><p class="m">${x}</p></div><span class="tag ${ok ? 'g' : 'y'}">${ok ? 'Ready' : no}</span>${b}</div>`;
  return `<div class="wrap"><div class="list">${row('AI for the team', S.ai.length ? S.ai.map(a => `${e(a.name)}: ${a.used} of ${a.limit} requests used today`).join('. ') : 'Write GEMINI_API_KEY in the .env file, save it, then restart NAVY.', S.ai.length)}
${row('Gmail', m.missing ? e(m.missing) : e(m.address), !m.missing)}${row('Test email', 'NAVY sends one email to your own address. Sending to companies stays locked until it works.', m.tested, btn('Send test', 'test_mail', '', 'go'))}
${row('PayPal link', S.paypal ? 'Printed on every invoice.' : 'Write PAYPAL_LINK in the .env file to print it on invoices.', S.paypal)}
${row('Auto', `A shift every ${S.auto_hours} hours while NAVY is open on this computer. Emails still wait for you.`, S.auto, btn(S.auto ? 'Turn off' : 'Turn on', 'auto'), 'Off')}</div>${m.error ? `<p class="warn">${e(m.error)}</p>` : ''}<p style="margin-top:20px">Emails sent today: ${m.today} of ${m.cap}</p></div>`;
}};
const SUB = {office: () => S.working ? 'Each bubble shows the task of the moment.' : S.last_shift ? `Last shift, ${when(S.last_shift.at)}: ${e(S.last_shift.text)}` : 'Press Start work to begin the first shift.', emails: () => `${S.mail.today} of ${S.mail.cap} emails sent today`, sectors: () => 'Who we contacted, who said yes, and who we work for', projects: () => 'From the deposit to the finished website', money: () => 'What clients paid NAVY', team: () => 'Results decide who is promoted and who is replaced', markets: () => 'Where the team looks for clients', settings: () => 'What is connected'};
const TITLE = {office: () => S.working ? 'The team is working' : `Good to see you, ${e(S.founder)}`};

const put = (el, html) => { if (last[el.id] === html) return; const a = el.contains(document.activeElement) ? document.activeElement : null, k = a && (a.dataset.a ? `[data-a="${a.dataset.a}"][data-id="${CSS.escape(a.dataset.id)}"]` : a.dataset.open ? `[data-open="${a.dataset.open}"]` : a.dataset.set ? `[data-set="${a.dataset.set}"][data-v="${CSS.escape(a.dataset.v)}"]` : a.dataset.tab ? `[data-tab="${a.dataset.tab}"]` : a.dataset.play ? `[data-play="${a.dataset.play}"]` : a.dataset.go ? `[data-go="${a.dataset.go}"]` : a.getAttribute('href') ? `a[href="${CSS.escape(a.getAttribute('href'))}"]` : null), sc = [...el.querySelectorAll('pre')].map(p => p.scrollTop); last[el.id] = html; el.innerHTML = html; el.querySelectorAll('pre').forEach((p, i) => p.scrollTop = sc[i] || 0); if (k) el.querySelector(k)?.focus({preventScroll: true}); };
const panel = () => { const s = S.staff.find(x => x.role === open); $('#veil').hidden = !s; if (!s) return; put($('#panel'), `<div><h2>${e(s.name)}, ${e(s.title)}</h2><p class="m">${e(s.duty)}</p></div><div><p><b>${e(s.rank_name)}</b>, ${s.points} points</p><div class="bar" style="margin:8px 0"><i style="width:${s.next ? Math.min(100, s.points / s.next * 100) : 100}%"></i></div><small>${s.next ? Math.max(0, s.next - s.points) + ' points to the next rank' : 'Highest rank'}</small></div>
${s.lessons.length ? `<div><h3>Lessons from the people before</h3><ul>${s.lessons.map(l => `<li>${e(l)}</li>`).join('')}</ul></div>` : ''}<div><h3>Latest results</h3>${s.log.length ? s.log.map(l => `<div class="row"><div>${e(l.why)}<br><small>${when(l.at)}</small></div><b class="${l.delta >= 0 ? 'plus' : 'minus'}">${l.delta > 0 ? '+' : ''}${l.delta}</b></div>`).join('') : '<p class="m">No results yet.</p>'}</div>
<div class="acts">${btn('Promote', 'promote', s.role, 'go')}${btn('Fire', 'fire', s.role, 'bad', 1)}<button data-go="${s.role}">Visit the desk</button><button data-close>Close</button></div>`); };
const draw = () => {
  if (!S) return;
  const h = location.hash.slice(1), p = V[h] ? h : 'office', wait = by('ready', 'replied').length;
  $('#demo').hidden = !S.demo;
  put($('#nav'), Object.entries(PAGES).map(([k, t]) => `<a href="#${k}" ${k === p ? 'aria-current="page"' : ''}>${t}${k === 'emails' && wait ? `<b>${wait}</b>` : ''}</a>`).join(''));
  put($('#me'), `${e(S.founder)}, founder`);
  put($('#top'), `<div><h1>${TITLE[p]?.() ?? PAGES[p]}</h1><p>${SUB[p]()}</p></div>${p === 'emails' && by('ready').length > 1 && (!WEB || S.demo) ? btn('Approve all', 'approve_all', '', '', 1) : ''}${p === 'office' ? btn(S.auto ? 'Auto is on' : 'Auto is off', 'auto') : ''}${S.working ? btn(S.stopping ? 'Stopping' : 'Stop work', 'stop', '', 'bad') : btn('Start work', 'start', '', p === 'office' ? 'go' : '')}`);
  put($('#page'), V[p]()); panel(); stage(p === 'office');
};
document.addEventListener('change', async ev => { if (!WEB || !ev.target.dataset.set) return; const m = await WEB.set(ev.target.dataset.set, ev.target); if (m) toast(m); await load(); });
const toast = t => { clearTimeout(toastT); $('#toast').textContent = t; toastT = setTimeout(() => $('#toast').textContent = '', 6500); };
const load = async () => { try { S = WEB ? WEB.state() : await (await fetch('/api/state')).json(); draw(); } catch { toast(WEB ? 'This page could not read its data. Reload it.' : 'NAVY is closed. Start it again from VS Code.'); } };
const copy = async (t, m) => { try { await navigator.clipboard.writeText(t); toast(m); } catch { toast('The copy was blocked by the browser.'); } };
const close = () => { const r = open; open = null; sure = null; draw(); document.querySelector(`[data-open="${r}"]`)?.focus(); };
document.addEventListener('click', async ev => {
  if (ev.target.id === 'veil') return close();
  const b = ev.target.closest('button'); if (!b) return; const d = b.dataset;
  if ('close' in d) return close();
  if (d.go) { open = null; if (location.hash !== '#office' && location.hash) location.hash = 'office'; draw(); $('#stage').scrollIntoView({block: 'nearest'}); want = d.go; visit(); return; }
  if ('leave' in d) return off?.focusOn(null);
  if (d.tab) { tab = d.tab; return insp(); }
  if (d.play) { const p = off.crew[near]; if (p.act?.lock && d.play !== 'slap') return; return p.do(d.play); }
  if ('mute' in d) { off.muted = !off.muted; try { localStorage.setItem('navy-mute', off.muted ? 1 : ''); } catch {} return tools(); }
  if ('tidy' in d) { WEB.do('desk', {role: near, items: null}); const k = off.crew[near].desk; Object.values(k.items).forEach(o => { [o.position.x, o.position.z] = o.userData.home; }); return off.crew[near].do('move'); }
  if (d.set) { const l = {...look()}; l[d.set] = d.v === 'true' ? true : d.v === 'false' ? false : d.v; if (d.set === 'g') { l.hair = l.g === 'm' ? 'short' : 'long'; l.beard = 'none'; if (l.g === 'f' && l.outfit === 'tie') l.outfit = 'suit'; } return dress(l); }
  if (d.dice) { const g = look().g; return dress(O3.newLook(Date.now() % 1e6, g)); }
  if (d.next) { const l = S.leads.find(x => x.id == d.next); return copy(`${l.next.subject}\n\n${l.next.body}`, 'Message copied. Paste it in your Gmail answer.'); }
  if (d.open) { open = d.open; draw(); $('#panel').focus(); return; }
  if (d.copy) { const l = S.leads.find(x => x.id == d.copy); return copy(`${l.subject}\n\n${l.body}\n\n${l.footer}`, 'Text copied.'); }
  if (d.brief) { const r = WEB ? {text: WEB.brief(+d.brief)} : await (await fetch('/api/brief/' + d.brief)).json(); return copy(r.text, 'Brief copied. Paste it in a Claude chat.'); }
  if (d.file) return WEB.open(d.file);
  if ('export' in d) return WEB.export();
  if (!d.a) return;
  const k = d.a + d.id;
  if (d.ask && sure !== k) { sure = k; clearTimeout(sureT); sureT = setTimeout(() => { sure = null; draw(); }, 5000); return draw(); }
  sure = null; clearTimeout(sureT); b.disabled = true;
  const id = d.t === 'number' ? +d.id : d.id;
  try { const r = WEB ? await WEB.do(d.a, id) : await (await fetch('/api/do', {method: 'POST', headers: {'Content-Type': 'application/json', 'X-Navy': TOKEN}, body: JSON.stringify({action: d.a, id})})).json(); if (r.msg) toast(r.msg); }
  catch { toast('NAVY did not answer. Is it still running?'); }
  b.disabled = false; await load();
});
document.addEventListener('keydown', ev => { if (!open) { if (ev.key === 'Escape') off?.focusOn(null); return; } if (ev.key === 'Escape') close(); if (ev.key === 'Tab') { const f = [...$('#panel').querySelectorAll('button')], i = f.indexOf(document.activeElement); if (ev.shiftKey ? i <= 0 : i === f.length - 1) { ev.preventDefault(); f.at(ev.shiftKey ? -1 : 0).focus(); } } });
addEventListener('hashchange', () => { sure = null; open = null; draw(); scrollTo(0, 0); });

/* the 3D office */
let off = null, O3 = null, opening = false, near = null, want = null, tab = 'play';
const lost = m => { $('#load').classList.remove('done'); $('#load').innerHTML = `<p>${m}</p>`; };
const stage = async show => {
  $('#stage').hidden = !show; if (!show) { off?.focusOn(null); return; }
  if (off) { off.sync(S.staff); insp(); return; } if (opening) return; opening = true;
  try { O3 = await import('./office/office.js'); const o = new O3.Office($('#host'), {base: 'office/', desk: r => WEB.desk(r), saveDesk: (role, items) => WEB.do('desk', {role, items}), focus: id => { near = id; $('#stage').classList.toggle('near', !!id); $('#insp').hidden = !id; o.touchMode(); last.insp = null; insp(); tools(); requestAnimationFrame(() => o.size()); if (id) $('#insp').focus({preventScroll: true}); }, labels});
    try { o.muted = !!localStorage.getItem('navy-mute'); } catch {} await o.start(k => { $('#load i').style.width = Math.round(k * 100) + '%'; }); o.sync(S.staff); off = o; window.NAVY_3D = o; $('#load').classList.add('done'); tools(); visit();
  } catch (x) { console.error(x); lost('The 3D office needs WebGL, and this browser could not start it. Everything else on the page works.'); }
};
const visit = () => { if (off && want) { off.focusOn(want); want = null; } };
const tagEl = {};
const labels = list => { const box = $('#tags'), seen = {}, used = []; list.sort((a, b) => b.y - a.y); for (const t of list) { const show = t.talk || t.hover || (t.busy && !t.near); if (!show) continue; seen[t.id] = 1; let d = tagEl[t.id]; if (!d) { d = tagEl[t.id] = document.createElement('div'); box.append(d); } const txt = t.talk || (t.busy ? t.text : `${t.name}, ${t.title}`), c = t.talk ? 'talk' : t.busy ? 'busy' : 'hover'; if (d.textContent !== txt) { d.textContent = txt; d.w = 0; } if (d.className !== c) { d.className = c; d.w = 0; } if (!d.w) { d.w = d.offsetWidth; d.h = d.offsetHeight; } const W = box.clientWidth; const x = Math.max(6, Math.min(W - d.w - 6, t.x - d.w / 2)); let y = t.y - d.h; for (const u of used) if (x < u.x + u.w && x + d.w > u.x && y < u.y + u.h + 4 && y + d.h > u.y - 4) y = u.y - d.h - 5; y = Math.max(6, y); used.push({x, y, w: d.w, h: d.h}); d.style.transform = `translate(${x}px,${y}px)`; } for (const id in tagEl) if (!seen[id]) { tagEl[id].remove(); delete tagEl[id]; } };
const tools = () => put($('#tools'), near ? `<button data-leave>Whole office</button><button data-mute>${off.muted ? 'Sound is off' : 'Sound is on'}</button>` : '<p>Choose a person to visit the desk. Drag to look around.</p>');
const look = () => O3.lookOf(S.staff.find(s => s.role === near)), dress = l => { off.preview(near, l); clearTimeout(dress.t); dress.t = setTimeout(() => off.focus && !off.focus.act && off.focus.do('style'), 250); const s = off.crew[near]; s.key = JSON.stringify(l); return WEB.do('look', {role: near, look: l}).then(load); };
const insp = () => { if (!near || !off) return; const s = S.staff.find(x => x.role === near), l = look(), chips = (t, k, o) => `<div><h3>${t}</h3><div class="pick">${Object.entries(o).map(([n, v]) => `<button data-set="${k}" data-v="${v}" aria-pressed="${l[k] === v}">${n}</button>`).join('')}</div></div>`, dots = (t, k, o) => `<div><h3>${t}</h3><div class="pick">${Object.entries(o).map(([n, c]) => `<button class="sw" data-set="${k}" data-v="${n}" aria-pressed="${l[k] === n}" aria-label="${n}" title="${n}" style="background:${c}"></button>`).join('')}</div></div>`;
  const T = {play: () => `<div class="play"><button data-play="joke">Tell a joke</button><button data-play="five">High five</button><button data-play="coffee">Coffee break</button><button data-play="ball">Paper ball</button><button class="wide" data-play="slap">Slap, just for fun</button></div><p class="m">Move the pointer and they follow it. Tap the nose, hair, shoulder or belly. Swipe fast across the face for a slap. Drag anything on the desk. Points never change here.</p><button data-tidy>Tidy the desk</button>`,
    style: () => `${chips('Person', 'g', {Man: 'm', Woman: 'f'})}${chips(l.g === 'f' ? 'Hair or headscarf' : 'Hair', 'hair', O3.STYLES[l.g])}${l.hair === 'scarf' || l.hair === 'bald' ? '' : dots('Hair colour', 'hairc', O3.HAIRC)}${l.g === 'm' ? chips('Beard', 'beard', O3.BEARDS) : ''}${chips('Clothes', 'outfit', l.g === 'm' ? O3.OUTFITS : Object.fromEntries(Object.entries(O3.OUTFITS).filter(x => x[1] !== 'tie')))}${dots('Clothes colour', 'top', O3.CLOTHC)}${l.outfit === 'tie' ? dots('Tie', 'accent', O3.CLOTHC) : l.hair === 'scarf' ? dots('Headscarf', 'accent', O3.CLOTHC) : ''}${chips('Glasses', 'glasses', {Yes: true, No: false})}${dots('Skin', 'skin', O3.SKINS)}${chips('Face', 'face', {One: 'european', Two: 'african', Three: 'asian', Four: 'mixed'})}<button data-dice="1">Surprise me</button>`,
    work: () => `<p class="${s.busy ? 'plus' : 'm'}">${e(s.status)}</p><div><p style="margin-bottom:7px"><b>${e(s.rank_name)}</b>, ${s.points} points</p><div class="bar"><i style="width:${s.next ? Math.min(100, s.points / s.next * 100) : 100}%"></i></div></div>${s.advice ? `<p class="tip ${s.advice.kind === 'fire' ? 'no' : ''}">CEO: ${e(s.advice.text)}</p>` : ''}<div class="two">${btn('Promote', 'promote', s.role)}${btn('Fire', 'fire', s.role, 'bad', 1)}</div>${s.lessons.length ? `<div><h3>Lessons from the people before</h3><ul>${s.lessons.map(x => `<li>${e(x)}</li>`).join('')}</ul></div>` : ''}<div><h3>Latest results</h3>${s.log.length ? s.log.map(x => `<div class="row"><div>${e(x.why)}</div><b class="${x.delta >= 0 ? 'plus' : 'minus'}">${x.delta > 0 ? '+' : ''}${x.delta}</b></div>`).join('') : '<p class="m">No results yet.</p>'}</div>`};
  const box = $('#insp'), y = box.scrollTop; put(box, `<div class="top"><div><h2>${e(s.name)}</h2><p class="m">${e(s.title)}, ${e(s.rank_name)}</p></div><button class="x" data-leave aria-label="Back to the whole office">&times;</button></div><div class="seg">${[['play', 'Play'], ['style', 'Style'], ['work', 'Work']].map(([k, t]) => `<button data-tab="${k}" aria-pressed="${tab === k}">${t}</button>`).join('')}</div>${T[tab]()}`); box.scrollTop = y; };
load(); setInterval(load, 2500);
}
