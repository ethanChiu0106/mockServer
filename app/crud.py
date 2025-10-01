import sqlite3

from . import schemas, security, utils

# --- User CRUD ---


def get_user_by_account(db: sqlite3.Connection, account: str) -> schemas.UserInDB | None:
    """Fetch a single user by their account name."""
    cursor = db.cursor()
    cursor.execute('SELECT * FROM users WHERE account = ?', (account,))
    user_row = cursor.fetchone()
    if user_row:
        return schemas.UserInDB.model_validate(dict(user_row))
    return None


def get_user_by_telephone(db: sqlite3.Connection, telephone: str) -> schemas.UserInDB | None:
    """Fetch a single user by their telephone number."""
    cursor = db.cursor()
    cursor.execute('SELECT * FROM users WHERE telephone = ?', (telephone,))
    user_row = cursor.fetchone()
    if user_row:
        return schemas.UserInDB.model_validate(dict(user_row))
    return None


def create_user(db: sqlite3.Connection, user: schemas.UserCreate) -> schemas.UserInDB:
    """Create a new user in the database."""
    hashed_password = security.get_password_hash(user.password)
    random_username = utils.generate_random_username()

    cursor = db.cursor()
    cursor.execute(
        'INSERT INTO users (account, hashed_password, username) VALUES (?, ?, ?)',
        (user.account, hashed_password, random_username),
    )
    db.commit()

    # Get the newly created user's ID
    new_user_id = cursor.lastrowid

    # Fetch the newly created user data to return it
    cursor.execute('SELECT * FROM users WHERE id = ?', (new_user_id,))
    new_user_row = cursor.fetchone()
    return schemas.UserInDB.model_validate(dict(new_user_row))


def update_user(db: sqlite3.Connection, user: schemas.UserInDB, updates: schemas.UserUpdate) -> schemas.UserInDB:
    """Update a user's username and/or telephone in the database."""

    update_data = updates.model_dump(exclude_unset=True)
    if not update_data:
        return user  # Nothing to update

    # Dynamically build the SET part of the SQL query
    set_clause = ', '.join([f'{key} = ?' for key in update_data.keys()])
    values = list(update_data.values()) + [user.id]

    query = f'UPDATE users SET {set_clause} WHERE id = ?'

    cursor = db.cursor()
    cursor.execute(query, tuple(values))
    db.commit()

    # Fetch and return the updated user
    cursor.execute('SELECT * FROM users WHERE id = ?', (user.id,))
    updated_user_row = cursor.fetchone()
    return schemas.UserInDB.model_validate(dict(updated_user_row))


def update_user_password(db: sqlite3.Connection, user_id: int, hashed_password: str):
    """Update a user's password in the database."""
    cursor = db.cursor()
    cursor.execute(
        'UPDATE users SET hashed_password = ? WHERE id = ?',
        (hashed_password, user_id),
    )
    db.commit()


# --- Item CRUD ---


def get_items(db: sqlite3.Connection) -> list[schemas.Item]:
    """Retrieve all items from the database."""
    cursor = db.cursor()
    cursor.execute('SELECT * FROM items')
    items = cursor.fetchall()
    return [schemas.Item.model_validate(dict(item)) for item in items]


def get_item(db: sqlite3.Connection, item_id: int) -> schemas.Item | None:
    """Retrieve a single item by its ID from the database."""
    cursor = db.cursor()
    cursor.execute('SELECT * FROM items WHERE id = ?', (item_id,))
    item_row = cursor.fetchone()
    if item_row:
        return schemas.Item.model_validate(dict(item_row))
    return None


def create_item(db: sqlite3.Connection, item: schemas.ItemCreate) -> schemas.Item:
    """Creates a new item in the database."""
    cursor = db.cursor()
    cursor.execute('INSERT INTO items (name, description) VALUES (?, ?)', (item.name, item.description))
    db.commit()
    new_id = cursor.lastrowid
    return schemas.Item(id=new_id, **item.model_dump())
