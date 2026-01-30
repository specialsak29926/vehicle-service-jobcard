"""
Media Service - Handles image and video file storage in MinIO.

Supports:
- Image uploads (JPEG, PNG, WebP, HEIC)
- Video uploads (MP4, QuickTime, WebM)
- Thumbnail generation for videos
- Presigned URL generation for secure access
"""

from minio import Minio
from minio.error import S3Error
from datetime import timedelta
import uuid
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from enum import Enum
import io
import structlog

from app.config import get_settings

settings = get_settings()
logger = structlog.get_logger()


class MediaType(str, Enum):
    """Supported media types."""
    IMAGE = "image"
    VIDEO = "video"


@dataclass
class MediaUploadResult:
    """Result of a media upload operation."""
    path: str
    media_type: MediaType
    original_filename: str
    content_type: str
    size_bytes: int
    order: int = 0


class MediaService:
    """Service for uploading and managing media files (images/videos) in MinIO."""

    # Allowed content types
    ALLOWED_IMAGE_TYPES = [
        "image/jpeg",
        "image/png",
        "image/webp",
        "image/heic",
        "image/heif",
    ]

    ALLOWED_VIDEO_TYPES = [
        "video/mp4",
        "video/quicktime",
        "video/webm",
        "video/3gpp",
        "video/x-msvideo",
    ]

    # Size limits
    MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10MB
    MAX_VIDEO_SIZE = 50 * 1024 * 1024  # 50MB
    MAX_IMAGES_PER_JOB_CARD = 5
    MAX_VIDEO_DURATION_SECONDS = 30

    def __init__(self):
        self.client = Minio(
            settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE,
        )
        self.bucket = getattr(settings, 'MINIO_MEDIA_BUCKET', settings.MINIO_BUCKET)
        self._bucket_ensured = False

    def _ensure_bucket(self):
        """Ensure the media bucket exists (lazy initialization)."""
        if self._bucket_ensured:
            return
        try:
            if not self.client.bucket_exists(self.bucket):
                self.client.make_bucket(self.bucket)
                logger.info("Created media bucket", bucket=self.bucket)
            self._bucket_ensured = True
        except S3Error as e:
            logger.error("Failed to initialize MinIO bucket", error=str(e))
            # Don't raise - allow service to continue, will fail on actual upload
            logger.warning("Media service will fail on upload if bucket issue persists")

    def _get_extension(self, filename: str, content_type: str) -> str:
        """Get file extension from filename or content type."""
        if "." in filename:
            return filename.rsplit(".", 1)[-1].lower()

        # Fallback based on content type
        ext_map = {
            "image/jpeg": "jpg",
            "image/png": "png",
            "image/webp": "webp",
            "image/heic": "heic",
            "image/heif": "heif",
            "video/mp4": "mp4",
            "video/quicktime": "mov",
            "video/webm": "webm",
            "video/3gpp": "3gp",
        }
        return ext_map.get(content_type, "bin")

    def _determine_media_type(self, content_type: str) -> MediaType:
        """Determine if content is image or video."""
        if content_type in self.ALLOWED_IMAGE_TYPES:
            return MediaType.IMAGE
        elif content_type in self.ALLOWED_VIDEO_TYPES:
            return MediaType.VIDEO
        else:
            raise ValueError(f"Unsupported content type: {content_type}")

    def validate_content_type(self, content_type: str) -> bool:
        """Check if content type is allowed."""
        return content_type in self.ALLOWED_IMAGE_TYPES or content_type in self.ALLOWED_VIDEO_TYPES

    def validate_file_size(self, size_bytes: int, content_type: str) -> bool:
        """Check if file size is within limits."""
        if content_type in self.ALLOWED_IMAGE_TYPES:
            return size_bytes <= self.MAX_IMAGE_SIZE
        elif content_type in self.ALLOWED_VIDEO_TYPES:
            return size_bytes <= self.MAX_VIDEO_SIZE
        return False

    async def upload_media(
        self,
        file_content: bytes,
        filename: str,
        tenant_id: uuid.UUID,
        content_type: str,
        order: int = 0,
    ) -> MediaUploadResult:
        """
        Upload a media file (image or video) to MinIO.

        Args:
            file_content: The file content as bytes
            filename: Original filename
            tenant_id: Tenant UUID for path isolation
            content_type: MIME type of the file
            order: Order/position of this media in the job card

        Returns:
            MediaUploadResult with upload details

        Raises:
            ValueError: If content type is not allowed or file too large
            RuntimeError: If upload fails
        """
        # Ensure bucket exists (lazy initialization)
        self._ensure_bucket()

        # Validate content type
        if not self.validate_content_type(content_type):
            raise ValueError(
                f"Unsupported content type: {content_type}. "
                f"Allowed: {self.ALLOWED_IMAGE_TYPES + self.ALLOWED_VIDEO_TYPES}"
            )

        # Validate file size
        size_bytes = len(file_content)
        if not self.validate_file_size(size_bytes, content_type):
            media_type = self._determine_media_type(content_type)
            max_size = self.MAX_IMAGE_SIZE if media_type == MediaType.IMAGE else self.MAX_VIDEO_SIZE
            raise ValueError(
                f"File too large: {size_bytes / 1024 / 1024:.2f}MB. "
                f"Maximum: {max_size / 1024 / 1024:.0f}MB"
            )

        # Determine media type and extension
        media_type = self._determine_media_type(content_type)
        ext = self._get_extension(filename, content_type)

        # Generate unique object path
        object_name = f"{tenant_id}/media/{uuid.uuid4()}.{ext}"

        try:
            self.client.put_object(
                self.bucket,
                object_name,
                io.BytesIO(file_content),
                length=size_bytes,
                content_type=content_type,
            )

            logger.info(
                "Uploaded media file",
                path=object_name,
                type=media_type.value,
                size=size_bytes,
                content_type=content_type,
            )

            return MediaUploadResult(
                path=object_name,
                media_type=media_type,
                original_filename=filename,
                content_type=content_type,
                size_bytes=size_bytes,
                order=order,
            )

        except S3Error as e:
            logger.error("Failed to upload media file", error=str(e), filename=filename)
            raise RuntimeError(f"Failed to upload media file: {e}")

    async def upload_multiple(
        self,
        files: List[Dict[str, Any]],
        tenant_id: uuid.UUID,
    ) -> List[MediaUploadResult]:
        """
        Upload multiple media files.

        Args:
            files: List of dicts with keys: content, filename, content_type
            tenant_id: Tenant UUID

        Returns:
            List of MediaUploadResult objects

        Raises:
            ValueError: If too many files or validation fails
        """
        # Count images
        image_count = sum(
            1 for f in files
            if f.get("content_type", "") in self.ALLOWED_IMAGE_TYPES
        )
        if image_count > self.MAX_IMAGES_PER_JOB_CARD:
            raise ValueError(
                f"Too many images: {image_count}. Maximum: {self.MAX_IMAGES_PER_JOB_CARD}"
            )

        results = []
        for i, file_data in enumerate(files):
            result = await self.upload_media(
                file_content=file_data["content"],
                filename=file_data["filename"],
                tenant_id=tenant_id,
                content_type=file_data["content_type"],
                order=i,
            )
            results.append(result)

        return results

    async def get_presigned_url(
        self,
        object_path: str,
        expires: int = 3600,
    ) -> str:
        """
        Generate a presigned URL for media file access.

        Args:
            object_path: Path to the object in MinIO
            expires: URL expiry time in seconds (default 1 hour)

        Returns:
            Presigned URL for direct access
        """
        try:
            url = self.client.presigned_get_object(
                self.bucket,
                object_path,
                expires=timedelta(seconds=expires),
            )
            return url
        except S3Error as e:
            logger.error("Failed to generate presigned URL", error=str(e), path=object_path)
            raise RuntimeError(f"Failed to generate presigned URL: {e}")

    async def get_presigned_urls(
        self,
        object_paths: List[str],
        expires: int = 3600,
    ) -> List[Dict[str, str]]:
        """
        Generate presigned URLs for multiple media files.

        Args:
            object_paths: List of object paths
            expires: URL expiry time in seconds

        Returns:
            List of dicts with path and url
        """
        results = []
        for path in object_paths:
            try:
                url = await self.get_presigned_url(path, expires)
                results.append({"path": path, "url": url})
            except RuntimeError:
                results.append({"path": path, "url": None, "error": "Failed to generate URL"})
        return results

    async def delete(self, object_path: str) -> bool:
        """Delete a media file from MinIO."""
        try:
            self.client.remove_object(self.bucket, object_path)
            logger.info("Deleted media file", path=object_path)
            return True
        except S3Error as e:
            logger.error("Failed to delete media file", error=str(e), path=object_path)
            raise RuntimeError(f"Failed to delete media file: {e}")

    async def delete_multiple(self, object_paths: List[str]) -> int:
        """Delete multiple media files. Returns count of successfully deleted files."""
        deleted = 0
        for path in object_paths:
            try:
                await self.delete(path)
                deleted += 1
            except RuntimeError:
                pass  # Log already handled in delete()
        return deleted

    async def get_file_info(self, object_path: str) -> Optional[Dict[str, Any]]:
        """Get file metadata."""
        try:
            stat = self.client.stat_object(self.bucket, object_path)
            return {
                "path": object_path,
                "size": stat.size,
                "content_type": stat.content_type,
                "last_modified": stat.last_modified,
            }
        except S3Error:
            return None

    async def get_media_bytes(self, object_path: str) -> bytes:
        """
        Download media file content from MinIO.

        Args:
            object_path: Path to the object in MinIO

        Returns:
            File content as bytes
        """
        try:
            response = self.client.get_object(self.bucket, object_path)
            content = response.read()
            response.close()
            response.release_conn()
            return content
        except S3Error as e:
            logger.error("Failed to download media file", error=str(e), path=object_path)
            raise RuntimeError(f"Failed to download media file: {e}")

    def to_json_metadata(self, results: List[MediaUploadResult]) -> List[Dict[str, Any]]:
        """
        Convert upload results to JSON-serializable format for storage in job_card.media_file_paths.

        Args:
            results: List of MediaUploadResult objects

        Returns:
            List of dicts suitable for JSONB storage
        """
        return [
            {
                "path": r.path,
                "type": r.media_type.value,
                "original_filename": r.original_filename,
                "content_type": r.content_type,
                "size_bytes": r.size_bytes,
                "order": r.order,
            }
            for r in results
        ]


# Singleton instance
_media_service: Optional[MediaService] = None


def get_media_service() -> MediaService:
    """Get or create the media service singleton."""
    global _media_service
    if _media_service is None:
        _media_service = MediaService()
    return _media_service
