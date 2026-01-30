package com.vehicleservice.jobcard.presentation.checkin

import android.content.Context
import android.net.Uri
import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.vehicleservice.jobcard.core.Resource
import com.vehicleservice.jobcard.domain.model.BodyMark
import com.vehicleservice.jobcard.domain.repository.JobCardRepository
import com.vehicleservice.jobcard.presentation.checkin.components.DamageMarkData
import dagger.hilt.android.lifecycle.HiltViewModel
import dagger.hilt.android.qualifiers.ApplicationContext
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import java.io.File
import java.util.UUID
import javax.inject.Inject

data class VehicleCheckinState(
    val jobCardId: String = "",
    val fuelLevel: String? = null,
    val bodyMarks: List<BodyMark> = emptyList(),
    val photoUris: List<Uri> = emptyList(),
    val photoFiles: List<File> = emptyList(),
    val exteriorNotes: String = "",
    val interiorNotes: String = "",
    val comments: String = "",
    val conditionSummary: String? = null,
    val expectedDeliveryAt: String? = null,

    // Loading states
    val isAnalyzingPhotos: Boolean = false,
    val isSubmitting: Boolean = false,
    val analyzeError: String? = null,
    val submitError: String? = null,
    val submitSuccess: Boolean = false
)

@HiltViewModel
class VehicleCheckinViewModel @Inject constructor(
    private val repository: JobCardRepository,
    @ApplicationContext private val context: Context,
    savedStateHandle: SavedStateHandle
) : ViewModel() {

    private val _state = MutableStateFlow(VehicleCheckinState())
    val state: StateFlow<VehicleCheckinState> = _state.asStateFlow()

    init {
        val jobCardId = savedStateHandle.get<String>("id") ?: ""
        _state.update { it.copy(jobCardId = jobCardId) }
    }

    fun setFuelLevel(level: String) {
        _state.update { it.copy(fuelLevel = level) }
    }

    fun setExteriorNotes(notes: String) {
        _state.update { it.copy(exteriorNotes = notes) }
    }

    fun setInteriorNotes(notes: String) {
        _state.update { it.copy(interiorNotes = notes) }
    }

    fun setComments(comments: String) {
        _state.update { it.copy(comments = comments) }
    }

    fun setExpectedDelivery(dateTime: String?) {
        _state.update { it.copy(expectedDeliveryAt = dateTime) }
    }

    fun addPhotoUri(uri: Uri) {
        _state.update { it.copy(photoUris = it.photoUris + uri) }
        // Copy to a temp file for upload
        try {
            val inputStream = context.contentResolver.openInputStream(uri)
            val tempFile = File.createTempFile("checkin_photo_", ".jpg", context.cacheDir)
            inputStream?.use { input ->
                tempFile.outputStream().use { output ->
                    input.copyTo(output)
                }
            }
            _state.update { it.copy(photoFiles = it.photoFiles + tempFile) }
        } catch (e: Exception) {
            // Silently ignore copy failures
        }
    }

    fun removePhoto(index: Int) {
        _state.update { st ->
            val newUris = st.photoUris.toMutableList().apply { if (index in indices) removeAt(index) }
            val newFiles = st.photoFiles.toMutableList().apply { if (index in indices) removeAt(index) }
            st.copy(photoUris = newUris, photoFiles = newFiles)
        }
    }

    fun addMark(data: DamageMarkData) {
        val mark = BodyMark(
            location = null,
            type = data.type,
            notes = data.notes,
            view = data.view,
            x = data.x,
            y = data.y,
            description = data.description,
            severity = data.severity,
            aiDetected = data.aiDetected
        )
        _state.update { it.copy(bodyMarks = it.bodyMarks + mark) }
    }

    fun updateMark(oldMark: BodyMark, data: DamageMarkData) {
        _state.update { st ->
            val newMarks = st.bodyMarks.map { mark ->
                if (mark === oldMark) {
                    mark.copy(
                        type = data.type,
                        severity = data.severity,
                        notes = data.notes,
                        description = data.description
                    )
                } else mark
            }
            st.copy(bodyMarks = newMarks)
        }
    }

    fun deleteMark(mark: BodyMark) {
        _state.update { st ->
            st.copy(bodyMarks = st.bodyMarks.filter { it !== mark })
        }
    }

    fun analyzePhotos() {
        val files = _state.value.photoFiles
        if (files.isEmpty()) return

        viewModelScope.launch {
            _state.update { it.copy(isAnalyzingPhotos = true, analyzeError = null) }

            when (val result = repository.analyzeVehiclePhotos(_state.value.jobCardId, files)) {
                is Resource.Success -> {
                    val response = result.data
                    if (response != null) {
                        // Convert response body marks to domain marks
                        val aiMarks = response.bodyMarks.map { dto ->
                            BodyMark(
                                location = dto.location,
                                type = dto.type,
                                notes = dto.notes,
                                view = dto.view,
                                x = dto.x,
                                y = dto.y,
                                description = dto.description,
                                severity = dto.severity,
                                aiDetected = dto.aiDetected ?: true
                            )
                        }
                        _state.update { st ->
                            // Replace previous AI marks (keep manual ones), add new AI marks
                            val manualMarks = st.bodyMarks.filter { !it.aiDetected }
                            st.copy(
                                bodyMarks = manualMarks + aiMarks,
                                conditionSummary = response.conditionSummary,
                                // Auto-fill notes only if currently blank
                                exteriorNotes = if (st.exteriorNotes.isBlank()) response.exteriorNotes ?: "" else st.exteriorNotes,
                                interiorNotes = if (st.interiorNotes.isBlank()) response.interiorNotes ?: "" else st.interiorNotes,
                                isAnalyzingPhotos = false
                            )
                        }
                    } else {
                        _state.update { it.copy(isAnalyzingPhotos = false) }
                    }
                }
                is Resource.Error -> {
                    _state.update {
                        it.copy(
                            isAnalyzingPhotos = false,
                            analyzeError = result.message ?: "Failed to analyze photos"
                        )
                    }
                }
                is Resource.Loading -> {}
            }
        }
    }

    fun submitCheckin() {
        val st = _state.value
        if (st.fuelLevel == null) {
            _state.update { it.copy(submitError = "Please select fuel level") }
            return
        }

        viewModelScope.launch {
            _state.update { it.copy(isSubmitting = true, submitError = null) }

            val preServiceCondition = mutableMapOf<String, Any?>(
                "exterior_notes" to st.exteriorNotes.ifBlank { null },
                "interior_notes" to st.interiorNotes.ifBlank { null },
                "comments" to st.comments.ifBlank { null },
                "body_marks" to st.bodyMarks.map { mark ->
                    mapOf(
                        "view" to mark.view,
                        "x" to mark.x,
                        "y" to mark.y,
                        "type" to mark.type,
                        "description" to mark.description,
                        "severity" to mark.severity,
                        "notes" to mark.notes,
                        "ai_detected" to mark.aiDetected
                    )
                },
                "condition_summary" to st.conditionSummary
            )

            when (val result = repository.submitVehicleCheckin(
                jobCardId = st.jobCardId,
                fuelLevel = st.fuelLevel,
                preServiceCondition = preServiceCondition,
                expectedDeliveryAt = st.expectedDeliveryAt
            )) {
                is Resource.Success -> {
                    _state.update { it.copy(isSubmitting = false, submitSuccess = true) }
                }
                is Resource.Error -> {
                    _state.update {
                        it.copy(
                            isSubmitting = false,
                            submitError = result.message ?: "Failed to submit check-in"
                        )
                    }
                }
                is Resource.Loading -> {}
            }
        }
    }

    fun clearError() {
        _state.update { it.copy(analyzeError = null, submitError = null) }
    }
}
