"""Fetch road construction companies from Enhetsregisteret.

Writes establishments.csv, units.csv and addresses.csv to input_real/.
Run: python scripts/fetch_brreg.py
"""
import csv
from collections import Counter
from pathlib import Path

import requests

OUT = Path(__file__).parent.parent / "input_real"
API = "https://data.brreg.no/enhetsregisteret/api"

NACE_CODES = ["42.110", "42.990"]
YEARS = [2023, 2024, 2025]   # Brreg only has today's data, so we reuse it for each year
MIN_EMPLOYEES = 15           # roughly 30 MNOK in revenue


def get_establishments(nace):
    result = []
    page = 0
    while True:
        params = {"naeringskode": nace, "size": 500, "page": page}
        data = requests.get(API + "/underenheter", params=params).json()
        result += data.get("_embedded", {}).get("underenheter", [])
        if page >= data["page"]["totalPages"] - 1:
            return result
        page += 1


def get_company_name(orgnr):
    r = requests.get(API + "/enheter/" + orgnr)
    if r.status_code != 200:
        return ""
    return r.json().get("navn", "")


def main():
    OUT.mkdir(exist_ok=True)

    rows = []
    for nace in NACE_CODES:
        for e in get_establishments(nace):
            address = e.get("beliggenhetsadresse") or {}
            if address.get("landkode") != "NO" or not address.get("kommunenummer"):
                continue
            if e["naeringskode1"]["kode"] != nace or not e.get("overordnetEnhet"):
                continue
            rows.append({
                "est_id": e["organisasjonsnummer"],
                "orgnr": e["overordnetEnhet"],
                "nace": nace,
                "municipality_no": address["kommunenummer"],
                "employees": e.get("antallAnsatte", 0),
                "address": " ".join(address.get("adresse", [])),
                "postcode": address.get("postnummer", ""),
            })
    print("Establishments in Norway: ", len(rows))

    employees = Counter()
    for r in rows:
        employees[r["orgnr"]] += r["employees"]
    rows = [r for r in rows if employees[r["orgnr"]] >= MIN_EMPLOYEES and r["employees"] > 0]
    companies = sorted({r["orgnr"] for r in rows})
    print("After size filter: ", len(rows), "establishments, ", len(companies), "companies")

    with open(OUT / "establishments.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["year", "est_id", "orgnr", "nace", "municipality_no", "lat", "lon", "employees"])
        for year in YEARS:
            for r in rows:
                w.writerow([year, r["est_id"], r["orgnr"], r["nace"], r["municipality_no"], "", "", r["employees"]])

    with open(OUT / "addresses.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["est_id", "address", "postcode", "municipality_no"])
        for r in rows:
            w.writerow([r["est_id"], r["address"], r["postcode"], r["municipality_no"]])

    with open(OUT / "units.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["year", "orgnr", "name", "nace", "employees"])
        for orgnr in companies:
            name = get_company_name(orgnr)
            nace = Counter(r["nace"] for r in rows if r["orgnr"] == orgnr).most_common(1)[0][0]
            for year in YEARS:
                w.writerow([year, orgnr, name, nace, employees[orgnr]])


if __name__ == "__main__":
    main()
