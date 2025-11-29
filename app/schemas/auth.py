from pydantic import BaseModel
from typing import Literal
from typing import Optional

class SignupRequest(BaseModel):
    # STEP 1: Request OTP (no user insert)
    role_code: Literal["ADMIN", "STAFF", "CLIENT"]
    full_name: str
    phone_e164: str
    email: str | None = None
    device_id: str | None = None  # optional from frontend


class VerifySignupOtpRequest(BaseModel):
    # STEP 2: Verify OTP and create user
    role_code: Literal["ADMIN", "STAFF", "CLIENT"]
    full_name: str
    phone_e164: str
    email: str | None = None
    device_id: str | None = None
    otp_code: str                  # OTP entered by user


class SignupResponse(BaseModel):
    message: str
    user_id: int | None = None

class SignupIn(BaseModel):
    role_code: str       # ADMIN/STAFF/CLIENT
    full_name: str
    phone_e164: str
    email: Optional[str] = None

class OTPRequestIn(BaseModel):
    phone_e164: str
    device_id: str

class OTPVerifyIn(BaseModel):
    phone_e164: str
    device_id: str
    otp_code: str

class LoginOtpRequest(BaseModel):
    phone_e164: str
    device_id: str | None = None


class VerifyLoginOtpRequest(BaseModel):
    phone_e164: str
    device_id: str | None = None
    otp_code: str


class LoginResponse(BaseModel):
    message: str
    user_id: int
    full_name: str
    role_code: str
    role_name: str
