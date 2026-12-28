from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase


# Базовый класс для моделей сервиса, который нужен для:
# 1) общего описания настроек и поведения моделей
# 2) регистрации всех моделей, унаследованных от Base, в общем реестре SQLAlchemy
class Base(DeclarativeBase):

    # Задаём шаблоны имён индексов
    metadata = MetaData(naming_convention={
        "ix": "ix_%(table_name)s_%(column_0_name)s",
        "uq": "uq_%(table_name)s_%(column_0_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s",
    })
