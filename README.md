# Severe Weather SPC Ingestion

Automated SPC convective and fire weather outlook shapefile ingestion using Python, GitHub Actions, Cloudflare R2, and Cloudflare D1.

## What this does

- Downloads SPC convective and fire weather outlook shapefile zips for days 1-8.
- Calculates MD5 hash for duplicate detection.
- Uploads only new unique files to Cloudflare R2.
- Stores ingestion metadata in Cloudflare D1.
- Cleans up data older than 30 days.

## SPC convective endpoints

- Day 1: `https://www.spc.noaa.gov/products/outlook/day1otlk-shp.zip`
- Day 2: `https://www.spc.noaa.gov/products/outlook/day2otlk-shp.zip`
- Day 3: `https://www.spc.noaa.gov/products/outlook/day3otlk-shp.zip`
- Day 4: `https://www.spc.noaa.gov/products/exper/day4-8/day4prob-shp.zip`
- Day 5: `https://www.spc.noaa.gov/products/exper/day4-8/day5prob-shp.zip`
- Day 6: `https://www.spc.noaa.gov/products/exper/day4-8/day6prob-shp.zip`
- Day 7: `https://www.spc.noaa.gov/products/exper/day4-8/day7prob-shp.zip`
- Day 8: `https://www.spc.noaa.gov/products/exper/day4-8/day8prob-shp.zip`

## SPC fire weather endpoints

- Day 1: `https://www.spc.noaa.gov/products/fire_wx/day1firewx-shp.zip`
- Day 2: `https://www.spc.noaa.gov/products/fire_wx/day2firewx-shp.zip`
- Day 3: `https://www.spc.noaa.gov/products/exper/fire_wx/day3firewx-shp.zip`
- Day 4: `https://www.spc.noaa.gov/products/exper/fire_wx/day4firewx-shp.zip`
- Day 5: `https://www.spc.noaa.gov/products/exper/fire_wx/day5firewx-shp.zip`
- Day 6: `https://www.spc.noaa.gov/products/exper/fire_wx/day6firewx-shp.zip`
- Day 7: `https://www.spc.noaa.gov/products/exper/fire_wx/day7firewx-shp.zip`
- Day 8: `https://www.spc.noaa.gov/products/exper/fire_wx/day8firewx-shp.zip`

## Cloudflare setup

1. Create an R2 bucket (example: `severe-weather-data`).
2. Create an R2 token with object read/write/delete permissions.
3. Create a D1 database.
4. In D1 Console, run:

```sql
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

CREATE INDEX IF NOT EXISTS idx_product_day_hash
ON downloads(product, forecast_day, file_hash);

CREATE INDEX IF NOT EXISTS idx_timestamp
ON downloads(download_timestamp);
```

## GitHub secrets

Set these in your repo Actions secrets:

- `CLOUDFLARE_ACCOUNT_ID`
- `CLOUDFLARE_D1_DB_ID`
- `CLOUDFLARE_D1_API_TOKEN`
- `CLOUDFLARE_R2_ACCESS_KEY_ID`
- `CLOUDFLARE_R2_SECRET_ACCESS_KEY`
- `CLOUDFLARE_R2_BUCKET_NAME`
- `CLOUDFLARE_R2_ENDPOINT`

## Temporarily disable scheduled runs

You can disable all cron-triggered jobs without removing cron definitions.

1. In GitHub, go to your repository settings.
2. Open **Settings -> Secrets and variables -> Actions -> Variables**.
3. Add repository variable `INGEST_SCHEDULE_ENABLED`.
4. Set value to:
   - `true` to allow scheduled runs
   - `false` to skip scheduled runs

Manual `workflow_dispatch` runs still work even when this variable is `false`.

## Local run

1. Create `.env` from `.env.example` and fill values.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run dry-run convective download:

```bash
DRY_RUN=true DOWNLOAD_DAY=1 python -m src.main
```

4. Run dry-run fire weather download:

```bash
DRY_RUN=true PRODUCT=fire DOWNLOAD_DAY=1 python -m src.main
```

5. Run normal mode:

```bash
DRY_RUN=false DOWNLOAD_DAY=1 python -m src.main
```

6. Run cleanup (30-day retention):

```bash
DRY_RUN=false RETENTION_DAYS=30 python -m src.cleanup
```

## Schedules

- Convective:
  - `download-day1.yml`: hourly
  - `download-day23.yml`: every 2 hours
  - `download-day48.yml`: every 3 hours
- Fire weather:
  - `download-fire-day12.yml`: every 2 hours
  - `download-fire-day38.yml`: every 3 hours
- `cleanup-old-files.yml`: weekly

## Notes

- Duplicate detection is hash-based (`file_hash` unique in D1).
- If the same SPC file is re-posted, it is skipped and not uploaded again.
- Product support includes `convective` and `fire`.
- Convective categorical DN values:
  - `2`: Thunderstorm
  - `3`: Marginal Risk
  - `4`: Slight Risk
  - `5`: Enhanced Risk
  - `6`: Moderate Risk
  - `8`: High Risk
- Convective probabilistic DN values denote probability percentages (for example, `2` means `2%`).
- Fire weather DN values:
  - `5`: Elevated Risk
  - `8`: Critical Risk
  - `10`: Extreme Risk
- Fire weather DryT DN values:
  - `5`: Isolated DryT Risk
  - `8`: Scattered DryT Risk
