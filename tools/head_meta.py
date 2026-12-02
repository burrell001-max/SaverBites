# -*- coding: utf-8 -*-
"""Adds canonical + meta description + Open Graph/Twitter tags to every page
that does not already have them, using the page's own title and first
plain paragraph. Existing tags are never duplicated or removed."""

import html
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://burrell001-max.github.io/SaverBites/"
SKIP_DIRS = {".git", "tools", "i18n", "js", "css", "images", "fonts", "ai"}


def read(path):
    with open(path, "r", encoding="utf-8", newline="") as handle:
        return handle.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def page_files():
    found = []
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        depth = os.path.relpath(base, ROOT).replace("\\", "/")
        if depth.count("/") >= 1:
            continue
        for name in files:
            if name.lower().endswith(".html"):
                found.append(os.path.join(base, name))
    return sorted(found)


def page_url(path):
    rel = os.path.relpath(path, ROOT).replace("\\", "/")
    return SITE + rel


def plain_description(text):
    for match in re.finditer(r"<p[^>]*>(.*?)</p>", text, re.S):
        inner = match.group(1)
        if "<" in inner:
            continue
        candidate = html.unescape(re.sub(r"\s+", " ", inner)).strip()
        if 60 <= len(candidate) <= 400:
            if len(candidate) > 158:
                candidate = candidate[:155].rsplit(" ", 1)[0].rstrip(",.;:") + "\u2026"
            return candidate
    return ""


def main():
    updated = 0
    for path in page_files():
        text = read(path)
        original = text
        title_match = re.search(r"<title>(.*?)</title>", text, re.S)
        if not title_match:
            continue
        title = html.unescape(re.sub(r"\s+", " ", title_match.group(1))).strip()

        is_article = ("/recipes/" in path.replace("\\", "/")
                      or bool(re.match(r"^(post-|guide-|\d+-|blog-|[a-z-]*audit)", os.path.basename(path)))
                      or "Article" in text or "\"Recipe\"" in text)
        og_type = "article" if is_article else "website"
        url = page_url(path)

        tags = []
        if not re.search(r'<link[^>]+rel=["\']canonical["\']', text, re.I):
            tags.append('<link rel="canonical" href="%s">' % url)
        if not re.search(r'<meta[^>]+name=["\']description["\']', text, re.I):
            desc = plain_description(text)
            if desc:
                tags.append('<meta name="description" content="%s">' % desc.replace('"', "&quot;"))
        if not re.search(r'property=["\']og:title["\']', text, re.I):
            tags.append('<meta property="og:title" content="%s">' % title.replace('"', "&quot;"))
            tags.append('<meta property="og:type" content="%s">' % og_type)
            tags.append('<meta property="og:site_name" content="SaverBites">')
            desc = plain_description(text)
            if desc:
                tags.append('<meta property="og:description" content="%s">' % desc.replace('"', "&quot;"))
            tags.append('<meta property="og:url" content="%s">' % url)
        if not re.search(r'name=["\']twitter:card["\']', text, re.I):
            tags.append('<meta name="twitter:card" content="summary">')
            tags.append('<meta name="twitter:title" content="%s">' % title.replace('"', "&quot;"))

        if not tags:
            continue

        newline = "\r\n" if "\r\n" in text else "\n"
        block = newline + newline.join("    " + tag for tag in tags)
        text = text[:title_match.end()] + block + text[title_match.end():]
        if text != original:
            write(path, text)
            updated += 1

    print("pages with new head metadata:", updated)


if __name__ == "__main__":
    main()
