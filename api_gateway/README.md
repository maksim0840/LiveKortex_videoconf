# API Gateway

## Запуск

Точка входа нового приложения — `src/app/main.py`. Из корня проекта:

```bash
python3 -m venv api_gateway/venv
source api_gateway/venv/bin/activate
python -m pip install -r api_gateway/requirements.txt
PYTHONPATH=api_gateway/src:common/generated:common/src python -m app.main
```

По умолчанию gateway слушает `127.0.0.1:3000`, документация FastAPI доступна
по адресу `http://127.0.0.1:3000/docs`. Настройки можно задать переменными
окружения или в `api_gateway/.env` по образцу `.env.example`.

При запуске создаются два gRPC-канала: к Users и Conference. Оба закрываются
при остановке приложения. Сервисы находятся в `app.state`: `user_service`,
`guest_service`, `auth_service`, `totp_service`, `conference_service`.
Gateway не обращается к LiveKit напрямую и не подписывает токены конференций.
Настройки LiveKit и соответствующий SDK для Gateway больше не требуются.

## HTTP API

Обработчики находятся в `src/app/http_api`. Pydantic-схемы проверяют входные
параметры до вызова сервисов. Личность определяется по JWT, проверенному общим декодером, а не по ID или
имени из HTTP-запроса. На каждом запросе состояние сессии в Users не проверяется.

| Метод | Путь | Результат |
| --- | --- | --- |
| POST | `/api/v1/auth/register` | Пользователь, 201 |
| POST | `/api/v1/auth/login` | Пара токенов либо TOTP challenge, 200 |
| POST | `/api/v1/auth/refresh` | Новая пара токенов, 200 |
| POST | `/api/v1/auth/logout` | Пустой ответ, 204 |
| POST | `/api/v1/auth/totp/setup` | Секрет и URI настройки TOTP, 200 |
| POST | `/api/v1/auth/totp/confirm` | Подтверждение настройки, 200 |
| POST | `/api/v1/auth/totp/verify` | Пара токенов после TOTP, 200 |
| POST | `/api/v1/auth/totp/disable` | Пустой ответ, 204 |
| POST | `/api/v1/conference/create-conference-by-user` | Данные созданной конференции, 201 |
| GET | `/api/v1/conference/{conference_id}` | Конференция по UUID, 200 |
| GET | `/api/v1/conference/by-short-id/{short_id}` | Активная конференция по короткому ID, 200 |
| PATCH | `/api/v1/conference/{conference_id}/name` | Конференция с изменённым именем, 200 |
| PATCH | `/api/v1/conference/{conference_id}/description` | Конференция с изменённым описанием, 200 |
| POST | `/api/v1/conference/{conference_id}/deactivate-by-user` | Деактивированная конференция, 200 |
| POST | `/api/v1/conference/join-token` | Данные подключения, 200 |
| POST | `/api/v1/conference/guests` | Новый гость и пара токенов приложения, 201 |

Все семь операций конференций требуют `Authorization: Bearer <access_token>`.
JWT в JSON больше не передаётся. Создание использует `ConferenceCreateByUserRequest`
и принимает `name` (1–255 символов после
удаления крайних пробелов) и необязательное `description`. Короткий ID генерирует
микросервис Conference. Изменение имени принимает `name`, описания — `description`;
пустая строка очищает описание. Получение по UUID и деактивация не требуют тела.
Получение токена принимает `short_id`: строку ровно из 10 цифр, включая ведущие нули.
Дополнительные поля, в том числе `owner_id`, `started_by_id`, `user_id`, `user_name` и `access_token`,
в телах запросов отклоняются с 422.

Ответ конференции — `ConferenceDetails`: `id`, `owner_id`, `short_id`, `name`,
`description`, `is_active`, `created_at`, `updated_at`, `started_at`, `manual_start`,
`started_by_id`, `ended_at`, `manual_end`, `ended_by_id`. Время начала обязательно;
время завершения и ID инициаторов могут быть `null`. Ответ подключения —
`ConferenceJoinDetails`: `server_url`, `user_token`, `user_name`.
Старые поля `room_name`, `room_sid`, `participant_token`, `participant_name`
этими маршрутами больше не используются. Создание не подключает участника.

