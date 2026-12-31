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
    result = ConferenceMessage(
        id=str(conference.id),
        owner_id=str(conference.owner_id),
        short_id=conference.short_id,
        name=conference.name,
        description=conference.description,
        is_active=conference.is_active,
        created_at=timestamp(conference.created_at),
        updated_at=timestamp(conference.updated_at),
        started_at=timestamp(conference.started_at),
        manual_start=conference.manual_start,
        manual_end=conference.manual_end,
    )
    if conference.started_by_id is not None:
        result.started_by_id = str(conference.started_by_id)
    if conference.ended_at is not None:
        result.ended_at.CopyFrom(timestamp(conference.ended_at))
    if conference.ended_by_id is not None:
        result.ended_by_id = str(conference.ended_by_id)
    return result


def connection_details_response(connection: ConferenceConnectionDetails) -> ConferenceConnectionDetailsMessage:
    return ConferenceConnectionDetailsMessage(
        server_url=connection.server_url,
        user_token=connection.user_token,
        user_name=connection.user_name,
    )
