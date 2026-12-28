from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import grpc
from pydantic import ValidationError
from sqlalchemy.exc import OperationalError, TimeoutError

from app.exceptions.livekit_exceptions import (
    LiveKitRoomAlreadyExistsError,
    LiveKitRoomNotFoundError,
    LiveKitServiceError,
    LiveKitTimeoutError,
    LiveKitUnavailableError,
)
from app.exceptions.service_exceptions import (
    ConferenceNotFoundError, ConferencePermissionDeniedError, ConferenceServiceOverloadedError,
)


# Обработчик ошибок сервиса, который переводит их в gRPC-статусы
@asynccontextmanager
async def grpc_errors(context: grpc.aio.ServicerContext) -> AsyncIterator[None]:
    try:
        yield
    except ValidationError:
        await context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Invalid request data")
    except ConferenceNotFoundError:
        await context.abort(grpc.StatusCode.NOT_FOUND, "Conference not found")
    except ConferencePermissionDeniedError:
        await context.abort(grpc.StatusCode.PERMISSION_DENIED, "Access denied")
    except ConferenceServiceOverloadedError:
        await context.abort(grpc.StatusCode.RESOURCE_EXHAUSTED, "Conference service is overloaded. Please try again later")
    except LiveKitRoomAlreadyExistsError:
        await context.abort(grpc.StatusCode.ALREADY_EXISTS, "LiveKit room already exists")
    except LiveKitRoomNotFoundError:
        await context.abort(grpc.StatusCode.NOT_FOUND, "LiveKit room not found")
    except LiveKitTimeoutError:
        await context.abort(grpc.StatusCode.DEADLINE_EXCEEDED, "LiveKit request timed out")
    except LiveKitUnavailableError:
        await context.abort(grpc.StatusCode.UNAVAILABLE, "LiveKit service unavailable")
    except LiveKitServiceError:
        await context.abort(grpc.StatusCode.INTERNAL, "LiveKit service error")
    except (OperationalError, TimeoutError):
        await context.abort(grpc.StatusCode.UNAVAILABLE, "Database unavailable")
    except Exception:
        await context.abort(grpc.StatusCode.INTERNAL, "Internal server error")
