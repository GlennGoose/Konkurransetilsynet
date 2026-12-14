"""Synthetic additions to the real dataset in input/.

The real data (establishments, units, accounts, centrality, tenders) comes from
data/fetch_brreg.py, data/fetch_accounts.py, SSB and Doffin. There is no open
data on ownership, and the real tenders have no contract value, so this file adds:

  ownership.csv     fictional owners (999000001-999000004) of real companies
  tenders.csv       synthetic tenders (ids starting with SYN-) added to the real ones
  ground_truth.csv  the answer key for the planted events

Because we know exactly what we planted, we can check if the analysis finds it.

Planted events (expected = 1 must be flagged, 0 must not):
  S1 2024  Klepp (1120)     Harveland Asfaltering is taken over by the owner of Håland Asfalt  -> 1
  S2 2025  Skaun (5053)     The owner of Aarstad Anlegg buys 60 % of Austad Maskinstasjon      -> 1
  S3 2024  Bodø (1804)      One company starts winning most road tenders                        -> 1
  D1 all   Gjerdrum (3230)  35 % stake in Alt i Asfalt is not control                           -> 0
  D2 all   Bergen (4601)    Tenders stay spread out                                             -> 0
"""
import csv
import random
from pathlib import Path

INPUT = Path(__file__).parent.parent / "input"
YEARS = [2023, 2024, 2025]

# Real companies (orgnr) that the planted events are built around
HALAND, HARVELAND = "920254373", "989301063"
AARSTAD, AUSTAD = "929343875", "969026244"
BESTON, ALT_I_ASFALT = "990693803", "995676605"
NORDASFALT, PEAB, SVEVIA = "950501480", "913502566", "996630749"
BERGEN_FIRMS = ["992804440", "911274426", "914888794", "991233180"]

LOCAL = "LOCAL_CONCENTRATION_INCREASE"
TENDER = "TENDER_CONCENTRATION_INCREASE"

# The answer key. 1 means the analysis must flag it, 0 means it must not.
# 2 is a follow-on flag that is fine to get, but not required
GROUND_TRUTH = [
    [2024, LOCAL, "1120", 1, "S1 takeover of Harveland Asfaltering"],
    [2025, LOCAL, "5053", 1, "S2 60 % stake in Austad Maskinstasjon"],
    [2024, TENDER, "1804", 1, "S3 tenders in Bodø won by one company"],
    [2025, TENDER, "1804", 2, "S3 follow-on, same company keeps winning (acceptable)"],
    [2024, LOCAL, "3230", 0, "D1 35 % stake is not control"],
    [2025, LOCAL, "3230", 0, "D1 35 % stake is not control"],
    [2024, TENDER, "4601", 0, "D2 Bergen tenders stay spread out"],
    [2025, TENDER, "4601", 0, "D2 Bergen tenders stay spread out"],
]


def ownership():
    """Fictional owners of real companies, one set of rows per year."""
    rows = []
    for year in YEARS:
        rows.append([year, "999000001", HALAND, 100.0])
        # S1: Harveland has its own owner in 2023, then the owner of Håland takes over in 2024
        rows.append([year, "999000002" if year == 2023 else "999000001", HARVELAND, 100.0])
        rows.append([year, "999000003", AARSTAD, 100.0])
        # S2: in 2025 the owner of Aarstad also gets 60 % of Austad, which is enough for control
        if year == 2025:
            rows.append([year, "999000003", AUSTAD, 60.0])
        # D1: the same owner has all of Beston but only 35 % of Alt i Asfalt.
        # That is not control, so the two should still count as competitors
        rows.append([year, "999000004", BESTON, 100.0])
        rows.append([year, "999000004", ALT_I_ASFALT, 35.0])
    return rows


def synthetic_tenders():
    """20 tenders a year in Bodø and 20 in Bergen, with made-up contract values."""
    # A fixed seed gives the same "random" values every time, so the results can be repeated
    rng = random.Random(1)
    rows = []
    n = 0
    for year in YEARS:
        # S3: Bodø is spread over three firms in 2023, then Nordasfalt wins 17 of 20
        for i in range(20):
            n += 1
            if year == 2023:
                winner = [NORDASFALT, PEAB, SVEVIA][i % 3]
            else:
                winner = NORDASFALT if i < 17 else PEAB
            rows.append([f"SYN-{n:04d}", year, "Bodø kommune", "45233120", "1804",
                         rng.randint(1000000, 6000000), winner])
        # D2: Bergen is shared evenly between four firms every year
        for i in range(20):
            n += 1
            rows.append([f"SYN-{n:04d}", year, "Bergen kommune", "45233120", "4601",
                         rng.randint(1000000, 6000000), BERGEN_FIRMS[i % 4]])
    return rows


def write(name, header, rows):
    with open(INPUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(name, ": ", len(rows), " rows")


def generate():
    write("ownership.csv", ["year", "owner_orgnr", "owned_orgnr", "share_pct"], ownership())

    # Keep the real Doffin tenders and replace any synthetic ones from an earlier run.
    # That is why the file can be run more than once without making duplicates
    header = ["tender_id", "year", "buyer", "cpv", "municipality_no", "value_nok", "winner_orgnr"]
    with open(INPUT / "tenders.csv", encoding="utf-8-sig") as f:
        real = [[t[c] for c in header] for t in csv.DictReader(f) if not t["tender_id"].startswith("SYN-")]
    write("tenders.csv", header, real + synthetic_tenders())

    write("ground_truth.csv", ["year", "flag_type", "municipality_no", "expected", "label"], GROUND_TRUTH)


if __name__ == "__main__":
    generate()