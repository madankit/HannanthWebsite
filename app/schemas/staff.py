from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class PartyIn(BaseModel):
    company_name: str
    gst_number: Optional[str] = None
    address: Optional[str] = None
    contact_number: Optional[str] = None

class LoadIn(BaseModel):
    party_id: int
    date: Optional[datetime] = None
    truck_number: str
    driver_number: Optional[str] = None
    transport_name: Optional[str] = None
    purchase_from: Optional[str] = None
    sales_to: Optional[str] = None

class RateIn(BaseModel):
    party_id: int
    purchase_rate: Optional[float] = None
    sales_rate: Optional[float] = None

class StatusUpdateIn(BaseModel):
    load_id: int
    status_text: str
    other_update_text: Optional[str] = None

class WeightIn(BaseModel):
    load_id: int
    gross_weight: Optional[float] = None
    drums: Optional[int] = None
    net_weight: Optional[float] = None
    weight_slip_link: Optional[str] = None

class PayBillIn(BaseModel):
    party_id: int
    load_id: Optional[int] = None
    update_type: str          # "Update Invoice" | "Payment Update"
    payment_type: Optional[str] = None  # "Received" | "Sent"

class ReleaseIn(BaseModel):
    load_id: int
    release_done: int         # 0/1

class DocumentIn(BaseModel):
    party_id: int
    load_id: Optional[int] = None
    type: str                 # "Weight Slip" | "Invoice" | "Other Download"
    link: str
