# -*- coding: utf-8 -*-
"""Move the site pages out of the Tools menu and into the primary header nav.

Run from the repository root, then regenerate the language pages:

    python tools/nav_footer_pass.py
    python tools/fix_tracker_paths.py
    python tools/prerender.py
    python tools/enhance_site.py
    python tools/audit.py

The Blog link moves out of Tools and becomes a primary nav item next to the
Recipes menu; the Tools dropdown, which only held site pages, is removed.
Contact keeps its own primary link and the Price Tracker gets one beside it.

This pass writes the header only. The footer link row -- About, Blog, Contact,
Privacy Policy, Terms, Price Tracker -- is owned by tools/fix_tracker_paths.py,
which rebuilds it from each page's own labels so translated footers stay
translated.

Only English sources are touched; tools/prerender.py translates the header for
the other nine languages from i18n/<lang>.json.
"""

import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def match_div(text, start):
    """Return the index just past the </div> that closes the div at `start`."""
    depth = 0
    for hit in re.finditer(r"<div\b[^>]*>|</div>", text[start:], re.I):
        token = hit.group(0).lower()
        if token.startswith("</"):
            depth -= 1
            if depth == 0:
                return start + hit.end()
        else:
            depth += 1
    return -1


def update_header(text, prefix, active):
    start = text.find('<div class="navutil">')
    if start == -1:
        return text, False
    end = match_div(text, start)
    if end == -1:
        return text, False

    inner = text[start:end]

    # keep the Recipes dropdown exactly as it is (it carries per-page state)
    dd_start = inner.find('<div class="dd">')
    recipes = ""
    if dd_start != -1:
        dd_end = match_div(inner, dd_start)
        recipes = inner[dd_start:dd_end].rstrip()

    blog_active = " active" if active == "blog.html" else ""
    guide_active = " active" if active == "guide.html" else ""
    track_active = " active" if active == "pricetracker.html" else ""
    contact_active = " active" if active == "contact.html" else ""

    new_inner = (
        '<div class="navutil">\n'
        + ("                    " + recipes + "\n\n" if recipes else "")
        + '                    <a class="nav-link nav-blog%s" href="%sblog.html">Blog</a>\n'
          % (blog_active, prefix)
        + '                    <a class="nav-link nav-guide%s" href="%sguide.html">Guide</a>\n'
          % (guide_active, prefix)
        + '                    <a class="nav-link nav-price%s" href="%spricetracker.html">Price Tracker</a>\n'
          % (track_active, prefix)
        + '                    <a class="nav-link nav-contact%s" href="%scontact.html">Contact</a>\n'
          % (contact_active, prefix)
        + "                </div>"
    )

    if new_inner == inner:
        return text, False
    return text[:start] + new_inner + text[end:], True


def main():
    changed = 0
    files = sorted(glob.glob(os.path.join(ROOT, "*.html")))
    files += sorted(glob.glob(os.path.join(ROOT, "recipes", "*.html")))
    for path in files:
        name = os.path.basename(path)
        in_recipes = os.path.dirname(path).replace(os.sep, "/").endswith("/recipes")
        prefix = "../" if in_recipes else ""
        active = "" if in_recipes else name

        with open(path, encoding="utf-8", newline="") as handle:
            text = handle.read()
        original = text

        text, did_header = update_header(text, prefix, active)

        if text != original:
            with open(path, "w", encoding="utf-8", newline="") as handle:
                handle.write(text)
            changed += 1
            if not did_header:
                print("  %s: header not found" % name)

    print("headers updated: %d of %d" % (changed, len(files)))


if __name__ == "__main__":
    main()
