
from typing import Annotated
import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from .. import crud, schemas, security
from ..database import get_db_conn

router = APIRouter(
    prefix="/users",
    tags=["Users"],
    dependencies=[Depends(security.get_current_user)],
)

@router.get("/me", response_model=schemas.ApiResponse[schemas.User])
async def read_users_me(current_user: Annotated[schemas.User, Depends(security.get_current_user)]):
    """Get current logged-in user's information."""
    return schemas.ApiResponse(data=current_user)

@router.put("/me", response_model=schemas.ApiResponse[schemas.User])
def update_user_me(
    user_update: schemas.UserUpdate,
    current_user: Annotated[schemas.UserInDB, Depends(security.get_current_user)],
    db: Annotated[sqlite3.Connection, Depends(get_db_conn)],
):
    """
    Update current user's username and/or telephone.
    """
    if not user_update.model_dump(exclude_unset=True):
        raise HTTPException(status_code=400, detail="No update data provided")

    updated_user = crud.update_user(db=db, user=current_user, updates=user_update)
    return schemas.ApiResponse(data=updated_user)
