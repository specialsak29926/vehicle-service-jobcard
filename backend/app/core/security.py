from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
import secrets
import uuid

from app.config import get_settings

settings = get_settings()


def generate_otp(length: int = 6) -> str:
    """Generate a random numeric OTP."""
    return ''.join([str(secrets.randbelow(10)) for _ in range(length)])


def generate_session_token() -> str:
    """Generate a cryptographically secure session token."""
    return secrets.token_hex(32)  # 64 character hex string


async def create_session(
    db: AsyncSession,
    user_id: uuid.UUID,
    device_info: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    expires_hours: int = None,
) -> "Session":
    """
    Create a new session for the user.

    Args:
        db: Database session
        user_id: The user's UUID
        device_info: Optional device information
        ip_address: Optional IP address
        user_agent: Optional user agent string
        expires_hours: Session expiry in hours (defaults to config)

    Returns:
        The created Session object
    """
    from app.models.session import Session

    if expires_hours is None:
        expires_hours = settings.SESSION_EXPIRE_HOURS

    session_token = generate_session_token()

    session = Session(
        session_token=session_token,
        user_id=user_id,
        device_info=device_info,
        ip_address=ip_address,
        user_agent=user_agent,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=expires_hours),
    )

    db.add(session)
    await db.flush()

    return session


async def get_session_by_token(
    db: AsyncSession,
    session_token: str,
) -> Optional["Session"]:
    """
    Get a session by its token.

    Args:
        db: Database session
        session_token: The session token

    Returns:
        The Session object if found and valid, None otherwise
    """
    from app.models.session import Session

    result = await db.execute(
        select(Session).where(
            Session.session_token == session_token,
            Session.is_active == True,
        )
    )
    session = result.scalar_one_or_none()

    if session and session.is_expired:
        # Auto-invalidate expired session
        session.is_active = False
        await db.commit()
        return None

    return session


async def refresh_session(
    db: AsyncSession,
    session: "Session",
    extend_hours: int = None,
) -> "Session":
    """
    Refresh/extend a session's expiry.

    Args:
        db: Database session
        session: The Session object to refresh
        extend_hours: Hours to extend (defaults to config)

    Returns:
        The refreshed Session object
    """
    if extend_hours is None:
        extend_hours = settings.SESSION_EXPIRE_HOURS

    session.last_activity_at = datetime.now(timezone.utc)
    session.expires_at = datetime.now(timezone.utc) + timedelta(hours=extend_hours)
    await db.commit()

    return session


async def invalidate_session(
    db: AsyncSession,
    session_token: str,
) -> bool:
    """
    Invalidate a session (logout).

    Args:
        db: Database session
        session_token: The session token to invalidate

    Returns:
        True if session was found and invalidated, False otherwise
    """
    from app.models.session import Session

    result = await db.execute(
        select(Session).where(Session.session_token == session_token)
    )
    session = result.scalar_one_or_none()

    if session:
        session.is_active = False
        await db.commit()
        return True

    return False


async def invalidate_all_user_sessions(
    db: AsyncSession,
    user_id: uuid.UUID,
    except_token: Optional[str] = None,
) -> int:
    """
    Invalidate all sessions for a user (logout from all devices).

    Args:
        db: Database session
        user_id: The user's UUID
        except_token: Optional token to keep active (current session)

    Returns:
        Number of sessions invalidated
    """
    from app.models.session import Session

    query = select(Session).where(
        Session.user_id == user_id,
        Session.is_active == True,
    )

    if except_token:
        query = query.where(Session.session_token != except_token)

    result = await db.execute(query)
    sessions = result.scalars().all()

    count = 0
    for session in sessions:
        session.is_active = False
        count += 1

    await db.commit()
    return count


async def cleanup_expired_sessions(db: AsyncSession) -> int:
    """
    Clean up expired sessions from the database.
    Should be run periodically (e.g., via Celery beat).

    Args:
        db: Database session

    Returns:
        Number of sessions deleted
    """
    from app.models.session import Session

    result = await db.execute(
        delete(Session).where(
            Session.expires_at < datetime.now(timezone.utc)
        )
    )
    await db.commit()

    return result.rowcount


async def get_user_active_sessions(
    db: AsyncSession,
    user_id: uuid.UUID,
) -> list:
    """
    Get all active sessions for a user.

    Args:
        db: Database session
        user_id: The user's UUID

    Returns:
        List of active Session objects
    """
    from app.models.session import Session

    result = await db.execute(
        select(Session).where(
            Session.user_id == user_id,
            Session.is_active == True,
            Session.expires_at > datetime.now(timezone.utc),
        ).order_by(Session.last_activity_at.desc())
    )

    return result.scalars().all()
