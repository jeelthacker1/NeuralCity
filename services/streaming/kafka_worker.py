"""Optional broker consumer. Commit offsets after durable idempotent processing."""

import json, os, signal, time
from confluent_kafka import Consumer, Producer
from services.api.db import migrate
from services.streaming.processor import ingest


def main():
    broker = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:19092")
    consumer = Consumer(
        {
            "bootstrap.servers": broker,
            "group.id": "neuralcity-events-v1",
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
        }
    )
    producer = Producer({"bootstrap.servers": broker, "enable.idempotence": True})
    running = True

    def stop(*_):
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    migrate()
    consumer.subscribe(["city.sensors.v1"])
    try:
        while running:
            msg = consumer.poll(1)
            if msg is None:
                continue
            if msg.error():
                print(json.dumps({"error": str(msg.error())}))
                continue
            try:
                payload = json.loads(msg.value())
            except (ValueError, UnicodeDecodeError):
                payload = {"invalid_raw": msg.value().hex()[:10000]}
            for attempt in range(5):
                try:
                    stats = ingest([payload])
                    if stats["rejected"]:
                        producer.produce(
                            "city.deadletters.v1", value=json.dumps(payload).encode()
                        )
                        if producer.flush(10):
                            raise RuntimeError("Dead-letter broker unavailable")
                    consumer.commit(message=msg, asynchronous=False)
                    break
                except Exception:
                    if attempt == 4:
                        raise
                    time.sleep(min(2**attempt, 10))
    finally:
        consumer.close()
        producer.flush(10)


if __name__ == "__main__":
    main()
