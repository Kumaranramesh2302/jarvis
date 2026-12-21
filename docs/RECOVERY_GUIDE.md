# RECOVERY GUIDE — STAGE 19
1. Run `python main.py --doctor --offline` to check SQLite integrity.
2. Use `jarvis.core.backup.backup_databases()` and `restore_database()` for safe SQLite recovery.
