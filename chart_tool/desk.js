// What only the Charts page has around its chart: the name with its price, a list of stocks and markets beside it, what
// happened in the time on show, days with results or dividends as marks on the chart, and on a phone a row of tools with
// their names. chart.js owns the chart and asks this file with options.desk. A chart that fills the screen has the same, without the list.
//
// The first half is plain math, so that it can be tested by itself.

// What happened between two bars of list, counted from the close of the first one. That bar is in the picture too, so its highest and lowest price count,
// except where after is true: a day starts from the close of the day before
export function happened(list, from, to = list.length - 1, after = false) {
  const base = list[from], last = list[to];
  if (!base || !last || to <= from) return null;
  const out = { from: base, last, change: base.close ? last.close / base.close - 1 : 0, high: after ? list[from + 1] : base, low: after ? list[from + 1] : base, fall: 0, top: null, bottom: null };
  let top = after ? list[from + 1] : base;
  for (let i = from + 1; i <= to; i += 1) {
    const bar = list[i];
    if (bar.high > out.high.high) out.high = bar;
    if (bar.low < out.low.low) out.low = bar;
    if (bar !== top && bar.low / top.high - 1 < out.fall) [out.fall, out.top, out.bottom] = [bar.low / top.high - 1, top, bar]; // before a new top, as nobody knows which came first on a day with both
    if (bar.high > top.high) top = bar;
  }
  return out;
}

const DAY_MS = 864e5;
export const dayStart = day => Date.parse(`${day}T00:00:00Z`);

// The bar that each day falls in, as [place in bars, day, amount]. Days before the first bar or after the last one's time have none
export function placesOf(bars, days) {
  if (!bars.length) return [];
  const out = [], end = bars[bars.length - 1].timestamp + 32 * DAY_MS; // a month's bar is dated by its first day
  let at = 0;
  for (const [day, amount] of days) {
    const stamp = dayStart(day) + 23 * DAY_MS / 24;
    if (stamp < bars[0].timestamp || stamp > end) continue;
    while (at + 1 < bars.length && bars[at + 1].timestamp <= stamp) at += 1;
    out.push([at, day, amount]);
  }
  return out;
}

// How a day and the one after it went, from daily bars, or null where the prices don't reach
export function around(daily, day) {
  const at = daily.findLastIndex(bar => bar.timestamp <= dayStart(day) + 23 * DAY_MS / 24);
  if (at < 1 || daily[at].timestamp < dayStart(day)) return null;
  const move = i => (i < daily.length ? daily[i].close / daily[i - 1].close - 1 : null);
  return { day: move(at), next: move(at + 1) };
}

// Where the newest price stands, in the words of facts_line() in charts_view.py, which only knows the last saved close
export function standing(closes) {
  const last = closes[closes.length - 1], parts = [], whole = share => `${Math.round(100 * Math.abs(share))}%`;
  if (closes.length >= 240) {
    const below = 1 - last / Math.max(...closes.slice(-252));
    parts.push(below < 0.0005 ? 'at its highest close in a year' : `${whole(below)} below its highest close in a year`);
  }
  for (const count of [50, 200]) {
    if (closes.length < count) continue;
    const over = last / (closes.slice(-count).reduce((sum, close) => sum + close, 0) / count) - 1;
    parts.push(Math.abs(over) < 0.005 ? `level with its ${count}-day average` : `${whole(over)} ${over > 0 ? 'above' : 'below'} its ${count}-day average`);
  }
  return parts.length > 1 ? `${parts.slice(0, -1).join(', ')} and ${parts[parts.length - 1]}` : parts[0] || 'too newly listed for averages';
}

// What the chart shows, in one or two sentences for its headline. found comes from happened(), when is such as "in five years".
// The prices have dividends in them, so a time with one says so. A currency counted per dollar goes the other way than its name, and
// a share of an interest rate says little, so those have none
const NO_HEADLINE = /^(JPY=X|INR=X|\^(TNX|FVX|TYX|IRX))$/;
export function headline(symbol, name, found, when, paid = false) {
  if (!found || NO_HEADLINE.test(symbol)) return '';
  const whole = share => `${Math.round(100 * Math.abs(share)).toLocaleString('en-US')}%`, { change, fall } = found;
  const went = Math.abs(change) < 0.005 ? 'hardly moved' : `${change > 0 ? 'rose' : 'fell'} ${whole(change)}`;
  const deep = fall > -0.1 || (change < 0 && fall > change - 0.05) ? '' : change > 0 ? ` On the way it fell ${whole(fall)}.` : ` Its deepest fall was ${whole(fall)}.`; // a fall that is about the same as the whole isn't said twice
  return `${name} ${went} ${when}${paid ? ', with dividends' : ''}.${deep}`;
}

