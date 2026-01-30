package com.vehicleservice.jobcard.di

import com.vehicleservice.jobcard.data.repository.AuthRepositoryImpl
import com.vehicleservice.jobcard.data.repository.ConversationRepositoryImpl
import com.vehicleservice.jobcard.data.repository.JobCardRepositoryImpl
import com.vehicleservice.jobcard.data.repository.VehicleRepositoryImpl
import com.vehicleservice.jobcard.domain.repository.AuthRepository
import com.vehicleservice.jobcard.domain.repository.ConversationRepository
import com.vehicleservice.jobcard.domain.repository.JobCardRepository
import com.vehicleservice.jobcard.domain.repository.VehicleRepository
import dagger.Binds
import dagger.Module
import dagger.hilt.InstallIn
import dagger.hilt.components.SingletonComponent
import javax.inject.Singleton

@Module
@InstallIn(SingletonComponent::class)
abstract class RepositoryModule {

    @Binds
    @Singleton
    abstract fun bindAuthRepository(impl: AuthRepositoryImpl): AuthRepository

    @Binds
    @Singleton
    abstract fun bindVehicleRepository(impl: VehicleRepositoryImpl): VehicleRepository

    @Binds
    @Singleton
    abstract fun bindJobCardRepository(impl: JobCardRepositoryImpl): JobCardRepository

    @Binds
    @Singleton
    abstract fun bindConversationRepository(impl: ConversationRepositoryImpl): ConversationRepository
}
