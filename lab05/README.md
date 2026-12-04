# Лабораторная работа 5. Тестирование API

Набор тестов проверяет сервис с подставным репозиторием и весь путь от HTTP-запроса до записи в тестовую SQLite. На этих двух уровнях можно различить ошибку бизнес-правила и ошибку маршрутизации, сериализации или сохранения данных.

## Запуск

Выполните из каталога `lab05` в PowerShell. Локальный вариант использует Python 3.12.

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
.\.venv\Scripts\python -m coverage run manage.py test
.\.venv\Scripts\python -m coverage report -m
```

Проверочный запуск выполнил 7 тестов. Итоговое покрытие строк и ветвей пакета `tasks` — 94%. Настройки `.coveragerc` исключают тестовые модули, миграции и диагностические команды.

## Контрольные вопросы

**Что проверяет unit-тест?** `ServiceTests` создаёт сервис с `Mock(spec=TaskRepository)`, проверяет нормализацию названия и отсутствие обращения к БД при ошибочных данных.

**Что проверяет интеграционный тест?** `TaskApiTests` отправляет запросы через Django Client, использует маршруты и настоящий ORM и проверяет статус, заголовок Location и состояние записи после обновления.

**Почему одного покрытия строк недостаточно?** Одна строка может содержать несколько исходов. Здесь учитываются ветви и проверяются крайние значения 1 и 5, неверный тип, дубликат и сбой зависимости.
