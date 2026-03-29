import boto3
from pathlib import Path
from src.utils import setup_logger


class R2Storage:
    def __init__(
        self,
        *,
        endpoint: str,
        access_key_id: str,
        secret_access_key: str,
        bucket_name: str,
        log_level: str = "INFO",
    ) -> None:
        self.bucket_name = bucket_name
        self.logger = setup_logger(self.__class__.__name__, level=log_level)
        self.client = boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id=access_key_id,
            aws_secret_access_key=secret_access_key,
            region_name="auto",
        )

    def upload_files(
        self,
        *,
        files: list[Path],
        product: str,
        forecast_day: int,
        timestamp_path: str,
        md5_hash: str,
    ) -> str:
        prefix = f"spc-data/{product}/day{forecast_day}/{timestamp_path}"
        for file_path in files:
            key = f"{prefix}/{file_path.name}"
            self.client.upload_file(str(file_path), self.bucket_name, key)
            self.logger.info("Uploaded %s", key)

        manifest_key = f"{prefix}/manifest.json"
        manifest_bytes = (
            "{"
            f'"product":"{product}",'
            f'"forecast_day":{forecast_day},'
            f'"md5_hash":"{md5_hash}",'
            f'"file_count":{len(files)}'
            "}"
        ).encode("utf-8")
        self.client.put_object(
            Bucket=self.bucket_name, Key=manifest_key, Body=manifest_bytes
        )
        self.logger.info("Uploaded %s", manifest_key)

        return prefix

    def delete_prefix(self, prefix: str) -> int:
        paginator = self.client.get_paginator("list_objects_v2")
        to_delete: list[dict[str, str]] = []

        for page in paginator.paginate(Bucket=self.bucket_name, Prefix=prefix):
            for entry in page.get("Contents", []):
                to_delete.append({"Key": entry["Key"]})

        deleted = 0
        batch_size = 1000
        for index in range(0, len(to_delete), batch_size):
            chunk = to_delete[index : index + batch_size]
            self.client.delete_objects(
                Bucket=self.bucket_name,
                Delete={"Objects": chunk, "Quiet": True},
            )
            deleted += len(chunk)

        if deleted:
            self.logger.info("Deleted %s objects under prefix %s", deleted, prefix)
        return deleted
