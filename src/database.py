import requests
from typing import Any
from src.utils import setup_logger


class D1Database:
    def __init__(
        self,
        *,
        account_id: str,
        database_id: str,
        api_token: str,
        log_level: str = "INFO",
    ) -> None:
        self.logger = setup_logger(self.__class__.__name__, level=log_level)
        self.url = (
            "https://api.cloudflare.com/client/v4/accounts/"
            f"{account_id}/d1/database/{database_id}/query"
        )
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {api_token}",
                "Content-Type": "application/json",
            }
        )

    def _query(self, sql: str, params: list[Any] | None = None) -> list[dict[str, Any]]:
        payload: dict[str, Any] = {"sql": sql}
        if params:
            payload["params"] = params

        response = self.session.post(self.url, json=payload, timeout=30)
        response.raise_for_status()
        body = response.json()

        if not body.get("success", False):
            raise RuntimeError(f"D1 API error: {body}")

        statements = body.get("result", [])
        if not statements:
            return []

        first = statements[0]
        if not first.get("success", False):
            raise RuntimeError(f"D1 query failed: {first}")

        return first.get("results", [])

    def ensure_schema(self) -> None:
        sql = """
        CREATE TABLE IF NOT EXISTS downloads (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          product TEXT NOT NULL,
          forecast_day INTEGER NOT NULL,
          download_timestamp DATETIME NOT NULL,
          r2_path TEXT NOT NULL,
          file_hash TEXT NOT NULL UNIQUE,
          status TEXT DEFAULT 'success',
          error_message TEXT,
          created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        """
        self._query(sql)
        self._query(
            "CREATE INDEX IF NOT EXISTS idx_product_day_hash ON downloads(product, forecast_day, file_hash);"
        )
        self._query(
            "CREATE INDEX IF NOT EXISTS idx_timestamp ON downloads(download_timestamp);"
        )

    def hash_exists(self, file_hash: str) -> bool:
        rows = self._query(
            "SELECT id FROM downloads WHERE file_hash = ? LIMIT 1;",
            [file_hash],
        )
        return bool(rows)

    def record_download(
        self,
        *,
        product: str,
        forecast_day: int,
        download_timestamp: str,
        r2_path: str,
        file_hash: str,
        status: str = "success",
        error_message: str | None = None,
    ) -> None:
        self._query(
            """
            INSERT INTO downloads (
              product, forecast_day, download_timestamp, r2_path, file_hash, status, error_message
            ) VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            [
                product,
                forecast_day,
                download_timestamp,
                r2_path,
                file_hash,
                status,
                error_message,
            ],
        )

    def get_expired_records(self, retention_days: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT id, r2_path FROM downloads "
            "WHERE status = 'success' AND created_at < datetime('now', ?);"
        )
        return self._query(sql, [f"-{retention_days} days"])

    def mark_deleted(self, record_id: int) -> None:
        self._query(
            "UPDATE downloads SET status = 'deleted' WHERE id = ?;", [record_id]
        )
