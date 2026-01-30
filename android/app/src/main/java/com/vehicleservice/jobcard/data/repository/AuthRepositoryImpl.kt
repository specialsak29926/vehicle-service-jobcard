package com.vehicleservice.jobcard.data.repository

import com.vehicleservice.jobcard.core.Resource
import com.vehicleservice.jobcard.data.local.SessionManager
import com.vehicleservice.jobcard.data.mapper.toDomain
import com.vehicleservice.jobcard.data.remote.api.AuthApi
import com.vehicleservice.jobcard.data.remote.dto.request.SendOtpRequest
import com.vehicleservice.jobcard.data.remote.dto.request.VerifyOtpRequest
import com.vehicleservice.jobcard.domain.model.User
import com.vehicleservice.jobcard.domain.repository.AuthRepository
import kotlinx.coroutines.flow.Flow
import javax.inject.Inject

class AuthRepositoryImpl @Inject constructor(
    private val api: AuthApi,
    private val sessionManager: SessionManager
) : AuthRepository {

    override suspend fun sendOtp(phone: String): Resource<String> {
        return try {
            val response = api.sendOtp(SendOtpRequest(phone))
            if (response.isSuccessful) {
                val body = response.body()
                // Return OTP if in dev mode (for testing)
                Resource.Success(body?.otp ?: body?.message ?: "OTP sent")
            } else {
                Resource.Error(response.message(), response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Failed to send OTP")
        }
    }

    override suspend fun verifyOtp(phone: String, otp: String): Resource<User> {
        return try {
            val response = api.verifyOtp(VerifyOtpRequest(phone, otp))
            if (response.isSuccessful) {
                val body = response.body()!!
                sessionManager.saveSession(
                    token = body.sessionToken,
                    userId = body.user.id,
                    phone = body.user.phone
                )
                Resource.Success(body.user.toDomain())
            } else {
                Resource.Error(response.message(), response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Failed to verify OTP")
        }
    }

    override suspend fun getCurrentUser(): Resource<User> {
        return try {
            val response = api.getCurrentUser()
            if (response.isSuccessful) {
                Resource.Success(response.body()!!.toDomain())
            } else {
                Resource.Error(response.message(), response.code())
            }
        } catch (e: Exception) {
            Resource.Error(e.message ?: "Failed to get user")
        }
    }

    override suspend fun logout(): Resource<Unit> {
        return try {
            api.logout()
            sessionManager.clearSession()
            Resource.Success(Unit)
        } catch (e: Exception) {
            sessionManager.clearSession()
            Resource.Success(Unit)
        }
    }

    override fun isLoggedIn(): Flow<Boolean> = sessionManager.isLoggedIn

    override suspend fun getSessionToken(): String? = sessionManager.getSessionToken()
}
