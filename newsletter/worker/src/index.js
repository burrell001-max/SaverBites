// SaverBites signup service. One Worker handles signup, confirmation,
// unsubscribe, signed Resend webhooks, and admin-only preview/test/send/export.
//
// Secrets never appear in responses or logs. Request handlers log event names,
// outcomes and status codes only. Email addresses, tokens and request bodies
// are never passed to the logger.

import { COPY, LANGS, allowLang } from "./i18n.js";
import {
  allowedOrigins,
  hmacHex,
  isTokenShape,
  normalizeEmail,
  originAllowed,
  randomToken,
  sanitizeSource,
  secureEqual,
  sha256Hex,
  verifySvixSignature,
  verifyTurnstile
} from "./security.js";
import {
  buildConfirmUrl,
  buildUnsubscribeUrl,
  campaignSlugs,
  renderAnnouncement,
  renderConfirmation,
  sendWithResend,
  validateCampaign
} from "./emails.js";
import { ACTION_JS, confirmPage, unsubscribePage } from "./action-page.js";

const CONSENT_VERSION = "2026-12-25";
const CONFIRM_TTL_MS = 24 * 60 * 60 * 1000;
const PENDING_TTL_MS = 7 * 24 * 60 * 60 * 1000;
const RATE_TTL_MS = 2 * 24 * 60 * 60 * 1000;
const L = 60 * 60 * 1000;
const D = 24 * 60 * 60 * 1000;
const MAX_BATCH = 25;
const GENERIC_SIGNUP = Object.freeze({ ok: true, message: "check_inbox" });

const HTML_HEADERS = {
  "Content-Type": "text/html; charset=utf-8",
  "Cache-Control": "no-store",
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "no-referrer",
  "X-Frame-Options": "DENY",
  "Content-Security-Policy":
    "default-src 'none'; style-src 'unsafe-inline'; script-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
};

function logEvent(event, fields = {}) {
  const safe = { event };
  for (const key of Object.keys(fields)) {
    const value = fields[key];
    if (value === null || ["string", "number", "boolean"].includes(typeof value)) {
      safe[key] = typeof value === "string" ? value.slice(0, 80) : value;
    }
  }
  console.log(JSON.stringify(safe));
}

function intEnv(env, name, fallback) {
  const value = Number.parseInt(env[name], 10);
  return Number.isFinite(value) && value > 0 ? value : fallback;
}

function json(data, status = 200, extraHeaders = {}) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store",
      "X-Content-Type-Options": "nosniff",
      ...extraHeaders
    }
  });
}

function html(body, status = 200, extraHeaders = {}) {
  return new Response(body, { status, headers: { ...HTML_HEADERS, ...extraHeaders } });
}

async function readJson(request, maxBytes = 32768) {
  const type = String(request.headers.get("Content-Type") || "").toLowerCase();
  if (!type.startsWith("application/json")) return null;
  const declared = Number(request.headers.get("Content-Length") || "0");
  if (declared > maxBytes) return null;
  let text;
  try {
    text = await request.text();
  } catch {
    return null;
  }
  if (text.length > maxBytes) return null;
  try {
    const value = JSON.parse(text);
    return value && typeof value === "object" && !Array.isArray(value) ? value : null;
  } catch {
    return null;
  }
}

function postalForSend(env) {
  const value = String(env.POSTAL_ADDRESS || "").trim();
  if (value.length < 10 || /REPLACE_|PLACEHOLDER|POSTAL ADDRESS REQUIRED/i.test(value)) {
    return null;
  }
  return value;
}

function postalForPreview(env) {
  return postalForSend(env) || "[POSTAL ADDRESS REQUIRED]";
}

function sendConfigured(env) {
  return Boolean(env.RESEND_API_KEY && postalForSend(env));
}

function siteUrl(env) {
  return String(env.SITE_URL || "https://saverbites.xyz").replace(/\/+$/, "");
}

function workerBase(env, request) {
  return String(env.PUBLIC_BASE_URL || new URL(request.url).origin).replace(/\/+$/, "");
}

function fromHeader(env) {
  const email = String(env.FROM_EMAIL || "info@saverbites.xyz");
  const name = String(env.FROM_NAME || "SaverBites");
  return `${name} <${email}>`;
}

function replyTo(env) {
  return String(env.REPLY_TO || env.FROM_EMAIL || "info@saverbites.xyz");
}

function baseMail(env, to, rendered, extraHeaders = {}) {
  return {
    from: fromHeader(env),
    to: [to],
    reply_to: replyTo(env),
    subject: rendered.subject,
    html: rendered.html,
    text: rendered.text,
    ...(Object.keys(extraHeaders).length ? { headers: extraHeaders } : {})
  };
}

