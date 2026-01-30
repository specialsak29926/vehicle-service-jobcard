package com.vehicleservice.jobcard.presentation.customer

import android.content.Context
import android.net.Uri
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.vehicleservice.jobcard.core.AudioRecorder
import com.vehicleservice.jobcard.core.MediaAttachment
import com.vehicleservice.jobcard.core.MediaAttachmentManager
import com.vehicleservice.jobcard.core.Resource
import com.vehicleservice.jobcard.domain.model.JobCard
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

enum class AudioInputMode {
    NONE, RECORDING, UPLOADED
}

enum class RecordingState {
    IDLE, RECORDING, STOPPED
}

data class CustomerReportState(
    val inputMode: AudioInputMode = AudioInputMode.NONE,
    val recordingState: RecordingState = RecordingState.IDLE,
    val recordingDuration: Int = 0,
    val amplitude: Float = 0f,
    val audioFile: File? = null,
    val uploadedFileName: String? = null,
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
class CustomerReportViewModel @Inject constructor(
    @ApplicationContext private val context: Context,
    private val jobCardRepository: JobCardRepository
) : ViewModel() {

    private val _state = MutableStateFlow(CustomerReportState())
    val state: StateFlow<CustomerReportState> = _state.asStateFlow()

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
                inputMode = AudioInputMode.RECORDING,
                recordingState = RecordingState.RECORDING,
                recordingDuration = 0,
                audioFile = file,
                uploadedFileName = null,
                error = null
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
            inputMode = AudioInputMode.NONE,
            recordingState = RecordingState.IDLE,
            recordingDuration = 0,
            audioFile = null,
            amplitude = 0f
        )
    }

    fun selectAudioFile(uri: Uri) {
        viewModelScope.launch {
            try {
                val tempFile = copyUriToFile(uri)
                val fileName = getFileName(uri) ?: "audio_file"
                _state.value = _state.value.copy(
                    inputMode = AudioInputMode.UPLOADED,
                    recordingState = RecordingState.STOPPED,
                    audioFile = tempFile,
                    uploadedFileName = fileName,
                    error = null
                )
            } catch (e: Exception) {
                _state.value = _state.value.copy(
                    error = "Failed to load audio file: ${e.message}"
                )
            }
        }
    }

    private fun copyUriToFile(uri: Uri): File {
        val inputStream = context.contentResolver.openInputStream(uri)
            ?: throw IllegalStateException("Cannot open input stream")
        val tempFile = File(context.cacheDir, "upload_${System.currentTimeMillis()}.m4a")
        inputStream.use { input ->
            tempFile.outputStream().use { output ->
                input.copyTo(output)
            }
        }
        return tempFile
    }

    private fun getFileName(uri: Uri): String? {
        val cursor = context.contentResolver.query(uri, null, null, null, null)
        return cursor?.use {
            if (it.moveToFirst()) {
                val nameIndex = it.getColumnIndex(android.provider.OpenableColumns.DISPLAY_NAME)
                if (nameIndex >= 0) it.getString(nameIndex) else null
            } else null
        }
    }

    fun clearSelection() {
        _state.value.audioFile?.delete()
        _state.value = _state.value.copy(
            inputMode = AudioInputMode.NONE,
            recordingState = RecordingState.IDLE,
            recordingDuration = 0,
            audioFile = null,
            uploadedFileName = null,
            amplitude = 0f
        )
    }

    fun submitJobCard() {
        val audioFile = _state.value.audioFile
        val imageFiles = getAttachmentFiles()

        if (audioFile == null || !audioFile.exists()) {
            _state.value = _state.value.copy(error = "No audio recording found")
            return
        }

        viewModelScope.launch {
            _state.value = _state.value.copy(isLoading = true, error = null)

            val result = if (imageFiles.isNotEmpty()) {
                // Use customer multimodal endpoint when attachments are present
                jobCardRepository.createCustomerMultimodal(audioFile, imageFiles)
            } else {
                // Use audio-only endpoint
                jobCardRepository.createCustomerJobCard(audioFile)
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
        _state.value = CustomerReportState()
    }

    override fun onCleared() {
        super.onCleared()
        cancelRecording()
        clearAttachments()
    }
}
