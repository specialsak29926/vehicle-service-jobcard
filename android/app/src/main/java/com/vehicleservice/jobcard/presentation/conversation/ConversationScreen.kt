package com.vehicleservice.jobcard.presentation.conversation

import android.Manifest
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.*
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.getValue
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.scale
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import com.vehicleservice.jobcard.presentation.common.AttachmentBar
import com.vehicleservice.jobcard.presentation.common.AttachmentBottomSheet

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ConversationScreen(
    viewModel: ConversationViewModel = hiltViewModel(),
    onComplete: (jobCardId: String) -> Unit,
    onCancel: () -> Unit
) {
    val state by viewModel.state.collectAsState()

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

    // Start conversation on first composition
    LaunchedEffect(Unit) {
        if (state.phase == ConversationPhase.IDLE) {
            viewModel.startConversation()
        }
    }

    // Navigate on completion
    LaunchedEffect(state.completedResult) {
        state.completedResult?.let { result ->
            onComplete(result.jobCardId)
        }
    }

    // Attachment bottom sheet
    if (state.showAttachmentSheet) {
        AttachmentBottomSheet(
            onDismiss = { viewModel.hideAttachmentSheet() },
            onTakePhoto = {
                viewModel.prepareCameraCapture()?.let { uri ->
                    cameraLauncher.launch(uri)
                }
            },
            onRecordVideo = {
                viewModel.prepareVideoCapture()?.let { uri ->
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
                title = { Text("AI Service Assistant") },
                navigationIcon = {
                    IconButton(onClick = {
                        viewModel.cancelConversation()
                        onCancel()
                    }) {
                        Icon(Icons.Default.Close, contentDescription = "Cancel")
                    }
                }
            )
        }
    ) { padding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .padding(16.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            // Progress indicator
            ProgressSection(
                progress = state.progress,
                totalSteps = state.totalSteps
            )

            Spacer(modifier = Modifier.height(24.dp))

            // AI Avatar and prompt
            AIPromptSection(
                promptText = state.promptText,
                isPlaying = state.isPlayingPrompt,
                isProcessing = state.isProcessing
            )

            Spacer(modifier = Modifier.weight(1f))

            // Attachment bar - show only during listening phase
            if (state.phase == ConversationPhase.LISTENING && !state.isRecording) {
                AttachmentBar(
                    attachments = state.attachments,
                    onAddClick = { viewModel.showAttachmentSheet() },
                    onRemove = { attachmentId -> viewModel.removeAttachment(attachmentId) },
                    maxAttachments = state.maxAttachments,
                    modifier = Modifier.padding(bottom = 16.dp)
                )
            }

            // Recording / listening section
            when (state.phase) {
                ConversationPhase.IDLE,
                ConversationPhase.PROCESSING -> {
                    ProcessingIndicator()
                }
                ConversationPhase.PLAYING_PROMPT -> {
                    PlayingIndicator()
                }
                ConversationPhase.LISTENING -> {
                    RecordingSection(
                        isRecording = state.isRecording,
                        amplitude = state.amplitude,
                        recordingDuration = state.recordingDuration,
                        onStartRecording = { viewModel.startRecording() },
                        onStopRecording = { viewModel.stopRecordingAndSubmit() },
                        onSubmitText = { text -> viewModel.submitTextResponse(text) },
                        canSkip = state.canSkip,
                        onSkip = { viewModel.skipCurrentStep() }
                    )
                }
                ConversationPhase.COMPLETE -> {
                    CompletionSection(
                        result = state.completedResult,
                        error = state.error
                    )
                }
                ConversationPhase.ERROR -> {
                    ErrorSection(
                        error = state.error,
                        onRetry = { viewModel.startConversation() }
                    )
                }
            }

            // Error snackbar
            state.error?.let { error ->
                if (state.phase != ConversationPhase.ERROR) {
                    Spacer(modifier = Modifier.height(8.dp))
                    Card(
                        colors = CardDefaults.cardColors(
                            containerColor = MaterialTheme.colorScheme.errorContainer
                        ),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .padding(12.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Text(
                                text = error,
                                color = MaterialTheme.colorScheme.onErrorContainer,
                                modifier = Modifier.weight(1f)
                            )
                            IconButton(onClick = { viewModel.clearError() }) {
                                Icon(
                                    Icons.Default.Close,
                                    contentDescription = "Dismiss",
                                    tint = MaterialTheme.colorScheme.onErrorContainer
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun ProgressSection(
    progress: Int,
    totalSteps: Int
) {
    Column(
        modifier = Modifier.fillMaxWidth(),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Text(
            text = "Step $progress of $totalSteps",
            style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
        Spacer(modifier = Modifier.height(8.dp))
        LinearProgressIndicator(
            progress = { progress.toFloat() / totalSteps },
            modifier = Modifier
                .fillMaxWidth()
                .height(8.dp)
                .clip(RoundedCornerShape(4.dp)),
        )
    }
}

@Composable
private fun AIPromptSection(
    promptText: String,
    isPlaying: Boolean,
    isProcessing: Boolean
) {
    val avatarScale by animateFloatAsState(
        targetValue = if (isPlaying) 1.1f else 1f,
        animationSpec = infiniteRepeatable(
            animation = tween(500),
            repeatMode = RepeatMode.Reverse
        ),
        label = "avatar_pulse"
    )

    Column(
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        // AI Avatar
        Box(
            modifier = Modifier
                .size(100.dp)
                .scale(if (isPlaying) avatarScale else 1f)
                .clip(CircleShape)
                .background(MaterialTheme.colorScheme.primaryContainer),
            contentAlignment = Alignment.Center
        ) {
            Icon(
                imageVector = if (isPlaying) Icons.Default.VolumeUp else Icons.Default.SmartToy,
                contentDescription = "AI Assistant",
                modifier = Modifier.size(48.dp),
                tint = MaterialTheme.colorScheme.onPrimaryContainer
            )
        }

        Spacer(modifier = Modifier.height(16.dp))

        // Status text
        Text(
            text = when {
                isProcessing -> "Processing..."
                isPlaying -> "AI is speaking..."
                else -> "AI Assistant"
            },
            style = MaterialTheme.typography.titleMedium,
            fontWeight = FontWeight.Bold
        )

        Spacer(modifier = Modifier.height(16.dp))

        // Prompt text
        Card(
            modifier = Modifier.fillMaxWidth(),
            colors = CardDefaults.cardColors(
                containerColor = MaterialTheme.colorScheme.surfaceVariant
            )
        ) {
            Text(
                text = promptText.ifEmpty { "Starting conversation..." },
                style = MaterialTheme.typography.bodyLarge,
                textAlign = TextAlign.Center,
                modifier = Modifier.padding(16.dp)
            )
        }
    }
}

@Composable
private fun RecordingSection(
    isRecording: Boolean,
    amplitude: Float,
    recordingDuration: Int,
    onStartRecording: () -> Unit,
    onStopRecording: () -> Unit,
    onSubmitText: (String) -> Unit,
    canSkip: Boolean,
    onSkip: () -> Unit
) {
    var textInput by remember { mutableStateOf("") }
    var showTextInput by remember { mutableStateOf(false) }

    Column(
        horizontalAlignment = Alignment.CenterHorizontally,
        modifier = Modifier.fillMaxWidth()
    ) {
        // Text input mode
        if (showTextInput && !isRecording) {
            OutlinedTextField(
                value = textInput,
                onValueChange = { textInput = it },
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 16.dp),
                placeholder = { Text("Type your response...") },
                trailingIcon = {
                    if (textInput.isNotBlank()) {
                        IconButton(onClick = {
                            onSubmitText(textInput)
                            textInput = ""
                            showTextInput = false
                        }) {
                            Icon(
                                Icons.Default.Send,
                                contentDescription = "Send",
                                tint = MaterialTheme.colorScheme.primary
                            )
                        }
                    }
                },
                singleLine = false,
                maxLines = 3
            )

            Spacer(modifier = Modifier.height(8.dp))

            TextButton(onClick = {
                showTextInput = false
                textInput = ""
            }) {
                Icon(Icons.Default.Mic, contentDescription = null)
                Spacer(modifier = Modifier.width(4.dp))
                Text("Use voice instead")
            }
        } else {
            // Recording indicator
            if (isRecording) {
                WaveformIndicator(amplitude = amplitude)
                Spacer(modifier = Modifier.height(8.dp))
                Text(
                    text = formatDuration(recordingDuration),
                    style = MaterialTheme.typography.bodyMedium
                )
            }

            Spacer(modifier = Modifier.height(16.dp))

            // Record button
            val buttonColor by animateColorAsState(
                targetValue = if (isRecording) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.primary,
                label = "button_color"
            )

            Button(
                onClick = { if (isRecording) onStopRecording() else onStartRecording() },
                modifier = Modifier.size(80.dp),
                shape = CircleShape,
                colors = ButtonDefaults.buttonColors(containerColor = buttonColor)
            ) {
                Icon(
                    imageVector = if (isRecording) Icons.Default.Stop else Icons.Default.Mic,
                    contentDescription = if (isRecording) "Stop Recording" else "Start Recording",
                    modifier = Modifier.size(36.dp)
                )
            }

            Spacer(modifier = Modifier.height(8.dp))

            Text(
                text = if (isRecording) "Tap to stop" else "Tap to speak",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )

            // Type option
            if (!isRecording) {
                Spacer(modifier = Modifier.height(12.dp))
                TextButton(onClick = { showTextInput = true }) {
                    Icon(Icons.Default.Keyboard, contentDescription = null)
                    Spacer(modifier = Modifier.width(4.dp))
                    Text("Type instead")
                }
            }
        }

        // Skip button
        if (canSkip && !isRecording && !showTextInput) {
            Spacer(modifier = Modifier.height(8.dp))
            TextButton(onClick = onSkip) {
                Icon(Icons.Default.SkipNext, contentDescription = null)
                Spacer(modifier = Modifier.width(4.dp))
                Text("Skip this step")
            }
        }
    }
}

@Composable
private fun WaveformIndicator(amplitude: Float) {
    val bars = 5
    Row(
        horizontalArrangement = Arrangement.spacedBy(4.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        repeat(bars) { index ->
            val delay = index * 50
            val height by animateFloatAsState(
                targetValue = (20 + amplitude * 40 * (1 - (index - bars / 2).let { it * it } / (bars * bars).toFloat())).dp.value,
                animationSpec = tween(100, delayMillis = delay),
                label = "wave_$index"
            )
            Box(
                modifier = Modifier
                    .width(8.dp)
                    .height(height.dp)
                    .clip(RoundedCornerShape(4.dp))
                    .background(MaterialTheme.colorScheme.primary)
            )
        }
    }
}

@Composable
private fun PlayingIndicator() {
    Column(
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        CircularProgressIndicator(
            modifier = Modifier.size(48.dp),
            strokeWidth = 4.dp
        )
        Spacer(modifier = Modifier.height(16.dp))
        Text(
            text = "Listening to AI...",
            style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
    }
}

@Composable
private fun ProcessingIndicator() {
    Column(
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        CircularProgressIndicator(
            modifier = Modifier.size(48.dp)
        )
        Spacer(modifier = Modifier.height(16.dp))
        Text(
            text = "Processing...",
            style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
    }
}

@Composable
private fun CompletionSection(
    result: com.vehicleservice.jobcard.domain.model.ConversationComplete?,
    error: String?
) {
    Column(
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        if (error != null) {
            Icon(
                Icons.Default.Error,
                contentDescription = null,
                modifier = Modifier.size(64.dp),
                tint = MaterialTheme.colorScheme.error
            )
            Spacer(modifier = Modifier.height(16.dp))
            Text(
                text = "Something went wrong",
                style = MaterialTheme.typography.titleMedium,
                color = MaterialTheme.colorScheme.error
            )
            Text(
                text = error,
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                textAlign = TextAlign.Center
            )
        } else {
            Icon(
                Icons.Default.CheckCircle,
                contentDescription = null,
                modifier = Modifier.size(64.dp),
                tint = MaterialTheme.colorScheme.primary
            )
            Spacer(modifier = Modifier.height(16.dp))
            Text(
                text = "Job Card Created!",
                style = MaterialTheme.typography.titleLarge,
                fontWeight = FontWeight.Bold
            )
            result?.jobCardNumber?.let { number ->
                Spacer(modifier = Modifier.height(8.dp))
                Text(
                    text = "Job Card: $number",
                    style = MaterialTheme.typography.bodyLarge
                )
            }
            Spacer(modifier = Modifier.height(8.dp))
            Text(
                text = result?.message ?: "Your service request has been submitted.",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                textAlign = TextAlign.Center
            )
        }
    }
}

@Composable
private fun ErrorSection(
    error: String?,
    onRetry: () -> Unit
) {
    Column(
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Icon(
            Icons.Default.Error,
            contentDescription = null,
            modifier = Modifier.size(64.dp),
            tint = MaterialTheme.colorScheme.error
        )
        Spacer(modifier = Modifier.height(16.dp))
        Text(
            text = "Connection Error",
            style = MaterialTheme.typography.titleMedium,
            color = MaterialTheme.colorScheme.error
        )
        Text(
            text = error ?: "Could not connect to the server",
            style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            textAlign = TextAlign.Center
        )
        Spacer(modifier = Modifier.height(24.dp))
        Button(onClick = onRetry) {
            Icon(Icons.Default.Refresh, contentDescription = null)
            Spacer(modifier = Modifier.width(8.dp))
            Text("Retry")
        }
    }
}

private fun formatDuration(milliseconds: Int): String {
    val seconds = milliseconds / 1000
    val minutes = seconds / 60
    val remainingSeconds = seconds % 60
    return "%d:%02d".format(minutes, remainingSeconds)
}
