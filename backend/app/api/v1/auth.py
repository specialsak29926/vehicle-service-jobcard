from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uuid

from app.core.database import get_db
from app.core.security import (
    generate_otp,
    create_session,
    invalidate_session,
    invalidate_all_user_sessions,
    get_user_active_sessions,
)
from app.core.exceptions import UnauthorizedError, ValidationError, RateLimitError
from app.models.user import User, UserRole
from app.models.tenant import Tenant
from app.models.session import Session
from app.api.deps import get_current_user, get_current_session, get_client_info
from app.config import get_settings

router = APIRouter()
settings = get_settings()


# ============== Schemas ==============

class SendOTPRequest(BaseModel):
    phone: str = Field(
        ...,
        pattern=r"^[6-9]\d{9}$",
        description="10-digit Indian mobile number",
    )


class SendOTPResponse(BaseModel):
    message: str
    expires_in: int  # seconds


class VerifyOTPRequest(BaseModel):
    phone: str = Field(..., pattern=r"^[6-9]\d{9}$")
    otp: str = Field(..., min_length=6, max_length=6)


class SessionResponse(BaseModel):
    session_token: str
    expires_at: datetime
    user: dict


class UserResponse(BaseModel):
    id: str
    phone: str
    name: Optional[str]
    email: Optional[str]
    role: str
    tenant_id: str

    class Config:
        from_attributes = True


class UpdateProfileRequest(BaseModel):
    name: Optional[str] = Field(None, max_length=255)
    email: Optional[str] = Field(None, max_length=255)


class ActiveSessionResponse(BaseModel):
    id: str
    device_info: Optional[str]
    ip_address: Optional[str]
    created_at: datetime
    last_activity_at: datetime
    is_current: bool


class LogoutResponse(BaseModel):
    message: str


# ============== In-Memory OTP Storage (Replace with Redis in production) ==============
# TODO: Replace with Redis for production
_otp_storage: dict = {}
_otp_attempts: dict = {}


# ============== Endpoints ==============

