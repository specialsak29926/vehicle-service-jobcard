"""
Conversation Service - Manages the AI intake conversation flow.

Implements a state machine that guides customers through:
1. Phone number identification
2. New customer: collect name, vehicle info
3. Returning customer: confirm vehicle, optional feedback
4. Problem description
5. Confirmation and job card creation
"""

import re
import uuid
import structlog
from datetime import datetime, timedelta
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
    ConversationState.ASK_VEHICLE_REG: ConversationState.ASK_VEHICLE_MAKE,
    ConversationState.ASK_VEHICLE_MAKE: ConversationState.ASK_VEHICLE_MODEL,
    ConversationState.ASK_VEHICLE_MODEL: ConversationState.ASK_VEHICLE_YEAR,
    ConversationState.ASK_VEHICLE_YEAR: ConversationState.ASK_VEHICLE_MILEAGE,
    ConversationState.ASK_VEHICLE_MILEAGE: ConversationState.ASK_PROBLEM,

    # Returning customer flow
    ConversationState.CONFIRM_RETURNING: ConversationState.ASK_FEEDBACK,  # or ASK_PROBLEM if single vehicle
    ConversationState.ASK_WHICH_VEHICLE: ConversationState.ASK_FEEDBACK,
    ConversationState.ASK_FEEDBACK: ConversationState.ASK_PROBLEM,

    # Problem collection
    ConversationState.ASK_PROBLEM: ConversationState.ASK_FOLLOWUP,
    ConversationState.ASK_FOLLOWUP: ConversationState.CONFIRM_SUMMARY,

    # Confirmation
    ConversationState.CONFIRM_SUMMARY: ConversationState.COMPLETE,
    ConversationState.ASK_CORRECTION: ConversationState.CONFIRM_SUMMARY,
}

# States that can be skipped
SKIPPABLE_STATES = {
    ConversationState.ASK_FEEDBACK,
    ConversationState.ASK_FOLLOWUP,
    ConversationState.ASK_VEHICLE_YEAR,
    ConversationState.ASK_VEHICLE_MILEAGE,
}

# Progress steps (for UI progress indicator)
PROGRESS_STEPS = {
    ConversationState.WELCOME: 1,
    ConversationState.ASK_PHONE: 1,
    ConversationState.LOOKUP_CUSTOMER: 1,
    ConversationState.ASK_NAME: 2,
    ConversationState.ASK_VEHICLE_REG: 2,
    ConversationState.ASK_VEHICLE_MAKE: 2,
    ConversationState.ASK_VEHICLE_MODEL: 2,
    ConversationState.ASK_VEHICLE_YEAR: 3,
    ConversationState.ASK_VEHICLE_MILEAGE: 3,
    ConversationState.CONFIRM_RETURNING: 2,
    ConversationState.ASK_WHICH_VEHICLE: 2,
    ConversationState.ASK_FEEDBACK: 3,
    ConversationState.ASK_PROBLEM: 4,
    ConversationState.ASK_FOLLOWUP: 5,
    ConversationState.CONFIRM_SUMMARY: 6,
    ConversationState.ASK_CORRECTION: 6,
    ConversationState.COMPLETE: 6,
}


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
            # Normalize registration number
            reg = re.sub(r'\s+', '', transcript.upper())
            return ConversationState.ASK_VEHICLE_MAKE, {"registration": reg}

        elif state == ConversationState.ASK_VEHICLE_MAKE:
            return ConversationState.ASK_VEHICLE_MODEL, {"vehicle_make": transcript.title()}

        elif state == ConversationState.ASK_VEHICLE_MODEL:
            return ConversationState.ASK_VEHICLE_YEAR, {"vehicle_model": transcript.title()}

        elif state == ConversationState.ASK_VEHICLE_YEAR:
            # Extract year from response
            year_match = re.search(r'\b(19|20)\d{2}\b', transcript)
            year = int(year_match.group()) if year_match else None
            return ConversationState.ASK_VEHICLE_MILEAGE, {"vehicle_year": year}

        elif state == ConversationState.ASK_VEHICLE_MILEAGE:
            # Extract mileage number
            mileage_match = re.search(r'\b(\d+)\b', transcript.replace(',', ''))
            mileage = int(mileage_match.group()) if mileage_match else None
            return ConversationState.ASK_PROBLEM, {"mileage": mileage}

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
            return ConversationState.ASK_PROBLEM, {"feedback": transcript}

        elif state == ConversationState.ASK_PROBLEM:
            return ConversationState.ASK_FOLLOWUP, {"problem_description": transcript}

        elif state == ConversationState.ASK_FOLLOWUP:
            # Check if user wants to skip
            if self._is_done(transcript_lower):
                return ConversationState.CONFIRM_SUMMARY, None
            return ConversationState.CONFIRM_SUMMARY, {"followup_details": transcript}

        elif state == ConversationState.CONFIRM_SUMMARY:
            if self._is_affirmative(transcript_lower):
                return ConversationState.COMPLETE, None
            else:
                return ConversationState.ASK_CORRECTION, None

        elif state == ConversationState.ASK_CORRECTION:
            return ConversationState.CONFIRM_SUMMARY, {"correction": transcript}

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

        elif state == ConversationState.ASK_VEHICLE_MILEAGE:
            return "ask_vehicle_mileage", get_prompt("ask_vehicle_mileage")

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

        elif state == ConversationState.ASK_FOLLOWUP:
            return "ask_followup", get_prompt("ask_followup")

        elif state == ConversationState.CONFIRM_SUMMARY:
            summary = self._build_summary(session)
            return "confirm_summary", get_prompt("confirm_summary", summary=summary)

        elif state == ConversationState.ASK_CORRECTION:
            return "confirm_correction", get_prompt("confirm_correction")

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
        if data.get("followup_details"):
            raw_complaint += f"\n\nAdditional details: {data['followup_details']}"
        if data.get("correction"):
            raw_complaint += f"\n\nCorrection: {data['correction']}"

        # Create the customer-level job card
        job_card = JobCard(
            tenant_id=self.tenant_id,
            level=JobCardLevel.CUSTOMER,
            status=JobCardStatus.CUSTOMER_SUBMITTED,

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

            # Timestamps
            customer_arrived_at=session.started_at,
            conversation_completed_at=session.completed_at,

            # Input metadata
            input_type=InputType.AUDIO,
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
        )

        return job_card


def get_conversation_service(db: AsyncSession, tenant_id: uuid.UUID) -> ConversationService:
    """Factory function to get a conversation service instance."""
    return ConversationService(db, tenant_id)
