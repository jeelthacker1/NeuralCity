"""Run a local SUMO config. No physical signal interfaces."""

import argparse, json, shutil
from pathlib import Path


def run(config, steps=3600, adaptive=False):
    import traci

    binary = shutil.which("sumo")
    if not binary:
        raise RuntimeError("Install Eclipse SUMO and add sumo to PATH")
    config = Path(config).resolve()
    if not config.is_file() or config.suffix != ".sumocfg":
        raise ValueError("A local .sumocfg file is required")
    traci.start([binary, "-c", str(config), "--seed", "42", "--no-step-log", "true"])
    waiting = 0.0
    arrived = 0
    observed = 0
    try:
        for tick in range(steps):
            if traci.simulation.getMinExpectedNumber() <= 0:
                break
            traci.simulationStep()
            arrived += traci.simulation.getArrivedNumber()
            for car in traci.vehicle.getIDList():
                waiting += float(traci.vehicle.getSpeed(car) < 0.1)
                observed += 1
            if adaptive and tick % 15 == 0:
                for signal in traci.trafficlight.getIDList():
                    lanes = traci.trafficlight.getControlledLanes(signal)
                    queue = sum(
                        traci.lane.getLastStepHaltingNumber(l) for l in set(lanes)
                    )
                    if queue > 10:
                        traci.trafficlight.setPhaseDuration(signal, 15)
        return dict(
            engine="SUMO",
            policy="extend-current-phase" if adaptive else "fixed-program",
            waiting_vehicle_seconds=waiting,
            arrived=arrived,
            vehicle_observations=observed,
        )
    finally:
        traci.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("config")
    p.add_argument("--adaptive", action="store_true")
    args = p.parse_args()
    print(json.dumps(run(args.config, adaptive=args.adaptive), indent=2))
