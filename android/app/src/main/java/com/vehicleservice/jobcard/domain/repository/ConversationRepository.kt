package com.vehicleservice.jobcard.domain.repository

import com.vehicleservice.jobcard.core.Resource
import com.vehicleservice.jobcard.domain.model.ConversationComplete
import com.vehicleservice.jobcard.domain.model.ConversationSession
import com.vehicleservice.jobcard.domain.model.ConversationStatus
import com.vehicleservice.jobcard.domain.model.ProcessingStatus
import java.io.File

interface ConversationRepository {
    /**
     * Start a new AI intake conversation.
     */
    suspend fun startConversation(): Resource<ConversationSession>

    /**
     * Submit voice response to the current prompt.
     */
    suspend fun submitVoiceResponse(sessionId: String, audioFile: File): Resource<ConversationSession>

    /**
     * Submit text response as backup.
     */
    suspend fun submitTextResponse(sessionId: String, text: String): Resource<ConversationSession>

    /**
     * Skip the current optional step.
     */
    suspend fun skipCurrentStep(sessionId: String): Resource<ConversationSession>

    /**
     * Get current conversation status.
     */
    suspend fun getStatus(sessionId: String): Resource<ConversationStatus>

    /**
     * Complete the conversation and create job card.
     */
    suspend fun complete(sessionId: String): Resource<ConversationComplete>

    /**
     * Submit vehicle photos during ASK_PHOTOS state.
     */
    suspend fun submitPhotos(sessionId: String, photos: List<File>): Resource<ConversationSession>

    /**
     * Poll processing status after conversation completes.
     */
    suspend fun getProcessingStatus(sessionId: String): Resource<ProcessingStatus>

    /**
     * Cancel an active conversation.
     */
    suspend fun cancel(sessionId: String): Resource<Unit>
}
