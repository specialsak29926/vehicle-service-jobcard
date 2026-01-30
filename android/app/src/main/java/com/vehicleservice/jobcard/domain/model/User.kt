package com.vehicleservice.jobcard.domain.model

data class User(
    val id: String,
    val phone: String,
    val name: String?,
    val email: String?,
    val role: UserRole,
    val tenantId: String
)

enum class UserRole {
    CUSTOMER,    // App user who reports issues via voice
    DEALER,      // Service advisor who processes jobs, assigns technicians
    TECHNICIAN,  // Mechanic who does inspections
    ADMIN        // Full access (backward compatibility)
}
