"""Start isolated services, run browser workflow, shut them down."""

import os, secrets, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    os.chdir(ROOT)
    env = os.environ.copy()
    env["NEURALCITY_SETUP_TOKEN"] = secrets.token_urlsafe(32)
    env["E2E_PASSWORD"] = secrets.token_urlsafe(24)
    npm = "npm.cmd" if os.name == "nt" else "npm"
    with tempfile.TemporaryDirectory() as tmp:
        env["NEURALCITY_DB"] = str(Path(tmp) / "e2e.db")
        children = []
        try:
            for args, cwd, url in [
                (
                    [
                        sys.executable,
                        "-m",
                        "uvicorn",
                        "services.api.main:app",
                        "--host",
                        "127.0.0.1",
                        "--port",
                        "8000",
                    ],
                    ROOT,
                    "http://127.0.0.1:8000/api/health",
                ),
                ([npm, "run", "start"], ROOT / "apps/web", "http://127.0.0.1:3000"),
            ]:
                children.append(
                    subprocess.Popen(
                        args,
                        cwd=cwd,
                        env=env,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                )
                for attempt in range(120):
                    if children[-1].poll() is not None:
                        raise RuntimeError("Server exited")
                    try:
                        with urllib.request.urlopen(url, timeout=1):
                            break
                    except OSError:
                        time.sleep(0.5)
                else:
                    raise RuntimeError("Server startup timeout")
            return subprocess.run(
                [npm, "run", "test:e2e"], cwd=ROOT / "apps/web", env=env
            ).returncode
        finally:
            for p in reversed(children):
                if os.name == "nt":
                    subprocess.run(
                        ["taskkill", "/PID", str(p.pid), "/T", "/F"],
                        capture_output=True,
                    )
                else:
                    p.terminate()
            for p in children:
                p.wait(timeout=15)


if __name__ == "__main__":
    sys.exit(main())
