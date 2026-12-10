"""Add <script src=".../js/nav.js" defer></script> to every page.

Run from anywhere:  python tools/add_nav_js.py
The tag goes just before </body>, with the right relative prefix for the
folder depth (root "", /ar/ "../", /ar/recipes/ "../../").  The script is
idempotent: a page that already loads js/nav.js is skipped.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'tools', 'js', 'css', 'i18n', 'images', 'shots', '__pycache__', '.git'}
TAG = '    <script src="%sjs/nav.js" defer></script>\n'

added, skipped, missing = [], [], []

for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith('.'))
    for name in filenames:
        if not name.endswith('.html'):
            continue
        path = os.path.join(dirpath, name)
        rel_dir = os.path.relpath(dirpath, ROOT)
        depth = 0 if rel_dir == '.' else len(rel_dir.split(os.sep))
        tag = TAG % ('../' * depth)

        with open(path, encoding='utf-8') as fh:
            text = fh.read()

        if 'js/nav.js' in text:
            skipped.append(path)
            continue
        if '</body>' not in text:
            missing.append(path)
            continue

        text = text.replace('</body>', tag + '</body>', 1)
        with open(path, 'w', encoding='utf-8', newline='') as fh:
            fh.write(text)
        added.append(path)

print('added   %d' % len(added))
print('skipped %d (already has js/nav.js)' % len(skipped))
if missing:
    print('no </body> in %d file(s):' % len(missing))
    for path in missing:
        print('   ' + os.path.relpath(path, ROOT))
