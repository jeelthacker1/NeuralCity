import os, sqlite3, json, time
from pathlib import Path
from contextlib import contextmanager


def db_path():
    return Path(os.environ.get("NEURALCITY_DB", "runtime/neuralcity.db"))


@contextmanager
def connect():
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    try:
        yield db
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def migrate():
    with connect() as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript("""
        CREATE TABLE IF NOT EXISTS migrations(version INTEGER PRIMARY KEY);
        INSERT OR IGNORE INTO migrations VALUES(1);
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,user_id INTEGER REFERENCES users(id),csrf TEXT NOT NULL,expires REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS events(event_id TEXT PRIMARY KEY,sensor_id TEXT NOT NULL,timestamp INTEGER NOT NULL,volume REAL,speed REAL,pm25 REAL,synthetic INTEGER NOT NULL);
        CREATE INDEX IF NOT EXISTS events_sensor_time ON events(sensor_id,timestamp);
        CREATE INDEX IF NOT EXISTS events_time ON events(timestamp);
        CREATE TABLE IF NOT EXISTS incidents(id INTEGER PRIMARY KEY,title TEXT NOT NULL,severity TEXT NOT NULL,sensor_id TEXT,status TEXT NOT NULL,created REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,actor TEXT,action TEXT,detail TEXT,created REAL);
        CREATE TABLE IF NOT EXISTS cameras(id INTEGER PRIMARY KEY,name TEXT NOT NULL,sensor_id TEXT NOT NULL,source TEXT NOT NULL,enabled INTEGER DEFAULT 1);
        CREATE TABLE IF NOT EXISTS models(id TEXT PRIMARY KEY,created REAL,status TEXT,metrics TEXT,artifact TEXT);
        CREATE UNIQUE INDEX IF NOT EXISTS one_production_model ON models(status) WHERE status='production';
        CREATE TABLE IF NOT EXISTS settings(user_id INTEGER PRIMARY KEY REFERENCES users(id),data TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS dead_letters(id INTEGER PRIMARY KEY,payload TEXT,error TEXT,created REAL);
        CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),message TEXT,created REAL,acknowledged INTEGER DEFAULT 0);
        """)


def audit(actor, action, detail=""):
    with connect() as db:
        db.execute(
            "INSERT INTO audit(actor,action,detail,created) VALUES(?,?,?,?)",
            (actor, action, str(detail)[:500], time.time()),
        )


def rows(sql, args=()):
    with connect() as db:
        return [dict(r) for r in db.execute(sql, args).fetchall()]
