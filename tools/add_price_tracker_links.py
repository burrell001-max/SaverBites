# -*- coding: utf-8 -*-
"""Adds the Price Tracker link to the header nav and footer of every page.

The site has no includes: header and footer are inline on each page, so this
pass edits the existing markup in place (English and all nine language trees)
and leaves everything else alone. It is idempotent -- a page that already
carries class="nav-price" is skipped.

    python tools/add_price_tracker_links.py
    python tools/prerender.py
"""

import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {".git", "tools", "i18n", "js", "css", "images"}

LABELS = {
    "en": "Price Tracker",
    "es": "Seguimiento de precios",
    "fr": "Suivi des prix",
    "de": "Preisverfolgung",
    "pt": "Acompanhamento de preços",
    "it": "Monitoraggio prezzi",
    "nl": "Prijsmonitor",
    "ja": "価格トラッカー",
    "ko": "가격 추적기",
    "ar": "متابعة الأسعار",
}

GUIDE_RE = re.compile(r'<a class="nav-link nav-guide[^"]*"[^>]*>[^<]*</a>')
LANG_RE = re.compile(r'<html[^>]*\blang="([^"]+)"')


def pages():
    found = []
    for base, dirs, names in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for name in names:
            if name.lower().endswith(".html"):
                found.append(os.path.join(base, name))
    return sorted(found)


def main():
    updated = 0
    headers = 0
    footers = 0

    for path in pages():
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        # a language page links to its own copy beside it; only the recipes
        # trees (English and per-language) need to step up one directory
        prefix = "../" if rel.split("/")[-2:-1] == ["recipes"] else ""
        name = os.path.basename(path)

        with open(path, encoding="utf-8", newline="") as handle:
            text = handle.read()
        original = text

        lang_match = LANG_RE.search(text)
        lang = (lang_match.group(1) if lang_match else "en").split("-")[0]
        label = LABELS.get(lang, LABELS["en"])
        active = " active" if name == "pricetracker.html" else ""

        if 'class="nav-link nav-price' not in text:
            link = ('<a class="nav-link nav-price%s" href="%spricetracker.html">%s</a>'
                    % (active, prefix, label))
            text, count = GUIDE_RE.subn(lambda m: m.group(0) + "\n                    " + link, text, count=1)
            headers += count

        footer_start = text.rfind("<footer")
        footer_end = text.find("</footer>", footer_start)
        if footer_start != -1 and footer_end != -1:
            footer = text[footer_start:footer_end]
            if not re.search(r'href="[^"]*pricetracker\.html"', footer):
                anchor = ('<a href="%spricetracker.html" style="color: var(--accent-color); '
                          'margin: 0 10px; text-decoration: none;">%s</a>' % (prefix, label))
                new_footer, count = re.subn(
                    r'(?m)^(?P<indent>[ \t]*)<a href="%sterms\.html"[^>]*>[^<]*</a>' % re.escape(prefix),
                    lambda m: m.group(0) + " |\n" + m.group("indent") + anchor,
                    footer, count=1)
                if count:
                    text = text[:footer_start] + new_footer + text[footer_end:]
                    footers += count

        if text != original:
            with open(path, "w", encoding="utf-8", newline="") as handle:
                handle.write(text)
            updated += 1

    print("pricetracker links: %d pages updated (header %d, footer %d)"
          % (updated, headers, footers))


if __name__ == "__main__":
    main()
