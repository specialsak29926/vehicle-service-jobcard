package com.vehicleservice.jobcard.data.repository

import com.vehicleservice.jobcard.core.Resource
import com.vehicleservice.jobcard.data.mapper.toDomain
import com.vehicleservice.jobcard.data.mapper.toRequest
import com.vehicleservice.jobcard.data.remote.api.VehicleApi
import com.vehicleservice.jobcard.domain.model.Vehicle
import com.vehicleservice.jobcard.domain.repository.VehicleRepository
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class VehicleRepositoryImpl @Inject constructor(
    private val vehicleApi: VehicleApi
) : VehicleRepository {

    override suspend fun searchVehicles(query: String?, page: Int): Resource<List<Vehicle>> {
        return try {
            val response = vehicleApi.searchVehicles(search = query, page = page)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.items.map { it.toDomain() })
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to search vehicles", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun getVehicle(id: String): Resource<Vehicle> {
        return try {
            val response = vehicleApi.getVehicle(id)
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to get vehicle", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun createVehicle(vehicle: Vehicle): Resource<Vehicle> {
        return try {
            val response = vehicleApi.createVehicle(vehicle.toRequest())
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to create vehicle", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }

    override suspend fun updateVehicle(id: String, vehicle: Vehicle): Resource<Vehicle> {
        return try {
            val response = vehicleApi.updateVehicle(id, vehicle.toRequest())
            if (response.isSuccessful) {
                val body = response.body()
                if (body != null) {
                    Resource.Success(body.toDomain())
                } else {
                    Resource.Error("Empty response")
                }
            } else {
                Resource.Error(response.message() ?: "Failed to update vehicle", response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Network error")
        }
    }
}
