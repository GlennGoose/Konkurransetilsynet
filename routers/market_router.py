# Market Router exposing endpoints for market overview, concentration flags,
# structural events, evaluation, and data reloading.
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query

import config
from services.market_service import MarketService

router = APIRouter(tags=["market"])
# One shared service, so the analysis is only run once and then reused from its cache
service = MarketService()


def _guard(call):
    """Runs a service call and turns errors into HTTP answers.
    Without this, a missing file or bad input would just give a generic
    500 error. Now the user gets 404 or 422 with a message that explains what went wrong."""
    try:
        return call()
    except FileNotFoundError as err:
        raise HTTPException(status_code=404, detail=f"Missing input file: {err.filename}")
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err))


@router.get("/overview")
def overview(nace: str = config.DEFAULT_NACE_PREFIX) -> List[dict]:
    """HHI, CR3 and revenue per municipality and year."""
    return _guard(lambda: service.overview(nace))


@router.get("/flags")
def flags(nace: str = config.DEFAULT_NACE_PREFIX, year: Optional[int] = None,
          flag_type: Optional[str] = None,
          min_severity: float = Query(0.0, ge=0.0, le=1.0)) -> List[dict]:
    """Flags ranked by severity. flag_type: LOCAL_CONCENTRATION_INCREASE,
    TENDER_CONCENTRATION_INCREASE or HIGH_CONCENTRATION_LEVEL. min_severity must be between 0 and 1."""
    return _guard(lambda: service.flags(nace, year, flag_type, min_severity))


@router.get("/events")
def events(nace: str = config.DEFAULT_NACE_PREFIX) -> List[dict]:
    """Companies that entered, left or changed owner between two years."""
    return _guard(lambda: service.events(nace))


@router.get("/evaluation")
def evaluation(nace: str = config.DEFAULT_NACE_PREFIX) -> dict:
    """Checks the flags against the planted events in ground_truth.csv."""
    return {"text": _guard(lambda: service.evaluation(nace))}


@router.post("/reload")
def reload(regenerate_synthetic: bool = False) -> dict:
    """Re-read the CSV files (and optionally regenerate the synthetic data)."""
    service.reload(regenerate_synthetic)
    return {"status": "reloaded"}