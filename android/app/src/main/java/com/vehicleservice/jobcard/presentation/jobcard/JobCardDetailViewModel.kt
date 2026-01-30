package com.vehicleservice.jobcard.presentation.jobcard

import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.vehicleservice.jobcard.core.Resource
import com.vehicleservice.jobcard.domain.model.JobCard
import com.vehicleservice.jobcard.domain.repository.JobCardRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

data class JobCardDetailState(
    val jobCard: JobCard? = null,
    val isLoading: Boolean = false,
    val error: String? = null,
    val actionSuccess: Boolean = false,
    val showRejectDialog: Boolean = false,
    val rejectReason: String = ""
)

@HiltViewModel
class JobCardDetailViewModel @Inject constructor(
    private val jobCardRepository: JobCardRepository,
    savedStateHandle: SavedStateHandle
) : ViewModel() {

    private val jobCardId: String = savedStateHandle.get<String>("id") ?: ""

    private val _state = MutableStateFlow(JobCardDetailState())
    val state: StateFlow<JobCardDetailState> = _state.asStateFlow()

    init {
        loadJobCard()
    }

    fun loadJobCard() {
        viewModelScope.launch {
            _state.value = _state.value.copy(isLoading = true, error = null)

            when (val result = jobCardRepository.getJobCard(jobCardId)) {
                is Resource.Success -> {
                    _state.value = _state.value.copy(
                        isLoading = false,
                        jobCard = result.data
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

    fun approveJobCard() {
        viewModelScope.launch {
            _state.value = _state.value.copy(isLoading = true, error = null)

            when (val result = jobCardRepository.approveJobCard(jobCardId)) {
                is Resource.Success -> {
                    _state.value = _state.value.copy(
                        isLoading = false,
                        jobCard = result.data,
                        actionSuccess = true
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

    fun showRejectDialog() {
        _state.value = _state.value.copy(showRejectDialog = true)
    }

    fun hideRejectDialog() {
        _state.value = _state.value.copy(showRejectDialog = false, rejectReason = "")
    }

    fun updateRejectReason(reason: String) {
        _state.value = _state.value.copy(rejectReason = reason)
    }

    fun rejectJobCard() {
        val reason = _state.value.rejectReason.trim()
        if (reason.isBlank()) {
            _state.value = _state.value.copy(error = "Please provide a rejection reason")
            return
        }

        viewModelScope.launch {
            _state.value = _state.value.copy(isLoading = true, error = null, showRejectDialog = false)

            when (val result = jobCardRepository.rejectJobCard(jobCardId, reason)) {
                is Resource.Success -> {
                    _state.value = _state.value.copy(
                        isLoading = false,
                        jobCard = result.data,
                        actionSuccess = true,
                        rejectReason = ""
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

    fun resetActionSuccess() {
        _state.value = _state.value.copy(actionSuccess = false)
    }
}