@router.post("/send-otp", response_model=SendOTPResponse)
async def send_otp(
    request: SendOTPRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Send OTP to phone number.

    - Rate limited to 5 requests per hour per phone
    - OTP valid for 5 minutes
    """
    phone = request.phone

    # Rate limiting (simple in-memory, use Redis in production)
    attempts = _otp_attempts.get(phone, 0)
    if attempts >= 5:
        raise RateLimitError("Too many OTP requests. Try again later.")

    # Generate OTP
    otp = generate_otp(6)

    # Store OTP (in production, use Redis with expiry)
    _otp_storage[phone] = {
        "otp": otp,
        "created_at": datetime.utcnow(),
        "verified": False,
    }
    _otp_attempts[phone] = attempts + 1

    # TODO: Send OTP via SMS (MSG91)
    # For development, print OTP to console
    print(f"[DEV] OTP for {phone}: {otp}")

    return SendOTPResponse(
        message="OTP sent successfully",
        expires_in=300,  # 5 minutes
    )


@router.post("/verify-otp", response_model=SessionResponse)
async def verify_otp(
    request: VerifyOTPRequest,
    req: Request,
    db: AsyncSession = Depends(get_db),
):
    """
    Verify OTP and create a session.

    - Creates user if first time (auto-registration)
    - Returns session token for authenticated requests
    """
    phone = request.phone
    otp = request.otp

    # Verify OTP
    stored = _otp_storage.get(phone)
    if not stored:
        raise UnauthorizedError("No OTP found. Please request a new one.")

    # Check expiry (5 minutes)
    elapsed = (datetime.utcnow() - stored["created_at"]).total_seconds()
    if elapsed > 300:
        del _otp_storage[phone]
        raise UnauthorizedError("OTP expired. Please request a new one.")

    # Verify OTP value
    if stored["otp"] != otp:
        raise UnauthorizedError("Invalid OTP")

    # OTP verified - delete it
    del _otp_storage[phone]
    if phone in _otp_attempts:
        del _otp_attempts[phone]

    # Get or create user
    result = await db.execute(
        select(User).where(User.phone == phone)
    )
    user = result.scalar_one_or_none()

    if not user:
        # Create new tenant and user (first-time registration)
        tenant = Tenant(
            name=f"Service Center - {phone}",
        )
        db.add(tenant)
        await db.flush()

        user = User(
            phone=phone,
            tenant_id=tenant.id,
            role=UserRole.ADMIN,  # First user is admin
        )
        db.add(user)
        await db.flush()

    # Update last login
    user.last_login_at = datetime.utcnow()

    # Get client info
    client_info = get_client_info(req)

    # Check max sessions per user
    active_sessions = await get_user_active_sessions(db, user.id)
    if len(active_sessions) >= settings.SESSION_MAX_PER_USER:
        # Invalidate oldest session
        oldest = active_sessions[-1]
        oldest.is_active = False

    # Create session
    session = await create_session(
        db=db,
        user_id=user.id,
        device_info=client_info.get("device_info"),
        ip_address=client_info.get("ip_address"),
        user_agent=client_info.get("user_agent"),
    )

    await db.commit()

    return SessionResponse(
        session_token=session.session_token,
        expires_at=session.expires_at,
        user={
            "id": str(user.id),
            "phone": user.phone,
            "name": user.name,
            "role": user.role.value,
            "tenant_id": str(user.tenant_id),
        },
    )


@router.post("/logout", response_model=LogoutResponse)
async def logout(
    session: Session = Depends(get_current_session),
    db: AsyncSession = Depends(get_db),
):
    """
    Logout current session.
    """
    session.is_active = False
    await db.commit()

    return LogoutResponse(message="Logged out successfully")


@router.post("/logout-all", response_model=LogoutResponse)
async def logout_all_devices(
    session: Session = Depends(get_current_session),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Logout from all devices except current session.
    """
    count = await invalidate_all_user_sessions(
        db=db,
        user_id=current_user.id,
        except_token=session.session_token,
    )

    return LogoutResponse(message=f"Logged out from {count} other device(s)")


@router.get("/sessions", response_model=List[ActiveSessionResponse])
async def get_active_sessions(
    session: Session = Depends(get_current_session),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get all active sessions for the current user.
    """
    sessions = await get_user_active_sessions(db, current_user.id)

    return [
        ActiveSessionResponse(
            id=str(s.id),
            device_info=s.device_info,
            ip_address=s.ip_address,
            created_at=s.created_at,
            last_activity_at=s.last_activity_at,
            is_current=(s.session_token == session.session_token),
        )
        for s in sessions
    ]


@router.delete("/sessions/{session_id}", response_model=LogoutResponse)
async def revoke_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Revoke a specific session.
    """
    try:
        session_uuid = uuid.UUID(session_id)
    except ValueError:
        raise ValidationError("Invalid session ID")

    result = await db.execute(
        select(Session).where(
            Session.id == session_uuid,
            Session.user_id == current_user.id,
        )
    )
    target_session = result.scalar_one_or_none()

    if not target_session:
        raise ValidationError("Session not found")

    target_session.is_active = False
    await db.commit()

    return LogoutResponse(message="Session revoked successfully")


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
):
    """Get current user information."""
    return UserResponse(
        id=str(current_user.id),
        phone=current_user.phone,
        name=current_user.name,
        email=current_user.email,
        role=current_user.role.value,
        tenant_id=str(current_user.tenant_id),
    )


@router.patch("/me", response_model=UserResponse)
async def update_profile(
    request: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update current user profile."""
    if request.name is not None:
        current_user.name = request.name
    if request.email is not None:
        current_user.email = request.email

    await db.commit()
    await db.refresh(current_user)

    return UserResponse(
        id=str(current_user.id),
        phone=current_user.phone,
        name=current_user.name,
        email=current_user.email,
        role=current_user.role.value,
        tenant_id=str(current_user.tenant_id),
    )
