package com.vehicleservice.jobcard.data.remote.dto.response

import com.google.gson.annotations.SerializedName

data class MessageResponse(
    @SerializedName("message") val message: String,
    @SerializedName("otp") val otp: String? = null // Dev mode only
)

data class SessionResponse(
    @SerializedName("session_token") val sessionToken: String,
    @SerializedName("expires_at") val expiresAt: String,
    @SerializedName("user") val user: UserResponse
)

data class UserResponse(
    @SerializedName("id") val id: String,
    @SerializedName("phone") val phone: String,
    @SerializedName("name") val name: String?,
    @SerializedName("email") val email: String?,
    @SerializedName("role") val role: String,
    @SerializedName("tenant_id") val tenantId: String
)