// A company's name as people say it
export const spoken = name => name.replace(/ \(The\)$/, '').replace(/ \((Class|Series) .\)$/i, '').replace(/,? (Inc|Corp|Corporation|Incorporated|Company|Co|Ltd|Limited|PLC|plc|N\.V|S\.A|PBC)\.?$/, '').replace(/ (Common Stock|Holdings)$/, '');

// ---------------------------------------------------------------- drawing

const MARK = 9; // half of a mark's width
const CLOSEST = 24; // marks of one kind nearer than this would hide each other, so none of that kind is drawn

function registerMarks() {
  KLine.registerIndicator({
    zLevel: 9, name: 'OFFHERD_MARKS', shortName: '', series: 'price', figures: [], shouldUpdate: () => true, calc: bars => bars.map(() => ({})), createTooltipDataSource: () => ({ name: '', calcParamsText: '', features: [], legends: [] }),
    draw: ({ ctx, bounding, xAxis, yAxis, indicator }) => {
      const { deskOf, colors } = indicator.extendData || {}, desk = deskOf && deskOf(); // a function, as the library copies everything else
      if (!desk) return true;
      desk.placed = [];
      ctx.save();
      ctx.font = `600 11px ${FONT}`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      const taken = [];
      // The highest and the lowest price are those of the numbers below the chart
      ctx.save();
      ctx.font = `500 13px ${FONT}`;
      ctx.fillStyle = ctx.strokeStyle = colors.muted;
      for (const { at, value, way } of desk.peaks) {
        const x = xAxis.convertToPixel(at), y = yAxis.convertToPixel(value), text = written(value, desk.tool.options.digits), half = ctx.measureText(text).width / 2;
        if (x < 0 || x > bounding.width) continue;
        const middle = Math.max(Math.min(x, bounding.width - half - 4), half + 8), lowest = bounding.height - 2 * MARK - 14;
        const spots = [16, 30, 44, 58].map(far => ({ far, row: y + far * way })).filter(({ far, row }) => far === 16 || (row > 12 && row < lowest)).map(spot => ({ ...spot, center: middle }));
        if (x < half + 8) spots.splice(1, 0, { far: 0, row: y - 3 * way, center: x + half + 9 }); // at the left edge there is often more room beside the bar
        const { far, row, center } = spots.map(spot => ({ ...spot, hits: desk.crossed(spot.center - half - 3, spot.center + half + 3, spot.row, xAxis, yAxis, !spot.far) })).reduce((best, spot) => (spot.hits < best.hits ? spot : best));
        if (far) {
          ctx.beginPath();
          ctx.moveTo(x, y + 3 * way);
          ctx.lineTo(x, y + (far - 8) * way);
          ctx.stroke();
        }
        const place = [text, center, row];
        ctx.save();
        ctx.strokeStyle = colors.surface; // keeps a line behind it from crossing the number
        ctx.lineWidth = 5;
        ctx.lineJoin = 'round';
        ctx.strokeText(...place);
        ctx.restore();
        ctx.fillText(...place);
      }
      ctx.restore();
      for (const [kind, letter] of [['results', 'R'], ['paid', 'D']]) {
        const seen = desk.marks[kind].map(([at, day, amount]) => ({ x: xAxis.convertToPixel(at), kind, day, amount })).filter(({ x }) => x > MARK && x < bounding.width - MARK);
        const span = seen.length > 1 ? (seen[seen.length - 1].x - seen[0].x) / (seen.length - 1) : Infinity;
        if (span < CLOSEST) continue;
        for (const mark of seen) {
          mark.y = bounding.height - MARK - 4 - (taken.some(x => Math.abs(x - mark.x) < 2 * MARK + 1) ? 2 * MARK + 3 : 0);
          taken.push(mark.x);
          ctx.beginPath();
          ctx.arc(mark.x, mark.y, MARK, 0, 2 * Math.PI);
          ctx.fillStyle = kind === 'results' ? colors.muted : colors.surface;
          ctx.strokeStyle = colors.muted;
          ctx.lineWidth = 1.2;
          ctx.fill();
          ctx.stroke();
          ctx.fillStyle = kind === 'results' ? colors.surface : colors.ink;
          ctx.fillText(letter, mark.x, mark.y + 0.5);
          desk.placed.push(mark);
        }
      }
      ctx.restore();
      const kinds = [...new Set(desk.placed.map(({ kind }) => kind))].join();
      if (kinds !== desk.keyed) {
        desk.keyed = kinds;
        setTimeout(() => desk.drawKey());
      }
      return true;
    },
  });
}

