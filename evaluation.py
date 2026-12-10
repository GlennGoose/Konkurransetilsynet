"""Here we compare the flags from the analysis with the answer key from input/ground_truth.csv.
A flag is a tuple (year, flag_type, municipality_no)."""

import csv
from pathlib import Path

GROUND_TRUTH = Path(__file__).parent / "input" / "ground_truth.csv"


def evaluate(flags):
    if not GROUND_TRUTH.exists():
        return "No ground_truth.csv found, evaluation skipped."

    with open(GROUND_TRUTH, encoding="utf-8-sig") as f:
        truth = list(csv.DictReader(f))

    flagged = {(str(year), flag_type, str(muni)) for year, flag_type, muni in flags} # Compare as text, so 2024 and "2024" are the same.

    def key(t):
        return (t["year"], t["flag_type"], t["municipality_no"])

    planted = [t for t in truth if t["expected"] == "1"]
    decoys = [t for t in truth if t["expected"] == "0"]
    found = [t for t in planted if key(t) in flagged]
    wrong = [t for t in decoys if key(t) in flagged]

    lines = ["Planted events found: " + str(len(found)) + " of " + str(len(planted)),
             "Decoys wrongly flagged: " + str(len(wrong)) + " of " + str(len(decoys))]
    for t in planted:
        if t not in found:
            lines.append("  MISSED: " + t["year"] + " " + t["municipality_no"] + " " + t["label"])
    for t in wrong:
        lines.append("  WRONG:  " + t["year"] + " " + t["municipality_no"] + " " + t["label"])
    return "\n".join(lines)

if __name__ == "__main__":
    from analysis.pipeline import run_analysis

    _, flags = run_analysis("42")
    print("Flags in total:", len(flags))
    print(evaluate([(f["year"], f["flag_type"], f["municipality_no"]) for f in flags]))