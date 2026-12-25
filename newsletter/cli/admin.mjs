#!/usr/bin/env node
// Subscriber data requests for the SaverBites email list.
//
//   NEWSLETTER_WORKER_URL=... NEWSLETTER_ADMIN_TOKEN=... \
//     node newsletter/cli/admin.mjs config
//     node newsletter/cli/admin.mjs export --email reader@example.com
//     node newsletter/cli/admin.mjs delete --email reader@example.com --yes
//     node newsletter/cli/admin.mjs suppress --email reader@example.com
//     node newsletter/cli/admin.mjs clear-suppression --email reader@example.com
//
// Export prints one subscriber's stored JSON to stdout. Delete removes the
// subscriber, message records, send records and unsubscribe links. Other
// commands print counts/status only. The admin token is never printed.

import { pathToFileURL } from "node:url";

function usage() {
  return [
    "Usage:",
    "  node newsletter/cli/admin.mjs config",
    "  node newsletter/cli/admin.mjs export --email <address>",
    "  node newsletter/cli/admin.mjs delete --email <address> --yes",
    "  node newsletter/cli/admin.mjs suppress --email <address>",
    "  node newsletter/cli/admin.mjs clear-suppression --email <address>",
    "",
    "Required environment variables: NEWSLETTER_WORKER_URL and NEWSLETTER_ADMIN_TOKEN."
  ].join("\n");
}

function parseArgs(argv) {
  const out = { command: argv[0] || "", email: "", yes: false };
  for (let i = 1; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--yes") out.yes = true;
    else if (arg === "--email") out.email = argv[i + 1] || "";
    else if (arg.startsWith("--email=")) out.email = arg.slice("--email=".length);
    else if (arg === "--help" || arg === "-h") out.command = "help";
    else throw new Error(`Unknown argument: ${arg}`);
  }
  return out;
}

function config() {
  const base = String(process.env.NEWSLETTER_WORKER_URL || "").trim().replace(/\/+$/, "");
  const token = String(process.env.NEWSLETTER_ADMIN_TOKEN || "").trim();
  if (!base) throw new Error("NEWSLETTER_WORKER_URL is not set.");
  if (!token) throw new Error("NEWSLETTER_ADMIN_TOKEN is not set.");
  if (!/^https:\/\/[^\s/]+(?:\/[^\s]*)?$/i.test(base) && !/^http:\/\/(?:127\.0\.0\.1|localhost)(?::\d+)?$/i.test(base)) {
    throw new Error("NEWSLETTER_WORKER_URL must be an https address (or localhost for local tests).");
  }
  return { base, token };
}

async function request(method, path, body) {
  const { base, token } = config();
  const response = await fetch(`${base}${path}`, {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/json",
      ...(body ? { "Content-Type": "application/json" } : {})
    },
    ...(body ? { body: JSON.stringify(body) } : {})
  });
  let data = {};
  try {
    data = await response.json();
  } catch {
    data = {};
  }
  return { status: response.status, ok: response.ok, data };
}

function failure(label, result) {
  const code = result.data && typeof result.data.code === "string" ? result.data.code : "unknown";
  console.error(`${label} failed (HTTP ${result.status}, ${code}).`);
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (!args.command || args.command === "help") {
    console.log(usage());
    return;
  }
  if (args.command === "config") {
    const result = await request("GET", "/admin/config");
    if (!result.ok) {
      failure("Config check", result);
      process.exitCode = 1;
      return;
    }
    console.log(JSON.stringify(result.data, null, 2));
    return;
  }
  const needsEmail = ["export", "delete", "suppress", "clear-suppression"];
  if (!needsEmail.includes(args.command)) throw new Error(`Unknown command: ${args.command}`);
  if (!args.email) throw new Error("Add --email <address>.");

  if (args.command === "export") {
    const result = await request("POST", "/admin/subscribers/export", { email: args.email });
    if (result.status === 404) {
      console.error("Subscriber not found.");
      process.exitCode = 1;
      return;
    }
    if (!result.ok) {
      failure("Export", result);
      process.exitCode = 1;
      return;
    }
    // This is the requested export, so it includes the subscriber's own data.
    process.stdout.write(`${JSON.stringify(result.data, null, 2)}\n`);
    return;
  }

  if (args.command === "delete") {
    if (!args.yes) {
      console.error("Add --yes to delete this subscriber's data.");
      process.exitCode = 1;
      return;
    }
    const result = await request("POST", "/admin/subscribers/delete", { email: args.email, confirm: true });
    if (result.status === 404) {
      console.error("Subscriber not found.");
      process.exitCode = 1;
      return;
    }
    if (!result.ok) {
      failure("Delete", result);
      process.exitCode = 1;
      return;
    }
    const removed = result.data.removed || {};
    console.log(
      `Subscriber deleted. Removed: subscriber=${removed.subscribers || 0}, messages=${removed.messages || 0}, send records=${removed.announcement_sends || 0}, unsubscribe links=${removed.unsubscribe_links || 0}.`
    );
    return;
  }

  const action = args.command === "suppress" ? "suppress" : "clear_suppression";
  const result = await request("POST", "/admin/subscribers/status", { email: args.email, action });
  if (result.status === 404) {
    console.error("Subscriber not found.");
    process.exitCode = 1;
    return;
  }
  if (!result.ok) {
    failure(action === "suppress" ? "Suppress" : "Clear suppression", result);
    process.exitCode = 1;
    return;
  }
  console.log(result.data.suppressed ? "Subscriber is now suppressed. No more email will be sent." : "Suppression cleared.");
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    await main();
  } catch (error) {
    console.error(error instanceof Error ? error.message : "Command failed.");
    process.exitCode = 1;
  }
}
