package com.vehicleservice.jobcard.presentation.technician

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.vehicleservice.jobcard.core.Resource
import com.vehicleservice.jobcard.domain.model.JobCard
import com.vehicleservice.jobcard.domain.model.JobCardStatus
import com.vehicleservice.jobcard.domain.repository.JobCardRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

enum class TechnicianTab {
    ASSIGNED,   // Jobs to inspect
    COMPLETED   // Finished inspections
}

data class TechnicianDashboardState(
    val isLoading: Boolean = false,
    val allJobCards: List<JobCard> = emptyList(),
    val error: String? = null,
    val selectedTab: TechnicianTab = TechnicianTab.ASSIGNED
) {
    // Filter jobs for technician view
    val assignedJobs: List<JobCard>
        get() = allJobCards.filter {
            it.status == JobCardStatus.REVIEW ||
            it.status == JobCardStatus.PROCESSING
        }

    val completedJobs: List<JobCard>
        get() = allJobCards.filter {
            it.status == JobCardStatus.APPROVED ||
            it.status == JobCardStatus.REJECTED
        }

    fun getJobCountForTab(tab: TechnicianTab): Int = when (tab) {
        TechnicianTab.ASSIGNED -> assignedJobs.size
        TechnicianTab.COMPLETED -> completedJobs.size
    }
}

@HiltViewModel
class TechnicianDashboardViewModel @Inject constructor(
    private val jobCardRepository: JobCardRepository
) : ViewModel() {

    private val _state = MutableStateFlow(TechnicianDashboardState())
    val state: StateFlow<TechnicianDashboardState> = _state.asStateFlow()

    init {
        loadJobCards()
    }

    fun loadJobCards() {
        viewModelScope.launch {
            _state.value = _state.value.copy(isLoading = true, error = null)

            // For technician, fetch jobs from the technician level endpoint
            when (val result = jobCardRepository.getTechnicianLevelJobCards()) {
                is Resource.Success -> {
                    _state.value = _state.value.copy(
                        isLoading = false,
                        allJobCards = result.data ?: emptyList(),
                        error = null
                    )
                }
                is Resource.Error -> {
                    // Fall back to general job cards if level endpoint fails
                    when (val fallback = jobCardRepository.getJobCards()) {
                        is Resource.Success -> {
                            _state.value = _state.value.copy(
                                isLoading = false,
                                allJobCards = fallback.data ?: emptyList(),
                                error = null
                            )
                        }
                        is Resource.Error -> {
                            _state.value = _state.value.copy(
                                isLoading = false,
                                error = result.message ?: "Failed to load job cards"
                            )
                        }
                        is Resource.Loading -> {
                            _state.value = _state.value.copy(isLoading = true)
                        }
                    }
                }
                is Resource.Loading -> {
                    _state.value = _state.value.copy(isLoading = true)
                }
            }
        }
    }

    fun selectTab(tab: TechnicianTab) {
        _state.value = _state.value.copy(selectedTab = tab)
    }

    fun completeInspection(jobCardId: String) {
        viewModelScope.launch {
            _state.value = _state.value.copy(isLoading = true)

            when (val result = jobCardRepository.completeInspection(jobCardId)) {
                is Resource.Success -> {
                    loadJobCards()
                }
                is Resource.Error -> {
                    _state.value = _state.value.copy(
                        isLoading = false,
                        error = result.message ?: "Failed to complete inspection"
                    )
                }
                is Resource.Loading -> {
                    // Already handled
                }
            }
        }
    }

    fun refresh() {
        loadJobCards()
    }

    fun clearError() {
        _state.value = _state.value.copy(error = null)
    }
}
