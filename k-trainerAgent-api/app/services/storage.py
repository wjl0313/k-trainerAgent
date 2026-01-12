"""
Storage service for file operations
"""
from pathlib import Path
import shutil
import aiofiles
from typing import Optional
from minio import Minio

from app.core.config import settings


class StorageService:
    """Handle file storage operations"""
    
    def __init__(self):
        # Initialize MinIO client if configured
        if settings.MINIO_ENDPOINT:
            self.minio_client = Minio(
                settings.MINIO_ENDPOINT,
                access_key=settings.MINIO_ACCESS_KEY,
                secret_key=settings.MINIO_SECRET_KEY,
                secure=settings.MINIO_USE_SSL
            )
            self._ensure_bucket()
        else:
            self.minio_client = None
    
    def _ensure_bucket(self):
        """Ensure MinIO bucket exists"""
        if self.minio_client and not self.minio_client.bucket_exists(settings.MINIO_BUCKET_NAME):
            self.minio_client.make_bucket(settings.MINIO_BUCKET_NAME)
    
    async def copy_file(self, source: Path, destination: Path):
        """Copy file from source to destination"""
        source = Path(source)
        destination = Path(destination)
        
        # Ensure destination directory exists
        destination.parent.mkdir(parents=True, exist_ok=True)
        
        # Copy file
        shutil.copy2(source, destination)
    
    async def save_file(self, content: bytes, path: Path):
        """Save content to file"""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        async with aiofiles.open(path, 'wb') as f:
            await f.write(content)
    
    async def read_file(self, path: Path) -> bytes:
        """Read file content"""
        async with aiofiles.open(path, 'rb') as f:
            return await f.read()
    
    async def delete_file(self, path: Path):
        """Delete file"""
        path = Path(path)
        if path.exists():
            path.unlink()
    
    async def upload_to_minio(self, local_path: Path, object_name: str):
        """Upload file to MinIO"""
        if self.minio_client:
            self.minio_client.fput_object(
                settings.MINIO_BUCKET_NAME,
                object_name,
                str(local_path)
            )
    
    async def download_from_minio(self, object_name: str, local_path: Path):
        """Download file from MinIO"""
        if self.minio_client:
            self.minio_client.fget_object(
                settings.MINIO_BUCKET_NAME,
                object_name,
                str(local_path)
            )
