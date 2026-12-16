"""Tender concentration: HHI on won contract value per buyer municipality."""
import config
from analysis.concentration import hhi, shares_from_weights
from analysis.flags import TENDER_INCREASE, Flag, severity
from analysis.ownership import group_map


def tender_hhi(tenders, links, year):  # Computes the HHI of won contract value for each buyer municipality in one year, with winners merged into owner groups.
    """Returns {municipality_no: (hhi, number of tenders)} for one year."""
    rows = [t for t in tenders if t["year"] == year and t["municipality_no"]]  # This year's tenders that have a buyer municipality.
    groups = group_map(links, int(year), {t["winner_orgnr"] for t in rows})  # Owner group of each winning company.

    won = {}  # Contract value won per group, per municipality.
    counts = {}  # Number of tenders per municipality.
    for t in rows:
        muni = t["municipality_no"]
        winner = groups.get(t["winner_orgnr"], t["winner_orgnr"])
        won.setdefault(muni, {})
        won[muni][winner] = won[muni].get(winner, 0.0) + float(t["value_nok"])
        counts[muni] = counts.get(muni, 0) + 1

    return {muni: (hhi(shares_from_weights(w)), counts[muni]) for muni, w in won.items()}  # Turns the contract values into shares, then HHI, for each municipality.


def tender_flags(tenders, links, muni_names):  # Compares each year with the previous one and flags municipalities where tender concentration rose sharply.
    """Flags buyer municipalities where tender HHI rose a lot from the year before."""
    years = sorted({t["year"] for t in tenders})
    flags = []
    for before_year, year in zip(years, years[1:]):
        if int(year) - int(before_year) != 1:
            continue
        before = tender_hhi(tenders, links, before_year)
        after = tender_hhi(tenders, links, year)
        for muni, (value, count) in after.items():
            if count < config.TENDER_MIN_COUNT or muni not in before:  # Skip municipalities with too few tenders, or with no earlier year to compare against.
                continue
            old = before[muni][0]
            delta = value - old
            if delta >= config.TENDER_DELTA_HHI:  # Flag only if the HHI rose by at least the threshold in config.
                flags.append(Flag(
                    year=int(year),
                    flag_type=TENDER_INCREASE,
                    entity=muni,
                    entity_name=muni_names.get(muni, muni),
                    severity=severity(value, delta),
                    hhi_before=round(old),
                    hhi_after=round(value),
                    delta=round(delta),
                    explanation=f"Tender HHI rose from {old:.0f} to {value:.0f} ({count} tenders)",
                ))
    return flags