package com.vehicleservice.jobcard.data.remote.dto

import com.google.gson.annotations.SerializedName

data class ConversationStartRequest(
    @SerializedName("device_type")
    val deviceType: String? = "phone",
    val channel: String? = "customer_app"
)

data class ConversationStartResponse(
    @SerializedName("session_id")
    val sessionId: String,
    val state: String,
    @SerializedName("prompt_text")
    val promptText: String,
    @SerializedName("prompt_audio_url")
    val promptAudioUrl: String?,
    @SerializedName("prompt_audio_base64")
    val promptAudioBase64: String?,  // Base64 encoded MP3 audio
    val progress: Int,
    @SerializedName("total_steps")
    val totalSteps: Int,
    @SerializedName("can_skip")
    val canSkip: Boolean
)

data class ConversationResponse(
    @SerializedName("session_id")
    val sessionId: String,
    val state: String,
    @SerializedName("prompt_text")
    val promptText: String,
    @SerializedName("prompt_audio_url")
    val promptAudioUrl: String?,
    @SerializedName("prompt_audio_base64")
    val promptAudioBase64: String?,  // Base64 encoded MP3 audio
    @SerializedName("is_complete")
    val isComplete: Boolean,
    val progress: Int,
    @SerializedName("total_steps")
    val totalSteps: Int,
    @SerializedName("can_skip")
    val canSkip: Boolean,
    @SerializedName("collected_data")
    val collectedData: Map<String, Any>?,
    @SerializedName("customer_type")
    val customerType: String?
)

data class ConversationStatusResponse(
    @SerializedName("session_id")
    val sessionId: String,
    val state: String,
    @SerializedName("customer_type")
    val customerType: String,
    @SerializedName("is_complete")
    val isComplete: Boolean,
    val progress: Int,
    @SerializedName("total_steps")
    val totalSteps: Int,
    @SerializedName("can_skip")
    val canSkip: Boolean,
    @SerializedName("collected_data")
    val collectedData: Map<String, Any>,
    @SerializedName("started_at")
    val startedAt: String,
    @SerializedName("last_activity_at")
    val lastActivityAt: String
)

data class ConversationCompleteResponse(
    @SerializedName("session_id")
    val sessionId: String,
    @SerializedName("job_card_id")
    val jobCardId: String,
    @SerializedName("job_card_number")
    val jobCardNumber: String?,
    val message: String
)

data class ConversationTextRequest(
    @SerializedName("text_input")
    val textInput: String
)

data class ProcessingStatusResponse(
    val status: String,
    @SerializedName("progress_message")
    val progressMessage: String,
    @SerializedName("job_card_id")
    val jobCardId: String?,
    @SerializedName("is_complete")
    val isComplete: Boolean,
    @SerializedName("has_error")
    val hasError: Boolean? = false,
    @SerializedName("error_message")
    val errorMessage: String? = null
)