// ---------------------------------------------------------------- the parts around the chart

const SAID = { '1D': '1 Day', '5D': '5 Days', '1M': '1 Month', '3M': '3 Months', '6M': '6 Months', YTD: 'This Year', '1Y': '1 Year', '3Y': '3 Years', '5Y': '5 Years', '10Y': '10 Years', '20Y': '20 Years', All: 'All Years' };
const WHEN = { '1D': 'in one day', '5D': 'in five days', '1M': 'in one month', '3M': 'in three months', '6M': 'in six months', YTD: 'this year', '1Y': 'in one year', '3Y': 'in three years', '5Y': 'in five years', '10Y': 'in ten years', '20Y': 'in twenty years' };
const inFull = (value, places = 2) => value.toLocaleString(locale, { minimumFractionDigits: places, maximumFractionDigits: places });
const signed = value => `${value >= 0 ? '+' : '−'}${inFull(100 * Math.abs(value))}%`;
const hasCode = symbol => /\.(NS|BO)$/.test(symbol) || (isTicker(symbol) && !/[\^=]/.test(symbol)); // an index or a currency goes by its name
const wayOf = value => (value > 0 ? 'up' : value < 0 ? 'down' : '');
const fileOf = ticker => ticker.replace(/[^A-Za-z0-9.-]/g, '_');

class Desk {
  constructor(tool) {
    this.tool = tool;
    this.marks = { results: [], paid: [] };
    this.placed = [];
    this.peaks = [];
    this.quotes = {};
    this.logo = el('img', { class: 'logo', alt: '', hidden: true });
    this.logo.addEventListener('error', () => { this.logo.hidden = true; });
    this.code = el('span', { class: 'code' });
    this.price = el('b', { class: 'price' });
    this.change = el('span', {});
    this.when = el('span', { class: 'when' });
    this.head = el('div', { class: 'head' }, this.logo, el('div', { class: 'who' }, tool.symbolButton, this.code), el('div', { class: 'now' }, this.price, el('p', {}, this.change, this.when)), this.said = el('p', { class: 'said', hidden: true }),
      tool.options.opened ? Object.assign(tool.button('close', 'Close the Full Screen', () => tool.options.opened()), { className: 'shut' }) : null);
    this.story = el('h2', { class: 'story', hidden: true }); // the first thing to read, and it follows the time on show
    this.sums = el('dl', { class: 'sums' });
    this.side = el('div', { class: 'side', role: 'group', 'aria-label': 'Stocks and Markets' });
    this.kinds = el('span', { class: 'mark-key', hidden: true });
    this.gain = el('span', { class: 'gain' }); // a phone has the change over the chosen time right below its chart
    this.tip = el('div', { class: 'tip', role: 'status', hidden: true });
    const menu = (svg, name, fill, label = name) => {
      const node = tool.button(svg, label, () => (tool.menuButton === node ? tool.closeMenu() : tool.openMenu(node, fill)), name);
      node.setAttribute('aria-haspopup', 'true');
      return node;
    };
    this.foot = el('div', { class: 'foot', role: 'toolbar', 'aria-label': 'Tools' },
      menu('candles', 'Type', () => [...this.lengths(), ...tool.typeMenu()], 'Chart Type and Length of a Candle'),
      Object.assign(menu('indicators', 'Indicators', () => tool.indicatorMenu()), { className: 'indicators' }),
      menu('compare', 'Compare', () => tool.compareMenu()), menu('trend', 'Draw', () => this.drawMenu()), menu('dots', 'More', () => this.moreMenu()));
    this.onPrices = event => { Object.assign(this.quotes, event.detail); this.drawSide(); };
    window.addEventListener('offherd-list-prices', this.onPrices);
  }

  destroy() {
    window.removeEventListener('offherd-list-prices', this.onPrices);
  }

