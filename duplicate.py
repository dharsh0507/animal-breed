"""
duplicate.py — Duplicate animal detection via perceptual hashing.
Uses average hash (aHash) — fast, no ML needed, works offline.
Two images with hash distance <= THRESHOLD are considered duplicates.
"""
from PIL import Image
import sqlite3
from database import DB_PATH, get_conn

HASH_SIZE  = 16   # 16x16 = 256-bit hash
THRESHOLD  = 10   # hamming distance; tune lower = stricter


def _ahash(img: Image.Image) -> int:
    """Compute average hash as integer."""
    grey = img.convert("L").resize((HASH_SIZE, HASH_SIZE), Image.LANCZOS)
    pixels = list(grey.getdata())
    avg = sum(pixels) / len(pixels)
    bits = "".join("1" if p >= avg else "0" for p in pixels)
    return int(bits, 2)


def _hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def _ensure_hash_table():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS image_hashes (
                animal_id TEXT PRIMARY KEY,
                phash     TEXT NOT NULL
            )
        """)


def register_image(animal_id: str, image_path: str):
    """Store hash for a newly registered animal image."""
    _ensure_hash_table()
    img  = Image.open(image_path).convert("RGB")
    h    = _ahash(img)
    with get_conn() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO image_hashes (animal_id, phash) VALUES (?,?)",
            (animal_id, str(h))
        )


def find_duplicates(image_path: str) -> list:
    """
    Check if an incoming image is a duplicate of any stored animal.
    Returns list of matching animal_ids with their hamming distance.
    """
    _ensure_hash_table()
    img      = Image.open(image_path).convert("RGB")
    new_hash = _ahash(img)
    matches  = []
    with get_conn() as conn:
        rows = conn.execute("SELECT animal_id, phash FROM image_hashes").fetchall()
    for row in rows:
        dist = _hamming(new_hash, int(row["phash"]))
        if dist <= THRESHOLD:
            matches.append({"animal_id": row["animal_id"], "distance": dist})
    matches.sort(key=lambda x: x["distance"])
    return matches
