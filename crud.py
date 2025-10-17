# app/crud.py
from datetime import datetime, timedelta
from typing import List, Tuple, Optional
from sqlmodel import SQLModel, create_engine, Session, select, func
from .models import Picker, PickTicket, PickRecord

# SQLite DB file in project root
engine = create_engine("sqlite:///./picker.db", echo=False, connect_args={"check_same_thread": False})


def create_db_and_tables():
    SQLModel.metadata.create_all(engine)


# Picker operations
def add_picker(name: str) -> Picker:
    with Session(engine) as session:
        p = Picker(name=name)
        session.add(p)
        session.commit()
        session.refresh(p)
        return p


def list_pickers() -> List[Picker]:
    with Session(engine) as session:
        q = select(Picker)
        return session.exec(q).all()


# Ticket operations
def get_ticket_by_number(ticket_number: str) -> Optional[PickTicket]:
    with Session(engine) as session:
        q = select(PickTicket).where(PickTicket.ticket_number == ticket_number)
        return session.exec(q).first()


def create_ticket(ticket_number: str, location: Optional[str] = None, items: Optional[str] = None) -> PickTicket:
    with Session(engine) as session:
        t = PickTicket(ticket_number=ticket_number, location=location, items=items)
        session.add(t)
        session.commit()
        session.refresh(t)
        return t


def get_or_create_ticket(ticket_number: str) -> PickTicket:
    existing = get_ticket_by_number(ticket_number)
    if existing:
        return existing
    return create_ticket(ticket_number)


# Pick recording
def mark_picked_by_ticket_number(picker_id: int, ticket_number: str) -> PickRecord:
    with Session(engine) as session:
        ticket = session.exec(select(PickTicket).where(PickTicket.ticket_number == ticket_number)).first()
        if ticket is None:
            ticket = PickTicket(ticket_number=ticket_number)
            session.add(ticket)
            session.commit()
            session.refresh(ticket)
        rec = PickRecord(picker_id=picker_id, pickticket_id=ticket.id, picked_at=datetime.utcnow())
        session.add(rec)
        session.commit()
        session.refresh(rec)
        return rec


# Stats: last hour per picker
def get_counts_last_hour() -> List[Tuple[int, str, int]]:
    now = datetime.utcnow()
    hour_start = now - timedelta(hours=1)
    with Session(engine) as session:
        q = select(Picker.id, Picker.name, func.count(PickRecord.id)).join(PickRecord, PickRecord.picker_id == Picker.id, isouter=True).where(
            (PickRecord.picked_at >= hour_start) & (PickRecord.picked_at <= now)
        ).group_by(Picker.id)
        rows = session.exec(q).all()
        # rows are tuples (id, name, count) but if a picker has 0 picks in last hour they won't appear.
        return [(r[0], r[1], r[2]) for r in rows]


# Stats: shift between two datetimes (ISO strings expected by API)
def get_picker_counts_for_shift(shift_start: datetime, shift_end: datetime) -> List[Tuple[int, str, int]]:
    with Session(engine) as session:
        q = select(Picker.id, Picker.name, func.count(PickRecord.id)).join(PickRecord, PickRecord.picker_id == Picker.id, isouter=True).where(
            (PickRecord.picked_at >= shift_start) & (PickRecord.picked_at < shift_end)
        ).group_by(Picker.id)
        rows = session.exec(q).all()
        return [(r[0], r[1], r[2]) for r in rows]
