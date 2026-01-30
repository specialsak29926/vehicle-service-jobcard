package com.vehicleservice.jobcard.presentation.technician

import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.vehicleservice.jobcard.domain.model.GuidedRepairSession
import com.vehicleservice.jobcard.domain.model.GuidedStep
import com.vehicleservice.jobcard.domain.repository.JobCardRepository
import com.vehicleservice.jobcard.core.Resource
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

data class GuidedRepairState(
    val isLoading: Boolean = true,
    val session: GuidedRepairSession? = null,
    val currentStepIndex: Int = 0,
    val completedSteps: Set<Int> = emptySet(),
    val error: String? = null
) {
    val currentStep: GuidedStep?
        get() = session?.steps?.getOrNull(currentStepIndex)

    val totalSteps: Int
        get() = session?.totalSteps ?: 0

    val isFirstStep: Boolean
        get() = currentStepIndex == 0

    val isLastStep: Boolean
        get() = currentStepIndex >= totalSteps - 1

    val progressPercent: Float
        get() = if (totalSteps > 0) (currentStepIndex + 1).toFloat() / totalSteps else 0f
}

@HiltViewModel
class GuidedRepairViewModel @Inject constructor(
    private val jobCardRepository: JobCardRepository,
    savedStateHandle: SavedStateHandle
) : ViewModel() {

    private val jobCardId: String = savedStateHandle.get<String>("id") ?: ""

    private val _state = MutableStateFlow(GuidedRepairState())
    val state: StateFlow<GuidedRepairState> = _state.asStateFlow()

    init {
        loadGuidedSteps()
    }

    fun loadGuidedSteps() {
        if (jobCardId.isEmpty()) {
            _state.value = _state.value.copy(isLoading = false, error = "Invalid job card ID")
            return
        }

        viewModelScope.launch {
            _state.value = _state.value.copy(isLoading = true, error = null)

            when (val result = jobCardRepository.getGuidedSteps(jobCardId)) {
                is Resource.Success -> {
                    _state.value = _state.value.copy(
                        isLoading = false,
                        session = result.data,
                        currentStepIndex = 0
                    )
                }
                is Resource.Error -> {
                    _state.value = _state.value.copy(
                        isLoading = false,
                        error = result.message ?: "Failed to load guided repair steps"
                    )
                }
                is Resource.Loading -> { }
            }
        }
    }

    fun nextStep() {
        val current = _state.value
        if (!current.isLastStep) {
            // Mark current step as completed
            val completed = current.completedSteps + (current.currentStepIndex + 1)
            _state.value = current.copy(
                currentStepIndex = current.currentStepIndex + 1,
                completedSteps = completed
            )
        }
    }

    fun previousStep() {
        val current = _state.value
        if (!current.isFirstStep) {
            _state.value = current.copy(
                currentStepIndex = current.currentStepIndex - 1
            )
        }
    }

    fun goToStep(index: Int) {
        val current = _state.value
        if (index in 0 until current.totalSteps) {
            _state.value = current.copy(currentStepIndex = index)
        }
    }

    fun markCurrentStepComplete() {
        val current = _state.value
        val stepNum = (current.currentStep?.stepNumber ?: (current.currentStepIndex + 1))
        val completed = current.completedSteps + stepNum
        _state.value = current.copy(completedSteps = completed)
    }

    fun clearError() {
        _state.value = _state.value.copy(error = null)
    }
}
