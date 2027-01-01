// What Home does in the browser, on both sites: how long until the market opens, and what changed
// since the last visit. The page works without it, but for the list of changes. It runs after
// visitor_tools/tools.js. landing_view.py puts it on the Streamlit site, and fast_site/build.py on the other one.

(() => {
  const all = (find, from = document) => [...from.querySelectorAll(find)];
  const escaped = (text) => String(text).replace(/[&<>"']/g, (letter) => `&#${letter.charCodeAt(0)};`);

  const last = window.offherdTools.lastVisit('home');
  const dayText = (day) => new Date(day).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' });

  // ---------------------------------------------------------------- what changed

  const SHOWN = 3;
  // The link names the ticker. Only bullarrow.com has the logos
  const logo = (link) => (window.offherdSite ? `<img class="logo" src="${window.offherdSite.root}/logos/${escaped(decodeURIComponent(link.split(/stock[=/]/).pop().split('#')[0]).replace(/[^A-Za-z0-9.-]/g, '_'))}.webp" alt="">` : '');
  // Only for a visitor with stocks of their own. rows are [day, ticker, company, link, text], newest first. A day's reports arrive in its evening, so all of the day of the last visit counts as new.
  // Home is for what is new: older items and all beyond the first few are on My Stocks
  const show = (place, { rows, worth, today, way }) => {
    const since = last && new Date(last).toISOString().slice(0, 10), visited = last && new Date(last).toLocaleDateString('en-US', { month: 'long', day: 'numeric' }); // where the visitor is
    const fresh = since ? rows.filter(([day]) => day >= since) : rows;
    // What a company warned the SEC of comes before the rest. stock_changes.py starts those lines with this word
    const warns = ([, , , , text]) => text.startsWith('Warning: '), seen = [...fresh.filter(warns), ...fresh.filter((row) => !warns(row))];
    const said = !fresh.length ? (since ? `Nothing new since your last visit on ${visited}.` : 'Nothing new in the past month.')
      : `${fresh.length > SHOWN ? `${SHOWN} of ${fresh.length} changes` : fresh.length === 1 ? '1 change' : `${fresh.length} changes`} ${since ? `since your last visit on ${visited}` : 'from the past month'}.`;
    place.innerHTML = (worth ? `<p class="worth"><span>My Portfolio</span> <b data-lit="worth">${escaped(worth)}</b> ${today ? `<i class="${escaped(way)}" data-lit="worth today">${escaped(today)}</i> <span class="when">on the last trading day</span>` : ''}</p>` : '')
      + `<p class="said">${said}</p>`
      + (seen.length ? `<ul>${seen.slice(0, SHOWN).map(([day, , name, link, text]) => `<li>${logo(link)}<a href="${escaped(link)}" target="_self"><b>${escaped(name)}</b><span>${escaped(text).replace(/^Warning: /, '<em>Warning</em> ')}</span></a><time>${dayText(day)}</time></li>`).join('')}</ul>` : '');
  };

  // ---------------------------------------------------------------- the page

  // How long it is until the market opens
  const write = (box, text) => { if (box.textContent !== text) box.textContent = text; };
  const many = (count, word) => `${count} ${word}${count === 1 ? '' : 's'}`;
  const tellTimes = () => {
    for (const line of all('.opens[data-opens]')) {
      const minutes = Math.ceil((line.dataset.opens * 1000 - Date.now()) / 60000), hours = Math.floor(minutes / 60);
      if (minutes < 600) write(line.firstElementChild, minutes <= 0 ? 'Opening Now.' : `Opens in ${[hours && many(hours, 'Hour'), minutes % 60 && many(minutes % 60, 'Minute')].filter(Boolean).join(' ')}.`);
    }
  };
  const clock = setInterval(tellTimes, 15000);

  let waiting = false;
  const settle = () => {
    waiting = false;
    for (const place of all('.changes[data-changes]')) {
      if (place.shown === place.dataset.changes) continue;
      place.shown = place.dataset.changes;
      show(place, JSON.parse(place.dataset.changes));
    }
    tellTimes();
  };

  // Marks the page while the search is in use, for the styles of a phone. Safari's own :focus-within missed it
  const typing = (event) => document.documentElement.toggleAttribute('data-typing', event.type === 'focusin' && Boolean(event.target.closest?.('.st-key-first_look > :nth-child(2)')));

  // The Streamlit site runs this again when the page is drawn anew, so whatever an earlier run left has to go
  window.offherdHome?.stop();
  document.addEventListener('focusin', typing);
  document.addEventListener('focusout', typing);
  const watch = new MutationObserver(() => { if (!waiting) { waiting = true; requestAnimationFrame(settle); } });
  watch.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['data-changes'] });
  window.offherdHome = { stop() { clearInterval(clock); document.removeEventListener('focusin', typing); document.removeEventListener('focusout', typing); watch.disconnect(); } };
  settle();
})();
