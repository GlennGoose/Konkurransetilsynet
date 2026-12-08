"""Fjerner kommunale og statlige enheter (byggherrer, ikke konkurrenter) fra
filene i input_real/. Regelen er navnebasert og står i PUBLIC under.

Kjør fra prosjektmappen:  python data/remove_public.py
"""
import csv
import re
from pathlib import Path

DATA = Path(__file__).parent.parent / "input_real"

# Navn som tyder på kommune, fylke, kommunalt foretak (KF) eller statlig byggherre.
PUBLIC = re.compile(
    r"KOMMUN|BYDRIFT|HERAD|\bKF\b|NYE VEIER|ANLEGGSTJENEST|ANLEGGSTENEST|"
    r"TEKNISK|SAMFERDSEL|UTEMILJØ|^ASKER DRIFT$|DRIFT, MILJØ"
)


def read(name):
    with open(DATA / name, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write(name, rows, fieldnames):
    with open(DATA / name, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def main():
    establishments = read("establishments.csv")
    units = read("units.csv")

    public = set()
    for row in units + establishments:
        if PUBLIC.search(row.get("name", "")):
            public.add(row["orgnr"])

    print("Offentlige selskaper fjernet: ", len(public))

    # Fjern dem fra alle filene som har orgnr
    for name in ["establishments.csv", "units.csv", "accounts.csv"]:
        path = DATA / name
        if not path.exists():
            continue
        rows = read(name)
        kept = [r for r in rows if r["orgnr"] not in public]
        write(name, kept, rows[0].keys())
        print(name, ": ", len(rows), " -> ", len(kept))

    # addresses.csv har est_id, ikke orgnr
    path = DATA / "addresses.csv"
    if path.exists():
        kept_ids = {r["est_id"] for r in read("establishments.csv")}
        rows = read("addresses.csv")
        kept = [r for r in rows if r["est_id"] in kept_ids]
        write("addresses.csv", kept, rows[0].keys())
        print("addresses.csv : ", len(rows), " -> ", len(kept))


if __name__ == "__main__":
    main()
