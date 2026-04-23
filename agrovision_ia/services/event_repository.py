import os
import sqlite3
from datetime import datetime

from services.config import settings


def init_db():
    conn = sqlite3.connect(settings.db_path)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS events (
            id TEXT PRIMARY KEY,
            event_time TEXT,
            label TEXT,
            confidence REAL,
            image_path TEXT
        )
    """
    )
    conn.commit()
    conn.close()


def save_event(event_id: str, label: str, confidence: float, image_path: str):
    conn = sqlite3.connect(settings.db_path)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO events (id, event_time, label, confidence, image_path)
        VALUES (?, ?, ?, ?, ?)
    """,
        (
            event_id,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            label,
            confidence,
            image_path,
        ),
    )
    conn.commit()
    conn.close()


def list_events(limit: int = 50):
    conn = sqlite3.connect(settings.db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, event_time, label, confidence, image_path
        FROM events
        ORDER BY event_time DESC
        LIMIT ?
    """,
        (limit,),
    )
    rows = cur.fetchall()
    conn.close()

    return [
        {
            "id": row[0],
            "event_time": row[1],
            "label": row[2],
            "confidence": row[3],
            "image_path": row[4],
        }
        for row in rows
    ]


def count_events() -> int:
    conn = sqlite3.connect(settings.db_path)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM events")
    total = cur.fetchone()[0]
    conn.close()
    return int(total)


def list_capture_paths(limit: int = 12) -> list[str]:
    if not os.path.isdir(settings.captures_dir):
        return []

    valid_extensions = {".jpg", ".jpeg", ".png", ".webp"}
    filenames = [
        name
        for name in os.listdir(settings.captures_dir)
        if os.path.splitext(name)[1].lower() in valid_extensions
    ]
    filenames.sort(reverse=True)

    return [
        f"/static/captures/{filename}"
        for filename in filenames[:limit]
    ]