  // Once the chart is there
  watch() {
    const { tool } = this;
    tool.chart.subscribeAction('onCrosshairChange', ({ paneId, x } = {}) => this.readAt(paneId ? tool.chart.convertFromPixel({ x }, { paneId: PRICE_PANE }) : {})); // it only says where the pointer is
    tool.chart.subscribeAction('onVisibleRangeChange', () => this.soon());
    const near = event => {
      const box = tool.canvas.getBoundingClientRect(), x = event.clientX - box.left, y = event.clientY - box.top;
      return this.placed.find(mark => Math.hypot(mark.x - x, mark.y - y) < (event.pointerType === 'touch' ? 24 : MARK + 3));
    };
    let down = null;
    tool.canvas.addEventListener('pointerdown', event => { down = { x: event.clientX, y: event.clientY }; }, true);
    tool.canvas.addEventListener('pointerup', event => { if (down && Math.hypot(event.clientX - down.x, event.clientY - down.y) < 8) this.showTip(near(event)); }, true);
    tool.canvas.addEventListener('pointermove', event => { if (event.pointerType === 'mouse' && !event.buttons) this.showTip(near(event)); });
    tool.canvas.addEventListener('pointerleave', event => { if (event.pointerType === 'mouse') this.showTip(null); this.readAt({}); });
    tool.canvas.addEventListener('touchend', () => setTimeout(() => this.readAt({}), 1500), { passive: true });
  }

  soon() {
    this.waiting ||= requestAnimationFrame(() => { this.waiting = 0; if (!this.tool.root.isConnected) return; this.drawSums(); this.tell(); });
  }

  money(value) {
    const { sign, digits } = this.tool.options;
    return `${sign}${written(value, digits)}`;
  }

  // ---- the name and its price

  takeData() {
    const { tool } = this, { data, symbol } = tool, { quotes, sign } = tool.options;
    this.quotes = { ...quotes, ...this.quotes };
    this.showTip(null);
    this.logo.hidden = true;
    const root = window.offherdSite?.root;
    if (root !== undefined && sign && tool.isCompany()) { // only companies have one, and only on bullarrow.com
      this.logo.hidden = false;
      this.logo.src = `${root}/logos/${fileOf(symbol)}.webp`;
    }
    // On Markets a fund has the name of what it stands for, as in the table beside the chart
    const { grow, opened, choices } = tool.options, own = (grow || opened) && choices && !tool.isCompany();
    const name = (own && tool.heading()) || data.names[symbol] || tool.title(), code = tool.short(symbol);
    tool.symbolButton.querySelector('.words').textContent = name;
    if (tool.symbolButton.hasAttribute('aria-label')) tool.symbolButton.setAttribute('aria-label', `Change the Chart: ${name}`);
    tool.symbolButton.classList.toggle('long', name.length > 26);
    this.code.textContent = hasCode(symbol) && code !== name ? code : '';
    tool.chart.setStyles({ candle: { priceMark: { last: tool.markColor() } } });
    this.readAt({});
    this.placeMarks();
    this.drawSide();
  }

  // The newest price, or the one under the crosshair
  readAt({ dataIndex }) {
    const { tool } = this, { daily, bars } = tool;
    if (!daily || !daily.length) return;
    const bar = (bars || [])[dataIndex] || null;
    const now = bar || daily[daily.length - 1], before = bar ? bars[dataIndex - 1] : daily[daily.length - 2];
    const change = before && before.close ? now.close / before.close - 1 : null;
    this.price.textContent = this.money(now.close);
    this.change.className = change === null ? '' : wayOf(change);
    this.change.textContent = change === null ? '' : `${change >= 0 ? '+' : '−'}${inFull(Math.abs(now.close - before.close), Math.abs(now.close) < 1 && tool.options.digits === 2 ? 4 : tool.options.digits)} (${signed(change)})`;
    const within = bar && PERIODS[tool.layout.period].from === 'intraday';
    const day = new Date(now.timestamp).toLocaleString('en-US', { timeZone: tool.zone, month: 'short', day: 'numeric', ...(bar && { year: 'numeric' }), ...(within && { hour: 'numeric', minute: '2-digit' }) });
    this.when.textContent = !bar && now.live && this.day(now) === this.day({ timestamp: Date.now() }) ? (tool.root.classList.contains('narrow') ? /\d+:\d\d [AP]M/ : /\d+:\d\d [AP]M [\w ]+ time/).exec(tool.quoteText)?.[0] || 'Today' : !bar && !now.live && !tool.root.classList.contains('narrow') ? `At Close, ${day}` : bar && tool.layout.period === 'W' ? `Week of ${day}` : bar && tool.layout.period === 'M' ? new Date(now.timestamp).toLocaleString('en-US', { timeZone: tool.zone, month: 'long', year: 'numeric' }) : day;
    this.head.classList.toggle('reading', Boolean(bar));
  }

