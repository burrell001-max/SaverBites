# -*- coding: utf-8 -*-
"""Pre-renders every page into the nine additional languages.

Each translated page is real static HTML served from /<lang>/... instead of
English HTML translated at runtime by JavaScript. The script also writes the
canonical link, the hreflang alternates, og:url/og:locale and the language menu
on every page, and rebuilds the sitemap with one URL per page and language.

Run from anywhere:  python tools/prerender.py
"""

import datetime
import glob
import html as html_lib
import json
import os
import re
import subprocess
import sys

from url_map import DUPLICATE_RECIPES, canonical_path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_URL = "https://saverbites.xyz/"
TODAY = datetime.date.today().isoformat()

LANGS = [
    ("en", "English", "ltr"),
    ("es", "Español", "ltr"),
    ("fr", "Français", "ltr"),
    ("de", "Deutsch", "ltr"),
    ("pt", "Português", "ltr"),
    ("it", "Italiano", "ltr"),
    ("nl", "Nederlands", "ltr"),
    ("ja", "日本語", "ltr"),
    ("ko", "한국어", "ltr"),
    ("ar", "العربية", "rtl"),
]
TRANSLATED = [code for code, _, _ in LANGS if code != "en"]

# tag, script/style/comment/doctype aware: quoted ">" inside attributes is safe
TOKEN_RE = re.compile(
    r"("
    r"<!--.*?-->"
    r"|<![^>]*>"
    r"|<script\b.*?</script>"
    r"|<style\b.*?</style>"
    r"|<[a-zA-Z][^<>\"']*(?:(?:\"[^\"]*\"|'[^']*')[^<>\"']*)*>"
    r"|</[a-zA-Z][^<>]*>"
    r")",
    re.S | re.I,
)
URL_ATTR_RE = re.compile(r"(\s(?:href|src)\s*=\s*)(\"([^\"]*)\"|'([^']*)')", re.I)
TEXT_ATTR_RE = re.compile(
    r"(\s(?:title|alt|placeholder|aria-label|content)\s*=\s*)(\"([^\"]*)\"|'([^']*)')",
    re.I,
)
CANONICAL_RE = re.compile(r"<link\b[^>]*\brel=\"canonical\"[^>]*>", re.I)
OG_URL_RE = re.compile(r"<meta\b[^>]*\bproperty=\"og:url\"[^>]*>", re.I)
OG_LOCALE_RE = re.compile(r"<meta\b[^>]*\bproperty=\"og:locale\"[^>]*>", re.I)
ALTERNATE_RE = re.compile(r"[ \t]*<link\b[^>]*\brel=\"alternate\"[^>]*>\r?\n?", re.I)

OG_LOCALE = {
    "en": "en_US", "es": "es_ES", "fr": "fr_FR", "de": "de_DE",
    "pt": "pt_PT", "it": "it_IT", "nl": "nl_NL", "ja": "ja_JP",
    "ko": "ko_KR", "ar": "ar_AR",
}

# The language menu lists every language the site has a folder for. A page that
# lives in one of the older folders keeps its own language in the list, so the
# menu can never show a language the page is not in.
MENU_LANGS = ["en", "es", "fr", "de", "pt", "it", "nl", "ja", "ko", "ar"]
MENU_NAMES = {
    "en": "English", "es": "Español", "fr": "Français", "de": "Deutsch",
    "pt": "Português", "it": "Italiano", "nl": "Nederlands",
    "ja": "日本語", "ko": "한국어", "ar": "العربية",
}
MENU_ARIA = {
    "en": "Language", "es": "Idioma", "fr": "Langue", "de": "Sprache",
    "pt": "Idioma", "it": "Lingua", "nl": "Taal", "ja": "言語",
    "ko": "언어", "ar": "اللغة",
}
SCRIPT_TAG = "js/lang-switch.js"
LANG_MENU_RE = re.compile(
    r'[ \t]*<div class="sb-lang-mount">.*?</div>\r?\n?', re.S
)
LANG_SCRIPT_RE = re.compile(
    # the ?v= token that tools/asset_versions.py adds is part of the tag too
    r'[ \t]*<script[^>]*src="(?:\.\./)*js/lang-switch\.js(?:\?[^"]*)?"[^>]*>\s*</script>[ \t]*\r?\n?',
    re.I,
)
HTML_TAG_RE = re.compile(r"(<html\b[^>]*\blang=\")([^\"]*)(\")", re.I)

