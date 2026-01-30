package com.vehicleservice.jobcard.data.mapper

import com.vehicleservice.jobcard.data.remote.dto.ConversationCompleteResponse
import com.vehicleservice.jobcard.data.remote.dto.ConversationResponse
import com.vehicleservice.jobcard.data.remote.dto.ConversationStartResponse
import com.vehicleservice.jobcard.data.remote.dto.ConversationStatusResponse
import com.vehicleservice.jobcard.data.remote.dto.ProcessingStatusResponse
import com.vehicleservice.jobcard.domain.model.ConversationComplete
import com.vehicleservice.jobcard.domain.model.ConversationSession
import com.vehicleservice.jobcard.domain.model.ConversationStatus
import com.vehicleservice.jobcard.domain.model.ProcessingStatus

fun ConversationStartResponse.toDomain(): ConversationSession {
    return ConversationSession(
        sessionId = sessionId,
        state = state,
        promptText = promptText,
        promptAudioUrl = promptAudioUrl,
        promptAudioBase64 = promptAudioBase64,
        isComplete = false,
        progress = progress,
        totalSteps = totalSteps,
        canSkip = canSkip,
        collectedData = null,
        customerType = null
    )
}

fun ConversationResponse.toDomain(): ConversationSession {
    return ConversationSession(
        sessionId = sessionId,
        state = state,
        promptText = promptText,
        promptAudioUrl = promptAudioUrl,
        promptAudioBase64 = promptAudioBase64,
        isComplete = isComplete,
        progress = progress,
        totalSteps = totalSteps,
        canSkip = canSkip,
        collectedData = collectedData,
        customerType = customerType
    )
}

fun ConversationStatusResponse.toDomain(): ConversationStatus {
    return ConversationStatus(
        sessionId = sessionId,
        state = state,
        customerType = customerType,
        isComplete = isComplete,
        progress = progress,
        totalSteps = totalSteps,
        canSkip = canSkip,
        collectedData = collectedData,
        startedAt = startedAt,
        lastActivityAt = lastActivityAt
    )
}

fun ConversationCompleteResponse.toDomain(): ConversationComplete {
    return ConversationComplete(
        sessionId = sessionId,
        jobCardId = jobCardId,
        jobCardNumber = jobCardNumber,
        message = message
    )
}

fun ProcessingStatusResponse.toDomain(): ProcessingStatus {
    return ProcessingStatus(
        status = status,
        progressMessage = progressMessage,
        jobCardId = jobCardId,
        isComplete = isComplete,
        hasError = hasError ?: false,
        errorMessage = errorMessage
    )
}
