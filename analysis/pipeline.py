"""Runs the analysis and returns the results as plain lists of dicts."""
import csv

import config
from analysis.concentration import concentration_ratio, hhi, shares_from_weights
from analysis.markets import establishment_weights


def read(name):
    """Reads one CSV file in input/ as a list of rows."""
    with open(config.INPUT_DIR / name, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def run_analysis(nace_prefix=config.DEFAULT_NACE_PREFIX):
    """Returns (overview, flags).

    overview: one row per year with national HHI, CR3 and the largest company.
    flags: empty for now, filled in when local markets and flags are added (steps 18-21).
    """
    establishments = [e for e in read("establishments.csv") if e["nace"].startswith(nace_prefix)]
    revenue = {(a["year"], a["orgnr"]): float(a["revenue"]) for a in read("accounts.csv")}
    names = {u["orgnr"]: u["name"] for u in read("units.csv")}

    overview = []
    for year in sorted({e["year"] for e in establishments}):
        # Revenue per establishment, summed per company
        est_weights = establishment_weights(establishments, revenue, year)
        weights = {}
        for e in establishments:
            if e["year"] == year:
                weights[e["orgnr"]] = weights.get(e["orgnr"], 0) + est_weights[e["est_id"]]
        shares = shares_from_weights(weights)
        largest = max(shares, key=shares.get)
        overview.append({
            "year": int(year),
            "companies": len(weights),
            "hhi": round(hhi(shares)),
            "cr3": round(concentration_ratio(shares, 3), 1),
            "largest": names.get(largest, largest),
            "largest_share": round(shares[largest], 1),
        })

    flags = []
    return overview, flags