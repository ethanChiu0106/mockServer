import logging
import re
import sqlite3
from typing import Awaitable, Callable

from ... import crud, schemas, security
from ... import error_codes as errors
from ...websocket_helpers import C2SPlayerFlow, OpCode, create_ws_response


# --- Player Flow Handlers ---


async def _handle_get_player_info(
    db: sqlite3.Connection, user: schemas.UserInDB, sub_code: int, message: dict
) -> bytes:
    """Handles the GetPlayerInfo sub-code."""
    logging.info(f'Handling GetPlayerInfo for {user.account}')
    player_data = {
        'username': user.username,
        'telephone': user.telephone,
    }
    return create_ws_response(op_code=OpCode.S2CPlayerFlow, sub_code=sub_code, data=player_data)


async def _handle_update_name(db: sqlite3.Connection, user: schemas.UserInDB, sub_code: int, message: dict) -> bytes:
    """Handles the UpdateName sub-code."""
    new_name = message.get('data', {}).get('name')
    logging.info(f"Handling UpdateName for {user.account} to '{new_name}'")

    if not new_name or not isinstance(new_name, str):
        return create_ws_response(
            op_code=OpCode.S2CPlayerFlow,
            sub_code=sub_code,
            success=False,
            error_code=errors.websocket.player.NEW_NAME_NOT_PROVIDED.code,
            error_msg=errors.websocket.player.NEW_NAME_NOT_PROVIDED.message,
        )

    # Validate username format
    if not re.match(security.USERNAME_PATTERN, new_name):
        return create_ws_response(
            op_code=OpCode.S2CPlayerFlow,
            sub_code=sub_code,
            success=False,
            error_code=errors.websocket.player.INVALID_USERNAME_FORMAT.code,
            error_msg=errors.websocket.player.INVALID_USERNAME_FORMAT.message,
        )

    update_schema = schemas.UserUpdate(username=new_name)
    updated_user = crud.update_user(db, user, update_schema)
    updated_data = {
        'username': updated_user.username,
        'telephone': updated_user.telephone,
    }
    return create_ws_response(op_code=OpCode.S2CPlayerFlow, sub_code=sub_code, data=updated_data)


async def _handle_bind_phone(db: sqlite3.Connection, user: schemas.UserInDB, sub_code: int, message: dict) -> bytes:
    """Handles the BindPhone sub-code."""
    phone = message.get('data', {}).get('telephone')
    logging.info(f"Handling BindPhone for {user.account} to '{phone}'")

    if not phone or not isinstance(phone, str):
        return create_ws_response(
            op_code=OpCode.S2CPlayerFlow,
            sub_code=sub_code,
            success=False,
            error_code=errors.websocket.player.TELEPHONE_NOT_PROVIDED.code,
            error_msg=errors.websocket.player.TELEPHONE_NOT_PROVIDED.message,
        )

    # Validate telephone format
    if not re.match(security.TELEPHONE_PATTERN, phone):
        return create_ws_response(
            op_code=OpCode.S2CPlayerFlow,
            sub_code=sub_code,
            success=False,
            error_code=errors.websocket.player.INVALID_TELEPHONE_FORMAT.code,
            error_msg=errors.websocket.player.INVALID_TELEPHONE_FORMAT.message,
        )

    # Check if telephone is already registered by another user
    existing_user = crud.get_user_by_telephone(db, phone)
    if existing_user and existing_user.account != user.account:
        return create_ws_response(
            op_code=OpCode.S2CPlayerFlow,
            sub_code=sub_code,
            success=False,
            error_code=errors.websocket.player.TELEPHONE_ALREADY_REGISTERED.code,
            error_msg=errors.websocket.player.TELEPHONE_ALREADY_REGISTERED.message,
        )

    update_schema = schemas.UserUpdate(telephone=phone)
    updated_user = crud.update_user(db, user, update_schema)
    updated_data = {
        'username': updated_user.username,
        'telephone': updated_user.telephone,
    }
    return create_ws_response(op_code=OpCode.S2CPlayerFlow, sub_code=sub_code, data=updated_data)


# --- Dispatch Table ---

PLAYER_FLOW_HANDLERS: dict[int, Callable[[sqlite3.Connection, schemas.UserInDB, int, dict], Awaitable[bytes]]] = {
    C2SPlayerFlow.GetPlayerInfo.value: _handle_get_player_info,
    C2SPlayerFlow.UpdateName.value: _handle_update_name,
    C2SPlayerFlow.BindPhone.value: _handle_bind_phone,
}


async def handle_player_flow(db: sqlite3.Connection, account: str, message: dict) -> bytes:
    """處理 C2SPlayerFlow 的業務邏輯並回傳打包好的二進位回應。"""
    sub_code = message.get('sub_code')

    user = crud.get_user_by_account(db, account)
    if not user:
        return create_ws_response(
            op_code=OpCode.S2CPlayerFlow,
            sub_code=sub_code,
            success=False,
            error_code=errors.websocket.USER_NOT_FOUND.code,
            error_msg=errors.websocket.USER_NOT_FOUND.message,
        )

    handler = PLAYER_FLOW_HANDLERS.get(sub_code)
    if handler:
        return await handler(db, user, sub_code, message)
    else:
        return create_ws_response(
            op_code=OpCode.S2CPlayerFlow,
            sub_code=sub_code,
            success=False,
            error_code=errors.websocket.UNSUPPORTED_SUBCODE.code,
            error_msg=f'{errors.websocket.UNSUPPORTED_SUBCODE.message}: {sub_code}',
        )

