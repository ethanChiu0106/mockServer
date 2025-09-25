import re
import sqlite3
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, status, Request

from .. import crud, schemas, security
from .. import error_codes as errors
from ..database import get_db_conn

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=schemas.ApiResponse[schemas.User],
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    user_data: schemas.UserCreate,
    db: Annotated[sqlite3.Connection, Depends(get_db_conn)],
):
    """Register a new user with account and password."""
    if not re.match(security.ACCOUNT_PATTERN, user_data.account):
        raise errors.auth.INVALID_ACCOUNT_FORMAT.get_http_exception(
            status.HTTP_400_BAD_REQUEST
        )

    if not re.match(security.PASSWORD_PATTERN, user_data.password):
        raise errors.auth.INVALID_PASSWORD_FORMAT.get_http_exception(
            status.HTTP_400_BAD_REQUEST
        )

    db_user = crud.get_user_by_account(db, account=user_data.account)
    if db_user:
        raise errors.auth.ACCOUNT_ALREADY_REGISTERED.get_http_exception(
            status.HTTP_400_BAD_REQUEST
        )

    user_create = schemas.UserCreate(
        account=user_data.account, password=user_data.password
    )
    new_user = crud.create_user(db, user=user_create)
    return schemas.ApiResponse(data=new_user)


@router.post("/login", response_model=schemas.ApiResponse[schemas.TokenWithPlayerInfo])
def login(
    request: Request, # Add request to get app state
    user_credentials: schemas.UserCreate,
    db: Annotated[sqlite3.Connection, Depends(get_db_conn)],
):
    """Authenticate user and return a token with player info."""
    user = crud.get_user_by_account(db, account=user_credentials.account)
    if not user:
        raise errors.auth.ACCOUNT_NOT_FOUND.get_http_exception(status.HTTP_400_BAD_REQUEST)
    if not security.verify_password(user_credentials.password, user.hashed_password):
        raise errors.auth.INCORRECT_PASSWORD.get_http_exception(status.HTTP_400_BAD_REQUEST)

    access_token_expires = timedelta(minutes=security.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = security.create_access_token(
        data={"sub": user.account}, expires_delta=access_token_expires
    )

    # Use the request object to build the ws_url dynamically
    ws_scheme = "ws" if request.url.scheme == "http" else "wss"
    ws_url = f"{ws_scheme}://{request.url.netloc}/ws/{access_token}"

    player_info = schemas.PlayerInfo(username=user.username, telephone=user.telephone)

    token_data = schemas.TokenWithPlayerInfo(
        access_token=access_token,
        ws_url=ws_url,
        player_info=player_info,
    )
    return schemas.ApiResponse(data=token_data)
