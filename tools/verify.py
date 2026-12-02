# -*- coding: utf-8 -*-
"""Validates the built site: HTML nesting, JSON-LD, internal links, i18n wiring,
per-language canonicals, hreflang alternates and <html lang/dir>."""

import json
import os
import re
import sys
from html.parser import HTMLParser
from urllib.parse import unquote, urlparse

from url_map import DUPLICATE_RECIPES, canonical_path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_URL = "https://burrell001-max.github.io/SaverBites/"
LANGS = ["en", "es", "fr", "de", "pt", "it", "nl", "ja", "ko", "ar"]
SKIP_DIRS = {".git", "tools", "i18n", "js", "css", "images", "fonts", "ai"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
        "meta", "param", "source", "track", "wbr"}
ALT_RE = re.compile(
    r'<link\b[^>]*\brel="alternate"[^>]*\bhreflang="([^"]+)"[^>]*\bhref="([^"]+)"',
    re.I,
)


class Checker(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []
        self.links = []
        self.ld = []
        self.in_ld = False
        self.ld_buffer = []
        self.html_attrs = {}

    def handle_starttag(self, tag, attrs):
        attr_map = dict(attrs)
        if tag == "html":
            self.html_attrs = attr_map
        if tag == "script" and "ld+json" in (attr_map.get("type") or ""):
            self.in_ld = True
            self.ld_buffer = []
        for key in ("href", "src"):
            value = attr_map.get(key)
            if value:
                self.links.append(value)
        if tag not in VOID:
            self.stack.append((tag, self.getpos()[0]))

    def handle_endtag(self, tag):
        if tag == "script" and self.in_ld:
            self.in_ld = False
            self.ld.append("".join(self.ld_buffer))
            self.ld_buffer = []
        if tag in VOID:
            return
        if not self.stack:
            self.errors.append("line %d: stray </%s>" % (self.getpos()[0], tag))
            return
        if self.stack[-1][0] == tag:
            self.stack.pop()
            return
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                unclosed = [item[0] for item in self.stack[index + 1:]]
                self.errors.append("line %d: </%s> closes over unclosed %s"
                                   % (self.getpos()[0], tag, ", ".join(unclosed)))
                del self.stack[index:]
                return
        self.errors.append("line %d: </%s> without matching open tag" % (self.getpos()[0], tag))

    def handle_data(self, data):
        if self.in_ld:
            self.ld_buffer.append(data)


def html_files():
    found = []
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        depth = os.path.relpath(base, ROOT).replace("\\", "/")
        if depth == ".":
            depth = ""
        parts = [part for part in depth.split("/") if part]
        # only the root, recipes/, <lang>/ and <lang>/recipes/ folders
        if len(parts) > 1 and not (len(parts) == 2 and parts[0] in LANGS and parts[1] == "recipes"):
            continue
        if len(parts) == 1 and parts[0] != "recipes" and parts[0] not in LANGS:
            continue
        for name in files:
            if name.lower().endswith(".html"):
                found.append(os.path.join(base, name))
    return sorted(found)


def resolve(target, page_path):
    if re.match(r"^(https?:|mailto:|tel:|javascript:|data:|#)", target, re.I):
        return "external"
    parsed = urlparse(target)
    path = unquote(parsed.path)
    if not path:
        return "external"
    base = os.path.dirname(page_path)
    candidate = os.path.normpath(os.path.join(base, path))
    return candidate


def page_lang(rel):
    head = rel.split("/")[0] if "/" in rel else ""
    return head if head in LANGS else "en"


def base_rel(rel):
    lang = page_lang(rel)
    if lang == "en":
        return rel
    return rel[len(lang) + 1:]


def expected_url(rel, lang):
    """URL of the same page in `lang`; rel may already carry a language prefix."""
    prefix = "" if lang == "en" else lang + "/"
    return SITE_URL + prefix + canonical_path(base_rel(rel))


def url_to_path(url):
    if not url.startswith(SITE_URL):
        return None
    path = url[len(SITE_URL):].split("#")[0].split("?")[0]
    return path or "index.html"


def is_recipe_page(rel):
    """Canonical recipe pages: the root winners and recipes/ pages without a copy."""
    base = base_rel(rel)
    if os.path.basename(base).startswith("recipes "):
        return False
    if base in DUPLICATE_RECIPES:
        return False
    return base in DUPLICATE_RECIPES.values() or base.startswith("recipes/")


def check_sitemap():
    """The sitemap must list canonical URLs only, once each, all present on disk."""
    path = os.path.join(ROOT, "sitemap.xml")
    if not os.path.exists(path):
        return ["sitemap.xml missing"]
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    problems = []
    seen = set()
    for loc in re.findall(r"<loc>([^<]+)</loc>", text):
        if loc in seen:
            problems.append("duplicate entry: " + loc)
        seen.add(loc)
        if not loc.startswith(SITE_URL):
            problems.append("off-site entry: " + loc)
            continue
        rel = loc[len(SITE_URL):]
        if rel in DUPLICATE_RECIPES:
            problems.append("non-canonical entry: " + rel)
        if not os.path.exists(os.path.join(ROOT, rel.replace("/", os.sep))):
            problems.append("entry without a file: " + rel)
    return problems


def main():
    files = html_files()
    link_failures = []
    html_failures = []
    ld_failures = []
    missing_social = []
    missing_i18n = []
    lang_failures = []
    canonical_failures = []
    alternate_failures = []
    og_url_failures = []
    legacy_query_links = []
    duplicate_links = []
    missing_recipe_schema = []
    missing_recipe_dates = []
    checked_links = 0

    for path in files:
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        lang = page_lang(rel)
        with open(path, "r", encoding="utf-8", newline="") as handle:
            text = handle.read()

        checker = Checker()
        checker.feed(text)

        if checker.stack:
            unclosed = ", ".join("%s (line %d)" % item for item in checker.stack)
            checker.errors.append("unclosed at EOF: " + unclosed)
        if checker.errors:
            html_failures.append((rel, checker.errors))

        if 'class="footer-social"' not in text:
            missing_social.append(rel)
        if "saverbites-i18n.js" not in text:
            missing_i18n.append(rel)

        found_lang = (checker.html_attrs.get("lang") or "").lower()
        if found_lang != lang:
            lang_failures.append("%s: lang=%r expected %r" % (rel, found_lang, lang))
        found_dir = (checker.html_attrs.get("dir") or "").lower()
        if (lang == "ar" and found_dir != "rtl") or (lang != "ar" and found_dir):
            lang_failures.append("%s: dir=%r" % (rel, found_dir))

        expected = expected_url(rel, lang)
        canonical = re.search(r'<link\b[^>]*\brel="canonical"[^>]*\bhref="([^"]+)"', text, re.I)
        if not canonical or canonical.group(1) != expected:
            canonical_failures.append("%s: %s" % (rel, canonical.group(1) if canonical else "missing"))

        og_url = re.search(r'<meta\b[^>]*\bproperty="og:url"[^>]*\bcontent="([^"]+)"', text, re.I)
        if not og_url or og_url.group(1) != expected:
            og_url_failures.append("%s: %s" % (rel, og_url.group(1) if og_url else "missing"))

        alternates = dict(ALT_RE.findall(text))
        wanted = set(LANGS) | {"x-default"}
        if set(alternates) != wanted:
            alternate_failures.append("%s: alternates %s" % (rel, sorted(alternates)))
        for code in LANGS:
            want = expected_url(rel, code)
            if alternates.get(code) != want:
                alternate_failures.append("%s: hreflang %s -> %r" % (rel, code, alternates.get(code)))
        if alternates.get("x-default") != expected_url(rel, "en"):
            alternate_failures.append("%s: x-default -> %r" % (rel, alternates.get("x-default")))

        if is_recipe_page(rel) and not any('"@type": "Recipe"' in block for block in checker.ld):
            missing_recipe_schema.append(rel)

        for block in checker.ld:
            try:
                data = json.loads(block)
            except ValueError as error:
                ld_failures.append((rel, str(error)))
                continue
            if isinstance(data, dict) and data.get("@type") == "Recipe":
                if not data.get("datePublished") or not data.get("dateModified"):
                    missing_recipe_dates.append(rel)

        for link in checker.links:
            if "?lang=" in link or "&lang=" in link:
                legacy_query_links.append("%s -> %s" % (rel, link))
            target = resolve(link, path)
            if target == "external":
                continue
            checked_links += 1
            if not os.path.exists(target):
                link_failures.append((rel, link, target))
                continue
            rel_target = os.path.relpath(target, ROOT).replace("\\", "/")
            if rel_target in DUPLICATE_RECIPES:
                duplicate_links.append("%s -> %s" % (rel, link))

    print("files checked:", len(files))
    print("internal links checked:", checked_links)

    print("\nHTML nesting errors: %d file(s)" % len(html_failures))
    for rel, errors in html_failures:
        print("  %s" % rel)
        for error in errors[:4]:
            print("     - %s" % error)

    print("\nJSON-LD parse errors: %d" % len(ld_failures))
    for rel, error in ld_failures:
        print("  %s: %s" % (rel, error))

    print("\nBroken internal links: %d" % len(link_failures))
    for rel, link, target in link_failures[:40]:
        print("  %s -> %s" % (rel, link))

    print("\n<html lang/dir> mismatches: %d" % len(lang_failures))
    for item in lang_failures[:20]:
        print("  " + item)

    print("\nCanonical mismatches: %d" % len(canonical_failures))
    for item in canonical_failures[:20]:
        print("  " + item)

    print("\nog:url mismatches: %d" % len(og_url_failures))
    for item in og_url_failures[:20]:
        print("  " + item)

    print("\nHreflang alternate mismatches: %d" % len(alternate_failures))
    for item in alternate_failures[:20]:
        print("  " + item)

    print("\nLinks still using ?lang=: %d" % len(legacy_query_links))
    for item in legacy_query_links[:10]:
        print("  " + item)

    print("\nLinks pointing at a non-canonical duplicate: %d" % len(duplicate_links))
    for item in duplicate_links[:20]:
        print("  " + item)

    sitemap_problems = check_sitemap()
    print("\nSitemap problems: %d" % len(sitemap_problems))
    for item in sitemap_problems[:20]:
        print("  " + item)

    print("\nCanonical recipe pages without Recipe JSON-LD: %d" % len(missing_recipe_schema))
    for item in missing_recipe_schema[:20]:
        print("  " + item)

    print("\nRecipe JSON-LD without publish/update dates: %d" % len(missing_recipe_dates))
    for item in missing_recipe_dates[:20]:
        print("  " + item)

    print("\nPages missing footer social row: %s" % (", ".join(missing_social) or "none"))
    print("Pages missing i18n script: %s" % (", ".join(missing_i18n) or "none"))

    failed = (link_failures or ld_failures or missing_social or missing_i18n
              or lang_failures or canonical_failures or alternate_failures
              or og_url_failures or legacy_query_links or html_failures
              or duplicate_links or sitemap_problems or missing_recipe_schema
              or missing_recipe_dates)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
