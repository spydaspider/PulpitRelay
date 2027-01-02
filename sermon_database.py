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
def save_notes(sermon_id, notes):
    init_db()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("""
            INSERT INTO sermon_notes
            (sermon_id, summary, key_points, memory_verses)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(sermon_id) DO NOTHING
        """, (
            sermon_id,
            notes["summary"],
            json.dumps(notes["key_points"]),
            json.dumps(notes["memory_verses"])
        ))


def get_notes(sermon_id):
    init_db()

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT * FROM sermon_notes WHERE sermon_id = ?",
            (sermon_id,)
        ).fetchone()

        if row is None:
            return None

        notes = dict(row)
        notes["key_points"] = json.loads(notes["key_points"])
        notes["memory_verses"] = json.loads(notes["memory_verses"])
        notes["reviewed"] = bool(notes["reviewed"])

        return notes

def update_notes(sermon_id, summary, key_points, reviewed):
    init_db()

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute("""
            UPDATE sermon_notes
            SET summary = ?,
                key_points = ?,
                reviewed = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE sermon_id = ?
        """, (
            summary,
            json.dumps(key_points),
            int(reviewed),
            sermon_id
        ))

        return cursor.rowcount > 0

def list_approved_sermons():
    init_db()

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            SELECT s.id, s.title, s.created_at,
                   n.summary, n.key_points, n.memory_verses
            FROM sermons AS s
            JOIN sermon_notes AS n ON s.id = n.sermon_id
            WHERE n.reviewed = 1
            ORDER BY s.created_at DESC
        """).fetchall()

        sermons = []

        for row in rows:
            sermon = dict(row)
            sermon["key_points"] = json.loads(sermon["key_points"])
            sermon["memory_verses"] = json.loads(sermon["memory_verses"])
            sermons.append(sermon)

        return sermons


if __name__ == "__main__":
    init_db()
    print("Sermon database ready")