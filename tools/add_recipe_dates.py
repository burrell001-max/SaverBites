# -*- coding: utf-8 -*-
"""Adds datePublished/dateModified to every Recipe JSON-LD block.

The dates come from this repository's history rather than being invented:

* datePublished is the first commit that introduced the recipe, looking at
  both the canonical root page and its archived /recipes/ copy.
* dateModified is the last commit that changed the recipe's own content (the
  page body with the shared header/footer/nav removed). Site-wide head,
  footer and link-canonicalisation commits therefore do not read as recipe
  edits.

Both dates are written into the canonical root page and into the /recipes/
copy when it carries a Recipe block; the pre-render step then carries them
into the nine translated pages unchanged.

Run from anywhere:  python tools/add_recipe_dates.py
"""

import functools
import html as html_lib
import json
import os
import re
import subprocess
import sys

from url_map import DUPLICATE_RECIPES

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LD_RE = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)


def git(*args):
    out = subprocess.run(["git"] + list(args), cwd=ROOT, capture_output=True)
    return out.stdout.decode("utf-8", "replace")


def page_text(html):
    """Reader-visible page content, without the shared site chrome."""
    body = re.search(r"<body\b.*?</body>", html, re.S | re.I)
    html = body.group(0) if body else html
    html = re.sub(r"<(header|footer|nav)\b.*?</\1>", " ", html, flags=re.S | re.I)
    html = re.sub(r"<script\b.*?</script>", " ", html, flags=re.S | re.I)
    html = re.sub(r"<style\b.*?</style>", " ", html, flags=re.S | re.I)
    html = re.sub(r"<!--.*?-->", " ", html, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", html)
    return re.sub(r"\s+", " ", html_lib.unescape(text)).strip()


@functools.lru_cache(maxsize=None)
def revisions(path):
    rows = []
    for line in git("log", "--format=%H\t%ad", "--date=short", "--", path).splitlines():
        if "\t" not in line:
            continue
        sha, date = line.split("\t")
        rows.append((sha, date, git("show", "%s:%s" % (sha, path))))
    return rows


def first_seen(path):
    rows = revisions(path)
    return rows[-1][1] if rows else None


def last_content_change(path):
    rows = revisions(path)
    if not rows:
        return None, 0
    texts = [page_text(row[2]) for row in rows]
    for index in range(len(rows) - 1):
        if texts[index] != texts[index + 1]:
            return rows[index][1], len(rows)
    return rows[-1][1], len(rows)


def dates_for(root_path, copy_path):
    published = min(d for d in (first_seen(root_path), first_seen(copy_path)) if d)
    root_modified, root_count = last_content_change(root_path)
    copy_modified, copy_count = last_content_change(copy_path)
    # a root page that only exists because the /recipes/ page was copied has a
    # one-commit history; the copy carries the real content timeline
    if root_count > 1:
        modified = root_modified
    else:
        modified = copy_modified
    return published, max(modified or published, published)


def stamp(block, published, modified):
    """Return the block body with dates set, or None when it is not a Recipe."""
    try:
        data = json.loads(block)
    except ValueError:
        return None
    if not isinstance(data, dict) or data.get("@type") != "Recipe":
        return None

    anchor = re.search(r'^([ \t]*)"@type"\s*:\s*"Recipe"', block, re.M)
    indent = anchor.group(1) if anchor else "    "
    pub_line = '%s"datePublished": "%s",' % (indent, published)
    mod_line = '%s"dateModified": "%s",' % (indent, modified)

    if re.search(r'"datePublished"\s*:', block):
        block = re.sub(
            r'("datePublished"\s*:\s*")[^"]*(")',
            lambda m: m.group(1) + published + m.group(2),
            block,
            count=1,
        )
        if re.search(r'"dateModified"\s*:', block):
            block = re.sub(
                r'("dateModified"\s*:\s*")[^"]*(")',
                lambda m: m.group(1) + modified + m.group(2),
                block,
                count=1,
            )
        else:
            block = re.sub(
                r'([ \t]*"datePublished"[^\n]*\n)',
                lambda m: m.group(1) + mod_line + "\n",
                block,
                count=1,
            )
    else:
        block = re.sub(
            r'^([ \t]*"@type"\s*:\s*"Recipe"\s*,\s*\n)',
            lambda m: m.group(1) + pub_line + "\n" + mod_line + "\n",
            block,
            count=1,
            flags=re.M,
        )

    json.loads(block)  # refuse to write a broken block
    return block


def write_dates(rel_path, published, modified):
    path = os.path.join(ROOT, rel_path.replace("/", os.sep))
    with open(path, encoding="utf-8", newline="") as handle:
        html = handle.read()

    changed = {"value": False}

    def replace(match):
        block = stamp(match.group(2), published, modified)
        if block is None:
            return match.group(0)
        if block != match.group(2):
            changed["value"] = True
        return match.group(1) + block + match.group(3)

    html = LD_RE.sub(replace, html)
    if changed["value"]:
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(html)
    return changed["value"]


def main():
    updated = 0
    skipped = []
    for copy_path, root_path in sorted(DUPLICATE_RECIPES.items()):
        published, modified = dates_for(root_path, copy_path)
        for rel_path in (root_path, copy_path):
            if write_dates(rel_path, published, modified):
                updated += 1
            elif rel_path == root_path:
                skipped.append(rel_path)
        print("%-40s %s -> %s" % (root_path, published, modified))

    print("\nfiles updated: %d" % updated)
    if skipped:
        print("canonical pages without a Recipe block: %s" % ", ".join(skipped))
    return 1 if skipped else 0


if __name__ == "__main__":
    sys.exit(main())
