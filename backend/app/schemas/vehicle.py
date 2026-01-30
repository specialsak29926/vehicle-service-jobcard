from pydantic import BaseModel, Field
from uuid import UUID
from datetime import datetime
from typing import Optional, List


class VehicleCreate(BaseModel):
    registration_no: str = Field(..., pattern=r"^[A-Z]{2}\d{2}[A-Z]{1,2}\d{4}$", description="Vehicle registration number")
    make: str = Field(..., min_length=1, max_length=100)
    model: str = Field(..., min_length=1, max_length=100)
    variant: Optional[str] = Field(None, max_length=100)
    year: Optional[int] = Field(None, ge=1990, le=2030)
    color: Optional[str] = Field(None, max_length=50)
    vin: Optional[str] = Field(None, max_length=50)
    engine_no: Optional[str] = Field(None, max_length=50)
    customer_name: str = Field(..., min_length=2, max_length=255)
    customer_phone: str = Field(..., pattern=r"^[6-9]\d{9}$")
    customer_email: Optional[str] = Field(None, pattern=r"^[\w\.-]+@[\w\.-]+\.\w+$")
    customer_address: Optional[str] = None


class VehicleUpdate(BaseModel):
    make: Optional[str] = Field(None, min_length=1, max_length=100)
    model: Optional[str] = Field(None, min_length=1, max_length=100)
    variant: Optional[str] = Field(None, max_length=100)
    year: Optional[int] = Field(None, ge=1990, le=2030)
    color: Optional[str] = Field(None, max_length=50)
    vin: Optional[str] = Field(None, max_length=50)
    engine_no: Optional[str] = Field(None, max_length=50)
    customer_name: Optional[str] = Field(None, min_length=2, max_length=255)
    customer_phone: Optional[str] = Field(None, pattern=r"^[6-9]\d{9}$")
    customer_email: Optional[str] = Field(None, pattern=r"^[\w\.-]+@[\w\.-]+\.\w+$")
    customer_address: Optional[str] = None


class VehicleResponse(BaseModel):
    id: UUID
    registration_no: str
    make: str
    model: str
    variant: Optional[str]
    year: Optional[int]
    color: Optional[str]
    vin: Optional[str]
    engine_no: Optional[str]
    customer_name: str
    customer_phone: str
    customer_email: Optional[str]
    customer_address: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class VehicleSearchResponse(BaseModel):
    id: UUID
    registration_no: str
    make: str
    model: str
    variant: Optional[str]
    year: Optional[int]
    customer_name: str
    customer_phone: str
    job_card_count: int = 0
    last_visit: Optional[datetime] = None

    class Config:
        from_attributes = True


class VehicleListResponse(BaseModel):
    items: List[VehicleResponse]
    total: int
    page: int
    page_size: int
