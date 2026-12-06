# Search and AdSense submission notes

Everything in this file happens outside the code. The site itself is already set
up for all of it.

Site root: `https://burrell001-max.github.io/SaverBites/`

## 1. Sitemap and robots

- `sitemap.xml` lists every public page with `lastmod`, `priority` and
  `hreflang` alternates for all ten languages plus `x-default`.
- `robots.txt` allows every crawler, blocks nothing (CSS/JS are crawlable) and
  points at the sitemap:
  `Sitemap: https://burrell001-max.github.io/SaverBites/sitemap.xml`

Rebuild both after adding pages:

```bash
python tools/prerender.py
```

`prerender.py` regenerates every language folder and rewrites the sitemap, so it
is the single command that keeps URLs, `lastmod` and alternates in sync.

## 2. Google Search Console

1. Open <https://search.google.com/search-console> and add a **URL prefix**
   property for `https://burrell001-max.github.io/SaverBites/`.
2. Verify with the HTML tag method or upload the provided HTML file to the
   repository root (the existing `googled689e5fb78af45db.html` file covers
   Google verification for the parent account).
3. Submit `https://burrell001-max.github.io/SaverBites/sitemap.xml` under
   **Sitemaps**.
4. Use **URL Inspection → Request indexing** for the homepage, `blog.html` and
   `contact.html` after the first deploy.

## 3. IndexNow (Bing, Yahoo, Yandex and partners)

The key is already published at the site root:

- Key file: `9f2c7b41d8a35e6c04b7f19d2a6c8e53.txt`
- Key value: `9f2c7b41d8a35e6c04b7f19d2a6c8e53`

The key file must stay at the repository root and keep that exact filename —
IndexNow verifies ownership by fetching
`https://burrell001-max.github.io/SaverBites/9f2c7b41d8a35e6c04b7f19d2a6c8e53.txt`.

Submit URLs after a deploy (one POST indexes them on every participating
engine):

```bash
curl -X POST https://api.indexnow.org/indexnow \
  -H "Content-Type: application/json; charset=utf-8" \
  -d '{
    "host": "burrell001-max.github.io",
    "key": "9f2c7b41d8a35e6c04b7f19d2a6c8e53",
    "keyLocation": "https://burrell001-max.github.io/SaverBites/9f2c7b41d8a35e6c04b7f19d2a6c8e53.txt",
    "urlList": [
      "https://burrell001-max.github.io/SaverBites/",
      "https://burrell001-max.github.io/SaverBites/blog.html",
      "https://burrell001-max.github.io/SaverBites/contact.html"
    ]
  }'
```

Also add the site in <https://www.bing.com/webmasters> and submit the same
sitemap there; Bing is the largest IndexNow consumer.

## 4. Google AdSense

Before applying, confirm in the AdSense policy centre:

- **Privacy policy** (`privacy.html`) covers cookies, Google Analytics, Google
  AdSense and advertising consent, and is linked in every page footer.
- **About** (`about.html`), **Contact** (`contact.html`) and **Terms**
  (`terms.html`) exist and are linked in the header and footer.
- Each page reserves a fixed-size ad slot (`.ad-slot.ad-leaderboard`, 728×90,
  90 px reserved height) so ads cannot cause layout shift. Paste the AdSense
  unit inside that slot only — the slot already sits above the footer, away from
  the navigation and buttons.
- `ads.txt` is present at the site root.

Steps after approval:

1. Add the AdSense loader script to the `<head>` of the English pages and re-run
   `python tools/prerender.py` so all ten languages get it.
2. Replace the placeholder inside each `.ad-slot` with the ad unit code.
3. Keep one ad per page until the site has more content depth.

## 5. Analytics

GoatCounter (`https://yesno.goatcounter.com/count`) is loaded on every page,
alongside Google Analytics. Both are disclosed in `privacy.html`.
