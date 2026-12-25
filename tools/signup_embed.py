# -*- coding: utf-8 -*-
"""Places the email signup forms into the English source pages.

Run before tools/prerender.py so every translated page is generated from the
same markup and every visible string goes through the regular dictionaries.

Where forms go:
  * homepage (index.html): a full-width block just before the category row
  * every recipe page (a root page with Recipe JSON-LD): a full block before
    the end of <main>
  * every page with a footer: a compact form in the footer

The step is idempotent: generated blocks sit between marker comments and are
removed before they are written again. It never touches the stored duplicate
pages under recipes/, the generated language folders, prices.json or recipe
ledgers. Run from anywhere:

    python tools/signup_embed.py
"""

import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

INLINE_START = "<!-- sb-signup:inline:start -->"
INLINE_END = "<!-- sb-signup:inline:end -->"
FOOTER_START = "<!-- sb-signup:footer:start -->"
FOOTER_END = "<!-- sb-signup:footer:end -->"

INLINE_RE = re.compile(
    r"[ \t]*" + re.escape(INLINE_START) + r".*?" + re.escape(INLINE_END) + r"[ \t]*\r?\n?",
    re.S,
)
FOOTER_RE = re.compile(
    r"[ \t]*" + re.escape(FOOTER_START) + r".*?" + re.escape(FOOTER_END) + r"[ \t]*\r?\n?",
    re.S,
)
RECIPE_RE = re.compile(r'"@type"\s*:\s*"Recipe"')
TURNSTILE_TAG = (
    '<script src="https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit" '
    "async defer></script>"
)


def form_markup(prefix, privacy_href="privacy.html"):
    return """<form class="sb-signup-form" id="{p}-form" data-sb-signup novalidate>
                <div class="sb-signup-field">
                    <label class="sb-signup-label" for="{p}-email">Email address</label>
                    <div class="sb-signup-row">
                        <input class="sb-signup-input" id="{p}-email" name="email" type="email" inputmode="email" autocomplete="email" maxlength="254" required aria-describedby="{p}-consent {p}-status">
                        <button class="sb-signup-btn" type="submit">Notify me</button>
                    </div>
                </div>
                <div class="sb-signup-hp" aria-hidden="true">
                    <label for="{p}-website">Leave this field empty</label>
                    <input id="{p}-website" name="website" type="text" tabindex="-1" autocomplete="off">
                </div>
                <p class="sb-signup-consent" id="{p}-consent">I agree to receive emails from SaverBites about new recipes. I can unsubscribe at any time. See the <a href="{privacy}">Privacy Policy</a>.</p>
                <div class="sb-signup-turnstile" data-sb-turnstile></div>
                <p class="sb-signup-status" id="{p}-status" role="status" aria-live="polite"></p>
                <div class="sb-signup-msgs" hidden>
                    <span data-sb-msg="success">Thanks. If that address can receive mail, check your inbox for a confirmation link.</span>
                    <span data-sb-msg="invalid">Enter a valid email address.</span>
                    <span data-sb-msg="captcha">We could not verify you are human. Please reload the page and try again.</span>
                    <span data-sb-msg="rate">Too many attempts. Please try again later.</span>
                    <span data-sb-msg="error">Signup is not available right now. Please try again later.</span>
                    <span data-sb-msg="sending">Sending…</span>
                </div>
                <noscript><p class="sb-signup-noscript">JavaScript is required for email signup.</p></noscript>
            </form>""".format(p=prefix, privacy=privacy_href)


def inline_markup(prefix, newline):
    form = form_markup(prefix)
    return (
        INLINE_START + newline
        + '<section class="sb-signup-section" aria-labelledby="' + prefix + '-title">' + newline
        + '    <div class="container">' + newline
        + '        <div class="sb-signup-card">' + newline
        + '            <div class="sb-signup-copy">' + newline
        + '                <span class="sb-signup-kicker font-mono">NEW RECIPE ALERTS</span>' + newline
        + '                <h2 class="sb-signup-title" id="' + prefix + '-title">Get new SaverBites recipes by email.</h2>' + newline
        + '                <p class="sb-signup-lead">We send one email when new recipes are added. No spam. Unsubscribe at any time.</p>' + newline
        + '            </div>' + newline
        + "            " + form.replace("\n", newline) + newline
        + '        </div>' + newline
        + '    </div>' + newline
        + '</section>' + newline
        + INLINE_END + newline
    )


