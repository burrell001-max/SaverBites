# Search and advertising setup

The code side of this list is done; the rest happens in the consoles.

## 1. What the pages carry

Every page, in all ten languages, is pre-rendered with:

- `title`, `description`, canonical URL and ten `hreflang` alternates plus
  `x-default`, all pointing at the matching language URL;
- `<html lang>` and `dir="rtl"` on Arabic, so the whole layout mirrors;
- Open Graph and Twitter tags;
- JSON-LD: `WebSite` + `WebPage` sitewide, `Article` on the fourteen guides,
  `CollectionPage` + `ItemList` on `blog.html`, and the `Recipe` block every
  recipe already had;
- the GoatCounter pageview script in `<head>`, just before `</head>`, for
  the `saverbites.goatcounter.com` account;
- a language menu in the header (`#langSelect`, `js/lang-switch.js`) that
  sends the visitor to the same page in the chosen language;
- a fixed-height ad slot at the end of `<main>` (728×90, 320×100 on phones),
  so an ad can never shift the layout.

`tools/audit.py` fails when a page loses any of these, or when an internal link
stops resolving:

```
python3 tools/audit.py
```

## 2. Google Search Console

1. Add the URL-prefix property `https://burrell001-max.github.io/SaverBites/`.
2. Verify with the HTML file method and commit the file to the repository root.
3. Submit `sitemap.xml` (one URL per page per language, with `priority`).
4. Use URL Inspection on `index.html`, `blog.html` and one recipe page, and
   request indexing.
5. After a week, check "Page indexing": every translated page is a real page
   with its own canonical, so `/ar/index.html` should be indexed as itself.

## 3. Bing Webmaster Tools and IndexNow

1. Import the site from Google Search Console, or verify with the same file.
2. Submit `sitemap.xml`.
3. IndexNow is wired up through `tools/indexnow.py`:
   - key file: `9f2c7b41d8a35e6c04b7f19d2a6c8e53.txt` at the repository root;
   - `python3 tools/indexnow.py --all` posts every sitemap URL to
     `api.indexnow.org`; without `--all` it posts only the pages that changed
     since `BEFORE_SHA`;
   - submitting automatically on every push needs a GitHub Action, and adding
     a file under `.github/workflows/` requires a token with the `workflow`
     scope. The current OAuth app is refused (`refusing to allow an OAuth App
     to create or update workflow ... without workflow scope`), so add that
     workflow from the GitHub web UI, or run the command below after pushing.
4. Check a run before trusting it:

   ```
   python3 tools/indexnow.py --dry-run
   python3 tools/indexnow.py --all --dry-run
   ```

   Google does not take part in IndexNow; it reads `sitemap.xml` and links.
   There is no separate sitemap ping endpoint to call any more (Google retired
   its own in 2023, Bing in 2022).

## 4. AdSense

The policy groundwork is in place:

- HTTPS only (GitHub Pages), mobile layouts checked at 390 px and 1366 px;
- About, Contact, Privacy Policy and Terms are complete pages, linked in the
  footer of every page and in the header's Tools menu;
- every page is a real page: 45 recipes with costs, 14 guides, and the hubs;
- ad slots sit at the end of the content, never in the header or beside the
  navigation or a button.

To go live:

1. Paste each ad unit inside the marked slot in the page's HTML (and in
   `tools/enhance_site.py` so a rebuild keeps it), or accept Auto ads and leave
   the reserved slots as fallbacks.
2. Add the AdSense loader once, in the `<head>` block of
   `tools/build_pages.py`, then rebuild.
3. Add `ads.txt` at the repository root with the line AdSense gives you
   (`google.com, pub-XXXXXXXXXXXXXXXX, DIRECT, f08c47fec0942fa0`).
4. Request review only after the sitemap is submitted. A consent message
   (Google's CMP or another certified one) is required for EEA/UK traffic; the
   privacy policy already describes cookies, analytics and advertising.

## 5. Rebuild and publish

```
python3 tools/prerender.py      # regenerate every language from i18n/*.json
python3 tools/enhance_site.py   # header, analytics, ad slots, JSON-LD, terms
python3 tools/audit.py          # exits non-zero on any gap
python3 tools/indexnow.py --all # tell Bing/Yandex about the new URLs
git add -A && git commit -m "…" && git push
```

GitHub Pages serves the repository root from `main`, so a push publishes.
