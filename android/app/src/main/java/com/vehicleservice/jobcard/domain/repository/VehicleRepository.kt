package com.vehicleservice.jobcard.domain.repository

import com.vehicleservice.jobcard.core.Resource
import com.vehicleservice.jobcard.domain.model.Vehicle

interface VehicleRepository {
    suspend fun searchVehicles(query: String?, page: Int = 1): Resource<List<Vehicle>>
    suspend fun getVehicle(id: String): Resource<Vehicle>
    suspend fun createVehicle(vehicle: Vehicle): Resource<Vehicle>
    suspend fun updateVehicle(id: String, vehicle: Vehicle): Resource<Vehicle>
}
