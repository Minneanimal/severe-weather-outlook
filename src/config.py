import os
from dataclasses import dataclass

from dotenv import load_dotenv


SPC_CONVECTIVE_ENDPOINTS = {
    1: "https://www.spc.noaa.gov/products/outlook/day1otlk-shp.zip",
    2: "https://www.spc.noaa.gov/products/outlook/day2otlk-shp.zip",
    3: "https://www.spc.noaa.gov/products/outlook/day3otlk-shp.zip",
    4: "https://www.spc.noaa.gov/products/exper/day4-8/day4prob-shp.zip",
    5: "https://www.spc.noaa.gov/products/exper/day4-8/day5prob-shp.zip",
    6: "https://www.spc.noaa.gov/products/exper/day4-8/day6prob-shp.zip",
    7: "https://www.spc.noaa.gov/products/exper/day4-8/day7prob-shp.zip",
    8: "https://www.spc.noaa.gov/products/exper/day4-8/day8prob-shp.zip",
}

SPC_FIRE_ENDPOINTS = {
    1: "https://www.spc.noaa.gov/products/fire_wx/day1firewx-shp.zip",
    2: "https://www.spc.noaa.gov/products/fire_wx/day2firewx-shp.zip",
    3: "https://www.spc.noaa.gov/products/exper/fire_wx/day3firewx-shp.zip",
    4: "https://www.spc.noaa.gov/products/exper/fire_wx/day4firewx-shp.zip",
    5: "https://www.spc.noaa.gov/products/exper/fire_wx/day5firewx-shp.zip",
    6: "https://www.spc.noaa.gov/products/exper/fire_wx/day6firewx-shp.zip",
    7: "https://www.spc.noaa.gov/products/exper/fire_wx/day7firewx-shp.zip",
    8: "https://www.spc.noaa.gov/products/exper/fire_wx/day8firewx-shp.zip",
}

SPC_ENDPOINTS = {
    "convective": SPC_CONVECTIVE_ENDPOINTS,
    "fire": SPC_FIRE_ENDPOINTS,
}


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


@dataclass(frozen=True)
class AppConfig:
    cloudflare_account_id: str
    cloudflare_d1_db_id: str
    cloudflare_d1_api_token: str
    r2_access_key_id: str
    r2_secret_access_key: str
    r2_bucket_name: str
    r2_endpoint: str
    product: str
    download_day: int
    dry_run: bool
    log_level: str

    @classmethod
    def from_env(cls) -> "AppConfig":
        load_dotenv()

        product = os.getenv("PRODUCT", "convective").strip().lower()
        if product not in SPC_ENDPOINTS:
            raise ValueError("Unsupported PRODUCT. Use 'convective' or 'fire'.")

        download_day = int(os.getenv("DOWNLOAD_DAY", "1"))
        if download_day not in SPC_ENDPOINTS[product]:
            raise ValueError("DOWNLOAD_DAY must be an integer from 1 through 8")

        dry_run = _as_bool(os.getenv("DRY_RUN"), default=False)

        # Keep credentials optional in DRY_RUN for easier local testing.
        if dry_run:
            required = [
                "CLOUDFLARE_R2_BUCKET_NAME",
                "CLOUDFLARE_R2_ENDPOINT",
            ]
        else:
            required = [
                "CLOUDFLARE_ACCOUNT_ID",
                "CLOUDFLARE_D1_DB_ID",
                "CLOUDFLARE_D1_API_TOKEN",
                "CLOUDFLARE_R2_ACCESS_KEY_ID",
                "CLOUDFLARE_R2_SECRET_ACCESS_KEY",
                "CLOUDFLARE_R2_BUCKET_NAME",
                "CLOUDFLARE_R2_ENDPOINT",
            ]

        missing = [name for name in required if not os.getenv(name)]
        if missing:
            raise ValueError(
                f"Missing required environment variables: {', '.join(missing)}"
            )

        return cls(
            cloudflare_account_id=os.getenv("CLOUDFLARE_ACCOUNT_ID", ""),
            cloudflare_d1_db_id=os.getenv("CLOUDFLARE_D1_DB_ID", ""),
            cloudflare_d1_api_token=os.getenv("CLOUDFLARE_D1_API_TOKEN", ""),
            r2_access_key_id=os.getenv("CLOUDFLARE_R2_ACCESS_KEY_ID", ""),
            r2_secret_access_key=os.getenv("CLOUDFLARE_R2_SECRET_ACCESS_KEY", ""),
            r2_bucket_name=os.getenv("CLOUDFLARE_R2_BUCKET_NAME", ""),
            r2_endpoint=os.getenv("CLOUDFLARE_R2_ENDPOINT", ""),
            product=product,
            download_day=download_day,
            dry_run=dry_run,
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        )


def endpoint_for_day(product: str, day: int) -> str:
    return SPC_ENDPOINTS[product][day]
