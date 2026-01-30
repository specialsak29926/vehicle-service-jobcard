package com.vehicleservice.jobcard.data.mapper

import com.vehicleservice.jobcard.data.remote.dto.VehicleCreateRequest
import com.vehicleservice.jobcard.data.remote.dto.VehicleResponse
import com.vehicleservice.jobcard.domain.model.Vehicle

fun VehicleResponse.toDomain(): Vehicle {
    return Vehicle(
        id = id,
        registrationNumber = registrationNumber ?: "",
        make = make,
        model = model,
        variant = variant,
        year = year,
        color = color,
        vin = vin,
        engineNumber = engineNumber,
        customerName = ownerName,
        customerPhone = ownerPhone,
        customerEmail = ownerEmail,
        customerAddress = ownerAddress
    )
}

fun Vehicle.toRequest(): VehicleCreateRequest {
    return VehicleCreateRequest(
        registrationNumber = registrationNumber ?: "",
        make = make ?: "",
        model = model ?: "",
        variant = variant,
        year = year,
        color = color,
        vin = vin,
        engineNumber = engineNumber,
        customerName = customerName ?: "",
        customerPhone = customerPhone ?: "",
        customerEmail = customerEmail,
        customerAddress = customerAddress
    )
}
