from app.services.audio_service import AudioService
from app.services.job_card_service import JobCardService
from app.services.vehicle_service import VehicleService
from app.services.celery_app import celery_app
from app.services.tasks import process_audio_task, process_text_task, enrich_job_card_task
from app.services.qwen_llm_service import QwenLLMService
from app.services.diagnosis_service import DiagnosisService
from app.services.job_card_template_service import JobCardTemplateService
from app.services.dealership_matching_service import DealershipMatchingService
from app.services.checklist_builder_service import ChecklistBuilderService

# Optional imports - these may require additional dependencies (torch, etc.)
try:
    from app.services.audio_preprocessing import AudioPreprocessingService
except ImportError:
    AudioPreprocessingService = None

try:
    from app.services.stt_service import STTService
except ImportError:
    STTService = None

try:
    from app.services.translation_service import TranslationService
except ImportError:
    TranslationService = None

__all__ = [
    "AudioService",
    "AudioPreprocessingService",
    "JobCardService",
    "VehicleService",
    "celery_app",
    "process_audio_task",
    "process_text_task",
    "enrich_job_card_task",
    "QwenLLMService",
    "DiagnosisService",
    "JobCardTemplateService",
    "DealershipMatchingService",
    "ChecklistBuilderService",
    "STTService",
    "TranslationService",
]
