"""Tests for the thin-market filter, the dominance screen and the sensitivity settings."""
import unittest
from types import SimpleNamespace

import config
from analysis import geo
from analysis.dominance import is_dominant, local_shares
from analysis.pipeline import local_flags
from analysis.sensitivity import settings


class ThinMarketTests(unittest.TestCase):
    """local[year][municipality] = (HHI, number of establishments in the market)."""

    def flags_for(self, count):
        local = {"2023": {"X": (1500.0, count)}, "2024": {"X": (2500.0, count)}}
        return local_flags(local, {"X": "Testby"})

    def test_market_with_enough_establishments_is_flagged(self):   # HHI 2500 and up 1000, so rule (2000, 150) hits
        self.assertEqual(len(self.flags_for(config.MIN_ESTABLISHMENTS)), 1)

    def test_thin_market_is_not_flagged(self):                     # same HHI, but too few establishments
        self.assertEqual(self.flags_for(config.MIN_ESTABLISHMENTS - 1), [])

    def test_flag_carries_its_evidence(self):
        flag = self.flags_for(4)[0]
        self.assertIn("4 establishments", flag.evidence[0])


class DominanceTests(unittest.TestCase):

    def test_big_share_and_big_lead(self):
        self.assertTrue(is_dominant(60.0, 30.0))

    def test_big_share_but_close_competitor(self):   # 55 % against 45 % is a duopoly, not dominance
        self.assertFalse(is_dominant(55.0, 10.0))

    def test_small_share(self):
        self.assertFalse(is_dominant(40.0, 30.0))

    def test_local_shares_adds_up_per_group(self):
        site = lambda est_id, orgnr: SimpleNamespace(est_id=est_id, orgnr=orgnr, municipality_no="M", lat=60.0, lon=10.0)
        sites = [site("a1", "A"), site("a2", "A2"), site("b1", "B"), site("c1", "C")]
        weights = {"a1": 50.0, "a2": 20.0, "b1": 20.0, "c1": 10.0}
        groups = {"A": "A", "A2": "A", "B": "B", "C": "C"}      # A2 belongs to the same group as A
        shares, count = local_shares("M", {"M": 500}, {"M": (60.0, 10.0)}, sites, weights, groups)
        self.assertEqual(count, 4)
        self.assertAlmostEqual(shares["A"], 70.0)
        self.assertAlmostEqual(shares["B"], 20.0)
        self.assertAlmostEqual(sum(shares.values()), 100.0)

    def test_unknown_municipality_gives_empty_market(self):
        self.assertEqual(local_shares("Z", {}, {}, [], {}, {}), ({}, 0))


class SensitivitySettingsTests(unittest.TestCase):

    def test_settings_are_changed_inside_and_restored_after(self):
        before = (config.DETOUR_FACTOR, geo.DETOUR_FACTOR, list(config.SCREEN_RULES), list(geo.CATCHMENT_MINUTES))
        with settings(2.0, 40.0, 0.5, 2.0):
            self.assertEqual(geo.DETOUR_FACTOR, 2.0)           # geo.py has its own copy, so it must change too
            self.assertEqual(geo.get_catchment_minutes(900), config.CATCHMENT_MINUTES[0][1])
        after = (config.DETOUR_FACTOR, geo.DETOUR_FACTOR, list(config.SCREEN_RULES), list(geo.CATCHMENT_MINUTES))
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()