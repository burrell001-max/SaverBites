# -*- coding: utf-8 -*-
"""Builds the 20 new recipe pages, the 2 new blog posts, and wires everything
into the homepage, category indexes, blog index, sitemap and footers."""

import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from add_recipe_dates import dates_for, first_seen, last_content_change
from sb_content import RECIPES, POSTS, UNSPLASH

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://burrell001-max.github.io/SaverBites/"


def history_dates(root_path, copy_path=None):
    """(published, modified) for a page, taken from this repository's history.

    Only a page that has never been committed has no history to read; it gets
    the day it is generated, which becomes its real date once committed. See
    tools/add_recipe_dates.py for the same derivation applied in bulk.
    """
    if not (first_seen(root_path) or (copy_path and first_seen(copy_path))):
        today = datetime.date.today().isoformat()
        return today, today
    if copy_path is None:
        published = first_seen(root_path)
        modified, _ = last_content_change(root_path)
        return published, max(modified or published, published)
    return dates_for(root_path, copy_path)


def recipe_dates(slug):
    return history_dates(slug + ".html", "recipes/" + slug + ".html")

SOCIAL = [
    ("Facebook", "https://www.facebook.com/AmazeCentral1",
     "Follow SaverBites on Facebook",
     '<path d="M14 8h2V5h-2c-2 0-3 1-3 3v2H9v3h2v6h3v-6h2.2l.4-3H14V8.2c0-.2.1-.2.4-.2z"/>'),
    ("Pinterest", "https://www.pinterest.com/FashionTrendsforward/",
     "Follow SaverBites on Pinterest",
     '<path d="M12 3a9 9 0 0 0-3.3 17.4c-.1-.7-.2-1.8 0-2.6l1.2-4.9s-.3-.6-.3-1.5c0-1.4.8-2.4 1.8-2.4.9 0 1.3.6 1.3 1.4 0 .9-.6 2.1-.9 3.3-.2 1 .5 1.8 1.5 1.8 1.8 0 3.2-1.9 3.2-4.6 0-2.4-1.7-4.1-4.2-4.1-2.8 0-4.5 2.1-4.5 4.3 0 .8.3 1.7.7 2.2 0 .2 0 .3-.1.5l-.3 1.1c0 .2-.2.3-.4.2-1.3-.6-2.1-2.5-2.1-4C5.7 7 8.1 4 12.3 4c3.4 0 5.9 2.4 5.9 5.6 0 3.4-2.1 6.1-5.1 6.1-1 0-1.9-.5-2.2-1.1l-.6 2.3c-.2.9-.8 1.9-1.2 2.6A9 9 0 1 0 12 3z"/>'),
    ("Instagram", "https://www.instagram.com/amazing_top_deals/",
     "Follow SaverBites on Instagram",
     '<path d="M8 3h8a5 5 0 0 1 5 5v8a5 5 0 0 1-5 5H8a5 5 0 0 1-5-5V8a5 5 0 0 1 5-5zm0 2a3 3 0 0 0-3 3v8a3 3 0 0 0 3 3h8a3 3 0 0 0 3-3V8a3 3 0 0 0-3-3H8zm4 3.5a4.5 4.5 0 1 1 0 9 4.5 4.5 0 0 1 0-9zm0 2a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zM17.5 6a1 1 0 1 1 0 2 1 1 0 0 1 0-2z"/>'),
]


def social_block(indent="        "):
    items = []
    for name, href, aria, path in SOCIAL:
        items.append(
            indent + '    <a class="footer-social-link" href="%s" target="_blank" rel="noopener noreferrer" '
            'aria-label="%s" style="display:inline-flex; align-items:center; gap:7px; margin:0 12px; '
            'color:inherit; text-decoration:none; font-size:0.85rem; letter-spacing:0.04em;">'
            '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" '
            'focusable="false">%s</svg><span>%s</span></a>' % (href, aria, path, name)
        )
    return (
        indent + '<div class="footer-social" style="display:flex; flex-wrap:wrap; justify-content:center; '
        'align-items:center; gap:4px 8px; margin-top:18px; padding-top:18px; '
        'border-top:1px solid rgba(255,255,255,0.12); font-family:\'IBM Plex Mono\', monospace; '
        'color:var(--accent-color, #FFC820);">\n'
        + "\n".join(items) + "\n"
        + indent + "</div>\n"
    )


