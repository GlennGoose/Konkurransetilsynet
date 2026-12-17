"""Sensitivity analysis: does a flag survive other reasonable settings?

Runs the whole analysis many times with different values for the settings that are
judgement calls (detour factor, speed, market radius, screening thresholds), and counts
in how many runs each flag shows up. Flags that appear in almost every run are robust.

Run from the project folder:   python -m analysis.sensitivity
"""
import csv
import itertools
from contextlib import contextmanager

import config
from analysis import geo
from analysis.pipeline import run_analysis

# Each setting is tried with a lower value, the normal value and a higher value.  # The settings and thresholds to vary: 3 values for each of 4 settings gives 3^4 = 81 runs.
DETOUR_FACTORS = [1.1, 1.3, 1.6]
SPEEDS_KMH = [45.0, 55.0, 70.0]
CATCHMENT_SCALES = [0.5, 1.0, 1.5]       # multiplies the drive-time radius
SCREEN_SCALES = [0.8, 1.0, 1.2]          # multiplies the required HHI increase

ROBUST = 0.9                             # share of runs a flag must appear in to be called robust
FRAGILE = 0.5                            # below this share it is called fragile


@contextmanager
def settings(detour, speed, catchment_scale, screen_scale):  # Temporarily overrides the config values for the duration of a `with` block, then always restores the originals.
    """Temporarily changes the settings. geo.py copied some of them when it was imported,
    so those are changed in geo as well. Everything is restored afterwards."""
    base_catchment = list(config.CATCHMENT_MINUTES)
    base_screen = list(config.SCREEN_RULES)
    saved = (config.DETOUR_FACTOR, config.DRIVE_SPEED_KMH, geo.DETOUR_FACTOR, geo.DRIVE_SPEED_KMH,
             geo.CATCHMENT_MINUTES, config.CATCHMENT_MINUTES, config.SCREEN_RULES)
    try:
        config.DETOUR_FACTOR = geo.DETOUR_FACTOR = detour
        config.DRIVE_SPEED_KMH = geo.DRIVE_SPEED_KMH = speed
        config.CATCHMENT_MINUTES = geo.CATCHMENT_MINUTES = [(t, m * catchment_scale) for t, m in base_catchment]
        config.SCREEN_RULES = [(level, increase * screen_scale) for level, increase in base_screen]
        yield
    finally:
        (config.DETOUR_FACTOR, config.DRIVE_SPEED_KMH, geo.DETOUR_FACTOR, geo.DRIVE_SPEED_KMH,
         geo.CATCHMENT_MINUTES, config.CATCHMENT_MINUTES, config.SCREEN_RULES) = saved


def flag_key(flag):  # Identifies a flag by year, flag type and municipality, so the same flag can be recognised across runs.
    return (str(flag["year"]), flag["flag_type"], flag["municipality_no"])


def run_sensitivity(nace_prefix=config.DEFAULT_NACE_PREFIX):  # Runs the full analysis under every setting combination and counts how often each flag appears.
    """Returns one row per flag that appeared in at least one run, most robust first."""
    runs = 0
    seen = {}
    info = {}
    for detour, speed, catchment, screen in itertools.product(
            DETOUR_FACTORS, SPEEDS_KMH, CATCHMENT_SCALES, SCREEN_SCALES):
        with settings(detour, speed, catchment, screen):
            _, flags = run_analysis(nace_prefix)
        runs += 1
        for flag in flags:
            key = flag_key(flag)
            seen[key] = seen.get(key, 0) + 1
            info.setdefault(key, flag["entity_name"])

    # In the normal setting (the middle value of each list) which flags do we actually report?  # One extra run with the normal settings, to see which flags are in the real reported result.
    with settings(config.DETOUR_FACTOR, config.DRIVE_SPEED_KMH, 1.0, 1.0):
        _, normal = run_analysis(nace_prefix)
    normal_keys = {flag_key(f) for f in normal}

    rows = []  # Builds one result row per flag: the share of runs it appeared in and a verdict (robust at 90% or more, fragile below 50%, otherwise medium).
    for key, count in seen.items():
        share = count / runs
        rows.append({
            "year": key[0], "flag_type": key[1], "municipality_no": key[2], "municipality": info[key],
            "runs_flagged": count, "runs_total": runs, "share": round(share, 2),
            "in_normal_setting": key in normal_keys,
            "verdict": "robust" if share >= ROBUST else ("fragile" if share < FRAGILE else "medium"),
        })
    rows.sort(key=lambda r: (-r["share"], r["year"], r["municipality_no"]))  # Most robust first, with year and municipality as tie-breakers.
    return rows


def write_csv(rows, path=None):  # Saves the result rows to output/sensitivity.csv (or another path) and returns the path.
    path = path or (config.OUTPUT_DIR / "sensitivity.csv")
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return path
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return path


if __name__ == "__main__":  # Runs only when the file is executed directly (python -m analysis.sensitivity): runs the analysis, prints a summary and writes the CSV.
    result = run_sensitivity()
    reported = [r for r in result if r["in_normal_setting"]]
    runs_total = len(DETOUR_FACTORS) * len(SPEEDS_KMH) * len(CATCHMENT_SCALES) * len(SCREEN_SCALES)  # 3 * 3 * 3 * 3 = 81 runs, also correct when no flags exist
    print(f"{runs_total} runs. Flags reported in the normal setting: {len(reported)}")  # same output as before
    for verdict in ("robust", "medium", "fragile"):
        count = sum(1 for r in reported if r["verdict"] == verdict)
        print(f"  {verdict:8s} {count}")
    print("Least robust of the reported flags:")
    for r in sorted(reported, key=lambda r: r["share"])[:5]:
        print(f"  {r['year']} {r['municipality']:15s} {r['flag_type']:32s} in {r['share']:.0%} of runs")
    print("Written to", write_csv(result))