/* SaverBites language switcher.
 * Every language has its own pre-rendered static HTML (see tools/prerender.py),
 * so this script only builds the switcher and sends the reader to the matching
 * page in the chosen language. It never translates text at runtime. */
(function () {
  'use strict';

  var LANGS = [
    { code: 'en', name: 'English' },
    { code: 'es', name: 'Español' },
    { code: 'fr', name: 'Français' },
    { code: 'de', name: 'Deutsch' },
    { code: 'pt', name: 'Português' },
    { code: 'it', name: 'Italiano' },
    { code: 'nl', name: 'Nederlands' },
    { code: 'ja', name: '日本語' },
    { code: 'ko', name: '한국어' },
    { code: 'ar', name: 'العربية' }
  ];

  var LABELS = {
    en: 'Language', es: 'Idioma', fr: 'Langue', de: 'Sprache', pt: 'Idioma',
    it: 'Lingua', nl: 'Taal', ja: '言語', ko: '언어', ar: 'اللغة'
  };

  function isKnown(code) {
    for (var i = 0; i < LANGS.length; i++) {
      if (LANGS[i].code === code) return true;
    }
    return false;
  }

  function languageFromUrl() {
    try {
      var lang = (new URLSearchParams(window.location.search)).get('lang');
      if (lang) {
        lang = lang.toLowerCase().split('-')[0];
        return isKnown(lang) ? lang : null;
      }
    } catch (e) { /* no search support */ }
    return null;
  }

  /* The pre-rendered hreflang links are the authoritative target for each
     language version of this exact page. */
  function alternateLink(code) {
    var links = document.querySelectorAll('link[rel="alternate"][hreflang]');
    for (var i = 0; i < links.length; i++) {
      if (links[i].getAttribute('hreflang') === code) return links[i];
    }
    return null;
  }

  function fallbackHref(code) {
    var path = window.location.pathname;
    var parts = path.split('/');
    var known = false;
    for (var i = 0; i < parts.length; i++) {
      if (isKnown(parts[i])) {
        parts[i] = code;
        known = true;
        break;
      }
    }
    if (!known) {
      for (var j = parts.length - 1; j > 0; j--) {
        if (parts[j].indexOf('.html') > -1) {
          parts.splice(j, 0, code);
          break;
        }
      }
    }
    return parts.join('/');
  }

  function hrefFor(code) {
    var link = alternateLink(code);
    if (link && link.getAttribute('href')) return link.getAttribute('href');
    return fallbackHref(code);
  }

  function currentLanguage() {
    var lang = document.documentElement.getAttribute('lang');
    if (lang && isKnown(lang.toLowerCase().split('-')[0])) {
      return lang.toLowerCase().split('-')[0];
    }
    return 'en';
  }

  function goTo(code) {
    if (!isKnown(code)) return;
    window.location.href = hrefFor(code);
  }

  /* Old ?lang=xx links keep working: send them to the pre-rendered page. */
  function upgradeLegacyQuery(current) {
    var requested = languageFromUrl();
    if (!requested) return false;
    if (requested === current) {
      try {
        var clean = new URL(window.location.href);
        clean.searchParams.delete('lang');
        window.history.replaceState(null, '', clean.toString());
      } catch (e) { /* ignore */ }
      return false;
    }
    window.location.replace(hrefFor(requested));
    return true;
  }

  function buildSwitcher(current) {
    if (document.getElementById('sb-langbar')) return;
    var bar = document.createElement('div');
    bar.id = 'sb-langbar';
    bar.className = 'sb-langbar font-mono';

    var label = document.createElement('label');
    label.className = 'sb-langbar-label';
    label.setAttribute('for', 'sb-lang-select');
    label.textContent = LABELS[current] || 'Language';

    var select = document.createElement('select');
    select.id = 'sb-lang-select';
    select.className = 'sb-langbar-select';
    select.setAttribute('aria-label', LABELS[current] || 'Language');

    LANGS.forEach(function (lang) {
      var option = document.createElement('option');
      option.value = lang.code;
      option.textContent = lang.name;
      option.setAttribute('lang', lang.code);
      if (lang.code === current) option.selected = true;
      select.appendChild(option);
    });

    select.addEventListener('change', function () {
      goTo(select.value);
    });

    bar.appendChild(label);
    bar.appendChild(select);
    var header = document.querySelector('.site-header');
    if (header && header.parentNode) {
      header.parentNode.insertBefore(bar, header);
    } else if (document.body) {
      document.body.insertBefore(bar, document.body.firstChild);
    }
  }

  function boot() {
    var current = currentLanguage();
    if (upgradeLegacyQuery(current)) return;
    buildSwitcher(current);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
