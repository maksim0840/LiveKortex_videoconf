import asyncio

from app.config.conference_config import ConferenceSettings
from app.database import engine
from app.tasks.conference_deactivation_scheduler import run_conference_deactivation


# Запускаем планировщик В ОТДЕЛЬНОМ ПРОЦЕССЕ для периодической деактивации конференций, которые пропали из LiveKit
async def run_worker() -> None:
    settings = ConferenceSettings()
    try:
        await run_conference_deactivation(interval_seconds=settings.conference_deactivation_interval_seconds)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    try:
        asyncio.run(run_worker())
    except KeyboardInterrupt:
        pass
