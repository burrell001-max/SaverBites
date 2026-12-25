#!/usr/bin/env node
// Manual announcement runner for SaverBites.
//
// Started by .github/workflows/announce-recipes.yml (workflow_dispatch only),
// or locally with NEWSLETTER_WORKER_URL and NEWSLETTER_ADMIN_TOKEN set.
//
// The script never prints the admin token, the test address, or any subscriber
// address. It reads selected recipe pages from this checkout, builds one
// campaign, then calls the Worker. Only the Worker can read subscriber data.

import { existsSync, mkdirSync, readFileSync, writeFileSync, appendFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = resolve(HERE, "..", "..");
const SITE_URL = "https://saverbites.xyz";
const LANGS = ["en", "es", "fr", "de", "pt", "it", "nl", "ja", "ko", "ar"];
const PREVIEW_DIR = join(REPO_ROOT, "newsletter-preview");

export function parseSlugs(input) {
  const raw = String(input || "")
    .split(/[,\s]+/)
    .map((item) => item.trim().replace(/^\/+|\/+$/g, "").replace(/\.html$/i, ""))
    .filter(Boolean);
  const seen = new Set();
  const out = [];
  for (const slug of raw) {
    if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug)) {
      throw new Error("Each recipe must be a page name such as chicken-noodle-soup.");
    }
    if (!seen.has(slug)) {
      seen.add(slug);
      out.push(slug);
    }
  }
  if (!out.length) throw new Error("Add at least one recipe page name.");
  if (out.length > 20) throw new Error("Select no more than 20 recipes for one announcement.");
  return out;
}

