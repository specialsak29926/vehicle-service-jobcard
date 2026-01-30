package com.vehicleservice.jobcard.presentation.vehicle

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.vehicleservice.jobcard.core.Resource
import com.vehicleservice.jobcard.domain.model.Vehicle
import com.vehicleservice.jobcard.domain.repository.VehicleRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

data class VehicleSearchState(
    val query: String = "",
    val vehicles: List<Vehicle> = emptyList(),
    val isLoading: Boolean = false,
    val error: String? = null
)

data class VehicleFormState(
    val registrationNumber: String = "",
    val make: String = "",
    val model: String = "",
    val variant: String = "",
    val year: String = "",
    val color: String = "",
    val vin: String = "",
    val engineNumber: String = "",
    val customerName: String = "",
    val customerPhone: String = "",
    val customerEmail: String = "",
    val customerAddress: String = "",
    val isLoading: Boolean = false,
    val error: String? = null,
    val savedVehicle: Vehicle? = null
)

@HiltViewModel
class VehicleViewModel @Inject constructor(
    private val vehicleRepository: VehicleRepository
) : ViewModel() {

    private val _searchState = MutableStateFlow(VehicleSearchState())
    val searchState: StateFlow<VehicleSearchState> = _searchState.asStateFlow()

    private val _formState = MutableStateFlow(VehicleFormState())
    val formState: StateFlow<VehicleFormState> = _formState.asStateFlow()

    private val _selectedVehicle = MutableStateFlow<Vehicle?>(null)
    val selectedVehicle: StateFlow<Vehicle?> = _selectedVehicle.asStateFlow()

    fun searchVehicles(query: String) {
        _searchState.value = _searchState.value.copy(query = query)

        if (query.length < 2) {
            _searchState.value = _searchState.value.copy(vehicles = emptyList())
            return
        }

        viewModelScope.launch {
            _searchState.value = _searchState.value.copy(isLoading = true, error = null)

            when (val result = vehicleRepository.searchVehicles(query)) {
                is Resource.Success -> {
                    _searchState.value = _searchState.value.copy(
                        isLoading = false,
                        vehicles = result.data
                    )
                }
                is Resource.Error -> {
                    _searchState.value = _searchState.value.copy(
                        isLoading = false,
                        error = result.message
                    )
                }
                is Resource.Loading -> {}
            }
        }
    }

    fun selectVehicle(vehicle: Vehicle) {
        _selectedVehicle.value = vehicle
    }

    fun clearSelection() {
        _selectedVehicle.value = null
    }

    fun updateFormField(field: String, value: String) {
        _formState.value = when (field) {
            "registrationNumber" -> _formState.value.copy(registrationNumber = value.uppercase())
            "make" -> _formState.value.copy(make = value)
            "model" -> _formState.value.copy(model = value)
            "variant" -> _formState.value.copy(variant = value)
            "year" -> _formState.value.copy(year = value)
            "color" -> _formState.value.copy(color = value)
            "vin" -> _formState.value.copy(vin = value)
            "engineNumber" -> _formState.value.copy(engineNumber = value)
            "customerName" -> _formState.value.copy(customerName = value)
            "customerPhone" -> _formState.value.copy(customerPhone = value)
            "customerEmail" -> _formState.value.copy(customerEmail = value)
            "customerAddress" -> _formState.value.copy(customerAddress = value)
            else -> _formState.value
        }
    }

    fun createVehicle() {
        val state = _formState.value

        if (state.registrationNumber.isBlank()) {
            _formState.value = _formState.value.copy(error = "Registration number is required")
            return
        }

        if (state.make.isBlank()) {
            _formState.value = _formState.value.copy(error = "Make is required")
            return
        }

        if (state.model.isBlank()) {
            _formState.value = _formState.value.copy(error = "Model is required")
            return
        }

        if (state.customerName.isBlank()) {
            _formState.value = _formState.value.copy(error = "Customer name is required")
            return
        }

        if (state.customerPhone.isBlank()) {
            _formState.value = _formState.value.copy(error = "Customer phone is required")
            return
        }

        viewModelScope.launch {
            _formState.value = _formState.value.copy(isLoading = true, error = null)

            val vehicle = Vehicle(
                id = "",
                registrationNumber = state.registrationNumber,
                make = state.make.ifBlank { null },
                model = state.model.ifBlank { null },
                variant = state.variant.ifBlank { null },
                year = state.year.toIntOrNull(),
                color = state.color.ifBlank { null },
                vin = state.vin.ifBlank { null },
                engineNumber = state.engineNumber.ifBlank { null },
                customerName = state.customerName.ifBlank { null },
                customerPhone = state.customerPhone.ifBlank { null },
                customerEmail = state.customerEmail.ifBlank { null },
                customerAddress = state.customerAddress.ifBlank { null }
            )

            when (val result = vehicleRepository.createVehicle(vehicle)) {
                is Resource.Success -> {
                    _formState.value = _formState.value.copy(
                        isLoading = false,
                        savedVehicle = result.data
                    )
                    _selectedVehicle.value = result.data
                }
                is Resource.Error -> {
                    _formState.value = _formState.value.copy(
                        isLoading = false,
                        error = result.message
                    )
                }
                is Resource.Loading -> {}
            }
        }
    }

    fun resetForm() {
        _formState.value = VehicleFormState()
    }

    fun clearError() {
        _formState.value = _formState.value.copy(error = null)
        _searchState.value = _searchState.value.copy(error = null)
    }
}
