"""Shows the results: a table in the terminal, and the flags saved to a CSV file."""
import csv

import config

# The columns in output/flags.csv. Name, HHI and delta are included
# so you can see why something was flagged when you open the file in Excel
FLAG_COLUMNS = ["year", "flag_type", "municipality_no", "entity_name",
                "hhi_before", "hhi_after", "delta", "severity"]


def print_summary(title, rows):
    """Prints a list of dicts as a simple table with the columns lined up."""
    print(title)
    if not rows:
        print("  (no rows)")
        return
    columns = list(rows[0].keys())
    # Each column is as wide as its longest value or header, so nothing gets squeezed
    widths = {c: max(len(c), *(len(str(r[c])) for r in rows)) for c in columns}
    print("  " + "  ".join(c.ljust(widths[c]) for c in columns))
    for r in rows:
        print("  " + "  ".join(str(r[c]).ljust(widths[c]) for c in columns))


def write_csv(flags, filename="flags.csv"):
    """Saves the flags to output/flags.csv and returns the path.

    The flags come from run_analysis as dicts. Columns a flag doesn't have are left empty.
    """
    config.OUTPUT_DIR.mkdir(exist_ok=True)
    path = config.OUTPUT_DIR / filename
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(FLAG_COLUMNS)
        for flag in flags:
            w.writerow([flag.get(c, "") for c in FLAG_COLUMNS])
    return path


if __name__ == "__main__":
    # Two made-up flags, just to check that the table and the file look right
    test_flags = [
        {"year": 2024, "flag_type": "LOCAL_CONCENTRATION_INCREASE", "municipality_no": "1120",
         "entity_name": "Klepp", "hhi_before": 2500, "hhi_after": 4200, "delta": 1700, "severity": 0.9},
        {"year": 2024, "flag_type": "TENDER_CONCENTRATION_INCREASE", "municipality_no": "1804",
         "entity_name": "Bodø", "hhi_before": 3400, "hhi_after": 6900, "delta": 3500, "severity": 1.0},
    ]
    print_summary("FLAGS", test_flags)
    print("Written to:", write_csv(test_flags))