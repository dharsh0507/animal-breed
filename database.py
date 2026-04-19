"""
database.py — SQLite storage for animal records.
SQLite chosen over MongoDB/Firebase: zero setup, works fully offline,
file-based, perfect for rural field deployment and college demo.
Schema mirrors what BPA would store: animal_id, breed, GPS, image path, timestamp.
"""
import sqlite3
import uuid
import json
from datetime import datetime

DB_PATH = "bpa_animals.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS animals (
                id          TEXT PRIMARY KEY,
                image_path  TEXT,
                ai_breed    TEXT NOT NULL,
                ai_species  TEXT NOT NULL,
                ai_conf     REAL NOT NULL,
                flw_breed   TEXT,
                latitude    REAL,
                longitude   REAL,
                district    TEXT,
                state       TEXT,
                synced      INTEGER DEFAULT 0,
                created_at  TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sync_queue (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                animal_id   TEXT NOT NULL,
                payload     TEXT NOT NULL,
                created_at  TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS quiz_results (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                flw_id      TEXT,
                score       INTEGER,
                total       INTEGER,
                created_at  TEXT NOT NULL
            );
        """)


def save_animal(ai_result: dict, flw_breed: str = None,
                lat: float = None, lon: float = None,
                district: str = None, state: str = None,
                image_path: str = None) -> str:
    animal_id = str(uuid.uuid4())[:8].upper()
    now = datetime.utcnow().isoformat()
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO animals
               (id, image_path, ai_breed, ai_species, ai_conf,
                flw_breed, latitude, longitude, district, state, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (animal_id, image_path,
             ai_result["breed"], ai_result["species"], ai_result["confidence"],
             flw_breed, lat, lon, district, state, now)
        )
        # Queue for BPA sync
        payload = json.dumps({
            "animal_id": animal_id, "ai_breed": ai_result["breed"],
            "flw_breed": flw_breed, "lat": lat, "lon": lon,
            "district": district, "state": state, "timestamp": now
        })
        conn.execute(
            "INSERT INTO sync_queue (animal_id, payload, created_at) VALUES (?,?,?)",
            (animal_id, payload, now)
        )
    return animal_id


def get_animals(limit: int = 100) -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM animals ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]


def get_unsynced() -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM sync_queue WHERE 1 ORDER BY created_at ASC"
        ).fetchall()
    return [dict(r) for r in rows]


def mark_synced(animal_id: str):
    with get_conn() as conn:
        conn.execute("UPDATE animals SET synced=1 WHERE id=?", (animal_id,))
        conn.execute("DELETE FROM sync_queue WHERE animal_id=?", (animal_id,))


def save_quiz_result(flw_id: str, score: int, total: int):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO quiz_results (flw_id, score, total, created_at) VALUES (?,?,?,?)",
            (flw_id, score, total, datetime.utcnow().isoformat())
        )


def get_stats() -> dict:
    with get_conn() as conn:
        total     = conn.execute("SELECT COUNT(*) FROM animals").fetchone()[0]
        synced    = conn.execute("SELECT COUNT(*) FROM animals WHERE synced=1").fetchone()[0]
        mismatch  = conn.execute(
            "SELECT COUNT(*) FROM animals WHERE flw_breed IS NOT NULL AND flw_breed != ai_breed"
        ).fetchone()[0]
        by_breed  = conn.execute(
            "SELECT ai_breed, COUNT(*) as cnt FROM animals GROUP BY ai_breed ORDER BY cnt DESC"
        ).fetchall()
        by_state  = conn.execute(
            "SELECT state, COUNT(*) as cnt FROM animals WHERE state IS NOT NULL GROUP BY state ORDER BY cnt DESC"
        ).fetchall()
    return {
        "total": total, "synced": synced, "pending_sync": total - synced,
        "mismatch_count": mismatch,
        "by_breed": [dict(r) for r in by_breed],
        "by_state": [dict(r) for r in by_state],
    }


# Auto-init on import
init_db()
