"""Seeded queue-network microsimulation; never controls physical signals."""

import random, heapq


def simulate(
    seed=42, demand=1.0, closure=False, weather=False, emergency=False, steps=360
):
    result = {}
    for policy in ("fixed", "adaptive"):
        rng = random.Random(seed)
        queues = [[0.0, 0.0] for _ in range(12)]
        waiting = throughput = 0.0
        history = []
        max_queue = 0.0
        for tick in range(steps):
            for i, q in enumerate(queues):
                for lane in (0, 1):
                    q[lane] += int(
                        rng.random() < min(0.95, demand * (0.48 if lane == 0 else 0.22))
                    )
                phase = (
                    (tick // 30) % 2
                    if policy == "fixed"
                    else (0 if q[0] >= q[1] else 1)
                )
                # A mandatory opposing phase every 30 ticks bounds starvation.
                if policy == "adaptive" and tick % 30 < 5:
                    phase = (tick // 30) % 2
                if emergency and i in (0, 1, 2, 3):
                    phase = 0
                capacity = (0.7 if weather else 1.0) * (
                    0.2 if closure and i == 5 else 1.0
                )
                moved = min(q[phase], capacity)
                q[phase] -= moved
                throughput += moved
                waiting += sum(q)
                max_queue = max(max_queue, max(q))
            if tick % 10 == 0:
                history.append(dict(step=tick, queue=round(sum(map(sum, queues)), 2)))
        result[policy] = dict(
            waiting_vehicle_seconds=round(waiting, 2),
            throughput=round(throughput, 2),
            mean_queue=round(waiting / steps / 12, 2),
            max_queue=round(max_queue, 2),
            history=history,
        )
    result["improvement_pct"] = round(
        100
        * (
            result["fixed"]["waiting_vehicle_seconds"]
            - result["adaptive"]["waiting_vehicle_seconds"]
        )
        / max(result["fixed"]["waiting_vehicle_seconds"], 1),
        2,
    )
    result["engine"] = "NeuralCity queue-network simulator (not SUMO)"
    result["synthetic"] = True
    return result


def route(start=0, end=11, closed=None):
    closed = set(closed or [])
    distances = {start: 0}
    queue = [(0, start, [start])]
    while queue:
        cost, node, path = heapq.heappop(queue)
        if node == end:
            return dict(
                path=[f"S{i:03}" for i in path],
                cost=cost,
                unit="synthetic travel-time units",
            )
        for nxt in (node - 4, node + 4, node - 1, node + 1):
            if (
                nxt < 0
                or nxt >= 12
                or nxt in closed
                or (abs(nxt - node) == 1 and nxt // 4 != node // 4)
            ):
                continue
            new = cost + 1 + (nxt % 3) * 0.2
            if new < distances.get(nxt, float("inf")):
                distances[nxt] = new
                heapq.heappush(queue, (new, nxt, path + [nxt]))
    raise ValueError("No route exists")
