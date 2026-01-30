"""
Conversation Schemas - Request/Response models for AI intake conversation.
"""

from pydantic import BaseModel, Field
from uuid import UUID
from datetime import datetime
from typing import Optional, Dict, Any, List


class ConversationStartRequest(BaseModel):
    """Request to start a new conversation."""
    device_type: Optional[str] = Field(None, description="Device type: phone, tablet, kiosk")
    channel: Optional[str] = Field(None, description="Channel: customer_app, dealer_tablet")


class ConversationStartResponse(BaseModel):
    """Response when starting a new conversation."""
    session_id: UUID
    state: str
    prompt_text: str
    prompt_audio_url: Optional[str] = Field(None, description="Presigned URL for TTS audio")
    prompt_audio_base64: Optional[str] = Field(None, description="Base64 encoded audio (MP3)")
    progress: int = Field(1, description="Current step number")
    total_steps: int = Field(6, description="Total steps in conversation")
    can_skip: bool = Field(False, description="Whether current step can be skipped")


class ConversationResponseRequest(BaseModel):
    """Request with text input (backup for audio)."""
    text_input: Optional[str] = Field(None, description="Text transcription if audio fails")


class ConversationResponse(BaseModel):
    """Response after processing customer input."""
    session_id: UUID
    state: str
    prompt_text: str
    prompt_audio_url: Optional[str] = Field(None, description="Presigned URL for TTS audio")
    prompt_audio_base64: Optional[str] = Field(None, description="Base64 encoded audio (MP3)")
    is_complete: bool = Field(False, description="Whether conversation is complete")
    progress: int = Field(1, description="Current step number")
    total_steps: int = Field(6, description="Total steps in conversation")
    can_skip: bool = Field(False, description="Whether current step can be skipped")
    collected_data: Optional[Dict[str, Any]] = Field(None, description="Data collected so far")
    customer_type: Optional[str] = Field(None, description="new or returning")


class ConversationStatusResponse(BaseModel):
    """Response for conversation status query."""
    session_id: UUID
    state: str
    customer_type: str
    is_complete: bool
    progress: int
    total_steps: int
    can_skip: bool
    collected_data: Dict[str, Any]
    started_at: datetime
    last_activity_at: datetime


class ConversationCompleteResponse(BaseModel):
    """Response when conversation is completed and job card created."""
    session_id: UUID
    job_card_id: UUID
    job_card_number: Optional[str] = None
    message: str = "Job card created successfully"


class ConversationAudioSegment(BaseModel):
    """Audio segment from a conversation."""
    state: str
    audio_path: str
    transcript: str
    timestamp: datetime


class ConversationSessionDetail(BaseModel):
    """Detailed conversation session information."""
    id: UUID
    tenant_id: UUID
    customer_id: Optional[UUID]
    vehicle_id: Optional[UUID]
    state: str
    customer_type: str
    collected_data: Dict[str, Any]
    audio_segments: List[ConversationAudioSegment]
    service_history_context: Optional[Dict[str, Any]]
    started_at: datetime
    last_activity_at: datetime
    completed_at: Optional[datetime]
    resulting_job_card_id: Optional[UUID]
    device_type: Optional[str]
    channel: Optional[str]

    class Config:
        from_attributes = True


class ConversationListItem(BaseModel):
    """List item for conversation sessions."""
    id: UUID
    state: str
    customer_type: str
    customer_name: Optional[str]
    vehicle_registration: Optional[str]
    is_complete: bool
    started_at: datetime
    last_activity_at: datetime

    class Config:
        from_attributes = True


class ConversationListResponse(BaseModel):
    """Paginated list of conversation sessions."""
    items: List[ConversationListItem]
    total: int
    page: int
    page_size: int


class ConversationErrorResponse(BaseModel):
    """Error response for conversation operations."""
    error: str
    detail: Optional[str] = None
    session_id: Optional[UUID] = None
    state: Optional[str] = None
