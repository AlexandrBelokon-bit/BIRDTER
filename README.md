# BIRDTER

BIRDTER — портфолио-проект социальной сети на Django. Гости могут читать публикации, открывать профили, искать записи и просматривать тренды. После регистрации становятся доступны собственные публикации, подписки, лайки и дизлайки. Эти же возможности представлены через версионированный REST API.

## Возможности

- общедоступная хронологическая и персональная лента;
- регистрация, вход, выход и JWT-аутентификация для API;
- публичные профили, загрузка и редактирование собственного аватара;
- подписка и отписка от авторов;
- создание, редактирование и удаление собственных публикаций;
- до четырёх изображений или видео в публикации с просмотром в адаптивной галерее;
- комментарии к публикациям с редактированием и удалением автором;
- личные сообщения между авторизованными пользователями;
- WebSocket-обновление диалогов через Django Channels и Redis;
- favicon и manifest с фирменным логотипом BIRDTER;
- взаимоисключающие лайки и дизлайки;
- хэштеги и тренды за последние семь дней;
- поиск по публикациям, пользователям и профилям;
- REST API v1 и интерактивная OpenAPI-документация;
- PostgreSQL для рабочего окружения и SQLite как локальный резервный режим;
- пагинация, административная панель и адаптивный интерфейс;
- демонстрационные данные и автоматические тесты прав доступа.

## Технологии

- Python 3.12;
- Django 5.2;
- Django REST Framework;
- Simple JWT;
- PostgreSQL 17 и Psycopg 3;
- drf-spectacular / OpenAPI 3;
- Django Templates, CSS и vanilla JavaScript;
- Django Channels, Daphne, Channels Redis и WebSocket.

## Быстрый запуск с SQLite

Этот режим не требует отдельного сервера базы данных и подходит для знакомства с проектом.

### Windows PowerShell

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

## Запуск с PostgreSQL

В проекте есть `compose.yaml`, который поднимает PostgreSQL 17 и Redis 7:

```bash
docker compose up -d db redis
```

Затем задайте адрес базы данных.

Windows PowerShell:

```powershell
$env:DATABASE_URL = "postgresql://birdter:birdter@localhost:5432/birdter"
$env:REDIS_URL = "redis://localhost:6379/0"
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Linux / macOS:

```bash
export DATABASE_URL="postgresql://birdter:birdter@localhost:5432/birdter"
export REDIS_URL="redis://localhost:6379/0"
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

После запуска:

- сайт: `http://127.0.0.1:8000/`;
- документация API: `http://127.0.0.1:8000/api/v1/docs/`;
- схема OpenAPI: `http://127.0.0.1:8000/api/v1/schema/`;
- административная панель: `http://127.0.0.1:8000/admin/`.

Демонстрационный аккаунт:

- логин: `alex`;
- пароль: `birdter-demo`.

Команда `seed_demo` идемпотентна: её можно запускать повторно без дублирования данных.

## REST API v1

| Метод и адрес | Доступ | Назначение |
| --- | --- | --- |
| `GET /api/v1/posts/` | Все | Список публикаций |
| `POST /api/v1/posts/` | Авторизованные | Новая публикация |
| `GET /api/v1/posts/feed/` | Авторизованные | Персональная лента |
| `GET/PATCH/DELETE /api/v1/posts/{id}/` | По правилам доступа | Просмотр или управление публикацией |
| `DELETE /api/v1/posts/{id}/images/{image_id}/` | Автор публикации | Удалить изображение публикации |
| `DELETE /api/v1/posts/{id}/videos/{video_id}/` | Автор публикации | Удалить видео публикации |
| `POST/DELETE /api/v1/posts/{id}/reaction/` | Авторизованные | Установить или удалить реакцию |
| `GET/POST /api/v1/comments/` | Все / авторизованные | Читать или добавить комментарий |
| `PATCH/DELETE /api/v1/comments/{id}/` | Автор комментария | Изменить или удалить комментарий |
| `GET/POST /api/v1/conversations/` | Авторизованные | Список диалогов или начать диалог |
| `GET/POST /api/v1/conversations/{id}/messages/` | Участники диалога | Читать или отправить сообщение |
| `GET /api/v1/users/` | Все | Пользователи и поиск |
| `GET/PATCH /api/v1/users/me/` | Авторизованные | Собственный профиль |
| `POST/DELETE /api/v1/users/{username}/follow/` | Авторизованные | Подписка или отписка |
| `GET /api/v1/hashtags/` | Все | Хэштеги и количество публикаций |
| `POST /api/v1/auth/register/` | Все | Регистрация через API |
| `POST /api/v1/auth/token/` | Все | Получить access и refresh JWT |
| `POST /api/v1/auth/token/refresh/` | С refresh-токеном | Обновить access-токен |
| `POST /api/v1/auth/token/revoke/` | С refresh-токеном | Отозвать refresh-токен |

