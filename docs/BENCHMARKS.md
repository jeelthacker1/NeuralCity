# Measured local benchmarks

Measured on Windows 11, Python 3.13.3, eight logical CPUs. No GPU, broker or distributed cluster was involved. These are single runs, not controlled repeated trials; background CPU/disk activity affects results.

| Run | Events | Throughput events/s | Batch p50 | Batch p95 | Process RSS |
|---|---:|---:|---:|---:|---:|
| Local ingestion | 10,000 | 46,099 | 20.09 ms | 26.63 ms | 123.39 MB |
| Larger local ingestion | 100,000 | 23,372 | 27.40 ms | 129.31 ms | 125.65 MB |

Batch size 1,000, 12 synthetic sensor IDs, sequential SQLite transactions. This does **not** test 100,000 sensor sources or HTTP end-to-end latency. Raw results: benchmark-results.json and benchmark-100k-events.json.

## Forecast experiments

Ridge uses three synthetic days. LSTM and XGBoost use fourteen days; do not compare their scores directly to ridge without aligning splits.

| Horizon | Ridge MAE | Ridge persistence MAE | LSTM MAE | XGBoost MAE | Advanced-run persistence MAE |
|---|---:|---:|---:|---:|---:|
| 15 min | 7.909 | 8.229 | 6.178 | 6.243 | 8.729 |
| 30 min | 9.709 | 10.404 | 6.400 | 6.572 | 10.562 |
| 60 min | 13.694 | 16.889 | 7.253 | 7.211 | 16.057 |

LSTM: 10 epochs, 795 test windows, approximately 10.12 seconds including library import. XGBoost: 795 windows, approximately 1.53 seconds. Raw reports are in docs/experiments. Models improve over persistence on this synthetic process; no real-world accuracy claim follows.

## Reproduction

Run scripts/benchmark.py and ml/training/train_advanced.py in the documented virtual environment. Preserve seed, software versions, input checksum and hardware metadata. Large-source load testing, GPU latency, road-damage accuracy, detector mAP, SUMO policies, distributed fault recovery and container resource testing remain unmeasured.
