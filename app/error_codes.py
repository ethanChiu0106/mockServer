from fastapi import HTTPException


class ErrorCode:
    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message

    def get_http_exception(self, status_code: int) -> HTTPException:
        return HTTPException(
            status_code=status_code,
            detail={'error_code': self.code, 'message': self.message},
        )


class _AuthErrors:
    ACCOUNT_ALREADY_REGISTERED = ErrorCode(2000, 'Account already registered')
    INVALID_ACCOUNT_FORMAT = ErrorCode(2001, 'Invalid account format. Must be 5-20 alphanumeric characters.')
    ACCOUNT_NOT_FOUND = ErrorCode(2002, 'Account not found')
    INVALID_PASSWORD_FORMAT = ErrorCode(
        2003, 'Invalid password format. Must be 7-20 characters and contain both letters and numbers.'
    )
    INCORRECT_PASSWORD = ErrorCode(2004, 'Incorrect password')


class _WebSocketErrors:
    # Generic WebSocket Errors
    USER_NOT_FOUND = ErrorCode(3000, 'User not found.')
    UNSUPPORTED_SUBCODE = ErrorCode(3002, 'Unsupported subCode.')
    USER_FROM_TOKEN_NOT_FOUND = ErrorCode(3003, 'User from token not found.')
    UNSUPPORTED_OPCODE = ErrorCode(3004, 'OpCode not supported.')
    INTERNAL_SERVER_ERROR = ErrorCode(3005, 'Internal server error.')

    class _Player:
        NEW_NAME_NOT_PROVIDED = ErrorCode(3001, 'New name not provided or invalid.')
        TELEPHONE_NOT_PROVIDED = ErrorCode(3006, 'Telephone not provided or invalid.')
        INVALID_TELEPHONE_FORMAT = ErrorCode(3007, 'Invalid telephone format.')
        TELEPHONE_ALREADY_REGISTERED = ErrorCode(3008, 'Telephone already registered by another user.')
        INVALID_USERNAME_FORMAT = ErrorCode(
            3013, 'Invalid username format. Must be 3-12 characters and contain only Chinese, English, or numbers.'
        )

    class _Item:
        ID_NOT_PROVIDED = ErrorCode(3009, 'Item ID not provided.')
        NOT_FOUND = ErrorCode(3010, 'Item not found.')
        DATA_NOT_PROVIDED = ErrorCode(3011, 'Item data not provided.')
        INVALID_DATA = ErrorCode(3012, 'Invalid item data.')

    player = _Player()
    item = _Item()


auth = _AuthErrors()
websocket = _WebSocketErrors()
