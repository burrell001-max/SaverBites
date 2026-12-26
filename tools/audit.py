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
SITE = "https://saverbites.xyz/"
LANGS = ["ar", "de", "es", "fr", "it", "ja", "ko", "nl", "pt"]

sys.path.insert(0, str(Path(__file__).resolve().parent))
from price_audit import ledger_row_id  # noqa: E402
from url_map import canonical_path  # noqa: E402

problems = []


def files():
    """Every page the build writes. The stray "recipes *.html" uploads are not
    part of the site, so tools/prerender.py skips them and so does this audit."""
    # Google site verification files (google<hex>.html) are plain-text tokens,
    # not site pages, so they carry no site chrome.
    out = [p for p in ROOT.glob("*.html")
           if not p.name.startswith("recipes ")
           and not re.match(r"google[0-9a-f]+\.html$", p.name)]
    out += [p for p in (ROOT / "recipes").glob("*.html")
            if not p.name.startswith("recipes ")]
    for lang in LANGS:
        out += [p for p in (ROOT / lang).glob("*.html")
                if not p.name.startswith("recipes ")]
    return out


def is_english(path):
    """English sources: the root pages and the canonicalised recipes/ copies."""
    return not str(path.relative_to(ROOT)).replace(os.sep, "/").split("/")[0] in LANGS


def attr(tag, name):
    """The value of one attribute in a tag, or an empty string."""
    m = re.search(r'%s="([^"]*)"' % name, tag)
    return m.group(1) if m else ""


def check_links(path, text):
    base = path.parent
    for href in set(re.findall(r'href="([^"#?]+\.html)(?:[?#][^"]*)?"', text)):
        if href.startswith("http"):
            continue
        target = (base / href).resolve()
        if not target.exists():
            problems.append("%s: broken link %s" % (path.relative_to(ROOT), href))


MONEY_UNIT = re.compile(r"\$\s*(\d+(?:\.\d+)?)\s*/\s*(g|ml|unit|each)", re.I)


def ledger_unit_rows(text):
    """(label, cost per unit, unit, amount, total, row id) per ledger row."""
    five = False
    if "TOTAL COST" in text:
        start = text.find("TOTAL COST")
        table_start = text.rfind("<table", 0, start)
        table_end = text.find("</table>", start)
    elif 'data-sb-audit="5col"' in text:
        five = True
        anchor = text.find('data-sb-audit="5col"')
        table_start = text.rfind("<table", 0, anchor)
        table_end = text.find("</table>", anchor)
    else:
        return []
    if table_start == -1 or table_end == -1:
        return []
    rows = []
    for attrs, row in re.findall(r"<tr\b([^>]*)>(.*?)</tr>",
                                 text[table_start:table_end], re.S):
        cells = re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", row, re.S)
        if len(cells) < (5 if five else 4):
            continue
        if five:
            label = re.sub(r"<[^>]+>", "", cells[0]).strip()
            amount = re.sub(r"<[^>]+>", "", cells[2]).strip()
            unit_text = re.sub(r"<[^>]+>", "", cells[3])
            total_text = re.sub(r"<[^>]+>", "", cells[4])
        else:
            label = re.sub(r"<[^>]+>", "", cells[0]).strip()
            amount = re.sub(r"<[^>]+>", "", cells[1]).strip()
            unit_text = re.sub(r"<[^>]+>", "", cells[2])
            total_text = re.sub(r"<[^>]+>", "", cells[3])
        if "$" not in total_text:
            continue  # header row
        total_match = re.search(r"\$(\d+(?:\.\d+)?)", total_text)
        total = float(total_match.group(1)) if total_match else None
        match = MONEY_UNIT.search(unit_text)
        value = float(match.group(1)) if match else None
        unit = match.group(2).lower() if match else None
        if unit == "unit":
            unit = "each"  # the ledgers write "per unit" for a single item
        anchor = re.search(r'\bid\s*=\s*"([^"]*)"', attrs)
        rows.append((label, value, unit, amount, total, anchor.group(1) if anchor else None))
    return rows


