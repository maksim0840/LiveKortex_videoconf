from datetime import datetime

from google.protobuf.timestamp_pb2 import Timestamp
from lk.conferences.v1.conferences_pb2 import (
    Conference as ConferenceMessage,
    ConferenceConnectionDetails as ConferenceConnectionDetailsMessage,
)

from app.models import Conference
from app.services.livekit_service import ConferenceConnectionDetails


"""
Переводим SQLAlchemy модели в Proto модели
"""


def timestamp(value: datetime) -> Timestamp:
    result = Timestamp()
    result.FromDatetime(value)
    return result


def conference_response(conference: Conference) -> ConferenceMessage:
    return ConferenceMessage(
        id=str(conference.id),
        owner_id=str(conference.owner_id),
        short_id=conference.short_id,
        name=conference.name,
        description=conference.description,
        is_active=conference.is_active,
        created_at=timestamp(conference.created_at),
        updated_at=timestamp(conference.updated_at),
    )


def connection_details_response(connection: ConferenceConnectionDetails) -> ConferenceConnectionDetailsMessage:
    return ConferenceConnectionDetailsMessage(
        server_url=connection.server_url,
        user_token=connection.user_token,
        user_name=connection.user_name,
    )
