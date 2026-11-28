# Load profiles

Local measured microbenchmarks use scripts/benchmark.py (10k and 100k **events**, not sources).

The k6 script currently multiplexes synthetic observations onto the 12 implemented sensor IDs. SOURCES controls batch workload with 1,000/10,000/100,000 target labels, while VUs are capped at 100 and per-request batches at 1,000. It does not emulate that many independently identifiable sensors; extending the topology/schema and scheduling distinct producers remains required.

Example (supply a disposable operator session and matching CSRF token via environment, never commit them):
```bash
k6 run -e SOURCES=1000 tests/load/sensors.js
k6 run -e SOURCES=10000 tests/load/sensors.js
k6 run -e SOURCES=100000 tests/load/sensors.js
```
These profiles have not been executed. A successful microbenchmark is not evidence that these HTTP tests meet their latency/error thresholds. Coordinate rate-limit settings before testing.
