package com.vehicleservice.jobcard.data.mapper

import com.vehicleservice.jobcard.data.remote.dto.response.UserResponse
import com.vehicleservice.jobcard.domain.model.User
import com.vehicleservice.jobcard.domain.model.UserRole

fun UserResponse.toDomain(): User {
    return User(
        id = id,
        phone = phone,
        name = name,
        email = email,
        role = try { UserRole.valueOf(role.uppercase()) } catch (e: Exception) { UserRole.CUSTOMER },
        tenantId = tenantId
    )
}