function corsFor(env, origin) {
  if (!originAllowed(env, origin)) return {};
  return {
    "Access-Control-Allow-Origin": origin,
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Accept",
    "Access-Control-Max-Age": "86400",
    Vary: "Origin"
  };
}

async function countRate(db, bucketKey, since) {
  const row = await db
    .prepare("SELECT COUNT(*) AS n FROM rate_events WHERE bucket_key = ? AND created_at >= ?")
    .bind(bucketKey, since)
    .first();
  return Number(row && row.n ? row.n : 0);
}

async function rateAllowed(db, bucketKey, now, limits) {
  const [hour, day] = await Promise.all([
    countRate(db, bucketKey, now - L),
    countRate(db, bucketKey, now - D)
  ]);
  return { allowed: hour < limits.hourly && day < limits.daily, hour, day };
}

async function addRateEvent(db, bucketKey, now) {
  await db
    .prepare("INSERT INTO rate_events (bucket_key, created_at) VALUES (?, ?)")
    .bind(bucketKey, now)
    .run();
}

async function sendConfirmation(env, db, { subscriberId, email, lang, token, originBase, now }) {
  if (!sendConfigured(env)) {
    logEvent("confirmation", { outcome: "blocked_config" });
    return "blocked";
  }
  const confirmUrl = buildConfirmUrl(originBase, lang, token);
  const rendered = renderConfirmation({
    lang,
    confirmUrl,
    postalAddress: postalForSend(env),
    siteUrl: siteUrl(env)
  });
  const tokenHash = await sha256Hex(token);
  const result = await sendWithResend(
    env,
    baseMail(env, email, rendered),
    `confirm-${subscriberId}-${tokenHash.slice(0, 24)}`
  );
  if (result.kind === "sent") {
    await db
      .prepare(
        "INSERT OR REPLACE INTO messages (id, subscriber_id, kind, campaign_key, created_at) VALUES (?, ?, 'confirmation', NULL, ?)"
      )
      .bind(result.id, subscriberId, now)
      .run();
    logEvent("confirmation", { outcome: "sent" });
    return "sent";
  }
  logEvent("confirmation", { outcome: result.kind, provider_status: result.status || 0 });
  return result.kind;
}

