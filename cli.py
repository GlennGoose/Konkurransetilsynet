"""All establishments are treated as one market. Market shares come from revenue in accounts.csv. Run python cli.py"""

import csv
from pathlib import Path

from analysis.concentration import concentration_ratio, hhi, shares_from_weights

INPUT = Path(__file__).parent / "input"


def read(name):
    with open(INPUT / name, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f)) # Here it reads one csv file as a list of rows


def main():
    establishments = read("establishments.csv") # Looks up revenue by year and orgnr
    revenue = {(a["year"], a["orgnr"]): float(a["revenue"]) for a in read("accounts.csv")} # Looks up the company name by orgnr.
    names = {u["orgnr"]: u["name"] for u in read("units.csv")}

    for year in sorted({e["year"] for e in establishments}): # keeps only companies with an establishment and revenue that year.
        companies = {e["orgnr"] for e in establishments if e["year"] == year}
        weights = {c: revenue[(year, c)] for c in companies if (year, c) in revenue}
        shares = shares_from_weights(weights) # Find the company with the largest market share
        largest = max(shares, key=shares.get)
        print(year)
        print("  Companies:        ", len(companies), " (with revenue:", len(weights), ")")
        print("  HHI:              ", round(hhi(shares)))
        print("  CR3:              ", round(concentration_ratio(shares), 1), "%")
        print("  Largest company:  ", names.get(largest, largest), round(shares[largest], 1), "%")


if __name__ == "__main__":
    main()