FROM node:22-bookworm-slim AS frontend-build

WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
ENV VITE_API_BASE_URL=/api/v1
ENV VITE_ENABLE_PAID_INTERNSHIP_ENROLLMENT=false
ENV VITE_ENABLE_PUBLIC_REGISTRATION=false
RUN npm run build

FROM python:3.12-slim-bookworm AS python-dependencies

ENV PIP_DISABLE_PIP_VERSION_CHECK=1
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential default-libmysqlclient-dev pkg-config \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /install
COPY backend/requirements-production.txt backend/requirements.txt ./
RUN pip install --no-cache-dir --prefix=/install -r requirements-production.txt

FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=config.settings_production \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends libmariadb3 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=python-dependencies /install /usr/local

WORKDIR /app/backend
COPY backend/ ./
COPY --from=frontend-build /app/frontend/dist/ ./frontend-build/

RUN SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(64))')" \
    PUBLIC_APP_URL="https://build.invalid" \
    MYSQLDATABASE="static-build" \
    MYSQLUSER="static-build" \
    MYSQLPASSWORD="static-build" \
    MYSQLHOST="127.0.0.1" \
    DJANGO_SETTINGS_MODULE=config.settings_production \
    python manage.py collectstatic --noinput

EXPOSE 8000
CMD ["sh", "./start.sh"]