async function handleSignup(request, env) {
  const origin = request.headers.get("Origin") || "";
  const cors = corsFor(env, origin);
  if (origin && !originAllowed(env, origin)) {
    return json({ ok: false, code: "origin_not_allowed" }, 403);
  }

  const body = await readJson(request, 16384);
  if (!body) return json({ ok: false, code: "bad_request" }, 400, cors);

  // A filled honeypot gets the normal success response and does nothing else.
  if (typeof body.website === "string" && body.website.trim() !== "") {
    logEvent("signup", { outcome: "honeypot" });
    return json(GENERIC_SIGNUP, 202, cors);
  }

  const email = normalizeEmail(body.email);
  if (!email) return json({ ok: false, code: "invalid_email" }, 400, cors);
  const lang = allowLang(body.lang);
  const source = sanitizeSource(body.source);

  const turnstileOk = await verifyTurnstile(env, body.turnstileToken);
  if (!turnstileOk) {
    logEvent("signup", { outcome: "captcha_failed" });
    return json({ ok: false, code: "captcha_failed" }, 400, cors);
  }
  if (!env.DB || !env.IP_HASH_SECRET) {
    logEvent("signup", { outcome: "config_error" });
    return json({ ok: false, code: "server_error" }, 503, cors);
  }

  const db = env.DB;
  const now = Date.now();
  const ip = request.headers.get("CF-Connecting-IP") || "unknown";
  const [ipKey, emailKey] = await Promise.all([
    hmacHex(env.IP_HASH_SECRET, `signup-ip:${ip}`).then((h) => `ip:${h}`),
    hmacHex(env.IP_HASH_SECRET, `signup-email:${email}`).then((h) => `email:${h}`)
  ]);

  // Housekeeping runs on signup so no separate cron job is needed.
  await db.prepare("DELETE FROM rate_events WHERE created_at < ?").bind(now - RATE_TTL_MS).run();
  await db
    .prepare("DELETE FROM subscribers WHERE status = 'pending' AND consent_at < ?")
    .bind(now - PENDING_TTL_MS)
    .run();

  const ipLimits = {
    hourly: intEnv(env, "RATE_IP_HOURLY", 5),
    daily: intEnv(env, "RATE_IP_DAILY", 20)
  };
  const emailLimits = {
    hourly: intEnv(env, "RATE_EMAIL_HOURLY", 3),
    daily: intEnv(env, "RATE_EMAIL_DAILY", 5)
  };

  const ipCheck = await rateAllowed(db, ipKey, now, ipLimits);
  if (!ipCheck.allowed) {
    logEvent("signup", { outcome: "rate_limited_ip" });
    return json({ ok: false, code: "rate_limited" }, 429, { ...cors, "Retry-After": "3600" });
  }
  await addRateEvent(db, ipKey, now);

  const existing = await db
    .prepare(
      "SELECT id, status, suppressed_at FROM subscribers WHERE email = ?"
    )
    .bind(email)
    .first();

  if (existing && existing.suppressed_at !== null) {
    // Bounce and complaint suppression stops all email until an admin clears it.
    logEvent("signup", { outcome: "suppressed" });
    return json(GENERIC_SIGNUP, 202, cors);
  }
  if (existing && existing.status === "confirmed") {
    // A confirmed address gets no second confirmation. The response is the
    // same as for a new address, so the caller cannot learn it is on the list.
    logEvent("signup", { outcome: "already_confirmed" });
    return json(GENERIC_SIGNUP, 202, cors);
  }

  const originBase = workerBase(env, request);
  const emailCheck = await rateAllowed(db, emailKey, now, emailLimits);
  if (!emailCheck.allowed) {
    logEvent("signup", { outcome: "rate_limited_email" });
    return json(GENERIC_SIGNUP, 202, cors);
  }
  await addRateEvent(db, emailKey, now);

  const confirmToken = randomToken();
  const confirmHash = await sha256Hex(confirmToken);
  const expiresAt = now + CONFIRM_TTL_MS;
  let subscriberId = null;

  if (!existing) {
    const inserted = await db
      .prepare(
        `INSERT INTO subscribers
          (email, language, status, confirm_token_hash, confirm_expires_at,
           consent_at, consent_version, consent_source, created_at, updated_at)
         VALUES (?, ?, 'pending', ?, ?, ?, ?, ?, ?, ?)`
      )
      .bind(email, lang, confirmHash, expiresAt, now, CONSENT_VERSION, source, now, now)
      .run();
    subscriberId = Number(inserted.meta.last_row_id);
  } else if (existing.status === "pending") {
    const updated = await db
      .prepare(
        `UPDATE subscribers
         SET language = ?, confirm_token_hash = ?, confirm_expires_at = ?,
             consent_at = ?, consent_version = ?, consent_source = ?, updated_at = ?
         WHERE id = ? AND status = 'pending' AND suppressed_at IS NULL`
      )
      .bind(lang, confirmHash, expiresAt, now, CONSENT_VERSION, source, now, existing.id)
      .run();
    if (Number(updated.meta.changes) === 1) subscriberId = Number(existing.id);
  } else if (existing.status === "unsubscribed") {
    // A new signup starts a fresh pending confirmation. Nothing is sent to an
    // unconfirmed address, so a stale old confirmation link cannot revive it.
    const updated = await db
      .prepare(
        `UPDATE subscribers
         SET language = ?, status = 'pending', confirm_token_hash = ?, confirm_expires_at = ?,
             unsubscribed_at = NULL, consent_at = ?, consent_version = ?, consent_source = ?,
             updated_at = ?
         WHERE id = ? AND status = 'unsubscribed' AND suppressed_at IS NULL`
      )
      .bind(lang, confirmHash, expiresAt, now, CONSENT_VERSION, source, now, existing.id)
      .run();
    if (Number(updated.meta.changes) === 1) subscriberId = Number(existing.id);
  }

  if (subscriberId !== null) {
    await sendConfirmation(env, db, {
      subscriberId,
      email,
      lang,
      token: confirmToken,
      originBase,
      now
    });
  }
  return json(GENERIC_SIGNUP, 202, cors);
}

async function handleConfirm(request, env) {
  const body = await readJson(request, 4096);
  const token = body && typeof body.token === "string" ? body.token : "";
  if (!isTokenShape(token)) return json({ ok: false, code: "invalid" });

  const db = env.DB;
  const tokenHash = await sha256Hex(token);
  const row = await db
    .prepare(
      "SELECT id, status, confirm_expires_at, suppressed_at FROM subscribers WHERE confirm_token_hash = ?"
    )
    .bind(tokenHash)
    .first();
  if (!row || row.confirm_expires_at === null) {
    logEvent("confirm", { outcome: "invalid" });
    return json({ ok: false, code: "invalid" });
  }

  const now = Date.now();
  if (Number(row.confirm_expires_at) < now) {
    await db
      .prepare(
        "UPDATE subscribers SET confirm_token_hash = NULL, confirm_expires_at = NULL, updated_at = ? WHERE id = ? AND confirm_token_hash = ?"
      )
      .bind(now, row.id, tokenHash)
      .run();
    logEvent("confirm", { outcome: "expired" });
    return json({ ok: false, code: "expired" });
  }
  if (row.status !== "pending" || row.suppressed_at !== null) {
    logEvent("confirm", { outcome: "invalid_state" });
    return json({ ok: false, code: "invalid" });
  }

  const updated = await db
    .prepare(
      `UPDATE subscribers
       SET status = 'confirmed', confirmed_at = ?, unsubscribed_at = NULL,
           confirm_token_hash = NULL, confirm_expires_at = NULL, updated_at = ?
       WHERE id = ? AND status = 'pending' AND suppressed_at IS NULL
         AND confirm_token_hash = ? AND confirm_expires_at >= ?`
    )
    .bind(now, now, row.id, tokenHash, now)
    .run();
  if (Number(updated.meta.changes) !== 1) {
    logEvent("confirm", { outcome: "invalid_state" });
    return json({ ok: false, code: "invalid" });
  }
  logEvent("confirm", { outcome: "confirmed" });
  return json({ ok: true, code: "confirmed" });
}

