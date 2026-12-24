// NAVY in the browser: the same company as the Python edition, with its data kept in this browser only.
{
const C = window.NAVY_CONFIG, esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const pad = n => String(n).padStart(2, '0'), today = (d = new Date()) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const now = () => { const d = new Date(); return `${today(d)}T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`; };
const wait = ms => new Promise(r => setTimeout(r, ms)), pick = a => a[Math.floor(Math.random() * a.length)], usd = n => '$' + Number(n).toLocaleString('en-US');
const read = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
const write = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch { return false; } };
const SET = 'navy-settings', CAP = 10, AI_LIMIT = 450, CONTACTED = ['sent', 'replied', 'interested', 'declined', 'won', 'optout'];
let cfg = {key: '', model: 'gemini-3.5-flash-lite', address: '', founder: 'Hind', paypal: '', ...read(SET, {})};
let D, demo, working = false, stopping = false, quick = false;
const store = () => demo ? 'navy-demo' : 'navy-real', save = () => write(store(), D);

const fresh = () => ({v: 1, seq: 1, staff: Object.keys(C.TEAM).map((role, i) => ({role, name: C.NAMES[i], rank: C.TEAM[role].rank || 0, points: C.TEAM[role].points || 0, gen: 1, lessons: [], status: 'Ready to work', busy: 0})),
  former: [], points: [], activity: [], leads: [], projects: [], payments: [], usage: {}, optouts: [], markets: C.DEFAULT_MARKETS, rules: [], auto: false, autoLast: 0, last: null});
const id = () => D.seq++, lead = i => D.leads.find(l => l.id === i), proj = i => D.projects.find(p => p.id === i), who = r => D.staff.find(s => s.role === r);
const say = (r, text, busy = 1) => { Object.assign(who(r), {status: text, busy}); D.activity.unshift({role: r, text, at: now()}); D.activity.length = Math.min(D.activity.length, 60); save(); };
const rest = (r, text) => { const s = who(r); s.busy = 0; if (text) s.status = text; save(); };
const job = r => C.TEAM[r].job, crew = j => D.staff.filter(s => job(s.role) === j), assign = j => { const s = crew(j).sort((a, b) => a.busy - b.busy || (a.turn || 0) - (b.turn || 0))[0]; s.turn = (D.turn = (D.turn || 0) + 1); return s.role; };
const pool = async (items, n, fn) => { let i = 0, err; await Promise.all(Array.from({length: n}, async () => { while (i < items.length && !stopping && !err) { try { await fn(items[i++]); } catch (x) { err ||= x; } } })); if (err) throw err; };
const task = l => quick ? null : wait(demo ? 1500 : 150);

/* ranks and points */
const award = (ev, why, role, by = {}) => { const w = C.POINTS[ev].who; for (const [k, d] of Object.entries(role ? {[role]: w} : w)) { const r = role || by?.[k] || crew(k)[0].role; const s = who(r); D.points.unshift({role: r, gen: s.gen, delta: d, why, at: now()}); s.points = Math.max(0, s.points + d); } D.points.length = Math.min(D.points.length, 600); };
const revoke = why => D.points.filter(p => p.why === why).forEach(p => { const s = who(p.role); if (s.gen === p.gen) s.points = Math.max(0, s.points - p.delta); p.why = 'Undone by the founder'; p.delta = 0; });
const logOf = s => D.points.filter(p => p.role === s.role && p.gen === s.gen);
const advice = s => { const bad = logOf(s).slice(0, 6).filter(p => p.delta < 0).length; if (bad >= 4) return {kind: 'fire', text: `${bad} mistakes in the last 6 results. I recommend a replacement.`};
  return s.rank < 3 && s.points >= C.THRESHOLDS[s.rank + 1] ? {kind: 'promote', text: `Reached ${s.points} points. I recommend a promotion to ${C.RANKS[s.rank + 1]}.`} : null; };
const promote = r => { const s = who(r); if (s.rank >= 3) return [0, `${s.name} already has the highest rank.`]; const need = C.THRESHOLDS[s.rank + 1] - s.points; if (need > 0) return [0, `${s.name} needs ${need} more points for a promotion.`]; s.rank++; say(r, `Promoted to ${C.RANKS[s.rank]}. Thank you!`, 0); return [1, `${s.name} is now ${C.RANKS[s.rank]}.`]; };
const fire = r => { const s = who(r); if (s.busy) return [0, `${s.name} is in the middle of a task. Try again in a moment.`];
  const lessons = [...new Set([...logOf(s).filter(p => p.delta < 0).map(p => p.why).slice(0, 5), ...s.lessons])].slice(0, 8), old = s.name, taken = [...D.staff, ...D.former].map(x => x.name), rank = C.TEAM[r].rank || 0;
  D.former.unshift({role: r, name: old, points: s.points, left_at: now()}); Object.assign(s, {name: C.NAMES.find(n => !taken.includes(n)) || `Agent ${D.former.length + 8}`, rank, points: C.THRESHOLDS[rank], gen: s.gen + 1, lessons, look: null});
  say(r, lessons.length ? 'New here. Reading the lessons of the last person.' : 'New here. Ready to work.', 0); return [1, `${old} was fired. ${s.name} takes the desk.`]; };
const persona = r => { const s = who(r), t = C.TEAM[r], n = s.rank < 3 ? ` (next promotion at ${C.THRESHOLDS[s.rank + 1]})` : ''; return `You are ${s.name}, ${t.title} at NAVY, a company that designs websites for businesses. Duty: ${t.duty}.
Your rank: ${C.RANKS[s.rank]}. Points: ${s.points}${n}.
Message from the CEO: ${C.CHEER[s.points % C.CHEER.length]}
Points come only from real client results. Invented facts, false promises or copy-paste text cost 50 points and can lead to being replaced.${s.lessons.length ? '\nMistakes made at this desk before, never repeat them: ' + s.lessons.join(' | ') : ''}\n`; };

