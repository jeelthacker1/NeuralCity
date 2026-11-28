# Troubleshooting

- **Cannot create .venv/runtime files on Windows:** Controlled Folder Access may block Python or Node in Documents. Use a writable development folder (for example a user-owned source directory), or explicitly allow the trusted executable in Windows Security. Do not disable protection globally.
- **API unavailable:** check port 8000, terminal output and /api/health. Start the API from the repository root so local packages resolve.
- **Port already in use:** stop the prior NeuralCity process. E2E tests need both ports free.
- **Login fails:** passwords require 12 characters; use the exact username. There is no built-in password-reset route.
- **Setup token rejected:** use the token from the current launcher terminal. Setup is unavailable after an account exists.
- **403 mutation:** login again to refresh the CSRF token; check role and allowed browser origin.
- **429:** wait at least 60 seconds or reduce request volume. The local limiter is per process.
- **No advanced model:** train a candidate, then explicitly promote as administrator. Training does not implicitly replace production.
- **No YOLO classes:** the default detector is motion-only. The ONNX adapter needs explicitly supplied compatible weights and evaluation.
- **Video rejected:** use a supported extension and a decodable file under 20 MB. Only the first 600 frames are sampled.
- **No real-time change:** synthetic advancement is manual; no live camera/sensor connection is configured.
- **WebGL unavailable:** use the schematic overview and native sensor selector.
- **Docker unavailable:** start Docker Desktop or use the verified Python launcher.
- **Research import error:** install the relevant optional packages in the same virtual environment.
- **Data backup:** stop the API and copy the runtime database with its WAL checkpointed, or use SQLite's backup API. Restore only trusted backups.
