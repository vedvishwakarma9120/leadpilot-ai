import os
import sqlite3

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from qualification import MODEL
from workflow import CRM, Event

crm = CRM(os.getenv("CRM_PATH", "leads.sqlite"))
app = FastAPI(title="LeadPilot")


@app.get("/leads")
def inbox():
    return {"model": MODEL, "leads": crm.list()}


@app.post("/leads")
def receive(event: Event):
    try:
        return crm.submit(event)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    except (sqlite3.Error, OSError) as error:
        raise HTTPException(
            503, "Delivery failed. Retry the same submission."
        ) from error


app.mount("/", StaticFiles(directory="public", html=True))
if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=3000)
