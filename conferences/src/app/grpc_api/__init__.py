import grpc
from lk.conferences.v1.conferences_pb2_grpc import add_ConferencesServiceServicer_to_server

from .conferences_api import ConferencesGrpcApi


# Регистрируем обработчики gRPC-сервера
def register_handlers(server: grpc.aio.Server) -> None:
    add_ConferencesServiceServicer_to_server(ConferencesGrpcApi(), server)
