import sqlite3
import threading
from typing import Optional, Tuple, Any


_lock = threading.RLock()


def init_db(db_path: str):
    """Inicializuje databázu a vytvorí potrebné tabuľky, ak neexistujú."""
    with _lock:
        conn = sqlite3.connect(db_path, check_same_thread=False)
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS file_baseline (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_path TEXT UNIQUE NOT NULL,
                hash TEXT NOT NULL,
                signature BLOB NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS integrity_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_path TEXT NOT NULL,
                event_type TEXT NOT NULL,
                hash_old TEXT,
                hash_new TEXT,
                status TEXT NOT NULL,
                message TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        conn.commit()
    return conn


def save_baseline(conn, file_path: str, file_hash: str, signature: bytes):
    """Uloží alebo nahradí baseline pre súbor."""
    with _lock:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO file_baseline (file_path, hash, signature, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        ''', (file_path, file_hash, signature))
        conn.commit()


def load_baseline(conn, file_path: str) -> Optional[Tuple[str, bytes]]:
    """Načíta hash a podpis pre daný súbor."""
    with _lock:
        cursor = conn.cursor()
        cursor.execute('SELECT hash, signature FROM file_baseline WHERE file_path = ?', (file_path,))
        row = cursor.fetchone()
        return row if row else None


def log_event(
    conn,
    file_path: str,
    event_type: str,
    status: str,
    hash_old: str = None,
    hash_new: str = None,
    message: str = None
):
    """Zaloguje udalosť do integrity_log."""
    with _lock:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO integrity_log (file_path, event_type, hash_old, hash_new, status, message)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (file_path, event_type, hash_old, hash_new, status, message))
        conn.commit()


def close_db(conn: Any):
    """Bezpečne zatvorí databázové spojenie."""
    with _lock:
        try:
            conn.close()
        except Exception:
            pass
