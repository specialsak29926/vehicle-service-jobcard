package com.vehicleservice.jobcard.presentation.jobcard

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import com.vehicleservice.jobcard.domain.model.CustomerType
import com.vehicleservice.jobcard.domain.model.InputType
import com.vehicleservice.jobcard.domain.model.JobCard
import com.vehicleservice.jobcard.domain.model.JobCardIssue
import com.vehicleservice.jobcard.domain.model.JobCardLevel
import com.vehicleservice.jobcard.domain.model.JobCardStatus
import com.vehicleservice.jobcard.domain.model.PriorityLevel
import com.vehicleservice.jobcard.domain.model.SeverityLevel

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun JobCardDetailScreen(
    viewModel: JobCardDetailViewModel = hiltViewModel(),
    onNavigateBack: () -> Unit
) {
    val state by viewModel.state.collectAsState()

    // Reject Dialog
    if (state.showRejectDialog) {
        AlertDialog(
            onDismissRequest = { viewModel.hideRejectDialog() },
            title = { Text("Reject Job Card") },
            text = {
                Column {
                    Text("Please provide a reason for rejection:")
                    Spacer(modifier = Modifier.height(8.dp))
                    OutlinedTextField(
                        value = state.rejectReason,
                        onValueChange = { viewModel.updateRejectReason(it) },
                        label = { Text("Reason") },
                        modifier = Modifier.fillMaxWidth(),
                        minLines = 3
                    )
                }
            },
            confirmButton = {
                Button(
                    onClick = { viewModel.rejectJobCard() },
                    colors = ButtonDefaults.buttonColors(
                        containerColor = MaterialTheme.colorScheme.error
                    )
                ) {
                    Text("Reject")
                }
            },
            dismissButton = {
                TextButton(onClick = { viewModel.hideRejectDialog() }) {
                    Text("Cancel")
                }
            }
        )
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = {
                    Text("Job Card #${state.jobCard?.id?.take(8) ?: ""}")
                },
                navigationIcon = {
                    IconButton(onClick = onNavigateBack) {
                        Icon(
                            imageVector = Icons.AutoMirrored.Filled.ArrowBack,
                            contentDescription = "Back"
                        )
                    }
                },
                actions = {
                    IconButton(onClick = { viewModel.loadJobCard() }) {
                        Icon(Icons.Default.Refresh, contentDescription = "Refresh")
                    }
                }
            )
        }
    ) { paddingValues ->
        Box(
            modifier = Modifier
                .fillMaxSize()
                .padding(paddingValues)
        ) {
            when {
                state.isLoading && state.jobCard == null -> {
                    CircularProgressIndicator(
                        modifier = Modifier.align(Alignment.Center)
                    )
                }
                state.error != null && state.jobCard == null -> {
                    Column(
                        modifier = Modifier
                            .fillMaxSize()
                            .padding(24.dp),
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.Center
                    ) {
                        Icon(
                            imageVector = Icons.Default.Error,
                            contentDescription = null,
                            modifier = Modifier.size(48.dp),
                            tint = MaterialTheme.colorScheme.error
                        )
                        Spacer(modifier = Modifier.height(16.dp))
                        Text(
                            text = state.error ?: "Unknown error",
                            color = MaterialTheme.colorScheme.error
                        )
                        Spacer(modifier = Modifier.height(16.dp))
                        Button(onClick = { viewModel.loadJobCard() }) {
                            Text("Retry")
                        }
                    }
                }
                state.jobCard != null -> {
                    JobCardContent(
                        jobCard = state.jobCard!!,
                        isLoading = state.isLoading,
                        onApprove = { viewModel.approveJobCard() },
                        onReject = { viewModel.showRejectDialog() }
                    )
                }
            }
        }
    }
}

