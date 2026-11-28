"""Deterministic synthetic signals. No measurements represent a real city."""

import math, random

NAMES = [
    "Civic Square",
    "Harbor Avenue",
    "Innovation Park",
    "Central Station",
    "Riverfront",
    "University Road",
    "Market Street",
    "North Junction",
    "Arts District",
    "East Gardens",
    "Hospital Way",
    "Old Town",
]


def sensors():
    return [
        dict(
            id=f"S{i:03}",
            name=name,
            district=["Central", "North", "East"][i % 3],
            x=15 + (i % 4) * 23,
            y=18 + (i // 4) * 30,
            lat=23.02 + (i // 4) * 0.008,
            lon=72.55 + (i % 4) * 0.008,
        )
        for i, name in enumerate(NAMES)
    ]


def generate(steps=288, seed=42, start=1735689600):
    rng = random.Random(seed)
    for t in range(steps):
        for i in range(12):
            rush = math.exp(-(((t % 288 - 100) / 28) ** 2)) + 1.2 * math.exp(
                -(((t % 288 - 210) / 32) ** 2)
            )
            volume = max(0, 30 + i * 3 + 75 * rush + rng.gauss(0, 7))
            speed = max(5, 65 - volume * 0.28 + rng.gauss(0, 3))
            yield dict(
                version=1,
                event_id=f"syn-{seed}-{start}-{t}-{i}",
                sensor_id=f"S{i:03}",
                timestamp=start + t * 300,
                volume=round(volume, 2),
                speed=round(speed, 2),
                pm25=round(max(1, 12 + volume * 0.2 + rng.gauss(0, 2)), 2),
                synthetic=True,
            )
