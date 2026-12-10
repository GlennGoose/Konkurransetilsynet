"""Market weights and local markets based on drive time."""
from __future__ import annotations

from dataclasses import dataclass
from statistics import median
from typing import Dict, List, Tuple

from analysis.concentration import hhi, shares_from_weights
from analysis.geo import estimate_drive_time_minutes, get_catchment_minutes, haversine_distance


@dataclass
class Weighted:
    """An establishment together with its group and weight (used by changes.py)."""
    est: object
    group: str
    weight: float


def company_revenue(revenue, year, orgnr):
    """Looks up revenue whether the year is stored as text, as a number or not at all."""
    for key in ((year, orgnr), (str(year), orgnr), (int(year), orgnr), orgnr):
        if key in revenue:
            return revenue[key]
    return None


def establishment_weights(establishments, revenue, year):
    """Splits each company's revenue across its establishments by employees.

    Companies without accounts get employees times the median revenue per employee.
    Returns {est_id: weight}.
    """
    rows = [e for e in establishments if str(e.get("year", year)) == str(year)]

    employees = {}
    for e in rows:
        employees[e["orgnr"]] = employees.get(e["orgnr"], 0) + float(e["employees"])

    per_employee = []
    for orgnr, n in employees.items():
        value = company_revenue(revenue, year, orgnr)
        if value is not None and n > 0:
            per_employee.append(value / n)
    fallback = median(per_employee) if per_employee else 0.0

    weights = {}
    for e in rows:
        orgnr = e["orgnr"]
        n = float(e["employees"])
        value = company_revenue(revenue, year, orgnr)
        if value is not None and employees[orgnr] > 0:
            weights[e["est_id"]] = value * n / employees[orgnr]
        else:
            weights[e["est_id"]] = n * fallback
    return weights


# Finds all establishments within a drive-time radius
# (max_minutes) from a municipality centre.
def find_competitors_in_catchment(
    target_lat: float,
    target_lon: float,
    max_minutes: float,
    establishments: List,
) -> List:
    competitors = []
    for est in establishments:
        dist_km = haversine_distance(target_lat, target_lon, est.lat, est.lon)
        drive_mins = estimate_drive_time_minutes(dist_km)
        if drive_mins <= max_minutes:
            competitors.append(est)
    return competitors


# Computes local market concentration (HHI) for a municipality's catchment area.
# Returns: (market_hhi, competitor_count, catchment_minutes)
def calculate_local_market_hhi(
    municipality_no: str,
    year: int,
    centrality_map: Dict[str, int],
    municipality_coords: Dict[str, Tuple[float, float]],
    year_establishments: List,
    establishment_revenues: Dict[str, float],
    orgnr_to_group: Dict[str, str] | None = None,
) -> Tuple[float, int, float]:
    _ = year

    centrality_score = centrality_map.get(municipality_no, 500)
    catchment_mins = get_catchment_minutes(centrality_score)

    if municipality_no not in municipality_coords:
        return 0.0, 0, catchment_mins

    center_lat, center_lon = municipality_coords[municipality_no]

    # Filter competitors within the drive-time boundary
    competitors = find_competitors_in_catchment(
        center_lat, center_lon, catchment_mins, year_establishments
    )

    # The municipality's own establishments always belong to its market
    for est in year_establishments:
        if getattr(est, "municipality_no", None) == municipality_no and est not in competitors:
            competitors.append(est)

    if not competitors:
        return 0.0, 0, catchment_mins

    # Sum revenue per group (or per company when no group is given)
    group_revenues: Dict[str, float] = {}
    for est in competitors:
        if isinstance(est, dict):
            est_id = str(est["est_id"])
            orgnr = str(est["orgnr"])
        else:
            est_id = str(est.est_id)
            orgnr = str(est.orgnr)

        rev = float(establishment_revenues.get(est_id, 0.0))
        group = str(orgnr_to_group.get(orgnr, orgnr)) if orgnr_to_group else orgnr
        group_revenues[group] = group_revenues.get(group, 0.0) + rev

    if sum(group_revenues.values()) == 0:
        return 0.0, len(competitors), catchment_mins

    # Market shares and HHI
    shares = shares_from_weights(group_revenues)
    market_hhi = hhi(shares)

    return market_hhi, len(competitors), catchment_mins