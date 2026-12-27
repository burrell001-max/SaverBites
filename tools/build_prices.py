# -*- coding: utf-8 -*-
"""Builds prices.json from the unit costs printed in the recipe ledgers.

Every ledger row on a recipe page must map to exactly one entry below; the
script stops with an error if a recipe has a row that is not mapped, so the
tracker cannot quietly drift out of date. Unit costs are copied verbatim:
nothing is averaged, rounded or guessed. Every price is an estimate, not a store
check, and no store, city, date or package size is recorded. `provenance` names
the recipe page and the ledger row label each price was read from.

    python tools/build_prices.py
"""

import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from price_audit import LIST_PAGES, ledger_row_id, ledger_rows  # noqa: E402

# name, unit, unitCost (None = the ledger gives no per-unit price), labels the
# entry covers, and an optional note. Conflicting unit costs for one ingredient
# are kept together with unitCost None and a "conflicts" list.
ENTRIES = [
    # --- pasta -------------------------------------------------------------
    {
        "name": "Dry pasta",
        "unit": "g",
        "unitCost": None,
        "conflicts": [
            {"unitCost": 0.0015, "labels": [
                "Dry Penne or Rigatoni Shapes", "Dry Spaghetti Grains",
                "Dry Long Linguine Grains"]},
            {"unitCost": 0.0025, "labels": ["Dried Ziti or Penne Pasta"]},
            {"unitCost": 0.003, "labels": [
                "Tonnarelli or Spaghetti No. 5", "Rigatoni or Spaghetti No. 5",
                "Long pasta (spaghetti or fettuccine)"]},
        ],
        "note": "Three different unit costs are used across the audits; see the conflicts list.",
    },
    # --- tomato / vegetables ----------------------------------------------
    {"name": "Canned crushed tomatoes", "unit": "g", "unitCost": 0.0015,
     "ledgerLabels": ["Crushed Tomato Canvas (Canned)", "Crushed Tomatoes (Canned)",
                      "Canned Crushed Tomato Base", "Canned Crushed Tomatoes"]},
    {"name": "Tomato paste", "unit": "g", "unitCost": 0.011,
     "ledgerLabels": ["Tomato Paste Concentrate"]},
    {"name": "Yellow onion", "unit": "g", "unitCost": 0.0014,
     "ledgerLabels": ["Yellow Onion & Allium Base", "Yellow Onion (Thinly Sliced)"]},
    {"name": "Mirepoix base (onion, carrot, celery)", "unit": "g", "unitCost": 0.002,
     "ledgerLabels": ["Mirepoix Base (Onions, Carrots, Celery)",
                      "Aromatic Base (Onions, Carrots, Celery)"]},
    {"name": "Russet potato", "unit": "g", "unitCost": 0.0016,
     "ledgerLabels": ["Russet Potato (Starch Binder)"]},
    {"name": "Fresh garlic", "unit": "g", "unitCost": 0.006,
     "ledgerLabels": ["Fresh Garlic Bulbs (Slipped)", "Fresh garlic"]},
    {"name": "Fresh lemons", "unit": "each", "unitCost": 0.40,
     "ledgerLabels": ["Fresh Lemons (Zest & Juice)"]},
    {"name": "Fresh lemon juice (1 large lemon)", "unit": "each", "unitCost": 0.45,
     "ledgerLabels": ["Fresh Lemon Juice"]},
    # --- dairy -------------------------------------------------------------
    {"name": "Low-moisture mozzarella", "unit": "g", "unitCost": 0.0095,
     "ledgerLabels": ["Low-Moisture Block Mozzarella (Shredded)"]},
    {"name": "Grated Parmesan", "unit": "g", "unitCost": 0.018,
     "ledgerLabels": ["Grated Parmesan"]},
    {"name": "Pecorino Romano", "unit": "g", "unitCost": 0.021,
     "ledgerLabels": ["Pecorino Romano (Finely Grated)"]},
    {"name": "Pecorino Romano / Parmesan blend", "unit": "g", "unitCost": 0.020,
     "ledgerLabels": ["Pecorino Romano / Parmesan Mix"],
     "note": "A two-cheese blend, so it is tracked separately from pure Pecorino."},
    {"name": "Whole milk", "unit": "ml", "unitCost": 0.0012,
     "ledgerLabels": ["Whole Milk Liquefaction Asset"]},
    {"name": "Unsalted butter + vegetable oil", "unit": "each", "unitCost": 0.008,
     "ledgerLabels": ["Unsalted butter + vegetable oil"],
     "note": "The ledger prices the 30 g butter + 15 ml oil line at $0.008 per unit, so the unit is the combined portion."},
    # --- meat / protein ----------------------------------------------------
    {"name": "Beef chuck / stew meat", "unit": "g", "unitCost": 0.014,
     "ledgerLabels": ["Beef Chuck / Stew Meat Assets"]},
    {"name": "Lean ground beef (80/20)", "unit": "g", "unitCost": 0.011,
     "ledgerLabels": ["Lean Ground Beef (80/20)"]},
    {"name": "Guanciale or pancetta", "unit": "g", "unitCost": 0.028,
     "ledgerLabels": ["Guanciale or Pancetta Asset"]},
    {"name": "Skin-on, bone-in chicken thighs", "unit": "g", "unitCost": 0.005,
     "ledgerLabels": ["Skin-On, Bone-In Chicken Thighs"]},
    {"name": "Extra-firm tofu", "unit": "g", "unitCost": 0.004,
     "ledgerLabels": ["Extra-Firm Block Tofu"]},
    {"name": "Red kidney beans (canned, drained)", "unit": "g", "unitCost": 0.0016,
     "ledgerLabels": ["Red Kidney Beans (Canned/Drained)"]},
    {"name": "Dried chickpeas", "unit": "g", "unitCost": 0.002,
     "ledgerLabels": ["Dried Chickpeas (Garbanzo)"]},
    {"name": "Dry brown / green lentils", "unit": "g", "unitCost": 0.003,
     "ledgerLabels": ["Dry Brown/Green Lentils"]},
    {"name": "Pearled barley", "unit": "g", "unitCost": 0.002,
     "ledgerLabels": ["Pearled Barley (Dry Grain Asset)"]},
    # --- pantry ------------------------------------------------------------
    {"name": "Tahini", "unit": "g", "unitCost": 0.014,
     "ledgerLabels": ["Tahini (Sesame Paste Base)"]},
    {"name": "Cornstarch", "unit": "g", "unitCost": 0.005,
     "ledgerLabels": ["Cornstarch Coating Substrate"]},
    {"name": "All-purpose flour", "unit": "g", "unitCost": 0.001,
     "ledgerLabels": ["All-Purpose Flour Substrate"]},
    {"name": "Dark soy sauce", "unit": "ml", "unitCost": 0.008,
     "ledgerLabels": ["Dark Soy Sauce Base"]},
    {"name": "Olive or neutral cooking oil", "unit": "ml", "unitCost": 0.008,
     "ledgerLabels": ["Pure Olive/Neutral Oil Lipid Matrix"]},
    {"name": "Toasted sesame oil", "unit": "ml", "unitCost": 0.024,
     "ledgerLabels": ["Toasted Sesame Oil Drizzle"]},
    {"name": "Black pepper", "unit": "g", "unitCost": 0.015,
     "ledgerLabels": ["Whole Black Peppercorns", "Coarsely Cracked Black Pepper"]},
    # --- line items the ledgers price as a single amount --------------------
    {"name": "Yellow onion & dried herbs", "unit": "g", "unitCost": 0.002258,
     "ledgerLabels": ["Yellow Onion & Dried Herbs"],
     "derived": {"page": "baked-ziti-efficiency.html", "amount": "150g / 5g",
                 "total": 0.35, "quantity": 155},
     "note": "Derived: the baked-ziti row prices 150 g onion + 5 g dried herbs at $0.35, "
             "so this is the cost of one gram of the combined onion-and-herb portion, "
             "not of plain onion (yellow onion alone is listed separately at $0.0014/g); "
             "the per-lb column is per pound of that same mixture. "
             "$0.35 ÷ 155 g = $0.002258/g."},
    {"name": "Yellow onion & fresh garlic", "unit": "each", "unitCost": 0.003,
     "ledgerLabels": ["Yellow Onion & Fresh Garlic"],
     "note": "The ledger prices the 150 g onion + 15 g garlic line at $0.003 per unit, so the unit is the combined portion."},
    {"name": "Garlic & vegetable cooking oil", "unit": "each", "unitCost": None,
     "ledgerLabels": ["Garlic & Vegetable Cooking Oil"],
     "note": "Logged as one line item at $0.15; the ledger states no per-unit price."},
    {"name": "Tomato paste & soy sauce", "unit": "each", "unitCost": None,
     "ledgerLabels": ["Tomato Paste Concentrate & Soy Sauce"],
     "note": "Logged as one line item at $0.45; the ledger states no per-unit price."},
    {"name": "All-purpose flour & butter roux", "unit": "g", "unitCost": 0.006667,
     "ledgerLabels": ["All-Purpose Flour & Butter Roux"],
     "derived": {"page": "creamy-tomato-pasta.html", "amount": "15g / 15g",
                 "total": 0.20, "quantity": 30},
     "note": "Derived: the creamy-tomato row prices 15 g flour + 15 g butter at $0.20, "
             "so this is the cost of one gram of the combined roux (flour and butter "
             "together), not of plain flour (all-purpose flour alone is listed "
             "separately at $0.001/g); the per-lb column is per pound of that same "
             "mixture. $0.20 ÷ 30 g = $0.006667/g."},
    {"name": "Granulated sugar / rice vinegar", "unit": "each", "unitCost": None,
     "ledgerLabels": ["Granulated Sugar / Rice Vinegar"],
     "note": "Logged as one line item at $0.12; the ledger states no per-unit price."},
    {"name": "Fresh garlic & olive oil drizzle", "unit": "each", "unitCost": None,
     "ledgerLabels": ["Fresh Garlic & Olive Oil Drizzle"],
     "note": "Logged as one line item at $0.28; the ledger states no per-unit price."},
    {"name": "Garlic, oregano & cooking oil", "unit": "each", "unitCost": None,
     "ledgerLabels": ["Garlic, Oregano, Cooking Lipid"],
     "note": "Logged as one line item at $0.15; the ledger states no per-unit price."},
    {"name": "Spice mix (chili, cumin, cocoa)", "unit": "g", "unitCost": 0.014,
     "ledgerLabels": ["Spice Substrate Matrix (Chili, Cumin, Cocoa)"],
     "derived": {"page": "chili-con-carne-bean-ratio.html", "amount": "25g",
                 "total": 0.35, "quantity": 25},
     "note": "Derived: the chili row prices 25 g at $0.35; $0.35 ÷ 25 g = $0.014/g."},
    {"name": "Crushed red pepper flakes", "unit": "g", "unitCost": 0.016667,
     "ledgerLabels": ["Crushed Red Pepper / Chili Flakes"],
     "derived": {"page": "garlic-oil-pasta.html", "amount": "3g",
                 "total": 0.05, "quantity": 3},
     "note": "Derived: the garlic-oil row prices 3 g at $0.05; $0.05 ÷ 3 g = $0.016667/g."},
    {"name": "Fresh parsley", "unit": "g", "unitCost": 0.01,
     "ledgerLabels": ["Fresh Parsley / Pantry Herb Stock"],
     "derived": {"page": "garlic-oil-pasta.html", "amount": "10g",
                 "total": 0.10, "quantity": 10},
     "note": "Derived: the garlic-oil row prices 10 g at $0.10; $0.10 ÷ 10 g = $0.01/g."},
    {"name": "Garlic powder & sea salt", "unit": "g", "unitCost": 0.01,
     "ledgerLabels": ["Garlic Powder & Sea Salt"],
     "derived": {"page": "lemon-pepper-chicken.html", "amount": "10g",
                 "total": 0.10, "quantity": 10},
     "note": "Derived: the lemon-pepper row prices 10 g at $0.10; $0.10 ÷ 10 g = $0.01/g."},
    {"name": "Bouillon & aromatics", "unit": "each", "unitCost": None,
     "ledgerLabels": ["Beef Bouillon Base & Aromatics", "Vegetable Bouillon & Spices",
                      "Vegetable Bouillon Extract & Water"],
     "note": "Logged as one line item per recipe ($0.12-$0.25); the ledgers state no per-unit price."},
    {"name": "Kosher salt & water", "unit": "each", "unitCost": None,
     "ledgerLabels": ["Kosher Salt & Water asset"],
     "note": "Logged as one line item at $0.02; the ledger states no per-unit price."},
    {"name": "Baking soda", "unit": "g", "unitCost": 0.002,
     "ledgerLabels": ["Baking Soda (Alkaline Catalyst)"],
     "derived": {"page": "homemade-hummus.html", "amount": "5g",
                 "total": 0.01, "quantity": 5},
     "note": "Derived: the homemade-hummus row prices 5 g at $0.01; "
             "$0.01 ÷ 5 g = $0.002/g."},
]


