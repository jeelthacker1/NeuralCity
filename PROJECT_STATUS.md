# NeuralCity delivery status

Updated: 2026-11-28. **Working local research release; original production specification is not fully implemented.**

The complete original brief is retained in REQUIREMENTS_ORIGINAL.txt. REQUIREMENTS_COVERAGE.csv enumerates every original bullet without silently dropping requirements. Presence in the checklist does not mean implementation.

## Verified delivery

- Next.js production build and TypeScript checks pass.
- 14 backend tests pass: authentication/Argon2id, CSRF/origin, RBAC, ingestion/deduplication/DLQ, simulation/routing determinism, training/promotion, incident/export workflows, repeatable migrations, preferences/cameras, invalid uploads, generated-video tracking and API/logout contracts.
- One browser E2E scenario passes: setup/login, dashboard, simulation, training, incidents, CSV download, all workspace sections and mobile overflow check.
- Desktop/mobile screenshots rendered and visually inspected.
- LSTM (10 epochs) and XGBoost training actually executed on CPU; measured reports included.
- Python dependency audit: no known vulnerabilities reported at run time. npm installation audit: zero vulnerabilities.
- 10k/100k-event single-process benchmarks measured. They do not establish 1k/10k/100k concurrent-source capacity.

## Requirement-area implementation matrix

| Area | Implemented | Partial / not implemented |
|---|---|---|
| Stack | Next.js, TypeScript, Tailwind, shadcn-style Radix/CVA button, FastAPI, scikit-learn, OpenCV, ECharts, Three.js; CPU PyTorch/XGBoost experiments | No integrated MapLibre/deck.gl, H3/GeoPandas, OR-Tools, TFT, MLflow/DVC |
| Vision | Local video upload, CPU motion segmentation, centroid association, aggregate counts, virtual line crossing, bounded frame count, invalid-codec handling, frame disposal | YOLOX ONNX adapter unvalidated; no trained semantic/road-damage weights, RTSP/webcam ingestion, multiple continuous sources, GPU parity, calibrated speed, zones, redaction pipeline or mAP |
| Forecasting | Traffic/PM2.5 ridge, lags, normalization/imputation pipeline, temporal split/purging, validation parameter selection, baseline comparison, MAE/RMSE, intervals, contributions, mean-shift drift | No rolling CV, formal calibrated uncertainty, SHAP, longitudinal infrastructure model, validated accident/emergency classifier, automated degradation-triggered retraining |
| Lifecycle | Stored JSON models, candidate state, administrator promotion, archive/rollback | LSTM/XGBoost separate from serving registry; MLflow/DVC not integrated |
| Simulation | Deterministic queue network; demand, closure, weather, emergency flags; fixed/adaptive comparison; shortest-path route | SUMO adapter supplied but not run; no validated network import, realistic traffic scenarios or PPO policy; no physical control |
| Digital twin | Offline schematic, interactive WebGL 2D/3D, animated synthetic vehicles, select/inspect intersections, district filters | Animation is not historical trajectories; no map clustering, viewport loading, LOD, real GIS, calibrated pollution/damage overlays or side-by-side 3D scenarios |
| Streaming | Validated v1 events, transactions, unique-ID dedupe, DLQ, replay command, batch ingestion, SQLite indexes/WAL, retention endpoint | Kafka retry/commit adapter untested; no production broker replay UI, distributed store integration, cache, connection pool, horizontal scaling or measured high-source scale |
| UI | All 17 sections, live API reads, manual synthetic advance, filters/search/saved views, threshold alerts/preferences, CSV/JSON/PDF, dark/light/responsive layout, skeletons/error messages | Some sections share domain views (infrastructure=inspection register, comparison=registry); no unsupported fake predictions |
| Security | Argon2id, sessions/expiry, RBAC, CSRF, origin checks, parameterized SQL, React escaping, rate limits, limited temporary uploads, no URL ingestion, audit logs | No MFA/recovery, TLS ingress, application-level DB encryption, sandboxed codecs, external secret manager, append-only audits or independent assessment |
| Services | Modular API with domain boundaries, health, JSON request timing, bounded batch/frame inputs, optional Kafka/Celery/SUMO commands | Not ten independently deployed services; no circuit breakers, distributed recovery or HA |
| Deployment | CPU launcher verified, Docker/Compose/Kubernetes/Terraform reference files, GPU device overlay | Docker daemon unavailable; no container/cluster/GPU deployment verified; Terraform namespace only |
| Monitoring | Local health and actual event/model counts | No functional Prometheus exporter, Grafana dashboards or application OpenTelemetry tracing |
| Tests | Unit/integration/API/security/migration/ML/video tests, browser workflow, microbenchmarks, k6 workload script | No broker interruption/fault-injection suite, complete detector regressions, distributed load execution or GPU benchmarks |
| Data | Deterministic generator, schema validator, computed SHA-256, source/license review | Public datasets not downloaded; several dataset-level terms remain unverified; no unauthorized auto-download |
| Docs | README, architecture/dataflow/ER diagrams, API/install/user/security/deployment guides, ADRs, model cards, experiment/benchmark reports, limitations, screenshots, SBOM, MIT license | No claim of certified security or production completeness |

## Phased roadmap

1. Local CPU data/auth/API foundation — implemented and tested.
2. Forecasting, simulation, registry and operational workflows — implemented within the above scope.
3. Console and digital twin — implemented and browser-tested.
4. Research experiments, adapters and documentation — supplied; verification differs by component as shown.
5. Public GitHub delivery — completed at https://github.com/jeelthacker1/NeuralCity; runtime state and secrets excluded.
6. Remaining production/research capabilities — explicitly open, not completed by this release.

## Launch

From the repository: `python scripts/launch.py`.
Open http://127.0.0.1:3000 and use the printed setup token to choose your own account. Protected Windows source folders are copied automatically into a writable per-project LocalAppData/NeuralCity directory; the launcher prints its location.

## Material limitations

This release does not fulfill every production-grade requirement in the original brief. It is useful for reproducible local experiments and engineering review. Public infrastructure operation, real emergency response, real camera surveillance and production-scale deployment require substantial additional implementation, data licensing, validation and operational review.
