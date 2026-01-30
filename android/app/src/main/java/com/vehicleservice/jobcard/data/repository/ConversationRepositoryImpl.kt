package com.vehicleservice.jobcard.data.repository

import com.vehicleservice.jobcard.core.Resource
import com.vehicleservice.jobcard.data.mapper.toDomain
import com.vehicleservice.jobcard.data.remote.api.ConversationApi
import com.vehicleservice.jobcard.data.remote.dto.ConversationStartRequest
import com.vehicleservice.jobcard.domain.model.ConversationComplete
import com.vehicleservice.jobcard.domain.model.ConversationSession
import com.vehicleservice.jobcard.domain.model.ConversationStatus
import com.vehicleservice.jobcard.domain.model.ProcessingStatus
import com.vehicleservice.jobcard.domain.repository.ConversationRepository
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.MultipartBody
import okhttp3.RequestBody.Companion.asRequestBody
import okhttp3.RequestBody.Companion.toRequestBody
import java.io.File
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class ConversationRepositoryImpl @Inject constructor(
    private val conversationApi: ConversationApi
) : ConversationRepository {

    override suspend fun startConversation(): Resource<ConversationSession> {
        return try {
            val request = ConversationStartRequest(
                deviceType = "phone",
                channel = "customer_app"
            )
            val response = conversationApi.startConversation(request)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to start conversation", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun submitVoiceResponse(sessionId: String, audioFile: File): Resource<ConversationSession> {
        return try {
            val audioBody = MultipartBody.Part.createFormData(
                "audio",
                audioFile.name,
                audioFile.asRequestBody("audio/m4a".toMediaTypeOrNull())
            )

            val response = conversationApi.submitVoiceResponse(sessionId, audioBody)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to submit response", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun submitTextResponse(sessionId: String, text: String): Resource<ConversationSession> {
        return try {
            val textBody = text.toRequestBody("text/plain".toMediaTypeOrNull())

            val response = conversationApi.submitTextResponse(sessionId, textBody)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to submit response", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun skipCurrentStep(sessionId: String): Resource<ConversationSession> {
        return try {
            val response = conversationApi.skipCurrentStep(sessionId)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to skip step", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun getStatus(sessionId: String): Resource<ConversationStatus> {
        return try {
            val response = conversationApi.getStatus(sessionId)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to get status", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun complete(sessionId: String): Resource<ConversationComplete> {
        return try {
            val response = conversationApi.complete(sessionId)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to complete conversation", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun submitPhotos(sessionId: String, photos: List<File>): Resource<ConversationSession> {
        return try {
            val photoParts = photos.mapIndexed { index, file ->
                MultipartBody.Part.createFormData(
                    "photos",
                    file.name,
                    file.asRequestBody("image/jpeg".toMediaTypeOrNull())
                )
            }

            val response = conversationApi.submitPhotos(sessionId, photoParts)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to submit photos", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun getProcessingStatus(sessionId: String): Resource<ProcessingStatus> {
        return try {
            val response = conversationApi.getProcessingStatus(sessionId)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to get processing status", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun cancel(sessionId: String): Resource<Unit> {
        return try {
            val response = conversationApi.cancel(sessionId)
            if (response.isSuccessful) {
                Resource.Success(Unit)
            } else {
                Resource.Error(response.message() ?: "Failed to cancel conversation", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }
}
