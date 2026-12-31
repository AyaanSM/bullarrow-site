// What a program can ask about companies, and the answers. data_door.js lets programs in, and data_page.js is the page to try it.
//
// The statements come from the files of Company Financial History (history_files.js, made by fetch_company_files.py), and the rest from data-service/
// (fetch_data_service.py). Every answer is made of what companies, insiders and investors sent to the SEC, rates of the US Treasury, or our own
// count of SEC filings. Nothing here is from Yahoo.
//
// Three rules hold for every answer: unknown is null and never zero, every period names the report it comes from, and as_of gives only what had
// been filed by that day.

import { newest as history, placeOf } from "./history_files.js";
import { isApart, isCut, reportLink } from "./workbook.js";

const SPLITS = "Figures per share and share counts are in today's shares: splits after that day are already in them, and corrections of them aren't followed.";
const KEEP = 5 * 60 * 1000; // ms that a copy of the Worker trusts what it knows
const MOST_AT_ONCE = 10, MOST_PERIODS = 80, MOST_ROWS = 200;
const FILER = (number, type) => `https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=${number}&type=${type}&dateb=&owner=include&count=40`;

/** Something in the question that whoever asks can put right. Its words are the answer. */
export class Asked extends Error {}

// ---------------------------------------------------------------- the files

const kept = {};
async function lasting(name, make) {
    const old = kept[name];
    if (old && Date.now() - old.at < KEEP) return old.value;
    const value = await make(old?.value);
    kept[name] = { at: Date.now(), value };
    return value;
}
const json = async (env, name) => env.FILES.get(name).then((found) => found?.json() ?? null);

async function ours(env) {
    return lasting("ours", async (old) => {
        const now = await json(env, "data-service/now.json");
        if (!now) throw new Error("the data service's files aren't made yet");
        if (old?.file === now.file) return old;
        const [head, shared] = await Promise.all([env.FILES.get(now.file, { range: { offset: 0, length: 4 + 12 * now.companies } }).then((found) => found.arrayBuffer()), json(env, now.shared)]);
        return { ...now, places: new DataView(head), count: new DataView(head).getUint32(0, true), shared };
    });
}

