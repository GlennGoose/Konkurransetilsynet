"""Steg 3: Geokoder adressene med Kartverkets adresse-API og fyller lat/lon
i data/establishments.csv.

Leser:   data/establishments.csv, data/addresses.csv (est_id, address, postcode, municipality_no)
Skriver: data/establishments.csv (samme fil, med lat og lon fylt inn)

Kjør fra prosjektmappen:  python data/geocode.py
"""
import csv
from pathlib import Path

import requests

DATA = Path(__file__).parent
API = "https://ws.geonorge.no/adresser/v1/sok"


def lookup(params):
    """Returnerer (lat, lon) for første treff, eller None."""
    r = requests.get(API, params={**params, "treffPerSide": 1}, timeout=10)
    if r.status_code != 200:
        return None
    hits = r.json().get("adresser", [])
    if not hits:
        return None
    p = hits[0]["representasjonspunkt"]
    return round(p["lat"], 5), round(p["lon"], 5)


def geocode(address, postcode, municipality_no):
    """Prøver først hele adressen, så bare postnummeret, så bare kommunen."""
    attempts = []
    if address:
        attempts.append(("adresse", {"sok": address, "postnummer": postcode}))
    if postcode:
        attempts.append(("postnummer", {"postnummer": postcode}))
    attempts.append(("kommune", {"kommunenummer": municipality_no}))
    for level, params in attempts:
        point = lookup(params)
        if point:
            return point, level
    return None, "mangler"


def main():
    addresses = {r["est_id"]: r for r in csv.DictReader(open(DATA / "addresses.csv", encoding="utf-8-sig"))}
    rows = list(csv.DictReader(open(DATA / "establishments.csv", encoding="utf-8-sig")))

    count = {"adresse": 0, "postnummer": 0, "kommune": 0, "mangler": 0}
    for i, row in enumerate(rows, start=1):
        a = addresses.get(row["est_id"], {})
        point, level = geocode(a.get("address", ""), a.get("postcode", ""), row["municipality_no"])
        count[level] += 1
        if point:
            row["lat"], row["lon"] = point
        if i % 50 == 0:
            print("Geokodet: ", i, " av ", len(rows))

    with open(DATA / "establishments.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

    print("Treff på adresse:     ", count["adresse"])
    print("Bare postnummer:      ", count["postnummer"])
    print("Bare kommune:         ", count["kommune"])
    print("Mangler koordinater:  ", count["mangler"])


if __name__ == "__main__":
    main()
