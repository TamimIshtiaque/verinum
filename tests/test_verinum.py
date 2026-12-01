"""Unit tests for verinum."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from verinum import (
    audit_file,
    audit_text,
    check_bounds,
    check_percentage,
    check_subgroup_sums,
    grim_test,
)
from verinum.cli import main


class TestGrim(unittest.TestCase):
    def test_valid_mean(self) -> None:
        # 85 / 25 = 3.40
        self.assertIsNone(grim_test("3.40", n=25))

    def test_impossible_mean(self) -> None:
        # N=25 -> step is 0.04, so 3.42 is impossible (closest: 3.40 or 3.44)
        finding = grim_test("3.42", n=25)
        self.assertIsNotNone(finding)
        assert finding is not None
        self.assertEqual(finding.rule, "GRIM_IMPOSSIBLE_MEAN")

    def test_large_n_inconclusive(self) -> None:
        # N >= 100 with 2 decimals cannot rule out any mean
        self.assertIsNone(grim_test("3.42", n=120))


class TestPercentage(unittest.TestCase):
    def test_valid_percentage(self) -> None:
        self.assertIsNone(check_percentage(12, 47, "25.5"))

    def test_mismatched_percentage(self) -> None:
        finding = check_percentage(12, 47, "28.5")
        self.assertIsNotNone(finding)
        assert finding is not None
        self.assertEqual(finding.rule, "PCT_MISMATCH")

    def test_count_exceeds_total(self) -> None:
        finding = check_percentage(50, 47, "100.0")
        self.assertIsNotNone(finding)
        assert finding is not None
        self.assertEqual(finding.rule, "PCT_COUNT_OUT_OF_RANGE")


class TestSubgroupsAndBounds(unittest.TestCase):
    def test_subgroup_mismatch(self) -> None:
        finding = check_subgroup_sums(50, [24, 25])
        self.assertIsNotNone(finding)
        assert finding is not None
        self.assertEqual(finding.rule, "SUBGROUP_SUM_MISMATCH")

    def test_bounds_invariants(self) -> None:
        findings = check_bounds(mean=5.2, sd=-0.1, min_val=1.0, max_val=5.0, q1=3.0, median=2.5)
        rules = {f.rule for f in findings}
        self.assertEqual(rules, {"NEGATIVE_SD", "MEAN_ABOVE_MAX", "QUARTILE_ORDER_ERROR"})


class TestScannerAndCli(unittest.TestCase):
    def test_audit_sample_paper(self) -> None:
        sample = Path(__file__).resolve().parents[1] / "examples" / "sample_paper.md"
        findings = audit_file(sample)
        rules = [f.rule for f in findings]
        self.assertIn("SUBGROUP_SUM_MISMATCH", rules)
        self.assertIn("PCT_MISMATCH", rules)
        self.assertIn("GRIM_IMPOSSIBLE_MEAN", rules)
        self.assertEqual(len(findings), 3)

    def test_cli_strict_exit_code(self) -> None:
        sample = Path(__file__).resolve().parents[1] / "examples" / "sample_paper.md"
        exit_code = main([str(sample), "--strict", "--json"])
        self.assertEqual(exit_code, 1)

    def test_clean_text_passes(self) -> None:
        text = "Cohort N = 50 (a = 20, b = 30). Success: 25/50 (50.0%). N = 25, M = 3.40."
        self.assertEqual(audit_text(text), [])


if __name__ == "__main__":
    unittest.main()
