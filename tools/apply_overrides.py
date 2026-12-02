# -*- coding: utf-8 -*-
"""Merges i18n/overrides.json into every generated dictionary."""

import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = ["es", "fr", "de", "pt", "it", "nl", "ja", "ko", "ar"]

# Machine translation reformats these (decimal comma, moved currency symbol);
# prices stay in their exact USD form on every locale.
PRICE = re.compile(r"^\$[\d.,]+\s*(/\s*[A-Za-z]+)?$")


def main():
    with open(os.path.join(ROOT, "i18n", "overrides.json"), "r", encoding="utf-8") as handle:
        overrides = json.load(handle)

    for lang in LANGS:
        path = os.path.join(ROOT, "i18n", lang + ".json")
        if not os.path.exists(path):
            continue
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        applied = 0
        for source, per_lang in overrides.items():
            if lang in per_lang:
                data[source] = per_lang[lang]
                applied += 1
        prices = 0
        for source in list(data.keys()):
            if PRICE.match(source.strip()) and data[source] != source:
                data[source] = source
                prices += 1
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=0, sort_keys=True)
        print("%s: %d overrides, %d prices restored, %d entries"
              % (lang, applied, prices, len(data)))


if __name__ == "__main__":
    main()
