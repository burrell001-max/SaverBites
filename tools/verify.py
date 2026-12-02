# -*- coding: utf-8 -*-
"""Validates the built site: HTML nesting, JSON-LD, internal links, i18n wiring."""

import json
import os
import re
import sys
from html.parser import HTMLParser
from urllib.parse import unquote, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {".git", "tools", "i18n", "js", "css", "images", "fonts", "ai"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
        "meta", "param", "source", "track", "wbr"}


class Checker(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []
        self.links = []
        self.ld = []
        self.in_ld = False
        self.ld_buffer = []
        self.html_attrs = {}

    def handle_starttag(self, tag, attrs):
        attr_map = dict(attrs)
        if tag == "html":
            self.html_attrs = attr_map
        if tag == "script" and "ld+json" in (attr_map.get("type") or ""):
            self.in_ld = True
            self.ld_buffer = []
        for key in ("href", "src"):
            value = attr_map.get(key)
            if value:
                self.links.append(value)
        if tag not in VOID:
            self.stack.append((tag, self.getpos()[0]))

    def handle_endtag(self, tag):
        if tag == "script" and self.in_ld:
            self.in_ld = False
            self.ld.append("".join(self.ld_buffer))
            self.ld_buffer = []
        if tag in VOID:
            return
        if not self.stack:
            self.errors.append("line %d: stray </%s>" % (self.getpos()[0], tag))
            return
        if self.stack[-1][0] == tag:
            self.stack.pop()
            return
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                unclosed = [item[0] for item in self.stack[index + 1:]]
                self.errors.append("line %d: </%s> closes over unclosed %s"
                                   % (self.getpos()[0], tag, ", ".join(unclosed)))
                del self.stack[index:]
                return
        self.errors.append("line %d: </%s> without matching open tag" % (self.getpos()[0], tag))

    def handle_data(self, data):
        if self.in_ld:
            self.ld_buffer.append(data)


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


def resolve(target, page_path):
    if re.match(r"^(https?:|mailto:|tel:|javascript:|data:|#)", target, re.I):
        return "external"
    parsed = urlparse(target)
    path = unquote(parsed.path)
    if not path:
        return "external"
    base = os.path.dirname(page_path)
    candidate = os.path.normpath(os.path.join(base, path))
    return candidate


def main():
    files = html_files()
    link_failures = []
    html_failures = []
    ld_failures = []
    missing_social = []
    missing_i18n = []
    checked_links = 0

    for path in files:
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        with open(path, "r", encoding="utf-8", newline="") as handle:
            text = handle.read()

        checker = Checker()
        checker.feed(text)

        if checker.stack:
            unclosed = ", ".join("%s (line %d)" % item for item in checker.stack)
            checker.errors.append("unclosed at EOF: " + unclosed)
        if checker.errors:
            html_failures.append((rel, checker.errors))

        if 'class="footer-social"' not in text:
            missing_social.append(rel)
        if "saverbites-i18n.js" not in text:
            missing_i18n.append(rel)

        for block in checker.ld:
            try:
                json.loads(block)
            except ValueError as error:
                ld_failures.append((rel, str(error)))

        for link in checker.links:
            target = resolve(link, path)
            if target == "external":
                continue
            checked_links += 1
            if not os.path.exists(target):
                link_failures.append((rel, link, target))

    print("files checked:", len(files))
    print("internal links checked:", checked_links)

    print("\nHTML nesting errors: %d file(s)" % len(html_failures))
    for rel, errors in html_failures:
        print("  %s" % rel)
        for error in errors[:4]:
            print("     - %s" % error)

    print("\nJSON-LD parse errors: %d" % len(ld_failures))
    for rel, error in ld_failures:
        print("  %s: %s" % (rel, error))

    print("\nBroken internal links: %d" % len(link_failures))
    for rel, link, target in link_failures[:40]:
        print("  %s -> %s" % (rel, link))

    print("\nPages missing footer social row: %s" % (", ".join(missing_social) or "none"))
    print("Pages missing i18n runtime: %s" % (", ".join(missing_i18n) or "none"))

    return 1 if (link_failures or ld_failures or missing_social or missing_i18n) else 0


if __name__ == "__main__":
    sys.exit(main())
