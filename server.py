import os
import sqlite3
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field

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


class SalesReply(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    action_id: UUID
    message: str = Field(min_length=1, max_length=3000)


class CloseLead(BaseModel):
    action_id: UUID
    outcome: Literal["Successful", "Unsuccessful"]


@app.post("/leads/{lead_id}/actions")
def sales_action(lead_id: UUID, action: SalesReply | CloseLead):
    try:
        return crm.sales_action(str(lead_id), **action.model_dump())
    except KeyError as error:
        raise HTTPException(404, "Lead no longer exists.") from error
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


@app.delete("/leads/{lead_id}", status_code=204)
def delete_lead(lead_id: UUID):
    crm.delete(str(lead_id))


app.mount("/", StaticFiles(directory="public", html=True))
if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=3000)
