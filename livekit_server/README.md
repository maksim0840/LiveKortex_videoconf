# LiveKit Server

`docker-compose.yml` запускает официальный образ `livekit/livekit-server:v1.13.10`.
Версия совпадает с ранее использовавшимся бинарным файлом.
Используется host networking для Linux. Отдельный файл конфигурации не требуется:
базовые параметры передаются через `LIVEKIT_CONFIG`.

## Подготовка

Из корня проекта:

```bash
cp livekit_server/.env.example livekit_server/.env
```

Заполните `LIVEKIT_API_KEY` и `LIVEKIT_API_SECRET`. Секрет должен быть случайным,
длиной не менее 32 символов. Случайные значения можно получить командой:

```bash
python3 -c 'import secrets; print(secrets.token_hex(32))'
```

Те же ключ и секрет должны использоваться в `api_gateway/.env` и, пока фронтенд
сам выдаёт токены, в `frontend/.env.local`. Значения `devkey` и `secret` из режима
разработки замените перед использованием этого Compose.
Файл `.env` уже исключён из Git общим `.gitignore`.

## Запуск

Перед запуском контейнера остановите прежний процесс LiveKit, использующий те же порты.

```bash
docker compose --env-file livekit_server/.env -f livekit_server/docker-compose.yml config --quiet
docker compose --env-file livekit_server/.env -f livekit_server/docker-compose.yml up -d
```

Просмотр логов и остановка:

```bash
docker compose --env-file livekit_server/.env -f livekit_server/docker-compose.yml logs -f livekit
docker compose --env-file livekit_server/.env -f livekit_server/docker-compose.yml down
```

Используемые порты: `7880/TCP` для API и WebSocket, `7881/TCP` для WebRTC по TCP,
`7882/UDP` для WebRTC UDP mux. При host networking отдельный раздел `ports` не нужен.
После первого запуска Docker перезапускает контейнер согласно `unless-stopped`.

Это базовый запуск сервера без режима `--dev`. HTTPS/WSS и домены настраиваются
корневым Nginx Compose по разделу «HTTPS/WSS через Nginx» в `../README.md`.
Gateway обращается к LiveKit по внутреннему HTTP, браузер — по публичному WSS.
TURN требует отдельной настройки и в этом Compose пока не включён.

В `LIVEKIT_CONFIG` установлено `room.auto_create: false`. Комнаты создаются
явно через API gateway; токен подключения не должен содержать разрешение
`room_create=True`. Если комната отсутствует или уже закрылась, LiveKit отклоняет
подключение и не создаёт её заново. После изменения Compose настройки применяются
повторным `docker compose ... up -d`; контейнер будет пересоздан.

## Источники и лицензия

Compose адаптирован для проекта по официальным руководствам:

- [Развёртывание LiveKit и LIVEKIT_CONFIG](https://docs.livekit.io/transport/self-hosting/deployment/)
- [Официальная схема Docker Compose для VM](https://docs.livekit.io/transport/self-hosting/vm/)
- [Порты LiveKit](https://docs.livekit.io/transport/self-hosting/ports-firewall/)

LiveKit Server распространяется по [Apache License 2.0](https://github.com/livekit/livekit/blob/master/LICENSE).
Отдельную платную лицензию LiveKit Server для self-hosted запуска покупать не требуется.
Копия лицензии уже находится в `LICENSE`; при распространении соблюдаются её условия
сохранения лицензии и уведомлений. LiveKit Cloud является отдельным хостинговым сервисом.
