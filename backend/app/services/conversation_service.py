"""
Conversation Service - Manages the AI intake conversation flow.

Implements a state machine that guides customers through:
1. Phone number identification
2. New customer: collect name, vehicle info
3. Returning customer: confirm vehicle, optional feedback
4. Problem description
5. Confirmation and job card creation
"""

import asyncio
import re
import uuid
import structlog
from datetime import datetime, timedelta
from difflib import get_close_matches
from typing import Optional, Tuple, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.models.conversation_session import (
    ConversationSession,
    ConversationState,
    CustomerType,
)
from app.models.user import User
from app.models.vehicle import Vehicle
from app.models.job_card import JobCard, JobCardLevel, JobCardStatus, InputType, CreatedByType
from app.services.conversation_prompts import get_prompt, get_summary_text
from app.services.tts_service import get_tts_service
from app.services.stt_factory import get_stt_service
from app.services.minio_service import get_minio_service
from app.config import get_settings

settings = get_settings()
logger = structlog.get_logger()


class ConversationError(Exception):
    """Conversation-related error."""
    pass


# State transitions mapping
STATE_TRANSITIONS = {
    # Initial flow
    ConversationState.WELCOME: ConversationState.ASK_PHONE,
    ConversationState.ASK_PHONE: ConversationState.LOOKUP_CUSTOMER,

    # New customer flow
    ConversationState.ASK_NAME: ConversationState.ASK_VEHICLE_REG,
    ConversationState.ASK_VEHICLE_REG: ConversationState.ASK_VEHICLE_MODEL,  # Skip make — Maruti-only
    ConversationState.ASK_VEHICLE_MODEL: ConversationState.ASK_VEHICLE_YEAR,
    ConversationState.ASK_VEHICLE_YEAR: ConversationState.ASK_PROBLEM,  # Skip mileage — detected from odometer photo

    # Returning customer flow
    ConversationState.CONFIRM_RETURNING: ConversationState.ASK_FEEDBACK,  # or ASK_PROBLEM if single vehicle
    ConversationState.ASK_WHICH_VEHICLE: ConversationState.ASK_FEEDBACK,
    ConversationState.ASK_FEEDBACK: ConversationState.ASK_PROBLEM,

    # Problem collection → photos (skip followup)
    ConversationState.ASK_PROBLEM: ConversationState.ASK_PHOTOS,

    # Vehicle photos → complete (no confirmation step)
    ConversationState.ASK_PHOTOS: ConversationState.COMPLETE,
}

# States that can be skipped
SKIPPABLE_STATES = {
    ConversationState.ASK_FEEDBACK,
    ConversationState.ASK_VEHICLE_YEAR,
    ConversationState.ASK_PHOTOS,
}

# Progress steps (for UI progress indicator)
# Flow: Phone(1) → Name/Reg/Model(2) → Year(3) → Problem(4) → Photos(5)
PROGRESS_STEPS = {
    ConversationState.WELCOME: 1,
    ConversationState.ASK_PHONE: 1,
    ConversationState.LOOKUP_CUSTOMER: 1,
    ConversationState.ASK_NAME: 2,
    ConversationState.ASK_VEHICLE_REG: 2,
    ConversationState.ASK_VEHICLE_MODEL: 2,
    ConversationState.ASK_VEHICLE_YEAR: 3,
    ConversationState.CONFIRM_RETURNING: 2,
    ConversationState.ASK_WHICH_VEHICLE: 2,
    ConversationState.ASK_FEEDBACK: 3,
    ConversationState.ASK_PROBLEM: 4,
    ConversationState.ASK_PHOTOS: 5,
    ConversationState.COMPLETE: 5,
}

TOTAL_STEPS = 5

# Indian market vehicle makes -> models mapping
VEHICLE_MAKES_MODELS = {
    "Maruti Suzuki": [
        "Alto", "Alto K10", "Swift", "Baleno", "Dzire", "WagonR", "Brezza",
        "Ertiga", "XL6", "Ciaz", "Ignis", "Celerio", "S-Presso", "Eeco",
        "Grand Vitara", "Fronx", "Jimny", "Invicto", "Swift Dzire",
    ],
    "Hyundai": [
        "i10", "i20", "Grand i10", "Grand i10 Nios", "Venue", "Creta",
        "Verna", "Tucson", "Alcazar", "Aura", "Santro", "Xcent", "Exter",
        "Ioniq 5",
    ],
    "Tata": [
        "Nexon", "Punch", "Harrier", "Safari", "Altroz", "Tiago", "Tigor",
        "Nano", "Indica", "Indigo", "Hexa", "Bolt", "Zest", "Nexon EV",
        "Tiago EV", "Curvv",
    ],
    "Honda": [
        "City", "Amaze", "WR-V", "Jazz", "Civic", "Elevate", "CR-V",
        "BR-V", "Brio",
    ],
    "Toyota": [
        "Innova", "Innova Crysta", "Innova Hycross", "Fortuner", "Glanza",
        "Urban Cruiser", "Urban Cruiser Hyryder", "Camry", "Vellfire",
        "Hilux", "Etios", "Corolla",
    ],
    "Kia": [
        "Seltos", "Sonet", "Carens", "EV6", "Carnival",
    ],
    "Mahindra": [
        "Thar", "XUV700", "XUV400", "XUV300", "Scorpio", "Scorpio N",
        "Bolero", "Bolero Neo", "Marazzo", "KUV100", "XUV500",
    ],
    "MG": [
        "Hector", "Hector Plus", "Astor", "Gloster", "ZS EV", "Comet EV",
    ],
    "Volkswagen": [
        "Polo", "Vento", "Taigun", "Virtus", "Tiguan",
    ],
    "Skoda": [
        "Kushaq", "Slavia", "Octavia", "Superb", "Kodiaq", "Rapid",
    ],
    "Renault": [
        "Kwid", "Triber", "Kiger", "Duster",
    ],
    "Nissan": [
        "Magnite", "Kicks",
    ],
    "Ford": [
        "EcoSport", "Figo", "Aspire", "Endeavour", "Freestyle",
    ],
    "BMW": [
        "3 Series", "5 Series", "7 Series", "X1", "X3", "X5", "X7",
        "2 Series", "M340i", "iX",
    ],
    "Mercedes-Benz": [
        "C-Class", "E-Class", "S-Class", "GLA", "GLC", "GLE", "GLS",
        "A-Class", "AMG",
    ],
    "Audi": [
        "A4", "A6", "A8", "Q3", "Q5", "Q7", "Q8", "e-tron",
    ],
    "Jeep": [
        "Compass", "Meridian", "Wrangler", "Grand Cherokee",
    ],
    "Citroen": [
        "C3", "C3 Aircross", "C5 Aircross", "eC3",
    ],
}

# Flat list of canonical make names
KNOWN_MAKES = list(VEHICLE_MAKES_MODELS.keys())

