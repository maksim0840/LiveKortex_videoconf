1) DEV сервер livekit
```
./bin/livekit-server --dev
```

2) сервис выдачи токенов доступа к конференции
`main.py`

3) тестовый фронт
```
https://meet.livekit.io/?tab=custom
```

4) локальный фронтенд LiveKit Meet (Next.js)

Из корня проекта перейдите в папку фронтенда:
```bash
cd frontend
```

При первом запуске установите зависимости (нужны Node.js и pnpm):
```bash
pnpm install
```

Создайте `frontend/.env.local` по образцу `frontend/.env.example` и заполните `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, `LIVEKIT_URL` данными вашего LiveKit-сервера. Если файл уже настроен, повторно создавать его не нужно. Не добавляйте `.env.local` с секретами в Git.

Запустите сервер разработки из папки `frontend`:
```bash
pnpm dev --port 3001
```

Откройте http://localhost:3001. Порт 3001 выбран, чтобы не пересекаться с Python API на порту 3000. Для звонков LiveKit-сервер должен работать в отдельном терминале.

Выдачу токенов выполняет Python API Gateway после проверки JWT и активной сессии в Users. Next.js `/api/connection-details` передаёт Bearer JWT в gateway; его адрес задаёт `API_GATEWAY_URL`. Старый экран звонка ещё не передаёт JWT, поэтому для звонков требуется подключение авторизации к интерфейсу. Старый `/getToken` закрыт (410), демонстрационные маршруты записи закрыты (501) до проверки прав организатора.


5) микросервис Users (gRPC, вместо HTTP)

Из корня проекта, при запущенной базе Users:
```bash
source users/venv/bin/activate
python -m pip install -r users/requirements.txt
PYTHONPATH=users/src:common/generated python -m app.main
```

Локальный адрес: `127.0.0.1:50051`. Обработчики находятся в `users/src/app/grpc_api`.
Gateway подключён через gRPC; Users выдаёт JWT и refresh-токены, обновляет и отзывает сессии. Защищённые операции проверяют активность сессии через `AuthService.Authenticate`. Отдельный HTTP-маршрут создания гостя удалён. Создание конференции гостем доступно через `/api/v1/conferences/create-conference-and-guest` и возвращает комнату, гостя и токены. Гостевой вход через `/api/v1/conferences/guest-access` принимает имя гостя и существующей комнаты и возвращает данные гостя, токены приложения и LiveKit. Проверка приглашений пока отсутствует. Подробности запуска и контрактов — в `api_gateway/README.md` и `users/README.md`.

## Запуск через отдельные Docker Compose

Каждый Compose содержит ровно один сервис:

| Сервис | Dockerfile | Compose |
| --- | --- | --- |
| Users | `users/Dockerfile` | `users/docker-compose.yml` |
| API Gateway | `api_gateway/Dockerfile` | `api_gateway/docker-compose.yml` |
| Frontend | `frontend/Dockerfile` | `frontend/docker-compose.yml` |
| PostgreSQL | Готовый образ PostgreSQL | `users/postgres/docker-compose.yml` |
| LiveKit | Готовый образ LiveKit | `livekit_server/docker-compose.yml` |
| Nginx | Готовый образ Nginx | `docker-compose.yml` в корне |

Команды ниже выполняются из корня проекта. Нужны Docker Engine и Docker Compose
с поддержкой `env_file.required` (Compose 2.24 или новее).

Создайте `users/.env`, `api_gateway/.env` и при необходимости
`frontend/.env.local` по соответствующим примерам, если этих файлов ещё нет.
В Users заполните настройки базы, `JWT_PRIVATE_KEY` (RSA PEM) и
`TOTP_ENCRYPTION_KEY` (Fernet). Публичный ключ от того же RSA-ключа должен
находиться в `JWT_PUBLIC_KEY` файла `api_gateway/.env`. В gateway заполните
`LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` и `LIVEKIT_URL` для своего LiveKit.
Секреты и файлы окружения в образы не копируются; публичный ключ передаётся
в gateway через окружение.

Один раз создайте общую сеть:

```bash
docker network create livekortex
```

Если сеть уже существует, повторно создавать её не нужно. Затем отдельно
запустите базу и три приложения:

```bash
docker compose --env-file users/.env -f users/postgres/docker-compose.yml up -d --wait
docker compose --env-file users/.env -f users/docker-compose.yml up -d --build --wait
docker compose --env-file api_gateway/.env -f api_gateway/docker-compose.yml up -d --build --wait
docker compose -f frontend/docker-compose.yml up -d --build --wait
```

Users автоматически выполняет Alembic-миграции перед запуском gRPC. База должна
быть доступна до запуска Users. Остановите нативные процессы этих приложений,
если они уже занимают порты. Рабочие адреса:

- Frontend: `http://localhost:3001`.
- Gateway и Swagger: `http://localhost:3000/docs`.
- Users gRPC: `127.0.0.1:50051`.
- PostgreSQL для доступа с хоста: `127.0.0.1:5433`.

