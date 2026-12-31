import binascii

import pytest

letters = pytest.importorskip("fetch_sec_letters", reason="needs pypdf, which only the job installs")

LIST = """Form Type   Company Name   CIK   Date Filed  File Name
UPLOAD      GoPro, Inc.                                                   1500435     2024-04-10  edgar/data/1500435/0000000000-24-003888.txt
CORRESP     GoPro, Inc.                                                   1500435     20240507    edgar/data/1500435/0001500435-24-000083.txt
UPLOAD/A    Other                                                         5           2024-04-10  edgar/data/5/1.txt
"""


def test_the_list():
    assert letters.in_list(LIST) == [("UPLOAD", "GoPro, Inc.", 1500435, "2024-04-10", "edgar/data/1500435/0000000000-24-003888.txt"), ("CORRESP", "GoPro, Inc.", 1500435, "2024-05-07", "edgar/data/1500435/0001500435-24-000083.txt")]


def test_an_attached_file_comes_out_as_it_went_in():
    content = bytes(range(256)) * 3 + b"!"
    lines = "".join(binascii.b2a_uu(content[at:at + 45]).decode() for at in range(0, len(content), 45))
    assert letters.attached(f"\nbegin 644 filename1.pdf\n{lines}`\nend\n") == content
    cut = "\n".join(line.rstrip() for line in lines.splitlines())
    assert letters.attached(f"begin 644 filename1.pdf\n{cut}\n`\nend") == content, "blanks at the end of a line were lost"
    assert letters.attached("begin 644 a.pdf\n" + "\n".join(line + "X" for line in lines.splitlines()) + "\n`\nend") == content
    assert letters.attached("begin 644 a.pdf\n!(0AB\n`\nend") == b"!", "the last two letters say nothing"


def test_the_text_is_taken_where_there_is_one():
    filing = "<SEC-DOCUMENT><DOCUMENT><TYPE>UPLOAD<FILENAME>filename2.txt<TEXT>United States &amp; more\n\n  Dear   Mr. Woodman</TEXT></DOCUMENT>"
    assert letters.text_of(filing) == "United States & more\n\n Dear Mr. Woodman"