# STT variation aliases -> canonical make name
MAKE_ALIASES = {
    # Maruti Suzuki
    "maruti": "Maruti Suzuki", "maruthi": "Maruti Suzuki", "maruti suzuki": "Maruti Suzuki",
    "suzuki": "Maruti Suzuki", "marutti": "Maruti Suzuki", "maroothi": "Maruti Suzuki",
    # Hyundai
    "hyundai": "Hyundai", "hundai": "Hyundai", "hundayi": "Hyundai",
    "hyundi": "Hyundai", "hundaai": "Hyundai", "hyunday": "Hyundai",
    "hyndai": "Hyundai", "hundai": "Hyundai",
    # Tata
    "tata": "Tata", "taata": "Tata", "tatta": "Tata",
    # Honda
    "honda": "Honda", "hondaa": "Honda",
    # Toyota
    "toyota": "Toyota", "toyata": "Toyota", "toyoto": "Toyota",
    # Kia
    "kia": "Kia", "kiya": "Kia",
    # Mahindra
    "mahindra": "Mahindra", "mahindara": "Mahindra", "mahindraa": "Mahindra",
    # MG
    "mg": "MG", "m.g.": "MG", "m g": "MG", "morris garages": "MG",
    # Volkswagen
    "volkswagen": "Volkswagen", "vw": "Volkswagen", "volks": "Volkswagen",
    "volkswagon": "Volkswagen", "folkswagen": "Volkswagen",
    # Skoda
    "skoda": "Skoda", "skodaa": "Skoda",
    # Renault
    "renault": "Renault", "reno": "Renault", "renalt": "Renault",
    # Nissan
    "nissan": "Nissan", "nisan": "Nissan",
    # Ford
    "ford": "Ford", "forde": "Ford",
    # BMW
    "bmw": "BMW", "b.m.w.": "BMW", "b m w": "BMW",
    # Mercedes-Benz
    "mercedes": "Mercedes-Benz", "mercedes benz": "Mercedes-Benz",
    "merc": "Mercedes-Benz", "benz": "Mercedes-Benz",
    # Audi
    "audi": "Audi", "aadi": "Audi", "audee": "Audi",
    # Jeep
    "jeep": "Jeep", "jip": "Jeep",
    # Citroen
    "citroen": "Citroen", "citron": "Citroen", "citreon": "Citroen",
}

# Flat list of all model names for fallback matching
ALL_MODELS = []
for _models in VEHICLE_MAKES_MODELS.values():
    ALL_MODELS.extend(_models)


