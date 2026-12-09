#Start:  uvicorn main:app --reload      (docs at http://127.0.0.1:8000/docs)
# Use "pip install -r requirements.txt" to install required packages in your local terminal

import uvicorn
from fastapi import FastAPI
from routers.system_router import router as system_router
from routers.market_router import router as market_router

app = FastAPI(title="Anomaly Finderz", version="4.0.2")

app.include_router(system_router)
app.include_router(market_router)

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload = True)