  // ---- what happened in the time on show

  drawSums() {
    const { tool } = this, { layout, bars, daily, chart } = tool;
    if (!bars || !bars.length || !daily.length) return;
    const chosen = layout.range && !tool.moved, { from, to } = chart.getVisibleRange();
    let found, name;
    if (chosen) {
      const range = RANGES[layout.range];
      let start;
      if (range.days) { // the last days that the small bars on show have
        const days = [...new Set(bars.map(bar => new Date(bar.timestamp).toISOString().slice(0, 10)))], first = dayStart(days[Math.max(days.length - range.days, 0)]), end = dayStart(days[days.length - 1]) + DAY_MS;
        start = daily.findLastIndex(bar => bar.timestamp < first);
        const small = happened(bars, Math.max(bars.findIndex(bar => bar.timestamp >= first), 0));
        found = happened(daily, Math.max(start, 0), daily.findLastIndex(bar => bar.timestamp < end), start >= 0);
        if (found && small) Object.assign(found, { fall: small.fall, top: small.top, bottom: small.bottom });
      } else found = happened(daily, startOfRange(daily, tool.since(range), false));
      name = SAID[layout.range];
    } else {
      const first = bars[Math.max(Math.ceil(from), 0)], end = bars[Math.min(to, bars.length) - 1], next = bars[Math.min(to, bars.length)];
      if (!first || !end) return;
      const within = PERIODS[layout.period].from === 'intraday', list = within ? tool.intraday : daily, until = next ? next.timestamp : Infinity;
      found = happened(list, Math.max(list.findIndex(bar => bar.timestamp >= first.timestamp), 0), list.findLastIndex(bar => bar.timestamp < until));
      name = found ? `${this.day(found.from)} to ${this.day(found.last)}` : '';
    }
    this.peaks = found ? [[found.high, 'high', -1], [found.low, 'low', 1]].flatMap(([bar, name, way]) => placesOf(bars, [[new Date(bar.timestamp).toISOString().slice(0, 10)]]).map(([at]) => ({ at: PERIODS[layout.period].from === 'intraday' ? bars.findIndex(one => one[name] === bar[name]) : at, value: bar[name], way }))) : [];
    if (layout.type === 'line' || layout.type === 'area') this.peaks = []; // a line goes through closing prices only
    chart.overrideIndicator({ id: 'marks', name: 'OFFHERD_MARKS', extendData: this.forMarks() });
    this.gain.replaceChildren(...(found ? [chosen ? name : 'In View', el('b', { class: wayOf(found.change) }, signed(found.change))] : []));
    if (tool.options.moves && !tool.options.grow) {
      const { symbol, data } = tool, code = bar => new Date(bar.timestamp).toISOString().slice(0, 10), paid = found && ((data.events || {}).paid || []).some(([day]) => day > code(found.from) && day <= code(found.last));
      const when = !found ? '' : !chosen ? `from ${name}` : WHEN[layout.range] || `since ${new Date(found.from.timestamp).toLocaleString('en-US', { timeZone: 'UTC', month: 'long', year: 'numeric' })}`;
      this.story.textContent = headline(symbol, spoken(data.names[symbol] || tool.title()), found, when, paid);
      this.story.hidden = !this.story.textContent || tool.isBusiness();
    }
    if (!found) { this.sums.replaceChildren(); return; }
    const short = chosen && layout.range === '1D' ? bar => this.hour(bar) : bar => this.day(bar), small = found.bottom && found.top && short(found.top) === short(found.bottom);
    const part = (label, value, note, way = '') => el('div', {}, el('dt', {}, label), el('dd', {}, el('b', { class: way }, value), el('span', {}, note)));
    this.sums.replaceChildren(part(chosen ? `Change, ${name}` : 'Change in View', signed(found.change), chosen ? `From ${this.money(found.from.close)}` : name, wayOf(found.change)),
      part('Highest', this.money(found.high.high), this.day(found.high)), part('Lowest', this.money(found.low.low), this.day(found.low)),
      part('Biggest Fall', found.fall ? signed(found.fall) : 'None', found.fall ? small ? short(found.top) : `${short(found.top)} to ${short(found.bottom)}` : '', found.fall ? 'down' : ''));
  }