Список публикаций поддерживает параметры:

- `search` — полнотекстовый поиск средствами DRF;
- `author` — точное имя автора;
- `hashtag` — точное имя хэштега без `#`;
- `ordering` — сортировка, например `-created_at` или `-likes_count`;
- `page` — номер страницы.

Получение JWT:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username":"alex","password":"birdter-demo"}'
```

Создание публикации без изображений:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/posts/ \
  -H "Authorization: Bearer ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"text":"Первая публикация через API #django"}'
```

Создание публикации с изображениями выполняется как `multipart/form-data`.
Поле `uploaded_images` можно повторить до четырёх раз:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/posts/ \
  -H "Authorization: Bearer ACCESS_TOKEN" \
  -F "text=Публикация с фотографиями #birdter" \
  -F "uploaded_images=@photo-1.jpg" \
  -F "uploaded_images=@photo-2.png"
```

Видео загружается аналогично через повторяющееся поле `uploaded_videos`.
Поддерживаются MP4, WebM и MOV размером до 50 МБ каждый; общее количество
изображений и видео в публикации — не более четырёх.

Добавление комментария:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/comments/ \
  -H "Authorization: Bearer ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"post":1,"text":"Отличная публикация!"}'
```

Личный диалог:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/conversations/ \
  -H "Authorization: Bearer ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"username":"raven"}'

curl -X POST http://127.0.0.1:8000/api/v1/conversations/1/messages/ \
  -H "Authorization: Bearer ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"text":"Привет!"}'
```

Аватар загружается запросом `PATCH /api/v1/users/me/` с multipart-полем
`avatar`. Допустимы только корректные изображения размером до 10 МБ.

Реакция задаётся телом `{"value":"like"}` или `{"value":"dislike"}`. Повторный `POST` заменяет текущую реакцию, а `DELETE` удаляет её.

## Проверки

```bash
python -m pip install -r requirements-dev.txt
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
python manage.py spectacular --file openapi.yml --validate
python -m ruff check . --exclude migrations
```

## Структура

```text
BIRDTER/
├── accounts/          # пользователи, профили и подписки
├── api/               # REST API, serializers, permissions и API-тесты
├── posts/             # публикации, реакции, хэштеги, изображения и видео
├── comments/          # комментарии к публикациям
├── messaging/         # диалоги, сообщения и WebSocket consumer
├── config/            # настройки и корневая маршрутизация
├── static/            # CSS и JavaScript
├── templates/         # общие шаблоны и страницы
├── compose.yaml       # PostgreSQL 17 и Redis 7 для локальной разработки
├── manage.py
├── requirements.txt
└── requirements-dev.txt
```

## Правила доступа

| Действие | Гость | Авторизованный пользователь | Автор публикации |
| --- | --- | --- | --- |
| Читать ленту, API, профили и тренды | Да | Да | Да |
| Искать публикации и людей | Да | Да | Да |
| Читать комментарии | Да | Да | Да |
| Публиковать записи | Нет | Да | Да |
| Комментировать | Нет | Да | Да |
| Ставить реакции и подписываться | Нет | Да | Да |
| Личные сообщения | Нет | Да | Да |
| Редактировать или удалять публикацию | Нет | Нет | Да |

## Переменные окружения

| Переменная | Назначение |
| --- | --- |
| `DJANGO_SECRET_KEY` | Секретный ключ Django |
| `DJANGO_DEBUG` | Режим отладки: `true` или `false` |
| `DJANGO_ALLOWED_HOSTS` | Разрешённые домены через запятую |
| `DATABASE_URL` | URL PostgreSQL; без него используется SQLite |
| `REDIS_URL` | URL Redis для WebSocket-каналов; без него используется in-memory слой |

Настройки перечислены в `.env.example`. Сам файл `.env` автоматически не загружается: значения задаются в окружении или в настройках платформы размещения.

Перед публичным размещением необходимо заменить `DJANGO_SECRET_KEY`, отключить `DJANGO_DEBUG` и заполнить `DJANGO_ALLOWED_HOSTS`.
Каталог `media/` содержит пользовательские изображения и не включается в Git.
В продакшене его нужно подключить как постоянное хранилище (например, S3)
или отдавать через веб-сервер; встроенная раздача медиа работает только при
`DJANGO_DEBUG=true`.

## Автор

Alex
