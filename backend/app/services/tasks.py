"""
Celery tasks for async processing.

Handles:
1. Audio preprocessing (format conversion, noise reduction, VAD)
2. Speech-to-Text using local Whisper or OpenAI Whisper API
3. Hinglish to English translation using RunPod LLM (optional)
4. Problem extraction and normalization using Qwen/Claude LLM
5. AI diagnosis and enrichment
6. Updating job card with results
"""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

import structlog
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, joinedload

from app.services.celery_app import celery_app
from app.config import get_settings
from app.services.audio_service import AudioService
from app.models.job_card import JobCard, JobCardStatus, JobCardIssue
from app.models.vehicle import Vehicle
from app.models.dealership_template import (
    JobCardChecklist,
    ServiceSubcategory,
    SubcategoryChecklistItem,
    VehicleServiceHistory,
    ServiceType,
    SubcategoryCode,
    FreeServiceEligibility,
)
from app.services.dealership_matching_service import DealershipMatchingService

settings = get_settings()
logger = structlog.get_logger()

# Sync database session for Celery (can't use async easily in Celery)
sync_engine = create_engine(
    settings.DATABASE_URL.replace("+asyncpg", "").replace("postgresql://", "postgresql+psycopg2://")
    if "+asyncpg" in settings.DATABASE_URL
    else settings.DATABASE_URL
)
SyncSession = sessionmaker(bind=sync_engine)

# Business rules for free service eligibility
FREE_SERVICE_COUNT = 3
EXCLUDED_FROM_FREE_SERVICE = {SubcategoryCode.OTHER_REPAIRS}


def _create_checklist_entries(db, job_card_id: UUID, match_results: list) -> list:
    """Create JobCardChecklist entries from match results (sync version)."""
    from sqlalchemy import delete

    # Delete existing entries for this job card
    db.execute(delete(JobCardChecklist).where(JobCardChecklist.job_card_id == job_card_id))

    # Get subcategory and item ID maps
    subcategories = db.query(ServiceSubcategory).all()
    subcategory_map = {s.code.value: s.id for s in subcategories}

    items = db.query(SubcategoryChecklistItem).all()
    item_map = {i.item_code: i.id for i in items}

    entries = []
    for match in match_results:
        # Resolve subcategory_id
        subcategory_id = None
        if hasattr(match, 'subcategory_code'):
            code = match.subcategory_code
            if isinstance(code, str):
                subcategory_id = subcategory_map.get(code)
            else:
                subcategory_id = subcategory_map.get(code.value)

        # Resolve checklist_item_id
        checklist_item_id = None
        if hasattr(match, 'item_code') and match.item_code:
            checklist_item_id = item_map.get(match.item_code)

        entry = JobCardChecklist(
            job_card_id=job_card_id,
            subcategory_id=subcategory_id,
            checklist_item_id=checklist_item_id,
            is_checked=True,
            matched_by=getattr(match, 'match_method', 'unknown'),
            match_confidence=getattr(match, 'match_confidence', 0.0),
            matched_text=getattr(match, 'matched_text', None),
            matched_pattern=getattr(match, 'matched_pattern', None),
            specify_text=getattr(match, 'specify_text', None),
            is_specify_entry=getattr(match, 'requires_specify', False),
            status="pending",
        )
        db.add(entry)
        entries.append(entry)

    db.flush()
    return entries


def _check_service_eligibility(db, vehicle_id: UUID, subcategory_codes: list = None) -> dict:
    """Check service eligibility for a vehicle (sync version)."""
    from sqlalchemy import func

    # Get service count
    service_count = db.query(func.count(VehicleServiceHistory.id)).filter(
        VehicleServiceHistory.vehicle_id == vehicle_id
    ).scalar() or 0

    next_service_number = service_count + 1
    services_remaining_free = max(0, FREE_SERVICE_COUNT - service_count)

    # Default values
    is_free_service = False
    free_service_reason = FreeServiceEligibility.NOT_ELIGIBLE
    service_type = ServiceType.PAID_SERVICE

    # Check for excluded subcategories
    has_excluded = False
    if subcategory_codes:
        for code_str in subcategory_codes:
            try:
                code = SubcategoryCode(code_str) if isinstance(code_str, str) else code_str
                if code in EXCLUDED_FROM_FREE_SERVICE:
                    has_excluded = True
                    break
            except (ValueError, KeyError):
                pass

    # Apply eligibility rules
    if service_count < FREE_SERVICE_COUNT and not has_excluded:
        is_free_service = True
        service_type = ServiceType.FREE_SERVICE

        if service_count == 0:
            free_service_reason = FreeServiceEligibility.FIRST_SERVICE
        elif service_count == 1:
            free_service_reason = FreeServiceEligibility.SECOND_SERVICE
        elif service_count == 2:
            free_service_reason = FreeServiceEligibility.THIRD_SERVICE

    return {
        "service_type": service_type,
        "is_free_service": is_free_service,
        "free_service_reason": free_service_reason,
        "service_number": next_service_number,
        "services_remaining_free": services_remaining_free,
    }


