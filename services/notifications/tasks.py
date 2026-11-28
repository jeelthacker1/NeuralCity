"""Optional Celery jobs. Local alerts are evaluated synchronously."""

import os
from celery import Celery
from services.api.db import connect
from services.forecasting.engine import train

app = Celery("neuralcity", broker=os.getenv("REDIS_URL", "redis://localhost:6379/0"))
app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)


@app.task(autoretry_for=(OSError,), retry_backoff=True, max_retries=3)
def train_candidate(target="volume"):
    return train(target)["id"]


@app.task
def retain(days=30):
    import time

    if days < 1:
        raise ValueError("Minimum retention is one day")
    with connect() as db:
        return db.execute(
            "DELETE FROM events WHERE timestamp<?", (int(time.time()) - days * 86400,)
        ).rowcount
