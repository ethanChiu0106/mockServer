import sqlite3
from typing import List

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from .. import crud, error_codes, schemas, security
from ..database import get_db_conn

router = APIRouter(
    prefix='/items',
    tags=['items'],
    dependencies=[
        Depends(security.get_current_user),
        Depends(security.api_key_header_security),
    ],
    responses={404: {'description': 'Not found'}},
)


@router.get('/', response_model=schemas.ApiResponse[List[schemas.Item]])
def read_items(db: sqlite3.Connection = Depends(get_db_conn)):
    """
    Retrieve all items.
    """
    items = crud.get_items(db)
    return schemas.ApiResponse(data=items)


@router.get(
    '/{item_id}',
    response_model=schemas.ApiResponse[schemas.Item],
    responses={404: {'model': schemas.ErrorResponse, 'description': 'Item not found'}},
)
def read_item(item_id: int, db: sqlite3.Connection = Depends(get_db_conn)):
    """
    Retrieve a single item by its ID.
    """
    db_item = crud.get_item(db, item_id=item_id)
    if db_item is None:
        error = error_codes.websocket.item.NOT_FOUND
        return JSONResponse(status_code=404, content={'code': error.code, 'msg': error.message})
    return schemas.ApiResponse(data=db_item)


@router.post('/', response_model=schemas.ApiResponse[schemas.Item], status_code=201)
def create_item(item: schemas.ItemCreate, db: sqlite3.Connection = Depends(get_db_conn)):
    """
    Create a new item.
    """
    new_item = crud.create_item(db, item=item)
    return schemas.ApiResponse(data=new_item)
