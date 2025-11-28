#!/usr/bin/env python3
import sqlite3
import threading
from typing import Optional, Tuple


class DatabaseManager:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.conn = None
        self.lock = threading.RLock()
        self._initialize_database()

    def _initialize_database(self):
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        cursor = self.conn.cursor()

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

        self.conn.commit()

    def save_baseline(self, file_path: str, file_hash: str, signature: bytes):
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO file_baseline (file_path, hash, signature, updated_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            ''', (file_path, file_hash, signature))
            self.conn.commit()

    def get_baseline(self, file_path: str) -> Optional[Tuple[str, bytes]]:
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute('SELECT hash, signature FROM file_baseline WHERE file_path = ?', (file_path,))
            result = cursor.fetchone()
            return result if result else None

    def log_event(self, file_path: str, event_type: str, status: str,
                  hash_old: str = None, hash_new: str = None, message: str = None):
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute('''
                INSERT INTO integrity_log (file_path, event_type, hash_old, hash_new, status, message)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (file_path, event_type, hash_old, hash_new, status, message))
            self.conn.commit()

    def close(self):
        with self.lock:
            if self.conn:
                try:
                    self.conn.close()
                finally:
                    self.conn = None
