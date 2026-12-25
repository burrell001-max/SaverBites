# -*- coding: utf-8 -*-
"""Stamps a version token on the shared style sheet and the two scripts.

A browser and GitHub Pages keep css/style.css, js/nav.js and js/lang-switch.js
for a while, so a reader can keep the old menu code after a fix ships. This step
puts ?v=<the file's own fingerprint> on every link to those files, on every
page. The token changes only when the file changes, so a build with no edits
leaves every page untouched.

It runs after every page is written, so a page that a later step rewrote still
ends up with the current token.

Run from anywhere:  python tools/asset_versions.py
"""

import hashlib
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (file to fingerprint, URL pattern inside href/src, relative forms allowed)
ASSETS = [
    ("css/style.css", r"(?:\.\./|\./)*css/style\.css"),
    ("js/nav.js", r"(?:\.\./|\./)*js/nav\.js"),
    ("js/lang-switch.js", r"(?:\.\./|\./)*js/lang-switch\.js"),
    ("js/signup.js", r"(?:\.\./|\./)*js/signup\.js"),
]

TOKEN_LEN = 8


def attr_re(url_pattern):
    """href= or src= with that URL, and any token a previous build left."""
    return re.compile(
        r"(\s(?:href|src)\s*=\s*)([\"'])(%s)(?:\?v=[0-9a-f]+)?\2" % url_pattern,
        re.I,
    )


def fingerprint(rel_path):
    with open(os.path.join(ROOT, rel_path), "rb") as handle:
        return hashlib.sha1(handle.read()).hexdigest()[:TOKEN_LEN]


def pages():
    """Every page the site serves. The stray "recipes *.html" uploads are not
    part of the site, so they are left alone."""
    for base, dirs, names in os.walk(ROOT):
        dirs[:] = sorted(d for d in dirs
                         if not d.startswith(".") and d not in ("node_modules", "__pycache__"))
        for name in sorted(names):
            if name.endswith(".html") and not name.startswith("recipes "):
                yield os.path.join(base, name)


def main():
    stamped = [(rel, fingerprint(rel), attr_re(pattern)) for rel, pattern in ASSETS]
    hits = {rel: 0 for rel, _, _ in stamped}
    total = 0
    changed = 0

    for path in pages():
        total += 1
        with open(path, encoding="utf-8", newline="") as handle:
            old = handle.read()
        new = old
        for rel, token, regex in stamped:
            new, count = regex.subn(
                lambda m, t=token: m.group(1) + m.group(2) + m.group(3) + "?v=" + t + m.group(2),
                new,
            )
            hits[rel] += count
        if new != old:
            with open(path, "w", encoding="utf-8", newline="") as handle:
                handle.write(new)
            changed += 1

    for rel, token, _ in stamped:
        print("%-20s v=%s  linked on %d pages" % (rel, token, hits[rel]))
    print("pages: %d | rewritten: %d | already current: %d"
          % (total, changed, total - changed))

    missing = [rel for rel, _, _ in stamped if hits[rel] == 0]
    if missing:
        print("WARNING: no page links %s" % ", ".join(missing))
    return 0


if __name__ == "__main__":
    sys.exit(main())
