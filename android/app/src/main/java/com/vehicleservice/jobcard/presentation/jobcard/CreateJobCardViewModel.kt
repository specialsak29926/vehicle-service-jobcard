package com.vehicleservice.jobcard.presentation.jobcard

import android.content.Context
import android.net.Uri
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.vehicleservice.jobcard.core.AudioRecorder
import com.vehicleservice.jobcard.core.MediaAttachment
import com.vehicleservice.jobcard.core.MediaAttachmentManager
import com.vehicleservice.jobcard.core.Resource
import com.vehicleservice.jobcard.domain.model.JobCard
import com.vehicleservice.jobcard.domain.model.Vehicle
import com.vehicleservice.jobcard.domain.repository.JobCardRepository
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

enum class InputMethod {
    VOICE, TEXT
}

enum class RecordingState {
    IDLE, RECORDING, STOPPED
}

data class CreateJobCardState(
    val selectedVehicle: Vehicle? = null,
    val inputMethod: InputMethod? = null,
    val recordingState: RecordingState = RecordingState.IDLE,
    val recordingDuration: Int = 0,
    val amplitude: Float = 0f,
    val audioFile: File? = null,
    val textInput: String = "",
    val isLoading: Boolean = false,
    val error: String? = null,
    val createdJobCard: JobCard? = null,
    // Attachment support
    val attachments: List<MediaAttachment> = emptyList(),
    val maxAttachments: Int = 5,
    val showAttachmentSheet: Boolean = false,
    val pendingCameraFile: File? = null,
    val pendingVideoFile: File? = null
)

