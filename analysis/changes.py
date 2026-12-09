"""Detect structural events between two years: entry, exit and change of control."""
from dataclasses import dataclass
from typing import Dict, List

from analysis.markets import Weighted
from model.entities import Establishment


@dataclass
class Event:
    year: int
    kind: str                 # ENTRY, EXIT or OWNERSHIP_CHANGE
    est: Establishment
    text: str


def detect_events(year: int, prev: List[Weighted], cur: List[Weighted],
                  names: Dict[str, str], muni_names: Dict[str, str]) -> List[Event]:
    prev_by_id = {w.est.est_id: w for w in prev}
    cur_by_id = {w.est.est_id: w for w in cur}

    def name(orgnr: str) -> str:
        return names.get(orgnr, orgnr)

    events: List[Event] = []
    for est_id in sorted(cur_by_id.keys() - prev_by_id.keys()):
        w = cur_by_id[est_id]
        place = muni_names.get(w.est.municipality_no, w.est.municipality_no)
        events.append(Event(year, "ENTRY", w.est, f"New establishment: {name(w.est.orgnr)} in {place}"))
    for est_id in sorted(prev_by_id.keys() - cur_by_id.keys()):
        w = prev_by_id[est_id]
        place = muni_names.get(w.est.municipality_no, w.est.municipality_no)
        events.append(Event(year, "EXIT", w.est, f"Establishment closed: {name(w.est.orgnr)} in {place}"))
    for est_id in sorted(cur_by_id.keys() & prev_by_id.keys()):
        before, after = prev_by_id[est_id], cur_by_id[est_id]
        if before.group != after.group:
            place = muni_names.get(after.est.municipality_no, after.est.municipality_no)
            events.append(Event(year, "OWNERSHIP_CHANGE", after.est,
                                f"Change of control: {name(after.est.orgnr)} ({place}) moved from "
                                f"{name(before.group)} to {name(after.group)}"))
    return events