Создавать и изменять конференции могут только владельцы JWT с `subject_type=user`;
владение при изменении и деактивации проверяет микросервис Conference.
Существующий гость может получить данные и токен только своей конференции.
Маршруты `/new-guest/create-conference` и `/new-guest/join-token` удалены.
Новый гость создаётся без авторизации через `POST /api/v1/conference/guests`:
тело содержит `short_id` и `display_name` (1–100 символов после удаления крайних пробелов).
Сначала проверяется существование активной конференции. Если она не найдена,
возвращается 404 и гость не создаётся. Ответ — `GuestAccess` с полями `guest` и `tokens`.
Для подключения полученный JWT передаётся в обычный `/conference/join-token`.

Обработчики находятся в `http_api/conference_api.py`, схемы —
`schemas/conference_schemas.py`, логика — `services/conference_service.py`.
Старый сервис прямого обращения к LiveKit и его схемы удалены.

TOTP setup, confirm и disable также требуют Bearer JWT зарегистрированного
пользователя; verify принимает challenge и код. Регистрация и вход не требуют JWT,
refresh и logout используют refresh-токен из тела запроса.
Неверные запросы возвращают 422, ошибки аутентификации — 401, запрет доступа — 403,
отсутствие конференции — 404, конфликты — 409, недоступность сервиса — 503,
таймаут — 504, некорректный ответ микросервиса — 502.
Ответы содержат `Cache-Control: no-store`; внутренние сообщения ошибок и
исходные секретные значения при валидации не возвращаются.

Контракт конференций изменён несовместимо. Фронтенд этим изменением не обновляется:
его BFF должен передавать Bearer JWT, использовать `short_id`, `name` и новые поля
ответа. Создание гостя для существующей конференции использует отдельный `/conference/guests`.

## gRPC-клиенты Users

`UsersGrpcClient.get_user_by_id(user_id=...)` вызывает `GetUserById`,
`GuestsGrpcClient.get_guest_by_id(guest_id=...)` — `GetGuestById`.
Методы `UserService.get_user_by_id` и `GuestService.get_guest_by_id` принимают UUID,
передают строковый ID клиентам и преобразуют ответ через `parse_users_response`
в существующие `UserResponse` и `GuestResponse`. Получение гостя не выдаёт токены.
Используются общие таймауты и преобразование gRPC-ошибок на уровне клиентов;
`NOT_FOUND` становится `NotFoundError`, некорректный ответ — `InvalidUsersResponseError`.
HTTP-маршруты для этих операций пока не добавлены.

Клиенты находятся в `src/app/grpc_clients`. Разделение соответствует четырём
принимающим обработчикам Users: регистрация, гости, аутентификация и TOTP.
Сообщения и stub-классы импортируются из `common/generated`; исходные контракты
находятся в `common/proto/lk/users/v1`.

Все методы асинхронные, принимают именованные параметры и возвращают protobuf-ответ.
`login` сохраняет оба варианта `oneof result`: `tokens` и `totp_challenge`.
Клиенты преобразуют `grpc.aio.AioRpcError` в исключения Gateway через общий
`grpc_clients/error_handling.py`. Сервисы не обрабатывают транспортные статусы gRPC.
Автоматические повторные вызовы клиенты не выполняют.

Канал создаёт и закрывает вызывающий код. Четыре клиента могут использовать один
`grpc.aio.Channel`. Таймаут каждого RPC задаётся в конструкторе, по умолчанию 5 секунд.
Локальный адрес Users — `127.0.0.1:50051`.

```python
import grpc

from app.grpc_clients import AuthGrpcClient


async def login():
    async with grpc.aio.insecure_channel("127.0.0.1:50051") as channel:
        auth = AuthGrpcClient(channel, timeout=5.0)
        return await auth.login(email="user@example.com", password="example-password")
```

Приложение держит общий канал открытым в течение своего жизненного цикла.
Методы настройки и отключения TOTP передают чистый JWT в поле `access_token`
protobuf-запроса, без префикса `Bearer`. `verify_login` передаёт
`challenge_token` в protobuf-запросе и не требует JWT доступа.
GuestService создаёт гостя по запросу HTTP API конференций после проверки активной конференции.

## Сервисы

В `src/app/services` находятся `UserService`, `GuestService`, `AuthService` и
`TotpService`. Каждый получает соответствующий gRPC-клиент через конструктор.
Методы передают входные параметры клиенту без валидации и нормализации, затем
возвращают модели приложения из `src/app/schemas`. Входные Pydantic-схемы используются
для проверки запросов в HTTP-слое. HTTP-обработчикам
не нужны protobuf-типы или обработка gRPC-статусов.

