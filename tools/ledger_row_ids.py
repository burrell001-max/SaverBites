# -*- coding: utf-8 -*-
"""Gives every ledger row a permanent id, so a tracker note can link to it.

Each row of the audit table that carries the TOTAL COST column gets
`id="ledger-<row label>"`, derived from the label the page prints. That is the
same id prices.json records for the price it took from the row, so the tracker's
provenance note opens the audit at the exact row it cites instead of the top of
the page. The id is recomputed from the label on every run, so a rewritten row
keeps a matching anchor rather than a stale one, and a whole rebuild leaves the
pages unchanged. tools/prerender.py copies the ids into the translated pages
when it rebuilds them from these files.

The walk covers every page tools/audit.py prices a ledger on: the root pages
and the recipes/ copies. An unfilled template (`$[` placeholders) is skipped
just as the audit skips it, so the two never disagree about which rows exist.

Run from anywhere:  python tools/ledger_row_ids.py
"""

import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from price_audit import MONEY, ledger_row_id  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ROW_RE = re.compile(r"<tr\b([^>]*)>(.*?)</tr>", re.S)
CELL_RE = re.compile(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", re.S)
ID_ATTR_RE = re.compile(r"\s+id\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s>]+)", re.I)


def row_label(inner, money_cell=3):
    """The label of a priced data row, or None for a header or a short row."""
    cells = CELL_RE.findall(inner)
    if len(cells) <= money_cell:
        return None
    plain = [re.sub(r"<[^>]+>", "", cell).strip() for cell in cells]
    if not MONEY.search(plain[money_cell]):
        return None
    return plain[0]


def with_ids(text, page):
    """The page text with an id on every ledger row, plus the row count."""
    five = False
    if "TOTAL COST" in text:
        start = text.find("TOTAL COST")
        table_start = text.rfind("<table", 0, start)
        table_end = text.find("</table>", start)
    elif 'data-sb-audit="5col"' in text:
        five = True
        anchor = text.find('data-sb-audit="5col"')
        table_start = text.rfind("<table", 0, anchor)
        table_end = text.find("</table>", anchor)
    else:
        return text, 0
    if table_start == -1 or table_end == -1:
        return text, 0

    seen = {}
    count = 0

    def add(match):
        nonlocal count
        attrs, inner = match.group(1), match.group(2)
        label = row_label(inner, 4 if five else 3)
        if label is None:
            return match.group(0)
        anchor = ledger_row_id(label)
        if anchor in seen:
            sys.exit("%s: %r and %r share the id %r"
                     % (page, seen[anchor], label, anchor))
        seen[anchor] = label
        count += 1
        return '<tr%s id="%s">%s</tr>' % (ID_ATTR_RE.sub("", attrs), anchor, inner)

    table = ROW_RE.sub(add, text[table_start:table_end])
    return text[:table_start] + table + text[table_end:], count


def main():
    rows = 0
    pages = 0
    paths = sorted(glob.glob(os.path.join(ROOT, "*.html")))
    paths += sorted(glob.glob(os.path.join(ROOT, "recipes", "*.html")))
    for path in paths:
        name = os.path.relpath(path, ROOT).replace(os.sep, "/")
        with open(path, encoding="utf-8", newline="") as handle:
            text = handle.read()
        if "$[" in text:
            continue  # unfilled template: the audit skips it too
        updated, count = with_ids(text, name)
        if not count:
            continue
        rows += count
        pages += 1
        if updated != text:
            with open(path, "w", encoding="utf-8", newline="") as handle:
                handle.write(updated)
    print("ledger row ids: %d rows on %d pages" % (rows, pages))


if __name__ == "__main__":
    main()