FOOTER_CSS = """<style>
    .footer-social-link { opacity: 0.9; transition: opacity 0.2s, transform 0.2s; }
    .footer-social-link:hover, .footer-social-link:focus-visible { opacity: 1; transform: translateY(-1px); }
    .footer-social-link svg { flex: 0 0 auto; }
    .sb-langbar { display:flex; justify-content:flex-end; align-items:center; gap:10px;
        background:#141312; color:#FFFFFF; padding:8px 16px; font-family:'IBM Plex Mono', monospace;
        font-size:0.72rem; letter-spacing:0.06em; text-transform:uppercase;
        border-bottom:1px solid #2A2926; }
    .sb-langbar-label { color:#B9B7B0; }
    .sb-langbar-select { background:#FFFFFF; color:#141312; border:1px solid #3A3936;
        border-radius:3px; padding:5px 8px; font-family:'IBM Plex Mono', monospace;
        font-size:0.72rem; letter-spacing:0.04em; cursor:pointer; max-width:220px; }
    .sb-langbar-select:focus-visible { outline:2px solid #FFC820; outline-offset:2px; }
    @media (max-width: 600px) {
        .sb-langbar { justify-content:center; font-size:0.68rem; }
        .footer-social a { margin:0 8px !important; }
    }
</style>
"""


def render(template, mapping):
    """Substitute %(name)s tokens without touching literal percent signs."""
    return re.sub(r"%\((\w+)\)[sd]", lambda match: str(mapping[match.group(1)]), template)


def fmt_money(value):
    return "$%.2f" % value


def totals(recipe):
    total = sum(item[4] for item in recipe["ing"])
    per = total / float(recipe["servings"])
    return total, per


def iso_minutes(minutes):
    hours, mins = divmod(int(minutes), 60)
    if hours and mins:
        return "PT%dH%dM" % (hours, mins)
    if hours:
        return "PT%dH" % hours
    return "PT%dM" % mins


def recipe_card(recipe, prefix="./", indent="                "):
    total, per = totals(recipe)
    return (
        indent + '<div class="recipe-card" data-categories="%s">\n' % recipe["cats"]
        + indent + '    <div class="card-img-placeholder">\n'
        + indent + '        <img src="%s%s?auto=format&fit=crop&w=600&q=80" alt="%s">\n' % (UNSPLASH, recipe["image"], recipe["alt"])
        + indent + '    </div>\n'
        + indent + '    <div class="card-body">\n'
        + indent + '        <span class="card-category font-mono">%s</span>\n' % recipe["card_tag"]
        + indent + '        <h3><a href="%s%s.html" class="card-title-link">%s</a></h3>\n' % (prefix, recipe["slug"], recipe["title"])
        + indent + '        <div class="mini-receipt font-mono">\n'
        + indent + '            <div class="mini-row"><span>PER SERVING:</span><span class="bold">%s</span></div>\n' % fmt_money(per)
        + indent + '            <div class="mini-row"><span>TOTAL COST:</span><span>%s</span></div>\n' % fmt_money(total)
        + indent + '        </div>\n'
        + indent + '        <a href="%s%s.html" class="card-link">View Full Audit &rarr;</a>\n' % (prefix, recipe["slug"])
        + indent + '    </div>\n'
        + indent + '</div>\n'
    )


def recipe_ld(recipe):
    total, per = totals(recipe)
    published, modified = recipe_dates(recipe["slug"])
    data = {
        "@context": "https://schema.org",
        "@type": "Recipe",
        "name": recipe["title"],
        "image": [UNSPLASH + recipe["image"] + "?auto=format&fit=crop&w=1000&q=80"],
        "description": recipe["lede"],
        "author": {"@type": "Organization", "name": "SaverBites", "url": SITE},
        "publisher": {"@type": "Organization", "name": "SaverBites", "url": SITE},
        "datePublished": published,
        "dateModified": modified,
        "prepTime": iso_minutes(recipe["prep"]),
        "cookTime": iso_minutes(recipe["cook"]),
        "totalTime": iso_minutes(recipe["total"]),
        "recipeYield": "%d servings" % recipe["servings"],
        "recipeCategory": recipe["category"],
        "recipeCuisine": recipe["cuisine"],
        "keywords": ", ".join(["budget recipe", "cost per serving", recipe["cuisine"].lower(), recipe["category"].lower()]),
        "recipeIngredient": [
            "%s: %s (%s)" % (item[0], item[1], item[2]) for item in recipe["ing"]
        ],
        "recipeInstructions": [
            {"@type": "HowToStep", "name": step[0], "text": step[1]} for step in recipe["steps"]
        ],
        "nutrition": {
            "@type": "NutritionInformation",
            "servingSize": "1 serving",
        },
        "inLanguage": "en",
    }
    return json.dumps(data, indent=4, ensure_ascii=False)


