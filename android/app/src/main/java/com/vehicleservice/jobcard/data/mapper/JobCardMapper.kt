package com.vehicleservice.jobcard.data.mapper

import com.vehicleservice.jobcard.data.remote.dto.*
import com.vehicleservice.jobcard.domain.model.*

fun JobCardResponse.toDomain(): JobCard {
    return JobCard(
        id = id,
        vehicle = vehicle?.toDomain(),
        advisorId = advisorId,
        advisorName = advisorName,
        inputType = try { InputType.valueOf((inputType ?: "audio").uppercase()) } catch (e: Exception) { InputType.AUDIO },
        textInput = textInput,
        transcript = transcript,
        status = try { JobCardStatus.valueOf((status ?: "draft").uppercase().replace("-", "_")) } catch (e: Exception) { JobCardStatus.DRAFT },
        aiSummary = aiSummary,
        priorityLevel = priorityLevel?.let {
            try { PriorityLevel.valueOf(it.uppercase()) } catch (e: Exception) { null }
        },
        totalEstimatedCost = totalEstimatedCost,
        totalEstimatedLaborHours = totalEstimatedLaborHours,
        issues = (issues ?: emptyList()).map { it.toDomain() },
        createdAt = createdAt ?: "",
        updatedAt = updatedAt ?: "",

        // Customer-Level Fields
        level = level?.let {
            try { JobCardLevel.valueOf(it.uppercase()) } catch (e: Exception) { null }
        },
        customerName = customerName,
        customerPhone = customerPhone,
        customerType = customerTypeCollected?.let {
            try { CustomerType.valueOf(it.uppercase()) } catch (e: Exception) { null }
        },
        rawCustomerComplaint = rawCustomerComplaint,
        vehicleRegistrationCollected = vehicleRegistrationCollected,
        vehicleMakeCollected = vehicleMakeCollected,
        vehicleModelCollected = vehicleModelCollected,
        vehicleYearCollected = vehicleYearCollected,
        vehicleMileageCollected = vehicleMileageCollected,
        customerFeedback = customerFeedback,
        serviceHistoryContext = serviceHistoryContext?.toDomain(),

        // Dealer-Level Fields
        visualAnalysis = visualAnalysis?.toDomain(),
        structuredServiceType = structuredServiceType,
        maintenanceSelections = maintenanceSelections?.map { it.toDomain() },
        repairSelections = repairSelections?.map { it.toDomain() },
        dealerNotes = dealerNotes,

        // Technician-Level Fields
        inspectionFindings = inspectionFindings?.map { it.toDomain() },
        partsTotal = partsTotal,
        laborTotal = laborTotal,
        quoteGrandTotal = quoteGrandTotal,

        // Technician Work Order
        technicianWorkOrder = technicianWorkOrder?.toDomain(),

        // Cost Estimation
        estimatedCostRange = estimatedCostRange?.let {
            CostRange(minInr = it.minInr, maxInr = it.maxInr)
        },

        // Vehicle Check-In Fields
        fuelLevelAtArrival = fuelLevelAtArrival?.let {
            try { FuelLevel.valueOf(it.uppercase()) } catch (e: Exception) { null }
        },
        preServiceCondition = preServiceCondition?.toDomain(),
        expectedDeliveryAt = expectedDeliveryAt,

        // Technician Acknowledgement
        technicianAcknowledgementAt = technicianAcknowledgementAt,

        // Service Closure Fields
        completedWork = completedWork?.map { it.toDomain() },
        partsActuallyUsed = partsActuallyUsed?.map { it.toDomain() },
        oldPartsReturnStatus = oldPartsReturnStatus?.map { it.toDomain() },
        testDriveCompleted = testDriveCompleted,
        testDriveNotes = testDriveNotes,
        warrantyType = warrantyType?.let {
            try { WarrantyType.valueOf(it.uppercase()) } catch (e: Exception) { null }
        },

        // Delivery Fields
        actualDeliveryAt = actualDeliveryAt,
        deliveryAcknowledgedAt = deliveryAcknowledgedAt
    )
}

fun JobCardIssueResponse.toDomain(): JobCardIssue {
    return JobCardIssue(
        id = id,
        rawText = rawText,
        normalizedText = normalizedText,
        categoryName = categoryName,
        severity = severity?.let {
            try { SeverityLevel.valueOf(it.uppercase()) } catch (e: Exception) { null }
        },
        rootCause = rootCause,
        recommendedSolution = recommendedSolution,
        estimatedLaborHours = estimatedLaborHours,
        partsEstimates = partsEstimates.map { it.toDomain() },
        isAiGenerated = isAiGenerated
    )
}

fun PartEstimateResponse.toDomain(): PartEstimate {
    return PartEstimate(
        id = id,
        partName = partName,
        partNumber = partNumber,
        quantity = quantity,
        unitPrice = unitPrice,
        totalPrice = totalPrice,
        isApproved = isApproved
    )
}

fun ServiceHistoryContextResponse.toDomain(): ServiceHistoryContext {
    return ServiceHistoryContext(
        totalVisits = totalVisits,
        lastVisitDate = lastVisitDate,
        previousIssues = previousIssues
    )
}

fun MaintenanceSelectionResponse.toDomain(): MaintenanceSelection {
    return MaintenanceSelection(
        id = id,
        name = name,
        selected = selected,
        aiSuggested = aiSuggested
    )
}

fun RepairSelectionResponse.toDomain(): RepairSelection {
    return RepairSelection(
        id = id,
        name = name,
        selected = selected,
        aiSuggested = aiSuggested
    )
}