`UserService.register_user` возвращает `UserResponse`.
`GuestService.create_guest` возвращает `GuestAccess` с гостем и парой токенов.
`AuthService.login` возвращает `TokenPair` либо `TotpLoginChallenge`,
`refresh_tokens` — `TokenPair`, `logout` — `None`.
Методы `TotpService` возвращают `TotpSetup`, `TotpConfirmation`, `TokenPair`
или `None` соответственно операции.

UUID и даты преобразуются в Python-типы, отсутствие необязательной даты отзыва
гостя сохраняется как `None`. Значения токенов и TOTP-секретов исключены из
строкового представления моделей и доступны при явной сериализации ответа.

Ошибки связи преобразуются в исключения из `exceptions/service_exceptions.py`.
Аутентификация, конфликт, отсутствие доступа, таймаут и недоступность Users
различаются; текст внутренних ошибок Users наружу не передаётся.
Некорректный protobuf-ответ приводит к `InvalidUsersResponseError`.

Преобразование ответов находится в `services/serialization.py`. Сервисы Users
используют `parse_users_response`, Conference — `parse_conference_response`.
Обе обёртки принимают protobuf-сообщение и целевую Pydantic-модель и явно задают
ошибку своего микросервиса. Общая функция `parse_response` требует параметры
ошибки и не содержит значений по умолчанию, привязанных к Users.

Проверка приглашений пока не реализована. JWT конференций проверяется gateway публичным ключом Users.
Создание нового гостя доступно только для существующей активной конференции.
Владелец TOTP-операции проверяется принимающей стороной Users.

## Проверка

Из корня проекта, используя окружение с установленными `api_gateway/requirements.txt`:

```bash
source api_gateway/venv/bin/activate
PYTHONPATH=api_gateway/src:common/generated:common/src python -m unittest discover -s api_gateway/tests -v
```

Тесты поднимают временный gRPC-сервер на localhost и не обращаются к базе данных.
Пути `api_gateway/src` и `users/src` не следует добавлять одновременно:
оба микросервиса используют пакет с именем `app` и запускаются отдельно.

## JWT и обновление сессии

Gateway извлекает Bearer-токен и проверяет его через общий `JwtTokenDecoder`
из `common/src/livekortex_common/security/jwt_token_decoder.py`. Декодер проверяет
подпись RS256, издателя, получателя, назначение и срок токена, обязательные поля
и возвращает `AccessTokenClaims`. В Gateway нет собственного verifier или копии
этой структуры. Декодер создаётся один раз в lifespan; проверка токена выполняется
при каждом запросе, результаты авторизации между запросами не кэшируются.

Настройки `JWT_PUBLIC_KEY`, `JWT_ISSUER`, `JWT_ACCESS_AUDIENCE` загружаются из
`common/.env` либо окружения. Ключ должен соответствовать приватному ключу Users.
При некорректной конфигурации Gateway не запускается. Приватный ключ не передаётся
Gateway. После изменения ключа или настроек требуется перезапуск процесса.

Обычная HTTP-авторизация не вызывает Users Authenticate. Поэтому отзыв сессии,
блокировка профиля и изменение роли не делают уже выданный JWT недействительным
в Gateway до его истечения. `AuthService.authenticate` и `AuthGrpcClient.authenticate`
доступны для явной проверки активной сессии через Users; сервис возвращает
`ActiveSessionResponse`. Обычные HTTP-зависимости их не вызывают.
При входе в конференцию отдельный запрос профиля для имени остаётся; он может
завершиться ошибкой Users и не проверяет активность сессии.

Просроченный access JWT самостоятельно не продлевается. Новую пару выдаёт
`POST /api/v1/auth/refresh` с JSON `{"refresh_token": "..."}`. Старый refresh
после ротации больше не действует; клиент должен сохранить всю новую пару.

В `frontend/lib/conference-api.ts` добавлен `ConferenceApi`. Он принимает адрес
API, текущую пару токенов и callback сохранения новой пары. Перед созданием или
входом обновляет JWT, если до окончания осталось не больше 60 секунд, объединяет
параллельные обновления в одном экземпляре клиента и один раз повторяет запрос
после 401. Отказ refresh требует повторного входа. Callback должен сохранять
новую пару; используйте один экземпляр клиента для сессии.

Это обновление при обращении к API, без фонового таймера. Экраны входа фронтенда
пока являются макетами и ещё не связаны с серверной авторизацией; автоматическое
обновление применяется при использовании `ConferenceApi`, а не во всём UI.

## Аутентификация HTTP-маршрутов

