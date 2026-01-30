package com.vehicleservice.jobcard.presentation.jobcard

import android.Manifest
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.core.*
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.scale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import com.vehicleservice.jobcard.presentation.common.AttachmentBar
import com.vehicleservice.jobcard.presentation.common.AttachmentBottomSheet

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun VoiceRecordingScreen(
    viewModel: CreateJobCardViewModel = hiltViewModel(),
    onNavigateBack: () -> Unit,
    onJobCardCreated: (String) -> Unit
) {
    val state by viewModel.state.collectAsState()
    val context = LocalContext.current
    var hasPermission by remember { mutableStateOf(false) }

    val permissionLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.RequestPermission()
    ) { isGranted ->
        hasPermission = isGranted
    }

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

    LaunchedEffect(Unit) {
        permissionLauncher.launch(Manifest.permission.RECORD_AUDIO)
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
                title = { Text("Voice Recording") },
                navigationIcon = {
                    IconButton(onClick = {
                        viewModel.cancelRecording()
                        onNavigateBack()
                    }) {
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
                .padding(24.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            if (!hasPermission) {
                Spacer(modifier = Modifier.weight(1f))
                Icon(
                    imageVector = Icons.Default.MicOff,
                    contentDescription = null,
                    modifier = Modifier.size(64.dp),
                    tint = MaterialTheme.colorScheme.error
                )
                Spacer(modifier = Modifier.height(16.dp))
                Text(
                    text = "Microphone permission required",
                    style = MaterialTheme.typography.titleMedium,
                    color = MaterialTheme.colorScheme.error
                )
                Spacer(modifier = Modifier.height(8.dp))
                Button(onClick = { permissionLauncher.launch(Manifest.permission.RECORD_AUDIO) }) {
                    Text("Grant Permission")
                }
                Spacer(modifier = Modifier.weight(1f))
            } else {
                // Main content area
                Box(
                    modifier = Modifier.weight(1f),
                    contentAlignment = Alignment.Center
                ) {
                    when (state.recordingState) {
                        RecordingState.IDLE -> {
                            IdleRecordingContent(
                                onStartRecording = { viewModel.startRecording() }
                            )
                        }
                        RecordingState.RECORDING -> {
                            ActiveRecordingContent(
                                duration = state.recordingDuration,
                                amplitude = state.amplitude,
                                onStopRecording = { viewModel.stopRecording() }
                            )
                        }
                        RecordingState.STOPPED -> {
                            StoppedRecordingContent(
                                duration = state.recordingDuration,
                                attachmentCount = state.attachments.size,
                                isLoading = state.isLoading,
                                error = state.error,
                                onReRecord = { viewModel.cancelRecording() },
                                onSubmit = { viewModel.submitVoiceJobCard() }
                            )
                        }
                    }
                }

                // Attachment bar at bottom
                Divider(modifier = Modifier.padding(vertical = 8.dp))
                AttachmentBar(
                    attachments = state.attachments,
                    onAddClick = { viewModel.showAttachmentSheet() },
                    onRemove = { viewModel.removeAttachment(it) },
                    maxAttachments = state.maxAttachments
                )
            }
        }
    }
}

@Composable
private fun IdleRecordingContent(
    onStartRecording: () -> Unit
) {
    Column(
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Icon(
            imageVector = Icons.Default.Mic,
            contentDescription = null,
            modifier = Modifier.size(64.dp),
            tint = MaterialTheme.colorScheme.primary
        )

        Spacer(modifier = Modifier.height(24.dp))

        Text(
            text = "Tap to start recording",
            style = MaterialTheme.typography.titleLarge
        )

        Spacer(modifier = Modifier.height(8.dp))

        Text(
            text = "Describe the vehicle issues clearly",
            style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            textAlign = TextAlign.Center
        )

        Spacer(modifier = Modifier.height(48.dp))

        FilledTonalButton(
            onClick = onStartRecording,
            modifier = Modifier.size(120.dp),
            shape = CircleShape
        ) {
            Icon(
                imageVector = Icons.Default.Mic,
                contentDescription = "Start Recording",
                modifier = Modifier.size(48.dp)
            )
        }
    }
}

@Composable
private fun ActiveRecordingContent(
    duration: Int,
    amplitude: Float,
    onStopRecording: () -> Unit
) {
    val infiniteTransition = rememberInfiniteTransition(label = "pulse")
    val scale by infiniteTransition.animateFloat(
        initialValue = 1f,
        targetValue = 1.2f,
        animationSpec = infiniteRepeatable(
            animation = tween(500),
            repeatMode = RepeatMode.Reverse
        ),
        label = "scale"
    )

    Column(
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Box(
            contentAlignment = Alignment.Center,
            modifier = Modifier.size(150.dp)
        ) {
            // Pulsing background
            Box(
                modifier = Modifier
                    .size((100 + amplitude * 50).dp)
                    .scale(scale)
                    .background(
                        MaterialTheme.colorScheme.error.copy(alpha = 0.2f),
                        CircleShape
                    )
            )

            // Record indicator
            Box(
                modifier = Modifier
                    .size(24.dp)
                    .background(
                        MaterialTheme.colorScheme.error,
                        CircleShape
                    )
            )
        }

        Spacer(modifier = Modifier.height(24.dp))

        Text(
            text = "Recording...",
            style = MaterialTheme.typography.titleLarge,
            fontWeight = FontWeight.Bold,
            color = MaterialTheme.colorScheme.error
        )

        Spacer(modifier = Modifier.height(8.dp))

        Text(
            text = formatDuration(duration),
            style = MaterialTheme.typography.headlineMedium,
            fontWeight = FontWeight.Bold
        )

        Spacer(modifier = Modifier.height(48.dp))

        Button(
            onClick = onStopRecording,
            colors = ButtonDefaults.buttonColors(
                containerColor = MaterialTheme.colorScheme.error
            ),
            modifier = Modifier.size(120.dp),
            shape = CircleShape
        ) {
            Icon(
                imageVector = Icons.Default.Stop,
                contentDescription = "Stop Recording",
                modifier = Modifier.size(48.dp)
            )
        }

        Spacer(modifier = Modifier.height(16.dp))

        Text(
            text = "Tap to stop",
            style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
    }
}

@Composable
private fun StoppedRecordingContent(
    duration: Int,
    attachmentCount: Int = 0,
    isLoading: Boolean,
    error: String?,
    onReRecord: () -> Unit,
    onSubmit: () -> Unit
) {
    Column(
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Icon(
            imageVector = Icons.Default.CheckCircle,
            contentDescription = null,
            modifier = Modifier.size(64.dp),
            tint = MaterialTheme.colorScheme.primary
        )

        Spacer(modifier = Modifier.height(24.dp))

        Text(
            text = "Recording Complete",
            style = MaterialTheme.typography.titleLarge
        )

        Spacer(modifier = Modifier.height(8.dp))

        Text(
            text = "Duration: ${formatDuration(duration)}",
            style = MaterialTheme.typography.bodyLarge,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )

        if (attachmentCount > 0) {
            Spacer(modifier = Modifier.height(4.dp))
            Text(
                text = "$attachmentCount image${if (attachmentCount > 1) "s" else ""} attached",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.primary
            )
        }

        error?.let {
            Spacer(modifier = Modifier.height(16.dp))
            Text(
                text = it,
                color = MaterialTheme.colorScheme.error,
                textAlign = TextAlign.Center
            )
        }

        Spacer(modifier = Modifier.height(48.dp))

        Row(
            horizontalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            OutlinedButton(
                onClick = onReRecord,
                enabled = !isLoading
            ) {
                Icon(Icons.Default.Refresh, contentDescription = null)
                Spacer(modifier = Modifier.width(8.dp))
                Text("Re-record")
            }

            Button(
                onClick = onSubmit,
                enabled = !isLoading
            ) {
                if (isLoading) {
                    CircularProgressIndicator(
                        modifier = Modifier.size(24.dp),
                        color = MaterialTheme.colorScheme.onPrimary
                    )
                } else {
                    Icon(Icons.Default.Send, contentDescription = null)
                    Spacer(modifier = Modifier.width(8.dp))
                    Text("Submit")
                }
            }
        }
    }
}

private fun formatDuration(milliseconds: Int): String {
    val seconds = (milliseconds / 1000) % 60
    val minutes = (milliseconds / 1000) / 60
    return "%02d:%02d".format(minutes, seconds)
}