def recipe_page(recipe):
    total, per = totals(recipe)
    ing_rows = []
    for name, us, metric, unit, cost in recipe["ing"]:
        ing_rows.append(
            "                            <tr>\n"
            "                                <td>%s</td>\n"
            "                                <td>%s</td>\n"
            "                                <td>%s</td>\n"
            "                                <td class=\"font-mono\">%s</td>\n"
            "                                <td class=\"font-mono\" style=\"font-weight: 600;\">%s</td>\n"
            "                            </tr>\n" % (name, us, metric, unit, fmt_money(cost))
        )

    steps = []
    for index, (heading, text) in enumerate(recipe["steps"], start=1):
        steps.append(
            "                        <div class=\"step-block\">\n"
            "                            <p style=\"color: #141312; line-height: 1.7;\"><span class=\"step-num font-mono\">%02d /</span> <strong>%s:</strong> %s</p>\n"
            "                        </div>\n" % (index, heading, text)
        )

    tips = "\n".join(
        "                        <li style=\"margin-bottom: 12px; line-height: 1.65;\">%s</li>" % tip
        for tip in recipe["tips"]
    )

    related_links = []
    for slug in recipe["related"]:
        match = next((r for r in RECIPES if r["slug"] == slug), None)
        if match:
            related_links.append((slug + ".html", match["title"]))
        else:
            title_map = {
                "one-pot-chicken-and-rice": "One-Pot Chicken & Rice",
                "egg-fried-rice-economics": "Egg Fried Rice Economics",
                "potato-frittata-efficiency": "Potato Frittata Matrix",
                "lemon-pepper-chicken": "Crispy Lemon Pepper Chicken",
                "lentil-bolognese": "Lentil Bolognese",
                "beef-and-barley-stew": "Beef & Barley Stew",
                "chili-con-carne-bean-ratio": "Chili Con Carne Bean Ratio",
                "dry-vs-canned-black-beans": "Dry vs. Canned Black Beans",
                "aglio-e-olio-pantry-staples": "Aglio e Olio",
                "skillet-fajita-rice": "Skillet Fajita Rice",
                "loaded-lentil-stew": "Loaded Lentil Stew",
                "chana-masala-budget": "Budget Chana Masala",
                "coconut-curry-chickpeas": "Coconut Curry Chickpeas",
                "savory-oat-congee": "Savory Oat Congee",
                "peanut-butter-noodle-sauce": "Peanut Butter Noodle Sauce",
                "zero-waste-pesto": "The Zero-Waste Pesto",
                "red-sauce-audit-whole-tomatoes": "The Red Sauce Audit",
                "homemade-hummus": "Homemade Hummus",
                "stovetop-mac-and-cheese": "Stovetop Mac & Cheese",
            }
            related_links.append((slug + ".html", title_map.get(slug, slug.replace("-", " ").title())))

    related_html = "\n".join(
        "                        <li style=\"margin-bottom: 8px;\"><a href=\"%s\" style=\"color: var(--accent-color, #00CC44); font-weight: 600; text-decoration: none;\">%s</a></li>" % (href, title)
        for href, title in related_links
    )

    return render("""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Audit Matrix: %(title)s — SaverBites</title>
    <meta name="description" content="%(desc)s">
    <meta property="og:type" content="article">
    <meta property="og:site_name" content="SaverBites">
    <meta property="og:title" content="Audit Matrix: %(title)s — SaverBites">
    <meta property="og:description" content="%(desc)s">
    <meta property="og:image" content="%(img)s">
    <meta property="og:url" content="%(url)s">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="Audit Matrix: %(title)s — SaverBites">
    <meta name="twitter:description" content="%(desc)s">
    <link rel="canonical" href="%(url)s">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,700&family=IBM+Plex+Mono:wght@400;600&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="../css/style.css">
    <style>
        .recipe-layout { display: grid; grid-template-columns: 2fr 1fr; gap: 40px; margin-top: 40px; }
        @media (max-width: 768px) { .recipe-layout { grid-template-columns: 1fr; } }

        .meta-strip { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 12px; margin: 26px 0 30px; }
        .meta-cell { background: #F9F9F6; border: 1px solid #E0E0E0; border-radius: 4px; padding: 12px 14px; }
        .meta-cell .label { display: block; font-family: 'IBM Plex Mono', monospace; font-size: 0.68rem; letter-spacing: 0.08em; text-transform: uppercase; color: #6B6B6B; }
        .meta-cell .value { display: block; font-family: 'Fraunces', serif; font-size: 1.15rem; color: #141312; margin-top: 3px; }

        .audit-table { width: 100%; border-collapse: collapse; margin-top: 20px; font-size: 0.95rem; }
        .audit-table th { background-color: #141312; color: #FFFFFF; text-align: left; padding: 12px; font-weight: 600; }
        .audit-table td { padding: 12px; border-bottom: 1px solid #E0E0E0; }
        .audit-table tr:hover { background-color: #F5F4F0; }
        .audit-table tfoot td { border-top: 2px solid #141312; border-bottom: none; font-weight: 600; }

        .step-block { margin-bottom: 25px; padding-bottom: 25px; border-bottom: 1px dashed #E0E0E0; }
        .step-num { font-weight: bold; color: #00CC44; margin-right: 10px; }

        .tips-panel { background: #F5F4F0; border-left: 4px solid #00CC44; padding: 20px 24px; margin-top: 30px; }
        .tips-panel h2 { margin-bottom: 14px; }
        .tips-panel ul { padding-left: 20px; margin: 0; }

        .related-panel { margin-top: 34px; padding-top: 22px; border-top: 2px solid #141312; }
        .related-panel ul { list-style: none; padding: 0; margin: 12px 0 0; }

        .sticky-sidebar { position: sticky; top: 40px; }
        .receipt-widget { background: #FFFFFF; color: #141312; border: 2px solid #141312; box-shadow: 5px 5px 0px #141312; padding: 25px; }
        .hero-image { width: 100%; border-radius: 4px; margin-top: 6px; }
    </style>
    <script type="application/ld+json">
%(jsonld)s
    </script>
</head>
<body>

    <header class="site-header">
        <div class="header-container">
            <a href="../index.html" class="logo">SAVER<span class="logo-accent" style="color: #00CC44;">BITES</span></a>
            <nav class="nav">
                <a href="../index.html" class="nav-link">Home</a>
                <a href="../pasta.html" class="nav-link">Pasta Dishes</a>
                <a href="../onepot.html" class="nav-link">One Pot Meals</a>
                <a href="../vegetarian.html" class="nav-link">Vegetarian</a>
            </nav>
        </div>
    </header>

    <main style="background-color: #FFFFFF;">
        <section class="section container" style="padding: 40px 20px;">
            <a href="../index.html" style="color: #00CC44; text-decoration: none; font-weight: bold; font-size: 0.85rem;" class="font-mono">&larr; BACK TO RECIPE INDEX</a>

            <div class="recipe-layout">

                <!-- LEFT COLUMN: CONTENT &amp; TABLES -->
                <div>
                    <span class="hero-badge font-mono" style="border-color: #141312; color: #141312; margin-bottom: 15px;">AUDIT ID: %(audit_id)s</span>
                    <h1 style="font-family: 'Fraunces', serif; font-size: 2.5rem; margin: 10px 0; color: #141312;">%(title)s</h1>
                    <p style="color: #555; line-height: 1.7; font-size: 1.1rem;">%(lede)s</p>

                    <div class="meta-strip font-mono">
                        <div class="meta-cell"><span class="label">Prep Time</span><span class="value">%(prep)d min</span></div>
                        <div class="meta-cell"><span class="label">Cook Time</span><span class="value">%(cook)d min</span></div>
                        <div class="meta-cell"><span class="label">Total Time</span><span class="value">%(total)d min</span></div>
                        <div class="meta-cell"><span class="label">Servings</span><span class="value">%(servings)d</span></div>
                        <div class="meta-cell"><span class="label">Yield</span><span class="value" style="font-size: 0.95rem;">%(yield_note)s</span></div>
                    </div>

                    <img class="hero-image" src="%(img)s" alt="%(alt)s">

                    <h2 style="font-family: 'Fraunces', serif; margin-top: 40px; color: #141312;">1. Component Unit Ledger</h2>
                    <table class="audit-table">
                        <thead>
                            <tr class="font-mono" style="font-size: 0.78rem;">
                                <th>Ingredient</th>
                                <th>US Measure</th>
                                <th>Metric Measure</th>
                                <th>Unit Cost</th>
                                <th>Line Total</th>
                            </tr>
                        </thead>
                        <tbody>
%(ing_rows)s                        </tbody>
                        <tfoot>
                            <tr>
                                <td colspan="4">TOTAL RECIPE YIELD</td>
                                <td class="font-mono">%(total_cost)s</td>
                            </tr>
                            <tr>
                                <td colspan="4">COST PER SERVING</td>
                                <td class="font-mono" style="color: #00CC44;">%(per_serving)s</td>
                            </tr>
                        </tfoot>
                    </table>

                    <h2 style="font-family: 'Fraunces', serif; margin-top: 40px; color: #141312;">2. Optimization Steps</h2>
                    <div style="margin-top: 20px;">
%(steps)s                    </div>

                    <div class="tips-panel">
                        <h2 style="font-family: 'Fraunces', serif; font-size: 1.3rem;">3. Kitchen Field Notes</h2>
                        <ul>
%(tips)s
                        </ul>
                    </div>

                    <div class="related-panel">
                        <h2 style="font-family: 'Fraunces', serif; font-size: 1.3rem;">Related Audits</h2>
                        <ul>
%(related)s
                        </ul>
                    </div>
                </div>

                <!-- RIGHT COLUMN: FINANCIAL AUDIT STICKY SIDEBAR -->
                <div class="sticky-sidebar">
                    <div class="receipt-widget">
                        <div class="font-mono" style="text-align: center; font-weight: bold; letter-spacing: 0.05em; font-size: 1.1rem;">SAVERBITES AUDIT TICKET</div>
                        <div style="border-bottom: 2px dashed #141312; margin: 15px 0;"></div>

                        <div class="font-mono" style="display: flex; justify-content: space-between; font-size: 0.85rem; margin-bottom: 8px;">
                            <span>ITEM: <span class="font-mono">%(audit_id)s</span></span>
                            <span>QTY: <span class="font-mono">%(servings)d</span> SERVINGS</span>
                        </div>

                        <div style="border-bottom: 1px solid #E0E0E0; margin: 10px 0;"></div>

                        <div class="font-mono" style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                            <span>01/ TOTAL YIELD CAP</span>
                            <span style="font-weight: 600;">%(total_cost)s</span>
                        </div>
                        <div class="font-mono" style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                            <span>02/ COST PER SERVING</span>
                            <span style="font-weight: 600; color: #00CC44;">%(per_serving)s</span>
                        </div>
                        <div class="font-mono" style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                            <span>03/ ACTIVE BUILD TIME</span>
                            <span>%(total)d MIN</span>
                        </div>

                        <div style="border-bottom: 2px dashed #141312; margin: 15px 0;"></div>
                        <div class="font-mono" style="text-align: center; letter-spacing: 0.15em; font-size: 0.9rem; opacity: 0.7;">|||| |||||| ||| ||||| ||</div>
                    </div>
                </div>

            </div>
        </section>
    </main>

    <footer class="footer" style="background-color: #141312; color: #fff; padding: 40px 20px; text-align: center;">
        <p>&copy; 2026 SaverBites. All rights reserved.</p>
        <div style="margin-top: 15px; font-size: 0.9rem;">
            <a href="../about.html" style="color: #00CC44; margin: 0 10px; text-decoration: none;">About</a> |
            <a href="../blog.html" style="color: #00CC44; margin: 0 10px; text-decoration: none;">Blog</a> |
            <a href="../contact.html" style="color: #00CC44; margin: 0 10px; text-decoration: none;">Contact</a> |
            <a href="../privacy.html" style="color: #00CC44; margin: 0 10px; text-decoration: none;">Privacy Policy</a> |
            <a href="../terms.html" style="color: #00CC44; margin: 0 10px; text-decoration: none;">Terms of Service</a>
        </div>
%(social)s    </footer>

    <script src="../js/saverbites-i18n.js" defer></script>
</body>
</html>
""", {
        "title": recipe["title"],
        "desc": recipe["lede"].replace('"', "&quot;"),
        "img": UNSPLASH + recipe["image"] + "?auto=format&fit=crop&w=1000&q=80",
        "url": SITE + recipe["slug"] + ".html",
        "lede": recipe["lede"],
        "prep": recipe["prep"],
        "cook": recipe["cook"],
        "total": recipe["total"],
        "servings": recipe["servings"],
        "yield_note": recipe["yield_note"],
        "alt": recipe["alt"],
        "ing_rows": "".join(ing_rows),
        "steps": "".join(steps),
        "tips": tips,
        "related": related_html,
        "total_cost": fmt_money(total),
        "per_serving": fmt_money(per),
        "audit_id": "SB_" + recipe["slug"].upper().replace("-", "_")[:14],
        "jsonld": recipe_ld(recipe),
        "social": social_block(),
    })