class ConversationService:
    """
    Manages the AI intake conversation flow.

    Handles state transitions, customer lookup, data collection,
    and TTS prompt generation.
    """

    def __init__(self, db: AsyncSession, tenant_id: uuid.UUID):
        self.db = db
        self.tenant_id = tenant_id
        self.tts_service = get_tts_service()
        self.stt_service = get_stt_service()
        self.minio_service = get_minio_service()

    async def start_conversation(
        self,
        device_type: Optional[str] = None,
        channel: Optional[str] = None,
    ) -> Tuple[ConversationSession, str, Optional[bytes]]:
        """
        Start a new conversation session.

        Returns:
            Tuple of (session, prompt_text, prompt_audio_bytes)
        """
        # Create new session
        session = ConversationSession(
            tenant_id=self.tenant_id,
            state=ConversationState.WELCOME,
            device_type=device_type,
            channel=channel,
        )
        self.db.add(session)
        await self.db.commit()
        await self.db.refresh(session)

        # Get welcome prompt
        prompt_text = get_prompt("welcome")
        prompt_audio = await self._generate_prompt_audio(session, "welcome", prompt_text)

        # Move to ASK_PHONE state
        session.state = ConversationState.ASK_PHONE
        session.last_activity_at = datetime.utcnow()
        await self.db.commit()

        logger.info(
            "Started conversation",
            session_id=str(session.id),
            tenant_id=str(self.tenant_id),
        )

        return session, prompt_text, prompt_audio

    async def process_response(
        self,
        session_id: uuid.UUID,
        audio_bytes: Optional[bytes] = None,
        text_input: Optional[str] = None,
    ) -> Tuple[ConversationSession, str, Optional[bytes], bool]:
        """
        Process a customer's response and return the next prompt.

        Args:
            session_id: The conversation session ID
            audio_bytes: Audio response from customer
            text_input: Text response (backup if audio fails)

        Returns:
            Tuple of (session, prompt_text, prompt_audio_bytes, is_complete)
        """
        session = await self._get_session(session_id)
        if not session:
            raise ConversationError("Session not found")

        if session.is_complete:
            raise ConversationError("Session already completed")

        # Transcribe audio if provided
        transcript = text_input
        if audio_bytes:
            transcript = await self._transcribe_audio(session, audio_bytes)

        # Log transcription at current state
        logger.info(
            "Conversation transcription",
            session_id=str(session_id),
            current_state=session.state.value if hasattr(session.state, 'value') else str(session.state),
            transcript=transcript,
            transcript_length=len(transcript) if transcript else 0,
        )

        if not transcript:
            # Didn't understand - ask to repeat
            prompt_text = get_prompt("did_not_understand")
            prompt_audio = await self._generate_prompt_audio(
                session, "did_not_understand", prompt_text
            )
            return session, prompt_text, prompt_audio, False

        # Process based on current state
        next_state, response_data = await self._process_state(session, transcript)

        # Log state transition
        logger.info(
            "State transition",
            session_id=str(session_id),
            from_state=session.state.value if hasattr(session.state, 'value') else str(session.state),
            to_state=next_state.value if hasattr(next_state, 'value') else str(next_state),
            collected_data=response_data,
        )

        # Update session
        session.state = next_state
        session.last_activity_at = datetime.utcnow()

        if response_data:
            for key, value in response_data.items():
                session.set_collected_field(key, value)

        # Check for completion
        if next_state == ConversationState.COMPLETE:
            session.completed_at = datetime.utcnow()

            # Create customer-level job card from conversation
            job_card = await self._create_customer_level_job_card(session)

            await self.db.commit()

            prompt_text = get_prompt("thank_you")
            prompt_audio = await self._generate_prompt_audio(session, "thank_you", prompt_text)

            logger.info(
                "Conversation completed, job card created",
                session_id=str(session.id),
                job_card_id=str(job_card.id),
            )

            # Kick off auto-processing in background if photos were uploaded
            if job_card.status == JobCardStatus.AI_PROCESSING:
                asyncio.create_task(
                    auto_process_job_card(
                        job_card_id=job_card.id,
                        tenant_id=self.tenant_id,
                    )
                )
                logger.info(
                    "Auto-process background task started",
                    job_card_id=str(job_card.id),
                )

            return session, prompt_text, prompt_audio, True

        # Get next prompt
        prompt_key, prompt_text = await self._get_next_prompt(session)
        prompt_audio = await self._generate_prompt_audio(session, prompt_key, prompt_text)

        await self.db.commit()

        return session, prompt_text, prompt_audio, False

    async def skip_current_step(
        self,
        session_id: uuid.UUID,
    ) -> Tuple[ConversationSession, str, Optional[bytes], bool]:
        """
        Skip the current step (only for skippable states).

        Returns:
            Tuple of (session, prompt_text, prompt_audio_bytes, is_complete)
        """
        session = await self._get_session(session_id)
        if not session:
            raise ConversationError("Session not found")

        if session.state not in SKIPPABLE_STATES:
            raise ConversationError(f"Cannot skip state: {session.state}")

        # Move to next state
        next_state = STATE_TRANSITIONS.get(session.state)
        if not next_state:
            raise ConversationError("Invalid state transition")

        session.state = next_state
        session.last_activity_at = datetime.utcnow()

        # Get acknowledgment + next prompt
        ack_text = get_prompt("skip_acknowledged")
        prompt_key, prompt_text = await self._get_next_prompt(session)
        full_prompt = f"{ack_text} {prompt_text}"

        prompt_audio = await self._generate_prompt_audio(session, prompt_key, full_prompt)

        await self.db.commit()

        return session, full_prompt, prompt_audio, False

    async def get_session_status(
        self,
        session_id: uuid.UUID,
    ) -> Optional[Dict[str, Any]]:
        """Get the current status of a conversation session."""
        session = await self._get_session(session_id)
        if not session:
            return None

        return {
            "session_id": str(session.id),
            "state": session.state.value,
            "customer_type": session.customer_type.value,
            "is_complete": session.is_complete,
            "progress": PROGRESS_STEPS.get(session.state, 1),
            "total_steps": 6,
            "can_skip": session.state in SKIPPABLE_STATES,
            "collected_data": session.collected_data,
            "started_at": session.started_at.isoformat(),
            "last_activity_at": session.last_activity_at.isoformat(),
        }

    async def cancel_session(self, session_id: uuid.UUID) -> bool:
        """Cancel an active conversation session."""
        session = await self._get_session(session_id)
        if not session or session.is_complete:
            return False

        session.state = ConversationState.CANCELLED
        session.completed_at = datetime.utcnow()
        await self.db.commit()

        logger.info("Cancelled conversation", session_id=str(session_id))
        return True

    async def _get_session(self, session_id: uuid.UUID) -> Optional[ConversationSession]:
        """Get a session by ID."""
        result = await self.db.execute(
            select(ConversationSession).where(
                and_(
                    ConversationSession.id == session_id,
                    ConversationSession.tenant_id == self.tenant_id,
                )
            )
        )
        return result.scalar_one_or_none()

    async def _transcribe_audio(
        self,
        session: ConversationSession,
        audio_bytes: bytes,
    ) -> Optional[str]:
        """Transcribe audio and store segment."""
        try:
            transcript = await self.stt_service.transcribe(audio_bytes)

            # Store audio in MinIO
            audio_path = f"{self.tenant_id}/conversation/{session.id}/{session.state.value}_{uuid.uuid4()}.wav"
            await self.minio_service.upload_audio(audio_bytes, audio_path)

            # Add to audio segments
            session.add_audio_segment(
                state=session.state.value,
                audio_path=audio_path,
                transcript=transcript,
            )

            return transcript

        except Exception as e:
            logger.error("Transcription failed", error=str(e))
            return None

    async def _generate_prompt_audio(
        self,
        session: ConversationSession,
        prompt_key: str,
        prompt_text: str,
    ) -> Optional[bytes]:
        """Generate TTS audio for a prompt."""
        try:
            if not settings.TTS_ENABLED:
                return None

            audio_bytes = await self.tts_service.synthesize(prompt_text)

            # Cache the audio path (edge-tts produces MP3, not WAV)
            audio_path = f"{self.tenant_id}/tts/{session.id}/{prompt_key}.mp3"
            await self.minio_service.upload_audio(audio_bytes, audio_path)
            session.prompt_audio_cache[prompt_key] = audio_path

            return audio_bytes

        except Exception as e:
            logger.error("TTS generation failed", error=str(e))
            return None

    async def _process_state(
        self,
        session: ConversationSession,
        transcript: str,
    ) -> Tuple[ConversationState, Optional[Dict[str, Any]]]:
        """
        Process the response based on current state.

        Returns:
            Tuple of (next_state, collected_data_updates)
        """
        state = session.state
        transcript_lower = transcript.lower().strip()

        if state == ConversationState.ASK_PHONE:
            return await self._process_phone(session, transcript)

        elif state == ConversationState.ASK_NAME:
            # Extract just the name from responses like "My name is Raj Kumar" or "I am Raj"
            name = self._extract_name(transcript)
            return ConversationState.ASK_VEHICLE_REG, {"name": name}

        elif state == ConversationState.ASK_VEHICLE_REG:
            reg = self._extract_registration(transcript)
            # Skip ASK_VEHICLE_MAKE — Maruti-only system, auto-fill make
            return ConversationState.ASK_VEHICLE_MODEL, {"registration": reg, "vehicle_make": "Maruti Suzuki"}

        elif state == ConversationState.ASK_VEHICLE_MODEL:
            current_make = session.get_collected_field("vehicle_make") or ""
            model = self._extract_vehicle_model(transcript, current_make)
            return ConversationState.ASK_VEHICLE_YEAR, {"vehicle_model": model}

        elif state == ConversationState.ASK_VEHICLE_YEAR:
            year = self._extract_year(transcript)
            # Skip mileage — will be detected from odometer photo via VLM
            return ConversationState.ASK_PROBLEM, {"vehicle_year": year}

        elif state == ConversationState.CONFIRM_RETURNING:
            # Check for yes/no
            if self._is_affirmative(transcript_lower):
                return ConversationState.ASK_FEEDBACK, None
            else:
                return ConversationState.ASK_WHICH_VEHICLE, None

        elif state == ConversationState.ASK_WHICH_VEHICLE:
            # TODO: Match to user's vehicles
            return ConversationState.ASK_FEEDBACK, {"selected_vehicle": transcript}

        elif state == ConversationState.ASK_FEEDBACK:
            feedback = self._clean_complaint_text(transcript)
            return ConversationState.ASK_PROBLEM, {"feedback": feedback}

        elif state == ConversationState.ASK_PROBLEM:
            problem = self._clean_complaint_text(transcript)
            return ConversationState.ASK_PHOTOS, {"problem_description": problem}

        elif state == ConversationState.ASK_PHOTOS:
            # Photos are submitted via separate endpoint; any voice/text response
            # here means the customer is done or skipping — go straight to complete
            return ConversationState.COMPLETE, None

        # Default: stay in same state
        return state, None

    def _convert_number_words_to_digits(self, text: str) -> str:
        """Convert spoken number words to digits."""
        result = text.lower()

        # Handle compound numbers first (twenty-one, thirty-five, etc.)
        compound_patterns = {
            r'twenty[\s-]*': '2', r'thirty[\s-]*': '3', r'forty[\s-]*': '4',
            r'fifty[\s-]*': '5', r'sixty[\s-]*': '6', r'seventy[\s-]*': '7',
            r'eighty[\s-]*': '8', r'ninety[\s-]*': '9',
        }
        for pattern, digit in compound_patterns.items():
            result = re.sub(pattern, digit, result)

        # Single digit words - English
        word_to_digit = {
            'zero': '0', 'one': '1', 'two': '2', 'three': '3', 'four': '4',
            'five': '5', 'six': '6', 'seven': '7', 'eight': '8', 'nine': '9',
            'ten': '10', 'eleven': '11', 'twelve': '12',
            # Hindi number words (various transliterations)
            'shunya': '0', 'sunya': '0',
            'ek': '1', 'ak': '1',
            'do': '2', 'dho': '2',
            'teen': '3', 'tin': '3',
            'char': '4', 'chaar': '4',
            'paanch': '5', 'panch': '5', 'paach': '5',
            'chhe': '6', 'che': '6', 'chhah': '6', 'chah': '6',
            'saat': '7', 'sat': '7', 'saath': '7',
            'aath': '8', 'ath': '8', 'aath': '8',
            'nau': '9', 'nou': '9', 'no': '9',
            # Common variations
            'oh': '0', 'o': '0',
            # Double/triple patterns
            'double': '', 'triple': '',  # Remove these words
        }

        for word, digit in word_to_digit.items():
            result = re.sub(rf'\b{word}\b', digit, result)

        # Log for debugging
        logger.debug("Phone number conversion", original=text, converted=result)

        return result

    async def _process_phone(
        self,
        session: ConversationSession,
        transcript: str,
    ) -> Tuple[ConversationState, Optional[Dict[str, Any]]]:
        """
        Process phone number and lookup customer.

        Returns new customer or returning customer flow.
        """
        # Convert number words to digits first
        converted = self._convert_number_words_to_digits(transcript)

        # Extract phone number (remove non-digits)
        phone = re.sub(r'\D', '', converted)
        if len(phone) == 12 and phone.startswith('91'):
            phone = phone[2:]  # Remove country code

        # Handle common transcription issues
        if len(phone) == 11:
            # 11 digits - common transcription errors
            if phone.startswith('0'):
                # Leading 0 added by mistake
                phone = phone[1:]
            elif phone.startswith('91'):
                # Country code without full 12 digits
                phone = phone[2:] if len(phone[2:]) == 10 else phone
            else:
                # Try removing trailing 0 if it seems like a transcription error
                # This is a heuristic - may not always be correct
                logger.warning("11 digit phone detected, asking user to repeat", digits=phone)

        logger.info(
            "Phone extraction",
            original_transcript=transcript,
            converted=converted,
            extracted_digits=phone,
            digit_count=len(phone),
        )

        if len(phone) != 10:
            # Invalid phone, stay in ASK_PHONE
            return ConversationState.ASK_PHONE, {"phone_error": "invalid"}

        # Store phone
        session.set_collected_field("phone", phone)

        # Look up customer
        result = await self.db.execute(
            select(User).where(
                and_(
                    User.tenant_id == self.tenant_id,
                    User.phone == phone,
                )
            )
        )
        customer = result.scalar_one_or_none()

        if customer:
            # Returning customer
            session.customer_id = customer.id
            session.customer_type = CustomerType.RETURNING
            session.set_collected_field("name", customer.name or "Customer")

            # Load their vehicles by phone number
            vehicles = await self._get_customer_vehicles(phone)
            if vehicles:
                session.vehicle_id = vehicles[0].id
                session.set_collected_field("registration", vehicles[0].registration_no)
                session.set_collected_field("vehicle_make", vehicles[0].make)
                session.set_collected_field("vehicle_model", vehicles[0].model)

            # Load service history by phone number
            history = await self._get_service_history(phone)
            session.service_history_context = history

            return ConversationState.CONFIRM_RETURNING, None

        else:
            # New customer
            session.customer_type = CustomerType.NEW
            return ConversationState.ASK_NAME, None

    async def _get_customer_vehicles(self, customer_phone: str) -> list[Vehicle]:
        """Get vehicles for a customer by phone number."""
        result = await self.db.execute(
            select(Vehicle).where(
                and_(
                    Vehicle.tenant_id == self.tenant_id,
                    Vehicle.customer_phone == customer_phone,
                )
            )
        )
        return list(result.scalars().all())

    async def _get_service_history(self, customer_phone: str) -> Dict[str, Any]:
        """Get service history summary for a customer by phone number."""
        # Count job cards for vehicles owned by this customer
        result = await self.db.execute(
            select(JobCard).where(
                and_(
                    JobCard.tenant_id == self.tenant_id,
                    JobCard.vehicle_id.in_(
                        select(Vehicle.id).where(
                            and_(
                                Vehicle.tenant_id == self.tenant_id,
                                Vehicle.customer_phone == customer_phone,
                            )
                        )
                    ),
                )
            ).order_by(JobCard.created_at.desc()).limit(5)
        )
        job_cards = list(result.scalars().all())

        if not job_cards:
            return {
                "total_visits": 0,
                "last_visit_date": None,
                "previous_issues": [],
            }

        return {
            "total_visits": len(job_cards),
            "last_visit_date": job_cards[0].created_at.isoformat() if job_cards else None,
            "previous_issues": [jc.ai_summary for jc in job_cards if jc.ai_summary],
        }

    async def _get_next_prompt(
        self,
        session: ConversationSession,
    ) -> Tuple[str, str]:
        """Get the next prompt based on current state."""
        state = session.state

        if state == ConversationState.ASK_PHONE:
            # Check if there was a phone validation error
            if session.get_collected_field("phone_error") == "invalid":
                # Clear the error flag
                session.set_collected_field("phone_error", None)
                return "invalid_phone", get_prompt("invalid_phone")
            return "welcome", get_prompt("welcome")

        elif state == ConversationState.ASK_NAME:
            return "ask_name", get_prompt("ask_name")

        elif state == ConversationState.ASK_VEHICLE_REG:
            return "ask_vehicle_registration", get_prompt("ask_vehicle_registration")

        elif state == ConversationState.ASK_VEHICLE_MAKE:
            return "ask_vehicle_make", get_prompt("ask_vehicle_make")

        elif state == ConversationState.ASK_VEHICLE_MODEL:
            return "ask_vehicle_model", get_prompt("ask_vehicle_model")

        elif state == ConversationState.ASK_VEHICLE_YEAR:
            return "ask_vehicle_year", get_prompt("ask_vehicle_year")

        elif state == ConversationState.CONFIRM_RETURNING:
            name = session.get_collected_field("name") or "Customer"
            make = session.get_collected_field("vehicle_make") or ""
            model = session.get_collected_field("vehicle_model") or ""
            reg = session.get_collected_field("registration") or ""
            return "returning_customer_confirm", get_prompt(
                "returning_customer_confirm",
                customer_name=name,
                vehicle_make=make,
                vehicle_model=model,
                registration=reg,
            )

        elif state == ConversationState.ASK_WHICH_VEHICLE:
            return "returning_customer_different_vehicle", get_prompt("returning_customer_different_vehicle")

        elif state == ConversationState.ASK_FEEDBACK:
            history = session.service_history_context or {}
            last_visit = history.get("last_visit_date", "recently")
            return "ask_feedback", get_prompt("ask_feedback", service_date=last_visit)

        elif state == ConversationState.ASK_PROBLEM:
            return "ask_problem", get_prompt("ask_problem")

        elif state == ConversationState.ASK_PHOTOS:
            return "ask_photos", get_prompt("ask_photos")

        # Default
        return "did_not_understand", get_prompt("did_not_understand")

    def _build_summary(self, session: ConversationSession) -> str:
        """Build a summary of collected data for confirmation."""
        data = session.collected_data
        parts = []

        if data.get("name"):
            parts.append(f"Name: {data['name']}")

        vehicle_info = []
        if data.get("vehicle_make"):
            vehicle_info.append(data["vehicle_make"])
        if data.get("vehicle_model"):
            vehicle_info.append(data["vehicle_model"])
        if data.get("registration"):
            vehicle_info.append(f"({data['registration']})")
        if vehicle_info:
            parts.append(f"Vehicle: {' '.join(vehicle_info)}")

        if data.get("problem_description"):
            problem = data["problem_description"]
            if len(problem) > 100:
                problem = problem[:100] + "..."
            parts.append(f"Problem: {problem}")

        return ". ".join(parts)

    def _is_affirmative(self, text: str) -> bool:
        """Check if response is affirmative (yes, haan, theek, etc.)."""
        affirmative_words = [
            # English
            "yes", "yeah", "yep", "yup", "correct", "right", "ok", "okay", "sure", "fine",
            # Hindi/Hinglish variations
            "haan", "han", "ha", "haa", "ji", "ji haan", "theek", "thik", "theek hai",
            "sahi", "sahi hai", "bilkul", "zaroor", "haan ji", "yes ji",
        ]
        return any(word in text for word in affirmative_words)

    def _is_done(self, text: str) -> bool:
        """Check if user wants to finish (done, no more, bas, etc.)."""
        done_words = [
            "done", "no", "nope", "nothing", "that's it", "that's all",
            "bas", "nahi", "kuch nahi", "itna hi", "ho gaya",
        ]
        return any(word in text for word in done_words)

    def _extract_name(self, transcript: str) -> str:
        """
        Extract the actual name from phrases like:
        - "My name is Raj Kumar"
        - "I am Raj"
        - "This is Raj Kumar"
        - "Raj Kumar here"
        - "Raj Kumar"

        Returns just the name portion.
        """
        text = transcript.strip()

        # Common patterns to extract name from
        patterns = [
            # "My name is X" or "my name's X"
            r"(?:my\s+name\s+is|my\s+name's)\s+(.+)",
            # "I am X" or "I'm X"
            r"(?:i\s+am|i'm)\s+(.+)",
            # "This is X"
            r"this\s+is\s+(.+)",
            # "X here" or "X speaking"
            r"(.+?)\s+(?:here|speaking|this\s+side)$",
            # "Call me X"
            r"(?:call\s+me|you\s+can\s+call\s+me)\s+(.+)",
            # Hindi patterns: "Mera naam X hai"
            r"(?:mera\s+naam|mera\s+name)\s+(.+?)\s*(?:hai|he|h)?$",
            # "Ji, X" or "Ji X"
            r"^(?:ji,?\s*)(.+)$",
        ]

        text_lower = text.lower()

        for pattern in patterns:
            match = re.search(pattern, text_lower, re.IGNORECASE)
            if match:
                name = match.group(1).strip()
                # Clean up common trailing words
                name = re.sub(r'\s*(?:sir|madam|ji|sahab|sahib)$', '', name, flags=re.IGNORECASE)
                # Remove punctuation from end
                name = re.sub(r'[.,!?]+$', '', name).strip()
                # Title case the name
                if name:
                    return name.title()

        # No pattern matched - use the transcript as-is but clean it up
        # Remove common filler words at the start
        cleaned = re.sub(r'^(?:hello|hi|hey|yes|yeah|ok|okay|so|um|uh|well|actually|basically)\s*,?\s*', '', text, flags=re.IGNORECASE)
        # Remove trailing punctuation
        cleaned = re.sub(r'[.,!?]+$', '', cleaned).strip()

        if cleaned:
            return cleaned.title()

        return text.title()

    def _strip_speech_fillers(self, text: str) -> str:
        """
        Strip common speech filler phrases from transcripts.

        Removes patterns like "it is", "yeh hai", "my vehicle is", "ji", "sir"
        that customers naturally use when speaking but shouldn't be saved.
        """
        cleaned = text.strip()

        # Ordered from longest to shortest to avoid partial matches
        filler_patterns = [
            # English fillers (vehicle context)
            r"^(?:my\s+vehicle\s+(?:is|name\s+is))\s+",
            r"^(?:the\s+vehicle\s+is)\s+",
            r"^(?:vehicle\s+(?:is|name\s+is))\s+",
            r"^(?:my\s+car\s+(?:is|name\s+is))\s+",
            r"^(?:the\s+car\s+is)\s+",
            r"^(?:car\s+(?:is|name\s+is))\s+",
            r"^(?:it\s+is\s+a)\s+",
            r"^(?:it\s+is)\s+",
            r"^(?:it's\s+a)\s+",
            r"^(?:it's)\s+",
            r"^(?:this\s+is)\s+",
            r"^(?:that\s+is)\s+",
            r"^(?:i\s+have\s+a)\s+",
            r"^(?:i\s+have)\s+",
            # Hindi/Hinglish fillers
            r"^(?:yeh\s+hai)\s+",
            r"^(?:ye\s+hai)\s+",
            r"^(?:woh\s+hai)\s+",
            r"^(?:wo\s+hai)\s+",
            r"^(?:meri\s+gaadi\s+(?:hai|ka\s+naam\s+hai|ka\s+naam))\s+",
            r"^(?:mera\s+gaadi)\s+",
            r"^(?:gaadi\s+(?:hai|ka\s+naam))\s+",
            r"^(?:ji\s+(?:haan\s+)?)\s*",
            # Generic starters
            r"^(?:so\s+)",
            r"^(?:actually\s+)",
            r"^(?:basically\s+)",
            r"^(?:well\s+)",
            r"^(?:um+\s+)",
            r"^(?:uh+\s+)",
        ]

        for pattern in filler_patterns:
            cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE).strip()
            if not cleaned:
                # If stripping removed everything, return original
                return text.strip()

        # Strip trailing honorifics
        cleaned = re.sub(r'\s*(?:sir|madam|ji|sahab|sahib|bhai)$', '', cleaned, flags=re.IGNORECASE).strip()

        return cleaned if cleaned else text.strip()

    def _extract_registration(self, transcript: str) -> str:
        """
        Extract Indian vehicle registration number from speech.

        Handles: "it is MH 12 AB 1234", "MH12AB1234", "MH 12 AB 1234"
        Returns normalized format: "MH12AB1234"
        """
        cleaned = self._strip_speech_fillers(transcript)

        # Try to match Indian registration pattern (flexible spacing)
        # Format: SS-DD-SS-DDDD (state-district-series-number)
        reg_match = re.search(
            r'([A-Za-z]{2})\s*[-.]?\s*(\d{1,2})\s*[-.]?\s*([A-Za-z]{1,3})\s*[-.]?\s*(\d{1,4})',
            cleaned
        )
        if reg_match:
            return f"{reg_match.group(1).upper()}{reg_match.group(2)}{reg_match.group(3).upper()}{reg_match.group(4)}"

        # Fallback: just strip spaces and uppercase
        return re.sub(r'\s+', '', cleaned.upper())

    def _extract_vehicle_make(self, transcript: str) -> str:
        """
        Extract vehicle make from speech with fuzzy matching.

        Handles: "it is Maruti", "yeh hai hundai", "Hyundai ji"
        Returns canonical name like "Maruti Suzuki", "Hyundai"
        """
        cleaned = self._strip_speech_fillers(transcript).lower().strip()

        if not cleaned:
            return transcript.title()

        # 1. Exact alias lookup
        if cleaned in MAKE_ALIASES:
            return MAKE_ALIASES[cleaned]

        # 2. Check if any alias is a substring of the cleaned text
        for alias, canonical in sorted(MAKE_ALIASES.items(), key=lambda x: -len(x[0])):
            if alias in cleaned:
                return canonical

        # 3. Check if any known make name matches (case-insensitive)
        for make in KNOWN_MAKES:
            if make.lower() in cleaned or cleaned in make.lower():
                return make

        # 4. Fuzzy match against all aliases
        all_alias_keys = list(MAKE_ALIASES.keys())
        matches = get_close_matches(cleaned, all_alias_keys, n=1, cutoff=0.6)
        if matches:
            return MAKE_ALIASES[matches[0]]

        # 5. Fallback: title case
        return self._strip_speech_fillers(transcript).title()

    def _extract_vehicle_model(self, transcript: str, make: str = "") -> str:
        """
        Extract vehicle model from speech with fuzzy matching.

        Handles: "it is creata" -> "Creta", "yeh swift hai" -> "Swift"
        Uses the current make to narrow down model search.
        """
        cleaned = self._strip_speech_fillers(transcript).strip()

        if not cleaned:
            return transcript.title()

        cleaned_lower = cleaned.lower()

        # 1. Try models for current make first
        make_models = VEHICLE_MAKES_MODELS.get(make, [])
        for model in make_models:
            if model.lower() == cleaned_lower:
                return model

        # Substring match within make's models
        for model in make_models:
            if model.lower() in cleaned_lower or cleaned_lower in model.lower():
                return model

        # Fuzzy match within make's models
        if make_models:
            model_lower_map = {m.lower(): m for m in make_models}
            matches = get_close_matches(cleaned_lower, list(model_lower_map.keys()), n=1, cutoff=0.6)
            if matches:
                return model_lower_map[matches[0]]

        # 2. Fallback: search across ALL models
        for model in ALL_MODELS:
            if model.lower() == cleaned_lower:
                return model

        all_model_lower_map = {m.lower(): m for m in ALL_MODELS}
        matches = get_close_matches(cleaned_lower, list(all_model_lower_map.keys()), n=1, cutoff=0.6)
        if matches:
            return all_model_lower_map[matches[0]]

        # 3. Final fallback: title case
        return cleaned.title()

    def _extract_year(self, transcript: str) -> Optional[int]:
        """
        Extract vehicle year from speech.

        Handles: "2015 model", "it is 2015", "saal 2020"
        """
        cleaned = self._strip_speech_fillers(transcript)

        # Remove year-related words
        cleaned = re.sub(r'\b(?:model|year|saal|ka|ki|ke|hai)\b', '', cleaned, flags=re.IGNORECASE).strip()

        # Match 4-digit year
        year_match = re.search(r'\b(19|20)\d{2}\b', cleaned)
        return int(year_match.group()) if year_match else None

    def _extract_mileage(self, transcript: str) -> Optional[int]:
        """
        Extract vehicle mileage from speech.

        Handles: "25k", "25 thousand", "25 hazar", "1.5 lakh",
        "around 25000", "lagbhag 50,000"
        """
        cleaned = self._strip_speech_fillers(transcript).lower()

        # Remove approximation words
        cleaned = re.sub(
            r'\b(?:around|about|approximately|lagbhag|karib|kareeb|roughly)\b',
            '', cleaned, flags=re.IGNORECASE
        ).strip()

        # Remove unit words (km, kilometers, etc.)
        cleaned = re.sub(r'\b(?:km|kms|kilometers?|kilometres?|kilo)\b', '', cleaned, flags=re.IGNORECASE).strip()

        # Handle "X.Y lakh" or "X lakh"
        lakh_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:lakh|lac|lacs|lakhs)', cleaned)
        if lakh_match:
            return int(float(lakh_match.group(1)) * 100000)

        # Handle "Xk" or "X thousand" or "X hazar/hazaar"
        k_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:k|thousand|hazar|hazaar|hajar)', cleaned)
        if k_match:
            return int(float(k_match.group(1)) * 1000)

        # Handle plain number (with optional commas)
        cleaned_no_commas = cleaned.replace(',', '')
        num_match = re.search(r'\b(\d+)\b', cleaned_no_commas)
        return int(num_match.group()) if num_match else None

    def _clean_complaint_text(self, transcript: str) -> str:
        """
        Conservative cleanup for complaint/feedback/followup text.

        Only strips leading conversational starters and trailing honorifics.
        Preserves the actual complaint content.
        """
        cleaned = transcript.strip()

        # Strip leading conversational starters
        leading_patterns = [
            r"^(?:so\s+basically\s+)",
            r"^(?:the\s+(?:problem|issue|thing)\s+is\s+(?:that\s+)?)",
            r"^(?:actually\s+(?:the\s+)?(?:problem|issue)\s+is\s+(?:that\s+)?)",
            r"^(?:basically\s+)",
            r"^(?:well\s+)",
            r"^(?:so\s+)",
            r"^(?:um+\s+)",
            r"^(?:uh+\s+)",
            # Hindi
            r"^(?:ji\s+)",
            r"^(?:dekho\s+)",
            r"^(?:dekhiye\s+)",
            r"^(?:suniye\s+)",
            r"^(?:baat\s+yeh\s+hai\s+(?:ki\s+)?)",
            r"^(?:problem\s+yeh\s+hai\s+(?:ki\s+)?)",
        ]

        for pattern in leading_patterns:
            cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE).strip()

        # Strip trailing honorifics
        cleaned = re.sub(r'\s*(?:sir|madam|ji|sahab|sahib|bhai)$', '', cleaned, flags=re.IGNORECASE).strip()

        # Capitalize first letter
        if cleaned:
            cleaned = cleaned[0].upper() + cleaned[1:]

        return cleaned if cleaned else transcript.strip()

    async def _create_customer_level_job_card(
        self,
        session: ConversationSession,
    ) -> JobCard:
        """
        Create a customer-level job card from a completed conversation session.

        This captures all raw customer input without any AI processing.
        The job card will be promoted to dealer-level when the dealer
        clicks "Process with AI".
        """
        data = session.collected_data

        # Build the raw customer complaint from voice transcription
        raw_complaint = data.get("problem_description", "")

        # Determine if customer uploaded photos
        photo_urls = data.get("photo_urls", [])
        has_photos = len(photo_urls) > 0

        # Build media_file_paths from conversation photos
        media_file_paths = None
        if has_photos:
            media_file_paths = [
                {
                    "path": url,
                    "type": "image",
                    "content_type": "image/jpeg",
                    "source": "customer_conversation",
                }
                for url in photo_urls
            ]

        # Determine input type based on what was collected
        input_type = InputType.MULTIMODAL if has_photos else InputType.AUDIO

        # If photos exist, auto-process; otherwise standard customer submitted
        initial_status = JobCardStatus.AI_PROCESSING if has_photos else JobCardStatus.CUSTOMER_SUBMITTED

        # Create the customer-level job card
        job_card = JobCard(
            tenant_id=self.tenant_id,
            level=JobCardLevel.CUSTOMER,
            status=initial_status,

            # Link to conversation session
            conversation_session_id=session.id,

            # Customer details (collected from voice)
            customer_name=data.get("name"),
            customer_phone=data.get("phone"),
            customer_type_collected=session.customer_type.value if session.customer_type else None,

            # Vehicle details (collected from voice - especially for new customers)
            vehicle_registration_collected=data.get("registration"),
            vehicle_make_collected=data.get("vehicle_make"),
            vehicle_model_collected=data.get("vehicle_model"),
            vehicle_year_collected=data.get("vehicle_year"),
            vehicle_mileage_collected=data.get("mileage"),

            # Link to existing records if available
            customer_id=session.customer_id,
            vehicle_id=session.vehicle_id,

            # Raw customer complaint (exact voice transcription - unprocessed)
            raw_customer_complaint=raw_complaint,

            # Feedback from returning customer
            customer_feedback=data.get("feedback"),

            # Service history context (for returning customers)
            service_history_context=session.service_history_context,

            # Customer-uploaded photos
            media_file_paths=media_file_paths,

            # Processing timestamps (if auto-processing)
            processing_started_at=datetime.utcnow() if has_photos else None,

            # Timestamps
            customer_arrived_at=session.started_at,
            conversation_completed_at=session.completed_at,

            # Input metadata
            input_type=input_type,
            created_by_type=CreatedByType.CUSTOMER,
        )

        self.db.add(job_card)
        await self.db.flush()  # Get the ID without committing

        # Update session with job card reference
        session.resulting_job_card_id = job_card.id

        logger.info(
            "Created customer-level job card",
            job_card_id=str(job_card.id),
            session_id=str(session.id),
            customer_phone=data.get("phone"),
            has_photos=has_photos,
            status=initial_status.value,
        )

        return job_card


