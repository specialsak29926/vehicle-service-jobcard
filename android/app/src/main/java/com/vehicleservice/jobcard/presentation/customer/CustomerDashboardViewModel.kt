package com.vehicleservice.jobcard.presentation.customer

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

data class CustomerDashboardState(
    val isLoading: Boolean = false,
    val jobCards: List<JobCard> = emptyList(),
    val error: String? = null
)

@HiltViewModel
class CustomerDashboardViewModel @Inject constructor(
    private val jobCardRepository: JobCardRepository
) : ViewModel() {

    private val _state = MutableStateFlow(CustomerDashboardState())
    val state: StateFlow<CustomerDashboardState> = _state.asStateFlow()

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
                        jobCards = result.data ?: emptyList(),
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

    fun refresh() {
        loadJobCards()
    }
}
