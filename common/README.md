## Генерация gRPC-контрактов

Инструменты генерации отделены от runtime-зависимостей микросервисов.
Из корня проекта:

```bash
python3 -m venv common/.venv
common/.venv/bin/python -m pip install -r common/requirements-dev.txt
common/.venv/bin/python -m grpc_tools.protoc \
  -I common/proto \
  --python_out=common/generated \
  --grpc_python_out=common/generated \
  common/proto/lk/users/v1/*.proto \
  common/proto/lk/conferences/v1/*.proto
```

Сгенерированные файлы находятся в `common/generated/lk/users/v1/`
и `common/generated/lk/conferences/v1/`.
Users, Conferences и API Gateway используют эти файлы через `PYTHONPATH`, без
установки `grpcio-tools` в свои рабочие окружения. При обновлении генератора
согласуйте минимальные версии `grpcio` и `protobuf` в микросервисах.

Для генерации только контрактов конференций:

```bash
common/.venv/bin/python -m grpc_tools.protoc \
  -I common/proto \
  --python_out=common/generated \
  --grpc_python_out=common/generated \
  common/proto/lk/conferences/v1/*.proto
```

`ConferencesService` описывает операции `ConferenceService`. Создание и удаление
комнат напрямую через внутренний `LiveKitService` отдельными RPC не публикуются.
UUID передаются строками, даты — `google.protobuf.Timestamp`. Сервер преобразует
отсутствующее описание в запросе создания в пустую строку. В БД и ответах описание
всегда является строкой. В `UpdateConferenceDescriptionRequest` новое значение
сохраняется без специальной логики удаления. Пустая строка сохраняется как пустая строка.


## Общая проверка JWT

Пакет `common/src/livekortex_common` используется Users и API Gateway.
Gateway проверяет JWT локально и использует общую структуру `AccessTokenClaims`.
`security/jwt_token_decoder.py` содержит `JwtTokenDecoder`, `AccessTokenClaims`
и общие проверки `decode_claims`; `exceptions/security_exceptions.py` — `InvalidAccessTokenError`.
Декодер создаётся без аргументов: `JwtTokenDecoder()`. Настройки загружает
`config/token_config.py` из `common/.env` независимо от текущей рабочей папки.
Переменные окружения имеют приоритет над файлом. Проверка сессии в базе остаётся в Users.

Скопируйте `common/.env.example` в `common/.env` и замените `JWT_PUBLIC_KEY`
публичным RSA-ключом, соответствующим приватному ключу подписи Users. PEM нужно
поместить в одинарные кавычки с настоящими переносами строк. `JWT_ISSUER` и
`JWT_ACCESS_AUDIENCE` должны совпадать с параметрами выпуска JWT в Users.
Файл `.env` исключён из Git и Docker build context. Приватный ключ в common не хранится.

Для локального запуска добавьте `common/src` в `PYTHONPATH` вместе с исходниками
сервиса и `common/generated`. Например, из корня проекта:

```bash
PYTHONPATH=users/src:common/generated:common/src users/venv/bin/python -m app.main
PYTHONPATH=api_gateway/src:common/generated:common/src api_gateway/venv/bin/python -m app.main
```

Пакету нужны `PyJWT[crypto]` и `pydantic-settings`; зависимости входят
в requirements Users и Gateway. Их Dockerfile копируют `common/src` и добавляют
его в `PYTHONPATH`. Оба Compose загружают `common/.env` после собственного файла
окружения сервиса. В контейнере значения поступают через окружение; сам `.env`
в образ не копируется. Другой путь можно выбрать через `COMMON_ENV_FILE`
(относительно папки соответствующего Compose). После изменения настроек
пересоздайте контейнер. Gateway не запрашивает актуальный статус сессии для
каждой проверки JWT: отзыв сессии и изменение роли не учитываются до истечения
токена. Принимающая сторона Users продолжает проверять сессии для своих
защищённых операций.
