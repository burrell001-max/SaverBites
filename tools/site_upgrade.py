# -*- coding: utf-8 -*-
"""Bring every English page up to the current header, analytics and ad layout.

Run from the repository root:  python tools/site_upgrade.py

What it does, idempotently, for every English page (root and legacy /recipes/):
  * replaces the site header with one canonical header: logo, mobile Menu
    toggle, Home, Recipes dropdown, Tools dropdown, Guides link, the language
    switcher mount, then Contact -- so Tools/Recipes/Guides sit next to the
    switcher, as the brief asks;
  * adds the GoatCounter snippet once, before </body>;
  * reserves a fixed-height ad slot above the footer (never next to the nav or
    a button), so a future ad cannot shift the layout;
  * adds WebSite + Organization structured data to the homepage and Blog
    structured data to the blog index.
"""

import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://burrell001-max.github.io/SaverBites/"

HEADER_RE = re.compile(r'[ \t]*<header class="site-header">.*?</header>', re.S)
GOAT = ('    <script data-goatcounter="https://yesno.goatcounter.com/count" '
        'async src="//gc.zgo.at/count.js"></script>')

AD_BLOCK = """    <div class="ad-wrap">
        <div class="ad-slot ad-leaderboard" role="complementary" aria-label="Advertisement">Advertisement</div>
    </div>
"""


def header(prefix, active):
    def cls(path):
        return " active" if active == path else ""

    return """    <header class="site-header">
        <div class="header-container">
            <a href="%(p)sindex.html" class="logo">SAVER<span class="logo-accent" style="color: var(--accent-color);">BITES</span></a>
            <button class="navtog" id="sb-navtog" type="button" aria-expanded="false" aria-controls="sb-nav">Menu</button>
            <nav class="nav" id="sb-nav" aria-label="Main">
                <a href="%(p)sindex.html" class="nav-link%(home)s">Home</a>

                <div class="navutil">
                    <div class="dd">
                        <button class="ddbtn" id="sb-recipesbtn" type="button" aria-expanded="false" aria-haspopup="true" aria-controls="sb-recipesmenu"><span>Recipes</span> <span aria-hidden="true">&#9662;</span></button>
                        <div class="ddmenu" id="sb-recipesmenu" role="menu">
                            <div class="ddgroup" role="none">
                                <div class="grp">Categories</div>
                                <a role="menuitem" href="%(p)spasta.html"%(pasta)s>Pasta Dishes</a>
                                <a role="menuitem" href="%(p)sonepot.html"%(onepot)s>One Pot Meals</a>
                                <a role="menuitem" href="%(p)svegetarian.html"%(veg)s>Vegetarian</a>
                                <a role="menuitem" href="%(p)sindex.html#full-recipe-grid">Under $10</a>
                                <a role="menuitem" href="%(p)sindex.html">All Recipes</a>
                            </div>
                        </div>
                    </div>

                    <div class="dd">
                        <button class="ddbtn" id="sb-toolsbtn" type="button" aria-expanded="false" aria-haspopup="true" aria-controls="sb-toolsmenu"><span>Tools</span> <span aria-hidden="true">&#9662;</span></button>
                        <div class="ddmenu" id="sb-toolsmenu" role="menu">
                            <div class="ddgroup" role="none">
                                <div class="grp">Recipes &amp; Guides</div>
                                <a role="menuitem" href="%(p)sblog.html"%(blog)s>Blog</a>
                                <a role="menuitem" href="%(p)sabout.html"%(about)s>About</a>
                                <a role="menuitem" href="%(p)scontact.html"%(contact)s>Contact</a>
                            </div>
                            <div class="ddgroup" role="none">
                                <div class="grp">Site</div>
                                <a role="menuitem" href="%(p)sprivacy.html"%(privacy)s>Privacy Policy</a>
                                <a role="menuitem" href="%(p)sterms.html"%(terms)s>Terms</a>
                            </div>
                        </div>
                    </div>

                    <a class="nav-link nav-guides%(blog)s" href="%(p)sblog.html">Guides</a>
                    <div class="sb-lang-mount" id="sb-lang-mount"></div>
                    <a class="nav-link nav-contact%(contact)s" href="%(p)scontact.html">Contact</a>
                </div>
            </nav>
        </div>
    </header>""" % {
        "p": prefix,
        "home": cls("index.html"),
        "pasta": cls("pasta.html"),
        "onepot": cls("onepot.html"),
        "veg": cls("vegetarian.html"),
        "blog": cls("blog.html"),
        "about": cls("about.html"),
        "contact": cls("contact.html"),
        "privacy": cls("privacy.html"),
        "terms": cls("terms.html"),
    }


