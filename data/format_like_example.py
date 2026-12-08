"""Gjør filene i input_real/ like eksempelet i input/: samme kolonner i samme
rekkefølge, og ett datasett per år.

- establishments.csv: year, est_id, orgnr, nace, municipality_no, lat, lon, employees
- units.csv:          year, orgnr, name, nace, employees
- accounts.csv:       year, orgnr, revenue
- centrality.csv:     municipality_no, centrality_index, name
- tenders.csv:        tender_id, year, buyer, cpv, municipality_no, value_nok, winner_orgnr
- ownership.csv:      year, owner_orgnr, owned_orgnr, share_pct  (bare overskrift, fylles syntetisk i steg 14)

Brreg viser bare dagens virksomheter. Derfor kopieres de til hvert år det finnes
regnskap for (forutsetning: samme lokasjoner alle årene).

Kjør fra prosjektmappen:  python data/format_like_example.py
"""
import csv
from collections import Counter
from pathlib import Path

DATA = Path(__file__).parent.parent / "input_real"

COLUMNS = {
    "establishments.csv": ["year", "est_id", "orgnr", "nace", "municipality_no", "lat", "lon", "employees"],
    "units.csv": ["year", "orgnr", "name", "nace", "employees"],
    "accounts.csv": ["year", "orgnr", "revenue"],
    "centrality.csv": ["municipality_no", "centrality_index", "name"],
    "tenders.csv": ["tender_id", "year", "buyer", "cpv", "municipality_no", "value_nok", "winner_orgnr"],
    "ownership.csv": ["year", "owner_orgnr", "owned_orgnr", "share_pct"],
}


def read(name):
    path = DATA / name
    if not path.exists():
        return []
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write(name, rows):
    with open(DATA / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS[name], extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(name, ": ", len(rows), " rader")


def main():
    establishments = read("establishments.csv")
    units = read("units.csv")
    accounts = read("accounts.csv")

    # Årene vi har regnskap for (bare år med mer enn ett selskap)
    year_count = Counter(a["year"] for a in accounts)
    years = sorted(y for y, n in year_count.items() if n > 1)
    print("År: ", years)
    if not years or not establishments or not units:
        print("Fant ikke regnskap, virksomheter eller selskaper i input_real/. Ingenting er endret.")
        return

    # Bare de siste radene fra Brreg (ett øyeblikksbilde), kopiert til hvert år
    latest = max(e["year"] for e in establishments)
    snapshot = [e for e in establishments if e["year"] == latest]
    nace_42990 = {"990775990", "972267783", "973207792", "919633549", "981925351",
                  "986040609", "986808108", "979741197", "972009075"}
    for e in snapshot:
        if not e.get("nace"):
            e["nace"] = "42.990" if e["est_id"] in nace_42990 else "42.110"
    est_rows = [dict(e, year=y) for y in years for e in snapshot]

    # nace per selskap = vanligste kode blant virksomhetene
    nace_by_org = {}
    for orgnr in {e["orgnr"] for e in snapshot}:
        codes = Counter(e["nace"] for e in snapshot if e["orgnr"] == orgnr)
        nace_by_org[orgnr] = codes.most_common(1)[0][0]

    unit_snapshot = [u for u in units if u["year"] == max(x["year"] for x in units)]
    unit_rows = [dict(u, year=y, nace=nace_by_org.get(u["orgnr"], "")) for y in years for u in unit_snapshot]

    account_rows = [a for a in accounts if a["year"] in years]

    write("establishments.csv", est_rows)
    write("units.csv", unit_rows)
    write("accounts.csv", account_rows)
    write("centrality.csv", read("centrality.csv"))
    write("tenders.csv", read("tenders.csv"))
    write("ownership.csv", read("ownership.csv"))


if __name__ == "__main__":
    main()
