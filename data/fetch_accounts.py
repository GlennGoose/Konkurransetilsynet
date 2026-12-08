"""Revenue for the companies in input_real/units.csv, from Regnskapsregisteret.

Only company accounts are used, not group accounts, so revenue isn't counted twice.
Run after data/fetch_brreg.py: python data/fetch_accounts.py
"""
import csv
from pathlib import Path

import requests

OUT = Path(__file__).parent.parent / "input_real"
API = "https://data.brreg.no/regnskapsregisteret/regnskap/"
YEARS = [2023, 2024, 2025]


def get_revenue(orgnr):
    r = requests.get(API + orgnr, timeout=10)
    if r.status_code != 200:
        return {}
    revenue = {}
    for report in r.json():
        if report.get("regnskapstype", "SELSKAP") != "SELSKAP":
            continue
        try:
            year = int(report["regnskapsperiode"]["tilDato"][:4])
            revenue[year] = int(report["resultatregnskapResultat"]["driftsresultat"]
                                ["driftsinntekter"]["sumDriftsinntekter"])
        except (KeyError, TypeError):
            continue
    return revenue


def fetch():
    with open(OUT / "units.csv", encoding="utf-8-sig") as f:
        companies = sorted({u["orgnr"] for u in csv.DictReader(f)})

    rows = []
    missing = 0
    for orgnr in companies:
        revenue = get_revenue(orgnr)
        if not revenue:
            missing += 1
        for year in YEARS:
            if year in revenue:
                rows.append([year, orgnr, revenue[year]])

    with open(OUT / "accounts.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["year", "orgnr", "revenue"])
        w.writerows(rows)

    print("accounts.csv : ", len(rows), " rows")
    print("Companies without accounts: ", missing, " of ", len(companies))


if __name__ == "__main__":
    fetch()
