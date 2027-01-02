import sqlite3
from pwdlib import PasswordHash
from sermon_database import DB_PATH

password_hash = PasswordHash.recommended()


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

    if len(password) > 128:
        return None

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        user = conn.execute(
            'SELECT * FROM users WHERE username = ?',
            (username.strip().lower(),)
        ).fetchone()

    if user is None:
        return None

    if not password_hash.verify(password, user['password_hash']):
        return None

    return {
        'id': user['id'],
        'username': user['username'],
        'role': user['role']
    }


if __name__ == '__main__':
    init_auth_db()
    print('Authentication database ready')