# Market Router exposing endpoints for market overview, concentration flags,
# structural events, evaluation, and data reloading.
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query

import configuration
from services.market_service import MarketService

router = APIRouter(tags=["market"])
service = MarketService()


def _guard(call):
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
    TENDER_CONCENTRATION_INCREASE or HIGH_CONCENTRATION_LEVEL."""
    return _guard(lambda: service.flags(nace, year, flag_type, min_severity))


@router.get("/events")
def events(nace: str = config.DEFAULT_NACE_PREFIX) -> List[dict]:
    """Entry, exit and change of control between years."""
    return _guard(lambda: service.events(nace))


@router.get("/evaluation")
def evaluation(nace: str = config.DEFAULT_NACE_PREFIX) -> dict:
    """Comparison with planted events (synthetic data only)."""
    return {"text": _guard(lambda: service.evaluation(nace))}


@router.post("/reload")
def reload(regenerate_synthetic: bool = False) -> dict:
    """Re-read the CSV files (and optionally regenerate the synthetic data)."""
    service.reload(regenerate_synthetic)
    return {"status": "reloaded"}