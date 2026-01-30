package com.vehicleservice.jobcard.data.remote.api

import com.vehicleservice.jobcard.data.remote.dto.VehicleCreateRequest
import com.vehicleservice.jobcard.data.remote.dto.VehicleResponse
import com.vehicleservice.jobcard.data.remote.dto.VehicleSearchResponse
import retrofit2.Response
import retrofit2.http.*

interface VehicleApi {

    @GET("vehicles")
    suspend fun searchVehicles(
        @Query("search") search: String? = null,
        @Query("page") page: Int = 1,
        @Query("page_size") pageSize: Int = 20
    ): Response<VehicleSearchResponse>

    @GET("vehicles/{id}")
    suspend fun getVehicle(@Path("id") id: String): Response<VehicleResponse>

    @POST("vehicles")
    suspend fun createVehicle(@Body request: VehicleCreateRequest): Response<VehicleResponse>

    @PUT("vehicles/{id}")
    suspend fun updateVehicle(
        @Path("id") id: String,
        @Body request: VehicleCreateRequest
    ): Response<VehicleResponse>

    @GET("vehicles/{id}/history")
    suspend fun getVehicleHistory(@Path("id") id: String): Response<List<VehicleResponse>>
}
