<a href="https://livekit.io/">
  <img src="./.github/assets/livekit-mark.png" alt="LiveKit logo" width="100" height="100">
</a>

# LiveKit Meet

<p>
  <a href="https://meet.livekit.io"><strong>Try the demo</strong></a>
  •
  <a href="https://github.com/livekit/components-js">LiveKit Components</a>
  •
  <a href="https://docs.livekit.io/">LiveKit Docs</a>
  •
  <a href="https://livekit.io/cloud">LiveKit Cloud</a>
  •
  <a href="https://blog.livekit.io/">Blog</a>
</p>

<br>

LiveKit Meet is an open source video conferencing app built on [LiveKit Components](https://github.com/livekit/components-js), [LiveKit Cloud](https://cloud.livekit.io/), and Next.js. It's been completely redesigned from the ground up using our new components library.

![LiveKit Meet screenshot](./.github/assets/livekit-meet.jpg)

## Tech Stack

- This is a [Next.js](https://nextjs.org/) project bootstrapped with [`create-next-app`](https://github.com/vercel/next.js/tree/canary/packages/create-next-app).
- App is built with [@livekit/components-react](https://github.com/livekit/components-js/) library.

## Demo

Give it a try at https://meet.livekit.io.

## Dev Setup

Steps to get a local dev setup up and running:

1. Run `pnpm install` to install all dependencies.
2. Copy `.env.example` in the project root and rename it to `.env.local`.
3. Update the missing environment variables in the newly created `.env.local` file.
4. Run `pnpm dev` to start the development server and visit [http://localhost:3000](http://localhost:3000) to see the result.
5. Start development 🎉

## Авторизация через API Gateway

Для локальной разработки укажите `API_GATEWAY_URL=http://127.0.0.1:3000` в
`.env.local` и запускайте Next.js на другом порту: `pnpm dev --port 3001`.
Gateway и Users должны быть запущены отдельно. Публичный адрес Gateway и CORS
для браузера не требуются: запросы выполняет серверная часть Next.js.

Страницы `/register` и `/login` используют `POST /api/v1/auth/register`,
`/login`, `/refresh`, `/logout`. При регистрации также передаётся обязательное
`display_name`. После создания аккаунта открывается форма входа. Если включена
двухфакторная аутентификация, вход завершается через `/api/v1/auth/totp/verify`.

В браузере хранится только случайный идентификатор сессии в HttpOnly-cookie
с SameSite=Strict (Secure при HTTPS). JWT и refresh-токен остаются на сервере.
JWT обновляется за минуту до истечения, а после ответа 401 защищённый запрос
повторяется один раз с новой парой токенов. Параллельные обновления одной
сессии объединяются; выход использует последний refresh-токен. Ошибки сети
и 5xx не запускают обновление и не удаляют сессию. При отказе обновления с 401
или 403 требуется повторный вход. Выход при недоступном Gateway показывает
ошибку и позволяет повторить отзыв сессии.

Текущий `AuthSessions` хранит сессии в памяти одного процесса Next.js.
Перезагрузка страницы сохраняет вход, перезапуск процесса требует войти снова.
Для нескольких экземпляров Next.js или сохранения входа между перезапусками
нужно заменить хранилище общим постоянным хранилищем с блокировкой ротации
refresh-токена. Текущую реализацию нельзя распределять между несколькими
процессами без такого хранилища.

Состояние входа проверяется при открытии страницы, возвращении во вкладку и
перед истечением JWT. Вход и выход синхронизируются между вкладками.
`POST /api/conferences/join-token` принимает `room_name` в JSON и сессионную cookie и использует тот же
механизм обновления токенов; поддержка явно переданного Bearer-токена сохранена.
Остальные будущие защищённые серверные маршруты должны выполнять запросы
через `authSessions.request`, а не обращаться к Gateway напрямую.

После создания браузер явно отправляет `POST /api/conferences/join-token`.
Сервер Next.js вызывает `POST /api/v1/conferences/join-token` на Gateway.
Полученный `participant_token` сохраняется в памяти React вместе с адресом
LiveKit, передаётся странице комнаты и используется SDK для подключения.
Старый GET `/api/connection-details` оставлен для совместимости; текущий
сценарий создания и подключения его не вызывает.

## Создание и подключение к конференциям

Кнопка «Создать конференцию» открывает окно гостя, если пользователь не вошёл
в постоянный аккаунт. В окне доступны имя, флажок «Запомнить моё имя»,
«Продолжить» и переход на `/register`. Имя сохраняется в localStorage только
при выбранном флажке. Для вошедшего пользователя создание запускается сразу.

Для авторизованного пользователя выполняются два последовательных запроса:
`POST /api/v1/conferences/create-conference` с JWT приложения, затем
`POST /api/v1/conferences/join-token` с JWT и полученным `room_name`.
Имя комнаты генерирует Gateway. Next.js выполняет эти запросы через
сессионную cookie и общий механизм обновления JWT.

После ответа join-token открывается `/rooms/<room_name>`, и LiveKit SDK
подключается к `server_url` с `participant_token`. Ручной ввод адреса, токена
или имени участника не требуется. Имя участника определяет Users.
Токен LiveKit передаётся между экранами в памяти React и не попадает в URL.
При открытии ссылки `/rooms/<room_name>` постоянный пользователь автоматически
получает токен через `/api/v1/conferences/join-token` с `access_token` и
`room_name`. При наличии постоянной и гостевой cookie используется постоянный
аккаунт.

Пользователь без постоянного аккаунта видит окно ввода имени. После подтверждения
браузер отправляет `POST /api/conferences/new-guest/join-token` с `room_name` и
`display_name`, а Next.js вызывает одноимённый метод Gateway под `/api/v1`.
В ответе Gateway уже есть `conference`, `guest`, `tokens` и `connection`:
приложение сохраняет гостевую сессию на сервере и сразу подключает SDK по
`connection.server_url` и `connection.participant_token`. Дополнительный
join-token и создание комнаты для этого сценария не требуются. Кнопка входа
открывает форму авторизации в той же странице и после входа продолжает
подключение к указанной комнате.

При повторном открытии ссылки или перезагрузке для гостя снова появляется окно
имени. После успешного получения гостевого токена повторная попытка подключения
в той же странице использует обычный join-token и ту же гостевую сессию.
Ответ 404 показывает, что конференция не найдена или завершена.

Микрофон и камера изначально выключены и включаются через панель LiveKit.
При выходе со страницы SDK отключает комнату и останавливает локальные треки.
Если join-token не удалось получить после создания, кнопка повторяет только
подключение к уже созданной комнате. При ошибке подключения LiveKit можно
повторить запрос с новым токеном или вернуться на главную.

Для полного сценария должны работать Users, API Gateway и LiveKit Server.
`LIVEKIT_URL` в Gateway должен содержать доступный браузеру WebSocket-адрес
LiveKit (`ws://` или `wss://`); `API_GATEWAY_URL` в Next.js — HTTP-адрес Gateway.

Для создания гостем Next.js вызывает `/api/v1/conferences/new-guest/create-conference`
с `display_name`, сохраняет полученную пару токенов в отдельной серверной
гостевой сессии и выдаёт HttpOnly-cookie. Затем вызывается обычный
`/api/v1/conferences/join-token` с JWT созданного гостя и именем комнаты.
Повторная попытка подключения в той же странице использует эту же гостевую
сессию; второй гость не создаётся. `/new-guest/join-token` используется только
для входа нового гостя по ссылке на существующую комнату.
Гостевая сессия ограничена своей комнатой, обновляется общим механизмом refresh
и не предоставляет доступ к профилю постоянного аккаунта. При следующем нажатии
«Создать конференцию» без постоянного аккаунта окно гостя открывается снова.

## Проверка контрактов Gateway

Все обращения к Gateway выполняются методом POST с JSON. В таблице пути Gateway
указаны относительно `/api/v1`.

| Запрос браузера                         | Маршрут Gateway                            | JSON для Gateway                    |
| --------------------------------------- | ------------------------------------------ | ----------------------------------- |
| `/api/auth/register`                    | `/auth/register`                           | `email`, `password`, `display_name` |
| `/api/auth/login`                       | `/auth/login`                              | `email`, `password`                 |
| `/api/auth/totp/verify`                 | `/auth/totp/verify`                        | `challenge_token`, `code`           |
| `/api/auth/refresh`                     | `/auth/refresh`                            | `refresh_token`                     |
| `/api/auth/logout`                      | `/auth/logout`                             | `refresh_token`                     |
| `/api/conferences/create`               | `/conferences/create-conference`           | `access_token`                      |
| `/api/conferences/guest-create`         | `/conferences/new-guest/create-conference` | `display_name`                      |
| `/api/conferences/join-token`           | `/conferences/join-token`                  | `access_token`, `room_name`         |
| `/api/conferences/new-guest/join-token` | `/conferences/new-guest/join-token`        | `room_name`, `display_name`         |

Браузер передаёт сессионную cookie; Next.js подставляет JWT или refresh-токен из
серверной сессии. `GET /api/auth/session` проверяет эту сессию локально и при
необходимости вызывает refresh. Отдельного `/auth/session` на Gateway нет.

`pnpm test` проверяет создание, автоматическое подключение, обновление токенов,
выход, ошибки и разделение гостевых и постоянных сессий.

Для дополнительной проверки установите Python-зависимости из
`api_gateway/requirements.txt` в виртуальное окружение и из папки `frontend`
выполните:

```bash
GATEWAY_CONTRACT_PYTHON=/absolute/path/to/venv/bin/python pnpm test:contracts
```

Если переменная не задана, используется `../venv/bin/python`, если он существует,
иначе `python3`. Проверка собирает исходящие запросы настоящих обработчиков
Next.js и вспомогательного клиента, сверяет HTTP-методы и маршруты с OpenAPI
Gateway, а тела запросов и тестовые ответы — с его моделями Pydantic. Проверяются
также оба варианта ответа login и пустой ответ logout с кодом 204. Ответы Gateway
в этом тесте подменяются; работающие Users, Gateway и LiveKit ему не нужны.

Сценарий создания конференции не вызывает `/conferences/new-guest/join-token`:
для него остаётся последовательность create-conference и обычный join-token. Настройка,
подтверждение и отключение TOTP (`/auth/totp/setup`, `/confirm`, `/disable`)
пока не подключены к интерфейсу.

## Docker Compose

`frontend/docker-compose.yml` запускает только frontend. Многостадийный Dockerfile
устанавливает зависимости по `pnpm-lock.yaml` и собирает Next.js в режиме
`standalone`. Runtime-образ работает от пользователя `node` и содержит только
необходимые для запуска файлы, статические ресурсы и `public`.
Внутренний адрес gateway — `http://api-gateway:3000`; браузер открывает
`http://localhost:3001`. Порядок запуска общей сети и отдельных Compose находится
в корневом README. Для внешнего gateway можно задать `API_GATEWAY_DOCKER_URL`.

Во время создания конференции, получения токена, перехода на `/rooms/...`
и начального подключения LiveKit показывается единый полноэкранный спиннер.
Окончание API-запроса не снимает состояние загрузки до смены страницы.
При ошибке возвращаются доступные действия и форма гостя с сохранённым именем.
