import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import insert, select
from app.db.session import get_session
from app.db.schema import staff_members, loads, status_updates, paybill_updates, release_status, documents
from app.schemas.client import ClientStaffIn
from app.schemas.staff import LoadIn
from app.services.common import to_date

logger = logging.getLogger("client")
router = APIRouter(prefix="/client", tags=["client"])

def stored(): return {"message": "Data stored"}

@router.post("/add-staff")
def add_staff(payload: ClientStaffIn, session: Session = Depends(get_session)):
    try:
        session.execute(insert(staff_members).values(**payload.model_dump()))
        session.commit()
        return stored()
    except Exception:
        session.rollback()
        logger.exception("client add_staff failed")
        raise HTTPException(status_code=500, detail="Store failed")

@router.post("/new-load")
def new_load(payload: LoadIn, session: Session = Depends(get_session)):
    try:
        values = payload.model_dump()
        values["date"] = to_date(values.get("date"))
        session.execute(insert(loads).values(**values))
        session.commit()
        return stored()
    except Exception:
        session.rollback()
        logger.exception("client new_load failed")
        raise HTTPException(status_code=500, detail="Store failed")

@router.get("/view-status")
def view_status(truck_number: str = Query(...), session: Session = Depends(get_session)):
    try:
        load_row = session.execute(
            select(loads.c.id, loads.c.truck_number, loads.c.party_id)
            .where(loads.c.truck_number == truck_number)
            .limit(1)
        ).fetchone()
        if not load_row:
            raise HTTPException(status_code=404, detail="Truck not found")

        status_row = session.execute(
            select(status_updates.c.status_text, status_updates.c.other_update_text)
            .where(status_updates.c.load_id == load_row.id)
            .order_by(status_updates.c.id.desc()).limit(1)
        ).fetchone()

        pb = session.execute(
            select(paybill_updates.c.update_type, paybill_updates.c.payment_type)
            .where(paybill_updates.c.load_id == load_row.id)
            .order_by(paybill_updates.c.id.desc()).limit(1)
        ).fetchone()

        rel = session.execute(
            select(release_status.c.release_done).where(release_status.c.load_id == load_row.id)
        ).scalar_one_or_none()

        return {
            "truck_number": load_row.truck_number,
            "truck_status": (status_row.status_text if status_row else None),
            "payment_status": (pb.payment_type if pb and pb.update_type == "Payment Update" else None),
            "release_status": rel
        }
    except HTTPException:
        raise
    except Exception:
        logger.exception("view_status failed")
        raise HTTPException(status_code=500, detail="Fetch failed")

@router.get("/downloads")
def downloads(party_id: int, type: str | None = None, session: Session = Depends(get_session)):
    try:
        q = select(documents).where(documents.c.party_id == party_id)
        if type:
            q = q.where(documents.c.type == type)
        rows = session.execute(q).fetchall()
        return [{"id": r.id, "type": r.type, "link": r.link, "load_id": r.load_id} for r in rows]
    except Exception:
        logger.exception("downloads failed")
        raise HTTPException(status_code=500, detail="Fetch failed")
