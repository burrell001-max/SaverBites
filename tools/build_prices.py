# -*- coding: utf-8 -*-
"""Builds prices.json from the unit costs printed in the recipe ledgers.

Every ledger row on a recipe page must map to exactly one entry below; the
script fails loudly if a recipe gains a row that is not mapped, so the tracker
cannot quietly drift out of date. Unit costs are copied verbatim -- nothing is
averaged, rounded or guessed. `checked`, `store` and `lastUpdated` are carried
over from the prices.json already on disk once a human has filled them in, so a
rebuild never wipes verified data; they stay "TODO" until then. `history`
records the ledger price the first time it is seen and again only when it
moves, so the first-seen date is never overwritten; `lastConfirmed` holds the
date of the most recent check of that row, separately from the history, so a
routine rebuild leaves prices.json byte-for-byte unchanged. `provenance` names
the recipe page and the ledger row label each price was read from, so a reader
can open that audit and check the figure.

Sightings are seeded from the ledgers' own git history: a price first appears
on the day the commit that carried it was made, not on the day this script
happened to run. Only values already committed are read back, so an old price
is never reconstructed; if git cannot read the history (a source zip has no
`.git`) the history already on disk is left exactly as it is. The scan runs
only for rows whose current price has no dated observation yet, or when
`--seed` asks for every row, so a routine rebuild does not depend on git.

    python tools/build_prices.py
    python tools/build_prices.py --confirm             # checked today
    python tools/build_prices.py --confirm 2026-12-04  # checked that day
    python tools/build_prices.py --seed                # re-derive first-seen dates
"""