function decodeEntities(value) {
  return String(value || "")
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&#0?39;/g, "'")
    .replace(/&#x27;/gi, "'")
    .replace(/&nbsp;/g, " ")
    .replace(/&#(\d+);/g, (_, code) => String.fromCodePoint(Number(code)))
    .replace(/\s+/g, " ")
    .trim();
}

function stripTags(value) {
  return decodeEntities(String(value || "").replace(/<[^>]*>/g, " "));
}

export function parseRecipePage(html) {
  const blocks = [...String(html).matchAll(/<script\b[^>]*type=["']application\/ld\+json["'][^>]*>([\s\S]*?)<\/script>/gi)];
  let recipe = null;
  for (const block of blocks) {
    let data;
    try {
      data = JSON.parse(block[1]);
    } catch {
      continue;
    }
    const queue = Array.isArray(data) ? [...data] : [data];
    while (queue.length) {
      const node = queue.shift();
      if (!node || typeof node !== "object") continue;
      if (Array.isArray(node)) {
        queue.push(...node);
        continue;
      }
      const type = node["@type"];
      if (type === "Recipe" || (Array.isArray(type) && type.includes("Recipe"))) {
        recipe = node;
        break;
      }
      if (node["@graph"]) queue.push(node["@graph"]);
    }
    if (recipe) break;
  }
  if (!recipe) return null;
  const title = decodeEntities(recipe.name);
  const description = decodeEntities(recipe.description);
  if (title) return { title, description };
  const h1 = String(html).match(/<h1\b[^>]*>([\s\S]*?)<\/h1>/i);
  const meta = String(html).match(/<meta\b[^>]*name=["']description["'][^>]*content=["']([^"']*)["']/i);
  const fallbackTitle = h1 ? stripTags(h1[1]) : "";
  if (!fallbackTitle) return null;
  return { title: fallbackTitle, description: meta ? decodeEntities(meta[1]) : description };
}

function readPage(repoRoot, relPath) {
  const path = join(repoRoot, relPath);
  if (!existsSync(path)) return null;
  return readFileSync(path, "utf8");
}

// Build the campaign from the English recipe page and every localized copy.
// A language is included only when every selected recipe has translated copy
// in that language. Otherwise the Worker sends the whole email in English.
export function buildCampaign(repoRoot, slugs) {
  const english = [];
  const localized = Object.fromEntries(LANGS.map((lang) => [lang, []]));
  const available = Object.fromEntries(LANGS.map((lang) => [lang, true]));

  for (const slug of slugs) {
    const englishHtml = readPage(repoRoot, `${slug}.html`);
    if (!englishHtml) throw new Error(`Recipe page not found in this checkout: ${slug}.html`);
    const englishRecipe = parseRecipePage(englishHtml);
    if (!englishRecipe) throw new Error(`Page has no Recipe data: ${slug}.html`);
    const baseTitle = englishRecipe.title;
    const baseDescription = (englishRecipe.description || "").slice(0, 1200);
    const base = {
      slug,
      title: baseTitle.slice(0, 300),
      description: baseDescription,
      url: `${SITE_URL}/${slug}.html`
    };
    english.push(base);

    for (const lang of LANGS) {
      if (lang === "en") {
        localized.en.push(base);
        continue;
      }
      if (!available[lang]) continue;
      const html = readPage(repoRoot, `${lang}/${slug}.html`);
      const recipe = html ? parseRecipePage(html) : null;
      if (!recipe) {
        available[lang] = false;
        continue;
      }
      const title = recipe.title.slice(0, 300);
      const description = (recipe.description || "").slice(0, 1200);
      // A localized file can exist while its recipe text is still English.
      // Treat identical title and description as "no translation yet".
      if (title === baseTitle && description === baseDescription) {
        available[lang] = false;
        continue;
      }
      localized[lang].push({
        slug,
        title,
        description,
        url: `${SITE_URL}/${lang}/${slug}.html`
      });
    }
  }

  const locales = { en: english };
  for (const lang of LANGS) {
    if (lang !== "en" && available[lang] && localized[lang].length === slugs.length) {
      locales[lang] = localized[lang];
    }
  }
  return { locales };
}

function workerBase() {
  const value = String(process.env.NEWSLETTER_WORKER_URL || "").trim().replace(/\/+$/, "");
  if (!value) throw new Error("NEWSLETTER_WORKER_URL is not set.");
  if (!/^https:\/\/[^\s/]+(?:\/[^\s]*)?$/i.test(value) && !/^http:\/\/(?:127\.0\.0\.1|localhost)(?::\d+)?$/i.test(value)) {
    throw new Error("NEWSLETTER_WORKER_URL must be an https address (or localhost for local tests).");
  }
  return value;
}

function adminToken() {
  const value = String(process.env.NEWSLETTER_ADMIN_TOKEN || "").trim();
  if (!value) throw new Error("NEWSLETTER_ADMIN_TOKEN is not set.");
  return value;
}

async function post(path, body) {
  const response = await fetch(`${workerBase()}${path}`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${adminToken()}`,
      "Content-Type": "application/json",
      Accept: "application/json"
    },
    body: JSON.stringify(body)
  });
  let data = {};
  try {
    data = await response.json();
  } catch {
    data = {};
  }
  return { status: response.status, ok: response.ok, data };
}

function describeFailure(label, result) {
  const code = result.data && typeof result.data.code === "string" ? result.data.code : "unknown";
  console.error(`${label} failed (HTTP ${result.status}, ${code}).`);
  if (code === "send_not_configured") {
    console.error("Set POSTAL_ADDRESS and RESEND_API_KEY in Cloudflare Worker secrets before sending.");
  } else if (code === "invalid_campaign") {
    console.error("The campaign produced by this checkout was rejected by the Worker.");
  }
}

async function preview(campaign) {
  const result = await post("/admin/preview", { campaign });
  if (!result.ok || !Array.isArray(result.data.previews)) {
    describeFailure("Preview", result);
    process.exitCode = 1;
    return;
  }
  mkdirSync(PREVIEW_DIR, { recursive: true });
  const rows = [];
  for (const item of result.data.previews) {
    const file = join(PREVIEW_DIR, `preview-${item.requestedLang}.html`);
    writeFileSync(file, item.html, "utf8");
    const note = item.emailLang === item.requestedLang ? "" : " (English fallback)";
    rows.push(`- ${item.requestedLang}: email language ${item.emailLang}${note}; subject: ${item.subject}`);
  }
  console.log(`Preview created for ${rows.length} languages in newsletter-preview/.`);
  console.log(rows.join("\n"));
  if (!result.data.postal_address_configured) {
    console.log("Preview uses a placeholder postal address. Sending stays blocked until POSTAL_ADDRESS is set.");
  }
  if (process.env.GITHUB_STEP_SUMMARY) {
    const lines = [
      "## SaverBites announcement preview",
      "",
      "Preview files are in the `newsletter-preview` artifact. No email was sent.",
      "",
      ...rows,
      ""
    ];
    appendFileSync(process.env.GITHUB_STEP_SUMMARY, lines.join("\n"), "utf8");
  }
}

async function testSend(campaign) {
  const address = String(process.env.NEWSLETTER_TEST_EMAIL || "").trim();
  if (!address) {
    console.error("NEWSLETTER_TEST_EMAIL is not set in the workflow secrets.");
    process.exitCode = 1;
    return;
  }
  const result = await post("/admin/test", { campaign, test_email: address });
  if (!result.ok || !result.data.sent) {
    describeFailure("Test send", result);
    process.exitCode = 1;
    return;
  }
  console.log("Test email sent to the address in NEWSLETTER_TEST_EMAIL.");
}

async function liveSend(campaign, confirm) {
  if (confirm !== "SEND") {
    console.error('Live send needs the confirm input set to SEND.');
    process.exitCode = 1;
    return;
  }
  let totalSent = 0;
  let totalFailed = 0;
  for (let batch = 1; batch <= 5000; batch += 1) {
    const result = await post("/admin/announcements/send", { campaign, limit: 20 });
    if (!result.ok) {
      describeFailure("Send", result);
      process.exitCode = 1;
      return;
    }
    const data = result.data;
    totalSent += Number(data.sent || 0);
    totalFailed += Number(data.failed || 0);
    console.log(
      `Batch ${batch}: sent=${data.sent || 0}, failed=${data.failed || 0}, skipped=${data.skipped || 0}, remaining=${data.remaining || 0}`
    );
    if (data.stopped === "ambiguous") {
      console.error("Stopped: one provider result was uncertain and was left unsent for review. No duplicate was sent.");
      process.exitCode = 2;
      return;
    }
    if (data.stopped === "quota") {
      console.error("Resend quota reached. Run this workflow again after 00:00 UTC. Sent addresses will not be emailed again.");
      process.exitCode = 2;
      return;
    }
    if (data.stopped) {
      console.error(`Stopped: Resend returned ${data.stopped}. Check the Worker secrets, then run the workflow again.`);
      process.exitCode = 2;
      return;
    }
    if (!data.has_more) break;
    if (Number(data.sent || 0) === 0 && Number(data.failed || 0) === 0) {
      console.error("Stopped: the batch made no progress.");
      process.exitCode = 1;
      return;
    }
  }
  console.log(`Finished: sent=${totalSent}, permanent failures=${totalFailed}.`);
}

async function main() {
  try {
    const mode = String(process.env.MODE || "").trim().toLowerCase();
    if (!["preview", "test", "send"].includes(mode)) {
      throw new Error("MODE must be preview, test, or send.");
    }
    const slugs = parseSlugs(process.env.RECIPES);
    const campaign = buildCampaign(REPO_ROOT, slugs);
    console.log(`Campaign recipes: ${slugs.join(", ")}`);
    console.log(`Languages with complete translations: ${Object.keys(campaign.locales).join(", ")}`);
    if (mode === "preview") await preview(campaign);
    else if (mode === "test") await testSend(campaign);
    else await liveSend(campaign, String(process.env.CONFIRM || ""));
  } catch (error) {
    // Messages here are written for safe display and never include secrets.
    console.error(error instanceof Error ? error.message : "Announcement failed.");
    process.exitCode = 1;
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  await main();
}
