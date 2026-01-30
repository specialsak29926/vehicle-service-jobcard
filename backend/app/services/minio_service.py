"""
MinIO Service wrapper for conversation service.

Provides a simplified interface for uploading/managing files in MinIO
storage, specifically for conversation audio segments.
"""

import io
from typing import Optional
from datetime import timedelta

import structlog
from minio import Minio
from minio.error import S3Error

from app.config import get_settings

settings = get_settings()
logger = structlog.get_logger()


class MinIOService:
    """MinIO storage service for conversation audio files."""

    def __init__(self):
        self.client = Minio(
            settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE,
        )
        self.bucket = settings.MINIO_BUCKET
        self._ensure_bucket()

    def _ensure_bucket(self):
        """Ensure the bucket exists."""
        try:
            if not self.client.bucket_exists(self.bucket):
                self.client.make_bucket(self.bucket)
        except S3Error as e:
            logger.error("Failed to initialize MinIO bucket", error=str(e))
            # Don't raise - allow service to start even if MinIO is unavailable

    async def upload_audio(
        self,
        audio_bytes: bytes,
        object_path: str,
        content_type: str = "audio/wav",
    ) -> str:
        """
        Upload audio bytes to MinIO.

        Args:
            audio_bytes: Raw audio bytes
            object_path: Full path where to store the file
            content_type: MIME type of the audio

        Returns:
            The object path in MinIO
        """
        try:
            self.client.put_object(
                self.bucket,
                object_path,
                io.BytesIO(audio_bytes),
                length=len(audio_bytes),
                content_type=content_type,
            )
            logger.debug("Uploaded audio to MinIO", path=object_path)
            return object_path
        except S3Error as e:
            logger.error("Failed to upload audio to MinIO", path=object_path, error=str(e))
            raise RuntimeError(f"Failed to upload audio: {e}")

    async def get_presigned_url(
        self,
        object_path: str,
        expires: int = 3600,
    ) -> str:
        """
        Generate a presigned URL for audio file access.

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
            logger.error("Failed to generate presigned URL", path=object_path, error=str(e))
            raise RuntimeError(f"Failed to generate presigned URL: {e}")

    async def upload_image(
        self,
        image_bytes: bytes,
        object_path: str,
        content_type: str = "image/png",
    ) -> str:
        """
        Upload image bytes to MinIO.

        Args:
            image_bytes: Raw image bytes
            object_path: Full path where to store the file
            content_type: MIME type of the image

        Returns:
            The object path in MinIO
        """
        try:
            self.client.put_object(
                self.bucket,
                object_path,
                io.BytesIO(image_bytes),
                length=len(image_bytes),
                content_type=content_type,
            )
            logger.debug("Uploaded image to MinIO", path=object_path)
            return object_path
        except S3Error as e:
            logger.error("Failed to upload image to MinIO", path=object_path, error=str(e))
            raise RuntimeError(f"Failed to upload image: {e}")

    async def store_guided_step_image(
        self,
        job_card_id: str,
        step_number: int,
        image_bytes: bytes,
    ) -> str:
        """
        Store a guided repair step image and return its presigned URL.

        Args:
            job_card_id: Job card UUID
            step_number: Step number (1-based)
            image_bytes: PNG image bytes

        Returns:
            Presigned URL for the stored image (24h expiry)
        """
        object_path = f"guided-steps/{job_card_id}/step_{step_number}.png"
        await self.upload_image(image_bytes, object_path)
        return await self.get_presigned_url(object_path, expires=86400)  # 24h



# Singleton instance
_minio_service: Optional[MinIOService] = None


def get_minio_service() -> MinIOService:
    """Get or create the MinIO service singleton."""
    global _minio_service
    if _minio_service is None:
        _minio_service = MinIOService()
    return _minio_service
