/* SaverBites multi-language runtime.
 * Translates every page from the English source strings using the JSON
 * dictionaries in /i18n/<lang>.json. No build step and no network calls
 * beyond loading the one dictionary for the active language. */
(function () {
  'use strict';

  var LANGS = [
    { code: 'en', name: 'English', dir: 'ltr' },
    { code: 'es', name: 'Español', dir: 'ltr' },
    { code: 'fr', name: 'Français', dir: 'ltr' },
    { code: 'de', name: 'Deutsch', dir: 'ltr' },
    { code: 'pt', name: 'Português', dir: 'ltr' },
    { code: 'it', name: 'Italiano', dir: 'ltr' },
    { code: 'nl', name: 'Nederlands', dir: 'ltr' },
    { code: 'ja', name: '日本語', dir: 'ltr' },
    { code: 'ko', name: '한국어', dir: 'ltr' },
    { code: 'ar', name: 'العربية', dir: 'rtl' }
  ];

  var LABELS = {
    en: 'Language', es: 'Idioma', fr: 'Langue', de: 'Sprache', pt: 'Idioma',
    it: 'Lingua', nl: 'Taal', ja: '言語', ko: '언어', ar: 'اللغة'
  };

  var STORAGE_KEY = 'saverbites.lang';

  /* ---------- helpers ---------- */
  var scriptEl = document.currentScript;
  var ROOT = './';
  if (scriptEl && scriptEl.src) {
    ROOT = scriptEl.src.replace(/js\/[^/?#]+([?#].*)?$/, '');
  }

  function normalize(s) {
    return String(s).replace(/\s+/g, ' ').trim();
  }

  function isKnown(code) {
    for (var i = 0; i < LANGS.length; i++) {
      if (LANGS[i].code === code) return true;
    }
    return false;
  }

  function readStored() {
    try { return window.localStorage.getItem(STORAGE_KEY); } catch (e) { return null; }
  }

  function store(code) {
    try { window.localStorage.setItem(STORAGE_KEY, code); } catch (e) { /* private mode */ }
  }

  function detectLang() {
    var fromUrl = null;
    try {
      fromUrl = new URLSearchParams(window.location.search).get('lang');
    } catch (e) {
      var m = window.location.search.match(/[?&]lang=([a-zA-Z-]+)/);
      fromUrl = m ? m[1] : null;
    }
    if (fromUrl) {
      fromUrl = fromUrl.toLowerCase().split('-')[0];
      if (isKnown(fromUrl)) return { code: fromUrl, fromUrl: true };
    }
    var stored = readStored();
    if (stored && isKnown(stored)) return { code: stored, fromUrl: false };
    var nav = (navigator.language || navigator.userLanguage || 'en').toLowerCase().split('-')[0];
    if (nav !== 'en' && isKnown(nav)) return { code: nav, fromUrl: false };
    return { code: 'en', fromUrl: false };
  }

  function langDir(code) {
    for (var i = 0; i < LANGS.length; i++) {
      if (LANGS[i].code === code) return LANGS[i].dir;
    }
    return 'ltr';
  }

  /* ---------- URL handling ---------- */
  function withLang(href, code) {
    if (!href) return href;
    if (/^(https?:|mailto:|tel:|javascript:|#|data:)/i.test(href)) return href;
    var hash = '';
    var hIndex = href.indexOf('#');
    if (hIndex > -1) {
      hash = href.slice(hIndex);
      href = href.slice(0, hIndex);
    }
    var query = '';
    var qIndex = href.indexOf('?');
    if (qIndex > -1) {
      query = href.slice(qIndex + 1);
      href = href.slice(0, qIndex);
    }
    var parts = [];
    if (query) {
      query.split('&').forEach(function (pair) {
        if (!pair) return;
        if (pair.split('=')[0] !== 'lang') parts.push(pair);
      });
    }
    if (code !== 'en') parts.push('lang=' + code);
    var built = href;
    if (parts.length) built += '?' + parts.join('&');
    return built + hash;
  }

  var current = 'en';
  var dict = null;
  var observer = null;

  function rewriteLinks() {
    var links = document.querySelectorAll('a[href]');
    for (var i = 0; i < links.length; i++) {
      var href = links[i].getAttribute('href');
      var next = withLang(href, current);
      if (next !== href) links[i].setAttribute('href', next);
    }
  }

  /* ---------- text translation ---------- */
  function lookup(text) {
    if (!dict) return null;
    var key = normalize(text);
    if (!key) return null;
    if (Object.prototype.hasOwnProperty.call(dict, key)) {
      var value = dict[key];
      if (typeof value === 'string' && value.length) return value;
    }
    return null;
  }

  function translateTextNode(node) {
    var raw = node.nodeValue;
    if (!raw) return;
    var replacement = lookup(raw);
    if (replacement === null) return;
    var lead = raw.match(/^\s*/)[0];
    var tail = raw.match(/\s*$/)[0];
    node.nodeValue = lead + replacement + tail;
  }

  var SKIP_TAGS = {
    SCRIPT: 1, STYLE: 1, NOSCRIPT: 1, TEXTAREA: 1, CODE: 1, PRE: 1, OPTION: 1
  };

  function translateTree(start) {
    if (!dict || !start) return;
    var walker = document.createTreeWalker(start, NodeFilter.SHOW_TEXT, {
      acceptNode: function (node) {
        var parent = node.parentNode;
        if (!parent || SKIP_TAGS[parent.nodeName]) return NodeFilter.FILTER_REJECT;
        if (parent.closest && parent.closest('#sb-langbar')) return NodeFilter.FILTER_REJECT;
        var text = node.nodeValue;
        if (!text || !text.trim()) return NodeFilter.FILTER_REJECT;
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    var nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach(translateTextNode);
  }

  function translateAttributes(start) {
    if (!dict || !start) return;
    var elements = start.querySelectorAll('[title],[alt],[placeholder],[aria-label]');
    for (var i = 0; i < elements.length; i++) {
      var el = elements[i];
      ['title', 'alt', 'placeholder', 'aria-label'].forEach(function (attr) {
        var value = el.getAttribute(attr);
        if (!value) return;
        var replacement = lookup(value);
        if (replacement !== null) el.setAttribute(attr, replacement);
      });
    }
  }

  function translateMeta() {
    if (!dict) return;
    var titleText = document.title;
    var titleReplacement = lookup(titleText);
    if (titleReplacement !== null) {
      document.title = titleReplacement;
      var ogTitle = document.querySelector('meta[property="og:title"]');
      if (ogTitle) ogTitle.setAttribute('content', titleReplacement);
      var twTitle = document.querySelector('meta[name="twitter:title"]');
      if (twTitle) twTitle.setAttribute('content', titleReplacement);
    }
    var metas = document.querySelectorAll(
      'meta[name="description"],meta[property="og:description"],meta[name="twitter:description"]'
    );
    for (var i = 0; i < metas.length; i++) {
      var content = metas[i].getAttribute('content');
      if (!content) continue;
      var replacement = lookup(content);
      if (replacement !== null) metas[i].setAttribute('content', replacement);
    }
  }

  /* ---------- structured data ---------- */
  var LD_TRANSLATABLE = { name: 1, description: 1, headline: 1, alternateName: 1, articleSection: 1 };

  function translateLdValue(key, value) {
    if (typeof value === 'string') {
      if (key === 'inLanguage') return current;
      var replacement = lookup(value);
      return replacement === null ? value : replacement;
    }
    return value;
  }

  function walkLd(node) {
    if (Array.isArray(node)) {
      for (var i = 0; i < node.length; i++) node[i] = walkLd(node[i]);
      return node;
    }
    if (node && typeof node === 'object') {
      Object.keys(node).forEach(function (key) {
        var value = node[key];
        if (typeof value === 'string') {
          if (LD_TRANSLATABLE[key] || key === 'inLanguage') {
            node[key] = translateLdValue(key, value);
          }
        } else if (key === 'recipeInstructions') {
          node[key] = walkInstructions(value);
        } else if (key === 'recipeIngredient' && Array.isArray(value)) {
          node[key] = value.map(function (item) {
            var replacement = typeof item === 'string' ? lookup(item) : null;
            return replacement === null ? item : replacement;
          });
        } else if (value && typeof value === 'object') {
          node[key] = walkLd(value);
        }
      });
      return node;
    }
    return node;
  }

  function walkInstructions(value) {
    if (typeof value === 'string') {
      var replacement = lookup(value);
      return replacement === null ? value : replacement;
    }
    if (Array.isArray(value)) {
      return value.map(walkInstructions);
    }
    if (value && typeof value === 'object') {
      Object.keys(value).forEach(function (key) {
        if (typeof value[key] === 'string') {
          if (key === 'text' || key === 'name' || LD_TRANSLATABLE[key]) {
            var replacement = lookup(value[key]);
            if (replacement !== null) value[key] = replacement;
          }
        } else if (value[key] && typeof value[key] === 'object') {
          value[key] = walkInstructions(value[key]);
        }
      });
      return value;
    }
    return value;
  }

  function translateJsonLd() {
    if (!dict) return;
    var scripts = document.querySelectorAll('script[type="application/ld+json"]');
    for (var i = 0; i < scripts.length; i++) {
      var text = scripts[i].textContent;
      if (!text || !text.trim()) continue;
      try {
        var data = JSON.parse(text);
        data = walkLd(data);
        scripts[i].textContent = JSON.stringify(data);
      } catch (e) { /* leave malformed blocks untouched */ }
    }
  }

  /* ---------- document language metadata ---------- */
  function applyDocumentLang(code) {
    var dir = langDir(code);
    document.documentElement.setAttribute('lang', code);
    document.documentElement.setAttribute('dir', dir);
    var body = document.body;
    if (body) {
      body.style.textAlign = dir === 'rtl' ? 'right' : '';
    }

    var canonical = document.querySelector('link[rel="canonical"]');
    if (canonical) {
      var base = canonical.getAttribute('href').split('?')[0];
      canonical.setAttribute('href', code === 'en' ? base : base + '?lang=' + code);
    }

    var host = document.querySelectorAll('link[data-sb-hreflang]');
    for (var i = 0; i < host.length; i++) host[i].parentNode.removeChild(host[i]);
    var canonicalEl = document.querySelector('link[rel="canonical"]');
    var pageUrl = canonicalEl ? canonicalEl.getAttribute('href').split('?')[0] : window.location.href.split('?')[0].split('#')[0];
    LANGS.forEach(function (lang) {
      var link = document.createElement('link');
      link.setAttribute('rel', 'alternate');
      link.setAttribute('hreflang', lang.code);
      link.setAttribute('href', lang.code === 'en' ? pageUrl : pageUrl + '?lang=' + lang.code);
      link.setAttribute('data-sb-hreflang', '1');
      document.head.appendChild(link);
    });
    var xDefault = document.createElement('link');
    xDefault.setAttribute('rel', 'alternate');
    xDefault.setAttribute('hreflang', 'x-default');
    xDefault.setAttribute('href', pageUrl);
    xDefault.setAttribute('data-sb-hreflang', '1');
    document.head.appendChild(xDefault);
  }

  /* ---------- right-to-left styling ---------- */
  function injectRtlStyles() {
    if (document.getElementById('sb-rtl-style')) return;
    var style = document.createElement('style');
    style.id = 'sb-rtl-style';
    style.textContent =
      'html[dir="rtl"] body{direction:rtl;text-align:right}' +
      'html[dir="rtl"] .header-container,html[dir="rtl"] .nav,html[dir="rtl"] .receipt-line,' +
      'html[dir="rtl"] .mini-row,html[dir="rtl"] .ledger-total-row{flex-direction:row-reverse}' +
      'html[dir="rtl"] .audit-table th,html[dir="rtl"] .audit-table td{text-align:right}' +
      'html[dir="rtl"] .post-wrap ul,html[dir="rtl"] .protocol-list{padding-right:20px;padding-left:0}' +
      'html[dir="rtl"] .step-num{margin-right:0;margin-left:10px}' +
      'html[dir="rtl"] .card-title-link,html[dir="rtl"] .post-wrap{text-align:right}' +
      'html[dir="rtl"] #sb-langbar{justify-content:flex-start}';
    document.head.appendChild(style);
  }

  /* ---------- language switcher ---------- */
  function buildSwitcher() {
    if (document.getElementById('sb-langbar')) return;
    var bar = document.createElement('div');
    bar.id = 'sb-langbar';
    bar.className = 'sb-langbar font-mono';

    var label = document.createElement('label');
    label.setAttribute('for', 'sb-lang-select');
    label.className = 'sb-langbar-label';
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
      var code = select.value;
      if (!isKnown(code)) return;
      store(code);
      var url = new URL(window.location.href);
      if (code === 'en') {
        url.searchParams.delete('lang');
      } else {
        url.searchParams.set('lang', code);
      }
      window.location.href = url.toString();
    });

    bar.appendChild(label);
    bar.appendChild(select);
    var header = document.querySelector('.site-header');
    if (header && header.parentNode) {
      header.parentNode.insertBefore(bar, header);
    } else {
      document.body.insertBefore(bar, document.body.firstChild);
    }
    injectRtlStyles();
  }

  function ensureSwitcherVisible() {
    if (document.body) {
      buildSwitcher();
      applyDocumentLang(current);
    }
  }

  /* ---------- boot ---------- */
  function translateDocument() {
    if (!dict) return;
    translateTree(document.body);
    translateAttributes(document.body);
    translateMeta();
    translateJsonLd();
  }

  function boot() {
    var detected = detectLang();
    current = detected.code;
    if (detected.fromUrl) store(current);
    ensureSwitcherVisible();

    if (current === 'en') {
      rewriteLinks();
      return;
    }

    var request = fetch(ROOT + 'i18n/' + current + '.json', { cache: 'no-cache' });
    request
      .then(function (response) {
        if (!response.ok) throw new Error('dictionary unavailable');
        return response.json();
      })
      .then(function (data) {
        dict = data;
        translateDocument();
        rewriteLinks();
        watchForNewContent();
      })
      .catch(function () {
        dict = null;
        rewriteLinks();
      });
  }

  function watchForNewContent() {
    if (observer || !window.MutationObserver) return;
    var target = document.getElementById('daily-picks-grid') || document.body;
    observer = new MutationObserver(function () {
      translateTree(target);
      translateAttributes(target);
      rewriteLinks();
    });
    observer.observe(target, { childList: true, subtree: true });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
