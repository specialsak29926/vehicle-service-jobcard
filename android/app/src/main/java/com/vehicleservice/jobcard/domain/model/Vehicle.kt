package com.vehicleservice.jobcard.domain.model

data class Vehicle(
    val id: String?,
    val registrationNumber: String?,
    val make: String?,
    val model: String?,
    val variant: String?,
    val year: Int?,
    val color: String?,
    val vin: String?,
    val engineNumber: String?,
    val customerName: String?,
    val customerPhone: String?,
    val customerEmail: String?,
    val customerAddress: String?
)
