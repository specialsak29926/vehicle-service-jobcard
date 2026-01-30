from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Body, Form
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from datetime import datetime
from typing import Optional, List

from app.api.deps import get_db, get_current_user, get_current_admin, require_write_access
from app.models.user import User
from app.models.job_card import JobCardStatus, InputType, CreatedByType
from app.schemas.job_card import (
    JobCardCreate,
    JobCardResponse,
    JobCardListResponse,
    JobCardIssueCreate,
    JobCardIssueResponse,
    JobCardHistoryResponse,
    ProcessingStatusResponse,
    ReopenRequest,
    RejectRequest,
)
from app.services.job_card_service import JobCardService
from app.services.audio_service import AudioService
from app.services.media_service import get_media_service, MediaService
from app.services.checklist_service import ChecklistService
from app.services.service_eligibility_service import ServiceEligibilityService
from app.schemas.dealership_template import (
    ChecklistEntryCreateRequest,
    ChecklistEntryUpdate,
    ChecklistCompleteRequest,
    JobCardChecklistResponse,
    ServiceEligibilityResponse,
)

router = APIRouter(prefix="/job-cards", tags=["Job Cards"])

# Allowed audio content types
ALLOWED_AUDIO_TYPES = [
    "audio/wav",
    "audio/mpeg",
    "audio/mp3",
    "audio/mp4",
    "audio/m4a",
    "audio/x-m4a",
    "audio/webm",
    "audio/ogg",
    "audio/aac",
    "audio/3gpp",
    "audio/amr",
]
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB


