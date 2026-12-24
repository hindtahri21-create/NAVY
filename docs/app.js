{
const WEB = window.NAVY_WEB; // the browser edition brings its own engine
const $ = s => document.querySelector(s), TOKEN = $('meta[name=navy]').content;
const e = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const usd = n => '$' + Number(n || 0).toLocaleString('en-US'), when = s => s ? new Date(s).toLocaleString('en-GB', {day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'}) : '';
const web = u => /^https?:\/\//.test(u) ? u : u ? 'http://' + u : '';
const PAGES = {office: 'Office', emails: 'Emails', sectors: 'Sectors', projects: 'Projects', money: 'Money', team: 'Team & points', markets: 'Markets', settings: 'Settings'};
let S, open = null, sure = null, last = {}, sureT, toastT;

const LOOK = {ceo: ['#0c447c', '#2b2118', '#e8b98f', 0], researcher: ['#6a4fb3', '#5a3520', '#f2cfae', 1], sales: ['#0b7a5c', '#1c1c1c', '#a86f47', 0], writer: ['#b34a78', '#7a3b1d', '#f5d3b8', 1],
  designer: ['#c4542a', '#1c1c1c', '#c98f63', 1], developer: ['#2673b8', '#3b2a1c', '#edc19b', 0], qa: ['#50791f', '#8d8d8d', '#e3b48b', 0], accountant: ['#8a5a10', '#241a14', '#8c5a38', 1]};
const PROP = {ceo: '<path d="M187 80h20l-3 15h-14z" fill="#fff"/><path d="M197 80q-14-18-12-26 11 6 12 26 2-22 14-27 1 14-14 27" fill="#2f8f6b"/>', researcher: '<circle cx="196" cy="80" r="11" fill="#cfe6f7" stroke="#10213f" stroke-width="4"/><path d="M203 88l8 7" stroke="#10213f" stroke-width="5"/>',
  sales: '<rect x="183" y="80" width="28" height="15" rx="5" fill="#b3261e"/><path d="M181 80q16-14 32 0" stroke="#7d1812" stroke-width="7" fill="none"/>', writer: '<path d="M182 89h28v6h-28z" fill="#0c447c"/><path d="M185 82h24v7h-24z" fill="#5dcaa5"/><path d="M183 75h22v7h-22z" fill="#f0a73a"/>',
  designer: '<path d="M185 78h22l-3 17h-16z" fill="#fff"/><path d="M190 78l-4-20M197 78V54M203 78l6-18" stroke="#c4542a" stroke-width="4"/>', developer: '<path d="M186 78h18v17h-18z" fill="#fff"/><path d="M204 82q9 0 0 9" stroke="#fff" stroke-width="4" fill="none"/>',
  qa: '<rect x="184" y="68" width="25" height="27" rx="3" fill="#fff"/><path d="M190 81l5 5 9-10" stroke="#0b6b50" stroke-width="4" fill="none"/>', accountant: '<rect x="184" y="72" width="26" height="23" rx="3" fill="#10213f"/><path d="M188 76h18v5h-18z" fill="#5dcaa5"/><path d="M189 86h3m4 0h3m4 0h3" stroke="#fff" stroke-width="4"/>'};
const person = s => { const [c, h, k, long] = LOOK[s.role], b = s.busy; return `<svg viewBox="0 0 240 132" preserveAspectRatio="xMidYMax meet" aria-hidden="true">
<rect x="84" y="38" width="72" height="64" rx="16" fill="#33465f"/>${long ? `<path d="M96 32q0-26 24-26t24 26v32H96z" fill="${h}"/>` : ''}
<path d="M80 98q0-38 40-38t40 38z" fill="${c}"/><path d="M111 50h18v14q-9 8-18 0z" fill="${k}"/><path d="M111 57q9 8 18 0v4q-9 8-18 0z" fill="#0002"/><circle cx="120" cy="36" r="19" fill="${k}"/>
<path d="M101 34q-2-21 19-21t19 21q-5-10-17-10-13 0-21 10" fill="${h}"/><circle cx="113" cy="38" r="2.1" fill="#1d1d1d"/><circle cx="127" cy="38" r="2.1" fill="#1d1d1d"/><path d="M114 45q6 5 12 0" stroke="#1d1d1d" stroke-width="2" fill="none" stroke-linecap="round"/>
<g class="${b ? 'type' : ''}"><path d="M84 88q-8 8 12 8M156 88q8 8-12 8" stroke="${k}" stroke-width="9" fill="none" stroke-linecap="round"/></g>
<path d="M88 66h64a4 4 0 0 1 4 4v26H84V70a4 4 0 0 1 4-4" fill="#1b2b44"/><circle cx="120" cy="81" r="4.5" fill="${b ? '#5dcaa5' : '#7f90a8'}"/>
<path d="M36 81h26v14H36z" fill="#fff"/><path d="M40 85h18M40 90h12" stroke="#a9b8cc" stroke-width="2"/>${PROP[s.role]}
<rect x="14" y="95" width="212" height="11" rx="3" fill="#b87a3c"/><path d="M24 106h192v26H24z" fill="#96602b"/><path d="M24 106h192v6H24z" fill="#7c4e20"/><rect x="100" y="114" width="40" height="12" rx="3" fill="#7c4e20"/></svg>`; };
const CITY = `<svg class="city" viewBox="0 0 1200 118" preserveAspectRatio="xMidYMax slice" aria-hidden="true"><rect width="1200" height="118" fill="#eef5fb"/>${[0, 1, 2, 3].map(i => `<g transform="translate(${20 + i * 295} 12)"><rect width="275" height="106" fill="#9fcdf0"/>${i == 1 ? '<circle cx="210" cy="28" r="15" fill="#fff3cf"/>' : ''}<path d="M0 70h30V44h34v26h22V30h30v40h26V52h40v18h24V38h32v32h37v36H0z" fill="#78b0dc"/><path d="M0 86h48V66h30v20h50V72h38v14h44V60h28v26h37v20H0z" fill="#4f8fc2"/><path d="M137 0v106M0 0h275v106" stroke="#fff" stroke-width="6" fill="none"/></g>`).join('')}</svg>`;

const btn = (label, action, id = '', cls = '', ask) => { const k = action + id, y = sure === k; return `<button data-a="${action}" data-id="${e(id)}" data-t="${typeof id}" ${ask ? 'data-ask="1"' : ''} class="${y ? 'sure' : cls}">${y ? 'Sure?' : label}</button>`; };
const empty = (t, x) => `<div class="empty"><b>${t}</b>${x}</div>`;
const by = (...st) => S.leads.filter(l => st.includes(l.status));
const place = l => `${e(l.city)}, ${e(l.country)}`;
const TAG = {found: ['Found'], priced: ['Priced'], ready: ['Waiting for you', 'y'], queued: ['In the queue', 'y'], sending: ['Sending', 'y'], sent: ['Contacted'], replied: ['Answered', 'y'], interested: ['Convinced', 'g'], won: ['Client', 'g'], declined: ['Not interested', 'r'], rejected: ['Refused', 'r'], optout: ['No contact', 'r'], failed: ['Not sent', 'r']};
const tag = s => `<span class="tag ${TAG[s]?.[1] || ''}">${TAG[s]?.[0] || e(s)}</span>`;
const issues = l => { try { return JSON.parse(l.issues) } catch { return [] } };

const V = {
office() {
  const o = Object.keys(LOOK).map(r => S.staff.find(s => s.role === r));
  return `<div class="scene"><div class="floor"></div>${CITY}<div class="desks">${o.map(s => `<article class="desk ${s.busy ? 'busy' : ''}"><div class="say">${e(s.status)}</div>${person(s)}<div class="card">
<button class="who" data-open="${s.role}"><h3>${e(s.title)}</h3><span class="m">${e(s.name)}, ${e(s.rank_name)}</span></button><div class="bar"><i style="width:${s.next ? Math.min(100, s.points / s.next * 100) : 100}%"></i></div><small>${s.points}${s.next ? ' of ' + s.next : ''} points</small>
${s.advice ? `<p class="tip ${s.advice.kind === 'fire' ? 'no' : ''}">CEO: ${e(s.advice.text)}</p>` : ''}<div class="two">${btn('Promote', 'promote', s.role)}${btn('Fire', 'fire', s.role, 'bad', 1)}</div></div></article>`).join('')}</div></div>
<div class="wrap"><div class="figs"><div class="hi"><b>${usd(S.totals.month)}</b><small>Received this month</small></div><div><b>${usd(S.totals.due)}</b><small>Still to receive</small></div><div><b>${S.totals.contacted}</b><small>Companies contacted</small></div><div><b>${S.totals.convinced}</b><small>Convinced</small></div><div><b>${by('ready', 'replied').length}</b><small>Waiting for you</small></div></div></div>
<div class="wrap cols"><section><h2>Office diary</h2><div class="list">${S.activity.slice(0, 9).map(a => `<div class="row"><div>${e(a.text)}</div><small>${e(S.staff.find(s => s.role === a.role)?.title)}, ${when(a.at)}</small></div>`).join('')}</div></section>
<section><h2>Free AI requests today</h2>${S.ai.length ? S.ai.map(q => `<p style="margin-bottom:6px"><b>${e(q.name)}</b> ${q.used} of ${q.limit}</p><div class="bar" style="margin-bottom:16px"><i style="width:${q.limit ? Math.min(100, q.used / q.limit * 100) : 100}%"></i></div>`).join('') : '<p class="m">The demo office uses no AI requests.</p>'}</section></div>`;
},
emails() {
  const r = by('replied'), w = by('ready', 'failed'), q = by('queued', 'sending'), c = by('interested'), s = by('sent');
  const acts = l => `<div class="acts">${btn('Interested', 'interested', l.id, 'go')}${btn('Not interested', 'declined', l.id)}</div>`;
  return `${r.length ? `<div class="wrap"><h2>Answers to read</h2>${r.map(l => `<div class="mail"><div><h3>${e(l.name)}</h3><p class="m">${place(l)}, ${when(l.reply_at)}</p>${acts(l)}<p class="m" style="margin-top:12px">Answer them from your Gmail.</p></div><pre>${e(l.reply)}</pre></div>`).join('')}</div>` : ''}
${c.length ? `<div class="wrap"><h2>Convinced, waiting for the deposit</h2><div class="list">${c.map(l => `<div class="row"><div><h3>${e(l.name)}</h3><p class="m">${place(l)}. Deposit: ${usd(Math.round(l.price / 2))}, care ${usd(l.monthly)} a month</p></div>${btn('&minus;10', 'price_down', l.id)}<b>${usd(l.price)}</b>${btn('+10', 'price_up', l.id)}${btn('Deposit received', 'deposit', l.id, 'go', 1)}${btn('Lost', 'declined', l.id, 'bad', 1)}</div>`).join('')}</div></div>` : ''}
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
<section><h2>Ranks</h2><table><tbody>${S.ranks.map(r => `<tr><td><b>${e(r.name)}</b><br><small>Researcher and sales: ${r.batch} companies a shift</small></td><td class="n">${r.points}</td></tr>`).join('')}</tbody></table>${S.former.length ? `<h2 style="margin:28px 0 8px">Fired</h2><div class="list">${S.former.map(f => `<div class="row"><div>${e(f.name)} <small>${e(S.staff.find(s => s.role === f.role)?.title)}</small></div><small>${f.points} points, ${when(f.left_at)}</small></div>`).join('')}</div>` : ''}</section></div>`;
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

const put = (el, html) => { if (last[el.id] === html) return; const a = el.contains(document.activeElement) ? document.activeElement : null, k = a && (a.dataset.a ? `[data-a="${a.dataset.a}"][data-id="${CSS.escape(a.dataset.id)}"]` : a.dataset.open ? `[data-open="${a.dataset.open}"]` : a.getAttribute('href') ? `a[href="${CSS.escape(a.getAttribute('href'))}"]` : null), sc = [...el.querySelectorAll('pre')].map(p => p.scrollTop); last[el.id] = html; el.innerHTML = html; el.querySelectorAll('pre').forEach((p, i) => p.scrollTop = sc[i] || 0); if (k) el.querySelector(k)?.focus({preventScroll: true}); };
const panel = () => { const s = S.staff.find(x => x.role === open); $('#veil').hidden = !s; if (!s) return; put($('#panel'), `${person(s)}<div><h2>${e(s.name)}, ${e(s.title)}</h2><p class="m">${e(s.duty)}</p></div><div><p><b>${e(s.rank_name)}</b>, ${s.points} points</p><div class="bar" style="margin:8px 0"><i style="width:${s.next ? Math.min(100, s.points / s.next * 100) : 100}%"></i></div><small>${s.next ? Math.max(0, s.next - s.points) + ' points to the next rank' : 'Highest rank'}</small></div>
${s.lessons.length ? `<div><h3>Lessons from the people before</h3><ul>${s.lessons.map(l => `<li>${e(l)}</li>`).join('')}</ul></div>` : ''}<div><h3>Latest results</h3>${s.log.length ? s.log.map(l => `<div class="row"><div>${e(l.why)}<br><small>${when(l.at)}</small></div><b class="${l.delta >= 0 ? 'plus' : 'minus'}">${l.delta > 0 ? '+' : ''}${l.delta}</b></div>`).join('') : '<p class="m">No results yet.</p>'}</div>
<div class="acts">${btn('Promote', 'promote', s.role, 'go')}${btn('Fire', 'fire', s.role, 'bad', 1)}<button data-close>Close</button></div>`); };
const draw = () => {
  if (!S) return;
  const h = location.hash.slice(1), p = V[h] ? h : 'office', wait = by('ready', 'replied').length;
  $('#demo').hidden = !S.demo;
  put($('#nav'), Object.entries(PAGES).map(([k, t]) => `<a href="#${k}" ${k === p ? 'aria-current="page"' : ''}>${t}${k === 'emails' && wait ? `<b>${wait}</b>` : ''}</a>`).join(''));
  put($('#me'), `${e(S.founder)}, founder`);
  put($('#top'), `<div><h1>${TITLE[p]?.() ?? PAGES[p]}</h1><p>${SUB[p]()}</p></div>${p === 'emails' && by('ready').length > 1 && (!WEB || S.demo) ? btn('Approve all', 'approve_all', '', '', 1) : ''}${p === 'office' ? btn(S.auto ? 'Auto is on' : 'Auto is off', 'auto') : ''}${S.working ? btn(S.stopping ? 'Stopping' : 'Stop work', 'stop', '', 'bad') : btn('Start work', 'start', '', p === 'office' ? 'go' : '')}`);
  put($('#page'), V[p]()); panel();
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
document.addEventListener('keydown', ev => { if (!open) return; if (ev.key === 'Escape') close(); if (ev.key === 'Tab') { const f = [...$('#panel').querySelectorAll('button')], i = f.indexOf(document.activeElement); if (ev.shiftKey ? i <= 0 : i === f.length - 1) { ev.preventDefault(); f.at(ev.shiftKey ? -1 : 0).focus(); } } });
addEventListener('hashchange', () => { sure = null; open = null; draw(); scrollTo(0, 0); });
load(); setInterval(load, 2500);
}
