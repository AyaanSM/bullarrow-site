// My Stocks around what changed: Overview and Changes on Portfolio and Watchlist, and Waiting For on the Watchlist. my_stocks_view.py draws the places
// and gives the visitor's own list. The server says what changed at each company (fast_site/own_changes.js). Nothing here leaves the browser but tickers.

(() => {
  const all = (find, from = document) => [...from.querySelectorAll(find)], $ = (find, from = document) => from.querySelector(find);
  const safe = (text) => String(text ?? '').replace(/[&<>"']/g, (letter) => `&#${letter.charCodeAt(0)};`);
  const PHONE = matchMedia('(max-width: 800px)');
  const WAY = { W: 'Worse', M: 'Mixed', B: 'Better', N: 'Neutral', '': 'Nothing Found' }, ORDER = ['W', 'M', 'B', 'N', ''], GOT = { W: 'Got Worse', M: 'Mixed', B: 'Got Better', N: 'Neutral', '': 'Nothing Found' };
  const ROWS = 8, LINES = 60, EVENING = 23 * 3600e3; // a day's filings are on the site from its evening on
  const S = { at: '', who: '', way: '', kind: 'All', rows: false, lines: false, measure: 'pe', limit: { pe: 20, growth: 20, price: 100 }, pick: '' };

  const whole = (value) => Math.round(Math.abs(value)).toLocaleString('en-US'), money = (value) => `$${whole(value)}`, signed = (value) => `${value < 0 ? '−' : '+'}${money(value)}`;
  const percent = (value, digits = 1) => `${value < 0 ? '−' : '+'}${(100 * Math.abs(value)).toFixed(digits)}%`, tone = (value) => (Math.abs(value) < .00005 ? '' : value < 0 ? 'dn' : 'up');
  const part = (share) => (share < .005 ? 'under 1%' : `${Math.round(100 * share)}%`), cents = (value) => `$${value.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  const dated = (day, month = 'short') => new Date(day).toLocaleDateString('en-US', { month, day: 'numeric', timeZone: 'UTC' });
  const logo = (ticker) => `<i class="lg">${safe(ticker[0])}<img src="/logos/${encodeURIComponent(ticker.replace(/[^A-Za-z0-9.-]/g, '_'))}.webp" alt="" loading="lazy"></i>`;
  const tag = (state) => `<span class="tg s${state || '0'}">${WAY[state]}</span>`;
  const link = (to, text, label) => `<a href="${safe(to)}" target="_blank" rel="noopener"${label ? ` aria-label="${safe(label)}"` : ''}>${text}</a>`;
  const proof = (address) => `https://www.sec.gov/Archives/edgar/data/${address}`;

  // ---------------------------------------------------------------- what the server says

  let asked = null, answer = null;
  function ask(names) {
    const key = names.join(), day = new Date().toISOString().slice(0, 13), kept = 'offherd:own-changes';
    if (asked === key && answer) return answer;
    asked = key;
    try { const old = JSON.parse(sessionStorage.getItem(kept)); if (old?.key === key && old.day === day) return (answer = Promise.resolve(old.found)); } catch { /* ask */ }
    answer = fetch('/ownchanges/ask', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ names }) }).then(async (got) => {
      if (!got.ok) throw Object.assign(new Error(got.status), { status: got.status });
      const found = await got.json();
      try { sessionStorage.setItem(kept, JSON.stringify({ key, day, found })); } catch { /* asked again next time */ }
      return found;
    });
    answer.catch(() => { asked = null; });
    return answer;
  }

  // ---------------------------------------------------------------- what the visitor waits for

  const WAITING = 'offherd:waiting', MOST = 50;
  const MEASURES = {
    pe: { name: 'Forward P/E', ask: 'Forward P/E under', of: (one) => one.pe, met: (value, limit) => value < limit, write: (value) => value.toFixed(1), say: (limit) => `Forward P/E under ${limit}`, none: 'No profit expected' },
    growth: { name: 'Sales Growth', ask: 'Sales grow over', unit: '%', over: true, of: (one) => (one.growth === null ? null : 100 * one.growth), met: (value, limit) => value > limit, write: (value) => `${value < 0 ? '−' : '+'}${Math.abs(value).toFixed(0)}%`, say: (limit) => `Sales grow over ${limit}%`, none: 'Not known' },
    price: { name: 'Price', ask: 'Price under $', of: (one) => one.p, met: (value, limit) => value < limit, write: cents, say: (limit) => `Price under $${limit}`, none: 'Not known' },
    cash: { name: 'Cash', say: () => 'Brings in more cash than it spends', none: 'Not known' },
    calm: { name: 'No Warning', say: () => 'No serious warning', none: 'Not checked' },
  };
  const limits = () => {
    try {
      const kept = JSON.parse(localStorage.getItem(WAITING)) ?? {};
      return Object.fromEntries(Object.entries(kept).filter(([ticker, one]) => /^[\w.^-]{1,24}$/.test(ticker) && Object.hasOwn(MEASURES, one?.[0]) && (!MEASURES[one[0]].of || Number.isFinite(one[1]))));
    } catch { return {}; }
  };
  const keep = (waiting) => { try { localStorage.setItem(WAITING, JSON.stringify(waiting)); } catch { /* a private window can refuse */ } };
  /** [words, what it is now, true, false or null when it can't be checked] */
  function state(one, [measure, limit], told) {
    const its = MEASURES[measure], words = its.say(limit);
    if (measure === 'cash') return one.cash === null ? [words, its.none, null] : [words, one.cash >= 0 ? `+$${one.cashText}` : `−$${one.cashText}`, one.cash > 0];
    if (measure === 'calm') {
      const its = told?.stocks[one.t], count = (its?.e ?? []).filter((each) => each[1] === 'Warning' && each[5] === 'W').length;
      return !its || its.u ? [words, 'Not checked', null] : [words, count ? `${count} open` : 'None found', !count];
    }
    const value = its.of(one);
    return value === null || value === undefined ? [words, its.none, null] : [words, its.write(value), its.met(value, limit)];
  }
  const met = (is) => `<span class="tg ${is ? 'sB' : 's0'}">${is === null ? 'Can’t Check' : is ? 'Met' : 'Not Yet'}</span>`;

  // ---------------------------------------------------------------- the parts of the page

  let last = null, own = null, told = null, failed = null, risks = null;
  const events = (one) => (told?.stocks[one.t]?.e ?? []).map(([day, kind, title, before, after, way, small, address]) => ({ one, day, kind, title, before, after, way, small, address }));
  const stateOf = (one) => told?.stocks[one.t]?.s ?? '', known = (one) => Boolean(told?.stocks[one.t]);
  const WEIGHT = { W: 0, B: 1, M: 2, N: 3 };
  // The first line of a company says why it has its label
  const leads = (one) => { const mine = stateOf(one); return events(one).sort((a, b) => (b.way === mine) - (a.way === mine) || WEIGHT[a.way] - WEIGHT[b.way] || (b.day > a.day ? 1 : -1)); };
  const isNew = (each) => last !== null && each.day && Date.parse(each.day) + EVENING > last;
  const fresh = (each) => (isNew(each) ? ' <i class="nw">New</i>' : '');
  const when = (each) => (each.day ? dated(each.day) : 'Now');
  const change = ({ before, after }) => (after || before ? `<span class="ba">${before ? `<s>${safe(before)}</s>${after ? '<i>→</i>' : ''}` : ''}${after ? `<b>${safe(after)}</b>` : ''}</span>` : '');
  const sorted = () => [...own.rows].sort((a, b) => ORDER.indexOf(stateOf(a)) - ORDER.indexOf(stateOf(b)) || (b.v ?? 0) - (a.v ?? 0));
  const filings = () => own.rows.reduce((sum, one) => sum + (told.stocks[one.t]?.o[0] ?? 0), 0);
  const WHY = { 401: '<a href="/account">Sign in</a> to see what changed at your companies.', 429: 'That was often today. What changed is here again tomorrow.' };
  const missing = () => (failed ? `<p class="m">${WHY[failed.status] ?? 'What changed didn’t load. <button type="button" data-again>Try Again</button>'}</p>` : '<p class="m">Loading what changed.</p>');

  function spark(one, wide, high, large) {
    const values = one.c ?? [];
    if (values.length < 5) return '<span></span>';
    const low = Math.min(...values), top = Math.max(...values), right = large ? 50 : 2, pad = large ? 12 : 3, x = (at) => 1 + at * (wide - right - 2) / (values.length - 1), y = (value) => pad + (top - value) / (top - low || 1) * (high - 2 * pad);
    const axis = large ? [top, low].map((value) => `<line x1="0" x2="${wide - right}" y1="${y(value)}" y2="${y(value)}"/><text x="${wide}" y="${y(value) + 4}" text-anchor="end">$${value < 10 ? value.toFixed(2) : Math.round(value).toLocaleString('en-US')}</text>`).join('') : '';
    return `<svg class="spk ${values.at(-1) < values[0] ? 'dn' : 'up'}" viewBox="0 0 ${wide} ${high}"${large ? '' : ` style="width:${wide}px"`} role="img" aria-label="${safe(one.n)}, past three months">${axis}<polyline points="${values.map((value, at) => `${x(at).toFixed(1)},${y(value).toFixed(1)}`).join(' ')}"/></svg>`;
  }

  const nothing = (one) => (one.k === 'fund' ? 'We don’t follow changes inside funds' : known(one) ? 'Nothing we follow has changed' : 'We don’t follow this one');
  function row(one) {
    const first = leads(one), lead = first[0], here = S.at === one.t, words = lead ? `<b>${safe(lead.title)}</b><small>${when(lead)}${first.length > 1 ? ` <u>+${first.length - 1} more</u>` : ''}</small>` : `<b class="m">${nothing(one)}</b>`;
    return own.page === 'portfolio'
      ? `<button type="button" class="cr" data-at="${safe(one.t)}" aria-pressed="${here}"><span class="w">${logo(one.t)}<span><b>${safe(one.n)}</b><small>${part(one.w)} of ${own.example ? 'the' : 'your'} money</small></span></span><span class="wt">${words}</span>${lead ? change(lead) || '<span></span>' : '<span></span>'}${tag(stateOf(one))}</button>`
      : `<button type="button" class="cr ws" data-at="${safe(one.t)}" aria-pressed="${here}"><span class="w">${logo(one.t)}<span><b>${safe(one.n)}</b><small>${one.p === null ? '' : cents(one.p)}${one.d === null ? '' : ` <em class="${tone(one.d)}">${percent(one.d)}</em>`}</small></span></span>${spark(one, 84, 34)}<span class="wt">${words}</span>${tag(stateOf(one))}</button>`;
  }

  // What a holding means for the visitor: past cases after such a warning, a fund's fee, or what they gained
  function mine(one) {
    const its = risks?.[one.t], past = its?.a;
    if (past && typeof past[1] === 'number') {
      const [line, more] = past[2], words = line.replace(/^\d+ of 100 /, '').replace(' This is about other companies, not a forecast for this one.', '');
      return `<div class="yo"><b>${past[1]} of 100</b><p>${safe(words)}</p><div class="hb"><i style="width:${past[1]}%"></i></div><small>${safe(more)} Not a forecast for ${safe(one.n)}.</small></div>`;
    }
    if (its?.f !== undefined) return `<div class="yo"><b>${money(its.f * one.v)} a year</b><p>is what this fund costs you: ${(100 * its.f).toFixed(2)}% of ${money(one.v)}.</p></div>`;
    return one.g === null ? `<div class="yo"><b>${money(one.v)}</b><p>is what you have here, ${part(one.w)} of your money.</p></div>`
      : `<div class="yo"><b class="${tone(one.g)}">${signed(one.g)}</b><p>is ${own.example ? 'the' : 'your'} ${one.g < 0 ? 'loss' : 'gain'} so far, ${percent(one.r)}. ${part(one.w)} of ${own.example ? 'the' : 'your'} money is here.</p></div>`;
  }
  const REASON = { Y: ['sB', 'Still True'], N: ['sW', 'No Longer True'], M: ['sM', 'Partly True'], X: ['sW', 'Not True'], '?': ['s0', 'Can’t Check'] };
  const reason = (ok) => `<span class="tg ${REASON[ok][0]}">${REASON[ok][1]}</span>`;
  const stock = (one) => `/stock/${encodeURIComponent(one.t)}`;
  const line = (each) => `<div><time>${when(each)}</time><span><b>${safe(each.title)}</b>${fresh(each)}${change(each) ? `<br>${change(each)}` : ''}${each.small ? `<small>${safe(each.small)}</small>` : ''}</span>${each.address ? link(proof(each.address), 'Filing', `Open the filing: ${each.title}`) : '<em>Analysts</em>'}</div>`;

  function panel(one) {
    const list = events(one).sort((a, b) => ((b.day || '9') > (a.day || '9') ? 1 : -1)), waiting = limits()[one.t], wait = waiting && state(one, waiting, told);
    const top = own.page === 'portfolio'
      ? `${mine(one)}${one.y ? `<div class="wy"><span>Why you bought it</span><b>${safe(one.y)}</b>${reason(one.ok)}</div>` : one.k === 'stock' && !own.example ? '<div class="wy"><span>Why you bought it</span><button type="button" class="ln" data-tab="Reasons">Add a Reason</button></div>' : ''}`
      : `<div class="wp"><b>${one.p === null ? '' : cents(one.p)}</b>${one.d === null ? '' : `<span>Today <em class="${tone(one.d)}">${percent(one.d, 2)}</em></span>`}${one.c.length > 4 ? `<span>3 Months <em class="${tone(one.c.at(-1) / one.c[0] - 1)}">${percent(one.c.at(-1) / one.c[0] - 1)}</em></span>` : ''}</div>${spark(one, 420, 120, true)}
        ${own.example ? '' : wait ? `<div class="wy"><span>You’re waiting for</span><b>${safe(wait[0])}</b><small>Now: ${safe(wait[1])}</small>${met(wait[2])}</div>` : '<div class="wy"><span>You’re waiting for</span><button type="button" class="ln" data-tab="Waiting For">Set a Condition</button></div>'}`;
    return `<section class="c pn"><div class="ph"><span class="w">${logo(one.t)}<h2>${safe(one.n)}</h2></span>${tag(stateOf(one))}</div>${top}
      ${list.length ? `<div class="tl">${list.map(line).join('')}</div>` : `<p class="m mt">${nothing(one)}${known(one) ? ' in the past three months' : ''}.</p>`}
      ${told?.stocks[one.t]?.u ? '<p class="m">Serious warnings couldn’t be checked for this company.</p>' : ''}
      <div class="nx"><span>${one.x ? `Next: <b>${one.e ? 'results around' : 'results on'} ${dated(one.x)}</b>` : ''}</span><span>${one.k === 'custom' ? '' : `<a href="/charts?symbol=${encodeURIComponent(one.t)}">Open Chart</a><a href="${stock(one)}">Open Stock Page</a>`}</span></div></section>`;
  }

  function title(rows) {
    const count = (state) => rows.filter((one) => stateOf(one) === state).length, [worse, mixed, better] = ['W', 'M', 'B'].map(count), of = own.example ? `of These ${rows.length}` : `of Your ${rows.length}`;
    if (rows.length === 1) return { W: 'It Got Worse', B: 'It Got Better', M: 'Good and Bad News' }[stateOf(rows[0])] ?? 'Nothing Big Changed';
    return worse ? `${worse} ${of} Got Worse` : better ? `${better} ${of} Got Better` : mixed ? `${mixed} ${of} ${mixed === 1 ? 'Is' : 'Are'} Mixed` : 'Nothing Big Changed';
  }

  function over() {
    const rows = sorted();
    if (!rows.some((one) => one.t === S.at)) S.at = '';
    if (!S.at || (told && !S.chosen)) S.at = rows[0].t;
    const at = rows.find((one) => one.t === S.at), money1 = own.page === 'portfolio', size = (list) => (money1 ? list.reduce((sum, one) => sum + one.v, 0) : list.length);
    const groups = ORDER.map((state) => [state, rows.filter((one) => stateOf(one) === state)]).filter(([, list]) => list.length && size(list) > 0);
    const shown = S.rows || rows.length <= ROWS + 1 ? rows : rows.slice(0, ROWS);
    const body = told ? `<div class="sb">${groups.map(([state, list]) => `<div class="p${state || '0'}" style="flex:${size(list)} 1 0"><i></i><b>${money1 ? money(size(list)) : list.length}</b><span>${GOT[state]}</span></div>`).join('')}</div>` : missing();
    const count = told ? own.rows.reduce((sum, one) => sum + events(one).length, 0) : 0;
    return `<div class="ov"><section class="c"><div class="hd"><h2 class="big1">${told ? title(rows) : 'What Changed'}</h2><span class="m">Past 3 months</span></div>${body}<div class="cl">${shown.map(row).join('')}</div>
      ${shown.length < rows.length ? `<button type="button" class="ln" data-rows>Show ${rows.length - shown.length} More</button>` : ''}
      ${told ? `<div class="ft"><span><b>${filings().toLocaleString('en-US')}</b> filings checked, <b>${count}</b> ${count === 1 ? 'change' : 'changes'} that matter</span>${own.example && own.page === 'watchlist' ? '' : '<button type="button" class="bt" data-tab="Changes">See All Changes</button>'}</div>` : ''}
      ${told?.more ? `<p class="m">${told.more} more need <a href="/account">a free account</a>.</p>` : ''}</section>${panel(at)}</div>`;
  }

  const card = (title, large, small, rows) => `<section class="c"><h3>${title}</h3>${large !== '' ? `<div class="big">${large}<small>${small}</small></div>` : ''}${/^<p/.test(rows) ? rows : `<div class="rs">${rows}</div>`}</section>`;
  const CARD = 6;
  function soon() {
    const list = own.soon, first = list[0];
    return first ? card('Coming Up', dated(first[1], 'long'), safe(`${own.rows.find((one) => one.t === first[0])?.n ?? first[0]}${/dividend/i.test(first[2]) ? ' pays' : /result/i.test(first[2]) ? ', results' : ''}`), list.slice(0, CARD).map(([ticker, day, text]) => `<div>${logo(ticker)}<span>${safe(text)}</span><b>${dated(day)}</b></div>`).join(''))
      : card('Coming Up', '', '', '<p class="m">No date is known yet.</p>');
  }

  function cards() {
    const rows = own.rows;
    if (own.page === 'watchlist') {
      const waiting = limits(), set = rows.filter((one) => waiting[one.t]).map((one) => [one, state(one, waiting[one.t], told)]).sort((a, b) => (b[1][2] === true) - (a[1][2] === true)), count = set.filter(([, its]) => its[2]).length;
      const cheap = rows.filter((one) => one.pe !== null).sort((a, b) => a.pe - b.pe), top = Math.max(...cheap.slice(0, CARD).map((one) => one.pe));
      return `<div class="three">${own.example ? '' : set.length ? card('What You’re Waiting For', count, `of ${set.length} met`, set.slice(0, CARD).map(([one, its]) => `<button type="button" data-tab="Waiting For">${logo(one.t)}<span>${safe(its[0])}</span>${met(its[2])}</button>`).join(''))
        : card('What You’re Waiting For', '', '', '<p class="m">Such as a forward P/E under 20 or a price under $100. You see here when it is met.</p><button type="button" class="bt" data-tab="Waiting For">Set a Condition</button>')}${soon()}
        ${cheap.length ? card('What $1 of Profit Costs', cents(cheap[0].pe), safe(`at ${cheap[0].n}, for next year`), cheap.slice(0, CARD).map((one) => `<div class="pe">${logo(one.t)}<span class="hb"><i style="width:${100 * one.pe / top}%"></i></span><b>${cents(one.pe)}</b></div>`).join('')) : ''}</div>`;
    }
    const why = rows.filter((one) => one.y), true1 = why.filter((one) => one.ok === 'Y').length, checked = why.filter((one) => 'NMY'.includes(one.ok || '-')).length, place = 'NXM?Y';
    const look = risks && rows.filter((one) => risks[one.t]).sort((a, b) => 'raun'.indexOf(risks[a.t].s[0]) - 'raun'.indexOf(risks[b.t].s[0]) || b.v - a.v), bad = look?.filter((one) => risks[one.t].s[0] === 'r') ?? [], amber = look?.filter((one) => risks[one.t].s[0] === 'a') ?? [], needs = bad.length ? bad : amber;
    return `<div class="three">${why.length ? card('Are Your Reasons Still True?', checked ? true1 : '', `of ${checked} still true`, why.sort((a, b) => place.indexOf(a.ok) - place.indexOf(b.ok)).slice(0, CARD).map((one) => `<button type="button" data-tab="Reasons">${logo(one.t)}<span>${safe(one.y)}</span>${reason(one.ok)}</button>`).join(''))
      : card('Are Your Reasons Still True?', '', '', '<p class="m">Say why you bought each stock. We check it with every yearly report.</p><button type="button" class="bt" data-tab="Reasons">Add a Reason</button>')}${soon()}
      ${look?.length ? card('Where the Risk Sits', needs.length ? part(needs.reduce((sum, one) => sum + one.w, 0)) : '0%', `of ${own.example ? 'the' : 'your'} money needs a look`, look.slice(0, CARD).map((one) => `<button type="button" data-tab="Risks">${logo(one.t)}<span>${safe(risks[one.t].s[1])}</span><span class="dt ${risks[one.t].s[0]}"></span></button>`).join('')) : ''}</div>`;
  }

  function changes() {
    if (!told) return `<section class="c"><h2 class="big1">What Changed</h2>${missing()}</section>`;
    const every = own.rows.flatMap(events), kinds = ['All', ...new Set(every.map((each) => each.kind))];
    if (!kinds.includes(S.kind)) S.kind = 'All';
    const list = every.filter((each) => (S.kind === 'All' || each.kind === S.kind) && (!S.who || each.one.t === S.who) && (!S.way || each.way === S.way)).sort((a, b) => ((b.day || '9') > (a.day || '9') ? 1 : -1));
    const shown = S.lines ? list : list.slice(0, LINES), portfolio = own.page === 'portfolio', left = ['Insider sales planned long before', 'Other reports of insiders', 'Notices before a sale', 'The rest: exhibits, repeats and routine forms'], out = [0, 1, 2, 3].map((at) => own.rows.reduce((sum, one) => sum + (told.stocks[one.t]?.o[at + 1] ?? 0), 0)), sum = out.reduce((one, other) => one + other, 0);
    return `<div class="hd"><h2 class="big1">${portfolio ? 'What Changed in Your Companies' : 'What Changed on Your Watchlist'}</h2><div class="sel"><select data-who aria-label="Company"><option value="">All Companies</option>${own.rows.filter((one) => events(one).length).map((one) => `<option value="${safe(one.t)}"${S.who === one.t ? ' selected' : ''}>${safe(one.n)}</option>`).join('')}</select><select data-way aria-label="Better or worse"><option value="">Better and Worse</option>${['W', 'M', 'B', 'N'].map((way) => `<option value="${way}"${S.way === way ? ' selected' : ''}>${WAY[way]}</option>`).join('')}</select></div></div>
      <div class="pl">${kinds.map((kind) => `<button type="button" aria-pressed="${S.kind === kind}" data-kind="${safe(kind)}">${safe(kind)} <small>${kind === 'All' ? every.length : every.filter((each) => each.kind === kind).length}</small></button>`).join('')}</div>
      <section class="c nop"><table class="ct"><thead><tr><th>Company</th><th>Date</th><th>What Changed</th><th class="n">Before</th><th class="n">Now</th><th class="c2">Better or Worse</th><th class="n">${portfolio ? 'Your Money' : 'Price'}</th><th class="n">Proof</th></tr></thead><tbody>${shown.map((each) => `<tr><th><a class="w" href="${stock(each.one)}">${logo(each.one.t)}<b>${safe(each.one.n)}</b></a></th><td class="dy">${when(each)}${fresh(each)}</td><td class="wd"><b>${safe(each.title)}</b>${each.small ? `<small>${safe(each.small)}</small>` : ''}<span class="pb">${change(each)}</span></td><td class="n bf">${safe(each.before) || '–'}</td><td class="n af"><b>${safe(each.after) || '–'}</b></td><td class="c2">${tag(each.way)}</td><td class="n mn">${portfolio ? money(each.one.v) : each.one.p === null ? '' : cents(each.one.p)}</td><td class="n pf">${each.address ? link(proof(each.address), 'SEC Filing') : '<span class="m">Analysts</span>'}</td></tr>`).join('') || '<tr><td colspan="8" class="m">No change like this in three months.</td></tr>'}</tbody></table></section>
      ${shown.length < list.length ? `<button type="button" class="bt" data-lines>Show ${list.length - shown.length} More</button>` : ''}
      <div class="two"><section class="c"><h3>${sum.toLocaleString('en-US')} Filings We Left Out</h3><div class="ob">${out.map((count) => (count ? `<i style="flex:${count}"></i>` : '')).join('')}</div><div class="rs">${out.map((count, at) => (count ? `<div class="o3"><b>${count.toLocaleString('en-US')}</b><span>${left[at]}</span></div>` : '')).join('')}</div></section>
      <section class="c"><h3>How We Read It</h3><div class="rd"><div>${tag('W')}<span>Sales and profit both fell, forecasts were cut by 10% or more, or a serious warning</span></div><div>${tag('B')}<span>Sales and profit both rose, forecasts were raised by 10% or more, or a year’s own cash turned positive</span></div><div>${tag('M')}<span>One up, one down, or new debt at a company that loses money</span></div><div>${tag('N')}<span>Worth knowing, no direction</span></div></div><p class="m mt">A company with good and bad news is Mixed. Better or worse is about the company, not about the share price. A program reads the filings and can be wrong, so each line links to its proof.</p></section></div>`;
  }

  function wait() {
    const waiting = limits(), rows = own.rows, set = rows.filter((one) => waiting[one.t]).map((one) => [one, state(one, waiting[one.t], told)]), open = rows.filter((one) => !waiting[one.t]), count = set.filter(([, its]) => its[2]).length;
    const its = MEASURES[S.measure], limit = S.limit[S.measure], tried = rows.map((one) => [one, state(one, [S.measure, limit], told), its.of?.(one) ?? null]);
    const usable = tried.filter(([, now]) => now[2] !== null), pass = usable.filter(([, now]) => now[2]).length, top = Math.max(its.of ? limit * 1.1 : 0, ...usable.map(([, , value]) => value ?? 0));
    usable.sort((a, b) => (b[1][2] - a[1][2]) || (its.over ? b[2] - a[2] : a[2] - b[2]));
    if (!rows.some((one) => one.t === S.pick)) S.pick = (open[0] ?? rows[0]).t;
    const at = (value) => Math.max(0, Math.min(100, 100 * value / (top || 1)));
    return `<div class="ov"><section class="c"><div class="hd"><h2 class="big1">${set.length ? `${count} of ${set.length} ${count === 1 ? 'Is' : 'Are'} Met` : 'Nothing Set Yet'}</h2></div>
      <div class="cl">${[...set.sort((a, b) => (b[1][2] === true) - (a[1][2] === true)).map(([one, now]) => `<div class="wr"><span class="w">${logo(one.t)}<span><b>${safe(one.n)}</b><small>${safe(now[0])}</small></span></span><span class="nv"><small>Now</small><b>${safe(now[1])}</b></span>${met(now[2])}<button type="button" class="x" data-drop="${safe(one.t)}" aria-label="Remove the condition for ${safe(one.n)}">×</button></div>`), ...open.map((one) => `<div class="wr"><span class="w">${logo(one.t)}<span><b>${safe(one.n)}</b><small>No condition</small></span></span><span></span><button type="button" class="ln" data-pick="${safe(one.t)}">Set One</button><span></span></div>`)].join('')}</div>
      <p class="m end">You set these yourself, and they stay in this browser. One that is met is not a sign to buy.</p></section>
      <section class="c pn"><h2>Try a Condition</h2><div class="pl mt">${Object.entries(MEASURES).map(([key, { name }]) => `<button type="button" aria-pressed="${S.measure === key}" data-measure="${key}">${name}</button>`).join('')}</div>
      ${its.of ? `<label class="cn"><span>${its.ask}</span><input type="number" inputmode="decimal" data-limit value="${limit}" min="0" step="any" aria-label="${its.ask}">${its.unit ? `<span>${its.unit}</span>` : ''}</label>` : `<p class="cn">${its.say()}</p>`}
      <div class="yo"><b>${pass} of ${rows.length}</b><p>${pass === 1 ? 'meets' : 'meet'} it today${usable.length < rows.length ? `, ${rows.length - usable.length} can’t be checked` : ''}</p></div>
      <div class="rs">${usable.slice(0, 12).map(([one, now, value]) => (its.of ? `<div class="pe${now[2] ? '' : ' no'}">${logo(one.t)}<span class="hb"><i style="width:${at(value)}%"></i><u style="left:${at(limit)}%"></u></span><b>${safe(now[1])}</b></div>` : `<div${now[2] ? '' : ' class="no"'}>${logo(one.t)}<span>${safe(one.n)}</span><b>${safe(now[1])}</b></div>`)).join('')}</div>
      <div class="bb"><select data-for aria-label="For which stock">${rows.map((one) => `<option value="${safe(one.t)}"${S.pick === one.t ? ' selected' : ''}>${safe(one.n)}</option>`).join('')}</select><button type="button" class="bt k" data-keep>Wait for This</button></div></section></div>`;
  }

  // ---------------------------------------------------------------- drawing

  const PARTS = { over, cards, changes, wait };
  const views = () => all('.st-key-portfolio_view button, .st-key-watch_view button');
  const go = (name) => { views().find((one) => one.textContent.trim() === name)?.click(); scrollTo({ top: 0 }); };
  function badge() {
    if (!told || !own) return;
    const count = own.rows.flatMap(events).filter(isNew).length;
    for (const one of views()) if (one.textContent.trim() === 'Changes' && (one.dataset.new ?? '') !== (count ? String(count) : '')) { if (count) one.dataset.new = count; else delete one.dataset.new; }
  }
  // The label of each company, under its name in the table of holdings
  function labels() {
    if (!told) return;
    for (const line of all('[data-table="portfolio_table"] tbody tr:not(.mr-row)')) {
      const said = ($('a.row', line)?.getAttribute('href') ?? '').match(/stock(?:\?stock=|\/)([^&?#]+)/)?.[1], one = said && own.rows.find(({ t }) => t === decodeURIComponent(said));
      if (!one || !known(one) || !stateOf(one) || $('.mc-tag', line)) continue;
      line.children[0].insertAdjacentHTML('beforeend', `<span class="mc mc-tag">${tag(stateOf(one))}</span>`);
    }
  }
  function draw(only) {
    for (const place of all('.mc[data-part]')) {
      if (only && place.dataset.part !== only) continue;
      const html = PARTS[place.dataset.part]();
      if (place.drawn === html && place.childElementCount) continue;
      place.drawn = html;
      place.innerHTML = html;
    }
  }

  let busy = false, seen = '', asking = '';
  async function settle() {
    busy = false;
    const box = $('.mc-own[data-own]');
    if (!box) { badge(); return; } // another tab, which still shows how many changes are new
    if (seen !== box.dataset.own) {
      seen = box.dataset.own;
      own = JSON.parse(seen);
      last = window.offherdTools?.lastVisit(own.page) ?? null;
    }
    const names = own.rows.filter((one) => one.k === 'stock').map((one) => one.t).sort(), key = `${own.page}:${names.join()}`;
    if (asking !== key) {
      asking = key;
      told = failed = risks = null;
      const mineNow = () => asking === key && own;
      if (names.length) ask(names).then((found) => { if (mineNow()) { told = found; draw(); badge(); labels(); } }, (error) => { if (mineNow()) { failed = error; draw(); } }); else told = { stocks: {} };
      if (own.page === 'portfolio') window.offherdOwnRisks?.ask(own.rows.filter((one) => one.k !== 'custom').map((one) => one.t).sort()).then((found) => { if (mineNow()) { risks = found.stocks; draw(); } }, () => {});
    }
    draw();
    badge();
    labels();
  }

  function pressed(event) {
    const on = event.target.closest?.('.mc button');
    if (!on || !own) return;
    const { at, tab, kind, measure, pick, drop } = on.dataset, place = on.closest('.mc').dataset.part;
    if (at) { S.at = at; S.chosen = true; draw(place); if (PHONE.matches) $('.mc .pn')?.scrollIntoView({ block: 'start' }); else $(`.mc [data-at="${CSS.escape(at)}"]`)?.focus({ preventScroll: true }); } else if (tab) go(tab);
    else if (kind) { S.kind = kind; draw(place); } else if (measure) { S.measure = measure; draw(place); } else if ('rows' in on.dataset) { S.rows = true; draw(place); } else if ('lines' in on.dataset) { S.lines = true; draw(place); }
    else if (pick) { S.pick = pick; draw(place); $('.mc .pn').scrollIntoView({ block: PHONE.matches ? 'start' : 'nearest' }); } else if (drop) { const waiting = limits(); delete waiting[drop]; keep(waiting); draw(place); }
    else if ('keep' in on.dataset) {
      const waiting = limits();
      if (!waiting[S.pick] && Object.keys(waiting).length >= 4 * MOST) return;
      waiting[S.pick] = MEASURES[S.measure].of ? [S.measure, S.limit[S.measure]] : [S.measure];
      keep(waiting);
      S.pick = '';
      draw(place);
      if (PHONE.matches) $('.mc .ov')?.scrollIntoView({ block: 'start' });
    } else if ('again' in on.dataset) { asking = ''; settle(); }
  }
  function changed({ target }) {
    if (!target.closest?.('.mc')) return;
    const place = target.closest('.mc').dataset.part;
    if ('who' in target.dataset) S.who = target.value; else if ('way' in target.dataset) S.way = target.value; else if ('for' in target.dataset) { S.pick = target.value; return; }
    else if ('limit' in target.dataset) { const value = parseFloat(target.value); if (value >= 0 && value < 1e7) S.limit[S.measure] = value; } else return;
    draw(place);
  }
  const noLogo = ({ target }) => { if (target.matches?.('.mc .lg img')) target.remove(); };

  window.offherdMyStocks?.stop(); // the page runs this again when it is drawn anew
  const watch = new MutationObserver(() => { if (!busy) { busy = true; requestAnimationFrame(settle); } });
  watch.observe(document.body, { childList: true, subtree: true });
  document.addEventListener('click', pressed);
  document.addEventListener('change', changed);
  document.addEventListener('error', noLogo, true);
  window.offherdMyStocks = { stop: () => { watch.disconnect(); document.removeEventListener('click', pressed); document.removeEventListener('change', changed); document.removeEventListener('error', noLogo, true); } };
  settle();
})();
