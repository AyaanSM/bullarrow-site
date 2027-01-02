// The story chart on a US stock's page, on both sites: five years of the price beside the S&P 500, one marked day a year with what happened,
// the profit below it, Play, which walks through all of it, and what happened in any stretch that the visitor marks. story_chart.py makes the figures and the words, story_view.py the page around it.
// It draws whatever element with data-story comes onto the page, and again when its width changes.

(() => {
  const DAY = 864e5, WAIT = 4200, SPAN = 9000; // ms that a day stays, and that five years take without them
  const NARROW = 700, ROUND = 11;
  const all = (find, from = document) => [...from.querySelectorAll(find)];
  const make = (tag, about = {}, ...inside) => { const part = Object.assign(document.createElement(tag), about); part.append(...inside.filter((one) => one !== null)); return part; };
  const safe = (text) => String(text).replace(/[&<>"]/g, (sign) => `&#${sign.charCodeAt(0)};`);
  const dayOf = (number, about = {}) => new Date(number * DAY).toLocaleDateString('en-US', { timeZone: 'UTC', month: 'short', day: 'numeric', year: 'numeric', ...about });
  const numberOf = (day) => Date.parse(`${day}T00:00:00Z`) / DAY;
  const percent = (value) => { const size = Math.abs(value * 100), text = value < -.995 && value > -1 ? '99' : size.toFixed(0); return text === '0' ? '0%' : `${value < 0 ? '−' : '+'}${Number(text).toLocaleString('en-US')}%`; };
  const wayOf = (value) => (value < 0 ? 'down' : 'up');
  const dollars = (value) => `$${value.toLocaleString('en-US', value >= 1000 ? { maximumFractionDigits: 0 } : { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  const calm = matchMedia('(prefers-reduced-motion: reduce)');

  // ---------------------------------------------------------------- plain math

  // Two or three round prices for the lines behind the candles
  const steps = (low, high) => {
    const raw = (high - low) / 4, size = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].map((one) => one * size).find((one) => one >= raw);
    return Array.from({ length: 6 }, (_, i) => Math.ceil(low / step) * step + i * step).filter((one) => one > 0 && one <= high);
  };

  // Round shares of the first price, for a chart in percent
  const shares = (low, high) => {
    const raw = (high - low) / 4, size = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].map((one) => one * size).find((one) => one >= raw);
    return Array.from({ length: 7 }, (_, i) => (Math.ceil(low / step) + i) * step).filter((one) => one <= high);
  };
  const path = (rows, x, y, color) => (rows.length ? `<path d="M${rows.map(([day, price]) => `${x(day).toFixed(1)} ${y(price).toFixed(1)}`).join('L')}" fill="none" stroke="${color}" stroke-width="1.8"/>` : '');
  // The names at the ends of their lines, each two rows high, without covering each other
  const apart = (names, top, bottom) => {
    const placed = [...names].sort((a, b) => a.at - b.at);
    placed.forEach((one, i) => { one.at = Math.max(one.at, i ? placed[i - 1].at + 38 : top); });
    for (let i = placed.length - 1, limit = bottom; i >= 0; i -= 1, limit = placed[i + 1].at - 38) placed[i].at = Math.min(placed[i].at, limit);
    return placed;
  };
  // Lines and small bars in the part below the price, on its time line
  const panelOf = ({ lines, levels, range, write, clip }, x, top, tall, last, from, to) => {
    const values = lines.flatMap((one) => one.rows.map((row) => row[1])), some = lines.some((one) => one.bars), low = range?.[0] ?? Math.min(some ? 0 : Infinity, ...values, ...levels), high = range?.[1] ?? Math.max(...values, ...levels), y = (value) => top + (high - value) / (high - low || 1) * tall;
    const guides = (levels.length ? levels : [low, high]).map((value) => `<line class="grid" x1="0" x2="${last + 6}" y1="${y(value)}" y2="${y(value)}"/><text x="0" y="${y(value) - 4}">${safe(write(value))}</text>`).join('');
    const drawn = lines.map((one) => { const wide = Math.max(1, (x(to) - x(from)) / one.rows.length * .62); return one.bars ? one.rows.map(([day, value, up]) => `<rect x="${(x(day) - wide / 2).toFixed(1)}" y="${Math.min(y(value), y(0)).toFixed(1)}" width="${wide.toFixed(1)}" height="${Math.max(.6, Math.abs(y(value) - y(0))).toFixed(1)}" fill="var(--${up ? 'up' : 'down'})" opacity=".55"/>`).join('') : path(one.rows, x, y, one.color); }).join('');
    const line = lines.find((one) => !one.bars), end = line?.rows[line.rows.length - 1];
    return `${guides}<g clip-path="url(#${clip})">${drawn}</g>${end ? `<text class="name" x="${last + 10}" y="${y(end[1]) + 5}">${safe(write(end[1]))}</text>` : ''}`;
  };

  const crosses = (one, other) => one[0] < other[2] && one[2] > other[0] && one[1] < other[3] && one[3] > other[1];

  // Where the words of each marked day go: above or below its candle, in the free space. walls are boxes that no word may cover: [left, top, right, bottom].
  // Gives {side, y, left} for each: whether it stands above (-1) or below (1), the middle of its circle, and whether the words are left of it (no left: only the circle fits). Null without room
  const arrange = (marks, walls, width, top, bottom, over = false) => { // over: rather words over the candles than none
    const boxes = [], stems = [];
    return marks.map(({ x, high, low, wide }) => {
      const rows = [-1, 1].flatMap((side) => {
        const out = [];
        for (let y = side < 0 ? top + 18 : bottom - 18; side < 0 ? y < high - 34 : y > low + 34; y -= side * 12) out.push({ side, y });
        return out;
      });
      // First with the words, then the circle alone (the words are in the list below), and last the circle over the candles
      for (const [words, others] of [[true, walls], ...(over ? [[true, []]] : []), [false, walls], [false, []]]) for (const { side, y } of rows) for (const left of words ? [false, true] : [false]) {
        const more = words ? 8 + wide : 2, box = left ? [x - ROUND - more, y - 20, x + ROUND + 2, y + 24] : [x - ROUND - 2, y - 20, x + ROUND + more, y + 24], stem = [x - 3, side < 0 ? y : low, x + 3, side < 0 ? high : y];
        if (words && (box[0] < 34 || box[2] > width) || [...others, ...boxes, ...stems].some((other) => crosses(box, other)) || boxes.some((other) => crosses(stem, other))) continue;
        boxes.push(box);
        stems.push(stem);
        return words ? { side, y, left } : { side, y };
      }
      return null;
    });
  };

  // On a phone only the numbers stand in the chart, without covering each other
  const stack = (marks, top, bottom) => {
    const taken = [];
    return marks.map(({ x, high, low }) => {
      const above = [0, 1, 2].map((row) => ({ side: -1, y: top + 12 + row * 27 })).filter(({ y }) => y < high - 16), below = [0, 1, 2].map((row) => ({ side: 1, y: bottom - 14 - row * 27 })).filter(({ y }) => y > low + 16);
      const free = [...above, ...below].find(({ side, y }) => !taken.some(([left, at, from, to]) => (Math.abs(left - x) < 26 && Math.abs(at - y) < 26) || (Math.abs(left - x) < 14 && y > from - 12 && y < to + 12) || (Math.abs(left - x) < 14 && at > Math.min(y, side < 0 ? high : low) - 12 && at < Math.max(y, side < 0 ? high : low) + 12)));
      const alone = [...above, ...below].find(({ y }) => !taken.some(([left, at]) => Math.abs(left - x) < 26 && Math.abs(at - y) < 26)); // rather across a line than over another number
      const spot = free ?? alone ?? above[0] ?? below[0] ?? { side: -1, y: top + 12 };
      taken.push([x, spot.y, Math.min(spot.y, spot.side < 0 ? high : low), Math.max(spot.y, spot.side < 0 ? high : low)]);
      return spot;
    });
  };

  // What happened between two steps of story.week, both counted from 0: the stock and the S&P 500 from the close of the first to that of the last, and the big days between.
  // Week 0 stands for the first price of the chart. without is the change that is left when the moves of the big days are taken out
  const between = (story, a, b) => {
    const weeks = [[story.from, 0, 0, 0, story.first], ...story.week], [first, last] = [weeks[a], weeks[b]];
    const index = (day) => (story.beside ?? story.market).reduce((best, one) => (one[0] <= day ? one[1] : best), story.first);
    const days = story.days.filter((one) => numberOf(one.day) > first[0] && numberOf(one.day) <= last[0]), change = last[4] / first[4] - 1;
    return { from: first[0], to: last[0], change, market: index(last[0]) / index(first[0]) - 1, days, without: (1 + change) / days.reduce((all, one) => all * (1 + one.move), 1) - 1, bars: story.bars.filter((one) => one[0] >= first[0] - 10 && one[0] <= last[0] + 10) };
  };

  // The two weeks between which the price fell or rose the most
  const largest = (story, way) => {
    const closes = [story.first, ...story.week.map((one) => one[4])];
    let from = 0, best = [0, 1, 1];
    closes.forEach((price, i) => {
      if (way * (price - closes[from]) < 0) from = i;
      const ratio = price / closes[from];
      if (i > from && way * (ratio - best[2]) > 0) best = [from, i, ratio];
    });
    return best.slice(0, 2);
  };

  const said = (change) => (Math.abs(change) < .005 ? 'hardly moved' : `${change < 0 ? 'fell' : 'rose'} ${percent(change).slice(1)}`);
  // How much the big days made of a change. Ups and downs that cancel out are said to do so
  const share = (days, change, without, points) => {
    const many = days.length > 1, whom = points ? 'it' : 'the price', gone = said(without).replace('rose', 'risen').replace('fell', 'fallen');
    return `${many ? `${days.length} big days were` : 'One big day was'} part of it. ${many && Math.abs(without - change) < .015 && said(without)[0] === said(change)[0] ? `Together they almost cancel out: without them, ${whom} would also have` : `Without ${many ? 'them' : 'it'}, ${whom} would have`} ${gone}.`;
  };
  // Without a marked day. For most currencies, crops and foreign indexes nobody looks for the days, which is not the same as a calm time
  const quiet = (story, rows) => {
    if (!story.unmarked && !story.some) return 'No single day stood out, so we know of no dated reason. It moved in small steps.';
    const [least, most] = [-1, 1].map((way) => rows.reduce((best, one) => (way * (one[4] - best[4]) > 0 ? one : best)));
    return `Its highest close was ${written(story, most[4])} on ${dayOf(most[0])}, and its lowest ${written(story, least[4])} on ${dayOf(least[0])}.${story.some ? '' : " We don't look up the reasons of single days here."}`;
  };
  // A market counts in its own way: dollars, points, cents, or how much of a currency one dollar buys
  const written = (story, value) => (story.digits !== undefined ? `${story.sign}${value.toLocaleString('en-US', { minimumFractionDigits: story.digits, maximumFractionDigits: story.digits })}${story.after ?? ''}` : story.points ? value.toLocaleString('en-US', { maximumFractionDigits: 0 }) : dollars(value));
  // What a chart says above it. The page of the yen shows the dollar's price in yen, so the sentence says first what the chart shows, and then what that means for the yen
  const ALL = 999;
  const headOf = (whole, change, months, day) => (whole.turned ? `The dollar ${said(change)} against ${whole.turned} ${during(months, day)}${Math.abs(change) < .005 ? '' : `, so ${whole.turned} ${change > 0 ? 'lost' : 'gained'} ${percent(Math.abs(change / (1 + change))).slice(1)} of its value`}.` : `${whole.name} ${said(change)} ${during(months, day)}.`);
  const during = (months, day) => (months === ALL ? `since ${new Date(day * DAY).getUTCFullYear()}` : `in ${LONG[months]}`);
  const LONG = { 1: 'one month', 6: 'six months', 12: 'one year', 36: 'three years', 120: 'ten years' };

  // The story of the last months of a whole one, in the same form. The five years have their own sentence from story_chart.py. Its marks are the largest big days, five at most
  const lately = (whole, months) => {
    // Over more than a year the falls and rises are measured from week to week, and in the last year from day to day, so that both say the same of the last year
    const fine = (long, short) => (short?.length ? [...long.filter((one) => one[0] < short[0][0]), ...short] : long);
    if (months >= 60) return { ...whole, weeks: whole.week, week: fine(whole.week, whole.day), beside: fine(whole.market, whole.marketDay) };
    const start = new Date(whole.to * DAY);
    start.setUTCMonth(start.getUTCMonth() - months);
    const daily = months <= 12, from = Math.round(start / DAY), base = (daily ? whole.day : whole.week).filter((one) => one[0] >= from), line = (daily ? whole.marketDay : whole.market).filter((one) => one[0] >= base[0][0]);
    const [[day, , , , first]] = base, scale = line.length ? first / line[0][1] : 1, after = (rows) => rows.filter((one) => one[0] > day), days = whole.days.filter((one) => numberOf(one.day) > day), bars = whole.bars.filter((one) => one[0] >= day);
    const change = whole.last / first - 1, marketChange = line.length ? line[line.length - 1][1] / line[0][1] - 1 : 0, beside = whole.others ? whole.others[0].toUpperCase() + whole.others.slice(1) : whole.other === 'Average Stock' ? 'The average stock' : 'The S&P 500';
    const without = days.reduce((all, one) => all / (1 + one.move), 1 + change) - 1;
    return {
      ...whole, from: day, first, change, marketChange, market: line.map(([at, price]) => [at, price * scale]), day: daily ? after(whole.day) : null, week: daily ? after(whole.day) : after(fine(whole.week, whole.day)), beside: daily ? null : fine(line, whole.marketDay).map(([at, price]) => [at, price * scale]), weeks: after(whole.week), month: after(whole.month),
      days, marks: days.filter((one) => !whole.sure || (one.known && !/Sectors| Too$|^The Dollar (?:Fell|Rose)$/.test(one.short))).sort((a, b) => Math.abs(b.move) - Math.abs(a.move)).slice(0, 5).sort((a, b) => (a.day < b.day ? -1 : 1)), bars: bars.length > 1 && !(daily && whole.unit === 'percent') ? bars : [], daily,
      head: `${headOf(whole, change, months, day)}${whole.alone ? '' : ` ${beside} ${said(marketChange)}.`}`,
      means: days.length && !whole.some ? share(days, change, without, whole.points) : quiet(whole, base),
    };
  };

  // ---------------------------------------------------------------- what can be drawn on it

  // The price chart waits out of sight beside the story, with every price and figure of the company. What the visitor asks for is taken from it and drawn on the story's own chart
  const toolIn = (from) => { for (const one of all('*', from)) { const found = one.chartTool ?? one.shadowRoot?.chartTool ?? (one.shadowRoot && toolIn(one.shadowRoot)); if (found) return found; } return null; };
  const toolOf = (box) => { const host = box.closest('.st-key-story_box'), tool = host && toolIn(host); return tool?.maths && tool.daily?.length ? tool : null; };
  const onDay = (bar) => Math.floor(bar.timestamp / DAY);

  // Daily bars as they were paid. The file has the price of a day before a dividend less that dividend, as paid_prices() in story_chart.py says
  const asPaid = (bars, paid = []) => {
    const out = bars.map((bar) => ({ ...bar }));
    let kept = 1, end = out.length;
    const parts = [...paid].sort((a, b) => (a[0] < b[0] ? 1 : -1));
    for (const [day, amount] of parts) {
      const at = out.findIndex((bar) => onDay(bar) >= numberOf(day));
      if (at === 0) break;
      if (at < 0) continue;
      for (let i = at; i < end; i += 1) for (const key of ['open', 'high', 'low', 'close']) out[i][key] /= kept;
      end = Math.min(end, at);
      const lower = bars[at - 1].close / kept;
      kept *= lower / (lower + amount);
    }
    for (let i = 0; i < end; i += 1) for (const key of ['open', 'high', 'low', 'close']) out[i][key] /= kept;
    return out;
  };

  // The prices of the price chart as the story counts them: as paid, or what $10,000 became with dividends, which the file has already. The prices of currencies have slips that aren't drawn
  const priced = (story, tool) => {
    if (story.became) { const scale = story.last / tool.daily.findLast((bar) => onDay(bar) <= story.to).close; return tool.daily.map((bar) => ({ ...bar, open: bar.open * scale, high: bar.high * scale, low: bar.low * scale, close: bar.close * scale })); }
    if (story.kind === 'market' && !story.slips) return tool.daily.filter((bar) => bar.close > 0 && onDay(bar) >= (story.begin ?? 0));
    if (!story.slips) return asPaid(tool.daily, tool.data.events?.paid);
    const middle = (i) => { const near = tool.daily.slice(Math.max(0, i - 2), i + 3).map((bar) => bar.close).sort((a, b) => a - b); return near[Math.floor(near.length / 2)]; };
    return tool.daily.filter((bar, i) => onDay(bar) >= (story.begin ?? 0) && Math.abs(bar.close / middle(i) - 1) < .05).map((bar) => { const top = Math.max(bar.open, bar.close), low = Math.min(bar.open, bar.close); return { ...bar, high: bar.high > top * 1.03 ? top : bar.high, low: bar.low < low * .97 ? low : bar.low }; });
  };

  // The change in each full year after a day, and in the newest one so far
  const inYears = (bars, day) => {
    const ends = new Map(bars.map((bar) => [new Date(bar.timestamp).getUTCFullYear(), bar])), list = [...ends];
    return list.slice(1).map(([year, bar], i) => [onDay(bar), bar.close / list[i][1].close - 1, i === list.length - 2, year]).filter(([, , , year]) => year > new Date(day * DAY).getUTCFullYear()).map((one) => one.slice(0, 3));
  };

  // Ten years, out of the prices of the price chart. Its big days are only known for the last five
  const longer = (whole, tool, months) => {
    const bars = priced(whole, tool), start = new Date(whole.to * DAY);
    start.setUTCMonth(start.getUTCMonth() - months);
    const at = Math.max(0, bars.findLastIndex((bar) => onDay(bar) <= start / DAY)), kept = bars.slice(at), day = onDay(kept[0]), first = kept[0].close;
    const candles = (span) => { const rows = tool.maths.group(kept.slice(1), span); return rows.map((bar, i) => [i + 1 < rows.length ? onDay(kept.findLast((one) => one.timestamp < rows[i + 1].timestamp)) : whole.to, bar.open, bar.high, bar.low, bar.close]); };
    const change = whole.last / first - 1, key = { 'Operating Profit': 'operatingIncome', Sales: 'revenue' }[whole.figure], years = tool.data.figures?.[tool.symbol]?.yearly;
    const bars10 = key && years?.values[key] ? years.t.map((time, i) => [Math.floor(time / 86400), years.values[key][i] / 1e6, years.latest && i === years.t.length - 1]).filter(([when], i) => when >= day - 20 && years.values[key][i] !== null) : whole.unit === 'percent' ? inYears(bars, day) : whole.bars;
    const week = candles('W');
    return { ...whole, from: day, first, change, market: [], alone: true, known: whole.from, week, weeks: week, month: candles('M'), day: null, beside: null, bars: bars10, head: headOf(whole, change, months, day), means: `${key && bars10.length > 1 ? `${whole.figure} in 12 months went from ${tool.maths.writeFigure(bars10[0][1] * 1e6, 'money').replace('-', '−')} to ${tool.maths.writeFigure(bars10[bars10.length - 1][1] * 1e6, 'money').replace('-', '−')}. ` : ''}Big days are marked for the last five years only.` };
  };

  // Names as people say them
  const plain = (name) => name.replace(/ \(The\)$/, '').replace(/ Index$/, '');
  const SHOWN = { over: ['SMA50', 'SMA200'], technical: ['RSI', 'VOLUME'], fundamental: ['pe', 'revenue', 'netIncome', 'freeCash'] };
  const AVERAGE = /^SMA(\d+)$/;
  // What the rows below the chart offer: the usual ones first, and all others behind More
  const offers = (tool) => {
    const { INDICATORS } = tool.maths, figures = tool.data.figures?.[tool.symbol], measures = tool.data.measures ?? tool.data.figures?.measures ?? {}, has = (key) => ['yearly', 'quarterly', 'monthly'].some((every) => figures?.[every]?.values[key]);
    const volume = tool.daily.some((bar) => bar.volume), technical = Object.keys(INDICATORS).filter((key) => key !== 'SMA' && INDICATORS[key].where !== 'company' && (volume || !['VOLUME', 'VWAP', 'OBV', 'MFI', 'CMF'].includes(key)));
    const name = (key) => (AVERAGE.test(key) ? `${key.match(AVERAGE)[1]}-Day Average` : INDICATORS[key]?.name ?? measures[key]?.name), known = Object.keys(measures).filter((key) => has(key));
    const split = (keys, first) => [[...first.filter((key) => keys.includes(key))], keys.filter((key) => !first.includes(key))].map((list) => list.map((key) => [key, name(key)]));
    const market = known.filter((key) => measures[key].group === 'market');
    return { technical: split([...SHOWN.over, 'SMA20', 'SMA100', ...technical], [...SHOWN.over, ...SHOWN.technical]), fundamental: known.length ? split(known, market.length ? market : SHOWN.fundamental) : null };
  };

  // ---------------------------------------------------------------- one chart

  const start = (box, story, small) => {
    const { from, to, other: beside = 'S&P 500', short: called = story.name } = story, yearly = story.unit === 'percent', price = (value) => written(story, value), others = story.others ?? (beside === 'S&P 500' ? 'the S&P 500' : 'the average stock'), marks = (small ? [] : story.marks).map((mark) => ({ ...mark, at: numberOf(mark.day) })), part = (day) => (day - from) / (to - from);
    let time = 1, open = -1, playing = false, frame = 0, wide = 0, told = '', place = null, marked = null;

    const lead = make('p', { className: 'sty-lead', textContent: story.means ?? '' }), key = make('p', { className: 'sty-key' }), foot = make('p', { className: 'sty-foot' }), keys = box.keys ??= box.closest('.sty')?.querySelector(':scope > .mp-strip, :scope > .fund-facts'); // the key figures of a market
    const plot = make('div', { className: 'sty-plot' }), tip = make('div', { className: 'sty-tip', hidden: true });
    const button = make('button', { type: 'button', textContent: 'Play' }), slide = make('input', { type: 'range', min: 0, max: 1000, value: 1000 }), date = make('output');
    const say = make('div', { className: 'sty-say' }), list = make('ul', { className: 'sty-list' });
    slide.setAttribute('aria-label', 'Date on the Chart');
    say.setAttribute('aria-live', 'polite');
    const items = marks.map((mark, i) => {
      const press = make('button', { type: 'button', onclick: () => pick(i) }, make('i', { className: mark.known ? '' : 'none', textContent: i + 1 }), make('span', {}, mark.short, make('small', {}, dayOf(mark.at), story.kind === 'market' ? make('u', { className: wayOf(mark.move), textContent: percent(mark.move) }) : null), story.kind === 'market' ? make('em', { textContent: mark.text.length < 200 ? mark.text : mark.text.match(/^.{40,}?[.](?= [A-Z]|$)/)?.[0] ?? mark.text }) : null), make('b', { className: wayOf(mark.move), textContent: percent(mark.move) }));
      return press;
    });
    const ask = make('div', { className: 'sty-ask' }), wishes = [['Its Largest Fall', -1], ['Its Largest Rise', 1]].map(([name, way]) => make('button', { type: 'button', textContent: name, onclick: () => { const [a, b] = largest(story, way), same = marked && marked[0] === a && marked[1] === b; mark(same ? null : [a, b]); } }));
    const chosen = box.chosen ??= { over: [], below: null, beside: [], open: {} }, rows = make('div', { className: 'sty-rows', hidden: small || !box.closest('.st-key-story_box') }), notes = make('div', { className: 'sty-drawn' });
    notes.setAttribute('aria-live', 'polite');
    ask.append(...wishes, make('p', { textContent: matchMedia('(pointer: coarse)').matches ? 'Or slide your finger across the chart to see what happened in between.' : 'Or drag across the chart to see what happened in between.' }));
    list.append(...items.map((item, i) => make('li', {}, item, story.kind === 'market' && marks[i].url ? make('a', { href: marks[i].url, target: '_blank', rel: 'noopener', textContent: 'Source' }) : null)));
    box.replaceChildren(...(small ? [plot, largestDay()] : story.kind === 'market' ? [lead, key, plot, foot, say, list, rows, notes, make('details', { className: 'sty-all' }, make('summary', { textContent: story.kind === 'market' ? 'Play the Chart, or Show Its Largest Fall or Rise' : 'Play It, or See Its Largest Fall and Rise' }), make('div', { className: 'sty-play' }, button, slide, date), ask)] : [plot, ...(box.closest('.st-key-overview') ? [make('details', { className: 'sty-all sty-tools', open: Boolean(box.toolsOpen), ontoggle: (event) => { box.toolsOpen = event.currentTarget.open; } }, make('summary', { textContent: 'Add Averages, Volume, Profit or Another Index' }), rows)] : [rows]), notes, ...(matchMedia('(max-width: 760px)').matches || box.closest('.st-key-overview') ? [make('details', { className: 'sty-all sty-moves' }, make('summary', { textContent: 'Play It, or See Its Largest Fall and Rise' }), make('div', { className: 'sty-play' }, button, slide, date), ask)] : [make('div', { className: 'sty-play' }, button, slide, date), ask]), say, list]));
    box.style.minHeight = '0';

    // A small chart has no numbers: its largest day stands below it
    function largestDay() {
      const [day] = [...story.days].sort((a, b) => Math.abs(b.move) - Math.abs(a.move));
      if (!day) return make('p', { className: 'sty-day', textContent: 'No single day stood out.' });
      return make('p', { className: 'sty-day' }, 'Largest day: ', make('b', { className: wayOf(day.move), textContent: percent(day.move) }), `, ${day.url ? '' : day.short}`, day.url ? make('a', { href: day.url, target: '_blank', rel: 'noopener', textContent: day.short }) : null, make('small', { textContent: dayOf(numberOf(day.day)) }));
    }


    // The lines and the part below that the visitor asked for, with one or two sentences for each
    const extras = (tool) => {
      const { INDICATORS, group, alignCloses, trendOf, writeFigure } = tool.maths, colors = tool.colors, paid = priced(story, tool), words = [], over = [], long = story.to - story.from;
      const thin = (rows) => { const step = Math.ceil(rows.length / 320); return rows.filter((_, i) => i % step === 0 || i === rows.length - 1); };
      const inTime = (bars, values) => thin(bars.map((bar, i) => [onDay(bar), values[i]]).filter(([day, value]) => day >= from && day <= to && Number.isFinite(value)));
      // In percent, with the dividends of every line. Everything starts at the first price of the chart
      const found = chosen.beside.filter((ticker) => tool.others[ticker]?.daily.length), base = tool.daily.findLast((bar) => onDay(bar) <= from), scale = base && story.first / base.close, lines = [];
      if (base) for (const ticker of found) {
        const closes = tool.others[ticker].daily, begin = closes.findLast((bar) => onDay(bar) <= from), name = plain(tool.data.names[ticker] ?? ticker);
        if (!begin) { words.push(`${name} has no prices for all of this time. Choose a shorter one.`); continue; }
        const rows = inTime(closes, closes.map((bar) => bar.close / begin.close * story.first)), end = rows[rows.length - 1][1];
        lines.push({ name: ticker.startsWith('^') ? name.split(' ')[0] : ticker, whole: ticker.startsWith('^') ? `the ${name}` : name, rows, change: end / story.first - 1, color: colors.compared[chosen.beside.indexOf(ticker) + 1], ticker });
      }
      const own = lines.length ? tool.daily.map((bar) => ({ ...bar, open: bar.open * scale, high: bar.high * scale, low: bar.low * scale, close: bar.close * scale })) : paid;
      if (lines.length) {
        const round = (value) => Math.round(value * 100), sorted = [{ whole: story.inside ?? (story.points ? `the ${called}` : story.name), change: own[own.length - 1].close / story.first - 1 }, ...lines].sort((a, b) => b.change - a.change), points = round(sorted[0].change) - round(sorted[1].change), large = (text) => text[0].toUpperCase() + text.slice(1);
        const indexes = lines.filter((one) => one.ticker.startsWith('^')).length + (tool.symbol.startsWith('^') ? 1 : 0), none = story.kind === 'market' && !story.became && !tool.symbol.startsWith('^') ? 1 : 0; // gold or a coin pays nothing
        words.push(`${large(sorted.map((one) => `${one.whole} ${said(one.change)}`).join(', '))}. ${points ? `${large(sorted[0].whole)} did better${sorted.length > 2 ? ' than the next one' : ''} by ${points.toLocaleString('en-US')} point${points === 1 ? '' : 's'}.` : 'The first two are about level.'} Since ${dayOf(from)}, ${indexes + none > lines.length ? 'without dividends.' : `with dividends.${indexes ? ' Indexes are counted without them.' : ''}${round(own[own.length - 1].close / story.first - 1) === round(story.change) ? '' : ` Without dividends, ${story.name} ${said(story.change)}.`}`}`);
      }
      const candles = (rows) => { let at = own.findIndex((bar) => onDay(bar) > from), before = story.first; return rows.map(([day]) => { const part = []; while (at >= 0 && at < own.length && onDay(own[at]) <= day) part.push(own[at++]); const row = part.length ? [day, part[0].open, Math.max(...part.map((bar) => bar.high)), Math.min(...part.map((bar) => bar.low)), part[part.length - 1].close] : [day, before, before, before, before]; before = row[4]; return row; }); };
      const span = story.daily ? 'D' : long > 2400 ? 'M' : 'W', every = { D: 'Day', W: 'Week', M: 'Month' }[span], bars = span === 'D' ? own : group(own, span), last = (values) => values.findLast((value) => Number.isFinite(value));
      for (const key of chosen.over) {
        const color = colors.lines[chosen.over.indexOf(key) % colors.lines.length], days = key.match(AVERAGE)?.[1];
        const list = days ? own : bars, spec = INDICATORS[days ? 'SMA' : key], values = spec.calc(list, days ? [Number(days)] : spec.settings.map((one) => one.value));
        for (const line of spec.lines) {
          const rows = inTime(list, values.map((row) => row[line.key])), days = list.map(onDay), gap = new Map(days.map((day, i) => [day, i])), usual = Math.ceil(days.filter((day) => day >= from).length / 320);
          let part = []; // a line that stops and starts again, as Supertrend does, is drawn in parts
          for (const row of rows) { if (part.length && gap.get(row[0]) - gap.get(part[part.length - 1][0]) > usual) { over.push({ rows: part, color }); part = []; } part.push(row); }
          if (part.length) over.push({ rows: part, color, dots: line.type === 'circle' });
        }
        const newest = last(values.map((row) => row[spec.lines[0].key]));
        if (newest === undefined) words.push(`Its history is too short for a ${days}-day average.`);
        else if (days) { // in dollars as paid, so that a comparison with dividends doesn't change the answer
          const mean = paid.slice(-days).reduce((sum, bar) => sum + bar.close, 0) / days, gap = paid[paid.length - 1].close / mean - 1;
          words.push(`${days}-Day Average: the price is ${Math.abs(gap) < .005 ? 'at' : `${percent(gap).slice(1)} ${gap > 0 ? 'above' : 'below'}`} its average of the last ${days} days, ${price(mean)}. It shows the direction so far, not what comes next.`);
        }
        else words.push(`${spec.name}: ${spec.about}`);
      }
      let below = null;
      const key = chosen.below, spec = INDICATORS[key], measure = (tool.data.figures?.measures ?? {})[key], figures = tool.data.figures?.[tool.symbol];
      if (spec) {
        const values = spec.calc(bars, spec.settings.map((one) => one.value)), tints = [colors.lines[0], colors.lines[1], colors.muted];
        let at = 0;
        const drawn = spec.lines.map((line) => ({ bars: line.type === 'bar', color: line.type === 'bar' ? null : tints[at++], rows: bars.map((bar, i) => [onDay(bar), values[i][line.key], line.by === 'sign' ? values[i][line.key] >= 0 : bar.close >= bar.open]).filter(([day, value]) => day >= from - 6 && day <= to && Number.isFinite(value)) })).filter((one) => one.rows.length);
        const newest = last(values.map((row) => row[spec.lines.find((line) => line.type !== 'bar')?.key ?? spec.lines[0].key])), count = spec.settings[0]?.value, usual = key === 'VOLUME' ? last(values.map((row) => row.volume)) / newest - 1 : 0;
        if (drawn.length) {
          below = { title: `${spec.name}${count && key !== 'VOLUME' ? `, ${count} ${every}s` : `, Each ${every}`}`, lines: drawn, levels: spec.levels ?? [], range: spec.range, write: (value) => (spec.big ? writeFigure(value, 'shares', true) : Number(value.toFixed(Math.abs(value) < 10 ? 2 : 0)).toLocaleString('en-US')) };
          words.push(key === 'VOLUME' ? `Volume: ${below.write(last(values.map((row) => row.volume)))} shares in the newest ${every.toLowerCase()}, ${Math.abs(usual) < .05 ? 'about as many as usual' : `${percent(usual).slice(1)} ${usual > 0 ? 'more' : 'fewer'} than usual`}. It says how many traded, not why.` : `${spec.name}${spec.about.startsWith('0 to 100. ') ? `, over ${count} ${every.toLowerCase()}s, is ${below.write(newest)} on a scale from 0 to 100` : ` is ${below.write(newest)}`}. ${spec.about.replace('0 to 100. ', '')}`);
        } else words.push(`Its history is too short for ${spec.name}.`);
      } else if (measure && figures) {
        const kind = figures.monthly?.values[key] ? 'monthly' : long < 700 && figures.quarterly?.values[key] ? 'quarterly' : figures.yearly?.values[key] ? 'yearly' : 'quarterly', { t, latest, values } = figures[kind];
        const kept = t.map((time, i) => [Math.floor(time / 86400), values[key][i], Boolean(latest) && i === t.length - 1]).filter(([day, value]) => day >= from - (kind === 'monthly' ? 3 : 20) && value !== null), write = (value) => writeFigure(value, measure.unit, true).replace('-', '−');
        if (kept.length > 1) {
          const [begin, end] = [kept[0], kept[kept.length - 1]], short = end[0] - begin[0] < 330, month = (day) => dayOf(day, { day: undefined });
          // Many companies sell more in some seasons, so a quarter is held against the same one a year before
          const at = t.length - 1 - [...values[key]].reverse().findIndex((value) => value !== null), before = kind === 'quarterly' ? t.findIndex((time, i) => values[key][i] !== null && Math.abs((t[at] - time) / 86400 - 365) < 25) : -1;
          const [was, is] = [write(values[key][before] ?? 0), write(end[1])];
          words.push(short && before >= 0 ? `${measure.name}: ${is} in the newest quarter (${month(end[0])}), ${was === is ? 'the same as' : `${end[1] > values[key][before] ? 'up' : 'down'} from ${was}`} a year earlier. ${measure.about}` : short ? `${measure.name} went from ${write(begin[1])} (${month(begin[0])}) to ${write(end[1])} (${month(end[0])}). ${measure.about}` : `${measure.name}: ${trendOf(kept.map((one) => one[0] * 86400), kept.map((one) => one[1]), measure.unit, kind === 'monthly').sentence} ${measure.about}`);
          below = kind === 'monthly' ? { title: measure.name, lines: [{ color: colors.lines[1], rows: kept }], levels: [], write } : { title: `${measure.name}, ${kind === 'yearly' ? 'Each Year' : 'Each Quarter'}`, bars: kept, write, when: (day, newest, phone) => (newest || kind === 'quarterly' ? dayOf(day, { day: undefined, ...(phone && { year: undefined }) }) : dayOf(day, { day: undefined, month: undefined })) };
        } else words.push(`${measure.name} is reported too seldom for this time. Choose a longer one.`);
      }
      for (const ticker of chosen.beside) if (!tool.others[ticker]) words.push(`Getting the prices of ${plain(tool.data.names[ticker] ?? ticker)}.`);
      return { lines, over, below, candles, words };
    };

    // The rows below the chart. They stand there from the start, and a press changes this chart and nothing else
    const change = (what) => { what(); fill(); draw(); };
    const chip = (text, on, press) => { const one = make('button', { type: 'button', textContent: text, onclick: press }); if (on !== null) one.setAttribute('aria-pressed', on); return one; };
    const toggle = (key) => change(() => {
      const spec = toolOf(box).maths.INDICATORS[key];
      if (AVERAGE.test(key) || spec?.where === 'price') chosen.over = chosen.over.includes(key) ? chosen.over.filter((one) => one !== key) : [...chosen.over, key].slice(-3);
      else chosen.below = chosen.below === key ? null : key;
    });
    const hold = (list) => { chosen.beside = list; toolOf(box).setCompare(list); fill(); draw(); };
    const tint = (color) => { const one = make('i', { className: 'sty-tint' }); one.style.background = color; return one; };
    let waits = 100;
    const fill = () => {
      const tool = toolOf(box);
      if (rows.hidden) return;
      if (!tool) { if (waits > 0 && box.isConnected) { waits -= 1; clearTimeout(box.later); box.later = setTimeout(arrived, 400); } return; } // the price chart can come before or after this script
      const { technical, fundamental } = offers(tool), row = (title, ...inside) => { const one = make('div', { className: 'sty-row' }, make('span', { textContent: title }), make('div', {}, ...inside)); one.setAttribute('role', 'group'); one.setAttribute('aria-label', title); return one; };
      const isOn = (key) => chosen.over.includes(key) || chosen.below === key;
      const choice = (title, [first, rest]) => { const open = chosen.open[title], list = open ? [...first, ...rest] : [...first, ...rest.filter(([key]) => isOn(key))]; const one = row(title, ...list.map(([key, name]) => { const one = chip(name, isOn(key), () => toggle(key)), at = chosen.over.indexOf(key); if (at >= 0) one.prepend(tint(tool.colors.lines[at % tool.colors.lines.length])); return one; }), ...(rest.length ? [chip(open ? 'Fewer' : `${rest.length} More`, null, () => { chosen.open[title] = !open; fill(); })] : [])); one.classList.toggle('open', Boolean(open)); return one; };
      const names = tool.data.names, known = (ticker) => ticker in names && ticker !== tool.symbol;
      const field = make('input', { type: 'search', placeholder: 'Stock, Fund or Index', autocomplete: 'off', value: chosen.typed ?? '' }), found = make('div', { className: 'sty-found' });
      field.setAttribute('aria-label', 'Compare With a Stock, Fund or Index');
      const search = () => {
        const asked = field.value.trim().toLowerCase();
        chosen.typed = field.value;
        const score = ([ticker, name]) => (ticker.toLowerCase() === asked ? 0 : name.toLowerCase().startsWith(asked) ? 1 : ticker.toLowerCase().startsWith(asked) ? 2 : name.toLowerCase().includes(` ${asked}`) ? 3 : 9);
        const best = asked ? Object.entries(names).filter(([ticker]) => known(ticker) && !chosen.beside.includes(ticker)).map((one) => [score(one), one]).filter(([points]) => points < 9).sort((a, b) => a[0] - b[0] || a[1][1].length - b[1][1].length).slice(0, 6) : [];
        found.replaceChildren(...best.map(([, [ticker, name]]) => chip(`${plain(name)}${ticker.startsWith('^') ? '' : ` (${ticker})`}`, null, () => { chosen.typed = ''; hold([...chosen.beside, ticker].slice(-3)); })), ...(asked && !best.length ? [make('p', { textContent: 'Nothing found with this name.' })] : []));
      };
      field.addEventListener('input', search);
      const usual = ['^GSPC', '^NDX', '^DJI', 'QQQ', 'SPY'].filter((ticker) => known(ticker) && !chosen.beside.includes(ticker) && !(ticker === '^GSPC' && story.market.length && story.other !== 'Average Stock')).slice(0, 2);
      const typing = rows.contains(document.activeElement) && document.activeElement.type === 'search', open = new Map(all('.sty-row', rows).map((one) => [one.getAttribute('aria-label'), one.lastChild.scrollLeft]));
      rows.replaceChildren(choice('Technical', technical), ...(fundamental ? [choice('Fundamental', fundamental)] : []), row('Compare', ...chosen.beside.map((ticker) => { const one = chip(plain(names[ticker] ?? ticker), true, () => hold(chosen.beside.filter((other) => other !== ticker))); one.prepend(tint(tool.colors.compared[chosen.beside.indexOf(ticker) + 1])); one.append(make('i', { textContent: ' ×' })); one.setAttribute('aria-label', `Remove ${names[ticker] ?? ticker}`); return one; }), ...(chosen.beside.length < 3 ? [field] : []), ...usual.map((ticker) => chip(plain(names[ticker]), false, () => hold([...chosen.beside, ticker].slice(-3))))), found);
      for (const one of all('.sty-row', rows)) one.lastChild.scrollLeft = open.get(one.getAttribute('aria-label')) ?? 0;
      if (field.value) search();
      if (typing) field.focus();
    };
    box.renew = () => { fill(); if (chosen.over.length || chosen.below || chosen.beside.length) draw(); };
    fill();

    const bare = (mark) => !mark.known && story.kind === 'market'; // a day without a known reason has only its size and date on the chart, and says so when it is pressed and in the list
    const draw = () => {
      const width = plot.clientWidth, phone = width < NARROW;
      if (!width) return;
      const tool = small ? null : toolOf(box), extra = tool ? extras(tool) : { lines: [], over: [], below: null }, below = extra.below, bars = below?.bars ?? (below || small ? [] : story.bars), relative = extra.lines.length > 0;
      const slim = phone && story.kind === 'market', none = small || !below && !bars.length, height = small ? 150 : slim ? 256 : phone ? 312 : 380, tall = phone ? 92 : 108, gap = phone ? 46 : 50, left = phone ? 44 : 46, right = slim ? 14 : phone ? 72 : 96, top = 8;
      const [plain, span] = [[story.day && story.daily ? story.day : null, 'Day'], [story.weeks ?? story.week, 'Week'], [story.month, 'Month']].find(([rows], i) => rows && (i === 2 || rows.length <= (width - left - right) / (phone ? (story.kind === 'market' ? 3.4 : 2.1) : 3.2)));
      const candles = relative ? extra.candles(plain) : plain, others = [...(story.market.length ? [{ name: phone && beside === 'Average Stock' ? 'Average' : beside, rows: story.market, change: story.marketChange, color: '#7a7a7a' }] : []), ...extra.lines], line = others.flatMap((one) => one.rows), across = [...line, ...extra.over.flatMap((one) => one.rows)];
      const highest = Math.max(...candles.map((one) => one[2]), ...across.map((one) => one[1])), lowest = Math.min(...candles.map((one) => one[3]), ...across.map((one) => one[1]));
      const base = relative ? lowest - (highest - lowest) * .08 : lowest < highest * .45 ? 0 : Math.max(0, lowest - (highest - lowest) * .3), over = highest + (highest - base) * (phone ? .12 : .1);
      const x = (day) => left + part(Math.min(to, Math.max(from, day))) * (width - left - right), y = (price) => top + (over - price) / (over - base) * (height - top), last = width - right;
      const values = bars.length ? bars.map((one) => one[1]) : [0], most = Math.max(0, ...values), least = Math.min(0, ...values), room = tall - 22 - (least < 0 ? 18 : 0), unit = yearly ? [1, '', ''] : Math.max(most, -least) >= 1000 ? [1000, 'B', 'Billion'] : [1, 'M', 'Million'];
      const ground = height + gap + 32 + room * most / (most - least || 1), size = (value) => Math.abs(value) / (most - least || 1) * room;
      const bottom = none ? height + 4 : height + gap + 32 + room + (least < 0 ? 18 : 0), stems = bars.map((one) => (yearly && !below ? (x(numberOf(`${new Date(one[0] * DAY).getUTCFullYear()}-01-01`)) + x(one[0])) / 2 : x(one[0]))); // a year's change stands in the middle of its year
      if (stems.length > 1) stems[0] = Math.max(16, Math.min(stems[0], stems[1] - (phone ? 40 : 76))); // a year that ended before the chart begins
      const need = phone ? 42 : 78, skip = stems.length > 2 ? Math.max(1, Math.ceil(need / ((stems[stems.length - 1] - stems[1]) / (stems.length - 2) || need))) : 1;
      const thick = Math.min(phone ? 30 : 56, ...stems.slice(1).map((at, i) => at - stems[i] - 5));
      let out = (relative ? shares((base / story.first - 1), over / story.first - 1).map((one) => [story.first * (1 + one), percent(one)]) : steps(base, over).map((price) => [price, `${story.sign ?? (story.points ? '' : '$')}${price.toLocaleString('en-US', { maximumFractionDigits: Math.max(2, story.digits ?? 2) })}`])).filter(([price]) => story.kind !== 'market' || y(price) < height - 16).map(([price, text]) => `<line class="grid" x1="0" x2="${last + 6}" y1="${y(price)}" y2="${y(price)}"/><text x="0" y="${y(price) - 5}">${text}</text>`).join('');
      out += `<line class="grid" x1="0" x2="${last + 6}" y1="${height}" y2="${height}"/>`;
      const each = (width - left - right) / candles.length, body = Math.max(1.6, Math.min(7, each * .62));
      const drawn = candles.map(([day, first, high, low, close]) => { const at = x(day) - each / 2, color = `var(--${close >= first ? 'up' : 'down'})`; return `<path stroke="${color}" d="M${at.toFixed(1)} ${y(high).toFixed(1)}V${y(low).toFixed(1)}"/><rect x="${(at - body / 2).toFixed(1)}" y="${y(Math.max(first, close)).toFixed(1)}" width="${body.toFixed(1)}" height="${Math.max(1, Math.abs(y(first) - y(close))).toFixed(1)}" fill="${color}"/>`; }).join('');
      const id = `sty${Math.random().toString(36).slice(2)}`;
      out += `<clipPath id="${id}"><rect class="seen" x="-9" y="-9" height="${bottom + 12}" width="0"/></clipPath><g clip-path="url(#${id})">${others.map((one) => path(one.rows, x, y, one.color)).join('')}${drawn}${extra.over.map((one) => (one.dots ? one.rows.map(([day, value]) => `<circle cx="${x(day).toFixed(1)}" cy="${y(value).toFixed(1)}" r="1.4" fill="${one.color}"/>`).join('') : path(one.rows, x, y, one.color))).join('')}</g>`;
      if (to - from > 800) {
        const first = new Date(from * DAY).getUTCFullYear(), years = Array.from({ length: new Date(to * DAY).getUTCFullYear() - first + 1 }, (_, i) => first + i).map((year) => { const a = Math.max(from, numberOf(`${year}-01-01`)), b = Math.min(to, numberOf(`${year}-12-31`)); return [year, (x(a) + x(b)) / 2, x(b) - x(a)]; });
        out += years.filter(([, , room]) => room > 34).map(([year, at]) => `<text text-anchor="middle" x="${at}" y="${height + 19}">${year}</text>`).join('');
      } else {
        const months = [], begin = new Date(from * DAY), each = Math.ceil(44 / ((last - left) / ((to - from) / 30.4)));
        for (let at = Date.UTC(begin.getUTCFullYear(), begin.getUTCMonth() + 1, 1), i = 0; at / DAY < to - 6; i += 1, at = Date.UTC(begin.getUTCFullYear(), begin.getUTCMonth() + 1 + i, 1)) if (i % each === 0 && x(at / DAY) < last - 12) months.push(at / DAY);
        out += months.map((day) => `<text text-anchor="middle" x="${x(day)}" y="${height + 19}">${dayOf(day, { day: undefined, year: undefined })}</text>`).join('');
      }
      if (!none) out += `<text class="name" x="0" y="${height + gap + 4}">${below ? safe(below.title) : yearly ? story.figure : phone ? `${story.figure} in 12 Months, $ ${unit[2]}` : `${story.figure} in the 12 Months up to Each Date`}</text>`;
      if (below?.lines) out += panelOf({ ...below, clip: id }, x, height + gap + 26, room + 6, last, from, to);
      if (bars.length) out += bars.map(([day, value, newest], i) => {
        const at = stems[i], tip = value < 0 ? ground + size(value) + 14 : ground - size(value) - 6, amount = below ? below.write(value) : yearly ? percent(value) : `${value < 0 ? '−' : ''}${phone ? '' : '$'}${(Math.abs(value) / unit[0]).toFixed((phone || unit[0] === 1) && Math.abs(value) / unit[0] >= 100 ? 0 : 1)}${phone ? '' : unit[1]}`;
        const when = below ? below.when(day, newest, phone) : yearly ? new Date(day * DAY).getUTCFullYear() : newest || phone && i === stems.length - 1 && newest ? dayOf(day, { day: undefined, ...(phone && { year: undefined }) }) : dayOf(day, { day: undefined, ...(phone && { month: undefined }) });
        return `<g data-part="${part(Math.max(from, day))}"><rect x="${at - thick / 2}" y="${value < 0 ? ground : ground - size(value)}" width="${thick}" height="${Math.max(1, size(value))}" rx="2" fill="var(--${yearly && !below && percent(value) !== '0%' ? wayOf(value) : yearly && !below ? 'muted' : 'bars'})"/>${i === stems.length - 1 || (stems.length - 1 - i) % skip === 0 ? `<text class="name" text-anchor="middle" x="${at}" y="${tip}">${amount}</text><text text-anchor="middle" x="${at}" y="${bottom + 17}">${when}</text>` : ''}</g>`;
      }).join('') + `<line x1="0" x2="${last + 6}" y1="${ground}" y2="${ground}" stroke="var(--line)"/>`;
      // The two names at the end of their lines, apart from each other
      const short = called.length > (phone ? 8 : 12) ? (story.points ? called.split(' ')[0] : story.kind === 'market' ? 'Price' : story.ticker || 'This Stock') : called, ownEnd = candles[candles.length - 1][4];
      const ends = apart([{ name: short, at: y(ownEnd), change: relative ? ownEnd / story.first - 1 : story.change }, ...others.map((one) => ({ ...one, at: y(one.rows[one.rows.length - 1][1]) }))], top + 16, height - 16);
      out += `<g class="ends">${(slim ? [] : ends).map(({ name, at, change, color }) => `<text class="name" x="${last + 10}" y="${at - 3}"${color && color !== '#7a7a7a' ? ` style="fill: ${color}"` : ''}>${safe(name)}</text><text class="${wayOf(change)}" x="${last + 10}" y="${at + 14}">${percent(change)}</text>`).join('')}</g>`;
      // The marked days
      const near = (day) => candles.find((one) => one[0] >= day) ?? candles[candles.length - 1];
      const spots = marks.map((mark) => { const candle = near(mark.at); return { x: x(candle[0]) - each / 2, high: y(candle[2]) - 4, low: y(candle[3]) + 4, wide: Math.max(mark.short.length * 8.1, 130) }; });
      const walls = candles.map((one) => [x(one[0]) - each, y(one[2]) - 5, x(one[0]), y(one[3]) + 5]);
      const inOrder = (order) => { const got = arrange(order.map((i) => spots[i]), filled, last + 6, top, height); return spots.map((_, i) => got[order.indexOf(i)]); }, filled = [...walls, ...line.map(([day, price]) => [x(day) - 5, y(price) - 3, x(day), y(price) + 3])];
      const forward = spots.map((_, i) => i), tries = phone ? [] : [forward, [...forward].reverse(), ...forward.map((i) => [i, ...forward.filter((one) => one !== i)])].map(inOrder), worded = (got) => got.filter((spot) => spot?.left !== undefined).length;
      const found = phone ? stack(spots, top, height) : tries.reduce((best, got) => (worded(got) > worded(best) ? got : best)).map((spot, i) => spot ?? stack(spots, top, height)[i]);
      out = `<rect class="stretch" pointer-events="none" y="${top}" height="${height - top}" visibility="hidden"/><line class="edge" pointer-events="none" y1="${top}" y2="${height}" visibility="hidden"/><line class="edge" pointer-events="none" y1="${top}" y2="${height}" visibility="hidden"/>${out}`;
      out += marks.map((mark, i) => {
        const { side, y: at, left: before } = found[i], spot = spots[i], words = !phone && before !== undefined, to = spot.x + (before ? -1 : 1) * (ROUND + 9), end = before ? 'end' : 'start';
        return `<g class="mark${mark.known ? '' : ' none'}" data-i="${i}" data-part="${part(mark.at)}"><line x1="${spot.x}" x2="${spot.x}" y1="${at}" y2="${side < 0 ? spot.high : spot.low}"/><rect x="${words ? (before ? to - spot.wide : spot.x - ROUND) : spot.x - 22}" y="${at - 22}" width="${words ? spot.wide + 2 * ROUND + 9 : 44}" height="${words ? 48 : 44}" fill="transparent"/><circle cx="${spot.x}" cy="${at}" r="${ROUND}"/><text class="count" x="${spot.x}" y="${at + 4.5}">${i + 1}</text>${words ? `<text class="title" text-anchor="${end}" x="${to}" y="${at}">${bare(mark) ? `<tspan class="${wayOf(mark.move)}">${percent(mark.move)}</tspan>` : safe(mark.short)}</text><text text-anchor="${end}" x="${to}" y="${at + 18}">${bare(mark) ? '' : `<tspan class="${wayOf(mark.move)}">${percent(mark.move)}</tspan> `}${dayOf(mark.at)}</text>` : ''}</g>`;
      }).join('') + `<line class="cross" pointer-events="none" y1="${top}" y2="${bottom}" stroke="var(--ink)" stroke-dasharray="3 3" visibility="hidden"/>`;
      plot.innerHTML = `<svg height="${none ? height + 26 : bottom + 24}" role="img" aria-label="${safe(`${story.name}${story.points || story.kind === 'market' ? '' : "'s share price"} ${percent(story.change)}${story.alone ? '' : `, ${beside} ${percent(story.marketChange)}`}`)}">${out}</svg>`;
      plot.append(tip);
      if (story.kind === 'market') {
        const read = (name, change, color) => make('span', {}, make('i', { style: `background: ${color}` }), make('b', { textContent: name }), ' ', make('b', { className: wayOf(change), textContent: percent(change) }));
        key.replaceChildren(...(slim ? [read(called, relative ? ownEnd / story.first - 1 : story.change, 'linear-gradient(90deg, var(--up) 50%, var(--down) 50%)'), ...others.map((one) => read(one.name, one.change, one.color))] : []));
        const about = `${story.note ? `${story.note} ` : ''}A candle is one ${span.toLowerCase()}, green if the price rose and red if it fell.${!slim && story.market.length ? ` The gray line is ${story.others ?? beside}, starting from the same ${story.points ? 'point' : 'price'}.` : ''}${story.twin ? ` The line of ${story.others} isn't drawn, as it is almost the same.` : ''}${base > 0 && !relative ? " The scale doesn't start at zero." : ''}`;
        foot.textContent = phone ? about : '';
        if (!phone) key.append(about);
        if (keys && keys !== list.nextElementSibling) list.after(keys);
      }
      for (const mark of all('.mark', plot)) mark.addEventListener('click', () => pick(Number(mark.dataset.i)));
      place = { x, left, last, width, candles, span, each, fits: !marks.length || !phone && found.every((spot) => spot.left !== undefined) };
      const market = story.kind === 'market'; // its list gives the reasons, side by side on a computer, where the chart has the titles already
      list.classList.toggle('side', market && !phone);
      list.classList.toggle('folds', market && phone); // on a phone a press opens the reason in the list, right below the chart
      list.style.setProperty('--many', marks.length);
      if (market) items.forEach((item, i) => item.classList.toggle('told', !phone && found[i].left !== undefined));
      list.hidden = Boolean(marked) || !marks.length || !market && place.fits;
      place.relative = relative;
      notes.replaceChildren(...extra.words?.map((text) => make('p', { textContent: text })) ?? []);
      paint();
    };

    const paint = () => {
      if (!place) return;
      const now = from + time * (to - from);
      plot.querySelector('.seen').setAttribute('width', time >= 1 ? place.width + 20 : place.x(now) + 9);
      plot.querySelector('.ends').style.opacity = time >= 1 ? 1 : 0;
      for (const one of all('[data-part]', plot)) { one.style.display = Number(one.dataset.part) <= time + 1e-6 ? '' : 'none'; if (one.dataset.i) one.classList.toggle('on', Number(one.dataset.i) === open); }
      const shade = plot.querySelector('.stretch'), edges = all('.edge', plot), ends = marked && marked.map(dayAt).map(place.x);
      for (const one of [shade, ...edges]) one.setAttribute('visibility', ends ? 'visible' : 'hidden');
      if (ends) { shade.setAttribute('x', ends[0]); shade.setAttribute('width', Math.max(0, ends[1] - ends[0])); edges.forEach((edge, i) => { edge.setAttribute('x1', ends[i]); edge.setAttribute('x2', ends[i]); }); }
      wishes.forEach((wish, i) => { const pair = marked && largest(story, i ? 1 : -1); wish.setAttribute('aria-pressed', Boolean(pair && pair[0] === marked[0] && pair[1] === marked[1])); });
      items.forEach((item, i) => item.setAttribute('aria-pressed', i === open));
      slide.value = time * 1000;
      date.textContent = dayOf(Math.round(now));
      slide.setAttribute('aria-valuetext', date.textContent);
      button.textContent = playing ? 'Pause' : 'Play';
    };

    const dayAt = (week) => (week ? story.week[week - 1][0] : from), went = (value) => (Math.abs(value) < .005 ? 'hardly moved' : `${value < 0 ? 'fell' : 'rose'} ${percent(value).slice(1)}`);
    const amount = (value) => { const size = Math.abs(value); return `${value < 0 ? 'a loss of ' : ''}$${size >= 1000 ? `${(size / 1000).toFixed(1)} billion` : `${size.toFixed(size >= 10 ? 0 : 1)} million`}`; };

    // Marks a stretch, or takes the mark away
    const mark = (weeks) => { stop(); time = 1; open = -1; marked = weeks; told = ''; paint(); tell(); };
    const inside = story.inside ? story.inside : story.points ? `the ${called}` : story.name;
    const explain = () => {
      const { from: first, to: last, change, market, days, without, bars } = between(story, ...marked), shown = [...days].sort((a, b) => Math.abs(b.move) - Math.abs(a.move)).slice(0, 6).sort((a, b) => (a.day < b.day ? -1 : 1));
      const same = went(change) === 'hardly moved' && went(market) === 'hardly moved', words = [story.alone ? `${story.name} ${went(change)}.` : same ? `Neither ${inside} nor ${others} moved much.` : `${story.name} ${went(change)}, and ${others} ${went(market)}.`];
      // A long chart has big days for its last five years only, so an earlier stretch says nothing about them
      if (first < (story.known ?? first)) words.push(`We look up big days for the last five years only, since ${dayOf(story.known)}.`);
      else if (days.length) words.push(share(days, change, without, story.points));
      else if (!story.unmarked) words.push('No single day stood out, so we know of no dated reason. It moved in small steps.');
      if (bars.length > 1 && !yearly) words.push(`${story.figure[0]}${story.figure.slice(1).toLowerCase()} over 12 months went from ${amount(bars[0][1])} (${dayOf(bars[0][0], { day: undefined })}) to ${amount(bars[bars.length - 1][1])} (${dayOf(bars[bars.length - 1][0], { day: undefined })}).`);
      if (!story.daily) words.push('This counts the close of each week, so it can differ a little from figures that count every day.');
      const rows = shown.map((one) => make('details', {}, make('summary', {}, make('span', {}, one.short, make('small', { textContent: dayOf(numberOf(one.day)) })), make('b', { className: wayOf(one.move), textContent: percent(one.move) })), make('p', {}, `${one.text} `, one.url ? make('a', { href: one.url, target: '_blank', rel: 'noopener', textContent: one.link }) : null)));
      return [make('h3', { textContent: `${dayOf(first)} to ${dayOf(last)}` }), make('p', { textContent: words.join(' ') }), ...rows, ...(days.length > shown.length ? [make('p', { textContent: `These are the ${shown.length} largest. The other ${days.length - shown.length} are in the list below.` })] : [])];
    };

    const tell = () => {
      list.hidden = Boolean(marked) || !place || !marks.length || story.kind !== 'market' && place.fits;
      if (marked) { const words = explain(); say.hidden = false; say.replaceChildren(...words); told = 'marked'; return; }
      const mark = marks[open];
      let words = null;
      if (mark) words = [make('h3', {}, `${dayOf(mark.at)}: `, make('span', { className: wayOf(mark.move), textContent: percent(mark.move) }), ' in One Day'), make('p', {}, `${mark.text} `, mark.url ? make('a', { href: mark.url, target: '_blank', rel: 'noopener', textContent: mark.link }) : null)];
      else if (time >= 1) words = [make('h3', { textContent: 'What It Means' }), make('p', { textContent: `${story.means || `The S&P 500 ${story.marketChange < 0 ? 'fell' : 'rose'} ${Math.abs(story.marketChange * 100).toFixed(0)}% in the same time.`}` })];
      else if (!told || time < .02) words = [make('h3', { textContent: dayOf(from) }), make('p', { textContent: `${story.stood ?? (story.points ? 'The index stood at' : 'One share cost')} ${price(story.first)}.${story.alone ? '' : ` The gray line is ${others}, starting from the same ${story.points ? 'point' : 'price'}.`}` })];
      if (story.kind === 'market') say.hidden = (!mark || !playing && plot.clientWidth < NARROW) && time >= 1; // its meaning stands above the chart
      if (words && words.map((one) => one.textContent).join() !== told) { told = words.map((one) => one.textContent).join(); say.replaceChildren(...words); }
    };

    const stop = () => { playing = false; cancelAnimationFrame(frame); };
    const pick = (i) => { stop(); marked = null; time = Math.max(time, part(marks[i].at)); open = open === i ? -1 : i; paint(); tell(); };
    const play = () => {
      if (playing) { stop(); paint(); return; }
      if (time >= 1 || marked) { time = 0; open = -1; told = ''; marked = null; }
      playing = true;
      tell();
      let before = performance.now(), wait = time === 0 ? 2600 : 0;
      const step = (now) => {
        if (!playing || !box.isConnected) return;
        const passed = Math.min(100, now - before);
        before = now;
        if (wait > 0) wait -= passed;
        else {
          const was = time;
          time = Math.min(1, time + (calm.matches ? 1 : passed / SPAN));
          const next = marks.findIndex((mark) => part(mark.at) > was + 1e-9 && part(mark.at) <= time);
          if (next >= 0) { time = part(marks[next].at); open = next; wait = WAIT; tell(); }
          else if (time >= 1) { playing = false; open = -1; tell(); }
        }
        paint();
        if (playing) frame = requestAnimationFrame(step);
      };
      paint();
      frame = requestAnimationFrame(step);
    };
    button.addEventListener('click', play);
    slide.addEventListener('input', () => { stop(); marked = null; time = slide.value / 1000; open = -1; if (time < 1) marks.forEach((mark, i) => { if (part(mark.at) <= time) open = i; }); paint(); tell(); });

    // Dragging marks a stretch. On a touch screen only sideways, as up and down scrolls the page
    let grip = null;
    const weekAt = (event) => { const at = event.clientX - plot.getBoundingClientRect().left; let best = 0; for (let i = 1; i <= story.week.length; i += 1) if (Math.abs(place.x(dayAt(i)) - at) < Math.abs(place.x(dayAt(best)) - at)) best = i; return best; };
    plot.addEventListener('pointerdown', (event) => { if (place && event.button === 0) grip = { x: event.clientX, week: weekAt(event), moved: false }; });
    plot.addEventListener('pointermove', (event) => {
      if (!grip || !grip.moved && Math.abs(event.clientX - grip.x) < 12) return;
      if (!grip.moved) { grip.moved = true; plot.setPointerCapture(event.pointerId); }
      const now = weekAt(event);
      if (now !== grip.week) mark([Math.min(grip.week, now), Math.max(grip.week, now)]);
    });
    plot.addEventListener('pointerup', () => { if (grip && !grip.moved && marked) mark(null); setTimeout(() => { grip = null; }); });
    plot.addEventListener('pointercancel', () => { grip = null; });
    plot.addEventListener('click', (event) => { if (grip?.moved) event.stopPropagation(); }, true);

    // The price of the week or month under the pointer
    plot.addEventListener('pointermove', (event) => {
      const at = event.clientX - plot.getBoundingClientRect().left, cross = plot.querySelector('.cross'), i = place ? Math.floor((at - place.left) / place.each) : -1, candle = place?.candles[i];
      const off = playing || grip?.moved || !candle || part(candle[0]) > time + .01 || event.pointerType === 'touch';
      tip.hidden = off;
      cross.setAttribute('visibility', off ? 'hidden' : 'visible');
      if (off) return;
      tip.textContent = `${place.span === 'Day' ? '' : `${place.span} to `}${dayOf(candle[0])}: ${place.relative ? percent(candle[4] / story.first - 1) : price(candle[4])}`;
      tip.style.left = `${Math.max(0, Math.min(place.width - tip.offsetWidth, at - tip.offsetWidth / 2))}px`;
      cross.setAttribute('x1', at); cross.setAttribute('x2', at);
    });
    plot.addEventListener('pointerleave', () => { tip.hidden = true; plot.querySelector('.cross')?.setAttribute('visibility', 'hidden'); });

    const sizes = new ResizeObserver(() => { if (!box.isConnected) { sizes.disconnect(); stop(); } else if (plot.clientWidth !== wide) { wide = plot.clientWidth; draw(); } });
    sizes.observe(plot);
    tell();
    return () => { stop(); sizes.disconnect(); };
  };

  // ---------------------------------------------------------------- the time on the chart

  // Draws one body of the page, with the sentence that belongs to its time
  const tellOf = (body, months) => {
    const box = body.querySelector('[data-story]'), title = body.querySelector('h2'), whole = JSON.parse(box.dataset.story), story = months > 60 ? longer(whole, toolOf(box), months) : lately(whole, months);
    box.stop?.();
    title.textContent = story.head;
    box.stop = start(box, story, body.classList.contains('small'));
  };
  const settle = () => {
    waiting = false;
    for (const whole of all('.sty')) {
      const spans = all('.sty-tabs button', whole), chosen = () => Number(spans.find((one) => one.getAttribute('aria-pressed') === 'true')?.dataset.months ?? 60);
      for (const box of all('[data-story]', whole)) if (box.drawn !== box.dataset.story) { box.drawn = box.dataset.story; tellOf(box.closest('.sty-body'), chosen()); }
      if (whole.ready) continue;
      whole.ready = true;
      const young = all('[data-story]', whole).map((box) => { const { from, to } = JSON.parse(box.dataset.story); return (to - from) / 30.4; })[0];
      for (const span of spans) {
        if (Number(span.dataset.months) > 60) { span.hidden = true; }
        else if (Number(span.dataset.months) < 60 && Number(span.dataset.months) > young - 1) span.remove();
        else if (span.dataset.months === '60' && young < 59) span.textContent = 'All';
        span.addEventListener('click', () => { for (const one of spans) one.setAttribute('aria-pressed', one === span); for (const body of all('.sty-body', whole)) if (Number(span.dataset.months) <= 60 || !body.classList.contains('small')) tellOf(body, Number(span.dataset.months)); });
      }
    }
  };
  // The prices and figures behind the rows have come, or more of them. Ten years stand above a chart once it has them
  const arrived = () => {
    for (const box of all('.sty-body:not(.small) [data-story]')) {
      const tool = toolOf(box), long = tool && box.closest('.sty').querySelector('[data-months="120"]');
      if (!tool) continue;
      if (long && onDay(tool.daily[0]) <= JSON.parse(box.dataset.story).to - 3640) long.hidden = false;
      const every = box.closest('.sty').querySelector('[data-months="999"]'), { to, begin = 0 } = JSON.parse(box.dataset.story), old = to - Math.max(begin, onDay(tool.daily[0]));
      if (every && (old > 4000 || old > 2100 && old < 3640)) every.hidden = false; // not where it would show the same as 5 or 10 years
      box.renew?.();
    }
  };
  let waiting = false;
  window.offherdStory?.stop();
  window.addEventListener?.('offherd-chart', arrived);
  const watch = new MutationObserver(() => { if (!waiting) { waiting = true; requestAnimationFrame(settle); } });
  watch.observe(document.body, { childList: true, subtree: true });
  window.offherdStory = { stop: () => { watch.disconnect(); removeEventListener('offherd-chart', arrived); }, asPaid, shares, apart, arrange, stack, steps, between, largest, lately };
  settle();
})();
