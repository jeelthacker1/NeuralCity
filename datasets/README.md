# Datasets and provenance

Default data is entirely deterministic synthetic generation, seed 42. No city sensor data, identifiable images, external model weights or restricted dataset files are redistributed.

```bash
python datasets/prepare.py --days 3
python datasets/prepare.py --validate runtime/datasets/synthetic.jsonl
```

The generator writes JSONL plus a computed SHA-256 manifest. Exact generated file checksums are produced from bytes, not invented. API startup shifts the deterministic pattern to the current date; the standalone generator uses a fixed epoch for reproducibility.

## Source review (2026-11-28)

| Source | Suitability and availability | License/decision |
|---|---|---|
| [BDD100K](https://github.com/bdd100k/bdd100k/blob/master/doc/source/license.rst) | Detection/tracking; upstream documentation accessible, bulk download not tested | Dataset terms differ from BSD code license and limit general commercial use. Not bundled or auto-downloaded. |
| [UA-DETRAC](https://detrac-db.rit.albany.edu/) | Vehicle tracking benchmark; availability and exact current terms not verified | Block integration until explicit dataset terms are recorded. |
| [METR-LA / PEMS-BAY](https://github.com/liyaguang/DCRNN) | Useful traffic time series; upstream README links data | Code MIT terms must not be assumed to license source traffic data. Download/license clearance remains pending. |
| [RDD2022](https://github.com/sekilab/RoadDamageDetector) | Road damage detection; source repository accessible | Dataset image terms and specific release permissions need confirmation separately from code. No training data downloaded. |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | Geographic road-network source | ODbL and attribution/share-alike obligations; no extract integrated here. |
| [OpenAQ](https://docs.openaq.org/about/terms) | Air quality observations | Provider-specific terms and attribution must be reviewed; platform access terms also apply. Not integrated. |

No unrestricted automatic public-dataset downloader is supplied because dataset-level redistribution and access permissions were not fully established. This is an explicit remaining requirement. Obtain authorized source files yourself, record original URL/release/license, compute SHA-256, and normalize to the versioned event schema before ingestion.

## Prevent leakage

Sort by event time, split by time, fit imputation/normalization on training only, purge horizon-overlapping boundary windows, and never use future observations as features. Real data also needs per-source missingness, cadence, duplicates, units and timezone checks; the API does not automatically resample irregular observations.
