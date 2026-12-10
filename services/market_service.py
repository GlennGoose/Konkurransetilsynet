"""Service layer: runs the analysis once per industry and keeps the result.

The routers call this class and get plain lists of dicts that can be sent as JSON.
"""
import config
from evaluation import evaluate
from analysis.pipeline import run_analysis


class MarketService:
    def __init__(self):
        # Results per NACE prefix, so the analysis is not run again for every request
        self._cache = {}

    def _result(self, nace):
        if nace not in self._cache:
            self._cache[nace] = run_analysis(nace)
        return self._cache[nace]

    def overview(self, nace=config.DEFAULT_NACE_PREFIX):
        """National HHI, CR3 and largest company per year."""
        return self._result(nace)[0]

    def flags(self, nace=config.DEFAULT_NACE_PREFIX, year=None, flag_type=None, min_delta=0.0):
        """Flags, optionally filtered by year, type and minimum HHI increase."""
        rows = self._result(nace)[1]
        if year is not None:
            rows = [f for f in rows if f["year"] == year]
        if flag_type is not None:
            rows = [f for f in rows if f["flag_type"] == flag_type]
        return [f for f in rows if f.get("delta_hhi", 0) >= min_delta]

    def evaluation(self, nace):
        """Checks the flags against ground_truth.csv and returns the result as text."""
        _, flags = self._result(nace)
        return evaluate([(f["year"], f["flag_type"], f["municipality_no"]) for f in flags])

    def reload(self):
        """Forget saved results, so new data in input/ is read next time."""
        self._cache.clear()