"""Fetches revenue for the companies in input/units.csv from Regnskapsregisteret.

We only use the company's own accounts and skip group accounts. A group account
also includes the subsidiaries, so the same revenue would end up counted twice.

Run this after data/fetch_brreg.py: python data/fetch_accounts.py
"""
import csv
from pathlib import Path

import requests

OUT = Path(__file__).parent.parent / "input"
API = "https://data.brreg.no/regnskapsregisteret/regnskap/"
YEARS = [2023, 2024, 2025]


def get_revenue(orgnr):
    """Looks up one company and returns its revenue per year, like {2023: 150000000}.

    If the company has no accounts in the register, it returns an empty dict.
    """
    r = requests.get(API + orgnr, timeout=10)
    if r.status_code != 200:
        return {}

    revenue = {}
    for report in r.json():
        # A company can have both its own accounts and group accounts, we only want its own
        if report.get("regnskapstype", "SELSKAP") != "SELSKAP":
            continue
        # The revenue is nested quite deep in the JSON. If a report is missing
        # some of these fields, we just skip it instead of crashing
        try:
            year = int(report["regnskapsperiode"]["tilDato"][:4])
            revenue[year] = int(report["resultatregnskapResultat"]["driftsresultat"]
                                ["driftsinntekter"]["sumDriftsinntekter"])
        except (KeyError, TypeError):
            continue
    return revenue


def fetch():
    # Start with the companies that fetch_brreg.py found
    with open(OUT / "units.csv", encoding="utf-8-sig") as f:
        companies = sorted({u["orgnr"] for u in csv.DictReader(f)})

    rows = []
    missing = 0
    for orgnr in companies:
        revenue = get_revenue(orgnr)
        if not revenue:
            missing += 1
        # The register can have older years too, but we only need the ones we analyse
        for year in YEARS:
            if year in revenue:
                rows.append([year, orgnr, revenue[year]])

    with open(OUT / "accounts.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["year", "orgnr", "revenue"])
        w.writerows(rows)

    # Companies without accounts aren't removed. They get an estimated revenue
    # later in analysis/markets.py, based on how many employees they have
    print("accounts.csv : ", len(rows), " rows")
    print("Companies without accounts: ", missing, " of ", len(companies))


if __name__ == "__main__":
    fetch()