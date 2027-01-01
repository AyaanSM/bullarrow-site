// Your Stocks and Theirs on Top Investors, on both sites. their_moves_view.py writes a row for each stock. On the fast site they are
// in a file, from which this takes the stocks of the visitor's portfolio and watchlist. It runs again after every change of the page.

(() => {
  const SHOWN = innerWidth < 640 ? 3 : 5, ALIKE = 2; // rows before the rest is asked for, fewer on a phone, and the fewest stocks that make an investor worth naming
  const all = (find, from = document) => [...from.querySelectorAll(find)];
  const make = (tag, about) => Object.assign(document.createElement(tag), about);
  const files = {};

  const mine = (names) => {
    const kept = (name) => { try { return JSON.parse(localStorage.getItem(`offherd:${name}`)); } catch { return null; } };
    const [portfolio, watchlist] = names.split(' ').map(kept);
    const lots = Array.isArray(portfolio?.lots) ? portfolio.lots.map((lot) => lot?.ticker) : [];
    return [...new Set([...lots, ...(Array.isArray(watchlist) ? watchlist : [])])].filter((ticker) => typeof ticker === 'string');
  };

  const show = async (list) => {
    const { src, lists } = list.dataset;
    let own = (list.dataset.mine ?? '').split(' ').filter(Boolean);
    if (src) {
      own = mine(lists);
      if (!own.length) return;
      try { files[src] ??= await (await fetch(src)).json(); } catch { return; }
      own = own.filter((ticker) => Object.hasOwn(files[src], ticker)); // it has every stock, and nothing for one that nobody owns
      list.innerHTML = own.map((ticker) => files[src][ticker]).join('');
    }
    const rows = all('li', list).sort((one, other) => other.dataset.size - one.dataset.size), lead = list.previousElementSibling;
    const count = new Map();
    for (const row of rows) for (const key of row.dataset.by.split(' ').filter(Boolean)) count.set(key, (count.get(key) ?? 0) + 1);
    const [closest, same] = [...count].sort((one, other) => other[1] - one[1])[0] ?? [];
    if (same >= ALIKE) {
      const link = all('.yt-names a', list.parentElement).find((part) => part.dataset.key === closest)?.cloneNode(true);
      if (link) {
        lead.replaceChildren(make('b', {}), ` owns ${same} of your ${own.length} stocks. No other investor here owns more of them.`);
        lead.firstChild.append(link);
        lead.hidden = false;
      }
    }
    rows.forEach((row, at) => { row.hidden = at >= SHOWN; });
    list.append(...rows);
    const none = own.length - rows.length;
    if (none && rows.length) list.after(make('p', { className: 'yt-none', textContent: `None of them reported owning your other ${none === 1 ? 'stock' : `${none} stocks`}.` }));
    if (rows.length > SHOWN) {
      const more = make('button', { type: 'button', className: 'yt-more', textContent: `Show ${rows.length - SHOWN} More Stocks` });
      more.addEventListener('click', () => { rows.forEach((row) => { row.hidden = false; }); more.remove(); });
      list.after(more);
    }
    list.dataset.any = rows.length > 0;
  };

  let waiting = false;
  const settle = () => {
    waiting = false;
    for (const list of all('.yt')) {
      if (list.shown) continue;
      list.shown = true;
      all('.yt-more, .yt-none', list.parentElement).forEach((part) => part.remove());
      show(list);
    }
  };
  window.offherdTheirs?.stop();
  const watch = new MutationObserver(() => { if (!waiting) { waiting = true; requestAnimationFrame(settle); } });
  watch.observe(document.body, { childList: true, subtree: true });
  window.offherdTheirs = { stop: () => watch.disconnect() };
  settle();
})();