def check_history():
    """The dated history has to be dated, ordered, and end at the ledger price.

    A history entry is a first sighting of a price, so it is append-only; the
    date of the latest check belongs in `lastConfirmed` and may not predate any
    entry, which keeps a confirmation from being read as a new price.
    """
    data = json.loads((ROOT / "prices.json").read_text(encoding="utf-8"))
    dated = changes = confirmed = 0
    for item in data.get("ingredients", []):
        history = item.get("history") or []
        if not history:
            continue
        dated += 1
        changes += len(history) - 1
        name = item.get("name")
        dates = [str(entry.get("date")) for entry in history]
        if dates != sorted(dates):
            problems.append("prices.json: %r history is not in date order" % name)
        for value in dates:
            if not re.match(r"\d{4}-\d{2}-\d{2}$", value):
                problems.append("prices.json: %r history entry is not a YYYY-MM-DD date (%r)"
                                % (name, value))
        for earlier, later in zip(history, history[1:]):
            before, after = earlier.get("unitCost"), later.get("unitCost")
            if before is None or after is None:
                problems.append("prices.json: %r has a history entry without a unitCost" % name)
            elif abs(float(before) - float(after)) <= 1e-12:
                problems.append("prices.json: %r dates an unchanged price twice (%s and %s)"
                                % (name, earlier.get("date"), later.get("date")))
        price = item.get("unitCost")
        if price is not None and abs(float(history[-1].get("unitCost")) - price) > 1e-12:
            problems.append("prices.json: %r history ends at %s but the ledger says %s"
                            % (name, history[-1].get("unitCost"), price))
        last_confirmed = item.get("lastConfirmed")
        if not last_confirmed:
            problems.append("prices.json: %r has a history but no lastConfirmed date" % name)
            continue
        confirmed += 1
        if not re.match(r"\d{4}-\d{2}-\d{2}$", str(last_confirmed)):
            problems.append("prices.json: %r lastConfirmed is not a YYYY-MM-DD date (%r)"
                            % (name, last_confirmed))
        elif str(last_confirmed) < dates[-1]:
            problems.append("prices.json: %r was last confirmed %s, before its newest "
                            "history entry %s" % (name, last_confirmed, dates[-1]))
    return dated, changes, confirmed


