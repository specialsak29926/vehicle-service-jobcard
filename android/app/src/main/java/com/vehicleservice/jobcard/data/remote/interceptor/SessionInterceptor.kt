package com.vehicleservice.jobcard.data.remote.interceptor

import com.vehicleservice.jobcard.data.local.SessionManager
import kotlinx.coroutines.runBlocking
import okhttp3.Interceptor
import okhttp3.Response
import javax.inject.Inject

class SessionInterceptor @Inject constructor(
    private val sessionManager: SessionManager
) : Interceptor {

    override fun intercept(chain: Interceptor.Chain): Response {
        val originalRequest = chain.request()

        // Skip auth header for auth endpoints
        if (originalRequest.url.encodedPath.contains("auth/send-otp") ||
            originalRequest.url.encodedPath.contains("auth/verify-otp")
        ) {
            return chain.proceed(originalRequest)
        }

        val token = runBlocking { sessionManager.getSessionToken() }

        val newRequest = if (token != null) {
            originalRequest.newBuilder()
                .addHeader("Authorization", "Session $token")
                .build()
        } else {
            originalRequest
        }

        return chain.proceed(newRequest)
    }
}
