import math
from configuration import DETOUR_FACTOR, DRIVE_SPEED_KMH, CATCHMENT_MINUTES

# Calculating the aerial (sircle) distance between 2 point in km using the Haversine formula
def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:

    r = 6371.0 # Earth's radius in km
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)

    a = (math.sin(delta_lat / 2) ** 2 +
        math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
        math.sin(delta_lon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return r * c

# Converting aerial distance into estimated driving time in minutes
# using DRIVE_SPEED_KMH (55 km/h) and DETOUR_FACTOR (1.3) from configuration
def estimate_drive_time_minutes(distance_km: float) -> float:
    real_distance_km = distance_km * DETOUR_FACTOR
    hours = real_distance_km / DRIVE_SPEED_KMH
    return hours * 60.0

# Looks up the maximum driving-time market radius (in minutes)
# based on the municipality's SSB centrality score.
def get_catchment_minutes(centrality_index: int) -> float:
    for threshold, minutes in CATCHMENT_MINUTES:
        if centrality_index >= threshold:
            return float(minutes)
    return 45.0 # Fallback for rural areas