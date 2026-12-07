#!/usr/bin/env python3
"""Audit the built site: metadata, translations, shared chrome and links.

Run after tools/build_pages.py / tools/prerender.py / tools/enhance_site.py.
Exits non-zero when a page is missing something the AdSense and indexing checks
depend on, so a regression cannot be published quietly.
"""

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://burrell001-max.github.io/SaverBites/"
LANGS = ["ar", "de", "es", "fr", "it", "ja", "ko", "nl", "pt"]

problems = []


def files():
    out = list(ROOT.glob("*.html"))
    for lang in LANGS:
        out += list((ROOT / lang).glob("*.html"))
    return out


def check_links(path, text):
    base = path.parent
    for href in set(re.findall(r'href="([^"#?]+\.html)(?:[?#][^"]*)?"', text)):
        if href.startswith("http"):
            continue
        target = (base / href).resolve()
        if not target.exists():
            problems.append("%s: broken link %s" % (path.relative_to(ROOT), href))


def main():
    pages = files()
    counts = {"pages": len(pages), "goat": 0, "clean": 0, "ads": 0, "ld": 0, "canonical": 0}
    langs_seen = {}

    for path in pages:
        text = open(path, encoding="utf-8").read()
        rel = str(path.relative_to(ROOT)).replace(os.sep, "/")

        if "data-goatcounter" in text:
            counts["goat"] += 1
        else:
            problems.append(rel + ": no GoatCounter tag")

        # translations are parked: no switcher, no i18n script, no alternates
        if 'id="sb-lang-mount"' in text or "saverbites-i18n.js" in text:
            problems.append(rel + ": language switcher is still on the page")

        if path.name != "404.html":
            if 'class="ad-slot ad-leaderboard"' in text:
                counts["ads"] += 1
            else:
                problems.append(rel + ": no reserved ad slot")
        if path.name == "404.html" and 'name="robots"' not in text:
            problems.append(rel + ": 404 page is not noindex")

        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S)
        counts["ld"] += len(blocks)
        for i, block in enumerate(blocks):
            try:
                json.loads(block)
            except json.JSONDecodeError as exc:
                problems.append("%s: JSON-LD block %d does not parse (%s)" % (rel, i + 1, exc))

        canonical = re.search(r'<link[^>]+rel="canonical"[^>]*>', text)
        if canonical:
            counts["canonical"] += 1
            href = re.search(r'href="([^"]+)"', canonical.group(0))
            # a relative canonical resolves differently in every language
            # folder, so it has to be the absolute site URL
            if not href or not href.group(1).startswith(SITE):
                problems.append("%s: canonical is not an absolute site URL (%s)"
                                % (rel, href.group(1) if href else "no href"))
        else:
            problems.append(rel + ": no canonical")

        if "hreflang" in text:
            problems.append(rel + ": still carries hreflang alternates")
        else:
            counts["clean"] += 1

        if rel.split("/")[0] not in LANGS and re.search(
                r'href="(?:\.\./)?(?:%s)/' % "|".join(LANGS), text):
            problems.append(rel + ": English page links to a translated copy")

        lang = re.search(r'<html[^>]*\blang="([^"]+)"', text)
        code = lang.group(1) if lang else "missing"
        langs_seen[code] = langs_seen.get(code, 0) + 1
        expected = rel.split("/")[0] if "/" in rel else "en"
        if code != expected:
            problems.append("%s: html lang=%s (expected %s)" % (rel, code, expected))
        if code == "ar" and 'dir="rtl"' not in text:
            problems.append(rel + ": Arabic page is missing dir=rtl")
        if code != "ar" and 'dir="ltr"' in text:
            problems.append(rel + ": non-Arabic page marked dir=ltr explicitly")

        if re.search(r"only available in english|english version only|english only", text, re.I):
            problems.append(rel + ": English-only fallback notice present")

        if 'id="sb-nav"' not in text:
            problems.append(rel + ": header nav was not upgraded")

        if 'nav-link nav-blog' not in text:
            problems.append(rel + ": Blog is not a primary header link")
        if 'nav-link nav-guide' not in text:
            problems.append(rel + ": Guide is not a primary header link")
        if 'id="sb-toolsbtn"' in text:
            problems.append(rel + ": the Tools menu is still in the header")

        footer_start = text.rfind("<footer")
        footer_end = text.find("</footer>", footer_start)
        footer = text[footer_start:footer_end] if footer_start != -1 else ""
        for target in ("about.html", "contact.html", "privacy.html", "terms.html"):
            if ('href="%s"' % target) not in footer and ('href="../%s"' % target) not in footer:
                problems.append("%s: footer link to %s is missing" % (rel, target))

        if "sitemap.xml" in footer:
            problems.append(rel + ": footer still links to sitemap.xml")

        if path.name == "contact.html":
            if ('id="sb-contact-form"' not in text or "mailto:" not in text
                    or "YOUR_FORM_ID" in text):
                problems.append(rel + ": contact form is not wired to a working address")

        check_links(path, text)

    sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    locs = re.findall(r"<loc>([^<]+)</loc>", sitemap)
    if any(loc.endswith("/404.html") for loc in locs):
        problems.append("sitemap.xml: 404.html is listed")
    for lang in LANGS:
        if "/SaverBites/%s/" % lang in sitemap:
            problems.append("sitemap.xml: still lists /%s/ URLs" % lang)

    robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
    for lang in LANGS:
        if "Disallow: /SaverBites/%s/" % lang not in robots:
            problems.append("robots.txt: no Disallow line for /%s/" % lang)
    if "Sitemap:" not in robots:
        problems.append("robots.txt: no Sitemap line")

    for loc in locs:
        rel = loc[len(SITE):]
        if not (ROOT / rel).exists():
            problems.append("sitemap.xml: %s does not exist" % rel)
        if "<priority>" not in sitemap:
            problems.append("sitemap.xml: no priority tags")
            break

    blog = ROOT / "blog.html"
    if blog.exists():
        blog_text = open(blog, encoding="utf-8").read()
        cards = blog_text.count('class="blog-title"')
        dated = blog_text.count('class="blog-date"')
        if cards < 10:
            problems.append("blog.html: only %d guides, expected at least 10" % cards)
        if dated < cards:
            problems.append("blog.html: %d of %d cards carry no publish date"
                            % (cards - dated, cards))

    print("pages:", counts["pages"], "| ld blocks:", counts["ld"])
    print("goatcounter:", counts["goat"], "| no switcher/hreflang:", counts["clean"],
          "| ad slots:", counts["ads"], "| canonical:", counts["canonical"])
    print("html lang:", dict(sorted(langs_seen.items())))
    print("sitemap urls:", len(locs))

    if problems:
        print("\n%d problem(s):" % len(problems))
        for p in problems[:40]:
            print("  " + p)
        return 1
    print("\nAll checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
