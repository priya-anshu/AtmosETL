# ETL Workflow Explanation

## Pipeline Stages
1. Extract
   - Fetch real-time weather data using `OpenWeatherMapClient`.
2. Transform
   - Normalize payload into `WeatherApiResponse`.
3. Validate
   - Null checks
   - Temperature, humidity, pressure, wind sanity checks
   - Duplicate detection by `city_id + observed_at`
4. Load
   - Upsert city
   - Insert weather row
   - Insert generated alerts
   - Update pipeline run status

## Transaction and Failure Model
- Pipeline run row starts as `RUNNING`.
- Load operations run transactionally.
- Any failure updates run row as `FAILED`.
- Duplicate records are skipped and tracked without crashing the process.

## Alert Rules
- High temperature
- Low temperature
- High humidity
- High wind speed

Thresholds are configurable in `.env`.

## Logging Levels
- `INFO`: successful progress and lifecycle events.
- `WARNING`: duplicate skips and non-fatal anomalies.
- `ERROR`: ETL exceptions and failed execution.
