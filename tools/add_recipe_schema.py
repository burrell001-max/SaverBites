# -*- coding: utf-8 -*-
"""Add Recipe JSON-LD to recipe pages that were authored before the schema.

build_pages.py emits a Recipe block only for the newer recipes; the older
canonical recipe pages carry no structured data and are not eligible for recipe
rich results. This script reads each page's own visible data (title, intro,
ingredient ledger, servings, active time, steps) and injects a Recipe block
once, before </head>.

It is idempotent: a page that already has a Recipe block is left alone.

Run from anywhere:  python tools/add_recipe_schema.py
"""

import html as html_lib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_URL = "https://burrell001-max.github.io/SaverBites/"

# Recipes whose card image is hosted on Unsplash instead of images/.
EXTERNAL_IMAGES = {
    "garlic-parmesan-noodles": "https://images.unsplash.com/photo-1546549032-9571cd6b27df?auto=format&fit=crop&w=1000&q=80",
}

TAG_RE = re.compile(r"<[^>]+>")


def load_url_map():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from url_map import DUPLICATE_RECIPES
    return sorted(DUPLICATE_RECIPES.values())


def strip_tags(value):
    value = TAG_RE.sub(" ", value)
    return " ".join(html_lib.unescape(value).split())


def find(pattern, text):
    match = re.search(pattern, text, re.S)
    return match.group(1) if match else None


def read(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return handle.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def ingredients(text):
    rows = []
    for name, qty in re.findall(
        r"<tr>\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*<td[^>]*>.*?</td>\s*<td[^>]*>.*?</td>\s*</tr>",
        text,
        re.S,
    ):
        rows.append("%s: %s" % (strip_tags(name), strip_tags(qty)))
    if rows:
        return rows
    for name, qty in re.findall(
        r'<div class="ledger-row ingredient-item"[^>]*>\s*<span>(.*?)</span>\s*<span class="item-qty">(.*?)</span>',
        text,
        re.S,
    ):
        rows.append("%s: %s" % (strip_tags(name), strip_tags(qty)))
    return rows


def steps(text):
    found = re.findall(
        r'<span class="step-num font-mono">\d+ /</span>\s*<strong>(.*?)</strong>\s*(.*?)</p>',
        text,
        re.S,
    )
    if not found:
        protocol = find(r'<ol class="protocol-list">(.*?)</ol>', text) or ""
        found = re.findall(r"<li><strong>(.*?)</strong>\s*(.*?)</li>", protocol, re.S)
    out = []
    for heading, body in found:
        heading = strip_tags(heading).rstrip(":").strip()
        body = strip_tags(body)
        if heading and body:
            out.append({"@type": "HowToStep", "name": heading, "text": body})
    return out


def page_data(rel_path):
    path = os.path.join(ROOT, rel_path)
    text = read(path)
    slug = os.path.basename(rel_path)[:-5]

    name = find(r"<h1[^>]*>(.*?)</h1>", text)
    intro = find(r'</h1>\s*<p[^>]*>(.*?)</p>', text) or find(
        r'<p class="recipe-intro"[^>]*>(.*?)</p>', text
    )
    data = {
        "@context": "https://schema.org",
        "@type": "Recipe",
        "name": strip_tags(name or ""),
        "description": strip_tags(intro or ""),
        "author": {"@type": "Organization", "name": "SaverBites", "url": SITE_URL},
        "publisher": {"@type": "Organization", "name": "SaverBites", "url": SITE_URL},
        "recipeIngredient": ingredients(text),
        "recipeInstructions": steps(text),
        "nutrition": {"@type": "NutritionInformation", "servingSize": "1 serving"},
        "inLanguage": "en",
    }

    if not data["name"] or not data["description"]:
        return None, "no title/intro"
    if not data["recipeIngredient"] or not data["recipeInstructions"]:
        return None, "no ingredients/steps"

    image = None
    for folder in ("images/", ""):
        for ext in ("jpg", "png", "webp"):
            local = "%s%s.%s" % (folder, slug, ext)
            if os.path.exists(os.path.join(ROOT, local)):
                image = SITE_URL + local
                break
        if image:
            break
    image = image or EXTERNAL_IMAGES.get(slug)
    if not image:
        return None, "no image"
    data["image"] = [image]

    # category: the card tag when the page has one, otherwise the index it
    # is filed under (the "BACK TO ... INDEX" link)
    tag = find(r'<span class="card-category[^"]*">(.*?)</span>', text)
    if tag:
        data["recipeCategory"] = strip_tags(tag).title()
    else:
        back = find(r'class="font-mono"[^>]*>[^<]*BACK TO ([^<]+?)\s*</a>', text)
        if back:
            data["recipeCategory"] = back.replace(" INDEX", "").strip().title()
    if data.get("recipeCategory"):
        data["keywords"] = ", ".join(
            ["budget recipe", "cost per serving", data["recipeCategory"].lower()]
        )
    else:
        data["keywords"] = "budget recipe, cost per serving"

    servings = find(r"QTY:\s*([^<]+?)\s*<", text)
    if servings:
        data["recipeYield"] = servings.strip().lower()
    else:
        servings = find(
            r'<span>SERVINGS:</span>.*?<span id="serving-multiplier"[^>]*>(\d+)</span>',
            text,
        )
        if servings:
            data["recipeYield"] = "%s servings" % servings

    minutes = find(r"ACTIVE BUILD TIME</span>\s*<span>\s*(\d+)\s*MIN", text)
    if minutes:
        data["totalTime"] = "PT%sM" % minutes
    return data, None


def main():
    added = []
    skipped = []
    for rel_path in load_url_map():
        path = os.path.join(ROOT, rel_path)
        if not os.path.exists(path):
            skipped.append((rel_path, "missing file"))
            continue
        text = read(path)
        if '"@type": "Recipe"' in text:
            continue
        data, reason = page_data(rel_path)
        if data is None:
            skipped.append((rel_path, reason))
            continue
        newline = "\r\n" if "\r\n" in text else "\n"
        body = json.dumps(data, indent=4, ensure_ascii=False)
        block = (
            '    <script type="application/ld+json">' + newline
            + body.replace("\n", newline) + newline
            + "    </script>" + newline
        )
        if "</head>" not in text:
            skipped.append((rel_path, "no </head>"))
            continue
        write(path, text.replace("</head>", block + "</head>", 1))
        added.append(rel_path)

    print("Recipe JSON-LD added to %d page(s)" % len(added))
    for item in added:
        print("  + " + item)
    print("skipped: %d" % len(skipped))
    for rel_path, reason in skipped:
        print("  - %s: %s" % (rel_path, reason))


if __name__ == "__main__":
    main()
