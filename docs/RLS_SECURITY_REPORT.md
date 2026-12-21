# RLS SECURITY REPORT — JARVIS PHASE 2
- RLS is enabled in `supabase/migrations/001_jarvis_initial_schema.sql` on `user_profiles`, `devices`, `device_sessions`, `conversations`, `messages`, `memory_entries`, `tasks`, `reminders`, and `goals` using `auth.uid() = user_id`.
- `SupabaseClient` enforces `FORBIDDEN_QSIMUTRON_REF = "eprgqndgxuycxqnbfznb"` isolation at initialization.
