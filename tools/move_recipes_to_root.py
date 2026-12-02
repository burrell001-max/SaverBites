# -*- coding: utf-8 -*-
"""Publishes the /recipes/-only pages at the root URL shape.

Each page that used to exist only as /recipes/<slug>.html is copied to
/<slug>.html; the root copy is now the canonical page and the /recipes/ file
stays on disk as a canonicalised copy so old links keep working (the mapping
lives in tools/url_map.py).

One level of "../" is stripped from href/src values, so the moved page's
stylesheet, navigation and sibling recipe links resolve from the site root.
Pages that already have a canonical root copy (the older duplicates) are left
untouched.

Run from anywhere:  python tools/move_recipes_to_root.py
"""

import os
import re

from url_map import DUPLICATE_RECIPES

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINK_RE = re.compile(r'(\s(?:href|src)\s*=\s*")(\.\./)([^"]*")', re.I)


def root_copy(html):
    """Rewrite a page written for /recipes/ so it resolves from the root."""
    return LINK_RE.sub(lambda match: match.group(1) + match.group(3), html)


def read(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return handle.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def main():
    moved = 0
    existing = 0
    for source, target in sorted(DUPLICATE_RECIPES.items()):
        if os.path.dirname(target):
            continue
        target_path = os.path.join(ROOT, target.replace("/", os.sep))
        if os.path.exists(target_path):
            existing += 1
            continue
        write(target_path, root_copy(read(os.path.join(ROOT, source.replace("/", os.sep)))))
        print("moved %s -> %s" % (source, target))
        moved += 1
    print("moved %d page(s), %d already at the root shape" % (moved, existing))


if __name__ == "__main__":
    main()
