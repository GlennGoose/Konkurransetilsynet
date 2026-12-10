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


def municipality_centres(establishments):
    """Average position of the establishments in each municipality."""
    points = {}
    for e in establishments:
        points.setdefault(e["municipality_no"], []).append((float(e["lat"]), float(e["lon"])))
    return {
        muni: (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
        for muni, pts in points.items()
    }


def local_hhi(establishments, revenue, links, centrality, centres, year):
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


def local_flags(local, muni_names):
    """Compares each year with the year before and flags screening hits."""
    flags = []
    years = sorted(local)
    for before_year, year in zip(years, years[1:]):
        for muni, (after, count) in local[year].items():
            if count < config.MIN_ESTABLISHMENTS:
                continue          # too few establishments: the HHI says nothing about competition
            before = local[before_year].get(muni, (0.0, 0))[0]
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

def as_row(flag):
    """Turns a Flag into a dict with the column names used in output/ and evaluation."""
    row = dict(vars(flag))
    row["municipality_no"] = row.pop("entity")
    return row


def run_analysis(nace_prefix=config.DEFAULT_NACE_PREFIX):
    """Returns (overview, flags).

    overview: one row per year with national HHI, CR3 and the largest company.
    flags: local and tender flags, most severe first.
    """
    establishments = [e for e in read("establishments.csv") if e["nace"].startswith(nace_prefix)]
    revenue = {(a["year"], a["orgnr"]): float(a["revenue"]) for a in read("accounts.csv")}
    names = {u["orgnr"]: u["name"] for u in read("units.csv")}
    links = read("ownership.csv")
    centrality_rows = read("centrality.csv")
    centrality = {c["municipality_no"]: int(c["centrality_index"]) for c in centrality_rows}
    muni_names = {c["municipality_no"]: c["name"] for c in centrality_rows}
    years = sorted({e["year"] for e in establishments})

    overview = []
    for year in years:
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

    centres = municipality_centres(establishments)
    local = {year: local_hhi(establishments, revenue, links, centrality, centres, year) for year in years}

    flags = local_flags(local, muni_names) + tender_flags(read("tenders.csv"), links, muni_names)
    flags += dominance_flags(establishments, revenue, links, centrality, centres, years, names, muni_names)
    flags.sort(key=lambda f: f.severity, reverse=True)
    return overview, [as_row(f) for f in flags]