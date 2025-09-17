
import sqlite3
from contextlib import asynccontextmanager
from fastapi import FastAPI

DATABASE_FILE = "users.db"

def init_db():
    """Initialize the SQLite database and create the users table if it doesn't exist."""
    conn = sqlite3.connect(DATABASE_FILE, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    # Drop the table if it exists to ensure a clean slate on each startup
    cursor.execute("DROP TABLE IF EXISTS users")
    # Create table with the new schema
    cursor.execute(
        """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            account TEXT UNIQUE NOT NULL CHECK(length(account) <= 20),
            hashed_password TEXT NOT NULL,
            username TEXT NOT NULL,
            telephone TEXT
        )
        """
    )
    conn.commit()
    conn.close()
    print("Database initialized.")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager to initialize DB on startup."""
    init_db()
    yield

def get_db_conn():
    """Dependency to get a database connection."""
    conn = sqlite3.connect(DATABASE_FILE, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()