def post_page(post):
    body_parts = []
    for heading, paragraphs in post["sections"]:
        body_parts.append("            <h2>%s</h2>" % heading)
        for paragraph in paragraphs:
            body_parts.append("            <p>%s</p>" % paragraph)
    links = "\n".join(
        '                <li style="margin-bottom: 8px;"><a href="%s" style="color: var(--accent-color, #00CC44); font-weight: 600; text-decoration: none;">%s</a></li>' % (href, title)
        for href, title in post["links"]
    )

    published, modified = history_dates(post["slug"])
    ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": post["title"],
        "description": post["desc"],
        "image": [UNSPLASH + post["image"] + "?auto=format&fit=crop&w=1000&q=80"],
        "author": {"@type": "Organization", "name": "SaverBites", "url": SITE},
        "publisher": {"@type": "Organization", "name": "SaverBites", "url": SITE},
        "datePublished": published,
        "dateModified": modified,
        "mainEntityOfPage": {"@type": "WebPage", "@id": SITE + post["slug"]},
        "inLanguage": "en",
    }

    return render("""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>%(title)s — SaverBites</title>
    <meta name="description" content="%(desc)s">
    <meta property="og:type" content="article">
    <meta property="og:site_name" content="SaverBites">
    <meta property="og:title" content="%(title)s — SaverBites">
    <meta property="og:description" content="%(desc)s">
    <meta property="og:image" content="%(img)s">
    <meta property="og:url" content="%(url)s">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="%(title)s — SaverBites">
    <meta name="twitter:description" content="%(desc)s">
    <link rel="canonical" href="%(url)s">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,700&family=IBM+Plex+Mono:wght@400;600&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="css/style.css">
    <style>
        :root { --accent-color: #00CC44; --text-dark: #141312; --site-bg: #FFFFFF; }
        body, main, .section { background-color: var(--site-bg) !important; color: var(--text-dark) !important; }
        .site-header { background-color: #FFFFFF !important; border-bottom: 1px solid #E0E0E0 !important; }
        .logo { color: var(--text-dark) !important; }
        .nav-link { color: #4A4A4A !important; }

        .post-wrap { max-width: 740px; margin: 0 auto; padding: 50px 20px 80px; }
        .post-tag { font-family: 'IBM Plex Mono', monospace; font-size: 0.75rem; letter-spacing: 0.08em; text-transform: uppercase; color: var(--accent-color); font-weight: 700; }
        .post-wrap h1 { font-family: 'Fraunces', serif; font-size: 2.3rem; margin: 8px 0 6px; }
        .post-meta { font-family: 'IBM Plex Mono', monospace; font-size: 0.78rem; color: #6b6b6b; margin-bottom: 26px; }
        .post-hero { width: 100%; border-radius: 4px; margin-bottom: 30px; }
        .post-wrap p { line-height: 1.75; font-size: 1.02rem; color: #262626; margin-bottom: 18px; }
        .post-wrap h2 { font-family: 'Fraunces', serif; font-size: 1.4rem; margin-top: 34px; margin-bottom: 12px; }
        .post-wrap ul { padding-left: 20px; margin-bottom: 18px; }
        .post-wrap li { line-height: 1.7; margin-bottom: 8px; }
        .post-wrap strong { color: var(--text-dark); }
        .post-links { background: #F5F4F0; border-left: 4px solid var(--accent-color); padding: 20px 24px; margin-top: 36px; }
        .post-links ul { list-style: none; padding: 0; margin: 10px 0 0; }
        .post-cta { margin-top: 30px; padding-top: 22px; border-top: 1px solid #E0E0E0; font-family: 'IBM Plex Mono', monospace; font-size: 0.85rem; }
    </style>
    <script type="application/ld+json">
%(jsonld)s
    </script>
</head>
<body>

    <header class="site-header">
        <div class="header-container">
            <a href="index.html" class="logo">SAVER<span class="logo-accent" style="color: var(--accent-color);">BITES</span></a>
            <nav class="nav">
                <a href="index.html" class="nav-link">Home</a>
                <a href="pasta.html" class="nav-link">Pasta Dishes</a>
                <a href="onepot.html" class="nav-link">One Pot Meals</a>
                <a href="vegetarian.html" class="nav-link">Vegetarian</a>
            </nav>
        </div>
    </header>

    <main>
        <div class="post-wrap">
            <span class="post-tag">%(tag)s</span>
            <h1>%(title)s</h1>
            <div class="post-meta">SAVERBITES &middot; %(read)s</div>

            <img class="post-hero" src="%(img)s" alt="%(alt)s">

            <p>%(intro)s</p>

%(body)s
            <div class="post-links">
                <strong>%(links_intro)s</strong>
                <ul>
%(links)s
                </ul>
            </div>

            <p class="post-cta"><a href="index.html" style="color: var(--accent-color, #00CC44); font-weight: 700; text-decoration: none;">%(cta)s &rarr;</a></p>
        </div>
    </main>

    <footer class="footer" style="background-color: #141312; color: #fff; padding: 40px 20px; text-align: center;">
        <p>&copy; 2026 SaverBites. All rights reserved.</p>
        <div style="margin-top: 15px; font-size: 0.9rem;">
            <a href="about.html" style="color: var(--accent-color); margin: 0 10px; text-decoration: none;">About</a> |
            <a href="blog.html" style="color: var(--accent-color); margin: 0 10px; text-decoration: none;">Blog</a> |
            <a href="contact.html" style="color: var(--accent-color); margin: 0 10px; text-decoration: none;">Contact</a> |
            <a href="privacy.html" style="color: var(--accent-color); margin: 0 10px; text-decoration: none;">Privacy Policy</a> |
            <a href="terms.html" style="color: var(--accent-color); margin: 0 10px; text-decoration: none;">Terms of Service</a>
        </div>
%(social)s    </footer>

    <script src="js/saverbites-i18n.js" defer></script>
</body>
</html>
""", {
        "title": post["title"],
        "desc": post["desc"],
        "img": UNSPLASH + post["image"] + "?auto=format&fit=crop&w=1000&q=80",
        "url": SITE + post["slug"],
        "tag": post["tag"],
        "read": post["read"],
        "alt": post["alt"],
        "intro": post["intro"],
        "body": "\n".join(body_parts),
        "links_intro": post["links_intro"],
        "links": links,
        "cta": post["cta"],
        "jsonld": json.dumps(ld, indent=4, ensure_ascii=False),
        "social": social_block(),
    })


