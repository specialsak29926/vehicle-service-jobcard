package com.vehicleservice.jobcard.presentation.demo

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.vehicleservice.jobcard.domain.model.JobCard
import com.vehicleservice.jobcard.domain.model.JobCardLevel
import com.vehicleservice.jobcard.domain.repository.JobCardRepository
import com.vehicleservice.jobcard.core.Resource
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.async
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

data class DemoDashboardState(
    val isLoading: Boolean = false,
    val customerJobCards: List<JobCard> = emptyList(),
    val dealerJobCards: List<JobCard> = emptyList(),
    val technicianJobCards: List<JobCard> = emptyList(),
    val error: String? = null
)

@HiltViewModel
class DemoDashboardViewModel @Inject constructor(
    private val jobCardRepository: JobCardRepository
) : ViewModel() {

    private val _state = MutableStateFlow(DemoDashboardState())
    val state: StateFlow<DemoDashboardState> = _state.asStateFlow()

    init {
        loadAllJobCards()
    }

    fun loadAllJobCards() {
        viewModelScope.launch {
            _state.value = _state.value.copy(isLoading = true, error = null)

            // Load all three levels in parallel
            val customerDeferred = async { jobCardRepository.getCustomerLevelJobCards() }
            val dealerDeferred = async { jobCardRepository.getDealerLevelJobCards() }
            val technicianDeferred = async { jobCardRepository.getTechnicianLevelJobCards() }

            val customerResult = customerDeferred.await()
            val dealerResult = dealerDeferred.await()
            val technicianResult = technicianDeferred.await()

            // Collect errors
            val errors = mutableListOf<String>()

            val customerCards = when (customerResult) {
                is Resource.Success -> customerResult.data ?: emptyList()
                is Resource.Error -> {
                    errors.add("Customer: ${customerResult.message}")
                    emptyList()
                }
                is Resource.Loading -> emptyList()
            }

            val dealerCards = when (dealerResult) {
                is Resource.Success -> dealerResult.data ?: emptyList()
                is Resource.Error -> {
                    errors.add("Dealer: ${dealerResult.message}")
                    emptyList()
                }
                is Resource.Loading -> emptyList()
            }

            val technicianCards = when (technicianResult) {
                is Resource.Success -> technicianResult.data ?: emptyList()
                is Resource.Error -> {
                    errors.add("Technician: ${technicianResult.message}")
                    emptyList()
                }
                is Resource.Loading -> emptyList()
            }

            _state.value = _state.value.copy(
                isLoading = false,
                customerJobCards = customerCards,
                dealerJobCards = dealerCards,
                technicianJobCards = technicianCards,
                error = if (errors.isNotEmpty()) errors.joinToString("; ") else null
            )
        }
    }

    fun processWithAI(jobCardId: String) {
        viewModelScope.launch {
            _state.value = _state.value.copy(isLoading = true)
            when (val result = jobCardRepository.processWithAI(jobCardId)) {
                is Resource.Success -> {
                    // Reload all job cards after processing
                    loadAllJobCards()
                }
                is Resource.Error -> {
                    _state.value = _state.value.copy(
                        isLoading = false,
                        error = result.message ?: "Failed to process with AI"
                    )
                }
                is Resource.Loading -> {}
            }
        }
    }

    fun refresh() {
        loadAllJobCards()
    }
}