Внутри сети frontend обращается к `http://api-gateway:3000`, gateway — к
`users:50051`, Users — к `postgres:5432`. Настройки контейнерных соединений
переопределяют локальные адреса из `.env`. Для внешней базы задайте
`POSTGRES_DOCKER_HOST` и `POSTGRES_DOCKER_PORT` в `users/.env`.

LiveKit запускается своим существующим Compose. Gateway обращается к нему по
`LIVEKIT_API_URL`, по умолчанию `http://host.docker.internal:7880`. Это адрес
управляющего API из контейнера. `LIVEKIT_URL` — отдельный публичный адрес для
браузера, например `ws://localhost:7880` при работе на этой машине либо
`wss://livekit.example.com` для удалённого браузера. Эти адреса не взаимозаменяемы.
Для другой схемы размещения задайте `LIVEKIT_API_URL` в `api_gateway/.env`.

Другую общую сеть можно выбрать переменной `LIVEKORTEX_NETWORK`, предварительно
создав её. Хостовые порты настраиваются через `USERS_GRPC_PORT`, `GATEWAY_PORT`,
`FRONTEND_PORT` и `POSTGRES_PORT`. Frontend использует `frontend/.env.local` для
runtime-параметров; переменные `NEXT_PUBLIC_SHOW_SETTINGS_MENU` и
`NEXT_PUBLIC_LK_RECORD_ENDPOINT` передаются на этапе сборки. Чтобы применить
их из файла, добавьте `--env-file frontend/.env.local` к команде сборки frontend.

Для остановки каждого приложения выполняется его собственный `down`, например:

```bash
docker compose --env-file api_gateway/.env -f api_gateway/docker-compose.yml down
```

Прежний Compose PostgreSQL перенесён из `users/docker-compose.yml` в
`users/postgres/docker-compose.yml`. Имя проекта `lk-users` и том
`lk-users_postgres_data` сохранены. Для базы используйте новый путь; не выполняйте
`down -v`, если хотите сохранить данные. В Kubernetes миграции следует запускать
отдельной задачей перед масштабированием Users; здесь Compose запускает один
экземпляр каждого приложения.


## HTTPS/WSS через Nginx

Корневой `docker-compose.yml` запускает только Nginx. Compose приложений остаются
отдельными. Схема рассчитана на один Linux-сервер: Nginx использует host networking
и обращается к опубликованным на `127.0.0.1` портам Frontend и Gateway, а также
к LiveKit на этом же хосте. Это позволяет оставить внутренние HTTP-соединения.

| Внешний адрес | Куда Nginx передаёт запрос |
| --- | --- |
| `https://meet.example.com/` | Frontend: `http://127.0.0.1:3001` |
| `https://meet.example.com/api/v1/…` | Gateway: `http://127.0.0.1:3000/api/v1/…` |
| `https://livekit.example.com/` и `wss://livekit.example.com/` | LiveKit: `http://127.0.0.1:7880` с поддержкой WebSocket |

Маршруты Next.js `/api/auth/…` и `/api/conferences/…` остаются во Frontend;
он обращается к Gateway по внутреннему `http://api-gateway:3000`. Префикс
`/api/v1/` Nginx передаёт непосредственно Gateway, сохраняя исходный путь.
HTTP-запросы снаружи перенаправляются на HTTPS, кроме проверки сертификатов ACME.

### Домены и адреса приложений

Настройте DNS-записи `meet.example.com` и `livekit.example.com` на публичный IP
сервера. Если используется AAAA, IPv6 также должен вести на этот сервер и работать.
Порт `80/TCP` нужен для выдачи и продления сертификата, `443/TCP` — для HTTPS/WSS.
Команды ниже выполняются из корня проекта.

```bash
cp .env.example .env
```

Замените `APP_DOMAIN` и `LIVEKIT_DOMAIN` своими доменами без `https://`, портов
и путей. Домены должны различаться. Остальные значения соответствуют текущим
Compose; если меняете порты приложений, синхронизируйте их с корневым `.env`.
Не перезаписывайте уже настроенные файлы окружения приложений.

В `api_gateway/.env` задайте публичный и внутренний адреса раздельно:

```dotenv
LIVEKIT_URL=wss://livekit.example.com
LIVEKIT_API_URL=http://host.docker.internal:7880
```

`LIVEKIT_URL` Gateway возвращает браузеру для подключения. `LIVEKIT_API_URL`
используется сервером для создания и управления комнатами. Значения API key/secret
должны совпадать с LiveKit. В `frontend/.env.local` при наличии `LIVEKIT_URL` также
укажите `wss://livekit.example.com`; `API_GATEWAY_URL` в Docker остаётся внутренним
HTTP-адресом. Настройки не переводят внутренние запросы на публичный HTTPS-домен.
После изменения окружения пересоздайте затронутые контейнеры их Compose-командами.

