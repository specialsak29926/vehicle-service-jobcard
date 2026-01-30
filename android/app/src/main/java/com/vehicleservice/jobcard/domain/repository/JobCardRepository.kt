package com.vehicleservice.jobcard.domain.repository

import com.vehicleservice.jobcard.core.Resource
import com.vehicleservice.jobcard.domain.model.JobCard
import java.io.File

interface JobCardRepository {
    suspend fun createFromAudio(vehicleId: String, audioFile: File): Resource<JobCard>
    suspend fun createFromText(vehicleId: String, text: String): Resource<JobCard>
    suspend fun createCustomerJobCard(audioFile: File): Resource<JobCard>
    suspend fun createMultimodal(
        vehicleId: String,
        audioFile: File?,
        imageFiles: List<File>,
        text: String?
    ): Resource<JobCard>

    suspend fun createCustomerMultimodal(
        audioFile: File,
        imageFiles: List<File>
    ): Resource<JobCard>
    suspend fun getJobCards(
        status: String? = null,
        priority: String? = null,
        vehicleId: String? = null,
        page: Int = 1
    ): Resource<List<JobCard>>
    suspend fun getJobCard(id: String): Resource<JobCard>
    suspend fun approveJobCard(id: String): Resource<JobCard>
    suspend fun rejectJobCard(id: String, reason: String): Resource<JobCard>
    suspend fun reopenJobCard(id: String, reason: String): Resource<JobCard>
    suspend fun deleteJobCard(id: String): Resource<Unit>

    // =====================================================
    // 3-Tier Job Card Level Methods
    // =====================================================

    /** Get customer-level job cards (raw complaints, need AI processing) */
    suspend fun getCustomerLevelJobCards(): Resource<List<JobCard>>

    /** Get dealer-level job cards (AI processed, ready for assignment) */
    suspend fun getDealerLevelJobCards(): Resource<List<JobCard>>

    /** Get technician-level job cards (assigned for inspection) */
    suspend fun getTechnicianLevelJobCards(): Resource<List<JobCard>>

    /** Process a customer job card with AI to create dealer-level job card */
    suspend fun processWithAI(jobCardId: String): Resource<JobCard>

    /** Confirm dealer selections and submit to technician */
    suspend fun confirmDealerSelections(
        jobCardId: String,
        serviceType: String,
        maintenanceSelections: List<String>,
        repairSelections: List<String>,
        dealerNotes: String?
    ): Resource<JobCard>

    /** Assign technician to a dealer-level job card */
    suspend fun assignTechnician(jobCardId: String, technicianId: String): Resource<JobCard>

    /** Complete technician inspection and send quote */
    suspend fun completeInspection(jobCardId: String): Resource<JobCard>

    /** Complete inspection with findings data */
    suspend fun completeInspectionWithFindings(
        jobCardId: String,
        findings: List<com.vehicleservice.jobcard.data.remote.dto.InspectionFindingRequest>,
        taxRate: Double = 0.18
    ): Resource<JobCard>

    /** Get AI-assisted diagnosis based on technician observations */
    suspend fun getAIDiagnosis(
        jobCardId: String,
        observations: String,
        symptoms: List<String>? = null
    ): Resource<com.vehicleservice.jobcard.data.remote.dto.DiagnosisResponse>

    /** Get LLM-generated technician work order */
    suspend fun getWorkOrder(jobCardId: String): Resource<com.vehicleservice.jobcard.domain.model.TechnicianWorkOrder>

    /** Get guided repair steps with AI-generated illustrations */
    suspend fun getGuidedSteps(jobCardId: String): Resource<com.vehicleservice.jobcard.domain.model.GuidedRepairSession>

    // =====================================================
    // Vehicle Check-In Methods
    // =====================================================

    /** Analyze vehicle photos with AI for body diagram damage detection */
    suspend fun analyzeVehiclePhotos(
        jobCardId: String,
        photoFiles: List<File>
    ): Resource<com.vehicleservice.jobcard.data.remote.dto.AnalyzePhotosResponse>

    /** Submit vehicle check-in with fuel level, pre-service condition, expected delivery */
    suspend fun submitVehicleCheckin(
        jobCardId: String,
        fuelLevel: String,
        preServiceCondition: Map<String, Any?>?,
        expectedDeliveryAt: String?
    ): Resource<Map<String, Any?>>
}
