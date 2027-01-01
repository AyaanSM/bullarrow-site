// The Watchlist's first view, on both sites: quick_look.py writes the rows with all their figures. This draws their candles, sorts them,
// and shows a quick look at one stock, beside the list on a computer and over it on a phone. It runs after tools.js.

(() => {
  const all = (find, from = document) => [...from.querySelectorAll(find)];
  const WIDE = matchMedia('(min-width: 1000px)');
  const RANGES = { '1M': 'Past Month', '3M': 'Past 3 Months', '6M': 'Past 6 Months', YTD: 'This Year', '1Y': 'Past Year', '5Y': 'Past 5 Years' };
  const now = window.offherdLook ??= { range: '1Y', by: '', way: '', open: '' }; // stays when the page is drawn again with newer prices
  const escaped = (text) => String(text).replace(/[&<>"']/g, (letter) => `&#${letter.charCodeAt(0)};`);
  const percent = (change) => `${Math.abs(change) < 0.0005 ? '' : change > 0 ? '+' : '\u2212'}${(Math.abs(change) * 100).toFixed(1)}%`;
  const tone = (change) => (Math.abs(change) < 0.0005 ? 'flat' : change > 0 ? 'up' : 'down');
  const icon = (path) => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${path}"/></svg>`;

  const about = (row) => row.about ??= JSON.parse(row.dataset.about);
  const read = (box) => box.read ??= { days: JSON.parse(box.dataset.days), months: JSON.parse(box.dataset.months), from: JSON.parse(box.dataset.from) };

  // [[day, close]] of a range. It starts with the last close before it, so that the change counts from there
  const pointsOf = (box, row, range) => {
    const { days, months, from } = read(box), own = about(row), known = (names, values) => names.map((day, at) => [day, values[at]]).filter(([, value]) => value);
    const daily = known(days, own.closes);
    if (!daily.length) return [];
    if (range === '5Y') return [...known(months, own.months).filter(([day]) => day < daily.at(-1)[0]), daily.at(-1)];
    if (range === 'YTD') return daily.slice(Math.max(daily.findLastIndex(([day]) => day < daily.at(-1)[0].slice(0, 4)), 0));
    return daily.slice(Math.max(daily.findLastIndex(([day]) => day <= from[range]), 0));
  };
  const changeOf = (points) => (points.length > 1 ? points.at(-1)[1] / points[0][1] - 1 : null);

  const candle = (one, x, width, y) => {
    const ends = [y(one.open), y(one.close)];
    return `<g class="${one.close >= one.open ? 'up' : 'dn'}"><path d="M${x.toFixed(1)} ${y(one.high).toFixed(1)}V${y(one.low).toFixed(1)}" stroke-width="1.2" vector-effect="non-scaling-stroke"/><rect x="${(x - width / 2).toFixed(1)}" y="${Math.min(...ends).toFixed(1)}" width="${width.toFixed(1)}" height="${Math.max(Math.abs(ends[0] - ends[1]), 1.6).toFixed(1)}"/></g>`;
  };

  const small = (values) => window.offherdTools.monthLine(values);

  // ---------------------------------------------------------------- the quick look

  const steps = (low, high) => { // four to six round prices
    const rough = (high - low) / 5 || 1, size = 10 ** Math.floor(Math.log10(rough)), step = [1, 2, 2.5, 5, 10].map((one) => one * size).find((one) => one >= rough), out = [];
    for (let at = Math.ceil(low / step) * step; at <= high; at += step) out.push(at);
    return [out, step];
  };

  const drawChart = (place, points) => {
    const wide = place.clientWidth, tall = place.closest('.ql-sheet') ? 210 : 300, right = Math.max(...points.map(([, value]) => value)) >= 10000 ? 56 : 46, bottom = 22, values = points.map(([, value]) => value);
    if (values.length < 2 || !wide) { place.innerHTML = ''; return; }
    const low = Math.min(...values), high = Math.max(...values), [prices, step] = steps(low, high), found = window.offherdTools.candles(values, 52), size = (wide - right) / found.length;
    const y = (value) => 14 + (high - value) / (high - low || 1) * (tall - bottom - 24), digits = step >= 1 ? 0 : step >= .1 ? 1 : 2;
    const words = document.documentElement.dataset.country === 'in' ? 'en-IN' : 'en-US', money = (value, places) => value.toLocaleString(words, { minimumFractionDigits: places, maximumFractionDigits: places });
    const long = (Date.parse(points.at(-1)[0]) - Date.parse(points[0][0])) / 864e5, day = (text, full) => new Date(`${text}T00:00Z`).toLocaleDateString('en-US', { timeZone: 'UTC', ...(full ? { month: 'short', day: 'numeric', year: 'numeric' } : long > 800 ? { year: 'numeric' } : long > 100 ? { month: 'short' } : { month: 'short', day: 'numeric' }) });
    const marks = [0, 1, 2, 3].map((part) => Math.min(Math.round((part + .12) / 4 * found.length), found.length - 1));
    place.innerHTML = `<svg viewBox="0 0 ${wide} ${tall}" role="img" aria-label="Price from ${day(points[0][0], true)} to ${day(points.at(-1)[0], true)}">${prices.map((price) => `<path class="grid" d="M0 ${y(price).toFixed(1)}H${wide - right}"/><text x="${wide}" y="${(y(price) + 4).toFixed(1)}" text-anchor="end">${money(price, digits)}</text>`).join('')}`
      + `${found.map((one, at) => candle(one, size * (at + .5), Math.max(Math.min(size * .64, 12), 1.5), y)).join('')}${marks.map((at) => `<text x="${(size * at).toFixed(1)}" y="${tall - 3}">${day(points[found[at].to][0])}</text>`).join('')}<path class="cross" d="" hidden/></svg><output hidden></output>`;
    const said = place.querySelector('output'), cross = place.querySelector('.cross');
    place.onpointermove = ({ clientX }) => {
      const at = Math.max(0, Math.min(found.length - 1, Math.floor((clientX - place.getBoundingClientRect().left) / size))), x = size * (at + .5);
      cross.setAttribute('d', `M${x} 14V${tall - bottom}`);
      said.hidden = false;
      said.textContent = `${day(points[found[at].to][0], true)}: ${money(found[at].close, 2)}`;
    };
    place.onpointerleave = () => { said.hidden = true; cross.setAttribute('d', ''); };
  };

  const fill = (place, box, row, sheet) => {
    const own = about(row), rows = all('.wo-list li', box), at = rows.indexOf(row), link = row.querySelector('.wo-who').getAttribute('href'), logo = row.querySelector('.wo-who img')?.outerHTML ?? '';
    const ranges = Object.keys(RANGES).filter((range) => range === '1M' || pointsOf(box, row, range).length > 2);
    if (!ranges.includes(now.range)) now.range = '1Y';
    place.innerHTML = `<div class="ql-top">${logo}<a href="${escaped(link)}" target="_self"><b>${escaped(own.name)}</b><small>${escaped(own.market ? `${own.market}: ${own.ticker}` : own.ticker)}${own.sector && !sheet ? `, ${escaped(own.sector)}` : ''}</small></a>`
      + `<button type="button" data-step="-1" aria-label="Stock Before"${at ? '' : ' disabled'}>${icon('M15 5l-7 7 7 7')}</button><button type="button" data-step="1" aria-label="Next Stock"${at < rows.length - 1 ? '' : ' disabled'}>${icon('M9 5l7 7-7 7')}</button><button type="button" data-close aria-label="Close">${icon('M6 6l12 12M18 6L6 18')}</button></div>`
      + `<div class="ql-now"><div><b>${row.querySelector('.wo-price').innerHTML}</b>${row.querySelector('.wo-today').innerHTML} <small>Today</small></div><div><span></span><small></small></div></div>`
      + `<div class="ql-chart"></div><div class="ql-ranges" role="group" aria-label="Time Range">${ranges.map((range) => `<button type="button" data-range="${range}">${range}</button>`).join('')}</div>`
      + `<dl class="ql-figures">${own.figures.map(([name, value, , word]) => `<div><dt><button type="button" aria-expanded="false">${escaped(name)}</button>${word ? `<small>${word} for Its Sector</small>` : ''}</dt><dd>${escaped(value)}</dd></div>`).join('')}</dl><p class="ql-about" hidden></p>`
      + (own.news.length || own.warning ? `<div class="ql-news"><h3>Latest News</h3>${own.warning ? `<p class="ql-warn">${escaped(own.warning[0])} <time>${escaped(own.warning[1])}</time></p>` : ''}${own.news.map(([text, day, link]) => `<p>${link ? `<a href="${escaped(link)}" target="_blank" rel="noopener">${escaped(text)}</a>` : escaped(text)} <time>${escaped(day)}</time></p>`).join('')}</div>` : '')
      + (sheet && own.sector ? `<p class="ql-sector">Sector: ${escaped(own.sector)}</p>` : '')
      + `<div class="ql-more"><a href="${escaped(link)}" target="_self">Open Stock Page</a><a href="${escaped(row.querySelector('.wo-chart').getAttribute('href'))}" target="_self">Open Chart</a></div>`;
    const showRange = () => {
      const points = pointsOf(box, row, now.range), change = changeOf(points), [figure, name] = place.querySelector('.ql-now > div:last-child').children;
      figure.className = `go-${tone(change ?? 0)}`;
      figure.textContent = change === null ? '' : percent(change);
      name.textContent = change === null ? '' : RANGES[now.range];
      all('[data-range]', place).forEach((button) => button.setAttribute('aria-pressed', button.dataset.range === now.range));
      drawChart(place.querySelector('.ql-chart'), points);
    };
    all('[data-range]', place).forEach((button) => button.addEventListener('click', () => { now.range = button.dataset.range; showRange(); }));
    const said = place.querySelector('.ql-about');
    all('dt button', place).forEach((button, number) => button.addEventListener('click', () => { // what a figure means, below all of them
      const opens = button.getAttribute('aria-expanded') === 'false';
      all('dt button', place).forEach((one) => one.setAttribute('aria-expanded', one === button && opens));
      said.hidden = !opens;
      said.textContent = opens ? `${own.figures[number][0]}: ${own.figures[number][2]}.${own.figures[number][4] ? ` The middle of its sector is ${own.figures[number][4]}.` : ''}` : '';
    }));
    all('[data-step]', place).forEach((button) => button.addEventListener('click', () => {
      const next = rows[at + Number(button.dataset.step)];
      now.open = next.dataset.stock;
      fill(place, box, next, sheet);
      place.querySelector(`[data-step="${button.dataset.step}"]:not(:disabled)`)?.focus();
    }));
    place.querySelector('[data-close]').addEventListener('click', () => place.close?.());
    showRange();
  };

  const mark = (box) => all('.wo-list li', box).forEach((row) => row.toggleAttribute('data-open', row.dataset.stock === now.open));

  const beside = (box) => {
    const rows = all('.wo-list li', box), row = rows.find((one) => one.dataset.stock === now.open) ?? rows[0];
    if (!row || !WIDE.matches || !box.querySelector('.ql')) return;
    now.open = row.dataset.stock;
    mark(box);
    fill(box.querySelector('.ql'), box, row, false);
  };

  let sheet = null;
  const over = (box, row) => {
    sheet?.remove();
    sheet = Object.assign(document.createElement('dialog'), { className: 'ql ql-sheet' });
    sheet.setAttribute('aria-label', 'Quick Look');
    document.body.append(sheet);
    const own = sheet, back = row.querySelector('.wo-open');
    own.addEventListener('click', ({ target, clientX, clientY }) => { if (target === own && (clientY < own.getBoundingClientRect().top || clientX < own.getBoundingClientRect().left)) own.close(); });
    own.addEventListener('close', () => { own.remove(); document.documentElement.style.overflow = ''; if (back.isConnected) back.focus({ preventScroll: true }); });
    document.documentElement.style.overflow = 'hidden'; // the list behind it stays where it is
    own.showModal();
    fill(own, box, row, true);
    own.scrollTop = 0;
  };

  // ---------------------------------------------------------------- the list

  const ORDERS = { '': 'My Order', name: 'Ticker', month: 'Past Month', price: 'Price', today: 'Today', new: 'Newest News' };
  const VALUES = { name: (row) => about(row).ticker, month: (row) => row.month ?? -9, price: (row) => Number(row.dataset.price), today: (row) => Number(row.dataset.today), new: (row) => row.newest };
  const sort = (box) => {
    const list = box.querySelector('.wo-list'), rows = all('li', list).sort((one, other) => one.dataset.at - other.dataset.at), value = VALUES[now.by] ?? (rows[0]?.dataset.values && now.by !== '' ? (row) => JSON.parse(row.dataset.values)[now.by] ?? -1e18 : null);
    if (value) rows.sort((one, other) => { const [a, b] = [value(one), value(other)]; return (a < b ? -1 : a > b ? 1 : 0) * (now.way === 'up' ? 1 : -1); });
    list.append(...rows);
    const order = box.querySelector('.wo-order');
    if (order) { order.querySelector('select').value = now.by; order.querySelector('span').textContent = `Sort: ${ORDERS[now.by]}`; }
    all('.wo-heads button', box).forEach((head) => { head.dataset.by === now.by ? head.dataset.way = now.way : head.removeAttribute('data-way'); });
  };
  const sortBy = (box, by) => { // the largest first, then the smallest, then the visitor's own order again. News has no second way, because most stocks have none
    const first = by === 'name' ? 'up' : 'down', second = by === 'name' ? 'down' : 'up';
    [now.by, now.way] = now.by !== by ? [by, first] : now.way === first && by !== 'new' ? [by, second] : ['', ''];
    sort(box);
  };

  // The most important news of each stock from the past month or since the last visit, and a warning that it gave. Most rows have none
  const MONTH = 31 * 864e5;
  const shortDay = (time, zone) => new Date(time).toLocaleDateString('en-US', { month: 'short', day: 'numeric', ...zone });
  const tellNews = (box) => {
    const last = box.dataset.since ? window.offherdTools.lastVisit(box.dataset.since) : null, since = last ? new Date(last).toISOString().slice(0, 10) : '9';
    const from = Date.parse(read(box).days.at(-1)) - MONTH, time = (day) => `<time>${shortDay(day, { timeZone: 'UTC' })}</time>`;
    let fresh = 0, told = 0;
    for (const row of all('.wo-list li', box)) {
      const place = row.querySelector('.wo-news'), { warning } = about(row);
      if (!place) return;
      const line = JSON.parse(place.dataset.lines).filter(([, day]) => day >= since || Date.parse(day) >= from).reduce((best, one) => {
        const better = best && (one[1] >= since) - (best[1] >= since) || (best ? one[2] - best[2] : 1);
        return better > 0 ? one : best;
      }, null);
      const isNew = Boolean(line) && line[1] >= since;
      row.newest = line?.[1] ?? '';
      fresh += isNew;
      told += Boolean(line || warning);
      // Below it is what is known about it, or the last big move and what else happened that day
      const move = line && !line[3] ? JSON.parse(place.dataset.lines).find(([text, , , why]) => why && / in a day/.test(text)) : null;
      const why = line?.[3] || (move ? `${move[0].replace(/ in a day.*/, '')} on ${shortDay(move[1], { timeZone: 'UTC' })}. ${move[3]}` : '');
      place.innerHTML = (line ? `<p>${isNew ? '<b>New</b> ' : ''}${escaped(line[0])} ${time(line[1])}</p>${why ? `<p class="why">${escaped(why)}</p>` : ''}` : '') + (warning ? `<p class="warn"><i class="wo-mark" role="img" aria-label="Told the SEC" title="Told the SEC, see below the list">!</i> ${escaped(warning[3])} ${time(warning[2])}</p>` : '');
    }
    box.classList.toggle('wo-still', !told); // no column without a word in it
    const line = box.querySelector('.wo-since'), rows = all('.wo-list li', box);
    if (!last) return;
    const daysAgo = [0, 1].find((ago) => new Date(Date.now() - ago * 864e5).toDateString() === new Date(last).toDateString()); // as since.js says it on Portfolio
    // How far each stock moved since the last close that the visitor could see. Since yesterday's is what Today says
    const { days } = read(box), seen = days.findLastIndex((day) => Date.parse(day) + Number(box.dataset.closed) * 3600e3 <= last);
    const moved = seen < 0 || seen >= days.length - 2 ? [] : rows.map((row) => [row.dataset.stock.split(".")[0], about(row).closes.at(-1) / about(row).closes[seen] - 1]).filter(([, change]) => Number.isFinite(change)).sort((one, other) => Math.abs(other[1]) - Math.abs(one[1]));
    line.innerHTML = `<b>Since your visit ${daysAgo === 0 ? 'earlier today' : daysAgo === 1 ? 'yesterday' : `on ${shortDay(last)}`}:</b> ${fresh ? `${fresh} ${fresh === 1 ? 'has' : 'have'} news` : 'no important news'}${moved.length > 1 ? `, biggest move ${escaped(moved[0][0])} <span class="go-${tone(moved[0][1])}">${percent(moved[0][1])}</span>` : ''}.${fresh && fresh < rows.length ? ' <button type="button">Show These First</button>' : ''}`;
    line.querySelector('button')?.addEventListener('click', () => { [now.by, now.way] = ['new', 'down']; sort(box); });
  };

  const show = (box) => {
    all('.wo-heads > [data-by]', box).forEach((head) => {
      const button = Object.assign(document.createElement('button'), { type: 'button', textContent: head.textContent, title: 'Sort' });
      button.dataset.by = head.dataset.by;
      button.addEventListener('click', () => sortBy(box, button.dataset.by));
      head.replaceWith(button);
    });
    if (!box.matches('.wo-table')) { // on a phone, where one column holds both the price and the change, a menu is clearer than headings
      const order = Object.assign(document.createElement('label'), { className: 'wo-order' });
      order.innerHTML = `<span></span><select aria-label="Sort">${Object.entries(ORDERS).map(([by, name]) => `<option value="${by}">${name}</option>`).join('')}</select>`;
      order.firstChild.after(order.lastChild);
      order.lastChild.addEventListener('change', ({ target }) => { [now.by, now.way] = [target.value, target.value === 'name' ? 'up' : target.value ? 'down' : '']; sort(box); });
      box.querySelector('.wo-heads').append(order);
    }
    all('.wo-list li', box).forEach((row, at) => {
      row.dataset.at ??= at;
      const points = pointsOf(box, row, '1M'), change = changeOf(points), said = row.querySelector('.wo-month > span');
      row.month = change;
      if (said) {
        row.querySelector('.wo-line').innerHTML = change === null ? '' : small(points.map(([, value]) => value));
        said.textContent = change === null ? '' : percent(change);
        said.className = `go-${tone(change ?? 0)}`;
      }
      row.querySelector('.wo-open')?.remove();
      const button = Object.assign(document.createElement('button'), { type: 'button', className: 'wo-open' });
      button.setAttribute('aria-label', `Quick Look at ${about(row).name}`);
      button.addEventListener('click', () => {
        now.open = row.dataset.stock;
        if (WIDE.matches && box.querySelector('.ql')) beside(box); else over(box, row);
      });
      row.append(button);
    });
    tellNews(box);
    sort(box);
    beside(box);
  };

  let waiting = false;
  const settle = () => {
    waiting = false;
    for (const box of all('.wo')) {
      if (box.shown || !window.offherdTools) continue;
      box.shown = true;
      show(box);
    }
  };
  // The Streamlit site runs this again when the page is drawn anew, so whatever an earlier run left has to go
  window.offherdLooks?.stop();
  const watch = new MutationObserver(() => { if (!waiting) { waiting = true; requestAnimationFrame(settle); } });
  const again = () => all('.wo').forEach(beside);
  let width = innerWidth, timer = 0;
  const resized = () => { if (innerWidth !== width) { width = innerWidth; clearTimeout(timer); timer = setTimeout(again, 150); if (WIDE.matches) sheet?.close(); } };
  watch.observe(document.body, { childList: true, subtree: true });
  addEventListener('resize', resized);
  window.offherdLooks = { stop: () => { watch.disconnect(); removeEventListener('resize', resized); } };
  settle();
})();
