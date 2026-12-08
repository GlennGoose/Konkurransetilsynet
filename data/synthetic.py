"""Synthetic test set built on the real data.

Copies the real companies from input/ to input_synthetic/, keeps revenue the same
every year (so nothing changes by itself), and plants events with a known answer.
The answer key is written to input_synthetic/ground_truth.csv.

Planted events (expected = 1 means it must be flagged, 0 means it must not):
  S1 2024  Klepp (1120)   Harveland Asfaltering is taken over by the owner of Håland Asfalt   -> 1
  S2 2025  Skaun (5053)   The owner of Aarstad Anlegg buys 60 % of Austad Maskinstasjon       -> 1
  S3 2025  Stad (4649)    Nordfjord Vegservice closes                                          -> 1
  S4 2024  Bodø (1804)    One company starts winning most road tenders                         -> 1
  D1 all   Gjerdrum (3230) 35 % stake in Alt i Asfalt (minority, no control)                   -> 0
  D2 2025  Asker (3203)   A new company enters (concentration falls)                           -> 0
  D3 all   Bergen (4601)  Tenders are spread evenly                                            -> 0

Owners 999000001-999000004 and company 999100001 are fictional.
Tenders are fictional; the real ones have no contract value.

Run: python data/synthetic.py
"""
import csv
import random
from pathlib import Path

ROOT = Path(__file__).parent.parent
SOURCE = ROOT / "input" if (ROOT / "input" / "units.csv").exists() else ROOT / "input_real"
OUT = ROOT / "input_synthetic"
YEARS = [2023, 2024, 2025]

# Real companies used in the planted events
HALAND, HARVELAND = "920254373", "989301063"
AARSTAD, AUSTAD = "929343875", "969026244"
BESTON, ALT_I_ASFALT = "990693803", "995676605"
NORDFJORD = "998014166"
NORDASFALT, PEAB, SVEVIA = "950501480", "913502566", "996630749"
NEW_COMPANY = "999100001"


def read(name):
    with open(SOURCE / name, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(name, ": ", len(rows), " rows")


def establishments():
    real = [e for e in read("establishments.csv") if e["year"] == str(YEARS[-1])]
    rows = []
    for year in YEARS:
        for e in real:
            if year == 2025 and e["orgnr"] == NORDFJORD and e["municipality_no"] == "4649":
                continue   # S3: closes in 2025
            rows.append([year, e["est_id"], e["orgnr"], e["nace"], e["municipality_no"],
                         e["lat"], e["lon"], e["employees"]])

    # D2: new company in Asker from 2025, placed next to an existing site there
    asker = next(e for e in real if e["municipality_no"] == "3203" and e["lat"])
    rows.append([2025, NEW_COMPANY + "-1", NEW_COMPANY, "42.110", "3203",
                 round(float(asker["lat"]) + 0.01, 5), round(float(asker["lon"]) + 0.01, 5), 20])
    return rows


def units():
    real = [u for u in read("units.csv") if u["year"] == str(YEARS[-1])]
    rows = [[y, u["orgnr"], u["name"], u["nace"], u["employees"]] for y in YEARS for u in real]
    rows.append([2025, NEW_COMPANY, "Nyvei Asfalt AS (fictional)", "42.110", 20])
    return rows


def accounts():
    latest = {}
    for a in sorted(read("accounts.csv"), key=lambda a: a["year"]):
        latest[a["orgnr"]] = a["revenue"]   # last year wins
    rows = [[y, orgnr, revenue] for y in YEARS for orgnr, revenue in latest.items()]
    rows.append([2025, NEW_COMPANY, 40000000])
    return rows


def ownership():
    rows = []
    for year in YEARS:
        rows.append([year, "999000001", HALAND, 100.0])
        rows.append([year, "999000002" if year == 2023 else "999000001", HARVELAND, 100.0])  # S1
        rows.append([year, "999000003", AARSTAD, 100.0])
        if year == 2025:
            rows.append([year, "999000003", AUSTAD, 60.0])                                  # S2
        rows.append([year, "999000004", BESTON, 100.0])
        rows.append([year, "999000004", ALT_I_ASFALT, 35.0])                                # D1
    return rows


def tenders():
    random.seed(1)
    rows = []
    n = 0
    for year in YEARS:
        for i in range(20):
            n += 1
            # S4: Bodø is spread out in 2023, then one company wins most of it
            if year == 2023:
                winner = [NORDASFALT, PEAB, SVEVIA][i % 3]
            else:
                winner = NORDASFALT if i < 17 else PEAB
            rows.append([f"SYN-{n:04d}", year, "Bodø kommune", "45233120", "1804",
                         random.randint(1000000, 6000000), winner])
        for i in range(20):
            n += 1
            # D3: Bergen stays spread out
            winner = ["992804440", "911274426", "914888794", "991233180"][i % 4]
            rows.append([f"SYN-{n:04d}", year, "Bergen kommune", "45233120", "4601",
                         random.randint(1000000, 6000000), winner])
    return rows


def ground_truth():
    local, tender = "LOCAL_CONCENTRATION_INCREASE", "TENDER_CONCENTRATION_INCREASE"
    return [
        [2024, local, "1120", 1, "S1 takeover of Harveland Asfaltering"],
        [2025, local, "5053", 1, "S2 60 % stake in Austad Maskinstasjon"],
        [2025, local, "4649", 1, "S3 Nordfjord Vegservice closes"],
        [2024, tender, "1804", 1, "S4 tenders in Bodø won by one company"],
        [2025, tender, "1804", 2, "S4 follow-on, same company keeps winning (acceptable)"],
        [2024, local, "3230", 0, "D1 35 % stake is not control"],
        [2025, local, "3230", 0, "D1 35 % stake is not control"],
        [2025, local, "3203", 0, "D2 new company enters Asker"],
        [2024, tender, "4601", 0, "D3 Bergen tenders stay spread out"],
        [2025, tender, "4601", 0, "D3 Bergen tenders stay spread out"],
    ]


def generate():
    OUT.mkdir(exist_ok=True)
    write("establishments.csv", ["year", "est_id", "orgnr", "nace", "municipality_no", "lat", "lon", "employees"],
          establishments())
    write("units.csv", ["year", "orgnr", "name", "nace", "employees"], units())
    write("accounts.csv", ["year", "orgnr", "revenue"], accounts())
    write("ownership.csv", ["year", "owner_orgnr", "owned_orgnr", "share_pct"], ownership())
    write("tenders.csv", ["tender_id", "year", "buyer", "cpv", "municipality_no", "value_nok", "winner_orgnr"],
          tenders())
    write("centrality.csv", ["municipality_no", "centrality_index", "name"],
          [[c["municipality_no"], c["centrality_index"], c["name"]] for c in read("centrality.csv")])
    write("ground_truth.csv", ["year", "flag_type", "municipality_no", "expected", "label"], ground_truth())


if __name__ == "__main__":
    generate()