@HiltViewModel
class CreateJobCardViewModel @Inject constructor(
    @ApplicationContext private val context: Context,
    private val jobCardRepository: JobCardRepository
) : ViewModel() {

    private val _state = MutableStateFlow(CreateJobCardState())
    val state: StateFlow<CreateJobCardState> = _state.asStateFlow()

    private var audioRecorder: AudioRecorder? = null
    private var recordingJob: Job? = null
    private val mediaAttachmentManager = MediaAttachmentManager(context)

    init {
        // Observe attachment changes
        viewModelScope.launch {
            mediaAttachmentManager.attachments.collect { attachments ->
                _state.value = _state.value.copy(attachments = attachments)
            }
        }
    }

    fun setVehicle(vehicle: Vehicle) {
        _state.value = _state.value.copy(selectedVehicle = vehicle)
    }

    fun setInputMethod(method: InputMethod) {
        _state.value = _state.value.copy(inputMethod = method)
    }

    // Attachment management
    fun showAttachmentSheet() {
        _state.value = _state.value.copy(showAttachmentSheet = true)
    }

    fun hideAttachmentSheet() {
        _state.value = _state.value.copy(showAttachmentSheet = false)
    }

    fun prepareCameraCapture(): File {
        val file = mediaAttachmentManager.createTempImageFile()
        _state.value = _state.value.copy(pendingCameraFile = file)
        return file
    }

    fun getCameraFileUri(): Uri? {
        val file = _state.value.pendingCameraFile ?: return null
        return mediaAttachmentManager.getUriForFile(file)
    }

    fun prepareVideoCapture(): File {
        val file = mediaAttachmentManager.createTempVideoFile()
        _state.value = _state.value.copy(pendingVideoFile = file)
        return file
    }

    fun getVideoFileUri(): Uri? {
        val file = _state.value.pendingVideoFile ?: return null
        return mediaAttachmentManager.getUriForFile(file)
    }

    fun onCameraCaptureComplete(success: Boolean) {
        if (success) {
            val file = _state.value.pendingCameraFile
            if (file != null && file.exists()) {
                viewModelScope.launch {
                    mediaAttachmentManager.addFromCamera(file)
                }
            }
        }
        _state.value = _state.value.copy(pendingCameraFile = null)
    }

    fun onVideoCaptureComplete(success: Boolean) {
        if (success) {
            val file = _state.value.pendingVideoFile
            if (file != null && file.exists()) {
                viewModelScope.launch {
                    mediaAttachmentManager.addVideo(file)
                }
            }
        }
        _state.value = _state.value.copy(pendingVideoFile = null)
    }

    fun addFromGallery(uris: List<Uri>) {
        viewModelScope.launch {
            mediaAttachmentManager.addFromGallery(uris)
        }
    }

    fun removeAttachment(attachmentId: String) {
        mediaAttachmentManager.remove(attachmentId)
    }

    fun clearAttachments() {
        mediaAttachmentManager.clear()
    }

    fun getAttachmentFiles(): List<File> {
        return mediaAttachmentManager.getFiles()
    }

    fun startRecording() {
        try {
            audioRecorder = AudioRecorder(context)
            val file = audioRecorder?.startRecording()
            _state.value = _state.value.copy(
                recordingState = RecordingState.RECORDING,
                recordingDuration = 0,
                audioFile = file
            )

            recordingJob = viewModelScope.launch {
                while (isActive && _state.value.recordingState == RecordingState.RECORDING) {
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

    fun stopRecording() {
        recordingJob?.cancel()
        val file = audioRecorder?.stopRecording()
        audioRecorder = null
        _state.value = _state.value.copy(
            recordingState = RecordingState.STOPPED,
            audioFile = file
        )
    }

    fun cancelRecording() {
        recordingJob?.cancel()
        audioRecorder?.cancelRecording()
        audioRecorder = null
        _state.value = _state.value.copy(
            recordingState = RecordingState.IDLE,
            recordingDuration = 0,
            audioFile = null
        )
    }

    fun updateTextInput(text: String) {
        _state.value = _state.value.copy(textInput = text)
    }

    fun submitVoiceJobCard() {
        val vehicle = _state.value.selectedVehicle
        val audioFile = _state.value.audioFile
        val imageFiles = getAttachmentFiles()

        if (vehicle == null) {
            _state.value = _state.value.copy(error = "No vehicle selected")
            return
        }

        if (audioFile == null || !audioFile.exists()) {
            _state.value = _state.value.copy(error = "No audio recording found")
            return
        }

        viewModelScope.launch {
            _state.value = _state.value.copy(isLoading = true, error = null)

            val result = if (imageFiles.isNotEmpty()) {
                // Use multimodal endpoint when attachments are present
                jobCardRepository.createMultimodal(
                    vehicleId = vehicle.id ?: "",
                    audioFile = audioFile,
                    imageFiles = imageFiles,
                    text = null
                )
            } else {
                // Use audio-only endpoint
                jobCardRepository.createFromAudio(vehicle.id ?: "", audioFile)
            }

            when (result) {
                is Resource.Success -> {
                    _state.value = _state.value.copy(
                        isLoading = false,
                        createdJobCard = result.data
                    )
                }
                is Resource.Error -> {
                    _state.value = _state.value.copy(
                        isLoading = false,
                        error = result.message
                    )
                }
                is Resource.Loading -> {}
            }
        }
    }

    fun submitTextJobCard() {
        val vehicle = _state.value.selectedVehicle
        val text = _state.value.textInput.trim()
        val imageFiles = getAttachmentFiles()

        if (vehicle == null) {
            _state.value = _state.value.copy(error = "No vehicle selected")
            return
        }

        if (text.length < 10) {
            _state.value = _state.value.copy(error = "Please enter at least 10 characters")
            return
        }

        viewModelScope.launch {
            _state.value = _state.value.copy(isLoading = true, error = null)

            val result = if (imageFiles.isNotEmpty()) {
                // Use multimodal endpoint when attachments are present
                jobCardRepository.createMultimodal(
                    vehicleId = vehicle.id ?: "",
                    audioFile = null,
                    imageFiles = imageFiles,
                    text = text
                )
            } else {
                // Use text-only endpoint
                jobCardRepository.createFromText(vehicle.id ?: "", text)
            }

            when (result) {
                is Resource.Success -> {
                    _state.value = _state.value.copy(
                        isLoading = false,
                        createdJobCard = result.data
                    )
                }
                is Resource.Error -> {
                    _state.value = _state.value.copy(
                        isLoading = false,
                        error = result.message
                    )
                }
                is Resource.Loading -> {}
            }
        }
    }

    fun clearError() {
        _state.value = _state.value.copy(error = null)
    }

    fun reset() {
        cancelRecording()
        clearAttachments()
        _state.value = CreateJobCardState()
    }

    override fun onCleared() {
        super.onCleared()
        cancelRecording()
        clearAttachments()
    }
}
