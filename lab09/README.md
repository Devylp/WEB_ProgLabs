# Лабораторная работа 9. Интеграционные проверки и диагностика

Приложение выдаёт заголовок `X-Request-ID` и записывает этот же UUID в журнал обработки запроса. Для интеграционных тестов Django создаёт отдельную файловую SQLite, применяет миграции и загружает фикстуру `tasks/fixtures/integration.json`.

## Запуск

Выполните из каталога `lab09` с Docker Compose v2.

```sh
docker compose up --build -d
docker compose exec web python manage.py test --settings=config.integration
docker compose cp nginx:/etc/nginx/tls/fullchain.pem localhost.crt
```

Отдельно запустить три проверки диагностики можно командой `docker compose exec web python manage.py test tasks.tests.test_diagnostics --settings=config.integration -v 2`. Локально с Python 3.12 установите зависимости из `requirements-edge.txt` и выполните те же команды `python manage.py test ...` без префикса Docker. В тестовой конфигурации перенаправление на HTTPS отключено для клиента Django. Внешний HTTPS проверяется скриптом `python scripts/check_edge.py --ca localhost.crt`.

## Демонстрация

Из PowerShell отправьте анонимный запрос к профилю и найдите его в журнале.

```powershell
$id = [guid]::NewGuid().ToString()
curl.exe --cacert localhost.crt -i -H "X-Request-ID: $id" https://localhost:8443/api/profile/
docker compose logs web | Select-String -SimpleMatch $id
```

Ответ содержит статус 401 и отправленный UUID. В журнале видны метод GET, путь, статус и причина `unauthorized`. Без входного заголовка приложение создаёт UUID. Тест `test_server_error_can_be_found_by_response_id` моделирует сбой зависимости, проверяет ответ 500 и связь записи исключения с идентификатором ответа. Для остановки выполните `docker compose down`.

## Контрольные вопросы

**Что здесь интегрируется?** HTTP-маршрут, сессия, сервис, ORM, SQL-ограничения и журнал. Тест изменяет задачу через API и отдельно читает сохранённую версию из БД.

**Почему тесты воспроизводимы?** Фикстура создаёт двух пользователей и одну задачу с известной версией. Тестовый раннер изолирует изменения и уничтожает тестовую базу после запуска.

**Как связать ошибку клиента с исключением?** Взять UUID из заголовка ответа, найти строки с этим UUID в логах web и прочитать traceback. Подробности исключения остаются в журнале.
