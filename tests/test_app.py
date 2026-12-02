"""API, pilot, sample-size, persistence, and export acceptance tests."""

import io
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from fastapi.testclient import TestClient

from lending_analysis.api.main import app
from lending_analysis.services.db import get_db_path, init_database
from lending_analysis.services.pilot import calculate_pilot, validate_pilot_inputs
from lending_analysis.services.sample_size import calculate_sample_size
from lending_analysis.services.scenarios import create_scenario, duplicate_scenario, get_scenario, list_scenarios
from lending_analysis.services.segments import list_segments

ROOT = Path(__file__).resolve().parents[1]


class AppRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_database(refresh_study=True)
        cls.client = TestClient(app)

    def test_overview_raw_and_adjusted_funding(self):
        raw = self.client.get("/api/overview", params={"outcome": "funded_loans", "mode": "raw"}).json()
        adj = self.client.get("/api/overview", params={"outcome": "funded_loans", "mode": "adjusted"}).json()
        self.assertEqual(raw["eligible_offers"], 42551)
        self.assertAlmostEqual(raw["layout_rates"][0]["rate"], 890 / 14243, places=5)
        self.assertAlmostEqual(raw["layout_rates"][1]["rate"], 2276 / 28308, places=5)
        self.assertLess(raw["layout_rates"][0]["rate"], raw["layout_rates"][1]["rate"])
        self.assertAlmostEqual(adj["difference_per_1000"], 6.339, places=2)
        self.assertAlmostEqual(adj["confidence_interval_per_1000"]["low"], 0.026, places=2)
        self.assertAlmostEqual(adj["confidence_interval_per_1000"]["high"], 12.652, places=2)

    def test_segment_contributions_sum_to_adjusted_effect(self):
        data = list_segments(outcome="funded_loans")
        total = data["contribution_sum_per_1000"]
        self.assertIsNotNone(total)
        ref = data["full_study_reference"]["effect_per_1000"]
        self.assertAlmostEqual(total, ref, places=1)

    def test_rollout_cost_reduces_net_by_one_thousand(self):
        base = validate_pilot_inputs(
            {
                "offer_volume": 50000,
                "contribution_per_loan": 120,
                "loss_per_collection": 800,
                "rollout_cost": 0,
            }
        )
        higher = validate_pilot_inputs({**base.__dict__, "rollout_cost": 1000})
        net0 = calculate_pilot(base)["projections"]["net_contribution"]
        net1 = calculate_pilot(higher)["projections"]["net_contribution"]
        self.assertAlmostEqual(net0 - net1, 1000.0)

    def test_zero_volume_and_negative_net(self):
        zero = calculate_pilot(
            validate_pilot_inputs(
                {"offer_volume": 0, "contribution_per_loan": 100, "loss_per_collection": 100, "rollout_cost": 5000}
            )
        )
        self.assertEqual(zero["projections"]["additional_fundings"], 0)
        costly = calculate_pilot(
            validate_pilot_inputs(
                {"offer_volume": 1000, "contribution_per_loan": 1, "loss_per_collection": 5000, "rollout_cost": 99999}
            )
        )
        self.assertLess(costly["projections"]["net_contribution"], 0)

    def test_break_even_arithmetic(self):
        inputs = validate_pilot_inputs(
            {"offer_volume": 10000, "contribution_per_loan": 200, "loss_per_collection": 50, "rollout_cost": 0}
        )
        result = calculate_pilot(inputs)
        p = result["projections"]
        self.assertAlmostEqual(
            p["break_even_rollout_cost"],
            p["gross_contribution"] - p["collection_cost"],
        )

    def test_scenario_persistence_and_duplicate(self):
        path = get_db_path()
        first = create_scenario("Unit test", 1000, 10, 5, 100, notes="a")
        duplicate = duplicate_scenario(first["id"], "Unit test copy")
        get_scenario(duplicate["id"])
        update_payload = {"rollout_cost": 200}
        self.client.patch(f"/api/scenarios/{duplicate['id']}", json=update_payload).raise_for_status()
        original = get_scenario(first["id"])
        self.assertEqual(original["rollout_cost"], 100)
        copied = get_scenario(duplicate["id"])
        self.assertEqual(copied["rollout_cost"], 200)
        self.assertGreaterEqual(len(list_scenarios()), 1)
        self.assertTrue(path.is_file())

    def test_sample_size_monotonicity_and_validation(self):
        small = calculate_sample_size(0.07, 0.01)
        large = calculate_sample_size(0.07, 0.005)
        self.assertGreater(large["total_offers"], small["total_offers"])
        with self.assertRaises(ValueError):
            calculate_sample_size(1.5, 0.01)
        with self.assertRaises(ValueError):
            calculate_sample_size(0.5, 0.6)

    def test_filtered_csv_matches_segment_api(self):
        api = self.client.get("/api/segments", params={"risk": "HIGH", "outcome": "funded_loans"}).json()
        csv_res = self.client.get(
            "/api/segments/export.csv", params={"risk": "HIGH", "outcome": "funded_loans"}
        )
        self.assertEqual(csv_res.status_code, 200)
        lines = csv_res.text.strip().splitlines()
        self.assertEqual(len(lines) - 1, len(api["rows"]))
        first = api["rows"][0]
        self.assertIn(str(first["wave"]), lines[1])

    def test_workbook_sheets_and_formulas(self):
        res = self.client.get("/api/exports/workbook.xlsx")
        self.assertEqual(res.status_code, 200)
        zf = ZipFile(io.BytesIO(res.content))
        sheets = {name.split("/")[-1] for name in zf.namelist() if name.startswith("xl/worksheets/")}
        self.assertGreaterEqual(len(sheets), 5)
        pilot_xml = zf.read("xl/worksheets/sheet4.xml").decode("utf-8")
        self.assertIn('B14', pilot_xml)
        self.assertIn('B12-B13-B5', pilot_xml)


if __name__ == "__main__":
    unittest.main()