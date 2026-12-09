# System router for health checks and root status endpoints
from fastapi import APIRouter
from fastapi.responses import RedirectResponse

import configuration

router = APIRouter()


@router.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/docs")


@router.get("/health")
def health() -> dict:
    return {"status": "ok", "default_nace": config.DEFAULT_NACE_PREFIX}