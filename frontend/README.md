# CampusConnect React app

## Run
1. Copy `.env.example` to `.env` and set the Supabase project URL and publishable/anon key.
2. Run `npm install`, then `npm run dev`.

This client reads the existing `users`, `events`, and `registrations` tables. Role switching selects an existing row in `users`; there is no authentication. Organizer/student mutations therefore rely on the project's existing RLS/Data API policies. Never put a Supabase secret/service-role key in this frontend.

## Required database operation
Apply `../backend/migrations/20261230_registration_capacity.sql` in the Supabase SQL editor. It adds a unique user/event constraint and an atomic event-row-locked registration RPC. Existing duplicate registrations must be resolved before the unique index can be created. Realtime subscriptions refresh the screens; 20-second polling is the fallback.

The existing schema only includes event title, capacity, and status, so event forms intentionally use those fields. This app does not invent event descriptions, dates, or student profile columns.