def check_prices(pages):
    """Every ledger row on an English page must agree with prices.json."""
    data = json.loads((ROOT / "prices.json").read_text(encoding="utf-8"))
    expected = {}
    for item in data.get("ingredients", []):
        values = {}
        for conflict in item.get("conflicts") or []:
            for label in conflict["labels"]:
                values[label] = conflict["unitCost"]
        for label in item.get("ledgerLabels") or []:
            values.setdefault(label, item.get("unitCost"))
        for label, value in values.items():
            if label in expected:
                problems.append("prices.json: %r is mapped to two entries" % label)
            expected[label] = (item, value)

    covered = set()
    rows_checked = 0
    derived_checked = 0
    id_rows = 0
    for path in pages:
        rel = str(path.relative_to(ROOT)).replace(os.sep, "/")
        text = open(path, encoding="utf-8").read()
        if "$[" in text:
            continue  # unfilled template placeholder
        for label, value, unit, amount, total, anchor in ledger_unit_rows(text):
            # every priced row carries the id its tracker note links to, so a
            # row without one (or with a stale one) is a build failure
            want_id = ledger_row_id(label)
            if anchor == want_id:
                id_rows += 1
            else:
                problems.append("%s: ledger row %r carries %s, expected id %r"
                                % (rel, label,
                                   "no id" if anchor is None else "id %r" % anchor, want_id))
            entry = expected.get(label)
            if entry is None:
                problems.append("%s: ledger row %r is not in prices.json" % (rel, label))
                continue
            covered.add(label)
            item, want = entry
            derived = item.get("derived")
            if derived:
                # no per-unit price is printed, so the figure is the row's own
                # line total divided by the quantity on that row
                if path.name != derived.get("page"):
                    continue
                derived_checked += 1
                if amount != derived.get("amount"):
                    problems.append("%s: %r amount is %r, the derived figure was taken from %r"
                                    % (rel, label, amount, derived.get("amount")))
                if total is None or abs(total - float(derived.get("total", -1))) > 1e-9:
                    problems.append("%s: %r line total is %s, the derived figure was taken from %s"
                                    % (rel, label, total, derived.get("total")))
                    continue
                quotient = total / float(derived.get("quantity", 0) or 1)
                if abs(quotient - float(item.get("unitCost") or 0)) > 5e-7:
                    problems.append("%s: %r derived as %s/%s = %.6f, prices.json says %s"
                                    % (rel, label, derived.get("total"),
                                       derived.get("quantity"), quotient, item.get("unitCost")))
                continue
            if want is None:
                if value is not None:
                    problems.append("%s: %r shows $%s/%s but prices.json records no per-unit price"
                                    % (rel, label, value, unit))
                continue
            rows_checked += 1
            if value is None:
                problems.append("%s: %r has no per-unit price in the ledger, prices.json says %s/%s"
                                % (rel, label, want, item.get("unit")))
            elif abs(value - want) > 1e-9:
                problems.append("%s: %r ledger %s/%s vs prices.json %s/%s"
                                % (rel, label, value, unit, want, item.get("unit")))
            elif unit != item.get("unit"):
                problems.append("%s: %r ledger unit %r vs prices.json %r"
                                % (rel, label, unit, item.get("unit")))
            elif path.name not in (item.get("recipes") or []):
                problems.append("%s: %r matches prices.json but %s is missing from its recipes list"
                                % (rel, label, path.name))

    for label in expected:
        if label not in covered:
            problems.append("prices.json: %r matches no ledger row" % label)

    for label, (item, _value) in expected.items():
        for recipe in item.get("recipes") or []:
            if not (ROOT / recipe).exists():
                problems.append("prices.json: %r lists missing page %s" % (label, recipe))

    # every provenance note links to a row anchor, so that id has to exist where
    # prices.json says the figure was read, or the note points at nothing
    anchors = {}
    provenance_checked = 0
    for item in data.get("ingredients", []):
        for pair in item.get("provenance") or []:
            label, page = pair.get("label"), pair.get("page")
            want = ledger_row_id(label)
            if pair.get("id") != want:
                problems.append("prices.json: %r provenance id %r should be %r"
                                % (item.get("name"), pair.get("id"), want))
            if page not in anchors:
                path = ROOT / str(page)
                anchors[page] = path.read_text(encoding="utf-8") if path.exists() else None
            text = anchors[page]
            if text is None:
                problems.append("prices.json: %r cites missing page %s" % (label, page))
            elif 'id="%s"' % want not in text:
                problems.append("%s: no ledger row carries the id %r for %r"
                                % (page, want, label))
            else:
                provenance_checked += 1
    return len(expected), rows_checked, derived_checked, provenance_checked, id_rows


# --- claims and jargon in the strings a reader sees as a name ---------------
# The cleanup removed percentage promises and "cuts ... in half" comparisons
# that no ledger backs, and the "Audit Matrix" review vocabulary that had leaked
# into recipe names. They are build failures now so neither can return through a
# copy-paste; the ledgers price ingredients, they do not prove a saving.

CLAIM_PERCENT = re.compile(r"\d[\d.,]*\s?%|\b\d[\d.,]*\s+percent\b", re.I)
CLAIM_SAVING = re.compile(
    r"\b(?:in half|halv(?:e|es|ed|ing)|undercut(?:s|ting)?|slash(?:es|ed|ing)?)\b"
    r"|\bcut(?:s|ting)?\b[^.:]{0,30}\b(?:spend|bill|energy|cost|price|budget)\b",
    re.I,
)
JARGON = re.compile(r"\b(?:audit\s+)?matrix\b", re.I)
# the guide that is genuinely about substitutions keeps its name
JARGON_GUIDE = re.compile(r"substitution matrix", re.I)

