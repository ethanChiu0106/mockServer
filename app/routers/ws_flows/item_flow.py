import logging
import sqlite3
from typing import Awaitable, Callable

from ... import crud, schemas
from ... import error_codes as errors
from ...websocket_helpers import C2SItemFlow, OpCode, create_ws_response


# --- Item Flow Handlers ---


async def _handle_get_all_items(
    db: sqlite3.Connection, user: schemas.UserInDB, sub_code: int, message: dict
) -> bytes:
    """Handles the GetAllItems sub-code."""
    logging.info(f"Handling GetAllItems for {user.account}")
    items = crud.get_items(db)
    # Pydantic models need to be converted to dicts for JSON serialization in the WS response.
    items_data = [item.model_dump() for item in items]
    return create_ws_response(op_code=OpCode.S2CItemFlow, sub_code=sub_code, data=items_data)


async def _handle_get_item_by_id(
    db: sqlite3.Connection, user: schemas.UserInDB, sub_code: int, message: dict
) -> bytes:
    """Handles the GetItemById sub-code."""
    item_id = message.get("data", {}).get("item_id")
    logging.info(f"Handling GetItemById for {user.account} with item_id {item_id}")

    if item_id is None:
        return create_ws_response(
            op_code=OpCode.S2CItemFlow,
            sub_code=sub_code,
            success=False,
            error_code=errors.websocket.item.ID_NOT_PROVIDED.code,
            error_msg=errors.websocket.item.ID_NOT_PROVIDED.message,
        )

    db_item = crud.get_item(db, item_id=item_id)
    if db_item is None:
        return create_ws_response(
            op_code=OpCode.S2CItemFlow,
            sub_code=sub_code,
            success=False,
            error_code=errors.websocket.item.NOT_FOUND.code,
            error_msg=errors.websocket.item.NOT_FOUND.message,
        )

    return create_ws_response(op_code=OpCode.S2CItemFlow, sub_code=sub_code, data=db_item.model_dump())


async def _handle_create_item(
    db: sqlite3.Connection, user: schemas.UserInDB, sub_code: int, message: dict
) -> bytes:
    """Handles the CreateItem sub-code."""
    item_data = message.get("data")
    logging.info(f"Handling CreateItem for {user.account} with data {item_data}")

    if not item_data:
        return create_ws_response(
            op_code=OpCode.S2CItemFlow,
            sub_code=sub_code,
            success=False,
            error_code=errors.websocket.item.DATA_NOT_PROVIDED.code,
            error_msg=errors.websocket.item.DATA_NOT_PROVIDED.message,
        )

    try:
        item_create = schemas.ItemCreate(**item_data)
    except Exception:
        return create_ws_response(
            op_code=OpCode.S2CItemFlow,
            sub_code=sub_code,
            success=False,
            error_code=errors.websocket.item.INVALID_DATA.code,
            error_msg=errors.websocket.item.INVALID_DATA.message,
        )

    new_item = crud.create_item(db, item=item_create)
    return create_ws_response(op_code=OpCode.S2CItemFlow, sub_code=sub_code, data=new_item.model_dump())


# --- Dispatch Table ---

ITEM_FLOW_HANDLERS: dict[int, Callable[[sqlite3.Connection, schemas.UserInDB, int, dict], Awaitable[bytes]]] = {
    C2SItemFlow.GetAllItems.value: _handle_get_all_items,
    C2SItemFlow.GetItemById.value: _handle_get_item_by_id,
    C2SItemFlow.CreateItem.value: _handle_create_item,
}


async def handle_item_flow(db: sqlite3.Connection, account: str, message: dict) -> bytes:
    """處理 C2SItemFlow 的業務邏輯並回傳打包好的二進位回應。"""
    sub_code = message.get("sub_code")

    user = crud.get_user_by_account(db, account)
    if not user:
        # Although user is not directly related to item, we still need to make sure the request is from a valid user.
        return create_ws_response(
            op_code=OpCode.S2CItemFlow,
            sub_code=sub_code,
            success=False,
            error_code=errors.websocket.USER_NOT_FOUND.code,
            error_msg=errors.websocket.USER_NOT_FOUND.message,
        )

    handler = ITEM_FLOW_HANDLERS.get(sub_code)
    if handler:
        return await handler(db, user, sub_code, message)
    else:
        return create_ws_response(
            op_code=OpCode.S2CItemFlow,
            sub_code=sub_code,
            success=False,
            error_code=errors.websocket.UNSUPPORTED_SUBCODE.code,
            error_msg=f'{errors.websocket.UNSUPPORTED_SUBCODE.message}: {sub_code}',
        )
