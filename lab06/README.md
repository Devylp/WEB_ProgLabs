# Лабораторная работа 6. Аутентификация и работа с БД

Пользователь входит по имени и паролю, получает сессионную cookie и работает со своим профилем и задачами. Django хранит сессии, пользователей и задачи в SQLite. Репозиторий добавляет владельца в условия каждого запроса.

## Запуск

Выполните из каталога `lab06` в PowerShell. Локальный вариант использует Python 3.12.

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

## Данные и права доступа

`POST /api/login/` и `POST /api/logout/` открывают и завершают сессию. `GET /api/profile/` возвращает имя и email, а `PUT /api/profile/` изменяет email. Для операций записи клиент передаёт `X-CSRFToken`. Отсутствие действующей сессии при GET даёт 401, ошибка CSRF при записи — 403. Задачи с одинаковыми названиями допустимы у разных владельцев.

Миграция `0002_owner` сохраняет старые задачи: если они есть, она создаёт отдельную неактивную архивную учётную запись и назначает её владельцем.

## Проверка

```powershell
.\.venv\Scripts\python manage.py test --verbosity 2
.\.venv\Scripts\python -m coverage run manage.py test
.\.venv\Scripts\python -m coverage report -m
```

Проверочный запуск выполнил 10 тестов. Итоговое покрытие строк и ветвей пакета `tasks` — 94%. Настройки `.coveragerc` исключают тестовые модули, миграции и диагностические команды.

## Контрольные вопросы

**Что хранит браузер?** Cookie `sessionid` содержит идентификатор, по которому Django загружает сессию. Сервер сопоставляет сессию с пользователем и завершает её при выходе.

**Почему запрос другого пользователя возвращает 404?** Репозиторий ищет запись по сочетанию первичного ключа и текущего владельца. Другому пользователю эта запись недоступна.

**Как передаются значения в SQL?** Django ORM параметризует значения `pk`, `owner` и `title`. В коде репозитория запросы выражены через `filter()`, `get()` и `update()`.
