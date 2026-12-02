# -*- coding: utf-8 -*-
"""Batched translation fallback (repeated &q= parameters).

translate.googleapis.com throttles this IP with HTTP 429 after a few hundred
requests. The Chrome dictionary endpoint accepts one string per repeated q
parameter, so a language needs roughly 80 requests instead of 50 chunks -- and
far fewer units overall. Results are merged into the same cache, so running
this after translate_strings.py only fills the gaps.

Usage:
    python tools/translate_clients5.py [lang ...]
"""

import json
import os
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from translate_strings import CACHE, LANGS, LOG, OVERRIDES, ROOT, SOURCE, log

ENDPOINT = "https://clients5.google.com/translate_a/t?client=dict-chrome-ex"
HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"),
    "Accept": "application/json",
    "Accept-Language": "en-US,en;q=0.9",
}

LAST = [0.0]
MIN_GAP = 3.0
MAX_CHARS = 5200
MAX_ITEMS = 40


def fetch(lines, lang, tries=5):
    url = ENDPOINT + "?sl=en&tl=" + lang
    for line in lines:
        url += "&q=" + urllib.parse.quote(line)
    delay = 20
    for attempt in range(tries):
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
                parts = [part if isinstance(part, str) else "" for part in data]
                if all(parts):
                    return parts
            return None
        except Exception as error:  # noqa: BLE001
            log("  [%s] batch failed (%s), retry in %ss" % (lang, error, delay))
            time.sleep(delay)
            delay = min(delay * 2, 180)
    return None


def batches(units):
    batch, size = [], 0
    for unit in units:
        cost = len(unit) * 3 + 12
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
    if len(lines) > 1 and sum(len(line) * 3 + 12 for line in lines) > 7000:
        middle = len(lines) // 2
        return translate(lines[:middle], lang, depth + 1) + translate(lines[middle:], lang, depth + 1)
    result = fetch(lines, lang)
    if result:
        return result
    if len(lines) == 1:
        return [None]
    if depth > 6:
        return [None] * len(lines)
    middle = len(lines) // 2
    return translate(lines[:middle], lang, depth + 1) + translate(lines[middle:], lang, depth + 1)


def main():
    with open(SOURCE, "r", encoding="utf-8") as handle:
        source = json.load(handle)

    cache = {}
    if os.path.exists(CACHE):
        with open(CACHE, "r", encoding="utf-8") as handle:
            cache = json.load(handle)

    overrides = {}
    if os.path.exists(OVERRIDES):
        with open(OVERRIDES, "r", encoding="utf-8") as handle:
            overrides = json.load(handle)

    for lang in (sys.argv[1:] or LANGS):
        produced = dict(cache.get(lang, {}))
        pending = [item for item in source if not produced.get(item)]
        log("%s: %d pending" % (lang, len(pending)))

        for index, batch in enumerate(batches(pending), start=1):
            values = translate(batch, lang)
            for original, value in zip(batch, values):
                if value:
                    produced[original] = value.strip()
            cache[lang] = produced
            with open(CACHE, "w", encoding="utf-8") as handle:
                json.dump(cache, handle, ensure_ascii=False)
            log("%s: batch %d done (%d/%d translated)"
                % (lang, index, sum(1 for item in source if produced.get(item)), len(source)))

        final = {key: value for key, value in produced.items() if value}
        for source_string, per_lang in overrides.items():
            if lang in per_lang and source_string in source:
                final[source_string] = per_lang[lang]

        with open(os.path.join(ROOT, "i18n", lang + ".json"), "w", encoding="utf-8") as handle:
            json.dump(final, handle, ensure_ascii=False, indent=0, sort_keys=True)
        missing = [item for item in source if item not in final]
        log("%s: wrote %d entries (%d missing)" % (lang, len(final), len(missing)))

    log("done")


if __name__ == "__main__":
    main()
