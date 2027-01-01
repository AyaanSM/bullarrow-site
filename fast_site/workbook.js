// Makes the Excel workbook of a company's whole past in the browser, for history.js. Google Sheets opens the same file.
//
// company is what company_files.py makes. Amounts are in millions. Growth, margins and the like are formulas that point at the statements, so
// that somebody can follow them and change them. Their results are saved beside them, for programs that show a file without working it out.

const XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n';
const MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main", LINKS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships", PARTS = "http://schemas.openxmlformats.org/package/2006/relationships";
const DRAWN = "http://schemas.openxmlformats.org/drawingml/2006/";
export const SHEETS = { income: "Income Statement", balance: "Balance Sheet", cash: "Cash Flow" };
export const reportLink = (report) => { const [cik, number] = report.split("/"); return `https://www.sec.gov/Archives/edgar/data/${cik}/${number.replaceAll("-", "")}/${number}-index.htm`; };

const safe = (text) => String(text).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ufffe\uffff]/g, "").replace(/[&<>"]/g, (sign) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[sign]);
export function column(at) { let name = ""; for (let left = at + 1; left; left = Math.floor((left - 1) / 26)) name = String.fromCharCode(65 + (left - 1) % 26) + name; return name; }
const dayNumber = (day) => Math.round(Date.parse(`${day}T00:00:00Z`) / 864e5) + 25569;

// ---------------------------------------------------------------- the file format

/** Fonts, fills and formats of cells, each combination once. */
class Styles {
    constructor() { this.known = new Map([["{}", 0]]); this.list = [{}]; }
    of(style = {}) {
        const key = JSON.stringify(style);
        if (!this.known.has(key)) { this.known.set(key, this.list.length); this.list.push(style); }
        return this.known.get(key);
    }
    xml() {
        const fonts = [], fills = ['<fill><patternFill patternType="none"/></fill>', '<fill><patternFill patternType="gray125"/></fill>'], borders = ["<border><left/><right/><top/><bottom/><diagonal/></border>"], formats = [];
        const place = (list, one) => { const at = list.indexOf(one); return at < 0 ? list.push(one) - 1 : at; };
        const cells = this.list.map(({ bold, italic, size = 10, color = "111111", under, fill, format, right, wrap, top, indent }) => {
            const font = place(fonts, `<font>${bold ? "<b/>" : ""}${italic ? "<i/>" : ""}${under ? "<u/>" : ""}<sz val="${size}"/><color rgb="FF${color}"/><name val="Arial"/><family val="2"/></font>`);
            const back = fill ? place(fills, `<fill><patternFill patternType="solid"><fgColor rgb="FF${fill}"/><bgColor indexed="64"/></patternFill></fill>`) : 0;
            const edge = top ? place(borders, '<border><left/><right/><top style="thin"><color rgb="FFB3B3B3"/></top><bottom/><diagonal/></border>') : 0;
            const number = format ? 164 + place(formats, format) : 0;
            const align = right || wrap || indent ? `<alignment${right ? ' horizontal="right"' : ""}${indent ? ` horizontal="left" indent="${indent}"` : ""}${wrap ? ' vertical="top" wrapText="1"' : ""}/>` : "";
            return `<xf numFmtId="${number}" fontId="${font}" fillId="${back}" borderId="${edge}" xfId="0" applyFont="1"${fill ? ' applyFill="1"' : ""}${edge ? ' applyBorder="1"' : ""}${number ? ' applyNumberFormat="1"' : ""}${align ? ` applyAlignment="1">${align}</xf>` : "/>"}`;
        });
        const group = (name, list) => `<${name} count="${list.length}">${list.join("")}</${name}>`;
        return `${XML}<styleSheet xmlns="${MAIN}">${formats.length ? group("numFmts", formats.map((one, at) => `<numFmt numFmtId="${164 + at}" formatCode="${safe(one)}"/>`)) : ""}${group("fonts", fonts)}${group("fills", fills)}${group("borders", borders)}<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>${group("cellXfs", cells)}<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>`;
    }
}

class Sheet {
    constructor(name, styles, { widths, freeze }) { Object.assign(this, { name, styles, widths, freeze, rows: [], links: [], charts: [], filter: null }); }
    get next() { return this.rows.length + 1; } // the number of the row that comes next, as Excel counts
    /** Cells are texts, numbers, null, or {v, f, style, link}: a value, the formula that makes it, how it looks, and where a press on it leads. */
    row(cells = [], style, height) {
        const at = this.next;
        const made = cells.map((cell, n) => {
            const one = cell !== null && typeof cell === "object" ? cell : { v: cell }, look = this.styles.of({ ...style, ...one.style }), place = `${column(n)}${at}`, v = one.v;
            if (one.link) this.links.push([place, one.link]);
            const start = `<c r="${place}" s="${look}"`, formula = one.f ? `<f>${safe(one.f)}</f>` : "";
            if (typeof v === "number" && Number.isFinite(v)) return `${start}>${formula}<v>${v}</v></c>`;
            if (formula) return `${start} t="str">${formula}<v></v></c>`;
            if (v === null || v === undefined || v === "") return look ? `${start}/>` : "";
            return `${start} t="inlineStr"><is><t xml:space="preserve">${safe(v)}</t></is></c>`;
        });
        this.rows.push(`<row r="${at}"${height ? ` ht="${height}" customHeight="1"` : ""}>${made.join("")}</row>`);
        return at;
    }
    xml(first) {
        const [columns, rows] = this.freeze ?? [0, 0], corner = `${column(columns)}${rows + 1}`;
        const pane = this.freeze ? `<pane${columns ? ` xSplit="${columns}"` : ""}${rows ? ` ySplit="${rows}"` : ""} topLeftCell="${corner}" activePane="${columns && rows ? "bottomRight" : rows ? "bottomLeft" : "topRight"}" state="frozen"/>` : "";
        return `${XML}<worksheet xmlns="${MAIN}" xmlns:r="${LINKS}"><sheetPr><pageSetUpPr fitToPage="1"/></sheetPr><sheetViews><sheetView showGridLines="0"${first ? ' tabSelected="1"' : ""} workbookViewId="0">${pane}</sheetView></sheetViews><sheetFormatPr defaultRowHeight="15"/><cols>${this.widths.map(([from, to, width]) => `<col min="${from}" max="${to}" width="${width}" customWidth="1"/>`).join("")}</cols><sheetData>${this.rows.join("")}</sheetData>${this.filter ? `<autoFilter ref="${this.filter}"/>` : ""}${this.links.length ? `<hyperlinks>${this.links.map(([place, to], n) => `<hyperlink ref="${place}" ${to[0] === "#" ? `location="${safe(to.slice(1))}"` : `r:id="rId${n + 1}"`}/>`).join("")}</hyperlinks>` : ""}<pageMargins left="0.5" right="0.5" top="0.6" bottom="0.6" header="0.3" footer="0.3"/><pageSetup orientation="landscape" fitToHeight="0"/>${this.charts.length ? '<drawing r:id="drawing"/>' : ""}</worksheet>`;
    }
}

const COLORS = ["444444", "A6A6A6", "1D4ED8", "B45309"];
/** A chart. series is [{name, cells, values}], heads what stands under them. */
function chartXml({ kind, title, format, heads, headCells, series }) {
    const words = (text, size, bold) => `<c:tx><c:rich><a:bodyPr/><a:p><a:pPr><a:defRPr sz="${size}" b="${bold}"/></a:pPr><a:r><a:rPr lang="en-US" sz="${size}" b="${bold}"/><a:t>${safe(text)}</a:t></a:r></a:p></c:rich></c:tx>`;
    const line = (color) => `<a:ln w="28575"><a:solidFill><a:srgbClr val="${color}"/></a:solidFill></a:ln>`;
    const one = ({ name, cells, values }, n) => `<c:ser><c:idx val="${n}"/><c:order val="${n}"/><c:tx><c:v>${safe(name)}</c:v></c:tx><c:spPr>${kind === "bar" ? `<a:solidFill><a:srgbClr val="${COLORS[n]}"/></a:solidFill>` : line(COLORS[n])}</c:spPr>${kind === "bar" ? '<c:invertIfNegative val="0"/>' : '<c:marker><c:symbol val="none"/></c:marker>'}<c:cat><c:strRef><c:f>${safe(headCells)}</c:f><c:strCache><c:ptCount val="${heads.length}"/>${heads.map((head, at) => `<c:pt idx="${at}"><c:v>${safe(head)}</c:v></c:pt>`).join("")}</c:strCache></c:strRef></c:cat><c:val><c:numRef><c:f>${safe(cells)}</c:f><c:numCache><c:formatCode>${safe(format)}</c:formatCode><c:ptCount val="${values.length}"/>${values.map((value, at) => (Number.isFinite(value) ? `<c:pt idx="${at}"><c:v>${value}</c:v></c:pt>` : "")).join("")}</c:numCache></c:numRef></c:val>${kind === "bar" ? "" : '<c:smooth val="0"/>'}</c:ser>`;
    const text = '<c:txPr><a:bodyPr/><a:p><a:pPr><a:defRPr sz="900"/></a:pPr><a:endParaRPr lang="en-US"/></a:p></c:txPr>', plot = series.map(one).join("");
    const axis = '<c:axId val="111"/><c:axId val="222"/>';
    return `${XML}<c:chartSpace xmlns:c="${DRAWN}chart" xmlns:a="${DRAWN}main" xmlns:r="${LINKS}"><c:roundedCorners val="0"/><c:chart><c:title>${words(title, 1200, 1)}<c:overlay val="0"/></c:title><c:autoTitleDeleted val="0"/><c:plotArea><c:layout/>${kind === "bar" ? `<c:barChart><c:barDir val="col"/><c:grouping val="clustered"/><c:varyColors val="0"/>${plot}<c:gapWidth val="60"/>${axis}</c:barChart>` : `<c:lineChart><c:grouping val="standard"/><c:varyColors val="0"/>${plot}<c:marker val="1"/>${axis}</c:lineChart>`}<c:catAx><c:axId val="111"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:delete val="0"/><c:axPos val="b"/><c:numFmt formatCode="General" sourceLinked="0"/><c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="low"/>${text}<c:crossAx val="222"/><c:crosses val="autoZero"/></c:catAx><c:valAx><c:axId val="222"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:delete val="0"/><c:axPos val="l"/><c:majorGridlines><c:spPr><a:ln w="6350"><a:solidFill><a:srgbClr val="DEDEDE"/></a:solidFill></a:ln></c:spPr></c:majorGridlines><c:numFmt formatCode="${safe(format)}" sourceLinked="0"/><c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/>${text}<c:crossAx val="111"/><c:crosses val="autoZero"/></c:valAx></c:plotArea><c:legend><c:legendPos val="b"/><c:overlay val="0"/>${text}</c:legend><c:plotVisOnly val="1"/><c:dispBlanksAs val="gap"/></c:chart></c:chartSpace>`;
}

const CRC = Uint32Array.from({ length: 256 }, (_, n) => { let c = n; for (let k = 0; k < 8; k += 1) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; });
const checkOf = (bytes) => { let c = 0xffffffff; for (const one of bytes) c = CRC[(c ^ one) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };

/** {name: text} as a zip file. */
async function zipped(files) {
    const parts = [], list = [];
    let at = 0;
    for (const [name, text] of Object.entries(files)) {
        const title = new TextEncoder().encode(name), plain = new TextEncoder().encode(text);
        const small = new Uint8Array(await new Response(new Blob([plain]).stream().pipeThrough(new CompressionStream("deflate-raw"))).arrayBuffer());
        const about = [20, 0x0800, 8, 0, 0x21, checkOf(plain), small.length, plain.length, title.length, 0]; // January 1, 1980: the same figures give the same file
        const write = (view, from) => { let to = from; about.forEach((value, n) => { if (n > 4 && n < 8) { view.setUint32(to, value, true); to += 4; } else { view.setUint16(to, value, true); to += 2; } }); };
        const head = new DataView(new ArrayBuffer(30)), entry = new DataView(new ArrayBuffer(46));
        head.setUint32(0, 0x04034b50, true); write(head, 4);
        entry.setUint32(0, 0x02014b50, true); entry.setUint16(4, 20, true); write(entry, 6); entry.setUint32(42, at, true);
        parts.push(head, title, small); list.push(entry, title);
        at += 30 + title.length + small.length;
    }
    const size = list.reduce((total, one) => total + one.byteLength, 0), end = new DataView(new ArrayBuffer(22)), count = list.length / 2;
    end.setUint32(0, 0x06054b50, true); end.setUint16(8, count, true); end.setUint16(10, count, true); end.setUint32(12, size, true); end.setUint32(16, at, true);
    return new Blob([...parts, ...list, end], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" });
}

async function saved(title, sheets, styles) {
    const files = {}, types = [], kind = "application/vnd.openxmlformats-officedocument", rels = (list) => `${XML}<Relationships xmlns="${PARTS}">${list.map(([id, type, target, outside]) => `<Relationship Id="${id}" Type="${LINKS}/${type}" Target="${safe(target)}"${outside ? ' TargetMode="External"' : ""}/>`).join("")}</Relationships>`;
    let charts = 0;
    files["[Content_Types].xml"] = ""; // the first in the file, as some programs expect
    files["_rels/.rels"] = rels([["rId1", "officeDocument", "xl/workbook.xml"]]);
    files["xl/workbook.xml"] = `${XML}<workbook xmlns="${MAIN}" xmlns:r="${LINKS}"><bookViews><workbookView activeTab="0"/></bookViews><sheets>${sheets.map((one, n) => `<sheet name="${safe(one.name)}" sheetId="${n + 1}" r:id="rId${n + 1}"/>`).join("")}</sheets>${sheets.some((one) => one.filter) ? `<definedNames>${sheets.map((one, n) => (one.filter ? `<definedName name="_xlnm._FilterDatabase" localSheetId="${n}" hidden="1">'${one.name}'!${one.filter.replace(/([A-Z]+)(\d+)/g, "$$$1$$$2")}</definedName>` : "")).join("")}</definedNames>` : ""}<calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>`;
    files["xl/_rels/workbook.xml.rels"] = rels([...sheets.map((_, n) => [`rId${n + 1}`, "worksheet", `worksheets/sheet${n + 1}.xml`]), ["styles", "styles", "styles.xml"]]);
    sheets.forEach((one, n) => {
        files[`xl/worksheets/sheet${n + 1}.xml`] = one.xml(n === 0);
        types.push([`xl/worksheets/sheet${n + 1}.xml`, "spreadsheetml.worksheet"]);
        const links = one.links.map(([, to], at) => [`rId${at + 1}`, "hyperlink", to, true]).filter(([, , to]) => to[0] !== "#"); // that is a place in this file
        if (one.charts.length) {
            const ids = one.charts.map((chart) => { charts += 1; files[`xl/charts/chart${charts}.xml`] = chartXml(chart); types.push([`xl/charts/chart${charts}.xml`, "drawingml.chart"]); return charts; });
            files[`xl/drawings/drawing${n + 1}.xml`] = `${XML}<xdr:wsDr xmlns:xdr="${DRAWN}spreadsheetDrawing" xmlns:a="${DRAWN}main">${one.charts.map(({ from, to }, at) => `<xdr:twoCellAnchor><xdr:from><xdr:col>${from[0]}</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>${from[1]}</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:from><xdr:to><xdr:col>${to[0]}</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>${to[1]}</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:to><xdr:graphicFrame macro=""><xdr:nvGraphicFramePr><xdr:cNvPr id="${at + 2}" name="Chart ${at + 1}" descr="${safe(one.charts[at].title)}"/><xdr:cNvGraphicFramePr/></xdr:nvGraphicFramePr><xdr:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/></xdr:xfrm><a:graphic><a:graphicData uri="${DRAWN}chart"><c:chart xmlns:c="${DRAWN}chart" xmlns:r="${LINKS}" r:id="rId${at + 1}"/></a:graphicData></a:graphic></xdr:graphicFrame><xdr:clientData/></xdr:twoCellAnchor>`).join("")}</xdr:wsDr>`;
            files[`xl/drawings/_rels/drawing${n + 1}.xml.rels`] = rels(ids.map((id, at) => [`rId${at + 1}`, "chart", `../charts/chart${id}.xml`]));
            types.push([`xl/drawings/drawing${n + 1}.xml`, "drawing"]);
            links.push(["drawing", "drawing", `../drawings/drawing${n + 1}.xml`]);
        }
        if (links.length) files[`xl/worksheets/_rels/sheet${n + 1}.xml.rels`] = rels(links);
    });
    files["xl/styles.xml"] = styles.xml();
    files["[Content_Types].xml"] = `${XML}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="${kind}.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="${kind}.spreadsheetml.styles+xml"/>${types.map(([name, type]) => `<Override PartName="/${name}" ContentType="${kind}.${type}+xml"/>`).join("")}</Types>`;
    return zipped(files);
}

// ---------------------------------------------------------------- what is in it

const MONEY = "#,##0;(#,##0);0", EXACT = "#,##0.0;(#,##0.0);0", EACH = "0.00;(0.00)", COUNT = "#,##0.0", PERCENT = "0.0%;(0.0%)", TIMES = "0.00";
const GREY = "666666", CHANGED = "FFE9AE", BLUE = "0000FF";
const formatOf = (line, small) => ({ each: EACH, count: COUNT })[line.u] ?? (small ? EXACT : MONEY);
export const inMillions = (line, value) => (value === null ? null : line.u === "each" ? value : Number((value / 1e6).toFixed(6)));
export const firstOf = (line, at) => (line.o && Object.hasOwn(line.o, at) ? line.o[at] : line.v[at]);

/** Takes the first figure away from the periods whose own report can't be read, mostly those before 2010: what stands there comes from a later report. */
export function withoutUnread(table) {
    const unread = table ? table.filed.flatMap((day, at) => (day || (table.last && at === table.heads.length - 1) ? [] : [at])) : [];
    if (unread.length) for (const [, lines] of Object.values(table.s).flat()) for (const line of lines) line.o = { ...line.o, ...Object.fromEntries(unread.map((at) => [at, null])) };
    return table;
}

/** Whether a later report took a tenth or more out of the sales of a period. Net income and cash of that period still have the business that is gone, so
    as a part of these sales they would be of two different companies. */
export const isCut = (line, at, value = line.v[at]) => { const first = firstOf(line, at); return first > 0 && value !== null && first - value > .1 * first; };

/** Whether a later report took businesses that were sold out of the sales of one period and not out of the one before it, so that the two can't be compared.
    A report corrects the two years before its own, all in the same way. changes: a company's list, for years only. day: what was known then. */
export function isApart(line, now, then, changes = null, day = "") {
    const cut = (at) => isCut(line, at);
    if (now < 0 || then < 0 || !cut(now)) return false;
    if (!changes) return !cut(then);
    const by = (at) => changes.find(([name, place, , , when]) => name === line.l && place === at && (!day || (when && when <= day)))?.[5], mine = by(now);
    return mine ? by(then) !== mine : !day && !cut(then);
}
/** What stands above each column. The last can be the twelve months up to the newest quarter, and a balance sheet is always of one day. */
export const headsOf = (table, sheet) => table.heads.map((head, at) => (table.last && at === table.heads.length - 1 && sheet !== "balance" ? `12 Months to ${head}` : head));
export const nameOf = (company) => `${company.name}${company.tickers.length ? ` (${company.tickers.join(", ")})` : ""}`;

/** One statement, or several below each other, on a sheet. Gives {name of a figure: its row}. */
function statement(sheet, company, table, names, first, title) {
    const small = company.small, places = {};
    sheet.row([nameOf(company)], { bold: true, size: 14 });
    sheet.row([title], { color: GREY });
    for (const [n, name] of names.entries()) {
        if (n) sheet.row();
        const links = table.reports.map((report) => (report ? { v: "Open Report", link: reportLink(report), style: { color: "0563C1", under: true, right: true } } : null));
        sheet.row([SHEETS[name], ...headsOf(table, name).map((head) => ({ v: head, style: { right: true } }))], { bold: true, fill: "F3F3F3" });
        sheet.row(["Filed with the SEC", ...table.filed.map((day) => (day ? { v: dayNumber(day), style: { format: "mmm d, yyyy", right: true } } : null))], { color: GREY });
        sheet.row(["The report itself", ...links], { color: GREY });
        for (const [part, lines] of table.s[name] ?? []) {
            sheet.row([part], { bold: true, color: GREY });
            for (const line of lines) {
                const at = sheet.row([{ v: line.l, style: { indent: 1 } }, ...line.v.map((now, place) => {
                    const value = first ? firstOf(line, place) : now, isChanged = first && value !== null && line.o && Object.hasOwn(line.o, place);
                    // Blue is what the company stated, as in most financial models, and black in italics what was worked out from it
                    return { v: inMillions(line, value), style: { format: formatOf(line, small), color: line.c?.[place] === "1" ? "111111" : BLUE, ...(line.c?.[place] === "1" && { italic: true }), ...(isChanged && { fill: CHANGED }) } };
                })], { bold: Boolean(line.s), top: Boolean(line.s) });
                places[line.f && !(line.f in places) ? line.f : `${name} ${line.l}`] = at;
            }
        }
    }
    return places;
}

const valuesOf = (table, figure) => { for (const groups of Object.values(table.s)) for (const [, lines] of groups) for (const line of lines) if (line.f === figure) return line.v.map((value) => inMillions(line, value)); return null; };
const isNumber = (value) => typeof value === "number" && Number.isFinite(value);

/** The sheet with growth, margins and returns: every cell is a formula. */
function keyFigures(sheet, company, places) {
    const table = company.n, years = table.heads.length - table.last, heads = table.heads.slice(0, years);
    const where = (figure) => { for (const [name, rows] of Object.entries(places)) if (figure in rows) return (at) => `'${SHEETS[name]}'!${column(at + 1)}${rows[figure]}`; return null; };
    sheet.row([nameOf(company)], { bold: true, size: 14 });
    sheet.row([`Key figures by fiscal year, in millions of ${company.words}, except per share. Every figure here is a formula`], { color: GREY });
    const top = sheet.row(["", ...heads.map((head) => ({ v: head, style: { right: true } }))], { bold: true, fill: "F3F3F3" });
    const known = {}, group = (title) => sheet.row([title], { bold: true, color: GREY });
    const add = (label, format, formula, value, key, strong) => {
        const cells = heads.map((_, at) => { const found = value(at); return isNumber(found) ? { f: formula(at), v: found, style: { format, right: true } } : { v: "" }; }); // an empty cell is a gap in a chart, a formula that gives "" would be a zero
        if (!cells.some((cell) => cell.v !== "")) return;
        known[key ?? label] = { row: sheet.row([{ v: label, style: { indent: 1 } }, ...cells], { bold: Boolean(strong) }), values: cells.map((cell) => (cell.v === "" ? NaN : cell.v)) };
    };
    const linked = (label, figure, format) => {
        const cell = where(figure), values = valuesOf(table, figure);
        if (cell) add(label, format, cell, (at) => values[at], figure, true);
    };
    const mine = (key, at) => `${column(at + 1)}${known[key].row}`, of = (key, at) => known[key].values[at];
    const sales = Object.values(table.s).flat().flatMap(([, lines]) => lines).find((one) => one.f === "sales");
    const over = (label, format, one, two) => { // one figure as a part of another
        if (!known[one] || !known[two]) return;
        add(label, format, (at) => `${mine(one, at)}/${mine(two, at)}`, (at) => (of(two, at) > 0 && !(two === "sales" && sales && isCut(sales, at)) ? of(one, at) / of(two, at) : NaN));
    };
    const growth = (label, key) => {
        if (!known[key]) return;
        const apart = (at) => (Date.parse(table.ends[at]) - Date.parse(table.ends[at - 1])) / 864e5; // after a missing year it would be of two
        const line = key === "sales" ? sales : null;
        add(label, PERCENT, (at) => `${mine(key, at)}/${mine(key, at - 1)}-1`, (at) => (at && !(line && isApart(line, at, at - 1, company.changes)) && apart(at) < 400 && of(key, at - 1) > 0 && of(key, at) > 0 && of(key, at) / of(key, at - 1) <= 11 ? of(key, at) / of(key, at - 1) - 1 : NaN));
    };
    const money = company.small ? EXACT : MONEY;
    group("Size and Growth");
    linked("Revenue", "sales", money); growth("Revenue Growth", "sales"); linked("Net Income", "netIncome", money); growth("Net Income Growth", "netIncome"); linked("Diluted EPS", "eps", EACH); growth("EPS Growth", "eps");
    group("What Is Left of Each Dollar of Revenue".replace("Dollar", company.money === "USD" ? "Dollar" : company.money));
    const gross = where("income Gross Profit"), grossValues = table.s.income?.flatMap(([, lines]) => lines).find((line) => line.l === "Gross Profit");
    if (gross && known.sales) add("Gross Margin", PERCENT, (at) => `${gross(at)}/${mine("sales", at)}`, (at) => (of("sales", at) > 0 && grossValues.v[at] !== null ? grossValues.v[at] / 1e6 / of("sales", at) : NaN));
    const operating = where("operatingIncome"), operatingValues = valuesOf(table, "operatingIncome");
    if (operating && known.sales) add("Operating Margin", PERCENT, (at) => `${operating(at)}/${mine("sales", at)}`, (at) => (of("sales", at) > 0 && operatingValues[at] !== null ? operatingValues[at] / of("sales", at) : NaN));
    over("Net Margin", PERCENT, "netIncome", "sales");
    group("Cash");
    linked("Operating Cash Flow", "operatingCash", money);
    const spent = where("capitalSpending"), spentValues = valuesOf(table, "capitalSpending"); // below zero on its sheet
    if (spent && known.operatingCash && !company.bank) {
        add("Free Cash Flow", money, (at) => `${mine("operatingCash", at)}+${spent(at)}`, (at) => (spentValues[at] === null ? NaN : of("operatingCash", at) + spentValues[at]), "free", true);
        over("Free Cash Flow Margin", PERCENT, "free", "sales");
    }
    group("Balance Sheet and Returns");
    linked("Total Assets", "assets", money); linked("Shareholders' Equity", "equity", money); linked("Total Debt", "debt", money);
    over("Debt to Equity", TIMES, "debt", "equity"); over("Return on Equity", PERCENT, "netIncome", "equity");
    sheet.row();
    sheet.row(["Return on equity uses the equity at the end of the year. Growth is blank after or in a year with a loss, and where it would be above 1,000%. Revenue growth is also blank where a later report took a sold business out of one year and not out of the year before."], { italic: true, color: GREY });
    const place = sheet.next, cells = (key) => `'${sheet.name}'!$B$${known[key].row}:$${column(years)}$${known[key].row}`, headCells = `'${sheet.name}'!$B$${top}:$${column(years)}$${top}`;
    const chart = (kind, title, format, keys, from) => { const there = keys.filter(([key]) => known[key]); if (there.length && years > 1) sheet.charts.push({ kind, title, format, heads, headCells, series: there.map(([key, name]) => ({ name, cells: cells(key), values: known[key].values })), from, to: [from[0] ? from[0] + 8 : 6, from[1] + 20] }); };
    chart("bar", `Revenue and Net Income, in Millions of ${company.words.replace(/\b[a-z]/g, (one) => one.toUpperCase())}`, "#,##0", [["sales", "Revenue"], ["netIncome", "Net Income"]], [0, place]);
    chart("line", "Margins", "0%", [["Gross Margin", "Gross Margin"], ["Operating Margin", "Operating Margin"], ["Net Margin", "Net Margin"]], [6, place]);
}

function whatChanged(sheet, company) {
    sheet.row([nameOf(company)], { bold: true, size: 14 });
    sheet.row([`Yearly figures that a later report changed by more than 1%, in millions of ${company.words}. A change isn't proof of a mistake: companies restate past years after they sell a business or when an accounting rule changes`], { color: GREY });
    const top = sheet.row(["Fiscal Year Ended", "Figure", "First Reported", "As It Stands Now", "Difference", "Change", "Changed By the Report Filed"].map((v, n) => ({ v, style: { right: n > 1 } })), { bold: true, fill: "F3F3F3" });
    const format = company.small ? EXACT : MONEY;
    for (const [name, at, first, now, day, report] of company.changes) {
        const row = sheet.next, one = first / 1e6, two = now / 1e6;
        sheet.row([company.n.heads[at], name, { v: one, style: { format, color: BLUE } }, { v: two, style: { format, color: BLUE } }, { v: two - one, f: `D${row}-C${row}`, style: { format } }, { v: first ? (two - one) / Math.abs(one) : "", f: `IF(C${row}=0,"",(D${row}-C${row})/ABS(C${row}))`, style: { format: PERCENT } },
            day ? { v: dayNumber(day), link: reportLink(report), style: { format: "mmm d, yyyy", right: true, color: "0563C1", under: true } } : { v: "Worked out from several figures", style: { right: true, color: GREY } }]);
    }
    if (company.changes.length) sheet.filter = `A${top}:G${sheet.next - 1}`; else sheet.row(["No yearly figure that we can compare changed by more than 1%."]);
    if (!company.deals?.length) return;
    sheet.row();
    sheet.row(["Businesses bought or sold, as the company told the SEC once the deal was done. They often explain why the years before were changed"], { bold: true });
    for (const [when, report] of company.deals.toReversed()) sheet.row([{ v: dayNumber(when), link: reportLink(report), style: { format: "mmm d, yyyy", color: "0563C1", under: true } }]);
}

function allData(sheet, company) {
    sheet.row(["Period End", "Period", "Statement", "Line", "As It Stands Now", "First Reported", "Unit", "Kind", "Report Filed", "Ticker", "SEC Number"], { bold: true, fill: "F3F3F3" });
    const day = (text) => (text ? { v: dayNumber(text), style: { format: "yyyy-mm-dd" } } : null), unit = { each: `${company.money} per share`, count: "Million shares" };
    for (const [table, kind] of [[company.n, "Year"], [company.q, "Quarter"]]) for (const [name, groups] of Object.entries(table?.s ?? {})) for (const [, lines] of groups) for (const line of lines) line.v.forEach((now, at) => {
        const first = firstOf(line, at), isLast = table.last && at === table.heads.length - 1;
        if (now === null && first === null) return;
        sheet.row([day(table.ends[at]), isLast ? (name === "balance" ? "Newest Quarter" : "Last 12 Months") : kind, SHEETS[name], line.l, inMillions(line, now), inMillions(line, first), unit[line.u] ?? `Million ${company.money}`, line.c?.[at] === "1" ? "Worked out" : "Stated", day(table.filed[at]), company.tickers[0] ?? "", company.cik]);
    });
    sheet.filter = `A1:K${sheet.next - 1}`;
}

/** The whole workbook as a Blob. notes are sentences for the first sheet, made is the day of the figures. */
export async function workbook(given, notes = [], made = "") {
    const biggest = Math.max(...(valuesOf(given.n, "sales") ?? valuesOf(given.n, "assets") ?? [0]).map((value) => Math.abs(value ?? 0)));
    const company = { ...given, small: biggest < 1000, words: given.words ?? given.money }, styles = new Styles(), sheets = [];
    styles.list[0] = {}; // the first is what empty cells have
    const add = (name, options) => { const one = new Sheet(name, styles, options); sheets.push(one); return one; };
    const wide = (table) => ({ widths: [[1, 1, 38], [2, Math.max(table.heads.length + 1, 2), 13.5]], freeze: [1, 3] }), millions = `in millions of ${company.words} and of shares, except per share`;
    const start = add("Start", { widths: [[1, 1, 26], [2, 2, 96]] });
    const names = Object.keys(SHEETS).filter((name) => company.n.s[name]);
    const key = add("Key Figures", { widths: [[1, 1, 38], [2, Math.max(company.n.heads.length + 1, 16), 11.5]], freeze: [1, 3] });
    const places = {};
    for (const name of names) places[name] = statement(add(SHEETS[name], wide(company.n)), company, company.n, [name], false, `${SHEETS[name]} by fiscal year as it stands now, ${millions}`);
    keyFigures(key, company, places);
    statement(add("First Reported", wide(company.n)), company, company.n, names, true, `What each year's own report said, ${millions}. Yellow cells were changed by a later report. Figures per share are in today's shares, after splits`);
    whatChanged(add("What Changed", { widths: [[1, 1, 20], [2, 2, 32], [3, 6, 17], [7, 7, 32]], freeze: [0, 3] }), company);
    if (company.q) {
        const there = Object.keys(SHEETS).filter((name) => company.q.s[name]);
        statement(add("Quarters", wide(company.q)), company, company.q, there, false, `Every quarter as it stands now, ${millions}`);
        statement(add("Quarters First Reported", wide(company.q)), company, company.q, there, true, `What each quarter's own report said, ${millions}. Yellow cells were changed by a later report. Figures per share are in today's shares, after splits`);
    }
    allData(add("All Data", { widths: [[1, 2, 14], [3, 3, 18], [4, 4, 34], [5, 8, 17], [9, 11, 13]], freeze: [0, 1] }), company);
    const ABOUT = {
        "Key Figures": "Growth, margins, cash and returns as formulas, with two charts", "Income Statement": "Every fiscal year as it stands now, after later corrections", "Balance Sheet": "What it owns and owes at the end of each year, as it stands now", "Cash Flow": "Where cash came from and went, as it stands now",
        "First Reported": "The same three statements as each year's own report gave them. Use these to test an idea on the past, as nobody knew the corrections then", "What Changed": "Each yearly figure that a later report changed, with that report",
        "Quarters": "The three statements for every quarter", "Quarters First Reported": "The quarters as their own reports gave them", "All Data": "Everything in one long table for filters and pivot tables",
    };
    start.row([nameOf(company)], { bold: true, size: 16 }, 24);
    start.row(["The company's whole past, from its own reports to the SEC"], { color: GREY });
    start.row();
    const years = company.n.heads.length - company.n.last;
    for (const [name, value] of [["Fiscal years", `${years}, from ${company.n.heads[0]} to ${company.n.heads[years - 1]}`], ["Quarters", company.q ? String(company.q.heads.length) : "None in a form that can be read"], ["Currency", company.words === company.money ? company.money : `${company.words} (${company.money}), in millions`], ["Changed later", `${company.changes.length} yearly figures`], ["Number at the SEC", { v: company.cik, link: `https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=${company.cik}`, style: { color: "0563C1", under: true, right: false } }], ["Made by", made ? `BullArrow, bullarrow.com, with the reports up to ${made}` : "BullArrow, bullarrow.com"]]) start.row([{ v: name, style: { color: GREY } }, typeof value === "object" ? { ...value, v: String(value.v) } : value]);
    start.row();
    start.row(["Sheet", "What is on it"], { bold: true, fill: "F3F3F3" });
    for (const one of sheets.slice(1)) start.row([{ v: one.name, link: `#'${one.name}'!A1`, style: { color: "0563C1", under: true } }, { v: ABOUT[one.name], style: { wrap: true } }], { }, ABOUT[one.name].length > 105 ? 28 : undefined);
    start.row();
    start.row(["How to read it", ""], { bold: true, fill: "F3F3F3" });
    for (const [name, text] of [["Blue", "Stated by the company in a report"], ["Black, in italics", "Worked out by BullArrow from what the company stated"], ["Yellow", "A later report changed this figure"], ["Blank", "Not stated, or it couldn't be read clearly. It is never a zero"], ...notes.map((note) => ["Note", note]), ["Not advice", "These figures describe the past. They don't say what a stock will do, and they aren't investment advice"]]) start.row([{ v: name, style: name === "Blue" ? { color: BLUE } : name.startsWith("Black") ? { italic: true } : name === "Yellow" ? { fill: CHANGED } : {} }, { v: text, style: { wrap: true } }], {}, text.length > 105 ? 28 : undefined);
    return saved(nameOf(company), sheets, styles);
}
