"""Market weights and local markets based on drive time."""  # Module docstring: builds revenue weights per establishment and defines local markets
from __future__ import annotations  # Lets type hints be evaluated lazily, which allows the `Dict[str, str] | None` syntax further down on older Python versions

from dataclasses import dataclass  # Auto-generates __init__ etc. for simple data classes
from statistics import median  # Used for the fallback revenue per employee
from typing import Dict, List, Tuple  # Type hints only

from analysis.concentration import hhi, shares_from_weights  # Share and HHI calculations from the concentration file
from analysis.geo import estimate_drive_time_minutes, get_catchment_minutes, haversine_distance  # Distance, drive time and radius helpers from the geo file


@dataclass
class Weighted:  # Container that bundles an establishment with its owner group and weight
    """An establishment together with its group and weight (used by changes.py)."""
    est: object  # The establishment record
    group: str  # Owner group (this is what `before.group != after.group` compared in the events file)
    weight: float  # Its revenue weight


def company_revenue(revenue, year, orgnr):  # Looks up a company's revenue, whatever format the key was stored in
    """Looks up revenue whether the year is stored as text, as a number or not at all."""
    for key in ((year, orgnr), (str(year), orgnr), (int(year), orgnr), orgnr):  # Tries the key as given, then year as text, then year as integer, then orgnr alone (no year)
        if key in revenue:
            return revenue[key]  # Returns the first match
    return None  # None means "no accounts found", which is handled differently from a revenue of 0


def establishment_weights(establishments, revenue, year):  # Estimates revenue for each establishment, since accounts exist per company and not per establishment
    """Splits each company's revenue across its establishments by employees.

    Companies without accounts get employees times the median revenue per employee.
    Returns {est_id: weight}.
    """
    rows = [e for e in establishments if str(e.get("year", year)) == str(year)]  # Keep only this year's establishments (rows without a year field are assumed to belong to this year)

    employees = {}  # Total employees per company, summed over all its establishments
    for e in rows:
        employees[e["orgnr"]] = employees.get(e["orgnr"], 0) + float(e["employees"])

    per_employee = []  # Revenue per employee for each company that has accounts
    for orgnr, n in employees.items():
        value = company_revenue(revenue, year, orgnr)
        if value is not None and n > 0:  # Need both accounts and at least one employee to avoid division by zero
            per_employee.append(value / n)
    fallback = median(per_employee) if per_employee else 0.0  # Typical revenue per employee, used for companies without accounts. The median is robust to outliers. 0 if no company has accounts at all

    weights = {}
    for e in rows:
        orgnr = e["orgnr"]
        n = float(e["employees"])  # This establishment's employees
        value = company_revenue(revenue, year, orgnr)
        if value is not None and employees[orgnr] > 0:
            weights[e["est_id"]] = value * n / employees[orgnr]  # Company revenue times this establishment's share of the company's employees
        else:
            weights[e["est_id"]] = n * fallback  # No accounts: employees times the median revenue per employee
    return weights


# Finds all establishments within a drive-time radius
# (max_minutes) from a municipality centre.
def find_competitors_in_catchment(  # Returns every establishment that can be reached from the centre point within max_minutes
    target_lat: float,
    target_lon: float,
    max_minutes: float,
    establishments: List,
) -> List:
    competitors = []
    for est in establishments:
        dist_km = haversine_distance(target_lat, target_lon, est.lat, est.lon)  # Straight-line distance in km
        drive_mins = estimate_drive_time_minutes(dist_km)  # Converted to estimated drive time
        if drive_mins <= max_minutes:  # Inside the radius, so it counts as a competitor
            competitors.append(est)
    return competitors


# Computes local market concentration (HHI) for a municipality's catchment area.
# Returns: (market_hhi, competitor_count, catchment_minutes)
def calculate_local_market_hhi(  # Full pipeline for one municipality: define the market, sum revenue per group, compute HHI
    municipality_no: str,
    year: int,
    centrality_map: Dict[str, int],
    municipality_coords: Dict[str, Tuple[float, float]],
    year_establishments: List,
    establishment_revenues: Dict[str, float],
    orgnr_to_group: Dict[str, str] | None = None,  # Optional: if omitted, each company counts as its own group
) -> Tuple[float, int, float]:
    _ = year  # `year` is not used in the function; this line just stops linters from warning about an unused argument

    centrality_score = centrality_map.get(municipality_no, 500)  # Centrality score, defaulting to 500 if missing
    catchment_mins = get_catchment_minutes(centrality_score)  # Convert the score to a drive-time radius

    if municipality_no not in municipality_coords:  # No centre point, so no market can be defined
        return 0.0, 0, catchment_mins

    center_lat, center_lon = municipality_coords[municipality_no]

    # Filter competitors within the drive-time boundary
    competitors = find_competitors_in_catchment(
        center_lat, center_lon, catchment_mins, year_establishments
    )

    # The municipality's own establishments always belong to its market
    for est in year_establishments:
        if getattr(est, "municipality_no", None) == municipality_no and est not in competitors:  # getattr with a default avoids a crash if the object has no such attribute
            competitors.append(est)

    if not competitors:  # Empty market
        return 0.0, 0, catchment_mins

    # Sum revenue per group (or per company when no group is given)
    group_revenues: Dict[str, float] = {}
    for est in competitors:
        if isinstance(est, dict):  # Handles establishments stored either as dicts...
            est_id = str(est["est_id"])
            orgnr = str(est["orgnr"])
        else:  # ...or as objects with attributes
            est_id = str(est.est_id)
            orgnr = str(est.orgnr)

        rev = float(establishment_revenues.get(est_id, 0.0))  # This establishment's weight, 0 if missing
        group = str(orgnr_to_group.get(orgnr, orgnr)) if orgnr_to_group else orgnr  # Owner group if a mapping exists, otherwise the company itself
        group_revenues[group] = group_revenues.get(group, 0.0) + rev  # Add to the group's total

    if sum(group_revenues.values()) == 0:  # No revenue, so shares are undefined
        return 0.0, len(competitors), catchment_mins

    # Market shares and HHI
    shares = shares_from_weights(group_revenues)  # Revenue to % shares
    market_hhi = hhi(shares)  # Then to HHI on the 0-10 000 scale

    return market_hhi, len(competitors), catchment_mins  # HHI, number of establishments in the market, and the radius used