# BACKEND KNOWN LIMITATIONS — PHASE 2
- `001_jarvis_initial_schema.sql` is ready in `supabase/migrations/` and has **NOT** been executed against live `yoceiahrvhazzrmytcwy` yet (requires direct PostgreSQL/Supabase CLI push or SQL Editor execution).
- Live WebSocket transport and `psycopg2`/`sqlalchemy` direct pooling are not bundled in this zero-dependency Python 3.11 stdlib environment.
