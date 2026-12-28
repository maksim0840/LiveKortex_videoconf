from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.exceptions.service_exceptions import (
    ConferenceServiceError, ConferenceTimeoutError, ConferenceUnavailableError, InvalidConferenceResponseError,
    AlreadyExistsError, EmailAlreadyRegisteredError, AuthenticationError, InvalidRequestError, InvalidUsersResponseError,
    NotFoundError, OperationNotAvailableError, PermissionDeniedError, TooManyRequestsError,
    UsersServiceError, UsersTimeoutError, UsersUnavailableError,
)


ERROR_RESPONSES = {
    ConferenceUnavailableError: (503, "Conference service unavailable"),
    ConferenceTimeoutError: (504, "Conference service request timed out"),
    ConferenceServiceError: (502, "Conference service error"),
    InvalidConferenceResponseError: (502, "Invalid Conference service response"),
    InvalidRequestError: (422, "Invalid request data"),
    AuthenticationError: (401, "Authentication failed"),
    AlreadyExistsError: (409, "Resource already exists"),
    EmailAlreadyRegisteredError: (409, "A user with this email is already registered"),
    PermissionDeniedError: (403, "Access denied"),
    NotFoundError: (404, "Resource not found"),
    OperationNotAvailableError: (409, "Operation is not available"),
    TooManyRequestsError: (429, "Request limit exceeded"),
    UsersUnavailableError: (503, "Users service unavailable"),
    UsersTimeoutError: (504, "Users service request timed out"),
    UsersServiceError: (502, "Users service error"),
    InvalidUsersResponseError: (502, "Invalid Users service response"),
}


async def service_error(request: Request, error: Exception) -> JSONResponse:
    status_code, detail = ERROR_RESPONSES[type(error)]
    headers = {"Cache-Control": "no-store"}
    if status_code == 401:
        headers["WWW-Authenticate"] = "Bearer"
    return JSONResponse(status_code=status_code, content={"detail": detail}, headers=headers)


async def validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
    details = [
        {"loc": item["loc"], "msg": item["msg"], "type": item["type"]}
        for item in error.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": details}, headers={"Cache-Control": "no-store"})


async def http_error(request: Request, error: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=error.status_code, content={"detail": error.detail},
        headers={**(error.headers or {}), "Cache-Control": "no-store"},
    )


async def internal_error(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500, content={"detail": "Internal server error"}, headers={"Cache-Control": "no-store"},
    )


def register_error_handlers(application: FastAPI) -> None:
    for exception in ERROR_RESPONSES:
        application.add_exception_handler(exception, service_error)
    application.add_exception_handler(RequestValidationError, validation_error)
    application.add_exception_handler(HTTPException, http_error)
    application.add_exception_handler(Exception, internal_error)
