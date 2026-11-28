# Experiment design and limitations

The platform demonstrates reproducible local engineering, not validated municipal intelligence. Synthetic results measure implementation behavior only.

Experiments use seeded generators and report actual timings and metrics in JSON. Ridge results compare against persistence on a chronological held-out window. LSTM/XGBoost use a longer synthetic series. Comparing scores across these different splits is invalid; use an identical dataset manifest/split before making a model-quality comparison.

## Remaining research work

- Obtain and license-check real datasets; prevent spatial/time leakage; evaluate distribution shift and missing sensors.
- Train and validate YOLOX/road-damage models; benchmark class metrics and COCO mAP; evaluate occlusion/night/weather.
- Implement authorized RTSP/webcam ingestion, reconnection, bounded queues and camera calibration.
- Implement true TFT, rolling time-series cross-validation, SHAP, longitudinal infrastructure forecasts and calibrated emergency candidates.
- Integrate SUMO scenarios with a trained PPO controller and fair pedestrian/emergency rewards; compare identical seeded routes.
- Add MapLibre/deck.gl/H3 geography, clustering, viewport streaming, semantic overlays and genuine historical trajectory playback.
- Replace SQLite with a tested PostgreSQL/PostGIS/Timescale repository, broker-backed service separation and distributed recovery.
- Integrate MLflow/DVC, approved automated retraining, model quality monitoring and rollback deployment.
- Measure 1k/10k/100k concurrent sources with k6/Locust, latency percentiles, resource ceilings and recovery under fault injection.
- Harden and independently assess production security and operational safety.

No physical signal control exists. Queue simulation improvements are not evidence of gains in a real road network. Candidate incident descriptions must be reviewed by operators. All unsupported functionality is tracked in PROJECT_STATUS.md.
