package com.vehicleservice.jobcard.data.remote.api

import com.vehicleservice.jobcard.data.remote.dto.*
import okhttp3.MultipartBody
import okhttp3.RequestBody
import retrofit2.Response
import retrofit2.http.*

interface JobCardApi {

    @Multipart
    @POST("job-cards")
    suspend fun createFromAudio(
        @Part("vehicle_id") vehicleId: RequestBody,
        @Part audio: MultipartBody.Part
    ): Response<JobCardResponse>

    @Multipart
    @POST("job-cards/customer")
    suspend fun createCustomerJobCard(
        @Part audio: MultipartBody.Part
    ): Response<JobCardResponse>

    @POST("job-cards/text")
    suspend fun createFromText(@Body request: TextJobCardRequest): Response<JobCardResponse>

    @Multipart
    @POST("job-cards/multimodal")
    suspend fun createMultimodal(
        @Part("vehicle_id") vehicleId: RequestBody,
        @Part audio: MultipartBody.Part?,
        @Part images: List<MultipartBody.Part>,
        @Part("text_input") textInput: RequestBody?
    ): Response<JobCardResponse>

    @Multipart
    @POST("job-cards/customer/multimodal")
    suspend fun createCustomerMultimodal(
        @Part audio: MultipartBody.Part,
        @Part images: List<MultipartBody.Part>
    ): Response<JobCardResponse>

    @GET("job-cards")
    suspend fun getJobCards(
        @Query("status") status: String? = null,
        @Query("priority") priority: String? = null,
        @Query("vehicle_id") vehicleId: String? = null,
        @Query("page") page: Int = 1,
        @Query("page_size") pageSize: Int = 20
    ): Response<JobCardListResponse>

    @GET("job-cards/{id}")
    suspend fun getJobCard(@Path("id") id: String): Response<JobCardResponse>

    @POST("job-cards/{id}/approve")
    suspend fun approveJobCard(@Path("id") id: String): Response<JobCardResponse>

    @POST("job-cards/{id}/reject")
    suspend fun rejectJobCard(
        @Path("id") id: String,
        @Body request: RejectRequest
    ): Response<JobCardResponse>

    @POST("job-cards/{id}/reopen")
    suspend fun reopenJobCard(
        @Path("id") id: String,
        @Body request: ReopenRequest
    ): Response<JobCardResponse>

    @DELETE("job-cards/{id}")
    suspend fun deleteJobCard(@Path("id") id: String): Response<Unit>

    // =====================================================
    // 3-Tier Job Card Level APIs
    // =====================================================

    @GET("job-cards/levels/customer")
    suspend fun getCustomerLevelJobCards(): Response<JobCardListResponse>

    @GET("job-cards/levels/dealer")
    suspend fun getDealerLevelJobCards(): Response<JobCardListResponse>

    @GET("job-cards/levels/technician")
    suspend fun getTechnicianLevelJobCards(): Response<JobCardListResponse>

    @POST("job-cards/levels/{id}/process-with-ai")
    suspend fun processWithAI(@Path("id") jobCardId: String): Response<JobCardResponse>

    @POST("job-cards/levels/dealer/{id}/assign-technician")
    suspend fun assignTechnician(
        @Path("id") jobCardId: String,
        @Body request: AssignTechnicianRequest
    ): Response<JobCardResponse>

    @POST("job-cards/levels/dealer/{id}/confirm")
    suspend fun confirmDealerSelections(
        @Path("id") jobCardId: String,
        @Body request: ConfirmDealerSelectionsRequest
    ): Response<JobCardResponse>

    @POST("job-cards/levels/technician/{id}/submit-finding")
    suspend fun submitInspectionFinding(
        @Path("id") jobCardId: String,
        @Body request: InspectionFindingRequest
    ): Response<JobCardResponse>

    @POST("job-cards/levels/technician/{id}/complete-inspection")
    suspend fun completeInspection(
        @Path("id") jobCardId: String,
        @Body request: CompleteInspectionRequest? = null
    ): Response<JobCardResponse>

    @POST("job-cards/levels/technician/{id}/send-quote")
    suspend fun sendQuoteToCustomer(@Path("id") jobCardId: String): Response<JobCardResponse>

    @POST("job-cards/levels/technician/{id}/diagnose")
    suspend fun getAIDiagnosis(
        @Path("id") jobCardId: String,
        @Body request: DiagnosisRequest
    ): Response<DiagnosisResponse>

    @POST("job-cards/levels/technician/{id}/work-order")
    suspend fun getWorkOrder(
        @Path("id") jobCardId: String
    ): Response<WorkOrderResponse>

    @POST("job-cards/levels/technician/{id}/guided-steps")
    suspend fun getGuidedSteps(
        @Path("id") jobCardId: String
    ): Response<GuidedStepsResponse>

    // =====================================================
    // Vehicle Check-In APIs
    // =====================================================

    @Multipart
    @POST("job-cards/levels/{id}/analyze-vehicle-photos")
    suspend fun analyzeVehiclePhotos(
        @Path("id") jobCardId: String,
        @Part photos: List<MultipartBody.Part>
    ): Response<AnalyzePhotosResponse>

    @POST("job-cards/levels/{id}/vehicle-checkin")
    suspend fun vehicleCheckin(
        @Path("id") jobCardId: String,
        @Body request: Map<String, @JvmSuppressWildcards Any?>
    ): Response<Map<String, Any?>>
}
