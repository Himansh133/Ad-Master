import unittest
from fractions import Fraction

from adyield_core import binary_evidence, metrics, plan


class MetricsTests(unittest.TestCase):
    def test_planner(self):
        self.assertEqual(plan(10**9, "0.8", 3, 400_000_000, "0.1"), {
            "paid_ceiling_micros": "2000000000", "trial_target_micros": "200000000",
            "reason": None})
        self.assertIsNone(plan(100, 1, 1, 0)["trial_target_micros"])
        self.assertEqual(plan(100, 1, 1, 100)["reason"], "no_positive_ad_allowance")
        self.assertEqual(plan(19, "0.1", 1, 0, "0.9")["trial_target_micros"], "0")

    def test_fractional_credit(self):
        result = metrics(10, 3, 9, "1.5", 30)
        self.assertEqual(result["cpa_micros"], Fraction(20, 3))
        self.assertEqual(result["cpc_micros"], Fraction(10, 3))
        self.assertEqual(result["ctr"], Fraction(1, 3))
        self.assertEqual(result["cvr"], Fraction(1, 2))
        self.assertEqual(result["roas"], 3)

    def test_empty(self):
        result = metrics(0, 0, 0, 0)
        self.assertIsNone(result["cpa_micros"])
        self.assertEqual(result["reasons"]["ctr"], "no_impressions")
        self.assertEqual(result["reasons"]["roas"], "missing_revenue")

    def test_binary(self):
        for clicks in (5, 60):
            result = binary_evidence(clicks * 10_000_000, clicks, 0, 200_000_000,
                                     binary_verified=True)
            self.assertAlmostEqual(result["p_zero_at_target"], .95**clicks)
            self.assertEqual(result["reason"] == "zero_unlikely_at_target", clicks == 60)
            self.assertAlmostEqual(result["posterior_mean"], 1 / (20 + clicks))
        self.assertIsNone(binary_evidence(10, 10, 0, 20)["p_zero_at_target"])
        self.assertIsNone(binary_evidence(10, 10, 1, 20, binary_verified=True)["p_zero_at_target"])

    def test_boundaries(self):
        def check(cost, n, target):
            return binary_evidence(cost, n, 0, target, binary_verified=True)
        self.assertEqual(check(10, 1, 10)["p_zero_at_target"], 0)
        self.assertEqual(check(11, 1, 10)["reason"], "target_unreachable_at_observed_cpc")
        self.assertIsNone(check(0, 0, 10)["posterior_mean"])
        self.assertAlmostEqual(check(1, 10**18, 1)["p_zero_at_target"], 0.36787944117)

    def test_invalid(self):
        for value in ("NaN", "-0.1", "1.1", True, "inf"):
            with self.assertRaises(ValueError):
                plan(10, value, 1, 0)
        with self.assertRaises(ValueError):
            binary_evidence(10, 2, 3, 10, binary_verified=True)
        with self.assertRaises(ValueError):
            metrics(-1, 1, 1, 1)
