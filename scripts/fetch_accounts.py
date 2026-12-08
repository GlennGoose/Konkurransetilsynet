"""Steg 4: Henter driftsinntekter fra Regnskapsregisteret for selskapene i
input_real/units.csv og skriver input_real/accounts.csv (year, orgnr, revenue).

Kjør fra prosjektmappen:  python data/fetch_accounts.py
"""
import csv
from pathlib import Path

import requests

DATA = Path(__file__).parent.parent / "input_real"
API = "https://data.brreg.no/regnskapsregisteret/regnskap/"


def fetch_revenue(orgnr):
    """Returnerer en liste med (år, driftsinntekter). Tom liste hvis selskapet mangler regnskap."""
    r = requests.get(API + orgnr, timeout=10)
    if r.status_code != 200:
        return []
    result = []
    for regnskap in r.json():
        try:
            year = int(regnskap["regnskapsperiode"]["tilDato"][:4])
            revenue = regnskap["resultatregnskapResultat"]["driftsresultat"]["driftsinntekter"]["sumDriftsinntekter"]
        except (KeyError, TypeError):
            continue
        result.append((year, revenue))
    return result


def main():
    units = list(csv.DictReader(open(DATA / "units.csv", encoding="utf-8-sig")))
    rows, missing = [], []
    for i, unit in enumerate(units, start=1):
        found = fetch_revenue(unit["orgnr"])
        if not found:
            missing.append(unit["name"])
        for year, revenue in found:
            rows.append({"year": year, "orgnr": unit["orgnr"], "revenue": revenue})
        if i % 50 == 0:
            print("Hentet: ", i, " av ", len(units))

    with open(DATA / "accounts.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["year", "orgnr", "revenue"])
        w.writeheader()
        w.writerows(rows)

    print("Selskaper med regnskap:  ", len(units) - len(missing))
    print("Selskaper uten regnskap: ", len(missing))
    print("Eksempler uten regnskap: ", missing[:10])


if __name__ == "__main__":
    main()
