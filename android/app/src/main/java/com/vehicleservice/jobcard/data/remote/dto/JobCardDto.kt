package com.vehicleservice.jobcard.data.remote.dto

import com.google.gson.annotations.SerializedName

data class JobCardResponse(
    val id: String,
    val vehicle: VehicleResponse?,
    @SerializedName("advisor_id")
    val advisorId: String?,
    @SerializedName("advisor_name")
    val advisorName: String?,
    @SerializedName("input_type")
    val inputType: String? = "audio",
    @SerializedName("text_input")
    val textInput: String?,
    val transcript: String?,
    val status: String? = "draft",
    @SerializedName("ai_summary")
    val aiSummary: String?,
    @SerializedName("priority_level")
    val priorityLevel: String?,
    @SerializedName("total_estimated_cost")
    val totalEstimatedCost: Double?,
    @SerializedName("total_estimated_labor_hours")
    val totalEstimatedLaborHours: Double?,
    val issues: List<JobCardIssueResponse>? = emptyList(),
    @SerializedName("created_at")
    val createdAt: String? = "",
    @SerializedName("updated_at")
    val updatedAt: String? = "",

    // =====================================================
    // Customer-Level Fields (Voice Conversation Extracted)
    // =====================================================
    val level: String?,  // "customer", "dealer", "technician"
    @SerializedName("customer_name")
    val customerName: String?,
    @SerializedName("customer_phone")
    val customerPhone: String?,
    @SerializedName("customer_type_collected")
    val customerTypeCollected: String?,  // "new" or "returning"
    @SerializedName("raw_customer_complaint")
    val rawCustomerComplaint: String?,  // Exact voice transcription
    @SerializedName("vehicle_registration_collected")
    val vehicleRegistrationCollected: String?,
    @SerializedName("vehicle_make_collected")
    val vehicleMakeCollected: String?,
    @SerializedName("vehicle_model_collected")
    val vehicleModelCollected: String?,
    @SerializedName("vehicle_year_collected")
    val vehicleYearCollected: Int?,
    @SerializedName("vehicle_mileage_collected")
    val vehicleMileageCollected: Int?,
    @SerializedName("customer_feedback")
    val customerFeedback: String?,
    @SerializedName("service_history_context")
    val serviceHistoryContext: ServiceHistoryContextResponse?,

    // =====================================================
    // Dealer-Level Fields (AI-Processed)
    // =====================================================
    @SerializedName("visual_analysis")
    val visualAnalysis: VisualAnalysisResponse?,
    @SerializedName("structured_service_type")
    val structuredServiceType: String?,
    @SerializedName("maintenance_selections")
    val maintenanceSelections: List<MaintenanceSelectionResponse>?,
    @SerializedName("repair_selections")
    val repairSelections: List<RepairSelectionResponse>?,
    @SerializedName("dealer_notes")
    val dealerNotes: String?,

    // =====================================================
    // Technician-Level Fields (Inspection Results)
    // =====================================================
    @SerializedName("inspection_findings")
    val inspectionFindings: List<InspectionFindingResponse>?,
    @SerializedName("parts_total")
    val partsTotal: Double?,
    @SerializedName("labor_total")
    val laborTotal: Double?,
    @SerializedName("quote_grand_total")
    val quoteGrandTotal: Double?,

    // Technician Work Order (LLM-generated)
    @SerializedName("technician_work_order")
    val technicianWorkOrder: WorkOrderResponse? = null,

    // Cost Estimation (AI-generated across levels)
    @SerializedName("estimated_cost_range")
    val estimatedCostRange: CostRangeResponse? = null,

    // =====================================================
    // Vehicle Check-In Fields
    // =====================================================
    @SerializedName("fuel_level_at_arrival")
    val fuelLevelAtArrival: String? = null,  // "empty", "quarter", "half", "three_quarter", "full"
    @SerializedName("pre_service_condition")
    val preServiceCondition: PreServiceConditionResponse? = null,
    @SerializedName("expected_delivery_at")
    val expectedDeliveryAt: String? = null,

    // =====================================================
    // Technician Acknowledgement
    // =====================================================
    @SerializedName("technician_acknowledgement_at")
    val technicianAcknowledgementAt: String? = null,

    // =====================================================
    // Service Closure Fields
    // =====================================================
    @SerializedName("completed_work")
    val completedWork: List<CompletedWorkItemResponse>? = null,
    @SerializedName("parts_actually_used")
    val partsActuallyUsed: List<ActualPartUsedResponse>? = null,
    @SerializedName("old_parts_return_status")
    val oldPartsReturnStatus: List<OldPartReturnResponse>? = null,
    @SerializedName("test_drive_completed")
    val testDriveCompleted: Boolean? = null,
    @SerializedName("test_drive_notes")
    val testDriveNotes: String? = null,
    @SerializedName("warranty_type")
    val warrantyType: String? = null,  // "warranty", "non_warranty", "extended_warranty", "goodwill"

    // =====================================================
    // Delivery Fields
    // =====================================================
    @SerializedName("actual_delivery_at")
    val actualDeliveryAt: String? = null,
    @SerializedName("delivery_acknowledged_at")
    val deliveryAcknowledgedAt: String? = null
)

