"""Detect structural events between two years: entry, exit and change of control."""
from dataclasses import dataclass
from typing import Dict, List

from analysis.markets import Weighted
from model.entities import Establishment


@dataclass
class Event:  # One detected event: its year, type, establishment and a description.
    year: int
    kind: str                 # ENTRY, EXIT or OWNERSHIP_CHANGE
    est: Establishment
    text: str


def detect_events(year: int, prev: List[Weighted], cur: List[Weighted],  # Compares two years and returns a list of events.
                  names: Dict[str, str], muni_names: Dict[str, str]) -> List[Event]:
    prev_by_id = {w.est.est_id: w for w in prev}  # Look up establishments by ID for each year.
    cur_by_id = {w.est.est_id: w for w in cur}

    def name(orgnr: str) -> str:  # Gets a company name, or the number if the name is unknown.
        return names.get(orgnr, orgnr)

    events: List[Event] = []
    for est_id in sorted(cur_by_id.keys() - prev_by_id.keys()):  # Entry: in the later year but not the earlier one.
        w = cur_by_id[est_id]
        place = muni_names.get(w.est.municipality_no, w.est.municipality_no)
        events.append(Event(year, "ENTRY", w.est, f"New establishment: {name(w.est.orgnr)} in {place}"))
    for est_id in sorted(prev_by_id.keys() - cur_by_id.keys()):  # Exit: in the earlier year but not the later one.
        w = prev_by_id[est_id]
        place = muni_names.get(w.est.municipality_no, w.est.municipality_no)
        events.append(Event(year, "EXIT", w.est, f"Establishment closed: {name(w.est.orgnr)} in {place}"))
    for est_id in sorted(cur_by_id.keys() & prev_by_id.keys()):  # Change of control: in both years, but the owner group differs.
        before, after = prev_by_id[est_id], cur_by_id[est_id]
        if before.group != after.group:
            place = muni_names.get(after.est.municipality_no, after.est.municipality_no)
            events.append(Event(year, "OWNERSHIP_CHANGE", after.est,
                                f"Change of control: {name(after.est.orgnr)} ({place}) moved from "
                                f"{name(before.group)} to {name(after.group)}"))
    return events  # Entries first, then exits, then ownership changes.