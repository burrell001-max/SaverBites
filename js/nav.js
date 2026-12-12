/* SaverBites header navigation.
 * Two menus need help from script:
 *   1. The "Recipes" dropdown (#sb-recipesbtn / #sb-recipesmenu).
 *   2. The phone "Menu" button (#sb-navtog / #sb-nav), shown below 780px.
 * The CSS does the showing and hiding: .dd.open .ddmenu and .nav.open.
 * This file only adds and removes those classes, and keeps aria-expanded true
 * and false to match. No text is changed, so it works in every language.
 *
 * The menu box starts a few pixels below the button (css/style.css:
 * top:calc(100% + 8px)), so a pointer that moves from the button down to the
 * menu leaves the .dd wrapper on the way. A mouseleave there must not close the
 * menu at once, or the items can never be reached. The close waits 160ms and is
 * cancelled as soon as the pointer is back over the button or the menu. */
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

    /* The pending hover close, so a pointer that comes back can cancel it. */
    var closeTimer = null;

    function cancelClose() {
      if (closeTimer) {
        clearTimeout(closeTimer);
        closeTimer = null;
      }
    }

    function closeAfterPointerLeaves() {
      cancelClose();
      closeTimer = setTimeout(function () {
        closeTimer = null;
        byHover = false;
        setDropdown(false);
      }, 160);
    }

    if (ddBtn && ddWrap) {
      ddBtn.addEventListener('click', function (e) {
        e.preventDefault();
        cancelClose();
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

      /* On a desktop screen, opening on hover matches the pointer. A touch
         pointer is ignored here, so a tap only ever toggles the menu. */
      var wide = window.matchMedia('(hover:hover) and (min-width:781px)');
      var enterEvent = window.PointerEvent ? 'pointerenter' : 'mouseenter';
      var leaveEvent = window.PointerEvent ? 'pointerleave' : 'mouseleave';

      function fromMouse(e) {
        return !e.pointerType || e.pointerType === 'mouse';
      }

      ddWrap.addEventListener(enterEvent, function (e) {
        if (!fromMouse(e) || !wide.matches) return;
        cancelClose();
        if (!dropdownOpen()) {
          byHover = true;
          setDropdown(true);
        }
      });

      ddWrap.addEventListener(leaveEvent, function (e) {
        if (!fromMouse(e) || !wide.matches) return;
        closeAfterPointerLeaves();
      });

      /* Tabbing out of the menu closes it. */
      ddWrap.addEventListener('focusout', function (e) {
        if (!dropdownOpen()) return;
        var next = e.relatedTarget;
        if (!next || ddWrap.contains(next)) return;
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
      cancelClose();
      setDropdown(false);
    });

    document.addEventListener('keydown', function (e) {
      if (e.key !== 'Escape') return;
      if (dropdownOpen()) {
        cancelClose();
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
