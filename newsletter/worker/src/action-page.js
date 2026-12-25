// Static HTML and JavaScript for confirmation and unsubscribe landing pages.
// Confirmation tokens stay in the URL fragment, so they never reach a server
// log. Unsubscribe tokens are in the query string because one-click headers
// must POST to a full URL; pages send no referrer.

import { COPY, allowLang } from "./i18n.js";
import { privacyUrl, siteHomeUrl } from "./emails.js";

function esc(value) {
  return String(value == null ? "" : value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export const ACTION_JS = `(function () {
  'use strict';
  var page = document.body.getAttribute('data-page');
  var button = document.getElementById('sb-action-btn');
  var status = document.getElementById('sb-action-status');
  if (!page || !status) return;

  function message(name) {
    var node = document.querySelector('[data-sb-msg="' + name + '"]');
    return node ? node.textContent : '';
  }
  function show(name, state) {
    status.textContent = message(name);
    status.setAttribute('data-state', state || '');
  }
  function fail(name) {
    show(name, 'error');
    if (button) button.hidden = true;
  }
  function tokenFromQuery() {
    try { return new URLSearchParams(window.location.search).get('t') || ''; }
    catch (error) { return ''; }
  }
  function tokenFromHash() {
    try {
      var hash = window.location.hash.replace(/^#/, '');
      return new URLSearchParams(hash).get('t') || '';
    } catch (error) { return ''; }
  }
  function post(path, body) {
    return fetch(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
      credentials: 'omit',
      cache: 'no-store',
      body: JSON.stringify(body)
    });
  }
  if (!button) return;

  button.addEventListener('click', function () {
    var token = page === 'confirm' ? tokenFromHash() : tokenFromQuery();
    if (!token) {
      fail(page === 'confirm' ? 'invalid' : 'unsubInvalid');
      return;
    }
    button.disabled = true;
    show('working', '');
    var path = page === 'confirm' ? '/confirm' : '/unsubscribe';
    post(path, { token: token }).then(function (response) {
      return response.json().catch(function () { return {}; }).then(function (data) {
        return { ok: response.ok, data: data };
      });
    }).then(function (result) {
      if (page === 'confirm') {
        if (result.ok && result.data && result.data.ok) {
          show('confirmed', 'ok');
          button.hidden = true;
        } else if (result.data && result.data.code === 'expired') {
          fail('expired');
        } else {
          fail('invalid');
        }
      } else if (result.ok && result.data && result.data.ok) {
        show('unsubscribed', 'ok');
        button.hidden = true;
      } else {
        fail('unsubInvalid');
      }
    }).catch(function () {
      show('error', 'error');
      button.disabled = false;
    });
  });
})();`;

const PAGE_CSS = `
*{box-sizing:border-box}body{margin:0;background:#F5F4F0;color:#141312;font-family:Arial,Helvetica,sans-serif;line-height:1.65}
.wrap{max-width:560px;margin:0 auto;padding:36px 18px 56px}
.brand{display:inline-block;font-family:Georgia,'Times New Roman',serif;font-size:24px;font-weight:700;color:#141312;text-decoration:none;margin-bottom:22px}
.brand span{color:#008A2E}
.card{background:#FFFFFF;border:2px solid #141312;border-radius:6px;box-shadow:5px 5px 0 #141312;padding:28px}
h1{font-family:Georgia,'Times New Roman',serif;font-size:1.7rem;line-height:1.25;margin:0 0 14px}
p{margin:0 0 14px;font-size:1rem}
button{font:inherit;font-weight:700;background:#141312;color:#FFFFFF;border:0;border-radius:4px;padding:13px 22px;min-height:46px;cursor:pointer}
button:hover,button:focus-visible{background:#007A2A;color:#FFFFFF}
button[hidden]{display:none}
button:focus-visible{outline:3px solid #008A2E;outline-offset:2px}
#sb-action-status{min-height:1.65em;margin:18px 0 0;font-weight:600}
#sb-action-status[data-state="ok"]{color:#006B24}
#sb-action-status[data-state="error"]{color:#A11A1A}
.note{font-size:.9rem;color:#55534E;margin-top:18px}
.foot{margin-top:22px;font-size:.84rem;color:#55534E}
.foot a{color:#0A6B2A}
html[dir="rtl"] body{text-align:right}
`;

function page({ lang, pageName, title, lead, buttonLabel, note, home, privacy, isRtl, noteClass }) {
  const copy = COPY[lang];
  const button = buttonLabel
    ? `<button id="sb-action-btn" type="button">${esc(buttonLabel)}</button>`
    : "";
  const noteText = note
    ? `<p class="${noteClass || "note"}">${esc(note)}</p>`
    : "";
  const hidden = [
    "working",
    "confirmed",
    "expired",
    "invalid",
    "unsubscribed",
    "unsubInvalid",
    "error"
  ]
    .map((key) => `<span data-sb-msg="${key}">${esc(copy[`status${key.charAt(0).toUpperCase()}${key.slice(1)}`])}</span>`)
    .join("");
  return `<!DOCTYPE html>
<html lang="${lang}" dir="${isRtl ? "rtl" : "ltr"}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<meta name="referrer" content="no-referrer">
<title>${esc(title)} — SaverBites</title>
<style>${PAGE_CSS}</style>
</head>
<body data-page="${pageName}">
<main class="wrap">
<a class="brand" href="${esc(home)}">SAVER<span>BITES</span></a>
<section class="card">
<h1>${esc(title)}</h1>
<p>${esc(lead)}</p>
${button}
<p id="sb-action-status" role="status" aria-live="polite"></p>
${noteText}
<div hidden>${hidden}</div>
<noscript><p class="note">${esc(copy.jsRequired)}</p></noscript>
</section>
<p class="foot"><a href="${esc(privacy)}">${esc(copy.privacy)}</a></p>
</main>
<script src="/static/action.js" defer></script>
</body>
</html>`;
}

export function confirmPage(lang) {
  const code = allowLang(lang);
  const copy = COPY[code];
  return page({
    lang: code,
    pageName: "confirm",
    title: copy.confirmPageTitle,
    lead: copy.confirmPageLead,
    buttonLabel: copy.confirmButton,
    note: copy.confirmPageNote,
    home: siteHomeUrl("https://saverbites.xyz", code),
    privacy: privacyUrl("https://saverbites.xyz", code),
    isRtl: copy.dir === "rtl"
  });
}

export function unsubscribePage(lang, state) {
  const code = allowLang(lang);
  const copy = COPY[code];
  const common = {
    lang: code,
    pageName: "unsubscribe",
    title: copy.unsubPageTitle,
    home: siteHomeUrl("https://saverbites.xyz", code),
    privacy: privacyUrl("https://saverbites.xyz", code),
    isRtl: copy.dir === "rtl"
  };
  if (state === "unsubscribed") {
    return page({
      ...common,
      lead: copy.unsubPageLead,
      buttonLabel: "",
      note: copy.statusAlreadyUnsubscribed,
      noteClass: "note"
    });
  }
  if (state === "invalid") {
    return page({
      ...common,
      lead: copy.unsubPageLead,
      buttonLabel: "",
      note: copy.statusUnsubInvalid,
      noteClass: "note"
    });
  }
  return page({
    ...common,
    lead: copy.unsubPageLead,
    buttonLabel: copy.unsubButton,
    note: ""
  });
}
