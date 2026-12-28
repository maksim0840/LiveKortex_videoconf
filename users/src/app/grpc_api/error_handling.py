from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import grpc
from pydantic import ValidationError
from sqlalchemy.exc import OperationalError, TimeoutError

from livekortex_common.exceptions.security_exceptions import InvalidAccessTokenError

from app.exceptions.service_exceptions import (
    EmailAlreadyRegisteredError, InvalidCredentialsError, InvalidRefreshTokenError, SecondFactorRequiredError,
    UserNotFoundError, GuestNotFoundError,
)
from app.exceptions.security_exceptions import (
    InvalidTotpChallengeError, InvalidTotpCodeError, TotpSetupError,
)


# Обработчик ошибок сервиса, который переводит их в gRPC-статусы
@asynccontextmanager
async def grpc_errors(context: grpc.aio.ServicerContext) -> AsyncIterator[None]:
    try:
        yield
    except ValidationError:
        await context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Invalid request data")
    except EmailAlreadyRegisteredError:
        await context.abort(grpc.StatusCode.ALREADY_EXISTS, "Email already registered")
    except UserNotFoundError:
        await context.abort(grpc.StatusCode.NOT_FOUND, "User not found")
    except GuestNotFoundError:
        await context.abort(grpc.StatusCode.NOT_FOUND, "Guest not found")
    except (InvalidCredentialsError, InvalidRefreshTokenError, InvalidAccessTokenError,
            InvalidTotpChallengeError, InvalidTotpCodeError):
        await context.abort(grpc.StatusCode.UNAUTHENTICATED, "Authentication failed")
    except (SecondFactorRequiredError, TotpSetupError):
        await context.abort(grpc.StatusCode.FAILED_PRECONDITION, "Second-factor operation is not available")
    except (OperationalError, TimeoutError):
        await context.abort(grpc.StatusCode.UNAVAILABLE, "Database unavailable")
    except Exception:
        await context.abort(grpc.StatusCode.INTERNAL, "Internal server error")
