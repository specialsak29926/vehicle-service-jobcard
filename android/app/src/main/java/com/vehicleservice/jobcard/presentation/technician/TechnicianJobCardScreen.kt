package com.vehicleservice.jobcard.presentation.technician

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import com.vehicleservice.jobcard.domain.model.*

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun TechnicianJobCardScreen(
    viewModel: TechnicianJobCardViewModel = hiltViewModel(),
    onNavigateBack: () -> Unit,
    onNavigateToGuidedRepair: (String) -> Unit = {}
) {
    val state by viewModel.state.collectAsState()

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Work Order") },
                navigationIcon = {
                    IconButton(onClick = onNavigateBack) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back")
                    }
                },
                actions = {
                    // Status badge in app bar
                    state.jobCard?.let { jobCard ->
                        Surface(
                            shape = RoundedCornerShape(4.dp),
                            color = MaterialTheme.colorScheme.primaryContainer
                        ) {
                            Text(
                                text = jobCard.status.name.replace("_", " "),
                                modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp),
                                style = MaterialTheme.typography.labelSmall,
                                color = MaterialTheme.colorScheme.onPrimaryContainer
                            )
                        }
                        Spacer(modifier = Modifier.width(8.dp))
                    }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.tertiaryContainer
                )
            )
        }
    ) { paddingValues ->
        when {
            state.isLoading && state.jobCard == null -> {
                Box(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(paddingValues),
                    contentAlignment = Alignment.Center
                ) {
                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                        CircularProgressIndicator()
                        Spacer(modifier = Modifier.height(16.dp))
                        Text("Loading work order...", style = MaterialTheme.typography.bodyMedium)
                    }
                }
            }
            state.error != null && state.jobCard == null -> {
                Box(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(paddingValues),
                    contentAlignment = Alignment.Center
                ) {
                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                        Icon(
                            Icons.Default.Error,
                            contentDescription = null,
                            modifier = Modifier.size(48.dp),
                            tint = MaterialTheme.colorScheme.error
                        )
                        Spacer(modifier = Modifier.height(16.dp))
                        Text(state.error ?: "Error loading job card")
                        Spacer(modifier = Modifier.height(16.dp))
                        Button(onClick = { viewModel.loadJobCard() }) {
                            Text("Retry")
                        }
                    }
                }
            }
            state.jobCard != null -> {
                WorkOrderContent(
                    state = state,
                    onCompleteInspection = viewModel::completeInspection,
                    onStartGuidedRepair = {
                        state.jobCard?.id?.let { onNavigateToGuidedRepair(it) }
                    },
                    modifier = Modifier.padding(paddingValues)
                )
            }
        }
    }

    // Error snackbar
    if (state.error != null && state.jobCard != null) {
        LaunchedEffect(state.error) {
            kotlinx.coroutines.delay(3000)
            viewModel.clearError()
        }
    }

    // Success dialog
    if (state.submitSuccess) {
        AlertDialog(
            onDismissRequest = { onNavigateBack() },
            icon = { Icon(Icons.Default.CheckCircle, contentDescription = null, tint = Color(0xFF4CAF50)) },
            title = { Text("Inspection Complete") },
            text = { Text("Work order completed successfully.") },
            confirmButton = {
                Button(onClick = onNavigateBack) {
                    Text("OK")
                }
            }
        )
    }
}

