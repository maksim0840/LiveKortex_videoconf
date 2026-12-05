from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import grpc

from app.exceptions.service_exceptions import (
    AlreadyExistsError, AuthenticationError, InvalidRequestError, NotFoundError,
    OperationNotAvailableError, PermissionDeniedError, TooManyRequestsError,
    UsersServiceError, UsersTimeoutError, UsersUnavailableError,
)


@asynccontextmanager
async def users_errors() -> AsyncIterator[None]:
    try:
        yield
    except grpc.aio.AioRpcError as error:
        errors = {
            grpc.StatusCode.INVALID_ARGUMENT: (InvalidRequestError, "Invalid request data"),
            grpc.StatusCode.UNAUTHENTICATED: (AuthenticationError, "Authentication failed"),
            grpc.StatusCode.ALREADY_EXISTS: (AlreadyExistsError, "Resource already exists"),
            grpc.StatusCode.PERMISSION_DENIED: (PermissionDeniedError, "Access denied"),
            grpc.StatusCode.NOT_FOUND: (NotFoundError, "Resource not found"),
            grpc.StatusCode.FAILED_PRECONDITION: (OperationNotAvailableError, "Operation is not available"),
            grpc.StatusCode.RESOURCE_EXHAUSTED: (TooManyRequestsError, "Request limit exceeded"),
            grpc.StatusCode.UNAVAILABLE: (UsersUnavailableError, "Users service unavailable"),
            grpc.StatusCode.DEADLINE_EXCEEDED: (UsersTimeoutError, "Users service request timed out"),
        }
        exception, message = errors.get(error.code(), (UsersServiceError, "Users service error"))
        raise exception(message) from None
