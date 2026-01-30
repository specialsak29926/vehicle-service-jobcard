"""
LLM Factory for getting the Qwen LLM service.

Usage:
    from app.services.llm_factory import get_llm_service

    llm_service = get_llm_service(db)
    problems = llm_service.extract_problems(...)
    diagnosis = llm_service.generate_diagnosis(...)
"""

from typing import Optional, TYPE_CHECKING

from app.config import get_settings

if TYPE_CHECKING:
    from sqlalchemy.orm import Session
    from app.services.qwen_llm_service import QwenLLMService


def get_llm_service(db: Optional["Session"] = None) -> "QwenLLMService":
    """
    Get the Qwen LLM service instance.

    Args:
        db: Optional database session for logging

    Returns:
        QwenLLMService instance
    """
    from app.services.qwen_llm_service import QwenLLMService
    return QwenLLMService(db)


def get_provider_name() -> str:
    """Get the current LLM provider name for display/logging."""
    settings = get_settings()
    return f"Qwen ({settings.RUNPOD_LLM_MODEL_NAME})"
