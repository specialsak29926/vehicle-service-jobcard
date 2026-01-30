from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from sqlalchemy.orm import selectinload
from uuid import UUID
from datetime import datetime
from typing import Optional, List
import json

from app.models.job_card import (
    JobCard,
    JobCardLevel,
    JobCardStatus,
    JobCardIssue,
    JobCardHistory,
    InputType,
    CreatedByType,
)
from app.models.parts import IssuePartsEstimate
from app.models.vehicle import Vehicle
from app.models.user import User, UserRole
from app.models.conversation_session import ConversationSession, ConversationState
from app.services.service_eligibility_service import ServiceEligibilityService


class JobCardService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        tenant_id: UUID,
        advisor_id: UUID,
        vehicle_id: UUID,
        audio_file_path: str,
    ) -> JobCard:
        """Create a new job card from audio."""
        job_card = JobCard(
            tenant_id=tenant_id,
            advisor_id=advisor_id,
            vehicle_id=vehicle_id,
            audio_file_path=audio_file_path,
            input_type=InputType.AUDIO,
            created_by_type=CreatedByType.ADVISOR,
            status=JobCardStatus.UPLOADING,
        )
        self.db.add(job_card)
        await self.db.commit()
        await self.db.refresh(job_card)
        return job_card

    async def create_from_text(
        self,
        tenant_id: UUID,
        advisor_id: UUID,
        vehicle_id: UUID,
        text_input: str,
        created_by_type: CreatedByType = CreatedByType.ADVISOR,
    ) -> JobCard:
        """Create a new job card from text input."""
        job_card = JobCard(
            tenant_id=tenant_id,
            advisor_id=advisor_id,
            vehicle_id=vehicle_id,
            text_input=text_input,
            raw_customer_complaint=text_input,  # Store as customer complaint for AI processing
            input_type=InputType.TEXT,
            created_by_type=created_by_type,
            level=JobCardLevel.CUSTOMER,
            status=JobCardStatus.CUSTOMER_SUBMITTED,
            processing_started_at=datetime.utcnow(),
        )
        self.db.add(job_card)
        await self.db.commit()
        await self.db.refresh(job_card)
        return job_card

    async def create_multimodal(
        self,
        tenant_id: UUID,
        advisor_id: UUID,
        vehicle_id: UUID,
        audio_file_path: Optional[str] = None,
        text_input: Optional[str] = None,
        media_file_paths: Optional[List[dict]] = None,
        input_type: InputType = InputType.MULTIMODAL,
        created_by_type: CreatedByType = CreatedByType.ADVISOR,
    ) -> JobCard:
        """
        Create a new job card with multimodal input.

        Supports any combination of audio, text, and images.
        """
        job_card = JobCard(
            tenant_id=tenant_id,
            advisor_id=advisor_id,
            vehicle_id=vehicle_id,
            audio_file_path=audio_file_path,
            text_input=text_input,
            raw_customer_complaint=text_input or "",  # Store text as customer complaint
            media_file_paths=media_file_paths,
            input_type=input_type,
            created_by_type=created_by_type,
            level=JobCardLevel.CUSTOMER,
            status=JobCardStatus.CUSTOMER_SUBMITTED,
        )
        self.db.add(job_card)
        await self.db.commit()
        await self.db.refresh(job_card)
        return job_card

    async def update_media_paths(
        self,
        job_card_id: UUID,
        media_file_paths: List[dict],
    ):
        """Update media file paths for a job card."""
        job_card = await self.db.get(JobCard, job_card_id)
        if job_card:
            job_card.media_file_paths = media_file_paths
            await self.db.commit()

    async def update_visual_analysis(
        self,
        job_card_id: UUID,
        visual_analysis: dict,
    ):
        """Update VLM visual analysis results for a job card."""
        job_card = await self.db.get(JobCard, job_card_id)
        if job_card:
            job_card.visual_analysis = visual_analysis
            await self.db.commit()

    async def get(
        self,
        job_card_id: UUID,
        tenant_id: UUID,
    ) -> Optional[JobCard]:
        """Get a job card with all relationships loaded."""
        query = (
            select(JobCard)
            .options(
                selectinload(JobCard.vehicle),
                selectinload(JobCard.advisor),
                selectinload(JobCard.issues)
                .selectinload(JobCardIssue.standard_issue),
                selectinload(JobCard.issues)
                .selectinload(JobCardIssue.parts_estimates),
            )
            .where(
                and_(
                    JobCard.id == job_card_id,
                    JobCard.tenant_id == tenant_id,
                )
            )
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def list(
        self,
        tenant_id: UUID,
        status: Optional[str] = None,
        vehicle_id: Optional[UUID] = None,
        advisor_id: Optional[UUID] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict:
        """List job cards with filtering and pagination."""
        offset = (page - 1) * page_size

        # Base query
        base_query = select(JobCard).where(JobCard.tenant_id == tenant_id)

        # Apply filters
        if status:
            base_query = base_query.where(JobCard.status == status)
        if vehicle_id:
            base_query = base_query.where(JobCard.vehicle_id == vehicle_id)
        if advisor_id:
            base_query = base_query.where(JobCard.advisor_id == advisor_id)
        if date_from:
            base_query = base_query.where(JobCard.created_at >= date_from)
        if date_to:
            base_query = base_query.where(JobCard.created_at <= date_to)

        # Count query
        count_query = select(func.count()).select_from(base_query.subquery())
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()

        # Data query with relationships
        data_query = (
            base_query
            .options(
                selectinload(JobCard.vehicle),
                selectinload(JobCard.advisor),
                selectinload(JobCard.issues).selectinload(JobCardIssue.standard_issue),
                selectinload(JobCard.issues).selectinload(JobCardIssue.parts_estimates),
            )
            .order_by(JobCard.created_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        result = await self.db.execute(data_query)
        job_cards = result.scalars().all()

        return {
            "items": job_cards,
            "total": total,
            "page": page,
            "page_size": page_size,
        }

    async def update_status(
        self,
        job_card_id: UUID,
        status: JobCardStatus,
        error: Optional[str] = None,
        manual_entry_required: bool = False,
    ):
        """Update job card status."""
        job_card = await self.db.get(JobCard, job_card_id)
        if job_card:
            job_card.status = status
            job_card.manual_entry_required = manual_entry_required

            if status == JobCardStatus.PROCESSING:
                job_card.processing_started_at = datetime.utcnow()
            elif status in (JobCardStatus.REVIEW, JobCardStatus.APPROVED):
                job_card.processing_completed_at = datetime.utcnow()

            if error:
                job_card.processing_error = error

            await self.db.commit()

    async def add_extracted_issues(
        self,
        job_card_id: UUID,
        issues: List[dict],
        transcript: str,
        audio_duration: Optional[float] = None,
    ):
        """Add AI-extracted issues to a job card."""
        job_card = await self.db.get(JobCard, job_card_id)
        if not job_card:
            return

        job_card.transcript = transcript
        if audio_duration:
            job_card.audio_duration_seconds = audio_duration

        for issue_data in issues:
            issue = JobCardIssue(
                job_card_id=job_card_id,
                raw_text=issue_data["raw_text"],
                normalized_text=issue_data.get("normalized_text"),
                start_time_seconds=issue_data.get("start_time"),
                end_time_seconds=issue_data.get("end_time"),
                standard_issue_id=issue_data.get("standard_issue_id"),
                category_name=issue_data.get("category_name"),
                confidence_score=issue_data.get("confidence"),
                is_other=issue_data.get("is_other", False),
            )
            self.db.add(issue)

        job_card.status = JobCardStatus.REVIEW
        job_card.processing_completed_at = datetime.utcnow()
        await self.db.commit()

    async def update_issues(
        self,
        job_card_id: UUID,
        tenant_id: UUID,
        issues_updates: List[dict],
        edited_by_id: UUID,
    ) -> Optional[JobCard]:
        """Update issues on a job card."""
        job_card = await self.get(job_card_id, tenant_id)
        if not job_card:
            return None

        if job_card.status not in (JobCardStatus.REVIEW, JobCardStatus.REOPENED):
            raise ValueError("Can only edit job cards in review or reopened status")

        for update in issues_updates:
            issue_id = update.get("id")
            if not issue_id:
                continue

            issue = await self.db.get(JobCardIssue, issue_id)
            if issue and issue.job_card_id == job_card_id:
                if "edited_text" in update:
                    issue.edited_text = update["edited_text"]
                    issue.manually_edited = True
                    issue.edited_by_id = edited_by_id
                    issue.edited_at = datetime.utcnow()
                if "standard_issue_id" in update:
                    issue.standard_issue_id = update["standard_issue_id"]

        await self.db.commit()
        return await self.get(job_card_id, tenant_id)

    async def add_manual_issue(
        self,
        job_card_id: UUID,
        tenant_id: UUID,
        issue_data: dict,
        created_by_id: UUID,
    ) -> Optional[JobCardIssue]:
        """Add a manually created issue."""
        job_card = await self.get(job_card_id, tenant_id)
        if not job_card:
            return None

        if job_card.status not in (JobCardStatus.REVIEW, JobCardStatus.REOPENED):
            raise ValueError("Can only add issues to job cards in review or reopened status")

        issue = JobCardIssue(
            job_card_id=job_card_id,
            raw_text=issue_data["raw_text"],
            normalized_text=issue_data.get("normalized_text"),
            standard_issue_id=issue_data.get("standard_issue_id"),
            category_name=issue_data.get("category_name"),
            manually_edited=True,
            edited_by_id=created_by_id,
            edited_at=datetime.utcnow(),
        )
        self.db.add(issue)
        await self.db.commit()
        await self.db.refresh(issue)
        return issue

    async def delete_issue(
        self,
        job_card_id: UUID,
        issue_id: UUID,
        tenant_id: UUID,
    ) -> bool:
        """Delete an issue from a job card."""
        job_card = await self.get(job_card_id, tenant_id)
        if not job_card:
            return False

        if job_card.status not in (JobCardStatus.REVIEW, JobCardStatus.REOPENED):
            raise ValueError("Can only delete issues from job cards in review or reopened status")

        issue = await self.db.get(JobCardIssue, issue_id)
        if issue and issue.job_card_id == job_card_id:
            await self.db.delete(issue)
            await self.db.commit()
            return True
        return False

    async def approve(
        self,
        job_card_id: UUID,
        tenant_id: UUID,
        approved_by_id: UUID,
        mileage: Optional[int] = None,
    ) -> JobCard:
        """
        Approve a job card.

        This also records the service in VehicleServiceHistory,
        updating the vehicle's service count for free service tracking.
        """
        job_card = await self.get(job_card_id, tenant_id)
        if not job_card:
            raise ValueError("Job card not found")

        if job_card.status not in (JobCardStatus.REVIEW, JobCardStatus.REOPENED):
            raise ValueError("Only job cards in review or reopened status can be approved")

        # Save current state to history
        await self._save_history(
            job_card,
            action="approved",
            action_by_id=approved_by_id,
        )

        job_card.status = JobCardStatus.APPROVED
        job_card.approved_at = datetime.utcnow()
        job_card.approved_by_id = approved_by_id

        # Record service completion in vehicle service history
        # This tracks the service for free service eligibility
        eligibility_service = ServiceEligibilityService(self.db)
        await eligibility_service.record_service_completion(
            job_card_id=job_card_id,
            mileage=mileage,
        )

        await self.db.commit()
        await self.db.refresh(job_card)
        return job_card

    async def reject(
        self,
        job_card_id: UUID,
        tenant_id: UUID,
        rejected_by_id: UUID,
        reason: str,
    ) -> JobCard:
        """Reject a job card."""
        job_card = await self.get(job_card_id, tenant_id)
        if not job_card:
            raise ValueError("Job card not found")

        if job_card.status not in (JobCardStatus.REVIEW, JobCardStatus.REOPENED):
            raise ValueError("Only job cards in review or reopened status can be rejected")

        # Save to history
        await self._save_history(
            job_card,
            action="rejected",
            action_by_id=rejected_by_id,
            action_reason=reason,
        )

        job_card.status = JobCardStatus.REJECTED
        await self.db.commit()
        await self.db.refresh(job_card)
        return job_card

    async def reopen(
        self,
        job_card_id: UUID,
        tenant_id: UUID,
        reopened_by_id: UUID,
        reason: str,
    ) -> JobCard:
        """Reopen an approved job card for editing."""
        job_card = await self.get(job_card_id, tenant_id)
        if not job_card:
            raise ValueError("Job card not found")

        if job_card.status != JobCardStatus.APPROVED:
            raise ValueError("Only approved job cards can be reopened")

        # Save current state to history before reopening
        await self._save_history(
            job_card,
            action="reopened",
            action_by_id=reopened_by_id,
            action_reason=reason,
        )

        # Update job card
        job_card.status = JobCardStatus.REOPENED
        job_card.version += 1
        job_card.reopen_count += 1
        job_card.reopen_reason = reason
        job_card.reopened_at = datetime.utcnow()
        job_card.reopened_by_id = reopened_by_id
        job_card.approved_at = None
        job_card.approved_by_id = None

        await self.db.commit()
        await self.db.refresh(job_card)
        return job_card

    async def _save_history(
        self,
        job_card: JobCard,
        action: str,
        action_by_id: UUID,
        action_reason: Optional[str] = None,
    ):
        """Save job card state to history."""
        # Serialize issues
        issues_snapshot = [
            {
                "id": str(issue.id),
                "raw_text": issue.raw_text,
                "normalized_text": issue.normalized_text,
                "edited_text": issue.edited_text,
                "standard_issue_id": str(issue.standard_issue_id) if issue.standard_issue_id else None,
                "category_name": issue.category_name,
                "confidence_score": issue.confidence_score,
                "is_other": issue.is_other,
                "manually_edited": issue.manually_edited,
            }
            for issue in job_card.issues
        ]

        history = JobCardHistory(
            job_card_id=job_card.id,
            version=job_card.version,
            issues_snapshot=issues_snapshot,
            transcript_snapshot=job_card.transcript,
            action=action,
            action_by_id=action_by_id,
            action_reason=action_reason,
        )
        self.db.add(history)

    async def get_history(
        self,
        job_card_id: UUID,
        tenant_id: UUID,
    ) -> List[JobCardHistory]:
        """Get version history for a job card."""
        # First verify the job card belongs to this tenant
        job_card = await self.get(job_card_id, tenant_id)
        if not job_card:
            return []

        query = (
            select(JobCardHistory)
            .where(JobCardHistory.job_card_id == job_card_id)
            .order_by(JobCardHistory.version.desc())
        )
        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_pending_review_count(self, tenant_id: UUID) -> int:
        """Get count of job cards pending review."""
        query = select(func.count(JobCard.id)).where(
            JobCard.tenant_id == tenant_id,
            JobCard.status == JobCardStatus.REVIEW,
        )
        result = await self.db.execute(query)
        return result.scalar() or 0

    async def get_today_count(self, tenant_id: UUID) -> int:
        """Get count of job cards created today."""
        today = datetime.utcnow().date()
        query = select(func.count(JobCard.id)).where(
            JobCard.tenant_id == tenant_id,
            func.date(JobCard.created_at) == today,
        )
        result = await self.db.execute(query)
        return result.scalar() or 0

    async def get_or_create_customer_vehicle(
        self,
        tenant_id: UUID,
        customer_phone: str,
        customer_name: Optional[str] = None,
    ) -> Vehicle:
        """
        Get existing vehicle for customer or create a default one.
        Used for customer-submitted job cards where vehicle selection is skipped.
        """
        # Look for existing vehicle with this customer phone
        query = select(Vehicle).where(
            and_(
                Vehicle.tenant_id == tenant_id,
                Vehicle.customer_phone == customer_phone,
            )
        ).order_by(Vehicle.created_at.desc()).limit(1)

        result = await self.db.execute(query)
        vehicle = result.scalar_one_or_none()

        if vehicle:
            return vehicle

        # Create a default vehicle for the customer
        vehicle = Vehicle(
            tenant_id=tenant_id,
            registration_no=f"PENDING-{customer_phone[-4:]}",
            make="Not Specified",
            model="Not Specified",
            customer_name=customer_name or "Customer",
            customer_phone=customer_phone,
        )
        self.db.add(vehicle)
        await self.db.commit()
        await self.db.refresh(vehicle)
        return vehicle

    async def create_from_customer_audio(
        self,
        tenant_id: UUID,
        customer_id: UUID,
        customer_phone: str,
        customer_name: Optional[str],
        audio_file_path: str,
        media_file_paths: Optional[List[dict]] = None,
        input_type: InputType = InputType.AUDIO,
    ) -> JobCard:
        """Create a job card from customer-submitted audio (no vehicle selection)."""
        # Get or create vehicle for customer
        vehicle = await self.get_or_create_customer_vehicle(
            tenant_id=tenant_id,
            customer_phone=customer_phone,
            customer_name=customer_name,
        )

        job_card = JobCard(
            tenant_id=tenant_id,
            advisor_id=customer_id,  # Customer is the creator
            vehicle_id=vehicle.id,
            audio_file_path=audio_file_path,
            media_file_paths=media_file_paths,
            input_type=input_type,
            created_by_type=CreatedByType.CUSTOMER,
            status=JobCardStatus.UPLOADING,
        )
        self.db.add(job_card)
        await self.db.commit()
        await self.db.refresh(job_card)
        return job_card

    async def create_from_conversation(
        self,
        session_id: UUID,
        tenant_id: UUID,
        advisor_id: UUID,
    ) -> JobCard:
        """
        Create a job card from a completed conversation session.

        This method:
        1. Loads the conversation session with all collected data
        2. Gets or creates the customer/vehicle
        3. Creates the job card with full context
        4. Triggers LLM processing with enhanced context

        Args:
            session_id: The completed conversation session ID
            tenant_id: Tenant ID
            advisor_id: ID of the advisor (or system user) completing the process

        Returns:
            Created JobCard

        Raises:
            ValueError: If session not found or not complete
        """
        # Get the conversation session
        session = await self.db.get(ConversationSession, session_id)
        if not session:
            raise ValueError("Conversation session not found")

        if session.state != ConversationState.COMPLETE:
            raise ValueError("Conversation session is not complete")

        if session.tenant_id != tenant_id:
            raise ValueError("Session belongs to different tenant")

        collected = session.collected_data

        # Get or create customer
        customer = None
        if session.customer_id:
            customer = await self.db.get(User, session.customer_id)

        if not customer:
            # Create new customer from collected data
            customer = User(
                tenant_id=tenant_id,
                phone=collected.get("phone", ""),
                name=collected.get("name", "Customer"),
                role=UserRole.CUSTOMER,
                is_active=True,
            )
            self.db.add(customer)
            await self.db.flush()
            session.customer_id = customer.id

        # Get or create vehicle
        vehicle = None
        if session.vehicle_id:
            vehicle = await self.db.get(Vehicle, session.vehicle_id)

        if not vehicle:
            # Create new vehicle from collected data
            registration = collected.get("registration", f"PENDING-{collected.get('phone', '0000')[-4:]}")
            vehicle = Vehicle(
                tenant_id=tenant_id,
                registration_no=registration,
                make=collected.get("vehicle_make", "Not Specified"),
                model=collected.get("vehicle_model", "Not Specified"),
                year=collected.get("vehicle_year"),
                customer_name=collected.get("name", "Customer"),
                customer_phone=collected.get("phone", ""),
            )
            self.db.add(vehicle)
            await self.db.flush()
            session.vehicle_id = vehicle.id

        # Build enhanced text input with full context
        context_parts = []

        # Customer context
        context_parts.append(f"## Customer Information")
        context_parts.append(f"- Name: {collected.get('name', 'Unknown')}")
        context_parts.append(f"- Phone: {collected.get('phone', 'Unknown')}")
        context_parts.append(f"- Customer Type: {session.customer_type.value}")

        # Vehicle context
        context_parts.append(f"\n## Vehicle Information")
        context_parts.append(f"- Registration: {collected.get('registration', 'Unknown')}")
        context_parts.append(f"- Make: {collected.get('vehicle_make', 'Unknown')}")
        context_parts.append(f"- Model: {collected.get('vehicle_model', 'Unknown')}")
        if collected.get("vehicle_year"):
            context_parts.append(f"- Year: {collected.get('vehicle_year')}")
        if collected.get("mileage"):
            context_parts.append(f"- Mileage: {collected.get('mileage')} km")

        # Service history context
        if session.service_history_context:
            history = session.service_history_context
            context_parts.append(f"\n## Service History")
            context_parts.append(f"- Total Visits: {history.get('total_visits', 0)}")
            if history.get("last_visit_date"):
                context_parts.append(f"- Last Visit: {history.get('last_visit_date')}")
            if history.get("previous_issues"):
                context_parts.append(f"- Previous Issues: {', '.join(history.get('previous_issues', []))}")

        # Feedback context
        if collected.get("feedback"):
            context_parts.append(f"\n## Previous Service Feedback")
            context_parts.append(collected.get("feedback"))

        # Problem description
        context_parts.append(f"\n## Current Problem")
        context_parts.append(collected.get("problem_description", "No description provided"))

        # Follow-up details
        if collected.get("followup_details"):
            context_parts.append(f"\n## Additional Details")
            context_parts.append(collected.get("followup_details"))

        enhanced_text = "\n".join(context_parts)

        # Collect all audio segments into a combined audio path reference
        audio_paths = [
            segment.get("audio_path")
            for segment in session.audio_segments
            if segment.get("audio_path")
        ]
        primary_audio_path = audio_paths[0] if audio_paths else None

        # Create the job card
        raw_complaint = collected.get("problem_description", "")
        if collected.get("followup_details"):
            raw_complaint += " " + collected.get("followup_details", "")

        job_card = JobCard(
            tenant_id=tenant_id,
            advisor_id=advisor_id,
            vehicle_id=vehicle.id,
            audio_file_path=primary_audio_path,
            text_input=enhanced_text,
            raw_customer_complaint=raw_complaint.strip() or enhanced_text,
            input_type=InputType.MULTIMODAL if primary_audio_path else InputType.TEXT,
            created_by_type=CreatedByType.CUSTOMER,
            level=JobCardLevel.CUSTOMER,
            status=JobCardStatus.CUSTOMER_SUBMITTED,
            processing_started_at=datetime.utcnow(),
            # Store collected vehicle data
            vehicle_make_collected=collected.get("vehicle_make"),
            vehicle_model_collected=collected.get("vehicle_model"),
            vehicle_year_collected=collected.get("vehicle_year"),
            vehicle_registration_collected=collected.get("registration"),
        )
        self.db.add(job_card)
        await self.db.flush()

        # Link job card to conversation session
        session.resulting_job_card_id = job_card.id

        await self.db.commit()
        await self.db.refresh(job_card)

        # Trigger async processing with enhanced context
        # This will use the full context for better LLM analysis
        from app.tasks.job_card_tasks import process_job_card_task
        process_job_card_task.delay(str(job_card.id))

        return job_card


def get_job_card_service(db: AsyncSession) -> JobCardService:
    """Factory function to get a JobCardService instance."""
    return JobCardService(db)
