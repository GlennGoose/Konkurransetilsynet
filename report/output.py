"""Output: a table in the terminal and the flags written to a CSV file."""
import csv

import config

FLAG_COLUMNS = ["year", "flag_type", "municipality_no"]


def print_summary(title, rows):
    """Print a list of dicts as a simple table with aligned columns."""
    print(title)
    if not rows:
        print("  (no rows)")
        return
    columns = list(rows[0].keys())
    # Each column is as wide as its longest value or header
    widths = {c: max(len(c), *(len(str(r[c])) for r in rows)) for c in columns}
    print("  " + "  ".join(c.ljust(widths[c]) for c in columns))
    for r in rows:
        print("  " + "  ".join(str(r[c]).ljust(widths[c]) for c in columns))


def write_csv(flags, filename="flags.csv"):
    """Write the flags (year, flag_type, municipality_no) to output/flags.csv."""
    config.OUTPUT_DIR.mkdir(exist_ok=True)
    path = config.OUTPUT_DIR / filename
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(FLAG_COLUMNS)
        w.writerows(flags)
    return path


if __name__ == "__main__":
    # Fake flags to test the output before the analysis makes real ones
    test_flags = [
        (2024, "LOCAL_CONCENTRATION_INCREASE", "1120"),
        (2024, "TENDER_CONCENTRATION_INCREASE", "1804"),
    ]
    print_summary("FLAGS", [dict(zip(FLAG_COLUMNS, f)) for f in test_flags])
    print("Written to:", write_csv(test_flags))