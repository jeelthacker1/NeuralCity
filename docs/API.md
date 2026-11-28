# API

Interactive OpenAPI: http://127.0.0.1:8000/api/docs. Machine-readable schema: /api/openapi.json.

All domain endpoints require the HttpOnly session cookie. Mutations also require the x-csrf-token returned by login. The UI uses a same-origin Next.js proxy. Passwords are never returned.

| Area | Endpoints |
|---|---|
| Authentication | GET /auth/status, POST /auth/setup, POST /auth/login, GET /auth/me, POST /auth/logout |
| Observations | GET /overview, GET /history?sensor_id=S000, POST /events, POST /synthetic/advance |
| Models | GET /models, POST /models/train?target=volume, POST /models/{id}/promote |
| Forecasts | GET /forecast?sensor_id=S000&target=volume |
| Simulation | POST /simulate, GET /route?start=0&end=11 |
| Operations | GET/POST /incidents, POST /incidents/{id}/resolve, GET/POST /cameras, POST /cameras/{id}/toggle |
| Video | POST /vision/analyze (multipart file, <=20 MB) |
| Preferences | GET/PUT /preferences, GET /notifications |
| Administration | GET/POST /admin/users, POST /admin/replay, DELETE /admin/retention?days=30 |
| Reports | GET /export/csv, /export/json, /export/pdf with sensor_id |
| Audit/health | GET /audit, GET /health |

All paths above begin with /api. Health, auth status and the schema are public; records are not.

## Event contract v1

```json
{"version":1,"event_id":"unique-observation-id","sensor_id":"S000","timestamp":1735689600,"volume":50,"speed":35,"pm25":20,"synthetic":true}
```

Volume is observations per five-minute bucket in the generator, speed is km/h and PM2.5 is µg/m³. The schema validates numeric bounds and rejects extra fields/nonfinite values. Batch API limit: 10,000. Duplicate event IDs are ignored transactionally. Rejected records are durably stored as dead letters. The current sensor-id schema supports S000–S999, while the UI's fixed topology has 12 sensors.

## Roles

Viewer: read domain observations/models/reports, configure own views/alerts.
Operator: viewer plus ingestion, synthetic advancement, cameras, video, incident handling and simulation.
Analyst: viewer plus training/simulation/audit.
Administrator: all actions including user creation, retention and model promotion.

API error status: 401 unauthenticated, 403 authorization/CSRF/origin, 404 missing record, 409 state conflict, 413 size limit, 422 invalid input, 429 rate limit.

The PDF exports the latest 120 observations for readability while CSV/JSON include up to 2,016. Export audit records contain the format, not the private contents.
