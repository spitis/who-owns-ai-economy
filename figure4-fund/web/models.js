(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.WhoOwnsAIFigure4 = api;
}(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  const YEARS = 50;
  const DCF_HORIZON = 400;
  const GDP0 = 32e12;
  const POP0 = 342e6;
  const POP_GROWTH = 0.004;
  const PAYOUT0_GDP_SHARE = 1.5 / 32.0;
  const LABOR_SHARE0 = 0.55;
  const LABOR_DECAY = 1.0 / 20.0;
  const WAGE_TO_PAYOUT = 0.5;
  const MCAP_GDP_MARK = (62.2 / 32.0) * 0.8;

  const SCENARIOS = [
    { key: "baseline", label: "baseline", growth: 0.018, discountRate: 0.055, laborFloor: 0.45 },
    { key: "moderate", label: "moderate AI", growth: 0.030, discountRate: 0.0625, laborFloor: 0.35 },
    { key: "strong", label: "strong AI", growth: 0.040, discountRate: 0.070, laborFloor: 0.30 }
  ];

  function simulate(scenario, opts) {
    const o = Object.assign({
      years: YEARS,
      base: 1.0,
      kappa: WAGE_TO_PAYOUT,
      taxCap: 0.04,
      reserveCap: 0.20,
      ordinaryDilution: 0.0,
      offset: "grand",
      fixedTax: null
    }, opts || {});

    const L = new Array(DCF_HORIZON + 1);
    const tau = new Array(DCF_HORIZON + 1);
    const eff = new Array(DCF_HORIZON + 1);
    const gdp = new Array(DCF_HORIZON + 1);
    const payout = new Array(DCF_HORIZON + 1);

    for (let t = 0; t <= DCF_HORIZON; t += 1) {
      L[t] = scenario.laborFloor + (LABOR_SHARE0 - scenario.laborFloor) * Math.exp(-t * LABOR_DECAY);
      const shift = Math.max(0.0, LABOR_SHARE0 - L[t]);
      tau[t] = o.fixedTax == null
        ? Math.min(0.01 + 0.03 * Math.pow(shift / 0.25, 1.5), o.taxCap)
        : o.fixedTax;
      eff[t] = t === 0 ? 0.0 : tau[t] * (1.0 - (0.1 + 2.0 * tau[t]));
      gdp[t] = GDP0 * Math.pow(1.0 + scenario.growth, t);
      payout[t] = (PAYOUT0_GDP_SHARE * o.base + o.kappa * (LABOR_SHARE0 - L[t])) * gdp[t];
    }

    const eTaxed = new Float64Array(DCF_HORIZON + 1);
    const eUntaxed = new Float64Array(DCF_HORIZON + 1);
    for (let t = DCF_HORIZON - 1; t >= 0; t -= 1) {
      eTaxed[t] = (payout[t + 1] + (1.0 - eff[t + 1]) * (1.0 - o.ordinaryDilution) * eTaxed[t + 1]) / (1.0 + scenario.discountRate);
      eUntaxed[t] = (payout[t + 1] + (1.0 - o.ordinaryDilution) * eUntaxed[t + 1]) / (1.0 + scenario.discountRate);
    }

    let q = 0.0;
    let capYear = null;
    const rows = [];
    for (let t = 1; t <= o.years; t += 1) {
      const rho = o.offset === "perm" ? 2.0 / 3.0
        : o.offset === "none" ? 1.0
        : 1.0 - (1.0 / 3.0) * Math.exp(-t / 25.0);
      const pop = POP0 * Math.pow(1.0 + POP_GROWTH, t);
      const cash = (q * payout[t]) / pop;
      const raw = (1.0 - eff[t]) * (1.0 - o.ordinaryDilution) * q + eff[t] * rho;
      const excess = o.reserveCap == null ? 0.0 : Math.max(0.0, raw - o.reserveCap);
      if (capYear === null && o.reserveCap != null && raw >= o.reserveCap) capYear = t;
      q = o.reserveCap == null ? raw : Math.min(raw, o.reserveCap);
      const nav = (excess * MCAP_GDP_MARK * o.base * gdp[t]) / pop;
      const dcf = (excess * eTaxed[t]) / pop;
      rows.push({
        year: t,
        stake: q,
        cash,
        equityGrant: excess,
        grantNav: nav,
        combinedTotal: cash + nav,
        grantDcf: dcf,
        combinedDcf: cash + dcf,
        statutoryRate: tau[t]
      });
    }

    return {
      rows,
      capYear,
      tau50: tau[o.years],
      dcfMarkdown: 1.0 - eTaxed[0] / eUntaxed[0]
    };
  }

  function crossingYear(rows, level) {
    let prevY = 0.0;
    let prevV = 0.0;
    for (const row of rows) {
      if (prevV < level && level <= row.combinedTotal) {
        return prevY + (level - prevV) / (row.combinedTotal - prevV);
      }
      prevY = row.year;
      prevV = row.combinedTotal;
    }
    return null;
  }

  return { YEARS, DCF_HORIZON, MCAP_GDP_MARK, SCENARIOS, simulate, crossingYear };
}));
