import sqlite3
import json
from pathlib import Path

DB_PATH = Path(__file__).with_name("pulpitrelay.db")


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sermons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                transcript TEXT NOT NULL,
                scripture_references TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)


def save_sermon(title, transcript, references):
    init_db()

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute("""
            INSERT INTO sermons (
                title, transcript, scripture_references
            )
            VALUES (?, ?, ?)
        """, (title, transcript, json.dumps(references)))

        return cursor.lastrowid


if __name__ == "__main__":
    init_db()
    print("Sermon database ready")