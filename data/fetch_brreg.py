"""Real dataset: road construction companies in Norway, fetched from public registers.

Steps:
  1. Establishments with NACE 42.110 / 42.990 from Enhetsregisteret
  2. Keep companies with at least 15 employees, drop municipalities and other public bodies
  3. Geocode each address with Kartverket (address, else postcode, else municipality)

Revenue is fetched separately by data/fetch_accounts.py.

Brreg only shows today's establishments, so the same set is used for every year.
centrality.csv (SSB) and tenders.csv (Doffin) are downloaded by hand.

Run: python data/fetch_brreg.py, then python data/fetch_accounts.py
"""
import csv
import re
from collections import Counter
from pathlib import Path

import requests

OUT = Path(__file__).parent.parent / "input_real"

BRREG = "https://data.brreg.no/enhetsregisteret/api"
KARTVERKET = "https://ws.geonorge.no/adresser/v1/sok"

NACE_CODES = ["42.110", "42.990"]
YEARS = [2023, 2024, 2025]
MIN_EMPLOYEES = 15
PUBLIC = re.compile(
    r"KOMMUN|BYDRIFT|HERAD|\bKF\b|NYE VEIER|ANLEGGSTJENEST|ANLEGGSTENEST|"
    r"TEKNISK|SAMFERDSEL|UTEMILJØ|^ASKER DRIFT$|DRIFT, MILJØ"
)


def get_establishments(nace):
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
    r = requests.get(BRREG + "/enheter/" + orgnr)
    return r.json().get("navn", "") if r.status_code == 200 else ""


def search_address(params):
    params["treffPerSide"] = 1
    r = requests.get(KARTVERKET, params=params, timeout=10)
    if r.status_code != 200 or not r.json().get("adresser"):
        return None
    point = r.json()["adresser"][0]["representasjonspunkt"]
    return round(point["lat"], 5), round(point["lon"], 5)


def geocode(row):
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

    # 2. Size filter and public bodies
    employees = Counter()
    for r in rows:
        employees[r["orgnr"]] += r["employees"]
    rows = [r for r in rows if employees[r["orgnr"]] >= MIN_EMPLOYEES and r["employees"] > 0]

    names = {orgnr: get_company_name(orgnr) for orgnr in {r["orgnr"] for r in rows}}
    public = {orgnr for orgnr, name in names.items() if PUBLIC.search(name.upper())}
    rows = [r for r in rows if r["orgnr"] not in public]
    companies = sorted({r["orgnr"] for r in rows})
    print("Companies: ", len(companies), " (public bodies removed: ", len(public), ")")

    # 3. Coordinates
    for r in rows:
        point = geocode(r)
        r["lat"], r["lon"] = point if point else ("", "")

    write("establishments.csv",
          ["year", "est_id", "orgnr", "nace", "municipality_no", "lat", "lon", "employees"],
          [[y, r["est_id"], r["orgnr"], r["nace"], r["municipality_no"], r["lat"], r["lon"], r["employees"]]
           for y in YEARS for r in rows])

    write("units.csv",
          ["year", "orgnr", "name", "nace", "employees"],
          [[y, o, names[o], Counter(r["nace"] for r in rows if r["orgnr"] == o).most_common(1)[0][0], employees[o]]
           for y in YEARS for o in companies])

if __name__ == "__main__":
    fetch()
