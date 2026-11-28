# NeuralCity
### Urban intelligence, with evidence you can inspect.

A CPU-runnable research platform for synthetic city observations, traffic and air-quality forecasting, incident operations, video motion analysis, and simulation. Built with **Next.js, TypeScript, Tailwind CSS, FastAPI, scikit-learn, OpenCV, ECharts and Three.js**.

![City overview](docs/screenshots/overview.png)

> **Scope:** this is a working local research implementation, not the completed production-grade system described in the original brief. Read [PROJECT_STATUS.md](PROJECT_STATUS.md) for an explicit implementation matrix. Synthetic observations are labeled throughout. It must not be used to control physical traffic infrastructure.

## Start in one command

Install Python 3.13 and Node.js 22 LTS (or a compatible newer version), then from the repository:

```bash
python scripts/launch.py
```

The launcher creates an isolated Python environment, installs dependencies on first use, starts both services, and prints a **random first-run setup token**. Open **http://127.0.0.1:3000**, enter that token, and choose your administrator username and password (12+ characters). There are no default credentials. Initial dependency installation requires internet access; subsequent local operation needs no paid APIs, cloud accounts, maps provider, or model download.

Ctrl+C stops both services. State persists in `runtime/neuralcity.db`. Do not commit this database, upload contents, tokens, or passwords. If Windows Controlled Folder Access blocks Python writes, clone into a development directory that permits them.

## Working workflows

- Seventeen workspace sections, responsive dark/light UI, searchable district/intersection filters and saved views.
- Synthetic sensor history with explicit manual advancement, typed ingestion, deduplication and dead-letter records.
- 15/30/60-minute ridge forecasts, persistence comparison, temporal split with boundary purging, parameter selection, intervals and linear contribution explanations.
- Candidate training, administrator approval, production version selection and rollback.
- Separate executable **LSTM and XGBoost research training scripts**; these do not silently become API production models.
- Seeded fixed/adaptive queue-network comparison, demand/closure/weather/emergency scenarios, shortest-path routing.
- Interactive 2D/3D synthetic network, moving illustrative vehicles, orbit/zoom and intersection inspection.
- Incidents, infrastructure inspection register, camera registry, local uploaded-video motion tracking, CSV/JSON/PDF exports.
- Argon2id passwords, hashed session identifiers, CSRF enforcement, role authorization, audit events and request rate limits.
- Tests, local benchmarks, optional broker/worker/SUMO adapters, container and infrastructure examples.

## Verify

```bash
.venv/Scripts/python.exe -m pytest -q
cd apps/web
npm ci
npm run build
```

On Linux/macOS use `.venv/bin/python`. Browser workflow:

```bash
cd apps/web
npx playwright install chromium
cd ../..
.venv/Scripts/python.exe scripts/verify_e2e.py
```

The E2E runner uses an isolated database and random credentials; ports 8000 and 3000 must be free.

## Research

```bash
python datasets/prepare.py --days 3
python scripts/benchmark.py --events 10000
pip install torch xgboost
python ml/training/train_advanced.py --model lstm --epochs 10
python ml/training/train_advanced.py --model xgboost
```

Run these with the project virtual environment. [Benchmark results](docs/benchmark-results.json) are measured local results, not a distributed capacity claim. [Model cards](ml/models/README.md) explain assumptions and limitations.

## Repository

```text
apps/web/                 Next.js console and browser tests
services/api/             Auth, operations, reports, SQLite migrations
services/vision/          OpenCV motion tracking + optional YOLOX ONNX adapter
services/forecasting/     Versioned ridge forecasting pipeline
services/streaming/       Validation, idempotency, dead letters, optional Kafka worker
services/simulation/      Queue simulation, routing, optional SUMO runner
services/notifications/   Optional Celery jobs
packages/shared/         Versioned event schema
ml/training/             LSTM and XGBoost experiments
ml/evaluation/           Detection metric utilities
ml/models/               Model cards
datasets/                Deterministic generator, preparation and license review
infrastructure/          Docker, SQL, Kubernetes and Terraform examples
monitoring/              Observability notes/configuration
tests/                   Security, API, ML, database and video tests
scripts/                 Launcher, benchmark, E2E verification
docs/                    Architecture, manuals, security, measured reports
```

## Documentation

[Installation](docs/INSTALLATION.md) · [User manual](docs/USER_MANUAL.md) · [Architecture](docs/ARCHITECTURE.md) · [API](docs/API.md) · [Security](docs/SECURITY.md) · [Datasets](datasets/README.md) · [Deployment](docs/DEPLOYMENT.md) · [Troubleshooting](docs/TROUBLESHOOTING.md) · [Research limitations](docs/RESEARCH.md) · [Requirement coverage](PROJECT_STATUS.md)

Source code: MIT license. Third-party software, weights and datasets retain their own licenses.
