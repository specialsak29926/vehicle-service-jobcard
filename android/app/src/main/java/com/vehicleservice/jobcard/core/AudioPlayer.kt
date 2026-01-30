package com.vehicleservice.jobcard.core

import android.content.Context
import android.media.AudioAttributes
import android.media.MediaPlayer
import android.util.Base64
import android.util.Log
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.withContext
import java.io.File
import java.io.FileOutputStream

/**
 * Audio player for TTS playback from URLs.
 *
 * Used to play AI-generated prompts during the conversation flow.
 */
class AudioPlayer(private val context: Context) {

    companion object {
        private const val TAG = "AudioPlayer"
    }

    private var mediaPlayer: MediaPlayer? = null

    private val _isPlaying = MutableStateFlow(false)
    val isPlaying: StateFlow<Boolean> = _isPlaying.asStateFlow()

    private val _isPreparing = MutableStateFlow(false)
    val isPreparing: StateFlow<Boolean> = _isPreparing.asStateFlow()

    private val _error = MutableStateFlow<String?>(null)
    val error: StateFlow<String?> = _error.asStateFlow()

    /**
     * Play audio from a URL.
     *
     * @param url The URL to play audio from (presigned S3/MinIO URL)
     * @param onComplete Callback when playback completes
     * @param onError Callback when an error occurs
     */
    suspend fun playFromUrl(
        url: String,
        onComplete: () -> Unit = {},
        onError: (String) -> Unit = {}
    ) {
        if (url.isBlank()) {
            Log.w(TAG, "Empty URL, skipping playback")
            onComplete()
            return
        }

        withContext(Dispatchers.Main) {
            try {
                // Ensure previous player is fully released
                try {
                    mediaPlayer?.let {
                        if (it.isPlaying) it.stop()
                        it.reset()
                        it.release()
                    }
                } catch (e: Exception) {
                    Log.w(TAG, "Error cleaning up previous player: ${e.message}")
                }
                mediaPlayer = null

                _isPreparing.value = true
                _error.value = null
                _isPlaying.value = false

                mediaPlayer = MediaPlayer().apply {
                    setAudioAttributes(
                        AudioAttributes.Builder()
                            .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                            .setUsage(AudioAttributes.USAGE_MEDIA)
                            .build()
                    )

                    setDataSource(url)

                    setOnPreparedListener { mp ->
                        _isPreparing.value = false
                        _isPlaying.value = true
                        mp.start()
                        Log.d(TAG, "Started playback from URL")
                    }

                    setOnCompletionListener {
                        _isPlaying.value = false
                        Log.d(TAG, "Playback completed")
                        onComplete()
                    }

                    setOnErrorListener { _, what, extra ->
                        _isPreparing.value = false
                        _isPlaying.value = false
                        val errorMsg = "Playback error: what=$what, extra=$extra"
                        Log.e(TAG, errorMsg)
                        // Don't block conversation - skip audio gracefully
                        onComplete()
                        true
                    }

                    prepareAsync()
                }

            } catch (e: Exception) {
                _isPreparing.value = false
                _isPlaying.value = false
                val errorMsg = "Failed to play audio: ${e.message}"
                Log.e(TAG, errorMsg, e)
                // Skip audio gracefully
                onComplete()
            }
        }
    }