def blog_card(post):
    return (
        '            <article class="blog-card">\n'
        '                <div class="blog-img-container">\n'
        '                    <img src="%s%s?auto=format&fit=crop&w=600&q=80" alt="%s">\n'
        '                </div>\n'
        '                <div class="blog-body">\n'
        '                    <span class="blog-category">%s</span>\n'
        '                    <h3 class="blog-title"><a href="%s" style="color: inherit; text-decoration: none;">%s</a></h3>\n'
        '                    <p class="blog-desc">\n'
        '                        %s\n'
        '                    </p>\n'
        '                    <a href="%s" style="color: var(--accent-color, #00CC44); font-weight: bold; text-decoration: none; font-size: 0.85rem; text-transform: uppercase; letter-spacing: 0.03em;">Read Full Guide &rarr;</a>\n'
        '                </div>\n'
        '            </article>\n\n'
    ) % (UNSPLASH, post["image"], post["alt"], post["tag"], post["slug"], post["title"], post["desc"], post["slug"])


def read(path):
    with open(path, "r", encoding="utf-8", newline="") as handle:
        return handle.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def add_footer_social(text):
    if "footer-social" in text:
        return text
    if "</footer>" not in text:
        return text
    return text.replace("</footer>", social_block() + "    </footer>", 1)


