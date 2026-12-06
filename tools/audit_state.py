# -*- coding: utf-8 -*-
"""Audit which HTML pages carry each site-wide feature marker."""
import glob
import os
import collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MARKERS = {
    "toolsbtn": "sb-toolsbtn",
    "langmount": "sb-lang-mount",
    "navtog": "navtog",
    "goat": "goatcounter",
    "adslot": "ad-slot",
    "oldnav": 'class="nav-link">Home</a>',
}

files = [p for p in glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True)
         if ".git" not in p]
rows = []
for path in sorted(files):
    rel = os.path.relpath(path, ROOT).replace("\\", "/")
    with open(path, encoding="utf-8", errors="replace") as handle:
        text = handle.read()
    rows.append((rel, {key: (marker in text) for key, marker in MARKERS.items()}))

print("total html:", len(rows))
for key in MARKERS:
    have = [rel for rel, flags in rows if flags[key]]
    print("%-10s %4d  missing %4d" % (key, len(have), len(rows) - len(have)))

print("\n--- missing breakdown by top folder ---")
groups = collections.defaultdict(lambda: collections.Counter())
for rel, flags in rows:
    top = rel.split("/")[0] if "/" in rel else "(root)"
    for key, present in flags.items():
        if not present:
            groups[top][key] += 1
for top in sorted(groups):
    print("%-4s %s" % (top, dict(groups[top])))

print("\n--- root pages lacking toolsbtn ---")
for rel, flags in rows:
    if "/" not in rel and not flags["toolsbtn"]:
        print("  " + rel)
