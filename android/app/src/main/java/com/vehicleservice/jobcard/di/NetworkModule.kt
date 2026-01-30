package com.vehicleservice.jobcard.di

import android.util.Log
import com.vehicleservice.jobcard.BuildConfig
import com.vehicleservice.jobcard.core.Constants
import com.vehicleservice.jobcard.data.local.SessionManager
import com.vehicleservice.jobcard.data.local.SettingsManager
import com.vehicleservice.jobcard.data.remote.api.AuthApi
import com.vehicleservice.jobcard.data.remote.api.ConversationApi
import com.vehicleservice.jobcard.data.remote.api.JobCardApi
import com.vehicleservice.jobcard.data.remote.api.VehicleApi
import com.vehicleservice.jobcard.data.remote.interceptor.SessionInterceptor
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.components.SingletonComponent
import kotlinx.coroutines.runBlocking
import okhttp3.OkHttpClient
import okhttp3.logging.HttpLoggingInterceptor
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import java.util.concurrent.TimeUnit
import javax.inject.Singleton

private const val TAG = "NetworkModule"

@Module
@InstallIn(SingletonComponent::class)
object NetworkModule {

    @Provides
    @Singleton
    fun provideOkHttpClient(sessionManager: SessionManager): OkHttpClient {
        val loggingInterceptor = HttpLoggingInterceptor().apply {
            level = if (BuildConfig.DEBUG) {
                HttpLoggingInterceptor.Level.BODY
            } else {
                HttpLoggingInterceptor.Level.NONE
            }
        }

        return OkHttpClient.Builder()
            .addInterceptor(SessionInterceptor(sessionManager))
            .addInterceptor(loggingInterceptor)
            .connectTimeout(Constants.CONNECT_TIMEOUT, TimeUnit.SECONDS)
            .readTimeout(Constants.READ_TIMEOUT, TimeUnit.SECONDS)
            .writeTimeout(Constants.WRITE_TIMEOUT, TimeUnit.SECONDS)
            .build()
    }

    @Provides
    @Singleton
    fun provideRetrofit(okHttpClient: OkHttpClient, settingsManager: SettingsManager): Retrofit {
        // Read base URL from settings (uses custom URL if set, otherwise default)
        val baseUrl = runBlocking { settingsManager.getBaseUrl() }
        Log.d(TAG, "Initializing Retrofit with base URL: $baseUrl")
        return Retrofit.Builder()
            .baseUrl(baseUrl)
            .client(okHttpClient)
            .addConverterFactory(GsonConverterFactory.create())
            .build()
    }

    @Provides
    @Singleton
    fun provideAuthApi(retrofit: Retrofit): AuthApi {
        return retrofit.create(AuthApi::class.java)
    }

    @Provides
    @Singleton
    fun provideVehicleApi(retrofit: Retrofit): VehicleApi {
        return retrofit.create(VehicleApi::class.java)
    }

    @Provides
    @Singleton
    fun provideJobCardApi(retrofit: Retrofit): JobCardApi {
        return retrofit.create(JobCardApi::class.java)
    }

    @Provides
    @Singleton
    fun provideConversationApi(retrofit: Retrofit): ConversationApi {
        return retrofit.create(ConversationApi::class.java)
    }
}
