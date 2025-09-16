import re
import sqlite3
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from .. import crud, schemas, security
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
    account_pattern = r"^[a-zA-Z0-9]{5,20}$"
    if not re.match(account_pattern, user_data.account):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error_code": 2001,
                "message": "Invalid account format. Must be 5-20 alphanumeric characters.",
            },
        )

    db_user = crud.get_user_by_account(db, account=user_data.account)
    if db_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error_code": 2000, "message": "Account already registered"},
        )

    user_create = schemas.UserCreate(
        account=user_data.account, password=user_data.password
    )
    new_user = crud.create_user(db, user=user_create)
    return schemas.ApiResponse(data=new_user)


@router.post("/login", response_model=schemas.ApiResponse[schemas.TokenWithPlayerInfo])
def login(
    user_credentials: schemas.UserCreate,
    db: Annotated[sqlite3.Connection, Depends(get_db_conn)],
):
    """Authenticate user and return a token with player info."""
    user = crud.get_user_by_account(db, account=user_credentials.account)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error_code": 2002, "message": "Account not found"},
        )
    if not security.verify_password(user_credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error_code": 2003, "message": "Incorrect password"},
        )

    access_token_expires = timedelta(minutes=security.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = security.create_access_token(
        data={"sub": user.account}, expires_delta=access_token_expires
    )

    ws_url = f"ws://localhost:8000/ws/{access_token}"

    player_info = schemas.PlayerInfo(username=user.username, telephone=user.telephone)

    token_data = schemas.TokenWithPlayerInfo(
        access_token=access_token,
        websocket_url=ws_url,
        player_info=player_info,
    )
    return schemas.ApiResponse(data=token_data)
