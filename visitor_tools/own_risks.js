// The risks of a visitor's own stocks on the Portfolio. own_risks_view.py draws the places for them, and the server says what is known of each
// stock: fast_site/own_risks.js. Nothing is worked out here but sums of the visitor's own money.

(() => {
  const all = (find, from = document) => [...from.querySelectorAll(find)];
  const safe = (text) => String(text ?? '').replace(/[&<>"']/g, (letter) => `&#${letter.charCodeAt(0)};`);
  const PHONE = matchMedia('(max-width: 640px)'), TITLES = ['Serious Warning', 'Debt Due Soon', 'New Shares', 'Profit Forecasts'];
  const money = (value) => `$${Math.round(value).toLocaleString('en-US')}`, part = (share) => (share < .005 ? 'under 1%' : `${Math.round(100 * share)}%`);
  const YEARS = 20, GROWS = 1.07, CHEAP = .0003; // as on a fund's page, fund_report.py
  const taken = (fee, value) => value * GROWS ** YEARS * (1 - (1 - fee) ** YEARS);
  const open = new Set(), openRisk = new Set(); // what the visitor opened, as the page is drawn anew with new prices

  let asked = null, answer = null; // for which stocks, and what came back

  async function ask(names) {
    const key = names.join(), day = new Date().toISOString().slice(0, 10), kept = 'offherd:own-risks';
    if (asked === key && answer) return answer;
    asked = key;
    try { const old = JSON.parse(sessionStorage.getItem(kept)); if (old?.key === key && old.day === day) return (answer = Promise.resolve(old.found)); } catch { /* ask */ }
    answer = fetch('/ownrisks/ask', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ names }) }).then(async (got) => {
      if (!got.ok) throw Object.assign(new Error(got.status), { status: got.status });
      const found = await got.json();
      try { sessionStorage.setItem(kept, JSON.stringify({ key, day, found })); } catch { /* asked again next time */ }
      return found;
    });
    answer.catch(() => { asked = null; });
    return answer;
  }

  const link = (to, text, away = true) => `<a href="${safe(to)}"${away ? ' target="_blank" rel="noopener"' : ' target="_self"'}>${safe(text)}</a>`;
  const words = (lines) => lines.map((line) => `<p>${safe(line)}</p>`).join('');
  const feeOf = (one, value) => `About ${money(taken(one.f, value))} of your ${money(value)} over ${YEARS} years, if it grows 7% a year before the fee.${one.f > 2 * CHEAP ? ` An S&P 500 fund at 0.03%: ${money(taken(CHEAP, value))}.` : ''}`;

  // What opens under a holding
  const more = ([ticker, , value], one) => (one.f !== undefined
    ? `<div class="mr-open"><div><h4>Its Fee Is ${safe((100 * one.f).toFixed(2))}% a Year</h4><p>${safe(feeOf(one, value))}</p>${link(`stock?stock=${encodeURIComponent(ticker)}`, 'Open This Fund', false)}</div></div>`
    : `<div class="mr-open"><div><h4${'ra'.includes(one.s[0]) ? ' class="watch"' : ''}>What to Watch</h4>${words(one.w)}</div><div><h4 class="good">What’s Good</h4>${words(one.g)}</div><div><h4>What Changed</h4>${one.h.length ? one.h.map(([text, to]) => `<p>${safe(text)}${to ? ` ${link(to, 'Read It')}` : ''}</p>`).join('') : '<p>No warning or new loan that we found since its last report.</p>'}<a href="#" data-risks>See Its Risks</a>${link(`stock?stock=${encodeURIComponent(ticker)}`, 'Open Its Page', false)}</div></div>`);

  // What opens in the table: past cases, what changed, what isn't known
  const deeper = ([ticker], one) => {
    const [title, share, lines, to] = one.a ?? [], rated = one.c[2][0] === 'r';
    return `<div class="mr-open"><div>${one.a ? `<h4>${safe(title)}</h4>${share === null ? '' : `<div class="mr-bar"><i style="width: ${share}%"></i></div>`}${words(lines)}${to ? link(to, 'Read Its Notice') : ''}` : `<h4>What to Watch</h4>${words(one.w)}`}${rated ? link(`share-dilution-risk?company=${encodeURIComponent(ticker)}`, 'Open Share Dilution Risk', false) : ''}</div>`
      + `<div><h4>What Changed</h4>${one.h.length ? one.h.map(([text, from]) => `<p>${safe(text)}${from ? ` ${link(from, 'Read It')}` : ''}</p>`).join('') : '<p>No warning or new loan that we found since its last report.</p>'}</div>`
      + `<div><h4>What We Don’t Know</h4>${words(one.k)}${one.d ? `<p class="q">Figures from its report to ${new Date(one.d).toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric', timeZone: 'UTC' })}.</p>` : ''}</div></div>`;
  };

  function line(box, own, found, about) {
    const of = own.filter(([ticker]) => found[ticker]), red = of.filter(([ticker]) => found[ticker].s[0] === 'r'), amber = of.filter(([ticker]) => found[ticker].s[0] === 'a' && found[ticker].f === undefined);
    const whole = (rows) => `${money(rows.reduce((sum, row) => sum + row[2], 0))}, or ${part(rows.reduce((sum, row) => sum + row[3], 0))} of ${about.example ? 'the' : 'your'} money`;
    const shown = red.length ? red : amber, mine = about.example ? 'these' : 'your', who = (row) => `${row[1]}: ${found[row[0]].s[1][0].toLowerCase()}${found[row[0]].s[1].slice(1).replace(': ', ', ')}`;
    if (!of.length) return;
    const many = `${about.count} ${about.count === 1 ? 'holding' : 'holdings'}`;
    const first = shown.length ? `${shown.length} of ${mine} ${many} ${shown.length === 1 ? 'needs' : 'need'} a look. ${shown.length === 1 ? 'It is' : 'They are'} ${whole(shown)}.` : `We found nothing serious in ${mine} ${many}.`;
    const second = shown.length ? `${shown.slice(0, 2).map(who).join('. ')}.${shown.length > 2 ? ` And ${shown.length - 2} more.` : ''}` : 'That doesn’t mean safe. It is what filings and forecasts say so far.';
    box.className = `mr-line on ${red.length ? 'r' : amber.length ? 'a' : ''}`;
    box.innerHTML = `<div><b>${safe(first)}</b><small>${safe(second)}</small></div>${document.querySelector('.mr-table') || about.example ? '' : '<button type="button" data-risks>See the Risks</button>'}`;
  }

  // The few words under a name, and what opens below its row
  function under(own, found) {
    for (const row of all('.st-key-portfolio_table tbody tr:not(.mr-row), [data-table="portfolio_table"] tbody tr:not(.mr-row)')) {
      const lead = row.querySelector('a.row, td b'), said = (lead?.getAttribute('href') ?? '').match(/stock(?:\?stock=|\/)([^&?#]+)/)?.[1], holding = own.find(([ticker]) => ticker === decodeURIComponent(said ?? '') || ticker === row.querySelector('b')?.textContent.trim());
      const one = holding && found[holding[0]];
      if (!one || row.querySelector('.mr-say')) continue;
      const cell = row.children[0], button = document.createElement('button');
      button.type = 'button';
      button.className = 'mr-say';
      button.innerHTML = `<i class="mr-dot ${one.s[0]}"></i>${safe(one.s[1])}`;
      const show = (is) => {
        if (row.nextElementSibling?.classList.contains('mr-row')) row.nextElementSibling.remove();
        button.setAttribute('aria-expanded', is);
        if (is) row.insertAdjacentHTML('afterend', `<tr class="mr-row"><td colspan="${row.children.length}">${more(holding, one)}</td></tr>`);
      };
      button.addEventListener('click', (event) => {
        event.stopPropagation();
        const is = !open.has(holding[0]);
        if (is) open.add(holding[0]); else open.delete(holding[0]);
        show(is);
      });
      cell.append(button);
      show(open.has(holding[0]));
    }
  }

  const ORDER = 'raun';
  function table(box, own, found) {
    const rows = own.filter(([ticker]) => found[ticker]).sort((one, other) => ORDER.indexOf(found[one[0]].s[0]) - ORDER.indexOf(found[other[0]].s[0]) || other[2] - one[2]);
    const first = ([ticker, name, , share], opens) => { const text = `<b>${safe(name)}</b><small>${name === ticker ? '' : `${safe(ticker)}, `}${part(share)} of your money</small>`; return opens ? `<button type="button" data-of="${safe(ticker)}" aria-expanded="${openRisk.has(ticker)}">${text}</button>` : text; };
    const dot = (tone) => (tone === 'r' || tone === 'a' ? `<i class="mr-dot ${tone}"></i>` : '');
    const missing = own.filter(([ticker]) => !found[ticker]).map(([ticker]) => ticker);
    box.innerHTML = `<p class="mr-title">Risks, Stock by Stock</p><table><thead><tr><th>Stock and Share of Your Money</th>${TITLES.map((title) => `<th>${title}</th>`).join('')}</tr></thead><tbody>${rows.map((row) => {
      const one = found[row[0]];
      if (one.f !== undefined) return `<tr><td>${first(row)}</td><td colspan="4" class="${one.s[0]}" data-is="Fund Fee"><b>${dot(one.s[0])}Fee of ${(100 * one.f).toFixed(2)}% a year</b><small>${safe(feeOf(one, row[2]))}</small></td></tr>`;
      return `<tr${openRisk.has(row[0]) ? ' class="is-open"' : ''}><td>${first(row, true)}</td>${one.c.map(([tone, text, small], at) => `<td class="${tone}" data-is="${TITLES[at]}"><b>${dot(tone)}${safe(text)}</b>${small ? `<small>${safe(small)}</small>` : ''}</td>`).join('')}</tr>${openRisk.has(row[0]) ? `<tr class="mr-row"><td colspan="5">${deeper(row, one)}</td></tr>` : ''}`;
    }).join('')}</tbody></table>`
      + `<p class="mr-note">Red: a serious warning to the SEC in the past four months, or a high chance of many new shares. Amber: cash, unused credit and a year’s own cash that don’t cover the debt due or a year of spending, forecasts cut by over 5%, or a fund fee above the usual. None found doesn’t mean safe.${missing.length ? ` Not in our data: ${safe(missing.slice(0, 12).join(', '))}${missing.length > 12 ? ` and ${missing.length - 12} more` : ''}.` : ''} Facts from filings and forecasts, not advice.</p>`;
    for (const button of all('button[data-of]', box)) button.addEventListener('click', () => {
      const name = button.dataset.of;
      if (!openRisk.delete(name)) openRisk.add(name);
      table(box, own, found);
      all('button[data-of]', box).find((one) => one.dataset.of === name)?.focus({ preventScroll: true });
    });
  }

  const WHY = { 401: 'Sign in to see the risks of your stocks.', 429: 'That was often today. The risks are here again tomorrow.' };
  let busy = false;
  async function settle() {
    busy = false;
    const box = document.querySelector('.mr-line[data-own]'), place = document.querySelector('.mr-table');
    if (!box) return;
    const about = JSON.parse(box.dataset.own), key = about.own.map(([ticker]) => ticker).sort();
    if (!key.length) return;
    let found;
    try { found = (await ask(key)).stocks; } catch (error) {
      if (place && !place.childElementCount && place.isConnected) {
        place.innerHTML = `<p class="mr-title">Risks, Stock by Stock</p><p class="mr-none">${WHY[error.status] ?? 'The risks didn’t load. <button type="button">Try Again</button>'}</p>`;
        place.querySelector('button')?.addEventListener('click', () => { place.replaceChildren(); settle(); });
      }
      return;
    }
    if (!box.isConnected) return;
    const drawn = `${box.dataset.own}${Boolean(place)}`;
    if (box.drawn !== drawn) { box.drawn = drawn; line(box, about.own, found, about); }
    if (place && place.drawn !== box.dataset.own) { place.drawn = box.dataset.own; table(place, about.own, found); }
    under(about.own, found);
  }

  function pressed(event) {
    const to = event.target.closest?.('[data-risks]');
    if (to) {
      event.preventDefault();
      const ticker = to.closest('tr.mr-row')?.previousElementSibling?.querySelector('b')?.textContent.trim();
      if (ticker) openRisk.add(ticker);
      all('.st-key-portfolio_view button, .st-key-portfolio_view [role="radio"]').find((one) => ['Risks', 'Risk'].includes(one.textContent.trim()))?.click();
    }
    const head = event.target.closest?.('[data-table="portfolio_table"] thead th');
    if (head) { all('tr.mr-row', head.closest('table')).forEach((row) => row.remove()); open.clear(); all('.mr-say', head.closest('table')).forEach((one) => one.setAttribute('aria-expanded', false)); } // rows are sorted without what is open between them
  }

  window.offherdOwnRisks?.stop(); // the page runs this again when it is drawn anew
  const watch = new MutationObserver(() => { if (!busy) { busy = true; requestAnimationFrame(settle); } });
  watch.observe(document.body, { childList: true, subtree: true });
  document.addEventListener('click', pressed, true);
  window.offherdOwnRisks = { ask, stop: () => { watch.disconnect(); document.removeEventListener('click', pressed, true); } };
  settle();
})();