MONEY_UNIT = re.compile(r"\$\s*(\d+(?:\.\d+)?)\s*/\s*(g|ml|unit|each)", re.I)
MONEY = re.compile(r"\$(\d+(?:\.\d+)?)")


def slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def printed_unit_cost(cells):
    """(per-unit cost, unit) printed in a ledger row, or None when it prints none."""
    match = MONEY_UNIT.search(cells[2])
    if not match:
        return None
    unit = match.group(2).lower()
    if unit == "unit":
        unit = "each"  # the ledgers write "per unit" for a single item
    return float(match.group(1)), unit


def derived_unit_cost(entry, page, cells):
    """The entry's own derivation of this row, when the row is its basis."""
    derived = entry.get("derived")
    quantity = float(derived.get("quantity") or 0) if derived else 0
    if not derived or page != derived.get("page") or not quantity:
        return None
    if cells[1] != derived.get("amount"):
        return None  # a different amount is priced, so the quotient would differ
    total = MONEY.search(cells[3])
    if not total:
        return None
    return round(float(total.group(1)) / quantity, 6)


def main():
    label_map = {}
    for entry in ENTRIES:
        labels = list(entry.get("ledgerLabels", []))
        for conflict in entry.get("conflicts", []):
            labels += conflict["labels"]
        for label in labels:
            if label in label_map:
                sys.exit("duplicate ledger label mapped twice: %s" % label)
            label_map[label] = entry

    sources = {}  # entry -> [(ledger row label, page printing it)]
    missing = []
    for path in sorted(glob.glob(os.path.join(ROOT, "*.html"))):
        page = os.path.basename(path)
        if page in LIST_PAGES:
            continue
        rows = ledger_rows(open(path, encoding="utf-8").read(), detect_5col=False)
        for row in rows:
            label = row[0]
            if label not in label_map:
                missing.append("%s: %s" % (page, label))
                continue
            sources.setdefault(id(label_map[label]), []).append((label, page))
    if missing:
        sys.exit("unmapped ledger rows:\n  " + "\n  ".join(missing))

    note = ("All unit costs are estimates based on the ingredient ledgers on the recipe pages. "
            "They are not store-checked prices; no store, city, date or package size is recorded. "
            "Prices vary by store, region and season.")
    ingredients = []
    for entry in ENTRIES:
        pairs = sources.get(id(entry), [])
        recipes = sorted({page for _label, page in pairs})
        if not recipes:
            sys.exit("entry matches no ledger row: %s" % entry["name"])
        item = {
            "name": entry["name"],
            "slug": slugify(entry["name"]),
            "unit": entry["unit"],
            "unitCost": entry["unitCost"],
            "checked": "Estimate",
            "store": "estimate only, not store-checked",
            "recipes": recipes,
            "ledgerLabels": entry.get("ledgerLabels", []),
        }
        # the ledger row that printed the figure, the page carrying it, and the
        # id that row is given, so the note can link straight to it
        item["provenance"] = [
            {"label": label, "page": page, "id": ledger_row_id(label)}
            for label, page in pairs
        ]
        if entry.get("note"):
            item["note"] = entry["note"]
        if entry.get("derived"):
            item["derived"] = entry["derived"]
        if entry.get("conflicts"):
            item["conflicts"] = [
                {
                    "unitCost": conflict["unitCost"],
                    "labels": conflict["labels"],
                    "recipes": sorted(
                        {page for label, page in pairs if label in conflict["labels"]}
                    ),
                }
                for conflict in entry["conflicts"]
            ]
        ingredients.append(item)

    ingredients.sort(key=lambda item: item["name"].lower())
    data = {
        "note": note,
        "ingredients": ingredients,
    }
    out = os.path.join(ROOT, "prices.json")
    with open(out, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print("wrote prices.json: %d ingredients covering %d recipe pages"
          % (len(ingredients), len({p for item in ingredients for p in item["recipes"]})))


if __name__ == "__main__":
    main()