def _update_job_card_with_eligibility(job_card: JobCard, eligibility: dict):
    """Update job card with service eligibility info."""
    job_card.service_number = eligibility["service_number"]
    job_card.is_free_service = eligibility["is_free_service"]
    job_card.overall_service_type = eligibility["service_type"]
    job_card.free_service_reason = eligibility["free_service_reason"]


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def process_audio_task(
    self,
    job_card_id: str,
    original_path: str,
    content_type: str,
):
    """
    Main Celery task for processing audio.

    Flow:
    1. Preprocess audio (format conversion, noise reduction, VAD)
    2. Transcribe using OpenAI Whisper (Hinglish output)
    3. Translate Hinglish to English using RunPod LLM
    4. Extract & normalize problems using Claude LLM
    5. Generate diagnosis (root cause, solution, parts, labor)
    6. Update job card with results

    Args:
        job_card_id: UUID of the job card
        original_path: MinIO path to the original audio
        content_type: MIME type of the audio file
    """
    logger.info(
        "Starting audio processing task",
        job_card_id=job_card_id,
        task_id=self.request.id,
    )

    db = SyncSession()
    job_card = None

    try:
        # Get job card with vehicle info
        job_card = (
            db.query(JobCard)
            .options(joinedload(JobCard.vehicle))
            .filter(JobCard.id == UUID(job_card_id))
            .first()
        )
        if not job_card:
            logger.error("Job card not found", job_card_id=job_card_id)
            return {"error": "Job card not found"}

        # Update processing started timestamp
        job_card.processing_started_at = datetime.utcnow()
        db.commit()

        # Initialize services (lazy imports to avoid torch dependency at startup)
        from app.services.audio_preprocessing import AudioPreprocessingService
        from app.services.stt_factory import get_stt_service, get_stt_provider_name
        from app.core.audio_config import AudioPreprocessingConfig

        audio_service = AudioService()
        preprocessing_service = AudioPreprocessingService(
            audio_service=audio_service,
            config=AudioPreprocessingConfig(),
        )
        stt_service = get_stt_service(audio_service=audio_service)
        logger.info("Using STT provider", provider=get_stt_provider_name())

        # ===== STEP 1: Preprocess audio =====
        logger.info("Step 1: Preprocessing audio", job_card_id=job_card_id)
        preprocess_result = preprocessing_service.preprocess(
            original_path=original_path,
            tenant_id=job_card.tenant_id,
            content_type=content_type,
        )

        # Update job card with preprocessing result
        job_card.processed_audio_path = preprocess_result.processed_audio_path
        job_card.audio_duration_seconds = preprocess_result.original_duration_seconds
        db.commit()

        logger.info(
            "Preprocessing complete",
            job_card_id=job_card_id,
            duration_seconds=preprocess_result.original_duration_seconds,
        )

        # ===== STEP 2: Transcribe using Whisper =====
        logger.info("Step 2: Transcribing with Whisper", job_card_id=job_card_id)
        stt_result = stt_service.transcribe_from_path(
            audio_path=preprocess_result.processed_audio_path,
            job_card_id=UUID(job_card_id),
        )

        # Save raw transcript (Hinglish as-is)
        raw_transcript = stt_result.get("transcript", "")
        job_card.transcript = raw_transcript
        db.commit()

        logger.info(
            "Transcription complete",
            job_card_id=job_card_id,
            transcript_length=len(raw_transcript),
            detected_language=stt_result.get("language"),
        )

        if not raw_transcript.strip():
            logger.warning("Empty transcript, marking for manual entry", job_card_id=job_card_id)
            job_card.status = JobCardStatus.REVIEW
            job_card.manual_entry_required = True
            job_card.processing_completed_at = datetime.utcnow()
            db.commit()
            return {
                "status": "success",
                "job_card_id": job_card_id,
                "issues_count": 0,
                "message": "Empty transcript - manual entry required",
            }

        # ===== STEP 3: Translate Hinglish to English =====
        english_text = raw_transcript  # Default to original if translation disabled

        if settings.TRANSLATION_ENABLED:
            logger.info("Step 3: Translating Hinglish to English", job_card_id=job_card_id)

            from app.services.translation_service import TranslationService
            translation_service = TranslationService()

            try:
                english_text = translation_service.translate_hinglish_to_english(
                    hinglish_text=raw_transcript,
                    job_card_id=UUID(job_card_id),
                )
                logger.info(
                    "Translation complete",
                    job_card_id=job_card_id,
                    original_length=len(raw_transcript),
                    translated_length=len(english_text),
                )
            except Exception as e:
                logger.warning(
                    "Translation failed, using original transcript",
                    job_card_id=job_card_id,
                    error=str(e),
                )
                english_text = raw_transcript
        else:
            logger.info("Step 3: Translation disabled, using original transcript", job_card_id=job_card_id)

        # ===== STEP 4: Extract & Normalize with LLM =====
        logger.info("Step 4: Extracting problems with LLM", job_card_id=job_card_id)

        # Import here to avoid circular imports
        from app.services.llm_factory import get_llm_service, get_provider_name
        from app.models.category import IssueCategory, StandardIssue

        llm_service = get_llm_service()
        logger.info("Using LLM provider", provider=get_provider_name())

        # Get categories for prompt
        categories = db.query(IssueCategory).filter(IssueCategory.is_active == True).all()
        categories_data = []
        for cat in categories:
            issues = db.query(StandardIssue).filter(
                StandardIssue.category_id == cat.id,
                StandardIssue.is_active == True
            ).all()
            categories_data.append({
                "code": cat.name[:3].upper(),
                "name": cat.name,
                "issues": [
                    {
                        "code": issue.code,
                        "name": issue.name,
                        "keywords": issue.keywords or [],
                    }
                    for issue in issues
                ],
            })

        # Build vehicle info for context
        vehicle_info = {
            "registration": job_card.vehicle.registration_no,
            "make": job_card.vehicle.make,
            "model": job_card.vehicle.model,
            "year": job_card.vehicle.year,
            "fuel_type": getattr(job_card.vehicle, "fuel_type", None),
            "mileage_km": getattr(job_card.vehicle, "mileage_km", None),
        }

        # Extract problems using Claude (use translated English text)
        extracted_problems = llm_service.extract_problems(
            input_text=english_text,
            categories=categories_data,
            vehicle_info=vehicle_info,
            job_card_id=UUID(job_card_id),
        )

        logger.info(
            "Problem extraction complete",
            job_card_id=job_card_id,
            problems_count=len(extracted_problems),
        )

        # ===== STEP 4: Create issues from extracted problems =====
        for problem in extracted_problems:
            # Find standard issue if mapped (use category_code or standard_issue_id)
            standard_issue_id = None
            issue_code = getattr(problem, 'category_code', None) or getattr(problem, 'standard_issue_id', None)
            if issue_code:
                std_issue = db.query(StandardIssue).filter(
                    StandardIssue.code == issue_code
                ).first()
                if std_issue:
                    standard_issue_id = std_issue.id

            issue = JobCardIssue(
                job_card_id=job_card.id,
                raw_text=problem.raw_text,
                normalized_text=problem.normalized_text,
                start_time_seconds=getattr(problem, 'start_time', None),
                end_time_seconds=getattr(problem, 'end_time', None),
                standard_issue_id=standard_issue_id,
                category_name=problem.category_name,
                confidence_score=problem.confidence,
                is_other=problem.is_custom,
                is_ai_generated=problem.is_custom,
            )
            db.add(issue)

        db.commit()

        # ===== STEP 5: Run diagnosis if enabled =====
        if settings.DIAGNOSIS_AUTO_RUN and extracted_problems:
            logger.info("Step 5: Running AI diagnosis", job_card_id=job_card_id)

            # Refresh job card to get issues
            db.refresh(job_card)

            # Get diagnosis
            diagnosis = llm_service.generate_diagnosis(
                problems=extracted_problems,
                vehicle_info=vehicle_info,
                job_card_id=UUID(job_card_id),
            )

            # Update job card with diagnosis summary
            job_card.ai_summary = diagnosis.executive_summary
            job_card.priority_level = diagnosis.priority_level
            # Calculate total cost: parts + labor (using default rate of 500 INR/hour)
            labor_rate = Decimal("500")
            job_card.total_estimated_cost = diagnosis.total_estimated_parts_cost + (diagnosis.total_estimated_labor_hours * labor_rate)
            job_card.total_estimated_labor_hours = diagnosis.total_estimated_labor_hours

            # Update each issue with diagnosis details
            issues = db.query(JobCardIssue).filter(
                JobCardIssue.job_card_id == job_card.id
            ).all()

            def apply_diagnosis_to_issue(issue, diag):
                """Apply diagnosis data to an issue."""
                issue.root_cause = diag.root_cause
                issue.recommended_solution = diag.recommended_solution
                issue.severity = diag.severity
                issue.estimated_labor_hours = diag.estimated_labor_hours
                issue.diagnosis_confidence = diag.diagnosis_confidence

                # Add parts estimates
                from app.models.parts import IssuePartsEstimate
                for part in diag.suggested_parts:
                    part_estimate = IssuePartsEstimate(
                        job_card_issue_id=issue.id,
                        part_name=part.part_name,
                        part_number=part.part_number,
                        quantity=part.quantity,
                        unit_price=part.estimated_unit_price,
                        total_price=part.estimated_unit_price * part.quantity,
                        is_ai_suggested=True,
                        is_approved=False,
                    )
                    db.add(part_estimate)

            # Match issues to diagnoses by text or by index
            used_diag_indices = set()
            for idx, issue in enumerate(issues):
                matched = False
                # Try text matching first
                for diag_idx, diag in enumerate(diagnosis.diagnoses):
                    if diag_idx in used_diag_indices:
                        continue
                    if _text_matches(issue.normalized_text or issue.raw_text, diag.problem_summary):
                        apply_diagnosis_to_issue(issue, diag)
                        used_diag_indices.add(diag_idx)
                        matched = True
                        break

                # Fallback: match by index if text matching failed
                if not matched and idx < len(diagnosis.diagnoses):
                    diag = diagnosis.diagnoses[idx]
                    if idx not in used_diag_indices:
                        logger.info("Using index-based diagnosis matching", issue_idx=idx)
                        apply_diagnosis_to_issue(issue, diag)
                        used_diag_indices.add(idx)

            db.commit()
            logger.info("Diagnosis complete", job_card_id=job_card_id)

        # ===== STEP 6: Match to dealership subcategories and create checklist =====
        if extracted_problems:
            logger.info("Step 6: Matching to dealership subcategories", job_card_id=job_card_id)

            matching_service = DealershipMatchingService()
            problem_dicts = [
                {
                    "description": p.normalized_text or p.raw_text,
                    "raw_text": p.raw_text,
                    "category_name": p.category_name,
                }
                for p in extracted_problems
            ]
            match_results = matching_service.match_problems(problem_dicts)

            if match_results:
                # Create checklist entries
                _create_checklist_entries(db, job_card.id, match_results)
                logger.info(
                    "Checklist entries created",
                    job_card_id=job_card_id,
                    entries_count=len(match_results),
                )

                # Check service eligibility
                subcategory_codes = [m.subcategory_code.value for m in match_results if m.subcategory_code]
                eligibility = _check_service_eligibility(db, job_card.vehicle_id, subcategory_codes)
                _update_job_card_with_eligibility(job_card, eligibility)
                db.commit()

                logger.info(
                    "Service eligibility determined",
                    job_card_id=job_card_id,
                    is_free_service=eligibility["is_free_service"],
                    service_number=eligibility["service_number"],
                )

        # ===== STEP 7: Finalize =====
        job_card.status = JobCardStatus.REVIEW
        job_card.processing_completed_at = datetime.utcnow()
        job_card.processing_error = None
        db.commit()

        logger.info(
            "Audio processing complete",
            job_card_id=job_card_id,
            issues_count=len(extracted_problems),
        )

        return {
            "status": "success",
            "job_card_id": job_card_id,
            "issues_count": len(extracted_problems),
            "transcript_length": len(raw_transcript),
        }

    except Exception as e:
        logger.error(
            "Audio processing failed",
            job_card_id=job_card_id,
            error=str(e),
        )

        # Update job card with error
        if job_card:
            job_card.status = JobCardStatus.REVIEW  # Still allow manual review
            job_card.processing_error = str(e)
            job_card.manual_entry_required = True
            job_card.processing_completed_at = datetime.utcnow()
            db.commit()

        # Retry for transient errors
        raise self.retry(exc=e)

    finally:
        db.close()


