# Лабораторная работа 7. Транзакции и оптимизация запросов

Два клиента могут прочитать одну и ту же версию задачи. Условное обновление изменяет запись только у первого из них. Фильтр по владельцу и приоритету использует составной индекс, а список загружает имена владельцев одним SQL-запросом.

## Запуск

Выполните из каталога `lab07` в PowerShell. Локальный вариант использует Python 3.12.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py createsuperuser --username student
.\.venv\Scripts\python manage.py runserver 127.0.0.1:8000
```

Вариант с Docker Compose автоматически применяет миграции и хранит SQLite в именованном томе. Остановка сервиса выполняется командой `docker compose down`.

```powershell
docker compose up --build -d
docker compose exec web python manage.py createsuperuser --username student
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

Откройте второе окно PowerShell. После входа Django обновляет CSRF-токен. Пример запрашивает его повторно и отправляет с сессионной cookie.

```powershell
$base = 'http://127.0.0.1:8000'
$session = New-Object Microsoft.PowerShell.Commands.WebRequestSession
$token = (Invoke-RestMethod "$base/api/csrf/" -WebSession $session).csrfToken
$account = Get-Credential -UserName 'student' -Message 'Введите пароль созданного пользователя'
$login = @{username = $account.UserName; password = $account.GetNetworkCredential().Password} | ConvertTo-Json
Invoke-RestMethod "$base/api/login/" -Method Post -WebSession $session -Headers @{'X-CSRFToken'=$token} -ContentType 'application/json' -Body $login
$headers = @{'X-CSRFToken'=(Invoke-RestMethod "$base/api/csrf/" -WebSession $session).csrfToken}
Invoke-RestMethod "$base/api/profile/" -Method Put -WebSession $session -Headers $headers -ContentType 'application/json' -Body '{"email":"student@example.org"}'
$body = @{title = 'Demo-' + [guid]::NewGuid(); priority = 3} | ConvertTo-Json
$task = Invoke-RestMethod "$base/api/tasks/" -Method Post -WebSession $session -Headers $headers -ContentType 'application/json' -Body $body
$task
Invoke-RestMethod "$base/api/tasks/$($task.id)/" -WebSession $session
```

Для проверки конфликта отправьте два PUT с одинаковой версией. Первый обновит задачу. Второй вернёт 409 с кодом `version_conflict`.

```powershell
$update = @{title = $task.title; priority = 3; version = $task.version} | ConvertTo-Json
$uri = "$base/api/tasks/$($task.id)/"
Invoke-RestMethod $uri -Method Put -WebSession $session -Headers $headers -ContentType 'application/json' -Body $update
try {
    Invoke-RestMethod $uri -Method Put -WebSession $session -Headers $headers -ContentType 'application/json' -Body $update
} catch {
    [int]$_.Exception.Response.StatusCode
    $_.ErrorDetails.Message
}
```

## Анализ SQL

Команда сравнивает два способа загрузки **одних и тех же записей**. Время измеряется для текущей БД. Для осмысленного сравнения создайте несколько задач приоритета 3 от имени `student`.

```powershell
.\.venv\Scripts\python manage.py analyze_queries student --priority 3 --limit 50
```

В проверочном запуске SQLite с четырьмя подходящими задачами базовый вариант сделал 5 запросов, вариант с JOIN — 1. В плане появился `SEARCH tasks_task USING INDEX task_owner_priority_id (owner_id=? AND priority=?)`. План зависит от объёма данных, статистики и версии SQLite.

## Данные и права доступа

`POST /api/login/` и `POST /api/logout/` открывают и завершают сессию. `GET /api/profile/` возвращает имя и email, а `PUT /api/profile/` изменяет email. Для операций записи клиент передаёт `X-CSRFToken`. Отсутствие действующей сессии при GET даёт 401, ошибка CSRF при записи — 403. Задачи с одинаковыми названиями допустимы у разных владельцев.

Миграция `0002_owner` сохраняет старые задачи: если они есть, она создаёт отдельную неактивную архивную учётную запись и назначает её владельцем. Миграция `0003_version_and_index` присваивает существующим задачам версию 1 и создаёт индекс.

## Проверка

```powershell
.\.venv\Scripts\python manage.py test --verbosity 2
.\.venv\Scripts\python -m coverage run manage.py test
.\.venv\Scripts\python -m coverage report -m
```

Проверочный запуск выполнил 14 тестов. Итоговое покрытие строк и ветвей пакета `tasks` — 94%. Настройки `.coveragerc` исключают тестовые модули, миграции и диагностические команды. Конкурентный тест запускает два потока с отдельными соединениями и общим барьером. Для него тестовый раннер создаёт временную файловую SQLite.

## Контрольные вопросы

**Как предотвращается потеря изменений?** Условие `WHERE id = ? AND owner_id = ? AND version = ?` проверяется самой базой во время UPDATE. Успешная запись увеличивает версию на единицу. При повторном запросе со старой версией API возвращает 409.

**Как возникает N+1?** После получения N задач обращение к `task.owner.username` у каждого экземпляра может выполнить ещё N запросов. `select_related("owner")` загружает владельцев одним JOIN.

**Для чего нужен составной индекс?** Начальные колонки `owner_id` и `priority` отвечают условиям равенства, а `id` соответствует сортировке результата. План можно посмотреть встроенной командой.
