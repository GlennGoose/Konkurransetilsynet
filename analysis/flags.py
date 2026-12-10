"""Flags: the output of the analysis. Every flag carries an explanation and its evidence."""
from dataclasses import dataclass, field
from typing import List

import config

LOCAL_INCREASE = "LOCAL_CONCENTRATION_INCREASE"
TENDER_INCREASE = "TENDER_CONCENTRATION_INCREASE"
HIGH_LEVEL = "HIGH_CONCENTRATION_LEVEL"
DOMINANCE = "PERSISTENT_DOMINANCE"


@dataclass
class Flag:
    year: int
    flag_type: str
    entity: str               # municipality number
    entity_name: str
    severity: float           # 0..1, used for ranking only
    hhi_before: float
    hhi_after: float
    delta: float
    explanation: str
    evidence: List[str] = field(default_factory=list)


def screening_hit(hhi_after: float, delta: float) -> bool:
    """True when any rule in config.SCREEN_RULES matches."""
    return any(hhi_after >= level and delta >= increase for level, increase in config.SCREEN_RULES)


def severity(hhi_after: float, delta: float) -> float:
    return round(0.5 * min(delta / 800.0, 1.0) + 0.5 * min(hhi_after / 4000.0, 1.0), 2)