import datetime
import glob
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from price_audit import LIST_PAGES, ledger_rows  # noqa: E402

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
     "ledgerLabels": ["Grated Parmesan"],
     # the 2026-12-06 wording cleanup renamed these rows without repricing them,
     # so the sighting dates include the name the ledger used before
     "previousLabels": ["Grated Parmesan Asset"]},
    {"name": "Pecorino Romano", "unit": "g", "unitCost": 0.021,
     "ledgerLabels": ["Pecorino Romano (Finely Grated)"]},
    {"name": "Pecorino Romano / Parmesan blend", "unit": "g", "unitCost": 0.020,
     "ledgerLabels": ["Pecorino Romano / Parmesan Mix"],
     "note": "A two-cheese blend, so it is tracked separately from pure Pecorino."},
    {"name": "Whole milk", "unit": "ml", "unitCost": 0.0012,
     "ledgerLabels": ["Whole Milk Liquefaction Asset"]},
    {"name": "Unsalted butter + vegetable oil", "unit": "each", "unitCost": 0.008,
     "ledgerLabels": ["Unsalted butter + vegetable oil"],
     "previousLabels": ["Unsalted Butter / Vegetable Oil Blend"],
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


def git_ledger_observations(pages, label_map):
    """The price every mapped ledger row was committed at, by commit date.

    `label_map` maps a ledger row label to its entry, so callers pass only the
    rows they still need a date for. Returns
    {entry name: [(date, unitCost), ...]} oldest first, with a run of unchanged
    values collapsed onto the day it started, and nothing at all when git cannot
    read the history.

    A row contributes the per-unit cost its ledger printed, or, for a figure
    this script derives from a line total, that same quotient -- so the seeded
    value always matches the value the entry carries, never a guess.
    """
    try:
        log = subprocess.run(
            ["git", "log", "--reverse", "--format=%H %cI", "--name-only",
             "--", "*.html"],
            cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8", "replace")
    except (OSError, subprocess.CalledProcessError):
        return {}  # no repository (or no git): keep the history on disk

    events = []
    sha = date = None
    for line in log.splitlines():
        if re.match(r"^[0-9a-f]{40} \d{4}-\d{2}-\d{2}T", line):
            sha, stamp = line.split()
            date = stamp[:10]
        elif date and line.endswith(".html") and "/" not in line and line in pages:
            events.append(("%s:%s" % (sha, line), date, line))
    if not events:
        return {}

    try:
        batch = subprocess.run(
            ["git", "cat-file", "--batch"], cwd=ROOT, check=True,
            input="\n".join(request for request, _date, _page in events).encode("utf-8"),
            capture_output=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return {}

    blobs = []
    pos = 0
    for _event in events:
        end = batch.find(b"\n", pos)
        if end == -1:
            break
        header = batch[pos:end].decode("utf-8", "replace").split()
        pos = end + 1
        if len(header) < 3:
            blobs.append("")  # missing object
            continue
        size = int(header[2])
        blobs.append(batch[pos:pos + size].decode("utf-8", "replace"))
        pos += size + 1

    seen = {}
    for (_request, date, page), text in zip(events, blobs):
        if not text:
            continue
        for cells in ledger_rows(text):
            entry = label_map.get(cells[0])
            if entry is None or entry.get("unitCost") is None:
                continue
            printed = printed_unit_cost(cells)
            if printed is not None:
                value, unit = printed
                if unit != entry["unit"]:
                    continue  # the row priced a different unit then
            else:
                value = derived_unit_cost(entry, page, cells)
                if value is None:
                    continue
            seen.setdefault(entry["name"], {})[date] = value

    history = {}
    for name, by_date in seen.items():
        timeline = []
        for date in sorted(by_date):
            value = by_date[date]
            if timeline and abs(timeline[-1][1] - value) <= 1e-12:
                continue
            timeline.append((date, value))
        history[name] = timeline
    return history


def record_history(item, today=None, confirm=None, ledger=None):
    """Record this pass's observation of the ledger price without rewriting it.

    History is append-only: the first pass that sees a price seeds one entry
    dated the day it was first seen, and a later pass appends an entry only
    when the ledger price has moved. Re-checking an unchanged price touches no
    history entry, so a first-seen date stays a first-seen date and a routine
    rebuild leaves prices.json alone.

    `ledger` is the committed sighting list for this row (see
    git_ledger_observations), so a first-seen date is the date the price was
    committed rather than the date this pass ran. A date git does not cover is
    kept from the history already on disk.

    The date of the latest check is kept apart from the history in
    `lastConfirmed`, so a confirmation is never mistaken for a new price. It is
    set when an observation is recorded, or from the `--confirm` date when a
    human re-checked the ledgers and found the same price. Rows with no
    per-unit price (the conflicted dry pasta line) record no observation.
    """
    today = today or datetime.date.today().isoformat()
    price = item.get("unitCost")
    observed = [dict(entry) for entry in item.get("history") or []
                if entry.get("unitCost") is not None]
    merged = {date: value for date, value in ledger or []}
    for entry in observed:
        merged.setdefault(str(entry.get("date")), float(entry["unitCost"]))
    history = []
    for date in sorted(merged):
        value = merged[date]
        if history and abs(history[-1][1] - value) <= 1e-12:
            continue  # unchanged price: one entry, dated when the run began
        history.append((date, value))
    confirmed = item.get("lastConfirmed")
    if price is not None:
        if not history or abs(history[-1][1] - price) > 1e-12:
            history.append((today, price))
            confirmed = today
        elif not confirmed:
            # seeded before confirmations were tracked: the seed date is when
            # that price was last seen
            confirmed = history[-1][0]
    if confirm:
        if history and confirm < history[-1][0]:
            sys.exit("--confirm %s is before the last recorded price date %s"
                     % (confirm, history[-1][0]))
        confirmed = confirm
    item["history"] = [{"date": date, "unitCost": value} for date, value in history]
    if confirmed:
        item["lastConfirmed"] = confirmed
    else:
        item.pop("lastConfirmed", None)


def parse_confirm(argv):
    """`--confirm [YYYY-MM-DD]` marks a manual re-check; no date means today."""
    if "--confirm" not in argv:
        return None
    index = argv.index("--confirm")
    value = argv[index + 1] if index + 1 < len(argv) else ""
    if not value or value.startswith("-"):
        return datetime.date.today().isoformat()
    if not re.match(r"\d{4}-\d{2}-\d{2}$", value):
        sys.exit("--confirm wants a YYYY-MM-DD date, got %r" % value)
    return value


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

    seen = {}
    label_pages = {}
    missing = []
    pages = []
    for path in sorted(glob.glob(os.path.join(ROOT, "*.html"))):
        page = os.path.basename(path)
        if page in LIST_PAGES:
            continue
        pages.append(page)
        rows = ledger_rows(open(path, encoding="utf-8").read())
        for row in rows:
            label = row[0]
            if label not in label_map:
                missing.append("%s: %s" % (page, label))
                continue
            seen.setdefault(id(label_map[label]), set()).add(page)
            label_pages.setdefault(label, set()).add(page)
    if missing:
        sys.exit("unmapped ledger rows:\n  " + "\n  ".join(missing))

    # verified fields are human input, not generated data: keep them
    previous = {}
    last_updated = "TODO"
    out = os.path.join(ROOT, "prices.json")
    if os.path.exists(out):
        try:
            with open(out, encoding="utf-8") as handle:
                old = json.load(handle)
        except ValueError:
            sys.exit("prices.json does not parse; fix or delete it before rebuilding")
        last_updated = old.get("lastUpdated") or "TODO"
        previous = {item.get("name"): item for item in old.get("ingredients", [])}

    confirm = parse_confirm(sys.argv[1:])
    seed_all = "--seed" in sys.argv[1:]

    # where each ledger row lived over the repository's history, including the
    # names a wording cleanup has since replaced
    history_labels = {}
    for entry in ENTRIES:
        for label in list(entry.get("ledgerLabels", [])) + list(entry.get("previousLabels", [])):
            history_labels.setdefault(label, entry)

    def needs_seed(entry):
        """True when the row's current price has no dated observation yet."""
        if entry["unitCost"] is None:
            return False
        history = (previous.get(entry["name"]) or {}).get("history") or []
        return not any(
            item.get("unitCost") is not None
            and abs(float(item["unitCost"]) - entry["unitCost"]) <= 1e-12
            for item in history)

    # a settled history cannot change from the ledger scan, so only ask git
    # about rows that have no date for their current price (or every row when
    # --seed is given); an ordinary rebuild therefore never runs git at all
    labels = {label: entry for label, entry in history_labels.items()
              if seed_all or needs_seed(entry)}
    observations = git_ledger_observations(set(pages), labels) if labels else {}

    ingredients = []
    for entry in ENTRIES:
        recipes = sorted(seen.get(id(entry), []))
        if not recipes:
            sys.exit("entry matches no ledger row: %s" % entry["name"])
        verified = previous.get(entry["name"]) or {}
        item = {
            "name": entry["name"],
            "slug": slugify(entry["name"]),
            "unit": entry["unit"],
            "unitCost": entry["unitCost"],
            "checked": verified.get("checked") or "TODO",
            "store": verified.get("store") or "TODO",
            "lastConfirmed": verified.get("lastConfirmed"),
            "history": verified.get("history") or [],
            "recipes": recipes,
            "ledgerLabels": entry.get("ledgerLabels", []),
        }
        # where the figure was read from: every ledger row label this entry
        # covers, with each recipe page whose ledger prints it
        source_labels = list(entry.get("ledgerLabels", []))
        for conflict in entry.get("conflicts", []):
            source_labels += conflict["labels"]
        sources = [{"label": label, "page": source_page}
                   for label in source_labels
                   for source_page in sorted(label_pages.get(label, ()))]
        if sources:
            item["provenance"] = sources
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
                        {page for conflict_label in conflict["labels"]
                         for page in seen.get(id(entry), [])
                         if any(r[0] == conflict_label
                                for r in ledger_rows(open(os.path.join(ROOT, page), encoding="utf-8").read()))}
                    ),
                }
                for conflict in entry["conflicts"]
            ]
        record_history(item, confirm=confirm,
                       ledger=observations.get(entry["name"]))
        ingredients.append(item)

    ingredients.sort(key=lambda item: item["name"].lower())
    data = {
        "lastUpdated": last_updated,
        "note": "Unit costs are copied from the ingredient ledgers on the recipe pages. "
                "Prices vary by store and region; a recipe audit is a snapshot, not a current quote.",
        "ingredients": ingredients,
    }
    out = os.path.join(ROOT, "prices.json")
    with open(out, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print("wrote prices.json: %d ingredients covering %d recipe pages"
          % (len(ingredients), len({p for item in ingredients for p in item["recipes"]})))
    dated = sum(1 for item in ingredients if item.get("history"))
    changes = sum(len(item.get("history") or []) - 1
                  for item in ingredients if item.get("history"))
    confirmed = sum(1 for item in ingredients if item.get("lastConfirmed"))
    earliest = min((item["history"][0]["date"] for item in ingredients
                    if item.get("history")), default=None)
    print("history: %d rows carry a first-seen date (earliest %s), %d recorded price changes"
          % (dated, earliest or "-", changes))
    print("seed: %s" % ("git history scanned for %d row%s"
                        % (len(labels), "" if len(labels) == 1 else "s") if labels
                        else "no row needs a first-seen date, git not consulted"))
    print("last confirmed: %d rows carry the date of their latest check%s"
          % (confirmed, " (set to %s by --confirm)" % confirm if confirm else ""))


if __name__ == "__main__":
    main()
