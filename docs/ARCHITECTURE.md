# Architecture and decisions

## Implemented local data flow

```mermaid
flowchart LR
  Browser[Next.js console] -->|same-origin /api proxy| API[FastAPI]
  API --> Auth[Argon2id + sessions + RBAC]
  API --> Store[(SQLite WAL)]
  Synthetic[Seeded synthetic generator] --> Validate[Pydantic event validation]
  Ingest[Authorized event batches] --> Validate
  Validate --> Store
  Validate --> DLQ[(Dead-letter table)]
  Store --> Forecast[Ridge training + forecasts]
  Store --> Reports[CSV / JSON / PDF]
  API --> Sim[Seeded queue-network simulator]
  Upload[Temporary uploaded video] --> Vision[OpenCV aggregate analysis]
  Vision --> API
```

## Optional adapters (separate from local default)

```mermaid
flowchart LR
  Producer[External authorized producer] --> Kafka[city.sensors.v1]
  Kafka --> Worker[Kafka consumer group]
  Worker --> Local[(Local idempotent store)]
  Worker --> Dead[city.deadletters.v1]
  Redis[Redis broker] --> Celery[Celery candidate-training task]
  SUMO[Local SUMO subprocess] --> Metrics[Simulation metrics]
```

The PostgreSQL/PostGIS/Timescale SQL is a reference migration target, not the default API backend. Kafka and Celery workers share the local persistence interface and must not be horizontally scaled as if SQLite were a distributed store.

## Entity relationships

```mermaid
erDiagram
  USERS ||--o{ SESSIONS : authenticates
  USERS ||--o| SETTINGS : configures
  USERS ||--o{ NOTIFICATIONS : receives
  USERS { int id PK string username string password string role }
  SESSIONS { string token PK int user_id FK string csrf float expires }
  EVENTS { string event_id PK string sensor_id int timestamp float volume float speed float pm25 bool synthetic }
  INCIDENTS { int id PK string title string sensor_id string severity string status }
  CAMERAS { int id PK string name string sensor_id string source bool enabled }
  MODELS { string id PK string status string metrics string artifact }
  AUDIT { int id PK string actor string action string detail float created }
  DEAD_LETTERS { int id PK string payload string error }
```

Sensors are a fixed synthetic topology in this version, not a database table. No camera stream secrets are stored.

## ADR-001: modular local runtime

Use one FastAPI process with explicit domain modules for the verified CPU workflow. This avoids needing ten distributed services to inspect a small research dataset. SQLite WAL provides transactions and indexed history without server installation. Trade-off: one host, modest concurrent writers, no HA. Distributed service boundaries remain a future migration.

## ADR-002: explainable baseline before advanced claims

The serving path uses ridge regression and a persistence baseline. Training, validation and test windows are chronological with purged boundaries. LSTM/XGBoost are separate experiments. No TFT, SHAP, mAP or PPO result is fabricated.

## ADR-003: explicit synthetic geography

Use an offline schematic and Three.js city. It avoids network map dependencies and prevents synthetic roads from being mistaken for calibrated real-world infrastructure. MapLibre/deck.gl/H3 geographic operations are not integrated.

## ADR-004: privacy by discarding video

Uploaded files are size-limited, decoded locally, and removed in a finally block; frames are never returned or retained. This avoids displaying unredacted footage. Face/plate blurring would be mandatory before introducing stored/displayed real video; it is not currently an implemented detector.

## ADR-005: approval-gated model promotion

Training writes a candidate. An administrator explicitly promotes it; the prior production model is archived. Promoting an archived version rolls back. Only one production row is allowed by a partial unique index.
