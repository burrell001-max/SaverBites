# -*- coding: utf-8 -*-
"""Removes the footer social row from every page.

The row linked three accounts that are not SaverBites' own, so it is gone
until real accounts exist. tools/build_pages.py now renders a TODO comment in
its place; this pass cleans the pages that were already generated.

    python tools/strip_footer_social.py
    python tools/prerender.py
"""

import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {".git", "tools", "i18n", "js", "css", "images"}

SOCIAL_RE = re.compile(r"\r?\n[ \t]*<div class=\"footer-social\".*?</div>", re.S)


def main():
    files = []
    for base, dirs, names in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP]
        files += [os.path.join(base, n) for n in names if n.lower().endswith(".html")]
    files.sort()

    changed = 0
    for path in files:
        with open(path, encoding="utf-8", newline="") as handle:
            text = handle.read()
        new = SOCIAL_RE.sub("", text)
        if new != text:
            with open(path, "w", encoding="utf-8", newline="") as handle:
                handle.write(new)
            changed += 1

    print("footer social row removed from %d of %d pages" % (changed, len(files)))


if __name__ == "__main__":
    main()