def add_json_ld(text, name):
    """Insert page-type structured data once, before </head>."""
    if ('"@type": "WebSite"' in text or '"@type": "Blog"' in text
            or '"@type": "CollectionPage"' in text):
        return text
    if name == "index.html":
        data = {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "WebSite",
                    "@id": SITE + "#website",
                    "name": "SaverBites",
                    "alternateName": "SaverBites Budget Kitchen",
                    "url": SITE,
                    "description": "SaverBites prices home cooking down to the gram, the millilitre and the grocery receipt line item.",
                    "inLanguage": "en",
                    "publisher": {"@id": SITE + "#organization"},
                },
                {
                    "@type": "Organization",
                    "@id": SITE + "#organization",
                    "name": "SaverBites",
                    "url": SITE,
                    "logo": SITE + "favicon.ico",
                    "sameAs": [
                        "https://www.facebook.com/AmazeCentral1",
                        "https://www.pinterest.com/FashionTrendsforward/",
                        "https://www.instagram.com/amazing_top_deals/",
                    ],
                },
            ],
        }
    elif name == "blog.html":
        data = {
            "@context": "https://schema.org",
            "@type": "Blog",
            "@id": SITE + "blog.html#blog",
            "name": "SaverBites Guides",
            "url": SITE + "blog.html",
            "description": "Practical guides to food savings, meal planning, budget recipes, shopping and kitchen hacks.",
            "inLanguage": "en",
            "publisher": {
                "@type": "Organization",
                "name": "SaverBites",
                "url": SITE,
            },
        }
    else:
        return text
    block = (
        '    <script type="application/ld+json">\n'
        + json.dumps(data, indent=4, ensure_ascii=False)
        + "\n    </script>\n"
    )
    return text.replace("</head>", block + "</head>", 1)


def upgrade(path, prefix, name, active):
    with open(path, encoding="utf-8", newline="") as handle:
        text = handle.read()
    original = text

    if HEADER_RE.search(text):
        text = HEADER_RE.sub(header(prefix, active), text, count=1)
    else:
        print("  no header:", path)

    if "goatcounter" not in text:
        text = text.replace("</body>", GOAT + "\n</body>", 1)

    if "ad-slot" not in text:
        # reserved space sits on the page itself, above the footer: never next
        # to the navigation or a call-to-action button
        marker = re.search(r"[ \t]*<footer\b", text)
        if marker:
            text = text[:marker.start()] + "\n" + AD_BLOCK + text[marker.start():]
        elif "</main>" in text:
            text = text.replace("</main>", "</main>\n\n" + AD_BLOCK, 1)

    text = add_json_ld(text, name)

    if text != original:
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        return True
    return False


def main():
    changed = 0
    files = sorted(glob.glob(os.path.join(ROOT, "*.html")))
    files += sorted(glob.glob(os.path.join(ROOT, "recipes", "*.html")))
    for path in files:
        rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
        if rel.startswith("recipes/"):
            prefix = "../"
        else:
            prefix = ""
        name = os.path.basename(path)
        active = name if prefix == "" else ""
        if upgrade(path, prefix, name, active):
            changed += 1
    print("pages updated:", changed, "of", len(files))


if __name__ == "__main__":
    main()
