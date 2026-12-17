"""Tests for input validation, edge cases and the API."""
import csv
import shutil
import tempfile
import unittest
from pathlib import Path

from analysis.concentration import concentration_ratio, shares_from_weights
from analysis.geo import get_catchment_minutes
from analysis.pipeline import local_flags, run_analysis
from data.readers import read


def write_csv(folder, name, header, rows):  # Helper: writes a small test CSV into a temporary folder
    with open(Path(folder) / name, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


class ReaderValidationTests(unittest.TestCase):  # Bad input files must give a clear error

    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)

    def test_share_above_100_is_rejected(self):
        write_csv(self.folder, "ownership.csv", ["year", "owner_orgnr", "owned_orgnr", "share_pct"],
                  [["2024", "1", "2", "250"]])
        with self.assertRaises(ValueError):
            read("ownership.csv", self.folder)

    def test_negative_revenue_is_rejected(self):
        write_csv(self.folder, "accounts.csv", ["year", "orgnr", "revenue"], [["2024", "1", "-5"]])
        with self.assertRaises(ValueError):
            read("accounts.csv", self.folder)

    def test_duplicate_establishment_is_rejected(self):
        header = ["year", "est_id", "orgnr", "nace", "municipality_no", "lat", "lon", "employees"]
        row = ["2024", "e1", "1", "42.110", "0301", "59.9", "10.7", "20"]
        write_csv(self.folder, "establishments.csv", header, [row, row])
        with self.assertRaises(ValueError):
            read("establishments.csv", self.folder)


class HelperGuardTests(unittest.TestCase):  # The helper functions refuse impossible input

    def test_negative_weights_are_rejected(self):
        with self.assertRaises(ValueError):
            shares_from_weights({"a": -1, "b": 3})

    def test_k_must_be_positive(self):
        with self.assertRaises(ValueError):
            concentration_ratio({"a": 50.0, "b": 50.0}, 0)

    def test_missing_centrality_uses_default(self):
        self.assertEqual(get_catchment_minutes(None), get_catchment_minutes(500))


class PipelineEdgeCaseTests(unittest.TestCase):  # Odd data must not give false flags

    def test_unknown_industry_gives_empty_result(self):
        self.assertEqual(run_analysis("99"), ([], []))

    def test_year_gap_gives_no_flag(self):  # 2023 -> 2025 must not be compared as if consecutive
        local = {"2023": {"0301": (1000.0, 5)}, "2025": {"0301": (5000.0, 5)}}
        self.assertEqual(local_flags(local, {"0301": "Oslo"}), [])

    def test_new_market_is_not_flagged_as_a_rise_from_zero(self):
        local = {"2023": {}, "2024": {"0301": (5000.0, 5)}}
        self.assertEqual(local_flags(local, {"0301": "Oslo"}), [])

    def test_consecutive_years_are_flagged(self):
        local = {"2023": {"0301": (2000.0, 5)}, "2024": {"0301": (3000.0, 5)}}
        self.assertEqual(len(local_flags(local, {"0301": "Oslo"})), 1)


class ApiTests(unittest.TestCase):  # The API answers correctly and rejects bad parameters

    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient
        from main import app
        cls.client = TestClient(app)

    def test_health(self):
        self.assertEqual(self.client.get("/health").status_code, 200)

    def test_unknown_nace_gives_422(self):
        self.assertEqual(self.client.get("/flags", params={"nace": "abc"}).status_code, 422)

    def test_severity_out_of_range_gives_422(self):
        self.assertEqual(self.client.get("/flags", params={"min_severity": 2}).status_code, 422)

    def test_flags_are_returned(self):
        response = self.client.get("/flags")
        self.assertEqual(response.status_code, 200)
        self.assertGreater(len(response.json()), 0)

    def test_events_are_returned(self):
        self.assertEqual(self.client.get("/events").status_code, 200)


if __name__ == "__main__":
    unittest.main()