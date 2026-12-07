# -*- coding: utf-8 -*-
"""Rebuilds the footer link row on every page, with the Price Tracker link.

The row is rebuilt from the page's own labels (so translated footers stay
translated) in a fixed order:

    About | Blog | Contact | Privacy Policy | Terms | Price Tracker

This also repairs anchors damaged by an earlier version of this pass, keeps one
tracker link per page, and drops the old Site Map link (sitemap.xml stays in the
repo, it is just no longer a footer link). Relative prefixes are taken from the
page's own about link, so language trees and the recipes folders keep working.

    python tools/fix_tracker_paths.py
"""

import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {".git", "tools", "i18n", "js", "css", "images"}
STYLE = "color: var(--accent-color); margin: 0 10px; text-decoration: none;"
ORDER = ["about", "blog", "contact", "privacy", "terms", "pricetracker"]
FALLBACK = {
    "about": "About", "blog": "Blog", "contact": "Contact", "privacy": "Privacy Policy",
    "terms": "Terms", "pricetracker": "Price Tracker",
}
TRACKER_LABELS = {
    "ar": "متابعة الأسعار", "de": "Preisverfolgung", "es": "Seguimiento de precios",
    "fr": "Suivi des prix", "it": "Monitoraggio prezzi", "ja": "価格トラッカー",
    "ko": "가격 추적기", "nl": "Prijsmonitor", "pt": "Acompanhamento de preços",
}
ANCHOR_RE = re.compile(r'<a\s+href="([^"]+)"[^>]*>([^<]*)</a>', re.S)
TRACKER_RE = re.compile(r'[ \t]*<a href="[^"]*pricetracker\.html"[^>]*>[^<]*</a>[ \t]*\|?[ \t]*\r?\n?')


def pages():
    for base, dirs, names in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for name in names:
            if name.lower().endswith(".html"):
                yield os.path.join(base, name)


def main():
    changed = 0
    for path in pages():
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        parts = rel.split("/")
        lang = parts[0] if len(parts) > 1 else "en"

        with open(path, encoding="utf-8", newline="") as handle:
            text = handle.read()
        original = text

        footer_start = text.rfind("<footer")
        footer_end = text.find("</footer>", footer_start)
        if footer_start == -1 or footer_end == -1:
            continue
        footer = text[footer_start:footer_end]

        labels = {}
        prefix = None
        for href, label in ANCHOR_RE.findall(footer):
            name = href.rsplit("/", 1)[-1]
            key = name[:-5] if name.endswith(".html") else name.split(".")[0]
            if key in FALLBACK:
                labels.setdefault(key, label.strip())
                if key == "about":
                    prefix = href[: -len("about.html")]
        if prefix is None:
            prefix = "../" if "recipes" in parts[:-1] else ""


        nav_label = re.search(r'<a class="nav-link nav-price[^"]*"[^>]*>([^<]*)</a>', text)
        if nav_label:
            labels["pricetracker"] = nav_label.group(1).strip()
        labels.setdefault("pricetracker", TRACKER_LABELS.get(lang, FALLBACK["pricetracker"]))

        links = []
        for index, key in enumerate(ORDER):
            file = key + ".html"
            label = labels.get(key) or FALLBACK[key]
            separator = "" if index == len(ORDER) - 1 else " |"
            links.append('            <a href="%s%s" style="%s">%s</a>%s'
                         % (prefix, file, STYLE, label, separator))
        row = ('        <div style="margin-top: 15px; font-size: 0.9rem;">\n'
               + "\n".join(links) + "\n        </div>")

        # drop every tracker anchor inside the footer (including strays left
        # outside the row) and add exactly one back in the rebuilt row
        footer = TRACKER_RE.sub("", footer)

        row_start = footer.find('<div style="margin-top: 15px;')
        if row_start != -1 and footer.find("</div>", row_start) != -1:
            row_end = footer.find("</div>", row_start) + len("</div>")
            indent_start = row_start
            while indent_start > 0 and footer[indent_start - 1] in " \t":
                indent_start -= 1
            footer = footer[:indent_start] + row + footer[row_end:]
        else:
            end_p = footer.find("</p>")
            if end_p == -1:
                continue
            footer = footer[:end_p + 4] + "\n" + row + footer[end_p + 4:]

        text = text[:footer_start] + footer + text[footer_end:]
        # only anchors are rewritten: matching every href also caught the
        # absolute <link rel="canonical"> in the head and made it relative
        text = re.sub(r'(<a\b[^>]*?\bhref=")(?:[^"]*?)pricetracker\.html"',
                      lambda m: m.group(1) + prefix + 'pricetracker.html"',
                      text, flags=re.I)

        if text != original:
            with open(path, "w", encoding="utf-8", newline="") as handle:
                handle.write(text)
            changed += 1

    print("footer rows rebuilt on %d pages" % changed)


if __name__ == "__main__":
    main()
