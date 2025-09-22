from fastapi import HTTPException

class ErrorCode:
    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message

    def get_http_exception(self, status_code: int) -> HTTPException:
        return HTTPException(
            status_code=status_code,
            detail={"error_code": self.code, "message": self.message},
        )

# Authentication Errors (2000-2999)
ACCOUNT_ALREADY_REGISTERED = ErrorCode(2000, "Account already registered")
INVALID_ACCOUNT_FORMAT = ErrorCode(2001, "Invalid account format. Must be 5-20 alphanumeric characters.")
ACCOUNT_NOT_FOUND = ErrorCode(2002, "Account not found")
INVALID_PASSWORD_FORMAT = ErrorCode(2003, "Invalid password format. Must be 7-20 characters and contain both letters and numbers.")
INCORRECT_PASSWORD = ErrorCode(2004, "Incorrect password")
INVALID_USERNAME_FORMAT = ErrorCode(2005, "Invalid username format. Must be 3-12 characters and contain only Chinese, English, or numbers.")

# WebSocket Errors (3000-3999)
WEBSOCKET_USER_NOT_FOUND = ErrorCode(3000, "User not found.")
WEBSOCKET_NEW_NAME_NOT_PROVIDED = ErrorCode(3001, "New name not provided or invalid.")
WEBSOCKET_UNSUPPORTED_SUBCODE = ErrorCode(3002, "Unsupported subCode.")
WEBSOCKET_USER_FROM_TOKEN_NOT_FOUND = ErrorCode(3003, "User from token not found.")
WEBSOCKET_UNSUPPORTED_OPCODE = ErrorCode(3004, "OpCode not supported.")
WEBSOCKET_INTERNAL_SERVER_ERROR = ErrorCode(3005, "Internal server error.")
