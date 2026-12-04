# Лабораторная работа 3. Валидация и обработка ошибок

API сохраняет все CRUD-маршруты предыдущей работы. Название после удаления пробелов по краям содержит от 1 до 120 символов. Приоритет — целое число от 1 до 5. Создание и полная замена принимают оба поля. Контракт приведён в [openapi.yaml](openapi.yaml). Бизнес-правило запрещает двум задачам иметь одно и то же название после удаления начальных и конечных пробелов. Регистр букв учитывается. Уникальность обеспечивает ограничение базы данных.

## Запуск

Из каталога `lab03` запустите приложение в Docker. Порт 8000 должен быть свободен.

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

## Демонстрация ошибок в PowerShell

```powershell
$base = 'http://127.0.0.1:8000'
$jsonType = 'application/json; charset=utf-8'
$title = 'Report-' + [guid]::NewGuid().ToString()
$body = @{title = $title; priority = 3} | ConvertTo-Json
$new = Invoke-WebRequest -UseBasicParsing -Method Post -Uri "$base/api/tasks/" -ContentType $jsonType -Body $body
$new.StatusCode
function Show-ApiError($json) {
    try {
        Invoke-RestMethod -Method Post -Uri "$base/api/tasks/" -ContentType $jsonType -Body $json
    } catch {
        [int]$_.Exception.Response.StatusCode
        $_.ErrorDetails.Message
    }
}
Show-ApiError $body
Show-ApiError '{"title":" ","priority":6}'
Show-ApiError '{'
docker compose logs web
```

Первый запрос создаёт запись (201). Повтор вернёт 409 с кодом `duplicate_title`. Следующие два запроса вернут 400 с кодами `validation_error` и `invalid_json`. При ошибке в полях ответ имеет вид:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Проверьте поля задачи.",
    "fields": {
      "title": "Введите строку длиной от 1 до 120 символов.",
      "priority": "Введите целое число от 1 до 5."
    }
  }
}
```

Ответы 404, 405 и 415 для маршрутов API используют ту же структуру. Неожиданное исключение возвращает общий ответ 500. Трассировка остаётся в журнале. Изолированный тест воспроизводит такой сбой:

```powershell
docker compose exec web python manage.py test tasks.tests.ValidationTests.test_unexpected_error_is_logged_and_hidden_from_client
```

## Контрольные вопросы

**Чем ошибка ввода отличается от конфликта?** Значение приоритета вне диапазона само по себе нарушает контракт и даёт 400. Корректное название может совпасть с уже сохранённым, тогда текущее состояние базы приводит к 409.

**Как клиент выделяет ошибочные поля?** Он проверяет машинный код в `error.code` и сопоставляет имена из `error.fields` с полями формы.

**Зачем проверка на уровне базы?** Уникальный индекс позволяет базе отклонить вторую запись с тем же названием, даже когда два запроса приходят одновременно.
