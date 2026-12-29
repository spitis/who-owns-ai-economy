#!/usr/bin/env python3
"""Capped-fund ownership ledger, valuation marks, and CLI report for Figure 4.

The revised essay models a 20%-capped public fund that retains net collected
shares until reaching its ownership cap, pays out its proportional share of
corporate cash payouts (dividends and proportional participation in ordinary
buybacks) from opening ownership each year, and distributes any surplus shares
collected above the cap to citizens in kind.

Headline share-grant values use an illustrative conservative mark holding
covered market value at (62.2 / 32) * 0.8 = 1.555 times GDP. A discounted
cash flow (DCF) valuation of covered equity is computed alongside it as a
sensitivity.

Run ``python3 figure4.py`` for the numerical report (including alternative
post-cap rules). Add ``--render`` to write ``final/results.csv`` and the light
and dark SVG/PNG assets for Figure 4.
"""

from __future__ import annotations

import csv
import math
from pathlib import Path
import sys


YEARS = 50
DCF_HORIZON = 400

# Opening values in real 2026 dollars (matching the interactive browser model).
GDP0 = 32e12
POP0 = 342e6
POP_GROWTH = 0.004
PAYOUT0_GDP_SHARE = 1.5 / 32.0
LABOR_SHARE0 = 0.55
LABOR_DECAY = 1.0 / 20.0
WAGE_TO_PAYOUT = 0.5
MCAP_GDP_MARK = (62.2 / 32.0) * 0.8  # 1.555x GDP post-markdown mark

TAX_FLOOR = 0.01
TAX_CEILING = 0.04
DEFAULT_RESERVE_CAP = 0.20

SCENARIOS = (
    dict(key="baseline", label="baseline", growth=0.018,
         discount_rate=0.055, labor_floor=0.45),
    dict(key="moderate", label="moderate AI", growth=0.030,
         discount_rate=0.0625, labor_floor=0.35),
    dict(key="strong", label="strong AI", growth=0.040,
         discount_rate=0.070, labor_floor=0.30),
)


def labor_share(year: int, floor: float) -> float:
    return floor + (LABOR_SHARE0 - floor) * math.exp(-year * LABOR_DECAY)


def statutory_tax_rate(
    labor: float, tax_cap: float = TAX_CEILING, fixed_tax: float | None = None
) -> float:
    if fixed_tax is not None:
        return fixed_tax
    shift = max(0.0, LABOR_SHARE0 - labor)
    return min(TAX_FLOOR + 0.03 * (shift / 0.25) ** 1.5, tax_cap)


def retirement_routing(year: int, offset: str = "grand") -> float:
    if offset == "perm":
        return 2.0 / 3.0
    if offset == "none":
        return 1.0
    if offset == "grand":
        return 1.0 - (1.0 / 3.0) * math.exp(-year / 25.0)
    raise ValueError(f"Unknown retirement offset mode: {offset}")


def simulate(
    scenario: dict,
    *,
    years: int = YEARS,
    base: float = 1.0,
    kappa: float = WAGE_TO_PAYOUT,
    tax_cap: float = TAX_CEILING,
    reserve_cap: float | None = DEFAULT_RESERVE_CAP,
    ordinary_dilution: float = 0.0,
    offset: str = "grand",
    fixed_tax: float | None = None,
) -> dict:
    """Run the 50-year capped-fund ownership ledger and DCF valuation sensitivity."""
    floor = scenario["labor_floor"]
    g = scenario["growth"]
    r = scenario["discount_rate"]

    L = [0.0] * (DCF_HORIZON + 1)
    tau = [0.0] * (DCF_HORIZON + 1)
    eff = [0.0] * (DCF_HORIZON + 1)
    gdp = [0.0] * (DCF_HORIZON + 1)
    payout = [0.0] * (DCF_HORIZON + 1)

    for t in range(DCF_HORIZON + 1):
        L[t] = labor_share(t, floor)
        tau[t] = statutory_tax_rate(L[t], tax_cap=tax_cap, fixed_tax=fixed_tax)
        eff[t] = 0.0 if t == 0 else tau[t] * (1.0 - (0.1 + 2.0 * tau[t]))
        gdp[t] = GDP0 * (1.0 + g) ** t
        payout[t] = (PAYOUT0_GDP_SHARE * base + kappa * (LABOR_SHARE0 - L[t])) * gdp[t]

    # Backward DCF valuation for taxed and untaxed counterfactual paths
    e_taxed = [0.0] * (DCF_HORIZON + 1)
    e_untaxed = [0.0] * (DCF_HORIZON + 1)
    for t in range(DCF_HORIZON - 1, -1, -1):
        e_taxed[t] = (
            payout[t + 1]
            + (1.0 - eff[t + 1]) * (1.0 - ordinary_dilution) * e_taxed[t + 1]
        ) / (1.0 + r)
        e_untaxed[t] = (
            payout[t + 1] + (1.0 - ordinary_dilution) * e_untaxed[t + 1]
        ) / (1.0 + r)

    q = 0.0
    cap_year: int | None = None
    rows: list[dict] = []
    for t in range(1, years + 1):
        rho = retirement_routing(t, offset)
        pop = POP0 * (1.0 + POP_GROWTH) ** t
        cash = (q * payout[t]) / pop
        raw = (1.0 - eff[t]) * (1.0 - ordinary_dilution) * q + eff[t] * rho
        excess = 0.0 if reserve_cap is None else max(0.0, raw - reserve_cap)
        if cap_year is None and reserve_cap is not None and raw >= reserve_cap:
            cap_year = t
        q = raw if reserve_cap is None else min(raw, reserve_cap)
        nav = (excess * MCAP_GDP_MARK * base * gdp[t]) / pop
        dcf = (excess * e_taxed[t]) / pop
        rows.append(
            dict(
                year=t,
                labor_share=L[t],
                gdp=gdp[t],
                population=pop,
                corporate_payout=payout[t],
                statutory_rate=tau[t],
                effective_rate=eff[t],
                routing=rho,
                stake=q,
                cash=cash,
                equity_grant=excess,
                grant_nav=nav,
                combined_total=cash + nav,
                grant_dcf=dcf,
                combined_dcf=cash + dcf,
            )
        )

    markdown = 1.0 - e_taxed[0] / e_untaxed[0]
    return dict(
        rows=rows,
        cap_year=cap_year,
        tau50=tau[years],
        dcf_markdown=markdown,
    )


