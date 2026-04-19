"""
offline_sync.py — Offline queue and BPA sync
Records saved offline are queued in SQLite.
When internet is available, this module pushes them to the BPA server.
Simulates BPA endpoint if BPA_URL is not set.
"""
import json
import logging
import threading
import time
import urllib.request
import urllib.error
from database import get_unsynced, mark_synced

BPA_URL      = "https://bpa.example.gov.in/api/v1/animals"  # replace with real BPA endpoint
SYNC_INTERVAL = 60   # seconds between sync attempts
log = logging.getLogger(__name__)


def _is_online() -> bool:
    try:
        urllib.request.urlopen("https://www.google.com", timeout=3)
        return True
    except Exception:
        return False


def sync_once() -> dict:
    """Push all unsynced records to BPA. Returns sync summary."""
    if not _is_online():
        return {"status": "offline", "pushed": 0, "failed": 0}

    pending = get_unsynced()
    pushed = failed = 0
    for row in pending:
        try:
            payload = json.dumps(json.loads(row["payload"])).encode()
            req = urllib.request.Request(
                BPA_URL, data=payload,
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            urllib.request.urlopen(req, timeout=10)
            mark_synced(row["animal_id"])
            pushed += 1
        except Exception as e:
            log.warning(f"Sync failed for {row['animal_id']}: {e}")
            failed += 1

    return {"status": "online", "pushed": pushed, "failed": failed}


def start_background_sync():
    """Start a daemon thread that syncs every SYNC_INTERVAL seconds."""
    def _loop():
        while True:
            result = sync_once()
            if result["pushed"]:
                log.info(f"BPA sync: pushed {result['pushed']} records")
            time.sleep(SYNC_INTERVAL)

    t = threading.Thread(target=_loop, daemon=True)
    t.start()
