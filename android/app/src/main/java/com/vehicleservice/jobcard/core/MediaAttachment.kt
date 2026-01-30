package com.vehicleservice.jobcard.core

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.Uri
import android.provider.MediaStore
import androidx.camera.core.ImageCapture
import androidx.camera.core.ImageCaptureException
import androidx.core.content.FileProvider
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.withContext
import java.io.File
import java.io.FileOutputStream
import java.util.UUID

/**
 * Represents a media attachment (image or video).
 */
data class MediaAttachment(
    val id: String = UUID.randomUUID().toString(),
    val file: File,
    val type: MediaType,
    val thumbnailUri: Uri? = null,
    val originalFilename: String? = null,
    val mimeType: String = when (type) {
        MediaType.IMAGE -> "image/jpeg"
        MediaType.VIDEO -> "video/mp4"
    }
)

enum class MediaType {
    IMAGE,
    VIDEO
}

/**
 * Manages media attachments for job card creation.
 */
class MediaAttachmentManager(private val context: Context) {

    companion object {
        const val MAX_ATTACHMENTS = 5
        const val MAX_IMAGE_SIZE_BYTES = 10 * 1024 * 1024 // 10MB
        const val MAX_VIDEO_DURATION_SECONDS = 30
        const val THUMBNAIL_SIZE = 200
        const val COMPRESSION_QUALITY = 85
    }

    private val _attachments = MutableStateFlow<List<MediaAttachment>>(emptyList())
    val attachments: StateFlow<List<MediaAttachment>> = _attachments.asStateFlow()

    val canAddMore: Boolean
        get() = _attachments.value.size < MAX_ATTACHMENTS

    val attachmentCount: Int
        get() = _attachments.value.size

    /**
     * Create a temporary file for camera capture.
     */
    fun createTempImageFile(): File {
        val timestamp = System.currentTimeMillis()
        return File(context.cacheDir, "photo_$timestamp.jpg")
    }

    /**
     * Create a temporary file for video capture.
     */
    fun createTempVideoFile(): File {
        val timestamp = System.currentTimeMillis()
        return File(context.cacheDir, "video_$timestamp.mp4")
    }

    /**
     * Get URI for camera capture using FileProvider.
     */
    fun getUriForFile(file: File): Uri {
        return FileProvider.getUriForFile(
            context,
            "${context.packageName}.fileprovider",
            file
        )
    }

