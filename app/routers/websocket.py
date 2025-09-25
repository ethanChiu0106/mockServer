import logging
import sqlite3
from datetime import datetime
from typing import Awaitable, Callable

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status
from jose import JWTError, jwt

from .. import crud, security
from .. import error_codes as errors
from ..websocket_helpers import OpCode, create_ws_response, unpack_message
from .ws_flows.item_flow import handle_item_flow
from .ws_flows.player_flow import handle_player_flow

router = APIRouter()


# --- OpCode Handlers ---


async def handle_ping(db: sqlite3.Connection, account: str, message: dict) -> bytes:
    """Handles Ping and returns Pong."""
    logging.info('Sending Pong')
    return create_ws_response(
        op_code=OpCode.S2CPong,
        data={'t': datetime.now().isoformat()},
    )


# Using a dispatch table for op_codes
OPCODE_HANDLERS: dict[int, Callable[[sqlite3.Connection, str, dict], Awaitable[bytes]]] = {
    OpCode.C2SPing.value: handle_ping,
    OpCode.C2SPlayerFlow.value: handle_player_flow,
    OpCode.C2SItemFlow.value: handle_item_flow,
}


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
            error_code=errors.websocket.USER_FROM_TOKEN_NOT_FOUND.code,
            error_msg=errors.websocket.USER_FROM_TOKEN_NOT_FOUND.message,
        )
        await websocket.send_bytes(error_response)
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    else:
        # Send player info on successful connection
        logging.info(f'User {account} authenticated. Sending player info.')
        player_data = {
            'username': user.username,
            'telephone': user.telephone,
        }
        connected_message = create_ws_response(
            op_code=OpCode.S2CPlayerFlow,
            sub_code=0,  # 0 for system-level notifications like 'connected'
            data=player_data,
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

                handler = OPCODE_HANDLERS.get(op_code_val)
                if handler:
                    response_bytes = await handler(db, account, message)
                else:
                    logging.warning(f'Unsupported OpCode: {op_code_val}')
                    response_bytes = create_ws_response(
                        op_code=OpCode.S2CPlayerFlow,
                        sub_code=0,
                        success=False,
                        error_code=errors.websocket.UNSUPPORTED_OPCODE.code,
                        error_msg=f'{errors.websocket.UNSUPPORTED_OPCODE.message}: {op_code_val}',
                    )

                if response_bytes:
                    await websocket.send_bytes(response_bytes)

            except Exception as e:
                logging.error(f'Error processing message: {e}', exc_info=True)
                error_response = create_ws_response(
                    op_code=OpCode.S2CPlayerFlow,
                    sub_code=0,
                    success=False,
                    error_code=errors.websocket.INTERNAL_SERVER_ERROR.code,
                    error_msg=str(e),
                )
                await websocket.send_bytes(error_response)

    except WebSocketDisconnect:
        logging.info(f"Client with account '{account}' disconnected")