    /**
     * Play audio from base64 encoded string.
     *
     * @param base64Audio Base64 encoded MP3/WAV audio
     * @param onComplete Callback when playback completes
     * @param onError Callback when an error occurs
     */
    suspend fun playFromBase64(
        base64Audio: String,
        onComplete: () -> Unit = {},
        onError: (String) -> Unit = {}
    ) {
        Log.d(TAG, "playFromBase64 called, base64 length: ${base64Audio.length}")

        // Guard: empty or too-short base64 means no valid audio
        if (base64Audio.length < 100) {
            Log.w(TAG, "Base64 audio too short (${base64Audio.length} chars), skipping playback")
            onComplete()
            return
        }

        withContext(Dispatchers.IO) {
            try {
                // Decode base64 to bytes
                Log.d(TAG, "Decoding base64 audio...")
                val audioBytes = Base64.decode(base64Audio, Base64.DEFAULT)
                Log.d(TAG, "Decoded to ${audioBytes.size} bytes")

                // Guard: empty or too-small audio data
                if (audioBytes.size < 100) {
                    Log.w(TAG, "Audio data too small (${audioBytes.size} bytes), skipping playback")
                    withContext(Dispatchers.Main) { onComplete() }
                    return@withContext
                }

                // Write to temp file
                val tempFile = File(context.cacheDir, "tts_audio_${System.currentTimeMillis()}.mp3")
                FileOutputStream(tempFile).use { fos ->
                    fos.write(audioBytes)
                }

                Log.d(TAG, "Wrote ${audioBytes.size} bytes to temp file: ${tempFile.absolutePath}, exists: ${tempFile.exists()}, size: ${tempFile.length()}")

                // Play from temp file
                withContext(Dispatchers.Main) {
                    Log.d(TAG, "Setting up MediaPlayer on main thread...")
                    // Ensure previous player is fully released
                    try {
                        mediaPlayer?.let {
                            if (it.isPlaying) it.stop()
                            it.reset()
                            it.release()
                        }
                    } catch (e: Exception) {
                        Log.w(TAG, "Error cleaning up previous player: ${e.message}")
                    }
                    mediaPlayer = null

                    _isPreparing.value = true
                    _error.value = null
                    _isPlaying.value = false

                    mediaPlayer = MediaPlayer().apply {
                        Log.d(TAG, "Configuring audio attributes...")
                        setAudioAttributes(
                            AudioAttributes.Builder()
                                .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                                .setUsage(AudioAttributes.USAGE_MEDIA)
                                .build()
                        )

                        Log.d(TAG, "Setting data source: ${tempFile.absolutePath}")
                        setDataSource(tempFile.absolutePath)

                        setOnPreparedListener { mp ->
                            _isPreparing.value = false
                            _isPlaying.value = true
                            Log.d(TAG, "MediaPlayer prepared, starting playback... duration: ${mp.duration}ms")
                            mp.start()
                            Log.d(TAG, "MediaPlayer started, isPlaying: ${mp.isPlaying}")
                        }

                        setOnCompletionListener {
                            _isPlaying.value = false
                            Log.d(TAG, "Playback completed")
                            // Clean up temp file
                            tempFile.delete()
                            onComplete()
                        }

                        setOnErrorListener { _, what, extra ->
                            _isPreparing.value = false
                            _isPlaying.value = false
                            val errorMsg = "Playback error: what=$what, extra=$extra"
                            Log.e(TAG, errorMsg)
                            tempFile.delete()
                            // Don't set error state - just skip audio and continue
                            // The prompt text is still shown on screen
                            onComplete()
                            true
                        }

                        Log.d(TAG, "Calling prepareAsync()...")
                        prepareAsync()
                        Log.d(TAG, "prepareAsync() called, waiting for onPrepared callback...")
                    }
                }

            } catch (e: Exception) {
                withContext(Dispatchers.Main) {
                    _isPreparing.value = false
                    _isPlaying.value = false
                    val errorMsg = "Failed to play base64 audio: ${e.message}"
                    Log.e(TAG, errorMsg, e)
                    // Skip audio gracefully - don't block the conversation
                    onComplete()
                }
            }
        }
    }

    /**
     * Stop playback.
     */
    fun stop() {
        try {
            mediaPlayer?.let {
                if (it.isPlaying) {
                    it.stop()
                }
            }
            _isPlaying.value = false
            Log.d(TAG, "Playback stopped")
        } catch (e: Exception) {
            Log.e(TAG, "Error stopping playback", e)
        }
    }

    /**
     * Pause playback.
     */
    fun pause() {
        try {
            mediaPlayer?.let {
                if (it.isPlaying) {
                    it.pause()
                    _isPlaying.value = false
                }
            }
        } catch (e: Exception) {
            Log.e(TAG, "Error pausing playback", e)
        }
    }

    /**
     * Resume playback.
     */
    fun resume() {
        try {
            mediaPlayer?.let {
                if (!it.isPlaying) {
                    it.start()
                    _isPlaying.value = true
                }
            }
        } catch (e: Exception) {
            Log.e(TAG, "Error resuming playback", e)
        }
    }

    /**
     * Get current playback position in milliseconds.
     */
    fun getCurrentPosition(): Int {
        return try {
            mediaPlayer?.currentPosition ?: 0
        } catch (e: Exception) {
            0
        }
    }

    /**
     * Get total duration in milliseconds.
     */
    fun getDuration(): Int {
        return try {
            mediaPlayer?.duration ?: 0
        } catch (e: Exception) {
            0
        }
    }

    /**
     * Release resources.
     */
    fun release() {
        try {
            mediaPlayer?.let {
                if (it.isPlaying) {
                    it.stop()
                }
                it.release()
            }
            mediaPlayer = null
            _isPlaying.value = false
            _isPreparing.value = false
            Log.d(TAG, "AudioPlayer released")
        } catch (e: Exception) {
            Log.e(TAG, "Error releasing AudioPlayer", e)
        }
    }

    /**
     * Check if currently playing.
     */
    fun isCurrentlyPlaying(): Boolean {
        return try {
            mediaPlayer?.isPlaying ?: false
        } catch (e: Exception) {
            false
        }
    }

    fun clearError() {
        _error.value = null
    }
}