def footer_markup(prefix, newline, privacy_href="privacy.html"):
    form = form_markup(prefix, privacy_href)
    return (
        FOOTER_START + newline
        + '        <div class="sb-signup-footer" role="region" aria-labelledby="' + prefix + '-title">' + newline
        + '            <h2 class="sb-signup-title sb-signup-title--footer" id="' + prefix + '-title">Get new recipes by email</h2>' + newline
        + "            " + form.replace("\n", newline) + newline
        + '        </div>' + newline
        + FOOTER_END + newline
    )


def strip_generated(text):
    text = INLINE_RE.sub("", text)
    text = FOOTER_RE.sub("", text)
    return text


def add_assets(text, newline, asset_prefix=""):
    """Add the public config, form script and Turnstile loader once per page."""
    additions = []
    if not re.search(r'<script[^>]+src="(?:\.\./)*js/signup-config\.js(?:\?[^"]*)?"', text):
        additions.append('<script src="' + asset_prefix + 'js/signup-config.js?v=1" defer></script>')
    if not re.search(r'<script[^>]+src="(?:\.\./)*js/signup\.js(?:\?[^"]*)?"', text):
        additions.append('<script src="' + asset_prefix + 'js/signup.js" defer></script>')
    if "challenges.cloudflare.com/turnstile/v0/api.js" not in text:
        additions.append(TURNSTILE_TAG)
    if not additions:
        return text
    block = newline.join("    " + tag for tag in additions) + newline
    if "</body>" in text:
        return text.replace("</body>", block + "</body>", 1)
    return text + newline + block


def insert_inline(text, name):
    newline = "\r\n" if "\r\n" in text else "\n"
    if name == "index.html":
        marker = '<section class="category-section container">'
        index = text.find(marker)
        if index == -1:
            index = text.rfind("</main>")
        if index == -1:
            return text, False
        block = inline_markup("signup-home", newline)
        return text[:index] + block + newline + text[index:], True

    if not RECIPE_RE.search(text):
        return text, False
    index = text.rfind("</main>")
    if index == -1:
        return text, False
    block = inline_markup("signup-recipe", newline)
    return text[:index] + block + newline + text[index:], True


def insert_footer(text, privacy_href="privacy.html"):
    newline = "\r\n" if "\r\n" in text else "\n"
    start = text.rfind("<footer")
    if start == -1:
        return text, False
    end = text.find("</footer>", start)
    if end == -1:
        return text, False
    footer = text[start:end]
    row = '<div style="margin-top: 15px; font-size: 0.9rem;">'
    index = footer.find(row)
    block = footer_markup("signup-footer", newline, privacy_href)
    if index != -1:
        footer = footer[:index] + block + footer[index:]
    else:
        footer = footer.rstrip() + newline + block
    return text[:start] + footer + text[end:], True


def main():
    files = sorted(glob.glob(os.path.join(ROOT, "*.html")))
    files += sorted(glob.glob(os.path.join(ROOT, "recipes", "*.html")))
    changed = 0
    inline_count = 0
    footer_count = 0
    for path in files:
        name = os.path.basename(path)
        if name.startswith("recipes ") or re.match(r"google[0-9a-f]+\.html$", name):
            continue
        in_recipes = os.path.basename(os.path.dirname(path)) == "recipes"
        newline = "\r\n" if "\r\n" in open(path, encoding="utf-8", newline="").read() else "\n"
        with open(path, encoding="utf-8", newline="") as handle:
            original = handle.read()
        text = strip_generated(original)
        added_inline = False
        # The stored recipes/ copies are legacy duplicates. They get the footer
        # form, but not a second full inline form.
        if not in_recipes:
            text, added_inline = insert_inline(text, name)
        privacy_href = "../privacy.html" if in_recipes else "privacy.html"
        text, added_footer = insert_footer(text, privacy_href)
        text = add_assets(text, newline, "../" if in_recipes else "")
        if added_inline:
            inline_count += 1
        if added_footer:
            footer_count += 1
        if text != original:
            with open(path, "w", encoding="utf-8", newline="") as handle:
                handle.write(text)
            changed += 1
    print("signup forms: %d inline, %d footer blocks; pages changed: %d" % (inline_count, footer_count, changed))


if __name__ == "__main__":
    main()
