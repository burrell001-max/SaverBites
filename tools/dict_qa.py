# -*- coding: utf-8 -*-
"""Find dictionary entries that still hold a sentence in English.

A machine translation can return part of a long string untranslated, which
leaves one English sentence inside an otherwise translated paragraph. This
compares every value with its English source and reports the longest shared
run of words, which is exactly what such a leftover looks like.

Run from anywhere:  python tools/dict_qa.py [lang ...]
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = ["es", "fr", "de", "pt", "it", "nl", "ja", "ko", "ar"]
MIN_WORDS = 4
MIN_CHARS = 24
# dish names, brand names and prices are shared by both texts and are not
# leftovers; a shared run only counts when it also holds English glue words
FUNCTION_WORDS = {"the", "and", "of", "with", "your", "that", "for", "from",
                  "is", "are", "to", "in", "a", "on", "as", "by", "this",
                  "you", "it", "at", "or", "be", "not"}
# product names and shop words stay in English in every language
ALLOWED = ("SaverBites", "SAVER", "BITES", "Google Analytics", "Google AdSense",
           "Facebook", "Pinterest", "Instagram", "GoatCounter")


def longest_common_run(a, b):
    """Longest run of characters shared by both texts, as a string."""
    best_len = 0
    best_end = 0
    previous = [0] * (len(b) + 1)
    for i in range(1, len(a) + 1):
        current = [0] * (len(b) + 1)
        for j in range(1, len(b) + 1):
            if a[i - 1] == b[j - 1]:
                current[j] = previous[j - 1] + 1
                if current[j] > best_len:
                    best_len = current[j]
                    best_end = i
        previous = current
    return a[best_end - best_len:best_end]


def leftovers(source, value):
    run = longest_common_run(source.lower(), value.lower())
    for allowed in ALLOWED:
        run = run.replace(allowed.lower(), " ")
    words = run.split()
    if len(words) < MIN_WORDS or len(run.strip()) < MIN_CHARS:
        return None
    glue = [w for w in words if w.lower().strip(".,;:()") in FUNCTION_WORDS]
    if len(glue) < 2:
        return None
    return run.strip()


def main():
    wants = sys.argv[1:] or LANGS
    total = 0
    for lang in wants:
        path = os.path.join(ROOT, "i18n", lang + ".json")
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        flagged = []
        for source, value in data.items():
            if not isinstance(value, str) or not value.strip():
                continue
            run = leftovers(source, value)
            if run:
                flagged.append((source, value, run))
        total += len(flagged)
        print("%s: %d of %d entries hold English text" % (lang, len(flagged), len(data)))
        for source, value, run in flagged[:6]:
            print("   %-70s  left: %s" % (source[:70], run[:70]))
    print("total flagged entries: %d" % total)


if __name__ == "__main__":
    main()