@router.post("/", response_model=JobCardResponse, status_code=201)
async def create_job_card(
    vehicle_id: UUID,
    audio: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Create a new job card by uploading an audio recording.

    1. Validates audio format (wav, mp3, m4a, webm)
    2. Uploads to MinIO storage
    3. Creates job card record with status=UPLOADING
    4. Dispatches Celery task for AI processing
    5. Returns job card with status=PROCESSING
    """
    # Validate content type
    if audio.content_type not in ALLOWED_AUDIO_TYPES:
        raise HTTPException(
            400,
            f"Invalid audio format. Allowed: wav, mp3, m4a, webm, ogg"
        )

    # Read and validate file size
    contents = await audio.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(400, "Audio file too large. Max 50MB.")

    # Upload to MinIO
    audio_service = AudioService()
    file_path = await audio_service.upload(
        file_content=contents,
        filename=audio.filename or "recording.m4a",
        tenant_id=current_user.tenant_id,
        content_type=audio.content_type,
    )

    # Create job card
    job_card_service = JobCardService(db)
    job_card = await job_card_service.create(
        tenant_id=current_user.tenant_id,
        advisor_id=current_user.id,
        vehicle_id=vehicle_id,
        audio_file_path=file_path,
    )

    # Update status to processing
    await job_card_service.update_status(job_card.id, JobCardStatus.PROCESSING)

    # Dispatch Celery task for AI processing
    from app.services.tasks import process_audio_task
    process_audio_task.delay(
        str(job_card.id),
        file_path,
        audio.content_type,
    )

    # Return the created job card
    return await job_card_service.get(job_card.id, current_user.tenant_id)


@router.post("/text", response_model=JobCardResponse, status_code=201)
async def create_job_card_from_text(
    vehicle_id: UUID,
    text_input: str = Body(..., min_length=10, embed=True),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Create a new job card from text input instead of audio.

    1. Creates job card with input_type='text'
    2. Dispatches Celery task for AI processing (problem extraction + diagnosis)
    3. Returns job card with status=PROCESSING
    """
    # Validate text input
    if len(text_input.strip()) < 10:
        raise HTTPException(400, "Text input must be at least 10 characters")

    # Create job card
    job_card_service = JobCardService(db)
    job_card = await job_card_service.create_from_text(
        tenant_id=current_user.tenant_id,
        advisor_id=current_user.id,
        vehicle_id=vehicle_id,
        text_input=text_input,
    )

    # Dispatch Celery task for AI processing
    from app.services.tasks import process_text_task
    process_text_task.delay(
        str(job_card.id),
        text_input,
    )

    # Return the created job card
    return await job_card_service.get(job_card.id, current_user.tenant_id)


@router.post("/customer", response_model=JobCardResponse, status_code=201)
async def create_customer_job_card(
    audio: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Create a job card from customer - auto-assigns vehicle.

    This endpoint is for customers who want to report issues directly
    without selecting a vehicle. The system will:
    1. Find or create a default vehicle for the customer
    2. Upload audio to MinIO storage
    3. Create job card with created_by_type='customer'
    4. Dispatch AI processing
    """
    # Validate content type
    if audio.content_type not in ALLOWED_AUDIO_TYPES:
        raise HTTPException(
            400,
            f"Invalid audio format. Allowed: wav, mp3, m4a, webm, ogg"
        )

    # Read and validate file size
    contents = await audio.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(400, "Audio file too large. Max 50MB.")

    # Upload to MinIO
    audio_service = AudioService()
    file_path = await audio_service.upload(
        file_content=contents,
        filename=audio.filename or "recording.m4a",
        tenant_id=current_user.tenant_id,
        content_type=audio.content_type,
    )

    # Create job card with auto-assigned vehicle
    job_card_service = JobCardService(db)
    job_card = await job_card_service.create_from_customer_audio(
        tenant_id=current_user.tenant_id,
        customer_id=current_user.id,
        customer_phone=current_user.phone,
        customer_name=current_user.name,
        audio_file_path=file_path,
    )

    # Update status to processing
    await job_card_service.update_status(job_card.id, JobCardStatus.PROCESSING)

    # Dispatch Celery task for AI processing
    from app.services.tasks import process_audio_task
    process_audio_task.delay(
        str(job_card.id),
        file_path,
        audio.content_type,
    )

    # Return the created job card
    return await job_card_service.get(job_card.id, current_user.tenant_id)


@router.post("/customer/multimodal", response_model=JobCardResponse, status_code=201)
async def create_customer_job_card_multimodal(
    audio: UploadFile = File(...),
    images: Optional[List[UploadFile]] = File(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Create a job card from customer with audio + optional images.

    This endpoint is for customers who want to report issues directly
    with optional image attachments. The system will:
    1. Find or create a default vehicle for the customer
    2. Upload audio and images to MinIO storage
    3. Create job card with created_by_type='customer'
    4. Dispatch AI processing with VLM for images
    """
    # Handle None images
    if images is None:
        images = []

    # Filter out empty/invalid image entries
    valid_images = [
        img for img in images
        if img and img.filename and img.size and img.size > 0
    ]

    # Validate audio content type
    if audio.content_type not in ALLOWED_AUDIO_TYPES:
        raise HTTPException(
            400,
            f"Invalid audio format. Allowed: wav, mp3, m4a, webm, ogg"
        )

    # Read and validate audio file size
    audio_contents = await audio.read()
    if len(audio_contents) > MAX_FILE_SIZE:
        raise HTTPException(400, "Audio file too large. Max 50MB.")

    # Validate images
    if len(valid_images) > MAX_IMAGES:
        raise HTTPException(400, f"Maximum {MAX_IMAGES} images allowed")

    # Upload audio to MinIO
    audio_service = AudioService()
    audio_file_path = await audio_service.upload(
        file_content=audio_contents,
        filename=audio.filename or "recording.m4a",
        tenant_id=current_user.tenant_id,
        content_type=audio.content_type,
    )

    # Process images if provided
    media_file_paths = None
    if valid_images:
        media_service = get_media_service()
        upload_results = []

        for i, image in enumerate(valid_images):
            if image.content_type not in ALLOWED_IMAGE_TYPES:
                raise HTTPException(
                    400,
                    f"Invalid image format for '{image.filename}'. Allowed: JPEG, PNG, WebP, HEIC"
                )

            image_contents = await image.read()
            if len(image_contents) > MAX_IMAGE_SIZE:
                raise HTTPException(
                    400,
                    f"Image '{image.filename}' too large. Max 10MB per image."
                )

            result = await media_service.upload_media(
                file_content=image_contents,
                filename=image.filename or f"image_{i}.jpg",
                tenant_id=current_user.tenant_id,
                content_type=image.content_type,
                order=i,
            )
            upload_results.append(result)

        media_file_paths = media_service.to_json_metadata(upload_results)

    # Create job card with auto-assigned vehicle
    job_card_service = JobCardService(db)

    # Determine input type
    input_type = InputType.MULTIMODAL if media_file_paths else InputType.AUDIO

    job_card = await job_card_service.create_from_customer_audio(
        tenant_id=current_user.tenant_id,
        customer_id=current_user.id,
        customer_phone=current_user.phone,
        customer_name=current_user.name,
        audio_file_path=audio_file_path,
        media_file_paths=media_file_paths,
        input_type=input_type,
    )

    # Update status to processing
    await job_card_service.update_status(job_card.id, JobCardStatus.PROCESSING)

    # Dispatch Celery task for AI processing
    from app.services.tasks import process_multimodal_task
    process_multimodal_task.delay(
        str(job_card.id),
        audio_file_path,
        audio.content_type,
        None,  # No text input for customer
        media_file_paths,
    )

    # Return the created job card
    return await job_card_service.get(job_card.id, current_user.tenant_id)


# =============================================================================
# Multimodal Endpoint (Audio/Text + Optional Images)
# =============================================================================

# Allowed image content types
ALLOWED_IMAGE_TYPES = [
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/heic",
    "image/heif",
]
MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10MB per image
MAX_IMAGES = 5


@router.post("/multimodal", response_model=JobCardResponse, status_code=201)
async def create_job_card_multimodal(
    vehicle_id: UUID = Form(...),
    audio: Optional[UploadFile] = File(None),
    images: Optional[List[UploadFile]] = File(None),
    text_input: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Create a job card with multimodal input (ChatGPT-like experience).

    Accepts any combination of:
    - Audio recording (primary input)
    - Text description (primary input)
    - Images (optional, up to 5) - for visual evidence

    At least one primary input (audio OR text) is required.
    Images are optional and will be analyzed by VLM for additional context.
    """
    # Handle None images
    if images is None:
        images = []

    # Validate that we have at least one primary input
    has_audio = audio is not None
    has_text = text_input and len(text_input.strip()) >= 10

    if not has_audio and not has_text:
        raise HTTPException(
            400,
            "At least one primary input required: audio file or text (min 10 characters)"
        )

    # Validate images
    if len(images) > MAX_IMAGES:
        raise HTTPException(400, f"Maximum {MAX_IMAGES} images allowed")

    # Process audio if provided
    audio_file_path = None
    audio_content_type = None
    if has_audio:
        if audio.content_type not in ALLOWED_AUDIO_TYPES:
            raise HTTPException(
                400,
                f"Invalid audio format. Allowed: wav, mp3, m4a, webm, ogg"
            )

        audio_contents = await audio.read()
        if len(audio_contents) > MAX_FILE_SIZE:
            raise HTTPException(400, "Audio file too large. Max 50MB.")

        audio_service = AudioService()
        audio_file_path = await audio_service.upload(
            file_content=audio_contents,
            filename=audio.filename or "recording.m4a",
            tenant_id=current_user.tenant_id,
            content_type=audio.content_type,
        )
        audio_content_type = audio.content_type

    # Process images if provided
    media_file_paths = None
    # Filter out empty/invalid image entries (FastAPI sometimes includes empty entries)
    valid_images = [
        img for img in images
        if img and img.filename and img.size and img.size > 0
    ]

    if valid_images:
        media_service = get_media_service()
        upload_results = []

        for i, image in enumerate(valid_images):
            if image.content_type not in ALLOWED_IMAGE_TYPES:
                raise HTTPException(
                    400,
                    f"Invalid image format for '{image.filename}'. Allowed: JPEG, PNG, WebP, HEIC"
                )

            image_contents = await image.read()
            if len(image_contents) > MAX_IMAGE_SIZE:
                raise HTTPException(
                    400,
                    f"Image '{image.filename}' too large. Max 10MB per image."
                )

            result = await media_service.upload_media(
                file_content=image_contents,
                filename=image.filename or f"image_{i}.jpg",
                tenant_id=current_user.tenant_id,
                content_type=image.content_type,
                order=i,
            )
            upload_results.append(result)

        # Convert to JSON format for storage
        media_file_paths = media_service.to_json_metadata(upload_results)

    # Create job card
    job_card_service = JobCardService(db)

    # Determine input type
    has_media = media_file_paths is not None and len(media_file_paths) > 0
    if has_audio and has_media:
        input_type = InputType.MULTIMODAL
    elif has_audio:
        input_type = InputType.AUDIO
    elif has_media:
        input_type = InputType.MULTIMODAL
    else:
        input_type = InputType.TEXT

    job_card = await job_card_service.create_multimodal(
        tenant_id=current_user.tenant_id,
        advisor_id=current_user.id,
        vehicle_id=vehicle_id,
        audio_file_path=audio_file_path,
        text_input=text_input if has_text else None,
        media_file_paths=media_file_paths,
        input_type=input_type,
    )

    # Update status to processing
    await job_card_service.update_status(job_card.id, JobCardStatus.PROCESSING)

    # Dispatch Celery task for AI processing
    from app.services.tasks import process_multimodal_task
    process_multimodal_task.delay(
        str(job_card.id),
        audio_file_path,
        audio_content_type,
        text_input if has_text else None,
        media_file_paths,
    )

    # Return the created job card
    return await job_card_service.get(job_card.id, current_user.tenant_id)


@router.post("/{job_card_id}/images", response_model=JobCardResponse)
async def add_images_to_job_card(
    job_card_id: UUID,
    images: List[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Add images to an existing job card (for enrichment).

    This allows adding visual evidence after the job card is created.
    The images will be analyzed by VLM and the diagnosis will be updated.
    """
    job_card_service = JobCardService(db)
    job_card = await job_card_service.get(job_card_id, current_user.tenant_id)

    if not job_card:
        raise HTTPException(404, "Job card not found")

    # Check current image count
    existing_count = len(job_card.media_file_paths or [])
    if existing_count + len(images) > MAX_IMAGES:
        raise HTTPException(
            400,
            f"Maximum {MAX_IMAGES} images allowed. Current: {existing_count}"
        )

    # Upload new images
    media_service = get_media_service()
    upload_results = []

    for i, image in enumerate(images):
        if image.content_type not in ALLOWED_IMAGE_TYPES:
            raise HTTPException(
                400,
                f"Invalid image format for '{image.filename}'. Allowed: JPEG, PNG, WebP, HEIC"
            )

        image_contents = await image.read()
        if len(image_contents) > MAX_IMAGE_SIZE:
            raise HTTPException(
                400,
                f"Image '{image.filename}' too large. Max 10MB per image."
            )

        result = await media_service.upload_media(
            file_content=image_contents,
            filename=image.filename or f"image_{i}.jpg",
            tenant_id=current_user.tenant_id,
            content_type=image.content_type,
            order=existing_count + i,
        )
        upload_results.append(result)

    # Merge with existing media paths
    new_media_paths = media_service.to_json_metadata(upload_results)
    all_media_paths = (job_card.media_file_paths or []) + new_media_paths

    # Update job card
    await job_card_service.update_media_paths(job_card_id, all_media_paths)

    # Optionally trigger VLM analysis for new images
    from app.services.tasks import analyze_images_task
    analyze_images_task.delay(str(job_card_id), new_media_paths)

    return await job_card_service.get(job_card_id, current_user.tenant_id)


@router.post("/{job_card_id}/enrich", response_model=JobCardResponse)
async def trigger_ai_enrichment(
    job_card_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Manually trigger AI enrichment for a job card.

    Useful for:
    - Re-running diagnosis after manual edits
    - Running diagnosis on manually entered issues
    - Getting AI suggestions for existing issues
    """
    service = JobCardService(db)
    job_card = await service.get(job_card_id, current_user.tenant_id)

    if not job_card:
        raise HTTPException(404, "Job card not found")

    if not job_card.issues:
        raise HTTPException(400, "Job card has no issues to diagnose")

    # Dispatch Celery task for AI enrichment
    from app.services.tasks import enrich_job_card_task
    enrich_job_card_task.delay(str(job_card.id))

    return job_card


@router.get("/{job_card_id}/estimates")
async def get_cost_estimates(
    job_card_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get detailed cost estimates for a job card.

    Returns:
    - Parts list with prices per issue
    - Labor hours and costs
    - Total estimate
    """
    service = JobCardService(db)
    job_card = await service.get(job_card_id, current_user.tenant_id)

    if not job_card:
        raise HTTPException(404, "Job card not found")

    # Build estimates response
    issues_estimates = []
    total_parts_cost = 0
    total_labor_hours = 0

    for issue in job_card.issues:
        parts = []
        issue_parts_total = 0

        for part in issue.parts_estimates:
            parts.append({
                "id": str(part.id),
                "part_name": part.part_name,
                "part_number": part.part_number,
                "quantity": part.quantity,
                "unit_price": float(part.unit_price),
                "total_price": float(part.total_price),
                "is_ai_suggested": part.is_ai_suggested,
                "is_approved": part.is_approved,
                "notes": part.notes,
            })
            issue_parts_total += float(part.total_price)

        labor_hours = float(issue.estimated_labor_hours or 0)
        total_labor_hours += labor_hours

        issues_estimates.append({
            "issue_id": str(issue.id),
            "issue_text": issue.normalized_text or issue.raw_text,
            "severity": issue.severity.value if issue.severity else None,
            "estimated_labor_hours": labor_hours,
            "parts": parts,
            "parts_total": issue_parts_total,
        })
        total_parts_cost += issue_parts_total

    from app.config import get_settings
    settings = get_settings()
    labor_rate = settings.DEFAULT_LABOR_RATE_INR
    total_labor_cost = total_labor_hours * labor_rate

    return {
        "job_card_id": str(job_card_id),
        "priority_level": job_card.priority_level.value if job_card.priority_level else None,
        "ai_summary": job_card.ai_summary,
        "issues": issues_estimates,
        "summary": {
            "total_parts_cost": total_parts_cost,
            "total_labor_hours": total_labor_hours,
            "labor_rate_per_hour": labor_rate,
            "total_labor_cost": total_labor_cost,
            "grand_total": total_parts_cost + total_labor_cost,
        },
    }


@router.get("/", response_model=JobCardListResponse)
async def list_job_cards(
    status: Optional[str] = Query(None, description="Filter by status"),
    vehicle_id: Optional[UUID] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List job cards for the current tenant with filtering and pagination."""
    service = JobCardService(db)
    return await service.list(
        tenant_id=current_user.tenant_id,
        status=status,
        vehicle_id=vehicle_id,
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=page_size,
    )


@router.get("/pending-count")
async def get_pending_count(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get count of job cards pending review."""
    service = JobCardService(db)
    pending = await service.get_pending_review_count(current_user.tenant_id)
    today = await service.get_today_count(current_user.tenant_id)
    return {
        "pending_review": pending,
        "today_total": today,
    }


@router.get("/{job_card_id}", response_model=JobCardResponse)
async def get_job_card(
    job_card_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a single job card by ID."""
    service = JobCardService(db)
    job_card = await service.get(job_card_id, current_user.tenant_id)
    if not job_card:
        raise HTTPException(404, "Job card not found")
    return job_card


@router.patch("/{job_card_id}/issues")
async def update_job_card_issues(
    job_card_id: UUID,
    issues: List[dict],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Update job card issues (during review phase).
    - Can edit issue text
    - Can change category mapping
    - Marks issues as manually_edited=True
    """
    service = JobCardService(db)
    job_card = await service.get(job_card_id, current_user.tenant_id)

    if not job_card:
        raise HTTPException(404, "Job card not found")

    if job_card.status not in (JobCardStatus.REVIEW, JobCardStatus.REOPENED):
        raise HTTPException(400, "Can only edit job cards in review or reopened status")

    updated = await service.update_issues(
        job_card_id=job_card_id,
        tenant_id=current_user.tenant_id,
        issues_updates=issues,
        edited_by_id=current_user.id,
    )
    return updated


@router.post("/{job_card_id}/issues", response_model=JobCardIssueResponse, status_code=201)
async def add_manual_issue(
    job_card_id: UUID,
    issue: JobCardIssueCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """Add an issue manually to a job card."""
    service = JobCardService(db)

    try:
        new_issue = await service.add_manual_issue(
            job_card_id=job_card_id,
            tenant_id=current_user.tenant_id,
            issue_data=issue.model_dump(),
            created_by_id=current_user.id,
        )
        if not new_issue:
            raise HTTPException(404, "Job card not found")
        return new_issue
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.delete("/{job_card_id}/issues/{issue_id}")
async def delete_issue(
    job_card_id: UUID,
    issue_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """Delete an issue from a job card."""
    service = JobCardService(db)

    try:
        deleted = await service.delete_issue(
            job_card_id=job_card_id,
            issue_id=issue_id,
            tenant_id=current_user.tenant_id,
        )
        if not deleted:
            raise HTTPException(404, "Job card or issue not found")
        return {"message": "Issue deleted"}
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/{job_card_id}/approve", response_model=JobCardResponse)
async def approve_job_card(
    job_card_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Approve and finalize a job card.
    - Changes status to APPROVED
    - Records approval timestamp and approver
    - Job card becomes immutable after approval
    """
    service = JobCardService(db)

    try:
        return await service.approve(
            job_card_id=job_card_id,
            tenant_id=current_user.tenant_id,
            approved_by_id=current_user.id,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/{job_card_id}/reject", response_model=JobCardResponse)
async def reject_job_card(
    job_card_id: UUID,
    data: RejectRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """Reject a job card with a reason."""
    service = JobCardService(db)

    try:
        return await service.reject(
            job_card_id=job_card_id,
            tenant_id=current_user.tenant_id,
            rejected_by_id=current_user.id,
            reason=data.reason,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/{job_card_id}/reopen", response_model=JobCardResponse)
async def reopen_job_card(
    job_card_id: UUID,
    data: ReopenRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin),  # Only admin can reopen
):
    """
    Reopen an approved job card for editing.

    Workflow:
    1. Only APPROVED job cards can be reopened
    2. Current state is saved to history (audit trail)
    3. Status changes to REOPENED
    4. Version number increments
    5. Can be edited and re-approved
    """
    service = JobCardService(db)

    try:
        return await service.reopen(
            job_card_id=job_card_id,
            tenant_id=current_user.tenant_id,
            reopened_by_id=current_user.id,
            reason=data.reason,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/{job_card_id}/audio")
async def get_audio_url(
    job_card_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get a presigned URL for the audio file.
    URL is valid for 1 hour.
    """
    service = JobCardService(db)
    job_card = await service.get(job_card_id, current_user.tenant_id)

    if not job_card:
        raise HTTPException(404, "Job card not found")

    audio_service = AudioService()
    presigned_url = await audio_service.get_presigned_url(
        job_card.audio_file_path,
        expires=3600,
    )

    return {"audio_url": presigned_url}


@router.get("/{job_card_id}/status", response_model=ProcessingStatusResponse)
async def get_processing_status(
    job_card_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get real-time processing status.
    Used for polling during AI pipeline execution.
    """
    service = JobCardService(db)
    job_card = await service.get(job_card_id, current_user.tenant_id)

    if not job_card:
        raise HTTPException(404, "Job card not found")

    return ProcessingStatusResponse(
        status=job_card.status.value,
        processing_started_at=job_card.processing_started_at,
        processing_completed_at=job_card.processing_completed_at,
        error=job_card.processing_error,
    )


@router.get("/{job_card_id}/history", response_model=List[JobCardHistoryResponse])
async def get_job_card_history(
    job_card_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get version history for a job card."""
    service = JobCardService(db)
    history = await service.get_history(job_card_id, current_user.tenant_id)
    return history


@router.get("/{job_card_id}/checklist")
async def get_job_card_checklist(
    job_card_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get the dealership-format checklist for a job card.

    Returns structured checklist with:
    - 8 subcategories (Brakes, Suspension, etc.)
    - Checked items matched from customer complaints
    - Free/Paid service determination
    - Specify fields for custom entries
    """
    # Verify job card belongs to tenant
    job_card_service = JobCardService(db)
    job_card = await job_card_service.get(job_card_id, current_user.tenant_id)

    if not job_card:
        raise HTTPException(404, "Job card not found")

    # Get checklist using the service
    checklist_service = ChecklistService(db)
    checklist_result = await checklist_service.get_checklist(job_card_id)

    # Convert dataclass to dict for JSON response
    return {
        "job_card_id": str(checklist_result.job_card_id),
        "overall_service_type": checklist_result.overall_service_type,
        "is_free_service": checklist_result.is_free_service,
        "free_service_reason": checklist_result.free_service_reason,
        "service_number": checklist_result.service_number,
        "sections": [
            {
                "code": s.code,
                "name": s.name,
                "name_hi": s.name_hi,
                "default_service_type": s.default_service_type,
                "display_order": s.display_order,
                "items": [
                    {
                        "code": item.code,
                        "name": item.name,
                        "name_hi": item.name_hi,
                        "is_checked": item.is_checked,
                        "matched_by": item.matched_by,
                        "match_confidence": item.match_confidence,
                        "matched_text": item.matched_text,
                        "specify_text": item.specify_text,
                        "requires_specify": item.requires_specify,
                        "status": item.status,
                        "checklist_item_id": str(item.checklist_item_id) if item.checklist_item_id else None,
                        "entry_id": str(item.entry_id) if item.entry_id else None,
                    }
                    for item in s.items
                ],
                "checked_count": s.checked_count,
                "total_count": s.total_count,
                "subcategory_id": str(s.subcategory_id) if s.subcategory_id else None,
            }
            for s in checklist_result.sections
        ],
        "total_checked": checklist_result.total_checked,
        "total_items": checklist_result.total_items,
        "free_service_count": checklist_result.free_service_count,
        "paid_service_count": checklist_result.paid_service_count,
        "has_specify_entries": checklist_result.has_specify_entries,
        "checklist_completed": checklist_result.checklist_completed,
        "checklist_completed_at": checklist_result.checklist_completed_at.isoformat() if checklist_result.checklist_completed_at else None,
    }


@router.post("/{job_card_id}/checklist/entries", status_code=201)
async def add_checklist_entry(
    job_card_id: UUID,
    entry_data: ChecklistEntryCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Add a manual checklist entry (specify entry).

    Use this to add custom items that weren't auto-detected from
    the customer complaint transcript.
    """
    # Verify job card belongs to tenant
    job_card_service = JobCardService(db)
    job_card = await job_card_service.get(job_card_id, current_user.tenant_id)

    if not job_card:
        raise HTTPException(404, "Job card not found")

    if job_card.status not in (JobCardStatus.REVIEW, JobCardStatus.REOPENED):
        raise HTTPException(400, "Can only edit checklist in review or reopened status")

    checklist_service = ChecklistService(db)
    entry = await checklist_service.add_specify_entry(
        job_card_id=job_card_id,
        subcategory_code=entry_data.subcategory_code,
        specify_text=entry_data.specify_text or "",
        checklist_item_id=entry_data.checklist_item_id,
    )

    return {
        "id": str(entry.id),
        "job_card_id": str(entry.job_card_id),
        "subcategory_id": str(entry.subcategory_id) if entry.subcategory_id else None,
        "is_checked": entry.is_checked,
        "specify_text": entry.specify_text,
        "status": entry.status,
        "created_at": entry.created_at.isoformat(),
    }


@router.patch("/{job_card_id}/checklist/entries/{entry_id}")
async def update_checklist_entry(
    job_card_id: UUID,
    entry_id: UUID,
    update_data: ChecklistEntryUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Update a checklist entry.

    Can update:
    - is_checked: Toggle checked state
    - specify_text: Update specify text
    - status: pending, completed, skipped, na
    - technician_notes: Add technician notes
    - service_type_override: Override the service type
    """
    # Verify job card belongs to tenant
    job_card_service = JobCardService(db)
    job_card = await job_card_service.get(job_card_id, current_user.tenant_id)

    if not job_card:
        raise HTTPException(404, "Job card not found")

    if job_card.status not in (JobCardStatus.REVIEW, JobCardStatus.REOPENED):
        raise HTTPException(400, "Can only edit checklist in review or reopened status")

    checklist_service = ChecklistService(db)
    entry = await checklist_service.update_entry(
        entry_id=entry_id,
        is_checked=update_data.is_checked,
        specify_text=update_data.specify_text,
        status=update_data.status,
        technician_notes=update_data.technician_notes,
        service_type_override=update_data.service_type_override,
    )

    if not entry:
        raise HTTPException(404, "Checklist entry not found")

    return {
        "id": str(entry.id),
        "is_checked": entry.is_checked,
        "specify_text": entry.specify_text,
        "status": entry.status,
        "technician_notes": entry.technician_notes,
        "service_type_override": entry.service_type_override.value if entry.service_type_override else None,
    }


@router.delete("/{job_card_id}/checklist/entries/{entry_id}")
async def delete_checklist_entry(
    job_card_id: UUID,
    entry_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """Delete a checklist entry."""
    # Verify job card belongs to tenant
    job_card_service = JobCardService(db)
    job_card = await job_card_service.get(job_card_id, current_user.tenant_id)

    if not job_card:
        raise HTTPException(404, "Job card not found")

    if job_card.status not in (JobCardStatus.REVIEW, JobCardStatus.REOPENED):
        raise HTTPException(400, "Can only edit checklist in review or reopened status")

    checklist_service = ChecklistService(db)
    deleted = await checklist_service.delete_entry(entry_id)

    if not deleted:
        raise HTTPException(404, "Checklist entry not found")

    return {"message": "Checklist entry deleted"}


@router.post("/{job_card_id}/checklist/complete")
async def complete_checklist(
    job_card_id: UUID,
    data: ChecklistCompleteRequest = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Mark the checklist as completed.

    This timestamps the completion and updates all checked entries
    to 'completed' status.
    """
    # Verify job card belongs to tenant
    job_card_service = JobCardService(db)
    job_card = await job_card_service.get(job_card_id, current_user.tenant_id)

    if not job_card:
        raise HTTPException(404, "Job card not found")

    if job_card.status not in (JobCardStatus.REVIEW, JobCardStatus.REOPENED):
        raise HTTPException(400, "Can only complete checklist in review or reopened status")

    checklist_service = ChecklistService(db)
    updated_job_card = await checklist_service.complete_checklist(
        job_card_id=job_card_id,
        completed_by_id=current_user.id,
    )

    return {
        "message": "Checklist completed",
        "checklist_completed": updated_job_card.checklist_completed,
        "checklist_completed_at": updated_job_card.checklist_completed_at.isoformat() if updated_job_card.checklist_completed_at else None,
    }


@router.get("/{job_card_id}/service-eligibility")
async def get_service_eligibility(
    job_card_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Check service eligibility for the job card.

    Returns:
    - service_type: free_service or paid_service
    - is_free_service: boolean
    - free_service_reason: first_service, second_service, etc.
    - service_number: which service this is
    - services_remaining_free: how many free services remain
    """
    # Verify job card belongs to tenant
    job_card_service = JobCardService(db)
    job_card = await job_card_service.get(job_card_id, current_user.tenant_id)

    if not job_card:
        raise HTTPException(404, "Job card not found")

    eligibility_service = ServiceEligibilityService(db)
    eligibility = await eligibility_service.get_eligibility_for_job_card(job_card_id)

    return {
        "service_type": eligibility.service_type.value,
        "is_free_service": eligibility.is_free_service,
        "free_service_reason": eligibility.free_service_reason.value if eligibility.free_service_reason else None,
        "service_number": eligibility.service_number,
        "services_remaining_free": eligibility.services_remaining_free,
        "warranty_status": eligibility.warranty_status,
    }


@router.get("/{job_card_id}/print")
async def get_printable_job_card(
    job_card_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get printable HTML version of the job card.

    Returns an HTML page optimized for printing with:
    - Service center header
    - Customer and vehicle details
    - All issues with diagnosis
    - Parts and labor estimates
    - Signature blocks
    """
    from fastapi.responses import HTMLResponse
    from app.services.job_card_template_service import JobCardTemplateService

    template_service = JobCardTemplateService(db)

    try:
        html = await template_service.generate_html(
            job_card_id=job_card_id,
            tenant_id=current_user.tenant_id,
        )
        return HTMLResponse(content=html)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.get("/{job_card_id}/pdf")
async def get_pdf_job_card(
    job_card_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Download PDF version of the job card.

    Returns a PDF document with the complete job card format.
    Requires weasyprint to be installed on the server.
    """
    from fastapi.responses import Response
    from app.services.job_card_template_service import JobCardTemplateService

    template_service = JobCardTemplateService(db)

    try:
        pdf_bytes = await template_service.generate_pdf(
            job_card_id=job_card_id,
            tenant_id=current_user.tenant_id,
        )

        # Generate filename
        filename = f"job-card-{job_card_id}.pdf"

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename={filename}"
            }
        )
    except ValueError as e:
        raise HTTPException(404, str(e))
    except RuntimeError as e:
        raise HTTPException(500, str(e))