`verified_access_token` получает строку через `raw_access_token`, вызывает общий
`decode_access_token` и возвращает `AccessTokenClaims`. Ошибка токена становится
HTTP 401. Политики операций и ограничения комнаты гостя остаются в сервисе.
`user_access_token` и `guest_access_token` используют эту же зависимость,
проверяют соответственно `role=user` или `role=guest` и возвращают исходный токен.
Ограничения ролей не изменены при миграции.
TOTP-операции передают токен в Users, где принимающая сторона продолжает
проверять сессию перед выполнением защищённой операции.

## Зависимости и изоляция

Рабочее окружение gateway — `api_gateway/venv`, без `--system-site-packages`.
Зависимости Users (SQLAlchemy, psycopg, Alembic, pwdlib, pyotp) для gateway
не устанавливаются. `requirements.txt` перечисляет используемые пакеты и фиксирует
OpenTelemetry API на версии, совместимой с зафиксированной версией FastAPI.
Генератор protobuf находится
в `common/requirements-dev.txt` и не входит в runtime-зависимости сервисов.

## gRPC микросервиса Conference

`grpc_clients/conference_grpc_client.py` содержит `ConferenceGrpcClient` для всех
семи RPC из `common/proto/lk/conferences/v1/conferences.proto`:
`create_conference_by_user`, `get_conference_by_id`, `get_active_conference_by_short_id`,
`update_conference_name`, `update_conference_description`, `deactivate_conference_by_user`,
`get_join_token_to_active_conference`.

Создание вызывает RPC `CreateConferenceByUser`, деактивация — `DeactivateConferenceByUser`.
Сервис получает `owner_id` и `started_by_id` из `subject_id` проверенного JWT пользователя;
ID инициатора не принимается от HTTP-клиента. HTTP-пути переименованы в
`/create-conference-by-user` и `/{conference_id}/deactivate-by-user`.
Входная схема создания — `ConferenceCreateByUserRequest`: поля `name` и `description`.
Прежние пути удалены без совместимых алиасов. Для фронтенда требуется смена
адресов этих двух запросов; сам фронтенд в рамках обновления не изменяется.

`services/conference_service.py` содержит `ConferenceService`. Методы принимают
`principal` и параметры операции. Входные HTTP-схемы должны проверять форму
этих параметров; сервис не создаёт повторно входные Pydantic-модели.
HTTP-зависимость использует общий декодер JWT без вызова Users Authenticate.
В Conference передаются отдельные `owner_id`/`user_id`, а имя для подключения
берётся из актуального профиля Users.
Для выдачи токена `ConferenceService` получает профиль по `principal.subject_id`
через `UserService.get_user_by_id` или `GuestService.get_guest_by_id` в зависимости
от `subject_type`. В gRPC-запрос передаётся `display_name` полученного профиля;
в `AccessTokenClaims` поля имени нет.
Оба сервиса внедряются в конструктор и переиспользуются из состояния приложения.
Если профиль не получен или ответ некорректен, запрос токена в Conference не выполняется.
JWT приложения и объект principal в protobuf-запрос не передаются.

Сервис доступен как `app.state.conference_service` и через зависимость
`get_conference_service`. Его отдельный gRPC-канал открывается и закрывается
в lifespan приложения. `CONFERENCE_GRPC_TARGET` по умолчанию равен
`127.0.0.1:50052`, `CONFERENCE_GRPC_TIMEOUT_SECONDS` — `5`.
В Compose адрес по умолчанию — `host.docker.internal:50052`; его можно заменить
через `CONFERENCE_DOCKER_GRPC_TARGET`. Для доступа из контейнера сервер Conference
должен слушать доступный контейнеру интерфейс. gRPC-соединение предназначено для
доверенной внутренней сети, как и текущее соединение с Users.

Ответы преобразуются в `ConferenceDetails` и `ConferenceJoinDetails`.
Ошибки доступности, таймаута и некорректного ответа Conference переводятся
в отдельные исключения gateway и HTTP-статусы 503, 504 и 502 соответственно.
Семь авторизованных HTTP-операций конференций используют этот сервис и gRPC-контракт.
Публичное создание гостя сначала проверяет конференцию через этот контракт, затем вызывает GuestService.

## Запуск Gateway через Docker Compose

`api_gateway/docker-compose.yml` содержит только API Gateway. Dockerfile собирается
из корня репозитория и включает готовые контракты из `common/generated`.
Compose Gateway загружает `common/.env` после собственного `.env`; публичный
ключ передаётся через окружение. Dockerfile включает `common/src`.
В общей сети Users доступен как `users:50051`.
Полные команды запуска отдельных Compose приведены в корневом README.
