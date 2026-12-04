# Лабораторная работа 1. Первый HTTP-сервер

Django принимает запрос на корневой маршрут и возвращает JSON с названием сервиса, методом и путём. Для этой лабораторной достаточно Python и Django либо Docker с Compose.

## Запуск

Из каталога `lab01` запустите приложение в Docker. Порт 8000 должен быть свободен.

```powershell
docker compose up --build -d
docker compose exec web python manage.py test
```

Приложение доступно по адресу http://127.0.0.1:8000/. После демонстрации выполните `docker compose down`.

Для запуска без Docker установите Python 3.12 и выполните в PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python manage.py test
.\.venv\Scripts\python manage.py runserver
```

## Демонстрация HTTP-обмена

```powershell
curl.exe -i http://127.0.0.1:8000/
curl.exe -I http://127.0.0.1:8000/
curl.exe -i -X POST http://127.0.0.1:8000/
```

Первый запрос вернёт статус и содержимое:

```http
HTTP/1.1 200 OK
Content-Type: application/json

{"service": "Task API", "method": "GET", "path": "/"}
```

Второй запрос использует HEAD и получает заголовки без тела. Третий получает `405 Method Not Allowed` и заголовок `Allow: GET, HEAD`.

## Контрольные вопросы

**Как сервер находит обработчик?** Клиент отправляет метод, путь и заголовки. Django сопоставляет путь со списком в `config/urls.py` и вызывает представление в `tasks/views.py`. Представление формирует ответ с кодом, заголовками и телом.

**Как открыть контейнер из браузера на хосте?** Сервер внутри контейнера слушает `0.0.0.0:8000`. Compose публикует этот порт на `127.0.0.1:8000` хоста.

**Чем Dockerfile отличается от Compose?** Dockerfile описывает сборку образа с кодом и зависимостями. Compose задаёт параметры запуска сервиса, в том числе проброс порта.
