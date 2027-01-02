// What Home does in the browser, on both sites: how long until the market opens, and what changed
// since the last visit. The page works without it, but for the list of changes. It runs after
// visitor_tools/tools.js. landing_view.py puts it on the Streamlit site, and fast_site/build.py on the other one.

(() => {
  const all = (find, from = document) => [...from.querySelectorAll(find)];
  const escaped = (text) => String(text).replace(/[&<>"']/g, (letter) => `&#${letter.charCodeAt(0)};`);

  const last = window.offherdTools.lastVisit('home');
  const dayText = (day) => new Date(day).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' });

  // ---------------------------------------------------------------- what changed

  const SHOWN = 3;
  // The link names the ticker. Only bullarrow.com has the logos
  const logo = (link) => (window.offherdSite ? `<img class="logo" src="${window.offherdSite.root}/logos/${escaped(decodeURIComponent(link.split(/stock[=/]/).pop().split('#')[0]).replace(/[^A-Za-z0-9.-]/g, '_'))}.webp" alt="">` : '');
  // Only for a visitor with stocks of their own. rows are [day, ticker, company, link, text], newest first. A day's reports arrive in its evening, so all of the day of the last visit counts as new.
  // Home is for what is new: older items and all beyond the first few are on My Stocks
  const show = (place, { rows, worth, today, way }) => {
    const since = last && new Date(last).toISOString().slice(0, 10), visited = last && new Date(last).toLocaleDateString('en-US', { month: 'long', day: 'numeric' }); // where the visitor is
    const fresh = since ? rows.filter(([day]) => day >= since) : rows;
    // What a company warned the SEC of comes before the rest. stock_changes.py starts those lines with this word
    const warns = ([, , , , text]) => text.startsWith('Warning: '), seen = [...fresh.filter(warns), ...fresh.filter((row) => !warns(row))];
    const said = !fresh.length ? (since ? `Nothing new since your last visit on ${visited}.` : 'Nothing new in the past month.')
      : `${fresh.length > SHOWN ? `${SHOWN} of ${fresh.length} changes` : fresh.length === 1 ? '1 change' : `${fresh.length} changes`} ${since ? `since your last visit on ${visited}` : 'from the past month'}.`;
    place.innerHTML = (worth ? `<p class="worth"><span>My Portfolio</span> <b data-lit="worth">${escaped(worth)}</b> ${today ? `<i class="${escaped(way)}" data-lit="worth today">${escaped(today)}</i> <span class="when">on the last trading day</span>` : ''}</p>` : '')
      + `<p class="said">${said}</p>`
      + (seen.length ? `<ul>${seen.slice(0, SHOWN).map(([day, , name, link, text]) => `<li>${logo(link)}<a href="${escaped(link)}" target="_self"><b>${escaped(name)}</b><span>${escaped(text).replace(/^Warning: /, '<em>Warning</em> ')}</span></a><time>${dayText(day)}</time></li>`).join('')}</ul>` : '');
  };

  // ---------------------------------------------------------------- the findings of the day

  // home_findings.of_day has the same sum. Here it also goes on where the page wasn't made anew
  const turnFindings = () => {
    const place = document.querySelector('.hf[data-first]'), cards = place ? [...place.children] : [];
    if (!cards.length) return;
    const today = new Date().toLocaleDateString('en-CA', { timeZone: 'America/New_York' }), days = Math.round((Date.parse(today) - Date.parse(place.dataset.first)) / 864e5);
    const first = ((days * 3) % cards.length + cards.length) % cards.length, chosen = [0, 1, 2].slice(0, cards.length).map((at) => (first + at) % cards.length);
    if (place.turned === first) return;
    place.turned = first;
    cards.forEach((card, at) => {
      const where = chosen.indexOf(at);
      card.classList.toggle('on', where >= 0);
      card.classList.toggle('lead', where === 0);
      card.style.setProperty('--at', Math.max(where, 0));
    });
  };

  // ---------------------------------------------------------------- what changed in own stocks, on bullarrow.com

  const LABEL = { W: 'Worse', B: 'Better', M: 'Mixed', N: 'Neutral', '': 'None Found' }, FIRST = ['W', 'M', 'B', 'N', ''], WEIGHT = { W: 0, B: 1, M: 2, N: 3 };
  const picture = (ticker) => `<i class="lg">${escaped(ticker[0])}<img src="${window.offherdSite?.root ?? ''}/logos/${escaped(ticker.replace(/[^A-Za-z0-9.-]/g, '_'))}.webp" alt=""></i>`;
  // The change that says why a company has its label, as visitor_tools/my_stocks.js picks it
  const reason = ({ s, e = [] }) => [...e].sort((a, b) => (b[5] === s) - (a[5] === s) || WEIGHT[a[5]] - WEIGHT[b[5]] || (b[0] > a[0] ? 1 : -1))[0];
  // rows are {t: ticker, n: name, s: label, e: changes, off: not followed}. mine is the visitor's own list, and more how many the server didn't check without an account
  const showOwnStocks = (place, { rows, mine, more = 0, worth, today, way }) => {
    const MOST_TILES = mine ? 6 : 4, sorted = mine ? [...rows].sort((a, b) => FIRST.indexOf(a.s) - FIRST.indexOf(b.s)) : rows, tiles = sorted.slice(0, MOST_TILES);
    const head = place.closest('.st-key-block_changes'), title = head?.querySelector('h2'), tag = head?.querySelector('.eg');
    if (mine) {
      const count = (state) => rows.filter((row) => row.s === state).length, [worse, better] = [count('W'), count('B')], of = `of ${more ? 'the' : 'Your'} ${rows.length} Stocks${more ? ' We Checked' : ''}`;
      if (title) title.textContent = rows.length === 1 ? { W: 'Your Stock Got Worse', B: 'Your Stock Got Better' }[rows[0].s] ?? 'What Changed in Your Stock' : worse ? `${worse} ${of} Got Worse` : better ? `${better} ${of} Got Better` : 'Nothing Big Changed in Your Stocks';
      if (tag) tag.hidden = true;
      place.dataset.mine = '';
    }
    const change = (lead) => (lead && (lead[3] || lead[4]) ? `<span class="ba">${lead[3] && lead[4] ? `<s>${escaped(lead[3])}</s>` : ''}<b>${escaped(lead[4] || lead[3])}</b></span>` : '');
    const words = (row, lead) => escaped(lead ? lead[2] : row.off ? 'We Don’t Follow This One' : 'Nothing We Follow Has Changed');
    const proof = (lead) => (lead?.[7] ? ` <a class="proof" href="https://www.sec.gov/Archives/edgar/data/${escaped(lead[7])}" target="_blank" rel="noopener" aria-label="Open the filing: ${escaped(lead[2])}">Filing</a>` : '');
    let open = tiles.some((row) => row.t === place.open) ? place.open : tiles[0].t;
    const draw = () => {
      const row = tiles.find((one) => one.t === open), lead = reason(row), others = (row.e?.length ?? 0) - 1;
      const when = lead?.[0] ? dayText(lead[0]) : '', note = [lead?.[6], when && !lead[6]?.includes(when) ? when : ''].filter(Boolean).join('. ');
      place.innerHTML = (worth ? `<p class="worth"><span>My Portfolio</span> <b data-lit="worth">${escaped(worth)}</b> ${today ? `<i class="${escaped(way)}" data-lit="worth today">${escaped(today)}</i>` : ''}</p>` : '')
        + `<div class="tiles" style="--n: ${Math.max(tiles.length, 3)}">${tiles.map((one) => `<button type="button" data-tile="${escaped(one.t)}" aria-pressed="${one.t === open}">${picture(one.t)}<small>${escaped(one.n)}</small><span class="tg s${one.s}">${LABEL[one.s]}</span></button>`).join('')}</div>`
        + `<div class="say" aria-live="polite"><div><b>${words(row, lead)}</b><small>${escaped(row.n)}${note ? `. ${escaped(note)}` : ''}${others > 0 ? `. ${others} more on My Stocks` : ''}${proof(lead)}</small></div>${change(lead)}</div>`
        // A computer has room for the change of every stock, so nothing has to be pressed there
        + `<ul class="each">${tiles.map((one) => { const its = reason(one); return `<li>${picture(one.t)}<span class="what"><small>${escaped(one.n)}${its?.[0] ? `, ${dayText(its[0])}` : ''}${proof(its)}</small><b>${words(one, its)}</b></span>${change(its)}<span class="tg s${one.s}">${LABEL[one.s]}</span></li>`; }).join('')}</ul>`
        + (more ? `<p class="rest">A free account checks the other ${more} too.</p>` : '');
    };
    place.onclick = (event) => {
      const tile = event.target.closest('[data-tile]');
      if (!tile) return;
      place.open = open = tile.dataset.tile;
      draw();
      place.querySelector('[aria-pressed="true"]')?.focus({ preventScroll: true });
    };
    draw();
  };

  // ---------------------------------------------------------------- the page

  // How long it is until the market opens
  const write = (box, text) => { if (box.textContent !== text) box.textContent = text; };
  const many = (count, word) => `${count} ${word}${count === 1 ? '' : 's'}`;
  const tellTimes = () => {
    for (const line of all('.opens[data-opens]')) {
      const minutes = Math.ceil((line.dataset.opens * 1000 - Date.now()) / 60000), hours = Math.floor(minutes / 60);
      if (minutes < 600) write(line.firstElementChild, minutes <= 0 ? 'Opening Now.' : `Opens in ${[hours && many(hours, 'Hour'), minutes % 60 && many(minutes % 60, 'Minute')].filter(Boolean).join(' ')}.`);
    }
  };
  const clock = setInterval(tellTimes, 15000);

  let waiting = false;
  const settle = () => {
    waiting = false;
    for (const place of all('.changes[data-changes]')) {
      if (place.shown === place.dataset.changes) continue;
      place.shown = place.dataset.changes;
      show(place, JSON.parse(place.dataset.changes));
    }
    for (const place of all('.own[data-own]')) {
      if (place.shown === place.dataset.own) continue;
      place.shown = place.dataset.own;
      showOwnStocks(place, JSON.parse(place.dataset.own));
    }
    turnFindings();
    tellTimes();
  };

  // Marks the page while the search is in use, for the styles of a phone. Safari's own :focus-within missed it
  const typing = (event) => document.documentElement.toggleAttribute('data-typing', event.type === 'focusin' && Boolean(event.target.closest?.('.st-key-first_look > :nth-child(2)')));

  // The Streamlit site runs this again when the page is drawn anew, so whatever an earlier run left has to go
  window.offherdHome?.stop();
  document.addEventListener('focusin', typing);
  document.addEventListener('focusout', typing);
  const watch = new MutationObserver(() => { if (!waiting) { waiting = true; requestAnimationFrame(settle); } });
  watch.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['data-changes', 'data-own'] });
  window.offherdHome = { stop() { clearInterval(clock); document.removeEventListener('focusin', typing); document.removeEventListener('focusout', typing); watch.disconnect(); } };
  settle();
})();
