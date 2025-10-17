# app/models.py
from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field, Relationship


class Picker(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str


class PickTicket(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    ticket_number: str
    location: Optional[str] = None
    items: Optional[str] = None  # simple CSV/JSON string if needed
    created_at: datetime = Field(default_factory=datetime.utcnow)


class PickRecord(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    picker_id: int = Field(foreign_key="picker.id")
    pickticket_id: int = Field(foreign_key="pickticket.id")
    picked_at: datetime = Field(default_factory=datetime.utcnow)
    duration_seconds: Optional[int] = None
