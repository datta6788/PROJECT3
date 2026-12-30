# Development image: Python and pinned direct dependencies travel with the app.
FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

COPY requirements.txt requirements-dev.txt ./
RUN python -m pip install --no-cache-dir -r requirements-dev.txt \
    && useradd --create-home --uid 10001 wyj \
    && chown wyj:wyj /app

COPY --chown=wyj:wyj . .
USER wyj

EXPOSE 8000
# Native image default: memory demo. Compose runs migrations and PostgreSQL mode.
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]