# -*- coding: utf-8 -*-
"""Audits the generated i18n dictionaries for garbled or mistranslated strings.

Flags mojibake, changed price/number tokens, lost arrows in CTA labels,
leftover English, empty values and wild length ratios.

Usage:
    python tools/audit_dicts.py [lang ...]
"""

import collections
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = ["es", "fr", "de", "pt", "it", "nl", "ja", "ko", "ar"]

MOJI = re.compile(r"Ã|â€|Â|�|\?\?")
PRICE = re.compile(r"^\$?\d[\d,]*\.\d{2}$")
NUMTOK = re.compile(r"\d+(?:[.,]\d+)?")
ARROW = re.compile(r"[→←]")
EN_STOP = re.compile(
    r"\b(the|and|with|your|you|we|our|this|that|from|for|save|saving|cheap|"
    r"cheaper|cost|costs|audit|budget|recipe|recipes|serving|servings|per|"
    r"total|guide|read|view|back|index|home|price|prices)\b",
    re.I,
)


def audit(lang, data):
    issues = collections.defaultdict(list)
    for key, value in data.items():
        if not isinstance(value, str):
            continue
        if MOJI.search(value):
            issues["mojibake"].append((key, value))
        if PRICE.match(key.strip()):
            if value.strip() != key.strip():
                issues["price_changed"].append((key, value))
            continue
        if ARROW.search(key) and not ARROW.search(value):
            issues["arrow_lost"].append((key, value))
        key_numbers = NUMTOK.findall(key)
        value_numbers = NUMTOK.findall(value)
        if key_numbers and value_numbers and key_numbers != value_numbers:
            issues["numbers_changed"].append((key, value))
        if EN_STOP.search(value) and not re.search(r"[^\x00-\x7f]", value):
            issues["leftover_english"].append((key, value))
        if len(key) > 15 and value and (len(value) / len(key) < 0.3
                                        or len(value) / len(key) > 2.2):
            issues["ratio"].append((key, value))
        if value.strip() in ("", "-", "...", "…", "??", "?"):
            issues["empty"].append((key, value))
    return issues


def main():
    for lang in (sys.argv[1:] or LANGS):
        path = os.path.join(ROOT, "i18n", lang + ".json")
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        issues = audit(lang, data)
        print("===== %s (%d entries)" % (lang, len(data)))
        for name in ("mojibake", "price_changed", "numbers_changed", "arrow_lost",
                     "leftover_english", "ratio", "empty"):
            items = issues.get(name, [])
            print("  %s: %d" % (name, len(items)))
            for key, value in items[:8]:
                print("     %r -> %r" % (key[:70], value[:80]))


if __name__ == "__main__":
    main()