async function lookupUnsubscribe(env, token) {
  if (!isTokenShape(token)) return null;
  const tokenHash = await sha256Hex(token);
  return env.DB.prepare(
    `SELECT t.token_hash, t.subscriber_id, s.language, s.status, s.suppressed_at
     FROM unsubscribe_tokens t JOIN subscribers s ON s.id = t.subscriber_id
     WHERE t.token_hash = ?`
  )
    .bind(tokenHash)
    .first();
}

async function handleUnsubscribe(request, env, url) {
  const type = String(request.headers.get("Content-Type") || "").toLowerCase();
  const isJson = type.startsWith("application/json");
  let token = "";
  let body = null;

  if (isJson) {
    body = await readJson(request, 4096);
    token = body && typeof body.token === "string" ? body.token : "";
  } else {
    // RFC 8058 one-click: POST to the List-Unsubscribe URL. The token is in
    // the query string, as required by that URL-based protocol.
    token = url.searchParams.get("t") || "";
    try {
      await request.text();
    } catch {
      // The body is not needed; the token in the URL is the request.
    }
  }

  const row = await lookupUnsubscribe(env, token);
  if (!row) {
    logEvent("unsubscribe", { outcome: "invalid" });
    if (isJson) return json({ ok: false, code: "invalid" });
    return new Response("", { status: 200, headers: { "Cache-Control": "no-store" } });
  }

  if (row.status === "unsubscribed") {
    logEvent("unsubscribe", { outcome: "already" });
    if (isJson) return json({ ok: true, already: true });
    return new Response("", { status: 200, headers: { "Cache-Control": "no-store" } });
  }

  const now = Date.now();
  const updated = await env.DB.prepare(
    `UPDATE subscribers
     SET status = 'unsubscribed', unsubscribed_at = ?, confirm_token_hash = NULL,
         confirm_expires_at = NULL, updated_at = ?
     WHERE id = ?`
  )
    .bind(now, now, row.subscriber_id)
    .run();
  if (isJson) {
    if (Number(updated.meta.changes) !== 1) return json({ ok: false, code: "invalid" });
    logEvent("unsubscribe", { outcome: "done" });
    return json({ ok: true });
  }
  logEvent("unsubscribe", { outcome: Number(updated.meta.changes) === 1 ? "done" : "none" });
  // One-click requests always get an empty success response, valid token or not.
  return new Response("", { status: 200, headers: { "Cache-Control": "no-store" } });
}

function isBounceOrComplaint(type) {
  return type === "email.bounced" || type === "email.complained" || type === "email.complaint";
}

async function handleResendWebhook(request, env) {
  if (!env.RESEND_WEBHOOK_SECRET || !env.DB) {
    logEvent("webhook", { outcome: "config_error" });
    return json({ ok: false, code: "server_error" }, 503);
  }
  const raw = await request.text();
  if (raw.length > 65536) return json({ ok: false, code: "too_large" }, 413);
  const valid = await verifySvixSignature(
    env.RESEND_WEBHOOK_SECRET,
    request.headers,
    raw,
    Math.floor(Date.now() / 1000)
  );
  if (!valid) {
    logEvent("webhook", { outcome: "bad_signature" });
    return json({ ok: false, code: "invalid_signature" }, 400);
  }

  let event;
  try {
    event = JSON.parse(raw);
  } catch {
    return json({ ok: false, code: "bad_request" }, 400);
  }
  const type = event && typeof event.type === "string" ? event.type : "";
  if (!isBounceOrComplaint(type)) {
    logEvent("webhook", { outcome: "ignored", type });
    return json({ ok: true });
  }

  const data = event.data && typeof event.data === "object" ? event.data : {};
  const db = env.DB;
  let subscriberId = null;
  if (typeof data.email_id === "string" && data.email_id) {
    const message = await db
      .prepare("SELECT subscriber_id FROM messages WHERE id = ?")
      .bind(data.email_id)
      .first();
    if (message) subscriberId = Number(message.subscriber_id);
  }
  if (subscriberId === null && Array.isArray(data.to)) {
    for (const candidate of data.to) {
      const email = normalizeEmail(candidate);
      if (!email) continue;
      const row = await db.prepare("SELECT id FROM subscribers WHERE email = ?").bind(email).first();
      if (row) {
        subscriberId = Number(row.id);
        break;
      }
    }
  }

  if (subscriberId === null) {
    logEvent("webhook", { outcome: "unmatched", type });
    return json({ ok: true });
  }
  const now = Date.now();
  const reason = type === "email.bounced" ? "bounce" : "complaint";
  await db
    .prepare(
      `UPDATE subscribers
       SET suppressed_at = COALESCE(suppressed_at, ?),
           suppression_reason = COALESCE(suppression_reason, ?),
           confirm_token_hash = NULL, confirm_expires_at = NULL, updated_at = ?
       WHERE id = ?`
    )
    .bind(now, reason, now, subscriberId)
    .run();
  logEvent("webhook", { outcome: "suppressed", type });
  return json({ ok: true });
}

