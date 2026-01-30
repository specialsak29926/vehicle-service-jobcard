package com.vehicleservice.jobcard.core

object Constants {
    const val CONNECT_TIMEOUT = 60L  // Increased for TTS generation
    const val READ_TIMEOUT = 60L     // Increased for TTS generation
    const val WRITE_TIMEOUT = 60L    // Increased for audio upload

    const val SESSION_TOKEN_KEY = "session_token"
    const val USER_ID_KEY = "user_id"

    const val OTP_LENGTH = 6
    const val PHONE_LENGTH = 10

    const val DEV_OTP = "123456"
}
