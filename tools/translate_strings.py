# -*- coding: utf-8 -*-
"""Machine-translates i18n/_source.json into the nine non-English dictionaries.

Output: i18n/<code>.json  (source string -> translation)
Resumable: results are cached in i18n/_cache.json after every language.
"""

import json
import os
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "i18n", "_source.json")
CACHE = os.path.join(ROOT, "i18n", "_cache.json")
LOG = os.path.join(ROOT, "i18n", "_translate.log")

LANGS = ["es", "fr", "de", "pt", "it", "nl", "ja", "ko", "ar"]
ENDPOINT = "https://translate.googleapis.com/translate_a/single"
CHUNK_CHARS = 3000
OVERRIDES = os.path.join(ROOT, "i18n", "overrides.json")


def log(message):
    line = time.strftime("[%H:%M:%S] ") + message
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as handle:
        handle.write(line + "\n")


def request(text, lang, attempt=0):
    payload = urllib.parse.urlencode({
        "client": "gtx",
        "sl": "en",
        "tl": lang,
        "dt": "t",
        "q": text,
    }).encode("utf-8")
    url = ENDPOINT + "?client=gtx&sl=en&tl=" + lang + "&dt=t"
    req = urllib.request.Request(url, data=payload, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) SaverBites-i18n/1.0",
        "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
    })
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            data = json.loads(response.read().decode("utf-8"))
    except Exception as error:  # noqa: BLE001 - retry on any transport problem
        if attempt >= 4:
            raise
        throttled = "429" in str(error) or "Too Many" in str(error)
        wait = 30 * (attempt + 1) if throttled else 2 * (attempt + 1)
        log("retry %s after %ss (%s)" % (lang, wait, error))
        time.sleep(wait)
        return request(text, lang, attempt + 1)

    segments = data[0] if data and isinstance(data[0], list) else []
    return "".join(part[0] for part in segments if part and part[0])


def translate_chunk(lines, lang):
    joined = "\n".join(lines)
    result = request(joined, lang)
    parts = result.split("\n")
    if len(parts) == len(lines):
        return parts
    # Line counts drifted: translate this chunk line by line instead.
    log("line drift %s (%d -> %d), falling back per line" % (lang, len(lines), len(parts)))
    out = []
    for line in lines:
        try:
            out.append(request(line, lang))
        except Exception as error:  # noqa: BLE001
            log("line failed %s: %s" % (lang, error))
            out.append("")
        time.sleep(0.15)
    return out


def chunks(strings, budget=CHUNK_CHARS):
    current = []
    size = 0
    for item in strings:
        if current and size + len(item) + 1 > budget:
            yield current
            current = []
            size = 0
        current.append(item)
        size += len(item) + 1
    if current:
        yield current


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

    only = sys.argv[1:] or LANGS
    for lang in only:
        existing = cache.get(lang, {})
        pending = [item for item in source if item not in existing or not existing[item]]
        log("%s: %d strings, %d pending" % (lang, len(source), len(pending)))

        produced = dict(existing)
        for index, chunk in enumerate(chunks(pending), start=1):
            try:
                translated = translate_chunk(chunk, lang)
            except Exception as error:  # noqa: BLE001
                log("chunk failed %s #%d: %s" % (lang, index, error))
                time.sleep(4)
                continue
            for original, value in zip(chunk, translated):
                produced[original] = value.strip()
            cache[lang] = produced
            with open(CACHE, "w", encoding="utf-8") as handle:
                json.dump(cache, handle, ensure_ascii=False)
            log("%s: chunk %d/%d" % (lang, index, (len(pending) + CHUNK_CHARS - 1) // CHUNK_CHARS))
            time.sleep(1.2)

        cache[lang] = produced
        with open(CACHE, "w", encoding="utf-8") as handle:
            json.dump(cache, handle, ensure_ascii=False)

        final = {key: value for key, value in produced.items() if value}
        if overrides:
            for source_string, per_lang in overrides.items():
                if lang in per_lang and source_string in source:
                    final[source_string] = per_lang[lang]
        out_path = os.path.join(ROOT, "i18n", lang + ".json")
        with open(out_path, "w", encoding="utf-8") as handle:
            json.dump(final, handle, ensure_ascii=False, indent=0, sort_keys=True)
        missing = [item for item in source if item not in final]
        log("%s: wrote %d entries (%d missing)" % (lang, len(final), len(missing)))

    log("done")


if __name__ == "__main__":
    main()
