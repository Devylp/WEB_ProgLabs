"""Verify the live local Compose stack using its public certificate."""

import argparse
import http.client
import json
import ssl
from urllib.parse import urlsplit


def request(base, method, path, context=None, headers=None):
    target = urlsplit(base)
    if target.scheme == "https":
        connection = http.client.HTTPSConnection(target.hostname, target.port, context=context, timeout=8)
    else:
        connection = http.client.HTTPConnection(target.hostname, target.port, timeout=8)
    try:
        connection.request(method, path, headers=headers or {})
        response = connection.getresponse()
        return response.status, response.headers, response.read()
    finally:
        connection.close()


def check(condition, message):
    if not condition:
        raise SystemExit(f"ОШИБКА: {message}")
    print(f"OK: {message}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ca", help="Path to the demo certificate, or use system CAs")
    parser.add_argument("--http", default="http://localhost:8080")
    parser.add_argument("--https", default="https://localhost:8443")
    parser.add_argument("--origin", default="https://localhost:4443")
    args = parser.parse_args()
    tls = ssl.create_default_context(cafile=args.ca)

    path = "/static/lab8/index.html?demo=1"
    status, headers, _ = request(args.http, "GET", path)
    check(status == 308 and headers["Location"] == args.https + path, "HTTP сохраняет путь и параметры при переходе на HTTPS")
    status, headers, body = request(args.https, "GET", path, tls)
    check(status == 200 and b'/static/lab8/style.css' in body and "text/html" in headers["Content-Type"], "TLS-соединение и статическая HTML-страница")
    status, headers, _ = request(args.https, "GET", "/static/lab8/style.css", tls)
    check(status == 200 and "text/css" in headers["Content-Type"], "Nginx отдаёт CSS с корректным MIME-типом")
    status, headers, body = request(args.https, "GET", "/api/csrf/", tls)
    check(status == 200 and json.loads(body).get("csrfToken") and "secure" in headers.get("Set-Cookie", "").lower(), "Django выдаёт CSRF-токен и Secure-cookie")
    status, _, _ = request(args.https, "GET", "/api/profile/", tls)
    check(status == 401, "Анонимный запрос к профилю получает 401")
    preflight = {"Origin": args.origin, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type,x-csrftoken"}
    status, headers, _ = request(args.https, "OPTIONS", "/api/login/", tls, preflight)
    check(status == 200 and headers.get("Access-Control-Allow-Origin") == args.origin and headers.get("Access-Control-Allow-Credentials") == "true", "Разрешённый origin получает разрешение CORS с cookie")
    preflight["Origin"] = "https://other.invalid"
    _, headers, _ = request(args.https, "OPTIONS", "/api/login/", tls, preflight)
    check("Access-Control-Allow-Origin" not in headers, "Для постороннего origin заголовок разрешения отсутствует")


if __name__ == "__main__":
    main()
