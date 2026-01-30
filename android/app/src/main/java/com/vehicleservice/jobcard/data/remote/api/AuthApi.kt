package com.vehicleservice.jobcard.data.remote.api

import com.vehicleservice.jobcard.data.remote.dto.request.SendOtpRequest
import com.vehicleservice.jobcard.data.remote.dto.request.VerifyOtpRequest
import com.vehicleservice.jobcard.data.remote.dto.response.MessageResponse
import com.vehicleservice.jobcard.data.remote.dto.response.SessionResponse
import com.vehicleservice.jobcard.data.remote.dto.response.UserResponse
import retrofit2.Response
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST

interface AuthApi {

    @POST("auth/send-otp")
    suspend fun sendOtp(@Body request: SendOtpRequest): Response<MessageResponse>

    @POST("auth/verify-otp")
    suspend fun verifyOtp(@Body request: VerifyOtpRequest): Response<SessionResponse>

    @GET("auth/me")
    suspend fun getCurrentUser(): Response<UserResponse>

    @POST("auth/logout")
    suspend fun logout(): Response<MessageResponse>
}
