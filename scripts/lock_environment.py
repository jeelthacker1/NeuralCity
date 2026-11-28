"""Freeze installed runtime dependency closure and emit a CycloneDX inventory."""

import json, uuid, datetime
from importlib.metadata import distribution
from pathlib import Path
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

pending = [
    Requirement(line).name
    for line in Path("requirements.txt").read_text().splitlines()
    if line and not line.startswith("#")
]
seen = {}
while pending:
    name = pending.pop()
    key = canonicalize_name(name)
    if key in seen:
        continue
    d = distribution(name)
    seen[key] = d.version
    for item in d.requires or []:
        req = Requirement(item)
        if req.marker is None or req.marker.evaluate({"extra": ""}):
            pending.append(req.name)
Path("requirements.lock.txt").write_text(
    "\n".join(f"{name}=={version}" for name, version in sorted(seen.items())) + "\n"
)
sbom = {
    "bomFormat": "CycloneDX",
    "specVersion": "1.5",
    "serialNumber": "urn:uuid:" + str(uuid.uuid4()),
    "version": 1,
    "metadata": {
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "component": {"type": "application", "name": "NeuralCity", "version": "0.1.0"},
    },
    "components": [
        {
            "type": "library",
            "name": name,
            "version": version,
            "purl": f"pkg:pypi/{name}@{version}",
        }
        for name, version in sorted(seen.items())
    ],
}
Path("docs/sbom-python.json").write_text(json.dumps(sbom, indent=2))
print(f"Locked {len(seen)} installed packages")
