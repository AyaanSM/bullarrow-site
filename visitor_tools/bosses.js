// What Bosses Are Paid For, on both sites: finds a company in the list by its name, symbol or boss, and names the visitor's own stocks
// that are in it. Those are kept in this browser, and nothing is sent anywhere. It runs again after every change of the page.

(() => {
  const all = (find, from = document) => [...from.querySelectorAll(find)];
  const make = (tag, about) => Object.assign(document.createElement(tag), about);
  const kept = (name) => { try { return JSON.parse(localStorage.getItem(`offherd:${name}`)); } catch { return null; } };
  const mine = () => {
    const portfolio = kept('portfolio'), watchlist = kept('watchlist');
    const lots = Array.isArray(portfolio?.lots) ? portfolio.lots.map((lot) => lot?.ticker) : [];
    return [...lots, ...(Array.isArray(watchlist) ? watchlist : [])];
  };
  const plain = (text) => text.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9 ]/g, '');

  const settleList = (list) => {
    const rows = all('.bp-item', list), place = list.querySelector('.bp-find'), first = list.querySelector('#bp-f-all');
    const box = make('input', { type: 'search', placeholder: 'Find a company', autocomplete: 'off' });
    const none = make('p', { className: 'bp-nobody', hidden: true });
    box.setAttribute('aria-label', 'Find a company or boss');
    none.setAttribute('role', 'status');
    let before = null; // the filter that was on when the typing began
    const find = () => {
      const typed = plain(box.value).replaceAll(' ', '');
      if (typed && !before) before = list.querySelector('.bp-pills :checked');
      if (typed) first.checked = true;
      else if (before) { before.checked = true; before = null; }
      list.classList.toggle('bp-finding', Boolean(typed));
      const exact = rows.filter((row) => typed && plain(row.dataset.name).replaceAll(' ', '') === typed); // so that Nike doesn't bring Nikesh
      const found = rows.filter((row) => {
        const fits = typed && (exact.length ? exact.includes(row) : row.dataset.ticker.toLowerCase() === typed || plain(row.dataset.find).split(' ').some((_, at, words) => words.slice(at).join('').startsWith(typed)));
        row.classList.toggle('bp-hit', Boolean(fits));
        return fits;
      });
      none.hidden = !typed || found.length > 0;
      none.textContent = `“${box.value.trim()}” isn’t among these ${rows.length} companies yet.`;
    };
    box.addEventListener('input', find);
    list.querySelector('.bp-pills').addEventListener('change', () => { before = null; box.value = ''; find(); });
    const ORDERS = [
      ['Largest First', () => 0], ['Highest Pay', (a, b) => b.dataset.pay - a.dataset.pay], ['Highest Bonus', (a, b) => b.dataset.bonus - a.dataset.bonus],
      ['Lowest Bonus', (a, b) => (a.dataset.bonus < 0) - (b.dataset.bonus < 0) || a.dataset.bonus - b.dataset.bonus], ['Name', (a, b) => a.dataset.name.localeCompare(b.dataset.name)],
    ];
    const most = rows.filter((row) => !row.classList.contains('bp-later')).length;
    const order = make('select', {}), said = make('label', { textContent: 'Sort by ' });
    ORDERS.forEach(([name], value) => order.append(make('option', { value, textContent: name })));
    order.addEventListener('change', () => {
      const end = make('i', { hidden: true });
      all('.bp-item', list).at(-1).after(end);
      [...rows].sort((a, b) => ORDERS[order.value][1](a, b) || rows.indexOf(a) - rows.indexOf(b)).forEach((row, at) => { row.classList.toggle('bp-later', at >= most); end.before(row); });
      end.remove();
    });
    said.append(order);
    place.append(box, said);
    list.querySelector('.bp-rest')?.before(none);

    const own = mine(), held = rows.filter((row) => own.includes(row.dataset.ticker));
    if (!held.length) return;
    const line = make('p', { className: 'bp-own' });
    line.append(make('b', { textContent: 'On your lists: ' }));
    held.forEach((row, at) => {
      const name = make('button', { type: 'button', textContent: row.dataset.name });
      name.addEventListener('click', () => {
        box.value = row.dataset.name;
        find();
        row.open = true;
        row.scrollIntoView({ block: 'center' });
      });
      line.append(at ? ', ' : '', name);
    });
    place.after(line);
  };

  let waiting = false;
  const settle = () => {
    waiting = false;
    for (const list of all('.bp-list')) if (!list.settled) { list.settled = true; settleList(list); }
  };
  window.offherdBosses?.stop();
  const watch = new MutationObserver(() => { if (!waiting) { waiting = true; requestAnimationFrame(settle); } });
  watch.observe(document.body, { childList: true, subtree: true });
  window.offherdBosses = { stop: () => watch.disconnect() };
  settle();
})();