def add_i18n_script(text, prefix):
    if "saverbites-i18n.js" in text:
        return text
    tag = '    <script src="%sjs/saverbites-i18n.js" defer></script>\n' % prefix
    if "</body>" in text:
        return text.replace("</body>", tag + "</body>", 1)
    return text


def html_files():
    found = []
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in (".git", "tools", "i18n", "js", "css", "images")]
        depth = os.path.relpath(base, ROOT).replace("\\", "/")
        if depth.count("/") >= 1:
            continue
        for name in files:
            if name.lower().endswith(".html"):
                found.append(os.path.join(base, name))
    return sorted(found)


GRID_END = r"\r?\n[ \t]*\r?\n[ \t]*</div>\r?\n[ \t]*</section>"
BLOG_END = r"\r?\n[ \t]*</div>[ \t]*<!-- Closes .blog-grid -->"


def inject_cards(path, start_pattern, end_pattern, cards):
    text = read(path)
    if not text:
        return False, "empty"
    if "sb-new-batch" in text:
        return False, "already"
    newline = "\r\n" if "\r\n" in text else "\n"
    start = re.search(start_pattern, text)
    if not start:
        return False, "grid start missing"
    end = re.search(end_pattern, text[start.end():])
    if not end:
        return False, "grid close missing"
    insert_at = start.end() + end.start()
    block = newline + '                <div class="sb-new-batch"></div>' + newline + cards.replace("\n", newline)
    text = text[:insert_at] + block + text[insert_at:]
    write(path, text)
    return True, "ok"


