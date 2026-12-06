/* SaverBites language switcher and header menus.
 * Every language has its own pre-rendered static HTML (see tools/prerender.py),
 * so this script only builds the switcher and sends the reader to the matching
 * page in the chosen language. It never translates text at runtime.
 *
 * The chosen language is remembered, so the switcher opens on it on the next
 * visit, and a reader who followed an English link still gets a one-click way
 * back to their language instead of a translated page being lost. */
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

  var STORE_KEY = 'saverbites-lang';

  function isKnown(code) {
    for (var i = 0; i < LANGS.length; i++) {
      if (LANGS[i].code === code) return true;
    }
    return false;
  }

  function readStored() {
    try {
      var v = window.localStorage.getItem(STORE_KEY);
      return isKnown(v) ? v : null;
    } catch (e) { return null; }
  }

  function store(code) {
    try { window.localStorage.setItem(STORE_KEY, code); } catch (e) { /* private mode */ }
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
    store(code);
    window.location.href = hrefFor(code);
  }

  /* Old ?lang=xx links keep working: send them to the pre-rendered page. */
  function upgradeLegacyQuery(current) {
    var requested = languageFromUrl();
    if (!requested) return false;
    store(requested);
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

  /* ---------- header menus ---------- */

  function wireHeader() {
    var toggle = document.getElementById('sb-navtog');
    var nav = document.getElementById('sb-nav');
    if (toggle && nav) {
      toggle.addEventListener('click', function () {
        var open = nav.classList.toggle('open');
        toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      });
    }

    function closeAll(except) {
      var open = document.querySelectorAll('.dd.open');
      for (var i = 0; i < open.length; i++) {
        if (open[i] === except) continue;
        open[i].classList.remove('open');
        open[i].classList.remove('pinned');
        var btn = open[i].querySelector('[aria-expanded]');
        if (btn) btn.setAttribute('aria-expanded', 'false');
      }
    }

    Array.prototype.forEach.call(document.querySelectorAll('.dd'), function (wrap) {
      var btn = wrap.querySelector('button');
      if (!btn) return;

      var setOpen = function (open, pinned) {
        wrap.classList.toggle('open', !!open);
        wrap.classList.toggle('pinned', !!(open && pinned));
        btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      };
      var isOpen = function () { return wrap.classList.contains('open'); };

      btn.addEventListener('click', function (e) {
        e.preventDefault();
        if (!isOpen()) { setOpen(true, true); closeAll(wrap); return; }
        if (wrap.classList.contains('pinned') || e.detail === 0) { setOpen(false, false); return; }
        setOpen(true, true);
        closeAll(wrap);
      });

      btn.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') { setOpen(false, false); btn.focus(); }
      });

      if (window.matchMedia && window.matchMedia('(hover:hover) and (min-width:781px)').matches) {
        wrap.addEventListener('mouseenter', function () {
          if (isOpen()) return;
          setOpen(true, false);
          closeAll(wrap);
        });
        wrap.addEventListener('mouseleave', function () {
          if (!wrap.classList.contains('pinned')) setOpen(false, false);
        });
      }
    });

    document.addEventListener('click', function (e) {
      if (!e.target.closest || !e.target.closest('.dd')) closeAll(null);
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') closeAll(null);
    });

    /* Mark the current page inside the dropdown, whatever the language. */
    var here = window.location.pathname.split('/').pop() || 'index.html';
    Array.prototype.forEach.call(document.querySelectorAll('.ddmenu a'), function (a) {
      var href = (a.getAttribute('href') || '').split('?')[0].split('#')[0];
      if (href && href === here) {
        a.classList.add('ok');
        a.setAttribute('aria-current', 'page');
      }
    });
  }

  function buildSwitcher(current) {
    if (document.getElementById('sb-lang-select')) return;

    var select = document.createElement('select');
    select.id = 'sb-lang-select';
    select.className = 'sb-lang-select font-mono';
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

    var mount = document.getElementById('sb-lang-mount');
    if (mount) {
      var label = document.createElement('label');
      label.className = 'sb-lang-label font-mono';
      label.setAttribute('for', 'sb-lang-select');
      label.textContent = '🌐';
      label.setAttribute('aria-hidden', 'false');
      mount.appendChild(label);
      mount.appendChild(select);
      return;
    }

    /* Pages built before the header pass: keep a usable switcher anyway. */
    var bar = document.createElement('div');
    bar.id = 'sb-langbar';
    bar.className = 'sb-langbar font-mono';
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
    wireHeader();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
