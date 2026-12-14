"""S3 storage provider implementation."""

import os
from pathlib import Path
from urllib.parse import urljoin

import boto3
from botocore.exceptions import ClientError, NoCredentialsError

from reporting.storage.base import StorageError, StorageProvider


class S3StorageProvider(StorageProvider):
    """S3-compatible storage provider."""

    def __init__(
        self,
        bucket: str,
        prefix: str = "reports",
        region: str | None = None,
        endpoint_url: str | None = None,
        access_key: str | None = None,
        secret_key: str | None = None,
    ):
        self.bucket = bucket
        self.prefix = prefix.rstrip("/")
        self.region = region
        self.endpoint_url = endpoint_url

        # Create S3 client
        session = boto3.session.Session()
        self.client = session.client(
            "s3",
            region_name=region,
            endpoint_url=endpoint_url,
            aws_access_key_id=access_key or os.environ.get("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=secret_key or os.environ.get("AWS_SECRET_ACCESS_KEY"),
        )

    def upload(self, local_path: Path, object_key: str) -> str:
        """Upload a file to S3."""
        if not local_path.exists():
            raise StorageError(f"Local file not found: {local_path}")

        try:
            self.client.upload_file(
                str(local_path),
                self.bucket,
                object_key,
                ExtraArgs={"ContentType": "application/pdf"},
            )
        except NoCredentialsError:
            raise StorageError("S3 credentials not configured") from None
        except ClientError as e:
            raise StorageError(f"S3 upload failed: {e}") from e

        # Return the object URL
        if self.endpoint_url:
            return urljoin(self.endpoint_url.rstrip("/") + "/", f"{self.bucket}/{object_key}")
        return f"s3://{self.bucket}/{object_key}"

    def download(self, object_key: str, local_path: Path) -> bool:
        """Download a file from S3."""
        try:
            self.client.download_file(self.bucket, object_key, str(local_path))
            return True
        except ClientError as e:
            if e.response["Error"]["Code"] == "404":
                return False
            raise StorageError(f"S3 download failed: {e}") from e

    def exists(self, object_key: str) -> bool:
        """Check if an object exists in S3."""
        try:
            self.client.head_object(Bucket=self.bucket, Key=object_key)
            return True
        except ClientError as e:
            if e.response["Error"]["Code"] == "404":
                return False
            raise StorageError(f"S3 head_object failed: {e}") from e

    def delete(self, object_key: str) -> bool:
        """Delete an object from S3."""
        try:
            self.client.delete_object(Bucket=self.bucket, Key=object_key)
            return True
        except ClientError as e:
            raise StorageError(f"S3 delete failed: {e}") from e

    def generate_object_key(
        self, program_id: str, period_start: str, period_end: str, filename: str
    ) -> str:
        """Generate a deterministic object key."""
        # Format: reports/program_id/YYYY/MM/filename
        # Extract year/month from period_start
        year = period_start[:4]
        month = period_start[5:7]

        return f"{self.prefix}/{program_id}/{year}/{month}/{filename}"

    def verify_upload(self, object_key: str, expected_size: int | None = None) -> bool:
        """Verify that an upload was successful."""
        try:
            response = self.client.head_object(Bucket=self.bucket, Key=object_key)
            if expected_size is not None:
                return response["ContentLength"] == expected_size
            return response["ContentLength"] > 0
        except ClientError as e:
            if e.response["Error"]["Code"] == "404":
                return False
            raise StorageError(f"S3 verification failed: {e}") from e