@Composable
private fun WorkOrderContent(
    state: TechnicianJobCardState,
    onCompleteInspection: () -> Unit,
    onStartGuidedRepair: () -> Unit = {},
    modifier: Modifier = Modifier
) {
    val jobCard = state.jobCard ?: return
    val workOrder = state.workOrder

    LazyColumn(
        modifier = modifier.fillMaxSize(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        // ═══════════════════════════════════════════════════════════════
        // SECTION 1: CUSTOMER INFO
        // ═══════════════════════════════════════════════════════════════
        item {
            WorkOrderSection(
                title = "Customer Info",
                icon = Icons.Default.Person
            ) {
                val customerName = workOrder?.customerInfo?.name
                    ?: jobCard.customerName ?: "Unknown Customer"
                val customerPhone = workOrder?.customerInfo?.phone
                    ?: jobCard.customerPhone ?: ""
                val vehicleInfo = workOrder?.customerInfo?.vehicle ?: buildString {
                    jobCard.vehicleMakeCollected?.let { append(it) }
                    jobCard.vehicleModelCollected?.let {
                        if (isNotEmpty()) append(" ")
                        append(it)
                    }
                    jobCard.vehicleRegistrationCollected?.let {
                        if (isNotEmpty()) append(" - ")
                        append(it)
                    }
                }.ifEmpty { "Vehicle not specified" }
                val mileage = workOrder?.customerInfo?.mileage
                    ?: jobCard.vehicleMileageCollected?.let { "$it km" }

                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Column {
                        Text(
                            text = customerName,
                            style = MaterialTheme.typography.titleMedium,
                            fontWeight = FontWeight.Bold
                        )
                        if (customerPhone.isNotEmpty()) {
                            Text(
                                text = customerPhone,
                                style = MaterialTheme.typography.bodyMedium,
                                color = MaterialTheme.colorScheme.onSurfaceVariant
                            )
                        }
                    }
                    // Priority badge
                    jobCard.priorityLevel?.let { priority ->
                        val (bgColor, label) = when (priority) {
                            PriorityLevel.CRITICAL -> Color(0xFFF44336) to "CRITICAL"
                            PriorityLevel.HIGH -> Color(0xFFFF9800) to "HIGH"
                            PriorityLevel.MEDIUM -> Color(0xFF2196F3) to "MEDIUM"
                            PriorityLevel.LOW -> Color(0xFF4CAF50) to "LOW"
                        }
                        Surface(
                            shape = RoundedCornerShape(4.dp),
                            color = bgColor
                        ) {
                            Text(
                                text = label,
                                modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp),
                                style = MaterialTheme.typography.labelSmall,
                                fontWeight = FontWeight.Bold,
                                color = Color.White
                            )
                        }
                    }
                }

                Spacer(modifier = Modifier.height(8.dp))
                InfoRow(icon = Icons.Default.DirectionsCar, text = vehicleInfo)
                mileage?.let {
                    InfoRow(icon = Icons.Default.Speed, text = "Mileage: $it")
                }
            }
        }

        // ═══════════════════════════════════════════════════════════════
        // SECTION 2: PROBLEM
        // ═══════════════════════════════════════════════════════════════
        item {
            val problemSummary = workOrder?.problemSummary
                ?: jobCard.aiSummary
                ?: jobCard.rawCustomerComplaint
                ?: "No problem description available"

            WorkOrderSection(
                title = "Problem",
                icon = Icons.Default.ReportProblem,
                containerColor = MaterialTheme.colorScheme.errorContainer.copy(alpha = 0.2f)
            ) {
                Text(
                    text = problemSummary,
                    style = MaterialTheme.typography.bodyLarge
                )

                // Show raw complaint if different from summary
                if (workOrder?.problemSummary != null && jobCard.rawCustomerComplaint != null) {
                    Spacer(modifier = Modifier.height(8.dp))
                    Text(
                        text = "Original complaint:",
                        style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                    Text(
                        text = jobCard.rawCustomerComplaint,
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                }
            }
        }

        // ═══════════════════════════════════════════════════════════════
        // SECTION 3: ROOT CAUSE ANALYSIS
        // ═══════════════════════════════════════════════════════════════
        val rootCauses = workOrder?.rootCauseAnalysis
        if (!rootCauses.isNullOrEmpty()) {
            item {
                WorkOrderSection(
                    title = "Root Cause Analysis",
                    icon = Icons.Default.Search,
                    containerColor = MaterialTheme.colorScheme.tertiaryContainer.copy(alpha = 0.3f)
                ) {
                    rootCauses.forEachIndexed { index, cause ->
                        if (index > 0) {
                            Spacer(modifier = Modifier.height(12.dp))
                            HorizontalDivider()
                            Spacer(modifier = Modifier.height(12.dp))
                        }

                        Row(verticalAlignment = Alignment.Top) {
                            Icon(
                                Icons.Default.Warning,
                                contentDescription = null,
                                modifier = Modifier.size(20.dp),
                                tint = when (cause.confidence?.lowercase()) {
                                    "high" -> Color(0xFFF44336)
                                    "medium" -> Color(0xFFFF9800)
                                    else -> Color(0xFF2196F3)
                                }
                            )
                            Spacer(modifier = Modifier.width(8.dp))
                            Column {
                                Row(verticalAlignment = Alignment.CenterVertically) {
                                    Text(
                                        text = cause.cause ?: "Unknown cause",
                                        style = MaterialTheme.typography.bodyLarge,
                                        fontWeight = FontWeight.SemiBold,
                                        modifier = Modifier.weight(1f)
                                    )
                                    cause.confidence?.let { conf ->
                                        Spacer(modifier = Modifier.width(8.dp))
                                        Surface(
                                            shape = RoundedCornerShape(4.dp),
                                            color = when (conf.lowercase()) {
                                                "high" -> Color(0xFFF44336)
                                                "medium" -> Color(0xFFFF9800)
                                                else -> Color(0xFF2196F3)
                                            }
                                        ) {
                                            Text(
                                                text = conf.uppercase(),
                                                modifier = Modifier.padding(horizontal = 6.dp, vertical = 2.dp),
                                                style = MaterialTheme.typography.labelSmall,
                                                color = Color.White
                                            )
                                        }
                                    }
                                }

                                cause.explanation?.let { explanation ->
                                    Spacer(modifier = Modifier.height(4.dp))
                                    Text(
                                        text = explanation,
                                        style = MaterialTheme.typography.bodyMedium,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant
                                    )
                                }
                            }
                        }
                    }
                }
            }
        }

        // ═══════════════════════════════════════════════════════════════
        // SECTION 4: ACTION ITEMS (What To Do)
        // ═══════════════════════════════════════════════════════════════
        val actions = workOrder?.actionItems
        if (!actions.isNullOrEmpty()) {
            item {
                WorkOrderSection(
                    title = "What To Do",
                    icon = Icons.Default.Checklist,
                    containerColor = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.2f)
                ) {
                    actions.forEachIndexed { index, action ->
                        if (index > 0) Spacer(modifier = Modifier.height(12.dp))

                        Row(verticalAlignment = Alignment.Top) {
                            // Number badge
                            Surface(
                                shape = RoundedCornerShape(4.dp),
                                color = MaterialTheme.colorScheme.primary
                            ) {
                                Text(
                                    text = "${index + 1}",
                                    modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp),
                                    style = MaterialTheme.typography.labelMedium,
                                    fontWeight = FontWeight.Bold,
                                    color = MaterialTheme.colorScheme.onPrimary
                                )
                            }
                            Spacer(modifier = Modifier.width(12.dp))

                            Column(modifier = Modifier.weight(1f)) {
                                Row(verticalAlignment = Alignment.CenterVertically) {
                                    Text(
                                        text = action.task ?: "Task",
                                        style = MaterialTheme.typography.bodyLarge,
                                        fontWeight = FontWeight.SemiBold,
                                        modifier = Modifier.weight(1f)
                                    )
                                    // Priority chip
                                    action.priority?.let { priority ->
                                        Spacer(modifier = Modifier.width(8.dp))
                                        val chipColor = when (priority.lowercase()) {
                                            "critical" -> Color(0xFFF44336)
                                            "high" -> Color(0xFFFF9800)
                                            "medium" -> Color(0xFF2196F3)
                                            else -> Color(0xFF4CAF50)
                                        }
                                        Surface(
                                            shape = RoundedCornerShape(4.dp),
                                            color = chipColor
                                        ) {
                                            Text(
                                                text = priority.uppercase(),
                                                modifier = Modifier.padding(horizontal = 6.dp, vertical = 2.dp),
                                                style = MaterialTheme.typography.labelSmall,
                                                color = Color.White
                                            )
                                        }
                                    }
                                }

                                // Parts needed (with prices)
                                if (!action.partsNeeded.isNullOrEmpty()) {
                                    Spacer(modifier = Modifier.height(4.dp))
                                    action.partsNeeded.forEach { part ->
                                        Row(
                                            modifier = Modifier.fillMaxWidth(),
                                            verticalAlignment = Alignment.CenterVertically
                                        ) {
                                            Icon(
                                                Icons.Default.Build,
                                                contentDescription = null,
                                                modifier = Modifier.size(14.dp),
                                                tint = MaterialTheme.colorScheme.secondary
                                            )
                                            Spacer(modifier = Modifier.width(4.dp))
                                            val partText = buildString {
                                                append(part.name ?: "Part")
                                                val qty = part.quantity ?: 1
                                                if (qty > 1) append(" x$qty")
                                            }
                                            Text(
                                                text = partText,
                                                style = MaterialTheme.typography.bodySmall,
                                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                                modifier = Modifier.weight(1f)
                                            )
                                            part.estimatedPriceInr?.let { price ->
                                                Text(
                                                    text = "Rs. ${"%,.0f".format(price * (part.quantity ?: 1))}",
                                                    style = MaterialTheme.typography.bodySmall,
                                                    fontWeight = FontWeight.Medium,
                                                    color = MaterialTheme.colorScheme.primary
                                                )
                                            }
                                        }
                                    }
                                }

                                // Time estimate
                                action.estimatedTime?.let { time ->
                                    Spacer(modifier = Modifier.height(2.dp))
                                    Row(verticalAlignment = Alignment.CenterVertically) {
                                        Icon(
                                            Icons.Default.Schedule,
                                            contentDescription = null,
                                            modifier = Modifier.size(14.dp),
                                            tint = MaterialTheme.colorScheme.secondary
                                        )
                                        Spacer(modifier = Modifier.width(4.dp))
                                        Text(
                                            text = "Time: $time",
                                            style = MaterialTheme.typography.bodySmall,
                                            color = MaterialTheme.colorScheme.onSurfaceVariant
                                        )
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }

        // ═══════════════════════════════════════════════════════════════
        // SECTION 5: HOW TO DO IT (Repair Instructions)
        // ═══════════════════════════════════════════════════════════════
        val instructions = workOrder?.repairInstructions
        if (!instructions.isNullOrEmpty()) {
            item {
                WorkOrderSection(
                    title = "How To Do It",
                    icon = Icons.Default.MenuBook,
                    containerColor = MaterialTheme.colorScheme.secondaryContainer.copy(alpha = 0.2f)
                ) {
                    instructions.forEachIndexed { index, instruction ->
                        if (index > 0) {
                            Spacer(modifier = Modifier.height(12.dp))
                            HorizontalDivider()
                            Spacer(modifier = Modifier.height(12.dp))
                        }

                        Column {
                            Text(
                                text = "Step ${instruction.step ?: (index + 1)}: ${instruction.title ?: ""}",
                                style = MaterialTheme.typography.bodyLarge,
                                fontWeight = FontWeight.Bold,
                                color = MaterialTheme.colorScheme.primary
                            )
                            Spacer(modifier = Modifier.height(4.dp))
                            Text(
                                text = instruction.details ?: "",
                                style = MaterialTheme.typography.bodyMedium
                            )
                        }
                    }
                }
            }
        }

        // ═══════════════════════════════════════════════════════════════
        // SECTION 6: SAFETY NOTES
        // ═══════════════════════════════════════════════════════════════
        val safetyNotes = workOrder?.safetyNotes
        if (!safetyNotes.isNullOrEmpty()) {
            item {
                WorkOrderSection(
                    title = "Safety Notes",
                    icon = Icons.Default.HealthAndSafety,
                    containerColor = Color(0xFFFFF3E0) // light amber
                ) {
                    safetyNotes.forEach { note ->
                        Row(
                            modifier = Modifier.padding(vertical = 4.dp),
                            verticalAlignment = Alignment.Top
                        ) {
                            Icon(
                                Icons.Default.Warning,
                                contentDescription = null,
                                modifier = Modifier.size(18.dp),
                                tint = Color(0xFFE65100)
                            )
                            Spacer(modifier = Modifier.width(8.dp))
                            Text(
                                text = note,
                                style = MaterialTheme.typography.bodyMedium,
                                color = Color(0xFF4E342E)
                            )
                        }
                    }
                }
            }
        }

        // ═══════════════════════════════════════════════════════════════
        // SECTION 7: COST ESTIMATE
        // ═══════════════════════════════════════════════════════════════
        val costEstimate = workOrder?.costEstimate
        if (costEstimate != null && costEstimate.grandTotalInr != null) {
            item {
                WorkOrderSection(
                    title = "Cost Estimate",
                    icon = Icons.Default.Payments,
                    containerColor = Color(0xFFE8F5E9) // light green
                ) {
                    // Parts breakdown from action items
                    val allParts = workOrder.actionItems?.flatMap { action ->
                        action.partsNeeded?.mapNotNull { part ->
                            if (part.name != null && part.estimatedPriceInr != null) {
                                Triple(part.name, part.estimatedPriceInr, part.quantity ?: 1)
                            } else null
                        } ?: emptyList()
                    } ?: emptyList()

                    if (allParts.isNotEmpty()) {
                        Text(
                            text = "Parts",
                            style = MaterialTheme.typography.labelMedium,
                            fontWeight = FontWeight.SemiBold,
                            color = Color(0xFF2E7D32)
                        )
                        Spacer(modifier = Modifier.height(4.dp))
                        allParts.forEach { (name, price, qty) ->
                            Row(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .padding(vertical = 2.dp),
                                horizontalArrangement = Arrangement.SpaceBetween
                            ) {
                                Text(
                                    text = if (qty > 1) "$name x$qty" else name,
                                    style = MaterialTheme.typography.bodySmall,
                                    modifier = Modifier.weight(1f)
                                )
                                Text(
                                    text = "Rs. ${"%,.0f".format(price * qty)}",
                                    style = MaterialTheme.typography.bodySmall,
                                    fontWeight = FontWeight.Medium
                                )
                            }
                        }
                        Spacer(modifier = Modifier.height(4.dp))
                        HorizontalDivider()
                        Spacer(modifier = Modifier.height(4.dp))
                    }

                    // Parts Total
                    costEstimate.partsTotalInr?.let { partsTotal ->
                        CostRow(label = "Parts Total", amount = partsTotal)
                    }

                    // Labor
                    val laborDesc = buildString {
                        append("Labor")
                        costEstimate.laborHours?.let { hours ->
                            append(" (${"%,.1f".format(hours)} hrs")
                            costEstimate.laborRatePerHourInr?.let { rate ->
                                append(" x Rs. ${"%,.0f".format(rate)}")
                            }
                            append(")")
                        }
                    }
                    costEstimate.laborTotalInr?.let { laborTotal ->
                        CostRow(label = laborDesc, amount = laborTotal)
                    }

                    Spacer(modifier = Modifier.height(4.dp))
                    HorizontalDivider()
                    Spacer(modifier = Modifier.height(4.dp))

                    // Subtotal
                    costEstimate.subtotalInr?.let { subtotal ->
                        CostRow(label = "Subtotal", amount = subtotal)
                    }

                    // GST
                    val gstLabel = "GST${costEstimate.gstPercent?.let { " (${it.toInt()}%)" } ?: ""}"
                    costEstimate.gstAmountInr?.let { gst ->
                        CostRow(label = gstLabel, amount = gst)
                    }

                    Spacer(modifier = Modifier.height(6.dp))
                    HorizontalDivider(thickness = 2.dp, color = Color(0xFF2E7D32))
                    Spacer(modifier = Modifier.height(6.dp))

                    // Grand Total
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text(
                            text = "GRAND TOTAL",
                            style = MaterialTheme.typography.titleSmall,
                            fontWeight = FontWeight.Bold,
                            color = Color(0xFF1B5E20)
                        )
                        Text(
                            text = "Rs. ${"%,.0f".format(costEstimate.grandTotalInr)}",
                            style = MaterialTheme.typography.titleMedium,
                            fontWeight = FontWeight.Bold,
                            color = Color(0xFF1B5E20)
                        )
                    }
                }
            }
        }

        // ═══════════════════════════════════════════════════════════════
        // SECTION 8: ESTIMATED TIME + LOADING STATE (renumbered)
        // ═══════════════════════════════════════════════════════════════
        item {
            if (state.isLoadingWorkOrder) {
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    colors = CardDefaults.cardColors(
                        containerColor = MaterialTheme.colorScheme.surfaceVariant
                    )
                ) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(16.dp),
                        horizontalArrangement = Arrangement.Center,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        CircularProgressIndicator(modifier = Modifier.size(20.dp), strokeWidth = 2.dp)
                        Spacer(modifier = Modifier.width(12.dp))
                        Text(
                            text = "Generating AI work order...",
                            style = MaterialTheme.typography.bodyMedium,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }
            } else {
                workOrder?.estimatedTotalTime?.let { totalTime ->
                    Card(
                        modifier = Modifier.fillMaxWidth(),
                        colors = CardDefaults.cardColors(
                            containerColor = MaterialTheme.colorScheme.primaryContainer
                        )
                    ) {
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .padding(16.dp),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Icon(
                                    Icons.Default.Schedule,
                                    contentDescription = null,
                                    tint = MaterialTheme.colorScheme.onPrimaryContainer
                                )
                                Spacer(modifier = Modifier.width(8.dp))
                                Text(
                                    text = "Estimated Total Time",
                                    style = MaterialTheme.typography.labelLarge,
                                    color = MaterialTheme.colorScheme.onPrimaryContainer
                                )
                            }
                            Text(
                                text = totalTime,
                                style = MaterialTheme.typography.titleMedium,
                                fontWeight = FontWeight.Bold,
                                color = MaterialTheme.colorScheme.onPrimaryContainer
                            )
                        }
                    }
                }
            }
        }

        // ═══════════════════════════════════════════════════════════════
        // SECTION 9: START GUIDED REPAIR BUTTON
        // ═══════════════════════════════════════════════════════════════
        item {
            Spacer(modifier = Modifier.height(8.dp))

            OutlinedButton(
                onClick = onStartGuidedRepair,
                modifier = Modifier
                    .fillMaxWidth()
                    .height(52.dp),
                colors = ButtonDefaults.outlinedButtonColors(
                    contentColor = MaterialTheme.colorScheme.primary
                )
            ) {
                Icon(Icons.Default.PlayArrow, contentDescription = null)
                Spacer(modifier = Modifier.width(8.dp))
                Text(
                    "Start Guided Repair",
                    style = MaterialTheme.typography.titleMedium
                )
            }
        }

        // ═══════════════════════════════════════════════════════════════
        // SECTION 10: MARK AS COMPLETE BUTTON
        // ═══════════════════════════════════════════════════════════════
        item {
            Spacer(modifier = Modifier.height(8.dp))

            Button(
                onClick = onCompleteInspection,
                modifier = Modifier
                    .fillMaxWidth()
                    .height(56.dp),
                enabled = !state.isSubmitting,
                colors = ButtonDefaults.buttonColors(
                    containerColor = MaterialTheme.colorScheme.tertiary
                )
            ) {
                if (state.isSubmitting) {
                    CircularProgressIndicator(
                        modifier = Modifier.size(24.dp),
                        color = MaterialTheme.colorScheme.onTertiary
                    )
                } else {
                    Icon(Icons.Default.CheckCircle, contentDescription = null)
                    Spacer(modifier = Modifier.width(8.dp))
                    Text(
                        "Mark as Complete",
                        style = MaterialTheme.typography.titleMedium
                    )
                }
            }

            Spacer(modifier = Modifier.height(32.dp))
        }
    }
}

// ═══════════════════════════════════════════════════════════════════════════
// REUSABLE COMPONENTS
// ═══════════════════════════════════════════════════════════════════════════

@Composable
private fun WorkOrderSection(
    title: String,
    icon: ImageVector,
    containerColor: Color = MaterialTheme.colorScheme.surface,
    content: @Composable ColumnScope.() -> Unit
) {
    Card(
        modifier = Modifier.fillMaxWidth(),
        colors = CardDefaults.cardColors(containerColor = containerColor)
    ) {
        Column(modifier = Modifier.padding(16.dp)) {
            Row(
                verticalAlignment = Alignment.CenterVertically,
                modifier = Modifier.padding(bottom = 12.dp)
            ) {
                Icon(
                    imageVector = icon,
                    contentDescription = null,
                    tint = MaterialTheme.colorScheme.primary,
                    modifier = Modifier.size(24.dp)
                )
                Spacer(modifier = Modifier.width(8.dp))
                Text(
                    text = title,
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold
                )
            }
            HorizontalDivider(modifier = Modifier.padding(bottom = 12.dp))
            content()
        }
    }
}

@Composable
private fun InfoRow(
    icon: ImageVector,
    text: String
) {
    Row(
        modifier = Modifier.padding(vertical = 2.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Icon(
            imageVector = icon,
            contentDescription = null,
            modifier = Modifier.size(16.dp),
            tint = MaterialTheme.colorScheme.onSurfaceVariant
        )
        Spacer(modifier = Modifier.width(8.dp))
        Text(
            text = text,
            style = MaterialTheme.typography.bodyMedium
        )
    }
}

@Composable
private fun CostRow(
    label: String,
    amount: Double
) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .padding(vertical = 2.dp),
        horizontalArrangement = Arrangement.SpaceBetween
    ) {
        Text(
            text = label,
            style = MaterialTheme.typography.bodyMedium
        )
        Text(
            text = "Rs. ${"%,.0f".format(amount)}",
            style = MaterialTheme.typography.bodyMedium,
            fontWeight = FontWeight.Medium
        )
    }
}
