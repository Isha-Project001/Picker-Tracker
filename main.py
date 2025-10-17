# app/main.py
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlmodel import Session, select
from datetime import datetime
from pathlib import Path
from typing import List
from .crud import (
    engine,
    create_db_and_tables,
    add_picker,
    list_pickers,
    create_ticket,
    get_or_create_ticket,
    mark_picked_by_ticket_number,
    get_counts_last_hour,
    get_picker_counts_for_shift,
)
from .websocket_manager import manager

# make static path robust
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="Picker Tracker")
app.mount("/static", StaticFiles(directory="static"), name="static")


# create db if not exists
create_db_and_tables()

# ------------------ API endpoints ------------------
@app.post("/api/pickers/")
def api_add_picker(name: str = Form(...)):
    p = add_picker(name)
    return {"id": p.id, "name": p.name}

@app.get("/api/pickers/")
def api_list_pickers():
    return [{"id": p.id, "name": p.name} for p in list_pickers()]

@app.post("/api/tickets/")
def api_create_ticket(ticket_number: str = Form(...), location: str = Form(None), items: str = Form(None)):
    t = create_ticket(ticket_number=ticket_number, location=location, items=items)
    return {"id": t.id, "ticket_number": t.ticket_number}

@app.post("/api/pick/")
async def api_mark_pick(picker_id: int = Form(...), ticket_number: str = Form(...)):
    # Basic validation: ensure picker exists
    with Session(engine) as session:
        q = select().where()  # dummy to keep session context if needed
        # check picker exists
        q2 = select("id").select_from("picker")  # placeholder (we'll do a safe check below)
    # Instead, do a safer check:
    from sqlmodel import select
    from .models import Picker
    with Session(engine) as session:
        p = session.exec(select(Picker).where(Picker.id == picker_id)).first()
        if not p:
            raise HTTPException(status_code=400, detail=f"Picker id {picker_id} not found")
    # record pick by ticket_number (creates ticket if not present)
    rec = mark_picked_by_ticket_number(picker_id, ticket_number)
    # after recording, broadcast last hour stats to connected dashboards
    rows = get_counts_last_hour()
    await manager.broadcast({"type": "stats_hour", "data": [{"picker_id": r[0], "name": r[1], "count": r[2]} for r in rows]})
    return {"status": "ok", "picked_at": rec.picked_at.isoformat()}

@app.get("/api/stats/hour")
def stats_hour():
    rows = get_counts_last_hour()
    return [{"picker_id": r[0], "name": r[1], "count": r[2]} for r in rows]

@app.get("/api/stats/shift")
def stats_shift(start_iso: str, end_iso: str):
    """
    Provide start_iso and end_iso as ISO-format datetimes (e.g., 2025-10-16T07:00:00).
    Returns counts per picker between [start_iso, end_iso).
    """
    try:
        start = datetime.fromisoformat(start_iso)
        end = datetime.fromisoformat(end_iso)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid ISO datetime format. Use YYYY-MM-DDTHH:MM:SS")
    rows = get_picker_counts_for_shift(start, end)
    return [{"picker_id": r[0], "name": r[1], "count": r[2]} for r in rows]


# ------------------ WebSocket for live dashboards ------------------
@app.websocket("/ws/dashboard")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # keep connection open; optionally clients can send pings
            msg = await websocket.receive_text()
            # ignore received messages for now
    except WebSocketDisconnect:
        manager.disconnect(websocket)


# optional root page redirect or health check
@app.get("/")
def root():
    return {"message": "Picker Tracker running. Use /static/picker.html or /static/dashboard.html"}
