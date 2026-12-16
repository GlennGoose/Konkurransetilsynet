"""Unit tests for the analysis.

Run: python -m unittest discover -s tests -t .
"""

import unittest

from analysis.concentration import concentration_ratio, hhi, shares_from_weights
from analysis.markets import establishment_weights
from analysis.ownership import group_map


class ConcentrationTests(unittest.TestCase):
    """HHI and CR3 on small markets where the answer is known. CR3 is the combined market share of the three largest companies."""

    def test_monopoly(self):
        # One firm with 100 % market share is -> 100² = 10 000
        self.assertAlmostEqual(hhi(shares_from_weights({"a": 10})), 10000)

    def test_two_equal_firms(self):
        # For to companys (duopoly) with 50 % market share each gives -> 50² + 50² = 5 000
        self.assertAlmostEqual(hhi(shares_from_weights({"a": 1, "b": 1})), 5000)

    def test_four_firms(self):
        # Market shares of 40, 30, 20, 10 -> HHI 1600 + 900 + 400 + 100 = 3000, CR3 40 + 30 + 20 = 90
        shares = shares_from_weights({"a": 4, "b": 3, "c": 2, "d": 1})
        self.assertAlmostEqual(hhi(shares), 3000)
        self.assertAlmostEqual(concentration_ratio(shares, 3), 90)

    def test_shares_sum_to_100(self):
        shares = shares_from_weights({"a": 7, "b": 2, "c": 1})
        self.assertAlmostEqual(sum(shares.values()), 100)

    def test_empty_market(self):
        # No data should give no market shares or a HHI of 0.
        self.assertEqual(shares_from_weights({}), {})
        self.assertEqual(hhi({}), 0)


class WeightTests(unittest.TestCase):
    """Revenue is split across establishments by employees.

    Company A has revenue 100 and two sites with 3 and 1 employees.
    Company B has no accounts and one site with 2 employees.
    """

    def setUp(self):
        self.establishments = [
            {"year": "2024", "est_id": "a1", "orgnr": "A", "employees": "3"},
            {"year": "2024", "est_id": "a2", "orgnr": "A", "employees": "1"},
            {"year": "2024", "est_id": "b1", "orgnr": "B", "employees": "2"},
        ]
        self.revenue = {("2024", "A"): 100.0}

    def test_split_by_employees(self):
        # Here we calculate 100 * 3/4 = 75 and 100 * 1/4 = 25
        w = establishment_weights(self.establishments, self.revenue, 2024)
        self.assertAlmostEqual(w["a1"], 75)
        self.assertAlmostEqual(w["a2"], 25)

    def test_missing_accounts_uses_median(self):
        # Here the median revenue per employee is 100/4 = 25, so B gets 2 * 25 = 50
        w = establishment_weights(self.establishments, self.revenue, 2024)
        self.assertAlmostEqual(w["b1"], 50)

    def test_shares_sum_to_100(self):
        w = establishment_weights(self.establishments, self.revenue, 2024)
        self.assertAlmostEqual(sum(shares_from_weights(w).values()), 100)


def link(owner, owned, pct):
    """One row from ownership.csv."""
    return {"year": "2023", "owner_orgnr": owner, "owned_orgnr": owned, "share_pct": str(pct)}


class OwnershipTests(unittest.TestCase):
    """H owns 100 % of A, A owns 60 % of B, B owns 30 % of C."""

    def test_group_chain_and_minority(self):
        links = [link("H", "A", 100), link("A", "B", 60), link("B", "C", 30)]
        groups = group_map(links, 2023, ["H", "A", "B", "C"])
        # B -> A -> H, so B belongs to H
        self.assertEqual(groups["B"], "H")
        # 30 % is not control, so C is its own group
        self.assertEqual(groups["C"], "C")

    def test_group_cycle_does_not_hang(self):
        # A owns B and B owns A. Must finish instead of looping forever
        links = [link("A", "B", 100), link("B", "A", 100)]
        groups = group_map(links, 2023, ["A", "B"])
        self.assertEqual(set(groups), {"A", "B"})
        self.assertIn(groups["A"], {"A", "B"})
        self.assertIn(groups["B"], {"A", "B"})

if __name__ == "__main__":
    unittest.main()