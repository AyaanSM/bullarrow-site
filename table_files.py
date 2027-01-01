"""One table of a company as an Excel workbook, for visitors with an account.

The builder of bullarrow.com keeps every table of a company in one pack, which is on no page and can't be opened by its address. tables.js hands
out one table at a time to somebody who is signed in, and counts them. The Streamlit site can't count, so it has no such button.

    a pack:    the length of what follows (4 bytes), {id: {name, at, size}} as JSON, and the workbooks one after another
"""

import html
import io
import json
import re
import zipfile

import members

KEEP = None  # build.py sets it: KEEP(ticker, {id: (file name, workbook)})
LABEL = "Download for Excel"
SOURCE = "Source: the company's own reports to the SEC, put in order by BullArrow. A blank cell means that the figure isn't stated or couldn't be read. It is never a zero. Figures in italics are worked out from others. Not investment advice."


def button(ticker, table, extra=""):
    """What draws the table with this id at a press, and the way to an account for others. Nothing where no pack is made."""
    if not members.IN_FILES:
        return ""
    of, table = html.escape(ticker), html.escape(table)
    return (f'<div class="tb-get {extra}">' + members.html_for(
        f'<button type="button" class="button" data-of="{of}" data-table="{table}">{LABEL}</button>',
        f'<a class="button" href="/account" target="_self" title="An account is free">{LABEL}</a>') + "</div>")


def timeless(workbook):
    """The workbook without the time it was made: the same figures then give the same file, which isn't sent to the servers again every night."""
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(workbook)) as old, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as new:
        for name in old.namelist():
            content = old.read(name)
            if name == "docProps/core.xml":
                content = re.sub(rb"<dcterms:(created|modified)\b.*?</dcterms:\1>", b"", content)
            new.writestr(zipfile.ZipInfo(name), content, zipfile.ZIP_DEFLATED)
    return out.getvalue()


def pack(files):
    about, body = {}, b""
    for key, (name, content) in files.items():
        content = timeless(content)
        about[key] = {"name": name, "at": len(body), "size": len(content)}
        body += content
    head = json.dumps(about, separators=(",", ":")).encode()
    return len(head).to_bytes(4, "little") + head + body


def workbook(company, title, unit, sheets):
    """sheets is {name: (heads, links, groups)}: heads are the columns' names, links the reports' addresses or None, and groups [(title, [(label, meaning, values, format, strong, italics)])]."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font
    from openpyxl.utils import get_column_letter

    book = Workbook()
    book.remove(book.active)
    for name, (heads, links, groups) in sheets.items():
        sheet = book.create_sheet(name)
        sheet.append([company])
        sheet.append([f"{title}, {unit}"])
        sheet.append([name, *heads])
        sheet["A1"].font = Font(bold=True, size=14)
        for cell in sheet[3]:
            cell.font, cell.alignment = Font(bold=True), Alignment(horizontal="left" if cell.column == 1 else "right")
        sheet.append(["Report at the SEC", *("Open" if link else None for link in links)])
        for cell, link in zip(sheet[4][1:], links):
            cell.alignment = Alignment(horizontal="right")
            if link:
                cell.hyperlink, cell.font = link, Font(underline="single", color="0563C1")
        for part, lines in groups:
            if part:
                sheet.append([part])
                sheet.cell(sheet.max_row, 1).font = Font(bold=True)
            for label, meaning, values, form, strong, italics in lines:
                sheet.append([f"{label} ({meaning})" if meaning else label, *(value if value == value else None for value in values)])
                for cell, italic in zip(sheet[sheet.max_row], [False, *(italics or [False] * len(values))]):
                    cell.font = Font(bold=strong, italic=italic)
                    if cell.column > 1:
                        cell.number_format = form
        sheet.append([])
        sheet.append([SOURCE])
        sheet.cell(sheet.max_row, 1).font = Font(italic=True, color="666666")
        sheet.freeze_panes = "B4"
        sheet.column_dimensions["A"].width = 52
        for column in range(2, len(heads) + 2):
            sheet.column_dimensions[get_column_letter(column)].width = 13
    file = io.BytesIO()
    book.save(file)
    return file.getvalue()
