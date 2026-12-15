"""Dominance screen: one group holds a large share of a local market for several years in a row."""
from types import SimpleNamespace  # Lightweight object with attributes; used below to build simple "site" records

import config  # Your thresholds (DOMINANCE_SHARE, DOMINANCE_LEAD, DOMINANCE_YEARS, MIN_ESTABLISHMENTS)
from analysis.concentration import hhi, shares_from_weights  # The two functions from the previous file
from analysis.flags import DOMINANCE, Flag  # Flag type constant and the Flag record that the screen outputs
from analysis.geo import get_catchment_minutes  # Converts a municipality's centrality into a drive-time radius
from analysis.markets import establishment_weights, find_competitors_in_catchment  # Revenue weight per establishment; finds sites within a radius
from analysis.ownership import group_map  # Maps each orgnr to its owner group in a given year


def is_dominant(share, lead):  # Yes/no test for one market in one year
    """True when the largest group has a big enough share and a big enough lead over number two."""
    return share >= config.DOMINANCE_SHARE and lead >= config.DOMINANCE_LEAD  # Both conditions must hold: a high share AND a clear gap to the runner-up


def local_shares(muni, centrality, centres, sites, weights, groups):  # Builds the local market around one municipality and returns each group's share
    """Market shares (in %) per group in the local market of one municipality.

    Uses the same market definition as calculate_local_market_hhi in markets.py:
    everything within the drive-time radius, plus the municipality's own establishments.
    Returns ({group: share}, number of establishments in the market).
    """
    if muni not in centres:  # No coordinates for this municipality, so a market cannot be defined
        return {}, 0
    minutes = get_catchment_minutes(centrality.get(muni, 500))  # Drive-time radius; less central municipalities get a different radius. 500 is the default if centrality is missing
    lat, lon = centres[muni]  # The municipality's centre point
    members = find_competitors_in_catchment(lat, lon, minutes, sites)  # All establishments within the drive-time radius
    for site in sites:  # Make sure the municipality's own establishments are always included,
        if site.municipality_no == muni and site not in members:  # even if they fall outside the radius
            members.append(site)

    revenue_by_group = {}  # Total revenue per owner group in this market
    for site in members:
        group = groups.get(site.orgnr, site.orgnr)  # Owner group of the establishment; falls back to the company itself if it has no group
        revenue_by_group[group] = revenue_by_group.get(group, 0.0) + weights.get(site.est_id, 0.0)  # Add this establishment's revenue to its group's total
    if sum(revenue_by_group.values()) == 0:  # Establishments exist but there is no revenue to base shares on
        return {}, len(members)
    return shares_from_weights(revenue_by_group), len(members)  # Convert revenue to % shares; also return the establishment count (used as a size filter later)


def leaders_by_year(establishments, revenue, links, centrality, centres, years):  # Finds the market leader in every municipality, for every year
    """{year: {municipality: (leading group, its share, lead over number two, HHI)}}."""
    result = {}
    for year in years:
        rows = [e for e in establishments if e["year"] == year]  # Only this year's establishments
        sites = [  # Convert each row (a dict) into an object with attributes, which is what the market functions expect
            SimpleNamespace(est_id=e["est_id"], orgnr=e["orgnr"], municipality_no=e["municipality_no"],
                            lat=float(e["lat"]), lon=float(e["lon"]))
            for e in rows
        ]
        weights = establishment_weights(establishments, revenue, year)  # Revenue weight per establishment for this year
        groups = group_map(links, int(year), {e["orgnr"] for e in rows})  # Ownership structure as it was this year, for the companies present

        result[year] = {}
        for muni in centres:  # Check every municipality
            shares, count = local_shares(muni, centrality, centres, sites, weights, groups)
            if count < config.MIN_ESTABLISHMENTS or not shares:  # Skip markets that are too small or have no usable data
                continue
            ranked = sorted(shares.items(), key=lambda item: item[1], reverse=True)  # Groups sorted from largest to smallest share
            leader, share = ranked[0]  # The largest group and its share
            second = ranked[1][1] if len(ranked) > 1 else 0.0  # Number two's share; 0 if the leader is alone
            result[year][muni] = (leader, share, share - second, hhi(shares))  # Store leader, share, lead in percentage points, and the market's HHI
    return result


def dominance_flags(establishments, revenue, links, centrality, centres, years, names, muni_names):  # Main function: turns the yearly leader data into flags
    """Flags local markets where the same group has been dominant for DOMINANCE_YEARS years in a row."""
    leaders = leaders_by_year(establishments, revenue, links, centrality, centres, years)  # Step 1: compute leaders for all years
    needed = config.DOMINANCE_YEARS  # How many consecutive years are required
    flags = []
    for i, year in enumerate(years):
        if i + 1 < needed:  # Not enough earlier years yet to form a full window
            continue
        window = years[i + 1 - needed: i + 1]  # The last `needed` years ending at this year (a rolling window)
        for muni, (leader, share, lead, level) in leaders[year].items():  # Take each market's leader in the current year
            same_leader_all_years = all(  # True only if, in every year of the window, the same group led and met the dominance test
                muni in leaders[y] and leaders[y][muni][0] == leader and is_dominant(leaders[y][muni][1], leaders[y][muni][2])
                for y in window
            )
            if not same_leader_all_years:
                continue
            company = names.get(leader, leader)  # Readable name for the leader
            flags.append(Flag(  # Create one flag for this market and year
                year=int(year),
                flag_type=DOMINANCE,
                entity=muni,
                entity_name=muni_names.get(muni, muni),
                severity=round(share / 100.0, 2),  # Share as a 0-1 score: higher share means more severe
                hhi_before=round(level),  # HHI is the same before and after, since this is a level screen and not a merger test
                hhi_after=round(level),
                delta=0,  # No change in HHI, for the same reason
                explanation=(f"{company} holds {share:.0f}% of the local market, {lead:.0f} points "
                             f"ahead of number two, for {needed} years in a row"),
                evidence=[f"{y}: {leaders[y][muni][1]:.0f}% share" for y in window],  # One line per year in the window, showing the leader's share
            ))
    return flags