# Conferences

Подключение к PostgreSQL использует SQLAlchemy и psycopg, миграции — Alembic.
Сервис хранит данные в отдельной базе `lk-conferences`.

Из корня проекта создайте окружение и установите зависимости:

```bash
python3 -m venv conferences/venv
source conferences/venv/bin/activate
python -m pip install -r conferences/requirements.txt
cp conferences/.env.example conferences/.env
```

В `conferences/.env` укажите адрес PostgreSQL, имя базы и учётные данные.
База и пользователь должны быть созданы заранее. Порт `5433` соответствует
локальным настройкам Users; его можно изменить через `POSTGRES_PORT`.

Применить миграции:

```bash
python -m alembic -c conferences/alembic.ini upgrade head
```

Проверить соответствие базы моделям:

```bash
python -m alembic -c conferences/alembic.ini check
```

Создать следующую миграцию после изменения моделей:

```bash
python -m alembic -c conferences/alembic.ini revision --autogenerate -m "update_conferences"
```

Получить SQL первой миграции без подключения к базе:

```bash
python -m alembic -c conferences/alembic.ini upgrade head --sql
```

Миграция `0001` создаёт таблицу `conferences`, проверку десятизначного `short_id`
и частичный уникальный индекс для записей с `is_active IS TRUE`.

Миграция `0002` добавляет обязательное поле `owner_id` типа UUID без значения
по умолчанию. Владелец передаётся при создании конференции и не изменяется
операциями обновления имени, описания и отключения.

Если в базе уже есть конференции без сведений о владельцах, миграция `0002`
не применится. Для таких записей нужно сначала определить реальные `owner_id`
и подготовить заполнение данных; миграция не назначает владельцев автоматически.

Миграция `0003` заменяет существующие `NULL` в `description` пустыми строками,
устанавливает `NOT NULL` и значение по умолчанию `''`. В модели и запросе создания
описание — строка; если оно не указано, сохраняется пустая строка.

## gRPC API

Из корня проекта после применения миграций:

```bash
PYTHONPATH=conferences/src:common/generated python -m app.main
```

По умолчанию сервер слушает `127.0.0.1:50052`. Адрес задаётся переменными
`CONFERENCES_GRPC_HOST` и `CONFERENCES_GRPC_PORT` в `conferences/.env`.
Контракт `lk.conferences.v1.ConferencesService` содержит семь RPC для создания,
чтения, изменения, отключения конференций и получения токена подключения.

Каждый вызов получает отдельную сессию БД. Проверка данных и владельца,
транзакции и взаимодействие с LiveKit выполняются в `ConferenceService`.
gRPC-обработчики преобразуют входные сообщения, вызывают сервис и сериализуют ответ.
При изменении описания переданная строка сохраняется как новое значение, включая пустую строку.

Ошибки валидации возвращаются как `INVALID_ARGUMENT`, отсутствие конференции —
`NOT_FOUND`, попытка изменить чужую конференцию — `PERMISSION_DENIED`, исчерпание попыток создания —
`RESOURCE_EXHAUSTED` с предложением повторить запрос позже. Недоступность БД
или LiveKit возвращает `UNAVAILABLE`, таймаут LiveKit — `DEADLINE_EXCEEDED`.

## LiveKit

`LiveKitService` использует `LIVEKIT_URL`, `LIVEKIT_API_KEY` и `LIVEKIT_API_SECRET`
из `conferences/.env`. Клиент закрывается после каждой операции, таймаут запроса — 10 секунд.

- `create_conference(owner_id=..., room_name=...)` создаёт комнату и возвращает SID.
- `get_join_token(user_id=..., room_name=..., user_name=...)` возвращает адрес сервера,
  имя участника и токен подключения на 5 минут. Идентификатор участника отделён от его имени.
- `delete_room(room_name=...)` удаляет комнату и отключает её участников.
- `delete_room_if_exists(room_name=...)` удаляет комнату, игнорируя только ошибку её отсутствия.

Блокировка создания и удаления действует в пределах экземпляра сервиса.
Проверка прав пользователя выполняется отдельно от управления комнатами.

`ConferenceService` связывает PostgreSQL и LiveKit:

- `create_conference(owner_id=..., name=..., description=...)` генерирует `short_id`,
  создаёт запись и комнату LiveKit, затем фиксирует запись в БД. Если фиксация
  завершается ошибкой, сервис пытается удалить созданную комнату.
- `get_by_id(conference_id=...)` возвращает конференцию по UUID.
- `get_active_by_short_id(short_id=...)` возвращает активную конференцию.
- `update_name(user_id=..., conference_id=..., name=...)` изменяет имя только владельцу.
- `update_description(user_id=..., conference_id=..., description=...)` изменяет описание
  только владельцу, заменяя его переданной строкой.
- `deactivate(user_id=..., conference_id=...)` удаляет комнату LiveKit и помечает запись неактивной.
  Повторное отключение не удаляет комнату новой конференции с переиспользованным `short_id`.
- `get_join_token_to_active_conference(user_id=..., user_name=..., short_id=...)`
  проверяет активную запись в БД и выдаёт токен через LiveKit.

`owner_id` и `user_id` проверяются как UUID. При совпадении `short_id` в БД или LiveKit
создание повторяется в пределах `CONFERENCE_CREATE_MAX_ATTEMPTS`.

Изменение имени, описания и отключение разрешены только при совпадении `user_id`
с сохранённым `owner_id`. При отказе возникает `ConferencePermissionDeniedError`.
Вызывающая сторона должна передавать `user_id` из проверенной пользовательской сессии.

Запуск проверок сервиса, включая локальный HTTP-стенд для настоящего LiveKit SDK:

```bash
PYTHONPATH=conferences/src:common/generated python -m unittest discover -s conferences/tests
```
