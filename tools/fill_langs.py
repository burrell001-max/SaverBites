# -*- coding: utf-8 -*-
"""Completes the missing language dictionaries from the per-language caches.

Reads the English source strings (i18n/_source.json), reuses the partial flat
caches (i18n/_cache_<lang>.json), translates only what is still missing through
the Chrome dictionary endpoint, then writes i18n/<lang>.json with the hand-written
overrides applied.

Usage:
    python tools/fill_langs.py [lang ...]
"""

import json
import os
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "i18n", "_source.json")
OVERRIDES = os.path.join(ROOT, "i18n", "overrides.json")
LOG = os.path.join(ROOT, "i18n", "_fill_new.log")

LANGS = ["pt", "it", "nl", "ja", "ko", "ar"]
ENDPOINT = "https://clients5.google.com/translate_a/t?client=dict-chrome-ex"
HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"),
    "Accept": "application/json",
    "Accept-Language": "en-US,en;q=0.9",
}

LAST = [0.0]
MIN_GAP = 1.4
MAX_CHARS = 700
MAX_ITEMS = 16


def log(message):
    line = time.strftime("[%H:%M:%S] ") + message
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as handle:
        handle.write(line + "\n")


def cache_path(lang):
    return os.path.join(ROOT, "i18n", "_cache_" + lang + ".json")


def load_cache(lang):
    produced = {}
    nested = os.path.join(ROOT, "i18n", "_cache.json")
    if os.path.exists(nested):
        with open(nested, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, dict) and isinstance(data.get(lang), dict):
            for key, value in data[lang].items():
                if value:
                    produced[key] = value
    path = cache_path(lang)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, dict):
            flat = data.get(lang, {}) if data and isinstance(next(iter(data.values())), dict) else data
            for key, value in flat.items():
                if value:
                    produced[key] = value
    return produced


def save_cache(lang, produced):
    with open(cache_path(lang), "w", encoding="utf-8") as handle:
        json.dump(produced, handle, ensure_ascii=False)


def fetch(lines, lang, tries=6):
    url = ENDPOINT + "?sl=en&tl=" + lang
    for line in lines:
        url += "&q=" + urllib.parse.quote(line)
    delay = 25
    for _ in range(tries):
        wait = MIN_GAP - (time.time() - LAST[0])
        if wait > 0:
            time.sleep(wait)
        LAST[0] = time.time()
        try:
            request = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(request, timeout=45) as response:
                data = json.loads(response.read().decode("utf-8"))
            if isinstance(data, str):
                data = [data]
            if isinstance(data, list) and len(data) == len(lines):
                parts = [part.strip() if isinstance(part, str) else "" for part in data]
                if all(parts):
                    return parts
            log("  [%s] response shape mismatch (%d -> %s)"
                % (lang, len(lines), len(data) if isinstance(data, list) else "?"))
            return None
        except Exception as error:  # noqa: BLE001
            log("  [%s] batch failed (%s), retry in %ss" % (lang, error, delay))
            time.sleep(delay)
            delay = min(delay * 2, 240)
    return None


def batches(units):
    batch, size = [], 0
    for unit in units:
        cost = len(unit) * 1.2 + 8
        if batch and (size + cost > MAX_CHARS or len(batch) >= MAX_ITEMS):
            yield batch
            batch, size = [], 0
        batch.append(unit)
        size += cost
    if batch:
        yield batch


def translate(lines, lang, depth=0):
    if not lines:
        return []
    if len(lines) > 1 and sum(len(line) * 1.2 + 8 for line in lines) > 780:
        middle = len(lines) // 2
        return translate(lines[:middle], lang, depth + 1) + translate(lines[middle:], lang, depth + 1)
    result = fetch(lines, lang)
    if result:
        return result
    if len(lines) == 1 or depth > 7:
        return [None] * len(lines)
    middle = len(lines) // 2
    return translate(lines[:middle], lang, depth + 1) + translate(lines[middle:], lang, depth + 1)


def write_dict(lang, produced, source, overrides):
    final = {key: value for key, value in produced.items() if value}
    for source_string, per_lang in overrides.items():
        if lang in per_lang and source_string in source:
            final[source_string] = per_lang[lang]
    with open(os.path.join(ROOT, "i18n", lang + ".json"), "w", encoding="utf-8") as handle:
        json.dump(final, handle, ensure_ascii=False, indent=0, sort_keys=True)
    missing = [item for item in source if item not in final]
    log("%s: wrote %d entries (%d missing)" % (lang, len(final), len(missing)))
    return missing


def main():
    with open(SOURCE, "r", encoding="utf-8") as handle:
        source = json.load(handle)
    with open(OVERRIDES, "r", encoding="utf-8") as handle:
        overrides = json.load(handle)

    for lang in (sys.argv[1:] or LANGS):
        produced = load_cache(lang)
        pending = [item for item in source
                   if not str(produced.get(item, "")).strip()
                   and "\n" not in item and "\r" not in item]
        log("%s: %d pending of %d" % (lang, len(pending), len(source)))

        for index, batch in enumerate(batches(pending), start=1):
            values = translate(batch, lang)
            for original, value in zip(batch, values):
                if value and value.strip():
                    produced[original] = value.strip()
            save_cache(lang, produced)
            done = sum(1 for item in source if str(produced.get(item, "")).strip())
            log("%s: batch %d done (%d/%d)" % (lang, index, done, len(source)))

        missing = write_dict(lang, produced, source, overrides)
        if missing:
            log("%s: %d strings still untranslated" % (lang, len(missing)))

    log("ALL DONE")


if __name__ == "__main__":
    main()
