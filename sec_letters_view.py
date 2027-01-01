"""What the SEC Asked on stock pages: its newest questions about the company's reports, the way to the letters and answers, and what followed at
other companies. Only drawing happens here. sec_letters.py has the rules, docs/sec-letters.md the counts and limits."""

import functools
import gzip
import html
import json
from pathlib import Path

import pandas as pd
import streamlit as st

import sec_letters as rules

FILE = Path(__file__).resolve().parent / ".cache" / "sec-letters-by-company" / "letters.json.gz"  # private: see build_sec_letters.py
# Of 100 companies, how many said within two years that past accounts were wrong: (after a letter, companies without one, after three letters or more)
AFTER = (3, 3, 5)
FILING = "https://www.sec.gov/Archives/edgar/data/{cik}/{folder}/{number}-index.htm"


@functools.cache
def load():
    """{ticker: [review, ...]}, newest first. Empty without the file, as in a visitor's browser."""
    return json.loads(gzip.decompress(FILE.read_bytes()))["companies"] if FILE.exists() else {}


def of(ticker):
    return load().get(ticker, [])


def day_name(day):
    day = pd.Timestamp(day)
    return f"{day:%B} {day.day}, {day.year}"


def link(path):
    """The page of a filing at the SEC, from its address in the SEC's lists. It leads to the letter as a PDF."""
    *_, cik, name = path.split("/")
    number = name.removesuffix(".txt")
    return FILING.format(cik=cik, folder=number.replace("-", ""), number=number)


def headline(name, review):
    """What the newest review was about, in one sentence."""
    count, topics = review["questions"], [rules.TOPICS[key][1] for key in review["topics"][:2]]
    about = f", {'mostly ' if len(review['topics']) > 2 else ''}about {rules.join(topics)}" if topics else ""
    return f"In {review['first'][:4]}, the SEC asked {name} {'one question' if count == 1 else f'{count} questions'} on its reports{about}."


def _how(review):
    letters = review["letters"]
    when = f"One letter on {day_name(review['first'])}." if letters == 1 else f"{letters} letters from {day_name(review['first'])} to {day_name(review['last'])}."
    return f"{when} {'The SEC ended its review on ' + day_name(review['done']) + '.' if review['done'] else 'We found no letter that ends the review.'}"


def _question(key, text, first):
    """A question under its matter. Only the first one of a matter says why it is asked."""
    name, _, why, _ = rules.TOPICS[key] if key else (rules.OTHER, "", "", "")
    return f"<li><b>{html.escape(name)}</b>{f'<span>{html.escape(why)}</span>' if first and why else ''}<q>{html.escape(text)}</q></li>"


def in_order(asked):
    """[(topic, question, is the first of its topic)]: first one question of each matter, then the others. Those that fit no matter come last."""
    seen, first, others = set(), [], []
    for key, text in asked:
        (others if key in seen else first).append((key, text, key not in seen))
        seen.add(key)
    return sorted(first, key=lambda one: not one[0]) + others


def draw(ticker, name, c):
    """The block's content. of(ticker) says if there is any."""
    newest, *older = of(ticker)
    asked = [_question(*one) for one in in_order([one for _, _, part in newest["asked"] for one in part])]
    papers = sorted([(day, "Letter", path) for day, path, _ in newest["asked"]] + [(day, "Answer", path) for day, path in newest["answers"]])
    links = "".join(f'<li><a href="{link(path)}" target="_blank" rel="noopener">{kind}, {pd.Timestamp(day):%b} {pd.Timestamp(day).day}, {day[:4]}</a></li>' for day, kind, path in papers)
    past = "".join(f"<li><span>{review['first'][:4]}</span>{'1 question' if review['questions'] == 1 else str(review['questions']) + ' questions'}"
                   f"{' about ' + rules.join([rules.TOPICS[key][1] for key in review['topics'][:2]]) if review['topics'] else ''}</li>" for review in older[:4])
    after, others, long = AFTER
    st.html(f"""<style>
.sq p, .sq ul {{margin: 0; padding: 0;}} .sq ul {{list-style: none;}} .sq {{color: {c["ink"]}; font-size: var(--text); line-height: 1.5;}}
.sq .sq-say {{font-size: var(--block-title); font-weight: 600; line-height: 1.45; max-width: 46rem;}} .sq .sq-how {{margin: .25rem 0 .6rem; color: {c["muted"]};}}
.sq .sq-asked li {{margin: 0; padding: .8rem 0; border-top: 1px solid {c["line"]}; max-width: 54rem;}} .sq .sq-asked b {{display: block; font-weight: 600;}} .sq .sq-asked span {{display: block;}} .sq q {{color: {c["muted"]};}}
.sq summary {{cursor: pointer; min-height: 2.75rem; line-height: 2.75rem; font-weight: 500; color: {c["link"]}; border-top: 1px solid {c["line"]}; max-width: 54rem;}} .sq h4 {{margin: 1.1rem 0 .3rem; padding: 0; font-size: var(--text); font-weight: 600;}}
.sq .sq-papers {{display: flex; flex-wrap: wrap; gap: .1rem 1.4rem;}} .sq .sq-papers li {{margin: 0;}} .sq .sq-papers a {{display: inline-block; min-height: 2.4rem; line-height: 2.4rem; color: {c["link"]};}}
.sq .sq-past li {{margin: 0; padding: .3rem 0;}} .sq .sq-past span {{display: inline-block; width: 3.6rem; color: {c["muted"]};}}
.sq .sq-means {{max-width: 46rem; margin: .8rem 0 1.1rem !important; padding: .8rem 1rem !important; border-radius: 12px; background: {c["tint"]};}}
</style><div class="sq"><p class="sq-say">{html.escape(headline(name, newest))}</p><p class="sq-how">{_how(newest)}</p>
<p class="sq-means"><b>Is a letter a bad sign? Rarely.</b> Of 100 companies that got one, {after} said within two years that past accounts were wrong. Of 100 without one it was also {others}. After three letters
or more it was {long}, so a long exchange deserves a closer look.</p>
<details class="sq-all"><summary>{"See the Question and the Letters" if len(asked) == 1 else f"See the {len(asked)} Questions and the Letters" if asked else "See the Letters"}</summary>
<div class="sq-asked"><ul>{"".join(asked)}</ul></div>
<h4>Read Them at the SEC</h4><ul class="sq-papers">{links}</ul>{f'<h4>Earlier Reviews</h4><ul class="sq-past">{past}</ul>' if past else ""}</details>
</div>""")