### Первый сертификат и запуск

Сначала запустите PostgreSQL, Users, Gateway, Frontend и LiveKit по инструкциям
выше и в `livekit_server/README.md`. Освободите порты 80 и 443 от другого прокси.
Bootstrap-конфигурация временно обслуживает только ACME, прочие запросы получают
503. Сертификат для обоих доменов сохраняется под общим именем `livekortex`.

```bash
mkdir -p nginx/certbot/conf nginx/certbot/www
NGINX_TEMPLATE=./nginx/http.conf.template docker compose --env-file .env -f docker-compose.yml up -d
```

Получите сертификат, подставив реальные email и оба домена из корневого `.env`:

```bash
docker run --rm \
  -v "$(pwd)/nginx/certbot/conf:/etc/letsencrypt" \
  -v "$(pwd)/nginx/certbot/www:/var/www/certbot" \
  certbot/certbot:latest certonly --webroot -w /var/www/certbot \
  --cert-name livekortex \
  --email admin@example.com --agree-tos --non-interactive \
  -d meet.example.com -d livekit.example.com
```

Теперь включите основную HTTPS-конфигурацию:

```bash
docker compose --env-file .env -f docker-compose.yml up -d --force-recreate
docker compose --env-file .env -f docker-compose.yml exec -T nginx nginx -t
docker compose --env-file .env -f docker-compose.yml logs --tail=50 nginx
```

Не сохраняйте `NGINX_TEMPLATE=./nginx/http.conf.template` в `.env`: это временный
режим только для первого сертификата. Без сертификата основная TLS-конфигурация
не запустится. Каталог `nginx/certbot/` исключён из Git; приватный ключ нельзя
публиковать. В контейнер Nginx сертификаты подключены только для чтения.
Конфигурации Nginx находятся в `nginx/http.conf.template` и
`nginx/https.conf.template`; переменные подставляет официальный образ при старте.
После изменения шаблона повторите `up -d --force-recreate`, чтобы его обработать.

### Автоматическое продление

Скрипт продлевает сертификат через тот же ACME webroot, проверяет конфигурацию
и перезагружает Nginx без остановки соединений:

```bash
sh nginx/renew-certificates.sh
```

Добавьте запуск дважды в сутки через `crontab -e` пользователя с доступом к Docker.
Вместо `/absolute/path/LiveKortex_videoconf` укажите фактический путь проекта;
`/snap/bin` включён для установки Docker через Snap.

```cron
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/snap/bin
0 3,15 * * * /bin/sh /absolute/path/LiveKortex_videoconf/nginx/renew-certificates.sh >> /absolute/path/LiveKortex_videoconf/nginx/renewal.log 2>&1
```

Certbot обновляет сертификат только при приближении срока окончания. Сам скрипт
не устанавливает cron: расписание нужно добавить на сервере. Проверка процедуры
продления без замены рабочего сертификата:

```bash
docker run --rm \
  -v "$(pwd)/nginx/certbot/conf:/etc/letsencrypt" \
  -v "$(pwd)/nginx/certbot/www:/var/www/certbot" \
  certbot/certbot:latest renew --webroot -w /var/www/certbot --dry-run
```

### Медиапорты LiveKit

Nginx обслуживает HTTP API и WebSocket-сигнализацию. Аудио/видео WebRTC идут
не через этот HTTP-прокси: для текущей конфигурации LiveKit снаружи нужны
`7881/TCP` и `7882/UDP`. Медиа используют шифрование WebRTC, даже когда внутренний
управляющий API работает по HTTP. Убедитесь, что LiveKit сообщает клиентам
доступный публичный IP (`rtc.use_external_ip: true` уже задан в его Compose).

Не открывайте в интернет `3000`, `3001`, `50051`, `5433` и `7880`. Первые четыре
Compose публикуют только на loopback. LiveKit использует host networking и слушает
7880 на хосте: ограничьте внешний доступ к нему firewall сервера/провайдера,
сохранив доступ с loopback и Docker-сети Gateway. Внутренний HTTP допустим здесь,
поскольку приложения размещены на одном доверенном сервере. При размещении на
разных серверах защиту внутренней сети нужно настроить отдельно.

TURN для сетей, блокирующих прямые WebRTC-соединения, этим Nginx не настраивается;
это отдельная конфигурация LiveKit. В такой сети успешное HTTPS-подключение ещё
не гарантирует прохождение аудио/видео.

Источники: [Nginx WebSocket proxying](https://nginx.org/en/docs/http/websocket.html),
[LiveKit deployment](https://docs.livekit.io/transport/self-hosting/deployment/),
[LiveKit ports](https://docs.livekit.io/transport/self-hosting/ports-firewall/),
[Certbot Docker](https://eff-certbot.readthedocs.io/en/stable/install.html#alternative-1-docker).
