"""
Diagnosis Service - Orchestrates the AI-powered diagnosis workflow.

Flow:
1. Extract problems from input (text or transcript)
2. Match problems to dealership subcategories using regex patterns
3. Generate full diagnosis with root cause, solution, estimates
4. Build job card checklist conforming to dealership structure
5. Update job card with results
"""

from typing import List, Optional, Dict, Any
from uuid import UUID
from decimal import Decimal
from datetime import datetime

import structlog
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.job_card import (
    JobCard,
    JobCardIssue,
    JobCardStatus,
    PriorityLevel,
    SeverityLevel,
)
from app.models.parts import IssuePartsEstimate
from app.models.category import IssueCategory, StandardIssue
from app.models.dealership_template import (
    ServiceType,
    SubcategoryCode,
    FreeServiceEligibility,
)
from app.services.qwen_llm_service import (
    QwenLLMService,
    ExtractedProblem,
    FullDiagnosis,
    IssueDiagnosis,
)
from app.services.dealership_matching_service import (
    DealershipMatchingService,
    MatchResult,
)
from app.services.checklist_builder_service import (
    ChecklistBuilderService,
    JobCardChecklistResult,
)

settings = get_settings()
logger = structlog.get_logger()


class DiagnosisService:
    """Service for orchestrating AI diagnosis workflow."""

    def __init__(self, db: Session):
        self.db = db
        self.llm_service = QwenLLMService(db=db)
        self.matching_service = DealershipMatchingService()
        self.checklist_builder = ChecklistBuilderService()

    def run_full_diagnosis(
        self,
        job_card_id: UUID,
        input_text: str,
        input_type: str = "text",
    ) -> JobCard:
        """
        Run full diagnosis pipeline on a job card.

        Steps:
        1. Get job card and vehicle info
        2. Get categories for matching
        3. Extract problems using LLM
        4. Create job card issues
        5. Generate diagnosis for each issue
        6. Update job card with results

        Args:
            job_card_id: UUID of the job card
            input_text: Text input or transcript
            input_type: 'text' or 'audio_transcript'

        Returns:
            Updated JobCard with diagnosis
        """
        logger.info(
            "Starting full diagnosis",
            job_card_id=str(job_card_id),
            input_type=input_type,
        )

        # Get job card
        job_card = self.db.query(JobCard).filter(JobCard.id == job_card_id).first()
        if not job_card:
            raise ValueError(f"Job card {job_card_id} not found")

        # Get vehicle info
        vehicle = job_card.vehicle
        vehicle_info = {
            "registration": vehicle.registration_no,
            "make": vehicle.make,
            "model": vehicle.model,
            "year": vehicle.year,
            "mileage": vehicle.mileage_km,
        }

        # Get categories for matching
        categories = self._get_categories_for_prompt(job_card.tenant_id)

        # Step 1: Extract problems
        logger.info("Extracting problems", job_card_id=str(job_card_id))
        problems = self.llm_service.extract_problems(
            input_text=input_text,
            categories=categories,
            vehicle_info=vehicle_info,
            job_card_id=job_card_id,
            input_type=input_type,
        )

        if not problems:
            logger.warning("No problems extracted", job_card_id=str(job_card_id))
            job_card.processing_error = "No problems could be extracted from input"
            job_card.manual_entry_required = True
            self.db.commit()
            return job_card

        # Step 2: Match problems to dealership subcategories
        logger.info(
            "Matching problems to dealership subcategories",
            job_card_id=str(job_card_id),
            problems_count=len(problems),
        )
        match_results = self._match_problems_to_subcategories(problems)

        # Step 3: Create job card issues with subcategory mapping
        logger.info(
            "Creating job card issues",
            job_card_id=str(job_card_id),
            problems_count=len(problems),
        )
        issues = self._create_issues_from_problems(job_card, problems, match_results)

        # Step 4: Generate diagnosis
        logger.info("Generating diagnosis", job_card_id=str(job_card_id))
        diagnosis = self.llm_service.generate_diagnosis(
            problems=problems,
            vehicle_info=vehicle_info,
            job_card_id=job_card_id,
        )

        # Step 5: Update issues with diagnosis
        self._update_issues_with_diagnosis(issues, diagnosis)

        # Step 6: Update job card with dealership template fields
        self._update_job_card_with_checklist(job_card, match_results)

        # Step 7: Update job card totals
        self._update_job_card_totals(job_card, diagnosis)

        # Commit all changes
        self.db.commit()

        logger.info(
            "Diagnosis complete",
            job_card_id=str(job_card_id),
            issues_count=len(issues),
            priority=diagnosis.priority_level,
            service_type=job_card.overall_service_type,
        )

        return job_card

    def enrich_existing_issues(self, job_card_id: UUID) -> JobCard:
        """
        Generate diagnosis for existing issues on a job card.
        Used when issues were created manually or need re-diagnosis.

        Args:
            job_card_id: UUID of the job card

        Returns:
            Updated JobCard with diagnosis
        """
        logger.info("Enriching existing issues", job_card_id=str(job_card_id))

        job_card = self.db.query(JobCard).filter(JobCard.id == job_card_id).first()
        if not job_card:
            raise ValueError(f"Job card {job_card_id} not found")

        if not job_card.issues:
            raise ValueError("No issues to diagnose")

        # Convert existing issues to ExtractedProblem format
        problems = [
            ExtractedProblem(
                raw_text=issue.raw_text,
                normalized_text=issue.normalized_text or issue.raw_text,
                category_name=issue.category_name,
                is_custom=issue.is_other,
            )
            for issue in job_card.issues
        ]

        # Get vehicle info
        vehicle = job_card.vehicle
        vehicle_info = {
            "registration": vehicle.registration_no,
            "make": vehicle.make,
            "model": vehicle.model,
            "year": vehicle.year,
            "mileage": vehicle.mileage_km,
        }

        # Generate diagnosis
        diagnosis = self.llm_service.generate_diagnosis(
            problems=problems,
            vehicle_info=vehicle_info,
            job_card_id=job_card_id,
        )

        # Update issues with diagnosis
        self._update_issues_with_diagnosis(list(job_card.issues), diagnosis)

        # Update job card totals
        self._update_job_card_totals(job_card, diagnosis)

        self.db.commit()

        return job_card

    def _get_categories_for_prompt(self, tenant_id: UUID) -> list:
        """Get categories and issues formatted for LLM prompt."""
        categories = (
            self.db.query(IssueCategory)
            .filter(IssueCategory.is_active == True)
            .order_by(IssueCategory.display_order)
            .all()
        )

        result = []
        for cat in categories:
            issues = (
                self.db.query(StandardIssue)
                .filter(
                    StandardIssue.category_id == cat.id,
                    StandardIssue.is_active == True,
                )
                .all()
            )

            result.append(
                {
                    "id": str(cat.id),
                    "name": cat.name,
                    "code": cat.name[:3].upper(),
                    "issues": [
                        {
                            "id": str(issue.id),
                            "code": issue.code,
                            "name": issue.name,
                            "keywords": issue.keywords or [],
                        }
                        for issue in issues
                    ],
                }
            )

        return result

    def _match_problems_to_subcategories(
        self,
        problems: List[ExtractedProblem],
    ) -> List[MatchResult]:
        """Match extracted problems to dealership subcategories."""
        problem_dicts = [
            {
                "description": p.normalized_text or p.raw_text,
                "raw_text": p.raw_text,
                "category_name": p.category_name,
            }
            for p in problems
        ]
        return self.matching_service.match_problems(problem_dicts)

    def _create_issues_from_problems(
        self,
        job_card: JobCard,
        problems: List[ExtractedProblem],
        match_results: Optional[List[MatchResult]] = None,
    ) -> List[JobCardIssue]:
        """Create JobCardIssue records from extracted problems with subcategory mapping."""
        issues = []

        for i, problem in enumerate(problems):
            # Try to find matching standard issue (legacy)
            standard_issue_id = None
            if problem.standard_issue_id:
                try:
                    standard_issue_id = UUID(problem.standard_issue_id)
                except (ValueError, TypeError):
                    pass

            # Get match result for this problem
            match_result = match_results[i] if match_results and i < len(match_results) else None

            issue = JobCardIssue(
                job_card_id=job_card.id,
                raw_text=problem.raw_text,
                normalized_text=problem.normalized_text,
                category_name=problem.category_name,
                standard_issue_id=standard_issue_id,
                confidence_score=problem.confidence,
                is_other=problem.is_custom,
                is_ai_generated=problem.is_custom,
                # Dealership template fields
                subcategory_id=match_result.subcategory_id if match_result else None,
                checklist_item_id=match_result.item_id if match_result else None,
                determined_service_type=(
                    match_result.subcategory_code.value
                    if match_result
                    else None
                ),
                match_method=match_result.match_method if match_result else None,
                regex_match_pattern=match_result.matched_pattern if match_result else None,
            )
            self.db.add(issue)
            issues.append(issue)

        self.db.flush()  # Get IDs without committing
        return issues

    def _update_job_card_with_checklist(
        self,
        job_card: JobCard,
        match_results: List[MatchResult],
    ):
        """Update job card with dealership template checklist info."""
        if not match_results:
            return

        # Count service types
        free_count = 0
        paid_count = 0

        for match in match_results:
            subcat_code = match.subcategory_code
            # For now, use simple logic - can be enhanced with vehicle history
            if subcat_code in [SubcategoryCode.TUNE_UP, SubcategoryCode.WHEEL_ALIGNMENT]:
                free_count += 1
            else:
                paid_count += 1

        # Determine overall service type
        if free_count > paid_count:
            job_card.overall_service_type = ServiceType.FREE_SERVICE.value
            job_card.is_free_service = True
            job_card.free_service_reason = FreeServiceEligibility.FIRST_SERVICE.value
        else:
            job_card.overall_service_type = ServiceType.PAID_SERVICE.value
            job_card.is_free_service = False
            job_card.free_service_reason = FreeServiceEligibility.NOT_ELIGIBLE.value

        # Service number would come from vehicle history
        job_card.service_number = 1  # Default, should be looked up from history

    def build_checklist_for_job_card(
        self,
        job_card_id: UUID,
        include_unchecked: bool = True,
    ) -> Dict[str, Any]:
        """
        Build a complete checklist for a job card.

        Args:
            job_card_id: UUID of the job card
            include_unchecked: Whether to include unchecked items

        Returns:
            Dictionary with checklist data
        """
        job_card = self.db.query(JobCard).filter(JobCard.id == job_card_id).first()
        if not job_card:
            raise ValueError(f"Job card {job_card_id} not found")

        # Get existing issues and their match results
        problems = [
            {
                "description": issue.normalized_text or issue.raw_text,
                "raw_text": issue.raw_text,
                "category_name": issue.category_name,
            }
            for issue in job_card.issues
        ]

        match_results = self.matching_service.match_problems(problems)

        # Build checklist (synchronous wrapper - actual service is async)
        # For now, use the matching results directly
        checklist_data = {
            "job_card_id": str(job_card_id),
            "overall_service_type": job_card.overall_service_type,
            "is_free_service": job_card.is_free_service,
            "free_service_reason": job_card.free_service_reason,
            "service_number": job_card.service_number,
            "sections": [],
            "total_checked": len(match_results),
        }

        # Group by subcategory
        sections_dict: Dict[str, Dict[str, Any]] = {}
        for match in match_results:
            code = match.subcategory_code.value
            if code not in sections_dict:
                sections_dict[code] = {
                    "code": code,
                    "name": match.subcategory_name,
                    "items": [],
                    "checked_count": 0,
                }

            sections_dict[code]["items"].append({
                "code": match.item_code,
                "name": match.item_name,
                "is_checked": True,
                "matched_by": match.match_method,
                "match_confidence": match.match_confidence,
                "matched_text": match.matched_text,
                "specify_text": match.specify_text,
            })
            sections_dict[code]["checked_count"] += 1

        checklist_data["sections"] = list(sections_dict.values())

        return checklist_data

    def _update_issues_with_diagnosis(
        self,
        issues: List[JobCardIssue],
        diagnosis: FullDiagnosis,
    ):
        """Update issues with diagnosis data."""
        # Create mapping of problem index to diagnosis
        diagnosis_map = {d.problem_index: d for d in diagnosis.diagnoses}

        for i, issue in enumerate(issues):
            diag = diagnosis_map.get(i)
            if not diag:
                continue

            # Update issue fields
            issue.root_cause = diag.root_cause
            issue.recommended_solution = diag.recommended_solution
            issue.severity = SeverityLevel(diag.severity) if diag.severity else None
            issue.estimated_labor_hours = diag.estimated_labor_hours
            issue.diagnosis_confidence = diag.diagnosis_confidence

            # Create parts estimates
            for part in diag.suggested_parts:
                estimate = IssuePartsEstimate(
                    job_card_issue_id=issue.id,
                    part_name=part.part_name,
                    part_number=part.part_number,
                    quantity=part.quantity,
                    unit_price=part.estimated_unit_price,
                    total_price=part.estimated_unit_price * part.quantity,
                    is_ai_suggested=True,
                    is_approved=False,
                    notes=part.notes,
                )
                self.db.add(estimate)

    def _update_job_card_totals(
        self,
        job_card: JobCard,
        diagnosis: FullDiagnosis,
    ):
        """Update job card with diagnosis totals."""
        job_card.ai_summary = diagnosis.executive_summary
        job_card.priority_level = (
            PriorityLevel(diagnosis.priority_level)
            if diagnosis.priority_level
            else None
        )
        job_card.total_estimated_labor_hours = diagnosis.total_estimated_labor_hours
        job_card.total_estimated_cost = (
            diagnosis.total_estimated_parts_cost
            + (diagnosis.total_estimated_labor_hours * Decimal(str(settings.DEFAULT_LABOR_RATE_INR)))
        )
        job_card.status = JobCardStatus.REVIEW
        job_card.processing_completed_at = datetime.utcnow()
        job_card.processing_error = None
