import sqlite3
import secrets
import hashlib
import time

from pwdlib import PasswordHash
from sermon_database import DB_PATH

password_hash = PasswordHash.recommended()
DUMMY_HASH = password_hash.hash(secrets.token_urlsafe(32))
SESSION_SECONDS = 8 * 60 * 60


def init_auth_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('operator', 'member')),
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)


def create_user(username, password, role):
    init_auth_db()
    username = username.strip().lower()

    if not username or len(username) > 100:
        raise ValueError('Invalid username')

    if not 12 <= len(password) <= 128:
        raise ValueError('Password must be 12–128 characters')

    if role not in ('operator', 'member'):
        raise ValueError('Invalid role')

    hashed = password_hash.hash(password)

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute("""
            INSERT INTO users (username, password_hash, role)
            VALUES (?, ?, ?)
        """, (username, hashed, role))

        return cursor.lastrowid


def authenticate_user(username, password):
    init_auth_db()

    if len(password) > 128 or len(username) > 100:
        return None

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        user = conn.execute(
            'SELECT * FROM users WHERE username = ?',
            (username.strip().lower(),)
        ).fetchone()

    hashed = user['password_hash'] if user else DUMMY_HASH
    valid = password_hash.verify(password, hashed)

    if not user or not valid:
        return None

    return {
        'id': user['id'],
        'username': user['username'],
        'role': user['role']
    }


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(user_id):
    init_auth_db()
    token = secrets.token_urlsafe(32)
    expires_at = int(time.time()) + SESSION_SECONDS

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute('PRAGMA foreign_keys = ON')
        conn.execute(
            'DELETE FROM sessions WHERE expires_at <= ?',
            (int(time.time()),)
        )
        conn.execute("""
            INSERT INTO sessions (token_hash, user_id, expires_at)
            VALUES (?, ?, ?)
        """, (hash_token(token), user_id, expires_at))

    return token


def get_session_user(token):
    if not token:
        return None

    init_auth_db()

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        user = conn.execute("""
            SELECT u.id, u.username, u.role
            FROM users u
            JOIN sessions s ON s.user_id = u.id
            WHERE s.token_hash = ? AND s.expires_at > ?
        """, (hash_token(token), int(time.time()))).fetchone()

    return dict(user) if user else None


def delete_session(token):
    if not token:
        return

    init_auth_db()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            'DELETE FROM sessions WHERE token_hash = ?',
            (hash_token(token),)
        )


if __name__ == '__main__':
    init_auth_db()
    print('Authentication database ready')