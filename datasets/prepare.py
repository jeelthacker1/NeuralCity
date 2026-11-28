"""Generate deterministic JSONL and checksum, or validate a local event file."""

import argparse, hashlib, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from datasets.synthetic import generate
from packages.shared.events import SensorEvent

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", default="runtime/datasets/synthetic.jsonl")
    p.add_argument("--days", type=int, default=3)
    p.add_argument("--validate")
    args = p.parse_args()
    if args.validate:
        path = Path(args.validate)
        with path.open() as f:
            for line in f:
                SensorEvent.model_validate_json(line)
    else:
        path = Path(args.output)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w") as f:
            for event in generate(288 * args.days):
                f.write(json.dumps(event) + "\n")
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()
    print(json.dumps({"file": str(path), "sha256": checksum}))
    path.with_suffix(path.suffix + ".sha256").write_text(
        checksum + "  " + path.name + "\n"
    )
