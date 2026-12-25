# SaverBites email recipe alerts

This folder holds SaverBites' own email signup and announcement service. Nothing
here sends email until the steps below are completed and the owner starts a
workflow by hand.

## How it fits together

- **Site (GitHub Pages):** `js/signup-config.js`, `js/signup.js` and the forms
  placed by `tools/signup_embed.py` on the home page, recipe pages and footer.
  GitHub Pages only serves these static files.
- **Cloudflare Worker `saverbites-signup`:** `/signup`, `/confirm`,
  `/unsubscribe`, `/webhooks/resend` and owner-only `/admin/*` routes. It uses
  the private D1 binding `DB` and holds all server secrets.
- **Cloudflare D1 `saverbites-newsletter`:** subscribers, hashed confirmation
  and unsubscribe tokens, campaign send records, message IDs, and short-lived
  abuse counters. It is reachable only through the Worker binding.
- **Cloudflare Turnstile:** public site key in `js/signup-config.js`, secret key
  only in the Worker. The browser sends the token with action `signup`.
- **Resend:** sends from `SaverBites <info@saverbites.xyz>` with Reply-To
  `info@saverbites.xyz`. Signed bounce and complaint webhooks stop future mail.
- **GitHub Actions:** `.github/workflows/announce-recipes.yml` runs only on
  manual `workflow_dispatch`, only when the repository owner starts it. It calls
  `newsletter/cli/announce.mjs`, which never reads the subscriber list itself.

No subscriber data, API keys, admin token or other secrets belong in this
repository. Preview and test modes do not write to the subscriber list. A live
send needs a typed `SEND` confirmation and never sends the same recipe set to
the same subscriber twice.

## Local checks (no accounts needed)

```bash
cd newsletter/worker
node --test test/worker.test.mjs
```

The tests use Node 24's built-in SQLite with a D1-shaped adapter and mocked
Resend and Turnstile responses. They cover validation, honeypot, CAPTCHA,
origin checks, IP/address limits, generic replies, expired and reused links,
language fallback (including Arabic RTL), unsubscribe, one-click headers,
bounces, complaints, quota and permanent failures, no duplicate announcement,
admin auth, export/delete, unusable config, action pages and log redaction.

Check the announcement CLI parses real recipe pages without calling a Worker:

```bash
node newsletter/cli/announce.mjs --help
```

## One-time setup

These steps create accounts, add DNS records and deploy. Do them only after the
owner approves. Commands are run from `saverbites/newsletter/worker` unless
noted. Use `npx wrangler@4 ...` if `wrangler` is not installed globally.

### 1. Cloudflare: database, Worker secrets and deploy

1. Create a Cloudflare account, then log Wrangler in (this opens a browser):
   ```bash
   cd newsletter/worker
   npx wrangler login
   ```
2. Create the database and copy its `database_id` into
   `wrangler.toml`, replacing the zero placeholder:
   ```bash
   npx wrangler d1 create saverbites-newsletter
   ```
3. Apply the schema to the remote database:
   ```bash
   npx wrangler d1 migrations apply saverbites-newsletter --remote
   ```
4. Set each Worker secret. Wrangler prompts for the value, so it is not kept in
   shell history or logs:
   ```bash
   npx wrangler secret put RESEND_API_KEY
   npx wrangler secret put RESEND_WEBHOOK_SECRET
   npx wrangler secret put TURNSTILE_SECRET_KEY
   npx wrangler secret put ADMIN_TOKEN
   npx wrangler secret put IP_HASH_SECRET
   npx wrangler secret put POSTAL_ADDRESS
   ```
   - `ADMIN_TOKEN` must be at least 32 characters. Generate a random value
     (for example `openssl rand -base64 48`) and keep it only in the Worker and
     in GitHub Actions secrets. It is never put in a page or the repository.
   - `IP_HASH_SECRET` is a separate random value. Rate-limit buckets use keyed
     HMAC hashes, never raw IP addresses.
   - `POSTAL_ADDRESS` is the full postal address printed in every marketing
     email footer. While it is missing or still a placeholder, preview shows
     `[POSTAL ADDRESS REQUIRED]`, and test and live sends are blocked.
5. Deploy, then note the `https://saverbites-signup.<your-subdomain>.workers.dev`
   address:
   ```bash
   npx wrangler deploy
   ```
   `wrangler.toml` sets `workers_dev = true`; DNS stays at Porkbun.