async function adminAuthorized(request, env) {
  // Admin routes are for CLI and GitHub Actions only, never for a browser page.
  if (request.headers.get("Origin")) return false;
  const header = request.headers.get("Authorization") || "";
  if (!header.startsWith("Bearer ")) return false;
  if (!env.ADMIN_TOKEN || env.ADMIN_TOKEN.length < 32) return false;
  return secureEqual(header.slice("Bearer ".length), env.ADMIN_TOKEN);
}

async function handleAdmin(request, env, url) {
  const path = url.pathname;
  const method = request.method.toUpperCase();
  const db = env.DB;

  if (method === "GET" && path === "/admin/config") {
    return json({
      ok: true,
      postal_address_configured: Boolean(postalForSend(env)),
      resend_configured: Boolean(env.RESEND_API_KEY),
      webhook_configured: Boolean(env.RESEND_WEBHOOK_SECRET),
      turnstile_configured: Boolean(env.TURNSTILE_SECRET_KEY),
      from_email: String(env.FROM_EMAIL || "info@saverbites.xyz"),
      reply_to: replyTo(env),
      site_url: siteUrl(env)
    });
  }

  if (method === "POST" && path === "/admin/preview") {
    const body = await readJson(request, 65536);
    const campaign = validateCampaign(body && body.campaign);
    if (!campaign) return json({ ok: false, code: "invalid_campaign" }, 400);
    const base = workerBase(env, request);
    const previews = LANGS.map((lang) => {
      const rendered = renderAnnouncement({
        requestedLang: lang,
        campaign,
        unsubscribeUrl: buildUnsubscribeUrl(base, "preview-token-not-valid"),
        postalAddress: postalForPreview(env),
        siteUrl: siteUrl(env),
        test: false
      });
      return {
        requestedLang: lang,
        emailLang: rendered.emailLang,
        subject: rendered.subject,
        html: rendered.html,
        text: rendered.text
      };
    });
    return json({
      ok: true,
      previews,
      postal_address_configured: Boolean(postalForSend(env))
    });
  }

  if (method === "POST" && path === "/admin/test") {
    const body = await readJson(request, 65536);
    const campaign = validateCampaign(body && body.campaign);
    const testEmail = normalizeEmail(body && body.test_email);
    if (!campaign) return json({ ok: false, code: "invalid_campaign" }, 400);
    if (!testEmail) return json({ ok: false, code: "invalid_test_email" }, 400);
    if (!sendConfigured(env)) return json({ ok: false, code: "send_not_configured" }, 409);
    const base = workerBase(env, request);
    const rendered = renderAnnouncement({
      requestedLang: "en",
      campaign,
      unsubscribeUrl: buildUnsubscribeUrl(base, "test-preview-token"),
      postalAddress: postalForSend(env),
      siteUrl: siteUrl(env),
      test: true
    });
    const keySource = `${campaignSlugs(campaign).join(",")}:${Date.now()}:${randomToken()}`;
    const result = await sendWithResend(
      env,
      baseMail(env, testEmail, rendered),
      `test-${(await sha256Hex(keySource)).slice(0, 32)}`
    );
    if (result.kind !== "sent") {
      logEvent("test_send", { outcome: result.kind, provider_status: result.status || 0 });
      return json(
        {
          ok: false,
          code: result.kind === "retry" && result.code === "quota" ? "quota_exceeded" : "send_failed",
          provider_status: result.status || 0
        },
        502
      );
    }
    logEvent("test_send", { outcome: "sent" });
    return json({ ok: true, sent: true });
  }

  if (method === "POST" && path === "/admin/announcements/send") {
    const body = await readJson(request, 131072);
    const campaign = validateCampaign(body && body.campaign);
    if (!campaign) return json({ ok: false, code: "invalid_campaign" }, 400);
    if (!sendConfigured(env)) return json({ ok: false, code: "send_not_configured" }, 409);

    const limit = Math.min(MAX_BATCH, Math.max(1, Number.parseInt(body && body.limit, 10) || 20));
    const slugs = campaignSlugs(campaign);
    const campaignKey = await sha256Hex(`saverbites-announcement-v1\n${slugs.join("\n")}`);
    const now = Date.now();
    const payloadJson = JSON.stringify(campaign);

    await db
      .prepare(
        `INSERT INTO announcements (campaign_key, slugs_json, payload_json, created_at)
         VALUES (?, ?, ?, ?)
         ON CONFLICT(campaign_key) DO UPDATE SET payload_json = excluded.payload_json`
      )
      .bind(campaignKey, JSON.stringify(slugs), payloadJson, now)
      .run();

    const eligibleSql = `FROM subscribers s
      WHERE s.status = 'confirmed' AND s.suppressed_at IS NULL
        AND NOT EXISTS (
          SELECT 1 FROM announcement_sends x
          WHERE x.campaign_key = ? AND x.subscriber_id = s.id
            AND x.status IN ('sent', 'sending', 'failed')
        )`;
    const rows = await db
      .prepare(
        `SELECT s.id, s.email, s.language ${eligibleSql} ORDER BY s.id LIMIT ?`
      )
      .bind(campaignKey, limit)
      .all();
    const subscribers = rows.results || [];
    const base = workerBase(env, request);
    const postal = postalForSend(env);

    const summary = {
      ok: true,
      campaign_key: campaignKey,
      sent: 0,
      failed: 0,
      skipped: 0,
      ambiguous: 0,
      stopped: null,
      remaining: 0,
      has_more: false
    };

    for (const subscriber of subscribers) {
      const claimedAt = Date.now();
      const inserted = await db
        .prepare(
          `INSERT OR IGNORE INTO announcement_sends
            (campaign_key, subscriber_id, status, created_at, updated_at)
           VALUES (?, ?, 'sending', ?, ?)`
        )
        .bind(campaignKey, subscriber.id, claimedAt, claimedAt)
        .run();
      let claimed = Number(inserted.meta.changes) === 1;
      if (!claimed) {
        const retried = await db
          .prepare(
            `UPDATE announcement_sends
             SET status = 'sending', error_code = NULL, updated_at = ?
             WHERE campaign_key = ? AND subscriber_id = ? AND status = 'retry'`
          )
          .bind(claimedAt, campaignKey, subscriber.id)
          .run();
        claimed = Number(retried.meta.changes) === 1;
      }
      if (!claimed) {
        summary.skipped += 1;
        continue;
      }

      const unsubscribeToken = randomToken();
      const unsubscribeHash = await sha256Hex(unsubscribeToken);
      await db
        .prepare(
          "INSERT INTO unsubscribe_tokens (token_hash, subscriber_id, created_at) VALUES (?, ?, ?)"
        )
        .bind(unsubscribeHash, subscriber.id, claimedAt)
        .run();
      const unsubscribeUrl = buildUnsubscribeUrl(base, unsubscribeToken);
      const rendered = renderAnnouncement({
        requestedLang: allowLang(subscriber.language),
        campaign,
        unsubscribeUrl,
        postalAddress: postal,
        siteUrl: siteUrl(env),
        test: false
      });
      const result = await sendWithResend(
        env,
        baseMail(env, subscriber.email, rendered, {
          "List-Unsubscribe": `<${unsubscribeUrl}>`,
          "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"
        }),
        `announcement-${campaignKey.slice(0, 24)}-${subscriber.id}`
      );
      const doneAt = Date.now();
      if (result.kind === "sent") {
        await db
          .prepare(
            `UPDATE announcement_sends
             SET status = 'sent', resend_message_id = ?, error_code = NULL, sent_at = ?, updated_at = ?
             WHERE campaign_key = ? AND subscriber_id = ?`
          )
          .bind(result.id, doneAt, doneAt, campaignKey, subscriber.id)
          .run();
        await db
          .prepare(
            "INSERT OR REPLACE INTO messages (id, subscriber_id, kind, campaign_key, created_at) VALUES (?, ?, 'announcement', ?, ?)"
          )
          .bind(result.id, subscriber.id, campaignKey, doneAt)
          .run();
        summary.sent += 1;
      } else if (result.kind === "retry") {
        await db
          .prepare(
            `UPDATE announcement_sends SET status = 'retry', error_code = ?, updated_at = ?
             WHERE campaign_key = ? AND subscriber_id = ?`
          )
          .bind(result.code, doneAt, campaignKey, subscriber.id)
          .run();
        summary.stopped = result.code;
        break;
      } else if (result.kind === "failed") {
        await db
          .prepare(
            `UPDATE announcement_sends SET status = 'failed', error_code = ?, updated_at = ?
             WHERE campaign_key = ? AND subscriber_id = ?`
          )
          .bind(result.code, doneAt, campaignKey, subscriber.id)
          .run();
        summary.failed += 1;
      } else {
        // Network error, timeout, 408/409/5xx: Resend may have accepted the
        // message. Leave the row as 'sending' so a retry never sends twice.
        await db
          .prepare(
            `UPDATE announcement_sends SET error_code = ?, updated_at = ?
             WHERE campaign_key = ? AND subscriber_id = ?`
          )
          .bind(result.code, doneAt, campaignKey, subscriber.id)
          .run();
        summary.ambiguous += 1;
        summary.stopped = "ambiguous";
        break;
      }
    }

    const remaining = await db
      .prepare(`SELECT COUNT(*) AS n ${eligibleSql}`)
      .bind(campaignKey)
      .first();
    summary.remaining = Number(remaining && remaining.n ? remaining.n : 0);
    summary.has_more = summary.remaining > 0;
    logEvent("announcement_batch", {
      outcome: summary.stopped || "batch_done",
      sent: summary.sent,
      failed: summary.failed,
      skipped: summary.skipped,
      ambiguous: summary.ambiguous,
      remaining: summary.remaining
    });
    return json(summary);
  }

  if (method === "POST" && path === "/admin/subscribers/export") {
    const body = await readJson(request, 4096);
    const email = normalizeEmail(body && body.email);
    if (!email) return json({ ok: false, code: "invalid_email" }, 400);
    const subscriber = await db
      .prepare(
        `SELECT id, email, language, status, consent_at, consent_version, consent_source,
                created_at, updated_at, confirmed_at, unsubscribed_at, suppressed_at,
                suppression_reason, confirm_expires_at
         FROM subscribers WHERE email = ?`
      )
      .bind(email)
      .first();
    if (!subscriber) return json({ ok: false, code: "not_found" }, 404);
    const messages = await db
      .prepare(
        "SELECT kind, campaign_key, created_at FROM messages WHERE subscriber_id = ? ORDER BY created_at"
      )
      .bind(subscriber.id)
      .all();
    const sends = await db
      .prepare(
        `SELECT campaign_key, status, error_code, created_at, sent_at
         FROM announcement_sends WHERE subscriber_id = ? ORDER BY created_at`
      )
      .bind(subscriber.id)
      .all();
    const unsubscribeCount = await db
      .prepare("SELECT COUNT(*) AS n FROM unsubscribe_tokens WHERE subscriber_id = ?")
      .bind(subscriber.id)
      .first();
    const toIso = (value) => (value === null || value === undefined ? null : new Date(Number(value)).toISOString());
    return json({
      ok: true,
      exported_at: new Date().toISOString(),
      subscriber: {
        email: subscriber.email,
        language: subscriber.language,
        status: subscriber.status,
        created_at: toIso(subscriber.created_at),
        updated_at: toIso(subscriber.updated_at),
        consent_at: toIso(subscriber.consent_at),
        consent_version: subscriber.consent_version,
        consent_source: subscriber.consent_source,
        confirmed_at: toIso(subscriber.confirmed_at),
        unsubscribed_at: toIso(subscriber.unsubscribed_at),
        suppressed_at: toIso(subscriber.suppressed_at),
        suppression_reason: subscriber.suppression_reason,
        confirmation_expires_at: toIso(subscriber.confirm_expires_at)
      },
      messages: (messages.results || []).map((row) => ({
        kind: row.kind,
        campaign_key: row.campaign_key,
        created_at: toIso(row.created_at)
      })),
      announcement_sends: (sends.results || []).map((row) => ({
        campaign_key: row.campaign_key,
        status: row.status,
        error_code: row.error_code,
        created_at: toIso(row.created_at),
        sent_at: toIso(row.sent_at)
      })),
      unsubscribe_link_count: Number(unsubscribeCount && unsubscribeCount.n ? unsubscribeCount.n : 0)
    });
  }

  if (method === "POST" && path === "/admin/subscribers/delete") {
    const body = await readJson(request, 4096);
    const email = normalizeEmail(body && body.email);
    if (!email) return json({ ok: false, code: "invalid_email" }, 400);
    if (body.confirm !== true) return json({ ok: false, code: "confirm_required" }, 400);
    const subscriber = await db
      .prepare("SELECT id FROM subscribers WHERE email = ?")
      .bind(email)
      .first();
    if (!subscriber) return json({ ok: false, code: "not_found" }, 404);
    const id = subscriber.id;
    const removed = {};
    for (const [name, sql] of [
      ["messages", "DELETE FROM messages WHERE subscriber_id = ?"],
      ["unsubscribe_links", "DELETE FROM unsubscribe_tokens WHERE subscriber_id = ?"],
      ["announcement_sends", "DELETE FROM announcement_sends WHERE subscriber_id = ?"],
      ["subscribers", "DELETE FROM subscribers WHERE id = ?"]
    ]) {
      const result = await db.prepare(sql).bind(id).run();
      removed[name] = Number(result.meta.changes || 0);
    }
    logEvent("subscriber_delete", { outcome: "deleted" });
    return json({ ok: true, deleted: true, removed });
  }

  if (method === "POST" && path === "/admin/subscribers/status") {
    const body = await readJson(request, 4096);
    const email = normalizeEmail(body && body.email);
    const action = body && body.action;
    if (!email) return json({ ok: false, code: "invalid_email" }, 400);
    if (action !== "suppress" && action !== "clear_suppression") {
      return json({ ok: false, code: "invalid_action" }, 400);
    }
    const subscriber = await db
      .prepare("SELECT id, status, suppressed_at FROM subscribers WHERE email = ?")
      .bind(email)
      .first();
    if (!subscriber) return json({ ok: false, code: "not_found" }, 404);
    const now = Date.now();
    if (action === "suppress") {
      await db
        .prepare(
          `UPDATE subscribers
           SET suppressed_at = COALESCE(suppressed_at, ?),
               suppression_reason = COALESCE(suppression_reason, 'manual'),
               confirm_token_hash = NULL, confirm_expires_at = NULL, updated_at = ?
           WHERE id = ?`
        )
        .bind(now, now, subscriber.id)
        .run();
      logEvent("subscriber_status", { outcome: "suppressed" });
      return json({ ok: true, suppressed: true });
    }
    await db
      .prepare(
        `UPDATE subscribers SET suppressed_at = NULL, suppression_reason = NULL, updated_at = ?
         WHERE id = ?`
      )
      .bind(now, subscriber.id)
      .run();
    logEvent("subscriber_status", { outcome: "suppression_cleared" });
    return json({ ok: true, suppressed: false });
  }

  return json({ ok: false, code: "not_found" }, 404);
}

