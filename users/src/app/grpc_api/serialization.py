from datetime import datetime

from google.protobuf.timestamp_pb2 import Timestamp
from lk.users.v1.auth_pb2 import TokenPair as TokenPairMessage, TotpLoginChallenge as TotpLoginChallengeMessage
from lk.users.v1.guests_pb2 import Guest as GuestMessage
from lk.users.v1.users_pb2 import User as UserMessage

from app.models import Guest, User
from app.services.auth_service import TokenPair, TotpLoginChallenge


"""
Переводим SQLAlchemy модели в Proto модели
"""


def timestamp(value: datetime) -> Timestamp:
    result = Timestamp()
    result.FromDatetime(value)
    return result

def user_response(user: User) -> UserMessage:
    return UserMessage(
        id=str(user.id),
        email=user.email,
        display_name=user.display_name,
        is_email_verified=user.is_email_verified,
        two_factor_enabled=user.two_factor_enabled,
        created_at=timestamp(user.created_at),
    )

def guest_response(guest: Guest) -> GuestMessage:
    result = GuestMessage(
        id=str(guest.id),
        display_name=guest.display_name,
        room_name=guest.room_name,
        created_at=timestamp(guest.created_at),
        expires_at=timestamp(guest.expires_at),
    )
    if guest.revoked_at is not None:
        result.revoked_at.CopyFrom(timestamp(guest.revoked_at))
    return result


def token_pair_response(tokens: TokenPair) -> TokenPairMessage:
    return TokenPairMessage(
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
        token_type=tokens.token_type,
        access_token_expires_at=timestamp(tokens.access_token_expires_at),
        refresh_token_expires_at=timestamp(tokens.refresh_token_expires_at),
        session_expires_at=timestamp(tokens.session_expires_at),
        session_id=str(tokens.session_id),
    )


def totp_challenge_response(challenge: TotpLoginChallenge) -> TotpLoginChallengeMessage:
    return TotpLoginChallengeMessage(
        challenge_token=challenge.challenge_token, expires_at=timestamp(challenge.expires_at),
    )
