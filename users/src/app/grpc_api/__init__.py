import grpc
from lk.users.v1.auth_pb2_grpc import add_AuthServiceServicer_to_server
from lk.users.v1.totp_pb2_grpc import add_TotpServiceServicer_to_server
from lk.users.v1.guests_pb2_grpc import add_GuestsServiceServicer_to_server
from lk.users.v1.users_pb2_grpc import add_UsersServiceServicer_to_server

from .auth_api import AuthGrpcApi
from .totp_api import TotpGrpcApi
from .guests_api import GuestsGrpcApi
from .users_api import UsersGrpcApi


def register_handlers(server: grpc.aio.Server) -> None:
    add_UsersServiceServicer_to_server(UsersGrpcApi(), server)
    add_GuestsServiceServicer_to_server(
        GuestsGrpcApi(), server,
    )
    add_AuthServiceServicer_to_server(AuthGrpcApi(), server)
    add_TotpServiceServicer_to_server(TotpGrpcApi(), server)
