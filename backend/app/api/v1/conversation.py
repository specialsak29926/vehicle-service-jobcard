"""
Conversation API Endpoints - AI voice intake conversation flow.

Handles:
- Starting new conversations
- Processing voice responses
- Skipping optional steps
- Completing conversations and creating job cards
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from typing import Optional
import base64
import structlog

from app.core.database import get_db
from app.api.deps import get_current_user, get_current_tenant_id
from app.models.user import User
from app.models.conversation_session import ConversationState
from app.services.conversation_service import (
    ConversationService,
    ConversationError,
    SKIPPABLE_STATES,
    PROGRESS_STEPS,
)
from app.services.minio_service import get_minio_service
from app.schemas.conversation import (
    ConversationStartRequest,
    ConversationStartResponse,
    ConversationResponse,
    ConversationStatusResponse,
    ConversationCompleteResponse,
    ConversationErrorResponse,
)

router = APIRouter(prefix="/conversation", tags=["Conversation"])
logger = structlog.get_logger()


@router.post(
    "/start",
    response_model=ConversationStartResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Start a new AI intake conversation",
)
async def start_conversation(
    request: ConversationStartRequest = None,
    db: AsyncSession = Depends(get_db),
    tenant_id: UUID = Depends(get_current_tenant_id),
):
    """
    Start a new AI intake conversation.

    Returns the session ID and first prompt (welcome + ask phone).
    The prompt_audio_url contains a presigned URL to the TTS audio.
    """
    try:
        service = ConversationService(db, tenant_id)

        device_type = request.device_type if request else None
        channel = request.channel if request else None

        session, prompt_text, prompt_audio = await service.start_conversation(
            device_type=device_type,
            channel=channel,
        )

        # Return base64 audio directly (faster than MinIO)
        prompt_audio_url = None
        prompt_audio_base64 = None

        if prompt_audio and len(prompt_audio) > 100:
            # Return audio as base64 (no MinIO dependency)
            prompt_audio_base64 = base64.b64encode(prompt_audio).decode("utf-8")

            # Also try to get presigned URL if MinIO is available
            try:
                minio = get_minio_service()
                audio_path = session.prompt_audio_cache.get("welcome")
                if audio_path:
                    prompt_audio_url = await minio.get_presigned_url(audio_path)
            except Exception as e:
                logger.warning("MinIO not available, using base64 audio", error=str(e))

        return ConversationStartResponse(
            session_id=session.id,
            state=session.state.value,
            prompt_text=prompt_text,
            prompt_audio_url=prompt_audio_url,
            prompt_audio_base64=prompt_audio_base64,
            progress=PROGRESS_STEPS.get(session.state, 1),
            total_steps=6,
            can_skip=session.state in SKIPPABLE_STATES,
        )

    except Exception as e:
        logger.error("Failed to start conversation", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start conversation: {str(e)}",
        )


@router.post(
    "/{session_id}/respond",
    response_model=ConversationResponse,
    summary="Submit a response to the current prompt",
)
async def process_response(
    session_id: UUID,
    audio: Optional[UploadFile] = File(None),
    text_input: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    tenant_id: UUID = Depends(get_current_tenant_id),
):
    """
    Process customer's voice response.

    Either audio file or text_input should be provided.
    Audio is preferred; text_input is a backup if audio fails.

    Returns the next prompt and updated state.
    """
    try:
        service = ConversationService(db, tenant_id)

        # Read audio bytes if provided
        audio_bytes = None
        if audio:
            audio_bytes = await audio.read()

        session, prompt_text, prompt_audio, is_complete = await service.process_response(
            session_id=session_id,
            audio_bytes=audio_bytes,
            text_input=text_input,
        )

        # Return base64 audio directly (faster than MinIO)
        prompt_audio_url = None
        prompt_audio_base64 = None

        if prompt_audio and len(prompt_audio) > 100:
            prompt_audio_base64 = base64.b64encode(prompt_audio).decode("utf-8")

            # Also try MinIO URL as backup
            if session.prompt_audio_cache:
                try:
                    minio = get_minio_service()
                    for key, path in reversed(list(session.prompt_audio_cache.items())):
                        try:
                            prompt_audio_url = await minio.get_presigned_url(path)
                            break
                        except Exception:
                            continue
                except Exception as e:
                    logger.warning("MinIO not available", error=str(e))

        return ConversationResponse(
            session_id=session.id,
            state=session.state.value,
            prompt_text=prompt_text,
            prompt_audio_url=prompt_audio_url,
            prompt_audio_base64=prompt_audio_base64,
            is_complete=is_complete,
            progress=PROGRESS_STEPS.get(session.state, 1),
            total_steps=6,
            can_skip=session.state in SKIPPABLE_STATES,
            collected_data=session.collected_data,
            customer_type=session.customer_type.value,
        )

    except ConversationError as e:
        logger.warning("Conversation error", error=str(e), session_id=str(session_id))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error("Failed to process response", error=str(e), session_id=str(session_id))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process response: {str(e)}",
        )


@router.post(
    "/{session_id}/skip",
    response_model=ConversationResponse,
    summary="Skip the current optional step",
)
async def skip_current_step(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    tenant_id: UUID = Depends(get_current_tenant_id),
):
    """
    Skip the current step (only works for optional steps like feedback).

    Returns the next prompt.
    """
    try:
        service = ConversationService(db, tenant_id)

        session, prompt_text, prompt_audio, is_complete = await service.skip_current_step(
            session_id=session_id,
        )

        # Generate presigned URL for audio
        prompt_audio_url = None
        if prompt_audio and session.prompt_audio_cache:
            minio = get_minio_service()
            for key, path in reversed(list(session.prompt_audio_cache.items())):
                try:
                    prompt_audio_url = await minio.get_presigned_url(path)
                    break
                except Exception:
                    continue

        return ConversationResponse(
            session_id=session.id,
            state=session.state.value,
            prompt_text=prompt_text,
            prompt_audio_url=prompt_audio_url,
            is_complete=is_complete,
            progress=PROGRESS_STEPS.get(session.state, 1),
            total_steps=6,
            can_skip=session.state in SKIPPABLE_STATES,
            collected_data=session.collected_data,
            customer_type=session.customer_type.value,
        )

    except ConversationError as e:
        logger.warning("Cannot skip step", error=str(e), session_id=str(session_id))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error("Failed to skip step", error=str(e), session_id=str(session_id))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to skip step: {str(e)}",
        )


@router.get(
    "/{session_id}/status",
    response_model=ConversationStatusResponse,
    summary="Get conversation status",
)
async def get_conversation_status(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    tenant_id: UUID = Depends(get_current_tenant_id),
):
    """
    Get the current status of a conversation session.

    Returns current state, collected data, and progress.
    """
    try:
        service = ConversationService(db, tenant_id)
        status = await service.get_session_status(session_id)

        if not status:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation session not found",
            )

        return ConversationStatusResponse(**status)

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get status", error=str(e), session_id=str(session_id))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get status: {str(e)}",
        )


@router.post(
    "/{session_id}/complete",
    response_model=ConversationCompleteResponse,
    summary="Complete conversation and create job card",
)
async def complete_conversation(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    tenant_id: UUID = Depends(get_current_tenant_id),
    current_user: User = Depends(get_current_user),
):
    """
    Complete the conversation and create a job card.

    This is called after the customer confirms the summary.
    Creates a job card with all collected data and returns the job card ID.
    """
    try:
        from app.services.job_card_service import get_job_card_service

        conv_service = ConversationService(db, tenant_id)
        session_status = await conv_service.get_session_status(session_id)

        if not session_status:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation session not found",
            )

        if session_status["state"] != ConversationState.COMPLETE.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Conversation is not yet complete",
            )

        # Get job card service and create from conversation
        job_card_service = get_job_card_service(db)

        job_card = await job_card_service.create_from_conversation(
            session_id=session_id,
            tenant_id=tenant_id,
            advisor_id=current_user.id,
        )

        return ConversationCompleteResponse(
            session_id=session_id,
            job_card_id=job_card.id,
            job_card_number=f"JC-{str(job_card.id)[:8].upper()}",
            message="Job card created successfully",
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to complete conversation", error=str(e), session_id=str(session_id))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create job card: {str(e)}",
        )


@router.post(
    "/{session_id}/cancel",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cancel an active conversation",
)
async def cancel_conversation(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    tenant_id: UUID = Depends(get_current_tenant_id),
):
    """
    Cancel an active conversation session.

    The session will be marked as cancelled and cannot be resumed.
    """
    try:
        service = ConversationService(db, tenant_id)
        success = await service.cancel_session(session_id)

        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation session not found or already completed",
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to cancel conversation", error=str(e), session_id=str(session_id))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cancel conversation: {str(e)}",
        )


# Customer-facing endpoint (no auth required)
@router.post(
    "/customer/start",
    response_model=ConversationStartResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Start conversation (customer-facing, no auth)",
)
async def start_customer_conversation(
    request: ConversationStartRequest = None,
    db: AsyncSession = Depends(get_db),
):
    """
    Start a new conversation for customer self-service.

    This endpoint doesn't require authentication - it's meant for
    customer-facing kiosks or the customer app.

    Note: Requires tenant_id to be determined from request context
    (e.g., subdomain, API key, or hardcoded for demo).
    """
    # For demo, use a default tenant. In production, this would be determined
    # from the request context (subdomain, API key, etc.)
    from app.config import get_settings
    from sqlalchemy import select
    from app.models.tenant import Tenant

    settings = get_settings()

    # Get first tenant for demo (in production, derive from context)
    result = await db.execute(select(Tenant).limit(1))
    tenant = result.scalar_one_or_none()

    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No tenant configured",
        )

    tenant_id = tenant.id

    try:
        service = ConversationService(db, tenant_id)

        device_type = request.device_type if request else "customer_app"
        channel = request.channel if request else "customer"

        session, prompt_text, prompt_audio = await service.start_conversation(
            device_type=device_type,
            channel=channel,
        )

        # Return base64 audio directly
        prompt_audio_url = None
        prompt_audio_base64 = None

        if prompt_audio and len(prompt_audio) > 100:
            prompt_audio_base64 = base64.b64encode(prompt_audio).decode("utf-8")

            try:
                minio = get_minio_service()
                audio_path = session.prompt_audio_cache.get("welcome")
                if audio_path:
                    prompt_audio_url = await minio.get_presigned_url(audio_path)
            except Exception as e:
                logger.warning("MinIO not available", error=str(e))

        return ConversationStartResponse(
            session_id=session.id,
            state=session.state.value,
            prompt_text=prompt_text,
            prompt_audio_url=prompt_audio_url,
            prompt_audio_base64=prompt_audio_base64,
            progress=PROGRESS_STEPS.get(session.state, 1),
            total_steps=6,
            can_skip=session.state in SKIPPABLE_STATES,
        )

    except Exception as e:
        logger.error("Failed to start customer conversation", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start conversation: {str(e)}",
        )


@router.post(
    "/customer/{session_id}/respond",
    response_model=ConversationResponse,
    summary="Submit response (customer-facing, no auth)",
)
async def process_customer_response(
    session_id: UUID,
    audio: Optional[UploadFile] = File(None),
    text_input: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
):
    """
    Process customer's voice response (no auth required).

    For customer-facing kiosks/apps.
    """
    from sqlalchemy import select
    from app.models.conversation_session import ConversationSession

    # Get tenant from session
    result = await db.execute(
        select(ConversationSession).where(ConversationSession.id == session_id)
    )
    session_obj = result.scalar_one_or_none()

    if not session_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation session not found",
        )

    tenant_id = session_obj.tenant_id

    try:
        service = ConversationService(db, tenant_id)

        audio_bytes = None
        if audio:
            audio_bytes = await audio.read()

        session, prompt_text, prompt_audio, is_complete = await service.process_response(
            session_id=session_id,
            audio_bytes=audio_bytes,
            text_input=text_input,
        )

        # Return base64 audio directly
        prompt_audio_url = None
        prompt_audio_base64 = None

        if prompt_audio and len(prompt_audio) > 100:
            prompt_audio_base64 = base64.b64encode(prompt_audio).decode("utf-8")

            if session.prompt_audio_cache:
                try:
                    minio = get_minio_service()
                    for key, path in reversed(list(session.prompt_audio_cache.items())):
                        try:
                            prompt_audio_url = await minio.get_presigned_url(path)
                            break
                        except Exception:
                            continue
                except Exception as e:
                    logger.warning("MinIO not available", error=str(e))

        return ConversationResponse(
            session_id=session.id,
            state=session.state.value,
            prompt_text=prompt_text,
            prompt_audio_url=prompt_audio_url,
            prompt_audio_base64=prompt_audio_base64,
            is_complete=is_complete,
            progress=PROGRESS_STEPS.get(session.state, 1),
            total_steps=6,
            can_skip=session.state in SKIPPABLE_STATES,
            collected_data=session.collected_data,
            customer_type=session.customer_type.value,
        )

    except ConversationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error("Failed to process customer response", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process response: {str(e)}",
        )
