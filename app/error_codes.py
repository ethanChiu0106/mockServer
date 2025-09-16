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
