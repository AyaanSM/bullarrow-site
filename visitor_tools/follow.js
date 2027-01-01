// Strategies that a visitor follows, on both sites. Their names are kept in the browser, each with the day of the picks that the
// visitor has seen. The Follow button is on Strategies, and the Watchlist has a row for every strategy and shows the followed ones.

(() => {
  const PLACE = 'offherd:strategies';
  const all = (find, from = document) => [...from.querySelectorAll(find)];
  let kept = {};
  const read = () => {
    try { kept = JSON.parse(localStorage.getItem(PLACE)) || kept; } catch { /* storage is refused, so this lasts for one page */ }
    if (typeof kept !== 'object' || Array.isArray(kept)) kept = {};
  };
  const write = () => { try { localStorage.setItem(PLACE, JSON.stringify(kept)); } catch { /* the same */ } };
  const news = window.offherdNewPicks ??= new Set(); // stay marked as new until the visitor leaves

  // Only what differs is written, because this runs again after every change of the page
  const put = (part, name, value) => { if (part[name] !== value) part[name] = value; };
  const show = () => {
    read();
    for (const button of all('[data-follow]')) {
      const on = Object.hasOwn(kept, button.dataset.follow);
      put(button, 'textContent', on ? 'Following' : 'Follow This Strategy');
      if (button.getAttribute('aria-pressed') !== String(on)) button.setAttribute('aria-pressed', String(on));
      put(button.nextElementSibling, 'hidden', !on);
      if (on && kept[button.dataset.follow] < button.dataset.day) { kept[button.dataset.follow] = button.dataset.day; write(); }
    }
    for (const list of all('.followed')) {
      let any = false;
      for (const row of all('li', list)) {
        const { name, day } = row.dataset, on = Object.hasOwn(kept, name);
        any ||= on;
        if (on && kept[name] < day) { news.add(name); kept[name] = day; write(); }
        put(row, 'hidden', !on);
        put(row.querySelector('.new'), 'hidden', !news.has(name));
      }
      if (list.dataset.any !== String(any)) list.dataset.any = any;
    }
  };

  const click = (event) => {
    const button = event.target.closest?.('[data-follow]');
    if (!button) return;
    read();
    if (Object.hasOwn(kept, button.dataset.follow)) delete kept[button.dataset.follow];
    else kept[button.dataset.follow] = button.dataset.day;
    write();
    show();
  };

  let waiting = false;
  window.offherdFollow?.stop();
  const watch = new MutationObserver(() => { if (!waiting) { waiting = true; requestAnimationFrame(() => { waiting = false; show(); }); } });
  watch.observe(document.body, { childList: true, subtree: true });
  document.addEventListener('click', click);
  window.offherdFollow = { stop: () => { watch.disconnect(); document.removeEventListener('click', click); } };
  show();
})();
