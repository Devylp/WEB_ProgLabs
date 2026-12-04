import argparse
import getpass
import json
import os
import ssl
import time
from http.cookiejar import CookieJar
from urllib.request import HTTPCookieProcessor, HTTPSHandler, Request, build_opener
from uuid import uuid4


def main():
    parser = argparse.ArgumentParser(description="Поставить отчёт в очередь и получить результат")
    parser.add_argument("--username", required=True)
    parser.add_argument("--ca", required=True)
    parser.add_argument("--url", default="https://localhost:8443")
    args = parser.parse_args()
    base = args.url.rstrip("/")
    opener = build_opener(HTTPCookieProcessor(CookieJar()), HTTPSHandler(context=ssl.create_default_context(cafile=args.ca)))

    def call(method, path, body=None, headers=None):
        data = json.dumps(body).encode() if body is not None else None
        headers = {"Content-Type": "application/json", "Origin": base, **(headers or {})}
        with opener.open(Request(base + path, data=data, method=method, headers=headers), timeout=10) as response:
            return response.status, response.headers, json.load(response)

    password = os.getenv("LAB_DEMO_PASSWORD") or getpass.getpass("Пароль пользователя Django: ")
    token = call("GET", "/api/csrf/")[2]["csrfToken"]
    call("POST", "/api/login/", {"username": args.username, "password": password}, {"X-CSRFToken": token})
    token = call("GET", "/api/csrf/")[2]["csrfToken"]
    headers = {"Idempotency-Key": str(uuid4()), "X-CSRFToken": token}
    status, meta, _ = call("POST", "/api/reports/", headers=headers)
    print(status, meta["Location"])
    for _ in range(60):
        report = call("GET", meta["Location"])[2]
        if report["status"] == "ready":
            break
        time.sleep(0.5)
    else:
        raise SystemExit("За 30 секунд отчёт не был обработан. Проверьте логи worker.")
    status, _, repeat = call("POST", "/api/reports/", headers=headers)
    if status != 200 or repeat != report:
        raise SystemExit("Повторная отправка вернула другой результат.")
    print(json.dumps(report, ensure_ascii=False))
    print("Повтор с тем же ключом вернул тот же готовый отчёт.")


if __name__ == "__main__":
    main()

