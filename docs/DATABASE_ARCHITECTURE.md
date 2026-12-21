# DATABASE ARCHITECTURE — JARVIS PHASE 2
- **Offline Local**: SQLite (`data/jarvis_auth.db`, `data/jarvis_memory.db`, `data/jarvis_reminders.db`, `data/jarvis_knowledge.db`, `data/jarvis_personal.db`, `data/jarvis_workflows.db`, `data/jarvis_adaptive.db`).
- **Production Cloud**: Supabase PostgreSQL (`yoceiahrvhazzrmytcwy`) defined in `supabase/migrations/001_jarvis_initial_schema.sql`.
