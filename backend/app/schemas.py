"""Pydantic schemas for request/response bodies."""
from datetime import datetime, date
from typing import Optional

from pydantic import BaseModel, ConfigDict


# ---------- HCP ----------
class HCPBase(BaseModel):
    name: str
    specialty: str = "General Medicine"
    hospital: str = ""
    city: str = ""
    email: str = ""
    phone: str = ""


class HCPCreate(HCPBase):
    pass


class HCPOut(HCPBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


# ---------- Interaction ----------
class InteractionBase(BaseModel):
    hcp_id: int
    interaction_type: str = "Meeting"
    interaction_date: date
    products_discussed: str = ""
    notes: str = ""
    sentiment: str = "Neutral"
    samples_provided: str = ""
    follow_up_required: bool = False


class InteractionCreate(InteractionBase):
    logged_via: str = "form"


class InteractionUpdate(BaseModel):
    interaction_type: Optional[str] = None
    interaction_date: Optional[date] = None
    products_discussed: Optional[str] = None
    notes: Optional[str] = None
    sentiment: Optional[str] = None
    samples_provided: Optional[str] = None
    follow_up_required: Optional[bool] = None


class InteractionOut(InteractionBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    summary: str
    logged_via: str
    created_at: datetime
    updated_at: datetime
    hcp: HCPOut


# ---------- Follow-up ----------
class FollowUpOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    hcp_id: int
    due_date: date
    note: str
    status: str
    created_at: datetime
    hcp: HCPOut


# ---------- Chat ----------
class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"


class ChatResponse(BaseModel):
    reply: str
    tools_used: list[str] = []
    data_changed: bool = False
