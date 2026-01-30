package com.vehicleservice.jobcard.data.repository

import com.vehicleservice.jobcard.core.Resource
import com.vehicleservice.jobcard.data.mapper.toDomain
import com.vehicleservice.jobcard.data.remote.api.JobCardApi
import com.vehicleservice.jobcard.data.remote.dto.AssignTechnicianRequest
import com.vehicleservice.jobcard.data.remote.dto.ConfirmDealerSelectionsRequest
import com.vehicleservice.jobcard.data.remote.dto.RejectRequest
import com.vehicleservice.jobcard.data.remote.dto.ReopenRequest
import com.vehicleservice.jobcard.data.remote.dto.TextJobCardRequest
import com.vehicleservice.jobcard.domain.model.JobCard
import com.vehicleservice.jobcard.domain.repository.JobCardRepository
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.MultipartBody
import okhttp3.RequestBody.Companion.asRequestBody
import okhttp3.RequestBody.Companion.toRequestBody
import java.io.File
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class JobCardRepositoryImpl @Inject constructor(
    private val jobCardApi: JobCardApi
) : JobCardRepository {

    override suspend fun createFromAudio(vehicleId: String, audioFile: File): Resource<JobCard> {
        return try {
            val vehicleIdBody = vehicleId.toRequestBody("text/plain".toMediaTypeOrNull())
            val audioBody = MultipartBody.Part.createFormData(
                "audio",
                audioFile.name,
                audioFile.asRequestBody("audio/m4a".toMediaTypeOrNull())
            )

            val response = jobCardApi.createFromAudio(vehicleIdBody, audioBody)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to create job card", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun createFromText(vehicleId: String, text: String): Resource<JobCard> {
        return try {
            val request = TextJobCardRequest(vehicleId = vehicleId, text = text)
            val response = jobCardApi.createFromText(request)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to create job card", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun createCustomerJobCard(audioFile: File): Resource<JobCard> {
        return try {
            val audioBody = MultipartBody.Part.createFormData(
                "audio",
                audioFile.name,
                audioFile.asRequestBody("audio/m4a".toMediaTypeOrNull())
            )

            val response = jobCardApi.createCustomerJobCard(audioBody)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to create job card", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun getJobCards(
        status: String?,
        priority: String?,
        vehicleId: String?,
        page: Int
    ): Resource<List<JobCard>> {
        return try {
            val response = jobCardApi.getJobCards(
                status = status,
                priority = priority,
                vehicleId = vehicleId,
                page = page
            )
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.items.map { it.toDomain() })
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to get job cards", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun getJobCard(id: String): Resource<JobCard> {
        return try {
            val response = jobCardApi.getJobCard(id)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to get job card", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun approveJobCard(id: String): Resource<JobCard> {
        return try {
            val response = jobCardApi.approveJobCard(id)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to approve job card", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun rejectJobCard(id: String, reason: String): Resource<JobCard> {
        return try {
            val response = jobCardApi.rejectJobCard(id, RejectRequest(reason))
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to reject job card", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun reopenJobCard(id: String, reason: String): Resource<JobCard> {
        return try {
            val response = jobCardApi.reopenJobCard(id, ReopenRequest(reason))
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to reopen job card", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun deleteJobCard(id: String): Resource<Unit> {
        return try {
            val response = jobCardApi.deleteJobCard(id)
            if (response.isSuccessful) {
                Resource.Success(Unit)
            } else {
                Resource.Error(response.message() ?: "Failed to delete job card", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun createMultimodal(
        vehicleId: String,
        audioFile: File?,
        imageFiles: List<File>,
        text: String?
    ): Resource<JobCard> {
        return try {
            val vehicleIdBody = vehicleId.toRequestBody("text/plain".toMediaTypeOrNull())

            val audioBody = audioFile?.let {
                MultipartBody.Part.createFormData(
                    "audio",
                    it.name,
                    it.asRequestBody("audio/m4a".toMediaTypeOrNull())
                )
            }

            // Only create image parts if we have images
            val imageParts = if (imageFiles.isNotEmpty()) {
                imageFiles.map { file ->
                    val mediaType = when {
                        file.name.endsWith(".png", ignoreCase = true) -> "image/png"
                        file.name.endsWith(".webp", ignoreCase = true) -> "image/webp"
                        else -> "image/jpeg"
                    }
                    MultipartBody.Part.createFormData(
                        "images",
                        file.name,
                        file.asRequestBody(mediaType.toMediaTypeOrNull())
                    )
                }
            } else {
                emptyList()
            }

            val textInputBody = text?.toRequestBody("text/plain".toMediaTypeOrNull())

            val response = jobCardApi.createMultimodal(
                vehicleId = vehicleIdBody,
                audio = audioBody,
                images = imageParts,
                textInput = textInputBody
            )

            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                // Extract error message from response body if available
                val errorBody = response.errorBody()?.string()
                val errorMessage = errorBody ?: response.message() ?: "Failed to create job card"
                Resource.Error(errorMessage, response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun createCustomerMultimodal(
        audioFile: File,
        imageFiles: List<File>
    ): Resource<JobCard> {
        return try {
            val audioBody = MultipartBody.Part.createFormData(
                "audio",
                audioFile.name,
                audioFile.asRequestBody("audio/m4a".toMediaTypeOrNull())
            )

            val imageParts = if (imageFiles.isNotEmpty()) {
                imageFiles.map { file ->
                    val mediaType = when {
                        file.name.endsWith(".png", ignoreCase = true) -> "image/png"
                        file.name.endsWith(".webp", ignoreCase = true) -> "image/webp"
                        else -> "image/jpeg"
                    }
                    MultipartBody.Part.createFormData(
                        "images",
                        file.name,
                        file.asRequestBody(mediaType.toMediaTypeOrNull())
                    )
                }
            } else {
                emptyList()
            }

            val response = jobCardApi.createCustomerMultimodal(
                audio = audioBody,
                images = imageParts
            )

            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                val errorBody = response.errorBody()?.string()
                val errorMessage = errorBody ?: response.message() ?: "Failed to create job card"
                Resource.Error(errorMessage, response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    // =====================================================
    // 3-Tier Job Card Level Methods
    // =====================================================

    override suspend fun getCustomerLevelJobCards(): Resource<List<JobCard>> {
        return try {
            val response = jobCardApi.getCustomerLevelJobCards()
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.items.map { it.toDomain() })
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to get customer level job cards", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun getDealerLevelJobCards(): Resource<List<JobCard>> {
        return try {
            val response = jobCardApi.getDealerLevelJobCards()
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.items.map { it.toDomain() })
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to get dealer level job cards", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun getTechnicianLevelJobCards(): Resource<List<JobCard>> {
        return try {
            val response = jobCardApi.getTechnicianLevelJobCards()
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.items.map { it.toDomain() })
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to get technician level job cards", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun processWithAI(jobCardId: String): Resource<JobCard> {
        return try {
            val response = jobCardApi.processWithAI(jobCardId)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to process with AI", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun confirmDealerSelections(
        jobCardId: String,
        serviceType: String,
        maintenanceSelections: List<String>,
        repairSelections: List<String>,
        dealerNotes: String?
    ): Resource<JobCard> {
        return try {
            val request = ConfirmDealerSelectionsRequest(
                serviceType = serviceType,
                maintenanceSelections = maintenanceSelections,
                repairSelections = repairSelections,
                dealerNotes = dealerNotes
            )
            val response = jobCardApi.confirmDealerSelections(jobCardId, request)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to confirm selections", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun assignTechnician(jobCardId: String, technicianId: String): Resource<JobCard> {
        return try {
            val request = AssignTechnicianRequest(technicianId = technicianId)
            val response = jobCardApi.assignTechnician(jobCardId, request)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to assign technician", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun completeInspection(jobCardId: String): Resource<JobCard> {
        return try {
            val response = jobCardApi.completeInspection(jobCardId)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to complete inspection", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun completeInspectionWithFindings(
        jobCardId: String,
        findings: List<com.vehicleservice.jobcard.data.remote.dto.InspectionFindingRequest>,
        taxRate: Double
    ): Resource<JobCard> {
        return try {
            val request = com.vehicleservice.jobcard.data.remote.dto.CompleteInspectionRequest(
                findings = findings,
                taxRate = taxRate
            )
            val response = jobCardApi.completeInspection(jobCardId, request)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                val errorBody = response.errorBody()?.string()
                Resource.Error(errorBody ?: response.message() ?: "Failed to complete inspection", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun getAIDiagnosis(
        jobCardId: String,
        observations: String,
        symptoms: List<String>?
    ): Resource<com.vehicleservice.jobcard.data.remote.dto.DiagnosisResponse> {
        return try {
            val request = com.vehicleservice.jobcard.data.remote.dto.DiagnosisRequest(
                observations = observations,
                symptoms = symptoms
            )
            val response = jobCardApi.getAIDiagnosis(jobCardId, request)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body)
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                val errorBody = response.errorBody()?.string()
                Resource.Error(errorBody ?: response.message() ?: "Failed to get AI diagnosis", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun getWorkOrder(
        jobCardId: String
    ): Resource<com.vehicleservice.jobcard.domain.model.TechnicianWorkOrder> {
        return try {
            val response = jobCardApi.getWorkOrder(jobCardId)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                val errorBody = response.errorBody()?.string()
                Resource.Error(errorBody ?: response.message() ?: "Failed to get work order", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun getGuidedSteps(
        jobCardId: String
    ): Resource<com.vehicleservice.jobcard.domain.model.GuidedRepairSession> {
        return try {
            val response = jobCardApi.getGuidedSteps(jobCardId)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                val errorBody = response.errorBody()?.string()
                Resource.Error(errorBody ?: response.message() ?: "Failed to get guided steps", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    // =====================================================
    // Vehicle Check-In Methods
    // =====================================================

    override suspend fun analyzeVehiclePhotos(
        jobCardId: String,
        photoFiles: List<File>
    ): Resource<com.vehicleservice.jobcard.data.remote.dto.AnalyzePhotosResponse> {
        return try {
            val photoParts = photoFiles.map { file ->
                val mediaType = when {
                    file.name.endsWith(".png", ignoreCase = true) -> "image/png"
                    file.name.endsWith(".webp", ignoreCase = true) -> "image/webp"
                    else -> "image/jpeg"
                }
                MultipartBody.Part.createFormData(
                    "photos",
                    file.name,
                    file.asRequestBody(mediaType.toMediaTypeOrNull())
                )
            }

            val response = jobCardApi.analyzeVehiclePhotos(jobCardId, photoParts)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body)
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                val errorBody = response.errorBody()?.string()
                Resource.Error(errorBody ?: response.message() ?: "Failed to analyze photos", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun submitVehicleCheckin(
        jobCardId: String,
        fuelLevel: String,
        preServiceCondition: Map<String, Any?>?,
        expectedDeliveryAt: String?
    ): Resource<Map<String, Any?>> {
        return try {
            val requestBody = mutableMapOf<String, Any?>(
                "fuel_level" to fuelLevel,
            )
            if (preServiceCondition != null) {
                requestBody["pre_service_condition"] = preServiceCondition
            }
            if (expectedDeliveryAt != null) {
                requestBody["expected_delivery_at"] = expectedDeliveryAt
            }

            val response = jobCardApi.vehicleCheckin(jobCardId, requestBody)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body)
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                val errorBody = response.errorBody()?.string()
                Resource.Error(errorBody ?: response.message() ?: "Failed to submit vehicle check-in", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }
}
