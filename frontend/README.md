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

В `.env.local` укажите `API_GATEWAY_URL=http://127.0.0.1:3000` и запускайте
Next.js на другом порту: `pnpm dev --port 3001`. Запросы к Gateway выполняет
серверная часть Next.js. JWT и refresh-токен хранятся в серверной BFF-сессии;
браузер получает только случайный идентификатор в HttpOnly-cookie с
SameSite=Strict (Secure при HTTPS).

Регистрация передаёт `email`, `password`, `display_name`, затем открывает вход.
Вход поддерживает TOTP challenge и `/api/v1/auth/totp/verify`. JWT обновляется
за минуту до истечения, а после 401 защищённый запрос повторяется один раз с
новым Bearer JWT. Параллельные обновления объединяются. Выход отзывает последний
refresh-токен. Ошибки сети и 5xx сохраняют сессию для повторной попытки.

Сессии находятся в памяти одного процесса Next.js. Перезапуск требует войти
снова. Для нескольких экземпляров нужно общее постоянное хранилище с блокировкой
ротации refresh-токена. Вход и выход синхронизируются между вкладками.

## Создание и подключение к конференциям

На главной странице расположены обязательное название, необязательное описание
и кнопка создания. При открытии страницы название выбирается из готовых фраз,
а кнопка рядом предлагает другой вариант. Название можно изменить вручную;
пустая строка и пробелы блокируют создание. Описание изначально пустое.
Введённые данные сохраняются при авторизации и повторной попытке после ошибки.

Создавать конференции могут только постоянные пользователи с активной сессией.
Для неавторизованного пользователя кнопка открывает форму входа и регистрации.
После входа создание продолжается с введёнными названием и описанием.

Порядок обращений к Gateway:

1. `POST /api/v1/conference/create-conference-by-user` с `{name, description}`.
2. Из ответа `ConferenceDetails` берётся `short_id`, отдельный от UUID `id`.
3. `POST /api/v1/conference/join-token` с `{short_id}`.
4. Переход на `/rooms/<short_id>` и подключение SDK по `server_url` и `user_token`.

Оба запроса требуют `Authorization: Bearer <JWT приложения>`; JWT отсутствует
в JSON. `short_id` всегда остаётся строкой из 10 цифр, включая ведущие нули.
Название конференции не используется в качестве идентификатора. Поля Gateway
`user_token` и `user_name` преобразуются BFF в `participantToken` и
`participantName`. Токен LiveKit хранится в памяти React и не попадает в URL.
Спиннер остаётся на экране от начала создания до подключения LiveKit.

Общий ответ `ConferenceDetails` также содержит `started_at`, `manual_start`,
`started_by_id`, `ended_at`, `manual_end` и `ended_by_id`. Временные отметки —
строки ISO 8601; `ended_at` и UUID инициаторов могут быть `null`. Эти поля,
как и `owner_id`, задаёт сервер, в запрос создания они не включаются.

Если получение токена не удалось после создания, повторная попытка использует
сохранённый `short_id` и запрашивает только токен. Название и описание уже
созданной конференции в этой форме доступны только для чтения. После 404 можно
создать новую конференцию. При открытии ссылки или перезагрузке запрашивается
новый токен существующей конференции. При отсутствии сессии открывается окно
с именем гостя и возможностью войти в аккаунт.

После ввода имени BFF `/api/conferences/guests` вызывает `/api/v1/conference/guests`
с `display_name` и `short_id`. Gateway проверяет активную конференцию и создаёт гостя
через Users. BFF хранит JWT и refresh-токен на сервере и устанавливает HttpOnly-cookie
гостевой сессии. Затем браузер отдельно вызывает общий join-token.
Существующая активная гостевая сессия повторно используется для своей конференции,
в том числе после неудачной попытки подключения. Постоянный аккаунт имеет приоритет,
если обе cookie присутствуют. Создавать конференции гость не может.

Микрофон и камера изначально выключены. Для полного сценария должны работать
Users, Conference, Gateway и LiveKit. `API_GATEWAY_URL` содержит HTTP-адрес
Gateway; `LIVEKIT_URL` в сервисе Conference должен быть доступным браузеру
WebSocket-адресом LiveKit (`ws://` или `wss://`).

## Соответствие маршрутов

Все перечисленные операции используют POST. В таблице пути Gateway указаны
относительно `/api/v1`.

| Запрос браузера               | Маршрут Gateway                         | JSON для Gateway                    |
| ----------------------------- | --------------------------------------- | ----------------------------------- |
| `/api/auth/register`          | `/auth/register`                        | `email`, `password`, `display_name` |
| `/api/auth/login`             | `/auth/login`                           | `email`, `password`                 |
| `/api/auth/totp/verify`       | `/auth/totp/verify`                     | `challenge_token`, `code`           |
| `/api/auth/refresh`           | `/auth/refresh`                         | `refresh_token`                     |
| `/api/auth/logout`            | `/auth/logout`                          | `refresh_token`                     |
| `/api/conferences/create`     | `/conference/create-conference-by-user` | `name`, `description`               |
| `/api/conferences/guests`     | `/conference/guests`                    | `display_name`, `short_id`          |
| `/api/conferences/join-token` | `/conference/join-token`                | `short_id`                          |

BFF принимает те же поля конференции и добавляет Bearer JWT из серверной сессии.
`GET /api/auth/session` проверяет BFF-сессию и при необходимости вызывает refresh;
отдельного `/auth/session` на Gateway нет. `GET /api/connection-details` оставлен
для совместимости, его `roomName` трактуется как `short_id`. Текущий интерфейс
использует явный POST join-token.

Методы получения, редактирования и деактивации конференций пока не подключены
к интерфейсу. Актуальный маршрут деактивации Gateway —
`POST /api/v1/conference/{conference_id}/deactivate-by-user` без тела запроса.
Настройка, подтверждение и отключение TOTP также не подключены.

## Проверки

`pnpm test` проверяет поля формы, смену названия, спиннер, создание и подключение,
сохранение ведущих нулей, Bearer-авторизацию, refresh, ошибки и гостевые ограничения.

Для проверки по реальным схемам бэкенда установите зависимости из
`api_gateway/requirements.txt` в виртуальное окружение и из папки `frontend`
выполните:

```bash
GATEWAY_CONTRACT_PYTHON=/absolute/path/to/venv/bin/python pnpm test:contracts
```

Без переменной используется `../venv/bin/python`, если он существует, иначе
`python3`. Проверка собирает исходящие запросы настоящих обработчиков Next.js
и вспомогательного клиента, сверяет HTTP-методы и маршруты с OpenAPI Gateway,
Bearer-заголовки и тела запросов и ответов — с моделями Pydantic. Ответы Gateway
подменяются; работающие сервисы для этой проверки не требуются.
