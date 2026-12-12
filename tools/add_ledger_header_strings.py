# -*- coding: utf-8 -*-
"""Adds the two missing ledger table headers to every dictionary.

One-off: garlic-parmesan-noodles.html writes its ledger header as INGREDIENT and
AMOUNT, which were never extracted into i18n/_source.json, so the translated
pages kept the English words. The same pairs are written to overrides.json so a
future translate_strings.py run keeps them.
"""

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
I18N = os.path.join(ROOT, "i18n")

WORDS = {
    "INGREDIENT": {
        "es": "INGREDIENTE", "fr": "INGRÉDIENT", "de": "ZUTAT",
        "pt": "INGREDIENTE", "it": "INGREDIENTE", "nl": "INGREDIËNT",
        "ja": "材料", "ko": "재료", "ar": "المكوّن",
    },
    "AMOUNT": {
        "es": "CANTIDAD", "fr": "QUANTITÉ", "de": "MENGE",
        "pt": "QUANTIDADE", "it": "QUANTITÀ", "nl": "HOEVEELHEID",
        "ja": "分量", "ko": "분량", "ar": "الكمية",
    },
}


def main():
    for key, per_lang in WORDS.items():
        for lang, value in per_lang.items():
            path = os.path.join(I18N, lang + ".json")
            with open(path, encoding="utf-8") as handle:
                data = json.load(handle)
            data[key] = value
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                json.dump(data, handle, ensure_ascii=False, indent=0, sort_keys=True)

    overrides_path = os.path.join(I18N, "overrides.json")
    overrides = {}
    if os.path.exists(overrides_path):
        with open(overrides_path, encoding="utf-8") as handle:
            overrides = json.load(handle)
    for key, per_lang in WORDS.items():
        overrides.setdefault(key, {}).update(per_lang)
    with open(overrides_path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(overrides, handle, ensure_ascii=False, indent=2, sort_keys=True)
    print("added", ", ".join(WORDS))


if __name__ == "__main__":
    main()
