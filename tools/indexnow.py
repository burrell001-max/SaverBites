#!/usr/bin/env python3
"""Tell IndexNow (Bing, Yandex and other partners) about pages this push changed.

Reads the URL list from sitemap.xml, keeps the HTML pages that differ between
the pushed range, waits until the published copies answer, then posts them to
the shared endpoint. Google does not take part in IndexNow; it picks new pages
up from sitemap.xml, which tools/build_pages.py and tools/verify.py keep current.

Usage:
    BEFORE_SHA=<sha> python3 tools/indexnow.py     # what the workflow runs
    python3 tools/indexnow.py --all                # every sitemap URL
    python3 tools/indexnow.py --dry-run            # print, send nothing
"""

import json
import os
import re
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = "9f2c7b41d8a35e6c04b7f19d2a6c8e53"
HOST = "burrell001-max.github.io"
SITE = "https://%s/SaverBites/" % HOST
KEY_LOCATION = SITE + KEY + ".txt"
ENDPOINT = "https://api.indexnow.org/indexnow"


def sitemap_urls():
    with open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8") as fh:
        return re.findall(r"<loc>([^<]+)</loc>", fh.read())


def changed_html(before):
    if not before or set(before) == {"0"}:
        return None
    try:
        out = subprocess.run(
            ["git", "diff", "--name-only", before, "HEAD"],
            cwd=ROOT, capture_output=True, text=True, check=True,
        ).stdout
    except subprocess.CalledProcessError as exc:
        print("git diff failed, submitting everything:", exc)
        return None
    return [line.strip() for line in out.splitlines() if line.strip().endswith(".html")]


def wait_for(url, tries=10, delay=15):
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "IndexNow/1.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                if resp.status < 400:
                    return True
        except Exception:
            pass
        time.sleep(delay)
    return False


def main():
    args = set(sys.argv[1:])
    dry = "--dry-run" in args
    before = os.environ.get("BEFORE_SHA", "")
    urls = sitemap_urls()

    if "--all" not in args:
        changed = changed_html(before)
        if changed is not None:
            names = set(changed)
            urls = [u for u in urls if u.rsplit("/", 1)[-1] in names]
            urls += [SITE + n for n in names if n in {"index.html"}]

    urls = sorted(set(urls))
    if not urls:
        print("Nothing to submit.")
        return 0

    print("%d URL(s) to submit" % len(urls))
    for url in urls[:10]:
        print("  " + url)

    if dry:
        print("Dry run: nothing was sent.")
        return 0

    if not wait_for(SITE + "index.html"):
        print("The site did not answer; not submitting stale URLs.")
        return 0

    payload = json.dumps({
        "host": HOST,
        "key": KEY,
        "keyLocation": KEY_LOCATION,
        "urlList": urls,
    }).encode("utf-8")
    req = urllib.request.Request(
        ENDPOINT, data=payload,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        print("IndexNow answered %s" % resp.status)
    return 0


if __name__ == "__main__":
    sys.exit(main())
