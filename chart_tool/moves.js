// The days on which a stock moved a lot: a number on the chart for each, and below the chart what happened on the one that was pressed.
// Python writes the words, see big_moves.py. Whether a move lasted is counted here, from the prices on the chart.
// chart.js makes one of these for a chart with options.moves, which is the simple one on a stock's page.
//
// The first half is plain math, so that it can be tested by itself.

const DAY_OF = bar => new Date(bar.timestamp).toISOString().slice(0, 10);

// When the price was back where it stood before that day: {before, after, bar} with the trading days it took, or null for a day without prices.
// after and bar are null while it isn't back, and left counts the days since. A day that is still open doesn't count
export function lasted(daily, day) {
  const bars = daily.filter(bar => !bar.live), at = bars.findIndex(bar => DAY_OF(bar) === day);
  if (at < 1) return null;
  const before = bars[at - 1].close, up = bars[at].close > before, back = bars.findIndex((bar, i) => i > at && (up ? bar.close < before : bar.close >= before));
  return { before, up, after: back < 0 ? null : back - at, bar: back < 0 ? null : bars[back], left: bars.length - 1 - at };
}

// Places for round marks, so that none covers another one, a word or the edge. wanted are {x, y, way, half}, where y is the tip of the candle and
// way is -1 above it and 1 below. taken are boxes [left, top, right, bottom]. Gives [{x, y}] with their middles, or null for one without room
export function spread(wanted, taken, size, width, height) {
  const boxes = [...taken], half = size / 2, gap = 3;
  return wanted.map(({ x, tips, way }) => {
    if (x < 0 || x > width) return null;
    const rows = [way, -way].flatMap(side => [0, 1, 2, 3].map(step => tips[side] + side * (half + 8 + step * (size + gap)))).filter(y => y >= half + 2 && y <= height - half - 2);
    const beside = [0, -1, 1, -2, 2].map(step => Math.max(half + 2, Math.min(x + step * (size + gap + 1), width - half - 2))); // over its candle, or next to a mark that is there
    const free = spot => !boxes.some(([left, top, right, bottom]) => spot.x + half + gap > left && spot.x - half - gap < right && spot.y + half + gap > top && spot.y - half - gap < bottom);
    const spot = beside.flatMap(middle => rows.map(y => ({ x: middle, y }))).find(free);
    if (!spot) return null;
    boxes.push([spot.x - half, spot.y - half, spot.x + half, spot.y + half]);
    return spot;
  });
}

// ---------------------------------------------------------------- drawing

const MARK_SIZE = 24;
const FIRST = Date.UTC(2005, 0, 1); // no day before it is known, see fetch_past_moves.py
const KEPT = 10; // numbers at a time, the biggest ones in view. big_moves.py keeps as many of every stretch of years
const BACK = { '1Y': ['the Past Year', 366], '5Y': ['the Past 5 Years', 5 * 366], '10Y': ['the Past 10 Years', 10 * 366], All: ['All Years', Infinity] };

function registerMoves() {
  KLine.registerIndicator({
    zLevel: 1, name: 'OFFHERD_MOVES', shortName: '', series: 'price', figures: [], shouldUpdate: () => true, calc: bars => bars.map(() => ({})), createTooltipDataSource: () => ({ name: '', calcParamsText: '', features: [], legends: [] }),
    draw: ({ bounding, xAxis, yAxis, indicator }) => {
      const owner = indicator.extendData && indicator.extendData.movesOf(); // a function, as the library copies everything else
      if (owner) owner.place(bounding, xAxis, yAxis);
      return true;
    },
  });
}

class Moves {
  constructor(tool) {
    this.tool = tool;
    this.all = []; // every one that is known
    this.list = []; // those with a number now
    this.marks = [];
    this.open = null;
    this.line = el('i', { class: 'move-line', hidden: true });
    this.layer = el('div', { class: 'move-marks', role: 'group', 'aria-label': 'Big Moves' }, this.line);
    this.card = el('div', { class: 'move-card', hidden: true, 'aria-live': 'polite' });
  }

  takeData() {
    const { tool } = this, given = (tool.data.events && tool.data.events.moves) || [], days = new Set(tool.daily.map(DAY_OF)), known = JSON.stringify(given);
    this.all = given.filter(({ day }) => days.has(day));
    if (known !== this.known) this.open = null;
    this.known = known;
    this.places = null;
    this.take(this.list.filter(({ day }) => this.all.some(move => move.day === day)).map(({ day }) => this.all.find(move => move.day === day)));
    tool.chart.removeIndicator({ id: 'moves' });
    if (this.all.length) tool.chart.createIndicator({ name: 'OFFHERD_MOVES', id: 'moves', paneId: PRICE_PANE, extendData: { movesOf: () => this } }, true);
  }