6. Confirm the Worker reports usable settings:
   ```bash
   cd ../..
   NEWSLETTER_WORKER_URL="https://saverbites-signup.<your-subdomain>.workers.dev" \
   NEWSLETTER_ADMIN_TOKEN="<admin token>" \
     node newsletter/cli/admin.mjs config
   ```
   Expected fields: `postal_address_configured`, `resend_configured`,
   `webhook_configured`, `turnstile_configured` all `true`.

Optional local Worker check before deploying (writes only inside the ignored
`dist/` folder):

```bash
cd newsletter/worker
npx wrangler deploy --dry-run --outdir dist
```

### 2. Resend: sending domain, DNS and webhook

1. Create a Resend account and add `saverbites.xyz` as a sending domain. Use
   `info@saverbites.xyz` for sending and replies.
2. Add the DNS records Resend shows for the domain at Porkbun. Copy the exact
   values from Resend; the typical set is below. Do **not** replace the existing
   Porkbun MX records or the root SPF record `v=spf1 include:_spf.porkbun.com
   ~all`. Do not add Resend to the root SPF.

   | Type | Host / name | Value | Purpose |
   | --- | --- | --- | --- |
   | TXT | `resend._domainkey` | exact `p=...` value from Resend | DKIM |
   | MX | `send` | `feedback-smtp.us-east-1.amazonses.com` (priority 10; use the region Resend shows) | return-path mail |
   | TXT | `send` | `v=spf1 include:amazonses.com ~all` | return-path SPF |
   | TXT | `_dmarc` | `v=DMARC1; p=none; rua=mailto:info@saverbites.xyz` | DMARC reporting |

   Resend may instead show `CNAME` records for `send` and `rsend` (or another
   region). If so, add those exact CNAME records instead of the MX/TXT pair.
   Verify the domain in Resend and wait until it shows verified.
3. Create a Resend API key with permission to send, and put it in the Worker as
   `RESEND_API_KEY`.
4. In Resend, add a webhook for `email.bounced` and `email.complained` with URL
   `https://saverbites-signup.<your-subdomain>.workers.dev/webhooks/resend`.
   Copy its signing secret (`whsec_...`) into the Worker as
   `RESEND_WEBHOOK_SECRET`. The Worker verifies the Svix signature; it never
   reads event data from an unsigned request.

SPF, DKIM and DMARC can take time to propagate. Check them with DNS lookups
before a test send.

### 3. Cloudflare Turnstile

1. In the Cloudflare dashboard, create a Turnstile widget for `saverbites.xyz`
   in Managed mode.
2. Copy the **site key** into `js/signup-config.js` as `turnstileSiteKey`.
3. Store the **secret key** in the Worker as `TURNSTILE_SECRET_KEY`.
4. The form renders the widget with action `signup`; the Worker checks that
   action. If the widget is missing or fails, the form stays on the page and
   shows the translated captcha message.

### 4. Publish the form settings

Edit `js/signup-config.js` in the site repository. Replace only the two public
placeholders:

```js
window.SB_SIGNUP_CONFIG = {
  endpoint: "https://saverbites-signup.<your-subdomain>.workers.dev",
  turnstileSiteKey: "<public Turnstile site key>"
};
```

No secret goes in this file. Commit and push the change only after approval.
The forms, scripts and Turnstile loader are already on the generated pages;
`tools/signup_embed.py` (run by `tools/build.py`) inserts them before
translation so all ten languages and Arabic RTL get the same markup.

### 5. GitHub Actions secrets

In the GitHub repository, open **Settings → Secrets and variables → Actions**
and add:

- `NEWSLETTER_WORKER_URL`: `https://saverbites-signup.<your-subdomain>.workers.dev`
- `NEWSLETTER_ADMIN_TOKEN`: the same value as the Worker's `ADMIN_TOKEN`
- `NEWSLETTER_TEST_EMAIL`: the owner's own inbox for test sends only

Do not put these values in workflow files, repository variables or commits.

## Signup and subscriber lifecycle

- The form asks only for an email address. Hidden fields carry the page
  language, current path and honeypot; Turnstile supplies a single-use token.
- `/signup` returns the same `202` message for a new address, an existing
  unconfirmed address, an already confirmed address and an unsubscribed
  address. The email is only sent when appropriate.
- Confirmation links are 256-bit random tokens. Only a SHA-256 hash is stored,
  and links expire after 24 hours. The token is in the URL fragment and is
  posted by the confirmation page, so it is not sent in a normal page request
  or stored in access logs. Confirming a different browser does not break the
  original link for an unconfirmed signup.
