// Email rendering and Resend delivery. Templates are plain HTML tables with
// inline styles so they render in common mail clients. No tracking pixels or
// click-tracking links are used.

import { COPY, allowLang } from "./i18n.js";

const MAX_RECIPES = 20;

export function escapeHtml(value) {
  return String(value == null ? "" : value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function siteBase(siteUrl, lang) {
  const base = String(siteUrl || "https://saverbites.xyz").replace(/\/+$/, "");
  return lang === "en" ? base : `${base}/${lang}`;
}

export function privacyUrl(siteUrl, lang) {
  return `${siteBase(siteUrl, lang)}/privacy.html`;
}

export function siteHomeUrl(siteUrl, lang) {
  return `${siteBase(siteUrl, lang)}/`;
}

export function buildConfirmUrl(workerBase, lang, token) {
  return `${workerBase}/confirm?lang=${encodeURIComponent(lang)}#t=${token}`;
}

export function buildUnsubscribeUrl(workerBase, token) {
  return `${workerBase}/unsubscribe?t=${token}`;
}

function isSafeSiteUrl(value) {
  return typeof value === "string" && value.startsWith("https://saverbites.xyz/");
}

export function validateCampaign(input) {
  if (!input || typeof input !== "object") return null;
  const locales = input.locales;
  if (!locales || typeof locales !== "object") return null;
  const clean = {};
  const keys = Object.keys(locales);
  if (!keys.length || keys.some((key) => !Object.prototype.hasOwnProperty.call(COPY, key))) {
    return null;
  }
  for (const lang of keys) {
    const list = locales[lang];
    if (!Array.isArray(list) || list.length < 1 || list.length > MAX_RECIPES) return null;
    const items = [];
    for (const item of list) {
      if (!item || typeof item !== "object") return null;
      const slug = String(item.slug || "");
      const title = String(item.title || "").trim();
      const description = String(item.description || "").trim();
      const url = String(item.url || "");
      if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug)) return null;
      if (!title || title.length > 300 || description.length > 1200) return null;
      if (!isSafeSiteUrl(url) || !url.endsWith(`/${slug}.html`)) return null;
      items.push({ slug, title, description, url });
    }
    clean[lang] = items;
  }
  if (!clean.en) return null;
  return { locales: clean };
}

export function campaignSlugs(campaign) {
  return campaign.locales.en.map((item) => item.slug).sort();
}

function emailFrame({ lang, title, bodyHtml, footerHtml, preheader }) {
  const copy = COPY[lang];
  return `<!DOCTYPE html>
<html lang="${lang}" dir="${copy.dir}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light only">
<title>${escapeHtml(title)}</title>
</head>
<body style="margin:0;padding:0;background:#F5F4F0;color:#141312;font-family:Arial,Helvetica,sans-serif;direction:${copy.dir};">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;">${escapeHtml(preheader)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#F5F4F0;">
<tr><td align="center" style="padding:24px 12px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:600px;background:#FFFFFF;border:2px solid #141312;border-radius:6px;">
<tr><td style="padding:22px 28px;border-bottom:3px solid #00CC44;">
<a href="${escapeHtml(siteHomeUrl("https://saverbites.xyz", lang))}" style="font-family:Georgia,'Times New Roman',serif;font-size:24px;font-weight:700;color:#141312;text-decoration:none;">SAVER<span style="color:#008A2E;">BITES</span></a>
</td></tr>
<tr><td style="padding:28px;text-align:${copy.dir === "rtl" ? "right" : "left"};">
${bodyHtml}
</td></tr>
<tr><td style="padding:20px 28px;background:#F5F4F0;border-top:1px solid #DAD6CC;font-size:13px;line-height:1.6;color:#55534E;text-align:${copy.dir === "rtl" ? "right" : "left"};">
${footerHtml}
</td></tr>
</table>
</td></tr>
</table>
</body>
</html>`;
}

