import csv, io, json, os, secrets, hashlib, time, threading, logging
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from typing import Literal
from fastapi import FastAPI, Request, Response, HTTPException, Depends, UploadFile, File
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, ConfigDict
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError
from services.api.db import migrate, connect, rows, audit
from services.streaming.processor import ingest, replay
from services.forecasting.engine import train, forecast
from services.simulation.engine import simulate, route
from datasets.synthetic import generate, sensors

log = logging.getLogger("neuralcity")
hasher = PasswordHasher()
rates = defaultdict(deque)
rate_lock = threading.Lock()
training_lock = threading.Lock()


@asynccontextmanager
async def lifespan(app):
    migrate()
    if not rows("SELECT event_id FROM events LIMIT 1"):
        ingest(list(generate(864, start=int(time.time() // 300) * 300 - 863 * 300)))
    yield


app = FastAPI(
    title="NeuralCity API",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)


@app.middleware("http")
async def guard(request: Request, call_next):
    start = time.perf_counter()
    ip = request.client.host if request.client else "local"
    key = (ip, "auth" if request.url.path.startswith("/api/auth/") else "api")
    limit = 30 if key[1] == "auth" else 600
    with rate_lock:
        now = time.monotonic()
        q = rates[key]
        while q and q[0] < now - 60:
            q.popleft()
        if len(q) >= limit:
            return Response("Rate limit exceeded", 429, headers={"Retry-After": "60"})
        q.append(now)
        if len(rates) > 10000:
            for old in list(rates):
                if not rates[old] or rates[old][-1] < now - 60:
                    del rates[old]
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        origin = request.headers.get("origin")
        allowed = os.getenv(
            "NEURALCITY_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
        ).split(",")
        if origin and origin not in allowed:
            return Response("Origin not allowed", 403)
        if int(request.headers.get("content-length", "0") or 0) > 25 * 1024 * 1024:
            return Response("Request too large", 413)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Request-ID"] = secrets.token_hex(8)
    log.info(
        json.dumps(
            dict(
                method=request.method,
                path=request.url.path,
                status=response.status_code,
                duration_ms=round((time.perf_counter() - start) * 1000, 2),
            )
        )
    )
    return response


def user(request: Request):
    token = hashlib.sha256(request.cookies.get("nc_session", "").encode()).hexdigest()
    found = rows(
        "SELECT u.id,u.username,u.role,s.csrf FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=? AND s.expires>?",
        (token, time.time()),
    )
    if not found:
        raise HTTPException(401, "Sign in to continue")
    if request.method not in ("GET", "HEAD", "OPTIONS") and not secrets.compare_digest(
        request.headers.get("x-csrf-token", ""), found[0]["csrf"]
    ):
        raise HTTPException(403, "Invalid CSRF token")
    return found[0]


def roles(*allowed):
    def check(u=Depends(user)):
        if u["role"] not in allowed:
            raise HTTPException(403, "Your role does not allow this action")
        return u

    return check


class Credentials(BaseModel):
    username: str = Field(pattern=r"^[a-zA-Z0-9_.-]{3,40}$")
    password: str = Field(min_length=12, max_length=128)


class Setup(Credentials):
    setup_token: str = Field(min_length=20, max_length=200)


class NewUser(Credentials):
    role: Literal["administrator", "analyst", "operator", "viewer"] = "viewer"


@app.get("/api/auth/status")
def status():
    return {"initialized": bool(rows("SELECT id FROM users LIMIT 1"))}


@app.post("/api/auth/setup")
def setup(body: Setup):
    expected = os.environ.get("NEURALCITY_SETUP_TOKEN", "")
    if not expected or not secrets.compare_digest(body.setup_token, expected):
        raise HTTPException(403, "Use the setup token printed by the launcher")
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT id FROM users LIMIT 1").fetchone():
            raise HTTPException(409, "Already initialized")
        db.execute(
            "INSERT INTO users(username,password,role) VALUES(?,?,?)",
            (body.username, hasher.hash(body.password), "administrator"),
        )
    audit(body.username, "account.bootstrap")
    return {"created": True}


@app.post("/api/auth/login")
def login(body: Credentials, response: Response):
    found = rows("SELECT * FROM users WHERE username=?", (body.username,))
    try:
        if not found:
            hasher.hash(body.password)
            raise HTTPException(401, "Invalid username or password")
        hasher.verify(found[0]["password"], body.password)
    except (VerifyMismatchError, InvalidHashError):
        raise HTTPException(401, "Invalid username or password")
    token = secrets.token_urlsafe(32)
    csrf = secrets.token_urlsafe(32)
    with connect() as db:
        db.execute("DELETE FROM sessions WHERE expires<?", (time.time(),))
        db.execute(
            "INSERT INTO sessions VALUES(?,?,?,?)",
            (
                hashlib.sha256(token.encode()).hexdigest(),
                found[0]["id"],
                csrf,
                time.time() + 28800,
            ),
        )
    response.set_cookie(
        "nc_session",
        token,
        httponly=True,
        samesite="strict",
        secure=os.getenv("NEURALCITY_SECURE_COOKIES") == "1",
        max_age=28800,
        path="/",
    )
    audit(body.username, "account.login")
    return dict(username=body.username, role=found[0]["role"], csrf=csrf)


@app.get("/api/auth/me")
def me(u=Depends(user)):
    return u


@app.post("/api/auth/logout")
def logout(request: Request, response: Response, u=Depends(user)):
    with connect() as db:
        db.execute(
            "DELETE FROM sessions WHERE token=?",
            (
                hashlib.sha256(
                    request.cookies.get("nc_session", "").encode()
                ).hexdigest(),
            ),
        )
    response.delete_cookie("nc_session")
    return {"ok": True}


@app.get("/api/health")
def health():
    rows("SELECT 1")
    return {
        "status": "ok",
        "database": "sqlite",
        "mode": "local research",
        "time": time.time(),
    }


@app.get("/api/overview")
def overview(u=Depends(user)):
    latest = rows(
        "SELECT e.* FROM events e JOIN (SELECT sensor_id,MAX(timestamp) t FROM events GROUP BY sensor_id) m ON e.sensor_id=m.sensor_id AND e.timestamp=m.t GROUP BY e.sensor_id"
    )
    merged = [
        dict(
            s,
            **{
                k: v
                for k, v in next(
                    (e for e in latest if e["sensor_id"] == s["id"]), {}
                ).items()
            },
        )
        for s in sensors()
    ]
    for s in merged:
        if "speed" in s:
            s["congestion"] = round(max(0, min(100, (1 - s["speed"] / 65) * 100)))
    return dict(
        sensors=merged,
        events=rows("SELECT COUNT(*) n FROM events")[0]["n"],
        incidents=rows(
            "SELECT * FROM incidents WHERE status!='resolved' ORDER BY created DESC"
        ),
        models=rows(
            "SELECT id,status,metrics,created FROM models ORDER BY created DESC"
        ),
        synthetic=bool(latest) and all(e["synthetic"] for e in latest),
        last_timestamp=max((e["timestamp"] for e in latest), default=None),
    )


@app.get("/api/history")
def history(sensor_id: str = "S000", limit: int = 288, u=Depends(user)):
    return rows(
        "SELECT * FROM events WHERE sensor_id=? ORDER BY timestamp DESC LIMIT ?",
        (sensor_id, min(max(limit, 1), 2016)),
    )[::-1]


@app.post("/api/events")
def events(body: list[dict], u=Depends(roles("administrator", "operator"))):
    if len(body) > 10000:
        raise HTTPException(413, "Maximum batch size is 10000")
    stats = ingest(body)
    audit(u["username"], "events.ingest", stats)
    return stats


@app.post("/api/synthetic/advance")
def advance(u=Depends(roles("administrator", "operator"))):
    latest = rows("SELECT MAX(timestamp) t FROM events")[0]["t"] or int(time.time())
    stats = ingest(list(generate(12, seed=latest, start=latest + 300)))
    audit(u["username"], "synthetic.advance", stats)
    return stats


@app.get("/api/forecast")
def predict(
    sensor_id: str = "S000",
    target: Literal["volume", "pm25"] = "volume",
    u=Depends(user),
):
    try:
        return forecast(sensor_id, target)
    except ValueError as e:
        raise HTTPException(422, str(e))


@app.post("/api/models/train")
def training(
    target: Literal["volume", "pm25"] = "volume",
    u=Depends(roles("administrator", "analyst")),
):
    if not training_lock.acquire(False):
        raise HTTPException(409, "Another training run is active")
    try:
        result = train(target)
        audit(u["username"], "model.train", result["id"])
        return result
    except ValueError as e:
        raise HTTPException(422, str(e))
    finally:
        training_lock.release()


@app.get("/api/models")
def models(u=Depends(user)):
    return rows("SELECT id,created,status,metrics FROM models ORDER BY created DESC")


@app.post("/api/models/{model_id}/promote")
def promote(model_id: str, u=Depends(roles("administrator"))):
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT id FROM models WHERE id=?", (model_id,)).fetchone():
            raise HTTPException(404, "Model not found")
        db.execute("UPDATE models SET status='archived' WHERE status='production'")
        db.execute("UPDATE models SET status='production' WHERE id=?", (model_id,))
    audit(u["username"], "model.promote", model_id)
    return {"promoted": model_id}


class Scenario(BaseModel):
    seed: int = 42
    demand: float = Field(default=1, ge=0.1, le=3)
    closure: bool = False
    weather: bool = False
    emergency: bool = False
    steps: int = Field(default=360, ge=60, le=3600)


@app.post("/api/simulate")
def simulation(
    body: Scenario, u=Depends(roles("administrator", "analyst", "operator"))
):
    result = simulate(**body.model_dump())
    audit(u["username"], "simulation.run", body.model_dump())
    return result


@app.get("/api/route")
def routing(start: int = 0, end: int = 11, u=Depends(user)):
    if not 0 <= start < 12 or not 0 <= end < 12:
        raise HTTPException(422, "Unknown intersection")
    return route(start, end)


class Incident(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    severity: Literal["low", "medium", "high"] = "medium"
    sensor_id: str = Field(pattern=r"^S00[0-9]$|^S01[01]$")


@app.get("/api/incidents")
def incidents(u=Depends(user)):
    return rows("SELECT * FROM incidents ORDER BY created DESC LIMIT 1000")


@app.post("/api/incidents")
def incident(body: Incident, u=Depends(roles("administrator", "operator"))):
    with connect() as db:
        cur = db.execute(
            "INSERT INTO incidents(title,severity,sensor_id,status,created) VALUES(?,?,?,'open',?)",
            (body.title, body.severity, body.sensor_id, time.time()),
        )
        ident = cur.lastrowid
    audit(u["username"], "incident.create", ident)
    return {"id": ident}


@app.post("/api/incidents/{ident}/resolve")
def resolve(ident: int, u=Depends(roles("administrator", "operator"))):
    with connect() as db:
        if not db.execute(
            "UPDATE incidents SET status='resolved' WHERE id=?", (ident,)
        ).rowcount:
            raise HTTPException(404, "Incident not found")
    audit(u["username"], "incident.resolve", ident)
    return {"ok": True}


class Camera(BaseModel):
    name: str = Field(min_length=3, max_length=80)
    sensor_id: str = Field(pattern=r"^S00[0-9]$|^S01[01]$")
    source: Literal["synthetic"] = "synthetic"


@app.get("/api/cameras")
def cameras(u=Depends(user)):
    return rows("SELECT * FROM cameras ORDER BY id")


@app.post("/api/cameras")
def camera(body: Camera, u=Depends(roles("administrator", "operator"))):
    with connect() as db:
        cur = db.execute(
            "INSERT INTO cameras(name,sensor_id,source) VALUES(?,?,?)",
            (body.name, body.sensor_id, body.source),
        )
        ident = cur.lastrowid
    audit(u["username"], "camera.create", ident)
    return {"id": ident}


@app.post("/api/cameras/{ident}/toggle")
def toggle(ident: int, u=Depends(roles("administrator", "operator"))):
    with connect() as db:
        if not db.execute(
            "UPDATE cameras SET enabled=1-enabled WHERE id=?", (ident,)
        ).rowcount:
            raise HTTPException(404, "Camera not found")
    return {"ok": True}


@app.get("/api/audit")
def audits(u=Depends(roles("administrator", "analyst"))):
    return rows("SELECT * FROM audit ORDER BY id DESC LIMIT 500")


@app.get("/api/admin/users")
def users(u=Depends(roles("administrator"))):
    return rows("SELECT id,username,role FROM users")


@app.post("/api/admin/users")
def add_user(body: NewUser, u=Depends(roles("administrator"))):
    import sqlite3

    try:
        with connect() as db:
            db.execute(
                "INSERT INTO users(username,password,role) VALUES(?,?,?)",
                (body.username, hasher.hash(body.password), body.role),
            )
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Username already exists")
    audit(u["username"], "account.create", body.username)
    return {"ok": True}


class Preferences(BaseModel):
    model_config = ConfigDict(extra="forbid")
    saved_views: list[str] = Field(default_factory=list, max_length=20)
    notifications: bool = True
    congestion_threshold: int = Field(default=70, ge=0, le=100)


@app.get("/api/preferences")
def preferences(u=Depends(user)):
    found = rows("SELECT data FROM settings WHERE user_id=?", (u["id"],))
    return json.loads(found[0]["data"]) if found else Preferences().model_dump()


@app.put("/api/preferences")
def save_preferences(body: Preferences, u=Depends(user)):
    if any(len(s) > 200 for s in body.saved_views):
        raise HTTPException(422, "Saved view name too long")
    with connect() as db:
        db.execute(
            "INSERT INTO settings VALUES(?,?) ON CONFLICT(user_id) DO UPDATE SET data=excluded.data",
            (u["id"], body.model_dump_json()),
        )
    return body


@app.get("/api/notifications")
def notifications(u=Depends(user)):
    prefs = preferences(u)
    if not prefs["notifications"]:
        return []
    data = overview(u)
    return [
        dict(sensor_id=s["id"], message=f"{s['name']}: congestion {s['congestion']}%")
        for s in data["sensors"]
        if s.get("congestion", 0) >= prefs["congestion_threshold"]
    ]


@app.post("/api/admin/replay")
def replay_events(u=Depends(roles("administrator"))):
    return replay()


@app.delete("/api/admin/retention")
def retention(days: int = 30, u=Depends(roles("administrator"))):
    if days < 1:
        raise HTTPException(422, "Retention must be at least one day")
    with connect() as db:
        count = db.execute(
            "DELETE FROM events WHERE timestamp<?", (int(time.time()) - days * 86400,)
        ).rowcount
    audit(u["username"], "retention.run", count)
    return {"deleted": count}


@app.get("/api/export/{fmt}")
def export(
    fmt: Literal["csv", "json", "pdf"], sensor_id: str = "S000", u=Depends(user)
):
    data = history(sensor_id, 2016, u)
    if fmt == "json":
        content = json.dumps(data).encode()
        media = "application/json"
    elif fmt == "csv":
        out = io.StringIO()
        writer = csv.DictWriter(
            out,
            fieldnames=[
                "event_id",
                "sensor_id",
                "timestamp",
                "volume",
                "speed",
                "pm25",
                "synthetic",
            ],
        )
        writer.writeheader()
        writer.writerows(data)
        content = out.getvalue().encode()
        media = "text/csv"
    else:
        from reportlab.pdfgen.canvas import Canvas

        out = io.BytesIO()
        c = Canvas(out)
        c.setTitle("NeuralCity research report")
        c.drawString(40, 800, "NeuralCity | sensor observation report")
        c.drawString(40, 780, f"Sensor: {sensor_id[:40]} | {len(data)} observations")
        c.drawString(
            40, 760, "Synthetic flags are preserved. Not a public safety instrument."
        )
        y = 730
        for row in data[-120:]:
            c.drawString(
                40,
                y,
                f"{row['timestamp']}   volume {row['volume']:.1f}   speed {row['speed']:.1f}   PM2.5 {row['pm25']:.1f}   synthetic={bool(row['synthetic'])}",
            )
            y -= 16
            if y < 45:
                c.showPage()
                y = 790
        c.save()
        content = out.getvalue()
        media = "application/pdf"
    audit(u["username"], "report.export", fmt)
    return Response(
        content,
        media_type=media,
        headers={
            "Content-Disposition": f'attachment; filename="neuralcity-report.{fmt}"'
        },
    )


@app.post("/api/vision/analyze")
async def analyze(
    file: UploadFile = File(...), u=Depends(roles("administrator", "operator"))
):
    from pathlib import Path
    from services.vision.pipeline import analyze_video

    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in (".mp4", ".avi", ".mov", ".webm"):
        raise HTTPException(422, "Upload MP4, AVI, MOV or WebM")
    path = Path("runtime/uploads") / (secrets.token_hex(16) + suffix)
    path.parent.mkdir(parents=True, exist_ok=True)
    size = 0
    try:
        with path.open("wb") as out:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > 20 * 1024 * 1024:
                    raise HTTPException(413, "Video limit is 20 MB")
                out.write(chunk)
        import asyncio

        result = await asyncio.to_thread(analyze_video, str(path))
        audit(u["username"], "vision.analyze", result["frames"])
        return result
    except ValueError as e:
        raise HTTPException(422, str(e))
    finally:
        path.unlink(missing_ok=True)
        await file.close()