  hour({ timestamp }) {
    return new Date(timestamp).toLocaleString('en-US', { timeZone: this.tool.zone, hour: 'numeric', minute: '2-digit' });
  }

  day(bar) {
    const { tool } = this, year = stamp => new Date(stamp).toLocaleString('en-US', { timeZone: tool.zone, year: 'numeric' }), last = tool.daily[tool.daily.length - 1];
    return new Date(bar.timestamp).toLocaleString('en-US', { timeZone: tool.zone, month: 'short', day: 'numeric', ...(year(bar.timestamp) !== year(last.timestamp) && { year: 'numeric' }) });
  }

  // ---- days with results or dividends

  placeMarks() {
    const { tool } = this, { events = {} } = tool.data, on = tool.layout.marks !== false && !tool.isBusiness() && !tool.root.classList.contains('low');
    const oldest = (one, other) => (one[0] < other[0] ? -1 : 1);
    this.marks = Object.fromEntries(['results', 'paid'].map(kind => [kind, on && tool.bars ? placesOf(tool.bars, [...(events[kind] || [])].map(item => [item].flat()).sort(oldest)) : []]));
    tool.chart.removeIndicator({ id: 'marks' });
    this.placed = [];
    tool.chart.createIndicator({ name: 'OFFHERD_MARKS', id: 'marks', paneId: PRICE_PANE, extendData: this.forMarks() }, true);
  }

  // How many points of the averages and other lines a price written there would hide
  crossed(left, right, y, xAxis, yAxis, bars = false) {
    const { tool } = this;
    let hits = 0;
    if (bars) for (let i = Math.ceil(xAxis.convertFromPixel(left)); i <= Math.min(Math.ceil(xAxis.convertFromPixel(right)), tool.bars.length - 1); i += 1)
      hits += xAxis.convertToPixel(i) > left && yAxis.convertToPixel(tool.bars[i].low) > y - 5 && yAxis.convertToPixel(tool.bars[i].high) < y + 8;
    for (const { name, result } of tool.chart.getIndicators({ paneId: PRICE_PANE })) {
      const spec = INDICATORS[name.replace('OFFHERD_', '')];
      if (!spec) continue;
      for (let i = Math.max(Math.floor(xAxis.convertFromPixel(left)), 0); i <= Math.min(Math.ceil(xAxis.convertFromPixel(right)), result.length - 1); i += 1)
        hits += spec.lines.filter(({ key }) => typeof result[i]?.[key] === 'number' && Math.abs(yAxis.convertToPixel(result[i][key]) - y) < (bars ? 7 : 10)).length;
    }
    return hits;
  }

  // The sentence below the chart comes with the last saved close. With today's price it would disagree with the numbers above it
  tell() {
    const name = document.querySelector('.st-key-chart_facts p strong'), words = name && name.nextSibling;
    if (!words || !words.data) return;
    const now = words.data.replace(/^ is .*?\.(?= |$)/, ` is ${standing(this.tool.daily.map(({ close }) => close))}.`);
    if (now !== words.data) words.data = now;
    // With the list beside it, the chart has room for the sentence next to the price
    const text = name.parentElement, beside = this.tool.root.classList.contains('beside') && !this.tool.root.classList.contains('full');
    this.said.hidden = !beside;
    this.said.replaceChildren(...(beside ? text.cloneNode(true).childNodes : []));
    const facts = text.closest('.st-key-chart_facts');
    (facts.closest('[data-testid="stLayoutWrapper"]:not(:has(> .st-key-block_about))') || facts).style.display = beside ? 'none' : '';
  }

  // What the letters stand for, only while one of them is on the chart
  drawKey() {
    const names = { moves: ['1', 'What Happened'], results: ['R', 'Results'], paid: ['D', 'Dividend'] }, { moves } = this.tool;
    const seen = Object.keys(names).filter(kind => (kind === 'moves' ? moves && !moves.layer.hidden && moves.list.length : this.placed.some(mark => mark.kind === kind)));
    this.kinds.hidden = !seen.length;
    this.kinds.replaceChildren(...seen.map(kind => el('span', {}, el('i', { class: kind }, names[kind][0]), names[kind][1])));
  }

