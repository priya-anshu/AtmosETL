# API Integration Guide

## Provider
- OpenWeatherMap Current Weather API
- Endpoint (configured): `https://api.openweathermap.org/data/2.5/weather`

## Authentication
- API key via environment variable:
  - `OPENWEATHER_API_KEY=<your_key>`

## Request Parameters
- `q`: city and country code (example: `New York,US`)
- `appid`: API key
- `units`: `metric` (default)

## Example Request
```http
GET /data/2.5/weather?q=New%20York,US&appid=***&units=metric
```

## Parsed Response Fields Used
- `coord.lat`, `coord.lon`
- `main.temp`, `main.humidity`, `main.pressure`
- `wind.speed`
- `weather[0].main`, `weather[0].description`
- `dt`, `name`, `sys.country`

## Error Handling Strategy
- Timeout handling with retries.
- HTTP error handling with retry backoff.
- Rate limit handling (`429`) using `Retry-After`.
- JSON structure checks before transformation.

## Output Contract
`WeatherApiResponse` dataclass:
- city metadata
- observed timestamp (UTC ISO8601)
- weather metrics
- normalized condition fields
- raw payload copy for auditability
