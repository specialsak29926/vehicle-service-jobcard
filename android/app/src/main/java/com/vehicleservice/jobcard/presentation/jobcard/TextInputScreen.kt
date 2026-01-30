package com.vehicleservice.jobcard.presentation.jobcard

import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import com.vehicleservice.jobcard.presentation.common.AttachmentBar
import com.vehicleservice.jobcard.presentation.common.AttachmentBottomSheet

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun TextInputScreen(
    viewModel: CreateJobCardViewModel = hiltViewModel(),
    onNavigateBack: () -> Unit,
    onJobCardCreated: (String) -> Unit
) {
    val state by viewModel.state.collectAsState()
    val minCharacters = 10

    // Camera capture launcher
    val cameraLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.TakePicture()
    ) { success ->
        viewModel.onCameraCaptureComplete(success)
    }

    // Video capture launcher
    val videoLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.CaptureVideo()
    ) { success ->
        viewModel.onVideoCaptureComplete(success)
    }

    LaunchedEffect(state.createdJobCard) {
        state.createdJobCard?.let { jobCard ->
            onJobCardCreated(jobCard.id)
            viewModel.reset()
        }
    }

    // Attachment bottom sheet
    if (state.showAttachmentSheet) {
        AttachmentBottomSheet(
            onDismiss = { viewModel.hideAttachmentSheet() },
            onTakePhoto = {
                viewModel.prepareCameraCapture()
                viewModel.getCameraFileUri()?.let { uri ->
                    cameraLauncher.launch(uri)
                }
            },
            onRecordVideo = {
                viewModel.prepareVideoCapture()
                viewModel.getVideoFileUri()?.let { uri ->
                    videoLauncher.launch(uri)
                }
            },
            onSelectFromGallery = { uris ->
                viewModel.addFromGallery(uris)
            },
            maxSelections = state.maxAttachments,
            currentAttachmentCount = state.attachments.size
        )
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Describe Issues") },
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
                .padding(24.dp)
        ) {
            // Vehicle Info
            state.selectedVehicle?.let { vehicle ->
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    colors = CardDefaults.cardColors(
                        containerColor = MaterialTheme.colorScheme.primaryContainer
                    )
                ) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(12.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Icon(
                            imageVector = Icons.Default.DirectionsCar,
                            contentDescription = null,
                            tint = MaterialTheme.colorScheme.onPrimaryContainer
                        )
                        Spacer(modifier = Modifier.width(8.dp))
                        Text(
                            text = vehicle.registrationNumber ?: "",
                            style = MaterialTheme.typography.titleSmall,
                            color = MaterialTheme.colorScheme.onPrimaryContainer
                        )
                        vehicle.make?.let { make ->
                            Text(
                                text = " - $make ${vehicle.model ?: ""}",
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onPrimaryContainer.copy(alpha = 0.8f)
                            )
                        }
                    }
                }
            }

            Spacer(modifier = Modifier.height(24.dp))

            Text(
                text = "Describe the customer's complaint",
                style = MaterialTheme.typography.titleMedium
            )

            Spacer(modifier = Modifier.height(8.dp))

            Text(
                text = "Be as detailed as possible. Include symptoms, when they occur, and any relevant history.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )

            Spacer(modifier = Modifier.height(16.dp))

            OutlinedTextField(
                value = state.textInput,
                onValueChange = { viewModel.updateTextInput(it) },
                label = { Text("Issue Description") },
                placeholder = { Text("e.g., Customer reports strange noise from the engine when starting the car, especially in cold weather...") },
                modifier = Modifier
                    .fillMaxWidth()
                    .weight(1f),
                minLines = 5
            )

            Spacer(modifier = Modifier.height(8.dp))

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Text(
                    text = "${state.textInput.length} characters",
                    style = MaterialTheme.typography.bodySmall,
                    color = if (state.textInput.length >= minCharacters) {
                        MaterialTheme.colorScheme.primary
                    } else {
                        MaterialTheme.colorScheme.outline
                    }
                )
                Text(
                    text = "Min $minCharacters characters",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.outline
                )
            }

            state.error?.let { error ->
                Spacer(modifier = Modifier.height(16.dp))
                Text(
                    text = error,
                    color = MaterialTheme.colorScheme.error,
                    textAlign = TextAlign.Center,
                    modifier = Modifier.fillMaxWidth()
                )
            }

            Spacer(modifier = Modifier.height(16.dp))

            // Attachment bar
            Divider()
            Spacer(modifier = Modifier.height(8.dp))
            AttachmentBar(
                attachments = state.attachments,
                onAddClick = { viewModel.showAttachmentSheet() },
                onRemove = { viewModel.removeAttachment(it) },
                maxAttachments = state.maxAttachments
            )

            Spacer(modifier = Modifier.height(16.dp))

            Button(
                onClick = { viewModel.submitTextJobCard() },
                enabled = state.textInput.length >= minCharacters && !state.isLoading,
                modifier = Modifier
                    .fillMaxWidth()
                    .height(50.dp)
            ) {
                if (state.isLoading) {
                    CircularProgressIndicator(
                        modifier = Modifier.size(24.dp),
                        color = MaterialTheme.colorScheme.onPrimary
                    )
                    Spacer(modifier = Modifier.width(8.dp))
                    Text("Processing with AI...")
                } else {
                    Icon(Icons.Default.Send, contentDescription = null)
                    Spacer(modifier = Modifier.width(8.dp))
                    if (state.attachments.isNotEmpty()) {
                        Text("Submit with ${state.attachments.size} image${if (state.attachments.size > 1) "s" else ""}")
                    } else {
                        Text("Submit for AI Analysis")
                    }
                }
            }
        }
    }
}
