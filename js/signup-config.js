/* Public browser settings for the SaverBites email form.
 * No secrets belong in this file. Replace both placeholder values during setup:
 *   endpoint          the deployed Cloudflare Worker address (https://....workers.dev)
 *   turnstileSiteKey  the public site key from the Cloudflare Turnstile widget
 * The Worker URL and Turnstile site key are safe to show in page source.
 */
window.SB_SIGNUP_CONFIG = {
  endpoint: "https://REPLACE-WITH-YOUR-WORKER.workers.dev",
  turnstileSiteKey: "REPLACE_WITH_TURNSTILE_SITE_KEY"
};
