import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import aiohttp
from livekit import api

from app.exceptions.livekit_exceptions import (
    LiveKitRoomAlreadyExistsError,
    LiveKitRoomNotFoundError,
    LiveKitServiceError,
    LiveKitTimeoutError,
    LiveKitUnavailableError,
)


# Переводим ошибки сервера и транспорта в исключения сервиса
@asynccontextmanager
async def livekit_errors() -> AsyncIterator[None]:
    try:
        yield
    except api.ServerError as error:
        exceptions = {
            "already_exists": LiveKitRoomAlreadyExistsError,
            "not_found": LiveKitRoomNotFoundError,
            "unavailable": LiveKitUnavailableError,
            "deadline_exceeded": LiveKitTimeoutError,
        }
        exception = exceptions.get(error.code, LiveKitServiceError)
        raise exception("LiveKit request failed") from error
    except asyncio.TimeoutError as error:
        raise LiveKitTimeoutError("LiveKit request timed out") from error
    except aiohttp.ClientError as error:
        raise LiveKitUnavailableError("LiveKit service unavailable") from error