def get_conversation_service(db: AsyncSession, tenant_id: uuid.UUID) -> ConversationService:
    """Factory function to get a conversation service instance."""
    return ConversationService(db, tenant_id)


# =============================================================================
# Background Auto-Process Pipeline
# =============================================================================

async def auto_process_job_card(
    job_card_id: uuid.UUID,
    tenant_id: uuid.UUID,
) -> None:
    """
    Background task: auto-process a job card after customer conversation completes.

    Pipeline:
    1. Run VLM on vehicle photos → damage detection → body marks
    2. Run VLM on fuel meter photo → fuel level
    3. Generate conditioning notes + condition summary
    4. Run AI selections + summary (process_customer_to_dealer)
    5. Set status to DEALER_REVIEW

    This runs in a background asyncio task with its own DB session.
    """
    from app.core.database import async_session_maker
    from app.services.vlm_service import VLMService, VisualAnalysis
    from app.services.body_diagram_service import (
        resolve_marks_from_vlm,
        generate_notes_from_vlm,
        generate_condition_summary,
    )
    from app.services.dealer_jobcard_service import DealerJobCardService
    from minio import Minio
    from sqlalchemy import select as sa_select
    from sqlalchemy.orm import selectinload

    logger.info("Auto-process pipeline started", job_card_id=str(job_card_id))

    async with async_session_maker() as db:
        try:
            # Load the job card
            result = await db.execute(
                sa_select(JobCard)
                .options(selectinload(JobCard.vehicle))
                .where(JobCard.id == job_card_id)
            )
            job_card = result.scalar_one_or_none()

            if not job_card:
                logger.error("Auto-process: job card not found", job_card_id=str(job_card_id))
                return

            if job_card.status != JobCardStatus.AI_PROCESSING:
                logger.warning(
                    "Auto-process: unexpected status",
                    job_card_id=str(job_card_id),
                    status=job_card.status.value,
                )
                return

            # ─────────────────────────────────────────────────────────────────
            # STEP 1: Download photos from MinIO
            # ─────────────────────────────────────────────────────────────────
            minio_client = Minio(
                settings.MINIO_ENDPOINT,
                access_key=settings.MINIO_ACCESS_KEY,
                secret_key=settings.MINIO_SECRET_KEY,
                secure=settings.MINIO_SECURE,
            )
            media_bucket = settings.MINIO_BUCKET  # conversation photos are in audio-files bucket

            vehicle_images = []  # For VLM damage analysis
            fuel_meter_image = None  # For fuel level detection
            odometer_image = None  # For mileage detection

            if job_card.media_file_paths:
                for media in job_card.media_file_paths:
                    file_path = media.get("path", "")
                    content_type = media.get("content_type", "image/jpeg")

                    if not file_path:
                        continue

                    try:
                        response = minio_client.get_object(media_bucket, file_path)
                        image_bytes = response.read()
                        response.close()
                        response.release_conn()

                        image_data = {
                            "content": image_bytes,
                            "content_type": content_type,
                        }

                        # Detect special photos by filename convention
                        file_lower = file_path.lower()
                        if "fuel" in file_lower or "meter" in file_lower:
                            fuel_meter_image = image_data
                        elif "odometer" in file_lower or "odo" in file_lower or "mileage" in file_lower:
                            odometer_image = image_data
                        else:
                            vehicle_images.append(image_data)

                    except Exception as e:
                        logger.warning(
                            "Auto-process: failed to download photo",
                            path=file_path,
                            error=str(e),
                        )

            logger.info(
                "Auto-process: photos loaded",
                job_card_id=str(job_card_id),
                vehicle_images=len(vehicle_images),
                has_fuel_meter=fuel_meter_image is not None,
                has_odometer=odometer_image is not None,
            )

            # ─────────────────────────────────────────────────────────────────
            # STEP 2: Run VLM damage analysis on vehicle photos
            # ─────────────────────────────────────────────────────────────────
            vlm_analysis = None
            body_marks = []
            auto_notes = {"exterior_notes": "", "interior_notes": ""}
            condition_summary = ""

            if vehicle_images and settings.VLM_ENABLED:
                try:
                    vehicle_info = {
                        "make": job_card.vehicle_make_collected or "Unknown",
                        "model": job_card.vehicle_model_collected or "Unknown",
                        "year": job_card.vehicle_year_collected or "Unknown",
                        "mileage": job_card.vehicle_mileage_collected or "Unknown",
                    }

                    vlm_service = VLMService()
                    loop = asyncio.get_event_loop()
                    vlm_analysis = await loop.run_in_executor(
                        None,
                        lambda: vlm_service.analyze_images(
                            images=vehicle_images,
                            vehicle_info=vehicle_info,
                            complaint_context=job_card.raw_customer_complaint or "",
                            job_card_id=job_card.id,
                        ),
                    )

                    if vlm_analysis:
                        # Map VLM damage to body marks
                        body_marks = resolve_marks_from_vlm(vlm_analysis)

                        # Generate conditioning notes
                        auto_notes = generate_notes_from_vlm(vlm_analysis)

                        # Generate condition summary (LLM call)
                        condition_summary = await generate_condition_summary(
                            marks=body_marks,
                            vehicle_info=vehicle_info,
                        )

                        # Store VLM analysis on job card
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

                        logger.info(
                            "Auto-process: VLM analysis complete",
                            job_card_id=str(job_card_id),
                            damage_count=len(vlm_analysis.damage_descriptions),
                            body_marks=len(body_marks),
                        )

                except Exception as e:
                    logger.error(
                        "Auto-process: VLM analysis failed",
                        job_card_id=str(job_card_id),
                        error=str(e),
                    )

            # ─────────────────────────────────────────────────────────────────
            # STEP 3: Run VLM fuel level detection
            # ─────────────────────────────────────────────────────────────────
            fuel_level = None
            if fuel_meter_image and settings.VLM_ENABLED:
                try:
                    vlm_service = VLMService()
                    loop = asyncio.get_event_loop()
                    fuel_level_str = await loop.run_in_executor(
                        None,
                        lambda: vlm_service.detect_fuel_level(fuel_meter_image),
                    )

                    from app.models.job_card import FuelLevel
                    try:
                        fuel_level = FuelLevel(fuel_level_str)
                    except ValueError:
                        fuel_level = FuelLevel.HALF  # default

                    logger.info(
                        "Auto-process: fuel level detected",
                        job_card_id=str(job_card_id),
                        fuel_level=fuel_level_str,
                    )
                except Exception as e:
                    logger.error(
                        "Auto-process: fuel level detection failed",
                        job_card_id=str(job_card_id),
                        error=str(e),
                    )

            # ─────────────────────────────────────────────────────────────────
            # STEP 3b: Run VLM odometer mileage detection
            # ─────────────────────────────────────────────────────────────────
            detected_mileage = None
            if odometer_image and settings.VLM_ENABLED:
                try:
                    vlm_service = VLMService()
                    loop = asyncio.get_event_loop()
                    detected_mileage = await loop.run_in_executor(
                        None,
                        lambda: vlm_service.detect_odometer_mileage(odometer_image),
                    )

                    if detected_mileage:
                        job_card.vehicle_mileage_collected = detected_mileage
                        logger.info(
                            "Auto-process: odometer mileage detected",
                            job_card_id=str(job_card_id),
                            mileage=detected_mileage,
                        )
                except Exception as e:
                    logger.error(
                        "Auto-process: odometer detection failed",
                        job_card_id=str(job_card_id),
                        error=str(e),
                    )

            # ─────────────────────────────────────────────────────────────────
            # STEP 4: Store pre-service condition on job card
            # ─────────────────────────────────────────────────────────────────
            if fuel_level:
                job_card.fuel_level_at_arrival = fuel_level

            pre_service_condition = {
                "body_marks": body_marks,
                "exterior_notes": auto_notes.get("exterior_notes", ""),
                "interior_notes": auto_notes.get("interior_notes", ""),
                "condition_summary": condition_summary,
                "photos": [m.get("path", "") for m in (job_card.media_file_paths or [])],
                "auto_processed": True,
            }
            job_card.pre_service_condition = pre_service_condition

            await db.commit()

            logger.info(
                "Auto-process: pre-service condition stored",
                job_card_id=str(job_card_id),
                body_marks=len(body_marks),
                fuel_level=fuel_level.value if fuel_level else None,
            )

            # ─────────────────────────────────────────────────────────────────
            # STEP 5: Run dealer-level AI processing (selections + summary)
            # ─────────────────────────────────────────────────────────────────
            try:
                dealer_service = DealerJobCardService(db)
                await dealer_service.process_customer_to_dealer(job_card_id=job_card.id)

                logger.info(
                    "Auto-process: dealer processing complete",
                    job_card_id=str(job_card_id),
                )
            except Exception as e:
                logger.error(
                    "Auto-process: dealer processing failed, setting DEALER_REVIEW anyway",
                    job_card_id=str(job_card_id),
                    error=str(e),
                )
                # Even if AI processing fails, move to DEALER_REVIEW
                # so dealer can manually fill in the data
                job_card.level = JobCardLevel.DEALER
                job_card.status = JobCardStatus.DEALER_REVIEW
                job_card.processing_completed_at = datetime.utcnow()
                job_card.processing_error = str(e)
                await db.commit()

            # Mark processing complete
            result = await db.execute(
                sa_select(JobCard).where(JobCard.id == job_card_id)
            )
            job_card = result.scalar_one_or_none()
            if job_card:
                job_card.processing_completed_at = datetime.utcnow()
                await db.commit()

            logger.info(
                "Auto-process pipeline completed successfully",
                job_card_id=str(job_card_id),
            )

        except Exception as e:
            logger.error(
                "Auto-process pipeline failed",
                job_card_id=str(job_card_id),
                error=str(e),
            )
            # Try to set error state
            try:
                result = await db.execute(
                    sa_select(JobCard).where(JobCard.id == job_card_id)
                )
                job_card = result.scalar_one_or_none()
                if job_card:
                    job_card.level = JobCardLevel.DEALER
                    job_card.status = JobCardStatus.DEALER_REVIEW
                    job_card.processing_completed_at = datetime.utcnow()
                    job_card.processing_error = f"Auto-process failed: {str(e)}"
                    await db.commit()
            except Exception:
                logger.error("Auto-process: failed to set error state")
