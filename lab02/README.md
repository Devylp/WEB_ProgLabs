# Лабораторная работа 2. CRUD API задач

Одна запись `Task` содержит выданный сервером `id`, название `title` и приоритет `priority`. Название после удаления пробелов по краям содержит от 1 до 120 символов. Приоритет — целое число от 1 до 5. Создание и полная замена принимают оба поля. Контракт приведён в [openapi.yaml](openapi.yaml).

## Запуск

Из каталога `lab02` запустите приложение в Docker. Порт 8000 должен быть свободен.

```powershell
docker compose up --build -d
docker compose exec web python manage.py test
```

При запуске контейнер применяет миграции. SQLite хранит задачи в именованном томе Compose между перезапусками. После демонстрации выполните `docker compose down`.

Для запуска без Docker установите Python 3.12 и выполните в PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py test
.\.venv\Scripts\python manage.py runserver
```

## Маршруты

| Метод | Путь | Результат |
| --- | --- | --- |
| GET | `/api/tasks/` | 200 и массив задач по возрастанию id |
| POST | `/api/tasks/` | 201, созданная задача и путь в Location |
| GET | `/api/tasks/{id}/` | 200 и одна задача |
| PUT | `/api/tasks/{id}/` | 200 и обновлённая задача |
| DELETE | `/api/tasks/{id}/` | 204, пустое тело |

## Демонстрация CRUD в PowerShell

```powershell
$base = 'http://127.0.0.1:8000'
$jsonType = 'application/json; charset=utf-8'
$new = Invoke-WebRequest -UseBasicParsing -Method Post -Uri "$base/api/tasks/" -ContentType $jsonType -Body '{"title":"Prepare report","priority":2}'
$new.StatusCode
$url = $base + $new.Headers.Location
Invoke-RestMethod "$base/api/tasks/"
Invoke-RestMethod $url
Invoke-RestMethod -Method Put -Uri $url -ContentType $jsonType -Body '{"title":"Review report","priority":5}'
(Invoke-WebRequest -UseBasicParsing -Method Delete -Uri $url).StatusCode
curl.exe -i $url
```

Ожидайте `201` при создании, затем два ответа с приоритетом 2, ответ с приоритетом 5 после PUT, `204` при удалении и `404` при повторном обращении.

## Контрольные вопросы

**Где взять адрес новой задачи?** Сервер возвращает путь в заголовке `Location` ответа 201 и идентификатор в JSON.

**Почему PUT требует оба поля?** Клиент задаёт полное новое состояние изменяемых полей ресурса. Повторный PUT с тем же телом сохраняет то же состояние.

**Какие ответы у ошибок запроса?** Отсутствующий ресурс даёт 404, ошибка значений — 400, неподдерживаемый тип содержимого — 415, неподдерживаемый метод — 405.
