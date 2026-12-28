import grpc
from app.services import user_service
from lk.users.v1.users_pb2 import RegisterUserRequest, RegisterUserResponse, GetUserByIdRequest, GetUserByIdResponse
from lk.users.v1.users_pb2_grpc import UsersServiceServicer

from app.database import SessionFactory
from app.grpc_api.error_handling import grpc_errors
from app.grpc_api.serialization import user_response
from app.services.user_service import UserService


class UsersGrpcApi(UsersServiceServicer):

    async def RegisterUser(self, request: RegisterUserRequest, context: grpc.aio.ServicerContext) -> RegisterUserResponse:
        async with grpc_errors(context), SessionFactory() as session:
            user_service = UserService(session)

            user = await user_service.register_user(
                email=request.email, password=request.password, display_name=request.display_name,
            )
            return RegisterUserResponse(user=user_response(user))

    async def GetUserById(self, request: GetUserByIdRequest, context: grpc.aio.ServicerContext) -> GetUserByIdResponse:
        async with grpc_errors(context), SessionFactory() as session:
            user_service = UserService(session)
            user = await user_service.get_user_by_id(user_id=request.user_id)
            return GetUserByIdResponse(user=user_response(user))
