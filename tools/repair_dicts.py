# -*- coding: utf-8 -*-
"""Re-translate the dictionary entries that kept an English sentence inside.

A machine translation of a long paragraph can come back with one sentence
untranslated. This splits such an entry into sentences and translates each one
on its own, which the translator handles reliably, then writes the joined text
back into i18n/<lang>.json.

Usage:
    python tools/repair_dicts.py [lang ...]
"""

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import translate_bing  # noqa: E402
from dict_qa import LANGS, leftovers  # noqa: E402

ROOT = os.path.dirname(HERE)
SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")


def split_sentences(text):
    parts = [part for part in SENTENCE_RE.split(text) if part.strip()]
    return parts or [text]


def repair(lang):
    path = os.path.join(ROOT, "i18n", lang + ".json")
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)

    queued = [key for key, value in data.items()
              if isinstance(value, str) and leftovers(key, value)]
    print("%s: %d entries to repair" % (lang, len(queued)))

    changed = 0
    for source in queued:
        sentences = split_sentences(source)
        translated = []
        for sentence in sentences:
            values = translate_bing.translate([sentence], lang)
            translated.append(values[0] if values else sentence)
        joined = " ".join(part.strip() for part in translated if part and part.strip())
        if joined and not leftovers(source, joined):
            data[source] = joined
            changed += 1
        else:
            print("   still mixed: %s" % source[:60])

    if changed:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=0, sort_keys=True)
    print("%s: %d entries repaired" % (lang, changed))


def main():
    for lang in (sys.argv[1:] or LANGS):
        repair(lang)


if __name__ == "__main__":
    main()
