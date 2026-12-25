// Hashing, random tokens, input checks, Turnstile verification and Svix
// signatures for Resend webhooks. Nothing here logs its inputs.

const encoder = new TextEncoder();

export function bytesToHex(bytes) {
  let out = "";
  for (const byte of bytes) out += byte.toString(16).padStart(2, "0");
  return out;
}

export function bytesToBase64(bytes) {
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary);
}

export function base64ToBytes(value) {
  const binary = atob(value);
  const out = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i += 1) out[i] = binary.charCodeAt(i);
  return out;
}

export async function sha256Hex(value) {
  const digest = await crypto.subtle.digest("SHA-256", encoder.encode(value));
  return bytesToHex(new Uint8Array(digest));
}

export async function hmacHex(secret, value) {
  const key = await crypto.subtle.importKey(
    "raw",
    encoder.encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"]
  );
  const signature = await crypto.subtle.sign("HMAC", key, encoder.encode(value));
  return bytesToHex(new Uint8Array(signature));
}

// Compare fixed-size HMAC output without an early exit on the first mismatch.
export function constantTimeEqualBytes(a, b) {
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i += 1) diff |= a[i] ^ b[i];
  return diff === 0;
}

// Compare two strings without leaking their lengths: hash both first.
export async function secureEqual(left, right) {
  if (typeof left !== "string" || typeof right !== "string") return false;
  const [a, b] = await Promise.all([sha256Hex(left), sha256Hex(right)]);
  return constantTimeEqualBytes(base64ToBytes(btoa(a)), base64ToBytes(btoa(b)));
}

export function randomToken() {
  const bytes = new Uint8Array(32);
  crypto.getRandomValues(bytes);
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

export function isTokenShape(value) {
  return typeof value === "string" && /^[A-Za-z0-9_-]{43}$/.test(value);
}

// Normalise and validate an email address. Only ASCII addresses are accepted;
// the local part is not trimmed of dots or plus tags, because those can belong
// to different mailboxes on some providers.
export function normalizeEmail(input) {
  if (typeof input !== "string") return null;
  const email = input.trim().toLowerCase();
  if (!email || email.length > 254) return null;
  if (/[\u0000-\u0020\u007f]/.test(email)) return null;
  if (email.includes("..")) return null;
  const at = email.lastIndexOf("@");
  if (at <= 0 || at !== email.indexOf("@")) return null;
  const local = email.slice(0, at);
  const domain = email.slice(at + 1);
  if (local.length > 64 || local.startsWith(".") || local.endsWith(".")) return null;
  if (!/^[a-z0-9.!#$%&'*+/=?^_`{|}~-]+$/.test(local)) return null;
  if (domain.length > 253 || !domain.includes(".")) return null;
  const labels = domain.split(".");
  if (labels.length < 2) return null;
  for (const label of labels) {
    if (!label || label.length > 63) return null;
    if (!/^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$/.test(label)) return null;
  }
  const tld = labels[labels.length - 1];
  if (!/^(?:[a-z]{2,63}|xn--[a-z0-9-]{2,59})$/.test(tld)) return null;
  return email;
}

export function sanitizeSource(input) {
  if (typeof input !== "string") return "/";
  const value = input.trim().split(/[?#]/)[0].replace(/[\u0000-\u001f\u007f]/g, "");
  if (!value.startsWith("/") || value.startsWith("//") || value.length > 200) return "/";
  return value;
}

export function allowedOrigins(env) {
  return String(env.ALLOWED_ORIGINS || "https://saverbites.xyz")
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
}

export function originAllowed(env, origin) {
  return !!origin && allowedOrigins(env).includes(origin);
}

export async function verifyTurnstile(env, token) {
  if (typeof token !== "string" || !token || token.length > 4096) return false;
  if (!env.TURNSTILE_SECRET_KEY) return false;
  const endpoint =
    env.TURNSTILE_VERIFY_URL || "https://challenges.cloudflare.com/turnstile/v0/siteverify";
  try {
    const params = new URLSearchParams({
      secret: env.TURNSTILE_SECRET_KEY,
      response: token
    });
    const response = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: params.toString()
    });
    if (!response.ok) return false;
    const data = await response.json();
    if (!data || data.success !== true) return false;
    // The widget is rendered with action "signup". A token from another action
    // or hostname must not be accepted.
    if (data.action !== undefined && data.action !== "signup") return false;
    return true;
  } catch {
    return false;
  }
}

// Resend signs webhooks with Svix. Header names: svix-id, svix-timestamp,
// svix-signature. The secret is "whsec_" followed by base64 key bytes.
export async function verifySvixSignature(secret, headers, rawBody, nowSeconds) {
  if (typeof secret !== "string" || !secret.startsWith("whsec_")) return false;
  const id = headers.get("svix-id");
  const timestamp = headers.get("svix-timestamp");
  const signatureHeader = headers.get("svix-signature");
  if (!id || !timestamp || !signatureHeader) return false;
  const timestampNumber = Number(timestamp);
  if (!Number.isFinite(timestampNumber) || Math.abs(nowSeconds - timestampNumber) > 300) {
    return false;
  }
  let keyBytes;
  try {
    keyBytes = base64ToBytes(secret.slice("whsec_".length));
  } catch {
    return false;
  }
  try {
    const key = await crypto.subtle.importKey(
      "raw",
      keyBytes,
      { name: "HMAC", hash: "SHA-256" },
      false,
      ["sign"]
    );
    const signed = encoder.encode(`${id}.${timestamp}.${rawBody}`);
    const expected = new Uint8Array(await crypto.subtle.sign("HMAC", key, signed));
    for (const part of signatureHeader.split(/\s+/)) {
      const comma = part.indexOf(",");
      if (comma === -1 || part.slice(0, comma) !== "v1") continue;
      try {
        const candidate = base64ToBytes(part.slice(comma + 1));
        if (constantTimeEqualBytes(candidate, expected)) return true;
      } catch {
        // Try the next signature in the header.
      }
    }
  } catch {
    return false;
  }
  return false;
}
