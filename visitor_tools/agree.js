// The notice about the Disclaimer and Terms, on both sites. terms_view.py has its words. It shows until the visitor accepts, and the
// browser keeps the date of the version they accepted. A later version asks again.

(() => {
  const PLACE = 'offherd:terms';
  let here = window.offherdAgreed ?? null; // for a private window that refuses storage, so that the answer lasts for this page
  const accepted = () => {
    try { return JSON.parse(localStorage.getItem(PLACE)) ?? here; } catch { return here; }
  };
  const show = () => {
    for (const notice of document.querySelectorAll('.terms-notice')) {
      const hidden = accepted() === notice.dataset.version;
      if (notice.hidden !== hidden) notice.hidden = hidden;
      // Room below the page, so that the notice never covers its last lines
      const room = hidden ? '' : `${notice.offsetHeight}px`, page = document.querySelector('.block-container');
      if (page && page.style.marginBottom !== room) page.style.marginBottom = room;
    }
  };
  const click = (event) => {
    const notice = event.target.closest?.('[data-agree]')?.closest('.terms-notice');
    if (!notice) return;
    here = window.offherdAgreed = notice.dataset.version;
    try { localStorage.setItem(PLACE, JSON.stringify(here)); } catch { /* a private window can refuse */ }
    show();
  };

  let waiting = false;
  window.offherdAgree?.stop();
  const watch = new MutationObserver(() => { if (!waiting) { waiting = true; requestAnimationFrame(() => { waiting = false; show(); }); } });
  watch.observe(document.body, { childList: true, subtree: true });
  document.addEventListener('click', click);
  addEventListener('resize', show);
  addEventListener('storage', show); // accepted in another tab
  window.offherdAgree = { stop: () => { watch.disconnect(); document.removeEventListener('click', click); removeEventListener('resize', show); removeEventListener('storage', show); } };
  show();
})();
