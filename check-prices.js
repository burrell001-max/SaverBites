#!/usr/bin/env node
/* Compares the unit costs printed in each recipe ledger with prices.json.
   Read-only: it never rewrites a page or the JSON.

       node check-prices.js
       node check-prices.js --verbose   (also list matching rows)

   Exits 1 when a ledger price, a recipe link or a covered label disagrees. */

"use strict";

const fs = require("fs");
const path = require("path");

const ROOT = __dirname;
const VERBOSE = process.argv.includes("--verbose");

const listed = ["index.html", "pasta.html", "onepot.html", "vegetarian.html"];

function readText(file) {
  return fs.readFileSync(path.join(ROOT, file), "utf8");
}

function ledgerRows(html) {
  const five = html.includes('data-sb-audit="5col"');
  const start = five ? html.indexOf('data-sb-audit="5col"') : html.indexOf("TOTAL COST");
  if (start === -1) return [];
  const tableStart = html.lastIndexOf("<table", start);
  const tableEnd = html.indexOf("</table>", start);
  if (tableStart === -1 || tableEnd === -1) return [];

  return (html.slice(tableStart, tableEnd).match(/<tr\b[\s\S]*?<\/tr>/g) || [])
    .map((row) => (row.match(/<t[dh]\b[^>]*>([\s\S]*?)<\/t[dh]>/g) || [])
      .map((cell) => cell.replace(/<[^>]+>/g, "").trim()))
    .filter((cells) => (five ? cells.length >= 5 && cells[4].includes("$") : cells.length >= 4 && cells[3].includes("$")))
    .map((cells) => ({
      label: cells[0],
      amount: five ? cells[2] : cells[1],
      unitCost: parseUnitCost(five ? cells[3] : cells[2]),
      total: parseTotal(five ? cells[4] : cells[3]),
    }))
    .filter((row) => row.label);
}

function parseUnitCost(text) {
  const match = /\$\s*([0-9]+(?:\.[0-9]+)?)\s*\/\s*(g|ml|unit|each)/i.exec(text);
  if (!match) return null;
  // The ledgers write "per unit" for a single item; prices.json says "each".
  const unit = match[2].toLowerCase() === "unit" ? "each" : match[2].toLowerCase();
  return { value: Number(match[1]), unit };
}

function parseTotal(text) {
  const match = /\$\s*([0-9]+(?:\.[0-9]+)?)/.exec(text);
  return match ? Number(match[1]) : null;
}

function money(value) {
  return "$" + Number(value).toFixed(6).replace(/0+$/, "").replace(/\.$/, "");
}

function main() {
  const data = JSON.parse(readText("prices.json"));
  const expected = new Map();

  for (const item of data.ingredients) {
    const labels = (item.ledgerLabels || []).slice();
    if (!labels.length && item.conflicts) {
      item.conflicts.forEach((conflict) => labels.push(...conflict.labels));
    }
    for (const label of labels) {
      if (expected.has(label)) {
        console.error(`prices.json maps "${label}" twice`);
        process.exitCode = 1;
        continue;
      }
      let value = item.unitCost;
      if (item.conflicts) {
        const conflict = item.conflicts.find((entry) => entry.labels.includes(label));
        value = conflict ? conflict.unitCost : null;
      }
      expected.set(label, { name: item.name, unit: item.unit, value, recipes: item.recipes || [], derived: item.derived || null });
    }
  }

  const files = fs.readdirSync(ROOT).filter((name) => name.endsWith(".html") && !listed.includes(name));
  const problems = [];
  const covered = new Set();
  let rowsChecked = 0;

  for (const file of files) {
    const rows = ledgerRows(readText(file));
    if (!rows.length) continue;

    for (const row of rows) {
      const entry = expected.get(row.label);
      if (!entry) {
        problems.push(`${file}: "${row.label}" is not in prices.json`);
        continue;
      }
      covered.add(row.label);

      // Some pantry rows print no per-unit price; prices.json derives the figure
      // from the line total divided by the quantity on that row (same rule as
      // tools/audit.py). A printed price on another page still gets compared.
      if (entry.derived && file === entry.derived.page && !row.unitCost) {
        const derived = entry.derived;
        rowsChecked += 1;
        const norm = (value) => String(value).replace(/\s+/g, " ").trim();
        if (norm(row.amount) !== norm(derived.amount)) {
          problems.push(`${file}: "${row.label}" amount is "${row.amount}", the derived figure was taken from "${derived.amount}"`);
          continue;
        }
        if (row.total === null || Math.abs(row.total - Number(derived.total)) > 1e-9) {
          problems.push(`${file}: "${row.label}" line total is ${row.total}, the derived figure was taken from ${derived.total}`);
          continue;
        }
        const quotient = row.total / Number(derived.quantity || 1);
        if (Math.abs(quotient - entry.value) > 5e-7) {
          problems.push(`${file}: "${row.label}" derived as ${money(derived.total)}/${derived.quantity} = ${money(quotient)}, prices.json says ${money(entry.value)}/${entry.unit}`);
          continue;
        }
        if (VERBOSE) {
          console.log(`ok   ${file}  ${row.label}  derived ${money(entry.value)}/${entry.unit}`);
        }
        continue;
      }

      const actual = row.unitCost;
      if (entry.value === null || entry.value === undefined) {
        if (actual) {
          problems.push(`${file}: "${row.label}" shows ${money(actual.value)}/${actual.unit} but prices.json records no per-unit price`);
        }
        continue;
      }
      rowsChecked += 1;
      if (!actual) {
        problems.push(`${file}: "${row.label}" has no per-unit price in the ledger, prices.json says ${money(entry.value)}/${entry.unit}`);
        continue;
      }
      if (Math.abs(actual.value - entry.value) > 1e-9) {
        problems.push(`${file}: "${row.label}" ledger ${money(actual.value)}/${actual.unit} vs prices.json ${money(entry.value)}/${entry.unit}`);
        continue;
      }
      if (actual.unit !== entry.unit) {
        problems.push(`${file}: "${row.label}" ledger unit "${actual.unit}" vs prices.json unit "${entry.unit}"`);
        continue;
      }
      if (!entry.recipes.includes(file)) {
        problems.push(`${file}: "${row.label}" matches prices.json but ${file} is missing from its recipes list`);
      }
      if (VERBOSE) {
        console.log(`ok   ${file}  ${row.label}  ${money(actual.value)}/${actual.unit}`);
      }
    }
  }

  for (const label of expected.keys()) {
    if (!covered.has(label)) problems.push(`prices.json: "${label}" matches no ledger row`);
  }

  if (problems.length) {
    console.error(`\n${problems.length} mismatch(es):`);
    problems.forEach((problem) => console.error("  " + problem));
    process.exitCode = 1;
    return;
  }

  console.log(`check-prices: ${rowsChecked} priced ledger rows match prices.json ` +
    `(${expected.size} ingredient lines, ${data.ingredients.length} entries). No changes made.`);
}

main();
