// The visitor's own stocks on What Moves What, the Calendar and News, on both sites. The Watchlist is in the browser. what_moves_view.py puts
// the numbers of its stocks in the page, and the fast site in a file with all stocks. It runs again after every change of the page.

(() => {
  const SHOWN = innerWidth < 640 ? 4 : 6; // rows before the rest is asked for
  const all = (find, from = document) => [...from.querySelectorAll(find)];
  const make = (tag, about = {}, ...inside) => { const part = Object.assign(document.createElement(tag), about); part.append(...inside); return part; };
  const files = {};
  const saved = (name) => { try { const list = JSON.parse(localStorage.getItem(name)); return Array.isArray(list) ? list.filter((ticker) => typeof ticker === 'string') : []; } catch { return []; } };
  const percent = (value, digits = 1) => { const text = `${Math.abs(value * 100).toFixed(digits)}%`; return parseFloat(text) ? `${value < 0 ? '−' : '+'}${text}` : text; };
  // Only bullarrow.com has the logos
  const logo = (ticker) => (window.offherdSite ? [make('img', { className: 'logo', alt: '', src: `${window.offherdSite.root}/logos/${ticker.replace(/[^A-Za-z0-9.-]/g, '_')}.webp` })] : []);
  const link = (ticker, name) => make('a', { href: `${window.offherdSite ? `${window.offherdSite.base}/stock/` : 'stock?stock='}${encodeURIComponent(ticker)}`, target: '_self' }, ...logo(ticker), name);

  // ------------------------------------------------ What Moves What

  const picked = (box) => { const buttons = all('[name="rs-event"]', box.closest('.wm')); return Math.max(0, buttons.findIndex((button) => button.checked)); };

  const rows = (box, own, count) => {
    const at = picked(box), day = new Date(`${box.dataset.dates.split(' ')[at]}T12:00`).toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
    const known = Object.entries(own).filter(([, [, values]]) => values[at]).sort((one, other) => Math.abs(other[1][1][at][0]) - Math.abs(one[1][1][at][0]));
    const body = make('tbody');
    known.forEach(([ticker, [name, values]], place) => {
      const [average, share, last] = values[at], bar = make('i', { className: 'wm-bar' });
      bar.style.setProperty('--w', share);
      body.append(make('tr', { hidden: place >= SHOWN && !box.open },
        make('th', { scope: 'row' }, link(ticker, name)), make('td', { textContent: percent(average) }), make('td', {}, bar, `${Math.round(share * 100)}%`),
        make('td', {}, make('b', { className: `wm-pill${Math.abs(last) < .0005 ? '' : last > 0 ? ' wm-up' : ' wm-dn'}`, textContent: percent(last) }))));
    });
    const missing = count - known.length;
    const parts = [make('h2', { textContent: 'Your Watchlist on Such Days' }), make('p', { textContent: known.length ? `The stocks that usually lead or lag the most come first.${missing ? ` ${missing} of your ${count} have too few such days, or are too small to be followed here.` : ''}` : 'None of your stocks has enough such days, or they are too small to be followed here.' })];
    if (known.length) parts.push(make('table', {}, make('thead', {}, make('tr', {}, ...['Company', 'Average Lead', 'Beat Market', ['This Time,', make('br'), day]].map((name) => make('th', { scope: 'col' }, ...[name].flat())))), body));
    if (known.length > SHOWN && !box.open) {
      const more = make('button', { type: 'button', className: 'wm-more', textContent: `Show ${known.length - SHOWN} More Stocks` });
      more.addEventListener('click', () => { box.open = true; rows(box, own, count); });
      parts.push(more);
    }
    box.replaceChildren(...parts);
  };

  const show = async (box) => {
    let own, count;
    if (box.dataset.src) {
      const list = saved(box.dataset.list);
      if (!list.length) return;
      try { files[box.dataset.src] ??= await (await fetch(box.dataset.src)).json(); } catch { return; }
      own = Object.fromEntries(list.filter((ticker) => Object.hasOwn(files[box.dataset.src], ticker)).map((ticker) => [ticker, files[box.dataset.src][ticker]]));
      count = list.length;
    } else {
      own = JSON.parse(box.dataset.own);
      count = Number(box.dataset.count);
    }
    if (!count) return;
    const draw = () => rows(box, own, count);
    draw();
    box.closest('.wm').addEventListener('change', draw);
  };

  // ------------------------------------------------ Company Results

  const reports = (box) => {
    const list = new Set(saved(box.dataset.list)), mine = JSON.parse(box.dataset.all).filter(([ticker]) => list.has(ticker));
    if (!mine.length) return;
    const names = mine.slice(0, 5).flatMap(([ticker, name, day], at) => [...(at ? [', '] : []), link(ticker, name), ` ${day}`]);
    box.replaceChildren(make('b', { textContent: `${box.dataset.label}: ` }), ...names, mine.length > 5 ? `, and ${mine.length - 5} more.` : '.');
    box.hidden = false;
  };

  // ------------------------------------------------ News

  const news = async (box) => {
    const list = saved(box.dataset.list);
    if (!list.length) return;
    let own;
    if (box.dataset.src) {
      try { files[box.dataset.src] ??= await (await fetch(box.dataset.src)).json(); } catch { return; }
      own = files[box.dataset.src];
    } else own = JSON.parse(box.dataset.own);
    const found = list.filter((ticker) => Object.hasOwn(own, ticker)).flatMap((ticker) => own[ticker].news.map((item) => ({ ticker, ...own[ticker], item })));
    found.sort((one, other) => other.item[3] - one.item[3]);
    if (!found.length) return;
    const lines = found.slice(0, SHOWN).map(({ ticker, name, move, said, item: [title, publisher, address, time] }) => {
      const text = percent(move),
        when = new Date(time * 1000).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', timeZone: 'America/New_York' });
      return make('li', {}, make('b', { className: `rw-move${text[0] === '+' ? ' rw-up' : text[0] === '−' ? ' rw-dn' : ''}`, textContent: text }),
        make('div', {}, make('a', { href: address, target: '_blank', rel: 'noopener noreferrer', textContent: title }),
          make('span', {}, make('b', {}, link(ticker, name)), ` ${said}`), make('span', { textContent: `${publisher}, ${when} ET` })));
    });
    box.querySelector('ul').replaceChildren(...lines);
    box.hidden = false;
  };

  let waiting = false;
  const settle = () => {
    waiting = false;
    for (const [find, start] of [['.wm-own', show], ['.rw-own', reports], ['.rw-mine', news]]) for (const box of all(find)) if (!box.shown) { box.shown = true; start(box); }
  };
  window.offherdMoves?.stop();
  const watch = new MutationObserver(() => { if (!waiting) { waiting = true; requestAnimationFrame(settle); } });
  watch.observe(document.body, { childList: true, subtree: true });
  window.offherdMoves = { stop: () => watch.disconnect() };
  settle();
})();
