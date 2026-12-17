# Deployment notes

Use [local startup](SETUP_WINDOWS.md) for the demonstration. The app has a single owner and no login. Keep both services private. No remote deployment was performed.

## Docker Compose

Start Docker Engine and use a Compose version supporting optional env_file entries. At the repository root run the commands below.

~~~powershell
docker compose config --quiet
docker compose up --build
~~~

The API runs on loopback port 8000. Nginx on loopback port 5173 serves the Vite build, forwards /api requests and falls back to index.html for deep links. A named volume stores the SQLite file. Compose sets DATABASE_URL to the mounted file. If using a local Hindsight server, choose an address reachable from inside the backend container. Do not store provider secrets in the frontend build context. Use docker compose down to stop without dropping the volume.

The Compose file was parsed successfully. Docker Engine was unavailable for image builds and runtime testing.

## Vercel frontend and private Python hosting

- Use frontend as the Vercel root. Build with npm run build, publish dist and configure VITE_API_URL as the full private API origin plus /api. The included vercel.json handles client navigation.
- Use the repository root for the backend so data/demo is available. Install backend/requirements.txt with Python 3.12. A Render-style start command is shown below. Set the health path to /api/health. Use one process for the in-process scheduler.
- Configure FRONTEND_URL and BACKEND_URL to the exact HTTPS origins without trailing slashes. Configure DEMO_MODE explicitly. Use a persistent disk for SQLite or configure a postgresql+psycopg URL and test it first. Table creation covers new databases only.
- Put an authenticated gateway or private network in front of the API and dashboard together. CORS and Host checks alone cannot protect founder data. Review upstream storage and retention before configuring providers.
- Check health, reload a nested route, run a small permitted job and test both downloads. Confirm report persistence after a restart. Do not expose the app publicly until multi-user security is implemented.

~~~sh
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port "$PORT" --workers 1
~~~

## Recovery

Stop the application before copying a SQLite database and any accompanying journal files. Restore to an unused path and select it with DATABASE_URL. Verify the active mode and the last completed report. Interrupted jobs are marked failed at startup and can be resubmitted. Hindsight is a separate service with independent backups and access controls.
