# Лабораторная работа 4. Архитектура backend-приложения

Один запрос на создание задачи проходит через три слоя. HTTP-обработчик читает JSON и формирует ответ 201. Сервис проверяет данные. Репозиторий выполняет запись через Django ORM в SQLite. Сборка зависимостей вынесена в `tasks/dependencies.py`.

## Запуск

Выполните из каталога `lab04` в PowerShell. Локальный вариант использует Python 3.12.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py runserver 127.0.0.1:8000
```

Вариант с Docker Compose автоматически применяет миграции и хранит SQLite в именованном томе. Остановка сервиса выполняется командой `docker compose down`.

```powershell
docker compose up --build -d
docker compose exec web python manage.py test
```

Сервис принимает запросы на [127.0.0.1:8000](http://127.0.0.1:8000/). [Контракт OpenAPI 3](openapi.json) также доступен на `GET /openapi.json`.

| Переменная | Назначение | Значение по умолчанию локально |
| --- | --- | --- |
| `DATABASE_PATH` | Файл SQLite | `db.sqlite3` в папке работы |
| `ALLOWED_HOSTS` | Имена узлов через запятую | `localhost,127.0.0.1,[::1]` |
| `DEBUG` | Включение отладки через `1` | `0` |
| `SECRET_KEY` | Ключ подписи Django | Учебное значение для локального запуска |

## Демонстрация API

Откройте второе окно PowerShell. Пример создаёт задачу с уникальным названием, меняет её приоритет и удаляет.

```powershell
$base = 'http://127.0.0.1:8000'
$body = @{title = 'Demo-' + [guid]::NewGuid(); priority = 3} | ConvertTo-Json
$task = Invoke-RestMethod "$base/api/tasks/" -Method Post -ContentType 'application/json' -Body $body
$task
Invoke-RestMethod "$base/api/tasks/$($task.id)/"
$update = @{title = $task.title; priority = 5} | ConvertTo-Json
Invoke-RestMethod "$base/api/tasks/$($task.id)/" -Method Put -ContentType 'application/json' -Body $update
Invoke-RestMethod "$base/api/tasks/$($task.id)/" -Method Delete
```

## Проверка

```powershell
.\.venv\Scripts\python manage.py test --verbosity 2
```

Два интеграционных теста проверяют CRUD и сохранение обеих записей после конфликта уникальности.

## Контрольные вопросы

**Как поменять реализацию хранилища?** Передать другой репозиторий в конструктор `TaskService` через `get_service()`. Сервису нужны методы `list`, `get`, `create`, `update` и `delete`.

**Где проверяются бизнес-правила?** Сервис очищает название и проверяет типы и диапазоны. Ограничения БД обеспечивают уникальность названия и допустимый диапазон приоритета даже при параллельной записи.

**Зачем хранить конфигурацию в окружении?** Один образ запускается с разными адресами и путями к данным. Параметры передаются при старте процесса.
