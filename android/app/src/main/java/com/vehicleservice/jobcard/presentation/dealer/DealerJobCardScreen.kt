package com.vehicleservice.jobcard.presentation.dealer

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.Send
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import com.vehicleservice.jobcard.domain.model.*

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DealerJobCardScreen(
    viewModel: DealerJobCardViewModel = hiltViewModel(),
    onNavigateBack: () -> Unit,
    onNavigateToCheckin: (String) -> Unit = {}
) {
    val state by viewModel.state.collectAsState()

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Dealer Job Card") },
                navigationIcon = {
                    IconButton(onClick = onNavigateBack) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back")
                    }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.primaryContainer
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
                    CircularProgressIndicator()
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
                DealerJobCardForm(
                    state = state,
                    onServiceTypeChange = viewModel::updateServiceType,
                    onMaintenanceToggle = viewModel::toggleMaintenance,
                    onRepairToggle = viewModel::toggleRepair,
                    onDealerNotesChange = viewModel::updateDealerNotes,
                    onSubmitToTechnician = viewModel::submitToTechnician,
                    onVehicleCheckin = { onNavigateToCheckin(state.jobCard!!.id) },
                    modifier = Modifier.padding(paddingValues)
                )
            }
        }
    }

    // Success dialog
    if (state.submitSuccess) {
        AlertDialog(
            onDismissRequest = { onNavigateBack() },
            icon = { Icon(Icons.Default.CheckCircle, contentDescription = null, tint = Color(0xFF4CAF50)) },
            title = { Text("Submitted Successfully") },
            text = { Text("Job card has been sent to the technician for inspection.") },
            confirmButton = {
                Button(onClick = onNavigateBack) {
                    Text("OK")
                }
            }
        )
    }
}

