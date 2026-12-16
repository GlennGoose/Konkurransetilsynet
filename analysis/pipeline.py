"""Runs the analysis and returns the results as plain lists of dicts."""
from types import SimpleNamespace

import config
from analysis.concentration import concentration_ratio, hhi, shares_from_weights
from analysis.flags import LOCAL_INCREASE, Flag, screening_hit, severity
from analysis.markets import calculate_local_market_hhi, establishment_weights
from analysis.ownership import group_map
from analysis.tenders import tender_flags
from analysis.dominance import dominance_flags
from data.readers import read
import warnings


def municipality_centres(establishments):  # Gives each municipality a centre point by averaging the lat/lon of its establishments.
    """Average position of the establishments in each municipality."""
    points = {}
    for e in establishments:
        points.setdefault(e["municipality_no"], []).append((float(e["lat"]), float(e["lon"])))
    return {
        muni: (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
        for muni, pts in points.items()
    }


def local_hhi(establishments, revenue, links, centrality, centres, year):  # Computes the local-market HHI for every municipality in one year, with companies merged into owner groups.
    """Local HHI per municipality for one year, with companies merged into groups.

    Returns {municipality: (HHI, number of establishments in the market)}.
    """
    rows = [e for e in establishments if e["year"] == year]
    # find_competitors_in_catchment reads est.lat, so the rows are turned into objects
    sites = [
        SimpleNamespace(est_id=e["est_id"], orgnr=e["orgnr"], municipality_no=e["municipality_no"],
                        lat=float(e["lat"]), lon=float(e["lon"]))
        for e in rows
    ]
    weights = establishment_weights(establishments, revenue, year)
    groups = group_map(links, int(year), {e["orgnr"] for e in rows})

    result = {}
    for muni in centres:
        value, count, _ = calculate_local_market_hhi(muni, int(year), centrality, centres, sites, weights, groups)
        result[muni] = (value, count)
    return result


def local_flags(local, muni_names):  # Compares each year with the previous one and raises a flag where a municipality's HHI rise meets the screening rules.
    """Compares each year with the year before and flags screening hits."""
    flags = []
    years = sorted(local)
    for before_year, year in zip(years, years[1:]):
        if int(year) - int(before_year) != 1:
            continue
        for muni, (after, count) in local[year].items():
            before, before_count = local[before_year].get(muni, (0.0, 0))
            if count < config.MIN_ESTABLISHMENTS or before_count < config.MIN_ESTABLISHMENTS:
                continue  # too few establishments in either year
            delta = after - before
            if screening_hit(after, delta):
                flags.append(Flag(
                    year=int(year),
                    flag_type=LOCAL_INCREASE,
                    entity=muni,
                    entity_name=muni_names.get(muni, muni),
                    severity=severity(after, delta),
                    hhi_before=round(before),
                    hhi_after=round(after),
                    delta=round(delta),
                    explanation=f"Local HHI rose from {before:.0f} to {after:.0f}",
                    evidence=[f"{count} establishments in the local market"],
                ))
    return flags

def as_row(flag):  # Converts a Flag object into a plain dict for the output files, renaming "entity" to "municipality_no".
    """Turns a Flag into a dict with the column names used in output/ and evaluation."""
    row = dict(vars(flag))
    row["municipality_no"] = row.pop("entity")
    return row


def run_analysis(nace_prefix=config.DEFAULT_NACE_PREFIX):  # Main entry point: loads the data, runs all the screens, and returns the national overview plus the sorted flags.
    """Returns (overview, flags).

    overview: one row per year with national HHI, CR3 and the largest company.
    flags: local and tender flags, most severe first.
    """
    # Load the CSV files and build lookups (revenue, company names, centrality, municipality names), keeping only the industry given by the NACE prefix.
    establishments = [e for e in read("establishments.csv") if e["nace"].startswith(nace_prefix)]
    if not establishments:
        return [], []
    revenue = {(a["year"], a["orgnr"]): float(a["revenue"]) for a in read("accounts.csv")}
    names = {u["orgnr"]: u["name"] for u in read("units.csv")}
    links = read("ownership.csv")
    centrality_rows = read("centrality.csv")
    centrality = {c["municipality_no"]: int(c["centrality_index"]) for c in centrality_rows}
    muni_names = {c["municipality_no"]: c["name"] for c in centrality_rows}
    missing = {e["municipality_no"] for e in establishments} - set(centrality)
    if missing:
        warnings.warn(f"No centrality data for {len(missing)} municipalities; using default 500")
    years = sorted({e["year"] for e in establishments})

    # National overview: for each year, sum revenue per company and compute the HHI, CR3 and the largest company.
    overview = []
    for year in years:
        # Revenue per establishment, summed per company
        est_weights = establishment_weights(establishments, revenue, year)
        weights = {}
        for e in establishments:
            if e["year"] == year:
                weights[e["orgnr"]] = weights.get(e["orgnr"], 0) + est_weights[e["est_id"]]
        shares = shares_from_weights(weights)
        if not shares:
            continue
        largest = max(shares, key=lambda group: shares[group])
        overview.append({
            "year": int(year),
            "companies": len(weights),
            "hhi": round(hhi(shares)),
            "cr3": round(concentration_ratio(shares, 3), 1),
            "largest": names.get(largest, largest),
            "largest_share": round(shares[largest], 1),
        })

    # Local analysis: find municipality centres, then compute the local HHI for every year.
    centres = municipality_centres(establishments)
    local = {year: local_hhi(establishments, revenue, links, centrality, centres, year) for year in years}

    # Collect flags from the three screens (local increase, tenders, dominance), sort them by severity, and return the overview and the flags as dicts.
    flags = local_flags(local, muni_names) + tender_flags(read("tenders.csv"), links, muni_names)
    flags += dominance_flags(establishments, revenue, links, centrality, centres, years, names, muni_names)
    flags.sort(key=lambda f: f.severity, reverse=True)
    return overview, [as_row(f) for f in flags]