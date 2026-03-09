# Database Schema and Relationships

## Normalization Design
- `cities`: city dimension table.
- `weather_data`: weather fact table keyed by city + observation time.
- `alerts`: threshold breach events linked to weather records.
- `pipeline_runs`: ETL operational metadata table.

## Constraints Implemented
- Primary keys on all tables.
- Foreign keys with `ON DELETE CASCADE`.
- `NOT NULL` for required business fields.
- Composite uniqueness on `weather_data(city_id, observed_at)`.
- Status check constraint on `pipeline_runs.status`.
- Timestamp and key indexes for query performance.

## ER Diagram
```mermaid
erDiagram
    cities ||--o{ weather_data : has
    cities ||--o{ alerts : triggers
    weather_data ||--o{ alerts : creates

    cities {
      int id PK
      string name
      string country
      float latitude
      float longitude
      string created_at
    }

    weather_data {
      int id PK
      int city_id FK
      string observed_at
      float temperature_c
      float humidity_percent
      float pressure_hpa
      float wind_speed_mps
      string weather_main
      string weather_description
      string raw_payload
      string created_at
    }

    alerts {
      int id PK
      int city_id FK
      int weather_data_id FK
      string alert_type
      string severity
      string message
      string created_at
    }

    pipeline_runs {
      int id PK
      string city_name
      string status
      string started_at
      string finished_at
      int records_loaded
      string error_message
      string created_at
    }
```

## SQL Source
- Canonical schema file: `database/schema.sql`
- Runtime idempotent schema creation: `src/database.py`
