import asyncio
import logging

from app.tasks.conference_deactivation_task import ConferenceDeactivationTask


logger = logging.getLogger(__name__)


# Планироващик, который бескончно выполняет задачу deactivate_conferences_automatically с интервалом interval_seconds
async def run_conference_deactivation(*, interval_seconds: int) -> None:
    task = ConferenceDeactivationTask()
    while True:
        await asyncio.sleep(interval_seconds)
        try:
            await task.deactivate_conferences_automatically()
        except Exception:
            logger.exception("Automatic conference deactivation failed")
