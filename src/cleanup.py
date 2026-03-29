import os

from src.config import AppConfig
from src.database import D1Database
from src.storage import R2Storage
from src.utils import setup_logger


def run_cleanup() -> int:
    config = AppConfig.from_env()
    logger = setup_logger("cleanup", config.log_level)

    retention_days = int(os.getenv("RETENTION_DAYS", "30"))

    if config.dry_run:
        logger.info("DRY_RUN=true. Cleanup will only list candidate records.")

    db = D1Database(
        account_id=config.cloudflare_account_id,
        database_id=config.cloudflare_d1_db_id,
        api_token=config.cloudflare_d1_api_token,
        log_level=config.log_level,
    )

    records = db.get_expired_records(retention_days)
    if not records:
        logger.info("No records older than %s days.", retention_days)
        return 0

    logger.info("Found %s expired records", len(records))

    if config.dry_run:
        for record in records:
            logger.info(
                "Would delete prefix: %s (id=%s)", record["r2_path"], record["id"]
            )
        return 0

    storage = R2Storage(
        endpoint=config.r2_endpoint,
        access_key_id=config.r2_access_key_id,
        secret_access_key=config.r2_secret_access_key,
        bucket_name=config.r2_bucket_name,
        log_level=config.log_level,
    )

    for record in records:
        storage.delete_prefix(record["r2_path"])
        db.mark_deleted(int(record["id"]))

    logger.info("Cleanup complete")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_cleanup())
