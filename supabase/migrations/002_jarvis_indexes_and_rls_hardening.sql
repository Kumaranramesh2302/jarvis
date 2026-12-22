-- JARVIS-PRODUCTION (yoceiahrvhazzrmytcwy) Stage 4 Additive Indexes & RLS Hardening
-- Strictly non-destructive and additive. Never apply to Q-Simutron (eprgqndgxuycxqnbfznb).

-- Enable RLS on remaining tables from 001_jarvis_initial_schema.sql
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies WHERE tablename = 'users' AND policyname = 'users_self_read'
    ) THEN
        CREATE POLICY users_self_read ON users FOR SELECT USING (auth.uid() = id);
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies WHERE tablename = 'audit_logs' AND policyname = 'audit_logs_owner_read'
    ) THEN
        CREATE POLICY audit_logs_owner_read ON audit_logs FOR SELECT USING (auth.uid() = user_id);
    END IF;
END
$$;

-- Query efficiency indexes
CREATE INDEX IF NOT EXISTS idx_conversations_user_created
    ON conversations (user_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_messages_conversation_created
    ON messages (conversation_id, created_at ASC);

CREATE INDEX IF NOT EXISTS idx_memory_entries_user_category
    ON memory_entries (user_id, category);

CREATE INDEX IF NOT EXISTS idx_tasks_user_status
    ON tasks (user_id, status);

CREATE INDEX IF NOT EXISTS idx_reminders_user_status_due
    ON reminders (user_id, status, due_at ASC);

CREATE INDEX IF NOT EXISTS idx_device_sessions_user_expires
    ON device_sessions (user_id, expires_at DESC);
