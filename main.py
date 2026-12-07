#Start:  uvicorn main:app --reload      (docs at http://127.0.0.1:8000/docs)
# Use "pip install -r requirements.txt" to install required packages in your local terminal

import uvicorn
from fastapi import FastAPI

app = FastAPI(title="Anomaly Finderz", version="1.0")


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload = True)

