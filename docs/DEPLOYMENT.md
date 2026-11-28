# Deployment

## Verified local path

Use the Python launcher with loopback-bound API and Next.js. This is the tested delivery path. Keep state on an encrypted user-owned disk.

## Container example

Set a random NEURALCITY_SETUP_TOKEN in the shell, then:

```bash
docker compose up --build
```

Compose includes API/web resource limits, a persistent runtime volume and an API healthcheck. Docker Desktop was not running on the delivery machine, so image build and Compose execution were **not verified**. Do not equate configuration presence with deployment success.

## Optional research dependencies

`docker compose -f infrastructure/compose.research.yaml up` starts reference Redpanda, Redis and Timescale/PostGIS dependencies. It does not convert the default API to a distributed architecture. The PostgreSQL schema is not wired to the SQLite persistence implementation.

Install research requirements before running Kafka/Celery/SUMO adapters. Create topics city.sensors.v1 (suggested 12 partitions keyed by sensor ID) and city.deadletters.v1 (suggested 3). Configure seven-day broker retention and preserve consumer offsets. The consumer retries transient failures, writes idempotently and commits offsets after durable work; broker behavior remains untested.

The GPU Compose overlay only requests a GPU. It does not install a CUDA image or validate acceleration. Supply a compatible image/weights and measure CPU/GPU output parity before using it.

## Kubernetes/Terraform examples

Kubernetes defines a single local-store API replica, PVC, probes and resource limits. It requires an existing cluster, image, setup-token Secret and appropriate storage class. Do not scale SQLite replicas. Terraform provisions a namespace only. These are examples, not a production installation.

Production work still includes TLS ingress, external identity/recovery, secrets management, encrypted backups, distributed persistence, observability, network policies, restore drills, autoscaling experiments and independent security review. No public endpoint has been deployed as part of this delivery.