const flat = (text) => String(text).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[.,'’]/g, "").replace(/[^a-z0-9&]+/g, " ").trim();
const LEGAL = / (inc|corp|corporation|co|company|ltd|limited|plc|nv|sa|ag|se|llc|lp|holdings?|group|incorporated|class [a-z])$/;
const bare = (name) => { let text = flat(name).replace(/^the /, ""); while (LEGAL.test(text)) text = text.replace(LEGAL, ""); return text; };
const BRANDS = { google: "alphabet", facebook: "meta platforms", instagram: "meta platforms", youtube: "alphabet", "jp morgan": "jpmorgan chase &", coke: "coca cola" }; // that the SEC knows under another name
const ticker = (text) => String(text).trim().toUpperCase().replace(/[./]/g, "-");

/** Every company, with its row as an object and the words that a search looks at. */
async function list(env) {
    return lasting("list", async (old) => {
        const now = await json(env, "company-history/now.json");
        if (!now) throw new Error("the company files aren't made yet");
        if (old?.file === now.file) return old;
        const { made, columns, companies } = await json(env, "company-history/list.json");
        const rows = companies.map((row) => Object.fromEntries(columns.map((name, at) => [name, row[at]]))), byTicker = new Map(), byNumber = new Map(), byName = new Map();
        for (const row of rows) {
            row.words = [row.name, ...row.was].map(bare);
            row.tickers.forEach((one) => byTicker.set(ticker(one), row));
            byNumber.set(row.cik, row);
            if (!byName.has(row.words[0])) byName.set(row.words[0], row);
        }
        for (const [brand, name] of Object.entries(BRANDS)) if (!byName.has(brand) && byName.has(name)) byName.set(brand, byName.get(name));
        for (const row of rows) row.words.slice(1).forEach((one) => byName.has(one) || byName.set(one, row));
        return { file: now.file, made, rows, byTicker, byNumber, byName };
    });
}

async function unpacked(env, now, number) {
    const place = placeOf(now, number);
    if (!place) return null;
    const found = await env.FILES.get(now.file, { range: { offset: place[0], length: place[1] } });
    if (!found) throw new Error(`${now.file} is gone`);
    return new Response(found.body.pipeThrough(new DecompressionStream("gzip"))).json();
}
async function statementsOf(env, row) {
    const now = await history(env), found = now && await unpacked(env, now, row.cik);
    if (!found) throw new Asked(`There are no statements of ${row.name}.`);
    return found;
}
const restOf = async (env, row) => (await unpacked(env, await ours(env), row.cik)) ?? {};

// ---------------------------------------------------------------- finding a company

function found(all, text, most) {
    const words = bare(text) || flat(text), scored = [];
    if (!words) return [];
    for (const row of all.rows) {
        const at = row.words.map((one, n) => (one === words ? 0 : one.startsWith(`${words} `) || one.startsWith(words) ? 1 : ` ${one}`.includes(` ${words}`) ? 2 : 9) + (n ? .5 : 0));
        const best = Math.min(row.tickers.some((one) => ticker(one) === ticker(text)) ? -1 : 9, ...at);
        if (best < 9) scored.push([best, -(row.tickers.length > 0), -(row.worth ?? 0), row]);
    }
    return scored.sort((one, other) => one[0] - other[0] || one[1] - other[1] || one[2] - other[2]).slice(0, most).map((one) => one[3]);
}

const shortly = (row) => `${row.name} (${row.tickers[0] ?? `SEC number ${row.cik}`})`;

function named(all, text) {
    const said = String(text ?? "").trim();
    if (!said) throw new Asked("Name a company: a ticker, a name or its number at the SEC.");
    const number = said.match(/^(?:cik)?\s*0*(\d{1,10})$/i);
    const row = all.byTicker.get(ticker(said)) ?? (number && all.byNumber.get(Number(number[1]))) ?? all.byName.get(bare(said));
    if (row) return row;
    const near = found(all, said, 5);
    throw new Asked(near.length ? `No company is called exactly "${said.slice(0, 80)}". Did you mean ${near.map(shortly).join(", ")}?` : `No company fits "${said.slice(0, 80)}". find_company also looks through former names and companies that are gone.`);
}

const about = (row) => ({ name: row.name, ticker: row.tickers[0] ?? null, sec_number: row.cik });

// ---------------------------------------------------------------- one statement, on any day

const STATEMENTS = { income: "Income Statement", balance: "Balance Sheet", cash: "Cash Flow" };
const link = (report) => (report ? reportLink(report) : null);

/** What a line said on a day: [value, later changed]. Without a day, what it says now, or first said.
 *
 *  A period is known from the day of its own report. If a later report changed a figure and we know when, the new one counts from that day. Where we
 *  don't know when, the first figure is given, and it is said so. */
export function valueOn(line, at, { day, first, changed }) {
    const now = line.v[at], moved = line.o && Object.hasOwn(line.o, at);
    if (!moved || (!day && !first)) return [now, false];
    const before = line.o[at];
    if (first) return [before, false];
    const when = changed.get(`${line.l}/${at}`), days = changed.get(at); // of all lines of this period
    if (when && when <= day) return [now, false];
    const between = changed.get(`${line.l}/${at}/steps`)?.findLast((step) => step.day <= day); // what stood after the first figure and before the last
    if (between) return [between.value, !when];
    if (when) return [before, false];
    if (line.c?.[at] === "1" && days && !days.isUnsure) { // worked out by us from other lines, so it moved when they did
        if (day >= days.last) return [now, false];
        if (day < days.first) return [before, false];
    }
    return [before, before !== now];
}

/** The report that a figure comes from, where that isn't the period's own: {day the period ended: {filed, report}}. */
function laterOf(company, view, line, columns, values) {
    if (view.first || view.period !== "year" || !line.o) return null;
    const out = {};
    columns.forEach(({ at, ends }, n) => {
        if (!Object.hasOwn(line.o, at) || values[n] === null || values[n] === undefined || values[n] === line.o[at]) return;
        const isLast = values[n] === line.v[at], [filed, report] = (isLast ? company.changes : company.steps ?? []).find(([label, place, value]) => label === line.l && place === at && (isLast || value === values[n]))?.slice(isLast ? 4 : 3) ?? [];
        out[ends] = { filed: filed || null, report: link(report) };
    });
    return Object.keys(out).length ? out : null;
}
const LATER = "from_a_later_report: this figure isn't the one in the period's own report. It comes from the report named here; null where we don't know which.";
const WORKED = "worked_out_by_us: added or subtracted by us from lines of the same report. Everything else stands in it.";

/** Which columns of a table to give, newest first, with their days. */
function columnsOf(table, { count, day, first, isBalance }) {
    let at = table.ends.map((_, n) => n);
    if (day) at = at.filter((n) => table.filed[n] && table.filed[n] <= day);
    if (first) at = at.filter((n) => table.filed[n] && !(table.last && n === table.ends.length - 1)); // twelve months that aren't a year have no report of their own
    const extra = table.last && !isBalance && at.includes(table.ends.length - 1) ? 1 : 0; // the past twelve months come on top of the years asked for
    return at.slice(-count - extra).reverse().map((n) => ({ at: n, ends: table.ends[n], covers: table.last && n === table.ends.length - 1 && !isBalance ? "the 12 months before" : null, filed: table.filed[n], report: link(table.reports[n]) }));
}

const whole = (value, usual, most, what) => {
    if (value === undefined || value === null || value === "") return usual;
    const number = Number(value);
    if (!Number.isInteger(number) || number < 1) throw new Asked(`${what} has to be a whole number from 1 to ${most}.`);
    return Math.min(number, most);
};
const oneOf = (value, choices, usual, what) => {
    if (value === undefined || value === null || value === "") return usual;
    if (!choices.includes(value)) throw new Asked(`${what} is one of: ${choices.join(", ")}.`);
    return value;
};
function dayOf(value, what = "as_of") {
    if (value === undefined || value === null || value === "") return null;
    if (!/^\d{4}-\d\d-\d\d$/.test(value) || new Date(`${value}T00:00:00Z`).toISOString().slice(0, 10) !== value) throw new Asked(`${what} is a day such as 2021-03-01.`);
    return value;
}
const safeDay = (...given) => { try { return dayOf(...given); } catch (error) { if (error instanceof Asked) throw error; throw new Asked(`${given[1] ?? "as_of"} is a day such as 2021-03-01.`); } };

function viewOf(asked) {
    const day = safeDay(asked.as_of), figures = oneOf(asked.figures, ["now", "first"], "now", "figures"), period = oneOf(asked.period, ["year", "quarter"], "year", "period");
    if (day && figures === "first") throw new Asked("Give as_of or figures: first, not both. as_of already leaves out what was changed after that day.");
    return { day, first: figures === "first", period, count: whole(asked.count, period === "year" ? 5 : 8, MOST_PERIODS, "count") };
}

const tableOf = (company, view) => {
    const table = company[view.period === "year" ? "n" : "q"];
    if (!table) throw new Asked(`${company.name} has no quarterly figures here. Ask for period: year.`);
    return table;
};
/** When each yearly figure was changed, by "label/place", and for each place the first and last day on which anything was. */
function changedOf(company, view) {
    const out = new Map();
    if (!view.day || view.period !== "year") return out;
    for (const [label, at, , , when] of company.changes) if (when) out.set(`${label}/${at}`, when);
    for (const [label, at, value, when, report] of company.steps ?? []) { const key = `${label}/${at}/steps`; if (!out.has(key)) out.set(key, []); out.get(key).push({ value, day: when, report }); }
    for (const groups of Object.values(company.n.s)) for (const [, lines] of groups) for (const line of lines) for (const place of Object.keys(line.o ?? {})) {
        const at = Number(place), when = out.get(`${line.l}/${at}`), days = out.get(at) ?? { first: "9", last: "", isUnsure: false };
        if (line.c?.[at] === "1") continue;
        if (!when) days.isUnsure = true; else { if (when < days.first) days.first = when; if (when > days.last) days.last = when; }
        out.set(at, days);
    }
    for (const [key, days] of out) if (typeof key === "number" && !days.last) days.isUnsure = true;
    return out;
}
const meant = (view) => (view.day ? `As known on ${view.day}` : view.first ? "As each period's own report gave it" : "As the newest reports give it");
const UNSURE = "changed_later_undated: a later report changed this figure and we don't know on which day, so the first one is given.";

/** The lines that a filter lets through, each with a value for every column. */
function linesOf(company, table, columns, view, wanted, sheets) {
    const changed = changedOf(company, view), out = [];
    for (const sheet of sheets) {
        for (const [, lines] of table.s[sheet] ?? []) {
            for (const line of lines) {
                if (wanted && !wanted(line)) continue;
                const read = columns.map(({ at }) => valueOn(line, at, { ...view, changed })), values = read.map(([value]) => value);
                if (values.every((value) => value === null)) continue;
                const worked = columns.filter(({ at }, n) => line.c?.[at] === "1" && values[n] !== null).map(({ ends }) => ends), unsure = columns.filter((_, n) => read[n][1]).map(({ ends }) => ends);
                const firsts = view.day || view.first ? [] : columns.filter(({ at }) => line.o && Object.hasOwn(line.o, at) && line.o[at] !== null).map(({ at, ends }) => [ends, line.o[at]]);
                const later = laterOf(company, view, line, columns, values);
                out.push({
                    sheet, name: line.l, unit: line.u === "each" ? `${company.money} per share` : line.u === "count" ? "shares" : company.money, values,
                    ...(worked.length && { worked_out_by_us: worked.length === values.filter((value) => value !== null).length ? true : worked }),
                    ...(firsts.length && { first_reported: Object.fromEntries(firsts) }), ...(unsure.length && { changed_later_undated: unsure }), ...(later && { from_a_later_report: later }),
                });
            }
        }
    }
    return out;
}

const periodsOf = (columns) => columns.map(({ ends, covers, filed, report }) => ({ ends, ...(covers && { covers }), filed, report }));

async function statement(env, asked) {
    const all = await list(env), row = named(all, asked.company), view = viewOf(asked), which = oneOf(asked.statement, [...Object.keys(STATEMENTS), "all"], "all", "statement");
    const company = await statementsOf(env, row), table = tableOf(company, view), sheets = which === "all" ? Object.keys(STATEMENTS) : [which];
    const columns = columnsOf(table, { ...view, isBalance: which === "balance" });
    if (!columns.length) throw new Asked(nothingYet(row, table, view));
    const lines = linesOf(company, table, columns, view, null, sheets), statements = {};
    for (const { sheet, ...line } of lines) (statements[STATEMENTS[sheet]] ??= []).push(line);
    return {
        company: about(row), figures: meant(view), currency: company.money, order: "values stand in the order of periods, newest first", periods: periodsOf(columns), statements,
        notes: notes(company, lines, view), source: "Reports to the SEC", files_made: all.made,
    };
}

const nothingYet = (row, table, view) => (view.day ? `${row.name} had no ${view.period === "year" ? "yearly" : "quarterly"} report here by ${view.day}. The first one was filed on ${table.filed.find(Boolean) ?? "an unknown day"}.` : `There are no periods of ${row.name} with a report of their own.`);

function notes(company, lines, view) {
    const out = ["null means not stated or not readable. It never means zero."];
    if (lines.some((line) => line.worked_out_by_us)) out.push(WORKED);
    if (lines.some((line) => line.from_a_later_report)) out.push(LATER);
    if (lines.some((line) => line.first_reported)) out.push("first_reported: what the period's own report said, where a later one changed it.");
    if (lines.some((line) => line.changed_later_undated)) out.push(UNSURE);
    if (lines.some((line) => line.unit.endsWith("per share") || line.unit === "shares") && (view.day || view.first)) out.push(SPLITS);
    if (company.money !== "USD") out.push(`Amounts are in ${company.money}, as filed. We don't convert them.`);
    if (company.joined?.length) out.push("The company changed its number at the SEC. Years from before that are under the old one.");
    return out;
}

// ---------------------------------------------------------------- figures of several companies

// Names that a question can use, and the line that each means: by our own name for it, or by its words
const FIGURES = {
    revenue: "sales", cost_of_revenue: "costOfSales", gross_profit: "Gross Profit", research: "research", selling_and_admin: "selling", operating_income: "operatingIncome", interest_expense: "interest", net_interest_income: "netInterestIncome", pretax_income: "pretax", income_tax: "tax", net_income: "netIncome",
    eps: "eps", shares: "shares", ebitda: "EBITDA", depreciation: "depreciation", stock_pay: "stockPay",
    cash: "cash", short_term_investments: "shortInvestments", receivables: "receivables", inventory: "inventory", current_assets: "currentAssets", property: "property", goodwill: "goodwill", assets: "assets", payables: "payables", current_liabilities: "currentLiabilities", liabilities: "Total Liabilities", equity: "equity", debt: "debt", deposits: "deposits",
    operating_cash_flow: "operatingCash", capital_spending: "capitalSpending", free_cash_flow: "Free Cash Flow", acquisitions: "acquisitions", dividends: "dividends", buybacks: "buybacks",
};
const share = (part, whole_) => (part === null || part === undefined || !whole_ || whole_ < 0 ? null : Number((part / whole_).toFixed(4)));
const RATIOS = { // from the figures of the same column. A negative or missing base gives null, as such a ratio means nothing
    gross_margin: [["gross_profit", "revenue"], (one) => share(one.gross_profit, one.revenue), "gross profit / revenue"],
    operating_margin: [["operating_income", "revenue"], (one) => share(one.operating_income, one.revenue), "operating income / revenue"],
    net_margin: [["net_income", "revenue"], (one) => share(one.net_income, one.revenue), "net income / revenue"],
    free_cash_flow_margin: [["free_cash_flow", "revenue"], (one) => share(one.free_cash_flow, one.revenue), "free cash flow / revenue"],
    return_on_equity: [["net_income", "equity"], (one) => share(one.net_income, one.equity), "net income / shareholders' equity at the end of the period"],
    return_on_assets: [["net_income", "assets"], (one) => share(one.net_income, one.assets), "net income / total assets at the end of the period"],
    debt_to_equity: [["debt", "equity"], (one) => share(one.debt, one.equity), "total debt / shareholders' equity"],
    current_ratio: [["current_assets", "current_liabilities"], (one) => share(one.current_assets, one.current_liabilities), "current assets / current liabilities"],
    cash_from_profit: [["operating_cash_flow", "net_income"], (one) => share(one.operating_cash_flow, one.net_income), "operating cash flow / net income"],
};
const GROWS = ["revenue", "net_income", "eps", "free_cash_flow"];
const BROKEN = "Where a later report took a sold business out of one year and not out of the year before, the two can't be compared.";
const MIXED = "Where a later report took a sold business out of revenue, net income and cash still include it, so net_margin and free_cash_flow_margin would mix two sets of businesses.";
const NAMES = [...Object.keys(FIGURES), ...Object.keys(RATIOS), ...GROWS.map((name) => `${name}_growth`)];
const OF = { eps: "each", shares: "count" };
const listed = (value) => (Array.isArray(value) ? value : typeof value === "string" ? value.split(",") : []).map((one) => String(one).trim()).filter(Boolean);

function wantedOf(value) {
    const names = [...new Set(listed(value).map((one) => one.toLowerCase().replace(/[\s-]+/g, "_")))];
    if (!names.length) throw new Asked(`Name the figures, such as revenue, net_income, operating_margin. All: ${NAMES.join(", ")}.`);
    const wrong = names.filter((one) => !NAMES.includes(one));
    if (wrong.length) throw new Asked(`There is no figure called ${wrong.join(", ")}. All: ${NAMES.join(", ")}.`);
    return names;
}

function oneCompany(row, company, names, view) {
    const table = tableOf(company, view), all = columnsOf(table, { ...view, count: MOST_PERIODS, isBalance: false }), columns = all, most = view.count + (all[0]?.covers ? 1 : 0);
    if (!columns.length) return { company: about(row), missing: nothingYet(row, table, view) };
    const changed = changedOf(company, view), lineOf = {}, unsure = new Set(), sheets = Object.values(table.s).flatMap((groups) => groups.flatMap(([, lines]) => lines));
    const read = (name, at) => {
        const key = FIGURES[name], line = lineOf[name] ??= sheets.find((one) => one.f === key || one.l === key) ?? { v: [] };
        const [value, isUnsure] = valueOn(line, at, { ...view, changed });
        if (isUnsure) unsure.add(name);
        return value ?? null;
    };
    const yearBefore = (n) => { // the column that ended a year earlier, never just the one beside it
        const day = Date.parse(columns[n].ends);
        return columns.find(({ ends, covers }) => !covers && Math.abs((day - Date.parse(ends)) / 864e5 - 365.25) < 12) ?? null;
    };
    const values = {};
    let broken = false, mixed = false;
    for (const name of names) {
        values[name] = columns.slice(0, most).map(({ at }, n) => {
            if (FIGURES[name]) return read(name, at);
            if (RATIOS[name]) { const [needs, rule] = RATIOS[name]; if (/^(net|free_cash_flow)_margin$/.test(name) && !view.first) { const sales = read("revenue", at); if (sales !== null && isCut(lineOf.revenue, at, sales)) { mixed = true; return null; } } return rule(Object.fromEntries(needs.map((need) => [need, read(need, at)]))); }
            const what = name.replace(/_growth$/, ""), before = yearBefore(n), [now, then] = [read(what, at), before && read(what, before.at)];
            const line = what === "revenue" && before && !view.first ? lineOf[what] : null;
            if (line && isApart(line, at, before.at, view.period === "year" ? company.changes : null, view.day ?? "")) { broken = true; return null; }
            return now === null || then === null || then <= 0 ? null : Number((now / then - 1).toFixed(4));
        });
    }
    const shown = columns.slice(0, most), worked = [], later = {};
    for (const name of names.filter((one) => FIGURES[one])) {
        const line = lineOf[name], from = laterOf(company, view, line, shown, values[name]);
        if (from) later[name] = from;
        const mine = shown.filter(({ at }, n) => line.c?.[at] === "1" && values[name][n] !== null);
        if (mine.length) worked.push(name);
    }
    return { company: about(row), currency: company.money, periods: periodsOf(shown), values, ...(broken && { revenue_growth_left_out: BROKEN }), ...(mixed && { margins_left_out: MIXED }), ...(worked.length && { worked_out_by_us: worked }), ...(Object.keys(later).length && { from_a_later_report: later }), ...(unsure.size && { changed_later_undated: [...unsure] }) };
}

async function figures(env, asked) {
    const all = await list(env), given = listed(asked.companies ?? asked.company), names = wantedOf(asked.names), view = viewOf(asked);
    if (!given.length) throw new Asked("Name one or more companies.");
    if (given.length > MOST_AT_ONCE) throw new Asked(`Ask for ${MOST_AT_ONCE} companies at once at most.`);
    const rows = given.map((one) => named(all, one));
    const companies = await Promise.all(rows.map(async (row) => {
        try { return oneCompany(row, await statementsOf(env, row), names, view); } catch (error) { if (error instanceof Asked) return { company: about(row), missing: error.message }; throw error; }
    }));
    const ratios = names.filter((name) => RATIOS[name]), currencies = new Set(companies.map((one) => one.currency).filter(Boolean));
    return {
        figures: meant(view), order: "values stand in the order of periods, newest first", companies,
        ...(ratios.length && { worked_out_as: Object.fromEntries(ratios.map((name) => [name, RATIOS[name][2]])) }),
        notes: [
            "null means not stated, not readable, or a ratio that would mean nothing. It never means zero.",
            ...(names.some((name) => name.endsWith("_growth")) ? ["Growth compares with the period that ended a year before."] : []),
            ...(names.some((name) => RATIOS[name]) && view.period === "quarter" ? ["Returns of a quarter aren't yearly returns: they use that quarter's profit."] : []),
            ...(currencies.size > 1 ? ["The companies report in different currencies, so compare ratios and growth, not amounts."] : []),
            ...(names.some((name) => ["eps", "shares", "eps_growth"].includes(name)) && (view.day || view.first) ? [SPLITS] : []),
            ...(companies.some((one) => one.worked_out_by_us) ? [WORKED] : []), ...(companies.some((one) => one.from_a_later_report) ? [LATER] : []),
            ...(companies.some((one) => one.changed_later_undated) ? [UNSURE] : []),
        ],
        source: "Reports to the SEC", files_made: all.made,
    };
}

async function changes(env, asked) {
    const all = await list(env), row = named(all, asked.company), company = await statementsOf(env, row), most = whole(asked.count, 30, MOST_ROWS, "count");
    const rows = company.changes.map(([figure, at, first, now, day, report]) => ({ figure, year_ended: company.n.ends[at], first_reported: first, now, change: first && first * now > 0 ? Number((now / first - 1).toFixed(4)) : null, changed_by_report_of: day, report: link(report) })).sort((one, other) => (one.year_ended < other.year_ended ? 1 : one.year_ended > other.year_ended ? -1 : Math.abs(other.change ?? 0) - Math.abs(one.change ?? 0)));
    return {
        company: about(row), currency: company.money, changed_figures: rows.length, changes: rows.slice(0, most),
        notes: ["Yearly figures that a later report moved by more than 1%, newest year first, in each year the largest change first.", "That is no proof of a mistake. Companies also restate the past when they sell a business or a rule changes.", "changed_by_report_of is null where the new figure was worked out from several reports."],
        source: "Reports to the SEC", files_made: all.made,
    };
}

// ---------------------------------------------------------------- what isn't in the statements

const missing = (row, what) => { throw new Asked(`We have no ${what} for ${row.name}. That means unknown, not none.`); };
const from = (rows, day, at = 0) => (day ? rows.filter((one) => one[at] >= day) : rows);

async function salesByPart(env, asked) {
    const row = named(await list(env), asked.company), { parts } = await restOf(env, row);
    if (!parts) missing(row, "list of sales by product or place that adds up to all sales");
    const one = ([name, value, before]) => ({ name, revenue: value, share: share(value, parts.sales), year_before: before, growth: before > 0 && value !== null ? Number((value / before - 1).toFixed(4)) : null });
    return {
        company: about(row), currency: "USD", year_ended: parts.end, total_revenue: parts.sales, ...Object.fromEntries([["products", "by_product"], ["businesses", "by_business"], ["places", "by_place"]].filter(([key]) => parts[key]).map(([key, name]) => [name, parts[key].map(one).sort((one, other) => /^other/i.test(one.name) - /^other/i.test(other.name))])), // what is left over comes last
        report: link(parts.report), notes: ["Only lists that add up to all sales, within 2%, are given. A missing list means that we couldn't add it up."], source: "Yearly report to the SEC", files_made: (await ours(env)).made,
    };
}

async function insiders(env, asked) {
    const row = named(await list(env), asked.company), since = safeDay(asked.since, "since"), kind = oneOf(asked.kind, ["buy", "sale"], null, "kind"), all = (await restOf(env, row)).insiders, now = await ours(env);
    const rows = from(all ?? [], since).filter((one) => !kind || one[3].toLowerCase() === kind), sum = (which) => rows.filter((one) => one[3] === which).reduce((total, one) => total + (one[6] ?? 0), 0);
    return {
        company: about(row), covers: `Trades of the six months to ${now.shared.ages.insiders}`, trades: rows.length, bought_usd: sum("Buy"), sold_usd: sum("Sale"),
        rows: rows.slice(0, whole(asked.count, 30, MOST_ROWS, "count")).map(([date, insider, position, what, shares, price, value]) => ({ date, insider, position, kind: what.toLowerCase(), shares, price, value_usd: value })),
        filings: FILER(row.cik, "4"), notes: ["Names as the SEC has them, family name first. Purchases and sales on the open market only. Shares given as pay, and shares held back for taxes, are left out.", "No rows means that we found no such trade in these months."], source: "SEC Form 4", files_made: now.made,
    };
}

async function owners(env, asked) {
    const row = named(await list(env), asked.company), all = (await restOf(env, row)).owners, now = await ours(env);
    if (!all) missing(row, "list of big investors");
    const most = whole(asked.count, 4, 8, "count");
    return {
        company: about(row), order: "values stand in the order of quarters, newest first",
        shares_of: Object.entries(all).map(([stock, { quarters, all: held, count, rows }]) => {
            const last = (values) => values.slice(-most).reverse();
            return { ticker: stock, quarters_ended: last(quarters), held_by_all_large_investors: last(held), investors_that_report: last(count), largest: rows.map(([name, number, values]) => ({ investor: name, share_of_the_company: last(values), reports: number ? FILER(number, "13F-HR") : null })) };
        }),
        notes: ["Investors with over $100 million in US stocks report what they own once a quarter, up to 45 days after it ends. So this is not today's ownership.", "The ten largest of the newest quarter. Several companies of one group, such as Vanguard's, are added up. Bets on falling prices aren't in these reports."], source: "SEC Form 13F", files_made: now.made,
    };
}

async function debt(env, asked) {
    const row = named(await list(env), asked.company), found_ = (await restOf(env, row)).debt;
    if (!found_) missing(row, "debt due dates (many companies don't give them in a form that a program can read)");
    const { list: due, sheet } = found_, report = (number) => (number ? link(`${row.cik}/${number}`) : null);
    return {
        company: about(row), currency: "USD",
        ...(due && { due_by_year: { counted_from: due.end, filed: due.filed, years: due.due.map((amount, at) => ({ year: at + 1, year_ends: `${Number(due.end.slice(0, 4)) + at + 1}${due.end.slice(4)}`, amount })), later: due.later, total_debt_that_day: due.debt, report: report(due.number) } }),
        ...(sheet && { newest_balance_sheet: { day: sheet.end, cash: sheet.cash, short_term_investments: sheet.invested, debt_due_within_a_year: sheet.soon, total_debt: sheet.debt, report: report(sheet.number) } }),
        notes: ["Loans and bonds only. Rent and, at some companies, short-term loans are missing.", "More debt due than cash doesn't mean that a company can't pay: most borrow again."], source: "Reports to the SEC", files_made: (await ours(env)).made,
    };
}

const KINDS = { annual: "yearly report", quarterly: "quarterly report", release: "results release" };
async function filings(env, asked) {
    const row = named(await list(env), asked.company), since = safeDay(asked.since, "since"), kind = oneOf(asked.kind, ["annual", "quarterly", "release", "news"], null, "kind"), { reports = [], events = [] } = await restOf(env, row);
    const regular = reports.map(([filed, what, period, url]) => ({ filed, kind: KINDS[what] ?? what, is: what, about: period, link: url })), seen = new Set(regular.map((one) => one.link));
    const news = events.filter((one) => !seen.has(one[4])).map(([filed, form, topic, also, url]) => ({ filed, kind: topic.toLowerCase(), is: "news", form, ...(form.endsWith("/A") && { amended: true }), ...(also && { also_about: also }), link: url }));
    const digits = (address) => address.match(/\d{18}/)?.[0] ?? address.match(/(\d{10})-(\d{2})-(\d{6})/)?.slice(1).join(""), known = new Set([...regular, ...news].map((one) => digits(one.link))), { n, q } = await statementsOf(env, row).catch((error) => { if (error instanceof Asked) return {}; throw error; });
    const newest = [...[...regular, ...news].map((one) => one.filed)].sort().at(-1) ?? "", late = new Map(); // the statements are read more often than the list of filings
    for (const [table, usual] of [[q, "quarterly"], [n, "annual"]]) table?.ends.forEach((ends, at) => { if (table.reports[at] && table.filed[at] > newest && !(usual === "annual" && table.last && at === table.ends.length - 1) && !known.has(digits(table.reports[at]))) late.set(table.reports[at], { filed: table.filed[at], kind: KINDS[usual], is: usual, about: ends, link: link(table.reports[at]) }); });
    const rows = [...late.values(), ...regular, ...news].filter((one) => (!since || one.filed >= since) && (!kind || one.is === kind)).sort((one, other) => (one.filed < other.filed ? 1 : one.filed > other.filed ? -1 : 0));
    if (!reports.length && !events.length) missing(row, "list of filings");
    return { company: about(row), found: rows.length, up_to: (await ours(env)).shared.ages?.events ?? null, filings: rows.slice(0, whole(asked.count, 20, MOST_ROWS, "count")).map(({ is, ...one }) => one), all_filings: FILER(row.cik, ""), notes: ["Announcements after up_to are not in yet.", "kind: news lists what companies told the SEC in the past months. Our words for the kind of news come from the SEC's item numbers."], source: "SEC", files_made: (await ours(env)).made };
}

async function forecasts(env, asked) {
    const row = named(await list(env), asked.company), { said, guide } = await restOf(env, row);
    if (!said && !guide) missing(row, "forecasts of its own that we have read (we have them for fewer than 200 companies so far)");
    const kept_ = (said ?? []).map(([end, day, low, high, result, url]) => ({ year_ended: end, said_on: day, low, high, result, came_out: result === null ? null : result > high ? "above" : result < low ? "below" : "inside", report: url })).sort((one, other) => (one.year_ended < other.year_ended ? 1 : -1));
    return {
        company: about(row),
        ...(kept_.length && { yearly_sales_forecasts: { years: kept_.length, ...Object.fromEntries(["above", "inside", "below"].map((what) => [what, kept_.filter((one) => one.came_out === what).length])), rows: kept_ } }),
        ...(guide && { newest_change: guide.map(([period, item, basis, old, now, before, filed, number, , report]) => ({ about: item, for: period, ...(basis && { counted: basis }), was: old, is: now, said_before_on: before, changed_on: filed, report: link(`${number}/${report}`) })) }),
        notes: ["The company's own words, given at the start of the year. Not analysts' estimates, and not ours.", "Companies that give no forecast, or in a form that we couldn't read for certain, are missing."], source: "SEC Form 8-K", files_made: (await ours(env)).made,
    };
}

const SIGNS = {
    debt: "broke the terms of its debt", listing_price: "too small for its stock exchange", listing_late: "exchange warned about a late report", accounts: "past accounts can't be relied on", auditor_left: "auditor resigned",
    auditor_changed: "auditor replaced", late: "report is late", layoffs: "costly job cuts or closures", writedown: "write-down of assets", none: "none of these in the 12 months before",
};
async function outcomes(env, asked) {
    const size = oneOf(asked.companies, ["all", "smaller", "large"], "all", "companies"), { shared } = await ours(env), rows = shared.odds.rows.map((row) => Object.fromEntries(shared.odds.columns.map((name, at) => [name, row[at]]))).filter((row) => row.group === size);
    return {
        question: "Of companies that gave the SEC a warning, how many reported a bankruptcy within two years?", companies: { all: "assets of $50 million or more", smaller: "assets of $50 million to $5 billion", large: "assets of $5 billion or more" }[size], years: `${Math.min(...rows.map((row) => row.firstYear))} to ${Math.max(...rows.map((row) => row.lastYear))}`,
        warnings: rows.sort((one, other) => other.rate - one.rate).map((row) => ({ warning: SIGNS[row.sign] ?? row.sign, cases: row.cases, went_bankrupt: row.bankrupt, rate: row.rate, likely_range: [row.low, row.high], ...(row.bankruptCompanies < 10 && { too_few_to_rely_on: true }) })),
        notes: ["Counted by BullArrow from SEC filings, with a rule written down before the result was seen. Includes companies that no longer exist.", "A rate describes past groups. It is not the chance that one company goes bankrupt."], source: "BullArrow's count of SEC filings", files_made: shared.made,
    };
}

async function rates(env, asked) {
    const { shared } = await ours(env), since = safeDay(asked.since, "since"), until = safeDay(asked.until, "until"), rows = shared.rates.rows.filter((row) => (!since || row[0] >= since) && (!until || row[0] <= until));
    if (!rows.length) throw new Asked(`There are no rates in these days. They go from ${shared.rates.rows[0][0]} to ${shared.rates.rows.at(-1)[0]}.`);
    return { what: "What the US government pays to borrow, in percent a year", columns: ["day", ...shared.rates.names], found: rows.length, rows: rows.slice(-whole(asked.count, 12, 600, "count")).reverse(), notes: ["Newest first: every day in the past months, one day a week before that. null where the Treasury gave no rate for that length."], source: "US Treasury", files_made: shared.made };
}

// ---------------------------------------------------------------- searching

const RULES = {
    revenue: "sales", revenue_growth: "salesGrowth", revenue_growth_5_years: "salesGrowth5", gross_margin: "grossMargin", operating_margin: "operatingMargin", net_margin: "netMargin", return_on_equity: "returnOnEquity", free_cash_flow: "freeCashFlow", net_income: "netIncome",
    operating_cash_flow: "operatingCash", cash: "cash", debt: "debt", equity: "equity", assets: "assets", years_of_history: "years",
};
const RULE = /^\s*(\w+)\s*(>=|<=|>|<)\s*(-?[\d.]+(?:e\d+)?)\s*(%|[KMBT])?\s*$/i, TIMES = { "%": .01, K: 1e3, M: 1e6, B: 1e9, T: 1e12 };
const FITS = { ">": (one, other) => one > other, "<": (one, other) => one < other, ">=": (one, other) => one >= other, "<=": (one, other) => one <= other };

async function screen(env, asked) {
    const all = await list(env), { shared } = await ours(env), { columns, rows } = shared.screen, given = listed(asked.rules);
    if (!given.length || given.length > 12) throw new Asked(`Give one to twelve rules, such as "revenue > 1B" or "operating_margin >= 20%". They can use: ${Object.keys(RULES).join(", ")}.`);
    const rules = given.map((text) => {
        const [, name, sign, number, unit] = text.match(RULE) ?? [];
        if (!name || !Object.hasOwn(RULES, name.toLowerCase()) || !Number.isFinite(Number(number))) throw new Asked(`"${text.slice(0, 80)}" isn't a rule that this knows. Write one like "revenue > 1B" or "operating_margin >= 20%". They can use: ${Object.keys(RULES).join(", ")}.`);
        return { name: name.toLowerCase(), at: columns.indexOf(RULES[name.toLowerCase()]), fits: FITS[sign], than: Number(number) * (TIMES[unit?.toUpperCase()] ?? 1) };
    });
    const sort = oneOf(asked.sort, Object.keys(RULES), rules[0].name, "sort"), by = columns.indexOf(RULES[sort]), most = whole(asked.count, 25, MOST_ROWS, "count"), money = columns.indexOf("money"), on = columns.indexOf("listed"), end = columns.indexOf("end");
    const isGone = oneOf(String(asked.gone ?? "false"), ["true", "false"], "false", "gone") === "true", old = new Date(Date.now() - 550 * 864e5).toISOString().slice(0, 10), pool = rows.filter((row) => row[money] === "USD" && (isGone || (row[on] && row[end] >= old)));
    const unknown = pool.filter((row) => rules.some(({ at }) => row[at] === null)).length, hits = pool.filter((row) => rules.every(({ at, fits, than }) => row[at] !== null && fits(row[at], than))).sort((one, other) => (other[by] ?? -Infinity) - (one[by] ?? -Infinity));
    const shown = [...new Set([...rules.map((rule) => rule.name), sort])];
    return {
        looked_at: pool.length, fit: hits.length, left_out_as_a_figure_is_unknown: unknown, sorted_by: `${sort}, highest first`,
        companies: hits.slice(0, most).flatMap((row) => { const one = all.byNumber.get(row[0]); return one ? [{ ...about(one), year_ended: row[end], ...Object.fromEntries(shown.map((name) => [name, row[columns.indexOf(RULES[name])]])) }] : []; }),
        notes: ["Each company's newest full year. Companies that report in dollars only.", "This is a filter of past figures, not a list of stocks to buy."], source: "Reports to the SEC", files_made: shared.made,
    };
}

async function find(env, asked) {
    const all = await list(env), text = String(asked.search ?? "").slice(0, 100), rows = found(all, text, whole(asked.count, 8, 25, "count"));
    if (!text.trim()) throw new Asked("Say what to search for: a name, a ticker or a former name.");
    return {
        found: rows.length, companies: rows.map((row) => ({ ...about(row), ...(row.tickers.length > 1 && { all_tickers: row.tickers }), ...(row.was.length && { former_names: row.was }), listed_on_bullarrow: row.tickers.length > 0, ...(row.ended && { what_became_of_it: row.ended }), years: `${row.first} to ${row.last}`, currency: row.money })),
        notes: ["Former names and companies that are gone are searched too."], source: "SEC", files_made: all.made,
    };
}

async function coverage(env) {
    const all = await list(env), { counts, shared } = await ours(env), on = all.rows.filter((row) => row.tickers.length);
    return {
        companies: { all: all.rows.length, listed_on_bullarrow: on.length, others_with_many_that_are_gone: all.rows.length - on.length, with_ten_years_or_more: all.rows.filter((row) => row.years >= 10).length },
        beside_the_statements: { big_investors: counts.owners, insider_trades: counts.insiders, sales_by_part: counts.parts, debt_due: counts.debt, filings: counts.reports, own_forecasts: counts.forecasts ?? null },
        up_to: shared.ages, first_years: "Statements start in 2007 to 2010, when the SEC began to ask for figures that a program can read.",
        not_here: ["Share prices and anything worked out from them, such as P/E or market value", "Analysts' estimates", "News articles", "Years before 2007", "Companies that don't report to the SEC", "Trades of members of Congress"],
        source: "BullArrow", files_made: { statements: all.made, rest: shared.made },
    };
}

// ---------------------------------------------------------------- the questions, as programs see them

const COMPANY = { type: "string", description: "Ticker, name, former name or SEC number (CIK), such as NKE, Nike or 320187" }, COUNT = (usual, most) => ({ type: "integer", minimum: 1, maximum: most, description: `How many, newest first. Usually ${usual}` });
const VIEW = {
    period: { type: "string", enum: ["year", "quarter"], description: "Usually year" }, count: { type: "integer", minimum: 1, maximum: MOST_PERIODS, description: "How many periods, newest first. Usually 5 years or 8 quarters. The past 12 months come on top where they aren't a full year" },
    as_of: { type: "string", format: "date", description: "Only what had been filed by this day, such as 2021-03-01. For tests of the past without hindsight" },
    figures: { type: "string", enum: ["now", "first"], description: "now: as the newest reports give them. first: as each period's own report gave them. Usually now" },
};
const tool = (run, description, properties, required = []) => ({ run, description, inputSchema: { type: "object", properties, required, additionalProperties: false } });

export const TOOLS = {
    find_company: tool(find, "Find a company by name, ticker or former name, including companies that went bankrupt, were bought or left their exchange.", { search: { type: "string", description: "What to look for" }, count: COUNT(8, 25) }, ["search"]),
    statement: tool(statement, "A company's income statement, balance sheet and cash flow by year or quarter, each period with its filing day and a link to the report. Can show what was known on any past day.", { company: COMPANY, statement: { type: "string", enum: ["income", "balance", "cash", "all"], description: "Usually all" }, ...VIEW }, ["company"]),
    figures: tool(figures, `Chosen figures and ratios of up to ${MOST_AT_ONCE} companies side by side, over years or quarters. Can show what was known on any past day.`, { companies: { type: "array", items: { type: "string" }, minItems: 1, maxItems: MOST_AT_ONCE, description: "Tickers, names or SEC numbers" }, names: { type: "array", items: { type: "string", enum: NAMES }, minItems: 1, description: "Which figures" }, ...VIEW }, ["companies", "names"]),
    what_changed: tool(changes, "Yearly figures of a company that a later report changed by more than 1%: the first figure, the one now, the day and the report.", { company: COMPANY, count: COUNT(30, MOST_ROWS) }, ["company"]),
    sales_by_part: tool(salesByPart, "What a company sells and where: revenue by product, business and place in its newest year, with the year before.", { company: COMPANY }, ["company"]),
    debt_due: tool(debt, "In which years a company's loans and bonds come due, and the cash it had.", { company: COMPANY }, ["company"]),
    insider_trades: tool(insiders, "What a company's directors and officers bought and sold on the open market in the past six months.", { company: COMPANY, kind: { type: "string", enum: ["buy", "sale"] }, since: { type: "string", format: "date" }, count: COUNT(30, MOST_ROWS) }, ["company"]),
    big_investors: tool(owners, "The ten largest investors that report owning a company's shares, with their share of the company in up to eight past quarters.", { company: COMPANY, count: COUNT(4, 8) }, ["company"]),
    filings: tool(filings, "A company's reports to the SEC with links, and what its latest announcements were about.", { company: COMPANY, kind: { type: "string", enum: ["annual", "quarterly", "release", "news"] }, since: { type: "string", format: "date" }, count: COUNT(20, MOST_ROWS) }, ["company"]),
    own_forecasts: tool(forecasts, "What a company itself forecast, and what came of it.", { company: COMPANY }, ["company"]),
    search_by_figures: tool(screen, "Companies whose newest year fits rules, such as revenue > 1B and operating_margin >= 20%.", { rules: { type: "array", items: { type: "string" }, minItems: 1, maxItems: 12, description: `Each is a name, a sign and a number: ${Object.keys(RULES).join(", ")}` }, sort: { type: "string", enum: Object.keys(RULES) }, gone: { type: "boolean", description: "Also companies that are no longer listed. Usually false" }, count: COUNT(25, MOST_ROWS) }, ["rules"]),
    after_a_warning: tool(outcomes, "How often companies that gave the SEC a warning, such as a late report or broken debt terms, went bankrupt within two years.", { companies: { type: "string", enum: ["all", "smaller", "large"], description: "Usually all" } }),
    treasury_rates: tool(rates, "What the US government pays to borrow for 3 months to 30 years, since 1990.", { since: { type: "string", format: "date" }, until: { type: "string", format: "date" }, count: COUNT(12, 600) }),
    coverage: tool(coverage, "How many companies and years are in here, how new everything is, and what is missing.", {}),
};

/** {status, body} for a question. Whoever calls this has checked who asks. */
export async function answer(env, name, asked = {}) {
    const one = Object.hasOwn(TOOLS, name) ? TOOLS[name] : null;
    if (!one) return { status: 404, body: { error: `There is no question called ${String(name).slice(0, 40)}. All: ${Object.keys(TOOLS).join(", ")}.` } };
    const known = one.inputSchema.properties, wrong = Object.keys(asked).filter((key) => !Object.hasOwn(known, key) && !(name === "figures" && key === "company"));
    if (wrong.length) return { status: 400, body: { error: `${name} doesn't take ${wrong.join(", ").slice(0, 100)}. It takes: ${Object.keys(known).join(", ") || "nothing"}.` } };
    const lacking = one.inputSchema.required.filter((key) => asked[key] === undefined && !(name === "figures" && key === "companies" && asked.company));
    if (lacking.length) return { status: 400, body: { error: `${name} needs ${lacking.join(", ")}: ${known[lacking[0]].description}.` } };
    try {
        return { status: 200, body: await one.run(env, asked) };
    } catch (error) {
        if (error instanceof Asked) return { status: 400, body: { error: error.message } };
        console.error(`Data service, ${name}: ${error.message}`);
        return { status: 503, body: { error: "That didn't work. Try again in a moment." } };
    }
}
