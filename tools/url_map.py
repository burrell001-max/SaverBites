# -*- coding: utf-8 -*-
"""Canonical URLs for recipe pages that were published twice.

Each recipe below exists as /<slug>.html (the full document, with the
Auditor's Notes section) and as /recipes/<slug>.html (an older, trimmed copy
that is missing that section). The root page owns the URL: the /recipes/ copy
is canonicalised to it and kept on disk only so old links keep working.

The remaining /recipes/ pages have no root counterpart and stay canonical.
"""

DUPLICATE_RECIPES = {
    "recipes/aglio-e-olio-pantry-staples.html": "aglio-e-olio-pantry-staples.html",
    "recipes/baked-ziti-efficiency.html": "baked-ziti-efficiency.html",
    "recipes/beef-and-barley-stew.html": "beef-and-barley-stew.html",
    "recipes/brown-butter-sage-matrix.html": "brown-butter-sage-matrix.html",
    "recipes/budget-jambalaya.html": "budget-jambalaya.html",
    "recipes/budget-pasta-salad-matrix.html": "budget-pasta-salad-matrix.html",
    "recipes/bulk-pasta-boxed-vs-fresh.html": "bulk-pasta-boxed-vs-fresh.html",
    "recipes/cacio-e-pepe-blueprint.html": "cacio-e-pepe-blueprint.html",
    "recipes/carbonara-hard-cheese-guanciale.html": "carbonara-hard-cheese-guanciale.html",
    "recipes/chana-masala-budget.html": "chana-masala-budget.html",
    "recipes/chili-con-carne-bean-ratio.html": "chili-con-carne-bean-ratio.html",
    "recipes/coconut-curry-chickpeas.html": "coconut-curry-chickpeas.html",
    "recipes/creamy-tomato-pasta.html": "creamy-tomato-pasta.html",
    "recipes/crispy-tofu.html": "crispy-tofu.html",
    "recipes/dry-vs-canned-black-beans.html": "dry-vs-canned-black-beans.html",
    "recipes/egg-fried-rice-economics.html": "egg-fried-rice-economics.html",
    "recipes/garlic-oil-pasta.html": "garlic-oil-pasta.html",
    "recipes/garlic-parmesan-noodles.html": "garlic-parmesan-noodles.html",
    "recipes/homemade-hummus.html": "homemade-hummus.html",
    "recipes/lemon-pepper-chicken.html": "lemon-pepper-chicken.html",
    "recipes/lentil-and-sausage-stew.html": "lentil-and-sausage-stew.html",
    "recipes/lentil-bolognese.html": "lentil-bolognese.html",
    "recipes/loaded-lentil-stew.html": "loaded-lentil-stew.html",
    "recipes/one-pan-pasta.html": "one-pan-pasta.html",
    "recipes/one-pot-chicken-and-rice.html": "one-pot-chicken-and-rice.html",
    "recipes/peanut-butter-noodle-sauce.html": "peanut-butter-noodle-sauce.html",
    "recipes/potato-frittata-efficiency.html": "potato-frittata-efficiency.html",
    "recipes/red-sauce-audit-whole-tomatoes.html": "red-sauce-audit-whole-tomatoes.html",
    "recipes/roasted-chickpea-audit.html": "roasted-chickpea-audit.html",
    "recipes/savory-oat-congee.html": "savory-oat-congee.html",
    "recipes/sheet-pan-seasonal-audit.html": "sheet-pan-seasonal-audit.html",
    "recipes/skillet-fajita-rice.html": "skillet-fajita-rice.html",
    "recipes/stovetop-mac-and-cheese.html": "stovetop-mac-and-cheese.html",
    "recipes/stretching-the-protein-bolognese.html": "stretching-the-protein-bolognese.html",
    "recipes/zero-waste-pesto.html": "zero-waste-pesto.html",
}


def canonical_path(rel_path):
    """Canonical site-relative path for a page (identity unless duplicated)."""
    return DUPLICATE_RECIPES.get(rel_path, rel_path)
