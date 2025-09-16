import logging
from datetime import datetime
import sqlite3

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status
from jose import JWTError, jwt

from .. import schemas, security, crud
from ..websocket_helpers import OpCode, C2SPlayerFlow, pack_message, unpack_message

router = APIRouter()


async def handle_player_flow(account: str, message: dict) -> dict:
    """Handles business logic for C2SPlayerFlow."""
    sub_code = message.get("subCode")
    response = {
        "opCode": OpCode.S2CPlayerFlow.value,
        "subCode": sub_code,
        "data": None,
        "error": None,
    }

    # Correctly establish a manual DB connection for this async websocket context
    db = sqlite3.connect("users.db")
    db.row_factory = sqlite3.Row
    try:
        user = crud.get_user_by_account(db, account)
        if not user:
            response["error"] = "User not found."
            return response

        if sub_code == C2SPlayerFlow.GetPlayerInfo.value:
            logging.info(f"Handling GetPlayerInfo for {account}")
            response["data"] = {
                "username": user.username,
                "telephone": user.telephone,
            }

        elif sub_code == C2SPlayerFlow.UpdateName.value:
            new_name = message.get("data", {}).get("name")
            logging.info(f"Handling UpdateName for {account} to '{new_name}'")
            if not new_name or not isinstance(new_name, str):
                response["error"] = "New name not provided or invalid."
                return response

            update_schema = schemas.UserUpdate(username=new_name)
            updated_user = crud.update_user(db, user, update_schema)
            response["data"] = {
                "success": True,
                "username": updated_user.username,
                "telephone": updated_user.telephone,
            }

        else:
            response["error"] = f"Unsupported subCode: {sub_code}"

    finally:
        db.close()

    return response


@router.websocket("/ws/{token}")
async def websocket_endpoint(websocket: WebSocket, token: str):
    """
    WebSocket connection endpoint.
    - Validates the JWT token from the URL.
    - Accepts the connection if valid.
    - Echoes any message received from the client.
    """
    try:
        payload = jwt.decode(
            token, security.SECRET_KEY, algorithms=[security.ALGORITHM]
        )
        account: str = payload.get("sub")
        if account is None:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
    except JWTError:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await websocket.accept()
    logging.info(f"Client with account '{account}' connected.")
    await websocket.send_bytes(pack_message({"message": f"Welcome {account}!"}))

    try:
        while True:
            payload = await websocket.receive_bytes()
            try:
                message = unpack_message(payload)
                logging.info(f"Received: {message}")

                op_code_val = message.get("opCode")
                response = None

                if op_code_val == OpCode.C2SPing.value:
                    # Handle Ping, send Pong
                    response = {
                        "opCode": OpCode.S2CPong.value,
                        "data": {"t": datetime.now().isoformat()},
                    }
                    logging.info(f"Sending Pong: {response}")

                elif op_code_val == OpCode.C2SPlayerFlow.value:
                    response = await handle_player_flow(account, message)

                else:
                    # Handle other opcodes or send an error
                    response = {
                        "opCode": 0,
                        "error": f"OpCode {op_code_val} not supported.",
                    }
                    logging.warning(f"Unsupported OpCode: {op_code_val}")

                if response:
                    await websocket.send_bytes(pack_message(response))

            except Exception as e:
                logging.error(f"Error processing message: {e}", exc_info=True)
                error_response = {"opCode": 0, "error": str(e)}
                await websocket.send_bytes(pack_message(error_response))

    except WebSocketDisconnect:
        logging.info(f"Client with account '{account}' disconnected")
