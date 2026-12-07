# -*- coding: utf-8 -*-
"""Move the site links out of the Tools menu and into the footer.

Run from the repository root, then regenerate the language pages:

    python tools/nav_footer_pass.py
    python tools/prerender.py
    python tools/enhance_site.py
    python tools/audit.py

Header: the Blog link moves out of Tools and becomes a primary nav item next to
the Recipes menu and the language switcher; the Tools dropdown, which only held
site pages, is removed. Contact keeps its own primary link.

Footer: every page gets the same link row -- About, Blog, Contact, Privacy
Policy, Terms, Price Tracker -- reusing the styling the footer already uses. Pages
built from the recipe template had no link row at all, so they gain one.

Only English sources are touched; tools/prerender.py translates the rows for the
other nine languages from i18n/<lang>.json.
"""

import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FOOTER_LINKS = [
    ("about.html", "About"),
    ("blog.html", "Blog"),
    ("contact.html", "Contact"),
    ("privacy.html", "Privacy Policy"),
    ("terms.html", "Terms"),
    ("pricetracker.html", "Price Tracker"),
]

ROW_START = '<div style="margin-top: 15px; font-size: 0.9rem;">'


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


def footer_row(prefix):
    lines = []
    for index, (href, label) in enumerate(FOOTER_LINKS):
        separator = "" if index == len(FOOTER_LINKS) - 1 else " |"
        lines.append(
            '            <a href="%s%s" style="color: var(--accent-color); margin: 0 10px; '
            'text-decoration: none;">%s</a>%s' % (prefix, href, label, separator)
        )
    return "        " + ROW_START + "\n" + "\n".join(lines) + "\n        </div>"


def update_footer(text, prefix):
    footer_match = re.search(r"<footer\b.*?</footer>", text, re.S | re.I)
    if not footer_match:
        return text, False
    footer = footer_match.group(0)

    start = footer.find(ROW_START)
    if start != -1:
        # swallow the existing indentation so the row is normalised, not doubled
        line_start = start
        while line_start > 0 and footer[line_start - 1] in " \t":
            line_start -= 1
        end = match_div(footer, start)
        if end == -1:
            return text, False
        new_footer = footer[:line_start] + footer_row(prefix) + footer[end:]
    else:
        # recipe pages: the copyright line is the only paragraph in the footer
        para = re.search(r"<p>[^<]*&copy;[^<]*</p>", footer)
        if not para:
            return text, False
        new_footer = (
            footer[:para.end()] + "\n" + footer_row(prefix) + footer[para.end():]
        )

    if new_footer == footer:
        return text, False
    return text[:footer_match.start()] + new_footer + text[footer_match.end():], True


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
        text, did_footer = update_footer(text, prefix)

        if text != original:
            with open(path, "w", encoding="utf-8", newline="") as handle:
                handle.write(text)
            changed += 1
            if not (did_header and did_footer):
                print("  %s: header=%s footer=%s" % (name, did_header, did_footer))

    print("pages updated: %d of %d" % (changed, len(files)))


if __name__ == "__main__":
    main()
