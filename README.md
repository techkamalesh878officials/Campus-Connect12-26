# CampusConnect

React campus events site with a Flask API, Supabase data, and Supabase Auth for Student, Organizer, and Admin roles.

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

For local temporary mode, the API is available at `http://127.0.0.1:5001`.

## Deploy the authenticated website

1. In Supabase SQL Editor, apply the capacity migration and then `backend/migrations/20270102_supabase_auth_roles.sql`.
2. In Render, redeploy the Flask API from `main` and configure `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, the server-only `SUPABASE_SERVICE_ROLE_KEY`, and `FRONTEND_ORIGIN` (the exact Vercel origin, with no trailing slash).
3. In Vercel, import this GitHub repository and set the project root to `frontend`. Vercel uses `frontend/vercel.json` (`npm run build`, output `dist`). Configure `VITE_SUPABASE_URL`, `VITE_SUPABASE_PUBLISHABLE_KEY`, and `VITE_API_BASE_URL` to the Render API origin.
4. In Supabase Auth URL Configuration, add the Vercel production URL and your localhost URL to the allowed redirect URLs.
5. Create an account with the sign-up screen, confirm the email if Supabase asks, then sign in. Public sign-up offers Student and Organizer. For Admin, create/sign up an account first, then promote its profile using the SQL comment at the end of the auth migration.

The frontend sends email/password directly to Supabase Auth; successful account creation creates an `auth.users` record and a matching `public.users` profile through the migration trigger. The service-role key stays on Render and is never sent to Vercel. Never commit real credentials.

See [`frontend/README.md`](frontend/README.md) for full Vercel, Render, Supabase, and local demo setup.

## Self-contained local demo

The local demo does not use Supabase or require authentication. Open two PowerShell terminals from the repository root.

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
