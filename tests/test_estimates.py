"""Check output against transparent, independent calculations from the bundled cells."""

import csv
import math
import tempfile
import unittest
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import NormalDist

import pandas as pd

from lending_analysis.analysis import analyze_tables, run_analysis, stratified_effect


ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / "data" / "input"
OUTCOMES = ("applications", "funded_loans", "collection_events")


def csv_rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class EffectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.tables = Path(temp.name)
        run_analysis(INPUTS, cls.tables)
        cls.counts = defaultdict(Counter)
        for row in csv_rows(INPUTS / "rate_shown_cells.csv"):
            arm = cls.counts[row["risk"], row["wave"], int(row["example_count"])]
            for field in ("mailed", *OUTCOMES):
                arm[field] += int(row[field])
        cls.strata = sorted({(risk, wave) for risk, wave, _ in cls.counts})

    def test_only_offers_with_displayed_rate_enter_comparison(self):
        support = csv_rows(INPUTS / "assignment_support.csv")
        hidden_high = [r for r in support if r["rate_shown"] == "0" and r["risk"] == "HIGH"]
        self.assertEqual(sum(int(r["mailed"]) for r in hidden_high if r["example_count"] == "1"), 8090)
        self.assertEqual(sum(int(r["mailed"]) for r in hidden_high if r["example_count"] == "4"), 0)
        displayed = sum(int(r["mailed"]) for r in support if r["rate_shown"] == "1")
        self.assertEqual(displayed, 42551)
        self.assertEqual(sum(int(r["mailed"]) for r in support), 53194)

    def test_raw_funding_rates_use_all_offers_and_reverse_after_adjustment(self):
        rows = csv_rows(self.tables / "observed_arms.csv")
        arms = {int(row["example_count"]): row for row in rows}
        for layout, size, funded in [(1, 14243, 890), (4, 28308, 2276)]:
            self.assertEqual(int(arms[layout]["mailed"]), size)
            self.assertAlmostEqual(float(arms[layout]["funded_loans_rate"]), funded / size)
        self.assertLess(float(arms[1]["funded_loans_rate"]), float(arms[4]["funded_loans_rate"]))
        funding = next(row for row in csv_rows(self.tables / "effects.csv") if row["outcome"] == "funded_loans")
        self.assertGreater(float(funding["effect_per_1000"]), 0)

    def test_standardized_effects_and_intervals_from_integer_counts(self):
        rows = csv_rows(self.tables / "effects.csv") + csv_rows(self.tables / "risk_guardrail.csv")
        self.assertCountEqual([row["outcome"] for row in rows], OUTCOMES)
        total = sum(count["mailed"] for count in self.counts.values())
        self.assertEqual(len(self.strata), 6)
        z = NormalDist().inv_cdf(0.975)
        for row in rows:
            with self.subTest(outcome=row["outcome"]):
                delta, variance = Fraction(0), Fraction(0)
                for risk, wave in self.strata:
                    arms = [self.counts[risk, wave, layout] for layout in (1, 4)]
                    weight = Fraction(sum(arm["mailed"] for arm in arms), total)
                    rates = [Fraction(arm[row["outcome"]], arm["mailed"]) for arm in arms]
                    delta += weight * (rates[0] - rates[1])
                    for rate, arm in zip(rates, arms):
                        variance += weight**2 * rate * (1 - rate) / (arm["mailed"] - 1)
                estimate = 1000 * float(delta)
                margin = 1000 * z * math.sqrt(variance)
                self.assertEqual(int(row["sample_size"]), total)
                self.assertAlmostEqual(float(row["effect_per_1000"]), estimate)
                self.assertAlmostEqual(float(row["ci95_low_per_1000"]), estimate - margin)
                self.assertAlmostEqual(float(row["ci95_high_per_1000"]), estimate + margin)

    def test_price_and_deadline_model_matches_reference_contrasts(self):
        # Reference values from a fit on individual binary outcomes. The
        # implementation fits from aggregate counts and must retain HC1 errors.
        expected = {
            ("applications", "one versus four examples"): (6.73109, 3.38766),
            ("funded_loans", "one versus four examples"): (6.33666, 3.21729),
            ("applications", "one percentage point higher monthly offer rate"): (-2.86050, 0.56243),
            ("funded_loans", "one percentage point higher monthly offer rate"): (-2.53034, 0.52385),
        }
        actual = csv_rows(self.tables / "adjusted_sensitivity.csv")
        self.assertCountEqual([(r["outcome"], r["contrast"]) for r in actual], expected)
        for row in actual:
            key = (row["outcome"], row["contrast"])
            with self.subTest(contrast=key):
                estimate, se = expected[key]
                self.assertAlmostEqual(float(row["effect_per_1000"]), estimate, places=4)
                self.assertAlmostEqual(float(row["se_per_1000"]), se, places=4)

    def test_missing_layout_in_one_stratum_rejected(self):
        arms = pd.read_csv(self.tables / "strata.csv").set_index(["risk", "wave", "example_count"])
        arms = arms.drop(index=("HIGH", 2, 4))
        with self.assertRaises(ValueError):
            stratified_effect(arms, "funded_loans")

    def test_counts_cannot_assign_collections_to_more_loans_than_were_funded(self):
        cells = pd.read_csv(INPUTS / "rate_shown_cells.csv")
        support = pd.read_csv(INPUTS / "assignment_support.csv")
        benchmark = pd.read_csv(INPUTS / "published_benchmark.csv")
        cells.at[0, "collection_events"] = cells.at[0, "funded_loans"] + 1
        with self.assertRaisesRegex(ValueError, "denominator"):
            analyze_tables(cells, support, benchmark)
