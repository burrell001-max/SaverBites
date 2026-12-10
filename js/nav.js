/* SaverBites header navigation.
 * Two menus need help from script:
 *   1. The "Recipes" dropdown (#sb-recipesbtn / #sb-recipesmenu).
 *   2. The phone "Menu" button (#sb-navtog / #sb-nav), shown below 780px.
 * The CSS does the showing and hiding: .dd.open .ddmenu and .nav.open.
 * This file only adds and removes those classes, and keeps aria-expanded true
 * and false to match. No text is changed, so it works in every language. */
(function () {
  'use strict';

  function boot() {
    var ddWrap = null;
    var ddBtn = document.getElementById('sb-recipesbtn');
    var ddMenu = document.getElementById('sb-recipesmenu');
    if (ddBtn && ddMenu) {
      ddWrap = ddBtn.closest ? ddBtn.closest('.dd') : ddBtn.parentNode;
    }

    var navTog = document.getElementById('sb-navtog');
    var nav = document.getElementById('sb-nav');

    function setDropdown(open) {
      if (!ddWrap || !ddBtn) return;
      ddWrap.classList.toggle('open', open);
      ddBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    }

    function dropdownOpen() {
      return !!(ddWrap && ddWrap.classList.contains('open'));
    }

    function setNav(open) {
      if (!nav || !navTog) return;
      nav.classList.toggle('open', open);
      navTog.setAttribute('aria-expanded', open ? 'true' : 'false');
    }

    /* True while the menu is open only because the pointer is over it. */
    var byHover = false;

    if (ddBtn && ddWrap) {
      ddBtn.addEventListener('click', function (e) {
        e.preventDefault();
        if (!dropdownOpen()) {
          byHover = false;
          setDropdown(true);
          return;
        }
        /* A hover already opened it, so the first click holds it open. */
        if (byHover) {
          byHover = false;
          return;
        }
        setDropdown(false);
      });

      /* On a desktop screen, opening on hover matches the pointer. */
      var wide = window.matchMedia('(hover:hover) and (min-width:781px)');
      ddWrap.addEventListener('mouseenter', function () {
        if (!wide.matches) return;
        if (!dropdownOpen()) {
          byHover = true;
          setDropdown(true);
        }
      });
      ddWrap.addEventListener('mouseleave', function () {
        if (!wide.matches) return;
        byHover = false;
        setDropdown(false);
      });
    }

    if (navTog && nav) {
      navTog.addEventListener('click', function (e) {
        e.preventDefault();
        var open = !nav.classList.contains('open');
        setNav(open);
        if (!open) setDropdown(false);
      });
    }

    /* A click outside the dropdown closes it. */
    document.addEventListener('click', function (e) {
      if (!dropdownOpen()) return;
      if (ddWrap && ddWrap.contains(e.target)) return;
      setDropdown(false);
    });

    document.addEventListener('keydown', function (e) {
      if (e.key !== 'Escape') return;
      if (dropdownOpen()) {
        setDropdown(false);
        if (ddBtn) ddBtn.focus();
      }
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
