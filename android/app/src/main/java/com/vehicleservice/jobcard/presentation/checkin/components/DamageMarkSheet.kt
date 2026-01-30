package com.vehicleservice.jobcard.presentation.checkin.components

import androidx.compose.foundation.layout.*
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AutoAwesome
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.vehicleservice.jobcard.domain.model.BodyMark

data class DamageMarkData(
    val type: String = "scratch",
    val severity: String = "moderate",
    val notes: String = "",
    val view: String = "top",
    val x: Float = 0.5f,
    val y: Float = 0.5f,
    val description: String = "",
    val aiDetected: Boolean = false
)

val DAMAGE_TYPES = listOf(
    "scratch" to "Scratch",
    "dent" to "Dent",
    "crack" to "Crack",
    "paint_damage" to "Paint Damage",
    "broken" to "Broken",
    "missing" to "Missing",
    "rust" to "Rust",
    "other" to "Other"
)

val SEVERITY_OPTIONS = listOf(
    "minor" to "Minor",
    "moderate" to "Moderate",
    "severe" to "Severe"
)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DamageMarkSheet(
    existingMark: BodyMark? = null,
    defaultView: String = "top",
    defaultX: Float = 0.5f,
    defaultY: Float = 0.5f,
    onSave: (DamageMarkData) -> Unit,
    onDelete: (() -> Unit)? = null,
    onDismiss: () -> Unit
) {
    val isEditing = existingMark != null

    var selectedType by remember {
        mutableStateOf(existingMark?.type ?: "scratch")
    }
    var selectedSeverity by remember {
        mutableStateOf(existingMark?.severity ?: "moderate")
    }
    var notes by remember {
        mutableStateOf(existingMark?.notes ?: "")
    }
    var typeExpanded by remember { mutableStateOf(false) }

    ModalBottomSheet(
        onDismissRequest = onDismiss
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 24.dp, vertical = 16.dp)
        ) {
            // Title
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = if (isEditing) "Edit Damage Mark" else "Add Damage Mark",
                    style = MaterialTheme.typography.titleLarge
                )
                if (existingMark?.aiDetected == true) {
                    AssistChip(
                        onClick = {},
                        label = { Text("AI Detected") },
                        leadingIcon = {
                            Icon(
                                Icons.Default.AutoAwesome,
                                contentDescription = null,
                                modifier = Modifier.size(16.dp)
                            )
                        }
                    )
                }
            }

            Spacer(modifier = Modifier.height(20.dp))

            // Damage type dropdown
            Text("Damage Type", style = MaterialTheme.typography.labelLarge)
            Spacer(modifier = Modifier.height(4.dp))
            ExposedDropdownMenuBox(
                expanded = typeExpanded,
                onExpandedChange = { typeExpanded = !typeExpanded }
            ) {
                OutlinedTextField(
                    value = DAMAGE_TYPES.find { it.first == selectedType }?.second ?: "Scratch",
                    onValueChange = {},
                    readOnly = true,
                    trailingIcon = { ExposedDropdownMenuDefaults.TrailingIcon(expanded = typeExpanded) },
                    modifier = Modifier.fillMaxWidth().menuAnchor()
                )
                ExposedDropdownMenu(
                    expanded = typeExpanded,
                    onDismissRequest = { typeExpanded = false }
                ) {
                    DAMAGE_TYPES.forEach { (value, label) ->
                        DropdownMenuItem(
                            text = { Text(label) },
                            onClick = {
                                selectedType = value
                                typeExpanded = false
                            }
                        )
                    }
                }
            }

            Spacer(modifier = Modifier.height(16.dp))

            // Severity selector
            Text("Severity", style = MaterialTheme.typography.labelLarge)
            Spacer(modifier = Modifier.height(4.dp))
            SingleChoiceSegmentedButtonRow(modifier = Modifier.fillMaxWidth()) {
                SEVERITY_OPTIONS.forEachIndexed { index, (value, label) ->
                    SegmentedButton(
                        selected = selectedSeverity == value,
                        onClick = { selectedSeverity = value },
                        shape = SegmentedButtonDefaults.itemShape(
                            index = index,
                            count = SEVERITY_OPTIONS.size
                        )
                    ) {
                        Text(label)
                    }
                }
            }

            Spacer(modifier = Modifier.height(16.dp))

            // Notes
            OutlinedTextField(
                value = notes,
                onValueChange = { notes = it },
                label = { Text("Notes (optional)") },
                modifier = Modifier.fillMaxWidth(),
                minLines = 2,
                maxLines = 4
            )

            Spacer(modifier = Modifier.height(24.dp))

            // Action buttons
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                if (onDelete != null && isEditing) {
                    OutlinedButton(
                        onClick = onDelete,
                        colors = ButtonDefaults.outlinedButtonColors(
                            contentColor = MaterialTheme.colorScheme.error
                        )
                    ) {
                        Icon(Icons.Default.Delete, contentDescription = null, modifier = Modifier.size(18.dp))
                        Spacer(modifier = Modifier.width(4.dp))
                        Text("Delete")
                    }
                }
                Spacer(modifier = Modifier.weight(1f))
                TextButton(onClick = onDismiss) {
                    Text("Cancel")
                }
                Button(
                    onClick = {
                        onSave(
                            DamageMarkData(
                                type = selectedType,
                                severity = selectedSeverity,
                                notes = notes,
                                view = existingMark?.view ?: defaultView,
                                x = existingMark?.x ?: defaultX,
                                y = existingMark?.y ?: defaultY,
                                description = "${DAMAGE_TYPES.find { it.first == selectedType }?.second ?: selectedType} - ${SEVERITY_OPTIONS.find { it.first == selectedSeverity }?.second ?: selectedSeverity}",
                                aiDetected = existingMark?.aiDetected ?: false
                            )
                        )
                    }
                ) {
                    Text(if (isEditing) "Update" else "Add Mark")
                }
            }

            Spacer(modifier = Modifier.height(32.dp))
        }
    }
}
