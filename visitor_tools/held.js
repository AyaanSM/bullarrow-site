// The charts on Top Investors, on both sites: the price, the shares that an investor reported in each quarter (or how many investors bought and sold)
// and the company's profit below each other, on one line of time. investor_story.py makes the figures, investor_story_view.py the page around them.
// The row of faces or logos above changes which one is open. Everything is on the page already, so nothing is loaded for it.

(() => {
  const DAY = 864e5, NARROW = 520, QUARTER = 91.3;
  const all = (find, from = document) => [...from.querySelectorAll(find)];
  const dayOf = (number, about) => new Date(number * DAY).toLocaleDateString('en-US', { timeZone: 'UTC', month: 'short', year: 'numeric', ...about });
  const count = (value) => { const [size, sign] = [[1e9, 'B'], [1e6, 'M'], [1e3, 'K'], [1, '']].find(([one]) => Math.abs(value) >= one * 0.9995) ?? [1, '']; return `${(Math.abs(value) / size).toFixed(size > 1 && Math.abs(value) / size < 99.95 ? 1 : 0).replace(/\.0$/, '')}${sign}`; };
  const dollars = (value) => `$${value.toLocaleString('en-US', value >= 1000 ? { maximumFractionDigits: 0 } : { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  const millions = (value) => `${value < 0 ? '−' : ''}$${count(value * 1e6)}`;
  const safe = (text) => String(text).replace(/[&<>"]/g, (sign) => `&#${sign.charCodeAt(0)};`);

  // Two to four round prices for the lines behind the candles
  const steps = (low, high) => {
    const raw = (high - low) / 3, size = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].map((one) => one * size).find((one) => one >= raw);
    return Array.from({ length: 6 }, (_, i) => Math.ceil(low / step) * step + i * step).filter((one) => one > 0 && one <= high);
  };

  const draw = (box, story) => {
    const width = box.clientWidth, phone = width < NARROW;
    if (!width) return;
    const left = 0, right = phone ? 58 : 64, last = width - right, { from, to, candles } = story, span = to - from || 1;
    const x = (day) => left + (Math.min(to, Math.max(from, day)) - from) / span * (last - left);
    const out = [], text = (at, y, words, kind = '', anchor = 'start') => out.push(`<text x="${at.toFixed(1)}" y="${y.toFixed(1)}" class="${kind}" text-anchor="${anchor}">${safe(words)}</text>`);
    const rect = (a, y, wide, tall, color, more = '') => out.push(`<rect x="${a.toFixed(1)}" y="${y.toFixed(1)}" width="${Math.max(0.6, wide).toFixed(1)}" height="${Math.max(0.6, tall).toFixed(1)}" fill="${color}" ${more}/>`);
    const line = (y) => out.push(`<path d="M0 ${y.toFixed(1)}H${last}" stroke="var(--hs-faint)"/>`);

    // The parts, from the top: [first pixel, last pixel]
    const price = [26, phone ? 196 : 238], owns = [price[1] + 34, price[1] + (phone ? 112 : 130)], earns = story.bars.length ? [owns[1] + 36, owns[1] + (phone ? 84 : 94)] : null;
    const bottom = (earns ?? owns)[1], height = bottom + 24;

    // The quarter of the largest step stands out through the price and the shares
    const mark = story.mark, band = mark && [x(mark[0] - QUARTER), x(mark[0])];
    if (band) rect(band[0], price[0] - 6, Math.max(3, band[1] - band[0]), owns[1] - price[0] + 6, 'var(--hs-ink)', 'fill-opacity=".09"');

    // Years, or quarters on a short chart, under everything
    const years = [];
    for (let year = new Date(from * DAY).getUTCFullYear(); year <= new Date(to * DAY).getUTCFullYear(); year += 1) years.push([Date.UTC(year, 0, 1) / DAY, year]);
    const short = span < 500, room = (last - left) / span * 365;
    if (short) {
      for (let at = new Date(from * DAY), i = 0; i < 9; i += 1) {
        const day = Date.UTC(at.getUTCFullYear(), Math.floor(at.getUTCMonth() / 3) * 3 + 3 * i, 1) / DAY;
        if (day >= from - 5 && day < to - 25) text(x(day), height - 6, dayOf(day, phone ? { year: undefined } : {}));
      }
    } else years.forEach(([day, year], i) => {
      const a = x(day), b = x(day + 365);
      if (day > from) out.push(`<path d="M${a.toFixed(1)} ${price[0]}V${bottom}" stroke="var(--hs-faint)"/>`);
      if (b - a > 26 && (room > 40 || i % 2 === 0)) text((a + b) / 2, height - 6, phone && room < 60 ? `’${String(year).slice(2)}` : year, '', 'middle');
    });

    // The price
    const highest = Math.max(...candles.map((one) => one[2])), lowest = Math.min(...candles.map((one) => one[3])), base = lowest < highest * 0.4 ? 0 : lowest - (highest - lowest) * 0.08;
    const y = (value) => price[1] - (value - base) / (highest - base) * (price[1] - price[0]);
    text(0, 12, 'Share Price', 'name');
    for (const value of steps(base, highest)) { line(y(value)); text(last + 6, y(value) + 4, Math.abs(y(value) - y(story.last)) < 15 ? '' : `$${value.toLocaleString('en-US', { maximumFractionDigits: 2 })}`); }
    const each = (last - left) / candles.length, body = Math.max(1.4, Math.min(8, each * 0.64));
    for (const [day, first, high, low, close] of candles) {
      const at = Math.max(body / 2, x(day) - each / 2), color = `var(--hs-${close >= first ? 'up' : 'down'})`;
      out.push(`<path stroke="${color}" d="M${at.toFixed(1)} ${y(high).toFixed(1)}V${y(low).toFixed(1)}"/>`);
      rect(at - body / 2, y(Math.max(first, close)), body, Math.abs(y(first) - y(close)), color);
    }
    text(last + 6, y(story.last) + 4, dollars(story.last), 'strong');

    // The shares in each report, or who bought and who sold
    line(owns[1]);
    if (story.held) {
      const most = Math.max(...story.held.map((one) => one[1])), tall = owns[1] - owns[0] - 24;
      text(0, owns[0] - 8, phone ? 'Shares Owned' : `Shares That ${story.firm} Owned`, 'name');
      let at = phone ? width : last;
      for (const [words, color] of [['No Change', 'same'], ['Sold', 'down'], ['Bought', 'up']]) {
        at -= words.length * 7.2 + 2;
        text(at, owns[0] - 8, words);
        rect(at - 14, owns[0] - 17, 9, 9, `var(--hs-${color})`, 'rx="2"');
        at -= phone ? 24 : 28;
      }
      const wide = QUARTER / span * (last - left);
      for (const [day, shares, way] of story.held) if (shares && x(day) > wide * 0.4) rect(Math.max(0, x(day) - wide + 1), owns[1] - shares / most * tall, Math.min(x(day), wide) - (wide > 5 ? 2 : 1), shares / most * tall, `var(--hs-${way > 0 ? 'up' : way < 0 ? 'down' : 'same'})`);
      const now = story.held[story.held.length - 1][1];
      text(last + 6, owns[1] - now / most * tall + (now / most > 0.3 ? 10 : 0), count(now), 'strong');
      if (band) {
        const words = `${mark[1] < 0 ? 'Sold' : 'Bought'} ${count(mark[1])}`, over = band[1] + words.length * 7.4 > last;
        text(over ? band[0] - 6 : band[1] + 6, owns[0] + 13, words, mark[1] < 0 ? 'sold' : 'bought', over ? 'end' : 'start');
      }
      const [top, peak] = story.peak, middle = x(top) - wide / 2;
      if (now / peak < 0.8 && (!band || band[0] - middle > 110)) text(Math.max(0, middle - 60), owns[0] + 13, `Most: ${count(peak)}`, 'strong');
    } else {
      const most = Math.max(1, ...story.crowd.flatMap((one) => one.slice(1))), sum = Math.max(...story.crowd.map((one) => one[1])) + Math.max(...story.crowd.map((one) => one[2])), tall = owns[1] - owns[0] - 26, zero = owns[0] + 12 + Math.max(...story.crowd.map((one) => one[1])) / sum * tall;
      out.push(`<text x="0" y="${owns[0] - 8}" class="name">Top Investors Who <tspan class="bought">Bought</tspan> and <tspan class="sold">Sold</tspan></text>`);
      const wide = QUARTER / span * (last - left), thick = Math.min(46, wide * 0.6);
      for (const [day, bought, sold] of story.crowd) {
        const middle = x(day) - wide / 2;
        rect(middle - thick / 2, zero - bought / sum * tall, thick, bought / sum * tall, 'var(--hs-up)');
        rect(middle - thick / 2, zero, thick, sold / sum * tall, 'var(--hs-down)');
        text(middle, zero - bought / sum * tall - 4, bought, 'strong', 'middle');
        text(middle, zero + sold / sum * tall + 13, sold, 'strong', 'middle');
      }
    }

    // What the company earns
    if (earns) {
      const values = story.bars.map((one) => one[1]), most = Math.max(0, ...values), least = Math.min(0, ...values), tall = earns[1] - earns[0] - 14, zero = earns[1] - (least < 0 ? -least / (most - least) * tall : 0), long = story.figure.includes('Quarter') ? QUARTER : 365, wide = long / span * (last - left);
      text(0, earns[0] - 8, `Its ${story.figure}`, 'name');
      line(zero);
      const places = story.bars.map(([day]) => [Math.max(0, x(day - long) + wide * 0.14), x(day) - wide * 0.14]);
      story.bars.forEach(([, value], i) => {
        const [a, b] = places[i], size = Math.abs(value) / (most - least || 1) * tall;
        if (b - a < 1) return;
        rect(a, value < 0 ? zero : zero - size, b - a, size, 'var(--hs-bars)');
        const words = millions(value), fits = b - a > words.length * 7 + 2;
        if (value >= 0 && (fits || i === 0 || i === story.bars.length - 1) && (i !== 0 || fits || places[1][0] - a > words.length * 7)) text(i === story.bars.length - 1 && !fits ? b : i === 0 && !fits ? a : (a + b) / 2, zero - size - 4, words, i === story.bars.length - 1 ? 'strong' : '', i === story.bars.length - 1 && !fits ? 'end' : i === 0 && !fits ? 'start' : 'middle');
      });
    }

    box.style.minHeight = '0';
    box.innerHTML = `<svg viewBox="0 0 ${width} ${height}" height="${height}" role="img" aria-label="${safe(box.closest('.hs-panel')?.querySelector('h2, h3')?.textContent ?? 'Chart')}">${out.join('')}<path class="at" stroke="var(--hs-ink)" d=""/></svg><div class="hs-tip" hidden></div>`;
    const svg = box.firstChild, tip = box.lastChild, at = svg.querySelector('.at');
    svg.onpointermove = (event) => {
      const place = event.clientX - svg.getBoundingClientRect().left, day = from + (place - left) / (last - left) * span;
      if (place > last) { svg.onpointerleave(); return; }
      const one = candles.reduce((best, candle) => (Math.abs(candle[0] - day) < Math.abs(best[0] - day) ? candle : best)), report = (story.held ?? story.crowd).find(([end]) => end >= day && end - QUARTER - 2 <= day);
      tip.textContent = `${dayOf(one[0])}: ${dollars(one[4])}${!report ? '' : story.held ? `, ${report[1] ? count(report[1]) : 'no'} shares` : `, ${report[1]} bought and ${report[2]} sold`}`;
      tip.hidden = false;
      tip.style.left = `${Math.max(0, Math.min(width - tip.offsetWidth, x(one[0]) - tip.offsetWidth / 2))}px`;
      at.setAttribute('d', `M${x(one[0]).toFixed(1)} ${price[0]}V${bottom}`);
    };
    svg.onpointerleave = () => { tip.hidden = true; at.setAttribute('d', ''); };
  };

  const wide = new ResizeObserver((seen) => seen.forEach(({ target }) => { if (target.clientWidth && target.clientWidth !== target.drawn) { target.drawn = target.clientWidth; draw(target, target.story); } }));
  let waiting = false;
  const settle = () => {
    waiting = false;
    for (const box of all('.hs-chart[data-held]')) {
      if (box.story) continue;
      box.story = JSON.parse(box.dataset.held);
      wide.observe(box);
    }
    for (const part of all('.hs')) {
      if (part.started) continue;
      part.started = true;
      const buttons = all('.hs-who button', part), panels = all('.hs-panel', part);
      buttons.forEach((button, i) => button.addEventListener('click', () => {
        buttons.forEach((one, at) => one.setAttribute('aria-pressed', at === i));
        panels.forEach((one, at) => { one.hidden = at !== i; });
        const row = button.parentElement;
        row.scrollTo({ left: button.offsetLeft - row.offsetLeft - (row.clientWidth - button.offsetWidth) / 2, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
      }));
      const row = part.querySelector('.hs-who'), open = row?.querySelector('[aria-pressed="true"]');
      if (open) row.scrollLeft = open.offsetLeft - row.offsetLeft - (row.clientWidth - open.offsetWidth) / 2;
    }
  };
  window.offherdHeld?.stop();
  const watch = new MutationObserver(() => { if (!waiting) { waiting = true; requestAnimationFrame(settle); } });
  watch.observe(document.body, { childList: true, subtree: true });
  window.offherdHeld = { stop: () => { watch.disconnect(); wide.disconnect(); } };
  settle();
})();
