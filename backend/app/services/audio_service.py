from minio import Minio
from minio.error import S3Error
from datetime import timedelta
import uuid
from typing import Optional
import io

from app.config import get_settings

settings = get_settings()


class AudioService:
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
            raise RuntimeError(f"Failed to initialize MinIO bucket: {e}")

    async def upload(
        self,
        file_content: bytes,
        filename: str,
        tenant_id: uuid.UUID,
        content_type: str = "audio/mpeg",
    ) -> str:
        """
        Upload audio file to MinIO.

        Returns:
            str: The object path in MinIO
        """
        # Generate unique filename
        ext = filename.split(".")[-1] if "." in filename else "m4a"
        object_name = f"{tenant_id}/audio/{uuid.uuid4()}.{ext}"

        try:
            self.client.put_object(
                self.bucket,
                object_name,
                io.BytesIO(file_content),
                length=len(file_content),
                content_type=content_type,
            )
            return object_name
        except S3Error as e:
            raise RuntimeError(f"Failed to upload audio file: {e}")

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
            str: Presigned URL for direct access
        """
        try:
            url = self.client.presigned_get_object(
                self.bucket,
                object_path,
                expires=timedelta(seconds=expires),
            )
            return url
        except S3Error as e:
            raise RuntimeError(f"Failed to generate presigned URL: {e}")

    async def delete(self, object_path: str) -> bool:
        """Delete an audio file from MinIO."""
        try:
            self.client.remove_object(self.bucket, object_path)
            return True
        except S3Error as e:
            raise RuntimeError(f"Failed to delete audio file: {e}")

    async def get_file_info(self, object_path: str) -> Optional[dict]:
        """Get file metadata."""
        try:
            stat = self.client.stat_object(self.bucket, object_path)
            return {
                "size": stat.size,
                "content_type": stat.content_type,
                "last_modified": stat.last_modified,
            }
        except S3Error:
            return None