- Each announcement email has a fresh random unsubscribe token (hash stored),
  a visible unsubscribe link, and `List-Unsubscribe` plus
  `List-Unsubscribe-Post: List-Unsubscribe=One-Click`. The one-click endpoint
  always answers empty `200`.
- A signed bounce or complaint event marks the subscriber suppressed, so no
  later announcements go to that address. Confirmations and announcements are
  both skipped while suppressed.
- Unconfirmed signups are removed after 7 days; anti-abuse records after 2 days.
- `privacy.html` and its nine translations describe the data, providers,
  retention and choices. The policy version is recorded with each consent.

## Announce new recipes

Run the workflow by hand: **Actions → Announce Recipes → Run workflow**.

1. **preview:** shows the email for all ten languages in the run summary and
   uploads `newsletter-preview` (HTML, text, subjects). It never contacts the
   mailing list and does not need Resend.
2. **test:** sends one test email to `NEWSLETTER_TEST_EMAIL`, in English, marked
   as a test. It uses the real Resend path but does not write subscriber send
   records. Live sending stays blocked until `POSTAL_ADDRESS` is set.
3. **send:** requires `confirm` to be exactly `SEND`. It sends to confirmed,
   non-suppressed subscribers in batches of up to 20 per request; the CLI repeats
   requests until done. Each subscriber gets the language saved at signup when
   that recipe has a translation, otherwise English.

The recipe input is a comma-separated list of page names, for example
`chicken-noodle-soup,lentil-cottage-pie` (`.html` is accepted and removed).
Every link points at `https://saverbites.xyz` (or its language folder).

The campaign key is a hash of the sorted recipe page names. Sending the same
set of recipes again never emails the same confirmed person twice; a new set
is a new announcement. Quota and authentication errors are recorded as
`retry`; permanent recipient errors as `failed`; an uncertain provider outcome
stays `sending` and is never retried automatically. Check the Worker logs and
Resend dashboard before repeating a partial run.

Local preview (no account needed, reads the checkout only):

```bash
MODE=preview RECIPES=chicken-noodle-soup,lentil-cottage-pie \
NEWSLETTER_WORKER_URL="http://127.0.0.1:8787" \
NEWSLETTER_ADMIN_TOKEN="<local admin token of at least 32 characters>" \
  node newsletter/cli/announce.mjs
```

This still needs a locally running Worker with matching local secrets. The
workflow logs contain only counts, statuses and public recipe names; they never
print email addresses, tokens or keys.

## Export or delete a subscriber

The admin CLI needs `NEWSLETTER_WORKER_URL` and `NEWSLETTER_ADMIN_TOKEN` in the
environment. It does not print the token. Run from the repository root:

```bash
# Show stored data for one subscriber (export)
node newsletter/cli/admin.mjs export --email reader@example.com

# Delete subscriber, message records, send records and unsubscribe links
node newsletter/cli/admin.mjs delete --email reader@example.com --yes

# Manually suppress or restore an address
node newsletter/cli/admin.mjs suppress --email reader@example.com
node newsletter/cli/admin.mjs clear-suppression --email reader@example.com
```

`export` prints the stored subscriber record as JSON to stdout, so handle that
output as personal data and do not paste it into an issue, commit or workflow
log. Delete is permanent. Suppression keeps the address only to honour an
opt-out; a later `delete` removes it.

## Costs and free-plan limits

At low volume the stack can stay at **$0/month**:

| Service | Free allowance (at time of planning; check current terms) |
| --- | --- |
| GitHub Pages | static hosting for a public repository |
| GitHub Actions | manual workflow; small monthly minute allowance on free plan |
| Cloudflare Workers | 100,000 requests/day on the free plan |
| Cloudflare D1 | free plan includes 5 GB storage and generous daily reads/writes; check current limits |
| Cloudflare Turnstile | free |
| Resend | 3,000 emails/month and 100/day on the free plan; one daily announcement batch must fit that day's cap |

Paid upgrades if the list grows: Workers Paid about $5/month (higher request
and D1 limits), Resend Pro about $20/month (higher daily/monthly send limits and
support). There is no server to patch; Cloudflare and Resend handle delivery
infrastructure. The Resend free daily cap is the first limit a large
announcement would hit; batch status `retry` makes that visible without
double-sending.