data class ServiceHistoryContextResponse(
    @SerializedName("total_visits")
    val totalVisits: Int?,
    @SerializedName("last_visit_date")
    val lastVisitDate: String?,
    @SerializedName("previous_issues")
    val previousIssues: List<String>?
)

data class MaintenanceSelectionResponse(
    val id: String,
    val name: String,
    val selected: Boolean,
    @SerializedName("ai_suggested")
    val aiSuggested: Boolean?
)

data class RepairSelectionResponse(
    val id: String,
    val name: String,
    val selected: Boolean,
    @SerializedName("ai_suggested")
    val aiSuggested: Boolean?
)

data class InspectionFindingResponse(
    @SerializedName("item_name")
    val itemName: String?,
    @SerializedName("checklist_item_id")
    val checklistItemId: String?,
    val status: String,  // "ok", "needs_attention", "needs_replacement"
    val reading: String?,
    val severity: String?,
    val notes: String?,
    val parts: List<PartItemResponse>?,
    @SerializedName("labor_hours")
    val laborHours: Double?
)

data class PartItemResponse(
    val name: String,
    val price: Double,
    val quantity: Int
)

data class JobCardIssueResponse(
    val id: String,
    @SerializedName("raw_text")
    val rawText: String,
    @SerializedName("normalized_text")
    val normalizedText: String?,
    @SerializedName("category_name")
    val categoryName: String?,
    val severity: String?,
    @SerializedName("root_cause")
    val rootCause: String?,
    @SerializedName("recommended_solution")
    val recommendedSolution: String?,
    @SerializedName("estimated_labor_hours")
    val estimatedLaborHours: Double?,
    @SerializedName("parts_estimates")
    val partsEstimates: List<PartEstimateResponse>,
    @SerializedName("is_ai_generated")
    val isAiGenerated: Boolean
)

data class PartEstimateResponse(
    val id: String,
    @SerializedName("part_name")
    val partName: String,
    @SerializedName("part_number")
    val partNumber: String?,
    val quantity: Int,
    @SerializedName("unit_price")
    val unitPrice: Double,
    @SerializedName("total_price")
    val totalPrice: Double,
    @SerializedName("is_approved")
    val isApproved: Boolean
)

data class TextJobCardRequest(
    @SerializedName("vehicle_id")
    val vehicleId: String,
    val text: String
)

data class RejectRequest(
    val reason: String
)

data class ReopenRequest(
    val reason: String
)

data class JobCardListResponse(
    val items: List<JobCardResponse>,
    val total: Int,
    val page: Int,
    @SerializedName("page_size")
    val pageSize: Int
)

// =====================================================
// 3-Tier Level Request DTOs
// =====================================================

data class AssignTechnicianRequest(
    @SerializedName("technician_id")
    val technicianId: String
)

