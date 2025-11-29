from pydantic import BaseModel
from typing import Optional

class ClientStaffIn(BaseModel):
    party_id: int
    name: Optional[str] = None
    mobile_number: str
