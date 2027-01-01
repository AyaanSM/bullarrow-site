// What changed on the Portfolio since the last visit, on both sites: since_view.py writes the past month, and this keeps what is
// newer than that visit. The first visit shows nothing. It runs after tools.js.

(() => {
  const all = (find, from = document) => [...from.querySelectorAll(find)];
  const escaped = (text) => String(text).replace(/[&<>"']/g, (letter) => `&#${letter.charCodeAt(0)};`);
  const HOUR = 3600e3, EVENING = 23 * HOUR, SMALL = matchMedia('(max-width: 640px)'); // a day's events are on the site from its evening on
  const WARNED = 'Warning: '; // as stock_changes.GAVE

  const show = (box) => {
    const last = window.offherdTools.lastVisit('portfolio');
    if (last === null) return;
    const { days, closed, sign, worth, index, market, moved, lines, next } = JSON.parse(box.dataset.about), words = sign === '₹' ? 'en-IN' : 'en-US';
    const money = (value) => `${value < 0 ? '\u2212' : '+'}${sign}${Math.round(Math.abs(value)).toLocaleString(words)}`, percent = (value) => `${value < 0 ? '\u2212' : '+'}${(100 * Math.abs(value)).toFixed(1)}%`, tone = (value) => (value < 0 ? 'down' : 'up');
    const long = last < Date.parse(days[0]), at = Math.max(days.findLastIndex((day) => Date.parse(day) + closed * HOUR <= last), 0);
    const when = new Date(last), today = new Date().toDateString() === when.toDateString(), before = new Date(Date.now() - 24 * HOUR).toDateString() === when.toDateString();
    const said = long ? 'more than a month ago' : today ? 'earlier today' : before ? 'yesterday' : when.toLocaleDateString('en-US', { month: 'long', day: 'numeric' });
    // Since yesterday's close is what Today says above, so it isn't said again
    const each = at < days.length - 1 ? moved.map(([name, values]) => [name, values[at]]).sort((one, other) => other[1] - one[1]) : [], sum = each.reduce((whole, [, value]) => whole + value, 0);
    const ends = each.length > 1 ? [each[0], each.at(-1)].filter(([, value], place) => (place ? value < 0 : value > 0)) : [];
    const fresh = lines.filter(([day]) => long || Date.parse(day) + EVENING > last).sort((one, other) => other[4] - one[4] || (other[0] > one[0] ? 1 : -1));
    const best = fresh.filter(([, name], place) => fresh.findIndex((one) => one[1] === name) === place), shown = best.slice(0, SMALL.matches ? 3 : 5).sort((one, other) => other[3].startsWith(WARNED) - one[3].startsWith(WARNED) || (other[0] > one[0] ? 1 : other[0] < one[0] ? -1 : 0)), more = fresh.length - shown.length;
    const date = (day) => new Date(day).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' });
    const row = ([day, name, link, text]) => `<li><span${text.startsWith(WARNED) ? ' class="sv-warned"' : ''}><a href="${escaped(link)}" target="_self">${escaped(name)}</a>${text.startsWith(WARNED) ? `<span class="tag">Told the SEC</span> ${escaped(text.slice(WARNED.length))}` : escaped(text)}</span><time>${date(day)}</time></li>`;
    // With nothing new, what comes next. The day counts from today where the visitor is
    const left = next && Math.round((Date.parse(next[2]) - Date.parse(`${new Date().getFullYear()}-${String(new Date().getMonth() + 1).padStart(2, '0')}-${String(new Date().getDate()).padStart(2, '0')}`)) / (24 * HOUR));
    const soon = next && left >= 0 ? `<p class="next">Next: <a href="${escaped(next[1])}" target="_self">${escaped(next[0])}</a> ${next[3] ? 'should report its results around' : 'reports its results on'} ${date(next[2])}, ${left === 0 ? 'today' : left === 1 ? 'tomorrow' : `in ${left} days`}</p>` : '';
    box.classList.toggle('bare', !each.length);
    box.classList.toggle('quiet', !shown.length);
    box.innerHTML = `<h2>Since Your Last Visit<small>${said}</small></h2>`
      + `<div class="sv-money">${each.length ? `<p><b class="${tone(sum)}">${money(sum)}</b><span class="${tone(sum)}">${percent(sum / (worth - sum))}</span></p><p>${escaped(index)}: ${percent(market[at])}</p>${ends.length ? `<dl>${ends.map(([name, value]) => `<div><dt>${escaped(name)} ${value < 0 ? 'hurt' : 'helped'} most</dt><dd class="${tone(value)}">${money(value)}</dd></div>`).join('')}</dl>` : ''}` : ''}</div>`
      + `<div class="sv-news">${shown.length ? `<ul>${shown.map(row).join('')}</ul>` : `<p class="none">No important company news</p>${soon}`}${more ? `<button type="button">${more} More in News</button>` : ''}</div>`;
    box.querySelector('button')?.addEventListener('click', () => all('.st-key-portfolio_view button').find((one) => one.textContent.trim() === 'News')?.click());
    box.classList.add('on');
  };

  let waiting = false;
  const settle = () => {
    waiting = false;
    for (const box of all('.sv[data-about]')) if (box.shown !== box.dataset.about && window.offherdTools) { box.shown = box.dataset.about; show(box); }
  };
  // The Streamlit site runs this again when the page is drawn anew, so whatever an earlier run left has to go
  window.offherdSince?.stop();
  const watch = new MutationObserver(() => { if (!waiting) { waiting = true; requestAnimationFrame(settle); } });
  watch.observe(document.body, { childList: true, subtree: true });
  window.offherdSince = { stop: () => watch.disconnect() };
  settle();
})();
