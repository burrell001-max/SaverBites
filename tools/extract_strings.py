# -*- coding: utf-8 -*-
"""Extracts every user-visible English string from the site into i18n/_source.json."""

import json
import os
import re
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {".git", "tools", "i18n", "js", "css", "images", "fonts", "ai",
             "es", "fr", "de", "pt", "it", "nl", "ja", "ko", "ar"}
# noscript text is shown whenever the reader has JavaScript off, so it is
# translated like the rest of the page
SKIP_TAGS = {"script", "style", "textarea", "code", "pre", "option"}
ATTRS = ("title", "alt", "placeholder", "aria-label")
META_KEYS = {"description", "og:description", "og:title", "twitter:title",
             "twitter:description"}


def normalize(text):
    return re.sub(r"\s+", " ", text).strip()


class Collector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.strings = []
        self.ld_blocks = []
        self.in_ld = False
        self.ld_buffer = []

    def handle_starttag(self, tag, attrs):
        self.stack.append(tag)
        attr_map = dict(attrs)
        if tag == "script" and "ld+json" in (attr_map.get("type") or ""):
            self.in_ld = True
            self.ld_buffer = []
        for attr in ATTRS:
            value = attr_map.get(attr)
            if value and value.strip():
                self.strings.append(value)
        # the description and social cards are read by search engines and by
        # link previews, so they are translated with the page body
        if tag == "meta":
            kind = (attr_map.get("name") or attr_map.get("property") or "").lower()
            if kind in META_KEYS:
                content = attr_map.get("content")
                if content and content.strip():
                    self.strings.append(content)

    def handle_startendtag(self, tag, attrs):
        attr_map = dict(attrs)
        for attr in ATTRS:
            value = attr_map.get(attr)
            if value and value.strip():
                self.strings.append(value)

    def handle_endtag(self, tag):
        if tag == "script" and self.in_ld:
            self.in_ld = False
            self.ld_blocks.append("".join(self.ld_buffer))
            self.ld_buffer = []
        if self.stack:
            for index in range(len(self.stack) - 1, -1, -1):
                if self.stack[index] == tag:
                    del self.stack[index:]
                    break

    def handle_data(self, data):
        if self.in_ld:
            self.ld_buffer.append(data)
            return
        if any(tag in SKIP_TAGS for tag in self.stack):
            return
        if data.strip():
            self.strings.append(data)


def collect_ld_strings(blocks, sink):
    def walk(node):
        if isinstance(node, list):
            for item in node:
                walk(item)
        elif isinstance(node, dict):
            for key, value in node.items():
                if isinstance(value, str):
                    if key in ("name", "description", "headline", "alternateName", "articleSection", "text"):
                        if value.strip():
                            sink.append(value)
                elif key in ("recipeIngredient",) and isinstance(value, list):
                    for item in value:
                        if isinstance(item, str) and item.strip():
                            sink.append(item)
                elif isinstance(value, (dict, list)):
                    walk(value)

    for block in blocks:
        try:
            data = json.loads(block)
        except ValueError:
            continue
        walk(data)


def html_files():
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


def main():
    strings = []
    files = html_files()
    for path in files:
        with open(path, "r", encoding="utf-8", newline="") as handle:
            text = handle.read()
        parser = Collector()
        parser.feed(text)
        strings.extend(parser.strings)
        collect_ld_strings(parser.ld_blocks, strings)

    # Homepage inline script adds this label after DOMContentLoaded.
    strings.append("FEATURED TODAY")

    unique = []
    seen = set()
    for raw in strings:
        key = normalize(raw)
        if not key or len(key) < 1:
            continue
        if re.fullmatch(r"[$0-9.,%/:\-–—+×x()\s]+", key):
            continue
        # Internal audit identifiers must never be translated.
        if re.fullmatch(r"(SB_[A-Z0-9_]+|PASTA_[A-Z0-9_]+|VEG_[A-Z0-9_]+)", key):
            continue
        if re.fullmatch(r"[A-Z0-9_]{6,}", key):
            continue
        if key in seen:
            continue
        seen.add(key)
        unique.append(key)

    out = os.path.join(ROOT, "i18n", "_source.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as handle:
        json.dump(unique, handle, ensure_ascii=False, indent=1)
    print("pages scanned:", len(files))
    print("unique strings:", len(unique))


if __name__ == "__main__":
    main()
