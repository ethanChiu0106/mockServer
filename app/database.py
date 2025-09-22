
import sqlite3
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request

DATABASE_FILE = "users.db"

def init_db():
    """Initialize the SQLite database and create the users table if it doesn't exist."""
    # This connection is temporary, only for initialization.
    with sqlite3.connect(DATABASE_FILE) as conn:
        cursor = conn.cursor()
        # Create table only if it doesn't exist.
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                account TEXT UNIQUE NOT NULL CHECK(length(account) <= 20),
                hashed_password TEXT NOT NULL,
                username TEXT NOT NULL,
                telephone TEXT
            )
            """
        )
        conn.commit()
    print("Database initialized.")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager to initialize DB and manage a shared connection."""
    init_db()
    # Create a single, shared connection for the application's lifespan.
    db_conn = sqlite3.connect(DATABASE_FILE, check_same_thread=False)
    db_conn.row_factory = sqlite3.Row
    app.state.db = db_conn
    print("Database connection opened.")
    yield
    db_conn.close()
    print("Database connection closed.")

def get_db_conn(request: Request) -> sqlite3.Connection:
    """Dependency to get the shared database connection from app.state."""
    return request.app.state.db
