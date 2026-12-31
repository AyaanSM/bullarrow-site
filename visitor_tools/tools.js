// What several pages use in the browser, on both sites: Share, which draws what a card shows as a picture, and the time
// of the last visit. visitor_tools.py explains how a page calls it, and puts it on the Streamlit site. fast_site/build.py
// puts it on every page that has a Share button.

(() => {
  const all = (find, from = document) => [...from.querySelectorAll(find)];
  const escaped = (text) => String(text).replace(/[&<>"']/g, (letter) => `&#${letter.charCodeAt(0)};`);
  const ADDRESS = 'bullarrow.com';
  const LOGO = LOGO_PATHS;

  // ---------------------------------------------------------------- the last visit

  // The time of the visit before this one, or null on the first. Each name, such as "home", has its own. The time is only kept in this browser
  const PAUSE = 30 * 60e3; // ms away that make the next look a new visit
  const visits = window.offherdVisits ??= {};
  const lastVisit = (name) => {
    if (name in visits) return visits[name];
    const place = `offherd:${name}-visit`, now = Date.now();
    let kept = {};
    try { kept = JSON.parse(localStorage.getItem(place)) || {}; } catch { /* storage is refused, so every visit is the first */ }
    if (kept.seen && now - kept.seen > PAUSE) kept.last = kept.seen;
    kept.seen = now;
    try { localStorage.setItem(place, JSON.stringify(kept)); } catch { /* the same */ }
    return visits[name] = kept.last ?? null;
  };

  // <i data-visit="pulse" data-days="2026-12-22:14,2026-12-23:9"> says how many of its events came after the last visit. A day's
  // events are on the site from that evening on, at about 23:00 UTC
  const EVENING = 23 * 3600e3;
  const markNew = () => {
    for (const place of all('[data-visit][data-days]:not([data-marked])')) {
      place.dataset.marked = '';
      const last = lastVisit(place.dataset.visit);
      if (last === null) continue;
      const fresh = place.dataset.days.split(',').reduce((sum, part) => { const [day, count] = part.split(':'); return Date.parse(day) + EVENING > last ? sum + Number(count) : sum; }, 0);
      if (fresh) place.textContent = `${fresh.toLocaleString('en-US')} since your last visit`;
    }
  };

  // own_warnings_view.py writes every warning with a hidden "New". It shows on the first day that this browser has the warning, unless that is old news
  const DAY = 864e5, RECENT = 14 * DAY, SEEN = 'offherd:warnings-seen';
  const marked = new WeakSet(); // not written on the page, as page.js shows a page of the last visit again until the new one is drawn
  const markWarnings = () => {
    const places = all('[data-warned]').filter((place) => !marked.has(place)), now = Date.now();
    if (!places.length) return;
    let seen = {};
    try { seen = JSON.parse(localStorage.getItem(SEEN)) || {}; } catch { /* storage is refused, so a recent one is always new */ }
    for (const place of places) {
      marked.add(place);
      const first = seen[place.dataset.warned] ??= now;
      place.hidden = now - first > DAY || now - Date.parse(place.dataset.filed) > RECENT;
    }
    // Those from longer ago than the page looks back can go
    seen = Object.fromEntries(Object.entries(seen).filter(([name]) => now - Date.parse(name.split('|')[2]) < 200 * DAY));
    try { localStorage.setItem(SEEN, JSON.stringify(seen)); } catch { /* the same */ }
  };
  const mark = () => { markNew(); markWarnings(); };
  const watcher = new MutationObserver(mark);

  // ---------------------------------------------------------------- the picture

  const LOOKS = { // background, words, quieter words, line, the plainer part of a drawing
    investor: ['#f3f3f3', '#111111', '#555555', '#111111', '#b3b3b3'], option: ['#f3f3f3', '#111111', '#555555', '#111111', '#b3b3b3'],
    move: ['#f3f3f3', '#111111', '#555555', '#111111', '#b3b3b3'], market: ['#f3f3f3', '#111111', '#555555', '#111111', '#b3b3b3'],
    high: ['#f3f3f3', '#111111', '#555555', '#111111', '#b3b3b3'], warning: ['#ffd976', '#111111', '#4a4128', '#111111', '#b99b4f'],
    quiz: ['#ffffff', '#111111', '#555555', '#111111', '#c8c8c8'], written: ['#ffffff', '#111111', '#555555', '#444444', '#c8c8c8'],
    check: ['#ffffff', '#111111', '#555555', '#444444', '#c8c8c8'], // the answers on a company's page
  };
  const WIDE = 1080, TALL = 1350, EDGE = 84;

  // Words in lines that fit, drawn from y on. Gives the y below them
  const write = (pen, text, y, { size, weight = 400, color, most = 20, wide = WIDE - 2 * EDGE, x = EDGE, gap = 1.2 }) => {
    pen.font = `${weight} ${size}px Inter, sans-serif`;
    pen.fillStyle = color;
    const lines = [];
    for (const word of String(text).split(' ')) {
      const longer = lines.length ? `${lines[lines.length - 1]} ${word}` : word;
      if (lines.length && pen.measureText(longer).width <= wide) lines[lines.length - 1] = longer; else lines.push(word);
    }
    if (lines.length > most) { lines.length = most; lines[most - 1] = `${lines[most - 1].replace(/[ .,]*$/, '')}…`; }
    lines.forEach((line, at) => pen.fillText(line, x, y + size * (at * gap + 0.95)));
    return y + lines.length * size * gap;
  };

  const UP = '#08804f', DOWN = '#cf2b2b'; // as in chart_tool.py

  // The past month as a line, green when it ends above the dashed line where it began. the owner chose it over candles in a space this small
  const monthLine = (values) => {
    const low = Math.min(...values), high = Math.max(...values), y = (value) => (2 + (high - value) / (high - low || 1) * 36).toFixed(1), way = values.at(-1) >= values[0] ? 'up' : 'dn';
    return `<svg viewBox="0 0 100 40" preserveAspectRatio="none" aria-hidden="true"><path class="from" d="M0 ${y(values[0])}H100"/><path class="${way}" d="M${values.map((value, at) => `${(1 + at / (values.length - 1) * 98).toFixed(1)} ${y(value)}`).join('L')}"/></svg>`;
  };

  // Closes as at most that many candles, each from the close before it to its own last one, as in small_candles.py
  const candles = (values, most) => {
    const last = values.length - 1, size = Math.max(Math.ceil(last / most), 1), out = [];
    for (let to = last; to > 0; to -= size) {
      const from = Math.max(to - size, 0), part = values.slice(from, to + 1);
      out.unshift({ from, to, open: values[from], close: values[to], high: Math.max(...part), low: Math.min(...part) });
    }
    return out;
  };

  // Gives where a value of the list stands. The candles before the mark are paler
  const drawCandles = (pen, values, box, { mark = 0, most = 40, low = Math.min(...values), high = Math.max(...values) } = {}) => {
    const [x, y, wide, tall] = box, last = values.length - 1, split = Math.round(mark * last);
    const across = (place) => x + (place / last) * wide, down = (value) => y + ((high - value) / (high - low || 1)) * tall;
    for (const candle of candles(values, most)) {
      const middle = across((candle.from + candle.to) / 2), body = Math.min(((candle.to - candle.from) / last) * wide * 0.68, wide * 0.05);
      pen.fillStyle = candle.close >= candle.open ? UP : DOWN; pen.globalAlpha = candle.to <= split ? 0.45 : 1;
      const top = down(Math.max(candle.open, candle.close)), foot = Math.max(down(Math.min(candle.open, candle.close)), top + 3);
      pen.fillRect(middle - body / 2, top, body, foot - top);
      pen.fillRect(middle - 1.5, down(candle.high), 3, top - down(candle.high)); // above and below the body, as it would shine through a pale one
      pen.fillRect(middle - 1.5, foot, 3, Math.max(down(candle.low) - foot, 0));
    }
    pen.globalAlpha = 1;
    return (place) => [across(place), down(values[place])];
  };

  // Draws what a story shows between two heights
  const drawings = {
    line(pen, drawing, y, tall, [, ink, soft, line, plain]) {
      // The last price stands above the line and the marked one below it, so that neither covers it
      const above = drawing.end ? 90 : 20, below = drawing.marked ? 80 : 20, floor = y + tall - below;
      const at = drawCandles(pen, drawing.values, [EDGE + 10, y + above, WIDE - 2 * EDGE - 24, tall - above - below], { mark: drawing.mark });
      if (drawing.marked) {
        const start = at(Math.round(drawing.mark * (drawing.values.length - 1)));
        pen.fillStyle = ink; pen.beginPath(); pen.arc(...start, 14, 0, 7); pen.fill();
        const right = start[0] > WIDE / 2;
        pen.strokeStyle = plain; pen.lineWidth = 3; pen.setLineDash([8, 8]);
        pen.beginPath(); pen.moveTo(start[0], start[1] + 16); pen.lineTo(start[0], floor + 24); pen.stroke(); pen.setLineDash([]);
        pen.fillStyle = soft; pen.font = '500 34px Inter, sans-serif'; pen.textAlign = right ? 'right' : 'left';
        pen.fillText(drawing.marked, start[0], floor + 62);
      }
      pen.textAlign = 'right'; pen.fillStyle = line; pen.font = '700 56px Inter, sans-serif';
      if (drawing.end) pen.fillText(drawing.end, WIDE - EDGE, y + 46);
      pen.textAlign = 'left';
    },
    pair(pen, { names, texts, sizes, colors }, y, tall, look) {
      const [, ink, soft, line, plain] = look, colorOf = (at) => colors?.[Math.min(at, 1)] ?? (at ? line : plain);
      if (names.length > 2) return drawings.bars(pen, { rows: names.map((name, at) => [name, texts[at], sizes[at], colorOf(at)]) }, y, tall, look); // too many to stand side by side
      const most = Math.max(...sizes) || 1, wide = (WIDE - 2 * EDGE - 40) / 2, room = tall - 150;
      names.forEach((name, at) => {
        const x = EDGE + at * (wide + 40), high = Math.max(sizes[at] / most * room, 8), top = y + 70 + room - high;
        pen.fillStyle = colorOf(at);
        pen.beginPath(); pen.roundRect(x, top, wide, high, [14, 14, 0, 0]); pen.fill();
        write(pen, texts[at], top - 68, { size: 52, weight: 700, color: ink, x, wide });
        write(pen, name, y + 78 + room, { size: 36, weight: 500, color: at ? ink : soft, x, wide });
      });
    },
    ruler(pen, { now, aim, part, up, ends }, y, tall, [, ink, soft, line, plain]) {
      const top = y + tall / 2 - 70, wide = WIDE - 2 * EDGE, shorter = wide * part;
      pen.fillStyle = plain; pen.beginPath(); pen.roundRect(EDGE, top, up ? shorter : wide, 34, 17); pen.fill();
      pen.fillStyle = up ? line : '#c77a12';
      for (let x = EDGE + shorter + 10; x < EDGE + wide - 14; x += 30) { pen.fillRect(x, top, 18, 34); }
      for (const [text, under, right] of up ? [[now, 'Share Price', false], [aim, ends, true]] : [[aim, ends, false], [now, 'Share Price', true]]) {
        pen.textAlign = right ? 'right' : 'left';
        write(pen, text, top + 52, { size: 54, weight: 700, color: ink, x: right ? WIDE - EDGE : EDGE });
        write(pen, under, top + 118, { size: 34, color: soft, x: right ? WIDE - EDGE : EDGE });
      }
      pen.textAlign = 'left';
    },
    points(pen, { title, rows, colors }, y, tall, [, ink, soft, line, plain]) { // what each took from a sum, to the left, and what it added
      const down = Math.max(0, ...rows.map(([, value]) => -value)), up = Math.max(0, ...rows.map(([, value]) => value)), start = EDGE + 290, room = 100;
      const unit = (WIDE - EDGE - start - room * (!!down + !!up)) / (down + up || 1), zero = start + (down ? room + down * unit : 0), step = Math.min((tall - 70) / rows.length, 76);
      if (title) write(pen, title, y, { size: 36, weight: 600, color: ink, most: 1 });
      rows.forEach(([name, value], at) => {
        const top = y + 70 + at * step, wide = Math.max(Math.abs(value) * unit, 4), text = `${value < 0 ? '−' : '+'}${Math.abs(value).toFixed(1)}`;
        write(pen, name, top + step / 2 - 22, { size: 34, color: soft, most: 1, wide: 280 });
        pen.fillStyle = colors?.[Number(value < 0)] ?? (value < 0 ? plain : line); pen.beginPath(); pen.roundRect(value < 0 ? zero - wide : zero, top + step * 0.18, wide, step * 0.64, 8); pen.fill();
        pen.textAlign = value < 0 ? 'right' : 'left'; write(pen, text, top + step / 2 - 22, { size: 34, weight: 600, color: ink, x: value < 0 ? zero - wide - 14 : zero + wide + 14 }); pen.textAlign = 'left';
      });
      pen.fillStyle = soft; pen.fillRect(zero - 1, y + 70, 2, step * rows.length);
    },
    dots(pen, { title, total, groups, rest, named }, y, tall, [, ink, , line, plain]) { // landing_view.py places them the same way
      const row = 53, wide = WIDE - 2 * EDGE, legend = (groups.length + 1) * 52 + 24, rows = Math.ceil(total / row), step = Math.min(wide / row, (tall - legend - 60) / rows), places = new Map(), back = '#dedede', colors = [line, plain];
      groups.forEach(([, count], group) => {
        for (let number = 1; number <= count; number += 1) {
          let place = (number * 577 + number * number * 131) % total;
          while (places.has(place)) place = (place + 1) % total;
          places.set(place, group);
        }
      });
      const dot = (place, size, color) => { pen.fillStyle = color; pen.beginPath(); pen.arc(EDGE + (place % row + 0.5) * step, y + 60 + (Math.floor(place / row) + 0.5) * step, size * step / 10, 0, 7); pen.fill(); };
      if (title) write(pen, title, y, { size: 36, weight: 600, color: ink, most: 1 });
      for (let place = 0; place < total; place += 1) if (!places.has(place)) dot(place, 2.7, back);
      for (const [place, group] of [...places].sort((a, b) => b[1] - a[1])) dot(place, [5.4, 4][group], colors[group]);
      if (named) { // the name of the one dot of the first group, above it
        const place = [...places].find(([, group]) => group === 0)[0], x = EDGE + (place % row + 0.5) * step, foot = y + 60 + (Math.floor(place / row) + 0.5) * step - 18;
        pen.font = '600 30px Inter, sans-serif';
        const half = pen.measureText(named).width / 2 + 16, middle = Math.min(Math.max(x, EDGE + half), WIDE - EDGE - half);
        pen.fillStyle = line; pen.beginPath(); pen.roundRect(middle - half, foot - 46, half * 2, 46, 10); pen.moveTo(x - 9, foot - 1); pen.lineTo(x + 9, foot - 1); pen.lineTo(x, foot + 10); pen.fill();
        pen.fillStyle = '#ffffff'; pen.textAlign = 'center'; pen.fillText(named, middle, foot - 13); pen.textAlign = 'left';
      }
      [...groups, [rest, total - groups.reduce((sum, [, count]) => sum + count, 0)]].forEach(([name, count], at) => {
        const top = y + 60 + rows * step + 24 + at * 52;
        pen.fillStyle = colors[at] && at < groups.length ? colors[at] : back; pen.beginPath(); pen.arc(EDGE + 14, top + 20, 12, 0, 7); pen.fill();
        write(pen, `${name}: ${count.toLocaleString('en-US')}`, top, { size: 34, color: ink, x: EDGE + 44, most: 1 });
      });
    },
    lines(pen, { lines, names, ends }, y, tall, [, ink, soft, line]) { // two of them on one scale, the first one as candles and the second as a line
      const every = lines.flat(), low = Math.min(...every, 0), high = Math.max(...every, 0), foot = names.length * 62 + 30;
      const place = (value) => y + 20 + ((high - value) / (high - low || 1)) * (tall - foot - 40);
      const across = (at, count) => EDGE + 8 + (at / (count - 1)) * (WIDE - 2 * EDGE - 30);
      pen.strokeStyle = soft; pen.lineWidth = 2; pen.setLineDash([6, 10]); pen.beginPath(); pen.moveTo(EDGE, place(0)); pen.lineTo(WIDE - EDGE, place(0)); pen.stroke(); pen.setLineDash([]);
      pen.lineJoin = pen.lineCap = 'round';
      lines.forEach((values, n) => {
        const last = values.length - 1, top = y + tall - foot + 30 + n * 62;
        if (n) {
          pen.strokeStyle = pen.fillStyle = ink; pen.lineWidth = 6;
          pen.beginPath(); values.forEach((value, at) => pen.lineTo(across(at, values.length), place(value))); pen.stroke();
          pen.beginPath(); pen.arc(across(last, values.length), place(values[last]), 12, 0, 7); pen.fill();
          pen.fillRect(EDGE, top + 18, 40, 6);
        } else {
          drawCandles(pen, values, [EDGE + 8, place(high), WIDE - 2 * EDGE - 30, place(low) - place(high)], { low, high, most: 64 });
          pen.fillStyle = UP; pen.fillRect(EDGE + 4, top + 6, 12, 30); pen.fillStyle = DOWN; pen.fillRect(EDGE + 24, top + 6, 12, 30);
        }
        write(pen, names[n], top, { size: 36, color: soft, x: EDGE + 60, most: 1 });
        pen.textAlign = 'right'; write(pen, ends[n], top - 4, { size: 44, weight: 700, color: ink, x: WIDE - EDGE }); pen.textAlign = 'left';
      });
    },
    bars(pen, { rows, mark }, y, tall, [, ink, soft, line, plain]) { // rows of [name, text, size, color]. The color is optional
      const most = Math.max(...rows.map((row) => Math.abs(row[2]))) || 1, step = Math.min(tall / rows.length, 118), wide = WIDE - 2 * EDGE;
      y += tall - step * rows.length;
      rows.forEach(([name, text, size, color], at) => {
        const top = y + at * step;
        if (step < 92) { // too many for a name above each bar, so it stands before it
          const from = EDGE + 520, room = WIDE - EDGE - from - 130, long = Math.max(Math.abs(size) / most * room, 6);
          write(pen, name, top + step / 2 - 20, { size: 30, weight: 500, color: ink, wide: 512, most: 1 });
          pen.fillStyle = color ?? (size < 0 ? DOWN : line); pen.beginPath(); pen.roundRect(from, top + step / 2 - 15, long, 30, [0, 8, 8, 0]); pen.fill();
          write(pen, text, top + step / 2 - 21, { size: 34, weight: 700, color: ink, x: from + long + 14, wide: 200, most: 1 });
          return;
        }
        write(pen, name, top, { size: 36, weight: 500, color: ink, wide: wide - 220, most: 1 });
        pen.textAlign = 'right'; write(pen, text, top, { size: 38, weight: 700, color: ink, x: WIDE - EDGE }); pen.textAlign = 'left';
        pen.fillStyle = color ?? (size < 0 ? DOWN : line); pen.beginPath(); pen.roundRect(EDGE, top + 54, Math.max(Math.abs(size) / (mark ? 1 : most) * wide, 6), 26, [0, 8, 8, 0]); pen.fill();
        if (mark) { pen.fillStyle = '#cf2b2b'; pen.fillRect(EDGE + mark * wide, top + 46, 7, 42); }
      });
    },
    list(pen, { rows }, y, tall, [, ink, soft, line]) { // rows of [name, words]
      const step = Math.min(tall / rows.length, 150);
      y += tall - step * rows.length;
      rows.forEach(([name, words], at) => {
        pen.fillStyle = line; pen.fillRect(EDGE, y + at * step + 6, 8, step - 34);
        write(pen, name, y + at * step, { size: 30, weight: 500, color: soft, x: EDGE + 34, most: 1 });
        write(pen, words, y + at * step + 40, { size: 38, weight: 600, color: ink, x: EDGE + 34, wide: WIDE - 2 * EDGE - 34, most: 2, gap: 1.12 });
      });
    },
  };

  const fonts = () => Promise.all(['400', '500', '600', '700'].map((weight) => document.fonts.load(`${weight} 40px Inter`)));
  const saved = (canvas) => new Promise((done, failed) => canvas.toBlob((blob) => (blob ? done(blob) : failed(new Error('No picture'))), 'image/png'));

  // The chart alone, for others to publish: what it shows, the drawing, where the figures are from, and our name with the address below it
  const ROOM = { pair: ({ names }) => (names.length > 2 ? names.length * 118 : 560), points: ({ rows }) => 70 + rows.length * 76, dots: ({ total, groups }) => 84 + Math.ceil(total / 53) * (WIDE - 2 * EDGE) / 53 + (groups.length + 1) * 52 };
  const chartAlone = async (words, { kind, drawing }) => {
    await fonts();
    const LARGE = 2, look = LOOKS[kind], [back, ink, soft] = look, wide = WIDE - 2 * EDGE;
    const draft = document.createElement('canvas'), pen = draft.getContext('2d');
    draft.width = WIDE * LARGE; draft.height = 2400 * LARGE; pen.scale(LARGE, LARGE);
    pen.fillStyle = back; pen.fillRect(0, 0, WIDE, 2400);
    let y = write(pen, words.title, 60, { size: 50, weight: 700, color: ink, gap: 1.15 });
    y = write(pen, words.about, y + 18, { size: 30, color: soft, gap: 1.35 }) + 44;
    const room = ROOM[drawing.type](drawing);
    if (drawing.unit) y = write(pen, drawing.unit, y - 14, { size: 30, weight: 600, color: ink }) + 20;
    drawings[drawing.type](pen, { ...drawing, title: drawing.unit ? '' : drawing.title }, y, room, look);
    y = write(pen, `Data: ${words.from}. Information, not investment advice.`, y + room + 30, { size: 26, color: soft, gap: 1.35 }) + 26;
    pen.fillStyle = soft; pen.globalAlpha = 0.35; pen.fillRect(EDGE, y, wide, 2); pen.globalAlpha = 1;
    y = write(pen, 'Source: BullArrow', y + 24, { size: 36, weight: 700, color: ink });
    y = write(pen, ADDRESS, y + 2, { size: 32, weight: 500, color: ink }) + 44;
    const canvas = document.createElement('canvas');
    canvas.width = draft.width; canvas.height = Math.round(y * LARGE);
    canvas.getContext('2d').drawImage(draft, 0, 0);
    return saved(canvas);
  };

  const picture = async (story) => {
    await fonts();
    const canvas = document.createElement('canvas'), pen = canvas.getContext('2d'), look = LOOKS[story.kind];
    const [back, ink, soft] = look;
    canvas.width = WIDE; canvas.height = TALL;
    pen.fillStyle = back; pen.fillRect(0, 0, WIDE, TALL);
    let y = write(pen, story.label, 78, { size: 38, weight: 500, color: soft });
    y = write(pen, story.title, y + 14, { size: 72, weight: 700, color: ink, most: 6, gap: 1.1 });
    const bottom = TALL - 190;
    const { title, unit, means } = story.drawing;
    if (story.text && !means && story.kind !== 'quiz') y = write(pen, story.text, y + 20, { size: 36, color: soft, most: 5, gap: 1.35 });
    let foot = bottom;
    if (means) { // the sentence below the drawing says what it means, so the story's own first one can go
      pen.font = '500 36px Inter, sans-serif';
      const lines = write(document.createElement('canvas').getContext('2d'), means, 0, { size: 36, weight: 500, color: ink, most: 4, gap: 1.35 });
      foot -= lines + 6;
      write(pen, means, foot + 6, { size: 36, weight: 500, color: ink, most: 4, gap: 1.35 });
      foot -= 26;
    }
    if (story.choices) {
      foot -= story.choices.length * 104 + 10;
      const wide = WIDE - 2 * EDGE;
      story.choices.forEach((name, at) => {
        pen.strokeStyle = ink; pen.lineWidth = 4; pen.beginPath(); pen.roundRect(EDGE, foot + 30 + at * 104, wide, 88, 18); pen.stroke();
        pen.font = '600 36px Inter, sans-serif'; pen.textAlign = 'center'; pen.fillStyle = ink;
        pen.fillText(name, WIDE / 2, foot + 87 + at * 104, wide - 24); pen.textAlign = 'left';
      });
    }
    const room = Math.min(foot - y - 20, 620);
    // What the drawing shows and what its numbers are stand above it
    let top = foot - room;
    if (title && (unit || !['points', 'dots'].includes(story.drawing.type))) {
      top = write(pen, title, top + 10, { size: 36, weight: 600, color: ink, most: 2 });
      if (unit) top = write(pen, unit, top + 2, { size: 30, color: soft, most: 1 });
      top += 18;
      drawings[story.drawing.type](pen, { ...story.drawing, title: '' }, top, foot - top, look);
    } else drawings[story.drawing.type](pen, story.drawing, top, room, look);
    pen.font = '400 24px Inter, sans-serif'; pen.fillStyle = soft; pen.fillText('Information, not investment advice', EDGE, TALL - 30);
    // The name at the bottom, as in the bar of the site
    pen.save(); pen.translate(EDGE + 48, TALL - 118); pen.scale(0.42, 0.42);
    pen.fillStyle = '#0b6b4f'; pen.fill(new Path2D(LOGO.arrow));
    pen.fillStyle = ink; pen.fill(new Path2D(LOGO.letters)); pen.restore();
    pen.font = '500 34px Inter, sans-serif'; pen.fillStyle = soft; pen.textAlign = 'right'; pen.fillText(ADDRESS, WIDE - EDGE, TALL - 82);
    return saved(canvas);
  };

  // ---------------------------------------------------------------- Share

  const say = (button, text) => { const usual = button.dataset.usual ??= button.textContent; button.textContent = text; setTimeout(() => { button.textContent = usual; }, 2000); };

  // A window with a picture. more() gives what stands below it
  const show = (title, about, blob, more, look = '') => {
    document.querySelector('.share-box')?.remove();
    const box = document.createElement('dialog'), address = URL.createObjectURL(blob);
    box.className = `share-box ${look}`; box.tabIndex = -1; box.autofocus = true;
    box.innerHTML = `<header><h2>${title}</h2><button type="button" class="quiet" data-shut>Close</button></header><img src="${address}" alt="${escaped(about)}">${more(address)}`;
    box.addEventListener('click', async ({ target }) => {
      if (target === box || target.closest('[data-shut]')) return box.close();
      const copy = target.closest('[data-copy]');
      if (copy) navigator.clipboard.write([new ClipboardItem({ 'image/png': blob })]).then(() => say(copy, 'Copied'), () => say(copy, 'Your Browser Refused'));
    });
    box.addEventListener('close', () => { URL.revokeObjectURL(address); box.remove(); });
    document.body.append(box);
    box.showModal();
    return box;
  };

  const open = (story, blob) => {
    const link = story.page || `https://${ADDRESS}`, words = encodeURIComponent(story.said), to = encodeURIComponent(link);
    show('Share This Picture', story.title, blob, (address) => `
      <div class="ways"><a class="go" href="${address}" download="bullarrow.png">Download Picture</a>${window.ClipboardItem ? '<button type="button" class="go second" data-copy>Copy Picture</button>' : ''}</div>
      <p>Then add it to your post:</p><div class="ways"><a href="https://wa.me/?text=${words}%20${to}" target="_blank" rel="noopener noreferrer">WhatsApp</a>
      <a href="https://x.com/intent/post?text=${words}&url=${to}" target="_blank" rel="noopener noreferrer">X</a><a href="https://www.reddit.com/submit?title=${words}&url=${to}" target="_blank" rel="noopener noreferrer">Reddit</a></div>`);
  };

  const canSend = (file) => matchMedia('(pointer: coarse)').matches && navigator.canShare?.({ files: [file] }); // a computer's own share window rarely has the places people post to

  const use = async (button) => {
    const words = JSON.parse(button.dataset.use), story = JSON.parse(button.closest('[data-share]').dataset.share);
    button.disabled = true;
    try {
      const blob = await chartAlone(words, story), file = new File([blob], 'bullarrow-chart.png', { type: 'image/png' });
      const box = show('Use This Chart', words.title, blob, (address) => `
        <div class="ways">${canSend(file) ? '<button type="button" class="go" data-save>Save Picture</button>' : `<a class="go" href="${address}" download="bullarrow-chart.png">Download Picture</a>`}${window.ClipboardItem ? '<button type="button" class="go second" data-copy>Copy Picture</button>' : ''}<button type="button" class="go second" data-link>Copy Link</button></div>
        <p>Free to publish, also in work you are paid for. Keep the picture whole, with “Source: BullArrow” and “${ADDRESS}” on it. Don’t sell it on its own, and don’t suggest that we support a product, a person or an investment. <a href="${window.offherdSite?.base ?? ''}/terms" target="_blank">All the Rules</a></p>`, 'use');
      box.querySelector('[data-save]')?.addEventListener('click', ({ target }) => navigator.share({ files: [file] }).catch((error) => { if (error.name !== 'AbortError') say(target, 'That Didn’t Work'); }));
      box.querySelector('[data-link]').addEventListener('click', ({ target }) => navigator.clipboard.writeText(words.page).then(() => say(target, 'Copied'), () => say(target, 'Your Browser Refused')));
    } catch (error) {
      console.error(error);
      say(button, 'That Didn’t Work');
    } finally { button.disabled = false; }
  };

  const share = async (button) => {
    const story = JSON.parse(button.closest('[data-share]').dataset.share);
    story.said = story.kind === 'quiz' ? 'Whose year was this? Take a guess.' : story.title;
    button.disabled = true;
    try {
      const blob = await picture(story), file = new File([blob], 'bullarrow.png', { type: 'image/png' });
      if (canSend(file)) {
        try { return await navigator.share({ files: [file], text: `${story.said} ${story.page || `https://${ADDRESS}`}` }); } catch (error) { if (error.name === 'AbortError') return; }
      }
      open(story, blob);
    } catch (error) {
      console.error(error);
      say(button, 'That Didn’t Work');
    } finally { button.disabled = false; }
  };

  // The Streamlit site runs this again when the page is drawn anew, so whatever an earlier run left has to go
  window.offherdTools?.stop();
  const click = ({ target }) => { const button = target.closest?.('[data-share] :is([data-send], [data-use])'); if (button) (button.matches('[data-use]') ? use : share)(button); };
  document.addEventListener('click', click);
  watcher.observe(document.documentElement, { childList: true, subtree: true });
  mark();
  window.offherdTools = { lastVisit, candles, monthLine, stop: () => { watcher.disconnect(); document.removeEventListener('click', click); } };
})();
