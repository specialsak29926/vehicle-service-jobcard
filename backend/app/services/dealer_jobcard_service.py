"""
Dealer Job Card Service.

Handles the processing of customer-level job cards to dealer-level
with AI-assisted structured selections.

This service:
1. Takes a customer-level job card with raw complaint
2. Runs VLM analysis on any attached images
3. Runs AI selection to determine checkboxes
4. Loads appropriate brand-specific checklist
5. Updates job card to dealer-level status
"""

import logging
from datetime import datetime
from typing import Optional, Dict, Any, List
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from sqlalchemy.orm import selectinload

from app.models.job_card import JobCard, JobCardLevel, JobCardStatus, PriorityLevel
from app.models.vehicle import Vehicle
from app.models.service_options import BrandChecklist
from app.services.ai_selection_service import AISelectionService, AISelectionResult
from app.services.vlm_service import VLMService, VisualAnalysis, format_visual_analysis_for_llm
from app.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


class DealerJobCardService:
    """
    Service for processing customer job cards to dealer level.

    The dealer-level job card includes:
    - Structured service type selection
    - AI-suggested maintenance/repair checkboxes
    - Brand-specific inspection checklist
    """

    def __init__(self, db: AsyncSession):
        """Initialize the dealer job card service."""
        self.db = db
        self.ai_selection_service = AISelectionService(db)

    async def process_customer_to_dealer(
        self,
        job_card_id: UUID,
        skip_ai: bool = False,
    ) -> JobCard:
        """
        Process a customer-level job card to dealer-level.

        This is triggered when the dealer clicks "Process with AI" button.

        Args:
            job_card_id: The job card UUID
            skip_ai: If True, skip AI processing (for manual entry)

        Returns:
            Updated JobCard at dealer level

        Raises:
            ValueError: If job card not found or already processed
        """
        # Load job card with vehicle
        result = await self.db.execute(
            select(JobCard)
            .options(selectinload(JobCard.vehicle))
            .where(JobCard.id == job_card_id)
        )
        job_card = result.scalar_one_or_none()

        if not job_card:
            raise ValueError(f"Job card not found: {job_card_id}")

        # Validate current state
        if job_card.level == JobCardLevel.DEALER:
            logger.warning(f"Job card {job_card_id} already at dealer level")
            return job_card

        if job_card.level == JobCardLevel.TECHNICIAN:
            raise ValueError(f"Job card {job_card_id} already at technician level")

        # Update status to AI processing
        job_card.status = JobCardStatus.AI_PROCESSING

        # Get raw customer complaint
        raw_complaint = job_card.raw_customer_complaint or job_card.transcript or ""

        if not raw_complaint and not skip_ai:
            logger.warning(f"No raw complaint found for job card {job_card_id}")
            raw_complaint = ""

        # Get vehicle info for checklist selection
        # Use actual vehicle if available, otherwise create a mock from collected data
        vehicle = job_card.vehicle
        vehicle_make = vehicle.make if vehicle else job_card.vehicle_make_collected
        vehicle_model = vehicle.model if vehicle else job_card.vehicle_model_collected

        # ─────────────────────────────────────────────────────────────────────
        # STEP 0: Run VLM Analysis on attached images (if any)
        # ─────────────────────────────────────────────────────────────────────
        vlm_analysis: Optional[VisualAnalysis] = None
        vlm_context = ""

        if settings.VLM_ENABLED and job_card.media_file_paths and not skip_ai:
            try:
                vlm_analysis = await self._run_vlm_analysis(job_card, vehicle, raw_complaint)
                if vlm_analysis and vlm_analysis.raw_response:
                    vlm_context = format_visual_analysis_for_llm(vlm_analysis)
                    # Store VLM analysis in job card
                    job_card.visual_analysis = {
                        "damage_descriptions": [
                            {"description": d.description, "location": d.location, "severity": d.severity}
                            for d in vlm_analysis.damage_descriptions
                        ],
                        "visible_parts": [
                            {"part_name": p.part_name, "condition": p.condition, "notes": p.notes}
                            for p in vlm_analysis.visible_parts
                        ],
                        "safety_concerns": vlm_analysis.safety_concerns,
                        "recommended_checks": vlm_analysis.recommended_checks,
                        "overall_condition": vlm_analysis.overall_condition,
                        "confidence": vlm_analysis.confidence,
                    }
                    logger.info(f"VLM analysis complete for job card {job_card_id}")
            except Exception as e:
                logger.error(f"VLM analysis failed for job card {job_card_id}: {e}")

        # Enhance raw complaint with VLM findings
        enhanced_complaint = raw_complaint
        if vlm_context:
            enhanced_complaint = f"{raw_complaint}\n\n{vlm_context}"

        # ─────────────────────────────────────────────────────────────────────
        # STEP 1: Run AI Selection (if not skipped)
        # ─────────────────────────────────────────────────────────────────────
        ai_result: Optional[AISelectionResult] = None

        if not skip_ai and (raw_complaint or vlm_context):
            try:
                ai_result = await self.ai_selection_service.analyze_complete(
                    raw_transcript=enhanced_complaint,  # Use enhanced complaint with VLM findings
                    vehicle_id=job_card.vehicle_id,
                    tenant_id=job_card.tenant_id,
                )

                # Apply AI selections to job card
                job_card.maintenance_selections = ai_result.maintenance_selections
                job_card.other_maintenance_specify = ai_result.other_maintenance_specify
                job_card.repair_selections = ai_result.repair_selections
                job_card.other_repair_specify = ai_result.other_repair_specify
                job_card.structured_service_type = ai_result.suggested_service_type
                job_card.service_type_ai_suggested = True
                job_card.service_type_ai_confidence = ai_result.overall_confidence

                # Store AI metadata
                job_card.ai_selections_metadata = {
                    "matched_keywords": ai_result.matched_keywords,
                    "confidence_scores": ai_result.confidence_scores,
                    "processing_time_ms": ai_result.processing_time_ms,
                    "used_llm": ai_result.used_llm,
                    "overall_confidence": ai_result.overall_confidence,
                }

                logger.info(
                    f"AI selection complete for job card {job_card_id}: "
                    f"{len(ai_result.maintenance_selections)} maintenance, "
                    f"{len(ai_result.repair_selections)} repairs"
                )

            except Exception as e:
                logger.error(f"AI selection failed for job card {job_card_id}: {e}")
                # Continue with empty selections - dealer can fill manually
                job_card.maintenance_selections = []
                job_card.repair_selections = []
                job_card.ai_selections_metadata = {"error": str(e)}
        else:
            # Initialize empty selections for manual entry
            job_card.maintenance_selections = []
            job_card.repair_selections = []

        # ─────────────────────────────────────────────────────────────────────
        # STEP 2: Load Brand-Specific Checklist
        # ─────────────────────────────────────────────────────────────────────
        checklist = await self._get_checklist_for_vehicle(vehicle_make, vehicle_model, job_card.tenant_id)

        if checklist:
            job_card.brand_checklist_id = checklist.id
            job_card.checklist_selections = []  # Empty - dealer will select
            logger.info(f"Loaded checklist {checklist.id} for vehicle {vehicle_make} {vehicle_model}")
        else:
            logger.warning(f"No checklist found for vehicle {vehicle_make} {vehicle_model}")

        # ─────────────────────────────────────────────────────────────────────
        # STEP 3: Generate AI Summary with Root Cause Analysis
        # ─────────────────────────────────────────────────────────────────────
        if not skip_ai and raw_complaint:
            try:
                ai_summary = await self._generate_ai_summary(
                    raw_complaint=raw_complaint,
                    vlm_context=vlm_context,
                    vehicle_make=vehicle_make,
                    vehicle_model=vehicle_model,
                    ai_result=ai_result,
                )
                if ai_summary:
                    # Build comprehensive summary including root cause
                    summary_text = ai_summary.get("summary", "")
                    issues = ai_summary.get("issues", [])
                    if issues:
                        issue_details = []
                        for issue in issues:
                            desc = issue.get("description", "")
                            root = issue.get("root_cause", "")
                            action = issue.get("recommended_action", "")
                            if desc and root:
                                issue_details.append(f"• {desc}: {root}. Action: {action}")
                            elif desc:
                                issue_details.append(f"• {desc}")
                        if issue_details:
                            summary_text += "\n\nRoot Cause Analysis:\n" + "\n".join(issue_details)

                    job_card.ai_summary = summary_text
                    priority_str = ai_summary.get("priority", "medium").lower()
                    try:
                        job_card.priority_level = PriorityLevel(priority_str)
                    except ValueError:
                        job_card.priority_level = PriorityLevel.MEDIUM

                    # Store cost range estimate if provided by LLM
                    cost_range = ai_summary.get("estimated_cost_range")
                    if cost_range and isinstance(cost_range, dict):
                        min_inr = cost_range.get("min_inr")
                        max_inr = cost_range.get("max_inr")
                        if min_inr is not None and max_inr is not None:
                            job_card.estimated_cost_range = {
                                "min_inr": int(min_inr),
                                "max_inr": int(max_inr),
                            }

                    logger.info(f"AI summary generated for job card {job_card_id}")
            except Exception as e:
                logger.error(f"AI summary generation failed for job card {job_card_id}: {e}")
                # Generate a basic summary from the complaint
                job_card.ai_summary = f"Customer reported: {raw_complaint[:300]}"

        # ─────────────────────────────────────────────────────────────────────
        # STEP 4: Update Job Card to Dealer Level
        # ─────────────────────────────────────────────────────────────────────
        job_card.level = JobCardLevel.DEALER
        job_card.status = JobCardStatus.DEALER_REVIEW

        await self.db.commit()
        await self.db.refresh(job_card)

        logger.info(f"Job card {job_card_id} promoted to dealer level")

        return job_card

    async def _generate_ai_summary(
        self,
        raw_complaint: str,
        vlm_context: str,
        vehicle_make: Optional[str],
        vehicle_model: Optional[str],
        ai_result: Optional[AISelectionResult],
    ) -> Optional[Dict[str, Any]]:
        """
        Generate AI summary with root cause analysis using LLM.

        This creates a structured summary that the dealer sees on the job card,
        including:
        - Executive summary of the customer's issue
        - Root cause analysis
        - Priority level
        - Recommended actions

        Returns:
            Dict with 'summary', 'priority', 'issues' keys or None if failed
        """
        from app.services.llm_factory import get_llm_service

        try:
            llm_service = get_llm_service()

            # Build context about what AI already selected
            selections_context = ""
            if ai_result:
                if ai_result.maintenance_selections:
                    selections_context += f"\nAI-selected maintenance items: {', '.join(ai_result.maintenance_selections)}"
                if ai_result.repair_selections:
                    selections_context += f"\nAI-selected repair items: {', '.join(ai_result.repair_selections)}"

            prompt = f"""You are an expert automotive service advisor at an Indian vehicle service center. Analyze this customer complaint and provide a structured summary.

Vehicle: {vehicle_make or 'Unknown'} {vehicle_model or 'Unknown'}

Customer's raw complaint (may be in Hinglish/Hindi):
"{raw_complaint}"
{f'''
Visual inspection findings:
{vlm_context}
''' if vlm_context else ''}
{selections_context}

Provide your analysis as JSON:
{{
    "summary": "Clear 2-3 sentence summary of the customer's issue in English, what they're experiencing and what likely needs attention",
    "priority": "critical/high/medium/low",
    "issues": [
        {{
            "description": "specific issue identified",
            "root_cause": "likely root cause explanation",
            "recommended_action": "what should be done",
            "severity": "critical/high/medium/low"
        }}
    ],
    "estimated_cost_range": {{
        "min_inr": <minimum realistic cost in INR>,
        "max_inr": <maximum realistic cost in INR>
    }}
}}

Important:
- Translate any Hindi/Hinglish to clear English in the summary
- Extract the actual problem even if customer used informal language
- Be specific about root causes based on the {vehicle_make or ''} {vehicle_model or ''} vehicle
- estimated_cost_range: provide a realistic rough estimate in INR (Indian Rupees) for the total service cost including parts and labor. Consider the specific vehicle make/model and Indian market rates. Examples: basic oil change might be Rs. 1500-3000, brake pad replacement Rs. 3000-8000, AC repair Rs. 2000-15000, engine work Rs. 5000-50000+. DO NOT just copy these examples - calculate based on the actual issues identified.
- min_inr and max_inr must be integers (whole numbers)
- Only return the JSON, nothing else."""

            response = await llm_service.chat_completion_async(
                messages=[{"role": "user", "content": prompt}],
                max_tokens=800,
                temperature=0.2,
            )

            import json
            response_text = response.get("content", "").strip()

            # Try to parse JSON
            if response_text.startswith("{"):
                return json.loads(response_text)

            # Try to find JSON in response
            import re
            json_match = re.search(r'\{[\s\S]*\}', response_text)
            if json_match:
                return json.loads(json_match.group())

            # Fallback: use the raw text as summary
            return {
                "summary": response_text[:500],
                "priority": "medium",
                "issues": []
            }

        except Exception as e:
            logger.error(f"AI summary generation error: {e}")
            return None

    async def _run_vlm_analysis(
        self,
        job_card: JobCard,
        vehicle: Optional[Vehicle],
        complaint_context: str,
    ) -> Optional[VisualAnalysis]:
        """
        Run VLM analysis on attached images.

        Args:
            job_card: The job card with media_file_paths
            vehicle: The vehicle for context (can be None, will use collected data)
            complaint_context: The raw customer complaint for context

        Returns:
            VisualAnalysis result or None if no images or VLM disabled
        """
        if not job_card.media_file_paths:
            return None

        from minio import Minio

        # Initialize MinIO client
        minio_client = Minio(
            settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE,
        )
        media_bucket = settings.MINIO_MEDIA_BUCKET

        # Load images from MinIO
        images = []
        for media in job_card.media_file_paths:
            file_path = media.get("file_path") or media.get("path") or media.get("object_path")
            content_type = media.get("content_type") or media.get("type", "image/jpeg")

            # Skip non-image files (videos, etc.)
            if not content_type.startswith("image/"):
                continue

            if file_path:
                try:
                    # Download from MinIO
                    response = minio_client.get_object(media_bucket, file_path)
                    image_bytes = response.read()
                    response.close()
                    response.release_conn()

                    images.append({
                        "content": image_bytes,
                        "content_type": content_type,
                    })
                    logger.debug(f"Loaded image from MinIO: {file_path}")
                except Exception as e:
                    logger.warning(f"Failed to load image from MinIO {file_path}: {e}")

        if not images:
            logger.info(f"No images found for VLM analysis on job card {job_card.id}")
            return None

        # Build vehicle info
        vehicle_info = {
            "make": job_card.vehicle_make_collected or (vehicle.make if vehicle else "Unknown"),
            "model": job_card.vehicle_model_collected or (vehicle.model if vehicle else "Unknown"),
            "year": job_card.vehicle_year_collected or (vehicle.year if vehicle else "Unknown"),
            "mileage": job_card.vehicle_mileage_collected or "Unknown",
        }

        # Run VLM analysis (synchronous call, run in executor to avoid blocking)
        import asyncio
        vlm_service = VLMService()
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: vlm_service.analyze_images(
                images=images,
                vehicle_info=vehicle_info,
                complaint_context=complaint_context,
                job_card_id=job_card.id,
            ),
        )

    async def _get_checklist_for_vehicle(
        self,
        vehicle_make: Optional[str],
        vehicle_model: Optional[str],
        tenant_id: Optional[UUID],
    ) -> Optional[BrandChecklist]:
        """
        Get the appropriate checklist for a vehicle.

        Search order:
        1. Brand + Model specific (e.g., maruti_swift)
        2. Brand generic (e.g., maruti_generic)
        3. Default generic (default_generic)
        """
        # Try brand + model specific
        if vehicle_make and vehicle_model:
            result = await self.db.execute(
                select(BrandChecklist)
                .where(BrandChecklist.is_active == True)
                .where(BrandChecklist.brand.ilike(vehicle_make))
                .where(BrandChecklist.model.ilike(vehicle_model))
            )
            checklist = result.scalar_one_or_none()
            if checklist:
                return checklist

        # Try brand generic (model = NULL)
        if vehicle_make:
            result = await self.db.execute(
                select(BrandChecklist)
                .where(BrandChecklist.is_active == True)
                .where(BrandChecklist.brand.ilike(vehicle_make))
                .where(BrandChecklist.model == None)
            )
            checklist = result.scalar_one_or_none()
            if checklist:
                return checklist

        # Fall back to default generic
        result = await self.db.execute(
            select(BrandChecklist)
            .where(BrandChecklist.is_active == True)
            .where(BrandChecklist.is_default == True)
        )
        return result.scalar_one_or_none()

    async def confirm_dealer_selections(
        self,
        job_card_id: UUID,
        confirmed_by_user_id: UUID,
        service_type: Optional[str] = None,
        maintenance_selections: Optional[list] = None,
        repair_selections: Optional[list] = None,
        checklist_selections: Optional[list] = None,
        other_maintenance_specify: Optional[str] = None,
        other_repair_specify: Optional[str] = None,
        dealer_notes: Optional[str] = None,
    ) -> JobCard:
        """
        Confirm dealer's selections and move to ready for inspection.

        This is called when dealer reviews AI suggestions and clicks "Confirm".
        The dealer may have adjusted the AI's selections.

        Args:
            job_card_id: The job card UUID
            confirmed_by_user_id: The user who confirmed
            service_type: Final service type selection
            maintenance_selections: Final maintenance checkbox selections
            repair_selections: Final repair checkbox selections
            checklist_selections: Selected checklist item IDs
            other_maintenance_specify: Specify text for "other maintenance"
            other_repair_specify: Specify text for "other repair"

        Returns:
            Updated JobCard ready for inspection
        """
        # Load job card
        result = await self.db.execute(
            select(JobCard).where(JobCard.id == job_card_id)
        )
        job_card = result.scalar_one_or_none()

        if not job_card:
            raise ValueError(f"Job card not found: {job_card_id}")

        if job_card.level != JobCardLevel.DEALER:
            raise ValueError(f"Job card {job_card_id} is not at dealer level")

        # Update with confirmed selections
        if service_type is not None:
            job_card.structured_service_type = service_type

        if maintenance_selections is not None:
            job_card.maintenance_selections = maintenance_selections

        if repair_selections is not None:
            job_card.repair_selections = repair_selections

        if checklist_selections is not None:
            job_card.checklist_selections = checklist_selections

        if other_maintenance_specify is not None:
            job_card.other_maintenance_specify = other_maintenance_specify

        if other_repair_specify is not None:
            job_card.other_repair_specify = other_repair_specify

        if dealer_notes is not None:
            job_card.dealer_notes = dealer_notes

        # Mark as confirmed
        job_card.dealer_confirmed_at = datetime.utcnow()
        job_card.dealer_confirmed_by_id = confirmed_by_user_id

        # For demo: Promote directly to technician level and start inspection
        # This makes the job card appear in the technician tab immediately
        job_card.level = JobCardLevel.TECHNICIAN
        job_card.status = JobCardStatus.INSPECTION_IN_PROGRESS
        job_card.inspection_started_at = datetime.utcnow()

        await self.db.commit()
        await self.db.refresh(job_card)

        logger.info(f"Job card {job_card_id} confirmed by dealer and promoted to technician level")

        return job_card

    async def assign_technician(
        self,
        job_card_id: UUID,
        technician_id: UUID,
    ) -> JobCard:
        """
        Assign a technician to the job card and start inspection.

        Args:
            job_card_id: The job card UUID
            technician_id: The technician user UUID

        Returns:
            Updated JobCard with technician assigned
        """
        # Load job card
        result = await self.db.execute(
            select(JobCard).where(JobCard.id == job_card_id)
        )
        job_card = result.scalar_one_or_none()

        if not job_card:
            raise ValueError(f"Job card not found: {job_card_id}")

        valid_statuses = [JobCardStatus.READY_FOR_INSPECTION, JobCardStatus.DEALER_REVIEW]
        if job_card.status not in valid_statuses:
            raise ValueError(
                f"Job card {job_card_id} cannot be assigned in status {job_card.status}"
            )

        # Assign technician
        job_card.assigned_technician_id = technician_id
        job_card.status = JobCardStatus.INSPECTION_IN_PROGRESS
        job_card.inspection_started_at = datetime.utcnow()

        # Promote to technician level
        job_card.level = JobCardLevel.TECHNICIAN

        await self.db.commit()
        await self.db.refresh(job_card)

        logger.info(f"Technician {technician_id} assigned to job card {job_card_id}")

        return job_card

    async def get_pending_customer_jobs(
        self,
        tenant_id: UUID,
        limit: int = 50,
    ) -> list:
        """
        Get customer-level jobs awaiting AI processing.

        Args:
            tenant_id: The tenant UUID
            limit: Maximum number of results

        Returns:
            List of customer-level JobCards
        """
        result = await self.db.execute(
            select(JobCard)
            .where(JobCard.tenant_id == tenant_id)
            .where(JobCard.level == JobCardLevel.CUSTOMER)
            .where(
                or_(
                    JobCard.status == JobCardStatus.CUSTOMER_SUBMITTED,
                    JobCard.status == JobCardStatus.READY_FOR_AI,
                )
            )
            .order_by(JobCard.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_dealer_review_jobs(
        self,
        tenant_id: UUID,
        limit: int = 50,
    ) -> list:
        """
        Get dealer-level jobs awaiting dealer confirmation.

        Args:
            tenant_id: The tenant UUID
            limit: Maximum number of results

        Returns:
            List of dealer-level JobCards in review
        """
        result = await self.db.execute(
            select(JobCard)
            .where(JobCard.tenant_id == tenant_id)
            .where(JobCard.level == JobCardLevel.DEALER)
            .where(JobCard.status == JobCardStatus.DEALER_REVIEW)
            .order_by(JobCard.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_ready_for_inspection_jobs(
        self,
        tenant_id: UUID,
        limit: int = 50,
    ) -> list:
        """
        Get jobs ready for technician assignment.

        Args:
            tenant_id: The tenant UUID
            limit: Maximum number of results

        Returns:
            List of JobCards ready for inspection
        """
        result = await self.db.execute(
            select(JobCard)
            .where(JobCard.tenant_id == tenant_id)
            .where(JobCard.status == JobCardStatus.READY_FOR_INSPECTION)
            .order_by(JobCard.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
