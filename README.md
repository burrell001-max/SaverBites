# SaverBites

Static recipe site served from GitHub Pages at
<https://saverbites.xyz/>. Plain HTML, one shared
`css/style.css`, small shared scripts (navigation, language switch and the
email signup form) and no build framework. English pages live at the repository root; every translation
is a real page under `/es/`, `/fr/`, `/de/`, `/pt/`, `/it/`, `/nl/`, `/ja/`,
`/ko/` and `/ar/`.

## Add or edit a page

English pages are the only ones you edit by hand:

1. Write or edit the English page at the root (`my-recipe.html`) or in
   `recipes/`.
2. Add any new visible text to `i18n/_source.json` with
   `python tools/extract_strings.py`.
3. Translate the new strings into each `i18n/<lang>.json` with
   `python tools/translate_strings.py es fr de pt it` (needs network access).
   Its wording is machine output: check each new sentence by hand and put a
   correction in `i18n/overrides.json`, which every run re-applies.
4. Run the build:

```bash
python tools/build.py
```

That one command runs, in order: `build_prices.py` (prices from the recipe
ledgers), `nav_footer_pass.py` (header), `fix_tracker_paths.py` (footer row),
`signup_embed.py` (email signup forms on the home page, recipe pages and
footer), `ledger_row_ids.py` (ids on ledger rows), `prerender.py` (every
translated page, canonical, hreflang, sitemap), `enhance_site.py` (ad slot,
GoatCounter, JSON-LD), `asset_versions.py`, then the read-only checks
`price_audit.py` and `audit.py`.

`python tools/build.py --check` runs the checks only and changes nothing.

Nothing under `/es/`, `/fr/`, `/de/`, `/pt/`, `/it/`, `/nl/`, `/ja/`, `/ko/` or
`/ar/` is edited by hand: `prerender.py` rewrites those files from the English
page plus the dictionary, so adding a recipe is one command, not five copies.

## How a translated page is made

- `i18n/_source.json` is every user-visible English string, taken from the root
  pages and `recipes/`.
- `i18n/<lang>.json` maps each of those strings to its translation. The brand
  name, prices, numbers, units and code stay as written.
- `prerender.py` walks the HTML, translates text nodes, attributes (`title`,
  `alt`, `placeholder`, `aria-label`, meta descriptions), sets `<html lang>`,
  rewrites asset paths for the deeper folder and keeps internal links inside
  the language, then writes `<lang>/<same path>`.
- Each translated page gets its own canonical URL, the full `hreflang` set with
  `x-default`, `og:url`, `og:locale` and JSON-LD `inLanguage`, and one entry in
  `sitemap.xml`.
- The language menu (`#langSelect`) and `js/lang-switch.js` are added after the
  translation, so the option names stay in their own language. The script finds
  the site base from its own URL and the current language from the first path
  segment after it, so it works at `/SaverBites/` and at a domain root.

## Checks

```bash
python tools/build.py --check
```

`audit.py` fails the build when a page has no canonical, an incomplete hreflang
set, no language menu, a broken link, a missing GoatCounter tag, a missing
signup form or its Turnstile/privacy markup, prices that disagree with
`prices.json`, or an `html lang` that does not match its folder.

## Email recipe alerts

The signup form, Cloudflare Worker, D1 database, Resend delivery and manual
announcement workflow are documented in [`newsletter/README.md`](newsletter/README.md).
The form endpoint and Turnstile site key are public settings in
`js/signup-config.js`; server secrets stay in Cloudflare and GitHub secrets.
