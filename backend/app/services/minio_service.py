"""
MinIO Service wrapper for conversation service.

Provides a simplified interface for uploading/managing files in MinIO
storage, specifically for conversation audio segments.
"""

import io
import uuid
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

    async def download_audio(self, object_path: str) -> bytes:
        """
        Download audio bytes from MinIO.

        Args:
            object_path: Path to the object in MinIO

        Returns:
            Raw audio bytes
        """
        try:
            response = self.client.get_object(self.bucket, object_path)
            audio_data = response.read()
            response.close()
            response.release_conn()
            return audio_data
        except S3Error as e:
            logger.error("Failed to download audio from MinIO", path=object_path, error=str(e))
            raise RuntimeError(f"Failed to download audio: {e}")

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

    async def delete_audio(self, object_path: str) -> bool:
        """Delete an audio file from MinIO."""
        try:
            self.client.remove_object(self.bucket, object_path)
            logger.debug("Deleted audio from MinIO", path=object_path)
            return True
        except S3Error as e:
            logger.error("Failed to delete audio from MinIO", path=object_path, error=str(e))
            return False


# Singleton instance
_minio_service: Optional[MinIOService] = None


def get_minio_service() -> MinIOService:
    """Get or create the MinIO service singleton."""
    global _minio_service
    if _minio_service is None:
        _minio_service = MinIOService()
    return _minio_service
