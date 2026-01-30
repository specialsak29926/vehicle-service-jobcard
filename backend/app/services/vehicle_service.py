from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, func
from sqlalchemy.orm import selectinload
from uuid import UUID
from typing import Optional, List

from app.models.vehicle import Vehicle
from app.models.job_card import JobCard
from app.schemas.vehicle import VehicleCreate, VehicleUpdate


class VehicleService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        tenant_id: UUID,
        data: VehicleCreate,
    ) -> Vehicle:
        """Create a new vehicle or return existing one."""
        # Check if vehicle already exists
        existing = await self.get_by_registration(
            tenant_id,
            data.registration_no.upper(),
        )

        if existing:
            # Update customer info if changed
            existing.customer_name = data.customer_name
            existing.customer_phone = data.customer_phone
            if data.customer_email:
                existing.customer_email = data.customer_email
            if data.customer_address:
                existing.customer_address = data.customer_address
            await self.db.commit()
            await self.db.refresh(existing)
            return existing

        # Create new vehicle
        vehicle = Vehicle(
            tenant_id=tenant_id,
            registration_no=data.registration_no.upper(),
            make=data.make,
            model=data.model,
            variant=data.variant,
            year=data.year,
            color=data.color,
            vin=data.vin,
            engine_no=data.engine_no,
            customer_name=data.customer_name,
            customer_phone=data.customer_phone,
            customer_email=data.customer_email,
            customer_address=data.customer_address,
        )
        self.db.add(vehicle)
        await self.db.commit()
        await self.db.refresh(vehicle)
        return vehicle

    async def get(self, vehicle_id: UUID, tenant_id: UUID) -> Optional[Vehicle]:
        """Get a vehicle by ID with tenant isolation."""
        query = select(Vehicle).where(
            Vehicle.id == vehicle_id,
            Vehicle.tenant_id == tenant_id,
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_by_registration(
        self,
        tenant_id: UUID,
        registration_no: str,
    ) -> Optional[Vehicle]:
        """Get vehicle by registration number."""
        query = select(Vehicle).where(
            Vehicle.tenant_id == tenant_id,
            Vehicle.registration_no == registration_no.upper(),
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def search(
        self,
        tenant_id: UUID,
        query_str: str,
        limit: int = 10,
    ) -> List[dict]:
        """
        Search vehicles by registration, phone, or customer name.
        Returns vehicles with job card count.
        """
        # Subquery for job card count
        job_card_count = (
            select(func.count(JobCard.id))
            .where(JobCard.vehicle_id == Vehicle.id)
            .correlate(Vehicle)
            .scalar_subquery()
        )

        # Last visit subquery
        last_visit = (
            select(func.max(JobCard.created_at))
            .where(JobCard.vehicle_id == Vehicle.id)
            .correlate(Vehicle)
            .scalar_subquery()
        )

        query = (
            select(
                Vehicle,
                job_card_count.label("job_card_count"),
                last_visit.label("last_visit"),
            )
            .where(Vehicle.tenant_id == tenant_id)
            .where(
                or_(
                    Vehicle.registration_no.ilike(f"%{query_str}%"),
                    Vehicle.customer_phone.contains(query_str),
                    Vehicle.customer_name.ilike(f"%{query_str}%"),
                )
            )
            .order_by(last_visit.desc().nullslast())
            .limit(limit)
        )

        result = await self.db.execute(query)
        rows = result.all()

        return [
            {
                "id": row.Vehicle.id,
                "registration_no": row.Vehicle.registration_no,
                "make": row.Vehicle.make,
                "model": row.Vehicle.model,
                "variant": row.Vehicle.variant,
                "year": row.Vehicle.year,
                "customer_name": row.Vehicle.customer_name,
                "customer_phone": row.Vehicle.customer_phone,
                "job_card_count": row.job_card_count or 0,
                "last_visit": row.last_visit,
            }
            for row in rows
        ]

    async def update(
        self,
        vehicle_id: UUID,
        tenant_id: UUID,
        data: VehicleUpdate,
    ) -> Optional[Vehicle]:
        """Update a vehicle."""
        vehicle = await self.get(vehicle_id, tenant_id)
        if not vehicle:
            return None

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(vehicle, field, value)

        await self.db.commit()
        await self.db.refresh(vehicle)
        return vehicle

    async def list(
        self,
        tenant_id: UUID,
        page: int = 1,
        page_size: int = 20,
    ) -> dict:
        """List all vehicles for a tenant with pagination."""
        offset = (page - 1) * page_size

        # Count query
        count_query = select(func.count(Vehicle.id)).where(
            Vehicle.tenant_id == tenant_id
        )
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()

        # Data query
        query = (
            select(Vehicle)
            .where(Vehicle.tenant_id == tenant_id)
            .order_by(Vehicle.updated_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        result = await self.db.execute(query)
        vehicles = result.scalars().all()

        return {
            "items": vehicles,
            "total": total,
            "page": page,
            "page_size": page_size,
        }

    async def get_service_history(
        self,
        vehicle_id: UUID,
        tenant_id: UUID,
    ) -> List[JobCard]:
        """Get service history (job cards) for a vehicle."""
        query = (
            select(JobCard)
            .where(
                JobCard.vehicle_id == vehicle_id,
                JobCard.tenant_id == tenant_id,
            )
            .order_by(JobCard.created_at.desc())
        )
        result = await self.db.execute(query)
        return result.scalars().all()