/* AI */
let slot = 0; // the free plan allows only a few requests a minute
class AIStop extends Error {}
const aiDay = () => new Intl.DateTimeFormat('en-CA', {timeZone: 'America/Los_Angeles'}).format(new Date()), used = () => D.usage.day === aiDay() ? D.usage.n : 0;
const gemini = async prompt => {
  let problem;
  for (let k = 0; k < 2; k++) {
    if (used() >= AI_LIMIT) throw new AIStop(`Daily free limit reached (${AI_LIMIT}). The team continues tomorrow.`);
    const t0 = Date.now(), at = Math.max(t0, slot); slot = at + 6200; if (at > t0) await wait(at - t0); if (stopping) throw new AIStop('Shift stopped by the founder');
    D.usage = {day: aiDay(), n: used() + 1}; save();
    try {
      const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(cfg.model)}:generateContent`, {method: 'POST', signal: AbortSignal.timeout(90000), headers: {'Content-Type': 'application/json', 'x-goog-api-key': cfg.key}, body: JSON.stringify({contents: [{role: 'user', parts: [{text: prompt}]}], generationConfig: {responseMimeType: 'application/json'}})});
      if (!r.ok) { problem = {400: 'Gemini refused the request. Check the key in Settings.', 401: 'Gemini refused the key.', 403: 'Gemini refused the key.', 404: 'Gemini does not know this model. Change its name in Settings.', 429: 'Gemini says: too many requests. Try again later.'}[r.status] || `Gemini error ${r.status}.`; if (![429, 500, 502, 503].includes(r.status)) break; }
      else { const t = (await r.json()).candidates[0].content.parts.filter(p => !p.thought).map(p => p.text || '').join('').replace(/^```(?:json)?|```$/gm, ''), v = JSON.parse(t); if (v && typeof v === 'object' && !Array.isArray(v)) return v; problem = 'Gemini sent an unreadable answer.'; }
    } catch (x) { problem = x instanceof SyntaxError || x instanceof TypeError && /undefined|null/.test(x.message) ? 'Gemini sent an unreadable answer.' : 'Could not reach Gemini. Check the internet connection.'; }
    if (!k) await wait(6000);
  }
  throw new AIStop(problem);
};

/* demo office */
const FAKE = [['Copper Spoon Kitchen', 'restaurants', 'us', 'Austin'], ['Bright Leaf Books', 'shops', 'us', 'Portland'], ['Harbor & Pine Legal', 'offices', 'us', 'Denver'], ['Saffron Courtyard', 'restaurants', 'in', 'Jaipur'], ['Blue Lotus Studio', 'fitness', 'in', 'Bengaluru'], ['Maison Petit Jardin', 'hotels', 'fr', 'Lyon'], ['Dar Zitoun', 'hotels', 'ma', 'Tangier'], ['Velvet Comb', 'beauty', 'us', 'Chicago'], ['Marigold Threads', 'shops', 'in', 'Mumbai'], ['Atelier Lumen', 'offices', 'fr', 'Bordeaux'], ['North Porch Cafe', 'restaurants', 'us', 'Denver'], ['Quiet River Yoga', 'fitness', 'us', 'Portland']];
const NOSITE = "No website is listed on the business's public OpenStreetMap entry";
const addLead = o => { const l = {id: id(), phone: '', website: '', issues: [NOSITE], price: null, monthly: null, status: 'found', note: '', found_at: now(), language: C.MARKETS[o.market].lang, ...o}; D.leads.unshift(l); return l; };
const addFake = i => { const [n, sector, market, city] = FAKE[i % FAKE.length]; return addLead({ref: 'demo/' + i, name: n + (i >= FAKE.length ? ' ' + (Math.floor(i / FAKE.length) + 1) : ''), sector, market, city, email: `hello${i}@example.com`, phone: '+1 555 01' + pad(i % 100)}); };
const fakeAsk = (kind, l) => { const m = C.MARKETS[l.market], n = l.name, rnd = ([a, b]) => a + Math.floor(Math.random() * (b - a));
  if (kind === 'price') return {price: rnd(m.price), monthly: rnd(m.monthly)};
  if (kind === 'email') return l.language === 'French' ? {subject: `Une idée pour le site de ${n}`, english_summary: `Offers ${n} a new website and asks if they want a first idea.`, body: `Bonjour,\n\nJe vous écris au sujet de ${n}. Nous n'avons pas trouvé de site web dans votre fiche publique OpenStreetMap. Un site clair aide les visiteurs à trouver vos services et à vous contacter facilement.\n\nNous pouvons créer un nouveau site pour $${l.price}, avec un suivi mensuel facultatif à $${l.monthly} par mois.\n\nSouhaitez-vous recevoir une première idée ?`}
    : {subject: `A website idea for ${n}`, english_summary: `Points out one issue and asks ${n} if they want to see a first idea.`, body: `Hello,\n\nI looked at the public OpenStreetMap entry of ${n} in ${l.city} and no website is listed there. A clear page helps visitors find what you offer and contact you quickly.\n\nWe can design a new website for $${l.price}, with optional monthly care for $${l.monthly} per month.\n\nWould you like to see a first idea?`};
  if (kind === 'check') return {ok: true, invented: false, problem: ''};
  if (kind === 'next') return {subject: `Next steps for ${n}`, body: `Hello,\n\nThank you for your answer. The website for ${n} costs $${l.price}. We start when the deposit of $${Math.round(l.price * C.DEPOSIT)} is received.\n\nCould you also send us your opening hours, a few photos and the services to show first?`};
  if (kind === 'copy') return {headline: `Welcome to ${n}`, intro: `A friendly place in ${l.city}. Get in touch, we are happy to help.`, description: `${n} in ${l.city}: services, location and contact.`, button: 'Contact us', sections: [{title: 'What we offer', text: 'A warm welcome and careful service, from the first message to your visit.'}, {title: 'Visit us', text: `Find us in ${l.city}. Write or call before your visit and we will answer your questions.`}, {title: 'Get in touch', text: 'Send us a message. We are happy to hear from you.'}], ask_client: ['Do you have photos we can use?', 'What are your opening hours?', 'Which services should come first?', 'What is your exact address?']};
  return {style: pick(['modern', 'classic']), main: pick(['#1f4d46', '#7a2f2f', '#243b6b']), background: '#f4f6f8'}; };
const ask = async (kind, l, prompt) => { await task(); return demo ? fakeAsk(kind, l) : gemini(prompt); };

/* research: only businesses that publish an email and list no website */
const least = (keys, field) => keys.map(k => [D.leads.filter(l => l[field] === k).length + Math.random(), k]).sort((a, b) => a[0] - b[0])[0][1];
const MAIL = /^[^@\s,;<>"]+@[^@\s,;<>"]+\.[a-z]{2,}$/i, FREE = /@(gmail|yahoo|hotmail|outlook|live|icloud|orange|wanadoo|free|sfr|laposte|aol|btinternet)\./i;
const find = async (n, R) => {
  if (demo) { say(R, 'Looking at the demo map'); await task(); const s = D.leads.filter(l => l.status === 'sent').at(-1); if (s) Object.assign(s, {status: 'replied', reply: 'Hi, this sounds useful. Can you show us an example?', reply_at: now()}); const k = D.leads.length; for (let i = 0; i < n; i++) addFake(k + i).by = {researcher: R}; return `Found ${n} demo companies`; }
  const on = D.markets.filter(m => C.MARKETS[m]), other = on.filter(m => m !== 'ma'); if (!on.length) return 'No market is switched on';
  const market = on.includes('ma') && (!other.length || Math.random() < C.MOROCCO_SHARE) ? 'ma' : least(other, 'market'), m = C.MARKETS[market], sector = least(Object.keys(C.SECTORS), 'sector'), city = pick(Object.keys(m.cities)), [lat, lon] = m.cities[city];
  say(R, `Looking for ${C.SECTORS[sector].name.toLowerCase()} in ${city}, ${m.name}`);
  const q = `[out:json][timeout:40];(${['email', 'contact:email'].map(k => `nwr${C.SECTORS[sector].osm}["name"]["${k}"](around:6000,${lat},${lon});`).join('')});out tags 300;`;
  let items; try { const r = await fetch('https://overpass-api.de/api/interpreter', {method: 'POST', body: new URLSearchParams({data: q}), signal: AbortSignal.timeout(60000)}); if (!r.ok) throw 0; items = (await r.json()).elements || []; } catch { return 'The business map did not answer. Next try at the next shift.'; }
  let k = 0; for (const it of items.sort(() => Math.random() - .5)) { if (k >= n) break; const t = it.tags || {}, email = (t.email || t['contact:email'] || '').split(';')[0].trim().toLowerCase(), ref = it.type + '/' + it.id;
    if (t.brand || t.website || t['contact:website'] || t.url || !MAIL.test(email) || m.corp_only && FREE.test(email) || D.optouts.includes(email) || D.leads.some(l => l.ref === ref || l.email === email)) continue;
    addLead({ref, name: String(t.name).slice(0, 120), sector, market, city, email, phone: String(t.phone || t['contact:phone'] || '').slice(0, 60), by: {researcher: R}}); k++; }
  return `Found ${k} new ${k === 1 ? 'company' : 'companies'} in ${city}`;
};

/* the work */
const facts = l => JSON.stringify({business: l.name, sector: C.SECTORS[l.sector].name, city: l.city, country: C.MARKETS[l.market].name, checked_facts: l.issues}); // no email or phone goes to the AI
const priceStep = async l => { const m = C.MARKETS[l.market]; say('ceo', `Setting the price for ${l.name}`);
  const r = await ask('price', l, persona('ceo') + `Choose the price of a small one-page website and of monthly care (hosting follow-up, small text changes) for this business.\nFacts: ${facts(l)}\nLimits in USD: website ${m.price.join(' to ')}, monthly ${m.monthly.join(' to ')}. Be fair for the country and the size of the business.\nAnswer in JSON: {"price": integer, "monthly": integer}`);
  const num = (v, [a, b]) => Number.isFinite(+v) && v !== null ? Math.max(a, Math.min(b, Math.floor(+v))) : Math.floor((a + b) / 2); l.price = Math.round(num(r.price, m.price) / 10) * 10; l.monthly = num(r.monthly, m.monthly); l.status = 'priced'; rest('ceo', `Price for ${l.name} is set`); };
const grams = t => { const w = t.toLowerCase().split(/\s+/), s = new Set(); for (let i = 0; i < w.length - 2; i++) s.add(w.slice(i, i + 3).join(' ')); return s; };
const same = (a, b) => { const x = grams(a), y = grams(b); let n = 0; x.forEach(g => y.has(g) && n++); return x.size && y.size ? 2 * n / (x.size + y.size) : 0; };
const checkEmail = (l, subject, body) => { const w = body.split(/\s+/).length, all = subject + ' ' + body, has = n => new RegExp(`\\$\\s?${n}\\b`).test(body.replace(/,/g, ''));
  if (l.language !== 'Japanese' && (w < 20 || w > 190)) return ['error', 'The email was too short or too long']; if (subject.length < 3 || subject.length > 90) return ['error', 'The email subject had a bad length'];
  if (!all.toLowerCase().includes(l.name.toLowerCase())) return ['error', 'The company name was missing from the email']; if (!has(l.price) || !has(l.monthly)) return ['error', "The prices in the email were not the CEO's prices"];
  if (/guarantee|garanti|garantiz|100 ?%|#1\b|number one|double your|triple your|\[[^\]]{2,40}\]/i.test(all)) return ['error', 'The email had a guarantee, an exaggeration or a placeholder']; if (/https?:\/\/|www\./.test(body)) return ['error', 'The email had a link that nobody checked'];
  if (!demo && D.leads.filter(o => o !== l && o.body && o.language === l.language).slice(0, 25).some(o => same(body.replaceAll(l.name, ''), o.body.replaceAll(o.name, '')) > .85)) return ['spam', "The email was a copy of another company's email"]; };
const emailStep = async l => { let fix = '', bad, r, subject, body; const S = assign('sales'), Q = assign('qa'); l.by = {...l.by, sales: S};
  for (let k = 0; k < 2; k++) { say(S, k ? `Correcting the email for ${l.name}` : `Writing to ${l.name} in ${l.language}`);
    r = await ask('email', l, persona(S) + `Write a short first email in ${l.language} from NAVY to this business. 70 to 130 words, polite, plain text, no links, no signature (it is added later).\nFacts you may use, and nothing else: ${facts(l)}\nIf a fact says no website is listed on OpenStreetMap, say exactly that; do not claim that they have no website.\nSay in one sentence how a clearer website could help this kind of business, without promising results.\nOffer: a new website for $${l.price} and optional monthly care for $${l.monthly} per month. Write the amounts exactly like that, in USD.\nEnd with one simple question they can answer by reply. ${fix}\nAnswer in JSON: {"subject": text, "body": text with line breaks, "english_summary": one English sentence for the founder}`);
    subject = String(r.subject || '').replace(/\s+/g, ' ').trim(); body = String(r.body || '').trim(); rest(S, `Email for ${l.name} is written`); say(Q, `Checking the email for ${l.name}`); bad = checkEmail(l, subject, body);
    if (!bad) { const q = await ask('check', l, persona(Q) + `Compare this email with the facts. Refuse it only for a real problem: a claim about the business that is not in the facts, a false promise, rude tone, or a wrong language (${l.language} expected).\nFacts: ${facts(l)}\nPrice $${l.price}, monthly $${l.monthly} (both correct).\nEmail subject: ${subject}\nEmail: ${body}\nAnswer in JSON: {"ok": true or false, "invented": true or false, "problem": short English sentence or ""}`); if (q.ok !== true) bad = [q.invented === true ? 'spam' : 'error', String(q.problem || 'Quality control refused the email').slice(0, 160)]; }
    if (!bad) break; award(bad[0], bad[1], S); rest(Q, `Refused: ${bad[1]}`); fix = `Your last version was refused: ${bad[1]}. Correct it.`; }
  if (bad) { Object.assign(l, {status: 'rejected', note: bad[1]}); return save(); }
  rest(Q, `Email for ${l.name} is correct`); say('ceo', `Approving the offer for ${l.name}`); Object.assign(l, {subject, body, summary: String(r.english_summary || '').slice(0, 300), status: 'ready', note: ''}); rest('ceo', `Offer for ${l.name} is approved`); };
const careStep = async l => { const R = assign('care'); say(R, `Preparing the next message for ${l.name}`); const r = await ask('next', l, persona(R) + `This business said yes to a new website. Write a short, warm reply in ${l.language}, 50 to 110 words, plain text, no links, no signature.\nFacts: ${facts(l)}\nSay: the price is $${l.price}, work starts when the deposit of $${Math.round(l.price * C.DEPOSIT)} is received, and ask for opening hours, photos and the services to show first. Promise nothing else.\nAnswer in JSON: {"subject": text, "body": text with line breaks}`); l.next = {subject: String(r.subject || '').slice(0, 120), body: String(r.body || '').slice(0, 2000)}; (l.by ||= {}).care = R; rest(R, `Message for ${l.name} is ready to copy`); };
const buildStep = async p => { const l = lead(p.lead_id), B = p.by = {writer: assign('writer'), designer: assign('designer'), developer: assign('developer'), qa: assign('qa')}; say(B.writer, `Writing the website texts for ${l.name}`);
  const copy = await ask('copy', l, persona(B.writer) + `Write the texts of a one-page website in ${l.language} for this client.\nFacts: ${facts(l)}\nNever invent years, awards, reviews, prices, dishes, staff names or opening hours. Write about what this kind of business offers in general terms, and list what must be asked.\nAnswer in JSON: {"headline": max 8 words, "intro": 1-2 sentences, "description": max 150 characters for search engines, "button": 1-3 words, "sections": [3 to 4 objects {"title": text, "text": 2-4 sentences}], "ask_client": [4 to 6 short questions in English]}`);
  copy.sections = (Array.isArray(copy.sections) ? copy.sections : []).filter(x => x?.title && x?.text).slice(0, 5); copy.ask_client = Array.isArray(copy.ask_client) ? copy.ask_client : [];
  rest(B.writer, `Texts for ${l.name} are done`); say(B.designer, `Choosing the look for ${l.name}`); const d = look(await ask('look', l, persona(B.designer) + `Choose a look that fits this business. Facts: ${facts(l)}\nAnswer in JSON: {"style": "modern" or "classic", "main": dark or strong hex colour, "background": very light hex colour}`));
  rest(B.designer, `Look for ${l.name} is ready`); say(B.developer, `Building the website of ${l.name}`); await task(); const html = page(l, copy, d), bad = []; rest(B.developer, `Draft for ${l.name} is built`); say(B.qa, `Checking the website of ${l.name}`); await task();
  if (/lorem ipsum|\[[^\]]{2,40}\]|TODO|XXX/i.test(html)) bad.push('Placeholder text was left in the website'); if (copy.sections.length < 2) bad.push('The website has fewer than two sections'); if (!copy.description) bad.push('The search description of the website is empty');
  if (bad.length) { bad.forEach(b => award('error', b, B.writer)); p.note = 'Next shift will redo it: ' + bad.join('; '); rest(B.qa, `Website of ${l.name} goes back`); } else { Object.assign(p, {status: 'review', copy, look: d, note: ''}); rest(B.qa, `Draft for ${l.name} passed the checks`); } };
const shift = async () => { working = true; stopping = false; let msg = 'Shift finished';
  try { say('ceo', 'Planning the shift'); await task(); rest('ceo', 'The plan is ready'); const sum = j => crew(j).reduce((a, s) => a + C.BATCH[s.rank], 0), todo = () => D.leads.filter(l => ['found', 'priced'].includes(l.status));
    await Promise.all([pool(D.projects.filter(p => p.status === 'building'), 2, buildStep), pool(D.leads.filter(l => l.status === 'interested' && !l.next), 1, careStep), (async () => {
      const room = Math.min(sum('researcher'), sum('sales')) - todo().length; if (room > 0 && !stopping) { const R = crew('researcher'); await Promise.all(R.map(async (s, i) => { const n = Math.floor(room / R.length) + (i < room % R.length ? 1 : 0); if (n) { say(s.role, 'Opening the business map'); await wait(i * (quick ? 0 : 1200)); rest(s.role, await find(n, s.role)); } })); }
      await pool(todo().reverse().slice(0, sum('sales')), 3, async l => { if (l.status === 'found') await priceStep(l); await emailStep(l); }); })()]);
    say('accountant', 'Checking the payments'); await task(); rest('accountant', 'Accounts are up to date'); if (stopping) msg = 'Shift stopped by the founder';
  } catch (x) { msg = x instanceof AIStop ? x.message : 'The shift stopped because of a problem. Start it again.'; if (!(x instanceof AIStop)) console.error(x); }
  if (!D.cast) { D.cast = 1; Object.keys(C.TEAM).forEach((role, i) => { const s = who(role); if (s && s.gen === 1) s.name = C.NAMES[i]; else if (!s) D.staff.push({role, name: C.NAMES[i], rank: 0, points: 0, gen: 1, lessons: [], status: 'Ready to work', busy: 0}); }); } Object.keys(C.TEAM).forEach(role => { if (!who(role)) { const taken = [...D.staff, ...D.former].map(x => x.name); D.staff.push({role, name: C.NAMES.find(n => !taken.includes(n)) || role, rank: 0, points: 0, gen: 1, lessons: [], status: 'Ready to work', busy: 0}); } }); D.staff.forEach(s => { if (s.busy) Object.assign(s, {busy: 0, status: 'Ready for the next task'}); }); D.last = {at: now(), text: msg}; say('ceo', msg, 0); working = stopping = false; };

/* client website, brief, invoice */
const HEX = /^#[0-9a-f]{6}$/i, rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const dark = h => { let c = rgb(h); const lum = () => { const v = c.map(x => (x /= 255) <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; }; while (1.05 / (lum() + .05) < 5) c = c.map(x => Math.floor(x * .9)); return '#' + c.map(x => x.toString(16).padStart(2, '0')).join(''); };
const look = d => ({main: HEX.test(d.main) ? dark(d.main) : '#1f4d46', soft: HEX.test(d.background) && Math.min(...rgb(d.background)) >= 215 ? d.background : '#f4f7f6', font: d.style === 'classic' ? "Georgia, 'Times New Roman', serif" : "'Segoe UI', system-ui, sans-serif", radius: d.style === 'classic' ? '2px' : '14px'});
const page = (l, c, d) => { const tel = (l.phone || '').replace(/[^\d+]/g, ''), lang = {French: 'fr', Spanish: 'es', Portuguese: 'pt', Japanese: 'ja', Korean: 'ko'}[l.language] || 'en'; return `<!DOCTYPE html>
<html lang="${lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(l.name)} - ${esc(l.city)}</title><meta name="description" content="${esc(c.description)}">
<style>*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;font:18px/1.65 ${d.font};color:#1c2422;background:#fff}header{background:${d.main};color:#fff;padding:22px max(5vw,18px) clamp(56px,11vw,130px)}nav{display:flex;flex-wrap:wrap;gap:8px 24px;align-items:center}nav b{font-size:21px;margin-right:auto}nav a{color:#fff;text-decoration:none;font-size:16px;padding:8px 0}h1{font-size:clamp(36px,7vw,74px);line-height:1.05;max-width:14ch;margin:clamp(48px,9vw,110px) 0 18px}header p{max-width:52ch;margin:0 0 30px}.b{display:inline-block;background:#fff;color:${d.main};padding:14px 28px;border-radius:${d.radius};text-decoration:none;font-weight:600}section{padding:clamp(40px,7vw,88px) max(5vw,18px)}section:nth-of-type(even){background:${d.soft}}section div{max-width:1080px;margin:auto;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:12px 48px}h2{font-size:clamp(26px,4vw,40px);line-height:1.15;margin:0;color:${d.main}}section p{margin:0;max-width:60ch;white-space:pre-line}footer{background:${d.main};color:#fff;padding:36px max(5vw,18px)}</style></head>
<body><header><nav><b>${esc(l.name)}</b>${c.sections.map((x, i) => `<a href="#s${i}">${esc(x.title)}</a>`).join('')}</nav><h1>${esc(c.headline || l.name)}</h1><p>${esc(c.intro)}</p><a class="b" href="${tel ? 'tel:' + tel : 'mailto:' + esc(l.email)}">${esc(c.button || 'Contact')}</a></header>
<main>${c.sections.map((x, i) => `<section id="s${i}"><div><h2>${esc(x.title)}</h2><p>${esc(x.text)}</p></div></section>`).join('')}</main><footer><strong>${esc(l.name)}</strong><br>${[l.city, l.phone, l.email].filter(Boolean).map(esc).join(' &middot; ')}</footer></body></html>`; };
const brief = pid => { const p = proj(pid), l = lead(p.lead_id), {copy: c, look: d} = p; return `# Website brief: ${l.name}

Build the final one-page website for this paying client as one HTML file.

## Facts (use only these, invent nothing)
- Business: ${l.name} (${C.SECTORS[l.sector].name})
- City: ${l.city}, ${C.MARKETS[l.market].name}
- Phone: ${l.phone || 'to confirm'}
- Email: ${l.email}
- Language of the site: ${l.language}

## Still to ask the client
${c.ask_client.map(x => '- ' + x).join('\n')}

## Look
- Main colour ${d.main}, soft background ${d.soft}, font ${d.font}

## Approved texts
${JSON.stringify(c, null, 2)}

## Rules
- Responsive, fast, readable on a 360px phone, visible keyboard focus.
- No invented reviews, awards, numbers, prices or opening hours.
- Clear call and email buttons. Page title and description for search engines.`; };
const invoice = y => { const l = lead(proj(y.project_id).lead_id), what = {deposit: 'Website design: deposit (50%)', balance: 'Website design: balance', monthly: 'Monthly website care'}[y.kind], pp = /^https:\/\//.test(cfg.paypal) ? `<p>PayPal: <a href="${esc(cfg.paypal)}">${esc(cfg.paypal)}</a></p>` : '';
  return `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>${y.invoice}</title><style>body{font:16px/1.6 'Segoe UI',sans-serif;max-width:720px;margin:48px auto;padding:0 20px;color:#10213f}h1{font-size:34px;margin:0}table{width:100%;border-collapse:collapse;margin:32px 0}td,th{text-align:left;padding:12px 0;border-bottom:1px solid #ccd5e2}td:last-child,th:last-child{text-align:right}</style></head><body><h1>NAVY</h1><p>${esc(cfg.founder)}, founder<br>${esc(cfg.address)}</p><h2>${y.invoice}</h2><p>Date: ${y.at.slice(0, 10)}<br>Client: ${esc(l.name)}, ${esc(l.city)}, ${C.MARKETS[l.market].name}</p><table><tr><th>Service</th><th>Amount</th></tr><tr><td>${what}</td><td>${usd(y.amount)}</td></tr><tr><th>Total</th><th>${usd(y.amount)}</th></tr></table>${pp}</body></html>`; };

/* the founder's buttons */
const footer = lang => `${cfg.founder}, founder of NAVY\n${cfg.address || '(your postal address, from Settings)'}\n\n${C.FOOT[lang] || C.FOOT.English}`;
const openMarket = m => C.MARKETS[m].mail === 'open' || D.rules.includes(m), sentToday = () => D.leads.filter(l => l.sent_at?.startsWith(today())).length;
const blocked = l => D.optouts.includes(l.email) ? 'This company asked not to be contacted.' : !openMarket(l.market) ? `Check the email rules of ${C.MARKETS[l.market].name} first (Markets page).` : !cfg.address ? 'Write your postal address in Settings first.' : sentToday() >= CAP ? `${CAP} emails are already sent today. Continue tomorrow.` : null;
const gmail = l => 'https://mail.google.com/mail/?view=cm&fs=1&' + new URLSearchParams({to: l.email, su: l.subject, body: l.body + '\n\n' + footer(l.language)}).toString().replace(/\+/g, '%20');
const step = (i, from, to, extra = {}) => { const l = lead(i); if (!l || !from.includes(l.status)) return null; Object.assign(l, {status: to, note: ''}, extra); return l; }, NO = [0, 'Not possible at this step.'];
const pay = (p, kind, amount) => { const l = lead(p.lead_id), y = {id: id(), project_id: p.id, kind, amount, at: now(), invoice: `NAVY-${new Date().getFullYear()}-${String(D.payments.length + 1).padStart(3, '0')}`}; D.payments.unshift(y); award('paid', `Payment #${y.id} from ${l.name}`); say('accountant', `Recorded ${usd(amount)} from ${l.name}`, 0); };
const paid = p => D.payments.filter(y => y.project_id === p.id && y.kind !== 'monthly').reduce((a, y) => a + y.amount, 0), monthPaid = p => D.payments.some(y => y.project_id === p.id && y.kind === 'monthly' && y.at.startsWith(today().slice(0, 7)));
const toggle = (a, k) => a.includes(k) ? a.filter(x => x !== k) : [...a, k];
const DO = {
  start: () => working ? [0, 'The team is already working.'] : (shift(), [1, 'The shift has started.']), stop: () => (stopping = true, [1, 'The team stops after the current task.']),
  auto: () => { D.auto = !D.auto; D.autoLast = 0; return [1, D.auto ? 'Auto is on while this page stays open.' : 'Auto is off.']; }, promote, fire,
  approve: i => demo && step(i, ['ready'], 'sent', {sent_at: now()}) ? [1, 'Demo: marked as sent. No real email left.'] : [0, lead(i) && blocked(lead(i)) || NO[1]],
  approve_all: () => { const r = D.leads.filter(l => l.status === 'ready'); return demo ? (r.forEach(l => DO.approve(l.id)), [1, `${r.length} approved.`]) : NO; },
  reject: i => step(i, ['ready'], 'rejected') ? [1, 'Email refused.'] : NO, manual: i => step(i, ['ready'], 'sent', {sent_at: now()}) ? [1, 'Marked as contacted.'] : NO,
  interested: i => { const l = step(i, ['sent', 'replied'], 'interested'); if (!l) return NO; award('interested', `${l.name} is interested (#${i})`, null, l.by); return [1, `${l.name} is interested. Agree on the price with them, then ask for the deposit.`]; },
  declined: i => step(i, ['sent', 'replied', 'interested'], 'declined') ? [1, 'Marked as not interested.'] : NO, optout: i => { const l = step(i, ['sent', 'replied'], 'optout'); if (!l) return NO; D.optouts.push(l.email); return [1, 'Removed for good. The team will never write to them again.']; },
  price_up: i => lead(i)?.status === 'interested' ? (lead(i).price += 10, [1, '']) : NO, price_down: i => lead(i)?.status === 'interested' ? (lead(i).price = Math.max(50, lead(i).price - 10), [1, '']) : NO,
  deposit: i => { const l = step(i, ['interested'], 'won'); if (!l) return NO; const p = {id: id(), lead_id: i, status: 'building', price: l.price, monthly: l.monthly, sub_active: 0, note: '', created: now()}; D.projects.unshift(p); pay(p, 'deposit', Math.round(l.price * C.DEPOSIT)); award('won', `${l.name} became a client (#${i})`, null, l.by); return [1, `${l.name} is a client! The team builds the website at the next shift.`]; },
  redo: i => proj(i)?.status === 'review' ? (proj(i).status = 'building', [1, 'The team makes a new draft at the next shift.']) : NO, deliver: i => { const p = proj(i); if (p?.status !== 'review') return NO; p.status = 'delivered'; award('delivered', `Website of ${lead(p.lead_id).name} delivered (#${i})`, null, p.by); return [1, 'Delivered. The balance is now due.']; },
  balance: i => { const p = proj(i); if (p?.status !== 'delivered' || paid(p) >= p.price) return NO; pay(p, 'balance', p.price - paid(p)); return [1, 'Balance recorded.']; }, care: i => { const p = proj(i); if (p?.status !== 'delivered') return NO; p.sub_active = p.sub_active ? 0 : 1; return [1, p.sub_active ? 'Monthly care is active.' : 'Monthly care stopped.']; },
  monthly: i => { const p = proj(i); if (!p?.sub_active || monthPaid(p)) return NO; pay(p, 'monthly', p.monthly); return [1, 'Monthly payment recorded.']; },
  undo_payment: i => { const y = D.payments[0]; if (y?.id !== i) return [0, 'Only the newest payment can be undone.']; const p = proj(y.project_id), l = lead(p.lead_id); if (y.kind === 'deposit') { if (p.status !== 'building' || working) return [0, 'The website is already being built, so the deposit stays.']; D.projects = D.projects.filter(x => x !== p); l.status = 'interested'; revoke(`${l.name} became a client (#${l.id})`); } revoke(`Payment #${y.id} from ${l.name}`); D.payments.shift(); return [1, 'Payment undone.']; },
  market: k => { D.markets = toggle(D.markets, k); return [1, `${C.MARKETS[k].name} is ${D.markets.includes(k) ? 'on' : 'off'}.`]; }, rules: k => { D.rules = toggle(D.rules, k); return [1, D.rules.includes(k) ? 'Emails are unlocked for this market.' : 'Emails are locked again.']; },
  look: ({role, look}) => { const s = who(role); if (!s) return NO; s.look = look ? Object.fromEntries(Object.entries(look).filter(([, v]) => ['string', 'number', 'boolean'].includes(typeof v))) : null; return [1, '']; }, desk: ({role, items}) => { const s = who(role); if (s) s.desk = items; else if (['boss', 'bar', 'table'].includes(role)) ((D.place ||= {}).desks ||= {})[role] = items; else return NO; return [1, '']; }, room: r => { (D.place ||= {}).room = Object.fromEntries(Object.entries(r).filter(([, v]) => ['boolean', 'string'].includes(typeof v))); return [1, '']; }, caught: () => { const c = D.caught?.day === today() ? D.caught : {day: today(), n: 0}; c.n++; D.caught = c; return [1, '']; },
  reset_demo: () => { if (!demo || working) return [0, 'Wait until the shift ends.']; D = fresh(); seed(); return [1, 'The demo office is new again.']; }, forget_key: () => { if (working) return [0, 'Stop the team first.']; cfg.key = ''; write(SET, cfg); boot(); return [1, 'The key is removed from this browser.']; }
};
const seed = () => { quick = true; for (let i = 0; i < 7; i++) { const l = addFake(i); Object.assign(l, fakeAsk('price', l)); l.price = Math.round(l.price / 10) * 10; const m = fakeAsk('email', l); Object.assign(l, {subject: m.subject, body: m.body, summary: m.english_summary, status: i < 5 ? 'sent' : 'ready', sent_at: i < 5 ? now() : null}); }
  const [a, b, , c] = [...D.leads].reverse(); Object.assign(c, {status: 'replied', reply: 'Hello, yes, please send us an example.', reply_at: now()}); [a, b].forEach(l => { DO.interested(l.id); DO.deposit(l.id); }); const p = D.projects.find(p => p.lead_id === a.id); Object.assign(p, {status: 'review', copy: fakeAsk('copy', a), look: look(fakeAsk('look', a))});
  D.staff.forEach((s, i) => { if (s.role !== 'ceo') s.points = 20 + (i * 37) % 75; }); Object.entries({sales: 140, researcher: 128, writer: 64, designer: 92, developer: 71, qa: 88, accountant: 40, ceo: 420}).forEach(([r, n]) => who(r).points = n); award('error', 'The email had a link that nobody checked', 'sales'); D.staff.forEach(s => s.status = 'Ready to work'); quick = false; save(); };
const boot = () => { demo = !cfg.key; D = read(store(), null); if (!D || D.v !== 1) { D = fresh(); if (demo) seed(); else save(); } if (!D.cast) { D.cast = 1; Object.keys(C.TEAM).forEach((role, i) => { const s = who(role); if (s && s.gen === 1) s.name = C.NAMES[i]; else if (!s) D.staff.push({role, name: C.NAMES[i], rank: 0, points: 0, gen: 1, lessons: [], status: 'Ready to work', busy: 0}); }); } Object.keys(C.TEAM).forEach(role => { if (!who(role)) { const taken = [...D.staff, ...D.former].map(x => x.name); D.staff.push({role, name: C.NAMES.find(n => !taken.includes(n)) || role, rank: 0, points: 0, gen: 1, lessons: [], status: 'Ready to work', busy: 0}); } }); D.staff.forEach(s => { if (s.busy) Object.assign(s, {busy: 0, status: 'Ready to work'}); }); };

window.NAVY_WEB = {
  brief, desk: r => who(r) ? who(r).desk : D.place?.desks?.[r], room: () => D.place?.room, caughtToday: () => D.caught?.day === today() ? D.caught.n : 0, founder: () => cfg.founder,
  async do(a, i) { const f = Object.hasOwn(DO, a) && DO[a]; const [ok, msg] = f ? f(i) : [0, 'Unknown action.']; return {ok: !!ok, msg: save() ? msg : 'This browser could not save. Its storage may be full or blocked.'}; },
  open(what) { const [k, i] = what.split(':'), p = proj(+i), html = k === 'draft' ? page(lead(p.lead_id), p.copy, p.look) : invoice(D.payments.find(y => y.id === +i)), u = URL.createObjectURL(new Blob([html], {type: 'text/html'})), a = document.createElement('a'); a.href = u; a.target = '_blank'; a.click(); setTimeout(() => URL.revokeObjectURL(u), 60000); },
  export() { const a = document.createElement('a'), u = URL.createObjectURL(new Blob([JSON.stringify({navy: 1, demo, data: D})], {type: 'application/json'})); a.href = u; a.download = `navy-backup-${today()}.json`; a.click(); setTimeout(() => URL.revokeObjectURL(u), 9000); },
  async set(k, el) {
    if (k === 'import') { const f = el.files[0]; el.value = ''; if (!f) return; if (working) return 'Stop the team first.'; try { const b = JSON.parse(await f.text()); if (b.navy !== 1 || b.data?.v !== 1 || !['staff', 'leads', 'projects', 'payments', 'points', 'activity', 'former'].every(x => Array.isArray(b.data[x]))) throw 0; if (b.demo !== demo) return b.demo ? 'This is a demo backup. It opens only in the demo office.' : 'Add your AI key first, then restore this backup.'; for (const x of ['leads', 'projects', 'payments']) b.data[x].forEach(o => { o.id = +o.id; }); D = b.data; save(); return 'Backup restored.'; } catch { return 'This file is not a NAVY backup.'; } }
    if (!['key', 'model', 'address', 'founder', 'paypal'].includes(k)) return; const v = el.value.trim(); if (k === 'key') { if (!v) return; if (working) return 'Stop the team first.'; }
    cfg[k] = v || {founder: 'Hind', model: 'gemini-3.5-flash-lite'}[k] || ''; if (!write(SET, cfg)) return 'This browser could not save.'; if (k === 'key') { el.value = ''; boot(); return 'Key saved in this browser. The real office is open.'; } return 'Saved.'; },
  settings(e, btn) { const f = (k, t, x, a = '') => `<label for="f-${k}">${t}<small>${x}</small><input id="f-${k}" data-set="${k}" value="${k === 'key' ? '' : e(cfg[k])}" ${a}></label>`;
    return `<div class="wrap cols"><section><h2>Start the real company</h2><p class="m" style="margin-bottom:18px">Do this on your own computer or phone, never on a shared one. Everything stays in this browser.</p>
${f('key', cfg.key ? 'Gemini key (saved)' : 'Gemini key', 'Free at aistudio.google.com/apikey', `type="password" autocomplete="off" placeholder="${cfg.key ? 'Paste a new key to change it' : 'Paste your key'}"`)}${f('model', 'Gemini model', 'Change it only if Google retires this one')}${f('founder', 'Your name', 'Signs every email')}${f('address', 'Postal address', 'Printed at the bottom of every email', 'autocomplete="street-address"')}${f('paypal', 'PayPal.me link', 'Printed on invoices', 'type="url" placeholder="https://paypal.me/"')}
${cfg.key ? btn('Remove the key', 'forget_key', '', 'bad', 1) : ''}</section><section><h2>Backup</h2><p class="m" style="margin-bottom:14px">Clearing the browser deletes the office. Save a backup file often. The key is not in it.</p><div class="acts"><button data-export>Save backup</button>${demo ? btn('Reset demo', 'reset_demo', '', '', 1) : ''}</div><label for="f-import" style="margin-top:20px">Restore a backup<input id="f-import" data-set="import" type="file" accept=".json,application/json"></label>
<h2 style="margin:26px 0 8px">Sending emails</h2><p class="m">Open in Gmail prepares the message with the address and the text. You press Send there, then come back and press I sent it. At most ${CAP} a day.</p></section></div>`; },
  state() {
    const months = [], d = new Date(); for (let i = 5; i >= 0; i--) { const k = today(new Date(d.getFullYear(), d.getMonth() - i, 1)).slice(0, 7); months.push({month: k, total: D.payments.filter(y => y.at.startsWith(k)).reduce((a, y) => a + y.amount, 0)}); }
    const n = (k, v, st) => D.leads.filter(l => l[k] === v && st.includes(l.status)).length, YES = ['interested', 'won'];
    return {demo, founder: cfg.founder, working, stopping, auto: D.auto, auto_hours: 4, last_shift: D.last, former: D.former, activity: D.activity, months,
      staff: D.staff.map(s => ({...s, title: C.TEAM[s.role].title, sex: C.WOMEN.includes(s.name) ? 'f' : 'm', duty: C.TEAM[s.role].duty, rank_name: C.RANKS[s.rank], next: s.rank < 3 ? C.THRESHOLDS[s.rank + 1] : null, advice: advice(s), log: logOf(s).slice(0, 8)})),
      leads: D.leads.map(l => { const b = demo || l.status !== 'ready' ? null : blocked(l); return {...l, issues: JSON.stringify(l.issues), sector_name: C.SECTORS[l.sector].name, country: C.MARKETS[l.market].name, footer: footer(l.language), blocked: b, gmail: !demo && l.status === 'ready' && !b ? gmail(l) : null}; }),
      sectors: Object.entries(C.SECTORS).map(([k, s]) => ({key: k, name: s.name, found: D.leads.filter(l => l.sector === k).length, contacted: n('sector', k, CONTACTED), convinced: n('sector', k, YES), working: D.projects.filter(p => lead(p.lead_id).sector === k && (p.status !== 'delivered' || p.sub_active)).length})),
      projects: D.projects.map(p => { const l = lead(p.lead_id); return {...p, name: l.name, city: l.city, country: C.MARKETS[l.market].name, paid: paid(p), draft: !!p.copy, final: false, folder: '', month_paid: monthPaid(p)}; }), payments: D.payments.map(y => ({...y, folder: '', name: lead(proj(y.project_id).lead_id).name})),
      markets: Object.entries(C.MARKETS).map(([k, m]) => ({key: k, name: m.name, region: m.region, lang: m.lang, on: D.markets.includes(k), open: m.mail === 'open', ok: D.rules.includes(k), price: m.price, monthly: m.monthly, contacted: n('market', k, CONTACTED)})),
      ranks: C.RANKS.map((name, i) => ({name, points: C.THRESHOLDS[i], batch: C.BATCH[i]})), rules: Object.values(C.POINTS).map(r => typeof r.who === 'number' ? {label: r.label, points: r.who, who: 'Whoever made it'} : {label: r.label, points: Math.max(...Object.values(r.who)), who: Object.keys(r.who).map(x => C.TEAM[x].title).join(', ')}),
      totals: {contacted: D.leads.filter(l => CONTACTED.includes(l.status)).length, convinced: D.leads.filter(l => YES.includes(l.status)).length, month: months[5].total, all: D.payments.reduce((a, y) => a + y.amount, 0), due: D.projects.reduce((a, p) => a + p.price - paid(p), 0), recurring: D.projects.reduce((a, p) => a + (p.sub_active ? p.monthly : 0), 0)},
      mail: {today: sentToday(), cap: CAP}, ai: demo ? [] : [{name: 'gemini', used: used(), limit: AI_LIMIT}], paypal: !!cfg.paypal};
  }
};
boot();
setInterval(() => { if (D.auto && !working && Date.now() - D.autoLast > 4 * 36e5) { D.autoLast = Date.now(); shift(); } }, 15000);
}
