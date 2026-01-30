package com.vehicleservice.jobcard.data.local

import android.content.Context
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import com.vehicleservice.jobcard.BuildConfig
import dagger.hilt.android.qualifiers.ApplicationContext
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.map
import javax.inject.Inject
import javax.inject.Singleton

private val Context.settingsDataStore: DataStore<Preferences> by preferencesDataStore(name = "dev_settings")

@Singleton
class SettingsManager @Inject constructor(
    @ApplicationContext private val context: Context
) {
    companion object {
        private val CUSTOM_BASE_URL = stringPreferencesKey("custom_base_url")
    }

    val customBaseUrl: Flow<String?> = context.settingsDataStore.data.map { prefs ->
        prefs[CUSTOM_BASE_URL]
    }

    suspend fun getBaseUrl(): String {
        val customUrl = context.settingsDataStore.data.first()[CUSTOM_BASE_URL]
        return if (customUrl.isNullOrBlank()) {
            BuildConfig.BASE_URL
        } else {
            // Ensure URL ends with trailing slash (required by Retrofit)
            if (customUrl.endsWith("/")) customUrl else "$customUrl/"
        }
    }

    suspend fun setCustomBaseUrl(url: String?) {
        context.settingsDataStore.edit { prefs ->
            if (url.isNullOrBlank()) {
                prefs.remove(CUSTOM_BASE_URL)
            } else {
                prefs[CUSTOM_BASE_URL] = url
            }
        }
    }

    suspend fun clearSettings() {
        context.settingsDataStore.edit { it.clear() }
    }
}
