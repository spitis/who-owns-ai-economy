#!/usr/bin/env python3
"""Unit tests for the revised 20%-capped Figure 4 model."""

from __future__ import annotations

import unittest
import figure4 as m


class Figure4Tests(unittest.TestCase):
    def test_published_year_fifty_headlines(self):
        expected = {
            "baseline": (26, 3470, 3172, 6642, 3781),
            "moderate AI": (22, 9318, 9592, 18910, 15477),
            "strong AI": (20, 17604, 19242, 36846, 34204),
        }
        for scen in m.SCENARIOS:
            res = m.simulate(scen)
            cap_yr, cash, nav, total, dcf = expected[scen["label"]]
            last = res["rows"][-1]
            self.assertEqual(res["cap_year"], cap_yr)
            self.assertAlmostEqual(last["cash"], cash, delta=1)
            self.assertAlmostEqual(last["grant_nav"], nav, delta=1)
            self.assertAlmostEqual(last["combined_total"], total, delta=1)
            self.assertAlmostEqual(last["grant_dcf"], dcf, delta=1)

    def test_zero_first_year_cash_and_cap_bound(self):
        for scen in m.SCENARIOS:
            res = m.simulate(scen)
            self.assertEqual(res["rows"][0]["cash"], 0.0)
            self.assertLessEqual(max(r["stake"] for r in res["rows"]), 0.20 + 1e-12)

    def test_post_cap_grant_replenishment_identity(self):
        res = m.simulate(m.SCENARIOS[2])
        last = res["rows"][-1]
        # Post-cap with zero ordinary dilution: x_t = eff_t * (rho_t - 0.20)
        self.assertAlmostEqual(
            last["equity_grant"],
            last["effective_rate"] * (last["routing"] - 0.20),
            places=12,
        )

    def test_fixed_one_percent_comparison(self):
        res = m.simulate(m.SCENARIOS[2], fixed_tax=0.01)
        last = res["rows"][-1]
        self.assertEqual(res["cap_year"], 32)
        self.assertAlmostEqual(last["cash"], 17604, delta=1)
        self.assertAlmostEqual(last["grant_nav"], 5626, delta=1)
        self.assertAlmostEqual(last["combined_total"], 23230, delta=1)

    def test_ordinary_dilution_reduces_stake_and_dcf(self):
        base = m.simulate(m.SCENARIOS[2])
        dil1 = m.simulate(m.SCENARIOS[2], ordinary_dilution=0.01)
        for a, b in zip(base["rows"], dil1["rows"]):
            self.assertLessEqual(b["stake"], a["stake"] + 1e-12)
        self.assertAlmostEqual(dil1["rows"][-1]["grant_dcf"], 26924, delta=2)

    def test_alternative_post_cap_and_shield_modes(self):
        strong = m.SCENARIOS[2]
        p0 = m.simulate(strong, reserve_cap=0.0)
        self.assertEqual(p0["rows"][-1]["cash"], 0.0)
        self.assertAlmostEqual(p0["rows"][-1]["grant_nav"], 24340, delta=1)

        uncap = m.simulate(strong, reserve_cap=None)
        self.assertIsNone(uncap["cap_year"])
        self.assertEqual(uncap["rows"][-1]["equity_grant"], 0.0)
        self.assertAlmostEqual(uncap["rows"][-1]["cash"], 52573, delta=1)

        perm = m.simulate(strong, offset="perm")
        self.assertAlmostEqual(perm["rows"][-1]["equity_grant"] * 100, 1.405, delta=0.01)

    def test_strong_ai_crossing_and_markdown(self):
        res = m.simulate(m.SCENARIOS[2])
        cross = m.crossing_year(res["rows"], 35000.0)
        self.assertIsNotNone(cross)
        self.assertGreater(cross, 48.0)
        self.assertLess(cross, 49.0)
        self.assertAlmostEqual(res["dcf_markdown"], 0.476, delta=0.005)

    def test_covered_base_scales_mark_and_cash(self):
        base1 = m.simulate(m.SCENARIOS[2], base=1.0)
        base15 = m.simulate(m.SCENARIOS[2], base=1.5)
        self.assertAlmostEqual(
            base15["rows"][-1]["grant_nav"],
            base1["rows"][-1]["grant_nav"] * 1.5,
            places=6,
        )
        self.assertGreater(base15["rows"][-1]["cash"], base1["rows"][-1]["cash"])


if __name__ == "__main__":
    unittest.main()
