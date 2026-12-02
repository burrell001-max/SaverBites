# -*- coding: utf-8 -*-
"""Repairs legacy pages so every page has a footer with social links and no
broken relative paths:

  * root-level orphan duplicates pointing at "../" assets get root-relative paths
  * pages with no <footer> get the standard site footer (plus social row)
  * contact.html gets its unclosed wrapper div closed
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_pages import social_block

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(path):
    with open(path, "r", encoding="utf-8", newline="") as handle:
        return handle.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def footer_html(prefix):
    return (
        '    <footer class="footer" style="background-color: #141312; color: #fff; padding: 40px 20px; text-align: center;">\n'
        '        <p>&copy; 2026 SaverBites. All rights reserved.</p>\n'
        '        <div style="margin-top: 15px; font-size: 0.9rem;">\n'
        '            <a href="%(p)sabout.html" style="color: #00CC44; margin: 0 10px; text-decoration: none;">About</a> |\n'
        '            <a href="%(p)sblog.html" style="color: #00CC44; margin: 0 10px; text-decoration: none;">Blog</a> |\n'
        '            <a href="%(p)scontact.html" style="color: #00CC44; margin: 0 10px; text-decoration: none;">Contact</a> |\n'
        '            <a href="%(p)sprivacy.html" style="color: #00CC44; margin: 0 10px; text-decoration: none;">Privacy Policy</a> |\n'
        '            <a href="%(p)sterms.html" style="color: #00CC44; margin: 0 10px; text-decoration: none;">Terms of Service</a>\n'
        '        </div>\n'
        '%(social)s'
        '    </footer>\n\n'
    ) % {"p": prefix, "social": social_block()}


def page_files():
    found = []
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in (".git", "tools", "i18n", "js", "css", "images", "fonts")]
        depth = os.path.relpath(base, ROOT).replace("\\", "/")
        if depth.count("/") >= 1:
            continue
        for name in files:
            if name.lower().endswith(".html"):
                found.append(os.path.join(base, name))
    return sorted(found)


def main():
    path_fixes = 0
    footers_added = 0
    div_fixed = 0

    for path in page_files():
        text = read(path)
        original = text
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        at_root = os.path.dirname(path) == ROOT

        if at_root and '"../' in text:
            text = re.sub(r'"(\.\./)+(css|js|images|fonts)/', r'"\2/', text)
            text = re.sub(r'"\.\./([a-z0-9-]+\.html)', r'"\1', text)
            if text != original:
                path_fixes += 1

        if "<footer" not in text:
            prefix = "./" if at_root else "../"
            block = footer_html(prefix)
            if 'js/saverbites-i18n.js' in text:
                text = text.replace('    <script src="', block + '    <script src="', 1)
            else:
                text = text.replace("</body>", block + "</body>", 1)
            footers_added += 1

        if rel == "contact.html" and "</main>" in text:
            text = text.replace("    </main>", "        </div>\n    </main>", 1)
            div_fixed += 1

        if text != original:
            write(path, text)

    print("pages with root-relative path fixes:", path_fixes)
    print("footers added:", footers_added)
    print("contact.html div closed:", div_fixed)


if __name__ == "__main__":
    main()
