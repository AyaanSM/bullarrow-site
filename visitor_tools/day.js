// Play the Day on Markets, see company_map.py: the map, the index and the clock go through the day in steps of 15 minutes. One listener for
// the whole page, as the market pages are drawn again every minute, which must not stop a day that plays.

(() => {
  if (window.offherdDay) return;
  window.offherdDay = true;
  const EVERY = 420, FULL = 100, DEEPEST = 300; // ms for a step, and hundredths of a percent, as in company_map.py
  let timer = 0, step = null; // step is null while the map shows the newest prices
  const signed = (change, digits) => { const text = Math.abs(change).toFixed(digits); return Number(text) ? `${change < 0 ? '−' : '+'}${text}%` : `${text}%`; };
  const box = () => document.querySelector('.cm-play');

  const show = () => {
    const play = box();
    if (!play) return stop();
    const day = JSON.parse(play.dataset.day), last = day.times.length - 1, map = play.parentElement.querySelector('.cm-map'), then = step !== null && !(day.same && step === last);
    const at = step ?? last, input = play.querySelector('input'), time = `${day.day}, ${day.times[at]}`;
    map.parentElement.classList.toggle('cm-playing', then);
    [...map.children].forEach((tile, place) => {
      const change = day.steps[at][place];
      if (!then || change === undefined) { tile.style.background = ''; return; }
      const size = Math.abs(change), way = change < 0 ? 'down' : 'up', near = size < 0.5 ? 0 : Math.min(1, 0.15 + 1.25 * size / FULL), far = Math.max(0, Math.min(1, (size - FULL) / (DEEPEST - FULL)));
      tile.style.background = `color-mix(in srgb, color-mix(in srgb, var(--map-${way}-deep) ${far * 100}%, var(--map-${way})) ${near * 100}%, var(--map-flat))`;
      tile.querySelector('.cm-then').textContent = signed(change / 100, 1);
    });
    input.value = at;
    input.setAttribute('aria-valuetext', time);
    play.querySelector('.cm-track').style.setProperty('--at', at / last);
    play.querySelector('.cm-now b').textContent = then || day.same ? `${day.short} ${day.times[at]}` : day.day;
    play.querySelector('.cm-now i').textContent = signed((day.index[at] / day.before - 1) * 100, 2);
    const button = play.querySelector('button');
    button.textContent = timer ? 'Stop' : then && step === last ? 'Show Newest' : button.dataset.says;
  };

  const stop = () => { clearInterval(timer); timer = 0; };

  const start = () => {
    step = 0;
    timer = setInterval(() => {
      const play = box();
      if (!play) { stop(); step = null; return; }
      step += 1;
      if (step >= Number(play.querySelector('input').max)) stop();
      show();
    }, EVERY);
    show();
  };

  document.addEventListener('click', ({ target }) => {
    if (!target.closest?.('.cm-play button')) return;
    const last = Number(box().querySelector('input').max);
    if (timer) { stop(); show(); }
    else if (step === last && box().parentElement.classList.contains('cm-playing')) { step = null; show(); }
    else start();
  });
  document.addEventListener('input', ({ target }) => { if (target.matches?.('.cm-play input')) { stop(); step = Number(target.value); show(); } });
  // A page that was drawn again while the visitor looks at another time of the day
  new MutationObserver((changes) => { if (step !== null && changes.some(({ addedNodes }) => [...addedNodes].some((node) => node.nodeType === 1 && (node.matches('.cm-play') || node.querySelector('.cm-play'))))) show(); }).observe(document.body, { childList: true, subtree: true });
})();
