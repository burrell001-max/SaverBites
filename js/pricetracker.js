/* Price Tracker: renders prices.json into the sortable, searchable table.
   No dependencies. Unit costs come straight from the recipe ledgers; nothing
   is rounded up, averaged or presented as a current quote. No store checks
   were made, so no store-check dates are shown. */
(function () {
  "use strict";

  var script = document.currentScript;
  if (!script) return;

  var root = new URL("../", script.src);           // site root, whatever the depth
  var dataUrl = new URL("../prices.json", script.src);
  var pageLang = (document.documentElement.lang || "en").toLowerCase().split("-")[0];
  var L = {
    en: { est: "Estimate", src: "from recipe ledger, not a store price" },
    de: { est: "Schätzung", src: "aus dem Rezeptbuch, kein Ladenpreis" },
    es: { est: "Estimación", src: "del libro de recetas, no es precio de tienda" },
    fr: { est: "Estimation", src: "du carnet de recettes, pas un prix en magasin" },
    it: { est: "Stima", src: "dal ricettario, non è un prezzo di negozio" },
    pt: { est: "Estimativa", src: "do livro de receitas, não é preço de loja" },
    nl: { est: "Schatting", src: "uit het receptenboek, geen winkelprijs" },
    ja: { est: "推定値", src: "レシピの台帳による推定で、店頭価格ではありません" },
    ko: { est: "추정치", src: "레시피 원가표 기준이며 매장 가격이 아닙니다" },
    ar: { est: "تقدير", src: "من سجل الوصفات وليس سعر متجر" }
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
        '<span class="pt-note">' + values + ' across estimates</span>';
    }
    if (item.unitCost === null || item.unitCost === undefined) {
      return '<span class="pt-money">—</span><span class="pt-note">no per-unit price in the ledger</span>';
    }
    return '<span class="pt-money">' + money(item.unitCost) + unitLabel(item) + "</span>";
  }

  function statusCell() {
    return '<span class="pt-conflict">' + TX.est + '</span>' +
      '<span class="pt-note">' + TX.src + "</span>";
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
     English recipe prints the row exactly as quoted; a translated one renames
     it, so there the note points at the English page where the label can be read. */
  function provenanceNote(item) {
    var english = pageLang === "en";
    var parts = (item.provenance || []).map(function (pair) {
      var href = new URL(pair.page, root).href + (pair.id ? "#" + pair.id : "");
      return "“" + pair.label + "” on <a href='" + href + "'>" +
        pageLabel(pair.page) + "</a>" + (english ? "" : " (English audit)");
    });
    return parts.length ? '<span class="pt-note">ledger: ' + parts.join(" · ") + "</span>" : "";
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
    if (key === "checked") return item.checked || "";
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
      body.innerHTML = '<tr><td colspan="5" class="pt-empty">No ingredient matches “' +
        query.replace(/[<>&]/g, "") + "”.</td></tr>";
      return;
    }

    body.innerHTML = rows.map(function (item) {
      return "<tr>" +
        '<td><span class="pt-name">' + item.name + "</span>" +
        (item.note ? '<span class="pt-note">' + item.note + "</span>" : "") + "</td>" +
        "<td>" + unitCostCell(item) + provenanceNote(item) + "</td>" +
        "<td>" + perCommonUnit(item) + "</td>" +
        "<td>" + statusCell(item) + "</td>" +
        '<td class="pt-recipes">' + recipeLinks(item) + "</td>" +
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
      summary(state.items);
      wireSorting();
      render();
    })
    .catch(function (error) {
      document.getElementById("pt-rows").innerHTML =
        '<tr><td colspan="5" class="pt-empty">Could not load prices.json (' +
        error.message + "). The file sits next to this page.</td></tr>";
    });
})();
