"""Fetches the real road construction companies in Norway from public registers.

What it does:
  1. Gets all establishments with NACE 42.110 and 42.990 from Enhetsregisteret
  2. Keeps companies with at least 15 employees and removes municipalities and other public bodies
  3. Finds coordinates for each address with Kartverket (address first, then postcode, then municipality)

Revenue is fetched separately by data/fetch_accounts.py.

Brreg only shows the establishments that exist today, so we use the same set for every year.
centrality.csv (SSB) and tenders.csv (Doffin) are downloaded by hand.

Run: python data/fetch_brreg.py, then python data/fetch_accounts.py
"""
import csv
import re
from collections import Counter
from pathlib import Path

import requests

OUT = Path(__file__).parent.parent / "input"

BRREG = "https://data.brreg.no/enhetsregisteret/api"
KARTVERKET = "https://ws.geonorge.no/adresser/v1/sok"

NACE_CODES = ["42.110", "42.990"]
YEARS = [2023, 2024, 2025]
# Roughly the same as 30 million NOK in revenue, so very small firms don't add noise
MIN_EMPLOYEES = 15
# Words that show up in the names of municipal companies and other public bodies.
# They build roads too, but they don't compete in the market the same way
PUBLIC = re.compile(
    r"KOMMUN|BYDRIFT|HERAD|\bKF\b|NYE VEIER|ANLEGGSTJENEST|ANLEGGSTENEST|"
    r"TEKNISK|SAMFERDSEL|UTEMILJØ|^ASKER DRIFT$|DRIFT, MILJØ"
)


def get_establishments(nace):
    """Gets all establishments with one NACE code.

    The API only returns 500 at a time, so we keep asking for the next page until we have them all.
    """
    result = []
    page = 0
    while True:
        params = {"naeringskode": nace, "size": 500, "page": page}
        data = requests.get(BRREG + "/underenheter", params=params).json()
        result += data.get("_embedded", {}).get("underenheter", [])
        if page >= data["page"]["totalPages"] - 1:
            return result
        page += 1


def get_company_name(orgnr):
    """The establishments don't have the company name, so we look it up separately."""
    r = requests.get(BRREG + "/enheter/" + orgnr)
    return r.json().get("navn", "") if r.status_code == 200 else ""


def search_address(params):
    """Asks Kartverket for the coordinates of an address. Returns (lat, lon), or None if nothing is found."""
    params["treffPerSide"] = 1
    r = requests.get(KARTVERKET, params=params, timeout=10)
    if r.status_code != 200 or not r.json().get("adresser"):
        return None
    point = r.json()["adresser"][0]["representasjonspunkt"]
    return round(point["lat"], 5), round(point["lon"], 5)


def geocode(row):
    """Tries the full address first. If that fails we fall back to the postcode,
    and as a last resort the municipality, so every establishment gets a position.
    """
    if row["address"]:
        point = search_address({"sok": row["address"], "postnummer": row["postcode"]})
        if point:
            return point
    if row["postcode"]:
        point = search_address({"postnummer": row["postcode"]})
        if point:
            return point
    return search_address({"kommunenummer": row["municipality_no"]})


def write(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(name, ": ", len(rows), " rows")


def fetch():
    OUT.mkdir(exist_ok=True)

    # 1. Establishments in Norway
    rows = []
    for nace in NACE_CODES:
        for e in get_establishments(nace):
            address = e.get("beliggenhetsadresse") or {}
            # Skip establishments abroad or without a municipality
            if address.get("landkode") != "NO" or not address.get("kommunenummer"):
                continue
            # Only keep those where road work is the main activity, and that belong to a company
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

    # 2. Size filter and public bodies
    # Add up employees per company, since one company can have several establishments
    employees = Counter()
    for r in rows:
        employees[r["orgnr"]] += r["employees"]
    rows = [r for r in rows if employees[r["orgnr"]] >= MIN_EMPLOYEES and r["employees"] > 0]

    names = {orgnr: get_company_name(orgnr) for orgnr in {r["orgnr"] for r in rows}}
    public = {orgnr for orgnr, name in names.items() if PUBLIC.search(name.upper())}
    rows = [r for r in rows if r["orgnr"] not in public]
    companies = sorted({r["orgnr"] for r in rows})
    print("Companies: ", len(companies), " (public bodies removed: ", len(public), ")")

    # 3. Coordinates, needed later to work out drive time between competitors
    for r in rows:
        point = geocode(r)
        r["lat"], r["lon"] = point if point else ("", "")

    # The same establishments are written once for each year
    write("establishments.csv",
          ["year", "est_id", "orgnr", "nace", "municipality_no", "lat", "lon", "employees"],
          [[y, r["est_id"], r["orgnr"], r["nace"], r["municipality_no"], r["lat"], r["lon"], r["employees"]]
           for y in YEARS for r in rows])

    # One row per company and year. The company's NACE is the one most of its establishments have
    write("units.csv",
          ["year", "orgnr", "name", "nace", "employees"],
          [[y, o, names[o], Counter(r["nace"] for r in rows if r["orgnr"] == o).most_common(1)[0][0], employees[o]]
           for y in YEARS for o in companies])


if __name__ == "__main__":
    fetch()