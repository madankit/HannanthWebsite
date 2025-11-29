import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import insert
from app.db.session import get_session
from app.db.schema import (
    parties, loads, rates, status_updates, weight_details,
    paybill_updates, release_status, documents
)
from app.schemas.staff import (
    PartyIn, LoadIn, RateIn, StatusUpdateIn,
    WeightIn, PayBillIn, ReleaseIn, DocumentIn
)
from app.services.common import to_date

logger = logging.getLogger("staff")
router = APIRouter(prefix="/staff", tags=["staff"])

def stored(): return {"message": "Data stored"}

@router.post("/parties")
def add_party(payload: PartyIn, session: Session = Depends(get_session)):
    try:
        session.execute(insert(parties).values(**payload.model_dump()))
        session.commit()
        return stored()
    except Exception:
        session.rollback()
        logger.exception("add_party failed")
        raise HTTPException(status_code=500, detail="Store failed")

@router.post("/loads")
def new_load(payload: LoadIn, session: Session = Depends(get_session)):
    try:
        values = payload.model_dump()
        values["date"] = to_date(values.get("date"))
        session.execute(insert(loads).values(**values))
        session.commit()
        return stored()
    except Exception:
        session.rollback()
        logger.exception("new_load failed")
        raise HTTPException(status_code=500, detail="Store failed")

@router.post("/rates")
def rate_update(payload: RateIn, session: Session = Depends(get_session)):
    try:
        session.execute(insert(rates).values(**payload.model_dump()))
        session.commit()
        return stored()
    except Exception:
        session.rollback()
        logger.exception("rate_update failed")
        raise HTTPException(status_code=500, detail="Store failed")

@router.post("/status-updates")
def status_update(payload: StatusUpdateIn, session: Session = Depends(get_session)):
    try:
        session.execute(insert(status_updates).values(**payload.model_dump()))
        session.commit()
        return stored()
    except Exception:
        session.rollback()
        logger.exception("status_update failed")
        raise HTTPException(status_code=500, detail="Store failed")

@router.post("/weights")
def weights(payload: WeightIn, session: Session = Depends(get_session)):
    try:
        session.execute(insert(weight_details).values(**payload.model_dump()))
        session.commit()
        return stored()
    except Exception:
        session.rollback()
        logger.exception("weights failed")
        raise HTTPException(status_code=500, detail="Store failed")

@router.post("/paybill-updates")
def paybill(payload: PayBillIn, session: Session = Depends(get_session)):
    try:
        session.execute(insert(paybill_updates).values(**payload.model_dump()))
        session.commit()
        return stored()
    except Exception:
        session.rollback()
        logger.exception("paybill failed")
        raise HTTPException(status_code=500, detail="Store failed")

@router.post("/release-update")
def release_update(payload: ReleaseIn, session: Session = Depends(get_session)):
    try:
        session.execute(insert(release_status).values(**payload.model_dump()))
        session.commit()
        return stored()
    except Exception:
        session.rollback()
        logger.exception("release_update failed")
        raise HTTPException(status_code=500, detail="Store failed")

@router.post("/documents")
def docs(payload: DocumentIn, session: Session = Depends(get_session)):
    try:
        session.execute(insert(documents).values(**payload.model_dump()))
        session.commit()
        return stored()
    except Exception:
        session.rollback()
        logger.exception("documents failed")
        raise HTTPException(status_code=500, detail="Store failed")
