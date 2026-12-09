#!/usr/bin/env python3
"""Put the SaverBites GoatCounter tag in the <head> of every page.

The pages carried a GoatCounter tag for a different account, placed before
</body>. This pass removes that tag and inserts the SaverBites snippet just
before </head>, exactly as written, once per page.
"""
import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SNIPPET = (
    '<script data-goatcounter="https://saverbites.goatcounter.com/count"\n'
    '        async src="//gc.zgo.at/count.js"></script>'
)

# Any GoatCounter loader tag, single line or wrapped.
TAG = re.compile(
    r'[ \t]*<script[^>]*data-goatcounter="[^"]*"[^>]*src="//gc\.zgo\.at/count\.js"[^>]*>\s*</script>[ \t]*\r?\n?',
    re.I,
)
HEAD = re.compile(r'</head>', re.I)


def skip(path):
    parts = path.replace(os.sep, "/").split("/")
    return "node_modules" in parts or "tests" in parts


def main():
    edited = 0
    skipped = 0
    for rel in sorted(glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True)):
        relpath = os.path.relpath(rel, ROOT).replace(os.sep, "/")
        if skip(rel):
            continue
        with open(rel, encoding="utf-8", newline="") as fh:
            text = fh.read()
        m = HEAD.search(text)
        if not m:
            skipped += 1
            continue

        new = TAG.sub("", text)
        if SNIPPET in new:
            if new != text:
                with open(rel, "w", encoding="utf-8", newline="") as fh:
                    fh.write(new)
                edited += 1
            continue

        eol = "\r\n" if "\r\n" in new else "\n"
        # Put the snippet on its own line just before </head>.
        idx = HEAD.search(new).start()
        line_start = new.rfind("\n", 0, idx) + 1
        if new[line_start:idx].strip():
            new = new[:idx] + SNIPPET + eol + new[idx:]
        else:
            new = new[:line_start] + SNIPPET + eol + new[idx:]
        with open(rel, "w", encoding="utf-8", newline="") as fh:
            fh.write(new)
        edited += 1

    print("edited:", edited, "| no head:", skipped)


if __name__ == "__main__":
    main()
