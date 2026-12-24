/* Price Tracker: renders prices.json into the sortable, searchable table.
   No dependencies. Unit costs come straight from the recipe ledgers; nothing
   is rounded up, averaged or presented as a current quote. */
(function () {
  "use strict";

  var script = document.currentScript;
  if (!script) return;

  var root = new URL("../", script.src);           // site root, whatever the depth
  var dataUrl = new URL("../prices.json", script.src);
  var pageLang = (document.documentElement.lang || "en").toLowerCase().split("-")[0];
  var L = {
    en: { est: "Estimate", src: "from recipe ledger, not a store price", none: "estimates only — no store check date recorded" },
    de: { est: "Schätzung", src: "aus dem Rezeptbuch, kein Ladenpreis", none: "nur Schätzungen – kein Datum der Ladenprüfung" },
    es: { est: "Estimación", src: "del libro de recetas, no es precio de tienda", none: "solo estimaciones: sin fecha de comprobación en tienda" },
    fr: { est: "Estimation", src: "du carnet de recettes, pas un prix en magasin", none: "estimations uniquement — aucune date de vérification en magasin" },
    it: { est: "Stima", src: "dal ricettario, non è un prezzo di negozio", none: "solo stime — nessuna data di verifica in negozio" },
    pt: { est: "Estimativa", src: "do livro de receitas, não é preço de loja", none: "apenas estimativas — sem data de verificação em loja" },
    nl: { est: "Schatting", src: "uit het receptenboek, geen winkelprijs", none: "alleen schattingen — geen datum van winkelcontrole" },
    ja: { est: "推定値", src: "レシピの台帳による推定で、店頭価格ではありません", none: "推定値のみ — 店頭確認日は未記録" },
    ko: { est: "추정치", src: "레시피 원가표 기준이며 매장 가격이 아닙니다", none: "추정치만 제공 — 매장 확인 날짜 없음" },
    ar: { est: "تقدير", src: "من سجل الوصفات وليس سعر متجر", none: "تقديرات فقط — لا يوجد تاريخ تحقق من المتجر" }
  };
  var TX = L[pageLang] || L.en;

  var state = { items: [], sort: "name", dir: "asc", query: "" };

  function money(value, maxDp) {
    var dp = maxDp === undefined ? 4 : maxDp;
    var fixed = Number(value).toFixed(dp);
    if (dp > 2) fixed = fixed.replace(/(\.\d*?)0+$/, "$1").replace(/\.$/, "");
    return "$" + fixed;
  }

  function perCommonUnit(item) {
    if (item.unitCost === null || item.unitCost === undefined) return "—";
    if (item.unit === "g") {
      return "≈ " + money(item.unitCost * 453.592, 2) + " / lb";
    }
    if (item.unit === "ml") {
      return "≈ " + money(item.unitCost * 1000, 2) + " / litre";
    }
    return money(item.unitCost, 2) + " each (" + money(item.unitCost * 12, 2) + " / dozen)";
  }

  function unitLabel(item) {
    if (item.unit === "g") return " / g";
    if (item.unit === "ml") return " / ml";
    return " / unit";
  }

  function unitCostCell(item) {
    if (item.conflicts && item.conflicts.length) {
      var values = item.conflicts
        .map(function (c) { return money(c.unitCost) + unitLabel(item); })
        .join(" · ");
      return '<span class="pt-money pt-conflict">varies</span>' +
        '<span class="pt-note">' + values + ' across audits</span>';
    }
    if (item.unitCost === null || item.unitCost === undefined) {
      return '<span class="pt-money">—</span><span class="pt-note">no per-unit price in the ledger</span>';
    }
    return '<span class="pt-money">' + money(item.unitCost) + unitLabel(item) + "</span>";
  }

  /* The date a row's price was first recorded, before any change exists. */
  function firstSeen(item) {
    var history = item.history || [];
    return history.length && history[0].date ? String(history[0].date) : null;
  }

  /* The date a human last re-checked the row; kept apart from the history so a
     confirmation is never read as a new price. */
  function lastChecked(item) {
    return item.lastConfirmed ? String(item.lastConfirmed) : null;
  }

  function checkedCell(item) {
    var dates = [];
    var first = firstSeen(item);
    var confirmed = lastChecked(item);
    if (first) dates.push("first seen " + first);
    if (confirmed) dates.push("last checked " + confirmed);
    var seen = dates.length ? '<span class="pt-note">' + dates.join(" · ") + "</span>" : "";
    if (!item.checked || item.checked === "TODO" || item.checked === "Estimate") {
      return '<span class="pt-conflict">' + TX.est + '</span>' +
        '<span class="pt-note">' + TX.src + '</span>' +
        (first ? '<span class="pt-note">first seen ' + first + "</span>" : "");
    }
    var store = (!item.store || item.store === "TODO") ? "store not yet recorded" : item.store;
    return item.checked + '<span class="pt-note">' + store + "</span>" + seen;
  }

  function pageLabel(slug) {
    return slug.replace(/\.html$/, "").replace(/-/g, " ").replace(/\b\w/g, function (c) {
      return c.toUpperCase();
    });
  }

  /* The id of the row that prices this ingredient on that page, when the
     provenance names one, so the audit opens at the row rather than its top. */
  function rowAnchor(item, slug) {
    var match = (item.provenance || []).filter(function (pair) {
      return pair.page === slug;
    })[0];
    return match && match.id ? "#" + match.id : "";
  }

  function recipeLinks(item) {
    var langPrefix = pageLang === "en" ? "" : pageLang + "/";
    var links = item.recipes.map(function (slug) {
      return '<a href="' + new URL(langPrefix + slug, root).href + rowAnchor(item, slug) +
        '">' + pageLabel(slug) + "</a>";
    });
    return links.join(", ") + ' <span>(' + item.recipes.length + ")</span>";
  }

  /* Which ledger row the figure came from, and the page printing it, linked to
     that row's own id so the audit opens at the row rather than its top. An
     English audit prints the row exactly as quoted; a translated one renames it,
     so there the note points at the English audit where the label can be read. */
  function provenanceNote(item) {
    var english = pageLang === "en";
    var parts = (item.provenance || []).map(function (pair) {
      var href = new URL(pair.page, root).href + (pair.id ? "#" + pair.id : "");
      return "“" + pair.label + "” on <a href='" + href + "'>" +
        pageLabel(pair.page) + "</a>" + (english ? "" : " (English audit)");
    });
    return parts.length ? '<span class="pt-note">ledger: ' + parts.join(" · ") + "</span>" : "";
  }

  function trendOf(item) {
    var history = item.history || [];
    if (history.length < 2) return null;
    var first = history[0].unitCost;
    var last = history[history.length - 1].unitCost;
    if (!first) return null;
    return { pct: ((last - first) / first) * 100, history: history };
  }

  function sparkline(history) {
    var values = history.map(function (h) { return h.unitCost; });
    var min = Math.min.apply(null, values);
    var max = Math.max.apply(null, values);
    var span = max - min || 1;
    var w = 64, h = 22, pad = 2;
    var points = values.map(function (v, i) {
      var x = pad + (i * (w - pad * 2)) / (values.length - 1);
      var y = h - pad - ((v - min) / span) * (h - pad * 2);
      return x.toFixed(1) + "," + y.toFixed(1);
    }).join(" ");
    return '<svg class="pt-spark" viewBox="0 0 ' + w + " " + h + '" aria-hidden="true" focusable="false">' +
      '<polyline fill="none" stroke="#141312" stroke-width="1.5" points="' + points + '"/></svg>';
  }

  function trendCell(item) {
    var trend = trendOf(item);
    if (!trend) return "";
    var rising = trend.pct > 0.05;
    var falling = trend.pct < -0.05;
    var cls = rising ? "pt-up" : (falling ? "pt-down" : "pt-flat");
    var arrow = rising ? "▲" : (falling ? "▼" : "•");
    var pct = Math.abs(trend.pct).toFixed(1) + "%";
    return '<span class="pt-trend ' + cls + '">' + arrow + " " + pct + sparkline(trend.history) + "</span>";
  }

  function matches(item, query) {
    if (!query) return true;
    var haystack = [item.name, item.store || "", item.checked || ""]
      .concat(item.recipes || [])
      .concat(item.ledgerLabels || [])
      .join(" ")
      .toLowerCase();
    return haystack.indexOf(query) !== -1;
  }

  function sortValue(item, key) {
    if (key === "unitCost") {
      if (item.conflicts && item.conflicts.length) {
        return Math.max.apply(null, item.conflicts.map(function (c) { return c.unitCost; }));
      }
      return item.unitCost === null || item.unitCost === undefined ? -1 : item.unitCost;
    }
    if (key === "recipes") return (item.recipes || []).length;
    if (key === "checked") return (!item.checked || item.checked === "TODO" || item.checked === "Estimate") ? "zzz" : item.checked;
    if (key === "trend") {
      var trend = trendOf(item);
      return trend ? trend.pct : -Infinity;
    }
    if (key === "common") return item.unit || "";
    return (item.name || "").toLowerCase();
  }

  function render() {
    var body = document.getElementById("pt-rows");
    var query = state.query.trim().toLowerCase();
    var rows = state.items.filter(function (item) { return matches(item, query); });

    rows.sort(function (a, b) {
      var av = sortValue(a, state.sort);
      var bv = sortValue(b, state.sort);
      var result = av < bv ? -1 : (av > bv ? 1 : 0);
      return state.dir === "asc" ? result : -result;
    });

    document.getElementById("pt-result-count").textContent =
      rows.length + " of " + state.items.length + " ingredients";

    if (!rows.length) {
      body.innerHTML = '<tr><td colspan="6" class="pt-empty">No ingredient matches “' +
        query.replace(/[<>&]/g, "") + '”.</td></tr>';
      return;
    }

    body.innerHTML = rows.map(function (item) {
      return '<tr>' +
        '<td><span class="pt-name">' + item.name + "</span>" +
        (item.note ? '<span class="pt-note">' + item.note + "</span>" : "") + "</td>" +
        "<td>" + unitCostCell(item) + provenanceNote(item) + "</td>" +
        "<td>" + perCommonUnit(item) + "</td>" +
        "<td>" + checkedCell(item) + "</td>" +
        '<td class="pt-recipes">' + recipeLinks(item) + "</td>" +
        "<td>" + trendCell(item) + "</td>" +
        "</tr>";
    }).join("");
  }

  function wireSorting() {
    var headers = document.querySelectorAll("#pt-table th");
    Array.prototype.forEach.call(headers, function (th) {
      var button = th.querySelector("button");
      if (!button) return;
      button.addEventListener("click", function () {
        var key = button.getAttribute("data-sort");
        if (state.sort === key) {
          state.dir = state.dir === "asc" ? "desc" : "asc";
        } else {
          state.sort = key;
          state.dir = key === "unitCost" || key === "recipes" ? "desc" : "asc";
        }
        Array.prototype.forEach.call(headers, function (other) {
          other.setAttribute("aria-sort", "none");
        });
        th.setAttribute("aria-sort", state.dir === "asc" ? "ascending" : "descending");
        render();
      });
    });
  }

  function summary(items) {
    document.getElementById("pt-count-ingredients").textContent = items.length;
    var recipes = {};
    items.forEach(function (item) {
      (item.recipes || []).forEach(function (slug) { recipes[slug] = true; });
    });
    document.getElementById("pt-count-recipes").textContent = Object.keys(recipes).length;
    document.getElementById("pt-count-priced").textContent = items.filter(function (item) {
      return item.unitCost !== null && item.unitCost !== undefined;
    }).length;
    var changes = 0;
    var anyTrend = false;
    items.forEach(function (item) {
      var history = item.history || [];
      if (history.length > 1) {
        anyTrend = true;
        changes += history.length - 1;
      }
    });
    document.getElementById("pt-count-changes").textContent = changes;
    if (anyTrend) {
      var col = document.getElementById("pt-trend-col");
      col.hidden = false;
    }
  }

  function setUpdated(value) {
    var el = document.getElementById("pt-updated");
    if (!value || value === "TODO") {
      el.textContent = TX.none;
      return;
    }
    el.textContent = value;
  }

  /* Earliest date on record, so the page says when the price history begins,
     leaving a zero in the change column with nothing to explain it. */
  function trackingStart(items) {
    var dates = [];
    var rows = 0;
    items.forEach(function (item) {
      var history = item.history || [];
      if (!history.length) return;
      rows += 1;
      if (history[0] && history[0].date) dates.push(String(history[0].date));
    });
    if (!dates.length) return null;
    dates.sort();
    return { first: dates[0], rows: rows, total: items.length };
  }

  function setTrackingStart(items) {
    var start = trackingStart(items);
    var updated = document.getElementById("pt-updated");
    if (!start || !updated || !updated.parentNode) return;
    var el = document.getElementById("pt-began");
    if (!el) {
      el = document.createElement("p");
      el.className = "pt-updated";
      el.id = "pt-began";
      updated.parentNode.insertBefore(el, updated.nextSibling);
    }
    el.textContent = "Price history starts " + start.first + ": " + start.rows +
      " of " + start.total + " ingredients carry a dated observation, and a date is " +
      "added only when a ledger price changes.";
  }

  document.getElementById("pt-search").addEventListener("input", function (event) {
    state.query = event.target.value;
    render();
  });

  fetch(dataUrl)
    .then(function (response) {
      if (!response.ok) throw new Error("HTTP " + response.status);
      return response.json();
    })
    .then(function (data) {
      state.items = data.ingredients || [];
      setUpdated(data.lastUpdated);
      setTrackingStart(state.items);
      summary(state.items);
      wireSorting();
      render();
    })
    .catch(function (error) {
      document.getElementById("pt-updated").textContent = "unavailable";
      document.getElementById("pt-rows").innerHTML =
        '<tr><td colspan="6" class="pt-empty">Could not load prices.json (' +
        error.message + "). The file sits next to this page.</td></tr>";
    });
})();