NAME_PATTERNS = (
    r"<title>(.*?)</title>",
    r'<meta property="og:title" content="([^"]*)"',
    r'<meta name="twitter:title" content="([^"]*)"',
    r"<h1[^>]*>(.*?)</h1>",
    r'class="card-title-link"[^>]*>(.*?)</a>',
    r'class="blog-title"[^>]*>(.*?)</(?:a|div|h2|h3|span)>',
)


def visible_names(text):
    """Each distinct string a reader reads as a page or card name."""
    names = []
    for pattern in NAME_PATTERNS:
        for raw in re.findall(pattern, text, re.S):
            name = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", raw)).strip()
            if name and name not in names:
                names.append(name)
    return names


def check_claims(path, text):
    """A name may not assert a saving the ledgers cannot show, or use jargon."""
    rel = str(path.relative_to(ROOT)).replace(os.sep, "/")
    for name in visible_names(text):
        for pattern, label in ((CLAIM_PERCENT, "an unverified percentage"),
                               (CLAIM_SAVING, "an unverified saving claim")):
            hit = pattern.search(name)
            if hit:
                problems.append("%s: name carries %s (%r): %s"
                                % (rel, label, hit.group(0), name))
        if JARGON.search(name) and not JARGON_GUIDE.search(name):
            problems.append("%s: recipe name still uses review jargon: %s" % (rel, name))