  forMarks() {
    return { deskOf: () => this, colors: this.tool.colors };
  }

  showTip(mark) {
    if (this.shown === mark) return;
    this.shown = mark;
    this.tip.hidden = !mark;
    this.tool.canvas.classList.toggle('pointing', Boolean(mark));
    if (!mark) return;
    const { tool } = this, long = new Date(dayStart(mark.day)).toLocaleDateString('en-US', { timeZone: 'UTC', month: 'long', day: 'numeric', year: 'numeric' });
    const move = around(tool.daily, mark.day);
    this.tip.replaceChildren(...(mark.kind === 'results' ? [el('b', {}, 'Results Published'), el('span', {}, long),
      ...(move ? [el('p', {}, 'That day ', el('b', { class: wayOf(move.day) }, signed(move.day)), ...(move.next === null ? [] : ['. The day after ', el('b', { class: wayOf(move.next) }, signed(move.next))]), '.')] : [])]
      : [el('b', {}, `Dividend of ${tool.options.sign}${Number(mark.amount.toFixed(4))} a Share`), el('span', {}, long), el('p', {}, 'Whoever owned the share before this day got it.')]));
    const wide = this.tip.offsetWidth, room = tool.canvas.clientWidth;
    this.tip.style.left = `${Math.max(Math.min(mark.x - wide / 2, room - wide - 6), 6)}px`;
    this.tip.style.top = `${Math.max(mark.y - this.tip.offsetHeight - MARK - 8, 4)}px`;
  }

  // ---- the list beside the chart

  groupOf() {
    const { choices } = this.tool.options, { group } = this.tool.layout, { symbol } = this.tool;
    if (Object.hasOwn(choices, group) && (Object.hasOwn(choices[group], symbol) || this.picked === group)) return group;
    return Object.keys(choices).find(name => Object.hasOwn(choices[name], symbol)) || (Object.hasOwn(choices, group) ? group : Object.keys(choices)[0]);
  }

  // One stock or market with its price. The list and the search on a phone share it
  row(symbol, name, pick) {
    const { tool } = this, [before, now] = symbol === tool.symbol ? tool.daily.slice(-2) : [], quote = now ? [now.close, now.close / before.close - 1] : this.quotes[symbol], // never two prices for the stock on show
      code = tool.short(symbol), coded = hasCode(symbol);
    const picture = tool.options.companies && window.offherdSite?.root !== undefined && tool.options.companies.includes(symbol) ? el('img', { class: 'logo', alt: '', loading: 'lazy', src: `${window.offherdSite.root}/logos/${fileOf(symbol)}.webp` }) : null;
    const on = symbol === tool.symbol, change = quote ? quote[1] : null;
    return el('button', { type: 'button', class: `line${on ? ' on' : ''}`, 'aria-current': on && 'true', 'data-symbol': symbol, onclick: () => pick(symbol) },
      picture, el('span', { class: 'what' }, el('b', {}, coded ? code : name), coded ? el('small', {}, name) : null),
      quote ? el('span', { class: 'worth' }, el('b', {}, written(quote[0], quote[0] >= 10000 ? 0 : 2)), change === null || change === undefined ? null : el('small', { class: wayOf(change) }, signed(change))) : null);
  }

  // Asks the page for newer prices of what the list shows. Only bullarrow.com answers
  wantPrices(symbols) {
    window.dispatchEvent(new CustomEvent('offherd-list-wanted', { detail: { symbols, quotes: this.tool.options.quotes || {} } }));
  }

  drawSide() {
    const { tool } = this, { choices } = tool.options;
    if (!tool.root || !tool.root.classList.contains('beside')) return;
    const name = this.groupOf();
    const old = this.side.querySelector('.lines'), top = old && this.side.dataset.group === name ? old.scrollTop : 0;
    const button = tool.button(null, 'Choose Another List', () => (tool.menuButton === button ? tool.closeMenu() : tool.openMenu(button, () => tool.choices(Object.fromEntries(Object.keys(choices).map(key => [key, { name: key }])), name, key => {
      tool.layout.group = this.picked = key;
      tool.save();
      this.drawSide();
      this.wantPrices(Object.keys(choices[key]));
    }))), name);
    button.append(el('span', { class: 'icon', svg: 'down' }));
    button.setAttribute('aria-haspopup', 'true');
    const lines = el('div', { class: 'lines' }, ...Object.entries(choices[name]).map(([symbol, label]) => this.row(symbol, label, to => { if (to !== tool.symbol) tool.changeSymbol(to); })));
    const focused = this.side.contains(this.side.getRootNode().activeElement) && this.side.getRootNode().activeElement.dataset.symbol;
    this.side.replaceChildren(el('div', { class: 'side-head' }, button), lines);
    this.side.dataset.group = name;
    lines.scrollTop = top;
    if (focused) lines.querySelector(`[data-symbol="${CSS.escape(focused)}"]`)?.focus({ preventScroll: true });
    if (this.asked !== name) {
      this.asked = name;
      this.wantPrices(Object.keys(choices[name]));
    }
  }

