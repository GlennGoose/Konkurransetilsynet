"""
Read the CSV files from the input folder into Dataset

Files expected to be read:  (decimal commas are accepted)

accounts.csv            year, orgnr, revenue
centrality.csv          municipality_no, centrality_index, name
establishments.csv      year, est_id, orgnr, nace, municipality_no, lat, lon, employees
ownership.csv           year, owner_orgnr, owned_orgnr, share_pct
tenders.csv             tender_id, year, buyer, cpv, municipality_no, value_nok, winner_orgnr
units.csv               year, orgnr, name, nace, employees

Where the columns come from:
  establishments / units : Enhetsregisteret (enheter and underenheter). lat/lon from geocoding the address.
  accounts               : Regnskapsregisteret (sumDriftsinntekter).
  tenders                : Doffin (winner and contract value from award notices).
  centrality             : SSB centrality index per municipality.
  ownership              : not openly available as bulk data, so synthetic in the demo.
"""

import csv
from pathlib import Path
from typing import Callable, Dict, Iterator, List
# Callable and Iteration are only labels I added to show that anything containing callable functions. Same goes for iteration
# in that it tells me that certain functions give back rows one by one.
from model.entities import (Accounts, Dataset, Establishment, LegalUnit,
                            OwnershipLink, Tender)

def _num(text: str) -> float:
    return float(str(text).strip().replace(" ", "").replace(",", "."))


def _muni(text: str) -> str:
    return str(text).strip().zfill(4)


def _rows(path: Path) -> Iterator[Dict[str, str]]:
    with open(path, newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            yield row


def _read(path: Path, build: Callable[[Dict[str, str]], object]) -> List:
    result = []
    try:
        for row in _rows(path):
            result.append(build(row))
    except KeyError as missing:
        raise ValueError(f"{path.name}: missing column {missing}") from None
    return result


def load_dataset(input_dir: Path) -> Dataset:
    input_dir = Path(input_dir)
    ds = Dataset()

    ds.establishments = _read(input_dir / "establishments.csv", lambda r: Establishment(
        year=int(r["year"]), est_id=r["est_id"].strip(), orgnr=r["orgnr"].strip(),
        nace=r["nace"].strip(), municipality_no=_muni(r["municipality_no"]),
        lat=_num(r["lat"]), lon=_num(r["lon"]), employees=int(_num(r["employees"]))))

    ds.accounts = _read(input_dir / "accounts.csv", lambda r: Accounts(
        year=int(r["year"]), orgnr=r["orgnr"].strip(), revenue=_num(r["revenue"])))

    for row in _rows(input_dir / "centrality.csv"):
        try:
            code = _muni(row["municipality_no"])
            ds.centrality[code] = _num(row["centrality_index"])
        except KeyError as missing:
            raise ValueError(f"centrality.csv: missing column {missing}") from None
        if row.get("name"):
            ds.municipality_names[code] = row["name"].strip()

    units_file = input_dir / "units.csv"
    if units_file.exists():
        ds.units = _read(units_file, lambda r: LegalUnit(
            year=int(r["year"]), orgnr=r["orgnr"].strip(), name=r["name"].strip(),
            nace=r["nace"].strip(), employees=int(_num(r["employees"]))))

    ownership_file = input_dir / "ownership.csv"
    if ownership_file.exists():
        ds.ownership = _read(ownership_file, lambda r: OwnershipLink(
            year=int(r["year"]), owner_orgnr=r["owner_orgnr"].strip(),
            owned_orgnr=r["owned_orgnr"].strip(), share_pct=_num(r["share_pct"])))

    tenders_file = input_dir / "tenders.csv"
    if tenders_file.exists():
        ds.tenders = _read(tenders_file, lambda r: Tender(
            tender_id=r["tender_id"].strip(), year=int(r["year"]), buyer=r["buyer"].strip(),
            cpv=r["cpv"].strip(), municipality_no=_muni(r["municipality_no"]),
            value_nok=_num(r["value_nok"]), winner_orgnr=r["winner_orgnr"].strip()))

    return ds