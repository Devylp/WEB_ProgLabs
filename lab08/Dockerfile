FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt requirements-edge.txt ./
RUN pip install --no-cache-dir -r requirements-edge.txt \
    && groupadd --system lab \
    && useradd --system --gid lab --no-create-home lab \
    && install -d -o lab -g lab /var/lib/lab8 /var/www/static
COPY . .
USER lab
EXPOSE 8000
CMD ["python", "deploy/start_web.py"]
