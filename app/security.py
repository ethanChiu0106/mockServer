import os
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Annotated

from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader, OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext

from . import crud, schemas
from .database import get_db_conn

# --- Constants ---
ACCOUNT_PATTERN = r'^[a-zA-Z0-9]{5,20}$'
PASSWORD_PATTERN = r'^(?=.*[a-zA-Z])(?=.*[0-9])[a-zA-Z0-9]{7,20}$'
USERNAME_PATTERN = r'^[\u4e00-\u9fa5a-zA-Z0-9]{3,12}$'
TELEPHONE_PATTERN = r'^\+[1-9]\d{1,14}$'

# Load environment variables from .env file
load_dotenv()

# --- Configuration ---
SECRET_KEY = os.getenv('SECRET_KEY')
if SECRET_KEY is None:
    raise ValueError('SECRET_KEY not found in environment variables. Please set it in .env file.')
ALGORITHM = 'HS256'
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# --- Setup ---
pwd_context = CryptContext(schemes=['bcrypt'], deprecated='auto')
oauth2_scheme = OAuth2PasswordBearer(tokenUrl='/auth/login')
api_key_header_security = APIKeyHeader(
    name='Authorization', description='Enter Bearer token in the format: Bearer <token>', auto_error=False
)


# --- Password and Token Functions ---
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({'exp': expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


# --- Current User Dependency ---
async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)], db: Annotated[sqlite3.Connection, Depends(get_db_conn)]
) -> schemas.UserInDB:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail='Could not validate credentials',
        headers={'WWW-Authenticate': 'Bearer'},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        account: str = payload.get('sub')
        if account is None:
            raise credentials_exception
        token_data = schemas.TokenData(account=account)
    except JWTError:
        raise credentials_exception

    user = crud.get_user_by_account(db, account=token_data.account)
    if user is None:
        raise credentials_exception
    return user