  // The moves that get a number, oldest first. A card that is open stays while its day is among them
  take(list) {
    const day = this.open === null ? null : this.list[this.open]?.day, open = list.findIndex(move => move.day === day);
    this.list = list;
    this.open = open < 0 ? null : open;
    this.marks = list.map((move, i) => el('button', { type: 'button', class: `move${move.found ? '' : ' empty'}`, 'aria-label': `${i + 1}: ${this.dateOf(move.day)}, ${this.percent(move.move)}`, onclick: () => this.show(this.open === i ? null : i) }, String(i + 1)));
    this.layer.replaceChildren(this.line, ...this.marks);
    this.draw();
  }

  // Runs whenever the library draws the chart, so the numbers follow every move and every other scale
  place(bounding, xAxis, yAxis) {
    const { tool } = this, { bars } = tool, off = tool.isBusiness() || tool.layout.moves === false || tool.root.classList.contains('low');
    this.layer.hidden = off;
    if (!bars || !bars.length || !this.all.length || off) return;
    const x = i => xAxis.convertToPixel(i), y = value => yAxis.convertToPixel(value);
    if (!this.places || this.places.bars !== bars || this.places.count !== bars.length) this.places = { bars, count: bars.length, of: new Map(this.all.map(({ day }) => [day, placesOf(bars, [[day]])[0]?.[0] ?? null])) };
    const at = day => this.places.of.get(day), inView = this.all.filter(({ day }) => at(day) !== null && x(at(day)) >= 0 && x(at(day)) <= bounding.width);
    const biggest = [...inView].sort((one, other) => Math.abs(other.move) - Math.abs(one.move)).slice(0, KEPT), list = inView.filter(move => biggest.includes(move));
    if (list.map(({ day }) => day).join() !== this.list.map(({ day }) => day).join()) this.take(list);
    // The words in the top left corner, and the highest and the lowest price in view, which the library writes beside their candles
    const { from, to } = tool.chart.getVisibleRange(), seen = bars.slice(Math.max(Math.floor(from), 0), to), start = Math.max(Math.floor(from), 0);
    const words = [0, 0, tool.root.classList.contains('narrow') ? 165 : 400, 30], taken = [words];
    if (seen.length) for (const [name, better] of [['high', (a, b) => a > b], ['low', (a, b) => a < b]]) {
      const top = seen.reduce((best, bar, i) => (better(bar[name], seen[best][name]) ? i : best), 0), side = x(start + top), row = y(seen[top][name]);
      taken.push(side < bounding.width / 2 ? [side - 4, row - 14, side + 66, row + 14] : [side - 66, row - 14, side + 4, row + 14]);
    }
    const spots = spread(list.map(({ day, move }) => ({ x: x(at(day)), tips: { [-1]: y(bars[at(day)].high), 1: y(bars[at(day)].low) }, way: move > 0 ? -1 : 1 })), taken, MARK_SIZE, bounding.width, bounding.height);
    this.marks.forEach((mark, i) => {
      mark.hidden = !spots[i];
      if (spots[i]) mark.style.transform = `translate(${spots[i].x - MARK_SIZE / 2}px, ${spots[i].y - MARK_SIZE / 2}px)`;
    });
    const open = this.open === null ? null : x(at(list[this.open].day));
    this.line.hidden = open === null;
    const top = open < words[2] ? words[3] : 0; // not through the words
    if (open !== null) Object.assign(this.line.style, { transform: `translate(${open}px, ${top}px)`, height: `${bounding.height - top}px` });
  }

  // i is the place in the list, or null to close the card
  show(i) {
    this.open = i;
    this.draw();
    this.refresh(); // draws the line
  }

  refresh() {
    this.tool.chart.overrideIndicator({ id: 'moves', name: 'OFFHERD_MOVES', extendData: { movesOf: () => this } });
  }

  // The shortest range with a big move in it, for a chart that shows none
  further() {
    const newest = this.all.length && Date.parse(this.all[this.all.length - 1].day), { daily } = this.tool, last = daily.length && daily[daily.length - 1].timestamp;
    return Object.keys(BACK).find(range => this.tool.reaches(range) && last - newest < (BACK[range][1] - 2) * 864e5);
  }