    /**
     * Add an image from camera capture.
     */
    suspend fun addFromCamera(file: File): Result<MediaAttachment> = withContext(Dispatchers.IO) {
        try {
            if (!file.exists()) {
                return@withContext Result.failure(Exception("File does not exist"))
            }

            // Compress image if needed
            val compressedFile = compressImageIfNeeded(file)

            // Generate thumbnail
            val thumbnail = generateThumbnail(compressedFile)

            val attachment = MediaAttachment(
                file = compressedFile,
                type = MediaType.IMAGE,
                thumbnailUri = thumbnail?.let { Uri.fromFile(it) },
                originalFilename = file.name
            )

            addAttachment(attachment)
            Result.success(attachment)
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    /**
     * Add images from gallery selection.
     */
    suspend fun addFromGallery(uris: List<Uri>): Result<List<MediaAttachment>> = withContext(Dispatchers.IO) {
        try {
            val remaining = MAX_ATTACHMENTS - _attachments.value.size
            val toProcess = uris.take(remaining)

            val attachments = mutableListOf<MediaAttachment>()
            for (uri in toProcess) {
                val file = copyUriToCache(uri)
                if (file != null) {
                    val compressedFile = compressImageIfNeeded(file)
                    val thumbnail = generateThumbnail(compressedFile)

                    val attachment = MediaAttachment(
                        file = compressedFile,
                        type = MediaType.IMAGE,
                        thumbnailUri = thumbnail?.let { Uri.fromFile(it) },
                        originalFilename = getFilenameFromUri(uri)
                    )
                    addAttachment(attachment)
                    attachments.add(attachment)
                }
            }

            Result.success(attachments)
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    /**
     * Add a video from camera.
     */
    suspend fun addVideo(file: File): Result<MediaAttachment> = withContext(Dispatchers.IO) {
        try {
            if (!file.exists()) {
                return@withContext Result.failure(Exception("Video file does not exist"))
            }

            // Generate video thumbnail
            val thumbnail = generateVideoThumbnail(file)

            val attachment = MediaAttachment(
                file = file,
                type = MediaType.VIDEO,
                thumbnailUri = thumbnail?.let { Uri.fromFile(it) },
                originalFilename = file.name,
                mimeType = "video/mp4"
            )

            addAttachment(attachment)
            Result.success(attachment)
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    /**
     * Remove an attachment by ID.
     */
    fun remove(attachmentId: String) {
        val current = _attachments.value.toMutableList()
        val removed = current.find { it.id == attachmentId }
        if (removed != null) {
            current.remove(removed)
            _attachments.value = current

            // Clean up files
            removed.file.delete()
            removed.thumbnailUri?.path?.let { File(it).delete() }
        }
    }

    /**
     * Clear all attachments.
     */
    fun clear() {
        val current = _attachments.value
        current.forEach { attachment ->
            attachment.file.delete()
            attachment.thumbnailUri?.path?.let { File(it).delete() }
        }
        _attachments.value = emptyList()
    }

    /**
     * Get all attachment files for upload.
     */
    fun getFiles(): List<File> = _attachments.value.map { it.file }

    private fun addAttachment(attachment: MediaAttachment) {
        if (_attachments.value.size < MAX_ATTACHMENTS) {
            _attachments.value = _attachments.value + attachment
        }
    }

    private suspend fun copyUriToCache(uri: Uri): File? = withContext(Dispatchers.IO) {
        try {
            val inputStream = context.contentResolver.openInputStream(uri)
            val file = File(context.cacheDir, "gallery_${System.currentTimeMillis()}.jpg")
            inputStream?.use { input ->
                FileOutputStream(file).use { output ->
                    input.copyTo(output)
                }
            }
            file
        } catch (e: Exception) {
            null
        }
    }

    private fun compressImageIfNeeded(file: File): File {
        val fileSize = file.length()
        if (fileSize <= MAX_IMAGE_SIZE_BYTES) {
            return file
        }

        // Decode and compress
        val options = BitmapFactory.Options().apply {
            inSampleSize = calculateInSampleSize(file)
        }

        val bitmap = BitmapFactory.decodeFile(file.absolutePath, options)
        val compressedFile = File(context.cacheDir, "compressed_${file.name}")

        FileOutputStream(compressedFile).use { out ->
            bitmap.compress(Bitmap.CompressFormat.JPEG, COMPRESSION_QUALITY, out)
        }
        bitmap.recycle()

        // Delete original if different
        if (compressedFile.absolutePath != file.absolutePath) {
            file.delete()
        }

        return compressedFile
    }

    private fun calculateInSampleSize(file: File): Int {
        val options = BitmapFactory.Options().apply {
            inJustDecodeBounds = true
        }
        BitmapFactory.decodeFile(file.absolutePath, options)

        val (width, height) = options.outWidth to options.outHeight
        var inSampleSize = 1

        // Target max dimension of 2048
        val maxDimension = 2048
        while (width / inSampleSize > maxDimension || height / inSampleSize > maxDimension) {
            inSampleSize *= 2
        }

        return inSampleSize
    }

    private fun generateThumbnail(file: File): File? {
        return try {
            val options = BitmapFactory.Options().apply {
                inSampleSize = 4
            }
            val bitmap = BitmapFactory.decodeFile(file.absolutePath, options)

            val thumbnailFile = File(context.cacheDir, "thumb_${file.name}")
            FileOutputStream(thumbnailFile).use { out ->
                bitmap.compress(Bitmap.CompressFormat.JPEG, 80, out)
            }
            bitmap.recycle()
            thumbnailFile
        } catch (e: Exception) {
            null
        }
    }

    private fun generateVideoThumbnail(file: File): File? {
        return try {
            val bitmap = android.media.ThumbnailUtils.createVideoThumbnail(
                file.absolutePath,
                MediaStore.Images.Thumbnails.MINI_KIND
            )

            if (bitmap != null) {
                val thumbnailFile = File(context.cacheDir, "thumb_video_${System.currentTimeMillis()}.jpg")
                FileOutputStream(thumbnailFile).use { out ->
                    bitmap.compress(Bitmap.CompressFormat.JPEG, 80, out)
                }
                bitmap.recycle()
                thumbnailFile
            } else {
                null
            }
        } catch (e: Exception) {
            null
        }
    }

    private fun getFilenameFromUri(uri: Uri): String? {
        return try {
            context.contentResolver.query(uri, null, null, null, null)?.use { cursor ->
                val nameIndex = cursor.getColumnIndex(android.provider.OpenableColumns.DISPLAY_NAME)
                cursor.moveToFirst()
                cursor.getString(nameIndex)
            }
        } catch (e: Exception) {
            null
        }
    }
}
