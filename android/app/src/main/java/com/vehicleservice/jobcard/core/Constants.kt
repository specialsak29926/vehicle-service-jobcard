package com.vehicleservice.jobcard.core

object Constants {
    const val CONNECT_TIMEOUT = 30L
    const val READ_TIMEOUT = 120L    // STT (Whisper) + TTS can take 60-90s on CPU
    const val WRITE_TIMEOUT = 120L   // Audio upload can be large

    const val SESSION_TOKEN_KEY = "session_token"
    const val USER_ID_KEY = "user_id"

    const val OTP_LENGTH = 6
    const val PHONE_LENGTH = 10
}
