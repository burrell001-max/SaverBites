# -*- coding: utf-8 -*-
"""Repairs dictionary values that are still the English source string.

Some strings were stored with their English value because the machine
translator returned them unchanged (headings, table labels, template titles).
This script retranslates exactly those entries through Bing and writes the
dictionaries back.

Usage:
    python tools/fix_identity.py [lang ...]
"""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import translate_bing  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = ["de", "it", "nl", "ja", "ko", "pt", "ar", "es", "fr"]
SKIP = re.compile(r"^(AUDIT ID|ITEM:|FILE NO|SB_|©|\d|https?:|[^\s]+@)", re.I)


def needs_translation(key):
    if len(key.split()) < 3:
        return False
    if not re.search(r"[A-Za-z]{4}", key):
        return False
    if SKIP.match(key.strip()):
        return False
    return True


def main():
    for lang in (sys.argv[1:] or LANGS):
        path = os.path.join(ROOT, "i18n", lang + ".json")
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)

        pending = [key for key, value in data.items()
                   if isinstance(value, str) and value.strip() == key.strip()
                   and needs_translation(key)]
        if not pending:
            print("%s: nothing to repair" % lang)
            continue
        print("%s: repairing %d entries" % (lang, len(pending)))

        values = translate_bing.translate(pending, lang)
        changed = 0
        for key, value in zip(pending, values):
            if value and value.strip() and value.strip() != key.strip():
                data[key] = value.strip()
                changed += 1
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=0, sort_keys=True)
        print("%s: repaired %d of %d" % (lang, changed, len(pending)))


if __name__ == "__main__":
    main()
