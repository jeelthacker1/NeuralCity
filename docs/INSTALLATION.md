# Installation

Requirements: Python 3.13, Node.js 22 LTS+, npm, a modern WebGL browser. Local tests were run on Windows with eight logical processors. RAM capacity could not be queried through the restricted environment; no minimum memory benchmark is claimed. Allow several GB for ML libraries if installing PyTorch.

1. Clone the repository.
2. Run `python scripts/launch.py`.
3. Keep the terminal open and visit http://127.0.0.1:3000.
4. Copy the printed setup token into the initial setup form. Choose a username and password.
5. After initialization, sign in using your own account. The setup endpoint closes permanently while a user exists.

First startup downloads dependencies. The launcher prefers the exact tested Python lockfile and npm lockfile. If a platform lacks wheels, use `requirements.txt` in a separately managed virtual environment and regenerate its lockfile.

## Manual startup

```bash
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m uvicorn services.api.main:app --host 127.0.0.1 --port 8000
```

Set `NEURALCITY_SETUP_TOKEN` to a securely generated random value before starting the API. In another terminal run `npm ci` and `npm run dev` inside `apps/web`. The launcher handles these steps automatically.

On POSIX systems replace `.venv/Scripts/python.exe` with `.venv/bin/python`. For production-style local web serving, run `npm run build`, then `npm run start`.

No environment file is automatically sourced by the Python launcher. Set variables in the shell or use Docker Compose's .env interpolation. An example is supplied without secrets.
