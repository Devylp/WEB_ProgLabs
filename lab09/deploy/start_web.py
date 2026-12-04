"""Prepare the persistent volumes, then replace this process with Gunicorn."""

import os
import secrets
import subprocess
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile


def ensure_demo_secret():
    if os.getenv("SECRET_KEY"):
        return
    target = Path(os.environ["SECRET_KEY_FILE"])
    if target.exists():
        return
    with NamedTemporaryFile(mode="w", dir=target.parent, delete=False) as pending:
        pending.write(secrets.token_urlsafe(64))
    try:
        # Publish a complete key even if two processes start concurrently.
        os.link(pending.name, target)
    except FileExistsError:
        pass
    finally:
        Path(pending.name).unlink()


if __name__ == "__main__":
    ensure_demo_secret()
    subprocess.run([sys.executable, "manage.py", "migrate", "--noinput"], check=True)
    subprocess.run([sys.executable, "manage.py", "collectstatic", "--noinput"], check=True)
    os.execlp(
        "gunicorn", "gunicorn", "config.wsgi:application",
        "--bind", "0.0.0.0:8000", "--workers", "2",
        "--access-logfile", "-", "--error-logfile", "-",
    )
