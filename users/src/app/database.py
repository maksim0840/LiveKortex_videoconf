from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config.db_config import DbSettings


# Управляет соединением с базой данных, хранит настройки подключения.
engine = create_async_engine(
    DbSettings().database_url,
    pool_pre_ping=True,
    hide_parameters=True,
)

# Фабрика по созданию сессий (контекст для запроса)
SessionFactory = async_sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)

# На каждый запрос выдаём отдельную сессию (для Depends) и выполняем+освобождаем по завершению
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with SessionFactory() as session:
        yield session
