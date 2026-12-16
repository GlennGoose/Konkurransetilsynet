"""Runs the whole analysis from the terminal.

It prints national key figures and the flags, and saves the flags to output/flags.csv.

Run:  python cli.py               (NACE 42, both road codes)
      python cli.py --nace 42.11  (only one of them)"""
import argparse

import config
from analysis.pipeline import run_analysis
from report.output import print_summary, write_csv


def main():
    # Lets you choose the NACE code from the terminal instead of changing the code
    parser = argparse.ArgumentParser(description="Market concentration in road construction")
    parser.add_argument("--nace", default=config.DEFAULT_NACE_PREFIX,
                        choices=["42", "42.11", "42.99"],
                        help="NACE prefix, for example 42, 42.11 or 42.99")
    args = parser.parse_args()

    overview, flags = run_analysis(args.nace)

    print_summary(f"NATIONAL OVERVIEW (NACE {args.nace})", overview)
    print()

    # Only the most useful columns, so the table fits in the terminal
    columns = ["year", "flag_type", "municipality_no", "entity_name", "delta", "severity"]
    print_summary(f"FLAGS ({len(flags)})", [{c: f[c] for c in columns} for f in flags])
    print()

    if flags:
        print("Flags saved to:", write_csv(flags))
    else:
        print("No flags, nothing saved.")


if __name__ == "__main__":
    main()