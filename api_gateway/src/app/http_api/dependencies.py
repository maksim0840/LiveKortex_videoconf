from fastapi import Request, Response

from app.services import AuthService, TotpService, UserService
from app.services.conference_service import ConferenceService


def get_user_service(request: Request) -> UserService:
    return request.app.state.user_service


def get_conference_service(request: Request) -> ConferenceService:
    return request.app.state.conference_service


def get_auth_service(request: Request) -> AuthService:
    return request.app.state.auth_service


def get_totp_service(request: Request) -> TotpService:
    return request.app.state.totp_service


def no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"
