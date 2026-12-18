from abc import ABC, abstractmethod
from pathlib import Path
import time
from typing import Optional

import boto3

from app.config import get_settings
from app.core.activity import activity_tracker


class StorageAdapter(ABC):
    @abstractmethod
    def put_bytes(self, key: str, data: bytes, content_type: str, user_id: str) -> str:
        pass

    @abstractmethod
    def delete(self, key: str, user_id: str) -> None:
        pass

    @abstractmethod
    def get_presigned_url(self, key: str, user_id: str, expires_in: int = 300) -> Optional[str]:
        pass


class LocalFileStorage(StorageAdapter):
    def __init__(self, base_dir: str):
        self._base = Path(base_dir)
        self._base.mkdir(parents=True, exist_ok=True)

    def put_bytes(self, key: str, data: bytes, content_type: str, user_id: str) -> str:
        t0 = time.perf_counter()
        target = self._base / key
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        activity_tracker.record(
            user_id=user_id,
            service="Storage",
            operation="PutObject",
            mode="local",
            region="local",
            object_key=key,
            latency_ms=(time.perf_counter() - t0) * 1000,
        )
        return key

    def delete(self, key: str, user_id: str) -> None:
        target = self._base / key
        if target.exists():
            target.unlink()
        activity_tracker.record(
            user_id=user_id,
            service="Storage",
            operation="DeleteObject",
            mode="local",
            region="local",
            object_key=key,
        )

    def get_presigned_url(self, key: str, user_id: str, expires_in: int = 300) -> Optional[str]:
        return None


class S3Storage(StorageAdapter):
    def __init__(self, bucket: str, region: str):
        self._bucket = bucket
        self._region = region
        self._s3 = boto3.client("s3", region_name=region)

    def put_bytes(self, key: str, data: bytes, content_type: str, user_id: str) -> str:
        t0 = time.perf_counter()
        self._s3.put_object(
            Bucket=self._bucket,
            Key=key,
            Body=data,
            ContentType=content_type,
            ServerSideEncryption="AES256",
        )
        activity_tracker.record(
            user_id=user_id,
            service="S3",
            operation="PutObject",
            mode="aws",
            region=self._region,
            object_key=f"s3://{self._bucket}/{key}",
            latency_ms=(time.perf_counter() - t0) * 1000,
        )
        return key

    def delete(self, key: str, user_id: str) -> None:
        t0 = time.perf_counter()
        self._s3.delete_object(Bucket=self._bucket, Key=key)
        activity_tracker.record(
            user_id=user_id,
            service="S3",
            operation="DeleteObject",
            mode="aws",
            region=self._region,
            object_key=f"s3://{self._bucket}/{key}",
            latency_ms=(time.perf_counter() - t0) * 1000,
        )

    def get_presigned_url(self, key: str, user_id: str, expires_in: int = 300) -> Optional[str]:
        url = self._s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": self._bucket, "Key": key},
            ExpiresIn=expires_in,
        )
        activity_tracker.record(
            user_id=user_id,
            service="S3",
            operation="GeneratePresignedUrl",
            mode="aws",
            region=self._region,
            object_key=f"s3://{self._bucket}/{key}",
        )
        return url


_storage_instance: Optional[StorageAdapter] = None


def get_storage() -> StorageAdapter:
    global _storage_instance
    if _storage_instance is None:
        settings = get_settings()
        if settings.storage_mode == "aws" and settings.s3_bucket_name:
            _storage_instance = S3Storage(settings.s3_bucket_name, settings.aws_region)
        else:
            _storage_instance = LocalFileStorage(settings.local_storage_dir)
    return _storage_instance
