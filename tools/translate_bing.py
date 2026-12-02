# -*- coding: utf-8 -*-
"""Fills the i18n dictionaries using Bing's own web translator (no API key).

Google's translate_a endpoints throttle this IP for long stretches. Bing's
translator page evaluates translations through ttranslatev3, which only needs
the page's IG, IID and abuse-prevention token plus the page cookie, so this
script fills whatever is still missing in the shared cache.

Usage:
    python tools/translate_bing.py [lang ...]
"""

import http.cookiejar
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from translate_strings import CACHE, LANGS, OVERRIDES, ROOT, SOURCE, log

CACHE_FILE = os.path.join(ROOT, "i18n", "_cache_%s.json")
PAGE = "https://www.bing.com/translator"
UA = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"),
    "Accept-Language": "en-US,en;q=0.9",
}
TOKEN_TTL = 20 * 60
MIN_GAP = 0.35


class Session(object):
    """One Bing translator page session: cookies, IG/IID and token."""

    def __init__(self):
        self.opener = None
        self.url = None
        self.token = None
        self.key = None
        self.born = 0.0
        self.last = 0.0

    def refresh(self):
        jar = http.cookiejar.CookieJar()
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
        page = opener.open(urllib.request.Request(PAGE, headers=UA), timeout=30).read().decode("utf-8", "replace")
        ig = re.search(r'IG:"([^"]+)"', page).group(1)
        iid = re.search(r'data-iid="([^"]+)"', page).group(1)
        parts = [piece.strip().strip('"') for piece in
                 re.search(r"params_AbusePreventionHelper\s*=\s*\[([^\]]+)\]", page).group(1).split(",")]
        self.opener = opener
        self.url = "https://www.bing.com/ttranslatev3?isVertical=1&IG=%s&IID=%s" % (ig, iid)
        self.key = parts[0]
        self.token = parts[1]
        self.born = time.time()
        log("  [bing] new page session")

    def call(self, text, lang, retry=True):
        if self.opener is None or time.time() - self.born > TOKEN_TTL:
            self.refresh()
        wait = MIN_GAP - (time.time() - self.last)
        if wait > 0:
            time.sleep(wait)
        self.last = time.time()
        body = urllib.parse.urlencode({
            "fromLang": "en", "to": lang, "text": text,
            "token": self.token, "key": self.key,
        }).encode()
        headers = dict(UA)
        headers.update({
            "Content-Type": "application/x-www-form-urlencoded",
            "Referer": PAGE,
            "Origin": "https://www.bing.com",
        })
        request = urllib.request.Request(self.url, data=body, headers=headers)
        try:
            payload = json.loads(self.opener.open(request, timeout=45).read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as error:
            if error.code in (401, 403, 429) and retry:
                time.sleep(5)
                self.refresh()
                return self.call(text, lang, retry=False)
            raise
        if not isinstance(payload, list) or not payload:
            if retry and isinstance(payload, dict) and payload.get("statusCode") in (401, 403):
                time.sleep(2)
                self.refresh()
                return self.call(text, lang, retry=False)
            raise ValueError("unexpected payload: %r" % (payload,))
        return payload[0]["translations"][0]["text"]


SESSION = Session()


def cost(text):
    return len(text.encode("utf-8")) + 1


def batches(units, max_bytes=880, max_units=30):
    batch, size = [], 0
    for unit in units:
        if batch and (size + cost(unit) > max_bytes or len(batch) >= max_units):
            yield batch
            batch, size = [], 0
        batch.append(unit)
        size += cost(unit)
    if batch:
        yield batch


def translate(lines, lang, depth=0):
    if not lines:
        return []
    total = sum(cost(line) for line in lines)
    if total > 880 and len(lines) > 1:
        middle = len(lines) // 2
        return translate(lines[:middle], lang, depth + 1) + translate(lines[middle:], lang, depth + 1)
    joined = "\n".join(lines)
    try:
        text = SESSION.call(joined, lang)
    except Exception as error:  # noqa: BLE001
        log("  [%s] request failed: %s" % (lang, error))
        text = ""
    parts = text.split("\n") if text else []
    if len(parts) == len(lines):
        return parts
    if len(lines) == 1:
        return [text.strip() if text else None]
    if depth > 7:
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
        shard = CACHE_FILE % lang
        if os.path.exists(shard):
            with open(shard, "r", encoding="utf-8") as handle:
                produced.update(json.load(handle))
        pending = [item for item in source if not produced.get(item)]
        log("%s: %d pending of %d" % (lang, len(pending), len(source)))

        batch_list = list(batches(pending))
        for index, batch in enumerate(batch_list, start=1):
            values = translate(batch, lang)
            for original, value in zip(batch, values):
                if value:
                    produced[original] = value.strip()
            with open(shard, "w", encoding="utf-8") as handle:
                json.dump(produced, handle, ensure_ascii=False)
            if index % 10 == 0:
                log("%s: batch %d/%d" % (lang, index, len(batch_list)))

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
