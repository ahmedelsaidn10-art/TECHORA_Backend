# Vercel environment variables

`backend.production.env.example` is a template with placeholders only. Do not
copy the actual `.env` file into Git or upload it as project source.

## Add the backend variables

In the Vercel backend project, open **Settings → Environment Variables** and add
the variables from the template for **Production**. Add them to **Preview** too
if you plan to test preview deployments. Use the real TiDB, Gmail, and
OpenRouter values from the local `TECHORA_Backend/.env` file where applicable.

Generate a new production `SECRET_KEY` instead of using the local development
key. In PowerShell, generate one with:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Set `FRONTEND_ORIGINS` to the exact deployed frontend origin, including `https://`
and without a trailing slash. The frontend's Vercel project separately needs
`VITE_API_BASE_URL` set to the backend deployment origin, for example
`https://your-backend.vercel.app`. Redeploy both projects after changing vars.

The `AUTH_COOKIE_*` production values enable secure cookies over HTTPS.
`MYSQL_SSL_*` enables certificate-verified TLS to TiDB. The smaller `DB_POOL_*`
values reduce idle database connections from serverless instances.

`OPENROUTER_API_KEY` and `OPENROUTER_MODEL` are only needed for AI chat. Leave
them out if that feature should remain unavailable.

## Vercel project setup

Import the backend repository with its root directory set to the folder that
contains `index.py` and `requirements.txt`. Vercel detects the Flask `app` in
`index.py` automatically. No custom build command or output directory is needed.

After deployment, check `/api/v1/health` and `/api/v1/health/database` on the
backend domain. A healthy database response confirms the TiDB connection.