def crossing_year(rows: list[dict], level: float, key: str = "combined_total") -> float | None:
    prev_y, prev_v = 0.0, 0.0
    for row in rows:
        val = row[key]
        if prev_v < level <= val:
            return prev_y + (level - prev_v) / (val - prev_v)
        prev_y, prev_v = float(row["year"]), val
    return None


def write_results_csv(out_path: Path) -> None:
    configs = [
        ("capped_20_indexed", s, dict(reserve_cap=0.20)) for s in SCENARIOS
    ] + [
        ("capped_20_fixed1", SCENARIOS[2], dict(reserve_cap=0.20, fixed_tax=0.01)),
        ("capped_20_dil1", SCENARIOS[2], dict(reserve_cap=0.20, ordinary_dilution=0.01)),
        ("capped_20_perm_shield", SCENARIOS[2], dict(reserve_cap=0.20, offset="perm")),
        ("passthrough_0", SCENARIOS[2], dict(reserve_cap=0.0)),
        ("capped_40", SCENARIOS[2], dict(reserve_cap=0.40)),
        ("uncapped", SCENARIOS[2], dict(reserve_cap=None)),
    ]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "variant", "scenario", "year", "stake", "cash", "equity_grant",
        "grant_nav", "combined_total", "grant_dcf", "combined_dcf",
        "statutory_rate", "cap_year", "dcf_markdown", "crossing_35000",
    ]
    with out_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for variant, scen, kwargs in configs:
            res = simulate(scen, **kwargs)
            cross = crossing_year(res["rows"], 35000.0)
            for row in res["rows"]:
                w.writerow({
                    "variant": variant,
                    "scenario": scen["label"],
                    "year": row["year"],
                    "stake": f"{row['stake']:.10f}",
                    "cash": f"{row['cash']:.6f}",
                    "equity_grant": f"{row['equity_grant']:.10f}",
                    "grant_nav": f"{row['grant_nav']:.6f}",
                    "combined_total": f"{row['combined_total']:.6f}",
                    "grant_dcf": f"{row['grant_dcf']:.6f}",
                    "combined_dcf": f"{row['combined_dcf']:.6f}",
                    "statutory_rate": f"{row['statutory_rate']:.10f}",
                    "cap_year": "" if res["cap_year"] is None else res["cap_year"],
                    "dcf_markdown": f"{res['dcf_markdown']:.10f}",
                    "crossing_35000": "" if cross is None else f"{cross:.6f}",
                })


def print_report() -> None:
    print("Published 20%-capped fund + in-kind surplus shares (year 50, real 2026 USD):")
    print(f"{'Scenario':<14} {'Cap yr':>6} {'Cash':>9} {'Grant %':>8} {'Mark':>9} {'Combined':>10} {'DCF grant':>10} {'$35k yr':>8}")
    for s in SCENARIOS:
        res = simulate(s)
        last = res["rows"][-1]
        cy = crossing_year(res["rows"], 35000.0)
        cy_s = f"{cy:.1f}" if cy is not None else "-"
        print(
            f"{s['label']:<14} {str(res['cap_year'] or '-'):>6} "
            f"${last['cash']:>8,.0f} {last['equity_grant']*100:>7.2f}% "
            f"${last['grant_nav']:>8,.0f} ${last['combined_total']:>9,.0f} "
            f"${last['grant_dcf']:>9,.0f} {cy_s:>8}"
        )

    print("\nStrong-AI sensitivity & alternative post-cap rules (year 50):")
    alts = [
        ("20% cap (published)", dict(reserve_cap=0.20)),
        ("Fixed 1% tax (20% cap)", dict(reserve_cap=0.20, fixed_tax=0.01)),
        ("1% ordinary dilution", dict(reserve_cap=0.20, ordinary_dilution=0.01)),
        ("Permanent ret. shield", dict(reserve_cap=0.20, offset="perm")),
        ("0% cap (pure pass-through)", dict(reserve_cap=0.0)),
        ("40% fund cap", dict(reserve_cap=0.40)),
        ("Uncapped fund", dict(reserve_cap=None)),
    ]
    for label, kw in alts:
        res = simulate(SCENARIOS[2], **kw)
        last = res["rows"][-1]
        print(
            f"  {label:<28} cap={str(res['cap_year'] or '-'):>3}  "
            f"stake={last['stake']*100:>5.1f}%  cash=${last['cash']:>7,.0f}  "
            f"grant={last['equity_grant']*100:>5.2f}% (${last['grant_nav']:>7,.0f})  "
            f"total=${last['combined_total']:>7,.0f}  dcf_grant=${last['grant_dcf']:>7,.0f}"
        )


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    print_report()
    if "--render" in argv:
        final_dir = Path(__file__).resolve().parent / "final"
        write_results_csv(final_dir / "results.csv")
        from render import render_all
        render_all(final_dir)
        print(f"\nWrote results.csv and SVG/PNG assets to {final_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
