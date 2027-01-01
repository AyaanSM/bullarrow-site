// The list of investors on Top Investors, on both sites: one kind of investor at a time, and the order. And the two views above it on
// phones. smart_money_view.py writes every row, so nothing is loaded for this. It runs again after every change of the page.

(() => {
  const KEPT = 'offherd-investors', all = (find, from = document) => [...from.querySelectorAll(find)];
  const make = (tag, about) => Object.assign(document.createElement(tag), about);
  // The choice is there again after a look at one investor, and gone with the tab
  const kept = () => { try { return JSON.parse(sessionStorage.getItem(KEPT)) ?? {}; } catch { return {}; } };
  const keep = (now) => { try { sessionStorage.setItem(KEPT, JSON.stringify(now)); } catch { /* a private window can refuse */ } };

  const start = (table) => {
    const box = table.parentElement, body = table.tBodies[0], rows = all('tr', body), first = Number(table.dataset.first), name = table.dataset.name;
    const kinds = JSON.parse(table.dataset.kinds), heads = all('th[data-sort]', table), last = kept()[name] ?? {};
    const now = { kind: Object.hasOwn(kinds, last.kind) ? last.kind : Object.keys(kinds)[0], sort: heads.some((head) => head.dataset.sort === last.sort) ? last.sort : '', up: last.up === true, open: last.open === true };
    all('.ti-choose, .ti-more', box).forEach((part) => part.remove());

    const pills = make('div', { className: 'ti-pills' }), order = make('select', { ariaLabel: 'Order of the list' }), choose = make('div', { className: 'ti-choose' });
    pills.setAttribute('role', 'group');
    pills.setAttribute('aria-label', 'Kind of investor');
    for (const [kind, title] of Object.entries(kinds)) {
      const pill = make('button', { type: 'button', textContent: title });
      pill.dataset.kind = kind;
      pill.addEventListener('click', () => { Object.assign(now, { kind, open: false }); show(); });
      pills.append(pill);
    }
    order.append(make('option', { value: '', textContent: 'Popular First' }), ...heads.map((head) => make('option', { value: head.dataset.sort, textContent: head.dataset.title })));
    order.addEventListener('change', () => { Object.assign(now, { sort: order.value, up: false }); show(); });
    if (pills.children.length > 1) choose.append(pills);
    choose.append(order);
    (box.querySelector('.ti-legend') ?? table).before(choose);

    for (const head of heads) {
      const button = make('button', { type: 'button', textContent: head.dataset.title });
      button.addEventListener('click', () => { Object.assign(now, now.sort === head.dataset.sort ? { up: !now.up } : { sort: head.dataset.sort, up: false }); show(); });
      head.replaceChildren(button, ...all('small', head));
    }

    const more = make('button', { type: 'button', className: 'ti-more' });
    more.addEventListener('click', () => { Object.assign(now, more.whole ? { kind: 'all', open: true } : { open: true }); show(); });
    table.after(more);

    function show() {
      const value = (row) => { const text = row.dataset[now.sort]; return text === undefined || text === '' ? null : Number(text); };
      const sorted = now.sort ? [...rows].sort((one, other) => {
        const [a, b] = [value(one), value(other)];
        return a === null || b === null ? (a === null) - (b === null) : now.up ? a - b : b - a; // without a value at the end, in both orders
      }) : rows;
      const picked = sorted.filter((row) => row.dataset.kinds.split(' ').includes(now.kind));
      rows.forEach((row) => { row.hidden = true; });
      picked.forEach((row, at) => { row.hidden = !now.open && at >= first; });
      body.append(...sorted);
      const rest = now.open ? 0 : picked.length - first;
      more.whole = rest <= 0 && now.kind !== 'all' && Object.hasOwn(kinds, 'all'); // the end of one kind leads to everyone
      more.hidden = rest <= 0 && !more.whole;
      more.textContent = more.whole ? `Show All ${rows.length} Investors` : `Show ${rest} More`;
      all('button', pills).forEach((pill) => pill.setAttribute('aria-pressed', pill.dataset.kind === now.kind));
      heads.forEach((head) => head.setAttribute('aria-sort', head.dataset.sort !== now.sort ? 'none' : now.up ? 'ascending' : 'descending'));
      order.value = now.sort;
      table.dataset.by = now.sort; // a phone shows this figure too
      const open = pills.querySelector('[aria-pressed="true"]');
      if (open) pills.scrollLeft = open.offsetLeft - pills.offsetLeft - (pills.clientWidth - open.offsetWidth) / 2;
      keep({ ...kept(), [name]: now });
    }
    show();
  };

  let waiting = false;
  const settle = () => {
    waiting = false;
    for (const views of all('.ti-views')) { // on phones: the stocks, or who bought the first of them
      if (views.started) continue;
      views.started = true;
      const box = views.closest('.ti-answer'), buttons = all('button', views);
      const show = (at) => { box.dataset.view = at; buttons.forEach((button, place) => button.setAttribute('aria-pressed', place === at)); };
      buttons.forEach((button, at) => button.addEventListener('click', () => show(at)));
    }
    for (const table of all('table.ti-list')) {
      if (table.started) continue;
      table.started = true;
      start(table);
    }
  };
  window.offherdInvestors?.stop();
  const watch = new MutationObserver(() => { if (!waiting) { waiting = true; requestAnimationFrame(settle); } });
  watch.observe(document.body, { childList: true, subtree: true });
  window.offherdInvestors = { stop: () => watch.disconnect() };
  settle();
})();