@Composable
private fun DealerJobCardForm(
    state: DealerJobCardState,
    onServiceTypeChange: (String) -> Unit,
    onMaintenanceToggle: (String) -> Unit,
    onRepairToggle: (String) -> Unit,
    onDealerNotesChange: (String) -> Unit,
    onSubmitToTechnician: () -> Unit,
    onVehicleCheckin: () -> Unit,
    modifier: Modifier = Modifier
) {
    val jobCard = state.jobCard ?: return

    LazyColumn(
        modifier = modifier.fillMaxSize(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        // ═══════════════════════════════════════════════════════════════════
        // SECTION 1: CUSTOMER INFORMATION
        // ═══════════════════════════════════════════════════════════════════
        item {
            FormSection(
                title = "Customer Information",
                icon = Icons.Default.Person
            ) {
                FormRow(label = "Name", value = jobCard.customerName ?: "Not provided")
                FormRow(label = "Phone", value = jobCard.customerPhone ?: "Not provided")
                FormRow(
                    label = "Customer Type",
                    value = when (jobCard.customerType) {
                        CustomerType.NEW -> "New Customer"
                        CustomerType.RETURNING -> "Returning Customer"
                        null -> "Unknown"
                    },
                    valueColor = if (jobCard.customerType == CustomerType.RETURNING)
                        MaterialTheme.colorScheme.primary else null
                )
            }
        }

        // ═══════════════════════════════════════════════════════════════════
        // SECTION 2: VEHICLE INFORMATION
        // ═══════════════════════════════════════════════════════════════════
        item {
            FormSection(
                title = "Vehicle Information",
                icon = Icons.Default.DirectionsCar
            ) {
                FormRow(
                    label = "Registration",
                    value = jobCard.vehicleRegistrationCollected
                        ?: jobCard.vehicle?.registrationNumber
                        ?: "Not provided",
                    isHighlighted = true
                )
                FormRow(
                    label = "Make",
                    value = jobCard.vehicleMakeCollected
                        ?: jobCard.vehicle?.make
                        ?: "Not provided"
                )
                FormRow(
                    label = "Model",
                    value = jobCard.vehicleModelCollected
                        ?: jobCard.vehicle?.model
                        ?: "Not provided"
                )
                FormRow(
                    label = "Year",
                    value = (jobCard.vehicleYearCollected
                        ?: jobCard.vehicle?.year)?.toString()
                        ?: "Not provided"
                )
                FormRow(
                    label = "Mileage",
                    value = jobCard.vehicleMileageCollected?.let {
                        "${String.format("%,d", it)} km"
                    } ?: "Not provided"
                )
            }
        }

        // ═══════════════════════════════════════════════════════════════════
        // SECTION 3: CUSTOMER COMPLAINT
        // ═══════════════════════════════════════════════════════════════════
        item {
            FormSection(
                title = "Customer Complaint",
                icon = Icons.Default.RecordVoiceOver
            ) {
                val complaint = jobCard.rawCustomerComplaint
                    ?: jobCard.textInput
                    ?: jobCard.transcript
                    ?: "No complaint recorded"

                Card(
                    colors = CardDefaults.cardColors(
                        containerColor = MaterialTheme.colorScheme.surfaceVariant
                    ),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text(
                        text = complaint,
                        modifier = Modifier.padding(12.dp),
                        style = MaterialTheme.typography.bodyMedium
                    )
                }
            }
        }

        // ═══════════════════════════════════════════════════════════════════
        // SECTION 4: AI ANALYSIS (if available)
        // ═══════════════════════════════════════════════════════════════════
        if (jobCard.aiSummary != null) {
            item {
                FormSection(
                    title = "AI Text Analysis",
                    icon = Icons.Default.AutoAwesome,
                    containerColor = MaterialTheme.colorScheme.secondaryContainer.copy(alpha = 0.3f)
                ) {
                    Text(
                        text = jobCard.aiSummary,
                        style = MaterialTheme.typography.bodyMedium
                    )
                }
            }
        }

        // ═══════════════════════════════════════════════════════════════════
        // SECTION 4B: VLM VISUAL ANALYSIS (if available)
        // ═══════════════════════════════════════════════════════════════════
        if (jobCard.visualAnalysis != null) {
            item {
                VlmAnalysisSection(visualAnalysis = jobCard.visualAnalysis)
            }
        }

        // ═══════════════════════════════════════════════════════════════════
        // SECTION 4C: VEHICLE CHECK-IN (Body Diagram, Fuel, Photos)
        // ═══════════════════════════════════════════════════════════════════
        item {
            FormSection(
                title = "Vehicle Check-In",
                icon = Icons.Default.DirectionsCar
            ) {
                val hasCheckin = jobCard.fuelLevelAtArrival != null
                if (hasCheckin) {
                    FormRow(label = "Fuel Level", value = when (jobCard.fuelLevelAtArrival) {
                        FuelLevel.EMPTY -> "Empty"
                        FuelLevel.QUARTER -> "1/4"
                        FuelLevel.HALF -> "1/2"
                        FuelLevel.THREE_QUARTER -> "3/4"
                        FuelLevel.FULL -> "Full"
                        null -> ""
                    })
                    val markCount = jobCard.preServiceCondition?.bodyMarks?.size ?: 0
                    if (markCount > 0) {
                        FormRow(label = "Body Marks", value = "$markCount recorded")
                    }
                    jobCard.preServiceCondition?.comments?.let { summary ->
                        Spacer(modifier = Modifier.height(8.dp))
                        Text(
                            text = summary,
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }
                Spacer(modifier = Modifier.height(8.dp))
                OutlinedButton(
                    onClick = onVehicleCheckin,
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Icon(
                        if (hasCheckin) Icons.Default.Edit else Icons.Default.AddCircleOutline,
                        contentDescription = null,
                        modifier = Modifier.size(18.dp)
                    )
                    Spacer(modifier = Modifier.width(8.dp))
                    Text(if (hasCheckin) "Edit Check-In" else "Perform Vehicle Check-In")
                }
            }
        }

        // ═══════════════════════════════════════════════════════════════════
        // SECTION 5: SERVICE TYPE SELECTION
        // ═══════════════════════════════════════════════════════════════════
        item {
            FormSection(
                title = "Service Type",
                icon = Icons.Default.Category
            ) {
                val serviceTypes = listOf(
                    "free_service_1" to "Free Service (1st)",
                    "free_service_2" to "Free Service (2nd)",
                    "free_service_3" to "Free Service (3rd)",
                    "paid_service" to "Paid Service",
                    "other_repairs" to "Repairs Only"
                )

                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    serviceTypes.forEach { (value, label) ->
                        val isSelected = state.selectedServiceType == value
                        val isAiSuggested = jobCard.structuredServiceType == value

                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .clip(RoundedCornerShape(8.dp))
                                .background(
                                    if (isSelected) MaterialTheme.colorScheme.primaryContainer
                                    else Color.Transparent
                                )
                                .border(
                                    width = if (isAiSuggested && !isSelected) 2.dp else 0.dp,
                                    color = if (isAiSuggested && !isSelected)
                                        MaterialTheme.colorScheme.secondary else Color.Transparent,
                                    shape = RoundedCornerShape(8.dp)
                                )
                                .padding(4.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            RadioButton(
                                selected = isSelected,
                                onClick = { onServiceTypeChange(value) }
                            )
                            Text(
                                text = label,
                                style = MaterialTheme.typography.bodyLarge,
                                modifier = Modifier.weight(1f)
                            )
                            if (isAiSuggested) {
                                Surface(
                                    color = MaterialTheme.colorScheme.secondary,
                                    shape = RoundedCornerShape(4.dp)
                                ) {
                                    Text(
                                        text = "AI",
                                        modifier = Modifier.padding(horizontal = 8.dp, vertical = 2.dp),
                                        style = MaterialTheme.typography.labelSmall,
                                        color = MaterialTheme.colorScheme.onSecondary
                                    )
                                }
                            }
                        }
                    }
                }
            }
        }

        // ═══════════════════════════════════════════════════════════════════
        // SECTION 6: MAINTENANCE CHECKLIST
        // ═══════════════════════════════════════════════════════════════════
        item {
            FormSection(
                title = "Maintenance Checklist",
                icon = Icons.Default.Checklist
            ) {
                val maintenanceOptions = listOf(
                    "oil_change" to "Oil Change",
                    "air_filter" to "Air Filter Replacement",
                    "brake_inspection" to "Brake Inspection",
                    "tyre_balancing" to "Tyre Balancing",
                    "wheel_alignment" to "Wheel Alignment",
                    "battery_check" to "Battery Check",
                    "fluid_top_up" to "Fluid Top Up",
                    "tune_up" to "Tune Up",
                    "other_maintenance" to "Other Maintenance"
                )

                Column {
                    maintenanceOptions.forEach { (id, name) ->
                        val isSelected = state.selectedMaintenance.contains(id)
                        val isAiSuggested = jobCard.maintenanceSelections?.any {
                            it.id == id && it.aiSuggested == true
                        } ?: false

                        CheckboxItem(
                            label = name,
                            isChecked = isSelected,
                            isAiSuggested = isAiSuggested,
                            onCheckedChange = { onMaintenanceToggle(id) }
                        )
                    }
                }
            }
        }

        // ═══════════════════════════════════════════════════════════════════
        // SECTION 7: REPAIR CHECKLIST
        // ═══════════════════════════════════════════════════════════════════
        item {
            FormSection(
                title = "Repair Checklist",
                icon = Icons.Default.Build
            ) {
                val repairOptions = listOf(
                    "brakes" to "Brakes",
                    "ac_cooling" to "AC / Cooling System",
                    "suspension" to "Suspension",
                    "engine_repair" to "Engine Repair",
                    "transmission" to "Transmission",
                    "electrical" to "Electrical System",
                    "body_work" to "Body Work",
                    "exhaust" to "Exhaust System",
                    "steering" to "Steering",
                    "clutch" to "Clutch",
                    "other_repair" to "Other Repair"
                )

                Column {
                    repairOptions.forEach { (id, name) ->
                        val isSelected = state.selectedRepairs.contains(id)
                        val isAiSuggested = jobCard.repairSelections?.any {
                            it.id == id && it.aiSuggested == true
                        } ?: false

                        CheckboxItem(
                            label = name,
                            isChecked = isSelected,
                            isAiSuggested = isAiSuggested,
                            onCheckedChange = { onRepairToggle(id) }
                        )
                    }
                }
            }
        }

        // ═══════════════════════════════════════════════════════════════════
        // SECTION 8: ROOT CAUSE ANALYSIS (Dealer Input)
        // ═══════════════════════════════════════════════════════════════════
        item {
            FormSection(
                title = "Root Cause Analysis",
                icon = Icons.Default.EditNote
            ) {
                Text(
                    text = "Based on the AI analysis and your expertise, provide your assessment:",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    modifier = Modifier.padding(bottom = 8.dp)
                )
                OutlinedTextField(
                    value = state.dealerNotes,
                    onValueChange = onDealerNotesChange,
                    modifier = Modifier
                        .fillMaxWidth()
                        .heightIn(min = 120.dp),
                    placeholder = {
                        Text("Enter your diagnosis, root cause analysis, and recommendations for the technician...")
                    },
                    maxLines = 6
                )
            }
        }

        // ═══════════════════════════════════════════════════════════════════
        // SECTION 9: SUBMIT BUTTON
        // ═══════════════════════════════════════════════════════════════════
        item {
            Spacer(modifier = Modifier.height(8.dp))

            Button(
                onClick = onSubmitToTechnician,
                modifier = Modifier
                    .fillMaxWidth()
                    .height(56.dp),
                enabled = !state.isSubmitting && state.selectedServiceType != null
            ) {
                if (state.isSubmitting) {
                    CircularProgressIndicator(
                        modifier = Modifier.size(24.dp),
                        color = MaterialTheme.colorScheme.onPrimary
                    )
                } else {
                    Icon(Icons.AutoMirrored.Filled.Send, contentDescription = null)
                    Spacer(modifier = Modifier.width(8.dp))
                    Text(
                        "Confirm & Send to Technician",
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
private fun FormSection(
    title: String,
    icon: ImageVector,
    containerColor: Color = MaterialTheme.colorScheme.surface,
    content: @Composable ColumnScope.() -> Unit
) {
    Card(
        modifier = Modifier.fillMaxWidth(),
        colors = CardDefaults.cardColors(containerColor = containerColor)
    ) {
        Column(
            modifier = Modifier.padding(16.dp)
        ) {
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
private fun FormRow(
    label: String,
    value: String,
    isHighlighted: Boolean = false,
    valueColor: Color? = null
) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .padding(vertical = 4.dp),
        horizontalArrangement = Arrangement.SpaceBetween
    ) {
        Text(
            text = label,
            style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
        Text(
            text = value,
            style = MaterialTheme.typography.bodyMedium,
            fontWeight = if (isHighlighted) FontWeight.Bold else FontWeight.Normal,
            color = valueColor ?: MaterialTheme.colorScheme.onSurface,
            textAlign = TextAlign.End,
            modifier = Modifier.weight(1f, fill = false)
        )
    }
}

@Composable
private fun CheckboxItem(
    label: String,
    isChecked: Boolean,
    isAiSuggested: Boolean,
    onCheckedChange: () -> Unit
) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .padding(vertical = 2.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Checkbox(
            checked = isChecked,
            onCheckedChange = { onCheckedChange() }
        )
        Text(
            text = label,
            style = MaterialTheme.typography.bodyMedium,
            modifier = Modifier.weight(1f)
        )
        if (isAiSuggested) {
            Surface(
                color = MaterialTheme.colorScheme.secondaryContainer,
                shape = RoundedCornerShape(4.dp)
            ) {
                Row(
                    modifier = Modifier.padding(horizontal = 6.dp, vertical = 2.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Icon(
                        Icons.Default.AutoAwesome,
                        contentDescription = null,
                        modifier = Modifier.size(12.dp),
                        tint = MaterialTheme.colorScheme.onSecondaryContainer
                    )
                    Spacer(modifier = Modifier.width(4.dp))
                    Text(
                        text = "AI",
                        style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.onSecondaryContainer
                    )
                }
            }
        }
    }
}

// ═══════════════════════════════════════════════════════════════════════════
// VLM ANALYSIS SECTION (Read-Only Display of Visual Analysis)
// ═══════════════════════════════════════════════════════════════════════════

@Composable
private fun VlmAnalysisSection(visualAnalysis: VisualAnalysis) {
    FormSection(
        title = "VLM Visual Analysis",
        icon = Icons.Default.RemoveRedEye,
        containerColor = MaterialTheme.colorScheme.tertiaryContainer.copy(alpha = 0.3f)
    ) {
        // Overall Condition
        visualAnalysis.overallCondition?.let { condition ->
            VlmInfoRow(
                label = "Overall Condition",
                value = condition,
                isHighlighted = true
            )
            Spacer(modifier = Modifier.height(8.dp))
        }

        // Confidence Score
        visualAnalysis.confidence?.let { confidence ->
            VlmInfoRow(
                label = "Confidence",
                value = "${(confidence * 100).toInt()}%"
            )
            Spacer(modifier = Modifier.height(12.dp))
        }

        // Damage Descriptions
        if (!visualAnalysis.damageDescriptions.isNullOrEmpty()) {
            Text(
                text = "Detected Damage",
                style = MaterialTheme.typography.titleSmall,
                fontWeight = FontWeight.Bold,
                modifier = Modifier.padding(bottom = 8.dp)
            )
            visualAnalysis.damageDescriptions.forEachIndexed { index, damage ->
                DamageCard(damage = damage, index = index + 1)
                if (index < visualAnalysis.damageDescriptions.lastIndex) {
                    Spacer(modifier = Modifier.height(8.dp))
                }
            }
            Spacer(modifier = Modifier.height(12.dp))
        }

        // Visible Parts
        if (!visualAnalysis.visibleParts.isNullOrEmpty()) {
            Text(
                text = "Visible Parts Assessment",
                style = MaterialTheme.typography.titleSmall,
                fontWeight = FontWeight.Bold,
                modifier = Modifier.padding(bottom = 8.dp)
            )
            visualAnalysis.visibleParts.forEach { part ->
                PartConditionRow(part = part)
            }
            Spacer(modifier = Modifier.height(12.dp))
        }

        // Safety Concerns
        if (!visualAnalysis.safetyConcerns.isNullOrEmpty()) {
            Text(
                text = "Safety Concerns",
                style = MaterialTheme.typography.titleSmall,
                fontWeight = FontWeight.Bold,
                color = MaterialTheme.colorScheme.error,
                modifier = Modifier.padding(bottom = 8.dp)
            )
            visualAnalysis.safetyConcerns.forEach { concern ->
                Row(
                    modifier = Modifier.padding(vertical = 2.dp),
                    verticalAlignment = Alignment.Top
                ) {
                    Icon(
                        Icons.Default.Warning,
                        contentDescription = null,
                        modifier = Modifier.size(16.dp),
                        tint = MaterialTheme.colorScheme.error
                    )
                    Spacer(modifier = Modifier.width(8.dp))
                    Text(
                        text = concern,
                        style = MaterialTheme.typography.bodyMedium
                    )
                }
            }
            Spacer(modifier = Modifier.height(12.dp))
        }

        // Recommended Checks
        if (!visualAnalysis.recommendedChecks.isNullOrEmpty()) {
            Text(
                text = "Recommended Checks",
                style = MaterialTheme.typography.titleSmall,
                fontWeight = FontWeight.Bold,
                modifier = Modifier.padding(bottom = 8.dp)
            )
            visualAnalysis.recommendedChecks.forEach { check ->
                Row(
                    modifier = Modifier.padding(vertical = 2.dp),
                    verticalAlignment = Alignment.Top
                ) {
                    Icon(
                        Icons.Default.CheckCircleOutline,
                        contentDescription = null,
                        modifier = Modifier.size(16.dp),
                        tint = MaterialTheme.colorScheme.primary
                    )
                    Spacer(modifier = Modifier.width(8.dp))
                    Text(
                        text = check,
                        style = MaterialTheme.typography.bodyMedium
                    )
                }
            }
        }
    }
}

@Composable
private fun VlmInfoRow(
    label: String,
    value: String,
    isHighlighted: Boolean = false
) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.SpaceBetween
    ) {
        Text(
            text = label,
            style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
        Text(
            text = value,
            style = MaterialTheme.typography.bodyMedium,
            fontWeight = if (isHighlighted) FontWeight.Bold else FontWeight.Normal
        )
    }
}

@Composable
private fun DamageCard(damage: DamageDescription, index: Int) {
    Card(
        colors = CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.errorContainer.copy(alpha = 0.3f)
        ),
        modifier = Modifier.fillMaxWidth()
    ) {
        Column(modifier = Modifier.padding(12.dp)) {
            Row(
                verticalAlignment = Alignment.CenterVertically,
                modifier = Modifier.padding(bottom = 4.dp)
            ) {
                Text(
                    text = "$index.",
                    style = MaterialTheme.typography.titleSmall,
                    fontWeight = FontWeight.Bold
                )
                Spacer(modifier = Modifier.width(8.dp))
                damage.location?.let { location ->
                    Surface(
                        color = MaterialTheme.colorScheme.primary,
                        shape = RoundedCornerShape(4.dp)
                    ) {
                        Text(
                            text = location,
                            modifier = Modifier.padding(horizontal = 8.dp, vertical = 2.dp),
                            style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.onPrimary
                        )
                    }
                }
                Spacer(modifier = Modifier.weight(1f))
                damage.severity?.let { severity ->
                    val severityColor = when (severity.lowercase()) {
                        "critical", "severe" -> Color(0xFFD32F2F)
                        "high" -> Color(0xFFE64A19)
                        "medium", "moderate" -> Color(0xFFFFA000)
                        else -> Color(0xFF388E3C)
                    }
                    Surface(
                        color = severityColor,
                        shape = RoundedCornerShape(4.dp)
                    ) {
                        Text(
                            text = severity.uppercase(),
                            modifier = Modifier.padding(horizontal = 8.dp, vertical = 2.dp),
                            style = MaterialTheme.typography.labelSmall,
                            color = Color.White
                        )
                    }
                }
            }
            damage.description?.let { description ->
                Text(
                    text = description,
                    style = MaterialTheme.typography.bodyMedium
                )
            }
        }
    }
}

@Composable
private fun PartConditionRow(part: VisiblePart) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .padding(vertical = 4.dp),
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = Alignment.Top
    ) {
        Text(
            text = part.partName ?: "Unknown Part",
            style = MaterialTheme.typography.bodyMedium,
            modifier = Modifier.weight(1f)
        )
        Column(horizontalAlignment = Alignment.End) {
            part.condition?.let { condition ->
                val conditionColor = when (condition.lowercase()) {
                    "good", "ok" -> Color(0xFF388E3C)
                    "fair", "worn" -> Color(0xFFFFA000)
                    "poor", "damaged" -> Color(0xFFD32F2F)
                    else -> MaterialTheme.colorScheme.onSurface
                }
                Text(
                    text = condition,
                    style = MaterialTheme.typography.bodyMedium,
                    color = conditionColor,
                    fontWeight = FontWeight.Medium
                )
            }
            part.notes?.let { notes ->
                Text(
                    text = notes,
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }
        }
    }
}
