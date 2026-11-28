"""Leakage-safe chronological ridge regression and persistence comparison."""

import json, time, uuid
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error
from services.api.db import rows, connect

FEATURES = ["current", "lag_5m", "lag_10m", "mean_30m", "hour_sin", "hour_cos"]


def features(values, times):
    return np.array(
        [
            [
                values[i],
                values[i - 1],
                values[i - 2],
                np.mean(values[i - 5 : i + 1]),
                np.sin(times[i] / 86400 * 2 * np.pi),
                np.cos(times[i] / 86400 * 2 * np.pi),
            ]
            for i in range(5, len(values))
        ]
    )


def train(target="volume"):
    if target not in ("volume", "pm25"):
        raise ValueError("Unsupported target")
    data = rows("SELECT * FROM events WHERE sensor_id=? ORDER BY timestamp", ("S000",))
    if len(data) < 180:
        raise ValueError("At least 180 chronological observations are required")
    values = np.array([r[target] for r in data])
    times = np.array([r["timestamp"] for r in data])
    X = features(values, times)
    results = {}
    artifacts = {}
    for horizon in (3, 6, 12):
        x = X[:-horizon]
        y = values[5 + horizon :]
        n = len(y)
        a = int(n * 0.6)
        b = int(n * 0.8)
        # Purge boundary windows so future labels never cross split boundaries.
        best = None
        for alpha in (0.1, 1, 10, 100):
            model = make_pipeline(SimpleImputer(), StandardScaler(), Ridge(alpha=alpha))
            model.fit(x[: a - horizon], y[: a - horizon])
            val = mean_absolute_error(
                y[a : b - horizon], model.predict(x[a : b - horizon])
            )
            if best is None or val < best[0]:
                best = (val, alpha)
        model = make_pipeline(SimpleImputer(), StandardScaler(), Ridge(alpha=best[1]))
        model.fit(x[: b - horizon], y[: b - horizon])
        pred = model.predict(x[b:])
        residual = np.abs(y[a : b - horizon] - model.predict(x[a : b - horizon]))
        # Intervals calibrated on a held-out validation fit, not the refit residuals.
        calibration = make_pipeline(
            SimpleImputer(), StandardScaler(), Ridge(alpha=best[1])
        ).fit(x[: a - horizon], y[: a - horizon])
        radius = float(
            np.quantile(
                np.abs(y[a : b - horizon] - calibration.predict(x[a : b - horizon])),
                0.9,
            )
        )
        scaler = model[1]
        ridge = model[2]
        results[str(horizon * 5)] = dict(
            mae=float(mean_absolute_error(y[b:], pred)),
            rmse=float(np.sqrt(mean_squared_error(y[b:], pred))),
            baseline_mae=float(mean_absolute_error(y[b:], x[b:, 0])),
            alpha=best[1],
            test_samples=len(pred),
            interval_radius=radius,
        )
        artifacts[str(horizon * 5)] = dict(
            mean=scaler.mean_.tolist(),
            scale=scaler.scale_.tolist(),
            coef=ridge.coef_.tolist(),
            intercept=float(ridge.intercept_),
            radius=radius,
        )
    model_id = "ridge-" + uuid.uuid4().hex[:10]
    artifact = dict(
        target=target,
        horizons=artifacts,
        features=FEATURES,
        synthetic=all(r["synthetic"] for r in data),
        reference_mean=float(np.mean(values[: int(len(values) * 0.6)])),
        reference_std=float(np.std(values[: int(len(values) * 0.6)])),
    )
    with connect() as db:
        db.execute(
            "INSERT INTO models VALUES(?,?,?,?,?)",
            (
                model_id,
                time.time(),
                "candidate",
                json.dumps(results),
                json.dumps(artifact),
            ),
        )
    return dict(id=model_id, metrics=results, artifact=artifact)


def forecast(sensor_id="S000", target="volume"):
    data = rows(
        "SELECT * FROM events WHERE sensor_id=? ORDER BY timestamp DESC LIMIT 80",
        (sensor_id,),
    )[::-1]
    if len(data) < 6:
        raise ValueError("Not enough observations for this sensor")
    values = [r[target] for r in data]
    x = features(values, [r["timestamp"] for r in data])[-1]
    models = rows("SELECT * FROM models WHERE status='production'")
    art = json.loads(models[0]["artifact"]) if models else None
    if art and art["target"] != target:
        art = None
    forecasts = []
    for h in (15, 30, 60):
        if art:
            m = art["horizons"][str(h)]
            contrib = (
                (x - np.array(m["mean"])) / np.array(m["scale"]) * np.array(m["coef"])
            )
            prediction = float(sum(contrib) + m["intercept"])
            radius = m["radius"]
            explanation = dict(zip(FEATURES, contrib.tolist()))
        else:
            prediction = values[-1]
            radius = float(np.std(np.diff(values))) * np.sqrt(h / 5)
            explanation = {"persistence": prediction}
        forecasts.append(
            dict(
                horizon=h,
                value=max(0, prediction),
                lower=max(0, prediction - radius),
                upper=max(0, prediction + radius),
                explanation=explanation,
            )
        )
    drift = (
        abs(float(np.mean(values[-24:])) - art["reference_mean"])
        / max(art["reference_std"], 1)
        if art
        else None
    )
    return dict(
        sensor_id=sensor_id,
        target=target,
        model=models[0]["id"] if art else "persistence baseline",
        synthetic=all(r["synthetic"] for r in data),
        forecasts=forecasts,
        drift_z=drift,
        drift_alert=drift is not None and drift > 3,
    )
