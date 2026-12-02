# -*- coding: utf-8 -*-
"""Canonical URLs for recipe pages that were published twice.

Every recipe below is published at the root URL shape, /<slug>.html, and still
has a /recipes/<slug>.html file on disk. The root page owns the URL: the
/recipes/ copy is canonicalised to it and kept only so old links keep working.

Most /recipes/ copies are older, trimmed documents (missing the Auditor's
Notes section); the rest were moved out of /recipes/ unchanged, so every
recipe now lives at one URL shape in all ten locales.
"""

DUPLICATE_RECIPES = {
    "recipes/aglio-e-olio-pantry-staples.html": "aglio-e-olio-pantry-staples.html",
    "recipes/baked-banana-oat-bars.html": "baked-banana-oat-bars.html",
    "recipes/baked-bean-cornbread-skillet.html": "baked-bean-cornbread-skillet.html",
    "recipes/baked-ziti-efficiency.html": "baked-ziti-efficiency.html",
    "recipes/beef-and-barley-stew.html": "beef-and-barley-stew.html",
    "recipes/beef-cabbage-rice-bowl.html": "beef-cabbage-rice-bowl.html",
    "recipes/brown-butter-sage-matrix.html": "brown-butter-sage-matrix.html",
    "recipes/budget-jambalaya.html": "budget-jambalaya.html",
    "recipes/budget-pasta-salad-matrix.html": "budget-pasta-salad-matrix.html",
    "recipes/budget-shakshuka.html": "budget-shakshuka.html",
    "recipes/bulk-pasta-boxed-vs-fresh.html": "bulk-pasta-boxed-vs-fresh.html",
    "recipes/cabbage-egg-noodle-stir-fry.html": "cabbage-egg-noodle-stir-fry.html",
    "recipes/cacio-e-pepe-blueprint.html": "cacio-e-pepe-blueprint.html",
    "recipes/carbonara-hard-cheese-guanciale.html": "carbonara-hard-cheese-guanciale.html",
    "recipes/chana-masala-budget.html": "chana-masala-budget.html",
    "recipes/chicken-chickpea-curry-pot.html": "chicken-chickpea-curry-pot.html",
    "recipes/chili-con-carne-bean-ratio.html": "chili-con-carne-bean-ratio.html",
    "recipes/coconut-curry-chickpeas.html": "coconut-curry-chickpeas.html",
    "recipes/creamy-tomato-pasta.html": "creamy-tomato-pasta.html",
    "recipes/creamy-tuscan-butter-beans.html": "creamy-tuscan-butter-beans.html",
    "recipes/crispy-tofu.html": "crispy-tofu.html",
    "recipes/dry-vs-canned-black-beans.html": "dry-vs-canned-black-beans.html",
    "recipes/egg-fried-rice-economics.html": "egg-fried-rice-economics.html",
    "recipes/garlic-oil-pasta.html": "garlic-oil-pasta.html",
    "recipes/garlic-parmesan-noodles.html": "garlic-parmesan-noodles.html",
    "recipes/garlicky-white-bean-toast.html": "garlicky-white-bean-toast.html",
    "recipes/golden-turmeric-rice-pilaf.html": "golden-turmeric-rice-pilaf.html",
    "recipes/greek-lentil-soup.html": "greek-lentil-soup.html",
    "recipes/homemade-hummus.html": "homemade-hummus.html",
    "recipes/lemon-pepper-chicken.html": "lemon-pepper-chicken.html",
    "recipes/lentil-and-sausage-stew.html": "lentil-and-sausage-stew.html",
    "recipes/lentil-bolognese.html": "lentil-bolognese.html",
    "recipes/loaded-lentil-stew.html": "loaded-lentil-stew.html",
    "recipes/mushroom-barley-risotto-pot.html": "mushroom-barley-risotto-pot.html",
    "recipes/one-pan-pasta.html": "one-pan-pasta.html",
    "recipes/one-pot-chicken-and-rice.html": "one-pot-chicken-and-rice.html",
    "recipes/peanut-butter-noodle-sauce.html": "peanut-butter-noodle-sauce.html",
    "recipes/peanut-sesame-cucumber-noodles.html": "peanut-sesame-cucumber-noodles.html",
    "recipes/potato-frittata-efficiency.html": "potato-frittata-efficiency.html",
    "recipes/red-sauce-audit-whole-tomatoes.html": "red-sauce-audit-whole-tomatoes.html",
    "recipes/roasted-chickpea-audit.html": "roasted-chickpea-audit.html",
    "recipes/sausage-pepper-tray-bake.html": "sausage-pepper-tray-bake.html",
    "recipes/savory-oat-congee.html": "savory-oat-congee.html",
    "recipes/sheet-pan-chicken-and-roots.html": "sheet-pan-chicken-and-roots.html",
    "recipes/sheet-pan-seasonal-audit.html": "sheet-pan-seasonal-audit.html",
    "recipes/skillet-fajita-rice.html": "skillet-fajita-rice.html",
    "recipes/slow-cooker-pinto-bean-soup.html": "slow-cooker-pinto-bean-soup.html",
    "recipes/smoky-black-bean-sweet-potato-tacos.html": "smoky-black-bean-sweet-potato-tacos.html",
    "recipes/spiced-carrot-red-lentil-dal.html": "spiced-carrot-red-lentil-dal.html",
    "recipes/spinach-feta-filo-pie.html": "spinach-feta-filo-pie.html",
    "recipes/stovetop-mac-and-cheese.html": "stovetop-mac-and-cheese.html",
    "recipes/stretching-the-protein-bolognese.html": "stretching-the-protein-bolognese.html",
    "recipes/tomato-bread-soup.html": "tomato-bread-soup.html",
    "recipes/tuna-white-bean-pasta.html": "tuna-white-bean-pasta.html",
    "recipes/zero-waste-pesto.html": "zero-waste-pesto.html",
}


def canonical_path(rel_path):
    """Canonical site-relative path for a page (identity unless duplicated)."""
    return DUPLICATE_RECIPES.get(rel_path, rel_path)
