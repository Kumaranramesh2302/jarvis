# OFFLINE SYNC ARCHITECTURE — JARVIS PHASE 2
- Local SQLite remains authoritative offline; `OfflineSyncQueue` (`jarvis/sync/sync_engine.py`) queues idempotent changes and `SyncEngine` prevents duplicate application.
