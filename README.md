# TECHORA Backend

Flask API for TECHORA. Local development uses MySQL; the database connection is configured through environment variables.

## Local setup

1. Create the local database in MySQL Workbench:

```sql
CREATE DATABASE IF NOT EXISTS techora_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
```

2. From this folder in PowerShell:

```powershell
py -m venv .venv
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

3. Set `MYSQL_PASSWORD` and the Gmail SMTP values in `.env`. Use a Google App Password for `SMTP_PASSWORD`, then create or update the database tables:

```powershell
.\.venv\Scripts\python.exe -m flask --app index.py db upgrade
```

4. Start the API:

```powershell
.\.venv\Scripts\python.exe server.py
```

## Health endpoints

- `http://127.0.0.1:5001/api/v1/health`
- `http://127.0.0.1:5001/api/v1/health/database`

The database health endpoint runs `SELECT 1`; it does not create or modify tables.

Do not commit `.env` or database credentials. TiDB Cloud connection settings will be added to Vercel environment variables when the project is deployed.

## Email verification

Registration sends a one-time code to the provided email. Set `SMTP_USER`, `SMTP_PASSWORD`, and `EMAIL_FROM` in `.env` locally and in Vercel environment variables. Gmail SMTP uses `smtp.gmail.com:587` with STARTTLS.
