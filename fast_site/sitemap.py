"""Tells search engines which pages there are. The last step of .github/workflows/cloudflare.yml, once all parts are together.

    python3 fast_site/sitemap.py site

A page counts if it names its own address and doesn't ask to be left out. While all of them ask for that, there is no
sitemap.xml. robots.txt never keeps anyone from reading a page, or they would never see that it asks to be left out.
"""

import html
import re
import sys
from pathlib import Path

MOST = 50_000  # in one file, by the rules of sitemaps.org
HEAD = 8_000  # letters at the start of a page, well past the lines that are looked for
ADDRESS = re.compile(r'<link rel="canonical" href="([^"]+)">')


def addresses(site):
    found = []
    for path in site.rglob("*.html"):
        with path.open(encoding="utf-8") as file:
            head = file.read(HEAD).partition("<style>")[0]
        if (address := ADDRESS.search(head)) and 'content="noindex"' not in head:
            found.append(html.unescape(address[1]))
    return sorted(set(found))


def main(site):
    found = addresses(site)
    if len(found) > MOST:
        sys.exit(f"{len(found)} pages are too many for one sitemap")
    lines = ["User-agent: *", "Allow: /"]
    if found:
        rows = "\n".join(f"<url><loc>{html.escape(address)}</loc></url>" for address in found)
        (site / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{rows}\n</urlset>\n', encoding="utf-8")
        lines += ["", f"Sitemap: {'/'.join(found[0].split('/')[:3])}/sitemap.xml"]
    (site / "robots.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(found)} pages for search engines")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
