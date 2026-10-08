from fastapi import HTTPException


class AppError(HTTPException):
    status_code = 400
    code = "BAD_REQUEST"

    def __init__(self, message: str, code: str | None = None, status_code: int | None = None):
        sc = status_code or getattr(self, "status_code", 400)
        super().__init__(status_code=sc, detail=message)
        self.message = message
        if code:
            self.code = code
        self.status_code = sc


class Unauthorized(AppError):
    status_code = 401
    code = "UNAUTHORIZED"


class Forbidden(AppError):
    status_code = 403
    code = "FORBIDDEN"


class NotFound(AppError):
    status_code = 404
    code = "NOT_FOUND"


class Conflict(AppError):
    status_code = 409
    code = "CONFLICT"


class InvalidTransition(AppError):
    status_code = 409
    code = "INVALID_STATE_TRANSITION"


class Unprocessable(AppError):
    status_code = 422
    code = "UNPROCESSABLE"
