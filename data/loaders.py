"""Reads the CSV files in the input folder into one Dataset object.

Instead of passing loose dicts around, each row becomes a small object
(Establishment, Accounts, Tender and so on from model/entities.py).
That way the rest of the code knows exactly which fields it gets.

Files it reads (decimal commas like "1,5" are accepted):

accounts.csv            year, orgnr, revenue
centrality.csv          municipality_no, centrality_index, name
establishments.csv      year, est_id, orgnr, nace, municipality_no, lat, lon, employees
ownership.csv           year, owner_orgnr, owned_orgnr, share_pct
tenders.csv             tender_id, year, buyer, cpv, municipality_no, value_nok, winner_orgnr
units.csv               year, orgnr, name, nace, employees

Where the data comes from:
  establishments / units : Enhetsregisteret, with lat/lon from geocoding the address
  accounts               : Regnskapsregisteret (sumDriftsinntekter)
  tenders                : Doffin, plus synthetic tenders
  centrality             : SSB centrality index per municipality
  ownership              : not openly available, so it is synthetic in this project
"""

import csv
from pathlib import Path
from typing import Callable, Dict, Iterator, List
# Callable and Iteration are only labels I added to show that anything containing callable functions. Same goes for iteration
# in that it tells me that certain functions give back rows one by one.
from model.entities import (Accounts, Dataset, Establishment, LegalUnit,
                            OwnershipLink, Tender)

def _num(text: str) -> float:
    """Turns text into a number. Handles spaces and Norwegian decimal commas, so "1 234,5" becomes 1234.5."""
    return float(str(text).strip().replace(" ", "").replace(",", "."))


def _muni(text: str) -> str:
    """Municipality numbers always have four digits. Excel often removes the leading zero, so "301" becomes "0301" again."""
    return str(text).strip().zfill(4)


def _rows(path: Path) -> Iterator[Dict[str, str]]:
    """Reads a CSV file and gives back one row at a time."""
    with open(path, newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            yield row


def _read(path: Path, build: Callable[[Dict[str, str]], object]) -> List:
    """Reads a whole file and turns each row into an object with the build function."""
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

    # Establishments and accounts are required, the analysis can't run without them
    ds.establishments = _read(input_dir / "establishments.csv", lambda r: Establishment(
        year=int(r["year"]), est_id=r["est_id"].strip(), orgnr=r["orgnr"].strip(),
        nace=r["nace"].strip(), municipality_no=_muni(r["municipality_no"]),
        lat=_num(r["lat"]), lon=_num(r["lon"]), employees=int(_num(r["employees"]))))

    ds.accounts = _read(input_dir / "accounts.csv", lambda r: Accounts(
        year=int(r["year"]), orgnr=r["orgnr"].strip(), revenue=_num(r["revenue"])))

    # Centrality is stored as a lookup by municipality number, since that is how it is used later
    for row in _rows(input_dir / "centrality.csv"):
        try:
            code = _muni(row["municipality_no"])
            ds.centrality[code] = _num(row["centrality_index"])
        except KeyError as missing:
            raise ValueError(f"centrality.csv: missing column {missing}") from None
        if row.get("name"):
            ds.municipality_names[code] = row["name"].strip()

    # The last three files are optional. Without them the analysis still runs,
    # just without company names, ownership groups or tender flags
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