async function route(request, env) {
  const url = new URL(request.url);
  const path = url.pathname;
  const method = request.method.toUpperCase();

  if (method === "GET" && path === "/health") {
    return json({ ok: true, service: "saverbites-signup" });
  }

  if (path === "/signup") {
    if (method === "OPTIONS") {
      const origin = request.headers.get("Origin") || "";
      return new Response(null, { status: 204, headers: { "Cache-Control": "no-store", ...corsFor(env, origin) } });
    }
    if (method === "POST") return handleSignup(request, env);
    return json({ ok: false, code: "method_not_allowed" }, 405);
  }

  if (method === "GET" && path === "/confirm") {
    return html(confirmPage(url.searchParams.get("lang") || "en"));
  }
  if (method === "POST" && path === "/confirm") {
    return handleConfirm(request, env);
  }

  if (path === "/unsubscribe") {
    if (method === "GET") {
      const token = url.searchParams.get("t") || "";
      const row = env.DB ? await lookupUnsubscribe(env, token) : null;
      if (!row) {
        return html(unsubscribePage(allowLang(url.searchParams.get("lang") || "en"), "invalid"));
      }
      return html(
        unsubscribePage(row.language, row.status === "unsubscribed" ? "unsubscribed" : "valid")
      );
    }
    if (method === "POST") return handleUnsubscribe(request, env, url);
    return json({ ok: false, code: "method_not_allowed" }, 405);
  }

  if (method === "POST" && path === "/webhooks/resend") {
    return handleResendWebhook(request, env);
  }

  if (method === "GET" && path === "/static/action.js") {
    return new Response(ACTION_JS, {
      headers: {
        "Content-Type": "text/javascript; charset=utf-8",
        "Cache-Control": "public, max-age=3600",
        "X-Content-Type-Options": "nosniff"
      }
    });
  }

  if (path.startsWith("/admin/")) {
    if (!(await adminAuthorized(request, env))) {
      // 404 avoids confirming that the admin area exists to a browser or probe.
      return json({ ok: false, code: "not_found" }, 404);
    }
    if (!env.DB) return json({ ok: false, code: "server_error" }, 503);
    return handleAdmin(request, env, url);
  }

  return json({ ok: false, code: "not_found" }, 404);
}

export default {
  async fetch(request, env) {
    try {
      return await route(request, env);
    } catch (error) {
      logEvent("request_failed", { error: error && error.name ? error.name : "Error" });
      return json({ ok: false, code: "server_error" }, 500);
    }
  }
};
