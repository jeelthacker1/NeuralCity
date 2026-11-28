"""One command bootstrap: python scripts/launch.py"""

import os, sys, subprocess, secrets, signal, time, urllib.request, venv, shutil, hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def writable_workspace(source):
    probe = source / '.neuralcity-write-check'
    try:
        probe.write_text('')
        probe.unlink()
        return source
    except OSError:
        base = Path(os.environ.get('LOCALAPPDATA', str(Path.home() / '.local/share')))
        key = hashlib.sha256(str(source).encode()).hexdigest()[:12]
        target = base / 'NeuralCity' / key
        shutil.copytree(source, target, dirs_exist_ok=True, ignore=shutil.ignore_patterns('.git', '.venv', 'node_modules', '.next', 'runtime', '__pycache__', '.env', '.env.*'))
        print(f'Source folder is write-protected. Running a local copy at {target}', flush=True)
        return target


def main():
    global ROOT
    ROOT = writable_workspace(ROOT)
    os.chdir(ROOT)
    python = (
        ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    )
    npm = "npm.cmd" if os.name == "nt" else "npm"
    if not python.exists():
        venv.create(ROOT / ".venv", with_pip=True)
    stamp = ROOT / ".venv/dependencies.ready"
    requirement = ROOT / (
        "requirements.lock.txt"
        if (ROOT / "requirements.lock.txt").exists()
        else "requirements.txt"
    )
    if not stamp.exists() or stamp.stat().st_mtime < requirement.stat().st_mtime:
        subprocess.run(
            [str(python), "-m", "pip", "install", "-r", str(requirement)], check=True
        )
        stamp.touch()
    if not (ROOT / "apps/web/node_modules").exists():
        subprocess.run(
            [
                npm,
                "ci" if (ROOT / "apps/web/package-lock.json").exists() else "install",
            ],
            cwd=ROOT / "apps/web",
            check=True,
        )
    env = os.environ.copy()
    env.setdefault("NEURALCITY_SETUP_TOKEN", secrets.token_urlsafe(32))
    print(
        "\nNeuralCity: http://127.0.0.1:3000\nFirst-run setup token: "
        + env["NEURALCITY_SETUP_TOKEN"]
        + "\nKeep this terminal open. Ctrl+C stops both services.\n",
        flush=True,
    )
    children = []
    try:
        children.append(
            subprocess.Popen(
                [
                    str(python),
                    "-m",
                    "uvicorn",
                    "services.api.main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "8000",
                ],
                env=env,
            )
        )
        for attempt in range(90):
            if children[0].poll() is not None:
                raise RuntimeError("API exited during startup")
            try:
                with urllib.request.urlopen(
                    "http://127.0.0.1:8000/api/health", timeout=1
                ):
                    break
            except OSError:
                time.sleep(0.5)
        else:
            raise RuntimeError("API startup timed out")
        children.append(
            subprocess.Popen([npm, "run", "dev"], cwd=ROOT / "apps/web", env=env)
        )
        while all(p.poll() is None for p in children):
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for p in reversed(children):
            if p.poll() is None:
                if os.name == "nt":
                    subprocess.run(
                        ["taskkill", "/PID", str(p.pid), "/T", "/F"],
                        capture_output=True,
                    )
                else:
                    p.terminate()
        for p in children:
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                p.kill()


if __name__ == "__main__":
    main()
