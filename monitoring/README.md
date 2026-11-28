# Observability

Implemented: /api/health checks SQLite access; request middleware emits structured JSON timing/status logs; UI reports real event/model counts. Uvicorn handles shutdown. Optional workers close broker/SUMO clients in finally blocks.

Not implemented: instrumented Prometheus /metrics, Grafana dashboards, distributed OpenTelemetry tracing, circuit breakers or centralized alerts. prometheus.yml is an explicitly marked integration example. Add an ASGI exporter and validate labels/cardinality before using it. Never add usernames, tokens or camera URLs to metric labels.