LD_TEXT_KEYS = {
    "name", "description", "headline", "alternateName", "articleSection",
    "keywords", "recipeCategory", "recipeCuisine", "recipeYield",
    "recipeIngredient", "text", "servingSize",
}
LD_URL_KEYS = {"url", "@id", "mainEntityOfPage"}

stats = {"missing": set(), "pages": 0, "strings": 0, "translated": 0}
warnings = []


def published_copy(rel_path):
    """The committed copy of a page: the version readers last saw.

    A build rewrites every page, so "did this page change" can only be answered
    against what is published, not against the file the rewrite just read.
    """
    try:
        result = subprocess.run(
            ["git", "show", "HEAD:" + rel_path], cwd=ROOT,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
    except (OSError, ValueError):
        return None
    return result.stdout if result.returncode == 0 else None


def normalize(text):
    return re.sub(r"\s+", " ", text).strip()


def normalize_newlines(text):
    """Git stores LF and the working tree is CRLF, so compare the text only."""
    return text.replace("\r\n", "\n").replace("\r", "\n")


def page_files():
    pages = glob.glob(os.path.join(ROOT, "*.html"))
    pages += glob.glob(os.path.join(ROOT, "recipes", "*.html"))
    rel = []
    for path in pages:
        item = os.path.relpath(path, ROOT).replace(os.sep, "/")
        name = os.path.basename(item)
        # stray duplicate uploads ("recipes x.html"), the recipes/recipes/
        # copies, and Google site verification tokens (plain text, not pages)
        if (name.startswith("recipes ") or item.startswith("recipes/recipes/")
                or re.match(r"google[0-9a-f]+\.html$", name)):
            continue
        rel.append(item)
    return sorted(rel)


def site_url(rel_path, lang="en"):
    prefix = "" if lang == "en" else lang + "/"
    return SITE_URL + prefix + rel_path


def page_url(rel_path, lang="en"):
    """Canonical URL of a page: the English home page lives at the site root."""
    if rel_path == "index.html" and lang == "en":
        return SITE_URL
    return site_url(rel_path, lang)


# The brand is a name: it stays as written in every language, including the two
# halves of the logo, which the dictionary may have turned into words.
BRAND_KEYS = ("SaverBites", "SAVER", "BITES")
BRAND_WORDS = {
    "es": ("Mordeduras de ahorro", "AHORRADOR", "MORDIDOS"),
    "ja": ("セイバーバイツ",),
}


def load_dicts():
    dicts = {}
    for code in TRANSLATED:
        path = os.path.join(ROOT, "i18n", code + ".json")
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        # the brand name stays in English on every locale
        for key in BRAND_KEYS:
            if key in data:
                data[key] = key
        for wrong in BRAND_WORDS.get(code, ()):
            for key, value in list(data.items()):
                if isinstance(value, str) and wrong in value:
                    data[key] = value.replace(wrong, "SaverBites")
        dicts[code] = data
        PREFIX_KEYS[code] = sorted(data.keys(), key=len)
    return dicts


PREFIX_KEYS = {}

# One page title exists only in the document head, so it is absent from the
# dictionaries (which were built from visible page text).
TITLE_FIXES = {
    "Audit Matrix: Beef & Barley Stew — SaverBites": {
        "es": "Matriz de auditoría: Estofado de ternera y cebada — SaverBites",
        "fr": "Matrice d'audit : Ragoût de bœuf et d'orge — SaverBites",
        "de": "Audit-Matrix: Rindfleisch-Gersteneintopf — SaverBites",
        "pt": "Matriz de auditoria: Ensopado de carne e cevada — SaverBites",
        "it": "Matrice di audit: Stufato di manzo e orzo — SaverBites",
        "nl": "Auditmatrix: Rundvlees-gerststoofpot — SaverBites",
        "ja": "監査マトリクス：牛肉と大麦のシチュー — SaverBites",
        "ko": "감사 매트릭스: 소고기 보리 스튜 — SaverBites",
        "ar": "مصفوفة التدقيق: يخنة لحم البقر والشعير — SaverBites",
    },
}


def translate(dicts, lang, raw, split_pairs=False):
    if raw is None:
        return None
    key = normalize(raw)
    if not key:
        return None
    data = dicts[lang]
    value = data.get(key)
    if isinstance(value, str) and value:
        return value
    fix = TITLE_FIXES.get(key, {}).get(lang)
    if fix:
        return fix
    # step headings are stored with their colon ("Bloom the Pepper:") while
    # structured data carries the name without it
    value = data.get(key + ":")
    if isinstance(value, str) and value:
        return value.rstrip(":").strip()
    decoded = html_lib.unescape(key)
    if decoded != key:
        value = data.get(decoded)
        if isinstance(value, str) and value:
            return value
        key = decoded

    # structured data builds composite strings ("Basil: 20 g") that are not
    # dictionary keys: translate the name part and keep the rest as written
    if split_pairs:
        for sep in (": ", " - "):
            if sep not in key:
                continue
            head, tail = key.split(sep, 1)
            head_value = data.get(head)
            if isinstance(head_value, str) and head_value:
                tail_value = data.get(tail)
                if not (isinstance(tail_value, str) and tail_value):
                    tail_value = tail
                return head_value + sep + tail_value

    # "Blog - SaverBites" and similar mixed strings
    for sep in (" — ", " - ", " | "):
        if sep not in key:
            continue
        parts = [part.strip() for part in key.split(sep)]
        pieces = []
        for part in parts:
            piece = data.get(part)
            if not isinstance(piece, str) or not piece:
                pieces = []
                break
            pieces.append(piece)
        if pieces:
            return sep.join(pieces)

    # truncated meta/og descriptions end in an ellipsis: match the full key
    if key.endswith(("…", "...")):
        stem = key.rstrip("…").rstrip(".").strip()
        if stem:
            for candidate in PREFIX_KEYS.get(lang, ()):
                if candidate.startswith(stem):
                    return data[candidate]
    return None


PRICE_ONLY = re.compile(r"^[\s$€£¥.,\d/–-]*(?:g|kg|ml|l|oz|lb|min|hr|hrs|servings?)?[\s$€£¥.,\d/–-]*$", re.I)


def translate_text(dicts, lang, raw):
    replacement = translate(dicts, lang, raw)
    if replacement is None:
        if raw.strip() and not PRICE_ONLY.match(normalize(raw)):
            stats["missing"].add(normalize(raw))
        return raw
    stats["translated"] += 1
    lead = re.match(r"^\s*", raw).group(0)
    tail = re.search(r"\s*$", raw).group(0)
    return lead + replacement + tail


def asset_prefix(value, depth):
    rest = value
    while rest.startswith("../"):
        rest = rest[3:]
    if rest.startswith("./"):
        rest = rest[2:]
    return "../" * (depth + 1) + rest


def is_page_link(value):
    clean = value.split("#")[0].split("?")[0]
    return clean.endswith(".html")


def rewrite_tag_urls(tag, depth):
    def replace(match):
        value = match.group(3) if match.group(3) is not None else match.group(4)
        if not value:
            return match.group(0)
        if re.match(r"^(https?:|mailto:|tel:|javascript:|data:|#|//|/)", value, re.I):
            return match.group(0)
        if is_page_link(value):
            return match.group(0)
        quote = '"' if match.group(3) is not None else "'"
        return match.group(1) + quote + asset_prefix(value, depth) + quote

    return URL_ATTR_RE.sub(replace, tag)


def translate_tag_attrs(dicts, lang, tag):
    def replace(match):
        value = match.group(3) if match.group(3) is not None else match.group(4)
        replacement = translate(dicts, lang, value)
        if replacement is None:
            return match.group(0)
        quote = '"' if match.group(3) is not None else "'"
        # a translated value carries raw quotes ("recetas econ\u00f3micas") that
        # would close the attribute early, so escape them for the markup only
        replacement = replacement.replace("&", "&amp;").replace('"', "&quot;")
        replacement = replacement.replace("&amp;quot;", "&quot;").replace("&amp;amp;", "&amp;")
        return match.group(1) + quote + replacement + quote

    return TEXT_ATTR_RE.sub(replace, tag)


def process_tokens(dicts, lang, html, depth):
    parts = TOKEN_RE.split(html)
    out = []
    for index, part in enumerate(parts):
        if index % 2 == 0:
            # plain text between tags
            if part:
                stats["strings"] += 1
                out.append(translate_text(dicts, lang, part))
            else:
                out.append(part)
            continue
        token = part
        opening_tag = re.match(r"<script\b|<style\b", token, re.I)
        if opening_tag:
            # inline script/style body stays verbatim, only its opening tag is rewritten
            cut = token.find(">")
            if cut > 0:
                opening = rewrite_tag_urls(token[:cut + 1], depth)
                out.append(opening + token[cut + 1:])
            else:
                out.append(token)
        elif re.match(r"<(!|/script|/style)", token, re.I):
            out.append(token)
        else:
            out.append(rewrite_tag_urls(translate_tag_attrs(dicts, lang, token), depth))
    return "".join(out)


def translate_ld(dicts, lang, data):
    if isinstance(data, dict) and "inLanguage" not in data:
        data["inLanguage"] = lang
    def walk(node, parent_key):
        if isinstance(node, dict):
            for key in list(node.keys()):
                value = node[key]
                if key == "inLanguage":
                    node[key] = lang
                elif isinstance(value, str):
                    if key in LD_TEXT_KEYS:
                        replacement = translate(dicts, lang, value, split_pairs=True)
                        if replacement is not None:
                            node[key] = replacement
                    if key in LD_URL_KEYS:
                        node[key] = rewrite_page_url(value, lang)
                else:
                    walk(value, key)
        elif isinstance(node, list):
            for index, value in enumerate(node):
                if isinstance(value, str):
                    if parent_key in LD_TEXT_KEYS:
                        replacement = translate(dicts, lang, value, split_pairs=True)
                        if replacement is not None:
                            node[index] = replacement
                else:
                    walk(value, parent_key)

    walk(data, None)
    return data


def rewrite_page_url(value, lang):
    if not isinstance(value, str):
        return value
    if value == SITE_URL:
        return SITE_URL if lang == "en" else SITE_URL + lang + "/"
    if value.startswith(SITE_URL):
        rest = value[len(SITE_URL):]
        if is_page_link(rest):
            return site_url(canonical_path(rest), lang)
    return value


def process_ld(dicts, lang, html):
    pattern = re.compile(
        r"(<script type=\"application/ld\+json\">)(.*?)(</script>)", re.S
    )

    def replace(match):
        try:
            data = json.loads(match.group(2))
        except ValueError:
            warnings.append("unparseable JSON-LD")
            return match.group(0)
        data = translate_ld(dicts, lang, data)
        text = json.dumps(data, ensure_ascii=False, indent=4)
        return match.group(1) + text + match.group(3)

    return pattern.sub(replace, html)


def alternate_block(rel_path, newline):
    """The hreflang set: every language plus the English page as x-default."""
    lines = []
    for code, _, _ in LANGS:
        lines.append(
            '    <link rel="alternate" hreflang="%s" href="%s">'
            % (code, page_url(rel_path, code))
        )
    lines.append(
        '    <link rel="alternate" hreflang="x-default" href="%s">'
        % page_url(rel_path, "en")
    )
    return newline.join(lines) + newline


def set_head(html, rel_path, lang):
    newline = "\r\n" if "\r\n" in html else "\n"
    # a duplicated /recipes/ page advertises its root page instead of itself
    rel_path = canonical_path(rel_path)
    cdata = page_url(rel_path, lang)

    def canonical_replace(match):
        return '<link rel="canonical" href="%s">' % cdata

    if CANONICAL_RE.search(html):
        html = CANONICAL_RE.sub(canonical_replace, html, count=1)
    else:
        warnings.append("no canonical in " + rel_path)
        html = html.replace(
            "</head>", '    <link rel="canonical" href="%s">%s</head>' % (cdata, newline), 1
        )

    def og_replace(match):
        return '<meta property="og:url" content="%s">' % cdata

    html = OG_URL_RE.sub(og_replace, html, count=1)

    # One hreflang set per page, written after the canonical link.
    html = ALTERNATE_RE.sub("", html)
    rel_path_escaped = rel_path.replace("\\", "/")
    canon = re.search(r'<link\b[^>]*\brel="canonical"[^>]*>[ \t]*\r?\n?', html, re.I)
    if canon:
        html = html[: canon.end()] + alternate_block(rel_path_escaped, newline) + html[canon.end():]
    else:
        warnings.append("no canonical to hang the hreflang set on in " + rel_path)

    # og:locale follows og:url, and is replaced when the page already has one.
    meta = '<meta property="og:locale" content="%s">' % OG_LOCALE.get(lang, "en_US")
    if OG_LOCALE_RE.search(html):
        html = OG_LOCALE_RE.sub(lambda m: meta, html, count=1)
    else:
        og = re.search(r'<meta\b[^>]*\bproperty="og:url"[^>]*>[ \t]*\r?\n?', html, re.I)
        if og:
            html = html[: og.end()] + "    " + meta + newline + html[og.end():]
        else:
            html = html.replace("</head>", "    " + meta + newline + "</head>", 1)
    return html


def lang_script_token(html):
    """The ?v= token asset_versions.py put on the language script, if any.

    The script tag is removed and re-added on every build; keeping the token
    makes that rewrite byte-identical, so an unchanged page stays unchanged.
    """
    m = re.search(r'js/lang-switch\.js(\?v=[0-9a-f]+)', html)
    return m.group(1) if m else ""


def strip_lang_menu(html):
    """Drop the menu a previous build left, so it is never run through the
    dictionary: the option names and the aria-label stay as written."""
    html = LANG_MENU_RE.sub("", html)
    return LANG_SCRIPT_RE.sub("", html)


HEADER_CONTAINER_RE = re.compile(r'<div class="header-container"[^>]*>', re.I)


def header_container_close(html):
    """Index of the </div> that closes .header-container, or -1.

    The menu goes in that row, so it sits beside the nav instead of on a row of
    its own below the header.
    """
    m = HEADER_CONTAINER_RE.search(html)
    if not m:
        return -1
    depth = 1
    for hit in re.finditer(r"<div\b[^>]*>|</div>", html[m.end():], re.I):
        if hit.group(0).lower().startswith("</"):
            depth -= 1
            if depth == 0:
                return m.end() + hit.start()
        else:
            depth += 1
    return -1


def add_lang_menu(html, lang, depth, script_token=""):
    """The language dropdown in the header, and its script.

    Added after the text is translated, so the option names stay in their own
    language. Re-running leaves a page that already has the menu alone.
    """
    newline = "\r\n" if "\r\n" in html else "\n"
    if 'id="langSelect"' not in html:
        insert_at = header_container_close(html)
        if insert_at == -1 and "</header>" in html:
            insert_at = html.index("</header>")
        if insert_at == -1:
            warnings.append("no header for the language menu (lang %s)" % lang)
        else:
            codes = list(MENU_LANGS)
            if lang not in codes:
                codes.append(lang)
            options = newline.join(
                '                    <option value="%s">%s</option>'
                % (code, MENU_NAMES.get(code, code))
                for code in codes
            )
            block = (
                '            <div class="sb-lang-mount">' + newline
                + '                <select id="langSelect" class="sb-lang-select" aria-label="%s">'
                  % MENU_ARIA.get(lang, "Language") + newline
                + options + newline
                + '                </select>' + newline
                + '            </div>' + newline
            )
            html = html[:insert_at] + block + html[insert_at:]

    if SCRIPT_TAG not in html:
        prefix = "" if lang == "en" else "../" * (depth + 1)
        if lang == "en" and depth:
            prefix = "../" * depth
        tag = '<script src="%s%s%s" defer></script>' % (prefix, SCRIPT_TAG, script_token)
        if "</body>" in html:
            html = html.replace("</body>", "    " + tag + newline + "</body>", 1)
        else:
            html += newline + tag + newline
    return html


def read(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return handle.read()


def write(path, text):
    folder = os.path.dirname(path)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


A_HREF_RE = re.compile(
    r"(<a\b[^>]*?\bhref\s*=\s*)(\"([^\"]*)\"|'([^']*)')", re.I
)


def canonicalize_links(html, rel_path):
    """Point body links at the canonical page instead of a duplicate copy."""
    base = os.path.dirname(rel_path)

    def replace(match):
        value = match.group(3) if match.group(3) is not None else match.group(4)
        if not value or re.match(r"^(https?:|mailto:|tel:|javascript:|data:|#|//|/)", value, re.I):
            return match.group(0)
        path, hash_sep, fragment = value.partition("#")
        path = path.split("?")[0]
        if not path.endswith(".html"):
            return match.group(0)
        target = os.path.normpath(os.path.join(base, path)).replace(os.sep, "/")
        canonical = canonical_path(target)
        if canonical == target:
            return match.group(0)
        new_value = os.path.relpath(canonical, base or ".").replace(os.sep, "/")
        if not new_value.startswith("."):
            new_value = "./" + new_value
        if hash_sep:
            new_value += hash_sep + fragment
        quote = '"' if match.group(3) is not None else "'"
        return match.group(1) + quote + new_value + quote

    return A_HREF_RE.sub(replace, html)


def english_page(rel_path):
    raw = read(os.path.join(ROOT, rel_path))
    token = lang_script_token(raw)
    html = strip_lang_menu(raw)
    html = canonicalize_links(html, rel_path)
    html = HTML_TAG_RE.sub(lambda m: m.group(1) + "en" + m.group(3), html, count=1)
    html = add_lang_menu(html, "en", rel_path.count("/"), token)
    return set_head(html, rel_path, "en")


def translated_page(dicts, rel_path, lang):
    depth = rel_path.count("/")
    raw = read(os.path.join(ROOT, rel_path))
    token = lang_script_token(raw)
    html = strip_lang_menu(raw)
    html = process_ld(dicts, lang, html)
    html = process_tokens(dicts, lang, html, depth)
    html = HTML_TAG_RE.sub(
        lambda m: m.group(1) + lang + m.group(3), html, count=1
    )
    if lang == "ar":
        html = re.sub(r"<html\b", '<html dir="rtl"', html, count=1)
    html = add_lang_menu(html, lang, depth, token)
    return set_head(html, rel_path, lang)


def rebuild_sitemap(pages, changed):
    path = os.path.join(ROOT, "sitemap.xml")
    old = read(path) if os.path.exists(path) else ""
    existing = {}
    for match in re.finditer(r"<url>.*?</url>", old, re.S):
        block = match.group(0)
        loc = re.search(r"<loc>([^<]+)</loc>", block)
        if not loc:
            continue
        lastmod = re.search(r"<lastmod>([^<]+)</lastmod>", block)
        priority = re.search(r"<priority>([^<]+)</priority>", block)
        existing[loc.group(1)] = (
            lastmod.group(1) if lastmod else TODAY,
            priority.group(1) if priority else "0.7",
        )

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]

    def emit(lines, loc, lastmod, priority):
        lines.append("  <url>")
        lines.append("    <loc>%s</loc>" % loc)
        lines.append("    <lastmod>%s</lastmod>" % lastmod)
        lines.append("    <priority>%s</priority>" % priority)
        lines.append("  </url>")

    # a page that moved to its canonical URL keeps the sitemap age of the copy
    previous_path = {}
    for old_path, new_path in DUPLICATE_RECIPES.items():
        previous_path.setdefault(new_path, old_path)
    for rel_path in pages:
        if rel_path in DUPLICATE_RECIPES:
            continue
        # the 404 page is served as an error, not as a search result
        if os.path.basename(rel_path) == "404.html":
            continue
        url = page_url(rel_path)
        old_lastmod, priority = existing.get(url, (None, None))
        if priority is None:
            _old_path = previous_path.get(rel_path)
            if _old_path:
                old_lastmod, priority = existing.get(page_url(_old_path), (None, "0.7"))
            priority = priority or "0.7"
        # a rewrite that leaves the HTML byte-identical is not a change: the page
        # keeps the date it was last published with instead of claiming to be new
        lastmod = TODAY if rel_path in changed else (old_lastmod or TODAY)
        if rel_path == "index.html":
            priority = "1.0"
        emit(lines, url, lastmod, priority)
        # every translated copy is its own indexable URL, so each one is listed
        for code in TRANSLATED:
            loc = site_url(rel_path, code)
            old_mod = existing.get(loc, (None,))[0]
            # a new translation is dated today; an existing one follows its
            # English page, because the build regenerates it from that page
            mod = TODAY if (rel_path in changed or old_mod is None) else old_mod
            emit(lines, loc, mod, priority)
    lines.append("</urlset>")
    write(path, "\n".join(lines) + "\n")


def main():
    dicts = load_dicts()
    pages = page_files()
    if not pages:
        sys.exit("no pages found")

    changed = set()
    for rel_path in pages:
        stats["pages"] += 1
        path = os.path.join(ROOT, rel_path)
        baseline = published_copy(rel_path)
        if baseline is None:
            baseline = read(path) if os.path.exists(path) else None
        new_html = english_page(rel_path)
        write(path, new_html)
        if baseline is None or normalize_newlines(new_html) != normalize_newlines(baseline):
            changed.add(rel_path)
        for lang in TRANSLATED:
            target = os.path.join(ROOT, lang, rel_path)
            write(target, translated_page(dicts, rel_path, lang))

    rebuild_sitemap(pages, changed)

    print("pages: %d" % len(pages))
    print("changed pages: %d of %d" % (len(changed), len(pages)))
    print("translated pages: %d" % (len(pages) * len(TRANSLATED)))
    print("text nodes seen: %d, translated: %d" % (stats["strings"], stats["translated"]))
    print("untranslated distinct strings: %d" % len(stats["missing"]))
    for text in sorted(stats["missing"])[:25]:
        print("  MISSING: " + text)
    for warning in warnings:
        print("  WARN: " + warning)


if __name__ == "__main__":
    main()
