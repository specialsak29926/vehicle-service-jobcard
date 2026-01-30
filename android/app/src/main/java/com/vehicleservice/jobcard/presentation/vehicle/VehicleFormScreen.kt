package com.vehicleservice.jobcard.presentation.vehicle

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import com.vehicleservice.jobcard.domain.model.Vehicle

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun VehicleFormScreen(
    viewModel: VehicleViewModel = hiltViewModel(),
    onNavigateBack: () -> Unit,
    onVehicleCreated: (Vehicle) -> Unit
) {
    val formState by viewModel.formState.collectAsState()
    val scrollState = rememberScrollState()

    LaunchedEffect(formState.savedVehicle) {
        formState.savedVehicle?.let { vehicle ->
            onVehicleCreated(vehicle)
            viewModel.resetForm()
        }
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Add Vehicle") },
                navigationIcon = {
                    IconButton(onClick = onNavigateBack) {
                        Icon(
                            imageVector = Icons.AutoMirrored.Filled.ArrowBack,
                            contentDescription = "Back"
                        )
                    }
                }
            )
        }
    ) { paddingValues ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(paddingValues)
                .padding(16.dp)
                .verticalScroll(scrollState)
        ) {
            Text(
                text = "Vehicle Details",
                style = MaterialTheme.typography.titleMedium
            )

            Spacer(modifier = Modifier.height(16.dp))

            OutlinedTextField(
                value = formState.registrationNumber,
                onValueChange = { viewModel.updateFormField("registrationNumber", it) },
                label = { Text("Registration Number *") },
                placeholder = { Text("e.g., MH01AB1234") },
                keyboardOptions = KeyboardOptions(
                    capitalization = KeyboardCapitalization.Characters
                ),
                singleLine = true,
                modifier = Modifier.fillMaxWidth()
            )

            Spacer(modifier = Modifier.height(12.dp))

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                OutlinedTextField(
                    value = formState.make,
                    onValueChange = { viewModel.updateFormField("make", it) },
                    label = { Text("Make *") },
                    placeholder = { Text("e.g., Maruti") },
                    singleLine = true,
                    modifier = Modifier.weight(1f)
                )

                OutlinedTextField(
                    value = formState.model,
                    onValueChange = { viewModel.updateFormField("model", it) },
                    label = { Text("Model *") },
                    placeholder = { Text("e.g., Swift") },
                    singleLine = true,
                    modifier = Modifier.weight(1f)
                )
            }

            Spacer(modifier = Modifier.height(12.dp))

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                OutlinedTextField(
                    value = formState.variant,
                    onValueChange = { viewModel.updateFormField("variant", it) },
                    label = { Text("Variant") },
                    placeholder = { Text("e.g., VXI") },
                    singleLine = true,
                    modifier = Modifier.weight(1f)
                )

                OutlinedTextField(
                    value = formState.year,
                    onValueChange = { viewModel.updateFormField("year", it) },
                    label = { Text("Year") },
                    placeholder = { Text("e.g., 2020") },
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                    singleLine = true,
                    modifier = Modifier.weight(1f)
                )
            }

            Spacer(modifier = Modifier.height(12.dp))

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                OutlinedTextField(
                    value = formState.color,
                    onValueChange = { viewModel.updateFormField("color", it) },
                    label = { Text("Color") },
                    placeholder = { Text("e.g., White") },
                    singleLine = true,
                    modifier = Modifier.weight(1f)
                )

                OutlinedTextField(
                    value = formState.vin,
                    onValueChange = { viewModel.updateFormField("vin", it) },
                    label = { Text("VIN") },
                    singleLine = true,
                    modifier = Modifier.weight(1f)
                )
            }

            Spacer(modifier = Modifier.height(12.dp))

            OutlinedTextField(
                value = formState.engineNumber,
                onValueChange = { viewModel.updateFormField("engineNumber", it) },
                label = { Text("Engine Number") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth()
            )

            Spacer(modifier = Modifier.height(24.dp))

            Text(
                text = "Customer Details",
                style = MaterialTheme.typography.titleMedium
            )

            Spacer(modifier = Modifier.height(16.dp))

            OutlinedTextField(
                value = formState.customerName,
                onValueChange = { viewModel.updateFormField("customerName", it) },
                label = { Text("Customer Name *") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth()
            )

            Spacer(modifier = Modifier.height(12.dp))

            OutlinedTextField(
                value = formState.customerPhone,
                onValueChange = { viewModel.updateFormField("customerPhone", it) },
                label = { Text("Customer Phone *") },
                placeholder = { Text("10 digit mobile number") },
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Phone),
                singleLine = true,
                modifier = Modifier.fillMaxWidth()
            )

            Spacer(modifier = Modifier.height(12.dp))

            OutlinedTextField(
                value = formState.customerEmail,
                onValueChange = { viewModel.updateFormField("customerEmail", it) },
                label = { Text("Customer Email") },
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email),
                singleLine = true,
                modifier = Modifier.fillMaxWidth()
            )

            Spacer(modifier = Modifier.height(12.dp))

            OutlinedTextField(
                value = formState.customerAddress,
                onValueChange = { viewModel.updateFormField("customerAddress", it) },
                label = { Text("Customer Address") },
                minLines = 2,
                maxLines = 3,
                modifier = Modifier.fillMaxWidth()
            )

            formState.error?.let { error ->
                Spacer(modifier = Modifier.height(16.dp))
                Text(
                    text = error,
                    color = MaterialTheme.colorScheme.error,
                    style = MaterialTheme.typography.bodyMedium
                )
            }

            Spacer(modifier = Modifier.height(24.dp))

            val isFormValid = formState.registrationNumber.isNotBlank() &&
                    formState.make.isNotBlank() &&
                    formState.model.isNotBlank() &&
                    formState.customerName.isNotBlank() &&
                    formState.customerPhone.isNotBlank()

            Button(
                onClick = { viewModel.createVehicle() },
                enabled = isFormValid && !formState.isLoading,
                modifier = Modifier
                    .fillMaxWidth()
                    .height(50.dp)
            ) {
                if (formState.isLoading) {
                    CircularProgressIndicator(
                        modifier = Modifier.size(24.dp),
                        color = MaterialTheme.colorScheme.onPrimary
                    )
                } else {
                    Text("Create Vehicle")
                }
            }

            Spacer(modifier = Modifier.height(32.dp))
        }
    }
}
