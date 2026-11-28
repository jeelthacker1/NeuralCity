import argparse, json, os, platform, tempfile, time, statistics, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import psutil
from services.api.db import migrate
from services.streaming.processor import ingest
from services.forecasting.engine import train
from datasets.synthetic import generate


def run(events):
    with tempfile.TemporaryDirectory() as directory:
        os.environ["NEURALCITY_DB"] = str(Path(directory) / "benchmark.db")
        migrate()
        latencies = []
        accepted = 0
        process = psutil.Process()
        cpu_before = process.cpu_times()
        start = time.perf_counter()
        for offset in range(0, events, 1000):
            batch = [
                dict(
                    version=1,
                    event_id=f"bench-{i}",
                    sensor_id=f"S{i % 12:03}",
                    timestamp=1700000000 + i * 300,
                    volume=50.0,
                    speed=35.0,
                    pm25=20.0,
                    synthetic=True,
                )
                for i in range(offset, min(offset + 1000, events))
            ]
            t = time.perf_counter()
            accepted += ingest(batch)["accepted"]
            latencies.append((time.perf_counter() - t) * 1000)
        elapsed = time.perf_counter() - start
        cpu_after = process.cpu_times()
        result = dict(
            events=accepted,
            seconds=elapsed,
            events_per_second=accepted / elapsed,
            batch_size=1000,
            batch_latency_p50_ms=statistics.median(latencies),
            batch_latency_p95_ms=sorted(latencies)[
                min(len(latencies) - 1, int(len(latencies) * 0.95))
            ],
            rss_mb=process.memory_info().rss / 1024**2,
            cpu_seconds=cpu_after.user
            + cpu_after.system
            - cpu_before.user
            - cpu_before.system,
            scope="single-process SQLite ingestion, 12 synthetic sensors; not concurrent source capacity",
        )
        os.environ["NEURALCITY_DB"] = str(Path(directory) / "training.db")
        migrate()
        ingest(list(generate(864)))
        start = time.perf_counter()
        experiment = train()
        result["training_seconds"] = time.perf_counter() - start
        result["forecast_metrics"] = experiment["metrics"]
        result["platform"] = platform.platform()
        result["python"] = platform.python_version()
        result["logical_cpus"] = psutil.cpu_count()
        return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--events", type=int, default=10000)
    p.add_argument("--output", default="docs/benchmark-results.json")
    args = p.parse_args()
    if args.events < 1:
        p.error("events must be positive")
    result = run(args.events)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
