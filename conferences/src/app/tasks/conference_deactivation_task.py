from app.database import SessionFactory
from app.services.conference_service import ConferenceService
from app.services.livekit_service import LiveKitService


# Логика автоматической деактивации конференции в базе данных, если она удалилась из livekit
class ConferenceDeactivationTask:
    def __init__(self) -> None:
        self.livekit_service = LiveKitService()

    async def deactivate_conferences_automatically(self) -> None:
        async with SessionFactory() as session:
            conference_service = ConferenceService(session, livekit_service=self.livekit_service)
            database_active_ids = await conference_service.get_active_ids()
            if not database_active_ids:
                return

            livekit_conference_ids = await self.livekit_service.get_conference_ids()

            finished_conference_ids = set(database_active_ids).difference(livekit_conference_ids)
            for conference_id in finished_conference_ids:
                await conference_service.deactivate_conference_automatically(conference_id=conference_id, skip_livekit_delete=True)
