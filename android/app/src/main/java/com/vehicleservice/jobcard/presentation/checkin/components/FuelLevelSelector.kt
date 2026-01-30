package com.vehicleservice.jobcard.presentation.checkin.components

import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp

data class FuelOption(
    val value: String,
    val label: String,
    val icon: String
)

val FUEL_OPTIONS = listOf(
    FuelOption("empty", "E", "\u26FD"),
    FuelOption("quarter", "1/4", "\u26FD"),
    FuelOption("half", "1/2", "\u26FD"),
    FuelOption("three_quarter", "3/4", "\u26FD"),
    FuelOption("full", "F", "\u26FD")
)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun FuelLevelSelector(
    selectedLevel: String?,
    onLevelSelected: (String) -> Unit,
    modifier: Modifier = Modifier
) {
    Column(modifier = modifier) {
        Text(
            "Fuel Level at Arrival",
            style = MaterialTheme.typography.labelLarge
        )
        Spacer(modifier = Modifier.height(8.dp))

        SingleChoiceSegmentedButtonRow(modifier = Modifier.fillMaxWidth()) {
            FUEL_OPTIONS.forEachIndexed { index, option ->
                SegmentedButton(
                    selected = selectedLevel == option.value,
                    onClick = { onLevelSelected(option.value) },
                    shape = SegmentedButtonDefaults.itemShape(
                        index = index,
                        count = FUEL_OPTIONS.size
                    )
                ) {
                    Text(option.label)
                }
            }
        }

        if (selectedLevel != null) {
            val label = FUEL_OPTIONS.find { it.value == selectedLevel }?.label ?: selectedLevel
            Text(
                "Selected: $label",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                modifier = Modifier.padding(top = 4.dp)
            )
        }
    }
}