  // ---- menus with names, for a phone

  lengths() {
    const { tool } = this;
    const row = el('div', { class: 'tabs still' }, ...Object.entries(PERIODS).map(([key, period]) => {
      const node = tool.button(null, `${period.name} bars`, () => { tool.setPeriod(key); tool.closeMenu(); }, period.short);
      node.disabled = period.from === 'intraday' && !tool.intraday.length;
      node.classList.toggle('on', key === tool.layout.period);
      node.setAttribute('aria-pressed', key === tool.layout.period);
      return node;
    }));
    return tool.isBusiness() ? [] : [el('h3', {}, 'One Candle Is'), row];
  }

  action(svg, name, run, { on = false, disabled = false } = {}) {
    return el('button', { type: 'button', class: `choice act${on ? ' on' : ''}`, disabled, 'aria-pressed': on ? 'true' : undefined, onclick: () => { this.tool.closeMenu(); run(); } }, el('span', { class: 'icon', svg }), el('b', {}, name));
  }

  drawMenu() {
    const { tool } = this, some = (tool.drawings[tool.symbol] || []).length > 0;
    return [...Object.entries(TOOL_GROUPS).flatMap(([name, { tools }]) => [el('h3', {}, name), el('div', { class: 'acts' }, ...tools.map(key => this.action(TOOLS[key].icon, TOOLS[key].short || TOOLS[key].name, () => tool.start(key))))]),
      el('h3', {}, 'Your Drawings'), el('div', { class: 'acts' },
        this.action('undo', 'Undo', () => tool.undoButton.click(), { disabled: !tool.steps.length }), this.action('redo', 'Redo', () => tool.redoButton.click(), { disabled: !tool.undone.length }),
        this.action('magnet', 'Snap to Candles', () => tool.magnetButton.click(), { on: tool.layout.magnet }), this.action('eye', tool.hidden ? 'Show' : 'Hide', () => tool.hideButton.click(), { disabled: !some }),
        this.action('trash', 'Remove All', () => tool.clearButton.click(), { disabled: !some }))];
  }

  moreMenu() {
    const { tool } = this, { opened } = tool.options;
    return [el('div', { class: 'acts' }, opened ? null : this.action('expand', 'Full Screen', () => tool.expand()), this.action('picture', 'Save Picture', () => tool.savePicture()), opened || tool.options.turn ? null : this.action('moon', this.isDark() ? 'Light Chart' : 'Dark Chart', () => this.turnDark())),
      ...(tool.apart.length ? [el('h3', {}, 'How Far Back'), el('div', { class: 'tabs still' }, ...tool.apart.map(key => {
        const node = tool.button(null, RANGES[key].about, () => { tool.closeMenu(); tool.layout.ranged = true; tool.showRange(key); }, key);
        node.classList.toggle('on', key === tool.layout.range && !tool.moved);
        return node;
      }))] : []),
      ...tool.choiceMenu('Price Scale', SCALES, tool.layout.scale, key => { tool.layout.scale = key; tool.drawScale(); tool.save(); })];
  }

  isDark() {
    return this.tool.colors.surface !== '#ffffff';
  }

  // The page keeps the pick, so its own button does it. It is out of sight, see charts_view.py
  turnDark() {
    document.querySelector('.st-key-look_switch button, [data-look-switch]')?.click();
  }

  // Up and down go through the list
  step(by) {
    const lines = Object.keys(this.tool.options.choices[this.groupOf()]), at = lines.indexOf(this.tool.symbol), to = lines[at + by];
    if (at >= 0 && to) this.tool.changeSymbol(to);
    return at >= 0;
  }
}