def main():
    created = 0
    for recipe in RECIPES:
        # recipes live at the root URL shape now, so the built page drops the
        # one "../" level it used to need inside /recipes/
        path = os.path.join(ROOT, recipe["slug"] + ".html")
        page = recipe_page(recipe)
        write(path, page.replace('href="../', 'href="').replace('src="../', 'src="'))
        created += 1

    for post in POSTS:
        path = os.path.join(ROOT, post["slug"])
        write(path, post_page(post))
        created += 1

    # Footer social row + i18n runtime on every existing page.
    touched = 0
    for path in html_files():
        text = read(path)
        original = text
        text = add_footer_social(text)
        prefix = "../" if os.path.basename(os.path.dirname(path)) == "recipes" else "./"
        text = add_i18n_script(text, prefix)
        if text != original:
            write(path, text)
            touched += 1

    # Category + homepage wiring.
    categories = ["pasta.html", "onepot.html", "vegetarian.html"]
    grid_start = r'<div class="recipe-grid" style="margin-top: 30px;">'

    index_cards = "".join(recipe_card(r, "./") for r in RECIPES)
    report = []
    ok, reason = inject_cards(
        os.path.join(ROOT, "index.html"),
        r'<div class="recipe-grid" id="full-recipe-grid"',
        GRID_END,
        index_cards,
    )
    report.append(("index.html", ok, reason))

    for page in categories:
        cat = {"pasta.html": "pasta", "onepot.html": "one-pot", "vegetarian.html": "vegetarian"}[page]
        subset = [r for r in RECIPES if cat in r["cats"].split(" ")]
        cards = "".join(recipe_card(r, "./") for r in subset)
        ok, reason = inject_cards(os.path.join(ROOT, page), grid_start, GRID_END, cards)
        report.append((page, ok, reason))

    posts_cards = "".join(blog_card(p) for p in POSTS)
    ok, reason = inject_cards(os.path.join(ROOT, "blog.html"), r'<div class="blog-grid">', BLOG_END, posts_cards)
    report.append(("blog.html", ok, reason))

    # Sitemap.
    sitemap_path = os.path.join(ROOT, "sitemap.xml")
    sitemap = read(sitemap_path)
    entries = []
    for recipe in RECIPES:
        entries.append((SITE + recipe["slug"] + ".html", recipe_dates(recipe["slug"])[1], "0.8"))
    for post in POSTS:
        entries.append((SITE + post["slug"], history_dates(post["slug"])[1], "0.6"))
    added = 0
    for loc, lastmod, priority in entries:
        if loc in sitemap:
            continue
        block = (
            "  <url>\r\n"
            "    <loc>%s</loc>\r\n"
            "    <lastmod>%s</lastmod>\r\n"
            "    <priority>%s</priority>\r\n"
            "  </url>\r\n" % (loc, lastmod, priority)
        )
        sitemap = sitemap.replace("</urlset>", block + "</urlset>")
        added += 1
    write(sitemap_path, sitemap)

    print("pages created:", created)
    print("existing pages touched:", touched)
    print("sitemap entries added:", added)
    for page, ok, reason in report:
        print("wiring %-14s %s (%s)" % (page, "OK" if ok else "SKIP", reason))


if __name__ == "__main__":
    main()
