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

def list_sermons():
    init_db()

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sermon_notes (
                sermon_id INTEGER PRIMARY KEY,
                summary TEXT NOT NULL,
                key_points TEXT NOT NULL,
                memory_verses TEXT NOT NULL,
                reviewed INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (sermon_id) REFERENCES sermons(id)
            )
        """)
        rows = conn.execute("""
            SELECT id, title, created_at
            FROM sermons
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def get_sermon(sermon_id):
    init_db()

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        row = conn.execute(
            "SELECT * FROM sermons WHERE id = ?",
            (sermon_id,)
        ).fetchone()

        if row is None:
            return None

        sermon = dict(row)
        sermon["scripture_references"] = json.loads(
            sermon["scripture_references"]
        )

        return sermon


if __name__ == "__main__":
    init_db()
    print("Sermon database ready")