# Vilio Backend

The backend API for **Vilio**, an Africa-focused digital book platform. The backend is built with Django and Django REST Framework, and uses PostgreSQL for relational data.

This repository contains the server-side foundation for the Vilio mobile application and the future web application.

## Technology stack

- **Python** – backend programming language
- **Django** – backend framework
- **Django REST Framework** – API development
- **PostgreSQL** – relational database
- **django-environ** – environment variable configuration
- **django-cors-headers** – browser cross-origin request handling
- **Psycopg 3** – PostgreSQL database adapter

See [requirements.txt](requirements.txt) for the complete dependency list.

## Backend modules

The project is organized into five main Django business modules:

| Module | Responsibility |
|---|---|
| `users` | User accounts, authentication, and account-related operations |
| `books` | Books, editions, categories, and book-related operations |
| `payments` | Orders, payment attempts, and payment-related operations |
| `drm` | Digital rights management and protected book access |
| `notifications` | User notifications and notification-related operations |

The `common` package contains shared backend functionality used across the project. It is not a sixth business module.

The `config` package contains the Django project configuration, including settings and URL routing.

## Requirements

Before setting up the project, install:

- Python 3.14 or a compatible Python version supported by the dependencies
- pip
- PostgreSQL
- Git

You can check your installed versions with:

```bash
python3 --version
pip --version
psql --version
```

## Local development setup

### 1. Clone the repository

```bash
git clone https://github.com/JosueEtta/vilio-backend.git
cd vilio-backend
```

If you already have the repository on your computer, open its backend directory instead.

### 2. Create and activate a virtual environment

On Ubuntu or another Linux distribution:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Create your local environment file from the example:

```bash
cp .env.example .env
```

Open `.env` and replace the placeholder values. For local development, it should contain values similar to:

```env
DJANGO_SECRET_KEY=replace-with-a-long-random-secret
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DJANGO_TIME_ZONE=UTC
DJANGO_CORS_ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
DJANGO_SECURE_SSL_REDIRECT=False
DJANGO_SESSION_COOKIE_SECURE=False
DJANGO_CSRF_COOKIE_SECURE=False
DJANGO_CSRF_TRUSTED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

DB_NAME=vilio_db
DB_USER=vilio_user
DB_PASSWORD=your_local_password
DB_HOST=localhost
DB_PORT=5432
```

The CORS and CSRF origin values must match the exact scheme, host, and port used by your browser-based client. Change the example ports if your web development server uses a different port. Do not add a trailing slash to an origin.

For a Flutter mobile application, browser CORS restrictions generally do not apply to native requests. CORS is relevant when the API is accessed from Flutter Web or another browser-based client.

Use the same database username and password that you configure in PostgreSQL. Keep your real `.env` file private. It must never be committed to Git.

### 5. Create the PostgreSQL user and database

Start or ensure that your local PostgreSQL server is running. Connect to PostgreSQL using an administrator account, for example on Ubuntu:

```bash
sudo -u postgres psql
```

Run the following SQL statements. Replace the example password with the same local password you entered in `.env`.

```sql
CREATE USER vilio_user WITH PASSWORD 'your_local_password';
CREATE DATABASE vilio_db OWNER vilio_user;
\q
```

You can also execute these SQL statements using a PostgreSQL client extension in Visual Studio Code.

If the role already exists, do not create it again. You can set its password with:

```sql
ALTER USER vilio_user WITH PASSWORD 'your_local_password';
```

### 6. Run database migrations

From the directory containing `manage.py`, with the virtual environment activated:

```bash
python manage.py migrate
```

### 7. Check the Django project

```bash
python manage.py check
```

### 8. Start the development server

```bash
python manage.py runserver
```

The local development server will normally be available at:

`http://127.0.0.1:8000/`

## Health endpoint

The backend provides a health endpoint:

`GET /api/health/`

With the development server running, test it from another terminal:

```bash
curl -H "Accept: application/json" http://127.0.0.1:8000/api/health/
```

A successful response uses Vilio's standard response envelope:

```json
{
  "status": {
    "success": true
  },
  "result": [
    {
      "message": "Vilio API is running"
    }
  ]
}
```

## Environment variables

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Secret key used by Django; required |
| `DJANGO_DEBUG` | Enables or disables Django debug mode |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated list of allowed host names; required when debug is disabled |
| `DJANGO_TIME_ZONE` | Django timezone; defaults to `UTC` |
| `DJANGO_CORS_ALLOWED_ORIGINS` | Comma-separated list of browser origins allowed to access the API |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated list of origins trusted by Django CSRF protection |
| `DJANGO_SECURE_SSL_REDIRECT` | Redirects HTTP requests to HTTPS; defaults to enabled when debug is disabled |
| `DJANGO_SESSION_COOKIE_SECURE` | Sends session cookies only over HTTPS; defaults to enabled when debug is disabled |
| `DJANGO_CSRF_COOKIE_SECURE` | Sends CSRF cookies only over HTTPS; defaults to enabled when debug is disabled |
| `DB_NAME` | PostgreSQL database name; required |
| `DB_USER` | PostgreSQL username; required |
| `DB_PASSWORD` | Password for the PostgreSQL user; required |
| `DB_HOST` | PostgreSQL server host; defaults to `localhost` |
| `DB_PORT` | PostgreSQL server port; defaults to `5432` |

Django reads these values from the local `.env` file during development. In production, provide them through the deployment platform's environment-variable or secret-management configuration.

When `DJANGO_DEBUG=False`, Django requires at least one value in `DJANGO_ALLOWED_HOSTS`. The secret key and PostgreSQL name, user, and password are required in every environment. Missing required values cause configuration to fail instead of silently using insecure defaults.

## Useful development commands

Run Django's system checks:

```bash
python manage.py check
```

Apply database migrations:

```bash
python manage.py migrate
```

Start the local server:

```bash
python manage.py runserver
```

Run the test suite when tests are available:

```bash
python manage.py test
```

## Security notes

- Never commit `.env`, passwords, secret keys, or production credentials.
- Use `.env.example` only as a template; it must contain placeholders, not real secrets.
- Do not use Django debug mode in production.
- In production, serve the API over HTTPS and keep the secure SSL redirect, session-cookie, and CSRF-cookie settings enabled. They default to enabled when `DJANGO_DEBUG=False`.
- For local HTTP development, leave those three settings disabled; enable them when the deployed site is correctly configured for HTTPS.
- Set explicit production host names in `DJANGO_ALLOWED_HOSTS`.
- Keep CORS origins restricted to trusted browser-based clients; do not enable all origins by default.
- Configure production database credentials and secret values through the deployment environment.

## Project status

Vilio backend development is in progress. The README describes the current local development foundation; individual modules and integrations will be implemented as their tickets are completed.
