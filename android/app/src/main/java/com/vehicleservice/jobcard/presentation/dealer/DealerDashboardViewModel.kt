package com.vehicleservice.jobcard.presentation.dealer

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

enum class DealerTab {
    NEW,         // Customer-submitted jobs (need AI processing)
    READY,       // AI-processed, ready for technician assignment
    INSPECTION,  // Jobs being inspected by technician
    WORK_QUEUE   // Approved jobs, work in progress
}

data class DealerDashboardState(
    val isLoading: Boolean = false,
    val allJobCards: List<JobCard> = emptyList(),
    val error: String? = null,
    val isProcessingAI: Boolean = false,
    val aiProcessingJobId: String? = null,
    val selectedTab: DealerTab = DealerTab.NEW
) {
    // Filter jobs based on status for each tab
    val newJobs: List<JobCard>
        get() = allJobCards.filter { it.status == JobCardStatus.UPLOADING }

    val readyJobs: List<JobCard>
        get() = allJobCards.filter { it.status == JobCardStatus.PROCESSING }

    val inspectionJobs: List<JobCard>
        get() = allJobCards.filter { it.status == JobCardStatus.REVIEW }

    val workQueueJobs: List<JobCard>
        get() = allJobCards.filter { it.status == JobCardStatus.APPROVED }

    fun getJobCountForTab(tab: DealerTab): Int = when (tab) {
        DealerTab.NEW -> newJobs.size
        DealerTab.READY -> readyJobs.size
        DealerTab.INSPECTION -> inspectionJobs.size
        DealerTab.WORK_QUEUE -> workQueueJobs.size
    }
}

@HiltViewModel
class DealerDashboardViewModel @Inject constructor(
    private val jobCardRepository: JobCardRepository
) : ViewModel() {

    private val _state = MutableStateFlow(DealerDashboardState())
    val state: StateFlow<DealerDashboardState> = _state.asStateFlow()

    init {
        loadJobCards()
    }

    fun loadJobCards() {
        viewModelScope.launch {
            _state.value = _state.value.copy(isLoading = true, error = null)

            when (val result = jobCardRepository.getJobCards()) {
                is Resource.Success -> {
                    _state.value = _state.value.copy(
                        isLoading = false,
                        allJobCards = result.data ?: emptyList(),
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
    }

    fun selectTab(tab: DealerTab) {
        _state.value = _state.value.copy(selectedTab = tab)
    }

    fun processWithAI(jobCardId: String) {
        viewModelScope.launch {
            _state.value = _state.value.copy(
                isProcessingAI = true,
                aiProcessingJobId = jobCardId
            )

            when (val result = jobCardRepository.processWithAI(jobCardId)) {
                is Resource.Success -> {
                    _state.value = _state.value.copy(
                        isProcessingAI = false,
                        aiProcessingJobId = null
                    )
                    // Refresh the list to show updated status
                    loadJobCards()
                }
                is Resource.Error -> {
                    _state.value = _state.value.copy(
                        isProcessingAI = false,
                        aiProcessingJobId = null,
                        error = result.message ?: "Failed to process with AI"
                    )
                }
                is Resource.Loading -> {
                    // Already handled above
                }
            }
        }
    }

    fun assignTechnician(jobCardId: String, technicianId: String) {
        viewModelScope.launch {
            _state.value = _state.value.copy(isLoading = true)

            when (val result = jobCardRepository.assignTechnician(jobCardId, technicianId)) {
                is Resource.Success -> {
                    loadJobCards()
                }
                is Resource.Error -> {
                    _state.value = _state.value.copy(
                        isLoading = false,
                        error = result.message ?: "Failed to assign technician"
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