def main():
    pages = files()
    counts = {"pages": len(pages), "goat": 0, "menu": 0, "hreflang": 0,
              "ld": 0, "canonical": 0, "signup": 0}
    notes = []
    langs_seen = {}

    for path in pages:
        text = open(path, encoding="utf-8").read()
        rel = str(path.relative_to(ROOT)).replace(os.sep, "/")

        if 'name="google-adsense-account"' not in text:
            problems.append(rel + ": no google-adsense-account meta tag")

        if "data-goatcounter" in text:
            counts["goat"] += 1
        else:
            problems.append(rel + ": no GoatCounter tag")

        # Email signup: every served page carries the footer form; the home
        # page and canonical recipe pages also carry a full inline form. The
        # old recipes/ copies only carry the footer form.
        form_count = text.count('class="sb-signup-form"')
        counts["signup"] += form_count
        legacy_copy = rel.startswith("recipes/") or "/recipes/" in rel
        is_home = path.name == "index.html" and (is_english(path) or path.parent.name in LANGS)
        is_recipe = bool(re.search(r'"@type"\s*:\s*"Recipe"', text))
        expected_forms = 2 if (not legacy_copy and (is_home or is_recipe)) else 1
        if form_count != expected_forms:
            problems.append("%s: %d signup forms, expected %d" % (rel, form_count, expected_forms))
        for tag in ('data-sb-turnstile', 'name="website"', 'js/signup.js', 'js/signup-config.js',
                    'challenges.cloudflare.com/turnstile/v0/api.js'):
            if tag not in text:
                problems.append("%s: signup is missing %s" % (rel, tag))
        for form_match in re.finditer(
                r'<form class="sb-signup-form".*?</form>', text, re.S):
            if not re.search(r'href="(?:\.\./)?privacy\.html"', form_match.group(0)):
                problems.append("%s: signup form has no privacy.html link" % rel)

        # every page carries the language menu and the script behind it
        if 'id="langSelect"' not in text:
            problems.append(rel + ": no language menu in the header")
        else:
            counts["menu"] += 1
        if "js/lang-switch.js" not in text:
            problems.append(rel + ": missing the js/lang-switch.js script tag")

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

        # one full hreflang set per page: every language, itself included, plus
        # x-default pointing at the English page
        canon_href = ""
        canon_tag = re.search(r'<link[^>]+rel="canonical"[^>]*>', text)
        if canon_tag:
            canon_href = attr(canon_tag.group(0), "href")
        alternates = {}
        for hl, href in re.findall(
                r'<link\b[^>]*\bhreflang="([^"]+)"[^>]*\bhref="([^"]+)"', text):
            alternates.setdefault(hl.lower(), href)
        page_lang = re.search(r'<html[^>]*\blang="([^"]+)"', text)
        page_lang = page_lang.group(1).lower().split("-")[0] if page_lang else "en"
        if not alternates:
            problems.append(rel + ": no hreflang alternates")
        else:
            counts["hreflang"] += 1
            missing = sorted((set(LANGS) | {"en", "x-default"}) - set(alternates))
            if missing:
                problems.append("%s: hreflang set is missing %s"
                                % (rel, ", ".join(missing)))
            if canon_href and alternates.get(page_lang) != canon_href:
                problems.append("%s: hreflang %s is %r, not the page's own canonical %r"
                                % (rel, page_lang, alternates.get(page_lang), canon_href))
            english_rel = rel.split("/", 1)[1] if page_lang in LANGS else rel
            # a /recipes/ duplicate advertises the root page as its English URL
            english_rel = canonical_path(english_rel)
            # the English home page is served at the site root
            if english_rel == "index.html":
                english_rel = ""
            if alternates.get("x-default") != SITE + english_rel:
                problems.append("%s: x-default is %r, expected %r"
                                % (rel, alternates.get("x-default"), SITE + english_rel))

        if rel.split("/")[0] not in LANGS and re.search(
                r'href="(?:\.\./)?(?:%s)/' % "|".join(LANGS), text):
            problems.append(rel + ": English page links to a translated copy")

        lang = re.search(r'<html[^>]*\blang="([^"]+)"', text)
        code = lang.group(1) if lang else "missing"
        langs_seen[code] = langs_seen.get(code, 0) + 1
        head = rel.split("/")[0]
        expected = head if head in LANGS else "en"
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

        if 'js/nav.js' not in text:
            problems.append(rel + ": missing js/nav.js script tag")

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

        if is_english(path):
            check_claims(path, text)

        if path.name == "contact.html":
            if ('id="sb-contact-form"' not in text or "mailto:" not in text
                    or "YOUR_FORM_ID" in text):
                problems.append(rel + ": contact form is not wired to a working address")

        check_links(path, text)

    (priced_entries, priced_rows, derived_rows, provenance_rows,
     id_rows) = check_prices([p for p in pages if is_english(p)])
    dated_rows, recorded_changes, confirmed_rows = check_history()

    sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    locs = re.findall(r"<loc>([^<]+)</loc>", sitemap)
    if any(loc.endswith("/404.html") for loc in locs):
        problems.append("sitemap.xml: 404.html is listed")
    for lang in LANGS:
        if "<loc>%s%s/" % (SITE, lang) not in sitemap:
            problems.append("sitemap.xml: no /%s/ URLs" % lang)

    robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
    for lang in LANGS:
        if "Disallow: /%s/" % lang in robots:
            problems.append("robots.txt disallows /%s/, so search "
                            "engines cannot index its pages" % lang)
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
    print("goatcounter:", counts["goat"], "| language menu:", counts["menu"],
          "| hreflang set:", counts["hreflang"], "| canonical:", counts["canonical"],
          "| signup forms:", counts["signup"])
    print("html lang:", dict(sorted(langs_seen.items())))
    print("prices: %d ingredient labels, %d priced ledger rows agree, %d derived figures agree"
          % (priced_entries, priced_rows, derived_rows))
    print("provenance: %d notes link to the ledger row they cite" % provenance_rows)
    print("ledger ids: %d priced rows carry the id their note links to" % id_rows)
    print("history: %d rows carry a first-seen date, %d recorded price changes, "
          "%d with a lastConfirmed date" % (dated_rows, recorded_changes, confirmed_rows))
    print("sitemap urls:", len(locs))

    if notes:
        print()
        for note in notes:
            print("  NOTE: " + note)

    if problems:
        print("\n%d problem(s):" % len(problems))
        for p in problems[:40]:
            print("  " + p)
        return 1
    print("\nAll checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
