from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User
from app.repositories import UserRepository
from app.security.security import hash_password
from app.exceptions.service_exceptions import EmailAlreadyRegisteredError, UserNotFoundError
from app.schemas.user_schemas import UserRegisterRequest, UserGetByIdRequest


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = UserRepository(session)

    async def register_user(self, *, email: str, password: str, display_name: str) -> User:
        # Валидация параметров через pydantic
        data = UserRegisterRequest(email=email, password=password, display_name=display_name)
        email = str(data.email)
        display_name = data.display_name
        password = data.password.get_secret_value()

        # Хешируем пароль
        password_hash = await hash_password(password)

        try:
            if await self.repository.get_by_email(email) is not None:
                raise EmailAlreadyRegisteredError("Email already registered")
            user = await self.repository.add(User(
                email=email,
                password_hash=password_hash,
                display_name=display_name,
            ))
            await self.session.commit()
            return user
        except IntegrityError as error:     # база отклонила запрос из-за нарушения ограничений
            await self.session.rollback()
            constraint = getattr(getattr(error.orig, "diag", None), "constraint_name", None)
            if constraint == "uq_users_email_lower":    # если пришло 2 одновременных запроса на создание
                raise EmailAlreadyRegisteredError("Email already registered") from error
            raise
        except Exception:
            await self.session.rollback()
            raise

    async def get_user_by_id(self, *, user_id: UUID) -> User:
        # Валидация параметров через pydantic
        data = UserGetByIdRequest(user_id=user_id)
        user_id = data.user_id

        user = await self.repository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError("User not found")
        return user
