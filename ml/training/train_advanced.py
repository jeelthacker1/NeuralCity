"""Optional real LSTM and XGBoost experiments. No automatic production promotion."""

import argparse, json, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error
from datasets.synthetic import generate


def train(kind, epochs=10, seed=42):
    records = [e for e in generate(288 * 14, seed) if e["sensor_id"] == "S000"]
    v = np.array([e["volume"] for e in records], dtype=np.float32)
    split = int(len(v) * 0.6)
    val_end = int(len(v) * 0.8)
    mean = v[:split].mean()
    std = v[:split].std()
    z = (v - mean) / std
    x = np.array([z[i - 24 : i] for i in range(24, len(v) - 12)])
    y = np.array([[z[i + h - 1] for h in (3, 6, 12)] for i in range(24, len(v) - 12)])
    train_end = split - 24 - 12
    val_start = split - 24
    val_stop = val_end - 24 - 12
    test_start = val_end - 24
    start = time.perf_counter()
    if kind == "xgboost":
        from xgboost import XGBRegressor

        model = XGBRegressor(
            n_estimators=150,
            max_depth=4,
            learning_rate=0.05,
            random_state=seed,
            n_jobs=2,
        )
        model.fit(
            x[:train_end],
            y[:train_end],
            eval_set=[(x[val_start:val_stop], y[val_start:val_stop])],
            verbose=False,
        )
        pred = model.predict(x[test_start:])
        artifact = "runtime/models/xgboost.json"
        Path(artifact).parent.mkdir(parents=True, exist_ok=True)
        model.save_model(artifact)
    else:
        import torch

        torch.manual_seed(seed)
        torch.set_num_threads(2)

        class LSTM(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.lstm = torch.nn.LSTM(1, 32, batch_first=True)
                self.head = torch.nn.Linear(32, 3)

            def forward(self, x):
                return self.head(self.lstm(x)[0][:, -1])

        model = LSTM()
        optimizer = torch.optim.Adam(model.parameters(), lr=0.002)
        tx = torch.tensor(x).unsqueeze(-1)
        ty = torch.tensor(y)
        best = float("inf")
        state = None
        for epoch in range(epochs):
            model.train()
            for i in range(0, train_end, 128):
                optimizer.zero_grad()
                loss = torch.nn.functional.mse_loss(
                    model(tx[i : min(i + 128, train_end)]),
                    ty[i : min(i + 128, train_end)],
                )
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1)
                optimizer.step()
            model.eval()
            with torch.no_grad():
                validation = torch.nn.functional.mse_loss(
                    model(tx[val_start:val_stop]), ty[val_start:val_stop]
                ).item()
            if validation < best:
                best = validation
                state = {k: t.detach().clone() for k, t in model.state_dict().items()}
        model.load_state_dict(state)
        model.eval()
        with torch.no_grad():
            pred = model(tx[test_start:]).numpy()
        artifact = "runtime/models/lstm.pt"
        Path(artifact).parent.mkdir(parents=True, exist_ok=True)
        torch.save(
            dict(state_dict=state, mean=float(mean), std=float(std), window=24),
            artifact,
        )
    predicted = pred * std + mean
    truth = y[test_start:] * std + mean
    baseline = np.repeat((x[test_start:, -1] * std + mean)[:, None], 3, axis=1)
    return dict(
        model=kind,
        synthetic=True,
        seed=seed,
        seconds=time.perf_counter() - start,
        test_samples=len(truth),
        normalization=dict(mean=float(mean), std=float(std)),
        artifact=artifact,
        metrics={
            str(h): dict(
                mae=float(mean_absolute_error(truth[:, i], predicted[:, i])),
                rmse=float(np.sqrt(mean_squared_error(truth[:, i], predicted[:, i]))),
                baseline_mae=float(mean_absolute_error(truth[:, i], baseline[:, i])),
            )
            for i, h in enumerate((15, 30, 60))
        },
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model", choices=["lstm", "xgboost"], default="lstm")
    p.add_argument("--epochs", type=int, default=10)
    args = p.parse_args()
    if args.epochs < 1:
        p.error("epochs must be positive")
    result = train(args.model, args.epochs)
    Path("runtime/experiments").mkdir(parents=True, exist_ok=True)
    Path(f"runtime/experiments/{args.model}.json").write_text(
        json.dumps(result, indent=2)
    )
    print(json.dumps(result, indent=2))