data class ConfirmDealerSelectionsRequest(
    @SerializedName("service_type")
    val serviceType: String,
    @SerializedName("maintenance_selections")
    val maintenanceSelections: List<String>,
    @SerializedName("repair_selections")
    val repairSelections: List<String>,
    @SerializedName("dealer_notes")
    val dealerNotes: String?
)

data class InspectionFindingRequest(
    @SerializedName("checklist_item_id")
    val checklistItemId: String,
    val status: String,  // "ok", "needs_attention", "needs_replacement"
    val reading: String?,
    val parts: List<PartItemRequest>?,
    @SerializedName("labor_hours")
    val laborHours: Double?,
    val severity: String?  // "critical", "recommended", "minor"
)

data class PartItemRequest(
    @SerializedName("part_id")
    val partId: String,
    val name: String,
    val price: Double,
    val quantity: Int
)

data class CompleteInspectionRequest(
    val findings: List<InspectionFindingRequest>,
    @SerializedName("additional_findings")
    val additionalFindings: List<Map<String, Any>>? = null,
    @SerializedName("tax_rate")
    val taxRate: Double = 0.18
)

// AI Diagnosis DTOs
data class DiagnosisRequest(
    val observations: String,
    val symptoms: List<String>? = null
)

data class DiagnosisResponse(
    @SerializedName("possible_causes")
    val possibleCauses: List<String>,
    @SerializedName("recommended_actions")
    val recommendedActions: List<String>,
    @SerializedName("suggested_parts")
    val suggestedParts: List<String>,
    @SerializedName("estimated_labor_hours")
    val estimatedLaborHours: Double?,
    val severity: String,
    val confidence: Double
)

// =====================================================
// VLM Analysis Response
// =====================================================

data class VisualAnalysisResponse(
    @SerializedName("damage_descriptions")
    val damageDescriptions: List<DamageDescription>?,
    @SerializedName("visible_parts")
    val visibleParts: List<VisiblePart>?,
    @SerializedName("safety_concerns")
    val safetyConcerns: List<String>?,
    @SerializedName("recommended_checks")
    val recommendedChecks: List<String>?,
    @SerializedName("overall_condition")
    val overallCondition: String?,
    val confidence: Double?
)

data class DamageDescription(
    val description: String?,
    val location: String?,
    val severity: String?
)

data class VisiblePart(
    @SerializedName("part_name")
    val partName: String?,
    val condition: String?,
    val notes: String?
)

// =====================================================
// Technician Work Order Response (LLM-Generated)
// =====================================================

data class WorkOrderResponse(
    @SerializedName("customer_info")
    val customerInfo: WorkOrderCustomerInfo?,
    @SerializedName("problem_summary")
    val problemSummary: String?,
    @SerializedName("root_cause_analysis")
    val rootCauseAnalysis: List<RootCauseItem>?,
    @SerializedName("action_items")
    val actionItems: List<ActionItem>?,
    @SerializedName("repair_instructions")
    val repairInstructions: List<RepairInstruction>?,
    @SerializedName("estimated_total_time")
    val estimatedTotalTime: String?,
    @SerializedName("safety_notes")
    val safetyNotes: List<String>?,
    @SerializedName("cost_estimate")
    val costEstimate: CostEstimateResponse?
)

data class CostRangeResponse(
    @SerializedName("min_inr")
    val minInr: Int?,
    @SerializedName("max_inr")
    val maxInr: Int?
)

data class CostEstimateResponse(
    @SerializedName("parts_total_inr")
    val partsTotalInr: Double?,
    @SerializedName("labor_hours")
    val laborHours: Double?,
    @SerializedName("labor_rate_per_hour_inr")
    val laborRatePerHourInr: Double?,
    @SerializedName("labor_total_inr")
    val laborTotalInr: Double?,
    @SerializedName("subtotal_inr")
    val subtotalInr: Double?,
    @SerializedName("gst_percent")
    val gstPercent: Double?,
    @SerializedName("gst_amount_inr")
    val gstAmountInr: Double?,
    @SerializedName("grand_total_inr")
    val grandTotalInr: Double?
)

