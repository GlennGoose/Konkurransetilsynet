"""Dataclasses that describe the input data. All csv files are mapped to these"""
from dataclasses import dataclass, field            # Dataclass is a built-in shortcut, so we dont have to write an __init__ codeblock with a bunch of lines
                                                    # Field is needed for lists and dictionaries as a default value. a [] list would clutter and mix values for all [] lists.
from typing import Dict, List                       # Importing Dict and List from typing allows us to use these functions on older versions of python as well.

@dataclass(frozen=True)
class LegalUnit:
    # LegalUnit: A legal unit from: (enhetsregisteret). Below is a list of variables from the class LegalUnit.
    year: int
    orgnr: str
    name: str
    nace: str
    employees: int

@dataclass (frozen=True)
class Establishment:

    year: int
    est_id: str
    orgnr: str
    nace: str
    municipality_no: str
    lat: float
    lon: float
    employees: int

@dataclass(frozen=True)
class Accounts:

    year: int
    orgnr: str
    revenue: float

@dataclass(frozen=True)
class OwnershipLink:

    year: int
    owner_orgnr: str
    owned_orgnr: str
    share_pct: float

@dataclass(frozen=True)
class Tender:

    tender_id: str
    year: int
    buyer: str
    cpv: str
    municipality_no: str
    value_nok:float
    winner_orgnr: str

@dataclass
class Dataset:

    units: List[LegalUnit] = field(default_factory=list)
    establishments: List[Establishment] = field(default_factory=list)
    accounts: List[Accounts] = field(default_factory=list)
    owenership: List[OwnershipLink] = field(default_factory=list)
    tenders: List[Tender] = field(default_factory=list)
    centrality: Dict[str, float] = field(default_factory=dict)
    municipality_no: Dict[str, str] = field(default_factory=dict)
    municipality_names: Dict[str, str] = field(default_factory=dict)
    ownership: List[OwnershipLink] = field(default_factory=list)
