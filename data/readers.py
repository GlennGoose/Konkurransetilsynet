"""Reads the CSV files in input/ as lists of dicts, with the values cleaned up first.

The rest of the analysis expects dicts with text values, so that is what comes out.
What changes is that messy input is fixed here, once, instead of crashing somewhere later.
"""
import csv
from pathlib import Path
from typing import Dict, List, Optional

import config

# Columns the analysis needs, per file. A missing column gives a clear error message.
REQUIRED_COLUMNS = {
    "establishments.csv": ["year", "est_id", "orgnr", "nace", "municipality_no", "lat", "lon", "employees"],
    "accounts.csv": ["year", "orgnr", "revenue"],
    "centrality.csv": ["municipality_no", "centrality_index", "name"],
    "units.csv": ["year", "orgnr", "name"],
    "ownership.csv": ["year", "owner_orgnr", "owned_orgnr", "share_pct"],
    "tenders.csv": ["year", "municipality_no", "value_nok", "winner_orgnr"],
}

# Columns that must contain numbers (decimal comma and spaces are accepted).
NUMBER_COLUMNS = {
    "establishments.csv": ["lat", "lon", "employees"],
    "accounts.csv": ["revenue"],
    "centrality.csv": ["centrality_index"],
    "ownership.csv": ["share_pct"],
    "tenders.csv": ["value_nok"],
}

# Columns with a municipality number. Excel drops the leading zero (0301 becomes 301).
MUNICIPALITY_COLUMNS = ["municipality_no"]


def clean_number(text: str) -> str:
    """'1 250,5' -> '1250.5'. Returns the number as text, or raises ValueError."""
    cleaned = text.strip().replace(" ", "").replace(" ", "").replace(",", ".")
    float(cleaned)          # raises ValueError if it is not a number
    return cleaned

RANGES = {"accounts.csv": {"revenue": (0, None)},
          "establishments.csv": {"lat": (57, 82), "lon": (3, 35), "employees": (0, None)},
          "ownership.csv": {"share_pct": (0, 100)},
          "tenders.csv": {"value_nok": (0, None)}}

def clean_municipality(text: str) -> str:
    """'301' -> '0301'. An empty value stays empty (some tenders have no municipality)."""
    text = text.strip()
    return text.zfill(4) if text else ""


def _delimiter(first_line: str) -> str:
    """Norwegian Excel often saves CSV with semicolons instead of commas."""
    return ";" if first_line.count(";") > first_line.count(",") else ","


def read(name: str, input_dir: Optional[Path] = None) -> List[Dict[str, str]]:
    """Reads one CSV file from the input folder as a list of cleaned rows."""
    path = Path(input_dir or config.INPUT_DIR) / name
    if not path.exists():
        raise FileNotFoundError(f"{name} was not found in {path.parent}")

    with open(path, newline="", encoding="utf-8-sig") as handle:
        first_line = handle.readline()
        handle.seek(0)
        reader = csv.DictReader(handle, delimiter=_delimiter(first_line))

        missing = [c for c in REQUIRED_COLUMNS.get(name, []) if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{name}: missing column(s) {', '.join(missing)}")

        number_columns = NUMBER_COLUMNS.get(name, [])
        rows = []
        seen = set()
        shares = {}  # total ownership share per company and year, for the 100 % check
        for row in reader:
            row = {key: (value or "").strip() for key, value in row.items() if key is not None}
            for column in number_columns:
                try:
                    row[column] = clean_number(row[column])
                except ValueError:
                    raise ValueError(
                        f"{name}, line {reader.line_num}: '{row[column]}' in column "
                        f"'{column}' is not a number"
                    ) from None
                low, high = RANGES.get(name, {}).get(column, (None, None))
                value = float(row[column])
                if (low is not None and value < low) or (high is not None and value > high):
                    raise ValueError(
                        f"{name}, line {reader.line_num}: {value:g} in column '{column}' "
                        f"is outside the allowed range ({low} to {high})"
                    )
            for column in MUNICIPALITY_COLUMNS:
                if column in row:
                    row[column] = clean_municipality(row[column])
            if name == "establishments.csv":
                key = (row["year"], row["est_id"])
                if key in seen:
                    raise ValueError(f"{name}, line {reader.line_num}: duplicate establishment {key}")
                seen.add(key)
            if name == "ownership.csv":  # owners of one company cannot hold more than 100 %
                key = (row["year"], row["owned_orgnr"])
                shares[key] = shares.get(key, 0.0) + float(row["share_pct"])
                if shares[key] > 100:
                    raise ValueError(f"{name}, line {reader.line_num}: shares in {key[1]} add up to more than 100 %")
            rows.append(row)
    return rows