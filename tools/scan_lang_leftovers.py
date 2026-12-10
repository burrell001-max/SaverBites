# -*- coding: utf-8 -*-
"""Report English text left inside the pre-rendered language pages.

Walks every translated /<lang>/ page, pulls the visible text plus the
translatable attributes, and flags the pages that still hold English
function words. English markers are common enough in real English prose and
rare enough in the other nine languages that a handful of hits is a reliable
signal of an untranslated string.

Run from anywhere:  python tools/scan_lang_leftovers.py [lang ...]
"""

import html as html_lib
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LANGS = ["es", "fr", "de", "pt", "it", "nl", "ja", "ko", "ar"]

MARKERS = {
    "the", "and", "with", "your", "this", "that", "from", "for", "but",
    "our", "you", "will", "are", "not", "all", "more", "was", "have",
    "can", "each", "when", "what", "how", "into", "than", "them", "they",
}

TAG_RE = re.compile(r"<(script|style)\b.*?</\1>", re.S | re.I)
TEXT_RE = re.compile(r">([^<>]+)<")
ATTR_RE = re.compile(r'(?:title|alt|aria-label|content|placeholder)="([^"]*)"')


def sample_text(path):
    raw = path.read_text(encoding="utf-8", errors="replace")
    raw = TAG_RE.sub(" ", raw)
    body = " ".join(TEXT_RE.findall(raw))
    body += " " + " ".join(ATTR_RE.findall(raw))
    return html_lib.unescape(body)


def english_hits(text):
    words = re.findall(r"[A-Za-z']+", text.lower())
    hits = [w for w in words if w in MARKERS]
    return hits


def main():
    wants = sys.argv[1:] or LANGS
    total = 0
    for lang in wants:
        pages = sorted((ROOT / lang).glob("*.html")) + sorted((ROOT / lang / "recipes").glob("*.html"))
        flagged = []
        for page in pages:
            text = sample_text(page)
            hits = english_hits(text)
            if len(hits) >= 3:
                flagged.append((page, hits))
        total += len(flagged)
        print("%s: %d pages, %d with English leftovers" % (lang, len(pages), len(flagged)))
        for page, hits in flagged[:20]:
            rel = page.relative_to(ROOT).as_posix()
            print("   %s  (%d hits: %s)" % (rel, len(hits), ", ".join(sorted(set(hits))[:8])))
    print("total flagged pages: %d" % total)


if __name__ == "__main__":
    main()
