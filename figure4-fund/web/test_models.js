"use strict";

const fs = require("fs");
const path = require("path");
const models = require("./models.js");

function parseCsv(filename) {
  const lines = fs.readFileSync(filename, "utf8").trim().split(/\r?\n/);
  const fields = lines[0].split(",");
  return lines.slice(1).map(line => {
    const values = line.split(",");
    return Object.fromEntries(fields.map((field, idx) => [field, values[idx]]));
  });
}

function close(actual, expected, tol, label) {
  if (Math.abs(actual - expected) > tol) {
    throw new Error(`${label}: got ${actual}, expected ${expected}`);
  }
}

const root = path.resolve(__dirname, "..");
const rowsCsv = parseCsv(path.join(root, "final", "results.csv"));
const byKey = Object.fromEntries(models.SCENARIOS.map(s => [s.label, s]));

const variantOpts = {
  capped_20_indexed: { reserveCap: 0.20 },
  capped_20_fixed1: { reserveCap: 0.20, fixedTax: 0.01 },
  capped_20_dil1: { reserveCap: 0.20, ordinaryDilution: 0.01 },
  capped_20_perm_shield: { reserveCap: 0.20, offset: "perm" },
  passthrough_0: { reserveCap: 0.0 },
  capped_40: { reserveCap: 0.40 },
  uncapped: { reserveCap: null }
};

const groups = new Map();
for (const row of rowsCsv) {
  const k = `${row.variant}||${row.scenario}`;
  if (!groups.has(k)) groups.set(k, []);
  groups.get(k).push(row);
}

for (const [k, goldenRows] of groups.entries()) {
  const [variant, scenLabel] = k.split("||");
  const res = models.simulate(byKey[scenLabel], variantOpts[variant]);
  for (const g of goldenRows) {
    const actual = res.rows[Number(g.year) - 1];
    close(actual.stake, Number(g.stake), 1e-9, `${k} y${g.year} stake`);
    close(actual.cash, Number(g.cash), 1e-5, `${k} y${g.year} cash`);
    close(actual.equityGrant, Number(g.equity_grant), 1e-9, `${k} y${g.year} equityGrant`);
    close(actual.grantNav, Number(g.grant_nav), 1e-5, `${k} y${g.year} grantNav`);
    close(actual.grantDcf, Number(g.grant_dcf), 1e-5, `${k} y${g.year} grantDcf`);
  }
  close(res.dcfMarkdown, Number(goldenRows[0].dcf_markdown), 1e-9, `${k} dcf_markdown`);
  const expectedCap = goldenRows[0].cap_year === "" ? null : Number(goldenRows[0].cap_year);
  if (res.capYear !== expectedCap) {
    throw new Error(`${k} capYear: got ${res.capYear}, expected ${expectedCap}`);
  }
}

const strong1 = models.simulate(byKey["strong AI"], { base: 1.0 });
const strong15 = models.simulate(byKey["strong AI"], { base: 1.5 });
close(
  strong15.rows[49].grantNav,
  strong1.rows[49].grantNav * 1.5,
  1e-5,
  "base=1.5 scales grantNav proportionally"
);

console.log(`JS golden tests passed across ${groups.size} scenario/variant series (${rowsCsv.length} annual rows)`);
