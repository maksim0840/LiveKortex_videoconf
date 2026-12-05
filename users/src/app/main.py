import asyncio

import grpc

from app.database import engine
from app.grpc_api import register_handlers
from app.config.grpc_config import GrpcSettings


async def serve() -> None:
    settings = GrpcSettings()
    address = f"{settings.users_grpc_host}:{settings.users_grpc_port}"
    server = grpc.aio.server()
    register_handlers(server)
    try:
        # Локальный внутренний сервер для разработки; Gateway подключается к этому адресу.
        if not server.add_insecure_port(address):
            raise RuntimeError("Cannot bind Users gRPC server")
        await server.start()
        print(f"Users gRPC listening on {address}", flush=True)
        await server.wait_for_termination()
    finally:
        await server.stop(grace=5)
        await engine.dispose()


if __name__ == "__main__":
    try:
        asyncio.run(serve())
    except KeyboardInterrupt:
        pass
