from __future__ import annotations


class AppError(Exception):
    code = "APP_ERROR"
    status_code = 400
    message = "Application error"

    def __init__(self, message: str | None = None, *, code: str | None = None):
        if message:
            self.message = message
        if code:
            self.code = code
        super().__init__(self.message)


class Unauthorized(AppError):
    code = "UNAUTHORIZED"
    status_code = 401
    message = "Authentication required"


class Forbidden(AppError):
    code = "FORBIDDEN"
    status_code = 403
    message = "You do not have permission to perform this action"


class NotFound(AppError):
    code = "NOT_FOUND"
    status_code = 404
    message = "Resource not found"


class Conflict(AppError):
    code = "CONFLICT"
    status_code = 409
    message = "Conflicting state"


class InvalidTransition(AppError):
    code = "INVALID_TRANSITION"
    status_code = 422
    message = "Invalid state transition"


class ValidationFailed(AppError):
    code = "VALIDATION_FAILED"
    status_code = 422
    message = "Validation failed"
