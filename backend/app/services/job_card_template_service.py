"""
Job Card Template Service.

Generates printable job cards in HTML/PDF format from database models.
"""

import os
from datetime import datetime
from decimal import Decimal
from typing import Optional, Dict, Any, List
from uuid import UUID
from pathlib import Path
from jinja2 import Environment, FileSystemLoader

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job_card import JobCard, JobCardIssue
from app.schemas.job_card_template import (
    JobCardFormat,
    ServiceCenterInfo,
    CustomerInfo,
    VehicleInfo,
    IssueItem,
    PartEstimate,
    LaborEstimate,
    EstimateSummary,
    InspectionChecklist,
    ChecklistItem,
    PriorityLevel,
    SeverityLevel,
    ServiceType,
    STANDARD_CHECKLIST,
)
from app.services.job_card_service import JobCardService
from app.config import get_settings


class JobCardTemplateService:
    """Service for generating job card templates and printable outputs."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.settings = get_settings()
        self._setup_jinja()

    def _setup_jinja(self):
        """Setup Jinja2 template environment."""
        template_dir = Path(__file__).parent.parent / "templates"
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=True,
        )

    async def generate_job_card_format(
        self,
        job_card_id: UUID,
        tenant_id: UUID,
        service_center_info: Optional[Dict] = None,
    ) -> JobCardFormat:
        """
        Generate a JobCardFormat object from a database JobCard.

        Args:
            job_card_id: The job card UUID
            tenant_id: The tenant UUID for access control
            service_center_info: Optional service center details override

        Returns:
            JobCardFormat schema with all fields populated
        """
        # Fetch job card with relationships
        job_card_service = JobCardService(self.db)
        job_card = await job_card_service.get(job_card_id, tenant_id)

        if not job_card:
            raise ValueError(f"Job card {job_card_id} not found")

        return self._build_job_card_format(job_card, service_center_info)

    def _build_job_card_format(
        self,
        job_card: JobCard,
        service_center_info: Optional[Dict] = None,
    ) -> JobCardFormat:
        """Build JobCardFormat from JobCard model."""
        # Service center info (from config or override)
        if service_center_info:
            service_center = ServiceCenterInfo(**service_center_info)
        else:
            service_center = ServiceCenterInfo(
                name=self.settings.SERVICE_CENTER_NAME or "Service Center",
                address=self.settings.SERVICE_CENTER_ADDRESS or "Address",
                phone=self.settings.SERVICE_CENTER_PHONE or "Phone",
                email=getattr(self.settings, "SERVICE_CENTER_EMAIL", None),
                gstin=getattr(self.settings, "SERVICE_CENTER_GSTIN", None),
            )

        # Customer info
        customer = CustomerInfo(
            name=f"{job_card.vehicle.customer_name or 'Customer'}",
            phone=job_card.vehicle.customer_phone or "",
            email=getattr(job_card.vehicle, "customer_email", None),
            address=getattr(job_card.vehicle, "customer_address", None),
        )

        # Vehicle info
        vehicle = VehicleInfo(
            registration_number=job_card.vehicle.registration_no,
            make=job_card.vehicle.make,
            model=job_card.vehicle.model,
            variant=getattr(job_card.vehicle, "variant", None),
            year=job_card.vehicle.year,
            color=getattr(job_card.vehicle, "color", None),
            vin=getattr(job_card.vehicle, "vin", None),
            engine_number=getattr(job_card.vehicle, "engine_no", None),
            fuel_type=getattr(job_card.vehicle, "fuel_type", None),
            mileage_km=getattr(job_card.vehicle, "mileage_km", None),
        )

        # Build issues list
        issues = self._build_issues_list(job_card.issues)

        # Calculate estimate summary
        estimate_summary = self._calculate_estimate_summary(issues)

        # Build labor items from issues
        labor_items = self._build_labor_items(issues)

        # Map priority level
        priority = PriorityLevel.MEDIUM
        if job_card.priority_level:
            try:
                priority = PriorityLevel(job_card.priority_level.value)
            except (ValueError, AttributeError):
                pass

        # Generate job card number format
        job_card_number = self._generate_job_card_number(job_card)

        return JobCardFormat(
            job_card_number=job_card_number,
            service_center=service_center,
            date_in=job_card.created_at,
            date_out=job_card.approved_at,
            service_type=ServiceType.REPAIR,
            priority=priority,
            customer=customer,
            vehicle=vehicle,
            advisor_name=job_card.advisor.name if job_card.advisor else "N/A",
            advisor_phone=job_card.advisor.phone if job_card.advisor else None,
            customer_complaint=job_card.transcript or job_card.text_input or "Not specified",
            complaint_source="audio" if job_card.input_type.value == "audio" else "text",
            transcript=job_card.transcript,
            ai_summary=job_card.ai_summary,
            issues=issues,
            checklist=None,  # Can be populated if inspection was done
            labor_items=labor_items,
            estimate_summary=estimate_summary,
            status=job_card.status.value,
            created_at=job_card.created_at,
            updated_at=job_card.updated_at,
            version=job_card.version,
        )

    def _build_issues_list(self, job_card_issues: List[JobCardIssue]) -> List[IssueItem]:
        """Convert JobCardIssue models to IssueItem schemas."""
        issues = []

        for idx, issue in enumerate(job_card_issues, start=1):
            # Build parts list for this issue
            parts = []
            for pidx, part in enumerate(issue.parts_estimates or [], start=1):
                parts.append(PartEstimate(
                    sr_no=pidx,
                    part_name=part.part_name,
                    part_number=part.part_number,
                    quantity=part.quantity,
                    unit_price=part.unit_price,
                    total_price=part.total_price,
                    type="oem" if part.is_ai_suggested else "aftermarket",
                    is_approved=part.is_approved,
                ))

            # Map severity
            severity = SeverityLevel.MEDIUM
            if issue.severity:
                try:
                    severity = SeverityLevel(issue.severity.value)
                except (ValueError, AttributeError):
                    pass

            issues.append(IssueItem(
                sr_no=idx,
                category=issue.category_name or (
                    issue.standard_issue.category.name if issue.standard_issue else "Other"
                ),
                complaint=issue.edited_text or issue.normalized_text or issue.raw_text,
                diagnosis=None,  # Can be filled from technician input
                root_cause=issue.root_cause,
                recommended_action=issue.recommended_solution,
                severity=severity,
                labor_hours=issue.estimated_labor_hours or Decimal("0"),
                parts=parts,
                status="pending",
                technician_notes=None,
            ))

        return issues

    def _build_labor_items(self, issues: List[IssueItem]) -> List[LaborEstimate]:
        """Build labor estimate items from issues."""
        labor_rate = Decimal(str(self.settings.DEFAULT_LABOR_RATE_INR))
        labor_items = []

        for issue in issues:
            if issue.labor_hours > 0:
                labor_items.append(LaborEstimate(
                    description=f"{issue.category}: {issue.complaint[:50]}...",
                    hours=issue.labor_hours,
                    rate_per_hour=labor_rate,
                    total=issue.labor_hours * labor_rate,
                ))

        return labor_items

    def _calculate_estimate_summary(self, issues: List[IssueItem]) -> EstimateSummary:
        """Calculate estimate summary from issues."""
        labor_rate = Decimal(str(self.settings.DEFAULT_LABOR_RATE_INR))
        gst_rate = Decimal("18")  # 18% GST

        parts_total = Decimal("0")
        labor_hours = Decimal("0")

        for issue in issues:
            # Sum parts
            for part in issue.parts:
                if part.is_approved:
                    parts_total += part.total_price
            # Sum labor
            labor_hours += issue.labor_hours

        labor_total = labor_hours * labor_rate
        consumables = Decimal("0")  # Can be added separately

        subtotal = parts_total + labor_total + consumables
        taxes_amount = subtotal * gst_rate / Decimal("100")
        discount_amount = Decimal("0")  # Can be applied

        grand_total = subtotal + taxes_amount - discount_amount

        return EstimateSummary(
            parts_total=parts_total,
            labor_total=labor_total,
            consumables=consumables,
            taxes_percent=gst_rate,
            taxes_amount=taxes_amount,
            discount_percent=Decimal("0"),
            discount_amount=discount_amount,
            grand_total=grand_total,
        )

    def _generate_job_card_number(self, job_card: JobCard) -> str:
        """Generate formatted job card number."""
        # Format: JC-YYYY-NNNNN (e.g., JC-2024-00123)
        year = job_card.created_at.year
        # Use first 5 digits of UUID as unique number
        unique_num = str(job_card.id).replace("-", "")[:5].upper()
        return f"JC-{year}-{unique_num}"

    async def generate_html(
        self,
        job_card_id: UUID,
        tenant_id: UUID,
        service_center_info: Optional[Dict] = None,
    ) -> str:
        """
        Generate printable HTML for a job card.

        Args:
            job_card_id: The job card UUID
            tenant_id: The tenant UUID
            service_center_info: Optional service center details

        Returns:
            Rendered HTML string
        """
        job_card_format = await self.generate_job_card_format(
            job_card_id, tenant_id, service_center_info
        )

        template = self.jinja_env.get_template("job_card_print.html")

        # Check if any issues have parts
        any_parts = any(
            len(issue.parts) > 0 for issue in job_card_format.issues
        )

        # Render template
        html = template.render(
            job_card=job_card_format,
            any_parts=any_parts,
            checklist_categories=STANDARD_CHECKLIST,
            now=datetime.utcnow(),
        )

        return html

    async def generate_pdf(
        self,
        job_card_id: UUID,
        tenant_id: UUID,
        service_center_info: Optional[Dict] = None,
    ) -> bytes:
        """
        Generate PDF for a job card.

        Requires weasyprint to be installed.

        Args:
            job_card_id: The job card UUID
            tenant_id: The tenant UUID
            service_center_info: Optional service center details

        Returns:
            PDF bytes
        """
        try:
            from weasyprint import HTML
        except ImportError:
            raise RuntimeError(
                "weasyprint is required for PDF generation. "
                "Install with: pip install weasyprint"
            )

        html_content = await self.generate_html(
            job_card_id, tenant_id, service_center_info
        )

        # Convert HTML to PDF
        pdf = HTML(string=html_content).write_pdf()

        return pdf

    def create_blank_checklist(self) -> InspectionChecklist:
        """Create a blank inspection checklist with all standard items."""
        checklist = InspectionChecklist()

        for category, items in STANDARD_CHECKLIST.items():
            category_items = []
            for idx, item in enumerate(items, start=1):
                category_items.append(ChecklistItem(
                    sr_no=idx,
                    category=category,
                    item=item,
                    status="not_checked",
                    remarks=None,
                ))
            setattr(checklist, category, category_items)

        return checklist
