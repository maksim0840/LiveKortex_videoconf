import asyncio

import grpc

from app.config.grpc_config import GrpcSettings
from app.database import engine
from app.grpc_api import register_handlers


# Запускаем внутренний gRPC-сервер конференций
async def serve() -> None:
    settings = GrpcSettings()
    address = f"{settings.conferences_grpc_host}:{settings.conferences_grpc_port}"
    server = grpc.aio.server()
    register_handlers(server)
    try:
        if not server.add_insecure_port(address):
            raise RuntimeError("Cannot bind Conferences gRPC server")
        await server.start()

        print(f"Conferences gRPC listening on {address}", flush=True)
        await server.wait_for_termination()

    # Завршение (выполняется при termination)
    finally:
        await server.stop(grace=5)
        await engine.dispose()


if __name__ == "__main__":
    try:
        asyncio.run(serve())
    except KeyboardInterrupt:
        pass
