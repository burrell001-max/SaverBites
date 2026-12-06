# -*- coding: utf-8 -*-
"""End-to-end checks for the generated site. Read-only."""

import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = ["es", "fr", "de", "pt", "it", "nl", "ja", "ko", "ar"]
fails = []


def read(path):
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read()


pages = [p for p in glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True)
         if ".git" not in p]
print("pages:", len(pages))

# 1. every page: header, analytics, reserved ad slot
for marker, label in (("sb-toolsbtn", "header"), ("goatcounter", "goatcounter"),
                      ("ad-slot", "ad slot")):
    missing = [os.path.relpath(p, ROOT) for p in pages if marker not in read(p)]
    print("%-11s missing: %d %s" % (label, len(missing), missing[:3]))
    if missing:
        fails.append("%d pages without %s" % (len(missing), label))

# 2. language metadata
for code in LANGS:
    page = read(os.path.join(ROOT, code, "index.html"))
    lang_ok = '<html%slang="%s"' % (' dir="rtl" ' if code == "ar" else ' ', code) in page
    canon = 'rel="canonical" href="https://burrell001-max.github.io/SaverBites/%s/index.html"' % code
    alts = page.count('rel="alternate" hreflang=')
    ld = re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)
    ld_lang = None
    if ld:
        try:
            data = json.loads(ld.group(1))
            ld_lang = data.get("@graph", [data])[0].get("inLanguage")
        except ValueError:
            ld_lang = "BAD JSON"
    ok = lang_ok and (canon in page) and alts == 11 and ld_lang == code
    print("%-3s lang=%s canonical=%s alternates=%d ld_inLanguage=%s %s"
          % (code, lang_ok, canon in page, alts, ld_lang, "OK" if ok else "FAIL"))
    if not ok:
        fails.append("metadata for " + code)

# 3. contact form in every language
for code in ["en"] + LANGS:
    path = os.path.join(ROOT, code, "contact.html") if code != "en" else os.path.join(ROOT, "contact.html")
    page = read(path)
    ok = ('id="sb-contact-form"' in page and "mailto:williamsconsultingsolutions68@gmail.com" in page
          and "form-note" in page and "YOUR_FORM_ID" not in page)
    note = re.search(r'<p class="form-note">([^<]+)</p>', page)
    print("contact %-3s %s note=%s" % (code, "OK" if ok else "FAIL",
                                       (note.group(1)[:42] if note else "NONE")))
    if not ok:
        fails.append("contact form " + code)

# 4. sitemap
sm = read(os.path.join(ROOT, "sitemap.xml"))
locs = re.findall(r"<loc>([^<]+)</loc>", sm)
lastmods = sorted(set(re.findall(r"<lastmod>([^<]+)</lastmod>", sm)))
print("sitemap urls=%d lastmods=%s dupes=%d recipes-recipes=%d"
      % (len(locs), lastmods, len(locs) - len(set(locs)),
         sum(1 for u in locs if "recipes/recipes" in u)))
if len(locs) != len(set(locs)) or any("recipes/recipes" in u for u in locs):
    fails.append("sitemap duplicate urls")

# 5. blog dates + schema
blog = read(os.path.join(ROOT, "blog.html"))
print("blog cards=%d dated=%d" % (blog.count('class="blog-title"'), blog.count('class="blog-date"')))
if blog.count('class="blog-date"') < 10:
    fails.append("blog cards not dated")
if '"@type": "CollectionPage"' not in blog or blog.count('"@type": "Article"') < 10:
    fails.append("blog schema missing")
if '"@type": "WebSite"' not in read(os.path.join(ROOT, "index.html")):
    fails.append("homepage WebSite schema missing")

# 6. no English fallback banners anywhere
banner = [os.path.relpath(p, ROOT) for p in pages
          if re.search(r"only available in english", read(p), re.I)]
print("english-fallback banners:", len(banner))

print("\nFAILS:", fails if fails else "none")
sys.exit(1 if fails else 0)