def _text_matches(text1: str, text2: str) -> bool:
    """Check if two texts match (fuzzy comparison)."""
    if not text1 or not text2:
        return False
    # Simple normalization and comparison
    t1 = text1.lower().strip()[:50]
    t2 = text2.lower().strip()[:50]
    return t1 in t2 or t2 in t1


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def process_text_task(
    self,
    job_card_id: str,
    text_input: str,
):
    """
    Celery task for processing text input.

    Flow:
    1. Extract & normalize problems using Claude LLM
    2. Generate full diagnosis
    3. Update job card with results

    Args:
        job_card_id: UUID of the job card
        text_input: Text description of the problem (can be Hinglish)
    """
    logger.info(
        "Starting text processing task",
        job_card_id=job_card_id,
        task_id=self.request.id,
    )

    db = SyncSession()
    job_card = None

    try:
        # Get job card with vehicle
        job_card = (
            db.query(JobCard)
            .options(joinedload(JobCard.vehicle))
            .filter(JobCard.id == UUID(job_card_id))
            .first()
        )
        if not job_card:
            logger.error("Job card not found", job_card_id=job_card_id)
            return {"error": "Job card not found"}

        # Update processing started timestamp
        job_card.processing_started_at = datetime.utcnow()
        db.commit()

        # Import services
        from app.services.llm_factory import get_llm_service, get_provider_name
        from app.models.category import IssueCategory, StandardIssue

        llm_service = get_llm_service()
        logger.info("Using LLM provider", provider=get_provider_name())

        # Get categories for prompt
        categories = db.query(IssueCategory).filter(IssueCategory.is_active == True).all()
        categories_data = []
        for cat in categories:
            issues = db.query(StandardIssue).filter(
                StandardIssue.category_id == cat.id,
                StandardIssue.is_active == True
            ).all()
            categories_data.append({
                "code": cat.name[:3].upper(),
                "name": cat.name,
                "issues": [
                    {
                        "code": issue.code,
                        "name": issue.name,
                        "keywords": issue.keywords or [],
                    }
                    for issue in issues
                ],
            })

        # Build vehicle info
        vehicle_info = {
            "registration": job_card.vehicle.registration_no,
            "make": job_card.vehicle.make,
            "model": job_card.vehicle.model,
            "year": job_card.vehicle.year,
            "fuel_type": getattr(job_card.vehicle, "fuel_type", None),
            "mileage_km": getattr(job_card.vehicle, "mileage_km", None),
        }

        # Extract problems
        extracted_problems = llm_service.extract_problems(
            input_text=text_input,
            categories=categories_data,
            vehicle_info=vehicle_info,
            job_card_id=UUID(job_card_id),
        )

        # Create issues
        for problem in extracted_problems:
            # Find standard issue if mapped (use category_code or standard_issue_id)
            standard_issue_id = None
            issue_code = getattr(problem, 'category_code', None) or getattr(problem, 'standard_issue_id', None)
            if issue_code:
                std_issue = db.query(StandardIssue).filter(
                    StandardIssue.code == issue_code
                ).first()
                if std_issue:
                    standard_issue_id = std_issue.id

            issue = JobCardIssue(
                job_card_id=job_card.id,
                raw_text=problem.raw_text,
                normalized_text=problem.normalized_text,
                standard_issue_id=standard_issue_id,
                category_name=problem.category_name,
                confidence_score=problem.confidence,
                is_other=problem.is_custom,
                is_ai_generated=problem.is_custom,
            )
            db.add(issue)

        db.commit()

        # Run diagnosis
        if settings.DIAGNOSIS_AUTO_RUN and extracted_problems:
            diagnosis = llm_service.generate_diagnosis(
                problems=extracted_problems,
                vehicle_info=vehicle_info,
                job_card_id=UUID(job_card_id),
            )

            job_card.ai_summary = diagnosis.executive_summary
            job_card.priority_level = diagnosis.priority_level
            # Calculate total cost: parts + labor
            labor_rate = Decimal("500")
            job_card.total_estimated_cost = diagnosis.total_estimated_parts_cost + (diagnosis.total_estimated_labor_hours * labor_rate)
            job_card.total_estimated_labor_hours = diagnosis.total_estimated_labor_hours

            # Update issues with diagnosis
            issues = db.query(JobCardIssue).filter(
                JobCardIssue.job_card_id == job_card.id
            ).all()

            def apply_diagnosis_to_issue(issue, diag):
                """Apply diagnosis data to an issue."""
                issue.root_cause = diag.root_cause
                issue.recommended_solution = diag.recommended_solution
                issue.severity = diag.severity
                issue.estimated_labor_hours = diag.estimated_labor_hours
                issue.diagnosis_confidence = diag.diagnosis_confidence

                from app.models.parts import IssuePartsEstimate
                for part in diag.suggested_parts:
                    part_estimate = IssuePartsEstimate(
                        job_card_issue_id=issue.id,
                        part_name=part.part_name,
                        part_number=part.part_number,
                        quantity=part.quantity,
                        unit_price=part.estimated_unit_price,
                        total_price=part.estimated_unit_price * part.quantity,
                        is_ai_suggested=True,
                        is_approved=False,
                    )
                    db.add(part_estimate)

            # Match issues to diagnoses by text or by index
            used_diag_indices = set()
            for idx, issue in enumerate(issues):
                matched = False
                for diag_idx, diag in enumerate(diagnosis.diagnoses):
                    if diag_idx in used_diag_indices:
                        continue
                    if _text_matches(issue.normalized_text or issue.raw_text, diag.problem_summary):
                        apply_diagnosis_to_issue(issue, diag)
                        used_diag_indices.add(diag_idx)
                        matched = True
                        break

                if not matched and idx < len(diagnosis.diagnoses):
                    diag = diagnosis.diagnoses[idx]
                    if idx not in used_diag_indices:
                        logger.info("Using index-based diagnosis matching", issue_idx=idx)
                        apply_diagnosis_to_issue(issue, diag)
                        used_diag_indices.add(idx)

            db.commit()

        # Match to dealership subcategories and create checklist
        if extracted_problems:
            logger.info("Matching to dealership subcategories", job_card_id=job_card_id)

            matching_service = DealershipMatchingService()
            problem_dicts = [
                {
                    "description": p.normalized_text or p.raw_text,
                    "raw_text": p.raw_text,
                    "category_name": p.category_name,
                }
                for p in extracted_problems
            ]
            match_results = matching_service.match_problems(problem_dicts)

            if match_results:
                _create_checklist_entries(db, job_card.id, match_results)
                subcategory_codes = [m.subcategory_code.value for m in match_results if m.subcategory_code]
                eligibility = _check_service_eligibility(db, job_card.vehicle_id, subcategory_codes)
                _update_job_card_with_eligibility(job_card, eligibility)
                db.commit()

                logger.info(
                    "Checklist and eligibility updated",
                    job_card_id=job_card_id,
                    is_free_service=eligibility["is_free_service"],
                )

        # Finalize
        job_card.status = JobCardStatus.REVIEW
        job_card.processing_completed_at = datetime.utcnow()
        job_card.processing_error = None
        db.commit()

        logger.info(
            "Text processing complete",
            job_card_id=job_card_id,
            issues_count=len(extracted_problems),
        )

        return {
            "status": "success",
            "job_card_id": job_card_id,
            "issues_count": len(extracted_problems),
        }

    except Exception as e:
        logger.error(
            "Text processing failed",
            job_card_id=job_card_id,
            error=str(e),
        )

        if job_card:
            job_card.status = JobCardStatus.REVIEW
            job_card.processing_error = str(e)
            job_card.manual_entry_required = True
            job_card.processing_completed_at = datetime.utcnow()
            db.commit()

        raise self.retry(exc=e)

    finally:
        db.close()


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def enrich_job_card_task(
    self,
    job_card_id: str,
):
    """
    Celery task for enriching an existing job card with AI diagnosis.

    Used when:
    - Issues were created manually
    - Re-diagnosis is requested
    - Initial diagnosis failed

    Args:
        job_card_id: UUID of the job card to enrich
    """
    logger.info(
        "Starting job card enrichment task",
        job_card_id=job_card_id,
        task_id=self.request.id,
    )

    db = SyncSession()
    job_card = None

    try:
        # Get job card with relationships
        job_card = (
            db.query(JobCard)
            .options(
                joinedload(JobCard.vehicle),
                joinedload(JobCard.issues),
            )
            .filter(JobCard.id == UUID(job_card_id))
            .first()
        )
        if not job_card:
            logger.error("Job card not found", job_card_id=job_card_id)
            return {"error": "Job card not found"}

        if not job_card.issues:
            logger.warning("No issues to enrich", job_card_id=job_card_id)
            return {"error": "No issues to enrich"}

        from app.services.llm_factory import get_llm_service, get_provider_name
        from app.services.qwen_llm_service import ExtractedProblem

        llm_service = get_llm_service()
        logger.info("Using LLM provider", provider=get_provider_name())

        # Build problems from existing issues
        problems = []
        for issue in job_card.issues:
            problems.append(ExtractedProblem(
                raw_text=issue.raw_text,
                normalized_text=issue.normalized_text or issue.raw_text,
                category_name=issue.category_name,
                category_code=issue.standard_issue.code if issue.standard_issue else None,
                confidence=issue.confidence_score or 0.8,
                is_custom=issue.is_other,
            ))

        # Build vehicle info
        vehicle_info = {
            "registration": job_card.vehicle.registration_no,
            "make": job_card.vehicle.make,
            "model": job_card.vehicle.model,
            "year": job_card.vehicle.year,
            "fuel_type": getattr(job_card.vehicle, "fuel_type", None),
            "mileage_km": getattr(job_card.vehicle, "mileage_km", None),
        }

        # Generate diagnosis
        diagnosis = llm_service.generate_diagnosis(
            problems=problems,
            vehicle_info=vehicle_info,
            job_card_id=UUID(job_card_id),
        )

        # Update job card
        job_card.ai_summary = diagnosis.executive_summary
        job_card.priority_level = diagnosis.priority_level
        # Calculate total cost: parts + labor
        labor_rate = Decimal("500")
        job_card.total_estimated_cost = diagnosis.total_estimated_parts_cost + (diagnosis.total_estimated_labor_hours * labor_rate)
        job_card.total_estimated_labor_hours = diagnosis.total_estimated_labor_hours

        # Update issues
        def apply_diagnosis_to_issue(issue, diag):
            """Apply diagnosis data to an issue."""
            issue.root_cause = diag.root_cause
            issue.recommended_solution = diag.recommended_solution
            issue.severity = diag.severity
            issue.estimated_labor_hours = diag.estimated_labor_hours
            issue.diagnosis_confidence = diag.diagnosis_confidence

            # Add parts (clear old ones first)
            from app.models.parts import IssuePartsEstimate
            db.query(IssuePartsEstimate).filter(
                IssuePartsEstimate.job_card_issue_id == issue.id
            ).delete()

            for part in diag.suggested_parts:
                part_estimate = IssuePartsEstimate(
                    job_card_issue_id=issue.id,
                    part_name=part.part_name,
                    part_number=part.part_number,
                    quantity=part.quantity,
                    unit_price=part.estimated_unit_price,
                    total_price=part.estimated_unit_price * part.quantity,
                    is_ai_suggested=True,
                    is_approved=False,
                )
                db.add(part_estimate)

        # Match issues to diagnoses by text or by index
        issues = list(job_card.issues)
        used_diag_indices = set()
        for idx, issue in enumerate(issues):
            matched = False
            for diag_idx, diag in enumerate(diagnosis.diagnoses):
                if diag_idx in used_diag_indices:
                    continue
                if _text_matches(issue.normalized_text or issue.raw_text, diag.problem_summary):
                    apply_diagnosis_to_issue(issue, diag)
                    used_diag_indices.add(diag_idx)
                    matched = True
                    break

            if not matched and idx < len(diagnosis.diagnoses):
                diag = diagnosis.diagnoses[idx]
                if idx not in used_diag_indices:
                    logger.info("Using index-based diagnosis matching", issue_idx=idx)
                    apply_diagnosis_to_issue(issue, diag)
                    used_diag_indices.add(idx)

        db.commit()

        logger.info(
            "Job card enrichment complete",
            job_card_id=job_card_id,
            priority=diagnosis.priority_level,
        )

        return {
            "status": "success",
            "job_card_id": job_card_id,
            "priority_level": diagnosis.priority_level,
        }

    except Exception as e:
        logger.error(
            "Job card enrichment failed",
            job_card_id=job_card_id,
            error=str(e),
        )

        if job_card:
            job_card.processing_error = str(e)
            db.commit()

        raise self.retry(exc=e)

    finally:
        db.close()


