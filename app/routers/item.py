from typing import List

from fastapi import APIRouter, Depends, HTTPException

from .. import crud, schemas, security

router = APIRouter(
    prefix="/items",
    tags=["items"],
    dependencies=[
        Depends(security.get_current_user),
        Depends(security.api_key_header_security),
    ],
    responses={404: {"description": "Not found"}},
)


@router.get("/", response_model=schemas.ApiResponse[List[schemas.Item]])
def read_items():
    """
    Retrieve all items.
    """
    items = crud.get_items()
    return schemas.ApiResponse(data=items)


@router.get("/{item_id}", response_model=schemas.ApiResponse[schemas.Item])
def read_item(item_id: int):
    """
    Retrieve a single item by its ID.
    """
    db_item = crud.get_item(item_id=item_id)
    if db_item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return schemas.ApiResponse(data=db_item)


@router.post("/", response_model=schemas.ApiResponse[schemas.Item], status_code=201)
def create_item(item: schemas.ItemCreate):
    """
    Create a new item.
    """
    new_item = crud.create_item(item=item)
    return schemas.ApiResponse(data=new_item)