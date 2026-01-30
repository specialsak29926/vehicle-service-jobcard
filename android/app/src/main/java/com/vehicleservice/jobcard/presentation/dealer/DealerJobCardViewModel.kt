package com.vehicleservice.jobcard.presentation.dealer

import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.vehicleservice.jobcard.domain.model.JobCard
import com.vehicleservice.jobcard.domain.repository.JobCardRepository
import com.vehicleservice.jobcard.core.Resource
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

data class DealerJobCardState(
    val isLoading: Boolean = false,
    val jobCard: JobCard? = null,
    val error: String? = null,
    // Editable fields
    val selectedServiceType: String? = null,
    val selectedMaintenance: Set<String> = emptySet(),
    val selectedRepairs: Set<String> = emptySet(),
    val dealerNotes: String = "",
    // Submission
    val isSubmitting: Boolean = false,
    val submitSuccess: Boolean = false
)

@HiltViewModel
class DealerJobCardViewModel @Inject constructor(
    private val jobCardRepository: JobCardRepository,
    savedStateHandle: SavedStateHandle
) : ViewModel() {

    private val jobCardId: String = savedStateHandle.get<String>("id") ?: ""

    private val _state = MutableStateFlow(DealerJobCardState())
    val state: StateFlow<DealerJobCardState> = _state.asStateFlow()

    init {
        loadJobCard()
    }

    fun loadJobCard() {
        if (jobCardId.isEmpty()) {
            _state.value = _state.value.copy(error = "Invalid job card ID")
            return
        }

        viewModelScope.launch {
            _state.value = _state.value.copy(isLoading = true, error = null)

            when (val result = jobCardRepository.getJobCard(jobCardId)) {
                is Resource.Success -> {
                    val jobCard = result.data
                    if (jobCard != null) {
                        // Initialize editable state from job card data
                        val selectedMaintenance = jobCard.maintenanceSelections
                            ?.filter { it.selected }
                            ?.map { it.id }
                            ?.toSet() ?: emptySet()

                        val selectedRepairs = jobCard.repairSelections
                            ?.filter { it.selected }
                            ?.map { it.id }
                            ?.toSet() ?: emptySet()

                        _state.value = _state.value.copy(
                            isLoading = false,
                            jobCard = jobCard,
                            selectedServiceType = jobCard.structuredServiceType,
                            selectedMaintenance = selectedMaintenance,
                            selectedRepairs = selectedRepairs,
                            dealerNotes = jobCard.dealerNotes ?: ""
                        )
                    } else {
                        _state.value = _state.value.copy(
                            isLoading = false,
                            error = "Job card not found"
                        )
                    }
                }
                is Resource.Error -> {
                    _state.value = _state.value.copy(
                        isLoading = false,
                        error = result.message ?: "Failed to load job card"
                    )
                }
                is Resource.Loading -> {
                    // Already handled
                }
            }
        }
    }

    fun updateServiceType(serviceType: String) {
        _state.value = _state.value.copy(selectedServiceType = serviceType)
    }

    fun toggleMaintenance(maintenanceId: String) {
        val current = _state.value.selectedMaintenance
        val updated = if (current.contains(maintenanceId)) {
            current - maintenanceId
        } else {
            current + maintenanceId
        }
        _state.value = _state.value.copy(selectedMaintenance = updated)
    }

    fun toggleRepair(repairId: String) {
        val current = _state.value.selectedRepairs
        val updated = if (current.contains(repairId)) {
            current - repairId
        } else {
            current + repairId
        }
        _state.value = _state.value.copy(selectedRepairs = updated)
    }

    fun updateDealerNotes(notes: String) {
        _state.value = _state.value.copy(dealerNotes = notes)
    }

    fun submitToTechnician() {
        val currentState = _state.value
        if (currentState.selectedServiceType == null) {
            _state.value = _state.value.copy(error = "Please select a service type")
            return
        }

        viewModelScope.launch {
            _state.value = _state.value.copy(isSubmitting = true, error = null)

            val result = jobCardRepository.confirmDealerSelections(
                jobCardId = jobCardId,
                serviceType = currentState.selectedServiceType,
                maintenanceSelections = currentState.selectedMaintenance.toList(),
                repairSelections = currentState.selectedRepairs.toList(),
                dealerNotes = currentState.dealerNotes.ifBlank { null }
            )

            when (result) {
                is Resource.Success -> {
                    _state.value = _state.value.copy(
                        isSubmitting = false,
                        submitSuccess = true
                    )
                }
                is Resource.Error -> {
                    _state.value = _state.value.copy(
                        isSubmitting = false,
                        error = result.message ?: "Failed to submit"
                    )
                }
                is Resource.Loading -> {
                    // Already handled
                }
            }
        }
    }
}
