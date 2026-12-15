"""Checks the flags from the analysis against the answer key in input/ground_truth.csv."""
import csv

import config

GROUND_TRUTH = config.INPUT_DIR / "ground_truth.csv"


def evaluate(flags):
    """Compares the flags with the answer key and returns a short report as text.
    Each flag is a tuple (year, flag_type, municipality_no)."""
    if not GROUND_TRUTH.exists():
        return "No ground_truth.csv found, evaluation skipped."

    with open(GROUND_TRUTH, encoding="utf-8-sig") as f:
        truth = list(csv.DictReader(f))

    # The CSV file gives text, so the flags are turned into text too.
    # Otherwise the year 2024 and "2024" would not count as the same
    flagged = {(str(year), flag_type, str(muni)) for year, flag_type, muni in flags}

    def key(t):
        return (t["year"], t["flag_type"], t["municipality_no"])

    # expected = 2 is a follow-on flag that is fine to get, so it isn't counted either way
    planted = [t for t in truth if t["expected"] == "1"]
    decoys = [t for t in truth if t["expected"] == "0"]
    found = [t for t in planted if key(t) in flagged]
    wrong = [t for t in decoys if key(t) in flagged]

    lines = ["Planted events found: " + str(len(found)) + " of " + str(len(planted)),
             "Decoys wrongly flagged: " + str(len(wrong)) + " of " + str(len(decoys))]
    # List exactly which ones went wrong, so they are easy to see what went wrong
    for t in planted:
        if t not in found:
            lines.append("  MISSED: " + t["year"] + " " + t["municipality_no"] + " " + t["label"])
    for t in wrong:
        lines.append("  WRONG:  " + t["year"] + " " + t["municipality_no"] + " " + t["label"])
    return "\n".join(lines)


if __name__ == "__main__":
    from analysis.pipeline import run_analysis

    # Run the whole analysis on NACE 42 and see the result
    _, flags = run_analysis("42")
    print("Flags in total:", len(flags))
    print(evaluate([(f["year"], f["flag_type"], f["municipality_no"]) for f in flags]))