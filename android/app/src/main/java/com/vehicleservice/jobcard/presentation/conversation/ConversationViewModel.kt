package com.vehicleservice.jobcard.presentation.conversation

import android.content.Context
import android.net.Uri
import androidx.core.content.FileProvider
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.vehicleservice.jobcard.core.AudioPlayer
import com.vehicleservice.jobcard.core.AudioRecorder
import com.vehicleservice.jobcard.core.MediaAttachment
import com.vehicleservice.jobcard.core.MediaType
import com.vehicleservice.jobcard.core.Resource
import com.vehicleservice.jobcard.domain.model.ConversationComplete
import com.vehicleservice.jobcard.domain.model.ConversationSession
import com.vehicleservice.jobcard.domain.repository.ConversationRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import dagger.hilt.android.qualifiers.ApplicationContext
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import java.io.File
import javax.inject.Inject

enum class ConversationPhase {
    IDLE,           // Not started
    PLAYING_PROMPT, // AI is speaking
    LISTENING,      // Recording user response
    PROCESSING,     // Sending response to server
    COMPLETE,       // Conversation finished
    ERROR           // Error state
}

data class ConversationState(
    val phase: ConversationPhase = ConversationPhase.IDLE,
    val sessionId: String? = null,
    val currentState: String = "welcome",
    val promptText: String = "",
    val promptAudioUrl: String? = null,
    val promptAudioBase64: String? = null,  // Base64 encoded audio (faster)
    val isPlayingPrompt: Boolean = false,
    val isRecording: Boolean = false,
    val isProcessing: Boolean = false,
    val recordingDuration: Int = 0,
    val amplitude: Float = 0f,
    val progress: Int = 1,
    val totalSteps: Int = 6,
    val canSkip: Boolean = false,
    val collectedData: Map<String, Any>? = null,
    val customerType: String? = null,
    val error: String? = null,
    val completedResult: ConversationComplete? = null,
    // Media attachments
    val attachments: List<MediaAttachment> = emptyList(),
    val showAttachmentSheet: Boolean = false,
    val maxAttachments: Int = 5
)

