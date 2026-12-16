from __future__ import annotations
import math  # Standard library: sin, cos, sqrt, atan2, radians
from config import DETOUR_FACTOR, DRIVE_SPEED_KMH, CATCHMENT_MINUTES  # Your settings: road-vs-straight-line factor, average speed, and the centrality-to-radius table

# Calculating the aerial (sircle) distance between 2 point in km using the Haversine formula
def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:  # Straight-line distance over the Earth's surface between two lat/lon points, in km. Takes degrees as input

    r = 6371.0 # Earth's radius in km  # Mean radius; treats the Earth as a perfect sphere, which is accurate to about 0.5%
    delta_lat = math.radians(lat2 - lat1)  # Difference in latitude, converted from degrees to radians (the math functions need radians)
    delta_lon = math.radians(lon2 - lon1)  # Same for longitude

    a = (math.sin(delta_lat / 2) ** 2 +  # Haversine formula: "a" is the squared half-chord length between the points.
        math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *  # The cos terms shrink the longitude difference at high latitudes,
        math.sin(delta_lon / 2) ** 2)  # because meridians converge towards the poles (important in Norway)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))  # Converts "a" into the angle between the points, as seen from the Earth's centre

    return r * c  # Arc length = radius times angle, which gives km

# Converting aerial distance into estimated driving time in minutes
# using DRIVE_SPEED_KMH (55 km/h) and DETOUR_FACTOR (1.3) from configuration
def estimate_drive_time_minutes(distance_km: float) -> float:  # Rough drive time from a straight-line distance, without needing a routing service
    real_distance_km = distance_km * DETOUR_FACTOR  # Roads are longer than straight lines; 1.3 means 30% longer
    hours = real_distance_km / DRIVE_SPEED_KMH  # Time = distance / speed
    return hours * 60.0  # Convert hours to minutes

# Looks up the maximum driving-time market radius (in minutes)
# based on the municipality's SSB centrality score.
def get_catchment_minutes(centrality_index: int | None) -> float:  # Gives the drive-time radius that defines the local market for a municipality
    if centrality_index is None:
        centrality_index = 500
    # Gives the drive-time radius that defines the local market for a municipality
    for threshold, minutes in CATCHMENT_MINUTES:  # CATCHMENT_MINUTES is a list of (threshold, minutes) pairs, checked in order
        if centrality_index >= threshold:  # The first threshold the municipality reaches decides the radius
            return float(minutes)
    return 45.0 # Fallback for rural areas  # Used if no threshold was reached, i.e. the least central municipalities