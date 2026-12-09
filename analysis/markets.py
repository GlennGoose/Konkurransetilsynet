"""Here we have the revenue weights per establishment that are used to compute market shares."""
from __future__ import annotations
from statistics import median
from typing import Dict, List, Tuple

from model.entities import Establishment
from analysis.geo import (haversine_distance,
                          estimate_drive_time_minutes,
                          get_catchment_minutes,)
from analysis.concentration import shares_from_weights, hhi

def establishment_weights(establishments, revenue, year):
    """Split each company's revenue across its establishments by number of employees. We use rows from estalbishments.csv for establishments.
   {(year, orgnr): revenue} from accounts.csv for revenue, companies without accounts get employees x median revenue per employee and
    returns is {est_id: weight}."""
    year = str(year)
    rows = [e for e in establishments if e["year"] == year]

    employees = {} # Here we have total employees per company for this year
    for e in rows:
        employees[e["orgnr"]] = employees.get(e["orgnr"], 0) + int(e["employees"])

    per_employee = [revenue[(year, orgnr)] / n for orgnr, n in employees.items()  # Here we use median revenue per employee, for companies without accounts.
                    if (year, orgnr) in revenue and n > 0]
    fallback = median(per_employee) if per_employee else 0.0

    weights = {}
    for e in rows:
        orgnr, n = e["orgnr"], int(e["employees"])
        if (year, orgnr) in revenue and employees[orgnr] > 0:
            weights[e["est_id"]] = revenue[(year, orgnr)] * n / employees[orgnr]
        else:
            weights[e["est_id"]] = n * fallback
    return weights

# Finding all active establishments located within a drive-time radius
# (max_minutes) from a target municipality center.
def find_competitors_in_catchment(
    target_lat: float,
    target_lon: float,
    max_minutes: float,
    establishments: List[Establishment],
) -> List[Establishment]:

    competitors = []
    for est in establishments:
        dist_km = haversine_distance(target_lat, target_lon, est.lat, est.lon)
        drive_mins = estimate_drive_time_minutes(dist_km)
        if drive_mins <= max_minutes: competitors.append(est)
    return competitors

# Computes local market concentration (HHI) for a municipality's catchment area.
# Returns: (market_hhi, competitor_count, catchment_minutes)
def calculate_local_market_hhi(
    municipality_no: str,
    year: int,
    centrality_map: Dict[str, int],
    municipality_coords: Dict[str, Tuple[float, float]],
    year_establishments: List[Establishment],
    establishment_revenues: Dict[str, float],
    orgnr_to_group: Dict[str, str] | None = None,
) -> Tuple[float, int, float]:
    _ = year

    centrality_score = centrality_map.get(municipality_no, 500)
    catchment_mins = get_catchment_minutes(centrality_score)

    if municipality_no not in municipality_coords:
        return 0.0, 0, catchment_mins

    center_lat, center_lon = municipality_coords[municipality_no]

# Filter competitors within the driving-time boundary

    competitors = find_competitors_in_catchment(
    center_lat, center_lon, catchment_mins, year_establishments
)

    if not competitors: return 0.0, 0, catchment_mins


# Aggregate competitor revenue by orgnr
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

    if not group_revenues or sum(group_revenues.values()) == 0:
        return 0.0, len(competitors), catchment_mins


# Calculate market shares and HHI

    weights = list(group_revenues.values())
    if sum(weights) == 0:
        return 0.0, len(competitors), catchment_mins

    shares = shares_from_weights(group_revenues)
    market_hhi = hhi(shares)

    return market_hhi, len(competitors), catchment_mins