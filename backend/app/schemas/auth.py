from pydantic import BaseModel, Field
from uuid import UUID
from datetime import datetime
from typing import Optional


class SendOTPRequest(BaseModel):
    phone: str = Field(..., pattern=r"^[6-9]\d{9}$", description="Indian mobile number (10 digits)")


class VerifyOTPRequest(BaseModel):
    phone: str = Field(..., pattern=r"^[6-9]\d{9}$")
    otp: str = Field(..., min_length=6, max_length=6)


class UserResponse(BaseModel):
    id: UUID
    phone: str
    name: Optional[str]
    email: Optional[str]
    role: str
    is_active: bool
    last_login_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserResponse


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class UpdateProfileRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    email: Optional[str] = Field(None, pattern=r"^[\w\.-]+@[\w\.-]+\.\w+$")
