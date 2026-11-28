import json, time
from pydantic import ValidationError
from packages.shared.events import SensorEvent
from services.api.db import connect


def ingest(payloads):
    accepted = duplicates = rejected = 0
    with connect() as db:
        for payload in payloads:
            try:
                e = SensorEvent.model_validate(payload)
                cur = db.execute(
                    "INSERT OR IGNORE INTO events VALUES(?,?,?,?,?,?,?)",
                    (
                        e.event_id,
                        e.sensor_id,
                        e.timestamp,
                        e.volume,
                        e.speed,
                        e.pm25,
                        int(e.synthetic),
                    ),
                )
                accepted += cur.rowcount
                duplicates += 1 - cur.rowcount
            except (ValidationError, TypeError, ValueError) as exc:
                rejected += 1
                db.execute(
                    "INSERT INTO dead_letters(payload,error,created) VALUES(?,?,?)",
                    (json.dumps(payload), str(exc)[:1000], time.time()),
                )
    return dict(accepted=accepted, duplicates=duplicates, rejected=rejected)


def replay():
    from services.api.db import rows

    result = dict(accepted=0, duplicates=0, rejected=0)
    for item in rows("SELECT * FROM dead_letters ORDER BY id LIMIT 1000"):
        try:
            payload = json.loads(item["payload"])
            SensorEvent.model_validate(payload)
        except (ValidationError, TypeError, ValueError):
            result["rejected"] += 1
            continue
        stats = ingest([payload])
        for key in result:
            result[key] += stats[key]
        if not stats["rejected"]:
            with connect() as db:
                db.execute("DELETE FROM dead_letters WHERE id=?", (item["id"],))
    return result
