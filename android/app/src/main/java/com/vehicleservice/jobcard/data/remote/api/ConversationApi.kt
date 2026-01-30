package com.vehicleservice.jobcard.data.remote.api

import com.vehicleservice.jobcard.data.remote.dto.*
import okhttp3.MultipartBody
import okhttp3.RequestBody
import retrofit2.Response
import retrofit2.http.*

interface ConversationApi {

    /**
     * Start a new AI intake conversation (customer-facing, no auth required).
     */
    @POST("conversation/customer/start")
    suspend fun startConversation(
        @Body request: ConversationStartRequest = ConversationStartRequest()
    ): Response<ConversationStartResponse>

    /**
     * Submit voice response to the current prompt.
     */
    @Multipart
    @POST("conversation/customer/{sessionId}/respond")
    suspend fun submitVoiceResponse(
        @Path("sessionId") sessionId: String,
        @Part audio: MultipartBody.Part
    ): Response<ConversationResponse>

    /**
     * Submit text response as backup (when voice fails).
     */
    @Multipart
    @POST("conversation/customer/{sessionId}/respond")
    suspend fun submitTextResponse(
        @Path("sessionId") sessionId: String,
        @Part("text_input") textInput: RequestBody
    ): Response<ConversationResponse>

    /**
     * Skip the current optional step (feedback, followup).
     */
    @POST("conversation/{sessionId}/skip")
    suspend fun skipCurrentStep(
        @Path("sessionId") sessionId: String
    ): Response<ConversationResponse>

    /**
     * Get current conversation status.
     */
    @GET("conversation/{sessionId}/status")
    suspend fun getStatus(
        @Path("sessionId") sessionId: String
    ): Response<ConversationStatusResponse>

    /**
     * Complete the conversation and create job card.
     */
    @POST("conversation/{sessionId}/complete")
    suspend fun complete(
        @Path("sessionId") sessionId: String
    ): Response<ConversationCompleteResponse>

    /**
     * Cancel an active conversation.
     */
    @POST("conversation/{sessionId}/cancel")
    suspend fun cancel(
        @Path("sessionId") sessionId: String
    ): Response<Unit>
}
