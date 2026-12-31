// The slider of an example on Option Strategies: what the strategy earns or loses at each share price. options_view.py writes the
// numbers and the first answer into the page, so this only answers when the slider moves.

(() => {
  if (window.offherdOptions) return;
  window.offherdOptions = true;
  // The first contract of Unusual Options is open from the start, which a phone hides so that the list comes first
  document.addEventListener('click', (event) => {
    const first = event.target.closest?.('.oa-first > summary')?.parentElement;
    if (!first || event.target.closest('a') || first.classList.contains('oa-seen') || innerWidth > 1000) return;
    if (first.open) event.preventDefault();
    first.classList.add('oa-seen');
  });
  document.addEventListener('input', (event) => {
    const box = event.target.closest?.('[data-try]');
    if (!box) return;
    const about = JSON.parse(box.dataset.try), slider = event.target, at = slider.value - slider.min, gain = about.gains[at];
    const money = (value) => about.sign + Math.abs(value).toLocaleString(about.sign === '₹' ? 'en-IN' : 'en-US');
    const result = box.querySelector('[data-out="result"]'), price = money(slider.value * about.scale);
    box.querySelector('[data-out="price"]').textContent = price;
    result.textContent = `${gain > 0 ? 'gain' : gain < 0 ? 'lose' : 'gain or lose'} ${money(gain)}`;
    result.className = gain > 0 ? 'up' : gain < 0 ? 'dn' : '';
    slider.setAttribute('aria-valuetext', `${price}: ${result.textContent}`);
    box.style.setProperty('--at', `${at / (slider.max - slider.min) * 100}%`);
    box.style.setProperty('--up', `${about.up[at]}%`);
  });
})();