# =============================================================================
# Multimodal Processing Tasks (Audio/Text + Images)
# =============================================================================

@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def process_multimodal_task(
    self,
    job_card_id: str,
    audio_path: str | None,
    audio_content_type: str | None,
    text_input: str | None,
    media_file_paths: list | None,
):
    """
    Celery task for processing multimodal input (audio/text + images).

    Flow:
    1. Process audio (if provided) - same as process_audio_task
    2. Analyze images with VLM (if provided)
    3. Combine transcript + VLM analysis
    4. Extract problems using LLM with combined context
    5. Generate diagnosis
    6. Update job card

    Args:
        job_card_id: UUID of the job card
        audio_path: MinIO path to audio file (optional)
        audio_content_type: MIME type of audio (optional)
        text_input: Text description (optional)
        media_file_paths: List of media file dicts (optional)
    """
    logger.info(
        "Starting multimodal processing task",
        job_card_id=job_card_id,
        has_audio=audio_path is not None,
        has_text=text_input is not None,
        has_media=media_file_paths is not None and len(media_file_paths) > 0,
        task_id=self.request.id,
    )

    db = SyncSession()
    job_card = None

    try:
        # Get job card with vehicle
        job_card = (
            db.query(JobCard)
            .options(joinedload(JobCard.vehicle))
            .filter(JobCard.id == UUID(job_card_id))
            .first()
        )
        if not job_card:
            logger.error("Job card not found", job_card_id=job_card_id)
            return {"error": "Job card not found"}

        job_card.processing_started_at = datetime.utcnow()
        db.commit()

        # Prepare vehicle info
        vehicle = job_card.vehicle
        vehicle_info = {
            "registration": vehicle.registration_no,
            "make": vehicle.make,
            "model": vehicle.model,
            "year": vehicle.year,
            "mileage": vehicle.mileage_km,
        }

        transcript = ""
        visual_context = ""

        # ===== STEP 1: Process Audio (if provided) =====
        if audio_path:
            logger.info("Step 1: Processing audio", job_card_id=job_card_id)

            from app.services.audio_preprocessing import AudioPreprocessingService
            from app.services.stt_factory import get_stt_service
            from app.core.audio_config import AudioPreprocessingConfig

            audio_service = AudioService()
            preprocessing_service = AudioPreprocessingService(
                audio_service=audio_service,
                config=AudioPreprocessingConfig(),
            )
            stt_service = get_stt_service(audio_service=audio_service)

            # Preprocess audio
            preprocess_result = preprocessing_service.preprocess(
                original_path=audio_path,
                tenant_id=job_card.tenant_id,
                content_type=audio_content_type or "audio/mpeg",
            )

            job_card.processed_audio_path = preprocess_result.processed_audio_path
            job_card.audio_duration_seconds = preprocess_result.original_duration_seconds
            db.commit()

            # Transcribe
            stt_result = stt_service.transcribe_from_path(
                audio_path=preprocess_result.processed_audio_path,
                job_card_id=UUID(job_card_id),
            )
            raw_transcript = stt_result.get("transcript", "")

            # Translate if needed
            if settings.TRANSLATION_ENABLED and raw_transcript:
                from app.services.runpod_translation import translate_hinglish_to_english
                try:
                    translation_result = translate_hinglish_to_english(raw_transcript)
                    transcript = translation_result.get("english_text", raw_transcript)
                except Exception as e:
                    logger.warning("Translation failed, using raw transcript", error=str(e))
                    transcript = raw_transcript
            else:
                transcript = raw_transcript

            job_card.transcript = transcript
            db.commit()
            logger.info("Audio processing complete", transcript_length=len(transcript))

        # ===== STEP 2: Analyze Images with VLM (if provided) =====
        if media_file_paths and settings.VLM_ENABLED:
            logger.info(
                "Step 2: Analyzing images with VLM",
                job_card_id=job_card_id,
                image_count=len(media_file_paths),
            )

            from app.services.vlm_service import get_vlm_service, format_visual_analysis_for_llm
            from app.services.media_service import get_media_service

            vlm_service = get_vlm_service(db=db)
            media_service = get_media_service()

            # Load images from MinIO (sync version)
            images = []
            for media_info in media_file_paths:
                if media_info.get("type") == "image":
                    try:
                        response = media_service.client.get_object(
                            media_service.bucket,
                            media_info["path"]
                        )
                        image_bytes = response.read()
                        response.close()
                        response.release_conn()
                        images.append({
                            "content": image_bytes,
                            "content_type": media_info.get("content_type", "image/jpeg"),
                        })
                    except Exception as e:
                        logger.warning("Failed to load image", path=media_info["path"], error=str(e))

            if images:
                # Use transcript as context for VLM
                complaint_context = transcript or text_input

                visual_analysis = vlm_service.analyze_images(
                    images=images,
                    vehicle_info=vehicle_info,
                    complaint_context=complaint_context,
                    job_card_id=UUID(job_card_id),
                )

                # Save visual analysis to job card
                job_card.visual_analysis = {
                    "damage_descriptions": [
                        {"description": d.description, "location": d.location, "severity": d.severity}
                        for d in visual_analysis.damage_descriptions
                    ],
                    "visible_parts": [
                        {"part_name": p.part_name, "condition": p.condition, "notes": p.notes}
                        for p in visual_analysis.visible_parts
                    ],
                    "safety_concerns": visual_analysis.safety_concerns,
                    "overall_condition": visual_analysis.overall_condition,
                    "confidence": visual_analysis.confidence,
                }
                db.commit()

                # Format for LLM
                visual_context = format_visual_analysis_for_llm(visual_analysis)
                logger.info("VLM analysis complete", findings_count=len(visual_analysis.damage_descriptions))

        # ===== STEP 3: Combine Contexts =====
        combined_input = ""
        if transcript:
            combined_input += f"Customer complaint (audio): {transcript}\n\n"
        if text_input:
            combined_input += f"Customer notes: {text_input}\n\n"
        if visual_context:
            combined_input += f"{visual_context}\n\n"

        if not combined_input.strip():
            logger.warning("No input to process", job_card_id=job_card_id)
            job_card.status = JobCardStatus.REVIEW
            job_card.processing_error = "No valid input to process"
            job_card.manual_entry_required = True
            job_card.processing_completed_at = datetime.utcnow()
            db.commit()
            return {"status": "no_input", "job_card_id": job_card_id}

        # ===== STEP 4: Extract Problems =====
        logger.info("Step 4: Extracting problems", job_card_id=job_card_id)

        from app.services.llm_factory import get_llm_service
        from app.models.category import IssueCategory, StandardIssue

        llm_service = get_llm_service(db=db)

        # Get categories
        categories_data = []
        categories = db.query(IssueCategory).filter(IssueCategory.is_active == True).all()
        for cat in categories:
            issues = db.query(StandardIssue).filter(
                StandardIssue.category_id == cat.id,
                StandardIssue.is_active == True,
            ).all()
            categories_data.append({
                "id": str(cat.id),
                "name": cat.name,
                "code": cat.name[:3].upper(),
                "issues": [
                    {"id": str(i.id), "code": i.code, "name": i.name, "keywords": i.keywords or []}
                    for i in issues
                ],
            })

        extracted_problems = llm_service.extract_problems(
            input_text=combined_input,
            categories=categories_data,
            vehicle_info=vehicle_info,
            job_card_id=UUID(job_card_id),
            input_type="multimodal",
        )

        if not extracted_problems:
            logger.warning("No problems extracted", job_card_id=job_card_id)
            job_card.status = JobCardStatus.REVIEW
            job_card.processing_error = "Could not extract problems from input"
            job_card.manual_entry_required = True
            job_card.processing_completed_at = datetime.utcnow()
            db.commit()
            return {"status": "no_problems", "job_card_id": job_card_id}

        # Create issues
        issues = []
        for problem in extracted_problems:
            issue = JobCardIssue(
                job_card_id=job_card.id,
                raw_text=problem.raw_text,
                normalized_text=problem.normalized_text,
                category_name=problem.category_name,
                confidence_score=problem.confidence,
                is_other=problem.is_custom,
                is_ai_generated=True,
            )
            db.add(issue)
            issues.append(issue)
        db.flush()

        logger.info("Problems extracted", count=len(extracted_problems))

        # ===== STEP 5: Generate Diagnosis =====
        logger.info("Step 5: Generating diagnosis", job_card_id=job_card_id)

        diagnosis = llm_service.generate_diagnosis(
            problems=extracted_problems,
            vehicle_info=vehicle_info,
            job_card_id=UUID(job_card_id),
        )

        if diagnosis:
            # Update job card with diagnosis summary
            job_card.ai_summary = diagnosis.executive_summary
            job_card.priority_level = diagnosis.priority_level
            job_card.total_estimated_labor_hours = diagnosis.total_estimated_labor_hours
            job_card.total_estimated_cost = (
                diagnosis.total_estimated_parts_cost +
                (diagnosis.total_estimated_labor_hours * Decimal(str(settings.DEFAULT_LABOR_RATE_INR)))
            )

            # Apply diagnosis to issues
            from app.models.parts import IssuePartsEstimate

            def apply_diag(issue, diag):
                issue.root_cause = diag.root_cause
                issue.recommended_solution = diag.recommended_solution
                issue.severity = diag.severity
                issue.estimated_labor_hours = diag.estimated_labor_hours
                issue.diagnosis_confidence = diag.diagnosis_confidence

            for diag in diagnosis.diagnoses:
                if diag.problem_index < len(issues):
                    issue = issues[diag.problem_index]
                    apply_diag(issue, diag)

                    for part in diag.suggested_parts:
                        part_estimate = IssuePartsEstimate(
                            job_card_issue_id=issue.id,
                            part_name=part.part_name,
                            part_number=part.part_number,
                            quantity=part.quantity,
                            unit_price=part.estimated_unit_price,
                            total_price=part.estimated_unit_price * part.quantity,
                            is_ai_suggested=True,
                            is_approved=False,
                        )
                        db.add(part_estimate)

            db.commit()

        # ===== STEP 6: Match to Checklist =====
        if extracted_problems:
            logger.info("Step 6: Matching to dealership subcategories", job_card_id=job_card_id)

            matching_service = DealershipMatchingService()
            problem_dicts = [
                {
                    "description": p.normalized_text or p.raw_text,
                    "raw_text": p.raw_text,
                    "category_name": p.category_name,
                }
                for p in extracted_problems
            ]
            match_results = matching_service.match_problems(problem_dicts)

            if match_results:
                _create_checklist_entries(db, job_card.id, match_results)
                subcategory_codes = [m.subcategory_code.value for m in match_results if m.subcategory_code]
                eligibility = _check_service_eligibility(db, job_card.vehicle_id, subcategory_codes)
                _update_job_card_with_eligibility(job_card, eligibility)
                db.commit()

        # ===== STEP 7: Finalize =====
        job_card.status = JobCardStatus.REVIEW
        job_card.processing_completed_at = datetime.utcnow()
        job_card.processing_error = None
        db.commit()

        logger.info(
            "Multimodal processing complete",
            job_card_id=job_card_id,
            issues_count=len(extracted_problems),
            has_visual_analysis=visual_context != "",
        )

        return {
            "status": "success",
            "job_card_id": job_card_id,
            "issues_count": len(extracted_problems),
            "has_visual_analysis": visual_context != "",
        }

    except Exception as e:
        logger.error(
            "Multimodal processing failed",
            job_card_id=job_card_id,
            error=str(e),
        )

        if job_card:
            job_card.status = JobCardStatus.REVIEW
            job_card.processing_error = str(e)
            job_card.manual_entry_required = True
            job_card.processing_completed_at = datetime.utcnow()
            db.commit()

        raise self.retry(exc=e)

    finally:
        db.close()


