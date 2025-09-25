import re
import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, status

from .. import crud, schemas, security
from .. import error_codes as errors
from ..database import get_db_conn

router = APIRouter(
    prefix='/user',
    tags=['User'],
    dependencies=[Depends(security.get_current_user)],
)


@router.put(
    '/password',
    response_model=schemas.ApiResponse,
    dependencies=[Depends(security.api_key_header_security)],
)
def update_password(
    password_update: schemas.PasswordUpdate,
    current_user: Annotated[schemas.UserInDB, Depends(security.get_current_user)],
    db: Annotated[sqlite3.Connection, Depends(get_db_conn)],
):
    """Update current user's password."""
    # Verify old password
    if not security.verify_password(password_update.old_password, current_user.hashed_password):
        raise errors.auth.INCORRECT_PASSWORD.get_http_exception(status.HTTP_400_BAD_REQUEST)

    # Validate new password format
    if not re.match(security.PASSWORD_PATTERN, password_update.new_password):
        raise errors.auth.INVALID_PASSWORD_FORMAT.get_http_exception(status.HTTP_400_BAD_REQUEST)

    # Hash and update password
    new_hashed_password = security.get_password_hash(password_update.new_password)
    crud.update_user_password(db=db, user_id=current_user.id, hashed_password=new_hashed_password)

    return schemas.ApiResponse(message='Password updated successfully')
