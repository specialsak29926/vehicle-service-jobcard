package com.vehicleservice.jobcard.presentation.auth

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.vehicleservice.jobcard.BuildConfig
import com.vehicleservice.jobcard.data.local.SettingsManager
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

data class SettingsState(
    val currentBaseUrl: String = BuildConfig.BASE_URL,
    val customBaseUrl: String = ""
)

@HiltViewModel
class SettingsViewModel @Inject constructor(
    private val settingsManager: SettingsManager
) : ViewModel() {

    private val _state = MutableStateFlow(SettingsState())
    val state: StateFlow<SettingsState> = _state.asStateFlow()

    init {
        loadSettings()
    }

    private fun loadSettings() {
        viewModelScope.launch {
            val currentUrl = settingsManager.getBaseUrl()
            settingsManager.customBaseUrl.collect { customUrl ->
                _state.value = _state.value.copy(
                    currentBaseUrl = currentUrl,
                    customBaseUrl = customUrl ?: ""
                )
            }
        }
    }

    fun updateCustomBaseUrl(url: String) {
        _state.value = _state.value.copy(customBaseUrl = url)
    }

    fun saveSettings() {
        viewModelScope.launch {
            val url = _state.value.customBaseUrl.trim()
            settingsManager.setCustomBaseUrl(url.ifBlank { null })

            // Update current URL display
            val newCurrentUrl = if (url.isBlank()) BuildConfig.BASE_URL else url
            _state.value = _state.value.copy(currentBaseUrl = newCurrentUrl)
        }
    }

    fun resetToDefaults() {
        viewModelScope.launch {
            settingsManager.clearSettings()
            _state.value = SettingsState()
        }
    }
}
