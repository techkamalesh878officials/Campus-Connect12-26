# CampusConnect React app

## Local ephemeral demo

Start the backend from `backend` in one PowerShell terminal:

```powershell
$env:LOCAL_EPHEMERAL = "1"
$env:PYTHON_DOTENV_DISABLED = "1"
python app.py
```

In a second terminal, from `frontend`:

```powershell
Copy-Item .env.example .env
npm install
npm run dev
```

Leave Supabase variables blank. On localhost the API defaults to `http://localhost:5001` (set `LOCAL_PORT` on the backend to change it). Open `http://localhost:5173`. Stop the backend with Ctrl+C; it removes its temporary SQLite database and audit log. Startup creates a fresh seed and cleans stale instance folders.

## Production mode

For production hosting, set `VITE_SUPABASE_URL`, `VITE_SUPABASE_PUBLISHABLE_KEY`, and `VITE_API_BASE_URL` in the frontend host. Keep the production API and Supabase credentials out of committed files. Production backend mode continues to use Supabase.

This client talks to Flask for users, events, and registrations. Supabase Realtime can trigger refreshes when Supabase variables are configured; API polling is the fallback. Role switching selects an existing profile; there is no authentication.

## Required database operation
Apply `../backend/migrations/20261230_registration_capacity.sql` in the Supabase SQL editor. It adds a unique user/event constraint and an atomic event-row-locked registration RPC. Existing duplicate registrations must be resolved before the unique index can be created. Realtime subscriptions refresh the screens; 20-second polling is the fallback.

The existing schema only includes event title, capacity, and status, so event forms intentionally use those fields. This app does not invent event descriptions, dates, or student profile columns.
