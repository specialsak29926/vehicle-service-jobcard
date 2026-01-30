package com.vehicleservice.jobcard.data.local

import android.content.Context
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import dagger.hilt.android.qualifiers.ApplicationContext
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.map
import javax.inject.Inject
import javax.inject.Singleton

private val Context.dataStore: DataStore<Preferences> by preferencesDataStore(name = "session")

@Singleton
class SessionManager @Inject constructor(
    @ApplicationContext private val context: Context
) {
    companion object {
        private val SESSION_TOKEN = stringPreferencesKey("session_token")
        private val USER_ID = stringPreferencesKey("user_id")
        private val USER_PHONE = stringPreferencesKey("user_phone")
    }

    val isLoggedIn: Flow<Boolean> = context.dataStore.data.map { prefs ->
        prefs[SESSION_TOKEN] != null
    }

    suspend fun saveSession(token: String, userId: String, phone: String) {
        context.dataStore.edit { prefs ->
            prefs[SESSION_TOKEN] = token
            prefs[USER_ID] = userId
            prefs[USER_PHONE] = phone
        }
    }

    suspend fun getSessionToken(): String? {
        return context.dataStore.data.first()[SESSION_TOKEN]
    }

    suspend fun clearSession() {
        context.dataStore.edit { it.clear() }
    }
}
