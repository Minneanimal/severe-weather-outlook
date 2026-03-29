import tempfile
from pathlib import Path

from src.config import AppConfig
from src.database import D1Database
from src.downloader import SPCDownloader
from src.storage import R2Storage
from src.utils import setup_logger, utc_timestamp_path


def run() -> int:
    config = AppConfig.from_env()
    logger = setup_logger("main", config.log_level)

    downloader = SPCDownloader(log_level=config.log_level)
    result = downloader.download_day(config.product, config.download_day)

    if config.dry_run:
        logger.info("DRY_RUN=true. Skipping duplicate check, upload, and D1 writes.")
        with tempfile.TemporaryDirectory(prefix="spc_") as temp_dir:
            downloader.extract_zip_payload(result.payload, Path(temp_dir))
        logger.info("Dry run succeeded for day %s", config.download_day)
        return 0

    db = D1Database(
        account_id=config.cloudflare_account_id,
        database_id=config.cloudflare_d1_db_id,
        api_token=config.cloudflare_d1_api_token,
        log_level=config.log_level,
    )
    db.ensure_schema()

    if db.hash_exists(result.md5_hash):
        logger.info("Duplicate hash %s found. Skipping upload.", result.md5_hash)
        return 0

    storage = R2Storage(
        endpoint=config.r2_endpoint,
        access_key_id=config.r2_access_key_id,
        secret_access_key=config.r2_secret_access_key,
        bucket_name=config.r2_bucket_name,
        log_level=config.log_level,
    )

    with tempfile.TemporaryDirectory(prefix="spc_") as temp_dir:
        extracted_files = downloader.extract_zip_payload(result.payload, Path(temp_dir))
        prefix = storage.upload_files(
            files=extracted_files,
            product=config.product,
            forecast_day=config.download_day,
            timestamp_path=utc_timestamp_path(),
            md5_hash=result.md5_hash,
        )

    db.record_download(
        product=config.product,
        forecast_day=config.download_day,
        download_timestamp=result.downloaded_at,
        r2_path=prefix,
        file_hash=result.md5_hash,
    )
    logger.info("Stored day %s under %s", config.download_day, prefix)
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
