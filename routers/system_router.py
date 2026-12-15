# System router for health checks and root status endpoints
from fastapi import APIRouter
from fastapi.responses import RedirectResponse

import config

router = APIRouter()


@router.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    """Sends anyone who opens the bare address straight to the API documentation."""
    return RedirectResponse(url="/docs")


@router.get("/health")
def health() -> dict:
    """A quick check that the API is up and running.

    It also shows which NACE code is used when none is given, which is handy when testing.
    """
    return {"status": "ok", "default_nace": config.DEFAULT_NACE_PREFIX}