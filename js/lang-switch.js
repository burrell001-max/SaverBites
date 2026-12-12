/* SaverBites language menu.
 * The visitor picks a language in #langSelect; this script sends them to the
 * same page in that language. Nothing is translated here: every language is a
 * real static page, built by tools/prerender.py.
 *
 * The site base is read from this script's own URL, not hardcoded, so the site
 * works at /SaverBites/ on GitHub Pages and at a domain root alike. The current
 * language is the first path segment after that base ("es", "fr", ...); no
 * segment means English.
 *
 * There is no auto-redirect: the page language comes from the URL only.
 */
(function () {
  'use strict';

  /* Folders that hold a translated copy of every page. */
  var LANGS = ['es', 'fr', 'de', 'pt', 'it', 'nl', 'ja', 'ko', 'ar'];

  function scriptUrl() {
    if (document.currentScript && document.currentScript.src) {
      return document.currentScript.src;
    }
    var tags = document.getElementsByTagName('script');
    for (var i = 0; i < tags.length; i++) {
      if (/\/js\/lang-switch\.js(\?|#|$)/.test(tags[i].src)) return tags[i].src;
    }
    return '';
  }

  function siteBase() {
    var src = scriptUrl();
    if (!src) return '/';
    try {
      var path = new URL(src, window.location.href).pathname;
      var cut = path.lastIndexOf('js/lang-switch.js');
      if (cut > 0) return path.slice(0, cut);
      if (cut === 0) return '/';
    } catch (error) {
      /* an older browser without URL(): fall back to the document path */
      var match = /^(.*\/)js\/lang-switch\.js(\?|#|$)/.exec(src);
      if (match) return match[1];
    }
    return '/';
  }

  function split() {
    var base = siteBase();
    var path = window.location.pathname;
    var rest = path.indexOf(base) === 0 ? path.slice(base.length) : path.replace(/^\//, '');
    var segments = rest.split('/');
    var lang = 'en';
    if (segments.length > 1 && LANGS.indexOf(segments[0]) !== -1) {
      lang = segments[0];
      rest = segments.slice(1).join('/');
    }
    return { base: base, lang: lang, page: rest };
  }

  function urlFor(code) {
    var parts = split();
    var page = parts.page + window.location.search + window.location.hash;
    return parts.base + (code === 'en' ? '' : code + '/') + page;
  }

  function boot() {
    var select = document.getElementById('langSelect');
    if (!select) return;

    var current = split().lang;
    select.value = current;
    /* A page in a language the menu does not list still shows its own value. */
    if (select.value !== current) {
      var option = document.createElement('option');
      option.value = current;
      option.textContent = current.toUpperCase();
      select.appendChild(option);
      select.value = current;
    }

    select.addEventListener('change', function () {
      var code = select.value;
      if (!code || code === current) return;
      window.location.href = urlFor(code);
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
