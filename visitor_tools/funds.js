// A fund's page: what it costs for another amount, more of its companies, and how much is the same in the funds a visitor
// picks, on both sites. fund_report_view.py writes the first answers with the same words and rules, and puts the shares of every fund in here.
// The visitor's own funds are read from the portfolio in this browser and are sent nowhere.

(() => {
  const DATA = { extra: {}, ...FUND_DATA };
  const YEARS = 20, BACK = .07, MOST = 4, LITTLE = .05;
  const NUMBERS = { 1: 'this fund', 2: 'these two', 3: 'these three', 4: 'these four' };
  const all = (find, from = document) => [...from.querySelectorAll(find)];
  const make = (tag, about = {}, ...inside) => { const part = Object.assign(document.createElement(tag), about); part.append(...inside); return part; };
  const money = (value) => `$${Math.round(value).toLocaleString('en-US')}`;
  const percent = (share, digits = 0) => `${(share * 100).toFixed(digits)}%`;

  // ---- cost
  const cost = (fee, charge, amount) => amount * (1 + BACK) ** YEARS * (1 - (1 - charge) * (1 - fee) ** YEARS);
  const count = (box) => {
    const chosen = (key) => Number(box.querySelector(`[data-${key}][aria-pressed="true"]`).dataset[key]);
    const lines = all('[data-fee]', box), costs = lines.map((line) => cost(Number(line.dataset.fee), Number(line.dataset.charge), chosen('amount')));
    box.querySelector('[data-on]').textContent = money(chosen('amount'));
    lines.forEach((line, at) => {
      line.querySelector('em').textContent = money(costs[at]);
      line.querySelector('i').style.setProperty('--w', percent(costs[at] / Math.max(...costs), 1));
    });
    const own = costs[lines.findIndex((line) => line.classList.contains('me'))];
    box.querySelector('[data-own]').textContent = money(own);
  };

  // ---- the same in other funds
  const seriesOf = (ticker) => DATA.funds[ticker][1];
  const shared = (one, other) => {
    const [first, second] = [seriesOf(one), seriesOf(other)];
    return first === second ? 1 : DATA.series[first][1][DATA.order.indexOf(second)];
  };
  const bar = (share) => { const part = make('i'); part.style.setProperty('--w', share); return part; };
  const linkTo = (ticker) => { // as the links of the page itself, whose address differs between the two sites
    const like = document.querySelector('[data-overlap]').dataset.like;
    return like ? like.replace(/VOO$/i, (old) => (old === 'voo' ? ticker.toLowerCase() : ticker)) : `funds?fund=${ticker}`;
  };
  const compare = (box, others) => {
    const own = box.dataset.overlap;
    others = others.map((ticker) => [ticker, shared(own, ticker)]).sort((one, other) => other[1] - one[1]);
    box.others = others.map(([ticker]) => ticker);
    all('[data-without]', box).forEach((chip) => chip.remove());
    const add = box.querySelector('[data-with]');
    for (const ticker of box.others) {
      const chip = make('button', { type: 'button' }, ticker, make('i', { textContent: '×' }));
      chip.dataset.without = ticker;
      chip.setAttribute('aria-label', `Remove ${ticker}`);
      add.before(chip);
    }
    add.value = '';
    add.hidden = others.length >= MOST;
    for (const option of add.options) option.disabled = box.others.includes(option.value);
    const [most] = others;
    box.querySelector('[data-title]').textContent = !most ? `What Else Owns the Companies of ${own}?` : most[1] < LITTLE ? `${own} Has Little in Common with ${others.length > 1 ? 'These Funds' : most[0]}` : `${own} and ${most[0]} Are ${percent(most[1])} the Same`;
    const rows = box.querySelector('[data-rows]');
    rows.replaceChildren(rows.firstElementChild, ...others.map(([ticker, share]) => make('li', {},
      make('span', {}, make('b', {}, make('a', { href: linkTo(ticker), textContent: ticker, target: '_self' })), make('small', { textContent: DATA.funds[ticker][0] })),
      bar(percent(share)), make('b', { textContent: percent(share) }))));
    const total = new Map(), funds = [own, ...box.others];
    for (const ticker of funds) {
      const large = DATA.series[seriesOf(ticker)][0];
      for (let at = 0; at < large.length; at += 2) total.set(large[at], (total.get(large[at]) ?? 0) + large[at + 1] / funds.length);
    }
    for (const [number, part, elsewhere] of DATA.extra[own] ?? []) { // companies of this fund that are large in no other
      const there = (ticker) => { const at = elsewhere.findIndex((one, place) => place % 2 === 0 && one === DATA.order.indexOf(seriesOf(ticker))); return at < 0 ? 0 : elsewhere[at + 1]; };
      total.set(number, (part + box.others.reduce((sum, ticker) => sum + there(ticker), 0)) / funds.length);
    }
    const [number, share] = [...total].reduce((one, other) => (other[1] > one[1] ? other : one));
    box.querySelector('[data-all]').textContent = NUMBERS[others.length] ?? '';
    box.querySelector('[data-largest]').textContent = DATA.companies[number];
    box.querySelector('[data-share]').textContent = percent(share, 1);
    box.querySelector('.fr-sum').hidden = funds.length < 2;
  };
  const start = (box) => {
    if (box.dataset.own) { // a fund that isn't among those everybody can pick brings its own shares
      const { name, large, same, extra, companies } = JSON.parse(box.dataset.own), own = box.dataset.overlap;
      DATA.funds[own] = [name, own];
      DATA.series[own] = [large, same];
      DATA.extra[own] = extra;
      Object.assign(DATA.companies, companies);
    }
    const link = box.querySelector('[data-rows] a');
    if (link) box.dataset.like = link.getAttribute('href').slice(0, -link.textContent.length) + (link.getAttribute('href').endsWith(link.textContent) ? 'VOO' : 'voo');
    box.others = all('[data-without]', box).map((chip) => chip.dataset.without);
    let saved = null;
    try { saved = JSON.parse(localStorage.getItem('offherd:portfolio')); } catch { /* a private window can refuse */ }
    const own = [...new Set((Array.isArray(saved?.lots) ? saved.lots : []).map((lot) => lot?.ticker))].filter((ticker) => Object.hasOwn(DATA.funds, ticker) && ticker !== box.dataset.overlap);
    if (own.length) {
      box.querySelector('[data-whose]').textContent = 'Your Other Funds, from My Stocks';
      compare(box, own.slice(0, MOST));
    }
  };

  const click = (event) => {
    const button = event.target.closest?.('button');
    if (!button) return;
    if ('more' in button.dataset) return button.parentElement.previousElementSibling.classList.add('open');
    const box = button.closest('[data-overlap]'), choice = button.closest('[data-cost] .fr-pills');
    if (choice) {
      for (const one of all('button', choice)) one.setAttribute('aria-pressed', String(one === button));
      count(button.closest('[data-cost]'));
    } else if (box && button.dataset.without) compare(box, box.others.filter((ticker) => ticker !== button.dataset.without));
  };
  const change = (event) => {
    if (!event.target.matches?.('[data-with]') || !event.target.value) return;
    const box = event.target.closest('[data-overlap]');
    compare(box, [...box.others, event.target.value]);
  };
  let waiting = false;
  const settle = () => {
    waiting = false;
    for (const box of all('[data-overlap]')) if (!box.others) start(box);
  };
  window.offherdFunds?.stop();
  const watch = new MutationObserver(() => { if (!waiting) { waiting = true; requestAnimationFrame(settle); } });
  watch.observe(document.body, { childList: true, subtree: true });
  document.addEventListener('click', click);
  document.addEventListener('change', change);
  window.offherdFunds = { stop: () => { watch.disconnect(); document.removeEventListener('click', click); document.removeEventListener('change', change); } };
  settle();
})();
