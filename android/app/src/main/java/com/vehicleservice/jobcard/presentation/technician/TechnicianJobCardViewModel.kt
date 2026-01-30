package com.vehicleservice.jobcard.presentation.technician

import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.vehicleservice.jobcard.domain.model.JobCard
import com.vehicleservice.jobcard.domain.model.TechnicianWorkOrder
import com.vehicleservice.jobcard.domain.repository.JobCardRepository
import com.vehicleservice.jobcard.core.Resource
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

// =====================================================
// State
// =====================================================

data class TechnicianJobCardState(
    val isLoading: Boolean = false,
    val jobCard: JobCard? = null,
    val error: String? = null,

    // Work Order (LLM-generated)
    val workOrder: TechnicianWorkOrder? = null,
    val isLoadingWorkOrder: Boolean = false,

    // Submission
    val isSubmitting: Boolean = false,
    val submitSuccess: Boolean = false
)

// =====================================================
// ViewModel
// =====================================================

@HiltViewModel
class TechnicianJobCardViewModel @Inject constructor(
    private val jobCardRepository: JobCardRepository,
    savedStateHandle: SavedStateHandle
) : ViewModel() {

    private val jobCardId: String = savedStateHandle.get<String>("id") ?: ""

    private val _state = MutableStateFlow(TechnicianJobCardState())
    val state: StateFlow<TechnicianJobCardState> = _state.asStateFlow()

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
                        _state.value = _state.value.copy(
                            isLoading = false,
                            jobCard = jobCard,
                            // Use cached work order from job card if available
                            workOrder = jobCard.technicianWorkOrder
                        )

                        // If no cached work order, fetch from API
                        if (jobCard.technicianWorkOrder == null) {
                            fetchWorkOrder()
                        }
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
                is Resource.Loading -> { }
            }
        }
    }

    private fun fetchWorkOrder() {
        viewModelScope.launch {
            _state.value = _state.value.copy(isLoadingWorkOrder = true)

            when (val result = jobCardRepository.getWorkOrder(jobCardId)) {
                is Resource.Success -> {
                    _state.value = _state.value.copy(
                        isLoadingWorkOrder = false,
                        workOrder = result.data
                    )
                }
                is Resource.Error -> {
                    // Work order generation failed, but don't block the UI
                    // The screen will show fallback data from the job card itself
                    _state.value = _state.value.copy(
                        isLoadingWorkOrder = false
                    )
                }
                is Resource.Loading -> { }
            }
        }
    }

    fun completeInspection() {
        viewModelScope.launch {
            _state.value = _state.value.copy(isSubmitting = true, error = null)

            val result = jobCardRepository.completeInspection(jobCardId)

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
                        error = result.message ?: "Failed to complete inspection"
                    )
                }
                is Resource.Loading -> { }
            }
        }
    }

    fun clearError() {
        _state.value = _state.value.copy(error = null)
    }
}
