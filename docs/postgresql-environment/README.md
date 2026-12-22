# PostgreSQL and Django Environment Setup (VIL-002)

This guide explains how to configure the Vilio backend for local development with PostgreSQL and how to provide safe settings for deployment.

VIL-002 covers the Django environment and PostgreSQL configuration. Tigris object-storage configuration is handled separately and is not part of this setup guide.

## 1. Requirements

Install the following before continuing:

- Python version supported by the repository dependencies
- pip
- PostgreSQL
- Git

Check that the commands are available:

```bash
python3 --version
pip --version
psql --version
```

## 2. Install the Python dependencies

From the repository root, create and activate a virtual environment.

Ubuntu/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

Install the project dependencies:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 3. Create your local environment file

Copy the example file:

```bash
cp .env.example .env
```

Open `.env` and set the values for your local machine. The PostgreSQL and Django values used by VIL-002 are:

```env
DJANGO_SECRET_KEY=replace-with-a-long-random-secret
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DJANGO_TIME_ZONE=UTC

DJANGO_SECURE_SSL_REDIRECT=False
DJANGO_SESSION_COOKIE_SECURE=False
DJANGO_CSRF_COOKIE_SECURE=False

DJANGO_CORS_ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
DJANGO_CSRF_TRUSTED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

DB_NAME=vilio_db
DB_USER=vilio_user
DB_PASSWORD=your_local_password
DB_HOST=localhost
DB_PORT=5432
```

Replace the example password and secret with values you control. Do not commit `.env`; only the placeholder-based `.env.example` belongs in Git.

### Environment variable reference

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Django's secret key. Required in every environment. |
| `DJANGO_DEBUG` | Enables Django debug mode. Keep it enabled only for local development. |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated host names accepted by Django. Must contain at least one host when debug mode is disabled. |
| `DJANGO_TIME_ZONE` | Time zone used by Django. Defaults to `UTC`. |
| `DJANGO_CORS_ALLOWED_ORIGINS` | Exact browser origins allowed to make cross-origin API requests. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Exact origins trusted by Django's CSRF protection. |
| `DJANGO_SECURE_SSL_REDIRECT` | Redirects HTTP requests to HTTPS. Defaults to enabled when debug mode is disabled. |
| `DJANGO_SESSION_COOKIE_SECURE` | Restricts session cookies to HTTPS. Defaults to enabled when debug mode is disabled. |
| `DJANGO_CSRF_COOKIE_SECURE` | Restricts CSRF cookies to HTTPS. Defaults to enabled when debug mode is disabled. |
| `DB_NAME` | PostgreSQL database name. Required. |
| `DB_USER` | PostgreSQL role used by Django. Required. |
| `DB_PASSWORD` | Password for that PostgreSQL role. Required. |
| `DB_HOST` | PostgreSQL server address. Defaults to `localhost`. |
| `DB_PORT` | PostgreSQL server port. Defaults to `5432`. |

CORS is mainly relevant to browser clients, including Flutter Web. Native Android requests are not subject to browser CORS enforcement. Use exact origins, including the scheme and port, and do not add a trailing slash.

## 4. Create the PostgreSQL role and database

Ensure the PostgreSQL service is running. On Ubuntu, open the PostgreSQL shell with:

```bash
sudo -u postgres psql
```

Create a role and database. Use the same password that you entered in `.env`:

```sql
CREATE USER vilio_user WITH PASSWORD 'your_local_password';
CREATE DATABASE vilio_db OWNER vilio_user;
\q
```

If the role already exists, do not create it again. You can update its password instead:

```sql
ALTER USER vilio_user WITH PASSWORD 'your_local_password';
```

You can test the connection using the application role:

```bash
psql -h localhost -U vilio_user -d vilio_db
```

Enter the database password when prompted. If the connection succeeds, exit with `\\q`.

## 5. Apply migrations and check the project

Run these commands from the directory containing `manage.py`, with the virtual environment activated:

```bash
python manage.py check
python manage.py migrate
```

Django is configured to use PostgreSQL through the `DB_*` environment variables. The intended setup does not fall back to SQLite when PostgreSQL values are missing.

## 6. Start the development server

```bash
python manage.py runserver
```

The local API is normally available at:

```text
http://127.0.0.1:8000/
```

## 7. Development and production settings

For local development, use `DJANGO_DEBUG=True`, local allowed hosts, and disable HTTPS-only redirects and cookies while serving over plain HTTP.

For deployment:

- Set `DJANGO_DEBUG=False`.
- Provide a strong, private `DJANGO_SECRET_KEY`.
- Set `DJANGO_ALLOWED_HOSTS` to the real host names serving the API.
- Provide PostgreSQL credentials through the deployment platform's environment-variable or secret manager.
- Serve the application over HTTPS.
- Keep SSL redirects and secure session/CSRF cookies enabled.
- Restrict CORS and CSRF trusted origins to the actual browser clients.

When `DJANGO_DEBUG=False`, the settings require at least one allowed host. The production security options default to enabled when debug mode is disabled, but can be explicitly configured through their environment variables.

Do not place production secrets in this guide, in `.env.example`, or in source code.

## 8. Troubleshooting

### Django reports a missing environment variable

Check that the local file is named exactly `.env`, is in the repository root beside `manage.py`, and contains the required values. Confirm that the virtual environment is activated and that you are running commands from the project directory.

### PostgreSQL reports that the connection was refused

Confirm that PostgreSQL is running, then verify `DB_HOST` and `DB_PORT`. On Ubuntu, check the service with:

```bash
sudo systemctl status postgresql
```

### PostgreSQL reports password authentication failed

Confirm that `DB_USER` and `DB_PASSWORD` match the PostgreSQL role. If necessary, update the role password using the `ALTER USER` statement above.

### Django rejects the request because of ALLOWED_HOSTS

Add the host name used by the request to `DJANGO_ALLOWED_HOSTS`. In production, do not use a wildcard as a shortcut.

## 9. VIL-002 verification checklist

Before considering the setup verified on a machine, check each item:

1. A local `.env` file is created from `.env.example` and contains no committed secrets.
2. Django reads the PostgreSQL connection values from environment variables.
3. The application connects to PostgreSQL using the configured role and database.
4. `python manage.py check` completes successfully.
5. `python manage.py migrate` completes successfully.
6. Removing a required database value causes a clear configuration failure rather than a SQLite fallback.
7. Allowed hosts, CORS origins, CSRF origins and time zone are read from environment variables.

These are verification steps for the developer to run. Adding this guide does not itself prove that the commands have passed on every development machine.
