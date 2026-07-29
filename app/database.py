import sqlite3
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request

DATABASE_FILE = 'users.db'


def init_db():
    """Initialize the SQLite database and create tables if they don't exist."""
    with sqlite3.connect(DATABASE_FILE) as conn:
        cursor = conn.cursor()

        # Create users table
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

        # Create items table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT
            )
            """
        )

        # Check if items table is empty and insert initial data if it is
        cursor.execute('SELECT COUNT(*) FROM items')
        if cursor.fetchone()[0] == 0:
            initial_items = [
                ('Excalibur', 'The legendary sword of King Arthur.'),
                ('Health Potion', 'Restores 50 HP.'),
                ('Mana Potion', 'Restores 30 MP.'),
            ]
            cursor.executemany('INSERT INTO items (name, description) VALUES (?, ?)', initial_items)

        conn.commit()
    print('Database initialized.')


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager to initialize DB and manage a shared connection."""
    init_db()
    # Create a single, shared connection for the application's lifespan.
    db_conn = sqlite3.connect(DATABASE_FILE, check_same_thread=False)
    db_conn.row_factory = sqlite3.Row
    app.state.db = db_conn
    print('Database connection opened.')
    yield
    db_conn.close()
    print('Database connection closed.')


def get_db_conn(request: Request) -> sqlite3.Connection:
    """Dependency to get the shared database connection from app.state."""
    return request.app.state.db
