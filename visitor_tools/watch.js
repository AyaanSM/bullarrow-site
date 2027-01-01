// What changed on the Watchlist since the visitor's last visit, on both sites. watchlist_view.py writes each stock's past month,
// and this keeps what is newer than the last visit and works out the change of the price since. It runs after tools.js.

(() => {
  const all = (find, from = document) => [...from.querySelectorAll(find)];
  const SHOWN = 12, LINES = matchMedia('(max-width: 640px)').matches ? 1 : 2;
  const make = (tag, about) => Object.assign(document.createElement(tag), about);
  const dayText = (time) => new Date(time).toLocaleDateString('en-US', { month: 'long', day: 'numeric' }); // where the visitor is

  // The last close that the visitor could have seen, as a place in closes. The market of a day is over at its closing hour, in UTC
  const seenAt = (closes, last, hour) => {
    let at = -1;
    closes.forEach(([day], place) => { if (Date.parse(`${day}T00:00Z`) + hour * 3600e3 <= last) at = place; });
    return at;
  };

  const show = (box) => {
    const last = box.dataset.visit ? window.offherdTools.lastVisit(box.dataset.visit) : null, hour = Number(box.dataset.over), rows = all('li', box);
    const day = last && new Date(last).toISOString().slice(0, 10);
    const closes = new Map(rows.map((row) => [row, JSON.parse(row.dataset.closes)]));
    const first = closes.get(rows.find((row) => closes.get(row).length))?.[0]?.[0];
    // A visit longer ago than the month that is known here is the same as none
    const known = last && first && day > first;
    const anything = known && rows.some((row) => { const own = closes.get(row); return seenAt(own, last, hour) < own.length - 1 || all('[data-day]', row).some((line) => line.dataset.day >= day); });
    const since = anything ? day : '';
    all('.wl-note', box.parentElement)[0].textContent = since ? `New since ${dayText(last)}, the largest moves first.`
      : known ? `Nothing new since your last visit on ${dayText(last)}. Largest moves first.`
      : box.dataset.visit && !last ? 'Largest moves first. Next time, you see what is new since today.' : 'Largest moves first.';
    const title = all('h2', box.parentElement)[0];
    all('.wl-span', box.parentElement)[0].textContent = since ? `Since ${new Date(last).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}` : 'Past Month';
    title.textContent = since ? 'Since Your Last Visit' : 'The Past Month';
    all('[data-made]', box.parentElement).forEach((part) => part.remove());

    const moved = new Map();
    for (const row of rows) {
      const own = closes.get(row), from = since ? Math.max(seenAt(own, last, hour), 0) : 0, values = own.slice(from).map(([, value]) => value);
      const change = values.length > 1 ? values.at(-1) / values[0] - 1 : null, figure = row.querySelector('.wl-move');
      moved.set(row, change ?? 0);
      row.querySelector('.wl-line').innerHTML = change === null ? '' : window.offherdTools.monthLine(values);
      figure.textContent = change === null ? '' : `${change >= 0 ? '+' : '\u2212'}${(Math.abs(change) * 100).toFixed(1)}%`;
      figure.className = `wl-move ${change >= 0 ? 'up' : 'dn'}`;
      const lines = all('[data-day]', row), fresh = lines.filter((line) => !since || line.dataset.day >= since);
      lines.forEach((line) => { line.hidden = !fresh.slice(0, LINES).includes(line); });
      const words = row.querySelector('.wl-words');
      if (!fresh.length) words.prepend(make('p', { className: 'wl-quiet', textContent: row.dataset.quiet || 'Nothing new.' }));
      if (fresh.length > LINES) {
        const more = make('button', { type: 'button', className: 'wl-more', textContent: `${fresh.length - LINES} More` });
        more.addEventListener('click', () => { fresh.forEach((line) => { line.hidden = false; }); more.remove(); });
        fresh.at(-1).after(more);
      }
      all('.wl-quiet, .wl-more', row).forEach((part) => { part.dataset.made = ''; });
    }
    rows.sort((one, other) => Math.abs(moved.get(other)) - Math.abs(moved.get(one)));
    rows.forEach((row, at) => { row.hidden = at >= SHOWN; });
    box.append(...rows);
    if (rows.length > SHOWN) {
      const more = make('button', { type: 'button', className: 'wl-more', textContent: `Show ${rows.length - SHOWN} More Stocks` });
      more.dataset.made = '';
      more.addEventListener('click', () => { rows.forEach((row) => { row.hidden = false; }); more.remove(); });
      box.after(more);
    }
  };

  let waiting = false;
  const settle = () => {
    waiting = false;
    for (const box of all('.wl')) {
      if (box.shown || !window.offherdTools) continue;
      box.shown = true;
      show(box);
    }
  };
  // The Streamlit site runs this again when the page is drawn anew, so whatever an earlier run left has to go
  window.offherdWatch?.stop();
  const watch = new MutationObserver(() => { if (!waiting) { waiting = true; requestAnimationFrame(settle); } });
  watch.observe(document.body, { childList: true, subtree: true });
  window.offherdWatch = { stop: () => watch.disconnect() };
  settle();
})();
