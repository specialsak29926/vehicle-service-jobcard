package com.vehicleservice.jobcard.data.remote.dto

import com.google.gson.annotations.SerializedName

data class VehicleResponse(
    val id: String? = null,
    @SerializedName("registration_no")
    val registrationNumber: String? = null,
    val make: String? = null,
    val model: String? = null,
    val year: Int? = null,
    val color: String? = null,
    val vin: String? = null,
    @SerializedName("engine_no")
    val engineNumber: String? = null,
    val variant: String? = null,
    @SerializedName("customer_name")
    val ownerName: String? = null,
    @SerializedName("customer_phone")
    val ownerPhone: String? = null,
    @SerializedName("customer_email")
    val ownerEmail: String? = null,
    @SerializedName("customer_address")
    val ownerAddress: String? = null,
    @SerializedName("created_at")
    val createdAt: String? = null,
    @SerializedName("updated_at")
    val updatedAt: String? = null
)

data class VehicleCreateRequest(
    @SerializedName("registration_no")
    val registrationNumber: String,
    val make: String,
    val model: String,
    val year: Int? = null,
    val color: String? = null,
    val vin: String? = null,
    @SerializedName("engine_no")
    val engineNumber: String? = null,
    val variant: String? = null,
    @SerializedName("customer_name")
    val customerName: String,
    @SerializedName("customer_phone")
    val customerPhone: String,
    @SerializedName("customer_email")
    val customerEmail: String? = null,
    @SerializedName("customer_address")
    val customerAddress: String? = null
)

data class VehicleSearchResponse(
    val items: List<VehicleResponse>,
    val total: Int,
    val page: Int,
    @SerializedName("page_size")
    val pageSize: Int,
    val pages: Int
)
