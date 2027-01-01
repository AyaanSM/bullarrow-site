// A stock's page, on both sites: what is new since the visitor last looked at this stock, and their own view on what the
// company will earn. case_view.py writes the parts. Both are kept in this browser only. The sums are those of stock_case.outcome.

(() => {
  const all = (find, from = document) => [...from.querySelectorAll(find)];
  const SEEN = 'offherd:stocks-seen', VIEWS = 'offherd:stock-views';
  const PAUSE = 30 * 60e3; // ms away that make the next look a new visit
  const MOST = 300; // stocks remembered
  const DAY_OVER = document.documentElement.dataset.country === 'in' ? 10 : 21; // the hour in UTC when a day's trading is over
  const read = (place) => { try { return JSON.parse(localStorage.getItem(place)) || {}; } catch { return {}; } };
  const write = (place, value) => { try { localStorage.setItem(place, JSON.stringify(value)); return true; } catch { return false; } };
  const dayText = (time) => new Date(time).toLocaleDateString('en-US', { month: 'long', day: 'numeric', ...(Date.now() - time > 300 * 864e5 ? { year: 'numeric' } : {}) });
  const shown = () => { const text = document.querySelector('.co-price b')?.textContent; return text ? Number(text.replace(/[^\d.]/g, '')) || null : null; };
  const money = (value, sign) => `${sign}${value.toLocaleString(sign === '₹' ? 'en-IN' : 'en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  const sign = () => (document.querySelector('.co-price b')?.textContent.trim()[0] === '₹' ? '₹' : '$');
  const percent = (value) => `${Math.abs(value) < 0.0005 ? 0 : Math.abs(value * 100).toFixed(1)}%`;

  // ---------------------------------------------------------------- since the last look

  const looks = window.offherdLooks ??= {};
  const lastLook = (ticker) => {
    if (ticker in looks) return looks[ticker];
    const kept = read(SEEN), now = Date.now(), one = kept[ticker] ?? {};
    if (one.at && now - one.at > PAUSE) one.last = { at: one.at, price: one.price };
    looks[ticker] = one.last ?? null;
    kept[ticker] = { at: now, price: shown(), ...(one.last ? { last: one.last } : {}) };
    write(SEEN, Object.fromEntries(Object.entries(kept).sort((a, b) => b[1].at - a[1].at).slice(0, MOST)));
    return looks[ticker];
  };

  const compared = (from, to) => {
    const moved = to / from - 1;
    return Math.abs(moved) < 0.0005 ? ['hardly moved', ''] : [`${moved > 0 ? 'up' : 'down'} ${percent(moved)}`, moved > 0 ? 'up' : 'down'];
  };

  const news = (box) => {
    const last = lastLook(box.dataset.seen), lines = all('li[data-day]', box), more = box.querySelector('.cs-more');
    more?.addEventListener('click', () => { lines.forEach((line) => { line.hidden = false; }); more.remove(); });
    if (!last) return;
    const fresh = lines.filter((line) => Date.parse(line.dataset.day) + DAY_OVER * 3600e3 > last.at);
    fresh.forEach((line) => line.classList.add('fresh'));
    const words = box.querySelector('.since'), now = shown();
    words.textContent = `You last looked on ${dayText(last.at)}${last.price ? ` at ${money(last.price, sign())}` : ''}.`;
    // A share split in between would look like a crash or a jump, so a very large move is left out
    if (last.price && now && now / last.price > 0.55 && now / last.price < 1.8) {
      const [text, kind] = compared(last.price, now);
      const part = Object.assign(document.createElement('b'), { textContent: text, className: kind });
      words.append(kind ? ' The price is ' : ' The price has ', part, ' since.');
    }
    if (!fresh.length) words.append(' Nothing else is new.');
  };

  // ---------------------------------------------------------------- an own view

  const view = (box) => {
    const about = JSON.parse(box.dataset.view), field = (name) => box.querySelector(`[data-in="${name}"]`), out = (name) => box.querySelector(`[data-out="${name}"]`);
    const own = box.querySelector('.cs-bars .own'), result = box.querySelector('.cs-out'), save = box.querySelector('.cs-save'), kept = box.querySelector('.cs-kept');
    const bars = all('.cs-bars i[data-value]', box), highest = Math.max(...bars.map((bar) => Number(bar.dataset.value)));
    let exact = about.growth; // what the price needs has a decimal that the slider's steps can't show
    const sums = () => {
      const growth = (exact ?? Number(field('growth').value)) / 100, pe = Number(field('pe').value);
      const price = about.base * (1 + growth) ** about.years * pe;
      return { growth, pe, price, yearly: (price / about.price) ** (1 / about.years) - 1 + about.dividend, reached: about.now * (1 + growth) ** about.years };
    };
    const draw = () => {
      const { growth, pe, price, yearly, reached } = sums();
      out('growth').textContent = `${growth < 0 ? '−' : ''}${(Math.abs(growth) * 100).toFixed(1).replace(/\.0$/, '')}%`;
      out('pe').textContent = pe;
      const top = Math.max(highest, reached);
      bars.forEach((bar) => bar.style.setProperty('--size', `${Math.max(Number(bar.dataset.value), 0) / top * 100}%`));
      own.querySelector('i').style.setProperty('--size', `${reached / top * 100}%`);
      own.querySelector('b').textContent = reached.toLocaleString('en-US', { minimumFractionDigits: about.digits, maximumFractionDigits: about.digits });
      const figure = result.querySelector('b');
      figure.textContent = `${yearly < 0 ? '−' : '+'}${percent(yearly)} a year`;
      figure.className = yearly < 0 ? 'down' : yearly >= about.wanted - 0.0005 ? 'up' : '';
      result.querySelector('span').textContent = `A share would be at ${money(price, about.sign)} in ${about.year}${about.dividend ? ', and dividends add to that' : ''}. We start from ${money(about.price, about.sign)}.`;
      // How many of 100 companies grew at least that fast, between the whole percents that were counted, as in stock_case.share_at
      if (about.odds) {
        const at = Math.min(Math.max(growth * 100 - about.oddsFrom, 0), about.odds.length - 1), low = Math.floor(at);
        const many = Math.round(about.odds[low] + (about.odds[Math.min(low + 1, about.odds.length - 1)] - about.odds[low]) * (at - low));
        out('odds').textContent = many ? `${many} of 100` : 'Fewer than 1 of 100';
        all('.cs-dots i', box).forEach((dot, place) => dot.classList.toggle('on', place < many));
      }
      all('[data-pick]', box).forEach((button) => button.setAttribute('aria-pressed', String(Math.abs(Number(button.dataset.pick) - growth * 100) < 0.051 && (!button.dataset.pe || Number(button.dataset.pe) === pe))));
    };
    const remind = () => {
      const mine = read(VIEWS)[about.ticker];
      kept.hidden = !mine;
      if (!mine) { save.textContent = 'Save My View'; return; }
      const now = shown() ?? about.price, [text] = compared(mine.price, now), split = now / mine.price < 0.3 || now / mine.price > 4;
      kept.textContent = `Your view from ${dayText(mine.at)}: ${mine.growth < 0 ? '−' : ''}${Math.abs(mine.growth)}% growth a year and a P/E of ${mine.pe}, at a price of ${money(mine.price, about.sign)}.${split ? '' : ` The price ${text === 'hardly moved' ? 'has hardly moved' : `is ${text}`} since.`}`;
      save.textContent = 'Save My New View';
    };
    box.addEventListener('input', ({ target }) => { if (target.dataset.in === 'growth') exact = null; draw(); });
    box.addEventListener('click', ({ target }) => {
      const pick = target.closest('[data-pick]');
      if (pick) { exact = Number(pick.dataset.pick); field('growth').value = exact; if (pick.dataset.pe) field('pe').value = pick.dataset.pe; draw(); }
      if (target.closest('.cs-save')) {
        const { growth, pe } = sums(), views = read(VIEWS);
        views[about.ticker] = { at: Date.now(), price: shown() ?? about.price, growth: Math.round(growth * 1000) / 10, pe };
        const done = write(VIEWS, views);
        remind();
        save.textContent = done ? 'Saved in This Browser' : 'Your Browser Refused';
      }
    });
    const mine = read(VIEWS)[about.ticker];
    if (mine) { exact = mine.growth; field('growth').value = mine.growth; field('pe').value = mine.pe; }
    remind();
    draw();
  };

  const settle = () => {
    if (!document.querySelector('.co-price b')) return;
    for (const [find, run] of [['[data-seen]', news], ['[data-view]', view]]) for (const box of all(find)) if (!box.ready) { box.ready = true; run(box); }
  };
  // The Streamlit site runs this again when the page is drawn anew, so whatever an earlier run left has to go
  window.offherdCase?.disconnect();
  window.offherdCase = new MutationObserver(settle);
  window.offherdCase.observe(document.body, { childList: true, subtree: true });
  settle();
})();
