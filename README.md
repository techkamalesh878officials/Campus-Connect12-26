# CampusConnect API

A Flask API for reading event records from Supabase.

## API routes

- `GET /` — service information and route list
- `GET /api/events?limit=100&offset=0` — list events (limit 1–100)
- `GET /api/events/<uuid>` — fetch one event

The `events` table is expected to include `id`, `title`, `capacity`, and `status` columns. Configure suitable Supabase Row Level Security policies for the publishable key.

## Run locally

Use Python 3.13, create and activate a virtual environment, then install the backend dependencies:

```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` in `backend/.env`, then run:

```powershell
python app.py
```

The API is available at `http://127.0.0.1:5000`.

## Deploy to Render

The root `render.yaml` defines a Python web service with `backend` as its root directory. In Render, create a Blueprint from the GitHub repository and supply these values when prompted (or add them under the service's environment settings):

- `SUPABASE_URL`
- `SUPABASE_PUBLISHABLE_KEY`

Set `FRONTEND_ORIGIN` to the deployed frontend origin if you want to restrict API CORS; it defaults to `*` for local setup.

Render installs `backend/requirements.txt` and starts the app with Gunicorn. The `/` route is used for the health check. Do not commit `.env` files or private Supabase keys.

## React frontend

The React/Vite application is in `frontend/`. See [`frontend/README.md`](frontend/README.md) for local run steps, environment variables, and the required Supabase capacity migration. It calls the Flask API and listens to Supabase Realtime with periodic API refresh as a fallback.

## Self-contained local demo

The local demo does not use Supabase. Open two PowerShell terminals from the repository root.

Backend terminal:

```powershell
cd backend
$env:LOCAL_EPHEMERAL = "1"
$env:PYTHON_DOTENV_DISABLED = "1"
python app.py
```

Frontend terminal:

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

Leave the Supabase values in `frontend/.env` blank for local mode. Vite selects `http://localhost:5001` automatically (`LOCAL_PORT` can override it). Open `http://localhost:5173`. Local state and the JSONL action log live in a uniquely named directory under the operating system temp folder. Stop Flask with Ctrl+C to remove that directory; restarting seeds a fresh demo. An abrupt prior run is cleaned on the next start. Run local backend checks with `python -m unittest discover -s tests` from `backend`.
