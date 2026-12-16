"""Service layer: runs the analysis once per industry and keeps the result."""
import config
from analysis.ownership import group_map
from analysis.pipeline import read, run_analysis
from evaluation import evaluate


class MarketService:
    def __init__(self):
        # Results per NACE prefix, so the analysis is only run once for each
        self._cache = {}

    def _result(self, nace):
        """Runs the analysis the first time a NACE prefix is asked for, then reuses it."""
        if nace not in self._cache:
            self._cache[nace] = run_analysis(nace)
        return self._cache[nace]

    def overview(self, nace=config.DEFAULT_NACE_PREFIX):
        """HHI, CR3 and largest company per year."""
        return self._result(nace)[0]

    def flags(self, nace=config.DEFAULT_NACE_PREFIX, year=None, flag_type=None, min_severity=0.0):
        """Flags, optionally filtered by year, type and how serious they are from 0 to 1."""
        rows = self._result(nace)[1]
        if year is not None:
            rows = [f for f in rows if f["year"] == year]
        if flag_type is not None:
            rows = [f for f in rows if f["flag_type"] == flag_type]
        return [f for f in rows if f.get("severity", 0) >= min_severity]

    def events(self, nace=config.DEFAULT_NACE_PREFIX):
        """Companies that changed owner group from one year to the next.
         Entry and exit aren't shown, because Brreg only gives today's establishments,
        so the same ones are used every year. Ownership changes are the events we have."""
        links = read("ownership.csv")
        names = {u["orgnr"]: u["name"] for u in read("units.csv")}
        companies = {link["owned_orgnr"] for link in links}
        years = sorted({int(link["year"]) for link in links})

        result = []
        for before_year, year in zip(years, years[1:]):
            before = group_map(links, before_year, companies)
            after = group_map(links, year, companies)
            for orgnr in sorted(companies):
                old = before.get(orgnr, orgnr)
                new = after.get(orgnr, orgnr)
                if old != new:
                    result.append({
                        "year": year,
                        "kind": "OWNERSHIP_CHANGE",
                        "orgnr": orgnr,
                        "name": names.get(orgnr, orgnr),
                        "group_before": old,
                        "group_after": new,
                    })
        return result

    def evaluation(self, nace):
        """Checks the flags against ground_truth.csv and returns the result as text."""
        _, flags = self._result(nace)
        return evaluate([(f["year"], f["flag_type"], f["municipality_no"]) for f in flags])

    def reload(self, regenerate_synthetic=False):
        """Forgets the saved results, so new data in input/ is read next time."""
        if regenerate_synthetic:
            from data.synthetic import generate
            generate()
        self._cache.clear()