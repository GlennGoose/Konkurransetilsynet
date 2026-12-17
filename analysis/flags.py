"""Flags: the output of the analysis. Every flag carries an explanation and its evidence."""  # Module docstring: this file defines what the screen produces (a "flag") and the rules for raising one
from dataclasses import dataclass, field  # dataclass auto-generates __init__ etc.; field lets a field have a safe default (see evidence below)
from typing import List  # Type hint only

import config  # Your thresholds; SCREEN_RULES is used below

LOCAL_INCREASE = "LOCAL_CONCENTRATION_INCREASE"  # Flag type: concentration in a local market rose sharply
TENDER_INCREASE = "TENDER_CONCENTRATION_INCREASE"  # Flag type: concentration rose in a tender (procurement) market
HIGH_LEVEL = "HIGH_CONCENTRATION_LEVEL"  # Flag type: HHI is high regardless of change
DOMINANCE = "PERSISTENT_DOMINANCE"  # Flag type: one group dominates for several years (used in the dominance screen). Constants avoid typos from repeating raw strings


@dataclass  # Makes the class below a plain data container
class Flag:  # One red flag raised by the analysis; this is the record that all screens output
    year: int  # Year the flag applies to
    flag_type: str  # Which kind of flag; should be one of the four constants above
    entity: str               # municipality number  # Identifier of the flagged market
    entity_name: str  # Readable name of the market, for reports
    severity: float           # 0..1, used for ranking only  # Score for sorting flags from most to least serious; not meaningful as an absolute number
    hhi_before: float  # HHI in the earlier period
    hhi_after: float  # HHI in the later period
    delta: float  # Change in HHI (after minus before)
    explanation: str  # Plain-language text saying why the flag was raised
    evidence: List[str] = field(default_factory=list)  # Supporting lines (e.g. yearly shares). default_factory=list gives each Flag its own empty list; a plain `= []` would be shared between all flags, which is a classic Python bug


def screening_hit(hhi_after: float, delta: float) -> bool:  # Decides whether a market's numbers are bad enough to flag
    """True when any rule in config.SCREEN_RULES matches."""
    return any(hhi_after >= level and delta >= increase for level, increase in config.SCREEN_RULES)
    # SCREEN_RULES is a list of (level, increase) pairs. A market is a hit if, for at least one pair, HHI after is at least `level` AND the change is at least `increase`. Several pairs let you combine rules, e.g. "HHI above 2 000 with a rise of 100, or HHI above 1 000 with a rise of 300"


def severity(hhi_after: float, delta: float) -> float:  # Turns the numbers into a 0-1 ranking score
    return round(0.5 * min(delta / config.SEVERITY_DELTA_CAP, 1.0) + 0.5 * min(hhi_after / config.SEVERITY_LEVEL_CAP, 1.0), 2)
    # Half the score comes from the HHI change, capped at 1 when delta reaches 800. The other half comes from the HHI level, capped at 1 when HHI reaches 4 000. min(..., 1.0) stops very large values from pushing the score above 1. The result is rounded to 2 decimals