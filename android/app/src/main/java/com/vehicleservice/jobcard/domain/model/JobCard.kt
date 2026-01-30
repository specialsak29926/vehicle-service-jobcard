package com.vehicleservice.jobcard.domain.model

data class JobCard(
    val id: String,
    val vehicle: Vehicle?,
    val advisorId: String?,
    val advisorName: String?,
    val inputType: InputType,
    val textInput: String?,
    val transcript: String?,
    val status: JobCardStatus,
    val aiSummary: String?,
    val priorityLevel: PriorityLevel?,
    val totalEstimatedCost: Double?,
    val totalEstimatedLaborHours: Double?,
    val issues: List<JobCardIssue>,
    val createdAt: String,
    val updatedAt: String,

    // =====================================================
    // Customer-Level Fields (Voice Conversation Extracted)
    // =====================================================
    val level: JobCardLevel?,
    val customerName: String?,
    val customerPhone: String?,
    val customerType: CustomerType?,  // new or returning
    val rawCustomerComplaint: String?,  // Exact voice transcription of problem
    val vehicleRegistrationCollected: String?,
    val vehicleMakeCollected: String?,
    val vehicleModelCollected: String?,
    val vehicleYearCollected: Int?,
    val vehicleMileageCollected: Int?,
    val customerFeedback: String?,
    val serviceHistoryContext: ServiceHistoryContext?,

    // =====================================================
    // Dealer-Level Fields (AI-Processed)
    // =====================================================
    val visualAnalysis: VisualAnalysis?,  // VLM analysis results
    val structuredServiceType: String?,
    val maintenanceSelections: List<MaintenanceSelection>?,
    val repairSelections: List<RepairSelection>?,
    val dealerNotes: String?,  // Root cause analysis by dealer

    // =====================================================
    // Technician-Level Fields (Inspection Results)
    // =====================================================
    val inspectionFindings: List<InspectionFinding>?,
    val partsTotal: Double?,
    val laborTotal: Double?,
    val quoteGrandTotal: Double?,

    // Technician Work Order (LLM-generated)
    val technicianWorkOrder: TechnicianWorkOrder?,

    // Cost Estimation (AI-generated across levels)
    val estimatedCostRange: CostRange?
)

data class JobCardIssue(
    val id: String,
    val rawText: String,
    val normalizedText: String?,
    val categoryName: String?,
    val severity: SeverityLevel?,
    val rootCause: String?,
    val recommendedSolution: String?,
    val estimatedLaborHours: Double?,
    val partsEstimates: List<PartEstimate>,
    val isAiGenerated: Boolean
)

data class PartEstimate(
    val id: String,
    val partName: String,
    val partNumber: String?,
    val quantity: Int,
    val unitPrice: Double,
    val totalPrice: Double,
    val isApproved: Boolean
)

data class ServiceHistoryContext(
    val totalVisits: Int?,
    val lastVisitDate: String?,
    val previousIssues: List<String>?
)

data class MaintenanceSelection(
    val id: String,
    val name: String,
    val selected: Boolean,
    val aiSuggested: Boolean?
)

data class RepairSelection(
    val id: String,
    val name: String,
    val selected: Boolean,
    val aiSuggested: Boolean?
)

data class InspectionFinding(
    val itemName: String,
    val status: InspectionStatus,
    val reading: String?,
    val severity: String?,
    val parts: List<PartItem>?,
    val laborHours: Double?
)

data class PartItem(
    val name: String,
    val price: Double,
    val quantity: Int
)

// =====================================================
// VLM Analysis Models (AI Vision Analysis)
// =====================================================
data class VisualAnalysis(
    val damageDescriptions: List<DamageDescription>?,
    val visibleParts: List<VisiblePart>?,
    val safetyConcerns: List<String>?,
    val recommendedChecks: List<String>?,
    val overallCondition: String?,
    val confidence: Double?
)

data class DamageDescription(
    val description: String?,
    val location: String?,
    val severity: String?
)

data class VisiblePart(
    val partName: String?,
    val condition: String?,
    val notes: String?
)

// =====================================================
// Technician Work Order (LLM-Generated)
// =====================================================
data class TechnicianWorkOrder(
    val customerInfo: WorkOrderCustomerInfo?,
    val problemSummary: String?,
    val rootCauseAnalysis: List<RootCause>?,
    val actionItems: List<WorkOrderAction>?,
    val repairInstructions: List<RepairStep>?,
    val estimatedTotalTime: String?,
    val safetyNotes: List<String>?,
    val costEstimate: WorkOrderCostEstimate?
)

data class CostRange(
    val minInr: Int?,
    val maxInr: Int?
)

data class WorkOrderCostEstimate(
    val partsTotalInr: Double?,
    val laborHours: Double?,
    val laborRatePerHourInr: Double?,
    val laborTotalInr: Double?,
    val subtotalInr: Double?,
    val gstPercent: Double?,
    val gstAmountInr: Double?,
    val grandTotalInr: Double?
)

data class WorkOrderCustomerInfo(
    val name: String?,
    val phone: String?,
    val vehicle: String?,
    val mileage: String?
)

data class RootCause(
    val cause: String?,
    val confidence: String?,
    val explanation: String?
)

data class WorkOrderAction(
    val task: String?,
    val priority: String?,
    val partsNeeded: List<WorkOrderPart>?,
    val estimatedLaborHours: Double?,
    val estimatedTime: String?
)

data class WorkOrderPart(
    val name: String?,
    val estimatedPriceInr: Double?,
    val quantity: Int?
)

data class RepairStep(
    val step: Int?,
    val title: String?,
    val details: String?
)

enum class InputType { AUDIO, TEXT }
enum class JobCardStatus {
    // Legacy statuses
    UPLOADING,
    PROCESSING,
    REVIEW,
    APPROVED,
    REOPENED,
    REJECTED,

    // 3-tier statuses
    DRAFT,
    CUSTOMER_SUBMITTED,
    READY_FOR_AI,
    AI_PROCESSING,
    DEALER_REVIEW,
    READY_FOR_INSPECTION,
    INSPECTION_IN_PROGRESS,
    QUOTE_READY,
    AWAITING_APPROVAL,
    WORK_IN_PROGRESS,
    COMPLETED,
    CANCELLED
}
enum class JobCardLevel { CUSTOMER, DEALER, TECHNICIAN }
enum class CustomerType { NEW, RETURNING }
enum class InspectionStatus { OK, NEEDS_ATTENTION, NEEDS_REPLACEMENT }
enum class PriorityLevel { CRITICAL, HIGH, MEDIUM, LOW }
enum class SeverityLevel { CRITICAL, HIGH, MEDIUM, LOW }
