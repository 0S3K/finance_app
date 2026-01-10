# db.py
import os
import sqlite3
from pathlib import Path

APP_NAME = "FinanceApp"
DB_NAME = "finance.db"


def get_db_path() -> Path:
    """
    Caminho persistente (Windows):
    C:\\Users\\<user>\\AppData\\Roaming\\FinanceApp\\finance.db
    """
    appdata = os.getenv("APPDATA")
    if not appdata:
        # fallback raro (caso APPDATA não exista)
        appdata = str(Path.home() / "AppData" / "Roaming")

    base = Path(appdata) / APP_NAME
    base.mkdir(parents=True, exist_ok=True)
    return base / DB_NAME


def get_conn() -> sqlite3.Connection:
    """
    Retorna conexão SQLite apontando para o DB persistente em APPDATA.
    """
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _table_exists(conn: sqlite3.Connection, table: str) -> bool:
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
        (table,),
    ).fetchone()
    return row is not None


def _column_exists(conn: sqlite3.Connection, table: str, col: str) -> bool:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return any(r["name"] == col for r in rows)


def init_db() -> None:
    with get_conn() as conn:
        # users (modelo novo)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                is_admin INTEGER NOT NULL DEFAULT 0,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );
        """)

        # migração: banco antigo pode não ter is_admin / is_active
        if _table_exists(conn, "users"):
            if not _column_exists(conn, "users", "is_admin"):
                conn.execute("ALTER TABLE users ADD COLUMN is_admin INTEGER NOT NULL DEFAULT 0;")
            if not _column_exists(conn, "users", "is_active"):
                conn.execute("ALTER TABLE users ADD COLUMN is_active INTEGER NOT NULL DEFAULT 1;")

        # settings por usuário
        conn.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                user_id INTEGER NOT NULL,
                key TEXT NOT NULL,
                value TEXT NOT NULL,
                PRIMARY KEY(user_id, key),
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );
        """)

        # accounts por usuário
        conn.execute("""
            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                type TEXT NOT NULL DEFAULT 'CARTEIRA',
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                UNIQUE(user_id, name),
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );
        """)

        # categories por usuário
        conn.execute("""
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                kind TEXT NOT NULL DEFAULT 'EXPENSE',
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                UNIQUE(user_id, name),
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );
        """)

        # transactions por usuário
        conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                t_date TEXT NOT NULL,
                t_type TEXT NOT NULL,
                amount_cents INTEGER NOT NULL,
                category_id INTEGER,
                account_id INTEGER,
                note TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY(category_id) REFERENCES categories(id) ON DELETE SET NULL,
                FOREIGN KEY(account_id) REFERENCES accounts(id) ON DELETE SET NULL
            );
        """)


def get_setting(user_id: int, key: str, default: str) -> str:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT value FROM settings WHERE user_id=? AND key=?",
            (user_id, key),
        ).fetchone()
        return row["value"] if row else default


def set_setting(user_id: int, key: str, value: str) -> None:
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO settings(user_id, key, value) VALUES(?, ?, ?)
            ON CONFLICT(user_id, key) DO UPDATE SET value=excluded.value
        """, (user_id, key, value))