data class WorkOrderCustomerInfo(
    val name: String?,
    val phone: String?,
    val vehicle: String?,
    val mileage: String?
)

data class RootCauseItem(
    val cause: String?,
    val confidence: String?,
    val explanation: String?
)

data class ActionItem(
    val task: String?,
    val priority: String?,
    @SerializedName("parts_needed")
    val partsNeeded: List<ActionItemPart>?,
    @SerializedName("estimated_labor_hours")
    val estimatedLaborHours: Double?,
    @SerializedName("estimated_time")
    val estimatedTime: String?
)

data class ActionItemPart(
    val name: String?,
    @SerializedName("estimated_price_inr")
    val estimatedPriceInr: Double?,
    val quantity: Int?
)

data class RepairInstruction(
    val step: Int?,
    val title: String?,
    val details: String?
)

// =====================================================
// Guided Repair Steps Response (AI-Generated with Images)
// =====================================================

data class GuidedStepsResponse(
    @SerializedName("job_card_id")
    val jobCardId: String,
    val vehicle: String?,
    @SerializedName("total_steps")
    val totalSteps: Int,
    @SerializedName("total_estimated_minutes")
    val totalEstimatedMinutes: Int?,
    val steps: List<GuidedStepDto>
)

data class GuidedStepDto(
    @SerializedName("step_number")
    val stepNumber: Int,
    @SerializedName("action_item_index")
    val actionItemIndex: Int,
    @SerializedName("action_item_title")
    val actionItemTitle: String?,
    val title: String,
    val instruction: String,
    @SerializedName("tool_required")
    val toolRequired: String?,
    @SerializedName("safety_warning")
    val safetyWarning: String?,
    @SerializedName("estimated_minutes")
    val estimatedMinutes: Int?,
    @SerializedName("photo_required")
    val photoRequired: Boolean?,
    @SerializedName("image_url")
    val imageUrl: String?
)

// =====================================================
// Vehicle Check-In & Operational Control DTOs
// =====================================================

data class PreServiceConditionResponse(
    @SerializedName("exterior_notes")
    val exteriorNotes: String?,
    @SerializedName("interior_notes")
    val interiorNotes: String?,
    @SerializedName("body_marks")
    val bodyMarks: List<BodyMarkResponse>?,
    val photos: List<String>?,
    val comments: String?
)

data class BodyMarkResponse(
    val location: String?,
    val type: String?,
    val notes: String?,
    val view: String? = null,
    val x: Float? = null,
    val y: Float? = null,
    val description: String? = null,
    val severity: String? = null,
    @SerializedName("ai_detected")
    val aiDetected: Boolean? = null
)

data class CompletedWorkItemResponse(
    @SerializedName("finding_id")
    val findingId: String?,
    @SerializedName("action_done")
    val actionDone: String?,
    val notes: String?,
    @SerializedName("completed_at")
    val completedAt: String?
)

data class ActualPartUsedResponse(
    @SerializedName("part_name")
    val partName: String?,
    @SerializedName("part_number")
    val partNumber: String?,
    val quantity: Int?,
    @SerializedName("unit_price")
    val unitPrice: Double?,
    @SerializedName("warranty_covered")
    val warrantyCovered: Boolean?
)

data class OldPartReturnResponse(
    @SerializedName("part_name")
    val partName: String?,
    @SerializedName("returned_to_customer")
    val returnedToCustomer: Boolean?,
    val notes: String?
)

// =====================================================
// Analyze Vehicle Photos Response (AI Body Diagram)
// =====================================================

data class AnalyzePhotosResponse(
    @SerializedName("job_card_id")
    val jobCardId: String,
    @SerializedName("body_marks")
    val bodyMarks: List<BodyMarkResponse>,
    @SerializedName("condition_summary")
    val conditionSummary: String?,
    @SerializedName("exterior_notes")
    val exteriorNotes: String?,
    @SerializedName("interior_notes")
    val interiorNotes: String?,
    @SerializedName("photo_urls")
    val photoUrls: List<String>?,
    @SerializedName("damage_count")
    val damageCount: Int?
)