@HiltViewModel
class ConversationViewModel @Inject constructor(
    @ApplicationContext private val context: Context,
    private val conversationRepository: ConversationRepository
) : ViewModel() {

    private val _state = MutableStateFlow(ConversationState())
    val state: StateFlow<ConversationState> = _state.asStateFlow()

    private var audioPlayer: AudioPlayer? = null
    private var audioRecorder: AudioRecorder? = null
    private var recordingJob: Job? = null
    private var audioFile: File? = null

    init {
        audioPlayer = AudioPlayer(context)
    }

    /**
     * Start a new conversation.
     */
    fun startConversation() {
        viewModelScope.launch {
            _state.value = _state.value.copy(
                phase = ConversationPhase.PROCESSING,
                isProcessing = true,
                error = null
            )

            when (val result = conversationRepository.startConversation()) {
                is Resource.Success -> {
                    val session = result.data
                    _state.value = _state.value.copy(
                        phase = ConversationPhase.PLAYING_PROMPT,
                        sessionId = session.sessionId,
                        currentState = session.state,
                        promptText = session.promptText,
                        promptAudioUrl = session.promptAudioUrl,
                        promptAudioBase64 = session.promptAudioBase64,
                        progress = session.progress,
                        totalSteps = session.totalSteps,
                        canSkip = session.canSkip,
                        isProcessing = false
                    )
                    // Auto-play the prompt
                    playPrompt()
                }
                is Resource.Error -> {
                    _state.value = _state.value.copy(
                        phase = ConversationPhase.ERROR,
                        error = result.message,
                        isProcessing = false
                    )
                }
                is Resource.Loading -> {}
            }
        }
    }

    /**
     * Play the current prompt audio.
     * Prefers base64 audio (faster) over URL.
     */
    fun playPrompt() {
        val audioBase64 = _state.value.promptAudioBase64
        val audioUrl = _state.value.promptAudioUrl

        android.util.Log.d("ConversationVM", "playPrompt called - base64: ${audioBase64?.length ?: "null"}, url: ${audioUrl ?: "null"}")

        if (audioBase64 != null || audioUrl != null) {
            _state.value = _state.value.copy(
                isPlayingPrompt = true,
                phase = ConversationPhase.PLAYING_PROMPT
            )

            // Timeout fallback - if audio doesn't finish in 30 seconds, move to listening
            viewModelScope.launch {
                delay(30000)
                if (_state.value.isPlayingPrompt) {
                    android.util.Log.w("ConversationVM", "Audio playback timeout, moving to LISTENING")
                    _state.value = _state.value.copy(
                        isPlayingPrompt = false,
                        phase = ConversationPhase.LISTENING
                    )
                }
            }

            viewModelScope.launch {
                val onComplete: () -> Unit = {
                    android.util.Log.d("ConversationVM", "Audio playback complete")
                    _state.value = _state.value.copy(
                        isPlayingPrompt = false,
                        phase = ConversationPhase.LISTENING
                    )
                }

                val onError: (String) -> Unit = { error ->
                    android.util.Log.e("ConversationVM", "Audio playback error: $error")
                    // Don't show error to user - prompt text is visible on screen
                    // Just move to LISTENING phase so the conversation continues
                    _state.value = _state.value.copy(
                        isPlayingPrompt = false,
                        phase = ConversationPhase.LISTENING
                    )
                }

                // Prefer base64 (faster, no extra network request)
                // If base64 fails, fallback to URL
                try {
                    if (audioBase64 != null && audioBase64.length >= 100) {
                        android.util.Log.d("ConversationVM", "Playing from base64 (${audioBase64.length} chars)")
                        audioPlayer?.playFromBase64(
                            base64Audio = audioBase64,
                            onComplete = onComplete,
                            onError = { error ->
                                android.util.Log.w("ConversationVM", "Base64 playback failed: $error, trying URL fallback")
                                // Try URL as fallback
                                if (audioUrl != null) {
                                    viewModelScope.launch {
                                        audioPlayer?.playFromUrl(
                                            url = audioUrl,
                                            onComplete = onComplete,
                                            onError = onError
                                        )
                                    }
                                } else {
                                    onError(error)
                                }
                            }
                        )
                    } else if (audioUrl != null) {
                        android.util.Log.d("ConversationVM", "Playing from URL: $audioUrl")
                        audioPlayer?.playFromUrl(
                            url = audioUrl,
                            onComplete = onComplete,
                            onError = onError
                        )
                    } else {
                        android.util.Log.w("ConversationVM", "No valid audio data, skipping playback")
                        onComplete()
                    }
                } catch (e: Exception) {
                    android.util.Log.e("ConversationVM", "Exception playing audio", e)
                    onComplete() // Skip audio, don't block conversation
                }
            }
        } else {
            android.util.Log.d("ConversationVM", "No audio available, going to LISTENING phase")
            // No audio, go directly to listening
            _state.value = _state.value.copy(
                phase = ConversationPhase.LISTENING
            )
        }
    }

    /**
     * Start recording user's voice response.
     */
    fun startRecording() {
        try {
            audioRecorder = AudioRecorder(context)
            audioFile = audioRecorder?.startRecording()

            _state.value = _state.value.copy(
                isRecording = true,
                recordingDuration = 0,
                amplitude = 0f,
                error = null
            )

            recordingJob = viewModelScope.launch {
                while (isActive && _state.value.isRecording) {
                    delay(100)
                    val amplitude = audioRecorder?.getAmplitude() ?: 0
                    _state.value = _state.value.copy(
                        recordingDuration = _state.value.recordingDuration + 100,
                        amplitude = (amplitude / 32767f).coerceIn(0f, 1f)
                    )
                }
            }
        } catch (e: Exception) {
            _state.value = _state.value.copy(
                error = "Failed to start recording: ${e.message}"
            )
        }
    }

    /**
     * Stop recording and submit the response.
     */
    fun stopRecordingAndSubmit() {
        recordingJob?.cancel()
        val file = audioRecorder?.stopRecording()
        audioRecorder = null

        _state.value = _state.value.copy(
            isRecording = false,
            amplitude = 0f
        )

        if (file != null && file.exists()) {
            submitVoiceResponse(file)
        } else {
            _state.value = _state.value.copy(
                error = "Recording failed - no audio captured"
            )
        }
    }

    /**
     * Cancel recording without submitting.
     */
    fun cancelRecording() {
        recordingJob?.cancel()
        audioRecorder?.cancelRecording()
        audioRecorder = null

        _state.value = _state.value.copy(
            isRecording = false,
            recordingDuration = 0,
            amplitude = 0f
        )
    }

    /**
     * Submit voice response to the server.
     */
    private fun submitVoiceResponse(audioFile: File) {
        val sessionId = _state.value.sessionId ?: return

        viewModelScope.launch {
            _state.value = _state.value.copy(
                phase = ConversationPhase.PROCESSING,
                isProcessing = true
            )

            when (val result = conversationRepository.submitVoiceResponse(sessionId, audioFile)) {
                is Resource.Success -> {
                    handleSessionUpdate(result.data)
                }
                is Resource.Error -> {
                    _state.value = _state.value.copy(
                        phase = ConversationPhase.LISTENING,
                        error = result.message,
                        isProcessing = false
                    )
                }
                is Resource.Loading -> {}
            }
        }
    }

    /**
     * Submit text response as backup.
     */
    fun submitTextResponse(text: String) {
        val sessionId = _state.value.sessionId ?: return

        viewModelScope.launch {
            _state.value = _state.value.copy(
                phase = ConversationPhase.PROCESSING,
                isProcessing = true
            )

            when (val result = conversationRepository.submitTextResponse(sessionId, text)) {
                is Resource.Success -> {
                    handleSessionUpdate(result.data)
                }
                is Resource.Error -> {
                    _state.value = _state.value.copy(
                        phase = ConversationPhase.LISTENING,
                        error = result.message,
                        isProcessing = false
                    )
                }
                is Resource.Loading -> {}
            }
        }
    }

    /**
     * Skip the current optional step.
     */
    fun skipCurrentStep() {
        val sessionId = _state.value.sessionId ?: return

        if (!_state.value.canSkip) return

        viewModelScope.launch {
            _state.value = _state.value.copy(
                phase = ConversationPhase.PROCESSING,
                isProcessing = true
            )

            when (val result = conversationRepository.skipCurrentStep(sessionId)) {
                is Resource.Success -> {
                    handleSessionUpdate(result.data)
                }
                is Resource.Error -> {
                    _state.value = _state.value.copy(
                        phase = ConversationPhase.LISTENING,
                        error = result.message,
                        isProcessing = false
                    )
                }
                is Resource.Loading -> {}
            }
        }
    }

    /**
     * Handle session update from server response.
     */
    private fun handleSessionUpdate(session: ConversationSession) {
        if (session.isComplete) {
            // Conversation complete - now complete and create job card
            completeConversation()
        } else {
            _state.value = _state.value.copy(
                phase = ConversationPhase.PLAYING_PROMPT,
                currentState = session.state,
                promptText = session.promptText,
                promptAudioUrl = session.promptAudioUrl,
                promptAudioBase64 = session.promptAudioBase64,
                progress = session.progress,
                totalSteps = session.totalSteps,
                canSkip = session.canSkip,
                collectedData = session.collectedData,
                customerType = session.customerType,
                isProcessing = false
            )
            // Auto-play the next prompt
            playPrompt()
        }
    }

    /**
     * Complete the conversation and create job card.
     */
    private fun completeConversation() {
        val sessionId = _state.value.sessionId ?: return

        viewModelScope.launch {
            when (val result = conversationRepository.complete(sessionId)) {
                is Resource.Success -> {
                    _state.value = _state.value.copy(
                        phase = ConversationPhase.COMPLETE,
                        completedResult = result.data,
                        isProcessing = false
                    )
                }
                is Resource.Error -> {
                    _state.value = _state.value.copy(
                        phase = ConversationPhase.COMPLETE,
                        error = result.message,
                        isProcessing = false
                    )
                }
                is Resource.Loading -> {}
            }
        }
    }

    /**
     * Cancel the conversation.
     */
    fun cancelConversation() {
        val sessionId = _state.value.sessionId ?: return

        viewModelScope.launch {
            conversationRepository.cancel(sessionId)
        }

        cleanup()
        _state.value = ConversationState()
    }

    /**
     * Clear error state.
     */
    fun clearError() {
        _state.value = _state.value.copy(error = null)
    }

    /**
     * Reset to start a new conversation.
     */
    fun reset() {
        cleanup()
        _state.value = ConversationState()
    }

    // =====================================================
    // Attachment Handling
    // =====================================================

    private var cameraFileUri: Uri? = null
    private var videoFileUri: Uri? = null

    fun showAttachmentSheet() {
        _state.value = _state.value.copy(showAttachmentSheet = true)
    }

    fun hideAttachmentSheet() {
        _state.value = _state.value.copy(showAttachmentSheet = false)
    }

    fun prepareCameraCapture(): Uri? {
        val photoFile = File(
            context.cacheDir,
            "photo_${System.currentTimeMillis()}.jpg"
        )
        cameraFileUri = FileProvider.getUriForFile(
            context,
            "${context.packageName}.fileprovider",
            photoFile
        )
        return cameraFileUri
    }

    fun getCameraFileUri(): Uri? = cameraFileUri

    fun onCameraCaptureComplete(success: Boolean) {
        hideAttachmentSheet()
        if (success && cameraFileUri != null) {
            val file = File(context.cacheDir, cameraFileUri!!.lastPathSegment ?: "photo.jpg")
            // Copy from content URI to file if needed
            try {
                context.contentResolver.openInputStream(cameraFileUri!!)?.use { input ->
                    file.outputStream().use { output ->
                        input.copyTo(output)
                    }
                }
                addAttachment(MediaAttachment(
                    file = file,
                    type = MediaType.IMAGE,
                    thumbnailUri = cameraFileUri
                ))
            } catch (e: Exception) {
                _state.value = _state.value.copy(error = "Failed to save photo: ${e.message}")
            }
        }
        cameraFileUri = null
    }

    fun prepareVideoCapture(): Uri? {
        val videoFile = File(
            context.cacheDir,
            "video_${System.currentTimeMillis()}.mp4"
        )
        videoFileUri = FileProvider.getUriForFile(
            context,
            "${context.packageName}.fileprovider",
            videoFile
        )
        return videoFileUri
    }

    fun getVideoFileUri(): Uri? = videoFileUri

    fun onVideoCaptureComplete(success: Boolean) {
        hideAttachmentSheet()
        if (success && videoFileUri != null) {
            val file = File(context.cacheDir, videoFileUri!!.lastPathSegment ?: "video.mp4")
            try {
                context.contentResolver.openInputStream(videoFileUri!!)?.use { input ->
                    file.outputStream().use { output ->
                        input.copyTo(output)
                    }
                }
                addAttachment(MediaAttachment(
                    file = file,
                    type = MediaType.VIDEO,
                    thumbnailUri = videoFileUri
                ))
            } catch (e: Exception) {
                _state.value = _state.value.copy(error = "Failed to save video: ${e.message}")
            }
        }
        videoFileUri = null
    }

    fun addFromGallery(uris: List<Uri>) {
        hideAttachmentSheet()
        val currentAttachments = _state.value.attachments.toMutableList()
        val remaining = _state.value.maxAttachments - currentAttachments.size

        uris.take(remaining).forEach { uri ->
            try {
                val isVideo = context.contentResolver.getType(uri)?.startsWith("video/") == true
                val extension = if (isVideo) "mp4" else "jpg"
                val file = File(context.cacheDir, "gallery_${System.currentTimeMillis()}_${uri.hashCode()}.$extension")

                context.contentResolver.openInputStream(uri)?.use { input ->
                    file.outputStream().use { output ->
                        input.copyTo(output)
                    }
                }

                currentAttachments.add(MediaAttachment(
                    file = file,
                    type = if (isVideo) MediaType.VIDEO else MediaType.IMAGE,
                    thumbnailUri = uri
                ))
            } catch (e: Exception) {
                android.util.Log.e("ConversationVM", "Failed to add from gallery", e)
            }
        }

        _state.value = _state.value.copy(attachments = currentAttachments)
    }

    private fun addAttachment(attachment: MediaAttachment) {
        if (_state.value.attachments.size < _state.value.maxAttachments) {
            _state.value = _state.value.copy(
                attachments = _state.value.attachments + attachment
            )
        }
    }

    fun removeAttachment(attachmentId: String) {
        val attachment = _state.value.attachments.find { it.id == attachmentId }
        attachment?.file?.delete()
        _state.value = _state.value.copy(
            attachments = _state.value.attachments.filter { it.id != attachmentId }
        )
    }

    /**
     * Cleanup resources.
     */
    private fun cleanup() {
        recordingJob?.cancel()
        audioRecorder?.cancelRecording()
        audioRecorder = null
        audioPlayer?.release()
        // Clear attachment files
        _state.value.attachments.forEach { it.file.delete() }
    }

    override fun onCleared() {
        super.onCleared()
        cleanup()
    }
}
