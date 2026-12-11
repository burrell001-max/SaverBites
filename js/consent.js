/* SaverBites consent gate for Google Analytics.
 *
 * No Google Analytics code runs until the reader accepts. The banner shows
 * once, then remembers the choice in localStorage. Decline means the tag never
 * loads on later visits. Accept loads it straight away, on this page.
 *
 * This file only runs on the pages that carry the tag. It builds its own
 * markup, so the 540 pages need no extra HTML beyond this one <script> line.
 * The banner text follows the page language (<html lang>). */
(function () {
  'use strict';

  var GA_ID = 'G-FZBXY9G1M4';
  var KEY = 'saverbites-analytics-consent';
  var LANG = (document.documentElement.getAttribute('lang') || 'en')
    .toLowerCase().split('-')[0];

  var TEXT = {
    en: { text: 'We use Google Analytics to learn how the site is used. It sets cookies. Choose accept or decline.', accept: 'Accept', decline: 'Decline', privacy: 'Privacy policy' },
    de: { text: 'Wir nutzen Google Analytics, um zu sehen, wie die Seite genutzt wird. Dabei werden Cookies gesetzt. Bitte w\u00e4hlen Sie Zustimmen oder Ablehnen.', accept: 'Zustimmen', decline: 'Ablehnen', privacy: 'Datenschutzerkl\u00e4rung' },
    es: { text: 'Usamos Google Analytics para saber c\u00f3mo se usa el sitio. Instala cookies. Elige aceptar o rechazar.', accept: 'Aceptar', decline: 'Rechazar', privacy: 'Pol\u00edtica de privacidad' },
    fr: { text: 'Nous utilisons Google Analytics pour savoir comment le site est utilis\u00e9. Il d\u00e9pose des cookies. Choisissez accepter ou refuser.', accept: 'Accepter', decline: 'Refuser', privacy: 'Politique de confidentialit\u00e9' },
    pt: { text: 'Usamos o Google Analytics para saber como o site \u00e9 usado. Ele define cookies. Escolha aceitar ou recusar.', accept: 'Aceitar', decline: 'Recusar', privacy: 'Pol\u00edtica de privacidade' },
    it: { text: 'Usiamo Google Analytics per sapere come viene usato il sito. Imposta dei cookie. Scegli accetta o rifiuta.', accept: 'Accetta', decline: 'Rifiuta', privacy: 'Informativa sulla privacy' },
    nl: { text: 'We gebruiken Google Analytics om te zien hoe de site wordt gebruikt. Het plaatst cookies. Kies accepteren of weigeren.', accept: 'Accepteren', decline: 'Weigeren', privacy: 'Privacybeleid' },
    ja: { text: '\u30b5\u30a4\u30c8\u306e\u5229\u7528\u72b6\u6cc1\u3092\u77e5\u308b\u305f\u3081\u306b Google \u30a2\u30ca\u30ea\u30c6\u30a3\u30af\u30b9\u3092\u4f7f\u3044\u307e\u3059\u3002Cookie \u3092\u8a2d\u5b9a\u3057\u307e\u3059\u3002\u540c\u610f\u3059\u308b\u304b\u62d2\u5426\u3059\u308b\u304b\u3092\u9078\u3079\u307e\u3059\u3002', accept: '\u540c\u610f\u3059\u308b', decline: '\u62d2\u5426\u3059\u308b', privacy: '\u30d7\u30e9\u30a4\u30d0\u30b7\u30fc\u30dd\u30ea\u30b7\u30fc' },
    ko: { text: '\uc0ac\uc774\ud2b8 \uc774\uc6a9 \ud604\ud669\uc744 \uc54c\uae30 \uc704\ud574 Google \uc5d0\ub11c\ub9ac\ud2f1\uc2a4\ub97c \uc0ac\uc6a9\ud569\ub2c8\ub2e4. \ucfe0\ud0a4\uac00 \uc124\uc815\ub429\ub2c8\ub2e4. \ub3d9\uc758\ud558\uac70\ub098 \uac70\ubd80\ud560 \uc218 \uc788\uc2b5\ub2c8\ub2e4.', accept: '\ub3d9\uc758', decline: '\uac70\ubd80', privacy: '\uac1c\uc778\uc815\ubcf4 \ucc98\ub9ac\ubc29\uce68' },
    ar: { text: '\u0646\u0633\u062a\u062e\u062f\u0645 Google Analytics \u0644\u0645\u0639\u0631\u0641\u0629 \u0643\u064a\u0641\u064a\u0629 \u0627\u0633\u062a\u062e\u062f\u0627\u0645 \u0627\u0644\u0645\u0648\u0642\u0639. \u0641\u0647\u0648 \u064a\u0636\u0639 \u0645\u0644\u0641\u0627\u062a \u062a\u0639\u0631\u064a\u0641 \u0627\u0644\u0627\u0631\u062a\u0628\u0627\u0637. \u0627\u062e\u062a\u0631 \u0627\u0644\u0642\u0628\u0648\u0644 \u0623\u0648 \u0627\u0644\u0631\u0641\u0636.', accept: '\u0642\u0628\u0648\u0644', decline: '\u0631\u0641\u0636', privacy: '\u0633\u064a\u0627\u0633\u0629 \u0627\u0644\u062e\u0635\u0648\u0635\u064a\u0629' }
  };

  function copy() {
    return TEXT[LANG] || TEXT.en;
  }

  function readChoice() {
    try {
      return window.localStorage.getItem(KEY);
    } catch (e) {
      return null;
    }
  }

  function saveChoice(value) {
    try {
      window.localStorage.setItem(KEY, value);
    } catch (e) { /* private mode: the choice lasts for this page only */ }
  }

  var started = false;

  function startAnalytics() {
    if (started) return;
    started = true;

    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag('js', new Date());
    window.gtag('config', GA_ID);

    var tag = document.createElement('script');
    tag.async = true;
    tag.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA_ID;
    (document.head || document.documentElement).appendChild(tag);
  }

  function privacyHref() {
    /* The policy sits beside the language folder: /privacy.html for English,
     * /de/privacy.html for German. The script tag gives the site root. */
    var script = document.querySelector('script[src*="js/consent.js"]');
    if (script && script.src) {
      var prefix = script.src.replace(/js\/consent\.js.*$/, '');
      /* A page inside /de/ loads /de/js/consent.js, so the folder already
       * matches the language and must not be added twice. */
      var inLangFolder = new RegExp('/' + LANG + '/$').test(prefix);
      return prefix + (LANG === 'en' || inLangFolder ? '' : LANG + '/') + 'privacy.html';
    }
    var here = (window.location && window.location.pathname) || '';
    return (/\/recipes\/[^\/]*$/.test(here) ? '../' : '') + 'privacy.html';
  }

  function buildBanner() {
    var c = copy();

    var box = document.createElement('div');
    box.className = 'sb-consent';
    box.setAttribute('role', 'dialog');
    box.setAttribute('aria-live', 'polite');
    box.setAttribute('aria-label', c.accept + ' / ' + c.decline);
    if (LANG === 'ar') box.setAttribute('dir', 'rtl');

    var text = document.createElement('p');
    text.className = 'sb-consent-text';
    text.textContent = c.text;

    var actions = document.createElement('div');
    actions.className = 'sb-consent-actions';

    var policy = document.createElement('a');
    policy.className = 'sb-consent-link';
    policy.href = privacyHref();
    policy.textContent = c.privacy;

    var no = document.createElement('button');
    no.type = 'button';
    no.className = 'sb-consent-btn sb-consent-no';
    no.textContent = c.decline;

    var yes = document.createElement('button');
    yes.type = 'button';
    yes.className = 'sb-consent-btn sb-consent-yes';
    yes.textContent = c.accept;

    function choose(value) {
      saveChoice(value);
      if (box.parentNode) box.parentNode.removeChild(box);
      if (value === 'granted') startAnalytics();
    }

    no.addEventListener('click', function () { choose('denied'); });
    yes.addEventListener('click', function () { choose('granted'); });

    actions.appendChild(policy);
    actions.appendChild(no);
    actions.appendChild(yes);
    box.appendChild(text);
    box.appendChild(actions);
    return box;
  }

  function boot() {
    var choice = readChoice();
    if (choice === 'granted') {
      startAnalytics();
      return;
    }
    if (choice === 'denied') return;
    (document.body || document.documentElement).appendChild(buildBanner());
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