function footerHtml(lang, postalAddress, unsubscribeUrl, siteUrl) {
  const copy = COPY[lang];
  const address = escapeHtml(postalAddress).replace(/\r?\n/g, "<br>");
  const privacy = privacyUrl(siteUrl, lang);
  return `<p style="margin:0 0 10px;">${escapeHtml(copy.why)}</p>
<p style="margin:0 0 10px;">SaverBites<br>${address}</p>
<p style="margin:0;"><a href="${escapeHtml(unsubscribeUrl)}" style="color:#0A6B2A;text-decoration:underline;">${escapeHtml(copy.unsubscribe)}</a> &middot; <a href="${escapeHtml(privacy)}" style="color:#0A6B2A;text-decoration:underline;">${escapeHtml(copy.privacy)}</a></p>`;
}

function buttonHtml(url, label) {
  return `<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:22px 0;"><tr><td style="background:#141312;border-radius:4px;"><a href="${escapeHtml(url)}" style="display:inline-block;padding:13px 24px;color:#FFFFFF;font-size:16px;font-weight:700;text-decoration:none;">${escapeHtml(label)}</a></td></tr></table>`;
}

export function renderConfirmation({ lang, confirmUrl, postalAddress, siteUrl }) {
  const code = allowLang(lang);
  const copy = COPY[code];
  const privacy = privacyUrl(siteUrl, code);
  const body = `<h1 style="margin:0 0 14px;font-family:Georgia,'Times New Roman',serif;font-size:26px;line-height:1.25;color:#141312;">${escapeHtml(copy.confirmTitle)}</h1>
<p style="margin:0 0 8px;font-size:16px;line-height:1.65;color:#262522;">${escapeHtml(copy.confirmIntro)}</p>
${buttonHtml(confirmUrl, copy.confirmButton)}
<p style="margin:0 0 10px;font-size:14px;line-height:1.6;color:#55534E;">${escapeHtml(copy.confirmExpiry)}</p>
<p style="margin:0;font-size:13px;line-height:1.6;color:#55534E;word-break:break-all;"><a href="${escapeHtml(confirmUrl)}" style="color:#0A6B2A;">${escapeHtml(confirmUrl)}</a></p>`;
  const address = escapeHtml(postalAddress).replace(/\r?\n/g, "<br>");
  const footer = `<p style="margin:0 0 10px;">SaverBites<br>${address}</p>
<p style="margin:0;"><a href="${escapeHtml(privacy)}" style="color:#0A6B2A;text-decoration:underline;">${escapeHtml(copy.privacy)}</a></p>`;
  const html = emailFrame({
    lang: code,
    title: copy.confirmSubject,
    bodyHtml: body,
    footerHtml: footer,
    preheader: copy.confirmIntro
  });
  const text = [
    copy.confirmTitle,
    "",
    copy.confirmIntro,
    "",
    copy.confirmButton,
    confirmUrl,
    "",
    copy.confirmExpiry,
    "",
    "SaverBites",
    postalAddress,
    `${copy.privacy}: ${privacy}`,
    ""
  ].join("\n");
  return { subject: copy.confirmSubject, html, text };
}

