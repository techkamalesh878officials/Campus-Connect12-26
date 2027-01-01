# CampusConnect frontend

## Publish to Vercel

1. Apply `backend/migrations/20261230_registration_capacity.sql` and then `backend/migrations/20270102_supabase_auth_roles.sql` in Supabase SQL Editor.
2. In Render, deploy the repository's Flask service from the `backend` root. Set `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, and `FRONTEND_ORIGIN`. Use the Vercel site origin for `FRONTEND_ORIGIN`, without a trailing slash.
3. In Vercel, import the repository and set **Root Directory** to `frontend`. Set `VITE_SUPABASE_URL`, `VITE_SUPABASE_PUBLISHABLE_KEY`, and `VITE_API_BASE_URL` to the Supabase project values and Render API origin. Redeploy after saving the variables.
4. In Supabase **Authentication → URL Configuration**, set the Vercel URL as the Site URL and add it to Redirect URLs. Add `http://localhost:5173` while developing locally.
5. Create Student and Organizer accounts from the page. Supabase Auth stores the account; a database trigger creates the matching `public.users` profile. To enable an Admin, first create their account, then use the promotion SQL at the bottom of `backend/migrations/20270102_supabase_auth_roles.sql`.

Do not put `SUPABASE_SERVICE_ROLE_KEY` in Vercel or in a committed file. Vercel receives only the publishable key. Event, registration, and user data is read from the existing Supabase tables through Flask. The frontend refreshes periodically and subscribes to Supabase Realtime when enabled.

## Local temporary demo

Start the backend in a PowerShell terminal from `backend`:

```powershell
$env:LOCAL_EPHEMERAL = "1"
$env:PYTHON_DOTENV_DISABLED = "1"
python app.py
```

In a second terminal from `frontend`:

```powershell
Copy-Item .env.example .env
npm install
npm run dev
```

Keep Supabase variables blank for this local mode. Open `http://localhost:5173`. It uses temporary profiles and events stored under the operating system temp directory. Stop Flask with Ctrl+C to remove the temporary database and action log. A new server run starts with a fresh demo dataset.

## Local checks

```powershell
# from backend
python -m unittest discover -s tests -v

# from frontend
npm run build
```
