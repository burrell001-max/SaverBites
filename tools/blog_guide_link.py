# -*- coding: utf-8 -*-
"""Put a link to the user guide near the top of the blog index and every post.

Blog readers arrive from search on a single post, so the guide needs to be
reachable without going back to the header nav. The inserted text is exactly
"How to Use SaverBites", which is already in all ten dictionaries, so the
pre-rendered language pages translate it with no new strings.

Idempotent: pages that already carry the hint are left alone. Run before
prerender:

    python tools/blog_guide_link.py
    python tools/prerender.py
"""

import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINK = '<p class="guide-hint"><a href="guide.html">How to Use SaverBites</a></p>'
BLOG_H1 = re.compile(r'^(\s*)<h1[^>]*>Budget Kitchen Strategies</h1>\s*$', re.M)
POST_META = re.compile(r'^(\s*)<div class="post-meta">.*</div>\s*$', re.M)


def insert_after(lines, index, indent):
    lines.insert(index + 1, indent + LINK + "\n")
    return lines


def main():
    changed = []
    skipped = []

    for name in sorted(os.listdir(ROOT)):
        if not name.endswith(".html") or "/" in name:
            continue
        path = os.path.join(ROOT, name)
        with open(path, encoding="utf-8", newline="") as handle:
            text = handle.read()
        if 'class="guide-hint"' in text:
            continue

        newline = "\r\n" if "\r\n" in text else "\n"
        pattern = BLOG_H1 if name == "blog.html" else (
            POST_META if 'class="post-meta"' in text else None)
        if pattern is None:
            continue

        match = pattern.search(text)
        if not match:
            skipped.append(name)
            continue

        end = match.end()
        text = text[:end] + newline + match.group(1) + LINK + text[end:]
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        changed.append(name)

    print("guide hint added to %d pages" % len(changed))
    for name in changed:
        print("  " + name)
    if skipped:
        print("could not find an insertion point:")
        for name in skipped:
            print("  " + name)


if __name__ == "__main__":
    main()
