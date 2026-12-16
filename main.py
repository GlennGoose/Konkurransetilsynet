"""Starts the API.
Run it with:  uvicorn main:app
Then open http://127.0.0.1:8000/docs
Install the packages first with: pip install -r requirements.txt"""
import uvicorn
from fastapi import FastAPI

from routers.market_router import router as market_router
from routers.system_router import router as system_router

# The app itself. The title and version are shown at the top
app = FastAPI(title="Anomaly Finderz", version="4.0.2")

# The endpoints live in their own files, so this file stays short.
# system: the front page and /health. market: overview, flags, events, evaluation and reload
app.include_router(system_router)
app.include_router(market_router)

if __name__ == "__main__":
    # reload=True restarts the server by itself when the code is changed
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)