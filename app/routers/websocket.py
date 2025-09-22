import logging
import re
import sqlite3
from datetime import datetime
from typing import Awaitable, Callable

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status
from jose import JWTError, jwt

from .. import crud, schemas, security
from .. import error_codes as errors
from ..websocket_helpers import (
    C2SPlayerFlow,
    OpCode,
    create_ws_response,
    unpack_message,
)

router = APIRouter()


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
            error_code=errors.WEBSOCKET_NEW_NAME_NOT_PROVIDED.code,
            error_msg=errors.WEBSOCKET_NEW_NAME_NOT_PROVIDED.message,
        )

    # Validate username format
    if not re.match(security.USERNAME_PATTERN, new_name):
        return create_ws_response(
            op_code=OpCode.S2CPlayerFlow,
            sub_code=sub_code,
            success=False,
            error_code=errors.INVALID_USERNAME_FORMAT.code,
            error_msg=errors.INVALID_USERNAME_FORMAT.message,
        )

    update_schema = schemas.UserUpdate(username=new_name)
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
            error_code=errors.WEBSOCKET_USER_NOT_FOUND.code,
            error_msg=errors.WEBSOCKET_USER_NOT_FOUND.message,
        )

    handler = PLAYER_FLOW_HANDLERS.get(sub_code)
    if handler:
        return await handler(db, user, sub_code, message)
    else:
        return create_ws_response(
            op_code=OpCode.S2CPlayerFlow,
            sub_code=sub_code,
            success=False,
            error_code=errors.WEBSOCKET_UNSUPPORTED_SUBCODE.code,
            error_msg=f'{errors.WEBSOCKET_UNSUPPORTED_SUBCODE.message}: {sub_code}',
        )


@router.websocket('/ws/{token}')
async def websocket_endpoint(websocket: WebSocket, token: str):
    """
    WebSocket 連線端點。
    - 驗證來自 URL 的 JWT token。
    - 如果有效，則接受連線。
    - 處理來自客戶端的訊息並回傳標準化後的回應。
    """
    # Get the shared database connection from the application state
    db: sqlite3.Connection = websocket.app.state.db

    try:
        payload = jwt.decode(token, security.SECRET_KEY, algorithms=[security.ALGORITHM])
        account: str = payload.get('sub')
        if account is None:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
    except JWTError:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await websocket.accept()
    logging.info(f"Client with account '{account}' connected.")

    # On successful connection, verify the user exists and send a confirmation.
    user = crud.get_user_by_account(db, account)
    if not user:
        # If the user from the token is not in the DB, send an error and close
        logging.warning(f"User '{account}' from token not found in database.")
        error_response = create_ws_response(
            op_code=OpCode.S2CPlayerFlow,
            sub_code=0,
            success=False,
            error_code=errors.WEBSOCKET_USER_FROM_TOKEN_NOT_FOUND.code,
            error_msg=errors.WEBSOCKET_USER_FROM_TOKEN_NOT_FOUND.message,
        )
        await websocket.send_bytes(error_response)
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    else:
        # Send a simple "connected" message
        logging.info(f'User {account} authenticated. Sending connection success message.')
        connected_message = create_ws_response(
            op_code=OpCode.S2CPlayerFlow,  # Using a general flow
            sub_code=0,  # 0 for system-level notifications like 'connected'
            data={'message': 'Connection successful'},
        )
        await websocket.send_bytes(connected_message)

    # Start listening for client messages
    try:
        while True:
            payload = await websocket.receive_bytes()
            try:
                message = unpack_message(payload)
                logging.info(f'Received: {message}')

                op_code_val = message.get('op_code')
                response_bytes = None

                if op_code_val == OpCode.C2SPing.value:
                    # Handle Ping, return Pong
                    logging.info('Sending Pong')
                    response_bytes = create_ws_response(
                        op_code=OpCode.S2CPong,
                        data={'t': datetime.now().isoformat()},
                    )

                elif op_code_val == OpCode.C2SPlayerFlow.value:
                    # Pass the db connection to the handler
                    response_bytes = await handle_player_flow(db, account, message)

                else:
                    # Handle unsupported opcodes
                    logging.warning(f'Unsupported OpCode: {op_code_val}')
                    response_bytes = create_ws_response(
                        op_code=OpCode.S2CPlayerFlow,
                        sub_code=0,
                        success=False,
                        error_code=errors.WEBSOCKET_UNSUPPORTED_OPCODE.code,
                        error_msg=f'{errors.WEBSOCKET_UNSUPPORTED_OPCODE.message}: {op_code_val}',
                    )

                if response_bytes:
                    await websocket.send_bytes(response_bytes)

            except Exception as e:
                logging.error(f'Error processing message: {e}', exc_info=True)
                error_response = create_ws_response(
                    op_code=OpCode.S2CPlayerFlow,
                    sub_code=0,
                    success=False,
                    error_code=errors.WEBSOCKET_INTERNAL_SERVER_ERROR.code,
                    error_msg=str(e),
                )
                await websocket.send_bytes(error_response)

    except WebSocketDisconnect:
        logging.info(f"Client with account '{account}' disconnected")
