// One-page reports, on both sites. A button of one_page_report.py holds the sheet as HTML. This opens it, and turns it into a PDF or a
// picture. The browser lays the sheet out once at the size of a US Letter page, and what stands where is then read from it and drawn
// again. So all three look the same, the words in the PDF stay words, and nothing about a visitor's portfolio leaves the device.

(() => {
  const CSS = REPORT_CSS, LOGO = LOGO_PATHS;
  const WIDE = 816, TALL = 1056, LETTER = [612, 792]; // the sheet, and the same page in the PDF's points
  const NARROW = 700; // below this the parts stand below each other on the screen
  const AT = '#report'; // the end of an address that opens the report
  const FONTS = window.offherdSite ? window.offherdSite.code.report_fonts : new URL(`${(location.pathname.match(/^.*\/~\/\+\//) || ['/'])[0]}app/static/report/inter.json`, location.origin).href;
  const WEIGHTS = [400, 500, 600, 700];

  // ---------------------------------------------------------------- what stands where on the sheet

  const written = (button, narrow) => {
    const sheet = document.createElement('article');
    sheet.className = `rp${narrow ? ' rp-narrow' : ''}`;
    sheet.innerHTML = button.report;
    sheet.querySelector('.rp-logo').innerHTML = `<svg viewBox="-136 -8 1053 112" role="img" aria-label="BullArrow"><path d="${LOGO.arrow}" fill="#0b6b4f"/><path d="${LOGO.letters}" fill="#111111"/></svg>`;
    return sheet;
  };

  const clear = (color) => color === 'transparent' || /, 0\)$/.test(color);
  const styled = (element) => getComputedStyle(element);

  // Everything visible on the sheet: {box}, {path} or {text}, in the sheet's own units
  const read = (sheet) => {
    const from = sheet.getBoundingClientRect(), found = [];
    const place = (rect) => ({ x: rect.left - from.left, y: rect.top - from.top, w: rect.width, h: rect.height });
    const box = (x, y, w, h, color, round = 0) => { if (w > 0 && h > 0) found.push({ kind: 'box', x, y, w, h, color, round: Math.min(round, w / 2, h / 2) }); };
    const drawing = (svg) => {
      const { x, y, w, h } = place(svg.getBoundingClientRect()), view = svg.viewBox.baseVal, scale = Math.min(w / view.width, h / view.height);
      for (const part of svg.children) {
        const value = (name) => Number(part.getAttribute(name)), { fill, stroke, strokeWidth } = styled(part);
        const path = part.tagName === 'path' ? part.getAttribute('d') : part.tagName === 'polyline' ? `M${part.getAttribute('points').trim().split(/\s+/).map((point) => point.replace(',', ' ')).join('L')}` : round(value('cx'), value('cy'), value('r'));
        found.push({ kind: 'path', path, x: x - view.x * scale, y: y - view.y * scale, scale, color: fill === 'none' ? '' : fill, line: stroke === 'none' ? '' : stroke, width: parseFloat(strokeWidth) });
      }
    };
    const words = (node) => {
      const style = styled(node.parentElement), size = parseFloat(style.fontSize), range = document.createRange(), lines = [];
      for (const { 0: word, index } of node.data.matchAll(/[^\s]+/g)) {
        // A long word or one with a hyphen can go on in the next line, and then it has a box in each
        let start = index, last = null;
        for (let at = index; at <= index + word.length; at += 1) {
          let rect = null;
          if (at < index + word.length) { range.setStart(node, at); range.setEnd(node, at + 1); rect = [...range.getClientRects()].at(-1); } // Safari gives the first letter of a line a box in the line before too
          if (last && (!rect || rect.top - last > size / 2)) {
            range.setStart(node, start); range.setEnd(node, at);
            const spot = place([...range.getClientRects()].filter((one) => one.width).at(-1) || range.getBoundingClientRect()), line = lines.at(-1), piece = node.data.slice(start, at);
            if (line && Math.abs(line.top - spot.y) < size / 2) { line.text += start === index ? ` ${piece}` : piece; line.w = spot.x + spot.w - line.x; }
            else lines.push({ kind: 'text', text: piece, x: spot.x, top: spot.y, w: spot.w, h: spot.h });
            start = at;
          }
          if (rect) last = rect.top;
        }
      }
      const weight = WEIGHTS.reduce((best, one) => (Math.abs(one - style.fontWeight) < Math.abs(best - style.fontWeight) ? one : best));
      // Inter's letters stand 0.969 of their size below the top of the line's box, and 0.241 is left under them
      for (const line of lines) found.push({ ...line, y: line.top + (line.h * 0.96875) / 1.21, size, weight, color: style.color });
    };
    const visit = (element) => {
      const style = styled(element), { x, y, w, h } = place(element.getBoundingClientRect());
      if (style.display === 'none') return;
      if (!clear(style.backgroundColor)) box(x, y, w, h, style.backgroundColor, parseFloat(style.borderTopLeftRadius) || 0);
      const edge = (side) => (style[`border${side}Style`] === 'solid' ? parseFloat(style[`border${side}Width`]) : 0);
      box(x, y, w, edge('Top'), style.borderTopColor);
      box(x, y + h - edge('Bottom'), w, edge('Bottom'), style.borderBottomColor);
      box(x, y, edge('Left'), h, style.borderLeftColor);
      if (element.dataset.link) found.push({ kind: 'link', x, y, w, h, to: element.dataset.link });
      if (element.tagName === 'svg') return;
      for (const child of element.childNodes) {
        if (child.nodeType === Node.TEXT_NODE) words(child);
        else if (child.tagName === 'svg') drawing(child);
        else if (child.nodeType === Node.ELEMENT_NODE) visit(child);
      }
    };
    for (const child of sheet.children) visit(child);
    return found;
  };

  const round = (x, y, r) => { // a circle as four curves of the kind that both a PDF and the browser know
    const k = r * 0.5523;
    return `M${x + r} ${y}C${x + r} ${y + k} ${x + k} ${y + r} ${x} ${y + r}C${x - k} ${y + r} ${x - r} ${y + k} ${x - r} ${y}C${x - r} ${y - k} ${x - k} ${y - r} ${x} ${y - r}C${x + k} ${y - r} ${x + r} ${y - k} ${x + r} ${y}Z`;
  };

  // The sheet on one page. A company with much to say gets a wider and taller sheet, which is then drawn smaller
  const laidOut = async (button) => {
    await Promise.all(WEIGHTS.map((weight) => document.fonts.load(`${weight} 16px Inter`)));
    const sheet = written(button, false);
    sheet.classList.add('rp-away');
    sheet.setAttribute('aria-hidden', 'true');
    document.body.append(sheet);
    try {
      let grown = 1;
      for (; grown < 1.6; grown += 0.03) {
        sheet.style.width = `${WIDE * grown}px`;
        sheet.style.minHeight = `${TALL * grown}px`;
        if (sheet.getBoundingClientRect().height <= TALL * grown + 0.5) break;
      }
      const { height } = sheet.getBoundingClientRect();
      return { parts: read(sheet), scale: Math.min(1 / grown, TALL / height) };
    } finally { sheet.remove(); }
  };

  // ---------------------------------------------------------------- the picture

  const picture = ({ parts, scale }) => {
    const canvas = document.createElement('canvas'), pen = canvas.getContext('2d');
    canvas.width = WIDE * 2; canvas.height = TALL * 2;
    pen.fillStyle = '#ffffff'; pen.fillRect(0, 0, canvas.width, canvas.height);
    pen.scale(2 * scale, 2 * scale);
    for (const part of parts) {
      pen.fillStyle = part.color;
      if (part.kind === 'box') { pen.beginPath(); if (part.round) pen.roundRect(part.x, part.y, part.w, part.h, part.round); else pen.rect(part.x, part.y, part.w, part.h); pen.fill(); }
      if (part.kind === 'text') { pen.font = `${part.weight} ${part.size}px Inter, sans-serif`; pen.fillText(part.text, part.x, part.y, part.w + 1); }
      if (part.kind === 'path') {
        pen.save(); pen.translate(part.x, part.y); pen.scale(part.scale, part.scale);
        const path = new Path2D(part.path);
        if (part.color) pen.fill(path);
        if (part.line) { pen.strokeStyle = part.line; pen.lineWidth = part.width; pen.lineJoin = 'round'; pen.stroke(path); }
        pen.restore();
      }
    }
    return new Promise((done, failed) => canvas.toBlob((blob) => (blob ? done(blob) : failed(new Error('No picture'))), 'image/png'));
  };

  // ---------------------------------------------------------------- the PDF

  const short = (number) => String(Math.round(number * 1000) / 1000);
  const colored = (color) => color.match(/[\d.]+/g).slice(0, 3).map((part) => short(part / 255)).join(' '); // from rgb(1, 2, 3), as a browser gives it
  // The numbers of cp1252, the letters a simple font of a PDF can have. Others lose their accent or are left out
  const HIGH = '€\u0081‚ƒ„…†‡ˆ‰Š‹Œ\u008dŽ\u008f\u0090‘’“”•–—˜™š›œ\u009džŸ';
  const code = (letter) => { const at = letter.charCodeAt(0); return (at >= 32 && at < 127) || (at >= 160 && at < 256) ? at : HIGH.includes(letter) ? 128 + HIGH.indexOf(letter) : letter === '−' ? 150 : letter === '₹' ? 164 : 0; }; // 164 is ¤, whose place the rupee sign takes in inter.json
  const codes = (text) => [...text].flatMap((letter) => (code(letter) ? [code(letter)] : [...letter.normalize('NFD')].map(code).filter(Boolean)));
  const quoted = (numbers) => `(${numbers.map((one) => (one === 40 || one === 41 || one === 92 ? `\\${String.fromCharCode(one)}` : one < 127 ? String.fromCharCode(one) : `\\${one.toString(8)}`)).join('')})`;

  const steps = (path) => { // a path of M, L, H, V, Q, C and Z as a PDF writes it
    let out = '', x = 0, y = 0, startX = 0, startY = 0;
    for (const [, kind, rest] of path.matchAll(/([MLHVQCZ])([^MLHVQCZ]*)/g)) {
      const n = (rest.match(/-?\d*\.?\d+/g) || []).map(Number), size = { M: 2, L: 2, H: 1, V: 1, Q: 4, C: 6, Z: 0 }[kind];
      if (kind === 'Z') { out += 'h '; [x, y] = [startX, startY]; }
      for (let at = 0; size && at < n.length; at += size) {
        const p = n.slice(at, at + size), end = kind === 'H' ? [p[0], y] : kind === 'V' ? [x, p[0]] : p.slice(-2);
        if (kind === 'M' && !at) { out += `${end.map(short).join(' ')} m `; [startX, startY] = end; }
        else if (kind === 'C') out += `${p.map(short).join(' ')} c `;
        else if (kind === 'Q') out += `${[x + (2 / 3) * (p[0] - x), y + (2 / 3) * (p[1] - y), end[0] + (2 / 3) * (p[0] - end[0]), end[1] + (2 / 3) * (p[1] - end[1]), ...end].map(short).join(' ')} c `;
        else out += `${end.map(short).join(' ')} l `;
        [x, y] = end;
      }
    }
    return out;
  };
  const rounded = ({ x, y, w, h, round: r }) => {
    const k = r * 0.4477;
    return `M${x + r} ${y}L${x + w - r} ${y}C${x + w - k} ${y} ${x + w} ${y + k} ${x + w} ${y + r}L${x + w} ${y + h - r}C${x + w} ${y + h - k} ${x + w - k} ${y + h} ${x + w - r} ${y + h}L${x + r} ${y + h}C${x + k} ${y + h} ${x} ${y + h - k} ${x} ${y + h - r}L${x} ${y + r}C${x} ${y + k} ${x + k} ${y} ${x + r} ${y}Z`;
  };

  const bytes = (text) => Uint8Array.from(text, (letter) => letter.charCodeAt(0));
  const packed = async (data) => { // smaller where the browser can do it
    if (!window.CompressionStream) return [data, ''];
    try { return [new Uint8Array(await new Response(new Blob([data]).stream().pipeThrough(new CompressionStream('deflate'))).arrayBuffer()), ' /Filter /FlateDecode']; } catch { return [data, '']; }
  };

  const pdf = async ({ parts, scale }, title, fonts) => {
    const unit = (LETTER[0] / WIDE) * scale;
    let page = `q ${short(unit)} 0 0 ${short(-unit)} 0 ${LETTER[1]} cm\n`;
    const links = [];
    for (const part of parts) {
      if (part.kind === 'link') links.push(part);
      if (part.kind === 'box') page += `${colored(part.color)} rg ${part.round ? steps(rounded(part)) : `${[part.x, part.y, part.w, part.h].map(short).join(' ')} re `}f\n`;
      if (part.kind === 'path') page += `q ${short(part.scale)} 0 0 ${short(part.scale)} ${short(part.x)} ${short(part.y)} cm ${part.color ? `${colored(part.color)} rg ${steps(part.path)}f ` : ''}${part.line ? `${colored(part.line)} RG ${part.width} w 1 j ${steps(part.path)}S ` : ''}Q\n`;
      if (part.kind === 'text') {
        const said = codes(part.text), own = said.reduce((sum, one) => sum + fonts[part.weight].widths[one - 32], 0) * part.size / 1000;
        const apart = said.length > 1 ? (part.w - own) / (said.length - 1) : 0; // the browser moves some pairs of letters closer, and this keeps the line as long as it was
        if (said.length) page += `BT ${colored(part.color)} rg /F${part.weight} ${short(part.size)} Tf ${short(Math.abs(apart) < part.size / 10 ? apart : 0)} Tc 1 0 0 -1 ${short(part.x)} ${short(part.y)} Tm ${quoted(said)} Tj ET\n`;
      }
    }
    page += 'Q';

    const chunks = [bytes('%PDF-1.4\n%\xe2\xe3\xcf\xd3\n')], starts = [];
    let size = chunks[0].length;
    const put = (...some) => { for (const one of some) { const data = typeof one === 'string' ? bytes(one) : one; chunks.push(data); size += data.length; } };
    const object = (number, ...inside) => { starts[number] = size; put(`${number} 0 obj\n`, ...inside, '\nendobj\n'); };
    const stream = async (number, data, more = '') => { const [small, how] = await packed(data); object(number, `<< /Length ${small.length}${how}${more} >>\nstream\n`, small, '\nendstream'); };
    const FIRST = 7; // of the fonts, three objects each
    const at = (index) => FIRST + index * 3;
    const last = at(WEIGHTS.length), notes = links.map((_, index) => `${last + index} 0 R`).join(' ');
    object(1, '<< /Type /Catalog /Pages 2 0 R /Lang (en-US) /ViewerPreferences << /DisplayDocTitle true >> >>');
    object(2, '<< /Type /Pages /Kids [3 0 R] /Count 1 >>');
    object(3, `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${LETTER.join(' ')}] /Contents 4 0 R /Resources << /Font << ${WEIGHTS.map((weight, index) => `/F${weight} ${at(index)} 0 R`).join(' ')} >> >> /Annots [${notes}] >>`);
    await stream(4, bytes(page));
    object(5, `<< /Title ${quoted(codes(title))} /Creator (BullArrow) /Producer (BullArrow) >>`);
    const hex = (number, long) => number.toString(16).padStart(long, '0'); // what each number means, for a reader that searches or copies the text
    const meant = [...Array(224).keys()].map((index) => index + 32).filter((one) => one !== 127).map((one) => `<${hex(one, 2)}> <${hex(one === 164 ? 0x20b9 : one >= 128 && one < 160 ? HIGH.charCodeAt(one - 128) : one, 4)}>`);
    const lists = [0, 100, 200].map((from) => meant.slice(from, from + 100)).map((some) => `${some.length} beginbfchar\n${some.join('\n')}\nendbfchar`).join('\n');
    await stream(6, bytes(`/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n/CMapName /BullArrow def\n/CMapType 2 def\n1 begincodespacerange\n<00> <ff>\nendcodespacerange\n${lists}\nendcmap\nCMapName currentdict /CMap defineresource pop\nend\nend`));
    for (const [index, weight] of WEIGHTS.entries()) {
      const font = fonts[weight], file = bytes(atob(font.file)), name = `BLARRW+Inter-${weight}`;
      object(at(index), `<< /Type /Font /Subtype /TrueType /BaseFont /${name} /FirstChar 32 /LastChar 255 /Widths [${font.widths.join(' ')}] /Encoding /WinAnsiEncoding /ToUnicode 6 0 R /FontDescriptor ${at(index) + 1} 0 R >>`);
      object(at(index) + 1, `<< /Type /FontDescriptor /FontName /${name} /Flags 32 /FontBBox [${font.box.join(' ')}] /ItalicAngle 0 /Ascent ${font.up} /Descent ${font.down} /CapHeight 727 /StemV ${weight / 5} /FontFile2 ${at(index) + 2} 0 R >>`);
      await stream(at(index) + 2, file, ` /Length1 ${file.length}`);
    }
    for (const [index, { x, y, w, h, to }] of links.entries()) object(last + index, `<< /Type /Annot /Subtype /Link /Border [0 0 0] /Rect [${[x * unit, LETTER[1] - (y + h) * unit, (x + w) * unit, LETTER[1] - y * unit].map(short).join(' ')}] /A << /S /URI /URI (${to}) >> >>`);
    const table = size, count = starts.length;
    put(`xref\n0 ${count}\n0000000000 65535 f \n${starts.slice(1).map((start) => `${String(start).padStart(10, '0')} 00000 n \n`).join('')}trailer\n<< /Size ${count} /Root 1 0 R /Info 5 0 R >>\nstartxref\n${table}\n%%EOF\n`);
    return new Blob(chunks, { type: 'application/pdf' });
  };

  // ---------------------------------------------------------------- reading and sharing it

  const say = (button, text) => { const usual = button.dataset.usual ??= button.textContent; button.textContent = text; setTimeout(() => { button.textContent = usual; }, 2000); };
  const download = (blob, name) => {
    const link = Object.assign(document.createElement('a'), { href: URL.createObjectURL(blob), download: name });
    document.body.append(link); link.click(); link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 60e3);
  };
  const touch = () => matchMedia('(pointer: coarse)').matches; // a computer's own share window rarely has the places people send to

  let fonts = null;
  const loadFonts = () => fonts ??= fetch(FONTS).then((answer) => { if (!answer.ok) throw new Error(`Fonts: ${answer.status}`); return answer.json(); }).catch((error) => { fonts = null; throw error; });

  const open = (button, asked = false) => {
    document.querySelector('.rp-box')?.remove();
    if (!document.querySelector('#rp-look')) document.head.append(Object.assign(document.createElement('style'), { id: 'rp-look', textContent: CSS }));
    const about = { report: button.dataset.report, title: button.dataset.title, file: button.dataset.file, page: button.dataset.page };
    const box = document.createElement('dialog'), top = document.createElement('header'), place = document.createElement('div'), heading = document.createElement('h2');
    const press = (text, act, main) => { const one = Object.assign(document.createElement('button'), { type: 'button', textContent: text, className: main ? 'main' : '' }); one.addEventListener('click', () => act(one)); return one; };
    box.className = 'rp-box'; box.setAttribute('aria-label', about.title); box.tabIndex = -1; box.autofocus = true;
    place.className = 'rp-scroll'; place.tabIndex = 0;

    // Made while the visitor reads, as a phone only opens its share window right after a tap
    let ready = null, shown = '';
    const make = () => ready ??= (async () => {
      const sheet = await laidOut(about), [image, letters] = await Promise.all([picture(sheet), loadFonts()]);
      return { png: new File([image], `${about.file}.png`, { type: 'image/png' }), pdf: new File([await pdf(sheet, about.title, letters)], `${about.file}.pdf`, { type: 'application/pdf' }) };
    })().catch((error) => { ready = null; throw error; });

    const wide = matchMedia(`(min-width: ${NARROW}px)`);
    const showSheet = () => { heading.textContent = 'One-Page Report'; back.hidden = true; toShare.hidden = false; place.replaceChildren(written(about, !wide.matches)); place.scrollTop = 0; };
    const send = (kind) => async (one) => {
      one.disabled = true;
      try {
        const file = (await make())[kind];
        if (touch() && navigator.canShare?.({ files: [file] })) await navigator.share({ files: [file] });
        else download(file, file.name);
      } catch (error) {
        if (error.name !== 'AbortError') { console.error(error); say(one, 'That Didn’t Work'); }
      } finally { one.disabled = false; }
    };
    const showShare = async () => {
      const list = document.createElement('div'), image = document.createElement('img'), note = document.createElement('p');
      const verb = touch() ? 'Send' : 'Download';
      list.className = 'rp-share'; image.alt = about.title;
      note.textContent = about.page ? 'The PDF and the picture keep today’s figures. The link always opens the newest ones.' : 'The PDF and the picture are made on your device. They show percentages and none of your amounts, and nothing is sent to us.';
      list.append(image, press(`${verb} ${touch() ? 'as PDF' : 'PDF'}`, send('pdf'), true), press(`${verb} ${touch() ? 'as Picture' : 'Picture'}`, send('png')));
      if (about.page) list.append(press('Copy Link', (one) => navigator.clipboard.writeText(about.page).then(() => say(one, 'Copied'), () => say(one, 'Your Browser Refused'))));
      list.append(note);
      heading.textContent = 'Share This Report'; back.hidden = false; toShare.hidden = true;
      place.replaceChildren(list); place.scrollTop = 0;
      try { shown ||= URL.createObjectURL((await make()).png); image.src = shown; } catch (error) { console.error(error); image.remove(); note.textContent = 'The report couldn’t be made. Check your connection and try again.'; }
    };
    const back = press('Back', showSheet), toShare = press('Share', showShare, true);
    top.append(heading, back, toShare, press('Close', () => box.close()));
    box.append(top, place);
    const turned = () => { if (!toShare.hidden) showSheet(); };
    const left = () => { if (location.hash !== AT) box.close(); };
    wide.addEventListener('change', turned);
    box.addEventListener('click', ({ target }) => { if (target === box) box.close(); });
    box.addEventListener('close', () => {
      wide.removeEventListener('change', turned); removeEventListener('popstate', left);
      if (shown) URL.revokeObjectURL(shown);
      box.remove();
      if (location.hash === AT) { if (asked) history.replaceState(history.state, '', location.pathname + location.search); else history.back(); }
    });
    document.body.append(box);
    showSheet();
    // The report is a step of its own, so that a phone's Back closes it. Whoever came by its link has no step before it
    if (!asked) history.pushState(history.state, '', AT);
    addEventListener('popstate', left);
    box.showModal();
    make().catch((error) => console.error(error));
  };

  // The Streamlit site runs this again when the page is drawn anew, so whatever an earlier run left has to go
  window.offherdReport?.stop();
  const click = ({ target }) => { const button = target.closest?.('[data-report]'); if (button) open(button); };
  document.addEventListener('click', click);
  let tries = 0;
  const asked = location.hash === AT && !window.offherdReport && !document.querySelector('.rp-box') ? setInterval(() => {
    const button = document.querySelector('[data-report]');
    if (button || (tries += 1) > 40) clearInterval(asked);
    if (button && location.hash === AT) open(button, true);
  }, 250) : null;
  window.offherdReport = { stop: () => { document.removeEventListener('click', click); clearInterval(asked); } };
})();
