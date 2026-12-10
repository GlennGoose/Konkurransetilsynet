"""Dominance screen: one group holds a large share of a local market for several years in a row."""
from types import SimpleNamespace

import config
from analysis.concentration import hhi, shares_from_weights
from analysis.flags import DOMINANCE, Flag
from analysis.geo import get_catchment_minutes
from analysis.markets import establishment_weights, find_competitors_in_catchment
from analysis.ownership import group_map


def is_dominant(share, lead):
    """True when the largest group has a big enough share and a big enough lead over number two."""
    return share >= config.DOMINANCE_SHARE and lead >= config.DOMINANCE_LEAD


def local_shares(muni, centrality, centres, sites, weights, groups):
    """Market shares (in %) per group in the local market of one municipality.

    Uses the same market definition as calculate_local_market_hhi in markets.py:
    everything within the drive-time radius, plus the municipality's own establishments.
    Returns ({group: share}, number of establishments in the market).
    """
    if muni not in centres:
        return {}, 0
    minutes = get_catchment_minutes(centrality.get(muni, 500))
    lat, lon = centres[muni]
    members = find_competitors_in_catchment(lat, lon, minutes, sites)
    for site in sites:
        if site.municipality_no == muni and site not in members:
            members.append(site)

    revenue_by_group = {}
    for site in members:
        group = groups.get(site.orgnr, site.orgnr)
        revenue_by_group[group] = revenue_by_group.get(group, 0.0) + weights.get(site.est_id, 0.0)
    if sum(revenue_by_group.values()) == 0:
        return {}, len(members)
    return shares_from_weights(revenue_by_group), len(members)


def leaders_by_year(establishments, revenue, links, centrality, centres, years):
    """{year: {municipality: (leading group, its share, lead over number two, HHI)}}."""
    result = {}
    for year in years:
        rows = [e for e in establishments if e["year"] == year]
        sites = [
            SimpleNamespace(est_id=e["est_id"], orgnr=e["orgnr"], municipality_no=e["municipality_no"],
                            lat=float(e["lat"]), lon=float(e["lon"]))
            for e in rows
        ]
        weights = establishment_weights(establishments, revenue, year)
        groups = group_map(links, int(year), {e["orgnr"] for e in rows})

        result[year] = {}
        for muni in centres:
            shares, count = local_shares(muni, centrality, centres, sites, weights, groups)
            if count < config.MIN_ESTABLISHMENTS or not shares:
                continue
            ranked = sorted(shares.items(), key=lambda item: item[1], reverse=True)
            leader, share = ranked[0]
            second = ranked[1][1] if len(ranked) > 1 else 0.0
            result[year][muni] = (leader, share, share - second, hhi(shares))
    return result


def dominance_flags(establishments, revenue, links, centrality, centres, years, names, muni_names):
    """Flags local markets where the same group has been dominant for DOMINANCE_YEARS years in a row."""
    leaders = leaders_by_year(establishments, revenue, links, centrality, centres, years)
    needed = config.DOMINANCE_YEARS
    flags = []
    for i, year in enumerate(years):
        if i + 1 < needed:
            continue
        window = years[i + 1 - needed: i + 1]
        for muni, (leader, share, lead, level) in leaders[year].items():
            same_leader_all_years = all(
                muni in leaders[y] and leaders[y][muni][0] == leader and is_dominant(leaders[y][muni][1], leaders[y][muni][2])
                for y in window
            )
            if not same_leader_all_years:
                continue
            company = names.get(leader, leader)
            flags.append(Flag(
                year=int(year),
                flag_type=DOMINANCE,
                entity=muni,
                entity_name=muni_names.get(muni, muni),
                severity=round(share / 100.0, 2),
                hhi_before=round(level),
                hhi_after=round(level),
                delta=0,
                explanation=(f"{company} holds {share:.0f}% of the local market, {lead:.0f} points "
                             f"ahead of number two, for {needed} years in a row"),
                evidence=[f"{y}: {leaders[y][muni][1]:.0f}% share" for y in window],
            ))
    return flags