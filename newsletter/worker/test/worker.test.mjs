// Local tests for the signup Worker. They use an in-memory SQLite database
// behind a small D1-shaped adapter, a fake Resend API and a fake Turnstile
// endpoint. No network call leaves the machine and no real email is sent.

import test from "node:test";
import assert from "node:assert/strict";
import { DatabaseSync } from "node:sqlite";
import { createHmac } from "node:crypto";
import { readFileSync, readdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import worker from "../src/index.js";

const HERE = dirname(fileURLToPath(import.meta.url));
const MIGRATIONS = join(HERE, "..", "migrations");
const SCHEMA = readdirSync(MIGRATIONS)
  .filter((name) => name.endsWith(".sql"))
  .sort()
  .map((name) => readFileSync(join(MIGRATIONS, name), "utf8"))
  .join("\n");

const ADMIN_TOKEN = "admin_test_token_0123456789abcdefghijklmnopqrstuvwxyz";
const WEBHOOK_SECRET = "whsec_" + Buffer.from("test-webhook-signing-key-0123456789").toString("base64");
const POSTAL = "SaverBites, 123 Test Street, Austin, TX 78701, USA";
const BASE = "https://saverbites-signup.test";

function makeD1(sqlite) {
  return {
    prepare(sql) {
      let args = [];
      const statement = {
        bind(...values) {
          args = values;
          return statement;
        },
        async first() {
          const row = sqlite.prepare(sql).get(...args);
          return row ? { ...row } : null;
        },
        async all() {
          return {
            results: sqlite.prepare(sql).all(...args).map((row) => ({ ...row })),
            success: true,
            meta: {}
          };
        },
        async run() {
          const result = sqlite.prepare(sql).run(...args);
          return {
            success: true,
            meta: {
              changes: Number(result.changes),
              last_row_id: Number(result.lastInsertRowid)
            }
          };
        }
      };
      return statement;
    }
  };
}

function makeHarness(overrides = {}) {
  const sqlite = new DatabaseSync(":memory:");
  sqlite.exec("PRAGMA foreign_keys = ON;");
  sqlite.exec(SCHEMA);

  const state = {
    sends: [],
    calls: [],
    turnstileCalls: [],
    logs: [],
    turnstileSuccess: true,
    resendHandler: null,
    ipCounter: 0
  };
  const env = {
    DB: makeD1(sqlite),
    RESEND_API_KEY: "re_test_secret_key_0123456789",
    RESEND_WEBHOOK_SECRET: WEBHOOK_SECRET,
    TURNSTILE_SECRET_KEY: "turnstile_test_secret",
    ADMIN_TOKEN,
    IP_HASH_SECRET: "ip_hash_test_secret_0123456789abcdef",
    POSTAL_ADDRESS: POSTAL,
    SITE_URL: "https://saverbites.xyz",
    FROM_EMAIL: "info@saverbites.xyz",
    FROM_NAME: "SaverBites",
    REPLY_TO: "info@saverbites.xyz",
    ALLOWED_ORIGINS: "https://saverbites.xyz",
    ...overrides
  };

  const originalFetch = globalThis.fetch;
  const originalLog = console.log;
  const originalWarn = console.warn;
  const originalError = console.error;
  const originalInfo = console.info;
  const capture = (...args) => {
    state.logs.push(args.map((arg) => (typeof arg === "string" ? arg : JSON.stringify(arg))).join(" "));
  };
  console.log = capture;
  console.warn = capture;
  console.error = capture;
  console.info = capture;

  globalThis.fetch = async (input, init = {}) => {
    const url = typeof input === "string" ? input : input.url;
    if (url.startsWith("https://api.resend.com/emails")) {
      const payload = JSON.parse(init.body);
      state.calls.push({ url, headers: init.headers, payload });
      if (state.resendHandler) {
        const custom = state.resendHandler(payload, init.headers, state.calls.length);
        if (custom) return custom;
      }
      const id = `email_test_${String(state.calls.length).padStart(4, "0")}`;
      state.sends.push({ id, idempotencyKey: init.headers["Idempotency-Key"], ...payload });
      return new Response(JSON.stringify({ id }), {
        status: 200,
        headers: { "Content-Type": "application/json" }
      });
    }
    if (url.startsWith("https://challenges.cloudflare.com/turnstile/v0/siteverify")) {
      state.turnstileCalls.push(String(init.body || ""));
      return new Response(
        JSON.stringify({ success: state.turnstileSuccess, action: "signup" }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      );
    }
    throw new Error(`Unexpected outbound request in test: ${url}`);
  };

  const harness = {
    env,
    sqlite,
    state,
    nextIp() {
      state.ipCounter += 1;
      return `198.51.100.${state.ipCounter}`;
    },
    restore() {
      globalThis.fetch = originalFetch;
      console.log = originalLog;
      console.warn = originalWarn;
      console.error = originalError;
      console.info = originalInfo;
    },
    resetRates() {
      sqlite.exec("DELETE FROM rate_events");
    }
  };
  return harness;
}

async function call(harness, path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const init = { method: options.method || "GET", headers };
  if (options.body !== undefined) {
    headers["Content-Type"] = headers["Content-Type"] || "application/json";
    init.body = JSON.stringify(options.body);
  } else if (options.rawBody !== undefined) {
    init.body = options.rawBody;
  }
  const request = new Request(`${BASE}${path}`, init);
  return worker.fetch(request, harness.env, {});
}

async function signup(harness, email, options = {}) {
  const response = await call(harness, "/signup", {
    method: "POST",
    headers: {
      Origin: options.origin === undefined ? "https://saverbites.xyz" : options.origin,
      "CF-Connecting-IP": options.ip || harness.nextIp()
    },
    body: {
      email,
      lang: options.lang || "en",
      website: options.website || "",
      turnstileToken: options.turnstileToken === undefined ? "test-token" : options.turnstileToken,
      source: options.source || "/index.html"
    }
  });
  const text = await response.text();
  return { response, text, data: JSON.parse(text) };
}

async function admin(harness, path, options = {}) {
  const token = options.token === undefined ? harness.env.ADMIN_TOKEN : options.token;
  const headers = { ...(options.headers || {}) };
  if (token !== null) headers.Authorization = `Bearer ${token}`;
  return call(harness, path, { method: options.method || "POST", headers, body: options.body });
}

function tokenFromConfirmation(message) {
  const match = String(message.text).match(/\/confirm\?lang=[a-z]{2}#t=([A-Za-z0-9_-]{43})/);
  assert.ok(match, "confirmation email must contain a token link");
  return match[1];
}

function tokenFromUnsubscribe(message) {
  const header = message.headers && message.headers["List-Unsubscribe"];
  const match = String(header || "").match(/\?t=([A-Za-z0-9_-]{43})>/);
  assert.ok(match, "notification must contain a one-click unsubscribe URL");
  return match[1];
}

async function confirmToken(harness, token) {
  const response = await call(harness, "/confirm", { method: "POST", body: { token } });
  return { response, data: await response.json() };
}

function campaignFor(slug = "chicken-noodle-soup", withLocales = true) {
  const english = [
    {
      slug,
      title: slug === "chicken-noodle-soup" ? "Chicken Noodle Soup" : "Lentil Cottage Pie",
      description: "A cheap, filling recipe with a full cost breakdown.",
      url: `https://saverbites.xyz/${slug}.html`
    }
  ];
  const locales = { en: english };
  if (withLocales) {
    locales.es = [
      {
        slug,
        title: "Sopa de fideos con pollo",
        description: "Una receta económica y abundante con desglose completo de costos.",
        url: `https://saverbites.xyz/es/${slug}.html`
      }
    ];
    locales.ar = [
      {
        slug,
        title: "شوربة الدجاج بالمعكرونة",
        description: "وصفة اقتصادية ومشبعة مع تفصيل كامل للتكلفة.",
        url: `https://saverbites.xyz/ar/${slug}.html`
      }
    ];
  }
  return { locales };
}

async function makeConfirmed(harness, email, options = {}) {
  const before = harness.state.sends.length;
  const result = await signup(harness, email, options);
  assert.equal(result.response.status, 202);
  const message = harness.state.sends[before];
  assert.ok(message, "signup should send a confirmation message");
  const token = tokenFromConfirmation(message);
  const confirmed = await confirmToken(harness, token);
  assert.deepEqual(confirmed.data, { ok: true, code: "confirmed" });
  return token;
}

function slixSign(secret, payload, options = {}) {
  const raw = typeof payload === "string" ? payload : JSON.stringify(payload);
  const id = options.id || "msg_test_1";
  const timestamp = options.timestamp === undefined ? Math.floor(Date.now() / 1000) : options.timestamp;
  const key = Buffer.from(secret.replace(/^whsec_/, ""), "base64");
  const signature = createHmac("sha256", key)
    .update(`${id}.${timestamp}.${raw}`)
    .digest("base64");
  return {
    raw,
    headers: {
      "Content-Type": "application/json",
      "svix-id": id,
      "svix-timestamp": String(timestamp),
      "svix-signature": `v1,${signature}`
    }
  };
}

async function webhook(harness, event, options = {}) {
  const signed = slixSign(options.secret || harness.env.RESEND_WEBHOOK_SECRET, event, options);
  return call(harness, "/webhooks/resend", { method: "POST", headers: signed.headers, rawBody: signed.raw });
}

function row(harness, email) {
  return harness.sqlite.prepare("SELECT * FROM subscribers WHERE email = ?").get(email) || null;
}

test("new signup is pending, sends one localized confirmation, and every state gets the same reply", async (t) => {
  const h = makeHarness();
  t.after(() => h.restore());

  const first = await signup(h, "  Reader@Example.NET ", { lang: "es", ip: "203.0.113.10", source: "/es/index.html" });
  assert.equal(first.response.status, 202);
  assert.deepEqual(first.data, { ok: true, message: "check_inbox" });
  assert.equal(first.response.headers.get("access-control-allow-origin"), "https://saverbites.xyz");

  const subscriber = row(h, "reader@example.net");
  assert.equal(subscriber.status, "pending");
  assert.equal(subscriber.language, "es");
  assert.equal(subscriber.consent_source, "/es/index.html");
  assert.match(subscriber.confirm_token_hash, /^[a-f0-9]{64}$/);
  assert.match(subscriber.confirm_token_hash, /^[a-f0-9]{64}$/);
  assert.equal(h.state.sends.length, 1);

  const confirmation = h.state.sends[0];
  assert.deepEqual(confirmation.to, ["reader@example.net"]);
  assert.equal(confirmation.from, "SaverBites <info@saverbites.xyz>");
  assert.equal(confirmation.reply_to, "info@saverbites.xyz");
  assert.equal(confirmation.subject, "Confirma tus alertas de recetas de SaverBites");
  assert.match(confirmation.html, /<html lang="es" dir="ltr">/);
  assert.match(confirmation.html, new RegExp(POSTAL));
  assert.equal(confirmation.headers, undefined, "confirmation email is not a bulk notification");

  const firstToken = tokenFromConfirmation(confirmation);
  assert.notEqual(firstToken, subscriber.confirm_token_hash, "raw token must not be stored");
  assert.equal(h.state.logs.some((line) => line.includes("reader@example.net")), false);

  // A pending duplicate gets the same reply and a fresh token. The old link dies.
  const duplicate = await signup(h, "reader@example.net", { lang: "es", ip: "203.0.113.11" });
  assert.equal(duplicate.response.status, 202);
  assert.equal(duplicate.text, first.text);
  assert.equal(h.state.sends.length, 2);
  const secondToken = tokenFromConfirmation(h.state.sends[1]);
  assert.notEqual(firstToken, secondToken);
  assert.deepEqual((await confirmToken(h, firstToken)).data, { ok: false, code: "invalid" });

  const confirmed = await confirmToken(h, secondToken);
  assert.equal(confirmed.response.status, 200);
  assert.deepEqual(confirmed.data, { ok: true, code: "confirmed" });
  assert.equal(row(h, "reader@example.net").status, "confirmed");
  assert.equal(row(h, "reader@example.net").confirm_token_hash, null);

  // Reusing the link after confirmation fails.
  assert.deepEqual((await confirmToken(h, secondToken)).data, { ok: false, code: "invalid" });

  // A confirmed address gets the same reply and no additional email.
  const confirmedAgain = await signup(h, "reader@example.net", { lang: "es", ip: "203.0.113.12" });
  assert.equal(confirmedAgain.response.status, 202);
  assert.equal(confirmedAgain.text, first.text);
  assert.equal(h.state.sends.length, 2);

  // An unsubscribed address can start again with fresh consent.
  h.sqlite.prepare("UPDATE subscribers SET status = 'unsubscribed', unsubscribed_at = ?, confirm_token_hash = NULL, confirm_expires_at = NULL WHERE email = ?")
    .run(Date.now(), "reader@example.net");
  const again = await signup(h, "reader@example.net", { lang: "es", ip: "203.0.113.13" });
  assert.equal(again.text, first.text);
  assert.equal(row(h, "reader@example.net").status, "pending");
  assert.equal(row(h, "reader@example.net").unsubscribed_at, null);
  assert.equal(h.state.sends.length, 3);

  // A suppressed address gets the same reply and no email.
  h.sqlite.prepare("UPDATE subscribers SET suppressed_at = ?, suppression_reason = 'complaint' WHERE email = ?")
    .run(Date.now(), "reader@example.net");
  const suppressed = await signup(h, "reader@example.net", { lang: "es", ip: "203.0.113.14" });
  assert.equal(suppressed.text, first.text);
  assert.equal(h.state.sends.length, 3);
  assert.equal(row(h, "reader@example.net").suppressed_at !== null, true);
});

test("expired, reused and tampered confirmation links never confirm an address", async (t) => {
  const h = makeHarness();
  t.after(() => h.restore());

  await signup(h, "expired@example.net", { ip: "203.0.113.20" });
  const token = tokenFromConfirmation(h.state.sends[0]);
  h.sqlite.prepare("UPDATE subscribers SET confirm_expires_at = ? WHERE email = ?")
    .run(Date.now() - 1000, "expired@example.net");

  const expired = await confirmToken(h, token);
  assert.equal(expired.response.status, 200);
  assert.deepEqual(expired.data, { ok: false, code: "expired" });
  assert.equal(row(h, "expired@example.net").status, "pending");
  assert.equal(row(h, "expired@example.net").confirm_token_hash, null);
  assert.deepEqual((await confirmToken(h, token)).data, { ok: false, code: "invalid" });

  await signup(h, "fresh@example.net", { ip: "203.0.113.21" });
  const fresh = tokenFromConfirmation(h.state.sends[1]);
  const tampered = fresh.slice(0, -1) + (fresh.endsWith("A") ? "B" : "A");
  assert.deepEqual((await confirmToken(h, tampered)).data, { ok: false, code: "invalid" });
  assert.equal(row(h, "fresh@example.net").status, "pending");
  assert.deepEqual((await confirmToken(h, "not-a-token")).data, { ok: false, code: "invalid" });
  assert.deepEqual((await confirmToken(h, fresh)).data, { ok: true, code: "confirmed" });
});

test("server validation, honeypot, Turnstile and allowed origins are enforced", async (t) => {
  const h = makeHarness();
  t.after(() => h.restore());

  for (const bad of ["", "plain", "a@b", "a@b.c", "a..b@example.com", "a@example..com", "a@-example.com", "a@example.com ", "a b@example.com", `${"a".repeat(65)}@example.com`]) {
    const result = await signup(h, bad, { ip: "203.0.113.30" });
    if (bad === "a@example.com ") {
      // Outer spaces are trimmed by design, so this one is valid.
      assert.equal(result.response.status, 202);
      continue;
    }
    assert.equal(result.response.status, 400, `should reject ${JSON.stringify(bad)}`);
    assert.equal(result.data.code, "invalid_email");
  }
  const countBefore = h.sqlite.prepare("SELECT COUNT(*) AS n FROM subscribers").get().n;
  assert.equal(countBefore, 1);

  const before = h.state.sends.length;
  const honeypot = await signup(h, "bot@example.net", { website: "https://spam.example", ip: "203.0.113.31" });
  assert.equal(honeypot.response.status, 202);
  assert.deepEqual(honeypot.data, { ok: true, message: "check_inbox" });
  assert.equal(row(h, "bot@example.net"), null);
  assert.equal(h.state.sends.length, before);

  h.state.turnstileSuccess = false;
  const captcha = await signup(h, "human@example.net", { ip: "203.0.113.32" });
  assert.equal(captcha.response.status, 400);
  assert.equal(captcha.data.code, "captcha_failed");
  assert.equal(row(h, "human@example.net"), null);
  assert.equal(h.state.sends.length, before);

  h.state.turnstileSuccess = true;
  const noToken = await signup(h, "human@example.net", { ip: "203.0.113.33", turnstileToken: "" });
  assert.equal(noToken.response.status, 400);
  assert.equal(noToken.data.code, "captcha_failed");

  const foreign = await signup(h, "human@example.net", { origin: "https://evil.example", ip: "203.0.113.34" });
  assert.equal(foreign.response.status, 403);
  assert.equal(foreign.data.code, "origin_not_allowed");
  assert.equal(foreign.response.headers.get("access-control-allow-origin"), null);
  assert.equal(h.state.turnstileCalls.length, 2, "only the valid and the rejected-CAPTCHA requests reach the CAPTCHA service");

  const preflight = await call(h, "/signup", {
    method: "OPTIONS",
    headers: { Origin: "https://saverbites.xyz" }
  });
  assert.equal(preflight.status, 204);
  assert.equal(preflight.headers.get("access-control-allow-origin"), "https://saverbites.xyz");
  const badPreflight = await call(h, "/signup", {
    method: "OPTIONS",
    headers: { Origin: "https://evil.example" }
  });
  assert.equal(badPreflight.headers.get("access-control-allow-origin"), null);
});

test("IP and address rate limits cap signups and confirmation resends", async (t) => {
  const h = makeHarness({
    RATE_IP_HOURLY: "2",
    RATE_IP_DAILY: "3",
    RATE_EMAIL_HOURLY: "1",
    RATE_EMAIL_DAILY: "2"
  });
  t.after(() => h.restore());

  const one = await signup(h, "limit@example.net", { ip: "203.0.113.40" });
  assert.equal(one.response.status, 202);
  assert.equal(h.state.sends.length, 1);

  // Same IP, same pending address: success reply, but the address hourly cap blocks a second mail.
  const two = await signup(h, "limit@example.net", { ip: "203.0.113.40" });
  assert.equal(two.response.status, 202);
  assert.equal(two.text, one.text);
  assert.equal(h.state.sends.length, 1);

  // Third request from the same IP hits the IP hourly cap, even with a new address.
  const three = await signup(h, "other@example.net", { ip: "203.0.113.40" });
  assert.equal(three.response.status, 429);
  assert.equal(three.data.code, "rate_limited");
  assert.equal(row(h, "other@example.net"), null);
  assert.equal(three.response.headers.get("retry-after"), "3600");

  // Other IPs still get the generic success, but the address hourly cap holds.
  const four = await signup(h, "limit@example.net", { ip: "203.0.113.41" });
  assert.equal(four.response.status, 202);
  assert.equal(h.state.sends.length, 1);

  // Move all email-bucket events two hours back: the hourly window clears, the daily window does not.
  h.sqlite.prepare("UPDATE rate_events SET created_at = ? WHERE bucket_key LIKE 'email:%'")
    .run(Date.now() - 2 * 60 * 60 * 1000);
  const five = await signup(h, "limit@example.net", { ip: "203.0.113.42" });
  assert.equal(five.response.status, 202);
  assert.equal(h.state.sends.length, 2, "second daily confirmation is allowed after the hourly window clears");

  h.sqlite.prepare("UPDATE rate_events SET created_at = ? WHERE bucket_key LIKE 'email:%'")
    .run(Date.now() - 2 * 60 * 60 * 1000);
  const six = await signup(h, "limit@example.net", { ip: "203.0.113.43" });
  assert.equal(six.response.status, 202);
  assert.equal(h.state.sends.length, 2, "daily address cap blocks the third mail");
});

test("confirmation language follows the signup, Arabic is RTL, and unknown languages fall back to English", async (t) => {
  const h = makeHarness();
  t.after(() => h.restore());

  await signup(h, "ar@example.net", { lang: "ar", ip: "203.0.113.50" });
  await signup(h, "ja@example.net", { lang: "ja", ip: "203.0.113.51" });
  await signup(h, "unknown@example.net", { lang: "xx", ip: "203.0.113.52" });

  const [arabic, japanese, unknown] = h.state.sends;
  assert.match(arabic.html, /<html lang="ar" dir="rtl">/);
  assert.equal(arabic.subject, "أكّد تنبيهات وصفات SaverBites");
  assert.match(arabic.html, /\/confirm\?lang=ar#t=/);
  assert.match(japanese.html, /<html lang="ja" dir="ltr">/);
  assert.equal(japanese.subject, "SaverBitesのレシピ通知を確認してください");
  assert.match(japanese.html, /\/confirm\?lang=ja#t=/);
  assert.equal(unknown.subject, "Confirm your SaverBites recipe alerts");
  assert.match(unknown.html, /<html lang="en" dir="ltr">/);
  assert.equal(row(h, "unknown@example.net").language, "en");
});

test("announcements use only confirmed active subscribers, language fallback, recipe links and unsubscribe headers", async (t) => {
  const h = makeHarness();
  t.after(() => h.restore());

  await makeConfirmed(h, "en@example.net", { lang: "en" });
  await makeConfirmed(h, "es@example.net", { lang: "es" });
  await makeConfirmed(h, "ar@example.net", { lang: "ar" });
  await makeConfirmed(h, "ja@example.net", { lang: "ja" });
  await signup(h, "pending@example.net", { lang: "en" });
  await makeConfirmed(h, "gone@example.net", { lang: "en" });
  h.sqlite.prepare("UPDATE subscribers SET status = 'unsubscribed', unsubscribed_at = ? WHERE email = ?")
    .run(Date.now(), "gone@example.net");
  await makeConfirmed(h, "blocked@example.net", { lang: "en" });
  h.sqlite.prepare("UPDATE subscribers SET suppressed_at = ?, suppression_reason = 'bounce' WHERE email = ?")
    .run(Date.now(), "blocked@example.net");

  const sendsBefore = h.state.sends.length;
  const campaign = campaignFor("chicken-noodle-soup");
  const first = await admin(h, "/admin/announcements/send", { body: { campaign, limit: 20 } });
  const firstData = await first.json();
  assert.equal(first.status, 200);
  assert.equal(firstData.sent, 4);
  assert.equal(firstData.failed, 0);
  assert.equal(firstData.ambiguous, 0);
  assert.equal(firstData.has_more, false);
  assert.equal(firstData.remaining, 0);

  const announcements = h.state.sends.slice(sendsBefore);
  assert.equal(announcements.length, 4);
  const byTo = Object.fromEntries(announcements.map((message) => [message.to[0], message]));
  assert.deepEqual(Object.keys(byTo).sort(), ["ar@example.net", "en@example.net", "es@example.net", "ja@example.net"]);

  for (const message of announcements) {
    assert.equal(message.from, "SaverBites <info@saverbites.xyz>");
    assert.equal(message.reply_to, "info@saverbites.xyz");
    assert.match(message.headers["List-Unsubscribe"], /^<https:\/\/saverbites-signup\.test\/unsubscribe\?t=[A-Za-z0-9_-]{43}>$/);
    assert.equal(message.headers["List-Unsubscribe-Post"], "List-Unsubscribe=One-Click");
    assert.match(message.html, /123 Test Street, Austin, TX 78701, USA/);
    assert.match(message.text, /123 Test Street, Austin, TX 78701, USA/);
    assert.match(message.html, /\/unsubscribe\?t=/);
    assert.equal(message.text.includes(`/unsubscribe?t=`), true, "plain-text body includes the unsubscribe link");
    assert.equal(message.text.includes(`https://saverbites-signup.test/unsubscribe?t=`), true);
    assert.match(message.html, /https:\/\/saverbites\.xyz\/(?:[a-z]{2}\/)?privacy\.html/);
  }

  assert.equal(byTo["en@example.net"].subject, "New recipes on SaverBites");
  assert.match(byTo["en@example.net"].html, /https:\/\/saverbites\.xyz\/chicken-noodle-soup\.html/);
  assert.match(byTo["es@example.net"].html, /<html lang="es" dir="ltr">/);
  assert.match(byTo["es@example.net"].html, /Sopa de fideos con pollo/);
  assert.match(byTo["es@example.net"].html, /https:\/\/saverbites\.xyz\/es\/chicken-noodle-soup\.html/);
  assert.equal(byTo["es@example.net"].subject, "Nuevas recetas en SaverBites");
  assert.match(byTo["ar@example.net"].html, /<html lang="ar" dir="rtl">/);
  assert.match(byTo["ar@example.net"].html, /https:\/\/saverbites\.xyz\/ar\/chicken-noodle-soup\.html/);
  assert.equal(byTo["ar@example.net"].subject, "وصفات جديدة على SaverBites");

  // No Japanese campaign translation exists, so this subscriber gets the whole email in English, including its link.
  assert.equal(byTo["ja@example.net"].subject, "New recipes on SaverBites");
  assert.match(byTo["ja@example.net"].html, /<html lang="en" dir="ltr">/);
  assert.match(byTo["ja@example.net"].html, /Chicken Noodle Soup/);
  assert.match(byTo["ja@example.net"].html, /https:\/\/saverbites\.xyz\/chicken-noodle-soup\.html/);
  assert.doesNotMatch(byTo["ja@example.net"].html, /https:\/\/saverbites\.xyz\/ja\/chicken-noodle-soup\.html/);

  // The same recipe set is the same announcement, even if the locale keys are reordered.
  const reordered = { locales: { ar: campaign.locales.ar, es: campaign.locales.es, en: campaign.locales.en } };
  const repeat = await admin(h, "/admin/announcements/send", { body: { campaign: reordered, limit: 20 } });
  const repeatData = await repeat.json();
  assert.equal(repeatData.campaign_key, firstData.campaign_key);
  assert.equal(repeatData.sent, 0);
  assert.equal(h.state.sends.length, sendsBefore + 4);
});

test("preview and test-send never mark an announcement as sent", async (t) => {
  const h = makeHarness();
  t.after(() => h.restore());
  await makeConfirmed(h, "reader@example.net", { lang: "en" });

  const callsBeforePreview = h.state.calls.length;
  const campaign = campaignFor("lentil-cottage-pie");
  const preview = await admin(h, "/admin/preview", { body: { campaign } });
  const previewData = await preview.json();
  assert.equal(preview.status, 200);
  assert.equal(previewData.previews.length, 10);
  const byLang = Object.fromEntries(previewData.previews.map((item) => [item.requestedLang, item]));
  assert.equal(byLang.es.emailLang, "es");
  assert.equal(byLang.ja.emailLang, "en");
  assert.match(byLang.ar.html, /<html lang="ar" dir="rtl">/);
  assert.match(byLang.en.html, /preview-token-not-valid/);
  assert.equal(h.state.calls.length, callsBeforePreview, "preview sends nothing");
  assert.equal(h.sqlite.prepare("SELECT COUNT(*) AS n FROM announcement_sends").get().n, 0);

  const testSend = await admin(h, "/admin/test", { body: { campaign, test_email: "Owner@Example.NET" } });
  const testData = await testSend.json();
  assert.equal(testSend.status, 200);
  assert.deepEqual(testData, { ok: true, sent: true });
  assert.equal(h.state.sends.length, 2, "one confirmation and one test message only");
  const sent = h.state.sends.at(-1);
  assert.deepEqual(sent.to, ["owner@example.net"]);
  assert.match(sent.subject, /^\[TEST\] /);
  assert.match(sent.html, /This is a test email/);
  assert.equal(h.sqlite.prepare("SELECT COUNT(*) AS n FROM announcement_sends").get().n, 0);
  assert.equal(h.sqlite.prepare("SELECT COUNT(*) AS n FROM messages WHERE kind = 'test'").get().n, 0);
});

test("unsubscribe GET changes nothing, one-click POST stops email, and a later signup must confirm again", async (t) => {
  const h = makeHarness();
  t.after(() => h.restore());
  await makeConfirmed(h, "reader@example.net", { lang: "es" });

  const campaign = campaignFor("chicken-noodle-soup");
  const first = await (await admin(h, "/admin/announcements/send", { body: { campaign, limit: 20 } })).json();
  assert.equal(first.sent, 1);
  const message = h.state.sends.at(-1);
  const token = tokenFromUnsubscribe(message);

  const page = await call(h, `/unsubscribe?t=${token}`);
  const pageHtml = await page.text();
  assert.equal(page.status, 200);
  assert.match(pageHtml, /data-page="unsubscribe"/);
  assert.match(pageHtml, /id="sb-action-btn"/);
  assert.match(pageHtml, /<html lang="es" dir="ltr">/);
  assert.match(page.headers.get("content-security-policy"), /script-src 'self'/);
  assert.equal(page.headers.get("referrer-policy"), "no-referrer");
  assert.equal(row(h, "reader@example.net").status, "confirmed", "opening the page must not unsubscribe");

  const oneClick = await call(h, `/unsubscribe?t=${token}`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    rawBody: "List-Unsubscribe=One-Click"
  });
  assert.equal(oneClick.status, 200);
  assert.equal(await oneClick.text(), "");
  assert.equal(row(h, "reader@example.net").status, "unsubscribed");
  assert.ok(row(h, "reader@example.net").unsubscribed_at);

  const alreadyPage = await (await call(h, `/unsubscribe?t=${token}`)).text();
  assert.doesNotMatch(alreadyPage, /id="sb-action-btn"/);
  assert.match(alreadyPage, /ya está dada de baja/);

  const secondClick = await call(h, `/unsubscribe?t=${token}`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    rawBody: "List-Unsubscribe=One-Click"
  });
  assert.equal(secondClick.status, 200);
  const jsonAgain = await call(h, "/unsubscribe", { method: "POST", body: { token } });
  assert.deepEqual(await jsonAgain.json(), { ok: true, already: true });

  const invalid = await call(h, "/unsubscribe?t=not-a-token", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    rawBody: "List-Unsubscribe=One-Click"
  });
  assert.equal(invalid.status, 200);
  assert.equal(await invalid.text(), "");
  const invalidPage = await (await call(h, "/unsubscribe?t=not-a-token&lang=ar")).text();
  assert.match(invalidPage, /<html lang="ar" dir="rtl">/);

  // A different announcement reaches no one now that the only subscriber left.
  const nextCampaign = campaignFor("lentil-cottage-pie");
  const next = await (await admin(h, "/admin/announcements/send", { body: { campaign: nextCampaign, limit: 20 } })).json();
  assert.equal(next.sent, 0);

  // Signing up again starts fresh consent; the old unsubscription is not silently undone.
  const before = h.state.sends.length;
  const again = await signup(h, "reader@example.net", { lang: "es" });
  assert.equal(again.response.status, 202);
  assert.equal(row(h, "reader@example.net").status, "pending");
  assert.equal(h.state.sends.length, before + 1);
  const fresh = tokenFromConfirmation(h.state.sends.at(-1));
  assert.deepEqual((await confirmToken(h, fresh)).data, { ok: true, code: "confirmed" });
});

test("bounce and complaint webhooks require a valid signature and stop all future email", async (t) => {
  const h = makeHarness();
  t.after(() => h.restore());
  await makeConfirmed(h, "bounce@example.net", { lang: "en" });
  await makeConfirmed(h, "complaint@example.net", { lang: "en" });

  const campaign = campaignFor("chicken-noodle-soup");
  const first = await (await admin(h, "/admin/announcements/send", { body: { campaign, limit: 20 } })).json();
  assert.equal(first.sent, 2);
  const announcements = h.state.sends.slice(-2);
  const bounceMessage = announcements.find((message) => message.to[0] === "bounce@example.net");
  const complaintMessage = announcements.find((message) => message.to[0] === "complaint@example.net");

  const bounceEvent = {
    type: "email.bounced",
    data: { email_id: bounceMessage.id, to: ["bounce@example.net"], bounce: { type: "Permanent" } }
  };
  const badSignature = await webhook(h, bounceEvent, { secret: "whsec_" + Buffer.from("wrong-key-wrong-key-wrong-key").toString("base64") });
  assert.equal(badSignature.status, 400);
  assert.equal(row(h, "bounce@example.net").suppressed_at, null);

  const goodBounce = await webhook(h, bounceEvent);
  assert.equal(goodBounce.status, 200);
  assert.equal(row(h, "bounce@example.net").suppression_reason, "bounce");
  assert.ok(row(h, "bounce@example.net").suppressed_at);
  assert.equal(row(h, "bounce@example.net").status, "confirmed");

  const stale = await webhook(h, bounceEvent, { timestamp: Math.floor(Date.now() / 1000) - 3600 });
  assert.equal(stale.status, 400, "old webhook signatures are rejected");

  const complaintEvent = {
    type: "email.complained",
    data: { email_id: complaintMessage.id, to: ["complaint@example.net"] }
  };
  const goodComplaint = await webhook(h, complaintEvent);
  assert.equal(goodComplaint.status, 200);
  assert.equal(row(h, "complaint@example.net").suppression_reason, "complaint");
  assert.ok(row(h, "complaint@example.net").suppressed_at);

  // Delivery events are acknowledged and ignored.
  const ignored = await webhook(h, { type: "email.delivered", data: { email_id: bounceMessage.id } });
  assert.equal(ignored.status, 200);

  // A blocked address gets the generic signup reply and no confirmation email.
  const before = h.state.sends.length;
  const retry = await signup(h, "bounce@example.net", { lang: "en" });
  assert.equal(retry.response.status, 202);
  assert.deepEqual(retry.data, { ok: true, message: "check_inbox" });
  assert.equal(h.state.sends.length, before);
  assert.ok(row(h, "bounce@example.net").suppressed_at);

  // A new announcement reaches neither blocked address.
  const nextCampaign = campaignFor("lentil-cottage-pie");
  const blocked = await (await admin(h, "/admin/announcements/send", { body: { campaign: nextCampaign, limit: 20 } })).json();
  assert.equal(blocked.sent, 0);

  // Clearing suppression is an explicit admin action. The bounced address stays confirmed,
  // while the complaint stays blocked until it is cleared separately.
  const clear = await admin(h, "/admin/subscribers/status", { body: { email: "bounce@example.net", action: "clear_suppression" } });
  assert.equal(clear.status, 200);
  assert.equal(row(h, "bounce@example.net").suppressed_at, null);
  const afterClear = await (await admin(h, "/admin/announcements/send", { body: { campaign: nextCampaign, limit: 20 } })).json();
  assert.equal(afterClear.sent, 1);
  assert.equal(h.state.sends.at(-1).to[0], "bounce@example.net");
  assert.ok(row(h, "complaint@example.net").suppressed_at);
});

test("Resend quota stops, permanent failures are not retried, and uncertain sends never duplicate", async (t) => {
  const h = makeHarness();
  t.after(() => h.restore());
  for (const email of ["a@example.net", "b@example.net", "c@example.net", "d@example.net"]) {
    await makeConfirmed(h, email, { lang: "en" });
  }
  const before = h.state.sends.length;
  const campaign = campaignFor("chicken-noodle-soup");
  let quotaOnce = true;
  h.state.resendHandler = () => {
    if (quotaOnce) {
      quotaOnce = false;
      return new Response(JSON.stringify({ message: "quota" }), { status: 429 });
    }
    return null;
  };

  const first = await (await admin(h, "/admin/announcements/send", { body: { campaign, limit: 2 } })).json();
  assert.equal(first.sent, 0);
  assert.equal(first.stopped, "quota");
  assert.equal(first.has_more, true);
  assert.equal(first.remaining, 4);
  assert.equal(h.sqlite.prepare("SELECT status FROM announcement_sends WHERE campaign_key = ? ORDER BY subscriber_id LIMIT 1").get(first.campaign_key).status, "retry");

  const second = await (await admin(h, "/admin/announcements/send", { body: { campaign, limit: 2 } })).json();
  assert.equal(second.sent, 2);
  assert.equal(second.stopped, null);
  assert.equal(second.has_more, true);
  const third = await (await admin(h, "/admin/announcements/send", { body: { campaign, limit: 2 } })).json();
  assert.equal(third.sent, 2);
  assert.equal(third.has_more, false);
  const fourth = await (await admin(h, "/admin/announcements/send", { body: { campaign, limit: 2 } })).json();
  assert.equal(fourth.sent, 0);
  assert.equal(h.state.sends.length, before + 4);
  assert.equal(new Set(h.state.sends.slice(before).map((message) => message.to[0])).size, 4);

  // Permanent 422 failure: one recipient is marked failed and is never tried again.
  let failB = true;
  h.state.resendHandler = (payload) => {
    if (payload.to[0] === "b@example.net" && failB) {
      failB = false;
      return new Response(JSON.stringify({ message: "invalid recipient" }), { status: 422 });
    }
    return null;
  };
  const permanentCampaign = campaignFor("lentil-cottage-pie");
  const permanentCallsBefore = h.state.calls.length;
  const permanent = await (await admin(h, "/admin/announcements/send", { body: { campaign: permanentCampaign, limit: 20 } })).json();
  assert.equal(permanent.sent, 3);
  assert.equal(permanent.failed, 1);
  assert.equal(permanent.has_more, false);
  const permanentAgain = await (await admin(h, "/admin/announcements/send", { body: { campaign: permanentCampaign, limit: 20 } })).json();
  assert.equal(permanentAgain.sent, 0);
  assert.equal(h.state.calls.length, permanentCallsBefore + 4, "the failed recipient is not called again");

  // A 500 is ambiguous: leave it as 'sending', stop, and never retry it automatically.
  let serverErrorFor = "c@example.net";
  h.state.resendHandler = (payload) => {
    if (payload.to[0] === serverErrorFor) {
      serverErrorFor = null;
      return new Response(JSON.stringify({ message: "server error" }), { status: 500 });
    }
    return null;
  };
  const uncertainCampaign = campaignFor("greek-lentil-soup");
  const uncertain = await (await admin(h, "/admin/announcements/send", { body: { campaign: uncertainCampaign, limit: 20 } })).json();
  assert.equal(uncertain.stopped, "ambiguous");
  assert.equal(uncertain.ambiguous, 1);
  assert.equal(uncertain.has_more, true, "other unsent subscribers remain for a later batch");
  const cSend = h.sqlite.prepare("SELECT status FROM announcement_sends WHERE campaign_key = ? AND subscriber_id = (SELECT id FROM subscribers WHERE email = 'c@example.net')").get(uncertain.campaign_key);
  assert.equal(cSend.status, "sending");

  const callsBeforeResume = h.state.calls.length;
  const resumed = await (await admin(h, "/admin/announcements/send", { body: { campaign: uncertainCampaign, limit: 20 } })).json();
  assert.equal(resumed.sent, 1, "the last subscriber still receives it");
  assert.equal(resumed.has_more, false);
  const resumedRecipients = h.state.calls.slice(callsBeforeResume).map((entry) => entry.payload.to[0]);
  assert.equal(resumedRecipients.includes("c@example.net"), false, "the uncertain recipient is not retried");
});

test("admin routes need the private token, reject browser origins, and export and delete one subscriber", async (t) => {
  const h = makeHarness();
  t.after(() => h.restore());
  await makeConfirmed(h, "export@example.net", { lang: "fr", source: "/fr/index.html" });
  await makeConfirmed(h, "keep@example.net", { lang: "en" });

  // The campaign send row and message rows give export/delete something to remove.
  const campaign = campaignFor("chicken-noodle-soup");
  const sent = await (await admin(h, "/admin/announcements/send", { body: { campaign, limit: 20 } })).json();
  assert.equal(sent.sent, 2);

  assert.equal((await admin(h, "/admin/config", { method: "GET", token: null })).status, 404);
  assert.equal((await admin(h, "/admin/config", { method: "GET", token: "wrong-token" })).status, 404);
  assert.equal((await admin(h, "/admin/config", { method: "GET", headers: { Origin: "https://saverbites.xyz" } })).status, 404);
  const configResponse = await admin(h, "/admin/config", { method: "GET" });
  const config = await configResponse.json();
  assert.equal(configResponse.status, 200);
  assert.equal(config.ok, true);
  assert.equal(config.postal_address_configured, true);
  assert.equal(config.resend_configured, true);
  assert.equal(config.webhook_configured, true);
  assert.equal(config.turnstile_configured, true);
  assert.equal(configResponse.headers.get("access-control-allow-origin"), null);
  assert.equal(JSON.stringify(config).includes(h.env.ADMIN_TOKEN), false);
  assert.equal(JSON.stringify(config).includes(h.env.RESEND_API_KEY), false);

  const exported = await admin(h, "/admin/subscribers/export", { body: { email: "EXPORT@example.net" } });
  const exportText = await exported.text();
  const exportData = JSON.parse(exportText);
  assert.equal(exported.status, 200);
  assert.equal(exportData.ok, true);
  assert.equal(exportData.subscriber.email, "export@example.net");
  assert.equal(exportData.subscriber.language, "fr");
  assert.equal(exportData.subscriber.status, "confirmed");
  assert.equal(exportData.subscriber.consent_source, "/fr/index.html");
  assert.ok(exportData.subscriber.confirmed_at);
  assert.equal(exportData.messages.filter((item) => item.kind === "confirmation").length, 1);
  assert.equal(exportData.messages.filter((item) => item.kind === "announcement").length, 1);
  assert.equal(exportData.announcement_sends.length, 1);
  assert.equal(exportData.unsubscribe_link_count, 1);
  assert.equal(/token_hash|confirm_token_hash|unsubscribe_token_hash/.test(exportText), false);
  assert.equal(exported.headers.get("cache-control"), "no-store");

  const noConfirm = await admin(h, "/admin/subscribers/delete", { body: { email: "export@example.net" } });
  assert.equal(noConfirm.status, 400);
  assert.ok(row(h, "export@example.net"));

  const deleted = await admin(h, "/admin/subscribers/delete", { body: { email: "export@example.net", confirm: true } });
  const deletedData = await deleted.json();
  assert.equal(deleted.status, 200);
  assert.equal(deletedData.deleted, true);
  assert.equal(row(h, "export@example.net"), null);
  const id = h.sqlite.prepare("SELECT id FROM subscribers WHERE email = 'keep@example.net'").get().id;
  assert.equal(h.sqlite.prepare("SELECT COUNT(*) AS n FROM messages WHERE subscriber_id NOT IN (SELECT id FROM subscribers)").get().n, 0);
  assert.equal(h.sqlite.prepare("SELECT COUNT(*) AS n FROM announcement_sends WHERE subscriber_id NOT IN (SELECT id FROM subscribers)").get().n, 0);
  assert.equal(h.sqlite.prepare("SELECT COUNT(*) AS n FROM unsubscribe_tokens WHERE subscriber_id NOT IN (SELECT id FROM subscribers)").get().n, 0);
  assert.ok(row(h, "keep@example.net"));
  assert.equal(h.sqlite.prepare("SELECT COUNT(*) AS n FROM messages WHERE subscriber_id = ?").get(id).n >= 1, true);

  const gone = await admin(h, "/admin/subscribers/export", { body: { email: "export@example.net" } });
  assert.equal(gone.status, 404);
  const badAction = await admin(h, "/admin/subscribers/status", { body: { email: "keep@example.net", action: "delete" } });
  assert.equal(badAction.status, 400);
  const manualSuppress = await admin(h, "/admin/subscribers/status", { body: { email: "keep@example.net", action: "suppress" } });
  assert.deepEqual(await manualSuppress.json(), { ok: true, suppressed: true });
  assert.equal(row(h, "keep@example.net").suppression_reason, "manual");
});

test("sending stays blocked until a real postal address and Resend key are configured", async (t) => {
  const h = makeHarness({ POSTAL_ADDRESS: "REPLACE_WITH_POSTAL_ADDRESS", RESEND_API_KEY: "" });
  t.after(() => h.restore());

  const signupResult = await signup(h, "reader@example.net", { lang: "en" });
  assert.equal(signupResult.response.status, 202);
  assert.equal(row(h, "reader@example.net").status, "pending");
  assert.equal(h.state.calls.length, 0);

  const config = await (await admin(h, "/admin/config", { method: "GET" })).json();
  assert.equal(config.postal_address_configured, false);
  assert.equal(config.resend_configured, false);

  const campaign = campaignFor("chicken-noodle-soup");
  const preview = await admin(h, "/admin/preview", { body: { campaign } });
  const previewData = await preview.json();
  assert.equal(preview.status, 200);
  assert.match(previewData.previews[0].html, /\[POSTAL ADDRESS REQUIRED\]/);
  assert.equal(previewData.postal_address_configured, false);

  const testSend = await admin(h, "/admin/test", { body: { campaign, test_email: "owner@example.net" } });
  assert.equal(testSend.status, 409);
  assert.equal((await testSend.json()).code, "send_not_configured");
  assert.equal(h.state.calls.length, 0);

  const live = await admin(h, "/admin/announcements/send", { body: { campaign, limit: 20 } });
  assert.equal(live.status, 409);
  assert.equal((await live.json()).code, "send_not_configured");
  assert.equal(h.state.calls.length, 0);
});

test("action pages are localized, safe, and static action script works without embedded tokens", async (t) => {
  const h = makeHarness();
  t.after(() => h.restore());

  const confirm = await call(h, "/confirm?lang=ar");
  const confirmHtml = await confirm.text();
  assert.equal(confirm.status, 200);
  assert.match(confirmHtml, /<html lang="ar" dir="rtl">/);
  assert.match(confirmHtml, /data-page="confirm"/);
  assert.match(confirmHtml, /id="sb-action-btn"/);
  assert.match(confirmHtml, /\/static\/action\.js/);
  assert.match(confirm.headers.get("content-security-policy"), /script-src 'self'/);
  assert.equal(confirm.headers.get("x-frame-options"), "DENY");
  assert.doesNotMatch(confirmHtml, /<script(?![^>]*src=)/i, "no inline script");
  assert.match(confirmHtml, /<meta name="referrer" content="no-referrer">/);

  const invalidUnsub = await call(h, "/unsubscribe?t=bad&lang=ja");
  const invalidHtml = await invalidUnsub.text();
  assert.match(invalidHtml, /<html lang="ja" dir="ltr">/);
  assert.doesNotMatch(invalidHtml, /id="sb-action-btn"/);

  const script = await call(h, "/static/action.js");
  const scriptText = await script.text();
  assert.equal(script.status, 200);
  assert.match(scriptText, /tokenFromHash/);
  assert.match(scriptText, /tokenFromQuery/);
  assert.equal(scriptText.includes(h.env.ADMIN_TOKEN), false);
  assert.equal(scriptText.includes("@"), false);
});

test("logs contain no email addresses, tokens, secrets or postal address", async (t) => {
  const h = makeHarness();
  t.after(() => h.restore());
  await makeConfirmed(h, "private@example.net", { lang: "en" });
  const campaign = campaignFor("chicken-noodle-soup");
  const sendResult = await (await admin(h, "/admin/announcements/send", { body: { campaign, limit: 20 } })).json();
  assert.equal(sendResult.sent, 1);
  const announcement = h.state.sends.at(-1);
  const unsubscribeToken = tokenFromUnsubscribe(announcement);
  const confirmationToken = tokenFromConfirmation(h.state.sends[0]);
  await call(h, `/unsubscribe?t=${unsubscribeToken}`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    rawBody: "List-Unsubscribe=One-Click"
  });
  const webhookEvent = { type: "email.complained", data: { email_id: "email_test_0001", to: ["private@example.net"] } };
  await webhook(h, webhookEvent);
  await admin(h, "/admin/subscribers/export", { body: { email: "private@example.net" } });
  await admin(h, "/admin/subscribers/delete", { body: { email: "private@example.net", confirm: true } });

  assert.ok(h.state.logs.length > 0, "events should still be logged");
  const allLogs = h.state.logs.join("\n");
  for (const secret of [
    "private@example.net",
    confirmationToken,
    unsubscribeToken,
    h.env.ADMIN_TOKEN,
    h.env.RESEND_API_KEY,
    h.env.TURNSTILE_SECRET_KEY,
    h.env.IP_HASH_SECRET,
    h.env.RESEND_WEBHOOK_SECRET,
    POSTAL
  ]) {
    assert.equal(allLogs.includes(secret), false, "a secret value reached the log");
  }
  assert.equal(allLogs.includes("@"), false, "no email-like text should reach the log");
  for (const line of h.state.logs) {
    const parsed = JSON.parse(line);
    assert.equal(typeof parsed.event, "string");
  }
});