  dateOf(day, long = true) {
    return new Date(`${day}T00:00:00Z`).toLocaleDateString('en-US', { timeZone: 'UTC', month: 'long', day: 'numeric', ...(long && { year: 'numeric' }) });
  }

  percent(move) {
    return `${move >= 0 ? '+' : '−'}${(100 * Math.abs(move)).toLocaleString(locale, { minimumFractionDigits: 1, maximumFractionDigits: 1 })}%`;
  }

  // A price from before a dividend is a little lower on the chart than it was, so the words name it only if none came since
  price(day, value) {
    const paid = ((this.tool.data.events || {}).paid || []).some(([when]) => when >= day);
    return paid ? null : `${this.tool.options.sign || ''}${written(value, this.tool.options.digits).replace(/([.]\d\d)00$/, '$1')}`;
  }

  last({ day }) {
    const found = lasted(this.tool.daily, day);
    if (!found) return null;
    const { before, up, after, bar, left } = found, price = this.price(day, before) || 'its earlier price';
    if (after !== null) {
      const when = `${after === 1 ? 'the next trading day' : `after ${after} trading days`}, on ${this.dateOf(DAY_OF(bar), DAY_OF(bar).slice(0, 4) !== day.slice(0, 4))}`;
      return up ? `It fell back below ${price} ${when}.` : `It was back at ${price} or higher ${when}.`;
    }
    if (!left) return 'It is too early to tell.';
    return up ? `It hasn’t closed below ${price} since.` : `It hasn’t closed at ${price} or higher since.`;
  }

  draw() {
    const { tool, list, open, card } = this, count = list.length, sheet = tool.sheet; // over the whole tool and on the Charts page the card is a sheet, and only there while a day is open
    card.hidden = !this.all.length || (sheet && open === null);
    this.marks.forEach((mark, i) => { mark.classList.toggle('on', i === open); mark.setAttribute('aria-pressed', i === open); });
    if (card.hidden) return card.replaceChildren();
    if (open === null) {
      const press = window.matchMedia('(pointer: coarse)').matches ? 'Tap' : 'Click', further = count ? null : this.further();
      return card.replaceChildren(el('h3', {}, count === KEPT ? `The ${KEPT} Biggest Moves on This Chart` : count ? `${count} Big Move${count === 1 ? '' : 's'} on This Chart` : 'No Big Moves on This Chart'),
        further ? el('button', { type: 'button', class: 'move-year', onclick: () => { tool.layout.ranged = true; tool.showRange(further); } }, `Show ${BACK[further][0]}`) : el('p', {}, count ? `${press} ${count === 1 ? 'the' : 'a'} number to see what happened that day.${tool.moved || tool.layout.range !== 'All' && tool.layout.range !== '20Y' || !(tool.daily[0].timestamp < FIRST) ? '' : ' Days before 2005 aren’t covered.'}` : ''));
    }
    const move = list[open], found = lasted(tool.daily, move.day), prices = found && [found.before, tool.daily.find(bar => DAY_OF(bar) === move.day).close].map(value => this.price(move.day, value));
    const step = (svg, name, to) => { const node = tool.button(svg, name, () => { this.show(to); }); node.disabled = to < 0 || to >= count; return node; };
    const facts = [['Did It Last?', this.last(move)], ...move.more].filter(([, text]) => text);
    card.replaceChildren(...[
      el('div', { class: 'move-head' }, sheet ? null : el('h3', {}, 'What Happened That Day?'), count > 1 ? el('div', { class: 'move-steps' }, step('left', 'Earlier Move', open - 1), el('span', {}, `${open + 1} of ${count}`), step('right', 'Later Move', open + 1)) : null, sheet ? tool.button('close', 'Close', () => this.show(null)) : null),
      el('p', { class: 'move-day' }, el('span', {}, this.dateOf(move.day)), el('b', { class: move.move > 0 ? 'up' : 'down' }, this.percent(move.move)), prices && prices[0] ? el('span', { class: 'quiet' }, `${prices[0]} to ${prices[1]}`) : null),
      el('h4', {}, move.title), move.text ? el('p', {}, move.text) : null,
      move.url ? el('p', { class: 'move-source' }, el('a', { href: move.url, target: '_blank', rel: 'noopener' }, move.link || 'Read the Filing'), el('span', {}, move.filed)) : null,
      el('dl', {}, ...facts.map(([name, text]) => el('div', {}, el('dt', {}, name), el('dd', {}, text)))), el('p', { class: 'move-note' }, move.note),
    ].filter(Boolean)); // the browser would write the word null
  }
}
