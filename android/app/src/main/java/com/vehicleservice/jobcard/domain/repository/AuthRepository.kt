package com.vehicleservice.jobcard.domain.repository

import com.vehicleservice.jobcard.core.Resource
import com.vehicleservice.jobcard.domain.model.User
import kotlinx.coroutines.flow.Flow

interface AuthRepository {
    suspend fun sendOtp(phone: String): Resource<String>
    suspend fun verifyOtp(phone: String, otp: String): Resource<User>
    
    suspend fun getCurrentUser(): Resource<User>
    suspend fun logout(): Resource<Unit>
    fun isLoggedIn(): Flow<Boolean>
    suspend fun getSessionToken(): String?
}
