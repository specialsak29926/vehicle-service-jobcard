from fastapi import Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload
from sqlalchemy import select
from typing import Optional
import uuid

from app.core.database import get_db
from app.core.security import get_session_by_token, refresh_session
from app.core.exceptions import UnauthorizedError, ForbiddenError
from app.models.user import User, UserRole
from app.models.session import Session
from app.config import get_settings

settings = get_settings()


async def get_session_token(
    authorization: Optional[str] = Header(None, description="Session token"),
    x_session_token: Optional[str] = Header(None, description="Session token (alternative header)"),
) -> str:
    """Extract session token from headers."""
    # Try Authorization header first (format: "Session <token>")
    if authorization:
        if authorization.startswith("Session "):
            return authorization.split(" ")[1]
        # Also support just the token
        if len(authorization) == 64:  # hex token length
            return authorization

    # Try X-Session-Token header
    if x_session_token:
        return x_session_token

    raise UnauthorizedError("Missing session token")


async def get_current_session(
    session_token: str = Depends(get_session_token),
    db: AsyncSession = Depends(get_db),
) -> Session:
    """Get and validate the current session."""
    session = await get_session_by_token(db, session_token)

    if session is None:
        raise UnauthorizedError("Invalid or expired session")

    # Optionally refresh session on activity
    if settings.SESSION_REFRESH_ON_ACTIVITY:
        await refresh_session(db, session)

    return session


async def get_current_user(
    session: Session = Depends(get_current_session),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Get the current authenticated user from session."""
    # Load user with tenant info
    result = await db.execute(
        select(User)
        .options(joinedload(User.tenant))
        .where(User.id == session.user_id)
    )
    user = result.scalar_one_or_none()

    if user is None:
        raise UnauthorizedError("User not found")

    if not user.is_active:
        raise UnauthorizedError("User account is deactivated")

    return user


async def get_current_tenant_id(
    current_user: User = Depends(get_current_user),
) -> uuid.UUID:
    """Get the tenant ID of the current user."""
    return current_user.tenant_id


async def get_current_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    """Require the current user to be an admin."""
    if current_user.role != UserRole.ADMIN:
        raise ForbiddenError("Admin access required")
    return current_user


async def get_current_advisor_or_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    """Require the current user to be an advisor or admin."""
    if current_user.role not in (UserRole.ADMIN, UserRole.ADVISOR):
        raise ForbiddenError("Advisor or Admin access required")
    return current_user


async def require_write_access(
    current_user: User = Depends(get_current_user),
) -> User:
    """Require the current user to have write access (not viewer)."""
    if current_user.role == UserRole.VIEWER:
        raise ForbiddenError("Viewers cannot perform this action")
    return current_user


async def get_optional_user(
    authorization: Optional[str] = Header(None),
    x_session_token: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    """Get the current user if authenticated, or None if not."""
    try:
        # Try to get session token
        session_token = None
        if authorization:
            if authorization.startswith("Session "):
                session_token = authorization.split(" ")[1]
            elif len(authorization) == 64:
                session_token = authorization
        elif x_session_token:
            session_token = x_session_token

        if not session_token:
            return None

        # Get session
        session = await get_session_by_token(db, session_token)
        if not session:
            return None

        # Get user
        user = await db.get(User, session.user_id)
        if user and user.is_active:
            return user

    except Exception:
        pass

    return None


def get_client_info(request: Request) -> dict:
    """Extract client information from request for session tracking."""
    return {
        "ip_address": request.client.host if request.client else None,
        "user_agent": request.headers.get("user-agent"),
        "device_info": request.headers.get("x-device-info"),
    }
