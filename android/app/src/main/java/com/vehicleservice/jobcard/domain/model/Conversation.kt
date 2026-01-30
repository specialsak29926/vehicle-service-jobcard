package com.vehicleservice.jobcard.domain.model

data class ConversationSession(
    val sessionId: String,
    val state: String,
    val promptText: String,
    val promptAudioUrl: String?,
    val promptAudioBase64: String? = null,  // Base64 encoded audio (faster playback)
    val isComplete: Boolean = false,
    val progress: Int = 1,
    val totalSteps: Int = 5,
    val canSkip: Boolean = false,
    val collectedData: Map<String, Any>? = null,
    val customerType: String? = null
)

data class ConversationComplete(
    val sessionId: String,
    val jobCardId: String,
    val jobCardNumber: String?,
    val message: String
)

data class ConversationStatus(
    val sessionId: String,
    val state: String,
    val customerType: String,
    val isComplete: Boolean,
    val progress: Int,
    val totalSteps: Int,
    val canSkip: Boolean,
    val collectedData: Map<String, Any>,
    val startedAt: String,
    val lastActivityAt: String
)

data class ProcessingStatus(
    val status: String,
    val progressMessage: String,
    val jobCardId: String?,
    val isComplete: Boolean,
    val hasError: Boolean = false,
    val errorMessage: String? = null
)
