from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import grpc

from app.exceptions.service_exceptions import (
    AlreadyExistsError, AuthenticationError, InvalidRequestError, NotFoundError,
    OperationNotAvailableError, PermissionDeniedError, TooManyRequestsError,
    UsersServiceError, UsersTimeoutError, UsersUnavailableError,
    ConferenceServiceError, ConferenceTimeoutError, ConferenceUnavailableError,
)


@asynccontextmanager
async def _grpc_errors(
    service_name: str,
    *, unavailable: type[Exception], timeout: type[Exception], service_error: type[Exception],
) -> AsyncIterator[None]:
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
            grpc.StatusCode.UNAVAILABLE: (unavailable, f"{service_name} service unavailable"),
            grpc.StatusCode.DEADLINE_EXCEEDED: (timeout, f"{service_name} service request timed out"),
        }
        # Маппим grpc ошибку с сосбтвенным типом исклюения; если ошибка неизвестна - пробрасываем service_error
        exception, message = errors.get(error.code(), (service_error, f"{service_name} service error"))
        raise exception(message) from None # скрываем traceback grpc ошибки и показываем только нашу


# Обработчик ошибок grpc вызовов микросервиса users
@asynccontextmanager
async def users_errors() -> AsyncIterator[None]:
    async with _grpc_errors(
        "Users",
        unavailable=UsersUnavailableError, timeout=UsersTimeoutError, service_error=UsersServiceError,
    ):
        yield


# Обработчик ошибок grpc вызовов микросервиса conference
@asynccontextmanager
async def conference_errors() -> AsyncIterator[None]:
    async with _grpc_errors(
        "Conference",
        unavailable=ConferenceUnavailableError, timeout=ConferenceTimeoutError, service_error=ConferenceServiceError,
    ):
        yield
