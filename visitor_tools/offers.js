// Companies Being Bought, on both sites: marks the offers for stocks in the visitor's portfolio and watchlist, which are kept in this
// browser, and says so above the list. Nothing is sent anywhere. It runs again after every change of the page.

(() => {
  const all = (find, from = document) => [...from.querySelectorAll(find)];
  const make = (tag, about) => Object.assign(document.createElement(tag), about);
  const kept = (name) => { try { return JSON.parse(localStorage.getItem(`offherd:${name}`)); } catch { return null; } };
  const mine = () => {
    const portfolio = kept('portfolio'), watchlist = kept('watchlist');
    const lots = Array.isArray(portfolio?.lots) ? portfolio.lots.map((lot) => lot?.ticker) : [];
    return [...new Set([...lots, ...(Array.isArray(watchlist) ? watchlist : [])])].filter((ticker) => typeof ticker === 'string');
  };

  const show = (box) => {
    const own = mine(), rows = all('.to-item').filter((row) => own.includes(row.dataset.offer));
    rows.forEach((row) => row.classList.add('to-mine'));
    box.replaceChildren();
    box.hidden = !own.length;
    if (!own.length) return;
    if (!rows.length) {
      box.textContent = `None of your ${own.length === 1 ? 'saved stocks' : `${own.length} saved stocks`} is on this list.`;
      return;
    }
    box.append(make('b', { textContent: 'On your lists: ' }));
    rows.forEach((row, at) => {
      const name = make('button', { type: 'button', textContent: row.dataset.name });
      name.addEventListener('click', () => {
        document.getElementById('to-f-all').checked = true;
        row.open = true;
        row.scrollIntoView({ block: 'center' });
      });
      box.append(at ? ', ' : '', name);
    });
  };

  // Largest first is the order the page comes in. The visitor's own stocks stay on top in every order.
  const ORDERS = [
    ['Largest Company', () => 0],
    ['Largest Gain', (a, b) => b.dataset.gap - a.dataset.gap],
    ['Next Date', (a, b) => (a.dataset.day || '9').localeCompare(b.dataset.day || '9')],
    ['Name', (a, b) => a.dataset.name.localeCompare(b.dataset.name)],
  ];
  const order = (place) => {
    const list = place.closest('.to-list'), rows = all('.to-item', list), end = make('i', { hidden: true });
    const most = rows.filter((row) => !row.classList.contains('to-later')).length;
    const sort = (by) => {
      rows[0].parentNode.insertBefore(end, all('.to-item', list)[0]);
      const mine = (row) => (row.classList.contains('to-mine') ? 0 : 1);
      [...rows].sort((a, b) => mine(a) - mine(b) || ORDERS[by][1](a, b) || rows.indexOf(a) - rows.indexOf(b)).forEach((row, at) => {
        row.classList.toggle('to-later', at >= most);
        end.before(row);
      });
      end.remove();
    };
    const choose = make('select', {});
    choose.setAttribute('aria-label', 'Sort the offers by');
    ORDERS.forEach(([name], value) => choose.append(make('option', { value, textContent: name })));
    choose.addEventListener('change', () => sort(Number(choose.value)));
    place.replaceChildren('Sort by ', choose);
    sort(0);
  };

  // The page itself since January 2, 2027. The one before it, which takeovers_view.py draws, stays at ?old=1 and where the new one can't load
  const start = (place) => {
    const older = () => document.documentElement.classList.add('to-older'); // takeovers_view.py hides the older page without it
    if (new URLSearchParams(location.search).has('old')) { older(); return; }
    import(place.dataset.code).then(({ default: run }) => run({ place, mine: mine() })).catch((error) => { console.error(error); older(); });
  };

  let waiting = false;
  const settle = () => {
    waiting = false;
    for (const place of all('.to-new')) if (!place.shown) { place.shown = true; start(place); }
    for (const box of all('.to-yours')) if (!box.shown) { box.shown = true; show(box); }
    for (const place of all('.to-order')) if (!place.shown) { place.shown = true; order(place); }
  };
  window.offherdOffers?.stop();
  const watch = new MutationObserver(() => { if (!waiting) { waiting = true; requestAnimationFrame(settle); } });
  watch.observe(document.body, { childList: true, subtree: true });
  window.offherdOffers = { stop: () => watch.disconnect() };
  settle();
})();
