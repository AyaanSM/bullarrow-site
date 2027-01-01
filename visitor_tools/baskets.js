// The order of the table of strategies, the shares that an amount makes in equal parts, and the list to copy or download, on both sites. basket_view.py writes the rows.
// The amount stays in the page and is sent nowhere.

(() => {
  const MOST = 1e9;
  const all = (find, from = document) => [...from.querySelectorAll(find)];
  const amountOf = (box) => Math.min(Number(box.querySelector('[data-amount]')?.value.replace(/[^0-9.]/g, '')) || 0, MOST);
  const written = (shares) => shares.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

  const show = (box) => {
    const part = amountOf(box) / Number(box.dataset.basket);
    for (const cell of all('[data-price]', box)) cell.textContent = written(part / Number(cell.dataset.price));
    const each = box.querySelector('[data-each]');
    if (each) each.textContent = `$${part.toLocaleString('en-US', { maximumFractionDigits: part < 100 ? 2 : 0 })} of Each`;
  };
  // One line per stock, with what the page shows of it. The shares are there only when a basket has an amount.
  const lines = (box) => {
    const counted = !!box.querySelector('[data-amount]');
    return [['Ticker', 'Company', ...(counted ? ['Shares'] : []), 'Price'], ...all('[data-ticker]', box).map((row) => {
      const shares = row.querySelector('[data-price]')?.textContent.replaceAll(',', '') ?? '';
      return [row.dataset.ticker, row.dataset.company, ...(counted ? [shares] : []), row.dataset.cost];
    })];
  };

  const typed = (event) => { const box = event.target.matches?.('[data-amount]') && event.target.closest('[data-basket]'); if (box) show(box); };
  const left = (event) => {
    if (!event.target.matches?.('[data-amount]')) return;
    const box = event.target.closest('[data-basket]');
    event.target.value = `$${amountOf(box).toLocaleString('en-US')}`;
  };
  // The strategies in the order that was pressed. The two markets stay on top
  const LOW_FIRST = 'trades';
  const sort = (button) => {
    const by = button.dataset.sort, table = button.closest('[data-sorted]').querySelector('table');
    for (const one of all('[data-sort]', button.parentElement)) one.setAttribute('aria-pressed', String(one === button));
    const rows = all('tr[data-return]', table), value = (row) => Number(row.dataset[by]) * (by === LOW_FIRST ? -1 : 1);
    rows.sort((a, b) => value(b) - value(a) || Number(b.dataset.return) - Number(a.dataset.return));
    for (const row of rows) row.parentElement.append(row);
    table.dataset.by = by;
  };
  const click = async (event) => {
    const order = event.target.closest?.('[data-sort]');
    if (order) return sort(order);
    const more = event.target.closest?.('.sg-more');
    if (more) return more.setAttribute('aria-expanded', String(more.closest('tr').classList.toggle('open')));
    const button = event.target.closest?.('[data-basket] button');
    if (!button) return;
    const box = button.closest('[data-basket]');
    if ('copy' in button.dataset) {
      const usual = button.dataset.copy;
      try { await navigator.clipboard.writeText(lines(box).map((line) => line.join('\t')).join('\n')); button.textContent = 'Copied'; }
      catch { button.textContent = "Your Browser Didn't Allow It"; }
      setTimeout(() => { button.textContent = usual; }, 2000);
    } else {
      const text = lines(box).map((line) => line.map((value) => `"${value.replaceAll('"', '""')}"`).join(',')).join('\r\n');
      const link = Object.assign(document.createElement('a'), { href: URL.createObjectURL(new Blob(['\ufeff', text], { type: 'text/csv' })), download: `${button.dataset.save}.csv` });
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    }
  };

  window.offherdBaskets?.stop();
  const heard = { input: typed, focusout: left, click };
  for (const [name, act] of Object.entries(heard)) document.addEventListener(name, act);
  window.offherdBaskets = { stop: () => { for (const [name, act] of Object.entries(heard)) document.removeEventListener(name, act); } };
})();