fun InspectionFindingResponse.toDomain(): InspectionFinding {
    return InspectionFinding(
        itemName = itemName
            ?: checklistItemId?.replace("_", " ")?.replaceFirstChar { it.uppercase() }
            ?: "Unknown Item",
        status = try {
            InspectionStatus.valueOf(status.uppercase().replace("-", "_").replace(" ", "_"))
        } catch (e: Exception) {
            InspectionStatus.OK
        },
        reading = reading,
        severity = severity,
        notes = notes,
        parts = parts?.map { it.toDomain() },
        laborHours = laborHours
    )
}

fun PartItemResponse.toDomain(): PartItem {
    return PartItem(
        name = name,
        price = price,
        quantity = quantity
    )
}

// =====================================================
// VLM Analysis Mappers
// =====================================================
fun VisualAnalysisResponse.toDomain(): VisualAnalysis {
    return VisualAnalysis(
        damageDescriptions = damageDescriptions?.map { it.toDomainDamage() },
        visibleParts = visibleParts?.map { it.toDomainPart() },
        safetyConcerns = safetyConcerns,
        recommendedChecks = recommendedChecks,
        overallCondition = overallCondition,
        confidence = confidence
    )
}

fun com.vehicleservice.jobcard.data.remote.dto.DamageDescription.toDomainDamage(): com.vehicleservice.jobcard.domain.model.DamageDescription {
    return com.vehicleservice.jobcard.domain.model.DamageDescription(
        description = description,
        location = location,
        severity = severity
    )
}

fun com.vehicleservice.jobcard.data.remote.dto.VisiblePart.toDomainPart(): com.vehicleservice.jobcard.domain.model.VisiblePart {
    return com.vehicleservice.jobcard.domain.model.VisiblePart(
        partName = partName,
        condition = condition,
        notes = notes
    )
}

// =====================================================
// Technician Work Order Mappers
// =====================================================
fun WorkOrderResponse.toDomain(): TechnicianWorkOrder {
    return TechnicianWorkOrder(
        customerInfo = customerInfo?.let {
            com.vehicleservice.jobcard.domain.model.WorkOrderCustomerInfo(
                name = it.name,
                phone = it.phone,
                vehicle = it.vehicle,
                mileage = it.mileage
            )
        },
        problemSummary = problemSummary,
        rootCauseAnalysis = rootCauseAnalysis?.map {
            RootCause(
                cause = it.cause,
                confidence = it.confidence,
                explanation = it.explanation
            )
        },
        actionItems = actionItems?.map {
            WorkOrderAction(
                task = it.task,
                priority = it.priority,
                partsNeeded = it.partsNeeded?.map { part ->
                    WorkOrderPart(
                        name = part.name,
                        estimatedPriceInr = part.estimatedPriceInr,
                        quantity = part.quantity
                    )
                },
                estimatedLaborHours = it.estimatedLaborHours,
                estimatedTime = it.estimatedTime
            )
        },
        repairInstructions = repairInstructions?.map {
            RepairStep(
                step = it.step,
                title = it.title,
                details = it.details
            )
        },
        estimatedTotalTime = estimatedTotalTime,
        safetyNotes = safetyNotes,
        costEstimate = costEstimate?.let {
            WorkOrderCostEstimate(
                partsTotalInr = it.partsTotalInr,
                laborHours = it.laborHours,
                laborRatePerHourInr = it.laborRatePerHourInr,
                laborTotalInr = it.laborTotalInr,
                subtotalInr = it.subtotalInr,
                gstPercent = it.gstPercent,
                gstAmountInr = it.gstAmountInr,
                grandTotalInr = it.grandTotalInr
            )
        }
    )
}

// =====================================================
// Guided Repair Steps Mappers
// =====================================================
fun GuidedStepsResponse.toDomain(): GuidedRepairSession {
    return GuidedRepairSession(
        jobCardId = jobCardId,
        vehicle = vehicle,
        totalSteps = totalSteps,
        totalEstimatedMinutes = totalEstimatedMinutes,
        steps = steps.map { it.toDomain() }
    )
}

fun GuidedStepDto.toDomain(): GuidedStep {
    return GuidedStep(
        stepNumber = stepNumber,
        actionItemIndex = actionItemIndex,
        actionItemTitle = actionItemTitle,
        title = title,
        instruction = instruction,
        toolRequired = toolRequired,
        safetyWarning = safetyWarning,
        estimatedMinutes = estimatedMinutes,
        photoRequired = photoRequired ?: false,
        imageUrl = imageUrl
    )
}

// =====================================================
// Vehicle Check-In & Operational Control Mappers
// =====================================================

fun PreServiceConditionResponse.toDomain(): PreServiceCondition {
    return PreServiceCondition(
        exteriorNotes = exteriorNotes,
        interiorNotes = interiorNotes,
        bodyMarks = bodyMarks?.map { it.toDomain() },
        photos = photos,
        comments = comments
    )
}

fun BodyMarkResponse.toDomain(): BodyMark {
    return BodyMark(
        location = location,
        type = type,
        notes = notes,
        view = view,
        x = x,
        y = y,
        description = description,
        severity = severity,
        aiDetected = aiDetected ?: false
    )
}

fun CompletedWorkItemResponse.toDomain(): CompletedWorkItem {
    return CompletedWorkItem(
        findingId = findingId,
        actionDone = actionDone,
        notes = notes,
        completedAt = completedAt
    )
}

fun ActualPartUsedResponse.toDomain(): ActualPartUsed {
    return ActualPartUsed(
        partName = partName,
        partNumber = partNumber,
        quantity = quantity,
        unitPrice = unitPrice,
        warrantyCovered = warrantyCovered
    )
}

fun OldPartReturnResponse.toDomain(): OldPartReturn {
    return OldPartReturn(
        partName = partName,
        returnedToCustomer = returnedToCustomer,
        notes = notes
    )
}
