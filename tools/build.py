# -*- coding: utf-8 -*-
"""Rebuilds and checks the whole site in one command.

    python tools/build.py            # rebuild every generated page, then check
    python tools/build.py --check    # checks only, changes nothing

The steps run in this order and the run stops at the first one that fails:

    1 build_prices.py      prices.json derived from the recipe ledgers
    2 nav_footer_pass.py   header nav
    3 fix_tracker_paths.py footer link row
    4 signup_embed.py      email signup forms (homepage, recipes, footer)
    5 ledger_row_ids.py    id on every ledger row
    6 prerender.py         language pages, canonicals, sitemap
    7 enhance_site.py      shared chrome and JSON-LD
    8 asset_versions.py    ?v= token on the shared style sheet and scripts
    9 price_audit.py       every ticket and listing card vs its ledger
   10 audit.py             metadata, chrome, links and prices on every page

Steps 8 and 9 are read-only checks, so a broken footer, canonical or price stops
the run instead of shipping quietly. Verified fields in prices.json (checked,
store, history, lastConfirmed, lastUpdated) survive step 1. A rebuild records a
price only when the ledger price differs from the last one seen, so an unchanged
site leaves prices.json untouched; pass --confirm to build_prices.py for a
manual re-check at the same price.

Run it from anywhere:  python tools/build.py
"""

import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")

BUILD_STEPS = [
    ("prices.json from the recipe ledgers", "build_prices.py"),
    ("header nav", "nav_footer_pass.py"),
    ("footer link row", "fix_tracker_paths.py"),
    ("email signup forms", "signup_embed.py"),
    ("ledger row ids", "ledger_row_ids.py"),
    ("language pages, canonicals, sitemap", "prerender.py"),
    ("shared chrome and JSON-LD", "enhance_site.py"),
    ("version tokens on the shared files", "asset_versions.py"),
]

CHECK_STEPS = [
    ("audit tickets and listing cards", "price_audit.py"),
    ("pages, chrome, links and prices", "audit.py"),
]


def run(label, script):
    print("\n== %s ==" % label)
    started = time.time()
    result = subprocess.run(
        [sys.executable, os.path.join(TOOLS, script)], cwd=ROOT
    )
    took = time.time() - started
    if result.returncode != 0:
        print("\nFAILED: %s -- %s exited %d after %.1fs"
              % (label, script, result.returncode, took))
        return False
    print("ok: %s (%.1fs)" % (label, took))
    return True


def main():
    steps = CHECK_STEPS if "--check" in sys.argv else BUILD_STEPS + CHECK_STEPS
    started = time.time()
    for label, script in steps:
        if not run(label, script):
            print("\n%d of %d steps finished; nothing was committed."
                  % (steps.index((label, script)), len(steps)))
            return 1

    print("\nBUILD OK: %d steps in %.1fs" % (len(steps), time.time() - started))
    print("Review the diff, then commit and push.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