@celery_app.task(bind=True, max_retries=2, default_retry_delay=30)
def analyze_images_task(
    self,
    job_card_id: str,
    media_file_paths: list,
):
    """
    Celery task for analyzing images added to an existing job card.

    Used when images are added after initial job card creation.

    Args:
        job_card_id: UUID of the job card
        media_file_paths: List of new media file dicts to analyze
    """
    logger.info(
        "Starting image analysis task",
        job_card_id=job_card_id,
        image_count=len(media_file_paths),
        task_id=self.request.id,
    )

    if not settings.VLM_ENABLED:
        logger.info("VLM disabled, skipping image analysis")
        return {"status": "skipped", "reason": "VLM disabled"}

    db = SyncSession()
    job_card = None

    try:
        job_card = (
            db.query(JobCard)
            .options(joinedload(JobCard.vehicle))
            .filter(JobCard.id == UUID(job_card_id))
            .first()
        )
        if not job_card:
            logger.error("Job card not found", job_card_id=job_card_id)
            return {"error": "Job card not found"}

        vehicle = job_card.vehicle
        vehicle_info = {
            "registration": vehicle.registration_no,
            "make": vehicle.make,
            "model": vehicle.model,
            "year": vehicle.year,
            "mileage": vehicle.mileage_km,
        }

        from app.services.vlm_service import get_vlm_service
        from app.services.media_service import get_media_service

        vlm_service = get_vlm_service(db=db)
        media_service = get_media_service()

        # Load images
        images = []
        for media_info in media_file_paths:
            if media_info.get("type") == "image":
                try:
                    image_bytes = media_service.client.get_object(
                        media_service.bucket,
                        media_info["path"]
                    )
                    content = image_bytes.read()
                    image_bytes.close()
                    image_bytes.release_conn()
                    images.append({
                        "content": content,
                        "content_type": media_info.get("content_type", "image/jpeg"),
                    })
                except Exception as e:
                    logger.warning("Failed to load image", path=media_info["path"], error=str(e))

        if not images:
            return {"status": "no_images", "job_card_id": job_card_id}

        # Use existing transcript as context
        complaint_context = job_card.transcript or job_card.text_input

        visual_analysis = vlm_service.analyze_images(
            images=images,
            vehicle_info=vehicle_info,
            complaint_context=complaint_context,
            job_card_id=UUID(job_card_id),
        )

        # Merge with existing visual analysis
        existing_analysis = job_card.visual_analysis or {}
        new_analysis = {
            "damage_descriptions": (
                existing_analysis.get("damage_descriptions", []) +
                [{"description": d.description, "location": d.location, "severity": d.severity}
                 for d in visual_analysis.damage_descriptions]
            ),
            "visible_parts": (
                existing_analysis.get("visible_parts", []) +
                [{"part_name": p.part_name, "condition": p.condition, "notes": p.notes}
                 for p in visual_analysis.visible_parts]
            ),
            "safety_concerns": (
                existing_analysis.get("safety_concerns", []) +
                visual_analysis.safety_concerns
            ),
            "overall_condition": visual_analysis.overall_condition,
            "confidence": visual_analysis.confidence,
        }

        job_card.visual_analysis = new_analysis
        db.commit()

        logger.info(
            "Image analysis complete",
            job_card_id=job_card_id,
            findings_count=len(visual_analysis.damage_descriptions),
        )

        return {
            "status": "success",
            "job_card_id": job_card_id,
            "findings_count": len(visual_analysis.damage_descriptions),
        }

    except Exception as e:
        logger.error(
            "Image analysis failed",
            job_card_id=job_card_id,
            error=str(e),
        )
        raise self.retry(exc=e)

    finally:
        db.close()
