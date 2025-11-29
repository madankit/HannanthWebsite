from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db.session import get_db
from app.db.schema import users, roles
from app.schemas.auth import (
    SignupRequest,
    VerifySignupOtpRequest,
    SignupResponse,
    LoginOtpRequest,
    VerifyLoginOtpRequest,
    LoginResponse,
)
from app.services.otp_service import send_otp
from app.db.schema import otp_logins 
from datetime import datetime, timedelta
from sqlalchemy import select, insert, update



router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/signup", response_model=SignupResponse)
def signup(payload: SignupRequest, session: Session = Depends(get_db)):
    """
    STEP 1: Request OTP for signup.
    - Does NOT create the user.
    - Sends OTP via WhatsApp (respecting 48h/device rule).
    """
    phone = payload.phone_e164.strip()
    device_id = payload.device_id or "signup-web"
    normalized_role = payload.role_code.upper()

    # 1) Validate role exists
    role_id = session.execute(
        select(roles.c.id).where(roles.c.role_code == normalized_role)
    ).scalar_one_or_none()

    if role_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid role_code: {payload.role_code}",
        )

    # 2) Device id from frontend or default
    device_id = payload.device_id or "signup-web"

    # 3) If user already exists, treat as login OTP request
    existing_id = session.execute(
    select(users.c.id).where(users.c.phone_e164 == phone)
    ).scalar_one_or_none()

    if existing_id:
        otp_msg = send_otp(session, phone_e164=payload.phone_e164, device_id=device_id,enforce_cooldown=True)
        return SignupResponse(
            message=f"User already registered. {otp_msg}",
            user_id=existing_id,
        )

    # 4) New user flow – just send OTP, don't insert user yet
    otp_msg = send_otp(session,phone_e164=phone,device_id=device_id,enforce_cooldown=True)

    return SignupResponse(
        message=f"OTP sent for signup. {otp_msg}",
        user_id=None,
    )

@router.post("/verify-signup-otp", response_model=SignupResponse)
def verify_signup_otp(payload: VerifySignupOtpRequest, session: Session = Depends(get_db)):
    """
    STEP 2: Verify OTP and create user.
    - Checks latest OTP for this phone/device (within 48h).
    - If valid, creates user (if not exists).
    - Then links otp_logins.user_id to the created user and sets verified_at.
    """

    normalized_role = payload.role_code.upper()
    phone = payload.phone_e164.strip()
    device_id = payload.device_id or "signup-web"

    # 1) Role validation
    role_id = session.execute(
        select(roles.c.id).where(roles.c.role_code == normalized_role)
    ).scalar_one_or_none()
    if role_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid role_code: {payload.role_code}",
        )

    # 2) Fetch latest OTP for this phone + device
    cutoff = datetime.utcnow() - timedelta(hours=48)

    latest_row = session.execute(
        select(
            otp_logins.c.id,
            otp_logins.c.otp_code,
            otp_logins.c.created_at,
        )
        .where(
            otp_logins.c.phone_e164 == phone,
            otp_logins.c.device_id == device_id,
        )
        .order_by(otp_logins.c.created_at.desc())
        .limit(1)
    ).first()

    if not latest_row:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No OTP found for this phone/device. Please request a new OTP.",
        )

    otp_row_id, db_otp, created_at = latest_row

    # Check expiry
    if created_at < cutoff:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OTP expired. Please request a new OTP.",
        )

    # Check code match
    if payload.otp_code.strip() != db_otp.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid OTP.",
        )

    # 3) If OTP is valid, create user (unless already exists)
    existing_id = session.execute(
        select(users.c.id).where(users.c.phone_e164 == phone)
    ).scalar_one_or_none()

    if existing_id:
        user_id = existing_id
    else:
        try:
            result = session.execute(
                insert(users).values(
                    role_id=role_id,
                    full_name=payload.full_name,
                    phone_e164=phone,
                    email=payload.email,
                )
            )
            session.commit()
            user_id = result.lastrowid
        except IntegrityError as exc:
            session.rollback()
            raise HTTPException(
                status_code=500,
                detail=f"Unexpected DB error during signup: {exc.orig}",
            )

    # 4) Link OTP record to this user and mark as verified
    session.execute(
        update(otp_logins)
        .where(otp_logins.c.id == otp_row_id)
        .values(
            user_id=user_id,
            verified_at=datetime.utcnow(),
        )
    )
    session.commit()

    return SignupResponse(
        message="Signup completed. OTP verified and user created.",
        user_id=user_id,
    )

@router.post("/login/request-otp", response_model=SignupResponse)
def login_request_otp(payload: LoginOtpRequest, session: Session = Depends(get_db)):
    """
    STEP 1 (Login): send OTP to an existing user.
    - Requires that user with this phone exists.
    - Does NOT create any user.
    """

    phone = payload.phone_e164.strip()
    device_id = payload.device_id or "login-web"

    # 1) Find user + role by phone
    row = session.execute(
        select(
            users.c.id,
            users.c.full_name,
            roles.c.role_code,
            roles.c.name,
        )
        .join(roles, roles.c.id == users.c.role_id)
        .where(users.c.phone_e164 == phone)
    ).first()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No user registered with this phone number.",
        )

    user_id, full_name, role_code, role_name = row

    # 2) Send OTP (48h/device rule handled inside send_otp)
    otp_msg = send_otp(
    session,
    phone_e164=phone,
    device_id=device_id,
    enforce_cooldown=False,   # or just omit (defaults to True)
    )

    return SignupResponse(
        message=f"Login OTP sent. {otp_msg}",
        user_id=user_id,
    )

@router.post("/login/verify-otp", response_model=LoginResponse)
def login_verify_otp(payload: VerifyLoginOtpRequest, session: Session = Depends(get_db)):
    """
    STEP 2 (Login): verify OTP and return user + role.
    - Checks latest OTP for this phone/device (within 48h).
    - Does NOT create a user; user must already exist.
    """

    phone = payload.phone_e164.strip()
    device_id = payload.device_id or "login-web"

    # 1) Get user + role
    row = session.execute(
        select(
            users.c.id,
            users.c.full_name,
            roles.c.role_code,
            roles.c.name,
        )
        .join(roles, roles.c.id == users.c.role_id)
        .where(users.c.phone_e164 == phone)
    ).first()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No user registered with this phone number.",
        )

    user_id, full_name, role_code, role_name = row

    # 2) Fetch latest OTP for this phone + device
    cutoff = datetime.utcnow() - timedelta(hours=48)

    latest_row = session.execute(
        select(
            otp_logins.c.id,
            otp_logins.c.otp_code,
            otp_logins.c.created_at,
        )
        .where(
            otp_logins.c.phone_e164 == phone,
            otp_logins.c.device_id == device_id,
        )
        .order_by(otp_logins.c.created_at.desc())
        .limit(1)
    ).first()

    if not latest_row:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No OTP found for this phone/device. Please request a new OTP.",
        )

    otp_row_id, db_otp, created_at = latest_row

    # 3) Check expiry and value
    if created_at < cutoff:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OTP expired. Please request a new OTP.",
        )

    if payload.otp_code.strip() != db_otp.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid OTP.",
        )

    # 4) Mark OTP as verified & link user_id if not already set
    session.execute(
        update(otp_logins)
        .where(otp_logins.c.id == otp_row_id)
        .values(
            user_id=user_id,
            verified_at=datetime.utcnow(),
        )
    )
    session.commit()

    return LoginResponse(
        message="Login successful.",
        user_id=user_id,
        full_name=full_name,
        role_code=role_code,
        role_name=role_name,
    )


