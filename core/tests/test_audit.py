import csv
import tempfile
import unittest
from dataclasses import replace
from datetime import date
from pathlib import Path

from adyield.audit import Goal, audit, read_csv, export_csv

DATA = Path(__file__).resolve().parents[2] / "fixtures"
AS_OF = date(2026, 11, 29)
GOAL = Goal(200_000_000, 14, "binary_verified", True, unrelated=("jobs", "careers"))


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.rows = read_csv(DATA / "terms.csv")
        self.totals = read_csv(DATA / "campaigns.csv", campaigns=True)

    def report(self, goal=GOAL, totals=None):
        return audit(self.rows, goal, AS_OF, totals)

    def test_fixture(self):
        report = self.report(totals=self.totals)
        self.assertEqual(report["coverage"], "0.8")
        self.assertEqual(report["visible_mature_micros"], "2000000000")
        self.assertEqual(report["visible_pending_micros"], "80000000")
        self.assertEqual(report["under_review_micros"], "600000000")
        self.assertEqual(report["known_mature_events"], "14")
        finding, = report["findings"]
        self.assertAlmostEqual(finding["p_zero_at_target"], .95**60)
        self.assertEqual(finding["action"], "review_exact_negative")
        self.assertIsNone(self.report()["coverage"])

    def test_gates(self):
        for goal in (replace(GOAL, tracking_verified=False), replace(GOAL, mode="unknown"),
                     replace(GOAL, protected=("SOFTWARE careers",))):
            self.assertEqual(self.report(goal)["findings"], [])
        self.rows[0]["events"] = ""
        self.assertEqual(self.report()["findings"], [])

    def test_recent(self):
        for event in ("", "1"):
            self.rows[-1].update(query=" INVOICE  software Careers", events=event)
            finding, = self.report()["findings"]
            self.assertEqual(finding["action"], "inspect")
            self.assertNotIn("approval_id", finding)

    def test_thresholds(self):
        self.rows[0].update(day="2026-11-15", cost_micros="1050000000", events="3.5")
        goal = replace(GOAL, mode="action_credit")
        finding, = self.report(goal)["findings"]
        self.assertEqual(finding["reasons"], ["high_cpa"])
        self.assertIsNone(finding["p_zero_at_target"])
        self.rows[0]["cost_micros"] = "1049999999"
        self.assertEqual(self.report(goal)["findings"], [])
        with self.assertRaises(ValueError):
            self.report()

    def test_reconcile(self):
        self.assertEqual(self.report(totals=self.totals[1:])["coverage_status"], "incomplete")
        self.totals[0]["cost_micros"] = "1"
        report = self.report(totals=self.totals)
        self.assertEqual(report["coverage_status"], "scope_mismatch")
        self.assertFalse(report["findings"])

    def test_invalid(self):
        for change in (dict(cost_micros="-1"), dict(day="2027-01-01"), dict(events="NaN"),
                       dict(impressions="1"), dict(clicks="3.5"), dict(campaign_id=" ")):
            with self.assertRaisesRegex(ValueError, "row 2"):
                audit([{**self.rows[0], **change}], GOAL, AS_OF)
        self.rows.append(dict(self.rows[0], query=" Invoice SOFTWARE careers "))
        with self.assertRaisesRegex(ValueError, "row 6"):
            self.report()

    def test_export(self):
        self.rows[0]["query"] = "Invoice Software Careers"
        report = self.report()
        code = report["findings"][0]["approval_id"]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "export.csv"
            self.rows[0]["clicks"] = "61"
            with self.assertRaises(ValueError):
                export_csv(self.report(), [code], path)
            self.assertFalse(path.exists())
            export_csv(report, [code], path)
            with path.open() as f:
                row, = csv.DictReader(f)
            self.assertEqual(row["negative_keyword"], "Invoice Software Careers")
            self.assertEqual(row["ad_group_id"], "201")
            self.assertEqual(row["match_type"], "exact")

    def test_review_requires_explicit_mismatch(self):
        self.rows[0]["cost_micros"] = "200000000"
        self.assertFalse(self.report(replace(GOAL, unrelated=()))["findings"])
        self.rows[0]["query"] = "jobsworth"
        self.assertFalse(self.report()["findings"])
        self.rows[0]["query"] = "Free-trial Jobs"
        self.assertFalse(self.report()["findings"])
        self.rows[0]["query"] = "jobs"
        self.assertIn("approval_id", self.report()["findings"][0])

    def test_unsafe_and_ambiguous_terms(self):
        for value in [" =jobs", "@jobs", "jobs\rtest", "jobs\tfoo", "+jobs", "-jobs"]:
            self.rows[0]["query"] = value
            self.assertNotIn("approval_id", self.report()["findings"][0])
        self.rows[0]["query"] = "Jobs"
        self.rows.append(dict(self.rows[0], day="2026-11-02", query="JOBS"))
        self.assertNotIn("approval_id", self.report()["findings"][0])

    def test_no_overwrite(self):
        report = self.report()
        code = report["findings"][0]["approval_id"]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "existing"
            path.write_text("original")
            with self.assertRaises(FileExistsError):
                export_csv(report, [code], path)
            with self.assertRaises(ValueError):
                export_csv(report, [code, code], path)
            self.assertEqual(path.read_text(), "original")

    def test_encoding_and_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "terms.tsv"
            text = (DATA / "terms.csv").read_text()
            path.write_text(text.replace(",", "\t"), encoding="utf-16")
            self.assertEqual(read_csv(path), self.rows)
            for bad in (text.replace("query", "events"), text + "broken\n",
                        text.replace("events", "cost,events")):
                path.write_text(bad)
                with self.assertRaises(ValueError):
                    read_csv(path)

    def test_aggregated_fractional_credit(self):
        self.rows[0].update(events="1.50", cost_micros="450000000")
        self.rows.append(dict(self.rows[0], day="2026-11-02"))
        finding, = self.report(replace(GOAL, mode="action_credit"))["findings"]
        self.assertEqual(finding["reasons"], ["high_cpa"])
        self.assertEqual(finding["cost_micros"], "900000000")

    def test_pending_and_reasons(self):
        report = self.report()
        self.assertEqual(report["pending_clicks"], 8)
        self.assertEqual(report["known_pending_events"], "0")
        self.assertEqual(report["mature_clicks"], 200)
        self.assertEqual(report["goal"]["target_micros"], "200000000")
        self.assertTrue(report["rule_version"])
        self.assertEqual(report["findings"][0]["days"], ["2026-11-01"])