@Composable
private fun JobCardContent(
    jobCard: JobCard,
    isLoading: Boolean,
    onApprove: () -> Unit,
    onReject: () -> Unit
) {
    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        // Status, Level, and Priority
        item {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                StatusChip(status = jobCard.status)
                jobCard.level?.let { level ->
                    LevelChip(level = level)
                }
                jobCard.priorityLevel?.let { priority ->
                    PriorityChip(priority = priority)
                }
            }
        }

        // Customer Info (for customer-level job cards)
        if (jobCard.customerName != null || jobCard.customerPhone != null) {
            item {
                Card(
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Column(
                        modifier = Modifier.padding(16.dp)
                    ) {
                        Row(
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Icon(
                                imageVector = Icons.Default.Person,
                                contentDescription = null,
                                tint = MaterialTheme.colorScheme.primary
                            )
                            Spacer(modifier = Modifier.width(8.dp))
                            Text(
                                text = "Customer",
                                style = MaterialTheme.typography.labelMedium,
                                color = MaterialTheme.colorScheme.outline
                            )
                            jobCard.customerType?.let { type ->
                                Spacer(modifier = Modifier.width(8.dp))
                                Surface(
                                    color = if (type == CustomerType.NEW)
                                        MaterialTheme.colorScheme.primaryContainer
                                    else
                                        MaterialTheme.colorScheme.tertiaryContainer,
                                    shape = MaterialTheme.shapes.small
                                ) {
                                    Text(
                                        text = type.name,
                                        modifier = Modifier.padding(horizontal = 8.dp, vertical = 2.dp),
                                        style = MaterialTheme.typography.labelSmall
                                    )
                                }
                            }
                        }
                        Spacer(modifier = Modifier.height(8.dp))
                        jobCard.customerName?.let { name ->
                            Text(
                                text = name,
                                style = MaterialTheme.typography.titleMedium,
                                fontWeight = FontWeight.Bold
                            )
                        }
                        jobCard.customerPhone?.let { phone ->
                            Row(
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Icon(
                                    imageVector = Icons.Default.Phone,
                                    contentDescription = null,
                                    modifier = Modifier.size(16.dp),
                                    tint = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                                Spacer(modifier = Modifier.width(4.dp))
                                Text(
                                    text = phone,
                                    style = MaterialTheme.typography.bodyMedium,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                            }
                        }
                    }
                }
            }
        }

        // Vehicle Info - Use collected fields first, then fall back to vehicle object
        item {
            Card(
                modifier = Modifier.fillMaxWidth()
            ) {
                Column(
                    modifier = Modifier.padding(16.dp)
                ) {
                    Text(
                        text = "Vehicle",
                        style = MaterialTheme.typography.labelMedium,
                        color = MaterialTheme.colorScheme.outline
                    )
                    Spacer(modifier = Modifier.height(8.dp))
                    Row(
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Icon(
                            imageVector = Icons.Default.DirectionsCar,
                            contentDescription = null,
                            tint = MaterialTheme.colorScheme.primary
                        )
                        Spacer(modifier = Modifier.width(12.dp))
                        Column {
                            // Use collected fields first, then vehicle object
                            val regNumber = jobCard.vehicleRegistrationCollected
                                ?: jobCard.vehicle?.registrationNumber
                                ?: "No Vehicle"
                            Text(
                                text = regNumber,
                                style = MaterialTheme.typography.titleMedium,
                                fontWeight = FontWeight.Bold
                            )

                            val make = jobCard.vehicleMakeCollected ?: jobCard.vehicle?.make
                            val model = jobCard.vehicleModelCollected ?: jobCard.vehicle?.model
                            val year = jobCard.vehicleYearCollected ?: jobCard.vehicle?.year

                            val vehicleDetails = listOfNotNull(
                                make,
                                model,
                                year?.toString()
                            ).joinToString(" ")
                            if (vehicleDetails.isNotBlank()) {
                                Text(
                                    text = vehicleDetails,
                                    style = MaterialTheme.typography.bodyMedium,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                            }

                            jobCard.vehicleMileageCollected?.let { mileage ->
                                Text(
                                    text = "Mileage: ${String.format("%,d", mileage)} km",
                                    style = MaterialTheme.typography.bodySmall,
                                    color = MaterialTheme.colorScheme.outline
                                )
                            }

                            // Show customer name from vehicle if not already shown above
                            if (jobCard.customerName == null) {
                                jobCard.vehicle?.customerName?.let { name ->
                                    Text(
                                        text = "Customer: $name",
                                        style = MaterialTheme.typography.bodySmall,
                                        color = MaterialTheme.colorScheme.outline
                                    )
                                }
                            }
                        }
                    }
                }
            }
        }

        // Raw Customer Complaint (Voice Transcription)
        val complaint = jobCard.rawCustomerComplaint ?: jobCard.textInput ?: jobCard.transcript
        if (complaint != null) {
            item {
                Card(
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Column(
                        modifier = Modifier.padding(16.dp)
                    ) {
                        Row(
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Icon(
                                imageVector = if (jobCard.inputType == InputType.AUDIO)
                                    Icons.Default.Mic else Icons.Default.Edit,
                                contentDescription = null,
                                tint = MaterialTheme.colorScheme.primary,
                                modifier = Modifier.size(20.dp)
                            )
                            Spacer(modifier = Modifier.width(8.dp))
                            Text(
                                text = "Customer Complaint",
                                style = MaterialTheme.typography.labelMedium,
                                color = MaterialTheme.colorScheme.outline
                            )
                        }
                        Spacer(modifier = Modifier.height(8.dp))
                        Text(
                            text = complaint,
                            style = MaterialTheme.typography.bodyMedium
                        )
                    }
                }
            }
        }

        // Customer Feedback (for returning customers)
        jobCard.customerFeedback?.let { feedback ->
            item {
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    colors = CardDefaults.cardColors(
                        containerColor = MaterialTheme.colorScheme.tertiaryContainer.copy(alpha = 0.5f)
                    )
                ) {
                    Column(
                        modifier = Modifier.padding(16.dp)
                    ) {
                        Text(
                            text = "Previous Service Feedback",
                            style = MaterialTheme.typography.labelMedium,
                            color = MaterialTheme.colorScheme.outline
                        )
                        Spacer(modifier = Modifier.height(8.dp))
                        Text(
                            text = feedback,
                            style = MaterialTheme.typography.bodyMedium
                        )
                    }
                }
            }
        }

        // Service History (for returning customers)
        jobCard.serviceHistoryContext?.let { history ->
            if ((history.totalVisits ?: 0) > 0) {
                item {
                    Card(
                        modifier = Modifier.fillMaxWidth(),
                        colors = CardDefaults.cardColors(
                            containerColor = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.5f)
                        )
                    ) {
                        Column(
                            modifier = Modifier.padding(16.dp)
                        ) {
                            Row(
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Icon(
                                    imageVector = Icons.Default.History,
                                    contentDescription = null,
                                    tint = MaterialTheme.colorScheme.primary
                                )
                                Spacer(modifier = Modifier.width(8.dp))
                                Text(
                                    text = "Service History",
                                    style = MaterialTheme.typography.labelMedium,
                                    color = MaterialTheme.colorScheme.outline
                                )
                            }
                            Spacer(modifier = Modifier.height(8.dp))
                            Text(
                                text = "Total visits: ${history.totalVisits}",
                                style = MaterialTheme.typography.bodyMedium
                            )
                            history.lastVisitDate?.let { date ->
                                Text(
                                    text = "Last visit: $date",
                                    style = MaterialTheme.typography.bodySmall,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                            }
                            history.previousIssues?.takeIf { it.isNotEmpty() }?.let { issues ->
                                Spacer(modifier = Modifier.height(8.dp))
                                Text(
                                    text = "Previous issues:",
                                    style = MaterialTheme.typography.labelSmall,
                                    color = MaterialTheme.colorScheme.outline
                                )
                                issues.forEach { issue ->
                                    Text(
                                        text = "• $issue",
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

        // AI Summary
        jobCard.aiSummary?.let { summary ->
            item {
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    colors = CardDefaults.cardColors(
                        containerColor = MaterialTheme.colorScheme.secondaryContainer
                    )
                ) {
                    Column(
                        modifier = Modifier.padding(16.dp)
                    ) {
                        Row(
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Icon(
                                imageVector = Icons.Default.AutoAwesome,
                                contentDescription = null,
                                tint = MaterialTheme.colorScheme.onSecondaryContainer
                            )
                            Spacer(modifier = Modifier.width(8.dp))
                            Text(
                                text = "AI Summary",
                                style = MaterialTheme.typography.labelMedium,
                                color = MaterialTheme.colorScheme.onSecondaryContainer
                            )
                        }
                        Spacer(modifier = Modifier.height(8.dp))
                        Text(
                            text = summary,
                            style = MaterialTheme.typography.bodyMedium,
                            color = MaterialTheme.colorScheme.onSecondaryContainer
                        )
                    }
                }
            }
        }

        // =====================================================
        // Dealer Level Fields
        // =====================================================

        // Service Type
        jobCard.structuredServiceType?.let { serviceType ->
            item {
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    colors = CardDefaults.cardColors(
                        containerColor = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.5f)
                    )
                ) {
                    Column(
                        modifier = Modifier.padding(16.dp)
                    ) {
                        Row(
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Icon(
                                imageVector = Icons.Default.Category,
                                contentDescription = null,
                                tint = MaterialTheme.colorScheme.primary
                            )
                            Spacer(modifier = Modifier.width(8.dp))
                            Text(
                                text = "Service Type",
                                style = MaterialTheme.typography.labelMedium,
                                color = MaterialTheme.colorScheme.outline
                            )
                        }
                        Spacer(modifier = Modifier.height(8.dp))
                        val displayServiceType = when (serviceType.lowercase()) {
                            "free_service_1" -> "Free Service (1st)"
                            "free_service_2" -> "Free Service (2nd)"
                            "free_service_3" -> "Free Service (3rd)"
                            "free_service", "free" -> "Free Service"
                            "paid_service", "paid" -> "Paid Service"
                            "other_repairs", "repairs", "repair" -> "Repairs"
                            else -> serviceType.replace("_", " ").replaceFirstChar { it.uppercase() }
                        }
                        Text(
                            text = displayServiceType,
                            style = MaterialTheme.typography.titleMedium,
                            fontWeight = FontWeight.Bold,
                            color = MaterialTheme.colorScheme.primary
                        )
                    }
                }
            }
        }

        // Maintenance Selections
        val maintenanceItems = jobCard.maintenanceSelections?.filter { it.selected }
        if (!maintenanceItems.isNullOrEmpty()) {
            item {
                Card(
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Column(
                        modifier = Modifier.padding(16.dp)
                    ) {
                        Row(
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Icon(
                                imageVector = Icons.Default.BuildCircle,
                                contentDescription = null,
                                tint = MaterialTheme.colorScheme.tertiary
                            )
                            Spacer(modifier = Modifier.width(8.dp))
                            Text(
                                text = "Maintenance Items (${maintenanceItems.size})",
                                style = MaterialTheme.typography.labelMedium,
                                color = MaterialTheme.colorScheme.outline
                            )
                        }
                        Spacer(modifier = Modifier.height(12.dp))
                        maintenanceItems.forEach { item ->
                            Row(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .padding(vertical = 4.dp),
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Icon(
                                    imageVector = Icons.Default.CheckCircle,
                                    contentDescription = null,
                                    modifier = Modifier.size(20.dp),
                                    tint = MaterialTheme.colorScheme.tertiary
                                )
                                Spacer(modifier = Modifier.width(8.dp))
                                Text(
                                    text = item.name,
                                    style = MaterialTheme.typography.bodyMedium
                                )
                                if (item.aiSuggested == true) {
                                    Spacer(modifier = Modifier.width(8.dp))
                                    Surface(
                                        color = MaterialTheme.colorScheme.secondaryContainer,
                                        shape = MaterialTheme.shapes.extraSmall
                                    ) {
                                        Text(
                                            text = "AI",
                                            modifier = Modifier.padding(horizontal = 6.dp, vertical = 2.dp),
                                            style = MaterialTheme.typography.labelSmall,
                                            color = MaterialTheme.colorScheme.onSecondaryContainer
                                        )
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }

        // Repair Selections
        val repairItems = jobCard.repairSelections?.filter { it.selected }
        if (!repairItems.isNullOrEmpty()) {
            item {
                Card(
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Column(
                        modifier = Modifier.padding(16.dp)
                    ) {
                        Row(
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Icon(
                                imageVector = Icons.Default.Handyman,
                                contentDescription = null,
                                tint = MaterialTheme.colorScheme.error
                            )
                            Spacer(modifier = Modifier.width(8.dp))
                            Text(
                                text = "Repair Items (${repairItems.size})",
                                style = MaterialTheme.typography.labelMedium,
                                color = MaterialTheme.colorScheme.outline
                            )
                        }
                        Spacer(modifier = Modifier.height(12.dp))
                        repairItems.forEach { item ->
                            Row(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .padding(vertical = 4.dp),
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Icon(
                                    imageVector = Icons.Default.Warning,
                                    contentDescription = null,
                                    modifier = Modifier.size(20.dp),
                                    tint = MaterialTheme.colorScheme.error
                                )
                                Spacer(modifier = Modifier.width(8.dp))
                                Text(
                                    text = item.name,
                                    style = MaterialTheme.typography.bodyMedium
                                )
                                if (item.aiSuggested == true) {
                                    Spacer(modifier = Modifier.width(8.dp))
                                    Surface(
                                        color = MaterialTheme.colorScheme.secondaryContainer,
                                        shape = MaterialTheme.shapes.extraSmall
                                    ) {
                                        Text(
                                            text = "AI",
                                            modifier = Modifier.padding(horizontal = 6.dp, vertical = 2.dp),
                                            style = MaterialTheme.typography.labelSmall,
                                            color = MaterialTheme.colorScheme.onSecondaryContainer
                                        )
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }

        // Issues
        if (jobCard.issues.isNotEmpty()) {
            item {
                Text(
                    text = "Issues (${jobCard.issues.size})",
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold
                )
            }

            items(jobCard.issues) { issue ->
                IssueCard(issue = issue)
            }
        }

        // Total Estimate
        jobCard.totalEstimatedCost?.let { cost ->
            item {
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
                        Text(
                            text = "Total Estimate",
                            style = MaterialTheme.typography.titleMedium,
                            color = MaterialTheme.colorScheme.onPrimaryContainer
                        )
                        Text(
                            text = "₹${String.format("%,.2f", cost)}",
                            style = MaterialTheme.typography.headlineSmall,
                            fontWeight = FontWeight.Bold,
                            color = MaterialTheme.colorScheme.onPrimaryContainer
                        )
                    }
                }
            }
        }

        // Action Buttons (only for REVIEW status)
        if (jobCard.status == JobCardStatus.REVIEW) {
            item {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    OutlinedButton(
                        onClick = onReject,
                        enabled = !isLoading,
                        modifier = Modifier.weight(1f),
                        colors = ButtonDefaults.outlinedButtonColors(
                            contentColor = MaterialTheme.colorScheme.error
                        )
                    ) {
                        Icon(Icons.Default.Close, contentDescription = null)
                        Spacer(modifier = Modifier.width(8.dp))
                        Text("Reject")
                    }

                    Button(
                        onClick = onApprove,
                        enabled = !isLoading,
                        modifier = Modifier.weight(1f)
                    ) {
                        if (isLoading) {
                            CircularProgressIndicator(
                                modifier = Modifier.size(24.dp),
                                color = MaterialTheme.colorScheme.onPrimary
                            )
                        } else {
                            Icon(Icons.Default.Check, contentDescription = null)
                            Spacer(modifier = Modifier.width(8.dp))
                            Text("Approve")
                        }
                    }
                }
            }
        }

        item {
            Spacer(modifier = Modifier.height(32.dp))
        }
    }
}

@Composable
private fun LevelChip(level: JobCardLevel) {
    val (containerColor, textColor) = when (level) {
        JobCardLevel.CUSTOMER -> Color(0xFF2196F3).copy(alpha = 0.2f) to Color(0xFF1565C0)
        JobCardLevel.DEALER -> Color(0xFF9C27B0).copy(alpha = 0.2f) to Color(0xFF6A1B9A)
        JobCardLevel.TECHNICIAN -> Color(0xFFFF9800).copy(alpha = 0.2f) to Color(0xFFE65100)
    }

    Surface(
        color = containerColor,
        shape = MaterialTheme.shapes.small
    ) {
        Text(
            text = level.name,
            modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp),
            style = MaterialTheme.typography.labelMedium,
            color = textColor
        )
    }
}

@Composable
private fun IssueCard(issue: JobCardIssue) {
    Card(
        modifier = Modifier.fillMaxWidth()
    ) {
        Column(
            modifier = Modifier.padding(16.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Column(modifier = Modifier.weight(1f)) {
                    issue.categoryName?.let { category ->
                        Text(
                            text = category,
                            style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.primary
                        )
                    }
                    Text(
                        text = issue.normalizedText ?: issue.rawText,
                        style = MaterialTheme.typography.bodyMedium,
                        fontWeight = FontWeight.Medium
                    )
                }
                issue.severity?.let { severity ->
                    SeverityChip(severity = severity)
                }
            }

            issue.rootCause?.let { rootCause ->
                Spacer(modifier = Modifier.height(8.dp))
                Text(
                    text = "Root Cause: $rootCause",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }

            issue.recommendedSolution?.let { solution ->
                Text(
                    text = "Solution: $solution",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }

            if (issue.partsEstimates.isNotEmpty()) {
                Spacer(modifier = Modifier.height(8.dp))
                HorizontalDivider()
                Spacer(modifier = Modifier.height(8.dp))
                Text(
                    text = "Parts Required",
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.outline
                )
                issue.partsEstimates.forEach { part ->
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(vertical = 4.dp),
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        Text(
                            text = "${part.partName} x${part.quantity}",
                            style = MaterialTheme.typography.bodySmall
                        )
                        Text(
                            text = "₹${String.format("%,.2f", part.totalPrice)}",
                            style = MaterialTheme.typography.bodySmall,
                            fontWeight = FontWeight.Medium
                        )
                    }
                }
            }

            issue.estimatedLaborHours?.let { hours ->
                Spacer(modifier = Modifier.height(8.dp))
                Text(
                    text = "Estimated Labor: ${hours}h",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }
        }
    }
}

@Composable
private fun StatusChip(status: JobCardStatus) {
    val (containerColor, textColor) = when (status) {
        JobCardStatus.UPLOADING, JobCardStatus.DRAFT -> MaterialTheme.colorScheme.surfaceVariant to MaterialTheme.colorScheme.onSurfaceVariant
        JobCardStatus.PROCESSING, JobCardStatus.AI_PROCESSING -> MaterialTheme.colorScheme.tertiaryContainer to MaterialTheme.colorScheme.onTertiaryContainer
        JobCardStatus.REVIEW, JobCardStatus.DEALER_REVIEW -> MaterialTheme.colorScheme.secondaryContainer to MaterialTheme.colorScheme.onSecondaryContainer
        JobCardStatus.APPROVED, JobCardStatus.COMPLETED -> Color(0xFF4CAF50).copy(alpha = 0.2f) to Color(0xFF2E7D32)
        JobCardStatus.REJECTED, JobCardStatus.CANCELLED -> MaterialTheme.colorScheme.errorContainer to MaterialTheme.colorScheme.onErrorContainer
        JobCardStatus.REOPENED -> MaterialTheme.colorScheme.primaryContainer to MaterialTheme.colorScheme.onPrimaryContainer
        JobCardStatus.CUSTOMER_SUBMITTED, JobCardStatus.READY_FOR_AI -> Color(0xFF03A9F4).copy(alpha = 0.2f) to Color(0xFF0277BD)
        JobCardStatus.READY_FOR_INSPECTION, JobCardStatus.INSPECTION_IN_PROGRESS -> Color(0xFFFF9800).copy(alpha = 0.2f) to Color(0xFFE65100)
        JobCardStatus.QUOTE_READY, JobCardStatus.AWAITING_APPROVAL -> Color(0xFF9C27B0).copy(alpha = 0.2f) to Color(0xFF6A1B9A)
        JobCardStatus.WORK_IN_PROGRESS -> Color(0xFF00BCD4).copy(alpha = 0.2f) to Color(0xFF00838F)
        JobCardStatus.WORK_COMPLETED, JobCardStatus.READY_FOR_DELIVERY -> Color(0xFF4CAF50).copy(alpha = 0.2f) to Color(0xFF2E7D32)
        JobCardStatus.DELIVERED -> Color(0xFF4CAF50).copy(alpha = 0.2f) to Color(0xFF1B5E20)
    }

    Surface(
        color = containerColor,
        shape = MaterialTheme.shapes.small
    ) {
        Text(
            text = status.name,
            modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp),
            style = MaterialTheme.typography.labelMedium,
            color = textColor
        )
    }
}

@Composable
private fun PriorityChip(priority: PriorityLevel) {
    val (containerColor, textColor, icon) = when (priority) {
        PriorityLevel.LOW -> Triple(
            Color(0xFF4CAF50).copy(alpha = 0.2f),
            Color(0xFF2E7D32),
            Icons.Default.ArrowDownward
        )
        PriorityLevel.MEDIUM -> Triple(
            Color(0xFFFFC107).copy(alpha = 0.2f),
            Color(0xFFF57C00),
            Icons.Default.Remove
        )
        PriorityLevel.HIGH -> Triple(
            Color(0xFFFF5722).copy(alpha = 0.2f),
            Color(0xFFD84315),
            Icons.Default.ArrowUpward
        )
        PriorityLevel.CRITICAL -> Triple(
            Color(0xFFF44336).copy(alpha = 0.2f),
            Color(0xFFC62828),
            Icons.Default.PriorityHigh
        )
    }

    Surface(
        color = containerColor,
        shape = MaterialTheme.shapes.small
    ) {
        Row(
            modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Icon(
                imageVector = icon,
                contentDescription = null,
                modifier = Modifier.size(14.dp),
                tint = textColor
            )
            Spacer(modifier = Modifier.width(4.dp))
            Text(
                text = priority.name,
                style = MaterialTheme.typography.labelSmall,
                color = textColor
            )
        }
    }
}

@Composable
private fun SeverityChip(severity: SeverityLevel) {
    val (containerColor, textColor) = when (severity) {
        SeverityLevel.LOW -> Color(0xFF4CAF50).copy(alpha = 0.2f) to Color(0xFF2E7D32)
        SeverityLevel.MEDIUM -> Color(0xFFFFC107).copy(alpha = 0.2f) to Color(0xFFF57C00)
        SeverityLevel.HIGH -> Color(0xFFFF5722).copy(alpha = 0.2f) to Color(0xFFD84315)
        SeverityLevel.CRITICAL -> Color(0xFFF44336).copy(alpha = 0.2f) to Color(0xFFC62828)
    }

    Surface(
        color = containerColor,
        shape = MaterialTheme.shapes.small
    ) {
        Text(
            text = severity.name,
            modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp),
            style = MaterialTheme.typography.labelSmall,
            color = textColor
        )
    }
}
