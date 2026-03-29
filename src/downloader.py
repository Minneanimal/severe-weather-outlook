import io
import zipfile
import requests
from dataclasses import dataclass
from pathlib import Path
from src.config import endpoint_for_day
from src.utils import md5_bytes, retry, setup_logger, utc_timestamp


@dataclass(frozen=True)
class DownloadResult:
    product: str
    day: int
    source_url: str
    downloaded_at: str
    payload: bytes
    md5_hash: str


class SPCDownloader:
    def __init__(self, log_level: str = "INFO") -> None:
        self.logger = setup_logger(self.__class__.__name__, level=log_level)
        self.session = requests.Session()

    @retry(max_attempts=3, backoff_seconds=2, exceptions=(requests.RequestException,))
    def download_day(self, product: str, day: int) -> DownloadResult:
        url = endpoint_for_day(product, day)
        self.logger.info(
            "Downloading SPC %s outlook shapefile for day %s from %s",
            product,
            day,
            url,
        )
        response = self.session.get(url, timeout=30)
        response.raise_for_status()

        content = response.content
        file_hash = md5_bytes(content)
        timestamp = utc_timestamp()

        self.logger.info(
            "Downloaded %s day %s zip (%s bytes), md5=%s",
            product,
            day,
            len(content),
            file_hash,
        )
        return DownloadResult(
            product=product,
            day=day,
            source_url=url,
            downloaded_at=timestamp,
            payload=content,
            md5_hash=file_hash,
        )

    def extract_zip_payload(self, payload: bytes, destination: Path) -> list[Path]:
        destination.mkdir(parents=True, exist_ok=True)
        extracted: list[Path] = []

        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            members = archive.namelist()
            if not members:
                raise ValueError("Downloaded zip archive is empty")
            archive.extractall(destination)

        for path in destination.rglob("*"):
            if path.is_file():
                extracted.append(path)

        if not extracted:
            raise ValueError("Zip extraction completed but no files were written")

        self.logger.info("Extracted %s files", len(extracted))
        return extracted
