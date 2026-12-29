# Figure 4: the capped public-fund simulation

This directory contains the simulation behind Figure 4 of
["Who Owns the AI Economy?"](https://silviupitis.com/blog/2026/who-owns-the-ai-economy/)
(updated December 2026).

The essay models one simple implementation on the U.S. domestic listed-equity
base: a labor-indexed annual share tax (1% to 4%), a **20% ownership cap** on
the public fund, and **in-kind distribution** of all surplus shares collected
above the cap. The fund makes no open-market sales of collected shares (only
proportional participation in ordinary corporate buybacks), passing through its
cash income from dividends and buybacks each year.

## Calibration and assumptions

| Input | Value | Basis |
|---|---:|---|
| Opening U.S. GDP (`G_0`) | $32T | Round real-2026-dollar starting value |
| Opening corporate payouts (`Y_0`) | $1.5T/yr (`4.69%` of GDP) | Combined dividends and ordinary buybacks for large U.S. firms |
| Covered market-cap mark (`M_t / G_t`) | `1.555` (`(62.2 / 32) * 0.8`) | End-2024 U.S. listed equity ($62.2T) relative to $32T opening GDP, after an illustrative 20% markdown |
| Opening labor share (`L_0`) | 55% | Round calibration anchor (BLS nonfarm-business series) |
| Opening population (`N_0`) | 342M, growing 0.4%/yr | U.S. population path |
| Scenarios (`L_floor`, real `g`, DCF `r`) | Baseline `(45%, 1.8%, 5.5%)`, Moderate AI `(35%, 3.0%, 6.25%)`, Strong AI `(30%, 4.0%, 7.0%)` | Labor share decays toward `L_floor` with a 20-year time constant |
| Wage-to-payout conversion (`kappa`) | 0.50 | Half of the modeled decline in labor's share becomes covered-firm payouts |
| Statutory tax (`tau_t`) | 1% to 4% | `min(0.01 + 0.03 * ((0.55 - L_t) / 0.25)^1.5, 0.04)` |
| Avoidance (`a_t`) | 12% to 18% | `0.10 + 2 * tau_t`; effective issuance `e_t = tau_t * (1 - a_t)` |
| Retirement protection (`rho_t`) | `1 - (1/3) * exp(-t / 25)` | Grandfathered offset for existing retirement holdings; fades over time |
| Public fund cap (`C`) | 20% | Surplus shares above `C` pass to citizens in kind |

## Equations

For year `t = 1..50`:

```
G_t = 32T * (1 + g)^t
N_t = 342M * (1.004)^t
L_t = L_floor + (0.55 - L_floor) * exp(-t / 20)
Y_t = (1.5 / 32 + 0.5 * (0.55 - L_t)) * G_t

tau_t = min(0.01 + 0.03 * (max(0, 0.55 - L_t) / 0.25)^1.5, 0.04)
e_t   = tau_t * (1 - (0.10 + 2 * tau_t))
rho_t = 1 - (1/3) * exp(-t / 25)
```

Opening holders (`q_{t-1}`) receive year-`t` corporate cash payouts before
year-`t` share issuance. With ordinary dilution `d` (0% in the upper-bound
central path) and fund cap `C`:

```
cash_t   = q_{t-1} * Y_t / N_t
q_raw_t  = (1 - e_t) * (1 - d) * q_{t-1} + e_t * rho_t
grant_t  = max(0, q_raw_t - C)          # aggregate share of covered equity
q_t      = min(C, q_raw_t)
nav_t    = grant_t * (1.555 * G_t) / N_t
total_t  = cash_t + nav_t
```

Once at the cap with `d = 0`, `grant_t = e_t * (rho_t - C)`, because part of
each year's issuance (`e_t * C`) replenishes the fund's existing stake against
dilution.

### Valuation sensitivity (DCF)

Holding covered market value at `1.555 * G_t` is a deliberately conservative
convention that lets the implied payout yield rise toward `10.4%` in year 50
under strong AI. As a sensitivity, `figure4.py` and `web/models.js` also compute
the backward discounted-cash-flow value over a 400-year horizon:

```
E_t = (Y_{t+1} + (1 - e_{t+1}) * (1 - d) * E_{t+1}) / (1 + r)
```

Under strong AI (`r = 7%`, `d = 0`), the DCF values the year-50 in-kind grant at
roughly **$34,200** per person (about **$51,800** combined with cash), with an
initial enactment markdown of **47.6%** relative to an untaxed counterfactual.

## Published results and alternative post-cap rules (year 50, real 2026 $)

| Configuration | Cap yr | Fund stake | Cash/person | In-kind grant | Grant mark | Combined | DCF grant |
|---|---:|---:|---:|---:|---:|---:|---:|
| Baseline (20% cap) | 26 | 20.0% | $3,470 | 1.09% | $3,172 | $6,642 | $3,781 |
| Moderate AI (20% cap) | 22 | 20.0% | $9,318 | 1.84% | $9,592 | $18,910 | $15,477 |
| **Strong AI (20% cap, published)** | **20** | **20.0%** | **$17,604** | **2.27%** | **$19,242** | **$36,846** | **$34,204** |
| Strong AI, fixed 1% tax (20% cap) | 32 | 20.0% | $17,604 | 0.66% | $5,626 | $23,230 | $16,107 |
| Strong AI, 1% ordinary dilution | 21 | 20.0% | $17,604 | 2.08% | $17,599 | $35,203 | $26,924 |
| Strong AI, permanent ret. shield | 23 | 20.0% | $17,604 | 1.40% | $11,895 | $29,499 | $21,145 |
| Strong AI, 0% cap (pure pass-through) | 1 | 0.0% | $0 | 2.87% | $24,340 | $24,340 | $43,266 |
| Strong AI, 40% fund cap | 34 | 40.0% | $35,208 | 1.67% | $14,144 | $49,352 | $25,142 |
| Strong AI, uncapped fund | — | 60.8% | $52,573 | 0.00% | $0 | $52,573 | $0 |