export function renderAnnouncement({
  requestedLang,
  campaign,
  unsubscribeUrl,
  postalAddress,
  siteUrl,
  test = false
}) {
  const requested = allowLang(requestedLang);
  // If a full translation of every selected recipe does not exist, the whole
  // email falls back to English: wording, links and recipe copy together.
  const emailLang = campaign.locales[requested] ? requested : "en";
  const copy = COPY[emailLang];
  const recipes = campaign.locales[emailLang];
  const privacy = privacyUrl(siteUrl, emailLang);
  const subject = (test ? "[TEST] " : "") + copy.notifySubject;
  const testNote = test
    ? `<p style="margin:0 0 16px;padding:10px 12px;background:#FFF4CC;border:1px solid #D6B500;font-size:13px;color:#4A3B00;">This is a test email. Real subscribers receive their own unsubscribe link.</p>`
    : "";
  const testNoteText = test
    ? "This is a test email. Real subscribers receive their own unsubscribe link."
    : "";

  const cardsHtml = recipes
    .map(
      (item) => `<tr><td style="padding:0 0 22px;">
<h2 style="margin:0 0 6px;font-family:Georgia,'Times New Roman',serif;font-size:21px;line-height:1.3;color:#141312;"><a href="${escapeHtml(item.url)}" style="color:#141312;text-decoration:underline;">${escapeHtml(item.title)}</a></h2>
${item.description ? `<p style="margin:0 0 8px;font-size:15px;line-height:1.65;color:#3A3833;">${escapeHtml(item.description)}</p>` : ""}
<p style="margin:0;font-size:14px;font-weight:700;"><a href="${escapeHtml(item.url)}" style="color:#0A6B2A;text-decoration:underline;">${escapeHtml(copy.viewRecipe)} &rarr;</a></p>
</td></tr>`
    )
    .join("\n");

  const body = `${testNote}
<h1 style="margin:0 0 14px;font-family:Georgia,'Times New Roman',serif;font-size:26px;line-height:1.25;color:#141312;">${escapeHtml(copy.notifySubject)}</h1>
<p style="margin:0 0 22px;font-size:16px;line-height:1.65;color:#262522;">${escapeHtml(copy.notifyIntro)}</p>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
${cardsHtml}
</table>`;

  const html = emailFrame({
    lang: emailLang,
    title: subject,
    bodyHtml: body,
    footerHtml: footerHtml(emailLang, postalAddress, unsubscribeUrl, siteUrl),
    preheader: copy.notifyIntro
  });

  const recipeLines = recipes.map((item) =>
    [item.title, item.description, `${copy.viewRecipe}: ${item.url}`].filter(Boolean).join("\n")
  );
  const text = [
    testNoteText,
    testNoteText ? "" : null,
    copy.notifySubject,
    "",
    copy.notifyIntro,
    "",
    recipeLines.join("\n\n"),
    "",
    copy.why,
    "SaverBites",
    postalAddress,
    `${copy.unsubscribe}: ${unsubscribeUrl}`,
    `${copy.privacy}: ${privacy}`,
    ""
  ]
    .filter((line) => line !== null)
    .join("\n");

  return { subject, html, text, emailLang };
}

// Send one message through Resend. The result is classified so the caller can
// tell a definite failure from a quota stop and from an uncertain delivery.
// Result kinds: sent | retry | failed | ambiguous.
export async function sendWithResend(env, payload, idempotencyKey) {
  const base = String(env.RESEND_API_BASE || "https://api.resend.com").replace(/\/+$/, "");
  let response;
  try {
    response = await fetch(`${base}/emails`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${env.RESEND_API_KEY}`,
        "Content-Type": "application/json",
        "Idempotency-Key": idempotencyKey
      },
      body: JSON.stringify(payload)
    });
  } catch {
    return { kind: "ambiguous", status: 0, code: "network" };
  }
  if (response.ok) {
    let data = null;
    try {
      data = await response.json();
    } catch {
      data = null;
    }
    if (!data || typeof data.id !== "string" || !data.id) {
      return { kind: "ambiguous", status: response.status, code: "missing_id" };
    }
    return { kind: "sent", id: data.id, status: response.status };
  }
  if (response.status === 429) return { kind: "retry", status: 429, code: "quota" };
  if (response.status === 401 || response.status === 403) {
    return { kind: "retry", status: response.status, code: "auth" };
  }
  if (response.status === 408 || response.status === 409 || response.status >= 500) {
    return { kind: "ambiguous", status: response.status, code: `http_${response.status}` };
  }
  return { kind: "failed", status: response.status, code: `http_${response.status}` };
}
