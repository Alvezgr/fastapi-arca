from abc import ABC, abstractmethod
import os
import aiofiles
from typing import Optional
from fastapi_arca.config import get_settings
from fastapi_arca.exceptions import ArcaException

settings = get_settings()


class StorageBackend(ABC):
    @abstractmethod
    async def read(self, path: str) -> bytes:
        pass

    @abstractmethod
    async def write(self, path: str, content: bytes) -> str:
        """Returns the path or identifier for the stored file."""
        pass


class LocalStorage(StorageBackend):
    async def read(self, path: str) -> bytes:
        if not os.path.exists(path):
            raise FileNotFoundError(f"File not found: {path}")
        async with aiofiles.open(path, "rb") as f:
            return await f.read()

    async def write(self, path: str, content: bytes) -> str:
        # path here is relative to root storage dir usually, or full path?
        # Let's assume path is a filename, and we prepend directory based on type?
        # Or caller handles full path.
        # For S3, path is key. For local, path is filesystem path.
        # We need a unified way. Let's say path is "keys/cuit_timestamp.key"

        # Ensure directory exists
        directory = os.path.dirname(path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)

        async with aiofiles.open(path, "wb") as f:
            await f.write(content)
        return path


class S3Storage(StorageBackend):
    def __init__(self):
        try:
            from aiobotocore.session import get_session

            self.session = get_session()
        except ImportError:
            raise ArcaException(
                "aiobotocore is required for S3 storage. Install with 'poetry add aiobotocore'"
            )

    async def read(self, path: str) -> bytes:
        async with self.session.create_client(
            "s3",
            endpoint_url=settings.S3_ENDPOINT_URL,
            aws_access_key_id=settings.S3_ACCESS_KEY_ID,
            aws_secret_access_key=settings.S3_SECRET_ACCESS_KEY,
            region_name=settings.S3_REGION_NAME,
        ) as client:
            try:
                response = await client.get_object(
                    Bucket=settings.S3_BUCKET_NAME, Key=path
                )
                async with response["Body"] as stream:
                    return await stream.read()
            except Exception as e:
                raise ArcaException(f"S3 Read Error: {str(e)}")

    async def write(self, path: str, content: bytes) -> str:
        async with self.session.create_client(
            "s3",
            endpoint_url=settings.S3_ENDPOINT_URL,
            aws_access_key_id=settings.S3_ACCESS_KEY_ID,
            aws_secret_access_key=settings.S3_SECRET_ACCESS_KEY,
            region_name=settings.S3_REGION_NAME,
        ) as client:
            try:
                await client.put_object(
                    Bucket=settings.S3_BUCKET_NAME, Key=path, Body=content
                )
                return path
            except Exception as e:
                raise ArcaException(f"S3 Write Error: {str(e)}")


def get_storage() -> StorageBackend:
    if settings.STORAGE_BACKEND == "s3":
        return S3Storage()
    return LocalStorage()
