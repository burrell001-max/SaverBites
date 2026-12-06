# -*- coding: utf-8 -*-
"""Put a visible publish date on every guide and on the blog index cards.

The date comes from each page's own Article/WebPage JSON-LD, so the visible
date and the structured data can never disagree. Dates are written ISO-style
(2026-08-05): unambiguous in every language the site publishes.
"""

import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

META_RE = re.compile(
    r'<div class="post-meta">SAVERBITES\s*(?:&middot;|\u00b7)\s*(\d+) MIN READ</div>'
)
DATE_RE = re.compile(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})"')


def page_date(path):
    with open(path, encoding="utf-8") as handle:
        match = DATE_RE.search(handle.read())
    return match.group(1) if match else None


def date_posts():
    changed = 0
    for path in sorted(glob.glob(os.path.join(ROOT, "*.html"))):
        with open(path, encoding="utf-8", newline="") as handle:
            text = handle.read()
        if 'class="post-meta"' not in text:
            continue
        date = page_date(path)
        if not date:
            print("  no date in", os.path.basename(path))
            continue

        def replace(match):
            return (
                '<div class="post-meta">SAVERBITES &middot; '
                '<time datetime="%s">%s</time> &middot; %s MIN READ</div>'
                % (date, date, match.group(1))
            )

        new_text, count = META_RE.subn(replace, text)
        if count and new_text != text:
            with open(path, "w", encoding="utf-8", newline="") as handle:
                handle.write(new_text)
            changed += 1
    print("guide pages stamped:", changed)


def date_cards():
    path = os.path.join(ROOT, "blog.html")
    with open(path, encoding="utf-8", newline="") as handle:
        text = handle.read()
    if '<time class="blog-date"' in text:
        print("blog cards already dated")
        return

    cache = {}

    def stamp(match):
        category = match.group(0)
        tail = text[match.end():match.end() + 600]
        href = re.search(r'<h3 class="blog-title"><a href="([^"]+)"', tail)
        if not href:
            return category
        target = os.path.join(ROOT, href.group(1))
        if not os.path.exists(target):
            return category
        if target not in cache:
            cache[target] = page_date(target)
        date = cache[target]
        if not date:
            return category
        return (
            '%s\n                    <time class="blog-date" datetime="%s">%s</time>'
            % (category, date, date)
        )

    text, count = re.subn(r'<span class="blog-category">[^<]*</span>', stamp, text)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)
    print("blog cards stamped:", count)


if __name__ == "__main__":
    date_posts()
    date_cards()
