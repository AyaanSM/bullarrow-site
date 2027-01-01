// The charts of what $10,000 became on Strategies, on both sites: a finger or the mouse shows any day, and the years and the worst fall
// can be chosen. The page already has the picture of the longest time, so nothing here is needed to see the chart. basket_view._growth writes the values.

(() => {
  const CANDLE = { 1: [5, 'a week'], 3: [15, 'three weeks'], 5: [21, 'a month'], 10: [21, 'a month'] }; // trading days
  const [WIDE, TALL, START] = [640, 250, 10000];
  const all = (find, from = document) => [...from.querySelectorAll(find)];
  const make = (tag, className = '', text = '') => Object.assign(document.createElement(tag), { className, textContent: text });
  const drawn = (tag, about) => { const part = document.createElementNS('http://www.w3.org/2000/svg', tag); for (const [name, value] of Object.entries(about)) part.setAttribute(name, value); return part; };
  const money = (value) => `$${Math.round(value).toLocaleString('en-US')}`;
  const short = (value) => `$${(value / 1000).toFixed(1)}k`;
  const date = (days, how) => new Date(days * 864e5).toLocaleDateString('en-US', { timeZone: 'UTC', ...how });

  const boxOf = (part) => part.closest('.sg-picks') ?? part.closest('.sg-top, .pr-now');
  const known = new WeakMap();
  const dataOf = (panel) => { // of the panel itself, or one for a whole list of them
    const box = panel.querySelector('[data-growth]') ?? panel.closest('[data-shared]').querySelector('[data-growth]');
    if (!known.has(box)) {
      const data = JSON.parse(box.dataset.growth);
      let sum = 0;
      for (const key of ['at', 'day']) { sum = 0; data[key] = data[key].map((step) => (sum += step)); }
      for (const key of Object.keys(data.lines)) { sum = 0; data.lines[key] = data.lines[key].map((step) => (sum += step)); }
      known.set(box, data);
    }
    return known.get(box);
  };
  const yearsOf = (chart) => chart.dataset.years ?? boxOf(chart).dataset.years ?? '10';
  // Beside the first line stand the markets and what the visitor added, at most so many that a phone can show them
  const MOST = 4;
  const added = new WeakMap(); // {the box of the strategies: {name: its color}}, in the order of adding
  const othersOf = (box) => {
    if (!added.has(box)) added.set(box, Object.fromEntries(dataOf(box).usual.map((name) => [name, ''])));
    return added.get(box);
  };
  const linesOf = (chart) => {
    const lines = JSON.parse(chart.dataset.lines), box = boxOf(chart), { styles } = dataOf(box);
    if (!box.matches('.sg-picks')) return lines;
    return [lines[0], ...Object.entries(othersOf(box)).filter(([name]) => name !== lines[0][0]).map(([name, color]) => (color ? [name, color, 2.2] : [name, ...styles[name]]))];
  };
  const isUsual = (chart) => { const { usual } = dataOf(boxOf(chart)), lines = linesOf(chart).slice(1); return lines.length === usual.length && lines.every(([name]) => usual.includes(name)); };
  // What is drawn now: the values from the first day of the chosen years, each from $10,000, and where they stand in the picture
  const viewOf = (chart) => {
    const data = dataOf(boxOf(chart)), years = yearsOf(chart), first = data.from[years], last = data.at.length - 1;
    const value = (name, at) => data.lines[name][at] / data.lines[name][first] * START, lines = linesOf(chart);
    let low = Number(chart.dataset.low), high = Number(chart.dataset.high);
    if (chart.classList.contains('live')) {
      const every = lines.flatMap(([name]) => data.lines[name].slice(first).map((one) => one / data.lines[name][first] * START));
      [low, high] = [Math.min(...every), Math.max(...every)];
      [low, high] = [low - (high - low) * .1, high + (high - low) * .06];
    }
    return { data, years, first, last, lines, value, low, high,
      x: (at) => (data.at[at] - data.at[first]) / (data.at[last] - data.at[first]), y: (amount) => (high - amount) / (high - low) };
  };

  const candles = (view, name, up, down) => {
    const { data, first, last, value, x, y } = view, size = CANDLE[view.years][0], group = drawn('g', {});
    const nearest = (day) => { let at = last; while (at > first && data.at[at] > day) at -= 1; return at; };
    const ends = [];
    for (let day = data.at[last]; day > data.at[first]; day -= size) ends.unshift(nearest(day));
    let from = first;
    for (const to of ends) {
      if (to === from) continue;
      const inside = Array.from({ length: to - from + 1 }, (_, step) => value(name, from + step)), open = inside[0], close = inside.at(-1), color = close >= open ? up : down;
      const middle = (x(from) + x(to)) / 2 * WIDE, body = Math.min((x(to) - x(from)) * WIDE * .68, WIDE * .05), top = y(Math.max(open, close)) * TALL;
      group.append(
        drawn('path', { d: `M${middle.toFixed(1)} ${(y(Math.max(...inside)) * TALL).toFixed(1)}V${(y(Math.min(...inside)) * TALL).toFixed(1)}`, stroke: color, 'stroke-width': 1.5, 'vector-effect': 'non-scaling-stroke' }),
        drawn('rect', { x: middle - body / 2, y: top, width: body, height: Math.max(Math.abs(y(open) - y(close)) * TALL, TALL * .008), fill: color }));
      from = to;
    }
    return group;
  };

  // The picture of other years than the longest. That one is the page's own
  const draw = (chart) => {
    chart.querySelector('.drawn')?.remove();
    const live = !chart.dataset.years && ('live' in chart.dataset || yearsOf(chart) !== '10' || !isUsual(chart));
    chart.classList.toggle('live', live);
    if (!live) return;
    const view = viewOf(chart), { data, first, last, lines, value, low, high, x, y } = view, box = make('div', 'drawn');
    const step = [500, 1000, 2000, 5000, 10000, 20000, 50000, 100000, 200000].find((size) => (high - low) / size < 5);
    const picture = drawn('svg', { viewBox: `0 0 ${WIDE} ${TALL}`, preserveAspectRatio: 'none', 'aria-hidden': 'true' }), beside = make('div', 'up'), below = make('div', 'along');
    for (let mark = Math.max(Math.ceil(low / step), 1) * step; mark <= high; mark += step) {
      picture.append(drawn('path', { d: `M0 ${y(mark) * TALL}H${WIDE}`, stroke: chart.dataset.grid, 'vector-effect': 'non-scaling-stroke' }));
      const said = make('span', '', `$${mark / 1000}k`);
      said.style.top = `${y(mark) * 100}%`;
      if (Math.abs(y(mark) - y(value(lines[0][0], last))) > .08) beside.append(said);
    }
    const [[main, up], ...rest] = lines, sparse = (data.at[last] - data.at[first]) / 300; // days between two points of a line
    let before = last;
    while (before > first && data.at[before] > data.at[last] - CANDLE[view.years][0]) before -= 1;
    const now = value(main, last), tone = now >= value(main, before) ? up : chart.dataset.falling, tag = make('b', '', short(now)); // of the last candle
    picture.append(drawn('path', { d: `M0 ${y(now) * TALL}H${WIDE}`, stroke: tone, 'stroke-dasharray': '3 3', 'vector-effect': 'non-scaling-stroke' }), candles(view, main, up, chart.dataset.falling));
    Object.assign(tag.style, { top: `${y(now) * 100}%`, background: tone });
    beside.append(tag);
    const every = data.lines[main].slice(first);
    for (const [side, at] of [['top', first + every.indexOf(Math.max(...every))], ['low', first + every.indexOf(Math.min(...every))]]) {
      const said = make('em', `${side}${x(at) > .5 ? ' left' : ''}`, short(value(main, at)));
      Object.assign(said.style, { left: `${x(at) * 100}%`, top: `${y(value(main, at)) * 100}%` });
      beside.append(said);
    }
    for (const [name, color, width, dashes] of [...rest].sort((one, other) => one[2] - other[2])) {
      const points = [];
      for (let at = first, from = -Infinity; at <= last; at += 1) {
        if (at < last && data.at[at] - from < sparse) continue;
        from = data.at[at];
        points.push(`${(x(at) * WIDE).toFixed(1)},${(y(value(name, at)) * TALL).toFixed(1)}`);
      }
      picture.append(drawn('polyline', { points: points.join(' '), fill: 'none', stroke: color, 'stroke-width': width, 'stroke-linejoin': 'round', 'vector-effect': 'non-scaling-stroke', ...(dashes ? { 'stroke-dasharray': dashes } : {}) }));
    }
    for (const [part, name] of [[0, 'start'], [.5, ''], [1, 'end']]) {
      const at = nearestTo(view, part), said = make('span', name, date(data.day[at], { month: 'short', year: 'numeric' }));
      if (!name) said.style.left = `${part * 100}%`;
      below.append(said);
    }
    box.append(picture, beside, below);
    chart.append(box);
  };
  const nearestTo = ({ first, last, x }, part) => {
    let [low, high] = [first, last];
    while (high - low > 1) { const middle = (low + high) >> 1; if (x(middle) < part) low = middle; else high = middle; }
    return part - x(low) < x(high) - part ? low : high;
  };

  // ------------------------------------------------ one day

  // The mark that says which line is meant
  const signOf = ([, color, , dashes], isCandle) => {
    const sign = make('i', isCandle ? 'candle' : 'line');
    if (!isCandle) sign.style.background = dashes ? `repeating-linear-gradient(90deg, ${color} 0 4px, transparent 4px 6px)` : color;
    return sign;
  };
  const readingOf = (chart) => (chart.closest('.pr-grown') ?? chart.parentElement).querySelector('[data-read]');
  let reading = null; // the chart that shows a day, and which
  const idle = (chart) => {
    const line = readingOf(chart), box = boxOf(chart);
    line.dataset.read ||= line.textContent;
    line.classList.remove('on');
    line.style.setProperty('--rows', Math.ceil((linesOf(chart).length + 1) / 2)); // so that the chart stays where it is once a day is shown
    const fall = !chart.dataset.years && box.dataset.fall && dataOf(box).falls[linesOf(chart)[0][0]][yearsOf(chart)];
    if (fall) line.replaceChildren(make('b', 'bk-dn', `Worst fall: ${fall[1]}%`), make('span', '', fall[4])); else line.textContent = line.dataset.read;
  };
  const clear = () => {
    if (!reading) return;
    reading.chart.querySelector('.sg-day')?.remove();
    idle(reading.chart);
    reading = null;
  };
  const show = (chart, at) => {
    if (reading?.chart !== chart) clear();
    const view = viewOf(chart), { data, first, last, lines, value, x, y } = view;
    at = Math.min(Math.max(at, first), last);
    const mark = make('div', 'sg-day'), line = readingOf(chart);
    line.dataset.read ||= line.textContent;
    mark.style.left = `${x(at) * 100}%`;
    line.replaceChildren(make('b', '', date(data.day[at], { month: 'short', day: 'numeric', year: 'numeric' })));
    line.classList.add('on');
    for (const [place, line_] of lines.entries()) {
      const [name, color] = line_, dot = make('i'), said = make('span'), sign = signOf(line_, !place && !chart.dataset.years);
      dot.style.top = `${y(value(name, at)) * 100}%`;
      dot.style.background = color;
      said.append(sign, make('em', '', data.titles[name]), money(value(name, at)));
      said.title = data.titles[name];
      mark.append(dot);
      line.append(said);
    }
    chart.querySelector('.sg-day')?.remove();
    chart.append(mark);
    reading = { chart, at };
  };
  const point = (event) => {
    const chart = event.target.closest?.('[data-lines]');
    if (!chart) return event.type === 'pointerdown' && clear();
    const { left, width } = chart.querySelector('img').getBoundingClientRect();
    show(chart, nearestTo(viewOf(chart), Math.min(Math.max((event.clientX - left) / width, 0), 1)));
  };
  const leave = (event) => { if (reading && event.pointerType === 'mouse' && !event.relatedTarget?.closest?.('[data-lines]')) clear(); };
  const key = (event) => {
    const chart = event.target.matches?.('[data-lines]') && event.target, step = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!chart) return;
    if (event.key === 'Escape') return clear();
    if (!step) return;
    event.preventDefault();
    const { first, last } = viewOf(chart), from = reading?.chart === chart ? reading.at : last + 1;
    show(chart, Math.max(first, from + step * (event.shiftKey ? 20 : 4)));
  };

  // ------------------------------------------------ the years and the worst fall

  const shade = (chart) => {
    chart.querySelector('.sg-fell')?.remove();
    const box = boxOf(chart);
    if (!box.dataset.fall) return;
    const view = viewOf(chart), name = view.lines[0][0], [, , from, to] = view.data.falls[name][view.years], area = make('div', 'sg-fell');
    const [left, right] = [view.x(from), view.x(to)];
    area.style.left = `${left * 100}%`;
    area.style.width = `${(right - left) * 100}%`;
    for (const [place, at] of [[0, from], [100, to]]) {
      const dot = make('i');
      dot.style.left = `${place}%`;
      dot.style.top = `${view.y(view.value(name, at)) * 100}%`;
      area.append(dot);
    }
    chart.append(area);
  };
  // The rows of the table below its first, one for each line of the chart
  const list = (panel) => {
    const chart = panel.querySelector('[data-lines]'), { titles } = dataOf(boxOf(chart)), [, ...others] = linesOf(chart), body = panel.querySelector('.sg-grown tbody'), add = panel.querySelector('.sg-add');
    body.replaceChildren(body.rows[0], ...others.map((line) => {
      const [name] = line, row = make('tr'), head = make('th'), became = make('td'), fell = make('td'), last = make('td'), off = make('button', '', '×');
      head.scope = 'row';
      head.append(signOf(line, false), titles[name]);
      became.dataset.end = name;
      Object.assign(fell.dataset, { fell: name, sign: '−' });
      off.type = 'button';
      off.dataset.off = name;
      off.setAttribute('aria-label', `Remove ${titles[name]}`);
      last.append(off);
      row.append(head, became, fell, last);
      return row;
    }));
    for (const option of add.options) option.disabled = others.some(([name]) => name === option.value);
    add.options[0].textContent = others.length < MOST ? '+ Compare With Another' : 'Remove One to Add Another';
    add.disabled = others.length >= MOST;
    const strategy = others.find(([name]) => panel.querySelector(`[data-with="${CSS.escape(name)}"]`))?.[0];
    for (const link of all('[data-with]', panel)) link.hidden = link.dataset.with !== strategy;
  };
  const update = (box) => {
    clear();
    for (const panel of all('.sg-top[data-pick]', box)) if (panel.querySelector('.sg-chart').getClientRects().length) list(panel); // in the full screen it has no offsetParent, and on phones no box of its own
    const data = dataOf(box), years = box.dataset.years ?? '10', falls = (name) => data.falls[name][years];
    for (const button of all('button[data-span]', box)) button.setAttribute('aria-pressed', String(button.dataset.span === years));
    for (const button of all('button[data-fall]', box)) button.setAttribute('aria-pressed', String(!!box.dataset.fall));
    for (const part of all('[data-end]', box)) part.textContent = money(falls(part.dataset.end)[0]);
    for (const part of all('[data-fell]', box)) {
      const share = falls(part.dataset.fell)[1];
      part.textContent = `${part.dataset.sign ?? ''}${share}%`;
      if (part.dataset.red !== undefined) part.classList.toggle('bk-dn', share - falls('SPY')[1] >= 10);
    }
    const longest = Math.max(...all('[data-rank]', box).map((row) => falls(row.dataset.rank)[0]));
    for (const row of all('[data-rank]', box)) {
      const became = falls(row.dataset.rank)[0];
      row.style.setProperty('--long', `${(became / longest * 100).toFixed(1)}%`);
      if (row.localName === 'label') row.dataset.beat = became > falls('SPY')[0] ? 'yes' : 'no';
    }
    const ranks = all('[data-rank]', box), sorted = ranks.toSorted((a, b) => falls(b.dataset.rank)[0] - falls(a.dataset.rank)[0]);
    if (sorted.some((row, at) => row !== ranks[at])) ranks[0].previousElementSibling.after(...sorted);
    for (const part of all('[data-when]', box)) part.textContent = falls(part.dataset.when)[4];
    for (const part of all('[data-back]', box)) part.textContent = falls(part.dataset.back)[5];
    for (const part of all('[data-since]', box)) part.textContent = date(data.day[data.from[years]], { month: part.dataset.since, year: 'numeric' });
    for (const part of all('[data-candle]', box.parentElement)) part.textContent = CANDLE[years][1];
    // Only the chart that can be seen. The others are drawn once they are chosen
    for (const chart of all('.sg-chart[data-lines]', box)) if (chart.offsetParent) { draw(chart); shade(chart); idle(chart); }
  };
  // ------------------------------------------------ the full screen
  // The same part of the page is shown above everything else, so its chart, its table and what was chosen stay as they are.
  // The address then ends with the word that the Charts page uses too, and Back closes it.

  const OPENED = '#full-chart';
  let big = null; // {panel, button}
  const shrink = () => {
    if (!big) return;
    const { panel, button } = big;
    big = null;
    panel.querySelector('.sg-bar')?.remove();
    panel.classList.remove('big');
    if (panel.matches(':popover-open')) panel.hidePopover();
    panel.removeAttribute('popover');
    document.documentElement.style.overflow = '';
    if (panel.isConnected) button.focus({ preventScroll: true });
  };
  const leaveFull = () => { if (location.hash === OPENED) history.back(); else shrink(); };
  const back = (event) => { // before the page's own answer to Back, which would draw all of it again
    if (!big) return;
    event.stopImmediatePropagation();
    shrink();
  };
  const grow = (button) => {
    const panel = button.closest('.sg-top'), chart = panel.querySelector('[data-lines]'), bar = make('div', 'sg-bar'), close = make('button', '', 'Close');
    close.type = 'button';
    close.dataset.shrink = '';
    bar.append(make('b', '', dataOf(boxOf(chart)).titles[linesOf(chart)[0][0]]), close);
    panel.prepend(bar);
    panel.setAttribute('popover', 'manual');
    panel.classList.add('big');
    panel.showPopover();
    document.documentElement.style.overflow = 'hidden';
    big = { panel, button };
    history.pushState(history.state, '', OPENED);
    close.focus({ preventScroll: true });
  };
  const escape = (event) => { if (big && event.key === 'Escape') { event.preventDefault(); leaveFull(); } };

  const click = (event) => {
    const full = event.target.closest?.('button[data-full]');
    if (full) return grow(full);
    if (event.target.closest?.('.sg-bar [data-shrink]')) return leaveFull();
    const off = event.target.closest?.('button[data-off]');
    if (off) {
      const box = boxOf(off), add = off.closest('.sg-top').querySelector('.sg-add');
      delete othersOf(box)[off.dataset.off];
      update(box);
      if (!event.detail) add.focus({ preventScroll: true }); // pressed with a key
      return;
    }
    const button = event.target.closest?.('button[data-span], button[data-fall]');
    if (!button) return;
    const box = boxOf(button);
    if (button.dataset.span) box.dataset.years = button.dataset.span;
    else if (box.dataset.fall) delete box.dataset.fall;
    else box.dataset.fall = 'yes';
    update(box);
  };
  const change = (event) => {
    if (event.target.matches?.('.sg-picks input[name="sg-pick"]')) {
      const box = boxOf(event.target), chart = box.querySelector(`[data-pick="${event.target.value}"] [data-lines]`);
      delete othersOf(box)[linesOf(chart)[0][0]];
      update(box);
      const own = chart.closest('.sg-top').querySelector('.sg-own'); // on a phone it stands below the list, so bring it to where it can be seen
      if (own && matchMedia('(max-width: 640px)').matches && own.getBoundingClientRect().top > innerHeight * .6) own.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
    } else if (event.target.matches?.('.sg-add')) {
      const box = boxOf(event.target), others = othersOf(box), { styles, slots } = dataOf(box), name = event.target.value;
      event.target.value = '';
      if (!name || Object.keys(others).length >= MOST) return;
      others[name] = styles[name] ? '' : slots.find((color) => !Object.values(others).includes(color)) ?? slots[0];
      update(box);
    }
    else if (event.target.matches?.('.pr-now input')) clear();
  };

  // A long list has its pictures drawn once a line of it is opened
  const opened = ({ target }) => { if (target.open && target.matches?.('[data-shared] details')) for (const chart of all(':scope > .sg-top [data-live]:not(.live)', target)) update(boxOf(chart)); };

  window.offherdGrowth?.stop();
  const heard = { pointerdown: point, pointermove: point, pointerout: leave, pointercancel: clear, keydown: key, click, change };
  for (const [name, act] of Object.entries(heard)) document.addEventListener(name, act);
  document.addEventListener('toggle', opened, true); // it doesn't bubble
  addEventListener('popstate', back, true);
  addEventListener('keydown', escape);
  window.offherdGrowth = { stop: () => { for (const [name, act] of Object.entries(heard)) document.removeEventListener(name, act); document.removeEventListener('toggle', opened, true); removeEventListener('popstate', back, true); removeEventListener('keydown', escape); shrink(); } };
})();
